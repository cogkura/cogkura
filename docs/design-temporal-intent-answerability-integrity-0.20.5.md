# CogKura Core 0.20.5 – Temporal Intent and Episodic Answerability Integrity

**Target release:** Core 0.20.5<br>
**Classification:** Focused cognitive correctness release<br>
**Published baseline:** Core 0.20.4<br>
**Investigation revision:** `7978f29`<br>
**Primary consumer:** CogKura Agent 0.3.0 Multi-host Alpha<br>
**Status:** Proposed<br>
**Date:** 10 December 2026

## 1. Background

During the B1 Claude Code integration, Agent successfully recorded the proposed episodic observation:

> Synthetic releases use a staging gate before deployment.

Persistence, observation identity and duplicate retry behaviour were independently verified.

However, subsequent preparation using both a natural-language question and the original observation text returned `MISSING_KNOWLEDGE`.

Core selected the relevant episode with full cue coverage and a retrieval score above 0.98, but interpreted the procedural word `before` as historical intent. Metamemory consequently required a resolving semantic assertion that did not exist.

An exploratory correction classified certain present-tense workflow queries as neutral. Although this resolved the original reproduction, it failed Agent's existing conflicting-proposed-observations regression.

The candidate was withdrawn.

The investigation establishes that temporal interpretation and answerability requirements are insufficiently separated in the existing implementation.

See `docs/findings/0.20.4-b1-workflow-order.md`.

## 2. Release objectives

Core 0.20.5 shall:

1. Distinguish procedural ordering from historical validity.
2. Permit appropriate retrieval of relevant unverified episodic knowledge.
3. Preserve conservative answerability for unresolved conflicting evidence.
4. Preserve existing current-state, historical and structured semantic retrieval semantics.
5. Maintain existing cognitive mechanisms and public contracts.
6. Provide a verified dependency for Agent 0.3.0.

The release shall address the demonstrated defect without reopening the broader Core 0.21.0 research programme.

## 3. Accepted baseline

Use published Core 0.20.4 as the production baseline.

Preserve:

- The published `v0.20.4` release and artifacts.
- The accepted semantic-support admission correction.
- Existing public retrieval and assessment contracts.
- The Core 0.21.0 research checkpoint.
- The rejected workflow-order candidate's documented findings.
- Existing explicitly deferred retrieval-integrity limitations.

The rejected exploratory wheel must not be installed, published or treated as an alternative Core 0.20.4 distribution.

Its SHA-256 is:

`a60937356a767a41df4ec3ccda06dd5f4c5b49b62ae1a282edc9157691c77780`

All subsequent candidate distributions must have an unambiguous 0.20.5 development identity.

## 4. Cognitive architecture

### 4.1 Accessibility is not answerability

Retrieval activation establishes whether a memory is accessible in response to a cue.

It does not establish:

- Factual correctness.
- Authority.
- Absence of contradictory evidence.
- Sufficiency to resolve a knowledge requirement.

Do not change activation thresholds or increase retrieval scores to address the demonstrated metamemory defect.

### 4.2 Temporal interpretation is not answerability

Distinguish two independent questions:

- What temporal interpretation does the retrieval requirement have?
- What kind of evidence is sufficient for that requirement?

A procedural ordering relationship may describe a present workflow without requesting historical semantic state.

A present workflow question may nevertheless remain unresolved when conflicting evidence is available.

### 4.3 Episodic availability is not semantic resolution

Relevant episodic evidence can be available without a corresponding consolidated semantic fact.

Allowing such evidence to contribute to ordinary recall does not make it authoritative.

Do not promote episodic evidence, manufacture semantic assertions or alter consolidation policy merely to satisfy retrieval answerability.

### 4.4 Metamemory remains observational

Metamemory shall continue to assess the available retrieval evidence without mutating memory or deciding what an external application should believe.

Do not introduce a universal confidence score, truth classifier or independent contradiction-resolution subsystem.

## 5. Temporal intent correction

Review the existing temporal interpretation in:

- `src/cogkura/algorithms/activation.py`
- `src/cogkura/algorithms/metamemory.py`

