# CogKura Core 0.20.4 – M2.1-CI: Retrieval Cue Integrity and Admission Acceptance

**Status:** Proposed  
**Target:** Core 0.20.4  
**Parent milestone:** M2.1 – Cue-Dependent Retrieval and Bounded Candidate Competition  
**Predecessor:** M2.1-CA – Cognitive Admission and Population-Stable Retrieval Contracts  
**Classification:** Bounded correctness extension  
**Current decision:** D – Broader architecture remains unresolved  
**Baseline checkpoint:** `ae24e1b`  
**Blocks:** M2.1c authorisation, M2.1 completion and Core 0.20.4 release

---

## 1. Background

Core 0.20.4 was originally intended to address evidence integrity and answerability following the identification of historical evidence suppression during near-duplicate collapse.

The subsequent investigations have exposed additional weaknesses in cognitive admission, activation, retrieval ranking and cue construction.

The latest M2.1-CA implementation established two important findings.

### 1.1 Admission integrity

A supporting episode could remain soft-admitted after the semantic memory providing its admission justification was excluded by a semantic admission cap.

A working-tree correction has been implemented.

The correction:

- Prevents unsupported admission through a capped semantic memory.
- Preserves valid support through another admitted semantic parent.
- Preserves independent normal-threshold admission.
- Reproduces the original defect on the pre-fix checkpoint.
- Passes the applicable regression on SQLite and PostgreSQL.

The correction has not yet been independently accepted.

### 1.2 Retrieval cue integrity

The activation-only IDF correction was rejected because incidental entity seeding continued to change effective activation under unrelated population growth.

The scope-aware ranking prototype retained both IDF-sensitive incident fixtures.

However:

- An inferred entity still reversed the relative ordering of a fixed candidate pair.
- The full experimental implementation introduced an interference regression.

Neither scoring experiment was applied to production scoring.

These findings indicate that population dependence can originate upstream of the scoring calculation, through the construction and expansion of retrieval cues.

### 1.3 Current validation baseline

| Validation | Result |
|---|---:|
| Full-suite passed | 1,118 |
| Full-suite skipped | 69 |
| Full-suite expected failures | 14 |
| Later focused-suite passed | 113 |
| Later focused-suite expected failures | 14 |
| Ruff | Passed |
| MyPy | Passed |
| Targeted SQLite/PostgreSQL parity | Passed |
| Scale performance evidence | Preliminary |
| Complete release performance gate | Incomplete |
| Production scoring | Unchanged |
| CA1 correction | Implemented, not accepted |
| Architecture decision | D |
| M2.1c | Not authorised |
| Bench ambiguity | Unresolved |
| Core 0.20.4 | Blocked |

The admission correction and associated investigation work remain uncommitted at the commencement of this design.

### 1.4 References

- `docs/findings/0.20.4-m21-ca-decision.md`
- `docs/findings/0.20.4-m21-ca-admission-contract.md`
- `docs/findings/0.20.4-m21-ar-retrieval-review.md`
- `docs/decisions/0.20.4-m21-ar-retrieval-architecture.md`
- Parent M2.1-CA design note.
- Parent M2.1 design note.
- Parent Core 0.20.4 design note.

---

## 2. Release philosophy and investigation boundary

Core 0.20.4 has expanded considerably beyond its original scope.

The objective of this extension is to reach a defensible, release-ready resolution rather than an exhaustive or theoretically optimal cognitive retrieval architecture.

Future development and real-world usage through CogKura Agent, Bench and Demo will provide additional evidence for improving cognitive retrieval.

### 2.1 Required standard

The implementation must be:

- Cognitively defensible.
- Correct against established behavioural contracts.
- Deterministic under equivalent controlled conditions.
- Compatible with existing cognitive mechanisms.
- Sufficiently performant.
- Supported by reproducible regression evidence.

The implementation need not:

- Represent the optimal possible cognitive model.
- Resolve every conceivable retrieval ambiguity.
- Guarantee retrieval of every relevant memory.
- Infer every potentially meaningful association.
- Preserve every incidental numerical score.
- Introduce a comprehensive entity-understanding mechanism.
- Anticipate all future production workloads.

### 2.2 Correctness versus optimisation

Demonstrated correctness defects remain distinct from opportunities for improvement.

