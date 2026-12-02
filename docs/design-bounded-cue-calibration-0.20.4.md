# CogKura Core 0.20.4 – M2.1b: Bounded Cue-Dependent Calibration

**Status:** Proposed  
**Target:** Core 0.20.4  
**Parent milestone:** M2.1 – Cue-Dependent Retrieval and Bounded Candidate Competition  
**Classification:** Cognitive retrieval calibration  
**Dependency:** M2.1a – Retrieval Ranking Characterisation  
**Blocks:** M2.1 completion and M3  
**Conditional successor:** M2.1c – Bounded Cue-Directed Candidate Admission

---

## 1. Background

The implementation of conservative memory collapse in Core 0.20.4 exposed a weakness in bounded cognitive retrieval.

M2.1a has characterised the failure and evaluated an isolated ranking calibration.

The experimental calibration was rejected because it failed both the migration retrieval scenario and an activation-preservation control.

No production ranking behaviour was changed.

The investigation established two distinct problems:

1. Directly relevant memories can be eligible for retrieval but ranked below large populations of weakly relevant, highly accessible memories.
2. Directly relevant memories can fall below the activation threshold before ranking occurs.

A resolution that addresses only final ranking cannot resolve both problems.

### 1.1 Observed behaviour

| Measurement | Observed outcome |
|---|---|
| Incident rank at permissive threshold | 247th |
| Migration rank at permissive threshold | 243rd |
| Incident at published default threshold | Below activation threshold |
| Leading routine note query coverage | Approximately 6% |
| Incident episode query coverage | Approximately 84% |
| Scale fixture | 12,500 observations |
| Recall evaluation limit | 10 |
| Preparation candidate pool | 50 |
| Working-memory capacity | 8 |

### 1.2 Cue accounting

The characterisation identified that the scoped project identity contributes as both subject and inferred entity.

The text dimension is averaged with these contextual matches.

This potentially reduces the influence of the textual cues that distinguish directly relevant memories from routine memories within the same project.

However, removing these dimensions alone was insufficient to recover the incident.

The implementation must therefore investigate both cue accounting and the relationship between cue-dependent activation, eligibility and ranking.

### 1.3 Validation baseline

The focused suite completed with:

- 146 passing tests.
- One skipped test.
- Four expected failures.
- Passing Ruff checks.
- Passing MyPy checks.

The four expected failures remain release blockers.

The outstanding CogKura Bench ambiguity also remains unresolved and must be addressed before release acceptance.

### 1.4 References

- `docs/findings/0.20.4-m21-ranking-characterization.md`
- `docs/findings/0.20.4-candidate-progress.md`
- `docs/findings/0.20.3-historical-answerability-collapse.md`
- `tests/test_0204_collapse_baseline.py`
- `src/cogkura/algorithms/activation.py`
- Parent M2.1 design note.
- Parent Core 0.20.4 design note.

---

## 2. Problem statement

The current retrieval architecture does not consistently provide sufficiently distinctive retrieval cues with enough influence to recover relevant, otherwise weakly accessible memories.

The observed failure has two stages.

### 2.1 Eligibility failure

A relevant memory may fall below the activation threshold before ranking.

Once excluded, improvements to final ranking cannot recover it.

### 2.2 Ranking failure

A relevant memory may exceed the activation threshold but rank below weakly relevant memories with stronger established accessibility.

Once excluded by the bounded retrieval cutoff, it cannot participate in context preparation.

### 2.3 Required resolution

The calibration must establish a coherent relationship between:

- Established memory accessibility.
- Current retrieval cues.
- Effective activation.
- Activation eligibility.
- Final cognitive ranking.

The solution must not independently optimise eligibility and ranking in ways that duplicate cue contributions or undermine cognitive behaviour.

---

## 3. Objectives

M2.1b shall:

- Establish a cognitively defensible contribution from current retrieval cues.
- Allow sufficiently strong cues to improve effective activation before threshold evaluation.
- Preserve meaningful activation-based ranking.
- Correct inappropriate reinforcement from non-independent cues.
- Preserve subject-only and associative retrieval.
- Bound the influence of retrieval cues.
- Prevent rare words or query padding from manufacturing excessive activation.
- Preserve forgetting, interference and recorded-use semantics.
- Restore bounded retrieval of incident and migration evidence.
- Preserve historical and semantic retrieval.
- Maintain safe-collapse and competing-evidence protections.
- Generalise beyond the original scale fixture.

