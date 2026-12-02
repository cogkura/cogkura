# CogKura Core 0.20.4 – M2.1: Cue-Dependent Retrieval and Bounded Candidate Competition

**Status:** Proposed  
**Target:** Core 0.20.4  
**Baseline:** Published Core 0.20.3 and current 0.20.4 candidate  
**Parent design:** 0.20.4 – Evidence Integrity and Answerability  
**Classification:** Retrieval correctness and cognitive architecture hardening  
**Dependency:** M2 – Safe Collapse and Historical Evidence Preservation  
**Blocks:** M3 – Evidence-Aware Context Selection

---

## 1. Background

Implementation of conservative memory collapse during Core 0.20.4 has exposed a weakness in bounded cognitive retrieval.

The published Core 0.20.3 implementation collapsed similar memories, indirectly preventing large populations of similar records from occupying the available retrieval results.

However, this behaviour could also suppress materially distinct or contradictory claims.

The 0.20.4 candidate correctly takes a more conservative approach to collapse. Distinct memories remain independently eligible where equivalence cannot be established.

This has exposed a retrieval ranking weakness previously masked by aggressive collapse.

Highly accessible but weakly relevant memories can collectively occupy the available retrieval results, preventing directly relevant memories from reaching context preparation.

The problem occurs before evidence-aware context selection and cannot be resolved solely through the existing M3–M5 design.

### 1.1 Observed regression

Testing against the 12,500-observation synthetic scale fixture produced the following results.

| Measurement | Published 0.20.3 | 0.20.4 candidate |
|---|---:|---:|
| Incident evidence in top 10 | Yes | No |
| Migration evidence in top 10 | Yes | No |
| Historical evidence in top 10 | Yes | Yes |
| Preparation candidate pool | 15 | 50 |

The outcome was reproduced across three runs against the same fixture.

The relevant deployment incident episode was correctly stored but appeared at rank 247 when a larger retrieval result set was inspected.

The leading routine engineering note matched approximately 6% of query terms, while the relevant incident matched approximately 84%.

Despite substantially stronger query coverage, the incident ranked below more accessible routine memories.

### 1.2 Retrieval limits

The existing evaluation and preparation paths have distinct limits:

- Recall evaluation: 10 results.
- Context preparation: 50 retrieval candidates in the current candidate implementation.
- Working memory: a maximum of eight items under the tested default configuration.

A record ranked 247th is unavailable to default context preparation.

Increasing the preparation candidate pool from 15 to 50 did not resolve the failure.

### 1.3 Investigated alternatives

Two isolated experimental approaches were evaluated.

**Similarity-group diversification**

Distributing retrieval results across groups of similar memories recovered the incident evidence.

However, a counterexample demonstrated that this could exclude a negated claim while retaining its affirmative counterpart.

This approach risks reintroducing unsafe suppression through retrieval competition rather than collapse.

**Query-coverage-first ranking**

Prioritising query coverage recovered the incident evidence.

However, it could promote substantially less accessible memories ahead of stronger cognitive candidates, weakening the role of activation.

Neither experimental approach has been incorporated into the working implementation.

### 1.4 Evidence limitations

The failure was reproduced under a permissive retrieval threshold.

The investigation establishes a retrieval weakness under the tested configuration. It does not establish that every retrieval intent or threshold exhibits the same behaviour.

The implementation must characterise the conditions under which the weakness occurs before selecting a production resolution.

### 1.5 References

- `src/cogkura/algorithms/activation.py`, approximately line 2771.
- `tests/test_0204_collapse_baseline.py`, approximately line 127.
- `docs/findings/0.20.4-candidate-progress.md`.
- `docs/findings/0.20.3-historical-answerability-collapse.md`.
- Parent Core 0.20.4 design note.

---

## 2. Problem statement

Core currently combines multiple cognitive and relevance signals to determine retrieval ranking.

The observed behaviour demonstrates that differences in memory accessibility can outweigh substantially stronger retrieval cues.

When many highly accessible memories have similar characteristics, they can collectively exhaust the bounded retrieval result set.

Consequently:

1. Relevant knowledge exists in long-term memory.
2. The knowledge is eligible for retrieval.
3. The knowledge receives insufficient ranking priority.
4. The knowledge falls outside the retrieval cutoff.
5. Context preparation cannot consider the evidence.
6. Metamemory may report insufficient knowledge despite relevant knowledge being stored.

The weakness is not necessarily in memory storage, semantic consolidation, historical reconstruction or context rendering.

It is a failure of cue-dependent retrieval under bounded competition.

### 2.1 Relationship to the original 0.20.4 problem

The original evidence integrity problem and the newly observed retrieval problem occur at different stages.