| Category | Disposition |
|---|---|
| Unsupported soft admission | Correct within the current release |
| Demonstrated unjustified activation changes | Correct within the current release |
| Demonstrated population-driven ranking reversals | Correct within the current release |
| Regression in established interference behaviour | Prevent or resolve |
| Existing mandatory bounded retrieval failures | Resolve through the appropriate milestone |
| Better retrieval of ambiguous entities | Potential future improvement |
| More sophisticated semantic association inference | Potential future improvement |
| Optimal cue weighting across every workload | Future empirical development |
| Additional cognitive realism | Future research |

Known release blockers shall not be silently reclassified as optimisation opportunities.

If a demonstrated defect requires substantial further redesign, its disposition must be established through an explicit release-scope decision.

### 2.3 Stopping principle

Once an implementation satisfies the established correctness, cognitive preservation and release requirements, further calibration shall stop.

The absence of a demonstrably optimal formulation shall not prevent acceptance.

---

## 3. Governing architectural principles

### Principle 1 – Admission justification integrity

Admission justification must remain valid throughout the applicable admission process.

A memory admitted through an existing supporting relationship must retain a valid admission justification after relevant caps, exclusions and admission constraints have been applied.

Independent normal admission and alternative valid supporting relationships remain authoritative.

### Principle 2 – Retrieval input integrity

Population-invariant scoring requires population-stable retrieval inputs.

A scoring calculation cannot provide meaningful population invariance if unrelated population growth changes the cues supplied to it.

This principle applies to effective retrieval cues, not every intermediate entity discovery.

Dynamic cue expansion remains permissible where supported by meaningful contextual or associative evidence.

---

## 4. Objectives

This extension shall:

- Independently validate and accept or reject the CA1 admission correction.
- Identify the source of incidental entity seeding.
- Establish the provenance and purpose of effective retrieval cues.
- Prevent unrelated population growth from introducing unjustified effective cues.
- Preserve existing contextual and associative retrieval.
- Re-evaluate the previously investigated scoring candidates using controlled cue inputs.
- Attribute and resolve the experimental interference regression.
- Establish whether M2.1c can be authorised.
- Prevent further uncontrolled expansion of Core 0.20.4.

### 4.1 Non-objectives

This extension shall not introduce:

- A general redesign of cognitive activation.
- A replacement entity extraction system.
- A new semantic classification model.
- A new embedding or language model dependency.
- A comprehensive knowledge graph.
- Persistent cue provenance infrastructure.
- New unrestricted soft-admission routes.
- Larger retrieval or working-memory limits.
- A lower activation threshold.
- Further unrestricted calibration sweeps.
- Broader M3 evidence-aware selection changes.
- M2.1c implementation before explicit authorisation.

---

## 5. Logical architecture

The investigation shall focus on the following logical retrieval stages.

```text
Retrieval intent
       |
       v
Explicit query and contextual cues
       |
       v
Entity discovery and cue inference
       |
       v
Justified contextual and associative expansion
       |
       v
Effective retrieval cues
       |
       v
Cognitive activation
       |
       v
Normal or governed soft admission
       |
       v
Individual retrieval ranking
       |
       v
Bounded candidate competition
       |
       v
Working-memory selection
       |
       v
Delivered evidence and assessment
```

The existing implementation may combine or interleave these responsibilities.

This design does not mandate a new retrieval pipeline.

Its purpose is to identify where unintended population dependence enters the current pipeline and correct the smallest responsible mechanism.

---

# 6. Implementation work packages

## CI1 – Independent CA1 admission acceptance

### Objective

Complete the independent acceptance of the implemented admission correction without requiring resolution of the broader scoring architecture.

### 6.1 Admission contract

A supporting episode may remain admissible where:

1. It independently satisfies normal admission.
2. At least one valid admitted parent provides an existing soft-admission justification.
3. Another established admission route applies.

An episode shall not remain soft-admitted solely because a parent provided provisional support before being excluded by an applicable admission cap.

Conceptually:

```text
EpisodeAdmissible =
    HardEligible
    AND
    (
        NormalAdmission
        OR ValidExistingSoftAdmission
    )
```

Where parent-dependent soft admission applies, its justification must reference a parent retained at the relevant admission boundary.

