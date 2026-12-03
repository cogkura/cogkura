# CogKura Core 0.20.4 – M2.1-CA: Cognitive Admission and Population-Stable Retrieval Contracts

**Status:** Proposed  
**Target:** Core 0.20.4  
**Parent milestone:** M2.1 – Cue-Dependent Retrieval and Bounded Candidate Competition  
**Predecessor:** M2.1-AR – Cognitive Activation and Retrieval Architecture Review  
**Classification:** Cognitive architecture decisions and bounded implementation  
**Current architecture decision:** F – Insufficient evidence to accept a production scoring change  
**Dependency:** Committed architecture review baseline  
**Blocks:** M2.1c authorisation, M2.1 completion, M3 and Core 0.20.4 release

---

## 1. Background

The conservative memory collapse changes introduced during Core 0.20.4 exposed weaknesses in cognitive retrieval under bounded competition.

Subsequent investigations identified problems involving activation eligibility, population-dependent scoring, associative retrieval, bounded candidate competition and working-memory selection.

Multiple isolated calibrations have been investigated. None has satisfied the complete acceptance requirements.

The architecture review concluded with decision F: there is insufficient evidence to accept a production scoring change.

However, the review established two important architectural questions that require explicit behavioural decisions rather than further calibration.

### 1.1 Cognitive admission

Current Core permits certain semantic memories and their supporting episodes to be admitted below the activation threshold.

A strict threshold requirement for every retrieved memory would therefore change existing behaviour.

Previous M2.1 design notes did not sufficiently distinguish activation eligibility from governed soft admission.

### 1.2 Working-memory selection

The rejected population-invariant calibration admitted a browsing episode across the unchanged activation threshold.

The episode subsequently displaced the expected colour collection in working memory.

The investigation established the selection regression but did not establish that the browsing episode should necessarily have remained inaccessible.

### 1.3 Population-dependent scoring

The architecture review established that:

- IDF provides useful discrimination in two bounded incident retrieval fixtures.
- Removing IDF entirely introduces retrieval regressions.
- Removing IDF from activation alone remains a potential independent correction.
- The tested population-invariant replacement failed one of the incident fixtures.
- The replacement reversed the ordering of a fixed candidate pair when unrelated records sharing a query word were introduced.

Two additional strict expected-failure cases were introduced to protect the newly characterised shared-word behaviour.

These findings demonstrate that eliminating dependence on total population size is insufficient if cue influence remains dependent on unrelated lexical occurrences.

### 1.4 Current validation baseline

| Validation | Result |
|---|---:|
| Passing tests | 1,114 |
| Skipped tests | 68 |
| Strict expected failures | 9 |
| Ruff | Passed |
| Formatting | Passed |
| MyPy | Passed |
| Production scoring | Unchanged |
| Architecture review | Decision F |
| Activation-only correction | Candidate |
| PostgreSQL parity | Unverified |
| Bench ambiguity | Unresolved |
| M2.1c | Not authorised |
| Review work | Uncommitted |
| Core 0.20.4 | Blocked |

The architecture review and its regression coverage shall be committed before implementation under this design begins.

### 1.5 References

- `docs/findings/0.20.4-m21-ar-retrieval-review.md`
- `docs/decisions/0.20.4-m21-ar-retrieval-architecture.md`
- `docs/findings/0.20.4-m21bi-consumer-integrity.md`
- `scripts/probe_activation_consumer.py`
- `docs/findings/0.20.4-m21b-population-invariance.md`
- `docs/findings/0.20.4-m21b-calibration.md`
- Parent M2.1 design note.
- Previous M2.1b refinements.
- M2.1-AR architecture review design note.
- Parent Core 0.20.4 design note.

---

## 2. Objectives

This design shall:

- Establish an explicit cognitive admission contract.
- Preserve existing governed soft-admission behaviour.
- Separate cognitive accessibility from retrieval admission.
- Separate retrieval admission from working-memory selection.
- Establish the intended behaviour of the browsing episode and colour collection fixture.
- Independently evaluate the activation-only IDF correction.
- Establish population-stable direct cue alignment and retrieval ranking.
- Resolve unrelated and shared-word population effects.
- Preserve meaningful direct, associative and historical retrieval.
- Establish whether M2.1c can be authorised.
- Avoid further unrestricted calibration investigations.

### 2.1 Non-objectives

This design shall not introduce:

- A general redesign of CogKura's cognitive architecture.
- A strict activation threshold for every legitimate retrieval route.
- Unrestricted soft admission.
- A new soft-admission mechanism solely to recover the incident fixtures.
- Query-coverage-first ranking.
- A lower default activation threshold.
- Increased retrieval or working-memory capacity.
- Similarity-based representative suppression.
- A new embedding or language model dependency.
- A new persistent knowledge representation.
- A broad redesign of working-memory selection.
- M2.1c implementation before explicit authorisation.
- M3 implementation before M2.1 acceptance.

