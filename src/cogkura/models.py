"""Additional package data models."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from cogkura.exceptions import ValidationError

if TYPE_CHECKING:
    from cogkura.observations.encoding_context import RetrievalContext
    from cogkura.observations.models import ObservationRevisionIdentity

_DEFAULT_RELATIONSHIP_TYPE_WEIGHTS: Mapping[str, float] = MappingProxyType(
    {
        "alias_of": 1.0,
        "is_a": 0.8,
        "category": 0.8,
        "part_of": 0.7,
        "related_to": 0.4,
    }
)


class EpisodeWriteStatus(StrEnum):
    """Outcome of upserting a single episodic memory."""

    CREATED = "created"
    UPDATED = "updated"
    UNCHANGED = "unchanged"


@dataclass(frozen=True, slots=True)
class EntityRelationshipInput:
    """Application-supplied directed entity relationship."""

    source_entity_id: str
    relation_type: str
    target_entity_id: str
    provenance: str | None = None

    def __post_init__(self) -> None:
        if not self.source_entity_id.strip():
            raise ValidationError("source_entity_id must not be empty.")
        if not self.relation_type.strip():
            raise ValidationError("relation_type must not be empty.")
        if not self.target_entity_id.strip():
            raise ValidationError("target_entity_id must not be empty.")
        if self.source_entity_id == self.target_entity_id:
            raise ValidationError("source_entity_id and target_entity_id must differ.")
        if self.provenance is not None and not self.provenance.strip():
            raise ValidationError("provenance must not be empty when provided.")


@dataclass(frozen=True, slots=True)
class StoredEntityRelationship:
    """Persisted directed entity relationship."""

    relationship_id: str
    tenant_id: str
    source_entity_id: str
    relation_type: str
    target_entity_id: str
    provenance: str | None
    source_namespace: str | None
    source_record_id: str | None
    created_at: datetime

    def __post_init__(self) -> None:
        if not self.relationship_id.strip():
            raise ValidationError("relationship_id must not be empty.")
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.source_entity_id.strip():
            raise ValidationError("source_entity_id must not be empty.")
        if not self.relation_type.strip():
            raise ValidationError("relation_type must not be empty.")
        if not self.target_entity_id.strip():
            raise ValidationError("target_entity_id must not be empty.")
        if self.source_entity_id == self.target_entity_id:
            raise ValidationError("source_entity_id and target_entity_id must differ.")
        if self.provenance is not None and not self.provenance.strip():
            raise ValidationError("provenance must not be empty when provided.")
        if self.created_at.tzinfo is None:
            raise ValidationError("created_at must be timezone-aware.")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class RelationshipEdge:
    """One hop along a structured relationship association path."""

    relationship_id: str
    relation_type: str
    direction: str
    source_entity_id: str
    target_entity_id: str
    weight: float
    provenance: str | None = None

    def __post_init__(self) -> None:
        if not self.relationship_id.strip():
            raise ValidationError("relationship_id must not be empty.")
        if not self.relation_type.strip():
            raise ValidationError("relation_type must not be empty.")
        if self.direction not in {"forward", "reverse"}:
            raise ValidationError("direction must be 'forward' or 'reverse'.")
        if not self.source_entity_id.strip():
            raise ValidationError("source_entity_id must not be empty.")
        if not self.target_entity_id.strip():
            raise ValidationError("target_entity_id must not be empty.")
        if not math.isfinite(self.weight) or not 0.0 <= self.weight <= 1.0:
            raise ValidationError("weight must be between 0.0 and 1.0.")
        if self.provenance is not None and not self.provenance.strip():
            raise ValidationError("provenance must not be empty when provided.")


def _normalise_context_text_tuple(values: Sequence[str | None]) -> tuple[str, ...]:
    seen: set[str] = set()
    normalised: list[str] = []
    for value in values:
        if value is None:
            continue
        trimmed = value.strip()
        if not trimmed or trimmed in seen:
            continue
        seen.add(trimmed)
        normalised.append(trimmed)
    return tuple(sorted(normalised))


def _normalise_context_attribute_map(
    attributes: Mapping[str, Sequence[str | None]],
) -> MappingProxyType[str, tuple[str, ...]]:
    normalised: dict[str, tuple[str, ...]] = {}
    for key in sorted(attributes):
        value = attributes[key]
        if not isinstance(key, str):
            raise ValidationError("context attribute keys must be strings.")
        trimmed_key = key.strip()
        if not trimmed_key:
            raise ValidationError("context attribute keys must not be empty.")
        values = _normalise_context_text_tuple(value)
        if values:
            normalised[trimmed_key] = values
    return MappingProxyType(normalised)


def _context_tuple_field(payload: Mapping[str, Any], key: str) -> tuple[str, ...]:
    value = payload.get(key, ())
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        return tuple(str(item) for item in value)
    return ()


@dataclass(frozen=True, slots=True)
class MemoryContextSignature:
    """Deterministic union of contextual information encoded with an episode."""

    subject_ids: tuple[str, ...] = ()
    conversation_ids: tuple[str, ...] = ()
    thread_ids: tuple[str, ...] = ()
    session_ids: tuple[str, ...] = ()
    goals: tuple[str, ...] = ()
    activities: tuple[str, ...] = ()
    domains: tuple[str, ...] = ()
    locations: tuple[str, ...] = ()
    source_namespaces: tuple[str, ...] = ()
    source_types: tuple[str, ...] = ()
    entity_ids: tuple[str, ...] = ()
    concept_ids: tuple[str, ...] = ()
    """Reserved for future structured concept context; default encoder leaves empty."""
    temporal_contexts: tuple[str, ...] = ()
    attributes: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "subject_ids", _normalise_context_text_tuple(self.subject_ids))
        object.__setattr__(
            self, "conversation_ids", _normalise_context_text_tuple(self.conversation_ids)
        )
        object.__setattr__(self, "thread_ids", _normalise_context_text_tuple(self.thread_ids))
        object.__setattr__(self, "session_ids", _normalise_context_text_tuple(self.session_ids))
        object.__setattr__(self, "goals", _normalise_context_text_tuple(self.goals))
        object.__setattr__(self, "activities", _normalise_context_text_tuple(self.activities))
        object.__setattr__(self, "domains", _normalise_context_text_tuple(self.domains))
        object.__setattr__(self, "locations", _normalise_context_text_tuple(self.locations))
        object.__setattr__(
            self,
            "source_namespaces",
            _normalise_context_text_tuple(self.source_namespaces),
        )
        object.__setattr__(self, "source_types", _normalise_context_text_tuple(self.source_types))
        object.__setattr__(self, "entity_ids", _normalise_context_text_tuple(self.entity_ids))
        object.__setattr__(self, "concept_ids", _normalise_context_text_tuple(self.concept_ids))
        object.__setattr__(
            self,
            "temporal_contexts",
            _normalise_context_text_tuple(self.temporal_contexts),
        )
        object.__setattr__(
            self,
            "attributes",
            _normalise_context_attribute_map(self.attributes),
        )

    def is_empty(self) -> bool:
        """Return True when no contextual dimensions are populated."""
        return self.to_canonical_dict() == MemoryContextSignature().to_canonical_dict()

    def to_canonical_dict(self) -> dict[str, Any]:
        """Return a deterministic JSON-serialisable representation."""
        return {
            "subject_ids": list(self.subject_ids),
            "conversation_ids": list(self.conversation_ids),
            "thread_ids": list(self.thread_ids),
            "session_ids": list(self.session_ids),
            "goals": list(self.goals),
            "activities": list(self.activities),
            "domains": list(self.domains),
            "locations": list(self.locations),
            "source_namespaces": list(self.source_namespaces),
            "source_types": list(self.source_types),
            "entity_ids": list(self.entity_ids),
            "concept_ids": list(self.concept_ids),
            "temporal_contexts": list(self.temporal_contexts),
            "attributes": {key: list(values) for key, values in sorted(self.attributes.items())},
        }

    @classmethod
    def from_canonical_dict(cls, payload: Mapping[str, Any] | None) -> MemoryContextSignature:
        """Hydrate from persisted JSON; missing payload yields empty signature."""
        if not payload:
            return cls()
        raw_attributes = payload.get("attributes", {})
        attributes: dict[str, tuple[str, ...]] = {}
        if isinstance(raw_attributes, Mapping):
            for key, value in raw_attributes.items():
                if not isinstance(key, str):
                    continue
                if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
                    attributes[key] = tuple(str(item) for item in value)
        return cls(
            subject_ids=_context_tuple_field(payload, "subject_ids"),
            conversation_ids=_context_tuple_field(payload, "conversation_ids"),
            thread_ids=_context_tuple_field(payload, "thread_ids"),
            session_ids=_context_tuple_field(payload, "session_ids"),
            goals=_context_tuple_field(payload, "goals"),
            activities=_context_tuple_field(payload, "activities"),
            domains=_context_tuple_field(payload, "domains"),
            locations=_context_tuple_field(payload, "locations"),
            source_namespaces=_context_tuple_field(payload, "source_namespaces"),
            source_types=_context_tuple_field(payload, "source_types"),
            entity_ids=_context_tuple_field(payload, "entity_ids"),
            concept_ids=_context_tuple_field(payload, "concept_ids"),
            temporal_contexts=_context_tuple_field(payload, "temporal_contexts"),
            attributes=attributes,
        )


def memory_context_signatures_equal(
    left: MemoryContextSignature | None,
    right: MemoryContextSignature | None,
) -> bool:
    left_signature = left if left is not None else MemoryContextSignature()
    right_signature = right if right is not None else MemoryContextSignature()
    return left_signature.to_canonical_dict() == right_signature.to_canonical_dict()


def merge_context_attribute_maps(
    left: Mapping[str, Sequence[str | None]],
    right: Mapping[str, Sequence[str | None]],
) -> MappingProxyType[str, tuple[str, ...]]:
    merged: dict[str, list[str | None]] = {}
    for source in (left, right):
        for key, values in source.items():
            merged.setdefault(key, []).extend(values)
    return _normalise_context_attribute_map(merged)


@dataclass(frozen=True, slots=True)
class EpisodeEntity:
    """An entity linked to an episodic memory."""

    entity_id: str
    role: str

    def __post_init__(self) -> None:
        if not self.entity_id.strip():
            raise ValidationError("entity_id must not be empty.")
        if not self.role.strip():
            raise ValidationError("entity role must not be empty.")


@dataclass(frozen=True, slots=True)
class EpisodeEvidenceInput:
    """Evidence linking an episode to a source observation revision."""

    observation_id: str
    observation_revision: int
    sequence_number: int
    contribution_score: float = 1.0

    def __post_init__(self) -> None:
        if not self.observation_id.strip():
            raise ValidationError("observation_id must not be empty.")
        if self.observation_revision <= 0:
            raise ValidationError("observation_revision must be greater than zero.")
        if self.sequence_number < 0:
            raise ValidationError("sequence_number must not be negative.")
        if not math.isfinite(self.contribution_score):
            raise ValidationError("contribution_score must be finite.")
        if not 0.0 <= self.contribution_score <= 1.0:
            raise ValidationError("contribution_score must be between 0.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class EpisodeInput:
    """Candidate episodic memory ready for persistence."""

    tenant_id: str
    subject_id: str | None
    memory_key: str
    statement: str
    started_at: datetime
    ended_at: datetime
    confidence: float
    importance: float
    evidence: tuple[EpisodeEvidenceInput, ...]
    entities: tuple[EpisodeEntity, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    encoding_context: MemoryContextSignature = field(default_factory=MemoryContextSignature)

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        if not self.statement.strip():
            raise ValidationError("statement must not be empty.")
        if self.started_at.tzinfo is None:
            raise ValidationError("started_at must be timezone-aware.")
        if self.ended_at.tzinfo is None:
            raise ValidationError("ended_at must be timezone-aware.")
        started = self.started_at.astimezone(UTC)
        ended = self.ended_at.astimezone(UTC)
        object.__setattr__(self, "started_at", started)
        object.__setattr__(self, "ended_at", ended)
        if ended < started:
            raise ValidationError("ended_at must not be before started_at.")
        if not math.isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0:
            raise ValidationError("confidence must be between 0.0 and 1.0.")
        if not math.isfinite(self.importance) or not 0.0 <= self.importance <= 1.0:
            raise ValidationError("importance must be between 0.0 and 1.0.")
        if not self.evidence:
            raise ValidationError("evidence must contain at least one item.")
        observation_ids = {item.observation_id for item in self.evidence}
        if len(observation_ids) != len(self.evidence):
            raise ValidationError("evidence observation IDs must be unique.")
        sequence_numbers = {item.sequence_number for item in self.evidence}
        if len(sequence_numbers) != len(self.evidence):
            raise ValidationError("evidence sequence numbers must be unique.")
        metadata_dict = dict(self.metadata)
        object.__setattr__(self, "metadata", MappingProxyType(metadata_dict))


@dataclass(frozen=True, slots=True)
class StoredEpisode:
    """Persisted episodic memory with evidence and entity links."""

    id: str
    tenant_id: str
    subject_id: str | None
    memory_key: str
    statement: str
    started_at: datetime
    ended_at: datetime
    confidence: float
    importance: float
    is_active: bool
    evidence: tuple[EpisodeEvidenceInput, ...]
    entities: tuple[EpisodeEntity, ...]
    metadata: Mapping[str, Any]
    created_at: datetime
    updated_at: datetime
    encoding_context: MemoryContextSignature = field(default_factory=MemoryContextSignature)


@dataclass(frozen=True, slots=True)
class EpisodeEncodingResult:
    """Aggregated outcome of encoding episodes from observations."""

    observations: int = 0
    candidates: int = 0
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    deactivated: int = 0

    def record(self, status: EpisodeWriteStatus) -> EpisodeEncodingResult:
        """Return a new result with one upsert counter incremented."""
        return EpisodeEncodingResult(
            observations=self.observations,
            candidates=self.candidates,
            created=self.created + (1 if status is EpisodeWriteStatus.CREATED else 0),
            updated=self.updated + (1 if status is EpisodeWriteStatus.UPDATED else 0),
            unchanged=self.unchanged + (1 if status is EpisodeWriteStatus.UNCHANGED else 0),
            deactivated=self.deactivated,
        )


class SemanticPolarity(StrEnum):
    """Whether a semantic claim affirms or denies a proposition."""

    AFFIRM = "affirm"
    DENY = "deny"


class SemanticCardinality(StrEnum):
    """Whether a slot allows one or many object values."""

    ONE = "one"
    MANY = "many"


class SemanticAuthorityBasis(StrEnum):
    """Application-declared reason a single fact may bypass recurrence."""

    APPLICATION_ASSERTED = "application_asserted"


class SemanticPromotionBasis(StrEnum):
    """Why a semantic claim was admitted to consolidation."""

    RECURRENCE = "recurrence"
    EXPLICIT_SOURCE_AUTHORITY = "explicit_source_authority"


@dataclass(frozen=True, slots=True)
class SemanticFactAuthority:
    """Explicit authority declaration bound to one semantic fact."""

    basis: SemanticAuthorityBasis


@dataclass(frozen=True, slots=True)
class SemanticPromotion:
    """Persisted explanation of the route that first admitted a semantic claim."""

    basis: SemanticPromotionBasis
    observation_id: str | None = None
    observation_revision: int | None = None
    claim_key: str | None = None
    support_count: int | None = None

    def __post_init__(self) -> None:
        if self.observation_id is not None and not self.observation_id.strip():
            raise ValidationError("observation_id must not be empty when provided.")
        if self.observation_revision is not None and self.observation_revision <= 0:
            raise ValidationError("observation_revision must be greater than zero.")
        if self.claim_key is not None and not self.claim_key.strip():
            raise ValidationError("claim_key must not be empty when provided.")
        if self.support_count is not None and self.support_count < 0:
            raise ValidationError("support_count must not be negative.")
        if self.basis is SemanticPromotionBasis.EXPLICIT_SOURCE_AUTHORITY and (
            self.observation_id is None
            or self.observation_revision is None
            or self.claim_key is None
            or self.support_count is None
        ):
            raise ValidationError(
                "Explicit source authority promotion requires the asserting observation revision."
            )


def semantic_promotion_from_metadata(metadata: Mapping[str, Any]) -> SemanticPromotion | None:
    """Read a promotion record from semantic memory metadata.

    Malformed records fail closed and return ``None``. Authority evidence stays
    distinct from source identity.
    """
    semantic = metadata.get("semantic")
    if not isinstance(semantic, Mapping):
        return None
    raw = semantic.get("promotion")
    if not isinstance(raw, Mapping):
        return None
    basis_raw = raw.get("basis")
    if not isinstance(basis_raw, str):
        return None
    try:
        basis = SemanticPromotionBasis(basis_raw)
    except ValueError:
        return None
    observation_id = raw.get("observation_id")
    observation_revision = raw.get("observation_revision")
    claim_key = raw.get("claim_key")
    support_count = raw.get("support_count")
    try:
        return SemanticPromotion(
            basis=basis,
            observation_id=observation_id if isinstance(observation_id, str) else None,
            observation_revision=(
                observation_revision
                if isinstance(observation_revision, int)
                and not isinstance(observation_revision, bool)
                else None
            ),
            claim_key=claim_key if isinstance(claim_key, str) else None,
            support_count=(
                support_count
                if isinstance(support_count, int) and not isinstance(support_count, bool)
                else None
            ),
        )
    except ValidationError:
        return None


class SemanticMemoryStatus(StrEnum):
    """Lifecycle status of a semantic memory."""

    ACTIVE = "active"
    CONTESTED = "contested"
    SUPERSEDED = "superseded"
    RETRACTED = "retracted"


def semantic_status_answers_currently(status: SemanticMemoryStatus) -> bool:
    """Return whether a semantic status may be a current answer."""
    return status not in (
        SemanticMemoryStatus.SUPERSEDED,
        SemanticMemoryStatus.RETRACTED,
    )


class SemanticDerivationRelation(StrEnum):
    """How an episode relates to a semantic memory."""

    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"


class SemanticUpdateRelation(StrEnum):
    """How new semantic evidence relates to existing revision state."""

    REINFORCES = "reinforces"
    COEXISTS = "coexists"
    SUPERSEDES = "supersedes"
    CONFLICTS = "conflicts"
    RETRACTS = "retracts"


@dataclass(frozen=True, slots=True)
class SemanticCorrectionConfig:
    """Opt-in explicit replacement and withdrawal of semantic revisions."""

    enabled: bool = False


class SemanticWriteStatus(StrEnum):
    """Outcome of upserting a single semantic memory."""

    CREATED = "created"
    UPDATED = "updated"
    UNCHANGED = "unchanged"


def _validate_qualifiers(qualifiers: Mapping[str, Any]) -> None:
    for key in qualifiers:
        if not str(key).strip():
            raise ValidationError("qualifier keys must not be empty.")


def _validate_temporal_validity(
    *,
    valid_from: datetime | None,
    valid_until: datetime | None,
) -> tuple[datetime | None, datetime | None]:
    normalized_from = None
    normalized_until = None
    if valid_from is not None:
        if valid_from.tzinfo is None:
            raise ValidationError("valid_from must be timezone-aware.")
        normalized_from = valid_from.astimezone(UTC)
    if valid_until is not None:
        if valid_until.tzinfo is None:
            raise ValidationError("valid_until must be timezone-aware.")
        normalized_until = valid_until.astimezone(UTC)
    if normalized_from is not None and normalized_until is not None:
        if normalized_until <= normalized_from:
            raise ValidationError("valid_until must be after valid_from.")
    return normalized_from, normalized_until


@dataclass(frozen=True, slots=True)
class SemanticFactCandidate:
    """Atomic proposition extracted from one episode."""

    tenant_id: str
    source_episode_id: str
    subject_entity_id: str | None
    predicate: str
    object_value: str
    object_entity_id: str | None
    polarity: SemanticPolarity
    cardinality: SemanticCardinality
    confidence: float
    observed_at: datetime
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    qualifiers: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    source_observation_id: str | None = None
    source_observation_revision: int | None = None
    authority: SemanticFactAuthority | None = None

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.source_episode_id.strip():
            raise ValidationError("source_episode_id must not be empty.")
        if self.source_observation_id is not None and not self.source_observation_id.strip():
            raise ValidationError("source_observation_id must not be empty when provided.")
        if self.source_observation_revision is not None and self.source_observation_revision <= 0:
            raise ValidationError("source_observation_revision must be greater than zero.")
        if self.authority is not None and (
            self.source_observation_id is None or self.source_observation_revision is None
        ):
            raise ValidationError("Authoritative facts require a source observation revision.")
        if not self.predicate.strip():
            raise ValidationError("predicate must not be empty.")
        if not self.object_value.strip():
            raise ValidationError("object_value must not be empty.")
        if not math.isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0:
            raise ValidationError("confidence must be between 0.0 and 1.0.")
        if self.observed_at.tzinfo is None:
            raise ValidationError("observed_at must be timezone-aware.")
        object.__setattr__(self, "observed_at", self.observed_at.astimezone(UTC))
        normalized_from, normalized_until = _validate_temporal_validity(
            valid_from=self.valid_from,
            valid_until=self.valid_until,
        )
        object.__setattr__(self, "valid_from", normalized_from)
        object.__setattr__(self, "valid_until", normalized_until)
        _validate_qualifiers(self.qualifiers)
        object.__setattr__(self, "qualifiers", MappingProxyType(dict(self.qualifiers)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True, slots=True)
class SemanticDerivationInput:
    """Episode-level support or contradiction link for a semantic memory."""

    episode_id: str
    relation: SemanticDerivationRelation
    contribution_score: float

    def __post_init__(self) -> None:
        if not self.episode_id.strip():
            raise ValidationError("episode_id must not be empty.")
        if not math.isfinite(self.contribution_score):
            raise ValidationError("contribution_score must be finite.")
        if not 0.0 <= self.contribution_score <= 1.0:
            raise ValidationError("contribution_score must be between 0.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class SemanticRevisionCandidate:
    """Revision-aware semantic candidate produced by consolidation."""

    tenant_id: str
    memory_key: str
    slot_key: str
    revision_key: str
    statement: str
    subject_id: str | None
    subject_entity_id: str | None
    predicate: str
    object_value: str
    object_entity_id: str | None
    polarity: SemanticPolarity
    cardinality: SemanticCardinality
    qualifiers: Mapping[str, Any]
    valid_from: datetime | None
    valid_until: datetime | None
    support_count: int
    first_supported_at: datetime
    last_supported_at: datetime
    support_confidence: float
    importance: float
    derivations: tuple[SemanticDerivationInput, ...]
    observation_evidence: tuple[EpisodeEvidenceInput, ...]
    entities: tuple[EpisodeEntity, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        if not self.slot_key.strip():
            raise ValidationError("slot_key must not be empty.")
        if not self.revision_key.strip():
            raise ValidationError("revision_key must not be empty.")
        if not self.statement.strip():
            raise ValidationError("statement must not be empty.")
        if self.support_count < 0:
            raise ValidationError("support_count must not be negative.")
        normalized_from, normalized_until = _validate_temporal_validity(
            valid_from=self.valid_from,
            valid_until=self.valid_until,
        )
        object.__setattr__(self, "valid_from", normalized_from)
        object.__setattr__(self, "valid_until", normalized_until)
        for label, ts in (
            ("first_supported_at", self.first_supported_at),
            ("last_supported_at", self.last_supported_at),
        ):
            if ts.tzinfo is None:
                raise ValidationError(f"{label} must be timezone-aware.")
        first = self.first_supported_at.astimezone(UTC)
        last = self.last_supported_at.astimezone(UTC)
        object.__setattr__(self, "first_supported_at", first)
        object.__setattr__(self, "last_supported_at", last)
        if last < first:
            raise ValidationError("last_supported_at must not be before first_supported_at.")
        if not math.isfinite(self.support_confidence) or not 0.0 <= self.support_confidence <= 1.0:
            raise ValidationError("support_confidence must be between 0.0 and 1.0.")
        if not math.isfinite(self.importance) or not 0.0 <= self.importance <= 1.0:
            raise ValidationError("importance must be between 0.0 and 1.0.")
        _validate_qualifiers(self.qualifiers)
        object.__setattr__(self, "qualifiers", MappingProxyType(dict(self.qualifiers)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True, slots=True)
class SemanticRevisionInput:
    """Desired semantic revision state from reconciliation."""

    tenant_id: str
    memory_key: str
    revision_key: str
    revision_number: int
    status: SemanticMemoryStatus
    valid_from: datetime | None
    valid_until: datetime | None
    confidence: float
    importance: float
    support_count: int
    contradiction_count: int
    first_supported_at: datetime
    last_supported_at: datetime
    derivations: tuple[SemanticDerivationInput, ...]
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    snapshot: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        if not self.revision_key.strip():
            raise ValidationError("revision_key must not be empty.")
        if self.revision_number <= 0:
            raise ValidationError("revision_number must be greater than zero.")
        object.__setattr__(self, "snapshot", MappingProxyType(dict(self.snapshot)))
        normalized_from, normalized_until = _validate_temporal_validity(
            valid_from=self.valid_from,
            valid_until=self.valid_until,
        )
        object.__setattr__(self, "valid_from", normalized_from)
        object.__setattr__(self, "valid_until", normalized_until)
        for label, value in (
            ("confidence", self.confidence),
            ("importance", self.importance),
        ):
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be between 0.0 and 1.0.")
        if self.support_count < 0 or self.contradiction_count < 0:
            raise ValidationError("support and contradiction counts must not be negative.")
        for label, ts in (
            ("first_supported_at", self.first_supported_at),
            ("last_supported_at", self.last_supported_at),
        ):
            if ts.tzinfo is None:
                raise ValidationError(f"{label} must be timezone-aware.")
        object.__setattr__(self, "first_supported_at", self.first_supported_at.astimezone(UTC))
        object.__setattr__(self, "last_supported_at", self.last_supported_at.astimezone(UTC))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True, slots=True)
class StoredSemanticRevision:
    """Persisted semantic revision with temporal validity."""

    revision_key: str
    memory_key: str
    tenant_id: str
    revision_number: int
    status: SemanticMemoryStatus
    valid_from: datetime | None
    valid_until: datetime | None
    confidence: float
    importance: float
    support_count: int
    contradiction_count: int
    first_supported_at: datetime
    last_supported_at: datetime
    derivations: tuple[SemanticDerivationInput, ...]
    created_at: datetime
    updated_at: datetime
    snapshot: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not self.revision_key.strip():
            raise ValidationError("revision_key must not be empty.")
        object.__setattr__(self, "snapshot", MappingProxyType(dict(self.snapshot)))
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if self.revision_number <= 0:
            raise ValidationError("revision_number must be greater than zero.")
        normalized_from, normalized_until = _validate_temporal_validity(
            valid_from=self.valid_from,
            valid_until=self.valid_until,
        )
        object.__setattr__(self, "valid_from", normalized_from)
        object.__setattr__(self, "valid_until", normalized_until)
        for label, value in (
            ("confidence", self.confidence),
            ("importance", self.importance),
        ):
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be between 0.0 and 1.0.")
        if self.support_count < 0 or self.contradiction_count < 0:
            raise ValidationError("support and contradiction counts must not be negative.")
        for label, ts in (
            ("first_supported_at", self.first_supported_at),
            ("last_supported_at", self.last_supported_at),
            ("created_at", self.created_at),
            ("updated_at", self.updated_at),
        ):
            if ts.tzinfo is None:
                raise ValidationError(f"{label} must be timezone-aware.")
            object.__setattr__(self, label, ts.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class SemanticRevisionRelation:
    """Persisted relationship between semantic revisions."""

    tenant_id: str
    left_revision_key: str
    right_revision_key: str
    relation: SemanticUpdateRelation
    effective_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.left_revision_key.strip() or not self.right_revision_key.strip():
            raise ValidationError("revision relation keys must not be empty.")
        if self.relation not in (
            SemanticUpdateRelation.SUPERSEDES,
            SemanticUpdateRelation.CONFLICTS,
            SemanticUpdateRelation.RETRACTS,
        ):
            raise ValidationError(
                "Only SUPERSEDES, CONFLICTS, and RETRACTS relations are persisted."
            )
        if self.effective_at is not None:
            if self.effective_at.tzinfo is None:
                raise ValidationError("effective_at must be timezone-aware.")
            object.__setattr__(self, "effective_at", self.effective_at.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class SemanticReconciliationPlan:
    """Desired semantic state after reconciliation."""

    current_memories: tuple[SemanticMemoryInput, ...]
    revisions: tuple[SemanticRevisionInput, ...]
    relations: tuple[SemanticRevisionRelation, ...]
    reinforced_count: int = 0
    coexist_count: int = 0
    conflict_count: int = 0
    superseded_count: int = 0
    revisions_created: int = 0
    revisions_updated: int = 0


@dataclass(frozen=True, slots=True)
class SemanticReconciliationWriteResult:
    """Outcome of applying a reconciliation plan."""

    created: int = 0
    updated: int = 0
    unchanged: int = 0
    revisions_created: int = 0
    revisions_updated: int = 0
    relations_written: int = 0


@dataclass(frozen=True, slots=True)
class SemanticMemoryInput:
    """Candidate semantic memory ready for persistence."""

    tenant_id: str
    subject_id: str | None
    memory_key: str
    slot_key: str
    revision_key: str
    revision_number: int
    statement: str
    subject_entity_id: str | None
    predicate: str
    object_value: str
    object_entity_id: str | None
    polarity: SemanticPolarity
    cardinality: SemanticCardinality
    qualifiers: Mapping[str, Any]
    confidence: float
    importance: float
    status: SemanticMemoryStatus
    support_count: int
    contradiction_count: int
    first_supported_at: datetime
    last_supported_at: datetime
    derivations: tuple[SemanticDerivationInput, ...]
    observation_evidence: tuple[EpisodeEvidenceInput, ...]
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    entities: tuple[EpisodeEntity, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        if not self.slot_key.strip():
            raise ValidationError("slot_key must not be empty.")
        if not self.revision_key.strip():
            raise ValidationError("revision_key must not be empty.")
        if self.revision_number <= 0:
            raise ValidationError("revision_number must be greater than zero.")
        if not self.statement.strip():
            raise ValidationError("statement must not be empty.")
        if not self.predicate.strip():
            raise ValidationError("predicate must not be empty.")
        if not self.object_value.strip():
            raise ValidationError("object_value must not be empty.")
        if not math.isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0:
            raise ValidationError("confidence must be between 0.0 and 1.0.")
        if not math.isfinite(self.importance) or not 0.0 <= self.importance <= 1.0:
            raise ValidationError("importance must be between 0.0 and 1.0.")
        if self.support_count < 0:
            raise ValidationError("support_count must not be negative.")
        if self.contradiction_count < 0:
            raise ValidationError("contradiction_count must not be negative.")
        normalized_from, normalized_until = _validate_temporal_validity(
            valid_from=self.valid_from,
            valid_until=self.valid_until,
        )
        object.__setattr__(self, "valid_from", normalized_from)
        object.__setattr__(self, "valid_until", normalized_until)
        for label, ts in (
            ("first_supported_at", self.first_supported_at),
            ("last_supported_at", self.last_supported_at),
        ):
            if ts.tzinfo is None:
                raise ValidationError(f"{label} must be timezone-aware.")
        first = self.first_supported_at.astimezone(UTC)
        last = self.last_supported_at.astimezone(UTC)
        object.__setattr__(self, "first_supported_at", first)
        object.__setattr__(self, "last_supported_at", last)
        if last < first:
            raise ValidationError("last_supported_at must not be before first_supported_at.")
        _validate_qualifiers(self.qualifiers)
        object.__setattr__(self, "qualifiers", MappingProxyType(dict(self.qualifiers)))
        derivation_keys = {(d.episode_id, d.relation) for d in self.derivations}
        if len(derivation_keys) != len(self.derivations):
            raise ValidationError("derivation episode/relation pairs must be unique.")
        evidence_keys = {
            (e.observation_id, e.observation_revision) for e in self.observation_evidence
        }
        if len(evidence_keys) != len(self.observation_evidence):
            raise ValidationError("observation evidence revision pairs must be unique.")
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True, slots=True)
class StoredSemanticMemory:
    """Persisted semantic memory with derivations and evidence."""

    id: str
    tenant_id: str
    subject_id: str | None
    memory_key: str
    slot_key: str
    revision_key: str
    revision_number: int
    statement: str
    subject_entity_id: str | None
    predicate: str
    object_value: str
    object_entity_id: str | None
    polarity: SemanticPolarity
    cardinality: SemanticCardinality
    qualifiers: Mapping[str, Any]
    confidence: float
    importance: float
    status: SemanticMemoryStatus
    support_count: int
    contradiction_count: int
    first_supported_at: datetime
    last_supported_at: datetime
    valid_from: datetime | None
    valid_until: datetime | None
    is_active: bool
    derivations: tuple[SemanticDerivationInput, ...]
    observation_evidence: tuple[EpisodeEvidenceInput, ...]
    entities: tuple[EpisodeEntity, ...]
    metadata: Mapping[str, Any]
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class SemanticExtractionResult:
    """Outcome of extracting semantic fact candidates from episodes."""

    candidates: tuple[SemanticFactCandidate, ...]
    failed: int = 0
    authority_invalid: int = 0


@dataclass(frozen=True, slots=True)
class SemanticConsolidationResult:
    """Aggregated outcome of semantic consolidation."""

    episodes: int = 0
    extracted_candidates: int = 0
    extracted_failures: int = 0
    canonical_claims: int = 0
    promoted: int = 0
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    contested: int = 0
    deactivated: int = 0
    reinforced: int = 0
    coexisting: int = 0
    conflicts: int = 0
    superseded: int = 0
    revisions_created: int = 0
    revisions_updated: int = 0
    recurrence_promoted: int = 0
    authority_promoted: int = 0
    authority_deferred_conflict: int = 0
    authority_invalid: int = 0
    authoritative_corrections_applied: int = 0
    authoritative_withdrawals_applied: int = 0
    corrections_deferred: int = 0
    corrections_invalid: int = 0
    decisions: SemanticDecisionReport | None = None

    def record(
        self,
        write_status: SemanticWriteStatus,
        memory_status: SemanticMemoryStatus,
    ) -> SemanticConsolidationResult:
        """Return a new result with upsert and status counters incremented."""
        return SemanticConsolidationResult(
            episodes=self.episodes,
            extracted_candidates=self.extracted_candidates,
            extracted_failures=self.extracted_failures,
            canonical_claims=self.canonical_claims,
            promoted=self.promoted + 1,
            created=self.created + (1 if write_status is SemanticWriteStatus.CREATED else 0),
            updated=self.updated + (1 if write_status is SemanticWriteStatus.UPDATED else 0),
            unchanged=self.unchanged + (1 if write_status is SemanticWriteStatus.UNCHANGED else 0),
            contested=self.contested
            + (1 if memory_status is SemanticMemoryStatus.CONTESTED else 0),
            deactivated=self.deactivated,
            reinforced=self.reinforced,
            coexisting=self.coexisting,
            conflicts=self.conflicts,
            superseded=self.superseded,
            revisions_created=self.revisions_created,
            revisions_updated=self.revisions_updated,
            recurrence_promoted=self.recurrence_promoted,
            authority_promoted=self.authority_promoted,
            authority_deferred_conflict=self.authority_deferred_conflict,
            authority_invalid=self.authority_invalid,
            authoritative_corrections_applied=self.authoritative_corrections_applied,
            authoritative_withdrawals_applied=self.authoritative_withdrawals_applied,
            corrections_deferred=self.corrections_deferred,
            corrections_invalid=self.corrections_invalid,
            decisions=self.decisions,
        )

    def with_reconciliation(
        self,
        *,
        reinforced: int,
        coexisting: int,
        conflicts: int,
        superseded: int,
        revisions_created: int,
        revisions_updated: int,
    ) -> SemanticConsolidationResult:
        return SemanticConsolidationResult(
            episodes=self.episodes,
            extracted_candidates=self.extracted_candidates,
            extracted_failures=self.extracted_failures,
            canonical_claims=self.canonical_claims,
            promoted=self.promoted,
            created=self.created,
            updated=self.updated,
            unchanged=self.unchanged,
            contested=self.contested,
            deactivated=self.deactivated,
            reinforced=reinforced,
            coexisting=coexisting,
            conflicts=conflicts,
            superseded=superseded,
            revisions_created=revisions_created,
            revisions_updated=revisions_updated,
            recurrence_promoted=self.recurrence_promoted,
            authority_promoted=self.authority_promoted,
            authority_deferred_conflict=self.authority_deferred_conflict,
            authority_invalid=self.authority_invalid,
            authoritative_corrections_applied=self.authoritative_corrections_applied,
            authoritative_withdrawals_applied=self.authoritative_withdrawals_applied,
            corrections_deferred=self.corrections_deferred,
            corrections_invalid=self.corrections_invalid,
            decisions=self.decisions,
        )


class MemoryKind(StrEnum):
    """Kind of durable memory returned by declarative recall."""

    EPISODE = "episode"
    SEMANTIC = "semantic"


class ActivationReferenceKind(StrEnum):
    """How a memory access reference was produced."""

    RETRIEVED = "retrieved"
    REHEARSED = "rehearsed"


class CognitiveTraceOrigin(StrEnum):
    """How a cognitive activation trace was produced."""

    ENCODED = "encoded"
    SUPPORTED = "supported"
    RECORDED_ACCESS = "recorded_access"
    LEARNING_REINFORCEMENT = "learning_reinforcement"
    AGGREGATE_SUPPORT_FALLBACK = "aggregate_support_fallback"


@dataclass(frozen=True, slots=True)
class CognitiveReferenceTrace:
    """Derived or persisted cognitive evidence trace for activation."""

    origin: CognitiveTraceOrigin
    referenced_at: datetime
    weight: int = 1
    episode_id: str | None = None
    revision_key: str | None = None

    def __post_init__(self) -> None:
        if self.referenced_at.tzinfo is None:
            raise ValidationError("referenced_at must be timezone-aware.")
        object.__setattr__(self, "referenced_at", self.referenced_at.astimezone(UTC))
        if self.weight <= 0:
            raise ValidationError("weight must be greater than zero.")
        if self.episode_id is not None and not self.episode_id.strip():
            raise ValidationError("episode_id must not be empty when provided.")
        if self.revision_key is not None and not self.revision_key.strip():
            raise ValidationError("revision_key must not be empty when provided.")

    def to_activation_trace(self) -> ActivationReferenceTrace:
        return ActivationReferenceTrace(referenced_at=self.referenced_at, weight=self.weight)


@dataclass(frozen=True, slots=True)
class MemoryIdentity:
    """Stable identifier for activation history lookup."""

    memory_kind: MemoryKind
    memory_key: str

    def __post_init__(self) -> None:
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")


class SourceEvidenceRelation(StrEnum):
    """Known relationship between a memory and one source observation."""

    DIRECT_EPISODIC_EVIDENCE = "direct_episodic_evidence"
    SEMANTIC_SUPPORT = "semantic_support"
    SEMANTIC_CONTRADICTION = "semantic_contradiction"


class SourceEvidenceResolutionStatus(StrEnum):
    """Outcome of resolving one historical observation reference."""

    RESOLVED = "resolved"
    REVISION_UNAVAILABLE = "revision_unavailable"
    SOURCE_UNAVAILABLE = "source_unavailable"
    SOURCE_REF_MISSING = "source_ref_missing"


class MemoryProvenanceRepresentation(StrEnum):
    """How a memory participated in a prepared context."""

    SELECTED_RENDERED = "selected_rendered"
    CHUNK_MEMBER_NOT_INDEPENDENTLY_RENDERED = "chunk_member_not_independently_rendered"


@dataclass(frozen=True, slots=True)
class SourceEvidence:
    """Safe, revision-aware attribution for one memory evidence reference.

    ``source_namespace`` and ``source_record_id`` are stable source identity.
    Revision-specific attributes are populated only when the exact referenced
    revision is available. No raw source content or arbitrary metadata is
    exposed by this model.
    """

    observation_id: str
    observation_revision: int
    source_namespace: str | None
    source_record_id: str | None
    source_version: str | None
    source_ref: str | None
    observed_at: datetime | None
    contribution_score: float
    relation: SourceEvidenceRelation | None
    resolution_status: SourceEvidenceResolutionStatus
    is_latest_known_revision: bool | None

    def __post_init__(self) -> None:
        if not self.observation_id.strip():
            raise ValidationError("observation_id must not be empty.")
        if self.observation_revision <= 0:
            raise ValidationError("observation_revision must be greater than zero.")
        if self.source_namespace is not None and not self.source_namespace.strip():
            raise ValidationError("source_namespace must not be empty when provided.")
        if self.source_record_id is not None and not self.source_record_id.strip():
            raise ValidationError("source_record_id must not be empty when provided.")
        if self.source_ref is not None and not self.source_ref.strip():
            raise ValidationError("source_ref must not be empty when provided.")
        if self.observed_at is not None:
            if self.observed_at.tzinfo is None:
                raise ValidationError("observed_at must be timezone-aware when provided.")
            object.__setattr__(self, "observed_at", self.observed_at.astimezone(UTC))
        if not math.isfinite(self.contribution_score):
            raise ValidationError("contribution_score must be finite.")
        if not 0.0 <= self.contribution_score <= 1.0:
            raise ValidationError("contribution_score must be between 0.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class MemoryProvenance:
    """Provenance diagnostics for one selected or chunk-member memory."""

    memory_identity: MemoryIdentity
    representation: MemoryProvenanceRepresentation
    sources: tuple[SourceEvidence, ...]
    referenced_evidence_count: int
    resolved_evidence_count: int
    distinct_source_count: int
    is_complete: bool
    is_truncated: bool
    warnings: tuple[str, ...]
    promotion: SemanticPromotion | None = None

    def __post_init__(self) -> None:
        for label, count in (
            ("referenced_evidence_count", self.referenced_evidence_count),
            ("resolved_evidence_count", self.resolved_evidence_count),
            ("distinct_source_count", self.distinct_source_count),
        ):
            if count < 0:
                raise ValidationError(f"{label} must not be negative.")
        if self.resolved_evidence_count > self.referenced_evidence_count:
            raise ValidationError(
                "resolved_evidence_count cannot exceed referenced_evidence_count."
            )


@dataclass(frozen=True, slots=True)
class ContextProvenance:
    """Bounded source-provenance report for a prepared ``MemoryContext``."""

    items: tuple[MemoryProvenance, ...]
    source_count: int
    unresolved_evidence_count: int
    is_complete: bool
    is_truncated: bool
    warnings: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.source_count < 0:
            raise ValidationError("source_count must not be negative.")
        if self.unresolved_evidence_count < 0:
            raise ValidationError("unresolved_evidence_count must not be negative.")


@dataclass(frozen=True, slots=True)
class MemoryReference:
    """Recorded access to a durable memory for base-level activation."""

    tenant_id: str
    memory_kind: MemoryKind
    memory_key: str
    reference_kind: ActivationReferenceKind
    referenced_at: datetime
    request_id: str | None = None
    weight: int = 1
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        if self.referenced_at.tzinfo is None:
            raise ValidationError("referenced_at must be timezone-aware.")
        if self.weight <= 0:
            raise ValidationError("weight must be greater than zero.")
        object.__setattr__(self, "referenced_at", self.referenced_at.astimezone(UTC))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def identity(self) -> MemoryIdentity:
        return MemoryIdentity(memory_kind=self.memory_kind, memory_key=self.memory_key)


@dataclass(frozen=True, slots=True)
class RetrievalCue:
    """Structured retrieval cue for declarative activation."""

    text: str | None = None
    subject_id: str | None = None
    entity_ids: tuple[str, ...] = ()
    predicate: str | None = None
    object_value: str | None = None
    qualifiers: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    retrieval_context: RetrievalContext | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "qualifiers", MappingProxyType(dict(self.qualifiers)))
        populated_retrieval_context = (
            self.retrieval_context is not None and not self.retrieval_context.is_empty()
        )
        if not any(
            (
                self.text and self.text.strip(),
                self.subject_id and self.subject_id.strip(),
                self.entity_ids,
                self.predicate and self.predicate.strip(),
                self.object_value and self.object_value.strip(),
                self.qualifiers,
                populated_retrieval_context,
            )
        ):
            raise ValidationError("Retrieval cue must contain at least one field.")


class ContextMatchState(StrEnum):
    """Per-dimension context comparison state."""

    MATCH = "match"
    PARTIAL_MATCH = "partial_match"
    MISMATCH = "mismatch"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True, slots=True)
class ContextDimensionMatch:
    """Diagnostic comparison for one contextual dimension."""

    dimension: str
    state: ContextMatchState
    score: float | None = None
    cue_values: tuple[str, ...] = ()
    memory_values: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.dimension.strip():
            raise ValidationError("dimension must not be empty.")
        if self.score is not None and not 0.0 <= self.score <= 1.0:
            raise ValidationError("score must be between 0.0 and 1.0 when provided.")


@dataclass(frozen=True, slots=True)
class ContextMatch:
    """Ephemeral comparison between retrieval context and encoded episodic context."""

    dimensions: tuple[ContextDimensionMatch, ...]
    attribute_dimensions: tuple[ContextDimensionMatch, ...] = ()
    score: float | None = None
    comparable_count: int = 0
    cue_dimension_count: int = 0
    cue_coverage: float = 0.0

    def __post_init__(self) -> None:
        if self.comparable_count < 0:
            raise ValidationError("comparable_count must not be negative.")
        if self.cue_dimension_count < 0:
            raise ValidationError("cue_dimension_count must not be negative.")
        if self.comparable_count > self.cue_dimension_count:
            raise ValidationError("comparable_count must not exceed cue_dimension_count.")
        if not 0.0 <= self.cue_coverage <= 1.0:
            raise ValidationError("cue_coverage must be between 0.0 and 1.0.")
        if self.score is not None and not 0.0 <= self.score <= 1.0:
            raise ValidationError("score must be between 0.0 and 1.0 when provided.")
        if self.comparable_count == 0 and self.score is not None:
            raise ValidationError("score must be None when comparable_count is zero.")
        if self.cue_dimension_count == 0 and self.cue_coverage != 0.0:
            raise ValidationError("cue_coverage must be 0.0 when cue_dimension_count is zero.")


class ContextReinstatementReason(StrEnum):
    """Why contextual reinstatement did or did not apply."""

    APPLIED = "applied"
    NO_RETRIEVAL_CONTEXT = "no_retrieval_context"
    NO_COMPARABLE_CONTEXT = "no_comparable_context"
    ZERO_MATCH = "zero_match"
    DISABLED = "disabled"
    NOT_EPISODIC = "not_episodic"


@dataclass(frozen=True, slots=True)
class ContextReinstatement:
    """Bounded reinstatement derived from context-match evidence."""

    match_score: float | None
    cue_coverage: float
    strength: float
    weight: float
    activation_contribution: float
    applied: bool
    reason: ContextReinstatementReason

    def __post_init__(self) -> None:
        if not 0.0 <= self.cue_coverage <= 1.0:
            raise ValidationError("cue_coverage must be between 0.0 and 1.0.")
        if not 0.0 <= self.strength <= 1.0:
            raise ValidationError("strength must be between 0.0 and 1.0.")
        if not 0.0 <= self.weight <= 1.0:
            raise ValidationError("weight must be between 0.0 and 1.0.")
        if not math.isfinite(self.activation_contribution):
            raise ValidationError("activation_contribution must be finite.")
        if self.activation_contribution < 0.0:
            raise ValidationError("activation_contribution must not be negative.")
        if self.activation_contribution > self.weight:
            raise ValidationError("activation_contribution must not exceed weight.")
        if self.match_score is not None and not 0.0 <= self.match_score <= 1.0:
            raise ValidationError("match_score must be between 0.0 and 1.0 when provided.")
        if self.applied and self.activation_contribution <= 0.0:
            raise ValidationError("applied reinstatement requires a positive contribution.")
        if not self.applied and self.reason is ContextReinstatementReason.APPLIED:
            raise ValidationError("reason must not be applied when reinstatement is not applied.")


class SemanticSupportContextReason(StrEnum):
    """Why semantic support-context propagation did or did not apply."""

    APPLIED = "applied"
    NO_RETRIEVAL_CONTEXT = "no_retrieval_context"
    NO_COMPARABLE_CONTEXT = "no_comparable_context"
    NOT_EVALUATED = "not_evaluated"
    DISABLED = "disabled"
    NO_SUPPORTS = "no_supports"


@dataclass(frozen=True, slots=True)
class SemanticSupportContextItem:
    """Per-support contextual evidence for a semantic memory."""

    episode_id: str
    context_match: ContextMatch | None
    reinstatement_strength: float
    unavailable: bool = False

    def __post_init__(self) -> None:
        if not self.episode_id.strip():
            raise ValidationError("episode_id must not be empty.")
        if not 0.0 <= self.reinstatement_strength <= 1.0:
            raise ValidationError("reinstatement_strength must be between 0.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class SemanticSupportContextEvidence:
    """Aggregated support-context evidence for semantic activation."""

    support_count: int
    comparable_support_count: int
    unavailable_support_count: int
    matching_support_count: int
    conflicting_support_count: int
    support_coverage: float
    mean_reinstatement_strength: float
    strength: float
    weight: float
    activation_contribution: float
    applied: bool
    reason: SemanticSupportContextReason
    supports: tuple[SemanticSupportContextItem, ...] = ()

    def __post_init__(self) -> None:
        if self.support_count < 0:
            raise ValidationError("support_count must not be negative.")
        if self.comparable_support_count < 0:
            raise ValidationError("comparable_support_count must not be negative.")
        if self.unavailable_support_count < 0:
            raise ValidationError("unavailable_support_count must not be negative.")
        if not 0.0 <= self.support_coverage <= 1.0:
            raise ValidationError("support_coverage must be between 0.0 and 1.0.")
        if not 0.0 <= self.mean_reinstatement_strength <= 1.0:
            raise ValidationError("mean_reinstatement_strength must be between 0.0 and 1.0.")
        if not 0.0 <= self.strength <= 1.0:
            raise ValidationError("strength must be between 0.0 and 1.0.")
        if not 0.0 <= self.weight <= 1.0:
            raise ValidationError("weight must be between 0.0 and 1.0.")
        if not math.isfinite(self.activation_contribution):
            raise ValidationError("activation_contribution must be finite.")
        if self.activation_contribution < 0.0:
            raise ValidationError("activation_contribution must not be negative.")
        if self.activation_contribution > self.weight:
            raise ValidationError("activation_contribution must not exceed weight.")
        if self.applied and self.activation_contribution <= 0.0:
            raise ValidationError("applied support context requires a positive contribution.")
        if not self.applied and self.reason is SemanticSupportContextReason.APPLIED:
            raise ValidationError("reason must not be applied when support context is not applied.")


class RetrievalContextState(StrEnum):
    """Retrieval-level contextual metamemory state."""

    CONTEXT_NOT_PROVIDED = "context_not_provided"
    CONTEXT_UNAVAILABLE = "context_unavailable"
    CONTEXT_CONFLICT = "context_conflict"
    CONTEXT_UNDERSPECIFIED = "context_underspecified"
    CONTEXT_SUFFICIENT = "context_sufficient"


class ContextObservabilityReason(StrEnum):
    """Structured reason codes for contextual observability."""

    NO_RETRIEVAL_CONTEXT = "no_retrieval_context"
    NO_COMPARABLE_CONTEXT = "no_comparable_context"
    NO_CONTEXTUAL_MATCH = "no_contextual_match"
    MULTIPLE_TOP_CONTEXT_MATCHES = "multiple_top_context_matches"
    LOW_CONTEXT_MARGIN = "low_context_margin"
    PARTIAL_CONTEXT_CONFLICT = "partial_context_conflict"
    CONTEXT_RESTORED_THRESHOLD = "context_restored_threshold"
    CONTEXT_CHANGED_RANK = "context_changed_rank"


@dataclass(frozen=True, slots=True)
class RetrievalContextDiagnostics:
    """Retrieval-level contextual observability summary."""

    state: RetrievalContextState
    provided_dimension_count: int
    cue_specificity: float | None
    comparable_candidate_count: int
    matching_candidate_count: int
    top_context_strength: float | None
    second_context_strength: float | None
    context_margin: float | None
    top_candidate_ids: tuple[str, ...]
    reasons: tuple[ContextObservabilityReason, ...]
    underspecified_margin: float

    def __post_init__(self) -> None:
        if self.provided_dimension_count < 0:
            raise ValidationError("provided_dimension_count must not be negative.")
        if self.comparable_candidate_count < 0:
            raise ValidationError("comparable_candidate_count must not be negative.")
        if self.matching_candidate_count < 0:
            raise ValidationError("matching_candidate_count must not be negative.")
        if self.cue_specificity is not None and not 0.0 <= self.cue_specificity <= 1.0:
            raise ValidationError("cue_specificity must be between 0.0 and 1.0 when provided.")
        for label, value in (
            ("top_context_strength", self.top_context_strength),
            ("second_context_strength", self.second_context_strength),
            ("context_margin", self.context_margin),
        ):
            if value is not None and (not math.isfinite(value) or not 0.0 <= value <= 1.0):
                raise ValidationError(f"{label} must be between 0.0 and 1.0 when provided.")
        if not 0.0 <= self.underspecified_margin <= 1.0:
            raise ValidationError("underspecified_margin must be between 0.0 and 1.0.")
        for candidate_id in self.top_candidate_ids:
            if not candidate_id.strip():
                raise ValidationError("top_candidate_ids must not contain empty values.")


class CompetitionDirection(StrEnum):
    """Temporal direction of a competitor relative to a candidate."""

    PROACTIVE = "proactive"
    RETROACTIVE = "retroactive"
    CO_TEMPORAL = "co_temporal"


class BehavioralEligibilityReason(StrEnum):
    """Reason a competition relationship is or is not behaviourally eligible."""

    SAME_SEMANTIC_SLOT = "same_semantic_slot"
    SAME_SUBJECT_PREDICATE = "same_subject_predicate"
    QUERY_ANCHORED_COMPETITION = "query_anchored_competition"
    COMPETITION_TOO_WEAK = "competition_too_weak"
    CANDIDATE_CUE_FIT_TOO_WEAK = "candidate_cue_fit_too_weak"
    COMPETITOR_CUE_FIT_TOO_WEAK = "competitor_cue_fit_too_weak"
    NO_QUERY_SCOPE_ANCHOR = "no_query_scope_anchor"
    NO_SHARED_QUERY_FEATURE = "no_shared_query_feature"
    BROAD_SUBJECT_ONLY = "broad_subject_only"
    ENTITY_OVERLAP_ONLY = "entity_overlap_only"
    FEATURE_OVERLAP_ONLY = "feature_overlap_only"
    SAME_LINEAGE = "same_lineage"
    NON_BEHAVIORAL_DIRECTION = "non_behavioral_direction"


class BehavioralStructuralAnchor(StrEnum):
    """Structural evidence tier supporting behavioural eligibility."""

    SEMANTIC_SLOT = "semantic_slot"
    SUBJECT_PREDICATE = "subject_predicate"
    QUERY_SCOPE = "query_scope"


@dataclass(frozen=True, slots=True)
class BehavioralQueryScope:
    """Retrieval-local query scope for behavioural competition gating."""

    subject_id: str | None
    entity_ids: tuple[str, ...]
    features: tuple[str, ...]
    predicate: str | None

    def __post_init__(self) -> None:
        for entity_id in self.entity_ids:
            if not entity_id.strip():
                raise ValidationError("entity_ids must not contain empty values.")
        for feature in self.features:
            if not feature.strip():
                raise ValidationError("features must not contain empty values.")


@dataclass(frozen=True, slots=True)
class BehavioralCompetitionEligibility:
    """Deterministic behavioural eligibility for one directed competition pair."""

    eligible: bool
    reason: BehavioralEligibilityReason
    competition_strength: float
    candidate_cue_fit: float
    competitor_cue_fit: float
    same_semantic_slot: bool
    same_fact_subject: bool
    same_predicate: bool
    shared_query_entity_ids: tuple[str, ...]
    shared_query_features: tuple[str, ...]
    structural_anchor: BehavioralStructuralAnchor | None = None
    scope_eligible: bool = False

    def __post_init__(self) -> None:
        for label, value in (
            ("competition_strength", self.competition_strength),
            ("candidate_cue_fit", self.candidate_cue_fit),
            ("competitor_cue_fit", self.competitor_cue_fit),
        ):
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")
        for entity_id in self.shared_query_entity_ids:
            if not entity_id.strip():
                raise ValidationError("shared_query_entity_ids must not contain empty values.")
        for feature in self.shared_query_features:
            if not feature.strip():
                raise ValidationError("shared_query_features must not contain empty values.")


@dataclass(frozen=True, slots=True)
class CompetitionEvidence:
    """Diagnostic evidence for a pairwise cue-competition relationship."""

    competitor_identity: MemoryIdentity
    direction: CompetitionDirection
    strength: float
    candidate_cue_fit: float
    competitor_cue_fit: float
    same_subject: bool
    same_semantic_slot: bool
    same_predicate: bool
    shared_entity_ids: tuple[str, ...]
    shared_features: tuple[str, ...]
    relationship_strength: float
    joint_cue_fit: float
    behavioral_eligibility: BehavioralCompetitionEligibility | None = None

    def __post_init__(self) -> None:
        for label, value in (
            ("strength", self.strength),
            ("candidate_cue_fit", self.candidate_cue_fit),
            ("competitor_cue_fit", self.competitor_cue_fit),
            ("relationship_strength", self.relationship_strength),
            ("joint_cue_fit", self.joint_cue_fit),
        ):
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")
        for entity_id in self.shared_entity_ids:
            if not entity_id.strip():
                raise ValidationError("shared_entity_ids must not contain empty values.")
        for feature in self.shared_features:
            if not feature.strip():
                raise ValidationError("shared_features must not contain empty values.")


@dataclass(frozen=True, slots=True)
class InterferenceContribution:
    """One competitor's transient interference pressure on a candidate."""

    competitor_identity: MemoryIdentity
    direction: CompetitionDirection
    strength: float
    competitor_accessibility: float
    pressure: float

    def __post_init__(self) -> None:
        for label, value in (
            ("strength", self.strength),
            ("competitor_accessibility", self.competitor_accessibility),
            ("pressure", self.pressure),
        ):
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class TransientInterferenceDiagnostics:
    """Bounded transient interference applied to one recall candidate."""

    proactive_pressure: float
    retroactive_pressure: float
    proactive_penalty: float
    retroactive_penalty: float
    total_penalty: float
    contributions: tuple[InterferenceContribution, ...]

    def __post_init__(self) -> None:
        for label, value in (
            ("proactive_pressure", self.proactive_pressure),
            ("retroactive_pressure", self.retroactive_pressure),
        ):
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")
        for label, value in (
            ("proactive_penalty", self.proactive_penalty),
            ("retroactive_penalty", self.retroactive_penalty),
            ("total_penalty", self.total_penalty),
        ):
            if not math.isfinite(value) or value > 0.0:
                raise ValidationError(f"{label} must be finite and not positive.")


