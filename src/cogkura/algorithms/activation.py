"""ACT-R declarative activation for episodic and semantic memories."""

from __future__ import annotations

import math
import re
import unicodedata
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum
from typing import Protocol

from cogkura.algorithms.behavioral_competition import (
    BehavioralCompetitionPolicy,
    DeterministicBehavioralCompetitionPolicy,
    build_behavioral_query_scope,
)
from cogkura.algorithms.cognitive_traces import (
    activation_reference_traces_for_candidate,
    derive_episode_cognitive_traces,
    derive_semantic_cognitive_traces,
)
from cogkura.algorithms.competition import (
    CompetitionEvaluation,
    CompetitionMatcher,
    DeterministicCompetitionMatcher,
    apply_competition_pipeline,
    apply_inspection_competition,
    apply_inspection_interference_attribution,
)
from cogkura.algorithms.context_matching import ContextMatcher, DeterministicContextMatcher
from cogkura.algorithms.context_observability import (
    DeterministicRetrievalContextPolicy,
    apply_inspection_context_attribution,
    with_threshold_crossing,
)
from cogkura.algorithms.context_reinstatement import (
    ContextReinstatementPolicy,
    DeterministicContextReinstatementPolicy,
)
from cogkura.algorithms.inhibition_application import (
    DeterministicInhibitionScopeMatcher,
    apply_persistent_inhibition,
    assign_inhibition_ranks,
)
from cogkura.algorithms.interference_observability import summarize_retrieval_interference
from cogkura.algorithms.retrieval_features import (
    canonical_content_features,
    distinctive_content_features,
    feature_overlap,
    normalize_and_tokenize,
    predicate_content_features,
)
from cogkura.algorithms.semantic_support_context import (
    DeterministicSemanticSupportContextPolicy,
    SemanticSupportContextPolicy,
    SupportContextMatchCache,
)
from cogkura.algorithms.spreading import (
    DeterministicSpreadingActivator,
    SpreadingActivator,
    SpreadingMetadata,
)
from cogkura.exceptions import ValidationError
from cogkura.models import (
    ActivationCandidate,
    ActivationComponents,
    ActivationConfig,
    ActivationReferenceTrace,
    AssociationPath,
    CompetitionConfig,
    ContextMatch,
    ContextReinstatement,
    ContextReinstatementReason,
    InhibitionConfig,
    InhibitoryTrace,
    LearnedAssociation,
    MemoryIdentity,
    MemoryKind,
    RecallInspectionCandidate,
    RecallInspectionDisposition,
    RecallInspectionResult,
    RecallResult,
    RelationshipEdge,
    RelevanceTier,
    RetrievalCue,
    RetrievalDiagnostics,
    RetrievalEligibility,
    RetrievalInterferenceObservability,
    SemanticCardinality,
    SemanticDerivationRelation,
    SemanticMemoryStatus,
    SemanticSupportContextEvidence,
    SemanticSupportContextReason,
    SlotFitSource,
    StoredEntityRelationship,
    StoredEpisode,
    StoredSemanticMemory,
    SupportProvenance,
)

_TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_]+")
_WHITESPACE_PATTERN = re.compile(r"\s+")

_PARTIAL_MATCH_WEIGHTS = {
    "subject": 1.5,
    "entities": 1.5,
    "predicate": 1.0,
    "object": 1.0,
    "qualifiers": 1.0,
    "text": 1.0,
}

_ASSOCIATIVE_ENTITY_HOP_WEIGHT = 0.5
_ASSOCIATIVE_EVIDENCE_HOP_WEIGHT = 0.25
_ASSOCIATIVE_ENTITY_EPISODE_HOP_WEIGHT = 0.5
_CONTEXTUAL_MIN_SHARED_FEATURES = 2

_RELEVANCE_TIER_RANK = {
    RelevanceTier.DIRECT_VALUE: 6,
    RelevanceTier.DIRECT_SEMANTIC: 5,
    RelevanceTier.ENTITY_ASSOCIATION: 4,
    RelevanceTier.STRUCTURED_RELATION: 3,
    RelevanceTier.EVIDENCE_ASSOCIATION: 2,
    RelevanceTier.CONTEXTUAL: 1,
}
_SEMANTIC_TIER_RANK_WEIGHT = 0.25


@dataclass(frozen=True, slots=True)
class _SemanticRelevanceDetail:
    direct_fit: float
    direct_value_fit: float
    direct_predicate_fit: float
    evidence_fit: float
    associative_fit: float
    structured_fit: float
    combined: float
    matched_direct_features: tuple[str, ...] = ()
    matched_evidence_features: tuple[str, ...] = ()
    association_path: AssociationPath | None = None


@dataclass(frozen=True, slots=True)
class _SeedEpisodeMatch:
    episode: ActivationCandidate
    seed_fit: float
    matched_features: frozenset[str]


@dataclass(frozen=True, slots=True)
class _SemanticRelevanceContext:
    query_features: frozenset[str]
    by_identity: dict[MemoryIdentity, _SemanticRelevanceDetail]
    bridge_entities: frozenset[str]
    seed_episodes: tuple[_SeedEpisodeMatch, ...] = ()
    bridge_episode_ids: frozenset[str] = frozenset()
    association_paths_used: int = 0
    relationship_seed_count: int = 0
    relationship_paths_used: int = 0


@dataclass(frozen=True, slots=True)
class _RelationshipSeed:
    entity_id: str
    seed_score: float
    matched_features: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True)
class _RelationshipNeighbour:
    other_entity_id: str
    edge: RelationshipEdge
    relation_weight: float


@dataclass(frozen=True, slots=True)
class _AssociationIndexes:
    episodes_by_entity: Mapping[str, tuple[str, ...]]
    semantics_by_support_episode: Mapping[str, tuple[MemoryIdentity, ...]]
    known_entities: frozenset[str]


@dataclass(frozen=True, slots=True)
class _TextMatchMetrics:
    coverage: float
    cue_fit: float


@dataclass(frozen=True, slots=True)
class _SlotFitSelection:
    slot_fit: float | None
    support_provenance: tuple[SupportProvenance, ...] = ()
    selected_support_revision_key: str | None = None


@dataclass(frozen=True, slots=True)
class _SemanticAdmissionOutcome:
    admitted: frozenset[MemoryIdentity]
    matched_semantics: frozenset[MemoryIdentity]
    below_soft_floor: frozenset[MemoryIdentity]
    capped_out: frozenset[MemoryIdentity]
    current_admitted: frozenset[MemoryIdentity]


class TemporalRetrievalMode(StrEnum):
    """Internal temporal frame for retrieval policy, admission, and ranking."""

    NEUTRAL = "neutral"
    CURRENT = "current"
    HISTORICAL = "historical"


class DeclarativeActivator(Protocol):
    """Ranks durable memories by declarative activation."""

    def rank(
        self,
        *,
        candidates: Sequence[ActivationCandidate],
        cue: RetrievalCue,
        references: Mapping[MemoryIdentity, Sequence[ActivationReferenceTrace]],
        as_of: datetime,
        config: ActivationConfig,
        limit: int,
        learned_associations: Sequence[LearnedAssociation] = (),
        episode_support_index: Mapping[str, frozenset[SemanticMemoryStatus]] | None = None,
        valid_at: datetime | None = None,
        episode_slot_index: Mapping[str, str] | None = None,
        entity_relationships: Sequence[StoredEntityRelationship] = (),
        subject_id: str | None = None,
        episode_by_id: Mapping[str, StoredEpisode] | None = None,
        competition_config: CompetitionConfig | None = None,
        competition_matcher: CompetitionMatcher | None = None,
        inhibition_config: InhibitionConfig | None = None,
        inhibition_traces: Mapping[MemoryIdentity, Sequence[InhibitoryTrace]] | None = None,
    ) -> list[RecallResult]:
        """Rank candidates by activation and return those above threshold."""


class InspectableDeclarativeActivator(DeclarativeActivator, Protocol):
    """Declarative activator that can evaluate all candidates for inspection."""

    def inspect(
        self,
        *,
        candidates: Sequence[ActivationCandidate],
        cue: RetrievalCue,
        references: Mapping[MemoryIdentity, Sequence[ActivationReferenceTrace]],
        as_of: datetime,
        config: ActivationConfig,
        limit: int,
        learned_associations: Sequence[LearnedAssociation] = (),
        episode_support_index: Mapping[str, frozenset[SemanticMemoryStatus]] | None = None,
        valid_at: datetime | None = None,
        episode_slot_index: Mapping[str, str] | None = None,
        entity_relationships: Sequence[StoredEntityRelationship] = (),
        episode_by_id: Mapping[str, StoredEpisode] | None = None,
        context_underspecified_margin: float = 0.0,
        competition_config: CompetitionConfig | None = None,
        competition_matcher: CompetitionMatcher | None = None,
        inhibition_config: InhibitionConfig | None = None,
        inhibition_traces: Mapping[MemoryIdentity, Sequence[InhibitoryTrace]] | None = None,
    ) -> RecallInspectionResult:
        """Evaluate all candidates and return inspection dispositions."""


def logsumexp(values: Sequence[float]) -> float:
    """Numerically stable log-sum-exp."""
    if not values:
        raise ValidationError("logsumexp requires at least one value.")
    max_value = max(values)
    if math.isinf(max_value) and max_value < 0:
        return max_value
    total = sum(math.exp(value - max_value) for value in values)
    return max_value + math.log(total)


def calculate_base_level(
    reference_traces: Sequence[ActivationReferenceTrace],
    *,
    as_of: datetime,
    decay: float,
    constant: float,
    time_unit_seconds: float,
    minimum_elapsed_seconds: float,
) -> float:
    """Compute ACT-R base-level activation from weighted reference traces."""
    terms: list[float] = []
    for trace in reference_traces:
        elapsed_seconds = (as_of - trace.referenced_at).total_seconds()
        if elapsed_seconds < 0:
            raise ValidationError("Memory reference cannot occur after the activation timestamp.")
        elapsed_units = max(elapsed_seconds, minimum_elapsed_seconds) / time_unit_seconds
        terms.append(math.log(trace.weight) - decay * math.log(elapsed_units))
    return logsumexp(terms) + constant


def activation_candidate_from_episode(
    episode: StoredEpisode,
    *,
    support_provenance: Sequence[SupportProvenance] = (),
) -> ActivationCandidate:
    """Adapt a stored episode for declarative activation."""
    entity_ids = tuple(sorted({entity.entity_id for entity in episode.entities}))
    return ActivationCandidate(
        memory_kind=MemoryKind.EPISODE,
        memory_key=episode.memory_key,
        created_at=episode.created_at,
        text=episode.statement,
        subject_id=episode.subject_id,
        entity_ids=entity_ids,
        predicate=None,
        object_value=None,
        qualifiers={},
        memory=episode,
        importance=episode.importance,
        support_provenance=tuple(support_provenance),
        cognitive_traces=derive_episode_cognitive_traces(episode),
    )


def activation_candidate_from_semantic(
    memory: StoredSemanticMemory,
    *,
    episode_by_id: Mapping[str, StoredEpisode] | None = None,
) -> ActivationCandidate:
    """Adapt a stored semantic memory for declarative activation."""
    entity_ids = {entity.entity_id for entity in memory.entities}
    if memory.subject_entity_id:
        entity_ids.add(memory.subject_entity_id)
    if memory.object_entity_id:
        entity_ids.add(memory.object_entity_id)
    episodes = episode_by_id or {}
    return ActivationCandidate(
        memory_kind=MemoryKind.SEMANTIC,
        memory_key=memory.memory_key,
        created_at=memory.created_at,
        text=memory.statement,
        subject_id=memory.subject_id,
        entity_ids=tuple(sorted(entity_ids)),
        predicate=memory.predicate,
        object_value=memory.object_value,
        qualifiers=memory.qualifiers,
        memory=memory,
        importance=memory.importance,
        slot_key=memory.slot_key,
        semantic_status=memory.status,
        last_supported_at=memory.last_supported_at,
        cognitive_traces=derive_semantic_cognitive_traces(memory, episodes),
    )


def build_episode_support_index(
    semantics: Sequence[StoredSemanticMemory],
) -> dict[str, frozenset[SemanticMemoryStatus]]:
    """Map episode ids to semantic slot statuses they support."""
    index: dict[str, set[SemanticMemoryStatus]] = defaultdict(set)
    for memory in semantics:
        for derivation in memory.derivations:
            if derivation.relation is SemanticDerivationRelation.SUPPORTS:
                index[derivation.episode_id].add(memory.status)
    return {episode_id: frozenset(statuses) for episode_id, statuses in index.items()}


def build_episode_slot_index(
    semantics: Sequence[StoredSemanticMemory],
) -> dict[str, str]:
    """Map episode ids to semantic recall identities they support."""
    index: dict[str, str] = {}
    for memory in semantics:
        recall_identity = _semantic_recall_identity(memory)
        for derivation in memory.derivations:
            if derivation.relation is SemanticDerivationRelation.SUPPORTS:
                index[derivation.episode_id] = recall_identity
    return index


def build_episode_support_provenance_index(
    semantics: Sequence[StoredSemanticMemory],
) -> dict[str, tuple[SupportProvenance, ...]]:
    """Map episode ids to derivation-backed semantic SUPPORT provenance."""
    by_episode: dict[str, list[SupportProvenance]] = defaultdict(list)
    for memory in semantics:
        for derivation in memory.derivations:
            if derivation.relation is not SemanticDerivationRelation.SUPPORTS:
                continue
            by_episode[derivation.episode_id].append(
                SupportProvenance(
                    semantic_memory_key=memory.memory_key,
                    semantic_revision_key=memory.revision_key,
                    semantic_slot_key=memory.slot_key,
                    semantic_status=memory.status,
                    contribution_score=derivation.contribution_score,
                    semantic_valid_from=memory.valid_from,
                    semantic_valid_until=memory.valid_until,
                )
            )
    return {
        episode_id: tuple(
            sorted(
                provenance,
                key=lambda item: (
                    item.semantic_slot_key,
                    item.semantic_memory_key,
                    item.semantic_revision_key,
                ),
            )
        )
        for episode_id, provenance in by_episode.items()
    }


def build_episode_slot_index_from_results(
    results: Sequence[RecallResult],
) -> dict[str, str]:
    """Map episode ids to recall identities using semantic memories in recall results."""
    index: dict[str, str] = {}
    for result in results:
        memory = result.memory
        if not isinstance(memory, StoredSemanticMemory):
            continue
        recall_identity = _semantic_recall_identity(memory)
        for derivation in memory.derivations:
            if derivation.relation is SemanticDerivationRelation.SUPPORTS:
                index[derivation.episode_id] = recall_identity
    return index


@dataclass(frozen=True, slots=True)
class _RankedRetrieval:
    """Internal ranked recall plus the interference summary from the same evaluation."""

    results: tuple[RecallResult, ...]
    interference: RetrievalInterferenceObservability | None


