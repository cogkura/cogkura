# CogKura Core 0.20.4 – Release Scope Resolution and Admission Integrity

**Status:** Proposed final release design  
**Target:** Core 0.20.4  
**Milestone:** M2.1-RS – Release Scope Resolution  
**Classification:** Focused correctness release  
**Supersedes:** Previous M2.1-RS release-scope designs  
**Approved correction:** `01c1de4`  
**Published baseline:** `v0.20.3` / `a31f71e`  
**Reviewed research checkpoint:** `952708a`  
**Next development milestone:** CogKura Agent 0.3 – Cursor Alpha  
**Proposed successor Core release:** 0.21.0 – Cognitive Retrieval and Evidence Integrity

---

## 1. Background

Core 0.20.4 was originally intended to address evidence integrity and answerability following the identification of historical semantic evidence suppression during near-duplicate collapse.

The subsequent implementation exposed broader architectural weaknesses involving:

- Cognitive activation.
- Population-dependent retrieval.
- Effective retrieval cue construction.
- Entity and tag inference.
- Bounded candidate competition.
- Associative retrieval and interference.
- Working-memory selection.
- Evidence delivery and assessment consistency.

Multiple bounded investigations have been completed without establishing an acceptable production scoring correction.

The M2.1-CI investigation reached its defined stopping condition.

However, the investigation established an independently correct admission fix, subsequently approved in commit `01c1de4`.

The release-scope review established that the broader evidence-integrity implementation introduces material retrieval regressions and changes several public contracts consumed by CogKura Agent.

Core 0.20.4 shall therefore be completed as a narrowly scoped admission integrity release.

The broader cognitive retrieval and evidence-integrity research shall be preserved for subsequent development.

### 1.1 Release objective

Deliver, validate and publish Core 0.20.4 containing the approved admission correction while preserving the established behaviour and public contracts of published Core 0.20.3.

Following publication, Core 0.20.4 shall become the stable dependency for continued CogKura Agent 0.3 Cursor Alpha development.

### 1.2 Development sequence

The agreed development sequence is:

```text
Complete Core 0.20.4
        |
        v
Validate and approve release
        |
        v
Publish and verify distributions
        |
        v
Pin Agent to Core 0.20.4
        |
        v
Resume Agent 0.3 Cursor Alpha
        |
        v
Accumulate practical usage evidence
        |
        v
Design Core 0.21.0
```

Agent compatibility validation remains part of Core release acceptance.

Agent feature development shall resume after Core 0.20.4 publication and verification.

Broader Core architectural development shall remain deferred until sufficient additional evidence is available to inform the next release.

### 1.3 Governing principles

The two principles established during the preceding investigations remain authoritative.

**Admission justification must remain valid throughout the applicable admission process.**

**Population-invariant scoring requires population-stable retrieval inputs.**

The first principle is addressed by the approved admission correction.

The second remains a requirement for subsequent cognitive retrieval architecture development.

Core 0.20.4 shall not attempt to resolve the second principle through additional architectural experimentation.

Known unresolved defects remain subject to explicit release disposition.

---

## 2. Reviewed repository state

The repository review established the following revision history.

| Revision | Description |
|---|---|
| `a31f71e` | Published Core 0.20.3 |
| `3cbbbac4` | Original 0.20.4 evidence-integrity implementation |
| `79d2c06` | Bounded retrieval calibration checkpoint |
| `e97e5e58` | Activation consumer integrity investigation |
| `ae24e1b` | Cognitive retrieval architecture review |
| `01c1de4` | Approved admission correction |
| `952708a` | Completed retrieval cue integrity investigation |

At the reviewed checkpoint, `main` was eleven commits ahead of the published `v0.20.3` tag.

Package metadata remained at version `0.20.3`.

The final investigation commit contains findings, reproduction scripts, isolated experimental patches and regression tests.

It does not introduce additional production scoring changes.

The current repository state shall be confirmed before implementation begins.

### 2.1 References

- `docs/design-evidence-integrity-answerability-0.20.4.md`
- `docs/design-retrieval-cue-integrity-admission-0.20.4.md`
- `docs/findings/0.20.4-m21-ci-completion.md`
- `docs/findings/0.20.4-candidate-progress.md`
- `docs/findings/0.20.4-compatibility-review.md`
- `docs/findings/0.20.3-historical-answerability-collapse.md`
- `docs/findings/0.20.4-m21-ca-admission-contract.md`
- `docs/decisions/0.20.4-m21-ar-retrieval-architecture.md`
- `docs/agent-integration-handoff.md`

---

## 3. Explicit release decisions

### RD1 – Admission correction approved

Commit `01c1de4` is independently approved.

Its underlying correction shall be retained in Core 0.20.4.

Application to the published 0.20.3 baseline requires candidate-specific validation.

The existing approval does not automatically extend to substantive modifications of the correction.

### RD2 – Admission integrity is the complete functional release scope

