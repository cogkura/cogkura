# Configuration reference (0.16.x)

Cogkura exposes two primary configuration dataclasses on `Memory(...)`: `ActivationConfig` and `WorkingMemoryConfig`. Defaults are defined in [`src/cogkura/models.py`](../src/cogkura/models.py).

## Retrieval stages

Understanding configuration requires separating stages:

```text
candidate → returned → admitted → recalled → chunked → selected → rendered
```

- **candidate**: all episodic and semantic memories considered for a query.
- **returned**: rows that pass recall inspection dispositions for the query.
- **admitted**: soft paths (`SEMANTIC_CURRENT_ADMISSION`, slot admission) that bypass `retrieval_threshold` without boosting rank.
- **recalled**: ranked `RecallResult` list from `Memory.recall()`.
- **chunked**: `WorkingMemoryChunk` groups formed after recall (when `enable_chunking=True`).
- **selected**: chunks that fit `max_items` and token budget.
- **rendered**: `MemoryContext.render()` text shown to downstream reasoning.

`inspect_recall()` explains admission; `prepare_context()` explains selection. They are separate calls.

## Temporal intent on a retrieval cue

Plain text and `TemporalRetrievalIntent.UNSPECIFIED` retain the 0.20.4
temporal interpretation. To ask for evidence about workflow ordering, supply
a neutral action cue. For example, an episode containing “Synthetic releases
use a staging gate before deployment” can inform the following request.

```python
from cogkura import RetrievalCue, TemporalRetrievalIntent

cue = RetrievalCue(
    text="What gate do synthetic releases use?",
    temporal_intent=TemporalRetrievalIntent.WORKFLOW_ORDER,
)
context = await memory.prepare_context(cue, tenant_id="example", subject_id="repo")
```

Core assesses the relevant episodes in its bounded pool. Conflicting or
insufficient evidence retains `MISSING_KNOWLEDGE`. A cue containing
`before` follows the existing historical path with either intent. Snapshots,
current-state questions and structured semantic slots retain their semantic
requirements. Callers can inspect the returned evidence and its provenance.

## Stable public knobs

| Knob | Default | Role |
|------|---------|------|
| `retrieval_threshold` | `-3.0` | ACT-R floor for declarative recall |
| `context_reinstatement_weight` | `0.50` | Bounded episodic boost (`0.25` smallest tested effect; `0.50` operational default) |
| `semantic_context_reinstatement_weight` | `0.25` | Bounded semantic boost relative to episodic default (`0` disables contribution) |
| `max_items` | `8` | Maximum **chunks** when chunking is enabled |
| `max_prompt_tokens` | `2048` | Working-memory token budget |
| `enable_chunking` | `true` | Chunk-based selection vs item-level |
| `enable_structured_relationships` | `true` | Traverse `metadata["relationships"]` at recall |

Application integration:

- `prepare_context(..., prompt_budget_tokens=...)` overrides WM token budget per call.
- `recall(..., valid_at=..., as_of=...)` sets validity time vs cognitive evaluation time.

Both context weights are **engineering calibration parameters** within Cogkura's activation model, not cognitive-science constants. See [`findings/0.16.2-context-reinstatement-calibration.md`](findings/0.16.2-context-reinstatement-calibration.md) and [`findings/0.16.3-semantic-context-calibration.md`](findings/0.16.3-semantic-context-calibration.md).

## Advanced public knobs

### Activation (`ActivationConfig`)

