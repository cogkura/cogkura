"""Capped support admission agrees across SQLite and PostgreSQL."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from cogkura import (
    ActivationConfig,
    ComplementaryLearningSemanticConsolidator,
    EmbeddedMemory,
    Memory,
    ObservationInput,
    RetrievalCue,
)

_TENANT = "ci-admission-cap-parity"
_SUBJECT = "project-b"
_TIME = datetime(2026, 1, 1, tzinfo=UTC)


async def _snapshots(memory: Any) -> list[tuple[str, str, bool, bool]]:
    await memory.clear(tenant_id=_TENANT)
    for key, content, predicate, observed_at in (
        ("old", "Database connection service policy.", "database", _TIME - timedelta(days=1000)),
        (
            "current",
            "Database connection service special report.",
            "other",
            _TIME - timedelta(days=3),
        ),
    ):
        await memory.observe(
            ObservationInput(
                tenant_id=_TENANT,
                subject_id=_SUBJECT,
                source_namespace="ci-cap",
                source_record_id=key,
                content=content,
                observed_at=observed_at,
                metadata={
                    "conversation_id": key,
                    "semantic_facts": [
                        {
                            "predicate": predicate,
                            "object_value": key,
                            "cardinality": "one",
                            "polarity": "affirm",
                        }
                    ],
                },
            )
        )
        await memory.process(tenant_id=_TENANT, subject_id=_SUBJECT, as_of=observed_at)
    inspection = await memory.inspect_recall(
        RetrievalCue(text="database connection service special report", predicate="database"),
        tenant_id=_TENANT,
        subject_id=_SUBJECT,
        as_of=_TIME,
        limit=10,
    )
    return sorted(
        (item.memory_kind.value, item.memory.statement, item.passed_threshold, item.soft_admitted)
        for item in inspection.returned
    )


@pytest.mark.postgres
@pytest.mark.asyncio
async def test_capped_support_matches_sqlite_and_postgres(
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

    config = ActivationConfig(
        retrieval_threshold=5, max_soft_admitted_semantics=1, enable_duplicate_collapse=False
    )
    async with await EmbeddedMemory.open(
        tmp_path / "cap.sqlite",
        activation_config=config,
        semantic_consolidator=ComplementaryLearningSemanticConsolidator(
            minimum_supporting_episodes=1
        ),
    ) as sqlite:
        sqlite_admission = await _snapshots(sqlite)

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
        activation_config=config,
        semantic_consolidator=ComplementaryLearningSemanticConsolidator(
            minimum_supporting_episodes=1
        ),
    )
    try:
        postgres_admission = await _snapshots(memory)
    finally:
        await memory.clear(tenant_id=_TENANT)
        await engine.dispose()

    assert sqlite_admission == postgres_admission
    statements = [row[1] for row in sqlite_admission]
    assert "Database connection service policy." in statements
    assert "Database connection service special report." not in statements
    assert all(not row[2] and row[3] for row in sqlite_admission)