---

## 3. Explicit architectural decisions

The following decisions shall guide implementation once this design is accepted.

### AD1 – The activation threshold governs normal admission

The activation threshold shall remain authoritative for normal activation-based admission.

It shall not be interpreted as an absolute prohibition against every form of below-threshold retrieval.

Existing governed soft-admission mechanisms shall be preserved.

### AD2 – Cognitive admission is distinct from activation eligibility

A memory may be admissible through:

1. Normal activation-based admission.
2. An existing, justified soft-admission mechanism.

Both routes remain subject to existing hard eligibility constraints.

The distinction between these routes shall remain identifiable during retrieval and diagnostic evaluation.

### AD3 – Accessibility does not guarantee working-memory selection

A memory becoming accessible or admissible does not establish that it should displace another memory from working memory.

Working-memory selection shall preserve its intended contextual and cognitive responsibilities.

### AD4 – Lexical occurrence does not establish cognitive association

A shared word between two memories does not, by itself, establish a meaningful cognitive association.

Lexical alignment may contribute to retrieval relevance.

It must not automatically be interpreted as associative strength or justify changes to otherwise unrelated memories.

### AD5 – Unrelated population growth must not change established retrieval relationships

Adding unrelated memories shall not independently alter:

- Effective activation.
- Activation eligibility.
- Existing justified soft-admission decisions.
- Relative individual retrieval ordering.

This includes unrelated records that happen to share individual query words.

### AD6 – Activation and bounded competition remain separate responsibilities

Cognitive activation shall not be distorted solely to recover a memory within a finite retrieval result set.

Once activation, admission and individual ranking satisfy their contracts, any remaining bounded competition problem may justify M2.1c.

### AD7 – Independent correction acceptance

An independently correct production change may be accepted without resolving every remaining M2.1 defect.

Such acceptance requires its own explicit approval and validation.

It does not imply M2.1 completion, M2.1c authorisation or release readiness.

---

## 4. Logical retrieval architecture

```text
Long-term memory
       |
       v
Hard eligibility constraints
       |
       v
Established accessibility
       +
Contextual and associative activation
       |
       v
Effective activation
       |
       +-------------------------------+
       |                               |
       v                               v
Normal activation admission    Existing governed
                               soft admission
       |                               |
       +---------------+---------------+
                       |
                       v
            Admissible memories
                       |
                       v
           Individual retrieval ranking
                       |
                       v
          Bounded candidate competition
                       |
                       v
           Safe relationship handling
                       |
                       v
              Bounded recall results
                       |
                       v
              Working-memory selection
                       |
                       v
            Rendered evidence and assessment
```

This architecture describes logical responsibilities.

It does not prescribe new classes, persistent fields, retrieval passes or the physical ordering of existing implementation functions.

Where soft admission depends on an already retrieved semantic memory or supporting relationship, the implementation shall preserve that dependency.

Safe collapse may occur before or during bounded selection where established equivalence permits it.

No relationship-handling stage shall suppress distinct claims solely because of similarity.

---

# 5. Implementation work packages

## CA1 – Cognitive admission contract

### 5.1 Objective

Preserve existing normal and soft-admission behaviour while establishing an explicit contract for cognitive admission.

### 5.2 Admission model

The conceptual admission model is:

```text
Admissible(m, q, s) =
    HardEligible(m, q, s)
    AND
    (
        NormalAdmission(m, q, s)
        OR
        ExistingJustifiedSoftAdmission(m, q, s)
    )
```

Where:

- `m` represents a memory.
- `q` represents the retrieval intent.
- `s` represents applicable cognitive state.

Normal admission shall use the existing effective activation threshold and boundary semantics.

Soft admission shall use the existing applicable policy and established justification.

This model must not be implemented as an unconditional logical bypass.

Existing dependencies, floors, activation requirements and relationship conditions must remain authoritative.

### 5.3 Characterise existing soft admission

Document the current implementation of below-threshold admission.

Establish:

- Which memory types may receive soft admission.
- Which contextual or associative conditions justify it.
- Whether an existing semantic memory must first be admitted.
- How supporting episodes become admissible.
- Whether a lower activation floor applies.
- Which thresholds and configuration values govern the mechanism.
- How admission affects ranking.
- How admission affects memory-use accounting.
- Which lifecycle and temporal restrictions apply.
- How recursion, relationship expansion and candidate counts are bounded.

This work shall characterise and preserve existing behaviour rather than introduce broader admission policies.

### 5.4 Hard eligibility

