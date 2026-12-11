# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Core 0.20.5 development

- Add optional `RetrievalCue.temporal_intent` for callers requesting workflow
  evidence with a neutral action cue. Plain text retains 0.20.4 behavior.
- Preserve semantic resolution for snapshots, structured slots, current-state
  and historical questions. The bounded evidence and release-validation limits
  are recorded in the [development findings](docs/findings/0.20.5-temporal-intent-answerability.md).

## [0.20.4] — Admission integrity

### Fixed

- Keep a below-threshold supporting episode soft-admitted only while a
  qualifying semantic parent survives the combined admission cap, unless an
  independent existing admission route applies.

### Preserved contracts and known limits

- Preserve the published 0.20.3 public assessment, context and provenance
  interfaces; the broader evidence-integrity research is deferred.
- Historical semantic evidence or competing claims can still be suppressed
  during collapse; candidate assessment can differ from delivered context.
  Population-dependent cue inference and bounded retrieval remain limitations.
- The [release findings](docs/findings/0.20.4-release-scope-resolution.md)
  record the scoped validation and remaining release decisions.

## [0.20.3] — Architecture freeze and Agent handoff

### Changed

- Consolidate the Agent-facing contract for embedded SQLite, subject-scoped
  processing, project retrieval, answerability, provenance and recorded use.
- Document cross-subject processing dependencies, retained-history behavior and
  the boundaries of historical reconstruction and concurrent reads. Defer
  historical snapshot compaction to a later Core version.
- Preserve the existing cognitive algorithms and ranking behavior; no new
  cognitive capability or Agent-specific runtime dependency is introduced.

### Validation and limits

- The reference 50-project, 250-observation-per-project SQLite workload met the
  approved scoped context-preparation target in the recorded 0.20.2 baseline;
  the specific fixture and measured storage growth are documented in the
  [scaling findings](docs/findings/0.20.3-scoped-read-scaling.md).
- Independent frozen comparison uses unchanged gold and requires explicit
  candidate-specific review of differences; earlier approvals do not transfer.
  See the [release gate status](docs/findings/0.20.3-release.md).
- A non-empty rendered context does not establish answerability when
  `MISSING_KNOWLEDGE` is present. Applications must resolve project subjects,
  handle missing knowledge and record only memories actually consumed.
- Historical reconstruction cannot recover unretained state or guarantee a
  coherent cross-store read during arbitrary concurrent mutation. Reference
  workloads are not general production latency or storage guarantees.

## [0.20.2] — Retrieval and historical memory hardening

### Validation

- Repeat the established retrieval workload on the reference Mac and measure
  complete context preparation, selection, assessment and recorded-use calls.
  The original timing runs met their targets; separate snapshot runs checked
  state integrity. The release owner explicitly waived complete state capture
  within each timed run for 0.20.2 in favor of those independent gates.
- Exercise historical reconstruction, corrections, withdrawal, shared evidence,
  tenant isolation and rollback across the documented storage backends. Test
  SQLite and PostgreSQL upgrades from the published 0.19.5 and 0.19.6 releases.
- Validate scoped software-project retrieval and multi-session updates. Independent
  four-backend comparisons passed for the tested workloads. The reviewed frozen
  comparison passed for candidate `64f85f7` on the reference Mac with Python
  3.11.15; the unchanged gold and raw comparison failure remain preserved.
- Verify Python 3.11–3.15 across the hosted Core matrix and test the candidate
  wheel and source distribution. See the [acceptance review](docs/findings/0.20.2-acceptance-review.md)
  for evidence and the scope of the candidate-specific approvals.

### Limits and follow-up

- Historical reconstruction does not guarantee a coherent read during arbitrary
  concurrent mutation or complete reconstruction of missing legacy history.
- Tenant-wide processing can amplify retained history. The planned Agent default
  is subject-scoped processing when the affected subject is known; tenant-wide
  processing remains an explicit maintenance operation. SQLite scoped retrieval
  also showed tenant-size sensitivity in the measured project fixture.
- `MISSING_KNOWLEDGE` is an answerability warning even when context contains
  memories. The Agent warning, broader scoped-processing validation and review
  of the proposed context-preparation latency target remain follow-up work before
  the 0.20.3 freeze.

## [0.20.1] - 2026-11-21 — Retrieval performance and historical reconstruction

### Changed

- Reuse retrieval-local features and lookup results, and scope SQLite semantic reads,
  to reduce repeated work.
- Preserve correction and withdrawal transitions, and retain episode, semantic,
  revision and relation snapshots for supported historical reconstruction.
- Detect ambiguous backdated tenant history and fail historical reads with
  `HistoricalStateUnavailableError` where the shared ordering record is available.
- Correct SQLite snapshot ordering and PostgreSQL current-revision derivation loading.

### Validation and limits

- The exact tag passed the 25-job Core CI matrix, the candidate-specific reviewed
  frozen gate, source-history v2 and exact cross-backend comparisons. The original
  frozen gold and raw failure remain preserved.
- On the selected 2018 Mac, the synthetic 1,000-observation workload measured
  p95 recall at 1.191 s in memory and 1.741 s on SQLite. These measurements are
  not production latency guarantees.
- Historical reconstruction has documented limits for legacy and custom stores,
  missing snapshots and concurrent writes. See the [release findings](docs/findings/0.20.1-release.md).

### Earlier 0.20.0 investigation

- Add repeatable retrieval, software-project and semantic-history workloads, plus opt-in
  stage, allocation, SQLite statement and fresh-process diagnostics.
- Retain the 0.19.6 retrieval and storage behavior; the performance optimizations and
  historical-correction fix are planned separately for 0.20.1.
- Record the known 0.19.6 correction/withdrawal history failure and profiling limits.
  Performance targets and final release validation remain open; see the
  [0.20.0 release findings](docs/findings/0.20.0-release-preparation.md).

## [0.19.6] - 2026-11-17 — Embedded runtime stabilisation and Python compatibility

### Changed

- Extend the tested Core matrix to CPython 3.11–3.15 across Linux, macOS and Windows, with separate PostgreSQL integration and isolated wheel restart checks.
- Preserve the 0.19.5 cognitive and storage contracts while strengthening independent Bench reproducibility, exact-candidate comparisons and fresh-process persistence validation.
- Document SQLite operational boundaries, measured retrieval scaling and current limitations; organise the documentation and include findings in the source distribution.

### Validation and limits

- Frozen comparison differences and support-order differences require explicit, candidate-specific approvals; original gold and raw reports remain available in CogKuraBench.
- A mixed 1,000-observation workload on the test machine took approximately 83 seconds for one recall on both SQLite and in-memory storage. This is a single exploratory sample, not a latency or capacity guarantee. See the [stabilisation findings](docs/findings/0.19.6-embedded-stabilisation.md).
- Working-memory snapshots remain transient; SQLite files are unencrypted by default, network filesystems are unsupported for WAL, and process recovery tests do not establish physical power-loss guarantees.

## [0.19.5] - 2026-11-15 — Embedded memory architecture freeze

### Added

- Dependency-free SQLite observation and checkpoint stores with versioned migrations, a dedicated asynchronous worker, WAL and explicit lifecycle.
- SQLite episodic and semantic stores, including source evidence, encoding context, historical revisions, snapshots, reconciliation and bounded slot inspection.
- SQLite activation, forgetting, learning, inhibition and entity-relationship stores, including atomic, idempotent learning plans.
- `EmbeddedMemory.open(path)` for a cohesive SQLite-backed `Memory` with explicit and context-managed shutdown.
- Embedded recovery, online-backup, migration, contention, permissions and workload checks; batched SQLite semantic inventory child reads.
- Reject SQLite versions with the WAL-reset corruption bug and request fullfsync on macOS. The stronger macOS sync can materially increase write latency.
- Add Linux, macOS and Windows CI coverage with linked SQLite, filesystem and durability-setting reporting; add WAL-tail and disk-full recovery tests.
- Restart, migration, transactional rollback, correction, source-provenance and cross-backend contract tests. See [SQLite storage](docs/sqlite-storage.md) for configuration and current limitations.

### Validation

- Independent Bench comparisons on candidate `f289035` matched across in-memory, SQLite and PostgreSQL on four workloads, with three explicitly approved supporting-event order differences. The frozen Python 3.12–3.13 gate passed with the separately approved one-query correction; Python 3.11 matched the previous Core in a same-runtime comparison but retains differences from historical gold. See [freeze findings](docs/findings/0.19.5-embedded-architecture-freeze.md) for raw reports and scope.

- Full Core suites pass against PostgreSQL 16 and SQLite 3.53.1 on Python 3.11, 3.12 and 3.13: 1,031 tests per runtime, no skips. The built wheel opens and reopens the embedded runtime without optional dependencies. Ruff, formatting and mypy pass on all three runtimes. The source-provenance freeze cases cover SQLite, PostgreSQL and in-memory storage.
- Semantic operations still materialize a tenant's semantic inventory; the 0.19.4 workload captures the remaining latency, memory and query costs. Cognitive-state stores remain in memory unless SQLite implementations are explicitly injected.

## [0.18.4] - 2026-11-15

This release also ships the previously validated, unreleased 0.18.3 capabilities
listed below. There is no separate 0.18.3 package or tag.

### Added

- Consolidated cross-feature source-provenance architecture-freeze tests and an invariant/coverage audit referencing the 0.18.0–0.18.3 contracts.
- Repeatable baseline/candidate probe for inspection and corrected context reads, measuring source batches, rows, payload and elapsed time on both built-in backends.

### Fixed

- Separately approved correctness correction: later structured readmission of a known closed claim is filtered from current episodic context even when it never became semantic support. Exact episode revision metadata establishes claim identity; unrelated separable prose remains available and stored evidence/history is unchanged.