class ACTRDeclarativeActivator:
    """Deterministic ACT-R declarative activation (base-level + partial matching)."""

    def __init__(
        self,
        spreading_activator: SpreadingActivator | None = None,
        context_matcher: ContextMatcher | None = None,
        reinstatement_policy: ContextReinstatementPolicy | None = None,
        semantic_support_context_policy: SemanticSupportContextPolicy | None = None,
        retrieval_context_policy: DeterministicRetrievalContextPolicy | None = None,
        competition_matcher: CompetitionMatcher | None = None,
        behavioral_competition_policy: BehavioralCompetitionPolicy | None = None,
    ) -> None:
        self._spreading_activator = spreading_activator or DeterministicSpreadingActivator()
        self._context_matcher = context_matcher or DeterministicContextMatcher()
        self._reinstatement_policy = (
            reinstatement_policy or DeterministicContextReinstatementPolicy()
        )
        self._semantic_support_context_policy = (
            semantic_support_context_policy or DeterministicSemanticSupportContextPolicy()
        )
        self._retrieval_context_policy = (
            retrieval_context_policy or DeterministicRetrievalContextPolicy()
        )
        self._competition_matcher = competition_matcher or DeterministicCompetitionMatcher()
        self._behavioral_competition_policy = (
            behavioral_competition_policy or DeterministicBehavioralCompetitionPolicy()
        )

    def rank(
        self,
        *,
        candidates: Sequence[ActivationCandidate],
        cue: RetrievalCue,
        references: Mapping[MemoryIdentity, Sequence[ActivationReferenceTrace]],
        as_of: datetime,
        config: ActivationConfig,
        limit: int,
        learned_associations: Sequence[LearnedAssociation] = (),
        episode_support_index: Mapping[str, frozenset[SemanticMemoryStatus]] | None = None,
        valid_at: datetime | None = None,
        episode_slot_index: Mapping[str, str] | None = None,
        entity_relationships: Sequence[StoredEntityRelationship] = (),
        subject_id: str | None = None,
        episode_by_id: Mapping[str, StoredEpisode] | None = None,
        competition_config: CompetitionConfig | None = None,
        competition_matcher: CompetitionMatcher | None = None,
        inhibition_config: InhibitionConfig | None = None,
        inhibition_traces: Mapping[MemoryIdentity, Sequence[InhibitoryTrace]] | None = None,
    ) -> list[RecallResult]:
        """Rank candidates by activation and return those above threshold."""
        return list(
            self.rank_evaluated(
                candidates=candidates,
                cue=cue,
                references=references,
                as_of=as_of,
                config=config,
                limit=limit,
                learned_associations=learned_associations,
                episode_support_index=episode_support_index,
                valid_at=valid_at,
                episode_slot_index=episode_slot_index,
                entity_relationships=entity_relationships,
                subject_id=subject_id,
                episode_by_id=episode_by_id,
                competition_config=competition_config,
                competition_matcher=competition_matcher,
                inhibition_config=inhibition_config,
                inhibition_traces=inhibition_traces,
            ).results
        )

    def rank_evaluated(
        self,
        *,
        candidates: Sequence[ActivationCandidate],
        cue: RetrievalCue,
        references: Mapping[MemoryIdentity, Sequence[ActivationReferenceTrace]],
        as_of: datetime,
        config: ActivationConfig,
        limit: int,
        learned_associations: Sequence[LearnedAssociation] = (),
        episode_support_index: Mapping[str, frozenset[SemanticMemoryStatus]] | None = None,
        valid_at: datetime | None = None,
        episode_slot_index: Mapping[str, str] | None = None,
        entity_relationships: Sequence[StoredEntityRelationship] = (),
        subject_id: str | None = None,
        episode_by_id: Mapping[str, StoredEpisode] | None = None,
        competition_config: CompetitionConfig | None = None,
        competition_matcher: CompetitionMatcher | None = None,
        inhibition_config: InhibitionConfig | None = None,
        inhibition_traces: Mapping[MemoryIdentity, Sequence[InhibitoryTrace]] | None = None,
    ) -> _RankedRetrieval:
        """Rank candidates and summarize interference from the same evaluation."""
        effective_competition_config = competition_config or CompetitionConfig()
        effective_inhibition_config = inhibition_config or InhibitionConfig()
        effective_competition_matcher = competition_matcher or self._competition_matcher
        seeded_entity_ids = _seed_entity_ids_from_text(cue, candidates, config)
        tag_seed_ids = _seed_tag_tokens_from_text(cue, candidates, config)
        effective_entity_ids = (
            cue.entity_ids if cue.entity_ids else _merge_seed_ids(seeded_entity_ids, tag_seed_ids)
        )
        spread_sources: tuple[str, ...] | None = None
        if not cue.entity_ids and effective_entity_ids:
            spread_sources = effective_entity_ids

        spreading_result = (
            self._spreading_activator.calculate(
                candidates=candidates,
                cue=cue,
                config=config,
                learned_associations=learned_associations,
                spread_sources=spread_sources,
            )
            if config.enable_spreading_activation
            else None
        )
        spreading_by_identity = spreading_result.scores if spreading_result is not None else {}
        spreading_metadata = spreading_result.metadata if spreading_result is not None else {}
        idf_weights = _scaled_idf_weights(candidates, cue, config)
        current_state_cue = _cue_requests_current_state(cue, config)
        temporal_mode = _temporal_retrieval_mode(
            cue,
            valid_at=valid_at,
            config=config,
            current_state_cue=current_state_cue,
        )
        support_index = episode_support_index or {}
        slot_index = episode_slot_index or {}
        current_state_policy_active = temporal_mode is TemporalRetrievalMode.CURRENT
        matched_slot_identities, matched_support_episode_ids = _matching_semantic_slot_identities(
            candidates,
            cue,
            seeded_entity_ids=seeded_entity_ids,
            current_state_cue=current_state_cue,
            config=config,
        )
        semantic_slot_fit_by_identity, episode_support_fits = _semantic_slot_fit_indexes(
            candidates,
            cue,
            temporal_mode=temporal_mode,
            effective_entities=effective_entity_ids,
        )
        support_context_cache = _build_support_context_cache(
            cue=cue,
            context_matcher=self._context_matcher,
            episode_by_id=episode_by_id,
        )

        scored: list[RecallResult] = []
        rank_by_identity: dict[MemoryIdentity, float] = {}
        for candidate in candidates:
            slot_fit_selection = _candidate_slot_fit(
                candidate,
                semantic_slot_fit_by_identity=semantic_slot_fit_by_identity,
                episode_support_fits=episode_support_fits,
            )
            result, rank_activation = _score_candidate(
                candidate,
                cue=cue,
                references=references,
                as_of=as_of,
                config=config,
                spreading=spreading_by_identity.get(candidate.identity, 0.0),
                spreading_metadata=spreading_metadata.get(candidate.identity),
                idf_weights=idf_weights,
                current_state_cue=current_state_cue,
                effective_entity_ids=effective_entity_ids,
                episode_support_index=support_index,
                current_state_policy_active=current_state_policy_active,
                matched_slot_identities=matched_slot_identities,
                matched_support_episode_ids=matched_support_episode_ids,
                temporal_mode=temporal_mode,
                slot_fit=slot_fit_selection.slot_fit,
                support_provenance=slot_fit_selection.support_provenance,
                selected_support_revision_key=slot_fit_selection.selected_support_revision_key,
                context_matcher=self._context_matcher,
                reinstatement_policy=self._reinstatement_policy,
                semantic_support_context_policy=self._semantic_support_context_policy,
                support_context_cache=support_context_cache,
            )
            scored.append(result)
            rank_by_identity[_result_identity(result)] = rank_activation

        relevance_context = _build_semantic_relevance_context(
            candidates,
            cue,
            config=config,
            entity_relationships=entity_relationships,
            subject_id=subject_id,
        )

        admitted_outcome = _merge_semantic_admissions(
            _semantic_slot_admission_identities(
                candidates,
                cue,
                config=config,
                seeded_entity_ids=seeded_entity_ids,
                current_state_cue=current_state_cue,
                valid_at=valid_at,
                temporal_mode=temporal_mode,
                scored=scored,
                rank_by_identity=rank_by_identity,
                as_of=as_of,
            ),
            _authoritative_semantic_current_admission_identities(
                candidates,
                cue,
                config=config,
                seeded_entity_ids=seeded_entity_ids,
                current_state_cue=current_state_cue,
                valid_at=valid_at,
                temporal_mode=temporal_mode,
                scored=scored,
                rank_by_identity=rank_by_identity,
                as_of=as_of,
                relevance_context=relevance_context,
            ),
            candidates=candidates,
            rank_by_identity=rank_by_identity,
            config=config,
        )
        admitted_identities = set(admitted_outcome.admitted)
        admission_eligibility = _admission_eligibility_by_identity(
            cue=cue,
            seeded_entity_ids=seeded_entity_ids,
            temporal_mode=temporal_mode,
            config=config,
            admitted_identities=admitted_identities,
            current_admitted=admitted_outcome.current_admitted,
        )
        scored = [
            _annotate_candidate_eligibility(
                result,
                admitted_identities=admitted_identities,
                admission_eligibility=admission_eligibility,
                semantic_relevance=relevance_context.by_identity.get(_result_identity(result)),
            )
            for result in scored
        ]

        retrieval_context_provided = (
            cue.retrieval_context is not None and not cue.retrieval_context.is_empty()
        )
        cue_entity_ids = tuple(sorted(set(cue.entity_ids)))
        behavioral_query_scope = build_behavioral_query_scope(
            cue,
            exclude_tokens=config.current_state_cue_tokens,
        )
        if effective_inhibition_config.apply_to_recall:
            scored, rank_by_identity = apply_persistent_inhibition(
                scored,
                rank_by_identity,
                inhibition_traces or {},
                config=effective_inhibition_config,
                query_scope=behavioral_query_scope,
                matcher=DeterministicInhibitionScopeMatcher(),
                evaluated_at=as_of,
                retrieval_threshold=config.retrieval_threshold,
                latency_factor=config.latency_factor,
                latency_exponent=config.latency_exponent,
            )
        scored, rank_by_identity, competition_evaluation = apply_competition_pipeline(
            scored,
            rank_by_identity,
            config=effective_competition_config,
            matcher=effective_competition_matcher,
            behavioral_policy=self._behavioral_competition_policy,
            query_scope=behavioral_query_scope,
            cue_subject_id=cue.subject_id,
            cue_entity_ids=cue_entity_ids,
            episode_slot_index=slot_index,
            episode_by_id=episode_by_id,
            retrieval_context_provided=retrieval_context_provided,
            retrieval_threshold=config.retrieval_threshold,
            latency_factor=config.latency_factor,
            latency_exponent=config.latency_exponent,
            capture_inhibition=effective_inhibition_config.enabled,
            retrieval_evaluated_at=as_of,
        )
        interference = summarize_retrieval_interference(
            scored,
            competition_evaluation,
            competition_config=effective_competition_config,
            inhibition_config=effective_inhibition_config,
        )

        eligible = [
            result
            for result in scored
            if (
                result.activation >= config.retrieval_threshold
                or _result_identity(result) in admitted_identities
            )
        ]
        ordered = sorted(
            eligible,
            key=lambda item: _eligible_sort_key(
                item,
                rank_by_identity=rank_by_identity,
                relevance_context=relevance_context,
            ),
        )

        if config.exclude_superseded_support_on_current_state and current_state_policy_active:
            if valid_at is None:
                ordered = [
                    result
                    for result in ordered
                    if not _is_superseded_only_support_episode(result, support_index)
                ]

        if config.enable_duplicate_collapse:
            results = _collapse_results(
                ordered,
                limit=limit,
                config=config,
                support_index=support_index,
                slot_index=slot_index,
            )
        else:
            results = ordered[:limit]
        return _RankedRetrieval(results=tuple(results), interference=interference)

    def inspect(
        self,
        *,
        candidates: Sequence[ActivationCandidate],
        cue: RetrievalCue,
        references: Mapping[MemoryIdentity, Sequence[ActivationReferenceTrace]],
        as_of: datetime,
        config: ActivationConfig,
        limit: int,
        tenant_id: str,
        subject_id: str | None,
        learned_associations: Sequence[LearnedAssociation] = (),
        episode_support_index: Mapping[str, frozenset[SemanticMemoryStatus]] | None = None,
        valid_at: datetime | None = None,
        episode_slot_index: Mapping[str, str] | None = None,
        entity_relationships: Sequence[StoredEntityRelationship] = (),
        episode_by_id: Mapping[str, StoredEpisode] | None = None,
        context_underspecified_margin: float = 0.0,
        competition_config: CompetitionConfig | None = None,
        competition_matcher: CompetitionMatcher | None = None,
        inhibition_config: InhibitionConfig | None = None,
        inhibition_traces: Mapping[MemoryIdentity, Sequence[InhibitoryTrace]] | None = None,
    ) -> RecallInspectionResult:
        """Evaluate all candidates and return terminal recall dispositions."""
        effective_competition_config = competition_config or CompetitionConfig()
        effective_inhibition_config = inhibition_config or InhibitionConfig()
        effective_competition_matcher = competition_matcher or self._competition_matcher
        candidate_by_identity = {candidate.identity: candidate for candidate in candidates}
        seeded_entity_ids = _seed_entity_ids_from_text(cue, candidates, config)
        tag_seed_ids = _seed_tag_tokens_from_text(cue, candidates, config)
        effective_entity_ids = (
            cue.entity_ids if cue.entity_ids else _merge_seed_ids(seeded_entity_ids, tag_seed_ids)
        )
        spread_sources: tuple[str, ...] | None = None
        if not cue.entity_ids and effective_entity_ids:
            spread_sources = effective_entity_ids

        spreading_result = (
            self._spreading_activator.calculate(
                candidates=candidates,
                cue=cue,
                config=config,
                learned_associations=learned_associations,
                spread_sources=spread_sources,
            )
            if config.enable_spreading_activation
            else None
        )
        spreading_by_identity = spreading_result.scores if spreading_result is not None else {}
        spreading_metadata = spreading_result.metadata if spreading_result is not None else {}
        idf_weights = _scaled_idf_weights(candidates, cue, config)
        current_state_cue = _cue_requests_current_state(cue, config)
        temporal_mode = _temporal_retrieval_mode(
            cue,
            valid_at=valid_at,
            config=config,
            current_state_cue=current_state_cue,
        )
        support_index = episode_support_index or {}
        slot_index = episode_slot_index or {}
        current_state_policy_active = temporal_mode is TemporalRetrievalMode.CURRENT
        matched_slot_identities, matched_support_episode_ids = _matching_semantic_slot_identities(
            candidates,
            cue,
            seeded_entity_ids=seeded_entity_ids,
            current_state_cue=current_state_cue,
            config=config,
        )
        semantic_slot_fit_by_identity, episode_support_fits = _semantic_slot_fit_indexes(
            candidates,
            cue,
            temporal_mode=temporal_mode,
            effective_entities=effective_entity_ids,
        )
        support_context_cache = _build_support_context_cache(
            cue=cue,
            context_matcher=self._context_matcher,
            episode_by_id=episode_by_id,
        )

        scored: list[RecallResult] = []
        rank_by_identity: dict[MemoryIdentity, float] = {}
        for candidate in candidates:
            slot_fit_selection = _candidate_slot_fit(
                candidate,
                semantic_slot_fit_by_identity=semantic_slot_fit_by_identity,
                episode_support_fits=episode_support_fits,
            )
            result, rank_activation = _score_candidate(
                candidate,
                cue=cue,
                references=references,
                as_of=as_of,
                config=config,
                spreading=spreading_by_identity.get(candidate.identity, 0.0),
                spreading_metadata=spreading_metadata.get(candidate.identity),
                idf_weights=idf_weights,
                current_state_cue=current_state_cue,
                effective_entity_ids=effective_entity_ids,
                episode_support_index=support_index,
                current_state_policy_active=current_state_policy_active,
                matched_slot_identities=matched_slot_identities,
                matched_support_episode_ids=matched_support_episode_ids,
                temporal_mode=temporal_mode,
                slot_fit=slot_fit_selection.slot_fit,
                support_provenance=slot_fit_selection.support_provenance,
                selected_support_revision_key=slot_fit_selection.selected_support_revision_key,
                context_matcher=self._context_matcher,
                reinstatement_policy=self._reinstatement_policy,
                semantic_support_context_policy=self._semantic_support_context_policy,
                support_context_cache=support_context_cache,
            )
            scored.append(result)
            rank_by_identity[_result_identity(result)] = rank_activation

        relevance_context = _build_semantic_relevance_context(
            candidates,
            cue,
            config=config,
            entity_relationships=entity_relationships,
            subject_id=subject_id,
        )

        admitted_outcome = _merge_semantic_admissions(
            _semantic_slot_admission_identities(
                candidates,
                cue,
                config=config,
                seeded_entity_ids=seeded_entity_ids,
                current_state_cue=current_state_cue,
                valid_at=valid_at,
                temporal_mode=temporal_mode,
                scored=scored,
                rank_by_identity=rank_by_identity,
                as_of=as_of,
            ),
            _authoritative_semantic_current_admission_identities(
                candidates,
                cue,
                config=config,
                seeded_entity_ids=seeded_entity_ids,
                current_state_cue=current_state_cue,
                valid_at=valid_at,
                temporal_mode=temporal_mode,
                scored=scored,
                rank_by_identity=rank_by_identity,
                as_of=as_of,
                relevance_context=relevance_context,
            ),
            candidates=candidates,
            rank_by_identity=rank_by_identity,
            config=config,
        )
        admitted_identities = set(admitted_outcome.admitted)
        admission_eligibility = _admission_eligibility_by_identity(
            cue=cue,
            seeded_entity_ids=seeded_entity_ids,
            temporal_mode=temporal_mode,
            config=config,
            admitted_identities=admitted_identities,
            current_admitted=admitted_outcome.current_admitted,
        )
        scored = [
            _annotate_candidate_eligibility(
                result,
                admitted_identities=admitted_identities,
                admission_eligibility=admission_eligibility,
                semantic_relevance=relevance_context.by_identity.get(_result_identity(result)),
            )
            for result in scored
        ]

        retrieval_context_provided = (
            cue.retrieval_context is not None and not cue.retrieval_context.is_empty()
        )
        cue_entity_ids = tuple(sorted(set(cue.entity_ids)))
        behavioral_query_scope = build_behavioral_query_scope(
            cue,
            exclude_tokens=config.current_state_cue_tokens,
        )
        if effective_inhibition_config.apply_to_recall:
            scored, rank_by_identity = apply_persistent_inhibition(
                scored,
                rank_by_identity,
                inhibition_traces or {},
                config=effective_inhibition_config,
                query_scope=behavioral_query_scope,
                matcher=DeterministicInhibitionScopeMatcher(),
                evaluated_at=as_of,
                retrieval_threshold=config.retrieval_threshold,
                latency_factor=config.latency_factor,
                latency_exponent=config.latency_exponent,
            )
        competition_evaluation: CompetitionEvaluation | None = None
        scored, rank_by_identity, competition_evaluation = apply_competition_pipeline(
            scored,
            rank_by_identity,
            config=effective_competition_config,
            matcher=effective_competition_matcher,
            behavioral_policy=self._behavioral_competition_policy,
            query_scope=behavioral_query_scope,
            cue_subject_id=cue.subject_id,
            cue_entity_ids=cue_entity_ids,
            episode_slot_index=slot_index,
            episode_by_id=episode_by_id,
            retrieval_context_provided=retrieval_context_provided,
            retrieval_threshold=config.retrieval_threshold,
            latency_factor=config.latency_factor,
            latency_exponent=config.latency_exponent,
            capture_inhibition=effective_inhibition_config.enabled,
            retrieval_evaluated_at=as_of,
        )
        interference = summarize_retrieval_interference(
            scored,
            competition_evaluation,
            competition_config=effective_competition_config,
            inhibition_config=effective_inhibition_config,
        )

        disposition_by_identity: dict[MemoryIdentity, RecallInspectionDisposition] = {}
        eligible_identities = {
            _result_identity(result)
            for result in scored
            if (
                result.activation >= config.retrieval_threshold
                or _result_identity(result) in admitted_identities
            )
        }
        for result in scored:
            identity = _result_identity(result)
            if identity in eligible_identities:
                continue
            disposition_by_identity[identity] = _inspection_disposition_for_rejected(
                result,
                admission_outcome=admitted_outcome,
            )
        ordered = sorted(
            [result for result in scored if _result_identity(result) in eligible_identities],
            key=lambda item: _eligible_sort_key(
                item,
                rank_by_identity=rank_by_identity,
                relevance_context=relevance_context,
            ),
        )

        if config.exclude_superseded_support_on_current_state and current_state_policy_active:
            if valid_at is None:
                filtered_ordered: list[RecallResult] = []
                for result in ordered:
                    identity = _result_identity(result)
                    if _is_superseded_only_support_episode(result, support_index):
                        disposition_by_identity[identity] = (
                            RecallInspectionDisposition.FILTERED_SUPERSEDED_SUPPORT
                        )
                    else:
                        filtered_ordered.append(result)
                ordered = filtered_ordered

        returned_results: list[RecallResult] = []
        collapse_diagnostics: dict[MemoryIdentity, tuple[str, str, str]] = {}
        if config.enable_duplicate_collapse:
            for result in ordered:
                identity = _result_identity(result)
                if len(returned_results) >= limit:
                    disposition_by_identity[identity] = RecallInspectionDisposition.LIMITED
                    continue
                collapse_match = _find_collapse_match(
                    returned_results,
                    result,
                    config=config,
                    support_index=support_index,
                    slot_index=slot_index,
                )
                if collapse_match is not None:
                    reason, winner_key, collapse_key = collapse_match
                    disposition_by_identity[identity] = RecallInspectionDisposition.COLLAPSED
                    collapse_diagnostics[identity] = (reason, winner_key, collapse_key)
                    continue
                disposition_by_identity[identity] = RecallInspectionDisposition.RETURNED
                returned_results.append(result)
        else:
            for index, result in enumerate(ordered):
                identity = _result_identity(result)
                if index < limit:
                    disposition_by_identity[identity] = RecallInspectionDisposition.RETURNED
                    returned_results.append(result)
                else:
                    disposition_by_identity[identity] = RecallInspectionDisposition.LIMITED

        if collapse_diagnostics:
            scored = [
                _apply_collapse_diagnostics(result, collapse_diagnostics) for result in scored
            ]

        returned_candidates: list[RecallInspectionCandidate] = []
        rejected_candidates: list[RecallInspectionCandidate] = []
        seed_episode_ids = {seed.episode.memory.id for seed in relevance_context.seed_episodes}
        bridge_episode_ids = set(relevance_context.bridge_episode_ids)
        rank_by_returned_identity: dict[MemoryIdentity, int] = {
            _result_identity(result): index + 1 for index, result in enumerate(returned_results)
        }

        def _build_inspection_candidate(
            result: RecallResult,
            *,
            rank: int | None = None,
        ) -> RecallInspectionCandidate:
            identity = _result_identity(result)
            candidate = candidate_by_identity[identity]
            disposition = disposition_by_identity[identity]
            soft_admitted = identity in admitted_identities
            passed_threshold = result.activation >= config.retrieval_threshold
            stored = tuple(references.get(identity, ()))
            association_role: str | None = None
            memory = result.memory
            if isinstance(memory, StoredEpisode):
                if memory.id in seed_episode_ids:
                    association_role = "seed"
                elif memory.id in bridge_episode_ids:
                    association_role = "bridge"
            return RecallInspectionCandidate(
                memory_kind=result.memory_kind,
                memory=result.memory,
                disposition=disposition,
                activation=result.activation,
                score=result.score,
                retrieval_threshold=config.retrieval_threshold,
                passed_threshold=passed_threshold,
                soft_admitted=soft_admitted,
                components=result.components,
                cognitive_traces=candidate.cognitive_traces,
                stored_traces=stored,
                rank=rank,
                diagnostics=result.diagnostics,
                reason=result.reason,
                association_role=association_role,
            )

        for result in returned_results:
            returned_candidates.append(
                _build_inspection_candidate(
                    result,
                    rank=rank_by_returned_identity[_result_identity(result)],
                )
            )
        for result in scored:
            identity = _result_identity(result)
            if disposition_by_identity[identity] is RecallInspectionDisposition.RETURNED:
                continue
            rejected_candidates.append(_build_inspection_candidate(result))

        all_candidates = tuple([*returned_candidates, *rejected_candidates])
        attributed = apply_inspection_context_attribution(
            all_candidates,
            retrieval_threshold=config.retrieval_threshold,
        )
        returned_candidates = sorted(
            [
                candidate
                for candidate in attributed
                if candidate.disposition is RecallInspectionDisposition.RETURNED
            ],
            key=lambda item: item.rank or 0,
        )
        rejected_candidates = [
            candidate
            for candidate in attributed
            if candidate.disposition is not RecallInspectionDisposition.RETURNED
        ]
        context_diagnostics = self._retrieval_context_policy.evaluate(
            retrieval_context=cue.retrieval_context,
            candidates=attributed,
            underspecified_margin=context_underspecified_margin,
        )
        competition_run_diagnostics = None
        if effective_competition_config.enabled:
            attributed, competition_run_diagnostics = apply_inspection_competition(
                attributed,
                config=effective_competition_config,
                matcher=effective_competition_matcher,
                behavioral_policy=self._behavioral_competition_policy,
                query_scope=behavioral_query_scope,
                episode_slot_index=slot_index,
                cue_subject_id=cue.subject_id,
                cue_entity_ids=cue_entity_ids,
                retrieval_context_provided=retrieval_context_provided,
                episode_by_id=episode_by_id,
                evaluation=competition_evaluation,
            )
            if effective_competition_config.apply_interference:
                attributed = apply_inspection_interference_attribution(attributed)
            returned_candidates = sorted(
                [
                    candidate
                    for candidate in attributed
                    if candidate.disposition is RecallInspectionDisposition.RETURNED
                ],
                key=lambda item: item.rank or 0,
            )
            rejected_candidates = [
                candidate
                for candidate in attributed
                if candidate.disposition is not RecallInspectionDisposition.RETURNED
            ]

        if effective_inhibition_config.apply_to_recall:
            attributed = assign_inhibition_ranks(attributed)
            returned_candidates = sorted(
                [
                    candidate
                    for candidate in attributed
                    if candidate.disposition is RecallInspectionDisposition.RETURNED
                ],
                key=lambda item: item.rank or 0,
            )
            rejected_candidates = [
                candidate
                for candidate in attributed
                if candidate.disposition is not RecallInspectionDisposition.RETURNED
            ]

        return RecallInspectionResult(
            tenant_id=tenant_id,
            subject_id=subject_id,
            inspected_at=as_of,
            retrieval_threshold=config.retrieval_threshold,
            returned=tuple(returned_candidates),
            rejected=tuple(rejected_candidates),
            truncated=False,
            considered_count=len(candidates),
            canonical_query_features=tuple(sorted(relevance_context.query_features)),
            association_seed_count=len(relevance_context.seed_episodes),
            association_paths_used=relevance_context.association_paths_used,
            relationship_seed_count=relevance_context.relationship_seed_count,
            relationship_paths_used=relevance_context.relationship_paths_used,
            context=context_diagnostics,
            competition=competition_run_diagnostics,
            interference=interference,
        )


