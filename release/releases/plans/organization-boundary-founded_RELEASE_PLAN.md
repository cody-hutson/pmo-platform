---
title: Release Plan — organization-boundary-founded (the owning organization becomes the partition for shared records)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor; the rule-computed next-free at Engineering Commit 0 is v6.01, equal to the Stage-4 provisional; the concrete number binds at the Stage-12 atomic claim)
milestone: organization-boundary-founded
release_class: cross-cutting
reversibility: MODERATE / Confidence HIGH — three cards on one branch, one pull request and one merge; every edit is additive or count-only, so a revert of the merge commit restores the tree, and the two skill packages regenerate from the reverted sources. The founding record's number frees on revert. A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `organization-boundary-founded`

**Milestone:** `organization-boundary-founded`. Three cards: **#9280** (the founding ADR, Wave 0), **#9281** (the Organization record, Wave 1) and **#9282** (the owner keys, Wave 2), the Wave-0 slice of the organization-boundary epic (#9279). The Stage-4 planning sub-task **#9307** carries the approved plan (comment 7264006982) and three Decision Recorded comments (7263663981, 7264210160 and 7265476727). The Stage-5 designs are on **#9308** (7264711861), **#9309** (7264734420) and **#9310** (7264766621); the reconciliation addendum (7266046807, 7266048049 and 7266049301, parts 1–3), its erratum (7266075073) and the addendum decision record (7266168016) are on #9308.

**Version identity:** **versioned** — bump-class **`minor`**. The concrete number binds only at the Stage-12 atomic claim (ADR-092): the branch and this file stay slug-primary while in flight, and the Header `**Version**` cell carries the double-brace release-version placeholder, which this file reproduces in that cell only. The rule-computed next-free at Engineering Commit 0 is **`v6.01`**, equal to the Stage-4 provisional.

**Topology:** D-C **SINGLE** — one release branch, `release/organization-boundary-founded`, cut from `origin/main` at `37d717f5`; one pull request opened in **draft**; one merge into `main`.

