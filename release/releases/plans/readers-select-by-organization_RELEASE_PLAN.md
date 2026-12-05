---
title: Release Plan — readers-select-by-organization (every reader of shared records serves one organization — a per-run resolver, the composer's organization-level roll-up, per-organization scheduled fan-out, and the platform readers)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor, the operator's override at Stage 9 (DEV-49) of the major recorded at Stage 5 as HD-R16; the rule-computed next-free minor on 15d2dcc79 is v6.06; the concrete number binds at the Stage-12 atomic claim)
milestone: readers-select-by-organization
release_class: cross-cutting
reversibility: MODERATE / Confidence HIGH — four cards on one branch, one pull request and one merge; the resolver, its test and the fan-out test are new files, and the contract, standard, docs and skill text is additive, so a revert of the merge commit restores the tree and the eight skill packages regenerate from the reverted source. The new ADR is marked Superseded or Deprecated rather than reverted. The release writes no operator data. A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `readers-select-by-organization`

**Milestone:** `readers-select-by-organization` (#461), a slice of the organization-boundary epic (#9279). It has four cards:
- **#9293**, Wave 1: a per-run resolver returns the organization a run serves.
- **#9295**, Wave 2: the composer serves one organization, and its outputs stage under it.
- **#9296**, Wave 3: scheduled tasks and subagent fan-out run per organization.
- **#9294**, Wave 4: every platform surface that reads shared records serves one organization.

Where each record lives:
- **Approved plan:** Stage-4 planning sub-task #9448 (comment 7423784934; hub approval 7423856598).
- **Stage-5 designs:**
  - #9449 (7425398483), for #9293;
  - #9450 (7426331351), for #9294;
  - #9451 (7426389660), for #9295;
  - #9452 (7427280628), for #9296.
- **Phase A6.5 adversarial reviews:** #9476 (7425865907), #9477 (7426928649), #9478 (7426935720) and #9479 (7427745522).
- **Collective Review Decision Recorded:** #9448 (7428245366).

**Version identity:** **versioned**, bump-class **`minor`**, the operator's override at Stage 9 (DEV-49). The recorded determination was **`major`**: HD-R16 by the #9294 and #9295 Stage-5 hub records, carried by the Collective Review record (§ 5).
- **When the number binds.** Only at the Stage-12 atomic claim (ADR-092). Until then the branch and this file stay slug-primary. The Header `**Version**` cell carries the double-brace release-version placeholder, and this file reproduces it in that cell only.
- **Next-free at composition** (`e31cdd9ea`): **`v7.00`**.
- **Minor override.** Minor was the operator's override at Stage 9, per the v6.00 precedent, and the operator took it (DEV-49). At composition it computed `v6.05`; on `15d2dcc79` it computes **`v6.06`**, the slot both in-flight minor siblings (#9480 and #9260) also compute (R10).
- **Stage-4 determination (history).** Stage 4 recorded minor, provisional v6.04. `worktree-sessions-reach-in-repo-homes` claimed v6.04 on 2026-12-04.

**Topology:** D-C **SINGLE**.
- One release branch, `release/readers-select-by-organization`, at `e31cdd9ea`. This re-pins the Stage-4 cut point `818257e27`; see § Baseline SHA.
- One pull request, opened in **draft**.
- One merge into `main`.

**Concurrency posture:** **P0, fully serial**: Commit 0, then W1 (#9293) → W2 (#9295) → W3 (#9296) → W4 (#9294). There is one Stage-6 Engineering spoke per wave, and each starts from the previous wave's pushed head. Force-push is not used on the shared branch, `--force-with-lease` included.

**Release class:** `cross-cutting` (×1.3). Stage 9 review depth is **Deep**.

> **Provenance and precedence.** This file transcribes the Stage-4 Release Planning output on #9448 (comment 7423784934). Later sources amend it, in this order:
> 1. the four Stage-5 designs and the hub's Stage-5 decision records (7425415890, 7426461072, 7426461606, 7427307263);
> 2. the Phase A6.5 schedule record (7425516861) and the four A6.5 consumption records (7425910364, 7426946057, 7426951619, 7427830038);
> 3. the Collective Review Decision Recorded (7428245366).
>
> Where they differ, the later source wins. Stage 6 builds each card from two inputs:
> - its Stage-5 design, **as amended by the Collective Review record's § 3** (the resolver interface) **and § 4** (the adoptions);
> - its live card body, as that record's § 5 adjusted it.

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | **minor**, the operator's override at Stage 9 (DEV-49). The recorded determination was major, HD-R16 from the #9294 and #9295 Stage-5 hub records, carried by the Collective Review record (§ 5). `release/governance/RELEASE_PROTOCOL.md` line 245 maps "Skill behavioral change (new mode, altered processing logic)" to major and has no single-organization carve-out. This release changes how eight skills select the records they read, and it adds organization-level outputs to weekly-status-rollup. The operator took the minor override at Stage 9 (the v6.00 precedent). The rule-computed next-free at composition was `v7.00` for major (§ Commit-0 Version Re-Verify Record); next-free minor on `15d2dcc79` is `v6.06`, and the Stage-12 atomic claim decides it. |
| **Date Created** | 2026-12-04 (Friday): the Stage-4 plan. Composed for Engineering Commit 0 on 2026-12-05 (Saturday, UTC). |
| **Release Manager** | Agent-assisted: the release-hub, with one Stage-6 Engineering spoke per wave |
| **Status** | Executing: Stage 6 Engineering, Commit 0, written by the W1 spoke. The draft PR opens after the Commit-0 push. |
| **Branch** | `release/readers-select-by-organization` |
| **PR** | opened in **draft** at Stage 6, after the Commit-0 push |
| **Milestone** | `readers-select-by-organization` (#461) |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-04, domain: data }`

**Date variable.** N/A. No File Change Matrix row creates a dated identifier; each design's attestation records this. The new ADR's `date:` field and the framework's Version History row take the wave's Stage-6 commit date.

## Commit-0 Version Re-Verify Record

### Version half (steps 1–3, pre-write)

This is the composition-time read, at `e31cdd9ea` on 2026-12-05 (Saturday, UTC). The Commit-0 spoke re-runs steps 1–3 against the remote at its own commit and records its verdicts in the Engineering Commit 0 message.

1. **Remote state.** Ran `git fetch --tags origin` and `git fetch origin main`.
   - `origin/main` = `e31cdd9ea`.
   - The highest version tag is `v6.04`, the claim of `worktree-sessions-reach-in-repo-homes` (PR #9258, merged 2026-12-04T21:39Z as `e31cdd9ea`).
   - The remote holds 249 `v*` tags. `git ls-remote --tags origin 'v7*'` returned nothing. Control: the same read for `v6.04*` returned 2 refs, the tag and its peeled ref.
2. **Recomputed next-free** for bump-class `major` through the version-claim adapter (`release/tools/claim-version.sh --sha e31cdd9ea --bump major --dry-run`): **`v7.00`** (rc 0). Control, `--bump minor`: `v6.05` (rc 0).
3. **Verdict at composition: PROCEED.** `v7.00` is not in the claimed set and equals the recomputed next-free. No in-flight sibling intends a major (§ In-Flight Release Roster).

### Manifest half (step 3b, post-write and pre-commit)

The Commit-0 spoke runs `release/tools/claim-version.sh --verify-stamp readers-select-by-organization` after this file is copied to its repository path and before the commit. Its result is recorded in the Engineering Commit 0 message and in § Verification Evidence. At composition the stamp manifest holds one token, the Header **Version** cell: a count of the double-brace placeholder over this file reads 1. There is no `--stamp-file` artifact.

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | under § Header |
| 2 | File Change Matrix (machine-readable) | § File Change Matrix: the Stage-5 refined matrices as the Collective Review record's § 5 adjusts them |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria: CIAC-1 to CIAC-6 verbatim from Stage 4; CIAC-7 to CIAC-10 from the Collective Review record's § 4 |
| 4 | Verification Plan | § Verification Plan |
| 5 | the release-version stamp manifest | § Header, the **Version** cell; no `--stamp-file` artifacts |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class declaration | § Release Class declaration |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | Stage 4 read `818257e27`; re-pinned to `e31cdd9ea` (§ Baseline SHA); `e31cdd9ea..origin/main` is empty at composition |

## Summary (30 seconds)

- **Four cards, one branch, one PR, serial.**
  - **#9293 (W1)** adds:
    - the read-only resolver `core/deploy/tools/resolve-run-organization.py` and its test;
    - contract § 8.6, "The per-run rule for surfaces other than the composer";
    - the citations in `docs/module-apis.md` and `core/README.md`;
    - the four registration sites;
    - the composer's named helpers plus one anchor-rung binding function, with no behaviour change.
  - **#9295 (W2)** adds:
    - the composer's organization-level roll-up;
    - contract §§ 4, 5, 8.3, 8.5 and the § 7.6 diagram;
    - weekly-status-rollup's organization-level section;
    - `core/ADRs/ADR-247-organization-level-rollup.md`;
    - one named-gap row in the gate-coverage register.
  - **#9296 (W3)** puts per-organization fan-out in `core/standards/agent-handoff-framework.md` § 12, c2 § 11, c3 § 12 and the inventory's § 9, plus a fan-out test.
  - **#9294 (W4)** adds:
    - the read-site inventory;
    - the shared block in seven skills;
    - weekly-status-rollup's Person reads;
    - the daily-status reader and its digest;
    - the roster template, `people-coverage-graph.md` § 2.2, and the docs.
- **Surface counts:** 10 / 8 / 9 / 13 (W1 / W2 / W3 / W4), recounted at Collective Review. All are **L** (ceiling 15). The bundle reads 32 raw / 42 effective, the operator's Override (D-G3).
- **Version:** bump-class **minor**, the operator's override at Stage 9 (DEV-49), provisional `v6.06`, binding at the Stage-12 claim.
- **Release gates:** Stage 9 GO and Stage 12 Execute stay operator stops.
  - The Stage-4 merge hold (R9) is discharged: PR #9258 merged 2026-12-04T21:39Z.
  - ADR-245 stays Proposed and gates nothing. ADR-243 is fenced: read, never edited.

## Phase A0 — Triage→Design Re-Review

Transcribed from #9448 (re-review date 2026-12-04, Friday; baseline `818257e27`).
- **Cache read: G-PL5 HIT.** All five operands were equal at 20:03:11Z, 12 minutes after `emitted_at`.
- **Adopted rows:** 28 in all: 23 C1, 5 C2, 0 C3, 0 Tier 0.
- **Sub-gates:**
  - G-PL1 PASS ×4;
  - G-PL2 PASS ×4;
  - G-PL3 SKIP (no commit after the base);
  - G-PL4 admit-still-valid ×4.
- **Currency decision:** CONVERGENT → A7 amend, Tier 1 only. The Card Adjustments d1–d4, d6 and d7 were applied (D-Adjust).
- **The re-pin is not re-reviewed.** The later re-pin to `e31cdd9ea` is a baseline move after A0. Every Stage-5 design was made at `e31cdd9ea`, and the Collective Review record read the corpus there.

## Dependency Graph

Source: the native Dependencies API, read on 2026-12-04 (the Stage-4 probe P2).

```
#9283 (closed, organization-data-adopts-safely) ──▶ #9293 ──┬──▶ #9294
                                                             ├──▶ #9295
                                                             └──▶ #9296
```

- **Edges inside the bundle:**
  - **Three in-bundle edges:** #9293 → #9294, #9293 → #9295 and #9293 → #9296.
  - **One inbound edge from outside:** #9283 → #9293; #9283 is closed.
  - There is no edge among #9294, #9295 and #9296. The graph is acyclic, and **G3-07 stays PASS**.
- **Outbound hard edges (5), all in the same epic:**
  - #9293 → #9297, #9298 and #9300 (context-surfaces-scope-by-organization);
  - #9293 → #9301 (organizations-close-cleanly);
  - #9293 → #9305 (no milestone).
- **Soft edges (plan-level, not native):**
  - #9293 consumes `project_organization()` and `discover_portfolio_records`, which #9288 (milestone #459) publishes (R5).
  - #9295 and #9296 co-owned one Stage-5 decision: the scheduled-output question. HD-9295-Sched decided it, and #9296 adopted the answer unchanged.
- **Build-order edges set by Collective Review:**
  - W2, W3 and W4 consume W1's amended interface (§ 3 of that record).
  - W3 consumes W2's scheduled answer, as #9295 AC-7 amends it.
  - W4 consumes W3's stop record (CIAC-8), so W4 is built last.
- **Release gates, not build edges:** Stage 9 GO and Stage 12 Execute. The Stage-4 merge hold (D-Hold: no merge until PR #9258 merges) is discharged (R9). From here, one merge to main at a time (HD-Baseline). ADR-245 stays Proposed and gates nothing.

## Implementation Sequence

**Topology:** D-C SINGLE. One branch, `release/readers-select-by-organization`, at `e31cdd9ea`. One PR, whose Issue References block lists #9293, #9294, #9295 and #9296, one per line; that block is the only place a closing keyword appears.

**D-Concurrency Posture: P0** (fully serial). The three dependents share these files:
- `docs/organizations.md`, all three;
- `core/specs/operational-artifact-inventory.md`, #9296 and #9294;
- `operations/skills/weekly-status-rollup/SKILL.md` and its package, all three.

| Wave | Card | Execution path | Notes |
|---|---|---|---|
| Commit 0 | plan file | the W1 Engineering spoke (§ Deviation Log DEV-1) | Re-verify the version: `claim-version.sh --dry-run --bump major` compared with `ls-remote`, then `--verify-stamp`. Provisional `v7.00`, major. Re-claim the new ADR's number with `release/tools/renumber-adr.py --detect` (next-free 246 at composition). |
| W1 | #9293 | ordinary Engineering spoke (stamp #9453: unconstrained) | Resolver and test; contract frontmatter, line 28, § 8 Scope and the new § 8.6; `docs/module-apis.md`; `core/README.md`; four registration sites; the composer's helpers and its anchor-rung binding function. 10 surfaces. |
| W2 | #9295 | ordinary spoke, **plus a sanctioned `pmo-skill-editor` Targeted edit** for `operations/skills/weekly-status-rollup/SKILL.md` and its package (stamp #9455) | Organization-level roll-up and its two self-test arms; contract §§ 4, 5, 8.3, 8.5, 7.6; the skill's new organization-level section; ADR-247 and its index entry; the tools README composer row; `docs/organizations.md`; the gate-efficacy named-gap row. 8 surfaces. |
| W3 | #9296 | ordinary spoke, **plus a sanctioned Targeted edit** for the skill's § Generation Schedule and its package (stamp #9456) | Framework § 12; c2 § 11 and § 5 pointers; c3 § 12; inventory § 9; `docs/organizations.md`; the fan-out test; two registration sites. 9 surfaces. |
| W4 | #9294 | **sanctioned Targeted edit sessions** for the eight skills (the seven shared-block skills plus weekly-status-rollup), for daily-status's `references/ambient-sweep-digest.md`, and for their packages; ordinary spoke for the rest (stamp #9454) | Read-site inventory (§ 10); roster template; `people-coverage-graph.md` § 2.2; `docs/organizations.md`; eight SKILL.md files and the digest. 13 surfaces; rebuilds 8 packages. |

**Amended at Stage 5 and Collective Review** (each wave's change list):
- **Commit 0** writes this file and runs the Commit-0 version re-verify (steps 1–3b) and the ADR-number claim (HD-9295-ADR).
- **W1 (#9293)** builds the design's Changes 1–10.
  - **Amendments from Collective Review § 3:**
    - the five-step check order;
    - exit 33 `mismatch`;
    - three appended answer columns, `chain`, `portfolios` and `unowned`, with the JSON answer at 12 keys;
    - one composer binding function for the anchor rung's effective portfolio. W1 names it, and `REQUIRED_API` grows by one name.
  - **Amendments from Collective Review § 4:**
    - #9293 AC-5 to AC-8;
    - FM-2's three test-table corrections.
  - **Composer helpers.** The composer gains `organization_stop()` and `discover_shared_records()` with no behaviour change.
  - **#9288 fallback (D-5, R5).** If #9288 is not on `main` when W1 starts, W1 carries #9424 Change 3 (a)+(b) verbatim.
  - **One superseded arm.** The design's arm `ac1_named_before_anchor` expected exit 0 on a disagreeing pair. AC-6's exit-33 arm supersedes it (§ Deviation Log DEV-7).
  - **Not built:** an import or edit of `core/deploy/tools/_frontmatter.py` (HD-WriteSet), a fixture file, or a composer flag.
- **W2 (#9295)** builds the design's C1 (the composer's `--organization` run, with arms `organization-rollup` and `organization-rollup-guards` and mutations M1–M3) and C2-a to C2-e. It also builds:
  - S-a to S-f: a new `## Organization-Level Roll-Up` section, whose step 1 invokes the resolver, and the § Generation Schedule bullet;
  - A, the new ADR, and R, its index entry;
  - T, the tools README composer row;
  - O, the docs, with no new heading;
  - F-5, the gate-efficacy row.

  The work is amended by Collective Review § 4: #9295 AC-4 to AC-7, the AC-2 staging rule under R-4, R-2's one-closed-organization case, and R-5's refusal worded by cause.
  - **Not built:** a persisted organization-tier home, with its four conditional files; any edit to ADR-245 or ADR-243.
- **W3 (#9296)** builds the design's nine rows, amended by Collective Review § 4, #9296 AC-4 to AC-8:
  - every stop appends one error record;
  - each organization's portfolio set comes from the resolver's `portfolios`, and the dispatcher reports `unowned`;
  - c2 and c3 resolve per item with `--project <absolute path>`;
  - organization-neutral escalations are copied into every organization's list;
  - a parity arm checks the dispatcher table;
  - the location text states class and governed home.

  It adopts #9295's scheduled answer unchanged (HD-9295-Sched).
  - **Not built:** a registry or schema field; any edit to `core/standards/scheduler-adapter-routine-firing.md` or `core/deploy/tools/resolve-automation-binding.sh`; any fixture change; any placement-standard row.
- **W4 (#9294)** builds the design, amended by Collective Review § 4 and § 5:
  - **The read-site inventory:** a new `## 10. Shared-Record Read Sites` after W3's § 9, with its search, denominator and arms.
  - **The shared block**, `### Which organization this run serves`, in the seven skills. It carries:
    - R-1's locator and cannot-run rule (AC-5);
    - exit 30's scheduled branch (AC-6);
    - both flags in one call, with a stop on 33 (AC-7);
    - project-initiator Mode A (AC-8);
    - "names an organization" (AC-9);
    - membership read against `chain` and `portfolios` (AC-10).
  - **daily-status:** the reader at Inputs 7 and 8 and the digest's § 1 (AC-11; HD-9296-F1).
  - **weekly-status-rollup:** the Person reads at lines 196 and 356 (AC-12; HD-9294-F4).
  - **Remaining edits:** the roster template's reading contract, `people-coverage-graph.md` § 2.2, and the docs.
  - **Not built:** a `core/standards/template-storage.md` edit, or its four injected packages (HD-9294-F1).
- **Phase C1 Change Description** (`RELEASE_PROTOCOL.md` § Change Description Protocol) is authored by W4, once every card has landed and before the PR is marked ready at Stage 9.

### Agent-Editability Read (Stage 4)

**Derivation:** the controls were read at `818257e27`.
- **Tier-0 floor.** `core/hooks/block-autonomy-ceiling.sh` has **2 blocks** whose arms invoke `always_block "BLOCK-AUTONOMY-001"` (3 invocations). They were read verbatim at `818257e27` and are byte-identical to the v6.03 plan's transcription.
  - **Block 1:** 11 `${PRIMARY_ROOT}`-anchored arms (`CLAUDE.md`, `OPERATIONS.md`, `RELEASE_PROTOCOL.md`, settings, hooks, rules).
  - **Block 2:** `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`.
  - **Tracked-index test.** `git ls-files` returns 0 for the settings, hooks, rules and `projects/CLAUDE.md` arms, and for any `CLAUDE.md`. The control, `core/hooks/`, returns 92.
  - **Surviving union:** `core/governance/OPERATIONS.md`, `operations/OPERATIONS.md` and `release/governance/RELEASE_PROTOCOL.md`.
- **Sanctioned-session gate.** `core/hooks/block-skill-direct-edit.sh`:
  - `SKILL_SCOPE_RE` = `'(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$'`;
  - arming key = `^skill_discipline_migrated_v10_2:[[:space:]]*true[[:space:]]*$`;
  - the exemption list, resolved through the deployed `lib-instance-path.sh`, is present with 1 entry, and none of this release's skills is on it.

Rows as refreshed at Collective Review (stamps #9453, #9454 and #9455 refreshed; #9456 unchanged):

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #9293 | every write-set row (10) | no | conjunct 1 false | unconstrained | **unconstrained** | ordinary Engineering spoke |
| #9295 | `operations/skills/weekly-status-rollup/SKILL.md` | no | regex ✓ · key ✓ (line 7) · not exempt ✓ | sanctioned-session-required | **sanctioned-session-required** | `sanctioned-session: pmo-skill-editor Targeted edit` |
| #9295 | the other 7 rows | no | conjunct 1 false | unconstrained | — | ordinary Engineering spoke |
| #9296 | `operations/skills/weekly-status-rollup/SKILL.md` § Generation Schedule | no | regex ✓ · key ✓ · not exempt ✓ | sanctioned-session-required | **sanctioned-session-required** | `sanctioned-session: pmo-skill-editor Targeted edit` |
| #9296 | the other 8 rows | no | conjunct 1 false | unconstrained | — | ordinary Engineering spoke |
| #9294 | the eight `operations/skills/*/SKILL.md` and `operations/skills/daily-status/references/ambient-sweep-digest.md` | no | regex ✓ · key ✓ (line 7, 8 of 8) · not exempt ✓ | sanctioned-session-required | **sanctioned-session-required** | `sanctioned-session: pmo-skill-editor Targeted edit` |
| #9294 | inventory, roster template, `people-coverage-graph.md`, docs | no | conjunct 1 false | unconstrained | — | ordinary Engineering spoke |
| all | the 8 packages (`.skill` + `.sha256`) | no | build output → class of its source | sanctioned-session-required (every source is a gated skill) | — | built inside the session that edits the source |

No path is `tier-0-floored`. The hook-bypass variable is never an execution path. `unconstrained` means no control refuses the write; it does not mean ungoverned.

**Commit-0 re-read** at `e31cdd9ea`:
- **Hooks unchanged.** `git diff 818257e27 e31cdd9ea` on both hooks reads 0 lines. Control: the same diff over `core/` reads 1496 lines.
- **Arming key** at line 7 in 8 of 8 skills.
- **`SKILL_SCOPE_RE`** matches 9 of the 47 File Change Matrix paths: the eight SKILL.md files and the digest.
- **Tier-0 ∩ FCM = 0.**

The derivation above stands. Stage 5 and Collective Review changed these rows:
- **#9293:** `core/deploy/tools/_frontmatter.py` dropped; `core/README.md` added (HD-WriteSet).
- **#9294:**
  - `core/standards/template-storage.md` and its four package rebuilds dropped (HD-9294-F1);
  - weekly-status-rollup added as the eighth skill (HD-9294-F4);
  - the digest added (HD-9296-F1).
- **#9295:** the conditional rows closed as not taken; `core/standards/gate-efficacy-standard.md` added (F-5).
- **#9296:** the conditional rows closed as not taken.

The exemption list is operator-instance state, read at write time by the hook, so it was not re-read at composition.

## Stage Applicability Matrix

| Issue | 5 Solutioning | 6 Engineering | 7 Dev Testing | 8 QA | 9 Plan Review | 10–11 | 12 Execute | 13 Close |
|---|---|---|---|---|---|---|---|---|
| #9293 | **Yes** (ran: design #9449, review #9476): resolver interface, the #9424 seam, exit codes | Yes (W1) | Yes (new tool) | Yes | Yes | Compress (git-native) | Yes | Yes |
| #9294 | **Yes** (ran: #9450, #9477): inventory method and edit scope, the d4 boundary | Yes (W4, eight sanctioned skill edits plus the digest) | Yes (skill text and inventory search) | Yes | Yes | Compress | Yes | Yes |
| #9295 | **Yes** (ran: #9451, #9478): decision record, the #7508 staging rule, the § 8.3 reopening | Yes (W2, one sanctioned edit) | Yes (composer) | Yes | Yes (Deep: § 8.3 reopened) | Compress | Yes (ADR-number re-claim at A.5.7) | Yes |
| #9296 | **Yes** (ran: #9452, #9479): fan-out home, fan-out against binding, the scheduled output with #9295 | Yes (W3, one sanctioned edit) | Yes (fan-out test) | Yes | Yes | Compress | Yes | Yes |

No stage is skipped. Every card is functional.

## Contention Map

**Within the release (A4 op 1).** The P0 order W1 → W2 → W3 → W4 orders every row. These are the Stage-4 rows as the Collective Review record restates them:

| File | Cards | Shape | Resolution |
|---|---|---|---|
| `docs/organizations.md` | #9295, #9296, #9294 | each revises § "Which organization a run serves" or § "What the boundary does today"; no card adds a level-2 section | serial rebase; CIAC-1 |
| `core/specs/operational-artifact-inventory.md` | #9296 (§ 9 Scheduled Tasks per Organization), #9294 (§ 10 Shared-Record Read Sites) | different sections | serial; CIAC-5 |
| `core/standards/portfolio-writeback-contract.md` | #9293 (frontmatter, line 28, § 8 Scope, new § 8.6), #9295 (§§ 4, 5, 8.3, 8.5, 7.6) | adjacent subsections | W1 then W2; CIAC-2 |
| `operations/skills/weekly-status-rollup/SKILL.md` + package | #9295 W2, #9296 W3, #9294 W4 | different sections; each session rebuilds the package | three serial sanctioned sessions; CIAC-6 |
| `operations/skills/daily-status/SKILL.md` and `references/ambient-sweep-digest.md` + package | #9294 W4 only | one session | — |
| `core/deploy/tools/compose-portfolio.py` | #9293 (helpers, binding function, docstring), #9295 (organization-level roll-up, arms) | extractor → extender | W1 then W2; CIAC-3 |
| `core/deploy/tools/README.md` | #9293 (new row), #9295 (composer row) | append / row edit | serial |
| script-execution allowlist · smoke workflow | #9293, #9296 | appends / one step each | append-pattern |
| the two-organization fixture | #9293, #9295, #9296 read | read-only | CIAC-4 |

The Stage-4 row for `packages/comms-writer.skill` and `packages/ppm-agent.skill` under #9295 (conditional) is gone, because #9295's conditional lines closed as not taken. Both packages are #9294's alone.

**Cross-PR overlap audit (A4 op 2).** Re-measured at `e31cdd9ea` on 2026-12-05T01:0xZ.
- **Population:** 4 open PRs, 87 file rows (13 added, 73 modified, 1 renamed, 0 removed).

  | PR | Kind | Files |
  |---|---|---|
  | #9259 | release head | 53 |
  | #9260 | release head (draft) | 25 |
  | #9422 | chore | 7 |
  | #9475 | the v6.04 Stage-12 chore | 2; its rename sits outside the FCM |

  Each count equals the PR's `changedFiles`.
- **#9259 ∩ FCM = 3:**

  | File | Hunk | `overlap_class` |
  |---|---|---|
  | `core/config/allowlists/script-execution-allowlist.txt` | one pure-append hunk, `@@ -774,6 +774,32 @@` | append-pattern, LOW |
  | `core/ADRs/README.md` | +3 at `@@ -160` | single-pr; re-baseline when it merges |
  | `core/standards/gate-efficacy-standard.md` | +4 −1 in four hunks; one changed line in the `@@ -318,7` hunk, three pure appends | single-pr, LOW; W2's register row re-baselines if #9259 merges first |

  The `gate-efficacy` hunk is not purely an append; see § Deviation Log DEV-12.
- **#9260 ∩ FCM = 1:** `core/ADRs/README.md`, +8 at `@@ -158` and `@@ -378`: **single-pr**.
- **#9422 ∩ FCM = 0; #9475 ∩ FCM = 0.**
  - No PR carries a rename or delete row inside the FCM.
  - #9260 adds an ADR-244, which collides with main's ADR-244, and renumbers at its own merge. #9259 has already renumbered: at `2d1d2c723` it adds `core/ADRs/ADR-246-commit-time-home-guard-runs-under-hook-bypass.md`, the number this release names. A branch claim does not bind, so whichever release merges first takes 246 and the others re-claim (R11).

### Baseline SHA

**Current pin:** `e31cdd9ea` (HD-Baseline). The Stage-4 A4 audit-start commit was `818257e27`.
- **What moved.** `818257e27..e31cdd9ea` is the PR #9258 merge, 29 files. One of them is in this release's FCM: `core/standards/gate-efficacy-standard.md`, which W2 edits for F-5.
- **Already absorbed.** Every Stage-5 design was made at `e31cdd9ea`, so the move is already absorbed.
- **At composition**, `e31cdd9ea..origin/main` is empty.

### In-Flight Release Roster

**Measured at:** `e31cdd9ea` · `2026-12-05T01:03:35Z` · **Population:** n=2 sibling(s)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `in-repo-home-is-guarded` | `#9259` | `2d1d2c723` | `minor` | `v5.15` (stale) | `v6.05` | `core/config/allowlists/script-execution-allowlist.txt`, `core/ADRs/README.md`, `core/standards/gate-efficacy-standard.md` |
| `one-resolver-and-release-tool-routing` | `#9260` (draft) | `776d44242` | `minor` | `v5.15` (stale) | `v6.05` | `core/ADRs/README.md` |

- **Roster changes since Stage 4:**
  - `worktree-sessions-reach-in-repo-homes` (#9258) left it: it merged on 2026-12-04 and claimed `v6.04`.
  - #9259's head moved from `d879ebfbd` to `2d1d2c723`.
- **Not release heads:** #9422 and #9475 are chores.
- The roster is a pinned measurement with no verdict. Stage 9 Phase A6.6 re-measures it.

### Structural blast radius and cross-milestone contention

- **Mover axis:** this release declares no rename, relocate or delete, and no sibling has an R or D row. **No mover-axis Tier-S edge.**
- **Version axis:** `SURFACE(R)` = {`Δversion/6.6.0`} since the operator's minor override at Stage 9 (DEV-49), and both in-flight siblings (#9480 and #9260) intend `Δversion/6.6.0`, so there are **3 version-axis serialization points**, which the Stage-12 claim settles (R10).
  - At composition this release was major (`Δversion/7.0.0`), and the axis read 0 serialization points; the minor override is what put the three in one slot.
  - The milestone's Parallelization Map Tier-S row was updated by the hub after Collective Review: it records that v6.04 was claimed on 2026-12-04 and that this release moved to major (provisional v7.00) while the other two siblings stay minor. The map's other rows are unchanged (Collective Review § 5). After the operator's minor override at Stage 9, the hub updated that row again: this release is minor, provisional v6.06, and shares the version slot with the minor siblings (DEV-50).
- **Across milestones.** These are the Stage-4 rows, re-read against the closed conditionals. The population was 276 open bundled issues outside this milestone; 22 cards carry no Affected Files section and are INDETERMINATE (D-Indeterminate).

| Other milestone | Direction | Edge type | Body confirmation |
|---|---|---|---|
| context-surfaces-scope-by-organization | this-blocks-other | **hard** | #9293 blocks #9297, #9298 and #9300. The Stage-4 conditional file-contention on `core/disciplines/memory-architecture.md` is gone: #9295's persisted-home lines closed as not taken |
| organizations-close-cleanly | this-blocks-other | **hard** | #9293 blocks #9301 |
| governance-surfaces-agree | — | none now | the Stage-4 conditional row (#9295 / #6624 on `core/disciplines/memory-architecture.md`) closed with #9295's conditional lines |
| milestone #459 (organization protection and placement) | bidirectional | file-contention | #9288 / #9293 on `docs/module-apis.md` and the composer's binding list (INT-8); #9287 / #9294 on the roster template and `core/disciplines/people-coverage-graph.md`; registration sites; `docs/organizations.md` (R3). After the Collective Review record posted, the hub sent #459's hub one notice naming the new binding function and the appended answer columns |
| in-flight siblings (#9480, #9260) | bidirectional | structural-blast-radius (version slot), active since the operator's minor override at Stage 9 (DEV-49) | each computes `v6.06` at `15d2dcc79`; #9259 landed as `v6.05` |

- **Package-sidecar class:** when two releases edit the same skill or an injected canonical, both change its `.skill.sha256`. Whichever merges second rebuilds (Check 7). This applies to every package row in the matrix.

## File Change Matrix

This section transcribes, once, each card's Stage-5 refined matrix as the Collective Review record's § 5 adjusts it:
- **#9293:** 10 surfaces.
- **#9295:** 8 surfaces, including F-5's register row.
- **#9296:** 9 surfaces.
- **#9294:** 13 surfaces, including weekly-status-rollup (HD-9294-F4) and the daily-status digest (HD-9296-F1).

A file that several cards edit appears under each of them. Every `add` path carries its real name; no row is a placeholder, a delete or a move.

```
# ── Commit 0 ──
release/releases/plans/readers-select-by-organization_RELEASE_PLAN.md   add    # this file; renamed under plans/v6/ at the Stage-12 claim
# ── #9293 (W1) ──
core/deploy/tools/resolve-run-organization.py                            add    # mode 100755; read-only per-run resolver
core/deploy/tools/tests/test_resolve_run_organization.py                 add    # mode 100755; every variant tree built in-test from temp copies
core/standards/portfolio-writeback-contract.md                           edit   # frontmatter purpose and consumers, line 28, § 8 Scope, new § 8.6 per-run rule
docs/module-apis.md                                                      edit   # Scripts heading count plus one row citing § 8.6 by heading, number and path
core/README.md                                                           edit   # § Public API row, paired with docs/module-apis.md
core/config/allowlists/script-execution-allowlist.txt                    edit   # append rows plus count narrative
core/deploy/allowlists/selftest-coverage-manifest.txt                    edit   # one line, through --emit-manifest then --reconcile
.github/workflows/release-tooling-smoke.yml                              edit   # one test step
core/deploy/tools/compose-portfolio.py                                   edit   # loader line, the § 8.4 helpers, the anchor-rung binding function; no behaviour change
core/deploy/tools/README.md                                              edit   # one inventory row
# ── #9295 (W2) ──
core/deploy/tools/compose-portfolio.py                                   edit   # organization-level roll-up plus arms organization-rollup and organization-rollup-guards
core/standards/portfolio-writeback-contract.md                           edit   # § 4, § 5, § 8.3, § 8.5, § 7.6 diagram refresh (Tier-A)
operations/skills/weekly-status-rollup/SKILL.md                          edit   # new Organization-Level Roll-Up section and § Generation Schedule bullet — sanctioned pmo-skill-editor Targeted edit
core/ADRs/ADR-247-organization-level-rollup.md                           add    # number from renumber-adr.py --detect (next-free 246 at composition; re-claimed as 247 when #9259 took 246, DEV-45); re-checked at A.5.7
core/ADRs/README.md                                                      edit   # the new ADR's index entry
core/deploy/tools/README.md                                              edit   # the composer row (line 110): flags and outputs
docs/organizations.md                                                    edit   # the organization-level roll-up; no new heading
core/standards/gate-efficacy-standard.md                                 edit   # one named-gap register row (F-5)
# ── #9296 (W3) ──
core/standards/agent-handoff-framework.md                                edit   # new § 12 Dimension 11 per-organization fan-out; renumber to 13 and 14; frontmatter; version row
core/standards/c2-intake-sweep-path-a.md                                 edit   # new § 11 per-organization runs; § 5 pointers
core/standards/c3-external-sync-path-b.md                                edit   # new § 12 per-organization runs; § 5 pointers
core/specs/operational-artifact-inventory.md                             edit   # new § 9 Scheduled Tasks per Organization (Tier-A)
docs/organizations.md                                                    edit   # scheduled tasks and fan-out per organization
operations/skills/weekly-status-rollup/SKILL.md                          edit   # § Generation Schedule bullet — sanctioned pmo-skill-editor Targeted edit
core/deploy/tools/tests/test_organization_fan_out.py                     add    # mode 100755; reads the two-organization fixture only
core/config/allowlists/script-execution-allowlist.txt                    edit   # four rows plus narrative
.github/workflows/release-tooling-smoke.yml                              edit   # one closeout-smoke step
# ── #9294 (W4) ──
core/specs/operational-artifact-inventory.md                             edit   # new § 10 Shared-Record Read Sites, with search, denominator and arms (Tier-A)
operations/templates/people-roster-template.yaml                         edit   # Reading contract
core/disciplines/people-coverage-graph.md                                edit   # § 2.2 line 51: one representation within one organization
docs/organizations.md                                                    edit   # readers and operator-local tools
operations/skills/project-initiator/SKILL.md                             edit   # shared block plus Mode A portfolio rule — sanctioned
operations/skills/daily-status/SKILL.md                                  edit   # shared block plus Inputs 7 and 8 reader — sanctioned
operations/skills/health-check/SKILL.md                                  edit   # shared block — sanctioned
operations/skills/ppm-agent/SKILL.md                                     edit   # shared block — sanctioned
operations/skills/comms-writer/SKILL.md                                  edit   # shared block — sanctioned
operations/skills/delivery-engine/SKILL.md                               edit   # shared block — sanctioned
operations/skills/tracker-manager/SKILL.md                               edit   # shared block — sanctioned
operations/skills/weekly-status-rollup/SKILL.md                          edit   # Person reads at lines 196 and 356 filter by the served organization — sanctioned
operations/skills/daily-status/references/ambient-sweep-digest.md        edit   # § 1 reader — sanctioned, in the daily-status session
# ── Generated (class of source; not counted) ──
packages/weekly-status-rollup.skill                                      edit   # rebuilt in each of the W2, W3 and W4 sessions (Check 7)
packages/weekly-status-rollup.skill.sha256                               edit
packages/project-initiator.skill                                         edit   # W4 session
packages/project-initiator.skill.sha256                                  edit
packages/daily-status.skill                                              edit   # W4 session
packages/daily-status.skill.sha256                                       edit
packages/health-check.skill                                              edit   # W4 session
packages/health-check.skill.sha256                                       edit
packages/ppm-agent.skill                                                 edit   # W4 session; also carries the roster-template injection
packages/ppm-agent.skill.sha256                                          edit
packages/comms-writer.skill                                              edit   # W4 session; also carries the roster-template injection
packages/comms-writer.skill.sha256                                       edit
packages/delivery-engine.skill                                           edit   # W4 session
packages/delivery-engine.skill.sha256                                    edit
packages/tracker-manager.skill                                           edit   # W4 session
packages/tracker-manager.skill.sha256                                    edit
```

#### Release-wide explicit non-scope

```
core/ADRs/ADR-243-portfolio-scoped-selection.md                          NOT EDITED   # fenced (HD-Fence); its D2 membership rule stands (R-3)
core/ADRs/ADR-245-organization-boundary.md                               NOT EDITED   # stays Proposed; cited by path; the amend option was not taken
core/deploy/tools/tests/fixtures/                                        NOT EDITED   # every variant tree built in-test (CIAC-4)
core/automations/registry.md                                             NOT EDITED   # #9296 AC-1: no new field
core/schemas/automation-registry-schema.md                               NOT EDITED   # #9296 AC-1: no new field
core/standards/scheduler-adapter-routine-firing.md                       NOT EDITED   # no instance-side binding; conditional closed, not taken
core/deploy/tools/resolve-automation-binding.sh                          NOT EDITED   # no instance-side binding; conditional closed, not taken
core/standards/instance-data-placement-standard.md                       NOT EDITED   # #9296 AC-8: no register row
core/standards/template-storage.md                                       NOT EDITED   # HD-9294-F1: lines 202–203 carry no selection rule
packages/pmo-skill-refiner.skill                                         NOT EDITED   # follows template-storage.md (HD-9294-F1)
packages/pmo-skill-refiner.skill.sha256                                  NOT EDITED
packages/pmo-process-designer.skill                                      NOT EDITED
packages/pmo-process-designer.skill.sha256                               NOT EDITED
packages/eval-writer.skill                                               NOT EDITED
packages/eval-writer.skill.sha256                                        NOT EDITED
packages/release-planner.skill                                           NOT EDITED
packages/release-planner.skill.sha256                                    NOT EDITED
core/disciplines/memory-architecture.md                                  NOT EDITED   # no persisted organization-tier home; conditional closed, not taken
core/standards/operational-artifacts.md                                  NOT EDITED   # the same
core/deploy/tools/add-organization.py                                    NOT EDITED   # the same
core/deploy/tools/tests/test_add_organization.py                         NOT EDITED   # the same
core/deploy/tools/_frontmatter.py                                        NOT EDITED   # the resolver does not import it (HD-WriteSet; R17 retired)
```

- No card of milestone #459, no issue of entity-key-and-referential-contract, and none of #9187, #9305 or #9306 is edited.
- **Placement:** every new file sits at a current-main path (`core/deploy/tools/`, its `tests/`, and `core/ADRs/`).

## Tier-A activated design artifacts

Each row is graded by G-CL6 at Stage 13, at file level, as a body delta above 3 lines over the release range.

| Card | Artifact path | Section | Flow class | Trigger | Authority |
|---|---|---|---|---|---|
| #9294 (W4) | `core/specs/operational-artifact-inventory.md` | the new § 10 Shared-Record Read Sites table | data flow | the inventory records producer → consumer reads of shared records across two or more components | design F-8; Collective Review § 4 (declared at Commit 0) |
| #9295 (W2) | `core/standards/portfolio-writeback-contract.md` | § 7.6, the embedded `portfolio-scoping` data-flow diagram, refreshed to add the resolver node | data flow | the contract's cross-component flow changes | design F-13; Collective Review § 4 (declared at Commit 0) |
| #9296 (W3) | `core/standards/agent-handoff-framework.md` | the new § 12 dispatcher table | data flow | the C2/C3 → C4 run-record location changes across components (two or more producers, one consumer) | design F-8, confirmed by the hub at Commit 0 |
| #9296 (W3) | `core/specs/operational-artifact-inventory.md` | the new § 9 Scheduled Tasks per Organization table | data flow | the same | design F-8, confirmed by the hub at Commit 0 |

- **Why the #9296 rows are here.** The #9296 design's A6 section declares them, and it leaves activation to the hub, "as it did for #9294 F-8". The Collective Review record decides #9294 F-8 and #9295 F-13 and is silent on #9296 F-8. The hub confirmed both rows at Commit 0: they are the same class as #9294 F-8, which Collective Review adopted, and #9296 AC-7's parity arm is built on the § 12 dispatcher table, so the table carries weight (§ Deviation Log DEV-11).
- **#9293** declares no Tier-A artifact (its design's A6 reads N/A).

## Integration rows amended at Collective Review

Each design carries its own INT register. The Collective Review record's § 3 amends these rows, and Stage 8 grades each one on the card that owns the surface:

| Row | Change |
|---|---|
| INT-2 | A surface that stages or writes into an anchor project passes both flags in one call when the request also names an organization, and treats exit 33 as a stop (R-4). Any other call passes at most one flag. |
| INT-6 | The dispatcher reports `unowned` from its no-flag answer. Each organization's spoke reads `portfolios` from its own `--org` answer. For c2 and c3, the dispatcher resolves each item with `--project <absolute path>` (never `--org`, never both) and hands each spoke its item list in `inputs`. A fire costs N + 1 + M resolver calls, where M is the number of placed files or tracked projects. |
| INT-7 | The anchor rung passes `portfolio_id=` from the new binding function. |
| INT-8 | The composer's docstring binding list names the new function. |
| INT-11 | #9296's test reads columns 8–10 by position. |
| INT-12 | The reader is the reader in #9294 AC-11. |
| INT-15 (new) | The c3 partition and the composer agree on every project's organization, because both reach it through the same anchor-rung binding. |

**The interface W1 builds** (Collective Review § 3), quoted by every consumer:
- **Check order.** The first step that applies decides:
  1. configuration errors and the one stop: exit 2;
  2. zero or one organization: rung `inert`, judging only `--org`; an id no Organization record carries exits 13;
  3. path validation: a relative `--project` resolves against `--root`;
  4. the rungs: named, anchor, only active;
  5. with both flags given, the mismatch check: exit 33.
- **The answer.** TSV columns 1–7 are unchanged. Three columns are appended: 8 `chain`, 9 `portfolios`, 10 `unowned`.
- **Partition.** At two or more organizations the three lists partition the active Portfolio set, with closed or archived organizations' portfolios reported by no list.
- **JSON.** The JSON answer carries the same three keys, so `ac3_json` reads 12 keys.

## Risk Register

| ID | Risk | Severity | Owner | Mitigation |
|---|---|---|---|---|
| R1 | **Size Override:** 32 raw / 42 effective, above the 15–25 band (operator decision 2026-12-04, D-G3) | MEDIUM | hub | Collective Review recounted 10 / 13 / 8 / 9 surfaces, all L; the bundle is unchanged. A card above 15 surfaces or a bundle above 42 is a Tier 2 for the hub |
| R2 | **Start-condition Override:** the milestone started before milestone 2's Stage 13 close | LOW (retired in fact) | hub | Milestone 2 closed on 2026-12-04 at 14:25Z and #9283 is closed; the Override stays in the Deviation log as the record |
| R3 | **#459 shared files, reconciled by whichever lands second:** `docs/module-apis.md` (#9288 / #9293); the composer's docstring binding list and the § 8 block (#9288 / #9293, #9295); `operations/templates/people-roster-template.yaml` and `core/disciplines/people-coverage-graph.md` (#9287 / #9294); `docs/organizations.md` (#9286, #9287 / #9294, #9295, #9296); the registration sites, meaning the allowlist, manifest, tools README and smoke workflow (#9286, #9288 / #9293, #9296); `packages/comms-writer.skill` and `packages/ppm-agent.skill` (#9287 / #9294) | MEDIUM | the second milestone's Stage 6 | Rebase onto the first. Stage 9 re-runs the cross-PR audit. #459's hub holds one notice naming the new binding function and the appended answer columns. No #459 card is edited from here |
| R4 | **Package sidecars:** 8 packages are rebuilt, and another release could edit those skills or the roster template | LOW | the second to merge | Rebuild with `build-skill-packages.sh` (Check 7). `core/standards/template-storage.md` is no longer in scope (HD-9294-F1) |
| R5 | **Soft build edge on #9288:** #9293 consumes `project_organization()`, which exists only after #9288 merges | MEDIUM | W1 | W1 does not wait. If #9288 is not on `main`, W1 carries #9424 Change 3 (a)+(b) verbatim, and the second merge takes the docstring union (design D-5) |
| R6 | **#7508 shared roll-up home:** #9295 AC-2's staging rule is keyed to it | MEDIUM | #9295 W2; hub notice | Closed at Collective Review: an anchored run stages under its anchor; any other run stages under the member with the lowest `project_id`; when #7508's home lands, whichever lands second keys it by `organization_id`. The hub refreshes its #7508 notice (HD-9295-Notice) |
| R7 | **#5854 and #5857 edit the composer and contract,** which puts the byte-identity digests at risk | MEDIUM | #9295 Stage 6 | Re-pin digests only with a recorded reason; AC-3 and CIAC-3 guard |
| R8 | **#9414:** a scoped run's member count and its body disagree today, and AC-1 extends the same report line | LOW | #9295 W2 | The design's F-6: the organization line sets its member count after selection, so it does not inherit the miscount |
| R9 | **Merge hold:** no merge until PR #9258 merges | **discharged** | hub | PR #9258 merged 2026-12-04T21:39Z as `e31cdd9ea` (HD-Baseline); from here, one merge to main at a time |
| R10 | **Version contention.** `v6.05` is claimed. This release is minor (DEV-49), provisional `v6.06`, and so are #9480 and #9260, so the three contend for `v6.06` (CONTENTION-BOTH) | LOW | hub, Stage 12 | Whichever merges first claims `v6.06`. Phase B3 compares the dry run with `ls-remote`, and the atomic claim decides; if it binds another number, AI-004 re-stamps the eight skills and their packages before the merge |
| R11 | **ADR-number contention:** next-free is 246 at composition, and #9259 already adds an ADR-246 at `2d1d2c723`; #9260 still adds an ADR-244 and renumbers at its merge. A branch claim does not bind, so whichever release merges first takes 246 | LOW | Commit 0; Stage 12 A.5.7 | `renumber-adr.py --detect` at Commit 0 and at A.5.7 (HD-9295-ADR). If #9259 merges first, this release re-claims the next-free number at that point and renames its ADR file, its index entry, every citation and this plan's File Change Matrix row in the same change, because the delivery check reads the declared path |
| R12 | **Stage-12 CI:** the macOS install CI runs about 4 h per head, and a draft-to-ready flip does not re-run `install-tests.yml` | MEDIUM (schedule) | hub, Stage 12 | Mark the PR ready, then push or re-run explicitly so `install-tests.yml` runs on the final head; budget the 4 h window |
| R13 | **Instruction-text compliance:** eight skills each state the served organization, with no runtime guard | MEDIUM | #9294 Stage 8 | AC-2 read per surface; narrowed by #9294 AC-10, CIAC-9 and CIAC-10 (Collective Review § 6 item 3) |
| R14 | **Inventory staleness** if #9294 lands before the surfaces it lists | LOW | plan | W4 goes last; CIAC-5 |
| R15 | **§ 8.3 reopened by #9295:** it must keep ADR-243 D2, D5, D6 and D7, and ADR-243's file is fenced | MEDIUM | #9295 W2 | ADR-247 states each; Stage 9 Deep |
| R16 | **Bump class:** recorded **major** (HD-R16; `RELEASE_PROTOCOL.md` line 245); **minor** by the operator's override at Stage 9 (DEV-49) | LOW | hub | Provisional `v6.06`. The eight skills' stamps and their packages moved to `v6.06` before the Stage 7 re-review |
| R17 | **`_frontmatter.py` consumer count** if the resolver imports it | **retired** | — | The resolver does not import it (HD-WriteSet); the row left the matrix |
| R18 | **Rollback complexity:** eight skills, 8 packages and a decision record | MODERATE | hub | Revert the merge; supersede an ADR, never delete it |
| R19 | **W1's answer shape is shared by three cards.** It becomes MODERATE to reverse once W4 binds it (Collective Review § 6 item 3) | MODERATE | W1; hub | Build W1 first; CIAC-7, CIAC-9 and CIAC-10; INT-11's positional read |
| R20 | **The R-3 residual:** at two or more organizations with one portfolio active, a keyless project created by hand still composes into that portfolio's organization | LOW | operator (Stage 9 GO); Stage 13 | Named in the Stage 9 GO briefing as a cross-organization path; carried to Stage 13 as a follow-up candidate. A change needs a decision superseding ADR-243 D2, which is the operator's |

## Cross-Issue Acceptance Criteria

**Cross-Issue Acceptance Criteria**
- [ ] **CIAC-1 (#9294 × #9295 × #9296 on `docs/organizations.md`):** the two existing sections the three cards revise each stay exactly once in the integrated page. *Method:* `grep -c -E "^## (Which organization a run serves|What the boundary does today)" docs/organizations.md` expect 2. *Graded at Stage 9 QC3.5 on the merged PR.* Stage 5 adds the name of each new section.
- [ ] **CIAC-2 (#9293 × #9294 on the contract's per-run subsection):** the subsection `docs/module-apis.md` cites is the same subsection, by heading, number and path, that every in-scope surface cites. *Method:* declared, verification deferred to #9293 AC-4 and #9294 AC-2. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-3 (#9293 × #9295 on `core/deploy/tools/compose-portfolio.py`):** after the § 8.4 extraction and the organization-level roll-up, the composer's byte-identity regression arm survives. *Method:* `grep -c -F "organization-byte-identity" core/deploy/tools/compose-portfolio.py` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.* Behaviour is graded by the self-test's own CI run.
- [ ] **CIAC-4 (#9293 × #9295 × #9296 on the composer fixtures):** no fixture file is added or changed; every variant tree is built in-test. *Method:* `git diff --name-only origin/main...HEAD -- core/deploy/tools/tests/fixtures/` expect 0. *Graded at Stage 9 QC3.5 on the merged PR.* Control arm: the same scope assertion over `core/deploy/tools/` returns at least 1 (the new resolver).
- [ ] **CIAC-5 (#9294 × #9295 × #9296 on the read-site inventory):** the inventory lists the organization-level roll-up and the scheduled fan-out among the surfaces that read shared records, each with its edit owner. *Method:* declared, verification deferred to `core/specs/operational-artifact-inventory.md` (the read-site inventory section). *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-6 (#9295 × #9296 on `operations/skills/weekly-status-rollup/SKILL.md`):** the skill states once whether each organization's scheduled run includes the organization-level roll-up, and § Generation Schedule agrees with the roll-up instruction. *Method:* declared, verification deferred to `operations/skills/weekly-status-rollup/SKILL.md` § Generation Schedule. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-7 (#9293 × #9295 × #9296 on the resolver's `portfolios`):** on a T3-shaped in-test tree, where one organization owns two portfolios, each organization's resolver `portfolios` equals the `portfolios:` segment of the composer's `--organization` report line. *Method:* declared, verification deferred to `core/deploy/tools/tests/test_organization_fan_out.py` (the arm #9295 AC-7 names, whose mutant drops one portfolio from the resolver's list). *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-8 (#9296 × #9294 on the stop record and its reader):** every stop appends one content-free `status: error` record, and the daily-status reader renders it as RAN-ERROR. *Method:* declared, verification deferred to #9296 AC-4 (its stop arm, whose mutant drops the record) and #9294 AC-11 (daily-status Inputs 7 and 8 and the digest's § 1). *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-9 (#9293 × #9294 × #9295 on the disagreeing pair):** every surface that stages or writes into an anchor project treats the resolver's exit 33 `mismatch` as a stop. *Method:* declared, verification deferred to #9293 AC-6, #9294 AC-7 and #9295 AC-2. *Graded at Stage 9 QC3.5 on the merged PR.* Collective Review's count runs over the seven SKILL.md files that carry W4's shared block (the six skills that write into the active project, plus health-check) and weekly-status-rollup's organization-level section; control: the same count over a planted copy without the sentence gives 0.
- [ ] **CIAC-10 (#9294 × #9295 × #9296 on the locator and the cannot-run rule):** the rule appears in each place R-1 names: the shared block in the seven SKILL.md files, weekly-status-rollup's organization-level section, and framework § 12's dispatcher. *Method:* declared, verification deferred to #9294 AC-5, `operations/skills/weekly-status-rollup/SKILL.md` (its organization-level section) and `core/standards/agent-handoff-framework.md` (§ 12, the dispatcher). *Graded at Stage 9 QC3.5 on the merged PR.* Collective Review's count of the locator sentence runs over the nine files; control: a planted copy without it gives 0.

CIAC-1 to CIAC-6 are the Stage-4 text, verbatim. On CIAC-1: no design adds a level-2 section to `docs/organizations.md`, so its count stays 2. CIAC-7 to CIAC-10 carry the Collective Review record's § 4 predicates. Their methods are in the lint's declared form, because each names a test arm W3 creates, or a read (§ Deviation Log DEV-10).

Lint record, from `bash release/tools/verify-release-plan.sh --ciac-lint` on this file at composition: `CIAC-LINT-SUMMARY declared=10 parsed=10 clean=3 declared-deferral=7 flagged=0` (rc 0).

## Verification Plan

**AC baseline**, read at `e31cdd9ea` on 2026-12-05T01:03Z. The body revisions are 2026-12-05T00:26:02Z, :04Z, :06Z and :08Z: the Collective Review adjustments, read back.
- **Current counts:** #9293 = 8 ACs · #9294 = 12 · #9295 = 7 · #9296 = 8.
- **Stage-4 baseline:** 4 / 4 / 3 / 3, read at `818257e27`. It is history.

`ac_baseline: { #9293: 8, #9294: 12, #9295: 7, #9296: 8, read_at: e31cdd9ea }`

### Per-Issue Verification

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #9293 | AC-1 | declared, verification deferred to `core/deploy/tools/tests/test_resolve_run_organization.py`: the rung arms `ac1_rung_named`, `ac1_rung_anchor`, `ac1_rung_only_active`, `ac1_named_superseded`; the stop arms `ac1_stop_named_closed` and its archived twin, `ac1_stop_anchor_inactive`, `ac1_stop_anchor_unassigned`, `ac1_stop_anchor_polluted`, `ac1_stop_anchor_unresolved`, `ac1_stop_anchor_conflicting`, `ac1_stop_anchor_neutral`; and `ac1_named_unreadable`. All run on in-test variants of `portfolio-composer-two-organization`. The design's `ac1_named_before_anchor` is superseded by the AC-6 exit-33 arm | every arm PASS; each goes RED with its rung or stop removed |
| #9293 | AC-2 | declared, verification deferred to the resolver suite arms `ac2_inert_zero`, `ac2_inert_one`, `ac2_inert_no_walk`, `ac2_unmigrated_stop`, `ac2_stop_precedes_rungs` and `ac2_shared_complete_under_drift` | inert at one organization or none; the stop names the add-organization tool; control: the unstripped fixture does not stop |
| #9293 | AC-3 | declared, verification deferred to the resolver suite arms `ac3_choose`, `ac3_no_active` and `ac3_json` | exit 30 with no organization plus the 2 active ones; `ac3_json` reads 12 keys (Collective Review § 3); control: a named organization returns one |
| #9293 | AC-4 | `grep -c -F "portfolio-writeback-contract.md" docs/module-apis.md` at least 1 [READER-GRADED — the line cites § 8.6, "The per-run rule for surfaces other than the composer", by heading text, number and path] | 1 or more (baseline 0 at `e31cdd9ea`) |
| #9293 | AC-5 | declared, verification deferred to the resolver suite arm `parity_one_active_keyless` and its two variants: `parity_one_active_own_key` (the review's P-A3) and the polluted-key arm `parity_one_active_polluted_key` | keyless and own-key arms: the resolver's `--project <copy>/proj-a` answer and the composer's `--portfolio port-a` run both give `org-a`; polluted-key arm: the resolver exits 12 `polluted` and the composer holds `proj-a` out as polluted, so neither assigns it; RED without the anchor-rung binding function |
| #9293 | AC-6 | declared, verification deferred to the resolver suite arms for the check order and exit 33 (W1 names them) | on the two-organization fixture, `--org org-a --project <copy>/proj-b` exits 33 and an agreeing pair exits 0; the same disagreeing pair at one organization exits 0 with rung `inert` |
| #9293 | AC-7 | declared, verification deferred to the resolver suite arms on in-test trees T0 (the fixture as committed), T1 (one Portfolio key removed), T2 (one key unreadable) and T3 (one organization owning two portfolios), plus the partition arm with one organization closed | `chain`, `portfolios` and `unowned` follow the seven existing columns in TSV and JSON; T1 and T2 land in `unowned`, T2 with its disposition; the three lists partition the active set |
| #9293 | AC-8 | declared, verification deferred to the resolver suite's path arms | a relative `--project` from another working directory equals the absolute call; on the single-portfolio fixture the same call exits 10 |
| #9294 | AC-1 | declared, verification deferred to a re-run of the search that `core/specs/operational-artifact-inventory.md` § 10 states (invocation, denominator, sensitivity and specificity arms) | the re-run reproduces the inventory's count and rows; its arms read as the inventory states |
| #9294 | AC-2 | declared, verification deferred to the Stage-8 read of each in-edit-scope surface the inventory lists (the seven shared-block skills and weekly-status-rollup) | each cites § 8.6 by heading, number and path and states the served organization off the stakeholder surface; out-of-scope surfaces byte-unchanged |
| #9294 | AC-3 | `grep -c -i -F "operator-local" docs/organizations.md` at least 1 [READER-GRADED — the note says operator-local tools adopt the same rule] | 1 or more (baseline 0) |
| #9294 | AC-4 | `grep -c -F "ADR-245" core/disciplines/people-coverage-graph.md` at least 1 [READER-GRADED — § 2.2 holds the one-representation rule within one organization and cites Decision item 5] | 1 or more (baseline 0) |
| #9294 | AC-5 | declared, verification deferred to the Stage-8 read of the shared block in the seven skills, and CIAC-10's locator count | locator `PMO_SRC_ROOT`, else the checkout, else the workspace's platform folder; when the resolver cannot run, at most one candidate leaves the run unchanged, and two or more, or an unreadable count, stops with the handoff |
| #9294 | AC-6 | declared, verification deferred to the Stage-8 read of the shared block in each skill | exit 30 has a scheduled branch; at two or more organizations a named portfolio outside `portfolios` stops; a composed skill takes its caller's served organization; at the inert rung no check runs |
| #9294 | AC-7 | declared, verification deferred to the Stage-8 read of each skill that writes into the active project, and CIAC-9's count | both flags passed in one resolver call when the request also names an organization; exit 33 is a stop |
| #9294 | AC-8 | declared, verification deferred to the Stage-8 read of project-initiator Mode A | at two or more organizations the Portfolio input is required and drawn from the served organization's active portfolios; with none, the run stops; `portfolio_id` written whenever a portfolio is chosen |
| #9294 | AC-9 | declared, verification deferred to the Stage-8 read of the shared block | "names an organization" means an `organization_id` or the exact name of an Organization record; a party company is never passed as `--org` |
| #9294 | AC-10 | declared, verification deferred to the Stage-8 read of each skill | at two or more organizations, membership is read against `chain` and `portfolios`, and any disposition other than `ok` is unreadable; at the inert rung nothing is filtered |
| #9294 | AC-11 | declared, verification deferred to the Stage-8 read of `operations/skills/daily-status/SKILL.md` Inputs 7 and 8 and `operations/skills/daily-status/references/ambient-sweep-digest.md` § 1 | RAN-ERROR when the served organization's run-log or the latest dispatcher record is fresh and failed; an absent keyed file with a fresh dispatcher error renders that error, not "not configured" |
| #9294 | AC-12 | `grep -c -F "resolve-run-organization.py" operations/skills/weekly-status-rollup/SKILL.md` at least 1 [READER-GRADED — the resolver invocation appears once, in #9295's organization-level step 1; the Person reads at baseline lines 196 and 356 use the composer's `Organization:` line in a portfolio-level run and that step's answer in an organization-level run] | 1 or more (baseline 0) |
| #9295 | AC-1 | declared, verification deferred to `python3 core/deploy/tools/compose-portfolio.py --self-test`, arm `organization-rollup`, which builds its tree in-test and asserts the served organization is named off the stakeholder surface (mutation M1 lets a record of the second organization through) | rc 0; the OK line names `organization-rollup` and `organization-rollup-guards`; M1 turns the arm RED |
| #9295 | AC-2 | declared, verification deferred to the Stage-8 read of the organization-level output's staging and run summary on the in-test tree, and the composer arm `single-portfolio-unchanged` | an anchored run stages under its anchor and stops if the anchor is not a member; an anchored run that names an organization stops on exit 33; any other run stages under the lowest-`project_id` member; nothing outside the members; single-portfolio staging unchanged |
| #9295 | AC-3 | declared, verification deferred to the composer self-test arms `organization-byte-identity` and `single-portfolio-unchanged` (run by the smoke workflow's self-test discovery) | rc 0; both names on the OK line; the four pinned digests unchanged |
| #9295 | AC-4 | declared, verification deferred to the composer self-test arm `organization-rollup-guards`, its one-closed-organization case beside its "One organization" case (R-2) | with one closed organization, the organization-level output equals the union of the portfolio runs |
| #9295 | AC-5 | declared, verification deferred to the composer self-test arm `organization-rollup-guards`, its AC-5 cases: `proj-u`, a portfolio-unassigned project keyed to `org-b`, counted in `org-a`'s line and named in `org-b`'s control line; and the same project with a polluted key | that project is counted under `excluded, another organization` and never named; an unreadable key is listed as owner key unreadable |
| #9295 | AC-6 | declared, verification deferred to the composer self-test arm `organization-rollup-guards`, its AC-6 case on a two-organization tree with no Portfolio record, run at the projects root, beside its narrowed-root specificity control | the refusal names the missing Portfolio records and the remedy |
| #9295 | AC-7 | declared, verification deferred to `core/deploy/tools/tests/test_organization_fan_out.py` (W3 creates it; arm `ciac7_resolver_portfolios_equal_composer`, whose mutant `mutant_resolver_drops_portfolio` drops one portfolio from the resolver's list) and the Stage-8 read of `operations/skills/weekly-status-rollup/SKILL.md` § Generation Schedule; #9295's Stage 7 and Stage 8 grade it on a head that includes W3 | § Generation Schedule reads `portfolios` from each organization's resolver answer; the arm PASSes and its mutant goes RED |
| #9296 | AC-1 | `git diff --name-only origin/main...HEAD -- core/automations/registry.md core/schemas/automation-registry-schema.md` expect 0 [READER-GRADED — the convention in `core/standards/agent-handoff-framework.md` § 12 states fan-out per active organization at fire time, per ADR-245 item 7, and no task carries a binding] | 0 · control: the same assertion over `core/` → at least 1 |
| #9296 | AC-2 | declared, verification deferred to the fan-out test arm `ac2_spoke_receives_organization` (mutant `mutant_org_not_passed`) and the control arm `ac2_control_spoke_without_organization` | PASS; a spoke given no organization is reported |
| #9296 | AC-3 | declared, verification deferred to the fan-out test arm `ac3_one_output_per_organization` (mutants `mutant_single_unscoped_run` and `mutant_select_all_portfolios`) | 2 outputs on the two-organization fixture, one per organization |
| #9296 | AC-4 | declared, verification deferred to the fan-out test arm `stop_produces_no_output`, which also asserts the error record (mutants `mutant_output_on_stop` and `mutant_stop_drops_record`) | each stop appends one content-free `status: error` record: a dispatcher stop to the unkeyed run-log, a spoke stop to that organization's run-log |
| #9296 | AC-5 | declared, verification deferred to the fan-out test arms `ac5_t2_unowned_reported` on T2, an unowned portfolio (mutant `mutant_unowned_not_reported`); `ac5_t3_organization_rollup_scheduled` on T3, one organization owning two portfolios (mutants `mutant_org_rollup_never` and `mutant_org_rollup_at_one`); and `ac5_portfolio_set_is_resolver_portfolios` (mutants `mutant_spoke_raw_key_equality` and `mutant_select_all_portfolios`) | the unowned portfolio is reported by some run; the T3 organization's organization-level roll-up is scheduled |
| #9296 | AC-6 | declared, verification deferred to the Stage-8 read of c2 and c3 and the fan-out test arms `int6_call_shape` (mutant `mutant_both_flags`) and `ac6_per_item_resolution` (mutants `mutant_item_not_resolved`, `mutant_neutral_escalation_one_org` and `mutant_escalation_names_file`) | each item resolved at the dispatcher with `--project <absolute path>`; organization-neutral stall escalations copied into every organization's `escalations[]` as content-free counts |
| #9296 | AC-7 | declared, verification deferred to the fan-out test's parity arm `ac7_dispatcher_table_parity` (mutants `mutant_table_row_altered` and `mutant_table_row_dropped`, each an altered copy of the table) | framework § 12's dispatcher table equals the test's reference dispatcher map |
| #9296 | AC-8 | `git diff --name-only origin/main...HEAD -- core/standards/instance-data-placement-standard.md` expect 0 [READER-GRADED — each added location sentence states the surface's class and governed home per the placement standard's S-12/S-13 rows and the path it resolves to until cutover; the per-organization state rule lives in c2 § 11 and c3 § 12, with framework § 12 pointing to them] | 0 · control: the same assertion over `core/standards/` → at least 1 |

**What the rows are.**
- **Re-bound carried rows.** The 14 Stage-4 rows (#9293 AC-1 to AC-4, #9294 AC-1 to AC-4, #9295 AC-1 to AC-3, #9296 AC-1 to AC-3) are re-bound to the arms the designs named and the Collective Review record amended.
- **Added rows.** The 21 rows for the criteria Collective Review added (#9293 AC-5 to AC-8, #9294 AC-5 to AC-12, #9295 AC-4 to AC-7, #9296 AC-4 to AC-8) bind to the arms and reads that record names.
- **Declared form.** Suite and self-test rows use the declared form, because the executor does not run `python3`.
- **Binding rule.** **Amending a criterion obliges updating its bound row in the same change.**

**Release-wide checks:**
- `bash core/deploy/deploy.sh --check` grades Check 7 package freshness for the 8 rebuilt packages, Check 9 mirror sync, and Check 14 doc links.
- The composer's `--self-test`, the resolver test, the fan-out test and the new arms. `.github/workflows/release-tooling-smoke.yml` runs them.
- The CIACs above, and the Tier-A rows (G-CL6 at Stage 13).

## Delivery Strategy · Rollback Strategy

- **Delivery:** single branch, one PR, serial waves (§ Implementation Sequence). Each wave commits and pushes each coherent slice. Per-issue closure actions are recorded at Stage 13 as "mark #9293, #9294, #9295 and #9296 as closed".
- **The release:** revert the single merge commit.
  - The resolver and both tests are new files, so the revert removes them.
  - The contract, standard, docs and skill text is additive and reverts cleanly.
  - The 8 packages regenerate from the reverted sources.
- **The decision record:** the new ADR is **marked Superseded or Deprecated, not reverted**, because the ADR-number integrity job blocks a gap in the sequence.
- A claimed version tag is **retained and recorded, never deleted**.
- **MODERATE / HIGH:** eight skills and a reopened contract § 8.3 revert together. The release writes no operator data.

## Quota Budget

- **Verdict:** PASS (per `quota-budget-protocol.md` Checkpoint A).
- **Parallel-eligible spokes per parallel stage** (from the A2 Stage Applicability Matrix): Stage 5: 3, ran as recommended · Stage 7: 4 · Stage 8: 4.
- **Per-spoke cost estimate:** `size:L` → the moderate–high ordinal band (source: heuristic, § 5).
- **Assumed or stated remaining usage-window envelope:** none stated at hub start → the conservative default, one full window.
- **Estimated cumulative draw % (worst parallel batch):** about 20–30% [INFERRED: 4 L spokes at the moderate–high band].
- **Routing:** PASS: proceed.
- **Note:** Checkpoint B, at every spoke launch, is the binding check. Stage 6 is serial under P0. Bands `[CALIBRATE-AFTER-3]` MEDIUM.

## Release Class declaration

**cross-cutting**, proposed = declared (D-ReleaseClass).
- **Cross-cutting triggers:**
  - (a) 0 `pipeline/stage-*.md` files;
  - (b) 0 of the six rule-defining surfaces;
  - (c) **3** in-bundle compositional edges → fires.
- **Novel triggers** (a) and (b) also fire: a new resolver tool, and open Stage-5 D-class choices, all resolved at Stage 5 and Collective Review. Cross-cutting takes precedence.
- **Posture:** engagement density **Tight** · Stage 9 review **Deep** · Stage 5 activation **ALL** · Stage 13 outcome window **30-day**.

## Operator Decisions — rendered

| ID | When | Decision | Reversibility |
|---|---|---|---|
| D-9 · Override (size band) | readiness run 1 | "Keep all four, over band" | CHEAP |
| D-G3 | readiness run 3 | "Approve 32 / 42 (Recommended)": the bundle counted at #9295's largest option; Collective Review's recount keeps it | CHEAP |
| D-1 · Override (start condition) | readiness run 1 | "Start before M2's Stage 13" (retired in fact, R2) | CHEAP |
| D-2 to D-8, D-G2-1 to D-G2-3 | readiness runs 1–2 | card-body deltas; the re-scope to an organization roll-up (D-7); need observed in the operator's deployment (D-8); distinct roll-ups per tier; in-test tree builds; the program-tier roll-up kept out of scope. Not re-opened | CHEAP |
| D-Hold | relayed | no merge until PR #9258 merges; binds Stage 12 only. **Discharged** (R9) | CHEAP |
| D-Plan | plan gate (7423856598) | the Stage-4 plan approved as posted, under the kickoff's standing authorization ("Stop for me only at Stage 9 GO and Stage 12 Execute; drive everything else to done") | CHEAP before Stage 6 |
| D-CR | Collective Review (7428245366) | **Approve.** The scope locks and Engineering is authorized for #9293, #9294, #9295 and #9296; each card's design of record is its Stage-5 design as amended by the record's § 3 and § 4 | CHEAP before Stage 6 |

**Hub determinations.**

| ID | Determination |
|---|---|
| D-C | single-branch topology; concurrency posture P0 |
| D-ReleaseClass | `cross-cutting` (proposed = declared) |
| D-Version (Stage 4) | minor, provisional v6.04. Superseded: HD-Baseline moved it to v6.05 when v6.04 was claimed, and HD-R16 made it major, v7.00 |
| D-Adjust | Stage-4 Card Adjustments d1 (amended), d2 (amended), d3, d4, d6 and d7 applied and read back; d5 was the hub's and done |
| D-Drift · D-R16 · D-Followups · D-Indeterminate | no A0 re-run for #9293's comment-only move; the major re-check at #9294 and #9295 Stage 5; three follow-ups to Stage 13; 22 INDETERMINATE cards outside the milestone |
| HD-Fence · D-ADR-245 · D-ADR-Number · D-Notice | ADR-243's file is not edited; ADR-245 stays Proposed; a new ADR is claimed by `renumber-adr.py --detect` at authoring and A.5.7; the hub's own #7508 notice is edited in place |
| D-S5-9293 | design accepted (7425415890) |
| HD-Baseline | baseline to `e31cdd9ea`; merge hold lifted; one merge to main at a time |
| HD-WriteSet | #9293 at 10 surfaces: `core/README.md` added, `_frontmatter.py` dropped; stamp stays unconstrained |
| HD-Drift | gate-efficacy line-324 inconsistency carried to Stage 13 |
| D-S5-9294 | design intake accepted (7426461072) |
| HD-9294-F1 | `core/standards/template-storage.md` and its four package rebuilds leave the write set |
| HD-9294-F4 | weekly-status-rollup joins #9294 as the eighth skill (Person reads at lines 196 and 356) |
| HD-R16 | **bump class major** (`RELEASE_PROTOCOL.md` line 245; the v6.00 precedent "minor is the operator's override") |
| HD-9294-CR · HD-9294-F7 | F-2(c), F-3 and F-8 carried to Collective Review; new Person records landing unkeyed at two or more organizations carried to Stage 9 and Stage 13 |
| D-S5-9295 | design intake accepted (7426461606) |
| HD-9295-ADR · HD-9295-Sched | ADR number re-claimed at Commit 0 and A.5.7; #9296 consumes #9295's scheduled answer |
| HD-9295-CR · HD-9295-Notice · HD-9295-Stage9 | F-13 and F-5 to Collective Review; the #7508 notice refreshed after scope-lock; F-8's citation-form tension to Stage 9, F-10 to Stage 13 |
| D-S5-9296 · HD-9296-F1 · HD-9296-CR | design intake accepted (7427307263); the daily-status reader moves to #9294 W4 as a Tier 1 [ADJUST] (12 → 13 files); F-2 onward to Collective Review |
| HD-A65 · HD-A65-Accept · HD-A65-Reviewer · HD-A65-Followup | A6.5 added for all four designs on #9476–#9479 (7425516861); Stage-5 acceptances are intake, not scope-lock; reviewers ran as fresh read-only sessions; the playbook and Procedure 1 gap carried to Stage 13 |
| HD-A65-9293 · HD-A65-R16 · HD-A65-459 · HD-A65-VPRJ | adopt CD-1, FM-2 and the § 8.6 corrections, decide CD-2 later; the minor-reading qualifier; one notice to #459's hub; V-PRJ-12 against § 7.2 to Stage 13 |
| HD-A65-9294 · HD-A65-9295 · HD-A65-9295-Map · HD-A65-9296 · HD-9296-F1-basis | review findings carried to Collective Review in pairings; weekly-status-rollup is a three-card edit target; HD-9296-F1's basis corrected (a slip reads "not configured", not MISSED) |
| R-1 to R-5 | settled by existing rules at Collective Review: the locator and cannot-run rule; one-closed-organization option (a); § 7.2 not scoped by organization (residual R20); fail closed with exit 33; the no-Portfolio-record refusal kept and worded by cause |

**Card Adjustments.**
- **Stage 4:** d1–d4, d6 and d7 (Tier 1 [ADJUST], D-Adjust).
- **Collective Review § 5:** the Affected Files changes on all four cards, each card's new acceptance lines, the editability stamps for #9293, #9294 and #9295, and #9468's version and package count. All were applied and read back before the record posted.

## Stage 9 briefing lines (carried forward, Collective Review § 7)

- **Stage 9 GO briefing:**
  - the R-3 residual, named as a cross-organization path (R20);
  - the major bump, with its basis and the minor override path (R16);
  - #9294 F-7: new Person records land unkeyed at two or more organizations; check whether milestone #459 owns placement;
  - #9295 F-8's citation-form tension: heading-text citations against CIAC-2's numbered § 8.6 form.
- **Stage 12 operator step:** the resolver and #9296's test are rowed in the script-execution allowlist at birth. The deployed hook allowlist follows only after the operator runs `./update.sh --surfaces-only`.
- **Stage 13 follow-up candidates** (filed at Phase A10.5 only if each passes the threshold):
  - § 7.2 scoped by organization (R-3);
  - a portfolio-less install with several organizations (R-5);
  - the portfolio line naming another organization's unassigned projects (#9295 FM-C);
  - a masked level-0 view (#9295 F-10);
  - V-PRJ-12 against § 7.2;
  - the PT-2 freshness slug miss;
  - the ladder topping at Portfolio;
  - the run-directory recovery gap;
  - gate-efficacy line 324 against line 323;
  - A6.5 absent from Procedure 1 and the playbook;
  - operator gates missing the `Upstream compatibility` subsection.

## Deviation Log

| ID | Stage | Deviation | Authority |
|---|---|---|---|
| DEV-1 | 6 (Commit 0) | Engineering Commit 0 is written by the W1 Engineering spoke, which copies this file byte for byte. A staging spoke composed it from the Stage-4 plan as amended by the later records, and changed no repository while doing so | the hub's composition brief for Commit 0 |
| DEV-2 | 6 (Commit 0) | The baseline is re-pinned from `818257e27` to `e31cdd9ea`. PR #9258 merged at 2026-12-04T21:39Z, and the merge hold (R9) is discharged. The move touched one FCM file, `core/standards/gate-efficacy-standard.md`, and every Stage-5 design read it at `e31cdd9ea` | HD-Baseline (D-S5-9293 record, 7425415890) |
| DEV-3 | 6 (Commit 0) | The File Change Matrix is the Stage-5 refined set, not the Stage-4 projection. Changes from the projection: every placeholder `add` path carries its real name (the resolver, its test, the fan-out test, ADR-246); #9293's `_frontmatter.py` row dropped and `core/README.md` added; #9294's `template-storage.md` row and four packages dropped, weekly-status-rollup and the daily-status digest added; #9295's persisted-home, ADR-245-amend and inventory rows closed as not taken, and `gate-efficacy-standard.md` added; #9296's scheduler-adapter rows closed as not taken, and its registration sites made unconditional | the four Stage-5 designs; HD-WriteSet, HD-9294-F1, HD-9294-F4, HD-9296-F1; Collective Review § 5 |
| DEV-4 | 6 (Commit 0) | The bump class moved from minor (Stage 4, provisional v6.04) to **major** (provisional `v7.00`). The rule: `RELEASE_PROTOCOL.md` line 245, no single-organization carve-out. The minor reading's premise was qualified by HD-A65-R16. The renamed plan path is `plans/v7/`. Minor is the operator's override at Stage 9 | HD-R16 (7426461072, 7426461606); Collective Review § 5 |
| DEV-5 | 6 (Commit 0) | The Verification Plan is re-bound to the criteria as amended after Stage 4. The 14 carried rows bind to the design arms. The 21 rows for #9293 AC-5 to AC-8, #9294 AC-5 to AC-12, #9295 AC-4 to AC-7 and #9296 AC-4 to AC-8 bind to the arms and reads the Collective Review record names. #9295 AC-7's arm lives in `test_organization_fan_out.py`, which W3 creates, so #9295's Stage 7 and Stage 8 grade it on a head that includes W3 | Collective Review § 4; AC-Binding |
| DEV-6 | 5 → 6 | Collective Review adopted A6.5 counter-designs into the design of record; no design re-issue: stage-05 A6.5 output is advisory and Collective Review decides | Collective Review § 3 and § 4 (7428245366); HD-A65-Accept |
| DEV-7 | 6 (W1) | The #9293 design's arm `ac1_named_before_anchor` expects exit 0 with the named organization winning, on a disagreeing pair. The Collective Review's AC-6 makes that pair exit 33 `mismatch` at two or more organizations. W1 builds AC-6's arm in its place. The design's `ac3_json` 9-key assertion becomes 12 keys | Collective Review § 3 (R-4; the answer columns) and § 4 (#9293 AC-6, AC-7) |
| DEV-8 | 5 | Phase A6.5 was not scheduled by the Stage-4 plan or by Procedure 1. The hub added it after D-S5-9293, on sub-tasks #9476–#9479, and all four reviews ran before Collective Review | HD-A65 (7425516861) |
| DEV-9 | 5 → 6 | Card notes that still carry `[ASSUMPTION – CONFIRM — owner: Stage 5]` (or `owner: Solutioning`) after the lock are closed by their designs or by Collective Review. The cards were not edited after the lock to remove the labels. #9293's #5828 design-once note is closed by the design's D-10 (CONFIRMED). #9293's directional-placement note (tools and files named in Affected Files) is closed by the design and by D-S5-9293 / Collective Review § 5, which name every file. #9294's "to close: the AC1 inventory row for each" note is closed by the design's inventory rows, which list each deploy-side reader. #9296's scheduled-output note is closed by HD-9295-Sched, adopted unchanged at D-S5-9296 | the designs; D-S5-9293, HD-9295-Sched, D-S5-9296; Collective Review § 5 |
| DEV-10 | 6 (Commit 0) | The Collective Review record states CIAC-7 to CIAC-10's methods as an arm plus a read or a count. This file writes each in the CIAC lint's declared form, naming the same arm, path or per-issue criteria, and moves each count's control after the grading line. The predicates are unchanged | `stage-04-planning.md` § 6 (the CIAC authoring lint) |
| DEV-11 | 6 (Commit 0) | The #9296 rows in § Tier-A activated design artifacts are declared from the #9296 design's A6 section (F-8). The Collective Review record decides #9294 F-8 and #9295 F-13 and is silent on #9296 F-8, which the design leaves to the hub. The hub confirmed both rows at Commit 0 (same class as #9294 F-8; #9296 AC-7's parity arm reads the § 12 table) | the #9296 design F-8; hub determination HD-C0-TierA |
| DEV-12 | 6 (Commit 0) | The Collective Review record calls #9259's changes to `core/ADRs/README.md`, the allowlist and `core/standards/gate-efficacy-standard.md` append-only. At `2d1d2c723`, #9259's gate-efficacy diff changes one existing line (the `@@ -318,7` hunk) beside three appends, so that file's overlap is recorded as single-pr, LOW, not append-pattern | the cross-PR audit at `e31cdd9ea` (§ Contention Map) |
| DEV-13 | 6 (Commit 0) | Three stamps carry text the Collective Review adjustments made stale. #9454 says "the 11 W4 packages" and still names daily-status and health-check as conditional. #9455 carries persisted-home conditional instructions. #9456 (unchanged at Collective Review) names registry-row binding, fixture-script rows and the scheduler-adapter conditional. Their path classes and execution paths agree with § Agent-Editability Read; this file's counts (8 packages) and the Collective Review record govern | Collective Review § 5 |
| DEV-14 | — | The `domain_practice` label is carried unchanged from Stage 4 | the Stage-4 plan (D-Gates) |
| DEV-15 | 6 (W1) | **Both flags.** Contract § 8.6 step 5 says a stop on either rung decides, and does not say which rung's stop is read first when both stop. W1 reads the named rung's stop first, then the anchor rung's, and compares chain heads only when neither stops. Equal heads exit 0 with rung `named`, so an `--org` naming a superseded organization agrees with its head. Arms `ac6_order_rung_stop_before_mismatch` and `ac6_agree_by_chain_head` | W1 (Stage 6 B3 minor adjustment) |
| DEV-16 | 6 (W1) | **`--org` at zero or one organization.** The resolver is inert there and judges only `--org`: an id that no Organization record carries exits 13 `unresolved`. The design had judged it by disposition. Arm `ac2_inert_named_judged` is added; the design's arm list did not carry it | Collective Review § 3 (the check order) |
| DEV-17 | 6 (W1) | **The empty-field rule.** In the TSV answer a field that is empty or does not apply reads `-`. In JSON a field that does not apply is `null` and an empty list is `[]`. `chain` and `portfolios` are filled only at exit 0 on a rung other than `inert`; `unowned` is filled on every answer at two or more organizations | W1; contract § 8.6 (The answer) |
| DEV-18 | 6 (W1) | **A polluted anchor.** When the composer's `effective_portfolio` reports the anchor project's `portfolio_id` as polluted, the resolver exits 12 `polluted` with a notice on standard error, rather than resolving through the polluted value. Arm `ac1_stop_anchor_polluted` | W1; contract § 8.6 (Exit codes, 12) |
| DEV-19 | 6 (W1) | **AC-5's polluted-key variant is built two ways:** `parity_one_active_own_key` (the review's P-A3) and `parity_one_active_polluted_key` (a polluted `portfolio_id`), beside the control `parity_explicit_key_kept` | Collective Review § 4 (AC-5) |
| DEV-20 | 6 (W1) | **The key-conflict arm plants two ACTIVE records.** `ac1_stop_anchor_conflicting` adds a second active record of the same Portfolio naming a different organization. An archived second record is a § 7 conflicting-states configuration error (exit 2), not a key conflict | Collective Review (FM-2) |
| DEV-21 | 6 (W1) | **One path check is dropped.** The resolver does not separately test that `--project` sits under `--root`, because the in-a-project test already refuses any path outside it (arms `err_anchor_outside_root`, `err_project_config_dir`). The existence check has its own arm, `err_project_missing_file` | W1 (Stage 6 B3 minor adjustment) |
| DEV-22 | 6 (W1) | **A structural arm is hardened.** The armed-red-then-revert run showed `struct_composer_delegates` passing with the delegation removed, because it matched a substring the composer's own closure also carries. It now finds a call to the module-level `organization_stop` inside `compose()`, with a control showing the closure's name alone does not satisfy it | W1 (the mutation run) |
| DEV-23 | 6 (W1) | **No numeric fragment in the `docs/module-apis.md` link.** The link targets the contract file, and its text names the path, § 8.6 and the heading. The issue-reference gate reads a fragment that starts with the section's digits as an issue number. W4's skill citations of § 8.6 take the same form | W1 (the issue-reference gate's control arm) |
| DEV-24 | 6 (W1) | **The A2 container.** The predicate selects the sub-issue container for W1: six units, across several files. W1 records its units as checklist rows with landing commits, in the release PR body and on the hub's per-card Stage-6 sub-task, and creates no per-unit sub-issue. Under P0 one spoke built all six serially on one branch, and none carries a native dependency edge | W1, for the hub's Stage 9 read |
| DEV-25 | 6 (W2) | **In-release ADR citations keep the slug token.** The W2 brief asks for the claimed number in place of the record's slug token (ADR-181's deferred-citation form). Branch-authored prose keeps the token, so contract § 8.3 carries it and the Stage-12 stamp resolves it. The number appears only where the record's identity sits: the ADR's filename, title and frontmatter, and the ADR index entry, whose heading and file link follow every other index entry (a token in a link target reads as a broken path). The ADR commit's message was amended to the token form before its first push | ADR-181; Stage 12 A.5.7e; the brief's own rule that the repository wins |
| DEV-26 | 6 (W2) | **The skill cites no ADR.** Design hunk S-d cites the new record by its token. `build-skill-packages.sh --skills-for-paths` returns no skill for the contract, the only other token carrier, so a token in the skill would make its package the one the Stage-12 stamp stales, and the stamp neither rebuilds nor reports packages. The contract citation in the same sentence leads to the record | W2 (the `--skills-for-paths` read; control: the skill's own path returns `weekly-status-rollup`) |
| DEV-27 | 6 (W2) | **AC-2 has no new suite arm.** Its limbs are instruction text an agent executes, and arming them would need a new tool or test file outside the write set. Evidence per limb: the exit-33 stop is W1's resolver self-test arm `mismatch` and suite arm `ac6_mismatch_exit_33`; "nothing outside the members" is the `organization-rollup` assertion that the members are exactly the owned portfolios' union; the anchor stop, the lowest-`project_id` rule and the one call with both flags are SKILL.md steps 1 and 4, graded at the Stage-8 read this plan's AC-2 row names | this plan's AC-2 Verification row; W2 |
| DEV-28 | 6 (W2) | **The organization-level report line.** It prints at every organization count, with a bare `organization_id` below two because no lifecycle state is read. Its `owner key unreadable` list carries portfolio ids and project ids alike, each with its reason, since an unreadable owned-portfolio key and an unreadable project key both keep a project out of the served organization | Collective Review § 4 (#9295 AC-4, AC-5); contract § 8.5 |
| DEV-29 | 6 (W2) | **The no-Portfolio-record refusal has two causes.** A projects root that holds Organization records but no active Portfolio record is told to create the Portfolio records, keyed by `owner_org_id`. A root holding neither, which includes a narrowed root, is told that an organization-level run composes at the projects root. Each cause has its own case in `organization-rollup-guards` | Collective Review R-5 and § 4 (#9295 AC-6) |
| DEV-30 | 6 (W2) | **Skill step 1 follows R-4, not the design's two calls.** The design's "never both in one call; resolve each in its own call" is replaced by one call carrying both flags, with exit 33 a stop. Step 1 also carries R-4's composed-caller clause, and exit 30's scheduled branch never asks. Step 2 names join-key drift, which halts every run, beside member field drift | Collective Review R-4 and § 4 (AC-2's staging rule) |
| DEV-31 | 6 (W2) | **Two hook refusals on optional scratch steps.** `BLOCK-TRASH-001` refused an `rm` inside a scratch probe, and `BLOCK-DESTRUCTIVE-022` refused sourcing a hook library for an optional self-check. Each step was dropped, never retried in another form, and no allowlist was edited | W2 (the brief's hook-refusal rule) |
| DEV-32 | 6 (W2) | **A reference cascade outside the design's write set.** The named-gap row moved every later line of `core/standards/gate-efficacy-standard.md` down one, and three engineering-harness process-catalog pages cite that file by line anchor (10 citations). `build-process-catalog.py anchors resolve --write` moved each by one line; each names the same text it named before the row, and each content fingerprint is unchanged. The CI form reads moved=0 gone=0 | the rename-reference-cascade rule; the hub's direction after the citation gate failed |
| DEV-33 | 6 (W3) | **The zero- and one-organization trees are built in-test.** Design F-6 reads the single-portfolio fixture for the inert arm. W3 builds both trees from a copy of the two-organization fixture, dropping both Organization records or one of them, so the suite reads no fixture beyond the one its guard arm and CIAC-4 protect. Arm `inert_zero_organization_unchanged` covers both counts | the hub's W3 brief (item 7); CIAC-4 |
| DEV-34 | 6 (W3) | **Framework § 12 names class 1 by row, not by count.** The task-class table names the automation registry's `security-scan`, `-sentinel` and `platform-health-` rows instead of stating how many there are, so the class carries no count the registry can outgrow | the charter's parameterize-over-hardcode guardrail |
| DEV-35 | 6 (W3) | **A spoke handed no organization records its stop in the unkeyed run-log.** Collective Review keys a spoke stop to that organization's run-log; a spoke given no organization has no key, so its error record goes where a dispatcher stop goes. Arm `ac2_control_spoke_without_organization` | Collective Review § 4 (#9296 AC-4: each stop appends one record) |
| DEV-36 | 6 (W3) | **`docs/organizations.md` says a stop is recorded.** The design's paragraph for "Which organization a run serves" gains one sentence: a sweep that keeps a run-log records the stop there, so it reads as an error rather than as a run that never happened | Collective Review § 4 (#9296 AC-4), which wins over the design |
| DEV-37 | 6 (W3) | **The placement read set is written down (F-5).** c2 § 11 states that file-router's step-3 placement reads every active `PROJECT.md`'s people, ticket-key, systems and terminology sections across organizations, because a file has no organization until it is placed, and that no per-organization inbox exists to remove that read. The read is wider than identity fields, so it is a candidate privacy follow-up for the hub; W3 files nothing | design F-5; the brief's follow-up rule |
| DEV-38 | 6 (W4) | **Four blocks sit at a section's end, not at the design's anchor.** In delivery-engine, tracker-manager, health-check and project-initiator the design's anchor falls inside a list or between a heading and its body, so the block goes at the end of that section: after Mode D's Output paragraph, at the end of § Lifecycle-State Field Write, at the end of § Inputs and at the end of § Operating Principles. delivery-engine's Mode D bullet and tracker-manager's Owner resolution paragraph each gain one sentence pointing to the block | the charter's surgical-edits guardrail; the design's own placement intent (before the first shared-record read) |
| DEV-39 | 6 (W4) | **The shared block follows § 8.6's table where the design's draft was shorter.** Step 1 passes `--org` and `--project` in one call when both apply, so a skill that writes into a project has the two judged together; step 2 is the cannot-run rule (count § 8.1's candidates; stop at two or more and hand over the resolver command); step 3 reads `inert` as one organization, because zero organizations exits 10; step 5 lists all five owner-key dispositions other than `ok` as unreadable, where the draft said "no owner key"; and the zero-or-one sentence closes the block | contract § 8.6 and § 8.1; Collective Review R-1 and R-4 |
| DEV-40 | 6 (W4) | **health-check reports in its run header.** The skill has no `Portfolio:` header line, so its `Organization:` line goes in the run header (§ The run header) and never in the five output sections or a file under `08-Generated/_health-check/` | the skill's own output contract |
| DEV-41 | 6 (W4) | **The daily-status keyed-run-log table has one row the design did not list.** An absent keyed file with a stale latest record in the unkeyed run-log renders MISSED, because the digest's state 4 renders MISSED whenever no run is newer than the cadence window | `operations/skills/daily-status/references/ambient-sweep-digest.md` § 3, state 4 |
| DEV-42 | 6 (W4) | **Inventory § 10 is written from the landed waves.** weekly-status-rollup is an in-scope row (HD-9294-F4); the organization-level roll-up and the scheduled fan-out name the owners W2 and W3 landed; health-check's two references sit in its row rather than among the near-misses; the two organization tools cite the lifecycle matrix rows CW-7 and CW-8; and `deploy.sh`'s near-misses are described without line numbers, which move | design D-9 and F-4; the charter's parameterize-over-hardcode guardrail |
| DEV-43 | 6 (W4) | **`check-selftest-coverage.py` needs a mode.** The brief's bare invocation exits 2 with a usage message, so W4 ran `--reconcile` and `--self-test`, the two modes W3 recorded | the tool's own argument parser |
| DEV-44 | 6 (Stage 7 fix cycle 1, Tier 1) | **Three Stage 7 pass-1 findings, taken in one Tier 1 fix cycle.** F-02 (Major): no arm held the `active` qualifier on `portfolios` and `unowned`, so mutant X14 (drop `st == "active"` where both are built) survived. `ac7_inactive_portfolio_excluded` and its control `ac7_inactive_portfolio_control` join the resolver suite (59 to 61 arms); X14 turns the arm RED while the control and an unrelated arm stay GREEN, and the restore is byte for byte. The arm uses `archived` only, because a Portfolio record is `active` or `archived` and any other state exits 2 (V-PORT-04) before the lists are built. Production code and fixtures are unchanged (CIAC-4). F-05 (Informational): #9295 AC-1's Verification Plan row names what its arm asserts, and `check-ac-binding.py --fetch` reads it BOUND, with every other binding unchanged. F-08 (Cosmetic): the resolver's smoke step comment names `core/deploy/tools/resolve-run-organization.py`. The W1 and W2 evidence below keeps "59 of 59", read on those heads. Process-catalog anchors: moved=0, so no page was rewritten. Commits follow Phase E's `fix(dt):` convention with the `[ADJUST]` tag | the hub's Stage 7 pass-1 routing on #9457; `release/references/pipeline/stage-06-engineering.md` § 5 Phase E |
| DEV-45 | 7 (merge of `origin/main` after #9259 landed) | **`main` took ADR-246 first, so this release's ADR is now ADR-247.** The in-repo-home-is-guarded release (#9259) merged with `core/ADRs/ADR-246-commit-time-home-guard-runs-under-hook-bypass.md`, the outcome R11 named. The hub merged `origin/main` (one conflict, in `gate-efficacy-standard.md`, where both releases appended a register row; both kept), re-resolved ten process-catalog citations that moved one line, and re-claimed the next free number: `renumber-adr.py --detect` read DUPLICATE, next-free 247. `renumber-adr.py --renumber 246 247 --apply` renamed the file, its title and heading, the index entry and the § Renumber log, and wrote the Status provenance note. The plan was excluded from the tool's sweep because its ADR-246 tokens are mixed: the paths, the wave table and R15 cite this record and were edited by hand to 247, while R11 and the Stage 4 contention note cite #9259's record, and DEV-3 and W2's evidence are dated records of what was true then, so all four keep 246. In-release citations elsewhere use the slug token, which Stage 12 A.5.7 still binds after a fresh `--detect` | R11's mitigation; ADR-181; `release/tools/renumber-adr.py` |
| DEV-46 | 6 (Stage 8 fix cycle 2, Tier 1) | **Two Stage 8 Pass 1 items, taken in one Tier 1 fix cycle.** QF-01 (Major, the remainder of #9294 AC-1): inventory § 10's own search printed 375 files and 25 hits on `374d7e08`, against the stated 373 / 24. The merge of `origin/main` that DEV-45 records added `core/deploy/lib-leak-risk-modes.sh`, a hit, and `core/hooks/git-pre-commit-homes.sh`, in the population and not a hit. The new hit matches "people roster" in its header's list of leak-risk files. The file resolves the roster's path only to read and set the file's mode, and never reads its contents, so it is a near-miss of the same class as `lib-instance-path.sh`. § 10 gains that near-miss bullet and states 375 / 25 and "all 25". The 25 hits map 17 to table rows and 8 to near-miss bullets, with ppm-agent a hit and the skill registry not. This file's Implementation row for #9294 states the new counts; the Stage 6 evidence line that reads 373 / 24 stays, as read on its own head. F-QA-02 (Informational, folded in because this cycle edits the plan): the Verification Plan row for #9293 AC-5 called the polluted-key variant "the review's P-A3", merging two arms DEV-19 keeps apart. Its method cell now names `parity_one_active_own_key` (the review's P-A3) and `parity_one_active_polluted_key`, beside `parity_one_active_keyless`. Its expected-result cell is unchanged. That cell's "both give `org-a`" fits the keyless and own-key arms, not the polluted-key arm, where the resolver exits 12 `polluted` and the composer holds `proj-a` out. `check-ac-binding.py --fetch` reads the same output before and after, every card BOUND. Process-catalog anchors read moved=0, so no page was rewritten, and no skill package is staled. Commits follow Stage 8's `fix(qa):` convention with the `[ADJUST]` tag | the hub's fix-cycle 2 brief to the Engineering spoke, which folds F-QA-02 into the cycle; the Stage 8 reports on #9462 (QF-01) and #9461 (F-QA-02); this cycle's record on #9457; `release/references/pipeline/stage-08-qa-testing.md` (Tier 1 via `fix(qa):`); `release/references/pipeline/stage-06-engineering.md` § 5 |
| DEV-47 | 8 (hub, after fix cycle 2) | **The #9293 AC-5 expected-result cell states both parity outcomes.** DEV-46 left that cell saying both runs give `org-a`, which holds for `parity_one_active_keyless` and `parity_one_active_own_key` but not for `parity_one_active_polluted_key`, where the resolver exits 12 `polluted` and the composer holds `proj-a` out. The hub restated the cell per arm, so the method and expected cells agree; the arms themselves are unchanged. `check-ac-binding.py --fetch` reads the same output before and after | the fix-cycle 2 Engineering spoke's unresolved item; the resolver suite's three AC-5 arms; `core/disciplines/reconcile-dont-annotate.md` |
| DEV-48 | 8 (hub, fix cycle 3 after the Stage 8 Pass 2 QA return, Tier 1) | **Inventory § 10's scheduled fan-out row names weekly-status-rollup § Generation Schedule as an entry point.** Stage 8 Pass 2 graded INT-14 PARTIAL (QF-02, Minor): the row named framework § 12, c2 § 11 and c3 § 12, but not the third entry point INT-14 lists. The hub added it as an [ADJUST] and labelled the three as entry points, as INT-14 words them. The inventory is outside § 10's own search, so the stated counts stay 375 / 25. A Dev Testing full re-review and Stage 8 Pass 3 verify it | the operator's Stage 9 decision D-S9GO (#9465): fix now, with QA iteration 3 authorized past Stage 8 Phase D's escalation point |
| DEV-49 | 9 (operator decision D-S9VER) | **The bump class is minor.** The plan had recorded major (HD-R16; `RELEASE_PROTOCOL.md` line 245) and named minor as the operator's override at this gate (the v6.00 precedent); the operator took it. Next-free minor on `15d2dcc79` is `v6.06`. The eight skills' `version:` stamps move from `v7.00` to `v6.06`, and their packages are rebuilt, before the Stage 7 re-review, so the reviewers verify the stamps that ship; AI-004 re-stamps them at Stage 12 if the claim binds another number. #9480 and #9260 are minor too, so R10 now reads CONTENTION-BOTH. ADR-247's Consequences sentence names the class the rule gives a new skill output, which stays true, so it is not edited | the operator's Stage 9 decision D-S9VER (#9465 comment 7440853830) |
| DEV-50 | 7 (hub, fix cycle after Stage 7 Pass 4) | **Branch freshness, and the version record DEV-49 left stale.** Pass 4 F-09 (Blocker, S7-I04): `main` moved 3 commits after Pass 3, carrying the v6.05 Stage 12 bookkeeping. The hub merged `origin/main`, which brings `RELEASE_LOG.md` and the v6.05 plan rename and touches none of this release's files. Pass 4 F-10 (Minor): DEV-49's sweep searched `v7.00`, `major`, `bump class` and `R16`, and missed five current-state forms: `Δversion/7.0.0` with its serialization count, "all three intend `v6.05`", "would compute `v6.05` today", the siblings' contention row and `plans/v7/`. The hub reconciled them to minor and `v6.06` (a probe over those forms read 6 before and 2 after; both survivors are history sentences, each followed by the current state). The milestone's Tier-S row, the Stage 12 and Stage 13 sub-task bodies and the action ledger were updated to match. The eight skill stamps in DEV-49 were moved by the hub as a mechanical frontmatter edit, which Pass 4 verified (stamps, packages, checksums), not in the pmo-skill-editor session AI-004 named | Stage 7 Pass 4 (#9458 comment 7441488686); the operator's Stage 9 decisions D-S9GO and D-S9VER (#9465) |
| DEV-51 | 12 (A.5.7e) | **The Stage 12 stamp.** `renumber-adr.py --stamp --apply` resolved 3 tokens across 3 in-scope files: this release's token in contract § 8.3 as ADR-247, which binds (anchor 246); its descriptive mention in DEV-25; and a token a landed sibling release had left unstamped on `main` in the in-repo-home row of `core/standards/gate-efficacy-standard.md`, which the tool resolved as ADR-246, the record that slug names. The DEV-25 sentence was reworded so it describes the token rather than carrying it, because a stamp turned it into "in place of `ADR-247`". `--stamp --check` reads 0 residual tokens over 42 in-scope files. The sibling's two unstamped tokens in `core/hooks/`, outside this release's files, go to the Stage 13 follow-up search | Stage 12 A.5.7e; ADR-181; the operator's Stage 12 Execute decision (D-S12EX) |

## Verification Evidence

### Commit 0

- **Version half:** PROCEED at composition: `v7.00` is free on the tag arm and equals the recomputed next-free (§ Commit-0 Version Re-Verify Record). The Commit-0 spoke re-runs steps 1–3 and records its verdict in the Engineering Commit 0 message.
- **Manifest half:** `claim-version.sh --verify-stamp readers-select-by-organization` runs after this file is placed and before its commit; its verdict line is recorded in the Engineering Commit 0 message.
- **ADR number:** `release/tools/renumber-adr.py --detect` at composition: anchor 245, next-free **246**, one branch-only claim of 246 that detection does not bind: #9259's ADR file at `2d1d2c723` (R11). Commit 0 re-runs it.
- **Baseline:** `e31cdd9ea..origin/main` is empty at composition; the branch is at `e31cdd9ea`.

### W1 — the per-run resolver

Read on the W1 head; the commit that adds this subsection changes only this file. The 59-row arm and mutant table is on the hub's Stage-6 sub-task for the card.

- **Phase A1:** `claim-version.sh --verify-stamp` OK (a plan-only manifest); `verify-release-plan.sh --ciac-lint` reads 10 declared, 3 clean, 7 declared-deferral, 0 flagged.
- **Resolver `--self-test`:** 18 arms OK.
- **Suite** (`core/deploy/tools/tests/test_resolve_run_organization.py`): 59 of 59 arms pass.
- **Armed red, then reverted:** each of the 59 arms fails under its planted mutant while an unrelated arm passes. After each mutant the bytes are restored, porcelain is empty, and the working tree equals `HEAD^{tree}`.
- **Composer `--self-test`:** rc 0, with `organization-byte-identity` and `single-portfolio-unchanged` on the OK line (CIAC-3).
- **`check-selftest-coverage.py --reconcile`:** CLEAN; every tool is documented.
- **CIAC-4:** 0 fixture paths changed; the control over `core/deploy/tools/` reads 4.
- **AC-4 limb 1:** the grep reads 1 (baseline 0). Limb 2 is reader-graded.
- **Package rule:** `build-skill-packages.sh --skills-for-paths` returns no skill for W1's ten paths; the control path returns one.
- **Baseline at W1 close:** `e31cdd9ea..origin/main` is still empty, so no milestone-459 text in a shared file is on `main`, and the composer extraction is carried as written.

### W2 — the organization-level roll-up

Read on the W2 head; the commit that adds this subsection changes only this file. The six-row arm and mutant table is on the hub's Stage-6 sub-task for the card.

- **Composer `--self-test`:** rc 0. The OK line names the two new arms, `organization-rollup` and `organization-rollup-guards`, beside `organization-byte-identity` and `single-portfolio-unchanged`. No fixture and no pinned digest changed (CIAC-3 count 7; CIAC-4 count 0).
- **Armed red, then reverted:** six composer mutants, three for AC-1 and one each for AC-4, AC-5 and AC-6. Each turns its arm RED. After each, the composer's bytes are restored, porcelain is empty, and its blob equals the committed one. AC-2 has no arm (DEV-27). AC-7's arm is W3's (DEV-5).
- **W1's text, unchanged:** the resolver `--self-test` reads 18 arms OK, and its suite 59 of 59. `organization_stop`, `discover_shared_records`, the binding-API comment and the § 8.6 heading read the same at W1's head and at W2's (INT-4, INT-5, INT-8).
- **INT-3:** `grep -c -F "resolve-run-organization" core/deploy/tools/compose-portfolio.py` reads 0. The control, the same count over `core/deploy/tools/README.md`, reads 1.
- **`check-selftest-coverage.py`:** `--self-test` 63 of 63; `--reconcile` CLEAN.
- **ADR:** `release/tools/renumber-adr.py --detect` reads `CLAIM ADR-246 core/ADRs/ADR-246-organization-level-rollup.md BINDS BRANCH-CLAIM`, anchor 245. `check-adr-numbers` PASS; the ADR durability lint scans one file with 0 findings. The stamp check leaves one token, in contract § 8.3, for Stage 12 to resolve, and no token sits in a link.
- **Package rule:** `build-skill-packages.sh --skills-for-paths` over W2's paths returns `weekly-status-rollup` alone. Its package is rebuilt in the skill commit; the packaged `SKILL.md` equals the source, and the sidecar equals the content-manifest hash. No packaged file carries an ADR token, so the Stage-12 stamp leaves no package stale.
- **Process catalog:** `build-process-catalog.py anchors resolve --check` reads moved=0 gone=0 after DEV-32.
- **The counts W3 and W4 carry:** in the skill, the resolver filename, the locator sentence ("`PMO_SRC_ROOT`, else the checkout it sits in, else `<workspace-root>/pmo-platform`"), "Exit 33 is a stop." and the scheduled-inclusion statement each read 1.
- **Baseline at W2 close:** `e31cdd9ea..origin/main` is still empty, over the whole tree and over the File Change Matrix paths, so no merge of `main` was needed.

### W3 — per-organization fan-out

Read on `149a942cb`, the W3 head before this file's commit, which changes only this file. The 23-row arm and mutant table is on the hub's Stage-6 sub-task for the card.

- **Fan-out suite** (`core/deploy/tools/tests/test_organization_fan_out.py`): 14 arms, 21 of 21 mutants RED, exit 0. The smoke workflow runs it after W1's resolver step.
- **Armed red, then reverted, from outside the suite:**
  - **In-suite mutants.** Each of the suite's 20 distinct mutants was forced onto the GREEN path in the test source. Every owning arm turned RED, and an unrelated control arm passed.
  - **Real-artifact mutants (three).** Each turned its arm RED: the framework § 12 exit-30 row altered to `stop` (`ac7_dispatcher_table_parity`), the resolver's served `portfolios` list cut by one (`ciac7_resolver_portfolios_equal_composer`), and a fixture file moved out for the run (`fixture_untouched`).
  - **Restore.** After each of the 23 mutants, the file's blob equals `HEAD`'s, porcelain is empty, and a temp-index `write-tree` equals `HEAD^{tree}`.
- **#9295 AC-7:** discharged.
  - § Generation Schedule takes each organization's portfolios, and so its two-or-more count, from `portfolios` in its own resolver answer.
  - `ciac7_resolver_portfolios_equal_composer` compares the resolver's `portfolios` with the `portfolios:` segment of the composer's `--organization` report line on a T3-shaped tree, and PASSes.
  - Its portfolio-drop mutant goes RED, in the suite and in the real resolver.
- **W1's and W2's text, unchanged:**
  - The resolver `--self-test` reads OK, and its suite 59 of 59.
  - The composer `--self-test` reads rc 0, with `organization-byte-identity` and `single-portfolio-unchanged` on the OK line.
  - CIAC-4 reads 0, and the control over `core/deploy/tools/` reads 5.
- **Scope:**
  - #9296 AC-1 limb 1 reads 0 (control over `core/` 19).
  - AC-8 limb 1 reads 0 (control over `core/standards/` 5).
  - The scheduler-adapter standard and the binding resolver are unchanged.
- **INT-9:** in the skill, the scheduled organization-level statement reads 1, and so do the resolver filename, the locator sentence and "Exit 33 is a stop.".
- **Tier-A rows:** framework § 12 reads +54 / −4 over the release range, and inventory § 9 reads +14 / −0.
- **Package rule:** `build-skill-packages.sh --skills-for-paths` over W3's changed paths returns `weekly-status-rollup` alone, the skill this plan expects. Its package is rebuilt in the skill commit, and Check 7 reads all 55 rostered packages content-fresh.
- **Process catalog:** `anchors resolve --check` reads 486 current, moved 0, gone 0, with nothing rewritten; `build --check` passes.
- **`check-selftest-coverage.py`:** `--reconcile` CLEAN; `--self-test` 63 of 63.
- **`verify-release-plan.sh --format=md`:** exit 3. Its two FAILs are #9294 AC-3 and AC-4, rows for W4, whose wave has not run. Every #9296 row is declared-deferred, or reader-graded with limb 1 PASS.
- **`deploy.sh --check`:** exit 1 with two FAIL lines, `release-body-drift` (published Release bodies) and `count-structure` (six sites, none a W3 path). No check line names a W3 file.
- **Baseline at W3 close:** `e31cdd9ea..origin/main` holds 7 commits over 7 files, and none of those files is a path this release changes, so no merge of `main` was needed.

### W4 — the readers select by organization

Read on `422608ca7`, the W4 head before this file's commit, which changes only this file. The check-and-mutant table is on the hub's Stage-6 sub-task for the card.

- **Phase A1, re-run on this file's final text:** `claim-version.sh --verify-stamp` OK (a plan-only manifest); `verify-release-plan.sh --ciac-lint` reads 10 declared, 3 clean, 7 declared-deferral, 0 flagged.
- **Eight skill sessions:** one `pmo-skill-editor` Targeted edit per skill, each with its registry impact read, a coherence pass and the GR and XC regression checks, committed with its audit-trail trailer and its package. The eight skills are ppm-agent, delivery-engine, comms-writer, tracker-manager, project-initiator, health-check, daily-status and weekly-status-rollup.
- **Text checks, each armed red on a planted copy:** the § 8.6 heading reads 1 (INT-1); "Exit 33 is a stop." reads once in each of the eight skills (CIAC-9); the locator sentence reads once in each of the eight skills and in framework § 12 (CIAC-10); each of the eight cites § 8.6 by heading text; the resolver filename reads once in weekly-status-rollup (AC-12); the block heading reads once, and the five non-`ok` dispositions are listed, in each of the seven; `operator-local` reads 1 in `docs/organizations.md` (AC-3) and `ADR-245` 1 in `people-coverage-graph.md` (AC-4), each with baseline 0. Each of the nine mutants turned its own check RED and no other.
- **Inventory § 10:** the stated search reads 373 files and 24 hits on this head, ppm-agent a hit and the skill registry not; it reproduces the design's 372 / 23 at `e31cdd9ea`, the difference being the resolver W1 added. The declared-row probe reads 0 for change-management (15 files) and pmo-technical-analyst (4 files), with the ppm-agent control at 1.
- **Scope:** `operations/skills` changes are exactly the nine files the design names (seven skills, weekly-status-rollup and the daily-status digest). No fixture path changed (control: 378 tracked fixture paths). No line W4 added carries a stamp token.
- **Suites:** the resolver `--self-test` OK and its suite 59 of 59; the composer `--self-test` rc 0 with `organization-byte-identity` and `single-portfolio-unchanged` on the OK line; the fan-out suite 14 arms, 21 of 21 mutants RED.
- **Ownership collision:** COLLISIONS 0, RENDERINGS_EXEMPT 5, unchanged by § 10's six-column table.
- **Package rule:** each skill's package was rebuilt in its own commit; the roster template's `--skills-for-paths` returned comms-writer and ppm-agent, both rebuilt again; the inventory, `people-coverage-graph.md` and `docs/organizations.md` returned no skill. The design's bare all-skills `build-skill-packages.sh` was not run; Check 7's freshness read stands in for it.
- **Process catalog:** `anchors resolve --check` reads 486 current, moved 0, gone 0, nothing rewritten.
- **`check-selftest-coverage.py`:** `--reconcile` CLEAN; `--self-test` 63 of 63 (DEV-43).
- **`verify-release-plan.sh --format=md`, re-run on this file's final text:** exit 0, 12 PASS / 0 FAIL. #9294 AC-3, AC-4 and AC-12 pass limb 1; their reader-graded limbs and the declared-deferred rows are Stage 8's.
- **`deploy.sh --check`** (run on `422608ca7`, before this file's edits): exit 1 with two FAIL lines, `release-body-drift` (published Release bodies) and `count-structure` (six sites, none a W4 path), the two W3 recorded. Check 6 reads the eight skills OK, Check 7 all 55 rostered packages content-fresh, and Check 14 no broken cross-reference in scope. The DRIFT lines for the eight skills and the roster template name the installed and user-local copies, which `deploy.sh --deploy` syncs after merge; no FAIL or WARN line names a W4 file.
- **Baseline at W4 close:** `e31cdd9ea..origin/main` holds 7 commits over 7 files, and none of those files is a path this release changes (R3), so no merge of `main` was needed.

## Change Description

Authored by the final Engineering wave per `RELEASE_PROTOCOL.md` § Change Description Protocol, for the whole release: Commit 0, W1, W2, W3 and W4. Distinct from the user-facing release note authored at Stage 13 Close.

### Outcome

With two or more organizations, every platform surface that reads shared records now serves one organization per run and reads only that organization's records. A read-only resolver answers which organization a run serves, by the order ADR-245 sets, and the composer and the resolver read records through the same functions, so they cannot disagree. Seven skills call it once per run, act on its exit code, leave out any record whose owner key is not readable as one of the served organization's, and name the organization in the run summary, never in what a stakeholder receives; weekly-status-rollup takes the served organization from the composer in a portfolio-level run and from the resolver in an organization-level run. The composer adds an organization-level roll-up across every portfolio one organization owns. Scheduled tasks that read organization data fan out to one run per active organization, each keeping its own run-log, and daily-status reads those per-organization run-logs. The operational-artifact inventory lists every shared-record read site, with the search that finds them. With zero or one organization, every surface runs exactly as before.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #9293 | The per-run resolver `core/deploy/tools/resolve-run-organization.py` (ten-field answer; exits 0, 10–15, 30–33), contract § 8.6 "The per-run rule for surfaces other than the composer", its citations and registration sites, and the composer's named helpers plus one anchor-rung binding function, with no composer behaviour change; 18 self-test arms and a 59-arm suite | DONE |
| #9295 | The composer's organization-level roll-up (`--organization`), contract §§ 4, 5, 8.3 and 8.5 and the § 7.6 diagram, weekly-status-rollup's § Organization-Level Roll-Up, the organization-level roll-up decision record, and one named-gap row in the gate-coverage register; two new composer self-test arms, single-portfolio output byte-identical | DONE |
| #9296 | Per-organization fan-out: `core/standards/agent-handoff-framework.md` § 12 classifies every scheduled task, c2 § 11 and c3 § 12 key their run-logs (and c3 its snapshot) per organization, inventory § 9 lists the tasks, and a 14-arm fan-out suite whose 21 mutants each go RED | DONE |
| #9294 | Inventory § 10, the shared-record read sites (375 files searched, 25 hits, both arms); the "Which organization this run serves" block in ppm-agent, delivery-engine, comms-writer, tracker-manager, project-initiator, health-check and daily-status; weekly-status-rollup's Person reads; daily-status Inputs 7 and 8 with the digest's keyed-run-log rule; the roster template's reading contract; `people-coverage-graph.md` § 2.2; `docs/organizations.md`; eight packages rebuilt | DONE |

### Key decisions

- **D-CR:** Collective Review approved all four cards; each card's design of record is its Stage-5 design as amended by that record.
- **D-7:** the roll-up is re-scoped to an organization-level output beside the per-portfolio roll-ups, never replacing them.
- **HD-9294-F1 and HD-9294-F4:** `core/standards/template-storage.md` and its four package rebuilds leave the write set; weekly-status-rollup joins #9294 as the eighth skill for its Person reads.
- **HD-9296-F1:** the daily-status reader moves from #9296 to #9294 W4.
- **HD-9295-Sched:** #9296 consumes #9295's scheduled answer unchanged.
- **R-1 to R-5:** the locator and the cannot-run rule; one closed organization reads as a union of portfolio runs; § 7.2 stays unscoped by organization (residual R20); a disagreement between a named organization and the project's fails closed with exit 33; the no-Portfolio-record refusal is kept and worded by cause.
- **HD-R16 and D-Version:** bump class major, provisional `v7.00`, binding at the Stage-12 claim; the operator took the minor override at Stage 9 (DEV-49), provisional `v6.06`.

### Reversibility

**MODERATE — HIGH confidence.** Revert the release PR's merge commit: the resolver, its suite and the fan-out suite are new files; the contract, framework, c2, c3, inventory and docs sections are additive; the eight skills' text and packages return with the revert and the packages regenerate from the reverted source; the organization-level roll-up decision record is superseded, never deleted; a claimed version tag is retained and recorded. W1's answer shape becomes harder to change once eight skills bind it (R19).

### Downstream impact

- **Enables:** context-surfaces-scope-by-organization and organizations-close-cleanly, through #9293's outbound edges.
- **Affected surfaces:** `core/standards/portfolio-writeback-contract.md` §§ 4, 5, 7.6, 8.3, 8.5 and 8.6; `core/deploy/tools/compose-portfolio.py`; the resolver and the two suites; `core/standards/agent-handoff-framework.md` § 12; `core/standards/c2-intake-sweep-path-a.md` § 11; `core/standards/c3-external-sync-path-b.md` § 12; `core/specs/operational-artifact-inventory.md` §§ 9 and 10; `docs/organizations.md`; `docs/module-apis.md`; `core/README.md`; `core/disciplines/people-coverage-graph.md`; `operations/templates/people-roster-template.yaml`; the eight skills and their packages.
- **Stage 7:** the resolver, composer and fan-out suites on the final head; the inventory search re-run against § 10's counts.
- **Stage 8:** #9294 AC-2 and AC-5 to AC-11 are read per surface (R13: instruction text, no runtime guard); the reader-graded limbs of #9293 AC-4, #9294 AC-3, AC-4 and AC-12, and #9296 AC-1 and AC-8.
- **Stage 9:** the bump class and its minor override; R20's cross-organization path; new Person records landing unkeyed at two or more organizations (HD-9294-F7).
- **Stage 12:** the version binds at the atomic claim. The eight skills' frontmatter reads `version: v6.06`, the provisional number (DEV-49): if the claim binds another number, those eight stamps and their packages are corrected before merge. The organization-level roll-up decision record's number is re-checked by `renumber-adr.py --detect`, and the one ADR token in contract § 8.3 resolves at the stamp.
- **Carried:** the placement read set as a privacy follow-up candidate (DEV-37); the gate-efficacy inconsistency (HD-Drift); the A6.5 playbook gap (HD-A65-Followup); V-PRJ-12 against § 7.2 (HD-A65-VPRJ).

### Cross-references

- Release plan: this file, top section
- Milestone: `readers-select-by-organization`
- User-facing release notes: the version-keyed note under `release/releases/notes/`, authored at Stage 13 Close per `release/references/standards/release-notes-standard.md`