Core 0.20.4 shall consist of:

```text
Published Core 0.20.3
          +
Approved admission correction
          +
Applicable admission regression coverage
          +
Release documentation and metadata
```

No additional evidence-integrity functionality shall be considered for inclusion.

The optional inclusion review from the previous design is removed.

### RD3 – Broader evidence-integrity work deferred

The original 0.20.4 evidence-integrity implementation shall be excluded from this release.

Its implementation, findings and regression evidence shall be preserved for future review.

### RD4 – Cognitive retrieval investigation closed

M2.1-CI shall be closed with partial acceptance and unresolved cue integrity.

No further activation calibration, ranking experimentation or entity inference redesign is authorised for Core 0.20.4.

### RD5 – M2.1c remains unauthorised

Supplementary bounded candidate admission remains deferred.

The earlier architectural prerequisites have not been satisfied.

### RD6 – Preserve development history

The existing development history, findings, expected-failure cases and experimental patches shall remain accessible.

The reduced release shall not be achieved through destructive repository history rewriting.

### RD7 – Complete Core before Agent feature development

Core 0.20.4 shall be validated, approved, published and verified before Agent 0.3 Cursor Alpha feature development resumes.

Agent shall then pin the published Core 0.20.4 release.

### RD8 – Core 0.20.4 becomes the stable Agent baseline

Following publication, Core 0.20.4 shall be treated as the stable cognitive memory dependency for Agent development.

Further Core changes shall require an independently justified defect correction or a separately approved development milestone.

Agent feature requirements shall not automatically reopen Core 0.20.4 development.

### RD9 – Separate publication approval

Approval of this design authorises construction and validation of the reduced release candidate.

Publication, final release tagging and distribution require explicit release approval.

---

## 4. Release composition

### 4.1 Included functionality

| Component | Required disposition |
|---|---|
| Published Core 0.20.3 behaviour | Preserve |
| Admission justification correction | Include |
| Admission cap regression tests | Include |
| Alternative admitted parent controls | Include |
| Independent threshold admission controls | Include |
| Multiple capped parent controls | Include |
| Deterministic inspection controls | Include |
| Usage attribution controls | Include |
| Release documentation | Update |
| Package metadata | Update |
| Distribution validation | Complete |

### 4.2 Excluded functionality

| Component | Disposition |
|---|---|
| Conservative retrieval collapse redesign | Defer |
| Answer-critical working-memory priority | Defer |
| Revised semantic chunk rendering | Defer |
| Delivered-record representation changes | Defer |
| New assessment flags | Defer |
| Revised assessment and delivery semantics | Defer |
| Revised context provenance semantics | Defer |
| Activation-only IDF correction | Rejected experiment |
| Scope-aware ranking correction | Rejected experiment |
| Entity and tag filtering prototypes | Rejected experiments |
| Supplementary candidate competition | Not authorised |

The underlying problems remain documented.

Exclusion does not imply that the existing behaviour is optimal or that the identified limitations have been resolved.

### 4.3 No optional scope expansion

No additional production functionality shall be extracted from the broader research candidate.

Implementation changes are limited to:

- The approved admission correction.
- Necessary compatibility adaptations.
- Associated regression coverage.
- Release preparation.

If another unrelated defect is discovered during validation, document it and establish its release disposition.

Do not automatically expand the release to resolve it.

---

## 5. Rationale for the reduced release

The original 0.20.4 implementation in `3cbbbac4` changes five production modules.

| Module | Principal changes |
|---|---|
| `activation.py` | Conservative collapse |
| `working_memory.py` | Answer-critical priority, chunk rendering and budget selection |
| `memory.py` | Evidence-aware preparation and delivered-context assessment |
| `models.py` | Assessment flags and delivered-record semantics |
| `provenance.py` | Attribution based on represented context |

These changes have meaningful interactions and cannot be assumed to be independently compatible.

### 5.1 Recorded retrieval results

| Scenario | Published 0.20.3 | Full research candidate |
|---|---|---|
| Scale incident top-ten recall | Pass | Fail |
| Scale migration top-ten recall | Pass | Fail |
| Scale historical recall | Pass | Pass |
| Reinforced historical semantic recall | Fail | Improved |
| Distinct contradictory evidence | May be collapsed | Improved |
| Frozen Bench event-to-memory mapping | Proceeds through affected case | Ambiguous mapping |
| Agent compatibility | Published dependency | Adaptation required |

The research candidate improves certain evidence-integrity scenarios while introducing material retrieval and compatibility regressions.

It is therefore unsuitable for the current release.

### 5.2 Agent compatibility

The research candidate introduces three additional assessment flags:

- `budget_constrained`
- `evidence_not_delivered`
- `related_evidence_unresolved`

The existing Agent does not fully account for these assessment flags.

The recorded integration results include a provenance adapter failure involving mixed semantic and episodic chunk members.

