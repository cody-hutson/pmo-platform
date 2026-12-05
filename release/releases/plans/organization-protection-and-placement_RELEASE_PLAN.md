---
title: Release Plan — organization-protection-and-placement (each organization's names reach the leak list from its own record, and one resolver places any path)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor; the rule-computed next-free at Engineering Commit 0 is v6.05 — the Stage-4 provisional v6.04 was claimed by a sibling release's merge before Commit 0; the concrete number binds at the Stage-12 atomic claim)
milestone: organization-protection-and-placement
release_class: cross-cutting
reversibility: MODERATE / Confidence MEDIUM — five cards on one branch, one pull request and one merge; a revert of the merge commit restores the tree (CHEAP). Instance state is not git-only — the generated needle list, migrated records, the exemption file, live tracker bindings and the CI secret copy are restored by operator acts (MODERATE per § Delivery Strategy · Rollback Strategy; risk R18 rates the worst case EXPENSIVE / MEDIUM). A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `organization-protection-and-placement`

**Milestone:** `organization-protection-and-placement` (milestone 459), a slice of the organization-boundary epic (#9279). Five cards: **#9286** (protection generated from Organization records, W1), **#9288** (the per-path organization resolver, W2), **#9287** (existing needle lists and the roster tagged per organization, W3), **#8332** (the hosted-body hooks read quoted `--body-file` and `--input` bodies, W4) and **#9289** (trackers bind to an organization; connectors are policy-checked at config time, W5).

**Where the inputs live.** The Stage-4 planning sub-task **#9417** carries the approved plan (comment 7418691808). The Stage-5 designs: #9423 (7423824619, #9286), #9424 (7423053121, #9288), #9425 (7424972592, #9287), #9426 (7423313396, #8332) and #9427 (7424758032, #9289). The Phase A6.5 adversarial reviews: #9470 (7425614330, #9286), #9471 (7426154616, #9288), #9472 (7426129904, #8332), #9473 (7425585743, #9289) and #9474 (7425515180, #9287). The reconciliation addendum is on #9423 (7428403780 to 7428416358, parts 1–6), and its routings are recorded at 7428719305. The Stage-6 sub-tasks: #9428 (W1), #9429 (W2), #9430 (W3), #9431 (W4) and #9432 (W5).

**Version identity:** **versioned** — bump-class **`minor`**. The concrete number binds only at the Stage-12 atomic claim (ADR-092): the branch and this file stay slug-primary while in flight, and the Header `**Version**` cell carries the double-brace release-version placeholder, which this file reproduces in that cell only. The rule-computed next-free at Engineering Commit 0 is **`v6.05`**; the Stage-4 provisional `v6.04` was claimed by a sibling's merge in between (§ Commit-0 Version Re-Verify Record).

**Topology:** D-C **SINGLE** — one release branch, `release/organization-protection-and-placement`, cut from `origin/main` at `e31cdd9ea`; one pull request opened in **draft**; one merge into `main`.

**Concurrency posture:** **P0 fully serial**: Commit 0, then W1 (#9286) → W2 (#9288) → W3 (#9287) → W4 (#8332) → W5 (#9289), one Stage-6 Engineering spoke per wave, each starting from the previous wave's pushed head. Force-push, `--force-with-lease` included, is not used on the shared branch.

**Release class:** `cross-cutting` (multiplier 1.3); Stage 9 review depth **Deep**.

> **Provenance and precedence.** This file transcribes the Stage-4 Release Planning output on #9417 (7418691808) and is amended, in order, by: the readiness (Mode R) decisions and the plan-approval record (7417618312, 7418046212, 7421741602); the five Stage-5 designs; the Stage-5 size decision (7424868253); the five Phase A6.5 reviews; the Collective Review Decision Recorded (7426284474); and the reconciliation addendum (7428403780 to 7428416358) with its routing record (7428719305). Where they differ, the later source wins. Stage 6 builds each card from its design **as amended by the addendum**, and the addendum's § 10 block for a wave is that wave's change list.

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — the recorded D-Version determination: new deploy tools, new hook behaviour and protocol text; no new skill and no new governance file, per the Bump-Class Selection Guide. The Stage-4 conditional major floor (an intake-desk routing-logic change) did not fire: Stage 5 settled #9289's intake-desk row as a descriptive edit (fact 3), and whether a descriptive skill edit carries a version floor is a Stage-9 item (§ Stage 9 briefing lines, line 4; routing DR-11). The rule-computed next-free re-verified at Engineering Commit 0 is `v6.05`; the Stage-12 atomic claim decides it. |
| **Date Created** | 2026-12-04 (Friday) — the Stage-4 plan; Engineering Commit 0 on 2026-12-05 (Saturday, UTC) |
| **Release Manager** | Agent-assisted (release-hub; one Stage-6 Engineering spoke per wave) |
| **Status** | Executing — Stage 6 Engineering (Commit 0, then W1 to W5); the draft PR goes to Stage 7 after W5 |
| **Branch** | `release/organization-protection-and-placement` |
| **PR** | opened in **draft** at Stage 6 by the W1 Engineering spoke, after the Commit-0 push |
| **Milestone** | `organization-protection-and-placement` (milestone 459) |

**Date variable.** `${AUDIT_DATE_UTC}` = **`2026-12-05`** (Saturday), resolved once at Engineering Commit 0 with `date -u +%Y-%m-%d` (at 2026-12-05T01:02:56Z), per the date-variable convention: it resolves at the first Stage-6 commit and Engineering propagates the one value across every artifact in the release. Every wave uses this value wherever its design needs the date.

## Commit-0 Version Re-Verify Record

### Version half (steps 1–3, pre-write)

1. `git fetch --tags origin` and `git fetch origin main` at Commit 0 (2026-12-05T01:02:56Z, Saturday): `origin/main` = `e31cdd9ea`, equal to the release base. `git ls-remote --tags origin 'v*'` returned 496 lines. The highest version tag is `v6.04` (the tag and its peeled line, 2 refs); `refs/tags/v6.05` is absent (0 refs), and no `v7*` tag exists (0 refs). Control on the same read: `v6.04` → 2 refs.
2. Recomputed next-free for bump-class `minor` through the version-claim adapter (`release/tools/claim-version.sh --sha e31cdd9ea --bump minor --dry-run`): **`v6.05`** (rc 0). Control, `--bump major`: `v7.00` (rc 0). The adapter's answer and the `ls-remote` read agree.
3. **Which version was planned.** The Stage-4 provisional was `v6.04` (D-Version, read at `818257e27`). That slot was claimed before Commit 0: PR #9258 (`worktree-sessions-reach-in-repo-homes`, one of the three Stage-4 roster siblings) merged at `e31cdd9ea` and claimed `v6.04`. The step-3 HALT this rung prescribes for a taken version hands to an operator-side re-render of D-Version; the hub made that re-render in the Stage-6 brief before this spoke ran (it names `v6.05` as the next free minor and the tag arm as the one that binds). `v6.05` is not in the claimed set and equals the recomputed next-free: **PROCEED**. The tag arm binds; no ledger row was read as evidence of freeness. Two Stage-4 roster siblings remain in flight, and each declares `minor`, so each recomputes the same `v6.05` slot (§ In-Flight Release Roster); the Stage-12 atomic claim arbitrates (risk R12).

### Manifest half (step 3b, post-write and pre-commit)

`release/tools/claim-version.sh --verify-stamp organization-protection-and-placement` — run after this file was written and before its commit; the result is recorded in the Engineering Commit 0 message and in § Verification Evidence.

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | § Release Class declaration (unchanged from Stage 4, dated 2026-12-04) |
| 2 | File Change Matrix (machine-readable) | § File Change Matrix — placeholders promoted and resolved conditionals settled at Commit 0; the #9289 block replaced per the addendum § 6 |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria (CIAC-1 to CIAC-5; CIAC-1 and CIAC-2 methods re-based per the addendum § 6) |
| 4 | Verification Plan | § Verification Plan (18 rows; four tails replaced per the addendum § 7) |
| 5 | the release-version stamp manifest | § Header, the **Version** cell; no `--stamp-file` artifacts |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix (the 12 Execute cell replaced per the addendum § 6) |
| 7 | Release Class declaration | § Release Class declaration |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | Stage 4 `818257e27` (§ Baseline SHA); the addendum re-baselined every design to `e31cdd9ea`, and the branch is cut there (`e31cdd9ea..origin/main` is empty at Commit 0) |

## Summary (30 seconds)

- **Five cards, one branch, one PR, serial (P0).** W1 #9286 adds the one generator of the localized-context needle list, built from each Organization record's `protection`; adds Check 84 (`protection-coverage`, committed `enforce` with a per-workspace override); and retires the create-once needle seeders. W2 #9288 adds the per-path organization resolver and the composer's strict mode and `project_portfolio(...)`. W3 #9287 tags existing lists and the roster per organization through `--migrate-protection`, and stops the roster extractor appending. W4 #8332 adds the hosted-body hook library, so both filing hooks read quoted and variable `--body-file` and `gh api --input` bodies. W5 #9289 binds each tracker to an organization, adds the cross-organization filing scan, and adds Check 85 (`tracker-organization-policy`, advisory).
- **Size:** #9286 XL (18 surfaces), #9288 L (8), #9287 L (14; 15 with the migration-harness fix under D-REC-DR4, and 16 — XL — if the shared conditional fires, which the hub records at W3), #8332 L (15, at the ceiling) and #9289 XL (25; 28 after W5b, DEV-79). The bundle reads 56 raw / 72.8 effective at Commit 0, inside the Override re-recorded at Stage 5 (52–56 / 67.6–72.8).
- **Version:** bump-class minor; the rule-computed next-free at Commit 0 is `v6.05`, binding at the Stage-12 claim.
- **Baseline:** Stage 4 read `818257e27`; the addendum re-baselined every design to `e31cdd9ea` (PR #9258 merged, no seam moved), where the branch is cut.
- **Not built at W1:** design Change 20 (`core/deploy/tests/test_leak_risk_modes.sh`), because PR #9259 is open at `2d1d2c723` (DR-13).

## Phase A0 — Triage→Design Re-Review

**G-PL5 Mode R cache-read: HIT.**
- **Source:** rows adopted from the readiness briefing on this sub-task: comment id `7417606648` (the `#issuecomment-7417606648` anchor on #9417), author association `OWNER`. It is the only `<!-- mode-r-briefing` marker-bearing comment, carrying `schema_version: v1.0` and `part: 1/1`, with `emitted_at: 2026-12-04T16:28:09Z`. `rows_source: mode-r-cache`.

| Operand | Recorded | Recomputed (2026-12-04T16:36:17Z) | Result |
|---|---|---|---|
| L1+L2 `card_set_fingerprint` | `cfbd603d…086def1f` | `cfbd603d…086def1f` | equal |
| L3a `milestone_updated_at` | `2026-12-04T16:32:56Z` | `2026-12-04T16:32:56Z` | equal |
| L3b `milestone_description_sha256` | `3a427566…2e0eb0de` | `3a427566…2e0eb0de` | equal |
| L4 `main_head_sha` | `818257e27c7b…` | `818257e27c7b…` | equal |
| L5 age | `16:28:09Z` | 8 minutes at the read | inside the 7-day window |

The briefing comment was posted at 16:33:36Z, after the 16:32:56Z milestone write, so its recorded L3a operand post-dates its own `emitted_at` without contradiction.

- **Re-checked before posting (17:08:24Z):** the five card `updatedAt` values, the milestone `updated_at` and `origin/main` are all unchanged. The sub-task gained one comment (D-NEW-1). That comment is outside the card set, which excludes the sub-task by recipe.
- **MISS guards, none fired:** 5 non-sub-task members; no member title matches `^Stage [0-9]`; 5 six-column tables, 34 rows, 0 empty D1/D2/D3 cells; part-set complete.
- **Adopted table:** the briefing's § (b) per-card tables, in the § 1 six-column form, by reference. #9286: 9 rows (7 C2, 2 C1). #9287: 7 (2 C2, 5 C1). #9288: 6 (6 C1). #9289: 6 (2 C2, 4 C1). #8332: 6 (1 C2, 5 C1). Total 34 rows: 22 C1, 12 C2, **0 C3** (probe P2). The C2 deltas are the carried dispositions 1–6 and 8. They are listed under Card Adjustments, not re-classified here.
- **PT-2 freshness sub-step:** not cache-eligible. With 0 C3 rows there is no PT-2 citation to re-stamp. `Checked at: 2026-12-04T16:36:17Z (re-review timestamp)` stands for the operand read.

**Header fields authored at A0 (the cache supplies rows only):**

All five: `stage` 4 · `spoke_author` Stage-4 planning spoke · `re_review_date` 2026-12-04 (Friday) · `effort_tier` complex.

| Card | `issue_body_revision` | `triage_decision_date` | size |
|---|---|---|---|
| #9286 | 2026-12-04T15:46:03Z | 2026-11-29 (Sunday) | XL |
| #9287 | 2026-12-04T15:45:52Z | 2026-11-29 (Sunday) | L |
| #9288 | 2026-12-04T15:45:54Z | 2026-11-29 (Sunday) | L |
| #9289 | 2026-12-04T15:52:13Z | 2026-11-29 (Sunday) | L (XL by search at the tool home) |
| #8332 | 2026-12-04T15:46:04Z | 2026-10-24 (Saturday) | L |

`issue_number` and `release_milestone` (the pre-claim slug) complete the eight fields.

**Ticket-architecture reconciliation (unconditional):** governing surfaces changed after the 2026-11-29 filing:
- ADR-245 (2026-11-30);
- `core/schemas/entity-field-schemas.md` and `core/deploy/tools/compose-portfolio.py` (2026-12-02);
- `core/deploy/tools/add-organization.py` (2026-12-03).

All five bodies were revised on 2026-12-04, and the briefing's D2 column verified their anchors at `818257e27`. Reconciled. `core/deploy/deploy.sh` last changed 2026-11-28; #8332's Environment cites `main@818257e27`. Architecture evaluative-lens (advisory): the release introduces three components (the generator, the resolver and the hook library). Each extends an existing seam: the needle-list resolver, the composer's § 8 helper set, and the hook-library directory. No lens finding.

**A0.5 / G-PL1 — PASS.** About 24 AC-cited references checked at `818257e27`: `entity-field-schemas.md` 149–151, 525, § 3.20 at 767 (779/780/781, V-ORG-10 at 796); `def organization_heads` (`compose-portfolio.py` 950); Check 25 (`deploy.sh` 12098–12300); intake-desk's declared-names scan (`SKILL.md` 176); `people-coverage-graph.md` 77 and 101; `depersonalization-spec.md` 83; `gh-api-convention.md` 143; `block-scope-segregation.sh` 445; `block-gh-path-leak.sh` 242; taxonomy § 2b at 67. 0 CURRENCY-MISMATCH (probe P3).

**A0.6 / G-PL2 — PASS on 5 of 5** (G1-02 actionable Value/Severity; G1-04 files named, open rows are Stage-5 pins; G1-05a verify-first form on four cards, pattern (d) with declared methods on #8332). No crisping gate.

**A0.7 / G-PL3 — SKIP.** No release branch exists yet. The base is `origin/main` = `818257e27` = HEAD, so `git log 818257e27..origin/main --name-status --find-renames` is empty (probe P4). Nothing to re-home.

**A0.8 / G-PL4** — pinned `818257e27`. Every card is admit-still-valid.

| Card | Lane | Re-run | Verdict |
|---|---|---|---|
| #9286 | drift-class (`project:governance-hygiene`) | The retiring seeding identifiers are still in 6 files (3 seeders, the v2.26 plan record, 2 process-catalog pages). There is no protection generator under `core/deploy/`; the near-miss `extract-roster-needles.sh` is classified apart | admit-still-valid |
| #9287 | drift-class | The extractor still appends: `>>` count 1, at line 62. The roster template carries 0 owner/organization keys (control: `person_id` 2) | admit-still-valid |
| #9288 | general | No per-path resolver under `core/deploy/tools/`. The near-miss `resolve-automation-binding.sh` is classified apart (control: `add-organization.py` present) | admit-still-valid |
| #9289 | drift-class | The `[trackers.<id>]` fields (`id`/`identifier`/`scope`, template lines 313–360) carry no organization binding. The taxonomy's line 67 still reads "no content refusal" | admit-still-valid |
| #8332 | general (has runnable check) | `--input`: 0 in both hooks (control `--body-file`: 3 in each) | admit-still-valid |

**Drift-lane finding:** #9286, #9287 and #9289 (drift-class by the `project:governance-hygiene` label) carry no machine-runnable completion command; this plan used the absence predicates above. The escape is disallowed, so **the hub or operator should confirm a runnable completion condition for each** before Stage 6.

**Parallelization-Map currency check — Tier 1 [ADJUST].** The map (2026-11-29) predates #8332's fold-in (2026-12-04) and lacks the downstream hard-edge rows, the PR #9259 Tier-S row and PR #9258. No new edge changes cross-milestone sequencing (all are this-blocks-other), so Tier 1; amendments under Card Adjustments.

**A0 currency-decision confidence gate:** the HIT is corroborated by G-PL4 on all five cards, and A0.5, A0.6 and the map re-derivation agree (no composition delta). Nameable gap: stale map date, missing rows. Weakest label `[INFERRED]` (#8332's quoted-operand miss, inherited; its `--input` limb re-measured). Signal corroborated and grounded → A7 outcome **amend**, an in-window `[BUNDLE AMENDMENT]` of the map (CHEAP / HIGH), no pause.

## Dependency Graph

Native edges, read live (probe P5), one per line:

```
in-bundle:   #9286 → #9287 · #9286 → #9289 · #9288 → #9289 · #8332 → #9289
upstream:    #9281 → #9286 · #9284 → #9287 · #9281 → #9288 · #9282 → #9288   (all closed)
downstream:  #9286 → #9290, #9291 · #9288 → #9290, #9291, #9292   (cross-organization-writes-are-caught)
             #9289 → #9290                                       (cross-organization-writes-are-caught)
             #9288 → #9297, #9298, #9299                         (context-surfaces-scope-by-organization)
```

- **In-bundle (4):** #9286 → #9287, #9286 → #9289, #9288 → #9289, #8332 → #9289. These match the milestone's Release Class rationale and the body "Blocked by" lines.
- **Closed upstream (4):** #9281 → #9286, #9284 → #9287, #9281 → #9288, #9282 → #9288. Totalled with the in-bundle edges this gives 8, matching G3-07.
- **Downstream (10 edges, 6 issues, 2 milestones):** all point from this milestone into later ones, so they constrain nothing here. They are absent from the Parallelization Map (Tier 1).
- **Acyclic.** Topological layers: {#9286, #9288, #8332} → #9287 → #9289. #9287 needs only #9286. #9289 needs all three roots.
- **Unstated premise (Stage 5):** #9289's body never says how it uses #9288's resolver. It names #9288 only in its "Blocked by" lines. Stage 5 should state which filing-guard input the resolver supplies (for example, the payload's organization) before #9289's design locks.

## Implementation Sequence

P0, fully serial. One Engineering spoke per wave on the single release branch.

| Wave | Card | Why here | Depends on (in bundle) | Integrates with |
|---|---|---|---|---|
| Commit 0 | plan file | Version re-verify, both halves; FCM placeholders promoted to the Stage-5 pinned paths | — | — |
| W1 | #9286 generated protection | Root. It creates the generator #9287 edits and the list #9289 reads. It is XL, so leading surfaces its Stage-7 findings earliest | — | #9287, #9289, #8332 (`setup-workspace.sh`, `deploy.sh`) |
| W2 | #9288 per-path resolver | Root. The milestone's step 2; independent of W1 except on shared registration surfaces | — | #9289 |
| W3 | #9287 existing needles and roster | Edits W1's generator and test; the migration mode is an operator act after deploy | #9286 | #9286 |
| W4 | #8332 hosted-body extraction | The operator's D-Q2: lands before #9289's scan, in the same PR | — | #9289 (the same hook and test) |
| W5 | #9289 tracker binding and connector policy | Integrates all three upstreams | #9286, #9288, #8332 | all |

The milestone's "#9288 parallel with #9286" becomes adjacency (W1, W2) under P0. Each wave re-reads the shared registration surfaces at its own head.

**Amended at Stage 5, Collective Review and the reconcile (the addendum's § 10 blocks).** Each wave's change list is its § 10 block; where a block and its design differ, the block wins.
- **Commit 0** writes this file, runs the Commit-0 version re-verify (steps 1–3b), and settles the File Change Matrix's placeholder and resolved conditional rows (FCM rule 5).
- **W1 (#9286)** builds design Changes 1–19 and 21 as amended by W1-Q1a to W1-Q1f (Check 84 at committed `enforce` with the `protection-coverage.mode` override; the `_pc_report` verdict tail; self-test group PC, PC-0 to PC-10; the A7 `json_escape_detail` pin, 12 → 13), W1-A1 (the id-free `INPUT-FAILURE class=` token; organizations named by ordinal; the DENOM row), W1-A3 (the sandboxed hook layout and arm G-0), W1-A4 (`neutral` keeps `confidence=high` as a fail-safe default), W1-A6 (a backup only on information loss) and W1-A7 (§ Protection and the Tier-A table). Commit slices: this plan; the generator and its tests; `deploy.sh`; the seeder retirement; docs, standards and rules; the catalog pages. **Not built:** design Change 20, because PR #9259 is open at Commit 0; W1-R10's rebase actions apply only if it merges first.
- **W2 (#9288)** builds design Changes 1–8 as amended by W2-S1 (`project_portfolio(...)` and strict mode on the composer), W2-A1 to W2-A9 and W2-X1.
- **W3 (#9287)** builds design Changes 1–13 as amended by W3-D6, W3-PR1, W3-PR2, W3-FM2 to W3-FM4, W3-X1, W3-X2, W3-EX and W3-H1, plus the migration harness's preview fix under operator decision D-REC-DR4 (its design text is the addendum supplement posted before W3). Change 14 (`core/governance/OPERATIONS.md`) is operator-applied (Tier 0); no spoke edits it.
- **W4 (#8332)** builds the design matrix's rows 1–15 as amended by W4-PR1 to W4-PR4, W4-FM1, W4-FM2 and W4-CD2, with Option A for D1, which goes to the Stage 9 briefing for ratification.
- **W5 (#9289)** builds the design matrix's rows 1–25 at home (a) as amended by W5-Q2, W5-CD1 to W5-CD3, W5-FM4, W5-FM6 to W5-FM10 and W5-C8332. Rows 23–25 hold under D-REC-DR2 and D-CR-Q2.
- **Phase C1 Change Description** (`RELEASE_PROTOCOL.md` § Change Description Protocol) is authored by the final Engineering wave (W5), once every card has landed and before the PR is marked ready at Stage 9.

### Agent-Editability Read (Stage 4)

**Derivation** — controls read at commit `818257e27`:
- **Tier-0 floor:** `core/hooks/block-autonomy-ceiling.sh` — every `case` block whose arms invoke `always_block "BLOCK-AUTONOMY-001"`. **2 blocks observed**: the anchored block, from line 856, and the membership block, from line 901.
  - Anchored block arms (verbatim): `"${PRIMARY_ROOT}/CLAUDE.md"` · `"${PRIMARY_ROOT}/projects/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/OPERATIONS.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/OPERATIONS.md"` · `"${PRIMARY_ROOT}/pmo-platform/RELEASE_PROTOCOL.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/RELEASE_PROTOCOL.md"` · `"${PRIMARY_ROOT}/.claude/settings.json"` · `"${PRIMARY_ROOT}/.claude/hooks/"*` · `"${PRIMARY_ROOT}/.claude/rules/"*`.
  - Membership block arm (verbatim): `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`.
  - Projected onto the tracked index: `*/OPERATIONS.md` (2 tracked: `core/governance/OPERATIONS.md`, `operations/OPERATIONS.md`) and `*/RELEASE_PROTOCOL.md` (1). The other arms match no tracked path.
- **Sanctioned-session gate:** `core/hooks/block-skill-direct-edit.sh`.
  - `SKILL_SCOPE_RE` = `'(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$'`.
  - Arming key = `^skill_discipline_migrated_v10_2:[[:space:]]*true[[:space:]]*$`.
  - Exemption list (`pmo_skill_editor_exemption_list_for`): **undetermined**, not read; moot, since conjunct 2 is false for the only scope-regex path.

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #9287 | `core/governance/OPERATIONS.md` (CONDITIONAL:EXTRACTOR-STOPS-FEEDING) | `*/OPERATIONS.md` | — | tier-0-floored | tier-0-floored (conditional) | `operator-executed` for this one row — split it out or hand it to the operator; never the bypass variable |
| #9287 | the other 13 rows | none | none | unconstrained | | ordinary Engineering spoke |
| #9289 | `operations/skills/intake-desk/SKILL.md` (CONDITIONAL:ROUTING-READS-BINDING) | none | conjunct 1 true; **conjunct 2 false** (arming key count 0; control: 52 skills carry it) | unconstrained | unconstrained | ordinary Engineering spoke. Governance still requires the pmo-skill-editor discipline, the package rebuild (Check 7) and Check 10 |
| #9286, #9288, #8332, #9289 | every other add/edit row | none | none | unconstrained | unconstrained | ordinary Engineering spoke |

Placeholder add rows take the class of their pinned directory. `core/deploy/`, `core/deploy/tools/`, `core/hooks/lib/` and `core/deploy/tests/` match neither control.

## Stage Applicability Matrix

**Per-stage applicability:** every card is functional (hooks, deploy tools, a deploy check, config).

| Stage | #9286 | #9287 | #9288 | #9289 | #8332 |
|---|---|---|---|---|---|
| 5 Solutioning | ✓ | ✓ | ✓ | ✓ | ✓ |
| 6 Engineering | ✓ | ✓ | ✓ | ✓ | ✓ |
| 7 Dev Testing | ✓ | ✓ | ✓ | ✓ | ✓ |
| 8 QA | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9 Plan Review | release-level | | | | |
| 10–11 | compressed (git-native): sub-tasks created and closed with the Skip Closure Format | | | | |
| 12 Execute | release-level; after deploy the operator runs, in order: the migration (`add-organization.py --migrate-protection`: preview, `--apply --plan`, `--verify`), the generator (`generate-protection-needles.py --apply`), `deploy.sh --check`, then the `PII_NEEDLES` re-sync from the regenerated list. The `protection-coverage.mode` override is the operator's lever only; no release step sets it to turn a check green | | | | |
| 13 Close | release-level; 30-day outcome window | | | | |

**Stage 5 activation (T1–T6):**

| Issue | T1 | T2 | T3 | T4 | T5 | T6 | Verdict | Rationale |
|---|---|---|---|---|---|---|---|---|
| #9286 | ✓ | ✗ | ✓ | ✓ | ✗ | ✓ | ACTIVATE | T1 generator; T3 single writer, tag grammar; T4 backup form, fuzzy narrowing; T6 3 open + 4 conditional rows |
| #9287 | ✓ | ✗ | ✓ | ✓ | ✗ | ✓ | ACTIVATE | T1 exemption `.example`; T3 migration, owner derivation; T4 exemption home; T6 2 conditional rows |
| #9288 | ✓ | ✗ | ✓ | ✓ | ✗ | ✓ | ACTIVATE | T1 resolver, exit codes; T3 resolution order; T4 load-by-path vs helpers; T6 2 open rows |
| #9289 | ✓ | ✓ (cond) | ✓ | ✓ | ✗ | ✓ | ACTIVATE | T1 config-time check; T2 intake-desk routing if it reads the binding; T3 binding key; T4 check home (disp 7); T6 3 open rows |
| #8332 | ✓ | ✗ | ✓ | ✓ | ✗ | ✓ | ACTIVATE | T1 hook library; T3 shared-shape contract; T4 operand parsing; T6 the module-apis line |

**Release-level: ACTIVATE.** T5 is ✗ everywhere: each card touches fewer than 3 governance-class files. `core/rules/bypass-mode-readiness*.md` is not a mirror-set member (probe P8); the only governance file is `core/governance/OPERATIONS.md` (conditional).

**T3 riders, all five cards:**
- **Abstraction-altitude:** name the seam or justify point-wise with a cited search. Seams: the needle-list resolver (#9286, #9287); the composer's § 8 helpers (#9288); `[trackers.<id>]` (#9289); `core/hooks/lib/` (#8332).
- **Structural-premise review:** retained or changed because of evidence. In scope: the retained list file name and resolver (#9286 pin); the extended `[trackers.<id>]` table; the reused hook-library pattern.

## File Change Matrix

All literal paths exist at `818257e27`: 43 of 43 (probe P6). Ten `<…>` placeholder paths are new files whose names Stage 5 pins. They were carried as path-pinned conditionals, and Commit 0 promotes each to its literal path (FCM rules 5 and 6). A placeholder left in the committed plan reads `placeholder-unresolvable`.

**Promoted at Engineering Commit 0 (FCM rule 5).** Every path-pinned placeholder now carries the path its Stage-5 design pinned, and every conditional whose condition resolved at Stage 5 or the reconcile is either promoted with its now-concrete path or removed with a `NOT DELIVERED` row in § Deviation Log (DEV-6). The blocks for #9288, #9287 and #8332 are the Stage-5 refined matrices as the addendum's § 10 change tables list them; the #9286 block adds the json-escape pin row (addendum § 6, P-FCM) and the two design files the Stage-4 matrix carried as read-only or absent (`core/hooks/git-pre-commit-pii.sh`, strings only; `core/standards/gate-efficacy-standard.md`); the #9289 block is the addendum's replacement block, home (a), whose last three rows hold under operator decision D-REC-DR2 and Collective Review decision D-CR-Q2. Two conditionals stay open: `COUNT-BASELINE-SHIFTS` (resolves at the commit that moves the baseline, R14) and `MERGE-ORDER-9259-FIRST` (PR #9259 open at `2d1d2c723` at Commit 0; DR-13).

```
# ── Commit 0 ──
release/releases/plans/organization-protection-and-placement_RELEASE_PLAN.md  add  # this file; renamed under plans/v6/ (or plans/v7/) at the Stage-12 claim
# ── #9286 generated protection (W1) ──
core/deploy/generate-protection-needles.py  add  # the one writer of the needle list (pinned at Stage 5: lives in core/deploy/, no tools-README row, no self-test manifest row)
core/deploy/tests/test_generate_protection_needles.py  add  # run by release-tooling-smoke.yml; carries the coverage arms and the six-reader consumer-parity fixture
core/deploy/tests/test_warn_log_json_escape.sh  edit  # the A7 json_escape_detail pin, 12 → 13 (Check 84's inlined warn branch)
core/deploy/deploy.sh  edit  # the fail-closed coverage check (Check 84) and its self-test group PC
core/rules/bypass-mode-readiness/_cross-cutting.md  edit  # the coverage check registered
core/rules/bypass-mode-readiness.md  edit  # generated index, rebuilt from the fragments
docs/organizations.md  edit  # protection entries and coverage
.github/workflows/release-tooling-smoke.yml  edit  # one step: the generator test
core/config/allowlists/script-execution-allowlist.txt  edit  # companion rows for the generator and its test
install.sh  edit  # seeding retires; the generator is the only writer
update.sh  edit  # seeding retires
docs/scripts/setup-workspace.sh  edit  # seeding retires
core/config/localized-context-needles.txt.example  edit  # header states the generated model
core/deploy/tests/test_instance_path_roundtrip.sh  edit  # scaffold-and-preserve assertions change with one writer
docs/UPDATE.md  edit  # § 3.5 create-once needle scaffold
core/standards/depersonalization-spec.md  edit  # § 1.4 second paragraph: records are the source
core/hooks/git-pre-commit-pii.sh  edit  # two remediation strings only (design Change 16)
core/standards/gate-efficacy-standard.md  edit  # the Check 84 register row (design Change 17)
core/process-catalog/engineering-harness/bootstrap-workspace.md  edit  # page finding: the scaffold-instance-seeds row no longer names the needle file (promoted from SEEDING-IDENTIFIERS-RETIRE)
core/process-catalog/engineering-harness/regenerate-composition-surfaces.md  edit  # page finding: the scaffold-create-once-seeds row (promoted from SEEDING-IDENTIFIERS-RETIRE)
CONDITIONAL:COUNT-BASELINE-SHIFTS core/deploy/allowlists/count-structure-baseline.txt  EDIT  # disposition 4; v6.02 DEV-8/DEV-9 precedent
core/deploy/tests/test_leak_risk_modes.sh  edit  # design Change 20 (W1-R10, W3-PX); delivered: its MERGE-ORDER-9259-FIRST condition held when PR #9259 merged after W4, and W4b built it (DEV-64)
# ── #9288 per-path resolver (W2) ──
core/deploy/tools/resolve-path-organization.py  add  # the per-path organization resolver (pinned at Stage 5)
core/deploy/tools/tests/test_resolve_path_organization.py  add
core/deploy/tools/compose-portfolio.py  edit  # project_portfolio(...) and strict mode, W2-S1 (promoted from RESOLVER-LOADS-BINDING-API)
docs/module-apis.md  edit  # the resolver's interface
.github/workflows/release-tooling-smoke.yml  edit  # one step
core/config/allowlists/script-execution-allowlist.txt  edit  # companion rows for the resolver
core/deploy/tools/README.md  edit  # one inventory row
core/deploy/allowlists/selftest-coverage-manifest.txt  edit  # the resolver's --self-test (promoted from RESOLVER-HAS-SELF-TEST)
# ── #9287 existing needles and roster (W3, after #9286) ──
core/deploy/extract-roster-needles.sh  edit  # stops appending; header states the hook's real behaviour
operations/templates/people-roster-template.yaml  edit  # the optional owner hint per entry
docs/organizations.md  edit  # aliases and exemptions
core/disciplines/people-coverage-graph.md  edit  # TE-1 and § 3.3
core/deploy/tools/add-organization.py  edit  # migration mode (operator pin): --migrate-protection
core/deploy/tools/tests/test_add_organization.py  edit
core/deploy/tools/README.md  edit  # disposition 5: the add-organization row's mode list
core/deploy/generate-protection-needles.py  edit  # exemption filter and roster join; the file #9286 adds
core/deploy/tests/test_generate_protection_needles.py  edit
core/config/localized-context-needles.txt.exempt.example  add  # the exemption file's format (promoted from EXEMPTION-HOME-INSTANCE)
core/standards/instance-data-placement-standard.md  edit  # register row S-08 (promoted from EXEMPTION-HOME-INSTANCE)
.gitignore  edit  # promoted from EXEMPTION-HOME-INSTANCE
core/disciplines/project-entity-model.md  edit  # line 218 names the one writer (promoted from EXTRACTOR-STOPS-FEEDING)
core/deploy/tools/migration-harness.py  edit  # opt-in redaction recorded per run over preview, apply, verify and rollback; default output unchanged
core/deploy/tools/tests/test_migration_harness.py  edit  # CLI arm for a redacted run's run-id modes
core/governance/OPERATIONS.md  edit  # Tier-0 floored: operator-applied, design Change 14 (promoted from EXTRACTOR-STOPS-FEEDING); no spoke edits it
# ── #8332 hosted-body extraction (W4, before #9289) ──
core/hooks/block-gh-path-leak.sh  edit  # quoted, variable and --input bodies; judge content, not location
core/hooks/block-scope-segregation.sh  edit  # the same extraction
core/hooks/tests/block-gh-path-leak.test.sh  edit  # one arm per posting form
core/hooks/tests/block-scope-segregation.test.sh  edit  # one arm per posting form
core/hooks/lib/memory-ref-patterns.sh  add  # the memory-entry shape library (pinned at Stage 5)
core/hooks/lib/hosted-body.sh  add  # the hosted-body extraction library (Stage-5 design matrix, row 6)
.github/workflows/operator-memory-ref.yml  edit  # sources the library in place of its inline pattern
core/deploy/deploy.sh  edit  # disposition 6: co-deployed-lib manifest
core/hooks/tests/setup-ci-layout.sh  edit  # disposition 6
docs/scripts/setup-workspace.sh  edit  # disposition 6
core/standards/gh-api-convention.md  edit  # § 2.2 posting forms the hooks read
docs/module-apis.md  edit  # line 183 (promoted from HOOK-DESCRIPTION-STALE)
core/hooks/tests/ghsa-g9g6-primitive-fail-closed.test.sh  edit  # fault-injection and canary arms (W4-PR1)
core/process-catalog/definitions/controls-register.tsv  edit  # C-061 (rule ID reused, W4-PR2)
core/process-catalog/views/controls-hook-rule.md  edit  # regenerated
# ── #9289 tracker binding and connector policy (W5, last) ──
core/config/operator.toml.template  edit  # [trackers.<id>] organization binding; platform clause names the connector-id set
core/hooks/block-scope-segregation.sh  edit  # cross-organization scan; exact-first resolution; hoisted extraction
core/hooks/tests/block-scope-segregation.test.sh  edit  # planted-filing fixture; tagged arms (CIAC-1, CIAC-2)
core/rules/bypass-mode-readiness/block-scope-segregation.md  edit
core/rules/bypass-mode-readiness.md  edit  # regenerated
core/standards/public-repo-vs-operator-instance-taxonomy.md  edit  # § 2b private row
core/deploy/deploy.sh  edit  # Check 85 tracker-organization-policy; publish row for the parser library
operations/skills/intake-desk/SKILL.md  edit  # fact 3
docs/module-apis.md  edit  # line 186
core/deploy/tests/test_check36_drift_classes.sh  edit
core/disciplines/knowledge-architecture.md  edit
release/references/how-to/memory-corpus-drift-audit.md  edit  # lines 31 and 137
core/deploy/tools/README.md  edit  # resolver Used-by cell
core/process-catalog/definitions/controls-register.tsv  edit  # three hook-rule rows, one deploy-check row, the C-067 statement
core/process-catalog/views/controls-hook-rule.md  edit  # regenerated
core/standards/gate-efficacy-standard.md  edit
docs/scripts/setup-workspace.sh  edit  # co-deploy block; resolver --self-test at install and refresh
core/hooks/tests/setup-ci-layout.sh  edit
core/config/allowlists/scope-segregation-allowlist.txt  edit
docs/platform-config-reference.md  edit
core/process-catalog/views/controls-deploy-check.md  edit  # regenerated
core/process-catalog/views/controls-overview.md  edit  # regenerated
core/hooks/lib/tracker-config.sh  add  # the one tracker-config parser and exact-first destination resolver
core/schemas/entity-field-schemas.md  edit  # § 3.20 policy row: the connector-id set
core/standards/depersonalization-spec.md  edit  # § 1.4 first paragraph
core/hooks/tests/ghsa-xxjm-long-input-matchers.test.sh  edit  # SC-2 (W5b): the operator.toml fixture also at the root the suite passes as PMO_PLATFORM_CONFIG_ROOT
core/deploy/tests/test_refresh_hooks.sh  edit  # SC-3 (W5b): the source mirror carries the resolver set and the schema
core/process-catalog/definitions/pack.json  edit  # SC-4 (W5b): highest_minted_id C-461
```

**W5b (the operator's answers of 2026-12-05, DEV-79).** Rows 26 to 28 above join #9289 by the operator's answer on SC-1 to SC-4. FM-8 adds no row: the schema's publish row, the co-deploy block, the CI layout entry and the install-time self-test land in rows 7, 17 and 18 (`deploy.sh`, `setup-workspace.sh`, `setup-ci-layout.sh`), with the resolver's sibling lookup and its suite arm in #9288's two rows and the `Used by` cell in row 13 (D-S6-W5-3). SC-1 edits `ghsa-g9g6-primitive-fail-closed.test.sh`, already #8332's row.

**Root-level rows:** `install.sh`, `update.sh` and the conditional `.gitignore` carry no directory segment, so the fcm-delivery family reports them as `unknown` (its documented SKIP disclosure). Their delivery is confirmed by the Stage-7 diff read.

**New-executable companion obligation:**
- **Generator, resolver and the #9289 tool option:** each carries its `script-execution-allowlist.txt` row in the same card. CI wiring is a `release-tooling-smoke.yml` step running its test. The deploy-check option runs inside `deploy.sh --check`.
- **#8332's sourced hook library:** precedent is 0 of 5 existing `core/hooks/lib/*.sh` libraries carrying an allowlist row (control: `extract-roster-needles.sh` carries 4; probe P9). Stage 5 confirms whether the obligation's `source <path>` form binds a hook-sourced library. CI wiring: the `hook-tests` job in `.github/workflows/install-tests.yml`, through `setup-ci-layout.sh` (disposition 6), and `operator-memory-ref.yml`.

**Size recount by search:** surfaces per `bundle-composition-doctrine.md` § Step 5. Each card is counted at its largest open option. Units are stated because the published G3-12 P3 regex is a broken probe.

| Card | At Stage 4 | After Stage 5 and the reconcile | Class |
|---|---|---|---|
| organization-protection generator | 20 | 18: the design's 17 plus the json-escape pin test (D-CR-Q1), and 1 conditional (the leak-risk test, under the merge-order rule); the two catalog pages are page findings | XL (unchanged) |
| existing needles and roster | 14 | 16: the design's 14, plus the migration harness (the run's redaction) and its CLI suite; 1 conditional (the same leak-risk test); 17 if the conditional fires | XL |
| per-path resolver | 8 | 8 | L |
| tracker binding and connector policy | 16 / 12 | 25 at the deploy-check home: the design's 22 plus the parser library, the schema § 3.20 row and the depersonalization spec § 1.4; 28 at W5b, with the three files the operator's answer on SC-1 to SC-4 adds (DEV-79) | XL (unchanged since the Stage 5 size decision) |
| hosted-body extraction | 10–11 | 15, by enumeration of the design's matrix | L, at the 15-surface ceiling |

Bundle: 64 raw / 83.2 effective, the Override as re-recorded for the redacted migration flow. It stays at 64 raw / 83.2 effective after W5b: #9289 is at 28 surfaces and still XL (the hub's note on #9432, 7440800607).

### Read-only inputs

```
core/schemas/entity-field-schemas.md  READ  # § 3.0d owner_org_id; § 3.20 owned_paths, protection; W5 edits only the § 3.20 policy row (see the tracker-binding block)
core/ADRs/ADR-245-organization-boundary.md  READ  # Proposed; items 8, 9 and 10
core/hooks/git-pre-commit-pii.sh  READ  # AC-2 reader: commit; W1 edits only its two remediation strings (see the #9286 block)
.github/workflows/pii-push-scan.yml  READ  # AC-2 reader: CI job
```

### Release-wide explicit non-scope

```
release/releases/plans/v2/v2.26_RELEASE_PLAN.md  NOT EDITED  # terminal record naming a retiring identifier; not rewritten
core/deploy/deploy.sh Check 25 needle pass  NOT EDITED  # logic, case handling, the config-resolved operator exclusion and the collision test stay with the needle-pass card; this release rewords only the one WARN string that names the deleted seeder (Collective Review Q3)
```

## Contention Map

**Within the bundle:** 15 shared paths over 53 distinct paths (13 literal + 2 placeholder; probe P7).

| Path | Cards | Kind | Resolution |
|---|---|---|---|
| `.github/workflows/release-tooling-smoke.yml` | #9286, #9288, #9289 (tool home) | append (one step each) | serial waves; each re-reads at its head |
| `core/config/allowlists/script-execution-allowlist.txt` | #9286, #9288, #9289 (tool home) | append (rows plus count narrative) | serial; the count narrative is re-derived last |
| `core/deploy/tools/README.md` | #9287, #9288, #9289 (tool home) | row edits | serial |
| `core/deploy/allowlists/selftest-coverage-manifest.txt` | #9288 (cond), #9289 (tool home) | one line each via `--emit-manifest` | serial |
| `core/deploy/deploy.sh` | #9286 (check), #8332 (lib manifest), #9289 (deploy-check home) | disjoint regions | serial |
| `core/deploy/generate-protection-needles.py` and `core/deploy/tests/test_generate_protection_needles.py` | #9286 adds, #9287 edits | creator → editor | dependency order W1 → W3 |
| `core/hooks/block-scope-segregation.sh` and its test | #8332, #9289 | the same extraction path feeds the scan | operator D-Q2: W4 before W5 |
| `core/rules/bypass-mode-readiness/block-scope-segregation.md`, `core/standards/public-repo-vs-operator-instance-taxonomy.md` | #9286 (cond), #9289 | wording | #9289 rewrites last; #9286's conditional row only if still stale |
| `core/rules/bypass-mode-readiness.md` | #9286, #9289 | generated index | regenerate once after the last fragment edit |
| `docs/module-apis.md` | #9288, #8332 (cond), #9289 (cond) | separate lines (183, 186, a new resolver row) | serial |
| `docs/organizations.md` | #9286, #9287 | separate sections | serial |
| `docs/scripts/setup-workspace.sh` | #9286 (seeding), #8332 (lib registration) | separate regions | serial |

## Cross-PR Overlap Audit

3 open `release/*` PRs, all CONFLICTING; #8467 has no PR. Classes per ADR-005. With no diff yet, this side is the **predicted edit site** (the line each card must change at `818257e27`), tested against each PR's hunk ranges.

| Sibling | Shared paths (∩ this FCM) | `overlap_class` (predicted) | Note |
|---|---|---|---|
| PR #9259 `in-repo-home-is-guarded` (53 files, head `d879ebfbd`) | `script-execution-allowlist.txt`, `extract-roster-needles.sh`, `bootstrap-workspace.md`, `regenerate-composition-surfaces.md`, `instance-data-placement-standard.md`, `setup-workspace.sh`, `install.sh`, `update.sh` (8) | **line-range-overlap**: `update.sh` identifier lines 1291/1293 fall inside its hunk 1290–1295; `setup-workspace.sh` 3829 inside 3828–3833 and 3871 inside 3870–3875; `bootstrap-workspace.md` 86 inside 83–91; `regenerate-composition-surfaces.md` 78 inside 69–86. Append-pattern on the allowlist (its hunk is at 774) | Tier-S: 5 of the 6 files that name the retiring identifiers are in its edit set. It also edits the AC-2 readers `git-pre-commit-pii.sh` and `pii-push-scan.yml` and adds a leak-risk modes library, so #9286's note on hand-set modes applies |
| PR #9260 `one-resolver-and-release-tool-routing` (draft, 25 files, head `776d44242`) | `operator-toml-schema.json`, `operator.toml.template`, `deploy.sh`, `lib-instance-path.sh`, `instance-data-placement-standard.md`, `platform-config-reference.md` (6) | **line-range-overlap**: `operator.toml.template` +23 lines at 310 — the `[trackers.<id>]` block (314+) that #9289 extends; `lib-instance-path.sh` hunks at 21–28 (the consumer list) and 215–262 (`pmo_localized_needles`, line 219). Its `deploy.sh` hunks (2832–2875, 10497–10551) miss Check 25 (12098–12300) | It also edits the AC-2 reader `git-pre-commit-pii.sh` |
| PR #9258 `worktree-sessions-reach-in-repo-homes` (29 files, head `e14cf51cb`) | `.gitignore`, `operator.toml.template` (line 188), `lib-instance-path.sh` (472–511), `bypass-mode-readiness.md`, `bypass-mode-readiness/_cross-cutting.md` (line 136), `depersonalization-spec.md` (line 184), `instance-data-placement-standard.md` (7) | append-pattern / single-region; no predicted site inside its hunks | **Absent from the Parallelization Map** (Tier 1) |
| #8467 `needle-pass-refuses-an-empty-needle-file` (issue, no PR) | Check 25's needle-pass lines in `deploy.sh` | not measurable (no diff) | Already in the map. This release does not edit Check 25 (non-scope row) |

#9259 and #9260 each add a different `ADR-244`: a sibling collision outside this scope. Any ADR this release needs numbers from `renumber-adr.py --detect`.

### Baseline SHA

`818257e27c7b28be8b57d73850987806a9a9d44f` (`origin/main`, 2026-12-04T16:36:17Z; unchanged at 17:08:24Z).

### In-Flight Release Roster

**Measured at:** `818257e27` · `2026-12-04T16:38:00Z` (heads and draft state re-read 17:13:56Z, unchanged) · **Population:** n=3 siblings (open `release/*` PRs, drafts included, plus remote `release/*` heads without a PR, minus this release, which has no head yet).

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `in-repo-home-is-guarded` | `#9259` | `d879ebfbd` | `minor` | `v5.15` | `v6.04` | 8 paths (above) |
| `one-resolver-and-release-tool-routing` | `#9260` | `776d44242` | `minor` | `v5.15` | `v6.04` | 6 paths (above) |
| `worktree-sessions-reach-in-repo-homes` | `#9258` | `e14cf51cb` | `minor` | `v5.15` | `v6.04` | 7 paths (above) |

All four releases, this one included, compute the same `Δversion` slot: a Tier-S serialization point at the atomic claim (verdict: Stage 9 A6.6). A sibling milestone with no `release/*` head is outside the population.

**Structural blast radius:** no file mover in this FCM. The rename-cascade surface is the two retiring seeding identifiers (`scaffold_localized_needles`, `scaffold_needles`) in 6 files; PR #9259 edits 5. **Tier-S edge with `in-repo-home-is-guarded`:** one merges, the other re-baselines; the sibling-merge trigger re-runs at Stage 9 entry (`git log 818257e27..origin/main --name-status --find-renames`).

**Re-measured at Engineering Commit 0** (`e31cdd9ea`, 2026-12-05T01:02:56Z). The Stage-4 roster above is the pinned measurement and is not rewritten. Since it was taken: PR #9258 (`worktree-sessions-reach-in-repo-homes`) merged at `e31cdd9ea` and claimed `v6.04`, so it has left the in-flight population. PR #9259 (`in-repo-home-is-guarded`) is open at `2d1d2c723`, not merged; the addendum (part 1, § 2) re-read it there and counts 13 files this release edits, the 8 above plus the leak-risk test, the three controls-catalog files and `core/standards/gate-efficacy-standard.md`. PR #9260 (`one-resolver-and-release-tool-routing`) is open, draft, at `776d44242`. Both remaining siblings carried `minor` in the Stage-4 roster (not re-read here), and `minor` recomputed from `e31cdd9ea` gives `v6.05`, this release's slot: the Tier-S serialization point at the atomic claim stands, now three releases deep (verdict: Stage 9 A6.6).

## Integration Register (`<issue>/INT-n`, reconciled at Collective Review)

Transcribed once from the reconciliation addendum, part 1, § 3 (comment 7428403780 on #9423), unchanged.

One row per shared surface. **Owner** is the card and wave that builds the assertion; **Graded on** is the card whose Stage 8 reads it. Ids are `<issue>/INT-n`; the CIAC ids are the plan's and keep their names. Every INT id the five designs and the five reviews use appears in the rename table that follows.

| Id | Shared surface | Assertion | Owner · wave | Verification | Graded on |
|---|---|---|---|---|---|
| **9286/INT-1** | schema § 3.20 `protection` (vs closed upstream) | The generator reads the ProtectionEntry shape and cardinality through the shipped constants, never a copy | #9286 · W1 | the design's INT-1 method, unchanged | #9286 |
| **9286/INT-2** | `lifecycle_state` and the chain-head rule (vs closed upstream) | Closed and archived organizations contribute entries; heads come only from the composer's `organization_heads` | #9286 · W1 | generator lifecycle arm (#9286 AC-4) | #9286 |
| **9286/INT-3** (new) | D-CR-X1: generator output | No organization id, record path or protection value in any generator output: `--check` prints the id-free `INPUT-FAILURE class=` token on exit 3 (arm C-5); preview and `--apply` name organizations by ordinal (arm C-6) | #9286 · W1 | arms C-5 and C-6 (W1-A1), each with its control | #9286 |
| **9286/INT-4** (new) | **the protection header grammar and its one parser** | The grammar is `# protection: organization=<id> confidence=<high\|fuzzy>` on a whole line, written only by the generator. Its one definition is the generator's `HEADER_RE` (`^# protection: organization=([a-z0-9][a-z0-9-]*) confidence=(high\|fuzzy)$`). The six readers (commit hook, push guard, CI job, filing guard, Check 25 needle pass, intake-desk scan) drop every line matching `^[[:space:]]*(#\|$)`, so a header is never a needle. Two W5 readers also parse headers: the filing guard, into `(org, conf, value)` triples, and the guard and Check 85, to count distinct header organizations (W5-CD2). Each uses a pattern equal to `HEADER_RE`; none defines its own. A value with no header above it reads `neutral`. #9287's header line 2 is a comment line, not a `# protection:` header, so the grammar is unchanged | #9286 · W1 (writer); #9289 · W5 (header parser) | (a) the W1 consumer-parity fixture, including its header-inert arm P-4 (a body holding only a header-shaped string → 0 of 6) and its case-variant arm; (b) the W5-CD2 count-disagreement fixture, in the hook suite and the Check 85 self-test; (c) static, at the W5 head: `/usr/bin/grep -c -F 'organization=([a-z0-9][a-z0-9-]*) confidence=(high\|fuzzy)'` ≥ 1 in both `core/deploy/generate-protection-needles.py` and `core/hooks/block-scope-segregation.sh` | #9286 (AC-2); #9289 (AC-2) |
| **9288/INT-1** | `owned_paths` (vs closed upstream) | The resolver accepts exactly what `add-organization.py` writes and refuses (exit 2) exactly the V-ORG-07 shapes it refuses | #9288 · W2 | the design's INT-1 arms | #9288 |
| **9288/INT-2** | owner-key dispositions | Every unreadable reason is the composer's `owner_key_disposition` / `portfolio_owner_keys` value verbatim; codes 1, 2, 3 and any code outside {0, 10–15, 20} are errors, never a class | #9288 · W2 | the design's INT-2 arms; the `docs/module-apis.md` row | #9288 |
| **9288/INT-3** | tools README row for `resolve-path-organization.py` | When the filing guard and Check 85 call the resolver, that row's `Used by` cell names them, in the same change | #9289 · W5 | Stage 8 read of the README row at the W5 head | #9288 |
| **9288/INT-4** | the needle-list leak-risk class | The resolver's `needles` member resolves through `pmo_localized_needles` (or #9260's `needles` member if it merged first), with no second accessor. Its backup predicate admits the generator's backup names, and agrees with `_lib_leak_risk_is_backup_name` wherever that library exists (W2-A9) | #9288 · W2 | W2-A9 parity arm (a named SKIP line where the library is absent) | #9288 |
| **9288/INT-5** | organization-id comparison | A tag-header organization, a tracker binding and a resolver answer are each normalized through `resolve_org_value()` before comparison | #9288 · W2 (rule); #9289 · W5 (the guard's use) | the design's INT-5 arms, plus W5's bound-tracker arms | #9288; #9289 |
| **9288/INT-6** | shared registration files (smoke step, allowlist groups, README rows, manifest rows) | W1, W2 and W5 rows coexist; the allowlist count narrative and the `_frontmatter.py` consumer count are re-derived at each wave head | #9288 · W2, re-run at W5 | the design's INT-6 grep | #9288 |
| **9288/INT-7** (new) | D-CR-X1: resolver output | stderr carries only `RESOLVER-ERROR class=<…>`; JSON `notices` carry class strings only; `--self-test` prints arm names only. stdout's `organization_id` field is the single exception: it is the answer, read into a variable by each caller and never echoed (routed in § D&R) | #9288 · W2 | W2-X1 arm over the exit-2, exit-3 and notice fixtures; control: a resolved arm's stdout carries `org-a` | #9288 |
| **9288/INT-8** (new) | **the resolver's interface** (CLI, exit codes, strict mode, `project_portfolio(...)`, payload from stdin) | CLI: `--workspace-root`, `--root`, `--org <value>`, `--payload <file>\|-`, `--json`, `--self-test`. `--payload -` reads stdin and writes nothing to disk. Exit codes: 0 resolved · 10 neutral · 11 unassigned · 12 polluted · 13 unresolved · 14 conflicting · 15 neutral binding · 20 leak-risk; 2 usage or configuration · 3 path unresolvable. The resolver calls `project_organization(..., portfolio_id=project_portfolio(dest, root, records), strict=True)`. `project_organization()`'s positional signature is unchanged; the composer's own call stays non-strict. `project_portfolio()` equals the composer's `eff(key)` and add-organization's `portfolio_of()` at 0, 1 and 2 active portfolios | #9288 · W2 | W2-S1 arms (strict A–D; the six § 7.2 equality cells; the composer non-strict control); W2-A2 and W2-A4 arms | #9288 |
| **9287/INT-1** | `read_records` / `build` and the list grammar | Roster entries join the same tagged set; the grammar is unchanged except header line 2; W1's carry-forward invariant holds | #9287 · W3 | generator arms R-1 to R-11 (W3) | #9287 |
| **9287/INT-2** | W1's zero-record clause | D-6 amends W1 D-5: at zero records, `--apply` writes the marker, header line 2 and one `neutral` roster block; G-12 passes; `--check` is unchanged (`DENOM organizations=0 … roster-unassigned=0`, read as NOT-EVALUATED) | #9287 · W3 | W3-D6 arms Z-1, Z-2; W1's G-12 | #9287 |
| **9287/INT-3** | the exemption file's path | `localized-context-needles.txt.exempt` derives from `pmo_localized_needles`, with no new accessor (CIAC-4 untouched) | #9287 · W3 | the design's INT-3 method | #9287 |
| **9287/INT-4** | migration writes (vs closed upstream) | `add-organization.py --migrate-protection` writes one `org-field` Change per receiving head, each admitted by the harness's org-field gate; `--verify` and `--rollback` round-trip | #9287 · W3 | `test_add_organization.py` `pm1_` arms | #9287 |
| **9287/INT-5** | rung L | `.exempt` resolves to exit 20 through rung L's shared predicate | #9287 · W3 (on W2's rung) | a resolver arm on the `.exempt` name (W2-A9's name set carries it) | #9287 |
| **9287/INT-7** (amended by the DR-4 and DR-4b supplements) | D-CR-X1: the migration's output in every mode, and the generator's roster paths | No line that the migration prints names an organization id, a record path or a value. That covers the generator's roster paths, the mode's report lines, refusals and own errors, the harness preview, `--apply`'s result and failure lines, and `--verify` and `--rollback` for its run. Planned records print as labels (`organization <k>`, `record <n>`), any other file as `a file (name withheld)`, and an error as the OS's message or its class | #9287 · W3 | `preview-redact` and `run-redact` (the harness self-test, surface 15), `dr4b_run_id_modes_redacted` (surface 16), `pm1_preview_redacted` (surface 6) with the hub's unreadable-input pair (an unreadable `--map` file, and separately an unreadable flat list: each exits 2 with the fixed `--migrate-protection stopped:` line and none of the arm's eight tokens; control: the same files readable exit 0), and R-11 (surface 9) | #9287 |
| **8332/INT-1** | `core/hooks/lib/hosted-body.sh` and both hooks | **Exactly one** `hosted_body_extract` call per hook (tightened from ≥ 1). In the filing guard that call sits above the private early exit (W5-FM6), and the cross scan reads `HB_TEXT` from it. `--body-file[[:space:]]` regex extraction goes 1 → 0 per hook | #8332 · W4 (library, one call); #9289 · W5 (the hoist) | `/usr/bin/grep -c -F 'hosted_body_extract'` = 1 per hook, in W4's and W5's completion commands | #8332; #9289 |
| **8332/INT-3** | scope-seg STEP 3 order | On the public branch the SEG-004 readable-content scan runs before the SEG-002 unread check. On the bound private branch (W5) SEG-005 and SEG-006 run on readable content first; an unreadable extraction then gives SEG-002 | #8332 · W4; amended by #9289 · W5 | Stage 8 read of the STEP 3 diff; the W5-C8332 arms | #8332; #9289 |
| **8332/INT-4** | `setup-workspace.sh` co-deploy | The co-deploy blocks append after platform membership, disjoint from W1's regions | #8332 · W4 | `bash core/deploy/tests/test_refresh_hooks.sh` (Case 10) | #8332 |
| **8332/INT-5** | `deploy.sh` publish rows | Publish rows append; Check 79 Arm A closure holds | #8332 · W4, re-run at W5 | `./deploy.sh --check` Check 79 has no FAIL | #8332 |
| **9289/INT-5** | the guard and Check 85 × the resolver | Both call the resolver through 9288/INT-8's CLI (`--org` for a tracker binding), read `organization_id` into a variable, and branch on its exit code; neither re-derives a chain head | #9289 · W5 | W5's bound-tracker arms; the Check 85 self-test | #9289 |
| **9289/INT-9** | numbering | Check 85 is next-free after Check 84. Self-test group names and the four controls-register ids are re-derived at Commit 0 and at the W5 head | #9289 · W5 | Stage 8 read; `deploy.sh --check` | #9289 |
| **9289/INT-10** (new) | D-CR-X1: filing guard and Check 85 output | Over every SEG-005, SEG-006 and SEG-007 arm, the unmapped SEG-006 arms and the parity arms, the hook's stderr, warn log and block log contain neither `org-a` nor `org-b`; Check 85 names trackers by ordinal and connector id only | #9289 · W5 | W5-FM9 assertion; control: the sandbox's tagged list contains `org-b` | #9289 |
| **9289/INT-11** (new) | **the one tracker-config parser and the exact-first resolver** | `core/hooks/lib/tracker-config.sh` is the only parser of `[trackers.<id>]`. The hook and Check 85 both source it; neither keeps its own awk. Destination resolution is exact → normalized-exact → segment-bounded containment, longest match wins | #9289 · W5 | W5-CD1 parity arms (inline comment; prefix sibling; public/private sibling) run in both the hook suite and the Check 85 self-test over the same fixture strings | #9289 |
| **CIAC-1** | `block-scope-segregation.test.sh` × `--body-file` forms | as in the plan, with the method re-based (§ 6 P-CIAC): tagged PASS lines per form and destination class, with the static count kept as a floor | #8332 · W4 (public arms); #9289 · W5 (private arms) | § 6 P-CIAC | release (Stage 9 QC3.5) |
| **CIAC-2** | `block-scope-segregation.test.sh` × `gh api … --input` | as in the plan, with the method re-based (§ 6 P-CIAC) | #8332 · W4; #9289 · W5 | § 6 P-CIAC | release |
| **CIAC-3** | `extract-roster-needles.sh` | one writer: the extractor appends to no file | #9287 · W3 | plan method, unchanged | release |
| **CIAC-4** | `block-scope-segregation.sh` | the cross scan reads the list through `pmo_localized_needles`, adding no accessor | #9289 · W5 | plan method, unchanged (re-bind at Commit 0 if #9260 merged) | release |
| **CIAC-5** | the tag grammar | headers carry organization and confidence; high blocks at another organization's destination; fuzzy warns | #9286 · W1; #9287 · W3; #9289 · W5 | declared, deferred to #9286 AC-2, #9287 AC-1 and #9289 AC-2 (unchanged); 9286/INT-4 names the parser | release |

**Renames (old → new).** Each design's INT ids are local to its design; the register keys them by issue.

| Design or review | Old id | New id |
|---|---|---|
| #9286 design | INT-1, INT-2 | 9286/INT-1, 9286/INT-2 |
| #9288 design | INT-1 … INT-6 | 9288/INT-1 … 9288/INT-6 |
| #9287 design | INT-1 … INT-5 | 9287/INT-1 … 9287/INT-5 |
| #9287 design | INT-6 (roster confidences consumed as high blocks, fuzzy warns) | **CIAC-5** (the same assertion; no separate row) |
| #8332 design | INT-1 | 8332/INT-1, tightened to `= 1` |
| #8332 design | INT-2 | **CIAC-1 and CIAC-2** (no separate row) |
| #8332 design | INT-3, INT-4, INT-5 | 8332/INT-3, 8332/INT-4, 8332/INT-5 |
| #9289 design | INT-1, INT-2 | **CIAC-1, CIAC-2** |
| #9289 design | INT-3 | **CIAC-4** |
| #9289 design | INT-4 | **CIAC-5** |
| #9289 design | INT-5, INT-9 | 9289/INT-5, 9289/INT-9 |
| #9289 design | INT-6 | **9288/INT-3** (the same README assertion) |
| #9289 design | INT-7 | **9288/INT-5** (the same normalization assertion) |
| #9289 design | INT-8 | **8332/INT-1** (the extraction seam, `= 1`) |
| #9286 review (7425614330) | "INT-4" | refers to #9288's INT-4 → **9288/INT-4** |
| #9288 review (7426154616) | "INT-3" | refers to its own design's INT-3 → **9288/INT-3** |
| #8332 review (7426129904) | "INT-1 to INT-3"; "#9289's INT-8" | **8332/INT-1 … 8332/INT-3**; **8332/INT-1** |
| #9289 review (7425585743) | "#9289 INT-8"; "#8332's INT-1" | **8332/INT-1** (both) |
| new | — | 9286/INT-3, 9286/INT-4, 9288/INT-7, 9288/INT-8, 9287/INT-7, 9289/INT-10, 9289/INT-11 |

No `8332/INT-2`, `9287/INT-6` or `9289/INT-1` to `INT-4`, `INT-6` to `INT-8` row exists. Their assertions live in the CIAC rows and the rows named above.

**D-CR-X1 output assertions, one per producing card:** 9286/INT-3 (generator), 9288/INT-7 (resolver), 9287/INT-7 (migration and roster report), 9289/INT-10 (filing guard and Check 85). #8332's library prints nothing that names an organization: the hooks gain organization awareness only at W5, so 9289/INT-10 covers both hooks' W5 output.

## Risk Register

| # | Risk | Owner | Mitigation | Reversibility / Confidence |
|---|---|---|---|---|
| R1 | **Rollout order:** the generator run on unmigrated records would shrink the live guard, and the coverage check reads red until #9287's migration (an operator act after deploy) runs | Stage 5; Stage 12 hub | Disposition 1 (stop without writing; keep unowned entries; refuse a backup in a git work tree). Runbook: deploy → migration → generator `--apply` → `deploy.sh --check` (Check 84 at its committed `enforce`) → `PII_NEEDLES` re-sync. The `protection-coverage.mode` override is the operator's lever only and is never set to turn the check green. Every entry that blocks today keeps blocking | MODERATE / MEDIUM |
| R2 | `PII_NEEDLES` is a second copy the coverage check cannot read back | operator (Tier 0: CI secret write) | Disposition 2: re-sync at Stage 12; Stage 7/8 grades the CI limb against a fixture secret | CHEAP / HIGH |
| R3 | #9289 reaches XL (16) at the tool home → bundle 72.8 effective | hub → operator (Tier 2) | Resolved at Stage 5: the check home is the advisory deploy-check step (provisional Check 85); the card is XL (16 points) and the size Override is re-recorded at 52–56 raw / 67.6–72.8 effective. The reconcile recount leaves every class unchanged | CHEAP / HIGH |
| R4 | Line-range overlap with PR #9259 (`update.sh`, `setup-workspace.sh`, both process-catalog pages); Tier-S | hub (Stage 9 A6.5/A6.6) | The later merge re-baselines. If #9259 lands first, its leak-risk permission policy replaces #9286's hand-set modes | MODERATE / HIGH |
| R5 | PR #9260 edits the `[trackers.<id>]` block (+23 lines), the `pmo_localized_needles` region, the consumer list, the schema and the config reference | hub | If #9260 merges first, re-baseline #9289's template and schema edits; CIAC-4 re-binds to its `needles` member | MODERATE / MEDIUM |
| R6 | #8467 shares Check 25's needle-pass lines | hub | This release edits one Check 25 string: the WARN line that names the seeder this release deletes (Collective Review decision Q3). Check 25's needle-pass logic, its case handling, the operator exclusion resolved from config and the collision test stay with the card this row names, and a seam notice on that card records the split. | CHEAP / HIGH |
| R7 | Check 25 is case-sensitive while the hooks are not | Stage 5 (#9286) | The consumer-parity fixture's case-variant arm expects the divergence; changing Check 25's case handling is out of scope | CHEAP / HIGH |
| R8 | A fuzzy or short entry in the generated union false-blocks every commit | operator at Stage 5 (D-Q3) | Non-regression clause; any narrowing is a separate operator decision | MODERATE / MEDIUM |
| R9 | ADR-245 stays Proposed | hub (D-ADR-245) | No card relies on Accepted; hold recorded | CHEAP / HIGH |
| R10 | M5 seam: #9288 composes `compose-portfolio.py` § 8 (`organization_heads`); `readers-select-by-organization` (#9293) consumes the same core | Stage 5 (#9288) | Whichever reaches Stage 5 first designs the seam; the other composes it. AC-1 forbids a second chain-head rule | MODERATE / MEDIUM |
| R11 | #7184 is a second open hole in the filing gate (the MCP filing pattern's server segment), outside this milestone | hub (Stage 13 residual) | Recorded as residual risk; not in scope | CHEAP / HIGH |
| R12 | Version slot: three siblings compute `v6.04`; `lineage()` can read a fresh sibling tag as ORPHAN (#9354) | Stage 12 hub | Phase B3: compare the `claim-version.sh --dry-run` answer with `git ls-remote --tags origin` before the claim; on disagreement HALT, and do not hand-type | MODERATE / MEDIUM |
| R13 | `core/governance/OPERATIONS.md` (#9287, conditional) is Tier-0 floored | operator | If the condition fires: split the row, operator-executed | CHEAP / HIGH |
| R14 | `count-structure-baseline.txt` can change outside the FCM (v6.02 DEV-8/DEV-9) | Stage 6 | Conditional row; promote at the commit that moves it | CHEAP / HIGH |
| R15 | The workspace allowlist rows for `add-organization.py` and `migration-harness.py` are operator-instance | Stage 6 | Re-read the live file before any limb runs either tool (D-Allowlist) | CHEAP / HIGH |
| R16 | Hook-library allowlist companion: 0 of 5 precedent | Stage 5 (#8332) | Confirm whether the obligation binds; add the row if it does | CHEAP / MEDIUM |
| R17 | #9289's use of #9288's resolver is unstated in its body | Stage 5 (#9289) | Name the resolver's role before the design locks | CHEAP / MEDIUM |
| R18 | **Rollback is not git-only:** the generated list, migrated records, exemption list, live tracker bindings and CI secret are instance state | Stage 12 / operator | Rollback Strategy | EXPENSIVE / MEDIUM |

## Cross-Issue Acceptance Criteria

**Cross-Issue Acceptance Criteria**
- [ ] **CIAC-1 (#8332 × #9289 on `core/hooks/tests/block-scope-segregation.test.sh`):** the filing guard's planted-filing fixture posts through every `--body-file` form #8332's extraction reads (quoted and variable-bearing), on both a private and a public destination. *Method:* declared, verification deferred to the `core/hooks/tests/block-scope-segregation.test.sh` arms tagged `[form:body-file-quoted]` and `[form:body-file-var]`: in one run of the suite, each form has at least one PASS line tagged `[dest:private]` and one tagged `[dest:public]`, 4 or more in all. *Graded at Stage 9 QC3.5 on the merged PR.* Floor, kept as a control: `grep -c -F "body-file" core/hooks/tests/block-scope-segregation.test.sh` at least 4. Baseline 0 tagged PASS lines at `e31cdd9ea`.
- [ ] **CIAC-2 (#8332 × #9289 on `core/hooks/tests/block-scope-segregation.test.sh`):** the same fixture posts through `gh api … --input <file>` on both destination classes, a form neither hook extracts today. *Method:* declared, verification deferred to the `core/hooks/tests/block-scope-segregation.test.sh` arms tagged `[form:gh-api-input]`: in one run of the suite, at least one PASS line tagged `[dest:private]` and one tagged `[dest:public]`. *Graded at Stage 9 QC3.5 on the merged PR.* Floor, kept as a control: `grep -c -F "gh api" core/hooks/tests/block-scope-segregation.test.sh` at least 2. Baseline 0 tagged PASS lines at `e31cdd9ea`.
- [ ] **CIAC-3 (#9286 × #9287 on `core/deploy/extract-roster-needles.sh`):** one writer. The roster extractor no longer appends to any file, so roster names reach the tagged list only through the generator. *Method:* `grep -c -F ">>" core/deploy/extract-roster-needles.sh` expect 0. *Graded at Stage 9 QC3.5 on the merged PR.* Control (same instrument, same target): `grep -c -F "roster" core/deploy/extract-roster-needles.sh` returned 15 at `818257e27`, and the subject returned 1 there (line 62).
- [ ] **CIAC-4 (#9286 × #9289 on `core/hooks/block-scope-segregation.sh`):** the filing guard's per-organization cross scan reads the generated list through the existing accessor and adds none. *Method:* `grep -c -F "pmo_localized_needles" core/hooks/block-scope-segregation.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.* Baseline 3. Re-bind to PR #9260's leak-risk `needles` member at Commit 0 if #9260 has merged.
- [ ] **CIAC-5 (#9286 × #9287 × #9289 on the tag grammar):** the generated list's whole-line `#` tag headers carry the organization and the confidence that #9287's migration writes and #9289's tiering reads: high confidence blocks at another organization's destination, fuzzy warns. *Method:* declared, verification deferred to #9286 AC-2, #9287 AC-1 and #9289 AC-2. *Graded at Stage 9 QC3.5 on the merged PR.*

Lint record at Engineering Commit 0 (`bash release/tools/verify-release-plan.sh --ciac-lint` on this file, rc 0): `CIAC-LINT-SUMMARY	declared=5	parsed=5	clean=2	declared-deferral=3	flagged=0` — CIAC-1 and CIAC-2 read `DECLARED` after the § 6 re-base; the Stage-4 read was clean=4, declared-deferral=1.

## Tier-A Activated Design Artifacts

| Artifact path | Flow class | Trigger | Activation tier | G-CL6 obligation |
|---|---|---|---|---|
| `docs/organizations.md` § Protection, the data-flow table | Data flow | the needle list's output format (the tag grammar) changes and two or more consumers read it. W1 writes the table: one writer (`core/deploy/generate-protection-needles.py`) → the needle list → six readers (commit hook, push guard, CI job, tracker-filing guard, Check 25 needle pass, intake-desk scan), and the CI copy `PII_NEEDLES`, re-synced by the operator. W3 appends three producer rows: the people roster, the `.exempt` file, and the flat list through `--migrate-protection` | A NEW (W1; W3 extends it in the same release) | at Stage 13, confirm the writer, the six readers, the CI copy and the three producer rows match what shipped |
| `core/standards/gh-api-convention.md` § 2.2, the hosted-body posting-forms table | Data flow | the posting-form contract has two producers (the gh CLI forms and the `gh api` payload) and two consumers (the path-leak hook and the filing guard). W4 embeds the table, with a "not reached" row for the declared residuals | A NEW (W4; embedded in an existing standard) | at Stage 13, confirm the forms and the "not reached" row match `core/hooks/lib/hosted-body.sh` |

## Verification Plan

18 ACs, read at the A0 body revisions. Dispositions 1–3 amend #9286 AC-1 to AC-4 in place (count unchanged); re-read those rows once the hub applies them. The reconciliation addendum (§ 7) replaces four rows' tails — #9289 AC-2, #9287 AC-2, #8332 AC-3 and #9286 AC-3 — and changes no criterion's text; the generator-test placeholder in #9286 AC-1 is promoted to its pinned path at Commit 0.

### Per-Issue Verification

`ac_baseline: { #9286: 4, #9287: 4, #9288: 3, #9289: 3, #8332: 4, read_at: 818257e27 }`

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #9286 | AC-1 | declared, verification deferred to the generator test (`core/deploy/tests/test_generate_protection_needles.py`, pinned at Stage 5): built-from-`protection` and single-writer arms, plus the disposition-1 arms (unmigrated stop, refused backup, unowned entry kept) | all arms PASS in `release-tooling-smoke.yml` |
| #9286 | AC-2 | declared, verification deferred to the consumer-parity fixture over the six readers (commit hook, push guard, CI job, tracker-filing guard, Check 25 needle pass, intake-desk declared-names scan) with synthetic needles and its case-variant arm; the CI limb runs against a fixture secret | the planted needle blocks at all six. The case variant is flagged by five and not by Check 25 · control: the unplanted fixture → 0 findings at all six |
| #9286 | AC-3 | declared, verification deferred to the generator test's AC-3 fixtures (built in-test: an organization with no entry, active, closed and archived; a list one write stale) and the deploy.sh self-test group PC (PC-0 to PC-10, over the real generator: the committed-`enforce` tail, and PC-9's `warn` tail) | the generator's `--check` exits non-zero on both fixtures, whatever the mode; Check 84 at the committed `enforce` prints a FAIL row and adds to ISSUES; under `warn` (PC-9) it prints one WARN line and one warn-log row and leaves ISSUES unchanged · control: a covered, fresh fixture exits 0 and Check 84 prints PASS |
| #9286 | AC-4 | declared, verification deferred to the generator test's lifecycle arm (closed and, per disposition 3, archived organizations) | their entries are present after regeneration; control: an active organization's entries present |
| #9287 | AC-1 | declared, verification deferred to `core/deploy/tools/tests/test_add_organization.py` migration-mode arms (dry-run, apply, verify on a fixture; unowned entry reported and kept) | PASS in the existing `release-tooling-smoke.yml` step |
| #9287 | AC-2 | `grep -c -F ">>" core/deploy/extract-roster-needles.sh` expect 0 [READER-GRADED — the generator test's roster arms: an entry whose person_id has a Person record takes that record's key, and its owner_org_hint is not used (a differing hint is reported as CONFLICT; an unkeyed record gives neutral) (R-3 ii, iii); an entry with no Person record and a valid owner_org_hint takes the hint (R-3 i); a hint of neutral or the placeholder `unknown` is not used (R-3 iv, v); entries the generator cannot attribute are counted as roster-unassigned and written to the neutral block (R-9); the roster template documents the hint as an operator hint that never satisfies schema § 3.0d] | 0 (baseline 1) · control: `grep -c -F "roster" core/deploy/extract-roster-needles.sh` → 15 at baseline, non-zero after |
| #9287 | AC-3 | declared, verification deferred to the guard fixture (synthetic names): a common-word name with an exemption, and a paired must-flag name | common-word → 0 findings · control: the must-flag name → blocks |
| #9287 | AC-4 | declared, verification deferred to the Stage-8 read of the extractor's header and `core/disciplines/people-coverage-graph.md` § 3.3 | both state: a needle hit blocks once installed; the mode dial governs only a missing or empty list |
| #9288 | AC-1 | declared, verification deferred to the resolver test's order arm (each rung decides on a path no earlier rung claims), its four same-path precedence arms (leak-risk over owned_paths, leak-risk over the project chain, owned_paths over an unkeyed chain, an unreadable chain reported over owned_paths; F1) and its conflict arms: owned_paths against the chain, and the project chain against a key the record carries (`chain_vs_carried_key`: 14 at rung `project-chain+frontmatter` for a key in the file and for one in the payload, with a matching-key and a no-key control; F1, the operator's F-04 Option A); and a read that the resolver defines no chain-head function and calls `lib-instance-path.sh` for nothing organizational | PASS; `def organization_heads` stays at 1 in `compose-portfolio.py` |
| #9288 | AC-2 | declared, verification deferred to the resolver test's exit-code arms: resolved, neutral, unkeyed, and unreadable (polluted, unresolved, conflicting, including conflicting at the project-chain rung, `chain_vs_carried_key`; F1); unkeyed at two or more organizations, at the frontmatter rung (`classes`) and at the project-chain rung (`unkeyed_project_chain`, with a one-organization control reading inert; F1) | distinct codes; unkeyed at two or more is unassigned, never neutral |
| #9288 | AC-3 | declared, verification deferred to the resolver test's fixture classes, including an organization's handoff and knowledge home and the leak-risk homes as a class, built in-test | every class arm PASS; no fixture file committed for the resolver |
| #9289 | AC-1 | declared, verification deferred to the template read and the filing-guard arm with a bound tracker | the binding is present in the template; the bound tracker routes; unbound with two or more active organizations fails closed (Stage-5 confirm) |
| #9289 | AC-2 | declared, verification deferred to `core/hooks/tests/block-scope-segregation.test.sh`: the planted-filing arms (3 posting forms × private and public, tagged per CIAC-1 and CIAC-2); the tiering arms on org-a's bound private destination at two organizations, run under `enforce` and under `warn`; the public twins of the tiering arms; the shared-needle arm | private, an org-b high entry: exit 2 (SEG-005) under both modes; private, an org-b fuzzy entry: exit 2 (SEG-006) under `enforce`, exit 0 with one warn-log row under `warn`; public twins: exit 2 (SEG-004) for both entries; shared needle → 0 cross findings · control: the same needle in one organization's set only → a finding |
| #9289 | AC-3 | declared, verification deferred to the config-time check's test (home pinned at Stage 5) | disallowed connector → warning; an organization with no `policy` → one warning per run plus each connector unchecked; exit never blocks |
| #8332 | AC-1 | declared, verification deferred to both hook suites, one arm per posting form (quoted `--body-file`, variable operand, `gh api --input`), run by the `hook-tests` job | each form → a finding in each hook |
| #8332 | AC-2 | declared, verification deferred to the `block-gh-path-leak.test.sh` arm: a clean body file under a home path | 0 findings · control: the same arm with a home path inside the body → finding |
| #8332 | AC-3 | declared, verification deferred to the existing unquoted literal `--body-file` arm of `core/hooks/tests/block-gh-path-leak.test.sh`, byte-unchanged, and the whole suite passing in the hook-tests job; floor: `grep -c -F "body-file" core/hooks/tests/block-gh-path-leak.test.sh` at least 11 | the arm passes unchanged and the suite reports `FAIL: 0`; the floor reads at least 11 (baseline 11; at least 15 after W4) |
| #8332 | AC-4 | `grep -c -F "core/hooks/lib/" .github/workflows/operator-memory-ref.yml` at least 1 [READER-GRADED — the path-leak hook flags a synthetic pasted memory-index line, through the same library] | 1 or more (baseline 0; control `core/` → 1) |

**Pre-change verifier run** (`verify-release-plan.sh --format=md`, at `818257e27`): 18 per-issue rows parsed; 16 declared-deferred SKIP. The 5 FAILs are the expected baseline RED (#9287 AC-2, #8332 AC-4, CIAC-1, CIAC-2, CIAC-3); CIAC-4 PASS; #8332 AC-3 reads partial-execution (grep limb PASS at 11, reader limb by design).

**Commit-0 verifier run** (`verify-release-plan.sh --format=md --stage4-comment <the Stage-4 comment>` on this file, at `e31cdd9ea` before the Commit-0 commit): 18 per-issue rows parsed; 5 PASS / 12 FAIL / 20 SKIP / 0 UNRUNNABLE / 0 ERROR over 37 records. The FAILs are the expected pre-build state: #9287 AC-2, #8332 AC-4 and CIAC-3 (the Stage-4 baseline RED), and 9 FCM ADD rows not yet delivered on an empty range. CIAC-1 and CIAC-2 now read declared-deferred; CIAC-4 PASS; the provenance family (coverage, presence, grammar, and the delta against the Stage-4 comment) PASS. FCM coverage: declared=92, interpreted=89, uninterpreted=3 (the root-level `install.sh`, `update.sh` and `.gitignore`, the documented SKIP disclosure), 0 pathless.

**Release-level verification:** `bash core/deploy/deploy.sh --check` — the hook-registry index is fresh after both fragment edits, Check 9 mirror parity holds, and Check 7 package digests hold if intake-desk is edited.

## Delivery Strategy

- **Topology:** D-C **SINGLE** (hub-injected): branch `release/organization-protection-and-placement` cut at Commit 0; one PR, draft from Stage 6.
- **Issue References:** the PR body's Issue References block alone carries the closing keyword for #9286, #9287, #9288, #9289 and #8332; everywhere else (body prose, commits, this plan) a card is only referenced. Any card the merge leaves open: "mark #N as closed at Stage 13".
- **Posture:** P0, five serial waves. No force-push of any form on the shared branch, so `origin/main` is merged in (never rebased) at Stage 9 entry if a roster sibling has merged.
- **Merge:** plain merge at Stage 12 after the Stage 9 GO, never `--admin`.

## Rollback Strategy

- **Code (all five cards):** revert the merge commit. The release tag stays as the claim record (tag retention). CHEAP.
- **Instance state (operator acts):** restore the needle list from its 0600 backup (#9286); roll back migrated records with the migration harness's verify-and-rollback, not git (#9287); remove any live `[trackers.<id>]` binding (#9289); re-sync `PII_NEEDLES` to the pre-release list. MODERATE.

## Quota Budget

**Verdict:** WARN [ASSUMPTION – CONFIRM] — usage-window basis **UNSTATED**, so the conservative default applies; no draw percentage is synthesized (`quota-budget-protocol.md` § 6.1)
**Parallel-eligible spokes per parallel stage (from the A2 Stage Applicability Matrix):** Stage 5: 5 · Stage 7: 5 · Stage 8: 5
**Per-spoke cost estimate:** size-bucket ordinal band (heuristic): #9286 XL → highest; four L → moderate to high
**Assumed/stated remaining usage-window envelope:** unstated at hub start → conservative default
**Estimated cumulative draw % (worst parallel batch):** not synthesized (basis UNSTATED). The worst batch is any of Stage 5, 7 or 8: 1 highest-band and 4 moderate-to-high spokes
**Routing:** WARN → window-aware launch timing plus a split batch. Recommend sub-waves of at most 2 (the Checkpoint B `W_max` under an UNSTATED basis), leading with #9286 alone
**Note:** Checkpoint B re-validates at every `Agent`-tool launch — wave or singleton, every stage (runtime, load-bearing) — with PROCEED/SERIALIZE/DEFER/REDUCE-scope for a wave and PROCEED/DEFER for a singleton; STAGGER is a secondary rate-limit-only defense, not a usage-window mitigation. Checkpoint B also gates on a **second axis** the fields above deliberately do not carry — the host-API quota (`core`/`graphql` pools), read at runtime and combined DEFER-dominant per `quota-budget-protocol.md` § 4.3b. Checkpoint A stays usage-window-only: a plan-time pool reading has no predictive value at Engineering time (§ 3.1). Bands + cumulative-draw budget + the host-API floor are `[CALIBRATE-AFTER-3]` MEDIUM.

## Release Class declaration

**Proposed: `cross-cutting`** (multiplier 1.3).
- **Trigger (c):** four in-bundle compositional edges, at or above the threshold of three.
- **Trigger (b):** novel also fires (D-RB, D-SZ, D-Q3 and the Stage-5 pins); cross-cutting wins on precedence.
- **Posture:** engagement density **Tight** · Stage 9 review depth **Deep** · Stage 5 activation bias **ALL** · Stage 13 outcome window **30 days**.
- Matches the milestone's `Class: cross-cutting` → **no class change**. The hub-injected `novel` (1.15) default is contradicted (T2-2); sizing uses 1.3.

domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-04, domain: security }

**Domain classification rationale:** Form X (all internal platform artifacts). The dominant surface is leak-protection controls on a trust boundary: the two filing and leak hooks, the protection-list generator feeding six readers, the fail-closed coverage check and the cross-organization filing scan. Guide: `core/standards/domain-best-practices/security.md`. Secondary: `software` (new tools and tests), `data` (organization-record resolution, roster ownership).

## Operator Decisions (D-Gate Block, Stage 4)

### D-ReleaseClass: Which Release Class does this release run under?
**Gate input:** this plan's classification (above) and the milestone's declared class.
**Pre-decided (if applicable):** the milestone description declares `Class: cross-cutting` (Stage 3).
**Gate decision:** (A) cross-cutting [RECOMMENDED] · (B) novel · (C) another class with rationale.
**Blocks:** Stage 9 review depth; Stage 13 outcome window.
**Upstream compatibility:** N/A — this D-decision does not modify skill-authoring surface. Upstream compatibility check does not apply.
**Reversibility / Confidence:** CHEAP / HIGH

### D-C: Branch topology
**Pre-decided (if applicable):** SINGLE, as injected by the hub (one milestone branch, one PR). **Upstream compatibility:** N/A — this D-decision does not modify skill-authoring surface. **Reversibility / Confidence:** CHEAP / HIGH

### D-Concurrency Posture: What Stage-6 parallelism posture?
**Gate input:** 15 shared paths, 5 of them three-way; SINGLE topology; five waves; #9289 integrates three upstreams; #8332 → #9289 ordering is an operator decision.
**Gate decision:** (A) P0 fully serial [RECOMMENDED] · (B) a non-serial posture for the #9286 and #9288 pair only.
**Blocks:** Stage 6 dispatch.
**Upstream compatibility:** N/A — this D-decision does not modify skill-authoring surface. Upstream compatibility check does not apply.
**Reversibility / Confidence:** CHEAP / HIGH

### D-Version (recorded determination — not a question)
- **Authoritative read:** `git ls-remote --tags origin 'refs/tags/v*'` returned 494 lines. The highest tag is `v6.03` (Release published 2026-12-04T14:26:09Z, not draft). `v6.04` and `v7*` are absent (control: `v6.03` → 2 lines, tag plus peeled). The spoke is read-only, so it made no local fetch.
- **Bump-class:** **minor** — protocol text, new deploy tools and hook behaviour; no new skill, no new governance file. Precedent: v6.02 and v6.03 were minor.
- **Allocator:** `release/tools/claim-version.sh --sha 818257e27 --bump minor --dry-run` → **v6.04** (rc 0). The `--bump major` control → v7.00.
- **Conditional floor:** if Stage 5 settles the intake-desk row of #9289 by altering its routing logic (skill processing logic), the bump-class becomes major and the floor becomes **v7.00**. Re-render this line at Commit 0.
- **Re-verification rungs:** Engineering Commit 0 (both halves; `--verify-stamp organization-protection-and-placement` after the plan file is written); Stage 9 A6.6; the Stage-12 atomic claim.
- **Contention:** the three siblings recompute v6.04 (roster). Carry #9354's `lineage()` ORPHAN reading as a Stage-12 risk (R12).

**D-NEW-1** was rendered by the operator at 16:50Z, option (A): #8332 is appended to the `Override (G3-12 P3)` line. The hub applies it after this comment. It is recorded, not re-opened.

**Re-rendered at Commit 0 (D-Version):** the provisional `v6.04` above was claimed by PR #9258's merge; the rule-computed next-free is now `v6.05` (§ Commit-0 Version Re-Verify Record). The conditional major floor did not fire (§ Header, Bump Class).

## Operator Decisions and hub determinations — rendered

Each operator answer is quoted verbatim from its Decision Recorded comment. Hub determinations were made under the operator's kickoff authorization: "Stop for me only at Stage 9 GO and Stage 12 Execute; drive everything else to done."

### Readiness (Mode R) and Stage 4 — on #9417 (7417618312, 7418046212, 7421741602)

| ID | Question | Answer, quoted | What it binds |
|---|---|---|---|
| D-RB | The search recount puts the bundle above the G3-15 ceiling | "Keep whole, honest size" — a choice-delta: the hub had recommended a split by capability | All cards stay in this milestone; an `Override (G3-15)` line sits in the milestone Deviation log |
| D-SZ.1 | #9286 reads XL by search even with its pins | "Relabel, one pin (Recommended)" | #9286 is one XL card (16 points), kept as one under G3-09; #9287's migration producer is pinned as a mode on the add-organization tool, so it stays L; #8332 is `size:L` |
| D-SZ.2 | #9286, #9287, #9288 and #9289 each list five or more Affected Files (G3-12 P3) | "Keep each as one card (Recommended)" | Each card's files are the delivery limbs of one capability; an `Override (G3-12 P3)` line |
| D-NEW-1 | Whether #8332 joins the kept-as-one Override | "Same as the others (Recommended)" | #8332 is appended to the `Override (G3-12 P3)` line |
| D-1a | #9286's size pin | "Pin it at L (Recommended)" | Three design pins in #9286's body; the size claim was later superseded by D-SZ.1, and the pins stand |
| D-PV | All cards cite only corpus evidence | "Yes, observed in my deployment" | The operator confirmed the need is observed in their own deployment; nothing else about it is public |
| D-Q2 | #8332's hosted-body extraction defect sits under #9289's filing-guard scan | "Fold #8332 into M3 (Recommended)" | #8332 joins this milestone and lands in the same PR as #9289, its extraction fix first (W4 before W5); #9289's planted-filing fixture covers a quoted and a variable `--body-file` and `--input`, each on a private and a public destination |
| D-Q3 | The tag grammar and Check 25's place among the readers were unstated | "Write the rules now (Recommended)" | Whole-line `#` header tags; a consumer-parity fixture over all six readers with a case-variant arm; non-regression (every entry that blocks at commit today keeps blocking); narrowing fuzzy entries is a separate operator decision; the generated list is a leak-risk surface |
| T2-1 | #9289's check home | "Let Stage 5 decide" — a choice-delta: the plan and the hub had recommended pinning the deploy-check home | Stage 5 picks the home; settled by S5-SIZE below |
| D-Plan | The Stage-4 plan | Approved for execution, recorded under the kickoff authorization | This file |

**Hub determinations at this gate:** D-ADR-245 (ADR-245 stays `Proposed`; no card relies on it being Accepted); D-Allowlist (the live workspace script-execution allowlist carries rows for `add-organization.py` and `migration-harness.py`; Stage 6 re-reads it before any limb runs either tool); D-Class (cross-cutting, 1.3, as the milestone declares; the planning brief's "novel" line was corrected); D-Version (`v6.04` recorded at Stage 4, re-rendered to `v6.05` at Commit 0); D-Adjust (the plan's Card Adjustments applied in one read-modify-write pass per card before Stage 5, each read back); D-T0 (T0-1 and T0-2 logged as operator acts); D-Probe (the G3-12 P3 file-count regex is a broken probe, carried to Stage 13).

### Stage 5 size — on #9427 (7424868253)

| ID | Question | Answer, quoted | What it binds |
|---|---|---|---|
| S5-SIZE | By search #9289 touches 22 tracked files at home (a), above the XL threshold; the bundle moves to 56 raw / 72.8 effective, outside the recorded G3-15 Override | "Keep whole, XL (Recommended)" | #9289 is `size:XL`; the milestone reads 52–56 raw / 67.6–72.8 effective, with the G3-15 Override re-recorded at Stage 5 and #9289 added to the G3-09 line; #9289's AC1 assumption reads "two or more organizations exist (chain heads in any lifecycle state, schema § 3.0d)" |

**Hub determinations at this gate:** #9289's check home is home (a), an advisory step in the existing deploy check (provisional Check 85, `tracker-organization-policy`); #8332's D1 is built as Option A at Stage 6 and carried to the Stage 9 briefing for ratification (Option B would add an ADR and take #8332 to XL, so it would go back to the operator first).

### Collective Review — on #9417 (7426284474)

**Scope-lock (operator):** the five cards as planned, amended by the decisions below, with no membership change. The Stage-5 size Override stands at 52–56 raw / 67.6–72.8 effective; a size-class move or a split trigger goes back to the operator before Stage 6. The designs were written against `818257e27`; the reconcile re-baselined every design to `e31cdd9ea`.

| ID | Question | Answer, quoted | What it binds |
|---|---|---|---|
| D-CR-Q1 | Check 84's posture in `deploy.sh --check` | "Enforce, with override (Recommended)" | Check 84 ships committed `enforce` and reads a per-workspace `protection-coverage.mode` override (the Check 47 committed-posture precedent). The generator's exit code, which carries AC-3, is unchanged. The override is the operator's lever only: the hub never sets it to turn a check green |
| D-CR-Q2 | What `allowed_connector_ids` names | "All connectors, check trackers (Recommended)" | Schema § 3.20 defines one connector-id set: the tracker `platform` values as they are, plus the non-tracker connectors (Confluence, Drive, SharePoint, Smartsheet). Check 85 checks the tracker-bound connectors in this release; checking the others is a Stage 9 follow-up candidate |
| D-CR-Q3 | How much of #8467's recorded fix scope this release carries | "Keep what designs took (Recommended)" | #9287 keeps the 5-character floor, the skipped-value report and the operator exclusion through the Person record. #8467 keeps the exclusion resolved from operator config and the collision test. The one Check 25 WARN-string reword in #9286 Change 3(d) stays, because the string names a seeder this release deletes. Risk R6 and the non-scope row are amended (§ Risk Register; § Release-wide explicit non-scope) |

**Hub determinations (in-card, applied through the addendum):**

| ID | Card | What it binds |
|---|---|---|
| D-CR-9286 | #9286 | An id-free `INPUT-FAILURE class=` token on the exit-3 path, with arms C-5 and PC-8. The parity fixture sandboxes the hook's install layout, and G-0 asserts the anchored path. The `neutral` block keeps `confidence=high`, restated as a fail-safe default. A backup only when a write would lose information, and pruning documented. Check 84's mode switch per D-CR-Q1 |
| D-CR-9288 | #9288 | The published helper gains a strict mode: a polluted `portfolio_id` reads as polluted (exit 12), never falling through to the project's own key. A `portfolio_id` naming no record has a stated, arm-pinned answer. A project with no key takes the one active portfolio (contract § 7.2) through a `project_portfolio(...)` helper; `project_organization()`'s signature is unchanged. Step 6 derives from a declared class table. `--org` validates at every organization count. One backup predicate. The payload is read from stdin |
| D-CR-9287 | #9287 | At zero Organization records `--apply` still writes the roster names into a `neutral` block (D-6, amending #9286 D-5). A `roster-unassigned=<u>` count joins the DENOM row and is surfaced by TE-1. The roster-level owner key becomes a roster-native owner hint that never satisfies schema § 3.0d; a Person record's key always wins. The tracked example exemption file carries a synthetic placeholder line |
| D-CR-9289 | #9289 | A count disagreement reads as count-unknown. One tracker-config parser and an exact-first destination resolver, shared by the hook and Check 85. Containment overlaps are demoted to shared. The every-organization scan runs on the unmapped branch, with the field union named as a residual. No organization id in reasons or in Check 85 output. The single extraction call is hoisted above the private exit. The deployed resolver's `--self-test` runs at install and refresh. Connector ids per D-CR-Q2 |
| D-CR-8332 | #8332 | The library's error model under `set -e` cannot skip the hook's fail-closed trap. Source identity is kept from extraction to the verdict, so a here-document cannot mark unread operands as read. Both carry into #9289's SEG-002, SEG-005 and SEG-006 arms. The card stays L |
| D-CR-X1 | all | No organization id in any command output, warn-log row or reason string, with an output assertion in each producing card (9286/INT-3, 9288/INT-7, 9287/INT-7, 9289/INT-10) |
| D-CR-X2 | all | The reconcile checks the 5-character floor against the settled non-regression rule (entries in the list today keep blocking; a new name under 5 characters is not added) and states it in the docs |

### Reconciliation addendum routings — on #9423 (7428719305)

| ID | Question | Answer, quoted | What it binds |
|---|---|---|---|
| D-REC-DR2 | Add the two files #9289's design did not list: the shared tracker-config parser library and the field-list line in `core/standards/depersonalization-spec.md` § 1.4 | "Add both (Recommended)" | `core/hooks/lib/tracker-config.sh` and the § 1.4 line join W5's change list; #9289 reads 25 surfaces, still XL; the bundle stays 56 raw |
| D-REC-DR4 | The protection migration's dry-run preview prints organization ids, against D-CR-X1 | First answered "Accept, follow-up (Recommended)", then replaced by the operator's direct instruction: "Instead of follow up fix in this hub" — a choice-delta: the hub had recommended the residual | Option (B): the fix lands in this release. The migration harness (`core/deploy/tools/migration-harness.py`) joins #9287's change list, and the preview `--migrate-protection` prints names no organization id and no moved value; the design text comes from an addendum supplement posted before W3; no follow-up is filed. #9287 reads 15 (the L ceiling); with the shared conditional it would read 16 (XL), and the bundle 64 raw / 83.2 effective. The hub re-reads #9287's count at W3 and records the class and the Override there |

**Covered by the Collective Review answers (no new question):** DR-1 — #9286 gains `core/deploy/tests/test_warn_log_json_escape.sh`; D-CR-Q1's option stated the A7 pin moving 12 → 13, and the hub read the pin as 12 at `e31cdd9ea`; #9286 reads 18 surfaces, still XL. DR-2's schema row — D-CR-Q2's option stated that #9289 grows by one schema row.

**Hub confirmations (readings of hub determinations; no scope change):** DR-3 — D-CR-X1 covers diagnostics (stderr, reason strings, notices, warn-log rows, reports), not the resolver's machine answer on stdout, which callers read into a variable. DR-5 — the every-organization scan runs where trackers are configured and two or more organizations exist; an install with no tracker configured is unchanged. DR-6 — #9287 AC-2's text is unchanged; its operative clause binds where a Person record exists, and the § Verification Plan row grades both halves and the precedence. DR-7 — one backup rule with two implementations, pinned byte-for-byte by a parity arm (W2-A9). DR-8, DR-12, DR-13 and DR-14 are accepted as the addendum states them; DR-13 keeps `MERGE-ORDER-9259-FIRST` conditional.

### Stage 6 hub determinations

| ID | Source | Determination | What it binds |
|---|---|---|---|
| D-S6-9259 | the hub's routing after W4, as DEV-63 records it | PR #9259's merge into the release branch and its seven conflicts run as a separate rebase wave, W4b, not inside W5 | W4b met DR-13's merge-order condition and built design Change 20 (DEV-64); the W4b evidence records the resolution |
| D-S6-W4B-1 | #9432 (7436437338) | W1-R10 item 5 reads as (b): the generator keeps its own 0600 creation, and #9259's leak-risk policy also governs those files at rest | No code change. DEV-66 is settled |
| D-S6-W5-1 | #9432 (7436437338) | The intake-desk fact 3 edit (FCM row 8) carries no major-version floor; the `pmo-skill-editor` session picks the bump by its own rule for a descriptive edit | The field stays `v5.14` in the fact 3 commit and binds at the Stage-12 claim (DEV-76) |
| D-S6-W5-2 | #9432 (7436437338) | The skill edit runs in a `pmo-skill-editor` session the spoke opens (Mode A, Targeted edit); the spoke rebuilds the intake-desk package and runs Check 7 and Check 10 | No other W5 file needs a skill-editor session |
| D-S6-W5-3 | #9432 (7440800607) | FM-8 as the operator answered it ("Install the schema too"): the schema is published into the same hooks `lib/` directory as the resolver wherever the resolver is published; the resolver reads it from its repo path first, then from beside itself, and fails the ownership-table arm when neither exists; the publish row, the co-deploy block and the CI layout entry go in files W5 already edits; Check 79's closure and byte-parity arms and the mirror in `test_refresh_hooks.sh` include the schema | Built at W5b (DEV-79). DEV-74 is settled |
| D-S6-W5B-1 | #9432 (7441930482) | `origin/main` is merged into the release branch before Stage 7. `main` had moved three commits to `221e9651e`, the v6.05 Stage 12 chore, which changes release-corpus files only. Stage 7's branch-freshness assertion (S7-I04) treats a base commit unreachable from the head as a Blocker, and its remedy is a merge, never a rebase | The hub's merge commit `065e2b297` (signed, one noreply trailer) changes only `release/releases/RELEASE_LOG.md` and the v6.05 plan. `assert_branch_fresh.py` reads PASS at `065e2b297`; its control FAILs at `f86eff2a5` and names the three commits. The push cancelled the CI runs queued at `f86eff2a5`, so the required jobs re-ran at `065e2b297`, the head Stage 7 reviewed |

### Stage 7 operator decision

Relayed by the hub in D-S7-H01-9; #9288's Dev Testing finding F-04 (#9434, 7443546049) found that the design gives no disposition for the project chain against a key the record carries.

| ID | Decision | What it binds |
|---|---|---|
| F-04 | F-04 (Stage 7, #9288): the project chain against a carried key is a conflict, exit 14, rung `project-chain+frontmatter` — operator, 2026-12-05, Option A | Built at F1 (`e240fef20`, DEV-84). Where the project chain names an organization and no owned folder decides, an owner key the record carries, in its file or in the payload, that names another organization answers `unreadable`, reason `conflicting`, exit 14; a matching key, or no key, keeps the `project-chain` answer. An unkeyed chain still answers 11, and the owned-folder branches are unchanged. The suite arm `chain_vs_carried_key` pins it |

### Stage-4 Recommendations — disposition at Commit 0

The Stage-4 plan's Card Adjustments 1 to 12 (carried dispositions 1–8, the milestone Parallelization-Map amendments 9a to 9g, and the conditional Affected-Files lines 10 to 12) were applied by the hub before Stage 5 (D-Adjust), each read back. T2-1 was answered "Let Stage 5 decide" and settled by S5-SIZE; T2-2 was corrected (D-Class). T0-1 (`core/governance/OPERATIONS.md`, operator-applied) and T0-2 (the `PII_NEEDLES` re-sync at Stage 12) are logged operator acts. The drift-lane completion conditions are the designs' completion commands; W1's is run and recorded in § Verification Evidence.

## Stage 9 briefing lines (the addendum's § 11)

The record's "Recorded for the Stage 9 briefing" items, restated against the reconciled text.

1. **#8332 D1, Option A, for ratification.** Option A (the unread-operand posture: an operand the library cannot read gives the path-leak hook a mode-coupled `INPUT-NOT-EVALUATED`, and gives the scope-segregation hook SEG-002 after the readable content is scanned; under the shipped `warn` defaults both only report) is built at W4 as designed, with W4-PR1's error model and W4-FM1's source identity.
   - **Cost note (#9472 CD-1, review 7426129904):** the review's counter-design is not adopted. Its cost argument goes to the operator here, as the record directs.
   - **Reach note (#9473 FM-6, review 7425585743):** under W5-FM6 the one extraction call is hoisted above the private exit, so Option A's fail-closed posture also reaches the bound private branch at two or more organizations (SEG-002 there). Installs with one organization or none take today's exits.
2. **The operator edit of `core/governance/OPERATIONS.md`** (#9425 Change 14). Tier 0: the operator applies the design's exact text; no W-spoke edits the file (W3 block, Change 14 row; plan R13).
3. **Follow-up candidates** (filed only if they pass the Stage 9 filing threshold):
   - **#9425 F-8, Person names as a protection source:** Person `full_name` / `aliases[]` would widen the list's population. `follow-up: privacy · feature`.
   - **The non-tracker connector check (D-CR-Q2):** Check 85 checks tracker-bound connector ids in this release; `confluence`, `gdrive`, `sharepoint` and `smartsheet` are in the § 3.20 set (W5-Q2) but no check reads them. `follow-up: privacy · feature` [RECOMMENDED tag; the record names none].
   - **#9472's gate-family gaps:** the hosted-body hooks do not cover `gh issue|pr edit` or `gh release create --notes`. `follow-up: privacy · feature`.
   - **D10, the declared hook-reader residuals (the #8332 design's D10, which it tags `follow-up: security`):** a word producing `gh` by expansion; here-document misattribution when several invocations share one command; env vars other than `HOME`; `$'…'` operands; stdin from a non-here-document producer (reported unread); nesting deeper than 3; quoted program text whose operands cannot be resolved. W4-PR4 records them in the hook headers and in § 2.2's "not reached" row. `follow-up: security`. [INFERRED: the record's bare "D10" is read as #8332's D10, because it follows #9472's item and is the only D10 carrying a `security` tag.]
4. **Carried design items the hub settles at Stage 9:**
   - **#9289 F-6 / D8, the intake-desk version floor:** fact 3 is a descriptive edit in a `pmo-skill-editor` session (FCM row 8). Whether a descriptive-class skill edit carries a version floor is the hub's call.
   - **#9289 F-7, Stage 13 residuals:** the MCP server segment (plan R11); the filing-time block for a closed organization (write guard outside this milestone); SEG-007's `list-untagged` arm relying on Check 84; and, added by W5-CD3, the MCP field union the unmapped scan reads (`commentBody`, `fields.description`). `follow-up: security`, per the design.
   - **#9287 F-4 and F-9, accepted residuals:** the filing guard's own identity handling; backups not ignore-covered (W1's work-tree refusal mitigates).
   - **#9286 R-6 and R-8, observations:** the resolver header (not edited; it conflicts with #9260's hunk) and fuzzy narrowing (a separate operator decision).
   - **#8332 F-6:** titles are not scanned by the path-leak hook. `follow-up: privacy · feature`.
   - **existing needles and roster (W3), follow-up candidate** (`follow-up: user-visible · bug`): the harness's V1 check reads a column-0 protection entry as a frontmatter key, so rewriting a hand-written column-0 block fails V1 and the run is put back.
5. **Stage 12 runbook (plan P-S12):** after deploy, the operator runs the migration, the generator `--apply`, `deploy.sh --check`, then the `PII_NEEDLES` re-sync. Check 84 ships at committed `enforce`; the `protection-coverage.mode` override is the operator's lever only.

## Deviation Log

| # | Deviation | Basis | Disposition |
|---|---|---|---|
| DEV-1 | The five design sub-tasks (#9423 to #9427) and the five Phase A6.5 review sub-tasks (#9470 to #9474) were closed as consumed at Collective Review, before the reconciliation addendum was posted; the addendum was then posted on the closed #9423 | Collective Review record, "What follows" item 1 | Recorded. The addendum (parts 1–6) and its routing record are the binding text for Stage 6; the closed sub-tasks stay the design and review of record |
| DEV-2 | Phase A6.5 adversarial review ran as five separate sub-tasks, #9470 to #9474, one per card, between the designs and Collective Review | the Collective Review record, "What was weighed" | Recorded. Its findings reach Stage 6 only through the Collective Review decisions and the addendum's § 10 blocks |
| DEV-3 | `origin/main` moved `818257e27` → `e31cdd9ea` (PR #9258 merged) after Stage 4; the designs were written against `818257e27` | the addendum, part 1, § 2 | The addendum re-baselined every design to `e31cdd9ea` (no seam, resolver, register row or check moved); this branch is cut at `e31cdd9ea` |
| DEV-4 | The Stage-4 provisional version `v6.04` was claimed by PR #9258's merge before Commit 0 | § Commit-0 Version Re-Verify Record | The hub re-rendered D-Version in the Stage-6 brief; the rule-computed next-free `v6.05` is recorded; the tag arm binds |
| DEV-5 | PR #9259 is open at head `2d1d2c723` at W1 start, so #9286's design Change 20 (`core/deploy/tests/test_leak_risk_modes.sh`) is not built | DR-13; W1-R10 | The row stays `CONDITIONAL:MERGE-ORDER-9259-FIRST`; if #9259 merges first, W1-R10's and W3-PX's rebase actions apply at the wave that meets it |
| DEV-6 | File Change Matrix conditional rows whose conditions resolved at Stage 5 or the reconcile are removed from the matrix at Commit 0, each `NOT DELIVERED`: `COVERAGE-TEST-SEPARATE` (the coverage arms live in the generator test, design Change 2); `DECLARED-WORDING-STALE` twice (#9286 edits neither file; W5 edits both unconditionally in the #9289 block); `GENERATOR-SOURCES-RESOLVER-LIB` (`core/deploy/lib-instance-path.sh`: the generator does source the library, and design R-6 leaves its header comment unedited because it overlaps PR #9260's hunk at lines 21–28); `CHECK-HOME-TOOL`, `CHECK-HOME-DEPLOY` and `BINDING-SHIPS-LIVE-KEY` (home (a), per the addendum's § 6 replacement of the #9289 block) | FCM rules 5 and 7 | Recorded here so each removed declaration has its record |
| DEV-7 | Placeholders promoted and Stage-5 refined matrices adopted at Commit 0: the generator, its test, the resolver, its test, the two hook libraries (`core/hooks/lib/memory-ref-patterns.sh`, `core/hooks/lib/hosted-body.sh`) and the exemption example are literal `add` rows; resolved conditionals are promoted to `edit` rows; #9286 gains `core/hooks/git-pre-commit-pii.sh` (strings only; also kept as a read-only AC-2 reader) and `core/standards/gate-efficacy-standard.md`; #8332 gains the second library, `core/hooks/tests/ghsa-g9g6-primitive-fail-closed.test.sh` and the two controls-catalog files | FCM rules 5 and 6; the addendum's § 10 change tables | Recorded |
| DEV-8 | The migration harness (`core/deploy/tools/migration-harness.py`) joins #9287's change list from Commit 0 | operator decision D-REC-DR4 | Its preview fix is built at W3 from the addendum supplement; the size consequence is recorded by the hub at W3 |
| DEV-9 | CIAC-1 and CIAC-2 change from count probes to declared methods over tagged PASS lines, with the counts kept as floors | the addendum § 6 (P-CIAC); a piped command would read `not-runnable` | The CIAC lint reads both `DECLARED` (§ Verification Evidence, Commit 0) |
| DEV-10 | Arm G-7b asserts that a padded quoted value is written trimmed (exit 0), not refused: add-organization's record reader trims the padding before the value check, so the design's padding sub-case of G-7 cannot be reached through the record reader | the design's generator test, arm G-7; the suite run | Recorded. The arm asserts the observed behaviour; the value check itself is unchanged |
| DEV-11 | Check 84's mode dials follow the WE-K census shapes (`!= "off"` plus a case dispatch) instead of the W1 block's literal `== "off"` test and `"$pc_mode"` argument | W1-Q1c; WE-K reads 19/19 on the built shapes and 18/19 when the block's literal shapes are applied to a copy | Recorded. The behaviour at every posture is the block's; only the spelling of the test differs |
| DEV-12 | The generator's preview never exits 2: a refusal is reported in the preview, and only `--apply` exits 2 on a refusal | the design's exit table did not separate preview from `--apply` for refusals | Recorded. The suite pins both |
| DEV-13 | The roundtrip arm of the W1 completion command was not run agent-side: `BLOCK-DESTRUCTIVE-022` refused `test_instance_path_roundtrip.sh` (it has no script-execution allowlist row). It runs in CI, in the Shell harness (macOS) job | Control firing 5 (§ Verification Evidence, W1); the allowlist is not a W1 file and a refused action is not routed around | Recorded. The CI result is in § Verification Evidence, W1 |
| DEV-14 | The Tier-A table's row-4 control cell (the CI secret copy of the list) is written in plain language and names the copy a residual: it is re-synced by the operator after each regeneration, and no check can read it | W1-A7 | Recorded |
| DEV-15 | The process-catalog citation gate is red from `2d83e24a4` and the page-validation gate from `6cdb71c49`. Across the catalog, 161 of 486 citations read moved, 0 gone and 0 ambiguous, all into sources W1 changed. The page-validation errors are three line anchors (`/install.sh#L238`, twice `/update.sh#L1347`) now past the end of the shortened scripts, on pages outside W1's list, each classified moved. `anchors convert` reads a cited line at the page's `last_verified_commit`, which is not moved | the catalog README: on a release pull request Stage 12 runs `anchors resolve --write` after the last merge of main and commits the pages it rewrites; none of the catalog gates is a required context | Deferred to Stage 12 by the catalog's own rule. Stage 12 re-reads the page-validation gate after the rewrite |
| DEV-16 | The gate-efficacy standard gains a version-history row beside Check 84's register row | the file's own convention of a version-history row per register change; the change list named the register row only | Recorded |
| DEV-17 | `core/process-catalog/views/data-flow.md` is regenerated in the catalog commit: its item count drops by one (1648 to 1647) because Change 18's outputs cell names one fewer item | `build-process-catalog.py build --check` (generated cascade of Change 18) | Recorded. `build --check` reads differing=0 |
| DEV-18 | W1's change-level sub-issues were created and closed after their commits landed, not at each commit | sub-task-methodology § 7 (close immediately) | Recorded. Each closure comment names the landing SHA, so the sub-task to commit lineage still reconstructs |
| DEV-19 | CodeQL raises one high alert, `py/clear-text-storage-sensitive-data`, on the generator suite from `a6b4b650e`: its SARIF source is the fixture helper's name `employer()`, and the data is the synthetic `organization-a` record written to the suite's temporary folder | the analysis SARIF for the pull request head; CodeQL is not a required context | Neither dismissed nor renamed here: dismissing an alert and renaming code only to change a scanner's verdict are both outside a spoke's authority. An operator decision, on the Stage 6 sub-task output |
| DEV-20 | A defective Organization record prints one stderr line, `RESOLVER-NOTICE class=defective-organization-record`, per notice | W2-X1 fixes the JSON `notices` string and the `RESOLVER-ERROR` token, and names no stderr form for a notice | Recorded. The same fixed class string as the JSON; the suite pins the exact line |
| DEV-21 | A leak-risk answer carries rung `leak-risk` and no organization count (`null` in JSON) | Rung L runs before anything organizational (design step 1, W2-A3), so no count has been read when it answers | Recorded |
| DEV-22 | The `_config/<id>/` rule (W2-A7) answers on rung `destination-frontmatter` | W2-A7 adds the rule to step 6 and names no rung | Recorded |
| DEV-23 | The payload rule's unstated cases are fixed as: an unreadable side is reported, destination first; `neutral` counts as a key on either side; with both sides unkeyed the payload's reason is reported; a payload with no frontmatter beside a keyed destination is `payload-key-differs` (it drops the key) | W2-A4 states the keyed and dropped-key cases only | Recorded. The suite carries an arm for the last case and for stdin equal to the file form |
| DEV-24 | W2-A6 compares only a readable (`ok`) carried key with the `owned_paths` head; a polluted or unresolved carried key does not override R1 | W2-A6: "differing heads", and only a readable key has a head | Recorded |
| DEV-25 | A record with no `entity_type` that carries a `portfolio_id` and no `project_id`, and is not a shared page, is read as a Program (§ 3.0d row 14: its Portfolio's key through `portfolio_id`) | the step-6 dispatch reads `entity_type`; Program records are embedded in parent config and are not reliably typed | Recorded. Its answer for an active portfolio's `_config/<id>/` file equals the W2-A7 rule's |
| DEV-26 | `resolve_path` takes a `payload_text=` keyword beside `payload=`, for `--payload -` and for in-process callers holding the content | W2-A4 adds stdin to the CLI; the binding API had no in-memory form | Recorded. `--payload -` and the file form give the same answer (suite) |
| DEV-27 | For a PROJECT.md not yet on disk (payload `entity_type: Project`), the resolver applies the composer's strict and one-active rules itself, because `project_organization` reads on-disk records only | W2-A1, row 1 | Recorded. The suite's on-disk parity control writes the same record to disk and requires the same answer |
| DEV-28 | `_scalars_from_text` applies `read_frontmatter`'s rule to in-memory text, because `read_frontmatter` takes a path | W2-A4 (`--payload -`) | Recorded. A self-test arm requires equal results to `read_frontmatter` over the same text on disk |
| DEV-29 | The composer's loader comment is two lines, adding names only | Change 3(d); line length | Recorded |
| DEV-30 | The self-test's case-variant arm asserts only where the filesystem folds case, so on the Ubuntu runner it passes without exercising the fold | D-7; the self-test runs on the Ubuntu discovered-self-test job | Recorded. The suite's normalization arm requires the case-variant case on darwin, and the suite runs in the macOS required job |
| DEV-31 | The backup-name parity arm SKIPs by name at W2's head | W2-A9; PR #9259 is open, so `core/deploy/lib-leak-risk-modes.sh` is absent | Recorded. An off-tree probe against PR #9259's copy passed and a mutated copy failed (§ Verification Evidence, W2); the arm runs live at the wave that meets the merged library |
| DEV-32 | `core/deploy/tools/_frontmatter.py` states its consumer count as ten in three places (lines 72, 343, 388); with the resolver it is eleven. The tools README count is re-derived; this file is not edited | the file is outside W2's eight surfaces; a new file is a Tier 2 scope change for the hub | Routed to the hub on the Stage 6 sub-task output |
| DEV-33 | `origin/main` moved `e31cdd9ea` → `192c0b844` (PR #9422, the v6.01 Stage 13 corpus update) after W2's first commit. Seven release-corpus files changed, none of them a W2 file; the pull request reads MERGEABLE at every W2 head | the brief authorizes a main merge before a wave's first commit only | Not merged by W2. The hub decides when main is merged into the release branch |
| DEV-34 | W1's earlier header line 2 (`# Generated from Organization records by …`) is kept as a generated line (`PRIOR_GENERATED_COMMENTS`), so the first W3 write over a W1-generated list makes no backup | W1 D-4 backs up only on information loss; without the constant, every W1 list would be backed up once for a line the generator itself wrote | Recorded. Arm U-1 pins the upgrade without a backup |
| DEV-35 | A single-quoted inline value, or a quote, flow or block indicator, anchor or tag after `value:` in an inline map, stops the run with exit 3 | under D-2's unquoted-inline rule the quotes would stay in the needle, which then matches nothing (fail-open) | Recorded. R-2 carries the cases |
| DEV-36 | Slice order: the generator (Changes 8 and 9) was built before the add-organization mode (Changes 5 and 6) | the mode's D-7 `roster` and `filtered` classes call the generator's roster API, and `persons_by_id` lands with the generator | Recorded |
| DEV-37 | The W1 and W2 completion commands first ran after W3's first commit (`b267a9a85`), not before it | the brief orders them before the build | Recorded. That commit touches only the harness and its CLI suite, which neither command reads; both commands ran green again at `d42b90724` (§ Verification Evidence, W3) |
| DEV-38 | The change-15 and change-16 sub-issues were created after `b267a9a85` landed | sub-task-methodology § 7 | Recorded. Each closure comment names the landing SHA |
| DEV-39 | A roster input failure prints only its class token on stdout (`INPUT-FAILURE class=roster`, the form Check 84 parses); the preview and `--apply` add one stderr line naming the roster line and field, never the value | D-2 names the line and field; Check 84's parser reads a class-only token | Recorded |
| DEV-40 | The roster template takes only the W3-PR2 hint lines: design Change 2 step 1 (its lines 9 to 11, the hook-behaviour header) is not applied | the brief's cross-milestone seam rule for the template | **Resolved by the hub as R1, carried for #9287 (`fa329bcb4`):** the template's lines 9 to 11 now carry the design's four lines (§ W4, R1). As routed: the template still said a hit blocks when the hook is installed in enforce mode (one line). The plan's AC-4 reads the extractor and the coverage graph, both corrected; the design's V2 table also names the template |
| DEV-41 | D-7's "case-insensitively" is ASCII case folding, the generator's own `ascii_fold` | D-7 names no folding rule; the generator's filters fold ASCII case | Recorded |
| DEV-42 | A list line that cannot be encoded as UTF-8 is classed `refused` | D-7's `refused` row names the value rule only, and such a line cannot be written into a record | Recorded. A self-test case pins it |
| DEV-43 | With zero Organization records the migration classes every entry line `unowned`, with no special case; an absent flat list stops the mode with `--migrate-protection stopped: No such file or directory reading the flat list` (exit 2) | D-7 is silent on both | Recorded |
| DEV-44 | The extractor smoke was first left unrun on a wrong premise: with `BLOCK-DESTRUCTIVE-020` refusing a reduced `PATH` and the worktree-isolation guard a `HOME` override, the library's resolution was taken to reach the live roster and list. A read of the extractor's path shows it does not: `pmo_people_roster`, `pmo_localized_needles` and `pmo_people_roster_for` each take an explicit `PMO_PEOPLE_ROSTER` or `PMO_LOCALIZED_NEEDLES` first, the generator reads the records under `CLAUDE_WORKSPACE_ROOT`, and the library's one `HOME` read, the `operator.toml` key reader, is not on that path | the brief forbids running the extractor against the live workspace, not against a synthetic one | Run in a synthetic sandbox with all four overrides set to it (W3 evidence, extractor smoke); no gap remains |
| DEV-45 | `people-coverage-graph.md`'s line 147 keeps its "and" before the new generator clause | the design's text for that line opens with an ellipsis | Recorded |
| DEV-46 | `docs/organizations.md` § Protection's first paragraph names the roster as the list's second source ("whose sources are the records and the people roster") | it read "whose source is the records", untrue after W3; the change list did not name the clause | Recorded. One clause, on a Change 3 surface |
| DEV-47 | The four `docs/organizations.md` subsections sit at the end of § Protection, after the data-flow table, and the tools README row is line 126, not the design's 125 | W1 and W2 moved both files; the design names no position for the subsections | Recorded |
| DEV-48 | The Integration Register's 9287/INT-7 row takes supplement 2 § 1's text, and its verification names the hub's unreadable-input pair | supplement 2 § 1 (comment 7430220450 on #9423); the hub's clarification to W3 | Recorded. The register's transcribed-once note holds for every other row |
| DEV-49 | `test_add_organization.py`'s module docstring gains one bullet naming the twelve `pm1_` arms | the docstring enumerates every arm | Recorded |
| DEV-50 | The #9287 File Change Matrix block, the size table's row and the bundle line take supplement 2 § 3's text, and § 11 item 4 gains its follow-up line: #9287 reads 16 (XL), and the bundle 64 raw / 83.2 effective | supplement 2 § 3; DEV-8 | Recorded. The Summary's size line, written at Commit 0, is not rewritten |
| DEV-51 | CodeQL raises a second high alert of DEV-19's class, `py/clear-text-storage-sensitive-data`, on the generator suite's `write_exempt` helper: the data is the synthetic exemption text the suite writes into its temporary workspace | the analysis for the pull request head; CodeQL is not a required context | Neither dismissed nor renamed here, as for DEV-19: an operator decision, on the Stage 6 sub-task output |
| DEV-52 | `hosted-body.sh` scans a `gh api --input` payload that is not a JSON object as raw text and also sets `not-evaluated` (tag `input-not-json`) | the block names the JSON path (`body` and `title` at any depth) and an unread posture for everything else; the raw scan lets a planted string in a malformed payload still reach the guard's own rule, as AT-2 orders | Recorded. ghsa-g9g6's malformed-`--input` arms assert INPUT-NOT-EVALUATED (path-leak) and SEG-002 (scope-segregation), exit 2 under enforce and 0 under warn |
| DEV-53 | A here-document is attributed to a body operand only when its consumer is `cat` or `tee` writing that operand with `>`, `>>` or `tee`; any other in-command writer leaves the operand unread as `written-in-command` | W4-FM1 names the attributed shape (`cat > "$P" <<EOF`) and requires every other in-command write to fail closed | Recorded. Scope-segregation arms: a python heredoc writer reads SEG-002; `cat > "$P"` reads SEG-004 |
| DEV-54 | A plain here-string (`<<<`) on the gh invocation is read as its literal stdin text; a non-plain one is unread as `stdin` | the block lists here-documents and `-` stdin, not here-strings; reading a literal is the reader's posture for every other literal form | Recorded |
| DEV-55 | The path-leak warn-log row keeps `jq -n`'s multi-line output, now with the `class` field | the existing writer; compacting it changes the shape of every row already written, outside the block | Recorded as a finding, not changed |
| DEV-56 | The reader's deadline is 120 seconds, the value `block-destructive.sh` uses | the block names a deadline without a value | Recorded. Finding: `core/settings.json.template` sets no `timeout` on either hook, so the runtime's default applies, documented as 60 seconds; the runtime can end the hook before the reader's own deadline fires |
| DEV-57 | ghsa-g9g6's existing `enforce+primitive-present+gh-write-leak -> BLOCK (control)` passed vacuously from `7ecba13fd`: its layout lacked the two libraries, so the hook failed closed at the libraries gate with the expected exit. `build_layout` now deploys both, and a new arm asserts `BLOCK-GH-PATH-001` | a control that passes for the wrong reason is not a control | Recorded. Change 13 |
| DEV-58 | Two citations of `block-gh-path-leak.sh:170` in the scope-segregation header and comments now name the behaviour ("which allows an empty body") instead of a line | the path-leak edit moved that line, and Change 2 edits the same header | Recorded. `block-external-seam-shape.sh` still cites lines of both hooks; finding, outside the block |
| DEV-59 | The scope-segregation empty-content allow (CD-3) now also requires an empty `NE_WHAT` | an incomplete read can leave the content empty, and without the second test it takes the empty allow before the SEG-002 branch | Recorded. Arm: an unresolvable `F=$(mktemp)` operand reads SEG-002 INCOMPLETE under enforce |
| DEV-60 | `core/deploy/tests/test_generate_protection_needles.py`, a W1 and W3 file, builds the filing guard's layout by hand without `lib/hosted-body.sh`. From `a7fec80ed` the guard fails closed there with SEG-002 on every body, so P-1 to P-4 read FAIL (74/78), and the W1 and W3 completion commands are false at each W4 head pushed since: `44e6152ab`, `4a1c12676` and `118c30d22` | the W1 and W3 completion commands, run before the evidence push. One added line copying the reader into the layout's `lib/` reads 78/78; it was reverted | **Resolved by the hub as R3, carried for #9286 (`9578ed0cc`).** It was returned as a Tier 2 [SCOPE CHANGE], not decided here: the file is outside the block's rows, other cards' files are on the brief's never-touch list, and a sixteenth path passes the L ceiling of 15. The hub then decided it as a carry-over like R1 and R2, with no new file and no new #8332 surface. The layout now copies the reader, the suite reads 78/78, and the W1 and W3 completion commands read true |
| DEV-61 | The plan verifier's FCM-9, the `core/hooks/lib/tracker-config.sh` ADD, reads FAIL at the W4 head, and CIAC-1 and CIAC-2 name `[dest:private]` arms | the brief places the tracker-config library and every `[dest:private]` arm in W5; each W4 scope-segregation arm carries `[dest:public]` and one `[form:…]` tag | Recorded. All three complete when W5 lands. Completed at W5: FCM-9 reads PASS at `d7c1f5964`, and the suite carries `[dest:private]` arms for each CIAC-1 and CIAC-2 form (W5 evidence) |
| DEV-62 | The path-leak suite's `log_case` helper reads its warn-log row and notice with `grep -q` from here-strings, not from a `printf` pipe | the SIGPIPE-idiom gate flagged the two lines `7ecba13fd` added: under `pipefail` the piped form can report a match as a miss | Recorded. A minor adjustment on a W4 surface (`feca54181`), in the form the hub named: each grep ends option parsing with `--`. A here-string feeds one empty line where `printf` fed none; an empty row is refused on the line above, and both notice patterns are non-empty literals that cannot match an empty line, so the verdicts do not change; 52/52 |
| DEV-63 | `origin/main` moved (PR #9259 merged) and was not merged into the release branch, although the brief's branch step 3 names the merge when `main` moves | the hub's decision D-S6-9259, which routes that merge and its seven conflicts to a separate rebase wave; the push of `9578ed0cc` reads CONFLICTING and DIRTY | Recorded. The branch is dark: `main` must be merged in before the next stage, and every CI-backed check at a head pushed while dark is not evaluated |
| DEV-64 | PR #9259 merged into `main` after W4 (`15d2dcc79`), so DR-13's condition, `MERGE-ORDER-9259-FIRST`, was met at the W4b rebase wave rather than at W1 or W3, and W1-R10 and W3-PX were built here | DR-13; DEV-5; DEV-63; the hub's routing of the merge to a separate rebase wave (D-S6-9259) | Recorded. The merge `51bec70ec` resolves the seven conflicts by W1-R10 items 2 to 4 and 6 and by W3-PX; item 1 is `d7dbc7e47` and Part X's deletion `386874ffd`. The File Change Matrix's `CONDITIONAL:MERGE-ORDER-9259-FIRST` row is left as written: its condition is met and the file is delivered, and promoting the row is outside this wave's brief |
| DEV-65 | `core/deploy/tests/test_generate_protection_needles.py`, a W1 and W3 file, built its three hook layouts (the reader geometry, the CI repository and the H-1 layout) with the PII hooks and the resolver only. After the merge the commit hook runs its sibling in-repo home guard and refuses when it is absent, and the push-scan CI block refuses a pushed commit that does not carry it, so P-1 to P-4, the P-1 control and H-1 read FAIL (72/78) | the generator suite, run before the first push: a semantic conflict of the merge in a file that did not conflict | Recorded. Fixed at `2b25035ab`, a fifth commit beyond the brief's four subjects, in the class of R3 (DEV-60): each layout copies `core/hooks/git-pre-commit-homes.sh`, as main's own PII hook suites do, and the suite reads 78/78. No hook, generator or CI step changes |
| DEV-66 | W1-R10 item 5's second clause, that #9259's policy "replaces" the generator's hand-set modes, is not built: the design's text admits two readings | the design's D-6 last bullet and its bullet beginning "The seeder hunks" | Routed to the hub (W4b Decisions and Recommendations). The generator keeps its own 0600 creation, which W1 arm G-1 asserts and W3-PX relies on. Settled by D-S6-W4B-1: reading (b), no code change |
| DEV-67 | Four lines #9259 added now state a stale count and are kept verbatim: "After both scaffolds, so the files they create are already members." in `update.sh` and again in `setup-workspace.sh`, and the leak-risk suite's two-line `run_site` header ("two scaffold copies", "the two files they create"). `run_site`'s `c=` assignment is also kept, though nothing reads it once item 1 drops the S-08 line | W1-R10 items 2 to 4 are to be applied "exactly", every other line #9259 added stays, and item 1 enumerates its edits | Recorded. Routed to the hub as a Minor item with proposed wording; shellcheck at warning severity reads 7 findings in the suite on `main` and at `386874ffd`. Carried into W5 (D-S6-W5 item 3) and landed as `407e3e665` under #9286; see DEV-78 for the shellcheck count |
| DEV-68 | The two catalog pages' roster seeder citations are re-cited by hand to their post-merge lines with the fingerprint unchanged: `setup-workspace.sh` L3275, `install.sh` L137 and `update.sh` L612; every other citation in a conflicted row takes main's line number | `anchors convert` converts only bare citations and fingerprints each at the page's `last_verified_commit`, where a post-merge line number names other text; main's own re-anchor kept `last_verified_commit` unchanged, as this one does | Recorded. Each fingerprint matches the post-merge line's text, `anchors resolve --check` reads the three citations current, and `anchors convert` on the two pages reads bare 0. `anchors resolve --write` is not run (DEV-15) |
| DEV-69 | `v6.05`, the next-free version DEV-4 recorded, is taken: its tag peels to `15d2dcc79`, #9259's merge | `git ls-remote --tags origin` lists `v6.05` (tag object `d594cfbdb`) and no `v6.06`; the claim adapter's dry run at `386874ffd` would claim `v6.06` | Recorded. The version binds only at the Stage-12 claim; the Header Version cell keeps its token |
| DEV-70 | Check 85 is registered in the gate-efficacy standard by one coverage row, one flip-decision row and one version-history row; the flip-decision row leads with `RATIFIED ADVISORY 2026-12-04`, a token the spoke chose | the design asks for one coverage row and one flip-decision row per check (the Check 80, 82 and 83 precedent). The first pass at `f39cd53f7` left the flip row out on the Check 84 precedent, and `d7c1f5964` adds it and corrects the version-history row. RATIFIED ADVISORY is the closed set's token for a flip declined on architectural grounds: the check reads untracked operator state and emits only advisory findings. The date is the Collective Review's (#9417, 7426284474) | Recorded [ASSUMPTION – CONFIRM]: the hub confirms the token and the date at Stage 9. `test_advisory_emitter_contract.sh` 19/19, `test_gate_efficacy_declarations.py` 51/51, and Check 62's pointer pattern counts 72 |
| DEV-71 | The four new register rows, C-458 to C-461, sit above `core/process-catalog/definitions/pack.json`'s `controls_register_rules.highest_minted_id` (C-457), so page validation reports R2 | the catalog README's minting rule raises that value in the same change, and `pack.json` is outside W5's 25 rows | Tier 2 [SCOPE CHANGE], not decided: routed to the hub as SC-4 with the one-value patch. #9566 stays open. Settled by the operator's answer (DEV-79): delivered at `be7d02b61`, and page validation no longer reports R2 |
| DEV-72 | The register views count hook-rule 88 to 91, deploy-check 83 to 84 and 379 to 383 in all, two above the design's 87 to 90 and 377 to 381 | C-456 and C-457 reached `main` from PR #9259 after the design's baseline | Recorded. The four W5 rows are the whole W5 delta |
| DEV-73 | The C-067 statement is W5-FM7's literal with its trailing period dropped | no statement in the register ends with a period | Recorded |
| DEV-74 | W5-FM8's install-time resolver `--self-test` in `docs/scripts/setup-workspace.sh` is not built, so the W5 completion command prints RED on that one limb | built as written, the call fails every install and refresh. In a deployed-layout probe the resolver's `--self-test` exits 1 on `FAIL ownership-table`, because its schema path resolves to `.claude/schemas/…`, which the deployed tree does not carry; the repo copy passes. The remedy edits `core/deploy/tools/resolve-path-organization.py`, W2's file and outside W5's rows, so the limb stops as a Tier 2 [SCOPE CHANGE]. Every other limb reads GREEN | Tier 2, not decided: held for the hub with three options (make the resolver's self-test find its schema or skip that arm when it is absent, tolerate the one arm in-row, or co-deploy the schema). #9569 stays open. Settled by the operator's answer and D-S6-W5-3 (DEV-79): delivered at `22d6fabbf`, and the limb reads GREEN |
| DEV-75 | Three suites outside W5's rows read red from the source tree once the parser and resolver W5 adds are in; their CI jobs are predicted to follow and were not read: `ghsa-g9g6-primitive-fail-closed.test.sh` (57/68, 11 LIB-MISSING arms), `ghsa-xxjm-long-input-matchers.test.sh` (its two SEG-004 arms, by reading: they read exit 0 with empty stderr, and the suite writes `operator.toml` under `HOME` while the parser reads `PMO_PLATFORM_CONFIG_ROOT`; the source-tree run also fails them for W4b's cause, so it cannot separate the two) and `core/deploy/tests/test_refresh_hooks.sh` (81 passed, 2 failed: arms 9-control and 18-M, exit 74, the same with and without W5's `deploy.sh` edits; its source mirror lacks the resolver and its two siblings) | each is a new path outside rows 1 to 25 | Tier 2 [SCOPE CHANGE], not decided: routed to the hub as SC-1 to SC-3, each with a patch. The patches are unverified locally. Settled by the operator's answer (DEV-79): delivered at `89ffad647`, `69697c219` and `ade9ad9e5`, with the results in § W5b |
| DEV-76 | The intake-desk `version:` field stays `v5.14` in the fact 3 commit | D-S6-W5-1 leaves the bump to the skill editor's rule; fact 3 changes meaning, so it is material, and the skill grammar admits no placeholder, so the field binds to the claimed tag at the Stage-12 claim, as the previous pre-claim intake-desk edit did | Recorded [ASSUMPTION – CONFIRM]: the hub binds the field at Stage 12 |
| DEV-77 | The new fact 3 also names a private destination whose organization cannot be placed | W5-CD3's text names the bound private and the unmapped scans; the guard also runs the every-organization scan on an unplaceable private destination before SEG-007, and an honest safety read names it | Recorded. The three asserted substrings survive; the body-abstraction test reads 20/20 |
| DEV-78 | Shellcheck at warning severity reads 6 findings in the leak-risk suite on `main`, at `7b81bf273` and at the W5 head, not the 7 DEV-67 and the brief record | measured with `shellcheck -S warning -f gcc`; the 7 is not reproduced by that invocation | Recorded. No new finding either way |
| DEV-79 | The operator answered W5's five held items on 2026-12-05, quoted: on FM-8, "Install the schema too"; on SC-1 to SC-4, "Add all four (Recommended)". The hub's implementation determination D-S6-W5-3 binds FM-8's build: the schema is published into the hooks `lib/` directory beside the resolver wherever the resolver is published, the resolver reads it from its repo path first and then from beside itself, and the ownership-table arm FAILs when neither exists | the hub's note on #9432 (7440800607), answering DEV-71, DEV-74 and DEV-75 | Built at W5b: FM-8 at `22d6fabbf`, SC-1 at `89ffad647`, SC-2 at `69697c219`, SC-3 at `ade9ad9e5`, SC-4 at `be7d02b61`. FCM rows 26 to 28 join #9289, which reads 28 surfaces and stays XL; the bundle stays at 64 raw / 83.2 effective. The tools README `Used by` cell (row 13, already changed on the branch) names the schema in the co-deployed set |
| DEV-80 | FM-8's proof of the sibling lookup is a resolver-suite arm, `deployed_layout_self_test`, not a new self-test arm. It runs a deployed-shape copy of the resolver three times: with no schema (exit 1, only `FAIL ownership-table`), with the schema beside it (exit 0), and with a planted copy at the repo-relative path whose ownership table is altered (exit 1, only ownership-table failing) | a self-test cannot remove its own schema to observe the FAIL, and the suite already builds layouts in a temporary directory; the planted copy shows the repo path is read first | Recorded. The suite reads 25/25, and the arm FAILs when the sibling candidate is removed from `schema_path` (a mutation, restored byte-identically) |
| DEV-81 | `test_refresh_hooks.sh` also gains arm 9e and its control, beyond SC-3's mirror patch: a mirror without the schema must abort the refresh with exit 74, the self-test's own refusal and `FAIL ownership-table`, and roll back the resolver it created; the full mirror must refresh with the self-test's PASS line | FM-8 requires each flow to fail on a non-zero self-test, and 83/83 cannot tell a wired call from one never made. A direct sandbox run of `setup-workspace.sh --refresh-hooks` was refused by `BLOCK-DESTRUCTIVE-022` (no allowlisted form) and not re-attempted; the suite is the sanctioned entrypoint for running the installer in a sandbox | Recorded. The refresh flow's abort is observed; `fresh_install` and `rebootstrap` carry the same call, verified as stated in § W5b |
| DEV-82 | Stage 7 finding S7-H01: at head `065e2b297` the required Shell harness (macOS) job read FAILURE on `test_instance_path_roundtrip.sh`, 15 passed and 1 failed, and skipped its 31 later steps. The failing arm, "update prints no needle-scaffold line", counted the `LEAK-RISK-MODE: S-08` line that update's leak-risk mode pass prints when it tightens the planted 0644 list to 0600, because the probe matched the list's file name as well as the retired step's wording. The seeder stayed retired, and the byte-identity arm passed | the hub's Stage 7 determination on #9433 (7442883061), D-S7-H01-1 to D-S7-H01-5: Tier 1, a Blocker fixable within scope on the #9286 block's roundtrip row | Fixed at F1 (`bc4e01396`, `fix(dt)` with [ADJUST]): the probe keys to the retired step's own "needle scaffold" wording, keeps its positive control and its two arm names, and gains three negative controls in the leak-risk library's plain, dry-run and warning line shapes. The planted list stays at 0644. No other suite behind the skipped steps carries the defect (§ Verification Evidence, F1) |
| DEV-83 | The resolver prints `-` as the reason of an unkeyed answer, where the design's Canonicalization #3 prose says it emits reason `unkeyed`. The code matches the design scaffold's own exit-code table, which keys the answer as (`unassigned`, no reason) to 11 | #9288 Stage 7 Dev Testing finding F-05 (#9434, 7443546049), Informational, accept; the hub's D-S7-H01-8 records it. The exit code is unaffected, and no consumer reads the token: `unkeyed` occurs in none of `core/hooks`, `deploy.sh`, `docs` and the intake-desk skill, while `unassigned` occurs in 6 of their files | Accepted. The code and its scaffold stand, and the design prose is not amended. F1's new arms leave the reason field of an unkeyed answer unpinned |
| DEV-84 | The resolver answers a key the record carries that names another organization than the project chain as a conflict: `unreadable`, reason `conflicting`, rung `project-chain+frontmatter`, exit 14. The rung is new. Before F1 the chain answered `resolved` and the carried key was never read on that path. The design's conflict rules covered owned_paths against the chain and owned_paths against a carried key (D-4 on R3), but not this third pair | Originates at Stage 5: the #9288 design gives the chain-against-carried-key pair no disposition. #9288's Dev Testing finding F-04 (#9434, 7443546049) raised it; the operator chose Option A on 2026-12-05 (§ Stage 7 operator decision) | Built at F1 (`e240fef20`, `fix(dt)` with [ADJUST]). The chain's head goes through the same carried-key check that already guards owned_paths, parameterized by rung, so the owned_paths answers are unchanged. The suite arm `chain_vs_carried_key` pins two conflicts (file key, payload key) and two controls (matching key, no key). Reverting the check survives the suite as committed at `c2486162f` and is killed by the new arm (§ Verification Evidence, F1). The resolver's `--self-test` pins only the owned_paths-against-chain conflict, so it is not changed |

## Verification Evidence

### Commit 0

- **Version half (steps 1–3):** PROCEED on `v6.05` — § Commit-0 Version Re-Verify Record.
- **Manifest half (step 3b):** `release/tools/claim-version.sh --verify-stamp organization-protection-and-placement` → `verify-stamp OK` (rc 0), plan-only manifest, 0 `--stamp-file` targets; run after this file was written and again after this section was added, before the commit.
- **Version token:** the double-brace placeholder occurs exactly once in this file (`grep -c -F`), in the Header **Version** cell.
- **CIAC lint:** flagged=0 (§ Cross-Issue Acceptance Criteria).
- **Plan verifier:** the Commit-0 run in § Verification Plan.
- **Links:** this file carries no markdown link (a count of the link-opening sequence reads 0), so the plan-depth rule has nothing to grade; `check-release-links.py --plan-depth-lint` reported 0 depth-sensitive links.
- **File Change Matrix paths:** every unconditional `add` path is absent at `e31cdd9ea` except this file (written by this commit); every `edit` path is present except the two the W1 `add` rows create before W3 edits them (a script read of the matrix fences).

### W1 — #9286

- **Commits** (each signed, one trailer): `a6b4b650e` the generator, its suite, the CI step and the allowlist rows; `2d83e24a4` Check 84, group PC, the Check 25 string and the A7 pin; `6cdb71c49` the seeder retirement and the roundtrip test; `c09cb8e7d` the docs, standards and rules; `5f54c10e7` the two catalog rows and the regenerated view; plus this evidence commit.
- **Base:** built on `e31cdd9ea`. The sibling leak-risk-modes pull request is open, so W1-R10's else-branch applies and design Change 20 is not built (DEV-5).
- **W1 completion command, limb by limb** (the guard refuses the chained form, so each limb ran as its own command):
  - generator suite: exit 0, 36/36, including C-5, C-6 and G-14/G-15;
  - `deploy.sh --self-test`: exit 0; `starting assertion group PC` found once; PC-0 to PC-10 present; no line reports a failure (the one PC line containing `FAIL` is the group's summary, whose assertion text describes a FAIL row);
  - `test_instance_path_roundtrip.sh`: not run agent-side (DEV-13). CI: Shell harness (macOS) at `5f54c10e7`, step success: 16 passed, 0 failed (bash 3.2.57);
  - `test_warn_log_json_escape.sh`: exit 0, 11/11;
  - `json_escape_detail "` call sites in `deploy.sh`: 13;
  - `test_gate_efficacy_declarations.py`: exit 0, 50/50 declarations;
  - `build-hook-registry.py --check`: in sync;
  - count-structure FAIL rows on W1 paths: 0 (control: the same filter counts all 6 FAIL rows, every one on a path outside W1);
  - retired seeder names outside `release/releases`: 0 files (17 hits in 5 files before the retirement; control: the same search with `scaffold_roster` added finds 4 files);
  - the v2.26 plan record keeps `scaffold_needles` 3 times and `scaffold_localized_needles` twice.
- **Generator suite in CI** (Close-out automation smoke, macOS): the last completed run is at `a6b4b650e`: 36 passed, 0 failed (job success). At the three heads after it the job was cancelled by a newer push, and at `5f54c10e7` it was queued when this was written. The suite also reads text that later commits changed (the reader text its P arms reproduce), so the final-head evidence is the local run at `5f54c10e7`: 36/36.
- **`deploy.sh --check`:** exit 1. Check 84 printed its header (`mode=enforce`) and one `NOT-EVAL` row: this checkout has no Organization records, so nothing was compared, and the row says it is not a clean result. A not-evaluated row adds nothing to the issue count (`flag_not_evaluated`, by source). The run's other rows were not read, per the spoke protocol; the required pre-merge load-bearing subset is green in CI at `5f54c10e7`.
- **Runtime suites (selection map):** row 2 (`core/deploy/**`) runs in CI's deploy steps. Row 5: `run-install-regression.sh` read 16 of 16 members passed (555 arms, 0 failed); its hook-test floor was still running when this was written. Row 3: the full `test-runner.sh` run after `setup-ci-layout.sh` was partial when this was written, 4 of 30 files read, all passing (234 arms). The W1 diff under `core/hooks` is four message lines in `git-pre-commit-pii.sh`. Its test file, `git-pre-commit-pii.test.sh`, read 12/12 on its own; no hook test asserts the changed strings; and Hook test harness (Linux) is green in CI at `5f54c10e7`. Stage 7 reads Hook test harness (macOS) and the Install/onboarding/update regression suite (macOS) at the evidence head.
- **Plan verifier** (`verify-release-plan.sh` on this file): exit 3; 7 PASS, 9 FAIL, 21 SKIP, 0 ERROR over 37 records. At Commit 0 it read 5 PASS and 12 FAIL: W1's three File Change Matrix additions (the plan, the generator, its suite) moved to PASS. Each remaining FAIL sits in a later wave's section: FCM-4 and FCM-5 (W2, #9288); AC-2, CIAC-3 and FCM-6 (W3, #9287); AC-4, FCM-7 and FCM-8 (W4, #8332); FCM-9 (W5, #9289). #9286's own rows are declared-deferred to the generator suite and group PC, both green above.
- **Process catalog:** `build --check` differing=0; `anchors resolve --check` over the catalog: 486 citations, 325 current, 161 moved, 0 gone, 0 ambiguous (DEV-15).
- **Links:** `check-release-links.py --roots core release docs .github --top-level-md --check-anchors --anchors-hard-fail --files` over the six Markdown files of the docs commit and the three catalog files: 0 broken links and 0 missing anchors (control: adding a file with a known broken link and a known missing anchor exits 1 and reports both). Without `--roots`, the same command scans only `release/` and prints a vacuous zero. `check-doc-links.py --require-targets` over the catalog files: 0 findings.
- **Sync:** one W1 file has a deployed copy, `core/hooks/git-pre-commit-pii.sh`, published by the hook tier's `core/hooks/*.sh` entrypoint row. An agent does not refresh the deployed hook tree: the operator refreshes it at Stage 12 (`setup-workspace.sh --refresh-hooks`, which `update.sh` delegates to) and the hub then reads Check 79. No W1 file is a rules-mirror member, a skill or a skill package.
- **Close-keyword check:** the commit arm exits 0 before every push.
- **Control firings:** 1 to 4, the worktree-isolation guard refused compound commands, which were split into plain ones; 5, `BLOCK-DESTRUCTIVE-022` (DEV-13).
- **Observations, not built here:** the controls register carries no rows for Checks 82, 83 or 84; `core/standards/public-repo-vs-operator-instance-taxonomy.md` still describes the template as copied to the instance list; `core/rules/bypass-mode-readiness/block-scope-segregation.md` (a W5 file) points to the template for the needle class.

### W2 — #9288

- **Commits** (each signed, one trailer): `51da3f07e` the composer's binding API gains `project_organization(..., strict=False)` and `project_portfolio(path, root, records)`, with `_organization_select` calling the first non-strict; `131047f62` the resolver and its end-to-end suite; `2a046b701` the smoke step, the two allowlist groups and the narrative, the tools README row and the `_frontmatter.py` count, the module-API line, and the regenerated self-test manifest; plus this evidence commit. Eight surfaces, the addendum's W2 count; no file outside them.
- **Base:** W1's evidence head `b290e692a`. PR #9259 is open at `2d1d2c723` (DR-13), re-read at the end of the wave with the same result. `origin/main` moved to `192c0b844` after W2's first commit (DEV-33).
- **W2 completion command, limb by limb** (the guard refuses the chained form): resolver suite exit 0, 24 arms (23 PASS, 1 named SKIP, DEV-31); resolver `--self-test` exit 0, 12 arms named; composer `--self-test` exit 0. Every local run is on darwin. In CI the suite runs in the macOS `closeout-smoke` job, and the self-test in the Ubuntu discovered-self-test job (the resolver declares no `selftest-runner`, so it takes the default runner).
- **Composer, no behaviour change:** `_organization_select()` output over the arm-B tree was captured before the edit and is byte-equal after it; the suite's `composer_nonstrict_control` arm pins it. The suites that load the composer by path all pass: add-organization suite 21/21 and self-test 7/7, migration-harness suite 17/17, corpus-walker parity OK (three walkers, three cases), generator suite 36/36.
- **AC-1 reads:** `def organization_heads` occurs once in `compose-portfolio.py`; the resolver defines no function whose name ends in `head` (control: the same pattern finds the composer's one); its one subprocess call is the instance-path library call of rung L. The suite's `ac1_structural` arm asserts the same over the AST, with a planted control for each limb.
- **Mutation probe** (each mutation one site in the committed resolver, the self-test and the suite run against it, the original bytes written back and checked equal): 8 of 8 killed — rung L skipped; R2 non-strict; the inert threshold moved; the carried key ignored on R1; the payload difference ignored; a notice that names its record; the `owned_paths` overlap ignored; the R1-versus-chain conflict ignored. The tree read clean afterwards.
- **Backup-name parity (W2-A9):** at this head the arm prints its named SKIP, because `core/deploy/lib-leak-risk-modes.sh` is absent. Off-tree, the suite's `--leak-risk-lib` option over PR #9259's copy of the library: the 7-name set agrees on every name (PASS). Sensitivity: a copy with the leading-dot strip removed disagrees on 2 names (FAIL).
- **D-CR-X1 (W2-X1):** the `output_class_tokens_only` arm reads stderr and the JSON `notices` over the exit-2, exit-3 and notice fixtures and finds neither `org-a` nor `org-b` nor a fixture file name; control: a resolved arm's TSV stdout carries `org-a`.
- **Registration checks:** `check-selftest-coverage.py --emit-manifest` added one path (the resolver) and `--reconcile` reads CLEAN (Arm B 94 paths, Arm E 58 of 58 tools documented, Arm F 12 of 12). `check-tool-exec-mode.py`: 0 findings over 134 interpreter-line files (control: 126 at 100755). The groups-since count reads SIXTEEN, equal to the non-drain groups rowed (INT-6 method). The smoke workflow parses, and the new step sits in `closeout-smoke` between the add-organization step and the protection-generator step, with no `continue-on-error`. Gate-efficacy declarations 50/50; workflow concurrency CLEAN.
- **Count-structure:** 0 FAIL rows on W2 paths (control: the same filter counts all 6 FAIL rows, every one outside W2, the same 6 W1 recorded). Over the two changed Markdown files alone: 2 files read, 0 pairs examined, controls PASS. The `COUNT-BASELINE-SHIFTS` conditional does not fire for W2.
- **Links:** `check-release-links.py --roots core release docs .github --top-level-md --check-anchors --anchors-hard-fail --files` and `check-doc-links.py --require-targets` over `docs/module-apis.md` and `core/deploy/tools/README.md`: 0 findings from each. Control: a planted file with one broken link and one missing anchor exits 1 under each.
- **Process catalog:** no catalog page cites a W2 file by line (control: 27 citations into `update.sh`). `build --check` differing=0; `anchors resolve --check` reads 486 citations, 325 current, 161 moved, 0 gone, 0 ambiguous, the W1 figures (DEV-15); the page-validation errors are the 3 W1 recorded.
- **Plan verifier** (`verify-release-plan.sh` on this file, at `131047f62`, and again at `2a046b701` with this section written): exit 3 both times; 9 PASS, 7 FAIL, 21 SKIP, 0 ERROR over 37 records. W2's two File Change Matrix additions (FCM-4, FCM-5) moved to PASS. #9288's three rows are declared-deferred to the resolver suite, green above. Each remaining FAIL sits in a later wave's section: AC-2, CIAC-3 and FCM-6 (W3); AC-4, FCM-7 and FCM-8 (W4); FCM-9 (W5).
- **Sync:** no W2 path is a member of the mirror pair-set (9 members, all `core/rules/*.md`) or a row of the hook publish set (21 rows; its one `core/deploy/tools/` row is `path-leak-patterns.sh`), and `install.sh`, `update.sh` and `docs/scripts/setup-workspace.sh` name none of the composer, `_frontmatter.py` or the resolver (control: the same three name `lib-instance-path.sh` or `path-leak-patterns.sh` 21 times). The composer has one tracked copy. No W2 file is a skill or a skill package.
- **Close-keyword check:** the commit arm exits 0 before every push.
- **Post-push mergeability:** each push read MERGEABLE / BLOCKED at the pushed head (CLEAR).
- **CI:** not waited on, per the brief; the hub reads the required contexts at this head.
- **Control firings:** 1 to 7, the worktree-isolation guard refused compound or unverifiable commands (a chained `git`, a heredoc, a pattern option, a format string, a `.github` operand beside a pipe), each re-issued as a plain command; 8, `BLOCK-DESTRUCTIVE-022` refused a scratch shell script for the mergeability read, which then ran as one inline `gh` call.

### W3 — #9287

- **Commits** (each signed, one trailer): `51bec2a46` merges `origin/main` at `192c0b844` (the v6.01 Stage 13 corpus update, seven release-corpus files, none a W3 file) before W3's first commit, which settles DEV-33; `b267a9a85` the migration harness's per-run redaction and its CLI arm (Changes 15 and 16, applied from the supplement's diffs); `69b884726` the generator's roster join, exemption filter, zero-record write and `roster-unassigned` count, the suite, and the shared `persons_by_id` (Changes 8 and 9); `8d4ac82af` `add-organization.py --migrate-protection`, the twelve `pm1_` arms and the generator suite's M-1 (Changes 5 and 6); `c05b880d3` the extractor as an entry point that writes nothing, the template's hint lines and the two rebuilt packages (Changes 1 and 2); `d42b90724` the docs, the coverage graph, the tools README, the exemption example, S-08, `.gitignore` and the entity model (Changes 3, 4, 7, 10, 11, 12 and 13); `6513c7ab8` this evidence section, which also adds the `pm1_` bullet to the suite's docstring; `9149a6398` DEV-51 and the CI read; plus the commit that adds the extractor smoke below and corrects the runbook's step-1 sentence in `docs/organizations.md`, which now says the generator writes an owned or attributed roster line under its organization. `git log --first-parent --format='%h %G?'` from the W2 head reads `G` on every commit. Fifteen of the sixteen surfaces are built, and Change 14 is the operator's; `git diff --name-only 51bec2a46` lists 20 paths, those fifteen, the four package files and this plan, so no file outside the block. W3-PX is skipped: PR #9259 is open at `2d1d2c723`, so the conditional does not fire.
- **W3 completion command:** the whole command under bash exits 0. Limb by limb: `>>` in the extractor 0; `# [EXEMPT_VALUE]` in the example 1; harness `--self-test` exit 0, 22/22, with `PASS preview-redact` and `PASS run-redact` (2); `test_migration_harness.py` exit 0, 18/18, `PASS dr4b_run_id_modes_redacted` 1; `test_add_organization.py` exit 0, 33/33, `^PASS pm1_` 12, `PASS pm1_preview_redacted` 1; generator suite exit 0, 78/78. Controls: the pre-W3 extractor counts `>>` once, and the same `pm1_` count tested against 13 reads false.
- **9287/INT-7 and the hub's pair:** `pm1_preview_redacted` carries the hub's unreadable-input pair. With the `--map` file at mode 0, and separately the flat list, each run exits 2, prints the fixed `--migrate-protection stopped: Permission denied reading the map` or `… reading the flat list` line, and carries none of the arm's eight tokens; control: the same files readable exit 0. The `pm1_` count stays 12.
- **Mutation probe** (each one exact replacement in the committed tool, the suite run against it, the original bytes written back and checked equal; no `git` restore): 7 of 7 killed. A report line naming a head id fails `pm1_preview_classes` and `pm1_preview_redacted`; ids on another report line fail `pm1_preview_classes`; an unredacted harness preview fails `pm1_preview_redacted`, naming all eight tokens; a stopped line carrying the exception's text fails the hub's pair; a map refusal echoing its organization fails `pm1_map_refusals`; a head left without its finding fails `pm1_missing_head_finding`; a renamed deletion line fails `pm1_filtered_rows_listed`.
- **Self-tests:** add-organization `--self-test` 8/8, with the new `migrate-protection-classes` arm; `render-shape` passes, so `render_organization` is byte-identical after `_render_protection` was factored out.
- **Generator suite:** 78/78, the 36 W1 arms and W3's R-1 to R-11, X-1 to X-6, Z-1, Z-2, S-1, H-1, U-1 and M-1. R-11 reads 39 runs of preview, `--apply` and `--check` over the R-3 and Z-1 fixtures, stdout and stderr: no organization id, record file name, protection value or roster value (control: the Z-1 roster file holds the values).
- **#9287 AC reads:** AC-2 limb 1, `>>` 0 (baseline 1), control `roster` 9 (15 at baseline, non-zero after); limb 2 is reader-graded on R-3 (i) to (v) and R-9, all PASS, and on the template's hint line, which says the hint never satisfies § 3.0d. AC-3: H-1 PASS. AC-4: the extractor's header and the coverage graph's § 3.3 each carry `governs only` once and `enforce mode` 0 times (control: the pre-W3 extractor carries `enforce mode` once); the roster template still carries one `enforce mode` line (DEV-40).
- **`deploy.sh --self-test`** (with `PMO_PEOPLE_ROSTER` and `PMO_LOCALIZED_NEEDLES` unset): exit 0; `starting assertion group PC` once; PC-0 to PC-10 present; no line starts with `FAIL` (control: 7 lines contain the word).
- **W1 completion command at `d42b90724`, limb by limb:** generator suite 78/78; the self-test as above; `test_instance_path_roundtrip.sh` refused again by `BLOCK-DESTRUCTIVE-022` and not re-attempted (DEV-13, CI); `test_warn_log_json_escape.sh` exit 0, 11/11; `json_escape_detail "` 13; gate-efficacy declarations 50/50; `build-hook-registry.py --check` in sync; count-structure FAIL rows on W1 paths 0 (control: the same filter counts all 6 FAIL rows, every one outside W1); retired seeder names outside `release/releases` 0 files (control: `scaffold_roster` finds 3); the v2.26 plan keeps `scaffold_needles` 3 times and `scaffold_localized_needles` twice.
- **W2 completion command:** resolver suite exit 0, 24 arms (23 PASS, 1 named SKIP, DEV-31); resolver `--self-test` exit 0, 12 arms named; composer `--self-test` exit 0.
- **Packages:** `deploy.sh --check-package-freshness` exit 0, 55 packages content-fresh. Control at `c05b880d3`: one extra template line makes exactly `comms-writer` and `ppm-agent` STALE, and the template was then restored byte for byte.
- **Extractor smoke:** the extractor ran in a synthetic sandbox (one employer record, Organization A; a roster naming Person B; no list), with `CLAUDE_WORKSPACE_ROOT`, `PMO_INSTANCE_PATH`, `PMO_PEOPLE_ROSTER` and `PMO_LOCALIZED_NEEDLES` each set to it, none of them set before. It exits 0; the generator writes the list with Organization A and Person B under the record's organization at `confidence=high` and an empty `neutral` block, at mode 0600 (`add 2`). A second run reads `current; nothing to write`, with the list and the roster hash-equal before and after. With the roster pointed at an absent file it exits 0 and says there is nothing to extract.
- **Process catalog:** `anchors resolve --check` reads 486 citations, 325 current, 161 moved, 0 gone, 0 ambiguous, the W1 figures (DEV-15). No catalog page names a W3 tool (control: 3 pages cite `update.sh` by line).
- **Links:** `check-release-links.py --roots core release docs .github --top-level-md --check-anchors --anchors-hard-fail --images --files` over the five changed Markdown files: 0 broken links, 0 missing anchors. Control: a planted file link and a planted cross-file anchor are both reported, exit 1. Neither checker reads a same-page anchor, so a slug read covered them: 11 in `docs/organizations.md`, 0 unresolved (control: a made-up slug is not found). `check-doc-links.py --require-targets` with the tracked base allowlist: 0 findings; control: exit 1 on the planted link.
- **Literal texts:** a script read finds each of Change 3's seven literal texts exactly once in `docs/organizations.md` (the three "People on the roster" sentences, the "Migrating" paragraph, and the flat-list, roster and exemption rows); control: one changed word reads 0. The exemption example is byte-equal to the design's first five lines and the W3-EX placeholder. `.gitignore`: `check-ignore` reports the exemption name ignored by line 52, at any depth, and the `.example` not ignored.
- **Reference sweeps:** the § 3.3 heading rename: 0 anchors into the old heading before the change (41 lines name the file, none with that anchor) and none after. No path outside the release corpus still says the extractor feeds or appends to the list, except the template's header (DEV-40).
- **Identity scan:** the added lines of every W3 commit carry none of eight identity needles, read case-insensitively (control: each needle planted is found).
- **Sync:** no W3 file is a member of the rules mirror pair-set (nine `core/rules/*.md` members). `install.sh`, `update.sh` and `setup-workspace.sh` seed the roster from the template only when no roster exists, so the hint line reaches new rosters and an operator adds it to an existing one by hand. The two rebuilt packages reach the skills tree at the Stage 12 deploy.
- **Plan verifier** (`verify-release-plan.sh` on this file at `d42b90724`, before this section): exit 3; 11 PASS, 4 FAIL, 21 SKIP, 1 UNRUNNABLE, 0 ERROR over 37 records. W3's FCM-6 and CIAC-3 read PASS. #9287 AC-2 reads UNRUNNABLE: limb 1 PASS and limb 2 reader-graded (above). Each remaining FAIL sits in a later wave's section: AC-4, FCM-7 and FCM-8 (W4); FCM-9 (W5).
- **Close-keyword check:** the commit arm exits 0 before every push.
- **Post-push mergeability:** each push read MERGEABLE, and BLOCKED by the draft state and required contexts, at the pushed head (CLEAR): `b267a9a`, `69b8847`, `8d4ac82` (UNKNOWN on the first read), `c05b880` and `d42b907`.
- **CI:** not waited on, per the brief. One read at `d42b90724`: 64 check runs, 51 success, 3 failure, 10 cancelled by the next push. The failures are CodeQL (alerts 9 and 10, DEV-19 and DEV-51) and the two process-catalog gates (DEV-15). The hub reads the required contexts at this head.
- **Control firings:** 1, 2, 5 to 8, 10, 11 and 12, the worktree-isolation guard refused compound or unverifiable commands (a chained `git` with a temp-file step, a redirect into a message file, a `cd` loop, three heredocs, a `HOME` override, a `git show` inside a loop, a search pattern holding a shell keyword), each re-issued as plain commands or through the file tools; 4 and 14, `BLOCK-DESTRUCTIVE-022` refused `test_instance_path_roundtrip.sh` (DEV-13), the second time on a re-run of the W1 command that should not have been tried; 9, `BLOCK-DESTRUCTIVE-020` refused a reduced `PATH` (DEV-44); 13, `BLOCK-DESTRUCTIVE-022` refused a shell `-c` whose operand named a scratch `.sh` copy, re-run as plain reads; 15, the harness's removal-safety check refused a variable-presence probe written in a shell-specific expansion it could not parse, re-issued in plain syntax (it deleted nothing). Number 3 was a search-tool error, not a control.
- **Routed to the hub, not built here:** `deploy.sh`'s group-PC fixture runner does not unset `PMO_PEOPLE_ROSTER`, so after W3 a shell that exports it would make the PC fixtures read the live roster (the fix is in `deploy.sh`, outside the block); the template's header line (DEV-40).

### W4 — #8332

- **Commits** (each signed, one trailer): `8e68e09a7` the hosted-body reader and the memory-reference shape as shared libraries, with the memory-reference workflow, `deploy.sh`, `setup-workspace.sh` and the CI layout carrying them (Changes 5 to 10); `7ecba13fd` the path-leak guard and its suite (Changes 1 and 3); `a7fec80ed` the scope-segregation guard and its suite (Changes 2 and 4); `44e6152ab` the ghsa-g9g6 fail-closed arms (Change 13); `4a1c12676` the gh api convention's § 2.2 and its Tier-A table, `docs/module-apis.md` line 183, C-061 and its regenerated view (Changes 11, 12, 14 and 15); `fa329bcb4` R1; `118c30d22` R2; `feca54181` the path-leak suite's two greps read from here-strings (DEV-62); `9578ed0cc` R3; plus this evidence commit. `git log --first-parent --format='%h %G?'` from the W3 head `07ab96438` reads `G` on all ten, and each carries only the noreply trailer. `git diff --name-only 07ab96438 9578ed0cc` lists 22 paths: the block's 15, R1's six (two text files and four package files), R3's generator suite, and R2's `deploy.sh`, which is also a block path. No file outside the block and the three carry-overs.
- **W4 completion command, limb by limb** (each limb run as its own command; the worktree guard refuses the chained form): both libraries exist; `hosted_body_extract` once in each hook; `hosted_body_canary` twice in each; the reader carries `LC_ALL=C` 5 times and `written-in-command` 3 times; the workflow names `core/hooks/lib/memory-ref-patterns.sh` 3 times; the path-leak suite carries `body-file` 50 times and `--input` 7 times; the scope-segregation suite carries `body-file` 23 times and `gh api` 7 times. From the source tree: path-leak 52/52, scope-segregation 48/48, ghsa-g9g6 68/68. In the CI layout rebuilt at the head with `setup-ci-layout.sh`: 52/52, 48/48, 68/68, and ghsa-xxjm 37/37. From the source tree ghsa-xxjm reads 33/37: those four arms need the path-leak primitive beside the hooks, and the source tree keeps it in `core/deploy/tools/`.
- **RED to GREEN:** the new path-leak suite against the pre-W4 hook at `07ab96438` reads 31/52, 21 FAIL, every new reader, memory, FM, PR and CD arm; against W4, 52/52. The new scope-segregation suite against `7ecba13fd`'s hook reads 35/48, 13 FAIL, every new arm except AT-2, which the old pattern also passed because its operand is unquoted; against W4, 48/48. ghsa-g9g6 grows from 45 to 68 arms.
- **INT-1:** the old body-file pattern (`--body-file[[:space:]]`) counts 1 before and 0 after in each hook. CIAC-4's `pmo_localized_needles` reads 3 in the scope-segregation hook, unchanged.
- **Fail-closed (W4-PR1):** under enforce and warn, an awk fault injected into the reader, a malformed `--input`, a reader that reports ok and reads nothing, and each library absent. Path-leak reads INPUT-NOT-EVALUATED or PRIMITIVE-MISSING and scope-segregation SEG-002, exit 2 under enforce and 0 under warn, never 1. With the memory-reference library absent, scope-segregation still blocks the planted body with SEG-004. Each fault is asserted present in the copied layout before its run, and four control arms read BLOCK and ALLOW with both libraries present (DEV-57).
- **Scope-segregation arms:** 14 new arms, each tagged `[dest:public]` and one form: `[form:body-file-quoted]` 5, `[form:body-file-var]` 6, `[form:gh-api-input]` 3. No `[dest:private]` arm (W5).
- **Other suites the change reaches:** `test_refresh_hooks.sh` 83/83; `test_validate_install.sh` 51/51; `hook-fail-closed.test.sh` 75/75; `check-hook-dep-hardening.sh` OK (no hard-coded `jq` path, every resolver sourced from `lib/dep-resolve.sh`); the hooks CI runner `test-runner.sh`, in a layout built at `118c30d22`: AGGREGATE PASS 6767, FAIL 1, over 30 suites, with the path-leak suite 52/52, scope-segregation 48/48, ghsa-g9g6 68/68 and ghsa-xxjm 37/37. The one failure is `setup-ci-layout.test.sh`'s LAYOUT-FRESH-01, which read the layout stale because the path-leak suite's source changed after the build (`feca54181`). Rebuilt at `9578ed0cc`, `setup-ci-layout.test.sh` reads 32/32 with LAYOUT-FRESH-01 passing, and the layout's path-leak suite reads 52/52. An earlier run of that suite while the runner was live read the same arm stale on `.claude/hooks/.mode`, which the runner rewrites. `BLOCK-DESTRUCTIVE-022` refused `test_rehome_hook_wiring.sh`, `test_doctor.sh` and `test_verify_session_config.sh` (not allowlisted), and none was re-attempted; the first drives only `setup-workspace.sh --rehome-hook-wiring` and `--refresh-hooks` and runs no hook. A sweep for test layouts that run either guard, by hook name and by co-deployed library, finds one built by hand without the reader: the generator suite (DEV-60, fixed by R3).
- **W1 completion command, limb by limb** (read at `118c30d22`; after it only the generator limb changed, and it was re-run at `9578ed0cc`): generator suite exit 0, 78/78 at `9578ed0cc` (R3). Before R3 it read exit 1, 74/78: P-1 to P-4 FAIL, the filing guard reading `error(exit 2)` on every body, the control body included (DEV-60). After R3, P-1 6/6, P-2 5/6 (its prior count), P-3 and P-4 0/6, and the log carries no `filing guard=error` line (4 before). `deploy.sh --self-test` exit 0, `starting assertion group PC` once, PC-0 to PC-10 present, no line starts with `FAIL` (control: 7 lines contain the word); `test_instance_path_roundtrip.sh` not run (DEV-13); `test_warn_log_json_escape.sh` 11/11; `json_escape_detail "` 13; gate-efficacy declarations 50/50; `build-hook-registry.py --check` in sync; count-structure FAIL rows on W1 paths 0 (control: the unfiltered count is 6, none on a W4 path); retired seeder names outside `release/releases` 0 files; the v2.26 plan keeps `scaffold_needles` 3 times and `scaffold_localized_needles` twice.
- **W2 completion command:** resolver suite exit 0, 24 arms; resolver `--self-test` exit 0, 12 arms named; composer `--self-test` exit 0.
- **W3 completion command, limb by limb:** `>>` in the extractor 0; `# [EXEMPT_VALUE]` 1; harness `--self-test` exit 0 with `PASS preview-redact` and `PASS run-redact` (2); harness suite exit 0, `PASS dr4b_run_id_modes_redacted` 1; add-organization suite exit 0, `^PASS pm1_` 12, `PASS pm1_preview_redacted` 1; generator suite 78/78 at `9578ed0cc`. The command reads true at the head; before R3 it was false on the generator limb alone (DEV-60).
- **#8332 AC reads:** AC-1 to AC-3 are deferred to the suites above, which pass; AC-3's floor, `body-file` at least 11 in the path-leak suite, reads 50, and the unquoted literal arm is byte-unchanged. AC-4 limb 1: `core/hooks/lib/` in the workflow, 3 (baseline 0). Limb 2, reader-graded: the path-leak arm "auto-memory index line in a `--body-file`" blocks through the shared library, with an `allow-memory-ref` control that allows and a single-segment token that is not a reference.
- **Plan verifier** (`verify-release-plan.sh` on this file at `118c30d22`, before this section): exit 3; 13 PASS, 1 FAIL, 21 SKIP, 2 UNRUNNABLE, 0 ERROR over 37 records. FCM-7 and FCM-8, the two library ADDs, read PASS; #8332 AC-4 reads UNRUNNABLE (limb 1 PASS, limb 2 reader-graded, above); CIAC-4 PASS. The one FAIL is FCM-9, W5's (DEV-61).
- **Process catalog:** `build --check` reads 15 generated files, differing 0, after C-061 changes. `anchors resolve --check` reads 486 citations, 281 current, 205 moved, 0 gone (W3: 325 and 161), and nothing is rewritten (DEV-15). W4 edited two files that a page cites by line: `core/deploy/deploy.sh` and `docs/scripts/setup-workspace.sh`. No page cites a hook, the standard, `docs/module-apis.md`, the workflow, `setup-ci-layout.sh` or the register by line.
- **Links:** `check-release-links.py --roots core release docs .github --top-level-md --check-anchors --images --files` over the four changed Markdown files (the gh api convention, `docs/module-apis.md`, `docs/organizations.md` and the controls view): 0 broken links. It also reports 2 missing anchors, which are warn-mode: the same `#host-binding-leakage-class` link twice in the gh api convention, present on `main` before W4. `check-doc-links.py --require-targets` over the same four: 0 findings; its `--self-test` passes 12 fixtures. Control: a temporary untracked probe file under `docs/` with a planted missing-file link is reported by both checkers (exit 1), and its planted cross-file anchor by `check-release-links.py`; the resolving link beside them is reported by neither; the probe was then removed. W4 adds no link. `deploy.sh --check` Check 14 (warn-mode) reports 3 broken line anchors, each in a process-catalog page citing `install.sh` or `update.sh` past its last line (W1's edits, DEV-15), and none on a W4 file.
- **`deploy.sh --check` Check 79:** the control arm discriminates over its synthetic tree. The map-closure arm reads OK: 16 derived publish acts equal the 17 declared publishable rows, less 1 presence-optional, so the declared map carries both new libraries. The advisory, operator-local byte-parity arm reports three stale deployed copies, each one source commit behind: the two W4 hooks, and W1's `git-pre-commit-pii.sh`. It also reports `lib/hosted-body.sh` and `lib/memory-ref-patterns.sh` as declared but absent from the deployed tree (MATCH 31, DRIFT 3, NOT-DEPLOYED 2). That is the expected state before the Stage 12 `--refresh-hooks`; this session deployed nothing. The run as a whole exits 1 with 23 findings across other checks, which were not read, per the brief.
- **Packages:** `deploy.sh --check-package-freshness` exit 0, 55 packages content-fresh, after R1's rebuild.
- **Memory-reference and identity scans:** the operator-memory-ref gate's pattern, emulated over every added line of `git diff 07ab96438` with this section included (1863 lines in 19 text files; the package archives excluded), finds one line: the pattern's own definition in `memory-ref-patterns.sh`, which declares the gate's override marker. No other file has a hit. Control: a planted two-segment entry name matches, and a one-segment near-miss does not. A home-path literal scan of the same lines reads 0; control: a planted `/Users/<name>/` path matches, and a `$HOME`-relative one does not. Every fixture is synthetic and assembled at run time.
- **Sync:** no W4 file is a member of the rules mirror pair-set. The two libraries reach a deployed hooks tree through `setup-workspace.sh` and `deploy.sh` (Changes 8 and 10) at the Stage 12 deploy; this session deployed nothing (the brief). The two rebuilt packages reach the skills tree at the same deploy.
- **R1, carried over for #9287 (`fa329bcb4`):** `operations/templates/people-roster-template.yaml` lines 9 to 11 become the design's four lines (Change 2, step 1): the generator writes the roster names into the PII pre-commit needle list, so a commit containing one is blocked wherever that hook is installed, and the mode dial governs only a missing or empty list. No other template line changes. `docs/organizations.md` § What the boundary does today now names the people roster as the generator's second source, in § Migrating step 1's terms. `comms-writer` and `ppm-agent` are rebuilt with `build-skill-packages.sh`; package freshness 55 content-fresh. No file is added.
- **R2, carried over for #9286 (`118c30d22`):** `deploy.sh`'s group-PC fixture runner `_pc_gen` now also unsets `PMO_PEOPLE_ROSTER`, beside `PMO_LOCALIZED_NEEDLES` and `PMO_INSTANCE_PATH`. `deploy.sh --self-test` exits 0, with group PC started once, PC-0 to PC-10 present and no line starting with `FAIL`, in two runs: one as is, and one with `PMO_PEOPLE_ROSTER` exported to a synthetic temporary roster. Control: with the one change reverted and the same override exported, the run exits 1 with `FAIL: PC-1` twice and `FAIL: PC-3` (3 failures). `deploy.sh` was then restored and checked equal.
- **R3, carried over for #9286 (`9578ed0cc`), the hub's decision on DEV-60:** `test_generate_protection_needles.py`'s `build_layouts()` copies `core/hooks/lib/hosted-body.sh` into the filing guard's layout beside `lib/dep-resolve.sh`. The reader sources nothing further, and it is the only library the guard gained in W4; the guard's other optional libraries were absent from the layout before W4 too, when the suite read 78/78. The suite reads exit 0, 78/78: P-1 6/6, P-2 5/6, P-3 and P-4 0/6. Control: the same suite before R3 reads 74/78 with four `filing guard=error` lines; after, none. No file is added.
- **SIGPIPE-idiom fix on a W4 surface (`feca54181`, DEV-62):** the path-leak suite's `log_case` reads its row and notice with `/usr/bin/grep -qF -- "$jpat" <<<"$row"` and `/usr/bin/grep -qE -- "$spat" <<<"$err"`. Discrimination, in bash: a mismatched row exits 1, a matching row 0, an empty here-string against a notice pattern 1, and a pattern that begins with `-` is read as a pattern (0). From the source tree the suite reads 52/52, and both CD-2 arms pass.
- **Close-keyword check:** the commit arm exits 0 before every push.
- **Post-push mergeability:** each push read MERGEABLE, and BLOCKED by the draft state and required contexts, at the pushed head (CLEAR): `7ecba13`, `44e6152` (four reads), `4a1c126` and `118c30d`. The push of `9578ed0` read CONFLICTING and DIRTY at the pushed head on all four reads (DARK): `main` gained PR #9259, and the hub has routed that merge and its conflicts to a separate rebase wave (decision D-S6-9259), so `origin/main` was not merged here although the brief's branch step names it. CI on the pushes after `118c30d` may not run while the pull request is conflicted; it was not waited on. This evidence push is read in the Stage 6 output.
- **Sub-tasks:** the 20 sub-issues are marked closed after the build, each naming its commit, rather than at each commit's landing as the sub-task body asks. The sync, plan-update and verification sub-issues are marked closed on this evidence commit.
- **CI:** not waited on, per the brief. One read at `118c30d22`: 64 check runs, 55 success, 5 failure, 4 in progress. Three failures are W3's: CodeQL (DEV-19 and DEV-51) and the two process-catalog gates (DEV-15). Two are W4's, and both are fixed at `9578ed0cc`. The SIGPIPE-idiom gate flagged the two suite lines DEV-62 changes (`feca54181`). Close-out automation smoke (macOS) runs the generator suite and read 74/78 on P-1 to P-4, the DEV-60 failure that R3 fixes. The hub reads the required contexts at the evidence head, once the conflict with `main` is cleared.
- **Control firings:** the worktree-isolation guard refused 13 compound or unverifiable commands: a `git -C` with a temp-file step; a `cd` with a heredoc append, a heredoc append to a case file and a status-plus-scan; a `cd` with an inline python edit of the g9g6 suite; a file listing piped to a search; a revert chained with a diff and the self-test; a restore chained with searches; a diff piped to a search; the chained W4 completion command; a pair of `git show` reads in one command; a link check over the `.github` root piped to a filter; and a wait loop over two background processes. Each was re-issued as plain commands, through the file tools, or as a log watch. `BLOCK-DESTRUCTIVE-022` refused 10: a variable-bearing scratch script path, the same script by literal path, a shell `-c` sourcing a library, a variable-bearing loop over the hook suites, the three test scripts above, the CI layout's copy of `check-hook-dep-hardening.sh`, and two read-only searches of the scope-segregation hook that it parsed as script execution (a pattern holding `. "\$`, read as an unclosed quote, and a `source` pattern beside the hook's path). Two were followed by the form the refusal names: the hook suites ran one by one by literal path, and the dep-hardening check ran at its allowlisted source path, `core/hooks/tests/check-hook-dep-hardening.sh`. The two searches were reads, not executions; the same lines were read through the file tools and a Python file read. The scratch script, the library sourcing and the three test scripts were dropped, not re-attempted in another form. No allowlist was edited, and the libraries ran only through the allowlisted suites.
- **Routed to the hub, not built here:** `block-external-seam-shape.sh`'s line citations of both hooks (DEV-58); the runtime's 60-second default against the reader's 120-second deadline (DEV-56); the scope-segregation scan loop's `printf | grep -q` under `pipefail` on a line over 64 KiB, the GHSA-xxjm class, which predates W4; in a C locale, ghsa-xxjm's long form passes the 65,536-character ceiling and reads not-evaluated; the path-leak guard scans bodies, not titles.

### W4b — rebase onto main (#9286, #9287)

- **Base:** the branch at `695d4c077`; `origin/main` at `15d2dcc79`, PR #9259's merge; merge base `192c0b844`. `git merge origin/main` (no rebase, squash or force-push) conflicted in exactly the seven files the hub named, and in no other.
- **Commits** (each signed, one trailer): `51bec70ec` the merge (parents `695d4c077` and `15d2dcc79`); `2b25035ab` the generator suite's hook layouts carry the in-repo home guard (DEV-65); `d7dbc7e47` W1-R10 item 1; `386874ffd` W3-PX; `dedf5050a` this section and DEV-64 to DEV-69; and the commit that corrects this section's W4 entry, which had said the merge changed no W4 file.
- **Conflict resolution:**
  - `install.sh`, `update.sh`, `docs/scripts/setup-workspace.sh`: the branch's retirement of the needle seeders wins, #9259's umask-077 copy form included; every other line #9259 added stays, its leak-risk policy calls with it. Each roster seeder's comment reads `# Created at the leak-risk policy (0600).` `update.sh`'s usage line reads "Skips: roster scaffold, the leak-risk mode" followed by #9259's remainder unchanged. Its surfaces-only header was combined the same way: the branch's "It does NOT scaffold the roster," then #9259's text from "run the leak-risk mode pass" on, unchanged. In the full update sequence, #9259's `apply_leak_risk_modes` call and its comment stay, and the next comment takes the branch's form, since #9259's names the retired seeder. Against the pre-merge head, each of the three files differs only by #9259's lines.
  - `core/deploy/extract-roster-needles.sh`: the branch's whole file; the merged file is byte-equal to the pre-merge head, so no #9259 line survives.
  - `core/standards/gate-efficacy-standard.md`: one conflict, at the end of the version-history table, where both sides appended a row. Both are kept, #9259's in-repo home content gate row first, because it reached `main` first, then the branch's Check 84 row. The register rows on each side merged without a conflict.
  - `bootstrap-workspace.md` and `regenerate-composition-surfaces.md`: 16 rows sat in conflict. 13 differ only in line numbers and take main's row. The other 3 take the branch's prose: scaffold-instance-seeds, designed vs built and scaffold-create-once-seeds. In those rows the roster seeder citations are re-cited to their post-merge lines and every other citation takes main's number (DEV-68). `anchors convert` on the two pages: pass, bare 0, converted 0.
- **Moved citations left for Stage 12** (`anchors resolve --check`, not `--write`): `bootstrap-workspace.md` 7 moved and `regenerate-composition-surfaces.md` 3 moved. Each is one of main's line numbers, moved by the merge's seeder deletions or by the branch's own earlier edits to the cited file. Whole catalog: 48 pages, 486 citations, 284 current, 202 moved, 0 gone. Page validation reads 3 errors, all `broken-anchor`: `install-platform.md` cites `install.sh` L241, and `update-platform.md` and `refresh-hook-bundle.md` cite `update.sh` L1417, each past the end of the merged file. The same three rows were already past the end at `695d4c077` (L238 of 211 lines, L1347 of 1331). The register arm reads 379 rows and the ID registry 212, with 0 findings.
- **`core/hooks/git-pre-commit-pii.sh`:** against `origin/main` it differs only by W1's absent-list message lines, two hunks naming the generator and `docs/organizations.md` § Protection. Against the pre-merge head it differs only by #9259's in-repo home guard lines: the header, the guard's staged and `--commits` calls, and the hook-directory resolution moved above the bypass exit.
- **W1-R10 item 5 read:** `_lib_leak_risk_is_backup_name` in `core/deploy/lib-leak-risk-modes.sh` (lines 160 to 167) returns true for a name equal to the base after one leading dot is stripped, or starting with the base and a dot after it. So it matches `<base>.bak.<stamp>` and `.<base>.tmp-<pid>`, and refuses the base itself. The second clause is DEV-66.
- **Item 7 sweep:** `git grep -l -wF -e scaffold_needles -e scaffold_localized_needles -- ':!release/releases'` reads 1 file at `51bec70ec` (the suite, 6 lines) and 0 at `d7dbc7e47` and after. The v2.26 plan counts read 3 and 2.
- **RED to GREEN:**
  - Leak-risk suite: 120 passed and 8 failed at `51bec70ec`. The failures are T8024-X1 and its sensitivity arm, and T8024-F1 to F3, each with its sensitivity arm. At `386874ffd` it reads 123/123: item 1 removes 3 arms and W3-PX 2.
  - Generator suite: 72/78 at `51bec70ec` (DEV-65), 78/78 at `2b25035ab`.
- **W2-A9:** the resolver suite reads 24/24, with `backup_parity_arm` PASS and 0 SKIP; the library is present at this head. Resolver `--self-test` and composer `--self-test` both read OK.
- **Completion commands, limb by limb** (the worktree guard refuses the chained form):
  - **W1:**
    - Generator suite 78/78.
    - `deploy.sh --self-test` with both overrides unset: exit 0, group PC started once, PC-0 to PC-10, no `FAIL` line.
    - `test_warn_log_json_escape.sh` 11/11, and `json_escape_detail "` counts 13.
    - Gate-efficacy declarations 51/51, and the hook registry is in sync.
    - Count-structure FAIL rows on W1 paths: 0. The 6 FAIL rows tree-wide fall outside them.
    - The sweep reads 0 files, and the v2.26 counts read 3 and 2.
    - The roundtrip limb is not run (DEV-13).
  - **W2:** green, as above.
  - **W3:**
    - `>>` 0, and `[EXEMPT_VALUE]` 1.
    - The harness self-test passes 22/22 with both redaction lines.
    - `dr4b_run_id_modes_redacted` 1.
    - The add-organization suite passes 33/33, with `pm1_` 12 and `pm1_preview_redacted` 1.
  - **W4:**
    - The counts are unchanged.
    - Path-leak 52/52, scope-segregation 48/48 and ghsa-g9g6 68/68.
    - ghsa-xxjm reads 33/37 from the source tree. Its four failing arms are the four W4 recorded, which need the path-leak primitive beside the hooks. In a sandbox layout built by `setup-ci-layout.sh --sandbox`, the suite's run was refused by BLOCK-DESTRUCTIVE-022. The CI job "Hook test harness (macOS)" and "(Linux)" in `install-tests.yml` runs it. Of the 23 paths W4 changed (`git diff --name-only 07ab96438 695d4c077`), the merge changed 3: the controls register, its generated hook-rule view and `docs/scripts/setup-workspace.sh`. It changed none of W4's hooks, hook libraries, hook suites or the layout helper; the only hook-tree files it changed are the git-hook PII and home-guard files and their suites.
- **Other suites:**
  - The PII hook suites: commit 12/12, env-inputs 38/38, push 59/59, home guard 40/40.
  - `test_validate_install.sh` 72/72, and `test_tree_walk_skips_homes.sh` 29/29.
- **Generated outputs:**
  - Process-catalog `build --check`: 15 files, 0 differing.
  - `bypass-mode-readiness.md` is in sync with its sources.
  - Package freshness: 55 packages content-fresh.
  - `renumber-adr.py --detect`: anchor 246 on `main`, and this tree adds no ADR. So main's ADR-246 and the sibling milestone's ADR-247 need no renumber.
- **Version:** `git ls-remote --tags origin 'v*'` reads 250 tags. `v6.05` peels to `15d2dcc79`, and `v6.06` is absent. `claim-version.sh --sha 386874ffd --bump minor --dry-run` reads "would claim v6.06" (DEV-69). `claim-version.sh --verify-stamp` exits 0.
- **Plan verifier** at `386874ffd`, before this section: exit 3; 13 PASS, 1 FAIL, 21 SKIP, 2 UNRUNNABLE, 0 ERROR over 37 records, over the range `15d2dcc79..386874ffd`. The one FAIL is FCM-9, W5's (DEV-61).
- **Close-keyword check:** the commit arm exits 0 before every push.
- **Post-push mergeability:** MERGEABLE, and BLOCKED by the draft state and required contexts, at each pushed head (CLEAR): `2b25035`, `d7dbc7e`, `386874f` and `dedf505`. The branch is no longer DIRTY (DEV-63).

### W5 — #9289

- **Base:** head `7b81bf273`, with `origin/main` at `15d2dcc79` (D-S6-W5 item 4). No merge of `main` was needed during the wave.
- **Commits** (each signed, one trailer): `407e3e665` the stale-count comments (#9286 carry, DEV-67); `910cde743` the tracker-config parser and the template's organization binding; `1424fd3a7` the filing guard's organization scan and its suite; `8c39ea354` the generator suite's filing-guard layout carries the parser and the resolver (#9286 carry); `14c3d345c` Check 85, the Check 36 key set, the publish rows, the install and CI layouts; `8b4c87fd7` the readiness fragment and the regenerated index; `e34dfe7dc` the controls register rows, the C-067 statement, the PF-1 catalog page and the regenerated views; `f39cd53f7` the schema, standards, docs and allowlist, with Check 85's gate-efficacy coverage and version-history rows; `ef082ee65` intake-desk fact 3 and its package; `d7c1f5964` Check 85's flip-decision row and the corrected version-history row (DEV-70); `2c130c63f`, which adds this section; and the commit that corrects DEV-74, DEV-75 and this section's suite and firing lines.
- **W5 completion command:** every limb reads GREEN except one, the install-time resolver `--self-test` in `docs/scripts/setup-workspace.sh` (W5-FM8, held; DEV-74), so the command prints `RESULT: RED`. The worktree guard refuses the chained form, so the limbs ran as a transcription and the closed-key sweep as its own command: 13 lines match the sweep's pattern, every one naming `organization`, so the residual reads 0.
- **Suites:**
  - `block-scope-segregation.test.sh`: 113/113.
  - `test_check36_drift_classes.sh`: 15 passed, 0 failed, with the `organization` key arm and its `organization_id` near-miss control.
  - `deploy.sh --self-test` (both overrides unset): exit 0, no line starts with `FAIL`, groups TO and PC each started once, TO-0 to TO-11 present.
  - `test_advisory_emitter_contract.sh`: 19/19 at `d7c1f5964`, with Check 85's coverage and flip-decision rows in. `test_gate_efficacy_declarations.py`: 51/51.
  - `ghsa-xxjm-long-input-matchers.test.sh`: 33/37 from the source tree, the same four failing arms W4b recorded there (two path-leak, two SEG-004). The source-tree run does not separate W4b's cause, the path-leak primitive absent beside the hooks, from a W5 cause. The two SEG-004 arms read exit 0 with empty stderr (the guard allowed). That matches the config-root mismatch at the suite's lines 156 to 166 and 218: the suite writes `operator.toml` under `HOME`, and the parser reads `PMO_PLATFORM_CONFIG_ROOT`. This is SC-2 (DEV-75).
  - `ghsa-g9g6-primitive-fail-closed.test.sh`: 57/68 from the source tree. Each of the 11 failing arms is the filing guard's `LIB-MISSING` fail-closed refusal naming `lib/tracker-config.sh`, a file that exists only from W5 and that the suite's layout does not copy: SC-1 (DEV-75). W4 recorded 68/68 in its CI layout.
  - `test_refresh_hooks.sh`: 81 passed, 2 failed from the source tree during W5: arms 9-control and 18-M, exit 74, the same with and without W5's `deploy.sh` edits. This is SC-3 (DEV-75); W4 recorded 83/83. A scratch probe of SC-3's patch was refused by `BLOCK-DESTRUCTIVE-022` and not re-attempted, so the patch is unverified; the CI job "Shell harness (macOS)" in `install-tests.yml` runs the suite.
- **CIAC-1 and CIAC-2** (§ 6 P-CIAC, one suite run): `[form:body-file-quoted]` 12 `[dest:private]` and 9 `[dest:public]` PASS lines; `[form:body-file-var]` 7 and 7; `[form:gh-api-input]` 2 and 4. Floors: `body-file` 89, `gh api` 14. `verify-release-plan.sh --ciac-lint`: declared=5, parsed=5, clean=2, declared-deferral=3, flagged=0.
- **Skill edit:** intake-desk fact 3 in a `pmo-skill-editor` session (D-S6-W5-2). `test_intake_mode_c_body_abstraction.sh` 20/20, `safety-read` PASS. `build-skill-packages.sh intake-desk` rebuilt the package and its sidecar. `deploy.sh --check-package-freshness`: 55 rostered packages content-fresh. Version per DEV-76.
- **`deploy.sh --check`** at `ef082ee65`: exit 1, 7 issues, none in a check W5 changed.
  - Check 7: all 55 rostered packages content-fresh.
  - Check 10: 51 migrated skills, 35 OK and 16 with the pre-existing warn-mode missing-trailer line. Intake-desk is not among the migrated skills.
  - Check 36: 77 tie-drift signals (mode=warn), none naming a tracker or the `organization` key.
  - Check 62: all 71 register resolution pointers resolve (70 before W5). At `d7c1f5964` the check's own pointer pattern counts 72 (62 `runner-def`, 10 `runner-src`), and the added pointer names an anchor `core/deploy/deploy.sh` carries.
  - Check 79: the publisher closure holds, 20 derived publish acts against 21 declared rows less 1 presence-optional. Its advisory byte-parity arm reports 3 stale deployed hooks and 6 declared libraries absent from the deployed tree, W5's four among them (`tracker-config.sh`, `resolve-path-organization.py`, `compose-portfolio.py`, `_frontmatter.py`). A deploy republishes them.
  - Check 84: NOT-EVALUATED, no Organization records in this workspace.
  - Check 85: `0 findings (trackers=0 bound=0 organizations=0)`.
  - The 7 issues: 3 intake-desk DRIFT lines (the installed copy, the package and the user-local mirror, expected until deploy); 2 roster-template DRIFT lines (pre-existing); and the `release-body-drift` and `count-structure` FAILs (pre-existing, citing no W5 path).
- **W1 to W4 completion limbs:**
  - **W1:** generator suite 78/78, P-1 to P-4 reading the filing guard as flagged or clean and no `filing guard=error` line; `test_warn_log_json_escape.sh` 11/11, `json_escape_detail "` 13; gate-efficacy declarations 51/51; the readiness index in sync; the retired-seeder sweep 0 files (control: `scaffold_roster` 4 files).
  - **W2:** resolver suite 24/24; resolver and composer `--self-test` OK.
  - **W3:** `>>` in the extractor 0; `# [EXEMPT_VALUE]` in the example 1; harness `--self-test` 22/22; `test_migration_harness.py` 18/18; `test_add_organization.py` 33/33.
  - **W4:** path-leak 52/52; scope-segregation 113/113 (W4's 48 plus W5's arms); ghsa-g9g6 and ghsa-xxjm as above.
  - Leak-risk suite 123/123; shellcheck per DEV-78.
- **Generated outputs:** process-catalog `build --check`: 15 files, 0 differing. Page validation: 4 errors, the 3 pre-existing LNK001 line anchors past the end of `install.sh` and `update.sh`, and R2 for C-458 to C-461 (SC-4, DEV-71); the R2 finding is the only one W5 adds.
- **Doc links:** `check-doc-links.py --require-targets` over the nine slice-6 documents: 0 findings. `check-release-links.py --check-anchors` on the same files: exit 0; its warn-mode anchor findings are all on lines W5 did not add.
- **Files a catalog page cites by line, edited here:** `core/config/operator.toml.template`, `core/deploy/deploy.sh`, `core/rules/bypass-mode-readiness.md`, `core/standards/gate-efficacy-standard.md`, `docs/scripts/setup-workspace.sh` and `update.sh`. `anchors resolve --check` at `d7c1f5964`: 487 citations over 48 pages, 281 current, 206 moved, 0 gone; W4b read 486, 284, 202 and 0. The moved citations are left for the Stage-12 rewrite; `anchors resolve --write` was not run. PF-1 ran `anchors convert` on `check-workspace-config-surfaces.md` only.
- **Plan verifier** (`verify-release-plan.sh` on this file at `d7c1f5964`, before this section): exit 0; 14 PASS, 0 FAIL, 21 SKIP, 2 UNRUNNABLE, 0 ERROR over 37 records. FCM-9, the `core/hooks/lib/tracker-config.sh` ADD, reads PASS (DEV-61). The two UNRUNNABLE rows are #9287 AC-2 and #8332 AC-4, each with a reader-graded limb (W3 and W4 above).
- **Close-keyword check:** the commit arm reads CLEAN before every push.
- **Control firings:** `BLOCK-DESTRUCTIVE-022` five times: scratch CI-sandbox suite runs, sourcing the parser in scratch, the SC-3 probe, and a false positive on a `find -prune` listing. Each was rerouted to a plain read or not re-attempted, with no bypass. `BLOCK-DESTRUCTIVE-023` once, on a scratch suite run that set `PMO_SCOPE_GUARD_ROOT` as a command prefix; the run was repeated without it. The PII pre-commit guard once, on a synthetic phone-number literal; the value is now assembled at runtime. The worktree-isolation guard six times, on compound git commands, a listing piped to grep, an inline command whose text named git, and a heredoc python step; each was split into simple commands or a scratch script.
- **Post-push mergeability:** MERGEABLE, and BLOCKED by the draft state and required contexts, at each pushed head: `407e3e6`, `910cde7`, `8c39ea3`, `14c3d34`, `8b4c87f`, `e34dfe7`, `f39cd53` (first read UNKNOWN, re-read MERGEABLE), `ef082ee`, `d7c1f59` and `2c130c6`.

### W5b — #9289 (FM-8 and SC-1 to SC-4)

- **Base:** head `648d72f52`, with `origin/main` at `15d2dcc79` at the start. By the SC-3 push `origin/main` had moved to `221e9651e`: PR #9551, the v6.05 Stage 12 chore, which changes `release/releases/RELEASE_LOG.md` and `release/releases/plans/v6/v6.05_RELEASE_PLAN.md`, neither a file this branch changes. It was not merged (D-S6-W5 item 4), and the release PR still reads MERGEABLE; the hub decides.
- **Commits** (each signed, one trailer): `be7d02b61` SC-4, `highest_minted_id` to C-461; `89ffad647` SC-1, the primitive fail-closed suite's layout carries the tracker parser and pins the config root; `69697c219` SC-2, the long-input matcher suite writes its `operator.toml` at the config root it passes; `22d6fabbf` FM-8 (D-S6-W5-3); `ade9ad9e5` SC-3, the refresh suite's mirror carries the resolver set and the schema, with arm 9e (DEV-81); and the commit that adds this section (DEV-79 to DEV-81, FCM rows 26 to 28).
- **FM-8, where the schema is published.** The read found three sites that publish the resolver, and the schema now sits beside it at each: `hook_publish_set()` in `deploy.sh` (a `co-deployed-lib` row), `install_hooks` in `setup-workspace.sh`, and `layout_put` in `setup-ci-layout.sh`. `update.sh` publishes no hook itself; its Phase 5c delegates to `setup-workspace.sh --refresh-hooks`. Check 79 needed no change: Arm A derives its publish acts from the `_src`/`_dst` pairs in `install_hooks()`, and Arm B compares every publishable row.
- **FM-8, the deployed-shape proof** (`${SCRATCH_BASE}/spoke-6-9432-OgBAUN/sbx/.claude/hooks/lib/`: the resolver, `compose-portfolio.py`, `_frontmatter.py` and the schema, with `lib-instance-path.sh` one level up): `--self-test` exits 0 and names `ownership-table` among its arms. With the schema removed it exits 1 with `FAIL ownership-table` and no other FAIL line. Both results hold with junk values in `PMO_INSTANCE_PATH`, `CLAUDE_WORKSPACE_ROOT`, `XDG_DATA_HOME`, `PMO_LOCALIZED_NEEDLES` and `PMO_PEOPLE_ROSTER`, and under `/usr/bin/python3`. No live `.claude/` tree was touched.
- **Check 79 over a sandbox deployed tree** holding only the schema copy (`CLAUDE_WORKSPACE_ROOT` at the run directory): the publisher closure holds both directions, 21 derived publish acts against 22 declared rows less 1 presence-optional (W5 read 20 and 21). Arm B's denominator reads `deployed_population=1 MATCH=1 DRIFT=0`, so the schema pair was compared and matched. With one byte of that copy changed it reads `MATCH=0 DRIFT=1` and names `lib/entity-field-schemas.md`, the sensitivity arm. Its control line shows the comparison path reporting DRIFT on a one-byte flip over a synthetic tree.
- **Install-time self-test, per flow.** `refresh_hooks_flow`: observed by arm 9e (exit 74, the self-test's refusal and `FAIL ownership-table`, the resolver it created rolled back) and its control (exit 0 and the PASS line). `fresh_install`: `test_install_end_to_end.sh`'s real install exits 0 (71/71). `rebootstrap`: `test_refresh_hooks.sh` Case 12 routes to it (`12-mode`), and the bundle reads 46 files after it against 31 before, so no rollback ran. The call is unconditional outside `--dry-run` in both flows, so the self-test ran and passed there, but neither suite prints the installer's output. Those two flows are verified by reading plus a completed run, not by an observed PASS line.
- **Suites:**
  - `test_refresh_hooks.sh`: 85/85 (83 plus 9e and its control). Before SC-3: 81 passed, 2 failed (9-control and 18-M, exit 74, the closure assertion's refusal on the missing resolver set), the control for SC-3.
  - `ghsa-g9g6-primitive-fail-closed.test.sh`: 68/68 from the source tree.
  - `ghsa-xxjm-long-input-matchers.test.sh`: 33/37 from the source tree. All four failing arms report the path-leak primitive absent beside the hooks, W4b's cause: the two path-leak arms read `PRIMITIVE-MISSING`, and the two SEG-004 arms now read `BLOCK-SCOPE-SEG-003` (the primitive unavailable), where at W5 they read exit 0 with empty stderr. So the guard now reads the suite's `operator.toml` and reaches the public scan, and the config-root cause SC-2 targeted is gone. In the CI layout (`setup-ci-layout.sh` at the worktree root, removed afterwards) it reads 37/37, all four of those arms passing, and `ghsa-g9g6` reads 68/68 there.
  - Resolver suite: 25/25, all PASS, `backup_parity_arm` among them; `deployed_layout_self_test` FAILs when the sibling candidate is removed from `schema_path` (DEV-80). Resolver `--self-test`: OK, 12 arms named.
  - `block-scope-segregation.test.sh`: 113/113. Generator suite: 78/78.
  - `deploy.sh --self-test`: exit 0; 17 assertion groups each started once; TO-0 to TO-11 and PC-0 to PC-10 present; no line starts with `FAIL` (control: 7 lines contain the word).
  - Install-driving suites: `test_install_end_to_end.sh` 71/71 and `test_validate_install.sh` 72/72; a `.md` file in `lib/` trips no closure or validation check. `run-install-regression.sh`: its first 18 members read 726 passed, 0 failed and 1 skipped, among them six suites with no allowlisted standalone form: `test_install_exit_propagation.sh` 6/6, `test_sandbox_roots.sh` 9/9, `test_doctor.sh` 42/42, `test_lib_composition.sh` 13/13, `test_update_nonrepo_root_cwd.sh` 5/5 and `test_ps1_dryrun_contract.sh` 22/22. Its last member, the hook-test floor, was still running at this commit; the "Hook test harness" CI jobs run the same suites.
  - `test_check36_drift_classes.sh`: 15 passed, 0 failed. `test_advisory_emitter_contract.sh`: 19/19.
- **W5 completion command:** GREEN on every limb, run limb by limb (the worktree guard refuses the chained form). The install-time self-test limb reads 1 (0 at `648d72f52`, the control). The closed-key sweep matches 13 lines, all naming `organization`, so the residual is 0.
- **W1 to W4 completion limbs:** W1: generator 78/78; `test_warn_log_json_escape.sh` 11/11; `json_escape_detail "` 13; gate-efficacy declarations 51/51; `build-hook-registry.py --check` in sync; retired seeder names outside `release/releases` 0 files (control, with `scaffold_roster` added: 4 files). W2: resolver 25/25; resolver and composer `--self-test` OK. W3: `>>` in the extractor 0; `# [EXEMPT_VALUE]` in the example 1; harness `--self-test` 22/22; `test_migration_harness.py` 18/18; `test_add_organization.py` 33/33. W4: path-leak 52/52; scope-segregation 113/113; ghsa-g9g6 68/68; ghsa-xxjm as above.
- **Process catalog:** page validation reads 3 errors, the pre-existing LNK001 line anchors past the end of `install.sh` and `update.sh`; R2 is gone. Control: the registers run against the pre-SC-4 `pack.json` reports `R2 C-458..C-461 control_id above the highest minted ID`, and against the committed one 0 findings. `anchors resolve --write` was not run.
- **Doc links** on the two changed markdown files (the tools README and this plan): `check-doc-links.py --require-targets` reads 0 findings (control: a planted broken link in a scratch file is reported). `check-release-links.py --roots core release --check-anchors --files …` reads 0 broken and no anchor warning (control: a planted probe file passed in the same `--files` list is reported, then removed).
- **Plan verifier** (`verify-release-plan.sh` on this file with W5b's edits, before this commit): exit 0; 14 PASS, 0 FAIL, 21 SKIP, 2 UNRUNNABLE, 0 ERROR over 37 records, over the range `15d2dcc79..ade9ad9e5`; re-run on the committed plan, the same roll-up over `15d2dcc79..cd0dc9689`. FCM coverage: declared=96, interpreted=93, uninterpreted=3 (the root-level rows).
- **Close-keyword check:** the commit arm reads CLEAN before every push.

### F1 (Stage 7 iteration 1)

- **Finding and route:** S7-H01 (DEV-82), routed Tier 1 by the hub's determination on #9433 (7442883061). Base: head `065e2b297`, with `origin/main` at `221e9651e`, which is also the merge base.
- **Commits** (each signed, one trailer, each `fix(dt)` with [ADJUST] but the last): `bc4e01396`, the probe fix (#9286); `3bb3d3656`, Check 84's OK line (#9287 F-1); `5c0f69682`, the `--map` cell (#9287 F-2); `c2486162f`, the resolver suite's arms (#9288 F-01 and F-02); `e240fef20`, the chain against a carried key (#9288 F-04, the operator's Option A); and the plan commit that adds this section, DEV-82 to DEV-84, the D-S6-W5B-1 row, the Stage 7 operator decision and the row edits below.
- **Scope extensions.** The hub widened F1 three times: D-S7-H01-6 added #9287's Dev Testing findings F-1, F-2, F-4 and F-5 (#9435, 7443439808); D-S7-H01-8 added #9288's F-01 and F-02 (#9434, 7443546049), with F-05 recorded and F-03 noted; and D-S7-H01-9 added #9288's F-04 as the operator answered it, Option A (§ Stage 7 operator decision).
- **The retired wording, read from history** (`git show 6cdb71c49 -- update.sh install.sh`). The `update.sh` seeder's first statement printed `Phase 2.5b: localized-context needle scaffold (create-once; never regenerated)` through `info`, unconditionally. Its other lines (the two skip warnings, the PRESERVED line, the dry-run line and the "Scaffolded localized-context needle file" line) could print only after it. The suite's control string is that header without the `INFO:` prefix. "needle scaffold" occurs 0 times in `update.sh` at the head, and 4 times at `origin/main`, where the seeder still stands.
- **The probe:** `names_needle_scaffold()` keeps only the "needle scaffold" wording, and the file-name branch is gone. The positive control and the absence arm keep their names. Three new negative controls build the S-08 line on the resolved list path in the leak-risk library's plain (line 278), dry-run (line 272) and warning (lines 281 and 282) shapes, and each must read as not a scaffold line. The falsification step's exit-contract anchor still occurs once in the suite.
- **The planted list stays at 0644.** Stage 2 is unchanged: the failing run's `644 -> 600` line shows the runner plants it at 0644, so the run keeps exercising the mode pass beside update's byte preservation.
- **Local checks:** `bash -n` OK. Shellcheck at warning severity reads 2 findings, both SC2034 and both present at `065e2b297`, so none is new. A text check finds "needle scaffold" 0 times in the three mode-line strings and once in the retired header, and finds the old file-name key in the S-08 string, which reproduces the defect. The scratch harness that evaluated the extracted function under bash was refused by `BLOCK-DESTRUCTIVE-022` and not re-attempted, and the suite itself is refused locally (DEV-13), so CI is the authority: the hub reads Shell harness (macOS) at F1's head.
- **Sweep of the skipped steps.** The population is the 31 files behind steps 10 to 40 of the Shell harness job, derived from the workflow's step list; step 41, the refresh suite under a held-open stdin, ran and passed at `065e2b297`. The method is a token scan for every path leaf a leak-risk mode line can name (the six file rows' leaves and the pre-update copy folder), plus "needle" and "leak-risk", over 18980 lines. It found 25 hits in 6 files, and each was read: every one is a search-term variable named "needle" or a roster template path in a resolver test, and none is an absence probe over install or update output. Sensitivity: the same pattern flags the roundtrip suite on 63 lines and the leak-risk suite on 109. Baseline: on `main` at `15d2dcc79`, where the leak-risk policy landed, Shell harness (macOS) ran all 43 steps with none skipped or failed. Of the 31 files, three differ from `main` on this branch (`test_check36_drift_classes.sh`, `test_refresh_hooks.sh` and `test_warn_log_json_escape.sh`), and none of their diffs adds an output-absence probe. No other file carried the defect, so no other file changed.
- **#9287 F-1, the code branch.** The sweep of Check 84's OK-line text (`list current`, `entr(ies)`, `protection-coverage`) over `core/deploy/tests`, `core/hooks/tests`, `docs/scripts`, `.github/workflows`, the process-catalog sources and all 26 `protection-coverage` lines in `deploy.sh` found one pin, PC-3, inside group PC. Nothing outside group PC pins the line, so the code changed and the docs fallback did not apply. `_pc_report` now captures the DENOM row's roster-unassigned field (`BASH_REMATCH[6]`; 7 is `list=`), and the OK line reads `<h> head(s), <e> entr(ies), <u> roster-unassigned; list current`. PC-3's pin over the real generator now carries `0 roster-unassigned` (the sandbox has no roster). New sub-arm PC-3b drives the tail with a clean DENOM row carrying roster-unassigned=2 and expects one OK line naming 2. Its control runs the same row carrying 0 and 12: each must name its own value, and neither may read 2. The 2 pin keeps its comma and semicolon, so 12 cannot satisfy it as a substring. PC-3b is a sub-arm, so the gate-efficacy register's "PC-0 to PC-10" still holds; the group header and the summary line name it. Sensitivity: PC-3b's own-value assertions are the in-suite control (each case must name its own value, and only the 2 case may read 2). By inspection, not by a run, neither pin is a substring of the pre-change OK line, so reverting the line would turn both red.
- **#9287 F-1, the docs sentence re-read.** `docs/organizations.md` § People on the roster says `deploy.sh --check` reports the count "in Check 84's denominator row". After F-1, `deploy.sh --check` prints it on Check 84's OK line, which prints on a clean run only. A run with a finding prints its FAIL or WARN lines without the count. The sentence is unchanged: the scope fence covered it only under the fallback.
- **#9287 F-2.** The data-flow table's flat-list cell reads "`--map` refused inside the platform repository (keep it outside every repository)". `load_map()` in `add-organization.py` refuses before it reads, through the migration harness's `in_platform_repository()`, which covers the platform work tree and its linked worktrees only.
- **#9287 F-4 and F-5.** The Verification Plan row for #9287 AC-2 says "the placeholder `unknown`". DEV-40 is marked resolved by R1 (`fa329bcb4`, which changes the roster template), in DEV-60's form.
- **#9287 checks.** `deploy.sh --self-test` exits 0. Four suites that grade `deploy.sh` as text, skipped in CI at `065e2b297`, pass locally on the F-1 tree: `test_advisory_emitter_contract.sh` 19/0, `test_warn_log_json_escape.sh` 11/11, `test_deploy_path_literals.sh` 10/0 and `test_gate_efficacy_declarations.py` OK (51/51). Group PC runs 12 arms, PC-0 to PC-10 plus PC-3b. Group TO's summary names 12 arms. `test_check36_drift_classes.sh` reads 15 passed, 0 failed. The generator suite reads 78/78. `check-doc-links.py --require-targets` on `docs/organizations.md` reads 0 findings. `path-leak-patterns.sh --scan-file` exits 0 on `deploy.sh` and on `docs/organizations.md`.
- **#9288 F-01 and F-02, the arms.** The suite goes from 25 arms to 30, each with a control on the same tree:
  - `unkeyed_project_chain` (F-01): an unkeyed project outside every owned folder, at two organizations, is 11, `unassigned`, rung `project-chain`, in TSV and in `--json`. Control: one organization gives 0, rung `inert`.
  - `same_path_leak_risk_over_owned`: the needle list inside an owned folder is 20. Control: another file in that folder is the owner's, rung `owned-paths`.
  - `same_path_leak_risk_over_chain`: the needle list inside a project is 20. Control: another file in the project resolves by its chain.
  - `same_path_owned_over_unkeyed_chain`: an unkeyed project inside an owned folder gives the owned_paths answer. Control: the same project outside the folder is 11 at rung `project-chain`.
  - `same_path_unreadable_chain_over_owned`: a polluted project inside an owned folder is 12, `polluted`, rung `project-chain`. Control: a clean `portfolio_id` gives rung `owned-paths`.
- **#9288, what is not pinned.** The reason field of an unkeyed answer is left unpinned (DEV-83). The project chain against a key the record carries (mutant P3) is pinned by F-04's arm, below.
- **#9288, the header and the comment.** The suite header now says the order arm gives each rung a path no earlier rung claims, and it lists the four same-path arms and the unkeyed arm under the promises they pin. The smoke step's comment line says "same-path rung order". `release-tooling-smoke.yml` carries #9288's "one step" row in the File Change Matrix; that line is the only change to the file.
- **#9288 mutation proof.** The DT spoke's mutant strings were applied verbatim, one at a time, to a temporary copy of the resolver in the run directory. Each mutant ran against the committed suite, the new suite and `--self-test`, and the original bytes were written back and checked equal before the next mutant. The worktree's resolver was never written.
  - Baseline: the committed suite 25/25, the new suite 30/30, `--self-test` OK (12 arms).
  - AC2b: survives the committed suite; the new suite KILLS it (`unkeyed_project_chain`, `same_path_owned_over_unkeyed_chain`).
  - P1: survives the committed suite; KILLED (`same_path_leak_risk_over_owned`).
  - P2: survives the committed suite; KILLED (`same_path_leak_risk_over_chain`).
  - P4: survives the committed suite; KILLED (`same_path_owned_over_unkeyed_chain`).
  - P5: survives the committed suite; KILLED (`same_path_unreadable_chain_over_owned`).
  - `--self-test` passes under every mutant, as DT observed.
- **#9288 F-03 (no docs change).** The Documentation Impact row's composer clause is graded against the W2 block, whose Change 4 amendments do not carry it. The composer's binding-API docstring names `project_organization` and `project_portfolio`, and `docs/module-apis.md` has no composer row.
- **#9288 checks.** `path-leak-patterns.sh --scan-file` exits 0 on the workflow. On the suite it reads two findings, both present in the committed file at its lines 431 and 436 (the instance-folder leaves the `leak_risk_follows_workspace_root` arm plants); on the 108 added lines alone it exits 0. The suite compiles.
- **#9288 F-04 (operator: Option A).** Where the project chain names an organization and no owned folder decides, the resolver now sends the chain's head through the carried-key check that owned_paths already used. The rung and the conflict rung are keyword arguments whose defaults are the owned_paths pair. A key in the destination's frontmatter or in the payload that names another organization answers `unreadable`, `conflicting`, rung `project-chain+frontmatter`, exit 14. A matching key, or none, keeps `project-chain`. An unkeyed chain stays 11, and the owned-folder branches are unchanged.
  - Arm `chain_vs_carried_key`, the suite's 31st: a Person record keyed org-a inside an org-b project gives 14 at `project-chain+frontmatter`, and the payload twin gives 14. Controls: the record keyed org-b gives 0, org-b, `project-chain`, and the record with no key gives the same.
  - Mutation proof, a second run on a fresh copy of the F-04 tree, with the suite as committed at `c2486162f` as the before suite. Baseline: 30/30 before, 31/31 after, `--self-test` OK. The F-04 revert (the chain answer restored to `resolved` at `project-chain`) survives the before suite and is KILLED by `chain_vs_carried_key`. The five earlier mutants are KILLED by both suites, by the same arms as in the first run. The copy was written back byte-equal, and the worktree's resolver was never written.
  - `--self-test` is unchanged: its conflict arm pins only owned_paths against the chain and enumerates no conflict rungs. It reads OK over 12 arms, and it also passes under the F-04 revert.
  - Docs: the conflict-rung tokens occur only in the resolver, the suite and this file (`git grep -F` over the tree). `docs/module-apis.md` and the tools README list the exit classes, where `conflicting` is already 14, and the rung order; neither lists conflict rungs. `docs/organizations.md`, `core/standards`, the process catalog and `core/schemas` name no rung token: 0 hits, where the same grep with the resolver added counts 14 there. The module docstring's rule that two rungs naming different heads are `unreadable: conflicting` (14) now holds on the chain path. No doc file changed, and no complete list sits outside the File Change Matrix.
  - The filing guard consumes the resolver. In a CI layout built by `setup-ci-layout.sh`, whose co-located resolver is byte-identical to the F-04 tree, `block-scope-segregation.test.sh` reads 113/113 and `block-gh-path-leak.test.sh` reads 52/52. The layout sits at the checkout's default sandbox: run from a layout in the run directory, the suite was refused by `BLOCK-DESTRUCTIVE-022` and not re-attempted, and the default site is the form the allowlist admits.
  - `deploy.sh --self-test` exits 0, the generator suite reads 78/78, both files compile, and `path-leak-patterns.sh --scan-file` exits 0 on the resolver and on the suite's 34 added lines.
- **Held CI verdicts (D-S7-H01-3)** at `065e2b297`, run 47546123370, read at 19:20:21Z and again at 19:31:44Z, before the push: Hook test harness (macOS) completed **success** (17:28:45Z to 18:35:48Z); the Install/onboarding/update regression suite (macOS) was still **in progress** at both reads (started 18:02:46Z), so no verdict. The hold ended on its 19:20Z limb (D-S7-H01-8), and the hub reads the install job's verdict when it lands. `run-install-regression.sh` does not carry the roundtrip suite, so the install job's verdict does not depend on F1.
- **Branch freshness (D-S7-H01-4):** `origin/main` read `221e9651e` at 19:20:31Z and again at 19:31:44Z, before the push. That is the merge base, so it had not moved past `221e9651e` and no merge was made. The remote release branch read `065e2b297` at both reads, so F1 pushes on top of the hub's head.
- **Plan verifier** (`verify-release-plan.sh` on this file with all of F1's edits, before this commit): exit 0; 14 PASS, 0 FAIL, 21 SKIP, 2 UNRUNNABLE, 0 ERROR over 37 records, over the range `221e9651e..e240fef20` (merge base), the same roll-up as W5b.
- **Doc links** on this file: `check-doc-links.py --require-targets` reads 0 findings, and `check-release-links.py --roots core release --check-anchors --files` reads 0 broken. This file carries no link-opening sequence, so both zeros are structural. Control: a planted broken link in a scratch file passed to each checker is reported (exit 1), then removed.
- **Path-leak scan** (`path-leak-patterns.sh --scan-file`) on the roundtrip suite and this file: exit 0 on each. Control: a scratch file carrying a planted home-folder path exits 1 and is reported.
- **Close-keyword check:** the commit arm reads CLEAN before the push.

## Change Description

### Outcome

The platform's leak protection now follows the operator's Organization records instead of hand-kept lists. One generator writes the localized-context protection list from each record's `protection` entries, tagged by organization and confidence, and Check 84 fails when an employer or client organization has no entry or the list is stale. Existing lists and the roster migrate into those records, a resolver names the organization a path belongs to, both filing hooks read quoted and variable `--body-file` bodies and `gh api --input` bodies, and each work tracker can be bound to an organization. With two or more organizations, the filing guard then refuses another organization's entries at that organization's private destination, and Check 85 reports a tracker bound against its organization's policy.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #9286 | One generator writes the protection list from Organization records; Check 84 (`protection-coverage`) ships committed `enforce` with a per-workspace override; the create-once needle seeders are retired | DONE |
| #9288 | `core/deploy/tools/resolve-path-organization.py` resolves a path to its organization; the composer gains strict mode and `project_portfolio(...)` | DONE |
| #9287 | Existing lists and the roster are tagged per organization through `--migrate-protection`, and the roster extractor stops appending; the `core/governance/OPERATIONS.md` edit (design Change 14) is operator-applied at Tier 0, outside this branch's diff, so the branch alone does not complete it | PARTIAL |
| #8332 | The hosted-body library lets both filing hooks read quoted and variable `--body-file` bodies and `gh api --input` bodies; an operand they cannot read is reported, never passed as clean | DONE |
| #9289 | Trackers bind to an organization; the filing guard adds SEG-005, SEG-006 and SEG-007 for other organizations' entries at a bound private or unmapped destination; Check 85 (`tracker-organization-policy`, advisory) reads each binding against its organization's policy; install and refresh run the deployed resolver's `--self-test`, with its schema co-deployed beside it (FM-8), and the four out-of-row fixes (SC-1 to SC-4) landed at W5b by the operator's answers | DONE |

### Key decisions

- **D-ReleaseClass `cross-cutting`, D-C SINGLE, D-Concurrency P0.** Four in-bundle edges cross the cross-cutting threshold, so the bundle runs as one branch and one PR with the five waves serial, each starting from the last wave's pushed head.
- **D-Version minor.** New deploy tools, hook behaviour and protocol text, no new skill or governance file; the number binds at the Stage-12 claim, and `v6.05` is taken (DEV-69).
- **D-REC-DR2.** The shared tracker-config parser and the depersonalization-spec field line joined #9289, which reads 25 surfaces (28 after W5b).
- **D-REC-DR4.** The migration preview's organization-id leak is fixed in this release rather than filed as a follow-up, on the operator's direct instruction.
- **D-S6-9259.** The merge of PR #9259 and its seven conflicts ran as a separate rebase wave (W4b), which met the merge-order condition and built design Change 20.
- **D-S6-W4B-1.** The generator keeps its own 0600 creation, and #9259's policy also governs those files at rest; no code change.
- **D-S6-W5-1 and D-S6-W5-2.** The intake-desk fact 3 edit carries no major-version floor and runs in a `pmo-skill-editor` session with the package rebuilt.
- **The operator's W5 answers and D-S6-W5-3.** "Install the schema too": the schema ships beside the resolver wherever the resolver is published, and install and refresh run its `--self-test`. "Add all four (Recommended)": SC-1 to SC-4 join #9289, which reads 28 surfaces and stays XL, with the bundle unchanged at 64 raw / 83.2 effective (DEV-79).

The first two are recorded in § Operator Decisions (D-Gate Block, Stage 4); the rest in § Operator Decisions and hub determinations — rendered.

### Reversibility

**MODERATE — HIGH confidence.** Reverting the merge commit restores the code (the release tag stays as the claim record), and the operator restores instance state from the generator's 0600 backup, the migration harness's verify-and-rollback, removal of any `[trackers.<id>]` binding and a `PII_NEEDLES` re-sync, per § Rollback Strategy.

### Downstream impact

- **Stage 12 runbook (P-S12):** after deploy, the operator runs the migration, then the generator's `--apply`, then `deploy.sh --check`, then the `PII_NEEDLES` re-sync. Check 84's override and Check 85's mode are the operator's levers only.
- **Affected surfaces:** the two filing hooks and their shared hosted-body and tracker-config libraries; the six protection-list readers; Checks 36, 84 and 85; the install, update and setup scripts; intake-desk fact 3; the controls register and its views.
- **Enables:** the sibling milestone `readers-select-by-organization` builds on the tagged list and the resolver; this release leaves exit 33 unclaimed for it.
- **Carried to Stage 9:** confirmation of Check 85's flip token and date (DEV-70); confirmation of W5b's two deviations, the suite-arm proof of FM-8 (DEV-80) and arm 9e (DEV-81); #8332 D1 Option A for ratification; the follow-up candidates in § Stage 9 briefing lines (the non-tracker connector check, the hosted-body gate-family gaps, the declared hook-reader residuals, Person names as a protection source).
- **Carried to Stage 12:** the moved process-catalog citations, including three past the end of their file, which the Stage-12 anchor rewrite handles once; and the intake-desk `version:` field, bound to the claimed tag with the package rebuilt (DEV-76).

### Cross-references

- Release plan: this file, top section
- Milestone: `organization-protection-and-placement` (milestone 459), a slice of the organization-boundary epic
- User-facing release notes: the claimed version's notes file under `release/releases/notes/`, authored at Stage 13 Close per `release/references/standards/release-notes-standard.md`