The current historical cue heuristic treats tokens such as `before` and `earlier` as evidence of historical intent.

These tokens are ambiguous and must not independently establish historical intent in a recognized present-workflow context.

Distinguish the following cases.

| Query | Required interpretation |
|---|---|
| What gate do releases use before deployment? | Present workflow ordering |
| Releases use a staging gate before deployment | Present workflow description |
| What checks run after deployment? | Present workflow ordering |
| What gate did releases use before deployment? | Historical requirement |
| What database did we use before the migration? | Historical requirement |
| What gate did we use last year? | Historical requirement |
| What is the current approved release policy? | Explicit current-state requirement |
| What was the policy at the supplied validity time? | Existing historical or snapshot semantics |

These examples define expected behaviour, not a phrase allowlist.

### 5.1 Conservative interpretation

A procedural interpretation requires positive contextual evidence that the cue describes an ordering relationship rather than a historical state.

Do not classify every query lacking explicit past-tense wording as neutral.

Ambiguous cues shall retain conservative existing behaviour.

Explicit `valid_at`, structured predicate and object requirements, and established current-state and historical semantics must not be weakened by the procedural interpretation.

Preserve the actual Core 0.20.4 snapshot contract, including its distinction between current-at-snapshot and historical retrieval modes.

### 5.2 Shared interpretation

Activation, retrieval inspection and metamemory shall use a consistent temporal interpretation.

Do not implement separate host-specific or algorithm-specific versions of the same intent heuristic.

Prefer a small internal refinement of the existing interpretation mechanism.

A new public retrieval mode or configuration parameter is not required.

## 6. Episodic answerability integrity

### 6.1 Preserve existing semantic resolution

The existing resolving-semantic-assertion requirement shall remain authoritative for applicable:

- Structured semantic-slot queries.
- Explicit current-state requirements.
- Historical knowledge requirements.
- Explicit temporal snapshots.

A relevant episode alone must not satisfy a requirement that depends upon a resolved semantic assertion.

### 6.2 Qualified procedural evidence

For a narrowly identified present-workflow cue that was previously misclassified as historical, allow ordinary episodic evidence to satisfy the applicable evidence-availability requirement when:

- The evidence is directly relevant to the cue.
- Existing relevance, coverage and retrieval-strength requirements are satisfied.
- No applicable explicit semantic or temporal resolution requirement is bypassed.
- No unresolved material evidence conflict or ambiguity is established within the available assessment evidence.

Reuse existing cognitive signals and evidence representations.

Do not introduce another weighted relevance calculation or a new configurable confidence threshold.

A successful qualified episodic result shall not be classified internally as a resolved semantic assertion.

Preserve its original evidence quality, provenance and uncertainty.

### 6.3 Conflicting episodic observations

The following existing Agent regression is mandatory:

- Release requires approval before deployment.
- Release does not require approval before deployment.

Query:

> Does release require approval before deployment?

Without a resolving semantic assertion, the assessment must remain `MISSING_KNOWLEDGE`.

The result must not depend solely on:

- A historical keyword.
- Retrieval strength.
- Relative activation.
- Observation recency.
- Number of supporting observations.
- Selection of one of the competing episodes into working memory.

The broader exploratory query `release approval` must retain its existing ability to retrieve both episodes as unresolved evidence.

This distinction preserves the difference between investigating relevant evidence and resolving a specific knowledge requirement.

### 6.4 Bounded conflict and ambiguity handling

Prefer a conservative answerability policy over general natural-language contradiction detection.

Reuse existing explicit evidence relations, semantic state and applicable retrieval diagnostics where they provide sufficient information.

Where materially competing episodic claims cannot be distinguished or reconciled, retain unresolved answerability for the newly reclassified procedural requirement.

Do not treat every collection of multiple episodes as contradictory. Equivalent or demonstrably compatible evidence is not necessarily conflicting.

Equally, do not treat multiple similar statements, common source references or high lexical overlap as proof of agreement.

Existing `COMPETING_MEMORIES` and interference signals describe cognitive competition, not necessarily factual contradiction.

