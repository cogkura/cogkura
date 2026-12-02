"""Protect historical answerability after episodic reinforcement."""

import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from cogkura import (
    ActivationConfig,
    ComplementaryLearningSemanticConsolidator,
    EmbeddedMemory,
    MemoryAssessmentFlag,
    MetamemoryConfig,
    ObservationInput,
    SemanticCorrectionConfig,
    WorkingMemoryConfig,
)
from cogkura.observations.encoding_context import ObservationContext

VALID_AT = datetime.fromisoformat("2026-12-01T19:18:12.002944+00:00")
AS_OF = datetime.fromisoformat("2026-12-01T20:04:16.760097+00:00")
TASK = "What synthetic cache policy was selected for this project?"
GOAL = "Recall the selected synthetic cache policy as of the given time"
TENANT = "synthetic-b"
SUBJECT = "repository"


@pytest.mark.asyncio
@pytest.mark.parametrize("contradictory_episode", [False, True])
@pytest.mark.parametrize(
    ("uses", "duplicate_collapse", "same_slot_collapse", "expected_kind", "expected_missing"),
    [
        (0, True, True, "semantic", False),
        (5, True, True, "semantic", False),
        (5, False, True, "semantic", False),
        (5, True, False, "semantic", False),
    ],
)
async def test_historical_answerability_after_episode_use(
    tmp_path: Path,
    uses: int,
    duplicate_collapse: bool,
    same_slot_collapse: bool,
    expected_kind: str,
    expected_missing: bool,
    contradictory_episode: bool,
) -> None:
    path = tmp_path / "memory.sqlite"
    seed_time = datetime(2026, 11, 30, 20, 27, tzinfo=UTC)
    reference_time = VALID_AT - timedelta(hours=2)
    async with await EmbeddedMemory.open(path) as memory:
        await memory.observe(
            ObservationInput(
                tenant_id=TENANT,
                subject_id=SUBJECT,
                source_type="agent_event",
                source_namespace="cogkura-agent.events",
                source_record_id="seed",
                source_version="1",
                event_type="decision",
                content=(
                    "Synthetic project B never chose the silver compass cache policy."
                    if contradictory_episode
                    else "Synthetic project B chose the silver compass cache policy."
                ),
                observed_at=seed_time,
                metadata={"status": "proposed"},
                context=ObservationContext(activity="decision", attributes={"status": "proposed"}),
            )
        )
        await memory.process(tenant_id=TENANT, subject_id=SUBJECT, as_of=seed_time)
        for index in range(uses):
            at = reference_time + timedelta(seconds=index)
            context = await memory.prepare_context(
                "What synthetic cache policy was chosen for this project?",
                tenant_id=TENANT,
                subject_id=SUBJECT,
                as_of=at,
            )
            assert context.items
            await memory.record_context_use(
                context, request_id=f"synthetic-use-{index}", referenced_at=at
            )

    options = {
        "semantic_consolidator": ComplementaryLearningSemanticConsolidator(
            allow_authoritative_single_episode=True
        ),
        "semantic_correction_config": SemanticCorrectionConfig(enabled=True),
    }
    async with await EmbeddedMemory.open(path, **options) as memory:
        for name, value, at in (
            (
                "original",
                "Synthetic project B chose the silver compass cache policy.",
                VALID_AT - timedelta(seconds=30),
            ),
            (
                "correction",
                "Synthetic project B chose the amber harbor cache policy.",
                VALID_AT + timedelta(seconds=30),
            ),
        ):
            fact = {
                "predicate": "synthetic.cache_policy",
                "object_value": value,
                "cardinality": "one",
                "authority": {"basis": "application_asserted"},
            }
            if name == "correction":
                revisions = await memory.list_semantic_revisions(
                    tenant_id=TENANT, subject_id=SUBJECT
                )
                fact["correction"] = {
                    "replaces_revision_key": revisions[0].revision_key,
                    "effective_at": at.isoformat(),
                }
            await memory.observe(
                ObservationInput(
                    tenant_id=TENANT,
                    subject_id=SUBJECT,
                    source_type="agent_event",
                    source_namespace="cogkura-agent.events",
                    source_record_id=name,
                    source_version="1",
                    event_type="correction" if name == "correction" else "decision",
                    content=value,
                    observed_at=at,
                    metadata={"source_ref": "synthetic/fixture", "semantic_facts": [fact]},
                )
            )
            result = await memory.process(tenant_id=TENANT, subject_id=SUBJECT, as_of=at)
            if name == "correction":
                assert result.semantics.authoritative_corrections_applied == 1

    async with await EmbeddedMemory.open(
        path,
        activation_config=ActivationConfig(
            enable_duplicate_collapse=duplicate_collapse,
            collapse_same_slot_support=same_slot_collapse,
        ),
    ) as memory:
        history = await memory.list_semantic_memories(
            tenant_id=TENANT, subject_id=SUBJECT, valid_at=VALID_AT
        )
        assert any("silver compass" in fact.object_value for fact in history)
        context = await memory.prepare_context(
            TASK, goal=GOAL, tenant_id=TENANT, subject_id=SUBJECT, valid_at=VALID_AT, as_of=AS_OF
        )
        inspection = await memory.inspect_recall(
            TASK, tenant_id=TENANT, subject_id=SUBJECT, valid_at=VALID_AT, as_of=AS_OF
        )
        kinds = [x.memory_kind.value for x in inspection.returned]
        missing = MemoryAssessmentFlag.MISSING_KNOWLEDGE in context.assessment.flags
        assert expected_kind in kinds
        assert missing is expected_missing
        if contradictory_episode:
            assert MemoryAssessmentFlag.RELATED_EVIDENCE_UNRESOLVED in context.assessment.flags
            assert "never chose" in context.render()
            if uses == 5 and duplicate_collapse and same_slot_collapse:
                tight = await memory.prepare_context(
                    TASK,
                    goal=GOAL,
                    tenant_id=TENANT,
                    subject_id=SUBJECT,
                    valid_at=VALID_AT,
                    as_of=AS_OF,
                    prompt_budget_tokens=35,
                )
                assert tight.estimated_tokens <= 35
                assert MemoryAssessmentFlag.EVIDENCE_NOT_DELIVERED in tight.assessment.flags
        candidate_assessment = await memory.assess_memory(
            TASK,
            goal=GOAL,
            tenant_id=TENANT,
            subject_id=SUBJECT,
            valid_at=VALID_AT,
            as_of=AS_OF,
        )
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE not in candidate_assessment.flags
        if uses == 0:
            # Budget omission is distinct from a retrieval miss.
            constrained = await memory.prepare_context(
                TASK,
                goal=GOAL,
                tenant_id=TENANT,
                subject_id=SUBJECT,
                valid_at=VALID_AT,
                as_of=AS_OF,
                prompt_budget_tokens=1,
            )
            assert not constrained.items
            assert not constrained.render()
            assert MemoryAssessmentFlag.MISSING_KNOWLEDGE not in constrained.assessment.flags
            assert MemoryAssessmentFlag.BUDGET_CONSTRAINED in constrained.assessment.flags
        if uses == 5:
            assert "episode" in kinds and "semantic" in kinds
            if duplicate_collapse and same_slot_collapse and not contradictory_episode:
                memory._working_memory_config = WorkingMemoryConfig(candidate_pool_size=1)
                narrow_selection = await memory.prepare_context(
                    TASK,
                    goal=GOAL,
                    tenant_id=TENANT,
                    subject_id=SUBJECT,
                    valid_at=VALID_AT,
                    as_of=AS_OF,
                )
                assert any(
                    result.memory_kind.value == "semantic"
                    for result in narrow_selection.recall_results
                )
                assert (
                    MemoryAssessmentFlag.MISSING_KNOWLEDGE not in narrow_selection.assessment.flags
                )
                memory._working_memory_config = WorkingMemoryConfig()
                memory._metamemory_config = MetamemoryConfig(
                    candidate_pool_size=1, max_report_items=1
                )
                narrow_candidate = await memory.assess_memory(
                    TASK,
                    goal=GOAL,
                    tenant_id=TENANT,
                    subject_id=SUBJECT,
                    valid_at=VALID_AT,
                    as_of=AS_OF,
                )
                narrow_context = await memory.prepare_context(
                    TASK,
                    goal=GOAL,
                    tenant_id=TENANT,
                    subject_id=SUBJECT,
                    valid_at=VALID_AT,
                    as_of=AS_OF,
                )
                assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in narrow_candidate.flags
                assert MemoryAssessmentFlag.MISSING_KNOWLEDGE not in narrow_context.assessment.flags
            assert all(
                result.memory.statement.replace("\n", "\n  ") in context.render()
                for result in context.recall_results
            )
            provenance = await memory.resolve_provenance(context)
            assert any(
                source.source_ref == "synthetic/fixture"
                for item in provenance.items
                for source in item.sources
            )
            await memory.record_context_use(
                context, request_id="delivered-use", referenced_at=AS_OF
            )
            await memory.record_context_use(
                context, request_id="delivered-use", referenced_at=AS_OF
            )
            with sqlite3.connect(path) as db:
                refs = db.execute(
                    "SELECT memory_kind, memory_key FROM activation_references "
                    "WHERE request_id = ?",
                    ("delivered-use",),
                ).fetchall()
            expected = {
                (result.memory_kind.value, result.memory.memory_key)
                for result in context.recall_results
            }
            assert len(refs) == len(expected)
            assert set(refs) == expected


