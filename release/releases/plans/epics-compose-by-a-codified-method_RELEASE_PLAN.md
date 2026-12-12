---
title: Release Plan — epics-compose-by-a-codified-method (the composition method, the planner's composition mode and the executor's execute mode)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump-class major; the rule-computed next-free at Engineering Commit 0 is v7.00, display-only; the concrete number binds only at the Stage-12 atomic claim)
milestone: epics-compose-by-a-codified-method
release_class: novel
reversibility: MODERATE / Confidence HIGH — one card on one branch, one pull request and one merge. A single-PR revert restores every source file and both committed packages; the deployed skill copies refresh on the next deploy. The Scrum grouping declaration (S1) is a separately revertible commit together with its validator pin. A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `epics-compose-by-a-codified-method`

**Milestone:** `epics-compose-by-a-codified-method` (milestone 454). One card: **#6389** (story, `size:XL`, `project:pipeline`) — codify the epic-composition method under ADR-233 (Accepted): a core method document, a composition mode on the release planner, an execute mode on the release executor, and the Scrum grouping declaration. Parent epic **#6388**. The Stage-4 planning sub-task **#9592** carries the approved plan and the plan gate's two decision records. The Stage-5 sub-task **#9593** carries the design and its Revision 1, which folds in every finding of the independent adversarial design review on **#9612**; Revision 1 supersedes the design where they differ. The Stage-6 Engineering sub-task is **#9594**. This file is Engineering Commit 0.

**Version identity:** **versioned** (WV-1) — bump-class **`major`**. The concrete number binds only at the Stage-12 atomic claim: the branch and this file stay slug-primary while in flight, and the Header **Version** cell carries the double-brace release-version placeholder, which this file reproduces in that cell only. The rule-computed next-free at Engineering Commit 0 is recorded in § Commit-0 Version Re-Verify Record. The two skills' frontmatter `version:` fields carry the provisional next-free and are re-stamped by hand, with both packages rebuilt, if the claim differs.

**Topology:** D-C **SINGLE** — one release branch, `release/epics-compose-by-a-codified-method`; one pull request opened in **draft**; one merge into `main`.

**Concurrency posture:** **P0 fully serial.** Engineering runs in two waves of one spoke each: Wave 1 is S0–S2 (this file, the Scrum grouping declaration, the method and its tool); Wave 2 is S3–S6 (the two skills, the operating model, the packages and full verification). Force-push, `--force-with-lease` included, is not used on the shared branch.

**Release class:** `novel`; Stage 9 review depth **Deep**.