Neither admission route may override existing hard restrictions, including applicable:

- Subject and tenant isolation.
- Access restrictions.
- Withdrawal and deletion.
- Lifecycle restrictions.
- Temporal applicability.

Soft admission shall not resurrect excluded knowledge merely because it matches a retrieval cue.

### 5.5 Admission diagnostics

Where necessary, introduce or refine internal diagnostics capable of distinguishing:

- Hard exclusion.
- Normal activation admission.
- Existing soft admission.
- Activation-based exclusion.
- Admission followed by bounded selection exclusion.

The diagnostics shall identify the applicable justification for soft admission.

This does not require a new public API or persistent admission field.

### 5.6 Required controls

| ID | Scenario | Required behaviour |
|---|---|---|
| CA1-01 | Effective activation satisfies threshold | Normal admission remains available |
| CA1-02 | Activation below threshold without justification | Existing exclusion preserved |
| CA1-03 | Existing semantic soft admission | Behaviour preserved |
| CA1-04 | Supporting episode soft admission | Behaviour preserved |
| CA1-05 | Strong textual match without admission justification | No new threshold bypass |
| CA1-06 | Withdrawn memory | Hard exclusion preserved |
| CA1-07 | Out-of-scope memory | Hard exclusion preserved |
| CA1-08 | Repeated associative expansion | Existing bounds preserved |
| CA1-09 | Admission diagnostics | Admission route and justification identifiable |

### CA1 acceptance

CA1 is complete when:

- The existing soft-admission contract is documented.
- Normal and soft admission are distinguishable.
- Existing soft-admission behaviour remains intact.
- Hard eligibility restrictions remain authoritative.
- No additional admission route has been introduced.
- The parent M2.1 design is explicitly reconciled with this contract.

Any proposed expansion of existing soft admission requires separate architectural approval.

---

## CA2 – Working-memory accessibility and selection contract

### 5.7 Objective

Resolve the architectural interpretation of the browsing episode and colour collection regression without requiring an unsupported activation outcome.

### 5.8 Established behaviour

The rejected prototype caused the following sequence:

```text
Browsing episode below activation threshold
                  |
                  v
Experimental calibration
                  |
                  v
Browsing episode becomes eligible
                  |
                  v
Working-memory competition
                  |
                  v
Expected colour collection displaced
```

The investigation establishes that the colour collection was displaced.

It does not establish that the browsing episode should necessarily have remained inaccessible.

### 5.9 Accepted behavioural contract

The following expectations shall apply to the existing fixture.

| Behaviour | Decision |
|---|---|
| Browsing episode remains inaccessible | Permitted where cognitively justified |
| Browsing episode becomes accessible | Permitted where cognitively justified |
| Browsing episode is admitted through an existing valid route | Permitted |
| Expected colour collection remains selected | Required |
| Browsing episode displaces required colour knowledge | Not permitted |
| Both memories contribute useful context within capacity | Permitted |
| Working-memory capacity is increased to accommodate both | Not permitted |

The browsing episode's accessibility must still satisfy the applicable activation and admission contracts.

This decision does not authorise arbitrary activation increases.

The required outcome concerns the preservation of useful colour collection knowledge rather than a predetermined threshold position for the browsing episode.

### 5.10 Separate accessibility and selection tests

Where necessary, supplement the existing working-memory regression with independent controls for:

- Browsing episode activation.
- Browsing episode admission.
- Colour collection admission.
- Candidate ordering.
- Working-memory selection.
- Rendered context.
- Memory-use attribution.

The existing required selection outcome shall remain protected.

A new test shall not assert that the browsing episode must remain below the threshold unless that expectation has an independently justified cognitive rationale.

### 5.11 No blanket semantic preference

The colour collection must not be protected through a universal preference for semantic memories over episodic memories.

An episode may provide essential information, including:

- Historical evidence.
- Material qualifications.
- Supporting context.
- Provenance.
- Competing claims.

The selected resolution must preserve the broader episodic and semantic memory interaction.

### 5.12 Consumer compatibility

If a candidate activation correction legitimately changes browsing episode admission, investigate the resulting selection behaviour.

Potential resolutions may include:

- Correcting an inappropriate ranking contribution.
- Correcting incompatible score assumptions.
- Preserving an established working-memory selection requirement.
- Separating accessibility from contextual selection where necessary.

Only the minimum justified compatibility change shall be authorised under CA2.

The broader evidence-aware selection architecture remains within M3.

### 5.13 Scope boundary

Where the investigation identifies a pre-existing working-memory weakness, it must be independently reproduced against the appropriate baseline.

A newly introduced regression must not be reassigned to M3 solely to permit activation acceptance.

If preserving the established working-memory contract requires broader architectural changes, obtain explicit approval before expanding the scope.

