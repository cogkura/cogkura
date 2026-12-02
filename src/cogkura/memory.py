"""Public memory API."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Any

from cogkura.algorithms.activation import (
    ACTRDeclarativeActivator,
    DeclarativeActivator,
    _RankedRetrieval,
    _results_near_duplicate,
    _temporal_retrieval_mode,
    build_episode_slot_index,
    build_episode_support_index,
    build_episode_support_provenance_index,
)
from cogkura.algorithms.behavioral_competition import (
    BehavioralCompetitionPolicy,
    DeterministicBehavioralCompetitionPolicy,
)
from cogkura.algorithms.cognitive_traces import (
    build_activation_candidates,
    derive_semantic_cognitive_traces,
)
from cogkura.algorithms.competition import CompetitionMatcher, DeterministicCompetitionMatcher
from cogkura.algorithms.context_matching import (
    ContextMatcher,
    DeterministicContextMatcher,
)
from cogkura.algorithms.corrections import (
    apply_explicit_semantic_edits,
    hidden_current_episode_ids,
    memory_from_revision_snapshot,
    project_known_semantics,
    qualify_explicit_corrections,
    recover_closed_correction_links,
    selectively_filter_stale_episode_content,
    unknown_correction_episode_ids,
)
from cogkura.algorithms.episodic import DeterministicEpisodicEncoder, EpisodicEncoder
from cogkura.algorithms.forgetting import EbbinghausForgettingEvaluator, ForgettingEvaluator
from cogkura.algorithms.inhibition import build_inhibitory_traces
from cogkura.algorithms.inhibition_application import recovery_lookback_seconds
from cogkura.algorithms.learning import (
    DeterministicLearningProcessor,
    LearningProcessor,
    build_learning_utilities,
    calculate_association_strength,
    learning_context_key,
)
from cogkura.algorithms.metamemory import (
    DeterministicMemoryMonitor,
    MemoryAnswerability,
    MemoryMonitor,
    _assess_answerability,
    _has_resolving_semantic_assertion,
)
from cogkura.algorithms.reconsolidation import (
    DeterministicSemanticReconciler,
    SemanticReconciler,
    revision_valid_at,
)
from cogkura.algorithms.semantic import (
    ComplementaryLearningSemanticConsolidator,
    MetadataSemanticExtractor,
    SemanticConsolidator,
    SemanticExtractor,
    defer_conflicting_authority_candidates,
    promotion_basis_value,
    qualify_source_authority,
    semantic_slot_key,
)
from cogkura.algorithms.semantic_diagnostics import SemanticDecisionCollector
from cogkura.algorithms.source_assessment import assess_context_sources, inspect_slot_sources
from cogkura.algorithms.working_memory import (
    ApproximateTokenEstimator,
    DeterministicWorkingMemorySelector,
    TokenEstimator,
    WorkingMemorySelector,
)
from cogkura.exceptions import (
    CandidateSetTooLargeError,
    HistoricalStateUnavailableError,
    RecallInspectionUnsupportedError,
    ValidationError,
)
from cogkura.mappers.base import ObservationMapper
from cogkura.models import (
    ActivationCandidate,
    ActivationComponents,
    ActivationConfig,
    ActivationReferenceKind,
    ActivationReferenceTrace,
    CompetitionConfig,
    ContextProvenance,
    EpisodeEncodingResult,
    ForgettingConfig,
    ForgettingResult,
    InhibitionConfig,
    InhibitoryTrace,
    LearnedAssociation,
    LearningConfig,
    LearningFeedback,
    LearningOutcome,
    LearningResult,
    MemoryAssessment,
    MemoryAssessmentFlag,
    MemoryContext,
    MemoryIdentity,
    MemoryKind,
    MemoryProcessingResult,
    MemoryReference,
    MemoryRetentionState,
    MetamemoryConfig,
    RecallInspectionCandidate,
    RecallInspectionDisposition,
    RecallInspectionResult,
    RecallResult,
    RetrievalCue,
    RetrievalInterferenceObservability,
    SemanticCardinality,
    SemanticConsolidationResult,
    SemanticCorrectionConfig,
    SemanticDecisionOutcome,
    SemanticDecisionReason,
    SemanticDerivationRelation,
    SemanticDiagnosticsConfig,
    SemanticFactCandidate,
    SemanticMemoryStatus,
    SemanticPromotionBasis,
    SemanticSlotAssessment,
    SemanticSlotQuery,
    SourceInspectionLimits,
    SourceMemoryAssessment,
    StoredEntityRelationship,
    StoredEpisode,
    StoredMemoryLearningState,
    StoredSemanticMemory,
    StoredSemanticRevision,
    WorkingMemoryConfig,
    WorkingMemoryRejectionReason,
    WorkingMemorySnapshot,
    _render_working_memory,
    _source_positive_limit,
)
from cogkura.observations.encoding_context import RetrievalContext
from cogkura.observations.models import (
    IngestionResult,
    IngestStatus,
    ObservationInput,
    ObservationRevisionIdentity,
)
from cogkura.observations.pipeline import ObservationPipeline
from cogkura.observations.policies import DefaultObservationPolicy, ObservationPolicy
from cogkura.observations.relationships import (
    build_stored_entity_relationship,
    parse_entity_relationship_inputs,
)
from cogkura.observations.retention import ObservationRetentionMode
from cogkura.provenance import DEFAULT_MAX_PROVENANCE_EVIDENCE, SourceProvenanceResolver
from cogkura.sources.base import SourceConnector
from cogkura.storage import (
    ActivationStore,
    CheckpointStore,
    EntityRelationshipStore,
    EpisodeStore,
    InhibitionStore,
    LearningStore,
    MemoryDynamicsStore,
    ObservationStore,
    SemanticInspectionStore,
    SemanticMemoryStore,
)
from cogkura.storage.history_order import InMemoryHistoryOrder
from cogkura.storage.in_memory_activation import InMemoryActivationStore
from cogkura.storage.in_memory_dynamics import InMemoryMemoryDynamicsStore
from cogkura.storage.in_memory_entity_relationship import InMemoryEntityRelationshipStore
from cogkura.storage.in_memory_episode import InMemoryEpisodeStore
from cogkura.storage.in_memory_inhibition import InMemoryInhibitionStore
from cogkura.storage.in_memory_learning import InMemoryLearningStore
from cogkura.storage.in_memory_observation import InMemoryCheckpointStore, InMemoryObservationStore
from cogkura.storage.in_memory_semantic import InMemorySemanticMemoryStore

_DEFAULT_BATCH_SIZE = 500


@dataclass(frozen=True, slots=True)
class _PreparedRetrieval:
    """Shared retrieval state for working-memory and metamemory orchestration."""

    query_cue: RetrievalCue
    goal_cue: RetrievalCue
    evaluation_time: datetime
    valid_at: datetime | None
    results: tuple[RecallResult, ...]
    learning_states: tuple[StoredMemoryLearningState, ...]
    learning_utilities: Mapping[MemoryIdentity, float] | None
    interference: RetrievalInterferenceObservability | None = None


class Memory:
    """Cognitive memory facade for observation ingestion and recall."""

    def __init__(
        self,
        *,
        observation_store: ObservationStore | None = None,
        checkpoint_store: CheckpointStore | None = None,
        episode_store: EpisodeStore | None = None,
        semantic_store: SemanticMemoryStore | None = None,
        activation_store: ActivationStore | None = None,
        dynamics_store: MemoryDynamicsStore | None = None,
        learning_store: LearningStore | None = None,
        entity_relationship_store: EntityRelationshipStore | None = None,
        learning_processor: LearningProcessor | None = None,
        learning_config: LearningConfig | None = None,
        episodic_encoder: EpisodicEncoder | None = None,
        semantic_extractor: SemanticExtractor | None = None,
        semantic_consolidator: SemanticConsolidator | None = None,
        semantic_reconciler: SemanticReconciler | None = None,
        declarative_activator: DeclarativeActivator | None = None,
        forgetting_evaluator: ForgettingEvaluator | None = None,
        activation_config: ActivationConfig | None = None,
        forgetting_config: ForgettingConfig | None = None,
        working_memory_selector: WorkingMemorySelector | None = None,
        working_memory_config: WorkingMemoryConfig | None = None,
        memory_monitor: MemoryMonitor | None = None,
        metamemory_config: MetamemoryConfig | None = None,
        competition_config: CompetitionConfig | None = None,
        competition_matcher: CompetitionMatcher | None = None,
        behavioral_competition_policy: BehavioralCompetitionPolicy | None = None,
        inhibition_store: InhibitionStore | None = None,
        inhibition_config: InhibitionConfig | None = None,
        semantic_correction_config: SemanticCorrectionConfig | None = None,
        semantic_diagnostics_config: SemanticDiagnosticsConfig | None = None,
        semantic_inspection_store: SemanticInspectionStore | None = None,
        token_estimator: TokenEstimator | None = None,
        context_matcher: ContextMatcher | None = None,
        policy: ObservationPolicy | None = None,
        retention_mode: ObservationRetentionMode = ObservationRetentionMode.FULL,
    ) -> None:
        self._observation_store = (
            observation_store if observation_store is not None else InMemoryObservationStore()
        )
        self._checkpoint_store = (
            checkpoint_store if checkpoint_store is not None else InMemoryCheckpointStore()
        )
        history_order = InMemoryHistoryOrder()
        self._episode_store = (
            episode_store
            if episode_store is not None
            else InMemoryEpisodeStore(history_order=history_order)
        )
        self._semantic_store = (
            semantic_store
            if semantic_store is not None
            else InMemorySemanticMemoryStore(history_order=history_order)
        )
        self._semantic_diagnostics_config = (
            semantic_diagnostics_config or SemanticDiagnosticsConfig()
        )
        self._semantic_inspection_store = semantic_inspection_store
        if self._semantic_inspection_store is None and isinstance(
            self._semantic_store, SemanticInspectionStore
        ):
            self._semantic_inspection_store = self._semantic_store
        self._activation_store = (
            activation_store if activation_store is not None else InMemoryActivationStore()
        )
        self._dynamics_store = (
            dynamics_store if dynamics_store is not None else InMemoryMemoryDynamicsStore()
        )
        self._learning_store = (
            learning_store if learning_store is not None else InMemoryLearningStore()
        )
        self._entity_relationship_store = (
            entity_relationship_store
            if entity_relationship_store is not None
            else InMemoryEntityRelationshipStore()
        )
        self._learning_processor = (
            learning_processor
            if learning_processor is not None
            else DeterministicLearningProcessor()
        )
        self._learning_config = learning_config if learning_config is not None else LearningConfig()
        self._episodic_encoder = (
            episodic_encoder if episodic_encoder is not None else DeterministicEpisodicEncoder()
        )
        self._semantic_extractor = (
            semantic_extractor if semantic_extractor is not None else MetadataSemanticExtractor()
        )
        self._semantic_consolidator = (
            semantic_consolidator
            if semantic_consolidator is not None
            else ComplementaryLearningSemanticConsolidator()
        )
        self._semantic_reconciler = (
            semantic_reconciler
            if semantic_reconciler is not None
            else DeterministicSemanticReconciler()
        )
        self._context_matcher = (
            context_matcher if context_matcher is not None else DeterministicContextMatcher()
        )
        self._competition_config = (
            competition_config if competition_config is not None else CompetitionConfig()
        )
        self._competition_matcher = (
            competition_matcher
            if competition_matcher is not None
            else DeterministicCompetitionMatcher()
        )
        self._behavioral_competition_policy = (
            behavioral_competition_policy
            if behavioral_competition_policy is not None
            else DeterministicBehavioralCompetitionPolicy()
        )
        self._inhibition_config = (
            inhibition_config if inhibition_config is not None else InhibitionConfig()
        )
        self._semantic_correction_config = (
            semantic_correction_config
            if semantic_correction_config is not None
            else SemanticCorrectionConfig()
        )
        if self._inhibition_config.enabled and not self._competition_config.enabled:
            raise ValidationError("InhibitionConfig.enabled requires CompetitionConfig.enabled.")
        self._inhibition_store = (
            inhibition_store if inhibition_store is not None else InMemoryInhibitionStore()
        )
        self._declarative_activator = (
            declarative_activator
            if declarative_activator is not None
            else ACTRDeclarativeActivator(
                context_matcher=self._context_matcher,
                competition_matcher=self._competition_matcher,
                behavioral_competition_policy=self._behavioral_competition_policy,
            )
        )
        self._forgetting_evaluator = (
            forgetting_evaluator
            if forgetting_evaluator is not None
            else EbbinghausForgettingEvaluator()
        )
        self._activation_config = (
            activation_config if activation_config is not None else ActivationConfig()
        )
        self._forgetting_config = (
            forgetting_config if forgetting_config is not None else ForgettingConfig()
        )
        self._working_memory_selector = (
            working_memory_selector
            if working_memory_selector is not None
            else DeterministicWorkingMemorySelector()
        )
        self._working_memory_config = (
            working_memory_config if working_memory_config is not None else WorkingMemoryConfig()
        )
        self._memory_monitor = (
            memory_monitor if memory_monitor is not None else DeterministicMemoryMonitor()
        )
        self._metamemory_config = (
            metamemory_config if metamemory_config is not None else MetamemoryConfig()
        )
        self._token_estimator = (
            token_estimator if token_estimator is not None else ApproximateTokenEstimator()
        )
        self._policy = policy if policy is not None else DefaultObservationPolicy()
        self._retention_mode = retention_mode
        self._pipeline = ObservationPipeline(
            self._observation_store,
            policy=self._policy,
            retention_mode=retention_mode,
        )

    async def observe(self, observation: ObservationInput) -> IngestStatus:
        """Ingest a single normalized observation."""
        status = await self._pipeline.ingest(observation)
        if status is None:
            raise ValidationError("Observation was rejected by policy.")
        await self._upsert_observation_relationships(observation)
        return status

    async def _upsert_observation_relationships(self, observation: ObservationInput) -> None:
        relationship_inputs = parse_entity_relationship_inputs(observation.metadata)
        if not relationship_inputs:
            return
        stored = [
            build_stored_entity_relationship(
                relationship=item,
                tenant_id=observation.tenant_id,
                source_namespace=observation.source_namespace,
                source_record_id=observation.source_record_id,
                observed_at=observation.observed_at,
            )
            for item in relationship_inputs
        ]
        await self._entity_relationship_store.upsert_many(stored)

    async def ingest(
        self,
        *,
        source: SourceConnector,
        mapper: ObservationMapper,
        tenant_id: str,
        batch_size: int = _DEFAULT_BATCH_SIZE,
    ) -> IngestionResult:
        """Ingest observations from a source connector with checkpointing."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")

        result = IngestionResult()
        checkpoint = await self._checkpoint_store.get(
            tenant_id=tenant_id,
            connector_id=source.connector_id,
        )
        batch: list[Any] = []
        last_checkpoint: dict[str, Any] | None = checkpoint

        async for record in source.records(checkpoint):
            result = IngestionResult(
                discovered=result.discovered + 1,
                created=result.created,
                updated=result.updated,
                deleted=result.deleted,
                unchanged=result.unchanged,
                restored=result.restored,
                rejected=result.rejected,
                failed=result.failed,
            )
            batch.append(record)
            if len(batch) >= batch_size:
                result, last_checkpoint = await self._process_batch(
                    mapper,
                    tenant_id,
                    source,
                    batch,
                    result,
                    last_checkpoint,
                )
                batch = []

        if batch:
            result, last_checkpoint = await self._process_batch(
                mapper,
                tenant_id,
                source,
                batch,
                result,
                last_checkpoint,
            )

        return result

    async def _process_batch(
        self,
        mapper: ObservationMapper,
        tenant_id: str,
        source: SourceConnector,
        batch: list[Any],
        result: IngestionResult,
        last_checkpoint: dict[str, Any] | None,
    ) -> tuple[IngestionResult, dict[str, Any] | None]:
        batch_checkpoint = last_checkpoint
        for record in batch:
            try:
                observation = mapper.map(record)
                status = await self._pipeline.ingest(
                    observation,
                    expected_tenant_id=tenant_id,
                )
                if status is None:
                    result = IngestionResult(
                        discovered=result.discovered,
                        created=result.created,
                        updated=result.updated,
                        deleted=result.deleted,
                        unchanged=result.unchanged,
                        restored=result.restored,
                        rejected=result.rejected + 1,
                        failed=result.failed,
                    )
                else:
                    result = result.record(status)
                    await self._upsert_observation_relationships(observation)
                batch_checkpoint = source.checkpoint_for(record)
            except Exception:
                result = IngestionResult(
                    discovered=result.discovered,
                    created=result.created,
                    updated=result.updated,
                    deleted=result.deleted,
                    unchanged=result.unchanged,
                    restored=result.restored,
                    rejected=result.rejected,
                    failed=result.failed + 1,
                )
                return result, last_checkpoint

        if batch_checkpoint is not None:
            await self._checkpoint_store.set(
                tenant_id=tenant_id,
                connector_id=source.connector_id,
                checkpoint=batch_checkpoint,
            )
        return result, batch_checkpoint

    async def _check_history_order(self, *, tenant_id: str, as_of: datetime | None) -> None:
        if as_of is None:
            return
        episode_store = self._episode_store
        semantic_store = self._semantic_store
        # Only use an order record when both stores demonstrably share it.
        shared = any(
            (value := getattr(episode_store, name, None)) is not None
            and value is getattr(semantic_store, name, None)
            for name in ("_history_order", "_storage", "_engine")
        )
        status_reader = getattr(episode_store, "historical_order_status", None)
        if not shared or status_reader is None:
            return
        status = await status_reader(tenant_id=tenant_id)
        if (
            status.ambiguous
            and status.last_recorded_at is not None
            and as_of < status.last_recorded_at
        ):
            raise HistoricalStateUnavailableError(
                "Historical state is unavailable because derived-memory writes were backdated."
            )

    async def recall(
        self,
        query: str | RetrievalCue,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        retrieval_context: RetrievalContext | None = None,
        limit: int = 5,
        as_of: datetime | None = None,
        valid_at: datetime | None = None,
        semantic_statuses: frozenset[SemanticMemoryStatus] | None = None,
        include_forgotten: bool = False,
    ) -> list[RecallResult]:
        """Recall episodic and semantic memories by declarative activation."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if limit <= 0:
            raise ValidationError("Limit must be greater than zero.")
        if valid_at is not None and valid_at.tzinfo is None:
            raise ValidationError("valid_at must be timezone-aware.")

        cue = _normalise_cue(query, subject_id=subject_id, retrieval_context=retrieval_context)
        evaluation_time = _evaluation_time(as_of)
        await self._check_history_order(tenant_id=tenant_id, as_of=as_of)
        ranked = await self._rank_declarative_results(
            cue=cue,
            tenant_id=tenant_id,
            subject_id=subject_id,
            limit=limit,
            evaluation_time=evaluation_time,
            valid_at=valid_at,
            semantic_statuses=semantic_statuses,
            include_forgotten=include_forgotten,
        )
        return list(ranked.results)

    async def inspect_recall(
        self,
        query: str | RetrievalCue,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        retrieval_context: RetrievalContext | None = None,
        limit: int = 5,
        as_of: datetime | None = None,
        valid_at: datetime | None = None,
        semantic_statuses: frozenset[SemanticMemoryStatus] | None = None,
        include_forgotten: bool = False,
        max_candidates: int | None = None,
    ) -> RecallInspectionResult:
        """Inspect recall candidates with activation diagnostics and dispositions."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if limit <= 0:
            raise ValidationError("Limit must be greater than zero.")
        if valid_at is not None and valid_at.tzinfo is None:
            raise ValidationError("valid_at must be timezone-aware.")
        if not isinstance(self._declarative_activator, ACTRDeclarativeActivator):
            raise RecallInspectionUnsupportedError(
                "Configured declarative activator does not support recall inspection."
            )

        candidate_cap = (
            max_candidates if max_candidates is not None else self._activation_config.max_candidates
        )
        if candidate_cap <= 0:
            raise ValidationError("max_candidates must be greater than zero.")

        cue = _normalise_cue(query, subject_id=subject_id, retrieval_context=retrieval_context)
        evaluation_time = _evaluation_time(as_of)
        await self._check_history_order(tenant_id=tenant_id, as_of=as_of)
        episodes, semantic_memories = await asyncio.gather(
            self._episode_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=True,
            ),
            self._semantic_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=valid_at is None,
                valid_at=valid_at,
            ),
        )
        if valid_at is not None:
            semantic_memories = await _filter_inactive_factual_semantics(
                semantic_memories,
                store=self._semantic_store,
                tenant_id=tenant_id,
                subject_id=subject_id,
                as_of=evaluation_time,
            )
        superseded_semantics: Sequence[StoredSemanticMemory] = ()
        retracted_semantics: Sequence[StoredSemanticMemory] = ()
        projection_bases: Sequence[StoredSemanticMemory] = ()
        if valid_at is None:
            superseded_semantics = await self._semantic_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=False,
                status=SemanticMemoryStatus.SUPERSEDED,
            )
            retracted_semantics = await self._semantic_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=False,
                status=SemanticMemoryStatus.RETRACTED,
            )
        else:
            projection_bases = [
                *await self._semantic_store.list(
                    tenant_id=tenant_id,
                    subject_id=subject_id,
                    include_inactive=False,
                    status=SemanticMemoryStatus.SUPERSEDED,
                ),
                *await self._semantic_store.list(
                    tenant_id=tenant_id,
                    subject_id=subject_id,
                    include_inactive=False,
                    status=SemanticMemoryStatus.RETRACTED,
                ),
            ]
        all_semantics = [*(m for m in semantic_memories if m.is_active), *superseded_semantics]
        episode_support_index = build_episode_support_index([*all_semantics, *retracted_semantics])
        episode_slot_index = build_episode_slot_index(all_semantics)
        episode_support_provenance_index = build_episode_support_provenance_index(all_semantics)
        loaded_episode_by_id = {episode.id: episode for episode in episodes}
        trace_episode_by_id = {episode.id: episode for episode in episodes if episode.is_active}
        episodes = await _project_mixed_time_episodes(
            episodes,
            [*all_semantics, *retracted_semantics, *projection_bases],
            store=self._episode_store,
            tenant_id=tenant_id,
            as_of=evaluation_time,
        )
        if valid_at is not None:
            episodes = [episode for episode in episodes if _episode_visible_at(episode, valid_at)]
        revisions = recover_closed_correction_links(
            await self._semantic_store.list_revisions(
                tenant_id=tenant_id,
                subject_id=subject_id,
            )
        )
        (
            projection_revisions,
            revision_snapshots,
            unavailable_revisions,
        ) = await _historical_projection_revisions(
            revisions, store=self._semantic_store, tenant_id=tenant_id, as_of=evaluation_time
        )
        semantic_memories = project_known_semantics(
            semantic_memories,
            superseded_semantics,
            projection_revisions,
            as_of=evaluation_time,
            valid_at=valid_at,
            retracted=retracted_semantics,
            projection_bases=projection_bases,
        )
        if unavailable_revisions:
            semantic_memories = [
                m for m in semantic_memories if m.revision_key not in unavailable_revisions
            ]
            all_semantics = [
                m for m in all_semantics if m.revision_key not in unavailable_revisions
            ]
        if revision_snapshots or unavailable_revisions:
            semantic_memories = await _restore_historical_revision_memories(
                semantic_memories,
                projection_revisions,
                revision_snapshots,
                valid_at=valid_at,
                store=self._semantic_store,
                tenant_id=tenant_id,
                as_of=evaluation_time,
            )
            projected = {m.id: m for m in semantic_memories if m.revision_key in revision_snapshots}
            all_semantics = [projected.get(m.id, m) for m in all_semantics]
            episode_support_index = build_episode_support_index(
                [*all_semantics, *retracted_semantics]
            )
            episode_slot_index = build_episode_slot_index(all_semantics)
            episode_support_provenance_index = build_episode_support_provenance_index(all_semantics)
        (
            semantic_memories,
            historical_semantics,
            historical_episodes,
        ) = await _project_reinforced_semantics(
            semantic_memories,
            projection_revisions,
            loaded_episode_by_id,
            [*all_semantics, *retracted_semantics, *projection_bases],
            store=self._semantic_store,
            episode_store=self._episode_store,
            tenant_id=tenant_id,
            as_of=evaluation_time,
            valid_at=valid_at,
            unavailable_revision_keys=unavailable_revisions,
        )
        if historical_semantics:
            episodes = [historical_episodes.get(e.id, e) for e in episodes]
            if valid_at is not None:
                episodes = [
                    episode for episode in episodes if _episode_visible_at(episode, valid_at)
                ]
            present = {episode.id for episode in episodes}
            episodes.extend(
                e
                for e in historical_episodes.values()
                if e.id not in present and (valid_at is None or _episode_visible_at(e, valid_at))
            )
            trace_episode_by_id.update(historical_episodes)
            all_semantics = [historical_semantics.get(m.id, m) for m in all_semantics]
            present_semantics = {memory.id for memory in all_semantics}
            all_semantics.extend(
                m for m in historical_semantics.values() if m.id not in present_semantics
            )
            episode_support_index = build_episode_support_index(
                [*all_semantics, *retracted_semantics]
            )
            episode_slot_index = build_episode_slot_index(all_semantics)
            episode_support_provenance_index = build_episode_support_provenance_index(all_semantics)
        semantic_memories = [memory for memory in semantic_memories if memory.is_active]
        hidden_episodes = unknown_correction_episode_ids(revisions, as_of=evaluation_time)
        if valid_at is None:
            hidden_episodes.update(hidden_current_episode_ids(revisions, as_of=evaluation_time))
        episodes = [episode for episode in episodes if episode.id not in hidden_episodes]
        episodes = await selectively_filter_stale_episode_content(
            episodes,
            revisions,
            as_of=evaluation_time,
            valid_at=valid_at,
            tenant_id=tenant_id,
            observation_store=self._observation_store,
        )
        if valid_at is None:
            eligible_semantics = [
                memory
                for memory in semantic_memories
                if memory.status
                not in (SemanticMemoryStatus.SUPERSEDED, SemanticMemoryStatus.RETRACTED)
                and (semantic_statuses is None or memory.status in semantic_statuses)
            ]
        else:
            eligible_semantics = [
                memory
                for memory in semantic_memories
                if memory.status is not SemanticMemoryStatus.RETRACTED
                and (semantic_statuses is None or memory.status in semantic_statuses)
            ]
        candidates = build_activation_candidates(
            episodes,
            eligible_semantics,
            episode_support_provenance_index=episode_support_provenance_index,
        )
        candidates = _historically_safe_candidates(
            candidates, trace_episode_by_id, as_of=evaluation_time
        )
        episodes = [episode for episode in episodes if episode.ended_at <= evaluation_time]
        pre_forgetting = list(candidates)
        candidates = await self._filter_recallable_candidates(
            candidates=candidates,
            tenant_id=tenant_id,
            include_forgotten=include_forgotten,
        )
        forgotten_identities = {
            candidate.identity
            for candidate in pre_forgetting
            if candidate.identity not in {item.identity for item in candidates}
        }
        truncated = len(candidates) > candidate_cap
        if truncated:
            candidates = candidates[:candidate_cap]
        if len(candidates) > self._activation_config.max_candidates:
            raise CandidateSetTooLargeError(
                f"Candidate set size {len(candidates)} exceeds max_candidates "
                f"{self._activation_config.max_candidates}."
            )

        identities = [candidate.identity for candidate in candidates]
        references, learned_associations, dynamics = await asyncio.gather(
            self._list_activation_traces(
                tenant_id=tenant_id,
                identities=identities,
                before_or_at=evaluation_time,
            ),
            self._load_learned_associations(
                tenant_id=tenant_id,
                identities=identities,
            ),
            self._dynamics_store.get_many(tenant_id=tenant_id, identities=identities),
        )
        entity_relationships = await self._entity_relationship_store.list(tenant_id=tenant_id)
        inspection = self._declarative_activator.inspect(
            candidates=candidates,
            cue=cue,
            references=references,
            as_of=evaluation_time,
            config=self._activation_config,
            limit=limit,
            tenant_id=tenant_id,
            subject_id=subject_id,
            learned_associations=learned_associations,
            episode_support_index=episode_support_index,
            valid_at=valid_at,
            episode_slot_index=episode_slot_index,
            entity_relationships=tuple(entity_relationships),
            episode_by_id={episode.id: episode for episode in episodes},
            context_underspecified_margin=self._metamemory_config.context_underspecified_margin,
            competition_config=self._competition_config,
            competition_matcher=self._competition_matcher,
            inhibition_config=self._inhibition_config,
            inhibition_traces=await self._inhibition_traces_for_retrieval(
                tenant_id=tenant_id,
                identities=identities,
                as_of=evaluation_time,
            ),
        )
        if not forgotten_identities:
            return _with_inspection_retrieval_context(
                replace(
                    inspection,
                    truncated=truncated,
                    considered_count=len(pre_forgetting),
                ),
                cue,
            )

        forgotten_candidates: list[RecallInspectionCandidate] = []
        for candidate in pre_forgetting:
            if candidate.identity not in forgotten_identities:
                continue
            dynamics_state = dynamics.get(candidate.identity)
            forgotten_candidates.append(
                RecallInspectionCandidate(
                    memory_kind=candidate.memory_kind,
                    memory=candidate.memory,
                    disposition=RecallInspectionDisposition.FILTERED_FORGOTTEN,
                    activation=0.0,
                    score=0.0,
                    retrieval_threshold=self._activation_config.retrieval_threshold,
                    passed_threshold=False,
                    soft_admitted=False,
                    components=ActivationComponents(
                        base_level=0.0,
                        spreading=0.0,
                        partial_match=0.0,
                        noise=0.0,
                        total=0.0,
                    ),
                    cognitive_traces=candidate.cognitive_traces,
                    stored_traces=references.get(candidate.identity, ()),
                    retention_state=(
                        dynamics_state.retention_state if dynamics_state is not None else None
                    ),
                )
            )
        return _with_inspection_retrieval_context(
            replace(
                inspection,
                rejected=(*forgotten_candidates, *inspection.rejected),
                truncated=truncated,
                considered_count=len(pre_forgetting),
            ),
            cue,
        )

    async def _rank_declarative_results(
        self,
        *,
        cue: RetrievalCue,
        tenant_id: str,
        subject_id: str | None,
        limit: int,
        evaluation_time: datetime,
        valid_at: datetime | None,
        semantic_statuses: frozenset[SemanticMemoryStatus] | None,
        include_forgotten: bool,
    ) -> _RankedRetrieval:
        if valid_at is not None and valid_at.tzinfo is None:
            raise ValidationError("valid_at must be timezone-aware.")
        episodes, semantic_memories = await asyncio.gather(
            self._episode_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=True,
            ),
            self._semantic_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=valid_at is None,
                valid_at=valid_at,
            ),
        )
        if valid_at is not None:
            semantic_memories = await _filter_inactive_factual_semantics(
                semantic_memories,
                store=self._semantic_store,
                tenant_id=tenant_id,
                subject_id=subject_id,
                as_of=evaluation_time,
            )
        superseded_semantics: Sequence[StoredSemanticMemory] = ()
        retracted_semantics: Sequence[StoredSemanticMemory] = ()
        projection_bases: Sequence[StoredSemanticMemory] = ()
        if valid_at is None:
            superseded_semantics = await self._semantic_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=False,
                status=SemanticMemoryStatus.SUPERSEDED,
            )
            retracted_semantics = await self._semantic_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=False,
                status=SemanticMemoryStatus.RETRACTED,
            )
        else:
            projection_bases = [
                *await self._semantic_store.list(
                    tenant_id=tenant_id,
                    subject_id=subject_id,
                    include_inactive=False,
                    status=SemanticMemoryStatus.SUPERSEDED,
                ),
                *await self._semantic_store.list(
                    tenant_id=tenant_id,
                    subject_id=subject_id,
                    include_inactive=False,
                    status=SemanticMemoryStatus.RETRACTED,
                ),
            ]
        all_semantics = [*(m for m in semantic_memories if m.is_active), *superseded_semantics]
        episode_support_index = build_episode_support_index([*all_semantics, *retracted_semantics])
        episode_slot_index = build_episode_slot_index(all_semantics)
        episode_support_provenance_index = build_episode_support_provenance_index(all_semantics)
        loaded_episode_by_id = {episode.id: episode for episode in episodes}
        trace_episode_by_id = {episode.id: episode for episode in episodes if episode.is_active}
        episodes = await _project_mixed_time_episodes(
            episodes,
            [*all_semantics, *retracted_semantics, *projection_bases],
            store=self._episode_store,
            tenant_id=tenant_id,
            as_of=evaluation_time,
        )
        if valid_at is not None:
            episodes = [episode for episode in episodes if _episode_visible_at(episode, valid_at)]
        revisions = recover_closed_correction_links(
            await self._semantic_store.list_revisions(
                tenant_id=tenant_id,
                subject_id=subject_id,
            )
        )
        (
            projection_revisions,
            revision_snapshots,
            unavailable_revisions,
        ) = await _historical_projection_revisions(
            revisions, store=self._semantic_store, tenant_id=tenant_id, as_of=evaluation_time
        )
        semantic_memories = project_known_semantics(
            semantic_memories,
            superseded_semantics,
            projection_revisions,
            as_of=evaluation_time,
            valid_at=valid_at,
            retracted=retracted_semantics,
            projection_bases=projection_bases,
        )
        if unavailable_revisions:
            semantic_memories = [
                m for m in semantic_memories if m.revision_key not in unavailable_revisions
            ]
            all_semantics = [
                m for m in all_semantics if m.revision_key not in unavailable_revisions
            ]
        if revision_snapshots or unavailable_revisions:
            semantic_memories = await _restore_historical_revision_memories(
                semantic_memories,
                projection_revisions,
                revision_snapshots,
                valid_at=valid_at,
                store=self._semantic_store,
                tenant_id=tenant_id,
                as_of=evaluation_time,
            )
            projected = {m.id: m for m in semantic_memories if m.revision_key in revision_snapshots}
            all_semantics = [projected.get(m.id, m) for m in all_semantics]
            episode_support_index = build_episode_support_index(
                [*all_semantics, *retracted_semantics]
            )
            episode_slot_index = build_episode_slot_index(all_semantics)
            episode_support_provenance_index = build_episode_support_provenance_index(all_semantics)
        (
            semantic_memories,
            historical_semantics,
            historical_episodes,
        ) = await _project_reinforced_semantics(
            semantic_memories,
            projection_revisions,
            loaded_episode_by_id,
            [*all_semantics, *retracted_semantics, *projection_bases],
            store=self._semantic_store,
            episode_store=self._episode_store,
            tenant_id=tenant_id,
            as_of=evaluation_time,
            valid_at=valid_at,
            unavailable_revision_keys=unavailable_revisions,
        )
        if historical_semantics:
            episodes = [historical_episodes.get(e.id, e) for e in episodes]
            if valid_at is not None:
                episodes = [
                    episode for episode in episodes if _episode_visible_at(episode, valid_at)
                ]
            present = {episode.id for episode in episodes}
            episodes.extend(
                e
                for e in historical_episodes.values()
                if e.id not in present and (valid_at is None or _episode_visible_at(e, valid_at))
            )
            trace_episode_by_id.update(historical_episodes)
            all_semantics = [historical_semantics.get(m.id, m) for m in all_semantics]
            present_semantics = {memory.id for memory in all_semantics}
            all_semantics.extend(
                m for m in historical_semantics.values() if m.id not in present_semantics
            )
            episode_support_index = build_episode_support_index(
                [*all_semantics, *retracted_semantics]
            )
            episode_slot_index = build_episode_slot_index(all_semantics)
            episode_support_provenance_index = build_episode_support_provenance_index(all_semantics)
        semantic_memories = [memory for memory in semantic_memories if memory.is_active]
        hidden_episodes = unknown_correction_episode_ids(revisions, as_of=evaluation_time)
        if valid_at is None:
            hidden_episodes.update(hidden_current_episode_ids(revisions, as_of=evaluation_time))
        episodes = [episode for episode in episodes if episode.id not in hidden_episodes]
        episodes = await selectively_filter_stale_episode_content(
            episodes,
            revisions,
            as_of=evaluation_time,
            valid_at=valid_at,
            tenant_id=tenant_id,
            observation_store=self._observation_store,
        )
        if valid_at is None:
            eligible_semantics = [
                memory
                for memory in semantic_memories
                if memory.status
                not in (SemanticMemoryStatus.SUPERSEDED, SemanticMemoryStatus.RETRACTED)
                and (semantic_statuses is None or memory.status in semantic_statuses)
            ]
        else:
            eligible_semantics = [
                memory
                for memory in semantic_memories
                if memory.status is not SemanticMemoryStatus.RETRACTED
                and (semantic_statuses is None or memory.status in semantic_statuses)
            ]
        candidates = build_activation_candidates(
            episodes,
            eligible_semantics,
            episode_support_provenance_index=episode_support_provenance_index,
        )
        candidates = _historically_safe_candidates(
            candidates, trace_episode_by_id, as_of=evaluation_time
        )
        episodes = [episode for episode in episodes if episode.ended_at <= evaluation_time]
        candidates = await self._filter_recallable_candidates(
            candidates=candidates,
            tenant_id=tenant_id,
            include_forgotten=include_forgotten,
        )
        if len(candidates) > self._activation_config.max_candidates:
            raise CandidateSetTooLargeError(
                f"Candidate set size {len(candidates)} exceeds max_candidates "
                f"{self._activation_config.max_candidates}."
            )

        identities = [candidate.identity for candidate in candidates]
        references, learned_associations = await asyncio.gather(
            self._list_activation_traces(
                tenant_id=tenant_id,
                identities=identities,
                before_or_at=evaluation_time,
            ),
            self._load_learned_associations(
                tenant_id=tenant_id,
                identities=identities,
            ),
        )
        entity_relationships = tuple(
            await self._entity_relationship_store.list(tenant_id=tenant_id)
        )
        episode_by_id = {episode.id: episode for episode in episodes}
        inhibition_traces = await self._inhibition_traces_for_retrieval(
            tenant_id=tenant_id,
            identities=identities,
            as_of=evaluation_time,
        )
        if isinstance(self._declarative_activator, ACTRDeclarativeActivator):
            return self._declarative_activator.rank_evaluated(
                candidates=candidates,
                cue=cue,
                references=references,
                as_of=evaluation_time,
                config=self._activation_config,
                limit=limit,
                learned_associations=learned_associations,
                episode_support_index=episode_support_index,
                valid_at=valid_at,
                episode_slot_index=episode_slot_index,
                entity_relationships=entity_relationships,
                subject_id=subject_id,
                episode_by_id=episode_by_id,
                competition_config=self._competition_config,
                competition_matcher=self._competition_matcher,
                inhibition_config=self._inhibition_config,
                inhibition_traces=inhibition_traces,
            )
        ranked = self._declarative_activator.rank(
            candidates=candidates,
            cue=cue,
            references=references,
            as_of=evaluation_time,
            config=self._activation_config,
            limit=limit,
            learned_associations=learned_associations,
            episode_support_index=episode_support_index,
            valid_at=valid_at,
            episode_slot_index=episode_slot_index,
            entity_relationships=entity_relationships,
            subject_id=subject_id,
            episode_by_id=episode_by_id,
            competition_config=self._competition_config,
            competition_matcher=self._competition_matcher,
            inhibition_config=self._inhibition_config,
            inhibition_traces=inhibition_traces,
        )
        return _RankedRetrieval(results=tuple(ranked), interference=None)

    async def select_working_memory(
        self,
        query: str | RetrievalCue,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        goal: str | RetrievalCue | None = None,
        retrieval_context: RetrievalContext | None = None,
        previous: WorkingMemorySnapshot | None = None,
        prompt_budget_tokens: int | None = None,
        as_of: datetime | None = None,
        valid_at: datetime | None = None,
        semantic_statuses: frozenset[SemanticMemoryStatus] | None = None,
        include_forgotten: bool = False,
    ) -> WorkingMemorySnapshot:
        """Select a bounded working-memory set from declarative recall candidates."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if prompt_budget_tokens is not None and prompt_budget_tokens <= 0:
            raise ValidationError("prompt_budget_tokens must be greater than zero.")

        config = self._working_memory_config
        prepared = await self._prepare_retrieval_state(
            query=query,
            tenant_id=tenant_id,
            subject_id=subject_id,
            goal=goal,
            retrieval_context=retrieval_context,
            as_of=as_of,
            valid_at=valid_at,
            semantic_statuses=semantic_statuses,
            include_forgotten=include_forgotten,
            pool_limit=config.candidate_pool_size,
        )
        return self._select_working_memory_from_results(
            prepared=prepared,
            candidates=prepared.results,
            tenant_id=tenant_id,
            subject_id=subject_id,
            previous=previous,
            prompt_budget_tokens=prompt_budget_tokens,
        )

    async def assess_memory(
        self,
        query: str | RetrievalCue,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        goal: str | RetrievalCue | None = None,
        retrieval_context: RetrievalContext | None = None,
        as_of: datetime | None = None,
        valid_at: datetime | None = None,
        semantic_statuses: frozenset[SemanticMemoryStatus] | None = None,
        include_forgotten: bool = False,
    ) -> MemoryAssessment:
        """Assess retrieved memory state without mutating cognitive stores."""
        if not self._metamemory_config.enabled:
            raise ValidationError("Metamemory assessment is disabled.")
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if valid_at is not None and valid_at.tzinfo is None:
            raise ValidationError("valid_at must be timezone-aware.")

        config = self._metamemory_config
        prepared = await self._prepare_retrieval_state(
            query=query,
            tenant_id=tenant_id,
            subject_id=subject_id,
            goal=goal,
            retrieval_context=retrieval_context,
            as_of=as_of,
            valid_at=valid_at,
            semantic_statuses=semantic_statuses,
            include_forgotten=include_forgotten,
            pool_limit=config.candidate_pool_size,
        )
        return self._assess_memory_from_results(
            prepared=prepared,
            candidates=prepared.results,
            tenant_id=tenant_id,
            subject_id=subject_id,
        )

    async def prepare_context(
        self,
        query: str | RetrievalCue,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        goal: str | RetrievalCue | None = None,
        retrieval_context: RetrievalContext | None = None,
        previous: WorkingMemorySnapshot | None = None,
        prompt_budget_tokens: int | None = None,
        as_of: datetime | None = None,
        valid_at: datetime | None = None,
        semantic_statuses: frozenset[SemanticMemoryStatus] | None = None,
        include_forgotten: bool = False,
    ) -> MemoryContext:
        """Prepare bounded working memory and metamemory assessment in one read operation."""
        if not self._metamemory_config.enabled:
            raise ValidationError("Metamemory assessment is disabled.")
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if prompt_budget_tokens is not None and prompt_budget_tokens <= 0:
            raise ValidationError("prompt_budget_tokens must be greater than zero.")
        if valid_at is not None and valid_at.tzinfo is None:
            raise ValidationError("valid_at must be timezone-aware.")

        wm_config = self._working_memory_config
        mm_config = self._metamemory_config
        pool_limit = max(wm_config.candidate_pool_size, mm_config.candidate_pool_size)
        prepared = await self._prepare_retrieval_state(
            query=query,
            tenant_id=tenant_id,
            subject_id=subject_id,
            goal=goal,
            retrieval_context=retrieval_context,
            as_of=as_of,
            valid_at=valid_at,
            semantic_statuses=semantic_statuses,
            include_forgotten=include_forgotten,
            pool_limit=pool_limit,
        )
        wm_candidates = prepared.results[: wm_config.candidate_pool_size]
        mm_candidates = prepared.results[: mm_config.candidate_pool_size]
        candidate_assessment = self._assess_memory_from_results(
            prepared=prepared,
            candidates=mm_candidates,
            tenant_id=tenant_id,
            subject_id=subject_id,
        )
        temporal_mode = _temporal_retrieval_mode(
            prepared.query_cue, valid_at=prepared.valid_at, config=self._activation_config
        )
        if (
            _assess_answerability(
                mm_candidates,
                prepared.query_cue,
                valid_at=prepared.valid_at,
                activation_config=self._activation_config,
            )
            is MemoryAnswerability.RESOLVED
        ):
            priority_identities = frozenset(
                _identity_from_recall(result)
                for result in mm_candidates
                if _has_resolving_semantic_assertion(
                    (result,),
                    prepared.query_cue,
                    activation_config=self._activation_config,
                    temporal_mode=temporal_mode,
                )
            )
        else:
            priority_identities = frozenset()
        if priority_identities:
            # A wider assessment pool may contain the only resolving record.
            # Admit it before supplementary items without exceeding the
            # configured working-memory candidate bound.
            wm_candidates = tuple(
                [
                    result
                    for result in mm_candidates
                    if _identity_from_recall(result) in priority_identities
                ]
                + [
                    result
                    for result in wm_candidates
                    if _identity_from_recall(result) not in priority_identities
                ]
            )[: wm_config.candidate_pool_size]
        working_memory = self._select_working_memory_from_results(
            prepared=prepared,
            candidates=wm_candidates,
            tenant_id=tenant_id,
            subject_id=subject_id,
            previous=previous,
            prompt_budget_tokens=prompt_budget_tokens,
            priority_identities=priority_identities,
        )
        # The selector estimates item text; include the header, bullets and
        # indentation in the public context's actual rendering budget.
        budget = working_memory.prompt_budget_tokens
        selection_budget = budget
        for _ in range(4):
            rendered_tokens = self._token_estimator.estimate(
                _render_working_memory(working_memory.items)
            )
            if rendered_tokens <= budget or selection_budget <= 1:
                break
            selection_budget = max(1, selection_budget - (rendered_tokens - budget))
            working_memory = self._select_working_memory_from_results(
                prepared=prepared,
                candidates=wm_candidates,
                tenant_id=tenant_id,
                subject_id=subject_id,
                previous=previous,
                prompt_budget_tokens=selection_budget,
                priority_identities=priority_identities,
            )
        working_memory = replace(working_memory, prompt_budget_tokens=budget)
        items = list(working_memory.items)
        while items and self._token_estimator.estimate(_render_working_memory(items)) > budget:
            items.pop()
        if len(items) != len(working_memory.items):
            retained = {item.chunk.chunk_id for item in items if item.chunk is not None}
            chunks = tuple(
                replace(
                    chunk,
                    selected=False,
                    rejection_reason=WorkingMemoryRejectionReason.TOKEN_BUDGET.value,
                )
                if chunk.selected and chunk.chunk_id not in retained
                else chunk
                for chunk in working_memory.chunks
            )
            working_memory = replace(
                working_memory,
                items=tuple(items),
                chunks=chunks,
                selected_count=len(items),
                selected_chunk_count=sum(item.chunk is not None for item in items),
                budget_skipped_count=working_memory.budget_skipped_count
                + len(working_memory.items)
                - len(items),
            )
        working_memory = replace(
            working_memory,
            estimated_prompt_tokens=self._token_estimator.estimate(_render_working_memory(items)),
        )
        assessment = self._assess_memory_from_results(
            prepared=prepared,
            candidates=working_memory.recall_results,
            tenant_id=tenant_id,
            subject_id=subject_id,
        )
        missing_flags = {
            MemoryAssessmentFlag.MISSING_KNOWLEDGE,
            MemoryAssessmentFlag.NO_RETRIEVED_MEMORY,
        }
        candidate_missing = bool(missing_flags.intersection(candidate_assessment.flags))
        delivered_missing = bool(missing_flags.intersection(assessment.flags))
        flags = list(assessment.flags)
        if (
            delivered_missing
            and MemoryAssessmentFlag.MISSING_KNOWLEDGE in candidate_assessment.flags
            and MemoryAssessmentFlag.MISSING_KNOWLEDGE not in flags
        ):
            flags.append(MemoryAssessmentFlag.MISSING_KNOWLEDGE)
        elif not candidate_missing and delivered_missing:
            flags = [flag for flag in flags if flag is not MemoryAssessmentFlag.MISSING_KNOWLEDGE]
            if working_memory.budget_skipped_count or len(items) >= wm_config.max_items:
                flags.append(MemoryAssessmentFlag.BUDGET_CONSTRAINED)
            else:
                flags.append(MemoryAssessmentFlag.EVIDENCE_NOT_DELIVERED)
        delivered_results = working_memory.recall_results
        delivered_ids = {_identity_from_recall(result) for result in delivered_results}
        related_pairs = [
            (candidate, delivered)
            for candidate in mm_candidates
            for delivered in delivered_results
            if _identity_from_recall(candidate) != _identity_from_recall(delivered)
            and candidate.memory.statement != delivered.memory.statement
            and (
                (
                    isinstance(candidate.memory, StoredSemanticMemory)
                    and isinstance(delivered.memory, StoredSemanticMemory)
                    and candidate.memory.cardinality is SemanticCardinality.ONE
                    and delivered.memory.cardinality is SemanticCardinality.ONE
                    and candidate.memory.slot_key == delivered.memory.slot_key
                )
                or (
                    isinstance(candidate.memory, StoredSemanticMemory)
                    and isinstance(delivered.memory, StoredEpisode)
                    and any(
                        derivation.episode_id == delivered.memory.id
                        for derivation in candidate.memory.derivations
                    )
                )
                or (
                    isinstance(candidate.memory, StoredEpisode)
                    and isinstance(delivered.memory, StoredSemanticMemory)
                    and any(
                        derivation.episode_id == candidate.memory.id
                        for derivation in delivered.memory.derivations
                    )
                )
                or _results_near_duplicate(
                    candidate, delivered, config=self._activation_config, slot_index={}
                )
            )
        ]
        if related_pairs:
            # Similarity identifies a relationship that may need qualification;
            # it does not establish a contradiction or decide which claim wins.
            flags.append(MemoryAssessmentFlag.RELATED_EVIDENCE_UNRESOLVED)
        if MemoryAssessmentFlag.EVIDENCE_NOT_DELIVERED not in flags and any(
            _identity_from_recall(candidate) not in delivered_ids for candidate, _ in related_pairs
        ):
            flags.append(MemoryAssessmentFlag.EVIDENCE_NOT_DELIVERED)
        assessment = replace(assessment, flags=tuple(flags))
        return MemoryContext(
            tenant_id=tenant_id,
            subject_id=subject_id,
            query=prepared.query_cue,
            goal=prepared.goal_cue,
            prepared_at=prepared.evaluation_time,
            valid_at=prepared.valid_at,
            working_memory=working_memory,
            assessment=assessment,
        )

    async def record_context_use(
        self,
        context: MemoryContext,
        *,
        referenced_at: datetime | None = None,
        request_id: str | None = None,
        min_score: float | None = None,
    ) -> None:
        """Record that prepared context memories were actually consumed."""
        await self.record_access(
            context.recall_results,
            tenant_id=context.tenant_id,
            referenced_at=referenced_at,
            request_id=request_id,
            min_score=min_score,
        )

    async def resolve_provenance(
        self,
        context: MemoryContext,
        *,
        max_evidence: int = DEFAULT_MAX_PROVENANCE_EVIDENCE,
    ) -> ContextProvenance:
        """Resolve bounded historical attribution for prepared context.

        This read-only operation does not alter recall, ranking, rendering,
        activation references, learning, or any other cognitive state.
        """
        resolver = SourceProvenanceResolver(
            observation_store=self._observation_store,
            episode_store=self._episode_store,
        )
        return await resolver.resolve(context, max_evidence=max_evidence)

    async def assess_source_memory(
        self,
        context: MemoryContext,
        *,
        max_evidence: int = DEFAULT_MAX_PROVENANCE_EVIDENCE,
    ) -> SourceMemoryAssessment:
        """Assess selected context evidence without another retrieval or any writes."""
        _source_positive_limit(max_evidence, "max_evidence")
        provenance = await self.resolve_provenance(context, max_evidence=max_evidence)
        return assess_context_sources(context, provenance)

    async def inspect_semantic_slot(
        self,
        slot: SemanticSlotQuery,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        as_of: datetime | None = None,
        valid_at: datetime | None = None,
        limits: SourceInspectionLimits | None = None,
    ) -> SemanticSlotAssessment:
        """Inspect exact stored semantic state, independent of recall accessibility."""
        if not isinstance(tenant_id, str) or not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not isinstance(slot, SemanticSlotQuery):
            raise ValidationError("slot must be a SemanticSlotQuery.")
        if valid_at is not None and (valid_at.tzinfo is None or valid_at.utcoffset() is None):
            raise ValidationError("valid_at must be timezone-aware.")
        if subject_id is not None and (not isinstance(subject_id, str) or not subject_id.strip()):
            raise ValidationError("subject_id must be None or a non-empty string.")
        evaluation_time = _evaluation_time(as_of)
        await self._check_history_order(tenant_id=tenant_id, as_of=as_of)
        bounds = limits or SourceInspectionLimits()
        slot_key = semantic_slot_key(
            tenant_id=tenant_id,
            subject_entity_id=slot.subject_entity_id,
            predicate=slot.predicate,
            qualifiers=slot.qualifiers,
        )
        records = (
            await self._semantic_inspection_store.inspect_slot(
                tenant_id=tenant_id,
                subject_id=subject_id,
                slot_key=slot_key,
                max_revisions=bounds.max_revisions,
                max_relations=bounds.max_relations,
            )
            if self._semantic_inspection_store is not None
            else None
        )
        if (
            as_of is not None
            and records is not None
            and records.is_complete
            and id(self._semantic_inspection_store) == id(self._semantic_store)
        ):
            current_revisions = recover_closed_correction_links(records.revisions)
            projected_revisions, _, unavailable_revisions = await _historical_projection_revisions(
                current_revisions,
                store=self._semantic_store,
                tenant_id=tenant_id,
                as_of=evaluation_time,
            )
            relations = records.relations
            unavailable_relations = False
            read_relations = getattr(self._semantic_store, "historical_relations", None)
            if read_relations is None and relations:
                relations = ()
                unavailable_relations = True
            if read_relations is not None and relations:
                all_recorded = await read_relations(
                    tenant_id=tenant_id, as_of=datetime.max.replace(tzinfo=UTC)
                )
                current_keys = {
                    (r.left_revision_key, r.right_revision_key, r.relation, r.effective_at)
                    for r in relations
                }
                recorded_keys = {
                    (r.left_revision_key, r.right_revision_key, r.relation, r.effective_at)
                    for r in all_recorded
                }
                if current_keys <= recorded_keys:
                    known = await read_relations(tenant_id=tenant_id, as_of=evaluation_time)
                    relations = tuple(
                        r
                        for r in known
                        if (r.left_revision_key, r.right_revision_key, r.relation, r.effective_at)
                        in current_keys
                    )
                else:
                    relations = ()
                    unavailable_relations = True
            records = replace(
                records,
                revisions=tuple(projected_revisions),
                relations=relations,
                revisions_overflow=records.revisions_overflow or bool(unavailable_revisions),
                relations_overflow=records.relations_overflow or unavailable_relations,
            )
        return await inspect_slot_sources(
            records,
            tenant_id=tenant_id,
            subject_id=subject_id,
            slot_key=slot_key,
            as_of=evaluation_time,
            valid_at=valid_at,
            historical_currentness=as_of is not None,
            limits=bounds,
            observation_store=self._observation_store,
            episode_store=self._episode_store,
        )

    async def record_access(
        self,
        results: Sequence[RecallResult],
        *,
        tenant_id: str,
        referenced_at: datetime | None = None,
        reference_kind: ActivationReferenceKind = ActivationReferenceKind.RETRIEVED,
        request_id: str | None = None,
        min_score: float | None = None,
    ) -> None:
        """Record explicit access to recalled memories for base-level activation."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if referenced_at is not None:
            if referenced_at.tzinfo is None:
                raise ValidationError("referenced_at must be timezone-aware.")
            timestamp = referenced_at.astimezone(UTC)
        else:
            timestamp = datetime.now(UTC)
        if not results:
            return

        score_floor = (
            min_score if min_score is not None else self._activation_config.access_minimum_score
        )
        consumed = list(results)
        if score_floor is not None:
            consumed = [result for result in consumed if result.score >= score_floor]
        if not consumed:
            return

        reinforcement_results = await self._reinforcement_results(
            consumed,
            tenant_id=tenant_id,
            timestamp=timestamp,
        )
        if reinforcement_results:
            references = [
                MemoryReference(
                    tenant_id=tenant_id,
                    memory_kind=result.memory_kind,
                    memory_key=_memory_key_from_result(result),
                    reference_kind=reference_kind,
                    referenced_at=timestamp,
                    request_id=request_id,
                )
                for result in reinforcement_results
            ]
            await self._activation_store.append_references(references)
            await self._dynamics_store.reactivate(
                tenant_id=tenant_id,
                identities=[
                    MemoryIdentity(
                        memory_kind=result.memory_kind,
                        memory_key=_memory_key_from_result(result),
                    )
                    for result in reinforcement_results
                ],
                at=timestamp,
            )
        if self._inhibition_config.enabled:
            inhibitory_traces = build_inhibitory_traces(
                consumed,
                tenant_id=tenant_id,
                config=self._inhibition_config,
                induced_at=timestamp,
                request_id=request_id,
            )
            if inhibitory_traces:
                await self._inhibition_store.append_traces(inhibitory_traces)

    async def _inhibition_traces_for_retrieval(
        self,
        *,
        tenant_id: str,
        identities: Sequence[MemoryIdentity],
        as_of: datetime,
    ) -> Mapping[MemoryIdentity, tuple[InhibitoryTrace, ...]]:
        """Load traces for application. Skip the store when application is off."""
        if not self._inhibition_config.apply_to_recall or not identities:
            return {}
        lookback = recovery_lookback_seconds(self._inhibition_config)
        traces = await self._inhibition_store.list_for_memories(
            tenant_id=tenant_id,
            identities=identities,
            after=as_of - timedelta(seconds=lookback),
            before_or_at=as_of,
            limit_per_memory=self._inhibition_config.max_traces_per_memory,
        )
        return dict(traces)

    async def _reinforcement_results(
        self,
        consumed: Sequence[RecallResult],
        *,
        tenant_id: str,
        timestamp: datetime,
    ) -> list[RecallResult]:
        """Drop memories that already hit the positive-reference burst limit.

        Burst limiting does not change whether a memory was consumed.
        """
        burst_limit = self._activation_config.access_burst_limit
        if burst_limit is None:
            return list(consumed)
        window = self._activation_config.access_burst_window_seconds
        identities = [
            MemoryIdentity(
                memory_kind=result.memory_kind,
                memory_key=_memory_key_from_result(result),
            )
            for result in consumed
        ]
        traces = await self._activation_store.list_reference_traces(
            tenant_id=tenant_id,
            identities=identities,
            before_or_at=timestamp,
        )
        reinforcement: list[RecallResult] = []
        for result in consumed:
            identity = MemoryIdentity(
                memory_kind=result.memory_kind,
                memory_key=_memory_key_from_result(result),
            )
            recent_count = sum(
                1
                for trace in traces.get(identity, ())
                if (timestamp - trace.referenced_at).total_seconds() <= window
            )
            if recent_count >= burst_limit:
                continue
            reinforcement.append(result)
        return reinforcement

    async def list_inhibition_traces(
        self,
        *,
        tenant_id: str,
        memory_kind: MemoryKind,
        memory_key: str,
        as_of: datetime | None = None,
    ) -> tuple[InhibitoryTrace, ...]:
        """Read inhibitory traces for one memory. Does not apply them to retrieval."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        if as_of is not None and as_of.tzinfo is None:
            raise ValidationError("as_of must be timezone-aware.")
        traces = await self._inhibition_store.list_for_memory(
            tenant_id=tenant_id,
            identity=MemoryIdentity(memory_kind=memory_kind, memory_key=memory_key),
            as_of=as_of,
        )
        return tuple(traces)

    async def apply_forgetting(
        self,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        as_of: datetime | None = None,
    ) -> ForgettingResult:
        """Evaluate forgetting lifecycle state for durable memories."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self._forgetting_config.enabled:
            return ForgettingResult()

        evaluation_time = _evaluation_time(as_of)
        episodes, semantic_memories = await asyncio.gather(
            self._episode_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=False,
            ),
            self._semantic_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=False,
            ),
        )
        episodes = [
            episode for episode in episodes if _episode_visible_at(episode, evaluation_time)
        ]
        candidates = build_activation_candidates(
            episodes,
            [
                memory
                for memory in semantic_memories
                if memory.status
                not in (SemanticMemoryStatus.SUPERSEDED, SemanticMemoryStatus.RETRACTED)
            ],
        )
        if not candidates:
            return ForgettingResult()

        episode_id_to_identity = {
            episode.id: MemoryIdentity(
                memory_kind=MemoryKind.EPISODE,
                memory_key=episode.memory_key,
            )
            for episode in episodes
        }
        protected_identities: set[MemoryIdentity] = set()
        if self._forgetting_config.protect_semantic_support:
            for memory in semantic_memories:
                if memory.status is SemanticMemoryStatus.SUPERSEDED:
                    continue
                for derivation in memory.derivations:
                    if derivation.relation is not SemanticDerivationRelation.SUPPORTS:
                        continue
                    identity = episode_id_to_identity.get(derivation.episode_id)
                    if identity is not None:
                        protected_identities.add(identity)

        identities = [candidate.identity for candidate in candidates]
        dynamics, references = await asyncio.gather(
            self._dynamics_store.get_many(tenant_id=tenant_id, identities=identities),
            self._list_activation_traces(
                tenant_id=tenant_id,
                identities=identities,
                before_or_at=evaluation_time,
            ),
        )

        decisions = [
            self._forgetting_evaluator.evaluate(
                candidate=candidate,
                references=references.get(candidate.identity, ()),
                previous=dynamics.get(candidate.identity),
                as_of=evaluation_time,
                activation_config=self._activation_config,
                forgetting_config=self._forgetting_config,
                tenant_id=tenant_id,
                protected_identities=frozenset(protected_identities),
            )
            for candidate in candidates
        ]
        await self._dynamics_store.upsert_many([decision.dynamics for decision in decisions])

        compaction_result = None
        if self._forgetting_config.enable_reference_compaction:
            compact_before = evaluation_time - timedelta(
                seconds=self._forgetting_config.compact_after_seconds
            )
            compaction_result = await self._activation_store.compact_references(
                tenant_id=tenant_id,
                before=compact_before,
                bucket_seconds=self._forgetting_config.compaction_bucket_seconds,
            )

        active = fading = forgotten = reactivated = 0
        for decision in decisions:
            if decision.dynamics.retention_state is MemoryRetentionState.ACTIVE:
                active += 1
            elif decision.dynamics.retention_state is MemoryRetentionState.FADING:
                fading += 1
            else:
                forgotten += 1
            if decision.reactivated:
                reactivated += 1

        return ForgettingResult(
            evaluated=len(decisions),
            active=active,
            fading=fading,
            forgotten=forgotten,
            reactivated=reactivated,
            references_compacted=(
                compaction_result.references_compacted if compaction_result else 0
            ),
        )

    def sleep(self) -> None:
        """Run deferred memory maintenance (no-op in this release)."""

    async def process(
        self,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        as_of: datetime | None = None,
    ) -> MemoryProcessingResult:
        """Encode episodes and consolidate semantics with one evaluation timestamp."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")

        evaluation_time = _evaluation_time(as_of)
        episodes = await self.encode_episodes(
            tenant_id=tenant_id,
            subject_id=subject_id,
            as_of=evaluation_time,
        )
        semantics = await self.consolidate_semantics(
            tenant_id=tenant_id,
            subject_id=subject_id,
            as_of=evaluation_time,
        )
        return MemoryProcessingResult(
            tenant_id=tenant_id,
            subject_id=subject_id,
            processed_at=evaluation_time,
            episodes=episodes,
            semantics=semantics,
        )

    async def encode_episodes(
        self,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        as_of: datetime | None = None,
    ) -> EpisodeEncodingResult:
        """Build current episodic memories from stored observations."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")

        evaluation_time = _evaluation_time(as_of)
        observations = await self._observation_store.list(
            tenant_id=tenant_id,
            subject_id=subject_id,
        )
        candidates = self._episodic_encoder.encode(observations)
        result = EpisodeEncodingResult(
            observations=len(observations),
            candidates=len(candidates),
        )
        active_keys: set[str] = set()
        for candidate in candidates:
            active_keys.add(candidate.memory_key)
            status = await self._episode_store.upsert(candidate, as_of=evaluation_time)
            result = result.record(status)

        deactivated = await self._episode_store.deactivate_missing(
            tenant_id=tenant_id,
            subject_id=subject_id,
            active_memory_keys=active_keys,
            as_of=evaluation_time,
        )
        return replace(result, deactivated=deactivated)

    async def list_episodes(
        self,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        include_inactive: bool = False,
        limit: int | None = None,
    ) -> list[StoredEpisode]:
        """List encoded episodes for a tenant."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if limit is not None and limit <= 0:
            raise ValidationError("Limit must be greater than zero.")
        return await self._episode_store.list(
            tenant_id=tenant_id,
            subject_id=subject_id,
            include_inactive=include_inactive,
            limit=limit,
        )

    async def consolidate_semantics(
        self,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        as_of: datetime | None = None,
    ) -> SemanticConsolidationResult:
        """Build semantic memories from active episodic memories."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")

        evaluation_time = _evaluation_time(as_of)
        diagnostics = (
            SemanticDecisionCollector(self._semantic_diagnostics_config.max_items)
            if self._semantic_diagnostics_config.enabled
            else None
        )
        if diagnostics is not None:
            diagnostics.complete = (
                type(self._semantic_extractor) is MetadataSemanticExtractor
                and type(self._semantic_consolidator) is ComplementaryLearningSemanticConsolidator
                and type(self._semantic_reconciler) is DeterministicSemanticReconciler
            )
        episodes = await self._episode_store.list(
            tenant_id=tenant_id,
            subject_id=subject_id,
            include_inactive=False,
        )
        observation_ids = {
            evidence.observation_id for episode in episodes for evidence in episode.evidence
        }
        observations = await self._observation_store.get_many(
            tenant_id=tenant_id,
            observation_ids=observation_ids,
        )
        observations_by_id = {observation.id: observation for observation in observations}
        if diagnostics is not None:
            diagnostics.source_identities = {
                o.id: (o.source_namespace, o.source_record_id) for o in observations
            }
        if (
            diagnostics is not None
            and self._authority_promotion_enabled()
            and type(self._semantic_extractor) is MetadataSemanticExtractor
        ):
            extraction = await self._semantic_extractor.extract(
                episodes,
                observations=observations_by_id,
                diagnostics=diagnostics,
            )
        else:
            extraction = await self._semantic_extractor.extract(
                episodes,
                observations=observations_by_id,
            )
        candidates = extraction.candidates
        authority_invalid = 0
        if self._authority_promotion_enabled():
            authority_invalid = extraction.authority_invalid
            candidates, revision_invalid = qualify_source_authority(
                candidates,
                await self._authority_revisions(tenant_id=tenant_id, candidates=candidates),
                diagnostics=diagnostics,
            )
            authority_invalid += revision_invalid
        revision_candidates = self._semantic_consolidator.consolidate(
            episodes,
            candidates,
        )
        existing_memories = await self._semantic_store.list(
            tenant_id=tenant_id,
            subject_id=subject_id,
            include_inactive=True,
        )
        existing_revisions = await self._semantic_store.list_revisions(
            tenant_id=tenant_id,
            subject_id=subject_id,
        )
        correction_qualification = qualify_explicit_corrections(
            enabled=self._semantic_correction_config.enabled,
            authority_enabled=self._authority_promotion_enabled(),
            episodes=episodes,
            observations=observations_by_id,
            observation_revisions=await self._correction_revisions(
                tenant_id=tenant_id,
                episodes=episodes,
            )
            if self._semantic_correction_config.enabled
            else {},
            candidates=revision_candidates,
            existing_memories=existing_memories,
            existing_revisions=existing_revisions,
            admitted_candidates=revision_candidates,
            diagnostics=diagnostics,
        )
        if correction_qualification.withhold_memory_keys:
            revision_candidates = [
                candidate
                for candidate in revision_candidates
                if candidate.memory_key not in correction_qualification.withhold_memory_keys
            ]
        admitted, authority_deferred_conflict = defer_conflicting_authority_candidates(
            revision_candidates,
            existing_memories,
            diagnostics=diagnostics,
        )
        retracted_memory_keys = {
            revision.memory_key
            for revision in existing_revisions
            if revision.status is SemanticMemoryStatus.RETRACTED
        }
        if retracted_memory_keys:
            blocked = [
                candidate for candidate in admitted if candidate.memory_key in retracted_memory_keys
            ]
            admitted = [
                candidate
                for candidate in admitted
                if candidate.memory_key not in retracted_memory_keys
            ]
            authority_deferred_conflict += len(blocked)
            if diagnostics is not None:
                for candidate in blocked:
                    diagnostics.candidate(
                        candidate,
                        outcome=SemanticDecisionOutcome.DEFERRED,
                        reason=SemanticDecisionReason.READMISSION_AFTER_WITHDRAWAL,
                    )
        plan = self._semantic_reconciler.reconcile(
            candidates=admitted,
            existing_memories=existing_memories,
            existing_revisions=existing_revisions,
            as_of=evaluation_time,
        )
        edited = apply_explicit_semantic_edits(
            plan,
            correction_qualification.corrections,
            correction_qualification.withdrawals,
            diagnostics=diagnostics,
        )
        plan = edited.plan
        write_result = await self._semantic_store.apply_reconciliation(
            plan,
            as_of=evaluation_time,
        )
        if diagnostics is not None:
            previous_keys = {r.revision_key for r in existing_revisions}
            committed_keys = {r.revision_key for r in plan.revisions}
            for candidate in admitted:
                if candidate.revision_key in committed_keys:
                    already = candidate.revision_key in previous_keys
                    diagnostics.candidate(
                        candidate,
                        outcome=SemanticDecisionOutcome.ALREADY_APPLIED
                        if already
                        else SemanticDecisionOutcome.APPLIED,
                        reason=SemanticDecisionReason.ALREADY_APPLIED
                        if already
                        else SemanticDecisionReason.APPLIED,
                    )
                else:
                    diagnostics.complete = False
        recurrence_promoted = sum(
            promotion_basis_value(candidate.metadata) == SemanticPromotionBasis.RECURRENCE.value
            for candidate in admitted
        )
        authority_promoted = sum(
            promotion_basis_value(candidate.metadata)
            == SemanticPromotionBasis.EXPLICIT_SOURCE_AUTHORITY.value
            for candidate in admitted
        )
        result = SemanticConsolidationResult(
            episodes=len(episodes),
            extracted_candidates=len(extraction.candidates),
            extracted_failures=extraction.failed,
            canonical_claims=len(admitted),
            promoted=len(plan.current_memories),
            created=write_result.created,
            updated=write_result.updated,
            unchanged=write_result.unchanged,
            contested=sum(
                1
                for memory in plan.current_memories
                if memory.status is SemanticMemoryStatus.CONTESTED
            ),
            recurrence_promoted=recurrence_promoted,
            authority_promoted=authority_promoted,
            authority_deferred_conflict=authority_deferred_conflict,
            authority_invalid=authority_invalid,
            authoritative_corrections_applied=edited.corrections_applied,
            authoritative_withdrawals_applied=edited.withdrawals_applied,
            corrections_deferred=correction_qualification.deferred,
            corrections_invalid=correction_qualification.invalid,
            decisions=diagnostics.report(
                tenant_id=tenant_id,
                subject_id=subject_id,
                evaluated_at=evaluation_time,
                authority_evaluated=self._authority_promotion_enabled(),
                corrections_evaluated=self._semantic_correction_config.enabled,
            )
            if diagnostics
            else None,
        ).with_reconciliation(
            reinforced=plan.reinforced_count,
            coexisting=plan.coexist_count,
            conflicts=plan.conflict_count,
            superseded=plan.superseded_count,
            revisions_created=plan.revisions_created,
            revisions_updated=plan.revisions_updated,
        )
        return result

    def _authority_promotion_enabled(self) -> bool:
        return bool(
            getattr(self._semantic_consolidator, "allow_authoritative_single_episode", False)
        )

    async def _authority_revisions(
        self,
        *,
        tenant_id: str,
        candidates: Sequence[SemanticFactCandidate],
    ) -> Mapping[ObservationRevisionIdentity, Any]:
        references: list[ObservationRevisionIdentity] = []
        seen: set[ObservationRevisionIdentity] = set()
        for candidate in candidates:
            if (
                candidate.authority is None
                or candidate.source_observation_id is None
                or candidate.source_observation_revision is None
            ):
                continue
            identity = ObservationRevisionIdentity(
                observation_id=candidate.source_observation_id,
                observation_revision=candidate.source_observation_revision,
            )
            if identity in seen:
                continue
            seen.add(identity)
            references.append(identity)
        if not references:
            return {}
        return await self._observation_store.get_revisions_many(
            tenant_id=tenant_id,
            references=references,
        )

    async def _correction_revisions(
        self,
        *,
        tenant_id: str,
        episodes: Sequence[StoredEpisode],
    ) -> Mapping[ObservationRevisionIdentity, Any]:
        references = [
            ObservationRevisionIdentity(
                observation_id=evidence.observation_id,
                observation_revision=evidence.observation_revision,
            )
            for episode in episodes
            for evidence in episode.evidence
        ]
        if not references:
            return {}
        return await self._observation_store.get_revisions_many(
            tenant_id=tenant_id,
            references=references,
        )

    async def list_semantic_revisions(
        self,
        *,
        tenant_id: str,
        memory_key: str | None = None,
        subject_id: str | None = None,
        valid_at: datetime | None = None,
        limit: int | None = None,
    ) -> list[StoredSemanticRevision]:
        """List semantic revision history for a tenant."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if limit is not None and limit <= 0:
            raise ValidationError("Limit must be greater than zero.")
        if valid_at is not None and valid_at.tzinfo is None:
            raise ValidationError("valid_at must be timezone-aware.")
        return list(
            await self._semantic_store.list_revisions(
                tenant_id=tenant_id,
                memory_key=memory_key,
                subject_id=subject_id,
                valid_at=valid_at,
                limit=limit,
            )
        )

    async def list_semantic_memories(
        self,
        *,
        tenant_id: str,
        subject_id: str | None = None,
        include_inactive: bool = False,
        status: SemanticMemoryStatus | None = None,
        limit: int | None = None,
        valid_at: datetime | None = None,
    ) -> list[StoredSemanticMemory]:
        """List consolidated semantic memories for a tenant."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if limit is not None and limit <= 0:
            raise ValidationError("Limit must be greater than zero.")
        if valid_at is not None and valid_at.tzinfo is None:
            raise ValidationError("valid_at must be timezone-aware.")
        return list(
            await self._semantic_store.list(
                tenant_id=tenant_id,
                subject_id=subject_id,
                include_inactive=include_inactive,
                status=status,
                limit=limit,
                valid_at=valid_at,
            )
        )

    async def learn(self, feedback: LearningFeedback) -> LearningResult:
        """Apply outcome-driven learning from application feedback."""
        if not self._learning_config.enabled:
            return LearningResult()
        await self._validate_learning_targets(feedback)
        plan = self._learning_processor.plan(
            feedback=feedback,
            config=self._learning_config,
        )
        write_result = await self._learning_store.apply(plan)
        if write_result.unchanged:
            return LearningResult(
                created=False,
                unchanged=True,
                association_items_skipped=plan.association_items_skipped,
            )

        helpful_identities = [
            item.identity for item in plan.items if item.outcome is LearningOutcome.HELPFUL
        ]
        reactivated = 0
        if helpful_identities:
            dynamics_before = await self._dynamics_store.get_many(
                tenant_id=plan.tenant_id,
                identities=helpful_identities,
            )
            await self._dynamics_store.reactivate(
                tenant_id=plan.tenant_id,
                identities=helpful_identities,
                at=plan.occurred_at,
            )
            reactivated = sum(
                1
                for identity in helpful_identities
                if dynamics_before.get(identity) is not None
                and dynamics_before[identity].retention_state
                in {MemoryRetentionState.FADING, MemoryRetentionState.FORGOTTEN}
            )

        return LearningResult(
            created=write_result.created,
            unchanged=write_result.unchanged,
            helpful=write_result.helpful,
            unhelpful=write_result.unhelpful,
            incorrect=write_result.incorrect,
            memories_reinforced=write_result.helpful,
            associations_reinforced=write_result.associations_reinforced,
            association_items_skipped=plan.association_items_skipped,
            reactivated=reactivated,
        )

    async def list_learning_state(
        self,
        *,
        tenant_id: str,
        identities: Sequence[MemoryIdentity] | None = None,
        goal: RetrievalCue | None = None,
    ) -> list[StoredMemoryLearningState]:
        """List persisted learning counts for inspection and debugging."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")

        target_identities = list(identities or ())
        if not target_identities:
            episodes, semantic_memories = await asyncio.gather(
                self._episode_store.list(
                    tenant_id=tenant_id,
                    include_inactive=False,
                ),
                self._semantic_store.list(
                    tenant_id=tenant_id,
                    include_inactive=False,
                ),
            )
            target_identities = [
                MemoryIdentity(memory_kind=MemoryKind.EPISODE, memory_key=episode.memory_key)
                for episode in episodes
            ] + [
                MemoryIdentity(
                    memory_kind=MemoryKind.SEMANTIC,
                    memory_key=memory.memory_key,
                )
                for memory in semantic_memories
            ]

        context_key = learning_context_key(goal)
        context_keys = ("global",) if context_key == "global" else ("global", context_key)
        return list(
            await self._learning_store.list_states(
                tenant_id=tenant_id,
                identities=target_identities,
                context_keys=context_keys,
            )
        )

    async def list_entity_relationships(
        self,
        *,
        tenant_id: str,
        entity_id: str | None = None,
    ) -> list[StoredEntityRelationship]:
        """List stored entity relationships for diagnostics and inspection."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if entity_id is not None and not entity_id.strip():
            raise ValidationError("entity_id must not be empty when provided.")
        return list(
            await self._entity_relationship_store.list(
                tenant_id=tenant_id,
                entity_id=entity_id,
            )
        )

    async def clear(self, *, tenant_id: str) -> None:
        """Clear tenant learning, inhibition, activation, dynamics, and memories."""
        if not tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        await self._inhibition_store.clear(tenant_id=tenant_id)
        await self._learning_store.clear(tenant_id=tenant_id)
        await self._activation_store.clear(tenant_id=tenant_id)
        await self._dynamics_store.clear(tenant_id=tenant_id)
        await self._entity_relationship_store.clear(tenant_id=tenant_id)
        await self._semantic_store.clear(tenant_id=tenant_id)
        await self._episode_store.clear(tenant_id=tenant_id)
        await self._observation_store.clear(tenant_id=tenant_id)
        clear_order = getattr(self._episode_store, "clear_history_order", None)
        if clear_order is not None:
            await clear_order(tenant_id=tenant_id)

    async def _prepare_retrieval_state(
        self,
        *,
        query: str | RetrievalCue,
        tenant_id: str,
        subject_id: str | None,
        goal: str | RetrievalCue | None,
        retrieval_context: RetrievalContext | None = None,
        as_of: datetime | None,
        valid_at: datetime | None,
        semantic_statuses: frozenset[SemanticMemoryStatus] | None,
        include_forgotten: bool,
        pool_limit: int,
    ) -> _PreparedRetrieval:
        query_cue = _normalise_cue(
            query, subject_id=subject_id, retrieval_context=retrieval_context
        )
        goal_cue = _normalize_goal_cue(goal, query_cue)
        evaluation_time = _evaluation_time(as_of)
        await self._check_history_order(tenant_id=tenant_id, as_of=as_of)
        ranked = await self._rank_declarative_results(
            cue=query_cue,
            tenant_id=tenant_id,
            subject_id=subject_id,
            limit=pool_limit,
            evaluation_time=evaluation_time,
            valid_at=valid_at,
            semantic_statuses=semantic_statuses,
            include_forgotten=include_forgotten,
        )
        results = ranked.results
        learning_states: tuple[StoredMemoryLearningState, ...] = ()
        learning_utilities: Mapping[MemoryIdentity, float] | None = None
        if self._learning_config.enabled and results:
            context_key = learning_context_key(goal_cue)
            identities = [_identity_from_recall(result) for result in results]
            learning_states_list = await self._learning_store.list_states(
                tenant_id=tenant_id,
                identities=identities,
                context_keys=("global", context_key),
            )
            learning_states = tuple(learning_states_list)
            learning_utilities = build_learning_utilities(
                identities=identities,
                states=learning_states,
                context_key=context_key,
                config=self._learning_config,
            )
        return _PreparedRetrieval(
            query_cue=query_cue,
            goal_cue=goal_cue,
            evaluation_time=evaluation_time,
            valid_at=valid_at,
            results=results,
            learning_states=learning_states,
            learning_utilities=learning_utilities,
            interference=ranked.interference,
        )

    def _select_working_memory_from_results(
        self,
        *,
        prepared: _PreparedRetrieval,
        candidates: Sequence[RecallResult],
        tenant_id: str,
        subject_id: str | None,
        previous: WorkingMemorySnapshot | None,
        prompt_budget_tokens: int | None,
        priority_identities: frozenset[MemoryIdentity] = frozenset(),
    ) -> WorkingMemorySnapshot:
        if type(self._working_memory_selector) is DeterministicWorkingMemorySelector:
            return self._working_memory_selector.select(
                candidates=candidates,
                goal=prepared.goal_cue,
                tenant_id=tenant_id,
                subject_id=subject_id,
                previous=previous,
                as_of=prepared.evaluation_time,
                config=self._working_memory_config,
                token_estimator=self._token_estimator,
                prompt_budget_tokens=prompt_budget_tokens,
                learning_utilities=prepared.learning_utilities,
                activation_config=self._activation_config,
                priority_identities=priority_identities,
            )
        return self._working_memory_selector.select(
            candidates=candidates,
            goal=prepared.goal_cue,
            tenant_id=tenant_id,
            subject_id=subject_id,
            previous=previous,
            as_of=prepared.evaluation_time,
            config=self._working_memory_config,
            token_estimator=self._token_estimator,
            prompt_budget_tokens=prompt_budget_tokens,
            learning_utilities=prepared.learning_utilities,
            activation_config=self._activation_config,
        )

    def _assess_memory_from_results(
        self,
        *,
        prepared: _PreparedRetrieval,
        candidates: Sequence[RecallResult],
        tenant_id: str,
        subject_id: str | None,
    ) -> MemoryAssessment:
        return self._memory_monitor.assess(
            candidates=candidates,
            query=prepared.query_cue,
            goal=prepared.goal_cue,
            tenant_id=tenant_id,
            subject_id=subject_id,
            as_of=prepared.evaluation_time,
            valid_at=prepared.valid_at,
            config=self._metamemory_config,
            activation_config=self._activation_config,
            learning_utilities=prepared.learning_utilities,
            learning_states=prepared.learning_states,
            interference=prepared.interference,
        )

    def _attach_context_matches_to_results(
        self,
        results: Sequence[RecallResult],
        cue: RetrievalCue,
    ) -> list[RecallResult]:
        return list(results)

    def _attach_context_matches_to_inspection(
        self,
        inspection: RecallInspectionResult,
        cue: RetrievalCue,
    ) -> RecallInspectionResult:
        return _with_inspection_retrieval_context(inspection, cue)

    async def _filter_recallable_candidates(
        self,
        *,
        candidates: list[ActivationCandidate],
        tenant_id: str,
        include_forgotten: bool,
    ) -> list[ActivationCandidate]:
        if (
            not self._forgetting_config.enabled
            or include_forgotten
            or not self._forgetting_config.exclude_forgotten_from_recall
        ):
            return candidates

        identities = [candidate.identity for candidate in candidates]
        dynamics = await self._dynamics_store.get_many(
            tenant_id=tenant_id,
            identities=identities,
        )
        return [
            candidate
            for candidate in candidates
            if dynamics.get(candidate.identity) is None
            or dynamics[candidate.identity].retention_state is not MemoryRetentionState.FORGOTTEN
        ]

    async def _list_activation_traces(
        self,
        *,
        tenant_id: str,
        identities: Sequence[MemoryIdentity],
        before_or_at: datetime,
    ) -> Mapping[MemoryIdentity, tuple[ActivationReferenceTrace, ...]]:
        access_traces, learning_traces = await asyncio.gather(
            self._activation_store.list_reference_traces(
                tenant_id=tenant_id,
                identities=identities,
                before_or_at=before_or_at,
            ),
            self._learning_store.list_reinforcement_traces(
                tenant_id=tenant_id,
                identities=identities,
                before_or_at=before_or_at,
            ),
        )
        merged: dict[MemoryIdentity, list[ActivationReferenceTrace]] = {}
        for source in (access_traces, learning_traces):
            for identity, traces in source.items():
                merged.setdefault(identity, []).extend(traces)
        return {
            identity: tuple(sorted(traces, key=lambda trace: trace.referenced_at))
            for identity, traces in merged.items()
        }

    async def _load_learned_associations(
        self,
        *,
        tenant_id: str,
        identities: Sequence[MemoryIdentity],
    ) -> tuple[LearnedAssociation, ...]:
        if not self._learning_config.enabled or not identities:
            return ()
        stored = await self._learning_store.list_associations(
            tenant_id=tenant_id,
            identities=identities,
        )
        learned: list[LearnedAssociation] = []
        for association in stored:
            strength = calculate_association_strength(
                association.coactivation_count,
                config=self._learning_config,
            )
            if strength <= 0.0:
                continue
            learned.append(
                LearnedAssociation(
                    left=association.left,
                    right=association.right,
                    strength=strength,
                    coactivation_count=association.coactivation_count,
                )
            )
        return tuple(learned)

    async def _validate_learning_targets(self, feedback: LearningFeedback) -> None:
        episodes, semantic_memories = await asyncio.gather(
            self._episode_store.list(
                tenant_id=feedback.tenant_id,
                subject_id=feedback.subject_id,
                include_inactive=False,
            ),
            self._semantic_store.list(
                tenant_id=feedback.tenant_id,
                subject_id=feedback.subject_id,
                include_inactive=False,
            ),
        )
        episodes_by_key = {episode.memory_key: episode for episode in episodes}
        semantics_by_key = {memory.memory_key: memory for memory in semantic_memories}
        revision_keys: set[str] = {
            item.revision_key
            for item in feedback.items
            if item.revision_key is not None and item.revision_key.strip()
        }
        revisions_by_key: dict[str, StoredSemanticRevision] = {}
        if revision_keys:
            revisions = await self._semantic_store.list_revisions(
                tenant_id=feedback.tenant_id,
                subject_id=feedback.subject_id,
            )
            revisions_by_key = {revision.revision_key: revision for revision in revisions}

        for item in feedback.items:
            identity = item.identity
            if identity.memory_kind is MemoryKind.EPISODE:
                episode = episodes_by_key.get(identity.memory_key)
                if episode is None:
                    raise ValidationError(
                        f"Unknown episode memory_key {identity.memory_key!r} for tenant."
                    )
                if feedback.subject_id is not None and episode.subject_id != feedback.subject_id:
                    raise ValidationError(
                        f"Episode {identity.memory_key!r} subject_id does not match feedback."
                    )
                if item.revision_key is not None:
                    raise ValidationError("revision_key is only valid for semantic memories.")
                continue

            memory = semantics_by_key.get(identity.memory_key)
            if memory is None:
                raise ValidationError(
                    f"Unknown semantic memory_key {identity.memory_key!r} for tenant."
                )
            if feedback.subject_id is not None and memory.subject_id != feedback.subject_id:
                raise ValidationError(
                    f"Semantic memory {identity.memory_key!r} subject_id does not match feedback."
                )
            if item.revision_key is not None:
                revision = revisions_by_key.get(item.revision_key)
                if revision is None:
                    raise ValidationError(f"Unknown revision_key {item.revision_key!r} for tenant.")
                if revision.memory_key != identity.memory_key:
                    raise ValidationError(
                        f"revision_key {item.revision_key!r} does not belong to "
                        f"memory_key {identity.memory_key!r}."
                    )