### Validation

- Core Python 3.11–3.13 required gates pass with PostgreSQL: 923 tests per runtime, zero skips. Independent Bench CI also passes (317 tests per runtime) with all CLI steps. Strict acceptance passes with 392 unchanged signatures plus the separately approved exact stale-readmission correction; original gold and the raw mismatch remain intact. Architecture freeze verified.
- No schema, mandatory protocol, dependency, authority rule, ranking formula or retrieval default change. The documented stale-prose correction is an intentional eligibility/rendering change, not a claim of complete cognitive output non-interference.

## [0.18.3] - Validated candidate, unreleased

### Added

- Explicit `assess_source_memory(context)` and exact `inspect_semantic_slot(...)` APIs with typed evidence coverage, source currentness, semantic state, conflict, and unavailable-history diagnostics.
- Optional bounded `SemanticInspectionStore`, implemented for in-memory and PostgreSQL without extending mandatory custom-store protocols or adding a migration.
- Opt-in `SemanticDiagnosticsConfig` for typed decisions observed from the actual processing pass; default off, with no durable decision ledger.
- Deterministic source assessment and diagnostics tests, PostgreSQL parity, and [usage documentation](docs/source-metamemory.md).

### Fixed

- Exact slot inspection now selects canonical source-identity/revision prefixes before capping, independent of UUID-derived stored sequences. Future exact evidence cannot consume a historical query's cap. Context provenance ordering is preserved.
- Pre-existing PostgreSQL reconciliation wrote derivations before the referenced semantic revision existed; revision derivations now follow their revision insert in the same transaction.
- Pre-existing optional inhibition timestamp binding now declares its PostgreSQL type, preserving its filter semantics.
- PostgreSQL migration expectations and test isolation so database-enabled gates execute the intended cases.

### Preserved

- Existing recurrence, consolidation decisions/counters, confidence, activation, retrieval, forgetting, interference, inhibition, and rendered context.
- The known 0.18.2 limitation where later re-adoption episode prose can render while semantic state remains withdrawn.
- Source independence remains unknown. Required independent Bench validation now passes, including strict capped PostgreSQL attribution; the candidate remains unreleased.

## [0.18.2] - 2026-11-07

### Added

- Opt-in `SemanticCorrectionConfig(enabled=True)` for one authorised observation to replace or withdraw a named semantic revision.
- `RETRACTED` semantic status and a `retracts` relation. Withdrawal leaves no current value and keeps the earlier interval.
- Revision snapshots (`011_semantic_revision_snapshots.sql`) so `valid_at` reads use the selected revision's statement, evidence, and promotion metadata.
- Knowledge-time hiding: a correction or withdrawal is not visible to retrieval when `as_of` is earlier than the asserting observation.
- Counters `authoritative_corrections_applied`, `authoritative_withdrawals_applied`, `corrections_deferred`, and `corrections_invalid`.
- Design note [`docs/design-authoritative-corrections-0.18.2.md`](docs/design-authoritative-corrections-0.18.2.md) and findings [`docs/findings/0.18.2-authoritative-corrections.md`](docs/findings/0.18.2-authoritative-corrections.md).

### Preserved

- Default correction config is off. Competing single-support authority still defers as in `0.18.1`.
- Confidence, activation, forgetting, interference, inhibition, and `MemoryContext.render()`.
- No backfill of legacy revisions and no rewrite of observation history.

## [0.18.1] - 2026-10-31

### Added

- Opt-in `ComplementaryLearningSemanticConsolidator(allow_authoritative_single_episode=True)` so one fact declared with `authority.basis=application_asserted` can become semantic memory from a single episode.
- Revision-bound qualification through `get_revisions_many`. Missing, stale, deleted, or mismatched authority fails closed and leaves ordinary recurrence available.
- `SemanticPromotionBasis` persisted on semantic memory metadata and exposed by `semantic_promotion_from_metadata()` and `MemoryProvenance.promotion`.
- Consolidation counters `recurrence_promoted`, `authority_promoted`, `authority_deferred_conflict`, and `authority_invalid`.
- Design note [`docs/design-source-authority-0.18.1.md`](docs/design-source-authority-0.18.1.md) and findings [`docs/findings/0.18.1-source-authority.md`](docs/findings/0.18.1-source-authority.md).

### Preserved

- Default `allow_authoritative_single_episode=False` and `minimum_supporting_episodes=2`.
- Confidence, activation, forgetting, retrieval, interference, inhibition, and `MemoryContext.render()`.
- Recurrence-qualified reconciliation. Single-support authority does not supersede a competing current claim.
- No schema migration. Withdrawing authority does not retract semantic memory; correction waits for `0.18.2`.

## [0.18.0] - 2026-10-29

### Added

- Read-only `Memory.resolve_provenance(context)` with public `ContextProvenance`, `MemoryProvenance`, and `SourceEvidence` models.
- Exact, tenant-scoped `ObservationStore.get_revisions_many()` implementations for in-memory and PostgreSQL stores, plus batched episodic evidence reads for semantic relation resolution.
- Deterministic source identity/diversity, revision currency, direct and derivation-backed evidence relations, missing-evidence states, and explicit bounded-result truncation.
- Source-provenance regression coverage and design/findings documentation.

### Preserved

- `prepare_context()`, recall ranking, semantic consolidation, reconsolidation, learning, inhibition, interference, and `MemoryContext.render()` are unchanged.
- No schema migration, source fetching, source-content exposure, or authority weighting.
- A newer source revision is not interpreted as current truth or authority.

### Notes

- `metadata["source_ref"]` is an optional, untrusted source locator; Core never follows it.
- Package `__version__` aligned with `pyproject.toml` (`0.18.0`).

## [0.17.7] - 2026-10-11

### Added

- Architecture-freeze suite [`tests/test_interference_inhibition_architecture_freeze.py`](tests/test_interference_inhibition_architecture_freeze.py) locking the `0.17` interference and inhibition contracts.
- PostgreSQL parity test that a stored trace changes recall only when `apply_to_recall` is true.
- Design note [`docs/design-interference-inhibition-architecture-freeze-0.17.7.md`](docs/design-interference-inhibition-architecture-freeze-0.17.7.md) and findings [`docs/findings/0.17.7-interference-inhibition-architecture-freeze.md`](docs/findings/0.17.7-interference-inhibition-architecture-freeze.md).

### Changed

- [`docs/architecture.md`](docs/architecture.md) records the frozen retrieval flow: context, persistent inhibition, competition and eligibility, transient interference, then threshold and working memory.
- Documented competition and inhibition weights, floors, and the recovery half-life are engineering parameters, checked against `CompetitionConfig()` and `InhibitionConfig()`.

### Preserved

- Retrieval behaviour matches `0.17.6.1`.
- `apply_interference` and `apply_to_recall` stay `false`.
- No formula, weight, eligibility, default, or schema change.
- No trace compaction, automatic deletion, or cancellation.

### Notes

- Behavioural changes after this release need a new design note.
- Package `__version__` aligned with `pyproject.toml` (`0.17.7`).

## [0.17.6.1] - 2026-10-11

### Fixed

- Retrieval-induced inhibition now recognises co-consumed logical memory representations across semantic and support identities.
- Co-consumed semantic memories cannot inhibit alternate support representations of one another.
- The consumed closure uses active semantic lineage rather than broad semantic-slot membership.

### Preserved

- Exact identity co-consumption exclusion.
- Behavioural competition eligibility.
- Transient interference behaviour.
- Induction pressure.
- Persistent inhibition application and recovery.
- Access burst semantics.
- Request-id idempotency.
- Storage schema.

### Notes

- Package `__version__` aligned with `pyproject.toml` (`0.17.6.1`).
- Existing inhibitory traces are not rewritten.

## [0.17.6] - 2026-10-10

### Fixed

- Transient interference reachability for clearly query-specific behaviourally eligible competitors.
- Structured retrieval evidence propagation into behavioural competition eligibility: episodes inherit a shared active support slot, and same-slot or same-subject/same-predicate pairs gate strength on relationship strength rather than applying cue fit twice.

### Added

- Deterministic end-to-end reachability coverage for proactive and retroactive transient interference.
- Controlled positive and negative transient-interference regression matrix.
- Explicit transient-interference reachability findings.

### Preserved

- Behavioural precision safeguards and negative-control isolation.
- Transient interference formula and default `apply_interference=False`.
- Persistent inhibition ordering and storage schema.

### Notes

- Package `__version__` aligned with `pyproject.toml` (`0.17.6`).
- Transient interference is retained and validated.

## [0.17.5] - 2026-10-10

### Added

- Query-level interference and inhibition observability on `inspect_recall()`.
- `MemoryAssessment.interference`.
- `RetrievalInterferenceState` and strongest credible competition diagnostics.
- Competition, interference, and inhibition aggregate counts and pressures.
- Metamemory flags `COMPETING_MEMORIES`, `HIGH_INTERFERENCE`, and `RETRIEVAL_INHIBITION_ACTIVE`.
- Configurable `MetamemoryConfig.high_interference_pressure_threshold`.

### Changed

- Metamemory can explain interference and inhibition even when affected candidates fall below the final retrieval threshold.
- No-result assessments can include interference and inhibition flags alongside `NO_RETRIEVED_MEMORY`.

### Preserved

- Retrieval behaviour, competition eligibility, transient interference, persistent inhibition, and trace recording.
- Default configuration and storage schema. Migration `010_retrieval_inhibition.sql` remains current.

### Notes

- Package `__version__` aligned with `pyproject.toml` (`0.17.5`).