| Problem | Stage | Consequence |
|---|---|---|
| Retrieval competition | Candidate retrieval | Relevant evidence never reaches preparation |
| Unsafe collapse | Candidate relationship handling | Distinct evidence is incorrectly suppressed |
| Context selection | Working-memory preparation | Available evidence is not selected |
| Assessment inconsistency | Metamemory and delivery | Answerability is overstated |

All four must be addressed for reliable evidence delivery.

---

## 3. Objectives

M2.1 shall:

- Ensure distinctive retrieval cues can meaningfully influence memory accessibility.
- Prevent populations of weakly relevant memories from systematically crowding out directly relevant evidence.
- Preserve meaningful activation-based cognitive ranking.
- Preserve associative retrieval where literal query coverage is weak.
- Maintain conservative collapse behaviour established in M2.
- Preserve independent eligibility for materially distinct claims.
- Maintain bounded retrieval and working memory.
- Preserve existing temporal, scope, forgetting and interference semantics.
- Maintain deterministic behaviour and backend parity.
- Restore the affected scale regression scenarios.

### 3.1 Non-objectives

M2.1 shall not introduce:

- A replacement information retrieval architecture.
- A general-purpose contradiction detection mechanism.
- Query-coverage-only ranking.
- Similarity-group suppression or mandatory group representatives.
- Unbounded candidate retrieval.
- Larger default retrieval limits solely to pass regression tests.
- Larger working-memory or context budgets.
- New embedding or LLM dependencies.
- Agent-specific ranking behaviour.
- A new persistent memory type.
- Query classification through an external model.
- Fixture-specific ranking rules.
- A broad redesign of ACT-R, forgetting or reconsolidation.

---

## 4. Architectural principles

### 4.1 Memory accessibility is cue-dependent

Memory accessibility is influenced by the circumstances in which retrieval occurs.

A memory that is weakly accessible in general may become strongly accessible when presented with distinctive cues associated with its encoding or content.

Baseline accessibility and cue-dependent accessibility must therefore remain distinguishable.

| Concept | Responsibility |
|---|---|
| Baseline accessibility | Influence recall through frequency, recency and established memory strength |
| Retrieval cues | Influence accessibility for the current retrieval intent |
| Contextual association | Recover related knowledge through established associations |
| Interference | Model competition between accessible memories |
| Bounded retrieval | Limit the knowledge admitted to subsequent preparation |

The implementation need not introduce these as separate persisted values.

They describe the intended responsibilities of existing and potentially refined mechanisms.

### 4.2 Activation remains meaningful

Activation must remain a meaningful contributor to retrieval outcomes.

For memories with comparable cue relevance, differences in accessibility should continue to influence retrieval.

Weakly specified or associative queries should continue to benefit from established cognitive activation mechanisms.

The solution must not reduce activation to a nominal tie-breaker behind lexical matching.

### 4.3 Retrieval competition is not equivalence

Several similar memories may legitimately compete for limited retrieval capacity.

However, similarity does not establish that one memory can safely represent another.

Candidate competition must not introduce implicit semantic consolidation or unsupported equivalence assumptions.

### 4.4 Bounded recall is not exhaustive recall

Core cannot guarantee that every relevant memory will be retrieved within a finite result set.

M2.1 is intended to prevent systematic crowding out of strongly cued evidence, not to guarantee exhaustive discovery of all relevant knowledge or contradictions.

### 4.5 Accessibility is not factual correctness

Increasing the accessibility of a memory does not establish that its content is factually correct.

Correction, supersession, temporal applicability and evidence integrity remain governed by the existing mechanisms and the parent 0.20.4 design.

---

## 5. Proposed logical architecture

The retrieval pipeline should retain its existing cognitive foundations.

```text
Retrieval intent
       |
       v
Existing scope and eligibility constraints
       |
       v
Cognitive retrieval
  - Baseline accessibility
  - Retrieval cues
  - Encoding specificity
  - Contextual association
  - Spreading activation
  - Interference
       |
       v
Cue-dependent ranking
       |
       v
Bounded candidate admission
       |
       v
Safe relationship-aware collapse
       |
       v
Bounded recall results / preparation candidates
       |
       v
Evidence-aware context selection (M3)
       |
       v
Delivered-context assessment (M4)
       |
       v
Provenance and usage integrity (M5)
```

This describes logical responsibilities rather than prescribing the order of existing implementation functions.

M2.1 shall investigate the actual retrieval, collapse and cutoff sequence before altering it.

Where safe collapse is applied before or during bounded admission, equivalent representations should not unnecessarily consume available capacity.

Where equivalence remains unknown, records must remain independently eligible.

The retrieval cutoff must not be applied so early that the proposed cue-dependent mechanism cannot influence candidate admission.

