---
title: Release Plan — sandboxed-runs-write-only-inside-the-sandbox (a redirected install or update stays in its sandbox)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump class patch, v7.10.1 provisional; the number binds only at the Stage 12 atomic claim)
milestone: sandboxed-runs-write-only-inside-the-sandbox
release_class: hotfix
reversibility: CHEAP / Confidence HIGH for the code (one merge commit, no data migration); a live install that a run has overwritten is put back by a deploy from main, not by the revert
---
# Release Plan: sandboxed-runs-write-only-inside-the-sandbox — a redirected install or update stays in its sandbox

Names used here: "the deploy step" is `core/deploy/deploy.sh --deploy`, started by `update.sh` and `install.sh`. "The config root" is the folder that holds `operator.toml`. "The install base" is the folder under which the desktop application keeps its session skills; the config key `cowork_install_path` names it. "The live-install proof" is the suite's R-8 check, which compares the live install before and after a run. "The member suites" are the files that `core/deploy/tests/run-install-regression.sh` runs.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | patch, patch base v7.10, provisional v7.10.1 |
| **Date Created** | 2027-01-01 (Friday) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Plan approved at Stage 4 and design approved at Stage 5, 2027-01-01 (Friday). In Stage 6 |
| **Branch** | `release/sandboxed-runs-write-only-inside-the-sandbox` |
| **PR** | Not open yet; one pull request, opened as a draft at Stage 6 |
| **Milestone** | `sandboxed-runs-write-only-inside-the-sandbox` (milestone 469) |

**Baseline pin:** `origin/main` = `7527a5051462f5a1291eb55506ed0790d5feb6b9`. Every line number, count and "reads 0" below was read there. Stage 9 re-checks divergence against this pin.

`domain_practice: { source: N/A — pipeline-internal release, date: 2027-01-01, domain: software }`

**Safety limit, in force until this release is merged.** Nobody runs `core/deploy/tests/run-install-regression.sh`, `update.sh` or `install.sh` outside a fixture home whose every root has been printed and checked first. The same holds for any member suite that calls them. It binds every stage of this release, and § Verification Plan says where each suite may run.

## Summary

- **Scope.** One card, #9674: a P1 defect in shipped install and update behaviour.
- **Size: L, 8 points.** The card was filed as M. Fourteen tracked files change besides this plan and one generated page, the sizing rubric reads seven to fifteen as L, and fifteen is the ceiling.
- **The card's fix has two halves, and the first half alone isn't enough.** Handing the config root to the deploy step stops the reported escape. It doesn't stop a sandboxed install that starts from an empty config root: the installer writes the account's own install base into that new config, and the deploy step would then read it. § Implementation Sequence has the code path.
- **Three more ways out of the sandbox are closed.** An update that gets both roots from environment variables, a workspace root given as a relative path, and an install that gets its workspace root only from a variable. All three lie inside the outcome below, and the four criteria don't name them.
- **A fourth member suite has the same defect.** `test_instance_path_roundtrip.sh` runs two real updates with the real home. The card names three.
- **Order.** Commit 0 (this plan), then the tests red, then the fix green, then the texts. One branch, one pull request, one merge.
- **Stage 5 ran**, because the mechanism was open. Its design and the independent review of it are on #10047 and #10048.

### Release Outcome Statement

**AFTER** — An update or install run whose roots are redirected writes nothing outside its sandbox. The deploy step reads the run's own config root, and the install suite is safe to run on a real account.

**BEFORE** — The deploy step never receives the run's config root, so a sandboxed run can overwrite the live skill install, and nothing in the run reports it.

**Actor(s):** the update path and installer; an engineer or agent running the install suite locally.

**Success Indicator:** With a fixture home whose default config names a decoy install, a sandboxed update and a sandboxed install change 0 files under the decoy, and the suite's own proof fails on the current code and passes after the change.

## Scope

### Issues Included

| Issue | Title | Priority | Size on the card | Size by the rubric | Criteria |
|---|---|---|---|---|---|
| #9674 | Sandboxed update and install runs overwrite the operator's live Cowork skill install, because --config-root never reaches the deploy step | P1 | L, 8 points (filed as M, 4 points) | L, 8 points | 4 |

**Size basis.** The rubric counts "one tracked file the change modifies, creates or removes", says that "a test or fixture file is a surface like any other", takes the count "by searching, not by reading the issue's file list", and, where a design choice is open, "over the largest option still open". Stage 5 closed the open choices. The count is 14: thirteen after Stage 5, and the setup script since Stage 7. L is seven to fifteen. Effective size: 8 × 0.9 = 7.2, so 7. That is below the 15–25 band, which a hotfix milestone of one card may be.

- **What would take it past fifteen, and so to XL:** two more files. A sixteenth file, or a second capability, stops the build and goes to the operator.
- **Not counted:** this plan, and the catalog pages on which Stage 12 only rewrites line citations by tool. Earlier plans left those out too.
- **Kept as one card.** It is one defect, and the suite change is its proof. Splitting would ship a fix nobody could check safely, or a proof that is red on `main`.

### Dependency Graph

```
#9674     no edge to any other card, in this release or outside it
```

- **Sequence:** #9674.
- **Artifact relationship:** none between cards. Inside the card, the tests land before the fix so that CI records them red.
- **Edges read from the host:** 0 blocked-by, 0 blocking, no parent. Circular chains: 0, because one node with no edge can't form one.
- **Tie-breaker:** N/A, one card.

### File Change Matrix

```
# ── entry scripts: hand the run's config root to the deploy step ──
update.sh  EDIT
install.sh  EDIT
# ── the setup script both of them start: where a lone workspace variable is refused ──
docs/scripts/setup-workspace.sh  EDIT
# ── the deploy step: where the install base is resolved, and two comments that are false today ──
core/deploy/deploy.sh  EDIT
# ── member suites that run real updates with the real home ──
core/deploy/tests/test_install_end_to_end.sh  EDIT
core/deploy/tests/test_upgrade_config_durability.sh  EDIT
core/deploy/tests/test_update_nonrepo_root_cwd.sh  EDIT
core/deploy/tests/test_instance_path_roundtrip.sh  EDIT
# ── the suite's own contract text, and the two pages that describe what changes ──
core/deploy/tests/run-install-regression.sh  EDIT
release/references/standards/runtime-suite-selection-map.md  EDIT
core/process-catalog/engineering-harness/bootstrap-workspace.md  EDIT
# ── pages the chosen design makes inexact ──
core/process-catalog/engineering-harness/select-deploy-targets.md  EDIT
docs/INSTALL.md  EDIT
docs/UPDATE.md  EDIT
# ── generated from the two catalog pages, by its tool ──
core/process-catalog/views/data-flow.md  EDIT
# ── Commit 0 ──
release/releases/plans/sandboxed-runs-write-only-inside-the-sandbox_RELEASE_PLAN.md  ADD
```

