# CogKura Core 0.20.4 – Evidence Integrity and Answerability

**Status:** Proposed  
**Baseline:** CogKura Core 0.20.3  
**Target:** CogKura Core 0.20.4  
**Origin:** CogKura Agent 0.3 Cursor Alpha investigation  
**Classification:** Core correctness and architectural hardening

---

## 1. Background

Testing CogKura Agent identified a failure in Core's preparation of historical semantic knowledge.

A targeted prototype implemented in an isolated Core copy demonstrated that preferring a historical semantic record could:

- Make the relevant historical knowledge available to the agent.
- Preserve its source attribution.
- Record memory use against the delivered record.
- Resolve the reproduced historical lookup failure.

However, a subsequent contradiction test demonstrated that Core's near-duplicate comparison could match two semantically incompatible claims:

- Project B chose the policy.
- Project B never chose the policy.

The prototype suppressed the contradictory episode in favour of the historical semantic record. This changed which claim survived without establishing equivalence, correction or supersession.

A related architectural issue was identified in context preparation. Core assesses retrieved candidates independently of the context ultimately selected and rendered. Consequently, Core can report sufficient knowledge even when the supporting evidence is absent from the delivered context.

The prototype passed 105 neighbouring tests, with 12 skipped. The existing Core characterisation passed all five tests. PostgreSQL compatibility and performance were not verified.

No production Core behaviour, dependency version or release was changed.

### 1.1 Reference

`docs/findings/0.20.3-historical-answerability-collapse.md`

### 1.2 Problem classification

The investigation identifies three connected problems:

1. Similarity is being used as a proxy for semantic equivalence.
2. Historical evidence can be suppressed by context preparation despite being relevant to the retrieval intent.
3. Knowledge assessment does not necessarily reflect the evidence delivered to the consumer.

These problems must be resolved in Core rather than compensated for by individual consumers.

---

## 2. Objectives

The release shall:

- Preserve relevant historical semantic evidence.
- Prevent the unsafe suppression of potentially conflicting memories.
- Maintain the distinction between episodic and semantic memory.
- Respect established correction, supersession and temporal relationships.
- Prioritise answer-critical evidence within bounded context.
- Ensure that final knowledge assessment is consistent with delivered evidence.
- Preserve provenance and correct memory-use attribution.
- Maintain deterministic behaviour and backend parity.
- Protect existing cognitive behaviour, persistence integrity and performance.

### 2.1 Non-objectives

This release shall not introduce:

- A general-purpose contradiction detection engine.
- LLM-based entailment or equivalence classification.
- New model dependencies.
- A persistent knowledge graph or ontology.
- Persistent evidence-group entities.
- A universal preference for semantic over episodic memory.
- An increase in default context budgets to conceal selection failures.
- Agent-specific retrieval rules within Core.
- Changes to ACT-R activation, forgetting or spreading activation unless required to correct a demonstrated regression.
- Unrelated persistence or schema refactoring.

---

## 3. Architectural principles

### 3.1 Similarity is not equivalence

Similarity indicates that memories may be related. It does not establish that they express the same knowledge.

Near-duplicate detection may continue to contribute to association, retrieval and candidate organisation. It must not independently authorise the suppression of a distinct claim.

### 3.2 Accessibility is not factual correctness

Activation, recency, frequency and contextual relevance influence memory accessibility.

They do not establish that a memory is more factually correct than another memory.

A less accessible historical record may provide the most appropriate evidence for a historical query.

### 3.3 Possessing knowledge is not delivering knowledge

Core may possess sufficient knowledge to answer a query but fail to deliver that knowledge within the requested context budget.

Candidate-level answerability and delivered-context answerability are distinct concepts.

### 3.4 Uncertainty is a legitimate memory state

Core is not required to resolve every ambiguity or contradiction.

Where equivalence, correction or supersession cannot be established, Core must not manufacture certainty through candidate suppression or context selection.

### 3.5 Cognitive mechanisms remain authoritative

The existing cognitive architecture remains responsible for retrieval and memory behaviour.