### 3.1 Non-objectives

M2.1b shall not introduce:

- A lower default activation threshold.
- Unconditional retrieval of strongly matching text.
- Query-coverage-first ranking.
- A separate retrieval path.
- Similarity-group representative selection.
- Persistent cue-dependent memory strengthening.
- A new memory type.
- A new embedding or language model dependency.
- A general-purpose query classifier.
- Increased retrieval or working-memory limits.
- Fixture-specific ranking rules.
- A replacement cognitive activation model.

The conditional supplementary admission mechanism remains the responsibility of M2.1c.

---

## 4. Cognitive foundations

### 4.1 Established accessibility and current activation

CogKura's cognitive retrieval architecture should distinguish between a memory's established accessibility and its effective accessibility in response to the current retrieval intent.

An ACT-R-inspired conceptual representation is:

```text
Effective activation =
    Base-level activation
    + Contextual activation
    + Associative activation
    + Other applicable cognitive contributions
```

Base-level activation reflects historical accessibility, including recency and frequency.

Contextual and associative contributions reflect the circumstances of the current retrieval.

A memory that is not generally accessible may become accessible when appropriate cues are presented.

This is consistent with cue-dependent recall and does not require the activation threshold to be bypassed.

### 4.2 Bounded source activation

ACT-R models provide a cognitive rationale for treating attention to retrieval cues as a limited resource.

Increasing the number of cues does not necessarily increase the total activation available.

CogKura should investigate a bounded allocation of cue influence rather than an accumulation of independent, unrestricted matching bonuses.

### 4.3 Fan effect

The fan effect describes competition arising when cues are associated with multiple memories.

A cue associated with many memories may provide less individual associative influence than a more distinctive cue.

This is particularly relevant to scoped retrieval, where many memories may share the same subject or contextual identity.

However, cue distinctiveness is not synonymous with lexical rarity.

The calibration must not assume that an uncommon word is necessarily a strong or meaningful retrieval cue.

### 4.4 Encoding specificity

Retrieval cues should be effective where they correspond to the circumstances, associations or content under which knowledge was encoded.

Existing encoding specificity and context reinstatement mechanisms should be investigated before introducing additional mechanisms.

### 4.5 Cognitive inspiration rather than exact reproduction

CogKura is an ACT-R-inspired cognitive memory system.

This design does not require exact reproduction of ACT-R equations or experimental parameter values.

The referenced cognitive mechanisms provide a rationale for the desired behaviour. The implemented calibration must be appropriate to CogKura's existing architecture and validated empirically.

### 4.6 Research references

- Schneider and Anderson (2012), *Modeling Fan Effects on the Time Course of Associative Recognition*. https://pmc.ncbi.nlm.nih.gov/articles/PMC3259266/
- Daily, Lovett and Reder (2001), *Modeling Individual Differences in Working Memory Performance: A Source Activation Account*. https://pmc.ncbi.nlm.nih.gov/articles/PMC2597812/
- *The Neural Correlates of Competition During Memory Retrieval Are Modulated by Attention to the Cues*. https://pmc.ncbi.nlm.nih.gov/articles/PMC3137688/
- *A Rational Account of Memory Predicts Left Prefrontal Activation During Controlled Retrieval*. https://pmc.ncbi.nlm.nih.gov/articles/PMC2733322/

---

## 5. Architectural model

The logical retrieval architecture shall distinguish the following responsibilities.

```text
Retrieval intent
       |
       v
Scope, access and lifecycle constraints
       |
       v
Retrieval cue construction
       |
       v
Cue accounting and independence
       |
       v
Existing cognitive activation
       +
Bounded cue-dependent calibration
       |
       v
Effective activation
       |
       v
Activation threshold evaluation
       |
       v
Cognitive ranking
       |
       v
Safe collapse and bounded retrieval
       |
       v
Evidence-aware context preparation
```

