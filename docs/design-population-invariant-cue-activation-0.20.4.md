# CogKura Core 0.20.4 – M2.1b: Population-Invariant Cue Activation and Associative Preservation

**Status:** Proposed  
**Target:** Core 0.20.4  
**Parent milestone:** M2.1 – Cue-Dependent Retrieval and Bounded Candidate Competition  
**Classification:** Cognitive architecture refinement  
**Dependency:** M2.1b bounded calibration investigation  
**Blocks:** M2.1 completion and M3  
**Conditional successor:** M2.1c – Bounded Cue-Directed Candidate Admission

---

## 1. Background

The conservative collapse changes introduced during Core 0.20.4 exposed a weakness in bounded cognitive retrieval.

Directly relevant memories can be excluded either because they fall below the activation threshold or because highly accessible but weakly relevant memories occupy the bounded retrieval results.

M2.1a established the underlying ranking behaviour.

The subsequent M2.1b investigation evaluated a bounded cue-dependent calibration intended to improve effective activation while preserving existing cognitive behaviour.

The experimental calibration recovered the incident and migration records in the 12,500-observation scale fixture.

However:

- The smaller incident reproduction remained unresolved.
- An existing associative-ranking control failed.
- The sensitivity sweep found no acceptable tested parameter setting.
- Unrelated memory population growth was shown to increase target activation through IDF.

Weaker cue contributions preserved the associative-ranking control but left the scale evidence around rank 240.

Stronger contributions recovered the scale evidence but failed the associative-ranking control.

The experimental calibration was rejected and was not applied to production Core.

### 1.1 Current validation baseline

| Measurement | Result |
|---|---:|
| Passing tests | 1,113 |
| Skipped tests | 68 |
| Strict expected failures | 5 |
| Ruff | Passed |
| MyPy | Passed |
| Production scoring | Unchanged |
| M2.1b | Unresolved |
| Bench ambiguity | Unresolved |

The five strict expected failures and outstanding Bench ambiguity remain release blockers.

The investigation changes are currently uncommitted.

### 1.2 References

- `docs/findings/0.20.4-m21b-calibration.md`
- `docs/findings/0.20.4-m21b-experimental.patch`
- `scripts/investigate_bounded_cue_sensitivity.py`
- `docs/findings/0.20.4-m21-ranking-characterization.md`
- `docs/findings/0.20.4-candidate-progress.md`
- Existing M2.1 and M2.1b design notes.
- Parent Core 0.20.4 design note.

---

## 2. Problem statement

The investigation indicates that the retrieval weakness may not be resolvable through calibration of a single cue contribution.

Three distinct architectural concerns have been identified.

### 2.1 Population-dependent activation

Inverse document frequency derives cue weight from the relative frequency of a term within a population.

Conceptually:

```text
IDF(t) = ln(N / df(t))
```

Where:

- `N` is the total memory population.
- `df(t)` is the number of memories containing the term.

Increasing `N` without changing `df(t)` increases the calculated contribution.

Consequently, adding unrelated memories can increase the effective activation of an existing memory without changing:

- Its content.
- Its historical accessibility.
- Its recorded use.
- Its relevant retrieval cues.
- Its associations.
- Its encoding context.

This is undesirable where the resulting contribution determines cognitive activation eligibility.

### 2.2 Direct and associative retrieval competition

The bounded calibration improves direct retrieval but changes an established associative-ranking result.

This suggests that direct cue alignment and associative activation may not be sufficiently distinguished within the tested formulation.

Increasing the influence of direct matching may recover explicitly requested knowledge while reducing the relative accessibility of legitimately associated knowledge.

The investigation has not established that these requirements are inherently incompatible. It has established that the tested formulation and parameter settings cannot satisfy them together.

### 2.3 Eligibility and bounded admission

Activation eligibility and bounded candidate admission are separate responsibilities.

A memory may be:

- Ineligible under the activation threshold.
- Eligible but outside the requested retrieval limit.
- Retrieved but excluded from working memory.
- Delivered as part of the prepared context.

Improving activation eligibility does not necessarily resolve bounded competition.

Conversely, changing candidate admission cannot recover an ineligible memory without altering eligibility semantics.

---

## 3. Objectives

This refinement shall:

- Eliminate unjustified population-dependent cue activation.
- Preserve existing associative retrieval behaviour.
- Establish a clear distinction between direct cue alignment and associative activation.
- Resolve both the smaller and scale incident retrieval failures.
- Restore migration retrieval.
- Preserve historical and semantic retrieval.
- Maintain meaningful activation, forgetting and interference.
- Preserve conservative collapse and competing-evidence integrity.
- Maintain existing activation thresholds and retrieval limits.
- Establish whether a coherent activation calibration can also satisfy bounded retrieval requirements.
- Produce an explicit decision regarding M2.1c.

### 3.1 Non-objectives

This refinement shall not introduce:

- Further unrestricted ranking parameter sweeps.
- Query-coverage-first ranking.
- A larger default candidate pool.
- A lower default activation threshold.
- Similarity-based representative selection.
- Unconditional lexical retrieval.
- A replacement associative retrieval mechanism.
- A new memory type or persistent score representation.
- A new embedding or language model dependency.
- Fixture-specific ranking logic.
- An implicit bypass of activation eligibility.
- Changes to Bench expectations merely to accommodate Core behaviour.

---

## 4. Architectural principles

### 4.1 Population invariance

Adding memories unrelated to a retrieval cue must not independently strengthen that cue's contribution to the effective activation of an existing memory.

Where the following remain equivalent:

- Target memory.
- Retrieval intent.
- Relevant cue associations.
- Temporal state.
- Recorded use.
- Encoding context.
- Other legitimate cognitive inputs.

The target's cue-dependent activation should remain equivalent within the established numerical tolerance.

Population invariance does not require retrieval rank to remain unchanged.

New memories may legitimately compete for retrieval capacity. New relevant associations may also legitimately change cue competition.

The requirement concerns unjustified changes in activation caused solely by unrelated population growth.

### 4.2 Statistical relevance is not cognitive strength

Statistical relevance measures may remain useful for retrieval.

However, a change in statistical rarity must not automatically be interpreted as increased cognitive accessibility.

Any continued use of IDF within retrieval shall have an explicitly defined responsibility.

Population-dependent relevance calculations must not produce unjustified changes in activation eligibility.

### 4.3 Direct matching is not associative activation

Direct cue alignment reflects how well a memory corresponds to the current retrieval intent.

Associative activation reflects accessibility arising from meaningful connections between memories and retrieval context.

These contributions may interact but must not be treated as interchangeable.

Low literal query coverage does not establish low cognitive relevance.

### 4.4 Accessibility is not admission

Activation determines whether a memory is accessible under the current retrieval conditions.

Bounded admission determines which accessible memories enter the requested result set.

The activation model must not be distorted solely to compensate for a finite result limit.

### 4.5 Cognitive mechanisms remain authoritative

Existing mechanisms remain responsible for their established behaviour.

| Mechanism | Responsibility |
|---|---|
| Base-level activation | Historical accessibility |
| Encoding specificity | Cue and encoding-context alignment |
| Spreading activation | Associative accessibility |
| Interference | Competition between memories |
| Forgetting | Reduced accessibility over time |
| Reconsolidation | Knowledge revision and updating |
| Direct cue alignment | Alignment with the current retrieval intent |
| Bounded admission | Selection within finite retrieval capacity |
| Metamemory | Assessment of available knowledge |

This design refines the interaction between these responsibilities rather than replacing them.

---

## 5. Proposed logical architecture

```text
Retrieval intent
       |
       v
Existing scope and lifecycle constraints
       |
       v
Retrieval cue construction
       |
       v
Independent cue accounting
       |
       +-----------------------------+
       |                             |
       v                             v
Direct cue alignment        Existing associative
                            activation
       |                             |
       +-------------+---------------+
                     |
                     v
         Established accessibility
                     +
        Applicable cue contributions
                     |
                     v
           Effective activation
                     |
                     v
        Existing activation threshold
                     |
                     v
             Eligible memories
                     |
                     v
          Bounded candidate competition
                     |
                     v
           Safe relationship handling
                     |
                     v
             Bounded recall results
```

The pipeline represents logical responsibilities.

It does not prescribe additional retrieval passes, new classes or changes to the physical ordering of existing implementation functions.

Existing mechanisms should be reused wherever possible.

### 5.1 Conceptual activation model

A conceptual representation is:

```text
A_effective = B + S + C + O
```

Where:

- `B` represents established accessibility.
- `S` represents existing associative activation.
- `C` represents direct cue-dependent activation.
- `O` represents other existing applicable cognitive contributions.

The actual Core calculation must be inspected before implementing this separation.

Existing contributions must not be duplicated through the addition of new terms.

Where direct cue influence already exists, refinement or replacement of that contribution is preferred to an additional boost.

### 5.2 Bounded cue influence

Direct cue influence shall remain explicitly bounded.

The maximum influence must be justified independently of the activation deficit of a particular failing memory.

The calibration shall not increase the bound repeatedly until the known fixtures pass.

### 5.3 Transient effective activation

The calibrated cue contribution shall remain transient.

It must not independently modify:

- Stored memory strength.
- Recorded-use history.
- Observation content.
- Revision history.
- Established associations.
- Forgetting state.

Legitimate existing retrieval-related cognitive state transitions remain unchanged.

---

## 6. Investigation and implementation sequence

The following experiments extend the existing M2.1b investigation.

Each experiment shall be independently measurable.

Production changes shall not be accepted until the selected combination satisfies the applicable correctness and cognitive preservation requirements.

---

### E5 – Population invariance

#### Objective

Establish and eliminate the unjustified relationship between unrelated population growth and target activation.

#### E5.1 Identify the source of population dependence

Inspect the existing IDF calculation and its consumers.

Establish:

- Whether IDF is used directly or indirectly within effective activation.
- Whether it influences threshold eligibility.
- Whether it influences final ranking.
- Which population determines its denominator.
- Whether statistics are global, subject-scoped or otherwise constrained.
- Whether the experimental calibration introduced or amplified the behaviour.
- Whether existing mechanisms depend on the same statistics.

The investigation shall distinguish existing production behaviour from behaviour introduced by the rejected experimental patch.

#### E5.2 Paired population fixtures

Construct paired fixtures in which the target memory and retrieval conditions remain equivalent while unrelated population size varies.

| Property | Small fixture | Large fixture |
|---|---|---|
| Target content | Identical | Identical |
| Target creation time | Identical | Identical |
| Recorded use | Identical | Identical |
| Retrieval intent | Identical | Identical |
| Relevant cue associations | Identical | Identical |
| Encoding context | Identical | Identical |
| Evaluation time | Identical | Identical |
| Unrelated observations | Few | Many |

The additional observations must not introduce legitimate associations with the target or change the applicable retrieval cues.

Population growth should be tested both within the permitted retrieval scope and outside it.

Out-of-scope population growth must not influence scoped activation statistics.

#### E5.3 Separate activation and ranking measurements

Capture:

- Existing base-level activation.
- Associative activation.
- Direct cue contribution.
- IDF-derived contributions.
- Effective activation.
- Threshold eligibility.
- Final ranking score.
- Final rank.
- Candidate admission.

The test must distinguish a change in activation from legitimate changes in competition.

#### E5.4 Resolution

Investigate removing population-dependent statistics from activation eligibility or replacing their influence with a population-invariant equivalent.

If IDF remains in final relevance ranking, its effects must be independently justified and validated.

The resolution must not simply move an uncontrolled population effect from activation into another stage of retrieval.

#### Exit criteria

- The new strict expected-failure population-growth test passes.
- Adding unrelated memories does not unjustifiably increase target activation.
- Threshold eligibility remains stable under irrelevant population growth.
- Legitimate changes in relevant cue competition remain possible.
- The selected approach is documented.
- Existing scope isolation remains intact.

---

### E6 – Association-dependent cue strength

#### Objective

Investigate whether cue distinctiveness can be represented through meaningful associations rather than relative population rarity.

#### E6.1 Existing mechanisms first

Establish whether CogKura already accounts for cue competition through:

- Spreading activation.
- Associative strength.
- Encoding specificity.
- Interference.
- Existing cue-frequency information.

An additional fan-sensitive mechanism shall not be introduced if an existing mechanism already provides the required behaviour.

#### E6.2 Cognitive rationale

The ACT-R-inspired fan-effect principle provides a useful direction: cues associated with many competing memories may provide less activation to individual memories.

Unlike population-relative rarity, this principle depends on relevant associations.

Adding unrelated memories does not necessarily change the strength of a cue's association with a target memory.

#### E6.3 Candidate experimental formulation

If a new bounded contribution is necessary, investigate a function conceptually equivalent to:

```text
g(f) = 1 / (1 + lambda * ln(f))

f >= 1
lambda >= 0
```

Where:

- `f` represents the number of applicable associations for an established matching cue.
- `lambda` controls sensitivity to associative competition.
- `g(f)` represents a bounded contribution.

This is an illustrative fan-inspired adaptation, not a prescribed ACT-R equation or required implementation.

A cue with no established alignment must not receive activation merely because its association count is low.

#### E6.4 Define meaningful associations

Before implementing a fan-sensitive contribution, establish:

- What constitutes a cue.
- What constitutes an association.
- Whether textual occurrences and cognitive associations are distinguishable.
- Which memory population contributes to the association count.
- How equivalent memory representations affect counting.
- How distinct and contradictory memories affect competition.
- How corrections, withdrawal and historical applicability affect associations.

A raw count of textual occurrences must not be presented as an established cognitive association without justification.

#### E6.5 Required behaviour

| Population change | Expected cue behaviour |
|---|---|
| Add unrelated memories | No independent strengthening |
| Add out-of-scope memories | No effect |
| Add legitimate competing associations | Competition may increase |
| Add a repeated representation of the same cue | No unjustified activation inflation |
| Add an unrelated rare word | No automatic strengthening |
| Recall or use the target | Existing cognitive learning applies |

#### Exit criteria

- Existing fan-like behaviour is understood.
- Any new distinctiveness contribution has a defensible rationale.
- Population invariance is preserved.
- Rare-word and query-padding controls pass.
- Existing associative mechanisms are not duplicated.
- Cue influence remains bounded.

If existing mechanisms satisfy the requirements, no additional fan-sensitive contribution shall be introduced.

---

### E7 – Separate direct alignment from associative activation

#### Objective

Determine whether the associative-ranking regression arises from an inappropriate interaction between direct cue matching and existing associative activation.

#### E7.1 Characterise the failed associative control

Record:

- The retrieval intent.
- The expected memory ordering.
- The cognitive rationale for that ordering.
- Existing activation contributions.
- Existing associative contributions.
- Direct query alignment.
- The effect of the rejected calibration.
- The point at which the expected ordering changes.

The expected behaviour must be established independently of the proposed resolution.

An existing test must not be weakened merely because a new calibration changes its outcome.

#### E7.2 Distinguish contribution responsibilities

Direct cue alignment should identify memories that meaningfully correspond to the current retrieval intent.

Associative activation should identify memories connected to that intent through established cognitive associations.

The implementation must not require associated memories to reproduce the wording of the query to remain competitive.

#### E7.3 Avoid unrestricted combined boosts

Where a memory receives both direct and associative support, establish whether these contributions represent independent information.

The same underlying evidence must not receive multiple unrestricted activation advantages.

Where appropriate, investigate shared or bounded allocation of cue influence.

#### E7.4 Required controls

| Retrieval scenario | Required behaviour |
|---|---|
| Explicit request for a known incident | Direct evidence remains accessible |
| Retrieval of associated consequences | Associated evidence remains accessible |
| Low lexical overlap with strong associations | Existing associative retrieval preserved |
| High lexical overlap with weak contextual alignment | No unjustified promotion |
| Subject-only query | Existing contextual retrieval preserved |
| Comparable cue alignment | Activation remains influential |
| Mixed direct and associative evidence | Neither contribution is systematically erased |

#### Exit criteria

- The associative-ranking regression is explained.
- The existing associative control passes.
- Independent associative controls pass.
- Direct incident and migration evidence remains recoverable.
- Existing cognitive mechanisms retain meaningful influence.

---

### E8 – Bounded partial matching

**Status:** Conditional investigation.

#### Objective

Determine whether bounded mismatch handling can reduce irrelevant competition without increasing positive cue activation beyond defensible limits.

This experiment shall only proceed where E5–E7 demonstrate that mismatch handling addresses a remaining identified weakness.

#### E8.1 Conceptual approach

A possible conceptual model is:

```text
A_effective = B + S + C - P
```

Where `P` represents a bounded penalty for an established mismatch with the retrieval intent.

This is not a required implementation.

The purpose is to investigate whether poorly aligned memories receive an excessive competitive advantage under a well-specified retrieval intent.

#### E8.2 Absence of matching text is not mismatch

The following must remain distinguishable:

- A memory that explicitly conflicts with an applicable retrieval constraint.
- A memory that lacks literal query terms.
- A memory that contributes relevant associated knowledge.
- A memory whose relationship to the query remains uncertain.

Low query coverage alone must not produce a mismatch penalty.

#### E8.3 Contradictory evidence

A contradiction of an answer or claim is not necessarily a mismatch with the retrieval intent.

For example, when retrieving knowledge about whether a project adopted a policy, both affirmative and negative evidence may be directly relevant.

A partial-matching adjustment must not suppress contradictory evidence merely because it differs from a presumed answer.

Established scope, temporal and lifecycle exclusions remain authoritative.

#### E8.4 Bounds

Any mismatch contribution must:

- Remain explicitly bounded.
- Have a documented cognitive rationale.
- Avoid duplicating existing interference.
- Preserve associative retrieval.
- Preserve competing-evidence eligibility.
- Avoid introducing new inferred knowledge relationships.

#### E8.5 Limitations

A mismatch penalty may improve competition among eligible memories.

It cannot independently resolve the activation deficit of a memory below the threshold.

Positive cue-dependent activation remains necessary where appropriate.

#### Exit criteria

- The mechanism is demonstrably necessary.
- Mismatch is distinguishable from weak textual overlap.
- The associative-ranking control remains successful.
- Contradiction protections remain intact.
- No unconditional lexical penalty is introduced.

If the mechanism cannot satisfy these requirements, reject it.

E8 may be skipped with documented justification.

---

### E9 – Joint calibration and architectural feasibility

#### Objective

Determine whether a population-invariant effective activation model can simultaneously satisfy activation eligibility, cognitive preservation and bounded retrieval requirements.

#### E9.1 Integrate only justified changes

Combine the minimum necessary changes established by E5–E8.

Do not incorporate every experimental mechanism merely because it was investigated.

Each retained contribution must have an independently demonstrated responsibility.

#### E9.2 Establish feasibility constraints

Measure:

- The activation deficit of each appropriately recoverable target.
- The ranking deficit of eligible targets.
- The range of cue contributions preserving associative ordering.
- The range preserving recency and recorded-use controls.
- The maximum contribution consistent with forgetting.
- The effect of unrelated population growth.

The objective is to establish whether a meaningful operating region exists.

The measured deficits are diagnostic quantities, not automatically selected calibration constants.

#### E9.3 Parameter sensitivity

Evaluate a predefined range of candidate settings.

The range, rationale and evaluation procedure must be documented before final results are assessed.

Avoid repeated broad sweeps over increasingly complex combinations of arbitrary parameters.

Where possible, identify a stable operating region rather than a narrowly tuned setting.

If no tested setting satisfies the complete requirements, record the result as a failed calibration.

Do not claim mathematical impossibility unless supported by the analysis.

#### E9.4 Independent eligibility acceptance

Evaluate activation eligibility separately from the final result cutoff.

For the published default threshold, establish whether the target fixtures represent appropriately recoverable memories.

The expected behaviour must be agreed before final parameter selection.

A strongly cued memory may legitimately remain inaccessible if established cognitive constraints justify that outcome.

#### E9.5 Bounded retrieval acceptance

After eligibility has been established, evaluate whether relevant records survive bounded candidate competition.

The existing recall, preparation and working-memory limits remain unchanged.

| Boundary | Limit |
|---|---:|
| Recall evaluation | 10 |
| Preparation candidate pool | 50 |
| Working-memory capacity | 8 |

M3 remains responsible for final evidence-aware working-memory selection.

#### Exit criteria

E9 shall produce one of the following decisions:

1. Calibration satisfies eligibility, ranking and cognitive preservation.
2. Calibration satisfies eligibility and cognitive preservation, but bounded ranking remains unresolved.
3. Calibration cannot satisfy eligibility without compromising cognitive behaviour.
4. Population invariance or another architectural invariant remains unresolved.

The decision determines whether M2.1c is appropriate.

---

### E10 – Independent validation and completion evidence

#### Objective

Verify that the selected activation calibration generalises beyond the original investigation fixtures.

#### E10.1 Comparison baselines

Compare applicable results against:

1. Published Core 0.20.3.
2. Current unchanged Core 0.20.4 scoring.
3. Rejected bounded calibration.
4. Selected population-invariant calibration.

Retain equivalent starting memory state and evaluation conditions.

#### E10.2 Independent validation

