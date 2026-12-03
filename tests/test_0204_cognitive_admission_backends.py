"""Controlled population behavior across the SQLite and PostgreSQL stores."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from cogkura import (
    ActivationConfig,
    EmbeddedMemory,
    Memory,
    ObservationInput,
)

_TENANT = "ca-population-parity"
_SUBJECT = "project-b"
_TIME = datetime(2026, 1, 1, tzinfo=UTC)
_QUERY = "alpha bravo charlie delta epsilon"


async def _population_snapshots(memory: Any) -> list[tuple[float, float, bool, bool]]:
    await memory.clear(tenant_id=_TENANT)

    async def observe(key: str, subject: str, text: str) -> None:
        await memory.observe(
            ObservationInput(
                tenant_id=_TENANT,
                subject_id=subject,
                source_namespace="ca-parity",
                source_record_id=key,
                content=text,
                observed_at=_TIME,
                metadata={"conversation_id": key},
            )
        )

    async def snapshot() -> tuple[float, float, bool, bool]:
        inspection = await memory.inspect_recall(
            _QUERY,
            tenant_id=_TENANT,
            subject_id=_SUBJECT,
            as_of=_TIME + timedelta(days=16),
            limit=100,
        )
        target = next(
            item
            for item in (*inspection.returned, *inspection.rejected)
            if "alpha bravo charlie delta" in item.memory.statement
        )
        assert target.diagnostics is not None
        return (
            target.activation,
            target.diagnostics.text_coverage,
            target.passed_threshold,
            target.soft_admitted,
        )

    await observe("target", _SUBJECT, "alpha bravo charlie delta")
    await memory.encode_episodes(tenant_id=_TENANT, as_of=_TIME + timedelta(days=1))
    before = await snapshot()
    for index in range(30):
        await observe(f"noise-{index}", _SUBJECT, f"alpha unrelated item{index}")
    await memory.encode_episodes(tenant_id=_TENANT, as_of=_TIME + timedelta(days=1))
    shared_word = await snapshot()
    for index in range(5):
        await observe(f"outside-{index}", "other-project", f"alpha bravo outside{index}")
    await memory.encode_episodes(tenant_id=_TENANT, as_of=_TIME + timedelta(days=1))
    outside_scope = await snapshot()
    return [before, shared_word, outside_scope]


@pytest.mark.postgres
@pytest.mark.asyncio
async def test_population_activation_matches_sqlite_and_postgres(
    tmp_path: Path, postgres_memory_url: str | None
) -> None:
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

    config = ActivationConfig(retrieval_threshold=-10, enable_text_entity_seeding=False)
    async with await EmbeddedMemory.open(
        tmp_path / "population.sqlite", activation_config=config
    ) as memory:
        sqlite = await _population_snapshots(memory)

    engine = create_async_engine(postgres_memory_url)
    await apply_migrations(engine)
    semantics = PostgresSemanticMemoryStore(engine)
    stores = {
        "observation_store": PostgresObservationStore(engine),
        "checkpoint_store": PostgresCheckpointStore(engine),
        "episode_store": PostgresEpisodeStore(engine),
        "semantic_store": semantics,
        "semantic_inspection_store": semantics,
        "activation_store": PostgresActivationStore(engine),
        "dynamics_store": PostgresMemoryDynamicsStore(engine),
        "learning_store": PostgresLearningStore(engine),
        "inhibition_store": PostgresInhibitionStore(engine),
        "entity_relationship_store": PostgresEntityRelationshipStore(engine),
    }
    memory = Memory(**stores, activation_config=config)
    try:
        postgres = await _population_snapshots(memory)
    finally:
        await memory.clear(tenant_id=_TENANT)
        await engine.dispose()

    for left, right in zip(sqlite, postgres, strict=True):
        assert left[:2] == pytest.approx(right[:2], abs=1e-9)
        assert left[2:] == right[2:]
    assert sqlite[1] == pytest.approx(sqlite[2], abs=1e-9)
    if os.environ.get("COGKURA_CA3_EXPECT_STABLE") == "1":
        assert sqlite[0] == pytest.approx(sqlite[1], abs=1e-12)