def _merge_seed_ids(*groups: Sequence[str]) -> tuple[str, ...]:
    merged: set[str] = set()
    for group in groups:
        merged.update(group)
    return tuple(sorted(merged))


def _slot_admission_active(
    cue: RetrievalCue,
    *,
    config: ActivationConfig,
    current_state_cue: bool,
    seeded_entity_ids: tuple[str, ...],
    temporal_mode: TemporalRetrievalMode | None = None,
) -> bool:
    if not config.enable_semantic_slot_admission:
        return False
    if config.force_slot_admission:
        return True
    if not config.slot_admission_requires_current_state_or_predicate:
        return True
    if temporal_mode is TemporalRetrievalMode.HISTORICAL:
        return True
    if temporal_mode is TemporalRetrievalMode.NEUTRAL and cue.text and cue.text.strip():
        return True
    effective_entity_ids = cue.entity_ids if cue.entity_ids else seeded_entity_ids
    if config.enable_entity_slot_admission and effective_entity_ids:
        return True
    return current_state_cue or cue.predicate is not None


def _temporal_retrieval_mode(
    cue: RetrievalCue,
    *,
    valid_at: datetime | None,
    config: ActivationConfig | None = None,
    current_state_cue: bool | None = None,
) -> TemporalRetrievalMode:
    if _cue_requests_historical_state(cue):
        return TemporalRetrievalMode.HISTORICAL
    if current_state_cue is None:
        if config is None:
            raise ValidationError("config is required when current_state_cue is omitted.")
        current_state_cue = _cue_requests_current_state(cue, config)
    if (
        current_state_cue
        or cue.predicate is not None
        or cue.object_value is not None
        or valid_at is not None
    ):
        return TemporalRetrievalMode.CURRENT
    return TemporalRetrievalMode.NEUTRAL


def _current_state_policy_active(
    cue: RetrievalCue,
    *,
    valid_at: datetime | None,
    current_state_cue: bool,
) -> bool:
    return (
        _temporal_retrieval_mode(
            cue,
            valid_at=valid_at,
            current_state_cue=current_state_cue,
        )
        is TemporalRetrievalMode.CURRENT
    )


def _scaled_idf_weights(
    candidates: Sequence[ActivationCandidate],
    cue: RetrievalCue,
    config: ActivationConfig,
) -> dict[str, float] | None:
    if not config.enable_candidate_idf:
        return None
    base = _candidate_idf_weights(candidates)
    if not cue.text or not cue.text.strip():
        return base
    cue_tokens = _tokenize(cue.text)
    if not cue_tokens.intersection(config.incident_cue_tokens):
        return base
    scale = config.distinctive_token_idf_scale
    return {
        token: weight * (scale if token in cue_tokens else 1.0) for token, weight in base.items()
    }


def _has_retrieval_context(cue: RetrievalCue) -> bool:
    if cue.retrieval_context is None:
        return False
    return not cue.retrieval_context.is_empty()


def _build_support_context_cache(
    *,
    cue: RetrievalCue,
    context_matcher: ContextMatcher,
    episode_by_id: Mapping[str, StoredEpisode] | None,
) -> SupportContextMatchCache | None:
    if not _has_retrieval_context(cue):
        return None
    if episode_by_id is None or cue.retrieval_context is None:
        return None
    return SupportContextMatchCache(
        context_matcher=context_matcher,
        retrieval_context=cue.retrieval_context,
        episode_by_id=episode_by_id,
    )


def _context_reinstatement_from_support_evidence(
    evidence: SemanticSupportContextEvidence,
) -> ContextReinstatement:
    reason_map = {
        SemanticSupportContextReason.APPLIED: ContextReinstatementReason.APPLIED,
        SemanticSupportContextReason.NO_RETRIEVAL_CONTEXT: (
            ContextReinstatementReason.NO_RETRIEVAL_CONTEXT
        ),
        SemanticSupportContextReason.NO_COMPARABLE_CONTEXT: (
            ContextReinstatementReason.NO_COMPARABLE_CONTEXT
        ),
        SemanticSupportContextReason.NOT_EVALUATED: ContextReinstatementReason.DISABLED,
        SemanticSupportContextReason.DISABLED: ContextReinstatementReason.DISABLED,
        SemanticSupportContextReason.NO_SUPPORTS: ContextReinstatementReason.DISABLED,
    }
    return ContextReinstatement(
        match_score=None,
        cue_coverage=evidence.support_coverage,
        strength=evidence.strength,
        weight=evidence.weight,
        activation_contribution=evidence.activation_contribution,
        applied=evidence.applied,
        reason=reason_map[evidence.reason],
    )


def _apply_context_reinstatement(
    candidate: ActivationCandidate,
    *,
    cue: RetrievalCue,
    config: ActivationConfig,
    activation: float,
    rank_activation: float,
    context_matcher: ContextMatcher,
    reinstatement_policy: ContextReinstatementPolicy,
    semantic_support_context_policy: SemanticSupportContextPolicy,
    support_context_cache: SupportContextMatchCache | None,
) -> tuple[
    float,
    float,
    ContextMatch | None,
    ContextReinstatement,
    SemanticSupportContextEvidence | None,
    float,
]:
    activation_before = activation
    has_context = _has_retrieval_context(cue)
    episodic = isinstance(candidate.memory, StoredEpisode)
    semantic = isinstance(candidate.memory, StoredSemanticMemory)

    if episodic:
        context_match: ContextMatch | None = None
        if has_context:
            memory = candidate.memory
            if isinstance(memory, StoredEpisode):
                context_match = context_matcher.match(
                    cue.retrieval_context,
                    memory.encoding_context,
                )
        reinstatement = reinstatement_policy.evaluate(
            match=context_match,
            weight=config.context_reinstatement_weight,
            episodic=True,
            has_retrieval_context=has_context,
        )
        contribution = reinstatement.activation_contribution
        return (
            activation + contribution,
            rank_activation + contribution,
            context_match,
            reinstatement,
            None,
            activation_before,
        )

    if semantic:
        memory = candidate.memory
        if isinstance(memory, StoredSemanticMemory):
            support_context = semantic_support_context_policy.evaluate(
                memory=memory,
                retrieval_context=cue.retrieval_context,
                weight=config.semantic_context_reinstatement_weight,
                match_cache=support_context_cache,
            )
            reinstatement = _context_reinstatement_from_support_evidence(support_context)
            contribution = support_context.activation_contribution
            return (
                activation + contribution,
                rank_activation + contribution,
                None,
                reinstatement,
                support_context,
                activation_before,
            )

    reinstatement = reinstatement_policy.evaluate(
        match=None,
        weight=config.context_reinstatement_weight,
        episodic=False,
        has_retrieval_context=has_context,
    )
    return (
        activation,
        rank_activation,
        None,
        reinstatement,
        None,
        activation_before,
    )


def _score_candidate(
    candidate: ActivationCandidate,
    *,
    cue: RetrievalCue,
    references: Mapping[MemoryIdentity, Sequence[ActivationReferenceTrace]],
    as_of: datetime,
    config: ActivationConfig,
    spreading: float,
    spreading_metadata: SpreadingMetadata | None,
    idf_weights: Mapping[str, float] | None,
    current_state_cue: bool,
    effective_entity_ids: Sequence[str],
    episode_support_index: Mapping[str, frozenset[SemanticMemoryStatus]],
    current_state_policy_active: bool,
    matched_slot_identities: set[MemoryIdentity],
    matched_support_episode_ids: set[str],
    temporal_mode: TemporalRetrievalMode,
    slot_fit: float | None,
    support_provenance: Sequence[SupportProvenance],
    selected_support_revision_key: str | None,
    context_matcher: ContextMatcher,
    reinstatement_policy: ContextReinstatementPolicy,
    semantic_support_context_policy: SemanticSupportContextPolicy,
    support_context_cache: SupportContextMatchCache | None,
) -> tuple[RecallResult, float]:
    identity = candidate.identity
    stored_traces = references.get(identity, ())
    reference_traces = activation_reference_traces_for_candidate(candidate, stored_traces)
    if not reference_traces:
        raise ValidationError("Activation requires at least one reference trace.")
    base_level = calculate_base_level(
        reference_traces,
        as_of=as_of,
        decay=config.decay,
        constant=config.base_level_constant,
        time_unit_seconds=config.time_unit_seconds,
        minimum_elapsed_seconds=config.minimum_elapsed_seconds,
    )
    text_match = _text_match_metrics(
        cue.text,
        candidate.text,
        idf_weights=idf_weights,
        precision_enabled=config.enable_text_precision_matching,
    )
    accessibility_partial = (
        _calculate_partial_match(
            candidate,
            cue,
            config,
            effective_entity_ids=effective_entity_ids,
            text_similarity=lambda _query, _text: text_match.coverage,
        )
        if config.enable_partial_matching
        else 0.0
    )
    ranking_partial = accessibility_partial
    if config.enable_partial_matching and config.enable_text_precision_matching:
        ranking_partial = _calculate_partial_match(
            candidate,
            cue,
            config,
            effective_entity_ids=effective_entity_ids,
            text_similarity=lambda _query, _text: text_match.cue_fit,
        )
    current_state = _current_state_activation(
        candidate,
        current_state_cue=current_state_cue,
        config=config,
        episode_support_index=episode_support_index,
        current_state_policy_active=current_state_policy_active,
        matched_slot_identities=matched_slot_identities,
        matched_support_episode_ids=matched_support_episode_ids,
    )
    conjunction = _multi_entity_conjunction_bonus(
        candidate,
        effective_entity_ids=effective_entity_ids,
        config=config,
    )
    noise = 0.0
    activation = (
        base_level + spreading + accessibility_partial + current_state + conjunction + noise
    )
    structured_adjustment = _structured_rank_adjustment(
        slot_fit, mismatch_penalty=config.mismatch_penalty
    )
    rank_activation = activation - accessibility_partial + ranking_partial + structured_adjustment
    (
        activation,
        rank_activation,
        context_match,
        context_reinstatement,
        support_context,
        activation_before_context,
    ) = _apply_context_reinstatement(
        candidate,
        cue=cue,
        config=config,
        activation=activation,
        rank_activation=rank_activation,
        context_matcher=context_matcher,
        reinstatement_policy=reinstatement_policy,
        semantic_support_context_policy=semantic_support_context_policy,
        support_context_cache=support_context_cache,
    )
    latency_seconds = config.latency_factor * math.exp(-config.latency_exponent * activation)
    score = _presentation_score(activation, config.retrieval_threshold)
    components = ActivationComponents(
        base_level=base_level,
        spreading=spreading,
        partial_match=accessibility_partial + conjunction,
        noise=noise,
        total=activation,
        current_state=current_state,
        context_reinstatement=context_reinstatement.activation_contribution,
    )
    matched_entities = len(set(effective_entity_ids).intersection(candidate.entity_ids))
    text_coverage = text_match.coverage
    text_cue_fit = text_match.cue_fit
    slot_fit_source = _slot_fit_source(candidate, slot_fit)
    observation_evidence_ids = _observation_evidence_ids(candidate)
    spread_hop = (
        spreading_metadata.hop if spreading_metadata is not None and spreading > 0.0 else None
    )
    spread_sources = (
        tuple(spreading_metadata.sources)
        if spreading_metadata is not None and spreading > 0.0
        else ()
    )
    learned_edges = (
        spreading_metadata.learned_association_count
        if spreading_metadata is not None and spreading > 0.0
        else 0
    )
    diagnostics = RetrievalDiagnostics(
        rank_activation=rank_activation,
        accessibility_partial=accessibility_partial,
        ranking_partial=ranking_partial,
        conjunction=conjunction,
        text_coverage=text_coverage,
        text_cue_fit=text_cue_fit,
        temporal_mode=temporal_mode.value,
        base_level=base_level,
        spreading=spreading,
        current_state=current_state,
        reference_count=len(reference_traces),
        matched_entities=matched_entities,
        cue_entity_count=len(effective_entity_ids),
        spread_hop=spread_hop,
        spread_sources=spread_sources,
        learned_edges=learned_edges,
        slot_fit=slot_fit,
        structured_adjustment=structured_adjustment,
        slot_fit_source=slot_fit_source,
        semantic_slot_key=candidate.slot_key,
        semantic_status=candidate.semantic_status,
        observation_evidence_ids=observation_evidence_ids,
        support_provenance=tuple(support_provenance),
        selected_support_revision_key=selected_support_revision_key,
        context_match=context_match,
        context_reinstatement=context_reinstatement,
        activation_before_context=activation_before_context,
        support_context=support_context,
    )
    diagnostics = with_threshold_crossing(
        diagnostics,
        retrieval_threshold=config.retrieval_threshold,
        activation_after_context=activation,
    )
    reason = _build_reason(
        activation=activation,
        base_level=base_level,
        spreading=spreading,
        partial_match=accessibility_partial,
        reference_count=len(reference_traces),
        matched_entities=matched_entities,
        cue_entity_count=len(effective_entity_ids),
        spreading_metadata=spreading_metadata,
        current_state=current_state,
        conjunction=conjunction,
        rank_activation=rank_activation,
        text_coverage=text_coverage,
        text_cue_fit=text_cue_fit,
        temporal_mode=temporal_mode,
        slot_fit=slot_fit,
        structured_adjustment=structured_adjustment,
        slot_fit_source=slot_fit_source.value if slot_fit_source is not None else None,
        eligibility=diagnostics.eligibility.value,
        admission_reason=diagnostics.admission_reason,
        semantic_slot_key=diagnostics.semantic_slot_key,
        semantic_status=diagnostics.semantic_status,
        selected_support_revision_key=diagnostics.selected_support_revision_key,
        spread_hop=diagnostics.spread_hop,
        spread_sources=diagnostics.spread_sources,
        learned_edges=diagnostics.learned_edges,
    )
    return (
        RecallResult(
            memory_kind=candidate.memory_kind,
            memory=candidate.memory,
            activation=activation,
            score=score,
            latency_seconds=latency_seconds,
            components=components,
            reason=reason,
            diagnostics=diagnostics,
        ),
        rank_activation,
    )