---

# 6. Implementation work packages

## M2.1a – Retrieval ranking characterisation

### Objective

Establish why highly accessible, weakly relevant memories outrank directly relevant evidence.

### Work

Inspect the existing activation and retrieval implementation to establish:

1. The complete ranking calculation.
2. The contribution of each ranking signal.
3. The numerical ranges and distributions of those signals.
4. How retrieval thresholds affect candidate eligibility.
5. Where candidate limits are applied.
6. Where safe collapse is applied relative to those limits.
7. How encoding specificity affects ranking.
8. How spreading activation influences candidate accessibility.
9. Whether any signals are unintentionally counted more than once.
10. Whether ranking behaviour changes with memory population size.

### Required diagnostic evidence

For representative queries, capture the available components of the ranking calculation.

| Diagnostic | Purpose |
|---|---|
| Record identity and memory type | Identify the ranked evidence |
| Baseline activation | Measure established accessibility |
| Recency and frequency contributions | Identify accessibility advantages |
| Query-term coverage | Measure direct lexical relevance |
| Contextual relevance | Measure contextual alignment |
| Encoding specificity contribution | Verify cue-dependent behaviour |
| Associative contribution | Verify indirect retrieval |
| Interference contribution | Identify competitive effects |
| Eligibility and threshold outcome | Identify exclusion before ranking |
| Final ranking score | Explain relative ordering |
| Rank before and after collapse | Identify collapse-dependent behaviour |
| Admission outcome | Identify the final cutoff |

Only components applicable to the actual implementation need to be recorded.

Diagnostics should be available through test instrumentation or existing diagnostic facilities. This does not require a new public observability API.

### Controlled ablation

Use isolated, non-production experiments to establish the influence of individual ranking components.

Experiments may include:

- Removing individual signal contributions.
- Holding temporal state constant.
- Varying observation frequency.
- Varying distractor population size.
- Varying query specificity.
- Varying retrieval thresholds.
- Comparing behaviour before and after safe collapse.

Ablations are investigative tools, not proposed production configurations.

### Deliverables

- A documented explanation of the ranking failure.
- Ranking component measurements.
- Identification of the relevant retrieval cutoffs.
- Reproduction of the existing failures.
- Identification of existing cognitive mechanisms capable of addressing the imbalance.

### Exit criteria

- The incident and migration failures are reproducible.
- The relative contribution of accessibility and retrieval cues is understood.
- The cause is distinguished from threshold exclusion, premature cutoff, collapse and context selection.
- No production ranking change has been introduced.
- The existing strict expected-failure regression remains in place.

---

## M2.1b – Cue-dependent activation calibration

### Objective

Determine whether existing cognitive ranking can be calibrated to recover strongly cued memories without introducing an additional retrieval path.

This is the preferred implementation approach.

### 6.2.1 Existing mechanism preference

Investigate existing mechanisms in the following order:

1. Encoding specificity and context reinstatement.
2. Existing query relevance contributions.
3. Numerical compatibility between ranking signals.
4. Interaction between baseline accessibility and cue-dependent activation.
5. Effects of interference and associative activation.
6. Threshold and cutoff behaviour.

Where an existing mechanism is not contributing as intended, correct that behaviour before introducing a new mechanism.

### 6.2.2 Score calibration

The implementation should establish whether ranking signals operate over compatible numerical ranges.

A bounded relevance contribution may be unable to overcome a substantially larger accessibility contribution.

Potential resolutions may include:

- Correcting inconsistent signal scaling.
- Normalising contributions where justified.
- Refining existing cue-dependent activation.
- Correcting duplicated relevance or accessibility contributions.
- Bounding individual contributions where consistent with the cognitive model.
- Improving the relationship between retrieval cues and encoding specificity.

These are permitted investigation directions, not mandated changes.

Any production adjustment must have a documented explanation grounded in the observed ranking behaviour.

### 6.2.3 Preservation of activation semantics

Calibration must distinguish between changing the influence of activation during a particular retrieval and changing the underlying memory state.

Where possible, the resolution should operate through transient retrieval calculations.

The implementation shall not unintentionally modify:

- Persisted memory strength.
- Historical access records.
- Forgetting behaviour.
- Reconsolidation state.
- Stored observation content.
- Revision history.

Legitimate existing retrieval-related state transitions shall remain intact.

### 6.2.4 Calibration constraints

The implementation shall not:

- Select ranking weights solely because they recover the known incident fixture.
- Introduce query-coverage-first sorting.
- Suppress activation for targeted queries.
- Introduce special treatment for deployment incidents or migration terminology.
- Depend on the presence of explicit query-term matches for associative recall.
- Use population-dependent normalisation without evaluating its stability as unrelated memories accumulate.