This requirement does not mean that a supporting episode must always be removed whenever its parent is omitted from the final rendered context. Admission, bounded retrieval and final working-memory selection remain distinct stages.

### 6.2 Required controls

| ID | Scenario | Required behaviour |
|---|---|---|
| CI1-01 | Sole supporting parent excluded by cap | Unsupported episode excluded |
| CI1-02 | Alternative admitted parent remains | Valid soft admission preserved |
| CI1-03 | Episode independently satisfies threshold | Normal admission preserved |
| CI1-04 | All applicable parents excluded | No unsupported parent-dependent admission |
| CI1-05 | Equivalent repeated executions | Deterministic admission outcome |
| CI1-06 | Existing semantic soft admission | Existing behaviour preserved |
| CI1-07 | Existing supporting episode admission | Existing behaviour preserved |
| CI1-08 | Hard eligibility restriction | No admission bypass |
| CI1-09 | Usage attribution | No unintended usage event |
| CI1-10 | SQLite and PostgreSQL | Equivalent observable behaviour |

Where the existing implementation permits recursive or circular supporting relationships, validate that the correction cannot create self-justifying admission.

No new graph mechanism is required where those relationships cannot occur.

### 6.3 Repository isolation

Separate the admission correction and its regression coverage from the rejected scoring experiments.

The accepted correction must be independently reviewable and revertible.

Investigation findings and expected-failure coverage may be retained in separate commits.

### 6.4 Validation

Validate the exact proposed acceptance revision against:

- The applicable focused regression suite.
- The complete Core regression suite.
- Targeted SQLite and PostgreSQL parity.
- Applicable performance requirements.
- Required state-integrity checks.
- Ruff, formatting and MyPy.

Existing validation evidence may be reused where it applies to the exact proposed correction and satisfies the established methodology.

The preliminary state-verified scale comparison shall not be represented as completion of the full performance gate.

### CI1 acceptance

CI1 may be accepted independently when:

- The admission defect is resolved.
- Alternative valid admission routes remain intact.
- No new regression is introduced.
- Applicable backend, performance and state-integrity requirements pass.
- Explicit approval is recorded.

Acceptance of CI1 does not imply activation acceptance, M2.1c authorisation or release readiness.

---

## CI2 – Retrieval cue provenance

### Objective

Identify where effective retrieval cues originate and how inferred cues become influential.

### 6.5 Logical cue categories

Distinguish the following categories where present in the existing implementation.

| Cue category | Origin |
|---|---|
| Explicit query cue | Supplied retrieval intent |
| Explicit contextual cue | Supplied subject, entity or context |
| Established associative cue | Existing meaningful cognitive relationship |
| Inferred cue | Entity or context discovered during retrieval |

These are diagnostic categories.

The implementation does not need to introduce new persistent cue types or public interfaces.

### 6.6 Cue lifecycle

For each applicable cue, identify:

- Its original source.
- How it was discovered or constructed.
- Whether it was explicitly supplied or inferred.
- Why it contributes to effective retrieval.
- Which activation or ranking contributions consume it.
- Whether equivalent cue representations already exist.

The purpose is to distinguish entity discovery from the decision to use a discovered entity as an active retrieval cue.

### 6.7 Paired execution trace

Reproduce the relevant population-growth failures using controlled paired executions.

Hold constant:

- Retrieval intent.
- Target memory content.
- Target memory age.
- Evaluation time.
- Recorded use.
- Explicit contextual inputs.
- Established relevant associations.
- Other applicable cognitive state.

Vary only the unrelated memory population.

Capture the following stages.

| Stage | Diagnostic information |
|---|---|
| Query construction | Explicit cues |
| Context construction | Subject and contextual cues |
| Entity seeding | Discovered and active inferred entities |
| Associative expansion | Additional cues and their justification |
| Activation | Applicable contribution values |
| Admission | Normal or soft-admission outcome |
| Ranking | Individual scores and fixed-pair ordering |
| Interference | Applicable interference contributions |
| Working memory | Selected context |

Record the first consequential divergence between the two executions.

Where practical, trace later divergences back to their original source rather than treating each downstream effect as an independent defect.

### CI2 acceptance

CI2 is complete when:

- The effective cue construction path is understood.
- The reported entity-seeding failures are reproducible.
- The first consequential divergence is identified.
- Relevant existing cue consumers are documented.
- No speculative replacement scoring mechanism has been introduced.