def _identity_from_recall(result: RecallResult) -> MemoryIdentity:
    memory = result.memory
    if isinstance(memory, StoredEpisode):
        return MemoryIdentity(memory_kind=MemoryKind.EPISODE, memory_key=memory.memory_key)
    return MemoryIdentity(memory_kind=MemoryKind.SEMANTIC, memory_key=memory.memory_key)


def _normalize_goal_cue(
    goal: str | RetrievalCue | None,
    query_cue: RetrievalCue,
) -> RetrievalCue:
    if goal is None:
        return query_cue
    if isinstance(goal, RetrievalCue):
        return goal
    return RetrievalCue(text=goal)


def _normalise_cue(
    query: str | RetrievalCue,
    *,
    subject_id: str | None,
    retrieval_context: RetrievalContext | None = None,
) -> RetrievalCue:
    if isinstance(query, RetrievalCue):
        cue = query
        if subject_id is not None and cue.subject_id is None:
            cue = RetrievalCue(
                text=cue.text,
                subject_id=subject_id,
                entity_ids=cue.entity_ids,
                predicate=cue.predicate,
                object_value=cue.object_value,
                qualifiers=cue.qualifiers,
                retrieval_context=cue.retrieval_context,
            )
        if retrieval_context is not None and (
            cue.retrieval_context is None or cue.retrieval_context.is_empty()
        ):
            return replace(cue, retrieval_context=retrieval_context)
        return cue
    stripped = query.strip()
    if not stripped and not (subject_id and subject_id.strip()):
        raise ValidationError("Query must not be empty.")
    return RetrievalCue(
        text=stripped or None,
        subject_id=subject_id,
        retrieval_context=retrieval_context,
    )