| Mechanism | Responsibility |
|---|---|
| ACT-R activation | Memory accessibility |
| Spreading activation | Associative retrieval |
| Encoding specificity | Contextual relevance |
| Interference | Competition between memories |
| Reconsolidation | Incorporation of updated knowledge |
| Forgetting | Memory accessibility and retention |
| Metamemory | Assessment of knowledge and limitations |
| Provenance | Origin and established relationships |
| Context preparation | Bounded, faithful evidence delivery |

Evidence integrity constrains context preparation. It does not replace the underlying cognitive mechanisms.

---

## 4. Memory relationships

Core shall distinguish between the following conceptual relationships.

| Relationship | Definition | Context preparation behaviour |
|---|---|---|
| Similarity | Memories concern related knowledge | Retain as independent candidates unless another relationship is established |
| Equivalence | Memories express the same applicable knowledge | Permit safe collapse |
| Derivation | Knowledge originates from another memory | Preserve provenance; collapse only where relevant evidence is preserved |
| Supersession | An established relationship replaces previously applicable knowledge | Prefer the applicable record according to retrieval intent |
| Correction | An established relationship corrects a previous claim | Respect the corrected interpretation and preserve history |
| Temporal change | Knowledge applies to different periods | Select according to temporal intent |
| Contradiction | Available evidence establishes incompatible claims | Preserve material competing evidence |
| Unknown | The relationship cannot be reliably established | Do not collapse on similarity alone |

These are conceptual relationships. This release does not require a new persisted relationship taxonomy.

Existing Core identity, provenance, revision, temporal and reconsolidation mechanisms should be reused wherever possible.

### 4.1 Equivalence requirements

Collapse is permitted only where the available evidence establishes that the omitted representation contributes no material knowledge beyond the retained representation for the retrieval intent.

Relevant considerations include:

- Record identity.
- Exact content.
- Subject and scope.
- Temporal applicability.
- Qualifiers and conditions.
- Established derivation and provenance.
- Explicit correction or supersession relationships.

Exact textual equality and common provenance are not individually sufficient where scope, applicability or material qualifiers differ.

### 4.2 Unknown relationships

Where equivalence cannot be established, both memories shall remain eligible for context selection.

This does not require every similar memory to be delivered. Normal relevance and budget constraints continue to apply.

However, Core must not treat an unknown relationship as established equivalence or resolved contradiction.

### 4.3 Episodic and semantic memory

Neither memory type shall receive unconditional precedence.

Selection shall depend on retrieval intent and the contribution of each record to the requested knowledge.

A semantic record may provide concise knowledge, while an episode may provide historical context, qualifications, provenance or competing evidence.

---

## 5. Historical knowledge

Historical retrieval must distinguish between:

1. Knowledge that applied during a historical period.
2. Knowledge that was believed during a historical period.
3. The currently accepted interpretation of a historical event.

For example:

| Date | Memory |
|---|---|
| 10 September | Project B adopts policy A |
| 11 September | Semantic consolidation: Project B uses policy A |
| 15 October | Project B replaces policy A with policy C |
| 16 October | Semantic consolidation: Project B uses policy C |

Expected retrieval:

| Query | Expected evidence |
|---|---|
| Which policy does Project B currently use? | Policy C |
| Which policy did Project B originally adopt? | Policy A |
| Which policy was used during September? | Policy A |
| Has Project B changed policy? | Both states and relevant transition evidence |

A subsequent correction stating that Project B never adopted policy A is not equivalent to a temporal transition from policy A to policy C.

The former corrects a historical claim. The latter establishes a change in applicable knowledge.

Core shall respect these distinctions wherever supported by existing temporal and revision metadata.

Where the available metadata cannot establish the distinction, Core shall preserve uncertainty rather than infer a definitive relationship.

This release shall not introduce a new temporal data model unless a demonstrated correctness requirement cannot be satisfied using the existing model.

---

## 6. Proposed context preparation architecture

The logical context preparation pipeline shall become:

```text
Retrieval intent
      |
      v
Cognitive retrieval
      |
      v
Candidate memories
      |
      v
Safe relationship-aware collapse
      |
      v
Candidate knowledge assessment
      |
      v
Evidence-aware context selection
      |
      v
Context rendering and budget validation
      |
      v
Delivered-context assessment
      |
      v
Provenance and memory-use attribution
      |
      v
Prepared context
```

The pipeline describes logical responsibilities rather than prescribing new classes, modules or public interfaces.

The implementation should reuse existing components and avoid unnecessary duplication of retrieval or assessment operations.

### 6.1 Candidate assessment

Candidate assessment determines what relevant knowledge Core has retrieved.

It should identify the evidence supporting the assessment so that context selection can prioritise it.

### 6.2 Evidence-aware selection

Context selection determines which evidence can be delivered within the available budget.

Answer-critical evidence shall take precedence over supplementary context where necessary to maintain answerability.

### 6.3 Delivered-context assessment

Final assessment determines what the consumer can reasonably establish from the delivered context.

It shall reflect the evidence actually rendered, not merely the candidate records selected before rendering.

### 6.4 Delivery manifest

Context preparation should maintain a transient representation of delivered evidence where necessary.

This may contain:

- Delivered record identifiers.
- Delivered source references.
- Evidence supporting the final assessment.
- Relevant omissions.
- Budget consumption.

This is an internal implementation concept, not a requirement for a new persisted entity or public API.

---

## 7. Core invariants

The following invariants shall govern implementation and validation.

**I1 – Safe collapse**

A distinct claim must not be suppressed solely because it is similar to another claim.

**I2 – Historical applicability**

A relevant historical record must not be suppressed solely because a newer record exists.

**I3 – Memory-type neutrality**

Neither episodic nor semantic memory receives unconditional precedence during context preparation.

**I4 – Material uncertainty**

Context preparation must not present an unqualified answer where relevant retrieved evidence materially undermines that answer and the uncertainty remains unresolved.

**I5 – Delivered answerability**

Core must not report sufficient delivered knowledge unless the evidence necessary to support that assessment is present in the delivered context.

**I6 – Bounded context**

Rendered context must remain within the established context budget and accounting contract.

**I7 – Provenance integrity**

Delivered claims must retain appropriate source attribution.

**I8 – Usage integrity**

Delivery-related memory-use attribution must correspond to evidence actually delivered, without changing unrelated existing cognitive state semantics.

**I9 – Scope isolation**

Evidence selection and relationship handling must not cross subject, project or tenant boundaries contrary to existing isolation rules.

**I10 – Determinism**

Equivalent input, memory state, configuration and controlled temporal conditions must produce equivalent preparation outcomes.

**I11 – Historical integrity**

Context preparation must not modify historical revisions or establish new correction, supersession or equivalence relationships as an unintended side effect.

---

# 8. Implementation milestones

## M1 – Characterisation and reproduction

### Objective

Establish reproducible evidence of the existing failures and protect neighbouring Core behaviour before changing production implementation.

### Work

1. Review the historical answerability investigation and isolated prototype.
2. Reproduce the historical semantic lookup failure against unmodified Core 0.20.3.
3. Reproduce the near-duplicate contradiction failure.
4. Characterise existing candidate collapse behaviour.
5. Characterise candidate assessment, context selection and rendering responsibilities.
6. Identify existing provenance and memory-use attribution behaviour.
7. Identify applicable public contracts and downstream consumers.
8. Establish correctness and performance baselines.

### Required characterisation scenarios

| ID | Scenario |
|---|---|
| M1-C01 | Historical semantic evidence is retrieved but suppressed |
| M1-C02 | Similar affirmative and negative claims are collapsed |
| M1-C03 | Distinct incompatible claims without explicit negation |
| M1-C04 | Candidate assessment succeeds but supporting evidence is omitted by selection |
| M1-C05 | Supporting evidence is selected but omitted or materially truncated during rendering |
| M1-C06 | An unrelated rendered memory does not support the assessed answer |
| M1-C07 | Equivalent memories are safely collapsed under existing behaviour |
| M1-C08 | Existing explicit correction and supersession behaviour |
| M1-C09 | Existing source attribution and memory-use accounting |

