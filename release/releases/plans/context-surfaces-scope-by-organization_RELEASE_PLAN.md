---
title: Release Plan — context-surfaces-scope-by-organization (the session handoff, corrections, organization facts and operator config each gain a per-organization scope)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1); the bump class is the operator's call at Stage 9 and is not stated here; the concrete number binds only at the Stage-12 atomic claim
milestone: context-surfaces-scope-by-organization
release_class: novel (proposed; the operator renders it at Stage 9)
reversibility: MODERATE / Confidence HIGH — four cards on one branch, one pull request and one merge. A revert of the merge commit restores the corpus (CHEAP). Once an operator has run a Layer-2 step (the handoff split, the corrections move, a memory-note move, the config migration), that step has its own undo (MODERATE). A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `context-surfaces-scope-by-organization`

**Milestone:** `context-surfaces-scope-by-organization` (milestone 462). Four cards: **#9297**, session handoff is per organization, with an index; **#9298**, corrections gain an organization scope; **#9299**, organization facts have a home of their own; **#9300**, operator config has per-organization blocks.

**Approval.** The operator approved the Stage 4 plan by standing authorization on 2026-12-17 (Thursday): "Stop for me only at Stage 9 GO and Stage 12 Execute; drive everything else to done." The plan of record is the Stage 4 comment on planning sub-task #9690. This file transcribes it, resolves its conditional rows with the names Stage 5 settled, and records every decision made since (§ Operator Decisions and Hub Determinations). Where a later decision amends the Stage 4 text, the later decision governs and the amended row says so.

**Baseline pin.** `25f17a8807750bbad1b14b74794ef892771c6571` (`origin/main`, fetched 2026-12-22, Tuesday UTC). The Stage 4 plan and the Stage 5 designs were measured at `9b4fb863a2fb1d2b39d3a0f134794240ace784e1`; `main` moved 94 commits and 49 files in between, with no change to the approved scope. Line numbers and measured counts in the designs are read again at the new base before use.