@dataclass(frozen=True, slots=True)
class CompetitionDiagnostics:
    """Per-candidate observational competition summary."""

    competitor_count: int
    proactive_count: int
    retroactive_count: int
    co_temporal_count: int
    strongest_competition: float
    competitors: tuple[CompetitionEvidence, ...]
    interference: TransientInterferenceDiagnostics | None = None
    behaviorally_eligible_competitor_count: int = 0
    behaviorally_rejected_competitor_count: int = 0

    def __post_init__(self) -> None:
        if self.competitor_count < 0:
            raise ValidationError("competitor_count must not be negative.")
        if self.proactive_count < 0:
            raise ValidationError("proactive_count must not be negative.")
        if self.retroactive_count < 0:
            raise ValidationError("retroactive_count must not be negative.")
        if self.co_temporal_count < 0:
            raise ValidationError("co_temporal_count must not be negative.")
        if (
            not math.isfinite(self.strongest_competition)
            or not 0.0 <= self.strongest_competition <= 1.0
        ):
            raise ValidationError("strongest_competition must be finite and between 0.0 and 1.0.")
        if self.competitor_count != len(self.competitors):
            raise ValidationError("competitor_count must equal len(competitors).")
        direction_total = self.proactive_count + self.retroactive_count + self.co_temporal_count
        if direction_total != self.competitor_count:
            raise ValidationError("direction counts must sum to competitor_count.")
        if self.behaviorally_eligible_competitor_count < 0:
            raise ValidationError("behaviorally_eligible_competitor_count must not be negative.")
        if self.behaviorally_rejected_competitor_count < 0:
            raise ValidationError("behaviorally_rejected_competitor_count must not be negative.")
        behavioral_total = (
            self.behaviorally_eligible_competitor_count
            + self.behaviorally_rejected_competitor_count
        )
        if behavioral_total != self.competitor_count:
            raise ValidationError(
                "behavioral eligibility counts must sum to competitor_count when evaluated."
            )