This describes logical responsibilities rather than prescribing new modules or the exact ordering of existing functions.

The implementation must establish where existing cognitive computations occur and reuse them wherever possible.

### 5.1 Scope and hard eligibility

The following constraints remain authoritative:

- Subject and tenant isolation.
- Access restrictions.
- Withdrawal and deletion semantics.
- Applicable lifecycle restrictions.
- Temporal applicability.

These constraints must not be overridden by strong retrieval cues.

Activation-based eligibility must remain distinguishable from these hard exclusions.

### 5.2 Effective activation

Effective activation represents a memory's accessibility during the current retrieval operation.

It may differ from its established accessibility because of current retrieval cues.

The effective activation calculation shall remain transient.

### 5.3 Threshold evaluation

The existing activation threshold shall be evaluated against the appropriately calibrated effective activation.

The threshold itself shall not be lowered to recover the original fixture.

### 5.4 Final ranking

Final ranking shall consume the calibrated activation consistently with existing cognitive and relevance mechanisms.

The same underlying cue contribution must not be unintentionally counted again as an independent ranking advantage.

---

## 6. Cue accounting

### 6.1 Distinguish cue responsibilities

The implementation shall distinguish between:

| Responsibility | Purpose |
|---|---|
| Scope | Determine which memories may be considered |
| Contextual alignment | Establish compatibility with retrieval circumstances |
| Cue distinctiveness | Differentiate relevant memories from competing memories |
| Association | Recover knowledge connected to the retrieval intent |

A single underlying cue may participate in more than one logical responsibility.

However, this must not result in unjustified additive reinforcement or dilution of independent cues.

### 6.2 Non-independent cues

Where project identity is represented as both subject and inferred entity, the implementation must determine whether these constitute independent information.

Where they originate from the same underlying contextual cue, they should not receive the full influence of two independent cues.

Potential approaches include:

- Canonicalising equivalent cue identities.
- Sharing influence across related dimensions.
- Separating scope-derived alignment from discriminative cue strength.
- Adjusting existing contextual aggregation.

These are investigation options rather than prescribed implementations.

Cue identity accounting must not use the unsafe memory-equivalence assumptions addressed in M2.

### 6.3 Preserve contextual retrieval

Subject and entity cues shall not be removed globally.

They remain potentially important for:

- Subject-only retrieval.
- Explicit entity retrieval.
- Context reinstatement.
- Associative recall.
- Retrieval across multiple permitted subjects.

The influence of a cue should depend on its contribution to the current retrieval operation.

### 6.4 Shared contextual matches

A contextual match shared by most eligible memories may establish that those memories belong to the correct context without strongly distinguishing between them.

The calibration should prevent shared contextual matches from systematically obscuring more distinctive retrieval cues.

This does not require all shared contextual cues to receive zero influence.

### 6.5 Query padding and repeated cues

Repeated representations of the same cue must not create additional independent activation merely through repetition.

Adding unrelated query terms must not systematically increase activation for a memory.

Cue accounting should be based on the retrieval intent rather than renormalising independently over only the cues matched by each candidate.

Candidate-specific renormalisation can artificially reward partial matches and rare isolated terms.

Meaningful additional information may legitimately change retrieval outcomes.

---

## 7. Cue distinctiveness

### 7.1 Existing mechanisms first

Investigate whether existing mechanisms already represent cue distinctiveness through:

- Associative strength.
- Spreading activation.
- Encoding specificity.
- Context reinstatement.
- Interference.
- Existing lexical relevance calculations.

Where such information already exists, it should be reused rather than counted through a separate mechanism.

### 7.2 Fan-sensitive contribution

If existing mechanisms do not adequately account for competition associated with common cues, investigate a bounded fan-sensitive contribution.

A simplified ACT-R-inspired association model is:

```text
Associative strength = Maximum strength - ln(fan)
```

Here, fan represents the number of relevant associations competing for activation from a cue.

This equation is a conceptual reference, not a prescribed CogKura implementation.

If a fan-like adjustment is required, the implementation must establish:

- What constitutes a cue association.
- Which memory population determines fan.
- Whether the calculation is subject-scoped.
- How duplicate representations influence the calculation.
- How the mechanism behaves as memory accumulates.
- Whether it duplicates existing interference or relevance behaviour.

### 7.3 Scope and stability

Any population-derived cue statistics must:

- Respect existing isolation boundaries.
- Remain deterministic under equivalent state.
- Avoid unnecessary global memory scans.
- Avoid unstable behaviour under unrelated population growth.
- Be evaluated against both SQLite and PostgreSQL.

Adding unrelated memories should not arbitrarily increase the activation of an existing memory solely by changing a population denominator.

### 7.4 Rare-word protection

Rarity alone must not establish cue strength.

The calibration should require meaningful alignment through existing contextual, textual or associative evidence.

The independent rare-word control must remain effective.

### 7.5 Associative recall

A memory must not require substantial literal query overlap to receive meaningful contextual or associative activation.

Any cue distinctiveness adjustment must preserve valid indirect retrieval.

---

## 8. Bounded cue-dependent calibration

### 8.1 Conceptual model

The preferred calibration structure is:

```text
A_effective(m, q) = A_reference(m, q) + C(m, q)
```

Where:

- `m` is the memory under consideration.
- `q` is the current retrieval intent.
- `A_reference` represents activation before the calibrated cue contribution.
- `C` represents the bounded cue-dependent contribution.

The reference activation must be explicitly defined from the existing implementation.

It must not already contain the same contribution represented by `C`.

### 8.2 Integration with existing activation

Two implementation approaches are permitted.

**Approach A – Refine an existing cue contribution**

Where existing activation already contains a suitable cue-dependent component, refine its accounting, scaling or aggregation.

This is the preferred approach.

**Approach B – Introduce a bounded incremental contribution**

Where existing mechanisms cannot express the necessary behaviour, introduce a narrowly scoped incremental contribution.

The additional contribution must represent information not already adequately accounted for.

When replacing an existing contribution, the adjustment relative to the previous total activation may be positive or negative.

The implementation must not artificially restrict corrections to positive boosts where existing activation is already inflated.

### 8.3 Bounded influence

For a non-negative supplementary cue contribution:

```text
0 <= C(m, q) <= C_max
```

Where the calibration refines an existing signed contribution, equivalent explicit bounds shall be established.

The maximum cue influence shall be justified by:

- Existing activation ranges.
- Observed cue contribution distributions.
- Forgetting and accessibility semantics.
- Activation-preservation controls.
- Independent validation fixtures.

No numerical value is prescribed by this design.

The bound must not be derived solely from the activation deficit of the incident fixture.

### 8.4 Limited attentional influence

A possible conceptual allocation is:

```text
C(m, q) = C_max * sum(w_j(q) * s_j(m, q))

w_j >= 0
sum(w_j) <= 1
0 <= s_j <= 1
```

Where:

- `w_j` represents the influence allocated to an independent retrieval cue.
- `s_j` represents the supported alignment between that cue and the memory.

This model illustrates bounded influence across cues.

It is not a required formula.

The implementation may achieve equivalent behaviour using existing activation components without introducing explicit cue weights.

### 8.5 No-cue behaviour

Where retrieval provides no additional meaningful cues, the calibration should preserve existing activation behaviour.

The implementation must not allocate a maximum cue contribution merely because a query exists.

Subject-only retrieval must remain meaningful through its existing contextual mechanisms.

### 8.6 Eligibility

Effective activation shall be compared against the existing activation threshold using the established boundary semantics.

Conceptually:

```text
Eligible =
    Existing hard eligibility
    AND effective activation satisfies threshold
```

A memory sufficiently far below the threshold should remain inaccessible even when presented with strongly matching cues.

The calibration shall not create unconditional retrieval access.

### 8.7 Ranking

The ranking implementation shall use effective activation coherently.

Existing relevance signals may remain where they represent distinct responsibilities, but their interaction with calibrated activation must be justified.

The implementation must not:

- Count the same cue as multiple independent activation advantages.
- Reduce activation to a lexical tie-breaker.
- Replace cognitive ranking with raw query coverage.
- Apply a second unrestricted cue boost after threshold evaluation.

