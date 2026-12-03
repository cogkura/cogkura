# CogKura Core 0.20.4 – M2.1-AR: Cognitive Activation and Retrieval Architecture Review

**Status:** Proposed  
**Target:** Core 0.20.4  
**Parent milestone:** M2.1 – Cue-Dependent Retrieval and Bounded Candidate Competition  
**Classification:** Cognitive architecture review  
**Current decision:** Outcome D – activation integrity remains unresolved  
**Dependency:** Committed M2.1b consumer integrity investigation  
**Blocks:** Further M2.1b calibration, M2.1c authorisation, M2.1 completion and M3

---

## 1. Background

The conservative memory collapse changes introduced during Core 0.20.4 exposed weaknesses in cognitive retrieval under bounded competition.

Subsequent investigations identified several related but distinct architectural problems:

- Directly relevant memories can fall below the activation threshold.
- Eligible relevant memories can be crowded out by highly accessible but weakly relevant memories.
- Increasing direct cue activation can compromise associative retrieval.
- Population-dependent cue weighting can change activation without a relevant change in memory state.
- Changes in activation eligibility can introduce downstream working-memory regressions.
- Unrelated memory population growth can reverse the relative ranking of unchanged eligible memories.

Multiple isolated calibration experiments have been undertaken without establishing an acceptable production resolution.

The most recent investigation reached the stopping condition established by the previous design note.

No production scoring change was accepted.

M2.1c remains unauthorised.

### 1.1 Latest investigation findings

The rejected population-invariant prototype admitted a browsing episode across the unchanged activation threshold.

The newly eligible episode subsequently displaced the expected colour collection in working memory.

Further experiments established:

| Experimental change | Result |
|---|---|
| Population-invariant cue calibration | Improved incident eligibility but introduced a working-memory regression |
| Remove IDF from activation and ranking | Avoided the working-memory regression but introduced two retrieval regressions |
| Remove IDF from activation only | Existing full suite passed, but population-dependent relative ranking remained |
| Retain existing production scoring | Existing behaviour preserved, with seven known expected failures |

The population-dependent ranking reversal was established as a pre-existing defect and recorded as a seventh strict expected failure.

### 1.2 Repository and validation baseline

The previous investigation baseline was committed as `79d2c06`.

The subsequent consumer integrity investigation has also been committed.

The current production-scoring baseline completed with:

| Validation | Result |
|---|---:|
| Passing tests | 1,114 |
| Skipped tests | 68 |
| Strict expected failures | 7 |
| Ruff | Passed |
| Formatting | Passed |
| MyPy | Passed |
| PostgreSQL parity | Unverified |
| Production scoring | Unchanged |
| Bench ambiguity | Unresolved |

The current investigation commit identifier shall be recorded at the commencement of this review.

### 1.3 Reason for architecture review

The investigations have repeatedly attempted to resolve activation eligibility, cognitive ranking and bounded retrieval through calibration of interacting scoring contributions.

The accumulated evidence suggests that the responsibilities of these contributions require architectural clarification before further numerical calibration.

The review shall establish:

- What each scoring contribution represents.
- Which cognitive responsibility it serves.
- Which inputs may legitimately influence it.
- How it should interact with other contributions.
- Which behavioural properties must remain invariant.

The objective is not another parameter sweep.

### 1.4 References

- `docs/findings/0.20.4-m21bi-consumer-integrity.md`
- `scripts/probe_activation_consumer.py`
- `docs/findings/0.20.4-m21b-population-invariance.md`
- `docs/findings/0.20.4-m21b-population-experimental.patch`
- `docs/findings/0.20.4-m21b-calibration.md`
- `docs/findings/0.20.4-m21b-experimental.patch`
- `docs/findings/0.20.4-m21-ranking-characterization.md`
- `scripts/investigate_bounded_cue_sensitivity.py`
- Previous M2.1 and M2.1b design notes.
- Parent Core 0.20.4 design note.

---

## 2. Objectives

The architecture review shall:

- Establish explicit mathematical and behavioural contracts for retrieval scoring.
- Determine the appropriate role of statistical relevance within CogKura.
- Identify the useful behaviour currently provided by IDF.
- Formalise activation, eligibility and relative-order invariance.
- Establish the distinction between direct cue alignment and associative activation.
- Establish the distinction between accessibility and working-memory utility.
- Resolve the architectural interpretation of the browsing episode regression.
- Evaluate defensible population-invariant scoring formulations.
- Determine whether independently correct partial changes can be accepted.
- Produce an explicit architecture decision and bounded implementation scope.

### 2.1 Non-objectives

The review shall not undertake:

- Another unrestricted calibration sweep.
- A general redesign of CogKura's cognitive architecture.
- Replacement of ACT-R-inspired activation.
- Replacement of spreading activation or encoding specificity.
- A new persistent knowledge representation.
- New embedding or language model dependencies.
- Query-coverage-first retrieval.
- Unconditional lexical retrieval.
- Larger default retrieval or working-memory limits.
- A lower default activation threshold.
- Similarity-based suppression of distinct evidence.
- M2.1c implementation before explicit authorisation.
- M3 implementation before M2.1 completion.

Experimental implementations may be used to establish architectural feasibility but shall not automatically become production changes.

---

## 3. Architectural foundations

### 3.1 Preserve the cognitive architecture

The existing cognitive mechanisms remain central to CogKura.