def _effective_retrieval_context(cue: RetrievalCue) -> RetrievalContext | None:
    if cue.retrieval_context is None or cue.retrieval_context.is_empty():
        return None
    return cue.retrieval_context


def _with_inspection_retrieval_context(
    inspection: RecallInspectionResult,
    cue: RetrievalCue,
) -> RecallInspectionResult:
    retrieval_context = _effective_retrieval_context(cue)
    if retrieval_context is None:
        return inspection
    return replace(inspection, retrieval_context=retrieval_context)


def _context_match_for_result(
    *,
    context_matcher: ContextMatcher,
    retrieval_context: RetrievalContext,
    result: RecallResult,
) -> RecallResult:
    if result.diagnostics is None:
        return result
    if isinstance(result.memory, StoredEpisode):
        context_match = context_matcher.match(retrieval_context, result.memory.encoding_context)
    else:
        context_match = None
    return replace(
        result,
        diagnostics=replace(result.diagnostics, context_match=context_match),
    )


def _context_match_for_inspection_candidate(
    *,
    context_matcher: ContextMatcher,
    retrieval_context: RetrievalContext,
    candidate: RecallInspectionCandidate,
) -> RecallInspectionCandidate:
    if candidate.diagnostics is None:
        return candidate
    if isinstance(candidate.memory, StoredEpisode):
        context_match = context_matcher.match(
            retrieval_context,
            candidate.memory.encoding_context,
        )
    else:
        context_match = None
    return replace(
        candidate,
        diagnostics=replace(candidate.diagnostics, context_match=context_match),
    )


