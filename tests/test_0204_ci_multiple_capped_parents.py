"""An episode cannot be soft-admitted when all of its parents are capped."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

from test_retrieval_eligibility_ranking import _T1, _episode, _semantic

from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    activation_candidate_from_episode,
    activation_candidate_from_semantic,
)
from cogkura.models import (
    ActivationConfig,
    RetrievalCue,
    SemanticDerivationInput,
    SemanticDerivationRelation,
    SemanticMemoryStatus,
)


def test_support_with_all_parents_capped_is_not_soft_admitted() -> None:
    old_at = _T1 - timedelta(days=1000)
    slot = _semantic(
        semantic_id="slot",
        memory_key="slot",
        statement="Database connection service policy.",
        status=SemanticMemoryStatus.ACTIVE,
        predicate="database",
    )
    slot = replace(slot, created_at=old_at, first_supported_at=old_at, last_supported_at=old_at)
    support = _episode(
        episode_id="support",
        memory_key="support",
        statement="Database connection service special report support.",
    )
    current_parents = [
        _semantic(
            semantic_id=f"current-{index}",
            memory_key=f"current-{index}",
            statement=f"Database connection service special report {index}.",
            status=SemanticMemoryStatus.ACTIVE,
            predicate=f"other-{index}",
            derivations=(
                SemanticDerivationInput(
                    episode_id="support",
                    relation=SemanticDerivationRelation.SUPPORTS,
                    contribution_score=0.9,
                ),
            ),
        )
        for index in range(2)
    ]
    candidates = [
        activation_candidate_from_semantic(slot),
        *(activation_candidate_from_semantic(parent) for parent in current_parents),
        activation_candidate_from_episode(support),
    ]
    results = ACTRDeclarativeActivator().rank(
        candidates=candidates,
        cue=RetrievalCue(text="database connection service special report", predicate="database"),
        references={},
        as_of=_T1,
        config=ActivationConfig(
            retrieval_threshold=5,
            max_soft_admitted_semantics=1,
            enable_duplicate_collapse=False,
        ),
        limit=10,
    )
    assert [row.memory.memory_key for row in results] == ["slot"]