### CA2 acceptance

CA2 is complete when:

- Accessibility and selection expectations are explicitly distinguished.
- The colour collection requirement remains protected.
- The browsing episode's admission is evaluated against the appropriate cognitive contract.
- Any necessary consumer compatibility correction is independently justified.
- Existing episodic, semantic and associative controls pass.
- Working-memory capacity remains unchanged.

---

## CA3 – Independent activation-only correction

### 5.14 Objective

Determine whether removing population-dependent IDF contributions from effective activation constitutes an independently acceptable production correction.

### 5.15 Candidate correction

Previous experiments established that removing IDF from activation alone passed the existing full regression suite.

However, the correction has not satisfied all approval requirements.

It shall remain a candidate until the applicable diagnostic, correctness, backend, performance and state-integrity gates have been met.

### 5.16 Scope

This correction shall address population-dependent activation.

It shall not attempt simultaneously to:

- Remove IDF from final ranking.
- Recover incident or migration evidence within the top ten.
- Introduce replacement ranking weights.
- Introduce supplementary candidate admission.
- Change existing soft-admission semantics.

### 5.17 Required properties

Under controlled retrieval conditions:

```text
A(m, q, M) = A(m, q, M + U)
```

Where `U` represents unrelated additional memories that do not alter legitimate cognitive inputs.

Normal activation eligibility shall also remain equivalent.

```text
NormalAdmission(m, q, M) =
NormalAdmission(m, q, M + U)
```

The correction must preserve existing justified soft-admission behaviour.

Population invariance must be tested for both unrelated records with no shared query words and unrelated records with incidental lexical overlap.

The exact applicability of each newly introduced expected failure shall be established from the committed architecture review.

### 5.18 Diagnostic compatibility

Review every affected activation consumer and diagnostic representation.

Ensure that:

- Reported activation corresponds to the actual calculation.
- Reported threshold outcomes correspond to actual normal admission.
- Soft admission remains distinguishable from threshold admission.
- Statistical ranking contributions are not incorrectly reported as cognitive activation.
- Existing diagnostic contracts remain accurate.
- No stale or misleading score representation remains after the correction.

### 5.19 Regression validation

The candidate must preserve applicable:

- Recency.
- Recorded use.
- Forgetting.
- Interference.
- Associative retrieval.
- Semantic soft admission.
- Supporting episode admission.
- Episodic retrieval.
- Working-memory behaviour.
- Historical retrieval.
- Scope isolation.
- Persistent state integrity.

The existing full suite shall be executed.

Population-related activation expected failures may become normal passing tests only where their underlying causes are resolved.

### 5.20 Independent approval gate

| Gate | Required outcome |
|---|---|
| Activation population invariance | Pass |
| Population-driven threshold control | Pass |
| Applicable shared-word activation controls | Pass |
| Existing admission behaviour | Preserved |
| Diagnostic compatibility | Pass |
| Existing full-suite behaviour | No new regressions |
| Working-memory contract | Preserved |
| SQLite and PostgreSQL parity | Pass |
| Performance | Existing gates satisfied |
| State integrity | Pass |
| Explicit approval | Recorded |

### 5.21 Remaining ranking defect

Population-dependent ranking may remain unresolved after CA3.

That is acceptable for independent correction acceptance only where:

- The remaining ranking defect is demonstrated to be independent of the activation correction.
- It remains protected by strict expected-failure coverage.
- No additional ranking defect is introduced.
- The remaining defect continues to block final architecture acceptance and release.

### CA3 decision

One of the following outcomes shall be recorded:

- Accept the independently validated activation-only correction.
- Reject the correction and retain existing production scoring.

No production change shall be accepted merely because the previously existing full suite passes.

CA3 acceptance does not authorise M2.1c.

---

## CA4 – Population-stable retrieval ranking

### 5.22 Objective

Preserve useful direct cue discrimination while eliminating unjustified dependence on unrelated memory populations.

### 5.23 Problem definition

Conventional population-relative statistics can change cue influence when unrelated observations are added.

An absolute word-frequency replacement can also change cue influence when unrelated records share a query word.

Consequently, population invariance cannot be established merely by removing the total population denominator.

The ranking calculation must distinguish meaningful retrieval information from incidental lexical competition.

### 5.24 Proposed architectural direction

Prefer direct cue alignment derived from the retrieval intent and candidate memory.

Conceptually:

```text
DirectAlignment(m, q) = F(m, q)

AssociativeContribution(m, q, s) = G(m, q, s)
```

Direct alignment should depend on applicable information such as:

- The retrieval intent.
- Candidate content.
- Existing encoding context.
- Meaningful contextual alignment.
- Existing candidate-local relevance information.