### 8.8 State integrity

Cue-dependent calibration shall not permanently alter established memory strength.

The following remain governed by existing cognitive mechanisms:

- Recorded use.
- Retrieval-related learning.
- Frequency.
- Recency.
- Forgetting.
- Reconsolidation.
- Interference.

Diagnostic evaluation and internal ranking calculations must not create additional memory-use events.

---

## 9. Implementation work packages

### M2.1b.1 – Establish activation and ranking deficits

Extend the existing characterisation where necessary to capture:

| Measurement | Purpose |
|---|---|
| Activation before thresholding | Establish existing accessibility |
| Activation threshold | Identify the eligibility boundary |
| Activation deficit | Determine why a memory is excluded |
| Existing contextual contributions | Identify cue influence |
| Existing associative contributions | Identify indirect activation |
| Existing cue aggregation | Identify duplication or dilution |
| Final ranking score | Establish bounded competition |
| Score at the retrieval cutoff | Measure ranking deficit |

The eligibility deficit may be represented as:

```text
D_eligibility = max(0, threshold - existing_activation)
```

This is a diagnostic quantity.

The ranking deficit should similarly measure the difference between the relevant memory's existing score and the cutoff score.

Because other candidates may also change under calibration, the original cutoff must not be treated as a fixed target.

The final calibrated result set remains authoritative.

**Exit criteria**

- Eligibility and ranking failures are independently explained.
- Activation ranges and existing cue contributions are understood.
- The failed calibration's effect on migration and activation-preservation controls is documented.
- The default-threshold incident fixture's intended recoverability is established.

---

### M2.1b.2 – Correct cue accounting

Investigate non-independent subject and inferred entity contributions.

Evaluate the effect of:

- Existing aggregation.
- Canonical cue identity.
- Shared contribution.
- Separation of contextual alignment and distinctiveness.

Protect subject-only and explicit entity retrieval throughout the investigation.

**Exit criteria**

- Cue duplication or dilution is characterised.
- Any proposed adjustment has a documented rationale.
- Subject-only and associative retrieval remain effective.
- The effect of cue accounting is measurable independently of subsequent calibration.

---

### M2.1b.3 – Evaluate cue distinctiveness

Investigate whether existing mechanisms adequately distinguish broad contextual cues from more discriminative retrieval cues.

Only introduce an additional fan-sensitive adjustment if the existing mechanisms are demonstrably insufficient.

**Exit criteria**

- Existing fan-like behaviour is understood.
- Rare-word protection remains effective.
- Population growth does not introduce uncontrolled activation changes.
- Any new contribution is justified and does not duplicate existing cognitive mechanisms.

---

### M2.1b.4 – Calibrate effective activation

Evaluate bounded cue-dependent activation before thresholding.

Use isolated experiments to compare candidate calibration approaches.

Measure:

- Effective activation.
- Eligibility changes.
- Ranking changes.
- Recency preservation.
- Recorded-use preservation.
- Forgetting preservation.
- Episodic retrieval.
- Semantic retrieval.
- Associative retrieval.

The selected approach must satisfy the complete control set rather than optimise only incident retrieval.

**Exit criteria**

- Strong retrieval cues can meaningfully improve effective activation.
- The default activation threshold remains unchanged.
- Hard eligibility constraints remain intact.
- Established accessibility remains influential.
- Cue influence remains bounded.
- No unintended persistent state changes occur.

---

### M2.1b.5 – Integrate bounded ranking

Integrate the calibrated activation with final cognitive ranking.

Evaluate both permissive and published default threshold behaviour.

Preserve the existing retrieval limits.

**Exit criteria**

- Incident and migration evidence appear within the required top-ten recall results under the established permissive test configuration.
- Historical evidence remains retrievable.
- Appropriately recoverable memories can become eligible under the default threshold.
- Strongly cued eligible evidence survives bounded competition.
- Activation-preservation controls pass.
- Safe-collapse protections remain intact.

---

### M2.1b.6 – Generalisation and acceptance

Evaluate the selected calibration against independent fixtures and existing cognitive regression coverage.