A separate synthetic case returned an Agent response indicating available knowledge despite Core reporting undelivered and unresolved evidence.

These changes require a coordinated Core and Agent integration design.

They shall not be introduced through Core 0.20.4.

---

## 6. Repository and branch strategy

### 6.1 Preserve the research checkpoint

Preserve the complete development checkpoint:

```text
952708a3f4253b984ace653bd0f48a96ebd0e2cd
```

Confirm that it remains accessible through a pushed research branch or archival reference.

Suggested branch:

```text
research/0.21.0-retrieval-integrity
```

The exact branch name may follow existing repository conventions.

This branch preserves investigation history and potential future implementation material.

It is not an accepted 0.21.0 production baseline.

### 6.2 Construct a clean release branch

Create a dedicated release branch from:

```text
v0.20.3
```

Confirm that the tag resolves to:

```text
a31f71e222dd231ed9643bc1d1cc109e3e8153dd
```

Suggested release branch:

```text
release/0.20.4
```

Apply the approved admission correction to this baseline.

The resulting commit may have a different identifier from `01c1de4`.

Record its relationship to the original approved correction.

### 6.3 Admission correction compatibility

The source review established that `_merge_semantic_admissions` and its `_episode_by_id` helper are identical between published Core 0.20.3 and the pre-fix architecture review checkpoint.

This supports the feasibility of applying the correction to the published baseline.

It does not replace execution-based validation.

Verify:

- The correction applies cleanly or requires only minimal compatibility adaptation.
- Normal ranking and inspection paths receive equivalent changes.
- Existing slot-based admission remains intact.
- Existing current-path semantic admission remains intact.
- No conservative collapse or experimental scoring changes are introduced.
- Regression test helpers remain compatible with the published baseline.

Any substantive adaptation requires further approval.

### 6.4 Release branch integrity

Compare the release branch directly against `v0.20.3`.

Every changed production file must be attributable to:

- The approved admission correction.
- Necessary compatibility adaptation.
- Release metadata.

Unexpected production changes shall block candidate acceptance.

### 6.5 Main branch and publication workflow

The existing `main` history contains deferred research implementation.

Before publication, establish a non-destructive integration strategy compatible with the repository's release workflow.

The preferred outcome is that the normal production development baseline reflects the released 0.20.4 implementation while the research checkpoint remains separately accessible.

Where release automation requires `main`, use an explicitly reviewed integration or revert sequence.

Verify that the resulting production source matches the validated release candidate.

Do not merge deferred research code into the release merely to reconcile branch histories.

No force-push or destructive history rewriting is authorised.

### 6.6 Future Core development

Core 0.21.0 shall be developed from the accepted production baseline.

The preserved research branch shall supply findings, tests and potential implementation material.

Its production changes shall not be automatically adopted.

---

# 7. Implementation work packages

## RS1 – Repository preservation and release construction

### Objective

Construct a minimal, reproducible release candidate from published Core 0.20.3.

### Required work

1. Confirm the repository and working-tree state.
2. Preserve and verify accessibility of the research checkpoint.
3. Create the reduced-scope release branch.
4. Apply the approved admission correction.
5. Include applicable additional admission regression tests.
6. Review the complete production diff against `v0.20.3`.
7. Record the proposed non-destructive publication and branch integration strategy.

### Acceptance

- Investigation history is preserved.
- The release candidate has an identifiable revision.
- The approved correction is included.
- Rejected experiments are absent.
- Deferred evidence-integrity implementation is absent.
- The release composition is minimal and coherent.

---

## RS2 – Admission correctness validation

### Objective

Validate the approved correction against the exact reduced release composition.

### 7.1 Admission contract

A supporting episode may remain admissible if it:

- Independently satisfies normal admission.
- Has another valid admitted semantic parent.
- Qualifies through another existing admission route.

An otherwise ineligible episode must not remain soft-admitted solely because a semantic parent provided provisional support before being excluded by the applicable admission cap.

This contract applies at the relevant admission boundary.

It does not require every supporting parent to appear in the final rendered working-memory context.

### 7.2 Required regression coverage

| ID | Scenario | Expected behaviour |
|---|---|---|
| RS2-01 | Sole supporting parent survives cap | Supporting episode remains admissible |
| RS2-02 | Sole supporting parent excluded | Unsupported episode excluded |
| RS2-03 | Alternative admitted parent survives | Valid support preserved |
| RS2-04 | Multiple supporting parents excluded | Unsupported episode excluded |
| RS2-05 | Independent normal-threshold admission | Admission preserved |
| RS2-06 | Existing slot-based admission | Behaviour preserved |
| RS2-07 | Existing current semantic admission | Behaviour preserved |
| RS2-08 | Repeated inspection | Deterministic and read-only |
| RS2-09 | Explicit context use | Idempotent attribution |
| RS2-10 | Excluded supporting episode | No unintended use reference |
| RS2-11 | Scope restriction | No admission bypass |
| RS2-12 | Backend parity | Equivalent SQLite and PostgreSQL behaviour |