### Deliverables

- Reproducible regression fixtures.
- Characterisation tests.
- A description of the existing preparation pipeline.
- Identification of affected interfaces and consumers.
- Baseline performance and state measurements.

### Exit criteria

- Historical and contradiction failures are independently reproducible.
- The assessment and delivery mismatch is reproducible.
- Existing neighbouring behaviour is documented and protected.
- The isolated prototype is not adopted as the production solution.
- No production behaviour has changed.

---

## M2 – Safe collapse and historical evidence preservation

### Objective

Ensure that context preparation does not suppress distinct relevant knowledge without sufficient evidence of an applicable relationship.

### Work

1. Separate similarity detection from collapse authorisation.
2. Identify existing relationship and provenance information that can safely support collapse.
3. Remove similarity-only suppression of distinct claims.
4. Preserve relevant historical semantic records.
5. Preserve episodic evidence where it contributes material information.
6. Respect established correction, supersession and temporal relationships.
7. Preserve existing safe collapse behaviour.
8. Maintain deterministic representative selection when collapse is permitted.

### Collapse rules

| Condition | Required outcome |
|---|---|
| Same applicable record | Collapse permitted |
| Established applicable equivalence | Collapse permitted with provenance preserved |
| Common provenance but materially different claims | Retain independent candidates |
| Similar content with unknown equivalence | Retain independent candidates |
| Established contradiction | Retain material competing evidence |
| Established correction | Respect corrected interpretation |
| Established supersession | Respect applicable temporal state |
| Different relevant historical periods | Preserve applicable historical evidence |

The implementation shall not rely on negation keywords as a general contradiction detection mechanism.

Where relationships remain unknown, the conservative default is to retain candidate eligibility.

### Acceptance scenarios

- The reproduced historical semantic record survives unsafe collapse.
- Both affirmative and negative claims remain eligible.
- Incompatible values without explicit negation remain eligible.
- Distinct subjects, quantities, conditions and temporal qualifiers are not erased through similarity.
- Equivalent records can still be collapsed safely.
- A derived semantic summary does not suppress a material qualification in its source episode.
- Explicit corrections and supersession continue to behave correctly.
- Historical reconstruction remains unaffected.

### Exit criteria

- Invariants I1–I3, I9–I11 are satisfied.
- All M1 collapse-related regressions pass.
- No blanket memory-type preference is introduced.
- No new model or persistence dependency is introduced.

---

## M3 – Evidence-aware context selection

### Objective

Prioritise the evidence necessary to support the requested knowledge while preserving bounded working memory.

### 8.3.1 Minimum sufficient evidence set

Context preparation shall identify, where possible, a set of evidence sufficient to support an assessment.

The evidence set may contain one or multiple records.

It may include:

- Direct supporting knowledge.
- Necessary historical or temporal context.
- Material qualifiers.
- Supporting episodes.
- Relevant competing evidence.
- Required provenance.

An evidence set is a transient context preparation concept.

It is not a new cognitive memory type or persistent storage entity.

The term minimum sufficient evidence set describes a selection objective. It does not require an exhaustive combinatorial search for a mathematically optimal subset.

### 8.3.2 Selection policy

Context selection should prioritise:

1. Evidence directly required to support the assessed knowledge.
2. Material competing evidence and necessary qualifications.
3. Supporting contextual evidence.
4. Supplementary relevant context.

Existing activation and relevance scores should continue to influence selection within these constraints.

Established equivalent representations may be collapsed to conserve budget.

Core must not classify every similar or unknown relationship as a contradiction. Potentially distinct candidates remain eligible, with materiality determined using existing assessment and contextual information where possible.

### 8.3.3 Material competing evidence

Where relevant retrieved evidence materially challenges a candidate answer, Core shall:

- Deliver the competing evidence where budget permits; or
- Deliver an appropriately qualified or incomplete assessment if it cannot be accommodated.

