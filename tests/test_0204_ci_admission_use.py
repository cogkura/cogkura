"""No implicit use is recorded by the capped-support inspection fixture."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from test_0204_admission_cap_backends import _SUBJECT, _TENANT, _TIME, _snapshots

from cogkura import (
    ActivationConfig,
    ComplementaryLearningSemanticConsolidator,
    EmbeddedMemory,
    Memory,
    RetrievalCue,
)
from cogkura.models import MemoryIdentity, MemoryKind


async def _exercise_usage(memory: Memory) -> None:
    await _snapshots(memory)
    episodes = await memory.list_episodes(tenant_id=_TENANT)
    semantics = await memory.list_semantic_memories(tenant_id=_TENANT)
    identities = [
        *(
            MemoryIdentity(memory_kind=MemoryKind.EPISODE, memory_key=row.memory_key)
            for row in episodes
        ),
        *(
            MemoryIdentity(memory_kind=MemoryKind.SEMANTIC, memory_key=row.memory_key)
            for row in semantics
        ),
    ]
    store = memory._activation_store

    async def traces():
        return await store.list_reference_traces(
            tenant_id=_TENANT, identities=identities, before_or_at=_TIME + timedelta(days=1)
        )

    before = await traces()
    cue = RetrievalCue(text="database connection service special report", predicate="database")
    first = await memory.inspect_recall(
        cue, tenant_id=_TENANT, subject_id=_SUBJECT, as_of=_TIME, limit=10
    )
    second = await memory.inspect_recall(
        cue, tenant_id=_TENANT, subject_id=_SUBJECT, as_of=_TIME, limit=10
    )
    assert first == second
    assert await traces() == before
    recalled = await memory.recall(cue, tenant_id=_TENANT, subject_id=_SUBJECT, as_of=_TIME)
    excluded_episode = next(
        row for row in episodes if row.statement == "Database connection service special report."
    )
    excluded_identity = MemoryIdentity(
        memory_kind=MemoryKind.EPISODE, memory_key=excluded_episode.memory_key
    )
    assert all(item.memory.memory_key != excluded_episode.memory_key for item in recalled)
    await memory.record_access(
        recalled, tenant_id=_TENANT, referenced_at=_TIME, request_id="ci-use"
    )
    after = await traces()
    assert after != before
    assert after.get(excluded_identity, ()) == before.get(excluded_identity, ())
    await memory.record_access(
        recalled, tenant_id=_TENANT, referenced_at=_TIME, request_id="ci-use"
    )
    assert await traces() == after


@pytest.mark.asyncio
async def test_admission_inspection_records_no_implicit_usage(tmp_path: Path) -> None:
    config = ActivationConfig(
        retrieval_threshold=5, max_soft_admitted_semantics=1, enable_duplicate_collapse=False
    )
    async with await EmbeddedMemory.open(
        tmp_path / "usage.sqlite",
        activation_config=config,
        semantic_consolidator=ComplementaryLearningSemanticConsolidator(
            minimum_supporting_episodes=1
        ),
    ) as memory:
        await _exercise_usage(memory)


@pytest.mark.postgres
@pytest.mark.asyncio
async def test_admission_usage_is_idempotent_on_postgres(postgres_memory_url: str | None) -> None:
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
        activation_config=ActivationConfig(
            retrieval_threshold=5, max_soft_admitted_semantics=1, enable_duplicate_collapse=False
        ),
        semantic_consolidator=ComplementaryLearningSemanticConsolidator(
            minimum_supporting_episodes=1
        ),
    )
    try:
        await _exercise_usage(memory)
    finally:
        await memory.clear(tenant_id=_TENANT)
        await engine.dispose()