Associative contributions may depend on established relevant relationships and cognitive state.

The two functions are conceptual.

No new scoring formula is prescribed by this design.

### 5.25 Population invariance by construction

Prefer candidate-local or query-local calculations whose inputs do not depend on unrelated population statistics.

Where a calculation is defined entirely from unchanged candidate and query information, unrelated memory growth should not change its output.

The implementation must also examine upstream dependencies.

A nominally candidate-local function is not population-invariant if its inputs contain population-relative weights.

### 5.26 Shared-word population contract

Adding unrelated observations that contain an individual retrieval word shall not independently change the activation or relative retrieval ordering of unchanged memories.

For example:

```text
Retrieval intent:
    Database connection failure

Relevant memory:
    An expired connection pool caused intermittent failures.

Unrelated shared-word memory:
    The office database contains employee contact details.
```

The second observation shares a word with the retrieval intent.

That does not automatically establish a meaningful association with the deployment incident.

The addition of such an observation shall not independently change the ordering of an otherwise unchanged candidate pair.

### 5.27 Legitimate competition

The population-stability contract does not prohibit changes arising from:

- New relevant associations.
- Changed encoding context.
- Changed recorded use.
- Memory decay.
- Existing justified interference.
- Newly available competing evidence.
- Changes in applicable temporal state.

These changes may legitimately affect activation or ranking.

New admissible candidates may also change absolute rank and bounded admission without changing the relative ordering of an unchanged candidate pair.

### 5.28 Preserve useful IDF behaviour

The two bounded retrieval fixtures in which IDF helps retain the incident remain mandatory controls.

Before selecting a replacement, identify which useful discrimination is required in each fixture.

Potential useful properties include:

- Suppression of non-informative query terms.
- Recognition of meaningful multi-cue alignment.
- Greater influence from independently supported cues.
- Distinguishing contextual matches from direct retrieval matches.
- Preserving the influence of established associative information.

The objective is to preserve the useful behaviour, not reproduce every existing numerical IDF weight.

### 5.29 Permitted investigation directions

Investigate a limited set of alternatives:

1. Reuse existing candidate-local relevance information.
2. Refine existing encoding-specificity or contextual alignment contributions.
3. Derive bounded cue influence from the retrieval intent.
4. Distinguish independent cue matches from repeated or duplicated representations.
5. Use existing meaningful associations where they provide genuinely independent information.

Population-frequency-based weighting shall not be the default replacement direction.

A new association-frequency mechanism may only be reconsidered where the association semantics are established and incidental lexical overlap cannot alter its inputs.

### 5.30 Cue integrity

Any proposed ranking formulation shall protect against:

- Rare irrelevant word promotion.
- Artificial gains through query padding.
- Repeated cue reinforcement.
- Duplicate subject and inferred entity contributions.
- Excessive dependence on literal wording.
- Suppression of valid low-overlap associative evidence.
- Unsupported similarity-based suppression of distinct claims.

Activation must remain a meaningful contributor to ranking.

### 5.31 Bound the investigation

Before evaluating candidate formulations, document:

- The limited set of alternatives.
- Their intended scoring responsibilities.
- Their permitted inputs.
- Their mathematical invariance properties.
- Required cognitive controls.
- Independent validation fixtures.
- The stopping condition.

Do not undertake another unrestricted parameter sweep.

If no formulation satisfies the required contracts, identify the remaining architectural incompatibility and return for explicit review.

### 5.32 Required controls

| ID | Scenario | Required behaviour |
|---|---|---|
| CA4-01 | Unrelated population growth | Relative ordering preserved |
| CA4-02 | Unrelated shared-word population growth | Relative ordering preserved |
| CA4-03 | Out-of-scope growth | No scoped ranking effect |
| CA4-04 | Fixed candidate pair | Stable individual ordering |
| CA4-05 | First incident fixture affected by IDF removal | Required evidence retained |
| CA4-06 | Second incident fixture affected by IDF removal | Required evidence retained |
| CA4-07 | Existing associative-ranking control | Expected ordering preserved |
| CA4-08 | Recency control | Activation remains influential |
| CA4-09 | Recorded-use control | Existing learning influence preserved |
| CA4-10 | Rare irrelevant word | No unjustified promotion |
| CA4-11 | Query padding | No artificial ranking advantage |
| CA4-12 | Subject-only query | Existing contextual behaviour preserved |
| CA4-13 | Paraphrased retrieval | Meaningful recall preserved |
| CA4-14 | Genuine new competing associations | Legitimate competition remains possible |
| CA4-15 | Contradictory claims | No unsupported suppression |

### CA4 acceptance

CA4 is complete when:

- Unrelated population growth no longer produces unjustified relative-order reversals.
- Shared-word population regressions pass.
- The useful retrieval behaviour currently protected by IDF is preserved.
- Existing associative and cognitive controls pass.
- Activation remains meaningful.
- Cue influence remains bounded.
- No new admission or working-memory regression is introduced.
- The proposed formulation generalises beyond the known fixtures.

The specific bounded incident fixtures affected by IDF removal remain mandatory.

The wider scale incident and migration top-ten failures may remain unresolved only where they are demonstrated to result from bounded competition rather than defective individual ranking.

---

## CA5 – Integrated cognitive and backend validation

### 5.33 Objective

Demonstrate that the selected activation, admission and ranking changes compose correctly.

Individual work package acceptance is necessary but not sufficient for integrated architecture acceptance.

### 5.34 Comparison baselines

Retain comparisons against:

1. Published Core 0.20.3.
2. The committed Core 0.20.4 architecture review baseline.
3. The activation-only correction, where accepted.
4. The selected population-stable ranking implementation.
5. The combined candidate implementation.

Use equivalent memory state and evaluation conditions.

### 5.35 Independent validation

Independent fixtures shall cover:

- Episodic and semantic retrieval.
- Normal and soft admission.
- Direct and associative recall.
- Different retrieval terminology.
- Recency and frequency variation.
- Different association densities.
- Unrelated population growth.
- Incidental shared-word population growth.
- Genuine associative growth.
- Temporal changes.
- Correction and supersession.
- Competing evidence.
- Working-memory selection.

Fixtures already used to select the implementation shall not be described as independent holdout evidence.

### 5.36 Threshold validation

Evaluate:

- The established permissive threshold.
- The published default threshold.
- A more restrictive supported threshold.

Normal activation admission must retain meaningful threshold behaviour.

Existing governed soft admission must retain its own established conditions and bounds.

The implementation shall not use soft admission to conceal an unresolved normal-admission defect.

### 5.37 Backend parity

Execute applicable validation against SQLite and PostgreSQL.

Verify equivalent observable behaviour for:

- Effective activation.
- Normal admission.
- Soft admission.
- Admission diagnostics.
- Relative ranking.
- Population invariance.
- Associative retrieval.
- Working-memory selection.
- Scope isolation.
- Cognitive state transitions.

PostgreSQL parity shall not be inferred from SQLite results.

### 5.38 Performance

Retain the established 12,500-observation fixture.

Measure applicable:

- Activation calculation latency.
- Admission evaluation latency.
- Cue alignment and ranking latency.
- Retrieval latency.
- Context preparation latency.
- Median and p95 latency.
- Evaluated candidate counts.
- Database reads and writes.
- Peak memory consumption.
- Revision-history growth.

Existing Core performance gates remain authoritative.

No additional persistent statistics, index or cache shall be introduced without explicit justification.

### 5.39 Per-timed-run state verification

Every accepted timed run must be followed by the required state verification.

Independent snapshot integrity runs remain supplementary.

Verification shall cover applicable:

- Memory access and usage transitions.
- Established memory strength.
- Soft-admission-related state effects.
- Observation integrity.
- Historical and revision integrity.
- Provenance.
- Forgetting and interference state.
- Scope isolation.
- Unexpected persistent mutations.
- Duplicate cognitive state transitions.

### CA5 acceptance

CA5 is complete when the combined implementation satisfies all applicable activation, admission, ranking, working-memory, backend, performance and state-integrity requirements.

No new regression may be concealed through expected-failure reclassification.

---

## CA6 – Architecture acceptance and M2.1c decision

### 5.40 Objective

Establish whether the remaining retrieval failures justify supplementary bounded candidate admission.

### 5.41 Independent architecture acceptance gate

| Gate | Required outcome |
|---|---|
| Effective activation contract | Pass |
| Normal admission contract | Pass |
| Existing soft-admission contract | Pass |
| Hard eligibility integrity | Pass |
| Population-invariant activation | Pass |
| Population-invariant normal admission | Pass |
| Population-invariant justified soft admission | Pass |
| Relative-order invariance | Pass |
| Shared-word population controls | Pass |
| Useful IDF retrieval behaviour | Preserved |
| Associative retrieval | Preserved |
| Working-memory contract | Pass |
| Evidence integrity | Pass |
| Backend parity | Pass |
| Performance gates | Pass |
| Persistent state integrity | Pass |

The wider scale incident and migration retrieval ranks shall be measured.

They need not satisfy the top-ten requirement at this architecture acceptance gate if their remaining failure is conclusively attributed to bounded competition among otherwise admissible memories.

### 5.42 Decision A – Architecture and bounded retrieval accepted

The complete architecture satisfies its contracts and the required bounded retrieval cases pass.

**Decision:**