@dataclass(frozen=True, slots=True)
class CompetitionRunDiagnostics:
    """Retrieval-level observational competition counters."""

    candidate_count: int
    potential_competitor_pairs: int
    evaluated_competitor_pairs: int
    accepted_competition_pairs: int
    maximum_competitors_for_candidate: int
    behaviorally_eligible_pairs: int = 0
    behaviorally_rejected_pairs: int = 0
    rejected_by_reason: Mapping[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "rejected_by_reason",
            MappingProxyType(dict(self.rejected_by_reason)),
        )
        if self.candidate_count < 0:
            raise ValidationError("candidate_count must not be negative.")
        if self.potential_competitor_pairs < 0:
            raise ValidationError("potential_competitor_pairs must not be negative.")
        if self.evaluated_competitor_pairs < 0:
            raise ValidationError("evaluated_competitor_pairs must not be negative.")
        if self.accepted_competition_pairs < 0:
            raise ValidationError("accepted_competition_pairs must not be negative.")
        if self.maximum_competitors_for_candidate < 0:
            raise ValidationError("maximum_competitors_for_candidate must not be negative.")
        if self.behaviorally_eligible_pairs < 0:
            raise ValidationError("behaviorally_eligible_pairs must not be negative.")
        if self.behaviorally_rejected_pairs < 0:
            raise ValidationError("behaviorally_rejected_pairs must not be negative.")
        behavioral_total = self.behaviorally_eligible_pairs + self.behaviorally_rejected_pairs
        if behavioral_total != self.accepted_competition_pairs:
            raise ValidationError(
                "behavioral pair counts must sum to accepted_competition_pairs when evaluated."
            )
        for reason, count in self.rejected_by_reason.items():
            if not reason.strip():
                raise ValidationError("rejected_by_reason keys must not be empty.")
            if count < 0:
                raise ValidationError("rejected_by_reason counts must not be negative.")