**Audit date.** `${AUDIT_DATE_UTC}` = 2026-12-22 (Tuesday), resolved once at Commit 0.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | The operator's call at Stage 9. Not stated here. The number binds only at the Stage-12 atomic claim |
| **Date Created** | 2026-12-22 (Tuesday, UTC): this file. The Stage 4 plan it transcribes was posted 2026-12-17 (Thursday) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Executing: Dev Testing passed again on 2026-12-23 (Wednesday), at its sixth pass, after one fix round that QA's findings opened. A second QA pass on that round, the Stage 9 decision and the merge come next; the release log records them |
| **Branch** | `release/context-surfaces-scope-by-organization` |
| **PR** | #9846, draft: the milestone's one pull request |
| **Milestone** | `context-surfaces-scope-by-organization` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-17, domain: governance }`

Every matrix path is an internal platform artifact, so external sourcing does not apply. The primary deliverable class is governance text; the secondary class is software (the binding function, the index tool, the harness classes, the hook-library function and the tests).

## Commit-0 Version Re-Verify Record

- **Mode.** `versioned` by WV-1: the release edits the session-start read order agents follow, a hook-library function, harness producers and a skill's corrections detector.
- **Remote state.** `git ls-remote --tags origin 'v*'` read on 2026-12-22: 257 distinct version tags, the highest `v7.02`. The Releases for v7.00, v7.01 and v7.02 are published.
- **Claim tool, probe only.** The dry run agreed with the remote read (§ Verification Evidence). A known lineage defect has made it return a version already taken, so Stage 12 Phase B3 compares the two again and takes the true next-free version from the remote before the merge (HD-S4-4).
- **Stamp manifest.** § Stamp Manifest below. `claim-version.sh --verify-stamp` exited 0 before this file was committed.

## Summary (30 seconds)

- **Outcome.** At two or more organizations, a session reads only the served organization's handoff, corrections and facts, and finds which organization it serves from the per-run resolver rather than from a stored value. At zero or one organization nothing a session reads changes, apart from two deltas that hold at every count: platform release records leave the handoff, and an `--org` value naming no record is served no handoff, and the session writes none.
- **Scope.** Four cards, 40 raw / 46 effective points, under the operator's re-confirmed size Override. One branch, one pull request, fully serial.
- **Sequence.** #9297, then #9298, then #9299, then #9300.
- **Release Class (proposed):** `novel`, multiplier 1.15. The operator renders it at Stage 9.
- **Operator-approved limb.** The `core/governance/OPERATIONS.md` edits of #9297 and #9298 are Tier 0. The spoke stages each exact diff, the operator approves it, and the hub makes the edit.
- **No new decision record and no new `deploy.sh` check.** ADR-245 founds the organization boundary and stays Proposed; no card here writes it.

## Dependency Graph

| Card | Blocked by | State of the blockers | In bundle? |
|---|---|---|---|
| #9297 | #9288, #9293 | both closed | no, prior milestones |
| #9298 | #9288, #9293 | both closed | no |
| #9299 | #9281, #9284, #9288 | all closed | no |
| #9300 | #9293 | closed | no |

There is no native dependency edge inside the bundle. Three landing-order constraints come from shared files:

- #9297 before #9298: shared governance files, and one session-start read order.
- #9298 before #9299: `memory-architecture.md`, `knowledge-architecture.md` and `core/CLAUDE.md.template`.
- #9299 before #9300: one extension seam in `migration-harness.py`.

## Implementation Sequence

**Topology SINGLE, posture P0 (fully serial).** One branch, one pull request, one merge. Each slot starts after the prior slot's commits are on the release branch.

| Slot | Card | Why here | Operator-approved limb |
|---|---|---|---|
| 1 | #9297, handoff per organization, with an index | Defines the session-state contract, the home rule and the read order that #9298's corrections chain sits inside. Creates the shared corpus test. Carries Commit 0 | `OPERATIONS.md` check (c), check (f) and step 17 |
| 2 | #9298, corrections gain an organization scope | Edits the same surfaces as #9297, on the read order #9297 settles | `OPERATIONS.md` § Correction-precedence lines |
| 3 | #9299, organization facts get a home of their own | Shares three files with slots 1 and 2; adds the harness's first new root class | none |
| 4 | #9300, per-organization operator config blocks | Adds the second harness root class and the TOML write class on slot 3's seam | none; its `OPERATIONS.md` condition did not fire |

## File Change Matrix

The rows are the Affected Files of the four card bodies as they read at the Collective Review scope lock, with each Stage 4 glob replaced by the name Stage 5 settled. A shared path appears once, under the first card that writes it. A package row carries its `.sha256` companion.

```
# ── release record ──
release/releases/plans/context-surfaces-scope-by-organization_RELEASE_PLAN.md  add
# ── #9297 ──
core/deploy/tools/resolve-path-organization.py  edit
core/deploy/tools/tests/test_resolve_path_organization.py  edit
core/deploy/tools/build-handoff-index.py  add
core/deploy/tools/tests/test_build_handoff_index.py  add
core/deploy/tests/test_context_surfaces_corpus.py  add
core/deploy/tests/test_install_end_to_end.sh  edit
.github/workflows/release-tooling-smoke.yml  edit
core/config/allowlists/script-execution-allowlist.txt  edit
core/deploy/allowlists/selftest-coverage-manifest.txt  edit
core/disciplines/memory-architecture.md  edit
core/specs/operational-artifact-inventory.md  edit
core/CLAUDE.md.template  edit
operations/CLAUDE.md.template  edit
core/rules/operations-bridge.md  edit
core/rules/git-workflow.md  edit
core/governance/OPERATIONS.md  edit
core/standards/instance-data-placement-standard.md  edit
core/standards/hub-session-continuity.md  edit
core/standards/operational-artifacts.md  edit
core/standards/AUDIT_FRAMEWORK.md  edit
core/disciplines/concurrency-safeguards.md  edit
core/disciplines/decision-discipline.md  edit
core/disciplines/context-lifecycle-model.md  edit
core/disciplines/execution-framework.md  edit
core/process-catalog/definitions/controls-register.tsv  edit
core/process-catalog/views/controls-prose-rule.md  edit
core/deploy/tools/README.md  edit
docs/module-apis.md  edit
docs/organizations.md  edit
release/references/protocols/version-management-protocol.md  edit
operations/skills/ppm-agent/references/artifact-gap-detection.md  edit
release/skills/release-executor/SKILL.md  edit
packages/ppm-agent.skill  edit
packages/ppm-agent.skill.sha256  edit
packages/release-executor.skill  edit
packages/release-executor.skill.sha256  edit
packages/comms-writer.skill  edit
packages/comms-writer.skill.sha256  edit
# ── #9298 ──
operations/templates/operations-tiers/_config/README.md  edit
core/disciplines/knowledge-architecture.md  edit
operations/skills/weekly-status-rollup/SKILL.md  edit
packages/weekly-status-rollup.skill  edit
packages/weekly-status-rollup.skill.sha256  edit
core/deploy/tests/test_corrections_precedence.py  add
# ── #9299 ──
core/deploy/tools/migration-harness.py  edit
core/deploy/tools/tests/test_migration_harness.py  edit
core/schemas/entity-field-lifecycle-matrix.md  edit
core/disciplines/applicability-framework.md  edit
core/disciplines/architecture-evaluative-lens.md  edit
core/standards/universal-vs-localized-context.md  edit
core/standards/depersonalization-spec.md  edit
# ── #9300 ──
core/config/operator.toml.template  edit
core/deploy/deploy.sh  edit
docs/platform-config-reference.md  edit
core/hooks/lib/tracker-config.sh  edit
core/deploy/tools/tests/test_resolve_run_organization.py  edit
```

**Conditional rows** (#9300; neither condition has fired):

```
core/config/operator-toml-schema.json  edit  CONDITIONAL:TOML-KEYS
core/deploy/tools/check-operator-toml-schema.sh  edit  CONDITIONAL:TOML-KEYS
core/schemas/platform-config-schema.md  edit  CONDITIONAL:ORG-RUNG
```

If ORG-RUNG fires, `core/governance/OPERATIONS.md` § Platform-Config Resolution Protocol is edited too. That path is already in the matrix under #9297.

**Added at Stage 7.** `core/standards/depersonalization-spec.md` joined #9299's rows by operator decision on 2026-12-22 (Tuesday), "Add it (Recommended)", for one phrase in its section 2. The decision is recorded on #9721. The size is unchanged.

**Writers of each shared file, in slot order:**

- `core/CLAUDE.md.template` and `core/disciplines/memory-architecture.md`: #9297, #9298, #9299.
- `core/specs/operational-artifact-inventory.md`: #9297, #9298, and #9299 only if its search finds a new hit.
- `operations/CLAUDE.md.template` and `core/governance/OPERATIONS.md`: #9297, #9298.
- `core/disciplines/knowledge-architecture.md`: #9298, #9299.
- `core/standards/instance-data-placement-standard.md`, `docs/organizations.md` and `core/deploy/tests/test_context_surfaces_corpus.py`: all four.
- `core/deploy/tools/README.md`: #9297, #9299, #9300.
- `core/deploy/tests/test_install_end_to_end.sh`, `.github/workflows/release-tooling-smoke.yml` and `core/config/allowlists/script-execution-allowlist.txt`: #9297, #9298.
- `core/deploy/tools/migration-harness.py` and its test: #9299, #9300.

**Read-only inputs**

```
core/deploy/tools/resolve-run-organization.py        READ
core/deploy/tools/compose-portfolio.py               READ
core/ADRs/ADR-245-organization-boundary.md           READ
core/standards/agent-handoff-framework.md            READ
core/standards/portfolio-writeback-contract.md       READ
```

**New-executable companions.** Four new files are run as scripts: `build-handoff-index.py`, `test_build_handoff_index.py`, `test_context_surfaces_corpus.py` and, in slot 2, `test_corrections_precedence.py`. Each gets the four script-execution allowlist rows its siblings carry (the platform-root, worktree, `./` and repository-relative forms). The tool with a `--self-test` also gets its line in the selftest coverage manifest, regenerated by `release/tools/check-selftest-coverage.py`. **CI wiring:** each test runs as its own step of the `closeout-smoke` job in `release-tooling-smoke.yml`, beside the two resolver suites.

**Tier 2 boundary.** A file outside this matrix is a Tier 2 scope change: the slot stops that limb and reports it.

## Stamp Manifest

- This file's Header **Version** cell, which alone carries the double-brace release-version placeholder.
- `version:` in `operations/skills/weekly-status-rollup/SKILL.md` (v6.06 at the base), a slot-2 skill edit.
- `version:` in `release/skills/release-executor/SKILL.md` (v7.00 at the base), a slot-1 skill edit. Both lines carry v7.05, the next free minor version; the slots stamped v7.03, which another release has since claimed. DEV-25 and DEV-30 record the two restamps. If Stage 9 sets another bump class, or the claim takes another number, restamp both lines and rebuild both packages.

A skill's `version:` line never carries the placeholder: the claim tool refuses it there, because the field is the skill's own version. `ppm-agent` (v6.06) and `comms-writer` are in the matrix for a reference file and a package rebuild; neither SKILL.md is on a card's change list. The Stage 4 manifest's other conditional skills did not fire: `context-budget-auditor`, `build-reviewer` and `pmo-skill-refiner` have no matrix row.

## Agent-Editability Read

| Path | Card | Class | Execution path |
|---|---|---|---|
| `core/governance/OPERATIONS.md` | #9297, #9298 | `tier-0-floored` | The spoke stages the exact diff; the operator approves it; the hub makes the edit |
| `operations/skills/weekly-status-rollup/SKILL.md` | #9298 | `sanctioned-session-required` | pmo-skill-editor Mode A (Targeted edit) |
| `operations/skills/ppm-agent/references/artifact-gap-detection.md` | #9297 | `sanctioned-session-required` | same |
| `release/skills/release-executor/SKILL.md` | #9297 | `sanctioned-session-required` | same |
| `packages/*.skill` and their `.sha256` files | as their source | class of the source | built by the package builder, never by hand |
| every other `add` or `edit` row | all | `unconstrained` | ordinary Engineering spoke |

## Verification Plan

**Binding rule.** Every behaviour a criterion or a decision names gets a suite arm that goes red without it. Fixtures are built in-test from a copy of the shared two-organization portfolio fixture, with every home under `projects/`, ids `org-a` and `org-b`, and the shipped fixture never edited in place. Arm names carry no issue numbers. An arm nobody saw red is reported as unproven.

### Per-Issue Verification

| Issue | AC | Verification Method | Expected Result |
|-------|----|-------------------|----------------|
| #9297 | AC-1 | declared, verification deferred to `core/deploy/tools/tests/test_build_handoff_index.py` and `core/deploy/tools/tests/test_resolve_path_organization.py` | each handoff resolves at rung R1 to its own organization; the index lists an organization with no home as having none; with one active organization lacking a home, the shared handoff is served with no stop and `--check` and `--served` name that organization. Control: an entry outside `projects/` yields no home |
| #9297 | AC-2 | declared, verification deferred to `core/deploy/tools/tests/test_build_handoff_index.py` | the index lists one handoff per organization and stores no current or last-served organization; with nothing named the per-run resolver exits 30. Control: with `org-a` named it serves `org-a` |
| #9297 | AC-3 | declared, verification deferred to `core/deploy/tests/test_context_surfaces_corpus.py` | the additive section carries the contract; § 5 is byte-identical to the baseline; the read order resolves the organization before its handoff is read |
| #9297 | AC-4 | declared, verification deferred to `core/deploy/tests/test_context_surfaces_corpus.py` | every hit of the § 10 search has a row or a near-miss, and the recorded count matches. Control: a planted reader with no row fails the arm |
| #9297 | AC-5 | declared, verification deferred to `core/deploy/tests/test_install_end_to_end.sh` and the Stage 8 session probe | an agent following the deployed read order reads the served organization's handoff and no other; with nothing named it observes exit 30 and reads none |
| #9298 | AC-1 | declared, verification deferred to `core/deploy/tests/test_context_surfaces_corpus.py` | three scopes, project over organization over platform-wide; the organization file is inside the organization's home; no organization scope at one or fewer organizations or without a home |
| #9298 | AC-2 | declared, verification deferred to `core/deploy/tests/test_context_surfaces_corpus.py` | every member of the counted population names the organization scope or carries a written near-miss reason. Control: an empty population fails |
| #9298 | AC-3 | declared, verification deferred to `core/deploy/tests/test_corrections_precedence.py` | the conflict fixture resolves in that precedence, and each arm fails with its change removed |
| #9298 | AC-4 | declared, verification deferred to `core/deploy/tests/test_install_end_to_end.sh` and the Stage 8 session probe | after a fresh deploy the project redirect wins over the organization one, and the organization one over the platform-wide one |
| #9298 | AC-5 | declared, verification deferred to `core/deploy/tests/test_context_surfaces_corpus.py` and the Stage 8 probe | the detector never groups recurrences across organizations; a within-organization recurrence routes to that organization's file |
| #9299 | AC-1 | declared, verification deferred to `core/deploy/tests/test_context_surfaces_corpus.py` | the placement table names a per-organization home under `projects/`; facts that are records keep their shared-record home |
| #9299 | AC-2 | declared, verification deferred to `core/deploy/tests/test_context_surfaces_corpus.py` | the workspace-owner section holds operator identity only; both identity tokens stay |
| #9299 | AC-3 | declared, verification deferred to `core/deploy/tools/tests/test_migration_harness.py` | dry-run lists both notes, apply moves only the approved organization note, verify passes with the K5 note untouched; at one or fewer organizations no move is offered |
| #9299 | AC-4 | declared, verification deferred to `core/deploy/tests/test_context_surfaces_corpus.py` | the § 10 search is re-run and every new hit has a row or a near-miss |
| #9300 | AC-1 | declared, verification deferred to `core/deploy/tests/test_context_surfaces_corpus.py` | every block that varies by organization carries the `organization` key, as `[trackers.<id>]` blocks do |
| #9300 | AC-2 | declared, verification deferred to `core/deploy/tools/tests/test_resolve_run_organization.py` | the new function returns only the served chain's blocks and none on exit 30; the existing emit returns every block |
| #9300 | AC-3 | declared, verification deferred to `core/deploy/tools/tests/test_migration_harness.py` | a keyless tracker block gains the key through its own record type; the same edit offered as a plain change is refused |

**AC baseline.** The Stage 4 baseline at `9b4fb863a` was 4 / 3 / 3 / 3. The Card Adjustments of Stages 4 and 5 moved it to 5 / 5 / 4 / 3, which is what the rows above bind to.

`ac_baseline: { #9297: 5, #9298: 5, #9299: 4, #9300: 3, read_at: 25f17a8807750bbad1b14b74794ef892771c6571 }`

### Release-Level Verification

- [ ] File Integrity
- [ ] Content Correctness
- [ ] Cross-Reference Validity
- [ ] Skill Invocation
- [ ] Output Contract Compliance

## Cross-Issue Acceptance Criteria

CIAC-1 and CIAC-2 carry the amendments of the Stage 5 and Phase A6.5 decisions: the facts folder and the operations-rooted limit (CIAC-1), and the `projects/` limit and the one-or-fewer-organizations rule (CIAC-2).

| Identifier | Issues spanned | Predicate | Shared surface | Verification method |
|---|---|---|---|---|
| CIAC-1 | #9297, #9298 | Every restatement of the session-start read order names the same sequence: the handoff index, then the served organization's handoff (organization resolved by the per-run resolver first), then corrections in platform-wide, organization and project order, with the project file winning on the same claim. It names the served organization's `organization-facts/` folder, and its organization segment is stated for operations-rooted sessions only | `core/CLAUDE.md.template` § Session Management; `operations/CLAUDE.md.template`; `core/disciplines/memory-architecture.md`; `core/governance/OPERATIONS.md` | declared, verification deferred to #9297 AC-3 and #9298 AC-2 |
| CIAC-2 | #9297, #9298, #9299 | Each organization-scoped file (handoff, organization corrections, organization facts) sits inside that organization's home, an `owned_paths` entry under `projects/`, and resolves to it at rung R1. An organization with no such entry has none of the three, and at one or fewer organizations no home exists | `core/deploy/tools/resolve-path-organization.py` (`organization_home()` and rung R1); `docs/organizations.md` | declared, verification deferred to #9297 AC-1, #9298 AC-1 and #9299 AC-1 |
| CIAC-3 | #9299, #9300 | `migration-harness.py` validates both new root classes, each refuses a root of the other class, and the existing `operator-tree` class and its in-repository refusal are unchanged | `core/deploy/tools/migration-harness.py` root and write classes | declared, verification deferred to #9299 AC-3 and #9300 AC-3 |
| CIAC-4 | #9297, #9298, #9299 | The cross-surface contract names one writer and one home for each of the handoff, the corrections files and the organization facts, and the inventory and the charter template agree with it | `core/disciplines/memory-architecture.md`; `core/specs/operational-artifact-inventory.md`; `core/CLAUDE.md.template` | declared, verification deferred to #9297 AC-3, #9298 AC-1 and #9299 AC-1 |

## Stage Applicability Matrix

| Stage | #9297 | #9298 | #9299 | #9300 | Note |
|---|---|---|---|---|---|
| 5 Solutioning | ✓ | ✓ | ✓ | ✓ | done, with one adversarial review per card and the Collective Review scope lock |
| 6 Engineering | ✓ | ✓ | ✓ | ✓ | P0; `OPERATIONS.md` by approved diff; skill edits in a pmo-skill-editor session |
| 7 Dev Testing | ✓ | ✓ | ✓ | ✓ | parallel-safe, at most four spokes; runs the shared corpus test explicitly, because the suite-selection map does not select it |
| 8 QA | ✓ | ✓ | ✓ | ✓ | parallel-safe, at most four spokes; carries the session probes of #9297 AC-5, #9298 AC-4 and #9298 AC-5 |
| 9 Plan Review | ✓ Deep | ✓ Deep | ✓ Deep | ✓ Deep | the operator renders the release class and the bump class |
| 10 and 11 | compressed | compressed | compressed | compressed | skip-closed: a git-native release |
| 12 Execute | ✓ | ✓ | ✓ | ✓ | one merge; atomic claim |
| 13 Close | ✓ | ✓ | ✓ | ✓ | Layer-2 operator steps: the handoff split (#9297), the corrections move (#9298), approved memory-note moves (#9299), the config migration (#9300) |

## Tier-A Activated Design Artifacts

| Artifact | Path and section | Flow class | Trigger | Tier |
|---|---|---|---|---|
| session handoff read and write | `core/specs/operational-artifact-inventory.md`, the session-state section (#9297) | process flow | one gate and three actors: session, resolver, operator | A, new |
| session-state data flow | the same section (#9297) | data flow | a contract with two or more producers and consumers | A, new |
| corrections resolver-answer table | `core/disciplines/memory-architecture.md`, the read-order section (#9298) | data flow | the memory contract changes across components | A, new |
| relocate-organization-notes | `docs/organizations.md`, the memory-move runbook (#9299) | process flow | one gate, three actors | A, new |
| relocation record | the harness docstring (#9299) | data flow | a contract with several producers and consumers | A, new |
| knowledge-architecture concept model | `core/disciplines/knowledge-architecture.md` (#9299) | concept model | the K2 and K3 placement changes | B, refresh |
| served tracker read | `docs/platform-config-reference.md` (#9300) | data flow | a new output contract | A, new |

## Contention Map

**Within the release.** Every shared file lands serially in slot order, so no two writers are open at once. The read order and the harness seam carry the cross-card risk, and CIAC-1 to CIAC-4 cover them.

**Across milestones.** All contention is soft file contention, with no dependency edge. The widest overlaps found at Stage 4 are `cross-project-rollups-have-one-home`, `governance-surfaces-agree` and `conformance-and-stewardship-mechanized`. `cross-organization-writes-are-caught` shares the inventory, `docs/organizations.md` and the path resolver's binding API: its unapproved design adds a second binding to the same file, so `organization_home()` is a separate, additive function and the shared documentation lines are appended to, never reflowed.

**Added during Stage 6 (2026-12-22).** Two more milestones are in flight, and neither names a file this release changes.

| Milestone | What it touches | What this release does |
|---|---|---|
| `plan-verifier-never-passes-unread-rows` | `release/tools/verify-release-plan.sh`, the tool that grades this plan | If it merges before Stage 9, merge `main` and grade this plan again with the new verifier before the Stage 9 briefing |
| `bundle-doctrine-runs-from-evidence` | One policy comment in `core/config/platform-config.toml.template` | Nothing: this release does not change that file |

Merge order across the open release milestones is ready-first. One release pull request is in its final CI run at a time, and the milestone coordinator gives each merge go.

**Check numbers.** This milestone adds no `deploy.sh` check. Check 86 was still absent when this file was written; it belongs to another milestone.

## Cross-PR Overlap Audit

The Contention Map above holds the overlaps found at Stage 4. This section holds the commit they are checked against.

### Baseline SHA

| Baseline | `origin/main` | Read |
|---|---|---|
| Stage 4 plan and Stage 5 designs | `9b4fb863a2fb1d2b39d3a0f134794240ace784e1` | 2026-12-17 (Thursday) |
| Engineering | `25f17a8807750bbad1b14b74794ef892771c6571` | 2026-12-22 (Tuesday) |
| **GO baseline** | `eb12a14a8b9e2ab63ad523d1ebc0772d57c8f412` | 2026-12-23 (Wednesday) |

The GO baseline is the `main` that this branch holds, and the Stage 9 decision is asked against it. What `main` gained since the previous GO baseline shares no file with this release. If a commit reaches `main` before the merge, `git log eb12a14a8b9e2ab63ad523d1ebc0772d57c8f412..origin/main --name-status --find-renames` shows whether it touches this release, and the decision is checked again if it does.

## Risk Register

| ID | Risk | Likelihood · impact | Stage | Mitigation | Reversibility |
|---|---|---|---|---|---|
| R1 | The version claim collides: the dry run can return a taken version | High · Med | 12 | Compare the dry run with the remote tags at Phase B3 and take the true next-free version from the remote | CHEAP |
| R2 | A slot needs a file outside the matrix | Med · Med | 6 | Tier 2: the slot stops that limb and reports it | CHEAP |
| R3 | Approved follow-ups of `organization-protection-and-placement` land on this release's files once filed | Med · Med | 6, 9 | A re-check when they are filed, or at the Stage 9 pre-GO | CHEAP |
| R4 | The index is a file about several organizations by design, and a later write guard resolves a file to one owner | Med · High | 5, 9 | The index resolves neutral (`projects/_config/` is shared); the other milestone has been told | MODERATE |
| R5 | Layer-2 steps fall to operators at Stage 13 | High · Med | 13 | Each step is named in `docs/organizations.md`; harness producers where they exist; every move is archive-first | MODERATE |
| R6 | The § 10 shared-record search goes stale as new surfaces land | Med · Med | 6, 7 | #9297 AC-4 makes it a standing arm; #9299 AC-4 re-runs it | CHEAP |
| R7 | macOS install checks run long, and a draft-to-ready flip does not re-run them | High · Med | 12 | Re-poll every check after ready; never merge on red | CHEAP |
| R8 | Code-scanning findings on the new Python | Low · Med | 7, 12 | Fix forward | CHEAP |
| R9 | The Tier-0 `OPERATIONS.md` diffs wait on approval, so corpus arms that read them stay red until then | Med · Med | 6 | The diff is staged with its own check; the affected arms are listed as expected-red until the hub's edit | CHEAP |
| R10 | A skill edit skips its session or its package rebuild | Low · Med | 6 | Mode A session; package builder; Check 7 | CHEAP |
| R11 | A served-organization surface prints an organization's value | Low · Med | 7 | `--check` prints counts, except the one state in which it must name the organizations lacking a home | CHEAP |

## Delivery Strategy

| Aspect | Decision |
|--------|---------|
| **Implementation approach** | Sequential, in slot order, one spoke at a time |
| **Commit strategy** | Coherent slices per card, each pushed as it lands |
| **Review approach** | One pull request for the whole release, opened by the hub after the last slot |
| **Deployment mechanism** | Git merge, then `deploy.sh --deploy`, then the operator's Layer-2 steps |
| **Merge rule** | Every check green, required or not |

## Rollback Strategy

Revert the release merge: CHEAP for the corpus. Each Layer-2 step has its own undo, and that is what makes the release MODERATE once an operator has run one:

- **Handoff split:** archive-first, so the single shared handoff is restorable.
- **Corrections move:** archive-first.
- **Memory-note moves and the config migration:** the harness's own verify and rollback.

A claimed version tag is retained after a rollback.

## Quota Budget

- **Verdict:** PASS at Checkpoint A.
- **Parallel-eligible spokes:** Stage 7, at most 4; Stage 8, at most 4. Stage 6 is serial.
- **Estimated cumulative draw, worst parallel batch:** about 20% of a usage window [ASSUMPTION – CONFIRM].
- Checkpoint B re-validates at every spoke launch.

## Release Class Declaration

`novel` (multiplier 1.15), proposed. Trigger (a) fires: a session-state contract section with a handoff index, and a home for organization facts. Trigger (b) fires: the plan carries D-class decisions. Cross-cutting does not fire: two of the six rule-defining surfaces, no stage file, no dependency edge. Posture: engagement density Standard, Stage 9 depth Deep, Stage 5 bias ALL, Stage 13 window 30-day. The operator renders the class at Stage 9.

## Operator Decisions and Hub Determinations

### Milestone readiness (before Stage 4), 2026-12-17

| ID | Decision | Outcome |
|---|---|---|
| D-1 | Start while `organization-protection-and-placement` is merged but not closed out | Waived; start now |
| D-2 | #9300's premise had moved | Narrowed to tracker blocks and the shipped per-block `organization` key; schedules are out of scope |
| D-3 | Card evidence was push-dominant | The refinements were applied and the operator's attestation added to all four cards |
| D-4 | Size above the band | Kept whole, with an Override |
| R2-1 | Size recounted at the largest open option | Override re-confirmed on the new basis |
| HD-R1 to HD-R3 | #9298 sized by search; the third run was scoped to one group; the seventeen refinements carried into Stages 4 and 5 | Recorded by rule |

### Stage 4 plan approval, 2026-12-17

| ID | Decision | Outcome |
|---|---|---|
| D-PLAN | The Stage 4 plan, its sequence, its Card Adjustments and the Parallelization Map refresh | Approved by standing authorization |
| HD-S4-1 | #9300 is L | No scope change owed |
| HD-S4-2 | Version mode | `versioned`; the claim binds the number |
| HD-S4-3 | `OPERATIONS.md` limbs | The spoke's exact diff is staged, the operator approves it, the hub makes the edit |
| HD-S4-4 | Claim check at Stage 12 | The dry run is compared with the remote tags; the remote wins |

### Stage 5, 2026-12-17

| ID | Decision | Outcome |
|---|---|---|
| S5-1 | Where an organization's home may sit | An `owned_paths` entry under `projects/`. An organization with none has no home and keeps today's shared behaviour |
| S5-2 | #9297's size once every choice was settled | Kept whole; the release restated as 40 raw / 46 effective; #9298 relabelled L |
| HD-S5-1 | Layout and home rule | `<home>/_config/HANDOFF.md`, `<home>/_config/CORRECTIONS.md`, `<home>/organization-facts/<note>`. The rule is stated once in `memory-architecture.md` and computed once by `organization_home()`: the first entry under `projects/` of the chain head, otherwise of the newest predecessor that declares one. Refused: a home in the platform repository, a home that does not resolve at R1 to its own organization, an entry equal to or containing `projects/_config/` |
| HD-S5-2 | Tests | One shared corpus test, created by #9297; fixture arms in their own suites; no issue numbers in arm names |
| HD-S5-3 | Layer | An organization home and its contents are Layer 2 (narrowed by HD-S5-9) |
| HD-S5-4 | Cross-domain reads | A platform-engineering session reads no organization-scoped file |
| HD-S5-5 | Checks | No `deploy.sh` check in this milestone |
| HD-S5-6 | Cross-design contradictions | Thirteen settled: one read-order sentence, root classes as sets, serial edits, one fresh-deploy reading; the organization-record validator is outside every card |
| HD-S5-7 | The neighbouring write-guard milestone | A short notice; no guard change |
| HD-S5-8 | The designs' own Card Adjustments | Carried where they agree with these decisions, dropped where they conflict |
| HD-S5-9 | Classification | No new Classification Rule clause: a home under `projects/` is already Layer 2. The placement standard carries the register row |
| HD-S5-10 | Findings held, not filed | ADR-172's ratification beat; the suite-selection map's gap; the organization-record validator |
| HD-S5-11 | The harness V1 follow-up | Watched, not folded in; V1's parsing is unchanged |

### Phase A6.5 and the Collective Review, 2026-12-17

| ID | Decision | Outcome |
|---|---|---|
| A65-Q1 | Two or more organizations, one without a home | The split waits. Until every active organization has a home, `SESSION_STATE.md` stays the shared handoff with no stop, and `--check` and `--served` name the organizations without one |
| A65-Q2 | The weekly-status-rollup detector had no criterion | #9298 gains AC-5 |
| A65-Q3 | `organization_home()` in the documented binding API | `docs/module-apis.md` joins #9297 |
| HD-A65-1 | One or fewer organizations | No home exists, `organization_home()` returns none, and no surface reads or writes an organization file |
| HD-A65-2 | Platform sessions | Excluded positively: "operations-rooted sessions only", with one shared corpus arm |
| HD-A65-3 | One home computation | `organization_home()` is the only one |
| HD-A65-4 | Stops | The corrections read stops on the same resolver answers as the handoff read |
| HD-A65-5 | Finding `organization-facts/` | The charter's Organization-scoped row and the read order name it; it stays operator-write-only; a durable organization fact is routed there, not to memory |
| HD-A65-6 | #9300's record type | Config edits are their own record type on the harness plan |
| HD-A65-7 | The split | Partitioned by project: the preview lists each mentioned project with its organization, and `--apply` routes per-project blocks or refuses while any mentioned project resolves to another organization. The runbook adds an operator-run removal of the archive |
| HD-A65-8 | #9298 graduation and expiry | Text-only remedy carried; the cross-organization mechanism declined |
| HD-A65-9 | Minor findings | Text-only remedies carried, scope-adding ones declined, two held as intake candidates |
| Scope lock | The four cards as they read after the review | #9297 XL, 16 points, 32 surfaces; #9298 L, 8, 15; #9299 L, 8, 13; #9300 L, 8, 11. Total 40 raw / 46 effective. Packages are not counted as surfaces. Clarified: once every active organization has a home and the split has not run, the stop that names the split applies |

## Deviation Log

| # | Stage | Deviation | Authority |
|---|---|---|---|
| DEV-1 | 10, 11 | Stage 10 and Stage 11 were skip-closed: compressed for a git-native release, where the pull request diff is the dry run and git history is the snapshot | Stage 4 plan |
| DEV-2 | 4 | The file-contention rows of the milestone's Parallelization Map were re-derived at Stage 4 | D-PLAN |
| DEV-3 | 5 | The size was restated from 48 raw / 55 effective to 40 raw / 46 effective, with the Override re-confirmed | S5-2 |
| DEV-4 | 6 | The operator paused the run on 2026-12-17 (Thursday) for usage pacing, and it resumed on 2026-12-22 (Tuesday, UTC). `main` moved from `9b4fb863a` to `25f17a880` in between, with no change to the approved scope | Operator |
| DEV-5 | 5 | Watch line: the migration harness's V1 check reads a column-0 protection entry as a frontmatter key. That is an approved, unfiled follow-up of milestone `organization-protection-and-placement`; it lands on a file #9299 and #9300 edit, and it is not in this scope | HD-S5-11 |
| DEV-6 | 6 | The matrix and the criteria rows are transcribed from the four card bodies as they read at the scope lock, not from the Stage 4 matrix, whose globs and conditional rows Stage 5 settled | Slot 1, minor adjustment |
| DEV-7 | 6 | The `ppm-agent`, `release-executor` and `comms-writer` packages are not rebuilt in slot 1. The builder's packager imports PyYAML, and the session was launched with Python's user site switched off, which is where this machine holds it. The hub rebuilds them before the pull request opens; until then the package-freshness gate reads them stale | Slot 1, held step |
| DEV-8 | 6 | The corpus test's `operations_session_steps` arm fails on the branch until the hub applies the approved `OPERATIONS.md` diff. It passes on a copy of the tree with the diff applied | Slot 1, by design of the Tier-0 path |
| DEV-9 | 6 | The `weekly-status-rollup` package is not rebuilt in slot 2, for the reason in DEV-7. The hub rebuilds it with the others after the last slot | Slot 2, held step |
| DEV-10 | 6 | Two more corpus arms, `corrections_scopes_population` and `operations_corrections_protocol`, fail on the branch until the hub applies slot 2's `OPERATIONS.md` diff. Every arm passes on a copy of the tree with both slots' diffs applied | Slot 2, by design of the Tier-0 path |
| DEV-11 | 6 | The operator approved both `OPERATIONS.md` diffs and the hub applied them in one commit. Slot 3 merged that commit, and the arms of DEV-8 and DEV-10 pass on the branch from then on | Slot 3, the branch's one expected hub commit |
| DEV-12 | 6 | A relocation names its home and its destination relative to the projects folder, not to the workspace folder as the Stage 5 design had it. The harness's copies, journal and rollback already work on paths of that form, so the design's third snapshot, of the facts folder, is not needed: the projects-folder snapshot covers it | Slot 3, minor adjustment |
| DEV-13 | 6 | `test_migration_harness.py` takes about 30 seconds on the build machine, up from about 10. Each new behaviour runs the real command line against a planted copy, in parallel. The CI job that runs it sets no time limit | Slot 3, for the CI-time watch |
| DEV-14 | 6 | The served-tracker filter, `tracker_config_emit_served`, was pushed before its tests. The build session's permission check refused the step that added the `consumer_tracker_*` arms to `test_resolve_run_organization.py`, and the slot stopped there. The operator then approved that step. The nine arms were added, each was seen failing on broken copies of the reader and passing on the real one, and the function needed no change | Slot 4, resolved by operator approval, 2026-12-22 |
| DEV-15 | 6 | A tracker's key is a `ConfigEdit` on the plan, not a plain change as the Stage 5 design had it, following slot 3's relocation record. The harness refuses a plain change of this class. Each write class names a set of root classes, and this one names the projects folder for its journal and lock alone | Slot 4, by hub determination |
| DEV-16 | 6 | The design expected the run to restore `operator.toml` when another writer's byte lands in it before the check. Every other class leaves such an edit as found and reports it, so this one does too. A wrong write of the run's own is restored. Both cases have an arm | Slot 4 |
| DEV-17 | 6 | The rule for `[trackers].default_id` at two or more organizations is held, so neither the template nor the configuration reference states it | Slot 4, by hub determination |
| DEV-18 | 6 | `test_migration_harness.py` takes about 80 seconds on the build machine, up from about 30, for 12 new arms and their 43 planted breaks. The CI job that runs it sets no time limit | Slot 4, for the CI-time watch |
| DEV-19 | 6 | The operator config schema check did not run locally: the script allowlist holds no row for `check-operator-toml-schema.sh`. CI runs it. The template's uncommented lines are the same as before the slot | Slot 4, CI only |
| DEV-20 | 6 | V1 for the tracker class removes the planned lines from the new file and compares the rest with the copy. The first form compared the file with the writer's own output, so it could not catch the writer's mistake | Slot 4 |
| DEV-21 | 6 | The harness work was pushed before the filter, the reverse of the planned slice order, because the filter's test step was refused | Slot 4 |
| DEV-22 | 6 | The hub rebuilt the `ppm-agent`, `release-executor`, `comms-writer` and `weekly-status-rollup` packages once, after the last slot. The freshness check named those four before the rebuild and none after it. DEV-7 and DEV-9 are settled | Hub, held step done |
| DEV-23 | 7 | Dev Testing pass 1 failed #9297 on one Blocker and returned smaller findings on the other cards. Engineering fixed them together, in one commit per card's group of findings, so that the branch's checks run again only once. The iteration's comment on #9719 lists each finding with its red and green runs | Dev Testing, iteration 1 |
| DEV-24 | 7 | Dev Testing pass 2 failed #9297 on the same Blocker: the one-time split still missed some project names that a plain search finds. It returned one Major on #9299, where an edit during a run could make the run take the wrong line out of `MEMORY.md`, and smaller findings on #9298, #9299 and #9300. Engineering fixed them on one local branch, so that the branch's checks run again only once. The iteration's own comment on #9719 lists each finding with its red and green runs | Dev Testing, iteration 2 |
| DEV-25 | 7 | Another release claimed v7.03, so `weekly-status-rollup` and `release-executor` now carry v7.04, the next free minor version by the claim tool's dry run and the remote tags. The hub rebuilds both packages when it takes in the iteration's commits | Dev Testing, iteration 2, and the hub for the packages |
| DEV-26 | 7 | Dev Testing pass 3 found no Blocker or Major in the work. It failed #9298 only because three commits of v7.03 release records had reached `main` during the pass. Three passes is the limit, so the operator was asked and authorized one more short round. It takes in `main` and three small findings: two on #9297, for a superscript, fraction or circled number that touches a project name and for three missing test cases, and one on #9299, for two stop messages of the migration harness that did not say how to recover. The iteration's own comment on #9719 lists each finding with its red and green runs | Operator, one more round; Dev Testing, iteration 3 |
| DEV-27 | 7 | One more small fix, on #9297, before the push. After the handoff split, when an Organization record is missing or cannot be read, or the workspace goes back to one organization, `SESSION_STATE.md` is still the index, and the tool named it as the handoff with no warning. Every mode of the tool now refuses there, writes nothing and says what to do, also when the organization that stays has no handoff yet. A session that cannot run the tool tells the index from a handoff by its first line. This is past the round DEV-26 describes, so the operator was asked and authorized this change and no other. The iteration's own comment on #9719 lists the finding with its red and green runs | Operator, one more fix; Dev Testing, iteration 4 |
| DEV-28 | 7 | The first CI run on the tested head failed one required check. The operator-memory-reference gate read a made-up project name in `test_build_handoff_index.py` as the name of a private memory file. The sample name was changed and tests the same thing; no tool changed. The same push after it adds this plan's GO baseline and the follow-ups below | The hub, from CI |
| DEV-29 | 8 | QA passed and found one Major defect, in a new test, and three Minor ones. The fix rounds were used up, so the operator was asked and authorized one more, for these four and no other. The `--deployed` option of two tests wrote fixture files into the workspace it was given; it now builds them in a temporary folder. With two or more organizations, the weekly roll-up put a recurring correction in Section 3, which leadership reads; it now goes to the operator, outside the document. The organizations guide now says to move a changed home's handoff and corrections too, and the configuration reference gives the order for keying trackers of two organizations. The same round corrects the Change Description, which said that nothing changes with one organization or none. The two tests gain one arm each, the roll-up's arm gains six planted texts, and each guide's words were followed on synthetic data. The iteration's own comment on #9724 lists each finding with its red and green runs | Operator, one more round; QA, then Dev Testing, iteration 5 |
| DEV-30 | 8 | Another release claimed v7.04, so `weekly-status-rollup` and `release-executor` now carry v7.05, the next free minor version by the claim tool's dry run and the remote tags. Both packages are rebuilt with them. `main` was merged in at `eb12a14a8`, the commit the `v7.04` tag names | The hub, before the second QA pass |

## Release Follow-Ups (held for the filing step)

- ADR-172's ratification beat, which no open milestone carries.
- The runtime suite-selection map does not select Python tests under `core/deploy/tests/`.
- The organization-record validator accepts an owned path that covers `projects/_config/`.
- `OPERATIONS.md`: the gap between Rule 3 and the Pattern Review steps.
- The frontmatter stamper reads files in an organization home's `_config/` and `organization-facts/` folders as orphans.
- No operator command sets `owned_paths` on an existing Organization record, so the runbook in `docs/organizations.md` documents a hand edit as its one exception. `add-organization.py`'s adopt form could accept the field.
- The one-time handoff split misses a project name that itself holds a raised character when another raised character touches it.
- `add-organization.py --migrate-protection` does not say how to recover from an interrupted run, and one stop message of the migration harness does not say to save a later edit first.
- With one organization, the handoff tool does not recognize an index that was saved again with a byte-order mark, a leading blank or another encoding.
- `OPERATIONS.md`, session-start check (c), does not mention the case where `SESSION_STATE.md` is still the index.
- `weekly-status-rollup` cites a "two-pass heuristic" that the decision discipline does not describe.
- When `weekly-status-rollup` stops before its approval checkpoint, it does not say where the recurrence report goes.
- When an organization's correction graduates, its text is archived to a record that every organization shares, outside that organization's home.
- Changing an organization's home: the guide does not cover a new home that does not exist yet or already has a `_config/`, and nothing reports a facts, corrections or handoff folder left outside every current home.
- When the path resolver refuses an organization's home, its message does not say what is wrong or point to `owned_paths`.
- `operational-artifact-inventory.md` § 11 says that an unknown `--org` "reads no handoff"; it is served none, and the session writes none.
- No script-allowlist row covers the operator config schema check, so a session cannot run it before a push.

## Verification Evidence

### Engineering Commit 0

- **Audit date:** `${AUDIT_DATE_UTC}` = 2026-12-22 (Tuesday), from `date -u`, resolved once.
- **Base:** the release branch and `origin/main` were both `25f17a880` after the fetch, so no merge was needed.
- **Version re-verify:** `claim-version.sh --dry-run --bump minor` at `25f17a880` returned `v7.03`; `git ls-remote --tags origin 'v*'` read 257 version tags, the highest `v7.02`. The two agree. The bump value was a probe input and records no choice.
- **Stamp manifest:** `claim-version.sh --verify-stamp context-surfaces-scope-by-organization` exited 0 before the commit.
- **Cross-issue lint:** `verify-release-plan.sh --ciac-lint` exited 0: declared 4, declared-deferral 4, flagged 0.
- **Plan verification:** `verify-release-plan.sh` read 31 records: 4 PASS, 5 FAIL, 22 SKIP, 0 ERROR. The five FAILs are the five `add` rows, none of them delivered before the commit; each turns green when its slot delivers the file.
- **Decision-record numbering:** N/A. The release adds no decision record.

### Slot 1: #9297

Every arm below was seen failing before it was seen passing, except the install-suite arm, which runs on CI only. "Base" is the tree at `25f17a880`.

| Behaviour | Arm | Red | Green |
|---|---|---|---|
| The path resolver computes an organization's home and refuses a path that is not one | three arms of `test_resolve_path_organization.py` | 36 of 39, function absent | 39 of 39 |
| The index, its four states, the one-time split and the served answer | `test_build_handoff_index.py` | 0 of 18, tool absent | 19 of 19 |
| A deployed charter names the tool, and the tool answers | the same suite's `reader` arm and its `--deployed` mode | exit 1 on the base charter | exit 0 on the branch charter |
| The contract, the read order, the answers and the home rule | five arms of `test_context_surfaces_corpus.py` | each fails on the base | pass |
| The reader inventory covers every hit of its own search | `shared_record_search` in the same suite | a planted reader with no row. The base passes, because its own inventory covers its own hits | pass |
| Platform sessions open no organization's handoff | `platform_sessions_open_no_handoff` | names all three surfaces on the base | pass |
| Release records leave the handoff | `release_records_leave_the_handoff` | names both surfaces on the base | pass |
| Artifact staleness is measured on the served handoff | `gap_detection_reads_the_served_handoff` | fails on the base | pass |
| The operations protocol's drift checks and session-end step use the served handoff | `operations_session_steps` | fails on the branch | passes with the staged diff applied to a copy |
| An installed workspace carries the read order | `[ac5-deployed-line]` in `test_install_end_to_end.sh` | the check it calls: exit 1 on a scaffold with the base charter | the same check: exit 0 with the branch charter. The arm itself is unproven until CI runs it |

- **Corpus test:** 9 of 10 arms pass on the branch; 10 of 10 pass on a copy with the `OPERATIONS.md` diff applied.
- **Tier-A artifacts:** the session handoff process flow and the session-state data flow are both in section 11 of `core/specs/operational-artifact-inventory.md`.
- **Runbook:** the "Take on a client" steps and the reverse were walked end to end on a synthetic workspace copy.
- **Generated outputs:** process catalog current, 487 of 487 citations resolve; self-test coverage reconciles clean; changed documents carry no broken link.
- **Plan verification:** 31 records: 8 PASS, 1 FAIL, 22 SKIP, 0 ERROR. The FAIL is `test_corrections_precedence.py`, a slot-2 file.
- **CI only:** `test_gate_efficacy_declarations.py`, the install suites, the hook harness, the canonical-structure check and the package-freshness gate. The gate-efficacy census was checked by reading: both new suites have an executor, and neither new step captures an exit status.

### Slot 2: #9298

Every arm below was seen failing before it was seen passing, except the install-suite arm, which runs on CI only. "Base" is the tree at `c46a147de`, where slot 1 ended.

| Behaviour | Arm | Red | Green |
|---|---|---|---|
| Every tracked text that lists corrections scopes names the organization scope or carries a written reason | `corrections_scopes_population` | on the base, names each two-scope text in eight files | with the staged diff applied to a copy; on the branch it names only the two `OPERATIONS.md` blocks |
| The contract, the charter and the inventory state one order, and when an organization's file is in use | `corrections_scope_contract` | fails on the base | pass |
| The graduation protocol covers three scopes | `operations_corrections_protocol` | fails on the branch | passes with the staged diff applied to a copy |
| One claim redirected differently at all three scopes resolves project, then organization, then platform-wide | `conflict` in `test_corrections_precedence.py` | fails on the base; each of five planted charters is read wrong | pass |
| With zero or one organization, before the split, or without a home, no organization corrections are read | `not_in_use` | fails on the base; a charter without the in-use clause opens a file the live one does not | pass |
| A new correction goes to the narrowest scope it holds for | `routing` | fails on the base | pass |
| The operations anchor gives the same order | `anchor` | fails on the base | pass |
| The weekly roll-up never groups across organizations, and proposes a recurrence to the served organization's file | `recurrence_stays_in_its_organization` | fails on the base; each of twelve planted texts is caught | pass |
| An installed workspace carries the precedence | `[ac4-deployed-line]` in `test_install_end_to_end.sh` | the check it calls: exit 1 on a scaffold with the base text | the same check: exit 0 with the branch text. The arm itself is unproven until CI runs it |

- **Corpus test:** 11 of 14 arms pass on the branch; 14 of 14 pass on a copy with both slots' `OPERATIONS.md` diffs applied.
- **Tier-A artifact:** the corrections data flow is in section 4 of `core/disciplines/memory-architecture.md`. It points at the inventory's section 11 for the answers instead of listing them a second time.
- **Runbook:** the one-time move and its undo were walked on a synthetic split workspace. After the move only the served organization's sessions follow the entry; after the undo the platform-wide file is byte-identical.
- **Skill edit:** `weekly-status-rollup` through `pmo-skill-editor` Mode A, version v7.03 at the slot, restamped v7.05.
- **Generated outputs:** process catalog current, 487 of 487 citations resolve; self-test coverage reconciles clean; changed documents carry no broken link.
- **Plan verification:** 31 records: 9 PASS, 0 FAIL, 22 SKIP, 0 ERROR.
- **CI only:** the install suites, `test_gate_efficacy_declarations.py`, `test_compose.py`, the hook harness, the canonical-structure check and the package-freshness gate.

### Slot 3: #9299

Every arm below was seen failing before it was seen passing. "Base" is the tree at `3ee6c1145`, where slot 2 ended. An arm of the harness suite runs the real command line, then runs one of its cases against a copy of the harness with one behaviour broken; the case must fail there by a wrong answer, not by a crash. A self-test arm was run in a broken copy the same way, by hand: a copy with nothing broken fails only `chain-head`, which needs a file outside the copied folder, so each red below is a failure beyond that one.

| Behaviour | Arm | Red | Green |
|---|---|---|---|
| The memory store is a root class of its own, and each class refuses the other's root | `mn_root_class`; self-test `memory-store-limb`, `limbs-mutually-exclusive` | six planted copies, one per refusal; three more for the self-test arms | pass |
| The dry run lists every note and classifies none | `mn_preview_lists_every_note` | four planted copies | pass |
| At one or fewer organizations no move is offered | `mn_one_organization` | a copy with no organization count offers one | pass |
| No move is offered until every active organization has a home, and the dry run names those without | `mn_every_active_organization_has_a_home` | a copy satisfied by one home; a copy that asks closed organizations too | pass |
| A note is refused when its organization, its name, its destination, its index line or its own owner key does not allow the move | `mn_refusals` | seven planted copies | pass |
| Only the named notes move, byte for byte, each with its index lines, and only on the digest of the store previewed | `mn_apply_moves_approved_only` | five planted copies | pass |
| Verify covers both roots | `mn_verify_spans_both_roots` | four planted copies, one per check | pass |
| The path resolver gives each destination to its organization by `owned_paths` | `mn_v4_resolves_r1` | a copy that does not ask it | pass |
| Rollback restores the store byte for byte and refuses over a later edit in either root | `mn_rollback_spans_both_roots` | three planted copies | pass |
| A run stopped after any write leaves every note's content in place, and rolls back clean | self-test `relocation-crash-order` | a copy that empties a note before its new file lands; a copy whose rollback leaves the moved file behind | pass, at each of five writes |
| A note edited after the preview, while the run holds its lock, is not moved | self-test `relocation-source-edited-mid-run` | a copy with no check before the write | pass |
| A failed ownership check restores both roots | self-test `relocation-v1-v4-restore` | a copy that keeps the run applied | pass |
| The harness admits a memory-note move only as a relocation, never as a plain change | self-test `relocation-digest-binds-approvals` | a copy without that refusal | pass |
| Every journal line of a move names the harness as its writer | `mn_apply_moves_approved_only` | a copy that writes another name | pass |
| The digest covers the approvals, and an index line shared with another note is never dropped | self-test `relocation-digest-binds-approvals`, `index-line-drop` | three planted copies | pass |
| A redacted run prints no note, organization, destination or linking note | `mn_run_redacted` | two broken copies loaded in place of the harness | pass |
| The plan API and the owner-key digest are as they were | `mn_api_v1_unchanged` | two broken copies loaded in place of the harness | pass |
| The placement table homes K2 values and K3 organization facts in the organization's home | `ka_placement_organization_home` | fails on the base; six planted texts | pass |
| The charter's workspace-owner section is the operator's identity line only | `template_workspace_owner_identity_only` | three planted texts; the base already passes | pass |
| The memory store is K5 only, and an organization's fact goes to its facts folder, which no agent writes | `organization_facts_leave_memory` | fails on the base; seven planted texts | pass |
| No text still homes K2 or K3 values in the charter, or an organization's accounts in memory | `organization_fact_home_restatements` | fails on the base; thirteen planted texts | pass |
| The authority note, the register row and the runbook match the harness | `memory_note_authority` | fails on the base; six planted texts | pass |

- **Suites:** `test_migration_harness.py` 29 of 29, 18 at the base; harness self-test 29 of 29, 22 at the base; `test_add_organization.py` 33 of 33, unchanged; corpus test 19 of 19.
- **Compatibility:** the harness's plan API is still version 1. One keying run, applied and rolled back by the base harness and by this one, gives the same digest, preview, output and journal lines. The V1 frontmatter comparison is byte-identical to the base.
- **Reader search:** the inventory's section 10 search reads 385 files and 29 hits, as before the slot. No new hit, so no new row.
- **Identity tokens:** the 8 files that carried the charter's role-title or organization token at the base still carry it. The corpus test now names both tokens too, in the arm that pins them.
- **Tier-A artifacts:** the memory-move process flow is in `docs/organizations.md`, the relocation record's data flow is in the harness docstring, and the knowledge-architecture concept model is refreshed in place.
- **Generated outputs:** process catalog current, 487 of 487 citations resolve; changed documents carry no broken link.
- **Skills:** none changed.
- **CI only:** the install suites, `test_compose.py`, the hook harness, the canonical-structure check and the package-freshness gate.

### Slot 4: #9300

AC-1, AC-2 and AC-3 are met. AC-2's arms came last, after the operator approved the step that adds them (DEV-14).

"Base" is the tree at `b0a17c4e7`, where the slot merged `main`. There the harness refuses both new flags as unrecognized. Each `cr_` arm runs the real command line, or the harness loaded by path, then runs one of its cases against a copy of the harness with one behaviour broken; the case must fail there by a wrong answer, not by a crash. All 43 planted breaks did. The self-test arms were run in broken copies by hand, where a copy with nothing broken fails only `chain-head`. Each `consumer_tracker_` arm feeds the resolver's real answers to a copy of the tracker reader at its deployed path, then to copies with one behaviour broken. A broken copy whose awk does not parse is refused, and all 33 gave a wrong answer.

| Behaviour | Arm | Red | Green |
|---|---|---|---|
| The preview writes nothing; the apply adds one line, on the digest of the config and the records previewed; the copy sits beside the file, the journal and lock under the projects folder | `cr_dry_run_apply_verify` | four planted copies | pass |
| The line lands inside its own block: a header alone, no final newline, CRLF, a quoted id, a comment that names the key, two trackers at once | `cr_line_lands_in_its_block` | four planted copies | pass |
| A key that is there stays: the same organization plans nothing, another one is refused | `cr_keyed_block_unchanged` | three planted copies | pass |
| An organization that is unknown, superseded, inactive or `neutral`, a tracker that is absent or repeated, and a file the reader cannot place are refused with no write | `cr_refusals` | eight planted copies | pass |
| A missing or failing tracker reader stops the plan | `cr_reader_missing` | two planted copies | pass |
| A config root is refused for each thing it must not be, and no root class admits another's root | `cr_root_class_refusals`; self-test `config-root-limb` | six planted copies; two more for the self-test arm | pass |
| The command line refuses each combination that names no one act | `cr_usage` | three planted copies | pass |
| Rollback restores the bytes and the mode, and refuses over a later edit | `cr_rollback_byte_for_byte` | three planted copies | pass |
| V1 judges the bytes and the reader's rows; it restores the run's own wrong write and leaves another writer's edit | `cr_v1_restores_on_unplanned_edit`; self-test `tracker-organization-v1` | three planted copies; two more for the self-test arm | pass |
| Verify covers the config, its copy and the projects folder, and no other file in the config folder | `cr_verify_reads_the_config` | two planted copies | pass |
| The edit is admitted only as a config edit, never as a plain change, and only as the harness derives it | `cr_plain_change_refused`; self-test `tracker-organization-authority` | two planted copies; three more for the self-test arm | pass |
| A redacted run prints no tracker, organization or path, and a refused write prints no machine path | `cr_run_redacted` | three planted copies | pass |
| Every example tracker in the template carries the key | `operator_config_tracker_blocks_keyed` | fails on the base; planted texts | pass |
| The template and the reference say when every tracker carries the key, and what the served read does without it | `operator_config_served_rule_stated` | fails on the base; three planted texts | pass |
| The template ships no live tracker | `operator_config_ships_no_live_trackers` | three planted texts; the base already passes | pass |
| The reference, the guide, the register, the tools list and the Check 85 remedy agree on the step and its flags | `tracker_key_step_stated` | fails on the base; seven planted texts | pass |
| The served read prints only the served organization's trackers, at each rung, while the existing emit still prints every block | `consumer_tracker_served_named` | five broken copies | pass |
| It prints none when a run must choose, exit 30, or at any other stop | `consumer_tracker_choose_none` | two broken copies | pass |
| At one organization or none it prints every block | `consumer_tracker_inert_all` | four broken copies | pass |
| Status 2 means that blocks exist and none carries the key, and nothing else | `consumer_tracker_unmigrated_status` | four broken copies | pass |
| A tracker keyed to a superseded id is served to its successor | `consumer_tracker_superseded_chain` | three broken copies | pass |
| A malformed answer, or one whose exit status does not fit it, prints nothing | `consumer_tracker_line_shape` | eight broken copies | pass |
| A missing, unreadable or trackerless file, an empty column, a shifted row and the default path | `consumer_tracker_file_edges` | four broken copies | pass |
| It prints no organization | `consumer_tracker_no_org_printed` | two broken copies | pass |
| The copy where the hook publish map deploys it answers as the tracked file does | `consumer_tracker_deployed_path` | one broken copy | pass |

- **Suites:** `test_migration_harness.py` 41 of 41, 29 at the base; harness self-test 32 of 32, 29 at the base; corpus test 23 of 23, 19 at the base; `test_resolve_run_organization.py` 70 of 70, 61 at the base. Unchanged: `test_add_organization.py` 33 of 33, the filing guard's suite 122 of 122.
- **Compatibility:** the harness's plan API is still version 1. One owner-key preview by the base harness and by this one gives the same text and digest. The V1 frontmatter comparison is byte-identical to the base. The tracker reader's program and its existing functions are unchanged, and no consumer calls the filter.
- **Where AC-2's arms run:** in `test_resolve_run_organization.py`, on a copy of the reader placed at its deployed destination inside the test. This is the named exception to reading a fresh deployment: the hook CI layout reaches neither the resolver nor its fixtures.
- **Reader search:** the inventory's section 10 search reads 385 files and 29 hits, as before the slot. No new hit, so no new row.
- **Tier-A artifact:** the served tracker read's data flow is in `docs/platform-config-reference.md`.
- **Generated outputs:** process catalog current, 487 of 487 citations resolve; changed documents carry no broken link.
- **Skills:** no skill file changed. The package builder's list of affected skills was not obtained: it printed nothing in several minutes and was stopped. `OPERATIONS.md`: no edit needed.
- **CI only:** the install suites, the hook harness, `deploy.sh --self-test`, the operator config schema check and the package-freshness gate.

## Deployment Execution Log

(Populated during Stage 12.)

## Change Description

**What changes for a person who works for two or more organizations.** Each organization keeps its own session handoff, corrections and facts, in a home folder of its own under the projects folder. A session reads those files only for the organization it serves. With one organization or none, a session reads what it read before, with two exceptions that hold at every count: platform release records stay out of the handoff, and an `--org` value that names no Organization record is served no handoff, and the session writes none.

| Card | What the platform does now | Where |
|---|---|---|
| #9297 | Keeps one handoff file per organization and generates an index of them. The split waits until every active organization has a home; until then the one shared handoff stays, and the tool names the organizations without a home | `core/deploy/tools/build-handoff-index.py`, `organization_home()` in the path resolver, the session-start read order |
| #9298 | Gives corrections three scopes: project over organization over platform-wide. The weekly roll-up never groups a recurrence across organizations | the memory contract, the charter, the operations anchor, `weekly-status-rollup` |
| #9299 | Homes an organization's facts in its own folder, outside the charter and the memory store. The migration harness moves only the memory notes the operator names, and can undo the move | the knowledge architecture, `core/deploy/tools/migration-harness.py` |
| #9300 | Adds a missing organization key to an existing tracker through the same harness, and provides a filter that prints only the served organization's trackers. No consumer calls the filter yet | `core/hooks/lib/tracker-config.sh`, the operator config template and reference |

**What an operator does after the deploy.** Nothing, with one organization or none. With two or more, `docs/organizations.md` has a runbook for each step: give each organization a home, split the handoff, move corrections, move facts, and key the trackers. Each harness step previews first, and nothing moves on its own.

**What this release does not do.** No hook stops a session from reading another organization's files; the rule is in the text the session follows. The scheduled corrections review still reads every active project's file, whatever its organization, and that is held as a follow-up.

**Operator-applied text.** The operator approved and applied the `core/governance/OPERATIONS.md` changes, five paragraphs in commit `d14d30a0f`.
