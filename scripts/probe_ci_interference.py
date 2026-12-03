"""Pytest probe for the synthetic transient-interference control only."""

from __future__ import annotations

import json
import os
from typing import Any

import cogkura.algorithms.activation as activation
from cogkura import Memory

_original_entities = activation._seed_entity_ids_from_text
_original_tags = activation._seed_tag_tokens_from_text
_original_inspect = Memory.inspect_recall


def _entities(*args: Any, **kwargs: Any) -> tuple[str, ...]:
    discovered = _original_entities(*args, **kwargs)
    override = os.environ.get("CI_FIXED_ENTITIES")
    result = tuple(json.loads(override)) if override is not None else discovered
    print(
        "CI_CUES", json.dumps({"kind": "entities", "discovered": discovered, "effective": result})
    )
    return result


def _tags(*args: Any, **kwargs: Any) -> tuple[str, ...]:
    discovered = _original_tags(*args, **kwargs)
    override = os.environ.get("CI_FIXED_TAGS")
    result = tuple(json.loads(override)) if override is not None else discovered
    print("CI_CUES", json.dumps({"kind": "tags", "discovered": discovered, "effective": result}))
    return result


async def _inspect(self: Memory, query: Any, *args: Any, **kwargs: Any) -> Any:
    result = await _original_inspect(self, query, *args, **kwargs)
    rows = []
    for item in (*result.returned, *result.rejected):
        diagnostics = item.diagnostics
        rows.append(
            {
                "kind": item.memory_kind.value,
                "statement": item.memory.statement,
                "disposition": item.disposition.value,
                "activation": item.activation,
                "base": item.components.base_level,
                "spreading": item.components.spreading,
                "partial": item.components.partial_match,
                "interference": item.components.interference,
                "rank_before": item.rank_before_interference,
                "rank_after": item.rank_after_interference,
                "rank_activation": diagnostics.rank_activation if diagnostics else None,
                "rank_before_interference": diagnostics.rank_activation_before_interference
                if diagnostics
                else None,
                "cue_entity_count": diagnostics.cue_entity_count if diagnostics else None,
                "spread_sources": list(diagnostics.spread_sources) if diagnostics else [],
                "text_cue_fit": diagnostics.text_cue_fit if diagnostics else None,
            }
        )
    print("CI_INSPECTION", json.dumps({"query": str(query), "rows": rows}))
    return result


def pytest_configure() -> None:
    activation._seed_entity_ids_from_text = _entities  # type: ignore[assignment]
    activation._seed_tag_tokens_from_text = _tags  # type: ignore[assignment]
    Memory.inspect_recall = _inspect  # type: ignore[method-assign]