**Conditions, all settled at Stage 5.** The Stage 4 plan held six conditional rows.

| Token | Outcome |
|---|---|
| `DEPLOY-GUARD` | Fired. `select-deploy-targets.md` is a plain row. The ADR-013 row is struck: the ADR authoring guide allows no in-place note, and the config value stays authoritative for every run but a sandboxed one |
| `GUIDE-SENTENCE` | Fired. `docs/INSTALL.md` is a plain row |
| `INSTALLER-DEFAULT` | Struck with its row. It was the alternative to the guard |
| `SECOND-PROBE` | Struck with both its rows. Three arms in the durability suite carry the proof |

`docs/UPDATE.md` joined at Stage 5: it recommended the environment form as a sandbox, which today's code doesn't honor for the skill deploy. `docs/scripts/setup-workspace.sh` joined at Stage 7 as the fourteenth file: every install goes through it, also the ones the guides start directly.

**Three files the card doesn't list** and why they are here: `test_instance_path_roundtrip.sh` runs real updates at `:177` and `:235` with the real home. The selection map, row 5, says the proof's subject is `.claude/skills` only, which AC-4 makes false. The catalog row `enter-skill-deploy` says that only the workspace root is bridged.

**No new shell file is planned.** The new test arms extend two existing suites, so no script-allowlist row and no new CI step are needed for them.

**Generated catalog output:** one page, `core/process-catalog/views/data-flow.md`. Its tool writes it from the two catalog rows, and one count row changes. It lands in the same commit as the rows and isn't counted in the size, like the pages on which Stage 12 rewrites line citations.

#### Read-only inputs

```
core/deploy/orchestrate.sh  READ — starts the deploy step with the inherited environment
core/deploy/lib-instance-path.sh  READ — refuses when a config root is set and a workspace root is not
core/deploy/tests/test_refresh_surfaces.sh  READ — the contained member to copy from
core/deploy/tests/test_deploy_sandbox.sh  READ — must pass unchanged (AC-3)
core/deploy/tests/test_detect_install_path_spaces.sh  READ — must pass unchanged (AC-3)
core/deploy/tests/test_deploy_detection_honesty.sh  READ — must pass unchanged (AC-3)
```

#### Release-wide explicit non-scope

```
core/deploy/lib-instance-path.sh  NOT EDITED — #8147 owns the config reader there
core/deploy/tests/test_refresh_hooks.sh  NOT EDITED — #9933 owns its use of the real home
core/skills, release/skills, operations/skills  NOT EDITED — no skill changes
core/governance, release/governance  NOT EDITED — no governance file changes
```

### File Contention Map

**Inside the release:** none, one card. Within the card `core/deploy/deploy.sh` and the member suites are each written by one agent at a time.

**With other open milestones:** file contention only. A text search for rename, move and delete found no open milestone and no milestoned card that says so of a file of this release. It is limited by its pattern, over 34 and 116 lines that hold such a word. `deploy-decomposes-per-check` restructures `deploy.sh`. None has a branch or a pull request in flight (§ Cross-PR Overlap Audit). Cards outside this release whose text names each file, over 753 open issues and 45 open milestones:

| File | Open cards naming it | Milestones among them |
|---|---|---|
| `core/deploy/deploy.sh` | 173 | 29, by the bare file name; 24 by full path |
| `docs/scripts/setup-workspace.sh` | 22 | install-wires-what-it-ships, disk-use-stays-bounded, cross-project-rollups-have-one-home, one-primitive-per-operation, install-experience-completes, completion-asserts-completeness, deploy-decomposes-per-check |
| `update.sh` | 18 | disk-use-stays-bounded, obligations-get-runners, install-wires-what-it-ships |
| `install.sh` | 8 | none |
| `.github/workflows/install-tests.yml` | 7 | every-ci-job-bounded-and-tiered, instrument-failure-is-never-a-verdict, one-primitive-per-operation, nothing-passes-on-nothing |
| `runtime-suite-selection-map.md` | 4 | none |
| `test_install_end_to_end.sh` | 2 | cross-project-rollups-have-one-home, install-wires-what-it-ships |
| `test_upgrade_config_durability.sh`, `run-install-regression.sh` | 1 each | none |
| `test_update_nonrepo_root_cwd.sh`, `test_instance_path_roundtrip.sh` | 0 | — |
| `bootstrap-workspace.md` | 0 | none |
| `select-deploy-targets.md` | 0 | none |
| `ADR-013` | 2 | deploy-decomposes-per-check, install-wires-what-it-ships |
| `gate-efficacy-standard.md` | 66 | 13 |

A mention isn't proof of an edit. A zero is read with the same scan that returns 173 for `deploy.sh`.

### Cross-Milestone Dependency Validation

#### G3-07 Status

PASS — 0 dependency edges, 0 cross-milestone violations.

**Related cards, kept separate.** #8147 is the same class of defect in another reader, `core/deploy/lib-instance-path.sh`, and is still there at the pin (`:473-474` reads the account's config). This release must not make it harder: the config root goes to the deploy step only, and Stage 5 writes down how the two fixes share one reading of the root. #9933 is a second suite that uses the real home.

### Bundle Refresh State

| Check | Result |
|---|---|
| Composition lock | Recorded on the milestone, 2027-01-01 |
| Parallelization Map (recorded 2026-12-25) | Its verdict stands: file contention only, no hard edge. Two entries are old. The release it calls live has shipped (v7.09), and v7.10 after it. Ten milestones whose cards name `deploy.sh` aren't on it: authoring-conventions-checkable-whole-population, corpus-drift-backfilled, enforcement-surfaces-act, every-ci-job-bounded-and-tiered, governance-surfaces-agree, identity-resolves-from-the-owning-record, install-experience-completes, plan-corpus-identity-and-pointers, stage-assertions-reconcile, work-item-ownership-and-closure. Tier 1 [ADJUST] for the hub |
| Merges since the map was recorded | v7.09 and v7.10 changed `deploy.sh`, and v7.10 also `setup-workspace.sh`. Neither hands the config root to the deploy step |

### Exclusions

