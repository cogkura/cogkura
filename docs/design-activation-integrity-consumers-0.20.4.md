# CogKura Core 0.20.4 – M2.1b: Activation Integrity and Consumer Compatibility

**Status:** Proposed  
**Target:** Core 0.20.4  
**Parent milestone:** M2.1 – Cue-Dependent Retrieval and Bounded Candidate Competition  
**Classification:** Cognitive activation correctness and architectural separation  
**Current decision:** Outcome D – activation integrity remains unresolved  
**Dependency:** Committed population-invariance investigation baseline  
**Blocks:** M2.1c authorisation, M2.1 completion and M3

---

## 1. Background

The conservative memory collapse changes introduced during Core 0.20.4 exposed weaknesses in cognitive retrieval under bounded competition.

Subsequent M2.1 investigations established that directly relevant evidence can be excluded through two distinct mechanisms:

1. Failure to satisfy the activation threshold.
2. Failure to survive bounded retrieval competition despite satisfying the activation threshold.

Several isolated calibrations have been investigated.

Earlier experiments recovered the scale incident and migration evidence but compromised existing associative-ranking behaviour.

The latest population-invariant formulation demonstrated a clearer separation between activation eligibility and bounded retrieval.

The prototype:

- Made the scale incident eligible at the published default activation threshold.
- Preserved the tested associative ordering.
- Failed to recover the incident within the bounded recall results.
- Failed to recover the migration within the bounded recall results.
- Introduced a working-memory regression identified by the full test suite.

The prototype was rejected.

Production scoring remains unchanged.

### 1.1 Latest investigation results

| Measurement | Result |
|---|---|
| Scale incident default-threshold eligibility | Recovered experimentally |
| Scale incident retrieval rank | 247th |
| Scale migration retrieval rank | 242nd |
| Tested associative ordering | Preserved |
| Working-memory compatibility | Failed |
| Population-driven threshold regression | Unresolved in production |
| Out-of-scope population growth control | Passed |
| PostgreSQL parity | Unverified |
| Production calibration | Not accepted |
| M2.1c | Not authorised |

The previously identified smaller incident retrieval failure also remains subject to resolution.

### 1.2 Validation baseline

The unchanged production-scoring baseline completed with:

| Validation | Result |
|---|---:|
| Passed | 1,114 |
| Skipped | 68 |
| Strict expected failures | 6 |
| Ruff | Passed |
| MyPy | Passed |

The six strict expected failures remain release blockers.

The separate CogKura Bench ambiguity remains unresolved.

### 1.3 Architectural conclusion from previous investigations

The investigations increasingly support treating cognitive activation and bounded candidate admission as distinct responsibilities.

A sound activation model should not be distorted solely to recover a memory within an arbitrary retrieval result limit.

The next investigation shall therefore establish activation integrity independently of bounded retrieval success.

### 1.4 References

- `docs/findings/0.20.4-m21b-population-invariance.md`
- `docs/findings/0.20.4-m21b-population-experimental.patch`
- `docs/findings/0.20.4-m21b-calibration.md`
- `docs/findings/0.20.4-m21b-experimental.patch`
- `docs/findings/0.20.4-m21-ranking-characterization.md`
- `scripts/investigate_bounded_cue_sensitivity.py`
- Parent M2.1 design note.
- Previous M2.1b calibration and population-invariance design notes.
- Parent Core 0.20.4 design note.

---

## 2. Objectives

This investigation shall:

- Establish a committed and reproducible investigation baseline.
- Identify all consumers of cognitive activation and related ranking values.
- Characterise the working-memory regression introduced by the rejected prototype.
- Resolve unjustified population-dependent activation independently.
- Establish appropriate cue-dependent activation eligibility.
- Preserve associative retrieval, forgetting, interference and recorded-use behaviour.
- Preserve intended working-memory behaviour.
- Establish whether activation can be accepted independently of bounded ranking.
- Produce an explicit decision regarding M2.1c.