def _memory_key_from_result(result: RecallResult) -> str:
    memory = result.memory
    if isinstance(memory, StoredEpisode):
        return memory.memory_key
    if isinstance(memory, StoredSemanticMemory):
        return memory.memory_key
    raise ValidationError("Unsupported memory type for access recording.")


async def _filter_inactive_factual_semantics(
    memories: Sequence[StoredSemanticMemory],
    *,
    store: SemanticMemoryStore,
    tenant_id: str,
    subject_id: str | None,
    as_of: datetime,
) -> list[StoredSemanticMemory]:
    """Respect cognitive deactivation when the store projects factual revisions."""
    if not memories:
        return []
    groups = await asyncio.gather(
        store.list(tenant_id=tenant_id, subject_id=subject_id, include_inactive=True),
        store.list(
            tenant_id=tenant_id,
            subject_id=subject_id,
            include_inactive=True,
            status=SemanticMemoryStatus.SUPERSEDED,
        ),
        store.list(
            tenant_id=tenant_id,
            subject_id=subject_id,
            include_inactive=True,
            status=SemanticMemoryStatus.RETRACTED,
        ),
    )
    current = {memory.id: memory for group in groups for memory in group}
    inactive = {
        memory.id
        for memory in memories
        if memory.id in current and not current[memory.id].is_active
    }
    if not inactive:
        return list(memories)
    read_history = getattr(store, "historical_semantics", None)
    snapshots = (
        await read_history(tenant_id=tenant_id, memory_ids=inactive, as_of=as_of)
        if read_history is not None
        else {}
    )
    return [
        memory
        for memory in memories
        if memory.id not in inactive
        or (
            memory.id in snapshots
            and snapshots[memory.id].is_active
            and snapshots[memory.id].revision_key == memory.revision_key
        )
    ]


