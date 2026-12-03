"""Admission-cap justification, independent of ranking experiments."""

from dataclasses import replace
from datetime import timedelta

import pytest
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


@pytest.mark.parametrize(
    ("shared_support", "normal_support"),
    [(False, False), (True, False), (False, True)],
    ids=["sole-parent", "shared-parent", "normal-admission"],
)
def test_capped_semantic_support_requires_a_surviving_parent(
    shared_support: bool, normal_support: bool
) -> None:
    old_semantic = _semantic(
        semantic_id="sem-old",
        memory_key="sem-old",
        statement="Database connection service policy.",
        status=SemanticMemoryStatus.ACTIVE,
        predicate="database",
        derivations=(
            SemanticDerivationInput(
                episode_id="ep-old",
                relation=SemanticDerivationRelation.SUPPORTS,
                contribution_score=0.9,
            ),
        ),
    )
    old_time = _T1 - timedelta(days=1000)
    old_semantic = replace(
        old_semantic,
        created_at=old_time,
        first_supported_at=old_time,
        last_supported_at=old_time,
    )
    if shared_support:
        old_semantic = replace(
            old_semantic,
            derivations=(
                *old_semantic.derivations,
                SemanticDerivationInput(
                    episode_id="ep-current",
                    relation=SemanticDerivationRelation.SUPPORTS,
                    contribution_score=0.9,
                ),
            ),
        )
    current_semantic = _semantic(
        semantic_id="sem-current",
        memory_key="sem-current",
        statement="Database connection service special report.",
        status=SemanticMemoryStatus.ACTIVE,
        predicate="other",
        derivations=(
            SemanticDerivationInput(
                episode_id="ep-current",
                relation=SemanticDerivationRelation.SUPPORTS,
                contribution_score=0.9,
            ),
        ),
    )
    old_support = _episode(
        episode_id="ep-old", memory_key="old-support", statement="Database service first support."
    )
    current_support = _episode(
        episode_id="ep-current",
        memory_key="current-support",
        statement="Database connection service special report support.",
        started_at=_T1 if normal_support else None,
    )
    candidates = [
        activation_candidate_from_episode(old_support),
        activation_candidate_from_episode(current_support),
        activation_candidate_from_semantic(old_semantic),
        activation_candidate_from_semantic(current_semantic),
    ]
    cue = RetrievalCue(text="database connection service special report", predicate="database")
    config = ActivationConfig(
        retrieval_threshold=3 if normal_support else 5,
        max_soft_admitted_semantics=1,
        enable_duplicate_collapse=False,
    )
    activator = ACTRDeclarativeActivator()
    results = activator.rank(
        candidates=candidates, cue=cue, references={}, as_of=_T1, config=config, limit=10
    )
    keys = {item.memory.memory_key for item in results}
    assert {"sem-old", "old-support"} <= keys
    assert "sem-current" not in keys
    assert ("current-support" in keys) is (shared_support or normal_support)
    inspection = activator.inspect(
        candidates=candidates,
        cue=cue,
        references={},
        as_of=_T1,
        config=config,
        limit=10,
        tenant_id="company_123",
        subject_id="team",
    )
    inspected = (*inspection.returned, *inspection.rejected)
    current = next(item for item in inspected if item.memory.memory_key == "current-support")
    assert current.passed_threshold is normal_support
    assert current.soft_admitted is shared_support
    admitted = next(item for item in inspection.returned if item.memory.memory_key == "old-support")
    assert not admitted.passed_threshold
    assert admitted.soft_admitted