---

## CI3 – Entity seeding integrity

### Objective

Prevent incidental entity discovery from introducing unjustified retrieval influence.

### 6.8 Discovery is not relevance

A discovered entity may be useful for contextual reinstatement or associative recall.

However, its discovery does not automatically establish that it is relevant to the retrieval intent.

For example:

```text
Retrieval intent:
    What caused the database connection failure?

Relevant memory:
    An expired connection pool caused intermittent failures.

Unrelated memory:
    The finance team maintains an employee database.
```

The unrelated memory contains a shared retrieval word and an additional entity.

Its presence must not independently promote the finance team into an influential retrieval cue for the original incident without an established contextual or associative justification.

### 6.9 Preserve existing justified inference

The correction must preserve applicable:

- Explicit entity retrieval.
- Subject-only retrieval.
- Encoding specificity.
- Context reinstatement.
- Spreading activation.
- Relevant entity inference.
- Low-overlap associative recall.

Do not disable inferred entities globally.

### 6.10 Minimal correction

Investigate the smallest correction to the identified cue-construction defect.

Possible directions include:

- Preventing incidental lexical matches from independently promoting an entity.
- Requiring an existing contextual or associative justification for consequential entity seeding.
- Separating discovered entities from effective retrieval cues.
- Correcting duplicated explicit and inferred cue contributions.
- Constraining expansion to the existing intended retrieval context.

These are implementation options, not mandated algorithms.

The correction shall not introduce a general-purpose mechanism for determining semantic relevance.

### 6.11 Scope and determinism

Entity seeding must preserve existing scope and access restrictions.

Equivalent retrieval inputs and relevant cognitive state must produce equivalent effective cue behaviour.

Where genuinely relevant associations change, inferred cues may legitimately change.

### CI3 acceptance

CI3 is complete when:

- The demonstrated incidental entity-seeding defect is corrected.
- Existing valid entity inference remains available.
- Associative and contextual retrieval controls pass.
- No new cognitive regression is introduced.
- The correction remains narrowly scoped.

---

## CI4 – Effective cue population invariance

### Objective

Establish stability of effective retrieval inputs under controlled unrelated population growth.

### 6.12 Required property

Conceptually:

```text
Q_effective = Q_explicit + Q_justified
```

Where:

- `Q_explicit` represents explicitly supplied retrieval cues.
- `Q_justified` represents contextual or associative expansion justified by existing cognitive mechanisms.

The expression represents logical composition rather than a required arithmetic calculation.

For an unchanged retrieval intent and relevant cognitive state:

```text
EffectiveCues(q, M) =
EffectiveCues(q, M + U)
```

Where `U` is an additional unrelated population that does not change legitimate inputs to effective cue construction.

Equivalence concerns consequential cues, their contributions and their applicable justification.

Intermediate discovery lists need not be identical where their differences have no unjustified effect on retrieval.

### 6.13 Required population controls

| ID | Scenario | Required behaviour |
|---|---|---|
| CI4-01 | Unrelated in-scope growth | No unjustified effective cue change |
| CI4-02 | Unrelated shared-word growth | No unjustified effective cue change |
| CI4-03 | Incidental new entity | No unjustified cue promotion |
| CI4-04 | Out-of-scope growth | No scoped cue effect |
| CI4-05 | Duplicate subject/entity representation | No artificial cue reinforcement |
| CI4-06 | Explicitly supplied entity | Existing contextual influence preserved |
| CI4-07 | Genuine new relevant association | Legitimate cue expansion remains possible |
| CI4-08 | Equivalent small and scale fixtures | Equivalent applicable cue construction |
| CI4-09 | Subject-only retrieval | Existing contextual recall preserved |
| CI4-10 | Low-overlap associative retrieval | Existing intended behaviour preserved |

### 6.14 Downstream validation

After cue-construction correction, repeat the existing population tests for:

- Effective activation.
- Activation threshold crossing.
- Normal admission.
- Existing justified soft admission.
- Fixed-pair relative ranking.
- Shared-word population effects.

Cue stability alone shall not be treated as proof of downstream scoring stability.

Any remaining independent scoring defect must remain visible.

### CI4 acceptance