Where existing deterministic mechanisms cannot establish whether competing evidence has been resolved, Core must not claim that resolution has occurred.

This release does not require Core to detect every possible natural-language contradiction.

### 8.3.4 Budget exhaustion

If the available budget cannot accommodate sufficient evidence, Core may deliver useful partial evidence.

However, it must not report an unqualified sufficient-knowledge outcome.

No default budget increase shall be introduced to make the acceptance scenarios pass.

Budget accounting shall include rendering overhead and source information according to the existing context budget contract.

If the existing budget uses estimated rather than exact token counts, that limitation must remain explicit and the existing accounting contract must be enforced.

### Acceptance scenarios

| ID | Scenario | Expected outcome |
|---|---|---|
| M3-C01 | Supporting evidence fits | Deliver supporting evidence |
| M3-C02 | Supplementary context outranks answer-critical evidence | Prioritise answer-critical evidence |
| M3-C03 | Material competing evidence fits | Deliver both representations |
| M3-C04 | Complete evidence set exceeds budget | Deliver partial evidence where useful; qualify assessment |
| M3-C05 | Exact budget boundary | Remain within accounting contract |
| M3-C06 | Rendering adds source overhead | Account for overhead |
| M3-C07 | Multiple independent facts are required | Preserve necessary coverage |
| M3-C08 | Large similar-candidate population | Bounded, deterministic selection |
| M3-C09 | Zero or minimal budget | No unsupported sufficient-knowledge outcome |

### Exit criteria

- Supporting evidence is prioritised without increasing default context budgets.
- Material uncertainty is not hidden by budget selection.
- Useful partial evidence remains deliverable.
- Selection does not require unbounded candidate comparisons or optimisation.
- Existing relevance and cognitive retrieval behaviour remains intact.

---

## M4 – Assessment and delivery consistency

### Objective

Ensure that Core's final knowledge assessment accurately reflects the context available to its consumer.

### 8.4.1 Separate assessment stages

Core shall logically distinguish:

**Candidate-level assessment**

Determines what knowledge appears to be available among retrieved candidates.

**Delivered-context assessment**

Determines what knowledge is supported by the final rendered context.

Candidate assessment may guide context selection.

Delivered-context assessment shall govern the final answerability outcome exposed to the consumer.

The implementation need not perform two complete assessment passes where equivalent validation can be achieved through evidence tracking.

### 8.4.2 Conceptual outcomes

| Outcome | Meaning |
|---|---|
| Sufficient knowledge | Delivered evidence supports the requested answer |
| Partial knowledge | Delivered evidence supports only part of the answer |
| Missing knowledge | Relevant supporting knowledge was not found within retrieval scope |
| Conflicting knowledge | Relevant evidence contains unresolved competing claims |
| Budget constrained | Supporting evidence was found but could not be adequately delivered |

These outcomes describe required distinctions rather than mandatory new enum values.

Conflict and budget constraints may coexist. They should not necessarily be modelled as mutually exclusive assessment statuses.

The implementation should review the existing public assessment contract and prefer compatible status and diagnostic representations.

### 8.4.3 Missing knowledge semantics

`MISSING_KNOWLEDGE` must not be used solely because evidence found during retrieval was omitted by context selection.

A candidate-level retrieval failure and a delivery-level budget failure have different meanings.

An unrelated rendered item shall not cause a missing-knowledge assessment to become sufficient.

### 8.4.4 Conflicting evidence

Delivering two incompatible claims may be sufficient to establish that conflicting evidence exists.

It is not necessarily sufficient to establish either claim as factually correct.

Core shall distinguish between being able to report uncertainty and being able to resolve the requested knowledge.

### 8.4.5 Rendering validation

Final assessment shall account for the rendered representation.

Record presence alone is insufficient where truncation or formatting removes the material content supporting the assessment.

### Acceptance scenarios