Use fixtures that were not employed to select the final calibration parameters.

Validation shall cover different:

- Memory types.
- Retrieval terminology.
- Temporal distributions.
- Accessibility distributions.
- Population sizes.
- Association densities.
- Retrieval thresholds.
- Query specificity.

#### E10.3 Backend parity

Execute applicable validation against SQLite and PostgreSQL.

Equivalent state and retrieval conditions shall produce equivalent observable behaviour.

Any numerical tolerance or permitted backend-specific differences must be documented.

#### E10.4 Completion evidence

Record:

- Selected implementation and rationale.
- Rejected alternatives.
- Population-invariance measurements.
- Direct and associative contribution measurements.
- Eligibility outcomes.
- Bounded ranking outcomes.
- Parameter sensitivity.
- Independent validation results.
- Performance results.
- Backend parity.
- State verification.
- Remaining limitations.
- Explicit decision regarding M2.1c.

---

## 7. Required regression matrix

### 7.1 Direct retrieval correctness

| ID | Scenario | Required outcome |
|---|---|---|
| P01 | Smaller incident reproduction | Existing retrieval regression resolved |
| P02 | Scale incident reproduction | Top-ten recall |
| P03 | Scale migration reproduction | Top-ten recall |
| P04 | Historical retrieval | Existing success preserved |
| P05 | Independent episodic retrieval | Expected behaviour preserved |
| P06 | Independent semantic retrieval | Expected behaviour preserved |
| P07 | Paraphrased retrieval | Relevant evidence remains accessible |
| P08 | Default-threshold recovery | Agreed cognitive expectation satisfied |

### 7.2 Population invariance

| ID | Scenario | Required outcome |
|---|---|---|
| P09 | Unrelated population growth | Target activation remains equivalent |
| P10 | Out-of-scope population growth | No scoped activation effect |
| P11 | Equivalent target in small and large fixtures | Equivalent cue contribution |
| P12 | Additional relevant cue associations | Legitimate competition preserved |
| P13 | Population growth with fixed cue frequency | No unjustified eligibility transition |
| P14 | Repeated cue representation | No artificial strengthening |

### 7.3 Associative and cognitive preservation

| ID | Scenario | Required outcome |
|---|---|---|
| P15 | Existing failed associative-ranking control | Original expected ordering restored |
| P16 | Independent associative retrieval | Expected behaviour preserved |
| P17 | Low lexical overlap with strong association | Relevant associated knowledge retained |
| P18 | Recency | Meaningful accessibility influence |
| P19 | Recorded use | Existing learning influence |
| P20 | Subject-only retrieval | Existing contextual behaviour preserved |
| P21 | Weakly specified retrieval | Existing cognitive behaviour preserved |
| P22 | Deeply inaccessible memory | Strong text match does not guarantee eligibility |
| P23 | Forgetting | Existing intended behaviour preserved |
| P24 | Interference | Existing intended behaviour preserved |
| P25 | Retrieval-induced inhibition | Existing intended behaviour preserved |

### 7.4 Cue integrity

| ID | Scenario | Required outcome |
|---|---|---|
| P26 | Rare irrelevant word | No unjustified promotion |
| P27 | Query padding | No artificial activation inflation |
| P28 | Duplicated subject and entity cues | No unjustified independent reinforcement |
| P29 | Common contextual cue | Does not systematically obscure distinctive cues |
| P30 | No additional meaningful cues | Established activation remains meaningful |
| P31 | Multiple independent cues | Total influence remains bounded |

### 7.5 Evidence and execution integrity

| ID | Scenario | Required outcome |
|---|---|---|
| P32 | Affirmative and negative claims | No similarity-only suppression |
| P33 | Incompatible claims without negation | Independent eligibility preserved |
| P34 | Established equivalence | Safe collapse remains available |
| P35 | Explicit correction | Existing correction semantics preserved |
| P36 | Historical supersession | Applicable knowledge retained |
| P37 | Withdrawn or inaccessible record | Hard exclusion respected |
| P38 | Equivalent controlled retrievals | Deterministic outcomes |
| P39 | SQLite and PostgreSQL | Equivalent observable behaviour |
| P40 | Diagnostic and calibration calculations | No unintended persistent mutations |

Existing assertions shall remain authoritative where they are more specific than this matrix.

---

## 8. Population growth and scale validation