| Knob | Default | Role |
|------|---------|------|
| `context_reinstatement_weight` | `0.50` | Episodic activation boost from context match (`R=M×V`, `C=λ×R`); `0` keeps diagnostics only |
| `semantic_context_reinstatement_weight` | `0.25` | Semantic activation boost from SUPPORT episode contexts (`Rₛ=ΣRⱼ/K`, `Cₛ=λsem×Rₛ`); `0` keeps diagnostics only |
| `semantic_soft_admission_floor` | `-4.0` | Lexical soft-admission floor (not required for current admission) |
| `max_soft_admitted_semantics` | `8` | Cap on soft-admitted semantics |
| `semantic_current_min_relevance` | `0.06` | Combined relevance gate for current admission |
| `contextual_association_min_relevance` | `0.06` | Associative bridge gate |
| `semantic_relationship_min_relevance` | `0.06` | Structured relationship gate |
| `association_seed_min_relevance` | `0.15` | Seed selection for contextual association |
| `max_association_seeds` | `5` | Association seed cap |
| `max_relationship_hops` | `2` | Relationship traversal depth |
| `relationship_default_weight` | `0.4` | Default edge weight |
| `relationship_type_weights` | map | Per-relation weights (`is_a`, `part_of`, …) |
| `enable_entity_slot_admission` | `true` | Entity-based slot soft admission |
| `force_slot_admission` | `false` | Debug override for slot admission |
| `current_state_weight` | `0.5` | Current-state activation bias |
| `minimum_goal_relevance` | n/a | WM only — see below |

See [`docs/declarative-activation.md`](declarative-activation.md) for the full activation surface.

### Metamemory (`MetamemoryConfig`)

| Knob | Default | Role |
|------|---------|------|
| `context_underspecified_margin` | `0.0` | Inspect/metamemory classification only: top-two context-strength margin at or below this value → `context_underspecified` when ≥2 comparable candidates match (`0.0` = exact ties) |
| `high_interference_pressure_threshold` | `0.50` | Classification only: transient directional pressure at or above this value sets `HIGH_INTERFERENCE`. Threshold suppression sets the flag even below this value. It does not change interference |

Contextual metamemory is observational. It does not change activation, ranking, or working-memory selection. Canonical discrimination for context is `inspect_recall`; `assess_memory.context` uses the narrower recall pool. Query-level interference observability is different: `inspect_recall().interference` and `assess_memory().interference` share the pre-threshold discrimination set.

### Competition (`CompetitionConfig`)

| Knob | Default | Role |
|------|---------|------|
| `enabled` | `true` | Master switch; `false` omits all competition diagnostics |
| `minimum_strength` | `0.45` | Drop pairs below this competition strength |
| `max_competitors_per_candidate` | `8` | Bounded competitors per inspect candidate |
| `same_slot_strength` | `0.95` | Relationship strength when `slot_key` matches |
| `same_predicate_strength` | `0.80` | Relationship strength for compatible subject + same predicate |
| `entity_overlap_weight` | `0.20` | Moderate overlap component |
| `feature_overlap_weight` | `0.30` | Moderate overlap component |
| `apply_interference` | `false` | When `true` with `enabled=true`, apply bounded transient negative activation on `rank()` and `inspect()` |
| `minimum_behavioral_strength` | `0.60` | Behavioural eligibility floor for interference (must be `>= minimum_strength`) |
| `minimum_behavioral_cue_fit` | `0.40` | Minimum candidate and competitor cue-fit for behavioural eligibility |
| `proactive_weight` | `0.20` | Engineering calibration for proactive noisy-OR penalty |
| `retroactive_weight` | `0.20` | Engineering calibration for retroactive noisy-OR penalty |

With default `apply_interference=false`, competition remains diagnostic-only (as in `0.17.0`); eligibility reasons are still attached when `enabled=true`. When `apply_interference=true`, recall activation, score, and order may change from **behaviourally eligible** pairs only; explicit semantic admission from pre-interference activation is preserved. As of `0.17.6`, same-slot and same-subject/same-predicate pairs compare relationship strength with `minimum_behavioral_strength`, and episodes can inherit one shared active support slot. Cue fit remains a separate gate. Transient interference is retained.

### Inhibition (`InhibitionConfig`)

Recording is off by default. Enabling it requires `CompetitionConfig.enabled=true` and does not require `apply_interference`.

