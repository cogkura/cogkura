"""Controlled cue-origin regressions with population IDF disabled."""

from __future__ import annotations

from types import MappingProxyType

import pytest
from test_retrieval_eligibility_ranking import _T1, _episode

from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    activation_candidate_from_episode,
)
from cogkura.models import ActivationConfig, RetrievalCue


@pytest.mark.xfail(strict=True, reason="Incidental candidate cues change target activation")
@pytest.mark.parametrize("kind", ["partial-entity", "exact-entity", "tag"])
def test_incidental_candidate_cue_does_not_change_target_activation(kind: str) -> None:
    target = activation_candidate_from_episode(
        _episode(
            episode_id="target",
            memory_key="target",
            statement="alpha bravo charlie delta epsilon",
        )
    )
    entity_ids = {
        "partial-entity": ("alpha-unrelated",),
        "exact-entity": ("alpha",),
        "tag": (),
    }[kind]
    metadata = MappingProxyType({"tags": ("alpha",)}) if kind == "tag" else None
    noise = activation_candidate_from_episode(
        _episode(
            episode_id="noise",
            memory_key="noise",
            statement="alpha unrelated stock",
            entity_ids=entity_ids,
            metadata=metadata,
        )
    )
    observations = []
    for candidates in ([target], [target, noise]):
        rows = ACTRDeclarativeActivator().rank(
            candidates=candidates,
            cue=RetrievalCue(text="alpha bravo charlie delta epsilon"),
            references={},
            as_of=_T1,
            config=ActivationConfig(retrieval_threshold=-10, enable_candidate_idf=False),
            limit=5,
        )
        result = next(item for item in rows if item.memory.memory_key == "target")
        assert result.diagnostics is not None
        observations.append((result.activation, result.diagnostics.cue_entity_count))
    assert observations[0] == pytest.approx(observations[1], abs=1e-12)