class RetrievalInterferenceState(StrEnum):
    """Query-level classification of interference and inhibition on one retrieval."""

    NOT_EVALUATED = "not_evaluated"
    CLEAR = "clear"
    COMPETING = "competing"
    TRANSIENT_INTERFERENCE = "transient_interference"
    PERSISTENT_INHIBITION = "persistent_inhibition"
    COMBINED = "combined"


@dataclass(frozen=True, slots=True)
class StrongestCompetitionDiagnostics:
    """Strongest scope-eligible directed competition relationship."""

    candidate_identity: MemoryIdentity
    competitor_identity: MemoryIdentity
    direction: CompetitionDirection
    competition_strength: float
    activation_margin: float | None

    def __post_init__(self) -> None:
        if (
            not math.isfinite(self.competition_strength)
            or not 0.0 <= self.competition_strength <= 1.0
        ):
            raise ValidationError("competition_strength must be finite and between 0.0 and 1.0.")
        if self.activation_margin is not None and (
            not math.isfinite(self.activation_margin) or self.activation_margin < 0.0
        ):
            raise ValidationError("activation_margin must be None or finite and non-negative.")


@dataclass(frozen=True, slots=True)
class RetrievalInterferenceObservability:
    """Query-level summary of competition, transient interference, and persistent inhibition."""

    state: RetrievalInterferenceState
    competition_evaluated: bool
    transient_interference_evaluated: bool
    persistent_inhibition_evaluated: bool
    diagnostic_relationship_count: int
    scope_eligible_relationship_count: int
    transient_eligible_relationship_count: int
    competing_candidate_count: int
    transiently_affected_candidate_count: int
    persistently_inhibited_candidate_count: int
    threshold_suppressed_by_interference_count: int
    threshold_suppressed_by_inhibition_count: int
    effective_inhibition_trace_count: int
    inactive_matched_inhibition_trace_count: int
    max_competition_strength: float | None
    max_transient_pressure: float | None
    max_transient_penalty_magnitude: float | None
    max_persistent_inhibition_pressure: float | None
    max_persistent_inhibition_penalty_magnitude: float | None
    strongest_competition: StrongestCompetitionDiagnostics | None

    def __post_init__(self) -> None:
        for label, count in (
            ("diagnostic_relationship_count", self.diagnostic_relationship_count),
            ("scope_eligible_relationship_count", self.scope_eligible_relationship_count),
            ("transient_eligible_relationship_count", self.transient_eligible_relationship_count),
            ("competing_candidate_count", self.competing_candidate_count),
            ("transiently_affected_candidate_count", self.transiently_affected_candidate_count),
            (
                "persistently_inhibited_candidate_count",
                self.persistently_inhibited_candidate_count,
            ),
            (
                "threshold_suppressed_by_interference_count",
                self.threshold_suppressed_by_interference_count,
            ),
            (
                "threshold_suppressed_by_inhibition_count",
                self.threshold_suppressed_by_inhibition_count,
            ),
            ("effective_inhibition_trace_count", self.effective_inhibition_trace_count),
            (
                "inactive_matched_inhibition_trace_count",
                self.inactive_matched_inhibition_trace_count,
            ),
        ):
            if count < 0:
                raise ValidationError(f"{label} must not be negative.")
        for label, value in (
            ("max_competition_strength", self.max_competition_strength),
            ("max_transient_pressure", self.max_transient_pressure),
            ("max_persistent_inhibition_pressure", self.max_persistent_inhibition_pressure),
        ):
            if value is not None and (not math.isfinite(value) or not 0.0 <= value <= 1.0):
                raise ValidationError(f"{label} must be None or finite and between 0.0 and 1.0.")
        for label, value in (
            ("max_transient_penalty_magnitude", self.max_transient_penalty_magnitude),
            (
                "max_persistent_inhibition_penalty_magnitude",
                self.max_persistent_inhibition_penalty_magnitude,
            ),
        ):
            if value is not None and (not math.isfinite(value) or value < 0.0):
                raise ValidationError(f"{label} must be None or finite and non-negative.")


@dataclass(frozen=True, slots=True)
class CompetitionConfig:
    """Configuration for observational cue-competition diagnostics."""

    enabled: bool = True
    apply_interference: bool = False
    minimum_strength: float = 0.45
    max_competitors_per_candidate: int = 8
    same_slot_strength: float = 0.95
    same_predicate_strength: float = 0.80
    entity_overlap_weight: float = 0.20
    feature_overlap_weight: float = 0.30
    proactive_weight: float = 0.20
    retroactive_weight: float = 0.20
    minimum_behavioral_strength: float = 0.60
    minimum_behavioral_cue_fit: float = 0.40

    def __post_init__(self) -> None:
        if not 0.0 <= self.minimum_strength <= 1.0:
            raise ValidationError("minimum_strength must be between 0.0 and 1.0.")
        if not 0.0 <= self.minimum_behavioral_strength <= 1.0:
            raise ValidationError("minimum_behavioral_strength must be between 0.0 and 1.0.")
        if self.minimum_behavioral_strength < self.minimum_strength:
            raise ValidationError(
                "minimum_behavioral_strength must be greater than or equal to minimum_strength."
            )
        if not 0.0 <= self.minimum_behavioral_cue_fit <= 1.0:
            raise ValidationError("minimum_behavioral_cue_fit must be between 0.0 and 1.0.")
        if self.max_competitors_per_candidate < 1:
            raise ValidationError("max_competitors_per_candidate must be at least 1.")
        for label, value in (
            ("same_slot_strength", self.same_slot_strength),
            ("same_predicate_strength", self.same_predicate_strength),
            ("entity_overlap_weight", self.entity_overlap_weight),
            ("feature_overlap_weight", self.feature_overlap_weight),
            ("proactive_weight", self.proactive_weight),
            ("retroactive_weight", self.retroactive_weight),
        ):
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class ActivationConfig:
    """Configuration for ACT-R declarative activation."""

    decay: float = 0.5
    base_level_constant: float = 0.0
    source_activation: float = 1.0
    maximum_associative_strength: float = 1.0
    mismatch_penalty: float = 1.0
    retrieval_threshold: float = -3.0
    latency_factor: float = 1.0
    latency_exponent: float = 1.0
    time_unit_seconds: float = 3600.0
    minimum_elapsed_seconds: float = 1.0
    enable_spreading_activation: bool = True
    spreading_decay: float = 0.5
    spreading_max_hops: int = 2
    spreading_min_activation: float = 0.01
    enable_partial_matching: bool = True
    enable_noise: bool = False
    max_candidates: int = 10_000
    learned_association_scale: float = 0.25
    enable_candidate_idf: bool = True
    enable_duplicate_collapse: bool = True
    duplicate_jaccard_threshold: float = 0.75
    current_state_weight: float = 0.5
    current_state_cue_tokens: frozenset[str] = frozenset(
        {"currently", "current", "now", "live", "today"}
    )
    enable_text_entity_seeding: bool = True
    seeded_entity_partial_match_weight: float = 0.75
    enable_semantic_slot_admission: bool = True
    enable_entity_slot_admission: bool = True
    collapse_normalize_numeric_tokens: bool = True
    access_minimum_score: float | None = None
    access_burst_limit: int | None = None
    access_burst_window_seconds: float = 3600.0
    slot_admission_requires_current_state_or_predicate: bool = True
    force_slot_admission: bool = False
    enable_multi_entity_conjunction: bool = True
    conjunction_weight: float = 0.5
    distinctive_token_idf_scale: float = 1.5
    incident_cue_tokens: frozenset[str] = frozenset(
        {"incident", "on", "call", "alert", "woke", "3am", "am", "overnight"}
    )
    enable_incident_tag_seeding: bool = True
    enable_text_precision_matching: bool = True
    exclude_superseded_support_on_current_state: bool = True
    collapse_same_slot_support: bool = True
    enable_lexical_slot_matching: bool = True
    lexical_slot_min_overlap: int = 1
    semantic_soft_admission_floor: float = -4.0
    max_soft_admitted_semantics: int = 8
    enable_semantic_evidence_linking: bool = True
    max_evidence_link_derivations: int = 3
    semantic_current_min_relevance: float = 0.06
    association_seed_min_relevance: float = 0.15
    max_association_seeds: int = 5
    max_association_neighbours: int = 5
    contextual_association_min_relevance: float = 0.06
    enable_structured_relationships: bool = True
    max_relationship_hops: int = 2
    max_relationship_neighbours: int = 5
    relationship_default_weight: float = 0.4
    relationship_type_weights: Mapping[str, float] = field(
        default_factory=lambda: _DEFAULT_RELATIONSHIP_TYPE_WEIGHTS
    )
    semantic_relationship_min_relevance: float = 0.06
    context_reinstatement_weight: float = 0.50
    semantic_context_reinstatement_weight: float = 0.25

    def __post_init__(self) -> None:
        if not 0.0 < self.decay <= 1.0:
            raise ValidationError("decay must be greater than zero and at most 1.0.")
        if self.source_activation < 0:
            raise ValidationError("source_activation must not be negative.")
        if self.maximum_associative_strength < 0:
            raise ValidationError("maximum_associative_strength must not be negative.")
        if not 0.0 < self.spreading_decay <= 1.0:
            raise ValidationError("spreading_decay must be greater than zero and at most 1.0.")
        if self.spreading_max_hops < 1:
            raise ValidationError("spreading_max_hops must be at least 1.")
        if self.spreading_min_activation < 0:
            raise ValidationError("spreading_min_activation must not be negative.")
        if self.time_unit_seconds <= 0:
            raise ValidationError("time_unit_seconds must be greater than zero.")
        if self.minimum_elapsed_seconds <= 0:
            raise ValidationError("minimum_elapsed_seconds must be greater than zero.")
        if self.mismatch_penalty < 0:
            raise ValidationError("mismatch_penalty must not be negative.")
        if self.latency_factor <= 0:
            raise ValidationError("latency_factor must be greater than zero.")
        if self.latency_exponent <= 0:
            raise ValidationError("latency_exponent must be greater than zero.")
        if self.max_candidates <= 0:
            raise ValidationError("max_candidates must be greater than zero.")
        if self.enable_noise:
            raise ValidationError("enable_noise is not supported in this release.")
        if not 0.0 <= self.learned_association_scale <= 1.0:
            raise ValidationError("learned_association_scale must be between 0.0 and 1.0.")
        if not 0.0 <= self.duplicate_jaccard_threshold <= 1.0:
            raise ValidationError("duplicate_jaccard_threshold must be between 0.0 and 1.0.")
        if self.current_state_weight < 0:
            raise ValidationError("current_state_weight must not be negative.")
        if self.seeded_entity_partial_match_weight < 0:
            raise ValidationError("seeded_entity_partial_match_weight must not be negative.")
        if self.access_minimum_score is not None and not (0.0 <= self.access_minimum_score <= 1.0):
            raise ValidationError("access_minimum_score must be between 0.0 and 1.0.")
        if self.access_burst_limit is not None and self.access_burst_limit <= 0:
            raise ValidationError("access_burst_limit must be greater than zero.")
        if self.access_burst_window_seconds <= 0:
            raise ValidationError("access_burst_window_seconds must be greater than zero.")
        if self.conjunction_weight < 0:
            raise ValidationError("conjunction_weight must not be negative.")
        if self.distinctive_token_idf_scale <= 0:
            raise ValidationError("distinctive_token_idf_scale must be greater than zero.")
        if self.lexical_slot_min_overlap < 1:
            raise ValidationError("lexical_slot_min_overlap must be at least 1.")
        if not math.isfinite(self.semantic_soft_admission_floor):
            raise ValidationError("semantic_soft_admission_floor must be finite.")
        if self.max_soft_admitted_semantics < 1:
            raise ValidationError("max_soft_admitted_semantics must be at least 1.")
        if self.max_evidence_link_derivations < 1:
            raise ValidationError("max_evidence_link_derivations must be at least 1.")
        if not 0.0 <= self.semantic_current_min_relevance <= 1.0:
            raise ValidationError("semantic_current_min_relevance must be between 0.0 and 1.0.")
        if not 0.0 <= self.association_seed_min_relevance <= 1.0:
            raise ValidationError("association_seed_min_relevance must be between 0.0 and 1.0.")
        if self.max_association_seeds <= 0:
            raise ValidationError("max_association_seeds must be greater than zero.")
        if self.max_association_neighbours <= 0:
            raise ValidationError("max_association_neighbours must be greater than zero.")
        if not 0.0 <= self.contextual_association_min_relevance <= 1.0:
            raise ValidationError(
                "contextual_association_min_relevance must be between 0.0 and 1.0."
            )
        if self.max_relationship_hops <= 0:
            raise ValidationError("max_relationship_hops must be greater than zero.")
        if self.max_relationship_neighbours <= 0:
            raise ValidationError("max_relationship_neighbours must be greater than zero.")
        if not 0.0 <= self.relationship_default_weight <= 1.0:
            raise ValidationError("relationship_default_weight must be between 0.0 and 1.0.")
        if not 0.0 <= self.semantic_relationship_min_relevance <= 1.0:
            raise ValidationError(
                "semantic_relationship_min_relevance must be between 0.0 and 1.0."
            )
        for relation_type, weight in self.relationship_type_weights.items():
            if not relation_type.strip():
                raise ValidationError("relationship_type_weights keys must not be empty.")
            if not math.isfinite(weight) or not 0.0 <= weight <= 1.0:
                raise ValidationError(
                    "relationship_type_weights values must be between 0.0 and 1.0."
                )
        if not 0.0 <= self.context_reinstatement_weight <= 1.0:
            raise ValidationError("context_reinstatement_weight must be between 0.0 and 1.0.")
        if not 0.0 <= self.semantic_context_reinstatement_weight <= 1.0:
            raise ValidationError(
                "semantic_context_reinstatement_weight must be between 0.0 and 1.0."
            )


