---
title: Release Plan — organizations-close-cleanly (close, move, export and dispose of an organization)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump class minor, v7.09 provisional; the operator renders the class at Stage 9, and the number binds only at the Stage 12 atomic claim)
milestone: organizations-close-cleanly
release_class: cross-cutting
reversibility: MODERATE / Confidence HIGH for the code (one merge commit, reverted as a unit); an act the operator runs with the new tools stays after a revert, by design
---
# Release Plan: organizations-close-cleanly — an organization can end, move its work, leave with its records, and be disposed of

This file states the plan as it stands after the reader change to #9301 and the repairs that followed the first Dev Testing. It folds in the approved Stage 4 plan, Plan Amendment 1, design amendment 2 of #9301 and every operator decision to date. § Deviation Log lists each one with its comment id. The design detail stays in the Stage 5 comments that § Scope names; where a design and its amendment differ, the amendment wins.

Terms: "the harness" is `core/deploy/tools/migration-harness.py`. "The write guard" is `core/hooks/block-org-write-guard.sh`. "The filing guard" is `core/hooks/block-scope-segregation.sh`. "The guide" is `docs/organizations.md`. "The reader change" is wave W6b: no tool and no skill opens a project of a closed or an archived organization.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor, `v7.09` provisional. The operator renders it at Stage 9 |
| **Date Created** | 2026-12-25 (Friday, UTC) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Approved. Stage 4 plan approved and scope locked on 2026-12-25 (UTC) |
| **Branch** | `release/organizations-close-cleanly` |
| **PR** | opened on 2026-12-26 from this branch, after `main` was taken in for the last time |
| **Milestone** | `organizations-close-cleanly` (milestone 463, epic #9279) |

**Baseline pin:** `origin/main` = `5560c6276b43bff68fb44a4eb3c372d25f60c52c` (`5560c6276`). Every line number, count and "reads 0" in this file was read there, except what the reader change added: that was counted on this branch. The branch starts at `32c7a5bbe`, 12 files later; none of them is a tool or a hook, and `docs/organizations.md` is one. It has since taken in `main` twice: at `e03d2c322`, the `v7.08` merge, and at `fc9baacc2`, just before the pull request. Stage 9 re-checks divergence against this pin.

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-24, domain: software }`

## Summary

- **Scope.** Four cards, 48 raw points, 62 effective, 151 different files, this plan not counted. 62 of the files are built packages and their checksums.
- **Order.** Commit 0, then W1 (#9301), W2 (#9304), W3 (#9302), W4 (#9303), W5 (release-wide). After the first Dev Testing: W6a (#9304), W6b (#9301, the reader change) and W3b to W3d (#9302). After the tests of those: W4b to W4d (#9303) and W6c (#9301, #9304). After the pull request opened: W7 to W12, repairs of #9301. One branch, one pull request, one merge.
- **Operator gates left:** Stage 9 GO and Stage 12 Execute, asked separately.
- **Live data:** nothing in this release closes, moves, exports or disposes of a real organization.

### Release Outcome Statement

**AFTER** — Organizations close, archive and reopen through the tool; an organization's records export as a verifiable bundle; disposal is a Tier-0 act that lists, requires sign-off and uses the Trash; moving work between organizations is two verified acts.

**BEFORE** — There is no governed way to close, export, dispose of or move an organization's data.

**Actor(s):** Stage-6 engineering spokes; the migration harness.

**Success Indicator:** On fixtures: close removes the organization from every reader and the guard blocks writes into it; export verifies and fails on a tampered copy; dispose refuses without sign-off; a move leaves the old organization's outputs without the item.

## Scope

| Issue | Title | Size | Files | Design (sub-task: comments) | Stage 6 |
|---|---|---|---|---|---|
| #9301 | Organizations close, archive and reopen through the tool | XL, 16 | 67 | #9937: 8052285845, 8052413525, amendment 8053387412; amendment 2 8070082755, as 8072198328 settles it | #9945; the reader change on #9949 |
| #9304 | Moving a project or record between organizations is two verified acts | L, 8 | 11 | #9939: 8054184908, amendment 8054960540 | #9946; corrections on #9950 |
| #9302 | An organization's records export as a verifiable bundle | L, 8 | 10 | #9940: 8053177775, amendment 8053937713 | #9947; repairs on #9951 |
| #9303 | Disposing of an organization's records is a Tier-0 act | XL, 16 | 16 | #9941: 8054685797, amendment 8055536387 | #9948 |

**Size:** 48 raw × 1.3 (`cross-cutting`) = 62 effective, above the 15–25 band and kept whole by operator Override. A recount above 62 returns to the operator. The reader change took #9301 from 22 files to 67, built packages not counted, and the repairs after its Stage 8 reviews to 77. Neither moved any points. The operator's ceiling for the release is 156 files, this plan not counted (comment 8070617595 on #9949).

### Dependency Graph

```
#9284 (done) ─┐
#9290 (done) ─┼─► #9301 ──┬──► #9304 ◄── #9284, #9285, #9290 (done)
#9293 (done) ─┘           ├──► #9302 ──► #9303
                          └────────────► #9303