CI4 is complete when:

- Effective retrieval cues remain stable under the characterised unrelated-growth conditions.
- Genuine relevant expansion remains possible.
- Existing cue-based cognitive behaviour is preserved.
- Remaining downstream population effects are independently attributed.

This acceptance does not require perfect entity inference across arbitrary unseen retrieval intents.

---

## CI5 – Controlled scoring re-evaluation

### Objective

Determine whether the previous activation and ranking candidates become acceptable once the demonstrated cue-construction defects are resolved.

### 6.15 Retain existing candidates

The investigation shall initially be limited to:

1. Existing production scoring.
2. The previously investigated activation-only IDF correction.
3. The previously investigated scope-aware ranking formulation.
4. The minimum justified composition of accepted corrections.

Do not introduce another general scoring formulation unless the existing candidates demonstrably cannot satisfy their defined responsibilities.

### 6.16 Fixed-cue diagnostic experiments

Where necessary, compare the formulations while holding effective retrieval cues constant.

This shall help distinguish:

- Defects originating in cue construction.
- Defects originating in activation.
- Defects originating in ranking.
- Interactions between these responsibilities.

Fixed-cue experiments are diagnostic only.

The final production implementation must construct its own cues and satisfy the applicable end-to-end contracts.

A formulation shall not be accepted solely because it passes with artificially supplied stable cues.

### 6.17 Activation-only correction

Re-evaluate the activation-only IDF correction against the corrected cue-construction behaviour.

The candidate must satisfy:

- Activation population invariance.
- Threshold stability.
- Applicable shared-word controls.
- Existing normal and soft-admission behaviour.
- Diagnostic accuracy.
- Associative retrieval.
- Recency and recorded-use behaviour.
- Forgetting and interference.
- Working-memory compatibility.

A remaining independent ranking defect does not automatically prevent partial acceptance of an otherwise correct activation change.

Such a defect remains a release blocker.

### 6.18 Scope-aware ranking correction

Re-evaluate the previously investigated scope-aware ranking formulation.

Retain both IDF-sensitive incident fixtures.

Validate:

- Unrelated population growth.
- Shared-word population growth.
- Inferred-entity population effects.
- Fixed-pair relative ordering.
- Direct retrieval.
- Associative retrieval.
- Established accessibility.
- Interference.
- Working-memory selection.

The previous interference regression must be understood before accepting the formulation.

### 6.19 No unnecessary optimisation

Do not optimise additional ranking positions or introduce further numerical refinements once the required contracts are satisfied.

In particular, the wider scale incident and migration ranking failures shall not be used to repeatedly increase activation or cue influence.

Where the remaining failure is demonstrated to concern bounded competition among admissible memories, it belongs to the M2.1c decision.

### CI5 acceptance

CI5 is complete when:

- Existing candidates have been re-evaluated using corrected cue construction.
- Activation and ranking defects are independently attributable.
- Each candidate has an explicit acceptance or rejection decision.
- Any accepted correction is independently reviewable.
- No further unrestricted calibration is required.

---

## CI6 – Interference preservation

### Objective

Determine the cause of the experimental interference regression and prevent degradation of established interference behaviour.

### 6.20 Reproduce the failure

Reproduce the interference regression from the scope-aware ranking experiment.

Record:

- Retrieval intent.
- Competing memories.
- Expected interference behaviour.
- Effective cue set.
- Activation contributions.
- Ranking contributions.
- Relevant persistent cognitive state.
- Observed experimental outcome.

### 6.21 Isolate the cause

Compare the interference scenario under:

1. Existing production scoring.
2. The rejected full ranking experiment.
3. Equivalent fixed effective cues.
4. Corrected cue construction.
5. The proposed final scoring composition.

Determine whether the regression originates from:

- Incidental cue expansion.
- Changed activation.
- Changed ranking.
- Changed candidate competition.
- Duplicate scoring contributions.
- Changed interference calculation.
- Unexpected cognitive state transitions.

### 6.22 Preserve the existing contract

Do not weaken interference simply to improve direct retrieval.

Where the existing assertion protects an established cognitive behaviour, it shall remain authoritative.

If it instead protects incidental numerical behaviour, any proposed assertion amendment requires explicit review.

### CI6 acceptance

CI6 is complete when:

- The interference regression is explained.
- The accepted implementation preserves established interference behaviour.
- Retrieval-induced inhibition remains intact.
- Relevant persistent state transitions remain correct.
- No unnecessary interference redesign is introduced.

---

## CI7 – Integrated acceptance and release-scope decision

### Objective

Determine whether the narrowly scoped extension has established a sufficiently sound architecture to proceed.

### 6.23 Independent acceptance

The following may be accepted separately:

- CA1 admission correction.
- Retrieval cue-construction correction.
- Activation-only correction.
- Population-stable ranking correction.

Each accepted correction requires its applicable correctness, compatibility, backend, performance and state-integrity evidence.

Acceptance of one correction does not imply acceptance of the complete architecture.

### 6.24 Architecture acceptance

The complete architecture may be accepted when:

| Contract | Required outcome |
|---|---|
| Admission justification integrity | Pass |
| Existing normal and soft admission | Preserved |
| Effective cue integrity | Pass |
| Population-invariant activation | Pass |
| Population-invariant eligibility | Pass |
| Shared-word population controls | Pass |
| Relative-order invariance | Pass |
| Useful IDF-sensitive retrieval behaviour | Preserved |
| Associative retrieval | Preserved |
| Interference | Preserved |
| Working-memory contract | Pass |
| Evidence integrity | Pass |
| Backend parity | Pass |
| Applicable performance gates | Pass |
| Persistent state integrity | Pass |

The remaining bounded retrieval failures must be independently attributed.

### 6.25 M2.1c decision

M2.1c may be authorised only when the accepted architecture provides a sound admission and individual-ranking foundation.

Any remaining target evidence must be demonstrably admissible through an existing valid admission route.

M2.1c shall not be used to conceal:

- Unsupported admission.
- Unresolved activation defects.
- Unjustified cue expansion.
- Population-dependent relative ordering.
- Interference regressions.

M2.1c remains a bounded candidate competition mechanism.

### 6.26 Release-scope decision

If the extension cannot establish an acceptable architecture without substantial additional redesign, stop and return for an explicit release-scope decision.

The decision shall consider:

- Which independently correct changes have been established.
- Which demonstrated defects remain unresolved.
- The practical impact of each remaining defect.
- Whether the original 0.20.4 objectives can be completed independently.
- Whether an additional minor-version architectural milestone is more appropriate.
- The implications for CogKura Agent, Bench and Demo.

No unresolved release requirement may be waived implicitly.

---

## 7. Regression management

### 7.1 Expected-failure inventory

Maintain an explicit inventory of all fourteen expected failures.

Assign each to its demonstrated architectural responsibility.

Suggested categories:

| Category | Responsibility |
|---|---|
| Admission justification | CI1 |
| Cue construction and entity seeding | CI2–CI4 |
| Activation population dependence | CI5 |
| Threshold and admission stability | CI5 |
| Relative ranking and shared-word effects | CI4–CI5 |
| Interference | CI6 |
| Bounded candidate competition | Conditional M2.1c |
| Other evidence integrity defects | Applicable parent milestone |

The exact allocation shall be derived from the existing tests rather than assumed from their names.

### 7.2 Expected-failure conversion

Convert strict expected failures into normal passing regressions when their underlying defects have been resolved.

Do not:

- Weaken established assertions.
- Change fixture data solely to obtain passing results.
- Relax retrieval limits.
- Lower activation thresholds.
- Conceal new regressions through expected-failure classification.

Any proposal to defer a known defect requires explicit release-scope approval.

### 7.3 Skipped tests

Review the increase from 68 to 69 skipped tests.

Establish whether the additional skip is relevant to the admission correction or scoring investigations.

Applicable tests must be executed where possible.

Remaining skips require documented justification.

### 7.4 Independent validation

Retain the existing independent cognitive controls.

Where a new correction requires additional validation, use a small representative set of previously unused scenarios.

Do not expand the test matrix indefinitely after the applicable behavioural contracts have been established and demonstrated.

---

## 8. Backend, performance and state integrity

Existing Core 0.20.4 validation requirements remain authoritative.

### 8.1 Backend parity

Validate accepted changes against SQLite and PostgreSQL.

Targeted parity evidence may support independent correction acceptance where it covers the affected behaviour and satisfies the applicable gate.