## [0.17.4] - 2026-10-07

### Added

- Deterministic inhibition-scope matching, half-life recovery, and batched `list_for_memories` reads.
- Bounded persistent-inhibition aggregation, `ActivationComponents.inhibition`, retrieval diagnostics, and inspect rank deltas.

### Changed

- When `InhibitionConfig.apply_to_recall` is true, matching inhibitory traces reduce future accessibility inside their retrieval scope.
- Transient interference uses post-persistent-inhibition competitor accessibility.

### Preserved

- Application defaults to off and does not query the inhibition store.
- Trace recording stays independently configurable. Retrieval does not mutate traces.
- Forgetting, reconsolidation, and the working-memory algorithm are unchanged. Migration `010` remains sufficient.

### Notes

- Package `__version__` aligned with `pyproject.toml` (`0.17.4`).

## [0.17.3.1] - 2026-10-07

### Fixed

- Separated explicit-use consumption from positive ACT-R burst limiting during inhibition induction.
- Co-consumed memories remain co-consumed even when one is burst-throttled for activation-reference writes.
- Request-id retries can still converge on inhibitory traces when positive-reference writes are already present.

### Tests

- Added burst-limit/inhibition interaction coverage.
- Added explicit retroactive induction, `min_score`, working-memory read-only, and stronger context-use coverage.
- Expanded PostgreSQL and in-memory inhibition-store parity tests for repeated use, `as_of` listing, scope round-trip, and listing order.

### Notes

- Package `__version__` aligned with `pyproject.toml` (`0.17.3.1`).
- No migration change. Stored traces remain retrieval-neutral.

## [0.17.3] - 2026-10-06

### Added

- `InhibitionConfig`, `InhibitoryTrace`, `InhibitionScopeSignature`, and bounded `RetrievalCompetitionSnapshot` rows on recall diagnostics when inhibition recording is enabled.
- `InhibitionStore`, `InMemoryInhibitionStore`, PostgreSQL persistence, and migration `010_retrieval_inhibition.sql`.
- Request-id idempotency for inhibitory traces and read-only `Memory.list_inhibition_traces`.
- `BehavioralCompetitionEligibility.scope_eligible`, distinct from temporal transient-interference eligibility.

### Changed

- `record_access()` and `record_context_use()` may persist inhibitory traces when `InhibitionConfig.enabled` is true.

### Preserved

- Inhibition recording is disabled by default and does not change recall, forgetting, reconsolidation, or working-memory selection.
- Transient interference remains independently configurable.
- No historical backfill. Activation references and inhibition traces are separate store calls and converge on `request_id` retry.

### Notes

- Package `__version__` aligned with `pyproject.toml` (`0.17.3`).
- In Cogkura 0.17.3 inhibitory traces are recorded but are not consulted during retrieval.

## [0.17.2] - 2026-09-13

### Added

- Behavioural competition eligibility policy (`BehavioralCompetitionPolicy`, `DeterministicBehavioralCompetitionPolicy`, `build_behavioral_query_scope`) between diagnostic matching and transient interference.
- `BehavioralCompetitionEligibility`, `BehavioralEligibilityReason`, `BehavioralQueryScope`, `BehavioralStructuralAnchor` on `CompetitionEvidence` and run diagnostics (`behaviorally_eligible_*`, `behaviorally_rejected_*`, `rejected_by_reason`).
- `CompetitionConfig.minimum_behavioral_strength` and `minimum_behavioral_cue_fit` thresholds.
- Unit and behaviour tests (`tests/test_behavioral_competition.py`, `tests/test_017_2_eligibility.py`) and design note [`docs/design-competition-behavioral-eligibility-0.17.2.md`](docs/design-competition-behavioral-eligibility-0.17.2.md).

### Changed

- When `apply_interference=True`, noisy-OR pressure uses behaviourally eligible pairs only; ineligible diagnostic pairs contribute zero interference and are omitted from `TransientInterferenceDiagnostics.contributions`.
- `Memory(...)` and `ACTRDeclarativeActivator(...)` accept optional `behavioral_competition_policy` (default `DeterministicBehavioralCompetitionPolicy()`).

### Preserved

- Default `apply_interference=False` keeps recall/working-memory scores unchanged; eligibility is still evaluated for inspect diagnostics when competition is enabled.
- `0.17.1` matcher and noisy-OR formula unchanged; no storage migration.

### Notes

- Package `__version__` aligned with `pyproject.toml` (`0.17.2`).

## [0.17.1] - 2026-09-13

### Added

- Hardened cue-competition matching: structured query entity anchors, fact-subject compatibility, SUPPORT-episode chronology for semantic effective time.
- Shared `evaluate_competition()` over `RecallResult` used by `rank()` and `inspect()`.
- Opt-in transient interference (`CompetitionConfig.apply_interference`, `proactive_weight`, `retroactive_weight`) with noisy-OR pressure, `TransientInterferenceDiagnostics`, and `ActivationComponents.interference`.
- `RetrievalDiagnostics` pre/post interference fields and inspect-only interference rank deltas.
- Unit and behaviour tests (`tests/test_017_1_interference.py`) and design note [`docs/design-competition-hardening-interference-0.17.1.md`](docs/design-competition-hardening-interference-0.17.1.md).

### Changed

- `rank()` and `inspect()` share competition pipeline after admission, before threshold/sort; inspect returned rank assignment follows final recall order.

### Preserved

- Default `apply_interference=False` keeps recall/working-memory behaviour unchanged from `0.17.0`.
- No storage migration; interference is retrieval-local and non-persistent.
- `0.15.6` relevance-tier ranking competition unchanged.

### Notes

- Package `__version__` aligned with `pyproject.toml` (`0.17.1`).

## [0.17.0] - 2026-09-11

### Added

- Observational cue-competition diagnostics on `inspect_recall`: `CompetitionDiagnostics`, `CompetitionEvidence`, `CompetitionDirection`, and `CompetitionRunDiagnostics`.
- `CompetitionConfig` and `DeterministicCompetitionMatcher` for deterministic pairwise competition analysis over the inspect candidate universe.
- Per-candidate `RecallInspectionCandidate.competition` and retrieval-level `RecallInspectionResult.competition` performance counters.
- Unit and behaviour tests (`tests/test_competition.py`, `tests/test_017_0_competition.py`) and example [`examples/competition.py`](examples/competition.py).
- Design note [`docs/design-competition-representation-0.17.0.md`](docs/design-competition-representation-0.17.0.md).

### Changed

- `Memory(...)` accepts `competition_config` and optional `competition_matcher`; `ACTRDeclarativeActivator.inspect()` attaches competition after existing context attribution.

### Preserved

- No storage migration; competition is retrieval-local and diagnostic only.
- `rank()` scoring, `recall()` identities/activations/scores, admission, working-memory selection, `prepare_context().render()`, and `record_context_use` unchanged for identical inputs.
- `0.15.6` relevance-tier ranking competition among distinct semantics unchanged.

### Notes

- Competition strength is `relationship_strength × joint_cue_fit` with conservative defaults (`minimum_strength=0.45`, `max_competitors_per_candidate=8`).
- Interference penalties and inhibition belong to later `0.17.x` releases.
- Package `__version__` aligned with `pyproject.toml` (`0.17.0`).

## [0.16.5] - 2026-09-07

### Added

- `RetrievalContextState.CONTEXT_CONFLICT` and `ContextObservabilityReason.NO_CONTEXTUAL_MATCH` for comparable contextual evidence with zero positive matches.
- `SemanticSupportContextReason.NO_COMPARABLE_CONTEXT` and `NOT_EVALUATED` distinguishing unavailable support, absent retrieval context, and unevaluated internal evidence.
- Consolidated architecture-freeze suite [`tests/test_contextual_memory_architecture_freeze.py`](tests/test_contextual_memory_architecture_freeze.py) and behaviour tests [`tests/test_016_5_context_hardening.py`](tests/test_016_5_context_hardening.py).
- Design note [`docs/design-context-hardening-0.16.5.md`](docs/design-context-hardening-0.16.5.md) and findings [`docs/findings/0.16.5-context-hardening.md`](docs/findings/0.16.5-context-hardening.md).

### Changed

- Frozen retrieval-level metamemory decision tree: not provided → unavailable → conflict → underspecified → sufficient.
- Semantic mixed-support partial conflict observable via existing `PARTIAL_CONTEXT_CONFLICT` when `matching_support_count > 0` and `conflicting_support_count > 0`.
- No retrieval context no longer counts semantic supports as unavailable (`unavailable_support_count=0`, reason `NO_RETRIEVAL_CONTEXT`).
- Reconciled episodic/semantic weight documentation with implemented defaults (`0.50` / `0.25`).
- Consolidated **Encoding Specificity and Contextual Memory** section in [`docs/architecture.md`](docs/architecture.md).

### Preserved

- No storage migration; hardening is observational and contractual only.
- `rank()` scoring, reinstatement formulae, semantic propagation, working-memory selection, and `prepare_context().render()` unchanged for identical inputs.
- Positive-only context: mismatch and unavailable remain zero bonus; no contextual penalty.
- `MemoryContextSignature.concept_ids` remains `()` for the default encoder (reserved field; no text inference).

### Notes

- Following `0.16.5`, the 0.16 contextual-memory architecture is frozen; behavioural changes require explicit design.
- Package `__version__` aligned with `pyproject.toml` (`0.16.5`).

## [0.16.4] - 2026-09-07

### Added

