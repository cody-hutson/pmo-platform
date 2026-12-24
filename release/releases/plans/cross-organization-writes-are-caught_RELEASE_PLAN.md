---
title: Release Plan — cross-organization-writes-are-caught (a write guard, an at-rest sweep, and an owner on arrival)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump-class major with v8.00 provisional; minor, at the next free number, is proposed for the operator's Stage 9 call; the number binds only at the Stage 12 atomic claim)
milestone: cross-organization-writes-are-caught
release_class: novel
reversibility: CHEAP / Confidence HIGH for the code (one merge commit, reverted as a unit); organization keys the operator writes and sweep findings the operator accepts stay after a revert, by design
---
# Release Plan: cross-organization-writes-are-caught — one organization's names stay out of another's records

This file states the plan as it stands at Engineering Commit 0. It folds in the approved Stage 4 plan, both plan amendments and every operator decision to date. § Deviation Log lists each one with its comment id, so a reader needs no other document to run the release. Where a design detail is left to its Stage 5 comment, the comment id is given.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | major, the recorded determination, with `v8.00` as the provisional slot. **Minor, at the next free number, is proposed for the operator's Stage 9 call.** `v7.04` was claimed by another release on 2026-12-23, and `context-surfaces-scope-by-organization`, merged the same day, claims the next. On 2026-12-24 the next free minor is `v7.07`, and the three version labels carry it (DEV-93). § D-Version gives the basis for each |
| **Date Created** | 2026-12-22 (Tuesday, UTC). The Stage 4 plan it carries is dated 2026-12-17 (Thursday) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Approved. Stage 4 plan approved 2026-12-17; scope locked 2026-12-22 |
| **Branch** | `release/cross-organization-writes-are-caught` |
| **PR** | #9867, a draft until Stage 12 |
| **Milestone** | `cross-organization-writes-are-caught` (milestone 460, epic #9279) |

**Baseline pin:** `origin/main` = `25f17a8807750bbad1b14b74794ef892771c6571` (`25f17a880`). Every line number, count and "reads 0 today" in this file was read there. Stage 9 re-checks divergence against this pin.

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-17, domain: security }`

The release's subject is a security-class write guard and an at-rest disclosure sweep, so the matched domain file is `core/standards/domain-best-practices/security.md`.

## Summary

- **Scope.** Three cards, 40 raw points, 46 effective.
- **Order.** Commit 0, then W1 (#9290), W2 (#9291), W3 (#9292), W4 (reconcile). One branch, one pull request, one merge.
- **Operator gates left:** Stage 9 GO and Stage 12 Execute.
- **Three refusals are active at every organization count:** an agent edit of an Organization record's frontmatter; an agent's apply of the migration harness or the add-organization tool on the live projects folder, of the harness on the live operator config folder or memory store, or of a rollback on any folder; and an agent's reveal or accept of a sweep finding. One organization adds the `owner_org_id` rule. Everything else starts at two.

### Release Outcome Statement

**AFTER** — A security-class write guard catches one organization's names written into another's records as it happens; an at-rest sweep finds what the guard cannot see, against an accepted-findings baseline with redacted reports; new content enters under an organization and the document index carries its owner.

**BEFORE** — Nothing detects a write, file or inbox item that crosses from one organization into another.

**Actor(s):** Stage 6 engineering spokes; the hook suite and the deploy check.

**Success Indicator:** Planted cross-organization writes and shell-written files are caught; same-organization writes pass; the index filters by owner on the fixtures.

**Limb owners:** write guard → #9290 · at-rest sweep → #9291 · intake routing and index → #9292

## Scope

### Issues Included

| # | Issue | Title | Priority | Category | Labels |
|---|-------|-------|----------|----------|--------|
| 1 | #9290 | A security-class write guard catches one organization's names in another's records | P2 | story, governance | `size:XL`, `status: bundled`, `project:governance-hygiene`, `type:story` |
| 2 | #9291 | An at-rest sweep finds one organization's names in another's files | P2 | story, governance | `size:XL`, `status: bundled`, `project:governance-hygiene`, `type:story` |
| 3 | #9292 | New content enters under an organization | P2 | story, skills | `size:L`, `status: bundled`, `project:skill-suite`, `type:story` |

### Size

| Card | Surfaces | Criteria | Size | Points |
|---|---|---|---|---|
| #9290 | 34 + 1 | 8 | XL | 16 |
| #9291 | 27 | 6 | XL | 16 |
| #9292 | 15 | 5 | L | 8 |
| **Release** | | 19 | | **40 raw, 46 effective** (× 1.15, `novel`) |

A surface is one tracked file a card adds or edits by hand. Generated files are not counted. The "+ 1" is one test file whose edit is not expected; § Options that did not fire says why.

The operator accepted 27 + 1, 26 and 15 at the scope-lock. Five more surfaces were found afterwards, four for #9290 and one for #9291, and three joined #9290 at Stage 7. All are counted here (§ Surfaces found after the scope-lock). They change no criterion, size or point value. Four Overrides keep the bundle whole:

- **Size band (G3-15).** 46 effective points is above the 15 to 25 target. The Override covers any recount from 23 to 46, and this release sits at its top.
- **XL cards (G3-09).** #9290 and #9291 each stay one card.
- **Splitting predicate (G3-12 P3).** All three cards stay whole although each touches five or more files. #9290's eight criteria also meet the criteria limb of that predicate. The card stays one under the same Override, and the Stage 9 briefing names it.
- **Start condition.** The release started on milestone 3's merge, before that milestone's Stage 13 close. The condition attached to the waiver, reading milestone 3's follow-ups before the scope-lock, was met on 2026-12-22 (#9791 to #9796).

**No margin on #9292.** Fifteen surfaces is the ceiling of size L. One more makes it XL and returns to the operator. Scope is never trimmed to fit.

### Dependency Graph

Kahn's sort, priority first, then issue number.

#### Topologically Sorted Sequence

| Position | Issue | Priority | Status | Dependencies (in-release) | Edge Type |
|---|---|---|---|---|---|
| 1 | #9290 | P2 | bundled | (none, root) | — |
| 2 | #9291 | P2 | bundled | #9290 | DEPENDS_ON (soft, in-branch): it imports #9290's scan core and adds a row to #9290's operator-act table |
| 3 | #9292 | P2 | bundled | (none, root) | — |

#9290's criterion 3 and #9292's criterion 4 were designed together (CIAC-4). That is a shared decision, already settled, and not a build edge.

#### Artifact Relationship Graph

| Source | Type | Target | Direction | Derived from |
|---|---|---|---|---|
| #9291 | DEPENDS_ON | #9290 | #9291 → #9290 | card body, soft edge |
| #9290 | GENERATES | the guard, its test, its registry shard, both scan-core files, the mode template, the decision record | #9290 → 7 files | § File Change Matrix, `add` rows |
| #9291 | GENERATES | the sweep, its test, its standard | #9291 → 3 files | § File Change Matrix, `add` rows |
| #9292 | GENERATES | two test suites | #9292 → 2 files | § File Change Matrix, `add` rows |
| #9290 | BLOCKS | #9301, #9304 | this release → milestone `organizations-close-cleanly` | native dependency edges |

#### Tie-Breaker Trace

- After #9290 is placed, #9291 and #9292 are both ready at P2. The lower issue number goes first.

### File Change Matrix

One row per file and card. A file that two cards write appears once under each. Every path is literal, and each conditional row of the Stage 4 matrix is resolved here.

#### Counted surfaces

```
# release record, not counted
release/releases/plans/cross-organization-writes-are-caught_RELEASE_PLAN.md   add

# W1 #9290 write guard, required: 26
core/hooks/block-org-write-guard.sh                                           add
core/hooks/tests/block-org-write-guard.test.sh                                add
core/rules/bypass-mode-readiness/block-org-write-guard.md                     add
core/hooks/block-scope-segregation.sh                                         edit
core/hooks/tests/block-scope-segregation.test.sh                              edit
core/hooks/tests/setup-ci-layout.sh                                           edit
core/hooks/lib/scope-guard.sh                                                 edit
core/rules/bypass-mode-readiness/_header.md                                   edit
core/rules/bypass-mode-readiness/_cross-cutting.md                            edit
core/settings.json.template                                                   edit
core/deploy/deploy.sh                                                         edit
core/deploy/tests/test_generate_protection_needles.py                         edit
core/deploy/tests/test_refresh_hooks.sh                                       edit
core/deploy/tools/README.md                                                   edit
core/config/allowlists/script-execution-allowlist.txt                         edit
core/process-catalog/definitions/controls-register.tsv                        edit
core/specs/operational-artifact-inventory.md                                  edit
core/standards/rules-corpus-admission-standard.md                             edit
docs/module-apis.md                                                           edit
docs/organizations.md                                                         edit
docs/scripts/setup-workspace.sh                                               edit
release/skills/release-hub/references/spoke-launch.md                         edit
core/process-catalog/definitions/pack.json                                    edit
core/deploy/allowlists/skip-doc-frontmatter-check.txt                         edit
core/config/platform-config.toml.template                                     edit
docs/platform-config-reference.md                                             edit

# W1 #9290 fired options, promoted: 5
core/hooks/lib/org-scan.sh                                                    add
core/deploy/tools/org-scan.py                                                 add
core/hooks/.org-write-guard-mode.template                                     add
core/ADRs/ADR-253-organization-write-guard.md                                 add
core/ADRs/README.md                                                           edit

# W1 #9290 added at Stage 7: 3
core/deploy/tools/compose-portfolio.py                                        edit
core/standards/portfolio-writeback-contract.md                                edit
core/deploy/tests/test_rehome_hook_wiring.sh                                  edit

# W1 #9290 the "+ 1", not expected to fire
core/hooks/tests/ghsa-g9g6-primitive-fail-closed.test.sh                      edit   CONDITIONAL: one copy line, only if the reason given below stops holding

# W2 #9291 at-rest sweep, required: 27
core/deploy/tools/sweep-organization-crossings.py                             add
core/deploy/tools/tests/test_sweep_organization_crossings.py                  add
core/standards/organization-crossing-sweep.md                                 add
core/deploy/deploy.sh                                                         edit
core/deploy/lib-instance-path.sh                                              edit
core/deploy/tests/test_lib_instance_path.sh                                   edit
core/deploy/tests/test_warn_log_json_escape.sh                                edit
core/deploy/tools/resolve-path-organization.py                                edit
core/deploy/tools/tests/test_resolve_path_organization.py                     edit
core/deploy/tools/README.md                                                   edit
core/deploy/allowlists/selftest-coverage-manifest.txt                         edit
core/config/allowlists/script-execution-allowlist.txt                         edit
core/hooks/block-org-write-guard.sh                                           edit
core/hooks/tests/block-org-write-guard.test.sh                                edit
core/rules/bypass-mode-readiness/block-org-write-guard.md                     edit
core/process-catalog/definitions/controls-register.tsv                        edit
core/automations/registry.md                                                  edit
core/specs/operational-artifact-inventory.md                                  edit
core/standards/agent-handoff-framework.md                                     edit
core/standards/gate-efficacy-standard.md                                      edit
core/standards/instance-data-placement-standard.md                            edit
docs/module-apis.md                                                           edit
docs/organizations.md                                                         edit
docs/scripts/setup-workspace.sh                                               edit
update.sh                                                                     edit
core/process-catalog/definitions/pack.json                                    edit
.github/workflows/release-tooling-smoke.yml                                   edit

# W3 #9292 new content, required: 11
core/deploy/tools/tests/test_build_doc_index_owner.py                         add
core/deploy/tools/tests/test_person_keying.py                                 add
operations/skills/file-router/SKILL.md                                        edit
core/deploy/tools/build-doc-index.py                                          edit
core/schemas/sqlite-index-schema.md                                           edit
core/schemas/project-schema.md                                                edit
core/disciplines/people-coverage-graph.md                                     edit
core/specs/operational-artifact-inventory.md                                  edit
core/config/allowlists/script-execution-allowlist.txt                         edit
operations/templates/project-bins/_inbox/README.md                            edit
.github/workflows/release-tooling-smoke.yml                                   edit

