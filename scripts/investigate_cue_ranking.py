"""Characterize cue-ranking components on the existing Agent-scale fixture.

This diagnostic uses temporary configuration overrides and changes no
persistent state. Use a closed disposable fixture copy; it is not a benchmark.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import asdict
from datetime import timedelta
from pathlib import Path
from typing import Any

from run_software_project_workload import _T, _TENANT
from sqlite_retrieval_state import _logical_state

from cogkura import ActivationConfig, EmbeddedMemory, RetrievalContext

_QUERIES = (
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
_MODES: dict[str, dict[str, object]] = {
    "permissive": {"retrieval_threshold": -10.0},
    "default": {},
    "restrictive": {"retrieval_threshold": -2.0},
    "no_partial": {"retrieval_threshold": -10.0, "enable_partial_matching": False},
    "no_spreading": {"retrieval_threshold": -10.0, "enable_spreading_activation": False},
    "no_idf": {"retrieval_threshold": -10.0, "enable_candidate_idf": False},
    "no_precision": {"retrieval_threshold": -10.0, "enable_text_precision_matching": False},
    "no_implicit_entities": {"retrieval_threshold": -10.0, "enable_text_entity_seeding": False},
    "structured_context": {"retrieval_threshold": -10.0},
}


def _describe(record: Any, rank: int | None) -> dict[str, object]:
    diagnostic = record.diagnostics
    return {
        "memory_kind": record.memory_kind.value,
        "memory_key": record.memory.memory_key,
        "rank_in_eligible_results": rank,
        "activation": record.activation,
        "components": asdict(record.components),
        "rank_activation": diagnostic.rank_activation if diagnostic else None,
        "coverage": diagnostic.text_coverage if diagnostic else None,
        "cue_fit": diagnostic.text_cue_fit if diagnostic else None,
        "accessibility_partial": diagnostic.accessibility_partial if diagnostic else None,
        "ranking_partial": diagnostic.ranking_partial if diagnostic else None,
        "reference_count": diagnostic.reference_count if diagnostic else None,
        "matched_entities": diagnostic.matched_entities if diagnostic else None,
        "cue_entity_count": diagnostic.cue_entity_count if diagnostic else None,
        "eligibility": diagnostic.eligibility.value if diagnostic else None,
        "statement": record.memory.statement,
    }


async def characterize(database: Path, *, include_sweep: bool = False) -> dict[str, object]:
    if not database.is_file():
        raise FileNotFoundError(database)
    before = _logical_state(database)
    observations = []
    modes = dict(_MODES)
    if include_sweep:
        for penalty in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0):
            for threshold in (-10.0, -3.0):
                modes[f"penalty_{penalty}_threshold_{threshold}"] = {
                    "mismatch_penalty": penalty,
                    "retrieval_threshold": threshold,
                }
            modes[f"no_entities_penalty_{penalty}"] = {
                "mismatch_penalty": penalty,
                "retrieval_threshold": -10.0,
                "enable_text_entity_seeding": False,
            }
    for name, overrides in modes.items():
        config = ActivationConfig(**overrides)  # type: ignore[arg-type]
        async with await EmbeddedMemory.open(database, activation_config=config) as memory:
            for label, query, needle in _QUERIES:
                kwargs = {
                    "tenant_id": _TENANT,
                    "subject_id": "project-000",
                    "as_of": _T + timedelta(days=16),
                }
                if name == "structured_context":
                    kwargs["retrieval_context"] = RetrievalContext(
                        domain="deployment", activity="incident review"
                    )
                results = await memory.recall(query, **kwargs, limit=500)
                inspection = await memory.inspect_recall(query, **kwargs, limit=10)
                target = next(
                    (
                        (index, result)
                        for index, result in enumerate(results, 1)
                        if needle.casefold() in result.memory.statement.casefold()
                    ),
                    None,
                )
                inspected_target = next(
                    (
                        result
                        for result in (*inspection.returned, *inspection.rejected)
                        if needle.casefold() in result.memory.statement.casefold()
                    ),
                    None,
                )
                observations.append(
                    {
                        "mode": name,
                        "query": label,
                        "threshold": config.retrieval_threshold,
                        "eligible_returned_at_500": len(results),
                        "first": _describe(results[0], 1) if results else None,
                        "cutoff_at_10": _describe(results[9], 10) if len(results) >= 10 else None,
                        "target": _describe(target[1], target[0]) if target else None,
                        "target_disposition_at_10": inspected_target.disposition.value
                        if inspected_target
                        else "not_considered",
                        "target_when_ineligible": _describe(inspected_target, None)
                        if inspected_target and target is None
                        else None,
                    }
                )
    if _logical_state(database) != before:
        raise RuntimeError("Ranking characterization changed SQLite state")
    return {"fixture": str(database), "state_unchanged": True, "observations": observations}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--include-sweep", action="store_true")
    args = parser.parse_args()
    report = asyncio.run(characterize(args.database, include_sweep=args.include_sweep))
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {len(report['observations'])} observations; SQLite state unchanged.")  # type: ignore[arg-type]


if __name__ == "__main__":
    main()
