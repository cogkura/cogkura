"""Measure an isolated M2.1b candidate; never imports experimental code itself.

Place the desired experimental source tree first on PYTHONPATH and supply its
fixed sweep factor as a label. This is a diagnostic, not a benchmark.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

from run_software_project_workload import _T as SCALE_TIME
from run_software_project_workload import _TENANT
from sqlite_retrieval_state import _logical_state
from test_0204_collapse_baseline import _T as TEST_TIME
from test_0204_collapse_baseline import _episode

from cogkura import ActivationConfig, EmbeddedMemory
from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    activation_candidate_from_episode,
)
from cogkura.models import RetrievalCue


async def measure(database: Path, factor: float) -> dict[str, object]:
    if not database.is_file():
        raise FileNotFoundError(database)
    before = _logical_state(database)
    result: dict[str, object] = {"factor": factor}
    scale: dict[str, object] = {}
    queries = (
        (
            "incident",
            "project-000 recall deployment incident database connection failures",
            "An expired database connection pool",
        ),
        (
            "migration",
            "project-000 migration rollout deployment pipeline",
            "deployment pipeline now verifies migration completion",
        ),
    )
    for threshold in (-10.0, -3.0, -2.0):
        async with await EmbeddedMemory.open(
            database, activation_config=ActivationConfig(retrieval_threshold=threshold)
        ) as memory:
            for label, query, needle in queries:
                rows = await memory.recall(
                    query,
                    tenant_id=_TENANT,
                    subject_id="project-000",
                    as_of=SCALE_TIME + timedelta(days=16),
                    limit=500,
                )
                match = next(
                    (
                        (i, row)
                        for i, row in enumerate(rows, 1)
                        if needle.lower() in row.memory.statement.lower()
                    ),
                    None,
                )
                scale[f"{label}:{threshold}"] = {
                    "rank": match[0] if match else None,
                    "activation": match[1].activation if match else None,
                }
    result["scale"] = scale

    recent = TEST_TIME + timedelta(days=14)
    notes = [
        activation_candidate_from_episode(
            replace(
                _episode(
                    f"note-{i:02}",
                    f"project-000: Engineering note {i}: routine documentation "
                    f"review for component {i % 17}.",
                ),
                started_at=recent,
                ended_at=recent,
                created_at=recent,
                updated_at=recent,
            )
        )
        for i in range(30)
    ]
    incident = activation_candidate_from_episode(
        _episode(
            "incident",
            "project-000: An expired database connection pool caused intermittent "
            "recall failures during deployment; restarting workers restored service.",
        )
    )
    rows = ACTRDeclarativeActivator().rank(
        candidates=[*notes, incident],
        cue=RetrievalCue(
            text="project-000 recall deployment incident database connection failures"
        ),
        references={},
        as_of=TEST_TIME + timedelta(days=16),
        config=ActivationConfig(retrieval_threshold=-10.0),
        limit=50,
    )
    result["small_incident_rank"] = next(
        (i for i, row in enumerate(rows, 1) if row.memory.memory_key == "incident"), None
    )
    if _logical_state(database) != before:
        raise RuntimeError("Sensitivity investigation changed SQLite state")
    result["state_unchanged"] = True
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument(
        "--factor", type=float, required=True, help="Label for the isolated variant"
    )
    args = parser.parse_args()
    print(json.dumps(asyncio.run(measure(args.database, args.factor)), sort_keys=True))


if __name__ == "__main__":
    main()