Complete the necessary Bench ambiguity investigation.

Document the selected approach, rejected alternatives and limitations.

No production ranking change shall be accepted before the calibration satisfies the applicable controls.

---

## 10. Calibration methodology

### 10.1 Baselines

Retain the following comparison configurations:

1. Published Core 0.20.3.
2. Current Core 0.20.4 candidate.
3. Previously rejected isolated calibration.
4. Proposed bounded cue-dependent calibration.

This allows the investigation to distinguish improvements from regressions introduced by earlier experiments.

### 10.2 Parameter selection

Any calibration constants shall have:

- A defined purpose.
- A documented numerical range.
- A justification grounded in observed activation behaviour.
- A documented relationship to existing cognitive mechanisms.
- A sensitivity analysis.

Parameters shall not be selected solely to promote the incident or migration records.

### 10.3 Independent validation

Separate fixtures used during calibration from fixtures used for final generalisation testing.

The independent episodic and semantic controls shall not become parameter-fitting targets.

Where practical, establish additional validation fixtures before final parameter selection.

### 10.4 Sensitivity analysis

Evaluate nearby parameter values to determine whether the calibration operates within a stable region.

A solution that succeeds only at a narrowly tuned parameter value requires further investigation.

The objective is a defensible calibration rather than a fragile numerical compromise.

### 10.5 Feasibility assessment

The investigation must determine whether a bounded cue contribution can simultaneously satisfy:

- Appropriate activation eligibility.
- Bounded recall quality.
- Activation preservation.
- Forgetting preservation.
- Associative retrieval.
- Competing-evidence protection.

If the contribution necessary to recover the incident undermines these other requirements, the calibration shall be rejected.

The bound must not be repeatedly increased until the original fixture passes.

---

## 11. Required regression and control matrix

### 11.1 Retrieval correctness

| ID | Scenario | Required behaviour |
|---|---|---|
| C01 | Incident at permissive threshold | Top-ten recall |
| C02 | Migration at permissive threshold | Top-ten recall |
| C03 | Historical retrieval | Existing success preserved |
| C04 | Incident at default threshold | Recoverable evidence becomes eligible where justified by the fixture |
| C05 | Incident through context preparation | Available within the 50-candidate pool |
| C06 | Paraphrased retrieval intent | Relevant evidence remains accessible |
| C07 | Independent episodic control | Existing expected behaviour preserved |
| C08 | Independent semantic control | Existing expected behaviour preserved |

The expected default-threshold behaviour must be established before final calibration.

If the original incident fixture legitimately represents a memory that should remain inaccessible, retain that expectation and add a separately defined recoverable-memory fixture.

No previously agreed acceptance requirement may be weakened without explicit review.

### 11.2 Cognitive preservation

| ID | Scenario | Required behaviour |
|---|---|---|
| C09 | Recency | Existing accessibility advantage remains meaningful |
| C10 | Recorded use | Memory strengthening remains influential |
| C11 | Comparable cue relevance | Activation differentiates memories |
| C12 | Weakly specified retrieval | Cognitive ranking remains effective |
| C13 | Subject-only retrieval | Contextual cues remain effective |
| C14 | Associative retrieval | Valid low-overlap evidence remains accessible |
| C15 | Deeply inaccessible memory | Strong text match does not guarantee eligibility |
| C16 | Retrieval-induced inhibition | Existing intended behaviour preserved |
| C17 | Forgetting | Existing intended behaviour preserved |

### 11.3 Cue integrity

| ID | Scenario | Required behaviour |
|---|---|---|
| C18 | Repeated cue | No unjustified additive reinforcement |
| C19 | Subject and inferred entity duplicate | No artificial independent cue advantage |
| C20 | Rare irrelevant word | No unjustified promotion |
| C21 | Query padding | No artificial activation inflation |
| C22 | Shared project context | Does not systematically obscure distinctive cues |
| C23 | No additional meaningful cues | Existing activation behaviour preserved |
| C24 | Multiple meaningful cues | Combined influence remains bounded |

### 11.4 Evidence integrity