```

| Edge | Why it is compositional |
|---|---|
| #9301 → #9304 | A move is refused unless both organizations are `active`; both cards change the same admission function |
| #9301 → #9302 | Export must work on a `closed` or `archived` organization, a state only #9301 can produce |
| #9301 → #9303 | Disposal accepts only an `archived` organization |
| #9302 → #9303 | Disposal uses the file list that export builds |

Ten native edges, four of them in-bundle, read live 2026-12-25. The six upstream edges point to issues that are done. No cycle, and no edge to a later milestone.

### File Change Matrix

One row per file and card. A file that two cards write appears once under each. Every conditional row of the Stage 4 matrix is resolved.

```
# release record, not counted
release/releases/plans/organizations-close-cleanly_RELEASE_PLAN.md  add
```

**W1 and W6b, #9301: 67 files**

The first 22 are W1's. W6b added the other 45, and changed six of the 22 again.

```
core/deploy/tools/migration-harness.py  edit
core/deploy/tools/tests/test_migration_harness.py  edit
core/deploy/tools/org-scan.py  edit
core/hooks/block-scope-segregation.sh  edit
core/hooks/tests/block-scope-segregation.test.sh  edit
core/rules/bypass-mode-readiness/block-scope-segregation.md  edit
core/hooks/block-org-write-guard.sh  edit
core/hooks/tests/block-org-write-guard.test.sh  edit
core/rules/bypass-mode-readiness/block-org-write-guard.md  edit
core/rules/bypass-mode-readiness.md  edit
core/deploy/tools/README.md  edit
core/specs/operational-artifact-inventory.md  edit
core/standards/entity-lifecycle-protocol-shared-portfolio.md  edit
docs/organizations.md  edit
core/deploy/tools/build-doc-index.py  edit
core/deploy/tools/tests/test_build_doc_index_owner.py  edit
core/schemas/sqlite-index-schema.md  edit
core/process-catalog/definitions/controls-register.tsv  edit
core/process-catalog/definitions/pack.json  edit
core/process-catalog/views/controls-hook-rule.md  edit
core/process-catalog/views/controls-overview.md  edit
docs/platform-config-reference.md  edit
core/deploy/deploy.sh  edit
core/deploy/tools/stamp-node-frontmatter.py  edit
core/deploy/tools/backfill-relationship-edges.py  edit
core/deploy/tests/test_context_surfaces_corpus.py  edit
core/standards/portfolio-writeback-contract.md  edit
core/standards/agent-handoff-framework.md  edit
core/standards/c2-intake-sweep-path-a.md  edit
core/standards/gate-efficacy-standard.md  edit
core/schemas/platform-config-schema.md  edit
core/schemas/routing-rules.md  edit
core/CLAUDE.md.template  edit
core/README.md  edit
docs/module-apis.md  edit
core/skills/eval-writer/SKILL.md  edit
core/skills/pmo-qa-auditor/SKILL.md  edit
operations/skills/artifact-generator/SKILL.md  edit
operations/skills/artifact-lint/SKILL.md  edit
operations/skills/change-management/SKILL.md  edit
operations/skills/comms-writer/SKILL.md  edit
operations/skills/daily-status/SKILL.md  edit
operations/skills/delivery-engine/SKILL.md  edit
operations/skills/file-router/SKILL.md  edit
operations/skills/file-router/references/routing-patterns.md  edit
operations/skills/generated-cleanup/SKILL.md  edit
operations/skills/health-check/SKILL.md  edit
operations/skills/intake-desk/SKILL.md  edit
operations/skills/pmo-business-analyst/SKILL.md  edit
operations/skills/pmo-knowledge-manager/SKILL.md  edit
operations/skills/pmo-ocm-lead/SKILL.md  edit
operations/skills/pmo-portfolio-manager/SKILL.md  edit
operations/skills/pmo-process-designer/SKILL.md  edit
operations/skills/pmo-product-owner/SKILL.md  edit
operations/skills/pmo-program-coordinator/SKILL.md  edit
operations/skills/pmo-program-manager/SKILL.md  edit
operations/skills/pmo-project-manager/SKILL.md  edit
operations/skills/pmo-release-train-engineer/SKILL.md  edit
operations/skills/pmo-scrum-master/SKILL.md  edit
operations/skills/pmo-technical-analyst/SKILL.md  edit
operations/skills/pmo-technical-program-manager/SKILL.md  edit
operations/skills/pmo-tier-1-support/SKILL.md  edit
operations/skills/pmo-tier-2-support/SKILL.md  edit
operations/skills/ppm-agent/SKILL.md  edit
operations/skills/project-initiator/SKILL.md  edit
operations/skills/tracker-manager/SKILL.md  edit
operations/skills/weekly-status-rollup/SKILL.md  edit
```

**Built packages of the edited skills: 60 files, counted under no card**

The two of `project-initiator` stand in W2's list.

```
packages/artifact-generator.skill  edit
packages/artifact-generator.skill.sha256  edit
packages/artifact-lint.skill  edit
packages/artifact-lint.skill.sha256  edit
packages/change-management.skill  edit
packages/change-management.skill.sha256  edit
packages/comms-writer.skill  edit
packages/comms-writer.skill.sha256  edit
packages/daily-status.skill  edit
packages/daily-status.skill.sha256  edit
packages/delivery-engine.skill  edit
packages/delivery-engine.skill.sha256  edit
packages/eval-writer.skill  edit
packages/eval-writer.skill.sha256  edit
packages/file-router.skill  edit
packages/file-router.skill.sha256  edit
packages/generated-cleanup.skill  edit
packages/generated-cleanup.skill.sha256  edit
packages/health-check.skill  edit
packages/health-check.skill.sha256  edit
packages/intake-desk.skill  edit
packages/intake-desk.skill.sha256  edit
packages/pmo-business-analyst.skill  edit
packages/pmo-business-analyst.skill.sha256  edit
packages/pmo-knowledge-manager.skill  edit
packages/pmo-knowledge-manager.skill.sha256  edit
packages/pmo-ocm-lead.skill  edit
packages/pmo-ocm-lead.skill.sha256  edit
packages/pmo-portfolio-manager.skill  edit
packages/pmo-portfolio-manager.skill.sha256  edit
packages/pmo-process-designer.skill  edit
packages/pmo-process-designer.skill.sha256  edit
packages/pmo-product-owner.skill  edit
packages/pmo-product-owner.skill.sha256  edit
packages/pmo-program-coordinator.skill  edit
packages/pmo-program-coordinator.skill.sha256  edit
packages/pmo-program-manager.skill  edit
packages/pmo-program-manager.skill.sha256  edit
packages/pmo-project-manager.skill  edit
packages/pmo-project-manager.skill.sha256  edit
packages/pmo-qa-auditor.skill  edit
packages/pmo-qa-auditor.skill.sha256  edit
packages/pmo-release-train-engineer.skill  edit
packages/pmo-release-train-engineer.skill.sha256  edit
packages/pmo-scrum-master.skill  edit
packages/pmo-scrum-master.skill.sha256  edit
packages/pmo-technical-analyst.skill  edit
packages/pmo-technical-analyst.skill.sha256  edit
packages/pmo-technical-program-manager.skill  edit
packages/pmo-technical-program-manager.skill.sha256  edit
packages/pmo-tier-1-support.skill  edit
packages/pmo-tier-1-support.skill.sha256  edit
packages/pmo-tier-2-support.skill  edit
packages/pmo-tier-2-support.skill.sha256  edit
packages/ppm-agent.skill  edit
packages/ppm-agent.skill.sha256  edit
packages/tracker-manager.skill  edit
packages/tracker-manager.skill.sha256  edit
packages/weekly-status-rollup.skill  edit
packages/weekly-status-rollup.skill.sha256  edit
```

**W2, #9304: 11 files**

```
core/deploy/tools/migration-harness.py  edit
core/deploy/tools/tests/test_migration_harness.py  edit
core/deploy/tools/README.md  edit
core/schemas/entity-field-lifecycle-matrix.md  edit
core/specs/operational-artifact-inventory.md  edit
docs/organizations.md  edit
core/standards/portfolio-writeback-contract.md  edit
operations/skills/project-initiator/SKILL.md  edit
packages/project-initiator.skill  edit
packages/project-initiator.skill.sha256  edit
core/deploy/tools/tests/test_person_keying.py  edit
```

**W3, #9302: 10 files**

```
core/deploy/tools/export-organization.py  add
core/deploy/tools/tests/test_export_organization.py  add
core/deploy/tools/README.md  edit
core/config/allowlists/script-execution-allowlist.txt  edit
core/deploy/allowlists/selftest-coverage-manifest.txt  edit
.github/workflows/release-tooling-smoke.yml  edit
core/schemas/entity-field-schemas.md  edit
core/standards/instance-data-placement-standard.md  edit
core/specs/operational-artifact-inventory.md  edit
docs/organizations.md  edit
```

The repairs W3b to W3d also changed three files of W4's list: the disposal tool, its test and the write guard's test. They are counted there. The repairs W4b to W4d and W6c added no file.

**W4, #9303: 16 files**

```
core/deploy/tools/dispose-organization.py  add
core/deploy/tools/tests/test_dispose_organization.py  add
core/deploy/tools/README.md  edit
core/config/allowlists/script-execution-allowlist.txt  edit
core/deploy/allowlists/selftest-coverage-manifest.txt  edit
.github/workflows/release-tooling-smoke.yml  edit
core/hooks/block-org-write-guard.sh  edit
core/hooks/tests/block-org-write-guard.test.sh  edit
core/rules/bypass-mode-readiness/block-org-write-guard.md  edit
core/rules/bypass-mode-readiness.md  edit
core/process-catalog/definitions/controls-register.tsv  edit
core/process-catalog/views/controls-hook-rule.md  edit
core/specs/autonomy-tiers.md  edit
core/specs/operational-artifact-inventory.md  edit
docs/organizations.md  edit
core/standards/instance-data-placement-standard.md  edit
```

**W8 to W10, #9301: 10 more files**

The first is W8's. W9 and W10 wrote in the other nine, and again in files of the lists above. W11 and W12 added no file: they wrote in twelve and in eleven that these lists already hold.

```
core/deploy/tools/compose-portfolio.py  edit
core/deploy/tools/resolve-run-organization.py  edit
core/deploy/tools/tests/test_resolve_run_organization.py  edit
core/deploy/tools/add-organization.py  edit
core/deploy/tools/tests/test_add_organization.py  edit
core/deploy/tools/build-handoff-index.py  edit
core/deploy/tools/tests/test_build_handoff_index.py  edit
core/ADRs/ADR-243-portfolio-scoped-selection.md  edit
core/ADRs/ADR-247-organization-level-rollup.md  edit
core/ADRs/ADR-255-ended-organizations-damaged-rollup-halts-no-run.md  add
```

**NOT EDITED (release-wide explicit non-scope)**

```
core/governance/OPERATIONS.md  NOT EDITED
core/ADRs/ADR-245-organization-boundary.md  NOT EDITED
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/  NOT EDITED
core/deploy/tools/tests/fixtures/portfolio-composer-single-portfolio/  NOT EDITED
```

- **New executables.** Both `add` tools carry their allowlist row in the same wave. Their CI runner is the organization step in `release-tooling-smoke.yml` (macOS job), with the self-test also reached on Linux through self-test discovery.
- **`deploy.sh` changes in one condition.** Its settings lookup reads a composed portfolio page only while the per-run resolver counts fewer than two organizations. The plan first kept this file out, because a moved line breaks citations across the process catalog. #9301's first check needs the condition, the operator's size decision names the file, and no line is added or removed.
- **The combined registry page is generated.** Edit the shard, then regenerate `core/rules/bypass-mode-readiness.md`; never edit the page by hand.

### File Contention Map

**Inside the release.** Serial waves remove every write conflict. The rows show what a later wave must re-read.

| File | W1 | W2 | W3 | W4 | Handling |
|---|---|---|---|---|---|
| `docs/organizations.md` | ● | ● | ● | ● | One runbook section per wave; W5 reads it whole |
| `core/deploy/tools/README.md` | ● | ● | ● | ● | One entry per wave |
| `core/specs/operational-artifact-inventory.md` | ● | ● | ● | ● | W1 repairs § 10 first; later waves add rows and re-run its count |
| `core/deploy/tools/migration-harness.py` and its test | ● | ● | | | **Semantic.** Both change `admit()`. W2 starts from W1's merged-in state |
| `core/standards/entity-lifecycle-protocol-shared-portfolio.md` | ● | | | | W1 owns § 3.9 |
| Write guard, its test and its registry shard | ● | | | ● | W1 removes the filing gap from the header; W4 adds the disposal row |
| Combined registry page | ● | | | ● | Regenerated in each wave, never hand-merged |
| Controls register, rule view | ● | | | ● | Regenerated; read the highest control ID at authoring time |
| `pack.json`, overview view | ● | | | | W1 mints the new filing rule |
| Allowlist, self-test manifest, smoke workflow, placement standard | | | ● | ● | Appended rows |
| Three catalog pages that cite the registry by line | | | | | Not edited; run the citation check after each regeneration |

● planned. Nothing is conditional any more

The repairs and the reader change came after W5, also one writer at a time. They wrote again in the guide, the tools README, the inventory, the harness and its test, and the write guard's test. W6b also shares the write-back contract and `project-initiator` with W2. W4b to W4d and W6c came last: W4b to W4d wrote in the export and disposal tools, their suites and the guide, W6c in the harness, its suite and five texts of W1, W2 and W6b.

**Structural blast radius.** This release renames, moves and deletes nothing, so its mover set is empty. The only cross-release axis is the version slot; see D-Version.

**Parallelization Map, re-derived 2026-12-25T00:25Z** (replaces the 2026-11-29 map). I searched 755 open issues and 44 open milestones for the file names this plan's matrix had then. **25 of the 43 other open milestones share at least one.** Control: `deploy.sh`, which was not in the set then, matches 29. The readiness run counted 27 with a wider file list. A card that does not name its files is missed by both. **The reader change put 43 more files into the matrix, `deploy.sh` among them, and 60 packages. This map was not derived again, so read its counts as a lower bound.** The divergence check at Stage 9 and the sync before Stage 12 read the full list.

| Other milestone | Shared files | Kind | Handling |
|---|---|---|---|
| `entity-key-and-referential-contract` (#5843, #5847, #5850) | Entity schema, lifecycle matrix, lifecycle protocol | **Semantic** | #5850 decides what happens to references when a record goes away. Stage 5 of #9303 and #9304 states its rule so that card can adopt or change it |
| `index-and-tracker-carry-the-schema` (#5845, #5849) | Index builder, inventory, tools README | **Semantic if** S5-2 changes the index | Whichever merges second re-reads the query code |
| `conformance-and-stewardship-mechanized` (#5842), `cross-tier-rollup-resolves`, `corpus-drift-backfilled` | Index builder, entity schema, tools README | Contention | Re-read at sync |
| `disk-use-stays-bounded` | `autonomy-tiers.md`, placement standard | Contention | Check that both deletion rules read the same way |
| `obligations-get-runners` (#5905, #6436, #7185) | `autonomy-tiers.md`, allowlist, lifecycle matrix, lifecycle protocol | Contention | Re-read at sync |
| `detectors-match-the-property-not-the-spelling` | Filing guard | Contention | Re-read at sync |
| `every-ci-job-bounded-and-tiered`, `enforcement-surfaces-act` and four others | Smoke workflow, controls register | Contention | New suites also use that job's time limit; measure it in W3 |
| `cross-organization-writes-are-caught` (#460) | Nine files, all merged | Closed; nothing left | None |
| The remaining ten | Tools README, registry page, allowlist, manifest, `autonomy-tiers.md`, inventory or handoff framework | Contention, mostly added rows | None |

**Verdict:** no milestone blocks this one, and this one blocks none. One dependency direction only: the six upstream edges, all done.

## Implementation Sequence

| Wave | Card | Depends on | Lands |
|---|---|---|---|
| Commit 0 | plan file | — | this plan, transcribed with its nine survival elements |
| W1 | #9301 | — | the transition rule and the close, archive and reopen modes; the filing refusal; the two reader repairs; runbooks for changing jobs and for closing or reopening |
| W2 | #9304 | W1 | the two-act move mode; the CW-8 text; the move runbook |
| W3 | #9302 | W1 | the export tool with its verify command; the reusable file list; the values of `export_rule`; the export runbook |
| W4 | #9303 | W1, W3 | the disposal tool; its sign-off; the irreducible-human entry; the disposal runbook |
| W5 | release-wide | W1–W4 | regenerated catalog views, citation check, final guide read |
| W6a | #9304 | W2 | five corrections to the move, after its first Dev Testing |
| W6b | #9301 | W1, W6a | the reader change: the rule for a run on a project; the two labelling tools, the document index and the settings lookup; 31 skills; the texts. Its last pass, after W3d, is this plan and the packages |
| W3b to W3d | #9302 | W3, W6b's texts | repairs to the export tool, its suite and the guide, after its Dev Testing |
| W4b | #9303 | W4, W3d | repairs to the disposal tool after its Dev Testing; no listing while an owned path reaches the folder that all organizations share, in the export tool too |
| W6c | #9301, #9304 | W6a, W6b, W4b | small repairs after the second test of both: the harness, five texts and one package. The hub wrote two of its commits: the runs of a move go back last one first, and an arm that holds the new sentences |
| W4c | #9303 | W4b, W6c | repairs after the second test: files move through open folders only, every message on where files are goes by what was renamed, and more kinds of need keep a `.git` |
| W4d | #9303 | W4c | repairs after the third test: a run puts back and sends only what it moved itself, looks into its folder again before and after the send, and three more cases keep a `.git`. The hub wrote four commits of #9303 and #9304 after W4c: the last correction to a half-done move, the faster suite, one line of the disposal's suite, and the words of the undo's messages. After the pull request opened it renamed one helper of the harness's suite, whose name had the shape that a gate reserves for private notes |
| W7 | #9301 | the pull request, its Stage 7 report | one repair after the report: the short sentence of 14 skills also covers an organization that the request names; the same limit in `weekly-status-rollup`, where it was missing before this release; three corrections of words, in the guide and in the filing guard's registry page; the 15 packages |
| W8 | #9301, #9302, #9303 | the Stage 8 reviews | #9301: the composer's report line and refusals count the ids of another organization, and of a closed or archived one, instead of naming them; the harness's suite hears both output streams of every reader; two sentences of the guide. #9302 and #9303: the hub corrected six texts of the disposal, its guide and the entity schema |
| W9 | #9301 | W8, the second Stage 8 review | what a stop or a notice says of a damaged file: the composer, the run resolver, the export, the disposal and the harness count what belongs to a closed or an archived organization and never name it, also when the run is on that organization. A damaged rollup of one stops no run any more. A decision record for that rule. The hub wrote two commits beside it: one piece of advice of the disposal, now the same in its four messages, and one sentence of the entity schema |
| W10 | #9301 | W8, the second Stage 8 review; built beside W9 in other files | the same rule in the add tool, the document index and the handoff index: counted, never named. Adding an organization writes into no file of a closed or an archived one, also when the spec lists it |
| W11 | #9301 | W10, the Dev Testing of W9 and W10 | one reading, in one function, says whose a project is for every message that would name it: the composer, the harness, the add tool, the handoff index, the export and the disposal ask it. A table of cases holds it, for an active, a closed and an archived organization. Found beside the table and closed with it: a run without a named portfolio goes by that reading too; keying a Portfolio record stops when a project of an organization that has ended would change its owner; the finish of a half-done move, and a run or a check that meets a file it can't open, count such a project's files; adding an organization writes into none of its projects. The hub wrote one sentence of the contract |
| W12 | #9301 | the third review, and the operator's decision on it | the two cases that review left open. A rollup with no project record above it goes by the folder it lies in, like a project whose fields give it to nobody. The index query for one organization is refused where it cannot check whose the files are, as the query without `--organization` was. The table of cases has two more dimensions: no project record, and an owner key that is there and gives no organization. Written by the hub |

Fully serial: all four edit the guide and the tools README, and W1 and W2 edit the same function. Why #9304 comes second: it reuses W1's admission change while that is fresh, and it is needed by no later card.

**Merge or split:** neither. #9302 and #9303 share a file list but not a risk class (read-only against irreversible), so merging them would put a Tier-0 act inside an ordinary card. #9301 stays whole because its transition rule and the filing refusal answer the same question: what may still be written once an organization is closed.

### What one wave builds for another

| Wave | Item |
|---|---|
| W1 | The definition of "read" at the head of inventory § 10, as recorded in comment 8055270437 on #9937. Other words or another meaning go back to the operator first |
| W1 | The preview line for a project that names no portfolio also prints when the project has its own owner key |
| W2 | The names a move skips are exactly the ones #9302 lists as leftovers |
| W3 | The stop for an unfinished disposal, whole, from part 6 of #9303's amendment: 17 open reasons. Its shipped text does not say that the harness never writes `portfolio_id`; its repair list names the move command |
| W4 | The write guard's rows for the export tool's operator-only options as well as its own. Confirms that the open-move test finds an open move of any record |
| W4 | The guide's sentence on the sign-off, as the acceptance on #9941 words it (comment 8055557983) |

### Agent-Editability Read

**Derivation** — controls read at commit `5560c6276`:
- Tier-0 floor: `core/hooks/block-autonomy-ceiling.sh` — every `case "$ABS_TARGET"` block whose arms invoke `always_block "BLOCK-AUTONOMY-001"`: 2 blocks observed.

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

- Sanctioned-session gate: `core/hooks/block-skill-direct-edit.sh` — `SKILL_SCOPE_RE` = `(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$`; arming key = the per-skill migration marker; exemption list = `undetermined` (deployed file, not read).

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #9301 | the other 35 rows | ∅ | ∅ | unconstrained | mixed | ordinary Engineering spoke |
| #9301 | 32 rows: the 31 `SKILL.md` files and `operations/skills/file-router/references/routing-patterns.md` | ∅ | **hit** | skill gate | mixed | inside a skill-editor Targeted-edit session per skill, then one package rebuild at the end |
| #9304 | ten rows | ∅ | ∅ | unconstrained | mixed | ordinary Engineering spoke |
| #9304 | `operations/skills/project-initiator/SKILL.md` | ∅ | **hit** | skill gate | mixed | inside a skill-editor Targeted-edit session, then the package rebuild |
| #9302 | all 10 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |
| #9303 | all 16 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |

Probe P-2 recorded both intersections as empty at Stage 4; #9304's skill row was added at Stage 5, and #9301's with the reader change. Neither control's file has changed since the commit above. "Unconstrained" means no control refuses the write; every change still needs this plan's approval. `core/specs/autonomy-tiers.md` deserves a named look at Stage 9, because W4 adds a permanent operator-only act to it; see D-Operator-Only-Act.

## Integration Points

Each design carries its integration criteria, `INT-1` to `INT-4`, in the comment § Scope names. The reader change has its own, `IAC-1` to `IAC-4`, in amendment 2 of #9301, with `IAC-2` as comment 8072198328 words it. Stage 7 runs them with the card that comes later in the order. The harness interface W2 to W4 use (`ORG_STATES`, `Plan.effects`, `admit()`) is W1's; the listing W4 uses (`organization_listing()`, `listing_digest()`, `unfinished_disposals()`) is W3's.

### Tier-A activated design artifacts

All in `docs/organizations.md`, graded at Stage 13: `organization-lifecycle` and `change-jobs` (#9301), `move-work` (#9304), `export-organization` (#9302), `dispose-organization` (#9303). The owner table in `core/schemas/sqlite-index-schema.md` is refreshed with #9301.

## Risk Register

| ID | Class | Risk | Likelihood · impact | Mitigation and owner | Tier |
|---|---|---|---|---|---|
| R1 | Planning | **Size is above the band by operator Override.** 48 raw, 62 effective, exactly at the ceiling | Certain · Medium | Any recount above 62 returns to the operator, and so does a file count above 156. Hub | CHEAP |
| R2 | Planning | Settled: #9304 is a harness mode, 11 files, L | — | None left | CHEAP |
| R3 | Data loss | Disposal removes something it should not | Low · Severe | Archived organizations only; full list first; unplaceable files never taken; nothing inside the platform repository; the Trash, never `rm`. #9303 engineer | IRREVERSIBLE once the Trash is emptied |
| R4 | Control | The disposal sign-off can be produced by a program on the same account that sets out to imitate the operator | Medium · Severe | **Accepted by the operator, 2026-12-24** (comment 8055270687). Stated in the guide and shown at Stage 9; a stronger check for all the organization tools is a follow-up. #9303 engineer | MODERATE |
| R5 | Correctness | A criterion passes because an older control refuses first | Medium · High | Control arms: the same write accepted while the organization is active (5), the same filing accepted to an active tracker (6). #9301 engineer | CHEAP |
| R6 | Integrity | A move stops half way and leaves a record with no owner | Medium · High | By design no organization owns it until the move is finished or put back; every other harness plan stops, and both ways out are printed. #9304 engineer | MODERATE |
| R7 | Completeness | An export looks complete but left files out | Medium · High | The manifest lists what was left out and why; a non-zero exit until the operator accepts it. #9302 engineer | CHEAP |
| R8 | Recovery | After a disposal the organization count drops, and an old unkeyed snapshot is read again | Low · High | The Organization record stays, `archived`; CIAC-3. #9303 engineer | MODERATE |
| R9 | Catalog drift | A registry edit moves cited lines and turns the catalog checks red | High · Low | Run `python3 core/deploy/tools/build-process-catalog.py build --check` and `anchors resolve --check` in every wave that touches the registry. Each engineer | CHEAP |
| R10 | CI time | Two new suites push the macOS job towards its limit | Medium · Medium | Record the job's time before and after W3; look for the cause, never raise the limit. #9302 engineer | CHEAP |
| R11 | Platform | The hosted macOS runner's Trash may not behave like a desktop's `[ASSUMPTION – CONFIRM: it does]` | Medium · Medium | A replaceable mover, with a stand-in for Linux; the first CI run of W4 settles it. #9303 engineer | CHEAP |
| R12 | Contention | The follow-ups of milestone #460 edit the harness and `org-scan.py` while this runs | Medium · Medium | Re-sync before each wave; merges one at a time on the merge coordinator's go. Hub | CHEAP |
| R13 | Fixtures | A changed shared fixture breaks other suites | Low · Medium | Both composer fixtures stay unchanged; every new state is built in a temporary copy, with every project keyed (#9584). All engineers | CHEAP |
| R14 | Live data | A test or a runbook walk touches real organization data | Low · Severe | Synthetic trees only, `org-a` and `org-b`. No mode or tool of this release runs on live data before the release is done | IRREVERSIBLE |

## Delivery Strategy

- **Before Stage 6:** the hub commits this plan as Commit 0, with the nine survival elements, and re-reads `origin/main`, the tags and the highest decision-record number.
- **Each wave:** sync `origin/main` by merge, build, show the arms failing and then passing, run the commit close-keyword check, push, and post the wave's evidence.
- **Before Stage 12:** sync again, run the catalog build check and the citation check, re-run the plan verifier, and read every check on the pull request, required or not.
- **Merge:** one at a time, on the merge coordinator's go, with a merge commit. Then read every push-triggered check on `main`.
- **After the merge:** deploy, refresh the hooks (the filing guard, the write guard and the scan core run from deployed copies), and run the drift check.
- **Live data:** nothing in this release closes, moves, exports or disposes of a real organization. The operator's first use follows the runbooks.
- At Stage 13, mark #9301, #9302, #9303 and #9304 as done through the pull request's reference block only.

## Stage Applicability Matrix

| Stage | #9301 | #9304 | #9302 | #9303 | Why |
|---|---|---|---|---|---|
| 5 Solutioning | Yes | Yes | Yes | Yes | Each card has an open design choice (table below). Each gets a design spec and its own adversarial review, both finished before the Collective Review scope-lock |
| 6 Engineering | W1, W6b, W6c | W2, W6a, W6c | W3, W3b to W3d | W4, W4b to W4d | Serial, one writer on the branch |
| 7 Dev Testing | Yes | Yes | Yes | Yes | Every new arm is shown failing without its change before it is accepted. The branch tests came before the pull request, and each round of repairs was tested again by a tester who had no part in it |
| 8 QA | Yes | Yes | Yes | Yes | Per-criterion verdicts against the Verification Plan |
| 9 Plan Review | Release | | | | Deep review under either class |
| 10–11 | Compressed | | | | Git-native release |
| 12 Execute, 13 Close | Release | | | | Hooks and the scan core are deployed copies, so Stage 12 includes a hook refresh and a drift check |

### Stage 5 answers, settled

| # | Card | Question | Answer |
|---|---|---|---|
| S5-1 | #9301 | Where do close, archive and reopen live? | Three modes of the harness, previewed by default and applied on the plan digest. Lifecycle protocol § 3.9 names the harness |
| S5-2 | #9301 | What does a document-index query without `--organization` return? | It leaves out files of closed and archived organizations and prints how many. Every query and dump needs `--root`, on every install |
| S5-3 | #9301 | Is the filing refusal always on, and does it need its own rule ID? | Always on, matching the write guard's refusal of a write into a closed organization. A new ID, so its log rows can be told apart |
| S5-4 | #9301 | What happens to the organization's portfolios at close? | They keep their state and owner key; the preview lists them. § 3.9 re-keys nothing |
| S5-5 | #9304 | What state does a stop between the two acts leave? | Nothing places the record, so no organization owns it. The composer and both resolvers report it, the harness takes no other work, and the same command finishes the move |
| S5-6 | #9304 | Do a project's files move with its key? | No. The tool changes ownership and lists every file still in the old home |
| S5-7 | #9302 | Which data classes are in the bundle? | The classes the export runbook names. Neutral, unassigned, unplaceable and other organizations' files are numbered in the manifest with the reason, never taken and never named |
| S5-8 | #9302 | What are the values of `export_rule`, and what does an absent one mean? | `allowed`, `approval-needed`, `not-allowed`, in the entity schema. Absent means allowed, and the manifest says no rule was set. Any other value stops the export until the operator approves |
| S5-9 | #9303 | What counts as the operator's sign-off? | No agent session, a real terminal, the digest of the written list, and the organization id typed in. Its limit is R4, accepted by the operator |
| S5-10 | #9303 | How are single lines in shared files removed? | Listed as edits the operator makes, not carried out by the tool in this release |
| S5-11 | #9303 | What happens to leftover copies the harness made? | Their own group in the list, with a stated outcome. The output never says the data is gone while copies remain |

## Verification Plan

**Criterion baseline**: #9301 has 6, #9304 has 4, #9302 has 4, #9303 has 5. 19 rows. #9301's first and second criteria carry the operator's wording of 2026-12-24 (comment 8055270437 on #9937); no count changed. Since the reader change their evidence stands in three suites, so each of the two probes names the arms it rests on. The arms of one tool each, in the suites of the add tool, the handoff index, the export and the disposal, run beside them. A changed count means the rows must be bound again.

`ac_baseline: { #9301: 6, #9304: 4, #9302: 4, #9303: 5, read_at: 00a8020d2759cdf8340a03b13a0981ba5b2e18aa }`

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #9301 | AC-1 | `grep -h -F -e "def org_close_leaves_every_reader(" -e "def org_name_table(" -e "def org_name_table_rollups(" -e "def org_name_table_previews(" -e "def node_tools_leave_out_an_ended_organization(" -e "def settings_lookup_reads_no_page_beside_two_organizations(" -e "def dangling_rows_of_an_ended_organization_left_out(" -e "def skills_ask_whose_project(" core/deploy/tools/tests/test_migration_harness.py core/deploy/tools/tests/test_build_doc_index_owner.py core/deploy/tests/test_context_surfaces_corpus.py` exactly 8 | The arms run every tool reader on a two-organization tree, one closed; none reads it, as inventory § 10 defines reading; protection unchanged; the guard refuses a write. The last arm reads that each skill with a row in § 10 asks the per-run resolver first |
| #9301 | AC-2 | `grep -h -F -e "def org_archive_read_by_protection_only(" -e "def org_name_table(" -e "def org_name_table_rollups(" -e "def org_name_table_previews(" -e "def node_tools_leave_out_an_ended_organization(" -e "def node_tools_and_the_index_agree(" -e "def dangling_rows_of_an_ended_organization_left_out(" -e "def skills_ask_whose_project(" core/deploy/tools/tests/test_migration_harness.py core/deploy/tools/tests/test_build_doc_index_owner.py core/deploy/tests/test_context_surfaces_corpus.py` exactly 8 | With two or more organizations, only the protection list, Check 84 and the sweep read it, and the operator's own export or disposal. The two labelling tools and a document-index query without `--organization` leave out an archived one too |
| #9301 | AC-3 | `grep -c -F "def org_reopen_through_harness" core/deploy/tools/tests/test_migration_harness.py` at least 1 | `closed` returns to `active`; reopening an archived one and archiving an active one are refused |
| #9301 | AC-4 | `grep -c -F "def org_lifecycle_runbook_walk" core/deploy/tools/tests/test_migration_harness.py` at least 1 | The runbook's commands run in order on the fixture copy |
| #9301 | AC-5 | `grep -c -F "def org_transition_locked_field_refused" core/deploy/tools/tests/test_migration_harness.py` at least 1 | The harness refuses `organization_name` at archive; the same edit is accepted while active |
| #9301 | AC-6 | `grep -c -F "[state:closed]" core/hooks/tests/block-scope-segregation.test.sh` at least 1 | Closed and archived trackers refused; the same filing to an active tracker accepted |
| #9304 | AC-1 | `grep -c -F "def org_move_two_acts" core/deploy/tools/tests/test_migration_harness.py` at least 1 | Deregister, then register and re-emit; a stop between them is reported and can be finished |
| #9304 | AC-2 | `grep -c -e "\[3c-change\]" -e "\[10-rehome\]" core/hooks/tests/block-org-write-guard.test.sh` at least 2 | Regression: both arms ship today and stay green. The first covers `owner_org_id`, the second `portfolio_id` |
| #9304 | AC-3 | `grep -c -F "def org_move_outputs_follow" core/deploy/tools/tests/test_migration_harness.py` at least 1 | The composed body, not its report line, drops the project for one organization and gains it for the other |
| #9304 | AC-4 | `grep -c -F "### Move work between organizations" docs/organizations.md` at least 1 | The runbook covers files left behind and the document-index rebuild |
| #9302 | AC-1 | `grep -c -F "def export_writes_manifest_and_checksums" core/deploy/tools/tests/test_export_organization.py` at least 1 | Every file has a checksum; everything left out is listed with a reason |
| #9302 | AC-2 | `grep -c -F "def export_verify_rejects_tampered_copy" core/deploy/tools/tests/test_export_organization.py` at least 1 | A clean copy passes; a changed, a missing and an extra file each fail |
| #9302 | AC-3 | `grep -c -F "def export_leaves_source_unchanged" core/deploy/tools/tests/test_export_organization.py` at least 1 | Every source location is identical before and after |
| #9302 | AC-4 | `grep -c -F "### Export an organization" docs/organizations.md` at least 1 | The runbook says what the bundle does not hold |
| #9303 | AC-1 | `grep -c -F "def dispose_lists_every_file" core/deploy/tools/tests/test_dispose_organization.py` at least 1 | Full list without sign-off; leftover copies in their own group |
| #9303 | AC-2 | `grep -c -F "def dispose_refuses_without_sign_off" core/deploy/tools/tests/test_dispose_organization.py` at least 1 | Refused without the operator's explicit sign-off: with none, with a stale list digest, and outside a terminal; nothing moved. The act stands on the irreducible-human list (item 9) and in the write guard's list of operator acts (`BLOCK-ORG-WRITE-012`): read both |
| #9303 | AC-3 | `grep -c -F "def dispose_uses_trash_only" core/deploy/tools/tests/test_dispose_organization.py` at least 1 | The mover is the only removal path; the output says emptying the Trash is irreversible |
| #9303 | AC-4 | `grep -c -F "### Dispose of an organization" docs/organizations.md` at least 1 | The runbook states what stays; CIAC-3 grades the kept protection |
| #9303 | AC-5 | `grep -c -F "def dispose_keeps_organization_count" core/deploy/tools/tests/test_dispose_organization.py` at least 1 | The resolver reports the same `organization_count` before and after; a Stage 8 read covers the scheduled-task half |

I ran the plan verifier on this draft at the pin. It read all 19 rows and graded 1 PASS (the shipped regression arm), 11 FAIL and 7 ERROR (the suite file does not exist yet). That is the expected state before any work.

**Release-wide assertions**

| Assertion | Method | Expected |
|---|---|---|
| The write guard no longer lists the filing gap | `grep -c -F "A filing to the tracker of a closed or an archived organization" core/hooks/block-org-write-guard.sh` expect 0 | 0. It reads 1 at the pin, which is the control |
| Shared composer fixtures unchanged | `git diff --name-only origin/main...HEAD -- core/deploy/tools/tests/fixtures/portfolio-composer-two-organization core/deploy/tools/tests/fixtures/portfolio-composer-single-portfolio` expect 0 | 0 |
| `deploy.sh` is an edited file of this release | `git diff --name-only origin/main...HEAD -- core/deploy/deploy.sh` expect 1 | 1 |
| In `deploy.sh`, only the one condition changes | declared, verification deferred to `git diff --numstat origin/main...HEAD -- core/deploy/deploy.sh` and to the arm `settings_lookup_reads_no_page_beside_two_organizations`, which runs the shipped function and fails when the condition is taken out or changed | 8 lines added and 8 removed, all in `resolve_platform_config()`: the condition and the seven comment lines above it. The arm passes |
| The packages of the 31 edited skills, and no other | `git diff --name-only origin/main...HEAD -- packages` expect 62 | 62 |
| Close keywords in commits | declared, verification deferred to `core/deploy/tools/check-commit-close-keywords.py` in CI and before each push | exit 0 |
| Catalog views and citations current | declared, verification deferred to `process-catalog-check.yml` on the release PR | green |

**Rules for every wave**
- Each behaviour arm is shown failing with its change taken out, before Dev Testing. The evidence goes in the wave's comment.
- Spokes run single test files and lints. The hook harness, the install suites and the full suites run in CI only.
- Arm names above are binding. A wave that renames one updates its row in the same commit.

## Cross-Issue Acceptance Criteria

- [ ] **CIAC-1 (#9301 × #9304 on `core/deploy/tools/migration-harness.py`):** one admission function judges both cards, so a move whose source or destination organization is not `active` is refused. *Method:* `grep -c -F "def org_move_refused_unless_both_active" core/deploy/tools/tests/test_migration_harness.py` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-2 (#9302 × #9303 on the list of one organization's files):** disposal accounts for exactly the files the export listing takes and leaves out, plus its two named extra groups. *Method:* `grep -c -F "def dispose_list_matches_export_list" core/deploy/tools/tests/test_dispose_organization.py` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-3 (#9301 × #9303 on the Organization record):** disposal accepts only an `archived` organization and leaves its record `archived` with its protection. *Method:* `grep -c -F "def dispose_requires_archived_and_keeps_record" core/deploy/tools/tests/test_dispose_organization.py` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-4 (#9301 × #9302 on a closed organization's records):** export works on a `closed` and on an `archived` organization, which every other reader leaves out. *Method:* `grep -c -F "def export_reads_closed_and_archived" core/deploy/tools/tests/test_export_organization.py` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-5 (#9301 × #9302 × #9303 × #9304 on `docs/organizations.md`):** the guide holds one runbook for each act, five in all. *Method:* `grep -c -E "^### (Change jobs|Close, archive or reopen an organization|Move work between organizations|Export an organization|Dispose of an organization)$" docs/organizations.md` at least 5. *Graded at Stage 9 QC3.5 on the merged PR.*

These probes grade that each arm exists. The suites' own CI runs grade what the arms do. All five read 0 at the pin; the control `grep -c -E "^### Add an organization$" docs/organizations.md` reads 1.

Lint result on this plan: `CIAC-LINT-SUMMARY declared=5 parsed=5 clean=5 declared-deferral=0 flagged=0`

## Cross-PR Overlap Audit

### Baseline SHA

`5560c6276b43bff68fb44a4eb3c372d25f60c52c`.

### In-Flight Release Roster

Read again just before the pull request opened, 2026-12-26 (Saturday): no other pull request is open. #9885 (`plan-verifier-never-passes-unread-rows`, 19 files, none of them of this plan) merged on 2026-12-25 and changed the plan verifier; the verifier was run again on this plan after `main` was taken in. The other four of the Stage 4 roster are merged and lie inside the branch's starting point.

## Version, Class and Stamps

### D-Version

- **Mode:** `versioned`, trigger WV-1. **Bump class: minor**, provisional `v7.09`. The highest tag on the remote is `v7.08`.
- **Basis:** two new operator tools and four new harness modes: close, archive, reopen and the two-act move; no input a shipped command accepts today is removed, except that a document-index query or dump now needs `--root`. 31 skills change: each asks whose project it is before it touches a project's files. With two or more organizations a skill then leaves two kinds of project alone and says why: one of a closed or an archived organization, and one with no owner. With zero or one organization a skill goes on as before, except where a second Organization record cannot be read, or where the platform checkout has no run resolver and the records cannot be counted. `project-initiator` also has a new hand-over sentence.
- The operator renders the class at Stage 9. The number binds only at the Stage 12 claim.

### Release Class

`cross-cutting`, on trigger (c): four compositional edges between the cards. Operator decision, 2026-12-24.

### Stamp Manifest

| Surface | Token | Stamped by |
|---|---|---|
| The plan file, § Header, Version cell | the release-version token, once | `release/tools/claim-version.sh` at the Stage 12 claim |

No other file carries it. The 31 skills carry the provisional number itself in their `version:` line. If the number changes before the claim, those lines change and the packages are built again.

## Commit-0 Version Re-Verify Record

The Commit 0 comment on #9945 records the re-verify: the tag read, the next free number for `minor`, and the stamp check.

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
| Before the merge | Revert the wave's commits on the branch; later waves are re-checked | CHEAP |
| After the merge | A revert pull request, then a deploy and a hook refresh. The version tag stays and the rollback is recorded | MODERATE |
| A close done in error, by an operator | Reopen, while the organization is `closed`. An archived one cannot be reopened, and the runbook says so before the archive step | CHEAP, then IRREVERSIBLE at archive |
| A wrong move, by an operator | Move it back. Both acts leave a record | CHEAP |
| A wrong disposal, by an operator | Put the files back from the Trash. After it is emptied there is no way back | IRREVERSIBLE |

## Operational Deployment Manifest

| Surface | Step at Stage 12 |
|---|---|
| The filing guard, the write guard and the scan core | Hook refresh, then the drift check. They run from deployed copies |
| The 31 edited skills: `artifact-generator`, `artifact-lint`, `change-management`, `comms-writer`, `daily-status`, `delivery-engine`, `eval-writer`, `file-router`, `generated-cleanup`, `health-check`, `intake-desk`, `pmo-business-analyst`, `pmo-knowledge-manager`, `pmo-ocm-lead`, `pmo-portfolio-manager`, `pmo-process-designer`, `pmo-product-owner`, `pmo-program-coordinator`, `pmo-program-manager`, `pmo-project-manager`, `pmo-qa-auditor`, `pmo-release-train-engineer`, `pmo-scrum-master`, `pmo-technical-analyst`, `pmo-technical-program-manager`, `pmo-tier-1-support`, `pmo-tier-2-support`, `ppm-agent`, `project-initiator`, `tracker-manager`, `weekly-status-rollup` | Skill deploy, each named. `file-router` also carries a changed reference page |
| The workspace charter's template, one sentence | The operator's surfaces update. A skill deploy does not carry it |
| The two new tools | Their allowlist rows go live with the operator's surfaces update |
| The rules mirror | Deploy, then the mirror check |

No schema migration and no memory eviction.

## Deviation Log

| # | Stage | What was decided or changed | Authority |
|---|---|---|---|
| DEV-1 | Readiness | Started before milestone 460 had closed; the problem evidence rests on the operator's word; four cards in one release; four criteria added for work handed over by earlier milestones | Operator, 2026-12-24 |
| DEV-2 | 4 | Class `novel` → `cross-cutting`; size ceiling 62 effective | Operator, 2026-12-24, comment 8051239369 on #9935 |
| DEV-3 | 5 | #9301, first and second criteria reworded | Operator, 2026-12-24, comment 8055270437 on #9937 |
| DEV-4 | 5 | The limit of #9303's sign-off accepted; no login-password prompt | Operator, 2026-12-24, comment 8055270687 on #9944 |
| DEV-5 | 5 | Files settled at 22, 11, 10 and 16; all conditional rows resolved; first skill edit of the release (#9304) | Collective Review and Plan Amendment 1, comments 8055608736 and 8055610926 on #9935 |
| DEV-6 | 5 | The plan's answer to S5-5 replaced: between the two acts of a move no organization owns the record | The same |
| DEV-7 | 5 | Adding an organization is refused while another is closed and the handoff file is still shared | Hub, comment 8053410138 on #9937; named at Stage 9 |
| DEV-8 | 7 | The reader change. To the first test's finding that two tools and the skills still read a closed organization's project, the operator answered "Fix them now", and to its size "Approve up to 156". The design is amendment 2 of #9301. Its review was accepted with changes: 31 skills are edited, not 36, because five release role skills open no project's file; that is named at Stage 9. The size grants G3-12 and G3-15 were given when #9301 had 22 card surfaces; it now has 67. The points do not move: 48 raw, 62 effective | Operator, 2026-12-25, comments 8068460217 and 8070617595 on #9949. Design 8070082755 and the review's outcome 8072198328, both on #9937 |
| DEV-9 | 6 | Additions to that design, made while the skills were built. A file a run did not open is reported as not read, never as absent or empty. A run asks for each project its first call did not name. An answer handed on by another skill counts only for the project it was asked about. A run asks nothing about a project folder it creates itself. An item with no match or a weak one is held where it arrived when a project was left out. `weekly-status-rollup` asks for every project it opens, and the intake sweep's placement step asks too | Hub, comments 8074585425, 8074891596, 8075026472, 8075131326, 8075500657, 8075686431 and 8075911432 on #9949 |
| DEV-10 | 7 | Repairs after the first Dev Testing. #9304: five corrections to the move in the harness, with their arms and the runbook. #9302: the export tool waits or stops in more unclear cases and says why, with its suite, the guide and one row of the entity schema. No criterion and no size changed | Hub. #9304, on #9950: 8069281287, 8069306447, 8072055678, 8072191537. #9302, on #9951: 8077756721, 8077899522, 8080714158, 8081317058, 8081433589, 8084047103, 8084667417, 8084697162, 8085911455 |
| DEV-14 | 8 | One file joins the release, `core/deploy/tools/compose-portfolio.py`, which makes 142 without this plan, under the operator's ceiling of 156. The Stage 8 review found criteria 1 and 2 of #9301 not met: on standard error the composer named projects and portfolios of a closed or archived organization. It did so before this release, and the criterion is new. The arms bound to the two criteria read standard output only; they read both streams now, and no other reader failed them | Hub, comment 8101954719 on #9953 |
| DEV-16 | 8 | A repair after the last review pass. The third Stage 8 review rejected #9301 for two open cases. The exit rule allowed no fourth pass and left the choice to the operator, who chose to repair both, with a check of only this change by the independent tester. That check is not an acceptance review, so no reviewer has accepted #9301 at this head. What changes beyond the two cases: a file outside any project, in the folder of an organization that has ended, is counted and not named in another organization's lists, also when it carries that other organization's key; the tool that adds an organization refuses such a file earlier and with another reason, and never wrote into one; what an export takes and what a disposal would move did not change. One new arm holds this. The query's refusal is new for two or more organizations, also when all are active. No file joined, no criterion changed. The check found one more case, which the contract lets be read in two ways; it is not repaired and goes to the operator | Operator, 2026-12-27, comment 8123661926 on #9953; named to the operator at Stage 9 |
| DEV-15 | 8 | Nine more files join the release for #9301, which makes 151 without this plan, under the ceiling of 156. The second Stage 8 review found the first two criteria not met again, one step earlier than before: a stop or a notice could name a damaged file of a closed or an archived organization. The rule stands where the files are read now, for every tool with a row in inventory § 10, and it has no exception for an organization that the run names or lists. Its files are counted; only its own export or disposal names them. What else changes: a damaged rollup of such an organization stops no run (ADR-255, Proposed, narrows a clause of ADR-243 and of ADR-247); adding an organization writes into none of its files; keying its Portfolio record stops when that would clear the key of one of its projects. The Dev Testing of this repair found the two criteria met in part: for one state of a project's own fields, two tools did not agree on whether its owner can be told. That is repaired in W11, for every state, before the third review. The meaning of "read" and the words of the criteria did not change. **This is the third round of Stage 8 for the card, one more than the loop limit allows. The hub flagged it before the build, and starts no fourth** | Hub, comments 8103526606, 8104106657, 8104406831, 8107261591, 8107329439, 8111301740 and 8116947191 on #9953; named to the operator at Stage 9 |
| DEV-13 | 7 | A repair of #9301 after the pull request opened. The Stage 7 report failed the card on one finding: the short sentence that 14 skills carry left out one case of the rule in the write-back contract § 8.6, the organization that a request names. The sentence has the case now, with the limit that the longer text sets. A search of every skill that asks this question found one more place without that limit, in `weekly-status-rollup`, and it is closed too. Every file was in the release already | Hub, on the independent report posted on #9949 |
| DEV-12 | 7 | Repairs after the second tests, for #9304 after a third, and for #9303 after a third and a fourth. #9301 and #9304: small repairs to the harness, five texts and one package; a rollback of a run of a move is refused while a later run on the same record stands; and a half-done move is reported again after an act that had left its record is rolled back. #9303: no file moves out of a folder the list did not see, no message says that nothing moved when something did, and a `.git` or a file that others lean on stays; a run puts back and sends only what it moved itself, looks into its folder once more before and after the send, and says what an undo cannot know. The disposal's suite asks the path library once for each arm, a third less processor time, with every arm and fault kept. No criterion, no file count and no size changed | Hub. #9301, on #9949: 8086999380, 8087020333, 8090727663. #9304, on #9950: 8087589585, 8087727741, 8090727952, 8093619898, 8093989523. #9303, on #9952: 8086568024, 8086747841, 8088960149, 8090061539, 8090159183, 8093413639, 8093989053, 8095288281, 8097831368, 8099499841 |
| DEV-11 | 6 | In `pmo-product-owner` the sentence on whose project it is stands as a paragraph of its own | Operator, 2026-12-25, comment 8084814883 on #9949 |

Minor review findings are settled in the outcome comments on #9938, #9942, #9943 and #9944.

## Verification Evidence

Each wave and each test records its evidence on its sub-task. The rows here say where, and what the last one read.

| Stage | Card | Evidence | Result |
|---|---|---|---|
| 7, branch tests | #9301 | #9949, comment 8093340408, and the decision 8093493072 | The six repairs hold at `52db613d2`. Two Informational findings on what the arms notice go into a follow-up |
| 7, branch tests | #9304 | #9950, comments 8093340861 and 8095053369, and the decisions 8093619898 and 8095074589 | The four checks hold at `42abeda1f`; 82 of 82 arms. F-13, a known limit that stops work and hides nothing, is named at Stage 9; F-10 to F-16 go into a follow-up |
| 7, branch tests | #9302 | #9951, comment 8084667417, the decision 8084697162 and the last repairs 8085911455; the later changes to the export tool on #9952, comment 8095017369 | All four criteria hold at `ac3f7a6d1`; the suite is 55 of 55 at `42abeda1f` |
| 7, branch tests | #9303 | #9952, comments 8095017369 and 8099313694, and the decisions 8095288281 and 8099499841 | The five criteria hold and N-1 to N-7 are repaired, tested at `709e0e5fe`; no Major. One finding is corrected in words by the hub, `a0c94bc65`, which Stage 8 reads first. Three go into a follow-up. Whether a computer that keeps programs out of the Trash stops the tool is read from the pull request's run with the real Trash |
| Before the pull request | all | The local suites and the plan verifier, run again after `main` was taken in | All twelve suites pass at `31279fa4f`: harness 82 of 82, add 33, disposal 42 of 42 (one more needs the real Trash), export 55, person keys 33, crossing sweep 148, path resolver 40, run resolver 71, document index 75, fan-out 14 with 21 of 21 mutants red, handoff index 28, context surfaces 27. The plan verifier: 37 pass, 0 fail, 4 left for the pull request |
| 7, the report on the pull request | all | The four reports on #9949, #9950, #9951 and #9952, by a tester who wrote nothing in this release | #9304, #9302 and #9303 pass. #9301 failed on one finding, repaired in W7 and read again by the same tester. On the first head with a full run, `642669001`, 67 of 67 checks pass, 26 of 26 required. There the disposal ran once into the runner's real Trash: 43 of 43 arms, and both looks into the Trash worked. That runner lets a program open the Trash, so a computer that refuses is not tested |
| 8, first two passes | all | The QA records on #9953, #9954, #9955 and #9956, and the decisions 8101954719 and 8103526606 | #9302, #9303 and #9304 accepted. #9301 was sent back twice: for QF-01, repaired in W8, and for QF-05, repaired in W9 to W11 |
| 7, after the second return | #9301; one line each for #9302 and #9303 | #9949, comments 8111203416 and 8116805525; #9951, 8116805943; #9952, 8116806301; the decisions 8111301740 and 8116947191 on #9953 | At `83f2711f0` the tester found F-16. At `adc376ecf` it is closed, with QF-05: criteria 1 and 2 are met, no Blocker and no Major is open, and the criteria of #9302 and #9303 still hold. F-17 is settled by one line in the contract; F-18 is corrected |
| Before the push of the repair | all | The local suites, whole | All pass at `adc376ecf`: harness 85 of 85, export 58, disposal 44 (one more needs the real Trash), add 41, document index 81, handoff index 29, run resolver 72, path resolver 40, person keys 33, crossing sweep 148, fan-out 14 with 21 of 21 mutants red, context surfaces 27, protection list 122. The five that read the last change of words and of one test ran again at `00a8020d2` |
| 8, third and last pass | all | #9953, comment 8117599346; #9954, 8117599945; #9955, 8117239350; #9956, 8117239783 | Read at `7d023311f`. #9302, #9303 and #9304 stay accepted, before W12. #9301: REJECT recommended, criterion 1 met in part and criterion 2 not met, for two open cases; criteria 3 to 6 met |
| 7, the targeted check of W12 | #9301 | #9949, comment 8124487258 | At `4da0c6d4e`, by the same independent tester. Both repairs do what they say; none or one organization: same bytes. One more case that the contract lets be read in two ways, one wider effect that no test held then, and a neighbouring place in the index that did not change go to the operator. Not an acceptance review |
| The pull request at `7d023311f` | all | The checks of #9967 | 61 pass, 6 fail, for four reasons. The signature check could list only 250 commits, repaired on `main` in #9969. A test planted a fault that a newer Python no longer sees. A reviewed list in a hook test lacked one name. Two walks in a test looked like walks of the repository. The last three are repaired on this branch, in tests only |
| Before the push of W12 | all | The local suites, whole | All pass at `e357f7fc8`: harness 86 of 86, export 58, disposal 44 (one more needs the real Trash), add 41, document index 81, handoff index 29, run resolver 72, path resolver 40, person keys 33, crossing sweep 148, fan-out 14 with 21 of 21 mutants red, context surfaces 27, corrections 5, protection list 122. Six of them ran a second time with the file checks of a newer Python, as the CI machine has it, and pass too |

## Deployment Execution Log

None yet. Filled at Stage 12.

## Issue References

References #9301, #9302, #9303, #9304. Epic: #9279.
