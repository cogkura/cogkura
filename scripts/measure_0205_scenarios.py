"""Paired read-only retrieval timings with per-operation SQLite state verification."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import math
import platform
import sqlite3
import statistics
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlite_retrieval_state import _logical_state

import cogkura
from cogkura import EmbeddedMemory, MemoryAssessmentFlag, ObservationInput

T = datetime(2026, 1, 1, tzinfo=UTC)
TENANT = "0205-performance"


async def build(path: Path) -> None:
    if path.exists():
        raise FileExistsError(path)
    async with await EmbeddedMemory.open(path) as memory:
        for subject, statements in (
            ("workflow", ("Synthetic releases use a staging gate before deployment.",)),
            (
                "conflict",
                (
                    "Release requires approval before deployment.",
                    "Release does not require approval before deployment.",
                ),
            ),
        ):
            for i, statement in enumerate(statements):
                at = T + timedelta(minutes=45 * i)
                await memory.observe(
                    ObservationInput(
                        tenant_id=TENANT,
                        subject_id=subject,
                        source_namespace="perf",
                        source_record_id=f"{subject}-{i}",
                        content=statement,
                        observed_at=at,
                    )
                )
                await memory.process(tenant_id=TENANT, subject_id=subject, as_of=at)


def _summary(samples: list[float]) -> dict[str, Any]:
    return {
        "count": len(samples),
        "median": statistics.median(samples),
        "p95": sorted(samples)[math.ceil(len(samples) * 0.95) - 1],
        "max": max(samples),
        "samples": samples,
    }


async def measure(path: Path, count: int) -> dict[str, Any]:
    state = _logical_state(path)
    version = cogkura.__version__
    output: dict[str, Any] = {
        "core_version": version,
        "distribution_version": importlib.metadata.version("cogkura"),
        "module": cogkura.__file__,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "sqlite": sqlite3.sqlite_version,
        "driver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "database_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "cases": {},
    }
    scenarios = (
        ("ordinary_recall", "conflict", "release approval", False, False),
        (
            "workflow_prepare",
            "workflow",
            "What gate do synthetic releases use before deployment?",
            True,
            False,
        ),
        (
            "conflicting_prepare",
            "conflict",
            "Does release require approval before deployment?",
            True,
            False,
        ),
        (
            "historical_prepare",
            "workflow",
            "What gate did synthetic releases use before deployment?",
            True,
            True,
        ),
    )
    async with await EmbeddedMemory.open(path) as memory:
        for name, subject, query, prepare, snapshot in scenarios:
            kwargs = dict(tenant_id=TENANT, subject_id=subject, as_of=T + timedelta(hours=2))
            if hasattr(cogkura, "TemporalRetrievalIntent") and name in {
                "workflow_prepare",
                "conflicting_prepare",
            }:
                query = cogkura.RetrievalCue(
                    text="What gate do synthetic releases use?"
                    if name == "workflow_prepare"
                    else "release approval",
                    temporal_intent=cogkura.TemporalRetrievalIntent.WORKFLOW_ORDER,
                )
            if snapshot:
                kwargs["valid_at"] = T
            durations: list[float] = []
            signature = None
            for _ in range(count):
                start = time.perf_counter()
                result = (
                    await memory.prepare_context(query, **kwargs)
                    if prepare
                    else await memory.recall(query, **kwargs)
                )
                durations.append(time.perf_counter() - start)
                if prepare:
                    flags = [flag.value for flag in result.assessment.flags]
                    results = result.recall_results
                    provenance = repr(await memory.resolve_provenance(result))
                    expected_missing = name != "workflow_prepare" or version == "0.20.4"
                    assert (
                        MemoryAssessmentFlag.MISSING_KNOWLEDGE in result.assessment.flags
                    ) == expected_missing
                    rendered = result.render()
                else:
                    flags, results, rendered, provenance = [], result, "", ""
                statements = [item.memory.statement for item in results]
                assert statements and all(item.memory.subject_id == subject for item in results)
                if name == "ordinary_recall":
                    assert len(statements) == 2
                if name == "workflow_prepare":
                    assert any("staging gate" in statement for statement in statements)
                actual = {
                    "statements": statements,
                    "flags": flags,
                    "rendered": rendered,
                    "provenance": provenance,
                    "scores": [item.score for item in results],
                    "reasons": [item.reason for item in results],
                }
                if signature is None:
                    signature = actual
                elif signature != actual:
                    raise RuntimeError(f"{name}: output changed between samples")
                if _logical_state(path) != state:
                    raise RuntimeError(f"{name}: logical state changed after timed operation")
            output["cases"][name] = {
                "timing_seconds": _summary(durations),
                "per_operation_state_checks": count,
                "output": signature,
            }
    assert _logical_state(path) == state
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.build:
        asyncio.run(build(args.database))
    else:
        if args.samples < 1 or not args.output:
            parser.error("measurement requires a positive sample count and --output")
        args.output.write_text(
            json.dumps(asyncio.run(measure(args.database, args.samples)), indent=2) + "\n"
        )


if __name__ == "__main__":
    main()