- `RetrievalContextState`, `ContextObservabilityReason`, and `RetrievalContextDiagnostics` for retrieval-level contextual observability on `inspect_recall` and `MemoryAssessment.context`.
- `DeterministicRetrievalContextPolicy` with discrimination-set ranks, threshold-crossing attribution, and underspecification classification (`context_not_provided`, `context_unavailable`, `context_underspecified`, `context_sufficient`).
- `MetamemoryConfig.context_underspecified_margin` (0–1, default `0.0`; classification only).
- Inspect-only fields: `RetrievalDiagnostics.crossed_activation_threshold_due_to_context`, `RecallInspectionCandidate.rank_before_context` / `rank_after_context` / `context_rank_delta`, and `RecallInspectionResult.context`.
- Unit and behaviour tests (`tests/test_context_observability.py`, `tests/test_016_4_context_observability.py`).
- Design note [`docs/design-context-observability-0.16.4.md`](docs/design-context-observability-0.16.4.md) and calibration findings [`docs/findings/0.16.4-context-observability.md`](docs/findings/0.16.4-context-observability.md).

### Changed

- `Memory.inspect_recall` post-pass attaches contextual diagnostics after existing scoring; `Memory.assess_memory` fills additive `MemoryAssessment.context` from its recall pool.
- Extended [`examples/retrieval_context.py`](examples/retrieval_context.py) to print inspect `context.state` and margin.

### Preserved

- No storage migration; contextual metamemory is observational only.
- `rank()` scoring, recall identities/scores/dispositions, working-memory selection, `prepare_context().render()`, and `record_context_use` flattening unchanged for identical inputs.
- No new `MemoryAssessmentFlag` values; existing flags and `MetamemorySignals` semantics unchanged.
- `prepare_context().assessment == assess_memory(...)` equality preserved.

### Notes

- Canonical contextual discrimination is `inspect_recall`; `assess_memory.context` uses the narrower threshold-qualified recall pool.
- Default `context_underspecified_margin=0.0` is in-repo engineering calibration (exact ties), not a cognitive-science constant.
- Package `__version__` aligned with `pyproject.toml` (`0.16.4`).

## [0.16.3] - 2026-09-07

### Added

- `SemanticSupportContextItem`, `SemanticSupportContextEvidence`, `SemanticSupportContextReason`, and `DeterministicSemanticSupportContextPolicy` propagating bounded semantic activation from unique `SUPPORTS` episode encoding contexts at retrieval time (`Rⱼ = Mⱼ × Vⱼ`, `Rₛ = ΣRⱼ/K`, `Cₛ = λsem × Rₛ`, `Aₛ' = Aₛ + Cₛ`).
- `ActivationConfig.semantic_context_reinstatement_weight` (0–1, default `0.25`; `0` disables contribution while preserving diagnostics).
- `RetrievalDiagnostics.support_context` for per-support breakdown; semantic candidates keep `context_match=None`.
- Request-scoped support-episode match cache keyed by `episode_id`; `Memory.recall` / `inspect_recall` pass pre-forgetting `episode_by_id` into declarative scoring.
- Behaviour and unit tests (`tests/test_semantic_support_context.py`, `tests/test_016_3_semantic_support_context.py`).
- Design note [`docs/design-semantic-support-context-0.16.3.md`](docs/design-semantic-support-context-0.16.3.md) and calibration findings [`docs/findings/0.16.3-semantic-context-calibration.md`](docs/findings/0.16.3-semantic-context-calibration.md).

### Changed

- Semantic declarative activation may receive positive bounded support-context contribution when retrieval context is populated and `semantic_context_reinstatement_weight > 0`.
- Extended [`examples/retrieval_context.py`](examples/retrieval_context.py) with consolidated semantic support-context demonstration.

### Preserved

- No storage migration; support-context evidence is not persisted.
- Episodic `0.16.2` reinstatement path unchanged; independent episode candidates still receive their own `Cᵢ`.
- No-context and `semantic_context_reinstatement_weight=0` reproduce `0.16.2` semantic retrieval behaviour.
- Mismatch and unavailable supports contribute `0` (positive-only); context does not bypass relevance/admission gates.
- Working-memory chunk construction, render format, and `record_context_use` flattening unchanged.

### Notes

- Default `semantic_context_reinstatement_weight=0.25` is in-repo engineering calibration (≤ episodic default `0.50`), not a cognitive-science constant.
- Package `__version__` aligned with `pyproject.toml` (`0.16.3`).

## [0.16.2] - 2026-09-06

### Added

- `ContextReinstatement`, `ContextReinstatementReason`, and `DeterministicContextReinstatementPolicy` converting frozen `ContextMatch` evidence into bounded episodic activation contribution (`Rᵢ = Mᵢ × Vᵢ`, `Cᵢ = λctx × Rᵢ`).
- `ActivationConfig.context_reinstatement_weight` (0–1, default `0.50`; `0` disables contribution while preserving diagnostics).
- `ActivationComponents.context_reinstatement`, `RetrievalDiagnostics.context_reinstatement`, and `RetrievalDiagnostics.activation_before_context`.
- Context reinstatement applied inside declarative scoring for episodic candidates only; `Aᵢ' = Aᵢ + Cᵢ` drives threshold, rank, latency, and presentation score.
- Behaviour and regression tests (`tests/test_context_reinstatement.py`, `tests/test_016_2_context_reinstatement.py`).
- Design note [`docs/design-context-reinstatement-0.16.2.md`](docs/design-context-reinstatement-0.16.2.md) and calibration findings [`docs/findings/0.16.2-context-reinstatement-calibration.md`](docs/findings/0.16.2-context-reinstatement-calibration.md).

### Changed

- `0.16.1` retrieval-neutrality A/B tests rewritten: populated retrieval context may change recall when `context_reinstatement_weight > 0`; no-context and `weight=0` paths remain equivalent to `0.16.1`.
- Extended [`examples/retrieval_context.py`](examples/retrieval_context.py) to demonstrate recall-order change with matching retrieval context.

### Preserved

- No storage migration; context matches and reinstatement are not persisted.
- Semantic candidates keep `context_match=None` and zero reinstatement contribution.
- Mismatch and missing context contribute `0` (positive-only); context does not generate candidates or bypass relevance/admission gates.
- Working-memory chunk construction and render format unchanged for no-context calls.

### Notes

- Default `context_reinstatement_weight=0.50` is in-repo engineering calibration, not a cognitive-science constant.
- External CogKuraBench no-context workloads should remain equivalent aside from additive diagnostic fields.
- Package `__version__` aligned with `pyproject.toml` (`0.16.2`).

## [0.16.1] - 2026-09-06

### Added

- Public `RetrievalContext` on retrieval APIs and optional `RetrievalCue.retrieval_context`.
- `ContextMatchState`, `ContextDimensionMatch`, `ContextMatch`, and `DeterministicContextMatcher` for exact cue–trace comparison.
- Ephemeral `RetrievalDiagnostics.context_match` attached after declarative ranking; `RecallInspectionResult.retrieval_context` for inspection.
- Optional `retrieval_context=` on `recall`, `inspect_recall`, `select_working_memory`, `prepare_context`, and `assess_memory`.
- Contract and neutrality tests (`tests/test_retrieval_context_models.py`, `tests/test_context_matching.py`, `tests/test_016_1_retrieval_context_neutrality.py`).
- Example [`examples/retrieval_context.py`](examples/retrieval_context.py) and design note [`docs/design-retrieval-context-0.16.1.md`](docs/design-retrieval-context-0.16.1.md).

### Preserved

- Recall, activation, admission, ranking, working-memory selection, and rendered `MemoryContext` text remain unchanged when retrieval context is populated.
- No storage migration; context matches are not persisted.

### Notes

- Context matching is episodic only; semantic candidates keep `context_match=None`.
- External CogKuraBench workloads should remain equivalent aside from additive diagnostic fields.
- Package `__version__` aligned with `pyproject.toml` (`0.16.1`).

## [0.16.0] - 2026-09-06

### Added

- Public `ObservationContext` on `ObservationInput` and persisted `StoredObservation.context`.
- Public `MemoryContextSignature` on episodic `EpisodeInput` / `StoredEpisode.encoding_context`.
- Deterministic episode aggregation of observation context plus derived subject, entity, and source dimensions.
- Postgres migration `009_encoding_context.sql` (`encoding_context` JSONB on observations, observation revisions, and memories).
- Encoding-context contract tests (models, aggregation, persistence, lifecycle, mandatory retrieval-neutrality gate).
- Example [`examples/encoding_context.py`](examples/encoding_context.py) and design note [`docs/design-encoding-context-0.16.0.md`](docs/design-encoding-context-0.16.0.md).

### Changed

- Observation unchanged detection includes canonical encoding-context equality; context-only updates create revisions.
- Episode upsert unchanged detection also requires matching `encoding_context`.

### Preserved

- Recall, activation, admission, ranking, working-memory selection, and rendered `MemoryContext` text remain unchanged when encoding context is populated.
- Episode grouping/segmentation continues to use observation `metadata` keys only.

### Notes

- Requires migration `009_encoding_context.sql` for Postgres deployments.
- Semantic memories do not receive a fabricated encoding-context signature in `0.16.0`.
- Package `__version__` aligned with `pyproject.toml` (`0.16.0`).

## [0.15.12] - 2026-09-06

### Added

- Frozen `SEMANTIC_WITH_SUPPORT` rendering contract tests covering member provenance, multi-support serialization, `record_context_use` flattening, collections, and episodic chunks.
- Reusable observational benchmark helper (`benchmarks/prepare_context.py`, `scripts/run_prepare_context_benchmark.py`) writing `results/benchmark-results.{json,md}`; committed historical snapshot [`docs/findings/0.15.12-performance-baseline.md`](docs/findings/0.15.12-performance-baseline.md).
- Mandatory mechanism assertions in canonical 0.15 architecture regression (`tests/test_015_architecture_regression.py`).

