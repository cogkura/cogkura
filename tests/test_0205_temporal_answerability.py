"""Procedural evidence availability and conservative temporal controls."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from cogkura import (
    EmbeddedMemory,
    Memory,
    MemoryAssessmentFlag,
    ObservationInput,
    RetrievalCue,
    TemporalRetrievalIntent,
)
from cogkura.algorithms.activation import TemporalRetrievalMode, _temporal_retrieval_mode
from cogkura.exceptions import ValidationError
from cogkura.models import ActivationConfig

T = datetime(2026, 1, 1, tzinfo=UTC)


def workflow(text: str) -> RetrievalCue:
    return RetrievalCue(text=text, temporal_intent=TemporalRetrievalIntent.WORKFLOW_ORDER)


def test_temporal_intent_default_and_validation() -> None:
    assert RetrievalCue(text="release").temporal_intent is TemporalRetrievalIntent.UNSPECIFIED
    with pytest.raises(ValidationError):
        RetrievalCue(text="release", temporal_intent="unknown")
    with pytest.raises(ValidationError):
        RetrievalCue(temporal_intent=TemporalRetrievalIntent.WORKFLOW_ORDER)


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
            workflow("Does release require approval before deployment?"),
            workflow("release approval"),
        ):
            result = await memory.prepare_context(query, **kwargs, prompt_budget_tokens=budget)
            assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in result.assessment.flags
            assert len({item.recall.score for item in result.assessment.items}) == 2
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
    query = workflow("What gate do synthetic releases use?")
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
        workflow("release approval"),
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
        workflow("What gate do synthetic releases use?"),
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
        query = workflow("What gate do synthetic releases use?")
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
            workflow("release approval"), prompt_budget_tokens=16, **kwargs
        )
        assert conflict.assessment.retrieved_count == 2
        assert conflict.working_memory.selected_count == 1
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in conflict.assessment.flags
        await memory.clear(tenant_id="closure-controls")
        await check_temporal_controls(memory)
        await check_semantic_evidence(memory)
    finally:
        await memory.clear(tenant_id="closure-controls")
        await memory.clear(tenant_id="test")
        await engine.dispose()


B1 = "Synthetic releases use a staging gate before deployment."
APPROVAL = "Release requires approval before deployment."
QUERY = "Does release require approval before deployment?"
DATABASE = "We use PostgreSQL before the migration."
DB_QUERY = "What database do we use before the migration?"


async def check_temporal_controls(memory: Memory) -> None:
    for subject, statement, cases in (
        (
            "database",
            DATABASE,
            (
                (DB_QUERY, "historical", True, None),
                ("What database did we use before the migration?", "historical", True, None),
                ("What database do we use before migration?", "historical", True, None),
            ),
        ),
        (
            "workflow",
            B1,
            (
                (B1, "historical", True, None),
                (workflow("synthetic releases staging gate"), "neutral", False, None),
                (
                    "What gate do synthetic releases use before deployment?",
                    "historical",
                    True,
                    None,
                ),
                (
                    "Which gate do synthetic releases use before deployment?",
                    "historical",
                    True,
                    None,
                ),
                ("What gate did releases use before deployment?", "historical", True, None),
                ("What gate do releases use before deployment in 2020?", "historical", True, None),
                ("What gate do synthetic releases use before deployment?", "historical", True, T),
                (workflow("synthetic staging gate"), "current", True, T),
                (workflow("What is the current staging gate?"), "current", True, None),
                (
                    workflow("What gate did releases use before deployment?"),
                    "historical",
                    True,
                    None,
                ),
                (workflow("What gate do releases use before 2020?"), "historical", True, None),
                (
                    RetrievalCue(
                        text="staging gate",
                        predicate="gate",
                        temporal_intent=TemporalRetrievalIntent.WORKFLOW_ORDER,
                    ),
                    "current",
                    True,
                    None,
                ),
                ("What is the current staging gate?", "current", True, None),
                (RetrievalCue(text="staging gate", predicate="gate"), "current", True, None),
                ("synthetic staging gate", "neutral", False, None),
            ),
        ),
        (
            "after",
            "Release checks run after deployment.",
            (
                ("What checks run after deployment?", "neutral", False, None),
                ("What checks ran after deployment?", "neutral", False, None),
            ),
        ),
    ):
        scope = dict(tenant_id="closure-controls", subject_id=subject)
        await memory.observe(
            ObservationInput(
                **scope,
                source_namespace="closure",
                source_record_id=subject,
                content=statement,
                observed_at=T,
            )
        )
        await memory.process(**scope, as_of=T)
        for cue, mode, missing, snapshot in cases:
            kwargs = dict(**scope, as_of=T + timedelta(minutes=1), valid_at=snapshot)
            context = await memory.prepare_context(cue, **kwargs)
            assert [item.memory.statement for item in context.items] == [statement], cue
            assert context.assessment.episode_count == 1
            assert context.assessment.semantic_count == 0
            assert (
                MemoryAssessmentFlag.MISSING_KNOWLEDGE in context.assessment.flags
            ) == missing, cue
            assert context.assessment == await memory.assess_memory(cue, **kwargs)
            inspection = await memory.inspect_recall(cue, **kwargs)
            assert [i.memory.statement for i in inspection.returned] == [statement]
            for item in (*inspection.returned, *context.recall_results):
                assert item.diagnostics.temporal_mode == mode, cue


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["memory", "sqlite"])
async def test_closure_temporal_controls(backend: str, tmp_path: Path) -> None:
    if backend == "memory":
        memory = Memory()
        await check_temporal_controls(memory)
        await check_semantic_evidence(memory)
    else:
        async with await EmbeddedMemory.open(tmp_path / "closure.sqlite") as memory:
            await check_temporal_controls(memory)
            await check_semantic_evidence(memory)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("statements", "missing"),
    [
        ((APPROVAL,), False),
        (("Release does not require approval before deployment.",), False),
        ((APPROVAL, APPROVAL), False),
        ((APPROVAL, "Release needs approval before deployment."), True),
        ((APPROVAL, "Release logs approval before deployment."), True),
        ((APPROVAL, "Accounting reconciles invoices every Friday."), False),
        ((APPROVAL + "\nAccounting reconciles invoices every Friday.",), True),
        ((APPROVAL + " Release does not require approval before deployment.",), True),
        (("Before deployment release requires approval but also waives approval.",), True),
        (("Release requires and does not require approval before deployment.",), True),
        (("Release requires approval before deployment; release also waives it.",), True),
    ],
)
async def test_closure_episodic_evidence(statements: tuple[str, ...], missing: bool) -> None:
    memory = Memory()
    await populate(memory, statements)
    context = await memory.prepare_context(
        workflow("release approval"),
        tenant_id="test",
        subject_id="repo",
        as_of=T + timedelta(hours=2),
    )
    assert context.assessment.semantic_count == 0
    assert context.assessment.episode_count >= 1
    assert context.items
    assert (MemoryAssessmentFlag.MISSING_KNOWLEDGE in context.assessment.flags) == missing


async def check_semantic_evidence(memory: Memory) -> None:
    # Natural-language cues locate these slots through their existing entities.
    for subject, predicate, value, cue, statement in (
        ("state", "database", "postgresql", DB_QUERY, DATABASE),
        ("requirement", "approval", "required", QUERY, APPROVAL),
    ):
        scope = dict(tenant_id="closure-controls", subject_id=subject)
        if subject == "requirement":
            await memory.observe(
                ObservationInput(
                    **scope,
                    source_namespace="closure",
                    source_record_id="opposing",
                    content="Release does not require approval before deployment.",
                    observed_at=T - timedelta(hours=1),
                )
            )
            await memory.process(**scope, as_of=T - timedelta(hours=1))
        for index in range(2):
            when = T + timedelta(hours=index)
            await memory.observe(
                ObservationInput(
                    **scope,
                    source_namespace="closure",
                    source_record_id=f"{subject}-{index}",
                    content=statement,
                    observed_at=when,
                    metadata={
                        "semantic_facts": [
                            {
                                "subject_entity_id": predicate,
                                "predicate": predicate,
                                "object_value": value,
                                "cardinality": "one",
                            }
                        ]
                    },
                )
            )
            await memory.process(**scope, as_of=when)
        for query, snapshot in (
            (workflow(predicate), None),
            (cue, None),
            (cue, T + timedelta(hours=1)),
            (f"What is the current {predicate}?", None),
            (RetrievalCue(text=cue, predicate=predicate, object_value=value), None),
        ):
            kwargs = dict(**scope, as_of=T + timedelta(hours=2), valid_at=snapshot)
            result = await memory.prepare_context(query, **kwargs)
            assert any(
                item.memory_kind.value == "semantic" and item.memory.object_value == value
                for item in result.recall_results
            ), query
            assert MemoryAssessmentFlag.MISSING_KNOWLEDGE not in result.assessment.flags, query
            assert result.assessment == await memory.assess_memory(query, **kwargs)


@pytest.mark.asyncio
@pytest.mark.parametrize("explicit", [False, True])
@pytest.mark.parametrize("boundary", ["Monday", "noon"])
async def test_clock_boundary_preserves_semantic_requirement(boundary: str, explicit: bool) -> None:
    memory = Memory()
    statement = f"Synthetic releases use a staging gate before {boundary}."
    await populate(memory, (statement,))
    query = f"What gate do synthetic releases use before {boundary}?"
    context = await memory.prepare_context(
        workflow(query) if explicit else query,
        tenant_id="test",
        subject_id="repo",
        as_of=T + timedelta(minutes=1),
    )
    assert [item.memory.statement for item in context.items] == [statement]
    assert context.assessment.semantic_count == 0
    assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in context.assessment.flags
    assert context.recall_results[0].diagnostics.temporal_mode == "historical"


@pytest.mark.asyncio
@pytest.mark.parametrize("reference", ["on Monday", "after noon", "in 2020"])
async def test_workflow_intent_cannot_answer_time_specific_gate(reference: str) -> None:
    memory = Memory()
    await populate(memory, (B1,))
    context = await memory.prepare_context(
        workflow(f"What gate do synthetic releases use {reference}?"),
        tenant_id="test",
        subject_id="repo",
        as_of=T + timedelta(minutes=1),
    )
    assert [item.memory.statement for item in context.items] == [B1]
    assert context.assessment.semantic_count == 0
    assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in context.assessment.flags
