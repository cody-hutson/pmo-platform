---
title: Release Plan — note-resolver-and-corpus-lint
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor; the number binds only at the Stage-12 atomic claim)
milestone: note-resolver-and-corpus-lint
release_class: routine
reversibility: CHEAP / Confidence HIGH — one script, message wording and standards text on one branch, one pull request and one merge
---
<!-- reference-durability: allow-link -->

# Release Plan — `note-resolver-and-corpus-lint`

**Milestone:** `note-resolver-and-corpus-lint` (milestone 316). Three cards: **#4714** — the release-body check says "could not check" when it could not look, never "missing" or "drifted"; **#4230** — the release standards stop describing checks and readers that do not exist; **#4718** — the dependency guide states one tie-breaker rule for both sequencing modes.

**Baseline SHA (Stage 4):** `60b0049cc3ad7d0512dcb3b74137419976779426` (`origin/main`, read 2026-12-22, Tuesday UTC). The branch is cut from `6ecc4f99f`, three close-out commits later, none of them in our files.

> **Provenance.** Transcribed at Engineering Commit 0 from the Stage 4 comment on planning sub-task #9857, and amended by the operator's plan approval recorded there on 2026-12-22. The full sweep table, one row per claim, stays on that sub-task: it is evidence for the plan. Text the approval changed is marked *[plan approval, 2026-12-22]*.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — a recorded determination. The concrete number binds only at the Stage-12 atomic claim |
| **Date Created** | 2026-12-22 (Tuesday) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Approved |
| **Branch** | `release/note-resolver-and-corpus-lint` |
| **PR** | none yet |
| **Milestone** | `note-resolver-and-corpus-lint` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-22, domain: governance }`

The subject is what this platform's own checks and standards say about themselves, so no outside practice governs it.

## Outcome

- **The release-body check.** Before: a drained quota reads as "no published Release", and a failed read reads as "drifted". After: both read as "could not check", with the reason.
- **The release standards.** Before: 51 statements in 13 files describe a check, a tool or a reader that does not do what they say. After: each one says what runs today.
- **The tie-breaker rule.** Before: one section rejects leverage outright and another uses it. After: one rule, stated for both sequencing modes.

## Operator Decisions

Rendered 2026-12-22 (Tuesday) at the plan gate and recorded on #9857.

| # | Decision | Ruling |
|---|---|---|
| 1 | #4230, fourth criterion: how many of the 51 claims to correct here | All 51. The criterion stays as written; the card becomes size L and the release goes from 6 to 12 points |
| 2 | #4714, first and fifth criteria | Reworded to follow the quota the lookup uses, so the read may go over REST |
| 3 | #4230, third criterion | "`ASYMMETRIC` no longer appears" means the validator verdict, not the English word |
| 4 | #4714 severity | Stays P2 |
| 5 | The plan and its Outcome Statement | Approved |

## Dependency Graph

No edges [SOURCE: the three cards' Dependencies fields and native links]. Zero edges over three nodes is a flat graph, so order is by priority, then issue number. One soft edge leaves the release: #4230 describes two linter checks that #5497 and #5503 will revive, so its wording must hold before and after they land.

## Implementation Sequence

| Slice | Card | Content | Why here |
|---|---|---|---|
| 0 | all | This plan | Engineering Commit 0 |
| 1 | #4714 | Engine, its self-test, the two documented callers, the workflow path row if its condition fires | Highest priority; largest design |
| 2 | #4230 | The 51 corrections in 13 standards *[plan approval, 2026-12-22]* | Independent of slice 1 except one sentence (CIAC-1) |
| 3 | #4718 | Five sites in `dependency-analysis.md`, package rebuild | Runs in the skill-edit session |
| 4 | #4714 | `deploy.sh` wording, same line count | Two other releases edit this file, so it goes last and stays smallest |

**D-Concurrency Posture:** P0, fully serial. **Branch topology:** SINGLE. **D-Version (recorded, not a question):** the latest tag is v7.03, so next free is provisionally v7.04. It binds at the Stage 12 claim, and another release may take it first.

## Stage Applicability Matrix

| Stage | #4714 | #4230 | #4718 | Spokes |
|---|---|---|---|---|
| 5 Solutioning | APPLY | APPLY | FOLDED into the #4714 spoke; its wording is settled by its criteria | 2 read-only, run together, then 1 adversarial review of both |
| 6 Engineering | APPLY | APPLY | APPLY | 1, single writer |
| 7 Dev Testing | APPLY | APPLY | APPLY | 1, runs for real |
| 8 QA | APPLY | APPLY | APPLY | 1, a different fresh reader |
| 9 Plan Review | APPLY | APPLY | APPLY | hub and operator |
| 10–11 | compressed into 9 (git-native) | same | same | 0 |
| 12 Execute | APPLY | APPLY | APPLY | 1 |
| 13 Close | APPLY | APPLY | APPLY | 1 |

**What must be seen to fail first (Stages 7 and 8):**

| Card | Fixture | Result today | Result required |
|---|---|---|---|
| #4714 | Stub returns a quota refusal | exit 3, "no published GitHub Release" (false) [SOURCE] | exit 2, pool named |
| #4714 | Release exists, body read fails | exit 1, false drift [SOURCE] | exit 2 |
| #4714 | Stub returns a transport failure | exit 3 [INFERRED: same branch] | exit 2 |
| #4714 | Release absent; body drifted | exit 3; exit 1 [SOURCE] | unchanged |
| #4230 | The sweep's two controls on the unedited schema | `ASYMMETRIC` found, not implemented [SOURCE] | not found after the edit |
| #4718 | The card's arm 2 in the tie-breaker section | 0 [SOURCE] | at least 1 |
| #4718 | Package freshness check before the rebuild | expected red [INFERRED] | green after it |

## Contention Map

No two cards share a file. The one shared meaning is exit 2 of the release-body check, tested by CIAC-1.

**Inside `deploy.sh`:** neither other release's hunks overlap our lines (about 1760–1774, 13734–13739, 23314–23318). The large one inserts above and below them, so line numbers will move and the text should merge cleanly. [INFERRED from hunk headers]

**A constraint on every `deploy.sh` edit:** the process catalog holds 181 line anchors into that file. Replace lines one for one; do not add or remove any. The same applies to `gate-efficacy-standard.md`.

## File Change Matrix

```
release/releases/plans/note-resolver-and-corpus-lint_RELEASE_PLAN.md  ADD
release/tools/check-release-body-drift.sh  EDIT
release/references/how-to/hub-spoke-bridge.md  EDIT
release/references/pipeline/stage-13-close.md  EDIT
core/deploy/deploy.sh  EDIT
release/references/standards/release-corpus-schema.md  EDIT
release/references/standards/bundle-composition-doctrine.md  EDIT
release/references/standards/close-class-telemetry.md  EDIT
release/references/standards/decision-outcome-tracking.md  EDIT
release/references/standards/deployment-cycle-time.md  EDIT
release/references/standards/dora-telemetry.md  EDIT
release/references/standards/partial-deployment-recovery.md  EDIT
release/references/standards/phase-telemetry-front-cluster.md  EDIT
release/references/standards/pipeline-event-log-schema.md  EDIT
release/references/standards/release-notes-standard.md  EDIT
release/references/standards/release-notes-voice-guardrails.md  EDIT
release/references/standards/release-velocity-tracking.md  EDIT
release/references/standards/solutioning-output-template.md  EDIT
release/skills/release-planner/references/dependency-analysis.md  EDIT
packages/release-planner.skill  EDIT
packages/release-planner.skill.sha256  EDIT
release/skills/release-planner/SKILL.md  EDIT  CONDITIONAL:4718-skill-version-bump
.github/workflows/close-completeness.yml  EDIT  CONDITIONAL:4714-engine-sources-refusal-library
core/standards/gate-efficacy-standard.md  EDIT  CONDITIONAL:4714-exit-2-definition-too-narrow
```

The conditional rows wait on Stage 5. The twelve standards beside the schema joined at the plan approval *[plan approval, 2026-12-22]*.

**Read, not edited:** `release/tools/lib/host-refusal-class.sh`, `core/deploy/tools/lint_release_corpus.py`, `release/tools/automated-closeout.sh`, and every tool and skill the 51 claims name.

## Agent-Editability Read

| Control | Read | Result |
|---|---|---|
| Tier-0 floor, `block-autonomy-ceiling.sh` | 4 `case` blocks found, 2 of them raise the floor rule | No file in the matrix matches |
| Skill gate, `block-skill-direct-edit.sh` | Path matches; the arming key is present; the exemption list is **undetermined** (see Control firings) | `dependency-analysis.md` and `SKILL.md`: **sanctioned session required** |
| Everything else | | Agent-editable |

| Card | Write-set path | Card class | Execution path |
|---|---|---|---|
| #4714 | engine, two documents, `deploy.sh` | unconstrained | Stage 6 spoke |
| #4230 | 13 standards | unconstrained | Stage 6 spoke |
| #4718 | `dependency-analysis.md`, `SKILL.md` if its row fires, the package | sanctioned-session-required | Stage 6 spoke inside a pmo-skill-editor session |

## Integration Points

One: the release-notes standard describes what the release-body check's exit 2 means. #4230 owns that file and #4714 changes that meaning. CIAC-1 tests it.

## In-Flight Release Roster

Read 2026-12-22 at Stage 4.

| Release | State | Our files it touches |
|---|---|---|
| `context-surfaces-scope-by-organization` | Draft pull request #9846 | `core/deploy/deploy.sh` (+1 −1) |
| `cross-organization-writes-are-caught` | Draft pull request #9867 | `core/deploy/deploy.sh` (+404 −2); `core/standards/gate-efficacy-standard.md` (+4) |
| `plan-verifier-never-passes-unread-rows` | Branch, no pull request | None. It changes the plan verifier and `stage-04-planning.md` |

## Cross-PR Overlap Audit

### Baseline SHA

`60b0049cc3ad7d0512dcb3b74137419976779426`. The only file any open release shares with this one is `core/deploy/deploy.sh`. No open release touches a file under `release/references/standards/`.

## Risk Register

| # | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R1 | The 51 corrections cover 13 files, and a wrong correction would replace one false sentence with another | Medium | Medium | Stage 5 and Stage 8, #4230 | Stage 5 re-reads the code behind every row; Stage 8 re-runs the sweep by reading, as a different reader *[plan approval, 2026-12-22]* |
| R2 | The engine moves to exit 2 but the two documented callers still print "DRIFT" for it | Certain if missed | Medium | Engineering, #4714 | Both files are in the matrix; Stage 8 runs each caller on exits 2 and 3 |
| R3 | `deploy.sh` wording is left, so a quota refusal is reported as a git fault | Certain if skipped | Medium | Engineering, #4714 | Slice 4 |
| R4 | A line-count change in `deploy.sh` breaks catalog anchors | Medium | Medium | Engineering, #4714 | One-for-one replacement; run the anchor check |
| R5 | With REST quota exhausted, `gh auth status` fails first and the engine blames sign-in | Medium [INFERRED] | Low, exit is still 2 | Stage 5, #4714 | Classify the refusal before blaming sign-in |
| R6 | The schema wording goes stale when #5497 or #5503 lands | Medium | Low | Engineering, #4230 | Wording that is true before and after them |
| R7 | The plan verifier changes under us and grades our rows differently | Medium | Low | Hub | Re-run the verifier after each sync with `main` |
| R8 | The skill edit is refused outside a sanctioned session | High | Low | Hub | Launch slice 3 through `pmo-skill-editor` |

## Delivery Strategy

One branch, one pull request, one merge commit. One Stage 6 writer, commits in the order above, each pushed as it lands. Merge current `main` before the pull request opens, and again before the merge if it moved. The skill edit runs inside a pmo-skill-editor session, and the package is rebuilt with `build-skill-packages.sh`. Full suites run on CI only.

## Rollback Strategy

**Rollback:** revert the merge commit. No data migration and no state change. The version tag stays. After a revert, redeploy the `release-planner` package. `[CHEAP · confidence: HIGH]`

## Cross-Issue Acceptance Criteria

- [ ] **CIAC-1 (#4714 × #4230 on what exit 2 means):** the release-notes standard and the engine agree that exit 2 covers a refused quota and a failed transport, not only an offline machine. *Shared surface:* `release/references/standards/release-notes-standard.md` § 5.1 and the exit contract in `release/tools/check-release-body-drift.sh`. *Verification method:* `grep -c -F 'offline ⇒ N/A' release/references/standards/release-notes-standard.md` expect 0. Baseline 1. *[plan approval, 2026-12-22]*

## Release Class

**Release Class: `routine`** (as the milestone declares). Every file has earlier history, no product file is added, and no trigger for `cross-cutting` fires. Posture: Light engagement, Standard Stage 9 review.

## Verification Plan

### Per-Issue Verification

`ac_baseline: { #4714: 5, #4230: 4, #4718: 6, read_at: 6ecc4f99f }`

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #4714 | AC-1 | [DEFERRED — engine self-test, quota-refusal cases on the quota the lookup uses; run at Stages 7 and 8 and by the CI job selftest-discovery] | exit 2, pool named on stderr |
| #4714 | AC-2 | [DEFERRED — engine self-test, missing-release case; same runners] | exit 3 |
| #4714 | AC-3 | [DEFERRED — engine self-test, drifted-body case; same runners] | exit 1 |
| #4714 | AC-4 | `grep -c "gh already confirmed up" core/deploy/deploy.sh` expect 0 [READER-GRADED — Stage 8 runs each caller in Settlement 4 against exits 2 and 3 and confirms none reports drift] | 0 · control: the same command at the baseline → 1 |
| #4714 | AC-5 | [DEFERRED — engine self-test, unusable-body, drifted-body and empty-body cases; same runners] | exit 2, 1 and 1 |
| #4230 | AC-1 | [DEFERRED — read the recorded direction in the plan's decision block] | one direction, with its reason |
| #4230 | AC-2 | `git diff --name-only origin/main...HEAD -- core/deploy/tools/lint_release_corpus.py` expect 0 | Under withdraw: 0, the linter is unchanged. Under implement: replace this row with the new check's failing fixture · control: the same command with no path → at least 1 |
| #4230 | AC-3 | `grep -c "ASYMMETRIC" release/references/standards/release-corpus-schema.md` expect 0 [READER-GRADED — each of the four surfaces states real coverage, including the one-way check] | Under withdraw: 0. Under implement: replace this row, as the token stays in one place · control: `grep -c "NOTE-PLAN-LINK-UNRESOLVED"` on the same file → 1 |
| #4230 | AC-4 | [DEFERRED — re-run the sweep at Stage 8, by reading all 25 files, with both controls] | no claim left that says a tool, check or skill does something it does not |
| #4718 | AC-1 | [DEFERRED — a reader confirms the section opening names both modes and the leverage rejection is scoped; Stages 7 and 8] | both present; neither is today |
| #4718 | AC-2 | [DEFERRED — a reader confirms each sort line carries the flat-mode note; the sort lines already exist, so a count of them would pass on the defect] | both noted; neither is today |
| #4718 | AC-3 | [DEFERRED — the card's arm 2, a section-scoped alternation this table cannot carry; run at Stages 7 and 8] | at least 1; 0 today |
| #4718 | AC-4 | `grep -c "highest leverage score should be implemented earliest" release/skills/release-planner/references/dependency-analysis.md` expect 1 [READER-GRADED — the leverage section is still conditioned on the dense mode] | 1 |
| #4718 | AC-5 | [DEFERRED — a reader compares every ordering rule in the file for an unconditional one that another site conditions] | none · control: line 176 is one today |
| #4718 | AC-6 | [DEFERRED — CI workflow skill-package-freshness, which fails on a stale package] | green, no new package drift |

## Quota Budget

**Verdict: PASS** (Checkpoint A). Parallel-eligible spokes: Stage 5: 2 · Stage 7: 1 · Stage 8: 1. Worst batch: two spokes, about 10% of a window [INFERRED: roughly 5% per spoke on earlier runs]. Weekly usage read 57% at approval, and the run stops at 85%. Checkpoint B still gates every launch.

## Design Inputs

### The sweep behind #4230's fourth criterion

**Population and probe**

| Measure | Value |
|---|---|
| Tracked files under `release/references/standards/` | **25** (7,945 lines), all read end to end |
| Candidate lines a script listed | **921**, all read in place |
| Where those lines fell | 40 on a finding, 322 on an implemented claim, 559 not a claim about a tool |
| Findings | **51**: 47 NOT IMPLEMENTED, 4 IMPLEMENTED BUT INERT |
| Files with a finding | **13**, at about 90 line sites |
| Findings the script did not list | **17**, found only by reading |
| Control, known true: `NOTE-PLAN-LINK-UNRESOLVED` | IMPLEMENTED (`lint_release_corpus.py:1090`) ✓ |
| Control, known false: `ASYMMETRIC` | NOT IMPLEMENTED (0 emits in the linter) ✓ |

The 559 are steps for a person or agent, text that itself says "not built", worked examples, and definitions. I classed those while reading each file, not in a line-by-line log. Because 17 findings had no listed line, a script alone would not satisfy this criterion.

**By kind:** 22 name a validator, gate or check (V); 15 name another tool's behaviour (T); 14 say a skill or stage reads something it does not (C). I report the split so you can see it. The criterion says "validator-behavior claim", and I have not used that phrase to narrow the count.

Every claim, with its file, line, verdict, evidence and owner, is in the sweep table on #9857.

### #4230's direction

**Withdraw.** [RECOMMENDED, for Stage 5 to record]

My own reader reproduces the hub's census: 263 plans, 8 with a `links.note` value, 2 symmetric, 6 not. [SOURCE]

| Question | Finding |
|---|---|
| What would it catch that the note-to-plan check does not? | A plan naming a missing note, or a note naming a different live plan. **0 of each today** |
| Day one | 6 findings: v1.01, v1.02, v1.03, v1.04, v2.36, v3.18. Each note still names the plan's old path. All 6 are already among the 94 the shipped check reports as advisory |
| Could it block a release? | Not as described: new plans carry no `links.note`, so there is nothing to compare. Requiring the field would block releases, and required fields belong to #7015 |
| What writes `links.note`? | **Nothing.** 0 hits in code. The close-out scaffold writes only the note's `links.plan`. The 8 values were typed by hand |

Parser note: a strict reader finds 6 values rather than 8, because two carry a trailing comment.

**What withdrawal edits:** `release-corpus-schema.md` lines 213–217, 305–306, 315 and 323. They should state the real coverage, including the one-way `links.plan` check that blocks at v4.0 and above and advises below. `ASYMMETRIC` as a verdict occurs once in the corpus, at line 323.

### Transport, by observation

Observed with `GH_DEBUG=api` on read-only calls, gh 2.108.0. [SOURCE]

| Call in the engine | Transport today |
|---|---|
| `gh auth status` | REST |
| `gh repo view --json nameWithOwner` | **GraphQL only** |
| `gh release view <tag>`, with or without `--json body` | **Both at once**: REST by tag, and GraphQL |

| Design | Meets AC1 as written? | Trade-off |
|---|---|---|
| **REST**, one `gh api -i` read by tag, classified by `lib/host-refusal-class.sh` | **No.** With GraphQL exhausted it still gets the true answer (0, 1 or 3), so it never returns 2 for that cause. It returns 2 when REST is exhausted | No GraphQL dependency; the repository placeholder also drops the repo lookup. `deploy.sh` already chose REST for the same reason in its commit-check leg |
| **GraphQL**, one `release(tagName)` query | **Yes** | Stays exposed to the exhausted pool; must handle drafts and a null release |

Both return the same body for v7.03, byte for byte. [SOURCE] **REST is the design** *[plan approval, 2026-12-22]*. The first and fifth criteria were reworded to follow the quota the lookup uses.

AC5's outcome is met by either. Its *method* assumes two reads, existence and then body. With one call the equivalent fixture is a success response with an unusable body.

### The reach of #4714

**Callers that branch on the exit code**

| Caller | On 2 | On 3 | After the change |
|---|---|---|---|
| `deploy.sh` Check 47 (13734–13739) | N/A, "git/origin-main; gh already confirmed up" | N/A, "no published Release or note" | **Message untrue** |
| `deploy.sh` Check 48 (1760–1774; causes 23314–23318) | Not evaluated, "a capability it needs is absent" | Not evaluated, "or its own lookup failed" | **Comment and both cause texts untrue** |
| `automated-closeout.sh` phase 15.6 | N/A, prints the tool's own reason | N/A or WARN | Stays right. Exit 1 blocks a close, so today a failed body read can block one |
| `capture-release-bodies.sh` (185–188) | Records it | Records it | Stays right |
| `preflight-release-body-reemit.py` (553, 574) | Refuses | Refuses | Stays right |
| `reemit-release-bodies.sh` (522–528) | Aborts, capability | Aborts, missing | Stays right |
| **`hub-spoke-bridge.md:2517`** | **Prints "DRIFT"** | **Prints "DRIFT"** | **Contrary to AC4 today; must split the exits** |
| **`stage-13-close.md:532`** | **Prints "WARN — body drifted"** | **Same** | **Contrary to AC4 today; must split the exits** |

**Documents that state what exit 2 means:** the engine header (must gain the refused and transport cases); `hub-spoke-bridge.md` 2515, 2577 and 2632 and `stage-13-close.md` near 528 ("gh offline", now too narrow); `gate-efficacy-standard.md:442` ("a capability needed to compare was absent", broad enough, at most a light edit); `release-notes-standard.md:541` ("offline ⇒ N/A", true but partial).

**Self-test stub:** it answers `auth status`, `repo view` and `release view`. Under REST it must answer `gh api -i` with a status line, headers and a body. Case E (missing) must send a 404. Cases B, C, S and S2 stay exit 1; D and K stay exit 2. New cases: quota refusal, transport failure and unusable body, each exit 2.

**`deploy.sh` wording: change it here, last.** [RECOMMENDED] If it is left, a quota refusal at Check 47 is reported as a git fault. Nothing corrects it, because the line that should append the engine's own reason calls a path that does not exist (#7034, not ours). Behaviour stays safe either way: exit 2 is never a finding and never a pass.

### #4718's edit set

| Site in `dependency-analysis.md` | Edit |
|---|---|
| 169, tie-breaker opening | Scope clause naming both modes |
| 181, leverage rejection | Say it rejects leverage as a tie-breaker only |
| 148 and 158, the two sort lines | One-line flat-mode note on each |
| 176, "the one sort key used everywhere" | Condition it: under the dense mode, leverage sorts first |

- **Package:** rebuild `packages/release-planner.skill` and its `.sha256` with `core/deploy/tools/build-skill-packages.sh`.
- **Version:** `SKILL.md` reads `v7.03`. Whether this is a material edit is the skill-edit session's call, so that row is conditional. A bump there must be a literal, because the claim tool rejects the placeholder on that line.
- **Changelog and evals:** none needed. The skill has no changelog, and its one eval fixture covers a different gate.

## Tier-A Activated Design Artifacts

None required at plan time. Stage 5 confirms.

## Operational Deployment Manifest

N/A — enumerated over skill copies, schema migrations and memory evictions. The `release-planner` package deploys through the standard skill deployment; no schema migration and no memory eviction is present in this release.

## Deviation Log

None yet.

## Deferred Items

None yet. Tool bugs that Stage 5 tags while correcting a sentence are listed here before Stage 9.

## Verification Evidence

(Populated from Stage 7 on.)

## Deployment Execution Log

(Populated during Stage 12.)

## Change Description

(Authored when the pull request opens.)