Where new constants or configuration parameters are necessary, their purpose, expected operating range and default behaviour must be documented.

The preferred outcome is correction or refinement of existing mechanisms without adding public configuration.

### Acceptance criteria

Calibration must demonstrate that:

- Strongly cued, less accessible memories can outrank weakly relevant, highly accessible memories.
- Activation continues to affect the ordering of comparably relevant memories.
- Weakly specified queries retain meaningful cognitive ranking.
- Associative retrieval continues to recover memories with limited lexical overlap.
- Existing temporal and forgetting behaviour remains intact.
- The affected incident and migration recall scenarios recover.
- The historical recall scenario remains successful.
- Contradiction-related regressions remain protected.
- The solution generalises beyond the original fixture.

### Exit decision

If calibration satisfies all applicable acceptance criteria, proceed directly to M2.1d.

M2.1c shall be skipped with documented justification.

If calibration cannot satisfy the retrieval and cognitive regression requirements together, investigate bounded cue-directed candidate admission.

---

## M2.1c – Bounded cue-directed candidate admission

**Status:** Conditional

### Objective

Provide strongly cued memories with a bounded retrieval opportunity where calibration of existing cognitive ranking alone proves insufficient.

This work package shall only proceed where M2.1b demonstrates that an additional mechanism is justified.

### 6.3.1 Conceptual approach

The proposed mechanism introduces a supplementary admission route into the same memory retrieval system.

```text
                Long-term memory
                        |
          Existing scope and eligibility
                        |
             +----------+----------+
             |                     |
             v                     v
      Cognitive ranking      Strong cue matches
             |                     |
             +----------+----------+
                        |
                        v
            Bounded candidate admission
                        |
                        v
             Safe relationship handling
                        |
                        v
               Bounded retrieval result
```

The mechanism does not introduce a second memory store, persistent index requirement or separate memory type.

It provides an additional opportunity for existing memories to become available for consideration.

### 6.3.2 Admission requirements

The supplementary path shall:

- Operate over the applicable retrieval scope.
- Identify strongly cued eligible memories before they are excluded by the final result cutoff.
- Respect existing access, scope, lifecycle and temporal constraints.
- Remain bounded.
- Preserve meaningful admission from cognitive ranking.
- Deduplicate identical record identities.
- Respect established safe equivalence.
- Avoid similarity-based suppression of distinct claims.

Any change to the interpretation of the existing activation threshold must be explicit and separately validated.

A supplementary admission path must not silently bypass existing forgetting or eligibility semantics.

### 6.3.3 Final result survival

Admission into an intermediate candidate set is not sufficient.

The mechanism must ensure that strongly cued evidence has a meaningful opportunity to survive the final bounded retrieval selection.

Simply merging cognitive and cue-directed candidates and applying the unchanged failing ranking is not an acceptable resolution.

The final policy must be tested against both:

- Top-ten bounded recall.
- Default context preparation.

### 6.3.4 Capacity allocation

Candidate admission may reserve a bounded portion of retrieval capacity for strongly cued memories.

However, fixed allocation ratios shall not be selected in advance.

The appropriate policy must be derived from ranking characterisation and regression evidence.

Any allocation policy shall account for:

- Small result limits.
- Overlap between admission paths.
- Queries with no distinctive cues.
- Queries with many strongly cued memories.
- Competing evidence.
- Unused supplementary capacity.
- Deterministic ordering.

Unused capacity should remain available to the existing cognitive ranking path.

The total returned result count must remain within the requested limit.

The tested default preparation pool shall remain at 50, and working-memory capacity shall remain unchanged.

### 6.3.5 Cue strength

The mechanism should prefer existing relevance and encoding-specificity information.

Raw query-term coverage alone is not sufficient evidence of cue strength.

Where supported by existing mechanisms, cue strength should account for:

- Distinctiveness of matching cues.
- Contextual alignment.
- Coverage of relevant query concepts.
- Temporal applicability.
- Established associations.
- Subject-specific context.

No new language model, embedding dependency or mandatory query classifier shall be introduced.

### 6.3.6 Computational bounds

The supplementary mechanism must not introduce:

- Unbounded retrieval expansion.
- Unbounded pairwise candidate comparisons.
- Repeated complete retrieval passes without justification.
- Uncontrolled memory growth.
- Unnecessary persistent state transitions.

Any additional candidate processing must be measured against the established scale fixture.

Where the existing implementation already evaluates eligible memories before ranking, reuse those computations wherever practical.

### Exit criteria

- The supplementary path is demonstrably necessary.
- Strongly cued evidence survives bounded retrieval.
- Cognitive ranking remains meaningful.
- No unsupported similarity-based suppression occurs.
- Existing eligibility and scope semantics remain intact.
- Result limits are preserved.
- Additional computational cost satisfies the established performance gates.