def _multi_entity_conjunction_bonus(
    candidate: ActivationCandidate,
    *,
    effective_entity_ids: Sequence[str],
    config: ActivationConfig,
) -> float:
    if not config.enable_multi_entity_conjunction:
        return 0.0
    if len(effective_entity_ids) < 2:
        return 0.0
    overlap = set(effective_entity_ids).intersection(candidate.entity_ids)
    if len(overlap) < 2:
        return 0.0
    return config.conjunction_weight


def _is_superseded_only_support_episode(
    result: RecallResult,
    support_index: Mapping[str, frozenset[SemanticMemoryStatus]],
) -> bool:
    if result.memory_kind is not MemoryKind.EPISODE:
        return False
    memory = result.memory
    if not isinstance(memory, StoredEpisode):
        return False
    statuses = support_index.get(memory.id, frozenset())
    stale = {SemanticMemoryStatus.SUPERSEDED, SemanticMemoryStatus.RETRACTED}
    live = {SemanticMemoryStatus.ACTIVE, SemanticMemoryStatus.CONTESTED}
    return bool(statuses & stale) and not bool(statuses & live)


def _result_identity(result: RecallResult) -> MemoryIdentity:
    return MemoryIdentity(memory_kind=result.memory_kind, memory_key=_memory_key(result))


def _memory_key(result: RecallResult) -> str:
    memory = result.memory
    if isinstance(memory, StoredEpisode):
        return memory.memory_key
    return memory.memory_key


def _presentation_score(activation: float, threshold: float) -> float:
    return 1.0 / (1.0 + math.exp(-(activation - threshold)))


def _build_reason(
    *,
    activation: float,
    base_level: float,
    spreading: float,
    partial_match: float,
    reference_count: int,
    matched_entities: int,
    cue_entity_count: int,
    spreading_metadata: SpreadingMetadata | None,
    current_state: float = 0.0,
    conjunction: float = 0.0,
    rank_activation: float | None = None,
    text_coverage: float | None = None,
    text_cue_fit: float | None = None,
    temporal_mode: TemporalRetrievalMode | None = None,
    slot_fit: float | None = None,
    structured_adjustment: float = 0.0,
    slot_fit_source: str | None = None,
    eligibility: str | None = None,
    admission_reason: str | None = None,
    semantic_slot_key: str | None = None,
    semantic_status: SemanticMemoryStatus | None = None,
    selected_support_revision_key: str | None = None,
    spread_hop: int | None = None,
    spread_sources: Sequence[str] = (),
    learned_edges: int = 0,
) -> str:
    reason = (
        f"activation={activation:.3f}; base={base_level:.3f}; "
        f"spread={spreading:.3f}; partial={partial_match:.3f}; "
        f"references={reference_count}; "
        f"matched_entities={matched_entities}/{cue_entity_count}"
    )
    if temporal_mode is not None:
        reason += f"; temporal_mode={temporal_mode.value}"
    if eligibility is not None:
        reason += f"; eligibility={eligibility}"
    if admission_reason is not None:
        reason += f"; admission_reason={admission_reason}"
    if rank_activation is not None and rank_activation != activation:
        reason += f"; rank_activation={rank_activation:.3f}"
    if text_coverage is not None and text_coverage > 0.0:
        reason += f"; text_coverage={text_coverage:.3f}"
    if text_cue_fit is not None and text_coverage is not None and text_cue_fit != text_coverage:
        reason += f"; text_cue_fit={text_cue_fit:.3f}"
    if slot_fit is not None:
        reason += f"; slot_fit={slot_fit:.2f}"
        if slot_fit_source is not None:
            reason += f"; slot_fit_source={slot_fit_source}"
    if semantic_slot_key is not None:
        reason += f"; semantic_slot={semantic_slot_key}"
    if semantic_status is not None:
        reason += f"; semantic_status={semantic_status.value}"
    if selected_support_revision_key is not None:
        reason += f"; supports_revision={selected_support_revision_key}"
    if structured_adjustment != 0.0:
        reason += f"; structured_adjustment={structured_adjustment:+.2f}"
    if current_state != 0.0:
        reason += f"; current_state={current_state:.3f}"
    if conjunction != 0.0:
        reason += f"; conjunction={conjunction:.3f}"
    if spreading > 0.0:
        if spread_hop is None and spreading_metadata is not None:
            spread_hop = spreading_metadata.hop
        if not spread_sources and spreading_metadata is not None:
            spread_sources = spreading_metadata.sources
        if learned_edges == 0 and spreading_metadata is not None:
            learned_edges = spreading_metadata.learned_association_count
        if spread_hop is not None:
            reason += f"; spread_hop={spread_hop}"
        if spread_sources:
            reason += f"; spread_sources={','.join(spread_sources)}"
        if learned_edges > 0:
            reason += f"; learned_edges={learned_edges}"
    return reason


def _text_match_metrics(
    cue_text: str | None,
    candidate_text: str,
    *,
    idf_weights: Mapping[str, float] | None,
    precision_enabled: bool,
) -> _TextMatchMetrics:
    if cue_text is None or not cue_text.strip():
        return _TextMatchMetrics(coverage=0.0, cue_fit=0.0)
    query_tokens, candidate_tokens, matched = _token_overlap(cue_text, candidate_text)
    coverage = _coverage_from_overlap(query_tokens, candidate_tokens, matched, idf_weights)
    cue_fit = (
        _cue_fit_from_overlap(query_tokens, candidate_tokens, matched, idf_weights)
        if precision_enabled
        else coverage
    )
    return _TextMatchMetrics(coverage=coverage, cue_fit=cue_fit)


def _slot_fit_source(
    candidate: ActivationCandidate, slot_fit: float | None
) -> SlotFitSource | None:
    if slot_fit is None:
        return None
    if candidate.memory_kind is MemoryKind.EPISODE:
        return SlotFitSource.SUPPORT
    if candidate.memory_kind is MemoryKind.SEMANTIC:
        return SlotFitSource.SEMANTIC
    return None


def _observation_evidence_ids(candidate: ActivationCandidate) -> tuple[str, ...]:
    memory = candidate.memory
    if isinstance(memory, StoredEpisode):
        return tuple(sorted({evidence.observation_id for evidence in memory.evidence}))
    if isinstance(memory, StoredSemanticMemory):
        return tuple(sorted({evidence.observation_id for evidence in memory.observation_evidence}))
    return ()


def _admission_eligibility_by_identity(
    *,
    cue: RetrievalCue,
    seeded_entity_ids: Sequence[str],
    temporal_mode: TemporalRetrievalMode,
    config: ActivationConfig,
    admitted_identities: set[MemoryIdentity],
    current_admitted: frozenset[MemoryIdentity],
) -> dict[MemoryIdentity, RetrievalEligibility]:
    if not admitted_identities:
        return {}
    default_eligibility: RetrievalEligibility
    if temporal_mode is TemporalRetrievalMode.HISTORICAL:
        default_eligibility = RetrievalEligibility.HISTORICAL_SLOT_ADMISSION
    elif cue.entity_ids or (config.enable_entity_slot_admission and seeded_entity_ids):
        default_eligibility = RetrievalEligibility.ENTITY_SLOT_ADMISSION
    else:
        default_eligibility = RetrievalEligibility.SEMANTIC_SLOT_ADMISSION
    eligibility: dict[MemoryIdentity, RetrievalEligibility] = {}
    for identity in admitted_identities:
        if identity in current_admitted:
            eligibility[identity] = RetrievalEligibility.SEMANTIC_CURRENT_ADMISSION
        else:
            eligibility[identity] = default_eligibility
    return eligibility


def _annotate_candidate_eligibility(
    result: RecallResult,
    *,
    admitted_identities: set[MemoryIdentity],
    admission_eligibility: Mapping[MemoryIdentity, RetrievalEligibility],
    semantic_relevance: _SemanticRelevanceDetail | None = None,
) -> RecallResult:
    identity = _result_identity(result)
    diagnostics = result.diagnostics
    if diagnostics is None:
        return result
    semantic_memory = result.memory if isinstance(result.memory, StoredSemanticMemory) else None
    if identity not in admitted_identities:
        if semantic_relevance is not None:
            return replace(
                result,
                diagnostics=_apply_semantic_relevance_diagnostics(
                    diagnostics,
                    semantic_relevance,
                    memory=semantic_memory,
                ),
            )
        return result
    eligibility = admission_eligibility.get(identity, RetrievalEligibility.SEMANTIC_SLOT_ADMISSION)
    if semantic_relevance is not None:
        updated_diagnostics = replace(
            _apply_semantic_relevance_diagnostics(
                diagnostics,
                semantic_relevance,
                memory=semantic_memory,
            ),
            eligibility=eligibility,
            admission_reason=eligibility.value,
            soft_admitted=eligibility is not RetrievalEligibility.THRESHOLD,
        )
    else:
        updated_diagnostics = replace(
            diagnostics,
            eligibility=eligibility,
            admission_reason=eligibility.value,
            soft_admitted=eligibility is not RetrievalEligibility.THRESHOLD,
        )
    return replace(
        result,
        diagnostics=updated_diagnostics,
        reason=f"{_build_reason_from_diagnostics(result, updated_diagnostics)}; soft_admitted=true",
    )


def _apply_semantic_relevance_diagnostics(
    diagnostics: RetrievalDiagnostics,
    semantic_relevance: _SemanticRelevanceDetail,
    *,
    memory: StoredSemanticMemory | None = None,
) -> RetrievalDiagnostics:
    tier = _relevance_tier(semantic_relevance)
    updated = replace(
        diagnostics,
        direct_cue_fit=semantic_relevance.direct_fit,
        direct_value_fit=semantic_relevance.direct_value_fit,
        direct_predicate_fit=semantic_relevance.direct_predicate_fit,
        evidence_linked_fit=semantic_relevance.evidence_fit,
        associative_fit=semantic_relevance.associative_fit,
        structured_association_fit=semantic_relevance.structured_fit,
        semantic_relevance=semantic_relevance.combined,
        matched_direct_features=semantic_relevance.matched_direct_features,
        matched_evidence_features=semantic_relevance.matched_evidence_features,
        association_path=semantic_relevance.association_path,
        relevance_tier=tier.value,
    )
    if memory is None:
        return updated
    return replace(
        updated,
        canonical_object_value=memory.object_value,
        cardinality=memory.cardinality.value,
    )


def _build_reason_from_diagnostics(
    result: RecallResult,
    diagnostics: RetrievalDiagnostics,
) -> str:
    return _build_reason(
        activation=result.activation,
        base_level=diagnostics.base_level,
        spreading=diagnostics.spreading,
        partial_match=diagnostics.accessibility_partial,
        reference_count=diagnostics.reference_count,
        matched_entities=diagnostics.matched_entities,
        cue_entity_count=diagnostics.cue_entity_count,
        spreading_metadata=None,
        current_state=diagnostics.current_state,
        conjunction=diagnostics.conjunction,
        rank_activation=diagnostics.rank_activation,
        text_coverage=diagnostics.text_coverage,
        text_cue_fit=diagnostics.text_cue_fit,
        temporal_mode=TemporalRetrievalMode(diagnostics.temporal_mode),
        slot_fit=diagnostics.slot_fit,
        structured_adjustment=diagnostics.structured_adjustment,
        slot_fit_source=(
            diagnostics.slot_fit_source.value if diagnostics.slot_fit_source is not None else None
        ),
        eligibility=diagnostics.eligibility.value,
        admission_reason=diagnostics.admission_reason,
        semantic_slot_key=diagnostics.semantic_slot_key,
        semantic_status=diagnostics.semantic_status,
        selected_support_revision_key=diagnostics.selected_support_revision_key,
    )


def _seed_entity_ids_from_text(
    cue: RetrievalCue,
    candidates: Sequence[ActivationCandidate],
    config: ActivationConfig,
) -> tuple[str, ...]:
    if not config.enable_text_entity_seeding:
        return ()
    if cue.entity_ids:
        return ()
    if not cue.text or not cue.text.strip():
        return ()
    cue_tokens = _tokenize(cue.text)
    if not cue_tokens:
        return ()
    seeded: set[str] = set()
    for candidate in candidates:
        candidate_tokens = _tokenize(candidate.text)
        for entity_id in candidate.entity_ids:
            if entity_id in seeded:
                continue
            entity_tokens = _tokenize(entity_id)
            if entity_tokens.intersection(cue_tokens):
                seeded.add(entity_id)
                continue
            if entity_id.lower() in cue_tokens:
                seeded.add(entity_id)
                continue
            if entity_id in candidate_tokens and entity_id.lower() in cue_tokens:
                seeded.add(entity_id)
    return tuple(sorted(seeded))


def _seed_tag_tokens_from_text(
    cue: RetrievalCue,
    candidates: Sequence[ActivationCandidate],
    config: ActivationConfig,
) -> tuple[str, ...]:
    if not config.enable_incident_tag_seeding:
        return ()
    if not cue.text or not cue.text.strip():
        return ()
    cue_tokens = _tokenize(cue.text)
    if not cue_tokens:
        return ()
    seeded: set[str] = set()
    for candidate in candidates:
        for tag in _candidate_tag_tokens(candidate):
            if tag in cue_tokens:
                seeded.add(tag)
    return tuple(sorted(seeded))


def _candidate_tag_tokens(candidate: ActivationCandidate) -> set[str]:
    memory = candidate.memory
    if not isinstance(memory, StoredEpisode):
        return set()
    metadata = memory.metadata
    tags: set[str] = set()
    raw_tags = metadata.get("tags")
    if isinstance(raw_tags, (list, tuple, set, frozenset)):
        tags.update(_normalise_tag(token) for token in raw_tags if isinstance(token, str))
    episode_meta = metadata.get("episode")
    if isinstance(episode_meta, Mapping):
        episode_tags = episode_meta.get("tags")
        if isinstance(episode_tags, (list, tuple, set, frozenset)):
            tags.update(_normalise_tag(token) for token in episode_tags if isinstance(token, str))
    return {tag for tag in tags if tag}


def _normalise_tag(value: str) -> str:
    return _normalise_text(value).replace(" ", "-")


def _semantic_slot_admission_identities(
    candidates: Sequence[ActivationCandidate],
    cue: RetrievalCue,
    *,
    config: ActivationConfig,
    seeded_entity_ids: tuple[str, ...],
    current_state_cue: bool,
    valid_at: datetime | None,
    temporal_mode: TemporalRetrievalMode | None = None,
    scored: Sequence[RecallResult] | None = None,
    rank_by_identity: Mapping[MemoryIdentity, float] | None = None,
    as_of: datetime | None = None,
) -> _SemanticAdmissionOutcome:
    empty = _SemanticAdmissionOutcome(
        admitted=frozenset(),
        matched_semantics=frozenset(),
        below_soft_floor=frozenset(),
        capped_out=frozenset(),
        current_admitted=frozenset(),
    )
    if not _slot_admission_active(
        cue,
        config=config,
        current_state_cue=current_state_cue,
        seeded_entity_ids=seeded_entity_ids,
        temporal_mode=temporal_mode,
    ):
        return empty
    if scored is None or rank_by_identity is None or as_of is None:
        raise ValidationError(
            "Bounded semantic admission requires scored results, rank activations, and as_of."
        )

    effective_sources = cue.entity_ids if cue.entity_ids else seeded_entity_ids
    cue_tokens = _tokenize(cue.text) if cue.text else set()
    distinctive_tokens = cue_tokens - config.current_state_cue_tokens

    activation_by_identity = {_result_identity(result): result.activation for result in scored}
    matched_semantics: list[tuple[MemoryIdentity, float]] = []
    structured_cue = (
        cue.predicate is not None or cue.object_value is not None or bool(cue.entity_ids)
    )
    for candidate in candidates:
        if candidate.memory_kind is not MemoryKind.SEMANTIC:
            continue
        if not _semantic_eligible_for_soft_admission(
            candidate,
            valid_at=valid_at,
            as_of=as_of,
        ):
            continue
        if not _semantic_slot_matches_cue(
            candidate,
            cue,
            effective_sources=effective_sources,
            current_state_cue=current_state_cue,
            distinctive_tokens=distinctive_tokens,
            config=config,
        ):
            continue
        activation = activation_by_identity.get(candidate.identity)
        if activation is None:
            continue
        matched_semantics.append((candidate.identity, activation))

    matched_identity_set = frozenset(identity for identity, _ in matched_semantics)
    below_soft_floor: set[MemoryIdentity] = set()
    above_floor: list[tuple[MemoryIdentity, float]] = []
    for identity, activation in matched_semantics:
        if not structured_cue and activation < config.semantic_soft_admission_floor:
            below_soft_floor.add(identity)
        else:
            above_floor.append((identity, rank_by_identity.get(identity, activation)))

    above_floor.sort(key=lambda item: -item[1])
    admitted_semantics: set[MemoryIdentity] = set()
    capped_out: set[MemoryIdentity] = set()
    for index, (identity, _) in enumerate(above_floor):
        if index >= config.max_soft_admitted_semantics:
            capped_out.add(identity)
        else:
            admitted_semantics.add(identity)

    episode_by_id: dict[str, ActivationCandidate] = {}
    for candidate in candidates:
        if candidate.memory_kind is MemoryKind.EPISODE and isinstance(
            candidate.memory, StoredEpisode
        ):
            episode_by_id[candidate.memory.id] = candidate

    admitted: set[MemoryIdentity] = set(admitted_semantics)
    for candidate in candidates:
        if candidate.identity not in admitted_semantics:
            continue
        memory = candidate.memory
        if not isinstance(memory, StoredSemanticMemory):
            continue
        for derivation in memory.derivations:
            if derivation.relation is not SemanticDerivationRelation.SUPPORTS:
                continue
            episode_candidate = episode_by_id.get(derivation.episode_id)
            if episode_candidate is not None:
                admitted.add(episode_candidate.identity)

    return _SemanticAdmissionOutcome(
        admitted=frozenset(admitted),
        matched_semantics=matched_identity_set,
        below_soft_floor=frozenset(below_soft_floor),
        capped_out=frozenset(capped_out),
        current_admitted=frozenset(),
    )