Retain the established 12,500-observation fixture.

Evaluate progressively larger populations of unrelated and weakly relevant observations.

Population experiments shall distinguish three cases.

### 8.1 Irrelevant growth

Additional memories have no legitimate relationship to the target or retrieval intent.

Expected behaviour:

- Target cue contribution remains equivalent.
- Target effective activation remains equivalent.
- Activation eligibility remains unchanged.

### 8.2 Relevant associative growth

Additional memories share meaningful retrieval cues or associations.

Expected behaviour:

- Associative competition may change.
- Effective activation may legitimately change.
- Retrieval ranking may change.

### 8.3 Weakly relevant distractor growth

Additional memories are highly accessible but only weakly aligned with the retrieval intent.

Expected behaviour:

- Strongly cued eligible memories must receive a meaningful opportunity within bounded retrieval.
- Activation remains influential.
- Distinct competing claims remain independently eligible.
- Retrieval limits remain unchanged.

Failure of bounded competition in this third case does not automatically demonstrate failure of the effective activation model.

It may justify M2.1c.

---

## 9. Performance and state integrity

All established Core 0.20.4 and M2.1 performance gates remain authoritative.

Measure applicable changes in:

- Activation calculation latency.
- Cue statistics calculation.
- Retrieval latency.
- Context preparation latency.
- Median and p95 latency.
- Eligible candidate counts.
- Database operations.
- Peak memory consumption.
- Revision-history growth.

### 9.1 Population-statistics costs

Any new association-dependent calculation must be evaluated for:

- Additional database reads.
- Repeated scanning of eligible memories.
- Cache invalidation complexity.
- Scope isolation.
- Behaviour under growing memory populations.

A new persistent index, cache or schema change shall require explicit justification and design review.

### 9.2 Per-timed-run state verification

Every accepted timed run shall be followed by the required state verification.

Independent snapshot integrity runs remain supplementary and shall not replace this requirement.

Verification shall cover:

- Intended access and usage transitions.
- Persistent memory strength.
- Observation content.
- Historical and revision integrity.
- Provenance.
- Forgetting and interference state.
- Scope isolation.
- Absence of unintended cue-dependent persistent state.
- Absence of duplicate cognitive transitions.

---

## 10. M2.1b termination and M2.1c decision gate

This refinement establishes an explicit stopping point for activation calibration.

The investigation shall not continue indefinitely through additional parameter sweeps.

Following E9 and applicable independent validation, select one of the following outcomes.

### Outcome A – Calibration accepted

Effective activation is population-invariant, cognitive controls pass, and bounded retrieval requirements are satisfied.

**Decision:**

- Accept the calibration.
- Skip M2.1c.
- Complete M2.1d–M2.1f.
- Proceed to M3 following milestone acceptance.

### Outcome B – Activation accepted, bounded competition unresolved

Effective activation is population-invariant.

Appropriate eligibility is established.

Existing cognitive and associative controls pass.

However, eligible relevant evidence continues to be excluded by bounded candidate competition.

**Decision:**

- Accept the effective activation component.
- Record the remaining ranking limitation.
- Proceed to conditional M2.1c.
- Retain unresolved bounded retrieval tests as release blockers.
- Do not declare M2.1 complete.

M2.1c shall operate exclusively over appropriately eligible memories unless a separate eligibility design change is explicitly approved.

### Outcome C – Effective activation remains unresolved

Appropriate eligibility cannot be established without compromising associative retrieval, activation preservation or forgetting.

**Decision:**

- Reject the calibration.
- Retain existing production scoring.
- Initiate explicit activation architecture review.
- Do not use M2.1c to conceal the unresolved eligibility failure.

### Outcome D – Population or integrity failure remains

The proposed calibration continues to exhibit unjustified population dependence, unsafe suppression or unintended persistent state changes.

**Decision:**

- Reject the calibration.
- Retain the applicable strict expected failures.
- Maintain the release blocker.

### 10.1 Important distinction

Acceptance of effective activation does not require premature acceptance of bounded ranking.

Where the two responsibilities can be independently validated, a sound activation calculation may be retained while bounded competition is addressed through M2.1c.

This distinction is necessary to prevent continued distortion of cognitive activation solely to achieve a particular retrieval cutoff.

---

## 11. CogKura Bench ambiguity

The outstanding Bench ambiguity remains an independent release blocker.