Reuse the existing regression implementations where possible, including applicable tests from:

- `tests/test_0204_admission_cap_integrity.py`
- `tests/test_0204_admission_cap_backends.py`
- `tests/test_0204_ci_admission_use.py`
- `tests/test_0204_ci_multiple_capped_parents.py`

Import only the investigation helpers necessary for these tests.

### 7.3 Existing acceptance evidence

The exact approved admission revision previously completed:

| Validation | Result |
|---|---|
| Passing tests | 1,117 |
| Skipped tests | 69 |
| Expected failures | 9 |
| Targeted SQLite validation | Passed |
| Targeted PostgreSQL validation | Passed |
| Ruff | Passed |
| Formatting | Passed |
| MyPy | Passed |
| Targeted performance comparisons | Three |

This evidence supports the independently approved correction.

It does not establish acceptance of the newly composed release branch.

### Acceptance

The admission regression reproduces against the published baseline and passes against the reduced release candidate.

Alternative admission routes, diagnostic behaviour, usage attribution and persistent state contracts remain intact.

---

## RS3 – Expected-failure reconciliation and deferral

### Objective

Preserve knowledge of all demonstrated defects while distinguishing pre-existing limitations from release regressions.

### 7.4 Established inventory

The completed investigation records seventeen strict expected-failure cases.

| Responsibility | Cases |
|---|---:|
| Bounded evidence and eligibility | 4 |
| IDF-driven activation and diagnostics | 4 |
| Pairwise ranking | 3 |
| Governed soft-admission stability | 1 |
| Inferred entity cues | 2 |
| Incidental entity and tag cues | 3 |
| **Total** | **17** |

The progression from nine to fourteen and subsequently seventeen reflects additional characterisation coverage.

The absence of later tests from the isolated admission revision does not establish that those defects have been resolved.

### 7.5 Baseline comparison

Evaluate the seventeen known cases against:

1. Published Core 0.20.3.
2. The preserved research candidate where attribution requires it.
3. The reduced Core 0.20.4 candidate.

Reuse existing fixtures or equivalent public-behaviour reproductions.

Where an investigation test depends on candidate-specific implementation details, adapt only the reproduction harness.

Do not change the underlying behavioural expectation.

### 7.6 Disposition record

For every case, record:

- Exact test identifier and parameterisation.
- Protected behavioural contract.
- Published baseline outcome.
- Reduced candidate outcome.
- Whether the behaviour is pre-existing.
- Whether the approved correction affects it.
- Practical impact.
- Proposed target release.
- Deferral approval status.

### 7.7 Deferral policy

A known defect may be proposed for deferral to Core 0.21.0 where:

- It is demonstrably pre-existing or relates solely to excluded functionality.
- The reduced release does not materially worsen it.
- Its practical impact is understood.
- It does not invalidate the admission correction.
- It does not introduce an unacceptable evidence, scope or state-integrity risk.
- Explicit deferral approval is recorded.

A pre-existing defect is not automatically acceptable.

The seventeen cases shall remain preserved and reproducible, whether or not all are included in the narrow release branch's default regression suite.

Do not weaken, delete or silently reclassify investigation assertions.

### Acceptance

- All seventeen cases are accounted for.
- No absence of coverage is treated as resolution.
- No material introduced regression remains.
- Proposed deferrals are explicit and reviewable.

---

## RS4 – Core behavioural compatibility

### Objective

Establish that the reduced release preserves published Core 0.20.3 behaviour outside the approved correction.

### 7.8 Required controls

Validate applicable:

- Episodic retrieval.
- Semantic retrieval.
- Associative retrieval.
- Finance-to-ledger cue inference.
- Existing interference behaviour.
- Retrieval-induced inhibition.
- Forgetting.
- Recorded use.
- Correction and withdrawal.
- Historical reconstruction.
- Working-memory selection.
- Context rendering.
- Metamemory assessment.
- Source provenance.
- Subject and tenant isolation.

Existing public assessment flags and consumer semantics shall remain unchanged.

### 7.9 Mandatory scale evidence

Using the established 12,500-observation fixture, verify:

| Retrieval scenario | Required outcome |
|---|---|
| Project incident | Recovered within top ten |
| Project migration | Recovered within top ten |
| Historical evidence | Recovered within top ten |

These scenarios passed against published Core 0.20.3.

The reduced release shall preserve that behaviour.

### 7.10 Known evidence-integrity limitations

The following limitations shall remain explicitly documented:

- Reinforced episodic memories can suppress applicable historical semantic evidence through near-duplicate collapse.
- Similarity-based collapse can suppress distinct or competing claims.
- Candidate-based assessment does not necessarily describe the evidence actually delivered within a context budget.
- Existing chunk rendering may omit supporting qualifications.
- Existing provenance and usage representations do not fully resolve every distinction between selected and independently rendered evidence.