The implementation must document which evidence relationships it can establish and which remain ambiguous.

### 6.5 Assessment population

Evaluate answerability using the existing bounded assessment population and relevant available diagnostics, not solely the final rendered item count.

A single selected working-memory item does not establish that no competing evidence exists.

Test conflicting evidence under different insertion orders, activation strengths and context budgets.

Do not introduce an unbounded storage scan to establish the absence of contradiction.

The known limitations involving inaccessible, collapsed or threshold-excluded evidence remain separate. Do not claim comprehensive conflict detection across all stored memories.

### 6.6 Public assessment contract

Retain existing assessment flags and their established meanings.

In particular:

- `MISSING_KNOWLEDGE` continues to identify insufficient knowledge.
- Semantic conflict remains distinct from episodic ambiguity.
- Existing evidence-confidence and provenance qualifications remain applicable.

Prefer internal answerability distinctions rather than new public flags or response fields.

Agent must continue to propagate Core's assessment without reinterpretation.

## 7. Required regression matrix

Establish the following independently executable assertions.

| ID | Scenario | Expected outcome |
|---|---|---|
| TI01 | B1 natural-language workflow query | Relevant episodic evidence available |
| TI02 | Exact original observation text | Relevant episodic evidence available |
| TI03 | Equivalent present-workflow phrasing | Consistent qualified recall |
| TI04 | Explicit past-tense workflow query | Existing conservative historical assessment |
| TI05 | Explicit `valid_at` without resolving semantic evidence | Existing snapshot answerability preserved |
| TI06 | Ambiguous temporal wording | Conservative interpretation |
| EA01 | Existing conflicting approval observations | Missing knowledge |
| EA02 | Broader exploratory query over those observations | Both unresolved episodes available |
| EA03 | Conflicting alternatives expressed as an open question | Unresolved where the alternatives cannot be reconciled |
| EA04 | Conflict with altered insertion order and activation | No resolution solely through ordering or strength |
| EA05 | Conflict with a reduced context budget | No false resolution caused by working-memory selection |
| EA06 | Multiple equivalent or demonstrably compatible experiences | No false contradiction |
| EA07 | Relevant episode among unrelated evidence | Correct scoped answerability |
| EA08 | Unrelated or insufficient evidence | Existing missing-knowledge behaviour |
| SM01 | Matching authoritative current semantic assertion | Existing resolution preserved |
| SM02 | Superseded historical semantic assertion | Existing historical behaviour preserved |
| SM03 | Structured slot without resolving assertion | Missing knowledge |
| SM04 | Correction, withdrawal and contested semantic state | Existing semantics preserved |
| IN01 | Preparation and repeated assessment | No unintended memory mutation |
| IN02 | Explicit context use | Existing learning and acknowledgement behaviour |

The existing two strict expected-failure cases for the B1 workflow defect shall become ordinary passing regression tests.

Separate positive workflow assertions from historical and snapshot controls. An early expected failure must not prevent conservative-control assertions from executing.

Promote the existing Agent conflicting-observation fixture into Core-level regression coverage while retaining the original Agent integration test unchanged.

Test the primary correctness cases using in-memory, SQLite and applicable PostgreSQL backends.

## 8. Implementation sequence

### M1 – Baseline characterization

Reproduce:

- The B1 workflow-order defect.
- Existing conflicting-observation behaviour.
- Historical and structured answerability controls.
- Existing exploratory episodic recall.

Record the effective temporal mode, relevant candidate identities, retrieval scores, assessment signals and flags.

Establish which existing safeguards the rejected candidate removed.

### M2 – Temporal interpretation refinement

Implement the smallest coherent distinction between present procedural ordering and historical validity.

Verify interpretation consistency across existing consumers.

Do not release or accept this intermediate change independently of the answerability correction.

### M3 – Episodic answerability refinement

Implement the bounded procedural evidence policy and preserve the unresolved-evidence safeguards.

Run the complete Core and Agent regression matrix.

Reject any candidate that resolves the original B1 reproduction by weakening the existing conflicting-evidence requirement.