# W3 #9292 fired options, promoted: 4
docs/organizations.md                                                         edit
operations/skills/project-initiator/SKILL.md                                  edit
operations/templates/people-graph-clarification-queue-template.md             edit
core/deploy/tools/README.md                                                   edit
```

| Card | Files added | Files edited | Surfaces |
|---|---|---|---|
| #9290 | 7 | 27 | 34, plus 1 not expected |
| #9291 | 3 | 24 | 27 |
| #9292 | 2 | 13 | 15 |

#### Surfaces found after the scope-lock

Found while this file was composed, and counted above. Each is needed to register the guard or the sweep, or to keep an existing list true. None adds behavior.

- **`core/process-catalog/definitions/pack.json`** (W1 and W2, one value) holds `highest_minted_id`, today `C-461`. The change that adds a control raises it. With one register row added and this value unchanged, `check-process-catalog.py` reports `R2 C-462 above the highest minted ID` and exits 1; the unchanged register reads 0 findings. W1 raises it to its last id, and W2 raises it again.
- **`core/deploy/allowlists/skip-doc-frontmatter-check.txt`** (W1, one row) lists the hook-registry shards by name, because a shard carries no frontmatter. Check 50 fails an unlisted one, and it enforces by default. With an existing shard's row removed, that shard is reported and the tool exits 1; with the row present it reads 0 findings.
- **`core/config/platform-config.toml.template`** (W1, a comment at L311 to L313) and **`docs/platform-config-reference.md`** (W1, § Security scope) each name every hook that always enforces while the master switch is off. The new guard is one, so both lists would be false without it. A search of the tracked tree for the full seven-hook list found these two, `_cross-cutting.md` and Check 60's `c60_secset`; the last two were already in the matrix.

Three more joined #9290 at Stage 7:

- **`core/deploy/tools/compose-portfolio.py`** and **`core/standards/portfolio-writeback-contract.md`** (§ 8.1 and § 8.2) are the shared record reader and its contract. The operator put the reader's correction in this release on 2026-12-22 (comment 7966446548 on #9697). Unlike the five above, these two change behavior: DEV-56.
- **`core/deploy/tests/test_rehome_hook_wiring.sh`** pins the list of hooks that are not re-homed. The guard is a new member, so the pin was wrong without it.

#### Options that did not fire

| Stage 4 option | Path | Why it does not fire |
|---|---|---|
| the "+ 1" | `core/hooks/tests/ghsa-g9g6-primitive-fail-closed.test.sh`, for #9290 | All seven of its filing-guard cases go to one tracker mapped as public. The hook reads the organizations, and so sources the new library, only for a private or an unmapped destination. W1 runs this one suite after the scan-core commit to confirm. If a case goes red, add the copy line; the accepted count already covers it. Since Stage 7 the hook also sources the library for a public destination when a needle list exists. The suite gives it none, and passes unchanged |
| MODE-FILE, second row | `core/standards/instance-data-placement-standard.md`, for #9290 | Placement row S-25 already covers hook mode files as a class. #9291 edits this file for its own reason |
| GUARD-ALLOWLIST | an allowlist file of the guard's own; none is created | The guard reuses `core/config/allowlists/scope-segregation-allowlist.txt` |
| STAMPER | `core/deploy/tools/stamp-node-frontmatter.py` | The index builder classifies archived and staged files in place and derives the owner, so nothing new is stamped |
| ROUTING-PATTERNS | `operations/skills/file-router/references/routing-patterns.md` | The organization step sits above every routing pattern, so that file stays true as written |
| PEOPLE-README | `operations/templates/operations-tiers/_pmo/people/README.md` | It already sends Person creation to the queue template, which holds the keying rule |

#### Generated files

Rebuilt in the commit that changes their source. Not counted.

```
# W1, from the registry shards
core/rules/bypass-mode-readiness.md                                           edit
# W1 and W2, from the controls register
core/process-catalog/views/controls-hook-rule.md                              edit
core/process-catalog/views/controls-hook-registration.md                      edit
core/process-catalog/views/controls-deploy-check.md                           edit
core/process-catalog/views/controls-overview.md                               edit
# W1, skill package
packages/release-hub.skill                                                    edit
packages/release-hub.skill.sha256                                             edit
# W3, skill packages
packages/file-router.skill                                                    edit
packages/file-router.skill.sha256                                             edit
packages/ppm-agent.skill                                                      edit
packages/ppm-agent.skill.sha256                                               edit
packages/project-initiator.skill                                              edit
packages/project-initiator.skill.sha256                                       edit
# W4, source-line pins the catalog tool moves when a cited line shifts
core/process-catalog/engineering-harness/bootstrap-workspace.md               edit
core/process-catalog/engineering-harness/check-backlog-hygiene.md             edit
core/process-catalog/engineering-harness/check-control-layer-registries.md    edit
core/process-catalog/engineering-harness/check-corpus-conventions.md          edit
core/process-catalog/engineering-harness/check-deployed-skill-parity.md       edit
core/process-catalog/engineering-harness/check-orchestration-surfaces.md      edit
core/process-catalog/engineering-harness/check-public-surface-hygiene.md      edit
core/process-catalog/engineering-harness/check-release-corpus-integrity.md    edit
core/process-catalog/engineering-harness/check-skill-corpus-integrity.md      edit
core/process-catalog/engineering-harness/check-workspace-config-surfaces.md   edit
core/process-catalog/engineering-harness/deploy-merged-changes.md             edit
core/process-catalog/engineering-harness/deploy-skill-artifacts.md            edit
core/process-catalog/engineering-harness/flip-gate-to-enforce.md              edit
core/process-catalog/engineering-harness/graduate-gate-modes.md               edit
core/process-catalog/engineering-harness/install-platform.md                  edit
core/process-catalog/engineering-harness/refresh-hook-bundle.md               edit
core/process-catalog/engineering-harness/regenerate-composition-surfaces.md   edit
core/process-catalog/engineering-harness/report-platform-health.md            edit
core/process-catalog/engineering-harness/review-warn-log-drains.md            edit
core/process-catalog/engineering-harness/route-scan-verdicts.md               edit
core/process-catalog/engineering-harness/run-check-probes.md                  edit
core/process-catalog/engineering-harness/run-check-suite.md                   edit
core/process-catalog/engineering-harness/run-required-subset.md               edit
core/process-catalog/engineering-harness/run-scheduled-audit.md               edit
core/process-catalog/engineering-harness/run-security-jobs.md                 edit
core/process-catalog/engineering-harness/run-security-scan.md                 edit
core/process-catalog/engineering-harness/run-single-check-probe.md            edit
core/process-catalog/engineering-harness/select-deploy-targets.md             edit
core/process-catalog/engineering-harness/trigger-post-merge-deploy.md         edit
core/process-catalog/engineering-harness/trigger-session-retro.md             edit
core/process-catalog/engineering-harness/update-platform.md                   edit
core/process-catalog/engineering-harness/verify-session-setup.md              edit
```

- **The four views** were observed, not predicted: a trial build with the 19 rows this release adds rewrote exactly these. `graph.json` and `views/structure.md`, which the cards name, did not change, because no catalog page changes what it depicts. If a build does rewrite either, commit it as generated and record it in § Deviation Log.
- **The 32 pages** are the most that can move: they hold 265 of the catalog's 487 source-line citations. A page whose cited lines do not shift stays untouched.

#### Read-only inputs

```
# read-only
core/ADRs/ADR-245-organization-boundary.md                                    read
core/schemas/entity-field-schemas.md                                          read
core/deploy/generate-protection-needles.py                                    read
core/deploy/tools/resolve-run-organization.py                                 read
# not edited, on purpose
core/deploy/tools/migration-harness.py                                        NOT EDITED
core/deploy/tools/stamp-node-frontmatter.py                                   NOT EDITED
core/hooks/block-autonomy-ceiling.sh                                          NOT EDITED
core/hooks/block-skill-direct-edit.sh                                         NOT EDITED
core/hooks/.mode.template                                                     NOT EDITED
core/hooks/tests/ghsa-xxjm-long-input-matchers.test.sh                        NOT EDITED
core/ADRs/ADR-243-portfolio-scoped-selection.md                               NOT EDITED
operations/skills/file-router/references/routing-patterns.md                  NOT EDITED
operations/templates/operations-tiers/_pmo/people/README.md                   NOT EDITED
```

The bodies of #9187, #358, #6436, #5845, #9305, #9306 and the cards of milestones 462 and 463 are not edited either.

#### Rules every new file follows

- **Script-execution allowlist.** Each new file that is run, not sourced, takes four rows: `[PMO_PLATFORM_ROOT]/<path>`, `[PMO_PLATFORM_ROOT]/.claude/worktrees/*/<path>`, `./<path>` and `<path>`. That covers `org-scan.py`, the sweep, the sweep's test and #9292's two tests. `org-scan.sh` is sourced, and hooks need no row.
- **CI pickup.** `core/hooks/tests/test-runner.sh` finds a hook suite by its file name. A Python suite runs only from an explicit step in the `closeout-smoke` job of `release-tooling-smoke.yml`.
- **Rules mirror.** `bypass-mode-readiness.md` is not in the mirrored rule set, so no mirror row is owed.

### File Contention Map

Inside the release this is commit order on one branch, never a merge conflict.

| File | Issues | Intent Mix | Severity | Recommendation |
|---|---|---|---|---|
| `core/specs/operational-artifact-inventory.md` | #9290, #9291, #9292 | edit×3 | MULTI-WAY | Each wave adds its rows. W4 re-runs the § 10 recipe once over the final tree |
| `docs/organizations.md` | #9290, #9291, #9292 | edit×3 | MULTI-WAY | W4 reconciles the three additions into one review procedure (CIAC-6) |
| `core/config/allowlists/script-execution-allowlist.txt` | #9290, #9291, #9292 | edit×3 | MULTI-WAY | Append in wave order. W4 sets the group count at L1205 and L1263, up from twenty-three |
| `core/deploy/tools/README.md` | #9290, #9291, #9292 | edit×3 | MULTI-WAY | Append in wave order |
| `core/hooks/block-org-write-guard.sh` | #9290, #9291 | add×1, edit×1 | BINARY | W1 lands the operator-act table with rule `-011`; W2 adds the `-012` row |
| `core/hooks/tests/block-org-write-guard.test.sh` | #9290, #9291 | add×1, edit×1 | BINARY | W2 adds the `[12-*]` arms |
| `core/rules/bypass-mode-readiness/block-org-write-guard.md` | #9290, #9291 | add×1, edit×1 | BINARY | W2 adds the `-012` row and its residual |
| `core/deploy/deploy.sh` | #9290, #9291 | edit×2 | BINARY | Separate regions: W1 edits Check 60's set and the hook publish set, W2 adds Check 86 and self-test group OX |
| `core/process-catalog/definitions/controls-register.tsv` | #9290, #9291 | edit×2 | BINARY | W1 takes the next 17 ids, W2 the next 2. `pack.json` follows each |
| `core/process-catalog/definitions/pack.json` | #9290, #9291 | edit×2 | BINARY | One value, raised in W1 and again in W2 |
| `docs/scripts/setup-workspace.sh` | #9290, #9291 | edit×2 | BINARY | Separate regions |
| `docs/module-apis.md` | #9290, #9291 | edit×2 | BINARY | Append in wave order |
| `.github/workflows/release-tooling-smoke.yml` | #9291, #9292 | edit×2 | BINARY | One step per suite, in wave order |

**Parse-quality:** 3 issues read from their live bodies · 0 deferred · 0 failed. No file has a delete intent.

**With other work.** Ordering only; no criterion or count changes. Whichever change lands second re-reads every line number, count and register id in the shared file.

| Other work | This release | Shared file | Handling |
|---|---|---|---|
| #9793 (open, no milestone) | #9290 | `core/hooks/block-scope-segregation.sh` | Second to land re-reads its lines |
| #9792 (open, no milestone) | #9290, #9291 | `core/deploy/deploy.sh` | Check 86 goes after Check 85's block and before the summary. #9792 extends Check 85 or takes the number after 86, so the positions do not collide |
| #9791 and #9792 (open, no milestone) | all three | `docs/organizations.md` | Second to land re-reads its lines. If #9791 ships later, it makes the roster step in #9292's keying hand-off redundant |
| `context-surfaces-scope-by-organization` (in flight) | all three | the files in § In-Flight Release Roster | Second to merge reconciles, and it expects ten conflicts. In `resolve-path-organization.py` both sides stay: that release adds `organization_home()`, #9291 adds `run_context()`, and `_self_test()` must run both releases' functions. `packages/ppm-agent.skill` is rebuilt, never merged by hand. After that merge, the guard and the sweep are tested on the per-organization handoff and corrections files it adds |
| `needle-pass-refuses-an-empty-needle-file` (merged, v7.02.1) | #9290, #9291 | `core/deploy/deploy.sh` | Reconciled in the sync of W1 |
| the same release | #9291 | `core/standards/gate-efficacy-standard.md` | Reconciled: both sides' rows stay |
| the same release | #9290 | `core/deploy/tests/test_generate_protection_needles.py` | It reads this test and does not edit it. Arm P-D asserts two substrings of `deploy.sh` that its change must keep. **W1's refactor keeps both of those assertions** |
| `bundle-doctrine-runs-from-evidence` (merged, v7.03) | #9291, W4 | `core/standards/gate-efficacy-standard.md`, three process-catalog pages, `packages/release-hub.skill` | Reconciled in the W4 sync: both sides' register rows stay, the pages take main's copy with their source lines resolved again, and the package is rebuilt |
| the same release | #9290 | the decision-record number | Main claimed 252, so the write guard's record is 253 |
| `plan-verifier-never-passes-unread-rows` (in flight) | none | none | No shared file. It adds a decision record too, so the second of the two to merge takes the next free number. If it merges first, this plan is graded again with its verifier before Stage 9 |
| `install-wires-what-it-ships` (#5750, not started) | #9291 | `update.sh`, `docs/scripts/setup-workspace.sh` | Merge order follows the coordinator |

#9794, #9795 and #9796 share no file with this release. The full map across open milestones is in the milestone description, § Parallelization Map. Its one hard edge is downstream: this release blocks `organizations-close-cleanly`.

### Cross-Milestone Dependency Validation

#### G3-07 Status

`PASS — 8 dependency edge(s) checked, 0 cross-milestone violations`

#### Violations

None.

#### Resolved Edges

| Edge | Notes |
|---|---|
| #9290 → #9286, #9288, #9289 | Done, shipped in v6.08 |
| #9291 → #9286, #9288 | Done, shipped in v6.08 |
| #9292 → #9288, #9293, #9284 | Done: #9288 in v6.08, #9293 in `readers-select-by-organization`, #9284 in `organization-data-adopts-safely` |

#### Registered Exceptions

None.

### Bundle Refresh State

- **Refresh trigger:** T4, the Stage 4 boundary.
- **Outcome path selected:** amend. The three cards and the milestone text were corrected; no card joined or left (composition change 0 %, theme preserved).
- **Decision recorded:** comment 7813301404 on #9689, § Card Adjustments. **Refresh-check date:** 2026-12-17.

### Exclusions

Not in this release, and why:

- **Turning any warning into a block.** The guard's fuzzy layer, its unassigned-record rule and Check 86 ship as warnings. Each flip is an operator decision after its shakedown.
- **Existing guards on other tools.** The Write and Edit guards still do not run on MultiEdit or NotebookEdit, and the other Bash hooks do not run on the terminal panel (risk R14). The terminal-panel half is filed at Stage 13.
- **file-router creating a Person (#6436).** It inherits #9292's keying rule when it lands.
- **Keyed `_pmo/` pages in the document index (#5845).** The index's owner column covers files inside a project.
- **Operator config outside the workspace root (#9300).** A named residual of both the guard and the sweep.
- **The filing-time block for a closed or archived organization (#9301, #9304).** Owned by `organizations-close-cleanly`.
- **The two causes behind #9292's residuals.** The per-run resolver's loose anchor rung, and a roster rule that nothing runs. Both are filed at Stage 13.

## Implementation Sequence

One branch, one pull request, one merge. Stage 6 runs in series: Commit 0, W1, W2, W3, W4. Each wave commits its own generated files.

### Commit 0: this plan

1. Commit this file at its repository path, with the decision record's placeholder token and the release-version token in place.
2. Before the commit, run the checks in § Commit-0 Version Re-Verify Record.
3. Re-read four values on `main`: Check 86 is still absent from `core/deploy/deploy.sh`; the last register id is still `C-461`; the next free decision-record number is still 252; both sibling heads are as § In-Flight Release Roster has them. A changed value is corrected here in the same commit.

### Rules the write guard enforces

W1 builds `-001` to `-011`. W2 adds `-012`. "Refuse" and "warn" are the shipped behavior. A warning becomes a refusal only when the operator flips the guard's own mode file.

| Rule | What it catches | Ships as | Active from |
|---|---|---|---|
| `BLOCK-ORG-WRITE-001` | An agent adds, changes or clears `owner_org_id` on a record in the projects folder | refuse | 1 organization |
| `BLOCK-ORG-WRITE-002` | A write into a closed or archived organization | refuse | 2 |
| `BLOCK-ORG-WRITE-003` | A high-confidence entry of another organization | refuse | 2 |
| `BLOCK-ORG-WRITE-004` | A fuzzy entry of another organization | warn | 2 |
| `BLOCK-ORG-WRITE-005` | Any entry at a neutral, unplaceable or unassigned destination | warn | 2 |
| `BLOCK-ORG-WRITE-006` | A write into an existing shared record that has no owner, or an ownerless create inside a project | warn | 2 |
| `BLOCK-ORG-WRITE-007` | A destination that cannot be placed; or the scan core or resolver cannot load | warn | 2; load failure from 1 |
| `BLOCK-ORG-WRITE-008` | An agent creates a shared record with no owner, of a kind the migration harness can key | refuse | 2 |
| `BLOCK-ORG-WRITE-009` | Any agent change to an Organization record's frontmatter, creation included | refuse | 0 |
| `BLOCK-ORG-WRITE-010` | A project's `portfolio_id` change that moves it to another organization | refuse | 2 |
| `BLOCK-ORG-WRITE-011` | An agent's apply of the migration harness or the add-organization tool on the live projects folder, of the harness on the live operator config folder or memory store, or of a rollback on any folder, through Bash or the terminal panel | refuse | 0 |
| `BLOCK-ORG-WRITE-012` | An agent call that names the sweep with a reveal or accept option | refuse | 0 |

- `-009` covers the whole frontmatter because ADR-245 item 1 lets only the add-organization tool create that record.
- `-011` reads agent tool calls. A test suite that runs the harness in a subprocess is not affected.
- ADR-245 item 8 says an unassigned destination fails closed. The new decision record amends that for existing ownerless records only.

### W1: Issue #9290, the write guard

**Files modified:** the W1 rows of § File Change Matrix.

**Change description:**

1. **Fixture and scan core, first commit.**
   - The parity fixture's `Readers` goes from six to N.
   - The organization scan leaves `block-scope-segregation.sh` for one Python module, `org-scan.py`, with a small sourced library, `org-scan.sh`, for the paths that need no fork. The existing hook then calls the module.
   - The six existing readers stay green through this commit.
   - The fixture's arm P-D keeps both of its `deploy.sh` assertions and gains a header-grammar row.
   - `match_lines` returns `[]` from a whole-text check when no entry occurs in the text. That is a contract, and its test must show that the line-by-line match is not entered. A test that reads only the return value cannot fail when the fast path is removed.
2. **The guard, its suite and its registry shard.** `_header.md` goes from "nine" to "ten" hooks, and its third "three" to "four". `_cross-cutting.md` L149, L168 and L279 go from "five" to "six", with rows added at L94 and L96. `rules-corpus-admission-standard.md` drops its "nine". The shard's row joins the frontmatter allowlist. The guard joins the always-enforce list in `platform-config.toml.template` and in `platform-config-reference.md`. The REFCASCADE token goes in the commit message.
3. **Settings template.** The guard is registered on six matchers: Write, Edit, MultiEdit, NotebookEdit, Bash and `mcp__terminal__run_in_terminal`. MultiEdit and NotebookEdit are new groups that hold this guard only.
4. **`deploy.sh`.** The guard joins Check 60's security set, `c60_secset`. The module, the library and the mode template join `hook_publish_set`.
5. **Install and CI layout.** `setup-ci-layout.sh` copies both scan-core files with `layout_put`, because a file copied another way is missing from the layout's checks. `setup-workspace.sh` installs them and the mode template. `test_refresh_hooks.sh` gains its arm.
6. **Controls register.** 17 rows: 11 rules and 6 registrations, `C-462` to `C-478` if the last id is still `C-461`. `highest_minted_id` is raised to match.
7. **Decision record and documents.** The decision record and its index row; inventory § 10; the guard and its warn-log review in `docs/organizations.md`; the residuals of #9290's fifth criterion in the guard's header; the comment-only edit in `scope-guard.sh`; and `spoke-launch.md` through a sanctioned targeted edit, with the release-hub package rebuilt.

**The suite must:**

- print a line of the form `Total: N  PASS: N  FAIL: N`;
- use only sandbox paths, because suites run in up to three parallel lanes, and carry no `# hook-harness: tail` marker;
- pass under Linux tools;
- read no clock in a graded arm. Latency is one line that starts `MEASURED:`.

**Do not edit** `core/hooks/tests/ghsa-xxjm-long-input-matchers.test.sh`. It drives both paths this refactor touches, so read its two results. The guard's own long-input arms are `[2-long]` and `[11-long]`.

**Acceptance criteria:** eight, graded in § Per-Issue Verification.

**Estimated complexity:** XL. **Dependencies:** none in the release.

### W2: Issue #9291, the at-rest sweep

**Files modified:** the W2 rows of § File Change Matrix.

**Change description:**

1. **`run_context` in the path resolver.** It gives the sweep every organization's owned paths and one run-scoped memo, so each file is placed once.
2. **The walk and placement.** The sweep reads every file under the projects root and each organization's owned paths, and counts what it leaves unread. The dispatcher places each file and hands each organization's pass its own files. It stops at 180 seconds and reports the files it did not reach.
3. **The passes.** Each active organization's files are compared with the others' entries, through the scan core's API and the set difference, whose known edge the sweep's header states. A separate protection spoke reads closed, neutral and unplaceable files. That spoke makes no resolver call, and `agent-handoff-framework.md` § 12 gains the sentence that allows it.
4. **Findings and baseline.**
   - Reports never carry the matched text.
   - An accepted finding is held as a digest. The digest's path drops the `Archive/` parent, so closing a project raises nothing again. A superseding Organization record does raise its findings again, and `organization-crossing-sweep.md` says so.
   - One organization's names in the program-wide corrections file are counted, not reported. The sweep's second residual names that file.
5. **Reveal and accept.** The hook row `-012` is the deciding test. The tool also refuses when it sees the agent-session marker; that is the fallback. Every admitted act is journaled.
6. **Check 86.** It goes after Check 85's block and before the summary, inside the same `DEPLOY_CHECK_MODE != off` condition as Checks 83 and 85. It is advisory, stays out of `--check-required-subset`, and does nothing below two organizations.
   - It starts no inline `--self-test`. W2 reads the gate-efficacy standard first. If that standard requires an inline probe, the probe stays and the block's comment names #9773.
   - Self-test group OX joins the tail of `cmd_self_test`.
7. **The baseline's home.** `setup-workspace.sh` and `update.sh` each create it from a function that runs after the path resolver is sourced and depends on that alone, not on `INSTANCE_DIR`.
8. **Registers and documents.** Two register rows, one for Check 86 and one for `-012`, with `highest_minted_id` raised again. In the gate-efficacy standard, insert from the bottom up: Version History after L707, the flip-decision row after L579, the coverage row after L417. The sweep's row goes after L32 of the automations registry, whose coverage check then prints 12 declared and 12 rows. The self-test manifest is regenerated, not typed.

**Acceptance criteria:** six, graded in § Per-Issue Verification.

**Estimated complexity:** XL. **Dependencies:** #9290's scan core and operator-act table, both from W1.

### W3: Issue #9292, new content

**Files modified:** the W3 rows of § File Change Matrix.

**Change description:**

1. **file-router `SKILL.md`,** through a sanctioned targeted edit.
   - Each item gets an owner from the resolver or is held as unassigned.
   - At resolver exit 30, an interactive run asks which organization it serves, then resolves each item with `--org <served> --project <destination>` in one call. Exit 33 holds the item for its own organization's run.
   - An item bound for no project is filed only when the per-path resolver names the served organization.
   - The unattended path is unchanged.
   - The text says that #6436 inherits the keying rule.
2. **project-initiator `SKILL.md`,** through a sanctioned targeted edit. At two or more organizations, Step 2b and Step D5 draft a System or Vendor page and hand the operator the create-and-key steps. The Portfolio move says that a move to another organization's portfolio is two acts the operator runs (ADR-245 item 6).
3. **`project-schema.md` § 7.** M2 follows the same rule. S2 and S3 hand the operator the Portfolio record and the operator's own Person.
4. **The `_inbox/` card** names the organization hold.
5. **The document index.** `build-doc-index.py` stores `owner_org_id` from the per-path resolver's answer, and NULL where that resolver cannot place the file. `--organization` serves only an organization the per-run resolver answers active for. The schema, the tools README and the inventory follow.
6. **The clarification queue template and `people-coverage-graph.md`.** Keying is four steps: save, key, add the roster entry, regenerate the protection list. The queue keeps its `unassigned` status until the Person is keyed.
7. **Two test suites,** each with four allowlist rows beside L1416–1435 and one step in `release-tooling-smoke.yml`.
8. **Packages.** `bash core/deploy/tools/build-skill-packages.sh file-router ppm-agent project-initiator`, then `bash core/deploy/deploy.sh --check-package-freshness`.

A skill's `version:` line follows `core/standards/version-field-semantics.md`. It never takes the release-version token.

**Acceptance criteria:** five, graded in § Per-Issue Verification.

**Estimated complexity:** L, with no margin. **Dependencies:** none in the release.

### W4: release-wide

1. Re-run inventory § 10's recipe once over the final tree.
2. Reconcile the three additions to `docs/organizations.md` into one review procedure.
3. Set the script-execution allowlist's group count at L1205 and L1263, up from twenty-three.
4. Rebuild the package of every skill touched.
5. Move the catalog's source-line pins with `python3 core/deploy/tools/build-process-catalog.py anchors resolve --write`, then run its `build`.
6. Run `bash core/deploy/deploy.sh --check-required-subset`.

### In every wave

- **Catalog pins.** A line inserted above a cited line turns the process-catalog citation gate red. `deploy.sh` alone holds 181 of the citations. Repair each wave with step 5 above; Stage 12 A.5.8 repeats it.
- **Workflow steps.** A step added to a job that can skip an already-tested tree needs that job's `steps.tested-tree` condition and a `timeout-minutes`. No planned step is in such a job.
- **Full suites run on CI only,** the hook harness and the install suite included.

### Agent-Editability Read

**Tier-0 floor:** `core/hooks/block-autonomy-ceiling.sh`, rule `BLOCK-AUTONOMY-001`. Its two path lists, L856–871 and L901–914, name `CLAUDE.md`, `OPERATIONS.md`, `RELEASE_PROTOCOL.md`, `.claude/settings.json`, `.claude/hooks/` and `.claude/rules/`. No path in the matrix is on either list. The template is `core/settings.json.template`, and the hooks are edited in `core/hooks/`.

**Skill gate:** `core/hooks/block-skill-direct-edit.sh`. It fires when three things hold:

1. the path matches `SKILL_SCOPE_RE` (L206), a `SKILL.md` or a `references/` file of a skill;
2. the skill carries `skill_discipline_migrated_v10_2: true`;
3. the path is not on the skill-editor exemption list.

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #9290 | `release/skills/release-hub/references/spoke-launch.md` | ∅ | 1 yes, 2 yes, 3 undetermined | sanctioned-session-required | sanctioned-session-required | sanctioned `pmo-skill-editor` targeted edit; package rebuilt |
| #9290 | the other rows | ∅ | ∅ | agent-editable | — | ordinary Engineering spoke |
| #9291 | all 27 rows | ∅ | ∅ | agent-editable | ordinary | ordinary Engineering spoke |
| #9292 | `operations/skills/file-router/SKILL.md` | ∅ | 1 yes, 2 yes, 3 undetermined | sanctioned-session-required | sanctioned-session-required | sanctioned targeted edit; package rebuilt |
| #9292 | `operations/skills/project-initiator/SKILL.md` | ∅ | 1 yes, 2 yes, 3 undetermined | sanctioned-session-required | — | sanctioned targeted edit; package rebuilt |
| #9292 | the other 13 rows | ∅ | ∅ | agent-editable | — | ordinary Engineering spoke |

Condition 3 is undetermined because the Stage 4 read of the exemption list was refused by `BLOCK-DESTRUCTIVE-022` and not retried. An undetermined condition takes the stricter class. The hook-bypass variable is never an execution path.

## Integration Points

Graded at Stage 8. INT-2 between #9290 and #9291 on the parity fixture is retired, because the sweep has no line matcher of its own.

| Point | Cards | What must hold | Graded by |
|---|---|---|---|
| INT-1 | #9290 × #9291 | The sweep imports `read_list`, `scan_set` and `match_lines`: once per organization per run, plus one every-organization set in the protection pass. It has no second line matcher. `read_list` replaced `tagged_entries` at Stage 7 and also says whether a header is malformed. Since then the scan core also offers `match_name`, which reads the names in a path, and `several_organizations`, which says whether more than one organization is shown | arm S-0; arms `[int1-value]`, `[int1-silent]`, `[int1-absent]`, `[int1-untagged]`, `[int1-malformed]`, `[int1-name]` |
| INT-6 | #9290 × #9292 | #9292's arms `ac4_*`, `fm1_*` and `fm4_*` run the harness with `--apply` on temporary roots, and stay green with the guard installed | `core/deploy/tools/tests/test_person_keying.py` |
| INT-7 | #9290 × #9292 | An agent that follows project-initiator's Portfolio move into another organization is refused by `-010`; within one organization the move is unchanged | arms `[10-rehome]` and `[10-same-org]`, and a read of the skill text |

**Points each card's design owns,** against work already merged:

- For #9290:
  - One header grammar in the generator, the scan core and Check 85.
  - Neutral entries never enter a cross-organization scan.
  - The scan core's verdict table covers every resolver exit code.
  - The scan core finds the resolver at its deployed path first.
  - The filing guard's behavior is unchanged but for two stated differences at two or more organizations: the case of an accented letter, and a name split by spacing or one line break (DEV-27).
  - The statements of `C-458` to `C-460` are unchanged.
- For #9292 (its own INT-1 to INT-5, as its addendum amends them):
  - The router's exit-code handling matches the merged resolver.
  - The harness's keying of a Person, System or Vendor page is not refused, and an agent's ownerless create of one is.
  - The router, the stored owner and the per-path resolver agree wherever that resolver can place the file.
  - The sweep reports a file it cannot place as a configuration finding, never a crossing.
  - The keying steps run unchanged against the merged harness and generator.

### Tier-A activated design artifacts

| Artifact path | Flow class | Trigger | Tier |
|---|---|---|---|
| `core/schemas/sqlite-index-schema.md` | Data flow | A new "Owner column data flow" table after the `files` definition | Tier A, new; graded at Stage 13 (G-CL6) by a body change of more than three lines |

file-router's organization block and the queue template's keying section are Tier C and are not activated.

## Risk Register

| # | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| R1 | **Size.** 46 effective points against a 15 to 25 target. #9292 sits at L's ceiling | High | Med | Four Overrides. A recount outside 23 to 46, or a sixteenth surface on #9292, returns to the operator. Scope is never trimmed to fit | Hub |
| R2 | **Hook latency.** The guard runs on every write | Med | Med | One fork per evaluated write; none at zero organizations. Stage 7 measures by hand: median at most 1.25 times the resolver's in the same run | W1, Stage 7 |
| R3 | **Sweep runtime.** Check 86 runs inside an already long check | Med | Med | Advisory; stops at 180 seconds; at most 120 seconds on the timing fixture; no walk below two organizations | W2, Stage 7 |
| R4 | **False refusals** by a floor-class hook | Med | High | Shared entries are excluded, fuzzy entries warn, and a warn-log review ships with a cadence. No existing dial is flipped | W1, Stage 7 |
| R5 | **Sweep noise.** The first run raises every historical match at once | High | Low | The accepted-findings baseline. The operator accepts by id from a terminal | W2 |
| R6 | **Version slot.** `v7.04` is taken, and other releases may claim the next numbers first | Med | Low | The Stage 12 claim is atomic. Compare the tool's answer with the remote's tags first; re-stamp after a lost claim | Stage 12 |
| R7 | **Decision-record number.** 252 went to another release, so the record is 253. `plan-verifier-never-passes-unread-rows` carries a new record too | Med | Low | Detect again at each sync and at Stage 12 A.5.7. A number taken on `main` after that is residual MF-1 of ADR-250 | Stage 12 |
| R8 | **Check number.** Other work may take 86 | Low | Low | Re-read its absence at Commit 0, in W2 and at Stage 12 | W2 |
| R9 | **file-router is shared with #6436** | Med | Med | The skill text says #6436 inherits the keying rule | W3 |
| R10 | **Refactoring a recent floor-class hook,** `block-scope-segregation.sh` | Med | High | The fixture-and-core commit lands first with the six existing readers green. The follow-ups of the milestone that built the hook were read before the scope-lock | W1 |
| R11 | **Stage 12 CI.** The macOS install suite takes about an hour plus its queue | High | Med | Plan the window. Marking a draft ready starts nothing; each push to a draft does. Disposition CodeQL alerts first. Never merge red | Stage 12 |
| R12 | **Composition Lock marker missing** from the milestone | — | — | Resolved: the marker is present | Hub |
| R13 | **The live protection list has no organization tags** until v6.08's post-deploy steps run | Med | Med | The guard and the sweep report an untagged list as such, never as clean. `docs/organizations.md` names the operator's steps | Operator, after deploy |
| R14 | **Matcher gap.** Existing guards do not run on MultiEdit, NotebookEdit or the terminal panel | Certain | Med | Out of scope here, stated in § Exclusions | Hub |
| R15 | **Count cascade.** "Nine" hooks becomes "ten" in the shards and the index built from them | Certain | Low | W1 updates the shards, rebuilds the index, and records the sweep's before and after counts | W1 |
| R16 | **The terminal-panel registration may not fire.** No design observed the app raising PreToolUse for `mcp__terminal__run_in_terminal`; the suite proves the rule, not the app | Med | Med | Observe one harmless call after the deploy. If the hook does not run, residual 10 covers the gap and the follow-up on that tool carries it | Stage 13 |

## Delivery Strategy

- **Implementation approach:** serial waves on one branch. Stages 5, 7 and 8 fan out per issue; Stage 6 does not.
- **Commit strategy:** Commit 0, then one or more commits per wave. Each wave's generated files go in its own commits. No commit message puts a closing word before an issue number.
- **Review approach:** the pull request diff, a Deep Stage 9 review, and the operator's GO.
- **Pull request.** No draft or ready pull request opens until current `origin/main` is merged into the branch and the coordinator has been told. The coordinator sets the merge order. Branch pushes are fine.
- **Deployment mechanism:** see § Operational Deployment Manifest. `deploy.sh --deploy` carries the skills. It does not carry the hooks.
- **Stacked-base cleanup posture:** N/A — one branch cut from `main`; nothing is stacked on it.
- **Do not edit:** ADR-243, and the issue bodies listed under § Read-only inputs.

## Stage Applicability Matrix

| Stage | #9290 | #9291 | #9292 | Note |
|---|---|---|---|---|
| 5 Solutioning | done | done | done | Ended with the scope-lock on 2026-12-22 |
| 6 Engineering | ✓ W1 | ✓ W2 | ✓ W3 | Serial. Sanctioned targeted edits in W1 and W3 |
| 7 Dev Testing | ✓ | ✓ | ✓ | Every arm goes red with its behavior removed |
| 8 QA | ✓ | ✓ | ✓ | A verdict per criterion, and the integration points |
| 9 Plan Review | ✓ Deep | ✓ Deep | ✓ Deep | The operator renders GO, the class and the bump |
| 10 Dry Run | compressed | compressed | compressed | No destructive step |
| 11 Snapshot | compressed | compressed | compressed | Git history is the snapshot |
| 12 Execute | ✓ | ✓ | ✓ | One merge, one atomic claim |
| 13 Close | ✓ | ✓ | ✓ | 30-day window |

### What each later stage also checks

**Stage 7**

- The sweep's timing fixture finishes in 120 seconds on the built `run_context`. Record with it the time of the `git ls-files` walk of an organization's own repository, which no design measured, and the placement time per file.
- Job times against today's. `Hook test harness (Linux)` is the tightest: 24.7 to 39.3 minutes today, against a limit of 60.

**Stage 8**

- All 19 criteria. New: #9290 AC-6 to AC-8, #9291 AC-5 and AC-6, #9292 AC-5. Reworded since Stage 4: #9290 AC-1, AC-3 and AC-5; #9291 AC-1, AC-2 and AC-4; #9292 AC-1, AC-2 and AC-4.
- Fourteen residuals in the guard's header (W2 added the thirteenth and Stage 7 the last) and five in the sweep's, each with a monitoring criterion.

**Stage 9**

- The cross-issue criteria.
- Both hook halves and `Hook harness phase join` green on the same run. After a red half, re-run the whole workflow, not one half. The install-regression verdict is not hook evidence.
- `main` has 26 required contexts.
- The briefing names #9290's eight criteria against the splitting predicate, the bump-class question, and the five surfaces added after the scope-lock.

**Stage 12**

- **Condition on the merge: the live-workspace check.** At the exact final head, before the operator is asked for Stage 12, the final record reader and the guards' organization comparison run once over the operator's live workspace. The run reads only and reports counts only. A changed count, a notice or a stop holds the merge. It comes before the merge and not before the deploy, because fast-forwarding the primary checkout starts the post-merge deploy hook, which installs the changed skills at once.
- B1.0: just before the merge, list what reached `main` since the last sync.
- B1.2, steps 5 to 7: read every push-triggered required check on the merge commit. That run takes about 50 minutes, so plan a second pass.
- A.5.7 re-detects the decision-record number. A.5.8 repeats the catalog pin repair.

**Stage 13: follow-ups to file**

- Register the other Bash hooks on the terminal-panel tool.
- Make the per-run resolver's anchor rung strict.
- Give the roster-regeneration rule something that runs it.
- Add the new guard to the shared long-input suite.

## Verification Plan

Every criterion has at least one suite arm that goes red when its behavior is removed. Stage 7 removes the behavior, sees red, and restores it. The criteria are the live card text at the scope-lock. A later change to one is a row in § Deviation Log.

Suites named below:

| Short name | File |
|---|---|
| guard suite | `core/hooks/tests/block-org-write-guard.test.sh` |
| parity fixture | `core/deploy/tests/test_generate_protection_needles.py` |
| sweep suite | `core/deploy/tools/tests/test_sweep_organization_crossings.py` |
| resolver suite | `core/deploy/tools/tests/test_resolve_path_organization.py` |
| instance-path suite | `core/deploy/tests/test_lib_instance_path.sh` |
| index suite | `core/deploy/tools/tests/test_build_doc_index_owner.py` |
| keying suite | `core/deploy/tools/tests/test_person_keying.py` |

### Per-Issue Verification

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #9290 | AC-1 | `grep -c -F 'MultiEdit' core/settings.json.template` at least 1 [READER-GRADED — Stage 8 also reads the NotebookEdit, Bash and terminal-panel groups, the guard's class in its registry shard, and its name in Check 60's security set; arm 1-matchers in the guard suite] | At least 1. It reads 0 on `25f17a880`; control, same command and file: `Write` reads 1 |
| #9290 | AC-2 | declared, verification deferred to the guard suite: arms 2-block, 2-warn-fuzzy, 2-enforce-fuzzy, 2-warn-neutral, 2-warn-unplaceable, 2-outside-root, 2-list-untagged, 2-pre-existing, 2-notebook, 2-inert, 2-long | A high-confidence entry of another organization is refused. Fuzzy entries, and hits at neutral or unplaceable destinations, warn and are logged |
| #9290 | AC-3 | declared, verification deferred to the guard suite: arms 3a, 3a-enforce, 3a-create, 3a-create-page, 3a-create-project-chain, 3a-create-system, 3a-create-inherited, 3a-create-anchor, 3a-create-one-org and the Portfolio create arm; 3b-closed, 3b-archived, 3b-active, 3b-one-org; 3c-add, 3c-change, 3c-clear, 3c-one-org; controls 3c-noop, 3c-quoted, 3c-empty, 3c-platform, 3c-zero-org | An agent's ownerless shared create is refused. A write into an existing ownerless record warns, and is refused under enforce. A closed or archived organization takes no write. An owner-key edit is refused |
| #9290 | AC-4 | declared, verification deferred to the parity fixture: arms S-1 to S-8 for the shared entry, with P-1 to P-4 and P-D still green for the six existing readers | A needle that two organizations share is excluded from the cross scan, and every reader agrees on every shared-entry case. Red with the exclusion removed |
| #9290 | AC-5 | declared, verification deferred to a Stage 8 read of the header of `core/hooks/block-org-write-guard.sh` and of `docs/organizations.md` | Fourteen residuals, each with a monitoring criterion. The warn-log review states its cadence: at the end of the three-day shakedown, at each Stage 13 close, and before any flip to enforce |
| #9290 | AC-6 | declared, verification deferred to the guard suite: arms 9-owned-paths, 9-list-item, 9-create, 9-create-zero, 9-near-miss, 9-one-org, 9-hand-close, 9-protection, controls 9-body, 9-portfolio-record; arms 10-rehome, 10-write, 10-multiedit, 10-clear, 10-unresolved, controls 10-same-org, 10-one-org, 10-create, 10-other-field | Any frontmatter change to an Organization record is refused at any count. A project's move to another organization is refused; a move inside one is allowed |
| #9290 | AC-7 | declared, verification deferred to the guard suite: arms 11-apply, 11-direct, 11-abs, 11-abbrev, 11-split, 11-nested, 11-rollback, 11-addorg, 11-case, 11-root-var, 11-root-rel, 11-root-cd, 11-root-anc, 11-root-desc, 11-out-session, 11-zero-org, 11-verify-apply, 11-module-missing, 11-sandbox-var, 11-terminal-panel, 11-long, and the 11-config, 11-memory, 11-settings, 11-root-relative and 11-rollback groups; controls 11-preview, 11-dry-run, 11-verify, 11-self-test, 11-sandbox, 11-tests, 11-read, 11-placeholder, 11-off, 11-bypass, 11-fork | An agent's apply on the live projects folder, operator config folder or memory store is refused in every listed spelling, and so is an applied rollback on any folder. Previews, verification, self-tests and other applies to scratch folders pass |
| #9290 | AC-8 | declared, verification deferred to the guard suite: arms 6-out-session-write, 6-out-session-key, 6-symlink, 6-case-variant, 6-dotdot, controls 6-out-out, 6-sibling | A session rooted outside the workspace that writes inside it is judged as an inside session. One that writes outside it is not |
| #9291 | AC-1 | `grep -c -E 'Check 86\b' core/deploy/deploy.sh` at least 1 [READER-GRADED — Stage 8 also reads the sweep's row in the automations registry; arms S-D1, S-D2, S-12 and S-14 in the sweep suite] | At least 1. It reads 0 on `25f17a880`; control, same command and file: `Check 85\b` reads 12 |
| #9291 | AC-2 | declared, verification deferred to the sweep suite: arms S-4, S-5, S-4t-pipe, S-4t-agent, S-4t-import, S-4t-abbrev, S-4t-operator, S-J1, the project-closure arm and the superseding-record arm; the provisioning arm for both scripts in the instance-path suite; arms 12-* in the guard suite, with the control 12-sed; 12-grep and 12-commit expect a refusal since DEV-89 | Accepted findings stay quiet. Closing a project raises none again, and a superseding Organization record does. No report carries matched text. An agent can neither reveal nor accept. Every admitted act is journaled |
| #9291 | AC-3 | declared, verification deferred to the sweep suite: arms S-3 and S-3m | A planted shell-written crossing is found. Red with the per-organization scan removed |
| #9291 | AC-4 | declared, verification deferred to the sweep suite, arms S-2, S-7 and S-8, and to a Stage 8 read of `docs/organizations.md` § Catching crossings | A clean run reports more than 0 files for each organization. Zero files, or an untagged list, reads NOT-EVALUATED. The review procedure ships |
| #9291 | AC-5 | declared, verification deferred to the sweep suite, arms S-W1, S-W2, S-W3, S-W4, S-T1 and S-T2, and to the resolver suite, arm R-CTX | Owned paths outside the projects root are walked, each file once. Every file and tree left unread is counted |
| #9291 | AC-6 | declared, verification deferred to the sweep suite: arms S-C1, S-N1, S-N2, S-N3, S-N4, S-M1, S-U1 and S-U2 | Closed, neutral and unplaceable files are scanned, and each class raises findings by its own rule |
| #9292 | AC-1 | declared, verification deferred to the index suite: arms ac1_block_present, ac1_run_level_inert, ac1_run_level_stop, ac1_run_level_only_active, ac1_placed_resolved, ac1_staging_resolved, ac1_new_subfolder_ancestor, ac1_placed_held, ac1_noproject_held, ac1_noproject_owned, ac1_noproject_closed_held, ac1_keyed_payload_rule, ac1_not_placed_section, ac1_never_writes_key and fm5_post_sweep_names_org_hold; the exit-30 question arm and the exit-33 hold arm | Each fixture item is filed under its owner or held. Both post-sweep statements name the hold |
| #9292 | AC-2 | `grep -c -F 'owner_org_id' core/schemas/sqlite-index-schema.md` at least 1 [READER-GRADED — Stage 8 also reads the index suite: arms ac2_schema_column, ac2_column_stored, ac2_filter_keeps_one_drops_one, ac2_filter_all_named_queries, ac2_flag_rejects_non_slug, ac2_unassigned_null, ac2_outside_project_null, ac2_inert_one_org, ac2_inert_zero_org, ac2_stop_null, ac2_update_file_parity, ac2_determinism; the fm2 and fm3 arms; and parity_router_index] | At least 1. It reads 0 on `25f17a880`; control, same command and file: `CREATE TABLE` reads 5 |
| #9292 | AC-3 | declared, verification deferred to the index suite: arms ac3_archive_in_place and ac3_staging_in_place | Archived and staged files are classified where they are |
| #9292 | AC-4 | declared, verification deferred to the keying suite: arms ac4_template_unassigned_status, ac4_template_keying_command, ac4_disposition_names_org, ac4_queue_keyed_via_harness, ac4_one_record_per_org, ac4_queue_held_unassigned, ac4_addorg_keyed, ac4_addorg_report_unassigned, fm1_keyed_person_in_org_block, fm1_control_no_regeneration, fm1_control_no_roster_entry and fm1_template_four_steps | A new Person is keyed through the harness, or held and reported. A keyed Person's name is in that organization's protection block |
| #9292 | AC-5 | declared, verification deferred to the keying suite, arms fm4_step2b_handoff_present, fm4_system_keyed_via_harness, fm4_vendor_keyed_via_harness, fm4_d5_follows_step2b and fm4_one_org_unchanged, and to a Stage 8 read of the S2, S3 and Portfolio-move sentences | At two or more organizations the skill drafts and hands over. At zero or one, its steps are unchanged |

`ac_baseline: { #9290: 8, #9291: 6, #9292: 5, read_at: 25f17a8807750bbad1b14b74794ef892771c6571 }`

Arms the guard suite also runs, for no single criterion: `[7-module-missing]`, `[7-resolver-missing]`, `[7-module-missing-key]`, `[L-1]` and the `int1` arms. `[L-2]` is the `MEASURED:` line and is not graded. The sweep suite also runs S-0, S-1, S-9, S-10, S-11, S-13, S-15, S-16 and S-17.

Six arms have no id in the designs and are named by what they do: the Portfolio create arm, the project-closure arm, the superseding-record arm, the provisioning arm, the exit-30 question arm and the exit-33 hold arm. The wave that writes one gives it an id.

### Release-Wide Assertions

Run by the Stage 9 reviewer on the merged state of the pull request.

| Assertion | Command | Expected |
|---|---|---|
| The guard is registered once per matcher | `grep -c -F '#block-org-write-guard.sh' core/process-catalog/definitions/controls-register.tsv` exactly 6 | One row per matcher. It reads 0 on `25f17a880` |
| The sweep's check is registered | `grep -c -F 'Check 86' core/process-catalog/definitions/controls-register.tsv` at least 1 | One row. It reads 0 on `25f17a880` |
| The operator-act row landed | `grep -c -F 'BLOCK-ORG-WRITE-012' core/hooks/block-org-write-guard.sh` at least 1 | The rule is there. The file does not exist on `25f17a880` |
| ADR-243 is untouched | `git diff --name-only origin/main...HEAD -- core/ADRs/ADR-243-portfolio-scoped-selection.md` | 0 lines |
| No shared dial is flipped | `git diff --name-only origin/main...HEAD -- core/hooks/.mode.template` | 0 lines |
| Control for the two rows above | `git diff --name-only origin/main...HEAD -- core/deploy/deploy.sh` | 1 line |

### Release-Level Verification

- **File Integrity**
  - [ ] Every `add` row of § File Change Matrix exists, and nothing outside the matrix changed
  - [ ] `python3 core/deploy/tools/check-process-catalog.py` reports no finding, and `build-process-catalog.py build --check` reports nothing differing
- **Content Correctness**
  - [ ] Each card's completion condition holds
  - [ ] The hook count reads "ten" wherever it read "nine"
- **Cross-Reference Validity**
  - [ ] `check-doc-links.py` and `check-release-links.py` report no broken link
  - [ ] No placeholder for the decision record's number is left after the number is final
- **Skill Invocation**
  - [ ] file-router and project-initiator load, and their packages match their sources
- **Output Contract Compliance**
  - [ ] The sweep's report follows the grammar in `core/standards/organization-crossing-sweep.md`
  - [ ] Every fixture and example uses synthetic names, such as Organization A and Example Client

## Cross-Issue Acceptance Criteria

- [ ] **CIAC-1 (#9290 × #9291 on `core/hooks/block-scope-segregation.sh`):** the organization scan set has one definition, in the scan core, which both hooks and the sweep consume, so the existing hook no longer defines its own copy. *Method:* `grep -c -E '^org_scan_set\(\)' core/hooks/block-scope-segregation.sh` expect 0. *Graded at Stage 9 QC3.5 on the merged PR.* Control: the same probe reads 1 on 25f17a880.
- [ ] **CIAC-2 (#9290 × #9291 on `core/process-catalog/definitions/controls-register.tsv`):** the guard and the sweep are each registered as controls, eleven rules from W1 and the twelfth from W2. *Method:* `grep -c -F 'BLOCK-ORG-WRITE-0' core/process-catalog/definitions/controls-register.tsv` at least 12. *Graded at Stage 9 QC3.5 on the merged PR.* Control: the same probe reads 0 on 25f17a880. The first two release-wide assertions complete it.
- [ ] **CIAC-3 (#9290 × #9291 on `core/deploy/tools/org-scan.py`):** one shared-entry rule serves every reader: the parity fixture grades the guard, and the sweep imports the scan core, names no list path and no parser of its own, and raises no finding on a value two organizations share. *Method:* declared, verification deferred to core/deploy/tests/test_generate_protection_needles.py, core/deploy/tools/tests/test_sweep_organization_crossings.py
- [ ] **CIAC-4 (#9290 × #9292 on the shared-record create path):** at two or more organizations an agent's create of an ownerless shared record is refused, a write into an existing ownerless record is on the dial and ships as a warning, and the operator's keying through the migration harness is not refused. *Method:* declared, verification deferred to #9290 AC-3, #9292 AC-4
- [ ] **CIAC-5 (#9291 × #9292 on new content filed under an organization):** content the router files under its owner is not reported as a crossing: the sweep reports one only when the per-path resolver names a different organization, and an unreadable answer is a configuration finding. *Method:* declared, verification deferred to #9291 AC-3, #9291 AC-6, #9292 AC-1
- [ ] **CIAC-6 (#9290 × #9291 × #9292 on `docs/organizations.md`):** one review procedure covers the guard's warn-log, the sweep's report and the unassigned holds, and every residual carries a monitoring criterion. *Method:* declared, verification deferred to docs/organizations.md

Lint result on this file: `CIAC-LINT-SUMMARY declared=6 parsed=6 clean=2 declared-deferral=4 flagged=0`

## Cross-PR Overlap Audit

### Baseline SHA

`25f17a8807750bbad1b14b74794ef892771c6571`

- **Merged since the Stage 4 pin** (`9b4fb863a`): 94 commits, 49 files. Every line number, count and id in this file was re-read at the baseline above.
- **Open pull requests at the baseline:** one, #9797, a Stage 13 close-out for v6.08. Its six files are release records, and none is in this release's matrix.

### In-Flight Release Roster

**Measured at:** `6ecc4f99f` · `2026-12-22T18:44:25Z` · **Population:** n=2 sibling(s)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `context-surfaces-scope-by-organization` | #9846, draft | `f0974e1c9` | `UNRESOLVABLE` | — | `UNRESOLVABLE` | 15, of which the ten marked * conflict: `.github/workflows/release-tooling-smoke.yml`*, `core/config/allowlists/script-execution-allowlist.txt`*, `core/deploy/allowlists/selftest-coverage-manifest.txt`, `core/deploy/deploy.sh`, `core/deploy/tools/README.md`*, `core/deploy/tools/resolve-path-organization.py`*, `core/deploy/tools/tests/test_resolve_path_organization.py`, `core/process-catalog/definitions/controls-register.tsv`, `core/specs/operational-artifact-inventory.md`*, `core/standards/instance-data-placement-standard.md`*, `docs/module-apis.md`*, `docs/organizations.md`*, `docs/platform-config-reference.md`, `packages/ppm-agent.skill`* and its hash* |
| `plan-verifier-never-passes-unread-rows` | — | `91788ca09` | `UNRESOLVABLE` | — | `UNRESOLVABLE` | none |

- Neither sibling's bump class is settled, so neither slot can be computed. `v7.03` is taken, so the next free minor is `v7.04`, for whichever release claims first.
- **Since that measurement (2026-12-23):** `framing-claims-carry-their-probe` merged and claimed `v7.04`. `context-surfaces-scope-by-organization` merged as `59373903f`, and this branch carries it. `plan-verifier-never-passes-unread-rows` is open as #9885.
- This table is a measurement, not a verdict. Stage 9 A6.6 measures again.

## Version, Class and Stamps

### D-Version

- **Mode:** `versioned`, trigger WV-1.
- **Recorded bump class: major,** provisional `v8.00`. `release/governance/RELEASE_PROTOCOL.md` § Bump-Class Guide has the row "Skill behavioral change (new mode, altered processing logic)", and #9292 alters how file-router processes an item.
- **Proposed for the operator's Stage 9 call: minor,** at the next free number. `v7.04` was claimed on 2026-12-23. The number is read from the remote's tags for the Stage 9 briefing, `v7.07` on 2026-12-24, and binds at the Stage 12 claim.
  - At zero or one organization, filing is unchanged.
  - At two or more, file-router adds an owner and a hold. It refuses no input it accepts today and removes no output field.
  - The operator took the same override, for the same row, in `readers-select-by-organization`.
  - What a reader should weigh against it: at two or more organizations the new guard refuses agent writes that pass today, and at any count it refuses the three acts named in § Summary.
- The number binds only at the Stage 12 atomic claim.

### Release Class

`novel`, multiplier 1.15, proposed. The operator renders it at Stage 9.

- **Why novel:** a new hook and a new tool, design decisions taken at Stage 5, and a new decision record.
- **Why not cross-cutting:** no pipeline stage file and no rule-defining surface changes, and there is one build edge inside the bundle.
- **What it sets:** a Deep Stage 9 review and a 30-day window after Stage 13.

### Stamp Manifest

| Surface | Token | Stamped by |
|---|---|---|
| This file, § Header, Version cell | the release-version token, once | `release/tools/claim-version.sh` at the Stage 12 claim |

No other file carries it, and no `--stamp-file` is passed. A skill's `version:` line is the skill's own version, and the claim tool refuses the token there. The placeholder for the decision record's number is separate: `release/tools/renumber-adr.py` owns it.

## Commit-0 Version Re-Verify Record

**Read while this file was composed,** 2026-12-22T03:53:07Z:

- `git ls-remote --heads origin main` → `25f17a8807750bbad1b14b74794ef892771c6571`, equal to the baseline pin.
- `git ls-remote --tags origin 'v*'` → 257 version tags, the highest `v7.02`. `v7.03` and `v8.00` are both free.
- Highest decision record on `main`: 251, so 252 is next.
- Last controls-register id: `C-461`. `Check 86` in `deploy.sh`: 0, against 12 for the control, `Check 85`.

**For Engineering Commit 0 to run.** Record each verdict in the Commit 0 comment on #9694. W1 copies them into § Verification Evidence.

| Step | Command | Pass |
|---|---|---|
| Next free version, both classes | `release/tools/claim-version.sh --dry-run --sha <HEAD> --bump major`, then `--bump minor` | `v8.00` and `v7.03`, and both agree with a fresh `git ls-remote --tags origin 'v*'`. The remote read wins if they differ |
| Stamp token | `release/tools/claim-version.sh --verify-stamp cross-organization-writes-are-caught` | exit 0 |
| Decision-record number | `python3 release/tools/renumber-adr.py --detect` | next free is 252 |
| Cross-issue lint | `bash release/tools/verify-release-plan.sh --ciac-lint` on this file | exit 0, none flagged |
| Plan links | `python3 release/tools/check-release-links.py --plan-depth-lint` | no finding for this file |
| Plan identity | `python3 core/deploy/tools/lint_release_corpus.py --check plan-identity` | no finding for this file |

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` | § Header, below the table |
| 2 | File Change Matrix | § Scope → File Change Matrix |
| 3 | Cross-issue criteria | § Cross-Issue Acceptance Criteria, six |
| 4 | Verification Plan | § Verification Plan, 19 per-issue rows |
| 5 | Stamp manifest | § Version, Class and Stamps → Stamp Manifest |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class | § Version, Class and Stamps → Release Class |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | § Header, and § Cross-PR Overlap Audit → Baseline SHA |

### Quota Budget

- **Verdict:** WARN, per `quota-budget-protocol.md` Checkpoint A. The operator stated no usage envelope, so no draw figure is made up.
- **Parallel-eligible spokes per parallel stage** (from the Stage Applicability Matrix): Stage 5: 3 (done) · Stage 7: 3 · Stage 8: 3.
- **Per-spoke cost estimate:** #9290 highest band, #9291 highest band, #9292 moderate to high (source: heuristic by size).
- **Assumed or stated remaining usage-window envelope:** UNSTATED.
- **Estimated cumulative draw % (worst parallel batch):** not computed, because the envelope is unstated.
- **Routing:** batches of two. Each three-spoke stage runs as 2 + 1 unless the operator states a band.
- **Note:** Checkpoint B re-checks at every Agent launch, and is the gate that binds. It also reads the host-API quota.

## Rollback Strategy

**Decision authority:** the operator. **Reversibility:** CHEAP · **confidence:** HIGH.

| Issue | Rollback Method | Files to Restore | Impact on Other Issues |
|---|---|---|---|
| #9290 | Not reverted alone: #9291 imports its scan core | the W1 rows | #9291 fails without it. #9292 stands |
| #9291 | Revert the W2 commits | the W2 rows | none. #9290's `-012` row goes with it |
| #9292 | Revert the W3 commits, and rebuild its three packages | the W3 rows | none |

| Scope | Method |
|---|---|
| **Partial Revert** | #9291 or #9292 as above, through a new pull request |
| **Full Restore** | Revert the merge commit through a pull request. Then run `./update.sh`, which re-lays the prior hooks and rebuilds the hook registrations from the reverted template, and `deploy.sh --deploy` for the skills |
| **Forward Fix** | For one wrong refusal, fix the rule. Until then the operator can set the guard's own mode file to `off` |

- **The release tag stays.** Record the rollback; do not delete the tag.
- **The guard's files may stay on disk** after a full restore. They are unregistered, so they do not run.
- **Kept after a revert, by design:** organization keys the operator wrote, the accepted-findings baseline, and the access journal. The index's owner column is derived, and the next full rebuild drops it.

## Operational Deployment Manifest

`deploy.sh --deploy` does not carry hooks, hook registrations or the hook allowlists. A run of that command alone would leave the new guard uninstalled.

| # | Source (Layer 1) | Target (Layer 2) | Mechanism | Verification |
|---|---|---|---|---|
| 1 | `core/hooks/block-org-write-guard.sh`, `core/hooks/block-scope-segregation.sh`, `core/hooks/lib/`, `core/deploy/tools/org-scan.py`, `core/deploy/tools/resolve-path-organization.py`, the mode template | the deployed `.claude/hooks/` | a full `./update.sh`, Phase 5c | Check 79 names no drifted hook. Read the exit status: 75 means a hook was left as the operator edited it |
| 2 | `core/settings.json.template` | the deployed `.claude/settings.json` | the same run, Phase 5d | the guard is registered on six matchers |
| 3 | `core/config/allowlists/script-execution-allowlist.txt` | the deployed hook allowlist | the same run | the new rows are present. No check detects a miss here |
| 4 | the accepted-findings baseline's home | the operator's instance data | the same run | the home exists, and Check 86 reads INERT or a verdict, not a missing home |
| 5 | file-router, project-initiator, ppm-agent and release-hub | the installed skills | the post-merge hook, when the primary checkout is fast-forwarded; then the Stage 12 B4 release-stamped `deploy.sh --deploy` | Check 1 reports no drift |

**Operator steps after the merge:**

1. When a second organization is added, have an agent session register the sweep on the scheduler: weekly, Monday 09:00, the cadence its registry row declares. With one organization each run would report that it has nothing to compare. The guide has it as the last step of taking on a client.
2. Run v6.08's post-deploy steps if they are still open, so the live protection list has organization tags (R13).
3. Choose whether sessions rooted outside the workspace should load the hooks, with `--rehome-hook-wiring` (residual 11).
4. Review the guard's warn-log after three days.

### Schema Migrations (if applicable)

N/A — enumerated over the document index, the entity records, the needle list and the registers; none present in this release. The index gains one derived column, and a full rebuild fills it.

### Memory Evictions (if applicable)

N/A — enumerated over the three cards' documentation-impact entries; none present in this release.

## Deviation Log

Every departure from the Stage 4 plan, and every operator decision, in order.

| # | Stage | What was decided or changed | Authority |
|---|---|---|---|
| DEV-1 | Readiness | The three cards stay whole, by the size, XL-card and splitting Overrides | Operator, 2026-12-17, comment 7812275777 on #9689 |
| DEV-2 | Readiness | The problem evidence rests on the operator's attestation | Operator, same comment |
| DEV-3 | Readiness | #9292 gains its fourth criterion, on new Person records | Operator, same comment |
| DEV-4 | Readiness | The filing-time block for a closed organization is a residual here, owned by #9301 | Operator, same comment |
| DEV-5 | Readiness | The start condition is waived: the release may start on milestone 3's merge, and the cards are re-read before the scope-lock | Operator, same comment |
| DEV-6 | Readiness | #9292's fourth criterion binds the creation paths that exist today | Operator, same comment |
| DEV-7 | 4 | The plan (comment 7813301404) is approved: "Stop for me only at Stage 9 GO and Stage 12 Execute; drive everything else to done." | Operator, 2026-12-17, comment 7813346500 on #9689 |
| DEV-8 | 5 | Plan Amendment 1, Tier 1: new methods for CIAC-2 and #9291's criteria, one scan core imported by the sweep, a Tier-A artifact, and no skill `version:` row in the stamp manifest | Comment 7818385543 on #9689 |
| DEV-9 | 5 | An agent's create of an ownerless shared record is refused; a write into an existing one warns. This amends ADR-245 item 8 for existing records | Operator, comment 7818012156 on #9691 |
| DEV-10 | 5 | The write guard closes three gaps: self-keying, ownership-moving edits, and sessions outside the workspace | Operator, comment 7820734249 on #9691 |
| DEV-11 | 5 | The sweep closes three gaps: owned paths, neutral files, and the terminal-wrapper bypass | Operator, comment 7820734940 on #9692 |
| DEV-12 | 5 | project-initiator hands System and Vendor pages to the operator | Operator, comment 7820735588 on #9693 |
| DEV-13 | 5 | The grown scope is accepted: 27 + 1, 26 and 15 surfaces, the whole Organization frontmatter, and the terminal panel | Operator, 2026-12-22, comment 7935309280 on #9691 |
| DEV-14 | 5 | Scope is locked, after a read of milestone 3's six follow-ups, #9791 to #9796 | Operator, same comment |
| DEV-15 | 5 | Plan Amendment 2, Tier 2: criteria go from 5 / 4 / 4 to 8 / 6 / 5; 21 hub determinations; new contention rows; values re-read at `25f17a880` | Comment 7935762590 on #9689 |
| DEV-16 | 6, Commit 0 | Five surfaces join the matrix after the scope-lock: four for #9290 (27 + 1 becomes 31 + 1) and one for #9291 (26 becomes 27). Two satisfy checks that fail without them, and two keep a list of always-enforcing hooks true. No criterion, size or point value changes | Hub determination D-S29, 2026-12-22, comment 7936496948 on #9689; named at Stage 9 |
| DEV-17 | 6, Commit 0 | The deploy carrier is corrected. The Stage 4 plan said `deploy.sh --deploy` lays the hooks and the live settings. It lays neither; `./update.sh` lays both | Hub determination D-S30, same comment; read from `update.sh` and the Stage 12 hook-bundle convention |
| DEV-18 | 6, Commit 0 | CIAC-2 keeps one graded command, and its other two counts move to the release-wide table, because the form takes one command per criterion | Form rule; no count changed |
| DEV-19 | 6, Commit 0 | A second in-flight sibling, `needle-pass-refuses-an-empty-needle-file`, joins the roster and the contention map | Read from the remote's branches, 2026-12-22 |
| DEV-20 | 6, Commit 0 | Risk R16 is added: no design observed the app raising the hook for the terminal panel | #9290's design addendum, comment 7821841340 on #9691 |
| DEV-21 | 6, W1 | The scan core's interface differs from the Stage 5 sketch: its command line takes the caller's record count, `scan_set` takes the projects root by keyword, and a verdict no rule used was dropped | #9290's build, the W1 output on #9694. #9291 imports this interface |
| DEV-22 | 6, W1 | At one organization the guard also starts the scan core when the destination file already names an owner key. Without it, an edit that clears the key would pass | #9290's build; arms 3c-clear and 3c-one-org in the guard suite |
| DEV-23 | 6, W1 | The decision record states its amendment of ADR-245 item 8 in prose and carries `supersedes: none`. The partial-supersession edge needs a matching pointer in ADR-245, which this release does not edit | § File Change Matrix, which lists ADR-245 as read; ADR-253 § Related ADRs |
| DEV-24 | 6, W1 | The warn-log review sits in a new section of `docs/organizations.md`, § Catching crossings, where that page's own section order reserves the place | #9290's build; #9291's fourth criterion names the same section |
| DEV-25 | 6, W1 | The "+ 1" surface, `ghsa-g9g6-primitive-fail-closed.test.sh`, needed no edit. The suite passes as it is, 68 of 68 | § File Change Matrix, its CONDITIONAL row |
| DEV-26 | 6, W1 | Both organization guards start the scan core with Python's `-E` switch and with a compiled-file folder of its own, `__pycache__` beside the core. The design named neither. The switch keeps every `PYTHON*` variable of the session out of the core. On macOS's own Python the switch alone makes a call take about three times as long, and the folder takes that cost away. The user's shared compiled-file cache is neither read nor written | #9290's build, for risk R2; hub determination D-S31, comment 7940270592 on #9694. Arms 7-python-path, 7-cache and 7-cache-unwritable in the guard suite, and 18-compiled in the refresh suite |
| DEV-27 | 6, W1 | An entry matches when its words appear in order with only whitespace between them, at most one line break included; the first and last may be part of a longer word. The design compared one line at a time with the spacing as written, so a name wrapped onto the next line, or holding a double, tab or no-break space, passed unseen. A blank line, a new list item or a new heading separates the words. The guard matches over the finished text, and an entry counts when at least one of the lines it sits on is new. The operator decided that the filing guard matches the same way, so one rule serves both guards and the sweep. That guard hands the scan core a filing's title and body apart, so a name is not matched across the two; the hook's header names the one exception. The public branch's verdicts do not change. No file is added and no size changes | Hub determination D-S34, comment 7941579956 on #9694, and the operator's decision, comment 7953895750 there. The `[2-…]` spacing arms in the guard suite, P-F4, P-F5, P-F7 and S-8 in the parity fixture, and the split-name and read-apart arms in the `block-scope-segregation` suite |
| DEV-28 | 6, W2 | The sweep's report has five row values the design's grammar did not list: `RESIDUAL special-file`, and NOT-EVALUATED `folder-unreadable`, `file-unreadable`, `list-unreadable` and `control`. Without them a folder, file or list the run could not read, or a failed in-memory control, would have had no row and the run would have read clean | #9291's design, report grammar; arms S-11, S-10 and S-3m |
| DEV-29 | 6, W2 | A finding on an entry that spans two lines is keyed on every line it spans, with the line break kept, so a wrapped entry and the same words on one line are two findings, and so are two entries that end on different lines. The design was written when an entry could only sit on one line | DEV-27; arms S-WRAP, S-WRAP-ids, S-WRAP-show and S-WRAP-blank |
| DEV-30 | 6, W2 | The zero-files row cannot catch an organization whose projects nobody keyed. An organization's own record is one of its files, so a readable organization always has at least one. The unkeyed projects show instead on the `CONFIG` row and in the unplaceable count | #9291's fourth criterion; arms S-7 and S-U1 |
| DEV-31 | 6, W2 | `-012` has a scope function that reads the command line. The design gave it one that always agrees, and with that the arms `[12-grep]` and `[12-commit]` are refused: the operator-act table tests for the tool's name and an option anywhere in the text, so it cannot tell a mention from a run. The function lets a line through only when every command in it is one of a few that only read or write text; whatever it cannot settle counts as a run. The table keeps its shape and every `-011` arm its verdict. One cost: a commit message passed in a here-document that names both the tool and one of the options is refused, and the refusal says which form passes | The brief for W2, on the table's test; the `[12-*]` arms |
| DEV-32 | 6, W2 | The warn-log escape suite's pins go from 14 to 15 call sites, not 13 to 14, because the change to Check 25 on `main` had already taken the fourteenth | #9291's design; `test_warn_log_json_escape.sh` |
| DEV-33 | 6, W2 | Check 86 prints what the sweep leaves unread by design as one INFO line, not one per row, and routes the rows of DEV-28 by their shape. Self-test group OX has one arm beyond the design, OX-12: the check reads its own dial at `warn` and stays off the required subset | #9291's design, Check 86 |
| DEV-34 | 6, W2 | Check 86 starts no inline self-test. The gate-efficacy standard, § Requirement (c), asks each gate for a falsification test "in its declaration", which a reviewer or a Dev-Testing spoke runs; it does not ask for a probe on each run. The sweep's `CONTROL` rows prove the matcher on every run, and its self-test runs in CI | The hub's determination on the inline self-test |
| DEV-35 | 6, W2 | The folder for accepted findings is created by a function of its own in the installer and in the update, which a fresh install, a re-bootstrap and an update each call. The update's existing folder function stops early when no instance folder resolves. The resolver gives the folder one place on both of its layouts, and refuses it inside a git work tree. Both scripts hand the resolver a config root named by `--config-root`, which it otherwise reads from the environment only; without that, an install sandboxed by the flag alone made the folder in the real per-user home | The hub's determination on the baseline's home; the `--config-root` arms in the instance-path suite |
| DEV-36 | 6, W2 | `agent-handoff-framework.md` § 12 changes in five places, not one sentence: the class table's cell, the rule for tasks that place files, the state and consumer lists, and the frontmatter. The first two are what arm S-14 reads | #9291's design; arm S-14 |
| DEV-37 | 6, W2 | In `docs/organizations.md` the guard's review section becomes one section for the guard and the sweep, "Reviewing what they found". The protection list now has eight readers, so that count and the table of data flows change with it | The brief for W2: reconciled, not appended |
| DEV-38 | 6, W2 | The sweep's `baseline-stale` count is 0 on any run that is not EVALUATED. Before, each pass judged only the files handed to it, so when the dispatcher ran out of time or could not read a folder, an accepted finding in a file it never placed was counted as gone. The count changes no verdict | The hub's check of W2; arm S-T1 |
| DEV-39 | 6, W3 | file-router, project-initiator and the clarification queue template read `version: v7.02` until Stage 9. The design named the next major. On `main` the line names the release an edit is expected to ship in, so the three take that number once the operator has chosen major or minor, in the commit that records the Stage 9 decisions, under a sanctioned editor session | `core/standards/version-field-semantics.md`; the version lines `main` has taken since October |
| DEV-40 | 6, W3 | The index builder opens the path resolver's `run_context` once per build. The design called one of the resolver's private functions to the same end. The context landed with W2 and is the public way to answer for many files | W2's `run_context`; arm R-CTX in the path-resolver suite |
| DEV-41 | 6, W3 | `--organization` also refuses an index built before the owner column existed, with the exit and the message of an index nobody classified. The design covered only a column that is empty in every row. `--update-file` on such an index exits 3 and asks for a rebuild; it would otherwise fail part way, at the exit that means dangling edges | Arms fm3_not_evaluated_refused and ac2_update_file_old_index |
| DEV-42 | 6, W3 | For a move to another organization's portfolio, project-initiator hands the operator the move, not a command. No tool performs it: the migration harness refuses to change a key that names another organization | ADR-245 item 6; arm fm4_portfolio_move_two_acts |
| DEV-43 | 6, W3 | The two suites hold 26 arms the plan's rows do not name. In the index suite: ac1_run_level_asks_at_30, ac1_other_organization_held_at_33, ac1_cross_project_both_ends, ac1_dispatcher_path_unchanged, ac2_workspace_root, ac2_update_file_old_index, ac1_resolver_missing_files_nothing, ac2_missing_workspace_root, ac2_owners_line_counts_each_class, ac2_failed_rebuild_keeps_the_index, ac1_deciding_sentences, ac1_payload_key_held, ac2_update_file_owner_not_looked_up, ac2_update_file_no_owner_is_an_answer, ac2_update_file_dangling_edges, ac2_update_file_inserts_owner, ac2_modified_date_is_utc and ac3_inbox_in_place. In the keying suite: fm1_unkeyed_person_reported, fm4_schema_handoffs, fm4_seeded_portfolio_keyed, fm4_portfolio_move_two_acts, ac4_operator_runs_every_step, ac4_person_id_taken, fm4_system_id_taken and fm4_vendor_id_taken. The first two are the arms § Per-Issue Verification asks for by description | D-S11, D-S19 |
| DEV-44 | 6, W3 | Project setup's System and Vendor hand-off says that the sweep reports the unkeyed page on its `CONFIG` row, and that this is the signal to expect | The brief for W3 |
| DEV-45 | 6, W3 | A workspace root that is missing or unreadable no longer ends an index build. `--rebuild` and `--update-file` store NULL and print one line that names `--workspace-root`. The rebuild completes, and the update exits 5 (DEV-49). As first built, a stale `CLAUDE_WORKSPACE_ROOT` ended both at exit 1, the exit that means dangling edges | Arm ac2_missing_workspace_root |
| DEV-46 | 6, W3 | `--rebuild` builds the new index beside the old one and puts it in place only when it is whole. Before, it deleted the old index first, so a rebuild that failed left an index with no rows, which answers every query with nothing. The design did not cover this. The deletion predates this release; the owner lookup added new ways to fail after it | Arm ac2_failed_rebuild_keeps_the_index |
| DEV-47 | 6, W4 | The hub did W4 itself, after a sync with `main` and not before it. The § 10 counts and the packages are read from the tree the pull request will carry, and what was left was one guide section, one inventory paragraph and this plan | § W4 |
| DEV-48 | 6, W4 | `docs/organizations.md`'s review gains a step for content that waits for an owner, two causes of an unplaceable write, and the document index's `owners` line. CIAC-6 asks for the holds, and the new-content residuals had no monitor in the guide | CIAC-6 |
| DEV-49 | 7, W3 | `--update-file` exits 5 when Organization records exist and it could not look up the owner of its file: the workspace root cannot be used, the run resolver stops, the lookup fails for that file, or its project's `PROJECT.md` cannot be read. The row still stores NULL. One stderr line says why, and the output gives the class as `owner=` and lists any dangling edges. Before, the update ended as a clean one, and later queries left the file out without a word. A file the records give no owner stays at exit 0. A rebuild now counts a file whose `PROJECT.md` cannot be read as `error`, where it counted it `unassigned` | Stage 7; arms ac2_update_file_owner_not_looked_up, ac2_update_file_no_owner_is_an_answer and ac2_update_file_dangling_edges |
| DEV-50 | 7, W3 | A drafted System, Vendor or Person page never takes an id that is in use. Shared ids are unique across organizations and the agent reads only the served organization's pages, so the draft could carry an id another page already had, and the operator's save would replace that page. The agent now checks for a file of that name, by name only, and chooses another id. The save step stops at a file that is already there | Stage 7; ADR-245 item 5; arms fm4_system_id_taken, fm4_vendor_id_taken and ac4_person_id_taken |
| DEV-51 | 7, W2 | Only what is no longer there counts as gone. Every other failure to look at, list, open or read is counted, and the run is not evaluated. It covers the five places the Stage 7 test named and three more the builder's audit found | S-R1 to S-R8, S-R10, S-R11 |
| DEV-52 | 7, W2 | The sweep counts the Organization records itself before it says there is nothing to compare, and before it fans out. A record that may be another organization's makes the run not evaluated | S-R9, the S-15-third and S-16 arms |
| DEV-53 | 7, W2 | The time budget covers listing folders and repositories. A listing that runs out of time counts as `deadline` | S-T1, S-T3, S-T4 |
| DEV-54 | 7, W2 | Exit 0 and `OK` mean that every file read as text was read and nothing new was found. Check 86's `OK` line gives the files read and the `not-text` count | OX-3, OX-6 |
| DEV-55 | 7, W2 | Eleven behaviours that had no arm each have one | S-4-one, S-J2, S-J3, S-KEY-two, S-HOME, S-D2, S-W1-file, S-W4-sibling, S-W6, S-C2, OX-13 |
| DEV-56 | 7, W1 | The shared record reader names a damaged Organization record and a record folder it cannot read. With one record the defect is reported; with two or more the run stops, because the number of organizations is unknown. Every message names the file and the next step, and an ordinary note is never taken for a record. Contract § 8.1 states the rule | Operator, 2026-12-22, comment 7966446548 on #9697; self-test arm organization-damaged |
| DEV-57 | 7, W1 | Both guards count organizations by the reader's own rule and by the organizations the protection list names, an organization and its successor as one. When the signs disagree, or the list cannot be used in full, the write or the filing is reported as not checked. A log row that cannot be written is said in the message | Operator, same comment; parity arms P-N1 to P-N4 |
| DEV-58 | 7, W1 | The write guard reads the names of the files and folders a write creates, by the rule it reads text with. A hyphen, an underscore or a dot counts as a space. A hit in a name has no digest, because the path is the protected text | Operator, same comment; arms `[n-*]`, `[int1-name]` |
| DEV-59 | 7, W1 | One matching rule serves every tracker, private or public. At a public tracker the line scan runs first and still refuses on its own. A scan core that gives no answer is `BLOCK-SCOPE-SEG-003`, on the filing guard's dial | Operator, same comment; the suite's section PUBLIC |
| DEV-60 | 7, W1 | Three arms the plan names were missing and are added: a `--root` that starts with `~`, a superseded organization counted with its successor, and another organization's entry that contains one of the record's own | Stage 7 test of #9290, comment 7966036010 on #9697; arms `[11-root-tilde]`, `[2-successor-*]`, `[2-own-longer]` |
| DEV-61 | 7, W2 | The sweep reads the names of files and of the folders above them, by the guard's rule. A folder is judged once in each partition, however many files it holds. A PDF or an Office file is checked by its name; its inside is counted as `not-text` and not read. An accepted name stays accepted when its project is archived, and a rename ends the finding | Operator, 2026-12-22, comment 7966446548 on #9697; arms S-NAME and its twelve siblings, OX-14 |
| DEV-62 | 7, W2 | The sweep takes its record count from the shared record reader and no longer has a rule of its own. It keeps one check the reader cannot make: a file in a record's place that cannot be read, whatever its name. This replaces the second half of DEV-52: a damaged record beside two good ones now stops the run, as it stops every other reader | DEV-56's rule; arms S-16-inert, the S-16 forms, S-15-third, S-R9 |
| DEV-63 | 7, W2 | A protection list with a header that is not well formed is not evaluated, with the reason `list-malformed`. The well-formed blocks are still searched, and a finding in them is still reported | Follows DEV-57; arm S-8-malformed, OX-14 |
| DEV-64 | 7, W2 | A `FINDING` row does not say whether a line or a name carries the entry; `--show` does. The standard says so | Hub determination, 2026-12-22 |
| DEV-65 | 7, plan | The live-workspace check is a condition on the merge, not on the deploy. The post-merge hook installs the changed skills as soon as the primary checkout is fast-forwarded | Hub determination, 2026-12-23; § Operational Deployment Manifest, row 5 |
| DEV-66 | 7, W1 | The signs of how many organizations there are are compared by the organizations they name, not by how many each names. The ids shown are those in the protection list's headers and in the `organization_id` and `owner_org_id` of every page in a record's place, joined by chain head with the records read. An id shown is a doubt only and makes no page a record. One public function of the scan core answers it: `several_organizations`. This carries DEV-57 further | Stage 7 re-test of #9290, 2026-12-23; hub determination; arms `[7-lost-*]`, P-N6, P-N7, P-N9 |
| DEV-67 | 7, W1 | The word `Organization` in its plural, or with straight or curly quote marks at either end that are not one matching straight pair, is a near-miss, so its file is a damaged record. Contract § 8.1 says so | Stage 7 re-test of #9291, 2026-12-23; composer self-test, `[7-damaged-*]` |
| DEV-68 | 7, W1 | A comment line that names `protection` and a colon, or holds `organization=` or `confidence=`, is meant as a header, and is malformed when it fails the grammar. Its entries belong to nobody. A list that is a dead link or holds a NUL byte is `list-unreadable`; a byte-order mark at its start is skipped | Both re-tests; arms P-N5, P-N8, `[7-malformed-own]` |
| DEV-69 | 7, W1 | Check 85 asks the scan core how many organizations there are and keeps no rule of its own. A damaged record beside a good one is `records-unreadable`. A scan core that does not answer is a not-evaluated row | Hub determination; arm TO-8 |
| DEV-70 | 7, W1 | An entry with a dot between two letters or digits, such as a domain, is looked for in a name with its dots, so `example.org` does not stop `Example organization chart.md` | Stage 7 re-test of #9290, 2026-12-23; arm `[n-domain-other]` |
| DEV-71 | 7, W1 | Entries are compared with each other as names read them, so one name written two ways by two organizations is a shared one | Hub determination; arms `[2-spelled-*]` |
| DEV-72 | 7, W1 | An accented letter is one letter, however the text, the name, the list or the allowlist stores it | Stage 7 re-test of #9291; arms `[2-accent-*]` |
| DEV-73 | 7, W1 | Each not-checked message gives the first step for its own cause. For a disagreement about the count that is the missing record, and regenerating the list comes last. The filing guard's `BLOCK-SCOPE-SEG-003` row says whether the list or the scan core is the cause | Stage 7 re-test of #9290, 2026-12-23; the message arms of both suites |
| DEV-74 | 7, W1 | Residual 14 is added to the guard's header and its registry shard: an organization whose record is gone and that nothing else names. Its monitor is the number of organizations that the sweep and Check 84 print, compared with the last review (corrected with DEV-82) | Stage 7 re-test of #9290, 2026-12-23; AC-5 |
| DEV-75 | 7, W1 | Arms whose expected answer changed with DEV-66 to DEV-73: `[7-malformed-one]`, `[3b-one-org]`, `[int1-name]`, the `BLOCK-SCOPE-SEG-003` patterns, TO-8 and P-D | The rows above |
| DEV-76 | 7, W2 | An organization whose files have no entry to be checked for reads `EVALUATED` with `no-entries`, and the run can read `OK`, when it is the only one with entries and every other one is the operator's own (`relationship: self`) and has none. Check 86's `OK` line says how many organizations that was. Every other empty scan set stays `NOT-EVALUATED`. No criterion covers the case. The records and the list decide it, read through the list's generator | Hub determination, 2026-12-23; arms S-7-own, S-7-own-not, S-7-set, OX-15 |
| DEV-77 | 7, W2 | The sweep reads inert only when the scan core's `several_organizations` shows one organization or none, so the sweep and both guards give one answer. This carries DEV-62 further | DEV-66; arms S-16, S-16-shown, S-16-inert, S-15-cannot-run, OX-5 |
| DEV-78 | 7, W2 | The guide has a table of every `NOT-EVAL` reason with what to do about it, and one of what an acceptance covers and what brings a finding back. An arm holds the first table equal to the reasons the sweep can give | Stage 7 re-test of #9291, 2026-12-23; arms S-5-guide, S-BACK, S-BACK-replaced |
| DEV-79 | 7, W2 | Six arms are added for names: accepted before an archive, more than one pass holds, in a closed organization, of an unplaceable file, with control characters, and with a split accent. A finding's digest folds accents as the match does | Stage 7 re-test of #9291, 2026-12-23; arms S-NAME-accept-unowned, S-NAME-many, S-NAME-closed, S-NAME-unplaceable, S-NAME-show-control, S-ACCENT-entry |
| DEV-80 | 7, W2 | A PDF with blanks or a byte-order mark before its header is counted as `not-text` | Stage 7 re-test of #9291, 2026-12-23; arm S-NOT-TEXT-pdf |
| DEV-81 | 7, sync | `main` is merged at `59373903f`, with `framing-claims-carry-their-probe` and `context-surfaces-scope-by-organization` in it. Fourteen files conflicted and both sides are kept in each. The sweep's accepted-findings home is registered as S-52, because `main` now uses S-50 and S-51. The script allowlist counts thirty-two groups, and the shared-record inventory 389 files and 33 hits. The ppm-agent package is rebuilt and the catalog's citations are resolved again | Hub determination, 2026-12-23; the re-test and the CI run read the merged tree |
| DEV-82 | 7, W1 | The second re-test of #9290, on the merged tree, found small gaps, and they are corrected. `BLOCK-ORG-WRITE-011` also covers the harness's operator config folder and memory store, which `main` added in this sync, and an applied rollback on any folder. A live folder with no full path now gives a refusal. Residual 14 names a number the reviewer can read, and the guide says to finish every organization's home before a dial goes to `enforce` | Hub determination, 2026-12-23; inside the operator's decision that only the operator keys records. No new file and no new rule |
| DEV-83 | 7, W1 | A hook refused a script the builder wrote to run its planted faults. The builder then ran the same faults as separate commands, through a temporary short copy of the suite that it had also used before the refusal. None of those results is counted. The files were removed and were never committed. The committed suite was run again in full on the guard before and after the change: 68 of its 606 arms fail before it, and none after | Hub determination, 2026-12-23; every agent brief now says to stop at a refusal |
| DEV-84 | 7, W1 | A spot check of the fourth round failed: the refusal of an applied rollback covered one of the two tools that can apply one. It now covers both, and an arm fails when a tool that can reach that code is not in the guard's table. A hook refuses a direct call of the guard, so the tester's earlier verdicts, which came from short copies of the suite, are withdrawn. Its evidence for #9290 is made as arms in the committed suite | Hub determination, 2026-12-24; Stage 7 on #9290 passes only on that run |
| DEV-85 | 7, W1, W2 | An organization's own entry excuses another organization's only where it stands in it as whole words. The rule is in the shared scan core, so the write guard, the filing guard and the sweep follow it | Stage 7 re-test of #9291, 2026-12-24; same matching in every tool, as the operator chose |
| DEV-86 | 7, W2 | The second re-test of #9291 passes on its six criteria. The sweep now places a copy the migration harness made with the file it was made of, so taking on a client leaves no standing `CONFIG` row. Four guide entries are corrected, and three behaviours have an arm | Hub determination, 2026-12-24; no new file |
| DEV-87 | 7, W1 | #9290 passes its independent test on the committed suite, with 70 arms of the tester's own and 14 planted faults. The guard then recognizes a guarded tool in one more way of starting it, residual 10 covers an applied rollback and has a monitor for one, and two arms have a time limit | Stage 7 on #9290, 2026-12-24; the new arms fail on the guard as it was, no new file |
| DEV-88 | 7, W2 | The spot check of #9291 passes. The guide and the standard count the harness's copies among an organization's files, and two matching rules that no arm held have one in the parity fixture | Stage 7 on #9291, 2026-12-24; no new file |
| DEV-89 | 7, W1, W2 | The guard no longer tries to tell a command that mentions an operator act from one that runs it. This undoes DEV-31 and is the rule table as ratified: a command that names the tool and spells the option is refused. A search or a commit message that holds both is refused too, and the refusal says to put such a text in a file. The arms that let one through now expect a refusal, and the lines the Stage 7 tester built are arms. The review procedure reads the harness's journal | Stage 7 on #9290, 2026-12-24; no new file |
| DEV-90 | 8 | Wording from the acceptance reviews of #9290 and #9291: the guide, the sweep's standard, the decision record and the register say that a mention of an operator act is refused; the review procedure has a step for each known gap and says what two of the sweep's labels ask for; the guide says a scratch folder is written out as a path and that nothing runs on a schedule until the routine is registered. Giving a project its first `portfolio_id` stays refused at two or more organizations, as an act that places the project: the message, the schema's project step and an arm now say so. The guard's test names its throwaway notes folder plainly | Stage 8, 2026-12-24; no rule of the guard changes, no new file |
| DEV-91 | 8 | The sweep is registered when a second organization is added, not after the merge: the guide has it as the last step of taking on a client. The guard's suite reports, ungraded, what a file write and a shell command cost at no, one and four organizations, with two other hooks for scale | Stage 9 preparation, 2026-12-24; no new file |
| DEV-92 | 7, W3 | When a file of the wanted name is there, the agent no longer just takes another id, as DEV-50 had it. It asks the per-path resolver who owns that page, still without opening it: the run's own page is used, a page that waits for its key is not drafted a second time, another organization's page gives the draft another id, and at any other answer nothing is drafted. The save step keeps a page that is there for the same thing. Nine arms hold this and five sentences that could be reversed unseen, and the project schema's step S3 names the record's own path | Stage 7 re-test of #9292, 2026-12-24; the independent re-test passed all five criteria, no new file |
| DEV-93 | 8, W3 | Two changes before the last push. **The look:** a page of that name in the same organization is linked only when it is for the same system or vendor; for a person the operator confirms the match, and a rejected one leads to another id. One arm holds it. **The stamps:** the decision record's number is written into its citations, and file-router, project-initiator and the queue template read `v7.07`, before the operator's Stage 9 answer and not after it as DEV-39 had it, so the commit the operator approves is the commit that merges. The version in this header and this file's rename stay with the Stage 12 claim. A major version would mean a relabel, a new commit and a new CI run | Stage 7 re-test of #9292, 2026-12-24, one Minor finding; the merge order for this release |
| DEV-94 | 8 | Second reading of DEV-90 and DEV-91 by the reviewers of #9290 and #9291: sentences that said more than the code does. The guard's refusal of a project's portfolio, its registry row, the guide and the schema's project step now speak of the organization the project's own record gives it, because the guard reads the record and not the folder. A mention is judged like a run, so it is refused where the run would be. In the review procedure a missing log row suggests a cause and proves none, its times are in UTC, and a folder that is not where the record says goes unread only outside the projects folder. The registration step names what the scheduled agent does and the scheduler setting, which is the operator's to change. In the clarification queue a rejected match sets the row back to `add-as-new` with its organization | Stage 8, 2026-12-24; one message string, no rule of the guard changes, no new file |

## Verification Evidence

(Populated from Commit 0 on. Each wave records its verdicts here.)

### Commit 0

Copied from the Commit 0 comment on #9694 (7936624401), read there on 2026-12-21.

| Step | Verdict |
|---|---|
| Next free version, both classes | PASS: `v8.00` and `v7.03`, exit 0 each, and both agree with the remote tag list |
| Stamp token | PASS: exit 0, plan-only manifest |
| Decision-record number | PASS: next free is 252 |
| Cross-issue lint | PASS: exit 0, `declared=6 parsed=6 clean=2 declared-deferral=4 flagged=0` |
| Plan links | PASS: exit 0, no finding |
| Plan identity | PASS: exit 0, no finding for this file |
| Close-keyword check | PASS: exit 0, 1 commit examined, 0 findings |

One re-read value had moved: the roster's head for `context-surfaces-scope-by-organization`. The same comment records it.

### W1: #9290, the write guard

The arm-by-arm table, with the planted fault that turned each arm red, is in the W1 output comment on #9694.

| Criterion | Evidence | Author verdict |
|---|---|---|
| AC-1 | `grep -c -F 'MultiEdit' core/settings.json.template` reads 1. Arms 1-matchers, 1-only and 1-class | PASS |
| AC-2 | The eleven arms the plan names, all in the guard suite and green | PASS |
| AC-3 | The arms the plan names, all in the guard suite and green. The Portfolio create arm is 3a-create-portfolio | PASS |
| AC-4 | Parity fixture: arms S-1 to S-8 green, with P-1 to P-4 and P-D | PASS |
| AC-5 | Twelve residuals at the end of W1 (W2 added the thirteenth, Stage 7 the fourteenth) in the guard's header and in its registry shard, each with a monitor. The review and its three-part cadence are in `docs/organizations.md` § Catching crossings | Written; Stage 8 reads it |
| AC-6 | The nineteen arms the plan names, all in the guard suite and green | PASS |
| AC-7 | The arms the plan names, all in the guard suite and green | PASS |
| AC-8 | The seven arms the plan names, all in the guard suite and green | PASS |

| Check | Result |
|---|---|
| Guard suite, `core/hooks/tests/block-org-write-guard.test.sh` | 235 of 235. Every arm was seen red under a planted fault. After Stage 8, 751 of 751, 77 of them written by the Stage 7 tester |
| Parity fixture | 95 of 95. After Stage 7, 122 of 122 |
| `block-scope-segregation` suite | 145 of 145. After Stage 7, 260 of 260 |
| Record reader, `compose-portfolio.py --self-test`, after Stage 7 | OK, with the arm organization-damaged |
| `ghsa-xxjm-long-input-matchers`, from the CI layout | 41 of 41, both organization results included |
| `ghsa-g9g6-primitive-fail-closed` · `path-leak-hyphen-spelling` · `hook-fail-closed` · `scope-guard` | 68 of 68 · 14 of 14 · 79 of 79 · 23 of 23 |
| `check-hook-dep-hardening.sh` | exit 0 |
| Self-test coverage, `--reconcile` | CLEAN, exit 0 |
| Process catalog, page validation and `build --check` | exit 0 each |
| `deploy.sh --check-required-subset` | exit 0 |
| CIAC-1 | 0, as expected |
| CIAC-2 counts after W1 | 11 rules, 6 registrations, 0 for Check 86. W2 brings the twelfth rule and the check |

The full `deploy.sh --check` and `test_refresh_hooks.sh` run on this section's own commit, so their results are in the W1 comments on #9694.

**Risk R2, hook latency: missed.** The limit is 1.25 times the resolver's median in the same run. At two organizations an evaluated file write takes 2.4 times the resolver in both runs, which is 107 ms and 111 ms over the limit. The miss goes to the operator at Stage 9 as their decision. Stage 7 measures again and may recommend.

| Medians, ms | Run A | Run B |
|---|---|---|
| The resolver alone | 98 | 98 |
| The limit, 1.25 times that | 122 | 123 |
| A file write, two organizations | 229 | 233 |
| The same, to a file of 300 KiB | 325 | 335 |
| A file write, one organization | 132 | 135 |
| A file write, no organization | 92 | 93 |
| A shell command, at any of the three counts | 68 to 73 | 72 to 73 |
| For scale, the slowest other hook on a file write, `block-autonomy-ceiling.sh` | 176 | 176 |

Each run is sixty rounds with the cases in a new random order, on synthetic workspaces, with the matching rule of DEV-27 in place. The host was busy: its load average went from 72 to 207 in run A and from 203 to 125 in run B. A write at one organization starts no Python and is over the limit already, by 10 ms and 13 ms, so a faster scan core alone cannot meet the limit. The full table, with the figures before this round and every other hook on the two tools, is in the second W1 addendum on #9694.

### W2: #9291, the at-rest sweep

The arm-by-arm table, with the planted fault that turned each arm red, is in the W2 output comment on #9695.

| Criterion | Evidence | Author verdict |
|---|---|---|
| AC-1 | `grep -c -E 'Check 86\b' core/deploy/deploy.sh` reads 15. The routine's registry row resolves to its standard. Arms S-D1, S-D2, S-12 and S-14 | PASS |
| AC-2 | The arms the plan names, all green: the sweep suite's, the provisioning arms for both scripts in the instance-path suite, and the 40 `[12-*]` arms in the guard suite. The project-closure arm is S-4-closure and the superseding-record arm is S-4-superseded | PASS |
| AC-3 | Arms S-3 and S-3m, and group OX's OX-1 through Check 86's own report | PASS |
| AC-4 | Arms S-2, S-7 and S-8. The review procedure is `docs/organizations.md` § Catching crossings, one procedure for the guard and the sweep. DEV-30 states what the zero-files row cannot show | Written; Stage 8 reads it |
| AC-5 | Arms S-W1 to S-W5, S-T1, S-T2 and R-CTX | PASS |
| AC-6 | Arms S-C1, S-N1 to S-N4, S-M1, S-U1, S-U2 and S-U3 | PASS |

| Check | Result |
|---|---|
| Sweep suite, `core/deploy/tools/tests/test_sweep_organization_crossings.py` | 59 of 59 at the end of W2, and 148 of 148 after Stage 7. Every arm was seen red under a planted fault, or on the tool as it was before its correction |
| Path-resolver suite, `core/deploy/tools/tests/test_resolve_path_organization.py`, with the new `run_context` arm | 37 of 37. The arm was seen red under each of five planted faults |
| Guard suite, `core/hooks/tests/block-org-write-guard.test.sh` | 275 of 275: the 235 of W1 with no verdict changed, and 40 for `-012`, each seen red under one of sixteen planted faults |
| `-012` against a shell | Of 14,098 random command lines, the 1,285 the rule read as a mention were run in bash and in zsh. None started the tool. DEV-89 later took this reading out |
| Self-test group OX, `deploy.sh --self-test` | exit 0, with OX-13, OX-14 and OX-15 added after Stage 7. Each OX arm was seen red under a planted fault |
| Check 86's own block, lifted from `deploy.sh` onto a sandbox workspace | A planted crossing warns at the committed setting and fails at `enforce`. `off` skips the check, and a missing tool is a failure |
| Instance-path suite, `core/deploy/tests/test_lib_instance_path.sh` | 588 of 588 |
| Fan-out suite, `core/deploy/tools/tests/test_organization_fan_out.py` | 14 arms, 21 of 21 mutants red |
| Parity fixture · `block-scope-segregation` suite · escape suite · advisory-emitter contract | 95 of 95 · 145 of 145 · 11 of 11 · 19 of 19 |
| `check-automation-coverage.sh` | 12 declared, 12 rows |
| Gate-efficacy declarations · `check-hook-dep-hardening.sh` · self-test coverage `--reconcile` | exit 0 each |
| Process catalog, page validation and `build --check` | exit 0 each. No page cites the two new control rows |
| `deploy.sh --check-required-subset` | exit 0 |
| CIAC-1 | 0, as expected |
| CIAC-2 counts after W2 | 12 rules, 6 registrations, 1 for Check 86 |
| Timing fixture: 10,124 files of 28 KB, 124 configuration records, 400 entries, two organizations | 18.0 s and 18.8 s wall, against a limit of 120 s, at load averages of 52 and 47. With both owned folders made git repositories, 18.6 s at 50. `git ls-files` on one of them, 950 files, took about 20 ms. Placing one file takes about 0.5 ms, measured at a load of 114 |
| The guard on a shell command, before and after `-012`, median of 40 | An ordinary command: 63 ms before, 62 ms after. A command that names the sweep and one of its options: 68 ms before, 87 ms after. Load average 67 |

No full `deploy.sh --check` ran in this wave, because Check 86 would read the live workspace.

One test run wrote outside its sandbox. The hook-refresh suite installs with `--config-root` alone, and before the fix in DEV-35 that install created the empty accepted-findings folder in the real per-user state home. Nothing was read from it or written into it, and it was left in place.

### W3: #9292, new content

The arm-by-arm table, with the planted fault that turned each arm red, is in the W3 output comment on #9696.

| Criterion | Evidence | Author verdict |
|---|---|---|
| AC-1 | The arms the plan names, all in the index suite and green. The exit-30 arm is ac1_run_level_asks_at_30 and the exit-33 arm is ac1_other_organization_held_at_33 | PASS for the written procedure |
| AC-2 | `grep -c -F 'owner_org_id' core/schemas/sqlite-index-schema.md` reads 5; control, `CREATE TABLE`, reads 5. The arms the plan names, all green | PASS |
| AC-3 | Arms ac3_archive_in_place, ac3_staging_in_place and ac3_inbox_in_place | PASS |
| AC-4 | The arms the plan names, all in the keying suite and green | PASS for the written steps and the tools they run |
| AC-5 | The five arms the plan names, all green. Arms fm4_schema_handoffs, fm4_seeded_portfolio_keyed and fm4_portfolio_move_two_acts cover the S2, S3 and Portfolio-move sentences, which Stage 8 also reads | PASS for the written steps; Stage 8 reads the sentences |

**What no arm can show.** The rules for filing and for the hand-offs live in skill text. The suites read the commands and the conditions out of that text and run them, so they prove that the written procedure gives the right answer. They do not prove that an agent follows it. Seventeen of the 83 arms run no tool and only read text:

- In the index suite: ac1_block_present, ac1_deciding_sentences, ac1_resolver_missing_files_nothing, ac1_dispatcher_path_unchanged, ac1_not_placed_section, ac1_never_writes_key, fm5_post_sweep_names_org_hold and fm3_readme_coverage_line.
- In the keying suite: ac4_template_unassigned_status, ac4_template_keying_command, ac4_operator_runs_every_step, ac4_disposition_names_org, fm1_template_four_steps, fm4_step2b_handoff_present, fm4_d5_follows_step2b, fm4_schema_handoffs and fm4_portfolio_move_two_acts.

Two rules that keep an agent from choosing or writing an owner rest on sentences alone: a stopped run never falls back to another organization (read in ac1_run_level_stop), and a drafted page's owner line stays empty (read in fm4_step2b_handoff_present and fm1_template_four_steps).

| Check | Result |
|---|---|
| Index suite, `core/deploy/tools/tests/test_build_doc_index_owner.py` | 60 of 60 on Python 3.9, the only version on the build machine; the last two arms came at Stage 7 (DEV-92). Each was red before the edit it grades, with these exceptions. One checks that the two resolvers still differ where the index's rule needs them to. Two were added later for behaviour already built, and were red under their planted faults. ac2_modified_date_is_utc was red with the time read in the run's own zone. The three added after Stage 7 for behaviour already built were red in the full planted run. Every arm has now been seen red except fm2_divergence_pinned, which checks that the two resolvers still differ |
| Keying suite, `core/deploy/tools/tests/test_person_keying.py` | 33 of 33 on Python 3.9; the last eight arms came at Stage 7 (DEV-92, DEV-93). Before the wave's edits, 17 of the first 21 were red; three of the others are regression arms, and one checks the preview's own row for an unkeyed Person. Of the four added after Stage 7, the three for an id already in use were red before the edit, and ac4_operator_runs_every_step is red under its planted fault. Four arms have not been seen red: ac4_queue_held_unassigned, ac4_addorg_keyed, ac4_addorg_report_unassigned and fm1_unkeyed_person_reported |
| Planted faults | At the wave's head, 66, one at a time in the shipped file, each red in the arms named for it, and each file then read byte-identical to the commit. The corrections after Stage 7 changed those files. Eight faults were planted on the corrected files, two of them Stage 7's reversed rules, and all eight were red. The three in the index builder came before its date call changed, a line they do not touch. The full set, 109 with Stage 7's and the ones for these corrections, was then planted once, at the corrected head: 105 were red in the arms named for them. The other four named an arm that did not hold the changed sentence, though ac1_deciding_sentences did. Those four arms now assert it, and each was red with its sentence changed by hand. Every file read byte-identical to the commit afterwards |
| Index builder, `--self-test` | exit 0 |
| Migration harness suite · add-organization suite · corpus-walker parity | 18 of 18 · 33 of 33 · OK |
| Path-resolver suite · run-resolver suite | 37 of 37 · 61 of 61 |
| Protection generator suite | 95 of 95 |
| Sweep suite · guard suite | 59 of 59 · 275 of 275 |
| Package freshness | 55 of 55, with file-router, project-initiator and ppm-agent rebuilt |
| Gate-efficacy declarations · self-test coverage `--reconcile` | exit 0 each |
| Process catalog, page validation, `build --check` and `anchors resolve --check` | exit 0 each; 487 citations current, none rewritten |
| `deploy.sh --check-required-subset` | exit 0 |
| Doc links over the shared scan scope | 0 broken |
| Rebuild time, 2,011 synthetic files, two organizations | 2.3 s, against 0.8 s with no Organization record, at a load average of 39. The schema's target is 10 s |

**Skipping a keying step.** On a temporary tree, a new person with no roster entry leaves the generator's `--check` at exit 0: the list is current, because the generator was never given the name. The queue template says so in its third step. With the entry added and the list not regenerated, `--check` exits 1 and says `STALE`.

### W4: release-wide

| Item | Result |
|---|---|
| Sync with `main` at `6ecc4f99f` | Six files conflicted. The register keeps both sides' rows. The three catalog pages differed only in source lines on each side. The release-hub package is rebuilt |
| Decision record | 252 to 253; `renumber-adr.py --detect` reads BINDS. Citations by token are stamped at Stage 12 |
| Inventory § 10 recipe | 388 files, 33 hits, each named in the table or the near-misses |
| Script-execution allowlist | Twenty-eight groups named, twenty-eight rowed |
| CIAC-6 | `docs/organizations.md` § Reviewing what they found covers the guard's log, the sweep's report and the unassigned holds |

## Deployment Execution Log

(Populated during Stage 12.)

| Step | Timestamp | Result | Notes |
|------|-----------|--------|-------|
| Pre-execution check | | | |
| Merge PR | | | |
| Tag release | | | |
| Skill deployment | | | |
| Manifest execution | | | |
| State anchor update | | | |
| Post-execution verification | | | |

## Change Description

An agent's writes now stay inside the organization a record belongs to, and what is already on disk is checked.

- **A write guard (#9290)** reads each file an agent writes. It reads the names of the files and folders the write creates, too. At two or more organizations it refuses another organization's protected names, writes to a closed organization's records, new shared records with no owner, and a project's move to another organization's portfolio. At any number it keeps Organization records and the two tools that assign ownership for the operator.
- **An at-rest sweep (#9291)** reads what is already there, names of files and folders included, and lists what it finds, for the operator to show or accept. Deploy check 86 reports how recent the last complete sweep is.
- **New content (#9292)** arrives under an organization or is held: the file router, the project initiator and the document index each name the owner or say why there is none.

With one organization, new content is filed as before. The guard's clearest rules refuse from the first day. Its other rules start in warn mode, where they log and allow, and a sweep finding is a warning in Check 86. The operator decides when either blocks. Check 86 asks for that decision after 60 days, and fails from day 90 until one is recorded.

## Issue References

- #9290: the write guard. #9291: the at-rest sweep. #9292: new content under an organization.
- #9279: the epic. #9280: the founding decision card. #9689: the planning sub-task.
- #9691, #9692, #9693: the Stage 5 sub-tasks. #9708, #9709, #9710: the design reviews.