- The config reader in `core/deploy/lib-instance-path.sh` (#8147).
- The hook-refresh suite (#9933).
- The other five readers of the config root in `core/deploy/deploy.sh`. Four are in functions that the deploy command doesn't reach (`:4978`, `:10149`, `:14652`, `:19290`). The one at `:275` runs whenever the script loads, and the deploy command doesn't use what it reads.
- Any change to a CI time limit.

## Implementation Sequence

### Issue #9674: the deploy step reads the run's own config root, and the proof sees the install

**What happens today.** `update.sh:822-826` and `install.sh:183-198` export the deploy root and nothing else. `--config-root` stays a shell variable (`update.sh:185-187`). `core/deploy/orchestrate.sh:70` starts the deploy step with the inherited environment. `detect_install_path` (`core/deploy/deploy.sh:5350`) then reads the account's default config, takes the install base from it as written, and every selected skill is copied there (`:7225-7301`).

**Half A, the hand-off.** `update.sh` and `install.sh` give the deploy step the run's config root, only when the caller gave one.

- *Form.* For that one call, not exported for the rest of the run [RECOMMENDED]. `update.sh:701-722` already does this for another step. An export would reach the later phases of `update.sh`, and in `install.sh` the roster step at `:201`, where `lib-instance-path.sh` refuses when a config root is set without its partner roots (`:836-846`, `:1111-1118`).
- *Reach.* A trace of the function calls in `deploy.sh` finds 27 of 119 functions reachable from the deploy command. Only `detect_install_path` reads the config root, and none of the 27 calls a function of `lib-instance-path.sh`, so the hand-off can't meet a refusal on this path. Control: the same trace from the check command reaches 118 functions, three of them readers.

**Half B, the new config.** `docs/scripts/setup-workspace.sh:1272-1288` offers the account's own install base, under `$HOME`, as the default for a config that doesn't have the key yet, and writes it to the new `operator.toml`.

| Sandboxed `install.sh`, config root empty | Today | With half A alone | With both halves |
|---|---|---|---|
| The account's default config names an install base | writes there | writes to the account's default base | stays in the sandbox |
| The account's default config names none, and the application is installed | stays in the sandbox | **writes to the account's default base, which is new** | stays in the sandbox |

So half A alone would open a case that is closed today. The card already lists this kind of second measure among its candidates. Two ways are open, and Stage 5 chooses:

- **B1, a guard in the deploy step. Chosen at Stage 5, in the form "refuse".** When both roots are redirected and the install base resolves into the account's own application folder, the deploy step leaves that folder alone, says so, and deploys to the run's own workspace only. The write happens in this script, so a config written before the fix is covered too.
- **B2, another default in the installer.** Not taken: a config that already holds the account's base would not be covered.

Limits on both: the key must not be empty after a fresh install (`test_upgrade_config_durability.sh`, arm P-2c). A rule that refuses every base outside the deploy root is too wide, because it breaks `test_detect_install_path_spaces.sh` and the sandbox pin of AC-2. `--workspace-root` alone is a documented way to install for real in another folder (`docs/INSTALL.md:95`), so it can't be the only sign of a sandbox.

**Half D, the other ways out** (two added at Stage 5, the third at Stage 7).

- *Both roots from variables.* `update.sh` reads the workspace root from `PMO_PLATFORM_WORKSPACE_ROOT` but gives the deploy step a deploy root only for the flag, so the skills land in `~/.claude/skills`. It now hands the deploy root over when the variable names a folder other than the default **and** the run has a config root of its own. The variable alone changes nothing, on purpose: it may be kept set for a workspace whose skills belong in the home folder.
- *The workspace root of an install, given only as a variable.* The install reads no such variable, and it used to ignore one without a word: it went to the default workspace, the home folder's skills and the application's copy. `setup-workspace.sh` now stops and names the flag, unless the variable names the default workspace anyway. The stop sits there and not in `install.sh`, because the guides also start that script directly. Where the run has no config root of its own, the message names `--config-root` too. `update.sh` starts the setup script in three places and now passes the workspace root in all of them. Reading the variable instead was not taken: it would move the install of anyone who keeps it set for everyday use.
- *A relative root.* The deploy step runs from the clone, where a relative path names another folder. Both entry scripts make both roots absolute against the caller's folder before anything uses them.

- *A value that starts with `-`.* Both scripts refuse it as a root, because made absolute it would hide a forgotten folder name in front of `--dry-run`.

**Half C, the suite.**

- The runner starts every member with the three root variables cleared. Two members start real deploys and would otherwise hand on a config root that the caller keeps exported.
- The live-install proof also compares the install base before and after. Its subject is the base **the deploy step would fall back to for the account**, never the run's own config: otherwise every intended write into a sandbox base would set it off.
- It watches two bases: the one the account's config names, and the application's default place where that is another folder. `test_upgrade_config_durability.sh` moves to the first place in the runner, so that no member deploys before the proof has taken its first record.
- On an account with no install base the new proof says SKIP with its reason, never PASS. A CI runner is such an account.
- The four member suites pin `/tmp/test-cowork` in their sandbox config. Nothing reads that today. After half A the deploy step will. With no such folder it finds no session, deploys to the sandbox mirror only, and returns 0. That is the same branch a CI run takes today, so no expected exit code changes. The pin moves into each suite's own sandbox folder, because a shared folder that happens to exist would be written to.
- The header of `run-install-regression.sh` and the comment in `test_upgrade_config_durability.sh:78-80` say what the flags really contain.

**Commits.** One Engineering spoke, in this order:

| Commit | Content | CI must show |
|---|---|---|
| 0 | this plan, landed by the hub | — |
| 1 | the new arms, no fix | the arms marked red below fail, and nothing else does |
| 2 | the fix, all of it, the proof, the member order and the suites' sandbox pins | everything green |
| 3 | the contract texts, the selection map, the two catalog rows and the two guides | green. The catalog citation workflow, which isn't a required check, reports moved lines until Stage 12 |

A newer push cancels the older push's run. Commit 2 waits until the run on Commit 1 has printed its results.

**New arms.** The fixture home holds a default config that names a decoy, and **the decoy sits at the fixture home's own default install base**. That one choice makes the third arm able to catch a fix that has half A only.

| Arm | In | What it shows | On today's code |
|---|---|---|---|
| `[decoy:update]` | `test_install_end_to_end.sh` | a real sandboxed `update.sh` changes 0 files under the decoy | red |
| `[decoy:install]` | same | the same for `install.sh`. No suite runs the real `install.sh` for real today | red |
| `[decoy:fresh-config]` | same | `install.sh` with an empty config root changes 0 files under the decoy | red |
| `[pin:update]`, `[pin:install]` | same | with a base named in the sandbox config, skills land there | red |
| `[decoy:env-update]` | same | an update with both roots in variables changes nothing of the account's | red |
| `[decoy:relative-root]`, twice | same | an update and an install with relative roots read them from the caller's folder. Both run a copy of the tracked tree inside the sandbox | red |
| `[default:no-flags]` | same | without root flags, the deploy step still takes the base from the default config | green, and stays green |
| `[default:other-workspace]` | same | with only a deploy root set, skills still go to the base the account's config names | green, and stays green |
| `[refuse:missing-folder]`, twice | same | `--workspace-root --dry-run`, a forgotten folder name, stops both scripts and starts no real run | green, and stays green |
| `[refuse:workspace-variable]`, three times | same, added at Stage 7 | an install that gets the workspace root only as a variable stops and names the flag: `install.sh` with and without a config root in a variable, and `setup-workspace.sh` by itself | red: the install goes to the account |
| `[default:application]` | same, added at Stage 7 | without root flags, and with a config that names the application's own folder, a skill lands there | green, and stays green. Red when the guard forgets to ask for both roots |
| `[runner:own-roots]` | `test_upgrade_config_durability.sh` | the runner starts a member with none of the caller's three root variables | red |
| `[install-base:seen]` | `test_upgrade_config_durability.sh` | a file changed under a fixture's install base makes the proof say "changed" | red |
| `[install-base:clean]` | same | the application's own writes don't set it off | green, the control for the arm above |
| `[install-base:absent]` | same | with no install base, the proof names the SKIP, and never prints PASS for it | red: today's proof says nothing about it |

**Every sandboxed end-to-end arm** also asks for exit 0 and compares the fixture home's `.claude` and `.config`. How to tell a real red from a broken fixture, arm by arm, is in the revision comment on #10047 (8293034028).

**Questions Stage 5 closed.** The answers, with their evidence, are on #10047.

1. B1 or B2, with the exact sign of a sandbox, checked against every caller of `detect_install_path` and every member suite. It states how the choice fits ADR-013.
2. The same promise is made for a deploy run on its own with only the deploy root set (`docs/INSTALL.md:143`). Does the chosen mechanism keep it? If not, that sentence is corrected, and the `GUIDE-SENTENCE` row fires.
3. The card's open assumption on other local runners: a trace of every local runner that can reach the deploy step, not a text search.
4. What the new proof compares, given that the application itself may write under its folder during a long run.
5. How the fixture home keeps the Python packages that the installer needs. The CI recipe with a fresh home already sets `PYTHONUSERBASE` for this.
6. The cheapest form of the arms in CI minutes (risk 7).

- **Estimated complexity:** Medium. The code change is small; the proof and its edges are the work.
- **Dependencies:** none.

### Agent-Editability Read

**Derivation** — controls read at commit `7527a5051`:
- Tier-0 floor: `core/hooks/block-autonomy-ceiling.sh` — every `case` block whose arms invoke `always_block "BLOCK-AUTONOMY-001"`: 2 block(s) observed. Block 1 arms, anchored at the primary checkout root: `/CLAUDE.md`, `/projects/CLAUDE.md`, `/pmo-platform/CLAUDE.md`, `/pmo-platform/*/CLAUDE.md`, `/pmo-platform/OPERATIONS.md`, `/pmo-platform/*/OPERATIONS.md`, `/pmo-platform/RELEASE_PROTOCOL.md`, `/pmo-platform/*/RELEASE_PROTOCOL.md`, `/.claude/settings.json`, `/.claude/hooks/*`, `/.claude/rules/*`. Block 2 (repository membership): `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`.
- Sanctioned-session gate: `core/hooks/block-skill-direct-edit.sh` — `SKILL_SCOPE_RE` = `(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$`; arming key = `skill_discipline_migrated_v10_2: true`; exemption list — `undetermined` (not read; conjunct 1 is false for every row, so it decides nothing).

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|------|----------------|----------|--------------|-----------|-----------|----------------|
| #9674 | update.sh | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #9674 | install.sh | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #9674 | core/deploy/deploy.sh | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #9674 | core/deploy/tests/ (the four member suites and the runner) | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #9674 | release/references/standards/runtime-suite-selection-map.md | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #9674 | core/process-catalog/engineering-harness/ (two pages) | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #9674 | docs/INSTALL.md, docs/UPDATE.md | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #9674 | release/releases/plans/sandboxed-runs-write-only-inside-the-sandbox_RELEASE_PLAN.md | no | no (conjunct 1 false) | unconstrained | unconstrained | the hub, as Commit 0 |

Checked by matching all 14 paths against both controls: 0 matches. Control: `core/governance/OPERATIONS.md` matches the first and `core/skills/eval-writer/SKILL.md` the second.

## Stage Applicability Matrix

| Issue | T1 | T2 | T3 | T4 | T5 | T6 | Verdict | Rationale |
|---|---|---|---|---|---|---|---|---|
| #9674 | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ACTIVATE | T3: the card says "The mechanism is deferred to Stage 5". T4: it names three candidates, and half B has two forms with different costs. T6: which other local runners reach the deploy step is open. T1: no new file but this plan. T2: no skill path. T5: no governance file. |

| Stage | Runs? | Why |
|---|---|---|
| 5 Solutioning | **runs** — one spoke | three triggers fire. The `hotfix` bias is to skip only where the change is trivial |
| 5 Phase A6.5 adversarial design review | **runs** | it tests the sign of a sandbox against real installs and against a fix with half A only |
| Collective Review | does not fire | it needs two or more cards with Solutioning active |
| 6 Engineering | runs — one spoke | the hub lands Commit 0, the spoke Commits 1 to 3 |
| 7 Dev Testing | **runs for real** — one spoke | reads the red and the green CI runs, plants the half-A-only fault, runs the local suites that may run |
| 8 QA Testing | **runs for real** — one spoke | an independent read of the four criteria against the diff and the CI logs |
| 9 Plan Review | runs — Light | defect fixed, nothing else changed, rollback feasible |
| 10 Dry Run · 11 Snapshot | compressed into 9 | git-native release: the pull request is the dry run and git history the snapshot |
| 12 Execute | runs | merge, post-merge checks, patch claim |
| 13 Close | runs | close-out and the follow-up sweep |

## Risk Register

| # | Risk | Likelihood | Impact | Mitigation | Owner |
|---|------|-----------|--------|-----------|-------|
| 1 | Only half A ships. A sandboxed install from an empty config root then writes to the account's own install base, in one case where it doesn't today | High if not designed for | High | Half B is in scope. `[decoy:fresh-config]` stays red with half A alone, and Stage 7 plants exactly that fault | Design, then Engineering |
| 2 | Somebody runs an affected suite on a real account before the merge, or afterwards from an older branch | Medium | High: unreviewed skills reach the live application | The safety limit is at the top of this plan and goes into every brief. CI decides the affected suites. After the merge a branch is safe only once it contains the merge commit. Recovery is a deploy from `main` | Hub |
| 3 | The sign of a sandbox is too wide and stops deploys on a real install in another folder, or breaks an existing arm | Medium | High | Limits are written in § Implementation Sequence. AC-3 holds three suites unchanged, and A6.5 attacks the rule | Design |
| 4 | The new proof passes without looking | Medium | High | Three arms: changed, untouched, absent. Changed and absent are red on Commit 1, and untouched is their control | Engineering |
| 5 | The config root is exported instead of handed to one call, and a later step or the roster step refuses | Medium | Medium | The hand-off is for the one call. Stage 5 confirms it against the phase order in `update.sh:1365-1369` and `install.sh:201-203` | Engineering |
| 6 | The CI probe of the live-install proof turns red. It wants exactly one failing R-8 line for a planted write, with a fixed wording (`install-tests.yml:2228-2262`) | Medium | Medium | The new proof prints its own line, and adds no failing line for a write to `.claude/skills` | Engineering |
| 7 | The CI time of the install jobs grows. The last release pull request took 32.2 minutes for the first full pass. The file asks for a fresh look above a third of the limit, 31.7 | Medium | Medium | The new arms add six full installer or updater runs and two small deploys to each pass, about two minutes each time by estimate, six runner minutes for a pull request in all. Stage 7 reports the figures. A slow step is a cause to find, never a limit to raise | Engineering |
| 8 | `core/deploy/deploy.sh` changes on `main` first, or the line citations of 21 catalog pages move | High | Low | No release is in flight now. Stage 12 merges `main` in and re-anchors the citations by tool | Hub |
| 9 | The runner and a member carry one expression byte for byte, and CI copies the runner out alone | Low | Medium | The runner stays one self-contained file, and arm R-8r goes on comparing the two copies | Engineering |
| 10 | The fix here and the one for #8147 end up reading the config root in two ways | Medium | Low | Stage 5 writes down the one reading and leaves `lib-instance-path.sh` alone | Design |
| 12 | Somebody keeps both root variables set for a real install. Their next update puts the skills in that workspace and no longer in `~/.claude/skills`, and leaves the application's copy alone | Low: no tracked text tells anyone to, and this account sets neither | Medium | The run prints a notice, and the update guide and the release note say it. Setting the deploy root variable to the home folder keeps the old behavior | Hub |
| 11 | Scope grows through the trace of other local runners | Medium | Medium | What the trace finds outside the paths of the matrix goes back to the hub as a finding | Design |

## Delivery Strategy

| Aspect | Decision |
|--------|---------|
| **Implementation approach** | Sequential — one card, one writer at a time |
| **Commit strategy** | Commit 0 plan · Commit 1 arms, red · Commit 2 fix, green · Commit 3 texts |
| **Review approach** | One pull request for the release, draft until Stage 9 |
| **Deployment mechanism** | Git merge. The entry scripts and `deploy.sh` run from the clone, so the merge delivers them |
| **Publication hold** | no |
| **Stacked-base cleanup posture** | N/A — enumerated over the release's one branch; no stacked base |
| **Red checks** | Never merged. Every check is read, not only the required ones |

## Release Class

**Declared: `hotfix`.** Evidence by trigger: (a) the card is P1 against shipped behaviour; (b) one card, and the limit is three; (c) corrective scope, since the code is brought to a promise the install guide already makes; (d) versioned, as a trailing patch.

**Is it `novel`?** One `novel` trigger can be argued: Stage 5 has an open design decision. The others don't fire: no new reference document, schema or skill, no stage spec, and no rule-defining file. The decision is how to repair one defect, not a new pattern. The class stays `hotfix`, as the milestone declares.

**Posture:** engagement Light · Stage 9 review Light · Stage 5 bias skip-where-trivial, and here it isn't trivial, so Stage 5 runs · Stage 13 outcome window seven days.

## Cross-PR Overlap Audit

### Baseline SHA

`7527a5051462f5a1291eb55506ed0790d5feb6b9`

### In-Flight Release Roster

**Measured at:** `7527a5051462f5a1291eb55506ed0790d5feb6b9` · 2027-01-01T20:33:33Z · **Population:** n=0 sibling(s)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| none in flight at `7527a5051` / 2027-01-01T20:33:33Z | — | — | — | — | — | — |

- **Open pull requests:** 0. Control: the same command over all states returns rows.
- **Remote branches:** `main` and one branch for a release note. Remote `release/*` branches: 0. Control: `main` reads 1.
- **Local release branches without a commit of their own:** `every-guard-watches-every-tool` and `one-set-of-daily-operating-rules`. Neither milestone's cards name a file of this release. The first one's description names `update.sh`, so the hub reads the two together before either merges.
- **Overlap class:** none.

**Merged lately.** Read from git over the last 30 merges to `main` (2026-12-22 to 2026-12-31), because the host cuts a pull request's file list at 100. Seven changed a file of this matrix, and all seven are in the baseline: #9852 and #9886 (the gate register only), #9846 (`deploy.sh`, `test_install_end_to_end.sh`), #9898 (`deploy.sh`, the selection map, the register), #9867 (`update.sh`, `deploy.sh`, `setup-workspace.sh`, both catalog pages, the register), #9967 (`deploy.sh`, the register) and #10024 (`deploy.sh`, `setup-workspace.sh`, both catalog pages, the register).

**Files that move:** none. This release moves and renames nothing, so no consumer sweep is due.

**Limit of this audit.** It holds for the baseline only. Stage 9 and Stage 12 read it again.

## Verification Plan

**Criterion baseline.** Four criteria, in the card's order, read at the pin.

`ac_baseline: { #9674: 4, read_at: 7527a5051462f5a1291eb55506ed0790d5feb6b9 }`

### Per-Issue Verification

The commands show that an arm exists. The CI run shows what it does; the next table says where.

| Issue | AC | Verification Method | Expected Result |
|-------|----|-------------------|----------------|
| #9674 | AC-1 | `grep -c -F -e "[decoy:update]" -e "[decoy:install]" core/deploy/tests/test_install_end_to_end.sh` at least 2 [READER-GRADED — the CI log of the release head prints PASS for both arms, each with 0 files changed under the decoy] | A real sandboxed update and a real sandboxed install change nothing under the decoy. Reads 0 at the pin · control: `grep -c -F 'setup-workspace.sh exits 0' core/deploy/tests/test_install_end_to_end.sh` → 2 |
| #9674 | AC-2 | `grep -c -F -e "[pin:update]" -e "[pin:install]" core/deploy/tests/test_install_end_to_end.sh` at least 2 [READER-GRADED — the CI log prints PASS for both, each with more than 0 skills under the sandbox base] | The resolution is redirected, not switched off. Reads 0 at the pin · control: as AC-1 → 2 |
| #9674 | AC-3 | `git diff --name-only origin/main...HEAD -- core/deploy/tests/test_detect_install_path_spaces.sh core/deploy/tests/test_deploy_sandbox.sh core/deploy/tests/test_deploy_detection_honesty.sh` expect 0 [READER-GRADED — the three suites and arm `[default:no-flags]` pass in CI on the release head] | The existing arms pass unchanged · control: `git diff --name-only origin/main...HEAD -- update.sh` → 1 on the release head |
| #9674 | AC-4 | `grep -c -F -e "[install-base:seen]" -e "[install-base:clean]" -e "[install-base:absent]" core/deploy/tests/test_upgrade_config_durability.sh` at least 3 [READER-GRADED — the CI log of Commit 1 prints FAIL for `[install-base:seen]` and the log of the release head prints PASS] | The proof sees the install base. Reads 0 at the pin · control: `grep -c -F 'R-8c classifier discriminates' core/deploy/tests/test_upgrade_config_durability.sh` → 2 |

### Release-Level Verification

| Check | Method | Expected |
|---|---|---|
| The release outcome, for variables and relative paths | `grep -c -F -e "[decoy:env-update]" -e "[decoy:relative-root]" core/deploy/tests/test_install_end_to_end.sh` at least 3 | Neither form lets a run out of its sandbox. Reads 0 at the pin |
| The release outcome, for an install that gets its workspace root only from a variable | `grep -c -F "[refuse:workspace-variable]" core/deploy/tests/test_install_end_to_end.sh` at least 1 | The install stops with exit 64, changes nothing of the account's and names the flag, in three forms. Reads 0 at the pin |
| The everyday deploy is covered | `grep -c -F "[default:application]" core/deploy/tests/test_install_end_to_end.sh` at least 1 | The skill lands in the application's own folder. Reads 0 at the pin |
| The suite is safe on an account that keeps the root variables set | `grep -c -F "[runner:own-roots]" core/deploy/tests/test_upgrade_config_durability.sh` at least 1 | Red on Commit 1, green after. Reads 0 at the pin |
| A real install in another folder keeps its deploy | `grep -c -F "[default:other-workspace]" core/deploy/tests/test_install_end_to_end.sh` at least 1 | Green on Commit 1 and after. Reads 0 at the pin |
| The release outcome, for a new config | `grep -c -F "[decoy:fresh-config]" core/deploy/tests/test_install_end_to_end.sh` at least 1 | `install.sh` with an empty config root changes nothing under the decoy. Reads 0 at the pin |
| Red first | [DEFERRED — Stage 7 reads the CI run on Commit 1] | End-to-end suite: eight FAIL and four PASS, the two `[default:*]` and the two `[refuse:missing-folder]` arms. Durability suite: three FAIL and one PASS, `[install-base:clean]`. Each red prints the counts that show the defect, and no other arm changes |
| Green after | [DEFERRED — Stage 7 reads the CI run on the release head] | All arms pass, on both passes of the regression job |
| The half-done fix is caught | [DEFERRED — Stage 7 takes half B out of a copy in its own folder and runs the arms in a fixture home whose every root it has printed and checked] | With the guard out, `[decoy:fresh-config]` fails and `[decoy:update]` passes. With the guard widened to a deploy root alone, `[default:other-workspace]` fails. With the refusal of a value that starts with `-` taken out, `[refuse:missing-folder]` fails. With the refusal of a lone workspace variable taken out, `[refuse:workspace-variable]` fails three times, and once when the refusal also asks for a config root. With a refusal that ignores the flag, the install arm of `[decoy:relative-root]` fails. With the workspace root left out of the call that reconciles the config, `[decoy:env-update]` fails. With a guard that holds whatever the roots are, `[default:application]` fails |
| No shared sandbox folder is left | `grep -c -F "/tmp/test-cowork" core/deploy/tests/test_instance_path_roundtrip.sh` expect 0 | 0. Reads 1 at the pin in each of the four member suites; Stage 8 reads the other three |
| The CI probe keeps its contract | [DEFERRED — the step "R-8 precision probe" in the install regression job] | green, with exactly one failing R-8 line for the planted write |
| CI time | [DEFERRED — Stage 7 reports both passes and the end-to-end step against the last four runs: 18.9–32.2, 18.5–24.8 and 2.1–2.5 minutes] | The increase is named with its cause. No limit is changed |
| No governance file changes | `git diff --name-only origin/main...HEAD -- core/governance release/governance` expect 0 | 0 |
| Close keywords in commits | [DEFERRED — `core/deploy/tools/check-commit-close-keywords.py` before each push and in CI] | exit 0 |
| Catalog pages | [DEFERRED — the process-catalog workflow on the release pull request, after the Stage 12 re-anchor] | green |

**Where each suite may run before the merge.**

| Suite | Real account | Checked fixture home | Decides |
|---|---|---|---|
| `run-install-regression.sh` | never | no | CI |
| `test_install_end_to_end.sh`, `test_upgrade_config_durability.sh`, `test_update_nonrepo_root_cwd.sh`, `test_instance_path_roundtrip.sh` | never | only with every root printed and checked first | CI |
| `test_deploy_sandbox.sh`, `test_detect_install_path_spaces.sh`, `test_deploy_detection_honesty.sh` | allowed with `PMO_PLATFORM_CONFIG_ROOT`, `PMO_INSTANCE_PATH`, `WORKSPACE_ROOT` and `CLAUDE_WORKSPACE_ROOT` unset. All six deploy launches in them set a fixture `HOME`, and none calls a barred script, but five of the six pass on what the caller has exported | yes | CI |

A CI runner has no default config that names an install base. So CI can show the escape only through the decoy fixture, and a green suite on today's code proves nothing about it.

Per verification-checklist.md:
- [ ] File Integrity
- [ ] Content Correctness
- [ ] Cross-Reference Validity
- [ ] Skill Invocation — N/A, no skill changes
- [ ] Output Contract Compliance

## Cross-Issue Acceptance Criteria

None declared. A cross-issue criterion spans two cards or more, and this release has one.

## Rollback Strategy

### Per-Issue Rollback

| Issue | Rollback Method | Rollback Complexity |
|-------|----------------|-------------------|
| #9674 | `git revert` of the merge commit | Low — scripts, tests and texts; no data and no config format changes |

### Whole-Release Rollback

| Strategy | Trigger | Procedure |
|----------|---------|-----------|
| **Before the merge** | a stage finds the mechanism wrong | Revert the commits on the branch |
| **Partial Revert** | the new proof misfires and the fix is sound | Revert the proof's commit alone. The defect stays repaired |
| **Full Restore** | a real install stops receiving skills | Revert the merge commit through a pull request, then deploy from `main`. The version tag stays and the rollback is recorded. **The defect is back**, so the safety limit at the top of this plan applies again |
| **Forward Fix** | a text or an edge of the rule is wrong | Fix branch. Preferred over a full revert, because a revert reopens a P1 |

**Reversibility:** CHEAP, confidence HIGH. What a revert can't do is clean up a live install that a run overwrote in the meantime; a deploy from `main` does that.

## Operational Deployment Manifest

| Surface | Step after the merge | Who |
|---|---|---|
| `update.sh`, `install.sh`, `core/deploy/deploy.sh` | none; they run from the clone once it is on the merge commit | — |
| Process catalog citations | `build-process-catalog.py anchors resolve --write` on the release branch, before the merge (Stage 12 Phase A.5.8) | Stage 12 |
| Skills, packages, hooks, rules mirror, config templates | none changes | — |

**Citations to re-anchor at Stage 12.** Line citations in the catalog, at the pin: `deploy.sh` 181 on 21 pages, `setup-workspace.sh` 29 on 4, `update.sh` 27 on 3, `install.sh` 5 on 2.

### Schema Migrations (if applicable)

N/A — enumerated over frontmatter schemas, tracker schemas and config keys; `cowork_install_path` keeps its name, type and meaning.

### Memory Evictions (if applicable)

N/A — this release codifies no rule that is held in the auto-memory store.

## Phase A0 Results

- **G-PL5 (Mode R cache): HIT.** The readiness briefing on the planning sub-task (comment 8289808880, by the repository owner, 2027-01-01T20:04:56Z) records the card set, the milestone's update time and text, and the head of `main`. All were read again and match.
- **G-PL1, criteria current:** four criteria; every file they name exists at the pin. The card's line numbers are older than the pin. The current ones are in § Implementation Sequence.
- **G-PL2, crisping:** the description is actionable and the criteria can fail. One gap, for the hub: AC-1 doesn't say whether the sandbox config already names an install base. See § Follow-ups, H-1.
- **G-PL3, placement:** skipped. `main` has not moved since the briefing, and no new file is placed but this plan.
- **G-PL4, still a defect:** admitted as still valid **by reading the code**. The reproduction was not run, because the safety limit bars it. Stage 7 reads it from CI on Commit 1.
- **Currency decision:** keep the plan's scope and refresh the map. The evidence agrees on it.
- **Architecture lens, advisory:** no component is added or reshaped. ADR-013 makes the config value authoritative. Half A keeps that; B1 narrows it for redirected runs, which Stage 5 must write down.

## Operator Decisions (D-Gate Block)

### D-ReleaseClass

| Field | Value |
|---|---|
| Gate input | § Release Class |
| Pre-decided | No. It rides on plan approval |
| Gate decision | `hotfix` [RECOMMENDED] |
| Blocks | Stage 5 launch |
| Upstream compatibility | N/A — no skill-authoring surface |
| Reversibility · confidence | CHEAP · HIGH |
| Design-principle conformance | Agrees with the class the milestone declares |

### D-Version (recorded determination)

Patch, patch base v7.10, next free **v7.10.1**. Basis: the protocol's patch rule takes the latest shipped release plus one, v7.10 is the highest version tag on the remote, and v7.10.1 doesn't exist. The selection guide gives "a behavioural correction to a shipped release, shipped alone" the patch class. It binds only at the Stage 12 claim. Not a question.

### D-C Branch Topology (recorded determination)

SINGLE: one milestone, one branch, one pull request.

### D-Concurrency Posture (recorded determination)

P0, fully serial: one card.

## Quota Budget

**Verdict:** PASS (Checkpoint A, advisory) — basis UNSTATED, so the conservative default applies and no draw figure is given.
**Parallel-eligible spokes per parallel stage (from the Stage Applicability Matrix):** Stage 5: 1 · Stage 7: 1 · Stage 8: 1
**Per-spoke cost estimate:** size-bucket ordinal band `size:L`, moderate to high (source: heuristic)
**Assumed/stated remaining usage-window envelope:** UNSTATED → the conservative default
**Estimated cumulative draw % (worst parallel batch):** not synthesized; the basis is UNSTATED
**Routing:** PASS: proceed
**Note:** Checkpoint B re-validates at every `Agent`-tool launch.

## Follow-ups

**Settled before Stage 5.** The four criteria stay as filed and the new-config case is a release-level row above. The size is L. The Parallelization Map was refreshed.

**For the Stage 13 sweep.** Nothing is filed before Stage 9.

| # | Finding | Disposition |
|---|---|---|
| F-1 | The CI time of the first regression pass reached the mark at which the workflow asks for a fresh look at its budget, before this release adds an arm | Sweep finding: find what made the pass slower. No limit is raised here |
| F-7 | The end-to-end step takes 5.4 of its 10 minutes, 1.8 before this release. Its six full runs each reach another branch of the code, so none can simply go | Sweep finding, with F-1: make the runs cheaper. No limit is raised here |
| F-8 | An install with `PMO_INSTANCE_PATH` on a folder that is missing or empty ends with exit 73 and undoes its work, though a guide offers that variable for moving the folder. Nothing is written outside the folders it names, and `main` does the same | Sweep finding |
| F-9 | An update started from a folder other than the clone can't read the declared config keys. It warns, adds no missing key and goes on. The schema check looks in the current folder, and `update.sh` doesn't pass it the clone. `main` does the same, and nothing is written outside a sandbox | Sweep finding |
| F-2 | `test_sandbox_roots.sh` starts `update.sh` on the real home in two places, and only the preflight stops it | Sweep finding |
| F-6 | `test_deploy_sandbox.sh` and `test_deploy_detection_honesty.sh`, started by themselves with the config variable exported, can still write where that config points. The card holds both unchanged | Sweep finding |
| F-3 | Five other member suites prove the live install on `$HOME` rather than the account home, as the selection map already says | Sweep finding, known |
| F-4 | #8147 and #9933 stay open | Reference only |
| F-5 | `release/tools/verify-release-plan.sh --format=json` prints invalid JSON when an Expected Result cell holds a double quote. Seen on a draft of this plan; its table form was fine | Sweep finding |

## Version, Class and Stamps

### Stamp Manifest

| Surface | Token | Stamped by |
|---|---|---|
| This plan, Header, Version cell | the release-version token | Stage 12, after the claim |
| This plan's file name | the slug | Stage 12, renamed to the version |

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | § Header |
| 2 | File Change Matrix | § File Change Matrix |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria |
| 4 | Verification Plan | § Verification Plan |
| 5 | Release-version token | § Header, Version cell |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class | § Release Class |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | § Header |

## Deviation Log

| # | Stage | What was decided or changed | Authority |
|---|---|---|---|
| 1 | 4 | Size M became L, by the sizing rubric | Recorded decision on #10035 |
| 2 | 5 | The guard refuses the account's folder; the plan had recommended the search folder under the deploy root | Design decision on #10047 |
| 3 | 5 | ADR-013 gets no dated line, and its row is struck | The ADR authoring guide; recorded on #10047 |
| 4 | 5 | `INSTALLER-DEFAULT` and `SECOND-PROBE` struck, `DEPLOY-GUARD` and `GUIDE-SENTENCE` fired | § File Change Matrix |
| 5 | 5 | The environment form and a relative workspace root are repaired here. The design had left both for later cards; the release outcome covers them | Recorded on #10047 |
| 6 | 5 | `docs/UPDATE.md` joins as the thirteenth file | Recorded on #10047 |
| 7 | 5 | Five amendments from the second design review: the runner clears the root variables, a root value that starts with `-` is refused, isolated git commands in the sandbox clone, and two sets of corrected sentences | Design decision on #10047 (comment 8293415868) |
| 8 | 6 | The generated page `core/process-catalog/views/data-flow.md` joins Commit 3 | This plan, § File Change Matrix, "Generated catalog output" |
| 9 | 7 | The installer stops when the workspace root is given only as a variable. Dev testing had proposed a later card; the release outcome covers it, as it did in row 5 | Recorded on #10050 |
| 10 | 7 | Two checks added, one made able to fail, and three guide sentences corrected, from dev testing | Recorded on #10050 |
| 11 | 7 | The stop moves from `install.sh` into `docs/scripts/setup-workspace.sh`, the fourteenth file, and covers a directly started setup too. The tester had advised a later card; the outcome covers an install by either script, and the size stays L | Recorded on #10050 |

## Verification Evidence

Filled at Stages 7 and 8.

## Deployment Execution Log

Filled at Stage 12.

## Change Description

### Outcome

`update.sh` and `install.sh` now tell the deploy step which config and which workspace the run uses. An engineer can try an update or an install in a test folder, and the skills in the desktop application and in the home folder stay as they were. If the test config still names the application's own folder, the deploy step leaves that folder alone and says so.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #9674 | A redirected update or install deploys inside its own folders, and the install suite's own safety check now sees the install that was overwritten before | DONE: built. CI and Stages 7 and 8 have still to confirm it |

The card names one way out of the sandbox, the `--config-root` flag that never reached the deploy step. Three more are closed here, because the outcome covers them:

- **Both roots given by variables.** With `PMO_PLATFORM_CONFIG_ROOT` and `PMO_PLATFORM_WORKSPACE_ROOT` set and no flag, an update put the skills in the home folder's `.claude/skills`.
- **A relative workspace root.** The deploy step read `./sandbox` from the clone's folder and not from the caller's, so the skills landed inside the clone.
- **An install with the workspace root only in a variable.** The install has no such variable and said nothing, so it went to the home folder and to the application. `install.sh` and `setup-workspace.sh` now stop and name the flag to use.

### Key decisions

- **Both roots are the sign of a sandbox.** One redirected root alone is a supported set-up, so it changes nothing. Only with both does the deploy step leave the account's application folder alone.
- **The run goes on, with a notice.** A new sandbox config gets the application's own folder as its default, so this is an ordinary case and no mistake by the caller. The skills still go to the sandbox.
- **The more exact instruction wins.** A `PMO_PLATFORM_DEPLOY_ROOT` that the caller sets is kept over `PMO_PLATFORM_WORKSPACE_ROOT`. The flag `--workspace-root` wins over both.
- **A forgotten folder name is refused.** `--workspace-root --dry-run` used to take `--dry-run` for the folder. Both scripts now stop at once and name the flag.
- **The suite runner clears the three root variables for each member.** Without that, two members could hand the account's own config to a real deploy.
- **Tests first.** Commit 1 holds only tests and runs red in CI, and Commit 2 turns them green. The suite runner doesn't run on a real account before the merge.

### Reversibility

CHEAP, confidence HIGH: one revert of the merge commit restores the code, with no data migration; a live install that a run has already overwritten is put back by a deploy from `main`, not by the revert.

### Downstream impact

- **After the merge:** the usual `./update.sh`, and nothing else. It behaves as before for anyone who sets no root.
- **If you keep both variables set for your everyday workspace,** your next update puts the skills in that workspace's `.claude/skills` and no longer in `~/.claude/skills`. It leaves the application's copy alone and prints the notice. To keep the old behavior, set `PMO_PLATFORM_DEPLOY_ROOT` to your home folder. To move to the new one, set it to the workspace, so that `doctor.sh` looks there too.
- **Only `PMO_PLATFORM_WORKSPACE_ROOT` set:** nothing changes for an update. `./install.sh` or `setup-workspace.sh` without `--workspace-root` stops when the variable names a folder other than `~/Claude`, and shows the flag to add. That holds for the maintenance calls of `setup-workspace.sh` too, `--refresh-hooks`, `--restore-hooks` and `--list-hook-snapshots` among them. Before, they worked on `~/Claude` without a word.
- **The install suite can run on a real account** from the merge on, through its runner. A member started by itself, with the config variable exported, can still write where that config points. That is follow-up F-6.
- **CI:** the new checks add about 9 runner minutes to a pull request, 2.9 in each of the three places that run them. No limit changes.
- **Carried forward:** the follow-ups F-1 to F-9 above, for the Stage 13 sweep. #8147 and #9933 stay open.

### Cross-references

- This plan from its top; § Rollback Strategy and § Follow-ups hold the detail
- Milestone: `sandboxed-runs-write-only-inside-the-sandbox` (milestone 469)
- Design and its review: #10047 and #10048. Build record: #10049
- User-facing release notes: written at Stage 13 under `release/releases/notes/`, in the file of the version this release claims

## Issue References

- Closed by the release pull request at the merge: #9674.
- Planning sub-task: #10035. Design: #10047. Design review: #10048.
- Referenced only: #8147 (the same class in another reader), #9933 (another suite on the real home).