### M4 – Candidate freeze

Freeze the accepted implementation before independent integration, benchmark and performance evaluation.

Further cognitive experiments shall require separate review.

## 9. Release scope restrictions

Core 0.20.5 shall not include:

- Activation recalibration.
- Population-dependent scoring changes.
- Candidate IDF experimentation.
- Entity or tag inference redesign.
- Associative retrieval changes.
- New interference or inhibition mechanisms.
- Historical near-duplicate collapse redesign.
- Working-memory ranking changes unrelated to the correction.
- Semantic promotion or authority changes.
- General natural-language inference or contradiction detection.
- Additional LLM dependencies.
- New persistence schemas or migrations.
- Agent-specific cognitive behaviour.

Necessary consequences of the corrected temporal interpretation within existing retrieval mechanisms must be measured and documented.

Unrelated ranking or admission changes are outside scope.

The previously deferred Core 0.21.0 research remains deferred.

## 10. Verification requirements

### 10.1 Core regression

Complete:

- Full Core test suite.
- Focused temporal and answerability tests.
- Semantic correction and withdrawal tests.
- Historical reconstruction tests.
- Admission integrity tests.
- Source-aware metamemory and provenance tests.
- Explicit-use and learning tests.
- Ruff lint and formatting.
- MyPy.
- Supported backend and platform CI.

Reconcile all existing expected failures and known deferred limitations against the published baseline.

Do not silently introduce new expected failures to accommodate the correction.

### 10.2 Agent integration

Use an isolated Agent development candidate with the exact Core 0.20.5 candidate artifact.

The original Agent 0.2.0 distribution and approved installation remain unchanged.

Verify:

- The existing conflicting-proposed-observations regression passes unchanged.
- The B1 observation is retrievable using both original failing cues.
- Returned evidence remains proposed and unverified.
- Core assessment is propagated without reinterpretation.
- Missing knowledge still withholds context and produces no receipt.
- Observation retry remains idempotent.
- Preparation does not record use.
- Explicit-use acknowledgement retains its established behaviour.
- Registry, project scope and event identity remain intact.

Run the complete Agent regression suite, not solely the successful B1 reproduction.

Version-expectation changes shall be isolated from behavioural test changes.

### 10.3 Frozen Bench compatibility

Run paired evaluations of published Core 0.20.4 and the exact 0.20.5 candidate using equivalent Bench inputs and configuration.

Retain existing frozen gold and scoring policies.

A narrowly scoped version allowlist or dependency adjustment is permissible where required, provided it is recorded and identical comparison inputs are maintained.

Review all candidate-specific differences in:

- Retrieved evidence.
- Ordering and activation.
- Temporal interpretation.
- Assessment flags and signals.
- Rendered context.
- Provenance.
- Explicit-use behaviour.
- Persistent-state transitions.

Expected changes must be attributable to the intended correction.

Unexplained or material unrelated regressions block release acceptance.

Do not rewrite frozen results merely to establish a passing candidate.

### 10.4 Demo compatibility

Run applicable Demo compatibility and integration tests against the exact candidate.

Verify that ordinary contextual recall and existing semantic and episodic memory workflows remain supported.

### 10.5 Performance and persistent-state integrity

Retain the accepted Core 0.20.4 performance verification methodology and targets.

Use controlled paired measurements covering:

- Ordinary recall and preparation.
- Present-workflow retrieval.
- Conflicting-evidence assessment.
- Historical retrieval.
- Existing reference-scale subject-scoped preparation.

Retain the existing 50-project, 12,500-observation reference fixture and applicable 2.5-second preparation p95 target.

Record median, p95, maximum, sample counts and environment.

Verify expected output and applicable logical memory-state invariants after every timed operation, outside the timed interval.

Separate read-only preparation from mutating learning and correction operations.

A separate untimed snapshot verification does not replace the per-timed-run state requirement.

Any material performance regression requires explanation and explicit disposition.

## 11. Release and artifact integrity

Prepare an identifiable Core 0.20.5 release candidate from the published baseline and reviewed correction.