> **Provenance and precedence.** This file transcribes the Stage-4 Release Planning output on #9592 and is amended, in order, by: the Stage-4 plan gate's decision records (the operator's plan approval, rendered twice; § Operator Decisions — rendered); the Stage-5 design on #9593; the adversarial design review on #9612; and the Stage-5 Revision 1 on #9593, which folds every review finding in and supersedes the design's body amendment, File Change Matrix, failure-mode list and Verification table. Where the plan and a later record differ, the later record wins, and each change is recorded in § Deviation Log. Every thread comment consumed is authored by the repository owner (Comment-Ingestion Trust Boundary).
>
> **Public-surface rule (binding on every slice).** The method's assets are recovered from an archived operator-local playbook **by abstraction, never by copy**. No file of this release names that playbook's folder, path, any run, project, epic or person in it, or any machine path; the worked example is synthetic and described by content.

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | major — the durable determination (D-Version, a recorded determination at Stage 4, approved with the plan): the Bump-Class Selection Guide's "skill behavioral change (new mode, altered processing logic)" row fires on the planner's new composition mode and on the executor's new execute mode. The concrete number binds at the Stage-12 atomic claim; the operator's override path to `minor`, with a stated reason, stays open at Stage 9 |
| **Date Created** | 2026-12-11 (Friday, UTC) |
| **Release Manager** | Agent-assisted (release-hub, spawned Stage 6 Engineering spoke, Wave 1) |
| **Status** | Executing — Stage 6 Engineering: Engineering Commit 0 (this file) |
| **Branch** | `release/epics-compose-by-a-codified-method` |
| **PR** | opened in **draft** at Stage 6, after this commit |
| **Milestone** | `epics-compose-by-a-codified-method` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-10, domain: process }`

Rationale (the Stage-4 Mode-B classification under D-ReleaseClass, carried unchanged at Stage 5): every File Change Matrix path is an internal platform artifact, so the release is sourcing-exempt (form X). The dominant change class is `process`: the deliverable is an invokable method that sits beside the discovery and root-cause methods, and the skill, pack, validator and tool edits are its carriers.

## Commit-0 Version Re-Verify Record

### Version half (steps 1–3, pre-write)

1. `git fetch --tags origin` and `git fetch origin main` at Commit 0. `origin/main` is `a48af038f`; the Stage-4 baseline is `fb8f9fe37`. The window `fb8f9fe37..a48af038f` carries 5 changed paths (the `path-leak-scan-reads-every-home-path-spelling` release), and its intersection with this release's 18 card paths is **0** (control: the window intersected with itself returns 5). The highest version tags on the remote are `v6.07.1` and `v6.07`; no `v6.08` and no `v7.00` tag exists.
2. Recomputed next-free for bump-class `major` through the version-claim adapter (`release/tools/claim-version.sh --sha a48af038f --bump major --dry-run`): **`v7.00`**. Control arm on the same instrument: `--bump minor` returns `v6.08`, so the bump class discriminates.
3. `v7.00` is not in the claimed set — the tag arm binds and reads it free (0 remote refs matching `refs/tags/v7.00*`; the control ref `v6.07` reads 1), and the ledger arm corroborates (0 rows naming it in `origin/main`'s release log, against 13 naming the control `v6.07`) — and it equals the recomputed next-free: **PROCEED**. It also equals the Stage-4 provisional version, so no `[SCOPE CHANGE]` arises.

### Manifest half (step 3b, post-write and pre-commit)

`release/tools/claim-version.sh --verify-stamp epics-compose-by-a-codified-method` — run after this file was written and before it was committed; its verdict line is recorded in the Engineering Commit 0 message.

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | under § Header |
| 2 | File Change Matrix (machine-readable) | § File Change Matrix |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria (none declared; the enumerated population is stated) |
| 4 | Verification Plan | § Verification Plan |
| 5 | the release-version stamp manifest | § Header, the **Version** cell only; no `--stamp-file` entries |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class declaration | § Release Class declaration |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | Stage 4 `fb8f9fe37eeaee07bd4a8be82265a5077ed402c2`; branch cut at `a48af038f100e68e20d47cf4e1ebf8b22fd029a0` (the window's 5 paths are disjoint from this release's matrix) |

## Summary (30 seconds)

- **Scope:** one card, #6389, carrying ADR-233 D10's full edit set: the core composition method with its recovered assets (D10.1), one composition mode on the release planner (D10.2), one execute mode on the release executor (D10.3), and the Scrum grouping declaration (D10.4) as the precondition. Release Class **novel**, bump `major`. One branch, one PR (D-C SINGLE), serial Engineering (P0) in two waves.
- **The design** (Stage 5 as amended by Revision 1): the method is `core/disciplines/composition-method.md`, eleven phases in four groups, each with an input, an output and an exit gate. One stdlib tool, `release/tools/compose-state.py`, is the execute step's mechanism: it seals, checks, snapshots, records, verifies and prints a restore plan, and never writes the tracker. The planner hosts Mode E (Composition, proposal only); the executor hosts Mode H (Composition Execute), whose filing procedure lives in one shared executor reference Pattern Review Execute can adopt later.
- **Eighteen card paths** and one reference-cascade path, plus this plan and four package files. Acceptance criteria moved from 8 to 11 at Stage 5 (§ Verification Plan, AC baseline).
- **Cross-release:** the organization release (#9480) shares the script-execution allowlist's narrated count and the selftest coverage manifest. It merged to `main` first, at `12d890c3e`, so this release, merging second, recounted the count and regenerated the manifest at its merge of `main`. The bundle-doctrine milestone shares the planner's `SKILL.md`, package and `version:` line with no ordering.

## Phase A0 — Triage→Design Re-Review (transcribed)

**G-PL5 cache read — HIT.** The Mode R briefing on #9592 was about three minutes old; every currency limb (card-set fingerprint, milestone update time, milestone description digest, `main` head `fb8f9fe37`) was recomputed and matched. The adopted rows reconciled AC1, AC2, AC4, AC5 and AC6 to ADR-233 (C2) and kept AC3, AC7 and AC8 (C1); the three proposed changes became AC9–AC11.

**A0.5 / G-PL1 — CURRENCY-MISMATCH** on AC1, AC2, AC4, AC5 and AC6 (the card predated ADR-233 D1 and D7) → Tier 1 [ADJUST], carried by the AC amendment applied at Stage 5 (§ Deviation Log DEV-2). **A0.6 / G-PL2** — the card had no Affected Files section → folded into the same amendment. **A0.7 / G-PL3 — SKIP-clean** (0 movers in the window; sensitivity arm 108 rows over the sibling window). **A0.8 / G-PL4** — a documented pass-through, corroborated by a runnable proxy: 0 `level_role` declarations across the three shipped pack manifests, against 3 grouping declarations in two fixture packs, and `--validate-packs` reporting `grouping=0 execution=4`. **F-A0-1** — the milestone description lacked the Release Class, the Release Outcome Statement, the release-identity line and the Parallelization Map → Tier 1 [ADJUST], applied by the hub (DEV-1).

## Dependency Graph

```
#6390  CLOSED  host decision (ADR-233 Accepted)  --blocks-->  #6389   [satisfied]
#6388  OPEN    composition-methods epic          --parent-->  #6389 (and its other children)
#6389  ~~ soft coupling, no ordering ~~  bundle-doctrine milestone (#5870): shared inductive-entry vocabulary; planner SKILL.md, package, version line
#6389  -- release-trigger -->  #4212 (deferred spike; its trigger "the composition method lands" fires at this merge)
#6389  .. role-only pointer, no edge ..  #7961 design-axis toolkit (open, unbuilt)
```

In-bundle compositional edges: 0 (one card). Native edges read at Stage 4: blocked-by #6390 (CLOSED), blocking none, parent #6388.

## Implementation Sequence

Amended by the Stage-5 design and Revision 1 (§ Deviation Log DEV-3, DEV-4). Each step is a separately revertible commit group, each commit pushed as it lands.

| Step | Wave | Content | Gate before the next step |
|---|---|---|---|
| **S0 — Commit 0** | 1 | This file, after the Commit-0 version re-verify and the stamp-manifest assertion | `--verify-stamp` exits 0; the plan verifier and its CIAC lint run |
| **S1 — Scrum grouping declaration (D10.4)** | 1 | **One commit:** `core/packs/scrum/pack.toml` (`epic` gains `level_role = "grouping"`; `pack_version` `0.2.0` → `0.3.0`); `core/deploy/tools/check-work-hierarchy.py` (the shipped-corpus LVL self-test arm moves to one grouping kind and three execution kinds, with its label and comment; the `LEVEL_ROLES` comment reconciled); `core/schemas/work-item-type-schema.md` (the `level_role` row's clause, DS-7); `core/standards/work-item-authoring-standard.md` (§ 3 restated; § 8 stamp re-measured). One commit because the arm reads the live pack root, so the pack line alone turns the self-test RED | `--validate-packs` → `grouping=1 execution=3`, rc 0; `--self-test` rc 0 |
| **S2 — the method and its tool (D10.1)** | 1 | `core/disciplines/composition-method.md` (new); `core/disciplines/README.md` (index row); `core/specs/terminology-glossary.md` (two terms; total 31 → 33); `release/tools/compose-state.py` (new, mode 100755, stdlib, twenty-four self-test arms); `release/tools/_epic_child_set.py` (docstring: a third by-path consumer); `core/deploy/allowlists/skip-tool-exec-mode-check.txt` (the child-set module's exemption reason names its third reader); `core/specs/label-taxonomy.md` (the chain-head child-set consumer cell); `core/config/allowlists/script-execution-allowlist.txt` (four rows, one narrated sentence, the count words); then `core/deploy/allowlists/selftest-coverage-manifest.txt`, regenerated **last** by its tool | `compose-state.py --self-test` all arms PASS; `check-selftest-coverage.py --reconcile` passes; doc links resolve |
| **S3 — release planner Mode E (D10.2)** | 2 | Under pmo-skill-editor Mode A (sanctioned session): `release/skills/release-planner/SKILL.md` and `release/skills/release-planner/references/composition-mode.md` (new) | Check 67 shows no ESCALATE pair; Checks 6 and 10 pass |
| **S4 — release executor Mode H (D10.3)** | 2 | Under pmo-skill-editor Mode A: `release/skills/release-executor/SKILL.md`, `references/composition-execute.md` (new), `references/approved-handoff-filing.md` (new); `core/disciplines/operating-model.md` (write scopes and the restated principle) | Mode G's section byte-stable; read-back and verdict vocabulary reader-reviewed |
| **S5 — package rebuilds** | 2 | `bash core/deploy/tools/build-skill-packages.sh release-planner release-executor` (both `.skill` files and their `.sha256` sidecars) | package freshness content-fresh for both |
| **S6 — full verification** | 2 | V1–V19 of #6389 (paste-in form); `check-doc-links.py`; a captured `deploy.sh --check` log at HEAD and at the merge base | no new FAIL |

Then Stage 7 DevTest, Stage 8 QA, Stage 9 Plan Review (Deep; Stages 10–11 compressed into it), Stage 12 Execute (plain merge, the atomic `major` claim, a release-stamped deploy naming both skills), and Stage 13 Close.

## Agent-Editability Read

**Derivation** — controls read at `fb8f9fe37` (Stage 4), re-read at Stage 5 for the paths the design added:

- **Tier-0 floor:** `core/hooks/block-autonomy-ceiling.sh`, the `BLOCK-AUTONOMY-001` arms. Intersection with the matrix: **0**; `core/governance/OPERATIONS.md` sits in § Release-wide explicit non-scope.
- **Sanctioned-session gate:** `core/hooks/block-skill-direct-edit.sh`, `SKILL_SCOPE_RE`, armed in both skills.

| Path | Tier-0 ∩ | Skill-gate ∩ | Class | Execution path |
|---|---|---|---|---|
| this file | no | no | unconstrained | Wave 1 spoke (Commit 0) |
| `core/packs/scrum/pack.toml`, `core/deploy/tools/check-work-hierarchy.py`, `core/schemas/work-item-type-schema.md`, `core/standards/work-item-authoring-standard.md` | no | no | unconstrained | Wave 1 spoke (S1) |
| `core/disciplines/composition-method.md`, `core/disciplines/README.md`, `core/specs/terminology-glossary.md`, `core/specs/label-taxonomy.md`, `release/tools/compose-state.py`, `release/tools/_epic_child_set.py`, both allowlists | no | no | unconstrained | Wave 1 spoke (S2) |
| `core/disciplines/operating-model.md` | no | no | unconstrained | Wave 2 spoke (S4) |
| `release/skills/release-planner/SKILL.md`, `release/skills/release-planner/references/composition-mode.md` | no | yes | sanctioned-session-required | Wave 2 spoke inside a pmo-skill-editor Mode A session |
| `release/skills/release-executor/SKILL.md`, `release/skills/release-executor/references/composition-execute.md`, `release/skills/release-executor/references/approved-handoff-filing.md` | no | yes | sanctioned-session-required | Wave 2 spoke inside a pmo-skill-editor Mode A session |
| `packages/*` | no | no | unconstrained | Wave 2 spoke (S5, generated) |

Result: 0 floored; 5 gated paths, all in Wave 2.

## Stage Applicability Matrix

| Issue | T1 new file | T2 skill logic | T3 structural | T4 multi-approach | T5 ≥3 gov files | T6 blast radius | Verdict |
|---|---|---|---|---|---|---|---|
| #6389 | ✓ (method, tool, three skill references) | ✓ (two new modes) | ✓ (a new core method; a pack's grouping role) | ✓ (DS-1…DS-7) | ✓ (skills, standard, schema, glossary, taxonomy) | ✓ (two skills, the validator's shipped-corpus pin, the intake desk's derived registry) | **ACTIVATE** (`novel` bias ALL) |

| Stage | #6389 |
|---|---|
| 5 Solutioning | APPLY (ACTIVATE; DS-1…DS-7 plus the AC amendment) |
| 6 Engineering | APPLY (S0–S6, two waves) |
| 7 DevTest | APPLY (validator self-test, `compose-state.py --self-test`, selftest discovery, `deploy.sh --check`, doc links and durability, Check 67) |
| 8 QA / Acceptance | APPLY (11 criteria) |
| 9 Plan Review | APPLY — Deep (the major/minor posture is visible to the operator here) |
| 10–11 | APPLY — compressed into 9 (git-native release; package freshness is the pre-merge gate) |
| 12 Execute | APPLY (plain merge; atomic `major` claim; release-stamped deploy naming `release-planner` and `release-executor`; a manual `version:` re-stamp plus package rebuild only if the claim is not the provisional next-free) |
| 13 Close | APPLY (§ Release follow-ups, the #4212 trigger) |

## Contention Map

**Within-release.** One issue; no intra-release contention. Wave 2 consumes Wave 1's head.

**Cross-release** — re-read at Commit 0: two other release branches on the remote, one with a PR.

| Surface | This release | Counterparty | Class | Handling |
|---|---|---|---|---|
| `core/config/allowlists/script-execution-allowlist.txt` | four rows for `compose-state.py`; the narrated rowed-at-birth group count | #9480 (`organization-protection-and-placement`, draft) rewrites the same narrated paragraph and count and adds its own rows | file-contention, **same narrated count** | whichever merges second merges `main` in and recounts the narrated total from the rowed groups. #9480 merged first, at `12d890c3e`; the recount from the merged file reads TWENTY-TWO (54 groups rowed, 32 of them the drain set) |
| `core/deploy/allowlists/selftest-coverage-manifest.txt` | +1 line, `release/tools/compose-state.py` | #9480 adds its own lines | generated, hunk-disjoint | whichever merges second regenerates with the tool; never hand-merged |
| `release/skills/release-planner/SKILL.md`, its package and `version:` line | Mode E (S3) | bundle-doctrine milestone (#5870; no branch yet) edits Mode A Step 4 | soft coupling, no ordering | whichever lands second rebases, keeps both texts, re-bumps `version:` and rebuilds the package |
| version slot | `major` → `v7.00` | #9480 and `egress-residual-spellings-refused-or-recorded`, both `minor` → `v6.08` | none — no shared slot | if this release claims first, the siblings' minor floor becomes `v7.01` at their own claims; the adapter arbitrates at Stage 12 |

### In-Flight Release Roster

**Measured at:** `a48af038f` · `2026-12-11` (Engineering Commit 0) · **Population:** n=2 siblings (open `release/*` PRs, drafts included, plus remote `release/*` heads with no PR, minus this release)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `organization-protection-and-placement` | `#9480` (draft) | `77de70736` | `minor` | none | `v6.08` | `core/config/allowlists/script-execution-allowlist.txt`, `core/deploy/allowlists/selftest-coverage-manifest.txt` |
| `egress-residual-spellings-refused-or-recorded` | none | `2cf1eb225` | `minor` | none | `v6.08` | none (its edit set is its plan file) |

The Stage-4 roster (n=1, #9480 at head `827044d8`) is superseded by this Commit-0 measurement; the roster carries no verdict. Stage 9 Phase A6.6 re-measures it fresh.

## File Change Matrix

One path per line, `<path>  <VERB>`. The final matrix of Stage-5 Revision 1 (§ Deviation Log DEV-3): 18 card paths, this plan and 4 package files; no CONDITIONAL row survives Stage 5. Stage 6 adds one reference-cascade path in S2, `core/deploy/allowlists/skip-tool-exec-mode-check.txt` (§ Deviation Log DEV-7), which is not a card path.

```
# ── S0 — release record ──
release/releases/plans/epics-compose-by-a-codified-method_RELEASE_PLAN.md  ADD
# ── S1 — the Scrum grouping declaration (D10.4) ──
core/packs/scrum/pack.toml  EDIT
core/deploy/tools/check-work-hierarchy.py  EDIT
core/schemas/work-item-type-schema.md  EDIT
core/standards/work-item-authoring-standard.md  EDIT
# ── S2 — the method and its tool (D10.1) ──
core/disciplines/composition-method.md  ADD
core/disciplines/README.md  EDIT
core/specs/terminology-glossary.md  EDIT
release/tools/compose-state.py  ADD
release/tools/_epic_child_set.py  EDIT
core/specs/label-taxonomy.md  EDIT
core/config/allowlists/script-execution-allowlist.txt  EDIT
core/deploy/allowlists/skip-tool-exec-mode-check.txt  EDIT
core/deploy/allowlists/selftest-coverage-manifest.txt  EDIT
# ── S3 — release planner Mode E (D10.2) ──
release/skills/release-planner/SKILL.md  EDIT
release/skills/release-planner/references/composition-mode.md  ADD
# ── S4 — release executor Mode H (D10.3) ──
release/skills/release-executor/SKILL.md  EDIT
release/skills/release-executor/references/composition-execute.md  ADD
release/skills/release-executor/references/approved-handoff-filing.md  ADD
core/disciplines/operating-model.md  EDIT
# ── S5 — packages (generated) ──
packages/release-planner.skill  EDIT
packages/release-planner.skill.sha256  EDIT
packages/release-executor.skill  EDIT
packages/release-executor.skill.sha256  EDIT
```

#### Read-only inputs

```
core/ADRs/ADR-233-composition-method-is-core-and-enters-through-the-release-planner.md  READ
core/ADRs/ADR-211-design-axes-and-cut-patterns-key-on-work-nature.md  READ
core/ADRs/ADR-180-work-item-kit-first-class-unit.md  READ
core/ADRs/ADR-019-specialists-compose-not-absorb.md  READ
core/disciplines/root-cause-analysis.md  READ
core/standards/failure-mode-standard.md  READ
core/standards/version-field-semantics.md  READ
core/standards/analysis-workspace-standard.md  READ
release/tools/compute-chain-head-rollup.py  READ
core/deploy/tools/check-label-parity.py  READ
release/tools/check-selftest-coverage.py  READ
operations/skills/intake-desk/references/type-map.md  READ
```

#### Release-wide explicit non-scope

```
core/governance/OPERATIONS.md  NOT EDITED
release/references/standards/bundle-composition-doctrine.md  NOT EDITED
core/standards/initiative-roadmap-framework.md  NOT EDITED
release/skills/roadmap-curator/SKILL.md  NOT EDITED
operations/skills/intake-desk/SKILL.md  NOT EDITED
.github/ISSUE_TEMPLATE/epic.yml  NOT EDITED
core/standards/instance-data-placement-standard.md  NOT EDITED
release/skills/release-planner/references/output-templates.md  NOT EDITED
core/process-catalog/definitions/controls-register.tsv  NOT EDITED
core/process-catalog/graph.json  NOT EDITED
```

`OPERATIONS.md` is the Tier-0 floor, and DS-1 needs no edit there (Mode H is a new mode; Pattern Review Execute is unchanged). The doctrine, the roadmap framework, the roadmap curator and the intake desk are ADR-233 D8's unchanged entry points; the intake desk's derived type registry reads the Scrum grouping role with no file edit. The placement standard, the planner's output templates, the controls register and the catalog graph were CONDITIONAL rows at Stage 4 and were dropped at Stage 5 (DS-4 places the proposal in the existing analysis workspace; Mode D is unchanged; no new control is added).

**New-executable companion obligation.** The one `ADD` row that is a tracked executable is `release/tools/compose-state.py` (mode 100755). Its obligations are rowed in the matrix: four script-execution allowlist rows (the workspace-token form, the worktree form, the `./` form and the bare repository-relative form, modelled on `_epic_child_set.py`'s rows) and one line in the selftest coverage manifest, regenerated by `release/tools/check-selftest-coverage.py`. **CI wiring:** the `selftest-discovery` engine discovers every `release/tools/*.py` that advertises `--self-test`; Arm A runs it and Arm B requires its manifest line, on every pull request.

## Tier-A activated design artifacts

The Stage-5 design table, with Revision 1's change: the composition-proposal artifact's `depicts=` also names the shared executor reference.

| Artifact | Path § | Flow class | Trigger | Tier |
|---|---|---|---|---|
| composition-phase-set | `core/disciplines/composition-method.md` § Phase-set map | concept-model | new `core/disciplines/` doc | A |
| composition-handoff | `release/skills/release-planner/references/composition-mode.md` § Handoff flow | agent-process | ≥ 1 gate (intake pass, approval), ≥ 2 actors | A |
| composition-proposal | `release/skills/release-planner/references/composition-mode.md` § Proposal contract — `depicts=` that file and `release/skills/release-executor/references/approved-handoff-filing.md` | data-flow | new contract, 5 producers / 4 consumers | A |
| chain-head-view | `core/specs/label-taxonomy.md` § Derived chain-head view | data-flow | child-set consumer added | B (Stage 13 G-CL6) |

## Design (Stage 5, as amended by Revision 1)

- **DS-1 — the execute surface.** A new executor **Mode H — Composition Execute**: a body stub plus `references/composition-execute.md`. Mode G is byte-stable; no `OPERATIONS.md` edit. CHEAP / HIGH.
- **DS-2 — one tool.** `release/tools/compose-state.py`, stdlib Python, loading by path the chain-head rollup's `resolve_repo`, `_epic_child_set.child_set` and the label-parity check's `REGISTERED_NAMESPACES`. It never writes the tracker: it reads it, writes only the proposal's `evidence/` files, and prints the restore commands Mode H runs on operator approval. Subcommands `seal`, `check`, `snapshot`, `record`, `verify`, `restore-plan`, plus `--fixture` (replaces every host read) and `--self-test` (twenty-four named arms with neutral fixture values). CHEAP / HIGH.
- **DS-3 — asset dispositions.** Eight families: design map, grooming prompt, validation queries, snapshot script and validation script **recovered by abstraction**; triage prompt and card exemplars **superseded** by the intake desk and pipeline triage (the triage prompt's bulk overwrite loop is not recovered); host gotcha index recovered as verified facts (Revision 1). Each recovered row records the commit it was verified against live state at.
- **DS-4 — the proposal.** One dated folder in the git-ignored analysis workspace (working state; the workspace's sunset rule), with `SUMMARY.md`, `issue-drafts/` and `evidence/`; a `proposal_state` field (`draft` → `checked` → `approved` → `executed`, or `partial`) apart from the workspace's staleness `status`; a pinned `repo:`; per-draft SHA-256 binding.
- **DS-5 — selection.** The host caps options at four per question, so both skills use a two-level selection asked on every invocation.
- **DS-6 — name and shape.** `composition-method.md`; `### Phase N — <name>` with `- **Input:**`, `- **Output:**`, `- **Exit gate:**`, and `- **Optional when:**` on optional phases.
- **DS-7 — the schema clause.** The `level_role` row's present-tense "no shipped pack moves" clause is updated (a pack that adopts the field takes a `pack_version` minor bump, and no other pack moves); § 6.2c is history-anchored and preserved.
- **Revision 1 amendments** (every adversarial finding adopted): FM-1 filed cards carry the labels their readers select on; FM-2 a member already parented or labelled elsewhere goes to the disposition queue unless its approved row says re-home; FM-3 a halted run resumes without re-filing, snapshot is write-once, recovery closes as not planned and never deletes; FM-4 approval is bound by SHA-256 to the normalized bytes; FM-5 the proposal pins its repository, state field and home; FM-6 the acceptance surface is the paste-in V-block set; FM-7 every restatement of the planner's no-write principle is replaced; CD-1 one shared approved-handoff filing reference; CD-2 the registered namespace comes from the label-parity registry and the colour from the approved Membership row; PR-1 one intake-desk acceptance arm and a release-note line.

## Risk Register

| ID | Class | Risk | Likelihood / Impact | Mitigation | Owner stage |
|---|---|---|---|---|---|
| R1 | dependency | The host decision is not settled | Retired | #6390 CLOSED; ADR-233 Accepted | — |
| R2 | contention | The bundle-doctrine milestone lands between Stage 6 and Stage 12, conflicting on the planner `SKILL.md`, its package and `version:` | M / L | Rebase, keep both texts, rebuild the package, run package freshness; never restate Mode A Step 4 | 6, 12 |
| R3 | contention | #9480 lands first and moves the allowlist's narrated count | M / L | Recount the narrated total from the rowed groups; regenerate the manifest with its tool | 6, 12 |
| R4 | scope | D10 enlarged the card from 8 criteria to 11; XL fires the decomposition predicate | H / M | Kept as one card (D-Scope, operator); S1 stays separately revertible | 4 (decided) |
| R5 | stability | The S1 pack line alone turns the validator self-test RED | H if split / L if paired | One commit for the pack line and the pin; RED observed once in a scratch tree | 6 |
| R6 | depersonalization | The archived assets carry instance literals (a repository fallback, operator-local paths, scratch paths, a hard-coded methodology, kind and label literals, a run keyed to an issue number) | H / H (public repository) | Recover by abstraction; resolve the repository at run time; key on the pack's `level_role` and the proposal's label value; a synthetic worked example; the path-leak scan, the depersonalization gate and V8/V9 | 6, 8 |
| R7 | rollback | A post-merge defect in the planner mode or the executor mode | L / M | Revert the merge; the committed packages revert with it; the version tag is retained and recorded | 12, 13 |
| R8 | upstream conformance | Both skill bodies already exceed the 500-line upstream guidance | Certain / L | Procedures in references, entries in the body; growth budgets planner ≤ +40, executor ≤ +30 lines | 6 (Wave 2) |
| R9 | design | The host question tool caps options per question | Resolved | DS-5: two-level selection | 5 (decided) |
| R10 | security / placement | The proposal lands on a tracked path and leaks backlog detail publicly | L / H | DS-4: the git-ignored analysis workspace; the in-repo home-content gate backs it | 5, 6 |
| R11 | version | A sibling `major` claims the provisional next-free first | L / L | Recompute at the claim; re-stamp both `version:` lines and rebuild both packages in the same change | 12 |
| R12 | governance floor | DS-1 read as requiring an `OPERATIONS.md` edit | Retired | DS-1 B: a new mode; Mode G unchanged | 5 (decided) |
| R13 | staleness | The archived host gotchas are stale against the live host | M / M | Each gotcha re-verified live with read-only probes before encoding; an unverifiable one is left out of the table and reported to the hub | 6 |
| R14 | generalization | The method is codified from one archived run (N=1) | M / L | Positive guidance with a calibration trigger, not a gate; the worked example is labelled synthetic | 5, 6 |

## Cross-Issue Acceptance Criteria

**None declared.** Population: the milestone's members at Stage 4 were #6389 and the Stage-4 pipeline sub-task #9592; the sub-task is excluded, leaving 1 in-scope card, so a cross-issue criterion (which needs two or more in-scope cards) has an empty population by construction. The Stage-5 and Stage-6 sub-tasks are pipeline records, not in-scope cards.

Lint record (G4-06), from `release/tools/verify-release-plan.sh --ciac-lint` on this committed file at Stage-6 A1: its summary line is quoted in the Engineering Commit 0 message.

## Verification Plan

**AC baseline.** The count read at plan time against `fb8f9fe37`: #6389 8 (body revision 2026-11-21T23:46:24Z). The card's Acceptance Criteria section was changed at Stage 5 by the hub, carrying out the operator's recorded plan-approval decision (D-Amend), where the field's lifecycle matrix opens it; Verification and Affected Files sections were added in the same edit (§ Deviation Log DEV-2). At Commit 0 the card carries **11** criteria (read live, body updated 2026-12-11T15:17:50Z), in this order: (1) the method document's shape and phase fields; (2) the inductive entry and its two glossary terms; (3) the discovery front-end with optional-phase entry conditions and the toolkit pointer by role; (4) the execution rigor the execute step performs; (5) composition, not restatement; (6) the eight asset families' dispositions; (7) no operator-local path or instance reference; (8) the worked grouping example; (9) the planner's composition mode; (10) the executor's execute mode; (11) the Scrum grouping declaration. Each criterion is bound by its own row below, by its ordinal in the card; a later amendment of either side updates the other in the same change.

`ac_baseline: { #6389: 11, read_at: a48af038f100e68e20d47cf4e1ebf8b22fd029a0 }`

**Acceptance surface.** The card's own Verification section carries V1–V19 as paste-in shell blocks with a shared prelude; a block passes when it prints nothing. They are pasted into bash or fed to `bash` on standard input, never saved to a file and run (the script-execution guard refuses a saved scratch script). The rows below are the plan verifier's runnable presence proxies, one per criterion; behavior is graded by the named V-blocks (Stage 7 and Stage 8).

### Per-Issue Verification

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #6389 | AC-1 | `grep -c -E '^### Phase [0-9]+ — ' core/disciplines/composition-method.md` at least 8 [READER-GRADED — V1 and V2: the method document is a thin invokable method in the root-cause-analysis shape; every phase states its Input, Output and Exit gate in at least five words; the phases fall into four groups (inductive entry, discovery front-end, grouping deliberation, execution rigor); every composed capability is named by skill name, never by a consumer-module path] | at least 8 phase sections. Baseline at `a48af038f`: the file is absent. Control: `core/disciplines/root-cause-analysis.md` is present |
| #6389 | AC-2 | `grep -c -F 'terminology-glossary.md#term-candidate-work-item-set' core/disciplines/composition-method.md` at least 1 [READER-GRADED — V3: the inductive entry takes a candidate work-item set and returns candidate grouping hypotheses with the reasoning recorded; both terms are registered once in the core terminology glossary and cited, not redefined; the glossary's total line equals its heading count] | at least 1. Baseline: absent; the glossary carries 31 terms and neither anchor |
| #6389 | AC-3 | `grep -c -F '**Optional when:**' core/disciplines/composition-method.md` at least 1 [READER-GRADED — V4: the discovery front-end (current state, pain points including intent against actual, traced requirements, fit and gap, solution design, future state) is present; each optional phase states its entry condition; solution design points to the design-axis toolkit by role, keyed on ADR-211's work nature, with no link to an unbuilt file] | at least 1. Baseline: absent |
| #6389 | AC-4 | `grep -c -i -F 'disposition queue' core/disciplines/composition-method.md` at least 1 [READER-GRADED — V5 and V7: the execution rigor is stated and the release executor's execute step performs it: approval bound by SHA-256, snapshot once, file each approved body verbatim with its labels, wire membership without re-homing an unflagged member, read back with a bounded retry, a validation verdict with a disposition queue, resume without re-filing, recovery that closes as not planned and never deletes] | at least 1. Baseline: absent |
| #6389 | AC-5 | `grep -c -e pmo-business-analyst -e pmo-architect -e pipeline-triage -e intake-desk -e release-planner core/disciplines/composition-method.md` at least 5 [READER-GRADED — V2: it composes rather than restates; milestone composition routes to the release planner's backlog-analysis mode and the bundle doctrine; each new card's literal draft is reviewed by the intake desk's triage-readiness check before the operator approves the proposal] | at least 5 lines. Baseline: absent |
| #6389 | AC-6 | `grep -c -F 'Host gotcha index' core/disciplines/composition-method.md` at least 1 [READER-GRADED — V6, V7 and V8: each of the eight archived asset families carries exactly one disposition row (recovered rows name a valid verified-at commit; superseded rows name the composed owner); the recovered mechanism resolves the repository at run time, keys on no kind or label literal, and runs under a self-test whose arms include a grouping kind and a namespace no shipped pack declares] | at least 1. Baseline: absent |
| #6389 | AC-7 | `grep -c -e '/U[s]ers/' -e 'pmo-i[n]stance' core/disciplines/composition-method.md` expect 0 [READER-GRADED — V9: the path-leak scanner over every file this release changes reports no operator-local absolute path, personal identifier or instance-specific reference; the patterns are bracketed so this plan carries no literal] | expect 0. Control (sensitivity): the same grep over `core/deploy/tools/path-leak-patterns.sh` returns 26 at `a48af038f` |
| #6389 | AC-8 | `grep -c -F 'did not cohere' core/disciplines/composition-method.md` at least 1 [READER-GRADED — V10: the worked example shows a candidate set larger than the resulting grouping set, with a stated reason each excluded item did not cohere, described by content with no issue number] | at least 1. Baseline: absent |
| #6389 | AC-9 | `grep -c -F 'compose an epic from these items' release/skills/release-planner/SKILL.md` expect 1 [READER-GRADED — V11 and V12: the release planner carries one composition mode, its procedure in references and its entry in the body; the five ADR-233 D6 trigger phrases in its frontmatter description; the proposal folder's class and retention in its read-only principle, the old sentence replaced everywhere it is quoted; a proposal that pins its repository, binds approval by hash and carries its own state field; at most four options per question; at least three new domain failure modes; package rebuilt] | expect 1. Baseline at `a48af038f`: 0 |
| #6389 | AC-10 | `grep -c -F 'Composition Execute' release/skills/release-executor/SKILL.md` at least 1 [READER-GRADED — V13 and V14: the release executor carries the ADR-233 D3 execute step as its own mode under the same discipline and selection bound; its filing procedure lives in one shared executor reference this mode cites; Pattern Review Execute's own section is unchanged; at least three new domain failure modes; package rebuilt] | at least 1. Baseline: 0 |
| #6389 | AC-11 | `grep -c -F 'level_role = "grouping"' core/packs/scrum/pack.toml` expect 1 [READER-GRADED — V16 and V17: the Scrum epic kind declares the grouping role with a pack_version minor bump; the pack validator's shipped-corpus pin moves to one grouping kind and three execution kinds; the type schema's level_role row and the authoring standard's § 3 sentence are restated, § 8's stamp re-measured; the intake desk's derived type registry reads the Scrum epic as a grouping kind with no file edit, a behaviour change the release note states] | expect 1. Baseline: 0 |

**Behavioral runners** (Stage 7 runs these; the verifier names a non-allowlisted tool unrunnable):

1. `python3 core/deploy/tools/check-work-hierarchy.py --self-test` (last line `self-test: n/n passed`), `--validate-packs` (`grouping=1 execution=3`, no finding) and `--validate-pack-content` (unchanged).
2. `python3 release/tools/compose-state.py --self-test` → a `PASS <arm>` line for each of the twenty-four named arms, last line `SELF-TEST: n/n PASS`.
3. `python3 release/tools/check-selftest-coverage.py --reconcile` and its two arms in CI `selftest-discovery`.
4. `python3 core/deploy/tools/check-doc-links.py --require-targets` over the new and edited documents (V19).
5. `bash core/deploy/deploy.sh --check` at HEAD and at the merge base (V15: Checks 35 and 67 OK; no new FAIL); package freshness (V14).
6. The full V1–V19 set in paste-in form.

## D-Decisions

**D-ReleaseClass (judgment gate) — `novel`.** Triggers (a) a new reference document (the core method) and new skill reference files, and (b) D-class decisions, fire; `cross-cutting` does not fire (0 stage shards, 0 of the 6 rule-defining surfaces, 0 in-bundle edges); `hotfix` and `routine` are excluded by the new files and the D-decisions. Per-class settings: engagement Standard, Stage-9 depth Deep, Stage-5 bias ALL, outcome window 30 days. CHEAP / HIGH.

**D-Version (recorded determination).** When-to-version returns **WV-1**: material edits to two skills, a validator and a pack. Bump `major` (a skill behavioral change: a new mode on each of two skills). Provisional **v7.00**, re-verified at Commit 0 (§ Commit-0 Version Re-Verify Record); it binds at the Stage-12 atomic claim with `--stamp-slug epics-compose-by-a-codified-method`. CHEAP until the claim, IRREVERSIBLE after it (tags are retained). HIGH.

**D-C branch topology:** SINGLE. **D-Concurrency Posture:** P0 — fully serial.

**D-Scope (operator):** D10.4 carried inside #6389 as AC11, landing as S1. **D-Amend (operator):** the AC amendment adopted and applied at Stage 5, with the Verification and Affected Files sections (§ Deviation Log DEV-2).

**Design-principle register.** DP-3 Maintainability applies (compose, do not absorb: no composed procedure restated; one tool, one shared filing reference). DP-1 Scalability applies (no kind or label literal; a new position is a row, not a skill). DP-9 Portability applies (host calls stay in the release tool and the executor reference, never in the core document). DP-5 Stability applies (the version is claimed atomically; S1 is one revertible commit with its pin). DP-8 Security applies (the public-surface rule on recovered material). DP-2, DP-4, DP-6 and DP-7 apply (the process guide at design and review; the smallest carriers; read before edit; tracked edits).

## Delivery Strategy · Rollback Strategy

- **Branch and PR:** single branch; Engineering Commit 0 is this file; S1 and S2 (Wave 1), then S3–S6 (Wave 2), each commit pushed as it lands; one PR, opened in draft after Commit 0, merged once.
- **Stage 7/8:** one spoke each.
- **Stage 12:** a plain merge, then the atomic `major` claim, then a release-stamped deploy naming `release-planner` and `release-executor`.
- **Rollback:** revert the merge commit on a `fix/` branch through a PR. The committed packages and sidecars revert with the source; the next post-merge deploy restores the prior installed copies. S1 is a separately revertible commit, and reverting it restores `grouping=0 execution=4` together with its own pin — a pack line reverted without its pin turns the self-test RED. The release files no issues and creates no labels; the execute mode's first live use comes after the release. **MODERATE** overall (the deployed mirrors refresh only on the next deploy), confidence HIGH. The claimed version tag is retained and recorded.

## Quota Budget

**Verdict:** PASS (per `quota-budget-protocol.md` Checkpoint A)
**Parallel-eligible spokes per parallel stage (from the Stage Applicability Matrix):** Stage 5: 1 · Stage 7: 1 · Stage 8: 1
**Per-spoke cost estimate:** `size:XL` → the highest ordinal band (source: heuristic; no telemetry median is applied)
**Assumed/stated remaining usage-window envelope:** not operator-stated at hub start, so the conservative default applies
**Estimated cumulative draw % (worst parallel batch):** about 10% (one XL spoke per batch; heuristic, `[CALIBRATE-AFTER-3]`)
**Routing:** PASS → proceed. No batch is wider than one spoke.
**Note:** Checkpoint B re-validates at every `Agent`-tool launch and gates the host-API axis at runtime. Stage 6 uses no live tracker writes beyond the pull request and its comments.

## Release Outcome Statement (approved at the Stage-4 gate)

**AFTER** — An agent or operator asked to compose epics from a candidate work-item set — an initiative, a backlog slice, or loose items — invokes one composition mode on the release planner, which runs the core composition method's inductive entry, discovery front-end and grouping deliberation and persists a proposal recording each candidate grouping hypothesis and why each excluded item did not cohere. On approval, the release executor's execute step files each card verbatim, wires its membership, reads it back and returns a verdict with a disposition queue; in Scrum the `epic` kind declares its grouping role, so the grouping position resolves a kind. The method, its recovered templates and its validation are tracked, depersonalized and verified, so two composers given the same evidence reach the same grouping.

**BEFORE** — The epic-composition method is uncodified: no method document, planner mode or execute step exists, and its templates and scripts sit in an archived operator-local playbook, unverified and carrying instance literals. Grouping is re-derived by judgment on each run, and the Scrum pack declares no grouping role, so the grouping position resolves no kind even in the default methodology.

**Actor(s):** release-planner composition mode (proposal, read-only); release-executor execute step (writes); the composed specialists by operator-routed handoff.

**Success Indicator:** On the merge commit, the release-planner description carries the five composition trigger phrases and `check-work-hierarchy.py --validate-packs` reports `grouping=1 execution=3` with no finding.

**Limb owners:** core composition method with recovered templates → #6389 · planner composition mode → #6389 · executor execute step → #6389 · Scrum grouping declaration → #6389

## Release Class declaration

**Release Class:** novel (D-ReleaseClass). Rationale: a first-of-kind core composition method with a new planner mode and executor mode; new reference documents and D-class decisions; cross-cutting triggers count 0/0/0. Differentiation posture: engagement density Standard; Stage 9 review depth Deep; Stage 5 activation bias ALL (Stage 5 activated); Stage 13 outcome window 30 days.

## Operator Decisions — rendered

### Stage 4 plan gate (operator, 2026-12-11, Friday UTC)

The hub's first record on #9592 marked the gate's rows as recommendations pending the operator, and corrected an earlier reading that had treated the plan as approved under a standing direction: a governed change's plan approval belongs to the operator. The operator then rendered the gate twice.

1. **Direct rendering (hub session), recorded on #9592:** "Approve, adopt all findings" — the recommended option. It authorizes the release plan as posted, the Outcome Statement, D-Scope (ADR-233 D1–D10, D10.4 kept in this card), the version posture (major, provisional until Stage 9), card #6389 carried, and every adversarial design-review finding adopted as a Stage 6 design amendment. Mode G hash parity stays a Stage 13 follow-up.
2. **Relayed rendering (coordinator session), recorded on #9592:** "Approve as recommended"; the option text: "All four D10 parts on #6389, AC1–AC11, size XL. The hub starts Stage 6 once Stage 5 design returns." It agrees with the direct rendering and does not reverse the adoption of the review findings.

Recorded determinations (hub): **D-ReleaseClass** `novel`; **D-Version** provisional `v7.00`; **D-C** SINGLE; **D-Concurrency** P0. Not decided by this gate: the version class (Stage 9) and the merge (Stage 12), which stay operator stops.

### Stage 5 (hub, 2026-12-11, Friday UTC)

The Stage-5 design (#9593) resolved DS-1…DS-7; the independent adversarial review (#9612) returned five Major and five Minor findings; Revision 1 (#9593) folded every finding in under the operator's "adopt all findings". The hub applied Revision 1's body amendment to #6389 (Acceptance Criteria replaced; Verification and Affected Files added; the record sections byte-identical) and the `size:XL` label, and started Stage 6.

## Release follow-ups (held for Stage 13 filing)

| ID | Follow-up | Source |
|---|---|---|
| F-1 | Mode G hash parity: bind Pattern Review Execute's approved body by SHA-256, as Mode H does | Revision 1 (FM-4); operator decision |
| F-2 | Mode G adopts the shared approved-handoff filing reference, reconciling its `gh issue delete` rollback with close-as-not-planned | Revision 1 (CD-1) |
| F-3 | The release note states the intake desk's derived-registry behaviour change (the Scrum `epic` reads as a grouping kind) | Revision 1 (PR-1) |
| F-4 | #4212's deferral trigger fires at this merge: return it to Stage-2 triage under its own re-entry rule | Stage 4 |
| F-5 | If the design-axis toolkit (#7961) is still open at close, re-point the method's solution-design phase at it once it ships | Stage 4 |
| F-6 | Run the composition-methods epic's roll-up audit for the record (#6388 stays open while its other children are open) | Stage 4 |

## Deviation Log

| ID | Stage | Deviation | Decision |
|---|---|---|---|
| DEV-1 | 4 | **Milestone-description blocks.** The Release Class, the Release Outcome Statement, the release-identity line and the Parallelization Map were appended to the milestone description (F-A0-1) and read back | Tier 1 [ADJUST]; hub |
| DEV-2 | 5 | **Acceptance Criteria 8 → 11; Verification and Affected Files added.** The hub replaced #6389's Acceptance Criteria with Revision 1's eleven criteria and added its Verification (V1–V19, paste-in) and Affected Files sections, carrying out the operator's recorded D-Amend decision at Stage 5, where the field's lifecycle matrix opens it; the record sections stayed byte-identical; the size label moved to `size:XL`. § Verification Plan records the baseline and binds AC-1…AC-11 by ordinal | operator (D-Amend); hub applied |
| DEV-3 | 5 | **File Change Matrix.** Stage 4's 13 unconditional and 12 CONDITIONAL rows resolved to 18 card paths, this plan and 4 package files: added `core/schemas/work-item-type-schema.md` (DS-7), `core/specs/terminology-glossary.md`, `core/specs/label-taxonomy.md`, `core/disciplines/operating-model.md`, `release/tools/compose-state.py` and its allowlist and manifest rows, `release/tools/_epic_child_set.py` (docstring), `release/skills/release-executor/references/composition-execute.md`, and (Revision 1) `release/skills/release-executor/references/approved-handoff-filing.md`; dropped the two-tool split, the separate templates file, the placement standard, the planner's output templates and the two catalog rows | Stage-5 design and Revision 1; operator approval |
| DEV-4 | 5 | **Implementation Sequence.** Stage 4's S6 (generated-file regeneration) folded into S2 (the manifest, regenerated last); S6 becomes full verification; Engineering runs in two waves (S0–S2, S3–S6) | Stage-5 design; hub brief |
| DEV-5 | 6 | **Baseline window.** The branch is cut at `a48af038f`, not the Stage-4 pin `fb8f9fe37`; the 5-path window is disjoint from this matrix (§ Commit-0 Version Re-Verify Record, step 1). Stage-5 line numbers are re-read before each edit, never used as addresses | Stage-6 spoke, recorded |
| DEV-6 | 6 | **Stage-6 spec steps handled with reason.** The A1–A2 operator checkpoint is discharged by the operator's plan approval and the hub's Stage-6 brief. The A2 decomposition predicate selects the sub-issue container for multi-file work; the brief carries no sub-issue instruction, so this wave tracks its slices as the PR-body checklist and creates no issues — raised to the hub for its call. Deployed-copy sync is the Stage-12 release-stamped deploy. This release adds no record under `release/ADRs/`, so the ADR index needs no action | Stage-6 spoke; raised to the hub |
| DEV-7 | 6 (Stage 7 fix cycle 1, Tier 1) | **Stage-7 pass-1 findings F-01 to F-06, fixed on this branch.** F-01: `check --resume` read member classes before rewriting `evidence/filed.json` and never through it, so a member the halted run had wired did not read `already`; it now reads them after the rewrite and through the record, while a check without `--resume` is unchanged. The tool's self-test arms 16 → 18 (`resume-wired-already`, `resume-unwired-links`), committed RED at the Wave-2 head before the fix; `resume-creating-found`'s fixture gains the issue its search finds, because a resumed check now reads that issue. F-02 to F-04: in the method, the disposition queue lists members the execute step held while Phase 8's exclusions stay in the proposal's excluded candidates; Phase 2's Input names the requested container and its position at the coordination position; Phase 10's Output names the filed cards, the wired membership and the evidence folder. F-05: `core/deploy/allowlists/skip-tool-exec-mode-check.txt`, a reason-text edit in S2 naming `compose-state.py` as the child-set module's third reader, accepted by the hub at Wave 1, now has its File Change Matrix row. F-06: § Change Description → Issues resolved status. The executor's step 6 and every skill file are unchanged | Stage-7 pass-1 report, Tier 1; the hub's determination; Stage-6 fix-cycle spoke |
| DEV-8 | 6 (Stage 6 fix cycle 2, operator ruling at Stage 9) | **Stage-8 escape Q-1, fixed on this branch.** A draft carrying a grouping label the proposal creates, with no label row naming that draft, passed `check`. The filing contract's § Labels withholds a created label at create and step 4 applies it only to the members its rows name, so the card was filed without it and `verify` reported a mismatch after the write. `check` now halts on that draft, naming the draft and the label. A label that exists at check, and a draft a label row names, are unaffected. `verify`, `snapshot`, `record` and `restore-plan` are unchanged, and § Labels still applies a created label only to the members its rows name. The tool's self-test arms 18 → 21 (`created-label-not-member`, `created-label-member`, `existing-label-not-member`), committed RED before the fix. The condition is stated in the filing contract's § Approved input, Mode H's § Step 1 and Mode E's Drafts `labels` column; neither SKILL.md changed, and both packages are rebuilt | the operator's Stage-9 ruling (fix in this release); Stage-6 fix-cycle-2 spoke |
| DEV-9 | 6 (Stage 6 fix cycle 3, Tier 1) | **Stage-7 Iteration 3 finding F-15, fixed on this branch.** The executor's failure mode "Card filed without the labels its readers select on" had a Mitigation that left out the `check` halt DEV-8 added. That Mitigation line now also states that `check` halts in step 1 when a draft carries a label the proposal creates and no label row for that label names the draft, in the words of Mode H's § Step 1 and the filing contract's § Approved input. The line is replaced in place under a skill-editor session, so the executor body does not grow (R8): 1189 lines before and after. The planner SKILL.md, every reference, the tool and its self-test are unchanged; the executor package is rebuilt | the hub's Tier 1 ruling on the Stage-7 Iteration 3 report; Stage-6 fix-cycle-3 spoke |
| DEV-10 | 6 (Stage 6 fix cycle 4, operator ruling) | **Stage-7 Iteration 4 finding F-16, fixed on this branch.** Two Membership label rows could create one absent label in two colours and pass `check`. Step 4 creates the label once, in one colour, and `verify` asserts the colour of every label row for it, so the read-back reported a mismatch after the cards were filed, whichever colour the run used. `check` now halts when the label rows that create one label state different colours, naming the label and the colours. Colours are compared without letter case, as `verify` compares them. A label that exists at check is unaffected, because `verify` asserts the colour the snapshot recorded. `verify`, `snapshot`, `record` and `restore-plan` are unchanged. The tool's self-test arms 21 → 24 (`created-label-colours-differ`, `created-label-colours-agree`, `existing-label-colours-differ`), committed RED before the fix. The condition is stated in the filing contract's § Approved input, Mode H's § Step 1 and step 4, Mode E's Membership `colour` column, the tool's docstring, and the executor's failure mode "Grouping label brought into being by applying an unknown name", whose Mitigation line is replaced in place (R8: 1189 lines before and after; the planner SKILL.md is unchanged at 806). Both packages are rebuilt | the operator's ruling on the Stage-7 Iteration 4 report (fix in this release); Stage-6 fix-cycle-4 spoke |
| DEV-11 | 6 (Stage 6 re-sync onto `main`, contention risk R3) | **`main` merged in after the organization release (#9480) merged first.** `origin/main` at `12d890c3e` was merged into the branch at `a31b09002` in one signed merge commit, `fe7bb7c59`. Git reported one textual conflict, in `core/config/allowlists/script-execution-allowlist.txt`, at the non-shell section's heading count word and at its closing paragraph. Every row and every paragraph from both sides is kept: `main`'s paragraphs for `check-enumeration-drift.py` and `check-workflow-concurrency.py` stand as written, and this release's `compose-state.py` paragraph follows them. The count was re-counted from the merged file, not taken from either side. The section rows 54 groups, each in all four forms; the drain set, the groups at the section's first fill, is still rowed in full, and the 22 groups outside it are each named in the narrative. The heading moved from SIXTEEN to TWENTY-TWO, and the closing sentence from sixteen to twenty-two (`main` read TWENTY-ONE and twenty-one); no row changed. Before the merge this branch narrated sixteen against 18 such groups rowed, the shortfall `main` had corrected for its own two tools. `core/deploy/allowlists/selftest-coverage-manifest.txt` was regenerated with `check-selftest-coverage.py --emit-manifest` (4 scope directives, 96 paths); the result is byte-identical to git's textual merge, and `--reconcile` reads CLEAN. The two plan statements the merge made untrue, the Summary's cross-release line and the Contention Map's allowlist handling cell, are reconciled in `f1636dc03` | the hub's Stage-6 re-sync brief (contention risk R3); Stage-6 re-sync spoke |

## Verification Evidence

### Engineering Commit 0

- **Stamp manifest (step 3b):** `release/tools/claim-version.sh --verify-stamp epics-compose-by-a-codified-method` — its verdict line is quoted in the Commit 0 message.
- **Plan verifier, Commit-0 families:** `release/tools/verify-release-plan.sh` on this file, and `--ciac-lint` on this file; their summary lines are quoted in the Commit 0 message. At Commit 0 every per-issue row reads its pre-fix state (the method document, the tool and the skill edits do not exist yet); the row set is the binding, not the count.

The Stage-6 verification of S1–S6 — the validator self-test and pack verdicts, the tool's twenty-four arms, the selftest-coverage reconcile, the V-blocks, the doc-link check and the `deploy.sh --check` classification — is carried in the release PR body's `### Verification Evidence` section and in the Stage-6 output comments on #9594.

## Change Description

(Authored by the Stage 6 Engineering spoke per `release/governance/RELEASE_PROTOCOL.md` § Change Description Protocol, at Engineering Commit 0, describing the release as the binding slice sequence delivers it. Operator-facing, pre-merge.)

### Outcome

Composing epics from a candidate set gets one entry point and one written method. `core/disciplines/composition-method.md` defines eleven phases in four groups — inductive entry, discovery front-end, grouping deliberation, execution rigor — each with an input, an output and an exit gate, and names the skills it composes by skill name. The release planner gains a composition mode (Mode E) that runs the method and persists one proposal in the git-ignored analysis workspace, changing no tracker state. The release executor gains a composition execute mode (Mode H) that files each approved draft verbatim, wires membership, reads it back and returns a verdict with a disposition queue, using one stdlib tool, `release/tools/compose-state.py`, which never writes the tracker itself. The Scrum pack's `epic` kind declares its grouping role, so in the default methodology a grouping resolves a native kind.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #6389 | The composition method, its recovered assets and tool, the planner's composition mode, the executor's execute mode and the Scrum grouping declaration (ADR-233 D10.1–D10.4), with eleven acceptance criteria | DONE (Stage 6) — both waves (S0–S6), the Stage-7 fix cycle, the Stage-9 fix cycle (Q-1), the Iteration-3 fix cycle (F-15) and the Iteration-4 fix cycle (F-16) are on this branch; the acceptance criteria are graded at Stages 7 and 8 |

### Key decisions

Every verdict below is recorded in § Design, § D-Decisions and § Operator Decisions — rendered.

- **D-ReleaseClass:** `novel`; bump `major` (a new mode on each of two skills).
- **D-Scope / D-Amend (operator):** D10.4 carried in the card; eleven criteria.
- **DS-1:** a new executor Mode H; Pattern Review Execute unchanged; no `OPERATIONS.md` edit.
- **DS-2:** one tool that never writes the tracker; it prints restore commands and never runs them.
- **DS-3:** eight asset families, each recovered by abstraction and verified live, or superseded by a named composed owner.
- **DS-4:** the proposal is a dated folder in the git-ignored analysis workspace, bound by SHA-256 and pinned to its repository.
- **DS-5:** two-level mode selection under the host's four-option cap.
- **DS-7:** the type schema's `level_role` row restated; its history-anchored clause preserved.

### Reversibility

**MODERATE — HIGH confidence.** A single-PR revert of the merge commit restores every source file and both committed packages; the deployed skill copies refresh on the next deploy. S1 reverts as one unit with its validator pin. The release files no issues and creates no labels. The claimed version tag is retained and recorded, never deleted.

### Downstream impact

- The intake desk's derived type registry reads the Scrum `epic` as a grouping kind with no file edit (ADR-233 D8); the release note states it (F-3).
- The pack validator's shipped-corpus pin reads one grouping kind and three execution kinds; the Scrum pack's `pack_version` is `0.3.0`.
- Whichever of this release and #9480 merges second recounts the script-execution allowlist's narrated total and regenerates the selftest coverage manifest.
- The bundle-doctrine milestone, landing second, rebases the planner's `SKILL.md`, re-bumps `version:` and rebuilds the package.
- #4212's deferral trigger fires at merge (F-4).

### Cross-references

- Release plan: this file, top section.
- Milestone: `epics-compose-by-a-codified-method` (milestone 454).
- ADR: ADR-233 (`core/ADRs/ADR-233-composition-method-is-core-and-enters-through-the-release-planner.md`).
- Stage-4 plan: #9592. Stage-5 design and Revision 1: #9593. Adversarial design review: #9612. Stage-6 Engineering: #9594.
- User-facing release notes: authored at Stage 13 Close per the release-notes standard.