| Knob | Default | Role |
|------|---------|------|
| `enabled` | `false` | Record inhibitory traces on explicit use |
| `minimum_induction_pressure` | `0.20` | Skip traces below `strength × pre-interference accessibility` |
| `max_traces_per_use` | `32` | Hard cap for one `record_access` / `record_context_use` call |
| `apply_to_recall` | `false` | Read matching traces during retrieval. Off does not query the store |
| `inhibition_weight` | `0.25` | Scale of the bounded persistent penalty |
| `recovery_half_life_seconds` | `604800` | Exponential recovery half-life from `induced_at` |
| `minimum_remaining_strength` | `0.01` | Ignore recovered traces below this strength |
| `max_traces_per_memory` | `64` | Newest traces loaded per candidate |

Stored traces are not read during retrieval unless `apply_to_recall` is true. Activation references and inhibition traces are written separately; a repeated `request_id` converges in each store.

Competition and inhibition weights, strength floors, cue-fit floors, and the recovery half-life are engineering parameters, not biological constants. `tests/test_interference_inhibition_architecture_freeze.py` checks that these documented defaults match `CompetitionConfig()` and `InhibitionConfig()`.

`record_access()` keeps two sets. Consumed memories are the results that pass `min_score` or `access_minimum_score`, and they drive inhibition. Reinforced memories are the consumed memories that also pass `access_burst_limit`, and they receive activation references. Burst limiting does not remove a memory from the consumed set.

### Working memory (`WorkingMemoryConfig`)

| Knob | Default | Role |
|------|---------|------|
| `candidate_pool_size` | `50` | Recall pool size before chunking |
| `activation_weight` | `0.45` | Selection score weight |
| `goal_relevance_weight` | `0.35` | Goal text relevance weight |
| `importance_weight` | `0.15` | Stored importance weight |
| `minimum_goal_relevance` | `0.0` | Floor on goal relevance (0.0 = no filler cut) |
| `minimum_selection_score` | `0.0` | Floor on final selection score |
| `inhibition_strength` | `0.30` | Redundancy inhibition |
| `redundancy_threshold` | `0.70` | Similarity threshold for inhibition |
| `stale_goal_penalty` | `0.35` | Penalty when goal tokens mismatch |

## Observation contract (application boundary)

Applications supply:

- `ObservationInput` with `source_namespace` + `source_record_id` (stable external IDs)
- `metadata["semantic_facts"]` for durable claims (`predicate`, `object_value`, `cardinality`, optional `valid_from` / `valid_until`, `confidence`, optional `authority`)
- `metadata["entity_ids"]` for episodic entity links
- `metadata["relationships"]` for directed structure (`source_entity_id`, `relation_type`, `target_entity_id`)
- optional `metadata["source_ref"]` for a stable, opaque external locator used by provenance resolution

Guidance:

- transient behaviour → episode only
- strong, repeated, or explicit evidence → semantic fact
- relationships are **supplied facts**, not inferred ontologies

Future `cogkura-ingest` should use only these public paths. Core does not parse arbitrary external schemas.

### Provenance resolution (0.18.0)

`Memory.resolve_provenance(context, max_evidence=256)` has no persistent configuration and is deliberately separate from retrieval. `max_evidence` is a deterministic total output and lookup bound; results report truncation and total referenced evidence rather than silently dropping records. Source references are returned as untrusted identifiers only: Core does not open them, fetch them, or expose raw source content or arbitrary observation metadata.

### Source authority (0.18.1)

`ComplementaryLearningSemanticConsolidator(allow_authoritative_single_episode=False)` is the default. Set it to `True` to let one fact with `authority: {"basis": "application_asserted"}` consolidate from a single current observation revision. The flag does not change `minimum_supporting_episodes`, confidence, or retrieval weights. A malformed authority object is ignored for admission and, when the flag is on, counted as `authority_invalid`.

### Authoritative corrections (0.18.2)

`SemanticCorrectionConfig(enabled=False)` is the default. Set `enabled=True`, together with single-episode authority, to replace or withdraw one named revision. `effective_at` must be timezone-aware and not earlier than the asserting observation. The feature does not change confidence or retrieval weights. While it is off, competing authority claims still defer.

## Cardinality and temporal semantics

