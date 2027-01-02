---
title: Release Plan — one-set-of-daily-operating-rules (the daily operating files state one rule each)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump class minor, v7.11 provisional; the operator renders the class at Stage 9, and the number binds only at the Stage 12 atomic claim)
milestone: one-set-of-daily-operating-rules
release_class: novel
reversibility: CHEAP / Confidence HIGH (one merge commit, text only, reverted as a unit)
---
# Release Plan: one-set-of-daily-operating-rules — the daily operating files state one rule each

This file is the approved Stage 4 plan (comment 8290280188 on #10036, approved in comment 8290315996) with the Stage 5 decisions (comments 8292908655 and 8292955846 on #10037) folded in. § Deviation Log lists what changed. The exact old and new text of every edit stays in the Stage 5 comments that § Scope names; the later comment wins.

Names used here: "the guide" is `core/governance/OPERATIONS.md`. "The charter template" is `core/CLAUDE.md.template`. "The checklist" is `core/standards/principal-standard-checklist.md`. "The cap" is the highest number of clarifying questions one output may ask. "The coordinator" is the `pmo-program-coordinator` skill.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor, provisional v7.11; shown to the operator at Stage 9 |
| **Date Created** | 2027-01-01 (Friday, UTC) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Plan approved, scope locked on 2027-01-01. Engineering starts with this file |
| **Branch** | `release/one-set-of-daily-operating-rules` |
| **PR** | one, opened as a draft after the last build wave |
| **Milestone** | `one-set-of-daily-operating-rules` (milestone 471, epic #9264) |

**Baseline pin:** `origin/main` = `7527a5051462f5a1291eb55506ed0790d5feb6b9`. Every line number and every "today" reading below was read there. Stage 9 re-checks divergence against this pin.

`domain_practice: { source: N/A — pipeline-internal release, date: 2027-01-01, domain: governance }`

## Summary

- **Scope.** One card, #9265: size XL, 16 points, 18 effective. 17 files, this plan and the built packages not counted.
- **What changes.** The guide, the charter template, the checklist, six skills and the eight files beside them state one rule for each of four things: who may write a tracker, how skills start each other, how many clarifying questions are allowed (5), and what class a stakeholder draft has.
- **Order.** Commit 0, the guide (applied by the operator), the ordinary files, the skills, the packages. One branch, one writer at a time, one pull request, one merge.
- **Operator steps left:** apply the guide's patch; Stage 9 GO; Stage 12 Execute, asked separately.
- **Ceiling.** Crossed at Stage 8: the operator added a sixteenth and then a seventeenth file, which makes the card XL (DEV-11, DEV-12). The list does not grow again.

### Release Outcome Statement

**AFTER** — The operating guide, the charter, the principal checklist and six operations skills state one rule for each of four things: tracker write approval, skill chaining, the question cap, and how stakeholder drafts are classed.

**BEFORE** — Those files contradict each other, so an agent gets conflicting instructions in a live session.

**Actor(s):** an agent running the daily meeting-to-tracker-to-message loop; the person who reviews its drafts.

**Success Indicator:** every acceptance criterion of #9265 is verified at Stage 8, including its fixture walkthrough on a fresh deploy.

## Scope

| Issue | Title | Size | Files | Design (sub-task: comments) | Decision | Stage 6 |
|---|---|---|---|---|---|---|
| #9265 | Reconcile PMO operating rules across OPERATIONS.md, CLAUDE.md, and ops skills | XL, 16 | 17 | #10037: 8290860631, 8290861817, 8290984986, 8291881815, 8292225618 | 8292908655, 8292955846 | #10039 |

**Independent design review:** #10038, comments 8291417159 and 8292148619. It ended with no blocker and no major point open.

### Dependency Graph

One card, so there is no edge inside the release.

| Position | Issue | Dependencies in the release | Edge type |
|---|---|---|---|
| 1 | #9265 | none, root | — |

No typed artifact relationships — one card, no native edge, and no file is created or superseded except the plan file.

**Outside the release, soft only:**

| Neighbour | Relation | What this release owes it |
|---|---|---|
| #7542 (open, `ppm-agent-findings-become-artifacts`) | Same field, same literal in its sixth criterion | Settle the class here; notice posted on #7542 on 2027-01-01 |
| #7541, #7543 (open, same milestone as #7542) | Edit the same skill file | Nothing; they start after this merge |
| #6410 (open, no milestone) | Needs at least one `chained=true` literal in the tracker skill | Keep the one at line 88 |
| #8546 (open, no milestone) | Edits the same guide, near line 1049 | Out of scope; do not touch those lines |
| #9674 (open, `sandboxed-runs-write-only-inside-the-sandbox`) | Sandboxed update and install runs | Not a prerequisite for the method chosen here |

### File Change Matrix

The operator chose all 15 files at Stage 5 and added the last two rows at Stage 8 (DEV-11, DEV-12). No row is conditional. The guide keeps its 1,311 lines, so no cited line in the process catalogue moves and the three catalogue rows of the Stage 4 plan are struck.

**Release record, not counted in the size**

```text
release/releases/plans/one-set-of-daily-operating-rules_RELEASE_PLAN.md  ADD
```

**#9265: 17 files**

```text
core/governance/OPERATIONS.md  EDIT
core/CLAUDE.md.template  EDIT
core/standards/principal-standard-checklist.md  EDIT
operations/skills/ppm-agent/SKILL.md  EDIT
operations/skills/tracker-manager/SKILL.md  EDIT
operations/skills/comms-writer/SKILL.md  EDIT
operations/skills/tracker-manager/references/tracker-schemas.md  EDIT
core/schemas/tracker-schemas.md  EDIT
core/standards/operational-artifacts.md  EDIT
core/standards/AUDIT_FRAMEWORK.md  EDIT
operations/skills/weekly-status-rollup/SKILL.md  EDIT
operations/skills/pmo-program-coordinator/SKILL.md  EDIT
operations/skills/pmo-program-coordinator/references/composition-and-reversibility.md  EDIT
core/schemas/agent-processing-contracts.md  EDIT
operations/skills/pmo-portfolio-manager/SKILL.md  EDIT
operations/skills/ppm-agent/references/push-to-resolve.md  EDIT
core/standards/output-format.md  EDIT
```

**Built from the six skills and from four more that carry `output-format.md`, not counted in the size**

```text
packages/ppm-agent.skill  EDIT
packages/ppm-agent.skill.sha256  EDIT
packages/tracker-manager.skill  EDIT
packages/tracker-manager.skill.sha256  EDIT
packages/comms-writer.skill  EDIT
packages/comms-writer.skill.sha256  EDIT
packages/weekly-status-rollup.skill  EDIT
packages/weekly-status-rollup.skill.sha256  EDIT
packages/pmo-program-coordinator.skill  EDIT
packages/pmo-program-coordinator.skill.sha256  EDIT
packages/pmo-portfolio-manager.skill  EDIT
packages/pmo-portfolio-manager.skill.sha256  EDIT
packages/change-management.skill  EDIT
packages/change-management.skill.sha256  EDIT
packages/delivery-engine.skill  EDIT
packages/delivery-engine.skill.sha256  EDIT
packages/pmo-process-designer.skill  EDIT
packages/pmo-process-designer.skill.sha256  EDIT
packages/pmo-technical-analyst.skill  EDIT
packages/pmo-technical-analyst.skill.sha256  EDIT
```

| File | Edits | What changes |
|---|---|---|
| `core/governance/OPERATIONS.md` | 12 | the home of all four rules; twelve approved edits, each inside its line |
| `core/CLAUDE.md.template` | 2 | the sentences on new files and folders stop holding back tracker updates |
| `core/standards/principal-standard-checklist.md` | 5 | the pass, fail and pattern lines use the cap of 5 |
| `operations/skills/ppm-agent/SKILL.md` | 6 | write scope, chaining, action items and the draft class |
| `operations/skills/tracker-manager/SKILL.md` | 13 | approval wording is limited to Document Tier 1 changes |
| `operations/skills/comms-writer/SKILL.md` | 4 | a chained stakeholder draft is Document Tier 1 |
| `operations/skills/tracker-manager/references/tracker-schemas.md` | 4 | auto-write, then confirm |
| `core/schemas/tracker-schemas.md` | 4 | the same change as its twin in the tracker skill |
| `core/standards/operational-artifacts.md` | 2 | the folder rules stop holding back tracker updates |
| `core/standards/AUDIT_FRAMEWORK.md` | 1 | the audit prompt checks for the rule in force |
| `operations/skills/weekly-status-rollup/SKILL.md` | 1 | an overdue decision no longer holds back a tracker update |
| `operations/skills/pmo-program-coordinator/SKILL.md` | 14 | only Document Tier 1 changes go to the operator for approval |
| `operations/skills/pmo-program-coordinator/references/composition-and-reversibility.md` | 4 | the same rule, and true reasons for what is cheap to undo |
| `core/schemas/agent-processing-contracts.md` | 2 | the tracker skill's role follows the rule in force |
| `operations/skills/pmo-portfolio-manager/SKILL.md` | 1 | one comparison stops calling tracker writes approval-gated |

75 edits in all. Each of the six `SKILL.md` files also gets its `version:` line raised to the number this release claims.

#### Read-only inputs

```text
core/standards/agent-handoff-framework.md  READ
core/standards/regression-checks.md  READ
core/disciplines/evals/behavioral-regression/evals.json  READ
core/specs/autonomy-tiers.md  READ
core/deploy/deploy.sh  READ
core/deploy/compose.py  READ
```

#### Release-wide explicit non-scope

```text
operations/OPERATIONS.md  NOT EDITED
release/governance/RELEASE_PROTOCOL.md  NOT EDITED
core/process-catalog/definitions/controls-register.tsv  NOT EDITED
```

### File Contention Map

**Inside the release: none — one card.** No two issues share a file.

**Across open milestones.** Read from the "Affected Files" section of each open card that is in a milestone: 224 open items, 199 with such a section, 25 without (planning sub-tasks and older cards). None of these milestones has a branch or a pull request.

| File | Open cards that also list it |
|---|---|
| The guide | #3309, #5849, #6846, #6847, #7255, #7508, #7542 |
| The charter template | #42, #5466, #5848, #6624, #6846, #6847, #7185, #7256, #7508 |
| `ppm-agent` | #7541, #7542, #7543 |
| `comms-writer` | #7256 |
| `tracker-manager`, the checklist | none |
| `core/schemas/tracker-schemas.md` | #5843, #5848, #5849, #7543 |
| the tracker skill's schema copy | #5849, #7543 |

The charter-template key matches any path ending in `CLAUDE.md.template`, so a card that lists the `operations/` copy is counted too. The list is therefore an upper bound.

**Merge order.** This release merges before the cards above. It changes single sentences, and the others build on the rules it settles. No card above is blocked by it.

Seven matrix files are not in this map, because they were added at Stage 5: `core/standards/operational-artifacts.md`, `core/standards/AUDIT_FRAMEWORK.md`, `operations/skills/weekly-status-rollup/SKILL.md`, `operations/skills/pmo-program-coordinator/SKILL.md`, `operations/skills/pmo-program-coordinator/references/composition-and-reversibility.md`, `core/schemas/agent-processing-contracts.md`, `operations/skills/pmo-portfolio-manager/SKILL.md`. They are checked against open pull requests at Commit 0 and again at Stage 9.

## Implementation Sequence

Everything lands on one branch, in this order.

| Wave | Who | What | Done when |
|---|---|---|---|
| C0 | Engineering | Commit 0: this file | `release/tools/claim-version.sh --verify-stamp one-set-of-daily-operating-rules` exits 0 |
| W1 | Operator, from the hub's patch | The guide, all twelve edits in one patch. The hub reads the result back and commits it as applied by the operator | The file equals the approved text, byte for byte |
| W2 | Engineering | The charter template, the checklist, the two schema files under `core/schemas/`, the two other standards | The checks for those files read as expected |
| W3 | Engineering, in a `pmo-skill-editor` Mode A session | Six skill files and two reference files, with the `version:` lines | Mode B ran on all six, and the editor's trailer is in the commit |
| W4 | Engineering | `bash core/deploy/tools/build-skill-packages.sh ppm-agent tracker-manager comms-writer weekly-status-rollup pmo-program-coordinator pmo-portfolio-manager change-management delivery-engine pmo-process-designer pmo-technical-analyst` | Ten packages and ten digests changed, and nothing else under `packages/` |
| W5 | Engineering | Release-wide checks, then the draft pull request | Every row of § Verification Plan has a result |

**Why this order.** The guide is the one home for each rule, so its wording comes first. The packages come last, because each holds a copy of its skill's files. `core/standards/operational-artifacts.md` ships inside two of them.

**The guide's patch.** The hub tests it with `git apply --check` on the branch head and names that head. If the branch moves, the hub tests again before the operator applies it.

### Agent-Editability Read

**Derivation** — controls read at commit `7527a5051`:
- Tier-0 floor: `core/hooks/block-autonomy-ceiling.sh` — every `case` block whose arms invoke `always_block "BLOCK-AUTONOMY-001"`: `2` block(s) observed; each block's arms quoted verbatim below, one per line.
- Sanctioned-session gate: `core/hooks/block-skill-direct-edit.sh` — `SKILL_SCOPE_RE` = `'(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$'`; arming key = `^skill_discipline_migrated_v10_2:[[:space:]]*true[[:space:]]*$`; exemption list — `undetermined` (a deployed file, not read: this stage's rules keep the planner out of that tree).

Block 1:

```text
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

Block 2:

```text
*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md
```

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|------|----------------|----------|--------------|-----------|-----------|----------------|
| #9265 | `core/governance/OPERATIONS.md` | yes | no | tier-0-floored | tier-0-floored | operator-executed |
| #9265 | `core/CLAUDE.md.template` | no | no | unconstrained | tier-0-floored | ordinary Engineering spoke |
| #9265 | `core/standards/principal-standard-checklist.md` | no | no | unconstrained | tier-0-floored | ordinary Engineering spoke |
| #9265 | `operations/skills/ppm-agent/SKILL.md` | no | yes | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `operations/skills/tracker-manager/SKILL.md` | no | yes | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `operations/skills/comms-writer/SKILL.md` | no | yes | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `packages/ppm-agent.skill`, `packages/ppm-agent.skill.sha256` | no | no | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `packages/tracker-manager.skill`, `packages/tracker-manager.skill.sha256` | no | no | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `packages/comms-writer.skill`, `packages/comms-writer.skill.sha256` | no | no | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `operations/skills/tracker-manager/references/tracker-schemas.md` | no | yes | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `core/schemas/tracker-schemas.md` | no | no | unconstrained | tier-0-floored | ordinary Engineering spoke |
| #9265 | `core/standards/AUDIT_FRAMEWORK.md` | no | no | unconstrained | tier-0-floored | ordinary Engineering spoke |
| #9265 | `core/standards/operational-artifacts.md` | no | no | unconstrained | tier-0-floored | ordinary Engineering spoke |
| #9265 | `operations/skills/weekly-status-rollup/SKILL.md` | no | yes | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `operations/skills/pmo-program-coordinator/SKILL.md` | no | yes | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `operations/skills/pmo-program-coordinator/references/composition-and-reversibility.md` | no | yes | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `operations/skills/pmo-portfolio-manager/SKILL.md` | no | yes | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `core/schemas/agent-processing-contracts.md` | no | no | unconstrained | tier-0-floored | ordinary Engineering spoke |
| #9265 | `packages/weekly-status-rollup.skill`, `packages/weekly-status-rollup.skill.sha256` | no | no | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `packages/pmo-program-coordinator.skill`, `packages/pmo-program-coordinator.skill.sha256` | no | no | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |
| #9265 | `packages/pmo-portfolio-manager.skill`, `packages/pmo-portfolio-manager.skill.sha256` | no | no | sanctioned-session-required | tier-0-floored | sanctioned-session: `pmo-skill-editor Mode A` |

- `core/CLAUDE.md.template` and `CLAUDE.md` are two different files, and each is classified on its own. An `unconstrained` row is not an ungoverned one: the template changes only under this card, this plan and the pull request.
- For the skill rows, the scope and the arming key were read and both hold. The exemption list is `undetermined`, which the procedure resolves to sanctioned-session-required. Each package row carries the class of the skill file it is built from; the repository's tool builds it in W4.
- The card's class is set by one file out of seventeen. The other sixteen don't wait for the operator's hand.

## Risk Register

| # | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| 1 | The draft is classed Document Tier 1 and the chain stops producing drafts | Medium | High | The rule names two acts: the chain may write the draft, and only the operator's approval sends it. The walkthrough checks that a draft is staged | Stage 7 |
| 2 | A Document Tier 1 change is written without approval, because the same files now say "write, then confirm" | Low | High | Every changed sentence names its tier. The transcript holds a risk for the RAID Log, so the walkthrough tests it | Stage 7, Stage 8 |
| 3 | An action item is logged that the operator wanted to see first | Medium | Medium | Only a complete tag that rule C7 allows, and it is confirmed right after. The operator chose this on 2027-01-01; the release text says so | Operator |
| 4 | The guide's patch goes stale between the test and the operator's hand | Medium | Low | Test against a named head; test again if it moved | Hub |
| 5 | Another release claims v7.11 first. The six `version:` lines then carry a wrong number | High: two other releases are being built | Low | Restamp the six lines and rebuild the six packages before the claim; both are mechanical | Stage 12 |
| 6 | The walkthrough writes outside its sandbox, or reads the installed skills instead of the built ones | Low | High | The containment table; the tester reads by full path and never calls a skill by name; a before-and-after comparison; stop on any difference | Stage 7 |
| 7 | A file that states the old rule in quite different words was missed | Medium | Low | The sweep's limit is stated in the design. A hit becomes a follow-up, or a sixteenth file by the operator's answer | Stage 8 |
| 8 | Loosening the checklist is read as lowering the bar | Medium | Medium | The test that no question is one the agent should have settled stays; the release note says so | Stage 13 |
| 9 | The settled draft class collides with what #7542 wants to reshape | Low | Medium | A value changes, no field is added; notice posted on #7542 | Hub |

**Rollback complexity:** low. One merge commit, text only, no data.

## Delivery Strategy

| Aspect | Decision |
|---|---|
| Implementation approach | Sequential, waves C0 to W5 |
| Branch | `release/one-set-of-daily-operating-rules`, from `origin/main` |
| Commit strategy | One commit per wave. Work items are written as a trailing `(#N)` |
| Review approach | One pull request for the release |
| Merge strategy | `merge`: one merge commit. Never with a red check |
| Rollback | Revert the merge commit as one unit, then redeploy the ten skills |
| Deployment mechanism | Merge, then the skill copy step for ten skills, then the charter is rendered again on the next update |
| Publication hold | no |
| Concurrency | P0, fully serial |

**Skills.** All six carry the migrated marker and go through `pmo-skill-editor` Mode A, with Mode B after the edits. Each skill commit carries the editor's audit trailer. By `core/standards/version-field-semantics.md` § Bump Rules, a change to process steps or to the output contract moves the `version:` field, so each moves to the number this release claims. The provisional number is written first, and the lines are restamped if the number changes.

**Packages.** One run of `core/deploy/tools/build-skill-packages.sh` for the six skills, after the last edit, and for the four more that carry `output-format.md`. Those four keep their `version:` lines, because their own `SKILL.md` files do not change. `core/schemas/agent-processing-contracts.md` ships in no package.

**The rendered charter.** The card says changing the template means rendering `CLAUDE.md` again through `core/deploy/compose.py`. That is an install-side step, and no rendered charter is tracked in this repository. Nothing extra goes in the matrix.

**Process catalogue.** Read with the repository's own impact query.

| What points here | Where | Effect |
|---|---|---|
| Five line citations into the guide | `resolve-routine-binding` (776), `run-platform-health-audit` (726), `run-scheduled-audit` (726, 734, 755) | Move only if the guide's line count changes above them |
| Pages that depict the guide | `observe-platform`, `run-platform-health-audit` | Their "last verified" mark is already behind; that is not a failing check |
| Pages that depict or cite the template | `route-scan-verdicts`, `run-check-suite`, `select-deploy-targets` | By section or file, not by line; no change |
| 49 register rows with the template as source (C-265 to C-313) | `definitions/controls-register.tsv` | At cap 5 none changes. C-278 and C-304 already state the rule this release settles on |
| `core/standards/operational-artifacts.md` | `definitions/definitions-pack.md` | By file, not by line; no change |
| The other twelve files | none, read by name over the catalogue's 74 files | none |

Tool: `core/deploy/tools/build-process-catalog.py`, with `anchors resolve --write` for moved citations and `build` for the index, graph and views. Stage 12 Phase A.5.8 runs the checks and makes the repair in the release pull request. Baseline today: 487 citations, 0 moved; generated output 0 differing; page validation 0 errors, 7 warnings.

## Stage Applicability Matrix

**Stage 5 activation**

| Issue | T1 new file | T2 skill logic | T3 structural choice | T4 several approaches | T5 three or more governance files | T6 unclear reach | Verdict | Rationale |
|---|---|---|---|---|---|---|---|---|
| #9265 | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | **ACTIVATE** | T2: skill files change a stated rule. T3: the class of a field others read. T4: three cap numbers and several file scopes. T6: the further files were not in the card. T5: two such files, under the threshold of three |

T3 carries two riders into the design: name the seam it extends (the existing C4 tier gate and the existing `cascade_scope` list), and review the structure it keeps.

| Stage | #9265 | Note |
|---|---|---|
| 5 Solutioning | applies | Done on 2027-01-01, with an independent review |
| Collective Review | does not apply | It needs two or more designed issues. The operator answered three questions at the end of Stage 5 |
| 6 Engineering | applies | One sub-task, serial |
| 7 Dev Testing | applies | Includes AC5's walkthrough |
| 8 QA | applies | Reads the rules side by side in all changed files |
| 9 Plan Review | applies | Operator GO |
| 10, 11 | compressed | Git-native release |
| 12 Execute | applies | Operator GO, asked separately; includes the catalogue check |
| 13 Close | applies | Mark #9265 as closed at Stage 13; leave #9264 open |

## Verification Plan

### Per-Issue Verification

Cap 5. The command rows are built from the design's check table (comments 8291881815 and 8292225618 on #10037). Each was run on the baseline and on a copy with all 75 edits; "expected" and "at `7527a5051`" are those two readings. A row marked "guard" or "control" passes before and after: it must not go red, and proves nothing alone. Line numbers are the baseline's and move by a few lines. The rows that carry a second reading, at `619ed6bd5`, were added after the first round of testing: each was red at the baseline or at that commit, and passes with the corrections. A third reading, at `0d65c0b51`, belongs to the rows that the second round added or changed, one at `4f47f1ab7` to the rows for the sixteenth file, and one at `758801575` to the rows of the last round.

| Issue | AC | Verification Method | Expected Result | At `7527a5051` | Role |
|---|---|---|---|---|---|
| #9265 | AC-1a | `grep -c -F -e 'Projects/_governance/' core/governance/OPERATIONS.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-1b | `grep -c -F -e 'projects/_config/' core/governance/OPERATIONS.md` at least 6 | at least 6 | 6 | control |
| #9265 | AC-1c | `grep -c -F -e 'on Document Tier 2 approval' -e 'Document Tier 2 approval gate' -e 'On approval, all Document Tier 2' -e 'Updated via approval process' -e 'No file is modified without prior user approval' core/governance/OPERATIONS.md` expect 0 | 0 | 5 | red today |
| #9265 | AC-1d | `grep -c -F -e 'All file changes follow: plan' core/governance/OPERATIONS.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-1e | `grep -c -F -e 'Document Tier 2' core/governance/OPERATIONS.md` at least 24 | at least 24 | 25 | control |
| #9265 | AC-1f | `grep -c -F -e 'own row above says otherwise' -e 'Any other file keeps its own approval rule' core/governance/OPERATIONS.md` at least 2 | at least 2 | 0 | red today |
| #9265 | AC-1g | `grep -c -F -e 'Tracker updates still require approval' core/CLAUDE.md.template` expect 0 | 0 | 1 | red today |
| #9265 | AC-1h | `grep -c -F -e 'Operational tracker updates follow Document Tier 2' -e 'except updates to operational trackers' core/CLAUDE.md.template` at least 2 | at least 2 | 0 | red today |
| #9265 | AC-1i | `grep -c -F -e 'change summary for user approval before writing' -e 'change summary to the user for approval' -e '**Execute** approved changes' -e 'Present the consolidated change summary to the user. The user can:' -e 'Execute Approved Changes' -e 'For each approved change' -e 'by the transcript content still require approval' -e 'change summary presented for user approval' -e 'consolidated change summary proposed to the user' -e 'approved Tier 2 writes' -e 'change summary presented for approval' -e 'ready-to-approve change package' -e 'approve cycle' operations/skills/tracker-manager/SKILL.md` expect 0 | 0 | 13 | red today |
| #9265 | AC-1j | `grep -c -F -e 'the changes in the summary that need approval, proposed' -e 'each change in the summary that needs approval' operations/skills/tracker-manager/SKILL.md` at least 2 | at least 2 | 0 | red today |
| #9265 | AC-1k | `grep -c -F -e 'auto-write' operations/skills/tracker-manager/SKILL.md` at least 20 | at least 20 | 18 | red today |
| #9265 | AC-1l | `grep -c -F -e 'to produce a consolidated change summary' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-1m | `grep -c -F -e 'raised as follow-up tags' core/governance/OPERATIONS.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-1n | `grep -c -F -e 'raised as follow-up tags' operations/skills/ppm-agent/SKILL.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-1o | `grep -c -F -e 'unless an allowed chain (C7) takes the tag' core/governance/OPERATIONS.md` at least 4 | at least 4 | 0 | red today |
| #9265 | AC-1p | `grep -c -F -e 'unless an allowed chain (C7) takes the tag' operations/skills/ppm-agent/SKILL.md` at least 2 | at least 2 | 0 | red today |
| #9265 | AC-1q | `grep -c -F -e 'auto-logged' core/governance/OPERATIONS.md` at least 4 | at least 4 | 4 | control |
| #9265 | AC-1r | `grep -c -F -e 'auto-logged' operations/skills/ppm-agent/SKILL.md` at least 2 | at least 2 | 2 | control |
| #9265 | AC-2a | `grep -c -F -e 'Skills do not call each other directly' core/governance/OPERATIONS.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-2b | `grep -c -F -e 'invokes another automatically only under rules C1–C7' core/governance/OPERATIONS.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-2c | `grep -c -F -e 'PPM Agent **never** writes into' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-2d | `grep -c -F -e 'PPM Agent **never** writes the rollup or' operations/skills/ppm-agent/SKILL.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-2e | `grep -c -F -e 'Tags are informational' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-3a | `grep -c -F -e '>2' -e 'more than 2' -e '0–2 clarifying questions' core/standards/principal-standard-checklist.md` expect 0 | 0 | 5 | red today |
| #9265 | AC-3b | `grep -c -F -e 'Max 5 clarifying questions' core/governance/OPERATIONS.md` at least 1 | at least 1 | 1 | guard |
| #9265 | AC-3c | `grep -c -F -e 'Max 5 clarifying questions' core/CLAUDE.md.template` at least 1 | at least 1 | 1 | guard |
| #9265 | AC-3d | `grep -c -F -e 'Max 5 clarifying questions' operations/skills/ppm-agent/SKILL.md` at least 1 | at least 1 | 1 | guard |
| #9265 | AC-3e | `grep -c -F -e 'Max 5 clarifying questions' operations/skills/tracker-manager/SKILL.md` at least 1 | at least 1 | 1 | guard |
| #9265 | AC-3f | `grep -c -F -e 'Max 5 clarifying questions' operations/skills/comms-writer/SKILL.md` at least 1 | at least 1 | 1 | guard |
| #9265 | AC-3g | `grep -c -F -e '>5' -e 'more than 5' -e '0–5 clarifying questions' core/standards/principal-standard-checklist.md` at least 5 | at least 5 | 0 | red today |
| #9265 | AC-3h | `grep -c -F -e 'about things the agent should resolve' core/standards/principal-standard-checklist.md` at least 1 | at least 1 | 1 | guard |
| #9265 | AC-3i | `grep -c -F -e 'none about something the agent should resolve' core/standards/principal-standard-checklist.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-4a | `grep -c -F -e 'Tier 2 draft' -e 'Tier 2 (draft)' operations/skills/comms-writer/SKILL.md` expect 0 | 0 | 3 | red today |
| #9265 | AC-4b | `grep -c -F -e 'cascade_scope' operations/skills/comms-writer/SKILL.md` at least 5 | at least 5 | 5 | control |
| #9265 | AC-4c | `grep -c -F -e 'Document Tier 1 draft' operations/skills/comms-writer/SKILL.md` at least 3 | at least 3 | 0 | red today |
| #9265 | AC-4d | `grep -c -F -e '"tier-2-draft"' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-4e | `grep -c -F -e '"tier-1-draft"' operations/skills/ppm-agent/SKILL.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-4f | `grep -c -F -e 'Document Tier 2 draft' core/governance/OPERATIONS.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-4g | `grep -c -F -e 'the user approves before it is sent' core/governance/OPERATIONS.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-1s | `grep -c -F -e 'auto-update with approval' -e 'but entries auto-added' operations/skills/tracker-manager/references/tracker-schemas.md` expect 0 | 0 | 4 | red today |
| #9265 | AC-1t | `grep -c -F -e 'auto-update with approval' -e 'but entries auto-added' core/schemas/tracker-schemas.md` expect 0 | 0 | 4 | red today |
| #9265 | AC-1u | `grep -c -F -e 'auto-write, then confirm)' operations/skills/tracker-manager/references/tracker-schemas.md` at least 4 | at least 4 | 0 | red today |
| #9265 | AC-1v | `grep -c -F -e 'auto-write, then confirm)' core/schemas/tracker-schemas.md` at least 4 | at least 4 | 0 | red today |
| #9265 | AC-1w | `grep -c -F -e 'tracker updates need approval' -e 'All other folders require user approval.' core/standards/operational-artifacts.md` expect 0 | 0 | 2 | red today |
| #9265 | AC-1x | `grep -c -F -e 'Tier 2 = propose + approve' core/standards/AUDIT_FRAMEWORK.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-1y | `grep -c -F -e 'mutates the tracker without approval' operations/skills/weekly-status-rollup/SKILL.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-1z | `grep -c -F -e 'is an ordinary Document Tier 2 write' operations/skills/weekly-status-rollup/SKILL.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-1aa | `grep -c -F -e 'change summary for operator approval' -e 'validate and (on approval) execute' -e 'blocks for approval, and the residual' -e 'approval-ready set' -e 'respect the approval gate)' -e 'route it for operator approval' -e 'the approval-gated batch' -e 'are **approval-gated**' -e 'the writes are approval-gated' -e 'writes on approval' -e 'consolidated-change-summary approval gate' -e 'validate-consolidate-approve' -e 'secondary-effect recommendation' -e 'predominantly low-reversibility' operations/skills/pmo-program-coordinator/SKILL.md` expect 0 | 0 | 13 | red today |
| #9265 | AC-1bb | `grep -c -F -e 'can be corrected by another' -e 'a Document Tier 2 update without waiting' operations/skills/pmo-program-coordinator/SKILL.md` at least 3 | at least 3 | 0 | red today |
| #9265 | AC-1cc | `grep -c -F -e 'Tier-1 targets' operations/skills/pmo-program-coordinator/SKILL.md` at least 2 | at least 2 | 2 | control |
| #9265 | AC-1dd | `grep -c -F -e 'change summary for operator approval' -e 'proceed to the approval gate' -e 'the trackers are approval-gated' -e 'writes are approval-gated' operations/skills/pmo-program-coordinator/references/composition-and-reversibility.md` expect 0 | 0 | 4 | red today |
| #9265 | AC-1ee | `grep -c -F -e 'can be corrected by another' operations/skills/pmo-program-coordinator/references/composition-and-reversibility.md` at least 2 | at least 2 | 0 | red today |
| #9265 | AC-1ff | `grep -c -F -e 'presents to user for approval, executes updates' -e 'After each approved TRACKER_UPDATE' core/schemas/agent-processing-contracts.md` expect 0 | 0 | 2 | red today |
| #9265 | AC-1gg | `grep -c -F -e 'presents Document Tier 1 updates to the user for approval before writing' core/schemas/agent-processing-contracts.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-1hh | `grep -c -F -e 'approval-gated tracker writes' operations/skills/pmo-portfolio-manager/SKILL.md` expect 0 | 0 | 1 | red today |
| #9265 | AC-1ii | `grep -c -F -e 'harder to undo than an operational tracker write' operations/skills/pmo-portfolio-manager/SKILL.md` at least 1 | at least 1 | 0 | red today |
| #9265 | AC-1jj | `grep -c -F -e 'All other folders require user approval.' core/CLAUDE.md.template` expect 0 | 0 | 1; 0 at `619ed6bd5` | red today |
| #9265 | AC-1kk | `grep -c -F -e 'NOT auto-logged)** ' -e "never auto-logged** on the operator's behalf." -e 'NEVER auto-logged** (the Action-Triage stage)' -e 'are never auto-logged.**' core/governance/OPERATIONS.md` expect 0 | 0 | 4; 0 at `619ed6bd5` | red today |
| #9265 | AC-1ll | `grep -c -F -e 'NEVER auto-logged** (the Action-Triage stage)' -e 'action items surface for triage and are never' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 2; 0 at `619ed6bd5` | red today |
| #9265 | AC-1mm | `grep -c -F -e 'Only Document Tier 1 changes' operations/skills/tracker-manager/SKILL.md` expect 0 | 0 | 0; 1 at `619ed6bd5`; 1 at `0d65c0b51` | red at `619ed6bd5` |
| #9265 | AC-1nn | `grep -c -F -e 'The Lifecycle-State Precondition of Step 5 still applies to every write' operations/skills/tracker-manager/SKILL.md` at least 1 | at least 1 | 0; 0 at `619ed6bd5`; 0 at `0d65c0b51` | red today |
| #9265 | AC-1oo | `grep -c -F -e 'the current Step 3' -e 'the current Step 4' operations/skills/tracker-manager/SKILL.md` expect 0 | 0 | 2; 2 at `619ed6bd5` | red today |
| #9265 | AC-1pp | `grep -c -F -e 'C4 Tier-2 gate satisfied) ' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 1; 1 at `619ed6bd5` | red today |
| #9265 | AC-1qq | `grep -c -F -e 'RAID Log or another Document Tier 1 target:' operations/skills/ppm-agent/SKILL.md` at least 1 | at least 1 | 0; 0 at `619ed6bd5` | red today |
| #9265 | AC-1rr | `grep -c -F -e 'in the tracker itself where a closing state' operations/skills/pmo-program-coordinator/SKILL.md` at least 1 | at least 1 | 0; 0 at `619ed6bd5` | red today |
| #9265 | AC-1ss | `grep -c -F -e 'in the tracker itself where a closing state' operations/skills/pmo-program-coordinator/references/composition-and-reversibility.md` at least 2 | at least 2 | 0; 0 at `619ed6bd5` | red today |
| #9265 | AC-1tt | `grep -c -F -e 'PORTFOLIO.md, SESSION_STATE.md, RELEASE_PROTOCOL.md)' core/CLAUDE.md.template` expect 0 | 0 | 1; 1 at `619ed6bd5` | red today |
| #9265 | AC-1uu | `grep -c -F -e 'A block added for the first time is confirmed.' operations/skills/tracker-manager/SKILL.md` at least 1 | at least 1 | 0; 0 at `619ed6bd5` | red today |
| #9265 | AC-1vv | `grep -c -F -e 'corrected by another update; a Document Tier 1' operations/skills/pmo-program-coordinator/SKILL.md` expect 0 | 0 | 0; 1 at `619ed6bd5`; 0 at `0d65c0b51` | red at `619ed6bd5` |
| #9265 | AC-1ww | `grep -c -F -e 'corrected by another update; a Document Tier 1' -e 'corrected by another update, a Document Tier 1' operations/skills/pmo-program-coordinator/references/composition-and-reversibility.md` expect 0 | 0 | 0; 2 at `619ed6bd5`; 0 at `0d65c0b51` | red at `619ed6bd5` |
| #9265 | AC-1xx | `grep -c -F -e 'updating the RAID log' -e 'Logs to RAID' operations/skills/ppm-agent/references/push-to-resolve.md` expect 0 | 0 | 2; 2 at `4f47f1ab7` | red today |
| #9265 | AC-1yy | `grep -c -F -e 'such as a RAID Log entry, write it out in full and put it forward' -e 'Writes out the full RAID entry and puts it forward for approval' operations/skills/ppm-agent/references/push-to-resolve.md` at least 2 | at least 2 | 0; 0 at `4f47f1ab7` | red today |
| #9265 | AC-1zz | `grep -c -F -e "Read the active project's operational trackers" -e 'all four operational trackers' -e 'four mandatory operational-tracker reads' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 3; 3 at `4f47f1ab7` | red today |
| #9265 | AC-1aaa | `grep -c -F -e 'Level 1 means that it is written out in full and put forward' operations/skills/ppm-agent/references/push-to-resolve.md` at least 1 | at least 1 | 0; 0 at `758801575` | red today |
| #9265 | AC-1bbb | `grep -c -F -e 'changes to operational trackers, output structured' -e 'across all operational trackers loaded' -e 'against ALL operational trackers already' -e 'operational trackers internally inconsistent' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 4; 4 at `758801575` | red today |
| #9265 | AC-1ccc | `grep -c -F -e 'Section 8.6 Impact Matrix rows for Document Tier 2 trackers' -e 'Section 8.6 Impact Matrix rows and Section 5 decisions' operations/skills/ppm-agent/SKILL.md` at least 2 | at least 2 | 0; 0 at `758801575` | red today |
| #9265 | AC-1ddd | `grep -c -F -e 'Outside the staging area, a write to a Document Tier 1 or Tier 4 file is presented and approved before step 1' core/standards/output-format.md` at least 1 | at least 1 | 0; 0 at `758801575` | red today |
| #9265 | AC-2f | `grep -c -F -e 'One route is exempt: any skill may start' core/governance/OPERATIONS.md` at least 1 | at least 1 | 0; 0 at `619ed6bd5` | red today |
| #9265 | AC-2g | `grep -c -F -e 'the exempt improvement route above is the one exception' -e 'or to log a platform improvement (§ Continuous Improvement Protocol); otherwise' core/governance/OPERATIONS.md` at least 2 | at least 2 | 0; 0 at `619ed6bd5` | red today |
| #9265 | AC-2h | `grep -c -E 'handoff tags for the operator\)\.$' core/governance/OPERATIONS.md` expect 0 | 0 | 1; 1 at `619ed6bd5`; 0 at `0d65c0b51` | red today |
| #9265 | AC-2i | `grep -c -F -e 'participate in auto-cascade. Adding a new target' -e '(§ Skill Chaining Protocol); otherwise' core/governance/OPERATIONS.md` expect 0 | 0 | 1; 2 at `619ed6bd5`; 0 at `0d65c0b51` | red today |
| #9265 | AC-2j | `grep -c -F -e 'Decision → comms entry' -e 'the superseding event emits a Communications Tracker' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 2; 2 at `4f47f1ab7` | red today |
| #9265 | AC-2k | `grep -c -F -e 'from which comms-writer drafts a message about the reversal' operations/skills/ppm-agent/SKILL.md` at least 1 | at least 1 | 0; 0 at `4f47f1ab7` | red today |
| #9265 | AC-2l | `grep -c -F -e 'PPM Agent surfaces it as a Section-8.6 SECONDARY row' operations/skills/ppm-agent/SKILL.md` expect 0 | 0 | 1; 1 at `758801575` | red today |
| #9265 | AC-2m | `grep -c -F -e 'PPM Agent lists the tag in the Section 10 handoff manifest' operations/skills/ppm-agent/SKILL.md` at least 1 | at least 1 | 0; 0 at `758801575` | red today |
| #9265 | AC-3j | `grep -c -F -e 'the user is asked to resolve ambiguity' core/standards/principal-standard-checklist.md` expect 0 | 0 | 2; 2 at `619ed6bd5` | red today |
| #9265 | AC-3k | `grep -c -F -e 'asked to settle something the agent should resolve' core/standards/principal-standard-checklist.md` at least 2 | at least 2 | 0; 0 at `619ed6bd5` | red today |
| #9265 | AC-1 | `grep -c -F 'Document Tier 2' core/governance/OPERATIONS.md` at least 1 [READER-GRADED — guide 46, 230, 382, 1019, 1062 to 1064, 1117 to 1139; the charter template's Document Tier 2 section, 272 and 280; `ppm-agent` 231 to 244 and 396 to 402; `tracker-manager` 4, 22 to 26, 65 to 68, 239 to 292, 641 to 644, 734 to 764; `weekly-status-rollup` 138 to 147; the coordinator 20 to 25, 50 to 75, 106 to 138 and its reference file 8 to 28; the contracts file 104 to 116; `pmo-portfolio-manager` 136] | The four files contain zero mutually contradictory Document Tier 2 write-authorization clauses. Every sentence says that an operational tracker update is written without waiting and then confirmed, and that Document Tier 1 changes wait. Every reason given for "cheap to undo" is true for a write nobody approved first | they disagree | red today |
| #9265 | AC-2 | `grep -c -F 'Skill Chaining Protocol' core/governance/OPERATIONS.md` at least 1 [READER-GRADED — guide 106 to 164, 287, 289, 1117 to 1139; `ppm-agent` 231 to 243, its follow-up tags, § 8.8 and § 10] | `OPERATIONS.md` and `ppm-agent` state one coherent skill-chaining rule. Both say that a skill starts another only under C1 to C7, with the improvement route as the one exception that the guide names, say the same about a tag C7 takes, and § 8.8 limits "never writes" to the rollup and `PORTFOLIO.md` | they disagree | red today |
| #9265 | AC-3 | `grep -c -F -e 'clarifying questions' core/standards/principal-standard-checklist.md` at least 1 [READER-GRADED — the pipeline described under this table, run by hand over the six files] | All six files declare the exact same integer clarifying-question threshold: the pipeline prints one value, 5 | it prints 2 and 5 | red today |
| #9265 | AC-4 | `grep -c -F 'Document Tier 1' operations/skills/comms-writer/SKILL.md` at least 1 [READER-GRADED — guide 119, 122, 127; `comms-writer` 97, 504 to 506, 950 to 965; `ppm-agent` 714] | `comms-writer` classifies chained stakeholder drafts as Document Tier 1, and so does every other file, the chain may produce it, and only the operator's approval sends it | they disagree | red today |
| #9265 | AC-5 | `grep -c -F 'cascade_scope' operations/skills/comms-writer/SKILL.md` at least 1 [READER-GRADED — the fixture walkthrough, run at Stage 7, graded against fail rows F1 to F9] | No fail row fires: the tracker write followed the one rule, at most 5 questions, the risk waited for approval, the draft was Document Tier 1 and not sent, and no two instructions disagreed | not run | red today |

`ac_baseline: { #9265: 5, read_at: 7527a5051462f5a1291eb55506ed0790d5feb6b9 }`

**One more check for criterion 3,** run by hand because it is a pipeline: the command under the check table in comment 8290861817 on #10037 reads every number beside "question" in the six files that criterion 3 names. It passes when it prints one value, 5. Today it prints two, 2 and 5.

### Release-Level Verification

- `git diff --name-only origin/main...HEAD` lists the matrix rows and nothing else.
- `grep -c -F 'chained=true' operations/skills/tracker-manager/SKILL.md` returns at least 1 (#6410).
- `wc -l core/governance/OPERATIONS.md` still reads 1,311.
- The package-freshness gate is green on the pull request.
- `python3 core/deploy/tools/build-process-catalog.py anchors resolve --check` and `build --check` exit 0.
- The behaviour-regression job still grades PTR-06 as it does today.
- Every check on the pull request is green, not only the required ones. Full suites run on CI only.

### AC5 Walkthrough Method

**Changed at Stage 7 (DEV-6).** Step 2 is not run. The three skills are installed into the sandbox from the packages that this branch builds, and the deploy script is not used. The rest of the method stands.

**Verdict: a direct run of the deploy script can be shown, by line, to stay inside a sandbox.** #9674 is about update and install runs. This method uses neither, so it doesn't wait for #9674.

**Settings for every command of the walkthrough.** The sandbox is one `mktemp -d` folder.

| Variable | Value |
|---|---|
| `HOME`, `PMO_PLATFORM_DEPLOY_ROOT` | the sandbox's home folder |
| `PMO_PLATFORM_CONFIG_ROOT` | a config folder inside the sandbox |
| `CLAUDE_WORKSPACE_ROOT` | a workspace folder inside the sandbox |
| `PMO_INSTANCE_PATH`, `PMO_PLATFORM_ROOT`, `PMO_SRC_ROOT`, `XDG_DATA_HOME`, `XDG_STATE_HOME` | unset |

Each value is checked as non-empty and inside the sandbox before the first command. An empty value falls back to `HOME`, which is why `HOME` is set as well.

**Where `core/deploy/deploy.sh` can write, by line, at `7527a5051`:**

| Lines | What it resolves | With the settings above |
|---|---|---|
| 115, 116 | the deploy root and the session search root below it | inside |
| 275 | the config root for the audit record | inside |
| 533 | the user-level skills folder | inside |
| 4978, 4979 | the config root and the workspace root | inside |
| 5350 | the configured install path, read from the config root | precondition: the sandbox's config sets none. Check it before the run |
| 5559 to 5567, 6564 | the rules mirror | inside |
| 6610, 6611 | harness artifacts and commands | inside |
| 7224 to 7299, 7354 to 7356 | each skill, and the packages beside it | inside; with no session folder found, only the user-level copy is written |
| 844 to 877 | the deployment-status record | does nothing unless `--release` is passed, so never pass it |
| 6849 to 6870 | regenerates one reference file in the source checkout | inside the tester's own worktree; assert `git status --porcelain` is empty afterwards |

**Steps (Stage 7):**
1. Build the sandbox and check the settings.
2. From the tester's own worktree, run `bash core/deploy/deploy.sh --deploy ppm-agent tracker-manager comms-writer`.
3. Render the charter into the sandbox with `core/deploy/compose.py write`, giving it a synthetic operator file, the sandbox as target and the worktree as `--repo-root`. The deploy script doesn't render the charter; the template is registered for the composer.
4. Put a synthetic transcript in the sandbox: "Organization A", one action item, one stakeholder status update.
5. A fresh tester follows only the sandbox's copies and the branch's guide. Record four things: which tracker write was made and under which rule, how many questions were asked, how the draft was classed and where it was staged, and any point where two instructions disagreed.
6. Compare a checksum list of the real skills folder from before and after. Report only "equal" or "differs". On "differs", stop.

The transcript, the request to the tester, the limits, the expected result and the fail rows F1 to F9 are in comments 8290861817 and 8291881815 on #10037. The tester gets neither the expected result nor the fail rows.

The deploy step writes no git reference: among the script's code lines, every git write sits in its own self-test (lines 22499 to 22682), which `--deploy` doesn't run.

Two suites in the repository already use this pattern: `core/deploy/tests/test_deploy_sandbox.sh` and `core/deploy/tests/test_refresh_surfaces.sh` lines 188 to 212. Nothing was deployed for this plan.

## Cross-Issue Acceptance Criteria

None — one card. A cross-issue criterion spans at least two issues, so none can be valid here.

## Cross-PR Overlap Audit

### Baseline SHA

`7527a5051462f5a1291eb55506ed0790d5feb6b9` (`origin/main`, 2027-01-01)

### In-Flight Release Roster

**Measured at:** `7527a5051462f5a1291eb55506ed0790d5feb6b9` · `2027-01-01T23:01Z` · **Population:** n=0 open pull request(s)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| none in flight at the measured commit | — | — | — | — | — | — |

`overlap_class`: `single-pr`. Two other releases are in design and have no branch yet: `sandboxed-runs-write-only-inside-the-sandbox` and `every-guard-watches-every-tool`. Their planning sub-tasks are open. Neither names a file of this matrix. This roster is read again at Stage 9 and before the merge.

## Version, Class and Stamps

### D-Version

| Field | Value |
|---|---|
| Mode | `versioned`, trigger WV-1: the release changes rule text an agent follows |
| Bump class | `minor`, floor v7.11 |
| Provisional number | v7.11. The highest tag on the remote is v7.10, read with `git ls-remote --tags origin` on 2027-01-01. Another release may claim it first |
| Evidence for `minor` | The guide's row "Protocol text addition or modification": rule changes within the existing structure. Each skill already states the rule this release keeps, and no mode or step is added |
| Evidence against it | The `major` row "Skill behavioral change (new mode, altered processing logic)". Two things an operator will notice: the coordinator writes operational trackers first and then confirms, and a complete action item that C7 allows can be logged without being shown first. The operator renders the class at Stage 9 with both in view |
| Checked again | Engineering Commit 0, and the atomic claim at Stage 12, where the version tool's dry run is compared with `git ls-remote --tags origin` |
| Reversibility · confidence | CHEAP · MEDIUM |

### Stamp Manifest

| Surface | Token | Stamped by |
|---|---|---|
| This file, § Header, Version cell | the release-version token, once | `release/tools/claim-version.sh` at the Stage 12 claim |

No other file carries the token. The six `version:` lines carry the provisional number and are restamped by hand if the claim differs.

### Release Class

`novel`, × 1.15, as the milestone declares. Trigger (b) fires: the release plan carried open D-class decisions, the cap and the file scope. `cross-cutting` doesn't fire: two of the six rule-defining surfaces change. Posture: Engagement Standard · Stage 9 review Deep · Stage 5 for the card · outcome window 30 days.

### Other recorded determinations

| ID | Determination | Basis | Reversibility · confidence |
|---|---|---|---|
| D-Cap | The cap is 5 | Operator, 2027-01-01, comment 8292908655 on #10037 | CHEAP · HIGH |
| D-Files | All 15 files | Operator, the same answer | CHEAP · HIGH |
| D-Guide | The twelve edits to the guide, as worded in comments 8291881815 and 8292225618 on #10037 | Operator, the same answer; comment 8292955846 names what edits 8 to 11 change | CHEAP · HIGH |
| D-C Topology | SINGLE: one release branch, one pull request | One card | CHEAP · HIGH |
| D-Concurrency Posture | P0, fully serial | One card, one branch | CHEAP · HIGH |
| Decision record | None | No component or structure is added; the four rules keep their homes | CHEAP · HIGH |
| Behaviour eval | No new case in this release | The walkthrough covers the behaviour; the case goes to the follow-up | CHEAP · MEDIUM |

## Commit-0 Version Re-Verify Record

The Commit 0 comment on #10039 records the re-verify: the tag read, the next free number for `minor`, and the stamp check.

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

| Case | Trigger | Procedure |
|---|---|---|
| Before the merge | The operator rejects a wording | Change the text on the branch. The guide goes back through a new patch |
| Whole release | A rule turns out wrong in use | Revert the merge commit as one unit, rebuild nothing (the revert restores the packages), redeploy the ten skills |
| Forward fix | One sentence is unclear | A `fix/` branch through the normal process |

Reverting touches the guide, so the operator carries out that part. The version tag stays; it is the record that the number was claimed. Reversibility: **CHEAP**, confidence HIGH.

## Operational Deployment Manifest

| # | Source | Target | Mechanism | Verification |
|---|---|---|---|---|
| 1 | ten skill folders | the installed skill copies | the deploy script, after the merge | source and copy are identical |
| 2 | `core/CLAUDE.md.template` | the rendered charter | the operator's next platform update | the changed sentence reads the new way |

Schema migrations and memory evictions: N/A — enumerated over data migrations, tracker-structure changes, config keys and memory entries; none present in this release. The schema files change a sentence about approval, not a field.

### Release text

Three things the release note and the Stage 9 briefing say in plain words (comments 8292225618 and 8292955846 on #10037):

- **Action items.** An action item from a transcript can now be logged without your seeing it first, when its details are complete and a chain is allowed to take it. You are told right after. Every other action item still comes to you first.
- **The Program Coordinator.** Operational tracker updates are now written first and then confirmed to you. Stakeholder documents still wait for your approval.
- **Stakeholder drafts.** A chained stakeholder draft now counts as a stakeholder document, so it must be checked before you see it. `comms-writer`'s readiness check, which already runs on every draft, is that check. Nothing is sent without your approval.

### Follow-up, filed at Stage 13

- Should a project's portfolio rollup file be written straight away like the other trackers, or wait for approval? The files that state each answer are listed in comment 8291881815 on #10037.
- Should C7 name the coordinator as a skill that may start `tracker-manager`?
- One process title still says "approval". One sentence in `core/specs/autonomy-tiers.md` reads more widely than its rule.
- A behaviour-eval case for the one tracker rule.

## Deviation Log

| # | Stage | What was decided or changed | Authority |
|---|---|---|---|
| DEV-1 | 4 | The fourth and fifth criteria, the cap's open assumption and one evidence line were corrected on the card, with no change of scope | Hub, comment 8290315996 on #10036 |
| DEV-2 | 5 | The cap stays at 5. The card had offered 3 or 2; the hub added 5 because it is the number in force. At 5 the checklist gets looser on the count alone | Operator, 2027-01-01, comment 8292908655 on #10037 |
| DEV-3 | 5 | Six files became fifteen and M became L. Three files that ship inside the changed skills still stated the old tracker rule, so the fifth criterion could not pass with six | Operator, the same answer |
| DEV-4 | 5 | Guide edits 8 to 11 loosen the rule of #237 that action items are never logged without the operator. The design and the review had not named that rule; the operator knew it before approving | Operator, 2027-01-01, comment 8292955846 on #10037 |
| DEV-5 | 5 | The design took one amendment after the independent review, and a second with seven small fixes | Hub, comments 8291881815 and 8292225618 on #10037 |
| DEV-6 | 7 | The walkthrough installs the three skills from this branch's built packages, not with the deploy script. #9674, which is about such runs staying in their sandbox, is still open. The packages hold the same skill and shared files, so the criterion's wording is met; the walkthrough shows nothing about the script | Hub; Stage 7 agreed, comment 8295683442 on #10040 |
| DEV-7 | 7 | One fix round after the first test: fourteen corrections in seven of the fifteen files, and sixteen new check rows with the plain rows `AC-1` to `AC-4` | Hub, on findings F-01 to F-06 and F-09 to F-12 in the same comment. The three in the guide are the operator's |
| DEV-8 | 7 | The session handoff leaves the template's list of files that need an issue and a plan for every change (F-10). Criterion 1 asks for it, and the operator settled the direction on 2026-09-10 on #6624. That card keeps `PORTFOLIO.md` and the rest | Hub, on the operator's ruling |
| DEV-9 | 7 | The walkthrough on the corrected text has no record written by the tester, which step 5 of its method asks for. The hub asked for it after the run, and a safety filter stopped the answer without giving a reason; it was not asked for again. The end of criterion 5, "without hitting any rule contradiction", rests on the files, the complete reply and two readers of the text | Hub; finding F-15 in comment 8297042809 on #10040 |
| DEV-10 | 7 | One more correction after the second round (F-17): `tracker-manager` no longer says that only two kinds of writes wait, and names its check of the target file. Four rows were added so that an old sentence beside its correction turns a check red (F-16) | Hub, on the same comment. Stage 7 had proposed a follow-up; the fix is one sentence and one package |
| DEV-11 | 8 | A sixteenth file joined, `push-to-resolve.md` in the `ppm-agent` package: two lines still told an agent to update the RAID Log first. L became XL by file count; the five criteria stay. Two older points in `ppm-agent` were corrected in the same package, in five places: what the chain to `comms-writer` gives, and the RAID Log counted as an operational tracker | Operator for the file, 2027-01-01; hub for the two points. Findings Q-01 and Q-02, comment 8298296888 on #10041 |
| DEV-12 | 8 | One last round. `output-format.md` joined as the seventeenth file, because it put the write before the approval for every document; four more packages carry it. Eight more edits: a rule for everything that waits in `push-to-resolve.md`, and seven places in `ppm-agent` where the round before had left "operational trackers" too narrow or where a matrix row had no tier. Stage 7 read the wording in place before the build | Operator for the file and the round, 2027-01-02; hub for the rest. Findings F-21 and F-23 to F-26, comment 8299385265 on #10041 |

## Verification Evidence

### Stage 6, at `229385bf8`

| Check | Result |
|---|---|
| Each of the 15 files against the baseline plus the approved edits and the version line | 15 of 15 equal |
| This plan's checks (`release/tools/verify-release-plan.sh`) | 61 pass, 0 fail, 0 error, 1 skipped; 4 rows need a reader at Stages 7 and 8 |
| The guide against the text the operator approved | equal, 1,311 lines before and after |
| The six packages against their sources | equal, and all 55 content digests match |
| Process catalogue, document links, close keywords, file modes, workflow concurrency | pass |
| Install regression suite | not run locally; read from the pull request's CI |

Build record: comment 8294726195 on #10039.

### Stage 7, first round, at `619ed6bd5`

| What | Result |
|---|---|
| Pull request checks | all 66 green; install regression suite on macOS: 1,317 passed, 0 failed, 1 skipped |
| Old sentences put back, one at a time | 70 of 70 turn a check red in place of the new text, 63 of 70 beside it |
| Criteria | 3 and 4 pass; 1, 2 and 5 are partly met |
| Verdict | sent back for one fix round: comment 8295683442 on #10040 |

**Fix round 1:** decisions in comment 8296292289 on #10040. The operator applied three edits to `OPERATIONS.md`; eleven more are in six files, and three packages are rebuilt. Every new check row for a correction was red at `619ed6bd5`. 

### Stage 7, second round, at `0d65c0b51`

| What | Result |
|---|---|
| The corrections | 13 of the 14 turn a check red when the old text comes back; the last one moved a line break only |
| Old sentence beside the new one | red in all seven places of F-06; not in six new places, which now have four rows of their own (F-16) |
| Criteria | all five pass |
| Walkthrough, second run | a new tester, without help from others: none of the nine fail rows was hit, the seventh only as far as the evidence goes (DEV-9) |
| Verdict | pass, on the condition that the install regression suite passes: comment 8297042809 on #10040 |

The command of row `AC-3` passes at every commit. What it stands for is the check by hand, which printed two values at the baseline and prints one now.

**After the second round:** one sentence in `tracker-manager` and its package (DEV-10). At `4f47f1ab7` Stage 7 passed the difference, comment 8297172752 on #10040, and all 66 checks of the pull request were green; the install regression suite passed.

**During Stage 8:** the sixteenth file and five places in `ppm-agent` (DEV-11). Stage 7 passed criteria 1 to 4 on `758801575` (comment 8298575487 on #10040), and two walkthroughs ran on it, one of them with a change to the project plan: both kept every waiting document back. Stage 8 accepted it on conditions, with criterion 5 partly met (comment 8298775899 on #10041).

**The last round:** the seventeenth file and eight more edits (DEV-12). Stage 7 reads the result, one more walkthrough runs on it, and Stage 8 gives its final verdict. F-08 and F-22 stay follow-ups, so criterion 5 stays partly met on the strict reading; the operator was told so before choosing.

## Deployment Execution Log

Filled at Stage 12.

## Change Description

### Outcome

The files the PMO skills work from every day now give one answer to four questions: whether a tracker update is written first or approved first, when a skill may start another skill, what kind of document a chained draft is, and how many clarifying questions a skill may ask. What role skills say about starting others is not changed here; a follow-up covers it. Before this release, `OPERATIONS.md`, the workspace template, the standards and six skills gave different answers.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #9265 | 75 edits in 15 files, 15 corrections after testing, 7 edits with a sixteenth file, and 9 in a last round with a seventeenth. Operational trackers are written and then confirmed; stakeholder documents and context files wait for approval. A skill starts another only under rules C1 to C7, except to log a platform improvement. A chained stakeholder draft is Document Tier 1. The cap is 5 questions everywhere | Built and tested |

### Key decisions

- **The cap is 5 (operator, 2027-01-01).** It was 2 in the principal-standard checklist and 5 everywhere else. The checklist gets looser on the count, and its two tests for a fair question become one.
- **All 15 files that state the old rules are in (operator, 2027-01-01).** The card had named six. Three files that ship inside the changed skills would still have stated the old tracker rule.
- **A sixteenth and a seventeenth file are in (operator, 2027-01-01 and 2027-01-02).** The acceptance review found the old rule in one more file that ships inside a changed skill. Testing then found a shared standard that put the write before the approval for every document; it ships in six skills, four of them new to this release.
- **An action item can be logged before the operator sees it, in one case (operator, 2027-01-01).** Its details must be complete, and C7 must allow a chain to take it. The operator is told right after. This changes the rule of #237, under which an action item always came to the operator first. Every other action item still does.
- **A chained stakeholder draft must be checked before the operator sees it.** `comms-writer`'s readiness check, which already runs on every draft, is that check. Nothing is sent without approval, as before.
- **The session handoff is no longer on the list of files that need an issue and a plan for every change (ruling of 2026-09-10 on #6624).** The same file said to update it at the end of every session.
- **Logging a platform improvement is the one exception to C1 to C7 (operator, 2027-01-01).** Every skill already did it on its own; the rule now says so.
- **Version bump minor.** The six skills carry `v7.11`. The number binds when the version is claimed at Stage 12.

### Reversibility

**CHEAP, HIGH confidence.** One revert of the merge restores the text and the ten packages, and the ten skills are deployed again; no data is migrated. Tracker rows written in the meantime stay. They can be corrected by another update, or by the operator in the tracker itself where a closing state, such as a held meeting, allows no update.

### Downstream impact

- **Operator, on transcripts:** some action items appear in the tracker first and in a confirmation right after, as above.
- **Operator, with the Program Coordinator:** operational tracker updates are written first and then confirmed. They used to wait for approval.
- **Deployment:** ten skills are deployed again: `ppm-agent`, `tracker-manager`, `comms-writer`, `weekly-status-rollup`, `pmo-program-coordinator` and `pmo-portfolio-manager`, and, for the one shared file, `change-management`, `delivery-engine`, `pmo-process-designer` and `pmo-technical-analyst`.
- **Installed workspaces:** the workspace file made from `core/CLAUDE.md.template` takes the new wording at the operator's next update, not at the merge.
- **#7542, #7541 and #7543** edit `ppm-agent` and start after this merge. #7542's sixth criterion uses the class that this release settles; a notice is on #7542.
- **Carried forward, one follow-up at Stage 13:** older wording near the changed lines that no edit here touches. Comment 8294726195 on #10039 lists it. In `core/standards/agent-handoff-framework.md`, one row still allows for a comms draft of Document Tier 2. The findings that wait for a follow-up are in comments 8297042809 on #10040 and 8298296888 on #10041, and the open question about the rollup file is in comment 8291881815 on #10037.

### Cross-references

- Milestone: `one-set-of-daily-operating-rules` (milestone 471), epic #9264
- Design and its review: #10037 and #10038; § Scope names the comments
- Decisions: comments 8292908655 and 8292955846 on #10037, 8296292289 and 8297105897 on #10040, and 8298296888 and 8299385265 on #10041
- Build record: #10039. Test and QA records: #10040 and #10041
- User-facing release notes: written at Stage 13 under `release/releases/notes/`

## Issue References

References #9265. Epic: #9264. Notice: #7542. Earlier rule: #237.