def _matching_semantic_slot_identities(
    candidates: Sequence[ActivationCandidate],
    cue: RetrievalCue,
    *,
    seeded_entity_ids: tuple[str, ...],
    current_state_cue: bool,
    config: ActivationConfig,
) -> tuple[set[MemoryIdentity], set[str]]:
    effective_sources = cue.entity_ids if cue.entity_ids else seeded_entity_ids
    cue_tokens = _tokenize(cue.text) if cue.text else set()
    distinctive_tokens = cue_tokens - config.current_state_cue_tokens
    matched: set[MemoryIdentity] = set()
    matched_support_episode_ids: set[str] = set()
    for candidate in candidates:
        if candidate.memory_kind is not MemoryKind.SEMANTIC:
            continue
        if not _semantic_slot_matches_cue(
            candidate,
            cue,
            effective_sources=effective_sources,
            current_state_cue=current_state_cue,
            distinctive_tokens=distinctive_tokens,
            config=config,
        ):
            continue
        matched.add(candidate.identity)
        memory = candidate.memory
        if not isinstance(memory, StoredSemanticMemory):
            continue
        for derivation in memory.derivations:
            if derivation.relation is SemanticDerivationRelation.SUPPORTS:
                matched_support_episode_ids.add(derivation.episode_id)
    return matched, matched_support_episode_ids


def _semantic_slot_matches_cue(
    candidate: ActivationCandidate,
    cue: RetrievalCue,
    *,
    effective_sources: Sequence[str],
    current_state_cue: bool,
    distinctive_tokens: set[str],
    config: ActivationConfig,
) -> bool:
    return _semantic_fields_match_cue(
        predicate=candidate.predicate,
        entity_ids=candidate.entity_ids,
        text=candidate.text,
        object_value=candidate.object_value,
        cue=cue,
        effective_sources=effective_sources,
        current_state_cue=current_state_cue,
        distinctive_tokens=distinctive_tokens,
        config=config,
    )


def _stored_semantic_matches_cue(
    memory: StoredSemanticMemory,
    cue: RetrievalCue,
    *,
    effective_sources: Sequence[str],
    current_state_cue: bool,
    distinctive_tokens: set[str],
    config: ActivationConfig,
) -> bool:
    entity_ids = {entity.entity_id for entity in memory.entities}
    if memory.subject_entity_id:
        entity_ids.add(memory.subject_entity_id)
    if memory.object_entity_id:
        entity_ids.add(memory.object_entity_id)
    return _semantic_fields_match_cue(
        predicate=memory.predicate,
        entity_ids=tuple(sorted(entity_ids)),
        text=memory.statement,
        object_value=memory.object_value,
        cue=cue,
        effective_sources=effective_sources,
        current_state_cue=current_state_cue,
        distinctive_tokens=distinctive_tokens,
        config=config,
    )


def _semantic_fields_match_cue(
    *,
    predicate: str | None,
    entity_ids: Sequence[str],
    text: str,
    object_value: str | None,
    cue: RetrievalCue,
    effective_sources: Sequence[str],
    current_state_cue: bool,
    distinctive_tokens: set[str],
    config: ActivationConfig,
) -> bool:
    has_explicit_constraint = False
    if cue.predicate is not None:
        has_explicit_constraint = True
        if _normalised_equality(cue.predicate, predicate) < 1.0:
            return False
    if cue.object_value is not None:
        has_explicit_constraint = True
        if _normalised_equality(cue.object_value, object_value) < 1.0:
            return False
    if cue.entity_ids:
        has_explicit_constraint = True
        if not set(cue.entity_ids).intersection(entity_ids):
            return False
    if (
        not cue.entity_ids
        and effective_sources
        and (cue.predicate is not None or cue.object_value is not None)
        and not set(effective_sources).intersection(entity_ids)
    ):
        return False
    if has_explicit_constraint:
        return True
    if effective_sources:
        return bool(set(effective_sources).intersection(entity_ids))
    if current_state_cue and distinctive_tokens:
        statement_tokens = _tokenize(text)
        object_tokens = _tokenize(object_value or "")
        if distinctive_tokens.intersection(statement_tokens.union(object_tokens)):
            return True
    if config.enable_lexical_slot_matching and distinctive_tokens:
        semantic_tokens = _semantic_lexical_tokens(predicate, object_value, text)
        overlap = distinctive_tokens.intersection(semantic_tokens)
        if len(overlap) >= config.lexical_slot_min_overlap:
            return True
    return False


def _semantic_slot_fit_indexes(
    candidates: Sequence[ActivationCandidate],
    cue: RetrievalCue,
    *,
    temporal_mode: TemporalRetrievalMode,
    effective_entities: Sequence[str],
) -> tuple[dict[MemoryIdentity, float | None], dict[str, list[SupportProvenance]]]:
    semantic_slot_fit_by_identity: dict[MemoryIdentity, float | None] = {}
    episode_support_fits: dict[str, list[SupportProvenance]] = defaultdict(list)
    for candidate in candidates:
        if candidate.memory_kind is not MemoryKind.SEMANTIC:
            continue
        fit = _semantic_slot_fit(
            candidate,
            cue,
            temporal_mode=temporal_mode,
            effective_entities=effective_entities,
        )
        semantic_slot_fit_by_identity[candidate.identity] = fit
        memory = candidate.memory
        if not isinstance(memory, StoredSemanticMemory):
            continue
        for derivation in memory.derivations:
            if derivation.relation is SemanticDerivationRelation.SUPPORTS:
                episode_support_fits[derivation.episode_id].append(
                    SupportProvenance(
                        semantic_memory_key=memory.memory_key,
                        semantic_revision_key=memory.revision_key,
                        semantic_slot_key=memory.slot_key,
                        semantic_status=memory.status,
                        contribution_score=derivation.contribution_score,
                        slot_fit=fit,
                        semantic_valid_from=memory.valid_from,
                        semantic_valid_until=memory.valid_until,
                    )
                )
    return semantic_slot_fit_by_identity, episode_support_fits


def _candidate_slot_fit(
    candidate: ActivationCandidate,
    *,
    semantic_slot_fit_by_identity: Mapping[MemoryIdentity, float | None],
    episode_support_fits: Mapping[str, Sequence[SupportProvenance]],
) -> _SlotFitSelection:
    if candidate.memory_kind is MemoryKind.SEMANTIC:
        return _SlotFitSelection(slot_fit=semantic_slot_fit_by_identity.get(candidate.identity))
    if candidate.memory_kind is MemoryKind.EPISODE and isinstance(candidate.memory, StoredEpisode):
        provenance_by_revision = {
            item.semantic_revision_key: item for item in candidate.support_provenance
        }
        for fit_item in episode_support_fits.get(candidate.memory.id, ()):
            provenance_by_revision[fit_item.semantic_revision_key] = fit_item
        supported = tuple(provenance_by_revision.values())
        return _support_slot_fit(supported)
    return _SlotFitSelection(slot_fit=None)


def _support_slot_fit(supported_fits: Sequence[SupportProvenance]) -> _SlotFitSelection:
    ordered_provenance = tuple(
        sorted(
            supported_fits,
            key=lambda fit: (
                fit.semantic_slot_key,
                fit.semantic_memory_key,
                fit.semantic_revision_key,
            ),
        )
    )
    fits = [fit for fit in supported_fits if fit.slot_fit is not None]
    if not fits:
        return _SlotFitSelection(slot_fit=None, support_provenance=ordered_provenance)
    selected = max(
        fits,
        key=lambda fit: (
            fit.slot_fit if fit.slot_fit is not None else -1.0,
            fit.contribution_score,
            fit.semantic_revision_key,
        ),
    )
    return _SlotFitSelection(
        slot_fit=selected.slot_fit,
        support_provenance=ordered_provenance,
        selected_support_revision_key=selected.semantic_revision_key,
    )


def _semantic_slot_fit(
    candidate: ActivationCandidate,
    cue: RetrievalCue,
    *,
    temporal_mode: TemporalRetrievalMode,
    effective_entities: Sequence[str],
) -> float | None:
    if candidate.memory_kind is not MemoryKind.SEMANTIC:
        return None
    if not _slot_fit_applicable(cue, temporal_mode, effective_entities):
        return None
    if not _structured_constraints_match(
        candidate,
        cue,
        temporal_mode=temporal_mode,
        effective_entities=effective_entities,
    ):
        return 0.0
    if temporal_mode is TemporalRetrievalMode.NEUTRAL:
        return 1.0
    if _temporal_slot_compatible(candidate, temporal_mode):
        return 1.0
    return 0.0


def _slot_fit_applicable(
    cue: RetrievalCue,
    temporal_mode: TemporalRetrievalMode,
    effective_entities: Sequence[str],
) -> bool:
    if cue.predicate is not None or cue.object_value is not None:
        return True
    if temporal_mode is TemporalRetrievalMode.NEUTRAL:
        return False
    return bool(cue.entity_ids or effective_entities)


def _structured_constraints_match(
    candidate: ActivationCandidate,
    cue: RetrievalCue,
    *,
    temporal_mode: TemporalRetrievalMode,
    effective_entities: Sequence[str],
) -> bool:
    if cue.predicate is not None:
        if _normalised_equality(cue.predicate, candidate.predicate) < 1.0:
            return False
    if cue.object_value is not None:
        if _normalised_equality(cue.object_value, candidate.object_value) < 1.0:
            return False
    required_entities: Sequence[str]
    if cue.entity_ids:
        required_entities = cue.entity_ids
    elif effective_entities and (cue.predicate is not None or cue.object_value is not None):
        required_entities = effective_entities
    elif temporal_mode is not TemporalRetrievalMode.NEUTRAL:
        required_entities = effective_entities
    else:
        required_entities = ()
    if required_entities and not set(required_entities).intersection(candidate.entity_ids):
        return False
    return True


def _temporal_slot_compatible(
    candidate: ActivationCandidate,
    temporal_mode: TemporalRetrievalMode,
) -> bool:
    if temporal_mode is TemporalRetrievalMode.CURRENT:
        return candidate.semantic_status is SemanticMemoryStatus.ACTIVE
    if temporal_mode is TemporalRetrievalMode.HISTORICAL:
        return True
    return False


def _structured_rank_adjustment(
    slot_fit: float | None,
    *,
    mismatch_penalty: float,
) -> float:
    if slot_fit is None:
        return 0.0
    return mismatch_penalty * (slot_fit - 0.5)


def _calculate_partial_match(
    candidate: ActivationCandidate,
    cue: RetrievalCue,
    config: ActivationConfig,
    *,
    effective_entity_ids: Sequence[str] = (),
    text_similarity: Callable[[str, str], float],
) -> float:
    mismatches: list[float] = []
    weights: list[float] = []

    if cue.text and cue.text.strip():
        similarity = text_similarity(cue.text, candidate.text)
        mismatches.append(similarity - 1.0)
        weights.append(_PARTIAL_MATCH_WEIGHTS["text"])

    if cue.subject_id is not None:
        similarity = float(cue.subject_id == candidate.subject_id)
        mismatches.append(similarity - 1.0)
        weights.append(_PARTIAL_MATCH_WEIGHTS["subject"])

    entity_ids_for_match = cue.entity_ids if cue.entity_ids else effective_entity_ids
    if entity_ids_for_match:
        similarity = _jaccard_similarity(entity_ids_for_match, candidate.entity_ids)
        mismatches.append(similarity - 1.0)
        entity_weight = _PARTIAL_MATCH_WEIGHTS["entities"]
        if not cue.entity_ids and effective_entity_ids:
            entity_weight = config.seeded_entity_partial_match_weight
        weights.append(entity_weight)

    if cue.predicate is not None:
        similarity = _normalised_equality(cue.predicate, candidate.predicate)
        mismatches.append(similarity - 1.0)
        weights.append(_PARTIAL_MATCH_WEIGHTS["predicate"])

    if cue.object_value is not None:
        similarity = _normalised_equality(cue.object_value, candidate.object_value)
        mismatches.append(similarity - 1.0)
        weights.append(_PARTIAL_MATCH_WEIGHTS["object"])

    if cue.qualifiers:
        similarity = _qualifier_similarity(cue.qualifiers, candidate.qualifiers)
        mismatches.append(similarity - 1.0)
        weights.append(_PARTIAL_MATCH_WEIGHTS["qualifiers"])

    if not mismatches:
        return 0.0

    average_mismatch = sum(m * w for m, w in zip(mismatches, weights, strict=True)) / sum(weights)
    return config.mismatch_penalty * average_mismatch


def _text_query_coverage(
    query: str,
    candidate_text: str,
    *,
    idf_weights: Mapping[str, float] | None = None,
) -> float:
    query_tokens, candidate_tokens, matched = _token_overlap(query, candidate_text)
    return _coverage_from_overlap(query_tokens, candidate_tokens, matched, idf_weights)


def _coverage_from_overlap(
    query_tokens: set[str],
    candidate_tokens: set[str],
    matched: set[str],
    idf_weights: Mapping[str, float] | None,
) -> float:
    if not query_tokens or not candidate_tokens or not matched:
        return 0.0
    if idf_weights is None:
        return len(matched) / len(query_tokens)
    weighted_match = math.fsum(idf_weights.get(token, 1.0) for token in matched)
    weighted_total = math.fsum(idf_weights.get(token, 1.0) for token in query_tokens)
    if weighted_total <= 0.0:
        return 0.0
    return _bounded_unit_interval(weighted_match / weighted_total)


def _text_cue_fit(
    query: str,
    candidate_text: str,
    *,
    idf_weights: Mapping[str, float] | None = None,
) -> float:
    query_tokens, candidate_tokens, matched = _token_overlap(query, candidate_text)
    return _cue_fit_from_overlap(query_tokens, candidate_tokens, matched, idf_weights)


def _cue_fit_from_overlap(
    query_tokens: set[str],
    candidate_tokens: set[str],
    matched: set[str],
    idf_weights: Mapping[str, float] | None,
) -> float:
    if not query_tokens or not candidate_tokens or not matched:
        return 0.0
    if idf_weights is None:
        query_weight = float(len(query_tokens))
        candidate_weight = float(len(candidate_tokens))
        matched_weight = float(len(matched))
    else:
        query_weight = math.fsum(idf_weights.get(token, 1.0) for token in query_tokens)
        candidate_weight = math.fsum(idf_weights.get(token, 1.0) for token in candidate_tokens)
        matched_weight = math.fsum(idf_weights.get(token, 1.0) for token in matched)
    if query_weight <= 0.0 or candidate_weight <= 0.0:
        return 0.0
    recall = matched_weight / query_weight
    precision = matched_weight / candidate_weight
    denominator = precision + recall
    if denominator <= 0.0:
        return 0.0
    return _bounded_unit_interval(2.0 * precision * recall / denominator)


def _bounded_unit_interval(value: float) -> float:
    """Remove only round-off beyond the closed unit interval.

    A weighted overlap is mathematically bounded by one.  A ratio that is more
    than one by a few ulps is a summation artefact, not an extra match; larger
    values remain visible to the diagnostics validation as a real defect.
    """
    tolerance = 1e-12
    if -tolerance <= value < 0.0:
        return 0.0
    if 1.0 < value <= 1.0 + tolerance:
        return 1.0
    return value


def _token_overlap(
    query: str,
    candidate_text: str,
) -> tuple[set[str], set[str], set[str]]:
    query_tokens = _tokenize(query)
    if not query_tokens:
        return set(), set(), set()
    candidate_tokens = _tokenize(candidate_text)
    if not candidate_tokens:
        return query_tokens, set(), set()
    return query_tokens, candidate_tokens, query_tokens.intersection(candidate_tokens)


def _candidate_idf_weights(
    candidates: Sequence[ActivationCandidate],
) -> dict[str, float]:
    document_count = len(candidates)
    if document_count == 0:
        return {}
    frequencies: dict[str, int] = {}
    for candidate in candidates:
        for token in _tokenize(candidate.text):
            frequencies[token] = frequencies.get(token, 0) + 1
    return {
        token: math.log((document_count + 1) / (count + 1)) + 1.0
        for token, count in frequencies.items()
    }


def _cue_requests_current_state(cue: RetrievalCue, config: ActivationConfig) -> bool:
    if not cue.text or not cue.text.strip():
        return False
    cue_tokens = _intent_tokens(cue.text)
    return bool(cue_tokens.intersection(config.current_state_cue_tokens))


def _current_state_activation(
    candidate: ActivationCandidate,
    *,
    current_state_cue: bool,
    config: ActivationConfig,
    episode_support_index: Mapping[str, frozenset[SemanticMemoryStatus]],
    current_state_policy_active: bool,
    matched_slot_identities: set[MemoryIdentity],
    matched_support_episode_ids: set[str],
) -> float:
    if not current_state_policy_active:
        return 0.0
    if candidate.memory_kind is MemoryKind.SEMANTIC:
        if candidate.identity not in matched_slot_identities:
            return 0.0
    elif candidate.memory_kind is MemoryKind.EPISODE and isinstance(
        candidate.memory, StoredEpisode
    ):
        if candidate.memory.id not in matched_support_episode_ids:
            return 0.0
    else:
        return 0.0
    if candidate.semantic_status in (
        SemanticMemoryStatus.SUPERSEDED,
        SemanticMemoryStatus.RETRACTED,
    ):
        return -config.current_state_weight
    bonus = 0.0
    if candidate.semantic_status is SemanticMemoryStatus.ACTIVE:
        bonus += config.current_state_weight * 0.5
    if candidate.last_supported_at is not None and candidate.slot_key is not None:
        bonus += config.current_state_weight * 0.25
    if current_state_cue and candidate.semantic_status is SemanticMemoryStatus.ACTIVE:
        bonus += config.current_state_weight
    if current_state_cue and candidate.slot_key is not None and candidate.semantic_status is None:
        bonus -= config.current_state_weight * 0.25

    if (
        current_state_cue
        and candidate.memory_kind is MemoryKind.EPISODE
        and isinstance(candidate.memory, StoredEpisode)
    ):
        statuses = episode_support_index.get(candidate.memory.id, frozenset())
        if SemanticMemoryStatus.ACTIVE in statuses:
            bonus += config.current_state_weight
        if statuses & {
            SemanticMemoryStatus.SUPERSEDED,
            SemanticMemoryStatus.RETRACTED,
        }:
            bonus -= config.current_state_weight

    return bonus


