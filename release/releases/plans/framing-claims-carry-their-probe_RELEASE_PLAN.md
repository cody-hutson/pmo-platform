---
title: Release Plan — framing-claims-carry-their-probe
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor; the number binds only at the Stage-12 atomic claim)
milestone: framing-claims-carry-their-probe
release_class: routine
reversibility: CHEAP / Confidence HIGH — text on one branch, one pull request and one merge
---
# Release Plan — `framing-claims-carry-their-probe`

**Milestone:** `framing-claims-carry-their-probe` (milestone 427). One card: **#7964** — a measured claim in an epic's framing carries its probe and its denominator, and one that does not is flagged before triage. Epic: #7540.

**Baseline SHA (Stage 4):** `6ecc4f99ff48dff7a4e59aead56bd82077bca42e` (`origin/main`, 2026-12-22, Tuesday). The release branch is cut from the same commit.

> **Provenance.** Transcribed at Engineering Commit 0 from the Stage 4 comment on planning sub-task #9856, as amended by the plan approval recorded there (2026-12-22) and by the Stage 5 ruling on #9858. Where they differ, the later record wins, and § Deviation Log names each change. The Phase A0 re-review rows stay on #9856: they are evidence for the plan, not plan content. The plan's second approval item is not carried, because the approval record settled it.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — a recorded determination (D-Version): a protocol-text change and a reference-document update both read minor. The next free number is v7.04, for display only. It binds at the Stage-12 atomic claim |
| **Date Created** | 2026-12-22 (Tuesday) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Approved |
| **Branch** | `release/framing-claims-carry-their-probe` |
| **PR** | none yet (the hub opens it) |
| **Milestone** | `framing-claims-carry-their-probe` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-22, domain: governance }`

**Commit-0 survival set:** `domain_practice` label · File Change Matrix · Cross-Issue Acceptance Criteria (none, stated) · Verification Plan · version placeholder in the Header · Stage Applicability Matrix · Release Class · Implementation Sequence · baseline SHA.

## Release Outcome Statement

**AFTER** — When an epic is framed through intake-desk, each measured claim in its framing carries its probe and its denominator, and a claim without them is flagged before triage.

**BEFORE** — The platform's probe-validity obligations (review-discipline § 8.1) are not delivered at intake, so framing measurements are corrected only at Solutioning, as in the measured instance where 5 of 23 became 3 and 22 inbound references became 32.

**Actor(s):** intake-desk rendering an epic framing; the Stage-2 triage reader. **Success Indicator:** the next epic framed through intake carries no measured claim without its probe (#7540 signal 4, sampled).

**Limb owners:** each measured claim carries its probe and denominator → #7964 · a claim without them is flagged before triage → #7964

## Scope

### Issues Included

| # | Issue | Title | Priority | Size | Labels |
|---|-------|-------|----------|------|--------|
| 1 | #7964 | Measured claims in an epic's framing carry their probe and denominator | P3 | L, 8 points | `improvement`, `type:story`, `project:knowledge-corpus`, `cluster: process-protocol` |

The size moved from M to L at the plan gate. The rubric counts every tracked file a change modifies and exempts release records, packages and mirrors. That count is 8.

### Dependency Graph

| Position | Issue | Priority | Status | Dependencies (in-release) | Edge Type |
|---|---|---|---|---|---|
| 1 | #7964 | P3 | bundled | (none — root) | — |

#### Artifact Relationship Graph

No typed artifact relationships — the bundle has no native or body dependency edge, and its one added file is this plan.

Outside the release: #7964 coordinates with #7186 (soft; it should cite § 8.4 for plain counts, not restate it), and shares `core/disciplines/discovery-discipline.md` with #7960 (§ 4.3; open, in no milestone). Neither blocks.

### File Change Matrix

```
release/releases/plans/framing-claims-carry-their-probe_RELEASE_PLAN.md  ADD
core/disciplines/review-discipline-principles.md  EDIT
core/disciplines/discovery-discipline.md  EDIT
operations/skills/intake-desk/SKILL.md  EDIT
operations/skills/intake-desk/references/elicitation-loop.md  EDIT
core/standards/gate-efficacy-standard.md  EDIT
core/process-catalog/engineering-harness/flip-gate-to-enforce.md  EDIT
core/process-catalog/engineering-harness/graduate-gate-modes.md  EDIT
core/process-catalog/engineering-harness/review-warn-log-drains.md  EDIT
packages/intake-desk.skill  EDIT
packages/intake-desk.skill.sha256  EDIT
```

No row is conditional. No new executable, schema, eval or decision record. The skill's `version:` line is bound in the last pre-merge commit, with the package rebuilt again (Deviation Log row 7).

| File | Why it changes |
|---|---|
| `review-discipline-principles.md` | § 8.4: the actor-boundary note names the new delivery surfaces (AC-2); the asymmetry paragraph covers a plain count (AC-3) |
| `discovery-discipline.md` | § 4.5 cites the probe-validity obligations (AC-4) |
| intake-desk `SKILL.md` | Mode A step 4 cites PV-0 to PV-3 (AC-1) |
| `elicitation-loop.md` | The rule itself, in § The 5-test rule (AC-5) |
| `gate-efficacy-standard.md` | A new prose-declared rule with no runner owes a register row; one history row goes with it |
| the three catalog pages | The new register row moves ten line numbers they cite. A tool rewrites them |
| the package pair | Rebuilt from the edited skill |

Read, not edited:

```
core/rules/decision-time-adherence.md  READ
release/ADRs/ADR-144-g1-03-admits-a-second-evidence-shape.md  READ
core/standards/evidence-grounding-standard.md  READ
operations/skills/intake-desk/references/output-contract.md  READ
operations/skills/intake-desk/references/type-map.md  READ
release/references/how-to/hub-spoke-bridge.md  READ
```

### File Contention Map

No file contention detected: one card, one writer. No rename, move or delete is in scope, so the structural sub-audit has no subject. Overlap with other releases is under § In-Flight Release Roster.

### Cross-Milestone Dependency Validation

N/A — enumerated over native blocked-by and blocking links and the body's Dependencies section on #7964; no dependency edge is present, so there is nothing to validate.

### Exclusions

- #7540's axis-coverage work (milestone 430, `epic-framing-states-axis-coverage`): the same epic, a different capability, run after this release.
- #7186 and #7960: coordination only.
- `core/rules/decision-time-adherence.md`: widening its zero-claim checkpoint would widen the obligation, and #7186 owns that file.

## Implementation Sequence

One branch, one Stage 6 writer, each commit pushed as it lands.

| Commit | Content |
|---|---|
| 0 | This plan |
| 1 | `review-discipline-principles.md` § 8.4, both notes; `discovery-discipline.md` § 4.5 |
| 2 | Inside a pmo-skill-editor session: `elicitation-loop.md` and `SKILL.md` step 4. Package rebuilt with `build-skill-packages.sh intake-desk` |
| 3 | The register row and its history row; then the three catalog pages, rewritten by `build-process-catalog.py anchors resolve --write` |

The rule text lands before the skill that cites it. The exact wording is in the Stage 5 ruling on #9858.

### Agent-Editability Read

Tier-0 arms, quoted from `core/hooks/block-autonomy-ceiling.sh` at `6ecc4f99f`:

```
"${PRIMARY_ROOT}/CLAUDE.md"
"${PRIMARY_ROOT}/projects/CLAUDE.md"
"${PRIMARY_ROOT}/pmo-platform/CLAUDE.md"
"${PRIMARY_ROOT}/pmo-platform/"*"/CLAUDE.md"
"${PRIMARY_ROOT}/pmo-platform/OPERATIONS.md"
"${PRIMARY_ROOT}/pmo-platform/"*"/OPERATIONS.md"
"${PRIMARY_ROOT}/pmo-platform/RELEASE_PROTOCOL.md"
"${PRIMARY_ROOT}/pmo-platform/"*"/RELEASE_PROTOCOL.md"
"${PRIMARY_ROOT}/.claude/settings.json"
"${PRIMARY_ROOT}/.claude/hooks/"*
"${PRIMARY_ROOT}/.claude/rules/"*
```

Second stage, by file name: `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`. No path in the matrix matches either stage.

Skill gate, quoted from `core/hooks/block-skill-direct-edit.sh`: `SKILL_SCOPE_RE='(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$'`. Arming key: `skill_discipline_migrated_v10_2: true` in the skill's `SKILL.md`. intake-desk does not carry it, so the hook does not arm. The skill-edit discipline still applies. The exemption list resolves, has 2 lines and does not name intake-desk (read at Stage 4).

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #7964 | the two discipline files, the register, this plan | no | no | unconstrained | sanctioned-session-required | Stage 6 spoke |
| #7964 | `operations/skills/intake-desk/SKILL.md`, `operations/skills/intake-desk/references/elicitation-loop.md` | no | path matches; hook not armed | sanctioned-session-required, by the skill-edit discipline | sanctioned-session-required | Stage 6 spoke inside a pmo-skill-editor session |
| #7964 | the three catalog pages, `packages/intake-desk.*` | no | no | unconstrained | sanctioned-session-required | Stage 6 spoke, generated by their tools |

Result: 0 floored, 2 paths in a skill session.

## Stage Applicability Matrix

| Issue | T1 new file | T2 skill logic | T3 structural | T4 multi-approach | T5 governance files | T6 blast radius | Verdict |
|---|---|---|---|---|---|---|---|
| #7964 | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | **ACTIVATE** — it changes what a skill does |

| Stage | #7964 | Spokes | Note |
|---|---|---|---|
| 5 Solutioning | APPLY | 1 | Wording of the trigger, the flag and the register row |
| 5 adversarial review | APPLY | 1 | Paired with every Stage 5 spoke by rule |
| Collective Review | N/A | 0 | Needs two or more cards |
| 6 Engineering | APPLY | 1 | Single writer |
| 7 Dev Testing | APPLY, runs for real | 1, plus short readers | Fresh readers follow the branch's skill files |
| 8 QA | APPLY, runs for real | 1, plus short readers | A different fresh reader |
| 9 Plan Review | APPLY, Standard depth | hub and operator | |
| 10–11 | compressed into 9 | 0 | git-native |
| 12 Execute | APPLY | 1 | Includes the two literal AC-5 runs after the deploy |
| 13 Close | APPLY | 1 | |

Seven spokes from Stage 5 to close. The readers are short sessions the hub launches.

## Release Class

**D-ReleaseClass: `routine`**, as the milestone declares. Triggers (b), (c) and (d) fire: every edited file has at least three earlier release touches, no file is added beyond the plan, and no architectural decision goes to the operator. Trigger (a) stopped holding when the size moved to L; one firing trigger is enough. Posture: Standard engagement, Standard Stage 9 review.

## Operator Decisions

Rendered 2026-12-22 (Tuesday) at the plan gate and recorded on #9856.

| Decision | Outcome | By |
|---|---|---|
| Plan and Outcome Statement | Approved; #7964 carried | operator |
| Size M to L, and the milestone's `Limb owners` line | Approved | operator |
| AC-5's passing example | Needs no added control line: a non-zero result of the same search, stated in the same claim, is the control | hub, by rule; shown to the operator |

| Gate | Determination |
|---|---|
| **D-Version** | Bump class minor, a recorded determination. Next free v7.04, display only; binds at the Stage 12 claim |
| **D-ReleaseClass** | `routine`, a recorded determination |
| **D-C Branch Topology** | SINGLE: one branch, one pull request, one merge |
| **D-Concurrency Posture** | P0, serial: one writer, one card |
| Decision record | None owed. No contested structure; ADR-144 already admits probe records in issue bodies |

## In-Flight Release Roster

Baseline `6ecc4f99f`. Heads read again at Commit 0, 2026-12-22.

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `context-surfaces-scope-by-organization` | #9846, draft | `f0974e1c9` | UNRESOLVABLE (left to its Stage 9) | v7.03, on one skill | UNRESOLVABLE | none, of 56 files |
| `cross-organization-writes-are-caught` | #9867, draft | `d7f48187c` | major recorded, minor proposed | v8.00 provisional | v8.00, or v7.04 if minor | `gate-efficacy-standard.md` and the three catalog pages, of 100 files |
| `plan-verifier-never-passes-unread-rows` | none | `91788ca09` | minor | v7.03, display only | v7.04 | none, of 18 files |

Milestone 316 (`note-resolver-and-corpus-lint`) had no branch at Stage 4, and its cards show no overlap. Milestone 430 is not in flight and will edit intake-desk's `SKILL.md` and the register, so it runs after this one.

**Merge order with #9867.** No ordering is needed. Both add a version-history row after the same last line of the register, so whichever merges second expects a conflict there. It keeps both rows and re-runs `build-process-catalog.py anchors resolve --write`.

## Risk Register

| # | Risk | Rating | Mitigation · owner |
|---|---|---|---|
| R1 | Over-firing: the desk flags targets, sizes or child counts, and people stop reading the flag | MODERATE | The skip list in the rule, one line per source and gap, and near-miss runs at Stage 8 · Stage 5, Stage 8 |
| R2 | The flag becomes a sixth test or blocks filing | MODERATE | The rule says it changes no T1–T5 result, and AC-5 grades that · Stage 5 |
| R3 | The instruction is present but not followed, because prose has no runner | MODERATE | Repeated fresh-reader runs with a baseline; the register row records the gap · Stage 7 |
| R4 | A pre-merge reader picks up the installed intake-desk, not the branch | MODERATE | Readers get exported files at neutral paths and use no skill. Nothing deploys before Stage 12 · hub |
| R5 | A sibling merges first and moves the register, its history tail and the catalog line numbers | LOW | Re-sync, keep both rows, re-run the resolver · hub, Stage 12 |
| R6 | The new § 8.4 sentences read as contradicting the next one, which names control arms in the false-alarm direction | LOW | The text says a count of wrong things still owes them; a reader confirms THREE matches its list, because § 8.4 is fenced and the stated-count check cannot see it · Stage 7 |
| R7 | The AC-5 run after the deploy fails | LOW | AC-5 is then not met, #7964 stays open, and the text is corrected forward · Stage 12, Stage 13 |

## Delivery Strategy

| Aspect | Decision |
|--------|---------|
| **Implementation approach** | Sequential, one writer |
| **Commit strategy** | The four commits in § Implementation Sequence |
| **Review approach** | One pull request for the release |
| **Sync** | Merge `main` before the pull request opens, and again before the merge if it moved |
| **Skill edits** | Inside a pmo-skill-editor session, with the audit trailer on the commit; package built by its tool |
| **Deployment mechanism** | Git merge, then the Stage 12 skill deploy |
| **Publication hold** | no |
| **Forbidden locally** | Sandboxed install or update runs, and any deploy before Stage 12 |

## Cross-Issue Acceptance Criteria

None declared — enumerated over pairs of cards in the release; a single-card release has no pair to test.

## Verification Plan

### Per-Issue Verification

`ac_baseline: { #7964: 5, read_at: 6ecc4f99ff48dff7a4e59aead56bd82077bca42e }`

| Issue | AC | Verification Method | Expected Result |
|-------|----|-------------------|----------------|
| #7964 | AC-1 | `grep -c -F 'PV-0' operations/skills/intake-desk/SKILL.md` at least 1 [READER-GRADED — the citation sits in Mode A step 4, covers PV-0 to PV-3 for measured claims in a framing, and restates none of their text] | at least 1. Baseline 0 |
| #7964 | AC-2 | `grep -c -F 'intake-desk' core/disciplines/review-discipline-principles.md` at least 1 [READER-GRADED — it is named in the actor-boundary note as a surface that delivers the discipline] | at least 1. Baseline 0 |
| #7964 | AC-3 | `grep -c -F 'stay zero-direction' core/disciplines/review-discipline-principles.md` at least 1 [READER-GRADED — the asymmetry paragraph says a plain non-zero count offered as evidence carries PV-0 and PV-1, and "THREE clauses" still matches its own list] | at least 1. Baseline 0 |
| #7964 | AC-4 | `grep -c -F 'PV-1' core/disciplines/discovery-discipline.md` at least 1 [READER-GRADED — the citation sits in § 4.5] | at least 1. Baseline 0 |
| #7964 | AC-5 | `grep -c -F 'not a sixth test' operations/skills/intake-desk/references/elicitation-loop.md` at least 1 [READER-GRADED — Stages 7 and 8 grade only the runs before the merge: unprobed variant flagged in every run, probed variant flagged in none, baseline unflagged, near-misses unflagged. The literal pair on the installed skill, after the deploy, belongs to Stage 12, and the criterion is not met until it passes] | at least 1. Baseline 0 |

**AC-5 run set.** The fixtures and the reader prompt are in the Stage 5 design on #9858, with the grading changes in the ruling there.

| Reading | When | Runs | Must show |
|---|---|---|---|
| `main`'s skill files, unprobed variant | Stage 7 | 2 | no flag |
| Branch files, unprobed variant | Stage 7 | 3 | flag in every run |
| Branch files, probed variant | Stage 7 | 3 | `Measured claims: 1 checked, 0 flagged` in every run |
| Branch files, four fixtures: (1) near-miss, an epic with a target and a child count; (2) near-miss, a story with a bare count; (3) an epic with an all-clear and a plain absence; (4) a second check of an already written item | Stage 8 | 1 each | (1) and (2) no flag; (3) `missing: control` on the all-clear only, and one `Absence taken as stated` line; (4) the claim counted as flagged, with no new flag line |
| Installed skill, both variants | after the Stage 12 deploy | 1 each, fresh sessions | flag on the unprobed one, none on the probed one |

An `Absence taken as stated` line, the hidden total and a total line are not flags.

The six Stage 7 runs on the branch text are repeated on the corrected text (§ Deviation Log, row 5). The two runs on `main` stand, because that text has not moved.

On the wording of § Deviation Log, row 6, fixture (1), the epic with a target, runs three more times, and fixture (3), the epic with an all-clear, runs once more. No `Absence taken as stated` line may quote a sentence that does not itself say something is missing.

### Release-Level Verification

| Verification Method | Expected Result |
|---|---|
| `grep -c -F 'epic-framing-measured-claims' core/standards/gate-efficacy-standard.md` at least 1 | at least 1. Baseline 0; 2 as designed, the register row and its history row |
| `git diff --name-only origin/main...HEAD -- core/rules/decision-time-adherence.md` expect 0 | expect 0. Control: the same command on `core/disciplines/review-discipline-principles.md` returns 1 |
| [DEFERRED — graded at Stage 7 by running Check 63 and the catalog citation check, which the plan verifier does not run] | Check 63 finding set unchanged by the edit; citations `moved=0` |

Package freshness, doc links, reference durability, the issue-reference gate and the full suites run on CI.

## Rollback Strategy

| Scope | Method |
|---|---|
| #7964, whole release | Revert the merge commit and redeploy intake-desk. No data moves, and the version tag stays |
| A wording defect found after the merge | Correct it forward on a new branch |

`[CHEAP · confidence: HIGH]`

## Operational Deployment Manifest

| # | Source (Layer 1) | Target (Layer 2) | Mechanism | Verification |
|---|-----------------|-----------------|-----------|-------------|
| 1 | `packages/intake-desk.skill`, built from `operations/skills/intake-desk/` | the installed intake-desk skill | Stage 12 skill deploy, from the merged commit | the installed copy matches the source, and the literal AC-5 pair passes |

**Schema migrations and memory evictions:** N/A — enumerated over schema files, tracker formats and auto-memory entries tied to #7964; none present in this release.

## Quota Budget

**Verdict: PASS** (Checkpoint A, advisory). The remaining usage window was not stated, so the conservative default applies. Parallel-eligible spokes: Stage 5: 1 · Stage 7: 1 plus readers · Stage 8: 1 plus readers. Worst batch: four short readers at once [ASSUMPTION – CONFIRM]. Checkpoint B gates every launch.

## Deviation Log

Amendments to the Stage 4 text. None changes a criterion, the file list, the commit order or the size.

| # | Amendment | Source |
|---|---|---|
| 1 | **ADR-144 path.** The record is at `release/ADRs/ADR-144-g1-03-admits-a-second-evidence-shape.md`, not under `core/ADRs/`. Corrected in the read-only list | Stage 5 design |
| 2 | **The Runner line.** The rule in `elicitation-loop.md` ends with `**Runner: NONE — a registered named gap.**`, because a class-3 passage must name its runner | Stage 5 design |
| 3 | **Merge order with #9867.** That pull request opened after Stage 4 and adds a history row after the same last line. Whichever merges second keeps both rows and re-runs the citation resolver | Stage 5 design |
| 4 | **Absences.** The rule checks an absence only when the body reports a search. Any other absence the case rests on is shown once per item as `Absence taken as stated`, and is not flagged | Stage 5 ruling |
| 5 | **Nine wording corrections from dev testing.** F-01 to F-09 are corrected in one added commit, after the four in § Implementation Sequence, in `review-discipline-principles.md`, `discovery-discipline.md`, `elicitation-loop.md` and `gate-efficacy-standard.md`. Four change the desk's rule: an all-clear needs its own control (F-03), the hidden total has a form for "none" (F-04) and a fixed place (F-07), and a second check of a written item adds no new flag (F-05). The package is rebuilt, and the AC-5 run set gains two Stage 8 fixtures | Stage 7 ruling, comment 7970514216 on #9860; findings in comment 7970426249 |
| 6 | **The absence line (Q-01).** `Absence taken as stated` must quote a sentence whose own words say that something is missing, not one that only implies it. One sentence of `elicitation-loop.md` changes in one more added commit, the package is rebuilt, and four reader runs are added | Stage 8 QA, comment 7971203931 on #9861 |
| 7 | **The skill's label is bound before the final CI run.** `version:` in `operations/skills/intake-desk/SKILL.md` moves from v6.08 to the next free version in the last pre-merge commit, not at Stage 12, so the head CI tests is the head that merges. The number comes from the claim tool's dry run and is provisional until the claim. If another release takes it first, the label is bound again at the re-sync | Coordination of concurrent releases |

## Verification Evidence

The Stage 6 readings are on #9859, the Stage 7 record is on #9860 and the Stage 8 record is on #9861.

| Criterion | Stage 7 | Stage 8 | What it rests on |
|---|---|---|---|
| AC-1 to AC-4 | PASS | PASS | Each clause read in place at the head under test |
| AC-5 | So far | PASS SO FAR | The reader runs below. It is met when the pair also passes on the installed skill, after the deploy |

**Reader runs.** Each run is a fresh reader with the skill's files and one request, and no knowledge of this release.

| Request | Expected | First text | After the nine corrections | After Q-01 |
|---|---|---|---|---|
| Epic with an unsourced 791 / 0 claim, on `main` | no flag | 2 of 2 | not run | not run |
| Epic with an unsourced 791 / 0 claim | flagged, `missing: probe, denominator` | 3 of 3 | 3 of 3 | not run |
| The same claim with its probe, denominator and control | 1 checked, 0 flagged | 3 of 3 | 3 of 3 | not run |
| Epic with a target and a child count | no flag, no absence line | not run | no flag 1 of 1; one wrong absence line (Q-01) | 3 of 3 |
| Story with a bare number | not checked | not run | 1 of 1 | not run |
| Epic with an all-clear and a plain absence | `missing: control` only, and one absence line | not run | 1 of 1 | 1 of 1 |
| Second check of an item already written up | counted once, no new flag line | not run | 1 of 1 | not run |

On `main`, one of the two readers noted unprompted that the number of files was not given. The other did not. The rule makes that reading consistent; it does not introduce it.

**Findings.** Stage 7: 7 Minor and 2 Cosmetic, all corrected (row 5). Stage 8: 1 Low, corrected (row 6). None open.

**Not tested before the merge:** the installed skill, Mode C in a live run, several claims on one flag line, percentages, and a person supplying one missing piece.

## Deployment Execution Log

(Populated during Stage 12.)

## Change Description

### Outcome

When intake-desk renders or checks an epic-level item, it now looks for the probe, the denominator and, for a zero, the control behind each measured claim in the body. What is missing shows as one flag line beside the 5-test verdict and as an owned assumption in the filed body. The check changes no 5-test result and never holds back filing.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #7964 | Measured claims in an epic's framing carry their probe and denominator, or are flagged before triage | Built on the branch; AC-5 completes with the Stage 12 runs on the installed skill |

### Key decisions

- **D-Version:** minor. A protocol-text change and a reference-document update.
- **D-ReleaseClass:** `routine`. No new file beyond this plan and no architectural decision.
- **The flag rides the 5-test.** It copies the registry-conformance check in the same section, so T1–T5 stay as they are everywhere they are named.
- **Presence, not truth.** The desk reads whether a piece is there. It does not re-run or grade a probe.
- **No runner.** Telling a measured claim from another sentence with a number is a reading, so the rule is registered as a named gap with a population, `epic-framing-measured-claims`.

### Reversibility

**CHEAP — HIGH confidence.** Revert the merge commit and redeploy intake-desk; no data moves.

### Downstream impact

- Review-discipline § 8.4 now says what a plain count owes: its probe and its population. That reaches any agent that reads § 8, not only intake-desk.
- Items framed at epic level after the deploy may carry an "Open assumptions" block and a hidden `measured-claims:` line.
- At close, the new population has no members yet. #7540 stays its open owner outside the release.
- Milestone 430 edits the same skill and the same register, and starts from this text.

### Cross-references

- Release plan: this file, top section
- Milestone: `framing-claims-carry-their-probe`
- User-facing release notes: authored at Stage 13 under `release/releases/notes/`