The admission-only release is not intended to correct these defects.

Do not claim that Core 0.20.4 resolves evidence integrity or historical answerability merely because other retrieval scenarios pass.

Evaluate their continued practical impact and record explicit deferral approval.

Agent must continue respecting Core's conservative missing-knowledge assessment.

### 7.11 Existing bounds

Preserve the established limits.

| Boundary | Limit |
|---|---:|
| Bounded recall evaluation | 10 |
| Preparation candidate pool | 50 |
| Working-memory capacity | 8 |

Do not change activation thresholds or increase retrieval limits to obtain passing results.

### Acceptance

The release candidate preserves established published behaviour outside the intended admission correction.

Any observed difference is attributed and reviewed.

---

## RS5 – Release backend, performance and state validation

### Objective

Complete the applicable release validation against the exact reduced-scope candidate.

### 7.12 Regression and quality gates

Execute the established repository validation commands and supported CI matrix.

Include:

- Full Core regression suite.
- Ruff lint.
- Ruff formatting.
- MyPy.
- Supported Python compatibility.
- Dependency-free base installation.
- PostgreSQL optional dependency installation.

Record actual passed, failed, skipped and expected-failure counts.

The candidate need not produce the same test count as the broader research branch.

Differences in test inventory must be explained.

### 7.13 Backend parity

Validate SQLite and PostgreSQL against the selected release candidate.

Include applicable:

- Normal and soft admission.
- Deterministic recall and inspection.
- Usage attribution.
- Scope isolation.
- Historical and revision integrity.
- Correction and withdrawal.
- Persistent state transitions.
- Supported upgrade scenarios.

Previously completed targeted PostgreSQL checks shall not substitute for the applicable full release gate.

### 7.14 Performance

Retain the established 50-project, 12,500-observation workload and release performance methodology.

Compare published Core 0.20.3 against the reduced release candidate.

Capture applicable:

- Recall latency.
- Context preparation latency.
- Median and p95.
- Logical database reads and writes.
- Candidate volume.
- Memory consumption.
- Persistent revision growth.
- Rendered context size.
- Required evidence recovery.

Retain the established warm context preparation target of p95 below 2.5 seconds for the accepted deployment fixture.

Satisfying that absolute target does not independently establish that an otherwise material performance regression is acceptable.

All other established relative performance requirements remain applicable.

### 7.15 Controlled measurements

The previous admission comparisons showed broadly similar timings, but some exploratory activity overlapped one reference run.

The reduced candidate shall be measured under controlled release conditions.

Avoid competing test and benchmark processes during timed runs.

### 7.16 Per-timed-run state verification

Every accepted timed run must be followed by the established required state verification.

Verify applicable:

- Observation integrity.
- Memory-use transitions.
- Established memory strength.
- Admission-related state effects.
- Revision and historical integrity.
- Provenance.
- Forgetting and interference.
- Scope isolation.
- Absence of unintended persistent mutations.
- Absence of duplicate state transitions.

Independent snapshot-based integrity runs remain supplementary.

They shall not replace the established per-timed-run verification requirement.

### Acceptance

All applicable backend, quality, performance and state-integrity gates pass against the exact release candidate.

---

## RS6 – Bench, Agent and Demo compatibility

### Objective

Establish that Core 0.20.4 provides a stable integration foundation for its consumers.

This work package concerns release compatibility validation only.

It does not resume Agent feature development.

### 7.17 CogKura Bench

Re-execute the applicable frozen benchmark suite against the reduced candidate.

The broader research candidate introduced an ambiguous event-to-memory mapping in:

```text
transient_interference_v2/cogkura-interference
```

The affected use event is:

```text
v2-use-jenkins
```

The ambiguity arises when a single event maps to multiple retained Core memory representations.

Published Core 0.20.3 proceeds through this case.

The reduced candidate is expected to preserve that behaviour because the conservative collapse changes are excluded.

This must be demonstrated.

Existing unapproved frozen benchmark differences remain subject to review.

Do not:

- Change frozen gold to accommodate the candidate.
- Select an arbitrary memory representation.
- Reinforce every matching memory without an approved interpretation.
- Treat completion of the previously ambiguous case as proof that all Bench requirements pass.

### 7.18 CogKura Agent

Validate the current Agent against the exact Core release candidate in an isolated compatibility environment.

Reuse the existing Agent integration and historical feasibility scenarios.

Cover applicable:

- Observation ingestion.
- Project identity and subject isolation.
- Context preparation.
- Assessment interpretation.
- Provenance.
- Correction and withdrawal.
- Explicit context use.
- Idempotent usage.
- Restart and persistence.
- MCP integration contracts.

The reduced release shall preserve the published Core assessment interface.

It shall not introduce the three assessment flags from the research candidate.

The known historical-answerability limitation must remain visible in Agent validation.

Do not claim that the admission correction resolves that limitation or completes Cursor Alpha acceptance.