def _collapse_results(
    results: Sequence[RecallResult],
    *,
    limit: int,
    config: ActivationConfig,
    support_index: Mapping[str, frozenset[SemanticMemoryStatus]],
    slot_index: Mapping[str, str],
) -> list[RecallResult]:
    selected: list[RecallResult] = []
    for result in results:
        if len(selected) >= limit:
            break
        if (
            _find_collapse_match(
                selected,
                result,
                config=config,
                support_index=support_index,
                slot_index=slot_index,
            )
            is not None
        ):
            continue
        selected.append(result)
    return selected


def _find_collapse_match(
    selected: Sequence[RecallResult],
    candidate: RecallResult,
    *,
    config: ActivationConfig,
    support_index: Mapping[str, frozenset[SemanticMemoryStatus]],
    slot_index: Mapping[str, str],
) -> tuple[str, str, str] | None:
    for existing in selected:
        reason = _collapse_reason(
            existing,
            candidate,
            config=config,
            support_index=support_index,
            slot_index=slot_index,
        )
        if reason is None:
            continue
        winner_key = _memory_key(existing)
        collapse_key = _recall_identity_from_result(existing, slot_index=slot_index)
        if collapse_key is None:
            collapse_key = winner_key
        return reason, winner_key, collapse_key
    return None


def _apply_collapse_diagnostics(
    result: RecallResult,
    collapse_diagnostics: Mapping[MemoryIdentity, tuple[str, str, str]],
) -> RecallResult:
    identity = _result_identity(result)
    collapse = collapse_diagnostics.get(identity)
    if collapse is None or result.diagnostics is None:
        return result
    reason, collapsed_into, collapse_key = collapse
    return replace(
        result,
        diagnostics=replace(
            result.diagnostics,
            collapse_reason=reason,
            collapsed_into=collapsed_into,
            collapse_key=collapse_key,
        ),
    )


def _semantic_recall_identity(memory: StoredSemanticMemory) -> str:
    if memory.cardinality is SemanticCardinality.MANY:
        return memory.memory_key
    return memory.slot_key


def _recall_identity_from_result(
    result: RecallResult,
    *,
    slot_index: Mapping[str, str],
) -> str | None:
    memory = result.memory
    if isinstance(memory, StoredSemanticMemory):
        return _semantic_recall_identity(memory)
    if isinstance(memory, StoredEpisode):
        return slot_index.get(memory.id)
    return None


def _relevance_tier(detail: _SemanticRelevanceDetail | None) -> RelevanceTier:
    if detail is None:
        return RelevanceTier.CONTEXTUAL
    if detail.direct_value_fit > 0.0:
        return RelevanceTier.DIRECT_VALUE
    if detail.direct_predicate_fit > 0.0:
        return RelevanceTier.DIRECT_SEMANTIC
    path = detail.association_path
    entity_associative = (
        detail.associative_fit if path is not None and path.hop_kind == "entity" else 0.0
    )
    contextual_associative = (
        detail.associative_fit
        if path is not None and path.hop_kind not in ("entity", "relationship")
        else 0.0
    )
    tier_candidates = (
        (entity_associative, RelevanceTier.ENTITY_ASSOCIATION),
        (detail.structured_fit, RelevanceTier.STRUCTURED_RELATION),
        (detail.evidence_fit, RelevanceTier.EVIDENCE_ASSOCIATION),
        (contextual_associative, RelevanceTier.CONTEXTUAL),
    )
    combined = detail.combined
    for fit, tier in tier_candidates:
        if fit > 0.0 and math.isclose(fit, combined, rel_tol=0.0, abs_tol=1e-9):
            return tier
    return RelevanceTier.CONTEXTUAL


def _eligible_sort_key(
    result: RecallResult,
    *,
    rank_by_identity: Mapping[MemoryIdentity, float],
    relevance_context: _SemanticRelevanceContext,
) -> tuple[float | int | str, ...]:
    identity = _result_identity(result)
    rank_activation = rank_by_identity[identity]
    memory = result.memory
    if (
        result.memory_kind is MemoryKind.SEMANTIC
        and isinstance(memory, StoredSemanticMemory)
        and memory.cardinality is SemanticCardinality.MANY
    ):
        detail = relevance_context.by_identity.get(identity)
        tier = _RELEVANCE_TIER_RANK[_relevance_tier(detail)]
        combined = detail.combined if detail is not None else 0.0
        effective_rank = rank_activation + (tier * _SEMANTIC_TIER_RANK_WEIGHT)
        return (
            -effective_rank,
            -combined,
            result.memory_kind.value,
            _memory_key(result),
        )
    return (
        -rank_activation,
        result.memory_kind.value,
        _memory_key(result),
    )


def _collapse_reason(
    left: RecallResult,
    right: RecallResult,
    *,
    config: ActivationConfig,
    support_index: Mapping[str, frozenset[SemanticMemoryStatus]],
    slot_index: Mapping[str, str],
) -> str | None:
    if config.enable_duplicate_collapse and _results_near_duplicate(
        left,
        right,
        config=config,
        slot_index=slot_index,
    ):
        return "near_duplicate"
    if config.collapse_same_slot_support and _results_same_slot_support(
        left,
        right,
        slot_index=slot_index,
    ):
        return "same_identity"
    return None


def _should_collapse(
    left: RecallResult,
    right: RecallResult,
    *,
    config: ActivationConfig,
    support_index: Mapping[str, frozenset[SemanticMemoryStatus]],
    slot_index: Mapping[str, str],
) -> bool:
    return (
        _collapse_reason(
            left,
            right,
            config=config,
            support_index=support_index,
            slot_index=slot_index,
        )
        is not None
    )


def _results_near_duplicate(
    left: RecallResult,
    right: RecallResult,
    *,
    config: ActivationConfig,
    slot_index: Mapping[str, str],
) -> bool:
    left_memory = left.memory
    right_memory = right.memory
    if isinstance(left_memory, StoredSemanticMemory) and isinstance(
        right_memory, StoredSemanticMemory
    ):
        if _semantic_recall_identity(left_memory) != _semantic_recall_identity(right_memory):
            return False
    left_fingerprint = _content_fingerprint_from_result(left)
    right_fingerprint = _content_fingerprint_from_result(right)
    if left_fingerprint and left_fingerprint == right_fingerprint:
        return True
    left_tokens = _collapse_jaccard_tokens(
        set(normalize_and_tokenize(_result_text(left))),
        config=config,
    )
    right_tokens = _collapse_jaccard_tokens(
        set(normalize_and_tokenize(_result_text(right))),
        config=config,
    )
    if not left_tokens or not right_tokens:
        return False
    intersection = len(left_tokens.intersection(right_tokens))
    union = len(left_tokens.union(right_tokens))
    if union == 0:
        return False
    return (intersection / union) >= config.duplicate_jaccard_threshold


def _results_same_slot_support(
    left: RecallResult,
    right: RecallResult,
    *,
    slot_index: Mapping[str, str],
) -> bool:
    left_key = _slot_support_group(left, slot_index)
    right_key = _slot_support_group(right, slot_index)
    if left_key is None or right_key is None or left_key != right_key:
        return False
    left_active_semantic = _is_active_semantic(left)
    right_active_semantic = _is_active_semantic(right)
    left_support_episode = _is_slot_support_episode(left, slot_index)
    right_support_episode = _is_slot_support_episode(right, slot_index)
    if left_active_semantic and right_support_episode:
        return False
    if right_active_semantic and left_support_episode:
        return False
    preferred = _preferred_same_slot_result(left, right)
    return preferred is left


def _is_slot_support_episode(
    result: RecallResult,
    slot_index: Mapping[str, str],
) -> bool:
    memory = result.memory
    if not isinstance(memory, StoredEpisode):
        return False
    return memory.id in slot_index


def _slot_support_group(
    result: RecallResult,
    slot_index: Mapping[str, str],
) -> str | None:
    memory = result.memory
    if isinstance(memory, StoredSemanticMemory):
        return _semantic_recall_identity(memory)
    if isinstance(memory, StoredEpisode):
        return slot_index.get(memory.id)
    return None


def _preferred_same_slot_result(left: RecallResult, right: RecallResult) -> RecallResult:
    left_semantic_active = _is_active_semantic(left)
    right_semantic_active = _is_active_semantic(right)
    if left_semantic_active and not right_semantic_active:
        return left
    if right_semantic_active and not left_semantic_active:
        return right
    if left.activation >= right.activation:
        return left
    return right


def _is_active_semantic(result: RecallResult) -> bool:
    memory = result.memory
    return isinstance(memory, StoredSemanticMemory) and memory.status is SemanticMemoryStatus.ACTIVE


def _collapse_near_duplicates(
    results: Sequence[RecallResult],
    *,
    limit: int,
    config: ActivationConfig,
) -> list[RecallResult]:
    return _collapse_results(
        results,
        limit=limit,
        config=config,
        support_index={},
        slot_index={},
    )


def _collapse_jaccard_tokens(tokens: set[str], *, config: ActivationConfig) -> set[str]:
    if not config.collapse_normalize_numeric_tokens:
        return tokens
    return {token for token in tokens if not token.isdigit()}


def _content_fingerprint_from_result(result: RecallResult) -> str | None:
    memory = result.memory
    metadata = memory.metadata
    if isinstance(memory, StoredEpisode):
        fingerprint = metadata.get("episode", {}).get("content_fingerprint")
    else:
        fingerprint = metadata.get("semantic", {}).get("content_fingerprint")
    return fingerprint if isinstance(fingerprint, str) and fingerprint else None


def _result_text(result: RecallResult) -> str:
    memory = result.memory
    if isinstance(memory, StoredEpisode):
        return memory.statement
    return memory.statement


def _tokenize(text: str) -> set[str]:
    return set(canonical_content_features(text))


def _intent_tokens(text: str) -> set[str]:
    return set(normalize_and_tokenize(text))


def _predicate_tokens(predicate: str | None) -> set[str]:
    return set(predicate_content_features(predicate))


def _semantic_lexical_tokens(
    predicate: str | None,
    object_value: str | None,
    text: str,
) -> set[str]:
    tokens: set[str] = set()
    tokens.update(predicate_content_features(predicate))
    tokens.update(canonical_content_features(object_value or ""))
    tokens.update(canonical_content_features(text))
    return tokens


def _episode_content_features(episode: ActivationCandidate) -> set[str]:
    features = set(canonical_content_features(episode.text))
    for entity_id in episode.entity_ids:
        features.update(canonical_content_features(entity_id))
    return features


def _episode_association_features(episode: ActivationCandidate) -> set[str]:
    features = set(canonical_content_features(episode.text))
    for entity_id in episode.entity_ids:
        if episode.subject_id and entity_id == episode.subject_id:
            continue
        features.update(canonical_content_features(entity_id))
    return features


def _cached_episode_association_features(
    episode: ActivationCandidate,
    cache: dict[int, frozenset[str]],
) -> frozenset[str]:
    # Candidates stay alive for the duration of the retrieval, so object identity
    # distinguishes even unusual inventories with duplicate memory identities.
    key = id(episode)
    if key not in cache:
        cache[key] = frozenset(_episode_association_features(episode))
    return cache[key]


def _entity_label_tokens(
    entity_ids: Sequence[str],
    *,
    subject_id: str | None,
) -> set[str]:
    tokens: set[str] = set()
    for entity_id in entity_ids:
        if subject_id and entity_id == subject_id:
            continue
        tokens.update(canonical_content_features(entity_id))
    return tokens


def _seed_qualifies_for_direct_entity_hop(
    seed: _SeedEpisodeMatch,
    entity_id: str,
) -> bool:
    matched = seed.matched_features
    if len(matched) >= _CONTEXTUAL_MIN_SHARED_FEATURES:
        return True
    if len(matched) != 1:
        return bool(matched)
    token = next(iter(matched))
    entity_tokens = frozenset(canonical_content_features(entity_id))
    if token in entity_tokens and len(entity_tokens) >= _CONTEXTUAL_MIN_SHARED_FEATURES:
        return False
    return False


def _semantic_memory_valid_at(memory: StoredSemanticMemory, at: datetime) -> bool:
    if memory.valid_from is not None and at < memory.valid_from:
        return False
    if memory.valid_until is not None and at >= memory.valid_until:
        return False
    return True


def _semantic_eligible_for_soft_admission(
    candidate: ActivationCandidate,
    *,
    valid_at: datetime | None,
    as_of: datetime,
) -> bool:
    if candidate.memory_kind is not MemoryKind.SEMANTIC:
        return False
    memory = candidate.memory
    if not isinstance(memory, StoredSemanticMemory):
        return False
    evaluation = valid_at if valid_at is not None else as_of
    if valid_at is None:
        return candidate.semantic_status is SemanticMemoryStatus.ACTIVE
    if candidate.semantic_status is SemanticMemoryStatus.CONTESTED:
        return False
    return _semantic_memory_valid_at(memory, evaluation)


def _inspection_disposition_for_rejected(
    result: RecallResult,
    *,
    admission_outcome: _SemanticAdmissionOutcome,
) -> RecallInspectionDisposition:
    identity = _result_identity(result)
    memory = result.memory
    if (
        result.memory_kind is MemoryKind.SEMANTIC
        and isinstance(memory, StoredSemanticMemory)
        and memory.status in (SemanticMemoryStatus.SUPERSEDED, SemanticMemoryStatus.RETRACTED)
        and identity not in admission_outcome.admitted
    ):
        return RecallInspectionDisposition.FILTERED_SEMANTIC_STATUS
    if identity in admission_outcome.below_soft_floor:
        return RecallInspectionDisposition.FILTERED_BELOW_SOFT_FLOOR
    if identity in admission_outcome.capped_out:
        return RecallInspectionDisposition.BELOW_THRESHOLD
    if (
        result.memory_kind is MemoryKind.SEMANTIC
        and identity not in admission_outcome.matched_semantics
        and identity not in admission_outcome.current_admitted
    ):
        return RecallInspectionDisposition.FILTERED_INSUFFICIENT_RELEVANCE
    return RecallInspectionDisposition.BELOW_THRESHOLD


_HISTORICAL_CUE_PHRASES = (
    "used to",
    "last year",
    "what was",
    "what happened",
    "when did",
)
_HISTORICAL_CUE_TOKENS = frozenset({"previously", "before", "earlier", "historically", "happened"})


def _cue_is_present_procedural(cue: RetrievalCue) -> bool:
    """Recognize a limited present-tense ordering cue, not a general tense parser."""
    if not cue.text:
        return False
    text = _normalise_text(cue.text)
    tokens = _intent_tokens(text)
    if not tokens.intersection({"before", "after"}):
        return False
    if any(re.fullmatch(r"(?:19|20)\d{2}", token) for token in tokens):
        return False
    if tokens.intersection(
        {
            "did",
            "was",
            "were",
            "had",
            "used",
            "previously",
            "earlier",
            "historically",
            "happened",
            "last",
            "yesterday",
            "formerly",
            "ago",
        }
    ):
        return False
    if any(phrase in text for phrase in _HISTORICAL_CUE_PHRASES):
        return False
    return bool(
        tokens.intersection({"do", "does", "use", "uses", "run", "runs", "require", "requires"})
    )


def _cue_requests_historical_state(cue: RetrievalCue) -> bool:
    if not cue.text or not cue.text.strip():
        return False
    normalised = _normalise_text(cue.text)
    for phrase in _HISTORICAL_CUE_PHRASES:
        if phrase in normalised:
            return True
    tokens = _intent_tokens(cue.text)
    if _cue_is_present_procedural(cue):
        return False
    return bool(tokens.intersection(_HISTORICAL_CUE_TOKENS))


def _episode_by_id(
    candidates: Sequence[ActivationCandidate],
) -> dict[str, ActivationCandidate]:
    episode_by_id: dict[str, ActivationCandidate] = {}
    for candidate in candidates:
        if candidate.memory_kind is MemoryKind.EPISODE and isinstance(
            candidate.memory, StoredEpisode
        ):
            episode_by_id[candidate.memory.id] = candidate
    return episode_by_id


def _semantic_association_entity_ids(candidate: ActivationCandidate) -> set[str]:
    entity_ids = set(candidate.entity_ids)
    memory = candidate.memory
    if not isinstance(memory, StoredSemanticMemory):
        return entity_ids
    if memory.object_entity_id:
        entity_ids.add(memory.object_entity_id)
    object_value = candidate.object_value
    if object_value and ":" in object_value:
        entity_ids.add(object_value.split(":", 1)[0])
    return entity_ids


def _aggregated_evidence_fit(
    memory: StoredSemanticMemory,
    episode_by_id: Mapping[str, ActivationCandidate],
    *,
    query_features: frozenset[str],
    direct_tokens: set[str],
    max_derivations: int,
) -> tuple[float, tuple[str, ...]]:
    supported = [
        derivation
        for derivation in memory.derivations
        if derivation.relation is SemanticDerivationRelation.SUPPORTS
    ]
    supported.sort(
        key=lambda derivation: (
            episode_by_id[derivation.episode_id].created_at
            if derivation.episode_id in episode_by_id
            else datetime.min.replace(tzinfo=UTC)
        ),
        reverse=True,
    )
    per_support_scores: list[float] = []
    matched_features: set[str] = set()
    for derivation in supported[:max_derivations]:
        episode = episode_by_id.get(derivation.episode_id)
        if episode is None:
            continue
        evidence_only = _episode_content_features(episode) - direct_tokens
        query_coverage, _, _, overlap = feature_overlap(
            query_features,
            frozenset(evidence_only),
        )
        if overlap:
            per_support_scores.append(query_coverage)
            matched_features.update(overlap)
    if not per_support_scores:
        return 0.0, ()
    remaining = 1.0
    for score in per_support_scores:
        remaining *= 1.0 - score
    return min(1.0, 1.0 - remaining), tuple(sorted(matched_features))