Preserve the 0.21.0 research branch and existing history.

Record:

- Exact source revision.
- Production-code differences.
- Package and runtime version agreement.
- Wheel and source distribution hashes.
- Complete regression and CI results.
- Agent, Bench and Demo compatibility.
- Performance and persistent-state evidence.
- Known limitations and outstanding findings.

Validate clean installation from the candidate distributions, including applicable backend extras.

Obtain explicit release approval before final publication.

Following publication, verify distribution hashes, installation and applicable smoke tests.

Never replace the published Core 0.20.4 artifact.

## 12. Agent 0.3.0 handoff

Following verified Core 0.20.5 publication, adopt the release directly into Agent's 0.3.0 development line.

No intermediate Agent 0.2.1 release is required.

| Component | Previous foundation | New development |
|---|---|---|
| Agent runtime | 0.2.0 | 0.3.0 development candidate |
| Core dependency | 0.20.4 | 0.20.5 |
| MCP application contract | 0.2.0 | 0.2.0, if unchanged |

Retain the approved Agent 0.2.0 tag, artifact and dependency lock.

The subsequent Agent adoption assessment shall verify persistent memory continuity, registration and event identity compatibility using disposable copies of existing 0.2.0 project state.

General-purpose customer migration and cross-version downgrade infrastructure are outside the proposed scope.

Resume B1 closure following successful dependency adoption and verification of the previously failing observation retrieval.

Actual cross-host continuity, outstanding Claude Code native checks and deferred multi-host evaluation remain separate Agent acceptance requirements.

## 13. Stopping conditions

This release is a bounded correction, not an open-ended cognitive research milestone.

Stop and obtain design review if:

- The original reproduction cannot be resolved without weakening conflicting-evidence safeguards.
- A solution requires general contradiction inference over unrestricted natural language.
- Existing historical or semantic-slot contracts must change.
- The required assessment evidence is unavailable without substantial retrieval restructuring.
- Material unrelated Bench or Agent regressions remain.
- The correction requires a new public API or persistence schema.

Do not progressively broaden release scope to eliminate every known Core limitation.

If a safe bounded correction cannot be established, preserve the findings and reassess the release scope explicitly.

The rejected candidate must not become a fallback production solution.

## 14. Acceptance checklist

- [ ] Published Core 0.20.4 baseline preserved.
- [ ] Original B1 workflow defect reproduced.
- [ ] Rejected candidate regression characterized.
- [ ] Temporal interpretation corrected.
- [ ] Qualified episodic answerability verified.
- [ ] Existing conflicting-evidence safeguard preserved.
- [ ] Historical, snapshot and semantic-slot semantics preserved.
- [ ] Core admission correction preserved.
- [ ] Full Core regression and backend CI passed.
- [ ] Full Agent integration regression passed.
- [ ] Frozen Bench comparison reviewed.
- [ ] Demo compatibility established.
- [ ] Performance and per-operation state verification passed.
- [ ] Remaining limitations explicitly documented.
- [ ] Candidate artifacts validated and identified.
- [ ] Human release approval obtained.
- [ ] Published distributions verified.

## 15. Documentation deliverables

Create:

`docs/design-temporal-intent-answerability-integrity-0.20.5.md`

`docs/findings/0.20.5-temporal-intent-answerability.md`

Update applicable temporal retrieval and metamemory documentation, release notes and version metadata.

Retain reproducible regression fixtures and consolidated release findings.

Do not alter historical investigation records to represent rejected candidates as successful implementations.

## 16. Conclusion

Core 0.20.5 shall correct the demonstrated conflation of procedural ordering, historical validity and episodic answerability.

Relevant cognitive memory should remain accessible when it appropriately informs a knowledge requirement, without treating unverified evidence as established truth.

Conflicting or insufficient knowledge must remain distinguishable from resolved semantic knowledge.

The correction shall preserve Core's cognitive architecture, existing public contracts and accepted release integrity.

Following successful verification, Core 0.20.5 shall provide the updated foundation for CogKura Agent 0.3.0 Multi-host Alpha.