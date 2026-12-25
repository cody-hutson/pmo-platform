---
title: Release Plan — organizations-close-cleanly (close, move, export and dispose of an organization)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump class minor, v7.08 provisional; the operator renders the class at Stage 9, and the number binds only at the Stage 12 atomic claim)
milestone: organizations-close-cleanly
release_class: cross-cutting
reversibility: MODERATE / Confidence HIGH for the code (one merge commit, reverted as a unit); an act the operator runs with the new tools stays after a revert, by design
---
# Release Plan: organizations-close-cleanly — an organization can end, move its work, leave with its records, and be disposed of

This file states the plan as it stands at Engineering Commit 0. It folds in the approved Stage 4 plan, Plan Amendment 1 and every operator decision to date. § Deviation Log lists each one with its comment id. The design detail stays in the Stage 5 comments that § Scope names; where a design and its amendment differ, the amendment wins.

Terms: "the harness" is `core/deploy/tools/migration-harness.py`. "The write guard" is `core/hooks/block-org-write-guard.sh`. "The filing guard" is `core/hooks/block-scope-segregation.sh`. "The guide" is `docs/organizations.md`.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor, `v7.08` provisional. The operator renders it at Stage 9 |
| **Date Created** | 2026-12-25 (Friday, UTC) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Approved. Stage 4 plan approved and scope locked on 2026-12-25 (UTC) |
| **Branch** | `release/organizations-close-cleanly` |
| **PR** | none yet; opened at Stage 6, once current `origin/main` is merged in and the coordinator has been told |
| **Milestone** | `organizations-close-cleanly` (milestone 463, epic #9279) |

**Baseline pin:** `origin/main` = `5560c6276b43bff68fb44a4eb3c372d25f60c52c` (`5560c6276`). Every line number, count and "reads 0" in this file was read there. The branch starts at `32c7a5bbe`, 12 files later; none of them is a tool or a hook, and `docs/organizations.md` is one. Stage 9 re-checks divergence against this pin.

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-24, domain: software }`

## Summary

- **Scope.** Four cards, 48 raw points, 62 effective, 38 different files.
- **Order.** Commit 0, then W1 (#9301), W2 (#9304), W3 (#9302), W4 (#9303), W5 (release-wide). One branch, one pull request, one merge.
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
| #9301 | Organizations close, archive and reopen through the tool | XL, 16 | 22 | #9937: 8052285845, 8052413525, amendment 8053387412 | #9945 |
| #9304 | Moving a project or record between organizations is two verified acts | L, 8 | 11 | #9939: 8054184908, amendment 8054960540 | #9946 |
| #9302 | An organization's records export as a verifiable bundle | L, 8 | 10 | #9940: 8053177775, amendment 8053937713 | #9947 |
| #9303 | Disposing of an organization's records is a Tier-0 act | XL, 16 | 16 | #9941: 8054685797, amendment 8055536387 | #9948 |

**Size:** 48 raw × 1.3 (`cross-cutting`) = 62 effective, above the 15–25 band and kept whole by operator Override. A recount above 62 returns to the operator.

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

**W1, #9301: 22 files**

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

**NOT EDITED (release-wide explicit non-scope)**

```
core/deploy/deploy.sh  NOT EDITED
core/governance/OPERATIONS.md  NOT EDITED
core/ADRs/ADR-245-organization-boundary.md  NOT EDITED
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/  NOT EDITED
core/deploy/tools/tests/fixtures/portfolio-composer-single-portfolio/  NOT EDITED
```

- **New executables.** Both `add` tools carry their allowlist row in the same wave. Their CI runner is the organization step in `release-tooling-smoke.yml` (macOS job), with the self-test also reached on Linux through self-test discovery.
- **`deploy.sh` stays untouched on purpose.** Editing it moves line citations across the process catalog, and no criterion needs it.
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

**Structural blast radius.** This release renames, moves and deletes nothing, so its mover set is empty. The only cross-release axis is the version slot; see D-Version.

**Parallelization Map, re-derived 2026-12-25T00:25Z** (replaces the 2026-11-29 map). I searched 755 open issues and 44 open milestones for the file names in this plan's matrix. **25 of the 43 other open milestones share at least one.** Control: `deploy.sh`, which is not in this set, matches 29. The readiness run counted 27 with a wider file list. A card that does not name its files is missed by both.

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
| #9301 | all 22 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |
| #9304 | ten rows | ∅ | ∅ | unconstrained | mixed | ordinary Engineering spoke |
| #9304 | `operations/skills/project-initiator/SKILL.md` | ∅ | **hit** | skill gate | mixed | inside a skill-editor Targeted-edit session, then the package rebuild |
| #9302 | all 10 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |
| #9303 | all 16 rows | ∅ | ∅ | unconstrained | unconstrained | ordinary Engineering spoke |

Probe P-2 recorded both intersections as empty at Stage 4; the skill row was added at Stage 5. "Unconstrained" means no control refuses the write; every change still needs this plan's approval. `core/specs/autonomy-tiers.md` deserves a named look at Stage 9, because W4 adds a permanent operator-only act to it; see D-Operator-Only-Act.

## Integration Points

Each design carries its integration criteria, `INT-1` to `INT-4`, in the comment § Scope names. Stage 7 runs them with the card that comes later in the order. The harness interface W2 to W4 use (`ORG_STATES`, `Plan.effects`, `admit()`) is W1's; the listing W4 uses (`organization_listing()`, `listing_digest()`, `unfinished_disposals()`) is W3's.

### Tier-A activated design artifacts

All in `docs/organizations.md`, graded at Stage 13: `organization-lifecycle` and `change-jobs` (#9301), `move-work` (#9304), `export-organization` (#9302), `dispose-organization` (#9303). The owner table in `core/schemas/sqlite-index-schema.md` is refreshed with #9301.

## Risk Register

| ID | Class | Risk | Likelihood · impact | Mitigation and owner | Tier |
|---|---|---|---|---|---|
| R1 | Planning | **Size is above the band by operator Override.** 48 raw, 62 effective, exactly at the ceiling | Certain · Medium | Any recount above 62 returns to the operator. Hub | CHEAP |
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
| 6 Engineering | W1 | W2 | W3 | W4 | Serial, one writer on the branch |
| 7 Dev Testing | Yes | Yes | Yes | Yes | Every new arm is shown failing without its change before it is accepted |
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

**Criterion baseline**: #9301 has 6, #9304 has 4, #9302 has 4, #9303 has 5. 19 rows. #9301's first and second criteria carry the operator's wording of 2026-12-24 (comment 8055270437 on #9937); no count changed. A changed count means the rows must be bound again.

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #9301 | AC-1 | `grep -c -F "def org_close_leaves_every_reader" core/deploy/tools/tests/test_migration_harness.py` at least 1 | The arm runs every tool reader on a two-organization tree, one closed; none reads it, as inventory § 10 defines reading; protection unchanged; the guard refuses a write |
| #9301 | AC-2 | `grep -c -F "def org_archive_read_by_protection_only" core/deploy/tools/tests/test_migration_harness.py` at least 1 | With two or more organizations, only the protection list, Check 84 and the sweep read it, and the operator's own export or disposal |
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
| #9303 | AC-2 | `grep -c -F "def dispose_refuses_without_sign_off" core/deploy/tools/tests/test_dispose_organization.py` at least 1 | Refused with no sign-off, with a stale list digest, and outside a terminal; nothing moved |
| #9303 | AC-3 | `grep -c -F "def dispose_uses_trash_only" core/deploy/tools/tests/test_dispose_organization.py` at least 1 | The mover is the only removal path; the output says emptying the Trash is irreversible |
| #9303 | AC-4 | `grep -c -F "### Dispose of an organization" docs/organizations.md` at least 1 | The runbook states what stays; CIAC-3 grades the kept protection |
| #9303 | AC-5 | `grep -c -F "def dispose_keeps_organization_count" core/deploy/tools/tests/test_dispose_organization.py` at least 1 | The resolver reports the same `organization_count` before and after; a Stage 8 read covers the scheduled-task half |

I ran the plan verifier on this draft at the pin. It read all 19 rows and graded 1 PASS (the shipped regression arm), 11 FAIL and 7 ERROR (the suite file does not exist yet). That is the expected state before any work.

**Release-wide assertions**

| Assertion | Method | Expected |
|---|---|---|
| The write guard no longer lists the filing gap | `grep -c -F "A filing to the tracker of a closed or an archived organization" core/hooks/block-org-write-guard.sh` expect 0 | 0. It reads 1 at the pin, which is the control |
| Shared composer fixtures unchanged | `git diff --name-only origin/main...HEAD -- core/deploy/tools/tests/fixtures/portfolio-composer-two-organization core/deploy/tools/tests/fixtures/portfolio-composer-single-portfolio` expect 0 | 0 |
| `deploy.sh` unchanged | `git diff --name-only origin/main...HEAD -- core/deploy/deploy.sh` expect 0 | 0 |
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

Measured again at the scope lock, 2026-12-25. This is a measurement, not a verdict.

| Branch | Pull request | Files | Shared with this plan |
|---|---|---|---|
| `release/plan-verifier-never-passes-unread-rows` | #9885, draft | 19 | none by file; it changes the plan verifier. If it merges first, re-run the verifier on this plan |

The other four of the Stage 4 roster are merged and lie inside the branch's starting point.

## Version, Class and Stamps

### D-Version

- **Mode:** `versioned`, trigger WV-1. **Bump class: minor**, provisional `v7.08`. The highest tag on the remote is `v7.07`.
- **Basis:** two new operator tools and three new harness modes; no input a shipped command accepts today is removed, except that a document-index query or dump now needs `--root`. One hand-over sentence in the project-initiator skill changes.
- The operator renders the class at Stage 9. The number binds only at the Stage 12 claim.

### Release Class

`cross-cutting`, on trigger (c): four compositional edges between the cards. Operator decision, 2026-12-24.

### Stamp Manifest

| Surface | Token | Stamped by |
|---|---|---|
| The plan file, § Header, Version cell | the release-version token, once | `release/tools/claim-version.sh` at the Stage 12 claim |

No other file carries it.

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
| `project-initiator` | Skill deploy |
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

Minor review findings are settled in the outcome comments on #9938, #9942, #9943 and #9944.

## Verification Evidence

None yet. Each wave records its evidence on its sub-task.

## Deployment Execution Log

None yet. Filled at Stage 12.

## Issue References

References #9301, #9302, #9303, #9304. Epic: #9279.
