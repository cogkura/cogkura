"""Reproduce how fixed-time distractor populations affect cue ranking.

This is a synthetic, in-memory characterization; it performs no timed or
persistent operations and changes no production retrieval settings.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import MappingProxyType

from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    activation_candidate_from_episode,
)
from cogkura.models import (
    ActivationConfig,
    ActivationReferenceTrace,
    EpisodeEvidenceInput,
    RetrievalCue,
    StoredEpisode,
)

_T = datetime(2026, 11, 30, tzinfo=UTC)
_QUERY = "project-000 recall deployment incident database connection failures"


def _episode(key: str, statement: str) -> StoredEpisode:
    return StoredEpisode(
        id=key,
        tenant_id="synthetic",
        subject_id="project-000",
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


def characterize() -> list[dict[str, object]]:
    output = []
    recent = _T + timedelta(days=14)
    target = activation_candidate_from_episode(
        _episode(
            "incident",
            "project-000: An expired database connection pool caused intermittent "
            "recall failures during deployment; restarting workers restored service.",
        )
    )
    for population in (10, 50, 100, 250, 500):
        notes = [
            activation_candidate_from_episode(
                replace(
                    _episode(
                        f"note-{index:04}",
                        f"project-000: Engineering note {index}: routine documentation "
                        f"review for component {index % 17}.",
                    ),
                    started_at=recent,
                    ended_at=recent,
                    created_at=recent,
                    updated_at=recent,
                )
            )
            for index in range(population)
        ]
        for idf in (True, False):
            config = ActivationConfig(retrieval_threshold=-10, enable_candidate_idf=idf)
            rows = ACTRDeclarativeActivator().rank(
                candidates=[*notes, target],
                cue=RetrievalCue(text=_QUERY),
                references={},
                as_of=_T + timedelta(days=16),
                config=config,
                limit=1_000,
            )
            rank, result = next(
                (index, row)
                for index, row in enumerate(rows, 1)
                if row.memory.memory_key == "incident"
            )
            output.append(
                {
                    "distractors": population,
                    "candidate_idf": idf,
                    "rank": rank,
                    "activation": result.activation,
                    "rank_activation": result.diagnostics.rank_activation
                    if result.diagnostics
                    else None,
                    "query_coverage": result.diagnostics.text_coverage
                    if result.diagnostics
                    else None,
                    "above_default_threshold": result.activation
                    >= ActivationConfig().retrieval_threshold,
                }
            )
    return output


def characterize_frequency() -> list[dict[str, object]]:
    notes = [
        activation_candidate_from_episode(
            _episode(f"note-{index}", f"project-000: routine documentation note {index}.")
        )
        for index in range(20)
    ]
    target = activation_candidate_from_episode(
        _episode(
            "incident",
            "project-000: An expired database connection pool caused intermittent "
            "recall failures during deployment; restarting workers restored service.",
        )
    )
    as_of = _T + timedelta(days=16)
    observations = []
    for uses in (0, 1, 5, 20):
        references = {
            candidate.identity: tuple(
                ActivationReferenceTrace(referenced_at=as_of - timedelta(hours=1, seconds=index))
                for index in range(uses)
            )
            for candidate in notes
        }
        rows = ACTRDeclarativeActivator().rank(
            candidates=[*notes, target],
            cue=RetrievalCue(text=_QUERY),
            references=references,
            as_of=as_of,
            config=ActivationConfig(retrieval_threshold=-10),
            limit=100,
        )
        observations.append(
            {
                "recent_uses_per_note": uses,
                "target_rank": next(
                    index
                    for index, row in enumerate(rows, 1)
                    if row.memory.memory_key == "incident"
                ),
                "top_base_level": rows[0].components.base_level,
            }
        )
    return observations


def main() -> None:
    print(
        json.dumps({"population": characterize(), "frequency": characterize_frequency()}, indent=2)
    )


if __name__ == "__main__":
    main()