The complete release parity requirement remains distinct.

### 8.2 Performance

Retain the established 12,500-observation fixture and existing performance methodology.

Measure applicable:

- Cue construction latency.
- Entity seeding and expansion latency.
- Activation calculation latency.
- Admission processing latency.
- Retrieval and preparation latency.
- Median and p95 latency.
- Candidate processing volume.
- Database operations.
- Memory consumption.
- Revision-history growth.

Do not introduce new persistent statistics, indexes or caches unless demonstrated necessary.

The preliminary scale comparison is useful evidence but does not complete the release performance gate.

### 8.3 Per-timed-run verification

Every accepted timed run must be followed by the required state verification.

Independent snapshot-based integrity runs remain supplementary.

Verify applicable:

- Memory-use transitions.
- Observation integrity.
- Established memory strength.
- Admission-related state effects.
- Forgetting and interference state.
- Historical revision integrity.
- Provenance.
- Scope isolation.
- Absence of unintended persistent mutations.
- Absence of duplicate cognitive transitions.

---

## 9. Existing limits and release blockers

The established retrieval limits remain unchanged.

| Boundary | Limit |
|---|---:|
| Recall evaluation | 10 |
| Preparation candidate pool | 50 |
| Working-memory capacity | 8 |

The following remain mandatory parent release requirements:

- Smaller incident retrieval regression resolved.
- Scale incident evidence recovered within the required bounded recall results.
- Scale migration evidence recovered within the required bounded recall results.
- Historical retrieval preserved.
- Safe collapse preserved.
- Competing-evidence integrity preserved.
- Required evidence-aware context preparation and assessment work completed.
- Applicable backend, performance and state-integrity gates satisfied.

The separate CogKura Bench ambiguity remains an independent release blocker.

No work under this extension shall implicitly waive these requirements.

---

## 10. Implementation sequence

| Work package | Purpose | Dependency |
|---|---|---|
| CI1 | Independent CA1 acceptance | Isolated correction |
| CI2 | Cue provenance and divergence trace | Reproducible baseline |
| CI3 | Minimal entity-seeding correction | CI2 |
| CI4 | Effective cue population invariance | CI3 |
| CI5 | Controlled scoring re-evaluation | CI4 |
| CI6 | Interference preservation | CI2 and applicable CI5 experiments |
| CI7 | Integrated acceptance and scope decision | Applicable preceding packages |

CI1 may proceed independently of the scoring investigation.

CI2–CI4 shall precede further scoring calibration.

CI6 may begin earlier where the rejected interference experiment is independently reproducible.

---

## 11. Bounded investigation policy

This extension shall operate as one focused implementation and validation cycle.

### 11.1 Permitted investigation

The investigation may:

- Trace existing cue construction.
- Correct demonstrated incidental entity seeding.
- Reuse existing justified inference.
- Re-evaluate the existing scoring candidates.
- Make narrowly scoped compatibility corrections.
- Validate the resulting behaviour.

### 11.2 Expansion restrictions

The investigation shall stop for explicit review if resolution requires:

- A new entity inference architecture.
- A new semantic association architecture.
- A substantially different activation model.
- A broad working-memory redesign.
- New persistent cognitive infrastructure.
- Significant additional scoring experimentation.

Such work may be appropriate for a future minor release, but shall not be introduced incidentally into Core 0.20.4.

### 11.3 Successful stopping condition

Stop investigating when the applicable acceptance contracts are satisfied.

Do not continue because:

- Another formulation might achieve slightly better ranking.
- Additional cognitive mechanisms could improve theoretical realism.
- Further parameters could be tuned.
- More synthetic fixtures could be constructed.
- More sophisticated entity handling could eventually be beneficial.

Record these observations as potential future improvements.

### 11.4 Unsuccessful stopping condition

If the bounded extension cannot satisfy the required contracts:

1. Retain independently accepted corrections.
2. Record the remaining demonstrated defects.
3. Reject unresolved experimental changes.
4. Maintain existing release blockers.
5. Return for an explicit release-scope decision.

Do not initiate another general M2.1 calibration extension automatically.

---

## 12. Additional architectural invariants

The existing parent design invariants remain applicable.

This extension adds the following two invariants.

**I51 – Continuing admission justification**

