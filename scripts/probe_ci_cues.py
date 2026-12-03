"""Trace synthetic cue construction before and after incidental population growth."""

from __future__ import annotations

import json
from dataclasses import asdict
from types import MappingProxyType
from typing import Any

from test_retrieval_eligibility_ranking import _T1, _episode

from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    _merge_seed_ids,
    _seed_entity_ids_from_text,
    _seed_tag_tokens_from_text,
    activation_candidate_from_episode,
)
from cogkura.algorithms.working_memory import (
    ApproximateTokenEstimator,
    DeterministicWorkingMemorySelector,
)
from cogkura.models import ActivationConfig, RetrievalCue, WorkingMemoryConfig


def _trace(kind: str, *, add_noise: bool, use_idf: bool) -> dict[str, Any]:
    target = activation_candidate_from_episode(
        _episode(
            episode_id="target", memory_key="target", statement="alpha bravo charlie delta epsilon"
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
    candidates = [target, noise] if add_noise else [target]
    cue = RetrievalCue(text="alpha bravo charlie delta epsilon")
    config = ActivationConfig(retrieval_threshold=-10, enable_candidate_idf=use_idf)
    entity_seeds = _seed_entity_ids_from_text(cue, candidates, config)
    tag_seeds = _seed_tag_tokens_from_text(cue, candidates, config)
    results = ACTRDeclarativeActivator().rank(
        candidates=candidates, cue=cue, references={}, as_of=_T1, config=config, limit=5
    )
    target_result = next(item for item in results if item.memory.memory_key == "target")
    diagnostics = target_result.diagnostics
    assert diagnostics is not None
    selection = DeterministicWorkingMemorySelector().select(
        candidates=results,
        goal=cue,
        tenant_id="company_123",
        subject_id="team",
        previous=None,
        as_of=_T1,
        config=WorkingMemoryConfig(max_items=2),
        token_estimator=ApproximateTokenEstimator(),
        activation_config=config,
    )
    return {
        "case": kind,
        "noise_added": add_noise,
        "idf_enabled": use_idf,
        "explicit_query": cue.text,
        "explicit_entity_ids": list(cue.entity_ids),
        "explicit_subject": cue.subject_id,
        "noise_entity_ids": list(entity_ids) if add_noise else [],
        "entity_seeds": list(entity_seeds),
        "tag_seeds": list(tag_seeds),
        "effective_entity_ids": list(_merge_seed_ids(entity_seeds, tag_seeds)),
        "target_activation": target_result.activation,
        "target_components": asdict(target_result.components),
        "target_rank_activation": diagnostics.rank_activation,
        "target_eligibility": diagnostics.eligibility.value,
        "target_soft_admitted": diagnostics.soft_admitted,
        "target_cue_entity_count": diagnostics.cue_entity_count,
        "target_spread_sources": list(diagnostics.spread_sources),
        "returned_order": [item.memory.memory_key for item in results],
        "working_memory": [item.recall.memory.memory_key for item in selection.items],
    }


def main() -> None:
    records = [
        _trace(kind, add_noise=add_noise, use_idf=use_idf)
        for kind in ("partial-entity", "exact-entity", "tag")
        for use_idf in (False, True)
        for add_noise in (False, True)
    ]
    print(json.dumps(records, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
