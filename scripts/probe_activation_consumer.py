"""Pytest-only probe for the disposable working-memory compatibility fixture.

Set WM_PROBE_OUTPUT to a JSON output path. To replay a comparison, set
WM_PROBE_REFERENCE to a previous output and optionally set
WM_PROBE_ONLY_REFERENCE=1 and/or WM_PROBE_REPLACE=1. This diagnostic is not a
production selector and should only be used with synthetic test data.
"""

from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path
from typing import Any

from cogkura import Memory
from cogkura.models import RecallResult

_original_select = Memory._select_working_memory_from_results


def _identity(result: RecallResult) -> str:
    return f"{result.memory_kind.value}:{result.memory.memory_key}"


def _select_with_probe(self: Memory, **kwargs: Any) -> Any:
    candidates = list(kwargs["candidates"])
    rows = [
        {
            "id": _identity(result),
            "statement": result.memory.statement,
            "activation": result.activation,
            "score": result.score,
            "rank_activation": result.diagnostics.rank_activation if result.diagnostics else None,
        }
        for result in candidates
    ]
    Path(os.environ["WM_PROBE_OUTPUT"]).write_text(json.dumps(rows, indent=2) + "\n")
    reference_path = os.environ.get("WM_PROBE_REFERENCE")
    if reference_path:
        reference = json.loads(Path(reference_path).read_text())
        by_identity = {item["id"]: item for item in reference}
        if os.environ.get("WM_PROBE_ONLY_REFERENCE") == "1":
            candidates = [result for result in candidates if _identity(result) in by_identity]
        if os.environ.get("WM_PROBE_REPLACE") == "1":
            candidates = [
                replace(
                    result,
                    activation=by_identity[_identity(result)]["activation"],
                    score=by_identity[_identity(result)]["score"],
                )
                if _identity(result) in by_identity
                else result
                for result in candidates
            ]
        kwargs["candidates"] = candidates
    snapshot = _original_select(self, **kwargs)
    selected = [
        {
            "chunk_type": item.chunk.chunk_type.value if item.chunk else None,
            "statement": item.recall.memory.statement,
            "activation_score": item.components.activation,
            "goal_relevance": item.components.goal_relevance,
            "final_score": item.components.final_score,
        }
        for item in snapshot.items
    ]
    print("WM_PROBE_SELECTED", json.dumps(selected))
    return snapshot


def pytest_configure() -> None:
    Memory._select_working_memory_from_results = _select_with_probe  # type: ignore[method-assign]