---

## M2.1d – Candidate competition and evidence integrity

### Objective

Ensure that the selected retrieval resolution remains consistent with the conservative collapse and evidence integrity requirements established in M2.

This work package applies regardless of whether M2.1b or M2.1c provides the final resolution.

### 6.4.1 Independent eligibility

Consider the following memories:

- Project B chose policy A.
- Project B never chose policy A.
- Project B chose policy C.

These records may share substantial lexical similarity.

However, neither similarity nor shared retrieval cues establish equivalence.

All materially distinct records shall remain independently eligible for bounded retrieval unless an established relationship justifies different treatment.

### 6.4.2 Known competing evidence

Where Core possesses an established relationship identifying material competing evidence, the retrieval policy must not unnecessarily exclude that evidence in favour of weakly relevant alternatives.

Existing correction, supersession and temporal mechanisms remain authoritative.

The resolution shall not automatically promote obsolete, withdrawn or inapplicable records solely because they contain strong query matches.

Historical retrieval must continue to respect historical intent.

### 6.4.3 Unknown relationships

Where the relationship between memories cannot be established:

- Do not collapse them based solely on similarity.
- Do not infer that one represents the other.
- Do not classify every similar memory as a contradiction.
- Allow legitimate competition for finite retrieval capacity.

The requirement is independent eligibility and fair retrieval opportunity, not guaranteed delivery of every similar record.

### 6.4.4 Interaction with M3 and M4

M2.1 is responsible for making relevant evidence available to subsequent preparation.

M3 remains responsible for evidence-aware selection within the working-memory and context budget.

M4 remains responsible for assessing what the rendered evidence supports.

Where Core knows that material competing evidence was identified but omitted, that information must remain available to the subsequent assessment stages as necessary.

The implementation should preserve the information required by M3 and M4 without introducing a new persistent evidence model.

### 6.4.5 Distinguishing retrieval failure from missing knowledge

Failure to retrieve relevant evidence within a bounded result set does not prove that the knowledge is absent from long-term memory.

Core's assessment must remain appropriately scoped to the evidence retrieved and delivered.

M2.1 shall not introduce a requirement to exhaustively search long-term memory before returning a missing-knowledge outcome.

Any existing limitations of bounded retrieval should remain explicit.

### Exit criteria

- M2 safe-collapse invariants remain satisfied.
- The known similarity-group contradiction counterexample is protected.
- No unsupported equivalence or supersession relationship is introduced.
- Material competing evidence remains eligible.
- Subsequent context preparation receives the information necessary to apply the parent design.

---

## M2.1e – Regression and cognitive validation

### Objective

Demonstrate that the retrieval resolution improves bounded answerability without degrading existing cognitive behaviour.

### 6.5.1 Required retrieval regression scenarios

| ID | Scenario | Expected outcome |
|---|---|---|
| R01 | Deployment incident surrounded by recent routine notes | Incident evidence appears in top 10 |
| R02 | Migration evidence surrounded by routine notes | Migration evidence appears in top 10 |
| R03 | Historical semantic retrieval | Relevant historical evidence appears in top 10 |
| R04 | Incident retrieval through default preparation | Incident enters the bounded candidate pool |
| R05 | Strong cue match against highly accessible weak match | Strongly cued evidence receives meaningful priority |
| R06 | Similar cue relevance with different accessibility | Activation remains influential |
| R07 | Affirmative and negative claims | No similarity-only suppression |
| R08 | Incompatible claims without explicit negation | Independent eligibility preserved |
| R09 | Established equivalent memories | Existing safe collapse remains effective |
| R10 | Query with no distinctive cues | Cognitive retrieval remains effective |
| R11 | Associative query with low lexical overlap | Relevant associated evidence remains accessible |
| R12 | Paraphrased incident query | Retrieval does not depend solely on original wording |
| R13 | Historical query following temporal change | Appropriate historical evidence remains accessible |
| R14 | Explicit correction or supersession | Applicable evidence remains preferred |
| R15 | Subject-scoped retrieval | No cross-scope admission |
| R16 | Small retrieval limit | Capacity and ordering remain valid |
| R17 | Repeated equivalent preparation | Deterministic outcomes under controlled state |
| R18 | Previously demonstrated diversification counterexample | Competing claim is not excluded by group representative selection |

### 6.5.2 Population growth

Evaluate retrieval as the number of similar, weakly relevant distractors increases.

Use representative populations such as:

- 10 distractors.
- 50 distractors.
- 100 distractors.
- 250 distractors.
- 500 distractors.

Retain the established 12,500-observation fixture for scale validation.

