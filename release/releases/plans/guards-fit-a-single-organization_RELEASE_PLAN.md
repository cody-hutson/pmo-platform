---
title: Release Plan — guards-fit-a-single-organization (the guards fit an install with one organization)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump class minor, v7.10 provisional; the operator renders the class at Stage 9, and the number binds only at the Stage 12 atomic claim)
milestone: guards-fit-a-single-organization
release_class: novel
reversibility: MODERATE / Confidence HIGH for the code (one merge commit, reverted as a unit); an act the operator runs with the changed tools stays after a revert, by design
---
# Release Plan: guards-fit-a-single-organization — the platform's guards fit an install with one organization

This file is the approved Stage 4 plan (comments 8158692463 and 8158694963 on #9983, approved in comment 8158764876) with every decision up to the Collective Review (comment 8165717186 on #9983) folded in. § Deviation Log lists what changed. The design detail stays in the Stage 5 comments that § Scope names; where a design and its amendment differ, the later text wins.

Names used here: "the wiring step" is `setup-workspace.sh --rehome-hook-wiring`. "The install check" is `docs/scripts/validate-install.sh`. "The path-leak guard" is `core/hooks/block-gh-path-leak.sh`, "the scope guard" is `core/hooks/block-scope-segregation.sh`, and the two together are "the filing guards". "The write guard" is `core/hooks/block-org-write-guard.sh`. "The reader" is `core/hooks/lib/hosted-body.sh`. "The guide" is `docs/organizations.md`.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor, provisional v7.10; shown to the operator at Stage 9 |
| **Date Created** | 2026-12-28 (Monday, UTC) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Plan approved, scope locked at the Collective Review on 2026-12-28 (UTC). #9793 left the release on 2026-12-31 by the operator's decision (DEV-18), and the other six cards are built, tested and through QA. The operator gave the GO at Stage 9 on 2026-12-31 (DEV-22). The merge is a question of its own |
| **Branch** | `release/guards-fit-a-single-organization` |
| **PR** | one, opened as a draft before the first test arms are pushed |
| **Milestone** | `guards-fit-a-single-organization` (milestone 472, epic #9279) |

**Baseline pin:** `origin/main` = `4aeba01a86a50e8c1b432470ffabcad7674cba91`. Every line number, count and "reads 0" below was read there. Stage 9 re-checks divergence against this pin.

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-28, domain: software }`

## Summary

- **Scope.** Six cards, 28 raw points, 32 effective, 36 different files, this plan not counted. A seventh card, #9793, was built and tested and then withdrawn (DEV-18).
- **Order.** Commit 0, then #9934, #9931, #9929, #9791, #9794, #9979. One branch, one writer at a time, one pull request, one merge.
- **No dependency inside the release.** The one there was, #9793 before #9794, went with #9793.
- **Operator gates left:** Stage 9 GO and Stage 12 Execute, asked separately. One new decision record, ADR-256, is a separate question at Stage 9.
- **Date to hold:** #9931 on `main` before Saturday 2027-02-20. Check 86 warns from that day and fails from Monday 2027-03-22 (UTC).
- **Live data:** nothing in this release runs on a real install before the operator runs it.

### Release Outcome Statement

**AFTER** — On an install with one organization, the guards keep the hooks the operator added, check a posted title as they check its body for private paths, do what their descriptions say about credentials, protect the names on Person records, and cost no more per write than they need to. No check asks that install for a decision it has no evidence for.

**BEFORE** — Extending the hook wiring drops the operator's own hooks. The path-leak guard doesn't read titles, the credential hook covers only some of the files that hold credentials, the protection list doesn't take the names on Person records, and the write guard costs more than its limit. A dated check will warn and then fail there with nothing to decide on.

**Actor(s):** Stage-6 engineering spokes; the operator, who runs `update.sh` and the wiring step.

**Success Indicator:** With one organization, `deploy.sh --check` neither warns nor fails on Check 86 at a simulated 2027-02-20 and 2027-03-22, and a hook the operator added is still in the list after the wiring step has run twice.

## Scope

| Issue | Title | Size | Files | Design (sub-task: comments) | Decision | Stage 6 |
|---|---|---|---|---|---|---|
| #9934 | Extending the hook wiring to repository sessions drops hooks the operator added to the same list | M, 4 | 5 | #9984: 8159823318, 8160968693 | 8160998238 | #9998 |
| #9931 | Decide Check 86's shakedown date before it warns, and give the Stage 13 close a step for the organization-control review | M, 4 | 6 | #9985: 8159625586, 8161303243 | 8161796839 | #9999 |
| #9929 | The write guard costs an install with one organization no more than it needs to, and records a missing workspace setting | M, 4 | 5, and 1 conditional | #9989: 8163352126, 8164776970 | 8164802638 | #10003 |
| #9791 | The protection list also takes the names and aliases on Person records | L, 8 | 14 | #9990: 8162944946, 8164557452, 8165613682 | 8165659744 | #10004 |
| #9794 | The path-leak hook scans posted titles as well as bodies | M, 4 | 5 | #9987: 8161963639, 8163849020 | 8163893587 | #10001 |
| #9979 | The hook that watches for credentials does not cover every form | M, 4 | 4 | #9988: 8161065305, 8161768492 | 8161823137 | #10002 |

**Size:** 28 raw × 1.15 (`novel`) = 32 effective, above the 15–25 band and kept whole by operator Override (2026-12-28), which covers any recount up to 55 effective. Above that it returns to the operator. No eighth card. One tracked file changed, created or removed counts as one, tests and generated pages included; a file that two cards write counts once for each.

**Cards with five or more files, each kept as one card:** by the operator, #9934, #9929 and #9791 in the first answer of 2026-12-28 and #9931 with up to six files in the second; #9794 with five, decided by the epic's coordinator as a consequence of the operator's answer of 2026-12-31, to be confirmed on the Stage 9 ledger.

### Dependency Graph

```
#9934 ──► #9930                      hard, outside: every-guard-watches-every-tool waits for this release

#9931 ··► #9929 ··► #9791            shared file: docs/organizations.md
#9929 ··► #9979                      shared file: the generated hook page, built again after each
```

| Edge | Kind | Why |
|---|---|---|
| #9934 → #9930 | hard, cross-milestone | #9930's body says "Depends on #9934". Nothing here waits for #9930 |
| #9931 ··► #9929 ··► #9791 | file contention | All three edit the guide, in different sections |
| #9929 ··► #9979 | file contention | Each builds `core/rules/bypass-mode-readiness.md` again from its sources |

- **Cycles:** none. The graph has no compositional edge, so no cycle is possible inside the bundle.
- **Critical path:** none inside the bundle. The one typed edge on the six cards is #9934 → #9930, which points outside.
- **The dotted lines are not compositional edges.** They order edits to a shared file; neither card's result needs the other's.

### File Change Matrix

One row per file and card. A file that two cards write appears once under each. The one row marked `CONDITIONAL:` stays conditional after Commit 0 on purpose: its condition is read from the first two CI runs of #9929's wave (§ Verification Plan).

`NNN` stands for a decision-record number that is taken when the record is written. The wave that writes it puts the number into this file in the same commit.

```
# release record, not counted in the size
release/releases/plans/guards-fit-a-single-organization_RELEASE_PLAN.md  ADD
```

**#9934: 5 files**

```
docs/scripts/setup-workspace.sh  EDIT
docs/UPDATE.md  EDIT
core/deploy/tests/test_rehome_hook_wiring.sh  EDIT
docs/scripts/validate-install.sh  EDIT
core/deploy/tests/test_validate_install.sh  EDIT
```

**#9931: 6 files**

```
core/deploy/deploy.sh  EDIT
core/standards/gate-efficacy-standard.md  EDIT
release/references/pipeline/stage-13-close.md  EDIT
docs/organizations.md  EDIT
core/ADRs/ADR-256-install-answers-its-own-shakedown.md  ADD
core/ADRs/ADR-167-written-is-not-repo-derivable.md  EDIT
```

**#9929: 5 files, and 1 conditional**

```
core/hooks/block-org-write-guard.sh  EDIT
core/hooks/tests/block-org-write-guard.test.sh  EDIT
core/rules/bypass-mode-readiness/block-org-write-guard.md  EDIT
core/rules/bypass-mode-readiness.md  EDIT
docs/organizations.md  EDIT
core/hooks/tests/timing-arm-selection.test.sh  EDIT  CONDITIONAL:cost-limit-graded-on-ci
```

**#9791: 14 files**

```
core/deploy/generate-protection-needles.py  EDIT
core/deploy/tests/test_generate_protection_needles.py  EDIT
docs/organizations.md  EDIT
core/disciplines/people-coverage-graph.md  EDIT
core/specs/operational-artifact-inventory.md  EDIT
core/config/localized-context-needles.txt.example  EDIT
core/deploy/tools/dispose-organization.py  EDIT
core/deploy/tools/tests/test_dispose_organization.py  EDIT
core/config/localized-context-needles.txt.exempt.example  EDIT
operations/templates/people-graph-clarification-queue-template.md  EDIT
packages/ppm-agent.skill  EDIT
packages/ppm-agent.skill.sha256  EDIT
core/deploy/tools/tests/test_person_keying.py  EDIT
core/deploy/extract-roster-needles.sh  EDIT
```

**#9794: 5 files**

```
core/hooks/block-gh-path-leak.sh  EDIT
core/hooks/tests/block-gh-path-leak.test.sh  EDIT
core/hooks/lib/hosted-body.sh  EDIT
core/standards/gh-api-convention.md  EDIT
docs/module-apis.md  EDIT
```

**#9979: 4 files**

```
core/hooks/block-credential-reads.sh  EDIT
core/hooks/tests/block-credential-reads.test.sh  EDIT
core/rules/bypass-mode-readiness/block-credential-reads.md  EDIT
core/rules/bypass-mode-readiness.md  EDIT
```

#### Read-only inputs

```
core/settings.json.template  READ
core/hooks/lib/org-scan.sh  READ
core/hooks/lib/scope-guard.sh  READ
core/hooks/tests/scope-guard.test.sh  READ
core/hooks/tests/ghsa-g9g6-primitive-fail-closed.test.sh  READ
core/hooks/tests/ghsa-xxjm-long-input-matchers.test.sh  READ
core/deploy/tools/org-scan.py  READ
core/schemas/entity-field-schemas.md  READ
```

#### Release-wide explicit non-scope

```
core/governance/OPERATIONS.md  NOT EDITED
release/governance/release-process.md  NOT EDITED
core/deploy/tools/org-scan.py  NOT EDITED
core/settings.json.template  NOT EDITED
core/ADRs/README.md  NOT EDITED
```

**New executables:** none, so no script-allowlist row is owed.

| Card | Files at Stage 4 | Files now | Class |
|---|---|---|---|
| #9934 | 5 | 5 | M 4 |
| #9931 | 4, up to 11 | 6 | M 4 |
| #9929 | 7, up to 9 | 5, and 1 conditional | M 4 |
| #9791 | 6, up to 8 | 14 | L 8 |
| #9793, withdrawn | 9, up to 14 | — | — |
| #9794 | 4 | 5 | M 4 |
| #9979 | 4, up to 6 | 4 | M 4 |
| **Raw** | **44 at the largest** | **28** | |
| **Effective, × 1.15** | **51** | **32** | |

Three cards sit near a line: #9791 is two files from XL, #9931 is one from L, and #9794 is two.

### File Contention Map

| File | Cards | Same lines? | Resolution |
|---|---|---|---|
| `core/rules/bypass-mode-readiness.md` | #9929, #9979 | Generated | Built again in each wave, never merged by hand |
| `docs/organizations.md` | #9931, #9929, #9791 | No: the review section, two sentences in step 1, then the protection sections | In wave order |

**Shared at run time, not as an edit.** `core/hooks/lib/scope-guard.sh` and `core/hooks/lib/org-scan.sh` are loaded by several guards. No card edits either. The whole hook harness is read from CI all the same.

**Integration points**

| Point | Cards | What has to agree |
|---|---|---|
| The reader call in the path-leak guard | #9794 alone | One call that returns body and title for every form that § 2.2 names for this guard (CIAC-1) |
| The statements of coverage: § 2.2, the reader's header, the hook list | #9794 alone | All say what the gates do (CIAC-2) |
| The generated hook page | #9929, #9979 | It equals its sources after the last wave (CIAC-3) |
| The number of organizations | #9791, #9929, #9931 | Each counts one on a one-organization install, also with Person names in the list (CIAC-5) |
| "This entry is the platform's" | #9934 alone | The step, its own closing check and the install check use one rule |

**Files that no other card touches:** everything in #9934 and everything in #9979 except the generated page.

### Tier-A activated design artifacts

| Artifact | Flow class | Trigger | Tier |
|---|---|---|---|
| `hosted-body-posting-forms`, the table in `core/standards/gh-api-convention.md` § 2.2 | data-flow | What the path-leak guard reads from each posting form changes (#9794) | Tier-B, refresh of an existing artifact; graded at Stage 13 (G-CL6) |

## Implementation Sequence

| Wave | Card | What lands | Why here |
|---|---|---|---|
| 0 | plan file | `release/releases/plans/guards-fit-a-single-organization_RELEASE_PLAN.md`, alone | Engineering Commit 0 |
| 1 | #9934 | The suite's own home and config folder first, then the arms, then the merge, the backup, the dry run, the install check and § 3.6 | #9930 waits for it. It shares no file with the other cards |
| 2 | #9931 | Two commits: the gate that stands the deadline down where there is nothing to compare; then the install's own answer with the new record and ADR-167's line | It has the date. Early in the branch, it can be moved out alone if the release slips |
| 3 | #9929 | The Cost section, then the figures, then the line for a missing setting | It needs figures from two CI runs, so it comes early. The accepted design has no early exit and edits no library |
| 4 | #9791 | Names on Person records as a protection source | After #9929, because it makes the protection list longer |
| 5 | #9793 | Built, tested and withdrawn: its parts are out of the branch again (DEV-18) | It came before #9794 |
| 6 | #9794 | The title in the path-leak guard's reader call, reworked after #9793 left | Same hook as wave 5, so the same builder |
| 7 | #9979 | The credential hook | It shares only the generated page |

**Rules for every wave**

1. Each behaviour named in a criterion gets a suite arm that is shown failing with the change taken out, before Dev Testing. The evidence goes in the wave's comment. For #9794 and #9979 the comment gives counts only.
2. Waves 3 and 7 build the generated hook page again from its sources in the same commit. Nobody edits it by hand.
3. Arm labels in the Verification Plan are binding. A wave that renames one changes its row in the same commit.
4. History on the branch is merge-only. No rebase and no force push.
5. No commit message carries a closing keyword. The work item goes in the trailing `(#N)`.
6. **Waves 6 and 7 come last, as wave 5 did before it was withdrawn, and push the arms together with the code.** A pushed branch is public before the fix is on `main`, so the time between the two is kept short. The run that shows the arms failing first is taken from that one suite, in a throwaway home folder.
7. **Wave 1 pushes its arms before its code.** Its suite runs in CI only, so the failing run comes from the draft pull request.
8. If an arm disagrees with its design, the design goes back to Stage 5.

**What is not in any wave.** The process catalog's line citations are re-anchored once, at Stage 12 (§ Operational Deployment Manifest).

### Agent-Editability Read

**Derivation** — controls read at commit `4aeba01a8`:
- Tier-0 floor: `core/hooks/block-autonomy-ceiling.sh` — every `case "$ABS_TARGET"` block whose arms invoke `always_block "BLOCK-AUTONOMY-001"`: 2 blocks observed of 4 `case "$ABS_TARGET"` blocks. Each block's arms, one per line:

```
block 1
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
block 2
*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md
```

- Sanctioned-session gate: `core/hooks/block-skill-direct-edit.sh` — `SKILL_SCOPE_RE` = `(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$`; arming key = the per-skill migration marker; exemption list resolved at the deployed path — `undetermined` (a deployed operator file, not read).

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #9934 | all 5 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |
| #9931 | all 6 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |
| #9794 | all 5 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |
| #9979 | all 4 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |
| #9929 | all 6 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |
| #9791 | all 14 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |

No card needs `core/governance/OPERATIONS.md`, a `CLAUDE.md` or `RELEASE_PROTOCOL.md`. The empty columns are probe P-3 of the Stage 4 evidence (comment 8158694963). The rows added at Stage 5 were read against both controls again. "Unconstrained" means that no control refuses the write; every change still needs this plan's approval.

## Risk Register

| # | Risk | Likelihood · impact | Mitigation | Owner |
|---|---|---|---|---|
| R1 | **The date.** #9931 is not on `main` by Saturday 2027-02-20, and every install at v7.07 or later starts to warn, then fails from 2027-03-22 | Low · High | Wave 2, so it is ready early. The hub reads the date at each stage gate. If a gate shows that the release cannot merge in time, the operator chooses: land #9931 alone in its own pull request, which changes the membership, or accept the warning | Hub; operator for the choice |
| R2 | **The wiring step removes or keeps the wrong entry.** It cannot always tell an entry the platform dropped from one the operator added | Medium · High | The step takes out only an entry the template has or that it saved on an earlier run. When in doubt it keeps the entry and names it. AC-2 and AC-5 are the arms | #9934 Stage 6 |
| R3 | **A test touches the real home folder.** The wiring suite sets no home or config folder today | Medium · High | Isolation is the first commit of wave 1. That suite runs in CI only. Nobody runs the wiring step on a real install | #9934 Stage 6 |
| R4 | **The clock goes quiet when it should not.** A count that cannot be read is taken as "one organization" | Low · High | Unreadable is not one. The arm OX-17 covers every count that cannot be read | #9931 Stage 6 |
| R5 | **The end of the shakedown has to be readable from the repository** (rule W2), and an install's own answer is not | Settled | The new decision record states the exception and its limits. The operator accepted it at Stage 9 (DEV-22), and its status changes when the release closes. Without that, the commits that hold only this answer would have come out before the merge: `65f52bf9d`, then `d05f6b498`, then `2460f7182`. It is the last number in use, so no gap is left | #9931; operator |
| R6 | **The path-leak guard gives notice of ordinary posts** now that it reads titles too | Medium · Low | A clean arm beside every planted one, in the same shape | #9794 Stage 6 |
| R7 | **The credential hook refuses harmless work at once.** It has no warn setting | Medium · Medium | A harmless form beside each new refusal, and today's harmless arms kept unchanged | #9979 Stage 6 |
| R8 | Fell away. No early exit is built: the guard does the same work with fewer programs (DEV-11) | — | — | #9929 |
| R9 | Settled. The line for a missing setting goes into the guard's error log, so no arm of criterion 2 has to change for criterion 3 | — | — | #9929 |
| R10 | **An ordinary word enters the protection list** as a one-word person name, and the commit hook blocks clean work | Medium · Medium | The five-character floor, the exemption file, and a stop: the list is not written until the operator has read each one-word name. An agent never answers that stop | #9791 Stage 6; operator |
| R11 | **Detail about an open gap becomes public** through an arm name, a commit message or a comment. A pushed branch is public before the fix is on `main` | Medium · High | Neutral arm labels, counts only, detail through the hub. Every public text is read against `SECURITY.md` before it is posted | Every spoke; hub |
| R12 | **A card reaches XL.** #9791 has 14 files; 16 is XL | Low · Medium | A file outside the settled list stops the wave and goes to the hub | Hub |
| R13 | **`main` moves under us.** `deploy.sh` and the gate-efficacy standard are changed by many releases | High · Low | Merge `origin/main` before Stage 7 and before Stage 12. Re-anchor the process catalog's citations at Stage 12 | Hub |
| R14 | **CI reaches a time limit.** Waves 3, 6 and 7 add arms to the hook harness, whose job stops at 110 minutes on macOS and at 60 on Linux | Low · Medium | Read the harness job's duration on the release pull request against `main`. A longer run is a cause to find, never a limit to raise | Hub |
| R15 | **CI cannot grade the write guard's limit.** Readings on a shared runner move too much | Medium · Low | The rule of two runs in § Verification Plan. If it is missed, CI prints the figures, and a person's machine grades them. The follow-up card first planned for the rest is not filed: the item is below the filing threshold and stays in its record (DEV-22) | #9929 Stage 6; hub |
| R16 | **After the merge, one deploy check fails on an install until its protection list is built again,** if Person records change what the list must hold | High · Low | The operator's steps stand in the release note, as one text. Until then the old list stays in use | Operator |

## Delivery Strategy

- **Branch:** `release/guards-fit-a-single-organization`, one for all cards. **Pull request:** one, closing the six cards from its Issue References block.
- **Concurrency:** one writer at a time, in wave order.
- **Merges:** `origin/main` is merged in before Stage 7 and again before Stage 12, with the Process-catalog citation gate read after the second one. The release merges only on the coordinating session's go, one release at a time.
- **Stage 12:** the merge, then every push-triggered required check is read on the merge commit, then the version claim.
- **Rollback:** a revert pull request, then a deploy and a hook refresh. The next section has the cases.
- **A red check** that comes only from a failed download or an outage runs again once. Any other red check stops the run until its cause is found and fixed; at Stage 12 it goes to the operator first.
- **Changes after the pull request opens:** each repair is its own commit, and Stage 7 runs again for the card it touches.

## Stage Applicability Matrix

| Card | 5 Solutioning | 5 · A6.5 adversarial review | 6 Engineering | 7 Dev Testing | 8 QA | 9–13 |
|---|---|---|---|---|---|---|
| #9934 | Yes | Yes | Yes | Yes | Yes | release-wide |
| #9931 | Yes | Yes | Yes | Yes | Yes | release-wide |
| #9793 | Yes | Yes | Yes | Yes, FAIL | Withdrawn | — |
| #9794 | Yes | Yes | Yes | Yes | Yes | release-wide |
| #9979 | Yes | Yes | Yes | Yes | Yes | release-wide |
| #9929 | Yes | Yes | Yes | Yes | Yes | release-wide |
| #9791 | Yes | Yes | Yes | Yes | Yes | release-wide |

- **Nothing is skipped.** Every card changes what a check, a hook, an installer or a generator does, so none is trivial and none is free of functional impact.
- **A6.5** was its own sub-task for each card, and all seven finished before the Collective Review locked scope.
- **Stage 9** is one deep review of the whole pull request. **Stages 10 and 11** are compressed, as for every git-native release. **Stage 12** and **Stage 13** run once.
- **Dev Testing and QA** have one sub-task for each card.

## Verification Plan

**Criterion baseline.** 18 criteria on the six cards. Every one reads word for word as it did at the plan gate.

`ac_baseline: { #9934: 5, #9931: 3, #9794: 3, #9979: 2, #9929: 3, #9791: 2, read_at: 4aeba01a86a50e8c1b432470ffabcad7674cba91 }`

### Per-Issue Verification

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #9934 | AC-1 | `grep -c -F -e "[operator-hook-kept]" -e "[mixed-group-kept]" -e "[same-script-twice-kept]" -e "[extra-matcher-kept]" -e "[lookalikes-kept]" -e "[settings-link-kept]" core/deploy/tests/test_rehome_hook_wiring.sh` at least 6 | The operator's hook and its matcher are there after the step, beside every template entry |
| #9934 | AC-2 | `grep -c -F -e "[dropped-entry-removed]" -e "[second-run-same]" -e "[moved-platform-hook-returned]" -e "[record-missing]" -e "[saved-list-survives-rebuild]" -e "[moved-workspace-cleaned]" -e "[unreachable-workspace-kept]" -e "[two-workspaces]" core/deploy/tests/test_rehome_hook_wiring.sh` at least 8 | An entry the template dropped goes; a second run changes nothing |
| #9934 | AC-3 | `grep -c -F -e "[dry-run-names-kept]" -e "[suite-isolated]" core/deploy/tests/test_rehome_hook_wiring.sh` at least 2 | The dry run names each hook that is not the platform's and says that it is kept. The suite never touches the caller's home folder |
| #9934 | AC-4 | `grep -c -F -e "[first-backup-survives]" -e "[damaged-target-untouched]" core/deploy/tests/test_rehome_hook_wiring.sh` at least 2 | After two runs, a backup still holds the settings from before the first |
| #9934 | AC-5 | `grep -c -F -e "[kept-hook-with-arguments]" -e "[broken-platform-entry]" -e "[own-hooks-only-not-rehomed]" -e "[nothing-to-judge-by]" -e "[wrong-shape-reported]" -e "[one-rule-in-both-scripts]" core/deploy/tests/test_validate_install.sh` at least 6 | The check passes with a kept hook that takes arguments, and fails on a broken platform entry |
| #9931 | AC-1 | `grep -c -F "OX-16" core/deploy/deploy.sh` at least 1 | Self-test arm: one organization, at both dates, neither warns nor fails |
| #9931 | AC-2 | `grep -c -F "OX-17" core/deploy/deploy.sh` at least 1 | Self-test arm: two organizations and no decision, it warns and then fails; also every count that cannot be read |
| #9931 | AC-3 | `grep -c -F "Reviewing what they found" release/references/pipeline/stage-13-close.md` at least 1 [READER-GRADED — the step says what to record when there is nothing to review] | Phase A13.5 names the review and says what the operator's note holds when there is nothing to review |
| #9794 | AC-1 | `grep -c -F "[title:planted]" core/hooks/tests/block-gh-path-leak.test.sh` at least 1 | A planted path in a title is reported |
| #9794 | AC-2 | `grep -c -F "[title:clean]" core/hooks/tests/block-gh-path-leak.test.sh` at least 1 | A clean title reads clean |
| #9794 | AC-3 | [READER-GRADED — § 2.2 names the title among the fields that the path-leak guard scans] | Named |
| #9979 | AC-1 | `grep -c -F "[held-form-" core/hooks/tests/block-credential-reads.test.sh` at least 1 [READER-GRADED — each of the N held forms has refusing arms, with N from the hub] | The public record gives the count only. For one form the cover is partial, and the rest is a limit on the Stage 9 ledger |
| #9979 | AC-2 | `grep -c -F "[harmless-form-" core/hooks/tests/block-credential-reads.test.sh` at least 1 [READER-GRADED — one harmless arm beside each new one, and every arm of today's suite still there and passing] | Today's suite has 24 arms |
| #9929 | AC-1 | `grep -c -F -e "[cost-limit:none]" -e "[cost-limit:one]" core/hooks/tests/block-org-write-guard.test.sh` at least 2 [READER-GRADED — the two medians and the resolver's, with the host and the commit] | At most 1.25 times one resolver call, each count with its own list. Graded in CI only if the conditional row goes in; otherwise on a person's machine |
| #9929 | AC-2 | [READER-GRADED — the suite from the build's base commit, without its Cost section, passes in CI on the built guard, and the count keeps its three sources] | Passes unchanged. Stage 5 names no arm that has to change |
| #9929 | AC-3 | `grep -c -F -e "[missing-setting:one-row]" -e "[correct-setting:no-row]" core/hooks/tests/block-org-write-guard.test.sh` at least 2 | One line a UTC day in the guard's error log for a missing folder, none for a correct setting |
| #9791 | AC-1 | `grep -c -F -e "[person-names:placed]" -e "[person-names:operator-left-out]" core/deploy/tests/test_generate_protection_needles.py` at least 2 | Name and passing aliases in the right block; the operator's own name is not written |
| #9791 | AC-2 | `grep -c -F "[person-names:list-is-superset]" core/deploy/tests/test_generate_protection_needles.py` at least 1 | Every earlier entry is still there |

**The conditional row of #9929.** `core/hooks/tests/timing-arm-selection.test.sh` joins the release only if the first **two** CI runs of wave 3 read 1.10 or less for every limited case and 1.40 or more for the control, in CPU time, on macOS and on Linux. If the row goes in and a limited case then reads above 1.10 in the row's own first CI run, it comes out again, even when that run is green. If it stays out, CI prints the figures and one follow-up card takes the rest.

**Release-wide assertions**

| Assertion | Method | Expected |
|---|---|---|
| No file outside the plan changes in `.github/` | `git diff --name-only origin/main...HEAD -- .github` expect 0 | 0. A CI change is a new finding, not a detail |
| The governance files stay as they are | `git diff --name-only origin/main...HEAD -- core/governance release/governance` expect 0 | 0 |
| Close keywords in commits | declared, verification deferred to `core/deploy/tools/check-commit-close-keywords.py` in CI and before each push | exit 0 |
| Catalog views and citations current | declared, verification deferred to `.github/workflows/process-catalog-check.yml` on the release pull request | green |
| The rules mirror and the script allowlist need no change. One package changes with its hash, `ppm-agent` (#9791) | declared, verification deferred to `.github/workflows/deploy-check-ci.yml` | green |

**Where each suite may run.** The whole hook harness, the install regression set and the wiring step never run in an agent session. CI decides every criterion; a local run is only an early signal.

| Card | Suite | Its own home folder today | Before CI |
|---|---|---|---|
| #9934 | `core/deploy/tests/test_rehome_hook_wiring.sh` | No, and it has no script-allowlist row and gets none | CI only |
| #9934 | `core/deploy/tests/test_validate_install.sh` | Yes: each arm sets `HOME` to its own sandbox | Local run allowed |
| #9931 | `core/deploy/deploy.sh --self-test`, group OX | Yes, by its own header | Local run allowed. Never `--check` as evidence: it reads the live workspace |
| #9794 | `core/hooks/tests/block-scope-segregation.test.sh`, because its guard loads the same reader | Yes | Local run allowed |
| #9794 | `core/hooks/tests/block-gh-path-leak.test.sh`, `core/hooks/tests/ghsa-xxjm-long-input-matchers.test.sh` | No: the caller's `HOME` passes through | Locally only with `HOME` set to a new `mktemp -d` folder in the same command |
| #9979 | `core/hooks/tests/block-credential-reads.test.sh` | No | As the row above |
| #9929 | `core/hooks/tests/block-org-write-guard.test.sh` | Yes | Local run allowed. Cost figures name the host and its load |
| #9791 | `core/deploy/tests/test_generate_protection_needles.py` | Yes | Local run allowed |
| #9791 | `core/deploy/tools/tests/test_dispose_organization.py` | Yes | Local run allowed, never with `--real-trash` |
| #9791 | `core/deploy/tools/tests/test_person_keying.py` | Yes: `HOME`, the workspace and the instance folder | Local run allowed, and first in wave 4 |
| #9791 | `core/deploy/tools/tests/test_add_organization.py` | No: the caller's environment passes through | First in wave 4, locally only with `HOME`, `CLAUDE_WORKSPACE_ROOT` and `PMO_INSTANCE_PATH` set into a new `mktemp -d` folder in the same command, and every other `PMO_` and `XDG_` variable taken out |

If the script guard refuses a form, the run moves to CI. It is not tried another way. #9933, a neighbouring suite that uses the real home folder, is open and is not run by this release.

No row of this plan runs the whole of `deploy.sh --check`, and no public record quotes a live run's exit status or issue total: both depend on an install's private files.

## Cross-Issue Acceptance Criteria

- [ ] **CIAC-1 (#9794 on `core/hooks/block-gh-path-leak.sh`):** a planted title is read in every form that § 2.2 of `core/standards/gh-api-convention.md` names for this guard. Narrowed in DEV-20. *Method:* `grep -c -F "[title:every-form]" core/hooks/tests/block-gh-path-leak.test.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-2 (#9794 on the coverage statements):** the hook list in `docs/module-apis.md` no longer says that the path-leak guard reads bodies only, so it agrees with § 2.2 and the reader's header. *Method:* `grep -c -F "in gh issue and pull-request bodies" docs/module-apis.md` expect 0. *Graded at Stage 9 QC3.5 on the merged PR.* control: `grep -c -F "block-gh-path-leak.sh" docs/module-apis.md` → 1
- [ ] **CIAC-3 (#9979 × #9929 on `core/rules/bypass-mode-readiness.md`):** after the last wave, the generated page equals what its sources give. *Method:* declared, verification deferred to Check 38 in `.github/workflows/deploy-check-ci.yml`, which reads the source page of each card: `core/rules/bypass-mode-readiness/block-credential-reads.md` for #9979 and `core/rules/bypass-mode-readiness/block-org-write-guard.md` for #9929. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-5 (#9791 × #9929 × #9931 on the number of organizations):** a Person name adds no organization to the protection list that no Organization record backs, so an install with one organization still counts one, in the write guard and in the sweep. *Method:* `grep -c -F "[person-names:no-new-organization]" core/deploy/tests/test_generate_protection_needles.py` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*

CIAC-1 and CIAC-5 read 0 at the pin, and CIAC-2 reads 1, so all three fail today, as they should. The probes grade that an arm exists; the suites' own CI runs grade what it does.

A fourth criterion, on the arms of #9793 and a library that no card edits, left the release with that card (DEV-18). Its number is not used again.

## Cross-PR Overlap Audit

### Baseline SHA

`4aeba01a86a50e8c1b432470ffabcad7674cba91`

| Population | Read | Result |
|---|---|---|
| Open pull requests | 2026-12-28T17:15:56Z | 0 |
| Remote branches | same read | 2: `main`, and one `chore/` branch, which is not a release branch |
| Last 30 merged pull requests | #9785 to #9982 | They touched 28 of the 43 existing files that the plan listed at Stage 4; 15 were untouched. The Collective Review and Stage 9 read the change since the pin |

- **`overlap_class`:** every overlap is with work already inside the baseline, so none can conflict at our merge. No sequencing follows from it. They are not split into `append-pattern` and `line-range-overlap`: the split only informs open siblings, and there are none.
- **The busiest files,** where the next sibling release is most likely to meet us: `gate-efficacy-standard.md` (6 of the 30), `deploy.sh` (5), `organizations.md` (4), then `controls-register.tsv`, `operational-artifact-inventory.md` and `module-apis.md` (3 each).
- **Structural sub-audit:** the mover set is empty. No card renames, moves or deletes a file, so there is no structural surface and no Tier-S edge from this side. No sibling is in flight, so there is none from the other side. Version slot: no other release holds a claim on v7.10.
- **It goes stale** when any release merges before Stage 9. The Stage 9 mid-pipeline check reads the change since the pin again.

### In-Flight Release Roster

**Measured at:** `4aeba01a8` · `2026-12-28T17:15:56Z` · **Population:** n=0 sibling(s)

None in flight at `4aeba01a8` / `2026-12-28T17:15:56Z`. The population is open pull requests with a `release/*` head, drafts included, and remote `release/*` heads without one. This is a pinned measurement and carries no verdict.

**Planned neighbours.** The milestone page's Parallelization Map names them. All are file contention, and none is in flight.

## Version, Class and Stamps

### D-Version

| Field | Value |
|---|---|
| Mode | `versioned`, trigger WV-1: hooks, checks, tests, an installer step and a generator change what they do |
| Bump class | `minor`, floor v7.10 |
| Provisional number | v7.10. The highest tag on the remote is v7.09, read with `git ls-remote --tags origin` on 2026-12-28; no release is in flight, so it is the next free number |
| Evidence for `minor` | The guide's `minor` row "Protocol text addition or modification": guards read and refuse more, a Stage 13 step is added, a check's clock changes. No `major` row fits: no new skill, no new governance file, no skill behaviour change. No `patch` row fits: this is not a hotfix shipped alone |
| Checked again | Engineering Commit 0, and the atomic claim at Stage 12, where the version tool's dry run is compared with `git ls-remote --tags origin`. The class is shown to the operator at Stage 9 |
| Reversibility · confidence | CHEAP · HIGH |

### Stamp Manifest

| Surface | Token | Stamped by |
|---|---|---|
| This file, § Header, Version cell | the release-version token, once | `release/tools/claim-version.sh` at the Stage 12 claim |

No other file carries it.

### Release Class

`novel`, × 1.15, as the milestone declares and the hub recorded at the plan gate (comment 8158764876). Two designs were open then, #9931's clock and #9929's early exit. None of the three `cross-cutting` triggers fires: one pipeline stage file is edited, none of the six rule-defining files, and there is no compositional edge. Stage 5 changed none of that. Posture: Engagement Standard · Stage 9 review Deep · Stage 5 for all · outcome window 30 days.

### Other recorded determinations

| ID | Determination | Basis | Reversibility · confidence |
|---|---|---|---|
| D-C Topology | SINGLE: one release branch, one pull request | The milestone's own constraint; the cards share few files | CHEAP · HIGH |
| D-Concurrency Posture | P0, fully serial | The default. The generated page is rebuilt in two waves, and two cards edit the same lines | CHEAP · HIGH |
| D-Exception path (#9979; #9793 until it left) | Every held item is refused or read by default. An exception is recorded at Stage 7 by count only and goes on the Stage 9 ledger | Comment 8158692463 | CHEAP · HIGH |

### Decision records

| Card | Record | What happens |
|---|---|---|
| #9931 | New: an install's answer to its own shakedown stays on the install. It supersedes ADR-167 in part, and ADR-167 gets one frontmatter line in the same commit | Accepted by the operator at Stage 9, in a question apart from the GO. The record's status changes at Stage 13 |
| #9934, #9929, #9791, #9794, #9979 | None | Their designs keep to the accepted records |

No accepted record gets a decision edit. The next free number is 256 at the pin (`renumber-adr.py --detect`: anchor 255). It is read again when each record is written and again at Stage 12. No record is registered in `core/ADRs/README.md`, which is curated and not an index.

## Commit-0 Version Re-Verify Record

The Commit 0 comment on #9998 records the re-verify: the tag read, the next free number for `minor`, and the stamp check.

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | § Header |
| 2 | File Change Matrix | § File Change Matrix |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria |
| 4 | Verification Plan | § Verification Plan |
| 5 | Stamp manifest | § Header, Version cell; § Stamp Manifest |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class | § Release Class |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | § Header |

## Rollback Strategy

| When | How | Tier |
|---|---|---|
| Before the merge | Revert the card's commits on the branch. Later waves are tested again | CHEAP |
| After the merge | A revert pull request, a deploy and a hook refresh. The version tag stays and the rollback is recorded | MODERATE |
| The operator declines a new decision record at Stage 9 | The record, its line on the older record and the code that rests on it come out before the merge: for #9931 the three commits that R5 names | CHEAP |
| One card is wrong after the merge | #9934, #9931, #9929, #9979, #9794 and #9791 can each be reverted alone; the generated page is built again for #9929 and #9979. For #9931 and for #9791 one line of `docs/organizations.md` each is edited by hand | MODERATE |
| After an operator ran the new wiring step | Put back the copy the step named | CHEAP |
| After an operator built the longer protection list | Build it again with the older generator, then delete the lines of those names from the `neutral` block by hand. Until then they go on blocking. The list is the operator's own file, never in the repository | CHEAP |
| #9931 is reverted after 2027-02-20 | The old clock returns and warns at once, and fails from 2027-03-22. Fix forward instead | EXPENSIVE to leave reverted |

Confidence in the code rollback is HIGH: one merge commit, no data migration.

## Operational Deployment Manifest

| Surface | Step after the merge | Who |
|---|---|---|
| The three changed guards and the shared reader (#9794, #9979, #9929) | Refresh the installed hooks, then read the drift check | Operator, at Stage 12 |
| The hook wiring (#9934) | Only on an install that uses the user-level list: preview, read the names it says it keeps, then run it | Operator |
| The protection list (#9791) | Build it again from the preview, by the operator's steps in comment 8165613682. Check 84 reads red until that is done, if Person records change what the list must hold | Operator |
| The skill `ppm-agent` (#9791) | `core/deploy/deploy.sh --deploy ppm-agent`. One text of its clarification-queue template changed | Stage 12 |
| The rules mirror | Deploy, then the mirror check | Stage 12 |
| Process catalog citations | Run the citation resolver on the release branch and commit, before the Stage 12 merge | Stage 12 |

No schema migration and no new scheduled task. One skill deploy: `ppm-agent`.

**Citations to re-anchor at Stage 12.** Committed line citations per edited file, at the pin: `deploy.sh` 181, `setup-workspace.sh` 29, `validate-install.sh` 24, `gate-efficacy-standard.md` 13, `docs/UPDATE.md` 6, `stage-13-close.md` 2. The hooks, the guide and the generator have none. #9929 also adds one line to the generated hook page above eight cited lines, in three process pages. Two process pages still call the wiring step one-time, and so does the heading of `docs/UPDATE.md` § 3.6, which a third page cites; the same refresh corrects them together.

**Generated files, registers and copies**

| Surface | Cards | Rule |
|---|---|---|
| `core/rules/bypass-mode-readiness.md` | #9929, #9979 | Built from the pages under `core/rules/bypass-mode-readiness/`; edit those |
| Gate-coverage register in `gate-efficacy-standard.md` | #9931 | Check 86's row in the coverage table and its row in the flip-decision table move together |
| Mirror pairs, script allowlist, manifests | none | No member of any of them changes |
| Package hashes | #9791 | `ppm-agent`, built with `build-skill-packages.sh ppm-agent`, never by hand |

## Deviation Log

| # | Stage | What was decided or changed | Authority |
|---|---|---|---|
| DEV-1 | Readiness | Kept whole above the size band, with a ceiling of 55 effective. #9934, #9793, #9929 and #9791 each stay one card | Operator, 2026-12-28 |
| DEV-2 | 4 | #9934 gets a fifth criterion, for the install check. Its wiring suite gets no script-allowlist row and runs in CI only | Hub, comment 8158764876 on #9983 |
| DEV-3 | 5 | #9931: an install's answer stays on the install, one sentence of the gate-efficacy standard changes, up to six files, still one card | Operator, 2026-12-28, comment 8161796839 on #9985 |
| DEV-4 | 5 | #9929: the unchanged guard meets the limit once each count of organizations is measured with its own list. No early exit is built, no library is edited, and the card shrinks from L to M | Hub, comment 8164802638 on #9989 |
| DEV-5 | 5 | #9793 takes five additions that its card did not name one by one. They fall under its title and its proposed change; no criterion, file or point changed for them | Hub and the epic's coordinator, comment 8163879285 on #9986; named to the operator at Stage 9 |
| DEV-6 | 5 | #9791 grows from 8 files at most to 14, still L: the disposal tool and its suite, the wrapper, one skill template with its package | Hub, comment 8165659744 on #9990 |
| DEV-7 | 5 | Build order changed, and a push rule for the last three cards. The two new records and the lines on the older records land together, not at Stage 13 | Hub, Collective Review, comment 8165717186 on #9983 |
| DEV-8 | 6 | #9934: a control refused a command while the wiring tests were being written. The tests were written again from the accepted design, and the first version was not used. No criterion, file or point changed | Hub and the epic's coordinator, comment 8169639640 on #9998; named to the operator at Stage 9 |
| DEV-9 | 6 | From #9929 on, agents are launched past the usage threshold at which the quota check recommends waiting (quota-budget protocol, section 4.5). One writer at a time, and each finished part is committed at once. No check, brief or model changes | Operator, 2026-12-29, recorded on #10003 |
| DEV-10 | 6 | #9929: with one organization the limit is not met on the build machine, 1.37 to 1.47 against 1.25 by the clock in seven runs. Design decision D-1, no early exit, is open again, and risk R8 is back in force until the new design is reviewed. The limit does not move | Hub, comment 8224286932 on #9989; named to the operator at Stage 9 |
| DEV-11 | 5, 6 | #9929: D-1 is now option A3. The guard starts fewer programs on the same path as before and gets no early exit, so risk R8 does not apply to it. Part of the design evidence for an earlier option is not used, because of how it was obtained; A3 is designed and measured without it | Hub, comments 8225862340 and 8229811692 on #9989; named to the operator at Stage 9 |
| DEV-12 | 6 | #9929: the file row marked CONDITIONAL is not taken. The first two CI runs of the wave read 1.09 and 1.12 in CPU time on macOS with one organization, and the rule fixed in advance was 1.10 or less in both. CI goes on printing the cost and does not grade it. The speed change lands as one commit, with no failing run first, because the new arms are not run against the guard as it was | Hub, comment 8229811692 on #9989; named to the operator at Stage 9 |
| DEV-13 | 7 | The first test round of the four built cards led to repairs, all in the cards' own files. #9934: `9323dcbe7`, `aba73b24f`. #9931: `935624d85`, `d05f6b498`, `e8f99a58a`. #9791: `43fb6c990`, `9fc75eb64`. #9929: `28c1808b6`, `993e92232`, `843b6555a`. Three go beyond wording and tests: #9934's step counts a workspace as moved only when the disk shows that its folder is not there, stricter than the accepted design; #9791 stops at one more form of a field name, which the design asks for and the build had left out; and #9929 reads a very long text in another way, with the same decisions. A write of about 1 MB still takes about half a second on the build machine, which is accepted as a known limit and named to the operator at Stage 9. Findings that are only wording or a gap in a test wait for one pass after wave 7. No criterion, file or point changes | Hub, comments 8226024205 and 8233813800 on #10005, 8226024932 and 8234803168 on #10006, 8231860408, 8234427847 and 8234447641 on #10011, 8233300160, 8233413688 and 8235853320 on #10010 |
| DEV-14 | 5, 6 | Small changes while the last three cards were built. #9793: one new arm did not hand over the command it names, and `8571e6185` corrects it. #9979: the suite sets up its own surroundings for each call, in a commit of its own, `027d04598`, so that it gives the same result alone as in CI. The commit guard refused this card's main commit, because the new arms spelled out a made-up home folder. The arms now use the registered token, which is the remedy the guard's own message names, and both runs were made again. No criterion, file or point changes | Hub, comments 8237478856 on #10000, 8237577055 on #9988 and 8237749415 on #10002; the refusal is named to the operator at Stage 9 |
| DEV-15 | 7 | The one pass for wording and gaps in tests that DEV-13 names: `8999712b6` (#9791), `65f52bf9d` and `4d5e5d1ba` (#9931). `65f52bf9d` holds one sentence of ADR-256 and nothing else, so it can come out alone (R5) | Hub, comment 8234447641 on #10011; records 8238559971 on #10011 and 8238560715 on #10006 |
| DEV-16 | 7 | The first test round of the last three cards led to repairs, all in the cards' own files. #9979: `f058c3651`. #9793: `ea60a901f`, `a2da7a89a`, `54d7b8f75`, `dddd92c78`. #9794: `89c4842ba`, `fff982f78`. One finding was a Blocker: the scope guard could let a call that posts text leave early. It now does so only when the call's own words show that it posts none. A few calls that post nothing are judged because of that; none of them is a command that the platform's own pages teach. No criterion, file or point changes | Hub, comments 8238621852 on #10009, 8238839600 on #10007 and 8238840131 on #10008; named to the operator at Stage 9 |
| DEV-17 | 7 | The last test round, at `48a100b43`: six cards passed. For #9793 the finding of DEV-16 was not closed for every way of writing a command. The scope guard now lets a call that posts no text leave early only when the whole command is made of a short closed list of plain pieces, and when it counts exactly the calls that were judged harmless: `8062430ae`, `c45514b8b`, `895037bb0`, and `ff8e91d01` for the text of ADR-257 alone. More calls that post nothing are judged because of that. None of them is a command that the platform's own pages teach, and one arm now reads all of those. The same pass holds small corrections of text and missing arms: `bc5cc69cf` and `0de9797b3` (#9931), `d22384f01` (#9979), `6d0003a91` (#9934), `2990d24da` (#9794), `61dff3a1d` (#9791). This plan is corrected where the testers found a sentence that was not exact. No criterion, file or point changes | Hub, comments 8241952505 on #10007, 8241953007 on #10008, 8241953682 on #10006, 8241954084 on #10011, 8241954512 on #10009, 8241954941 on #10010 and 8241869951 on #10005; record 8244459332 on #10007; named to the operator at Stage 9 |
| DEV-18 | 7 | **#9793 leaves the release.** Its third test still ended with an open Blocker (comment 8245542714 on #10007), and no further repair was planned here. The operator was given the facts and chose "Take #9793 out". Everything that only this card brought is out of the branch again, ADR-257 with its line on ADR-091 included; its commits stay in the branch's history for a later release. #9794 stays: it keeps two corrections of the shared reader that its title reading needs (out again with DEV-20), its arms cover the forms that the guard admits on `main`, and it takes over the one line in `docs/module-apis.md`. Commits: `d71bd982d`, `b79caa850`, `5bf45f8a5`, `c3da95c70`. Reverted in the opposite order, after the three commits of DEV-20, these four give the earlier work back. #9794 is tested again by someone who built nothing of it. DEV-5, and what DEV-14, DEV-16 and DEV-17 say about #9793, no longer apply to what ships. 28 raw points, 32 effective | Operator, 2026-12-31; record 8245838468 on #10007 |
| DEV-19 | 8 | QA of five cards at `173120d02` found no criterion that isn't met, but for #9979's AC-1, which waits for the operator at Stage 9. It found short or missing sentences in the guides, and they are repaired in the cards' own files. #9934: `54ed5bfc4`, `f3698b8b8`. #9931: `572a8227f`. #9791, with two links for #9931: `c6937c2c6`, `86bbe3a73`. #9929: `18943f332`. #9979: `261e9398f`. No code of a guard, a check or a tool changes. One arm of the keying suite now holds the wider sentence of the queue template. The guide no longer says that a public post with a protected name is stopped: it says what is checked, and when. No criterion, file or point changes | Hub, decisions on #10012, #10013, #10016, #10017 and #10018 |
| DEV-20 | 7 | **#9794: the two corrections of the shared reader that DEV-18 kept are out again.** The fresh test found that one of them could cost the reading of a text that `main` reads. A repair was tried and compared with `main`, and it would still have judged a few unusual commands less strictly. The test after that found the same of the other correction. So both went, and the reader takes a command apart exactly as on `main`. How it does that is one piece of work for a later release. **CIAC-1 is narrowed with it,** from every form the guard admits to every form that § 2.2 names for it, because `gh` takes a flag and its text in more ways than the reader follows; § 2.2 and the headers of the reader and the guard say so. The same pass makes the notice about an unread payload name both fields it can hold, and gives each title form in the table a planted and a clean arm. What still differs from `main`, and each limit, is named to the operator at Stage 9. Commits: `92fae788e`, `c1daf48c4`, `e3c22c3e5`. #9794's own criteria, files and points don't change | The coordinator's decisions, 2026-12-31, not the operator's; comments 8246729216 and 8256038745 on #10008, 8247806631 and 8248700255 on #10001. The narrower CIAC-1 is put to the operator at Stage 9 |
| DEV-21 | 8, 9 | Words only, after QA of #9794 and the Stage 9 evidence. One sentence of § 2.2 no longer promises a full list of the forms that aren't read: `870818ea7`. In this plan, the line of the withdrawn CIAC-4 no longer counts as a declared criterion, the criteria are 18, the CI limits and times are the measured ones, and leftovers of #9793 and of an earlier design are gone. No code, arm or header changes, so Stage 7 doesn't run again for #9794; CI runs on the new head | Hub, decision 8257436077 on #10015, and the evidence on #10019 |
| DEV-22 | 9 | **The operator's GO, with conditions, and what it starts.** The operator accepted #9979's AC-1 as a limit, CIAC-1 as narrowed, and ADR-256, and confirmed #9794 as one card with five files. The page of the credential hook now says that its list is not complete: `1d8405ca2`. The rest is what this plan leaves for the last commits before the merge: the wiring step is no longer called one-time in three places (`cab4d039c`), the record's number stands where a placeholder did (`0f07b2676`), the queue template carries the next free version (`ccd0c8625`), and the catalog's citations are read again (`6e2586b03`). R15 had promised a card for the cost that CI prints and does not grade. That item is below the filing threshold, so no card is filed. No code, arm or criterion changes | Operator, 2026-12-31; decision record 8261692690 on #10019 |

## Change Description

### Outcome

The platform's guards now fit an install with one organization. The wiring step keeps the hooks the operator added to the same list. The path-leak guard reads posted titles as well as bodies. The credential hook refuses more credential files. The protection list also takes the names on Person records. The write guard stays under its cost limit and leaves a line when one of its settings names a folder that is not there. Check 86 no longer asks such an install for a decision when it has nothing to decide on.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #9934 | The wiring step takes out only what the platform put in. A hook the operator added stays, the preview names it, and the first backup survives a second run. The install check accepts such a hook | Built |
| #9931 | With one organization, Check 86 neither warns nor fails after its dates. The Stage 13 close gets a step for the review of what the organization controls found | Built |
| #9929 | One file write with one organization costs 0.91 times one resolver call on the build machine; it was 1.37 to 1.47, and the limit is 1.25. A workspace setting that names a folder that is not there leaves a line in the log, as a rule once a day | Built |
| #9791 | The names and aliases on Person records go on the protection list. The operator answers two kinds of name before the list is written: a one-word name, and a part of the operator's own name | Built |
| #9793 | Not in this release. Withdrawn by the operator's decision after testing, planned for a later release | Withdrawn |
| #9794 | The path-leak guard reads titles as well as bodies. Its log holds a digest and no longer the text it matched | Built |
| #9979 | The credential hook refuses more of the files that hold credentials, whatever the case of the letters. A template beside a name that is written out whole still opens | Built |

### Key decisions

- **Release class `novel`, one branch, one pull request, one writer at a time.** The operator kept the cards together above the usual size, and took #9793 out after testing.
- **Version bump minor.** The number binds when the version is claimed at Stage 12.
- **An install answers for itself (#9931, ADR-256).** What an install decides about Check 86 stays in a settings file on that install. Nothing about it goes to a public page. The operator accepted the record at Stage 9, in a question of its own; its status changes when the release closes.
- **The write guard does the same work with fewer programs (#9929).** It gets no early exit.
- **Two limits, accepted by the operator at Stage 9.** One form held for #9979 is covered in part (AC-1); the public record gives the count only. And the path-leak guard reads titles in the forms that § 2.2 of `core/standards/gh-api-convention.md` names, not in every form that `gh` takes (CIAC-1, DEV-20). Both pages say so.
- **Known limit of the write guard (#9929).** A very long write is checked slowly, about half a second for 1 MB on the build machine. Nothing grades it, and what it took before this release was not measured.

### Reversibility

**MODERATE, HIGH confidence.** One revert of the merge restores the code, and no data is migrated. What an operator ran after the merge has its own way back, and for the protection list a part of it is done by hand. § Rollback Strategy has each case.

### Downstream impact

- **Operator, after the merge:** refresh the installed hooks, and build the protection list again from its preview. Check 84 reads red until the list is built, if Person records change what the list must hold. Until then the old list stays in use.
- **Operator, only with a hook list at the user level:** preview the wiring step, read the names it says it keeps, then run it.
- **The skill `ppm-agent`** is deployed again, because one of its templates changed.
- **Path-leak guard:** it stays at `warn` as shipped, so a post goes through and leaves a row in the guard's own log. It reads titles now, so that log can get more rows. Rows from before the update keep their text. The scope guard is unchanged, and the reader that both load takes a command apart exactly as before, so the scope guard decides as before.
- **Check 86:** an install can now answer it in a settings file of its own, and the answer stays there (#9931).
- **Credential hook:** it has no `warn` setting. A few harmless files with a credential file's name are refused as well.
- **CI:** more arms run in the macOS hook harness. At `7e0a08938` its job took 36 minutes, `main` took 33 to 45 in the days before, and the limit is 110. On Linux the same tests took 27 minutes, and 42 at `b59cb347e`; `main` took 25 and 34, and the limit is 60. No limit changes.
- **#9930** waits for #9934 from this release.

### Cross-references

- Milestone: `guards-fit-a-single-organization` (milestone 472), epic #9279
- Designs: § Scope names the comments of each card
- Build records: the closing comments on #9998, #9999, #10003, #10004, #10000, #10001 and #10002
- Test records: #10005, #10006 and #10008 to #10011; #10007 is the withdrawn card's. QA records: #10012, #10013 and #10015 to #10018
- User-facing release notes: written at Stage 13 under `release/releases/notes/`

## Verification Evidence

What each card's new tests showed without its code and with it. The last test round and QA run at a later head; their records are on #10005 to #10018.

| Card | Without the code | With the code | Record |
|---|---|---|---|
| #9934 | CI at `a6b96b62d`: 58 of 133 wiring checks and 9 of 84 install checks fail | CI: 0 of 141 and 0 of 98 fail | #9998, #10005 |
| #9931 | Self-test arms OX-16 and OX-17 are new with the code | The self-test passes on Linux in CI | #9999, #10006 |
| #9929 | 1.37 to 1.47 resolver calls by the clock, limit 1.25 | 0.91 on the build machine; 912 of 912 arms pass in CI on macOS and Linux | #10003, #10010 |
| #9791 | Build machine: 13 of 132 generator checks, 2 of 44 disposal checks and 2 of 33 keying checks fail | None fails | #10004, #10011 |
| #9794 | Build machine, before the rework of DEV-18: 27 of 47 new hook runs fail | After it and after DEV-20: 134 of 134 on the build machine. Two of the arms of DEV-20 fail without its code. The scope guard's suite, which uses the same reader: 310 of 310 | #10001, #10008 |
| #9979 | Build machine: 63 of 150 hook runs fail | CI at `4d5e5d1ba`: 150 of 150 on macOS and Linux. At `48a100b43`, after the repairs of DEV-16: 162 of 162 on both. With one more arm (DEV-17): 163 of 163 on the build machine | #10002, #10009 |

## Deployment Execution Log

Filled at Stage 12.

## Issue References

References #9934, #9931, #9929, #9791, #9794, #9979. Withdrawn: #9793. Epic: #9279. Waits for this release: #9930.