### 7.19 Agent development sequencing

The existing Agent dependency shall remain pinned to published Core 0.20.3 until Core 0.20.4 has been published and verified.

Candidate compatibility tests may temporarily install the exact validated candidate distribution in an isolated environment.

These tests shall not change the committed Agent production dependency.

Agent 0.3 feature development remains paused during Core release completion.

After publication and verification:

1. Update Agent to the published Core 0.20.4 dependency.
2. Update the Agent dependency lockfile.
3. Re-run applicable integration tests.
4. Record the accepted Core dependency upgrade.
5. Resume the existing Agent 0.3 Cursor Alpha development roadmap.

No further Core architecture investigation is required before resuming Agent development once these conditions are satisfied.

### 7.20 CogKura Demo

Execute applicable existing Demo compatibility checks.

Confirm that the admission correction does not introduce material regressions in demonstrated retrieval and context preparation scenarios.

No new Demo features are required.

### Acceptance

- Frozen Bench results have an accepted disposition.
- Agent compatibility is established against the release candidate.
- Demo compatibility is established.
- Known limitations are documented.
- No consumer workaround conceals a Core regression.
- No premature Agent dependency or feature change is introduced.

---

## RS7 – Release preparation, approval and publication

### Objective

Complete and publish an independently validated Core 0.20.4 release.

### 7.21 Release identity

**Core 0.20.4 – Admission Integrity**

The release shall be described according to the functionality actually included.

### 7.22 Release documentation

Update applicable:

- CHANGELOG.
- Roadmap.
- Admission behaviour documentation.
- Agent integration handoff.
- Known limitations.
- Release findings.
- Deferred architecture work.

The changelog shall distinguish:

- Fixed admission behaviour.
- Preserved public contracts.
- Known unresolved limitations.

Do not describe deferred evidence-integrity work as shipped functionality.

### 7.23 Distribution preparation

Prepare the release version metadata following the existing release process.

Build the candidate wheel and source distribution.

Validate:

- Installation from the built artifacts.
- Package metadata.
- Public imports.
- Applicable base and PostgreSQL extras.
- Required source files.
- Artifact contents.
- Release hashes.

Record the exact validated release candidate revision and distribution hashes.

The final publication source must correspond to the validated candidate.

If publication preparation changes the production source or distribution contents, repeat the applicable validation.

### 7.24 Release approval gate

| Gate | Required outcome |
|---|---|
| Repository history | Preserved |
| Release composition | Approved |
| Admission correction | Included and validated |
| Known expected failures | Reconciled |
| Deferred defects | Explicitly approved |
| Material introduced regressions | None |
| Full Core regression suite | Pass |
| Quality and CI gates | Pass |
| SQLite and PostgreSQL | Applicable parity established |
| Performance | Release gate satisfied |
| Per-timed-run state verification | Complete |
| Bench | Accepted disposition |
| Agent candidate compatibility | Established |
| Demo compatibility | Established |
| Distribution artifacts | Validated |
| Production branch strategy | Reviewed |
| Publication approval | Explicitly granted |

No publication, final release tagging or GitHub release creation is authorised before explicit approval.

### 7.25 Publication

Following release approval:

- Complete the approved non-destructive repository integration.
- Create the final release tag `v0.20.4`.
- Publish Core 0.20.4 through the established release workflow.
- Publish the corresponding release notes.
- Confirm publication has completed successfully.

### 7.26 Post-publication verification

Verify:

- The published package version is `0.20.4`.
- The release tag identifies the accepted source revision.
- Published distribution hashes match the approved artifacts.
- The published package installs successfully in a clean environment.
- Public imports and applicable extras remain functional.
- A focused admission regression smoke test passes against the published distribution.
- The release documentation accurately describes the shipped functionality.

Publication alone is not sufficient to establish completion.

Core 0.20.4 shall be considered complete only after post-publication verification succeeds.

### Acceptance

Core 0.20.4 is explicitly approved, published and verified.

The release is ready to become the stable CogKura Agent dependency.

---

## 8. Revised milestone dispositions

| Original milestone | Revised disposition |
|---|---|
| M1 – Characterisation | Preserve findings |
| M2 – Safe collapse | Defer |
| M2.1 – Cognitive retrieval | Close investigation cycle; defer unresolved work |
| M2.1c – Candidate competition | Unauthorised |
| M3 – Evidence-aware selection | Defer |
| M4 – Assessment and delivery | Defer |
| M5 – Provenance and usage | Defer broader changes; preserve admission-related correctness |
| M6 – Validation | Replace scope with admission-focused release validation |
| CA1 / CI1 – Admission integrity | Approved; validate in reduced candidate |
| M2.1-RS | Complete revised release design |

Deferral changes the implementation responsibility and target version.

It does not establish that the original problems have been resolved.

---

## 9. CogKura Agent development handoff

### 9.1 Prerequisites

Agent 0.3 Cursor Alpha development shall resume when:

- Core 0.20.4 is published.
- Published distribution verification is complete.
- Known Core limitations are documented.
- The Agent dependency upgrade is validated.

### 9.2 Stable dependency

Agent shall pin:

```text
cogkura==0.20.4
```

The dependency shall remain stable throughout the planned Cursor Alpha development unless a separately approved Core correction is necessary.

Do not depend on the preserved Core research branch or unpublished experimental revisions.

### 9.3 Resume the existing roadmap

Continue the approved Agent 0.3 Cursor Alpha roadmap.

The release of Core 0.20.4 does not require a redesign of the Agent roadmap.

Previously established Agent requirements remain applicable.

### 9.4 Known Core limitations

Agent development shall account for the explicitly accepted limitations of Core 0.20.4.

In particular:

- Relevant evidence may remain outside bounded retrieval results.
- Historical semantic evidence may be suppressed by existing collapse behaviour.
- Effective retrieval cues may be affected by population-dependent inference.
- Candidate assessment and delivered evidence are not always equivalent.
- Existing cognitive retrieval behaviour is not yet population-invariant.

Agent must not present incomplete evidence as established knowledge.

Known limitations shall be recorded in evaluation findings rather than concealed through unsupported host-side inference.

This handoff does not waive any existing Agent Alpha acceptance criterion.

### 9.5 Handling newly discovered Core defects

Where Agent development identifies a possible Core defect:

1. Reproduce the behaviour.
2. Establish whether it is a Core or Agent responsibility.
3. Record the affected retrieval intent and evidence.
4. Compare against the accepted Core baseline.
5. Determine its practical impact.
6. Assign an explicit disposition.

Minor or non-blocking architectural limitations should normally inform Core 0.21.0.

A material correctness, security, isolation or persistent-state defect may justify a separately approved Core patch.

Do not automatically reopen the broader Core architecture investigation.

### 9.6 Empirical evidence

Agent development should collect appropriate evidence concerning:

- Actual retrieval success and failure.
- Historical answerability.
- Entity and tag ambiguity.
- Subject-scoped memory growth.
- Repeated context preparation.
- Context usefulness and token efficiency.
- Associative retrieval.
- Correction and withdrawal.
- Longitudinal memory behaviour.

Evaluation evidence should be reproducible and privacy-conscious.

No real customer or private project content needs to be retained in public research findings.

The purpose is to establish which cognitive retrieval improvements have demonstrated practical value.

---

## 10. Proposed Core 0.21.0 roadmap

**Core 0.21.0 – Cognitive Retrieval and Evidence Integrity**

The successor milestone shall consolidate the unresolved architectural work rather than continue the previous sequence of calibration extensions.

### 10.1 Proposed scope

| Area | Responsibility |
|---|---|
| Cue construction | Justified entity, tag and contextual expansion |
| Population stability | Stable effective retrieval inputs |
| Activation | Defensible cognitive accessibility |
| Admission | Preserve governed normal and soft admission |
| Ranking | Stable relative ordering under unrelated growth |
| Association | Preserve meaningful inference and spreading activation |
| Interference | Preserve established cognitive competition |
| Bounded retrieval | Address crowding without unsupported suppression |
| Safe collapse | Preserve distinct evidence and established equivalence |
| Working memory | Evidence-aware contextual selection |
| Metamemory | Assessment and delivered-evidence consistency |
| Provenance | Accurate representation and use attribution |

This represents a proposed architectural direction rather than a commitment to implement every item in a single release.

The final scope shall be determined from the preserved research and additional empirical evidence.

### 10.2 Preserve research material

The research checkpoint shall retain:

- Seventeen known expected-failure cases.
- Original historical answerability reproductions.
- Conservative collapse implementation.
- Rejected calibration experiments.
- Cue-construction probes.
- Interference attribution findings.
- Backend and performance evidence.
- Architecture decision records.
- Agent and Bench compatibility findings.

The preserved implementation is research material.

Individual components shall be reviewed before incorporation into subsequent production architecture.

### 10.3 Evidence-driven development

Future Core development shall increasingly be informed by practical usage through Agent, Bench and Demo.

Synthetic regression fixtures remain valuable correctness controls.

However, they should not be the sole basis for indefinite scoring calibration.

Prioritise demonstrated product limitations over speculative cognitive improvements.

### 10.4 Separate authorisation

Core 0.21.0 implementation is not authorised by this design.

The next Core architecture design shall follow:

1. Completion of Core 0.20.4.
2. Resumption of Agent 0.3 development.
3. Collection of sufficient additional evidence to justify the proposed improvements.
4. Explicit approval of the next Core development scope.

No fixed number of Agent releases or arbitrary quantity of evidence is prescribed.

The decision to resume broader Core work shall be made when the additional evidence is sufficient to inform a meaningful architectural direction.

---

## 11. Bounded implementation policy

Core 0.20.4 shall consist of one focused release construction, validation and publication cycle.