The relevant target memory and retrieval intent should remain constant while distractor populations vary.

Control temporal state and other cognitive inputs so that population effects can be distinguished from changes in activation.

The objective is to demonstrate that increasing populations of weakly relevant memories do not systematically eliminate strongly cued evidence from bounded retrieval.

The implementation is not required to maintain identical rank positions under every change in memory population.

### 6.5.3 Generalisation

Do not rely solely on the original incident and migration examples.

Introduce independently constructed fixtures covering:

- Different terminology.
- Different memory types.
- Different temporal distributions.
- Different recency and frequency distributions.
- Multiple directly relevant memories.
- Competing claims.
- Common query terms appearing across many unrelated records.
- Rare terms appearing in otherwise irrelevant records.
- Strong contextual relevance with weak literal overlap.

At least some evaluation fixtures should be established before final ranking parameters are selected.

These fixtures should not be used for iterative parameter fitting.

### 6.5.4 Retrieval thresholds

Evaluate representative cases using:

- The permissive threshold from the original investigation.
- The published default threshold.
- A more restrictive supported threshold.

Expected outcomes must respect legitimate eligibility differences.

The resolution shall not be considered successful if it only works by weakening retrieval thresholds.

### 6.5.5 Cognitive regression

Run existing applicable regression coverage for:

- ACT-R activation.
- Frequency and recency.
- Encoding specificity.
- Context reinstatement.
- Spreading activation.
- Associative recall.
- Support-context propagation.
- Interference.
- Retrieval-induced inhibition.
- Forgetting.
- Reconsolidation.
- Temporal applicability.
- Historical reconstruction.
- Episodic and semantic memory interaction.
- Metamemory.
- Bounded working memory.

Forgetting and activation tests must establish that the retrieval resolution does not inadvertently make every strongly matching memory accessible regardless of its existing lifecycle and eligibility.

### 6.5.6 Context preparation validation

Before M3 begins, demonstrate that the affected incident, migration and historical evidence becomes available within the default preparation candidate pool.

Where existing context selection can accommodate that evidence, demonstrate delivery.

Any remaining failure caused specifically by working-memory selection or context budgeting shall be recorded as an M3 responsibility.

Final delivery and answerability acceptance remain mandatory under M3 and M4.

### 6.5.7 Existing strict expected failure

The strict expected-failure regression in `test_0204_collapse_baseline.py` shall remain active until the selected resolution demonstrably addresses its underlying cause.

Once resolved:

- Convert the expected failure to a normal passing regression.
- Retain the original retrieval limits.
- Retain the relevant threshold configuration.
- Retain the competing-claim protection.
- Do not weaken the assertion to accept mere storage or admission outside the required result boundary.

### Exit criteria

- All applicable M2.1 regression scenarios pass.
- The original strict expected failure becomes a passing regression.
- Existing cognitive regression coverage passes.
- The resolution demonstrates generalisation beyond the original fixture.
- No retrieval limit has been relaxed to conceal a failure.
- Remaining context selection issues are explicitly assigned to M3.

---

## M2.1f – Performance, backend parity and completion

### Objective

Establish that the selected retrieval resolution is suitable for the 0.20.4 release.

### 6.6.1 Comparison baselines

Use three configurations where applicable:

1. Published Core 0.20.3.
2. The 0.20.4 candidate before M2.1.
3. The completed M2.1 implementation.

These comparisons distinguish:

- The effect of conservative collapse.
- The effect of the new retrieval resolution.
- The cumulative effect relative to the published release.

### 6.6.2 Retrieval quality measurements

| Metric | Purpose |
|---|---|
| Recall@10 for known relevant evidence | Preserve bounded recall |
| Recall within the preparation candidate pool | Verify evidence availability |
| Target evidence rank | Measure ranking improvement |
| First relevant evidence rank | Detect routine-note dominance |
| Competing evidence eligibility and recall | Detect unsafe suppression |
| Associative retrieval success | Protect non-lexical recall |
| Candidate composition | Identify excessive reliance on one signal or admission path |
| Retrieval result count | Verify bounded behaviour |

Relevant evidence sets must be explicitly defined for synthetic fixtures.

Ranking metrics should be interpreted alongside cognitive and evidence integrity tests rather than treated as standalone optimisation objectives.

### 6.6.3 Performance measurements

Measure:

- Retrieval latency.
- Context preparation latency.
- Median and p95 latency.
- Eligible and evaluated candidate counts.
- Ranking operations.
- Additional admission operations, where applicable.
- Database reads and writes.
- Peak memory usage.
- Persistent revision-history growth.

Use the established 12,500-observation scale fixture and representative smaller workloads.

The existing Core performance gates remain authoritative.