def _build_association_indexes(
    candidates: Sequence[ActivationCandidate],
) -> _AssociationIndexes:
    episodes_by_entity: dict[str, list[str]] = defaultdict(list)
    semantics_by_support: dict[str, list[MemoryIdentity]] = defaultdict(list)
    known_entities: set[str] = set()
    for candidate in candidates:
        subject_id = candidate.subject_id
        if candidate.memory_kind is MemoryKind.EPISODE:
            memory = candidate.memory
            if not isinstance(memory, StoredEpisode):
                continue
            for entity_id in candidate.entity_ids:
                if subject_id and entity_id == subject_id:
                    continue
                known_entities.add(entity_id)
                episodes_by_entity[entity_id].append(memory.id)
        if candidate.memory_kind is MemoryKind.SEMANTIC:
            memory = candidate.memory
            if not isinstance(memory, StoredSemanticMemory):
                continue
            for entity_id in _semantic_association_entity_ids(candidate):
                if subject_id and entity_id == subject_id:
                    continue
                known_entities.add(entity_id)
            for derivation in memory.derivations:
                if derivation.relation is SemanticDerivationRelation.SUPPORTS:
                    semantics_by_support[derivation.episode_id].append(candidate.identity)
    episode_by_entity = {
        entity_id: tuple(sorted(memory_keys))
        for entity_id, memory_keys in episodes_by_entity.items()
    }
    support_index = {
        episode_id: tuple(identities) for episode_id, identities in semantics_by_support.items()
    }
    return _AssociationIndexes(
        episodes_by_entity=episode_by_entity,
        semantics_by_support_episode=support_index,
        known_entities=frozenset(known_entities),
    )


def _recover_entities_from_episode(
    episode: ActivationCandidate,
    known_entities: frozenset[str],
) -> set[str]:
    episode_features = frozenset(_episode_content_features(episode))
    recovered: set[str] = set()
    for entity_id in known_entities:
        if episode.subject_id and entity_id == episode.subject_id:
            continue
        label_tokens = frozenset(canonical_content_features(entity_id))
        if label_tokens and label_tokens.issubset(episode_features):
            recovered.add(entity_id)
    return recovered


def _bridge_entities_for_seed(
    seed: _SeedEpisodeMatch,
    *,
    known_entities: frozenset[str],
) -> set[str]:
    bridge_entities: set[str] = set()
    for entity_id in seed.episode.entity_ids:
        if seed.episode.subject_id and entity_id == seed.episode.subject_id:
            continue
        bridge_entities.add(entity_id)
    bridge_entities.update(
        _recover_entities_from_episode(seed.episode, known_entities),
    )
    return bridge_entities


def _cue_matched_seed_episodes(
    candidates: Sequence[ActivationCandidate],
    query_features: frozenset[str],
    *,
    config: ActivationConfig,
) -> list[_SeedEpisodeMatch]:
    episode_by_id = _episode_by_id(candidates)
    matched: list[_SeedEpisodeMatch] = []
    for episode in episode_by_id.values():
        episode_features = frozenset(_episode_content_features(episode))
        query_coverage, _, _, overlap = feature_overlap(query_features, episode_features)
        if len(overlap) < config.lexical_slot_min_overlap:
            continue
        if query_coverage < config.association_seed_min_relevance:
            continue
        matched.append(
            _SeedEpisodeMatch(
                episode=episode,
                seed_fit=query_coverage,
                matched_features=overlap,
            )
        )
    matched.sort(
        key=lambda item: (
            -item.seed_fit,
            -len(item.matched_features),
            item.episode.memory_key,
        )
    )
    return matched[: config.max_association_seeds]


def _bridge_entities_from_seed_episodes(
    seed_episodes: Sequence[_SeedEpisodeMatch],
    *,
    known_entities: frozenset[str],
) -> set[str]:
    bridge_entities: set[str] = set()
    for seed in seed_episodes:
        bridge_entities.update(
            _bridge_entities_for_seed(seed, known_entities=known_entities),
        )
    return bridge_entities


def _consider_association_path(
    *,
    best_fit: float,
    best_path: AssociationPath | None,
    candidate_fit: float,
    candidate_path: AssociationPath,
) -> tuple[float, AssociationPath | None]:
    if candidate_fit <= best_fit:
        return best_fit, best_path
    return candidate_fit, candidate_path


def _relationship_type_weight(relation_type: str, *, config: ActivationConfig) -> float:
    return config.relationship_type_weights.get(
        relation_type.casefold(),
        config.relationship_default_weight,
    )


def _build_relationship_indexes(
    relationships: Sequence[StoredEntityRelationship],
) -> tuple[
    dict[str, tuple[StoredEntityRelationship, ...]],
    dict[str, tuple[StoredEntityRelationship, ...]],
    frozenset[str],
]:
    forward: dict[str, list[StoredEntityRelationship]] = defaultdict(list)
    reverse: dict[str, list[StoredEntityRelationship]] = defaultdict(list)
    endpoints: set[str] = set()
    for relationship in relationships:
        forward[relationship.source_entity_id].append(relationship)
        reverse[relationship.target_entity_id].append(relationship)
        endpoints.add(relationship.source_entity_id)
        endpoints.add(relationship.target_entity_id)
    forward_index = {
        entity_id: tuple(
            sorted(
                edges,
                key=lambda edge: (edge.relation_type.casefold(), edge.target_entity_id),
            )
        )
        for entity_id, edges in forward.items()
    }
    reverse_index = {
        entity_id: tuple(
            sorted(
                edges,
                key=lambda edge: (edge.relation_type.casefold(), edge.source_entity_id),
            )
        )
        for entity_id, edges in reverse.items()
    }
    return forward_index, reverse_index, frozenset(endpoints)


def _concept_entity_seeds(
    cue: RetrievalCue,
    query_features: frozenset[str],
    endpoints: frozenset[str],
    *,
    subject_id: str | None,
    config: ActivationConfig,
) -> tuple[_RelationshipSeed, ...]:
    seeds: dict[str, _RelationshipSeed] = {}
    for entity_id in cue.entity_ids:
        if subject_id and entity_id == subject_id:
            continue
        seeds[entity_id] = _RelationshipSeed(
            entity_id=entity_id,
            seed_score=1.0,
            matched_features=frozenset(),
        )
    for entity_id in sorted(endpoints):
        if entity_id in seeds:
            continue
        if subject_id and entity_id == subject_id:
            continue
        features = frozenset(canonical_content_features(entity_id))
        if features and features.issubset(query_features):
            seeds[entity_id] = _RelationshipSeed(
                entity_id=entity_id,
                seed_score=1.0,
                matched_features=features,
            )
    ordered = sorted(seeds.values(), key=lambda seed: seed.entity_id)
    return tuple(ordered[: config.max_association_seeds])


def _relationship_neighbours(
    entity_id: str,
    *,
    forward: Mapping[str, tuple[StoredEntityRelationship, ...]],
    reverse: Mapping[str, tuple[StoredEntityRelationship, ...]],
    config: ActivationConfig,
) -> tuple[_RelationshipNeighbour, ...]:
    neighbours: list[_RelationshipNeighbour] = []
    for relationship in forward.get(entity_id, ()):
        relation_weight = _relationship_type_weight(relationship.relation_type, config=config)
        neighbours.append(
            _RelationshipNeighbour(
                other_entity_id=relationship.target_entity_id,
                edge=RelationshipEdge(
                    relationship_id=relationship.relationship_id,
                    relation_type=relationship.relation_type,
                    direction="forward",
                    source_entity_id=relationship.source_entity_id,
                    target_entity_id=relationship.target_entity_id,
                    weight=relation_weight,
                    provenance=relationship.provenance,
                ),
                relation_weight=relation_weight,
            )
        )
    for relationship in reverse.get(entity_id, ()):
        relation_weight = _relationship_type_weight(relationship.relation_type, config=config)
        neighbours.append(
            _RelationshipNeighbour(
                other_entity_id=relationship.source_entity_id,
                edge=RelationshipEdge(
                    relationship_id=relationship.relationship_id,
                    relation_type=relationship.relation_type,
                    direction="reverse",
                    source_entity_id=relationship.source_entity_id,
                    target_entity_id=relationship.target_entity_id,
                    weight=relation_weight,
                    provenance=relationship.provenance,
                ),
                relation_weight=relation_weight,
            )
        )
    neighbours.sort(key=lambda item: (item.edge.relation_type.casefold(), item.other_entity_id))
    return tuple(neighbours[: config.max_relationship_neighbours])


def _structured_semantic_attachment(
    *,
    seed: _RelationshipSeed,
    entity_id: str,
    path_score: float,
    relationship_edges: tuple[RelationshipEdge, ...],
    semantic_entity_ids: set[str],
    semantic_identity: MemoryIdentity,
    indexes: _AssociationIndexes,
    episode_by_id: Mapping[str, ActivationCandidate],
    config: ActivationConfig,
) -> tuple[float, AssociationPath | None]:
    if entity_id in semantic_entity_ids:
        fit = min(1.0, path_score * _ASSOCIATIVE_ENTITY_HOP_WEIGHT)
        return fit, AssociationPath(
            seed_entity_id=seed.entity_id,
            matched_features=tuple(sorted(seed.matched_features)),
            bridge_entity_id=entity_id,
            hop_kind="relationship",
            weight=fit,
            hop_count=len(relationship_edges) or 1,
            seed_relevance=seed.seed_score,
            relationship_edges=relationship_edges,
        )

    related_ids = indexes.episodes_by_entity.get(entity_id, ())
    for related_id in related_ids[: config.max_association_neighbours]:
        supported = indexes.semantics_by_support_episode.get(related_id, ())
        if semantic_identity not in supported:
            continue
        related = episode_by_id.get(related_id)
        if related is None:
            continue
        fit = min(
            1.0,
            path_score * _ASSOCIATIVE_ENTITY_HOP_WEIGHT * _ASSOCIATIVE_ENTITY_EPISODE_HOP_WEIGHT,
        )
        return fit, AssociationPath(
            seed_entity_id=seed.entity_id,
            matched_features=tuple(sorted(seed.matched_features)),
            bridge_entity_id=entity_id,
            related_episode_id=related.memory_key,
            hop_kind="relationship",
            weight=fit,
            hop_count=len(relationship_edges) or 1,
            seed_relevance=seed.seed_score,
            relationship_edges=relationship_edges,
        )
    return 0.0, None


def _structured_entity_association_fit(
    *,
    relationship_seeds: Sequence[_RelationshipSeed],
    semantic_entity_ids: set[str],
    semantic_identity: MemoryIdentity,
    indexes: _AssociationIndexes,
    forward: Mapping[str, tuple[StoredEntityRelationship, ...]],
    reverse: Mapping[str, tuple[StoredEntityRelationship, ...]],
    episode_by_id: Mapping[str, ActivationCandidate],
    subject_id: str | None,
    config: ActivationConfig,
) -> tuple[float, AssociationPath | None]:
    if not relationship_seeds:
        return 0.0, None

    best_fit = 0.0
    best_path: AssociationPath | None = None

    for seed in relationship_seeds:
        queue: list[tuple[str, float, tuple[RelationshipEdge, ...], int, bool]] = [
            (seed.entity_id, seed.seed_score, (), 0, True),
        ]
        best_score_by_entity: dict[str, float] = {seed.entity_id: seed.seed_score}
        visited_edges: set[tuple[str, str]] = set()

        while queue:
            entity_id, path_score, edges, hop_count, is_seed = queue.pop(0)
            if path_score < best_score_by_entity.get(entity_id, 0.0):
                continue
            if not is_seed and (subject_id is None or entity_id != subject_id):
                candidate_fit, candidate_path = _structured_semantic_attachment(
                    seed=seed,
                    entity_id=entity_id,
                    path_score=path_score,
                    relationship_edges=edges,
                    semantic_entity_ids=semantic_entity_ids,
                    semantic_identity=semantic_identity,
                    indexes=indexes,
                    episode_by_id=episode_by_id,
                    config=config,
                )
                if candidate_path is not None:
                    best_fit, best_path = _consider_association_path(
                        best_fit=best_fit,
                        best_path=best_path,
                        candidate_fit=candidate_fit,
                        candidate_path=candidate_path,
                    )
            if hop_count >= config.max_relationship_hops:
                continue
            for neighbour in _relationship_neighbours(
                entity_id,
                forward=forward,
                reverse=reverse,
                config=config,
            ):
                edge_key = (neighbour.edge.relationship_id, neighbour.edge.direction)
                if edge_key in visited_edges:
                    continue
                visited_edges.add(edge_key)
                if subject_id and neighbour.other_entity_id == subject_id:
                    continue
                next_score = path_score * neighbour.relation_weight
                if next_score <= best_score_by_entity.get(neighbour.other_entity_id, 0.0):
                    continue
                best_score_by_entity[neighbour.other_entity_id] = next_score
                queue.append(
                    (
                        neighbour.other_entity_id,
                        next_score,
                        edges + (neighbour.edge,),
                        hop_count + 1,
                        False,
                    )
                )

    return best_fit, best_path


def _build_related_association_candidates(
    seed: _SeedEpisodeMatch,
    episode_by_id: Mapping[str, ActivationCandidate],
    query_features: frozenset[str],
    episode_features: dict[int, frozenset[str]],
    max_neighbours: int,
) -> tuple[tuple[ActivationCandidate, frozenset[str]], ...]:
    seed_features = _cached_episode_association_features(seed.episode, episode_features)
    if not seed_features:
        return ()
    related_candidates: list[tuple[ActivationCandidate, frozenset[str]]] = []
    for episode in episode_by_id.values():
        if episode.memory_key == seed.episode.memory_key:
            continue
        related_features = _cached_episode_association_features(episode, episode_features)
        bridge_overlap = _qualifying_bridge_features(
            seed_features,
            related_features,
            query_features,
            episode.entity_ids,
            subject_id=episode.subject_id,
        )
        if bridge_overlap:
            related_candidates.append((episode, bridge_overlap))
    related_candidates.sort(key=lambda item: (-len(item[1]), item[0].memory_key))
    return tuple(related_candidates[:max_neighbours])


def _cached_related_association_candidates(
    seed: _SeedEpisodeMatch,
    episode_by_id: Mapping[str, ActivationCandidate],
    query_features: frozenset[str],
    episode_features: dict[int, frozenset[str]],
    max_neighbours: int,
    cache: dict[int, tuple[tuple[ActivationCandidate, frozenset[str]], ...]],
) -> tuple[tuple[ActivationCandidate, frozenset[str]], ...]:
    # Seeds and the query, candidate inventory and configuration remain fixed
    # for this context; seed instances remain alive throughout the retrieval.
    key = id(seed)
    if key not in cache:
        cache[key] = _build_related_association_candidates(
            seed, episode_by_id, query_features, episode_features, max_neighbours
        )
    return cache[key]


def _associative_entity_fit(
    *,
    seed_episodes: Sequence[_SeedEpisodeMatch],
    semantic_entity_ids: set[str],
    semantic_identity: MemoryIdentity,
    episode_by_id: Mapping[str, ActivationCandidate],
    query_features: frozenset[str],
    indexes: _AssociationIndexes,
    config: ActivationConfig,
    episode_features: dict[int, frozenset[str]],
    related_candidates_cache: dict[int, tuple[tuple[ActivationCandidate, frozenset[str]], ...]],
) -> tuple[float, AssociationPath | None]:
    if not seed_episodes or not semantic_entity_ids:
        return 0.0, None

    best_fit = 0.0
    best_path: AssociationPath | None = None
    bridge_episode_ids: set[str] = set()

    for seed in seed_episodes:
        bridge_entities = _bridge_entities_for_seed(
            seed,
            known_entities=indexes.known_entities,
        )
        shared_direct = {
            entity_id
            for entity_id in bridge_entities.intersection(semantic_entity_ids)
            if _seed_qualifies_for_direct_entity_hop(seed, entity_id)
        }
        if shared_direct:
            entity_id = sorted(shared_direct)[0]
            direct_fit = seed.seed_fit * _ASSOCIATIVE_ENTITY_HOP_WEIGHT
            path = AssociationPath(
                seed_episode_id=seed.episode.memory_key,
                matched_features=tuple(sorted(seed.matched_features)),
                bridge_entity_id=entity_id,
                hop_kind="entity",
                weight=direct_fit,
                hop_count=1,
                seed_relevance=seed.seed_fit,
            )
            best_fit, best_path = _consider_association_path(
                best_fit=best_fit,
                best_path=best_path,
                candidate_fit=direct_fit,
                candidate_path=path,
            )

        for entity_id in sorted(bridge_entities):
            related_ids = indexes.episodes_by_entity.get(entity_id, ())
            for related_id in related_ids[: config.max_association_neighbours]:
                if related_id == seed.episode.memory.id:
                    continue
                related = episode_by_id.get(related_id)
                if related is None:
                    continue
                supported = indexes.semantics_by_support_episode.get(related.memory.id, ())
                if semantic_identity not in supported:
                    continue
                episode_fit = (
                    seed.seed_fit
                    * _ASSOCIATIVE_ENTITY_HOP_WEIGHT
                    * _ASSOCIATIVE_ENTITY_EPISODE_HOP_WEIGHT
                )
                path = AssociationPath(
                    seed_episode_id=seed.episode.memory_key,
                    matched_features=tuple(sorted(seed.matched_features)),
                    bridge_entity_id=entity_id,
                    related_episode_id=related.memory_key,
                    hop_kind="entity",
                    weight=episode_fit,
                    hop_count=2,
                    seed_relevance=seed.seed_fit,
                )
                bridge_episode_ids.add(related.memory_key)
                best_fit, best_path = _consider_association_path(
                    best_fit=best_fit,
                    best_path=best_path,
                    candidate_fit=episode_fit,
                    candidate_path=path,
                )

    if not config.enable_semantic_evidence_linking:
        return best_fit, best_path

    for seed in seed_episodes:
        related_candidates = _cached_related_association_candidates(
            seed,
            episode_by_id,
            query_features,
            episode_features,
            config.max_association_neighbours,
            related_candidates_cache,
        )
        for related_episode, bridge_overlap in related_candidates:
            related_entities = {
                entity_id
                for entity_id in related_episode.entity_ids
                if entity_id != related_episode.subject_id
            }
            shared = related_entities.intersection(semantic_entity_ids)
            if not shared:
                supported = indexes.semantics_by_support_episode.get(
                    related_episode.memory.id,
                    (),
                )
                if semantic_identity not in supported:
                    continue
            bridge_entity_id = sorted(shared)[0] if shared else None
            hop_kind = (
                "evidence"
                if len(bridge_overlap) == 1
                or bridge_overlap.issubset(
                    _entity_label_tokens(
                        related_episode.entity_ids,
                        subject_id=related_episode.subject_id,
                    )
                )
                else "contextual"
            )
            evidence_fit = seed.seed_fit * _ASSOCIATIVE_EVIDENCE_HOP_WEIGHT
            if evidence_fit <= best_fit:
                continue
            path = AssociationPath(
                seed_episode_id=seed.episode.memory_key,
                matched_features=tuple(sorted(bridge_overlap)),
                bridge_entity_id=bridge_entity_id,
                related_episode_id=related_episode.memory_key,
                hop_kind=hop_kind,
                weight=evidence_fit,
                hop_count=2,
                seed_relevance=seed.seed_fit,
            )
            bridge_episode_ids.add(related_episode.memory_key)
            best_fit, best_path = _consider_association_path(
                best_fit=best_fit,
                best_path=best_path,
                candidate_fit=evidence_fit,
                candidate_path=path,
            )

    return best_fit, best_path


