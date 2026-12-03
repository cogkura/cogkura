"""Evaluate fixed synthetic CA4 holdouts against one isolated source tree.

Run with the chosen Core source and ``tests`` on PYTHONPATH. These fixtures
were fixed after the original incident comparison and are not tuning inputs.
They do not replace backend, historical, association, or performance tests.
"""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from test_retrieval_eligibility_ranking import _T1, _episode, _semantic

from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    activation_candidate_from_episode,
    activation_candidate_from_semantic,
)
from cogkura.models import ActivationConfig, RetrievalCue, SemanticMemoryStatus, SemanticPolarity


def _measure(
    name: str, scope: str, query: str, candidates: list[Any], noise: str
) -> dict[str, Any]:
    results_by_size = []
    for count in (1, 40):
        distractors = [
            activation_candidate_from_episode(
                replace(
                    _episode(
                        episode_id=f"{name}-noise-{index}",
                        memory_key=f"noise-{index}",
                        statement=f"{scope}: {noise} unrelated item{index}.",
                    ),
                    subject_id=scope,
                )
            )
            for index in range(count)
        ]
        results = ACTRDeclarativeActivator().rank(
            candidates=[*candidates, *distractors],
            cue=RetrievalCue(text=query, subject_id=scope),
            references={},
            as_of=_T1,
            config=ActivationConfig(retrieval_threshold=-10, enable_duplicate_collapse=True),
            limit=100,
            subject_id=scope,
        )
        fixed = [item for item in results if item.memory.memory_key in {"a", "b"}]
        results_by_size.append(
            {
                "count": count,
                "order": [item.memory.memory_key for item in fixed],
                "activation": {item.memory.memory_key: item.activation for item in fixed},
                "rank_activation": {
                    item.memory.memory_key: item.diagnostics.rank_activation
                    for item in fixed
                    if item.diagnostics is not None
                },
            }
        )
    return {"case": name, "scope": scope, "observations": results_by_size}


def main() -> None:
    scope_a = "project-iris"
    episodic = [
        activation_candidate_from_episode(
            replace(
                _episode(
                    episode_id="iris-a",
                    memory_key="a",
                    statement=f"{scope_a}: archive quota warning.",
                ),
                subject_id=scope_a,
            )
        ),
        activation_candidate_from_episode(
            replace(
                _episode(
                    episode_id="iris-b",
                    memory_key="b",
                    statement=f"{scope_a}: archive operator note.",
                ),
                subject_id=scope_a,
            )
        ),
    ]
    scope_b = "workspace-cedar"
    semantic_a = _semantic(
        semantic_id="cedar-a",
        memory_key="a",
        statement=f"{scope_b}: retention policy requires encrypted backups.",
        status=SemanticMemoryStatus.ACTIVE,
        predicate="retention_policy",
        object_value="encrypted backups",
    )
    semantic_b = _semantic(
        semantic_id="cedar-b",
        memory_key="b",
        statement=f"{scope_b}: retention policy does not require encrypted backups.",
        status=SemanticMemoryStatus.ACTIVE,
        predicate="retention_policy",
        object_value="encrypted backups",
    )
    semantic = [
        activation_candidate_from_semantic(replace(semantic_a, subject_id=scope_b)),
        activation_candidate_from_semantic(
            replace(semantic_b, subject_id=scope_b, polarity=SemanticPolarity.DENY)
        ),
    ]
    reports = [
        _measure("episodic", scope_a, "project iris archive quota warning", episodic, "archive"),
        _measure(
            "semantic",
            scope_b,
            "workspace cedar retention policy encrypted backups",
            semantic,
            "retention",
        ),
    ]
    print(json.dumps(reports, indent=2, sort_keys=True))
    for report in reports:
        small, large = report["observations"]
        if len(small["order"]) != 2 or small["order"] != large["order"]:
            raise SystemExit(f"CA4 holdout failed: {report['case']}")


if __name__ == "__main__":
    main()