### 2.1 Non-objectives

This investigation shall not attempt to:

- Recover incident and migration evidence within the top ten by further increasing activation influence.
- Introduce another comprehensive ranking calibration.
- Implement supplementary candidate admission.
- Increase retrieval or working-memory limits.
- Lower the default activation threshold.
- Introduce query-coverage-first ranking.
- Reintroduce similarity-based representative selection.
- Introduce a new cognitive memory type.
- Introduce new model dependencies.
- Redesign working-memory selection broadly.
- Implement M3 evidence-aware context selection prematurely.
- Resolve unrelated Bench ambiguity through changes to activation scoring.

Bounded retrieval remains a release requirement but is not a prerequisite for independently accepting the activation component.

---

## 3. Architectural responsibilities

The following responsibilities must remain distinguishable.

| Responsibility | Question answered |
|---|---|
| Hard eligibility | May this memory be considered? |
| Cognitive activation | How accessible is this memory under the current retrieval conditions? |
| Activation eligibility | Is the memory sufficiently accessible to be recalled? |
| Cognitive ranking | How does its accessibility compare with other memories? |
| Bounded candidate admission | Which accessible memories enter the limited retrieval result set? |
| Working-memory selection | Which available memories contribute to the current context? |
| Metamemory | What does the available or delivered evidence support? |

These responsibilities may share internal data and computations.

However, a numerical value suitable for one responsibility must not automatically be assumed suitable for every other responsibility.

### 3.1 Accessibility is not admission

A memory satisfying the activation threshold does not necessarily have to appear within every bounded retrieval result.

Failure to enter a top-ten result set does not, by itself, establish that activation eligibility is incorrect.

### 3.2 Accessibility is not working-memory utility

A highly accessible memory may contribute little to the current working-memory context.

A less accessible but relevant memory may contribute substantially more.

Working-memory selection should retain its intended cognitive responsibilities independently of the activation calculation.

### 3.3 Population invariance

Unrelated memory growth must not independently alter the cue-dependent activation or activation eligibility of an existing memory.

Legitimate changes in relevant associations, interference, context, temporal state or recorded use may continue to influence activation.

### 3.4 Cognitive state integrity

Effective activation calculated for the current retrieval shall remain distinguishable from persistent memory state.

Changing transient accessibility must not introduce unintended memory strengthening, observation revisions or additional learning events.

---

## 4. Investigation strategy

The remaining investigation shall be divided into three independently reviewable work packages.

```text id="k36q8a"
Committed investigation baseline
             |
             v
Activation consumer characterisation
             |
             v
M2.1b-I
Population-invariant activation
             |
             v
M2.1b-II
Cue-dependent eligibility
             |
             v
M2.1b-III
Activation consumer compatibility
             |
             v
Independent activation acceptance
             |
             v
Bounded retrieval decision
       /                 \
   Resolved            Unresolved
      |                    |
      v                    v
 Complete M2.1       Consider M2.1c
```

Consumer characterisation shall begin before production changes are made.

Consumer compatibility shall be checked throughout all three work packages rather than deferred exclusively to M2.1b-III.

---

## 5. Investigation baseline

### 5.1 Repository checkpoint

The current accepted investigation work shall be committed before further experimentation.

The checkpoint should retain:

- Investigation findings.
- Rejected experimental patches.
- Reproduction scripts.
- Independent retrieval controls.
- Population-invariance controls.
- Strict expected-failure regressions.
- Applicable design notes.

Rejected experimental implementations shall remain clearly distinguished from production scoring.

### 5.2 Baseline verification

Following the checkpoint:

1. Record the commit identifier.
2. Confirm that production scoring remains unchanged.
3. Confirm the expected repository state.
4. Reproduce the applicable baseline tests.
5. Record the six strict expected failures and their causes.
6. Confirm that the rejected prototype remains independently reproducible.

The previously reported test counts provide the expected baseline.

Any differences observed following the checkpoint must be explained.