Where an additional performance threshold is necessary, it must be agreed before final validation.

### 6.6.4 Backend parity

Execute applicable regression and performance validation against:

- SQLite.
- PostgreSQL.

Verify equivalent observable behaviour for:

- Candidate eligibility.
- Ranking and deterministic ordering.
- Retrieval thresholds.
- Bounded admission.
- Historical applicability.
- Safe collapse.
- Competing evidence handling.
- Scope isolation.
- Intended cognitive state transitions.

Backend-specific physical identifiers may be normalised where necessary.

### 6.6.5 Per-timed-run state verification

The established Core requirement for state verification after every accepted timed run remains mandatory.

Verification shall cover applicable:

- Memory access and usage transitions.
- Activation state.
- Forgetting and interference state.
- Observation integrity.
- Revision history.
- Provenance.
- Subject isolation.
- Unexpected record creation.
- Unexpected persistent mutations.

Independent snapshot-based integrity runs may supplement timing evidence.

They shall not replace state verification following each timed run.

Comparative runs must use equivalent starting conditions where necessary to prevent earlier retrievals from influencing later measurements.

### 6.6.6 Completion findings

Record:

- Root cause of the ranking failure.
- Ranking component measurements.
- Alternatives investigated.
- Selected resolution and justification.
- Rejected alternatives and reasons.
- Configuration or scoring changes.
- Before-and-after retrieval results.
- Generalisation results.
- Cognitive regression results.
- Backend parity results.
- Performance measurements.
- Per-run state verification.
- Remaining limitations.
- Implications for M3 and M4.

Transient experiments and raw evaluation artefacts need not be retained unless required for reproducibility.

### Exit criteria

- The original scale regressions are resolved.
- Safe collapse remains intact.
- Meaningful cognitive ranking is preserved.
- Retrieval and working-memory limits remain unchanged.
- SQLite and PostgreSQL validation passes.
- Existing performance gates are satisfied.
- Every accepted timed run has passed state verification.
- The selected approach and its limitations are documented.
- M2.1 is explicitly accepted before M3 proceeds.

---

## 7. Solution selection decision

The implementation shall follow a calibration-first decision sequence.

```text
Characterise retrieval ranking
             |
             v
Investigate existing cognitive mechanisms
             |
             v
Implement justified calibration
             |
             v
Validate retrieval and cognitive behaviour
             |
             v
Can calibration satisfy all requirements?
        /                         \
      Yes                          No
       |                            |
       |                  Investigate bounded
       |                  cue-directed admission
       |                            |
       +-------------+--------------+
                     |
                     v
          Evidence integrity validation
                     |
                     v
         Cognitive and scale regression
                     |
                     v
          Backend and performance gates
                     |
                     v
                M2.1 complete
```

The preferred resolution is the least complex approach that satisfies the complete acceptance criteria.

### 7.1 Permitted outcomes

| Outcome | Decision |
|---|---|
| Existing mechanism correction resolves the failure | Accept subject to validation |
| Ranking calibration resolves the failure | Accept subject to validation |
| Calibration requires bounded supplementary admission | Accept only with documented justification and validation |
| Query-coverage-first ranking resolves the fixture | Reject |
| Similarity-group diversification resolves the fixture | Reject where distinct evidence is suppressed |
| Increasing retrieval limits resolves the fixture | Reject as the primary resolution |
| No approach satisfies all requirements | Retain the release blocker and review the design |

Failure of the preferred approach does not automatically authorise the supplementary mechanism.

Its necessity and compatibility must be demonstrated.

---

## 8. Additional Core invariants

The existing 0.20.4 invariants I1–I11 remain applicable.

M2.1 introduces the following additional invariants.

**I12 – Cue-dependent retrieval**

Distinctive retrieval cues must meaningfully influence retrieval accessibility. Weakly relevant, highly accessible populations must not systematically prevent strongly cued eligible evidence from entering bounded retrieval.

**I13 – Activation preservation**

Activation must remain a meaningful contributor to retrieval ranking, including targeted, weakly specified and associative retrieval.

**I14 – Bounded admission**

Retrieval must respect requested result limits and established candidate and working-memory constraints.

**I15 – Competition integrity**

Candidate competition must not treat similarity as evidence of equivalence or use unsupported representative selection to suppress materially distinct claims.

**I16 – Eligibility preservation**

Cue-dependent retrieval must respect established scope, lifecycle, temporal, threshold and access semantics.

Any intentionally revised eligibility semantics require explicit design review.

**I17 – Retrieval state integrity**

Ranking, supplementary admission and diagnostic calculations must not introduce unintended persistent state changes or duplicate cognitive state transitions.

---

## 9. Integration with the parent 0.20.4 design

