"""Small 0.20.4 baseline; verify SQLite state after every timed preparation.

This synthetic diagnostic is not the established 12,500-observation release gate.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

try:
    import resource
except ModuleNotFoundError:  # Windows
    resource = None  # type: ignore[assignment]

from sqlite_retrieval_state import _logical_state

from cogkura import ActivationConfig, EmbeddedMemory, ObservationInput


async def run(samples: int) -> dict[str, object]:
    if samples < 2:
        raise ValueError("at least two samples are required")
    at = datetime(2026, 1, 1, tzinfo=UTC)
    with tempfile.TemporaryDirectory(prefix="cogkura-evidence-baseline-") as directory:
        path = Path(directory) / "baseline.sqlite"
        async with await EmbeddedMemory.open(
            path, activation_config=ActivationConfig(retrieval_threshold=-10)
        ) as memory:
            for index in range(25):
                await memory.observe(
                    ObservationInput(
                        tenant_id="synthetic",
                        subject_id="project-b",
                        source_namespace="baseline",
                        source_record_id=f"note-{index}",
                        content=f"Project B deployment note {index} concerns cache review.",
                        observed_at=at + timedelta(seconds=index),
                    )
                )
            await memory.process(
                tenant_id="synthetic", subject_id="project-b", as_of=at + timedelta(hours=1)
            )
            query = "What cache policy did project B select?"
            kwargs = {
                "tenant_id": "synthetic",
                "subject_id": "project-b",
                "as_of": at + timedelta(days=1),
            }
            await memory.prepare_context(query, **kwargs)
            baseline = _logical_state(path)
            durations = []
            reference = None
            for _ in range(samples):
                started = time.perf_counter()
                context = await memory.prepare_context(query, **kwargs)
                durations.append(time.perf_counter() - started)
                if _logical_state(path) != baseline:
                    raise RuntimeError("SQLite logical state changed after a timed preparation")
                if reference is not None and context != reference:
                    raise RuntimeError("Fixed-state prepared context changed")
                reference = context
            assert reference is not None
            ordered = sorted(durations)
            return {
                "fixture": "25 synthetic observations, one subject, SQLite",
                "samples_seconds": durations,
                "median_seconds": statistics.median(durations),
                "p95_seconds": ordered[math.ceil(len(ordered) * 0.95) - 1],
                "candidate_count": reference.working_memory.candidate_count,
                "delivered_items": len(reference.items),
                "estimated_tokens": reference.estimated_tokens,
                "state_verified_after_each_sample": True,
                "peak_rss_platform_units": (
                    resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None
                ),
            }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=20)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.samples)), indent=2))


if __name__ == "__main__":
    main()
