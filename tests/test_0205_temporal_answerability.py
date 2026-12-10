"""Procedural evidence availability and conservative temporal controls."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from cogkura import EmbeddedMemory, Memory, MemoryAssessmentFlag, ObservationInput, RetrievalCue
from cogkura.algorithms.activation import TemporalRetrievalMode, _temporal_retrieval_mode
from cogkura.models import ActivationConfig

T = datetime(2026, 1, 1, tzinfo=UTC)


async def populate(memory: Memory, statements: tuple[str, ...]) -> None:
    for index, statement in enumerate(statements):
        at = T + timedelta(minutes=45 * index)
        await memory.observe(
            ObservationInput(
                tenant_id="test",
                subject_id="repo",
                source_namespace="test",
                source_record_id=str(index),
                content=statement,
                observed_at=at,
            )
        )
        await memory.process(tenant_id="test", subject_id="repo", as_of=at)


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["memory", "sqlite"])
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("budget", [16, 2048])
async def test_conflicting_procedural_observations(
    tmp_path: Path, backend: str, reverse: bool, budget: int
) -> None:
    async def check(memory: Memory) -> None:
        statements = (
            "Release requires approval before deployment.",
            "Release does not require approval before deployment.",
        )
        await populate(memory, tuple(reversed(statements)) if reverse else statements)
        kwargs = dict(tenant_id="test", subject_id="repo", as_of=T + timedelta(hours=2))
        for query in (
            "Does release require approval before deployment?",
            "What approval does release require before deployment?",
        ):
            result = await memory.prepare_context(query, **kwargs, prompt_budget_tokens=budget)
            assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in result.assessment.flags
            assert result.assessment.retrieved_count == 2
            if budget == 16:
                assert result.working_memory.selected_count == 1
            assert result.assessment == await memory.assess_memory(query, **kwargs)
        exploratory = await memory.prepare_context("release approval", **kwargs)
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE not in exploratory.assessment.flags
        assert len(exploratory.assessment.items) == 2

    if backend == "memory":
        await check(Memory())
    else:
        async with await EmbeddedMemory.open(tmp_path / "conflict.db") as memory:
            await check(memory)


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["memory", "sqlite"])
async def test_temporal_and_snapshot_controls(tmp_path: Path, backend: str) -> None:
    async def check(memory: Memory) -> None:
        await populate(memory, ("Synthetic releases use a staging gate before deployment.",))
        kwargs = dict(tenant_id="test", subject_id="repo", as_of=T + timedelta(hours=2))
        history = await memory.prepare_context(
            "What gate did synthetic releases use before deployment?", **kwargs
        )
        snapshot = await memory.prepare_context(
            "What gate do synthetic releases use before deployment?", valid_at=T, **kwargs
        )
        structured = await memory.prepare_context(
            RetrievalCue(text="release gate", predicate="gate"), **kwargs
        )
        for result in (history, snapshot, structured):
            assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in result.assessment.flags

    if backend == "memory":
        await check(Memory())
    else:
        async with await EmbeddedMemory.open(tmp_path / "control.db") as memory:
            await check(memory)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("What checks run after deployment?", TemporalRetrievalMode.NEUTRAL),
        ("What checks ran after deployment?", TemporalRetrievalMode.NEUTRAL),
        ("What gate do releases use before 2020?", TemporalRetrievalMode.HISTORICAL),
        ("What gate did releases use before deployment?", TemporalRetrievalMode.HISTORICAL),
        ("What database did we use before the migration?", TemporalRetrievalMode.HISTORICAL),
        ("What gate did we use last year?", TemporalRetrievalMode.HISTORICAL),
        ("What is the current approved release policy?", TemporalRetrievalMode.CURRENT),
        ("the policy before migration", TemporalRetrievalMode.HISTORICAL),
    ],
)
def test_temporal_interpretation(text: str, expected: TemporalRetrievalMode) -> None:
    assert (
        _temporal_retrieval_mode(RetrievalCue(text=text), valid_at=None, config=ActivationConfig())
        is expected
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "statements",
    [
        (
            "Synthetic releases use a staging gate before deployment.",
            "Synthetic releases use a staging gate before deployment.",
        ),
        (
            "Synthetic releases use a staging gate before deployment.",
            "Accounting reconciles invoices every Friday.",
        ),
    ],
)
async def test_equivalent_or_unrelated_evidence(statements: tuple[str, ...]) -> None:
    memory = Memory()
    await populate(memory, statements)
    kwargs = dict(tenant_id="test", subject_id="repo", as_of=T + timedelta(hours=2))
    before = await memory.list_episodes(tenant_id="test", subject_id="repo")
    query = "What gate do synthetic releases use before deployment?"
    first = await memory.prepare_context(query, **kwargs)
    assert MemoryAssessmentFlag.MISSING_KNOWLEDGE not in first.assessment.flags
    assert first == await memory.prepare_context(query, **kwargs)
    assert before == await memory.list_episodes(tenant_id="test", subject_id="repo")


@pytest.mark.asyncio
async def test_combined_observations_remain_unresolved() -> None:
    memory = Memory()
    for index, statement in enumerate(
        (
            "Release requires approval before deployment.",
            "Release does not require approval before deployment.",
        )
    ):
        await memory.observe(
            ObservationInput(
                tenant_id="test",
                subject_id="repo",
                source_namespace="test",
                source_record_id=str(index),
                content=statement,
                observed_at=T + timedelta(seconds=index),
            )
        )
    await memory.process(tenant_id="test", subject_id="repo", as_of=T + timedelta(minutes=1))
    result = await memory.prepare_context(
        "Does release require approval before deployment?",
        tenant_id="test",
        subject_id="repo",
        as_of=T + timedelta(minutes=2),
    )
    assert result.assessment.episode_count == 1
    assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in result.assessment.flags


@pytest.mark.asyncio
async def test_distinct_workflow_alternatives_remain_unresolved() -> None:
    memory = Memory()
    await populate(
        memory,
        (
            "Synthetic releases use an automated staging gate before deployment.",
            "Synthetic releases use a manual approval gate before deployment.",
        ),
    )
    result = await memory.prepare_context(
        "What gate do synthetic releases use before deployment?",
        tenant_id="test",
        subject_id="repo",
        as_of=T + timedelta(hours=2),
    )
    assert result.assessment.episode_count == 2
    assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in result.assessment.flags


@pytest.mark.postgres
@pytest.mark.asyncio
async def test_procedural_answerability_on_postgres(postgres_memory_url: str | None) -> None:
    if not postgres_memory_url:
        pytest.skip("COGKURA_POSTGRES_MEMORY_URL is not set")
    from sqlalchemy.ext.asyncio import create_async_engine

    from cogkura.migrations import apply_migrations
    from cogkura.storage.postgres import (
        PostgresActivationStore,
        PostgresCheckpointStore,
        PostgresEntityRelationshipStore,
        PostgresEpisodeStore,
        PostgresInhibitionStore,
        PostgresLearningStore,
        PostgresMemoryDynamicsStore,
        PostgresObservationStore,
        PostgresSemanticMemoryStore,
    )

    engine = create_async_engine(postgres_memory_url)
    await apply_migrations(engine)
    semantics = PostgresSemanticMemoryStore(engine)
    memory = Memory(
        observation_store=PostgresObservationStore(engine),
        checkpoint_store=PostgresCheckpointStore(engine),
        episode_store=PostgresEpisodeStore(engine),
        semantic_store=semantics,
        semantic_inspection_store=semantics,
        activation_store=PostgresActivationStore(engine),
        dynamics_store=PostgresMemoryDynamicsStore(engine),
        learning_store=PostgresLearningStore(engine),
        inhibition_store=PostgresInhibitionStore(engine),
        entity_relationship_store=PostgresEntityRelationshipStore(engine),
    )
    kwargs = dict(tenant_id="test", subject_id="repo", as_of=T + timedelta(hours=2))
    try:
        await memory.clear(tenant_id="test")
        await populate(memory, ("Synthetic releases use a staging gate before deployment.",))
        query = "What gate do synthetic releases use before deployment?"
        result = await memory.prepare_context(query, **kwargs)
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE not in result.assessment.flags
        snapshot = await memory.prepare_context(query, valid_at=T, **kwargs)
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in snapshot.assessment.flags
        await memory.clear(tenant_id="test")
        await populate(
            memory,
            (
                "Release requires approval before deployment.",
                "Release does not require approval before deployment.",
            ),
        )
        conflict = await memory.prepare_context(
            "Does release require approval before deployment?", prompt_budget_tokens=16, **kwargs
        )
        assert conflict.assessment.retrieved_count == 2
        assert conflict.working_memory.selected_count == 1
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in conflict.assessment.flags
    finally:
        await memory.clear(tenant_id="test")
        await engine.dispose()