@dataclass(frozen=True, slots=True)
class ActivationComponents:
    """Decomposed activation values for a recalled memory."""

    base_level: float
    spreading: float
    partial_match: float
    noise: float
    total: float
    current_state: float = 0.0
    context_reinstatement: float = 0.0
    inhibition: float = 0.0
    interference: float = 0.0

    def __post_init__(self) -> None:
        for label, value in (
            ("base_level", self.base_level),
            ("spreading", self.spreading),
            ("partial_match", self.partial_match),
            ("noise", self.noise),
            ("total", self.total),
            ("current_state", self.current_state),
            ("context_reinstatement", self.context_reinstatement),
            ("inhibition", self.inhibition),
            ("interference", self.interference),
        ):
            if not math.isfinite(value):
                raise ValidationError(f"{label} must be finite.")
        if self.inhibition > 0.0:
            raise ValidationError("inhibition must not be positive.")
        if self.interference > 0.0:
            raise ValidationError("interference must not be positive.")


class RetrievalEligibility(StrEnum):
    """How a candidate became eligible for returned recall results."""

    THRESHOLD = "threshold"
    SEMANTIC_SLOT_ADMISSION = "semantic_slot_admission"
    ENTITY_SLOT_ADMISSION = "entity_slot_admission"
    HISTORICAL_SLOT_ADMISSION = "historical_slot_admission"
    SEMANTIC_CURRENT_ADMISSION = "semantic_current_admission"


class SlotFitSource(StrEnum):
    """Source of structured slot-fit evidence for ranking diagnostics."""

    SEMANTIC = "semantic"
    SUPPORT = "support"


class RelevanceTier(StrEnum):
    """Specificity tier for semantic relevance-based competition."""

    DIRECT_VALUE = "direct_value"
    DIRECT_SEMANTIC = "direct_semantic"
    ENTITY_ASSOCIATION = "entity_association"
    STRUCTURED_RELATION = "structured_relation"
    EVIDENCE_ASSOCIATION = "evidence_association"
    CONTEXTUAL = "contextual"


@dataclass(frozen=True, slots=True)
class SupportProvenance:
    """Derivation-backed semantic provenance for a SUPPORT episode."""

    semantic_memory_key: str
    semantic_revision_key: str
    semantic_slot_key: str
    semantic_status: SemanticMemoryStatus
    contribution_score: float
    slot_fit: float | None = None
    semantic_valid_from: datetime | None = None
    semantic_valid_until: datetime | None = None

    def __post_init__(self) -> None:
        if not self.semantic_memory_key.strip():
            raise ValidationError("semantic_memory_key must not be empty.")
        if not self.semantic_revision_key.strip():
            raise ValidationError("semantic_revision_key must not be empty.")
        if not self.semantic_slot_key.strip():
            raise ValidationError("semantic_slot_key must not be empty.")
        if not math.isfinite(self.contribution_score):
            raise ValidationError("contribution_score must be finite.")
        if not 0.0 <= self.contribution_score <= 1.0:
            raise ValidationError("contribution_score must be between 0.0 and 1.0.")
        if self.slot_fit is not None:
            if not math.isfinite(self.slot_fit):
                raise ValidationError("slot_fit must be finite when provided.")
            if not 0.0 <= self.slot_fit <= 1.0:
                raise ValidationError("slot_fit must be between 0.0 and 1.0 when provided.")
        if self.semantic_valid_from is not None:
            if self.semantic_valid_from.tzinfo is None:
                raise ValidationError("semantic_valid_from must be timezone-aware.")
            object.__setattr__(
                self,
                "semantic_valid_from",
                self.semantic_valid_from.astimezone(UTC),
            )
        if self.semantic_valid_until is not None:
            if self.semantic_valid_until.tzinfo is None:
                raise ValidationError("semantic_valid_until must be timezone-aware.")
            object.__setattr__(
                self,
                "semantic_valid_until",
                self.semantic_valid_until.astimezone(UTC),
            )
        if (
            self.semantic_valid_from is not None
            and self.semantic_valid_until is not None
            and self.semantic_valid_until <= self.semantic_valid_from
        ):
            raise ValidationError("semantic_valid_until must be after semantic_valid_from.")


@dataclass(frozen=True, slots=True)
class AssociationPath:
    """Winning deterministic association path for inspectable recall."""

    matched_features: tuple[str, ...]
    seed_episode_id: str | None = None
    seed_entity_id: str | None = None
    bridge_entity_id: str | None = None
    related_episode_id: str | None = None
    hop_kind: str = "entity"
    weight: float = 0.0
    hop_count: int = 1
    seed_relevance: float = 0.0
    relationship_edges: tuple[RelationshipEdge, ...] = ()

    def __post_init__(self) -> None:
        if not self.seed_episode_id and not self.seed_entity_id:
            raise ValidationError("seed_episode_id or seed_entity_id must be provided.")
        if self.seed_episode_id is not None and not self.seed_episode_id.strip():
            raise ValidationError("seed_episode_id must not be empty when provided.")
        if self.seed_entity_id is not None and not self.seed_entity_id.strip():
            raise ValidationError("seed_entity_id must not be empty when provided.")
        if not self.hop_kind.strip():
            raise ValidationError("hop_kind must not be empty.")
        if not math.isfinite(self.weight) or not 0.0 <= self.weight <= 1.0:
            raise ValidationError("weight must be between 0.0 and 1.0.")
        if self.hop_count <= 0:
            raise ValidationError("hop_count must be greater than zero.")
        if not math.isfinite(self.seed_relevance) or not 0.0 <= self.seed_relevance <= 1.0:
            raise ValidationError("seed_relevance must be between 0.0 and 1.0.")