### Changed

- `tests/test_prepare_context_benchmarks.py` now asserts stable workload counts only; wall-clock timing moved out of default pytest.
- `scripts/benchmark_release.sh` runs quality gates once, then the benchmark helper (no duplicate timed pytest pass).
- [`docs/working-memory.md`](docs/working-memory.md) and [`docs/architecture.md`](docs/architecture.md) document members-vs-rendered-text provenance for support chunks.

## [0.15.11] - 2026-09-06

### Added

- Cardinality-one temporal contract tests documenting implicit supersession vs explicit overlapping validity (`tests/test_cardinality_one_temporal_contract.py`).
- Reproducible `prepare_context` performance baselines (`tests/test_prepare_context_benchmarks.py`) and `scripts/benchmark_release.sh`.
- Canonical 0.15 architecture regression fixture (`tests/test_015_architecture_regression.py`).
- [`docs/configuration.md`](docs/configuration.md) and updated [`docs/architecture.md`](docs/architecture.md) for the 0.15 pipeline and public contracts.

### Changed

- `SEMANTIC_WITH_SUPPORT` chunks with structured predicate/object serialize semantic statement text only; support episodes remain attached for provenance and `record_context_use`.
- [`docs/reconsolidation.md`](docs/reconsolidation.md) clarifies implicit evidence-chronology supersession vs explicit application validity windows.

## [0.15.10] - 2026-09-03

### Fixed

- `SEMANTIC_WITH_SUPPORT` chunks now retain an explicit semantic structural primary independent of member relevance ordering; supporting episodes may rank ahead of the semantic without crashing serialization or `prepare_context()`.
- Malformed `SEMANTIC_WITH_SUPPORT` construction (no semantic member) fails early with `InternalInvariantError` at chunk build time instead of a late serializer assertion.

### Changed

- `_serialize_semantic_chunk()` accepts an explicit `primary` candidate; `_trim_chunk_for_budget()` threads `chunk.primary` through serialization calls.

## [0.15.9] - 2026-09-02

### Added

- Deterministic working-memory **chunking** after recall: `WorkingMemoryChunk`, `WorkingMemoryChunkType`, `WorkingMemoryRejectionReason`, and inspectable `WorkingMemorySnapshot.chunks` with member include/omit counts.
- Collection grouping for `cardinality=MANY` semantics sharing slot, status, relevance tier, and provenance; independent many-valued semantics keep object-specific coverage keys.
- `SEMANTIC_WITH_SUPPORT` attachment, deterministic serialization (Oxford-comma collections, semantic compression), token-budget member trim, and coverage-aware greedy chunk selection.
- `WorkingMemoryConfig.enable_chunking` (default `true`) to A/B against item-level selection; `WorkingMemoryItem.chunk`, `member_recalls`, and flattened `recall_results` for included members.
- `MemoryContext.render()` uses chunk `serialized_text`; package regression tests in `tests/test_working_memory_chunking.py`.

### Changed

- `max_items` and `prompt_budget_tokens` apply to **chunks** when chunking is enabled (default behaviour unchanged at `8` items).
- Support episodes backing already-selected semantics are not emitted as separate episodic chunks.

## [0.15.8] - 2026-08-31

### Added

- Application-supplied directed entity relationships via `ObservationInput.metadata["relationships"]` with `EntityRelationshipInput` / `StoredEntityRelationship` models and tenant-scoped identity hashing.
- `EntityRelationshipStore` with in-memory and Postgres (`008_entity_relationships.sql`) implementations; `Memory.list_entity_relationships()` inspection API.
- Bounded structured relationship traversal in declarative activation: query concept seeding, forward/reverse graph walks, relation-type weights, and SUPPORT-index attachment.
- `RelevanceTier.STRUCTURED_RELATION`, `ActivationConfig.enable_structured_relationships` and relationship hop/weight knobs, `RetrievalDiagnostics.structured_association_fit`, and `RecallInspectionResult.relationship_seed_count` / `relationship_paths_used`.
- Package regression tests in `tests/test_entity_relationships.py` and `tests/test_structured_association.py`.

### Changed

- `observe()` / ingest upsert relationships even when the observation store returns `UNCHANGED`.
- `Memory.clear()` clears entity relationships before semantic memories.
- `_relevance_tier` and soft semantic admission include structured relationship fit between entity association and evidence association.

## [0.15.7] - 2026-08-31

### Added

- Candidate-set association indexes built per recall (`entity_id → episodes`, `entity_id → semantics`, `episode_id → SUPPORT semantics`) without new storage.
- Entity recovery from seed episode text against known candidate entity ids (for example NorthPeak Alpine Shell → `northpeak-alpine-shell`).
- Entity-indexed episode-to-episode associative hop with attenuation before reaching SUPPORT semantics.
- Contextual evidence hop requiring two distinctive shared features unless a single entity-label token qualifies.
- `ActivationConfig.association_seed_min_relevance`, `max_association_seeds`, `max_association_neighbours`, and `contextual_association_min_relevance`.
- `AssociationPath.hop_count` and `seed_relevance`; `RecallInspectionCandidate.association_role`; `RecallInspectionResult.association_seed_count` and `association_paths_used`.
- Package regression tests in `tests/test_contextual_association.py`.

### Changed

- Association seeds use a dedicated relevance floor and cap independent of `retrieval_threshold`.
- `_relevance_tier` maps `hop_kind="entity"` to `ENTITY_ASSOCIATION`; evidence and contextual association map to `CONTEXTUAL` (evidence-linked fit still uses `EVIDENCE_ASSOCIATION`).
- Subject entity tokens are excluded from bridge-feature overlap to prevent shared-subject flooding.

### Fixed

- Demo-shaped NorthPeak recall where compare episodes name a product in text but omit product `entity_ids` and return episodes share no jacket tokens with the seed.
- Single generic query tokens (for example `jacket` alone) no longer admit unrelated product-fit semantics via entity recovery.

### Preserved

- ACT-R activation thresholds, working-memory selection, cardinality-aware recall identity, and 0.15.6 relevance specificity unchanged.
- Bridge-only seed episodes remain below threshold; association does not mutate semantic `support_count`, confidence, status, or derivations.

### Notes

- No migration required.
- Re-run CogKuraBench and Demo externally for release evidence; NorthPeak and lightweight behaviour is covered by package inspect-path tests.

## [0.15.6] - 2026-08-29

### Added

- Cardinality-aware recall identity so `cardinality=many` semantics keep distinct object values at recall time.
- Relevance specificity tiers (`direct_value`, `direct_semantic`, `entity_association`, `evidence_association`, `contextual`) for eligible-candidate competition.
- `RetrievalDiagnostics.direct_value_fit`, `direct_predicate_fit`, `relevance_tier`, `collapse_key`, `collapse_reason`, `collapsed_into`, `canonical_object_value`, and `cardinality`.
- Package regression tests in `tests/test_semantic_competition.py`.

### Changed

- Eligible recall results sort by relevance tier, then combined semantic relevance, then `rank_activation`.
- Same-slot and Jaccard collapse require matching recall identity; distinct many-valued semantics no longer merge by predicate slot alone.
- Support episodes map to the supported claim identity for `cardinality=many`.
- `direct_cue_fit` is now `max(direct_value_fit, direct_predicate_fit)` for admission compatibility.

### Fixed

- Hiking and skiing `activity_interest` semantics no longer collapse into one another when skiing has stronger jacket evidence.
- Direct object matches (for example hiking in a hiking query) outrank weaker evidence-only overlaps from unrelated activities.

### Preserved

- Global thresholds, ACT-R decay, working-memory selection, and 0.15.5 canonical relevance pipeline unchanged.
- Cardinality-one slot competition (for example jacket size L vs M) unchanged.

### Notes

- No migration required.
- Re-run CogKuraBench `0.3.2` and Demo `0.3.2` externally for release evidence.

## [0.15.5] - 2026-08-29

### Added

- Canonical retrieval feature pipeline (`retrieval_features.py`) with contraction handling, stopword filtering, conservative morphology, and orthographic normalization.
- Asymmetric query-coverage semantic relevance scoring with inspectable matched feature tuples.
- Bounded evidence-to-evidence associative reach with attenuated hop weights and `AssociationPath` diagnostics.
- `RetrievalDiagnostics.matched_direct_features`, `matched_evidence_features`, and `association_path`.
- `RecallInspectionResult.canonical_query_features`.
- Package regression tests in `tests/test_canonical_retrieval_features.py` and `tests/test_deterministic_semantic_relevance.py`.

### Changed

- Semantic direct, evidence-linked, and associative relevance now use canonical content features instead of raw token ratios.
- Evidence-linked admission can satisfy lexical overlap through direct or evidence matched features.
- Associative reach uses seed query-coverage with entity and evidence hop attenuation (`0.5` / `0.25`).
- `relevance.py` and activation recall matching share the canonical token pipeline.

### Fixed

- Stopword-only overlaps (for example `for`, `to`, `a`) no longer admit semantics.
- Singular/plural jacket evidence (for example `jackets` / `jacket`) produces meaningful overlap.
- Query verbosity no longer destabilizes semantic admission thresholds for the same content.
- NorthPeak-style fit semantics can be reached through inspectable evidence-to-evidence association when compare and return episodes share product context.

### Preserved

- Global `retrieval_threshold`, `semantic_soft_admission_floor`, `semantic_current_min_relevance`, and decay defaults unchanged.
- ACT-R activation, forgetting, and working-memory selection unchanged.
- `SUPERSEDED` cannot use authoritative current admission.

### Notes