- `cardinality=one`: values in the same slot compete; newer implicit evidence supersedes unless explicit windows overlap (`CONTESTED`).
- `cardinality=many`: independent `ACTIVE` values until explicitly invalidated.
- `as_of`: cognitive evaluation clock (activation, forgetting).
- `valid_at`: world validity time for semantic revision windows.
- `SUPERSEDED`: an earlier claim replaced through reconsolidation; historical rows remain retrievable with `valid_at`.
- `RETRACTED`: an explicit withdrawal; current answers omit it, and `valid_at` before `effective_at` still returns the earlier value.

See [`docs/reconsolidation.md`](reconsolidation.md) and [`docs/findings/semantic-currentness-investigation.md`](findings/semantic-currentness-investigation.md).

## SUPPORT vs ASSOCIATION

- **SUPPORT** (`SemanticDerivationRelation.SUPPORTS`): stored provenance that contributes to semantic truth; may attach to `SEMANTIC_WITH_SUPPORT` chunks.
- **ASSOCIATION** (`AssociationPath` at recall): rank-time bridge between candidates; does not change stored semantics.

## Activation vs truth

ACT-R activation controls **accessibility and ranking**, not semantic truth. Forgetting may make a memory hard to retrieve without making a valid semantic false. `SEMANTIC_CURRENT_ADMISSION` keeps current authoritative facts reachable when relevant even if base-level is below `retrieval_threshold`.

## Chunks

Working-memory chunks are **ephemeral**. They group recalled memories, preserve member identities for inspection and `record_context_use`, consume bounded capacity, and serialize deterministic context. They are not persisted as long-term memory.

Since 0.15.11, `SEMANTIC_WITH_SUPPORT` chunks with structured predicate/object serialize the **semantic statement only** by default; support episodes remain attached for provenance. See [`docs/working-memory.md`](working-memory.md) for the frozen 0.15.12 members-vs-rendered contract.

## Performance baselines (observational)

Correctness is enforced by pytest. Local timing evidence is optional and machine-dependent:

```bash
./scripts/benchmark_release.sh
# or timings only:
uv run python scripts/run_prepare_context_benchmark.py
```

The helper writes `results/benchmark-results.{json,md}` (gitignored). A committed historical snapshot lives in [`docs/findings/0.15.12-performance-baseline.md`](findings/0.15.12-performance-baseline.md). Timings are **not** CI acceptance thresholds.

### Source assessment and pass diagnostics (0.18.3)

`assess_source_memory(context, max_evidence=256)` is explicit and read-only.
`inspect_semantic_slot()` accepts `SourceInspectionLimits(max_revisions=128,
max_relations=256, max_evidence=256)` and an optional separately injected
`semantic_inspection_store` for custom storage. The built-in stores supply that
capability automatically; its absence is reported as unavailable/indeterminate.

`SemanticDiagnosticsConfig(enabled=False, max_items=128)` is a `Memory` constructor
option. Enabling it returns pass-local `SemanticConsolidationResult.decisions`;
it does not enable source authority/corrections or change old counters. Existing
`MetamemoryConfig` and retrieval interfaces stay unchanged. See
[source-aware metamemory](source-metamemory.md) for coverage and historical limits.

### Source provenance freeze candidate (0.18.4)

No new configuration switch is introduced. Existing explicit authority and
correction opt-ins retain their defaults. The approved stale-readmission fix
projects known closed assertions out of current episodic context using exact
structured evidence, including deferred episodes not retained as semantic support.
Reads may add one batched exact-revision lookup when such a closing transition is
known/effective; ordinary reads without one add no source lookup for this fix.

`valid_at` remains factual time and `as_of` retains operation-specific semantics.
Exact slot inspection with explicit historical `as_of` masks present-store
currentness. `assess_source_memory(context)` preserves the resolver's present-store
currentness even when the context was prepared historically; it has no historical
latest-pointer option. Missing revision evidence reduces attribution coverage but
does not by itself erase a proven slot state. Unsupported temporal reconstruction
remains indeterminate. Output limits do not establish hard database-byte budgets.