### 5.3 Experimental isolation

Subsequent experimental changes shall remain isolated until their individual acceptance criteria are satisfied.

Where practical, each accepted correction should form an independently reviewable commit.

This is intended to prevent population-invariance changes, eligibility calibration and working-memory changes from becoming an inseparable implementation.

---

## 6. Activation consumer characterisation

### Objective

Establish how activation and related scoring values propagate through Core before introducing further calibration changes.

### 6.1 Consumer inventory

Identify every applicable consumer of:

- Base-level activation.
- Effective activation.
- Contextual activation.
- Associative activation.
- Query relevance.
- IDF-derived contributions.
- Final retrieval ranking scores.

For each consumer, record:

| Property | Required information |
|---|---|
| Source | Where the value originates |
| Meaning | What the value represents |
| Consumer | Which algorithm or component uses it |
| Purpose | Why the consumer requires the value |
| Expected range | Relevant numerical assumptions |
| Ordering assumptions | Whether absolute values or relative ordering matter |
| Threshold assumptions | Whether a fixed boundary is applied |
| State effects | Whether use of the value changes persistent state |

Potential consumers include:

- Activation threshold evaluation.
- Cognitive retrieval ranking.
- Spreading activation.
- Interference and inhibition.
- Working-memory selection.
- Knowledge assessment.
- Forgetting and memory maintenance.
- Usage-related state transitions.

Only actual implementation consumers need to be documented.

### 6.2 Characterise the working-memory regression

Reproduce the working-memory failure introduced by the rejected population-invariant prototype.

Determine whether the failure results from:

- Changed activation values.
- Changed candidate eligibility.
- Changed candidate ordering.
- Changed contextual relevance.
- Changed working-memory selection.
- Changed score ranges or normalisation assumptions.
- Unintended state transitions.
- A consumer relying on a score for a purpose inconsistent with its meaning.

The investigation shall establish the cause rather than assume that score reuse is responsible.

### 6.3 Controlled comparison

Compare working-memory behaviour under:

1. Unchanged production scoring.
2. The rejected population-invariant prototype.
3. Isolated population-invariance changes.
4. Isolated eligibility changes.

Where practical, use controlled candidate sets to separate upstream retrieval effects from downstream working-memory selection effects.

For example:

- Hold the candidate set constant while varying activation values.
- Hold activation values constant while varying candidate membership.
- Hold candidate membership constant while varying ordering.

These experiments should identify whether the failure originates in the activation calculation, candidate competition or working-memory selection.

### 6.4 Existing behavioural contract

Determine what the failing working-memory test is intended to protect.

The test may protect:

- A meaningful cognitive characteristic.
- Context selection correctness.
- Bounded capacity.
- A particular ordering requirement.
- State integrity.
- Another established public behaviour.

Its expected outcome must not be weakened simply because an experimental calibration changes the result.

If the assertion is found to encode incidental implementation behaviour rather than an intended contract, any proposed amendment requires explicit review.

### Exit criteria

- Activation and ranking consumers are documented.
- The working-memory regression is independently reproducible.
- Its underlying cause is understood.
- Existing behavioural contracts are identified.
- No production calibration has been accepted.

---

# 7. M2.1b-I – Population-invariant activation

## 7.1 Objective

Resolve population-dependent activation as an independent Core correctness issue.

This work package shall not attempt to improve bounded retrieval ranking.

## 7.2 Required property

Under controlled retrieval conditions:

```text id="j7kyu2"
A(m, q, M) = A(m, q, M + U)
```

Where:

- `m` is the target memory.
- `q` is the retrieval intent.
- `M` is the original memory population.
- `U` is an additional unrelated memory population.
- `A` is effective activation.

The equality applies within a justified numerical tolerance and assumes that the additional memories do not change legitimate cognitive inputs.

The target's activation eligibility shall also remain equivalent.

```text id="0ms4cw"
Eligible(m, q, M) = Eligible(m, q, M + U)
```

