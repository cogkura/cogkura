"""Evidence-integrity regressions for previously unsafe lexical collapse."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import MappingProxyType

import pytest

import cogkura.algorithms.activation as activation_module
from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    _collapse_results,
    activation_candidate_from_episode,
)
from cogkura.models import ActivationConfig, EpisodeEvidenceInput, RetrievalCue, StoredEpisode

_T = datetime(2026, 11, 30, tzinfo=UTC)


def _episode(key: str, statement: str) -> StoredEpisode:
    return StoredEpisode(
        id=key,
        tenant_id="tenant",
        subject_id="project-b",
        memory_key=key,
        statement=statement,
        started_at=_T,
        ended_at=_T,
        confidence=0.9,
        importance=0.7,
        is_active=True,
        evidence=(
            EpisodeEvidenceInput(observation_id=key, observation_revision=1, sequence_number=0),
        ),
        entities=(),
        metadata=MappingProxyType({}),
        created_at=_T,
        updated_at=_T,
    )


@pytest.mark.parametrize(
    "other",
    [
        "Synthetic project B never chose the silver cache policy for production.",
        "Synthetic project B chose the amber cache policy for production.",
        "Synthetic project B chose the silver cache policy for production.",
    ],
    ids=["negation", "different-value", "exact-text"],
)
def test_lexical_collapse_does_not_establish_equivalence(other: str) -> None:
    statements = ["Synthetic project B chose the silver cache policy for production.", other]
    candidates = [
        activation_candidate_from_episode(_episode(f"episode-{i}", text))
        for i, text in enumerate(statements)
    ]
    activator = ACTRDeclarativeActivator()
    args = {
        "candidates": candidates,
        "cue": RetrievalCue(text="synthetic project B cache policy production"),
        "references": {},
        "as_of": _T + timedelta(hours=1),
        "limit": 10,
    }
    uncollapsed = activator.rank(
        **args, config=ActivationConfig(retrieval_threshold=-10, enable_duplicate_collapse=False)
    )
    collapsed = activator.rank(**args, config=ActivationConfig(retrieval_threshold=-10))
    assert len(uncollapsed) == 2
    assert len(collapsed) == 2


def test_same_record_can_be_collapsed_without_losing_provenance() -> None:
    candidate = activation_candidate_from_episode(_episode("same", "A policy was chosen."))
    config = ActivationConfig(retrieval_threshold=-10)
    result = ACTRDeclarativeActivator().rank(
        candidates=[candidate],
        cue=RetrievalCue(text="policy"),
        references={},
        as_of=_T + timedelta(hours=1),
        config=config,
        limit=10,
    )[0]
    assert _collapse_results(
        [result, result], limit=10, config=config, support_index={}, slot_index={}
    ) == [result]


def test_similar_distinct_population_remains_bounded_and_deterministic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    candidates = [
        activation_candidate_from_episode(
            _episode(f"episode-{i:04d}", f"Project B considered cache policy option {i}.")
        )
        for i in range(1_000)
    ]
    config = ActivationConfig(retrieval_threshold=-10)
    arguments = {
        "candidates": candidates,
        "cue": RetrievalCue(text="project B cache policy"),
        "references": {},
        "as_of": _T + timedelta(hours=1),
        "config": config,
        "limit": 50,
    }
    calls = 0
    original = activation_module._collapse_reason

    def counted(*args: object, **kwargs: object) -> object:
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(activation_module, "_collapse_reason", counted)
    first = ACTRDeclarativeActivator().rank(**arguments)
    assert calls <= 50 * 50
    second = ACTRDeclarativeActivator().rank(**arguments)
    assert len(first) == 50
    assert [item.memory.memory_key for item in first] == [item.memory.memory_key for item in second]


@pytest.mark.xfail(
    strict=True,
    reason="Known 0.20.4 release blocker: similar recent episodes crowd out direct evidence",
)
def test_direct_incident_evidence_survives_a_crowded_recall_limit() -> None:
    recent = _T + timedelta(days=14)
    notes = [
        activation_candidate_from_episode(
            replace(
                _episode(
                    f"note-{index:02}",
                    f"project-000: Engineering note {index}: routine documentation "
                    f"review for component {index % 17}.",
                ),
                started_at=recent,
                ended_at=recent,
                created_at=recent,
                updated_at=recent,
            )
        )
        for index in range(30)
    ]
    incident = activation_candidate_from_episode(
        _episode(
            "incident",
            "project-000: An expired database connection pool caused intermittent "
            "recall failures during deployment; restarting workers restored service.",
        )
    )
    results = ACTRDeclarativeActivator().rank(
        candidates=[*notes, incident],
        cue=RetrievalCue(
            text="project-000 recall deployment incident database connection failures"
        ),
        references={},
        as_of=_T + timedelta(days=16),
        config=ActivationConfig(retrieval_threshold=-10),
        limit=10,
    )
    assert any(item.memory.memory_key == "incident" for item in results)