async def _restore_historical_revision_memories(
    memories: Sequence[StoredSemanticMemory],
    revisions: Sequence[StoredSemanticRevision],
    snapshot_keys: set[str],
    *,
    valid_at: datetime | None,
    store: SemanticMemoryStore,
    tenant_id: str,
    as_of: datetime,
) -> list[StoredSemanticMemory]:
    by_key = {revision.revision_key: revision for revision in revisions}
    read_history = getattr(store, "historical_semantics", None)
    snapshots = (
        await read_history(
            tenant_id=tenant_id,
            memory_ids={m.id for m in memories if m.revision_key in snapshot_keys},
            as_of=as_of,
        )
        if read_history is not None and valid_at is None
        else {}
    )
    result = []
    for memory in memories:
        if memory.revision_key not in snapshot_keys:
            result.append(memory)
            continue
        revision = by_key[memory.revision_key]
        if valid_at is not None and not revision_valid_at(revision, valid_at):
            continue
        snapshot = snapshots.get(memory.id)
        if (
            valid_at is None
            and snapshot is not None
            and snapshot.revision_key == revision.revision_key
        ):
            result.append(snapshot)
            continue
        restored = memory_from_revision_snapshot(memory, revision)
        if restored is not None:
            result.append(restored)
    return result


async def _historical_projection_revisions(
    revisions: Sequence[StoredSemanticRevision],
    *,
    store: SemanticMemoryStore,
    tenant_id: str,
    as_of: datetime,
) -> tuple[list[StoredSemanticRevision], set[str], set[str]]:
    """Use retained earlier revision state while keeping later transitions visible to projection."""
    read_history = getattr(store, "historical_revisions", None)
    keys = {r.revision_key for r in revisions if r.created_at <= as_of < r.updated_at}
    if not keys or read_history is None:
        return list(revisions), set(), keys
    snapshots = await read_history(tenant_id=tenant_id, revision_keys=keys, as_of=as_of)
    return (
        [snapshots.get(r.revision_key, r) for r in revisions],
        set(snapshots),
        keys - set(snapshots),
    )