@pytest.mark.asyncio
async def test_unrelated_episode_does_not_resolve_historical_slot(tmp_path: Path) -> None:
    path = tmp_path / "missing.sqlite"
    earlier = VALID_AT - timedelta(days=1)
    async with await EmbeddedMemory.open(path) as memory:
        await memory.observe(
            ObservationInput(
                tenant_id=TENANT,
                subject_id=SUBJECT,
                source_namespace="synthetic",
                source_record_id="unrelated",
                content="Synthetic astronomy uses a telescope.",
                observed_at=earlier,
            )
        )
        await memory.process(tenant_id=TENANT, subject_id=SUBJECT, as_of=earlier)
        context = await memory.prepare_context(
            TASK, goal=GOAL, tenant_id=TENANT, subject_id=SUBJECT, valid_at=VALID_AT, as_of=AS_OF
        )
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE in context.assessment.flags


@pytest.mark.postgres
@pytest.mark.asyncio
async def test_historical_conflicting_evidence_postgres(postgres_memory_url: str | None) -> None:
    if not postgres_memory_url:
        pytest.skip("COGKURA_POSTGRES_MEMORY_URL is not set")
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    from cogkura import Memory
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
    semantic_store = PostgresSemanticMemoryStore(engine)
    stores = {
        "observation_store": PostgresObservationStore(engine),
        "checkpoint_store": PostgresCheckpointStore(engine),
        "episode_store": PostgresEpisodeStore(engine),
        "semantic_store": semantic_store,
        "semantic_inspection_store": semantic_store,
        "activation_store": PostgresActivationStore(engine),
        "dynamics_store": PostgresMemoryDynamicsStore(engine),
        "learning_store": PostgresLearningStore(engine),
        "inhibition_store": PostgresInhibitionStore(engine),
        "entity_relationship_store": PostgresEntityRelationshipStore(engine),
    }
    tenant = "synthetic-b-evidence-postgres"
    seed = datetime(2026, 11, 30, 20, 27, tzinfo=UTC)
    memory = Memory(**stores)
    try:
        await memory.clear(tenant_id=tenant)
        await memory.observe(
            ObservationInput(
                tenant_id=tenant,
                subject_id=SUBJECT,
                source_namespace="synthetic",
                source_record_id="seed",
                content="Synthetic project B never chose the silver compass cache policy.",
                observed_at=seed,
            )
        )
        await memory.process(tenant_id=tenant, subject_id=SUBJECT, as_of=seed)
        for index in range(5):
            at = VALID_AT - timedelta(hours=2) + timedelta(seconds=index)
            used = await memory.prepare_context(
                TASK, tenant_id=tenant, subject_id=SUBJECT, as_of=at
            )
            await memory.record_context_use(
                used, request_id=f"postgres-use-{index}", referenced_at=at
            )
        memory = Memory(
            **stores,
            semantic_consolidator=ComplementaryLearningSemanticConsolidator(
                allow_authoritative_single_episode=True
            ),
            semantic_correction_config=SemanticCorrectionConfig(enabled=True),
        )
        for name, value, at in (
            ("original", "silver compass", VALID_AT - timedelta(seconds=30)),
            ("correction", "amber harbor", VALID_AT + timedelta(seconds=30)),
        ):
            statement = f"Synthetic project B chose the {value} cache policy."
            fact = {
                "predicate": "synthetic.cache_policy",
                "object_value": statement,
                "cardinality": "one",
                "authority": {"basis": "application_asserted"},
            }
            if name == "correction":
                revisions = await memory.list_semantic_revisions(
                    tenant_id=tenant, subject_id=SUBJECT
                )
                fact["correction"] = {
                    "replaces_revision_key": revisions[0].revision_key,
                    "effective_at": at.isoformat(),
                }
            await memory.observe(
                ObservationInput(
                    tenant_id=tenant,
                    subject_id=SUBJECT,
                    source_namespace="synthetic",
                    source_record_id=name,
                    content=statement,
                    observed_at=at,
                    metadata={"source_ref": "synthetic/fixture", "semantic_facts": [fact]},
                )
            )
            await memory.process(tenant_id=tenant, subject_id=SUBJECT, as_of=at)
        context = await memory.prepare_context(
            TASK, goal=GOAL, tenant_id=tenant, subject_id=SUBJECT, valid_at=VALID_AT, as_of=AS_OF
        )
        assert "never chose" in context.render()
        assert any(result.memory_kind.value == "semantic" for result in context.recall_results)
        assert MemoryAssessmentFlag.RELATED_EVIDENCE_UNRESOLVED in context.assessment.flags
        assert MemoryAssessmentFlag.MISSING_KNOWLEDGE not in context.assessment.flags
        provenance = await memory.resolve_provenance(context)
        assert any(
            source.source_ref == "synthetic/fixture"
            for item in provenance.items
            for source in item.sources
        )
        tight = await memory.prepare_context(
            TASK,
            goal=GOAL,
            tenant_id=tenant,
            subject_id=SUBJECT,
            valid_at=VALID_AT,
            as_of=AS_OF,
            prompt_budget_tokens=35,
        )
        assert tight.estimated_tokens <= 35
        assert MemoryAssessmentFlag.EVIDENCE_NOT_DELIVERED in tight.assessment.flags
        await memory.record_context_use(
            context, request_id="delivered-postgres", referenced_at=AS_OF
        )
        await memory.record_context_use(
            context, request_id="delivered-postgres", referenced_at=AS_OF
        )
        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    text(
                        "SELECT memory_kind, memory_key FROM cogkura.memory_activation_references "
                        "WHERE tenant_id = :tenant AND request_id = :request"
                    ),
                    {"tenant": tenant, "request": "delivered-postgres"},
                )
            ).all()
        expected = {
            (result.memory_kind.value, result.memory.memory_key)
            for result in context.recall_results
        }
        assert len(rows) == len(expected)
        assert set(rows) == expected
    finally:
        await memory.clear(tenant_id=tenant)
        await engine.dispose()