**Concurrency posture:** **P0 fully serial**: Commit 0, then W0 (#9280) → W1 (#9281) → W2 (#9282), one Stage-6 Engineering spoke per wave, each starting from the previous wave's pushed head. Force-push, `--force-with-lease` included, is not used on the shared branch.

**Release class:** `cross-cutting`; Stage 9 review depth **Deep**.

> **Provenance and precedence.** This file transcribes the Stage-4 Release Planning output on #9307 and is amended, in order, by: the readiness Decision Recorded (7263663981); the plan-gate Decision Recorded (7264210160), which carries the second Override; the three Stage-5 designs; the Collective Review Decision Recorded (7265476727); the reconciliation addendum and its erratum; and the addendum decision record (7266168016). Where they differ, the later source wins. Stage 6 builds each card from its design **as amended by the addendum**, and the addendum's § 6 build list is each wave's change list.

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — the durable determination (D-Version, a recorded determination at the Stage-4 gate): schema, protocol and reference additions, with no new skill and no new governance file, per the Bump-Class Selection Guide. The rule-computed next-free re-verified at Engineering Commit 0 is `v6.01` (§ Commit-0 Version Re-Verify Record); the Stage-12 atomic claim decides it. |
| **Date Created** | 2026-11-29 (Sunday) — the Stage-4 plan; Engineering Commit 0 on 2026-11-30 (Monday, UTC) |
| **Release Manager** | Agent-assisted (release-hub; one Stage-6 Engineering spoke per wave) |
| **Status** | Executing — Stage 6 Engineering complete: W0 (#9280), W1 (#9281) and W2 (#9282) landed, and the Change Description is authored; Stage 7 Dev Testing next |
| **Branch** | `release/organization-boundary-founded` |
| **PR** | #9331, opened in **draft** at Stage 6 after the Commit-0 push |
| **Milestone** | `organization-boundary-founded` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-11-29, domain: data }`

**Date variable.** `${AUDIT_DATE_UTC}` = **`2026-11-30`**, resolved once at Engineering Commit 0 with `date -u +%Y-%m-%d`, per the date-variable convention ("resolves at Stage 6 first commit … Engineering propagates the resolved value consistently across all artifacts in the release"). W1 writes it in the four places its design names (the entity model's amendment note and establishing-issue header clause, the artifact inventory's roster-history clause, the rollup sidecar's `updated:`); W2 writes it in the three entity-template sidecars' `updated:`. W2's design text reads "resolves at the Stage 6 W2 commit"; the convention's first-commit rule binds, so both waves use this one value.

## Commit-0 Version Re-Verify Record

### Version half (steps 1–3, pre-write)

1. `git fetch --tags origin` and `git fetch origin main` at Commit 0: `origin/main` = `37d717f5`; the highest version tag is `v6.00`; no `v6.01` tag exists on the remote (`git ls-remote --tags origin 'v6.01*'` returned nothing).
2. Recomputed next-free for bump-class `minor` through the version-claim adapter (`release/tools/claim-version.sh --sha 37d717f5… --bump minor --dry-run`): **`v6.01`**.
3. `v6.01` is not in the claimed set and equals the recomputed next-free: **PROCEED**. The tag arm binds. Corroborating arm, read at the remote tip: the release ledger at `origin/main` carries no `v6.01` row (control, the same read for `v6.00`: 9 rows). Four in-flight siblings compute the same slot (§ In-Flight Release Roster); the atomic claim arbitrates (risk R4).

### Manifest half (step 3b, post-write and pre-commit)

`release/tools/claim-version.sh --verify-stamp organization-boundary-founded` — run after this file was written and before its commit; its result is recorded in the Engineering Commit 0 message and in § Verification Evidence.

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | under § Header |
| 2 | File Change Matrix (machine-readable) | § File Change Matrix (the Stage-5 refined matrices, transcribed once) |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria (CIAC-1 to CIAC-4, verbatim) |
| 4 | Verification Plan | § Verification Plan |
| 5 | the release-version stamp manifest | § Header, the **Version** cell |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class declaration | § Release Class declaration |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | Stage 4 `37d717f5`; branch cut at `37d717f5` (`37d717f5..origin/main` is empty at Commit 0) |

## Summary (30 seconds)

- **Three cards, one branch, one PR, serial.** #9280 writes the founding decision record (the owning organization is the partition for shared records and session context), its reciprocal supersession edge on ADR-058, one Related-ADRs line on ADR-179, the concept page `docs/organizations.md` and its two index entries. #9281 adds the Organization record to the entity model and schema, with the 19 → 20 roster cascade and the § 4 anchor repair. #9282 adds the owner key `owner_org_id` to Person, System, Vendor, Portfolio, the Project fallback and the non-entity shared pages, with the crossing rule and the neutral rules.
- **The founding record** cites as `{{ADR:organization-boundary}}` in branch prose until the Stage-12 stamp (ADR-181). Its number is claimed at authoring from `renumber-adr.py --next-free`; three in-flight siblings hold branch claims on the same slot, and the renumbering tool reconciles at merge.
- **Size:** 28 raw / 36 effective points, over the band and kept as one milestone by the operator's two Overrides (§ Operator Decisions). #9281 is XL by search (22 hand-edited files after Stage 5).
- **Version:** bump-class minor, provisional `v6.01`, binding at the Stage-12 claim.
- **Ratification dependencies:** the founding record ratifies at this release's Stage 13 close only if ADR-243 and ADR-172 already read Accepted; otherwise it stays Proposed and the hold is recorded.

## Phase A0 — Triage→Design Re-Review

Transcribed from #9307 (re-review date 2026-11-29, Sunday; baseline `37d717f5`). The G-PL5 cache read **missed** on L1+L2 (cards #9281 and #9282 moved after the readiness relay), so PT-1..4 were re-derived in full: no C3 on any card, so no Tier 0. Twelve readiness C2 deltas and four planning deltas were applied to the cards as Tier 1 [ADJUST] card adjustments at the plan gate (C2-1 to C2-12, N-A to N-D); #9280's Decision items 1–14 were not touched.

A0 sub-gates: G-PL1 reference currency PASS (three mismatches routed Tier 1) · G-PL2 crisping PASS · G-PL3 placement SKIP (no release branch at Stage 4; empty window) · G-PL4 freshness admit-still-valid on all three cards. The currency-decision confidence gate read CONVERGENT (no-op on composition, with a Parallelization Map amend) and proceeded at the existing authorization.

## Dependency Graph

```
#9280 (founding ADR) ──► #9281 (Organization record) ──► #9282 (owner keys)
        └───────────────────────────────────────────────►┘
```

**In-milestone edges:**
- Native edges, read through GraphQL `blockedBy`/`blocking`: #9280 → #9281, #9280 → #9282, #9281 → #9282. Acyclic.
- No inbound edge comes from outside the milestone.

**Outbound edges:** #9281 → #9286, #9288, #9299; #9282 → #9283, #9285, #9288, #9306. All point to later milestones in the epic, or to the unbundled #9306.

**Body references:** 25 other open bodies cite one of the three cards, and all 25 belong to the epic family (downstream). Control: the epic #9279 matched.

**Soft, order-dependent coupling (no edge):** milestone `entity-key-and-referential-contract` (#5843, #5850, #5847, all open):
- #9281 AC1 reads the ADR-179 dual-key rule, which #5843 delivers.
- #9281 AC2 reads the referential-action column, which #5850 delivers.
- The second milestone to land owns three things: the roster count, the ADR-179 enumerations (D1 `TAG`, D3 dual-key) and the referential-action cells.

## Implementation Sequence

**Topology:** D-C SINGLE. One branch, `release/organization-boundary-founded`, cut from `origin/main`. One PR, whose Issue References block carries the three members' entries. **D-Concurrency Posture: P0** (fully serial). Three in-milestone edges and four shared files make any parallel engineering a merge risk on the same files.

| Wave | Card | Execution path | Notes |
|---|---|---|---|
| Commit 0 | plan file | ordinary Engineering spoke | Re-verify the version (`claim-version.sh --dry-run`, then `--verify-stamp`) |
| W0 | #9280 | ordinary Engineering spoke | Author the ADR from items 1–14 verbatim. Take its number from `renumber-adr.py --next-free` at authoring time, and never step above a visible branch claim. Cite it in branch prose as `{{ADR:<slug>}}` |
| W1 | #9281 | ordinary spoke, **plus a sanctioned `pmo-skill-editor` Mode A session for the `ppm-agent` limb** | Run the roster cascade as a search-based sweep with a `[REFCASCADE]` pre/post token, plus the anchor-cascade repair |
| W2 | #9282 | ordinary Engineering spoke | Owner keys. Its § 4 links use the post-W1 anchor |

**Amended at Stage 5 and Collective Review.**
- **Commit 0** writes this file and runs the Commit-0 version re-verify (steps 1–3b).
- **W0 (#9280)** builds Changes 1–6 of its design as amended (order 1, 2, 3, 4, 5, 6): the founding record, ADR-058's two additive lines, the concept page, `docs/README.md`, the core ADR README entry, and ADR-179's one Related-ADRs bullet (Change 6, D-CR1). Commit slices: the record; the ADR-058 and ADR-179 lines; the docs and index entries.
- **W1 (#9281)** now carries **two** sanctioned `pmo-skill-editor` Mode A sessions — `ppm-agent` and `health-check`, whose example-count sites Stage 5 classified live — then `build-skill-packages.sh ppm-agent health-check` in the same slice. The heading rename and its anchor moves land in one commit with the `[REFCASCADE]` token (pre 11 / post 0 for `4-entity-definitions-19`; pre 1 / post 0 for `30-core-v-rule-set-inherited-by-all-19`), each over the tracked tree minus `release/releases/`.
- **W2 (#9282)** starts by re-running its six Cascade-Sweep commands on the branch head, resolving its X-row ids from the post-W1 state (W1 writes X-38 only; W2 writes X-39 onward and alone takes the three X-range labels to the final maximum), and re-reading W1's landed coverage-assertion line and lifecycle block 6.20 before writing its own coverage text and lifecycle rows.
- **Phase C1 Change Description** (`RELEASE_PROTOCOL.md` § Change Description Protocol) is authored by the final Engineering wave, once every card has landed, and before the PR is marked ready at Stage 9.

### Agent-Editability Read (Stage 4)

**Derivation:** controls read at commit `37d717f5`.
- **Tier-0 floor**, `core/hooks/block-autonomy-ceiling.sh`: **2** `case "$ABS_TARGET"` blocks invoke `always_block "BLOCK-AUTONOMY-001"`.
  - Block 1 (anchored), arms verbatim:
    - `"${PRIMARY_ROOT}/CLAUDE.md"`
    - `"${PRIMARY_ROOT}/projects/CLAUDE.md"`
    - `"${PRIMARY_ROOT}/pmo-platform/CLAUDE.md"`
    - `"${PRIMARY_ROOT}/pmo-platform/"*"/CLAUDE.md"`
    - `"${PRIMARY_ROOT}/pmo-platform/OPERATIONS.md"`
    - `"${PRIMARY_ROOT}/pmo-platform/"*"/OPERATIONS.md"`
    - `"${PRIMARY_ROOT}/pmo-platform/RELEASE_PROTOCOL.md"`
    - `"${PRIMARY_ROOT}/pmo-platform/"*"/RELEASE_PROTOCOL.md"`
    - `"${PRIMARY_ROOT}/.claude/settings.json"`
    - `"${PRIMARY_ROOT}/.claude/hooks/"*`
    - `"${PRIMARY_ROOT}/.claude/rules/"*`
  - Block 2 (membership, worktree-scoped), arm verbatim: `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`.
  - No write-set path matches either block.
- **Sanctioned-session gate**, `core/hooks/block-skill-direct-edit.sh`:
  - `SKILL_SCOPE_RE` = `(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$`;
  - arming key = `^skill_discipline_migrated_v10_2:[[:space:]]*true[[:space:]]*$`;
  - exemption list resolved through `pmo_skill_editor_exemption_list_for` at the deployed workspace root: **present (1 entry)**. `ppm-agent` is not listed.

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #9280 | the 5 rows above | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #9281 | `operations/skills/ppm-agent/SKILL.md` | no | **yes**: c1 true, c2 true (`skill_discipline_migrated_v10_2: true`), c3 true (absent from a present list); decided by c3 | sanctioned-session-required | **sanctioned-session-required** | `sanctioned-session: pmo-skill-editor Mode A (Targeted edit)`, never the bypass variable |
| #9281 | `operations/skills/health-check/SKILL.md`, `.../references/structure-mode.md` (CONDITIONAL) | no | c1 true; c2 and c3 not read for this conditional row | `sanctioned-session-required` if edited (fail-safe) | (as above) | same session, if Stage 5 classifies the claim live |
| #9281 | the other 18 rows | no | no (c1 false) | unconstrained | — | ordinary Engineering spoke |
| #9281 | `packages/ppm-agent.skill`, `.sha256` | — | — | generated; class of source | — | `build-skill-packages.sh` after the sanctioned edit |
| #9282 | all 11 rows | no | no (c1 false) | unconstrained | unconstrained | ordinary Engineering spoke |

**Commit-0 re-read.** `37d717f5..origin/main` is empty at Commit 0, so the derivation above stands. Two rows changed after Stage 4: Collective Review added `core/ADRs/ADR-179-cross-boundary-key-form-for-entity-and-tracker-identifiers.md` to #9280's write set (one Related-ADRs line; matches neither the Tier-0 floor arms nor `SKILL_SCOPE_RE`, so #9280 stays **unconstrained** — the hub's editability refresh on the Stage-6 sub-task #9311), and Stage 5 classified the two `health-check` example sites live, so `operations/skills/health-check/SKILL.md` and `operations/skills/health-check/references/structure-mode.md` are **sanctioned-session-required** in W1, through the same `pmo-skill-editor` Mode A discipline as `ppm-agent`.

## Stage Applicability Matrix

| Stage | #9280 | #9281 | #9282 | Basis |
|---|---|---|---|---|
| 5 Solutioning | **APPLY** | **APPLY** | **APPLY** | Cross-cutting class carries activation bias ALL. Item 5 says "Solutioning picks one" (`TAG` vs never-polymorphic). Open design questions: S5-Q1..Q6 under Recommendations |
| 6 Engineering | APPLY | APPLY (+ sanctioned session) | APPLY | — |
| 7 Dev Testing | APPLY | APPLY | APPLY | Functional surfaces: the ADR durability lint (R6), ADR-number integrity, link and anchor checks (#9280); Check 54 parse of § 6, the Check 7 package rebuild and the anchor cascade (#9281); schema conformance and template render (#9282) |
| 8 QA | APPLY | APPLY | APPLY | Per-criterion AC verdicts |
| 9–13 | APPLY (release-scoped) | — | — | — |

No stage skips. Every card has a functional limb.

## Contention Map

**Within-release (serialized by W0 → W1 → W2):**
- `core/schemas/entity-field-schemas.md` (#9281, #9282)
- `core/disciplines/project-entity-model.md` (#9281, #9282)
- `core/schemas/entity-field-lifecycle-matrix.md` (#9281 block, #9282 rows)
- `core/schemas/project-schema.md` (#9281 L173, #9282 § 3b)

**Cross-milestone, soft file contention only** (no hard edge; probe P-C, Affected Files sections). **Bold** marks contention the standing Parallelization Map does not carry:

| File | Other milestones (open cards) |
|---|---|
| `entity-field-schemas.md` | entity-key-and-referential-contract (#5843, #5847, #5850); conformance-and-stewardship-mechanized (#5842) |
| `project-entity-model.md` | entity-key (3); cross-tier-rollup-resolves (#5853–#5857); adr-binding-holds (#4929); obligations-get-runners (#6436) |
| `frontmatter-schema.md` | entity-key (#5843); **index-and-tracker-carry-the-schema (#5845)** |
| **`entity-field-lifecycle-matrix.md`** | **entity-key (#5847); obligations-get-runners (#6436)** |
| **`entity-lifecycle-protocol-shared-portfolio.md`** | **obligations-get-runners (#6436)** |
| **`project-schema.md`** | **entity-key (#5847); conformance (#5842, #5848); bring-your-own-connect (#5866); enforcement-surfaces-act (#5904)** |
| **`per-skill-output-contracts.md`** | **adr-binding-holds (#4929)** |
| **`operational-artifact-inventory.md`** | **index-and-tracker (#5849); cross-project-rollups-have-one-home (#7508)** + org siblings |
| **`portfolio-writeback-contract.md`** | **entity-key (#5843)** + org siblings |
| **`operations/skills/ppm-agent/SKILL.md`** | **ppm-agent-findings-become-artifacts (#7541–#7543)** |
| `ADR-058` | cross-project-rollups-have-one-home (#7508) |
| **`core/ADRs/README.md`** | **one-resolver-and-release-tool-routing (#8020)** + the in-flight PRs below |
| `knowledge-architecture.md`, `docs/organizations.md` | later org-epic milestones only (blocked by this one) |

**Cross-PR, in flight** (4 open release PRs, 115 changed files read):

| PR | Intersects this release |
|---|---|
| #9260 | adds a record on ADR slot 244; `core/ADRs/README.md` |
| #9259 | adds a record on ADR slot 244; `core/ADRs/README.md`; `script-execution-allowlist.txt` (CONDITIONAL row only) |
| #9257 | adds a record on ADR slot 244; `core/ADRs/README.md` |
| #9258 | none |

`core/ADRs/README.md` is append-pattern: each release adds its own entry.

### Baseline SHA

`37d717f5` — the Stage-4 A4 audit-start commit and the branch cut point.

### In-Flight Release Roster

**Measured at:** `37d717f5` · 2026-11-29T22:48:06Z (re-measured; identical to the first read) · **Population:** n=4 siblings, each holding an open PR. The remote `release/*` heads without a PR: none.

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `one-resolver-and-release-tool-routing` | #9260 | `776d44242` | minor | token form (no number carried) | v6.01 | `core/ADRs/README.md`; ADR slot 244 |
| `in-repo-home-is-guarded` | #9259 | `d879ebfbd` | minor | v5.15 (stale) | v6.01 | `core/ADRs/README.md`; ADR slot 244; `script-execution-allowlist.txt` (CONDITIONAL) |
| `worktree-sessions-reach-in-repo-homes` | #9258 | `c34b06eab` | minor | v5.15 (stale) | v6.01 | — |
| `fs-boundary-judges-every-listed-verb-operand` | #9257 | `7b2e2e279` | minor | v5.15 (stale) | v6.01 | `core/ADRs/README.md`; ADR slot 244 |

This roster is a pinned measurement and carries no verdict. Stage 9 § A6.6 re-measures it.

## File Change Matrix

The three cards' Stage-5 refined matrices, transcribed once. #9280: 6 rows after Collective Review (D-CR1 added ADR-179). #9281: 22 hand-edited files plus two generated packages (the Stage-5 refinement; the four sites the plan held conditional resolved live). #9282: 11 files, with the lifecycle-matrix row as amended by the addendum (the `migration harness` definition, CW-7 and CW-8). Shared files appear under each card that edits them. No row is a delete or a move.

```
# ── Commit 0 ──
release/releases/plans/organization-boundary-founded_RELEASE_PLAN.md   add    # this file; renamed under plans/v6/ at the Stage-12 claim
# ── #9280 (W0) ──
core/ADRs/ADR-NNN-organization-boundary.md                       add     # the founding record; 244 claimed at authoring (renumber-adr.py --next-free); may move at the Stage-12 claim
core/ADRs/ADR-058-pmo-entity-page-ssot.md                        edit    # superseded_by in-part (Decision item 2 one-representation clause) + one Related ADRs bullet; status stays Accepted
core/ADRs/ADR-179-cross-boundary-key-form-for-entity-and-tracker-identifiers.md   edit   # one Related ADRs bullet only (D-CR1)
docs/organizations.md                                            add     # concept page: organization, portfolio, party, neutral, unassigned
docs/README.md                                                   edit    # registration row + one Reading-order clause
core/ADRs/README.md                                              edit    # Data-architecture index entry for the founding record
# ── #9281 (W1) — content ──
core/schemas/entity-field-schemas.md                             edit    # §3.20, X-38, registry, coverage, Consumer row, 12→13, cascade
core/disciplines/project-entity-model.md                         edit    # header, note, entity 20, Vendor, chains 22–24, §6/§7 rows, cascade, anchor
core/schemas/entity-field-lifecycle-matrix.md                    edit    # §6.20 Organization block (×18 heading stays with the entity-key milestone)
core/standards/entity-lifecycle-protocol-shared-portfolio.md     edit    # §3.9 table; 8→9; ranges; §4 statements; §3.1 Person create row
core/disciplines/knowledge-architecture.md                       edit    # §5.1 Organization rung + boundary note
# ── #9281 (W1) — cascade ──
core/standards/entity-lifecycle-protocol.md                      edit    # added at Stage 5 — L16, L24 range
core/ADRs/ADR-018-work-item-type-layer.md                        edit    # L22 link target only → #4-entity-definitions-20
core/ADRs/ADR-040-leadership-owner-person-ref.md                 edit    # L13 link target only → #4-entity-definitions-20
core/disciplines/README.md                                       edit    # L42 19→20
core/disciplines/cross-chain-architecture-map.md                 edit    # L25 19→20 + 21→24 chains; L60 19→20
core/schemas/per-skill-output-contracts.md                       edit    # L57, L63 counts; cause-A row + Organization
core/schemas/project-schema.md                                   edit    # L173 19-roster→20-roster
core/specs/operational-artifact-inventory.md                     edit    # roster claims → 20; L85 appended
core/standards/migration-enforcement-protocol.md                 edit    # L224
core/standards/portfolio-writeback-contract.md                   edit    # L16 (two occurrences)
operations/skills/ppm-agent/SKILL.md                             edit    # L606 — sanctioned pmo-skill-editor Mode A
operations/templates/project-rollup-template.md                  edit    # L4, L28
operations/templates/project-rollup-template.md.provenance.yml   edit    # updated: ${AUDIT_DATE_UTC}
.github/workflows/install-tests.yml                              edit    # L798 — classified live at Stage 5: drop the count
core/config/allowlists/script-execution-allowlist.txt            edit    # L747 — classified live at Stage 5: drop the count (comment only)
operations/skills/health-check/SKILL.md                          edit    # L398 — classified live at Stage 5 — sanctioned Mode A
operations/skills/health-check/references/structure-mode.md      edit    # L148 — classified live at Stage 5 — sanctioned Mode A
# ── #9282 (W2) ──
core/schemas/entity-field-schemas.md                             edit    # §3.0d group; field rows; V-PRJ-12, V-VEN-06; X-rows; coverage; §4.1; §7 L2 cell; X-range labels
core/schemas/frontmatter-schema.md                               edit    # § Organization ownership; 2 checklist lines
core/disciplines/project-entity-model.md                         edit    # 5 field lists; owner-key clause in the amendment note
core/schemas/project-schema.md                                   edit    # §3b owner_org_id row; S2 and S3 key-set rows
core/schemas/entity-field-lifecycle-matrix.md                    edit    # §2 migration harness definition; 5 rows; CW-7 and CW-8
operations/templates/person-entity-template.md                   edit    # owner key line; person_id X-list dropped
operations/templates/system-entity-template.md                   edit    # owner key line
operations/templates/vendor-entity-template.md                   edit    # owner key line; vendor_category comment names the reserved set
operations/templates/person-entity-template.md.provenance.yml    edit    # updated, version
operations/templates/system-entity-template.md.provenance.yml    edit    # updated, version
operations/templates/vendor-entity-template.md.provenance.yml    edit    # updated, version
# ── Generated (class of source; not hand-authored) ──
packages/ppm-agent.skill                                         edit    # build-skill-packages.sh after the sanctioned edit (Check 7)
packages/ppm-agent.skill.sha256                                  edit
packages/health-check.skill                                      edit    # added at Stage 5 (follows the health-check edit)
packages/health-check.skill.sha256                               edit
```

#### Release-wide explicit non-scope

```
core/ADRs/ADR-243-portfolio-scoped-selection.md                  NOT EDITED   # extended one tier in the founding record's prose only
operations/templates/project-md-template.md                      NOT EDITED   # renders no entity keys
```

- ADR-058's `status:` line is not edited: a partial supersession never changes the target's status token.
- ADR-179 takes exactly one `## Related ADRs` bullet (D-CR1) and nothing else: no frontmatter edge, no Decision text.
- No issue in the `entity-key-and-referential-contract` milestone is edited.
- No Organization entity template is authored (hub determination D-1.1): an Organization is created only by the add-organization tool, delivered by `organization-data-adopts-safely`.
- The lifecycle matrix's "×18" heading and V-CORE-02 "∈ 18" stay with the entity-key milestone unless it lands first; in that case this release, as second lander, takes them to 20.

**Placement:** G-PL3 SKIP, so every new file sits at a current-main path (`core/ADRs/`, `docs/`).

## Integration Register (`<issue>/INT-n`, reconciled at Collective Review)

Transcribed once from the reconciliation addendum (part 1/3, § 2), which merged the three designs' INT registers into one: 19 rows, one per shared surface, each with an owning card and a verification method. CIAC-1 to CIAC-4 stand as written below; the *Replaces · discharges* column names the row that carries each.

**Rules.**
- One assertion per shared surface.
- The owning card is the one whose Stage 8 grades the row.
- Each method is runnable on the merged branch, unless marked *reader*.
- Graded with the Stage-8 per-criterion verdict enum. CIAC-1 to CIAC-4 stand as written in the plan; the column *Discharges* names the row that carries each.

| ID | Owner | Shared surface | Assertion | Verification | Replaces · discharges |
|---|---|---|---|---|---|
| `9280/INT-1` | W0 | the founding record's slug token, on every branch file | On the branch's added lines, the set of `{{ADR:<slug>}}` tokens is exactly `{{ADR:organization-boundary}}`. `core/ADRs/ADR-*-organization-boundary.md` exists once. No token sits in a link target | python over the added lines of `git diff origin/main...HEAD`, excluding `release/releases/` (the plan quotes other token forms) → that one token; `ls` → 1 path; regex `\]\([^)]*\{\{ADR` over changed `*.md` → 0 | 9281 INT-1 · 9282 INT-6 (limb 1), V-d |
| `9280/INT-2` | W0, graded by whichever release lands second | ADR-058 `superseded_by:` (shared with `cross-project-rollups-have-one-home`) | ADR-058 has exactly one `superseded_by:` key, listing every in-part entry. This record's entry carries `(Decision item 2 one-representation clause)` | `grep -c '^superseded_by:' core/ADRs/ADR-058-pmo-entity-page-ssot.md` → 1. After the stamp, an R6 run over both superseders → 0 rows | 9280 INT-X1 |
| `9281/INT-1` | W1 | the short code | `ORG` is paired with Organization in the short-code registry line. The same literal appears in the founding ADR's item-5 resolution. The ADR-179 bullet (W0 Change 6) names D1. If the key-scheme milestone's `ENTITY_REF_RE` is on the branch, its `TAG` alternation carries `ORG` | python: the short-code registry line contains `ORG` followed by ` Organization` → 1 match. `grep -c -w ORG` on the founding ADR ≥ 1 | 9280 INT-1 · 9281 INT-3 |
| `9281/INT-2` | W1 | the Organization field set, enums, lifecycle and `protection` cardinality | § 3.20's fields equal item 1's: `relationship` ∈ {employer, client, self}; `lifecycle_state` ∈ {active, closed, archived} with reopen `closed → active`. There is no extra record field beyond the Core. The states and reopen edge read the same in entity 20 (§ 4), the § 3.20 header, block 6.20 and protocol § 3.9. `protection` reads "at least one entry for an `employer` or `client`, zero or more for `self`" in § 3.20, entity 20's field list, block 6.20, § 3.9 and the § 5 consumer row (D-CR3.3) | *reader*, against item 1. `grep -c -F 'closed → active'` ≥ 1 in each of the 4 files | 9280 INT-2 · 9281 INT-2, INT-4 |
| `9281/INT-3` | W1 | the dual-key binding | § 3.20 states `organization_id` byte-equal to `id`, either inside the dual-key companion rule (if it has landed) or by citing the founding ADR's D3 extension — never neither. The reference target form is `Organization.organization_id` | *reader* | 9280 INT-3 |
| `9282/INT-1` | W2 | the Vendor party set | The same three lowercase literals — `vendor`, `client`, `partner` — appear in: the entity model's Vendor definition (W1); the § 3.12 `vendor_category` Notes and V-VEN-06 (W2); the vendor template comment (W2); the concept page § Party (W0); and ADR item 1. V-VEN-06 rejects case and one-trailing-`s` variants | plan AC-5 (#9281) and AC-4 (#9282) greps. NT-VEN-3 carries `Client` and `vendors` → FAIL | 9280 INT-4 · 9281 INT-5 · 9282 INT-5 · **CIAC-2** |
| `9282/INT-2` | W2 | the owner-key population and who may hold `neutral` | The adopters are exactly Person, System, Vendor and Portfolio, plus the Project fallback and the shared pages. This holds in § 3.0d, the entity model's five field lists and the frontmatter schema. The six owner-key X-rows target `Organization.organization_id`. `neutral` is admissible only on a shared page (V-OWN-02; the shared-page X-row). The concept page says the same, and names `owner_org_id` | V-a scan: 5 field tables, 6 owner-key X-rows. `grep -c -F 'Only a shared page' docs/organizations.md` → 1. `grep -c -F owner_org_id docs/organizations.md` ≥ 1 | 9280 INT-5 (+ #9325 FM-1 iv) · **CIAC-3** |
| `9282/INT-3` | W2 | the crossing rule, level 0 and the neutral rules | § 4.1 states the validity constraint, with R-REF-1 unchanged. It defines level 0 as the tier above Portfolio (canonical level 1), where Strategic Initiatives link Programs; Organization is not a rung. The one sanctioned crossing covers `linked_program_ids[]` and a `relationships[]` `GENERATES` edge to a Program. A reference from an organization's record to a neutral record crosses nothing. A neutral record references only neutral records except through that crossing, and every Strategic Initiative is neutral. The ADR's Terms bullet and the concept page's § Portfolio and § Neutral say the same | `grep -c -F R-REF-1` ≥ 1. NT-OB-2 (edge arm) and NT-OB-6 present. *Reader*, across the three texts | 9280 INT-6 · 9282 INT-6 (limb 2) |
| `9282/INT-4` | W2 | unassigned versus neutral | § 3.0d, N5, NT-OWN-1, the frontmatter schema's shared-page rules and the concept page § Unassigned all read an absent key at two or more organizations as unassigned, never neutral | AC-5 grep `NT-.*unassigned` ≥ 1. `grep -c -F 'Unassigned is not neutral' docs/organizations.md` → 1 | 9280 INT-7 |
| `9281/INT-4` | W1 | the bootstrap order (CIAC-1) | Exactly one line of `entity-field-schemas.md` names both `operator_person_id` and `owner_org_id`: the coverage-assertion line. It states the order: the operator's Person unkeyed, then the Organization (X-38 resolves at BLOCK-WRITE), then the migration harness keys the Person, all in one verified run. X-38 reads BLOCK-WRITE. Lifecycle CW-7's adoption act covers a record created earlier in the same run | the plan's CIAC-1 grep with `-c` → exactly 1 (not "≥ 1"). Read the X-38 row level and the CW-7 text | 9280 INT-8 · 9281 INT-6, INT-12 · 9282 INT-1 · **CIAC-1** |
| `9282/INT-5` | W2 | an Organization's own organization | The § 3.0d table row reads: Organization — its own `organization_id`; once superseded, the head of its `SUPERSEDES` chain. § 3.20 says an Organization carries no `owner_org_id`. § 4.1 says its `operator_person_id` names a Person of that organization, and its `SUPERSEDES` relationship is not a crossing. V-ORG-05 states resolution only and points at § 4.1. No schema file gives Organization an `owner_org_id` row | the V-ORG-05 and X-38 rows contain no "owned by". NT-OB-5 present. *Reader* | 9281 INT-10 (reworded per #9326 FM-1 g) · 9282 INT-7 |
| `9281/INT-5` | W1 | `neutral` is never an organization id | V-ORG-02 rejects `neutral` (L1), with NT-ORG-6. The "no Organization may take it" sentence in § 3.0d and in the frontmatter schema cites V-ORG-02. § 3.20's floor stays at 11 in-section V-rules | `grep -c -F NT-ORG-6` ≥ 1. The V-ORG-02 row contains `neutral` | 9282 INT-2 |
| `9282/INT-6` | W2 | X-row numbering and the range claims | W1 writes X-38 only. W2 writes X-39 onward (X-39..X-45 when W1 added only X-38); the ids are unique and contiguous. W2 alone takes the three range labels (the AC-4 row, the § 4 intro, the Handoff line) to the final maximum. The § 4 intro carries W1's X-38 clause, then W2's range clause | V-a scan (contiguous X-ids). The three labels read one maximum | 9281 INT-7 · 9282 INT-3 |
| `9281/INT-6` | W1 | the inbound-Person enumerations | **List:** the § 6.2 trace names every X-row whose target is Person — X-01/X-04/X-12/X-15/X-18/X-20/X-21/X-23/X-27/X-30/X-31/X-32/X-33/X-38, 14 ids. **Count:** § 3.10 reads **13** inbound person-FK rules, which is the same set minus X-27, a `relationships[]` edge the § 3.10 count has never included (8 operational, plus 4 leadership, plus X-38). **Template:** the person template's `person_id` line carries no X-list (#9327 FM-5) | python: the X-ids on the § 6.2 trace line equal the X-rows whose target is `Person`/`Person.person_id` (control: 9 at `37d717f5`). § 3.10 reads `13`. `grep -c 'X-01' operations/templates/person-entity-template.md` → 0 | 9282 INT-8 |
| `9281/INT-7` | W1 | the § 5.1 chains | W1 writes chains 22–24 and the 21 → 24 cascade; W2 adds no § 5.1 row. The owner-key holders are chain 22 (Portfolio), chain 23 (Person) and the § 5.2 note (System, Vendor, Project fallback, shared pages). Chain 24 is the supersession edge D-CR2 reads | python: the § 5.1 table of `core/disciplines/project-entity-model.md` has exactly three rows numbered 22, 23 and 24. W2's diff adds no chain row | 9281 INT-8 |
| `9282/INT-7` | W2 | the founding-reopening amendment note | One note carries both the roster addition (W1) and the owner-key clause (W2 appends it) | before the stamp: `grep -c -F 'SCOPE CHANGE — RESOLVED via {{ADR:organization-boundary}}' core/disciplines/project-entity-model.md` → 1. The owner-key clause sits inside that note | 9282 INT-4 (limb 1) |
| `9281/INT-8` | W1, with W2 bound by it | the retired anchors | No link anywhere targets `#4-entity-definitions-19` or `#30-core-v-rule-set-inherited-by-all-19` | `git grep -c -F` on each, over the tree minus `release/releases/` (the plan quotes both anchors) → 0 (control at `37d717f5`: 11 and 1) | 9281 INT-9 · 9282 INT-4 (limb 2) · **CIAC-4** |
| `9282/INT-8` | W2 (it writes the § 2 legend) | the owner token and class | One token and one class across every surface listed in § 3 below. No `U` cell names the token. The bare word `harness` appears on no added line except inside the ADR's ratified items 1–14 | python over the added lines outside `release/releases/`: `\bharness\b` not preceded by `migration ` → 0 outside the ADR's items 1–14 (control: the same count over #9282's original Change 5 text → ≥ 5). `grep -c -F 'migration harness'` ≥ 1 in each listed file | 9281 INT-11 · settles #9326 FM-1 (a)(b) and #9327 FM-1 (b) |
| `9281/INT-9` | W1 | the protocol's statements on the owner edge | The shared-portfolio protocol agrees with the lifecycle owner-key rows: § 4's statement, the § 3.1 Person create row and the § 3.4 Portfolio create row all say the owner edge is written by the migration harness, never by a transition, and that no transition after create clears it | *reader*. The L63 side-effects cell no longer reads "no outbound frozen §5.1 chain" | #9326 FM-1 (h) |

## Risk Register

| ID | Class | Risk | Owner / mitigation | Tier · confidence |
|---|---|---|---|---|
| **R1** | scope (carried, hub D-1.3) | #9281 fires G3-12's five-file limb. It is kept as one because the five files are the delivery limbs of one atomic Tier-2 reopening | Carried as recorded. R2 supersedes its size premise | CHEAP · HIGH |
| **R2** | **scope: Tier 2 [SCOPE CHANGE] for the hub** | **#9281 counts 17 surfaces by search, which is XL** (see the size record). The bundle reads 28 raw / **36 effective** against the Override's 26, and XL fires G2-10/G3-09/G3-12 (`size:XL`) | **Hub decides; this plan does not.** The class turns on one open design choice, renaming the count-bearing heading. Keeping `(×19)` violates AC4, and the rubric counts the largest open option, so 17 stands (XL); without the ADR-018/040 pair it would be 15 (L). Options for the hub: (A) a second keep-as-one Override, (B) split the roster cascade and anchor repair into its own card (a membership change), (C) reject the recount with a stated reason | MODERATE (a split) / CHEAP (an Override) · MEDIUM (the seeds are `[CALIBRATE-AFTER-3]`; XL sits one surface over the floor) |
| R3 | dependency (soft) | Landing order with entity-key-and-referential-contract. If #5847 lands first, its 18 → 19 fixes become this release's 19 → 20 targets, and the "×18" heading falls to this release. If #5843 lands first, the dual-key and `TAG` rows fall to this release | Stage 9 A6.5 re-check. C2-3's conditional wording. CIAC-1 covers the cycle | MODERATE · HIGH |
| R4 | contention (version + ADR slot) | Three siblings hold ADR slot 244, and four siblings compute v6.01. This release is most likely to merge after them | ADR: `renumber-adr.py` reconciles at merge (a DUPLICATE is the cheap failure); cite as `{{ADR:<slug>}}` until the A.5.7e stamp. Version: re-verify at Commit 0 and again at the Stage-12 atomic claim | CHEAP · HIGH |
| R5 | integration | R6 needs a literal `ADR-NNN` on ADR-058's `superseded_by:`, while ADR-181 defers the number to the stamp. The R6 grammar rule will flag a token until the stamp (the durability lint is warn-mode). It is unverified whether `--stamp` rewrites a token inside frontmatter | Stage 5 question S5-Q3. Grade #9280 AC-3's R6 limb after the stamp | MODERATE · MEDIUM |
| R6 | execution (skill) | The cascade edits `ppm-agent/SKILL.md`, which brings a sanctioned session, a `version:` per `version-field-semantics.md`, and a package rebuild (Check 7, a CI gate with no path filter) | Mode A session in W1. Run `build-skill-packages.sh` in the same slice | CHEAP · HIGH |
| R7 | execution (parser) | Check 54 (`check-ownership-collision.py`) and its teeth suite parse § 6. A Maintains cell with `/` or `,` escalates I1 | One named maintainer in the Organization row. Stage 7 runs the primitive and the suite | CHEAP · HIGH |
| R8 | structure (reference cascade) | Renaming the heading moves `#4-entity-definitions-19` (9 in-file links, ADR-018, ADR-040) and `#30-core-v-rule-set-inherited-by-all-19` (1 link) | A DTA-7 sweep with the `[REFCASCADE]` pre/post token. CIAC-4 | CHEAP · HIGH |
| R9 | ratification | ADR-243 and ADR-172 read Proposed. They gate this release's Stage-13 ratification of the founding ADR, not its start (hub D-ADR-243) | If either is still Proposed at Stage 13, the founding ADR stays Proposed and the hold is recorded | CHEAP · HIGH |
| R10 | cascade completeness | v3.75 missed limbs (lifecycle matrix, V-CORE-02) that became #5847 drift | Search-based sweep over the whole tree (ADRs and `release/releases/*` excluded as historical), with before and after counts recorded (#9281 AC-4) | CHEAP · HIGH |
| R11 | public repo | Organization names, protection needles and bare issue numbers must stay out of durable corpus. The issue-ref validity gate is required | Synthetic examples ("Organization A"). C2-4 | CHEAP · HIGH |
| R12 | rollback | One PR, so rollback is a revert of the merge commit. The version tag is retained (Tag Retention). A renumber-log line, if written, stays as history | **MODERATE** for the model, matching ADR item 13. Rollback is operator-authorized | MODERATE · HIGH |

**Size record (Stage 4):**

| Card | Labelled | By search | Surfaces |
|---|---|---|---|
| #9280 | M (4) | **M (4)**, 5 surfaces | new ADR, its index entry, ADR-058, `docs/organizations.md`, `docs/README.md` |
| #9281 | L (8) | **XL (16), 17 surfaces** | 4 listed; `knowledge-architecture.md`; 9 cascade files; the rollup template's sidecar; ADR-018 and ADR-040 |
| #9282 | L (8) | **L (8), 11 surfaces** | 3 listed; `project-schema.md`; lifecycle matrix; 3 entity templates; **3 sidecars** |

**How the #9281 count moves:**
- 21 with the 4 CONDITIONAL rows;
- 15 (L) without the ADR-018 and ADR-040 anchor repairs — possible only if the heading keeps its anchor, which AC4 rules out. **The class turns on that pair.**

**Sidecars are counted on both cards** (#9281's rollup sidecar and #9282's three). `template-protocol.md` says `updated:` is bumped "on every … substantive content edit", and a new record key in a payload template is substantive.

**Excluded from the count:**
- built packages and their digests (rubric);
- `project-md-template.md` (renders no entity keys);
- non-claim "19" hits: `deploy.sh` "nineteen rows", the number-word tables, CHANGELOG "nineteen role-Specialists", `l4-suite-integration.md` "19 roles", the dated measurement in `gate-efficacy-standard.md`, and the entity-number references such as `#19 Finding`.

**Bundle:** 4 + 16 + 8 = **28 raw**, × 1.3 = **36 effective**. At the labelled sizes it reads 20 / 26.

**Overrides.** The operator kept the milestone whole twice. First, at readiness (D-1.2): keep as one at 26 effective points; #9282 relabelled `size:L`. Second, at the plan gate (D-2): #9281 relabelled `size:XL` at the Stage-4 search recount (17 files — about 6 content files plus 11 mandatory cascade edits), the bundle reading **28 raw / 36 effective** points; the cascade cannot leave the change because `core/rules/rename-reference-cascade.md` § 2 step 3 lands every reference update with the identity change and § 3 treats a count as a reference, and no split fits the band. Stage 5 refined #9281 to 22 hand-edited files; the class stays XL and the bundle stays at 28 raw / 36 effective, so neither Override changes (hub determination, recorded in the milestone description).

## Cross-Issue Acceptance Criteria

**Cross-Issue Acceptance Criteria**
- [ ] **CIAC-1 (#9281 × #9282 on `core/schemas/entity-field-schemas.md`):** the schema states the bootstrap order of the Person ↔ Organization key cycle on one line that names both `operator_person_id` (#9281) and `owner_org_id` (#9282). *Method:* `grep -c -E "operator_person_id.*owner_org_id|owner_org_id.*operator_person_id" core/schemas/entity-field-schemas.md` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-2 (#9281 × #9282 on the Vendor party set):** the entity model's Vendor definition (#9281) and the schema's reserved `vendor_category` set (#9282) name the same three values: vendor, client, partner. *Method:* declared, verification deferred to #9281 AC-5 and #9282 AC-4. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-3 (#9280 × #9282 on `docs/organizations.md`):** the concept page (#9280) names the owner key exactly as the schema declares it (#9282). *Method:* `grep -c -F "owner_org_id" docs/organizations.md` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-4 (#9281 × #9282 on `core/disciplines/project-entity-model.md`):** after both cards land, no link targets the retired § 4 anchor. #9281 renames the heading; #9282's new field-list links must use the new anchor. *Method:* `grep -c -F "#4-entity-definitions-19" core/disciplines/project-entity-model.md` expect 0. *Graded at Stage 9 QC3.5 on the merged PR.* Control: the same command on the same file at `37d717f5` → 9.

`CIAC-LINT-SUMMARY declared=4 parsed=4 clean=3 declared-deferral=1 flagged=0` — from `release/tools/verify-release-plan.sh --ciac-lint` on this drafted plan (CIAC-1, CIAC-3 and CIAC-4 CLEAN; CIAC-2 DECLARED).

## Verification Plan

**AC baseline**, read at `37d717f5` on 2026-11-29: #9280 = 5 ACs (body revision 21:38:55Z) · #9281 = 6 (22:25:01Z) · #9282 = 5 (22:25:03Z).

### Per-Issue Verification

`ac_baseline: { #9280: 5, #9281: 6, #9282: 5, read_at: 37d717f5 }`

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #9280 | AC-1 | [DEFERRED — the file name carries a number bound at authoring and possibly moved at the Stage-12 claim; Stage 7 reads the added ADR's status line from the branch diff] | `status: Proposed` |
| #9280 | AC-2 | [DEFERRED — Stage 8 compares Decision items 1–14 against the #9280 body item by item] | 14 of 14 present |
| #9280 | AC-3 | `grep -c -F "in-part (Decision item 2 one-representation clause)" core/ADRs/ADR-058-pmo-entity-page-ssot.md` at least 1 [READER-GRADED — the founding record carries the matching supersedes entry with the same clause label; ADR-058 keeps status Accepted and one superseded_by key; ADR-179 carries one Related ADRs bullet and no other change; R6 reports no row on the Stage-7 stamped copy and on the stamped branch at Stage 12] | 1 or more; R6 clean after the stamp |
| #9280 | AC-4 | [DEFERRED — Stage 8 reads the new ADR's Reversibility section against item 13] | MODERATE · CHEAP · IRREVERSIBLE limbs |
| #9280 | AC-5 | `test -f docs/organizations.md` [READER-GRADED — defines organization, portfolio, party, neutral, unassigned] | exists; 5 of 5 defined |
| #9281 | AC-1 | `grep -c -E "^#### 3\.[0-9]+ Organization" core/schemas/entity-field-schemas.md` at least 1 [READER-GRADED — fields, V-rules, reopen path, landing-order-conditional dual-key, short code] | 1 |
| #9281 | AC-2 | `grep -c -F "operator_person_id" core/schemas/entity-field-schemas.md` at least 2 [READER-GRADED — X-rule on-unresolved level admits the bootstrap; coverage assertion holds] | at least 2 (baseline 0) |
| #9281 | AC-3 | `grep -c -E "^[[:punct:]] Organization [[:punct:]]" core/disciplines/project-entity-model.md` at least 1 [READER-GRADED — § 4 roster and § 7 storage row; creator named by milestone slug; Check 54 primitive exits 0] | at least 1 |
| #9281 | AC-4 | `grep -c -i -F "re-frozen at 20" core/disciplines/project-entity-model.md` at least 1 [READER-GRADED — before and after roster-claim counts recorded with the REFCASCADE token] | at least 1 |
| #9281 | AC-5 | `grep -c -E "client.{0,60}partner" core/disciplines/project-entity-model.md` at least 1 | at least 1 |
| #9281 | AC-6 | `grep -c -E "NT-[A-Z]+-.*operator_person_id" core/schemas/entity-field-schemas.md` at least 1 [READER-GRADED — an unknown-lifecycle-state NT row is also present] | at least 1 |
| #9282 | AC-1 | `grep -c -F "owner_org_id" core/schemas/entity-field-schemas.md` at least 6 [READER-GRADED — five field lists, X-rows with the neutral exception, restated coverage assertion] | at least 6 (baseline 0) |
| #9282 | AC-2 | `grep -c -i -E "inherit.{0,80}project_id" core/schemas/entity-field-schemas.md` at least 1 | at least 1 |
| #9282 | AC-3 | `grep -c -F "R-REF-1" core/schemas/entity-field-schemas.md` at least 1 [READER-GRADED — validity constraint composed with R-REF-1, the level-0 exception, the neutral rules] | at least 1 (baseline 0) |
| #9282 | AC-4 | `grep -c -E "vendor.{0,20}client.{0,20}partner" core/schemas/entity-field-schemas.md` at least 1 | at least 1 (baseline: "client" 0) |
| #9282 | AC-5 | `grep -c -i -E "NT-.*unassigned" core/schemas/entity-field-schemas.md` at least 1 [READER-GRADED — copied-key row on a project-anchored record is flagged] | at least 1 (baseline: "unassigned" 0) |

The #9280 AC-3 row is re-bound at Commit 0 to the clause label and the timing clause the card now carries (§ Deviation Log DEV-1); every other row is the Stage-4 row verbatim.

**Integration rows.** The 19 `<issue>/INT-n` rows in § Integration Register are graded at Stage 8 with the Stage-8 per-criterion verdict enum, each by its owning card.

**Stage-7 projected-stamp proof (required for #9280 AC-3's R6 limb).** `python3 release/tools/renumber-adr.py --stamp` with no `--apply` reports 2 tokens for `core/ADRs/ADR-058-pmo-entity-page-ssot.md` and 1 for `core/ADRs/ADR-179-cross-boundary-key-form-for-entity-and-tracker-identifiers.md`, beside the W1 and W2 files' tokens, and exits 0. Then, in a throwaway detached worktree that is never pushed, `--stamp --apply` followed by `python3 release/tools/check-adr-durability.py --root . --diff-base origin/main --files <the new ADR> core/ADRs/ADR-058-pmo-entity-page-ssot.md core/ADRs/ADR-179-cross-boundary-key-form-for-entity-and-tracker-identifiers.md` reads 0 `R6` rows and no other row on the added lines. **Post-stamp check for the Stage-12 brief:** right after `--stamp --check` reads 0 residual tokens, the same lint over the stamped record and ADR-058 records `R6 rows: 0`.

**Release-wide checks:**
- `bash core/deploy/deploy.sh --check`: grades the Check 7 package freshness and Check 54.
- `python3 release/tools/renumber-adr.py --detect`.
- `python3 release/tools/check-adr-numbers.py`.
- The CIACs above.

## Delivery Strategy · Rollback Strategy

- **Delivery:** single branch, one PR, serial waves (§ Implementation Sequence). Each wave commits and pushes each coherent slice. Per-issue closure actions are recorded at Stage 13 as "mark #9280, #9281 and #9282 as closed".
- **Rollback:** revert the merge commit (MODERATE for the model, matching the founding record's item 13; operator-authorized per `RELEASE_PROTOCOL.md` § Rollback protocol). Every edit is additive or count-only. The version tag is retained and recorded (Tag Retention), the founding record's number frees on revert, and a renumber-log line, if one was written, stays as history.

## Quota Budget

- **Verdict:** PASS (a projection, not a measurement).
- **Parallel-eligible spokes per stage (from A2):** Stage 5: 3 · Stage 7: 3 · Stage 8: 3.
- **Per-spoke cost estimate:** size-bucket ordinal band (protocol § 5): one M (low–moderate) and two at L/XL (moderate–high to highest). Source: heuristic.
- **Envelope:** unstated at hub start. Per the refuse-to-synthesize rule, no draw percentage is presented as measured.
- **Worst batch:** 3 spokes, well under the half-envelope band on the ordinal scale.
- **Routing:** proceed.
- **Note:** Checkpoint B re-validates at every `Agent` launch, wave or singleton (PROCEED / SERIALIZE / DEFER / REDUCE for a wave; PROCEED / DEFER for a singleton). STAGGER is a rate-limit defense only. The host-API pools are read at runtime. Bands `[CALIBRATE-AFTER-3]` MEDIUM.

## Release Outcome Statement (as carried by the milestone)

**AFTER** — The entity model can say which organization owns every shared record. An Organization record exists. Person, System, Vendor, Portfolio and the non-entity shared pages carry an owner key. Records and pages anchored to a project inherit their owner through `project_id` and never carry a copy. `neutral` has defined rules, and foreign keys resolve inside one organization. The founding ADR records the partition, the Vendor amendment, the level-0 crossing and what it supersedes.

**BEFORE** — Shared people, system and vendor records are one global set with no owner, and no record represents an organization.

**Actor(s):** Stage-6 engineering spokes on one milestone branch; the founding ADR is authored first, from the spec inline in #9280.

**Success Indicator:** Reading the schema's NT rows shows the expected verdict for a missing owner key, a cross-organization reference, and an absent key at two organizations (read as unassigned, never as neutral), and the ADR's Decision section matches the ratified spec item for item. Method: read the NT rows; no runner executes NT rows yet.

## Release Class declaration

**cross-cutting** — trigger (c) holds: the A2 DAG has exactly three in-bundle compositional edges (#9280 → #9281, #9280 → #9282, #9281 → #9282). Triggers (a) and (b) do not hold (no `pipeline/stage-*.md` file; none of the six rule-defining surfaces). Posture: engagement Tight · Stage 9 review Deep · Stage 5 bias ALL · outcome window 30-day. Ratified at the plan gate (D-ReleaseClass).

## Operator Decisions — rendered

| ID | When | Decision (option text as recorded) | Reversibility |
|---|---|---|---|
| D-B1 | readiness, 2026-11-29 | "Neutral wording" — records and pages anchored to a project inherit their owner through `project_id` and never carry a copy; view-versus-record stays with the entity-key milestone | CHEAP |
| D-B2 | readiness, 2026-11-29 | "Confirm, keep it private" — the operator confirmed the need is observed in their own deployment; no engagement detail on the public issue | CHEAP |
| D-Cleanup | readiness, 2026-11-29 | "Fix card bodies, re-run R" | CHEAP |
| D-1.2 | readiness, 2026-11-29 | "Keep as one" — the first Override; #9282 relabelled `size:L` | CHEAP |
| D-2 | plan gate, 2026-11-29 | "Second override" — #9281 relabelled `size:XL`; 28 raw / 36 effective; scope and membership unchanged | CHEAP |
| Plan approval | plan gate, 2026-11-29 | the Stage-4 plan with all three cards carried, under the kickoff's standing authorization ("Stop for me only at Stage 9 GO and Stage 12 Execute; drive everything else to done") | MODERATE |
| D-ReleaseClass | plan gate, 2026-11-29 | cross-cutting | CHEAP |
| D-CR1 | Collective Review, 2026-11-30 | "One-line back-link" — one bullet in ADR-179's Related ADRs naming the new record as extending D1, D3 and D5; ADR-179's decision text unchanged; nothing else on that record | CHEAP |
| D-CR2 | Collective Review, 2026-11-30 | "Yes, follow the chain" — a key naming a superseded Organization resolves to the chain head, and the organization count counts chain heads | CHEAP |
| D-CR3 | Collective Review, 2026-11-30 | "Lock derivation path", "X-38 blocks write", "protection optional for self", "Org may cite neutral records" — the fourth against the hub's recommendation; it binds: an organization's record may reference a neutral record, and a neutral record still may not reference an organization's record | CHEAP |
| D-CR4 | addendum decision, 2026-11-30 | "Widen to all edges" — CW-8's Entity.field cell reads "every field `org(record)` derives an owner through (§ 3.0d's table)" | CHEAP |

**Hub determinations.**

| ID | Determination |
|---|---|
| D-1.1 | No Organization entity template in this milestone |
| D-1.3 · D-2.1 | #9281 and #9282 each kept as one (the oversize predicate's five-file limb; the files are the delivery limbs of one atomic Tier-2 reopening) |
| D-1.4 | No third readiness run |
| D-G2-06 | The decision-date surface for G2-06 is the Stage-2 triage decision record on #9279 |
| D-ADR-243 | ADR-243 and ADR-172 gate this milestone's Stage-13 ratification of the founding record, not its start |
| D-Map-358 | The `entity-key-and-referential-contract` map row: semantic coupling, soft and order-dependent; the second milestone to land owns the roster count, the ADR-179 enumerations and the referential-action cells |
| D-Version | bump-class minor, provisional `v6.01`; a recorded determination, re-verified at Commit 0 and decided at the Stage-12 claim |
| D-C | single-branch topology; concurrency posture P0 |
| D-REC1 | The founding record carries the addendum's pending texts A and B: two further resolution paragraphs (items 4 and 6 — an organization's record may cite a neutral record; item 5's id change — the same organization) and the reworded "belongs to itself" consequence. Items 1–14 are untouched |
| D-REC3 | #9280 AC-3 carries the timing clause: "R6 reports no row once the slug token is stamped; Stage 7 proves this on a throwaway stamped copy, and the stamped branch is re-checked at Stage 12." |

**Release action items opened at Collective Review:** the post-claim sidecar `version:` rewrite (Stage 12); the post-stamp Documentation Impact path for #9280 (Stage 12/13 — the card's Documentation Impact names `ADR-NNN-…`, which G-CL8 would grade absent until the bound filename is written); ratifying ADR-172 at the Stage 9 GO briefing.

## Deviation Log

| ID | Stage | Deviation | Authority |
|---|---|---|---|
| DEV-1 | 6 (Commit 0) | #9280 AC-3's verification row is re-bound to the criterion as amended after Stage 4: the clause label `(Decision item 2 one-representation clause)` and the timing clause (D-REC3). The method greps ADR-058 for the label instead of the bare field name, and the reader-graded limb names the Stage-7 stamped-copy proof and the Stage-12 re-check. AC-Binding requires the bound row to move with its criterion | Collective Review; D-REC3; the addendum's R0-10 |
| DEV-2 | 6 (Commit 0) | The File Change Matrix is the Stage-5 refined set, not the Stage-4 rows: #9280 gains ADR-179 (D-CR1) and ADR-179 leaves the NOT EDITED list; #9281's four conditional rows are promoted (classified live) and `entity-lifecycle-protocol.md` and the `health-check` package are added; #9282's rows are the named templates, their sidecars and the lifecycle-matrix rows | the three Stage-5 designs; the addendum |
| DEV-3 | 6 (W0) | A2 decomposition container: the PR-body checklist (W0's four doc-only slices plus the sync, plan-update and verification rows). No sub-issues are created | `stage-06-engineering.md` A2 predicate |
| DEV-4 | 6 (W0) | The Stage-4 text transcribed into § Contention Map, § In-Flight Release Roster and § Risk Register named the sibling releases' records in the ADR-number token form. Those mentions now read "ADR slot 244", because a merge-time renumber of this release's record sweeps the ADR-number token in every branch-diff file outside a Deviation Log or renumber log, and would otherwise rewrite a statement about a sibling's record into a false one. The W0 evidence row names this branch's claim the same way. Meaning is unchanged | ADR-181 (citations bind at the claim); the renumbering tool's region classifier |
| DEV-5 | 6 (W1) | The § 3.20 `organization_id` Notes cell states the dual-key binding — byte-identical to the Core `id`, `organization_id` the anchor and `id` its alias, citing the founding record's extension of the key-form decision's D3, so a reference targets `Organization.organization_id`. The design literal lacked the clause; the reconciled register's 9281/INT-3 requires it, and the key-scheme milestone's companion rule has not landed | the reconciliation addendum's § 2 register (9281/INT-3) |
| DEV-6 | 6 (W1) | The rollup template's frontmatter comment cites the founding record for the freeze at 20, as its body line does under the design; the design named only the count for that comment, and keeping the prior record there would cite a freeze at 20 to the record that froze 19 | B3 minor adjustment (consistency within one file) |
| DEV-7 | 6 (W1) | Four wording fits around the design literals, meaning unchanged: the section 3.10 count's parenthetical adds the Organization's operator rule (8 + 4 + 1 = 13); the entity model's adjacency-grid note reads "chains 22–24 are the Organization entity's edges"; the knowledge-architecture boundary note reads "The work-org hierarchy and its frozen enum are untouched by this axis; …"; the protocol's chain 22–24 bullet carries the clause that the owner edge is written by the migration harness, never by a transition, which 9281/INT-9 reads | B3 minor adjustment |
| DEV-8 | 6 (W1) | One file outside the File Change Matrix: `core/deploy/allowlists/count-structure-baseline.txt` loses the row for the shared-and-portfolio protocol's old 8-entity scope preamble. Editing that preamble to 9 re-keyed the row, Check 63 (enforcing) then read 9 against a two-item list, and the protocol's tier bullets now state their sizes (3 and 6) so the count reconciles; the register's own ratchet asks for the stale row to go, as earlier prunes did | the debt register's STALE ratchet; rename-reference-cascade (a count is a reference) |
| DEV-9 | 6 (W2) | One file outside the File Change Matrix: `core/deploy/allowlists/count-structure-baseline.txt` gains one hand-added `over-match:` row for the founding record's "For item 5's open choice" preamble, where the 5 is the Decision item's number, not a count of the four alternatives beneath it. The prose is correct and is not reworded. The header ENTRIES count is set to the measured 71 rows: it read 72 against 71 rows on `origin/main`, and 70 after DEV-8 | the hub's determination 5 on the W1 sub-task (Tier 1), routing W1's Check 63 finding to W2 |
| DEV-10 | 6 (W2) | Block 6.20 gains a `start_date` row (create, L at every transition, owner creator), which the design literal lacked though section 3.20 carries the field. The create cell reads `⚪ C`, the block's form for an optional field supplied at create | the hub's determination 3(a) on the W1 sub-task (Tier 1) |
| DEV-11 | 6 (W2) | Three format fits around the design literals, meaning unchanged: NT-PRJ-8, NT-PRJ-9 and NT-VEN-3 join their sections' one-line negative-test lists with the file's ` · ` separator, as the design says for the Project line; CW-8's Entity.field cell carries the D-CR4 phrase file-qualified, "(`entity-field-schemas.md` §3.0d's table)", because it sits in the lifecycle matrix, which has no section 3.0d of its own (the design's own cell carried the same qualifier); the owner-key clause joins W1's amendment note as a second paragraph of the same blockquote, so the note's marker still reads once | B3 minor adjustment |

## Verification Evidence

### Commit 0

- **Version half:** PROCEED — `v6.01` free on the tag arm and equal to the recomputed next-free (§ Commit-0 Version Re-Verify Record).
- **Manifest half:** `claim-version.sh --verify-stamp organization-boundary-founded` → "verify-stamp OK … plan-only manifest (0 --stamp-file target(s))", exit 0, run after this file was written and before its commit.
- **Baseline:** `37d717f5..origin/main` empty at Commit 0; branch cut at `37d717f5`.
- **Plan checks before commit:** the CIAC lint reads `CIAC-LINT-SUMMARY declared=4 parsed=4 clean=3 declared-deferral=1 flagged=0`; the plan verifier reads FCM-COVERAGE PASS (46 rows declared and interpreted, 0 uninterpreted, 3 ADD obligations) and PROV-PRESENCE, PROV-GRAMMAR and PROV-DELTA PASS against the Stage-4 comment; the plan carries no markdown link (0, control `README.md` 20).

### W0 — #9280 (the founding decision record)

| Check | Method | Result |
|---|---|---|
| AC-1 | `ls core/ADRs/ADR-*-organization-boundary.md`; read its `status:` line | one path, `core/ADRs/ADR-244-organization-boundary.md`; `status: Proposed` |
| AC-2 | the anchored extraction of Decision items on both sides (the Stage-5 FM-2 script), then `diff` | empty `diff`; 14 items each side · control: one letter's case swapped in item 7 → a 4-line `diff` |
| AC-3 | the clause-label greps and status reads | the new record carries `supersedes: ADR-058 in-part (Decision item 2 one-representation clause)`; ADR-058 has one `superseded_by:` key naming the slug token with the same label and keeps `status: Accepted` (`git diff --numstat` `2 0`); ADR-179 gains one Related ADRs bullet only (`1 0`), status unchanged. R6 limb: graded on the Stage-7 stamped copy and at Stage 12 |
| AC-4 | read `## Reversibility` against item 13 | MODERATE / Confidence HIGH for the model; CHEAP per tool run; IRREVERSIBLE for disposal once the Trash is emptied |
| AC-5 | the five concept headings in `docs/organizations.md` | 5 of 5 |
| Durability lint | `check-adr-durability.py --root . --diff-base origin/main --files` the new record, ADR-058, ADR-179 | 2 rows, both R6 and both expected before the stamp: the token entry does not match the number grammar, and so the reciprocal reads absent. No other rule fires. The lint's own count, SHA and identity-issue regexes read 0 on the new record (controls: "the 44 skills" and a SHA fire) |
| Stamp dry run | `renumber-adr.py --stamp` (no `--apply`) | would stamp 2 tokens in ADR-058, 1 in ADR-179, 3 in this file; 0 refusals once the record exists |
| ADR numbering | `renumber-adr.py --detect`; `check-adr-numbers.py` | ANCHOR 243; this branch's claim is on slot 244 (a branch claim, detection-only; sibling releases hold branch claims on the same slot); integrity PASS, contiguous, no duplicates |
| Concept page | the R0-18 greps and the CIAC-3 grep | `owner_org_id` 1; "Only a shared page", "Every Strategic Initiative is neutral", "An organization is not a level", "may cite a neutral record", "Unassigned is not neutral" 1 each; no placeholder, no hash-number, no deferred-framing word (control `docs/INSTALL.md` 1); the page equals the addendum's literal byte for byte with the record's number bound |
| Links | `check-doc-links.py` over the seven changed markdown files with `--require-targets`; `check-release-links.py` with anchors and the plan-depth lint | 0 findings; self-tests pass; every relative link target resolved by hand |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD` before each push | CLEAN at every push |

- **`deploy.sh --check` (Check 14):** not run for W0. Check 14's declared scan scope (the governance, disciplines, schemas, standards, specs and rules corpora, the two release reference trees, `OPERATIONS.md` and skill `SKILL.md` files) contains none of W0's files; the same link primitive ran over W0's changed files instead (§ Links above). The release-wide `deploy.sh --check` row (Check 7 package freshness, Check 54) bears on W1's skill and entity-model edits and runs at Stage 7.
- **ADR index:** N/A — this release adds no record under `release/ADRs/`. The core ADR README is curated, with no projector; its entry is hand-added.
- **Sync (C3):** N/A — #9280 touches no deployed copy (no `core/rules/` file, no skill file).
- **Runtime suite:** the no-match row of the runtime-suite selection map (ADR, docs and plan text only), so `suite-skip`. The event is not emitted by this spoke: the pipeline event log lives in the operator-instance tree, which the Stage-6 sub-task forbids this spoke to touch.
- **Deliverable state:** `deployed-copy-synced` for every #9280 file, on its no-propagation-target limb: each change is committed on the release branch, and none has a Layer-2 propagation target.

### W1 — #9281 (the Organization record)

Commits on the branch: d882a869e (the schema), 333161411 (the entity model with its section 4 anchor cascade, ADR-018, ADR-040), 9c3ea988 (lifecycle block 6.20 and both protocols), 717f924d8 (knowledge-architecture), 25d3d8c70 (the roster-count cascade), 8fcf8f535 (ppm-agent, Mode A, package), a72de23ca (health-check, Mode A, package), da4edc657 (the protocol's per-tier counts for Check 63, and the pruned debt-register row). Decomposition container (A2): GitHub sub-issues, the default path — W1 spans more than five units and changes structure across files — one per change unit plus the sync, plan-update and verification units, each closed on its landing commit.

| Check | Method | Result |
|---|---|---|
| AC-1 | the 3.20 heading grep; `V-ORG-` count; read the section | 1 heading; 11 in-section V-ORG rows (18 `V-ORG-` occurrences); the header carries the reopen edge; `ORG` in the short-code registry; the dual-key binding stated in the `organization_id` Notes cell, citing the founding record's extension of the key-form decision's D3 (the key-scheme milestone has not landed, so no companion-rule row exists to join) |
| AC-2 | the `operator_person_id` line count; read the X-38 row and the coverage line | 7 lines; X-38 `Organization.operator_person_id → Person.person_id` at L2 BLOCK-WRITE; the bootstrap order (Person unkeyed, then the Organization, then the migration harness keys the Person, in one verified run) sits on the coverage-assertion line, which still asserts coverage; no referential-action column exists yet, so X-38 takes none |
| AC-3 | the roster-row grep; read the section 4, section 6 and section 7 rows; Check 54 primitive | entity 20, the section 6 row (creator add-organization tool with the slug `organization-data-adopts-safely`; maintainer `migration harness` with the slug; no issue number) and the section 7 row; `check-ownership-collision.py`: ENTITIES_CHECKED 20, COLLISIONS 0, exit 0 |
| AC-4 | header and amendment note read; the anchor cascades; the matrix sweep; the whole-tree roster probe | "re-frozen at 20" 3 times (header clause, entity 20 rationale, amendment note); amendment note RE-FROZEN at 20 as of 2026-11-30. Section 4 anchor: pre 11 / post 0 over the tracked tree minus `release/releases/`. Section 3.0 anchor: pre 1 / post 0 over the same population. Matrix sweep (S-19, 20 files): pre 70 hit lines (89 occurrences); post 29 hit lines, every one a PRESERVE or N/A row (history clauses, ordinals, `v2.19`, `Check 19`) or a value the cascade wrote (`19 of 20` carriers, `19 default-carrier`) — 0 live roster-19 claims; across the whole diff the occurrence net is −54 = 12 retired anchor tokens + 46 updated occurrences − 4 inside values the cascade wrote, so the design's 46 is measured, not inherited. The other OLD values swept tree-wide: the 21-chain count survives only in the PRESERVE history range "chains 18–21"; every shared-and-portfolio range reads "10–17 and 20"; no "12 inbound" claim remains. Whole-tree probe (every tracked file outside the two ADR trees and `release/releases/`; 1,555 readable files, one more than the addendum's 1,554 because W0 added `docs/organizations.md`): pre 63 hit lines in 23 files; post 24 hit lines in 11 files = the 13 out-of-matrix non-roster lines the addendum lists, plus 11 matrix lines that are PRESERVE or N/A rows or written values |
| AC-5 | the `client.{0,60}partner` grep; read the Vendor rationale | 1; "An external party — a vendor, client or partner that appears in the work — recorded inside one owning organization" |
| AC-6 | distinct NT-ORG ids; read them | 6 distinct ids (NT-ORG-1 missing `operator_person_id` → V-ORG-04; NT-ORG-2 `lifecycle_state: suspended` → V-ORG-10; NT-ORG-3 to NT-ORG-6) on one physical line |
| CIAC-1 | the CIAC-1 grep with `-c` | exactly 1 line (the coverage assertion) |
| CIAC-4 | the CIAC-4 grep | 0 (control at the baseline: 9) |
| W1 integration rows | 9281/INT-1 to INT-9 methods | INT-1: registry pairs `ORG` with Organization (1); the founding record carries `ORG` (3 lines). INT-2: `closed → active` in all four files (1, 2, 1, 1); the protection cardinality on all five surfaces. INT-3: stated. INT-4: 1 line, X-38 BLOCK-WRITE. INT-5: NT-ORG-6 present; V-ORG-02 names `neutral`; 11 in-section V-rules. INT-6: trace list 14 ids, equal to the 14 X-rows whose target is Person; section 3.10 reads 13 (the person template's list is W2's). INT-7: chains 22, 23 and 24 present; maximum 24. INT-8: both retired anchors 0. INT-9: the Person create row names chain 23 and the migration harness; the Portfolio create row names chain 22 and the migration harness; the section 4 statement and chain bullet agree |
| Further heading renames | slug probe per renamed heading, same population | three more headings change text with the counts, and nothing links them: "Entity Core fields (inherited by ALL 20 …)", "5.2 Adjacency grid (… the 24 directed chains)" and the protocol's "§3 The 9 shared + portfolio …" — pre 0 / post 0 each |
| Check 54 teeth suite | `bash core/deploy/tests/test_check54_ownership_collision_teeth.sh` | passed=10 failed=0 |
| Package freshness (Check 7) | `deploy.sh --check-package-freshness`; `build-skill-packages.sh --skills-for-paths` over every branch path | 55 rostered packages content-fresh, exit 0; the change set names ppm-agent and health-check only, both rebuilt with their sidecars. Sensitivity arm: a one-line append to an injected canonical reads STALE for 6 skills, then reverted |
| Links | `check-doc-links.py` over the 19 changed markdown files with the tracked base allowlist and `--require-targets`; `check-release-links.py --check-anchors` over the same files | 0 findings; self-test 12/12. The anchor run reports 10 missing anchors, all pre-existing (custom-id targets); none sits on a W1 added line, and every anchor W1 wrote resolves |
| ADR durability | `check-adr-durability.py --files` ADR-018, ADR-040 | 0 rows (link target only on each) |
| Stamp dry run | `renumber-adr.py --stamp` | 23 tokens across 8 files, W1's 17 among them (entity model 9, schema 4, rollup template 2, artifact inventory 1, write-back contract 1); 0 refusals. None of the stamped files is a packaging input (`--skills-for-paths` names no skill for them), so the Stage-12 stamp stales no package |
| ADR numbering | `check-adr-numbers.py`; `renumber-adr.py --detect` | PASS, 001..244 contiguous; the branch claim on 244 unchanged |
| Count-vs-structure (Check 63) | `check-count-structure.py` over the 19 changed markdown files | FAIL 0, STALE 0 (3 KNOWN pre-existing rows in untouched preambles). The edited 9-entity scope preamble re-keyed its debt-register row; each tier bullet now states its size (3 and 6), which reconciles, and the stale row is pruned (DEV-8) |
| `deploy.sh --check --warn` | the full check at da4edc657's parent | Check 6 OK; Check 7 OK for both packages; Check 10 OK for ppm-agent (8fcf8f5355e8) and health-check (a72de23cad8a); Check 14 no broken cross-refs in scope; Check 54 0 collisions across 20 entities; Check 12 DRIFT for the two skills' user-local mirrors until the Stage 12 deploy. It reports 4 issues: the two Check 12 user-local mirror DRIFT rows above, which W1 causes and the Stage 12 deploy clears; release-body drift on published Release bodies; and, after DEV-8, Check 63 sites outside W1 — six sites on four files this branch does not touch, and the founding record's "For item 5's open choice" preamble (W0's file) |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD` before each push | CLEAN at every push |

- **Mode A sessions.** ppm-agent and health-check were each edited inside a `pmo-skill-editor` Mode A (Targeted edit) session: impact analysis via the skill registry, Mode B coherence, Mode C regression, no version bump (a count correction is not a material edit), and a `Skill-Editor-Audit-Trail:` trailer on each commit for Check 10. Gate 2 did not block, and no sentinel was created or minted. The regression-checks mapping and its ppm-agent checklist were read after the two trailers were written; no check in either set triggers on a count correction, so the read confirms the trailers' scope.
- **Runtime suite:** row 5 of the runtime-suite selection map (`core/config/allowlists/**`, the comment-only allowlist edit) selects `bash core/deploy/tests/run-install-regression.sh`. Its 16 deploy-test members all passed (553 assertions, 0 failed); the run was cut by this spoke's own 25-minute cap inside the hook-test floor, so it printed no `INSTALL-REGRESSION:` verdict line. The floor, re-run on its own at the worktree root, passed every suite it finished (allowlist-add 34/34, audit-mcp-usage 4/4, block-autonomy-ceiling 172/172, block-credential-reads 24/24) and was still in block-destructive at hand-off. Verdict: **NOT-EVALUATED** — Stage 7 A8 runs the suite uncapped as the authoritative gate input. The `test-run` event (stage 6) is the hub's to emit, as for W0: the event log lives in the operator-instance tree this sub-task forbids.
- **Sync (C3):** the two rebuilt packages are on the branch; the deployed skill copies and the deployed allowlist copy (a comment-only edit) sync at the Stage 12 deploy.
- **ADR index:** N/A — this wave adds no record under `release/ADRs/`.
- **Deliverable state:** `deployed-copy-synced` for every #9281 file: each change is committed on the release branch; the skill and allowlist propagation targets sync at the Stage 12 deploy, and the rest have none.

### W2 — #9282 (the owner keys)

Commits on the branch: 285e54f9e (the entity schema: section 3.0d, the owner-key rows, V-PRJ-12, V-VEN-06, X-39 to X-45, the coverage text, section 4.1, the section 7 cell, the X-range labels), 1b3f77f9e (the frontmatter schema), 04b8ad609 (the entity model's field lists and amendment clause; the project schema), fd5cb7716 (the lifecycle matrix: the `migration harness` legend, five owner-key rows, CW-7, CW-8, the block 6.20 `start_date` row), 0d513e2b0 (the three entity templates and their sidecars), 42389a65f (the count-structure baseline row, DEV-9). Built from the Stage 5 design with the addendum's 33 replace pairs applied by script to a scratch copy (each replace text matched once; 0 failures) and the span texts R2-14, R2-25, R2-26 and R2-27 taken whole. Decomposition container (A2): GitHub sub-issues, one per change unit plus the sync, plan-update and verification units, each marked closed on its landing commit with the SHA named.

| Check | Method | Result |
|---|---|---|
| AC-1 | the `owner_org_id` line count; the field-table rows, X-rows and coverage text | 29 lines (baseline 0); a 3.0d group row plus a field row on Project (fallback), Person, System, Vendor and Portfolio; six owner-key X-rows (X-39 to X-44), the shared-page row admitting `neutral` as its stated exception; the coverage text restated ("No entity is FK-free any longer"); the entity model's five field lists carry the key, and its one amendment note carries the owner-key clause |
| AC-2 | the `inherit.{0,80}project_id` grep; read section 3.0d | 4 lines; records and pages anchored to a project inherit through `project_id` and carry no copy |
| AC-3 | the `R-REF-1` grep; read section 4.1 | 1; the crossing rule is a validity constraint on the target the ADR-179 resolution chain returns; level 0, the one sanctioned crossing (by field and by `GENERATES` edge), N1 to N5 and the verdicts |
| AC-4 | the `vendor.{0,20}client.{0,20}partner` grep; read section 3.12 | 2 (baseline 0); `vendor_category` reserves the three literals; V-VEN-06 rejects case and one-trailing-`s` variants |
| AC-5 | the `NT-.*unassigned` grep; read the NT rows | 2; NT-OWN-1 reads an absent key at two organizations as unassigned, not neutral; NT-OWN-2 flags a copied key on a RAID Item (V-OWN-01) and, by its page arm, a key on a file in a project's 01–08 folders |
| V-a (rows and ids) | python scan of the schema; the same scan of the `origin/main` copy as control | 6 `owner_org_id` table rows, 6 owner-key X-rows, 1 crossing X-row, X-01 to X-45 contiguous, every NT-OWN and NT-OB bullet on one line · control: 0 / 0 / 0, X-01 to X-37 |
| V-b (template renders) | `_frontmatter.read_frontmatter` on the three templates, raw and rendered with synthetic values | `owner_org_id` reads `''` on all three; `person_id` reads `{{PERSON_ID}}` and `vendor_category` reads `{{VENDOR_CATEGORY}}` with no comment text; no key derived from a comment line · control: on `origin/main` the same reads return `person_id` and `vendor_category` with their trailing comments, and `primary_contact_person_id` keeps its comment on the branch (the reader's F-4 is live) |
| V-c, V-d, literals | python over the added lines of the W2 slices | 0 three-digit-or-longer issue numbers, 0 slug tokens in a link target, 0 home-path, suffixed-repo or personal-email literals · controls fire on synthetic positives |
| CIAC-1 / CIAC-3 / CIAC-4 | the plan's greps | exactly 1 line names both keys (the coverage line) / 1 / 0 |
| W2 integration rows | 9282/INT-1 to INT-8 methods | INT-1: the three lowercase literals in the entity model's Vendor definition, the section 3.12 notes, V-VEN-06, the vendor template comment, the concept page and the founding record; NT-VEN-3 carries `Client` and `vendors`. INT-2: 5 adopters plus the group row; 6 owner-key X-rows; 5 entity-model field lists; the concept page reads "Only a shared page" once. INT-3: `R-REF-1` 1; NT-OB-2's edge arm and NT-OB-6 present. INT-4: N5 present; the concept page reads "Unassigned is not neutral" once. INT-5: V-ORG-05 and X-38 carry no "owned by"; the 3.0d Organization row names the supersession chain head; NT-OB-5 present; no Organization `owner_org_id` row in any schema file. INT-6: X-01 to X-45 contiguous; the three range labels read X-45. INT-7: the amendment marker reads 1 and the clause sits inside that note. INT-8: the bare word reads 4 on the branch's added lines outside `release/releases/`, none of them W2's: 2 inside the founding record's items 6 and 8 (exempt by the row's own clause) and 2 the pre-existing "enforcement harness" phrase on cascade-edited lines (the hub's determination 2) · control: 12 over the design's original Change 5 text; `migration harness` appears in all six listed files; no `U` cell names it |
| Cascade-Sweep | the design's six commands, pre at the W1 head and post at W2 | `X-37`: 5 → 3 lines (the three range labels moved to X-45; the section 4 intro clause, the X-37 row and the coverage line's X-37 mention are PRESERVE); "no outbound FK": 1 → 0; the G8 legend sentence kept, with the `migration harness` sentence after it; the vendor `vendor_category` line made bare; the person template's X-list: 1 → 0; "9-key set": 1, PRESERVE |
| Check 54 | `check-ownership-collision.py` | ENTITIES_CHECKED 20, COLLISIONS 0 |
| Count-vs-structure (Check 63) | `check-count-structure.py` over the W2 markdown; then the founding record; then the whole corpus | FAIL 0 on every W2 file (KNOWN 3, each pre-existing in an untouched preamble). The founding record's pair now reads KNOWN under its new row, not FAIL. Whole corpus: STALE 0, KNOWN 71, FAIL 6 — six sites on four files this branch does not touch (`SECURITY.md` lines 55 and 75; `core/ADRs/ADR-232-stage-documents-are-declared-once-and-projected-twice.md` line 109; `core/references/reference/operator-instance-home-and-isolation-key.md` lines 128 and 182; `release/references/standards/release-notes-standard.md` line 529), the same set W1 reported |
| Baseline row under a renumber | `renumber-adr.py`'s citation sweep run in memory on the baseline file, 244 → 245 | 1 rewrite, 0 ambiguous: the row's path moves with the record · specificity control: a 2440 token is untouched |
| Links | `check-doc-links.py` over the 8 W2 markdown files with the tracked base allowlist and `--require-targets`; `check-release-links.py --check-anchors --images` over the same files and this plan | 0 findings (self-test 12/12); 0 broken links; 2 missing anchors, both pre-existing in `core/schemas/project-schema.md` and on no W2 added line |
| Package freshness (Check 7) | `build-skill-packages.sh --skills-for-paths` with the W2 paths on stdin; `deploy.sh --check-package-freshness` | no skill named (control: `core/standards/template-protocol.md` names 6); 55 content-fresh |
| Plan verifier | `verify-release-plan.sh` over this file; `--ciac-lint` | every runnable row PASS, including CIAC-1 and CIAC-4, #9282 AC-2 and AC-4, FCM-delivery and provenance; #9282 AC-1, AC-3 and AC-5 report UNRUNNABLE because their rows carry a reader-graded limb, and their command limbs pass above; CIAC lint declared=4 flagged=0 |
| Stamp dry run | `renumber-adr.py --stamp` | 25 tokens across 8 files, 0 refusals; W2 adds 2, both in the entity schema |
| ADR numbering | `renumber-adr.py --detect`; `check-adr-numbers.py` | the branch claim on 244 binds; PASS, 001 to 244 contiguous |
| Close keywords | `check-commit-close-keywords.py --base origin/main --head HEAD` before each push | CLEAN at every push |

- **Runtime suite:** row 2 of the runtime-suite selection map (`core/deploy/**` — the baseline file, DEV-9) selects the deploy `run:` steps of `.github/workflows/install-tests.yml`; every other W2 path matches the no-match row. 33 steps ran from the worktree root, stdin on the null device, each suite sandboxing itself: 32 passed (the install end-to-end test 71/71, sandbox roots, exit propagation, version skew, the compose units and the Check 54 teeth suite among them). The one step left, `run-install-regression.sh` (row 5's standing suite, which W1's allowlist edit also selects), hit this spoke's 600-second per-step cap; its orphaned children were stopped. Verdict: **NOT-EVALUATED** — not a pass. Stage 7 A8 runs it uncapped as the authoritative gate input. The `test-run` event is the hub's to emit, as for W0 and W1: the event log lives in the operator-instance tree this sub-task forbids.
- **Sync (C3):** none of the W2 paths feeds a skill package, and none has a deployed copy; the count-structure baseline is read in place by Check 63.
- **ADR index:** N/A — this release adds no record under `release/ADRs/`.
- **Deliverable state:** `deployed-copy-synced` for every #9282 file, on its no-propagation-target limb.

### Stage 7 → Engineering iteration 1 (dt-eng-pass-1)

Stage 7 Dev Testing Pass 1 raised four findings the hub classified Tier 1 (Minor Adjustment): each is fixable within scope and changes no criterion, no file outside the change matrix and no design approach. This iteration lands all four on the release branch, one `fix(dt):` commit each. Baselines were read at `8657a3833` before the first fix; the release-wide checks below were re-read with this block in place.

| Finding | Origin (Stage 7 Pass 1) | Fix | Commit | Verification |
|---|---|---|---|---|
| F-A | #9314 F-01 (comment 7272780099); #9315 F-01 (comment 7269312590); #9316 F-02 (comment 7269348539) | The release-plan template's backticked `ac_baseline:` line, carrying the prose baseline's own values (5, 6 and 5 criteria, read at `37d717f5`), added directly under § Per-Issue Verification. The prose line stays | 3c2fd1034 | `check-ac-binding.py --fetch` on this plan. Before: `UNPARSEABLE`, 16 graded rows and no baseline line, exit 3. After: BASELINE and COVERAGE 1–N for all three cards; #9281 AC-1 to AC-6 and #9282 AC-1 to AC-5 BOUND (11 rows); #9280 `NOT-EVALUATED … (no-criteria-section)`, so the plan verdict reads `NOT-EVALUATED`, exit 1. #9280's card holds its criteria under a bold line rather than a criteria heading; Stage 7 accepted that (#9314 F-04), and Stage 8 binds #9280's ordinals by read |
| F-B | #9316 F-01 (comment 7269348539) | `core/schemas/frontmatter-schema.md` § Organization ownership: the rules-for-shared-pages sentence now counts organizations as `entity-field-schemas.md` §3.0d counts them, by chain head and whatever their lifecycle state, in the phrasing §4.1 already uses (D-CR2) | eb9bd9808 | Partial-restatement sweep: the hub's `git grep` for the lifecycle-state counting phrase over `core/`, `release/` and `operations/` reads 3 lines before and after. Lines carrying it without the chain-head limb: pre 1 / post 0; the pre-count is the sweep's sensitivity arm. Of the 3, §3.0d states the rule, §4.1 defers to it and carries the limb, and the frontmatter sentence now does both. No hit sits in a file this release left unchanged. Check 63 on the file: no FAIL or KNOWN row. `check-doc-links.py`: 0 findings |
| F-C | #9316 F-03 (comment 7269348539) | § Change Description → Outcome: the third and fourth sentences joined with a semicolon, so the Outcome reads 3 sentences against the protocol's 2–3. No fact removed; no other sub-section changed | 01b7a9ebb | Sentence split of the Outcome: 3 (control: the same split at the parent commit reads 4). `renumber-adr.py --stamp` dry run: 26 tokens across 8 files before the trim, after it, and after this block; the trim moved nothing, because the Outcome carries no stamp token. The W2 row's 25 stays as recorded. Stage 7 measured 26 at `8657a3833` (#9314 F-03, #9316 F-04), and 26 is Stage 12's expected `--stamp` count |
| F-D | #9314 F-02 (comment 7272780099) | The W1 `deploy.sh --check --warn` row and the W2 Count-vs-structure row now give the pre-existing Check 63 FAIL sites as six sites on four files this branch does not touch; the W2 row names the files and their lines. Every other clause of both rows is unchanged | 498b9b884 | `check-count-structure.py --output-format tsv` over the whole corpus at `8657a3833`: STALE 0, KNOWN 71, FAIL 6; the FAIL rows sit on 4 distinct files, none of them among the branch's 41 changed files (control: a changed file matched against the same list reads 1); its own CONTROL row PASS. A grep of this plan for the two stale wordings read 3 lines before and reads 1 after, the unrelated R1 risk row |

- **Plan verifier:** `verify-release-plan.sh --format=table` over this file: pass 13 · fail 0 · skip 5 · unrunnable 10 · error 0, over 28 records, with CIAC-1 and CIAC-4 PASS. Row for row, this matches Stage 7's read at `8657a3833`.
- **Links:** `check-doc-links.py` with the tracked base allowlist and `--require-targets`, and `check-release-links.py --check-anchors`, over the two files this iteration changed: 0 findings. This block adds no link.
- **Check 63 scope:** this plan sits under the frozen-artifact exemption, so Check 63 does not grade it. With the exemption lifted as a measurement aid, it shows one row, at the Agent-Editability read, which predates this iteration.
- **Close keywords:** `check-commit-close-keywords.py --base origin/main --head HEAD` before each push: CLEAN at every push.
- **Runtime suite:** both changed paths match the no-match row of the runtime-suite selection map, so `suite-skip`. The `test-run` event is the hub's to emit, as for W0 to W2.
- **Sync (C3):** N/A. Neither file has a deployed copy or feeds a skill package.

## Change Description

Authored by the final Engineering wave per `RELEASE_PROTOCOL.md` § Change Description Protocol, for the whole release: W0, W1 and W2. Distinct from the user-facing release note authored at Stage 13 Close.

### Outcome

The entity model can now say which organization owns every shared record. An Organization entity exists (entity 20, short code `ORG`); Person, System, Vendor, Portfolio and the non-entity shared pages carry the owner key `owner_org_id`, with Project carrying it only as a fallback; records anchored to a project inherit their owner and never carry a copy; and the schema states that every reference resolves inside its record's organization, with level 0 as the one sanctioned crossing and `neutral` given defined rules. The founding decision record states the partition and what it supersedes; the key is optional, so a single-organization install sees no change, and no reader of the key ships in this release.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #9280 | The founding decision record, `{{ADR:organization-boundary}}` (Proposed), with ADR-058's reciprocal partial-supersession edge, one ADR-179 back-link, and the concept page `docs/organizations.md` | DONE |
| #9281 | Organization is entity 20: its field schema, 11 V-rules, X-38 at BLOCK-WRITE with the bootstrap order, lifecycle block 6.20, chains 22–24, Vendor widened to external parties, and the roster re-frozen at 20 across every live count | DONE |
| #9282 | The owner key on the five adopters and the shared pages, the 20-entity ownership table, the crossing rule and the neutral rules (section 4.1), X-39 to X-45, the migration harness's `A` cells with CW-7 and CW-8, and the three entity templates | DONE |

### Key decisions

- **D-2:** keep the milestone whole at 28 raw / 36 effective points. The size cascade could not leave the change, since a count is a reference (§ Operator Decisions — rendered).
- **D-CR1:** one Related-ADRs line on ADR-179 and nothing else on that record.
- **D-CR2:** a superseded Organization is the same organization as the head of its supersession chain; organizations are counted by chain head.
- **D-CR3:** the derivation path is locked (CW-7, CW-8), X-38 blocks the write, `protection` may be empty for `self`, and an organization's record may cite a neutral record (N4). The fourth part was the operator's call against the hub's recommendation.
- **D-CR4:** CW-8 covers every field the owner is derived through, not only the two named anchors.
- **D-REC1:** the founding record records D-CR2 and D-CR3's neutral-citation choice in its resolutions block, below Decision items 1–14, which stay byte-identical to the card.
- **D-Version:** bump-class minor, provisional `v6.01`, binding at the Stage-12 atomic claim.

### Reversibility

**MODERATE — HIGH confidence.** Revert the release PR's merge commit: every edit is additive or count-only, the two rebuilt skill packages regenerate from the reverted sources, the founding record's number frees, and a claimed version tag is retained and recorded, never deleted.

### Downstream impact

- **Enables:** `organization-data-adopts-safely`, whose add-organization tool and migration harness are the writers the schema and lifecycle matrix now name, and the later milestones that read the key — the resolver, the write guard, protection generation and organization-tier selection.
- **Affected surfaces:** `core/schemas/entity-field-schemas.md` (sections 3.0d, 3.20 and 4.1; X-38 to X-45), `core/disciplines/project-entity-model.md`, `core/schemas/entity-field-lifecycle-matrix.md`, `core/schemas/frontmatter-schema.md`, `core/schemas/project-schema.md`, both entity-lifecycle protocols, `core/disciplines/knowledge-architecture.md`, `docs/organizations.md`, four operations templates, and the ppm-agent and health-check packages (count lines only).
- **Stage 12:** if the claimed version is not `v6.01`, rewrite `version:` in the four sidecars this release edits; run the post-stamp R6 check on the stamped founding record and ADR-058; write the bound record filename into #9280's Documentation Impact path before G-CL8.
- **Stage 13:** the founding record ratifies only if ADR-243 and ADR-172 read Accepted; otherwise it stays Proposed and the hold is recorded.
- **Carried:** a level-0 initiative's `sponsor` is a crossing at two or more organizations, so existing sponsor references move to `sponsor_external` in the keying run (design F-2); other entity-template key lines still carry inline comments the shared reader keeps in the value (design F-4, filed at Stage 9 only if it passes the filing threshold); the count-structure baseline row moves with the record if it is renumbered at merge.

### Cross-references

- Release plan: this file, top section
- Milestone: `organization-boundary-founded`
- User-facing release notes: the version-keyed note under `release/releases/notes/`, authored at Stage 13 Close per `release/references/standards/release-notes-standard.md`