| Mechanism | Responsibility |
|---|---|
| Base-level activation | Established memory accessibility |
| Encoding specificity | Alignment between retrieval and encoding circumstances |
| Context reinstatement | Recovery of relevant encoding context |
| Spreading activation | Accessibility through meaningful associations |
| Interference | Competition between memories |
| Retrieval-induced inhibition | Established inhibitory effects |
| Forgetting | Reduction in accessibility |
| Reconsolidation | Incorporation of updated knowledge |
| Working memory | Bounded availability of useful knowledge |
| Metamemory | Assessment of knowledge and its limitations |

The review shall investigate how retrieval scoring interacts with these mechanisms.

It shall not assume that the underlying cognitive mechanisms are themselves defective merely because the current scoring composition produces undesirable outcomes.

### 3.2 Distinguish accessibility from utility

A memory may be cognitively accessible without being particularly useful for the current retrieval intent.

Conversely, a memory may appear highly relevant to a query while remaining inaccessible under the established cognitive constraints.

These properties must remain distinguishable.

### 3.3 Statistical relevance is not cognitive accessibility

Statistical relevance measures can provide useful information about textual alignment and distinctiveness.

However, statistical rarity must not automatically determine cognitive accessibility.

A change in the size of an unrelated document or memory population does not, by itself, establish a change in the strength of a particular memory.

### 3.4 Accessibility is not bounded admission

Activation establishes the accessibility of a memory.

Activation eligibility determines whether the memory can participate in retrieval under the current conditions.

Bounded admission determines which eligible memories enter a finite result set.

A memory outside the top ten is not necessarily incorrectly activated.

### 3.5 Accessibility is not factual correctness

Neither activation, statistical relevance nor contextual utility establishes the factual correctness of a memory.

The conservative collapse, correction, supersession and evidence integrity requirements established during Core 0.20.4 remain authoritative.

---

## 4. Proposed logical architecture

The architecture review shall consider the following separation of responsibilities.

```text id="q4pz8m"
Long-term memory
       |
       v
Existing hard eligibility constraints
       |
       v
Established memory accessibility
       +
Contextual and associative activation
       |
       v
Effective cognitive activation
       |
       v
Activation threshold
       |
       v
Activation-eligible memories
       |
       v
Retrieval utility and bounded competition
       |
       v
Safe relationship handling
       |
       v
Bounded retrieval results
       |
       v
Working-memory selection
       |
       v
Metamemory and delivered evidence
```

This diagram represents conceptual responsibilities.

It does not prescribe new modules, multiple retrieval passes or a specific physical ordering of existing functions.

The review shall establish how these responsibilities map to the current implementation.

---

# 5. Architecture review work packages

## AR1 – Mathematical scoring contracts

### Objective

Establish the meaning, responsibility and permitted inputs of each retrieval scoring contribution.

### 5.1 Established accessibility

A conceptual representation is:

```text id="c9js2w"
B(m, t)
```

Where:

- `m` represents the memory.
- `t` represents the applicable evaluation time.

Established accessibility may depend on:

- Memory age.
- Recency.
- Frequency.
- Recorded use.
- Established memory strength.
- Existing decay mechanisms.

Unrelated population growth must not independently change established accessibility.

### 5.2 Contextual and associative activation

A conceptual representation is:

```text id="v7nk2x"
C(m, q, s)
```

Where:

- `m` represents the memory.
- `q` represents the retrieval intent.
- `s` represents relevant cognitive and contextual state.

This contribution may incorporate:

- Encoding specificity.
- Context reinstatement.
- Meaningful retrieval cues.
- Established associations.
- Applicable spreading activation.

Its influence shall remain consistent with existing cognitive semantics and explicitly bounded where required.

### 5.3 Effective activation

A conceptual representation is:

```text id="p6md4z"
A_effective(m, q, s, t) = B(m, t) + C(m, q, s) + O
```

Where `O` represents other existing applicable cognitive contributions.

This is an architectural model, not a prescribed replacement equation.

The actual implementation may combine these contributions differently.

The review shall establish which existing components contribute to effective activation and whether any contributions are duplicated or serve incompatible responsibilities.

### 5.4 Activation eligibility

Conceptually:

```text id="f8jb3n"
Eligible(m, q) =
    HardEligibility(m, q)
    AND
    EffectiveActivation(m, q) satisfies threshold
```

Hard eligibility constraints remain authoritative.

These include applicable:

- Subject and tenant isolation.
- Access restrictions.
- Withdrawal and deletion.
- Lifecycle restrictions.
- Temporal applicability.

The existing activation threshold and its boundary semantics shall remain unchanged unless a separate architectural decision explicitly authorises a change.

### 5.5 Retrieval utility

Retrieval utility represents the contribution a memory may make towards satisfying the retrieval intent.

Conceptually:

```text id="r3kx7v"
R(m, q) = F(
    effective_activation,
    direct_cue_alignment,
    associative_relevance,
    contextual_relevance
)
```

The review shall determine:

- Which inputs are appropriate.
- Whether their contributions are independent.
- Whether effective activation should be included directly.
- Whether direct alignment and associative relevance require distinct treatment.
- Whether the existing ranking score already provides an appropriate representation.

Retrieval utility shall not automatically feed back into activation eligibility merely because a memory appears useful.

### 5.6 Working-memory utility

Working-memory selection may depend on the contribution of a memory relative to other selected memories and the available context budget.

