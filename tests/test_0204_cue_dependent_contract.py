"""Held-out cue and activation controls, fixed before any M2.1 calibration."""

from dataclasses import replace
from datetime import timedelta

import pytest
from test_0204_collapse_baseline import _T, _episode
from test_working_memory_chunking import _T0 as _SHOP_T0
from test_working_memory_chunking import _episode as _shop_episode
from test_working_memory_chunking import _semantic as _shop_semantic

from cogkura import Memory, ObservationInput
from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    activation_candidate_from_episode,
    activation_candidate_from_semantic,
)
from cogkura.models import (
    ActivationConfig,
    ActivationReferenceTrace,
    RetrievalCue,
    SemanticCardinality,
)


def _rank_distinctive(query: str, statement: str) -> list[str]:
    recent = _T + timedelta(days=14)
    notes = [
        activation_candidate_from_episode(
            replace(
                _episode(f"routine-{index:03}", f"Repository routine maintenance note {index}."),
                started_at=recent,
                ended_at=recent,
                created_at=recent,
                updated_at=recent,
            )
        )
        for index in range(30)
    ]
    target = activation_candidate_from_episode(_episode("target", statement))
    results = ACTRDeclarativeActivator().rank(
        candidates=[*notes, target],
        cue=RetrievalCue(text=query),
        references={},
        as_of=_T + timedelta(days=16),
        config=ActivationConfig(retrieval_threshold=-10),
        limit=10,
    )
    return [result.memory.memory_key for result in results]


@pytest.mark.xfail(strict=True, reason="M2.1 bounded cue retrieval remains unresolved")
@pytest.mark.parametrize(
    ("query", "statement"),
    [
        (
            "repository release approval database migration two reviewers",
            "Repository release approval for database migration requires two reviewers.",
        ),
        (
            "repository stock reconciliation warehouse inventory discrepancy",
            "Repository stock reconciliation identified a warehouse inventory discrepancy.",
        ),
    ],
    ids=["release-approval", "stock-reconciliation"],
)
def test_distinctive_cue_recovers_older_independent_evidence(query: str, statement: str) -> None:
    assert "target" in _rank_distinctive(query, statement)


def test_equal_cue_match_preserves_accessibility_order() -> None:
    recent = _T + timedelta(days=14)
    old = activation_candidate_from_episode(_episode("older", "Repository uses purple storage."))
    new = activation_candidate_from_episode(
        replace(
            _episode("newer", "Repository uses purple storage."),
            started_at=recent,
            ended_at=recent,
            created_at=recent,
            updated_at=recent,
        )
    )
    results = ACTRDeclarativeActivator().rank(
        candidates=[old, new],
        cue=RetrievalCue(text="repository purple storage"),
        references={},
        as_of=_T + timedelta(days=16),
        config=ActivationConfig(retrieval_threshold=-10),
        limit=2,
    )
    assert [item.memory.memory_key for item in results] == ["newer", "older"]


@pytest.mark.parametrize("limit", [1, 2, 3])
def test_subject_only_cue_preserves_activation_and_result_limit(limit: int) -> None:
    candidates = []
    for index in range(3):
        at = _T + timedelta(days=index)
        candidates.append(
            activation_candidate_from_episode(
                replace(
                    _episode(f"item-{index}", f"Unrelated memory {index}."),
                    started_at=at,
                    ended_at=at,
                    created_at=at,
                    updated_at=at,
                )
            )
        )
    results = ACTRDeclarativeActivator().rank(
        candidates=candidates,
        cue=RetrievalCue(subject_id="project-b"),
        references={},
        as_of=_T + timedelta(days=16),
        config=ActivationConfig(retrieval_threshold=-10),
        limit=limit,
    )
    assert [item.memory.memory_key for item in results] == ["item-2", "item-1", "item-0"][:limit]