| ID | Scenario | Required behaviour |
|---|---|---|
| C25 | Affirmative and negative claims | No similarity-only suppression |
| C26 | Incompatible claims without negation | Independent eligibility preserved |
| C27 | Established equivalence | Safe collapse remains available |
| C28 | Historical correction | Existing interpretation preserved |
| C29 | Explicit supersession | Applicable knowledge remains preferred |
| C30 | Withdrawal and scope exclusion | Cue strength cannot override hard constraints |

### 11.5 Population and execution integrity

| ID | Scenario | Required behaviour |
|---|---|---|
| C31 | Increasing weakly relevant distractors | No systematic crowding out of strongly cued eligible evidence |
| C32 | Unrelated population growth | No unjustified activation inflation |
| C33 | Small recall limit | Bounded deterministic results |
| C34 | Repeated controlled retrieval | Equivalent outcomes under equivalent state |
| C35 | SQLite and PostgreSQL | Equivalent observable behaviour |
| C36 | Diagnostic calculations | No additional persistent state mutations |

---

## 12. Retrieval threshold validation

Evaluate the calibration against:

1. The permissive threshold used in the original scale fixture.
2. The published default threshold.
3. A more restrictive supported threshold.

The purpose is to verify that calibration improves cue-dependent activation without eliminating the significance of threshold configuration.

Higher thresholds should continue to impose meaningful accessibility constraints.

The same memory may legitimately produce different retrieval outcomes at different thresholds.

The implementation shall not introduce an unconditional minimum recall guarantee for memories that fail activation eligibility.

---

## 13. Performance and state integrity

The existing M2.1 and Core 0.20.4 performance gates remain authoritative.

Measure applicable changes to:

- Activation calculation latency.
- Retrieval latency.
- Context preparation latency.
- Median and p95 latency.
- Evaluated memory count.
- Eligible candidate count.
- Cue calculation operations.
- Database reads and writes.
- Peak memory consumption.
- Persistent revision-history growth.

Where cue distinctiveness requires population statistics, measure their computation and persistence costs separately.

### 13.1 Scale validation

Retain the established 12,500-observation fixture.

Evaluate additional distractor populations as specified by the parent M2.1 design.

The calibration must not depend on a specific fixture size.

### 13.2 State verification

Every accepted timed run shall be followed by the required state verification.

Independent snapshot-based integrity runs remain supplementary.

Verify:

- Intended access and usage transitions.
- Established memory strength.
- Forgetting and interference state.
- Observation integrity.
- Provenance.
- Revision history.
- Scope isolation.
- Absence of unintended persistent cue state.
- Absence of duplicate retrieval-related state transitions.

### 13.3 Backend parity

The final selected calibration shall be validated against both SQLite and PostgreSQL.

Any ordering differences must be explained and must not alter required observable retrieval outcomes.

---

## 14. Bench ambiguity

The previously identified CogKura Bench ambiguity remains a release blocker.

Before final acceptance:

1. Establish the intended benchmark behaviour independently of calibration results.
2. Determine whether the ambiguity originates in fixture construction, evaluation methodology or Core behaviour.
3. Document the expected outcome.
4. Apply the same evaluation interpretation to the comparison baselines.
5. Rerun the applicable benchmark scenarios.

Benchmark expectations shall not be changed merely to accommodate the proposed calibration.

Where a fixture correction is justified, retain the rationale and comparative evidence.

---

## 15. Additional invariants

The parent design invariants I1–I17 remain applicable.

This refinement introduces the following additional invariants.

**I18 – Effective activation**

Activation eligibility shall account for applicable current retrieval cues without bypassing the existing activation threshold.

**I19 – Bounded cue influence**

The total influence of cue-dependent calibration shall remain explicitly bounded.

**I20 – Cue accounting integrity**

Non-independent representations of the same underlying retrieval cue must not create unjustified independent activation advantages.

**I21 – Distinctiveness integrity**

Cue rarity alone must not establish strong activation. Cue influence must be supported by relevant textual, contextual or associative information.

**I22 – Transient calibration**

Cue-dependent effective activation shall not introduce unintended persistent memory strengthening.

**I23 – Activation and ranking consistency**