Population invariance does not require the target to retain the same final retrieval rank.

## 7.3 Isolate the IDF contribution

Identify precisely how IDF contributes to:

- Effective activation.
- Activation eligibility.
- Final retrieval ranking.
- Downstream consumers.

Investigate the smallest correction capable of eliminating the unjustified population effect.

Potential approaches include:

- Removing population-relative rarity from activation.
- Replacing it with an existing population-invariant cue contribution.
- Separating statistical relevance from cognitive activation.
- Reusing justified association-dependent information.

These are investigation options rather than prescribed implementations.

The rejected population-invariant prototype may inform this work, but shall not be adopted wholesale.

## 7.4 Preserve existing mechanisms

Prefer existing Core mechanisms where they already provide suitable information.

Do not introduce a new fan-sensitive calculation, persistent association statistic or retrieval index unless demonstrated necessary.

If IDF remains applicable to statistical relevance or final ranking, its purpose and population-dependent effects must be documented.

The same activation defect must not simply be transferred to another consumer under a different score name.

## 7.5 Population controls

Required scenarios include:

| ID | Scenario | Required behaviour |
|---|---|---|
| I01 | Unrelated in-scope population growth | Equivalent target activation |
| I02 | Out-of-scope population growth | No scoped activation effect |
| I03 | Population-driven threshold crossing | No unjustified eligibility transition |
| I04 | Small and large equivalent fixtures | Equivalent target cue contribution |
| I05 | Additional relevant associations | Legitimate cognitive competition preserved |
| I06 | Unrelated rare words | No artificial activation increase |
| I07 | Query padding | No unjustified activation inflation |
| I08 | Repeated cue representations | No unjustified reinforcement |

Tests must control applicable temporal state, recorded use, query inputs, associations and existing cognitive state.

Numerical tolerances shall be established before final acceptance and must not conceal threshold transitions.

## 7.6 Full regression validation

Run the applicable focused tests and complete Core regression suite against the proposed correction.

The correction must not introduce:

- Associative retrieval regressions.
- Working-memory regressions.
- Forgetting regressions.
- Recorded-use regressions.
- Scope isolation failures.
- Persistent state integrity failures.

Existing bounded retrieval expected failures may remain unresolved.

They must be recorded rather than treated as failures of population invariance.

## 7.7 Acceptance criteria

M2.1b-I may be accepted independently when:

- The population-growth activation regression passes.
- The population-driven threshold regression passes.
- The out-of-scope control continues to pass.
- Legitimate associative competition remains meaningful.
- Existing cognitive controls pass.
- No new working-memory regression is introduced.
- No unintended persistent state changes occur.
- The correction and its limitations are documented.

The population-related strict expected failures shall become normal passing regression tests once their underlying causes are resolved.

Incident and migration ranking improvements are not required for acceptance of this work package.

---

# 8. M2.1b-II – Cue-dependent activation eligibility

## 8.1 Objective

Establish appropriate activation eligibility for strongly cued memories while preserving established cognitive accessibility.

This work package shall build on the accepted population-invariance correction.

## 8.2 Reuse successful experimental findings

The rejected population-invariant prototype demonstrated that the scale incident could become eligible at the published default threshold while preserving the tested associative ordering.

Investigate which part of that formulation produced the improvement.

Reuse only contributions that:

- Have a clearly defined cognitive responsibility.
- Remain population-invariant.
- Preserve meaningful associative activation.
- Maintain bounded cue influence.
- Do not introduce the previous working-memory regression.

## 8.3 Eligibility rather than rank

The target outcome is appropriate activation eligibility.

For example, the scale incident may become eligible while remaining ranked 247th.

That outcome is acceptable for this work package if the activation behaviour is otherwise correct.

The unresolved bounded rank shall be retained as evidence for the M2.1c decision.

## 8.4 Establish recoverability expectations

Before selecting the final calibration, establish the intended cognitive behaviour for:

- The scale incident.
- The smaller incident reproduction.
- Migration evidence.
- Independent episodic retrieval.
- Independent semantic retrieval.
- Strongly associated memories.
- Deeply inaccessible memories.

A stored memory is not necessarily expected to be accessible at the default threshold.

The expected eligibility of each fixture must be justified independently of the proposed calibration.

Any change to an existing agreed expectation requires explicit review.

## 8.5 Bounded cue influence

Any refined cue contribution must retain an explicit bound.

The bound shall preserve:

- Established memory accessibility.
- Recency.
- Recorded use.
- Forgetting.
- Interference.
- Associative retrieval.

The bound must not be increased solely to recover the original failing fixtures.

## 8.6 Threshold semantics

Retain the published default activation threshold.

Evaluate:

- The established permissive threshold.
- The published default threshold.
- A more restrictive supported threshold.

The calibration must preserve meaningful differences between these configurations.

Hard eligibility restrictions remain authoritative.

Cue-dependent activation must not override withdrawal, deletion, access restrictions or subject isolation.

## 8.7 Independent controls

| ID | Scenario | Required behaviour |
|---|---|---|
| II01 | Scale incident | Agreed default-threshold eligibility |
| II02 | Smaller incident | Agreed eligibility expectation |
| II03 | Migration evidence | Agreed eligibility expectation |
| II04 | Existing associative-ranking control | Expected ordering preserved |
| II05 | Independent episodic control | Existing behaviour preserved |
| II06 | Independent semantic control | Existing behaviour preserved |
| II07 | Recency | Meaningful accessibility influence |
| II08 | Recorded use | Existing learning behaviour |
| II09 | Subject-only retrieval | Contextual retrieval preserved |
| II10 | Low lexical overlap | Valid associative retrieval preserved |
| II11 | Deeply inaccessible memory | Strong text match does not guarantee eligibility |
| II12 | Unrelated population growth | Activation and eligibility remain invariant |

## 8.8 Parameter selection

Any remaining calibration parameters must have:

- A documented purpose.
- A justified operating range.
- A relationship to existing activation mechanisms.
- Evidence of stable behaviour.
- Independent validation.

The previous unsuccessful sensitivity sweeps shall inform parameter selection.

Do not undertake another unrestricted search for a setting that also forces top-ten ranking success.

## 8.9 Acceptance criteria

M2.1b-II may be accepted independently when:

- Appropriate cue-dependent eligibility is established.
- Population invariance remains intact.
- The default threshold remains unchanged.
- Existing associative controls pass.
- Independent episodic and semantic controls pass.
- Forgetting, recency and recorded-use controls pass.
- Working-memory compatibility is preserved.
- No unintended persistent state changes occur.

Remaining bounded ranking failures shall remain explicit release blockers.

They do not prevent independent acceptance of a correct activation component.

---

# 9. M2.1b-III – Activation consumer compatibility

## 9.1 Objective

Ensure that the accepted activation calculation integrates correctly with all affected Core consumers.

This work package shall consolidate the consumer characterisation and compatibility evidence gathered throughout M2.1b-I and M2.1b-II.

## 9.2 Consumer contracts

For each affected consumer, establish which scoring information it actually requires.

| Consumer | Appropriate responsibility |
|---|---|
| Activation threshold | Determine accessibility eligibility |
| Cognitive ranking | Compare cognitive accessibility |
| Associative retrieval | Represent established associative influence |
| Working-memory selection | Determine useful context within bounded capacity |
| Metamemory | Assess available knowledge and its limitations |
| Forgetting | Maintain established memory accessibility over time |

The implementation need not introduce separate values for every responsibility.

However, shared values must have compatible semantics.

## 9.3 Explicit score separation where necessary

If consumer characterisation demonstrates incompatible use of a shared score, investigate separating the required information.

Potential internal representations may include:

- Established accessibility.
- Effective activation.
- Statistical relevance.
- Cognitive ranking score.
- Working-memory utility.

These names are conceptual.

