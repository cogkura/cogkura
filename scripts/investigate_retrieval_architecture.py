"""Trace the disposable project fixture's incident recall and working memory.

Run against one isolated source tree at a time via PYTHONPATH. The fixture is
synthetic; output contains complete synthetic statements. This is an untimed
architecture diagnostic, not a production benchmark or parity claim.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

from probe_project_subject_scope import measure

from cogkura import Memory
from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    activation_candidate_from_episode,
)
from cogkura.models import (
    ActivationConfig,
    EpisodeEvidenceInput,
    RetrievalCue,
    StoredEpisode,
)

_NEEDLE = "An expired database connection pool caused intermittent recall failures"
_AT = datetime(2026, 11, 30, tzinfo=UTC)


def _episode(key: str, text: str) -> StoredEpisode:
    return StoredEpisode(
        id=key,
        tenant_id="tenant",
        subject_id="project-b",
        memory_key=key,
        statement=text,
        started_at=_AT,
        ended_at=_AT,
        confidence=0.9,
        importance=0.7,
        is_active=True,
        evidence=(
            EpisodeEvidenceInput(observation_id=key, observation_revision=1, sequence_number=0),
        ),
        entities=(),
        metadata={},
        created_at=_AT,
        updated_at=_AT,
    )


def _population_pairs() -> list[dict[str, Any]]:
    cases = (
        ("disjoint", "alpha", "alpha bravo filler0 filler1 filler2", "unrelated"),
        ("shared_token", "alpha", "bravo filler0 filler1", "alpha unrelated"),
        ("second_shared", "bravo", "charlie filler0 filler1", "bravo unrelated"),
    )
    outputs = []
    for name, first, second, noise in cases:
        for count in (1, 100):
            fixed = [
                activation_candidate_from_episode(_episode("a", first)),
                activation_candidate_from_episode(_episode("b", second)),
            ]
            distractors = [
                activation_candidate_from_episode(_episode(f"noise-{i}", f"{noise} item{i}"))
                for i in range(count)
            ]
            results = ACTRDeclarativeActivator().rank(
                candidates=[*fixed, *distractors],
                cue=RetrievalCue(text="alpha bravo charlie delta epsilon"),
                references={},
                as_of=_AT + timedelta(days=16),
                config=ActivationConfig(retrieval_threshold=-10),
                limit=200,
            )
            outputs.append(
                {
                    "case": name,
                    "noise_count": count,
                    "fixed": [
                        {
                            "key": item.memory.memory_key,
                            "activation": item.activation,
                            "rank_activation": item.diagnostics.rank_activation
                            if item.diagnostics
                            else None,
                        }
                        for item in results
                        if item.memory.memory_key in {"a", "b"}
                    ],
                }
            )
    return outputs


async def inspect() -> dict[str, Any]:
    original = Memory.recall
    captured: list[dict[str, Any]] = []

    async def instrumented(self: Memory, query: Any, *args: Any, **kwargs: Any) -> Any:
        results = await original(self, query, *args, **kwargs)
        if isinstance(query, str) and "recall deployment incident" in query:
            deep_kwargs = dict(kwargs)
            deep_kwargs["limit"] = 1000
            deep = await original(self, query, *args, **deep_kwargs)
            descriptions = []
            for rank, item in enumerate(deep, 1):
                if rank > 15 and _NEEDLE not in item.memory.statement:
                    continue
                diagnostic = item.diagnostics
                descriptions.append(
                    {
                        "rank": rank,
                        "kind": item.memory_kind.value,
                        "statement": item.memory.statement,
                        "activation": item.activation,
                        "presentation_score": item.score,
                        "base": item.components.base_level,
                        "spreading": item.components.spreading,
                        "partial": item.components.partial_match,
                        "rank_activation": diagnostic.rank_activation if diagnostic else None,
                        "coverage": diagnostic.text_coverage if diagnostic else None,
                        "cue_fit": diagnostic.text_cue_fit if diagnostic else None,
                    }
                )
            captured.append(
                {
                    "query": query,
                    "subject_id": kwargs.get("subject_id"),
                    "returned_count": len(results),
                    "deep_count": len(deep),
                    "ranked": descriptions,
                }
            )
        return results

    with patch.object(Memory, "recall", instrumented):
        report = await measure("memory")
    return {"retrievals": captured, "population_pairs": _population_pairs(), "workload": report}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(asyncio.run(inspect()), indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