Threshold evaluation and final ranking shall use calibrated activation coherently without unjustified duplication of cue contributions.

**I24 – Threshold preservation**

The calibration shall preserve meaningful activation-threshold behaviour and must not override hard eligibility restrictions.

---

## 16. Decision gate for M2.1c

The conditional supplementary admission mechanism shall not be introduced merely because the first isolated calibration failed.

M2.1b must first establish whether appropriate cue-dependent eligibility and cognitive ranking can be achieved through the existing architecture.

| Outcome | Decision |
|---|---|
| Calibration resolves eligibility and bounded ranking while preserving all controls | Accept calibration; skip M2.1c |
| Calibration resolves eligibility but eligible evidence remains crowded out | Consider M2.1c |
| Calibration recovers evidence but fails activation preservation | Reject calibration |
| Calibration requires an unjustifiably large cue contribution | Reject calibration |
| Calibration requires weakening the default threshold | Reject calibration |
| Default-threshold eligibility remains unresolved | Review cognitive activation design before M2.1c |
| Independent controls or Bench expectations remain unresolved | Retain release blocker |

M2.1c is a candidate competition mechanism.

It shall not be used as an implicit bypass for unresolved activation eligibility.

If a supplementary admission mechanism is subsequently justified, it must operate against the accepted effective activation and eligibility semantics.

---

## 17. Completion evidence

The M2.1b completion note shall record:

- The selected calibration approach.
- Its cognitive rationale.
- Existing activation and cue mechanisms reused.
- Cue accounting changes.
- Any distinctiveness or fan-sensitive contribution.
- Effective activation calculations.
- The selected numerical bounds and their justification.
- Eligibility and ranking measurements.
- Parameter sensitivity.
- Rejected alternatives.
- Independent control results.
- Generalisation results.
- Bench ambiguity resolution.
- Performance results.
- Backend parity.
- Per-timed-run state verification.
- Remaining limitations.
- The decision regarding M2.1c.

The existing strict expected failures shall remain until their underlying causes have been resolved.

No failure shall be removed, weakened or reclassified solely to permit milestone completion.

The skipped test shall be reviewed and either executed or explicitly justified.

---

## 18. Definition of done

M2.1b is complete when:

- Cue accounting is understood and appropriately corrected.
- Cue-dependent activation is cognitively defensible.
- Cue influence is bounded.
- Effective activation is evaluated before threshold exclusion.
- Incident and migration bounded retrieval regressions are resolved.
- Default-threshold behaviour satisfies explicitly established cognitive expectations.
- Historical retrieval remains successful.
- Independent episodic and semantic controls pass.
- Recency and recorded-use controls pass.
- Subject-only, rare-word and query-padding controls pass.
- Associative retrieval remains effective.
- Forgetting and interference remain meaningful.
- Safe-collapse and competing-evidence protections remain intact.
- Retrieval limits remain unchanged.
- The four expected failures are resolved without weakening their assertions.
- The Bench ambiguity is resolved.
- Applicable performance and backend gates pass.
- Every accepted timed run passes state verification.
- A justified decision regarding M2.1c is recorded.

If calibration cannot satisfy these requirements, M2.1b remains unresolved and Core 0.20.4 remains blocked.

---

## 19. Architectural conclusion

CogKura must preserve the distinction between established memory accessibility and effective accessibility in response to current retrieval cues.

The purpose of cognitive activation is not merely to favour recent or frequently used memories.

It is to model the accessibility of knowledge under the circumstances in which recall occurs.

A distinctive retrieval cue should be capable of making an otherwise weakly accessible memory available.

However, that influence must remain bounded by the cognitive architecture.

The governing principles are:

- Current cues influence effective activation.
- Cue influence is limited.
- Cue distinctiveness matters.
- Established accessibility remains meaningful.
- Forgetting remains meaningful.
- Activation does not establish factual correctness.
- Retrieval does not override evidence integrity.

The objective is not to guarantee retrieval of every stored memory.

It is to ensure that CogKura's cognitive mechanisms provide a defensible opportunity for relevant knowledge to become accessible without sacrificing the characteristics that distinguish cognitive memory from conventional information retrieval.