- No migration required.
- Re-run CogKuraBench `0.3.2` and Demo `0.3.2` externally for release evidence.

## [0.15.4] - 2026-08-28

### Added

- Current-at-snapshot temporal semantics: `valid_at` selects validity time, not historical query intent.
- Saturating aggregation of per-support evidence relevance for multi-episode semantic claims.
- One-hop associative reach from cue-matched episode entities to related semantic memories.
- `RetrievalDiagnostics.associative_fit` for inspection.
- Package regression tests in `tests/test_temporal_associative_recall.py`.

### Changed

- `TemporalRetrievalMode.HISTORICAL` now requires explicit historical cue intent; `valid_at` with a normal recommendation query uses `CURRENT` snapshot mode.
- Historical cue lexicon tightened to phrases and distinctive tokens (no longer treats `to` / `when` alone as historical).
- Authoritative current admission accepts relevance ratio **or** distinctive token overlap count (not only the soft activation floor).
- Evidence-linked relevance aggregates multiple supporting episodes with a bounded saturating formula.

### Fixed

- `as_of == valid_at` demo/bench snapshots no longer misclassify as historical retrieval.
- Old but authoritative semantics with explicit query overlap (for example hiking interest) remain eligible without clearing the soft floor.
- Colour and product-fit semantics can be reached through aggregated evidence and entity-linked association.

### Preserved

- Global `retrieval_threshold`, `semantic_soft_admission_floor`, and decay defaults unchanged.
- `SUPERSEDED` cannot use authoritative current admission; historical-intent queries still retrieve superseded slots.
- Working-memory selection unchanged.

### Notes

- No migration required.

## [0.15.3] - 2026-08-28

### Added

- Cardinality-one reconciliation by supporting evidence chronology when world validity windows are unspecified.
- Bounded rank-time evidence-linked semantic relevance from supporting episode statements already in the candidate set.
- Authoritative current semantic admission (`RetrievalEligibility.SEMANTIC_CURRENT_ADMISSION`) for `ACTIVE`, valid, relevant facts without lowering the activation floor.
- `ActivationConfig.enable_semantic_evidence_linking`, `max_evidence_link_derivations`, and `semantic_current_min_relevance`.
- `RetrievalDiagnostics.direct_cue_fit`, `evidence_linked_fit`, and `semantic_relevance` for inspection.
- Package regression tests in `tests/test_semantic_state_associative_recall.py`.

### Changed

- Incremental `process()` restores `slot_key` from stored semantic memories when hydrating revision inputs.
- Successor selection for supersession follows evidence/validity chronology rather than always treating the incoming candidate as successor.
- `inspect_recall()` can report `FILTERED_SEMANTIC_STATUS` when superseded semantics block current admission.

### Fixed

- Competing cardinality-one claims without explicit validity windows reconcile to a single `ACTIVE` authority (for example jacket size L then M).
- Plain-language cues can reach semantics whose predicates are absent from the query via evidence-linked relevance.
- Long-lived relevant `ACTIVE` semantics admit through current-authority relevance without bypassing unrelated facts.

### Preserved

- `SemanticMemoryStatus.ACTIVE` remains the current-authority status; no rename to `CURRENT`.
- Global `retrieval_threshold`, `semantic_soft_admission_floor`, and decay defaults unchanged.
- `TemporalRetrievalMode.CURRENT` is not broadened to `valid_at is not None`.
- Tied evidence chronology for unspecified ONE competitors still yields `CONFLICTS`.

### Notes

- No migration required.

## [0.15.2] - 2026-08-27

### Added

- Lexical semantic slot matching for plain-language string cues via predicate tokenisation and statement/object overlap.
- Bounded semantic soft admission with `semantic_soft_admission_floor`, `max_soft_admitted_semantics`, and `lexical_slot_min_overlap` on `ActivationConfig`.
- `RecallInspectionDisposition.FILTERED_BELOW_SOFT_FLOOR` and `FILTERED_INSUFFICIENT_RELEVANCE` for clearer inspection outcomes.
- Package regression tests for long-horizon semantic recall in `tests/test_long_horizon_semantic_recall.py`.

### Changed

- NEUTRAL and HISTORICAL string cues can open semantic slot admission when lexical relevance matches; structured predicate/entity cues are unchanged.
- Soft admission applies an activation floor for lexical text-only cues; structured cues bypass the floor.
- Historical soft admission allows visible superseded revisions at `valid_at`; live recall still requires `ACTIVE` semantics.

### Fixed

- Long-lived `ACTIVE` semantic facts (for example current jacket size) can be soft-admitted for relevant plain-language queries without lowering the global retrieval threshold.
- `inspect_recall()` distinguishes below-threshold, below soft floor, and insufficient lexical relevance rejections.

### Preserved

- Global `retrieval_threshold`, `decay`, and `time_unit_seconds` defaults unchanged.
- 0.15.1 evidence chronology and processing-cadence invariance.
- Historical structured admission and superseded SUPPORT exclusion on live current-state recall.

### Notes

- No migration required.

## [0.15.1] - 2026-08-27

### Added

- `Memory.inspect_recall()` for bounded recall inspection with terminal dispositions, cognitive trace detail, and activation components.
- Derived cognitive activation references (`ENCODED`, `SUPPORTED`) from episode and semantic evidence chronology.
- `CognitiveReferenceTrace`, `CognitiveTraceOrigin`, `RecallInspectionResult`, and `RecallInspectionDisposition` public models.
- `InspectableDeclarativeActivator` protocol for inspection-capable activators.
- `RecallInspectionUnsupportedError` when a custom activator does not support inspection.
- Package regression tests for processing-cadence recall stability in `tests/test_incremental_recall_stability.py`.

### Changed

- Declarative base-level activation no longer synthesizes an implicit trace from storage `created_at`.
- Episode encoding references use `ended_at`; semantic support references use supporting episode evidence times.
- Recall and forgetting share the same derived cognitive trace builder.
- PostgreSQL semantic reconciliation passes `as_of` when creating new semantic memory rows.

### Fixed

- Incremental and deferred `process()` cadence no longer produces materially different recall activation for equivalent source evidence.
- Historical import and backfill no longer receive artificial recency from batch materialisation timestamps.

### Preserved

- `recall()` result shape and semantics; inspection is additive.
- Persisted `RETRIEVED` / `REHEARSED` access references and learning reinforcement traces.
- Retrieval threshold, forgetting, supersession, and working-memory selection behaviour.

### Notes

- No migration required.
- **CogKuraBench 0.3.1** (`customer_decision_context_v1`, cogkura backend): incremental standard replay raw recall improved from 0 to 1; evidence-group coverage remains 0/5; `evidence_coverage_at_budget` remains 0.0. All lifecycle cases now report raw recall 1 (cadence parity); query-only prepare no longer diverges from incremental.
- **CogKura Demo 0.3.2** compare (waterproof-jacket, inspect-only): Full History 5/5, Search 4/5, CogKura **0/5** labelled coverage with 0 context tokens (0.15.0 baseline was 2/5). Further retrieval tuning is out of scope for this patch.

## [0.15.0] - 2026-08-22

### Added

- `Memory.process()` orchestrates episodic encoding and semantic consolidation with one shared `as_of` timestamp.
- `Memory.prepare_context()` returns bounded working memory and metamemory assessment in one read operation.
- `MemoryContext` immutable provider-neutral boundary with structured fields and deterministic `render()`.
- `Memory.record_context_use()` records use of selected context memories via existing access semantics.
- Shared declarative retrieval inside `prepare_context()` (one rank pass per call).
- [`docs/application-integration.md`](docs/application-integration.md) and [`examples/application_context.py`](examples/application_context.py).
- [`docs/design-application-integration-memory-context-0.15.0.md`](docs/design-application-integration-memory-context-0.15.0.md).

### Changed

- `select_working_memory()` and `assess_memory()` reuse internal shared retrieval helpers without behaviour change.
- PyPI `Development Status` classifier updated from `2 - Pre-Alpha` to `4 - Beta`.

### Fixed

- Restored naive `valid_at` rejection at the shared declarative ranking boundary so `select_working_memory()`, `assess_memory()`, and `prepare_context()` match `recall()` compatibility.

### Preserved

- All existing lower-level cognitive APIs and presentation-vs-use semantics.
- Working-memory and metamemory candidate-pool compatibility with standalone methods.

### Notes

- No migration required.
- `prepare_context()` raises when metamemory is disabled, matching `assess_memory()`.
- Package `__version__` aligned with `pyproject.toml` (`0.15.0`).

## [0.14.4] - 2026-08-15

### Added

- Structured retrieval diagnostics on `RecallResult.diagnostics` that separate accessibility activation from final rank activation.
- Eligibility and admission diagnostics that expose threshold versus slot-admission pathways.
- Semantic and SUPPORT provenance diagnostics, including selected supporting semantic revision and observation evidence ids.
- [`docs/design-retrieval-diagnostics-support-provenance-0.14.4.md`](docs/design-retrieval-diagnostics-support-provenance-0.14.4.md).

### Fixed

- SUPPORT slot-fit inheritance now keeps derivation-backed semantic revision provenance through ranking diagnostics.

### Preserved

- Query-coverage accessibility and precision-aware lexical ranking.
- Temporal retrieval modes, soft admission semantics, and global ranking.
- Conjunctive structured matching, positive structured slot fit, and stale SUPPORT exclusion.
- Metamemory, working memory, forgetting, and learning behavior.

### Notes

- No migration required.
- `RecallResult.activation` remains accessibility; ranking-specific signals are diagnostic only.
- Package `__version__` aligned with `pyproject.toml` (`0.14.4`).

## [0.14.3] - 2026-08-15

### Fixed