def canonical_inhibition_scope_key(
    *,
    structural_anchor: str,
    subject_id: str | None,
    entity_ids: tuple[str, ...],
    predicate: str | None,
    semantic_slot_key: str | None,
    feature_ids: tuple[str, ...],
) -> str:
    """Stable SHA-256 scope key. Independent of input order and process hash salt."""
    payload = {
        "entity_ids": list(entity_ids),
        "feature_ids": list(feature_ids),
        "predicate": predicate,
        "semantic_slot_key": semantic_slot_key,
        "structural_anchor": structural_anchor,
        "subject_id": subject_id,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _optional_scope_text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


@dataclass(frozen=True, slots=True)
class InhibitionScopeSignature:
    """Retrieval-domain scope for a persistent inhibitory trace."""

    structural_anchor: BehavioralStructuralAnchor
    subject_id: str | None = None
    entity_ids: tuple[str, ...] = ()
    predicate: str | None = None
    semantic_slot_key: str | None = None
    feature_ids: tuple[str, ...] = ()
    scope_key: str = ""

    def __post_init__(self) -> None:
        subject_id = _optional_scope_text(self.subject_id)
        predicate = _optional_scope_text(self.predicate)
        semantic_slot_key = _optional_scope_text(self.semantic_slot_key)
        entity_ids = tuple(sorted({entity_id.strip() for entity_id in self.entity_ids}))
        feature_ids = tuple(sorted({feature.strip() for feature in self.feature_ids}))
        if any(not entity_id for entity_id in entity_ids):
            raise ValidationError("entity_ids must not contain empty values.")
        if any(not feature for feature in feature_ids):
            raise ValidationError("feature_ids must not contain empty values.")
        scope_key = canonical_inhibition_scope_key(
            structural_anchor=self.structural_anchor.value,
            subject_id=subject_id,
            entity_ids=entity_ids,
            predicate=predicate,
            semantic_slot_key=semantic_slot_key,
            feature_ids=feature_ids,
        )
        object.__setattr__(self, "subject_id", subject_id)
        object.__setattr__(self, "predicate", predicate)
        object.__setattr__(self, "semantic_slot_key", semantic_slot_key)
        object.__setattr__(self, "entity_ids", entity_ids)
        object.__setattr__(self, "feature_ids", feature_ids)
        object.__setattr__(self, "scope_key", scope_key)

    def to_canonical_dict(self) -> dict[str, object]:
        """Canonical structural scope. Does not include raw query text."""
        return {
            "structural_anchor": self.structural_anchor.value,
            "subject_id": self.subject_id,
            "entity_ids": list(self.entity_ids),
            "predicate": self.predicate,
            "semantic_slot_key": self.semantic_slot_key,
            "feature_ids": list(self.feature_ids),
            "scope_key": self.scope_key,
        }


@dataclass(frozen=True, slots=True)
class RetrievalCompetitionSnapshot:
    """Bounded competition evidence frozen on a recall result for later use recording."""

    competitor_identity: MemoryIdentity
    direction: CompetitionDirection
    competition_strength: float
    competitor_accessibility: float
    scope_eligible: bool
    scope: InhibitionScopeSignature
    retrieval_evaluated_at: datetime
    candidate_lineage_group: str | None = None
    competitor_lineage_group: str | None = None

    def __post_init__(self) -> None:
        for label, score in (
            ("competition_strength", self.competition_strength),
            ("competitor_accessibility", self.competitor_accessibility),
        ):
            if not math.isfinite(score) or not 0.0 <= score <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")
        if self.retrieval_evaluated_at.tzinfo is None:
            raise ValidationError("retrieval_evaluated_at must be timezone-aware.")
        object.__setattr__(
            self, "retrieval_evaluated_at", self.retrieval_evaluated_at.astimezone(UTC)
        )
        for label, lineage in (
            ("candidate_lineage_group", self.candidate_lineage_group),
            ("competitor_lineage_group", self.competitor_lineage_group),
        ):
            if lineage is not None and not lineage.strip():
                raise ValidationError(f"{label} must not be empty when provided.")


@dataclass(frozen=True, slots=True)
class InhibitoryTrace:
    """Persistent record that a credible competitor lost selective retrieval."""

    id: str
    tenant_id: str
    inhibited_identity: MemoryIdentity
    selected_identity: MemoryIdentity
    direction: CompetitionDirection
    scope: InhibitionScopeSignature
    competition_strength: float
    competitor_accessibility: float
    induction_pressure: float
    retrieval_evaluated_at: datetime
    induced_at: datetime
    request_id: str | None = None

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise ValidationError("id must not be empty.")
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if self.request_id is not None and not self.request_id.strip():
            raise ValidationError("request_id must not be empty when provided.")
        for label, score in (
            ("competition_strength", self.competition_strength),
            ("competitor_accessibility", self.competitor_accessibility),
            ("induction_pressure", self.induction_pressure),
        ):
            if not math.isfinite(score) or not 0.0 <= score <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")
        for label, timestamp in (
            ("retrieval_evaluated_at", self.retrieval_evaluated_at),
            ("induced_at", self.induced_at),
        ):
            if timestamp.tzinfo is None:
                raise ValidationError(f"{label} must be timezone-aware.")
            object.__setattr__(self, label, timestamp.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class InhibitionConfig:
    """Configuration for recording and optionally applying inhibitory traces."""

    enabled: bool = False
    minimum_induction_pressure: float = 0.20
    max_traces_per_use: int = 32
    apply_to_recall: bool = False
    inhibition_weight: float = 0.25
    recovery_half_life_seconds: float = 604_800.0
    minimum_remaining_strength: float = 0.01
    max_traces_per_memory: int = 64

    def __post_init__(self) -> None:
        if (
            not math.isfinite(self.minimum_induction_pressure)
            or not 0.0 <= self.minimum_induction_pressure <= 1.0
        ):
            raise ValidationError("minimum_induction_pressure must be between 0.0 and 1.0.")
        if self.max_traces_per_use <= 0:
            raise ValidationError("max_traces_per_use must be greater than zero.")
        if not math.isfinite(self.inhibition_weight) or not 0.0 <= self.inhibition_weight <= 1.0:
            raise ValidationError("inhibition_weight must be between 0.0 and 1.0.")
        if self.recovery_half_life_seconds <= 0:
            raise ValidationError("recovery_half_life_seconds must be greater than zero.")
        if (
            not math.isfinite(self.minimum_remaining_strength)
            or not 0.0 < self.minimum_remaining_strength <= 1.0
        ):
            raise ValidationError(
                "minimum_remaining_strength must be greater than 0.0 and at most 1.0."
            )
        if self.max_traces_per_memory <= 0:
            raise ValidationError("max_traces_per_memory must be greater than zero.")


class InhibitionScopeMatchReason(StrEnum):
    """Why a stored inhibition scope did or did not match the current retrieval."""

    SEMANTIC_SLOT_MATCH = "semantic_slot_match"
    SUBJECT_PREDICATE_MATCH = "subject_predicate_match"
    QUERY_SCOPE_MATCH = "query_scope_match"
    MEMORY_SCOPE_MISMATCH = "memory_scope_mismatch"
    QUERY_ENTITY_MISMATCH = "query_entity_mismatch"
    QUERY_PREDICATE_MISMATCH = "query_predicate_mismatch"
    QUERY_FEATURE_MISMATCH = "query_feature_mismatch"


@dataclass(frozen=True, slots=True)
class InhibitionScopeMatch:
    """Inspectable result of matching one trace scope to the current retrieval."""

    matched: bool
    reason: InhibitionScopeMatchReason
    structural_anchor: BehavioralStructuralAnchor
    matched_entity_ids: tuple[str, ...] = ()
    matched_features: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PersistentInhibitionContribution:
    """One scope-matched trace contributing to persistent inhibition."""

    trace_id: str
    selected_identity: MemoryIdentity
    direction: CompetitionDirection
    scope_key: str
    induction_pressure: float
    age_seconds: float
    remaining_strength: float

    def __post_init__(self) -> None:
        if not self.trace_id.strip():
            raise ValidationError("trace_id must not be empty.")
        if not self.scope_key.strip():
            raise ValidationError("scope_key must not be empty.")
        for label, value in (
            ("induction_pressure", self.induction_pressure),
            ("remaining_strength", self.remaining_strength),
        ):
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")
        if self.age_seconds < 0 or not math.isfinite(self.age_seconds):
            raise ValidationError("age_seconds must be finite and non-negative.")


@dataclass(frozen=True, slots=True)
class PersistentInhibitionDiagnostics:
    """Bounded explanation of persistent inhibition on one candidate."""

    stored_trace_count: int
    evaluated_trace_count: int
    matched_trace_count: int
    effective_trace_count: int
    inhibition_pressure: float
    penalty: float
    contributions: tuple[PersistentInhibitionContribution, ...] = ()

    def __post_init__(self) -> None:
        for label, value in (
            ("stored_trace_count", self.stored_trace_count),
            ("evaluated_trace_count", self.evaluated_trace_count),
            ("matched_trace_count", self.matched_trace_count),
            ("effective_trace_count", self.effective_trace_count),
        ):
            if value < 0:
                raise ValidationError(f"{label} must not be negative.")
        if (
            not math.isfinite(self.inhibition_pressure)
            or not 0.0 <= self.inhibition_pressure <= 1.0
        ):
            raise ValidationError("inhibition_pressure must be between 0.0 and 1.0.")
        if not math.isfinite(self.penalty) or self.penalty > 0.0:
            raise ValidationError("penalty must be finite and must not be positive.")


@dataclass(frozen=True, slots=True)
class RetrievalDiagnostics:
    """Structured recall diagnostics for ranking and provenance analysis."""

    rank_activation: float
    accessibility_partial: float
    ranking_partial: float
    conjunction: float
    text_coverage: float
    text_cue_fit: float
    temporal_mode: str
    direct_cue_fit: float = 0.0
    direct_value_fit: float = 0.0
    direct_predicate_fit: float = 0.0
    evidence_linked_fit: float = 0.0
    associative_fit: float = 0.0
    structured_association_fit: float = 0.0
    semantic_relevance: float = 0.0
    relevance_tier: str = RelevanceTier.CONTEXTUAL.value
    matched_direct_features: tuple[str, ...] = ()
    matched_evidence_features: tuple[str, ...] = ()
    association_path: AssociationPath | None = None
    eligibility: RetrievalEligibility = RetrievalEligibility.THRESHOLD
    base_level: float = 0.0
    spreading: float = 0.0
    current_state: float = 0.0
    reference_count: int = 0
    matched_entities: int = 0
    cue_entity_count: int = 0
    spread_hop: int | None = None
    spread_sources: tuple[str, ...] = ()
    learned_edges: int = 0
    slot_fit: float | None = None
    structured_adjustment: float = 0.0
    slot_fit_source: SlotFitSource | None = None
    admission_reason: str | None = None
    soft_admitted: bool = False
    semantic_slot_key: str | None = None
    semantic_status: SemanticMemoryStatus | None = None
    observation_evidence_ids: tuple[str, ...] = ()
    support_provenance: tuple[SupportProvenance, ...] = ()
    selected_support_revision_key: str | None = None
    collapse_key: str | None = None
    collapse_reason: str | None = None
    collapsed_into: str | None = None
    canonical_object_value: str | None = None
    cardinality: str | None = None
    context_match: ContextMatch | None = None
    context_reinstatement: ContextReinstatement | None = None
    activation_before_context: float | None = None
    support_context: SemanticSupportContextEvidence | None = None
    crossed_activation_threshold_due_to_context: bool = False
    activation_before_interference: float | None = None
    rank_activation_before_interference: float | None = None
    crossed_activation_threshold_due_to_interference: bool = False
    inhibition_candidates: tuple[RetrievalCompetitionSnapshot, ...] = ()
    persistent_inhibition: PersistentInhibitionDiagnostics | None = None
    activation_before_inhibition: float | None = None
    rank_activation_before_inhibition: float | None = None
    crossed_activation_threshold_due_to_inhibition: bool = False

    def __post_init__(self) -> None:
        for label, value in (
            ("rank_activation", self.rank_activation),
            ("accessibility_partial", self.accessibility_partial),
            ("ranking_partial", self.ranking_partial),
            ("conjunction", self.conjunction),
            ("text_coverage", self.text_coverage),
            ("text_cue_fit", self.text_cue_fit),
            ("base_level", self.base_level),
            ("spreading", self.spreading),
            ("current_state", self.current_state),
            ("structured_adjustment", self.structured_adjustment),
        ):
            if not math.isfinite(value):
                raise ValidationError(f"{label} must be finite.")
        for label, value in (
            ("text_coverage", self.text_coverage),
            ("text_cue_fit", self.text_cue_fit),
            ("direct_cue_fit", self.direct_cue_fit),
            ("direct_value_fit", self.direct_value_fit),
            ("direct_predicate_fit", self.direct_predicate_fit),
            ("evidence_linked_fit", self.evidence_linked_fit),
            ("associative_fit", self.associative_fit),
            ("structured_association_fit", self.structured_association_fit),
            ("semantic_relevance", self.semantic_relevance),
        ):
            if not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be between 0.0 and 1.0.")
        if self.reference_count < 0:
            raise ValidationError("reference_count must not be negative.")
        if self.matched_entities < 0:
            raise ValidationError("matched_entities must not be negative.")
        if self.cue_entity_count < 0:
            raise ValidationError("cue_entity_count must not be negative.")
        if self.matched_entities > self.cue_entity_count and self.cue_entity_count > 0:
            raise ValidationError("matched_entities must not exceed cue_entity_count.")
        if self.learned_edges < 0:
            raise ValidationError("learned_edges must not be negative.")
        if self.slot_fit is not None:
            if not math.isfinite(self.slot_fit):
                raise ValidationError("slot_fit must be finite when provided.")
            if not 0.0 <= self.slot_fit <= 1.0:
                raise ValidationError("slot_fit must be between 0.0 and 1.0 when provided.")
        if self.slot_fit_source is not None and self.slot_fit is None:
            raise ValidationError("slot_fit_source requires slot_fit.")
        if self.admission_reason is not None and not self.admission_reason.strip():
            raise ValidationError("admission_reason must not be empty when provided.")
        if (
            self.selected_support_revision_key is not None
            and not self.selected_support_revision_key.strip()
        ):
            raise ValidationError("selected_support_revision_key must not be empty when provided.")
        for observation_id in self.observation_evidence_ids:
            if not observation_id.strip():
                raise ValidationError("observation_evidence_ids must not contain empty values.")
        if self.spread_hop is not None and self.spread_hop < 0:
            raise ValidationError("spread_hop must not be negative when provided.")
        if self.collapse_reason is not None and not self.collapse_reason.strip():
            raise ValidationError("collapse_reason must not be empty when provided.")
        if self.collapsed_into is not None and not self.collapsed_into.strip():
            raise ValidationError("collapsed_into must not be empty when provided.")
        if self.collapse_key is not None and not self.collapse_key.strip():
            raise ValidationError("collapse_key must not be empty when provided.")
        if self.canonical_object_value is not None and not self.canonical_object_value.strip():
            raise ValidationError("canonical_object_value must not be empty when provided.")
        if self.cardinality is not None and not self.cardinality.strip():
            raise ValidationError("cardinality must not be empty when provided.")


@dataclass(frozen=True, slots=True)
class ActivationCandidate:
    """Common representation for episodic and semantic activation ranking."""

    memory_kind: MemoryKind
    memory_key: str
    created_at: datetime
    text: str
    subject_id: str | None
    entity_ids: tuple[str, ...]
    predicate: str | None
    object_value: str | None
    qualifiers: Mapping[str, Any]
    memory: StoredEpisode | StoredSemanticMemory
    importance: float = 0.5
    slot_key: str | None = None
    semantic_status: SemanticMemoryStatus | None = None
    last_supported_at: datetime | None = None
    support_provenance: tuple[SupportProvenance, ...] = ()
    cognitive_traces: tuple[CognitiveReferenceTrace, ...] = ()

    def __post_init__(self) -> None:
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        if not self.text.strip():
            raise ValidationError("text must not be empty.")
        if self.created_at.tzinfo is None:
            raise ValidationError("created_at must be timezone-aware.")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        object.__setattr__(self, "qualifiers", MappingProxyType(dict(self.qualifiers)))
        if not math.isfinite(self.importance) or not 0.0 <= self.importance <= 1.0:
            raise ValidationError("importance must be between 0.0 and 1.0.")
        if self.last_supported_at is not None:
            if self.last_supported_at.tzinfo is None:
                raise ValidationError("last_supported_at must be timezone-aware.")
            object.__setattr__(
                self,
                "last_supported_at",
                self.last_supported_at.astimezone(UTC),
            )
        for trace in self.cognitive_traces:
            if trace.referenced_at.tzinfo is None:
                raise ValidationError("cognitive_traces must be timezone-aware.")

    @property
    def identity(self) -> MemoryIdentity:
        return MemoryIdentity(memory_kind=self.memory_kind, memory_key=self.memory_key)


@dataclass(frozen=True, slots=True)
class RecallResult:
    """A declaratively activated memory match for a retrieval cue."""

    memory_kind: MemoryKind
    memory: StoredEpisode | StoredSemanticMemory
    activation: float
    score: float
    latency_seconds: float
    components: ActivationComponents
    reason: str
    diagnostics: RetrievalDiagnostics | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        if not math.isfinite(self.activation):
            raise ValidationError("activation must be finite.")
        if not math.isfinite(self.score):
            raise ValidationError("score must be finite.")
        if not 0.0 <= self.score <= 1.0:
            raise ValidationError("score must be between 0.0 and 1.0.")
        if not math.isfinite(self.latency_seconds) or self.latency_seconds < 0:
            raise ValidationError("latency_seconds must be finite and non-negative.")


class RecallInspectionDisposition(StrEnum):
    """Terminal disposition for a recall inspection candidate."""

    RETURNED = "returned"
    BELOW_THRESHOLD = "below_threshold"
    FILTERED_FORGOTTEN = "filtered_forgotten"
    FILTERED_VALID_TIME = "filtered_valid_time"
    FILTERED_SEMANTIC_STATUS = "filtered_semantic_status"
    FILTERED_SUPERSEDED_SUPPORT = "filtered_superseded_support"
    FILTERED_BELOW_SOFT_FLOOR = "filtered_below_soft_floor"
    FILTERED_INSUFFICIENT_RELEVANCE = "filtered_insufficient_relevance"
    COLLAPSED = "collapsed"
    LIMITED = "limited"


@dataclass(frozen=True, slots=True)
class RecallInspectionCandidate:
    """One evaluated recall candidate with activation diagnostics."""

    memory_kind: MemoryKind
    memory: StoredEpisode | StoredSemanticMemory
    disposition: RecallInspectionDisposition
    activation: float
    score: float
    retrieval_threshold: float
    passed_threshold: bool
    soft_admitted: bool
    components: ActivationComponents
    cognitive_traces: tuple[CognitiveReferenceTrace, ...]
    stored_traces: tuple[ActivationReferenceTrace, ...]
    retention_state: MemoryRetentionState | None = None
    rank: int | None = None
    rank_before_context: int | None = None
    rank_after_context: int | None = None
    context_rank_delta: int | None = None
    diagnostics: RetrievalDiagnostics | None = None
    reason: str | None = None
    association_role: str | None = None
    competition: CompetitionDiagnostics | None = None
    rank_before_interference: int | None = None
    rank_after_interference: int | None = None
    interference_rank_delta: int | None = None
    rank_before_inhibition: int | None = None
    rank_after_inhibition: int | None = None
    inhibition_rank_delta: int | None = None

    def __post_init__(self) -> None:
        if not math.isfinite(self.activation):
            raise ValidationError("activation must be finite.")
        if not math.isfinite(self.score):
            raise ValidationError("score must be finite.")
        if not 0.0 <= self.score <= 1.0:
            raise ValidationError("score must be between 0.0 and 1.0.")
        if not math.isfinite(self.retrieval_threshold):
            raise ValidationError("retrieval_threshold must be finite.")
        if self.rank is not None and self.rank <= 0:
            raise ValidationError("rank must be greater than zero when provided.")
        if self.rank_before_interference is not None and self.rank_before_interference <= 0:
            raise ValidationError(
                "rank_before_interference must be greater than zero when provided."
            )
        if self.rank_after_interference is not None and self.rank_after_interference <= 0:
            raise ValidationError(
                "rank_after_interference must be greater than zero when provided."
            )
        if self.rank_before_inhibition is not None and self.rank_before_inhibition <= 0:
            raise ValidationError("rank_before_inhibition must be greater than zero when provided.")
        if self.rank_after_inhibition is not None and self.rank_after_inhibition <= 0:
            raise ValidationError("rank_after_inhibition must be greater than zero when provided.")
        if self.association_role is not None and not self.association_role.strip():
            raise ValidationError("association_role must not be empty when provided.")


@dataclass(frozen=True, slots=True)
class RecallInspectionResult:
    """Bounded recall inspection with accepted and rejected candidates."""

    tenant_id: str
    subject_id: str | None
    inspected_at: datetime
    retrieval_threshold: float
    returned: tuple[RecallInspectionCandidate, ...]
    rejected: tuple[RecallInspectionCandidate, ...]
    truncated: bool = False
    considered_count: int = 0
    canonical_query_features: tuple[str, ...] = ()
    association_seed_count: int = 0
    association_paths_used: int = 0
    relationship_seed_count: int = 0
    relationship_paths_used: int = 0
    retrieval_context: RetrievalContext | None = None
    context: RetrievalContextDiagnostics | None = None
    competition: CompetitionRunDiagnostics | None = None
    interference: RetrievalInterferenceObservability | None = None

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if self.inspected_at.tzinfo is None:
            raise ValidationError("inspected_at must be timezone-aware.")
        object.__setattr__(self, "inspected_at", self.inspected_at.astimezone(UTC))
        if not math.isfinite(self.retrieval_threshold):
            raise ValidationError("retrieval_threshold must be finite.")
        if self.considered_count < 0:
            raise ValidationError("considered_count must not be negative.")
        if self.association_seed_count < 0:
            raise ValidationError("association_seed_count must not be negative.")
        if self.association_paths_used < 0:
            raise ValidationError("association_paths_used must not be negative.")
        if self.relationship_seed_count < 0:
            raise ValidationError("relationship_seed_count must not be negative.")
        if self.relationship_paths_used < 0:
            raise ValidationError("relationship_paths_used must not be negative.")


class MemoryRetentionState(StrEnum):
    """Cognitive accessibility state for a durable memory."""

    ACTIVE = "active"
    FADING = "fading"
    FORGOTTEN = "forgotten"


@dataclass(frozen=True, slots=True)
class ActivationReferenceTrace:
    """Weighted activation history trace for base-level calculation."""

    referenced_at: datetime
    weight: int = 1

    def __post_init__(self) -> None:
        if self.referenced_at.tzinfo is None:
            raise ValidationError("referenced_at must be timezone-aware.")
        object.__setattr__(self, "referenced_at", self.referenced_at.astimezone(UTC))
        if self.weight <= 0:
            raise ValidationError("weight must be greater than zero.")


@dataclass(frozen=True, slots=True)
class ForgettingConfig:
    """Configuration for cognitive forgetting and reference compaction."""

    enabled: bool = True
    fading_retention_threshold: float = 0.25
    forgotten_retention_threshold: float = 0.05
    grace_period_seconds: float = 604_800.0
    exclude_forgotten_from_recall: bool = True
    enable_reference_compaction: bool = True
    compact_after_seconds: float = 2_592_000.0
    compaction_bucket_seconds: float = 86_400.0
    enable_importance_scaling: bool = True
    importance_retention_floor: float = 0.15
    protect_semantic_support: bool = True

    def __post_init__(self) -> None:
        if not 0.0 <= self.forgotten_retention_threshold < self.fading_retention_threshold <= 1.0:
            raise ValidationError("Retention thresholds must satisfy 0 <= forgotten < fading <= 1.")
        if self.grace_period_seconds <= 0:
            raise ValidationError("grace_period_seconds must be greater than zero.")
        if self.compact_after_seconds <= 0:
            raise ValidationError("compact_after_seconds must be greater than zero.")
        if self.compaction_bucket_seconds <= 0:
            raise ValidationError("compaction_bucket_seconds must be greater than zero.")
        if not 0.0 <= self.importance_retention_floor <= 1.0:
            raise ValidationError("importance_retention_floor must be between 0.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class StoredMemoryDynamics:
    """Persisted forgetting lifecycle state for a durable memory."""

    tenant_id: str
    memory_kind: MemoryKind
    memory_key: str
    retention_state: MemoryRetentionState
    last_base_level: float
    last_retention_score: float
    below_threshold_since: datetime | None
    forgotten_at: datetime | None
    evaluated_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        for label, value in (
            ("last_base_level", self.last_base_level),
            ("last_retention_score", self.last_retention_score),
        ):
            if not math.isfinite(value):
                raise ValidationError(f"{label} must be finite.")
        if not 0.0 <= self.last_retention_score <= 1.0:
            raise ValidationError("last_retention_score must be between 0.0 and 1.0.")
        for label, timestamp in (
            ("evaluated_at", self.evaluated_at),
            ("updated_at", self.updated_at),
        ):
            if timestamp.tzinfo is None:
                raise ValidationError(f"{label} must be timezone-aware.")
            object.__setattr__(self, label, timestamp.astimezone(UTC))
        if self.below_threshold_since is not None:
            if self.below_threshold_since.tzinfo is None:
                raise ValidationError("below_threshold_since must be timezone-aware.")
            object.__setattr__(
                self,
                "below_threshold_since",
                self.below_threshold_since.astimezone(UTC),
            )
        if self.forgotten_at is not None:
            if self.forgotten_at.tzinfo is None:
                raise ValidationError("forgotten_at must be timezone-aware.")
            object.__setattr__(self, "forgotten_at", self.forgotten_at.astimezone(UTC))

    @property
    def identity(self) -> MemoryIdentity:
        return MemoryIdentity(memory_kind=self.memory_kind, memory_key=self.memory_key)


@dataclass(frozen=True, slots=True)
class ForgettingDecision:
    """Outcome of evaluating one memory's forgetting state."""

    dynamics: StoredMemoryDynamics
    previous_state: MemoryRetentionState | None
    reactivated: bool = False


@dataclass(frozen=True, slots=True)
class ForgettingResult:
    """Aggregated outcome of forgetting maintenance."""

    evaluated: int = 0
    active: int = 0
    fading: int = 0
    forgotten: int = 0
    reactivated: int = 0
    references_compacted: int = 0


@dataclass(frozen=True, slots=True)
class ReferenceCompactionResult:
    """Outcome of activation reference compaction."""

    references_compacted: int = 0


class WorkingMemoryChunkType(StrEnum):
    """Deterministic working-memory chunk classification."""

    SEMANTIC_SLOT = "semantic_slot"
    SEMANTIC_COLLECTION = "semantic_collection"
    SEMANTIC_WITH_SUPPORT = "semantic_with_support"
    EPISODIC = "episodic"


class WorkingMemoryRejectionReason(StrEnum):
    """Deterministic reason a working-memory chunk was not selected."""

    REDUNDANT_COVERAGE = "redundant_coverage"
    LOW_UTILITY = "low_utility"
    CHUNK_CAPACITY = "chunk_capacity"
    TOKEN_BUDGET = "token_budget"
    LOW_NOVELTY = "low_novelty"


@dataclass(frozen=True, slots=True)
class WorkingMemoryChunk:
    """One coherent working-memory unit containing one or more recalled memories."""

    chunk_id: str
    chunk_type: WorkingMemoryChunkType
    coverage_key: str
    member_identities: tuple[MemoryIdentity, ...]
    primary_identity: MemoryIdentity
    serialized_text: str
    estimated_tokens: int
    relevance_tier: str
    activation: float
    novelty: float = 0.0
    selected: bool = False
    rejection_reason: str | None = None
    members_total: int = 0
    members_included: int = 0
    members_omitted: int = 0

    def __post_init__(self) -> None:
        if not self.chunk_id.strip():
            raise ValidationError("chunk_id must not be empty.")
        if not self.coverage_key.strip():
            raise ValidationError("coverage_key must not be empty.")
        if not self.member_identities:
            raise ValidationError("member_identities must not be empty.")
        if not self.serialized_text.strip():
            raise ValidationError("serialized_text must not be empty.")
        if self.estimated_tokens < 0:
            raise ValidationError("estimated_tokens must not be negative.")
        if not self.relevance_tier.strip():
            raise ValidationError("relevance_tier must not be empty.")
        if not math.isfinite(self.activation):
            raise ValidationError("activation must be finite.")
        if not math.isfinite(self.novelty):
            raise ValidationError("novelty must be finite.")
        if self.members_total <= 0:
            raise ValidationError("members_total must be greater than zero.")
        if self.members_included <= 0:
            raise ValidationError("members_included must be greater than zero.")
        if self.members_omitted < 0:
            raise ValidationError("members_omitted must not be negative.")
        if self.members_included + self.members_omitted != self.members_total:
            raise ValidationError("members_included + members_omitted must equal members_total.")


@dataclass(frozen=True, slots=True)
class WorkingMemoryConfig:
    """Configuration for bounded working-memory selection."""

    candidate_pool_size: int = 50
    max_items: int = 8
    max_prompt_tokens: int = 2_048
    activation_weight: float = 0.45
    goal_relevance_weight: float = 0.35
    importance_weight: float = 0.15
    carryover_weight: float = 0.05
    minimum_goal_relevance: float = 0.0
    minimum_selection_score: float = 0.0
    inhibition_strength: float = 0.30
    redundancy_threshold: float = 0.70
    decay_half_life_seconds: float = 300.0
    learned_utility_weight: float = 0.10
    collapse_same_slot_support: bool = True
    stale_goal_penalty: float = 0.35
    enable_chunking: bool = True

    def __post_init__(self) -> None:
        if self.candidate_pool_size <= 0:
            raise ValidationError("candidate_pool_size must be greater than zero.")
        if self.max_items <= 0:
            raise ValidationError("max_items must be greater than zero.")
        if self.max_prompt_tokens <= 0:
            raise ValidationError("max_prompt_tokens must be greater than zero.")
        ranking_weights = (
            self.activation_weight,
            self.goal_relevance_weight,
            self.importance_weight,
            self.carryover_weight,
        )
        for label, weight in (
            ("activation_weight", self.activation_weight),
            ("goal_relevance_weight", self.goal_relevance_weight),
            ("importance_weight", self.importance_weight),
            ("carryover_weight", self.carryover_weight),
        ):
            if not math.isfinite(weight) or weight < 0:
                raise ValidationError(f"{label} must be finite and non-negative.")
        if sum(weight for weight in ranking_weights if weight > 0) <= 0:
            raise ValidationError("At least one ranking weight must be positive.")
        if not 0.0 <= self.minimum_goal_relevance <= 1.0:
            raise ValidationError("minimum_goal_relevance must be between 0.0 and 1.0.")
        if not 0.0 <= self.minimum_selection_score <= 1.0:
            raise ValidationError("minimum_selection_score must be between 0.0 and 1.0.")
        if not 0.0 <= self.inhibition_strength <= 1.0:
            raise ValidationError("inhibition_strength must be between 0.0 and 1.0.")
        if not 0.0 <= self.redundancy_threshold <= 1.0:
            raise ValidationError("redundancy_threshold must be between 0.0 and 1.0.")
        if self.decay_half_life_seconds <= 0:
            raise ValidationError("decay_half_life_seconds must be greater than zero.")
        if not 0.0 <= self.learned_utility_weight <= 1.0:
            raise ValidationError("learned_utility_weight must be between 0.0 and 1.0.")
        if not math.isfinite(self.stale_goal_penalty) or not 0.0 <= self.stale_goal_penalty <= 1.0:
            raise ValidationError("stale_goal_penalty must be finite and between 0.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class WorkingMemoryComponents:
    """Decomposed working-memory selection scores."""

    activation: float
    goal_relevance: float
    importance: float
    carryover: float
    base_priority: float
    learned_utility: float
    utility_adjustment: float
    adjusted_priority: float
    inhibition: float
    final_score: float

    def __post_init__(self) -> None:
        for label, value in (
            ("activation", self.activation),
            ("goal_relevance", self.goal_relevance),
            ("importance", self.importance),
            ("carryover", self.carryover),
            ("base_priority", self.base_priority),
            ("learned_utility", self.learned_utility),
            ("utility_adjustment", self.utility_adjustment),
            ("adjusted_priority", self.adjusted_priority),
            ("inhibition", self.inhibition),
            ("final_score", self.final_score),
        ):
            if not math.isfinite(value):
                raise ValidationError(f"{label} must be finite.")
        for label, value in (
            ("activation", self.activation),
            ("goal_relevance", self.goal_relevance),
            ("importance", self.importance),
            ("carryover", self.carryover),
            ("inhibition", self.inhibition),
            ("final_score", self.final_score),
            ("learned_utility", self.learned_utility),
            ("adjusted_priority", self.adjusted_priority),
        ):
            if not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be between 0.0 and 1.0.")
        if not 0.0 <= self.base_priority <= 1.0:
            raise ValidationError("base_priority must be between 0.0 and 1.0.")
        if not -1.0 <= self.utility_adjustment <= 1.0:
            raise ValidationError("utility_adjustment must be between -1.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class WorkingMemoryItem:
    """One memory selected into the current working-memory workspace."""

    recall: RecallResult
    estimated_tokens: int
    transient_strength: float
    components: WorkingMemoryComponents
    rank: int
    reason: str
    chunk: WorkingMemoryChunk | None = None
    member_recalls: tuple[RecallResult, ...] = ()

    def __post_init__(self) -> None:
        if self.estimated_tokens < 0:
            raise ValidationError("estimated_tokens must not be negative.")
        if not math.isfinite(self.transient_strength):
            raise ValidationError("transient_strength must be finite.")
        if not 0.0 <= self.transient_strength <= 1.0:
            raise ValidationError("transient_strength must be between 0.0 and 1.0.")
        if self.rank <= 0:
            raise ValidationError("rank must be greater than zero.")

    @property
    def memory_kind(self) -> MemoryKind:
        return self.recall.memory_kind

    @property
    def memory(self) -> StoredEpisode | StoredSemanticMemory:
        return self.recall.memory

    @property
    def identity(self) -> MemoryIdentity:
        memory = self.recall.memory
        if isinstance(memory, StoredEpisode):
            return MemoryIdentity(
                memory_kind=MemoryKind.EPISODE,
                memory_key=memory.memory_key,
            )
        return MemoryIdentity(
            memory_kind=MemoryKind.SEMANTIC,
            memory_key=memory.memory_key,
        )

    @property
    def goal_relevance(self) -> float:
        return self.components.goal_relevance

    @property
    def selection_score(self) -> float:
        return self.components.final_score

    @property
    def inhibition_penalty(self) -> float:
        return self.components.inhibition


@dataclass(frozen=True, slots=True)
class WorkingMemorySnapshot:
    """Immutable working-memory workspace returned to the caller."""

    tenant_id: str
    subject_id: str | None
    goal: RetrievalCue
    items: tuple[WorkingMemoryItem, ...]
    created_at: datetime
    candidate_count: int
    selected_count: int
    estimated_prompt_tokens: int
    prompt_budget_tokens: int
    goal_filtered_count: int
    inhibited_count: int
    budget_skipped_count: int
    candidate_chunk_count: int = 0
    selected_chunk_count: int = 0
    chunks: tuple[WorkingMemoryChunk, ...] = ()

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if self.created_at.tzinfo is None:
            raise ValidationError("created_at must be timezone-aware.")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        if self.candidate_count < 0:
            raise ValidationError("candidate_count must not be negative.")
        if self.selected_count < 0:
            raise ValidationError("selected_count must not be negative.")
        if self.estimated_prompt_tokens < 0:
            raise ValidationError("estimated_prompt_tokens must not be negative.")
        if self.prompt_budget_tokens <= 0:
            raise ValidationError("prompt_budget_tokens must be greater than zero.")
        if self.goal_filtered_count < 0:
            raise ValidationError("goal_filtered_count must not be negative.")
        if self.inhibited_count < 0:
            raise ValidationError("inhibited_count must not be negative.")
        if self.budget_skipped_count < 0:
            raise ValidationError("budget_skipped_count must not be negative.")
        if self.candidate_chunk_count < 0:
            raise ValidationError("candidate_chunk_count must not be negative.")
        if self.selected_chunk_count < 0:
            raise ValidationError("selected_chunk_count must not be negative.")

    @property
    def recall_results(self) -> tuple[RecallResult, ...]:
        results: list[RecallResult] = []
        for item in self.items:
            if not item.member_recalls or item.chunk is None:
                results.append(item.recall)
                continue
            statements = [item.memory.statement]
            for recall in item.member_recalls:
                statement = recall.memory.statement
                if statement not in statements:
                    statements.append(statement)
            if item.chunk.serialized_text == " ".join(statements):
                results.extend(item.member_recalls)
            else:
                # Custom or legacy chunks may omit members. Only credit a
                # record when its entire statement is independently rendered.
                results.extend(
                    recall
                    for recall in item.member_recalls
                    if recall.memory.statement == item.chunk.serialized_text
                )
        return tuple(results)


class LearningOutcome(StrEnum):
    """Outcome label for memory-use feedback."""

    HELPFUL = "helpful"
    UNHELPFUL = "unhelpful"
    INCORRECT = "incorrect"


@dataclass(frozen=True, slots=True)
class MemoryFeedback:
    """Feedback for one memory identity within a learning event."""

    identity: MemoryIdentity
    outcome: LearningOutcome
    revision_key: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True, slots=True)
class LearningFeedback:
    """Application-supplied learning feedback for one task or evaluation."""

    tenant_id: str
    feedback_id: str
    items: tuple[MemoryFeedback, ...]
    occurred_at: datetime
    subject_id: str | None = None
    goal: RetrievalCue | None = None
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.feedback_id.strip():
            raise ValidationError("feedback_id must not be empty.")
        if not self.items:
            raise ValidationError("items must not be empty.")
        if self.occurred_at.tzinfo is None:
            raise ValidationError("occurred_at must be timezone-aware.")
        object.__setattr__(self, "occurred_at", self.occurred_at.astimezone(UTC))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        seen: set[MemoryIdentity] = set()
        for item in self.items:
            if item.identity in seen:
                raise ValidationError("items must not contain duplicate memory identities.")
            seen.add(item.identity)


@dataclass(frozen=True, slots=True)
class LearningConfig:
    """Configuration for learning, utility, and association behaviour."""

    enabled: bool = True
    utility_prior_positive: float = 1.0
    utility_prior_negative: float = 1.0
    incorrect_utility_weight: float = 1.0
    association_tau: float = 3.0
    minimum_association_coactivations: int = 2
    max_feedback_items: int = 64
    max_association_items_per_feedback: int = 8

    def __post_init__(self) -> None:
        if self.utility_prior_positive <= 0:
            raise ValidationError("utility_prior_positive must be greater than zero.")
        if self.utility_prior_negative <= 0:
            raise ValidationError("utility_prior_negative must be greater than zero.")
        if self.incorrect_utility_weight < 0:
            raise ValidationError("incorrect_utility_weight must not be negative.")
        if self.association_tau <= 0:
            raise ValidationError("association_tau must be greater than zero.")
        if self.minimum_association_coactivations <= 0:
            raise ValidationError("minimum_association_coactivations must be greater than zero.")
        if self.max_feedback_items <= 0:
            raise ValidationError("max_feedback_items must be greater than zero.")
        if self.max_association_items_per_feedback < 2:
            raise ValidationError("max_association_items_per_feedback must be at least 2.")
        if self.max_association_items_per_feedback > self.max_feedback_items:
            raise ValidationError(
                "max_association_items_per_feedback must not exceed max_feedback_items."
            )


@dataclass(frozen=True, slots=True)
class StoredMemoryLearningState:
    """Persisted learning counts for one memory in one context."""

    tenant_id: str
    context_key: str
    memory_kind: MemoryKind
    memory_key: str
    helpful_count: int
    unhelpful_count: int
    incorrect_count: int
    first_feedback_at: datetime
    last_feedback_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.context_key.strip():
            raise ValidationError("context_key must not be empty.")
        if not self.memory_key.strip():
            raise ValidationError("memory_key must not be empty.")
        for label, count in (
            ("helpful_count", self.helpful_count),
            ("unhelpful_count", self.unhelpful_count),
            ("incorrect_count", self.incorrect_count),
        ):
            if count < 0:
                raise ValidationError(f"{label} must not be negative.")
        for label, timestamp in (
            ("first_feedback_at", self.first_feedback_at),
            ("last_feedback_at", self.last_feedback_at),
            ("updated_at", self.updated_at),
        ):
            if timestamp.tzinfo is None:
                raise ValidationError(f"{label} must be timezone-aware.")
        object.__setattr__(self, "first_feedback_at", self.first_feedback_at.astimezone(UTC))
        object.__setattr__(self, "last_feedback_at", self.last_feedback_at.astimezone(UTC))
        object.__setattr__(self, "updated_at", self.updated_at.astimezone(UTC))

    @property
    def identity(self) -> MemoryIdentity:
        return MemoryIdentity(memory_kind=self.memory_kind, memory_key=self.memory_key)


@dataclass(frozen=True, slots=True)
class StoredMemoryAssociation:
    """Persisted learned association between two memories."""

    tenant_id: str
    left: MemoryIdentity
    right: MemoryIdentity
    coactivation_count: int
    first_reinforced_at: datetime
    last_reinforced_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if self.coactivation_count <= 0:
            raise ValidationError("coactivation_count must be greater than zero.")
        if self.left == self.right:
            raise ValidationError("left and right identities must differ.")
        for label, value in (
            ("first_reinforced_at", self.first_reinforced_at),
            ("last_reinforced_at", self.last_reinforced_at),
            ("updated_at", self.updated_at),
        ):
            if value.tzinfo is None:
                raise ValidationError(f"{label} must be timezone-aware.")
        object.__setattr__(self, "first_reinforced_at", self.first_reinforced_at.astimezone(UTC))
        object.__setattr__(self, "last_reinforced_at", self.last_reinforced_at.astimezone(UTC))
        object.__setattr__(self, "updated_at", self.updated_at.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class LearnedAssociation:
    """Algorithm-facing learned association with derived strength."""

    left: MemoryIdentity
    right: MemoryIdentity
    strength: float
    coactivation_count: int

    def __post_init__(self) -> None:
        if self.left == self.right:
            raise ValidationError("left and right identities must differ.")
        if not 0.0 <= self.strength <= 1.0:
            raise ValidationError("strength must be between 0.0 and 1.0.")
        if self.coactivation_count <= 0:
            raise ValidationError("coactivation_count must be greater than zero.")


@dataclass(frozen=True, slots=True)
class LearningPlan:
    """Immutable plan produced by a learning processor."""

    feedback_id: str
    feedback_fingerprint: str
    tenant_id: str
    subject_id: str | None
    context_key: str
    occurred_at: datetime
    items: tuple[MemoryFeedback, ...]
    association_pairs: tuple[tuple[MemoryIdentity, MemoryIdentity], ...]
    association_items_skipped: int
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not self.feedback_id.strip():
            raise ValidationError("feedback_id must not be empty.")
        if not self.feedback_fingerprint.strip():
            raise ValidationError("feedback_fingerprint must not be empty.")
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if not self.context_key.strip():
            raise ValidationError("context_key must not be empty.")
        if self.occurred_at.tzinfo is None:
            raise ValidationError("occurred_at must be timezone-aware.")
        if not self.items:
            raise ValidationError("items must not be empty.")
        if self.association_items_skipped < 0:
            raise ValidationError("association_items_skipped must not be negative.")
        object.__setattr__(self, "occurred_at", self.occurred_at.astimezone(UTC))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True, slots=True)
class LearningWriteResult:
    """Outcome of applying a learning plan to storage."""

    created: bool
    unchanged: bool
    helpful: int
    unhelpful: int
    incorrect: int
    associations_reinforced: int


@dataclass(frozen=True, slots=True)
class LearningResult:
    """Public outcome of Memory.learn()."""

    created: bool = False
    unchanged: bool = False
    helpful: int = 0
    unhelpful: int = 0
    incorrect: int = 0
    memories_reinforced: int = 0
    associations_reinforced: int = 0
    association_items_skipped: int = 0
    reactivated: int = 0


@dataclass(frozen=True, slots=True)
class MetamemoryConfig:
    """Configuration for read-only metamemory assessment."""

    enabled: bool = True
    candidate_pool_size: int = 50
    max_report_items: int = 8
    low_cue_coverage_threshold: float = 0.40
    low_retrieval_strength_threshold: float = 0.40
    low_evidence_confidence_threshold: float = 0.50
    semantic_conflict_threshold: float = 0.25
    provenance_diversity_tau: float = 3.0
    low_provenance_diversity_threshold: float = 0.30
    forgetting_pressure_threshold: float = 0.70
    low_learned_utility_threshold: float = 0.35
    freshness_half_life_seconds: float | None = None
    stale_evidence_threshold: float = 0.25
    missing_knowledge_coverage_threshold: float = 0.35
    missing_knowledge_strength_threshold: float = 0.45
    context_underspecified_margin: float = 0.0
    high_interference_pressure_threshold: float = 0.50

    def __post_init__(self) -> None:
        if self.candidate_pool_size <= 0:
            raise ValidationError("candidate_pool_size must be greater than zero.")
        if self.max_report_items <= 0:
            raise ValidationError("max_report_items must be greater than zero.")
        if self.max_report_items > self.candidate_pool_size:
            raise ValidationError("max_report_items must not exceed candidate_pool_size.")
        for label, threshold in (
            ("low_cue_coverage_threshold", self.low_cue_coverage_threshold),
            ("low_retrieval_strength_threshold", self.low_retrieval_strength_threshold),
            ("low_evidence_confidence_threshold", self.low_evidence_confidence_threshold),
            ("semantic_conflict_threshold", self.semantic_conflict_threshold),
            ("low_provenance_diversity_threshold", self.low_provenance_diversity_threshold),
            ("forgetting_pressure_threshold", self.forgetting_pressure_threshold),
            ("low_learned_utility_threshold", self.low_learned_utility_threshold),
            ("stale_evidence_threshold", self.stale_evidence_threshold),
            ("missing_knowledge_coverage_threshold", self.missing_knowledge_coverage_threshold),
            ("missing_knowledge_strength_threshold", self.missing_knowledge_strength_threshold),
            ("context_underspecified_margin", self.context_underspecified_margin),
            (
                "high_interference_pressure_threshold",
                self.high_interference_pressure_threshold,
            ),
        ):
            if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")
        if not math.isfinite(self.provenance_diversity_tau) or self.provenance_diversity_tau <= 0:
            raise ValidationError("provenance_diversity_tau must be finite and greater than zero.")
        if self.freshness_half_life_seconds is not None:
            if (
                not math.isfinite(self.freshness_half_life_seconds)
                or self.freshness_half_life_seconds <= 0
            ):
                raise ValidationError(
                    "freshness_half_life_seconds must be finite and greater than zero."
                )


class MemoryAssessmentFlag(StrEnum):
    """Deterministic diagnostic flags for memory assessment."""

    NO_RETRIEVED_MEMORY = "no_retrieved_memory"
    LOW_CUE_COVERAGE = "low_cue_coverage"
    LOW_RETRIEVAL_STRENGTH = "low_retrieval_strength"
    LOW_EVIDENCE_CONFIDENCE = "low_evidence_confidence"
    CONFLICTING_SEMANTIC_MEMORY = "conflicting_semantic_memory"
    LOW_PROVENANCE_DIVERSITY = "low_provenance_diversity"
    HIGH_FORGETTING_PRESSURE = "high_forgetting_pressure"
    LOW_LEARNED_UTILITY = "low_learned_utility"
    STALE_EVIDENCE = "stale_evidence"
    MISSING_KNOWLEDGE = "missing_knowledge"
    BUDGET_CONSTRAINED = "budget_constrained"
    EVIDENCE_NOT_DELIVERED = "evidence_not_delivered"
    RELATED_EVIDENCE_UNRESOLVED = "related_evidence_unresolved"
    COMPETING_MEMORIES = "competing_memories"
    HIGH_INTERFERENCE = "high_interference"
    RETRIEVAL_INHIBITION_ACTIVE = "retrieval_inhibition_active"


@dataclass(frozen=True, slots=True)
class MetamemorySignals:
    """Aggregate metamemory signals for a retrieval assessment."""

    cue_coverage: float
    top_retrieval_strength: float
    mean_retrieval_strength: float
    evidence_confidence: float | None
    semantic_conflict: float
    provenance_diversity: float
    forgetting_pressure: float | None
    learned_utility: float | None
    freshness: float | None

    def __post_init__(self) -> None:
        for label, value in (
            ("cue_coverage", self.cue_coverage),
            ("top_retrieval_strength", self.top_retrieval_strength),
            ("mean_retrieval_strength", self.mean_retrieval_strength),
            ("semantic_conflict", self.semantic_conflict),
            ("provenance_diversity", self.provenance_diversity),
        ):
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValidationError(f"{label} must be finite and between 0.0 and 1.0.")
        for label, optional_value in (
            ("evidence_confidence", self.evidence_confidence),
            ("forgetting_pressure", self.forgetting_pressure),
            ("learned_utility", self.learned_utility),
            ("freshness", self.freshness),
        ):
            if optional_value is not None and (
                not math.isfinite(optional_value) or not 0.0 <= optional_value <= 1.0
            ):
                raise ValidationError(f"{label} must be None or finite between 0.0 and 1.0.")


@dataclass(frozen=True, slots=True)
class MetamemoryItem:
    """Per-memory metamemory diagnostics for one recalled candidate."""

    recall: RecallResult
    cue_relevance: float
    evidence_confidence: float
    semantic_conflict: float
    observation_count: int
    evidence_at: datetime
    evidence_age_seconds: float
    retention_score: float
    forgetting_pressure: float
    learned_utility: float | None

    def __post_init__(self) -> None:
        if not math.isfinite(self.cue_relevance) or not 0.0 <= self.cue_relevance <= 1.0:
            raise ValidationError("cue_relevance must be finite and between 0.0 and 1.0.")
        if (
            not math.isfinite(self.evidence_confidence)
            or not 0.0 <= self.evidence_confidence <= 1.0
        ):
            raise ValidationError("evidence_confidence must be finite and between 0.0 and 1.0.")
        if not math.isfinite(self.semantic_conflict) or not 0.0 <= self.semantic_conflict <= 1.0:
            raise ValidationError("semantic_conflict must be finite and between 0.0 and 1.0.")
        if self.observation_count < 0:
            raise ValidationError("observation_count must not be negative.")
        if self.evidence_at.tzinfo is None:
            raise ValidationError("evidence_at must be timezone-aware.")
        if not math.isfinite(self.evidence_age_seconds) or self.evidence_age_seconds < 0:
            raise ValidationError("evidence_age_seconds must be finite and non-negative.")
        if not math.isfinite(self.retention_score) or not 0.0 <= self.retention_score <= 1.0:
            raise ValidationError("retention_score must be finite and between 0.0 and 1.0.")
        if (
            not math.isfinite(self.forgetting_pressure)
            or not 0.0 <= self.forgetting_pressure <= 1.0
        ):
            raise ValidationError("forgetting_pressure must be finite and between 0.0 and 1.0.")
        if self.learned_utility is not None and (
            not math.isfinite(self.learned_utility) or not 0.0 <= self.learned_utility <= 1.0
        ):
            raise ValidationError("learned_utility must be None or finite between 0.0 and 1.0.")

    @property
    def identity(self) -> MemoryIdentity:
        memory = self.recall.memory
        if isinstance(memory, StoredEpisode):
            return MemoryIdentity(memory_kind=MemoryKind.EPISODE, memory_key=memory.memory_key)
        return MemoryIdentity(memory_kind=MemoryKind.SEMANTIC, memory_key=memory.memory_key)

    @property
    def memory(self) -> StoredEpisode | StoredSemanticMemory:
        return self.recall.memory


@dataclass(frozen=True, slots=True)
class MemoryAssessment:
    """Immutable read-only assessment of retrieved memory state."""

    tenant_id: str
    subject_id: str | None
    query: RetrievalCue
    goal: RetrievalCue
    assessed_at: datetime
    valid_at: datetime | None
    signals: MetamemorySignals
    flags: tuple[MemoryAssessmentFlag, ...]
    items: tuple[MetamemoryItem, ...]
    retrieved_count: int
    episode_count: int
    semantic_count: int
    contested_count: int
    historical_revision_count: int
    distinct_observation_count: int
    helpful_feedback_count: int
    unhelpful_feedback_count: int
    incorrect_feedback_count: int
    newest_evidence_at: datetime | None
    oldest_evidence_at: datetime | None
    context: RetrievalContextDiagnostics | None = None
    interference: RetrievalInterferenceObservability | None = None

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if self.assessed_at.tzinfo is None:
            raise ValidationError("assessed_at must be timezone-aware.")
        if self.valid_at is not None and self.valid_at.tzinfo is None:
            raise ValidationError("valid_at must be timezone-aware.")
        if self.retrieved_count < 0:
            raise ValidationError("retrieved_count must not be negative.")
        if self.episode_count < 0:
            raise ValidationError("episode_count must not be negative.")
        if self.semantic_count < 0:
            raise ValidationError("semantic_count must not be negative.")
        if self.contested_count < 0:
            raise ValidationError("contested_count must not be negative.")
        if self.historical_revision_count < 0:
            raise ValidationError("historical_revision_count must not be negative.")
        if self.distinct_observation_count < 0:
            raise ValidationError("distinct_observation_count must not be negative.")
        for label, count in (
            ("helpful_feedback_count", self.helpful_feedback_count),
            ("unhelpful_feedback_count", self.unhelpful_feedback_count),
            ("incorrect_feedback_count", self.incorrect_feedback_count),
        ):
            if count < 0:
                raise ValidationError(f"{label} must not be negative.")


@dataclass(frozen=True, slots=True)
class MemoryProcessingResult:
    """Outcome of explicit observation-to-memory processing."""

    tenant_id: str
    subject_id: str | None
    processed_at: datetime
    episodes: EpisodeEncodingResult
    semantics: SemanticConsolidationResult

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if self.processed_at.tzinfo is None:
            raise ValidationError("processed_at must be timezone-aware.")
        object.__setattr__(self, "processed_at", self.processed_at.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class MemoryContext:
    """Provider-neutral memory context prepared for external reasoning."""

    tenant_id: str
    subject_id: str | None
    query: RetrievalCue
    goal: RetrievalCue
    prepared_at: datetime
    valid_at: datetime | None
    working_memory: WorkingMemorySnapshot
    assessment: MemoryAssessment

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise ValidationError("tenant_id must not be empty.")
        if self.prepared_at.tzinfo is None:
            raise ValidationError("prepared_at must be timezone-aware.")
        object.__setattr__(self, "prepared_at", self.prepared_at.astimezone(UTC))
        if self.valid_at is not None and self.valid_at.tzinfo is None:
            raise ValidationError("valid_at must be timezone-aware.")
        if self.working_memory.tenant_id != self.tenant_id:
            raise ValidationError("working_memory.tenant_id must match tenant_id.")
        if self.assessment.tenant_id != self.tenant_id:
            raise ValidationError("assessment.tenant_id must match tenant_id.")
        if self.working_memory.subject_id != self.subject_id:
            raise ValidationError("working_memory.subject_id must match subject_id.")
        if self.assessment.subject_id != self.subject_id:
            raise ValidationError("assessment.subject_id must match subject_id.")
        if self.assessment.valid_at != self.valid_at:
            raise ValidationError("assessment.valid_at must match valid_at.")
        if self.working_memory.goal != self.goal:
            raise ValidationError("working_memory.goal must match goal.")
        if self.assessment.query != self.query:
            raise ValidationError("assessment.query must match query.")
        if self.assessment.goal != self.goal:
            raise ValidationError("assessment.goal must match goal.")
        if self.working_memory.created_at != self.prepared_at:
            raise ValidationError("working_memory.created_at must match prepared_at.")
        if self.assessment.assessed_at != self.prepared_at:
            raise ValidationError("assessment.assessed_at must match prepared_at.")

    @property
    def items(self) -> tuple[WorkingMemoryItem, ...]:
        return self.working_memory.items

    @property
    def recall_results(self) -> tuple[RecallResult, ...]:
        return self.working_memory.recall_results

    @property
    def estimated_tokens(self) -> int:
        return self.working_memory.estimated_prompt_tokens

    @property
    def prompt_budget_tokens(self) -> int:
        return self.working_memory.prompt_budget_tokens

    def render(self) -> str:
        """Return a deterministic plain-text rendering of selected working-memory items."""
        return _render_working_memory(self.items)


def _render_working_memory(items: Sequence[WorkingMemoryItem]) -> str:
    if not items:
        return ""
    lines = ["Relevant memory:", ""]
    for item in items:
        text = item.chunk.serialized_text if item.chunk is not None else item.memory.statement
        lines.append(f"- {text.replace(chr(10), chr(10) + '  ')}")
    return "\n".join(lines)


# Source-aware diagnostics are independent of retrieval and cognitive state.
class SemanticKnowledgeState(StrEnum):
    INDETERMINATE = "indeterminate"
    CONTESTED = "contested"
    KNOWN = "known"
    WITHDRAWN = "withdrawn"
    HISTORICAL_ONLY = "historical_only"
    UNKNOWN = "unknown"


class SemanticRevisionViewState(StrEnum):
    VISIBLE_CURRENT = "visible_current"
    VISIBLE_HISTORICAL = "visible_historical"
    WITHDRAWN = "withdrawn"
    PENDING_EFFECTIVE = "pending_effective"
    INDETERMINATE = "indeterminate"


class SourceConflictState(StrEnum):
    NONE_OBSERVED = "none_observed"
    SEMANTIC_CONFLICT = "semantic_conflict"
    INDETERMINATE = "indeterminate"


class SourceIndependenceState(StrEnum):
    UNKNOWN = "unknown"


class DecisionHistoryAvailability(StrEnum):
    UNAVAILABLE = "unavailable"


class SourceCurrentnessBasis(StrEnum):
    STORE_VIEW_AT_INSPECTION = "store_view_at_inspection"


class SourceAssessmentReason(StrEnum):
    NO_EVIDENCE = "no_evidence"
    SOURCE_UNAVAILABLE = "source_unavailable"
    REVISION_UNAVAILABLE = "revision_unavailable"
    LOCATOR_MISSING = "locator_missing"
    RELATION_UNAVAILABLE = "relation_unavailable"
    EVIDENCE_TRUNCATED = "evidence_truncated"
    INVENTORY_TRUNCATED = "inventory_truncated"
    LEGACY_HISTORY_INCOMPLETE = "legacy_history_incomplete"
    TEMPORAL_HISTORY_UNAVAILABLE = "temporal_history_unavailable"
    TRANSITION_ATTRIBUTION_UNAVAILABLE = "transition_attribution_unavailable"
    SOURCE_REVISION_SUPERSEDED = "source_revision_superseded"
    SOURCE_CURRENTNESS_UNKNOWN = "source_currentness_unknown"
    SEMANTIC_CONTESTED = "semantic_contested"
    CROSS_SOURCE_DISAGREEMENT = "cross_source_disagreement"
    FACT_WITHDRAWN = "fact_withdrawn"
    HISTORICAL_ONLY = "historical_only"
    PENDING_EFFECTIVE = "pending_effective"
    DECISION_HISTORY_UNAVAILABLE = "decision_history_unavailable"
    INSPECTION_CAPABILITY_UNAVAILABLE = "inspection_capability_unavailable"


class SemanticDecisionOperation(StrEnum):
    ADMIT = "admit"
    REPLACE = "replace"
    WITHDRAW = "withdraw"


class SemanticDecisionOutcome(StrEnum):
    APPLIED = "applied"
    ALREADY_APPLIED = "already_applied"
    DEFERRED = "deferred"
    INVALID = "invalid"


class SemanticDecisionReason(StrEnum):
    AUTHORITY_COMPETES_WITH_CURRENT = "authority_competes_with_current"
    COMPETING_AUTHORITY_CLAIMS = "competing_authority_claims"
    READMISSION_AFTER_WITHDRAWAL = "readmission_after_withdrawal"
    TARGET_UNAVAILABLE = "target_unavailable"
    TARGET_NOT_UNIQUE_CURRENT = "target_not_unique_current"
    TARGET_CONTESTED = "target_contested"
    COMPETING_CORRECTIONS = "competing_corrections"
    COMPETING_WITHDRAWALS = "competing_withdrawals"
    REPLACE_WITHDRAW_CONFLICT = "replace_withdraw_conflict"
    AUTHORITY_REQUIRED = "authority_required"
    MALFORMED_DECLARATION = "malformed_declaration"
    EXACT_REVISION_UNAVAILABLE = "exact_revision_unavailable"
    STALE_OR_DELETED_AUTHORIZING_SOURCE = "stale_or_deleted_authorizing_source"
    WRONG_SLOT = "wrong_slot"
    UNSUPPORTED_CARDINALITY = "unsupported_cardinality"
    SAME_CLAIM_REPLACEMENT = "same_claim_replacement"
    INVALID_EFFECTIVE_TIME = "invalid_effective_time"
    TARGET_ALREADY_CLOSED = "target_already_closed"
    APPLIED = "applied"
    ALREADY_APPLIED = "already_applied"


def _source_positive_limit(value: int, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{label} must be a positive integer.")


def _source_scope(tenant_id: str, timestamp: datetime, valid_at: datetime | None = None) -> None:
    if not isinstance(tenant_id, str) or not tenant_id.strip():
        raise ValidationError("tenant_id must not be empty.")
    for value in (timestamp, valid_at):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValidationError("Source assessment times must be timezone-aware.")


def _source_tuple_fields(instance: Any, names: tuple[str, ...]) -> None:
    for name in names:
        object.__setattr__(instance, name, tuple(getattr(instance, name)))


@dataclass(frozen=True, slots=True)
class EvidenceQuality:
    """Occurrence coverage, never factual confidence or source independence.

    Semantic support/contradiction relations are applicable to semantic references
    only. Direct episode evidence contributes to not-applicable coverage instead.
    ``relation_coverage_complete`` is None when there are no semantic references.
    """

    referenced_count: int
    returned_count: int
    revision_resolved_count: int
    locator_present_count: int
    relation_known_count: int
    relation_applicable_count: int
    relation_not_applicable_count: int
    distinct_source_count: int

    def __post_init__(self) -> None:
        values = (
            self.referenced_count,
            self.returned_count,
            self.revision_resolved_count,
            self.locator_present_count,
            self.relation_known_count,
            self.relation_applicable_count,
            self.relation_not_applicable_count,
            self.distinct_source_count,
        )
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in values):
            raise ValidationError("Evidence counts must be non-negative integers.")
        if not (
            self.locator_present_count
            <= self.revision_resolved_count
            <= self.returned_count
            <= self.referenced_count
            and self.relation_known_count
            <= min(self.returned_count, self.relation_applicable_count)
            and self.relation_applicable_count + self.relation_not_applicable_count
            == self.referenced_count
            and self.distinct_source_count <= self.revision_resolved_count
        ):
            raise ValidationError("Evidence coverage counts are inconsistent.")

    @property
    def has_evidence(self) -> bool:
        return self.referenced_count > 0

    @property
    def is_truncated(self) -> bool:
        return self.returned_count < self.referenced_count

    @property
    def revision_coverage_complete(self) -> bool:
        return self.revision_resolved_count == self.referenced_count

    @property
    def locator_coverage_complete(self) -> bool:
        return self.locator_present_count == self.referenced_count

    @property
    def relation_coverage_complete(self) -> bool | None:
        if self.relation_applicable_count == 0:
            return None
        return self.relation_known_count == self.relation_applicable_count


@dataclass(frozen=True, slots=True)
class SourceCurrentness:
    latest_count: int
    older_revision_count: int
    unknown_count: int
    basis: SourceCurrentnessBasis = SourceCurrentnessBasis.STORE_VIEW_AT_INSPECTION
    is_truncated: bool = False

    def __post_init__(self) -> None:
        for value in (self.latest_count, self.older_revision_count, self.unknown_count):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValidationError("Currentness counts must be non-negative integers.")

    @property
    def is_complete(self) -> bool:
        return self.unknown_count == 0 and not self.is_truncated


@dataclass(frozen=True, slots=True)
class SourceMemoryItem:
    memory_identity: MemoryIdentity
    representation: MemoryProvenanceRepresentation
    revision_key: str | None
    quality: EvidenceQuality
    currentness: SourceCurrentness
    promotion: SemanticPromotion | None


@dataclass(frozen=True, slots=True)
class SourceMemoryAssessment:
    tenant_id: str
    subject_id: str | None
    assessed_at: datetime
    valid_at: datetime | None
    provenance: ContextProvenance
    items: tuple[SourceMemoryItem, ...]
    quality: EvidenceQuality
    reasons: tuple[SourceAssessmentReason, ...]

    def __post_init__(self) -> None:
        _source_scope(self.tenant_id, self.assessed_at, self.valid_at)
        _source_tuple_fields(self, ("items", "reasons"))


@dataclass(frozen=True, slots=True)
class SemanticSlotQuery:
    subject_entity_id: str | None
    predicate: str
    qualifiers: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not isinstance(self.predicate, str) or not self.predicate.strip():
            raise ValidationError("predicate must not be empty.")
        if self.subject_entity_id is not None and (
            not isinstance(self.subject_entity_id, str) or not self.subject_entity_id.strip()
        ):
            raise ValidationError("subject_entity_id must be None or a non-empty string.")
        if not isinstance(self.qualifiers, Mapping) or any(
            not isinstance(k, str)
            or not k.strip()
            or not isinstance(v, (str, int, float, bool, type(None)))
            or (isinstance(v, float) and not math.isfinite(v))
            for k, v in self.qualifiers.items()
        ):
            raise ValidationError("qualifiers must map non-empty strings to finite scalar values.")
        object.__setattr__(self, "qualifiers", MappingProxyType(dict(self.qualifiers)))


@dataclass(frozen=True, slots=True)
class SourceInspectionLimits:
    max_revisions: int = 128
    max_relations: int = 256
    max_evidence: int = 256

    def __post_init__(self) -> None:
        for label in ("max_revisions", "max_relations", "max_evidence"):
            _source_positive_limit(getattr(self, label), label)


@dataclass(frozen=True, slots=True)
class SourceConflictAssessment:
    state: SourceConflictState
    conflicting_revision_keys: tuple[str, ...]
    distinct_supporting_sources: int
    distinct_contradicting_sources: int
    cross_source_disagreement: bool | None
    is_complete: bool
    independence: SourceIndependenceState = SourceIndependenceState.UNKNOWN

    def __post_init__(self) -> None:
        _source_tuple_fields(self, ("conflicting_revision_keys",))
        if self.distinct_supporting_sources < 0 or self.distinct_contradicting_sources < 0:
            raise ValidationError("Source counts must not be negative.")


@dataclass(frozen=True, slots=True)
class SemanticTransitionAssessment:
    relation: SemanticUpdateRelation
    predecessor_revision_key: str
    successor_revision_key: str
    effective_at: datetime | None
    knowledge_at: datetime | None
    asserting_evidence: ObservationRevisionIdentity | None

    def __post_init__(self) -> None:
        for value in (self.effective_at, self.knowledge_at):
            if value is not None and (value.tzinfo is None or value.utcoffset() is None):
                raise ValidationError("Transition times must be timezone-aware.")
        if not self.predecessor_revision_key.strip() or not self.successor_revision_key.strip():
            raise ValidationError("Transition keys must not be empty.")


@dataclass(frozen=True, slots=True)
class SemanticRevisionAssessment:
    memory_identity: MemoryIdentity
    revision_key: str
    projected_status: SemanticMemoryStatus | None
    view_state: SemanticRevisionViewState
    valid_from: datetime | None
    valid_until: datetime | None
    sources: tuple[SourceEvidence, ...]
    quality: EvidenceQuality
    currentness: SourceCurrentness
    promotion: SemanticPromotion | None
    transitions: tuple[SemanticTransitionAssessment, ...]
    historical_attribution_complete: bool

    def __post_init__(self) -> None:
        if not self.revision_key.strip():
            raise ValidationError("revision_key must not be empty.")
        _source_tuple_fields(self, ("sources", "transitions"))
        _validate_temporal_validity(valid_from=self.valid_from, valid_until=self.valid_until)


@dataclass(frozen=True, slots=True)
class SemanticSlotAssessment:
    tenant_id: str
    subject_id: str | None
    slot_key: str
    assessed_at: datetime
    valid_at: datetime | None
    state: SemanticKnowledgeState
    conflict: SourceConflictAssessment
    revisions: tuple[SemanticRevisionAssessment, ...]
    quality: EvidenceQuality
    inventory_complete: bool
    reasons: tuple[SourceAssessmentReason, ...]
    decision_history: DecisionHistoryAvailability = DecisionHistoryAvailability.UNAVAILABLE

    def __post_init__(self) -> None:
        _source_scope(self.tenant_id, self.assessed_at, self.valid_at)
        if not self.slot_key.strip():
            raise ValidationError("slot_key must not be empty.")
        _source_tuple_fields(self, ("revisions", "reasons"))


@dataclass(frozen=True, slots=True)
class SemanticSlotRecords:
    """Bounded storage input, never returned as a source-assessment payload."""

    memories: tuple[StoredSemanticMemory, ...] = ()
    revisions: tuple[StoredSemanticRevision, ...] = ()
    relations: tuple[SemanticRevisionRelation, ...] = ()
    memories_overflow: bool = False
    revisions_overflow: bool = False
    relations_overflow: bool = False

    def __post_init__(self) -> None:
        _source_tuple_fields(self, ("memories", "revisions", "relations"))

    @property
    def is_complete(self) -> bool:
        return not (self.memories_overflow or self.revisions_overflow or self.relations_overflow)


@dataclass(frozen=True, slots=True)
class SemanticDiagnosticsConfig:
    enabled: bool = False
    max_items: int = 128

    def __post_init__(self) -> None:
        if not isinstance(self.enabled, bool):
            raise ValidationError("enabled must be boolean.")
        _source_positive_limit(self.max_items, "max_items")


@dataclass(frozen=True, slots=True)
class SemanticDecision:
    operation: SemanticDecisionOperation
    outcome: SemanticDecisionOutcome
    reasons: tuple[SemanticDecisionReason, ...]
    slot_key: str | None = None
    claim_key: str | None = None
    target_revision_key: str | None = None
    resulting_revision_key: str | None = None
    asserting_evidence: ObservationRevisionIdentity | None = None
    effective_at: datetime | None = None

    def __post_init__(self) -> None:
        _source_tuple_fields(self, ("reasons",))
        if not self.reasons:
            raise ValidationError("Decision reasons must not be empty.")
        if self.effective_at is not None and (
            self.effective_at.tzinfo is None or self.effective_at.utcoffset() is None
        ):
            raise ValidationError("effective_at must be timezone-aware.")


@dataclass(frozen=True, slots=True)
class SemanticDecisionReport:
    tenant_id: str
    subject_id: str | None
    evaluated_at: datetime
    authority_evaluated: bool
    corrections_evaluated: bool
    items: tuple[SemanticDecision, ...]
    total_decisions: int
    is_truncated: bool
    diagnostics_complete: bool

    def __post_init__(self) -> None:
        _source_scope(self.tenant_id, self.evaluated_at)
        _source_tuple_fields(self, ("items",))
        if self.total_decisions < len(self.items) or self.is_truncated != (
            self.total_decisions > len(self.items)
        ):
            raise ValidationError("Decision report counts are inconsistent.")