Every parent-dependent soft-admission decision must retain a valid justification after the applicable admission constraints have been applied.

Independent normal admission and alternative valid admission routes remain authoritative.

**I52 – Effective retrieval cue integrity**

Unrelated population growth must not independently alter consequential retrieval cues or their influence on otherwise unchanged memories.

Legitimate contextual reinstatement and associative expansion remain permissible.

No additional cognitive invariants shall be introduced under this extension unless a demonstrated correctness defect requires explicit review.

---

## 13. Acceptance outcomes

### Outcome A – Architecture accepted

Admission, cue construction, activation, ranking and consumer contracts are satisfied.

**Decision:**

- Accept the independently validated corrections.
- Complete remaining applicable M2.1 validation.
- Skip M2.1c if bounded retrieval requirements are already satisfied.

### Outcome B – Architecture accepted, bounded competition unresolved

The architecture satisfies its contracts, but admissible evidence remains outside the required bounded retrieval results.

**Decision:**

- Accept the independently validated corrections.
- Authorise M2.1c through an explicit separate decision.
- Retain the unresolved bounded retrieval regressions.

### Outcome C – Partial corrections accepted

One or more independently validated corrections satisfy their defined responsibilities, but the complete architecture remains unresolved.

**Decision:**

- Retain accepted corrections.
- Record remaining defects.
- Keep M2.1c unauthorised.
- Return for a release-scope decision where further work exceeds this extension.

### Outcome D – Extension unresolved

The proposed changes cannot satisfy their applicable correctness or cognitive preservation contracts.

**Decision:**

- Reject unresolved experimental changes.
- Retain previously accepted corrections.
- Keep M2.1c unauthorised.
- Maintain the Core 0.20.4 release blocker.
- Review release scope rather than automatically initiating another calibration.

---

## 14. Completion evidence

Produce a consolidated completion note recording:

- Baseline and implementation commit identifiers.
- CA1 independent acceptance decision.
- Admission correction validation.
- Effective cue-construction findings.
- First consequential divergence under unrelated population growth.
- Entity-seeding correction.
- Population-invariance results.
- Activation-only correction decision.
- Scope-aware ranking decision.
- Interference regression attribution.
- Independent cognitive validation.
- Disposition of all fourteen expected failures.
- Full-suite results.
- Backend parity evidence.
- Performance and state-integrity results.
- Remaining bounded retrieval failures.
- Explicit M2.1c authorisation status.
- Remaining release blockers.
- Deferred optimisation opportunities.
- Release-scope decision, where required.

Prefer a consolidated findings document over multiple overlapping investigation reports.

Suggested filename:

`docs/findings/0.20.4-m21-ci-completion.md`

---

## 15. Definition of done

The extension is successfully complete when:

- The CA1 admission correction has an explicit independent acceptance decision.
- The demonstrated incidental entity-seeding defect is resolved.
- Effective retrieval cues remain stable under the characterised unrelated-growth conditions.
- Existing justified cue expansion is preserved.
- Population-dependent activation and ranking defects are resolved for architecture acceptance.
- Existing associative and interference behaviour is preserved.
- Working-memory compatibility is maintained.
- Applicable regression, backend, performance and state-integrity requirements pass.
- Remaining bounded retrieval defects are independently attributed.
- An explicit architecture acceptance decision is recorded.
- M2.1c authorisation status is established.

Where the extension reaches its investigation boundary without satisfying these requirements, record the unresolved outcome and return for an explicit release-scope decision.

Successful completion does not require an optimal cognitive retrieval model.

---

## 16. Architectural conclusion

CogKura should preserve its existing cognitive foundations while correcting demonstrated weaknesses in their interaction.

The immediate requirement is not to construct a perfect retrieval architecture.

It is to establish a reliable foundation in which:

- Admission remains justified.
- Retrieval cues remain appropriately grounded.
- Unrelated knowledge does not introduce unjustified changes to accessibility or ordering.
- Associative retrieval and interference remain meaningful.
- Context preparation preserves useful evidence.
- Existing cognitive and operational constraints remain intact.

Future improvements should increasingly be informed by empirical usage, realistic workloads and evidence from CogKura Agent, Bench and Demo.

Core 0.20.4 should reach a defensible resolution without becoming an indefinitely expanding cognitive architecture research programme.