The implementation sequence is amended as follows.

| Milestone | Responsibility |
|---|---|
| M1 | Characterisation and reproduction |
| M2 | Safe collapse and historical evidence preservation |
| M2.1 | Cue-dependent retrieval and bounded candidate competition |
| M3 | Evidence-aware context selection |
| M4 | Assessment and delivery consistency |
| M5 | Provenance and memory-use integrity |
| M6 | Complete validation and release readiness |

M2.1 shall be completed before M3 proceeds.

Existing M2 implementation work shall not be reversed to restore retrieval performance.

M3 shall consume the corrected bounded candidate set and determine the evidence necessary for working-memory preparation.

M4 shall assess the evidence actually delivered.

M5 shall ensure that any additional internal ranking or admission operations do not create duplicate or incorrect usage attribution.

M6 shall repeat the applicable M2.1 acceptance tests against the complete release candidate.

Completion of M2.1 does not replace the final 0.20.4 release gates.

---

## 10. Implementation constraints

The preferred implementation shall remain compatible with the existing public Core API and persistence model.

No new public ranking mode, retrieval strategy configuration or persisted score representation should be introduced unless demonstrated necessary.

Where new internal structures are required, they should remain confined to the retrieval implementation and existing preparation interfaces.

Any proposed change to:

- Public retrieval semantics.
- Activation threshold semantics.
- Persistent memory state.
- Default retrieval limits.
- Public configuration.
- Database schema.
- External dependencies.

shall require explicit review where it exceeds the scope of this design.

---

## 11. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Overfitting ranking to the incident fixture | Independent regression fixtures and parameter validation |
| Activation becomes insignificant | Explicit activation and associative retrieval tests |
| Strong lexical matches displace associated knowledge | Preserve cognitive ranking and test low-overlap retrieval |
| Similarity suppression returns through diversification | Retain independent eligibility and competing-claim regression tests |
| Normalisation becomes population-dependent | Test progressively larger distractor populations |
| Rare but irrelevant terms dominate ranking | Test misleading lexical matches |
| Historical or obsolete knowledge receives inappropriate priority | Preserve temporal and correction semantics |
| Additional admission bypasses forgetting | Preserve eligibility and lifecycle constraints |
| Increased ranking cost | Reuse existing computations and enforce performance gates |
| Duplicate memory-use events | Verify state transitions after retrieval |
| Backend ranking divergence | Require deterministic ordering and backend parity |
| Additional complexity becomes permanent without evidence | Calibration-first implementation and conditional supplementary admission |

---

## 12. Release blocker

The identified retrieval regression is a blocker for Core 0.20.4.

The release must not proceed by accepting weaker retrieval quality in exchange for safer collapse.

The required outcome is simultaneous preservation of:

- Safe memory collapse.
- Strong cue-dependent retrieval.
- Meaningful cognitive activation.
- Independent eligibility of materially distinct evidence.
- Bounded context.
- Consistent answerability.
- Persistent state integrity.
- Accepted performance characteristics.

If no implementation satisfies these requirements, the unresolved design issue must be reviewed rather than concealed through relaxed tests or enlarged retrieval limits.

---

## 13. Definition of done

M2.1 is complete when:

- The root cause of the retrieval ranking failure is understood and documented.
- The deployment incident appears within the top-ten recall results.
- The migration evidence appears within the top-ten recall results.
- Historical recall remains successful.
- The relevant evidence enters the default preparation candidate pool.
- Populations of weakly relevant memories do not systematically crowd out strongly cued eligible evidence.
- Existing activation remains meaningful.
- Associative recall remains effective.
- Safe collapse and competing-claim protection remain intact.
- Retrieval and working-memory limits remain unchanged.
- The strict expected-failure regression has become a normal passing test.
- Independent generalisation tests pass.
- SQLite and PostgreSQL validation passes.
- Existing performance gates are satisfied.
- Every accepted timed run passes state verification.
- The implementation and its limitations are documented.
- M3 is able to proceed against the corrected retrieval foundation.

---

## 14. Architectural conclusion

CogKura's retrieval architecture must distinguish between a memory's established accessibility and its accessibility in response to a particular retrieval intent.

A recent and frequently accessed memory may be highly accessible without being relevant to the current question.

An older and less frequently accessed memory may become strongly accessible when appropriate retrieval cues are presented.

The purpose of M2.1 is to ensure that this cue-dependent behaviour remains effective when memories compete for bounded retrieval capacity.

The solution must preserve CogKura's cognitive foundations rather than replace them with conventional relevance-first retrieval.

The governing principle is:

**Memory accessibility should influence recall, but it must not systematically prevent sufficiently distinctive retrieval cues from recovering relevant eligible knowledge.**