def test_equal_cue_match_preserves_recorded_use_influence() -> None:
    first = activation_candidate_from_episode(
        _episode("unreferenced", "Repository uses purple storage.")
    )
    used = activation_candidate_from_episode(
        _episode("referenced", "Repository uses purple storage.")
    )
    as_of = _T + timedelta(days=16)
    results = ACTRDeclarativeActivator().rank(
        candidates=[first, used],
        cue=RetrievalCue(text="repository purple storage"),
        references={
            used.identity: (ActivationReferenceTrace(referenced_at=as_of - timedelta(hours=1)),)
        },
        as_of=as_of,
        config=ActivationConfig(retrieval_threshold=-10),
        limit=2,
    )
    assert [item.memory.memory_key for item in results] == ["referenced", "unreferenced"]


def test_unmatched_query_padding_does_not_erase_strong_accessibility() -> None:
    as_of = _T + timedelta(days=16)
    accessible = activation_candidate_from_episode(
        _episode("accessible", "connected association meaningful evidence")
    )
    direct = activation_candidate_from_episode(_episode("direct", "alpha bravo charlie delta echo"))
    references = {
        accessible.identity: (
            ActivationReferenceTrace(referenced_at=as_of - timedelta(hours=1), weight=100),
        )
    }
    query = "alpha bravo charlie delta echo " + " ".join(
        f"irrelevanttoken{index}" for index in range(100)
    )
    results = ACTRDeclarativeActivator().rank(
        candidates=[accessible, direct],
        cue=RetrievalCue(text=query),
        references=references,
        as_of=as_of,
        config=ActivationConfig(retrieval_threshold=-10),
        limit=2,
    )
    assert [item.memory.memory_key for item in results] == ["accessible", "direct"]


def test_repeating_identical_query_terms_does_not_inflate_activation() -> None:
    target = activation_candidate_from_episode(_episode("target", "alpha bravo charlie"))
    activator = ACTRDeclarativeActivator()
    args = {
        "candidates": [target],
        "references": {},
        "as_of": _T + timedelta(days=16),
        "config": ActivationConfig(retrieval_threshold=-10),
        "limit": 1,
    }
    single = activator.rank(cue=RetrievalCue(text="alpha bravo charlie"), **args)
    repeated = activator.rank(
        cue=RetrievalCue(text="alpha bravo charlie alpha bravo charlie"), **args
    )
    assert single[0].activation == repeated[0].activation


def test_deeply_inaccessible_exact_match_still_respects_threshold() -> None:
    target = activation_candidate_from_episode(_episode("target", "alpha bravo charlie"))
    results = ACTRDeclarativeActivator().rank(
        candidates=[target],
        cue=RetrievalCue(text="alpha bravo charlie"),
        references={},
        as_of=_T + timedelta(days=730),
        config=ActivationConfig(),
        limit=1,
    )
    assert results == []


@pytest.mark.xfail(strict=True, reason="M2.1 unrelated population inflates cue activation")
def test_entirely_unrelated_population_does_not_inflate_activation() -> None:
    target = activation_candidate_from_episode(_episode("target", "alpha bravo charlie delta"))
    activator = ACTRDeclarativeActivator()
    activations = []
    for count in (1, 100):
        distractors = [
            activation_candidate_from_episode(
                _episode(f"note-{index}", f"unrelated{index} othergarbage{index}")
            )
            for index in range(count)
        ]
        rows = activator.rank(
            candidates=[target, *distractors],
            cue=RetrievalCue(text="alpha bravo charlie delta epsilon"),
            references={},
            as_of=_T + timedelta(days=16),
            config=ActivationConfig(retrieval_threshold=-10),
            limit=200,
        )
        activations.append(
            next(row.activation for row in rows if row.memory.memory_key == "target")
        )
    assert activations[0] == pytest.approx(activations[1])


@pytest.mark.xfail(strict=True, reason="M2.1 population growth changes threshold eligibility")
def test_unrelated_population_does_not_change_threshold_eligibility() -> None:
    target = activation_candidate_from_episode(_episode("target", "alpha bravo charlie delta"))
    eligible = []
    for count in (1, 100):
        distractors = [
            activation_candidate_from_episode(
                _episode(f"note-{index}", f"unrelated{index} othergarbage{index}")
            )
            for index in range(count)
        ]
        results = ACTRDeclarativeActivator().rank(
            candidates=[target, *distractors],
            cue=RetrievalCue(text="alpha bravo charlie delta epsilon"),
            references={},
            as_of=_T + timedelta(days=16),
            config=ActivationConfig(retrieval_threshold=-3.07),
            limit=200,
        )
        eligible.append(any(item.memory.memory_key == "target" for item in results))
    assert eligible[0] == eligible[1]