- Accept the architecture.
- Skip M2.1c.
- Complete remaining M2.1 validation.

### 5.43 Decision B – Architecture accepted, bounded retrieval unresolved

Activation, admission, individual ranking and consumer compatibility satisfy their contracts.

Relevant admissible evidence remains outside the bounded retrieval results.

**Decision:**

- Accept the architecture.
- Explicitly authorise M2.1c through a separate decision.
- Retain the remaining bounded retrieval regressions.
- Develop supplementary candidate competition within the accepted admission policy.

M2.1c may consider memories admitted through either normal activation or established soft admission.

It shall not independently expand admission eligibility.

### 5.44 Decision C – Partial correction accepted

One or more independently validated corrections are acceptable, but the complete architecture remains unresolved.

**Decision:**

- Retain only the independently accepted corrections.
- Document remaining defects.
- Do not authorise M2.1c.
- Maintain the Core 0.20.4 release blocker.

### 5.45 Decision D – Architecture remains unresolved

The proposed corrections cannot satisfy activation, admission, ranking or consumer contracts.

**Decision:**

- Reject unresolved experimental changes.
- Retain existing production scoring or previously accepted partial corrections.
- Record the specific architectural incompatibility.
- Do not authorise M2.1c.
- Return for explicit design review.

Do not initiate another unrestricted scoring calibration.

---

## 6. Existing retrieval limits

The existing limits remain unchanged.

| Boundary | Limit |
|---|---:|
| Bounded recall evaluation | 10 |
| Preparation candidate pool | 50 |
| Working-memory capacity | 8 |

Neither normal nor soft admission shall permit these limits to be exceeded.

Internal candidate evaluation may examine additional memories where supported by the existing implementation and accepted performance constraints.

The number of returned results and delivered working-memory items must remain bounded.

M2.1 remains incomplete until the applicable smaller incident, scale incident, migration and historical retrieval requirements are satisfied.

---

## 7. Regression management

### 7.1 Committed baseline

Commit the current architecture review and associated investigation material before implementation begins.

Record the resulting commit identifier.

Preserve:

- Architecture review findings.
- Architecture decision record.
- Existing consumer findings.
- Reproduction scripts.
- Rejected experimental patches.
- Nine strict expected failures.
- Independent cognitive controls.

### 7.2 Expected-failure inventory

For each of the nine strict expected failures, record:

- Test identifier.
- Reproduced failure.
- Expected behaviour.
- Responsible work package.
- Acceptance level blocked.
- Resolution status.

Do not assume that every expected failure belongs to activation.

Distinguish:

- Activation invariance.
- Threshold eligibility.
- Shared-word activation effects.
- Relative-order invariance.
- Shared-word ranking effects.
- Bounded retrieval competition.
- Other evidence integrity requirements.

### 7.3 Expected-failure conversion

Convert an expected failure to a normal passing regression only after its underlying defect is resolved.

Do not:

- Relax retrieval limits.
- Weaken established assertions.
- Alter fixture contents to conceal failures.
- Remove diagnostic coverage.
- Reclassify a newly introduced regression as a pre-existing limitation.
- Treat strict expected failures as acceptable release behaviour.

### 7.4 Skipped tests

Review the 68 skipped tests for relevance to each accepted implementation.

Applicable tests shall be executed.

Remaining skips require documented justification.

---

## 8. CogKura Bench ambiguity

The outstanding CogKura Bench ambiguity remains an independent release blocker.

Acceptance of any CA work package does not resolve that ambiguity.

The intended benchmark behaviour shall be established independently of the selected scoring implementation.

Any justified fixture or evaluation correction must:

- Preserve the intended benchmark purpose.
- Apply consistently to comparison baselines.
- Include a documented rationale.
- Avoid weakening expectations solely to accommodate Core behaviour.

---

## 9. Compatibility with previous designs

This design refines the earlier M2.1 and M2.1-AR contracts.

Where an earlier design requires all retrieved candidates to satisfy the activation threshold, that requirement shall be interpreted through the cognitive admission contract established here.

Normal activation admission remains threshold-governed.

Existing justified soft admission remains available.

In particular, previous requirements that M2.1c operate exclusively over activation-eligible memories shall be amended to require that M2.1c operate exclusively over memories admitted through an accepted cognitive admission policy.

This amendment does not authorise M2.1c.

All other parent release, evidence integrity, performance and persistence requirements remain authoritative.

---

## 10. Additional architectural invariants

The existing parent design invariants remain applicable, subject to the admission-contract refinement described in Section 9.

This design introduces the following additional invariants.

**I43 – Governed cognitive admission**

Every retrieved memory must satisfy existing hard eligibility constraints and an established normal or soft-admission policy.

