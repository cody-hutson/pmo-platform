---
title: Release Plan — worktree-sessions-reach-in-repo-homes (worktree sessions reach the main checkout's in-repo homes)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor; the rule-computed next-free at Engineering Commit 0 is v5.15, equal to the Stage-4 provisional; the concrete number binds at the Stage-12 atomic claim)
milestone: worktree-sessions-reach-in-repo-homes
release_class: novel
reversibility: MODERATE / Confidence HIGH — one guard hook arm, its suite, the rule and the standards that state it, and two hub-procedure slices, on one branch, one pull request and one merge. The ignore-rule pair ships in its own commit so a rollback can keep it. The deployed hook needs a redeploy after a revert. A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `worktree-sessions-reach-in-repo-homes`

**Milestone:** `worktree-sessions-reach-in-repo-homes` (milestone 449). Three cards: **#8019** (the main-checkout carve-out in the rule and the hook), **#7503** (a spoke-run audit's output survives its worktree) and **#7929** (the hub writes its resume state ahead of each action). The Stage-4 planning sub-task **#9149** carries the plan (comment 7230768180), the plan-gate Decision Recorded (comment 7230835095) and the Collective Review scope-lock Decision Recorded (comment 7234037568). The Stage-5 designs are on **#9154** (#8019), **#9161** (#7503) and **#9168** (#7929); their adversarial reviews are on **#9198**, **#9199** and **#9200**. The Stage-6 Engineering sub-tasks are **#9155** (#8019), **#9163** (#7503) and **#9169** (#7929). This file is Engineering Commit 0, written by the #8019 Engineering spoke.

**Version identity:** **versioned** — bump-class **`minor`**. The concrete number binds only at the Stage-12 atomic claim (ADR-092): the branch and this file stay slug-primary while in flight, and the Header `**Version**` cell carries the double-brace release-version placeholder, which this file reproduces in that cell only. The rule-computed next-free at Engineering Commit 0 is **`v5.15`**, equal to the D-Version determination (§ Commit-0 Version Re-Verify Record).

**Topology:** D-C **SINGLE** — one release branch, `release/worktree-sessions-reach-in-repo-homes`, cut from `origin/main` at `8ed5e273`; one pull request opened in **draft**; one merge into `main`.

**Concurrency posture:** **P0 fully serial**: Commit 0, then #8019 → #7503 → #7929, one Engineering spoke at a time. Force-push, `--force-with-lease` included, is not used on the shared branch.

**Release class:** `novel`; Stage 9 review depth **Deep**.

> **Provenance and precedence.** This file transcribes the Stage-4 Release Planning output on #9149 and is amended, in precedence order highest first, by: the Collective Review scope-lock Decision Recorded (D-CR1 approve with adjusts; D-7 A′; D-S36 A; D-Rollback); the three adversarial reviews as the scope-lock adopted them; the three Stage-5 designs with the hub's consumption notes; then the Stage-4 plan and its gate record (D1 approve; D-LocalState C; D-ReleaseClass novel; D-7502 leave out and record). Where the plan and a later record differ, the later record wins, and each change is recorded in § Deviation Log. Every thread comment consumed is authored by the repository owner (Comment-Ingestion Trust Boundary).

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — the durable determination (D-Version, a recorded determination at the Stage-4 gate): a guard hook's behaviour changes inside existing structure, with its rule text, per the Bump-Class Selection Guide's row "Protocol text addition or modification". No new skill and no new governance file. The rule-computed next-free re-verified at Engineering Commit 0 is `v5.15`. The concrete number binds at the Stage-12 atomic claim (ADR-092) |
| **Date Created** | 2026-11-28 (Saturday, UTC) |
| **Release Manager** | Agent-assisted (release-hub, spoke-built Stage 6) |
| **Status** | Executing — Stage 6 Engineering built (Commit 0, then the #8019, #7503 and #7929 slices); the draft PR goes to Stage 7 |
| **Branch** | `release/worktree-sessions-reach-in-repo-homes` |
| **PR** | opened in **draft** at Stage 6 by the #8019 Engineering spoke |
| **Milestone** | `worktree-sessions-reach-in-repo-homes` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-11-27, domain: governance }`

The dominant class is governance (the rule and standards rows); the secondary class is software (the hook and its test suite).

## Commit-0 Version Re-Verify Record

### Version half (steps 1–3, pre-write)

1. `git fetch --tags origin` and `git fetch origin main` at Commit 0 (2026-11-28T04:3xZ, Saturday): `origin/main` = `8ed5e273`, equal to the release base. The highest version tag is `v5.14` (`a46f143f`).
2. Recomputed next-free for bump-class `minor` through the version-claim adapter (`release/tools/claim-version.sh --bump minor --sha 8ed5e273 --dry-run`): **`v5.15`**.
3. `v5.15` is not in the claimed set (no remote tag `refs/tags/v5.15`; control: the same read returns `refs/tags/v5.14`) and equals the recomputed next-free: **PROCEED**. The tag arm binds.

**In-flight sibling observed at Commit 0.** The Stage-4 roster below is the pinned n=0 measurement at `8ed5e273`. Since then one sibling has pushed: `release/issue-body-is-the-scope-of-record`, head `3f815a63`, with draft pull request #9201. Its bump-class is not read here (UNRESOLVABLE at this rung); any sibling declaring `minor` from the same anchor recomputes the same next-free, and the Stage-12 atomic claim settles it. Its declared overlap with this release is `release/references/how-to/hub-spoke-bridge.md`, in a different section (§ Contention Map). Stage 9 Phase A6.6 re-measures the population.

### Manifest half (step 3b, post-write and pre-commit)

`release/tools/claim-version.sh --verify-stamp worktree-sessions-reach-in-repo-homes` — run after this file was written and before its commit; the result is recorded in the Engineering Commit 0 message.

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | under § Header |
| 2 | File Change Matrix (machine-readable) | § File Change Matrix |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria |
| 4 | Verification Plan | § Verification Plan |
| 5 | the release-version stamp manifest | § Header, the **Version** cell |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class declaration | § Release Class declaration |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | Stage 4 `8ed5e273` (read 2026-11-27T23:52Z); branch cut at `8ed5e273`; the window between them is empty |

## Summary (30 seconds)

- **Outcome.** Worktree and spoke sessions write the main checkout's in-repo git-ignored homes and nothing else there; a spoke-run audit's output survives its worktree; the rule and the hook state the same carve-out; and the hub writes resume state ahead of each action.
- **#8019 — the carve-out.** The main-checkout write boundary for the file-write tools is `BLOCK-DESTRUCTIVE-019` in `core/hooks/block-destructive.sh`. It already admits `/analysis/<sub>/` and `/roadmaps/<name>`. This release adds a fourth exemption, a subfolder of `/local-state/` (the tracked `README.md` and any dot-leading entry at the top of the home excluded), in both of the hook's views; adds a parity arm holding the hook's static set equal to the placement standard's registered-homes table (ADR-231 D1); ships the `/local-state/*` + `!/local-state/README.md` ignore pair (D-LocalState C), in its own commit; amends `core/rules/git-workflow.md` § Primary Checkout Discipline; and records the S-36 ruling (D-S36 A).
- **Channel scope (D-7 A′).** Inside the three homes, in their exact shapes, a write is sanctioned on any channel for a session whose file tools reach the main checkout; the file-write channel is the one enforced. An Agent-tool isolated spoke writes the homes on no channel: its output reaches a home through the hub's promotion. A write any control refused is never re-attempted through the shell.
- **#7503 — the hub writes the folder (A1).** An audit spoke, isolated or not, returns its folder's files as text in its final message, and the launching hub's main session writes them at the main checkout's analysis home with its file tools. The operator's A1 decision replaced the scope-locked staging of D-1 C after the AC-2 reproduction found that the harness refuses any subagent's file-tool write of a report file (DEV-27).
- **#7929 — write-ahead resume state.** `core/standards/hub-session-continuity.md` states the cadence and the resume state's contents, and names the resume pointer as a member of the placement standard's S-01.
- **Scope is hard-locked through Stage 9.** A later change is a governed override: a Decision Briefing with an impact assessment and a deviation-log entry.

## Phase A0 — Triage→Design Re-Review (transcribed)

- **G-PL5 cache-read: MISS** (no marker-bearing comment); PT-1..4 re-run in full, subsumption included. `rows_source: re-derived`.
- **#8019:** re-scope-changed. Affected Files corrected to the hook that decides the channel; the criteria cover all three registered homes; AC-5 (parity), AC-6 (S-36) and AC-7 (ignore pair) added. Operator-confirmed at the plan gate.
- **#7503:** re-scope-changed. The resolver and hook halves shipped after filing; the rule, the standard and spoke reachability remain open; AC-2's method declared as reproduction-and-observe.
- **#7929:** admit-still-valid; AC-3 names the resume pointer as a member of S-01.
- **No C3 fired, so no Tier 0.** No open issue duplicates or subsumes a card.

## Dependency Graph

```
#8019 ──DEPENDS_ON (FS)──▶ #7503   (#7503 AC-1 is worded against #8019's carve-out)
#7503 ──DEPENDS_ON (FS, hub-promotion branch: fired)──▶ #7929   (the spoke-return checkpoint; CIAC-3)
#8019 ── release-gate, not a build edge ──▶ #8022 (milestone in-repo-home-is-guarded; README and commit guard)
```

- Native edges inside the milestone: 0. Outward: #8019 is blocked by #8016 (closed; satisfied).
- Critical path: #8019 → #7503 → #7929, 2 edges. `[DEGRADED-MODE: typed-dep substrate absent; chain length is unweighted edge count; lead/lag NOT modeled]`
- **G3-07: PASS** — 1 inbound edge checked (#8016, closed milestone), 0 cross-milestone violations, 0 cycles.

## Implementation Sequence

Single branch, one release PR, slices committed in this order (P0 serial). Commit messages carry the trailing work-item reference and never a close-family verb.

0. **Engineering Commit 0** — this file, after the version re-verify and `claim-version.sh --verify-stamp`.
1. **#8019** (Stage-6 sub-task #9155):
   - **C1** — the `T8019-*` test arms (43). Then **RED-1**: 14 named failures against the unchanged hook.
   - **C2a** — the `.gitignore` pair `/local-state/*` + `!/local-state/README.md`, and the two narrower rules' comment rewordings. On its own, so a rollback can keep it (FM-3).
   - **C2b** — the `-019` local-state arms in both views and their comment; the placement standard's carve-out cell and its parity sentence. Then **RED-2** in the working tree only (never committed), then **GREEN**.
   - **C3** — `core/rules/git-workflow.md` § Primary Checkout Discipline, and clause (c) of `release/references/how-to/hub-spoke-bridge.md` § Worktree discipline (D-5 A).
   - **C4** — the hook fragment and `_cross-cutting.md`, then `build-hook-registry.py` and its `--check`.
   - **C5** — the cascade rows, then the process-catalog build and `build --check`.
   - **C6** — the S-36 row (D-S36 A), then the gate-coverage register row (D-6 A) with the catalog anchor rewrite and its checks, in that one commit.
2. **#7503** (sub-task #9163): the hub-promotion branch (D-1 C) — `analysis-workspace-standard.md` § 1.1, the bridge's Procedure 4b and isolation row, and `spoke-launch.md` with the `SKILL.md` `version:` bump in a sanctioned `pmo-skill-editor` session, followed in the same commit by the `release-hub` package rebuild. Inherits 1's rule text. Iterated at Stage 6 under the operator's A1 decision, in slices C7503-4 to C7503-6 over the same three files and the package (DEV-27).
3. **#7929** (sub-task #9169): the cadence, the resume-state contents and the resume-pointer home in `hub-session-continuity.md`; the hub-state README; the bridge's Procedure 0b clause; its register row after #8019's; the release-hub playbook clauses in a sanctioned session (D-5 B), leaving the `SKILL.md` `version:` that #7503's slice set (DEV-16, DEV-25); a second `release-hub` package rebuild after its own release-hub source edit.

Rationale: every later slice inherits #8019's rule; #7929 is ordered last so its spoke-return checkpoint can name #7503's step.

### Agent-Editability Read (transcribed)

Controls read at `8ed5e273`: the Tier-0 floor (`core/hooks/block-autonomy-ceiling.sh`, `BLOCK-AUTONOMY-001` blocks; surviving tracked floor `core/governance/OPERATIONS.md`, `operations/OPERATIONS.md`, `release/governance/RELEASE_PROTOCOL.md`) and the sanctioned-session gate (`core/hooks/block-skill-direct-edit.sh`; exemption list holds the refiner self-test canary only).

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Card class | Execution path |
|---|---|---|---|---|---|
| #8019 | the hook, its suite, the rules and their fragments, the standards, `operating-model.md`, `lib-instance-path.sh`, process-catalog rows, `.gitignore`, the bridge, `operator.toml.template` | no | no | unconstrained | ordinary Engineering spoke |
| #7503 | `analysis-workspace-standard.md`, `hub-spoke-bridge.md` | no | no | sanctioned-session-required | ordinary Engineering spoke |
| #7503 | `release/skills/release-hub/references/spoke-launch.md`, `release/skills/release-hub/SKILL.md` (`version:` only) | no | yes | sanctioned-session-required | `sanctioned-session: pmo-skill-editor Mode A (Targeted edit)` |
| #7929 | `hub-session-continuity.md`, `release/releases/hub-state/README.md`, `hub-spoke-bridge.md`, `gate-efficacy-standard.md` | no | no | sanctioned-session-required | ordinary Engineering spoke |
| #7929 | `release/skills/release-hub/SKILL.md`, `references/orchestration-playbook.md` | no | yes | sanctioned-session-required | `sanctioned-session: pmo-skill-editor Mode A (Targeted edit)` |
| #7503 / #7929 | `packages/release-hub.skill` and its `.sha256` | no | build product | class of its source | rebuilt by `build-skill-packages.sh` after the sanctioned edit |

No path in the write set is Tier-0-floored. `-019`'s worktree arm admits every Write/Edit inside the release worktree.

## Stage Applicability Matrix

| Issue | 5 Solutioning | 6 Engineering | 7 Dev Testing | 8 QA | 9–13 |
|---|---|---|---|---|---|
| #8019 | APPLY — security-relevant guard widening; D-LocalState keying; parity design; S-36 | APPLY | APPLY (full hook suite; Linux CI) | APPLY | release-scoped |
| #7503 | APPLY — mechanism D-decision; harness-limit discriminating check | APPLY | APPLY | APPLY (reproduction-and-observe for AC-2, hub-executed at Stage-8 entry) | release-scoped |
| #7929 | APPLY — resume-pointer home and template decision | APPLY | APPLY | APPLY | release-scoped |

Stages 7 and 8 run for every card; REDUCE at most, never skip. Stages 10 and 11 compress per the git-native release norm.

## Contention Map

**Within the release (all serial, #8019 → #7503 → #7929):**

| File | Cards | Resolution |
|---|---|---|
| `release/references/how-to/hub-spoke-bridge.md` | #8019 (§ Worktree discipline clause (c), D-5 A), #7503 (isolation row, Procedure 4b), #7929 (Procedure 0b clause) | serial; disjoint sections |
| `core/standards/gate-efficacy-standard.md` | #8019 (parity row, D-6 A), #7929 (its row after #8019's) | serial; each slice runs the catalog anchor rewrite in its own commit |
| `core/process-catalog/engineering-harness/*.md` (generated anchors) | #8019, #7929 | regenerated by `anchors resolve --write`, never hand-edited |
| `release/skills/release-hub/*` and `packages/release-hub.skill` | #7503, #7929 | serial; the package is rebuilt in each card's slice, so every pushed head stays package-fresh |

**Cross-release, by declared scope** (measured at Stage 4; re-measured at Stage 9):

| Sibling | Overlap | Note |
|---|---|---|
| `fs-boundary-judges-every-listed-verb-operand` | `core/rules/bypass-mode-readiness.md` (generated); the hook test runner (different suites) | regenerate after merge, never hand-merge |
| `issue-body-is-the-scope-of-record` (draft PR #9201, pushed after the Stage-4 pin) | `release/references/how-to/hub-spoke-bridge.md`, a different section | merge order puts this release last |
| `rollups-select-projects-by-portfolio` | none | — |
| `in-repo-home-is-guarded` (#8022/#8023/#8024; not started) | the `/local-state/` premise; its README and commit guard | release-gate only; the ignore pair moved into this release (D-LocalState C) |

### In-Flight Release Roster

**Measured at:** `8ed5e273` · `2026-11-27T23:52:37Z` · **Population:** n=0 sibling(s): none in flight at `8ed5e273` / 2026-11-27T23:52:37Z. Remote heads: `main` only (control: the `main` head row returned). The Commit-0 observation of one later sibling is recorded in § Commit-0 Version Re-Verify Record and does not amend this pinned measurement.

## File Change Matrix

Every Stage-4 condition was decided at Stage 5 or at the Collective Review scope-lock; fired rows are promoted below and unfired rows are listed as explicit non-scope. The release is **1 ADD + EDIT rows**, no delete.

```
# ── release record ──
release/releases/plans/worktree-sessions-reach-in-repo-homes_RELEASE_PLAN.md  add
# ── #8019 ──
core/hooks/block-destructive.sh  edit
core/hooks/tests/block-destructive.test.sh  edit
core/standards/instance-data-placement-standard.md  edit
core/rules/git-workflow.md  edit
core/rules/bypass-mode-readiness/block-destructive.md  edit
core/rules/bypass-mode-readiness/_cross-cutting.md  edit
core/rules/bypass-mode-readiness.md  edit
core/standards/depersonalization-spec.md  edit
core/deploy/lib-instance-path.sh  edit
core/disciplines/operating-model.md  edit
core/process-catalog/definitions/controls-register.tsv  edit
core/process-catalog/views/controls-hook-rule.md  edit
core/process-catalog/views/controls-prose-rule.md  edit
core/config/operator.toml.template  edit
release/references/how-to/hub-spoke-bridge.md  edit
core/standards/gate-efficacy-standard.md  edit
# ── #7503 ──
core/standards/analysis-workspace-standard.md  edit
release/skills/release-hub/references/spoke-launch.md  edit
# ── #7929 ──
core/standards/hub-session-continuity.md  edit
release/releases/hub-state/README.md  edit
release/skills/release-hub/references/orchestration-playbook.md  edit
core/process-catalog/engineering-harness/flip-gate-to-enforce.md  edit
core/process-catalog/engineering-harness/graduate-gate-modes.md  edit
core/process-catalog/engineering-harness/review-warn-log-drains.md  edit
# ── #7503 and #7929 (SKILL.md: #7503's version-only bump, which #7929's slice keeps; the package rebuilt in each slice) ──
release/skills/release-hub/SKILL.md  edit
packages/release-hub.skill  edit
packages/release-hub.skill.sha256  edit
```

Notes on the matrix:
- **Two repository-root rows sit outside the fence**, because the matrix extractor reads only paths under the repository's named top-level folders: the root `.gitignore` is **edit** (#8019, commit C2a: the `/local-state/*` + `!/local-state/README.md` pair and two comment rewordings), and `local-state/README.md` is **NOT EDITED** (#8022's). Neither is an add, so the declared-vs-delivered check loses no obligation.
- The hook registry is regenerated from its fragments by the hook-registry builder; the two process-catalog views by the catalog builder's `build`; the engineering-harness pages by its `anchors resolve --write`. None is hand-edited. The engineering-harness rows are declared under #7929, whose design measured them; #8019's register row may move the same anchors in its own commit.
- `core/rules/git-workflow.md` and `core/rules/bypass-mode-readiness.md` are mirror-pair sources: edit the source only. Any new link to a target outside the mirrored set uses the leading-`/` form.
- `core/config/operator.toml.template` is a sweep row added by the #8019 adversarial review (FM-5): one consumer comment restates the read-only primary.
- No new shell script is added, so the script-allowlist companion obligation does not fire. No schema file. No path move.

#### Read-only inputs

```
core/ADRs/ADR-231-non-tracked-data-homed-by-risk-class.md  READ
core/hooks/block-autonomy-ceiling.sh  READ
core/hooks/block-fs-boundary.sh  READ
core/hooks/tests/setup-ci-layout.sh  READ
core/hooks/tests/test-runner.sh  READ
release/references/how-to/implementation-execution-pattern.md  READ
```

#### Release-wide explicit non-scope

```
core/hooks/block-fs-boundary.sh  NOT EDITED
core/hooks/lib/platform-membership.sh  NOT EDITED
core/hooks/block-autonomy-ceiling.sh  NOT EDITED
core/standards/skill-workspace-location.md  NOT EDITED
core/standards/hub-action-tracking.md  NOT EDITED
release/releases/hub-state/resume.md.template  NOT EDITED
core/deploy/composition-surface-manifest.sh  NOT EDITED
core/deploy/allowlists/hub-state-enum-parity-map.txt  NOT EDITED
core/skills/pmo-qa-auditor/references/decision-audit-mode-spec.md  NOT EDITED
core/skills/pmo-qa-auditor/references/architecture-conformance-mode-spec.md  NOT EDITED
core/skills/pmo-qa-auditor/references/fitness-audit-mode-spec.md  NOT EDITED
packages/pmo-qa-auditor.skill  NOT EDITED
```

Why each is out: the filesystem-boundary family, the membership library and the autonomy ceiling carry no home arm (ADR-231 D1 channel scope); the home's README and the commit guard are #8022's; the skill-workspace location standard stays as is under D-S36 A; the resume template, the composition manifest, the parity map and the action-tracking standard do not fire under #7929's D-3 A and D-4 A; the pmo-qa-auditor mode specs and package do not fire under #7503's D-4 A (the direct-write branch was not chosen); the implementation-execution pattern keeps its read-only sentence (FM-5 sweep row, PRESERVE: it concerns doing implementation work in the primary).

## Risk Register

| ID | Risk | Severity / likelihood | Mitigation / disposition | Owner stage |
|---|---|---|---|---|
| R1 | The edit lands in the wrong hook, so the new arm passes while the real gate is unchanged | HIGH / LOW | Affected Files corrected; the RED arms fail against main's `block-destructive.sh` | 6 |
| R2 | `/local-state/` admitted while un-ignored; a session-written `local-state/README.md` blocks #8022's fast-forward | HIGH / MEDIUM | D-LocalState C: subfolder-keyed arm, README and dot withholds, and the ignore pair ships in this release | 6, 12 |
| R3 | Self-governing hook: the deployed copy governs every session until Stage 12; a bare-checkout harness run leaves an untracked leftover | MEDIUM / HIGH | The worktree layout runs this branch's hook; `git status --porcelain` before and after every harness run; never stage the leftover | 6–8 |
| R4 | Isolated spokes are refused by the harness outside their worktree | HIGH / OBSERVED | Hub-promotion branch for #7503 (independent of the result); A′ bounds the rule by session shape | 5, 6 |
| R5 | Overclaim: prose says "every other write stays denied" while the shell channel is unguarded | MEDIUM / HIGH | The rule states ADR-231 D1's channel scope and A′ | 6 |
| R6 | Merge contention on the regenerated registry, the catalog views and the bridge with concurrent releases | MEDIUM / HIGH | Merge last; regenerate rather than hand-merge; Stage 9 A6.5 re-check | 9, 12 |
| R7 | New suite arms fail on the Linux leg | MEDIUM / LOW | Stage 7 reads the Linux job; register a known failure only with a filed defect | 7 |
| R8 | The parity check is vacuous | MEDIUM / MEDIUM | Mutated-table controls (P2, P3), hook mutants in both views (P4, P4b) and a specificity arm (P5); an inert mutant FAILs | 6–7 |
| R9 | Below-band composition: 10 raw points carry a full pipeline's fixed overhead | LOW / CERTAIN | A finding only; the operator ruled the composition stands | — |
| R10 | Rollback leaves data: files written into the homes after deploy persist after a revert, and reverting the ignore pair would un-ignore them | LOW / LOW | The ignore pair ships in its own commit and is kept by a rollback; D-Rollback's ordered re-keying | 12–13 |
| R11 | AC ordinals shift after the Tier-1 deltas | LOW / CERTAIN | Rows re-bound in § Verification Plan at Commit 0 | 6 |
| R12 | The Stage-12 deploy carries every hook change since the last deploy | LOW / CERTAIN | The Stage-12 deploy record names each deployed hook change | 12 |
| R13 | A guard outside the platform refuses a worktree session's file-tool write into a home (the #8019 review's FM-1; the hub's R4m probe was allowed for a new file, and the pre-existing-file Edit axis is untested) | MEDIUM / MEDIUM | The rule calls the carve-out a permission, not a reachability promise, for every worktree-rooted session; a refusal is reported, never routed around through the shell; the Stage-13 live probe names its session shape and both tools, and a refusal from outside the platform is a finding routed to the operator, not a rollback event | 6, 13 |

## Cross-Issue Acceptance Criteria

**Cross-Issue Acceptance Criteria**
- [ ] **CIAC-1 (#8019 × #7503 on the -019 static set):** the release's hook revision admits a spoke-shaped Write to the exact analysis destination shape that #7503's standard names for a spoke-run audit. *Method:* `grep -c -F "T8019-CIAC1" core/hooks/tests/block-destructive.test.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.* The arm's behavior is graded by the hook-harness CI jobs.
- [ ] **CIAC-2 (#8019 × #7503 on `git-workflow.md` § Primary Checkout Discipline and `analysis-workspace-standard.md` § 1):** the rule's carve-out and the analysis standard's write path name the same analysis shape (`/analysis/<sub>/`) and the same channel scope: enforced on the file-write channel, and permitted on any channel inside the home, for a session whose file tools reach the main checkout. *Method:* declared, verification deferred to #8019 AC-4 and #7503 AC-1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-3 (#7503 × #7929 on the hub's spoke-return step):** a hub resuming after a cut-off can locate the audit output of every spoke that returned before the cut-off, whether promoted to the main checkout's home or still awaiting promotion. *Method:* declared, verification deferred to #7503 AC-2 and #7929 AC-2. *Graded at Stage 9 QC3.5 on the merged PR.*

**Lint (G4-06).** CIAC-LINT-SUMMARY recorded at Commit 0 in § Verification Evidence.

## Verification Plan

**AC baseline.** At Stage 4 (bodies read 2026-11-21, against `8ed5e273`): #8019 4 · #7503 3 · #7929 3. The plan-gate Tier-1 deltas added #8019 AC-5, AC-6 and AC-7, so the rows below are re-bound to the amended ordinals at Commit 0.

`ac_baseline: { #8019: 7, #7503: 3, #7929: 3, read_at: 8ed5e273d301f80bb0e281222e06a22432090ebb }`

**Revised suite targets (adversarial review FM-4, adopted at scope-lock).** 43 `T8019-*` arms. RED-1 expects 14 named failures against the unchanged hook (P4b is INERT before the change). GREEN on macOS: `block-destructive.test.sh` 2,474/2,474 and aggregate 5,482/5,482. Linux: 2,471 with 6 registered, aggregate 5,480, 20 FAIL all registered, `KNOWN-FAILURES: GREEN`.

### Per-Issue Verification

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #8019 | AC-1 | `grep -c -F "T8019-A" core/hooks/tests/block-destructive.test.sh` at least 7 | A1–A7 present; A1–A5 red against the unchanged hook; behaviour graded by the hook-harness CI jobs |
| #8019 | AC-2 | `grep -c -F "T8019-D" core/hooks/tests/block-destructive.test.sh` at least 16 [READER-GRADED — `git-workflow.md` names the shell channel as outside the enforcement and states A′] | D1–D16 present and passing; RED-2 recorded |
| #8019 | AC-3 | `grep -c -F "T8019-S" core/hooks/tests/block-destructive.test.sh` at least 5 | S1–S5 present, with an Agent-tool worktree payload cwd |
| #8019 | AC-4 | `grep -c -F "/local-state/<sub>/" core/rules/git-workflow.md` at least 1 [READER-GRADED — the three homes, the file-write channel scope, A′, the reach caveat and the amended spawned-spoke clause] | ≥1 (baseline 0) |
| #8019 | AC-5 | `grep -c -F "T8019-P" core/hooks/tests/block-destructive.test.sh` at least 6 | P1–P5 and P4b present; P1 reads AGREE and each mutant reads DISAGREE |
| #8019 | AC-6 | `grep -c -F "S-36" core/standards/instance-data-placement-standard.md` at least 1 [READER-GRADED — the S-36 row states the operator's D-S36 ruling and its residual] | ≥1; the wording records the ruling |
| #8019 | AC-7 | `grep -c -F "!/local-state/README.md" .gitignore` at least 1 [READER-GRADED — `git check-ignore` from the repository root matches a subfolder path under the home and does not match its README, recorded in the Stage-6 evidence] | ≥1 (baseline 0) |
| #7503 | AC-1 | `grep -c -i "spoke" core/standards/analysis-workspace-standard.md` at least 1 [READER-GRADED — a governed destination for a spawned spoke's audit output is named: the spoke returns the folder as text and the launching main session writes it at the workspace] | ≥1 (baseline 0) |
| #7503 | AC-2 | [DEFERRED — reproduction-and-observe at Stage 8 entry under A1, hub-executed: an isolated spoke runs one audit mode and returns its folder as text, the hub writes it at the main checkout's analysis home, the spoke's worktree is removed, and the dated folder is listed at the home] | dated folder present |
| #7503 | AC-3 | `grep -c -F "/analysis/*" .gitignore` at least 1 | ≥1 (baseline 1, non-regression) |
| #7929 | AC-1 | `grep -c -i "before each spoke launch" core/standards/hub-session-continuity.md` at least 1 | ≥1 (baseline 0) |
| #7929 | AC-2 | `grep -c -i "died" core/standards/hub-session-continuity.md` at least 1 [READER-GRADED — the resume state names the stage and gate, the next action, and every spoke in flight with its died-test] | ≥1 (baseline 0) |
| #7929 | AC-3 | `grep -c -i "resume pointer" core/standards/hub-session-continuity.md` at least 1 [READER-GRADED — a home outside the status-only ledger, named as a member of S-01, with its class, governed home and today's token] | ≥1 (baseline 0) |

At Commit 0 most rows read FAIL by design: no arm or text carrying them exists yet. They turn PASS as each slice lands.

**Release-level verification.** `python3 core/deploy/tools/build-hook-registry.py --check` and `python3 core/deploy/tools/build-process-catalog.py build --check` exit 0; the CIAC lint is re-read at Stage-6 entry and at Stage 9; the Stage-13 live probe (below) is the first live proof of the arm.

## Delivery Strategy · Rollback Strategy

- **Delivery.** One branch, one PR, slices as commits in the order above, P0 serial, no force-push. The version stays unclaimed until the Stage-12 atomic claim. The deployed hook governs every session until the Stage-12 deploy (`deploy.sh --deploy`).
- **Test strategy for a self-governing hook.** Stages 6 and 7 run this branch's hook from the release worktree root (`bash core/hooks/tests/setup-ci-layout.sh`, then `bash .claude/hooks/tests/test-runner.sh`). No session may test `/local-state/` against the main checkout before deploy. The first live proof is post-deploy at Stage 13: from a named session shape (a main session rooted in a session worktree), a `Write` and an `Edit` to `<main>/local-state/<sub>/probe` are allowed and a write to `<main>/core/<probe>` is refused, then the probe file goes to trash.
- **Rollback trigger (operator, D-Rollback, adopted at scope-lock).** Roll back if the Stage-13 live probe shows a file write to `<main>/core/<probe>` allowed. Within 7 days of deploy, if `git status --porcelain -- local-state/` in the main checkout lists a path: a README is trashed, any other path means the ignore rule is fixed, and only then is the merge reverted. Trigger (b) is measured by `git log --all --name-only` plus `git ls-files`, searched for `resume-pointer`. A refusal from outside the platform at the live probe is a functional finding routed to the operator, not a trigger event (R13).
- **The sibling cards' drafted triggers.** #7503: roll back its slice if, in either of the next two releases that run an audit spoke, one folder a spoke reported `returned` is absent from the home at that release's Stage-13 close, or any audit spoke writes a main-checkout path outside `analysis/<subfolder>/`. #7929: roll back its slice if, in either of the next two releases whose hub resumes at least once, (a) a resumed hub repeats an action whose output already existed because it trusted the pointer, or (b) a resume pointer appears in a tracked file or a pushed branch. The scope-lock record does not restate these two cards' windows, so the two-release window stands as their designs drafted it [ASSUMPTION – CONFIRM].
- **Mechanics.** Revert the #8019 hook and rule commits on `main` and keep the ignore-pair commit (FM-3); redeploy (`deploy.sh --deploy`), which restores the prior `-019` static set. Per-card: revert that card's slice commits; for #7503 and #7929, rebuild `packages/release-hub.skill`. The version tag is retained (Tag Retention).
- **Reversibility.** MODERATE overall, because of the deployed-copy second step. CHEAP per slice before merge. Confidence HIGH.

## Quota Budget

**Verdict:** PASS (per `quota-budget-protocol.md` Checkpoint A)
**Parallel-eligible spokes per parallel stage (from the A2 Stage Applicability Matrix):** Stage 5: 3 · Stage 7: 3 · Stage 8: 3
**Per-spoke cost estimate:** ordinal band M, M, S (low–moderate, lowest), roughly 5–8 % of a 5-hour window per spoke (source: heuristic; no telemetry medians)
**Assumed/stated remaining usage-window envelope:** unstated at the plan gate; the conservative default of 50 % remaining applies
**Estimated cumulative draw % (worst parallel batch):** Stage 5 × 3 ≈ 15–24 %, about 30–48 % of the default envelope
**Routing:** PASS: proceed in parallel; serialize Stage 5 if the stated envelope is under about 48 % at launch
**Note:** Checkpoint B re-validates at every `Agent`-tool launch — wave or singleton, every stage (runtime, load-bearing) — with PROCEED/SERIALIZE/DEFER/REDUCE-scope for a wave and PROCEED/DEFER for a singleton; STAGGER is a secondary rate-limit-only defense, not a usage-window mitigation. Checkpoint B also gates on the host-API quota (`core`/`graphql` pools), combined DEFER-dominant (§ 4.3b). Checkpoint A stays usage-window-only (§ 3.1). Bands, the cumulative-draw budget and the host-API floor are `[CALIBRATE-AFTER-3]` MEDIUM.

## Parallelization Map (recorded 2026-11-27)

Serialize after `fs-boundary-judges-every-listed-verb-operand` and `issue-body-is-the-scope-of-record` (append-pattern and section-disjoint file contention; no hard edges); release-gate edge to `in-repo-home-is-guarded` (#8022); no Tier-S edge (empty mover-set); hard edge #8019 ← #8016 satisfied. Reconfirmed by the milestone scan at Stage 9.

## Release Outcome Statement

Worktree and spoke sessions write the main checkout's in-repo ignored homes and nothing else there, a spoke-run audit's output survives its worktree, the rule and the hook state the same carve-out, and the hub writes resume state ahead of each action.

## Release Class declaration

- **Class:** `novel` (D-ReleaseClass, operator, plan gate).
- **Fired:** novel (b), a Stage-5 D-decision (#7503's mechanism; D-LocalState keying). **Not fired:** cross-cutting (a), (b) and (c); routine (a) fails because two cards are P2.
- **Differentiation:** engagement Standard · Stage 9 depth Deep · Stage 5 ALL · Stage 13 window 30-day.
- **Release-identity mode:** versioned · when-to-version: WV-1 (a hook's behaviour changes).

## Operator Decisions — rendered

### Stage 4 plan gate (operator, 2026-11-28)

D1 approve (the plan, the Release Outcome Statement draft, the re-scope of #8019 and #7503, the Tier-1 body edits); **D-LocalState C** (subfolder-keyed arm, and this release ships the `/local-state/` ignore pair); **D-ReleaseClass** `novel`; **D-7502** leave out and record its re-home. Recorded determinations: D-Version minor (provisional `v5.15`, recomputed at Commit 0, claimed at Stage 12); D-C SINGLE; posture P0.

### Collective Review scope-lock (operator, 2026-11-28)

- **D-CR1 approve with adjusts.** The three cards lock as designed; every adversarial finding enters Stage 6 as a literal change. Ratified: #8019 D-1 to D-4 and the hub's D-5 and D-6; #7503 D-1 C, D-2 A, D-3 A, D-4 A and D-6 A; #7929 D-1 B, D-2 A, D-3 A, D-4 A, D-5 B, D-6 and D-7 A.
- **D-7 A′.** Any channel inside the homes, in their exact shapes, for a session whose file tools reach the main checkout. An Agent-tool isolated spoke writes the homes on no channel; its output reaches a home through the hub's promotion. A write any control refused is never re-attempted through the shell.
- **D-S36 A.** The skill-iteration workspace home is left out of the registered homes by ruling; the S-36 row records the ruling and the residual.
- **D-Rollback.** The numeric trigger with a 7-day window, re-keyed (§ Delivery Strategy · Rollback Strategy).

### Stage 8 escalation — #7503 AC-2 (operator, 2026-11-28; a scope-lock override)

- **A1 — the hub writes the folder.** Chosen over A2 (audits as separate sessions), B (ship with AC-2 not met), C (de-scope #7503) and hold. An audit-running spoke returns its folder's files as text in its final message; the launching hub's main session writes them at the analysis home and confirms them by the existing record; a file too large for one write, or a write a control refuses, goes to the operator. The non-isolated clause's shell write is withdrawn, because the harness guard is a control under D-7 A′. Unchanged: #8019, #7929, the scope lock for every other card, CIAC-3's intent, the Outcome limb. Reversibility MODERATE, confidence MEDIUM. Decision record: #9167, comment 7243362732; evidence: comment 7241422239.

### Stage 9 Plan Review — F-S8-01 (operator; scope-lock overrides)

- **NO-GO (2026-11-29).** To fix F-S8-01 (security — description withheld) in this release. The release returns to Stage 6 for #8019, scoped to that fix alone, then to a Stage 7 and Stage 8 re-check of #8019, one CI round and a Stage 9 re-GO. Decision record: #9172, comment 7261797703.
- **Class-closure extension (2026-11-30, D-FS801-Residual).** The residual the Stage-6 iteration reported is the same F-S8-01 class. The operator chose to close the whole class in this release, extending the NO-GO's scope-lock override; the iteration continues on #8019's Stage-6 sub-task. Decision record: #9155, comment 7269397020.
- **Admit-arm closure ruling (2026-11-30, D-FS801-NonArm).** Commit C9 as the closure of F-S8-01 for added and altered admit arms, with the parity reader's limits stated in this plan (DEV-28). The case outside that reader's reach goes to a private advisory the operator reports, with a different control as its follow-up. This extends the class-closure decision above. Decision record: #9155, comment 7276016342.

### Stage 8 re-check — F-S8-05 (operator, 2026-11-30; a scope-lock override)

- **Fix in this release.** The Stage 8 re-check found F-S8-05 (security — description withheld), a shape inside the admit-arm class the ruling above closed. The operator chose to fix it in this release, in #8019's test file, extending the admit-arm closure ruling. The release returns to Stage 6 for #8019, then to a Stage 7 and Stage 8 re-check, one CI round and the Stage 9 re-GO. Decision record: #9159, comment 7280698010.

### Stage 7 re-check — F-S7-01 (operator, 2026-11-30; a scope-lock override)

- **Positive recognition.** The Stage 7 re-check found F-S7-01 (security — description withheld), in the same class as F-S8-01 and F-S8-05. The operator chose to change the parity check's approach to positive recognition: inside the carve-out block every line must match a known shipped form, and anything unrecognised fails. The change is in #8019's test file only, and it closes the class by construction rather than shape by shape. The release returns to Stage 6 for #8019, then to a Stage 7 and Stage 8 re-check, one CI round and the Stage 9 re-GO. Decision record: #9157, comment 7289598977.

### Stage 9 Plan Review — re-GO (operator, 2026-12-01)

- **GO WITH CONDITIONS.** The conditions are documentation only and are discharged on the release branch at Stage 12, before the merge: DEV-28's claim reads "any code line", and its "edits outside the block" limit states that such an edit can keep the check from reading the block. Decision record: #9172, comment 7304462065.
- **F-S8-07** (security — description withheld): accepted under DEV-28's "edits outside the block" limit. There is no new code round, and it joins the private advisory follow-up.

## Deviation Log

| ID | Stage | Deviation | Basis |
|---|---|---|---|
| DEV-1 | 6 (Commit 0) | The Verification Plan is re-bound to #8019's seven criteria (AC-5, AC-6 and AC-7 added at the plan gate) and to the revised suite targets (43 arms, RED-1 14) | AC-Binding: amending a criterion obliges updating its bound row; review FM-4 |
| DEV-2 | 6 (Commit 0) | The File Change Matrix promotes every fired Stage-4 conditional row and adds the rows the designs and reviews added: `controls-prose-rule.md` (C-319), the bridge (D-5 A), `gate-efficacy-standard.md` (D-6 A), `.gitignore` (D-LocalState C), `operator.toml.template` (FM-5), the engineering-harness anchor pages (#7929's design), `release-hub/SKILL.md` and the playbook (D-5 B) | Stage-4 § 6 authoring contract rule 5 |
| DEV-3 | 6 (Commit 0) | #8019's commit C2 splits into C2a (the ignore pair) and C2b (the arms) | review FM-3, adopted at scope-lock |
| DEV-4 | 6 (Commit 0) | The Rollback Strategy carries the operator's numeric trigger in place of the Stage-4 qualitative one | D-Rollback |
| DEV-5 | 6 (Commit 0) | The design's AC-7 method (`git check-ignore` with an exit-status echo) is not a shape the plan verifier runs; the row's designated command is a `grep` on `.gitignore`, and the `check-ignore` result is a reader-graded limb recorded in the Stage-6 evidence | the plan verifier's executable shapes |
| DEV-6 | 6 (#8019) | The rule applies D-7 A′ beyond the shell paragraph: the carve-out bullet names "a main session, or a spoke launched without worktree isolation" where the design wrote "a main session or a spawned spoke", and the spawned-spoke bullet and the C-319 statement say an Agent-tool isolated spoke writes the homes on no channel | D-7 A′ is the top-precedence record; the design literal predates it |
| DEV-7 | 6 (#8019) | The regenerated hook registry moved 8 catalog line citations in the three engineering-harness pages, so commit C4 carries their anchor rewrite; the register row in C6 moved 10 more, rewritten in C6 | the catalog citation gate |
| DEV-8 | 6 (#8019) | RED-2 ran through the hook test runner rather than the suite alone: exporting the runner's scope-guard root in a session command is refused by `BLOCK-DESTRUCTIVE-023`, and without it a direct suite run reads the hooks as out of scope | a control firing, recorded in the Stage-6 output; the runner is the sanctioned path |
| DEV-9 | 6 (#8019) | A2 container: the threshold predicate selects the sub-issue container (more than five units, multi-file). The decomposition is the scaffolded Stage-6 sub-task #9155 plus the commit slices C1 to C6, listed as a checklist in the release PR body; no further sub-issues were created | the per-issue Stage-6 sub-task is the container Procedure 1 scaffolds |
| DEV-10 | 6 (#8019) | The `## Change Description` section (Stage 6 C1) is owed by the release's last Engineering slice (#7929), because the #7503 and #7929 slices are not yet built | Stage 6 C1 is authored before the PR is marked ready, at Stage 9 |
| DEV-11 | 6 (#7503) | D-7 A′ is applied directly to the design's literals, which were written under B with an A-delta table: the standard's Write-path row, the subsection's opening, both brief clauses and R-5 take the A′ text. CIAC-2's wording takes the A′ form; INT-1 gains a fourth check (§ Verification Evidence, #7503). The home-shape token is spelled `analysis/<sub>/…`, as the rule spells it, where the design wrote `<subfolder>` | the scope-lock's D-7 A′ and the #7503 review's CD-1; CIAC-2 asks for the same shape |
| DEV-12 | 6 (#7503) | The standard's new subsection sits after the § 1 Scope-boundary block, not before it as the design placed it, so that paragraph stays under § 1, where § 6 cites it | structure-preserving; same text |
| DEV-13 | 6 (#7503) | The bridge and `spoke-launch.md` cite the standard's subsection and the reference's new section by heading text (§ Spoke-run analysis, § Audit output), not by number as the design wrote | the reference-durability citation rule: a section of another document is named by its heading text |
| DEV-14 | 6 (#7503) | FM-3 ships one suffix form, the date-last `<name>-run<N>-<UTC date>/`, which keeps the standard's `<name>-YYYY-MM-DD/` shape; the AC-2 reproduction folder is `decision-audit-ac2-repro-<UTC date>/` | the review offered two precedents; only this one keeps the folder convention true |
| DEV-15 | 6 (#7503) | FM-2's return-time listing is a step of its own, R-0, bound to every spoke's return whether or not a row exists, and it also carries FM-1's listing of the hub's worktree for a spoke launched without isolation; its Stage-13 firing, before the orphan-state sweep, is stated in `spoke-launch.md` § Audit output only, and no Stage-13 file is edited | the listing exists for the run no brief predicted, which has no row to fire it |
| DEV-16 | 6 (#7503) | `release/skills/release-hub/SKILL.md` moves into the shared #7503/#7929 matrix group: #7503 sets `version:` to `v5.15`, the provisional next-free recorded at Commit 0, which binds at the Stage-12 claim and is restamped there if the claim lands elsewhere; the package is rebuilt in #7503's slice and again in #7929's, where the Stage-4 plan said one rebuild, and the matrix comment, the Contention Map, the Implementation Sequence and the Agent-Editability Read are reconciled to that | the #7503 review's matrix finding, adopted at scope-lock; the hub's Stage-6 routing on #9163 |
| DEV-17 | 6 (#7503) | A2 container: as DEV-9, the scaffolded sub-task #9163 plus the commit slices C7503-1 to C7503-3; the release PR body is left to the last Engineering spoke | the hub's Stage-6 brief: this spoke does not edit the PR title or body |
| DEV-18 | 6 (#7503) | C7503-3 lands as two commits, not one: a follow-on (`1c9ebc28`) rewords the At-return lead-in after `deploy.sh --check` Check 63 read it as a stated count of 2 over an eight-item list, and rebuilds the package; each pushed head stayed package-fresh | a gate finding fixed forward in a new commit; the shared branch is never rewritten |
| DEV-19 | 6 (#7929) | The CIAC-3 seam lands in `## Where the run stands`: each returned spoke's worktree path, as its Agent result named it, until that worktree is removed, and where the audit-output rows are. `## Spokes in flight` keeps only spokes not yet returned, and the pointer keeps four sections | #7503's Stage-6 seam; a fifth section would cascade into the register row's census |
| DEV-20 | 6 (#7929) | The liveness read (FM-1) is an unnumbered lead paragraph of § 4.2, and step 2 opens on its result. That satisfies both the hub's "§ 4.2 opens with" and the review's "step 2 opens with", and keeps the step numbers the lease and the handle rule cite | review FM-1 and CD-1; the hub's Stage-6 input |
| DEV-21 | 6 (#7929) | FM-5's rewrite once a launch or an arming returns its identifier is a sentence of the cadence, not a fifth moment, and it keeps the `checkpoint` of the launch or arming it completes; the `checkpoint` field keeps its five values | the review's guard on the counts (four moments, three surfaces, nine steps) |
| DEV-22 | 6 (#7929) | A citation of another document's section names it by heading text: the action-tracking standard's Action-Item Schema, the scheduler adapter's register and deregister section, and the continuity standard's resume-pointer section in the bridge, the README, the playbook and the register row, where the design wrote numbers | the reference-durability citation rule, as DEV-13 applied it |
| DEV-23 | 6 (#7929) | FM-1's lifetime rule is applied to the `## Bound to the account` cell as well as § 4.2 step 4: each row carries its lifetime and its due time, and a routine registered through the scheduler adapter is read, never re-armed | review FM-1 mitigation 2; the liveness read needs the due time |
| DEV-24 | 6 (#7929) | FM-3 is applied in a fifth place the review did not list, § 3.4's declared observable. The register row's falsification test is re-keyed to a skipped write followed by the next moment's record writes, and the residual is stated: a skipped write followed at once by a stop reads as a stop mid-checkpoint, and the record wins in both | review FM-3; the gate-efficacy standard's observable requirement |
| DEV-25 | 6 (#7929) | C7929-3 edits the playbook only. `SKILL.md` keeps `v5.15`, set by #7503's slice; the Implementation Sequence and the matrix's shared-group comment are reconciled to that | the hub's Stage-6 input |
| DEV-26 | 6 (#7929) | A2 container: as DEV-9, the scaffolded sub-task #9169 plus the slices C7929-1 to C7929-3. As the release's last Engineering spoke, this slice also authors `## Change Description` (discharging DEV-10) and finalizes the release PR body | the hub's Stage-6 brief |
| DEV-27 | 6 (#7503, A1 iteration) | #7503's mechanism changes from staging and promotion to the hub writing a returned folder. **The guard:** the harness refuses an Agent-tool subagent's file-tool write of a report file, with a message asking it to return findings as text, whether or not the spoke is isolated; it sits upstream of the analysis home and of `BLOCK-DESTRUCTIVE-019`, and neither Stage-5 probe met it, because R4 tested the home path and r4b's one-line `probe.md` was allowed. **The probes (hub-run):** the AC-2 reproduction's isolated spoke was refused its `SUMMARY.md` inside its own worktree, and no folder reached the home; an isolated subagent's `SUMMARY.md` was refused; a non-isolated subagent's `SUMMARY.md` was refused while its `probe.md` was allowed; the hub's main session was allowed a `SUMMARY.md` at the home. **The decision:** the operator's A1, a scope-lock override at Stage 8 (§ Operator Decisions — rendered). **What changed:** C7503-4 the standard's Write-path row and § Spoke-run analysis; C7503-5 the bridge's Procedure 4b and its isolation row, which still described staging; C7503-6 `spoke-launch.md` § Audit output, with one clause for both shapes in place of two, the without-isolation clause's shell write removed, R-5's `cp -R` and its per-file fallback replaced by per-file `Write` (which removes the fallback AI-005 questions; its disposition stays the hub's), and the package rebuilt. The `Analysis output:` forms are now `returned` and `none`. **Two details A1 did not specify, filled at Stage 6:** the returned folder travels under an `Analysis folder: <folder>/` line, each file's relative path followed by its content in a fenced block whose fence is longer than any fence inside the file; and the operator's copy command for a returned file the hub cannot write at the home takes as its source a copy the hub first writes with the file tools under the run's staging directory, in parts when the file is too large for one write. In this file, the #7503 Summary bullet, the Implementation Sequence note, the AC-1 limb, the AC-2 row and reproduction steps, the rollback trigger's form name and the Change Description's #7503 row are reconciled to A1. The earlier #7503 deviations and evidence stay as the record of the first build | the operator's A1 decision on #9167 (comment 7243362732), on the hub's reproduction evidence there (comment 7241422239); the hub's iteration input on #9163 (comment 7243369882) |
| DEV-28 | 6 (#8019, F-S8-01 iteration) | **The claim:** inside the `-019` carve-out block, any code line that is not a known shipped form fails the parity check (blank and comment lines are skipped, as bash skips them), and the block's admit arms are compared with the placement standard's registered homes. F-S8-01, F-S8-05 and F-S7-01 (each security — description withheld) are closed by it in this release. The fix began under the operator's Stage 9 NO-GO, was widened by the class-closure extension, was bounded to admit arms by the operator's ruling, and was extended by the F-S8-05 decision and then the F-S7-01 positive-recognition decision (§ Operator Decisions — rendered); all are scope-lock overrides scoped to that class. **Commit C12** rebuilds the `T8019-P` parity program on positive recognition. The test file holds the block's shipped forms as a list in the block's order, one entry per code line, with one slot for each registered home's admit arm in each view. A slot accepts only the canonical admit form over a closed set of characters. The program closes the block only once the list is fully read, and any other code line reads UNRECOGNIZED, so the verdict is DISAGREE. Two details the decision did not specify were filled at Stage 6, both stricter than its wording: the forms are held in order rather than as a set, and a slot's home may not stand ahead of a withhold arm of the same home in its view. C12 adds ten red-before arms, `T8019-P4v` to `T8019-P4ze`, and every earlier parity arm reads as before. `block-destructive.test.sh` goes from 2,493 to 2,503 assertions, and #8019's `T8019-*` arms from 62 to 72. **The check's limits, stated:** edits outside the block are outside the check, and such an edit can keep the check from reading the block; withhold arms are not compared with the table, and the behavioural deny arms own them; and the known-form list must be updated in the same commit as any edit to the block, because otherwise P1 reads DISAGREE. **The earlier slices:** commit C7 hardens the `T8019-P` parity program in `core/hooks/tests/block-destructive.test.sh` and adds two red-before mutant arms, `T8019-P4c` and `T8019-P4d`, beside `T8019-P4` and `T8019-P4b`. Commit C8 hardens it further and adds `T8019-P4e` to `T8019-P4g`. Commit C9 makes it recognise the form of every case arm in the block and adds `T8019-P4h` to `T8019-P4l`. Under the operator's F-S8-05 decision, commit C10 makes it read the block's bounds from code lines only and adds `T8019-P4m` to `T8019-P4t`, closing F-S8-05 (security — description withheld) within the same admit-arm class. Commit C11 makes it end the block only outside an arm body and adds `T8019-P4u`. C7 to C11 take `block-destructive.test.sh` from 2,474 to 2,493 assertions and the `T8019-*` arms from 43 to 62. The test file is the only file the six commits change. `core/hooks/block-destructive.sh` is not edited, so no registry regeneration is owed. The limits DEV-28 stated before C12 are superseded by those above: positive recognition reads every statement inside the block, so a statement outside the case arms no longer escapes the check. Details the iteration inputs did not specify were filled at Stage 6; they are recorded with the hub, not here. Nothing else in #8019's accepted build changes | the operator's Stage 9 NO-GO on #9172 (comment 7261797703), its class-closure extension on #9155 (comment 7269397020), its admit-arm ruling on #9155 (comment 7276016342), its F-S8-05 decision on #9159 (comment 7280698010) and its F-S7-01 positive-recognition decision on #9157 (comment 7289598977); the hub's iteration inputs on #9155 (comments 7261824429, 7280699224 and 7289600409) |

## Verification Evidence

Populated by each Engineering slice; § Commit 0 is this file's own.

### Commit 0

- Version half: PROCEED (`v5.15`; § Commit-0 Version Re-Verify Record).
- Manifest half and the CIAC lint: recorded in the Engineering Commit 0 message and in the #8019 Stage-6 output on #9155.

### #8019 (commits C1 to C6)

- **RED-1** (C1 against the unchanged hook): `block-destructive.test.sh` 2,474 assertions, 14 FAIL, exactly A1–A5, S1, MSG1, L5–L7, P1, P4, P4b and P5.
- **RED-2** (working tree only, never committed; the naive arms were undone by edit): an any-path arm with no withholds failed 16 (D4–D10, D16, S5, MSG1, L2–L4, P1, P4b, P5); a subfolder arm with no withholds failed 4 (D7, D10, MSG1, L3).
- **GREEN** on macOS from the worktree root, 30 suites: `block-destructive.test.sh` 2,474/2,474, aggregate 5,490/5,490, 0 FAIL. The block-destructive count equals the revised target; the aggregate is 8 above the 5,482 target, every one of them a PASS outside block-destructive, not reconciled per suite here. Linux was not run locally; the release PR's Linux job is its reading.
- **AC-7:** `git check-ignore` from the repository root — `local-state/zz-ac7/x` ignored (exit 0, by `/local-state/*`), `local-state/README.md` not ignored (exit 1, the negation), and the near-miss `local-state-x/y` not ignored (exit 1).
- **Registry and catalog:** `build-hook-registry.py --check` in sync; `build-process-catalog.py build --check`, `anchors resolve --check` and `check-process-catalog.py --pattern-arm not-run` each exit 0.
- **Doc links:** `check-doc-links.py` over the six changed markdown rule and reference files reports no broken reference (control: its `--self-test`, 12 fixtures).
- **Skill-package freshness:** `build-skill-packages.sh --skills-for-paths` over the 21 paths in the release diff names no skill (control: the release-hub skill file names `release-hub`).
- **Cascade sweep:** 16 superseded phrasings over the 14 cascade files, read by the same program at both revisions, total 24 on `origin/main` and 0 at the C6 head.
- **ADR index:** N/A — this release adds no record under `release/ADRs/` (as of #8019's slices).

**The F-S8-01 iteration (commit C7; DEV-28).** F-S8-01 (security — description withheld).

- **Slice.** C7 `e796fd8c` changes `core/hooks/tests/block-destructive.test.sh` only. It is signed (`%G?` = G) and fast-forwards the release tip `c34b06ea`.
- **RED** (working tree only, never committed): the two new arms, run against the unchanged parity program, read the missed state, AGREE, 2 of 2. The earlier parity arms read as before: P1 and P5 AGREE; P2, P3, P4 and P4b DISAGREE. The verdicts were read from the suite's own output lines, not inferred from a count.
- **GREEN** (the hardened program): the two new arms read DISAGREE. P1 and P5 read AGREE, and P2, P3, P4 and P4b read DISAGREE, each as before. No mutant is inert.
- **Mutant construction.** Each committed mutant was built once by the suite's own program into the spoke's run directory. Its diff against the hook shows two insertions, one in each view, and `bash -n` parses it (exit 0).
- **Further probes** (working tree only, removed by edit before C7; detail recorded with the hub): 8 more hook mutants, each read under both the unchanged and the hardened program.
  - 4 move from AGREE to DISAGREE.
  - 2 read DISAGREE under both.
  - 1 moves from DISAGREE to AGREE: a mutant that changes no behaviour of the hook, now read correctly.
  - 1 reads AGREE under both: a residual, recorded with the hub.
  - The unchanged program's copy reads the shipped hook AGREE, its control.
- **Hook suites** (from the worktree root, after the layout build): 30 suites, `AGGREGATE: PASS=5492 FAIL=0`, and `block-destructive.test.sh` 2,476/2,476. These are the earlier 5,490 and 2,474 plus the two new arms. `ghsa-xxjm-long-input-matchers.test.sh` reads 37, as before. `git status --porcelain --untracked-files=all` showed only the test edit before the layout build and read clean after the run.
- **CI** on `e796fd8c`: 63 of 63 checks pass, including `Hook test harness (macOS)` and `Hook test harness (Linux)`. The release PR reads `MERGEABLE` and `CLEAN`. Linux was not run locally; the Linux job is its reading.
- **Registry:** `build-hook-registry.py --check` reads in sync. The hook is not edited.
- **Plan verifier and lint, after this plan edit.** `verify-release-plan.sh` exits 0 with the roll-up 11 PASS / 0 FAIL / 4 SKIP / 7 UNRUNNABLE / 0 ERROR over 22 records. That equals its reading on this file before the edit, record for record (control: a comparison over 28 extracted table rows). FCM-COVERAGE is PASS at 46 declared and 46 interpreted, and FCM-1 is PASS. `--ciac-lint` reads declared=3, parsed=3, clean=1, declared-deferral=2, flagged=0.
- **ADR index:** N/A — this iteration adds no record under `release/ADRs/`.

**The F-S8-01 closure for admit arms (commits C8 and C9; DEV-28).** F-S8-01 (security — description withheld), under the operator's class-closure extension and admit-arm ruling (§ Operator Decisions — rendered).

- **Slices.** C8 `f852741c` and C9 `e320e284` each change `core/hooks/tests/block-destructive.test.sh` only. Both are signed (`%G?` = G). C8 fast-forwards `656ac854`, and C9 fast-forwards C8.
- **C8 RED** (working tree only, never committed): the three new arms `T8019-P4e` to `T8019-P4g`, run against the C7 parity program, read the missed state, AGREE, 3 of 3. Every earlier parity arm reads as before. The verdicts were read from the suite's own output lines.
- **C8 GREEN:** the three new arms read DISAGREE. P1 and P5 read AGREE, and P2, P3, P4, P4b, P4c and P4d read DISAGREE, each as before. No mutant is inert, and the shipped hook reads AGREE.
- **C9 RED** (working tree only, never committed): the five new arms `T8019-P4h` to `T8019-P4l`, run against the C8 parity program, read the missed state, AGREE, 5 of 5. `T8019-P4h` was read in-suite against the committed C8 program. The other four were read by a copy of the C8 program that is byte-identical to the committed one over its 94-line body.
- **C9 GREEN:** all 16 `T8019-P` arms PASS. P1 and P5 read AGREE; P2, P3, P4 and P4b to P4l read DISAGREE. No mutant is inert, and the shipped hook reads AGREE.
- **Mutant construction.** Each new mutant was built once by the suite's own program into the spoke's run directory. Its diff against the hook shows the intended insertions, and `bash -n` parses it (exit 0).
- **The final probe table** (working tree only, removed by edit before each commit; detail recorded with the hub): 26 hook mutants, each read under the C8 program and under C9, and each parsed by `bash -n`.
  - 22 are added or altered admit arms, the class the hardened reader covers. All 22 read DISAGREE under C9; 8 of them read AGREE under C8.
  - 1 changes no behaviour of the hook and reads AGREE under both, correctly.
  - 3 are statements outside the case arms. They read AGREE under both, and they are outside the reader's reach (the limits below).
  - The shipped hook reads AGREE under both.
- **The reader's limits, stated.**
  - Statements outside the case arms are outside the reader's reach. That case goes to a private advisory the operator reports, with a different control as its follow-up.
  - Withhold arms are not compared. The behavioural deny arms own that case.
  - Edits outside the `-019` block are invisible to the parity program by construction.
- **Hook suites** (C9, from the worktree root, after the layout build; read, not predicted): 30 suites, `AGGREGATE: PASS=5500 FAIL=0`. `block-destructive.test.sh` reads 2,484 of 2,484, the C7 reading of 2,476 plus the eight arms of C8 and C9; `ghsa-xxjm-long-input-matchers.test.sh` reads 37, as before. `git status --porcelain --untracked-files=all` showed only the two held files before the layout build and after the run. C8's own local runner read `block-destructive.test.sh` 2,479 of 2,479 and was stopped before it finished, so C8 has no local aggregate. Linux was not run locally; the release PR's Linux job is its reading.
- **Registry:** `build-hook-registry.py --check` reads in sync. The hook is not edited.
- **Plan verifier and lint, after this plan edit.** `verify-release-plan.sh` exits 0 with the roll-up 11 PASS / 0 FAIL / 4 SKIP / 7 UNRUNNABLE / 0 ERROR over 22 records. That equals its reading before the F-S8-01 iteration, record for record. FCM-COVERAGE and FCM-1 are PASS. `--ciac-lint` reads declared=3, parsed=3, clean=1, declared-deferral=2, flagged=0.
- **ADR index:** N/A — the closure adds no record under `release/ADRs/`.

**The F-S8-05 closure (commits C10 and C11; DEV-28).** F-S8-05 (security — description withheld), under the operator's F-S8-05 decision (§ Operator Decisions — rendered).

- **Slice.** C10 `db77f308` changes `core/hooks/tests/block-destructive.test.sh` only. It is signed (`%G?` = G) and fast-forwards the release tip `5ffdd962`.
- **RED** (working tree only, never committed): the eight new arms `T8019-P4m` to `T8019-P4t`, run in-suite against the committed C9 parity program, read the missed state, AGREE, 8 of 8, none inert. Every earlier parity arm read as before: P1 and P5 AGREE; P2, P3, P4 and P4b to P4l DISAGREE. The verdicts were read from the suite's own output lines.
- **GREEN:** all 24 `T8019-P` arms PASS. P1 and P5 read AGREE; P2, P3, P4 and P4b to P4t read DISAGREE. No mutant is inert, and the shipped hook reads AGREE. This was read from the suite's pass count (an arm passes only on its expected verdict), against the RED run in which the same eight arms failed with an actual AGREE.
- **Mutant construction.** Each new mutant was built once by the suite's own program into the spoke's run directory. Seven of the eight parse under `bash -n` (exit 0), and each one's line count grows by exactly its intended insertions. A guard refused the command that builds the eighth outside the suite, so that mutant is read in-suite only.
- **The bounded state sweep** (detail recorded with the hub): every point where the parity program changes state from a line's text was tried against the sweep's trigger set. Eight triggers let an added or altered admit arm go unread, and each has its own arm above. The rest already read DISAGREE, or fall outside the admit-arm class and are recorded with the hub.
- **C11 slice.** C11 `a4a73a04` changes `core/hooks/tests/block-destructive.test.sh` only. It is signed (`%G?` = G) and fast-forwards `ab8995eb`. It brings one more trigger the hub ruled inside the admit-arm class under the existing rulings.
- **C11 RED** (working tree only, never committed): the new arm `T8019-P4u`, run in-suite against the committed C10 parity program, reads the missed state, AGREE, 1 of 1, not inert. The other 24 `T8019-P` arms read as before. The verdicts were read from the suite's own output lines.
- **C11 GREEN:** all 25 `T8019-P` arms PASS. P1 and P5 read AGREE; P2, P3, P4 and P4b to P4u read DISAGREE. No mutant is inert, and the shipped hook reads AGREE. This was read from the suite's pass count, against the C11 RED run.
- **C11 mutant construction.** The new mutant was built once by the suite's own program text into the spoke's run directory. It parses under `bash -n` (exit 0), and its line count grows by exactly its intended insertions. One further shape the sweep raised was built the same way and does not parse under the hook's interpreter (`bash -n` exits 2), so it was dropped with no arm.
- **Hook suites** (from the worktree root, after the layout build; read, not predicted). C10: 30 suites, `AGGREGATE: PASS=5508 FAIL=0`; `block-destructive.test.sh` 2,492 of 2,492, the C9 reading of 2,484 plus the eight new arms. C11: 30 suites, `AGGREGATE: PASS=5509 FAIL=0`; `block-destructive.test.sh` 2,493 of 2,493, the C10 reading plus `T8019-P4u`. `ghsa-xxjm-long-input-matchers.test.sh` reads 37 in both, as before. For C10, `git status --porcelain --untracked-files=all` showed one untracked file, left by a stopped source-tree run of the suite, beside the held edit before the layout build and after the run; it was never staged, and it was removed before C11. For C11 it showed only the held test edit before the layout build and only the held plan edit after the run. Linux was not run locally; the release PR's Linux job is its reading.
- **Registry:** `build-hook-registry.py --check` reads in sync. The hook is not edited.
- **Plan verifier and lint, after this plan edit.** `verify-release-plan.sh` exits 0 with the roll-up 11 PASS / 0 FAIL / 4 SKIP / 7 UNRUNNABLE / 0 ERROR over 22 records, equal to its reading before this iteration. FCM-COVERAGE is PASS at 46 declared and 46 interpreted, and FCM-1 is PASS. `--ciac-lint` reads declared=3, parsed=3, clean=1, declared-deferral=2, flagged=0.
- **ADR index:** N/A — this closure adds no record under `release/ADRs/`.

**The F-S7-01 closure (commit C12; DEV-28).** F-S7-01 (security — description withheld), under the operator's positive-recognition decision (§ Operator Decisions — rendered).

- **Slice.** C12 `cc3ef468` changes `core/hooks/tests/block-destructive.test.sh` only. It is signed (`%G?` = G) and fast-forwards the release tip `56432e39`, the hub's merge of `origin/main`.
- **RED** (working tree only, never committed): the ten new arms `T8019-P4v` to `T8019-P4ze`, run in-suite against the committed C11 parity program, read the missed state, AGREE, 10 of 10, none inert. Every earlier parity arm read as before: P1 and P5 AGREE; P2, P3, P4 and P4b to P4u DISAGREE. The verdicts were read from the suite's own output lines.
- **GREEN:** all 35 `T8019-P` arms PASS. P1 and P5 read AGREE; P2, P3, P4 and P4b to P4ze read DISAGREE. No mutant is inert, and the shipped hook reads AGREE. This was read from the suite's pass count (an arm passes only on its expected verdict), against the RED run in which the same ten arms failed with an actual AGREE.
- **Mutant construction.** Each new mutant was built once by the suite's own program text into the spoke's run directory. All ten parse under `bash -n` (exit 0), differ from the hook, and grow by exactly their intended lines.
- **The known-form list against the hook.** The list's 97 entries equal the block's 97 code lines, entry for entry, with the 9 slot lines excepted: 0 differences. Control: the same comparison against a copy with one word changed reads 1 difference.
- **The self-adversarial pass** (detail recorded with the hub). 20 further mutants inside the block, over the families the decision named:
  - 18 read DISAGREE.
  - One gives no verdict in the local reading and DISAGREE in a second reading. Neither is AGREE, so it fails closed.
  - The one benign control reads AGREE, correctly.
  - Shapes outside the block were reported to the hub and not built.
- **Hook suites** (from the worktree root, after the layout build; read, not predicted): 30 suites, `AGGREGATE: PASS=6703 FAIL=0`.
  - `block-destructive.test.sh` reads 2,503 of 2,503: the C11 reading of 2,493 plus the ten new arms.
  - The base merge `56432e39` changed two suites, read as they now stand: `block-fs-boundary.test.sh` 1,506 and `ghsa-xxjm-long-input-matchers.test.sh` 37.
  - Against C11's 5,509, ten of the aggregate's rise are this slice's arms. The rest arrived with the merged suites and is not reconciled per suite here.
  - `git status --porcelain --untracked-files=all` showed the held test and plan edits before the layout build, and only the held plan edit after the run (C12 was committed in between).
  - Linux was not run locally; the release PR's Linux job is its reading.
- **Registry:** `build-hook-registry.py --check` reads in sync. The hook is not edited.
- **Package freshness:** `build-skill-packages.sh --skills-for-paths` names no skill for the two changed files (control: the `release-hub` skill file names `release-hub`).
- **Plan verifier and lint, after this plan edit.**
  - `verify-release-plan.sh` exits 0 with the roll-up 11 PASS / 0 FAIL / 4 SKIP / 7 UNRUNNABLE / 0 ERROR over 22 records, equal to its reading before this iteration.
  - AC-5 is PASS at 36 `T8019-P` occurrences.
  - FCM-COVERAGE is PASS at 46 declared and 46 interpreted, and FCM-1 is PASS.
  - `--ciac-lint` reads declared=3, parsed=3, clean=1, declared-deferral=2, flagged=0.
- **ADR index:** N/A — this closure adds no record under `release/ADRs/`.

### #7503 (commits C7503-1 to C7503-3)

- **Slices.** C7503-1 `37cc399e` (the standard), C7503-2 `b7e44907` (the bridge), C7503-3 `bfbafec8` (`spoke-launch.md`, the `SKILL.md` `version:` and the package, in a `pmo-skill-editor` Mode A session whose sentinel was minted by the session tool, ended after the commit, and never staged), and its follow-on `1c9ebc28` (one lead-in sentence and the package, in a second such session).
- **`deploy.sh --check`** (at `bfbafec8`): two FAIL rows. `release-body-drift` names published releases, none of this card's files. `count-structure` (Check 63) named `spoke-launch.md`'s At-return lead-in, which stated a count of 2 over the eight-item R-0 to R-7 list; `1c9ebc28` rewords it. `check-count-structure.py` then reads no finding in the file (controls PASS), and its six remaining findings sit in files this release does not change. Check 6 reads `release-hub` OK; Check 7 reads 55 packages content-fresh; Check 10 reads `release-hub` OK at `bfbafec8`; Check 14 reports no broken reference. The `release-hub` installed-copy DRIFT rows and Check 9's mirror warning for `git-workflow.md` are expected before the Stage-12 deploy.
- **Hook suites** (a non-regression read; this card changes no hook), from the worktree root at the C7503-3 head: 30 suites, `AGGREGATE: PASS=5490 FAIL=0`, `block-destructive.test.sh` 2,474/2,474, equal to the #8019 reading. `git status --porcelain` read clean before the layout build and after the run. Linux was not run locally; the release PR's Linux job is its reading.
- **AC-1** (plan row): `grep -c -i "spoke"` on the standard reads 15 (baseline 0). Reader-graded limb: the subsection Spoke-run analysis names the workspace for a spoke launched without isolation and the in-worktree staging plus the launching session's promotion for an isolated one; the Write-path row bounds the writer by session shape and names the file-write channel. `grep -c -F "Analysis output:"` reads 3 (baseline 0).
- **AC-2:** the first reproduction (action item AI-002, #9167 comment 7241422239) read NOT MET as built, because the harness refused the spoke's `SUMMARY.md` write (DEV-27). DEFERRED to the hub's re-run under A1 at Stage-8 entry, by the steps below, once #7503's Stage 7 has re-run.
- **AC-3** (plan row): `grep -c -F "/analysis/*" .gitignore` reads 1 (non-regression). `git check-ignore -q --no-index` from the root: `analysis/zz-7503-ac3-2000-01-01/SUMMARY.md` exit 0 (ignored); the near-miss `analysis/README.md` exit 1 (tracked, not ignored).
- **CIAC-1 / INT-2:** `grep -c -F "T8019-CIAC1"` on `block-destructive.test.sh` reads 1; its payload, `analysis/zz-8019-ciac-2000-01-01/SUMMARY.md` from an Agent-tool worktree working directory, is the destination shape the standard names for a spoke launched without isolation.
- **CIAC-2:** "file-write channel" reads 1 in the standard and 2 in `core/rules/git-workflow.md`; both texts permit any channel inside the home for a session whose file tools reach the main checkout.
- **CIAC-3:** `grep -c -F "analysis output of spoke #"` on `spoke-launch.md` reads 3. The row class is the one #7929's resume state cites. A residual for #7929: R-0's Stage-13 listing, and a resumed hub's listing, need each spoke worktree's path, which lives in the Agent result, so a resume state that does not record those paths cannot run them.
- **INT-1** (the standard against #8019's rule; four checks, the fourth added under D-7 A′): (1) the home shape `analysis/<sub>/` reads 1 in each; (2) "file-write channel", as above; (3) "never re-attempted through the shell" reads 2 in the standard and 1 in the rule; (4) "on no channel", the isolated spoke writing the homes on no channel, reads 2 in the standard and 2 in the rule. Graded at Stage 8 Phase B.
- **Package and catalog.** `build-skill-packages.sh --skills-for-paths` (paths on stdin) names no skill for the standard or the bridge, and names `release-hub` for `spoke-launch.md` (control). `deploy.sh --check-package-freshness` reads 55 packages content-fresh after the rebuild. `build-process-catalog.py anchors resolve --check` passes after each slice (486 of 486 citations current). `check-doc-links.py` reports no broken reference in the bridge (control: `--self-test`, 12 fixtures).
- **Corpus hygiene, C7503-3's 49 added lines:** issue-reference, home-path, handle, raw-URL, markdown-link, strikethrough, placeholder, bypass-token and numbered-section-citation probes read 0, each of 9 planted controls firing; `path-leak-patterns.sh --scan-file` exits 0 on `spoke-launch.md` and 1 on a planted home path.
- **Plan verifier and lint, after this card's plan edit.** `verify-release-plan.sh --ciac-lint` reads declared=3, parsed=3, clean=1, declared-deferral=2, flagged=0. The verifier reads #7503 AC-1 UNRUNNABLE by design (its grep limb PASS at 15, a reader-graded limb following) and AC-3 PASS; FCM-COVERAGE PASS with 46 declared and 46 interpreted, as at #8019's slices; FCM-1 PASS; the three #7929 rows FAIL as expected, unbuilt. `claim-version.sh --verify-stamp` OK, a plan-only manifest: the claim does not stamp the `SKILL.md` `version:` line.
- **ADR index:** N/A — #7503 adds no record under `release/ADRs/`.

**The A1 iteration of #7503 (commits C7503-4 to C7503-6; DEV-27).**

- **Slices.** C7503-4 `2348a618` (the standard's Write-path row and § Spoke-run analysis), C7503-5 `e0ea6343` (the bridge's Procedure 4b and isolation row), C7503-6 `9f91d0f4` (`spoke-launch.md` § Audit output and the `release-hub` package, in a `pmo-skill-editor` Mode A session minted by the session tool, ended after the commit and never staged; `SKILL.md` untouched at `v5.15`).
- **AC-1** (plan row): `grep -c -i "spoke"` on the standard reads 18. Reader-graded limb: § Spoke-run analysis names the governed destination, a spoke returning the folder as text and the launching main session writing it at the workspace, and the Write-path row keeps the carve-out's permission and channel scope and states the harness guard on top of them.
- **AC-2:** DEFERRED to the re-run under A1, by the steps below.
- **AC-3** (plan row): `grep -c -F "/analysis/*" .gitignore` reads 1 (non-regression).
- **CIAC-2:** "file-write channel" reads 1 in the standard and 2 in `core/rules/git-workflow.md`, as at the first build; the Write-path row's permission sentence is unchanged.
- **CIAC-3:** `analysis output of spoke #` occurs 2 times in `spoke-launch.md`, against 3 before, because the two row descriptions are now one. The continuity standard's citations — the § Audit output heading prefix, the row prefix and "the promotion steps" — read true against the new text, which defines promotion as the hub writing the returned files; that standard is not edited (A1 leaves #7929 unchanged).
- **INT-1** (four checks, standard and rule): (1) `analysis/<sub>/` 1 and 1; (2) "file-write channel" 1 and 2; (3) "never re-attempted through the shell" 2 and 1; (4) "on no channel" 2 and 2. Each equals the first build's reading. Check 4 now covers every audit spoke in the standard, not only an isolated one; the rule's isolated-spoke sentence stays true under it. Graded at Stage 8 Phase B.
- **Stale-term sweeps**, the same command over the same file before and after: `spoke-launch.md` (staged, `cp -R`, `diff -r`, byte-identical, shell write, the `written` form) 9 occurrences to 0; the bridge's staged-folder phrasings 3 to 0; the standard's staging and promotion terms 13 to 2, the 2 being the K5 promotion path in § 4 and § 5, present before as well. The `Analysis output: returned` form reads 1 in the standard and 1 in `spoke-launch.md`.
- **Per-file checks.** `check-count-structure.py` reads no finding in any of the three files (controls PASS); `check-doc-links.py --require-targets` reports no broken reference in them; `path-leak-patterns.sh --scan-file` exits 0 on `spoke-launch.md` against 1 on a planted home path; `build-process-catalog.py anchors resolve --check` reads 486 of 486 current after the bridge edit; `build-skill-packages.sh --skills-for-paths` names `release-hub` for `spoke-launch.md`, and `deploy.sh --check-package-freshness` reads 55 content-fresh after the rebuild. Over the added lines of the three files against the iteration base `ea297b4` (42, 4 and 23 lines), one probe per class per file, each class with its own planted control (fired) and near-miss (not fired): issue-reference, home-path, handle, raw-URL, strikethrough, placeholder and bypass-token read 0 in all three. The section-number class reads 2 in the standard, both same-document citations (§ 1.1 and § 6), and 0 in the other two. The markdown-link class reads 1 line in the bridge, the rewritten Cross-reference line, which carries the same two link targets it carried before, under the file's `allow-link` marker; 0 in the other two.
- **Hook suites** (a non-regression read; this iteration changes no hook), from the worktree root at the C7503-6 head: 30 suites, `AGGREGATE: PASS=5490 FAIL=0`, `block-destructive.test.sh` 2,474/2,474, equal to every earlier reading in this release. `git status --porcelain --untracked-files=all` read clean before the layout build and showed only the uncommitted plan file after the run. Linux was not run locally; the release PR's Linux job is its reading.
- **`deploy.sh --check`** (at the C7503-6 head, with this plan edit not yet committed; not re-run at the plan commits): exit 1, with the same two FAIL rows as at the earlier heads, neither naming a file this release changes: `release-body-drift` (published releases) and `count-structure` (Check 63; the same six sites in `SECURITY.md`, ADR-232, `operator-instance-home-and-isolation-key.md` and `release-notes-standard.md`). Check 6 reads `release-hub` OK; Check 7 reads 55 packages content-fresh; Check 10 reads `release-hub` OK at `bfbafec8`, the last commit touching its `SKILL.md`, which this iteration does not edit; Check 14 reports no broken cross-reference. The installed `release-hub` copies read DRIFT and Check 9 warns on the `git-workflow.md` mirror, both expected before the Stage-12 deploy.
- **Plan verifier and lint, after this plan edit.** `verify-release-plan.sh` exits 0 with the roll-up 11 PASS / 0 FAIL / 4 SKIP / 7 UNRUNNABLE / 0 ERROR over 22 records, equal to the reading after #7929's slice. #7503's rows: AC-1 UNRUNNABLE by design, its grep limb PASS at 18 with a reader-graded limb following; AC-2 SKIP, declared-deferred to the re-run; AC-3 PASS at 1. FCM-COVERAGE is PASS at 46 declared and 46 interpreted, and FCM-1 is PASS. `--ciac-lint` reads declared=3, parsed=3, clean=1, declared-deferral=2, flagged=0. `claim-version.sh --verify-stamp` OK, a plan-only manifest.
- **ADR index:** N/A — the A1 iteration adds no record under `release/ADRs/`.

**AC-2 reproduction under A1 — the hub's exact steps (at Stage-8 entry, after #7503's Stage 7 re-run passes).** Follow the release branch's `spoke-launch.md` § Audit output, because the deployed skill lags until Stage 12. Paths in posted evidence use the sanctioned forms only. The spoke stays isolated, because the run overwrites a tracked summary; under A1 the clause is the same in either shape, so this is the shape with a worktree to remove.

1. **Name and snapshot.** The folder name is `decision-audit-ac2-repro-<UTC date>/`, a reproduction name that cannot take the day's real audit name (FM-3). List the home and confirm it is absent; the first reproduction wrote nothing there, but if the name is taken, use `decision-audit-ac2-repro-run<N>-<UTC date>/` per launch step 2. Snapshot `git -C <main checkout> status --porcelain`, and the hub worktree's own `git status --porcelain` and `ls analysis/` (FM-1's containment read), to files in the hub's staging directory.
2. **Open the row** by launch step 3, with `source_sub_task` #7503's Stage-8 sub-task, and read it back. Its description begins `analysis output of spoke #`.
3. **Launch.** Make the last Bash call end inside the hub's release worktree. Then `Agent({subagent_type: "general-purpose", description: "AC-2 reproduction — #7503", model: "opus", isolation: "worktree", run_in_background: false, prompt: <brief>})`. The brief tells the spoke to run `pmo-qa-auditor` Mode J over the narrowest window its spec admits (`to_release` the most recent terminal release-log row, `from_release` the row immediately before it); to name its folder by the step-1 name instead of the mode's default; to carry the clause of launch step 4 verbatim, which replaces the mode's own instruction to write the folder; to let the run overwrite `release/releases/decision-health-summary.md` in its worktree as the spec says, but to commit, push, comment and open nothing; and to return its `Analysis folder:` block and its `Analysis output:` line in its final message, since it has no sub-task.
4. **Sensitivity arm.** Before writing, `ls` the destination at the home. Expected: "No such file or directory".
5. **Return, R-0 to R-7.** R-0 lists the spoke worktree's `analysis/`, at the path the Agent result names: expected, only `README.md`, because the spoke wrote no folder. R-1 reads `Analysis output: returned (<N> files)` from the final message. R-3: the source is the `Analysis folder:` block, and its file count equals `<N>`. R-5: `Write` each file at its relative path under the destination, never through the shell. R-6: record the listing, the count and the `check-ignore` result. R-7: set the row `done`; the run's tracked change is the reproduction's summary overwrite, which step 6 discards, so no carry and no `deferred-edit` row. No staged copy exists, so nothing is trashed.
6. **Remove the worktree**, every command run from the hub's own release worktree, never in the primary: `git -C <spoke worktree> checkout -- release/releases/decision-health-summary.md`; `git worktree remove <absolute spoke-worktree path>`; then `git branch -d <its worktree-agent branch>`. If `-d` refuses, leave the branch to the orphan-state sweep. Never use `-D`.
7. **Observe.** `ls -1 <home>/<the step-1 folder>/` lists `SUMMARY.md` and `findings-register.md`. `git -C <main checkout> worktree list --porcelain` has no entry for the spoke's worktree. `git -C <main checkout> check-ignore -q <home>/<the step-1 folder>/SUMMARY.md` exits 0. The row reads `done`. Both step-1 snapshots are unchanged.
8. **Post the evidence** on #7503's Stage-8 sub-task, naming the folder a reproduction run whose summary was discarded, and naming any control the spoke reported. The Stage-8 spoke re-runs step 7's `ls` and `check-ignore` read-only. Expected: the folder is present at the home and the worktree is gone, so AC-2 is MET.

### #7929 (commits C7929-1 to C7929-3)

- **Slices.** C7929-1 `d1b27927` (the continuity standard, the hub-state README and the bridge's Procedure 0b clause), C7929-2 `4174b0b8` (the gate-coverage register row and the anchor rewrite), C7929-3 `63e3df81` (the four playbook clauses and the `release-hub` package, in a `pmo-skill-editor` Mode A session whose sentinel was minted by the session tool, ended after the commit, and never staged; `SKILL.md` untouched).
- **The design's arms script**, run from the worktree root. RED at `ef595d61`: T7929-1..8 all 0 except T7929-5b at 1, which #7503's slice had already turned; S1–S5 1, 9, 1, 1, 0; C1–C4 1, 1, 36, 1. GREEN at the C7929-3 head: T7929-1 4, -2 5, -3 5, -4a/4b/4c/4d 1/1/1/0, -5a/5b 1/1, -6 1, -7 1, -8 4; S1–S5 1, 9, 1, 1, 1; C1–C4 1, 1, 37, 1. Every value equals the design's GREEN column.
- **Scope-lock literal arms** (16, over the § 3.4 and § 4 extracts and the register row), each 0 at RED and 1 at the head, each with a sensitivity control (the literal planted in a probe string, read 1) and a specificity control (a near-miss, read 0): FM-1 the liveness read, the stand-down hand-off and handles by lifetime; CD-1 the lease's superseded rule and § 4.2 step 6; FM-2 the `date -u` stamp, the file-time read-back and the five-minute tolerance; FM-3 the mid-checkpoint class, the excluded spoke rows and the register row's comparison set; FM-4 the `Post-push mergeability:` marker and the recorded heading literal; FM-5 the `agent-*` discovery step and the field filled once the launch returns it; the CIAC-3 seam's returned-spoke paths. The extracts read 0 bytes at RED for § 3.4, which did not exist, so a whole-file count was read too: three literals the standard already carried elsewhere (`superseded`, `date -u`, `spoke:#N`) read 2, 2 and 1 at RED and 3, 3 and 2 at the head.
- **AC rows** (plan): AC-1 `grep -c -i "before each spoke launch"` reads 2; AC-2 `grep -c -i "died"` reads 13; AC-3 `grep -c -i "resume pointer"` reads 13; each baseline 0. Reader-graded limbs: § 4.2 names the stage and gate, the next action, every spoke in flight with its died-test, and the account-bound handles; § 3.4 names the S-01 membership, the class Working state, `/local-state/release-runs/`, today's path through the hub-state token, no new surface, and the ledger rule.
- **CIAC-3 and INT-1:** § 4.2 step 3 reads the rows whose description begins `analysis output of spoke #` with status `open` or `in-flight`, cites `spoke-launch.md` § Audit output and restates none of its return steps; `## Where the run stands` records each returned spoke's worktree path as its Agent result named it, the residual #7503's evidence handed to this card.
- **INT-2:** the governed shape `/local-state/release-runs/<milestone-slug>/resume-pointer.md` is a file two segments below a subfolder of the home, neither the README nor a dot-leading entry at its top: the shape class of `T8019-A3`, which passes in the suite run below. Graded at Stage 8 Phase B.
- **Rollback trigger (b) probe at the head:** `git log --all --name-only` and `git ls-files`, searched for `resume-pointer`, read 0 and 0 (control: the same reads for `pending-approvals` give 2 and 1).
- **Catalog:** the register row moved 10 citations in the three declared engineering-harness pages; `anchors resolve --write` rewrote exactly those 10, then `anchors resolve --check` (486 of 486), `build --check` and `check-process-catalog.py --pattern-arm not-run` each exit 0.
- **Corpus hygiene** over the slices' added lines (101, 1 and 5): issue-reference, raw-URL, home-path, handle, strikethrough, placeholder, bypass-token, numbered cross-document citation and close-keyword probes read 0, each of 9 planted controls firing. `path-leak-patterns.sh --scan-file` exits 0 on the standard and the playbook. `check-doc-links.py --require-targets` over the five edited documents reports no broken reference (control: `--self-test`, 12 fixtures). `check-count-structure.py` reads the same six findings as before, none in a file this release changes (controls PASS).
- **Package.** `build-skill-packages.sh --skills-for-paths` (stdin) names no skill for the standard, the README or the bridge, and names `release-hub` for the playbook (control). `release-hub` rebuilt after the playbook edit; `deploy.sh --check-package-freshness` reads 55 content-fresh.
- **Hook suites** (a non-regression read; this card changes no hook), from the worktree root at the C7929-3 head: 30 suites, `AGGREGATE: PASS=5490 FAIL=0`, `block-destructive.test.sh` 2,474/2,474 (its target exactly), `ghsa-xxjm-long-input-matchers.test.sh` 37, equal to the #8019 and #7503 readings. `git status --porcelain --untracked-files=all` read clean before the layout build and showed only the uncommitted plan file after the run. Linux was not run locally; the release PR's Linux job is its reading.
- **`deploy.sh --check`** (at `63e3df81`): exit 1, with the same two FAIL rows as at #7503's head, neither naming a file this release changes: `release-body-drift` (published releases) and `count-structure` (Check 63; the six sites in `SECURITY.md`, ADR-232, `operator-instance-home-and-isolation-key.md` and `release-notes-standard.md`). Check 6 reads `release-hub` OK; Check 7 reads 55 packages content-fresh; Check 10 reads `release-hub` OK at `bfbafec8`, the last commit touching its `SKILL.md`, which this card does not edit; Check 14 reports no broken cross-reference. The installed `release-hub` copies read DRIFT and Check 9 warns on the `git-workflow.md` mirror, both expected before the Stage-12 deploy.
- **Plan verifier and lint, after this card's plan edit.** `verify-release-plan.sh` exits 0 with the roll-up 11 PASS / 0 FAIL / 4 SKIP / 7 UNRUNNABLE / 0 ERROR over 22 records, against 10 / 3 / 4 / 5 before this slice. The three #7929 rows moved: AC-1 is PASS at 2, and AC-2 and AC-3 are UNRUNNABLE by design, their grep limbs PASS at 13 with a reader-graded limb following. FCM-COVERAGE is PASS at 46 declared and 46 interpreted, and FCM-1 is PASS. `--ciac-lint` reads declared=3, parsed=3, clean=1, declared-deferral=2, flagged=0.
- **`deliverable_state`:** `deployed-copy-synced`, reached when the Stage-12 deploy syncs `release-hub`; the standard binds from the merge, because it loads from the tree.
- **Owed at Stage 13 (G-CL10):** the `resume-pointer-at-close` census over this release's run folder, recorded here per `stage-13-close.md` § Phase A14. From its first write after the merge, this release's hub writes its pointer at the run root in the § 3.4 form.
- **ADR index:** N/A — #7929 adds no record under `release/ADRs/`.

## Change Description

### Outcome

A worktree session, or a spoke launched without isolation, can now write the main checkout's three registered in-repo git-ignored homes (`local-state/<sub>/…`, `analysis/<sub>/…`, `roadmaps/<name>`) through the file-write tools, while `BLOCK-DESTRUCTIVE-019` still refuses every other file-tool write into the main checkout; the rule states the same carve-out. A spoke-run audit's dated folder reaches the governed analysis home and survives its worktree. A release hub keeps one resume pointer per run and rewrites it ahead of each action, so a hub resumed under any account, without the earlier transcript, finds where the run stopped and what it held in flight.

### Issues resolved

| # | Outcome | Status |
|---|---|---|
| #8019 | `-019` admits a subfolder of `/local-state/` in both views (README and dot entries withheld); a parity arm holds the hook's set equal to the placement standard's registered-homes table; the ignore pair ships in its own commit; `git-workflow.md` states the carve-out, its channel scope and its reach caveat; the S-36 row records the ruling | DONE |
| #7503 | The analysis standard states that an audit spoke, in either launch shape, returns its folder as text and the launching main session writes it at the home; `spoke-launch.md` § Audit output carries the launch steps, one brief clause and the R-0 to R-7 return steps; the bridge's Procedure 4b binds them to every spoke's return | DONE (rebuilt under A1; AC-2 re-graded by reproduction at Stage 8) |
| #7929 | The continuity standard names the run-root resume pointer, an S-01 member, with its write-ahead cadence, its contents, clock-sourced stamps and a lease; § 4.2 resumes from it behind a liveness read; the register records the cadence as a named gap; four playbook clauses point at it | DONE |

### Key decisions

- **D1 (approve), D-LocalState C, D-ReleaseClass `novel`, D-7502 (leave out and record):** the Stage-4 plan gate (§ Operator Decisions — rendered).
- **D-CR1 (approve with adjusts):** every adversarial finding entered Stage 6 as a literal, and the spoke-decided choices were ratified, among them #7503 D-1 C (hub promotion) and #7929 D-1 B (a cursor, not a fourth surface), D-5 B (the playbook clauses) and D-6 (the register row).
- **D-7 A′:** any channel inside the homes, in their exact shapes, for a session whose file tools reach the main checkout; an Agent-tool isolated spoke writes the homes on no channel, and its output reaches a home through the hub's promotion.
- **D-S36 A:** the skill-iteration workspace stays out of the registered homes, by ruling.
- **D-Rollback:** a numeric trigger with a 7-day window (§ Delivery Strategy · Rollback Strategy).
- **A1 (a scope-lock override at Stage 8):** the harness refuses any subagent's file-tool write of a report file, so an audit spoke returns its folder as text and the launching hub writes it at the analysis home; this replaced #7503's ratified D-1 C staging (DEV-27).
- **The Stage 9 NO-GO, its class-closure extension, the admit-arm ruling, the F-S8-05 decision and the F-S7-01 positive-recognition decision (scope-lock overrides):** F-S8-01, F-S8-05 and F-S7-01 (each security — description withheld) are closed in #8019's test file only. Inside the carve-out block the parity check now accepts only the block's known shipped forms, and it compares the admit arms with the registered homes. Its limits are stated in DEV-28.

### Reversibility

**MODERATE — HIGH confidence.** Before merge each slice reverts with its commits; after the Stage-12 deploy, revert the #8019 hook and rule commits while keeping the ignore-pair commit and redeploy, and for a #7503 or #7929 revert rebuild `packages/release-hub.skill`; the version tag is retained.

### Downstream impact

- **Stages 7 and 8.** Stage 7 reads the hook suites on macOS and Linux; only #8019 changes a hook. Stage 8 grades INT-1 and INT-2 by read, and the hub runs #7503's AC-2 reproduction at Stage-8 entry; Stage 9 grades the three CIACs.
- **Until the Stage-12 deploy** the deployed `-019` governs every session. The first live proof is the Stage-13 probe: a `Write` and an `Edit` to `<main>/local-state/<sub>/probe` allowed, a write to `<main>/core/<probe>` refused.
- **Stage 12** restamps `release-hub` `SKILL.md` in a sanctioned session, and rebuilds its package, if the claim binds a number other than the provisional `v5.15`.
- **Stage 13 owes** the `resume-pointer-at-close` census (G-CL10) and the disposition of the AC-2 reproduction folder.
- **Unblocked:** #7946 and #7947, which this release's #7929 natively blocks; #7947's Stage 5 inherits the lease and two gaps — an off-machine resume cannot read the pointer, and a scheduled resume plus a manual one are two writers. Waves 3 to 8 of epic #8005 wait on this milestone.
- **`in-repo-home-is-guarded`** keeps the `local-state/README.md` and the commit guard, and reconciles the homes list after this release merges.
- **Stated residuals:** the shell channel in the main checkout carries no write guard (D-7 A′); the cadence has no runner (a named gap); a skipped pointer write followed at once by a stop reads as a stop mid-checkpoint, and the record wins in both.

### Cross-references

- This plan: `release/releases/plans/worktree-sessions-reach-in-repo-homes_RELEASE_PLAN.md` (top: § Header, § Summary); it takes its version name at the Stage-12 claim.
- Milestone 449, `worktree-sessions-reach-in-repo-homes`; epic #8005; release PR #9258.
- User-facing release notes: authored at Stage 13 Close under `release/releases/notes/`.
