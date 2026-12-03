---
title: Release Plan — organization-data-adopts-safely (selection lifts to the organization tier, and adopting an organization keys live data in one verified run)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor; the rule-computed next-free at Engineering Commit 0 is v6.03, equal to the Stage-4 provisional; the concrete number binds at the Stage-12 atomic claim)
milestone: organization-data-adopts-safely
release_class: novel
reversibility: MODERATE / Confidence HIGH — three cards on one branch, one pull request and one merge; the two tools and their tests are new files and the doc sections and amendment notes are additive, so a revert of the merge commit restores the tree and the skill package regenerates from the reverted source. The release writes no operator data; each operator-run tool run is dry-run by default with backup, verify and rollback (CHEAP per run). A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `organization-data-adopts-safely`

**Milestone:** `organization-data-adopts-safely`. Three cards: **#9283** (the composer applies the organization tier, Wave 1), **#9284** (the migration harness, Wave 2) and **#9285** (the add-organization tool, Wave 3), a slice of the organization-boundary epic (#9279). The Stage-4 planning sub-task **#9356** carries the approved plan (comment 7351935716). The Stage-5 designs are on **#9357** (7353690751, #9283), **#9358** (7353355409, #9284) and **#9359** (7355212801, #9285); the Phase A6.5 adversarial reviews are on **#9374** (7356353839), **#9375** (7356551554) and **#9376** (7356367832); the reconciliation addendum is on #9357 (7357971445 and 7357974044, parts 1–2).

**Version identity:** **versioned** — bump-class **`minor`**. The concrete number binds only at the Stage-12 atomic claim (ADR-092): the branch and this file stay slug-primary while in flight, and the Header `**Version**` cell carries the double-brace release-version placeholder, which this file reproduces in that cell only. The rule-computed next-free at Engineering Commit 0 is **`v6.03`**, equal to the Stage-4 provisional.

**Topology:** D-C **SINGLE** — one release branch, `release/organization-data-adopts-safely`, cut from `origin/main` at `d6194905f`; one pull request opened in **draft**; one merge into `main`.

**Concurrency posture:** **P0 fully serial**: Commit 0, then W1 (#9283) → W2 (#9284) → W3 (#9285), one Stage-6 Engineering spoke per wave, each starting from the previous wave's pushed head. Force-push, `--force-with-lease` included, is not used on the shared branch.

**Release class:** `novel`; Stage 9 review depth **Deep**.

> **Provenance and precedence.** This file transcribes the Stage-4 Release Planning output on #9356 (7351935716) and is amended, in order, by: the readiness (Mode R) decisions the Stage-4 plan carries; the three Stage-5 designs; the Stage-5 Decision Recorded (7355522477); the three Phase A6.5 reviews; the Collective Review Decision Recorded (7356881178); the reconciliation addendum (7357971445, 7357974044); and the addendum consumption record (7358027020). Where they differ, the later source wins. Stage 6 builds each card from its design **as amended by the addendum**, and the addendum's § 6 build list is each wave's change list.

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — the durable determination (D-Version, recorded at the Stage-4 plan): new deploy tools and protocol text are "Protocol text addition", the skill's exit-list line is "Skill configuration update", and there is no new skill, no new governance file and no altered skill processing logic, per the Bump-Class Selection Guide. AI-004 (R16) resolved NO at Stage 5, so the major floor does not apply. The rule-computed next-free re-verified at Engineering Commit 0 is `v6.03` (§ Commit-0 Version Re-Verify Record); the Stage-12 atomic claim decides it. |
| **Date Created** | 2026-12-02 (Wednesday) — the Stage-4 plan; Engineering Commit 0 on 2026-12-02 (Wednesday, UTC) |
| **Release Manager** | Agent-assisted (release-hub; one Stage-6 Engineering spoke per wave) |
| **Status** | Executing — Dev Testing Pass 5 fix-now items; the `dt-eng-pass-4` Engineering pass applied; Dev Testing re-review next |
| **Branch** | `release/organization-data-adopts-safely` |
| **PR** | opened in **draft** at Stage 6, after the Commit-0 push |
| **Milestone** | `organization-data-adopts-safely` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-02, domain: data }`

**Date variable.** `${AUDIT_DATE_UTC}` = **`2026-12-02`**, resolved once at Engineering Commit 0 with `date -u +%Y-%m-%d`, per the date-variable convention ("resolves at Stage 6 first commit … Engineering propagates the resolved value consistently across all artifacts in the release"). Every wave uses this one value wherever its design needs the date.

## Commit-0 Version Re-Verify Record

### Version half (steps 1–3, pre-write)

1. `git fetch --tags origin` and `git fetch origin main` at Commit 0: `origin/main` = `d6194905f`; the highest version tag is `v6.02`; no `v6.03` tag exists on the remote (`git ls-remote --tags origin 'v6.03*'` returned nothing; control, the same read for `v6.02`: 1 ref).
2. Recomputed next-free for bump-class `minor` through the version-claim adapter (`release/tools/claim-version.sh --sha d6194905f --bump minor --dry-run`): **`v6.03`**. Control, `--bump major`: `v7.00`.
3. `v6.03` is not in the claimed set and equals the recomputed next-free: **PROCEED**. The tag arm binds. Three in-flight siblings compute the same slot (§ In-Flight Release Roster); the atomic claim arbitrates (risk R8).

### Manifest half (step 3b, post-write and pre-commit)

`release/tools/claim-version.sh --verify-stamp organization-data-adopts-safely` — run after this file was written and before its commit; its result is recorded in the Engineering Commit 0 message and in § Verification Evidence.

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | under § Header |
| 2 | File Change Matrix (machine-readable) | § File Change Matrix (the Stage-5 refined matrices as the addendum's § 6 build lists amend them) |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria (CIAC-1 to CIAC-4 and CIAC-6 verbatim; CIAC-5's body replaced per the addendum § 5) |
| 4 | Verification Plan | § Verification Plan |
| 5 | the release-version stamp manifest | § Header, the **Version** cell; no `--stamp-file` artifacts |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class declaration | § Release Class declaration |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | Stage 4 `d6194905f`; branch cut at `d6194905f` (`d6194905f..origin/main` is empty at Commit 0) |

## Summary (30 seconds)

- **Three cards, one branch, one PR, serial.** #9283 states the organization tier in the portfolio write-back contract (§ 8) and implements it in the deterministic composer: the served organization, the unassigned and unreadable reports, and the one un-migrated stop, with eight self-test arms and one new ten-file two-organization fixture. #9284 adds the migration harness — dry-run default, backup, atomic apply, verify, rollback, run lock — as the sole writer of owner keys. #9285 adds the add-organization tool, which creates the Organization records and the operator's Person and keys every shared record through the harness in one verified run, plus the six-line Tier-2 reopening of the frozen entity model.
- **Surface counts:** 14 / 10 / 12 (W1 / W2 / W3), each at or below its L ceiling. The bundle reads 24 raw / 28 effective; the operator's Overrides G3-15 and G3-12 P3 keep it whole.
- **Version:** bump-class minor, provisional `v6.03`, binding at the Stage-12 claim.
- **Release gate:** ADR-243 Accepted binds #9283's Stage-12 merge only (D-ADR-243); it reads Accepted now and is re-read at the Stage-12 gate.

## Phase A0 — Triage→Design Re-Review

Transcribed from #9356 (re-review date 2026-12-02, Wednesday; baseline `d6194905f`). The G-PL5 cache read **missed** (all three cards and the milestone description were edited after readiness run 3 captured its operands), so PT-1..4 were re-derived in full: **0 C3, 1 C2, 0 Tier 0**. The C2 is a citation refinement on #9285 AC-6 (Card Adjustment CA-4). A0 sub-gates: G-PL1 PASS with one C2 · G-PL2 PASS ×3 · G-PL3 SKIP (no commit between the baseline and `origin/main`) · G-PL4 admit-still-valid ×3. The currency decision read CONVERGENT: no-op on composition, plus a Parallelization Map amendment (CA-1 to CA-3).

## Dependency Graph

Source: the native GitHub Dependencies API (`issues/{n}/dependencies/blocked_by` and `/blocking`), read 2026-12-02.

```
#9282 (closed, organization-boundary-founded) ──┬──▶ #9283 ──┐
                                                └────────────┼──▶ #9285
                              (no upstream) ──▶ #9284 ───────┘
```

- **In-bundle edges (2):** #9283 → #9285 and #9284 → #9285. **Inbound edges from outside the bundle (2):** #9282 → #9283 and #9282 → #9285; #9282 is closed. The graph is acyclic. **G3-07 stays PASS:** no member waits on a later milestone.
- **Outbound edges to later milestones (6), all hard and all in the same epic:**
  - #9283 → #9293 (readers-select-by-organization)
  - #9284 → #9287 (organization-protection-and-placement)
  - #9284 → #9299 (context-surfaces-scope-by-organization)
  - #9284 → #9301 and #9304 (organizations-close-cleanly)
  - #9285 → #9304 (organizations-close-cleanly)
  
  None of these is on the Parallelization Map (Card Adjustment CA-2).
- **Build edges and release gate:** the only release gate is ADR-243 Accepted, which binds #9283's Stage-12 merge only (D-ADR-243). It is satisfied now, and it is re-read at the Stage-12 gate.

## Implementation Sequence

**Topology:** D-C SINGLE. One branch, `release/organization-data-adopts-safely`, cut from `origin/main` at `d6194905f`. One PR, whose Issue References block carries the three members' entries. **D-Concurrency Posture: P0** (fully serial): W2 and W3 share five files (README, allowlist, manifest, workflow, `docs/UPDATE.md`), and all three waves revise `docs/organizations.md`.

| Wave | Card | Execution path | Notes |
|---|---|---|---|
| Commit 0 | plan file | the W1 Engineering spoke (see § Deviation Log DEV-1) | Re-verify the version (`claim-version.sh --dry-run`, then `--verify-stamp`) |
| W1 | #9283 | ordinary Engineering spoke, **plus a sanctioned `pmo-skill-editor` Mode A (Targeted edit) session for `operations/skills/weekly-status-rollup/SKILL.md`** and its package build | The contract § 8, the composer and its eight arms, the ten-file fixture, `docs/organizations.md` § Which organization a run serves. 14 surfaces |
| W2 | #9284 | ordinary Engineering spoke | The harness, its test, one workflow step, the registration rows, the concurrency scope note, the docs, row S-48. Builds the W2 spec addendum posted on #9361 (7358014842). 10 surfaces |
| W3 | #9285 | ordinary Engineering spoke (editability refreshed to unconstrained at Stage 5: the project-initiator row dropped) | The add-organization tool, its test (reuses W1's fixture), the docs § Runbooks, the six-line Tier-2 reopening (authorized only by the Stage-9 GO) and register row CW-9. 12 surfaces |

**Amended at Stage 5 and Collective Review (the addendum's § 6 build lists).**
- **Commit 0** writes this file and runs the Commit-0 version re-verify (steps 1–3b).
- **W1 (#9283)** builds design Changes 1–14 as amended by D-CR-C1 (the stop counts every shared record, including non-entity shared pages) and the #9374 review's FM-1..FM-5 (FM-5 option (a)). The composer's shared functions are module-level with the names and return shapes register row 9283/INT-9 binds. Commit slices: the contract; the fixture; the composer and its self-test; the docs; the sanctioned skill edit plus its package. **Not built:** a fourth walker, a parity-test change, a new fixture file, any change to the § 8.5 segment, or a composer flag.
- **W2 (#9284)** builds design Changes 1–11 as amended by the W2 spec addendum (A1–A10): declared creates on the harness `Plan` (D-S5-9285-FB), the `initiative-sponsor` write class (D-S5-9285-FA), the `org-field` V-ORG-08 refusal (D-CR-C3), and the D-CR-T1 fixes. **Not built:** state-aware `org-field` admission, the agent-session `--apply` refusal, the two-act cross-organization move, any edit to `update.sh` or `update.ps1`.
- **W3 (#9285)** builds design Changes 1–13 as amended: D-9 replaced whole (D-CR-OR), the `--spec` refusal, the sponsor clause narrowed to open initiatives (D-CR-C2), and CW-9 in the lifecycle matrix § 3.3 (D-CR-CW9). **Not built:** FM-2's refusal and its `--allow-unassigned` flag (D-CR-FM2).
- **Phase C1 Change Description** (`RELEASE_PROTOCOL.md` § Change Description Protocol) is authored by the final Engineering wave, once every card has landed, and before the PR is marked ready at Stage 9.

### Agent-Editability Read (Stage 4)

**Derivation** — controls read at commit `d6194905f`:
- **Tier-0 floor.** `core/hooks/block-autonomy-ceiling.sh` has every `case` block whose arms invoke `always_block "BLOCK-AUTONOMY-001"`. **2 blocks observed** (3 invocations: one in block 1, two in block 2).
  - Block 1 arms, verbatim: `"${PRIMARY_ROOT}/CLAUDE.md"` · `"${PRIMARY_ROOT}/projects/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/OPERATIONS.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/OPERATIONS.md"` · `"${PRIMARY_ROOT}/pmo-platform/RELEASE_PROTOCOL.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/RELEASE_PROTOCOL.md"` · `"${PRIMARY_ROOT}/.claude/settings.json"` · `"${PRIMARY_ROOT}/.claude/hooks/"*` · `"${PRIMARY_ROOT}/.claude/rules/"*`.
  - Block 2 (repository-membership stage) arm, verbatim: `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`.
  - Tracked-index test at `d6194905f`: `git ls-files` returns 0 for `.claude/settings.json`, `.claude/hooks/`, `.claude/rules/`, `projects/CLAUDE.md` and any `CLAUDE.md`; those arms are discarded. The control, `core/hooks/`, returns 92.
  - The surviving union is 3 tracked files: `core/governance/OPERATIONS.md`, `operations/OPERATIONS.md` and `release/governance/RELEASE_PROTOCOL.md`, plus any future `*/CLAUDE.md` via block 2.
- **Sanctioned-session gate.** `core/hooks/block-skill-direct-edit.sh`:
  - `SKILL_SCOPE_RE` = `'(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$'`;
  - arming key = `^skill_discipline_migrated_v10_2:[[:space:]]*true[[:space:]]*$`;
  - exemption list resolved through the deployed `lib-instance-path.sh` at `<workspace>/pmo-instance/skill-editor-exemption-list.txt`: **present (1 entry)**. Neither `weekly-status-rollup` nor `project-initiator` is listed.

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #9283 | `operations/skills/weekly-status-rollup/SKILL.md` | no | regex ✓ · arming key ✓ (line 7) · not exempt ✓ | sanctioned-session-required | **sanctioned-session-required** | `sanctioned-session: pmo-skill-editor Targeted edit` |
| #9283 | `packages/weekly-status-rollup.skill` (+ `.sha256`) | no | build-script output → class of its source | sanctioned-session-required | — | built inside the same session |
| #9283 | contract, composer, fixture, `docs/organizations.md`, README (cond.) | no | conjunct 1 false | unconstrained | — | ordinary Engineering spoke |
| #9284 | every write-set row (11, incl. conditional `update.sh` / `update.ps1`) | no | conjunct 1 false | unconstrained | **unconstrained** | ordinary Engineering spoke |
| #9285 | `operations/skills/project-initiator/SKILL.md` (CONDITIONAL) + package | no | regex ✓ · arming key ✓ (line 7) · not exempt ✓ | sanctioned-session-required | **sanctioned-session-required** at the largest option; **unconstrained** if Stage 5 drops the row | `sanctioned-session: pmo-skill-editor Targeted edit` |
| #9285 | the other 14 rows (incl. the four frozen entity-model files) | no | conjunct 1 false | unconstrained | — | ordinary Engineering spoke |

No path is `tier-0-floored`. The hook-bypass variable is never an execution path. `unconstrained` means no control refuses the write; it does not mean ungoverned. The four frozen-file edits remain a Tier-2 change, authorized by the Stage-9 GO.

**Commit-0 re-read.** `d6194905f..origin/main` is empty at Commit 0, so the derivation above stands. Stage 5 changed two rows: #9283 adds no composer flag, so its conditional README row resolves to no edit (D-S5-9283-F3, recorded facts); and AI-004 (R16) resolved NO, so #9285's `operations/skills/project-initiator/SKILL.md` row and its package drop and #9285's card class is **unconstrained** (refreshed on #9362). #9283 stays **sanctioned-session-required** for `operations/skills/weekly-status-rollup/SKILL.md` and its package.

## Stage Applicability Matrix

| Issue | 5 Solutioning | 6 Engineering | 7 Dev Testing | 8 QA | 9 Plan Review | 10–11 | 12 Execute | 13 Close |
|---|---|---|---|---|---|---|---|---|
| #9283 | **Yes**: a composer-flag choice is open; ADR-243/245 tier semantics | Yes (W1, sanctioned session for the skill) | Yes (functional: composer) | Yes | Yes (release) | Compress (git-native) | Yes (ADR-243 gate re-read) | Yes |
| #9284 | **Yes**: the mechanism is `[ASSUMPTION – CONFIRM]` directional; the second consumer (#8030) needs are read here | Yes (W2) | Yes (new tool) | Yes | Yes | Compress | Yes | Yes |
| #9285 | **Yes**: the Person-creator mechanism is open; the update path is open | Yes (W3) | Yes (new tool) | Yes | Yes (Deep: Tier-2 reopening) | Compress | Yes | Yes |

No stage is skipped. Every card is a functional change, and every card carries an open design choice.

## Contention Map

**Within the release (A4 op 1).** The P0 order W1 → W2 → W3 resolves every row:

| File | Cards | Shape | Resolution |
|---|---|---|---|
| `docs/organizations.md` | #9283, #9284, #9285 | three new sections, each disjoint; **#9283 and #9285 both revise 'What the boundary does today'** | W3 rebases on W1's revision; CIAC-1 |
| `core/deploy/tools/README.md` | #9283 (cond.), #9284, #9285 | row appends / one row edit (line 110) | append-pattern |
| `core/config/allowlists/script-execution-allowlist.txt` | #9284, #9285 | appends | append-pattern |
| `core/deploy/allowlists/selftest-coverage-manifest.txt` | #9284, #9285 | appends | append-pattern |
| `.github/workflows/release-tooling-smoke.yml` | #9284, #9285 | one step each | serial |
| `docs/UPDATE.md` | #9284, #9285 | update-path text | serial |
| `update.sh` / `update.ps1` | #9284, #9285 (both cond.) | update-path offer | serial; Stage 5 decides both together |
| two-organization fixture | #9283 creates, #9285 reads | creator → reader | the dependency edge already orders it; CIAC-2, CIAC-3 |

**Cross-PR overlap audit (A4 op 2)** — baseline SHA `d6194905f`, 2026-12-02T15:58Z.
- **Population:** 3 open PRs. #9258: 29 files. #9259: 53 files. #9260: draft, 25 files. Each count equals the PR's `changedFiles`.
- **#9259 ∩ FCM = 2 files:**
  - `core/config/allowlists/script-execution-allowlist.txt`: one pure-append hunk (`@@ -774,6 +774,32 @@`). This release appends near the tool block at lines ~1296–1319. **`overlap_class`: append-pattern, LOW.**
  - `update.sh`: 10 hunks (+84 / −13, lines 131–1425). This release's edit is conditional and has no diff yet. **`overlap_class`: single-pr today.** Re-baseline after #9259 merges, as the map's in-repo-home-is-guarded row says.
- **#9258 ∩ FCM = 0; #9260 ∩ FCM = 0.** No PR carries a rename or delete row.

### Baseline SHA

`d6194905f` — the Stage-4 A4 audit-start commit and the branch cut point.

### In-Flight Release Roster

**Measured at:** `d6194905f` · `2026-12-02T15:58:00Z` · **Population:** n=3 sibling(s)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `in-repo-home-is-guarded` | `#9259` | `d879ebfbd` | `minor` | `v5.15` (stale) | `v6.03` | `update.sh`, `core/config/allowlists/script-execution-allowlist.txt` |
| `one-resolver-and-release-tool-routing` | `#9260` (draft) | `776d44242` | `minor` | `v5.15` (stale) | `v6.03` | — |
| `worktree-sessions-reach-in-repo-homes` | `#9258` | `e14cf51cb` | `minor` | `v5.15` (stale) | `v6.03` | — |