async def _project_reinforced_semantics(
    memories: Sequence[StoredSemanticMemory],
    revisions: Sequence[StoredSemanticRevision],
    episode_by_id: Mapping[str, StoredEpisode],
    all_semantics: Sequence[StoredSemanticMemory],
    *,
    store: SemanticMemoryStore,
    episode_store: EpisodeStore,
    tenant_id: str,
    as_of: datetime,
    valid_at: datetime | None,
    unavailable_revision_keys: set[str],
) -> tuple[list[StoredSemanticMemory], dict[str, StoredSemanticMemory], dict[str, StoredEpisode]]:
    """Restore same-revision reinforcement only when all supporting state is known."""
    read_history = getattr(store, "historical_semantics", None)
    if read_history is None:
        return list(memories), {}, {}
    by_key: dict[str, list[StoredSemanticRevision]] = {}
    for revision in revisions:
        if revision.created_at <= as_of:
            by_key.setdefault(revision.memory_key, []).append(revision)
    eligible = {}
    for memory in memories:
        history = by_key.get(memory.memory_key, [])
        if (
            memory.first_supported_at <= as_of
            and (
                as_of < memory.last_supported_at
                or as_of < memory.updated_at
                or any(
                    item.episode_id in episode_by_id
                    and episode_by_id[item.episode_id].updated_at > as_of
                    for item in memory.derivations
                )
            )
            and memory.status in (SemanticMemoryStatus.ACTIVE, SemanticMemoryStatus.CONTESTED)
            and any(
                revision.revision_key == memory.revision_key
                and revision.snapshot.get("slot_key") == memory.slot_key
                for revision in history
            )
            and not any(
                revision.revision_key in unavailable_revision_keys
                and revision.created_at <= as_of
                and revision.snapshot.get("slot_key") == memory.slot_key
                for revision in revisions
            )
        ):
            eligible[memory.id] = memory
    if not eligible:
        return list(memories), {}, {}
    snapshots = await read_history(tenant_id=tenant_id, memory_ids=set(eligible), as_of=as_of)
    needs_history = {
        item.episode_id
        for snapshot in snapshots.values()
        for item in snapshot.derivations
        if item.episode_id in episode_by_id and episode_by_id[item.episode_id].updated_at > as_of
    }
    read_episodes = getattr(episode_store, "historical_episodes", None)
    prior_episodes = (
        await read_episodes(tenant_id=tenant_id, episode_ids=needs_history, as_of=as_of)
        if needs_history and read_episodes is not None
        else {}
    )
    restored = {}
    restored_episodes = {}
    for memory_id, snapshot in snapshots.items():
        current = eligible.get(memory_id)
        if (
            current is None
            or snapshot.revision_key != current.revision_key
            or not snapshot.is_active
            or snapshot.status not in (SemanticMemoryStatus.ACTIVE, SemanticMemoryStatus.CONTESTED)
        ):
            continue
        if snapshot.last_supported_at > as_of:
            continue
        if valid_at is not None and (
            (snapshot.valid_from is not None and valid_at < snapshot.valid_from)
            or (snapshot.valid_until is not None and valid_at >= snapshot.valid_until)
        ):
            continue
        support = []
        for item in snapshot.derivations:
            episode = prior_episodes.get(item.episode_id, episode_by_id.get(item.episode_id))
            if (
                episode is None
                or not episode.is_active
                or episode.ended_at > as_of
                or episode.updated_at > as_of
                or (
                    item.episode_id in prior_episodes
                    and any(
                        other.id != memory_id
                        and other.created_at <= as_of
                        and any(d.episode_id == item.episode_id for d in other.derivations)
                        and (other.id not in eligible or other.id not in snapshots)
                        for other in all_semantics
                    )
                )
            ):
                break
            support.append(episode)
        else:
            evidence = {
                (e.observation_id, e.observation_revision)
                for episode in support
                for e in episode.evidence
            }
            if any(
                (e.observation_id, e.observation_revision) not in evidence
                for e in snapshot.observation_evidence
            ):
                continue
            if valid_at is not None and current.updated_at > as_of:
                continue
            restored[memory_id] = current if valid_at is not None else snapshot
            restored_episodes.update({e.id: e for e in support if e.id in prior_episodes})
            continue
    # A shared episode is safe only if every previously known semantic that
    # references it has also passed the complete snapshot and support checks.
    # Repeat because removing one semantic can invalidate another shared group.
    while True:
        incomplete = {
            memory_id
            for memory_id, memory in restored.items()
            if any(
                item.episode_id in restored_episodes
                and any(
                    other.id != memory_id
                    and other.created_at <= as_of
                    and other.id not in restored
                    and any(d.episode_id == item.episode_id for d in other.derivations)
                    for other in all_semantics
                )
                for item in memory.derivations
            )
        }
        if not incomplete:
            break
        for memory_id in incomplete:
            del restored[memory_id]
    used_episodes = {d.episode_id for memory in restored.values() for d in memory.derivations}
    restored_episodes = {
        key: value for key, value in restored_episodes.items() if key in used_episodes
    }
    return [restored.get(memory.id, memory) for memory in memories], restored, restored_episodes