### 11.1 Permitted work

- Repository history preservation.
- Release branch construction.
- Application of the approved admission correction.
- Minimal compatibility adaptation.
- Existing regression execution.
- Expected-failure attribution.
- Backend and performance validation.
- Consumer compatibility validation.
- Documentation and artifact preparation.
- Approved publication and verification.

### 11.2 Prohibited expansion

- Additional evidence-integrity functionality.
- New activation calibration.
- Replacement ranking formulas.
- Entity or tag inference redesign.
- Broad safe-collapse redesign.
- New assessment architecture.
- Broader working-memory redesign.
- New cognitive mechanisms.
- New persistence infrastructure.
- Increased retrieval limits.
- Additional architectural investigation milestones.

### 11.3 Stopping conditions

**Successful candidate**

The admission-focused release satisfies its applicable correctness, compatibility and operational gates.

Stop implementation and request release approval.

**Compatibility failure**

The approved correction cannot be applied safely to the published baseline without substantive changes.

Stop and request explicit review.

**Validation failure**

The reduced candidate introduces a material regression or cannot satisfy its applicable release requirements.

Resolve only defects directly attributable to the included correction or necessary release preparation.

If resolution requires broader architecture work, retain the release blocker and request explicit review.

**Successful publication**

The approved package has been published and its distribution artifacts verified.

Close Core 0.20.4 and proceed to the Agent dependency upgrade.

Do not continue Core implementation merely because future improvements have been identified.

---

## 12. Completion evidence

Produce a consolidated release findings document:

`docs/findings/0.20.4-release-scope-resolution.md`

Record:

- Preserved research checkpoint and reference.
- Release branch and exact candidate revision.
- Approved admission correction and application details.
- Production diff against `v0.20.3`.
- Included and excluded functionality.
- Admission regression results.
- Disposition of all seventeen known expected-failure cases.
- Known evidence-integrity limitations.
- Full-suite and quality results.
- SQLite and PostgreSQL validation.
- Controlled performance measurements.
- Per-timed-run state verification.
- Frozen Bench findings.
- Agent compatibility results.
- Demo compatibility results.
- Package validation and hashes.
- Production branch disposition.
- Proposed Core 0.21.0 scope.
- Remaining release blockers, if any.
- Explicit release approval decision.
- Final release tag.
- Published distribution hashes.
- Post-publication verification results.
- Agent handoff requirements.

Prefer a single consolidated findings document over additional overlapping investigation notes.

---

## 13. Definition of done

### 13.1 Release candidate ready for approval

The Core 0.20.4 candidate is ready for publication approval when:

- Existing development history is preserved.
- A clean release candidate is constructed from published Core 0.20.3.
- The approved admission correction is included.
- Admission justification remains valid throughout the applicable admission process.
- Existing normal and soft-admission behaviour is preserved.
- All applicable admission regressions pass.
- All seventeen known expected-failure cases have explicit dispositions.
- Known evidence-integrity limitations have explicit dispositions.
- No material introduced retrieval regression remains.
- Existing public Core contracts are preserved.
- Applicable SQLite and PostgreSQL requirements pass.
- Full release performance and state-integrity gates pass.
- Bench, Agent and Demo compatibility are established.
- Deferred defects and functionality are documented and approved.
- Distribution artifacts are validated.
- The production branch strategy is reviewed.
- Core 0.21.0 has an explicit proposed direction.

Reaching this state does not itself authorise publication.

### 13.2 Core 0.20.4 complete

Core 0.20.4 is complete when:

- Publication has received explicit approval.
- The final production revision and release tag are established.
- Core 0.20.4 has been published.
- Published distribution hashes have been verified.
- Installation from the published artifacts succeeds.
- Applicable post-publication smoke tests pass.
- Release findings and known limitations are finalised.
- The stable Agent dependency is available.

### 13.3 Agent development resumed

Following Core completion:

- Pin Agent to `cogkura==0.20.4`.
- Update the dependency lockfile.
- Complete applicable dependency compatibility checks.
- Resume Agent 0.3 Cursor Alpha development.

The Agent's own implementation, evaluation and release gates remain governed by its separate design.

---

## 14. Conclusion

Core 0.20.4 shall be a focused admission integrity release.

It shall deliver an independently approved correctness improvement while preserving the established retrieval, assessment and integration behaviour of published Core 0.20.3.

The extensive cognitive retrieval and evidence-integrity investigations remain valuable and shall be preserved for subsequent development.

No further architectural experimentation or optional functionality is required within the current release.

Core 0.20.4 shall be completed, published and verified before resuming CogKura Agent feature development.

Agent shall then provide a practical environment in which to evaluate CogKura's existing cognitive capabilities and accumulate evidence for future Core improvements.

The objective is a defensible release, a stable integration foundation and a more empirical approach to subsequent cognitive development.

Correctness remains mandatory.

Perfection is not a release requirement.