The roster is a pinned measurement with no verdict. Stage 9 Phase A6.6 re-measures it.

### Structural blast radius and cross-milestone contention

**Structural blast radius (A4 sub-audit).**
- **Mover axis:** this release declares no rename, relocate or delete, so `SURFACE(R)` holds no paths. No sibling has an R or D row. **No mover-axis Tier-S edge.**
- **Version axis:** `SURFACE(R)` = {`Δversion/6.3.0`}, and **each of the 3 siblings intends the same token**. That is **3 version-axis serialization points**: the first to claim at Stage 12 takes v6.03, and the others take next-free at their own claim. These are recorded as Tier-S rows (CA-2) and in the Risk Register (R8).

**Across milestones (A0 Parallelization-Map re-derivation).**
- **Probe population:** 245 open, milestoned, non-sub-task, non-member issues. 222 have an Affected Files section; 23 have none and are INDETERMINATE (listed in Evidence).
- **Matched:** every existing map row (14 file-contention rows plus the #9282 hard row).
- **New, not on the map:**

| Other milestone | Direction | Edge type | Body confirmation |
|---|---|---|---|
| cross-project-rollups-have-one-home | bidirectional | file-contention | #7508 edits `operations/skills/weekly-status-rollup/SKILL.md` § Output Formatting, and conditionally `operations/skills/project-initiator/SKILL.md` |
| readers-select-by-organization (existing row, widen) | this-blocks-other + bidirectional | **hard** + file-contention | #9293 is blocked by #9283. #9295 also edits `weekly-status-rollup/SKILL.md`, #9294 `project-initiator/SKILL.md` and #9296 `docs/organizations.md` |
| entity-key-and-referential-contract (existing row, widen) | bidirectional | file-contention | #5850 edits `operations/skills/project-initiator/SKILL.md` (closure archives XPD), against our conditional row |
| organization-protection-and-placement | this-blocks-other + bidirectional | **hard** + file-contention | #9287 is blocked by #9284; #9286 and #9287 edit `docs/organizations.md` |
| context-surfaces-scope-by-organization | this-blocks-other | **hard** | #9299 is blocked by #9284 |
| organizations-close-cleanly | this-blocks-other + bidirectional | **hard** + file-contention | #9301 and #9304 are blocked by #9284, and #9304 also by #9285; #9301–#9304 edit `docs/organizations.md` |
| cross-organization-writes-are-caught | bidirectional | file-contention | #9290 and #9291 edit `docs/organizations.md` |

- **Rejected by reading:** #5842 on `compose-portfolio.py` ("may reuse … type checks", no edit).
- **Package-sidecar class:** two releases editing the same skill both change its `.skill.sha256`. Whichever merges second rebuilds the package (Check 7). This applies to the weekly-status-rollup and project-initiator rows above.

## File Change Matrix

The three cards' Stage-5 refined matrices as the addendum's § 6 build lists amend them, transcribed once. #9283: 14 surfaces (the contract, the composer, ten fixture files, `docs/organizations.md`, the weekly-status-rollup SKILL.md) plus its generated package. #9284: 10 surfaces, with row S-48 promoted (its condition, the hub accepting R3, fired at D-S5-9284-R3). #9285: 12 surfaces, with CW-9 in the lifecycle matrix § 3.3 (D-CR-CW9). Shared files appear under each card that edits them. No row is a delete or a move.

```
# ── Commit 0 ──
release/releases/plans/organization-data-adopts-safely_RELEASE_PLAN.md   add    # this file; renamed under plans/v6/ at the Stage-12 claim
# ── #9283 (W1) ──
core/standards/portfolio-writeback-contract.md                           edit   # purpose: line, line 28, new § 8 Organization tier, § 7.6 diagram two lines
core/deploy/tools/compose-portfolio.py                                   edit   # organization tier, unassigned report, un-migrated stop, eight self-test arms
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/_config/org-a.md                                   add
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/_config/org-b.md                                   add
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/_config/port-a/portfolio-record.md                 add
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/_config/port-a/PORTFOLIO.md                        add
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/_config/port-b/portfolio-record.md                 add
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/_config/port-b/PORTFOLIO.md                        add
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/proj-a/PROJECT.md                                  add
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/proj-b/PROJECT.md                                  add
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/proj-a/04-PMO-Operations/proj-a_Rollup.md          add
core/deploy/tools/tests/fixtures/portfolio-composer-two-organization/proj-b/04-PMO-Operations/proj-b_Rollup.md          add
docs/organizations.md                                                    edit   # adds Which organization a run serves; revises What the boundary does today
operations/skills/weekly-status-rollup/SKILL.md                          edit   # line 292 exit-2 list + version — sanctioned pmo-skill-editor Mode A
# ── #9284 (W2) ──
core/deploy/tools/migration-harness.py                                   add    # mode 100755
core/deploy/tools/tests/test_migration_harness.py                        add    # mode 100755; live-data tree built in a temp dir, no fixture directory
.github/workflows/release-tooling-smoke.yml                              edit   # one step in closeout-smoke
core/config/allowlists/script-execution-allowlist.txt                    edit   # append rows + count narrative
core/deploy/allowlists/selftest-coverage-manifest.txt                    edit   # one line, through --emit-manifest
core/deploy/tools/README.md                                              edit   # one inventory row
core/disciplines/concurrency-safeguards.md                               edit   # one line under the Scope boundary
docs/organizations.md                                                    edit   # adds Changing live data safely; one sentence in What the boundary does today
docs/UPDATE.md                                                           edit   # new § 3.7 after § 3.6
core/standards/instance-data-placement-standard.md                       edit   # register row S-48 — promoted from conditional at Commit 0 (D-S5-9284-R3)
# ── #9285 (W3) ──
core/deploy/tools/add-organization.py                                    add    # mode 100755
core/deploy/tools/tests/test_add_organization.py                         add    # mode 100755; reuses the W1 fixture and the single-portfolio fixture; adds no fixture file
.github/workflows/release-tooling-smoke.yml                              edit   # one step
core/config/allowlists/script-execution-allowlist.txt                    edit   # append rows
core/deploy/allowlists/selftest-coverage-manifest.txt                    edit   # one line
core/deploy/tools/README.md                                              edit   # one row after the harness row
docs/organizations.md                                                    edit   # adds Runbooks; revises What the boundary does today
docs/UPDATE.md                                                           edit   # § 3.7 (the W2 subsection)
core/disciplines/project-entity-model.md                                 edit   # § 4 entity 10 Owning agents + § 6 Person row + Tier-2 amendment note
core/schemas/entity-field-schemas.md                                     edit   # § 5 Person row + note
core/schemas/entity-field-lifecycle-matrix.md                            edit   # § 6.10 + note; register row CW-9 in § 3.3 and its note after the § 6.17 table
core/standards/entity-lifecycle-protocol-shared-portfolio.md             edit   # § 3.1 Axis-1 line + create row + note
# ── Generated (class of source; not hand-authored) ──
packages/weekly-status-rollup.skill                                      edit   # build-skill-packages.sh inside the sanctioned W1 session (Check 7)
packages/weekly-status-rollup.skill.sha256                               edit
```

#### Release-wide explicit non-scope

```
operations/skills/project-initiator/SKILL.md                             NOT EDITED   # AI-004 resolved NO; the tool is declared a Person creator at the six lines
packages/project-initiator.skill                                         NOT EDITED   # follows the skill row
packages/project-initiator.skill.sha256                                  NOT EDITED
core/ADRs/ADR-243-portfolio-scoped-selection.md                          NOT EDITED   # the gate is read, never edited
core/ADRs/ADR-245-organization-boundary.md                               NOT EDITED   # cited by path, never edited
core/deploy/tools/tests/test_corpus_walker_parity.py                     NOT EDITED   # discover_rollups keeps its one-argument call; the harness's project-record walk is held by its own suite (F-03)
core/deploy/tools/tests/fixtures/portfolio-composer-single-portfolio/    NOT EDITED   # extra cases are in-test temp copies (CIAC-3)
core/deploy/tools/tests/fixtures/portfolio-composer-two-portfolio/       NOT EDITED   # extra cases are in-test temp copies (CIAC-3)
```

- `update.sh` and `update.ps1` are NOT EDITED by any card: the update path is docs-only (D-8; D-S5-9284-R3). They are named here rather than in the block above because the matrix reader recognises no repository-root path.
- #9283 writes no row of `core/deploy/tools/README.md`: the organization tier adds no composer flag (D-S5-9283-F3). W2 and W3 append their own rows.
- No issue outside this milestone is edited.

**Placement:** G-PL3 SKIP, so every new file sits at a current-main path (`core/deploy/tools/`, its `tests/` and `tests/fixtures/`).

## Integration Register (`<issue>/INT-n`, reconciled at Collective Review)

Transcribed once from the reconciliation addendum (part 1/2, § 2), which merged the three designs' INT registers into one: 21 rows, one per shared surface, each with an owning card and a verification method. Rows are graded at Stage 8 Phase B on the card named in "Graded on", with the Stage-8 per-criterion verdict enum.

| Id | Assertion (shared surface) | Owner (wave) | Verification method | Graded on |
|---|---|---|---|---|
| 9283/INT-1 | **§ 3.0d resolution.** The composer's `org(record)`, its chain-head count and its unassigned set match the schema rows for Project and Portfolio and the counting paragraph. A project's own key is used only when its Portfolio carries none, and a carried but unreadable Portfolio key excludes the project as owner key unreadable | #9283 (W1) | Stage 8 read of `entity-field-schemas.md` § 3.0d against contract § 8.3; self-test arm `organization-key-dispositions` (its combination case) | #9283 |
| 9283/INT-2 | **§ 3.20 fields.** The fields the composer reads are spelled as § 3.20 names them, its rejections match V-ORG-02 and V-ORG-10, and both fixture Organization records pass V-ORG-01..04, 06, 08, 10 and 11 (V-ORG-05 is the stated exception) | #9283 (W1) | Stage 8 read; arm `organization-records` | #9283 |
| 9283/INT-3 | **Chain 24.** The composer reads both carriers, a `relationships` entry of type `SUPERSEDES` and the `supersedes:` scalar. It resolves a target by `organization_id` first, then by filename stem, rejects a fork, a cycle and a dangling edge (at two or more candidates), and counts one organization per chain | #9283 (W1) | arms `organization-chain-head` (one case per carrier form) and `organization-records` | #9283 |
| 9283/INT-4 | **The one stop = ADR-245 Decision item 3.** § 8.4's conjunction holds over every shared record: Portfolio records, plus the Person, System and Vendor records and the non-entity shared pages that the composer's existing corpus walk classifies. § 8.3 follows item 7's chain. Both are cited by path | #9283 (W1) | Stage 8 read; arm `organization-stop` (its near-miss cases) | #9283 |
| 9283/INT-5 | **The stop clears.** On the two-organization fixture's before-state (both Portfolio keys stripped), plus #9285's in-test plants, the composer exits 2 with `un-migrated organization data`. After the add-organization run it exits 0, and the § 8.5 segment reads `unassigned Portfolio record(s): none` and `unassigned project(s): none` | #9283 (W1) × #9285 (W3) | arm `ac3_stop_clears` | #9285 |
| 9283/INT-6 | **Record location.** Every Organization record the add-organization tool writes is at `_config/<organization_id>.md`, inside the § 8.1 walk, with `entity_type` exactly `Organization` | #9283 (W1) × #9285 (W3) | arm `ac1_create_order`; the `create` row (9284/INT-6) | #9285 |
| 9283/INT-7 | **Remedy name.** The stop's message names "the add-organization tool" by role. W3's runbook maps the role to the file name, and no later wave edits the composer or the SKILL.md for the name | #9283 (W1) × #9285 (W3) | Stage 8 read | #9285 |
| 9283/INT-8 | **Key form.** Every key the harness writes is `owner_org_id: <organization_id>`, a bare slug with no inline comment, and the composer reads it as `ok`, not `polluted` | #9284 (W2) × #9283 (W1) × #9285 (W3) | arm `ac2_copy_atomic_idempotent`; the § 8.5 segment after `ac3_stop_clears` | #9285 |
| 9283/INT-9 | **The composer API, binding** (#9374 FM-4). Module-level functions with these names and return shapes: `discover_organization_records(root, *, notices=None) -> {organization_id: (rel, lifecycle_state, supersedes_target or None)}`; `organization_heads(orgs) -> {organization_id: head_id}`; `portfolio_owner_keys(root, records) -> {portfolio_id: (raw or None, conflicting: bool)}`; `owner_key_disposition(raw, orgs, heads) -> (disposition, head or None)`, where the disposition is one of `unkeyed`, `polluted`, `neutral`, `unresolved` or `ok`; `shared_record_class(rel, scalars, status) -> Optional[str]`, returning `"Person"`, `"System"`, `"Vendor"`, `"shared-page"` or `None`; and `discover_rollups(root, *, shared=None) -> list`, whose return is unchanged | #9283 (W1) | Stage 8 read of the composer; the harness and the tool load these by path (9284/INT-3, 9284/INT-7, 9285/INT-2) | #9285 |
| 9284/INT-1 | **`owner_org_id` writes** (refines CIAC-4). The add-organization tool writes no `owner_org_id` line itself: every key reaches disk as a harness `owner-key` Change. After a two-organization run `--verify` exits 0, and the events carry `writer: migration harness` and `producer: add-organization.py` | #9284 (W2) × #9285 (W3) | arm `int_no_direct_key_write`; journal read | #9285 |
| 9284/INT-2 | **One gate.** One harness `--plan <digest>` covers the declared creates, the `owner-key` Changes and the `initiative-sponsor` Changes. There is no second token, and the exits stay 0/1/2/3 | #9284 (W2) × #9285 (W3) | arms `ac1_gate` (W2) and `ac1_create_order` (W3) | #9285 |
| 9284/INT-3 | **One chain-head definition.** The composer's module-level `organization_heads()` is it. The harness's `chain_head()` delegates to it by path, and the tool defines none. All of them name the same head on the two-organization fixture plus an in-test superseded pair in each carrier form | #9283 (W1) × #9284 (W2) × #9285 (W3) | arms `cw7_member_clear` (W2) and `ac3_superseded_head` (W3) | #9284 and #9285 |
| 9284/INT-4 | **Copies, creates and rollback.** An add-organization run's copies and journal land where a direct run's do (S-48). Rollback restores every record the run changed and sets aside every record it created (`.<name>.rolled-back-<run-id>`), restoring before it sets aside. It never deletes, and it leaves the folders it created | #9284 (W2) × #9285 (W3) | arms `fb_rollback_retires_create` (W2) and `int_rollback_retires_creates` (W3) | #9285 |
| 9284/INT-5 | **Update-path text.** `docs/UPDATE.md` § 3.7 names both tools in one subsection, and neither card edits `update.sh` or `update.ps1` (the D-8 assumption) | #9284 (W2) × #9285 (W3) | `git diff --name-only origin/main...HEAD -- update.sh update.ps1` is empty; Stage 8 read | #9285 |
| 9284/INT-6 | **The `create` row.** It admits exactly two triples: (add-organization tool, `Organization`, `_config/<organization_id>.md`) and (add-organization tool, `Person`, `_pmo/people/<person_id>.md`). `entity_type` must match exactly, the id field must equal the filename stem, and a create body carries no `owner_org_id`, `sponsor` or `sponsor_external`. Each refusal has its own arm, and Changes are grouped one copy per path, with restore before set-aside | #9284 (W2) × #9285 (W3) | W2 self-test `create-refused-*` arms (6); W3 `ac1_create_order` | #9285 |
| 9284/INT-7 | **The harness API additions.** `Plan.creates`, `validate_root(root, write_class)`, `in_platform_repository(path)` and `eligible(root, rel_path)` exist with their stated shapes, and `API_VERSION` stays 1 | #9284 (W2) | Stage 8 read; W2 self-test `root-class` | #9285 |
| 9285/INT-1 | **Same-run creates** (F-B (a)). One apply covers the creates and the keys. The journal holds `dir-created` where a parent folder was missing, then `created`, then the Person's key as `changed`. V2 accepts only the declared creates | #9285 (W3) × #9284 (W2) | arms `ac1_create_order`, `int_rollback_retires_creates` | #9285 |
| 9285/INT-2 | **Root, spec location and eligibility.** The tool refuses a root or a `--spec` that `in_platform_repository()` places inside the platform repository or a worktree, and a root that `validate_root()` refuses. Its list of records with no organization after the plan uses the harness's `eligible()` for the population and the composer's key reader and disposition helper for § 3.0d | #9285 (W3) × #9284 (W2) × #9283 (W1) | arm `int_root_refused` (root and spec); arm `ac2_incomplete_mapping`; the `dt-eng-pass-3` arms, one per key state: `qf02_duplicate_portfolio`, `qf02_portfolio_key_unresolved`, `qf02_portfolio_key_polluted`, `qf02_portfolio_key_neutral`, `qf02_portfolio_keys_conflicting`, `qf02_project_key_unresolved` and `qf02_person_key_unresolved`, and the `dt-eng-pass-4` arm `qf02_shared_page_key_unresolved` | #9285 |
| 9285/INT-3 | **The sponsor class** (F-A (a)). Each move is a harness `initiative-sponsor` act, journaled and rolled back. A completed or cancelled initiative is reported, not moved. The matrix carries CW-9 in § 3.3, added by W3: W2's text cites CW-9, and W2's own Stage 8 does not grade that row's presence | #9285 (W3) × #9284 (W2) | arms `ac2_sponsor_move` (W3) and `fa_initiative_sponsor` (W2); `grep -c -F '**CW-9**' core/schemas/entity-field-lifecycle-matrix.md` = 1 | #9285 |
| 9285/INT-4 | **Docs build-on** (CIAC-1, R12). Exactly three level-2 headings in `docs/organizations.md` match the three exact titles `## Which organization a run serves`, `## Changing live data safely` and `## Runbooks` (one `grep -c -E` whose pattern alternates the three titles, anchored at both ends, reads 3). The boundary paragraph keeps W1's composer sentence, W2's harness sentence and W2's move-note sentence, and loses only "No tool in the platform creates an Organization record" | #9285 (W3) × #9283 (W1) × #9284 (W2) | the grep; Stage 8 read | #9285 |
| 9285/INT-5 | **The CIAC-5 oracle** (D-CR-OR (c)). An in-test check in `test_add_organization.py` imports neither the tool nor the composer module. On the post-apply copy it asserts four things. Every Person, System, Vendor and Portfolio record carries an `owner_org_id` naming an Organization record in the copy. Every shared page the arm planted carries a key. Every project resolves, through a keyed Portfolio or, with no `portfolio_id`, its own key. And the tool's printed unassigned Portfolio and project entries equal the composer's § 8.5 segment lists, read by running the composer as a subprocess and matching the § 8.5 regex, and its unreadable entries equal the § 8.5 owner-key-unreadable list. A Person, System, Vendor or shared page outside a project folder has no § 8.5 counterpart: each one whose key the oracle's own reading finds unreadable must be one of the tool's unreadable entries, `neutral` being readable on a shared page | #9285 (W3) × #9283 (W1) | arms `ac3_stop_clears` and `ac2_incomplete_mapping`; the fourth assertion is `_list_parity()`, which the eight `qf02_*` arms also run | #9285 |

**Renames (old → new).**

| Where the old id appears | Old | New |
|---|---|---|
| #9283 design (7353690751) | INT-1 … INT-8 | 9283/INT-1 … 9283/INT-8 |
| #9285 design (7355212801) | W1-INT-5 … W1-INT-8 | 9283/INT-5 … 9283/INT-8 |
| #9284 design (7353355409) | INT-1 … INT-5 | 9284/INT-1 … 9284/INT-5 |
| #9285 design | W2-INT-1 … W2-INT-5 | 9284/INT-1 … 9284/INT-5 |
| #9285 design | W3-INT-1 … W3-INT-4 | 9285/INT-1 … 9285/INT-4 |
| review 7356353839 (#9374) | "INT-1", "INT-3", "#9284's INT-3", and FM-4's "an INT row … that names both" | 9283/INT-1, 9283/INT-3, 9284/INT-3, **new** 9283/INT-9 |
| review 7356551554 (#9375) | "INT-4", "W3-INT-1" | 9284/INT-4, 9285/INT-1 |
| review 7356367832 (#9376) | "W2-INT-4", "W3-INT-1", "W3-INT-2" | 9284/INT-4, 9285/INT-1, 9285/INT-2 |
| this addendum | (none) | **new** 9284/INT-6 (the `create` row), 9284/INT-7 (harness API), 9285/INT-5 (CIAC-5 oracle) |

**Collisions resolved.** `INT-5` meant the stop clearing (#9283) in one design and the update-path text (#9284) in another; these are now 9283/INT-5 and 9284/INT-5. #9285's restated `W2-INT-2` and `W2-INT-4` ("as amended by F-B (a), see W3-INT-1") are replaced by 9284/INT-2 and 9284/INT-4 as amended above, so 9285/INT-1 no longer carries both. Each assertion now has one row.

## Risk Register

| ID | Risk | Owner | Mitigation | Reversibility |
|---|---|---|---|---|
| R1 | Bundle at 28 effective, above the 25 band (Override G3-15). | operator (recorded) | P0 serial; Stage 9 Deep; a split re-scopes and re-runs Stage 4 | MODERATE |
| R2 | Each card has ≥ 5 Affected Files (Override G3-12 P3). | operator (recorded) | Each card is one capability's delivery limbs | CHEAP |
| R3 | **No L headroom.** #9283 and #9285 read 15 surfaces, the ceiling. Named **16th-surface triggers**: see the list below the table. | Stage 5 (recount at design) | A 16th surface is a **Tier 2 [SCOPE CHANGE]** for the hub | MODERATE |
| R4 | The ADR-243 gate binds #9283's Stage-12 merge. | hub | Accepted on `main`; re-read at the Stage-12 gate | CHEAP |
| R5 | ADR-245 reads Proposed and is held while ADR-172 is Proposed. The cards cite its Decision items 3, 4, 5 and 7, so a pre-ratification revision would move them. | hub | Stage 9 re-reads ADR-245's item numbering against every citation | CHEAP |
| R6 | F-01: the Tier-2 reopening of the frozen entity model (six lines) has landing-order contention with #6436 (Person-creator cells), #5847 (§ 6 notes and roster count) and #5850 (per-organization Person records). | W3 spoke / hub | Authorized only by the Stage-9 GO; whichever lands second rebases; notices are on #6436 and #5850 | MODERATE |
| R7 | Open PR #9259 changes `update.sh` broadly (10 hunks) and appends to the allowlist. | Stage 5 / W2–W3 | Re-baseline after it merges; the allowlist is append-pattern | CHEAP |
| R8 | Version-slot contention: 3 minor siblings recompute v6.03. | Stage 12 | The atomic claim takes next-free; the plan stays slug-primary | CHEAP |
| R9 | `claim-version.sh` `lineage()` can read a fresh sibling tag as ORPHAN (#9354). The precondition, a new major with no published Release, is absent today: major 6 has v6.00 and v6.02 published, and every sibling is minor. | Stage 12 | Phase B3 compares the dry-run against `git ls-remote --tags` before the claim | CHEAP |
| R10 | Package sidecar conflict on weekly-status-rollup (#7508, #9295) and project-initiator (#7508, #5850, #9294). | the second merger | Rebuild `.skill` and `.sha256`; Check 7 | CHEAP |
| R11 | The live-data tools misapply a mapping on operator data. | W2 / W3 | Dry-run default, backup, verify, rollback, mutation test (#9284 AC-1..AC-5) | CHEAP per run |
| R12 | #9283 and #9285 both revise one docs section. | W3 | P0 order; CIAC-1 | CHEAP |
| R13 | This release gates six downstream cards in four later milestones, so any slip propagates. | hub | Map rows (CA-2) make the edges visible to sibling planning | CHEAP |
| R14 | The entity-key milestone shares the four frozen files and `project-initiator/SKILL.md`. | hub | Re-baseline whichever lands second | CHEAP |
| R15 | The weekly-status-rollup skill describes the composer in prose and cannot prove byte-identity; only the composer is asserted. | Stage 5 | The card's own risk line, carried | CHEAP |
| R16 | The D-Version floor flips to major if the project-initiator option changes that skill's processing. | hub at Stage 5 | Re-run the D-Version determination; not an operator question | CHEAP |

**R3, the named 16th-surface triggers:**
- **#9283:**
  - a golden-output file for AC-4 (the self-test compares in-test today, with no golden files);
  - an 11th fixture file;
  - a corpus-walker parity arm (`test_corpus_walker_parity.py` names exactly three walkers) if the composer gains a walker.
- **#9285:**
  - a seventh Person-creator site;
  - an exception line in one of the three "never auto-create a Person" restatements;
  - a parity arm, if the add-organization tool carries its own corpus walker rather than delegating to the harness.
- **#9284** sits at 11, so the same parity arm leaves it at L.

**Merge / split recommendation:** keep all three cards, unmerged and unsplit. The operator's Overrides G3-15 and G3-12 P3 stand, and every split leaves a one-card milestone below the floor. #9285 depends on both other cards.

## Cross-Issue Acceptance Criteria

**Cross-Issue Acceptance Criteria**
- [ ] **CIAC-1 (#9283 × #9284 × #9285 on `docs/organizations.md`):** each card's new top-level section lands exactly once in the integrated page. *Method:* `grep -c -E "^## (Which organization a run serves|Changing live data safely|Runbooks)" docs/organizations.md` expect 3. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-2 (#9283 × #9285 on the composer fixtures):** the release adds at most one fixture directory of at most 10 files, and #9285 adds no fixture file. *Method:* `git diff --name-only origin/main...HEAD -- core/deploy/tools/tests/fixtures/` at most 10. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-3 (#9283 × #9285 on the existing composer fixtures):** both cards build their extra cases in-test, so the two existing composer fixtures are unchanged. *Method:* `git diff --name-only origin/main...HEAD -- core/deploy/tools/tests/fixtures/portfolio-composer-single-portfolio core/deploy/tools/tests/fixtures/portfolio-composer-two-portfolio` expect 0. *Graded at Stage 9 QC3.5 on the merged PR.* Control arm: the same scope assertion over the parent fixtures directory returns at least 1 (the new two-organization fixture).
- [ ] **CIAC-4 (#9284 × #9285 on `owner_org_id` writes, CW-7):** every owner key the add-organization run writes is written through the migration harness, and the add-organization tool writes none itself. *Method:* declared, verification deferred to #9284 AC-6 and #9285 AC-2. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-5 (#9283 × #9285 on the un-migrated stop report):** the add-organization card's before and after unassigned Portfolio and project entries are the composer card's § 8.5 report segment, on the composer card's two-organization fixture, and the stop clears after the run. Every other shared record (Person, System, Vendor, shared page) is graded by an in-test oracle in `core/deploy/tools/tests/test_add_organization.py` that imports neither the add-organization tool nor the composer module, never by harness verify. *Method:* declared, verification deferred to `core/deploy/tools/tests/test_add_organization.py` arm `ac3_stop_clears` (it runs the oracle) and `core/deploy/tools/compose-portfolio.py` self-test arm `organization-unassigned`. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-6 (#9284 × #9285 on the tool registration surfaces):** both new tools are registered at all four registration sites. *Method:* `git diff --name-only origin/main...HEAD -- core/config/allowlists/script-execution-allowlist.txt core/deploy/allowlists/selftest-coverage-manifest.txt core/deploy/tools/README.md .github/workflows/release-tooling-smoke.yml` expect 4. *Graded at Stage 9 QC3.5 on the merged PR.* Stage 5 tightens this to one name-presence row per tool once the names are fixed.

Lint record, from `release/tools/verify-release-plan.sh --ciac-lint` on this plan at W3 (D-S6-W2-CIAC5): declared 6, parsed 6, clean 4, declared-deferral 2, flagged 0. The clean entries are numbers 1, 2, 3 and 6; numbers 4 and 5 are declared. At Engineering Commit 0 the lint flagged number 5 `not-runnable:python3`, because its *Method:* carried the addendum § 5 text verbatim, naming two `python3` commands. Its *Method:* now carries the declared form naming the two arms and the file each lives in, and its body is unchanged (§ Deviation Log DEV-6 and DEV-9, both resolved).

## Verification Plan

**AC baseline**, read at `d6194905f` on 2026-12-02T16:12Z (body revisions 15:53:15Z, 15:48:53Z, 15:48:55Z): #9283 = 4 ACs · #9284 = 6 · #9285 = 6. #9285 AC-2 was amended after the baseline (D-CR-C2, read back by the hub); its count is unchanged.

### Per-Issue Verification

`ac_baseline: { #9283: 4, #9284: 6, #9285: 6, read_at: d6194905f }`

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #9283 | AC-1 | `grep -c -F "ADR-245-organization-boundary.md" core/standards/portfolio-writeback-contract.md` at least 1 [READER-GRADED — the § 8 section states as current state that the composer applies the organization tier, cites Decision items 3 and 7 and § 3.0d by path, and names no milestone, release or until-clause; the design's section probe reads `False True True True`] | 1 or more (baseline 0) |
| #9283 | AC-2 | declared, verification deferred to `python3 core/deploy/tools/compose-portfolio.py --self-test`, arm `organization-unassigned` (the selftest-discovery job in `.github/workflows/release-tooling-smoke.yml` runs the same self-test) | rc 0; the OK line contains `organization-unassigned` |
| #9283 | AC-3 | declared, verification deferred to the composer `--self-test` arms `organization-stop`, `organization-zero-shared` and `organization-chain-head` | rc 0; the OK line contains all three |
| #9283 | AC-4 | declared, verification deferred to the composer `--self-test` arm `organization-byte-identity` (the four pinned digests and the differential arms) and the Stage-7 cross-version probe (the tool at `d6194905f` against the branch tool over both existing fixtures, with and without one Organization record) | the OK line contains `organization-byte-identity`; old and new stdout and stderr byte-equal |
| #9284 | AC-1 | declared, verification deferred to `python3 core/deploy/tools/tests/test_migration_harness.py`, arms `ac1_preview_default` and `ac1_gate` | both arms PASS |
| #9284 | AC-2 | declared, verification deferred to the harness suite arm `ac2_copy_atomic_idempotent` and `core/deploy/tools/migration-harness.py --self-test` (atomic fault injection) | PASS; self-test exit 0 |
| #9284 | AC-3 | declared, verification deferred to the harness suite arms `ac3_verify_rollback`, `fb_create_then_key` and `fb_rollback_retires_create` | PASS; control: the edited-file refusal |
| #9284 | AC-4 | declared, verification deferred to the harness suite arm `ac4_held_lock` | PASS; control: lock removed → applies |
| #9284 | AC-5 | declared, verification deferred to the harness suite arms `ac5_mutation` (M1–M4) and `fb_v2_undeclared_create` | PASS ×4 diagnostics; unplanted → 0 |
| #9284 | AC-6 | declared, verification deferred to the Stage 8 read by three limbs, bound on #9367 (7358018909): **CW-7** — every code file mentioning `owner_org_id` classified as reader or writer; **§ 6.20** — the same classification over the seven harness-owned field names (`organization_name`, `relationship`, `end_date`, `owned_paths`, `protection`, `policy`, `lifecycle_state`), scoped to writes whose target is an Organization record, the `lifecycle_state` → `stamp-node-frontmatter.py` hit being the sensitivity arm; **CW-8** — recorded as "reserved: the harness refuses `anchor`; performed by the cross-organization move card" and graded as a carry, not a PASS; **CW-BASE** — every journal event carries `writer: migration harness` | the harness is the only writer of `owner_org_id` and of the § 6.20 harness-owned fields on Organization records, under the CW-BASE automation identity; CW-8 is a carry |
| #9285 | AC-1 | declared, verification deferred to `python3 core/deploy/tools/tests/test_add_organization.py`, arms `ac1_create_order` and `ac1_protection_refused` | both arms PASS |
| #9285 | AC-2 | declared, verification deferred to `python3 core/deploy/tools/tests/test_add_organization.py`, arms `ac2_incomplete_mapping` and `ac2_sponsor_move` | unmapped records reported by path and never guessed; every key through the migration harness; `sponsor` moved to `sponsor_external` on a proposed or active initiative, and a completed or cancelled one reported for the correction protocol, byte-unchanged |
| #9285 | AC-3 | declared, verification deferred to the add-organization suite arms `ac3_stop_clears` (it runs the 9285/INT-5 oracle) and `ac3_superseded_head` | both arms PASS; the before-state exit 2 is the arm's own control |
| #9285 | AC-4 | declared, verification deferred to the add-organization suite arm `ac4_single_org_noop` | PASS; no diff |
| #9285 | AC-5 | declared, verification deferred to the Stage 8 walk of the `docs/organizations.md` Runbooks on a temp copy of the single-portfolio fixture outside the checkout: Add an organization, then Take on a client on its result; the add-organization suite arm `ac5_client_runbook_walk` walks Take on a client's steps 2 to 5 on the same fixture | each step's stated result; after the second, the composer reads `unassigned Portfolio record(s): none` |
| #9285 | AC-6 | `grep -c -F "ADR-245 Decision item 5" core/disciplines/project-entity-model.md` expect 2 [READER-GRADED — the same notes probe reads 1 / 1 / 2 in the entity schema, the lifecycle matrix and the shared-portfolio protocol, and the site probe for the add-organization tool's Person-creator clause reads 2 / 1 / 1 / 2 across the four files; read the six lines and their amendment notes; the CW-9 note cites item 4 and is not counted] | 2 (baseline 0 in all four files) |

The #9283 rows are the design's runnable form, with the self-test rows written in the declared form because the executor does not run `python3`. The #9284 and #9285 rows are the Stage-5 rebinds as the addendum amends them (§ Deviation Log DEV-4). **Amending a criterion obliges updating its bound row in the same change.**

**Integration rows.** The 21 `<issue>/INT-n` rows in § Integration Register are graded at Stage 8 with the Stage-8 per-criterion verdict enum, each on the card its "Graded on" cell names.

**Release-wide checks:**
- `bash core/deploy/deploy.sh --check`: grades Check 7 package freshness for `weekly-status-rollup`.
- `python3 core/deploy/tools/compose-portfolio.py --self-test`, `python3 core/deploy/tools/tests/test_corpus_walker_parity.py`, and each new tool's `--self-test` and test suite (run by `.github/workflows/release-tooling-smoke.yml`).
- The CIACs above.

## Delivery Strategy · Rollback Strategy

- **Delivery:** single branch, one PR, serial waves (§ Implementation Sequence). Each wave commits and pushes each coherent slice. Per-issue closure actions are recorded at Stage 13 as "mark #9283, #9284 and #9285 as closed".
- **The release:** revert the single merge commit.
  - The two tools and their tests are new files, so the revert removes them. The doc sections and the six amendment notes are additive, so they revert cleanly.
  - The packages regenerate from the reverted sources.
  - A claimed version tag is **retained and recorded, never deleted**.
  - **MODERATE / HIGH**, because the Tier-2 reopening of the frozen model is undone by the revert plus a superseding record, not silently.
- **Live data:** the release writes no operator data. Only an operator-run tool does, and each run is dry-run by default with a backup, verify and rollback (#9284 AC-1..AC-3): **CHEAP** per run.

## Quota Budget

- **Verdict:** PASS (per `quota-budget-protocol.md` Checkpoint A)
- **Parallel-eligible spokes per parallel stage (from A2 Stage Applicability Matrix):** Stage 5: 3 · Stage 7: 3 · Stage 8: 3
- **Per-spoke cost estimate:** `size:L` → moderate–high ordinal band (source: heuristic, § 5; no per-bucket telemetry cutover)
- **Assumed/stated remaining usage-window envelope:** the operator stated none at hub start → conservative default, a full single window
- **Estimated cumulative draw % (worst parallel batch):** about 15–25% [INFERRED: 3 L spokes at the heuristic's moderate–high band]
- **Routing:** PASS: proceed
- **Note:** Checkpoint B re-validates at every launch, on both axes (the usage window and the host-API pools, DEFER-dominant), and that check is binding. Stage 6 is serial under P0, so it adds no parallel batch. The bands are `[CALIBRATE-AFTER-3]` MEDIUM.

## Release Class declaration

**novel** — trigger (a) fires: two new tool files and a first-of-kind live-data migration seam; trigger (b) fires: open Stage-5 D-class choices (the Person-creator mechanism, the update-path offer, a composer flag), all resolved at Stage 5. The `cross-cutting` triggers read 0 / 0 / 2 of 3 (no `pipeline/stage-*.md` file, none of the six rule-defining surfaces, two in-bundle edges). Posture: engagement density Standard · Stage 9 review Deep · Stage 5 activation ALL · outcome window 30-day. Proposed equals declared (D-ReleaseClass).

## Operator Decisions — rendered

| ID | When | Decision | Reversibility |
|---|---|---|---|
| G3-15 Override | readiness (Mode R) | the milestone kept whole above the size band (24 raw / 28 effective, re-confirmed by the Stage-4 search recount) | MODERATE |
| G3-12 P3 Override | readiness (Mode R) | #9284 and #9285 each kept as one card with five or more Affected Files; #9283 kept as one card (each card is one capability's delivery limbs) | CHEAP |
| D-1R3 | readiness run 3 | the fixture layouts pinned: one new two-organization fixture directory of at most ten files; #9285 adds no fixture file | CHEAP |
| D-2 | readiness | the operator confirmed the need is observed in their own deployment (PV-D, corpus-only evidence); not re-opened at Stage 4 | CHEAP |
| Plan approval | plan gate | the Stage-4 plan with all three cards carried, under the kickoff's standing authorization ("Stop for me only at Stage 9 GO and Stage 12 Execute; drive everything else to done") | MODERATE |
| D-S5-9285-FB | Stage 5, 2026-12-02 (Wednesday) | "Creates on the harness plan (Recommended)": #9284's Stage 6 adds declared creates to the harness `Plan`, giving one gate, one journal and one rollback | CHEAP |
| D-S5-9285-FA | Stage 5, 2026-12-02 (Wednesday) | "Harness write class (Recommended)": an `initiative-sponsor` write class on #9284's harness, plus register row CW-9 | CHEAP |
| Collective Review scope-lock | Stage 5, under the kickoff authorization | the scope locked with the three cards as planned and the D-CR decisions below; no membership change, no size-class change | CHEAP |

**Hub determinations.**

| ID | Determination |
|---|---|
| D-ADR-243 | ADR-243 Accepted binds #9283's Stage-12 merge only, not its build; re-read at the Stage-12 gate |
| D-Version | bump-class minor, provisional `v6.03`; a recorded determination, re-verified at Commit 0 and decided at the Stage-12 claim |
| D-C | single-branch topology; concurrency posture P0 |
| D-ReleaseClass | `novel` (proposed = declared) |
| D-S5-9284-R2 | #9284 AC-6 graded by reading (a): "only writer" for CW-8 and § 6.20 is met structurally |
| D-S5-9284-R3 | the #9284 write set: `update.sh` and `update.ps1` dropped (D-8); `core/standards/instance-data-placement-standard.md` added for row S-48; 10 surfaces, still L |
| D-S5-9283-F1 | CIAC-5 [ADJUST] accepted for the plan file — **its oracle is superseded by D-CR-OR** |
| D-S5-9283-F2 | the D-Stop residual over Portfolio records only — **superseded by D-CR-C1** |
| D-S5-9283-F3 | the Stage-5 run-directory lapse; #9358's output confirmed intact. Recorded facts: #9283 adds no composer flag and writes no README row; #9283 is at 14 of 15 surfaces; D-Version minor stands |
| AI-004 (R16) | resolved NO: the tool is declared a Person creator at the six lines; the project-initiator skill's processing is unchanged; the bump stays minor. #9285's editability refreshed to unconstrained |
| D-CR-C1 | #9283's un-migrated stop counts every shared record — Person, System, Vendor, Portfolio and non-entity shared pages — through the walk the composer already does. Supersedes D-S5-9283-F2 |
| D-CR-C2 | #9285 AC-2's sponsor clause narrows to open initiatives: "… on a proposed or active initiative; a completed or cancelled one is reported for the correction protocol"; the bound verification row is updated in the same change |
| D-CR-C3 | #9284's `org-field` class stays as designed; admission additionally refuses a `protection` write that leaves an employer or client organization with no entry (V-ORG-08). State-aware admission becomes a residual with a forward note for the close-archive-reopen card |
| D-CR-OR | the #9376 review's PR-1 and CD-1 adopted: "unassigned" is defined by § 3.0d through the composer's own resolution, and #9285 AC-3 is graded by an in-test oracle that does not import the tool. Supersedes D-S5-9283-F1's oracle |
| D-CR-T1 | the Tier 1 fixes, applied through the reconciliation addendum: one `create` row in the harness authority table; #9284 FM-1, FM-3..FM-6, FM-7 parts (1)–(2), CD-2, CD-3, PR-1, PR-2; #9283 FM-1..FM-5 (FM-5 option (a)); #9285 PR-2, FM-3, FM-4 |
| D-CR-FM2 | the #9376 review's FM-2 dropped, with its optional `--allow-unassigned` flag |
| D-CR-CW9 | register row CW-9 (`initiative-sponsor`) lands in the lifecycle matrix § 3.3 as part of #9285's design Change 11, not in `core/disciplines/concurrency-safeguards.md` |

**Stage-4 Card Adjustments** (Tier 1 [ADJUST], routed to the hub): CA-1 to CA-3 on the milestone's Parallelization Map; CA-4 on #9285 AC-6's citation.

## Stage 9 briefing lines (the addendum's § 8)

- **Stop reachability (D-CR-C1).**
  - **The rule.** Contract § 8.4 now tests the stop over every shared record: Portfolio records, plus Person, System and Vendor records and non-entity shared pages, found by the composer's existing walk.
  - **After the tool runs.** An add-organization apply always keys the operator's own Person through the harness (W3 D-6 step 4), so the stop cannot fire afterwards.
  - **When it fires.** It catches a second Organization record created by hand before any key exists, and its message names the add-organization tool.
  - **Records left unkeyed.** After a tool run, an unkeyed record is unassigned. A Portfolio or project is excluded and reported in the § 8.5 segment. Any record shows in the tool's own list, and the run exits 1 after a verified apply. No partial-apply refusal exists (D-CR-FM2).
- **Closed initiatives (D-CR-C2).**
  - **The rule.** AC-2 now reads "… on a proposed or active initiative; a completed or cancelled one is reported for the correction protocol".
  - **Enforcement.** The harness's `initiative-sponsor` row refuses a completed or cancelled initiative, the tool reports it, and the runbook names the operator-gated correction protocol.
  - **What is left.** Such an initiative remains an N2 crossing, malformed under BLOCK-WRITE (schema § 4.1), until the operator corrects it.
- **State-blind `org-field` (D-CR-C3).**
  - **Admitted.** The seven § 6.20 harness-owned fields in every `lifecycle_state`.
  - **Refused.** The three creator-locked fields, and a `protection` write that leaves an employer or client organization with no entry (V-ORG-08).
  - **Why this is safe now.** No producer in this milestone writes `org-field`.
  - **Who adds the rule.** The close-archive-reopen card adds the per-state transition rule together with its producer, and a forward note goes on that card.

## Deviation Log

| ID | Stage | Deviation | Authority |
|---|---|---|---|
| DEV-1 | 6 (Commit 0) | Engineering Commit 0 is written by the W1 Engineering spoke, not the hub. The #9360 sub-task body says the hub writes it; the hub's Stage-6 brief for W1 assigns it to this spoke, which is the first writer on the branch | the hub's Stage-6 W1 brief |
| DEV-2 | 5 | The three Stage-5 design sub-tasks (#9357–#9359) were closed before Phase A6.5 ran; Phase A6.5 then ran on its own sub-tasks (#9374–#9376). The design comments are unchanged, and Stage 6 builds from the designs as the addendum amends them | the Collective Review Decision Recorded (7356881178), process note |
| DEV-3 | 6 (Commit 0) | The File Change Matrix is the Stage-5 refined set, not the Stage-4 projection: every placeholder add path carries its real name; #9283's conditional README row resolved to no edit (D-S5-9283-F3); `update.sh` and `update.ps1` dropped from #9284 and #9285 (D-8, D-S5-9284-R3); row S-48 added to #9284 and promoted from conditional because its condition fired (D-S5-9284-R3); #9285's project-initiator row and package dropped (AI-004 NO); CW-9 placed in the lifecycle matrix § 3.3 (D-CR-CW9) | the three Stage-5 designs; the Stage-5 and Collective Review decision records; the addendum § 6 |
| DEV-4 | 6 (Commit 0) | The Verification Plan rows are re-bound at Commit 0 to the criteria as amended after Stage 4: #9283 AC-1..AC-4 to the design's runnable form; #9284 AC-1..AC-5 to the design's arms plus the addendum's A8 arms, and AC-6 to the three-limb row bound on #9367; #9285 AC-1..AC-6 to the design's arms, with AC-2 per the addendum § 5 (D-CR-C2). CIAC-5's body is the addendum § 5 text (D-CR-OR). AC-Binding requires the bound row to move with its criterion | the three Stage-5 designs; the addendum §§ 5 and 7 (A8) |
| DEV-5 | 6 (C2) | The release PR's Issue References block reads `closes #9283, closes #9284, closes #9285` on one line, per the hub's Stage-6 brief; the #9360 sub-task body says one per line. Either form carries one closing keyword per issue inside the block only | the hub's Stage-6 W1 brief |
| DEV-6 | 6 (A1) | The CIAC authoring lint flags CIAC-5 `not-runnable:python3`: the addendum § 5 body, transcribed verbatim, names `python3` methods. No Gate-1 operator decision covers it, so Phase A1 reads **CAVEATS** (not HOLD) and the text is kept as the Collective Review reconciled it. The lint remedy — the declared form, `declared, verification deferred to` the same two suite arms — is routed to the hub as a Tier 1 [ADJUST] candidate. **Resolved at W3 (D-S6-W2-CIAC5):** CIAC-5's *Method:* now reads the declared form naming `core/deploy/tools/tests/test_add_organization.py` arm `ac3_stop_clears` and `core/deploy/tools/compose-portfolio.py` self-test arm `organization-unassigned`; the lint reads it DECLARED, flagged 0 | `stage-06-engineering.md` A1 (a flagged CIAC is a CAVEATS input); the hub's Stage-6 W3 brief (D-S6-W2-CIAC5) |
| DEV-7 | 6 (W1) | The two-organization fixture's `proj-b` rollup carries `last_published: 2026-07-15`, not the older date its source rollup in the two-portfolio fixture carries, per the design's fixture bullet ("last_published 2026-07-15 on both rollups"). The source rollup's prose calls it the aged one; that sentence is fitted to say both rollups read 0 business days old at the self-test anchor. No assertion reads the sentence | the #9283 design, fixture bullet |
| DEV-8 | 6 (W1) | The `organization-key-dispositions` arm's combination case uses an **archived** Portfolio record carrying `owner_org_id: org-a # x`, where the addendum (FM-2) says a closed one. The Portfolio lifecycle is `active` / `archived` only (V-PORT-04; the composer's `PORTFOLIO_STATES`), so a closed Portfolio record is a § 7.1 configuration error and would exit 2 before the organization tier runs. The case still asserts what FM-2 binds: a carried, unreadable key on a non-active Portfolio record excludes the project as owner key unreadable even though the project carries its own readable key | the addendum FM-2; contract § 7.1 |
| DEV-9 | 6 (W2) | D-S6-W1-CIAC5 is not applied. Its declared form for CIAC-5's *Method:* (`declared, verification deferred to` the add-organization test's arm and the composer self-test's arm) still reads FLAG, now `declared-without-evidence`: the lint admits a deferral as evidenced only when it names a repository path, a `V<n>-<X><n>` arm label, or a per-issue criterion for each spanned issue. Per the brief's stop clause the limb stops: CIAC-5 keeps its committed text, the lint record below the CIAC list stands, and DEV-6 stays open. A form naming the two files' paths grades DECLARED on a scratch copy (§ Verification Evidence, W2); it is routed to the hub, not applied. **Resolved at W3 (D-S6-W2-CIAC5):** the hub adopted the path-naming form, W3 applied it, and the lint reads CIAC-5 DECLARED (clean 4, declared-deferral 2, flagged 0) | the hub's Stage-6 W2 brief (the D-S6-W1-CIAC5 stop clause); the hub's Stage-6 W3 brief (D-S6-W2-CIAC5) |
| DEV-10 | 6 (W3) | D-S6-W2-FM is applied, and its cascade is wider than the decision names. The `_frontmatter.py` module states its consumer count, eight, at five sites in its docstring and self-test; each now reads ten, and the consumer list adds `add-organization.py` and `migration-harness.py`. The tools README row for `_frontmatter.py` states the same count, so it moves to ten in the same commit. Two lines in a v4.65 release plan state the old count; they are a terminal release record and are kept as written | the hub's Stage-6 W3 brief (D-S6-W2-FM); the rename-reference-cascade rule (a count is a reference) |
| DEV-11 | 6 (W3) | The add-organization tool's and suite's rows in `core/config/allowlists/script-execution-allowlist.txt` sit in the file's sorted order, not directly after W2's harness rows as the #9285 design's Change 4 says. Each path keeps its four forms in the same layout, and the header's group count moves from ten to twelve with a sentence naming both. No check reads the row order; the file's groups are sorted | the allowlist's sort convention |
| DEV-12 | 6 (W3) | The tool-and-registration slice and the suite slice were pushed together, not each on its own. The registration slice adds the workflow step that runs the suite, so a push of that slice alone would have run a CI step whose file did not exist yet | the build list's slice order; the workflow step's dependency on the suite file |
| DEV-13 | 7 (DT-Eng pass 1) | The `dt-eng-pass-1` Engineering pass applies the hub's Decision Recorded for Stage 7 Dev Testing pass 1. Groups A to E land as five commits (`6d2a406e0`, `8965bd2b3`, `b797e06f9`, `6f99fa5b2`, `f23f7eea9`), and this plan update follows them. Where the build differs from the decision's literal text: (1) the harness's RUN block rewrites steps 1 and 2, not step 2 alone: the code recomputes the plan before it takes the lock, so step 1 now names the recompute, and step 2 the lock and the re-hash under it; (2) the `_frontmatter.py` F-02 text is whitespace-equal to the routed text, not byte-equal: one stray mid-sentence line break is reflowed, and no word changes; (3) the D cascade covers two further `compose-portfolio.py` sites that state the walker count across a line break, which a line grep cannot see; (4) the harness also handles an OS error while taking the lock (on apply and on rollback), and one before the write-ahead intent (on apply), each with a root-relative message and exit 1. The new arms hold the post-intent apply path and the rollback loop; the lock-taking and pre-intent branches have no arm; (5) the `ac_baseline` line sits directly under the Per-Issue Verification heading, as the decision places it; the release-plan template places it after the table. `check-ac-binding.py --fetch` reads the baseline where it sits, for all three issues; (6) `core/deploy/tools/_frontmatter.py` is outside the File Change Matrix. It is edited as W3 edited it under D-S6-W2-FM, at the hub's direction; (7) #9285's W3 change units are seven, not nine. The nine commits of W3's table map onto logical units as W1's and W2's did: the three plan commits form one plan-update unit, the two suite commits one unit, and a C4 verification unit closes the set | the hub's Decision Recorded (comment 7367472748 on #9363); the `dt-eng-pass-1` brief |
| DEV-14 | 7 (DT-Eng pass 2) | The `dt-eng-pass-2` Engineering pass applies the hub's Decision Recorded for Stage 7 Dev Testing pass 2. Groups G and H land as two commits (`8b901ec19`, `943ba7818`), and this plan update, group I, follows them. N-04 is accepted as a Note: `_View.data()` and the preview's classification path are unchanged. Where the build differs from the decision's literal text: (1) the harness handles a refused read once, in `main()`'s `--verify` and `--rollback` branch, not at each read site. One handler covers the planned records, the copies and the journal, and the add-organization tool's pass-through. `_sha_file` is not widened, so an unreadable record is never classified as absent; (2) `core/deploy/tools/add-organization.py` is unchanged: its `--verify` and `--rollback` pass straight through to the harness's `main()`, so group G's handler covers them, which is the decision's own condition for no tool change; (3) the docstring's pre-intent clause carries a parenthetical naming the case the N-03 message names, so the two state the same recovery: if the intent line was written before the stop, the next apply reports the run as interrupted and `--rollback` clears it; (4) the read-error message names the command, the run and the record, and asks for the same command again once the cause is corrected. It does not say that nothing changed or that no lock is held: the docstring states both for a read refused before the lock is taken, and the message the handler prints stays true if a rollback's own lock release fails | the hub's Decision Recorded (comment 7370174045 on #9363); the `dt-eng-pass-2` brief |
| DEV-15 | 8 (QA return; DT-Eng pass 3) | The `dt-eng-pass-3` Engineering pass, one iteration past the Dev Testing loop's threshold of 3 by the operator's authorization at the iteration-limit stop ("Fix all three"). It fixes QF-01 and QF-02 on #9285 by Dev Testing Pass 4's fix list, items 1 to 3, with N-02 riding QF-01's doc edit, and QA-02 on #9284. Groups G and H land as two commits (`84dea2523`, `c16d2b5bd`), and this plan update, group P, follows them. Where the build differs from the fix list's or the decision's literal text: (1) Take on a client step 3 states a project's portfolio as the tool reads it, its `portfolio_id`, or, when it names none, the only active portfolio when there is exactly one, and not the fix list's parenthetical "it carries no `portfolio_id`" alone. On the page's own fixture `proj-gamma` carries no `portfolio_id`, and a key for it beside its keyed Portfolio exits 2 (V-PRJ-12), so the parenthetical would repeat QF-01's defect class; (2) `rollback()`'s check under the lock refuses with exit 3 both for a digest that moved and for a file that now reads as a foreign edit, and names the files that moved; the check before the lock keeps its exit 1 for a foreign edit; (3) `_perform_rollback()` is shared with `apply()`'s verify-failure path, so its per-file re-read applies there too. A file that moves between that path's own classification and its write, under apply's lock, stops the automatic rollback and surfaces as an interrupted run (exit 1), as a write the OS refuses there does today; (4) the harness self-test stays at 20 arms: one suite arm holds QA-02, as the decision names; (5) `ac5_client_runbook_walk` limb (c) also asserts the new "cannot be read … none" line, so at `f1fecf5fe` that limb fails on the absent line, and limbs (a) and (d) on the header and the post-apply line; limb (b), the V-PRJ-12 refusal, passes there, as Pass 4 states; (6) Pass 4's F-10 follow-up, list V-OWN-03 failures in the preview, is delivered by QF-02's own-line report, for the hub to record at Stage 9; the schema § 3.0d repair-route finding is not a #9285 change and is untouched | the operator's decision, the hub's Decision Recorded (comment 7380509535 on #9366); Dev Testing Pass 4 (comment 7381963239 on #9365); #9284's Stage 8 QA-02 (comment 7376947486 on #9367); the `dt-eng-pass-3` brief |
| DEV-16 | 7 (DT-Eng pass 4) | The `dt-eng-pass-4` Engineering pass, past the Dev Testing loop's threshold by the operator's authorization, for exactly the four fix-now items Dev Testing Pass 5 recommended after grading #9285 and #9284 PASS: F-12 and F-13 on #9285, N-09 and N-10 on #9284. Groups G and H land as two commits (`e7885e746`, `149a7a5c6`), and this plan update, group P, follows them. F-12's sentence and N-10's clause land verbatim. Where the build differs from the fix list's literal text: (1) `qf02_shared_page_key_unresolved` asserts two things beyond the page's own line, exit 1 and list parity: the post-apply "1 owner key(s) cannot be read" line, and a sensitivity limb, in which list parity over the same report with the page's line taken out must name the page. The tools at `f1fecf5fe` report no unreadable key at all, so the arm's own assertions fail there whether or not `want` changed; the sensitivity limb is what shows the `want` change itself bites. With `want` put back to its earlier form at the head's tools, that limb alone fails; (2) at `f1fecf5fe` the new suite reads 12 of 21, not 20 of 21: the eight other failing arms are the `dt-eng-pass-3` arms, which fail there by design (the `dt-eng-pass-3` block), and every arm's verdict equals the committed suite's, with only the new arm added; (3) N-09's limb (d) needs a created record that the rollback only sets aside to be edited after the rollback's first restore. The suite's create-and-key plan helper gains a `person_first` option, which orders the creates as the add-organization tool does, the Person first, and the limb checks in its preview that the Organization record is set aside only. The control limb (c) also runs that shape with nothing injected; (4) the harness suite stays at 17 arms and its self-test at 20: N-09 is a limb of `qa02_rollback_rechecks_under_lock`, and no arm reads the module docstring; (5) `core/deploy/tools/README.md` is unchanged: it states no arm count for either suite; (6) the count cascade also brings 9285/INT-2 and 9285/INT-5 current: INT-2 names the new arm, and INT-5 states the shared-page clause of the fourth assertion and counts eight `qf02_*` arms | the operator's decision, the hub's Decision Recorded (comment 7388243785 on #9365); Dev Testing Pass 5 (comment 7384621261 on #9365 and comment 7384630707 on #9364); the `dt-eng-pass-4` brief |

## Verification Evidence

### Commit 0

- **Version half:** PROCEED — `v6.03` free on the tag arm and equal to the recomputed next-free (§ Commit-0 Version Re-Verify Record).
- **Manifest half:** `claim-version.sh --verify-stamp organization-data-adopts-safely` ran after this file was written and before its commit; its verdict line is recorded in the Engineering Commit 0 message.
- **Baseline:** `d6194905f..origin/main` empty at Commit 0; branch cut at `d6194905f`.

### W1 — #9283

**Commits (each signed, each pushed on its own):** `b0cf8d138` the two-organization fixture (10 files) · `6272633a6` the composer's organization tier and its eight self-test arms · `c93f54870` contract § 8 · `c0f89c59b` `docs/organizations.md` · `0876a9d82` `weekly-status-rollup` SKILL.md and its package, in a sanctioned `pmo-skill-editor` Mode A session (`Skill-Editor-Audit-Trail:` trailer present; Gate 2 did not block; no sentinel created). Surface count 14: the contract, the composer, 10 fixture files, `docs/organizations.md` and the SKILL.md, plus the rebuilt package and its sidecar.

| Criterion | Probe | Observed | Verdict |
|---|---|---|---|
| AC-1 | `grep -c -F "ADR-245-organization-boundary.md"` on the contract; the § 8 slice probe | `1` (baseline 0); `False True True True` (control: a temporal string trips the same regex) | PASS limb 1 and the slice probe; the reader-graded limb stays with its reader |
| AC-2, AC-3, AC-4 | `python3 core/deploy/tools/compose-portfolio.py --self-test` | rc 0; the OK line names `organization-records`, `organization-byte-identity`, `organization-unassigned`, `organization-stop`, `organization-zero-shared`, `organization-chain-head`, `organization-key-dispositions`, `organization-report-line` | PASS |
| AC-4 pins | the four baseline digests re-measured (single-portfolio `port-alpha`; two-portfolio `port-alpha` and `port-beta`; base fixture unscoped) | each equals its pin | PASS |
| Arm sensitivity | eight mutants of the composer, each run in a scratch mirror against the self-test | 8 of 8 RED, each in its named arm (stop disabled; own key over a carried key; one-candidate notices dropped; unscoped segment suppressed; `relationships` carrier ignored; installer README counted; exclusions not masked; tier read at one organization) | PASS |
| Walker parity | `python3 core/deploy/tools/tests/test_corpus_walker_parity.py` | OK, file untouched | PASS |
| CIAC-2 | fixture paths in the release diff | 10 (≤ 10) | PASS |
| CIAC-3 | the existing fixtures in the release diff | 0 | PASS |
| Check 7 | `bash core/deploy/deploy.sh --check-package-freshness` | 55 rostered packages content-fresh; the rollup sidecar changed (`814f36b…` to `5906c4c…`) | PASS |
| Doc links | `check-doc-links.py --require-targets` over the contract, the docs page and the SKILL.md; `check-release-links.py` anchors and images over the contract and the docs page | 0 findings; 0 broken, 0 anchor warnings (control: a planted broken link reads 1 finding). Same-page anchors are skipped by both checkers, so the docs page's new anchor was checked against its heading slugs directly | PASS |
| String parity | the composer's report segment and stop message against contract § 8.4 and § 8.5 | equal | PASS |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD` | CLEAN over every commit on the branch | PASS |

**Release-plan verifier.** `verify-release-plan.sh --format=json` exits 3 at W1. Every FAIL belongs to the W2 and W3 surfaces, which are not built yet: FCM-12..15 (the migration harness, the add-organization tool and their tests), #9285 AC-6, CIAC-1 (two of the three `docs/organizations.md` headings come from W2 and W3) and CIAC-6. Every #9283 row is PASS, declared-deferred to the self-test arms above, or the AC-1 reader limb. FCM-1..11 deliver the W1 additions, FCM-COVERAGE interprets 47 of 47 declared rows, and CIAC-5 reads UNRUNNABLE as DEV-6 records.

### W2 — #9284

**Commits (each signed, each pushed on its own):** `dc1eda010` the migration harness and its self-test · `630a08b66` the CLI suite (13 arms) and the self-test's two-organization fixture limb for `chain_head` · `14733c024` the registration rows (the `closeout-smoke` step, the allowlist rows, the manifest line, the README row) · `5dcad9fcc` the operator docs (`docs/organizations.md`, `docs/UPDATE.md` § 3.7), the concurrency-safeguards scope line and register row S-48. Surface count 10, as the design's write set states.

| Criterion | Probe | Observed | Verdict |
|---|---|---|---|
| AC-1 | `python3 core/deploy/tools/tests/test_migration_harness.py`, arms `ac1_preview_default`, `ac1_gate` | both PASS; the preview leaves the tree hash, copies, journal and lock untouched; no `--plan` and a stale digest each exit 3 and write nothing (control: the fresh digest applies) | PASS |
| AC-2 | arm `ac2_copy_atomic_idempotent`; the self-test's `atomic-fault-before-replace` | PASS (copy equals the pre-bytes, inode replaced, mode 0640 and CRLF kept, a second run plans nothing); self-test exit 0 | PASS |
| AC-3 | arms `ac3_verify_rollback`, `fb_create_then_key`, `fb_rollback_retires_create` | PASS; rollback restores the pre-sha and sets creates aside with their created bytes (control: an edited file makes rollback exit 1 and restore nothing) | PASS |
| AC-4 | arm `ac4_held_lock` | PASS; exit 3 naming the lock and its remedy, tree unchanged (control: lock removed, the run applies and releases it) | PASS |
| AC-5 | arms `ac5_mutation` (M1–M4), `fb_v2_undeclared_create` | four diagnostics (V1, V1, V2, V3) and the stray create named (control: unplanted verify exits 0) | PASS |
| AC-6 | the Stage 8 three-limb read | not graded at Stage 6 | DEFERRED |
| Harness self-test | `python3 core/deploy/tools/migration-harness.py --self-test` | 20 of 20 arms; `chain-head` now also agrees with the composer on every Organization of the two-organization fixture | PASS |
| Self-test sensitivity | 10 mutants of the harness, each run in a scratch mirror | 10 of 10 RED, each in its named arm | PASS |
| Suite sensitivity | 9 mutants of the harness under the suite, plus an unmutated control | 9 of 9 RED, each in its named arm (digest gate off; lock not exclusive; mode not kept; idempotence off; V2 off; rollback foreign check off; member clear off; sponsor state check off; set-aside off); control green | PASS |
| Registration | `check-selftest-coverage.py --reconcile`; `--emit-manifest`; `check-tool-exec-mode.py` | CLEAN (Arm E 56 of 56; Arm D lists one pre-existing unwired suite, not this one); a one-line manifest diff adding the harness; 0 findings (control: 122 files at 100755) | PASS |
| Workflow | `check-workflow-concurrency.py`; a YAML parse of the job | CLEAN; the new step is `closeout-smoke`'s last | PASS |
| CIAC-6 | the verifier's scope count | 4 (== 4) | PASS |
| Doc links | `check-doc-links.py --require-targets` over Check 14's scope; `check-release-links.py` anchors and images on the five changed pages | 0 findings; 0 broken (control: a scratch mirror with the targets absent reads 20 broken across 3 files) | PASS |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD` | CLEAN over every commit on the branch | PASS |

**Release-plan verifier.** `verify-release-plan.sh --format=json` exits 3 at W2. Every FAIL belongs to W3's surfaces: FCM-14 and FCM-15 (the add-organization tool and its test), #9285 AC-6, and CIAC-1, which now counts 2 of 3 headings (W3 adds the third). FCM-12 and FCM-13 deliver the W2 additions, FCM-COVERAGE interprets 47 of 47 declared rows, CIAC-6 now passes, and every #9284 row is declared-deferred to the arms above or, for AC-6, to Stage 8.

**CIAC lint (D-S6-W1-CIAC5).** `verify-release-plan.sh --ciac-lint` with the decision's form in place reads CIAC-5 FLAG `declared-without-evidence` (clean 4, declared-deferral 1, flagged 1), so the limb stopped (DEV-9). On scratch copies of this plan, the same form reproduces the flag, and a form naming `core/deploy/tools/tests/test_add_organization.py` and `core/deploy/tools/compose-portfolio.py` as the two arms' files reads DECLARED (clean 4, declared-deferral 2, flagged 0), with or without backticks.

### W3 — #9285

**Commits (each signed):** `1b1e29da6` the add-organization tool and its registration rows (the `closeout-smoke` step, the allowlist rows, the manifest line, the README row) · `07ba1b105` the suite, ten arms, pushed together with the previous commit (DEV-12) · `475c77280` the entity model and the entity schema reopened for the operator's Person (Changes 9 and 10) · `710b67395` the lifecycle matrix and the shared-portfolio protocol reopened, with register row CW-9 (Changes 11 and 12) · `fe5dee794` the Runbooks and the boundary sentence in `docs/organizations.md`, the `docs/UPDATE.md` § 3.7 pointer, the D-S6-W2-A5 phrase, and the `_frontmatter.py` consumer count (D-S6-W2-FM, DEV-10) · `3e0e05c8e` three suite arms brought to this plan's amended rows (`ac3_stop_clears` on the full plant set and mapping; the cancelled-initiative control; the two created folders) · then this plan update. Surface count 12, as the design's write set states, plus `_frontmatter.py` under D-S6-W2-FM.

| Criterion | Probe | Observed | Verdict |
|---|---|---|---|
| AC-1 | `python3 core/deploy/tools/tests/test_add_organization.py`, arms `ac1_create_order`, `ac1_protection_refused` | both PASS; the journal reads the two folders, the Person, the Organization, then the Person's key, every event naming the harness as writer; the protection entries equal the spec; a client with no entry exits 2 (V-ORG-08) and writes nothing (control: one entry applies) | PASS |
| AC-2 | arms `ac2_incomplete_mapping`, `ac2_sponsor_move` | both PASS; an unmapped System is listed by path and never keyed, and preview and apply exit 1; every key is a harness `changed` event; the open initiative's sponsor moves to `sponsor_external` from the spec's text; the completed and the cancelled initiative are each reported for the correction protocol and byte-unchanged through the run and the rollback (control: the full mapping lists nothing and the oracle passes) | PASS |
| AC-3 | arms `ac3_stop_clears`, `ac3_superseded_head` | both PASS; before the run the composer exits 2 serving `port-a` and `port-b` (the arm's control); after the full mapping both exit 0 with empty § 8.5 lists, and the oracle, which imports neither the tool nor the composer, reports nothing; a superseded organization counts once, at its chain head | PASS |
| AC-4 | arm `ac4_single_org_noop` | PASS; the six fixture files and the composer's output are byte-unchanged; the only new files are the Organization, the Person and the harness's copies and journal; `_pmo/` and `_pmo/people/` were absent before and are the run's only two `dir-created` events; a re-run plans nothing; an existing Person gains only its key line | PASS |
| AC-5 | the Stage 8 Runbook walk | not graded at Stage 6 | DEFERRED |
| AC-6 | `ADR-245 Decision item 5` in the entity model, the schema, the matrix and the protocol | 2 / 1 / 1 / 2 (baseline 0 / 0 / 0 / 0 at `origin/main`); CW-9 is one row in matrix § 3.3 | PASS limb 1; the reader limb stays with its reader |
| Integration | arms `int_rollback_retires_creates`, `int_no_direct_key_write`, `int_root_refused` | all PASS | PASS |
| Tool self-test | `python3 core/deploy/tools/add-organization.py --self-test` | 7 of 7 arms | PASS |
| Suite sensitivity | 4 mutants of the tool, each run in a scratch mirror under the suite | 4 of 4 RED, each in its named arm (project list dropped and System guessed in `ac2_incomplete_mapping`; sponsor read from the record in `ac2_sponsor_move`; protection dropped in `ac1_create_order`) | PASS |
| Other self-tests | the harness, the composer and `_frontmatter.py` | 20 of 20; OK naming all eight organization arms; OK | PASS |
| Workflow | the new step's command, `python3 core/deploy/tools/tests/test_add_organization.py` | 10 of 10 arms | PASS |
| Registration | `check-selftest-coverage.py --reconcile`; `check-tool-exec-mode.py` | CLEAN (Arm E 57 of 57; Arm D lists one pre-existing unwired suite, not this one); 0 findings (control: 124 files at 100755) | PASS |
| CIAC-1 | the three headings in `docs/organizations.md` | 3 (control: 7 level-2 headings) | PASS |
| CIAC-5 | `verify-release-plan.sh --ciac-lint` | DECLARED; declared 6, clean 4, declared-deferral 2, flagged 0 | PASS (lint) |
| Doc links | `check-doc-links.py --require-targets` over Check 14's scope; `check-release-links.py` anchors and images on the eight changed pages | 0 findings (its self-test: 12 fixtures); 0 broken (control: a scratch mirror with the targets absent and one planted link reads 18 broken across 2 files) | PASS |
| Count cascade | the frontmatter module's consumer count over the tracked tree | pre 8 / post 0 live sites; the two v4.65 lines kept (DEV-10); control, the word "ten": 5 in the module (one at each changed site), 1 in the README row | PASS |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD` | CLEAN over every commit on the branch | PASS |

**Release-plan verifier.** `verify-release-plan.sh --format=json` exits 0 at W3: 23 PASS; 17 SKIP, which are 16 declared deferrals plus PROV-DELTA (no Stage-4 comment was supplied for its comparison, and the verifier does not count it as a pass); and 2 UNRUNNABLE, which are the reader limbs of #9283 AC-1 and #9285 AC-6, whose grep limbs pass. FCM-1..15 deliver every declared addition, FCM-COVERAGE interprets 47 of 47 rows, CIAC-1, CIAC-2, CIAC-3 and CIAC-6 pass, and CIAC-4 and CIAC-5 are declared.

### DT-Eng pass 1 — Stage 7 Dev Testing fixes (`dt-eng-pass-1`)

**Commits (each signed `G`, each pushed on its own; each carries only the `Co-Authored-By` trailer, except B, which also carries the `Skill-Editor-Audit-Trail:` trailer):** `6d2a406e0` A, the plan's `ac_baseline` line, contract § 8.3 "an unreadable key" and the docs stop line · `8965bd2b3` B, weekly-status-rollup's exit-2 sentence and its package · `b797e06f9` C, the harness's root-relative write errors, its rollback stop, the RUN block, and three suite arms · `6f99fa5b2` D, `_frontmatter.py`'s traversal population and consumer count, and the cascade · `f23f7eea9` E, the add-organization suite's two variants and the Runbook's rollback form · then this plan update. The decision and its deviations are DEV-13. Change units: two under #9283 (#9399, #9400), two under #9284 (#9401, #9402) and one under #9285 (#9403), with W3's seven (#9392–#9398). Each is a native sub-issue, closed with its landing commit and read back.

| Check | Probe | Observed | Verdict |
|---|---|---|---|
| AC binding (A) | `python3 release/tools/check-ac-binding.py --fetch` on this plan | baseline read for all three issues; 15 of 16 rows BOUND; #9284 AC-2 reads lexically UNBOUND (exit 1), dismissed below | PASS, one dismissal |
| Contract count (A) | `check-count-structure.py --path core/standards/portfolio-writeback-contract.md` | FAIL 0 (control: the pre-fix copy reads FAIL 1 at line 262) | PASS |
| Sanctioned session (B) | mode, scope and diff of the skill edit | **Mode:** `pmo-skill-editor` Mode A (Targeted edit), invoked through the Skill tool. **Scope:** `operations/skills/weekly-status-rollup/SKILL.md` line 292, and the package build. **Diff:** one line changed (292); the new sentence is byte-equal to the Dev Testing F-01 text; line 423 and the `version:` line (`v6.03`) are unchanged. Registry impact: one inbound edge, which states no exit codes. **The gate:** `block-skill-direct-edit` fired in warn mode on the edit (`BLOCK-SKILL-EDIT-001:WARN`): the gate found no session marker in the skill's folder, and would block in enforce mode. It did not block. No marker was created or minted, and the hook-bypass variable was never set. The skill's own Gate-2 guardrail says to proceed in warn mode with no sentinel; it does not name the sanctioned minter, `core/deploy/tools/start-skill-editor-session.sh`, which `core/specs/autonomy-tiers.md` item 6a names as the correct path. W1's session (`0876a9d82`) did the same | PASS, with the gap routed to the hub |
| Package freshness (B) | `bash core/deploy/deploy.sh --check-package-freshness` | 55 rostered packages content-fresh | PASS |
| Harness self-test | `python3 core/deploy/tools/migration-harness.py --self-test` | 20 of 20 arms | PASS |
| Harness suite (C) | `python3 core/deploy/tools/tests/test_migration_harness.py` | 15 of 15 arms (13 before this pass, plus `dt_write_error_relative` and `walker_dot_segment_twin`). RED first: with the harness at `e3954850f`, 14 of 15 (`dt_write_error_relative` fails on an absolute temp path in the interrupted message, and on a rollback traceback); against a mutant with `is_corpus_path` dropped from the project-record walk, `walker_dot_segment_twin` fails ("the dot-segment twin is planned"): with the mutant built on the pre-fix harness (`e3954850f`), 13 of 15, `dt_write_error_relative` failing as well; on this pass's head harness, 14 of 15, the twin arm alone | PASS |
| Write-error messages (C) | the two limbs of `dt_write_error_relative`, with a record folder read-only | apply: "run `<id>` was interrupted: Permission denied: `_pmo/systems/.sys-a.md.pre-migration-<id>`", exit 1, the lock left in place; rollback: "rollback of run `<id>` stopped at `_pmo/systems/sys-a.md`: Permission denied …; 0 restored and 0 set aside before it stopped", exit 1, the lock released. Control: with the mode restored, the rollback completes byte for byte | PASS |
| Add-organization self-test | `python3 core/deploy/tools/add-organization.py --self-test` | 7 of 7 arms | PASS |
| Add-organization suite (C, E) | `python3 core/deploy/tools/tests/test_add_organization.py` | 11 of 11 arms (10 before this pass, plus `dt_write_error_relative`; E extends two arms and adds none). RED first: with the tools at `e3954850f`, 10 of 11 (`dt_write_error_relative`, an absolute path on both limbs). E's sensitivity: with the harness's open set narrowed to active, `ac2_sponsor_move` fails on the proposed initiative; with the composer's relationships-carrier read disabled, `ac3_superseded_head` fails on its relationships limb only, while the scalar limb passes. Each mutant reads 10 of 11 | PASS |
| Other self-tests | the composer and `_frontmatter.py`, `--self-test`; `test_corpus_walker_parity.py` (not edited) | OK; OK; OK | PASS |
| Registration | `python3 release/tools/check-selftest-coverage.py --reconcile` | CLEAN (exit 0) | PASS |
| F-02 text (D) | the module docstring against the routed text | whitespace-equal; one stray mid-sentence line break reflowed (DEV-13 item 2) | PASS |
| Walker-count cascade (D) | #9364's P-10 line grep, and a wrap-aware sweep (newlines and comment markers collapsed), over the tracked tree outside `release/releases/archive/` and the v4 plans | `[REFCASCADE: P-10 line grep for the walker-count forms over the tracked tree outside the archive and the v4 plans → pre 9 / post 0]` for the update set; the whole grep reads 20 lines before and 11 after. Kept: the smoke workflow's step name; the parity test's lines naming its own three subjects; this plan's lines 115 and 357; and an ADR line that is not a reference. The wrap-aware sweep reads 2 further sites before (`compose-portfolio.py`, a count split across a line break) and 0 after | PASS |
| Consumer count (D, F-05) | every tracked Python file that imports or path-loads `_frontmatter`, split into tests and non-tests | 11 direct loaders: the ten tools and one test suite; the parity test reaches it transitively. The suite is outside the count by the new sentence. Controls: the ten listed are all found (sensitivity); the harness suite classifies as a test (specificity) | PASS |
| Arm-count cascade (F) | a wrap-aware search for an arm count beside either suite's name, over every tracked file outside the archive and the v4 plans; then every line naming either suite, read for a bare `N of N` | `[REFCASCADE: arm-count search over the tracked tree outside the archive and the v4 plans → pre 2 / post 0]`: the Change Description's #9284 and #9285 rows (13 → 15, 10 → 11). Kept as point-in-time records: the W2 commit line's "(13 arms)", and the W3 commit line's "ten arms" and Workflow row's "10 of 10". The tools README, the docs, the workflow comments and the suites state no count. Control: the unfiltered view reads 666 arm-count hits across the tree, the two updated rows among them | PASS |
| Full check | `bash core/deploy/deploy.sh --check`, at `f23f7eea9`, the last functional commit; this update changes only this plan | exit 1, "5 issue(s) found": 2 FAIL and 3 DRIFT, with NOT-EVAL 1, WARN 133, ADVISORY 7, SKIP 4 and INFO 1, so 151 non-OK lines. FAIL, DRIFT, NOT-EVAL and WARN match the counts #9363 recorded at `e3954850f`, the four classes it recorded; ADVISORY, SKIP and INFO are this pass's own reading at `f23f7eea9` | PASS; every non-OK line is classified in the next three rows |
| Non-OK lines naming a changed file | each non-OK line, with its detail lines, matched against the 33 changed paths, their distinctive basenames and the changed skill's name | 3 lines: Checks 1, 2 and 12, DRIFT on `weekly-status-rollup` (the installed copy, the installed package and the user-local mirror). The branch changes the skill, and the Stage 12 deploy lays the new copies. Control: the matcher finds these three | PASS, expected until the deploy |
| Non-OK lines naming no changed file | the same match | 148 lines: WARN 133, ADVISORY 7, SKIP 4, FAIL 2, NOT-EVAL 1 and INFO 1. Each reads GitHub, memory-store, operator-instance or release-corpus state, or names a file this branch does not change. Check 47's FAIL and NOT-EVAL compare published Release bodies with their release notes, and the branch changes no release note. Check 63's FAIL names 6 sites, and its FAIL set equals `origin/main`'s, read directly with `check-count-structure.py` on the head and on an indexed copy of `origin/main` | PASS, pre-existing |
| Whole-tree totals | Checks 25, 31, 44 and 45 report totals that a changed file could feed without being named. Each check's per-file count is re-run with its own patterns, over the whole population at the head, then over the changed files at `origin/main` and at the head | The re-run reproduces the full check's totals exactly: Check 25, 875 over 483 files; Check 31, 79 (70 links and 9 cutover markers) over 240. The branch adds 0 to Check 25 over its 8 changed files in scope, and 0 to Check 31 over 4 (3 more are allowlisted). No added line carries an upper-case angle token (Check 44), and no changed file carries `DP-0` (Check 45). Check 25's operator-needle and project-key passes read operator-instance files, and were not re-run | PASS |
| Release-plan verifier | `bash release/tools/verify-release-plan.sh --format=json` on this plan, and `--ciac-lint` | exit 0: 23 PASS, 17 SKIP (16 declared deferrals plus PROV-DELTA) and 2 UNRUNNABLE (the reader limbs of #9283 AC-1 and #9285 AC-6), as at W3. `--ciac-lint` exits 0: CIAC-1, CIAC-2, CIAC-3 and CIAC-6 clean, CIAC-4 and CIAC-5 declared, 0 flagged | PASS |
| Plan count lint | `check-count-structure.py --path` on this plan | Release plans fall under the lint's frozen-artifact exemption, so Check 63 does not read this file. Measured with `--no-exempt`: 0 count pairs and 0 findings, with both of the lint's controls PASS | PASS |
| Doc links | `check-doc-links.py --require-targets` and `check-release-links.py --check-anchors --images` over the five markdown files this pass changes, this plan included | 0 findings (exit 0); 0 broken links, anchors and images included (exit 0). Controls: `check-doc-links.py` flags a planted broken link in a scratch probe, and `check-release-links.py --self-test` is OK, its fail-closed fixture reporting a planted absent target | PASS |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD`, before every push | CLEAN over every commit on the branch | PASS |

**#9284 AC-2, a lexical UNBOUND, dismissed.** `check-ac-binding.py --fetch` reads #9284 AC-2 as UNBOUND. The row grades the criterion's backup-first, atomic and second-apply limbs through arm `ac2_copy_atomic_idempotent` and the self-test's atomic fault injection; this is the tool's documented lexical residue.

**Scope.** `core/deploy/tools/_frontmatter.py` is outside the File Change Matrix; it is edited at the hub's direction, as W3 edited it under D-S6-W2-FM (DEV-13 item 6). Every other file this pass touches is in the release's change set. `test_corpus_walker_parity.py`, `update.sh` and `update.ps1` are not edited.

**Post-push mergeability**, each read with `gh pr view` after its push: #9385 head 6d2a406 → CLEAR · 8965bd2 → CLEAR · b797e06 → CLEAR · 6f99fa5 → CLEAR · f23f7ee → CLEAR (each `mergeable` MERGEABLE; `mergeStateStatus` BLOCKED, since the PR is a draft with required checks pending).

### DT-Eng pass 2 — Stage 7 Dev Testing fixes (`dt-eng-pass-2`)

**Commits (each signed `G`, each pushed on its own; each carries only the `Co-Authored-By` trailer):** `8b901ec19` G, the harness's root-relative read errors on `--verify` and `--rollback`, the docstring's stop sentences and the pre-intent message, and one suite arm · `943ba7818` H, one add-organization suite arm over the tool's pass-throughs · then this plan update, I. The decision and its deviations are DEV-14. Change units: one under #9284 (#9404), one under #9285 (#9405) and one under #9283 (#9406). Each is a native sub-issue, closed with its landing commit and read back.

| Check | Probe | Observed | Verdict |
|---|---|---|---|
| Harness self-test | `python3 core/deploy/tools/migration-harness.py --self-test` | 20 of 20 arms | PASS |
| Harness suite (G) | `python3 core/deploy/tools/tests/test_migration_harness.py` | 16 of 16 arms (15 before this pass, plus `dt_read_error_relative`). RED first: with the tools at `842b111e1` on a temp copy, 15 of 16: `dt_read_error_relative` fails on a traceback naming an absolute temp path. Exit 1 and no lock hold before the fix too, so the arm's discriminating limb is its leak check over the whole of stdout and stderr; the arm also checks that its mode-000 plant bites, so a run as root cannot pass it vacuously | PASS |
| Read-error messages (G, N-01) | the three limbs of `dt_read_error_relative`, a planned record set to mode 000 after a verified apply | `--verify`: "verify of run `<id>` stopped: Permission denied: `_pmo/systems/sys-a.md`. Correct the cause, then --verify `<id>` again.", exit 1. The `--rollback` preview and `--rollback --apply` print the same form for rollback, exit 1. No lock is left after any of the three, and nothing leaks. Before the fix, each of the three printed a `PermissionError` traceback naming the record's absolute path. Control: with the mode restored, `--verify` exits 0 and the rollback restores the record | PASS |
| Lock-take stop (G, N-02) | probe E1 on a temp copy at `8b901ec19`: the lock file's fsync made to fail | exit 1, "run `<id>` stopped before it wrote a record: the lock `_config/.migration-harness.lock` could not be taken (No space left on device)"; the lock file is left and the record unchanged; the next apply exits 3, naming the lock as held; with the lock file removed, apply exits 0. The docstring states this case as it behaves | PASS |
| Pre-intent stop (G, N-03) | probe E2 on a temp copy at `8b901ec19`: the write-ahead intent's fsync made to fail | exit 1, "run `<id>` stopped: No space left on device; no record was changed. If the next apply reports run `<id>` as interrupted, --rollback `<id>` clears it"; the lock released and one intent line journalled. The recovery the message names: the next apply exits 3, "apply refused: run `<id>` was interrupted and awaits --rollback `<id>`"; `--rollback <id>` exits 0 ("0 restore(s), 0 set aside"); `--rollback <id> --apply --plan <digest>` exits 0, "rolled back: 0 restored, 0 set aside; every planned file reads its before state"; apply again exits 0, planned 1 = touched 1 | PASS |
| Add-organization self-test | `python3 core/deploy/tools/add-organization.py --self-test` | 7 of 7 arms | PASS |
| Add-organization suite (H) | `python3 core/deploy/tools/tests/test_add_organization.py` | 12 of 12 arms (11 before this pass, plus `dt_read_error_relative`). RED first: with the tools at `842b111e1` on a temp copy, 11 of 12, a traceback naming the created Person record's absolute path on `--verify`, `--rollback` and `--rollback --apply`. At this head each prints "… of run `<id>` stopped: Permission denied: `_pmo/people/person-org-a-operator.md`. …", exit 1, no lock left. `add-organization.py` is unchanged (DEV-14 item 2) | PASS |
| Other self-tests | the composer and `_frontmatter.py`, `--self-test`; `test_corpus_walker_parity.py` (not edited) | OK; OK; OK | PASS |
| Registration | `python3 release/tools/check-selftest-coverage.py --reconcile` | CLEAN (exit 0) | PASS |
| Consumer count (I, N-05) | every tracked Python file (108) that imports `_frontmatter`, or passes `_frontmatter` or `_frontmatter.py` to a call as a string that is not a docstring, read with `ast` | 12 raw hits; one is read by eye and excluded: `check-process-catalog.py` names the module in a self-test fixture that blocks its import, and loads it only through `_process_catalog.py`. So 11 direct loaders: the ten tools the module's docstring lists and `tests/test_migration_harness.py`. `test_corpus_walker_parity.py` names the module in its docstring only. Controls: a static import and a path load are found (sensitivity); a docstring and a comment mention are not (specificity). The `dt-eng-pass-1` block's consumer-count row now reads this count | PASS |
| Mutant base (I, N-06(a)) | the walk mutant (`is_corpus_path` dropped from the project-record walk), built on each harness, run under the 15-arm suite at `842b111e1` | on the harness at `e3954850f`, 13 of 15 (`dt_write_error_relative` and `walker_dot_segment_twin`); on the harness at `842b111e1`, 14 of 15 (the twin arm alone). Control: unmutated, 15 of 15. The `dt-eng-pass-1` block's harness-suite row now names its base | PASS |
| Full-check attribution (I, N-06(b)) | #9363's Pass 1 output, read for its marker counts | it records FAIL 2, DRIFT 3, NOT-EVAL 1 and WARN 133 only. The `dt-eng-pass-1` block's full-check row now attributes ADVISORY 7, SKIP 4 and INFO 1 to the `dt-eng-pass-1` reading at `f23f7eea9` | PASS |
| Arm-count cascade (I) | a wrap-aware search for an arm count beside either suite's name (newlines and comment markers collapsed), over the 2141 tracked text files outside `release/releases/archive/` and the v4 plans; then a word-form search (`eleven`, `fifteen`, `twelve`, `sixteen` beside `arm`) | `[REFCASCADE: arm-count search for 15 and 11 beside either suite's name over the tracked tree outside the archive and the v4 plans → pre 2 / post 0]`: the Change Description's #9284 and #9285 rows (15 → 16, 11 → 12). The whole search reads 4 hits before and 4 after, every other hit a point-in-time record inside an evidence block: before, the `dt-eng-pass-1` block's two suite rows; after, those two rows and this block's mutant-base row, which names the 15-arm suite its probe ran (two hits). The W2 and W3 blocks keep their counts too. Control: the same search for 16 and 12 reads the two updated rows, and this block's two suite rows. The word-form search reads 2 hits, both in another release's plan about another suite (control: `ten` and `thirteen` beside `arm` read 3) | PASS |
| AC binding | `python3 release/tools/check-ac-binding.py --fetch` on this plan | output identical to the reading before this pass: the baseline read for all three issues; 15 of 16 rows BOUND; #9284 AC-2 lexical UNBOUND (exit 1), dismissed under the `dt-eng-pass-1` block | PASS, one dismissal |
| Count structure | `python3 core/deploy/tools/check-count-structure.py --root . --output-format tsv` | FAIL at 6 sites, the set read before this pass, and equal to `origin/main`'s, read with the same lint on an indexed copy of `origin/main` at `d6194905f` (6 sites; the two sets compared line by line) | PASS, pre-existing |
| Release-plan verifier | `bash release/tools/verify-release-plan.sh --format=json` on this plan, and `--ciac-lint` | exit 0: 23 PASS, 17 SKIP and 2 UNRUNNABLE, as before this pass. `--ciac-lint` exits 0: clean 4, declared-deferral 2, flagged 0 | PASS |
| Doc links | `check-doc-links.py --require-targets` and `check-release-links.py --roots core docs release operations --check-anchors --images` on this plan | 0 findings (exit 0); 0 broken links, anchors and images included (exit 0). Controls: `check-doc-links.py` flags a link planted in a scratch copy of this plan, and `check-release-links.py --self-test` is OK | PASS |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD`, before every push | CLEAN over every commit on the branch | PASS |

**Scope.** Every file this pass changes is in the decision's file list: `core/deploy/tools/migration-harness.py`, the two suites and this plan. `core/deploy/tools/add-organization.py` is not edited (DEV-14 item 2), nor `_View.data()` or the preview's classification path (N-04, accepted as a Note).

**Post-push mergeability**, each read with `gh pr view` after its push: #9385 head 8b901ec → CLEAR · 943ba78 → CLEAR (each `mergeable` MERGEABLE; `mergeStateStatus` BLOCKED, since the PR is a draft with required checks pending).

### DT-Eng pass 3 — Stage 8 QA return fixes (`dt-eng-pass-3`)

**Commits (each signed `G`; each carries only the `Co-Authored-By` trailer; all three pushed once, together):** `84dea2523` G, the harness's rollback classifies again under its lock and re-reads each file before it writes, and one suite arm · `c16d2b5bd` H, the add-organization list judged by the composer's key rules, unreadable keys reported apart, the Take on a client text and the Add an organization rollback command, and eight suite arms · then this plan update, P. The decision and its deviations are DEV-15. Change units: one under #9284, one under #9285 and one under #9283, each a native sub-issue closed with its landing commit and read back. No base sync: `origin/main` read `d6194905f` at the start and again before the base-dependent checks.

| Check | Probe | Observed | Verdict |
|---|---|---|---|
| Harness self-test | `python3 core/deploy/tools/migration-harness.py --self-test` | 20 of 20 arms; no self-test arm added | PASS |
| Harness suite (G) | `python3 core/deploy/tools/tests/test_migration_harness.py` | 17 of 17 arms (16 before this pass, plus `qa02_rollback_rechecks_under_lock`). The auto-rollback arms `ac3_verify_rollback` and `ac5_mutation`, which share `_perform_rollback()`, stay GREEN. RED first: the new suite over a copy of the tools at `f1fecf5fe` in the run directory (its harness hashes as `git show f1fecf5fe:` of the same file), 16 of 17. `qa02_rollback_rechecks_under_lock` fails on its assertions: in limb (a) the rollback exits 0, "rolled back: 1 restored, 0 set aside", over the run injected before its lock; that run's change is overwritten and its `--verify` exits 1 ("V1: `_config/org-b.md`: the reader returns end_date = None, planned '2026-12-03'"); the tree and the journal changed. In limb (b) it exits 0, "2 restored", and the later edit is overwritten. Limb (c), the control, and the other 16 arms pass on that copy | PASS |
| Rollback under the lock (G, QA-02) | limb (a) at this head | exit 3, "rollback refused: the tree moved since the rollback preview (`_config/org-b.md`); preview again with --rollback `<id>`. Nothing was changed"; the injected run's bytes, the tree and run 1's journal events unchanged; no lock left; `--verify` of the injected run exits 0. Limb (b): exit 1, "rollback of run `<id>` stopped at `<record>`: it no longer reads what the rollback classified under its lock, so it is left as found. 1 restored and 0 set aside before it stopped; …"; the later edit kept; no lock left. Limb (c): both rollbacks exit 0 and every planned file reads its before state | PASS |
| Add-organization self-test | `python3 core/deploy/tools/add-organization.py --self-test` | 7 of 7 arms | PASS |
| Add-organization suite (H) | `python3 core/deploy/tools/tests/test_add_organization.py` | 20 of 20 arms (12 before this pass, plus `ac5_client_runbook_walk` and the seven `qf02_*` arms). The regression guards `ac3_superseded_head`, `ac2_incomplete_mapping`, `ac3_stop_clears` and `ac4_single_org_noop` stay GREEN. RED first: the new suite over a copy of the tools at `f1fecf5fe` (the tool, the harness and the composer each hash as `git show f1fecf5fe:` of the same file), 12 of 20: the 12 earlier arms pass and each new arm fails on its assertions. `ac5_client_runbook_walk`: (a) the header lacks the Portfolio fragment, (c) the "cannot be read … none" line is absent, (d) the post-apply line still reads "records already keyed are left alone". `qf02_duplicate_portfolio`: preview 1, apply 1, the second record listed against the composer's group 4 `none`. Each of the four Portfolio-key arms: preview 0, apply 0, no unreadable entry, against the composer's group 6 naming both projects. `qf02_project_key_unresolved`: no entry for `proj-alpha`, against group 6 `proj-alpha (unresolved)`. `qf02_person_key_unresolved`: preview 0, apply 0, the Person unreported | PASS |
| The lists at this head (H, QF-02) | each `qf02_*` state built on a fixture copy in the run directory; the tool's list lines and the composer's § 8.5 groups 4 / 5 / 6 | duplicate Portfolio keyed to `example-client`, an organization the same run creates: both lists `none`, exit 0, groups none / none / none. Portfolio key unresolved, polluted, neutral and conflicting: "`  ! _config/port-alpha/portfolio-record.md (Portfolio port-alpha) key is <disposition>; projects left unplaced: proj-alpha, proj-gamma`", exit 1 at preview and after the verified apply, group 6 `proj-alpha (<disposition>), proj-gamma (<disposition>)`. Project key unresolved: the list names the Portfolio, the entry names `proj-alpha`, groups port-alpha / none / `proj-alpha (unresolved)`. Person key unresolved: "`  ! _pmo/people/person-x.md (Person) key is unresolved`", exit 1, groups none / none / none | PASS |
| Step 3's project rule (H, DEV-15 item 1) | on a fixture copy after Add an organization: the client spec keying the Portfolio record and `proj-gamma`, which carries no `portfolio_id` | exit 2, V-PRJ-12 named. Control: the Portfolio record alone, exit 0 | PASS |
| Composer unchanged | `git diff f1fecf5fe -- core/deploy/tools/compose-portfolio.py` | 0 lines. Control: the same diff of `add-organization.py` is non-empty | PASS |
| Other self-tests | the composer and `_frontmatter.py`, `--self-test`; `test_corpus_walker_parity.py` | OK; OK; OK | PASS |
| Registration | `python3 release/tools/check-selftest-coverage.py --reconcile` | CLEAN (exit 0) | PASS |
| Arm-count cascade (P) | a wrap-aware search for an arm count beside either suite's name (newlines and comment markers collapsed; "N-arm", "N arm(s)" or "N of N arms" within 300 characters of a suite file name or "suite"), over the tracked text files outside `release/releases/archive/` and the v4 plans; then a word-form search (`twelve`, `sixteen` beside `arm`) | `[REFCASCADE: arm-count search for 16 and 12 beside either suite over the tracked tree outside the archive and the v4 plans → pre 2 / post 0]`: the Change Description's #9284 and #9285 rows (16 → 17, 12 → 20). The whole search reads 4 hits before and 2 after, the two after being the `dt-eng-pass-2` block's suite rows, a point-in-time record. Control: the same search for 17 and 20 reads 7 hits: the two updated rows, this block's two suite rows and three blocks' harness self-test rows, whose 20 is the self-test's count and did not change. The word-form search reads 8 hits, none a current count: 2 in this cell, 2 in the `dt-eng-pass-2` block's method cell and 4 in other releases' plans about other suites | PASS |
| AC binding | `python3 release/tools/check-ac-binding.py --fetch` on this plan | 15 of 16 rows BOUND, output identical to the reading before this pass; #9284 AC-2 lexical UNBOUND (exit 1), dismissed under the `dt-eng-pass-1` block | PASS, one dismissal |
| Count structure | `python3 core/deploy/tools/check-count-structure.py --root . --output-format tsv` | FAIL at 6 sites, equal line for line to `origin/main`'s at `d6194905f`, read with the same lint over a `git archive` of `origin/main` whose corpus list is `origin/main`'s own tracked files. Control: the same method at this head reads the 6 sites the plain run reads | PASS, pre-existing |
| Release-plan verifier | `bash release/tools/verify-release-plan.sh --format=json` on this plan, and `--ciac-lint` | exit 0: 23 PASS, 17 SKIP and 2 UNRUNNABLE, as before this pass. `--ciac-lint` exits 0: clean 4, declared-deferral 2, flagged 0 | PASS |
| Doc links | `check-doc-links.py --require-targets` and `check-release-links.py --roots core docs release operations --check-anchors --images` on this plan and `docs/organizations.md` | 0 findings (exit 0); 0 broken links over the 2 files it walks, anchors and images included (exit 0). Controls: each checker flags a link planted in a scratch copy of this plan (`check-release-links.py` run from a scratch mirror, since it roots itself at its own location), and `check-release-links.py --self-test` is OK | PASS |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD`, before the push | CLEAN over every commit on the branch. Control: its `--self-test` passes, flagging its planted range | PASS |

**Scope.** Every file this pass changes is in the decision's file list: `docs/organizations.md`, `core/deploy/tools/add-organization.py`, its suite, `core/deploy/tools/README.md`, `core/deploy/tools/migration-harness.py`, its suite and this plan. `core/deploy/tools/compose-portfolio.py` is unchanged.

**Post-push mergeability** is read with `gh pr view` after the single push and recorded in the `dt-eng-pass-3` output on #9362.

### DT-Eng pass 4 — Dev Testing Pass 5 fix-now items (`dt-eng-pass-4`)

**Commits (each signed `G`; each carries only the `Co-Authored-By` trailer; all three pushed once, together):** `e7885e746` G, the harness suite's limb for the rollback's set-aside re-check and the EXIT line's exit-3 clause · `149a7a5c6` H, the client Runbook's project rule and the list oracle's shared-page clause, with one suite arm · then this plan update, P. The decision and its deviations are DEV-16. Change units: one under #9284, one under #9285 and one under #9283, each a native sub-issue closed with its landing commit and read back. No base sync: `origin/main` read `d6194905f` at the start and again before the base-dependent checks, and the release branch read `b9363a909` on the remote before the push.

| Check | Probe | Observed | Verdict |
|---|---|---|---|
| Harness self-test | `python3 core/deploy/tools/migration-harness.py --self-test` | 20 of 20 arms; no self-test arm added. N-10 changes the module docstring's exit-3 clause only, the EXIT set stays 0, 1, 2, 3, and no arm reads the docstring | PASS |
| Harness suite (G, N-09) | `python3 core/deploy/tools/tests/test_migration_harness.py` | 17 of 17 arms; `qa02_rollback_rechecks_under_lock` gains limb (d). RED first: the suite over a copy of the head's harness with `_perform_rollback()`'s set-aside re-check removed and its restore re-check kept (the P5-Q3 mutant, in the run directory; it differs from the head's harness by exactly those three lines), 16 of 17. `qa02_rollback_rechecks_under_lock` fails on limb (d)'s assertions alone, with no crash: the rollback exits 0, "rolled back: 1 restored, 2 set aside", and sets the edited record aside. Limbs (a) to (c) and the other 16 arms pass on that copy | PASS |
| The set-aside re-check (G, N-09) | limb (d) at this head: a run creates an Organization record and the operator's Person, the Person first as the add-organization tool orders them, and keys the Person; the rollback's preview shows the Organization record set aside only; the record is edited after the rollback's first restore | exit 1; the output names the record ("stopped at `_config/org-c.md`") and counts "1 restored and 1 set aside"; the edit kept in place; no lock left. Control, limb (c): the same shape with nothing injected rolls back with exit 0 | PASS |
| Add-organization self-test | `python3 core/deploy/tools/add-organization.py --self-test` | 7 of 7 arms | PASS |
| Add-organization suite (H, F-13) | `python3 core/deploy/tools/tests/test_add_organization.py` | 21 of 21 arms (20 before this pass, plus `qf02_shared_page_key_unresolved`). `ac2_incomplete_mapping`, `ac3_stop_clears`, which keys a shared page `neutral` under list parity, and `ac5_client_runbook_walk` stay GREEN. RED first: the new suite over a copy of the tools at `f1fecf5fe` (the tool, the harness and the composer each hash as `git show f1fecf5fe:` of the same file), 12 of 21, and its per-arm verdicts equal the committed suite's over the same copy with only the new arm added. The new arm fails on its assertions, with no crash: preview 0, apply 0, no unreadable entry, the page not named, and list parity reporting that the tool does not report the unreadable key of `_pmo/terms.md`. The eight other failing arms are the `dt-eng-pass-3` arms, failing there by design | PASS |
| The oracle's own bite (H, F-13) | the head's suite with `_list_parity()`'s completeness set put back to Person, System and Vendor, over a copy of the tools at this head | 20 of 21: `qf02_shared_page_key_unresolved` fails on its sensitivity limb alone ("list parity passes a report that leaves the shared page out"); every other arm passes | PASS |
| The shared page at this head (H, F-13) | `qf02_shared_page_key_unresolved`: `_pmo/terms.md` keyed to `org-zzz`, an organization with no record, under the client spec keying the Portfolio record | "`  ! _pmo/terms.md (shared-page) key is unresolved`" on its own line; exit 1 at preview and after the verified apply; the post-apply line reports "1 owner key(s) cannot be read"; list parity clean. With that line taken out of the same report, list parity names the page | PASS |
| Step 3 followed as amended (H, F-12) | on a copy of the page's practice fixture, outside the repository: Add an organization (`org-a`), then Take on a client with `proj-delta`, whose `portfolio_id` names `port-zzz`, which has no Portfolio record (Pass 5's state G) | step 2, no keys: exit 1, the list names the Portfolio record, `proj-alpha`, `proj-gamma` and `proj-delta`, and no unreadable key. Step 3 as amended keys the Portfolio record and `proj-delta`. Step 4: the list reads `none`, preview 0, apply 0; `proj-delta` carries `org-a`, `port-alpha`'s projects carry no key of their own, and the composer serving `port-alpha` exits 0 with groups none / none / none. The other branch, `proj-delta`'s `portfolio_id` corrected to `port-alpha` and the Portfolio record keyed alone: list `none`, preview 0, apply 0. Control, the sentence before this pass, which leaves `proj-delta` out: step 4's preview exits 1 and lists `proj-delta` | PASS |
| Tools unchanged | `git diff b9363a909 -- core/deploy/tools/add-organization.py core/deploy/tools/compose-portfolio.py core/deploy/tools/README.md` | 0 lines. Control: the same diff of `core/deploy/tools/migration-harness.py` reads the docstring's two changed lines | PASS |
| Other self-tests | the composer and `_frontmatter.py`, `--self-test`; `test_corpus_walker_parity.py` | OK; OK; OK | PASS |
| Registration | `python3 release/tools/check-selftest-coverage.py --reconcile` | CLEAN (exit 0) | PASS |
| Arm-count cascade (P) | the `dt-eng-pass-3` block's wrap-aware search, for the add-organization suite's earlier count, 20, beside either suite, and the word forms `seven` and `twenty` before `arm` or a `qf02_` name, over the tracked text files outside `release/releases/archive/` and the v4 plans (2,304 files); then every enumeration of the `qf02_*` set, by `qf02_person_key_unresolved` | `[REFCASCADE: arm-count 20 and word-form seven beside the add-organization suite over the tracked tree outside the archive and the v4 plans → pre 2 / post 0]`: the Change Description's #9285 row (20 → 21) and 9285/INT-5 (seven → eight `qf02_*` arms). The whole numeric search reads 7 hits before and 7 after, none current after: DEV-15's harness self-test count, the harness self-test rows of four blocks before this one and of this block, and the `dt-eng-pass-3` block's suite row, a point-in-time record. The word search reads 23 before and 24 after, none current after: the `dt-eng-pass-3` block's suite row, 2 in this cell and 21 in other files about other arm sets. The enumeration search reads, besides the arm's own definition and this cell, three lines: the suite's docstring and 9285/INT-2, each now naming the new arm, and the `dt-eng-pass-3` block's suite row. Control: the same search for 21 and `eight` finds the Change Description's row and this block's suite row by number, and 9285/INT-5 by word | PASS |
| AC binding | `python3 release/tools/check-ac-binding.py --fetch` on this plan | 15 of 16 rows BOUND, output identical to the reading before this pass; #9284 AC-2 lexical UNBOUND (exit 1), dismissed under the `dt-eng-pass-1` block | PASS, one dismissal |
| Count structure | `python3 core/deploy/tools/check-count-structure.py --root . --output-format tsv` | FAIL at 6 sites, equal line for line to the reading before this pass and to `origin/main`'s at `d6194905f`, read with the same lint over a `git archive` of `origin/main` whose corpus list is `origin/main`'s own tracked markdown files, the lint's default corpus. Control: the same method at this head reads the 6 sites the plain run reads; over `origin/main`'s tracked files of every type it reads 9, so the corpus list is load-bearing | PASS, pre-existing |
| Release-plan verifier | `bash release/tools/verify-release-plan.sh --format=json` on this plan, and `--ciac-lint` | exit 0: 23 PASS, 17 SKIP and 2 UNRUNNABLE, as before this pass, with no verdict changed. `--ciac-lint` exits 0: clean 4, declared-deferral 2, flagged 0 | PASS |
| Process-catalog citations | `build-process-catalog.py anchors resolve --check --sources-changed-in d6194905f..HEAD` | 6 citations, all current (exit 0), as before this pass | PASS |
| Doc links | `check-doc-links.py --require-targets` and `check-release-links.py --roots core docs release operations --check-anchors --images` on this plan and `docs/organizations.md` | 0 findings (exit 0), and 0 over the shared scan scope with the tracked base allowlist (exit 0); 0 broken links over the 2 files it walks, anchors and images included (exit 0). Controls: each checker flags a link planted in a scratch copy of this plan (`check-release-links.py` run from a scratch mirror, since it roots itself at its own location), and each checker's `--self-test` is OK | PASS |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD`, before the push | CLEAN over every commit on the branch. Control: its `--self-test` passes, flagging its planted range | PASS |

**Scope.** Every file this pass changes is in the decision's file list: `docs/organizations.md`, the add-organization suite, `core/deploy/tools/migration-harness.py` (its module docstring only), the harness suite and this plan. `core/deploy/tools/add-organization.py`, `core/deploy/tools/compose-portfolio.py` and `core/deploy/tools/README.md` are unchanged.

**Post-push mergeability** is read with `gh pr view` after the single push and recorded in the `dt-eng-pass-4` output on #9362.

## Change Description

Authored by the final Engineering wave per `RELEASE_PROTOCOL.md` § Change Description Protocol, for the whole release: Commit 0, W1, W2 and W3, with its counts brought current by the Stage 7 `dt-eng-pass-1` and `dt-eng-pass-2` Engineering passes, the Stage 8 return's `dt-eng-pass-3` and the Dev Testing Pass 5 fix-now pass `dt-eng-pass-4` (DEV-13, DEV-14, DEV-15, DEV-16). Distinct from the user-facing release note authored at Stage 13 Close.

### Outcome

An install can now hold a second organization without mixing its data. The portfolio composer works out which organization a run serves, reports any Portfolio or project that belongs to none, and stops with exit 2 while organization data is un-migrated. The migration harness is the one writer of owner keys: every run previews by default, applies only against the digest it previewed, keeps a copy of each file it changes, verifies, and rolls back; a rollback reads the tree again once it holds its lock, so it never overwrites a later run. The add-organization tool reads a spec the operator writes and, in one verified run, creates each Organization record and the operator's Person in it, then keys every shared record the spec maps through the harness, guessing none. It lists, by the composer's own rules, every record the plan leaves with no organization and, apart, every owner key it cannot read. With one organization a run creates its records and changes no existing record except the operator's own Person, when the spec names one that already exists.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #9283 | Contract § 8 and the composer's organization tier: the served organization, the § 8.5 unassigned and unreadable segment, and the un-migrated stop over every shared record; eight self-test arms, one ten-file two-organization fixture, the docs section, and the weekly-status-rollup line and package; single-organization output byte-identical | DONE |
| #9284 | The migration harness, `core/deploy/tools/migration-harness.py`: preview by default, digest gate, copies, atomic apply, verify, rollback that sets created records aside, a run lock, and a journal naming the harness as writer; declared creates, the `initiative-sponsor` and `org-field` write classes; a read or a write the OS refuses is reported by its path relative to the root, with exit 1 and no traceback; a read refused on `--verify` or `--rollback` stops the command with no lock left, and a rollback stops at the record it names; a rollback classifies again under its lock and refuses (exit 3) when the tree moved since its preview, and re-reads each file before it restores or sets it aside, the suite holding both re-reads; 20 self-test arms and a 17-arm suite | DONE |
| #9285 | The add-organization tool, `core/deploy/tools/add-organization.py`, whose list of records with no organization is judged by the composer's key rules and whose unreadable owner keys are reported apart, either one exiting 1, with 7 self-test arms and a 21-arm suite whose list oracle requires a shared page's unreadable key; the two Runbooks in `docs/organizations.md`, where taking on a client keys the Portfolio record that places its projects, and a project itself only when it belongs to no portfolio or its portfolio has no Portfolio record; the `docs/UPDATE.md` § 3.7 pointer; the six-line Tier-2 reopening naming the tool as creator of the operator's Person; register row CW-9 | DONE |

### Key decisions

- **D-S5-9285-FB:** created records go on the harness plan, so a create and its key share one gate, one journal and one rollback.
- **D-S5-9285-FA and D-CR-CW9:** an `initiative-sponsor` write class moves an open initiative's sponsor to `sponsor_external` from the operator's own text; register row CW-9 sits in the lifecycle matrix § 3.3.
- **D-CR-C1:** the un-migrated stop counts every shared record, not Portfolio records alone.
- **D-CR-C2:** a completed or cancelled initiative keeps its sponsor; the tool reports it for the operator-gated correction protocol.
- **D-CR-C3:** `org-field` stays state-blind and refuses a `protection` write that leaves an employer or client with no entry (V-ORG-08).
- **D-CR-OR:** "unassigned" is what the composer's own resolution says, and an in-test oracle that imports neither the tool nor the composer grades it.
- **D-CR-FM2:** no partial-apply refusal and no `--allow-unassigned` flag; a run that leaves a record unassigned lists it and exits 1 after a verified apply.
- **AI-004 (R16):** resolved NO, so the bump stays minor. **D-Version:** minor, provisional `v6.03`, binding at the Stage-12 claim.
- **D-S6-W2-CIAC5 and D-S6-W2-FM:** CIAC-5's *Method:* takes the declared form the lint accepts; the frontmatter module's consumer count moves to ten.

### Reversibility

**MODERATE — HIGH confidence.** Revert the release PR's merge commit: the two tools, their suites and the fixture are new files, the doc sections and amendment notes are additive, the weekly-status-rollup package regenerates from the reverted source, the Tier-2 reopening is undone by the revert plus a superseding record, and a claimed version tag is retained and recorded, never deleted; an operator's own run is CHEAP, undone by `--rollback <run-id>`.

### Downstream impact

- **Enables:** readers-select-by-organization (the composer's served organization), organization-protection-and-placement and context-surfaces-scope-by-organization (the harness as the key writer), and organizations-close-cleanly (the harness and the add-organization tool).
- **Affected surfaces:** `core/standards/portfolio-writeback-contract.md` § 8, `core/deploy/tools/compose-portfolio.py`, the two new tools and their suites, the two-organization fixture, `core/deploy/tools/_frontmatter.py` (its consumer count), `docs/organizations.md`, `docs/UPDATE.md` § 3.7, `core/disciplines/project-entity-model.md`, `core/schemas/entity-field-schemas.md`, `core/schemas/entity-field-lifecycle-matrix.md`, `core/standards/entity-lifecycle-protocol-shared-portfolio.md`, `core/disciplines/concurrency-safeguards.md` (one scope line), `core/standards/instance-data-placement-standard.md` (row S-48), the four registration surfaces, and `operations/skills/weekly-status-rollup/SKILL.md` with its package.
- **Stage 7:** the #9283 AC-4 cross-version probe (the composer at `d6194905f` against the branch, over both existing fixtures, with and without one Organization record).
- **Stage 8:** #9285 AC-5 walks both Runbooks on a temp copy of the single-portfolio fixture; #9284 AC-6 is the three-limb read, with CW-8 graded as a carry.
- **Stage 9:** the six-line Tier-2 reopening of the frozen entity model takes effect only on the Stage-9 GO.
- **Stage 12:** ADR-243 Accepted is re-read at the gate (it binds #9283's merge only); the version binds at the atomic claim.
- **Carried:** state-aware `org-field` admission, with a forward note for the close-archive-reopen card; the agent-session `--apply` refusal and the two-act cross-organization move; FM-2's refusal, dropped by D-CR-FM2.

### Cross-references

- Release plan: this file, top section
- Milestone: `organization-data-adopts-safely`
- User-facing release notes: the version-keyed note under `release/releases/notes/`, authored at Stage 13 Close per `release/references/standards/release-notes-standard.md`

