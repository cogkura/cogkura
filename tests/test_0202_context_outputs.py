"""Check context outputs independently on the mixed project fixture."""

from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from cogkura import (
    ActivationConfig,
    ComplementaryLearningSemanticConsolidator,
    EmbeddedMemory,
    LearningConfig,
    Memory,
    MemoryAssessmentFlag,
    ObservationInput,
    RetrievalContext,
    RetrievalCue,
    SemanticCorrectionConfig,
    TemporalRetrievalIntent,
    WorkingMemoryConfig,
)

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from run_sqlite_workload import _T, _run  # noqa: E402


async def _outputs(memory: Memory, *, observations: int = 100) -> list[dict[str, Any]]:
    await _run(memory, observations, 5, 1, mixed=True, trace_sql=False)
    at = _T + timedelta(days=2)
    relevant = "service-0006 deployment environment env-0006"
    missing = RetrievalCue(
        text="what is the primary lunar crater?",
        entity_ids=("moon",),
        predicate="primary_crater",
    )
    results = []
    for query, budget, structured, use_previous, scoped in (
        (relevant, 256, False, False, True),
        (relevant, 2048, True, True, True),
        ("deployment environment", 512, False, False, False),
        (missing, 512, True, False, True),
    ):
        kwargs: dict[str, Any] = {
            "tenant_id": "benchmark",
            "as_of": at,
        }
        if scoped:
            kwargs["subject_id"] = "service-0006"
        if structured:
            kwargs["goal"] = "Identify deployment environment"
            kwargs["retrieval_context"] = RetrievalContext(
                domain="deployment", activity="configuration review"
            )
        previous = await memory.select_working_memory(query, **kwargs) if use_previous else None
        context = await memory.prepare_context(
            query, **kwargs, previous=previous, prompt_budget_tokens=budget
        )
        repeated = await memory.prepare_context(
            query, **kwargs, previous=previous, prompt_budget_tokens=budget
        )
        assert repeated == context
        assert context.estimated_tokens <= budget
        assert context.assessment == await memory.assess_memory(query, **kwargs)
        if query == missing:
            assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in context.assessment.flags
        elif scoped:
            assert any(
                "service-0006 deployment environment env-0006" in item.memory.statement
                for item in context.recall_results
            )
        else:
            assert any(
                "deployment environment" in item.memory.statement.lower()
                for item in context.recall_results
            )
        results.append(
            {
                "rendered": context.render(),
                "recall": [
                    (item.memory_kind.value, item.memory.statement, round(item.score, 8))
                    for item in context.recall_results
                ],
                "flags": context.assessment.flags,
                "signals": context.assessment.signals,
                "counts": (
                    context.assessment.retrieved_count,
                    context.assessment.episode_count,
                    context.assessment.semantic_count,
                    context.working_memory.candidate_count,
                    context.working_memory.selected_count,
                    context.estimated_tokens,
                ),
            }
        )
    return results


@pytest.mark.asyncio
@pytest.mark.parametrize("learning", [False, True])
async def test_mixed_fixture_context_outputs_match_sqlite(tmp_path: Path, learning: bool) -> None:
    options = {
        "activation_config": ActivationConfig(retrieval_threshold=-10),
        "semantic_consolidator": ComplementaryLearningSemanticConsolidator(
            allow_authoritative_single_episode=True
        ),
        "semantic_correction_config": SemanticCorrectionConfig(enabled=True),
        "working_memory_config": WorkingMemoryConfig(candidate_pool_size=20),
        "learning_config": LearningConfig(enabled=learning),
    }
    expected = await _outputs(Memory(**options))
    async with await EmbeddedMemory.open(tmp_path / "context-output.db", **options) as embedded:
        assert await _outputs(embedded) == expected


async def _unrelated_population(memory: Memory) -> tuple[Any, ...]:
    for index in range(20):
        await memory.observe(
            ObservationInput(
                tenant_id="astronomy",
                subject_id=f"planet-{index}",
                source_namespace="astronomy",
                source_record_id=str(index),
                content=f"Planet {index} has orbiting moons and volcanic terrain.",
                observed_at=_T,
            )
        )
    await memory.process(tenant_id="astronomy", as_of=_T)
    query = RetrievalCue(
        text="What is the primary production database?",
        entity_ids=("billing-service",),
        predicate="primary_database",
    )
    kwargs = {
        "tenant_id": "astronomy",
        "as_of": _T + timedelta(days=1),
        "prompt_budget_tokens": 256,
    }
    context = await memory.prepare_context(query, **kwargs)
    assert await memory.prepare_context(query, **kwargs) == context
    assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in context.assessment.flags
    assert all("database" not in item.memory.statement.lower() for item in context.recall_results)
    return (
        context.assessment.flags,
        context.assessment.signals,
        context.assessment.retrieved_count,
        context.working_memory.selected_count,
    )


@pytest.mark.asyncio
async def test_unrelated_population_reports_missing_knowledge_across_backends(
    tmp_path: Path,
) -> None:
    expected = await _unrelated_population(Memory())
    async with await EmbeddedMemory.open(tmp_path / "unrelated.db") as embedded:
        assert await _unrelated_population(embedded) == expected


async def _workflow_order_with_episodic_evidence(memory: Memory) -> None:
    text = "Synthetic releases use a staging gate before deployment."
    await memory.observe(
        ObservationInput(
            tenant_id="workflow",
            subject_id="repository",
            source_namespace="synthetic",
            source_record_id="release-event",
            content=text,
            observed_at=_T,
        )
    )
    await memory.process(tenant_id="workflow", subject_id="repository", as_of=_T)
    kwargs = {
        "tenant_id": "workflow",
        "subject_id": "repository",
        "as_of": _T + timedelta(minutes=1),
    }
    for query in ("What gate do synthetic releases use before deployment?", text):
        result = await memory.prepare_context(query, **kwargs)
        assert any(text in item.memory.statement for item in result.items)
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in result.assessment.flags
        default = RetrievalCue(text=query, temporal_intent=TemporalRetrievalIntent.UNSPECIFIED)
        assert result == await memory.prepare_context(default, **kwargs)
        intent = RetrievalCue(text=query, temporal_intent=TemporalRetrievalIntent.WORKFLOW_ORDER)
        explicit = await memory.prepare_context(intent, **kwargs)
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in explicit.assessment.flags

    intent = RetrievalCue(
        text="What gate do synthetic releases use?",
        temporal_intent=TemporalRetrievalIntent.WORKFLOW_ORDER,
    )
    explicit = await memory.prepare_context(intent, **kwargs)
    assert explicit.query.temporal_intent is TemporalRetrievalIntent.WORKFLOW_ORDER
    assert [item.memory.statement for item in explicit.items] == [text]
    assert explicit.assessment.semantic_count == 0
    assert MemoryAssessmentFlag.MISSING_KNOWLEDGE not in explicit.assessment.flags


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["memory", "sqlite"])
async def test_present_workflow_with_before_preserves_episodic_context(
    tmp_path: Path, backend: str
) -> None:
    if backend == "memory":
        await _workflow_order_with_episodic_evidence(Memory())
    else:
        async with await EmbeddedMemory.open(tmp_path / "workflow.db") as embedded:
            await _workflow_order_with_episodic_evidence(embedded)