def _qualifying_bridge_features(
    seed_features: frozenset[str],
    related_features: frozenset[str],
    query_features: frozenset[str],
    related_entity_ids: Sequence[str],
    *,
    subject_id: str | None,
) -> frozenset[str]:
    shared = seed_features.intersection(related_features)
    if not shared:
        return frozenset()
    entity_label_tokens = _entity_label_tokens(related_entity_ids, subject_id=subject_id)
    entity_overlap = {token for token in shared if token in entity_label_tokens}
    if len(entity_overlap) == 1:
        return frozenset(entity_overlap)
    query_overlap = {token for token in shared if token in query_features}
    if len(query_overlap) >= _CONTEXTUAL_MIN_SHARED_FEATURES:
        return frozenset(query_overlap)
    if len(query_overlap) == 1 and query_overlap.issubset(entity_label_tokens):
        return frozenset(query_overlap)
    return frozenset()


def _semantic_cue_relevance_fits(
    *,
    predicate: str | None,
    object_value: str | None,
    text: str,
    query_features: frozenset[str],
    memory: StoredSemanticMemory,
    episode_by_id: Mapping[str, ActivationCandidate],
    seed_episodes: Sequence[_SeedEpisodeMatch],
    semantic_entity_ids: set[str],
    semantic_identity: MemoryIdentity,
    indexes: _AssociationIndexes,
    config: ActivationConfig,
    episode_features: dict[int, frozenset[str]],
    related_candidates_cache: dict[int, tuple[tuple[ActivationCandidate, frozenset[str]], ...]],
    relationship_seeds: Sequence[_RelationshipSeed] = (),
    relationship_forward: Mapping[str, tuple[StoredEntityRelationship, ...]] | None = None,
    relationship_reverse: Mapping[str, tuple[StoredEntityRelationship, ...]] | None = None,
    subject_id: str | None = None,
) -> _SemanticRelevanceDetail:
    if not query_features:
        return _SemanticRelevanceDetail(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    object_tokens = set(canonical_content_features(object_value or ""))
    if memory.object_entity_id:
        object_tokens.update(canonical_content_features(memory.object_entity_id))
    predicate_tokens = set(predicate_content_features(predicate))
    value_fit, _, _, value_matched = feature_overlap(
        query_features,
        frozenset(object_tokens),
    )
    predicate_fit, _, _, predicate_matched = feature_overlap(
        query_features,
        frozenset(predicate_tokens),
    )
    direct_fit = max(value_fit, predicate_fit)
    direct_matched = tuple(sorted(set(value_matched).union(predicate_matched)))
    evidence_fit = 0.0
    evidence_matched: tuple[str, ...] = ()
    if config.enable_semantic_evidence_linking:
        evidence_fit, evidence_matched = _aggregated_evidence_fit(
            memory,
            episode_by_id,
            query_features=query_features,
            direct_tokens=object_tokens.union(predicate_tokens),
            max_derivations=config.max_evidence_link_derivations,
        )
    associative_fit = 0.0
    association_path: AssociationPath | None = None
    if config.enable_semantic_evidence_linking:
        associative_fit, association_path = _associative_entity_fit(
            seed_episodes=seed_episodes,
            semantic_entity_ids=semantic_entity_ids,
            semantic_identity=semantic_identity,
            episode_by_id=episode_by_id,
            query_features=query_features,
            indexes=indexes,
            config=config,
            episode_features=episode_features,
            related_candidates_cache=related_candidates_cache,
        )
    structured_fit = 0.0
    structured_path: AssociationPath | None = None
    if (
        config.enable_structured_relationships
        and relationship_seeds
        and relationship_forward is not None
        and relationship_reverse is not None
    ):
        structured_fit, structured_path = _structured_entity_association_fit(
            relationship_seeds=relationship_seeds,
            semantic_entity_ids=semantic_entity_ids,
            semantic_identity=semantic_identity,
            indexes=indexes,
            forward=relationship_forward,
            reverse=relationship_reverse,
            episode_by_id=episode_by_id,
            subject_id=subject_id,
            config=config,
        )
    winning_path = association_path
    if structured_fit > associative_fit:
        winning_path = structured_path
    elif structured_fit > 0.0 and winning_path is None:
        winning_path = structured_path
    combined = max(direct_fit, evidence_fit, associative_fit, structured_fit)
    return _SemanticRelevanceDetail(
        direct_fit=direct_fit,
        direct_value_fit=value_fit,
        direct_predicate_fit=predicate_fit,
        evidence_fit=evidence_fit,
        associative_fit=associative_fit,
        structured_fit=structured_fit,
        combined=combined,
        matched_direct_features=direct_matched,
        matched_evidence_features=evidence_matched,
        association_path=winning_path,
    )


def _semantic_meets_current_relevance(
    *,
    detail: _SemanticRelevanceDetail,
    bridge_entities: set[str],
    semantic_entity_ids: set[str],
    config: ActivationConfig,
) -> bool:
    if detail.combined >= config.semantic_current_min_relevance:
        return True
    if len(detail.matched_direct_features) >= config.lexical_slot_min_overlap:
        return True
    if len(detail.matched_evidence_features) >= config.lexical_slot_min_overlap:
        return True
    if bridge_entities.intersection(semantic_entity_ids):
        return True
    if detail.associative_fit >= config.contextual_association_min_relevance:
        return True
    if detail.structured_fit >= config.semantic_relationship_min_relevance:
        return True
    return False


def _query_content_features(
    cue: RetrievalCue,
    *,
    config: ActivationConfig,
) -> frozenset[str]:
    if not cue.text or not cue.text.strip():
        return frozenset()
    return distinctive_content_features(
        cue.text,
        exclude_tokens=config.current_state_cue_tokens,
    )


def _build_semantic_relevance_context(
    candidates: Sequence[ActivationCandidate],
    cue: RetrievalCue,
    *,
    config: ActivationConfig,
    entity_relationships: Sequence[StoredEntityRelationship] = (),
    subject_id: str | None = None,
) -> _SemanticRelevanceContext:
    if (
        not config.enable_semantic_evidence_linking
        and not config.enable_lexical_slot_matching
        and not config.enable_structured_relationships
    ):
        return _SemanticRelevanceContext(
            query_features=frozenset(),
            by_identity={},
            bridge_entities=frozenset(),
            seed_episodes=(),
            bridge_episode_ids=frozenset(),
            association_paths_used=0,
        )
    query_features = _query_content_features(cue, config=config)
    if not query_features:
        return _SemanticRelevanceContext(
            query_features=query_features,
            by_identity={},
            bridge_entities=frozenset(),
            seed_episodes=(),
            bridge_episode_ids=frozenset(),
            association_paths_used=0,
        )
    episode_by_id = _episode_by_id(candidates)
    indexes = _build_association_indexes(candidates)
    seed_episodes = (
        tuple(_cue_matched_seed_episodes(candidates, query_features, config=config))
        if config.enable_semantic_evidence_linking
        else ()
    )
    bridge_entities = frozenset(
        _bridge_entities_from_seed_episodes(
            seed_episodes,
            known_entities=indexes.known_entities,
        )
    )
    relationship_forward: dict[str, tuple[StoredEntityRelationship, ...]] = {}
    relationship_reverse: dict[str, tuple[StoredEntityRelationship, ...]] = {}
    relationship_endpoints = frozenset[str]()
    relationship_seeds: tuple[_RelationshipSeed, ...] = ()
    if config.enable_structured_relationships and entity_relationships:
        relationship_forward, relationship_reverse, relationship_endpoints = (
            _build_relationship_indexes(entity_relationships)
        )
        relationship_seeds = _concept_entity_seeds(
            cue,
            query_features,
            relationship_endpoints,
            subject_id=subject_id,
            config=config,
        )
    association_paths_used = 0
    relationship_paths_used = 0
    relevance: dict[MemoryIdentity, _SemanticRelevanceDetail] = {}
    episode_features: dict[int, frozenset[str]] = {}
    related_candidates_cache: dict[int, tuple[tuple[ActivationCandidate, frozenset[str]], ...]] = {}
    for candidate in candidates:
        if candidate.memory_kind is not MemoryKind.SEMANTIC:
            continue
        memory = candidate.memory
        if not isinstance(memory, StoredSemanticMemory):
            continue
        semantic_entity_ids = _semantic_association_entity_ids(candidate)
        detail = _semantic_cue_relevance_fits(
            predicate=candidate.predicate,
            object_value=candidate.object_value,
            text=candidate.text,
            query_features=query_features,
            memory=memory,
            episode_by_id=episode_by_id,
            seed_episodes=seed_episodes,
            semantic_entity_ids=semantic_entity_ids,
            semantic_identity=candidate.identity,
            indexes=indexes,
            config=config,
            episode_features=episode_features,
            related_candidates_cache=related_candidates_cache,
            relationship_seeds=relationship_seeds,
            relationship_forward=relationship_forward,
            relationship_reverse=relationship_reverse,
            subject_id=subject_id,
        )
        relevance[candidate.identity] = detail
        path = detail.association_path
        if path is not None and path.hop_kind != "relationship":
            association_paths_used += 1
        if detail.structured_fit > 0.0:
            relationship_paths_used += 1
    bridge_episode_ids: set[str] = set()
    for detail in relevance.values():
        path = detail.association_path
        if path is None:
            continue
        if path.related_episode_id is not None:
            for episode in episode_by_id.values():
                if episode.memory_key == path.related_episode_id:
                    bridge_episode_ids.add(episode.memory.id)
    return _SemanticRelevanceContext(
        query_features=query_features,
        by_identity=relevance,
        bridge_entities=bridge_entities,
        seed_episodes=seed_episodes,
        bridge_episode_ids=frozenset(bridge_episode_ids),
        association_paths_used=association_paths_used,
        relationship_seed_count=len(relationship_seeds),
        relationship_paths_used=relationship_paths_used,
    )


def _first_scored_activations(scored: Sequence[RecallResult]) -> dict[MemoryIdentity, float]:
    """Index the first result for each identity, matching the previous linear search."""
    activations: dict[MemoryIdentity, float] = {}
    for result in scored:
        activations.setdefault(_result_identity(result), result.activation)
    return activations


def _authoritative_semantic_current_admission_identities(
    candidates: Sequence[ActivationCandidate],
    cue: RetrievalCue,
    *,
    config: ActivationConfig,
    seeded_entity_ids: tuple[str, ...],
    current_state_cue: bool,
    valid_at: datetime | None,
    temporal_mode: TemporalRetrievalMode | None = None,
    scored: Sequence[RecallResult] | None = None,
    rank_by_identity: Mapping[MemoryIdentity, float] | None = None,
    as_of: datetime | None = None,
    relevance_context: _SemanticRelevanceContext | None = None,
) -> _SemanticAdmissionOutcome:
    empty = _SemanticAdmissionOutcome(
        admitted=frozenset(),
        matched_semantics=frozenset(),
        below_soft_floor=frozenset(),
        capped_out=frozenset(),
        current_admitted=frozenset(),
    )
    if _cue_requests_historical_state(cue):
        return empty
    if scored is None or rank_by_identity is None or as_of is None:
        raise ValidationError(
            "Authoritative semantic admission requires scored results, rank activations, and as_of."
        )

    context = relevance_context or _build_semantic_relevance_context(
        candidates,
        cue,
        config=config,
    )
    relevance_map = context.by_identity
    bridge_entities = set(context.bridge_entities)
    matched: list[tuple[MemoryIdentity, float]] = []
    activation_by_identity: dict[MemoryIdentity, float] | None = None
    for candidate in candidates:
        if candidate.memory_kind is not MemoryKind.SEMANTIC:
            continue
        memory = candidate.memory
        if not isinstance(memory, StoredSemanticMemory):
            continue
        if memory.status in (
            SemanticMemoryStatus.SUPERSEDED,
            SemanticMemoryStatus.RETRACTED,
        ):
            continue
        if not _semantic_eligible_for_soft_admission(
            candidate,
            valid_at=valid_at,
            as_of=as_of,
        ):
            continue
        detail = relevance_map.get(candidate.identity)
        if detail is None:
            continue
        if not _semantic_meets_current_relevance(
            detail=detail,
            bridge_entities=bridge_entities,
            semantic_entity_ids=_semantic_association_entity_ids(candidate),
            config=config,
        ):
            continue
        if activation_by_identity is None:
            activation_by_identity = _first_scored_activations(scored)
        activation = activation_by_identity.get(candidate.identity)
        if activation is None or activation >= config.retrieval_threshold:
            continue
        matched.append((candidate.identity, rank_by_identity.get(candidate.identity, activation)))

    matched.sort(key=lambda item: -item[1])
    current_semantics: set[MemoryIdentity] = set()
    capped_out: set[MemoryIdentity] = set()
    for index, (identity, _) in enumerate(matched):
        if index >= config.max_soft_admitted_semantics:
            capped_out.add(identity)
        else:
            current_semantics.add(identity)

    episode_by_id = _episode_by_id(candidates)
    admitted: set[MemoryIdentity] = set(current_semantics)
    for candidate in candidates:
        if candidate.identity not in current_semantics:
            continue
        memory = candidate.memory
        if not isinstance(memory, StoredSemanticMemory):
            continue
        for derivation in memory.derivations:
            if derivation.relation is not SemanticDerivationRelation.SUPPORTS:
                continue
            episode_candidate = episode_by_id.get(derivation.episode_id)
            if episode_candidate is not None:
                admitted.add(episode_candidate.identity)

    return _SemanticAdmissionOutcome(
        admitted=frozenset(admitted),
        matched_semantics=frozenset(current_semantics),
        below_soft_floor=frozenset(),
        capped_out=frozenset(capped_out),
        current_admitted=frozenset(current_semantics),
    )


def _merge_semantic_admissions(
    soft: _SemanticAdmissionOutcome,
    current: _SemanticAdmissionOutcome,
    *,
    candidates: Sequence[ActivationCandidate],
    rank_by_identity: Mapping[MemoryIdentity, float],
    config: ActivationConfig,
) -> _SemanticAdmissionOutcome:
    soft_semantics = {
        identity
        for identity in soft.matched_semantics
        if identity not in soft.below_soft_floor and identity not in soft.capped_out
    }
    combined_semantics = set(soft_semantics)
    capped_out = set(soft.capped_out)
    for identity in sorted(
        current.current_admitted,
        key=lambda item: -rank_by_identity.get(item, 0.0),
    ):
        if identity in combined_semantics:
            continue
        if len(combined_semantics) >= config.max_soft_admitted_semantics:
            capped_out.add(identity)
            continue
        combined_semantics.add(identity)

    # A current-path support episode is justified only by a semantic parent
    # that survives the combined cap. The slot path retains its own supports.
    current_admitted = current.current_admitted - frozenset(capped_out)
    admitted = set(soft.admitted) | set(current_admitted)
    if current_admitted:
        episode_by_id = _episode_by_id(candidates)
        for candidate in candidates:
            if candidate.identity not in current_admitted:
                continue
            memory = candidate.memory
            if not isinstance(memory, StoredSemanticMemory):
                continue
            for derivation in memory.derivations:
                if derivation.relation is not SemanticDerivationRelation.SUPPORTS:
                    continue
                episode = episode_by_id.get(derivation.episode_id)
                if episode is not None:
                    admitted.add(episode.identity)
    matched_semantics = soft.matched_semantics | current.matched_semantics
    return _SemanticAdmissionOutcome(
        admitted=frozenset(admitted),
        matched_semantics=matched_semantics,
        below_soft_floor=soft.below_soft_floor,
        capped_out=frozenset(capped_out),
        current_admitted=current_admitted,
    )


def _jaccard_similarity(left: Sequence[str], right: Sequence[str]) -> float:
    left_set = set(left)
    right_set = set(right)
    if not left_set and not right_set:
        return 1.0
    if not left_set or not right_set:
        return 0.0
    intersection = len(left_set.intersection(right_set))
    union = len(left_set.union(right_set))
    return intersection / union


def _normalised_equality(left: str | None, right: str | None) -> float:
    if left is None and right is None:
        return 1.0
    if left is None or right is None:
        return 0.0
    return float(_normalise_text(left) == _normalise_text(right))


def _normalise_text(value: str) -> str:
    normalised = unicodedata.normalize("NFKC", value)
    normalised = _WHITESPACE_PATTERN.sub(" ", normalised).strip()
    return normalised.casefold()


def _qualifier_similarity(
    left: Mapping[str, object],
    right: Mapping[str, object],
) -> float:
    left_pairs = {_qualifier_pair(key, value) for key, value in left.items()}
    right_pairs = {_qualifier_pair(key, value) for key, value in right.items()}
    if not left_pairs and not right_pairs:
        return 1.0
    if not left_pairs or not right_pairs:
        return 0.0
    intersection = len(left_pairs.intersection(right_pairs))
    union = len(left_pairs.union(right_pairs))
    return intersection / union


def _qualifier_pair(key: object, value: object) -> tuple[str, str]:
    return (_normalise_text(str(key)), _normalise_text(str(value)))