- Structured retrieval cues now apply entity, predicate, and object constraints conjunctively.
- Object constraints are no longer bypassed by higher-priority matching branches.
- Exact semantic slot matches provide positive bounded ranking evidence relative to candidates without applicable slot evidence.
- SUPPORT episodes inherit structured fit only from semantic slots they actually support.
- [`docs/design-conjunctive-slot-ranking-0.14.3.md`](docs/design-conjunctive-slot-ranking-0.14.3.md).

### Preserved

- Query-coverage accessibility and precision-aware lexical ranking.
- Temporal retrieval modes, soft admission, and global ranking.
- Multi-entity conjunction, stale SUPPORT exclusion, metamemory answerability.
- Working memory, forgetting, and learning.

### Notes

- No migration required.
- `RecallResult.activation` remains accessibility; structured adjustment is diagnostic in `reason` only.
- Package `__version__` aligned with `pyproject.toml` (`0.14.3`).

## [0.14.2] - 2026-08-15

### Added

- Explicit internal temporal retrieval modes (`neutral`, `current`, `historical`).
- Deterministic structured semantic-slot fit for eligible-candidate ordering.
- Deterministic metamemory answerability (`resolved`, `unresolved`, `not_applicable`).
- [`docs/design-temporal-slot-answerability-0.14.2.md`](docs/design-temporal-slot-answerability-0.14.2.md).

### Changed

- Historical mode can activate text/entity-derived soft admission; present lifecycle status does not bias historical ranking.
- Semantic slot fit refines eligible-candidate ordering without changing accessibility or the retrieval threshold.
- `MISSING_KNOWLEDGE` distinguishes unresolved knowledge from weak retrieval.

### Preserved

- Accessibility/ranking separation from `0.14.1`.
- Soft admission, global ranking, association, stale suppression, forgetting, learning, and working-memory selection.
- Metamemory monitoring flags and existing confidence thresholds.

### Notes

- No migration required.
- `RecallResult.activation` remains accessibility; structured slot fit is diagnostic in `reason` only.
- Package `__version__` aligned with `pyproject.toml` (`0.14.2`).

## [0.14.1] - 2026-08-15

### Changed

- Lexical current-state detection inspects query text independently of structured predicate/object fields.
- Historical semantic slot admission uses `valid_at` visibility; present `SUPERSEDED` status does not block historical admission.
- Query-coverage partial matching drives accessibility and the retrieval threshold; precision-aware F1 orders eligible candidates only (`enable_text_precision_matching`).
- Current-state activation bonuses apply to cue-matched semantic slots and their SUPPORT episodes, not every ACTIVE memory.
- [`docs/design-retrieval-corrections-0.14.1.md`](docs/design-retrieval-corrections-0.14.1.md).

### Preserved

- `0.14` soft entity admission and global ranking (admission is threshold bypass, not rank priority).
- `0.13` superseded SUPPORT exclusion for live current-state retrieval.
- Working-memory selection, metamemory thresholds, forgetting, and `conjunction_weight`.

### Notes

- No migration required.
- `RecallResult.activation` remains accessibility; internal ranking is diagnostic in `reason` only.
- Package `__version__` aligned with `pyproject.toml` (`0.14.1`).

## [0.14.0] - 2026-08-14

### Added

- Soft entity-based semantic slot admission (`enable_entity_slot_admission`).
- Precision-aware deterministic text matching for declarative partial match and working-memory goal relevance (`enable_text_precision_matching`).
- [`docs/design-retrieval-eligibility-ranking.md`](docs/design-retrieval-eligibility-ranking.md).

### Changed

- Admitted candidates compete in the global activation ranking; admission no longer grants rank priority.
- Current-state lifecycle bias applies only when current-state policy is active (live current/predicate/object cues).
- Historical `valid_at` retrieval does not apply present-day lifecycle bias.
- SUPERSEDED-only SUPPORT exclusion keys off current-state policy, not slot admission alone.
- Working-memory text relevance uses precision-aware F1 matching.

### Preserved

- `0.13` superseded SUPPORT exclusion for live current-state retrieval.
- `0.13` multi-entity conjunction.
- `0.13` incident tag seeding.
- `0.13` metamemory `MISSING_KNOWLEDGE`.
- Same-slot SUPPORT collapse at rank and in working memory.

### Notes

- No migration required.
- Package `__version__` aligned with `pyproject.toml` (`0.14.0`).

## [0.13.0] - 2026-08-14

### Added

- Gated semantic slot admission (`slot_admission_requires_current_state_or_predicate`, `force_slot_admission`).
- Multi-entity conjunction bonus (`enable_multi_entity_conjunction`, `conjunction_weight`).
- Incident cue IDF scaling and tag seeding (`distinctive_token_idf_scale`, `incident_cue_tokens`, `enable_incident_tag_seeding`).
- Hard exclusion of SUPERSEDED-only SUPPORT episodes on current-state recall (`exclude_superseded_support_on_current_state`).
- Metamemory `MemoryAssessmentFlag.MISSING_KNOWLEDGE` with coverage/strength thresholds.
- Working-memory same-slot SUPPORT collapse and stale-goal penalty (`collapse_same_slot_support`, `stale_goal_penalty`).
- Rank-time same-slot SUPPORT collapse (`ActivationConfig.collapse_same_slot_support`).
- [`docs/design-gated-slot-admission.md`](docs/design-gated-slot-admission.md).

### Changed

- `Memory.recall()` passes `valid_at` and an episode slot index into declarative activation.
- Package `__version__` aligned with `pyproject.toml` (`0.13.0`).

### Notes

- Entity ids and incident tags seed spreading/partial match only; they no longer trigger slot admission by default.
- No migration required.

## [0.12.0] - 2026-08-13

### Added

- String-cue entity seeding for spreading activation (`enable_text_entity_seeding`, `seeded_entity_partial_match_weight`).
- Semantic slot admission before the retrieval threshold cut (`enable_semantic_slot_admission`).
- Superseded-slot current-state penalty for supporting episodes; `ActivationComponents.current_state`.
- Numeric-token normalisation for near-duplicate collapse only (`collapse_normalize_numeric_tokens`).
- `Memory.record_access(..., min_score=...)`, `ActivationConfig.access_minimum_score`, and optional access burst limits.
- [`docs/design-string-cues-current-state.md`](docs/design-string-cues-current-state.md).

### Changed

- `recall()` builds an episode support index from superseded semantics (derivation-only when `valid_at is None`).
- In-memory semantic `list(..., status=SUPERSEDED)` returns superseded rows when explicitly requested.
- Spreading activation accepts optional `spread_sources` for seeded entity propagation.

### Notes

- `recall()` is presentation; `record_access()` is use. No migration required.
- Explicit `RetrievalCue.entity_ids` behaviour is unchanged from `0.11` when seeding is disabled.

## [0.11.0] - 2026-08-13

### Added

- Simulated time on `Memory.encode_episodes(..., as_of=...)` and `Memory.consolidate_semantics(..., as_of=...)`.
- Episode visibility at `valid_at` in `recall()`, `select_working_memory()`, and `assess_memory()` (`started_at <= valid_at`).
- Candidate-set IDF for text partial matching (`ActivationConfig.enable_candidate_idf`).
- Near-duplicate collapse at rank time (`enable_duplicate_collapse`, `duplicate_jaccard_threshold`).
- Current-state activation bias for active semantics and configured cue tokens.
- Importance-scaled forgetting and semantic-support protection (`ForgettingConfig`).
- [`docs/design-ranking-time-current-state.md`](docs/design-ranking-time-current-state.md).

### Changed

- Episode and semantic store upserts honour optional `as_of` for `created_at` / `updated_at` (in-memory and Postgres).
- `apply_forgetting()` excludes episodes with `started_at > as_of` and protects supporting episodes from `FORGOTTEN`.

### Notes

- No PostgreSQL migration is required.
- String cues remain the compatibility path; structured `RetrievalCue` fields are unchanged.

## [0.10.0] - 2026-08-12

### Added

- Deterministic metamemory and memory monitoring.
- `Memory.assess_memory()`, `MemoryAssessment`, `MetamemorySignals`, `MetamemoryItem`, `MemoryAssessmentFlag`, `MetamemoryConfig`.
- `MemoryMonitor` protocol and `DeterministicMemoryMonitor`.
- Cue-coverage monitoring, retrieval-strength monitoring, retrieval-weighted evidence confidence.
- Semantic conflict monitoring, observation-provenance diversity, optional evidence freshness.
- Continuous forgetting-pressure monitoring and context-aware learned-utility monitoring.
- Structured diagnostic warning flags.
- Metamemory example and [`docs/metamemory.md`](docs/metamemory.md).

### Changed

- Working-memory relevance matching is shared with metamemory through `algorithms/relevance.py`.
- Learning count aggregation is reusable by working memory and metamemory.

### Notes

- Metamemory is read-only: no `record_access()`, no forgetting lifecycle writes, no learning feedback.
- No overall answer-confidence score is produced.
- No PostgreSQL migration is required.

## [0.9.0] - 2026-08-11

### Added

- Outcome-driven learning via `Memory.learn()` and `Memory.list_learning_state()`.
- `LearningOutcome`, `LearningFeedback`, `LearningConfig`, and persistence through `LearningStore`.
- HELPFUL learning reinforcement traces merged into ACT-R base-level history (without writing to `memory_activation_references`).
- Contextual utility for working-memory selection (`learned_utility_weight`).
- Persistent learned associations for spreading activation (`learned_association_scale`).
- `DeterministicLearningProcessor`, `InMemoryLearningStore`, `PostgresLearningStore`.
- Migration `007_learning_reinforcement.sql`.
- Learning example and [`docs/learning.md`](docs/learning.md).