**I44 – Soft-admission integrity**

Existing justified soft admission must remain bounded, identifiable and consistent with applicable cognitive and lifecycle restrictions.

**I45 – Admission provenance**

The reason for a memory's admission must remain distinguishable from its effective activation and final ranking.

**I46 – Accessibility and selection independence**

Memory accessibility or admission must not independently guarantee working-memory selection.

**I47 – Shared-word population invariance**

Unrelated observations must not independently change effective activation, cognitive admission or relative individual ranking merely because they share retrieval words.

**I48 – Lexical and associative distinction**

Lexical occurrence must not automatically establish cognitive association or associative strength.

**I49 – Query-local cue integrity**

Candidate-local and query-local retrieval contributions must not contain hidden dependencies on unrelated population statistics.

**I50 – Admission-policy preservation**

Bounded candidate competition must operate over memories admitted through the accepted cognitive admission policy and must not silently expand that policy.

---

## 11. Implementation sequence

| Work package | Responsibility | Dependency |
|---|---|---|
| CA1 | Cognitive admission contract | Committed baseline |
| CA2 | Working-memory contract | Committed baseline |
| CA3 | Independent activation-only correction | CA1 and CA2 |
| CA4 | Population-stable ranking | CA1 and CA2; explicit CA3 disposition |
| CA5 | Integrated cognitive and backend validation | CA3 and CA4 implementation decisions |
| CA6 | Architecture acceptance and M2.1c decision | CA5 |

CA1 and CA2 establish behavioural contracts before production scoring changes are accepted.

CA3 and CA4 shall remain independently reviewable.

CA4 may proceed against unchanged production activation if CA3 is rejected, provided its experimental results remain distinguishable from accepted production behaviour.

Integrated architecture acceptance remains prohibited while activation integrity is unresolved.

---

## 12. Completion evidence

The final completion note shall record:

- Committed baseline identifier.
- Cognitive admission contract.
- Existing soft-admission conditions and bounds.
- Admission diagnostic behaviour.
- Working-memory behavioural contract.
- Browsing episode and colour collection interpretation.
- Activation-only correction decision.
- Selected ranking formulation and rationale.
- Treatment of IDF.
- Population invariance measurements.
- Shared-word population measurements.
- Independent validation results.
- Disposition of all nine expected failures.
- Full-suite results.
- Backend parity.
- Performance measurements.
- Per-timed-run state verification.
- Remaining bounded retrieval failures.
- Explicit architecture acceptance decision.
- Explicit M2.1c authorisation status.
- Remaining release blockers.

---

## 13. Definition of done

This design is complete when:

- Normal and soft admission have explicit accepted contracts.
- Existing governed soft admission is preserved.
- Hard eligibility restrictions remain authoritative.
- Accessibility and working-memory selection are independently understood.
- The colour collection working-memory requirement remains protected.
- The activation-only correction has an explicit acceptance or rejection decision.
- Population-dependent activation and threshold effects are resolved for architecture acceptance.
- Population-dependent relative-order reversals are resolved.
- Shared-word population regressions are resolved.
- Useful IDF retrieval behaviour is preserved.
- Associative retrieval remains meaningful.
- Existing cognitive mechanisms remain intact.
- Independent validation is complete.
- SQLite and PostgreSQL parity is demonstrated.
- Performance and state integrity gates are satisfied.
- Remaining bounded retrieval defects are correctly attributed.
- An explicit architecture acceptance decision is recorded.
- M2.1c authorisation status is explicitly established.

An unresolved architecture decision shall not be represented as implementation acceptance.

Core 0.20.4 remains blocked until the complete parent release requirements, all applicable retrieval regressions and the separate Bench ambiguity are resolved.

---

## 14. Architectural conclusion

CogKura's cognitive architecture must recognise that accessibility, admission, relevance and contextual utility are distinct properties.

A memory may be weakly accessible but legitimately admitted through an established associative or semantic relationship.

A memory may be accessible and admissible without being particularly useful for the current working-memory context.

A word may occur in multiple memories without establishing a meaningful cognitive relationship between them.

The accumulation of unrelated knowledge must not independently change the accessibility or relative retrieval ordering of existing memories.

The governing principles are therefore:

- Activation determines cognitive accessibility.
- Established admission policies determine whether memories may participate in retrieval.
- Retrieval ranking determines individual retrieval priority.
- Bounded competition determines which admissible memories receive consideration.
- Working-memory selection determines which knowledge contributes to context.
- Metamemory determines what the available and delivered evidence supports.

The purpose of this design is to establish coherent contracts between these responsibilities while preserving CogKura's existing cognitive foundations.

Only after those contracts have been satisfied should remaining bounded retrieval failures be addressed through supplementary candidate admission.