No new public score type or persistent representation is required by this design.

Separate internal values shall only be introduced where an established consumer requirement justifies them.

## 9.4 Working-memory compatibility

Resolve the regression introduced by the rejected population-invariant prototype.

The resolution shall preserve intended working-memory characteristics, including applicable:

- Bounded capacity.
- Relevant context selection.
- Episodic and semantic interaction.
- Associative support.
- Deterministic behaviour.
- Usage attribution.
- Context budget enforcement.

Preserving intended behaviour does not necessarily require every incidental ranking position to remain identical.

However, existing behavioural assertions must remain authoritative unless an explicit review establishes that an assertion is inappropriate.

## 9.5 Scope boundary with M3

This work package may correct an incompatibility introduced by the activation change.

It shall not implement the broader M3 evidence-aware context selection design.

If the investigation identifies a pre-existing working-memory weakness:

1. Establish that it exists independently of the proposed calibration.
2. Reproduce it against the relevant baseline.
3. Document its relationship to the activation changes.
4. Determine whether it is a legitimate M3 responsibility.
5. Obtain explicit acceptance before deferring it.

A newly introduced regression must not be relabelled as an M3 issue simply to permit M2.1b acceptance.

## 9.6 Downstream integrity

Verify that activation changes do not unintentionally affect:

- Historical evidence.
- Revision reconstruction.
- Provenance.
- Correction and supersession.
- Memory-use accounting.
- Persistent activation state.
- Metamemory assessment semantics.
- Subject isolation.

## 9.7 Acceptance criteria

M2.1b-III is complete when:

- The working-memory regression is understood and resolved.
- Activation consumer responsibilities are documented.
- Any necessary internal score separation is justified.
- All applicable cognitive and working-memory controls pass.
- No additional regression has been introduced.
- The complete activation implementation is suitable for independent acceptance.

---

## 10. Regression management

### 10.1 Existing expected failures

Maintain an explicit inventory of the six strict expected failures present at the committed baseline.

For each failure, record:

- Test identifier.
- Reproduced behaviour.
- Expected behaviour.
- Responsible work package.
- Current disposition.
- Whether it blocks activation acceptance, bounded retrieval acceptance or final release.

### 10.2 Expected-failure conversion

Convert strict expected failures to normal passing regression tests only when the underlying defect is resolved.

Do not:

- Remove failing assertions.
- Relax retrieval limits.
- Weaken threshold requirements.
- Change fixture data solely to produce passing results.
- Reclassify a newly introduced regression as an existing limitation.

### 10.3 Independent acceptance

Activation acceptance may proceed while bounded retrieval failures remain, provided those failures have been conclusively attributed to competition among appropriately eligible memories.

Unresolved activation, population-invariance or working-memory failures prevent activation acceptance.

All remaining relevant expected failures continue to block completion of M2.1 and release of Core 0.20.4.

### 10.4 Skipped tests

Review the 68 skipped tests for relevance to the proposed changes.

Applicable tests must be executed where possible.

Inapplicable tests may remain skipped with documented justification.

---

## 11. Backend and performance validation

### 11.1 Backend parity

Validate the accepted activation implementation against both:

- SQLite.
- PostgreSQL.

Equivalent fixtures and controlled state shall produce equivalent observable behaviour for:

- Population-invariant activation.
- Activation eligibility.
- Cognitive ranking.
- Associative retrieval.
- Working-memory selection.
- Scope isolation.
- Intended cognitive state transitions.

Backend-specific numerical tolerances shall be documented and justified.

PostgreSQL parity remains unverified at the current baseline and must not be inferred from SQLite results.

### 11.2 Performance

Measure against the committed production-scoring baseline and the applicable published Core 0.20.3 baseline.

Required measurements include:

| Metric | Purpose |
|---|---|
| Activation calculation latency | Identify calibration overhead |
| Retrieval latency | Protect cognitive retrieval performance |
| Context preparation latency | Identify downstream effects |
| Median and p95 latency | Identify typical and tail behaviour |
| Evaluated memory count | Detect uncontrolled processing |
| Database reads and writes | Detect additional persistence overhead |
| Peak memory consumption | Detect memory growth |
| Revision-history growth | Detect unintended mutations |

Retain the established 12,500-observation fixture.

Existing Core performance gates remain authoritative.

### 11.3 Per-timed-run state verification

Every accepted timed run shall be followed by the required state verification.

Verification shall cover:

- Intended access and usage transitions.
- Established memory strength.
- Observation integrity.
- Historical and revision integrity.
- Provenance.
- Forgetting and interference state.
- Scope isolation.
- Unexpected record creation.
- Unexpected persistent mutations.
- Duplicate cognitive state transitions.

Independent snapshot-based integrity runs remain supplementary and shall not replace verification following each timed run.

---

## 12. Independent activation acceptance gate

The activation implementation may be accepted before bounded retrieval is resolved when all of the following conditions hold.

| Gate | Required outcome |
|---|---|
| Population invariance | Pass |
| Population-driven threshold control | Pass |
| Out-of-scope growth control | Pass |
| Appropriate cue-dependent eligibility | Pass |
| Existing associative-ranking control | Pass |
| Independent episodic and semantic controls | Pass |
| Activation preservation | Pass |
| Forgetting and interference | Pass |
| Working-memory compatibility | Pass |
| Scope and lifecycle integrity | Pass |
| Persistent state integrity | Pass |
| Applicable full-suite validation | Pass without new regressions |
| SQLite and PostgreSQL parity | Pass |
| Existing performance gates | Pass |
| Per-timed-run state verification | Pass |

The incident and migration retrieval ranks shall be measured and documented but need not satisfy the final top-ten requirement at this gate.

Any remaining rank failures must be shown to arise from bounded competition rather than unresolved activation eligibility.

---

## 13. M2.1c authorisation decision

Following independent activation acceptance, evaluate the remaining bounded retrieval failures.

### Outcome A – Activation and bounded retrieval resolved

The accepted activation implementation also satisfies the existing bounded recall requirements.

**Decision:**

- Accept M2.1b.
- Skip M2.1c.
- Complete the remaining M2.1 validation.

### Outcome B – Activation accepted, bounded retrieval unresolved

The activation implementation satisfies all independent acceptance requirements.

However, appropriately eligible incident or migration evidence remains outside the bounded retrieval results.

**Decision:**

- Accept M2.1b.
- Explicitly authorise M2.1c.
- Retain the unresolved bounded retrieval regressions.
- Develop bounded cue-directed candidate admission against the accepted activation model.

M2.1c shall operate over appropriately eligible memories.

It shall not introduce a bypass around activation thresholds.

### Outcome C – Activation eligibility remains unresolved

Population invariance is resolved, but appropriate eligibility cannot be achieved without compromising established cognitive behaviour.

**Decision:**

- Do not accept the complete calibration.
- Retain any independently accepted population-invariance correction.
- Initiate an explicit activation architecture review.
- Do not authorise M2.1c.

### Outcome D – Activation integrity remains unresolved

Population dependence, consumer incompatibility, cognitive regressions or state integrity failures remain.

**Decision:**

- Reject the unresolved experimental changes.
- Retain only independently accepted corrections, where applicable.
- Retain the relevant expected failures.
- Maintain the release blocker.
- Do not authorise M2.1c.

### 13.1 Stopping condition

If the three work packages cannot produce an independently acceptable activation implementation, do not initiate another unrestricted calibration sweep.

Escalate the issue to an explicit architectural review.

That review must consider whether the current activation representation, its consumers or its underlying responsibilities require a more substantial redesign.

---

## 14. Existing limits and release requirements

The established limits remain unchanged.

| Boundary | Limit |
|---|---:|
| Bounded recall evaluation | 10 |
| Default preparation candidate pool | 50 |
| Working-memory capacity | 8 |

