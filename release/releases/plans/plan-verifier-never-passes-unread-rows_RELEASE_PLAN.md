---
title: Release Plan — plan-verifier-never-passes-unread-rows (the plan verifier grades PASS only on what it read)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump-class minor; the rule-computed next-free at the Stage-4 baseline is v7.03, display-only; the concrete number binds only at the Stage-12 atomic claim)
milestone: plan-verifier-never-passes-unread-rows
release_class: novel
reversibility: MODERATE / Confidence HIGH — three cards on one branch, one pull request and one merge. A single-PR revert restores the verifier, its suite and every document. No data is lost; what a revert undoes is grading behaviour, so plans graded between the merge and the revert keep the verdicts they were given.
---
# Release Plan — `plan-verifier-never-passes-unread-rows`

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-22, domain: software }`

**Milestone:** `plan-verifier-never-passes-unread-rows` (milestone 421). Three bug cards, each `size:M`, priority P2, all children of the evergreen defect epic #7176: **#7646** (the cross-issue criterion reader), **#7899** (per-issue count rows and the Expected cell), **#7898** (the provenance set-difference on the system awk). All three change one script, `release/tools/verify-release-plan.sh`, and its suite, `release/tools/tests/test_verify_release_plan.sh`.

**Version identity:** versioned (WV-1), bump-class **minor**. The number binds only at the Stage-12 atomic claim. The branch and this file stay slug-primary while in flight, and the Header **Version** cell alone carries the double-brace release-version placeholder.

**Topology:** D-C **SINGLE** — one branch, `release/plan-verifier-never-passes-unread-rows`; one pull request, opened in draft; one merge into `main`.

**Concurrency posture:** **P0 fully serial.** One writer on the script and the suite at a time.

**Release class:** `novel`; engagement Standard; Stage 9 review depth Deep.

> **This release changes the tool that grades this file.** Every Verification Plan row and every cross-issue criterion below is written so that the verifier at the baseline and the verifier at the release head read it the same way. § Verification Plan states the form, and names the two places where the two verifiers are expected to differ.

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — the durable determination (D-Version). The Bump-Class Selection Guide's "protocol text addition or modification" row fires: the release changes how a plan's rows are graded and the Stage 4 text that tells authors what is graded. Next-free at the baseline: v7.03, display-only. The number binds only at the Stage-12 atomic claim |
| **Date Created** | 2026-12-22 (Tuesday, UTC) |
| **Release Manager** | Agent-assisted (release-hub, spawned Stage 4 Planning session) |
| **Status** | Approved — the operator approved the plan, the design and its scope on 2026-12-22 (Tuesday, UTC), with the decision record and the two #7646 criteria; built, and through dev testing and QA by 2026-12-25 (Friday, UTC); Stage 9 next |
| **Branch** | `release/plan-verifier-never-passes-unread-rows` (exists; cut from the baseline; the hub committed this file to it on the operator's approval, before Stage 6) |
| **PR** | opened in draft at Stage 6, on the branch that already holds this file |
| **Milestone** | `plan-verifier-never-passes-unread-rows` |
| **Baseline** | `origin/main` = `aaed832565c0dcf3cfe6be6d5dbf12d18d9a6629`, read 2026-12-22T05:40Z |

**Stamp manifest:** the Header Version cell of this file, and nothing else. No skill version line, package or changelog line is stamped by this release: Stage 5 did not take the planner-template row. The new decision record's number is not a version stamp; Engineering sets it against the mainline in the commit that adds the record.

### Commit-0 Survival Set

| # | Element | Where it is in this file |
|---|---|---|
| 1 | Provenance label (source, date, domain) | the single labelled line under the title |
| 2 | File Change Matrix, machine-readable | § File Change Matrix, fenced block |
| 3 | Cross-issue criteria | § Cross-Issue Acceptance Criteria, two entries |
| 4 | Verification Plan | § Verification Plan, thirteen rows, with the AC baseline line |
| 5 | Release-version stamp | Header Version cell; § Stamp manifest |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class declaration | § D-Decisions, D-ReleaseClass |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | Header Baseline row; § Cross-PR Overlap Audit |

Also carried: the Agent-Editability Read, the In-Flight Release Roster and the Quota Budget.

---

## Summary

The plan verifier is the one tool that turns a release plan's verification rows into recorded verdicts. Three defects let it record PASS, or stay silent, on text it did not read:

1. **#7646** — a cross-issue criterion is graded from the first word "method" on its line, not from its marker clause; a clause that continues on a second line is read as empty; an entry whose id is not bold produces no record at all.
2. **#7899** — a per-issue count row with no comparator in its method cell is graded on exit status: a count of 3 against an Expected cell of 0 reads PASS, and a correct count of 0 against 0 reads FAIL. A search that prints its matches is graded the same way, and so is a cross-issue method, which has no Expected cell at all.
3. **#7898** — the provenance set-difference passes a multi-line value to awk in a form the system awk on macOS rejects; the comparison computes nothing, and the row reads PASS whether or not an element was lost.

All three reproduce at the baseline (§ Phase A0, A0.8). The release fixes each in the script, adds suite arms that are red before the fix and green after, and corrects every document that states the old behaviour. Stage 5 settled the three design questions: the Expected-cell grammar and its place beside the rule that a row's route is declared in its method cell; the criterion entry grammar; and the set-difference mechanism. The designs are the Stage 5 comments on sub-tasks #9812 (#7646, with the two shared decisions), #9816 (#7899) and #9820 (#7898), each followed by later comments that an independent review and the hub's decisions produced. A builder reads them in this order, the later one winning where they differ: the three designs; revision 1 on each sub-task; revision 2 on #9812; the hub's decision record on #9812; revision 3 on #9812. § D-Decisions records each decision as revised and the operator's answer where one was owed.

**Out of scope:** the four neighbouring reader cards (#7837, #7838, #8158, #8324) and the JSON backslash-escape card (#6224). The design must leave them able to build on it; it does not absorb them.

## Phase A0 — Triage→Design Re-Review

**G-PL5 cache read — HIT.** `rows_source: mode-r-cache` · briefing: the single comment on sub-task #9811, emitted 2026-12-22T05:35:55Z by release-hub Mode R · age at the read: about five minutes. Every currency operand was recomputed and matched:

| Operand | Recorded | Recomputed 2026-12-22T05:40Z |
|---|---|---|
| Card-set fingerprint | `85bf8fbf…2ae9e75` | `85bf8fbf…2ae9e75` |
| Milestone updated at | 2026-12-22T05:36:31Z | 2026-12-22T05:36:31Z |
| Milestone description digest | `346dad5a…cc458b` | `346dad5a…cc458b` |
| `main` head | `aaed83256` | `aaed83256` |
| Age | emitted 05:35:55Z | under 7 days |

**Re-review header (authored at A0).**

| Field | #7646 | #7899 | #7898 |
|---|---|---|---|
| release_milestone | plan-verifier-never-passes-unread-rows | same | same |
| stage | 4 | 4 | 4 |
| spoke_author | Stage 4 Planning session | same | same |
| re_review_date | 2026-12-22 | 2026-12-22 | 2026-12-22 |
| issue_body_revision | 2026-12-02T23:53:37Z | 2026-12-02T23:53:39Z | 2026-12-19T00:47:00Z |
| triage_decision_date | 2026-09-25 | 2026-09-25 | 2026-09-25 |
| effort_tier | standard | complex | standard |

**Adopted rows** (D1 live state, D2 fit with the codebase, D3 why it matters; C1 = proceed as written, C2 = proceed with the stated refinement).

| Card | Requirement | D1 | D2 | D3 | Class | Refinement |
|---|---|---|---|---|---|---|
| #7646 | AC1 marker clause wins over an earlier "method" word | Live: the emitted text starts at the predicate's word | The executor grades what the plan declares | Grading undeclared text is the false PASS this tool exists to stop | C1 | none |
| #7646 | AC2 multi-line clause read or reported | Live in both shapes: empty text, and the head line's first span substituted | The bullet reader works one line at a time; joining lines stays inside it | An empty clause reads SKIP, which looks like a declaration | C1 | none |
| #7646 | AC3 unbolded id never absent | Live: no record emitted; the lint's separate id scan already sees it | The head cut that #8158 describes relies on the bold close | A missing record is invisible to a reader of the records | C2 | Design the entry grammar so #8158 and #8324 can build on it |
| #7646 | AC4 corpus differential | 261 committed plans now, 215 when the card was written | Read from the record stream, in a stub root | Each moved verdict needs an attribution, not a count | C1 | none |
| #7646 | Open question: a criterion written in a table cell | The stripped cell runs as written, and the lint reads it clean | The Stage 4 text documents the behaviour | The outcome statement says a criterion is graded from its own clause | C2 | Stage 5 settles scope |
| #7899 | AC1 and AC3 count graded against the Expected cell | Live both ways: 3 against 0 reads PASS, 0 against 0 reads FAIL; the control with a comparator in the method cell is right | ADR-207 Decision 4 says no cell but the method cell decides how a row is graded | A prose cell must not become a false FAIL | C2 | Stage 5 states whether reading a value amends ADR-207 or sits beside its route rule, and names every surface that says the method cell alone is read |
| #7899 | AC2 regression test red then green | No existing arm asserts the Expected cell on a threshold-free count | The suite already carries mutation arms to follow | A test that never fails proves nothing | C1 | none |
| #7899 | AC4 attributable corpus differential | 261 plans | #7837 asks for zero verdict changes; this card accepts attributable ones | One rule for recorded plans is needed | C2 | Stage 5 states one rule that #7837 and #7838 can cite |
| #7899 | Risk: prose Expected cells | Many cells are prose | Named SKIP and ERROR verdicts exist (ADR-208) | A guess would trade one false verdict for another | C2 | The accepted grammar is closed; anything else keeps today's behaviour or a named verdict |
| #7899 | The cross-issue family shares the exit-status fallback | Its threshold also comes from the clause text only | Cross-issue entries have no Expected column | Naming the residual is owed | C2 | Stage 5 states in or out |
| #7898 | AC1 and AC3 a planted loss fails, no loss passes | Live: with one element missing the row reads PASS, identical to the no-loss control | The limb's documented behaviour is right; only its comparison step is not | A check that cannot fail is not evidence | C1 | none |
| #7898 | AC2 regression test on a strict awk | The system awk refuses the value; other awks accept it | The suite's CI job runs on macOS only | The red arm must not depend on which awk the runner has | C2 | The test supplies the strict awk itself |
| #7898 | AC4 a failed comparison reads ERROR | Live: the awk error reaches stderr only, and the family runs under a guard that hides its status | ERROR is the verdict for "could not evaluate" | Fail closed | C1 | none |

**Two corrections to the adopted rows.** The briefing counts 262 plans. Read by rule at the baseline, `release/releases/plans/` holds 262 markdown files, of which 261 end in `_RELEASE_PLAN.md` (39 at the top level, 222 nested); the other is the folder's README. The corpus differential runs over the 261. Second, the briefing says the suite runs on Linux and macOS. At the baseline one CI step names the suite, it sits in a job that runs on macOS, and no step runs the suite's folder by pattern; the #7898 AC2 row above is worded to that reading.

**Ticket-architecture reconciliation.** #7899 meets ADR-207 Decision 1 (a row's route is declared in its method cell) and Decision 4 (no cell but the method cell decides how a row is graded). The card asks the tool to read a *value* from the Expected cell, not a *route*. Whether that is an amendment or a reading beside the rule is the Stage 5 D-gate. #7646 and #7898 sit inside ADR-075 (the executor is the sole runner of cross-issue criteria) and ADR-208 (ERROR is "could not evaluate") without tension.

**A0.5 / G-PL1 — reference currency: REFINE, no blocker.** Line numbers cited on the cards have moved since they were written; every named function, plan (the v4.03 plan and its third criterion) and decision record still exists. #7646's plan count is stale (215, now 261) and is re-stated above. #6893, which once gated #7899, is closed.

**A0.6 / G-PL2 — crisping: PASS.** Each card has an actionable description, names the script and suite, and carries four verifiable criteria. Each defers one mechanism to Stage 5 by design.

**A0.7 / G-PL3 — placement forward-check: SKIP-clean.** The release base is the `main` head, so the mover window is empty by construction: 0 renames in `aaed83256..origin/main`. Sensitivity arm: the same read over the previous 40 commits returns 21 renames.

**A0.8 / G-PL4 — empirical repro at the baseline: all three reproduce; no card is close-resolved or re-scoped.** Hermetic fixtures in a stub root, never the full suite:

| Card | Fixture | Observed at `aaed83256` | Control |
|---|---|---|---|
| #7899 | count row, no comparator, 3 matches, Expected 0 | PASS | the same row with `expect 3` in the method cell: PASS, correctly |
| #7899 | count row, no comparator, 0 matches, Expected 0 | FAIL | as above |
| #7646 | the word "method" before the marker | text graded starts at "word appears early."; lint flags `method-clause-displaced` | a canonical one-line entry: PASS, lint clean |
| #7646 | marker at the end of the head line, command on the next | empty text, SKIP; lint `no-method` | as above |
| #7646 | marker on the second line | the head line's first backtick span is graded; lint `method-marker-absent` | as above |
| #7646 | id not bold | no record; lint `ciac-unparsed` | as above |
| #7898 | plan under a staged `release/releases/plans/`, Stage 4 comment carrying one element the plan lacks | `prov-no-loss (comment_elements=4 all present in the plan)`, PASS; awk prints `newline in string` to stderr | no-loss comment: the identical PASS |

**Parallelization-Map currency.** The milestone description carries no Parallelization Map section; it carries an Internal sequence line and a Sequence and coordination section instead. The check is suppressed for a milestone with no map. One stale line was found there: the note to serialize before a successor milestone names a milestone that no longer exists. It binds nothing in this plan.

**Currency decision: no-op, confidence HIGH.** The cache HIT is corroborated by an independent read (A0.8 re-ran each card's own repro). Membership, size and class are unchanged.

## Dependency Graph

```
#7176  OPEN  evergreen defect epic        --parent-->  #7646, #7899, #7898
#7646  ..no hard edge..  #7899            soft: the cross-issue reader shares the exit-status fallback #7899 changes
#7646  ..no hard edge..  #7898
#7899  ..no hard edge..  #7898
#6893  CLOSED  (once gated #7899)         [satisfied; shipped with v4.70]
#7646  ~~ same reader, not absorbed ~~    #8158 (head cut), #8324 (section heading)
#7899  ~~ same rule to cite ~~            #7837, #7838 (verdict changes on recorded plans)
#7646  ~~ adjacent, not absorbed ~~       #6224 (JSON backslash escape)
```

No card blocks another. The order is fixed by contention, not by dependency: all three edit the same two files.

## Implementation Sequence

| Slice | Card | Work | Exit |
|---|---|---|---|
| S0 | — | The hub commits this file to the release branch on the operator's approval. Engineering starts from that commit and does not transcribe the plan | the verifier reads this file with no unreadable row |
| S1 | #7646 | Anchor a criterion on its marker clause; read a clause that continues past the head line, or report it unreadable; emit a record for an entry whose id is not bold; keep the reader and the authoring lint in agreement. Fixtures and arms `V7646-AC1` to `V7646-AC5`, with a seeded-failure arm for each new guard | arms green; each seeded failure flips its arm |
| S2 | #7899 | Read a count's comparator from the opening of the Expected cell when the method cell states none, in the closed grammar of the Stage 5 design; a count that nothing was compared with reads a named ERROR at all three sites (per-issue row, cross-issue method, designated limb). The new decision record, the one-line mark on ADR-207 and the regenerated ADR index land in this slice, after the operator ratifies the record. Arms `V7899-AC1` to `V7899-AC4` | arms green; the red state is shown on the baseline code |
| S3 | #7898 | Compute the set-difference without passing a multi-line value to awk; a comparison that cannot run reads ERROR and fails the run. Arms `V7898-AC1` to `V7898-AC4`, the strict awk supplied by the test | arms green on the system awk and under the test's strict awk |
| S1 to S3 | all | **Existing suite arms that change, in the slice that changes each.** S1 (#7646): `V6236-AC1 FLAGS`, `V6236-AC1 REGRESSION CONTROL`, `V6236-AC1 M2` (its anchored line is gone), `V6236-AC1 M4`, `G21 RUNS NOTHING` (it names a removed function), `g11-m7-dedupe-fs-dropped` (its anchored line is gone). S2 (#7899): `V6837-AC4 l`, `V6837-AC4 M1` (its substitution lands at 1 of 2 sites), `V6854-AC3 i CONTROL`, `V6854-AC3 j`, `V6837-AC4r m`, `V6837-AC4r M10`, `V6848-AC2 refusal CONTROL`. S3 (#7898): `P5a`, whose DELTA assertion changes from PASS to ERROR while its PRESENCE assertion and exit status stand. The three moved mutation anchors are those of `g11-m7-dedupe-fs-dropped`, `V6837-AC4 M1` and `V6236-AC1 M2`. Stage 5 compared where every other mutation arm's substitution lands and not what its mutant then reads, so the other mutation arms are read after the first whole-suite run, in S4 | each named arm asserts the new reading; no arm is deleted without a replacement |
| S4 | all | Document cascade (every surface that states the old behaviour); corpus differential over the 261 plans; whole suite; this file graded by both verifiers | § Verification Plan, Behavioural runners |

Order #7646 → #7899 → #7898, as the milestone records. #7646 goes first because it decides which cross-issue records exist; #7899's in-or-out decision on the cross-issue fallback reads that result. #7898 touches a separate family and goes last.

### Agent-Editability Read

**Derivation** — controls read at commit `aaed83256`:
- Tier-0 floor: `core/hooks/block-autonomy-ceiling.sh` — every `case` block whose arms invoke `always_block "BLOCK-AUTONOMY-001"`: 2 blocks observed; each block's arms quoted below.
  - Block 1 (anchored): `"${PRIMARY_ROOT}/CLAUDE.md"` · `"${PRIMARY_ROOT}/projects/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/OPERATIONS.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/OPERATIONS.md"` · `"${PRIMARY_ROOT}/pmo-platform/RELEASE_PROTOCOL.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/RELEASE_PROTOCOL.md"` · `"${PRIMARY_ROOT}/.claude/settings.json"` · `"${PRIMARY_ROOT}/.claude/hooks/"*` · `"${PRIMARY_ROOT}/.claude/rules/"*`
  - Block 2 (repository membership): `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`
  - Projected and tested against the tracked index: the surviving floor is `core/governance/OPERATIONS.md`, `operations/OPERATIONS.md` and `release/governance/RELEASE_PROTOCOL.md`. No `CLAUDE.md` is tracked, and the `.claude/` arms name paths outside the repository.
- Sanctioned-session gate: `core/hooks/block-skill-direct-edit.sh` — `SKILL_SCOPE_RE` = `(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$`; arming key = `skill_discipline_migrated_v10_2: true`; exemption list: `undetermined` (the resolver could not be run from this session; a control refused it, see the Stage 4 comment's evidence).

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #7646 | `release/tools/verify-release-plan.sh` | no | no — conjunct 1 false | `unconstrained` | `unconstrained` | ordinary Engineering spoke |
| #7646 | `release/tools/tests/test_verify_release_plan.sh` and new fixtures under `release/tools/tests/fixtures/` | no | no — conjunct 1 false | `unconstrained` | | ordinary Engineering spoke |
| #7646 | `release/references/pipeline/stage-04-planning.md` | no | no — conjunct 1 false | `unconstrained` | | ordinary Engineering spoke |
| #7899 | the script, the suite and fixtures, as above | no | no — conjunct 1 false | `unconstrained` | `unconstrained` | ordinary Engineering spoke |
| #7899 | the new decision record under `release/ADRs/`, `release/ADRs/ADR-207-a-rows-grading-route-is-declared-in-its-method-cell.md` (one frontmatter line and one Related ADRs line) and the generated `release/ADRs/README.md` | no | no — conjunct 1 false | `unconstrained` | | ordinary Engineering spoke |
| #7898 | the script and the suite | no | no — conjunct 1 false | `unconstrained` | `unconstrained` | ordinary Engineering spoke |
| all | this plan file | no | no — conjunct 1 false | `unconstrained` | | ordinary Engineering spoke |

No write-set path is floored and none is skill-gated: the one skill-gated path of the Stage 4 draft, the planner template, is not in this release (§ D-Decisions, D-7899g).

## Stage Applicability Matrix

**Stage 5 triggers** (any one activates Stage 5 for the whole release):

| Trigger | Fires | On |
|---|---|---|
| T1 new file with a structural concept | **yes** | the new decision record that supersedes one sentence of ADR-207 Decision 4 |
| T2 skill logic change | no | no skill file is edited |
| T3 structural design decision | **yes** | #7899's Expected-cell grammar; #7646's entry grammar. Both extend an existing reader, so each carries the abstraction-altitude and the structural-premise riders into its Stage 5 design |
| T4 several valid approaches | **yes** | #7898 (three set-difference mechanisms); #7899 (amend the route rule or read beside it) |
| T5 three or more governance files | no | |
| T6 blast radius not derivable from the card | **yes** | #7899 and #7646 change verdicts on recorded plans; the size of that set is known only from the differential |

| Stage | #7646 | #7899 | #7898 | Note |
|---|---|---|---|---|
| 4 Planning | yes | yes | yes | this file |
| 5 Solutioning | yes | yes | yes | done: one design comment per card on #9812, #9816 and #9820 |
| 6 Engineering | yes | yes | yes | serial, S0 to S4 |
| 7 Dev Testing | yes | yes | yes | whole suite; corpus differential; both verifiers over this file |
| 8 QA | yes | yes | yes | per-criterion grading |
| 9 Plan Review | yes | yes | yes | Deep |
| 10–11 Package and deploy prep | compressed | compressed | compressed | git-native release: no skill package changes |
| 12 Execute | yes | yes | yes | one merge; atomic version claim |
| 13 Close | yes | yes | yes | mark #7646, #7899 and #7898 as closed at Stage 13 |

## Contention Map

**Within the release.**

| Path | Cards | Resolution |
|---|---|---|
| `release/tools/verify-release-plan.sh` | #7646, #7899, #7898 | serial; one writer; S1 → S2 → S3 |
| `release/tools/tests/test_verify_release_plan.sh` | #7646, #7899, #7898 | serial, with the script |
| `release/references/pipeline/stage-04-planning.md` | #7646, #7899 | one edit pass at S4 |
| `release/ADRs/ADR-207-…md`, the new record, `release/ADRs/README.md` | #7899 | single card; the index is generated, so it is regenerated last, after a final merge of `main` |

The suite carries seeded-failure arms that locate source lines by their exact text; several script lines are marked as kept on one line on purpose for that reason. An edit that reflows one of them breaks an arm far from the edit. Every slice ends with the whole suite, never a group of it.

## Cross-PR Overlap Audit

### Baseline SHA

`aaed832565c0dcf3cfe6be6d5dbf12d18d9a6629` — `origin/main`, read 2026-12-22T05:40Z.

**Open pull requests at the baseline:** 1 (a draft, on the patch sibling below). It does not touch the script, the suite, the Stage 4 text, ADR-075, ADR-207 or ADR-208.

### In-Flight Release Roster

**Measured at:** `aaed83256` · `2026-12-22T05:42:00Z` · **Population:** n=3 sibling(s)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `needle-pass-refuses-an-empty-needle-file` | `#9809` (draft) | `1b3027158` | `patch` | next free patch on the latest tag | `v7.02.1` | — |
| `cross-organization-writes-are-caught` | — | `4b6347c77` | `major` (minor proposed for its Stage 9) | `v8.00` | `v8.00` | — (measured at Stage 4 against a conditional allowlist row that Stage 5 did not take) |
| `context-surfaces-scope-by-organization` | — | `bbe80a2a7` | `UNRESOLVABLE` | `v7.03` stamped in a skill version line | `UNRESOLVABLE` | — (measured at Stage 4 against two conditional rows that Stage 5 did not take) |

This roster is a pinned measurement and carries no verdict; Stage 9 re-measures it. Three notes for that re-measure:

- **Version slot.** This release's minor slot at the baseline is `v7.03`. One sibling has already stamped `v7.03`; another proposes it. A fourth release, `bundle-doctrine-runs-from-evidence` (bump-class minor), has opened its planning sub-task and has no branch yet, so it is outside the roster's population by definition. The claim at Stage 12 settles the number; nothing in this release depends on which number it gets.
- **Merge order.** A sibling that merges first moves `main`; none of them edits this release's two core files, so a re-sync is expected to be conflict-free.
- **Structural sub-audit.** This release moves and renames no file. No sibling's diff renames a path in this release's matrix.

## File Change Matrix

```
release/releases/plans/plan-verifier-never-passes-unread-rows_RELEASE_PLAN.md  ADD
release/tools/verify-release-plan.sh  EDIT
release/tools/tests/test_verify_release_plan.sh  EDIT
release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md  ADD
release/tools/tests/fixtures/verify-plan-ciac-marker-clause-control.md  ADD
release/tools/tests/fixtures/verify-plan-expected-count.md  ADD
release/tools/tests/fixtures/verify-plan-expected-count-control.md  ADD
release/tools/tests/fixtures/verify-plan-ciac-lint.md  EDIT
release/tools/tests/fixtures/verify-plan-multi-limb.md  EDIT
release/tools/tests/fixtures/verify-plan-ciac-lint-misgraded.md  EDIT
release/tools/tests/fixtures/verify-plan-not-my-runner.md  EDIT
release/tools/tests/fixtures/prov-comment-thin.txt  EDIT
release/tools/tests/fixtures/prov-label-absent.md  EDIT
release/references/pipeline/stage-04-planning.md  EDIT
release/ADRs/ADR-254-a-rows-comparator-may-come-from-its-expected-cell.md  ADD
release/ADRs/ADR-207-a-rows-grading-route-is-declared-in-its-method-cell.md  EDIT
release/ADRs/ADR-208-a-method-the-verifier-cannot-run-is-reported-unrunnable.md  EDIT
release/ADRs/README.md  EDIT
core/ADRs/README.md  EDIT
```

Every row is unconditional. The last four fixture rows were added at Stage 6 (§ Deviation Log, row 2), and the last row when main was merged in (row 11). Stage 5 resolved each conditional row of the Stage 4 draft:

| Stage 4 row | Resolution | Reason |
|---|---|---|
| four fixture files | **taken**, as committed files under the names above | the existing lint fixtures are committed files that count markers in themselves; the new ones follow that form, so no counted file is added |
| three existing fixtures whose prose states the old rule | **two taken as EDIT rows, one left as a READ row** | `verify-plan-ciac-lint.md`: entries `CIAC-4`, `CIAC-10` and `CIAC-11` describe shapes the old parser misread ("a methodology word ahead of the marker", "a bullet whose procedure wraps to the next line", "unbolded, so the grading parser never reads it"); the fix reads all three, so each predicate is reworded to say what the entry now shows, and the arms that read them change with it (§ Implementation Sequence). `verify-plan-multi-limb.md`: the Expected cell of `AC-12` says the row is "graded on the exit status, which reads a zero count as FAIL"; it now reads ERROR, so that sentence is replaced. `verify-plan-ciac-lint-control.md` stays as it is: its two sentences ("a file-state probe, whose exit status is its claim" for `test -f`, "a match whose exit status is its claim" for `grep -q`) state the part of the rule that survives |
| amend ADR-207 in place | **not taken as an amendment** | an Accepted record's body is not edited. ADR-207 gains one `superseded_by` frontmatter line and one Related ADRs line; that is its EDIT row |
| amend ADR-208 in place | **not taken as an amendment** | the correction round made the search rule part of the design, and that rule replaces one cell of the reader table ADR-208 Decision 11 set. ADR-208 gains one `superseded_by` frontmatter line and one Related ADRs line, as ADR-207 does; that is its EDIT row |
| a new decision record, and the ADR index | **taken** | the record supersedes one sentence of ADR-207 Decision 4 in part, and the no-comparator reading of a search in ADR-208 Decision 11 in part. Engineering set the number in its file name and in the matrix row above in the commit that adds the record; if the number moves when the branch is synced with the mainline, the file, its title, the index row, that matrix row and the two `superseded_by` lines move with it. Prose cites the record by its slug token only. The index is regenerated by `release/tools/generate-adr-index.py` |
| `release/governance/release-process.md` (a new outcome in the reading table) | **removed** | every new outcome is an ERROR or a SKIP, and the table already reads ERROR as "could not read or evaluate the method" and any other SKIP as NOT MET; the lint flag for a declared criterion with no parsed entry keeps its name, so the table's sentence about it stays true |
| `core/schemas/gate-criteria-spec.md` (the lint criterion's wording) | **removed** | the Gate 4 criterion cites the lint and does not restate the forms it accepts |
| the planner template and its package (three rows) | **removed** | the Stage 4 reference states the rule; no author needs the template changed to use it |
| `core/config/allowlists/script-execution-allowlist.txt` (a tracked strict awk) | **removed** | the suite writes its strict awk into its own temporary tree and passes it by absolute location through the verifier's test seam |
| `.github/workflows/release-tooling-smoke.yml` (the CI step comment) | **removed** | outside the three cards; a Stage 13 follow-up |

The operator ratified the decision record on 2026-12-22 (§ D-Decisions, D-7899a), so its row and the three ADR rows stand.

#### Read-only inputs

```
release/ADRs/ADR-075-plan-verification-executor-shared-contract.md  READ
release/references/pipeline/stage-09-plan-review.md  READ
release/references/pipeline/stage-07-dev-testing.md  READ
release/tools/tests/fixtures/verify-plan-ciac-lint-control.md  READ
release/governance/release-process.md  READ
core/schemas/gate-criteria-spec.md  READ
core/schemas/adr-schema.md  READ
core/standards/adr-authoring-guide.md  READ
release/tools/generate-adr-index.py  READ
core/hooks/block-autonomy-ceiling.sh  READ
core/hooks/block-skill-direct-edit.sh  READ
core/disciplines/review-discipline-principles.md  READ
```

#### Release-wide explicit non-scope

```
core/deploy/deploy.sh  NOT EDITED
core/hooks/block-destructive.sh  NOT EDITED
release/tools/claim-version.sh  NOT EDITED
release/governance/RELEASE_PROTOCOL.md  NOT EDITED
core/governance/OPERATIONS.md  NOT EDITED
```

No committed plan other than this one is edited. The 261 recorded plans are inputs to the differential and are never rewritten to change how they grade.

## Risk Register

| ID | Class | Risk | Likelihood / Impact | Mitigation | Owner stage |
|---|---|---|---|---|---|
| R1 | Self-reference | The release changes the tool that grades this file; a row could read one way before the change and another after | Medium / High | Every row states its comparator in the method cell and opens its Expected cell with the same comparator in a form the new grammar reads, so both verifiers grade each row the same way and neither adds a note; Stage 7 grades this file with both verifiers and lists any row that differs against the expected differences in § Verification Plan | 5, 7 |
| R2 | Design | Reading the Expected cell contradicts the recorded rule that the method cell alone decides how a row is graded | High / Medium | Settled at Stage 5: ADR-207 Decision 1 stands, and a new record supersedes one sentence of Decision 4 in part, and one reading of ADR-208 Decision 11 in part. The operator ratified the record on 2026-12-22; the rule and the two Stage 4 passages that restate it change in the same pull request | 5, 6 |
| R3 | Recorded plans | The fixes change verdicts, and for some plans the exit status, on plans already recorded as shipped | High / Medium | Measured over the 261 plans with the script of the repair pass (§ Deviation Log), and unchanged by the second repair pass: 229 records move and 17 plans change exit status, each from 0 to 3. This replaces every earlier figure, the last of them 228 and 16: those were read in a folder that held a stand-in for `deploy.sh`. Each plan is named in the repair comment on #9813, and no move is a regression. 189 records move into ERROR; 4 move from FAIL to PASS on a read. One moves from PASS to FAIL, v4.04 row V5: its old PASS compared nothing, and the new count of 34 is true of its command, whose escaped pipe is an alternation in a table cell. It says nothing about that release, which met the criterion. Rule S2 (#9812) states which moves a release may make; terminal plans are not rewritten. Stage 7 repeats the differential on the release head and compares it with the list in that comment | 5, 7 |
| R4 | False FAIL | An Expected cell holding prose, a baseline or a control value is read as a number | Medium / High | A closed grammar read only from the opening of the cell. Prose is never parsed into a number; a cell that opens with a value and leaves the grammar reads ERROR `expected-unreadable`. A value followed by a range, a second value, a comparator, "or" or a pre-state label is not read either, also when emphasis, a bracket, "and" or "but" stands in front, nor is a bare integer followed by a full stop or a colon and more text, which may be a list number. A pre-state named by another word ("today", "currently", "initially", "old value") is still read as the value, and a bound worded outside the vocabulary ("fewer than 3") in the text after the value is not read: two named residuals, the second with #7837, which owns the vocabulary. Beside it stands a third: a lone `=` and its number count as a second bound only straight after the value, so "3; base = 2" is read as 3. A row whose method cell states a comparator is graded by it; a second readable value that disagrees turns that row into ERROR `comparator-conflict`, never into the other verdict, and an Expected value that was not read is named in the record | 5, 6 |
| R5 | Neighbouring cards | The new entry grammar forecloses the head-cut and section-heading fixes | Low / Medium | Stated in #9812: #8158 adds its spelling to the one head-close alternation; #8324 widens the section lookup's heading match. Neither is absorbed | 5 |
| R6 | Portability | The fix is exercised on one awk only: the suite's CI job runs on macOS | Medium / Medium | The two sets reach awk on standard input, tagged by line, and no multi-line value is assigned; the test writes a strict awk wrapper into its temporary tree, so the red arm does not depend on the runner | 5, 6 |
| R7 | Hidden status | The provenance family runs under a guard that discards its status; ERROR must now reach the exit code | Medium / Medium | AC-4's arm asserts the exit code, not only the record; a host whose awk fails turns a run red, which is the intent | 6, 7 |
| R8 | Suite fragility | Seeded-failure arms locate script lines by exact text; an edit elsewhere on such a line silently disarms an arm | Medium / High | One writer; whole suite at the end of every slice; a new guard gets its own seeded-failure arm | 6 |
| R9 | CI time | New arms lengthen a suite that already runs inside a required macOS job | Low / Medium | Read the job's duration before and after at Stage 7; added runtime is a finding to root-cause, never a reason to raise a timeout. The corpus differential runs at Stage 7, not in the suite | 7 |
| R10 | Document cascade | Text stating the old behaviour survives: the script's usage text and reader-table comments, two passages of the Stage 4 text, ADR-207, ADR-208 and three comments in the suite | High / Low | Each surface and its replacement text is listed in the #9816 revision; S4 sweeps the phrases with a recorded search, before and after | 6 |
| R13 | History turns red | The designated-limb rule and the prose-search rule change the exit status of committed plans that exited 0 | High / Medium | Decided by the hub after the review: the designated ERROR stands, and a search with no comparator read is ERROR in both tables. Together with the other rules, 17 committed plans move from exit 0 to exit 3, each named in the repair comment on #9813; one of them, v3.82, moves because its one criterion names a battery of commands under no method marker. Committed plans are not edited and not re-gated | 5 |
| R14 | Table-cell criteria | Reading a table row's whole method cell was not covered by any of #7646's four original criteria | Closed | The operator accepted a fifth criterion for the card on 2026-12-22; row AC-5 of the Verification Plan carries it | 5 |
| R11 | Version slot | Three other releases may claim the same minor number first | High / Low | Nothing is stamped but the Header cell; the atomic claim takes the next free number | 12 |
| R12 | Record format | A new outcome or reason changes the record stream that later stages read | Medium / Medium | Settled at Stage 5: no record field, family value or verdict value is added, so no schema-version bump is owed and the reading table needs no new row. New observed-text tokens ride the existing observed field | 5, 6 |

## Delivery Strategy

| Aspect | Decision |
|--------|---------|
| **Implementation approach** | Sequential: S0 → S1 (#7646) → S2 (#7899) → S3 (#7898) → S4 |
| **Commit strategy** | One commit per slice, each leaving the whole suite green; issue numbers appear as trailing references only |
| **Review approach** | One pull request for the release |
| **Deployment mechanism** | Git merge. No skill copy and no package |
| **Stacked-base cleanup posture** | Not applicable: one branch |

## Rollback Strategy

**Per issue:** each slice is one commit; reverting it restores the previous grading for that family and removes its arms. **Whole release:** revert the merge. The version tag is retained and the rollback recorded. Reversibility MODERATE: no data is lost, and verdicts recorded between the merge and a revert stand as recorded.

## Planning Budget

### Quota Budget

**Verdict:** PASS (per `quota-budget-protocol.md` Checkpoint A)
**Parallel-eligible spokes per parallel stage (from A2 Stage Applicability Matrix):** Stage 5: 1 · Stage 7: 1 · Stage 8: 1
**Per-spoke cost estimate:** low–moderate, the `size:M` ordinal band (source: heuristic)
**Assumed/stated remaining usage-window envelope:** not stated at hub start; conservative default
**Estimated cumulative draw % (worst parallel batch):** under 50% — a batch of one
**Routing:** PASS: proceed. Serial by contention, so no parallel batch exists to split
**Note:** Checkpoint B re-validates at every `Agent`-tool launch — wave or singleton, every stage (runtime, load-bearing) — with PROCEED/DEFER for a singleton. Checkpoint B also gates on the host-API quota, read at runtime; Checkpoint A stays usage-window-only. Bands are `[CALIBRATE-AFTER-3]` MEDIUM.

## Cross-Issue Acceptance Criteria

Two entries. Each is one line; the clause after the marker is the only text graded.

- [ ] **CIAC-1 (#7646 × #7899 on `release/tools/verify-release-plan.sh`):** every verdict that differs between the verifier at the baseline and the verifier at the release head, read over every committed plan, is attributed to exactly one of the two cards, and no plan's exit status changes without a named row. *Method:* declared, verification deferred to V7646-AC4 and V7899-AC4. *Graded at Stage 9 QC3.5 on the merged PR.* Control arm: the differential lists at least one moved verdict for each card, so an empty list is a broken run and not a clean one.
- [ ] **CIAC-2 (#7646 × #7899 × #7898 on the release diff):** the three cards together change the grading tool, its suite and its documents only, so no hook, deploy check, operations or install surface moves. *Method:* `git diff --name-only origin/main...HEAD -- core/hooks core/deploy operations docs` expect 0. *Graded at Stage 9 QC3.5 on the merged PR.* Control arm: the same instrument over `release/tools` returns 2 or more once Engineering lands.

Authoring lint at the baseline, on this file (the summary line; the per-entry lines are in the Stage 4 comment's evidence):

```
CIAC-LINT-SUMMARY	declared=2	parsed=2	clean=1	declared-deferral=1	flagged=0
```

## Verification Plan

**Row form.** Each row is one count probe on the suite, a comparator in the method cell, the same comparator opening the Expected cell in the form the new grammar reads (a comparator, a number, then `;` and text that is not read), and one declared reader-graded limb. No row is a plain search, and no row leaves its comparator to a prose Expected cell. The probe shows the arm exists; the limb names what a reader grades from the suite run. By design such a row never reads PASS on its own: it reads FAIL while the arm is absent and the can't-run outcome, naming the limb, once it is present.

**Where the two verifiers are expected to differ.**

- **No row of this table, in verdict or in text.** No row is a count or a search without a comparator, the per-issue shapes #7899 changes. The Expected cells were rewritten in the correction round from "at least 1. Baseline: 0" to "at least 1; baseline 0": both forms are read by the final grammar, since each cell states its comparator; the semicolon form is kept.
- **Provenance set-difference, when the Stage 4 comment is supplied on macOS.** At the baseline it reads PASS without comparing; at the release head it compares. A baseline PASS on that row is not evidence and is not cited.
- **Cross-issue entries.** Both are canonical one-line entries with a bold id and one `*Method:*` marker, and each ends its clause on the graded mark, so #7646 does not change how either is read and the code span in each control sentence is not named as a command that did not run. CIAC-2's method states its comparator, so #7899's cross-issue rule does not reach it.

Any other difference found at Stage 7 is a defect in this file or in the change, and is reported as such.

### Per-Issue Verification

| Issue | AC | Verification Method | Expected Result |
|-------|----|-------------------|----------------|
| #7646 | AC-1 | `grep -c -F 'V7646-AC1' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm passes in the suite run: an entry whose prose uses the marker's word before the marker is graded from the marker's clause, which the emitted method field shows, and the seeded failure that restores first-word anchoring flips the arm] | at least 1; baseline 0 at `aaed83256` |
| #7646 | AC-2 | `grep -c -F 'V7646-AC2' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm passes for both fixtures, the clause that continues past the head line and the marker on a later line: each is read in full or reported unreadable, never read as empty and never substituted] | at least 1; baseline 0 |
| #7646 | AC-3 | `grep -c -F 'V7646-AC3' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm passes: an entry whose id is not bold yields an emitted record, and the count of records equals the count from the lint's own id scan] | at least 1; baseline 0 |
| #7646 | AC-4 | `grep -c -F 'V7646-AC4' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm replays the recorded plans whose verdict legitimately moves; and the Stage 7 differential over all 261 committed plans, read from the record stream in a stub root, shows no criterion moving from non-failing to failing except where the old verdict was produced without reading what it graded, each listed with its plan (the criterion's wording as the operator accepted it: § D-Decisions, D-7646c)] | at least 1; baseline 0 |
| #7646 | AC-5 | `grep -c -F 'V7646-AC5' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm passes: a criterion written as a table row whose comparator stands outside the code span is graded from its whole method cell, and two rows for one id give two records] | at least 1; baseline 0 |
| #7899 | AC-1 | `grep -c -F 'V7899-AC1' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm passes: the card's reproduction, a count of 0 beside an Expected 0, reads PASS on that comparison] | at least 1; baseline 0 |
| #7899 | AC-2 | `grep -c -F 'V7899-AC2' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm is shown red on the baseline code and green at the release head, by a seeded failure that restores exit-status grading] | at least 1; baseline 0 |
| #7899 | AC-3 | `grep -c -F 'V7899-AC3' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm passes: a threshold-free count of 3 against an Expected cell of 0 reads FAIL, and 0 against 0 reads PASS] | at least 1; baseline 0 |
| #7899 | AC-4 | `grep -c -F 'V7899-AC4' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm pins prose and out-of-grammar Expected cells to their named verdicts; and the Stage 7 differential over all 261 committed plans lists every changed per-issue verdict with its cause and names each plan whose exit status changes] | at least 1; baseline 0 |
| #7898 | AC-1 | `grep -c -F 'V7898-AC1' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm passes: the card's repro gives the expected behaviour at the release head] | at least 1; baseline 0 |
| #7898 | AC-2 | `grep -c -F 'V7898-AC2' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm runs under an awk that rejects a newline in an assigned value, supplied by the test or named by absolute location, and does not depend on the runner's search order; it is red on the baseline code] | at least 1; baseline 0 |
| #7898 | AC-3 | `grep -c -F 'V7898-AC3' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm passes on the system awk: a planted loss reads FAIL naming the lost element, and the no-loss control reads PASS] | at least 1; baseline 0 |
| #7898 | AC-4 | `grep -c -F 'V7898-AC4' release/tools/tests/test_verify_release_plan.sh` at least 1 [READER-GRADED — the arm passes: a comparison step that fails reads ERROR naming the failure and makes the run exit non-zero, never the no-loss PASS] | at least 1; baseline 0 |

One row per acceptance criterion, in each card's own order. The arm labels are a contract on Stage 6: an arm for criterion *n* of a card carries that card's label for *n*.

**AC baseline** — criterion counts as read at plan time, and the commit read against. #7646 counts five since 2026-12-22: the operator reworded its fourth criterion and added a fifth.

`ac_baseline: { #7646: 5, #7899: 4, #7898: 4, read_at: aaed832565c0dcf3cfe6be6d5dbf12d18d9a6629 }`

**Behavioural runners** (Stage 7 runs these; they are the evidence the reader-graded limbs point to):

1. `bash release/tools/tests/test_verify_release_plan.sh`, whole, on the release head — every arm passes, including the thirteen labelled above and each new seeded-failure arm: one per rule, each shown red when its rule alone is removed (the arm tables of the Stage 5 comments: the three designs, their revisions, and revision 3 on #9812 for the Expected-cell tail clauses and the two no-marker rows).
2. The same suite's CI step in the required macOS job, green on the pull request head; its duration read against the baseline run.
3. The corpus differential: the baseline verifier and the release-head verifier over each of the 261 committed plans, in a stub root, compared record by record and by exit status. Output: one line per moved verdict (plan, row, old, new, card, cause) and one line per plan whose exit status changes. Recorded in the Stage 6 comments on #9813, and for the final build in the Stage 8 comment on #9815.
4. This file graded by both verifiers, plain and with the authoring lint; the rows compared one by one.
5. On macOS, the provenance family with a Stage 4 comment supplied: a planted loss and a no-loss control, on the system awk.

### Release-Level Verification

- [ ] File integrity: every File Change Matrix ADD is delivered; no path outside the matrix changes
- [ ] Content correctness: no surface still states that a threshold-free count or a search with no comparator is graded on exit status, or that the Expected cell is never read. The two route statements in the verifier (its usage text and one comment) stay, because they state how a route is chosen
- [ ] Cross-reference validity: the link checkers pass on the edited documents
- [ ] Record format: no schema-version bump; every emitted outcome is one the Stage 8 reading table already maps

## D-Decisions

**D-ReleaseClass (judgment gate) — `novel`.** Trigger (b) fires: three D-class design decisions go to Stage 5. `routine` is excluded by those decisions and by new fixture files; `hotfix` by priority P2 on every card; `cross-cutting` does not fire (one tool, one stage document, no shard). Engagement Standard; Stage 9 depth Deep. Stage 5 rendered the D-gates and the fixtures are committed files, so the class stands.

**D-Version (recorded determination) — WV-1, `minor`.** The release changes grading behaviour and protocol text and adds no skill mode. Provisional `v7.03`: a dry-run claim at the baseline returned it, with no tag pushed. Re-verified by the hub when it commits this file; binds at the Stage-12 atomic claim. CHEAP until the claim, IRREVERSIBLE after it, because version tags are permanent.

**D-C branch topology — SINGLE.** **D-Concurrency Posture — P0, fully serial.** Every card edits the same two files; no parallel posture is realizable.

**Stage 5 design decisions** (the D-gates of the Stage 4 draft, decided; the operator approved them with this plan on 2026-12-22).

| Gate | Card | Decision | Where | Operator |
|---|---|---|---|---|
| D-7899a | #7899 | ADR-207 Decision 1 stands: the route is declared in the method cell alone. A new record, cited as `ADR-254`, supersedes in part the second sentence of ADR-207 Decision 4 (the executor reads no cell but the method cell) and the no-comparator reading of a search in ADR-208 Decision 11 | #9816 revision, the record's text | **ratified by the operator on 2026-12-22** |
| D-7899b | #7899 | Closed grammar at the opening of the Expected cell: an optional comparator from the executor's vocabulary, an integer or the word zero or none, an optional unit word, then the end of the cell, or a terminator and text that is not read. After a terminator or a bracketed note, text that opens with a digit, a comparator, a bare "<", ">" or "=" before a digit, "or" or a pre-state label with no number makes the cell unreadable; emphasis, a bracket, punctuation, a dash, "and" or "but" in front of it does not hide it, and a bound inside a bracketed note counts too, after the same step-over; a bare number in a note is a remark. So does a bare integer followed by a full stop or a colon and more text. When the cell states its comparator, a full stop or a colon followed by a space ends the value and the text after it goes through the same tail rules ("at least 1. Baseline 0" is read; "3. Baseline 0", "exactly 3.0" and "at least 1. 2 before" are not). The method cell wins. Two readable values that disagree on the observed count read ERROR `comparator-conflict`; a method comparator beside an unreadable Expected value keeps its verdict and the record says the cell was not read. A verdict taken from the cell says it was read from the opening of the cell | #9816 revision, #9812 revisions 2 and 3 and the hub's decision record on #9812 | none |
| D-7899c | #7899 | A count or a search whose comparator was not read is ERROR in the per-issue table and in a cross-issue method alike: `count-without-comparator`, `search-without-comparator`, `expected-unreadable`. `grep -q`, `test` and an `ls` naming files keep the exit-status claim, and their Expected cell is never read as a count. The rule is one cell of the reader table, which the grader and the lint both read | #9816 revision | none; the hub's scope note records that the search rule is wider than the card's words "count rows" and inside the milestone's outcome |
| D-7899d | #7899, #7646 | Rule S2: a release may move a committed plan's record from non-failing to failing only where the old verdict was produced without reading what it graded, and the new verdict must itself come from a read; or where the row's two cells state different expectations and only one had been compared; each such record is listed and each plan whose exit status changes is named; committed plans are not edited and not re-gated. Every record that moves from non-failing to failing meets it: all but one under the first limb, and one under the second (v4.77, card #8092 `AC-6`: the method says at least 1, the Expected cell opens with 1, the count is 2, and only the method's expectation had been compared) | #9812 revision | none |
| D-7899f | #7899 | A designated command in a multi-command row that ran and was not graded: the ERROR stands, as ADR-208 Decision 8 already says. The Expected cell is read for it only when it is the first command the row names | #9816 revision | none |
| D-7899g | #7899 | The planner template is not changed | #9816, D9 | none |
| D-7646a | #7646 | Entry grammar: the method is the clause after the entry's one marker, read whole across lines to a stated end. Three kinds of marker, none outranking another. More than one is ERROR `method-marker-ambiguous`. No marker is ERROR `criterion-unreadable:method-marker-absent` when the entry names a command the executor would run, naming the command that did not run, and SKIP `no-method-marker` when it names none; the lint says `FLAG method-marker-absent` for both. Code spans are masked before a marker or the graded mark is looked for. A command the entry names after its clause ended did not run, and a PASS beside it takes the can't-run outcome. One independent declared-id scan, looser than the parser, gives every declared id without a record ERROR `ciac-unparsed` | #9812 revision and revision 3 | none |
| D-7646b | #7646 | Table-cell methods are read whole, and each row is a record. Measured: 8 rows in 2 plans | #9812 revision | **accepted by the operator on 2026-12-22** as the card's fifth criterion: "Verify a CIAC written as a table row is graded from its whole method cell, comparator and every command included, and that each row gets its own record (method: a fixture with the comparator outside the code span and two rows for one id; assert the emitted `method` fields and the record count)." |
| D-7646c | #7646 | The card's fourth criterion said "except where the old verdict came from the mis-anchoring". The build also moves cross-issue records whose old verdict came from an empty or partial clause, from an entry that names a command under no method marker, or from a count or search graded with no comparator read | #9812 revision and revision 3 | **accepted by the operator on 2026-12-22** as the card's fourth criterion: "Verify no historical plan's CIAC verdict moves from non-failing to failing except where the old verdict was produced without reading what it graded: a mis-anchored, partial or empty method clause, a method that cannot be read whole, a command named under no method marker, or a count or search graded with no comparator read (method: a before-and-after differential over the plan corpus, read from the record stream, each such record listed with its plan)." |
| D-7898a | #7898 | The two element sets reach awk on standard input under their own header lines; a completion line proves the comparison ran to its end; the step's status, its output and the completion line are all checked, and any failure is ERROR `prov-delta-comparison-failed`. A comment that holds none of the survival elements is ERROR `prov-comment-no-elements`. Both fail the run through the existing exit rule | #9820 and its revision | none |
| D-Schema | all | No schema-version bump | #9812, D5 | none |

## Recommendations

1. **Approve the plan as one release on one branch**, in the milestone's order.
2. **The planner template stays out of this release** (decided at Stage 5, D-7899g). The Stage 4 text is where the grading rule is stated.
3. **The suite writes its strict awk into its temporary tree** (decided at Stage 5, #9820). No tracked executable and no allowlist row.
4. **Treat the differential as a deliverable, not a check.** Its list of moved verdicts is what the neighbouring cards and any later reader of a recorded plan will cite.
5. **File these follow-ups at Stage 13, outside this release.** The filing step groups them into #7837, #8324 and at most two new cards: the comparator vocabulary does not read "non-zero" and similar words, nor `= 1` after a command in the method cell (three recorded rows, in v3.92 and v4.50, read ERROR for it), nor a lone `=` further on in an Expected cell, which belongs to #7837; the method cell has shapes the verifier reads short or not as meant (a number cut at its separator, a bound written before the command, a comparator read from inside a search pattern, a variable that no shell expands, a tab in the cell); the provenance comparison looks for five phrases and not for the sections they name, so a mention passes for the section; the suite's CI step comment describes an early version of the suite; the suite runs in CI on macOS only, so no Linux awk exercises the provenance family; a refused cross-issue heading whose marker comes only in the next paragraph at the left margin leaves no record when its id has another; a fenced example of a section ahead of the real one is taken for it, and rows of the next section are then graded too (extra records, none lost; counting fences from the top of the file could hide a section, so it stays); in the Verification Plan, a criterion outside a table's rows (after a blank line, as a list item, in a quoted table) has no record, because the per-issue reader has no scan for declared ids; and a cross-issue section under a numbered, lower-case or bold heading is not found, which belongs to #8324.
6. **Correct the milestone description's stale successor note** at the next amendment; it names a milestone that no longer exists.

---

## Deviation Log

Where the delivered work differs from the approved Stage 5 designs. Rows 1 to 3 were found at Stage 6; rows 4 to 10 come from the repair pass after dev testing, row 11 from the merge of main, row 12 from the second repair pass, row 13 from the third, row 14 from the redesign after the fourth dev-testing pass, row 15 from the repair after the fifth, and row 16 from the two small changes after the sixth.

| # | Approved at Stage 5 | Delivered | Why |
|---|---|---|---|
| 1 | The script as built at Stage 5 | The same script and one rule more: in a table row, a cross-issue id keeps its letter. This is the only difference | The table reader dropped the letter that the declared-id scan keeps, so a row named `CIAC-40a` gave a record named `CIAC-40` and an ERROR for `CIAC-40a`. It failed safe, and no recorded plan has such a row, but the card asks for a record under each declared id. Both readers now use one letter rule; arms under `V7646-AC5` hold it |
| 2 | Two fixtures reworded, `verify-plan-ciac-lint.md` and `verify-plan-multi-limb.md` | Four more: `verify-plan-ciac-lint-misgraded.md`, `verify-plan-not-my-runner.md`, `prov-comment-thin.txt` and `prov-label-absent.md` | Each described a reading the new build no longer gives. No arm read the old wording |
| 3 | The Stage 4 reference text as worded in the designs | Five passages worded differently | The approved wording did not match what the approved build does. The before and after are in the Stage 6 comment on #9821 |
| 4 | A declared id without a record is ERROR `ciac-unparsed` | A line that names a criterion, has a method marker in its text and is read by no entry and no table row is that ERROR too, also when its id already has a record, and the record quotes the line. A second id in an entry's head or in a row's id cell is looked for as well. Row 12 says how the rule reached this form | A second entry spelled `CIAC-1A`, or "CIAC-1 amended", vanished behind the first one's PASS |
| 5 | A table row with the header's words is a header; a `#` line ends a section | Only the first row of a table block can be a header, and a row that names an id never is. An indented table under an entry is the entry's text. A `#` line inside a closed fence does not end the section | Each lost a criterion, or a command an entry names, without a record |
| 6 | Text after the Expected value is checked for a second value or bound at its start | A second bound counts anywhere before a control clause; a lone `=` still counts only straight after the value; "1 (or more)" is not read | "at least 1; total at most 2" read PASS on a count of 3. One recorded row moves, card #4214 `AC-2` in v4.45 |
| 7 | One Expected column is read | Where two headers match Expected, neither is read, and a row that needs the value is ERROR `expected-columns-ambiguous` | The last column was read, and nothing said so |
| 8 | Two readable cells that disagree are an ERROR in a per-issue row | In a scope row too | A scope row did not read its Expected cell |
| 9 | `test` and a quiet search keep the exit-status claim | A count comparator beside one of them is ERROR `comparator-without-count`, in the grader and in the lint | Neither prints a count, so `expect 0` read PASS whatever the file held. No recorded row is graded this way |
| 10 | 228 records move and 16 plans leave exit 0 | 229 and 17 | The figures of § Risk Register, R3. One of the 229 is the row of item 6 |
| 11 | Engineering sets the decision record's number | Main took that number during the build, so the record moved to the next free one when main was merged in. The renumber log in `core/ADRs/README.md` gains the line that says so, and the file is an EDIT row | The number is bound at the last sync before the merge. It moves again if main takes this one first |
| 12 | Row 4 as first repaired: a list of the shapes a refused heading can have. One method column is read | One rule and no list of shapes. A method marker belongs to the line that names an id nearest to it, its own line or one above, and a marker that no entry and no table row reads is an ERROR under that line's id, in a note, a quote and a fenced block too; for a line that no entry reads, the word `method:` counts in any case and without emphasis. An en or em dash straight after a number reads as a hyphen does. Of two method columns, the one that reads Method or Verification Method alone is read, else every row of the table is ERROR `method-columns-ambiguous`. `&lt;`, `&gt;`, `&le;` and `&ge;` in an Expected cell read as the signs | The second dev-testing pass found the lost criterion again in shapes the list did not hold, and a PASS taken from the last of two method columns. A generated arm now crosses where a line stands with what is ahead of its id. No recorded plan changes a verdict or its exit status |
| 13 | Rows 4 and 12 as then built: a backtick closes on the next one in its line, a quote ends where the `>` ends, and a line is asked for its first id | Code spans pair as Markdown pairs them, over a line end too; where they do not all pair, no id and no marker is hidden, and an entry whose marker may be hidden is ERROR `backticks-unpaired`. A line that carries a quote on without its `>` belongs to the quote, and a marker below the quote belongs to the entry, whatever id the quote names. Every id on a line is asked, so a line that also names the entry's own id still takes its marker. A per-issue row with no command in its method cell names a column headed Command that was not read | The third dev-testing pass found a criterion lost behind a double-backtick span, an escaped backtick or a span over a line end, and a PASS taken from a criterion quoted below an entry. No recorded plan changes a verdict or its exit status |
| 14 | Row 13 as then built: what the pairing puts in a code span is hidden from the report too, unless the backticks of the paragraph do not all pair | Backticks decide which command an entry is graded on, and nothing else. For the report, ids and markers are looked for with every backtick read as a space, so what stands in backticks is never a reason for silence, and a note that quotes an id beside a method label is an ERROR. An entry with a marker in backticks is ERROR `marker-in-backticks`, which replaces `backticks-unpaired`; a label quoted alone in its backticks stays a word. A second id in backticks in a heading is declared. An ERROR for a line inside an entry names that entry. Windows line ends are dropped where a section is read. The rule for paragraphs whose backticks do not all pair is gone, and so are three rules on where a paragraph ends | The fourth dev-testing pass found a criterion lost where stray backticks stand on both sides of a block end the reader does not know, and with Windows line ends a loss and a wrong PASS. With this rule, Markdown the reader does not know gives an ERROR in place of a missing record. No recorded plan changes a record |
| 15 | Rows 13 and 14 as then built: the one marker of an entry is the entry's wherever it stands in the entry's text, but for one on or behind a list item further left; a heading ends an entry only at the margin; a line end is matched on every line | A method belongs to what it stands behind. In or below a list item that the marker does not open or that is further left than the entry, nested in another item, or behind a line that opens with another criterion's id (in bold, in italics, plain with a colon, or in a nested heading), it is not the entry's, and the entry is ERROR `method-marker-absent`. A heading indented by up to three spaces ends an entry unless it stands in the entry's list item. A line end is cut out and not matched. Four forms an author can mean as the entry's own are refused with it, and Stage 4 names them with the way out: words ahead of the marker in its item, a wrapped line that starts like a list number, a paragraph after a sub-list, and a line that opens with a word of capitals and digits as with an id. The reader knows another criterion only by the four forms in brackets above. A method behind anything else in the entry's text is taken as the entry's, and Stage 4 states that as a limit: a second criterion on the entry's own first line, as before this release, and rarer forms that read SKIP before it, such as an id in backticks or an empty heading. No recorded plan has one of them | The fifth dev-testing pass found an entry with no method that PASSes on the method of the item, the second criterion or the indented heading below it, and every record lost to one byte that is not UTF-8 below the section, in a UTF-8 locale. No recorded plan changes a record |
| 16 | Row 15 as then built: a clause runs on over a line that opens with another criterion's id, and a marker in bold with a dash or a bracket does not open its list item | The clause ends at such a line too, by the test the entry uses. What stands behind it is not the entry's: an entry whose method names no command is a SKIP, its own command ahead of the line is graded, and a command behind the line is neither graded for the entry nor named as one that did not run. Emphasis signs ahead of a marker are not words, so `- **Method** — ...` opens its item. Stage 4 says that a word of capitals and digits that opens a line in one of these forms counts as an id | The sixth dev-testing pass found an entry with a method in words that PASSes on the command of the criterion on the next line, and a correct entry refused for the bold of its marker. No recorded plan changes a record |

## Change Description

### Outcome

The plan verifier records PASS only for something it read and compared, and in the cross-issue section it no longer drops a line that names a `CIAC-<number>` id beside a method marker, in backticks or not: such a line leads to a record, its own or an ERROR that quotes it. The Stage 4 reference lists the forms no record reports. A row whose method, comparator or provenance comparison it could not read is now an ERROR that names what was not read, and the run exits 3. Plans that state one command and one comparator in the method cell, the form this file uses, read as they did before.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #7646 | A cross-issue criterion is graded from the clause after its own one method marker, read whole across lines, or from its whole table cell, and not from the method of an item, another criterion or a heading below it, in the forms Stage 4 names; a line that names a `CIAC-<number>` id beside a method marker, in backticks or not, always has a record, its own or an ERROR that quotes it, and a command named outside the clause is named as one that did not run | DONE |
| #7899 | A count is compared with the Expected cell when the method states no comparator and the cell opens with one the grammar reads; a count or a search with no comparator read is an ERROR in both tables, and so are two cells that disagree, a second bound in the Expected cell, two Expected columns, two method columns that cannot be told apart, and a comparator beside a command that prints no count | DONE |
| #7898 | The provenance comparison runs on every awk, proves it ran to its end, and reports a lost element; a comment that holds none of the survival elements, or a comparison that did not finish, is an ERROR | DONE |

### Key decisions

- **D-ReleaseClass `novel`, D-C SINGLE, D-Concurrency P0.** Three design decisions went to Stage 5; one writer built the cards in the order #7646, #7899, #7898, one commit each, then the documents.
- **D-Version minor.** The release changes grading behaviour and protocol text and adds no skill mode; the number binds at the Stage-12 claim.
- **D-7899a.** A row's route is still declared in its method cell alone. `ADR-254` supersedes in part one sentence of ADR-207 Decision 4 and one reading of ADR-208 Decision 11. The operator accepted it on 2026-12-22.
- **D-7899b and D-7899c.** The comparator is read by a closed grammar from the opening of the Expected cell, and a second bound further on, before a control clause, stops the reading. Prose is never turned into a number, and the exit status of a search is a claim only with the quiet flag.
- **D-7646a and D-7646b.** The marker designates the method, never the word "method" in a predicate; two markers are an ERROR because the verifier does not choose; each table row is a record.
- **D-7898a.** The two element sets reach awk on standard input, and a completion line proves the comparison finished. Status, output and that line are all checked.
- **D-7899d and D-7646c (rule S2).** A recorded plan may start failing only where its old verdict was given without reading what it graded, or where its two cells disagree and only one had been compared. Recorded plans are not edited and not graded again.

### Reversibility

**MODERATE — HIGH confidence.** A single revert of the merge restores the verifier, its suite and every document. No data is lost, and verdicts recorded between the merge and a revert stand as recorded.

### Downstream impact

- **Plan authors:** the Stage 4 reference now states the entry form a cross-issue criterion needs and when the Expected cell is read. `--ciac-lint` reads an entry as grading will, so a form the grader cannot read shows before review.
- **Stages 7 and 9:** new ERROR outcomes appear in the record stream under existing field and verdict names; the schema version does not change, and the reading table in the release process already covers them.
- **Recorded plans:** measured over 261 plans, 229 records change verdict and 17 plans would exit 3 where they exited 0 if they were graded again. Each is named in the repair comment on #9813.
- **Suite run time:** three new arm groups lengthen a suite that a required macOS job runs; Stage 7 reads that job's duration before and after.
- **Neighbouring cards:** #7837, #7838, #8158, #8324 and #6224 are not absorbed. #8158 adds its spelling to the one head-close alternation, and #8324 widens the section lookup.
- **Found and finished at Stage 6:** a table row named with a lettered id keeps its letter, in the grader and in the authoring lint, and four more fixture notes state the readings the verifier now gives (§ Deviation Log). The repairs after dev testing add the rules in rows 4 to 9 and 12 to 16 of that log. The follow-ups for Stage 13, and the cards they are grouped into, are in § Recommendations, item 5.

### Cross-references

- Release plan: this file, top section
- Milestone: `plan-verifier-never-passes-unread-rows` (milestone 421), under the evergreen defect epic #7176
- Designs: the Stage 5 comments on sub-tasks #9812, #9816 and #9820; build records: the Stage 6 comments on #9813, #9817 and #9821
- User-facing release notes: the claimed version's notes file under `release/releases/notes/`, authored at Stage 13 Close per `release/references/standards/release-notes-standard.md`