Conceptually:

```text id="m5qx2p"
W(m, q, selected_context, budget)
```

The review must distinguish individual retrieval ranking from contextual utility that legitimately depends on the selected evidence set.

The broader M3 evidence-aware selection implementation remains outside the scope of this review.

### 5.7 Consumer contract

For every relevant scoring value, document:

| Property | Required definition |
|---|---|
| Meaning | What the value represents |
| Responsibility | Which architectural decision it supports |
| Inputs | Which information may legitimately influence it |
| Range | Expected numerical characteristics |
| Bounds | Applicable limits on influence |
| Population dependence | Whether and why population changes may affect it |
| Consumers | Which components use the value |
| State effects | Whether its use can modify persistent cognitive state |

### AR1 exit criteria

- Existing scoring responsibilities are documented.
- The architectural distinction between activation, relevance and utility is established.
- Incompatible or ambiguous score uses are identified.
- No unnecessary new score representation has been mandated.

---

## AR2 – IDF dependency and contribution analysis

### Objective

Establish the useful behaviour currently provided by IDF and determine whether that behaviour can be preserved without unjustified population dependence.

### 5.8 Existing IDF behaviour

A conventional IDF formulation is:

```text id="y2wp8h"
IDF(c) = ln(N / df(c))
```

Where:

- `c` represents a cue.
- `N` represents the relevant population size.
- `df(c)` represents the number of population members containing the cue.

The exact production Core implementation must be documented rather than assumed to follow this simplified equation.

### 5.9 Identify current responsibilities

Determine whether IDF contributes to:

- Common-term suppression.
- Direct cue discrimination.
- Contextual alignment.
- Activation eligibility.
- Cognitive ranking.
- Associative competition.
- Working-memory selection.
- Other scoring or assessment mechanisms.

Trace direct and indirect consumers.

### 5.10 Characterise the two retrieval regressions

Reproduce the two retrieval failures introduced by removing IDF from both activation and ranking.

For each failure, establish:

- The retrieval intent.
- The expected evidence.
- The competing memories.
- The expected ordering or selection.
- The contribution IDF previously provided.
- Why removing IDF changes the result.
- Whether the existing expected behaviour is cognitively justified.

The review shall not assume that these failures necessarily establish a requirement to retain IDF.

They establish a requirement to understand what useful behaviour is lost.

### 5.11 Controlled ablations

Retain comparisons between:

1. Existing production scoring.
2. IDF removed from activation only.
3. IDF removed from ranking only.
4. IDF removed from both.
5. Any narrowly scoped replacement formulation.

For each comparison, measure:

- Effective activation.
- Activation eligibility.
- Direct relevance.
- Associative contributions.
- Relative ranking.
- Working-memory selection.

Control memory state and evaluation time throughout.

### 5.12 Independent partial correction

Evaluate whether removing IDF from activation alone constitutes an independently acceptable correction.

Acceptance requires more than passing the previously existing full suite.

The correction must also:

- Resolve the activation-specific population-growth defect.
- Resolve the population-driven threshold defect.
- Preserve existing cognitive and working-memory behaviour.
- Introduce no additional regressions.
- Satisfy applicable backend and state integrity requirements.

The unresolved ranking inversion may remain a separately documented release blocker if it is demonstrably independent of the accepted activation correction.

### AR2 exit criteria

- IDF's actual responsibilities are understood.
- The two retrieval regressions are explained.
- Useful cue-discrimination behaviour is identified.
- The potential activation-only correction has an explicit disposition.
- No IDF replacement has been accepted solely because it removes population dependence.

---

## AR3 – Population invariance contracts

### Objective

Formalise the required stability of activation, eligibility and relative ranking under unrelated memory population growth.

### 5.13 Define unrelated growth

An additional memory population is considered unrelated for a particular controlled retrieval when it does not change:

- The target memory's content.
- Its recorded use.
- Its temporal state.
- Relevant retrieval cues.
- Meaningful associations.
- Encoding context.
- Applicable interference.
- Other legitimate cognitive inputs.

Unrelatedness is a controlled fixture property.

It does not imply that Core must possess a general-purpose semantic classifier capable of determining whether arbitrary new memories are unrelated.

### 5.14 Activation invariance

For an existing memory population `M` and an additional unrelated population `U`:

```text id="g8nm4q"
A(m, q, M) = A(m, q, M + U)
```

The equality applies within an explicitly justified numerical tolerance.

Unrelated population growth must not independently increase or decrease effective activation.

### 5.15 Eligibility invariance

```text id="k3vf9p"
Eligible(m, q, M) = Eligible(m, q, M + U)
```

Numerical tolerances must not conceal changes in activation eligibility.

A target must not cross the activation threshold solely because unrelated memories have been added.

### 5.16 Relative-order invariance

For two unchanged eligible memories, `a` and `b`:

```text id="w6qt2j"
order(a, b, q, M) =
order(a, b, q, M + U)
```

Where `order` represents the relative ordering established by the applicable individual retrieval ranking.

This property does not require identical absolute rank.

New memories may legitimately compete for bounded retrieval capacity.

It also does not prohibit changes in context-dependent selection where the selected evidence set changes.

The requirement is that unrelated population growth alone must not reverse the individual ordering of otherwise unchanged eligible memories.

Established deterministic tie-breaking semantics shall be preserved.