### Notes

- `learn()` does not call `record_access()`; ACTIVATION ≠ UTILITY ≠ ASSOCIATION.
- `INCORRECT` does not mutate semantic confidence or revisions; corrections stay on the `0.8` observe → consolidate path.

## [0.8.0] - 2026-08-11

### Added

- Temporal semantic reconsolidation with revision history and deterministic relation classification.
- `DeterministicSemanticReconciler` and `SemanticUpdateRelation` (`REINFORCES`, `COEXISTS`, `SUPERSEDES`, `CONFLICTS`).
- `Memory.list_semantic_revisions()` and `valid_at` on `list_semantic_memories()`, `recall()`, and `select_working_memory()`.
- Structured `valid_from` / `valid_until` parsing on `semantic_facts` metadata.
- `SemanticMemoryStore.apply_reconciliation()` with in-memory and PostgreSQL backends.
- Migration `006_semantic_reconsolidation.sql` (`semantic_claim_revisions`, `semantic_revision_relations`, legacy backfill).
- Reconsolidation example and [`docs/reconsolidation.md`](docs/reconsolidation.md).

### Changed

- **Breaking (pre-1.0):** `SemanticConsolidator.consolidate()` returns `list[SemanticRevisionCandidate]`.
- `Memory.consolidate_semantics()` reconciles revisions atomically; `deactivate_missing` removed from this path.
- PostgreSQL semantic `memories.valid_from/until` now store world validity (often `NULL`), not support timestamps.

### Notes

- Unknown temporal chronology yields `CONFLICTS`, not implicit supersession.
- Reconsolidation does not append ACT-R activation references.

## [0.7.0] - 2026-08-11

### Added

- Baddeley-inspired bounded working-memory selection.
- `Memory.select_working_memory()`.
- `WorkingMemoryConfig`, `WorkingMemorySnapshot`, `WorkingMemoryItem`, and `WorkingMemoryComponents`.
- `DeterministicWorkingMemorySelector`.
- Goal-aware working-memory ranking.
- Competitive inhibition for redundant memories.
- Short-timescale working-memory decay and refresh.
- Item and prompt-token budgets.
- Injectable `TokenEstimator` and dependency-free `ApproximateTokenEstimator`.
- Working-memory example and [`docs/working-memory.md`](docs/working-memory.md).

### Notes

- Working memory is transient and not persisted.
- Working-memory decay does not modify ACT-R base-level activation.
- Selection does not automatically reinforce activation history.
- `Memory.recall()` semantics remain unchanged.

## [0.6.0] - 2026-08-10

### Added

- Ebbinghaus-inspired forgetting lifecycle (`ACTIVE` → `FADING` → `FORGOTTEN`) from ACT-R base-level only.
- `MemoryDynamicsStore` with in-memory and PostgreSQL backends.
- `Memory.apply_forgetting()`, `ForgettingConfig`, and `include_forgotten` on `Memory.recall()`.
- `EbbinghausForgettingEvaluator` and `ActivationReferenceTrace` weighted base-level activation.
- `ActivationStore.compact_references()` and `list_reference_traces()` (replaces `list_reference_times`).
- Migration `005_forgetting_dynamics.sql` (`memory_dynamics`, reference `weight` column).
- [`docs/forgetting.md`](docs/forgetting.md) and forgetting/compaction tests.

### Changed

- **Breaking:** `ActivationStore.list_reference_times()` removed; use `list_reference_traces()`.
- `Memory.record_access()` reactivates forgotten/fading dynamics for evaluated identities.
- `Memory.clear()` clears dynamics after activation references.
- `MemoryReference.weight` defaults to `1` (weighted compaction merges preserve unit-weight semantics).

### Notes

- Cognitive forgetting excludes memories from recall; it does not delete stored episodes or semantic claims.
- `Memory.sleep()` remains a synchronous no-op; call `apply_forgetting()` explicitly.

## [0.5.0] - 2026-08-09

### Added

- Spreading activation (`DeterministicSpreadingActivator`) with bounded multi-hop entity–memory propagation.
- `ActivationConfig` fields: `spreading_decay`, `spreading_max_hops`, `spreading_min_activation`.
- `tests/test_spreading_activation.py` and spreading evaluation fixture.
- [`docs/spreading-activation.md`](docs/spreading-activation.md).

### Changed

- **Breaking:** Project renamed from Cognema to Cogkura.
- **Breaking:** PyPI package and import path are now `cogkura` (`pip install cogkura`, `from cogkura import Memory`).
- **Breaking:** PostgreSQL schema default is now `cogkura` (was `cognema`).
- **Breaking:** Demo/integration env vars are now `COGKURA_POSTGRES_*` (was `COGNEMA_POSTGRES_*`).
- Website and repository URLs updated to `cogkura.com` and `github.com/cogkura/cogkura`.
- Spreading activation is enabled by default (`enable_spreading_activation=True`). Disable to reproduce `0.4` recall behaviour.

## [0.4.0] - 2026-08-07

### Added

- ACT-R declarative activation (`ACTRDeclarativeActivator`) with base-level and partial matching.
- Activation models (`RetrievalCue`, `ActivationConfig`, `ActivationComponents`, `MemoryReference`, etc.).
- `ActivationStore` with in-memory and PostgreSQL backends.
- `Memory.record_access()` for explicit reinforcement.
- Migration `004_declarative_activation.sql` (`memory_activation_references`).
- `examples/declarative_activation.py` and evaluation fixture tests.

### Changed

- **Breaking:** `Memory.recall()` now ranks episodic and semantic memories (not observations).
- **Breaking:** `RecallResult` references `StoredEpisode | StoredSemanticMemory` with activation metadata.
- Package version bumped to `0.4.0`.
- `Memory.clear()` order is now activation → semantic → episodic → observations.
- PostgreSQL apps should pass `PostgresActivationStore` alongside other Postgres stores.

### Removed

- Observation token-overlap placeholder retrieval.

## [0.3.0] - 2026-08-05

### Added

- Semantic domain models (`SemanticMemoryInput`, `StoredSemanticMemory`, `SemanticConsolidationResult`, and related enums).
- `MetadataSemanticExtractor` reading `observation.metadata["semantic_facts"]` with malformed-entry rejection counting.
- `ComplementaryLearningSemanticConsolidator` with canonicalisation, recurrence promotion, contradiction handling, and deterministic statement projection.
- `SemanticMemoryStore` protocol with in-memory and PostgreSQL backends (`semantic_claims`, `memory_derivations`).
- `ObservationStore.get_many()` for tenant-scoped observation loads by Cogkura ID.
- `Memory.consolidate_semantics()` and `Memory.list_semantic_memories()` public APIs.
- Migration `003_semantic_consolidation.sql` and example init SQL sync.
- `examples/semantic_consolidation.py` and evaluation fixture tests.

### Changed

- Package version bumped to `0.3.0`.
- `Memory.clear()` order is now semantic → episodic → observations.
- PostgreSQL apps should pass `PostgresSemanticMemoryStore` alongside observation and episode stores.

## [0.2.0] - 2026-08-04

### Added

- Observation policy output persisted on `StoredObservation` (`attention_score`, `retention_class`, `policy_reasons`).
- Episode domain models (`EpisodeInput`, `StoredEpisode`, `EpisodeEncodingResult`, and related types).
- `DeterministicEpisodicEncoder` with conversation/thread grouping, time-gap segmentation, salience scoring, and evidence links.
- `EpisodeStore` protocol with in-memory and PostgreSQL backends (`cogkura.memories`, `memory_evidence`, `memory_entities`).
- `Memory.encode_episodes()` and `Memory.list_episodes()` public APIs.
- Migration `002_episodic_memory.sql` and multi-file `apply_migrations()` runner.
- Unit tests for episode models, encoder, stores, facade, and migration runner.

### Changed

- Package version bumped to `0.2.0`.
- `Memory.clear()` now clears episodes before observations.
- PostgreSQL example init SQL synced with `002` schema for fresh Docker volumes.

## [0.1.0] - 2026-08-04

### Added

- Observation models and ingestion pipeline (`ObservationInput`, revisions, policies, retention).
- `ObservationStore` and `CheckpointStore` protocols.
- In-memory and PostgreSQL observation stores (Postgres via optional `cogkura[postgres]`).
- `PostgresTableSource` with compound `(updated_at, id)` cursors and soft-delete column support.
- `Memory.observe()`, `Memory.ingest()`, and tenant-scoped `Memory.recall()`.
- Revision history for create, update, delete, and restore.
- Docker PostgreSQL example under `examples/postgres_datasource/`.
- Unit tests and optional `@pytest.mark.postgres` integration tests.

### Changed

- Package version bumped to `0.1.0`.
- Single observation-based API: removed `MemoryEvent`, string `observe`, and event `MemoryStorage`.
- `RecallResult` now references `StoredObservation`.
- Roadmap: observation ingestion is `0.1`; episodic memory moves to `0.2`, with later milestones shifted accordingly.
- Documentation updated for observation architecture and deployment models.

## [0.0.1] - 2026-08-03

### Added

- Initial open-source package structure under `src/cogkura`.
- Public API exports: `Memory`, `MemoryEvent`, and `RecallResult` (superseded in `0.1.0`).
- `MemoryEvent` and `RecallResult` typed models with validation (event path removed in `0.1.0`).
- Storage protocol and `InMemoryStorage` backend (replaced by observation stores in `0.1.0`).
- Deterministic token-overlap recall implementation.
- Test suite for models, storage, and memory behavior.
- Project documentation, contribution policies, and security policy.
- GitHub Actions CI and Trusted Publishing workflow.