@pytest.mark.xfail(strict=True, reason="Incidental shared words change target activation")
def test_unrelated_shared_word_does_not_change_target_activation() -> None:
    target = activation_candidate_from_episode(_episode("target", "alpha bravo charlie delta"))
    activations = []
    for count in (1, 100):
        unrelated = [
            activation_candidate_from_episode(_episode(f"noise-{i}", f"alpha unrelated item{i}"))
            for i in range(count)
        ]
        results = ACTRDeclarativeActivator().rank(
            candidates=[target, *unrelated],
            cue=RetrievalCue(text="alpha bravo charlie delta epsilon"),
            references={},
            as_of=_T + timedelta(days=16),
            config=ActivationConfig(retrieval_threshold=-10),
            limit=200,
        )
        activations.append(
            next(item.activation for item in results if item.memory.memory_key == "target")
        )
    assert activations[0] == pytest.approx(activations[1], abs=1e-12)


@pytest.mark.xfail(strict=True, reason="Activation coverage still uses population-relative IDF")
def test_activation_coverage_diagnostic_matches_population_stable_input() -> None:
    target = activation_candidate_from_episode(_episode("target", "alpha bravo charlie delta"))
    distractors = [
        activation_candidate_from_episode(_episode(f"noise-{i}", f"alpha unrelated item{i}"))
        for i in range(30)
    ]
    rows = ACTRDeclarativeActivator().rank(
        candidates=[target, *distractors],
        cue=RetrievalCue(text="alpha bravo charlie delta epsilon"),
        references={},
        as_of=_T + timedelta(days=16),
        config=ActivationConfig(retrieval_threshold=-10),
        limit=100,
    )
    result = next(item for item in rows if item.memory.memory_key == "target")
    assert result.diagnostics is not None
    assert result.diagnostics.text_coverage == pytest.approx(0.8)
    assert result.diagnostics.accessibility_partial == pytest.approx(-0.2)


@pytest.mark.xfail(strict=True, reason="Unrelated population reverses fixed candidate ranking")
def test_unrelated_population_does_not_reverse_existing_candidate_order() -> None:
    fixed = [
        activation_candidate_from_episode(_episode("a", "alpha")),
        activation_candidate_from_episode(_episode("b", "alpha bravo filler0 filler1 filler2")),
    ]
    orderings = []
    for count in (1, 100):
        distractors = [
            activation_candidate_from_episode(
                _episode(f"noise-{index}", f"unrelated{index} othergarbage{index}")
            )
            for index in range(count)
        ]
        results = ACTRDeclarativeActivator().rank(
            candidates=[*fixed, *distractors],
            cue=RetrievalCue(text="alpha bravo charlie delta epsilon"),
            references={},
            as_of=_T + timedelta(days=16),
            config=ActivationConfig(retrieval_threshold=-10),
            limit=200,
        )
        orderings.append(
            [item.memory.memory_key for item in results if item.memory.memory_key in {"a", "b"}]
        )
    assert orderings[0] == orderings[1]


@pytest.mark.xfail(strict=True, reason="Unrelated shared words reverse fixed candidate ranking")
@pytest.mark.parametrize(
    ("first", "second", "common_word"),
    [("alpha", "bravo filler0 filler1", "alpha"), ("bravo", "charlie filler0 filler1", "bravo")],
    ids=["alpha-token", "bravo-token"],
)
def test_unrelated_shared_word_does_not_reverse_existing_candidate_order(
    first: str, second: str, common_word: str
) -> None:
    # The added records share a word only; they carry no entity associations.
    fixed = [
        activation_candidate_from_episode(_episode("a", first)),
        activation_candidate_from_episode(_episode("b", second)),
    ]
    orderings = []
    for count in (1, 100):
        unrelated = [
            activation_candidate_from_episode(
                _episode(f"noise-{i}", f"{common_word} unrelated item{i}")
            )
            for i in range(count)
        ]
        results = ACTRDeclarativeActivator().rank(
            candidates=[*fixed, *unrelated],
            cue=RetrievalCue(text="alpha bravo charlie delta epsilon"),
            references={},
            as_of=_T + timedelta(days=16),
            config=ActivationConfig(retrieval_threshold=-10),
            limit=200,
        )
        orderings.append(
            [item.memory.memory_key for item in results if item.memory.memory_key in {"a", "b"}]
        )
    assert orderings[0] == orderings[1]