Independent activation acceptance does not waive these requirements.

M2.1 remains incomplete until:

- The smaller incident retrieval regression is resolved.
- Scale incident evidence appears within the required top-ten results.
- Scale migration evidence appears within the required top-ten results.
- Historical retrieval remains successful.
- Safe collapse remains intact.
- Competing-evidence protections remain intact.
- All applicable retrieval regressions pass.
- Backend and performance requirements are satisfied.

M3 shall not proceed until M2.1 has been accepted.

---

## 15. CogKura Bench ambiguity

The outstanding CogKura Bench ambiguity remains an independent release blocker.

Its expected behaviour must be established independently of the activation implementation.

Any benchmark fixture or evaluation correction must:

- Have a documented justification.
- Apply consistently to relevant comparison baselines.
- Preserve the intended benchmark purpose.
- Avoid weakening expectations solely to accommodate Core behaviour.

Acceptance of M2.1b does not establish resolution of the Bench ambiguity.

---

## 16. Additional invariants

The existing Core 0.20.4 and M2.1 invariants I1–I30 remain applicable.

This refinement introduces the following additional invariants.

**I31 – Activation consumer integrity**

Consumers of activation-related values must use them consistently with their established meaning and numerical assumptions.

**I32 – Eligibility stability**

Unrelated memory population growth must not independently alter activation eligibility.

**I33 – Working-memory compatibility**

A correction to cognitive activation must preserve intended working-memory behaviour or explicitly resolve any resulting incompatibility.

**I34 – Independent activation acceptance**

Activation correctness must be assessable independently of bounded retrieval success.

**I35 – Regression attribution**

A failure may only be deferred to another milestone when its underlying cause and architectural responsibility have been established.

---

## 17. Completion evidence

The final investigation note shall record:

- Baseline commit identifier.
- Inventory of the original strict expected failures.
- Activation consumer inventory.
- Root cause of the working-memory regression.
- Population-invariance correction.
- Cue-dependent eligibility correction.
- Any necessary consumer compatibility changes.
- Numerical assumptions and tolerances.
- Cognitive rationale.
- Accepted and rejected experiments.
- Independent control results.
- Full regression results.
- Backend parity results.
- Performance measurements.
- Per-timed-run state verification.
- Remaining bounded retrieval failures.
- Explicit M2.1c authorisation decision.
- Remaining release blockers.

Investigation artefacts should remain sufficient for reproducibility without retaining unnecessary transient evaluation outputs.

---

## 18. Definition of done

This investigation is complete when:

- The committed baseline is reproducible.
- Activation consumer responsibilities are understood.
- Population-dependent activation is resolved.
- Population-driven threshold changes are resolved.
- Appropriate cue-dependent eligibility is established.
- Associative retrieval remains effective.
- Established accessibility and forgetting remain meaningful.
- The working-memory regression is resolved.
- Applicable full-suite validation passes without new regressions.
- Backend parity is demonstrated.
- Performance gates are satisfied.
- Required state verification is complete.
- An explicit activation acceptance decision is recorded.
- An explicit decision regarding M2.1c is recorded.

Failure to achieve these outcomes shall result in architectural review rather than another unrestricted calibration investigation.

---

## 19. Architectural conclusion

CogKura's cognitive activation model should describe the accessibility of knowledge under the current retrieval conditions.

It should not be distorted to compensate for the limitations of bounded candidate selection.

Similarly, working-memory preparation should use activation appropriately without assuming that accessibility alone determines contextual utility.

The responsibilities are complementary but distinct.

- Activation establishes accessibility.
- Eligibility establishes whether recall is possible.
- Bounded admission determines which accessible memories are considered.
- Working memory determines which evidence contributes to context.
- Metamemory establishes what the evidence supports.

The purpose of this investigation is to establish a correct and independently verifiable activation foundation.

Once that foundation is accepted, any remaining bounded retrieval weakness can be addressed within its appropriate architectural layer.