- Candidate-level sufficient knowledge and complete delivery produce sufficient delivered knowledge.
- Candidate-level sufficient knowledge with omitted supporting evidence does not produce sufficient delivered knowledge.
- An unrelated delivered item does not affect answerability.
- Missing knowledge remains distinguishable from budget-constrained delivery.
- Partial evidence produces an appropriately incomplete outcome.
- Unresolved competing evidence does not produce unqualified certainty.
- Rendering truncation cannot invalidate supporting evidence without affecting final assessment.
- Empty delivered context cannot produce sufficient delivered knowledge.

### Exit criteria

- Invariants I4–I6 are satisfied.
- Assessment and rendered context cannot disagree in the reproduced scenarios.
- Public API compatibility is maintained wherever possible.
- Any necessary API or status-contract change is explicitly reviewed before proceeding.
- No Agent-specific workaround is required.

---

## M5 – Provenance and memory-use integrity

### Objective

Ensure that evidence delivery preserves source attribution and that cognitive state updates correspond to their intended operations.

### 8.5.1 Provenance

Delivered evidence shall retain its appropriate source attribution.

Where equivalent records are collapsed, the retained representation shall preserve relevant provenance from the collapsed representations.

Where competing claims are delivered, their sources shall remain distinguishable.

Historical semantic records must retain their original or established derivation provenance.

Context preparation must not manufacture new source relationships.

### 8.5.2 Memory-use accounting

Delivery-related memory use shall be attributed to the records whose evidence was actually delivered.

| Record state | Delivery-related usage |
|---|---|
| Retrieved and delivered | Record according to existing delivery semantics |
| Retrieved but omitted by budget | Do not record as delivered |
| Safely collapsed into another representation | Follow explicitly established representative attribution |
| Historical evidence delivered | Attribute to the appropriate historical record identity |
| Competing evidence delivered | Attribute to each applicable delivered record |

Existing activation, retrieval, access and other cognitive bookkeeping may have separate semantics.

This milestone must not inadvertently disable legitimate candidate-level state transitions by treating all memory operations as delivery-related usage.

### 8.5.3 State integrity

Context preparation shall not introduce unintended:

- Semantic revisions.
- Historical timestamp changes.
- Correction or supersession relationships.
- Duplicate provenance records.
- Memory content changes.
- Additional usage events caused by internal assessment stages.

Repeated preparation shall preserve the existing intended cognitive state behaviour.

### Acceptance scenarios

- Delivered historical evidence retains the correct source.
- Delivery use is attributed to the delivered historical record.
- Suppressed records do not receive unintended delivery credit.
- Competing delivered records retain independent attribution.
- Safe collapse preserves material provenance.
- Repeated assessment does not duplicate delivery-use events.
- Historical reconstruction remains equivalent.
- Retrieval failure and rendering failure do not leave partially committed delivery-related state.

### Exit criteria

- Invariants I7, I8 and I11 are satisfied.
- Source and record identities correspond to delivered evidence.
- Intended cognitive state transitions are preserved.
- No additional revision-history growth is introduced by context preparation.
- State verification passes across correctness and performance fixtures.

---

## M6 – Validation and release readiness

### Objective

Demonstrate that the complete implementation resolves the Agent investigation without compromising Core correctness, cognitive behaviour, scalability or backend compatibility.

### 8.6.1 Functional validation

Run the complete applicable Core test suite.

Validation must include:

- All M1–M5 regression scenarios.
- Historical semantic retrieval.
- Episodic and semantic memory interaction.
- Correction and supersession.
- Reconsolidation.
- Historical reconstruction.
- Encoding specificity.
- Support-context propagation.
- Spreading activation.
- Retrieval-induced inhibition.
- Forgetting.
- Metamemory.
- Bounded working memory.
- Provenance.
- Subject-scoped retrieval and isolation.

The 105 neighbouring tests and five existing characterisation tests from the original investigation shall form part of the regression coverage.

The 12 previously skipped tests must be reviewed. Relevant tests shall be executed; legitimately inapplicable tests shall have documented justification.

No relevant regression may be accepted solely because it remains skipped.

### 8.6.2 Backend parity