It shall not be treated as resolved by successful completion of the activation calibration.

The expected benchmark behaviour must be established independently of the proposed Core changes.

Where a benchmark fixture or expectation requires correction, the rationale and comparative results must be documented.

The same interpretation shall apply to all relevant comparison baselines.

No benchmark assertion may be relaxed solely to permit Core 0.20.4 release.

---

## 12. Additional invariants

The existing parent design invariants I1–I24 remain applicable.

This refinement introduces the following additional invariants.

**I25 – Population-invariant activation**

Unrelated population growth must not independently increase or decrease the cue-dependent activation of an existing memory.

**I26 – Association-dependent competition**

Changes in cue competition must arise from relevant associations or other justified cognitive inputs, rather than total population size alone.

**I27 – Associative preservation**

Direct cue calibration must preserve established associative retrieval behaviour.

**I28 – Contribution integrity**

Direct alignment and associative activation must retain distinguishable responsibilities without unjustified duplication.

**I29 – Accessibility and admission separation**

Activation eligibility must remain distinguishable from bounded candidate admission.

**I30 – Mismatch integrity**

Weak literal query overlap, uncertainty or contradiction of a candidate answer must not automatically constitute a retrieval mismatch.

---

## 13. Repository and investigation hygiene

Retain the existing investigation evidence:

- M2.1b findings.
- Rejected experimental patch.
- Sensitivity reproduction script.
- Strict expected-failure tests.
- Relevant independent controls.

The rejected experimental patch shall remain clearly identified as investigation evidence and must not form part of production scoring.

Before further experimentation, review the current uncommitted changes.

Separate reproducible characterisation and regression coverage from rejected production experiments so that the accepted baseline remains unambiguous.

Transient evaluation outputs and intermediate experimental databases need not be retained unless required for reproducibility.

The eventual completion note shall identify the commands, versions, configurations and fixtures necessary to reproduce the accepted results.

---

## 14. Definition of done

### 14.1 Effective activation acceptance

Effective activation may be accepted independently when:

- Population invariance is demonstrated.
- Direct cue influence remains bounded.
- Appropriate default-threshold eligibility is established.
- Associative-ranking controls pass.
- Independent episodic and semantic controls pass.
- Recency and recorded-use controls pass.
- Subject-only, rare-word and query-padding controls pass.
- Forgetting and interference remain meaningful.
- Scope and lifecycle restrictions remain authoritative.
- No unintended persistent state changes occur.
- Applicable independent validation passes.

### 14.2 M2.1b completion

M2.1b is complete when:

- The selected activation calibration is accepted.
- The population-growth strict expected failure becomes a passing regression.
- Remaining bounded retrieval failures are either resolved or explicitly assigned to M2.1c.
- Parameter selection and sensitivity are documented.
- Applicable backend and performance requirements are satisfied.
- Per-timed-run state verification is complete.
- The decision regarding M2.1c is recorded.

### 14.3 M2.1 completion

M2.1 remains incomplete until:

- Both incident retrieval cases pass.
- Migration retrieval passes.
- Historical retrieval remains successful.
- All relevant strict expected failures are resolved.
- Associative retrieval remains effective.
- Safe collapse and competing-evidence protections remain intact.
- Retrieval limits remain unchanged.
- Complete backend and performance validation passes.

The separate Bench ambiguity must also be resolved before Core 0.20.4 release.

---

## 15. Architectural conclusion

CogKura's cognitive activation should respond to meaningful changes in memory state and retrieval circumstances.

It should not independently strengthen a memory because unrelated knowledge has accumulated.

Direct cue alignment, associative activation and established accessibility contribute different information to the retrieval process.

The objective is to preserve those distinctions while providing an effective model of cue-dependent accessibility.

Where a memory is appropriately accessible but excluded by finite retrieval capacity, the problem belongs to bounded candidate competition.

The governing principles are:

- Unrelated knowledge does not independently strengthen existing memories.
- Distinctive cues derive influence from meaningful alignment and associations.
- Direct matching must not displace legitimate associative retrieval.
- Cognitive activation remains bounded and meaningful.
- Activation eligibility and bounded admission are separate responsibilities.
- Evidence integrity remains authoritative throughout retrieval.

The purpose of this refinement is to establish a sound cognitive activation foundation, not to force a single activation formula to solve every problem associated with bounded retrieval.