@pytest.mark.asyncio
async def test_out_of_scope_growth_does_not_change_scoped_target_activation() -> None:
    memory = Memory(activation_config=ActivationConfig(retrieval_threshold=-10))
    await memory.observe(
        ObservationInput(
            tenant_id="tenant",
            subject_id="project-b",
            source_namespace="fixture",
            source_record_id="target",
            content="alpha bravo charlie delta",
            observed_at=_T,
            metadata={"conversation_id": "target"},
        )
    )
    await memory.encode_episodes(tenant_id="tenant", as_of=_T + timedelta(days=1))

    async def target_activation() -> float:
        results = await memory.recall(
            "alpha bravo charlie delta epsilon",
            tenant_id="tenant",
            subject_id="project-b",
            as_of=_T + timedelta(days=16),
            limit=100,
        )
        assert len(results) == 1
        return results[0].activation

    before = await target_activation()
    for index in range(20):
        await memory.observe(
            ObservationInput(
                tenant_id="tenant",
                subject_id="project-other",
                source_namespace="fixture",
                source_record_id=f"other-{index}",
                content=f"alpha unrelated{index} othergarbage{index}",
                observed_at=_T,
                metadata={"conversation_id": f"other-{index}"},
            )
        )
    await memory.encode_episodes(tenant_id="tenant", as_of=_T + timedelta(days=1))
    assert await target_activation() == pytest.approx(before)


def test_rare_irrelevant_word_does_not_replace_multiple_relevant_cues() -> None:
    target = activation_candidate_from_episode(
        _episode("target", "Repository release approval requires reviewers.")
    )
    distractor = activation_candidate_from_episode(
        _episode("distractor", "Xenon is a gas used in a laboratory lamp.")
    )
    results = ACTRDeclarativeActivator().rank(
        candidates=[target, distractor],
        cue=RetrievalCue(text="xenon repository release approval reviewers"),
        references={},
        as_of=_T + timedelta(days=16),
        config=ActivationConfig(retrieval_threshold=-10),
        limit=2,
    )
    assert results[0].memory.memory_key == "target"


@pytest.mark.xfail(strict=True, reason="M2.1 bounded cue retrieval remains unresolved")
def test_distinctive_cue_recovers_older_semantic_evidence() -> None:
    recent = _SHOP_T0 + timedelta(days=14)
    notes = [
        activation_candidate_from_episode(
            replace(
                _shop_episode(
                    episode_id=f"note-id-{index}",
                    memory_key=f"note-{index}",
                    statement=f"Repository routine maintenance note {index}.",
                    observation_id=f"observation-{index}",
                ),
                started_at=recent,
                ended_at=recent,
                created_at=recent,
                updated_at=recent,
            )
        )
        for index in range(30)
    ]
    fact = activation_candidate_from_semantic(
        _shop_semantic(
            semantic_id="semantic-privacy",
            memory_key="semantic-privacy",
            statement="Repository privacy retention requires encrypted archive deletion.",
            predicate="privacy_retention",
            object_value="encrypted archive deletion",
            slot_key="slot:privacy_retention",
            cardinality=SemanticCardinality.ONE,
        )
    )
    results = ACTRDeclarativeActivator().rank(
        candidates=[*notes, fact],
        cue=RetrievalCue(text="repository privacy retention encrypted archive deletion"),
        references={},
        as_of=_SHOP_T0 + timedelta(days=16),
        config=ActivationConfig(retrieval_threshold=-10),
        limit=10,
    )
    assert any(item.memory.memory_key == "semantic-privacy" for item in results)