async def _project_mixed_time_episodes(
    episodes: Sequence[StoredEpisode],
    semantics: Sequence[StoredSemanticMemory],
    *,
    store: EpisodeStore,
    tenant_id: str,
    as_of: datetime,
) -> list[StoredEpisode]:
    """Restore unlinked mixed or inactive episodes from complete snapshots.

    Semantic provenance is not yet versioned, so episodes referenced by a
    semantic memory remain fail-closed until its history is also available.
    """
    read_history = getattr(store, "historical_episodes", None)
    if read_history is None:
        return [episode for episode in episodes if episode.is_active]
    linked = {item.episode_id for memory in semantics for item in memory.derivations}
    ids = {
        episode.id
        for episode in episodes
        if episode.id not in linked
        and episode.started_at <= as_of
        and (
            (episode.is_active and as_of < episode.ended_at)
            or (not episode.is_active and as_of < episode.updated_at)
        )
    }
    if not ids:
        return [episode for episode in episodes if episode.is_active]
    history = await read_history(tenant_id=tenant_id, episode_ids=ids, as_of=as_of)
    return [
        historical
        for episode in episodes
        if (historical := history.get(episode.id, episode)).is_active
    ]


def _historically_safe_candidates(
    candidates: Sequence[ActivationCandidate],
    episode_by_id: Mapping[str, StoredEpisode],
    *,
    as_of: datetime,
) -> list[ActivationCandidate]:
    """Omit memories whose current content includes evidence not yet known.

    Episode statements and semantic aggregate snapshots cannot in general be
    reconstructed from their current rows. Fail closed for mixed-time evidence.
    Use all loaded episodes to check support, even when valid_at excluded one,
    without changing the traces used to score the remaining candidates.
    """
    safe = []
    for candidate in candidates:
        if isinstance(candidate.memory, StoredSemanticMemory):
            traces = derive_semantic_cognitive_traces(candidate.memory, episode_by_id)
        else:
            traces = candidate.cognitive_traces
        if all(trace.referenced_at <= as_of for trace in (*traces, *candidate.cognitive_traces)):
            safe.append(candidate)
    return safe


def _evaluation_time(as_of: datetime | None) -> datetime:
    if as_of is not None:
        if as_of.tzinfo is None:
            raise ValidationError("as_of must be timezone-aware.")
        return as_of.astimezone(UTC)
    return datetime.now(UTC)


def _episode_visible_at(episode: StoredEpisode, valid_at: datetime) -> bool:
    """Return whether an episode had started by valid_at."""
    return episode.started_at.astimezone(UTC) <= valid_at.astimezone(UTC)