Execute applicable validation against:

- SQLite.
- PostgreSQL.

Equivalent fixtures shall produce equivalent observable behaviour for:

- Candidate eligibility.
- Collapse outcomes.
- Historical applicability.
- Context selection.
- Final knowledge assessment.
- Provenance.
- Memory-use attribution.
- Intended persistent state transitions.

Backend-specific identifiers and physical storage differences may be normalised where necessary for comparison.

### 8.6.3 Performance validation

Measure against the accepted Core 0.20.3 baseline.

Performance validation shall include:

| Metric | Purpose |
|---|---|
| Context preparation latency | Detect end-to-end regression |
| Median and p95 latency | Identify typical and tail behaviour |
| Candidate-set size | Identify retention growth |
| Collapse operations | Identify comparison overhead |
| Context selection operations | Identify selection complexity |
| Rendered context size | Preserve context efficiency |
| Database reads and writes | Identify persistence overhead |
| Peak memory consumption | Detect preparation growth |
| Revision-history growth | Detect unintended persistence changes |

Representative workloads shall include:

- Small subject-scoped retrieval.
- The established 12,500-observation scaling fixture.
- High populations of similar but non-equivalent memories.
- Historical queries following corrections and supersession.
- Tight and normal context budgets.
- Repeated preparation of the same retrieval intent.
- Queries involving multiple evidence dependencies.

Performance thresholds shall follow the existing accepted Core release gates.

Where a required threshold does not already exist, it must be explicitly agreed before release validation rather than selected retrospectively to accommodate results.

### 8.6.4 Per-run state verification

Every timed run must be followed by the required state verification.

Verification shall cover:

- Intended memory-use transitions.
- Historical and revision integrity.
- Provenance integrity.
- Subject isolation.
- Unexpected record creation.
- Unexpected persistence mutations.
- Relevant candidate and delivered-evidence state.

Independent snapshot-based integrity runs may supplement performance evidence.

They shall not replace the established requirement for verification after each timed run.

An unverified timed run is not sufficient release evidence.

### 8.6.5 CogKura Bench validation

Execute the applicable existing benchmark scenarios against the release candidate.

Where supported by the existing benchmark methodology, introduce focused scenarios covering:

- Historical answerability.
- Similarity without equivalence.
- Conflicting evidence retention.
- Budget-constrained answerability.
- Candidate versus delivered-context consistency.

Benchmark assessment should include both answer quality and context efficiency.

The benchmark must not reward an implementation merely for returning more context.

### 8.6.6 CogKura Agent validation

Validate the Core release candidate against CogKura Agent without first publishing or changing its production dependency.

Rerun:

- The original historical lookup reproduction.
- The contradiction reproduction.
- Budget-constrained context preparation.
- Genuine missing-knowledge scenarios.
- Repeated context preparation.
- Source attribution and usage scenarios.

Agent validation shall measure:

- Answer correctness.
- Delivered evidence.
- Context tokens.
- Preparation calls.
- Repeated preparation behaviour.
- Assessment consistency.

A conflict or budget constraint must not be treated as an automatic instruction to repeatedly invoke `cogkura_prepare`.

Any Agent behaviour changes required by the Core contract shall be handled separately within the Agent roadmap.

### 8.6.7 Release gates

Core 0.20.4 shall not be released until:

- All six milestones are complete.
- All relevant regression tests pass.
- The historical lookup failure is resolved.
- The contradiction failure is resolved.
- Assessment and delivery consistency is demonstrated.
- SQLite and PostgreSQL parity is demonstrated.
- Existing performance gates are satisfied.
- Every accepted timed run has passed state verification.
- Provenance and delivery-use integrity are demonstrated.
- Existing benchmark behaviour is preserved within agreed acceptance criteria.
- The Agent reproductions pass against the release candidate.
- Public API compatibility has been reviewed.
- Any remaining limitations are documented and explicitly accepted.

---

## 9. Public API and persistence compatibility

The preferred outcome is a backward-compatible Core patch release.

The implementation should first attempt to reuse:

- Existing context preparation interfaces.
- Existing assessment statuses.
- Existing provenance structures.
- Existing revision and temporal metadata.
- Existing persistence abstractions.
- Existing memory-use mechanisms.

Internal evidence tracking may be extended without introducing new public entities.

Any proposed public API incompatibility, schema migration or persistent relationship model shall require explicit review before implementation proceeds.

If compatibility cannot reasonably be maintained, the proposed 0.20.4 release classification shall be reconsidered.

---

## 10. Implementation sequence

| Milestone | Primary outcome |
|---|---|
| M1 | Reproducible failures and protected baseline |
| M2 | Safe collapse and historical evidence preservation |
| M3 | Evidence-aware bounded context selection |
| M4 | Assessment consistent with delivered evidence |
| M5 | Provenance and memory-use integrity |
| M6 | Backend, performance, benchmark and Agent validation |

Milestones should be implemented sequentially, with independently reviewable changes.

M3 and M4 may share internal implementation structures, but their acceptance criteria shall remain independently verifiable.

Provenance and state integrity shall be preserved throughout implementation rather than deliberately deferred until M5.

The release shall be considered incomplete until the complete preparation pipeline satisfies all applicable invariants.

---

## 11. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Conservative collapse increases candidate volume | Retain normal retrieval bounds and relevance constraints |
| Increased context consumption | Prioritise sufficient evidence and safely collapse established equivalents |
| Additional assessment latency | Reuse candidate evidence tracking and avoid unnecessary reassessment |
| Unknown relationships are presented as established contradictions | Distinguish uncertainty from known conflict |
| Historical queries become overpopulated with obsolete knowledge | Respect temporal applicability and established relationships |
| Correction behaviour regresses | Protect existing reconsolidation and revision scenarios |
| Incorrect memory-use attribution | Validate delivery manifest and state transitions |
| Backend-specific divergence | Require SQLite and PostgreSQL parity |
| Agent retrieval loops | Distinguish missing, conflicting and budget-constrained knowledge |
| Scope expansion into semantic reasoning | Maintain deterministic and conservative relationship handling |

---

## 12. Documentation and release evidence

Retain:

- This design note.
- The original historical answerability investigation.
- Regression fixtures and tests.
- The final implementation findings.
- Relevant benchmark and performance summaries.
- Backend parity results.
- State-verification results.
- Documented release decisions and accepted limitations.

Transient evaluation outputs, intermediate databases, experimental prototypes and verbose execution artefacts need not be retained in the repository unless required for reproducibility.

The final completion note shall identify the commands, fixtures, versions and configuration necessary to reproduce accepted results.

---

## 13. Definition of done

Core 0.20.4 is complete when CogKura can retrieve, select, render and assess relevant historical knowledge without incorrectly collapsing distinct claims or overstating the knowledge delivered to its consumer.

The release must demonstrate that:

- Similarity does not independently authorise equivalence.
- Historical knowledge remains accessible according to retrieval intent.
- Material competing evidence is not silently suppressed.
- Context remains bounded.
- Final assessment reflects delivered evidence.
- Provenance remains faithful.
- Memory use is attributed correctly.
- Existing cognitive mechanisms remain intact.
- SQLite and PostgreSQL exhibit equivalent behaviour.
- Performance and persistent state remain within accepted release gates.

Following release acceptance, CogKura Agent may adopt the validated Core version and continue its 0.3 Cursor Alpha roadmap.

---

## 14. Architectural conclusion

CogKura must preserve the distinction between memory accessibility, knowledge validity and knowledge delivery.

Cognitive retrieval determines which memories become accessible.

Established relationships determine which representations may safely be collapsed or preferred.

Context preparation determines which evidence can be delivered within bounded working memory.

Metamemory determines what can reasonably be established from that evidence.

These responsibilities must remain distinct but consistent.

The purpose of this release is not to make CogKura resolve every contradiction. It is to ensure that CogKura does not manufacture certainty by discarding evidence or assessing knowledge that it has failed to deliver.