### 5.17 Legitimate changes in competition

The review shall distinguish the following conditions.

| Population change | Permitted effect |
|---|---|
| Add unrelated memories | No independent activation, eligibility or relative-order change |
| Add out-of-scope memories | No scoped retrieval effect |
| Add relevant cue associations | Cognitive competition may change |
| Add genuinely relevant competing memories | Absolute rank and bounded admission may change |
| Change recorded use | Existing learning and activation mechanisms apply |
| Change evaluation time | Existing decay and forgetting apply |
| Change selected context | Context-dependent working-memory utility may change |

### 5.18 Population controls

Retain and extend the existing controls for:

- Activation changes under unrelated growth.
- Population-driven threshold crossing.
- Relative ranking reversal.
- Out-of-scope growth.
- Equivalent target memories in different-sized fixtures.
- Legitimate increases in relevant associations.
- Unrelated growth with fixed cue frequency.
- Multiple unchanged candidate pairs with different cue distributions.

### AR3 exit criteria

- All three population invariance contracts are explicitly defined.
- Legitimate cognitive competition is distinguished from unrelated population effects.
- The seventh strict expected failure is covered by the architectural contract.
- Numerical and ordering tolerances are established before implementation acceptance.

---

## AR4 – Working-memory and accessibility contract

### Objective

Determine whether the browsing episode regression represents incorrect activation eligibility, incorrect working-memory selection or an interaction between the two.

### 5.19 Reproduce the observed sequence

The previous investigation established:

```text id="x9bm4s"
Browsing episode below activation threshold
                  |
                  v
Experimental cue calibration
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

The sequence is established.

The architectural interpretation remains unresolved.

### 5.20 Interpretation A – Incorrect activation

The browsing episode should not have become eligible.

Under this interpretation, the experimental cue contribution assigns excessive accessibility to the episode.

The required correction belongs primarily to activation.

### 5.21 Interpretation B – Incorrect selection

The browsing episode legitimately becomes accessible.

However, the colour collection contributes more useful knowledge to the working-memory context.

Under this interpretation, accessibility is not the defect. Selection fails to distinguish accessible knowledge from useful knowledge.

### 5.22 Interpretation C – Interaction failure

The activation change and working-memory selection are individually reasonable under their existing assumptions but incompatible when composed.

The required correction may involve clarifying score semantics or consumer responsibilities.

### 5.23 Establish intended behaviour

Before evaluating a replacement scoring formulation, determine:

- Whether the browsing episode should be accessible.
- Whether the colour collection should retain working-memory priority.
- Which retrieval cues support each outcome.
- Which cognitive mechanisms justify the expected behaviour.
- Whether the existing test protects accessibility, contextual selection or both.

Use the existing working-memory probe and controlled candidate experiments.

The interpretation must be established independently of which proposed scoring formulation passes the test.

### 5.24 Scope boundary

If the existing working-memory implementation cannot preserve the intended behaviour after an otherwise correct activation change, the review shall determine whether:

- A narrowly scoped consumer compatibility correction is sufficient.
- A broader working-memory design change is necessary.
- The issue is an independently reproducible pre-existing weakness belonging to M3.

A new regression must not be deferred merely to permit activation acceptance.

Any change to the existing milestone ordering or scope requires explicit architectural approval.

### AR4 exit criteria

- The browsing episode's intended eligibility is established.
- The colour collection's intended working-memory behaviour is established.
- The failure is attributed to activation, selection or their interaction.
- Existing test expectations are preserved unless explicitly reviewed.
- Any required implementation scope is documented.

---

## AR5 – Population-invariant cue formulations

### Objective

Evaluate alternatives capable of preserving useful cue discrimination without introducing unjustified population dependence or cognitive regressions.

### 5.25 Candidate approach A – Existing cognitive mechanisms

Determine whether existing encoding specificity, contextual alignment, spreading activation or interference mechanisms already provide sufficient cue discrimination.

Where existing mechanisms are sufficient, prefer refinement or reuse over additional scoring contributions.

### 5.26 Candidate approach B – Query-defined cue weighting

Investigate whether cue influence can be derived from the retrieval intent and existing contextual evidence rather than collection-relative frequency.

The contribution must remain bounded and protect:

- Subject-only retrieval.
- Associative recall.
- Rare-word controls.
- Query-padding controls.
- Repeated-cue controls.

A fixed query-defined weighting policy must not reduce retrieval to unqualified lexical overlap.

### 5.27 Candidate approach C – Association-dependent weighting

Investigate whether meaningful competing associations can provide the useful discrimination currently obtained through IDF.

Unlike collection-relative rarity, an association-dependent contribution should change only when applicable associations change.

A possible experimental formulation is:

```text id="n4rk7c"
W(c) = 1 / (1 + lambda * ln(1 + f(c)))
```

Where:

- `c` represents an established retrieval cue.
- `f(c)` represents the number of applicable competing associations.
- `lambda` controls sensitivity to competition.

This is an illustrative bounded function inspired by associative competition.

It is not a prescribed ACT-R equation or production implementation.

### 5.28 Association semantics

Before accepting an association-dependent formulation, establish:

- What constitutes a meaningful cue.
- What constitutes an applicable association.
- Which retrieval scope determines association counts.
- How equivalent representations affect those counts.
- How distinct and contradictory memories participate in competition.
- How corrections, withdrawal and temporal applicability affect counts.
- Whether existing spreading activation or interference already accounts for the same effect.

Textual occurrence frequency is not automatically equivalent to cognitive association strength.

### 5.29 Candidate approach D – Separate relevance and activation

Investigate whether the necessary discrimination can be retained exclusively within retrieval utility while effective activation remains population-invariant.

Any retained population-dependent ranking component must still satisfy the relative-order invariance contract.

Moving IDF from activation into ranking is not, by itself, a complete solution.

### 5.30 Candidate approach E – Composition of existing mechanisms

Where justified, investigate a minimal combination of existing mechanisms and a population-invariant cue contribution.

Each retained component must have a distinct responsibility.

The composition shall not accumulate multiple unrestricted contributions from the same underlying cue.

### 5.31 Candidate selection

Evaluate the minimum number of formulations necessary to establish the architectural decision.

The review shall:

- Establish candidate formulations before final validation.
- Document the rationale for each.
- Identify the mathematical properties each is intended to satisfy.
- Reject unnecessary contributions.
- Avoid expanding the number of tunable parameters without demonstrated need.

The fan-inspired formulation is an option, not a predetermined outcome.

### AR5 exit criteria

- Candidate formulations have explicit mathematical and cognitive rationales.
- Population invariance can be evaluated independently.
- Useful IDF behaviour is preserved or replaced.
- Associative and working-memory contracts are addressed.
- No candidate has been selected merely because it recovers the original scale fixture.

---

## AR6 – Mathematical feasibility and independent validation

### Objective

Establish whether the candidate architecture can satisfy the complete set of activation and retrieval constraints without relying on unrestricted empirical parameter tuning.

### 5.32 Express behavioural requirements as constraints

The review shall represent applicable control expectations as explicit mathematical or behavioural relationships.

Examples include:

| Control | Required relationship |
|---|---|
| Appropriately recoverable incident | Effective activation satisfies threshold |
| Deeply inaccessible memory | Effective activation remains below threshold |
| Associative ordering | Expected relative ordering preserved |
| Population invariance | Effective activation remains equivalent |
| Eligibility invariance | Threshold outcome remains equivalent |
| Relative-order invariance | Existing candidate ordering remains equivalent |
| Recency | Established accessibility remains influential |
| Recorded use | Existing learning remains influential |
| Browsing episode | Agreed accessibility and working-memory contract satisfied |

The exact relationships must be derived from established fixture expectations rather than invented to accommodate a particular formulation.

### 5.33 Eligibility constraints

For an appropriately recoverable memory:

```text id="r8mh2v"
A_effective(target) >= threshold
```

For a memory that should remain inaccessible:

```text id="t6px3n"
A_effective(control) < threshold
```

These inequalities are illustrative and must reflect the actual Core threshold boundary semantics.

The intended eligibility of each fixture must be established before final parameter selection.

### 5.34 Ordering constraints

For a control in which memory `a` is expected to rank ahead of memory `b`:

```text id="v3nk8q"
R(a, q) > R(b, q)
```

Where the intended contract allows equality, established deterministic tie-breaking shall apply.

The review must distinguish:

- Cognitive accessibility ordering.
- Final individual retrieval ordering.
- Set-dependent working-memory selection.

An ordering constraint must apply to the appropriate architectural quantity.

### 5.35 Population constraints

Candidate formulations shall be evaluated against the AR3 invariance contracts.

Where mathematical invariance can be established directly from the formulation, document that property.

Where it depends on implementation behaviour or association semantics, validate it through controlled fixtures.

### 5.36 Parameter feasibility

Where candidate formulations contain calibration parameters:

1. Establish justified parameter bounds.
2. Identify the constraints imposed by each control.
3. Determine whether the constraints admit a common operating region where analytically or computationally practical.
4. Validate representative settings within that region.
5. Reject fragile or unjustified parameter selections.

For a simple additive formulation, the constraints may yield lower and upper bounds on a permitted cue contribution.

More complex formulations may require controlled numerical evaluation.

The review does not require a formal mathematical proof for every implementation.

However, it must establish more than the observation that a particular parameter combination passes the known fixtures.

### 5.37 Separate activation feasibility from bounded recall feasibility

The following must be independently assessable:

**Activation feasibility**

Can the formulation satisfy eligibility, population invariance and cognitive preservation?

**Ranking feasibility**

Can eligible memories be ordered without unjustified population effects or cognitive regressions?

**Bounded retrieval feasibility**

Can the resulting candidate competition recover the required evidence within the existing recall limits?

A failure of bounded retrieval does not automatically establish failure of activation feasibility.

A failure of ranking invariance cannot be deferred to bounded admission merely because activation is correct.

### 5.38 Independent validation

The final candidate formulation shall be validated against fixtures not used to select its parameters.

Include representative differences in:

- Episodic and semantic memory.
- Query terminology.
- Temporal distributions.
- Recency and frequency.
- Association density.
- Memory population size.
- Retrieval specificity.
- Threshold configuration.
- Working-memory competition.

Where existing controls have already informed candidate selection, they shall not be described as independent holdout evidence.

### 5.39 Investigation boundary

The review shall document a predefined investigation scope and stopping condition before further experimental calibration.

If no candidate formulation satisfies the required constraints within that scope:

- Record which constraints remain incompatible under the tested formulations.
- Identify the architectural responsibility preventing resolution.
- Reject the unresolved formulation.
- Produce an explicit design decision.

Do not begin another unrestricted parameter sweep.

Failure to identify a satisfactory tested formulation must not be described as proof that no satisfactory formulation exists.

### AR6 exit criteria

- Required behavioural constraints are explicitly documented.
- Candidate formulations have been evaluated against those constraints.
- Activation, ranking and bounded recall feasibility are independently understood.
- Independent validation results are available.
- Remaining incompatibilities are attributed to specific architectural responsibilities.

---

## AR7 – Architecture decision and implementation authorisation

### Objective

Select a justified architectural resolution and establish the scope of subsequent implementation.

### 5.40 Required decision record

The review shall produce an architecture decision record covering:

- Selected scoring responsibilities.
- Effective activation semantics.
- Statistical relevance semantics.
- Population invariance requirements.
- Retrieval ranking semantics.
- Working-memory consumer contracts.
- Treatment of direct and associative contributions.
- Disposition of IDF.
- Required production changes.
- Compatibility implications.
- Rejected alternatives.
- Remaining limitations.
- Required validation.
- M2.1c authorisation status.

### 5.41 Permitted decisions

#### Decision A – Minimal scoring correction

Existing mechanisms can satisfy the architectural requirements through a small correction.

Authorise a narrowly scoped implementation.

No broader redesign is required.

#### Decision B – Internal scoring separation

Existing score composition prevents clear separation of activation, ranking and utility.

Authorise the minimum necessary internal separation.

Preserve existing public interfaces and persistence semantics where practical.

#### Decision C – Activation and ranking accepted, bounded competition unresolved

Activation and individual ranking satisfy the architectural contracts.

However, eligible relevant memories remain outside the bounded retrieval result set.

Authorise M2.1c following applicable implementation validation.

#### Decision D – Partial correction accepted

An independently correct change can be accepted, but the complete architecture remains unresolved.

Retain the partial correction with explicit documentation of remaining blockers.

Do not authorise M2.1c or release Core.

#### Decision E – More substantial architectural redesign required

The existing representation or scoring composition cannot satisfy the established requirements through an appropriately scoped correction.

Produce a separate design proposal for explicit review.

Do not implement a broad redesign as an incidental consequence of the architecture investigation.

#### Decision F – Insufficient evidence

The review has not established a defensible production resolution.

Retain existing production behaviour and unresolved blockers.

Identify the specific additional evidence required for an architecture decision.

### AR7 exit criteria

- An explicit architecture decision is recorded.
- Any authorised production implementation has a bounded scope.
- Partial acceptance decisions are documented.
- Outstanding release blockers remain visible.
- M2.1c is explicitly authorised or remains unauthorised.
- No further calibration work proceeds without an accepted architectural rationale.

---

## 6. Required validation matrix

The existing Core, M2.1 and M2.1b tests remain authoritative.

The following matrix organises the requirements relevant to architecture review.

### 6.1 Activation and eligibility

| ID | Scenario | Required outcome |
|---|---|---|
| AR-C01 | Scale incident | Agreed activation eligibility |
| AR-C02 | Smaller incident | Agreed activation eligibility |
| AR-C03 | Migration evidence | Agreed activation eligibility |
| AR-C04 | Deeply inaccessible memory | No unconditional recovery through textual matching |
| AR-C05 | Permissive threshold | Meaningful eligibility behaviour |
| AR-C06 | Published default threshold | Existing threshold preserved |
| AR-C07 | Restrictive threshold | Meaningful additional accessibility constraint |
| AR-C08 | Hard exclusions | No cue-dependent bypass |

### 6.2 Population invariance

| ID | Scenario | Required outcome |
|---|---|---|
| AR-C09 | Unrelated in-scope growth | Activation unchanged |
| AR-C10 | Out-of-scope growth | Scoped behaviour unchanged |
| AR-C11 | Population-driven threshold crossing | Prevented |
| AR-C12 | Relative-order reversal | Prevented |
| AR-C13 | Fixed cue associations across fixture sizes | Equivalent cue contribution |
| AR-C14 | Additional relevant associations | Legitimate competition remains possible |
| AR-C15 | New relevant eligible memories | Legitimate absolute rank changes remain possible |

### 6.3 Cognitive preservation

| ID | Scenario | Required outcome |
|---|---|---|
| AR-C16 | Existing associative-ranking control | Expected ordering preserved |
| AR-C17 | Independent associative retrieval | Expected behaviour preserved |
| AR-C18 | Low literal overlap with strong association | Valid recall preserved |
| AR-C19 | Independent episodic control | Expected behaviour preserved |
| AR-C20 | Independent semantic control | Expected behaviour preserved |
| AR-C21 | Recency | Meaningful accessibility influence |
| AR-C22 | Recorded use | Existing learning behaviour |
| AR-C23 | Forgetting | Existing cognitive constraints preserved |
| AR-C24 | Interference | Existing intended competition |
| AR-C25 | Retrieval-induced inhibition | Existing intended behaviour |

### 6.4 Cue integrity

| ID | Scenario | Required outcome |
|---|---|---|
| AR-C26 | Subject-only retrieval | Contextual retrieval preserved |
| AR-C27 | Duplicated subject and entity cue | No unjustified reinforcement |
| AR-C28 | Rare irrelevant word | No unjustified promotion |
| AR-C29 | Query padding | No artificial activation inflation |
| AR-C30 | Repeated cue representation | No artificial strengthening |
| AR-C31 | Multiple independent cues | Combined influence remains bounded |

### 6.5 IDF replacement and working memory

| ID | Scenario | Required outcome |
|---|---|---|
| AR-C32 | First retrieval regression after IDF removal | Intended behaviour preserved |
| AR-C33 | Second retrieval regression after IDF removal | Intended behaviour preserved |
| AR-C34 | Browsing episode | Agreed accessibility contract satisfied |
| AR-C35 | Colour collection | Agreed working-memory contract satisfied |
| AR-C36 | Working-memory capacity | Existing bound preserved |
| AR-C37 | Context selection | No newly introduced regression |

### 6.6 Evidence integrity

| ID | Scenario | Required outcome |
|---|---|---|
| AR-C38 | Affirmative and negative claims | No similarity-only suppression |
| AR-C39 | Incompatible claims without negation | Independent eligibility preserved |
| AR-C40 | Established equivalence | Safe collapse preserved |
| AR-C41 | Historical knowledge | Temporal applicability preserved |
| AR-C42 | Correction and supersession | Existing intended interpretation preserved |
| AR-C43 | Scope isolation | No cross-scope influence |

The architecture review must establish the intended interpretation of ambiguous controls before final implementation validation.

---

## 7. Bounded retrieval remains a separate release requirement

The existing retrieval limits remain unchanged.

| Boundary | Limit |
|---|---:|
| Recall evaluation | 10 |
| Preparation candidate pool | 50 |
| Working-memory capacity | 8 |

The architecture review may conclude that activation and individual ranking are correct while bounded retrieval remains unresolved.

That outcome may justify M2.1c.

It does not constitute completion of M2.1.

The following remain mandatory before M2.1 completion:

- Smaller incident retrieval regression resolved.
- Scale incident evidence within top-ten recall.
- Scale migration evidence within top-ten recall.
- Historical retrieval preserved.
- Safe collapse preserved.
- Competing-evidence protections preserved.
- Existing candidate and working-memory limits maintained.

M2.1c must operate over appropriately eligible memories and must not bypass unresolved activation constraints.

---

## 8. Partial correction acceptance

An independently correct change may be accepted before the entire architecture review is complete.

This requires explicit approval and evidence that the correction:

- Has a narrowly defined responsibility.
- Resolves an independently reproduced defect.
- Passes its applicable regression tests.
- Introduces no new cognitive or working-memory regressions.
- Preserves state integrity.
- Satisfies applicable backend and performance requirements.
- Does not conceal or invalidate remaining expected failures.

An accepted partial correction shall be independently reviewable and revertible.

The activation-only IDF removal experiment is a candidate for this process.

It is not automatically accepted by this design.

### 8.1 Acceptance levels

The following decisions shall remain distinct.

| Acceptance level | Meaning |
|---|---|
| Partial correction accepted | A specific independently verified defect is resolved |
| Activation accepted | Complete activation and eligibility contracts are satisfied |
| Ranking accepted | Individual retrieval ranking satisfies its contracts |
| M2.1b accepted | Activation and applicable consumer integrity requirements are satisfied |
| M2.1 complete | Remaining bounded retrieval requirements are satisfied |
| Core 0.20.4 released | All parent release gates are satisfied |

Acceptance at one level must not be presented as acceptance at a later level.

---

## 9. Regression and repository management

### 9.1 Baseline

Record the current committed investigation revision.

Preserve:

- Existing production scoring.
- Investigation findings.
- Rejected experimental patches.
- Working-memory probe.
- Sensitivity reproduction script.
- Seven strict expected failures.
- Independent cognitive controls.

### 9.2 Expected-failure inventory

For each expected failure, document:

- Test identifier.
- Established cause.
- Architectural responsibility.
- Expected behaviour.
- Acceptance level blocked.
- Required resolution.

The inventory shall distinguish:

- Activation defects.
- Eligibility defects.
- Ranking defects.
- Bounded admission defects.
- Other evidence integrity defects.

### 9.3 Expected-failure conversion

Strict expected failures shall become normal passing regression tests only after their underlying defects have been resolved.

Do not:

- Remove assertions.
- Relax retrieval limits.
- Weaken threshold expectations.
- Change fixture data to conceal a failure.
- Reclassify a newly introduced regression without evidence.
- Treat an unresolved test as irrelevant solely because a proposed architecture fails it.

### 9.4 Experimental isolation

Candidate formulations shall remain isolated until explicitly accepted.

The architecture decision record shall distinguish experimental evidence from authorised production changes.

---

## 10. Backend, performance and state integrity

The existing Core 0.20.4 performance and persistence requirements remain authoritative.

### 10.1 Backend parity

Any accepted production correction or implementation shall be validated against SQLite and PostgreSQL.

Validate equivalent observable behaviour for:

- Activation.
- Eligibility.
- Population invariance.
- Relative ordering.
- Associative retrieval.
- Working-memory selection.
- Scope isolation.
- Intended state transitions.

PostgreSQL parity remains unverified at the current baseline.

SQLite results must not be treated as evidence of PostgreSQL parity.

### 10.2 Performance

Retain the established 12,500-observation fixture.

Measure applicable:

- Activation calculation latency.
- Cue weighting and association calculation latency.
- Retrieval latency.
- Context preparation latency.
- Median and p95 latency.
- Candidate processing volume.
- Database reads and writes.
- Peak memory consumption.
- Revision-history growth.

Any replacement for IDF that requires association statistics must be evaluated for additional computational and persistence costs.

A new persistent index or cache shall require explicit justification.

### 10.3 Per-timed-run state verification

Every accepted timed run shall be followed by the required state verification.

Independent snapshot integrity runs remain supplementary.

Verification shall include applicable:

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

### 10.4 Skipped tests

Review the 68 skipped tests for relevance to any authorised implementation.

Applicable tests must be executed where possible.

Remaining skips require documented justification.

---

## 11. CogKura Bench ambiguity

The outstanding Bench ambiguity remains an independent release blocker.

It must not be treated as resolved by successful architecture review or acceptance of a production correction.

The intended benchmark behaviour shall be established independently of the selected scoring architecture.

Any justified fixture or evaluation change must apply consistently to the relevant comparison baselines.

Benchmark expectations shall not be weakened merely to accommodate a proposed Core implementation.

---

## 12. Additional architectural invariants

The existing parent design invariants I1–I35 remain applicable.

This architecture review introduces the following additional invariants.

**I36 – Relative-order invariance**

Unrelated memory population growth must not independently reverse the individual retrieval ordering of unchanged eligible memories.

**I37 – Statistical relevance integrity**

Statistical relevance contributions must have explicit responsibilities and must not introduce unjustified changes to cognitive accessibility or retrieval ordering.

**I38 – Scoring responsibility separation**

Established accessibility, effective activation, retrieval utility and working-memory utility must remain conceptually distinguishable.

**I39 – Behavioural contract precedence**

The intended cognitive behaviour of a regression fixture must be established independently of the scoring formulation used to satisfy it.

**I40 – Constraint-based calibration**

Calibration parameters must be justified against established cognitive and mathematical constraints rather than selected solely to recover known failing examples.

**I41 – Partial correction integrity**

An independently accepted correction must resolve its defined defect without concealing unresolved architectural or release blockers.

**I42 – Architecture decision gate**

Further production calibration or supplementary candidate admission must follow an explicitly accepted architectural rationale.

---

## 13. Architecture review deliverables

The review shall produce:

### 13.1 Scoring contract

A description of existing scoring quantities, their meanings, permitted inputs, numerical characteristics and consumers.

### 13.2 IDF dependency findings

An explanation of:

- Population-dependent activation.
- Population-dependent eligibility.
- Population-dependent relative ordering.
- Useful behaviour lost when IDF is removed.
- The two associated retrieval regressions.

### 13.3 Working-memory contract

An explicit interpretation of the browsing episode and colour collection behaviour.

### 13.4 Mathematical constraint matrix

The established activation, eligibility, ordering and cognitive preservation constraints.

### 13.5 Candidate formulation findings

For each investigated formulation:

- Mathematical definition.
- Cognitive rationale.
- Population dependence.
- Constraint satisfaction.
- Independent validation.
- Limitations.
- Acceptance or rejection rationale.

### 13.6 Architecture decision record

The selected architectural direction, permitted implementation scope, required validation and M2.1c disposition.

### 13.7 Suggested documentation

Suggested filenames:

- `docs/findings/0.20.4-m21-ar-scoring-contracts.md`
- `docs/findings/0.20.4-m21-ar-idf-dependencies.md`
- `docs/findings/0.20.4-m21-ar-feasibility.md`
- `docs/decisions/0.20.4-m21-ar-retrieval-architecture.md`

These may be consolidated where separate documents would introduce unnecessary duplication.

---

## 14. Definition of done

The architecture review is complete when:

- Existing scoring responsibilities are understood.
- IDF's useful and undesirable contributions are understood.
- Activation, eligibility and relative-order invariance are formally established.
- Direct and associative contributions have defined responsibilities.
- The working-memory regression has an accepted architectural interpretation.
- Candidate formulations have been evaluated against explicit constraints.
- Independent validation evidence is available.
- Partial correction decisions are recorded.
- An architectural resolution or explicit redesign requirement is established.
- Subsequent implementation has a bounded scope.
- M2.1c authorisation status is explicitly recorded.
- All remaining release blockers are documented.

Completion of the architecture review does not imply completion of the authorised implementation.

It does not imply activation acceptance, M2.1 completion or release readiness.

If a satisfactory architectural resolution cannot be established, the review shall conclude with an explicit decision identifying the unresolved architectural issue rather than initiating further unrestricted calibration.

---

## 15. Architectural conclusion

CogKura is a cognitive memory system rather than a conventional document retrieval engine.

Its retrieval architecture must account for both the established accessibility of memories and the circumstances under which retrieval occurs.

Statistical relevance can provide useful information, but it must not inadvertently determine cognitive accessibility or change retrieval behaviour solely because unrelated knowledge has accumulated.

The governing principles are:

- Established accessibility reflects memory history.
- Effective activation reflects current cognitive accessibility.
- Retrieval utility reflects contribution to the retrieval intent.
- Bounded admission reflects finite retrieval capacity.
- Working-memory utility reflects contribution to the selected context.
- Metamemory reflects what the available or delivered evidence supports.

These responsibilities may interact, but they must not become mathematically or architecturally indistinguishable.

The purpose of this review is to establish a coherent foundation for their interaction.

Only after that foundation has been accepted should CogKura proceed with further production calibration or supplementary candidate admission.