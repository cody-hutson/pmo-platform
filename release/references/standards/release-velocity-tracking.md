---
title: Release Velocity Tracking
purpose: K1 codified-knowledge standard defining how release velocity (planned-vs-delivered story points, files-changed, and the realized feature/debt/slack allocation mix) is measured, formatted, surfaced in RELEASE_LOG.md, and baselined for the PMO platform, and the schema and method of the per-release cost row the same tool writes
type: standard
parallel_to: deployment-cycle-time.md (the sibling visible-H4 measurement field; cycle-time measures GO-to-deploy latency, velocity measures release-bundle throughput — disjoint signals, co-resident block), decision-outcome-tracking.md (the additive-H4-field placement precedent this follows), bundle-composition-doctrine.md (owns the point scale + the round-half-up mode + the release-class capacity weights this instrument feeds), gate-evaluation-spec.md (the Layer 3 calibration surface; § 6 states why the capacity weights need more releases than its trigger)
reversibility: CHEAP (forward-only additive H4 field; pre-cutover releases lack the field and consumers treat as absent; the whole instrument reverts with one commit — no master-table schema change)
consumers: "release/governance/release-process.md Stage 13 § velocity-tracking convention; release/references/pipeline/stage-13-close.md Phase B (capture surface); release/references/pipeline/stage-12-execute.md Phase B5 (forward-note that velocity lands at Stage 13); release/references/how-to/hub-spoke-bridge.md Stage 13 chip pattern (spoke RELEASE_LOG-edit instruction); bundle-composition-doctrine.md § 3 Step 5 release-class capacity-weight recalibration (the heuristic half); release-planner Mode B (intended, not built: capacity calibration); automated-closeout.sh (RELEASE_LOG row-parser — invariant against this H4 field)"
version: v2.04
---

<!-- reference-durability: allow-version-ref -->
# Release Velocity Tracking

## 1. Purpose

Release velocity = the release pipeline's own throughput per release — how the platform builds itself. Three signals plus a join key:

1. **planned-vs-delivered story points** — the bundle scope committed at Stage 3 (planned) against the membership that actually shipped at Stage 13 (delivered), plus the delivered/planned ratio.
2. **files-changed** — the whole-release count of files the release PR touched.
3. **allocation actuals** — the realized feature / debt / protocol-slack point split of the delivered membership.
4. **Release Class** (the join key) — carried into the field so the recalibration can group releases by class without re-deriving it.

Prior to this standard, none of the three velocity signals existed as a machine-readable field. files-changed appeared only as inline narrative (`(+N/−M)`) inside the `**Files deployed:**` prose; planned-vs-delivered and the allocation mix were recorded nowhere — the 60/20/20 allocation *target* at Stage 3 Bundle had no measured *realized* counterpart. This standard codifies the field schema, the units, the RELEASE_LOG surfacing convention, the recalibration method and trigger, and the label→work-class map so the velocity signals are produced consistently per release and consumed deterministically by the release-class capacity-weight recalibration (the heuristic half of the calibration loop; see § 9).

**Scope:** release-bundle throughput, captured at Stage 13 close per release, derived from mechanical sources — `size:*` labels over the milestone membership, `git diff --shortstat` over the release range, the issue `type:`/`cluster:` labels, and the milestone's declared Release Class. Content-only / governance-only releases that carry no `size:*`-labelled membership record `Velocity: N/A` and are excluded from the calibration ratio.

**Out of scope:** managed-delivery-team capacity (available-hours, focus-factor, effective-capacity, the team-standing 60/20/20 split, the communication-overhead ceiling, onboarding ramp-down) — owned by the delivery-engine capacity model and estimation standards at the project-delivery altitude (see § 8 boundary clause); per-issue velocity (the field is release-level only); deployment cycle time (GO-to-deploy latency — the disjoint sibling field owned by the deployment-cycle-time standard).

## 2. What is measured

The `**Velocity:**` field carries five sub-signals plus a producing-tool marker:

| Sub-signal | Source | Format | Notes |
|---|---|---|---|
| **planned pts** | Sum of `size:*` → points over the **delivered** set PLUS every member dispositioned out of the bundle: those still on the milestone carrying a terminal not-delivered `status:` label, AND those `stage-13-close.md` Phase A2 removed from the milestone on the way out, recovered from their `demilestoned` timeline events | integer `<P> pts` | "Planned" = the bundle scope committed at Stage 3. Uses the EXISTING point scale (§ 3.1), not a new one. **The Phase-A2 recovery is not optional bookkeeping.** Phase A2 applies `status: deferred` *and then removes the milestone*, so a `gh issue list --milestone` read cannot see the deferred member at all — planned would silently shrink to equal delivered and the ratio would read `1.00` on every governed close, and a release that deferred work would pass as a full delivery in the § 9 recalibration. **Known bounds — the recovery is best-effort in BOTH directions.** The join is keyed on the milestone **title** (the `demilestoned` event payload carries no stable milestone id) and is **temporally unbounded** (any demilestone naming that title counts, whenever it happened). It therefore **under-reports** when a member demilestoned at Phase A2 is later re-bundled elsewhere — it loses its terminal label, leaves the scanned population, and is not recovered — and when the event's title no longer resolves to a live milestone, in which case the fixed-string join can never fire and a zero-recovery outcome is indistinguishable from "nothing to recover". It **over-reports** when a member was milestoned mid-release for provenance and demilestoned long *after* the release closed: nothing distinguishes that from a disposition at this release's Phase A2, so its points are returned to a bundle it was never committed to. `planned` is therefore **not a guaranteed bound in either direction**; closing both gaps needs the Stage-3 membership snapshot the platform does not yet take. **Reachability:** measured at a release's own Stage 13 the demilestone and the close are the same step, so the divergence is not reachable in practice — it bites on *recomputation of a historical row*, where the elapsed window admits later demilestones. |
| **delivered pts** | Sum of `size:*` → points over the milestone members that do **not** carry a terminal not-delivered `status:` label (`status: deferred`, `status: rejected`) | integer `<D> pts` | "Delivered" = membership that actually shipped. **The predicate reads labels, never issue close state.** Close state is bimodal on something no one controls: when the release PR's close keywords resolve at Stage 12 the members are already closed, and when they do not, the close-out's own remedy runs twenty phases after the measurement — booking `delivered 0 pts` on a release that shipped everything. Seven hot-ledger rows recorded exactly that before it was caught. Labels do not move between a `--no-merge` run, a dry run and an `--apply` run, which is what makes the figure order-independent. **The exclusion set is OPEN**, not closed: `label-taxonomy.md § Status Labels` calls its enumeration illustrative and defines the live set as the packs' union, so a deployment whose pack contributes another terminal status must register it in the producing tool's exclusion constant or those members count as delivered. |
| **ratio** | `delivered / planned`, 2-decimal, **round-half-up** (§ 3.2) | `(<D/P>)` | Shows which releases deferred work. It is not the recalibration's input (§ 9). |
| **files-changed** | `git diff --shortstat <merge-SHA>^..<merge-SHA>` files-touched count: what the release PR's merge brought onto `main`. `--base <ref>` sets another starting point | integer `<F>` | Promotes the inline `(+N/−M)` narrative to a structured field. Whole-release count (not per-skill). Divided by planned pts, it is the calibration ratio (§ 9). `N/A` when the merge SHA is unknown at capture time. |
| **allocation** | feature / debt / protocol-slack point split over the delivered membership, keyed off issue `type:`/`cluster:` labels per the § 4 map | `<feat>/<debt>/<slack> pts` | The **realized** counterpart to the 60/20/20 *target* at Stage 3 Bundle. "protocol-slack" is the protocol/process-improvement third of the 60/20/20 mix. The three buckets partition delivered points (they always sum to delivered). |
| **class** | the milestone's declared `## Release Class` H2 (the gate that guarantees the field is present) | one of `routine` / `novel` / `cross-cutting` / `hotfix` | Carried INTO the field so the recalibration can group releases by class without re-deriving it. This is the join key between the measurement half (this instrument) and the heuristic half (the capacity weights). |
| **mechanism** | literal `compute-release-velocity.sh` | suffix | Discoverability marker mirroring the cycle-time field's `mechanism:` convention; names the producing tool. |

## 3. Unit / Format

### 3.1 Point scale (reused, not redefined)

Story points use the platform's existing scale — `XS=1 / S=2 / M=4 / L=8 / XL=16` — defined at the bundle size-check (`bundle-composition-doctrine.md § 3 Step 5`). This standard does NOT redefine the scale; it reuses it verbatim so the planned side (Stage 3 bundle) and the delivered side are an apples-to-apples ratio. A `size:*` label outside the closed `XS/S/M/L/XL` set is a source-integrity violation (the producing tool exits non-zero; see § 7 FM3).

### 3.2 Rounding mode (round-half-up, taken by reference)

The delivered/planned ratio rounds **round-half-up** at the second decimal: a `.5` result rounds away from zero (e.g. `0.125 → 0.13`), NOT banker's round-half-to-even. This mode is NOT defined here — it is taken **by reference** from the single definitional home at `bundle-composition-doctrine.md § 3 Step 5 Risk-Weighting`, which pins round-half-up for `effective_pts` and directs every consumer — including "any velocity-instrument field that records the value" — to take the mode by reference and never re-derive it, so a producer and an enforcer cannot disagree at a half-integer boundary. The producing tool implements that one canonical mode; this standard cites it.

### 3.3 Field name + RELEASE_LOG surface

- **Field name:** `**Velocity:**` — TitleCase-bold, matching the established visible-H4 sibling-field convention (`**Cycle-Time:**`, `**Result:**`, `**Outcome:**`, `**Timestamp:**`).
- **Placement:** inside the visible-H4 `#### Deployment Log v<X.Y>` block, as a sibling structured field — NOT a main-table column. The master-table schema (`| Version | Milestone | Issues | Release PR | Merge SHA | Tag | State | Date |`) is untouched. This follows the additive-H4-field placement precedent the platform has already validated twice (the cycle-time field and the outcome field both landed this way; a main-table column was explicitly rejected as high-cost main-table churn).
- **Field position:** immediately AFTER `**Cycle-Time:**`. Both are machine-computed instrument fields; keeping them adjacent and before the `**Result:**`/`**Outcome:**` prose-and-enum fields matches the "instruments first, narrative and verdict last" reading order. The extended field-ordering convention is `… Timestamp → Cycle-Time → Velocity → Result → Outcome → Outcome rationale`.

**Default emit (non-N/A):**

```markdown
**Velocity:** planned <P> pts / delivered <D> pts (<ratio>); files-changed <F>; allocation <feat>/<debt>/<slack> pts (feature/debt/protocol-slack); class <release-class>; mechanism: compute-release-velocity.sh
```

Worked example (a release whose 24 planned points all shipped, 9 files touched, a debt+slack mix, novel class):

```markdown
**Velocity:** planned 24 pts / delivered 24 pts (1.00); files-changed 9; allocation 0/20/4 pts (feature/debt/protocol-slack); class novel; mechanism: compute-release-velocity.sh
```

**N/A emit (content-only release with no sized membership):**

```markdown
**Velocity:** N/A — no size:* labels on milestone membership (cannot derive points); files-changed <F> recorded; class <release-class> (excluded from calibration ratio)
```

Emit mechanism: the Stage 13 spoke invokes `compute-release-velocity.sh <version> --milestone <N> --merge-sha <SHA>` at the Stage 13 chore PR and embeds the returned value into the visible-H4 block. Per the chore-PR convention the field lands on main via the Stage 13 chore PR, never direct-to-main.

### 3.4 Machine-readable contract — what is NORMATIVE and what is INCIDENTAL

The default emit above is the **preferred rendering**. It is not, line for line, the machine contract. The distinction is load-bearing in both directions: a producer that satisfies only the prose renders a field no consumer can read, and a gate that asserts the prose verbatim reds rows that are entirely correct.

**The normative core is the grammar the shipped consumer actually parses.** That consumer is the velocity accessor in `core/skills/finops-usage-extractor/scripts/estimate-usage.sh`, which reads the `#### Deployment Log <version>` heading and the FIRST `**Velocity:**` line beneath it, and requires BOTH an unbolded `planned <N> pts` AND a `class <release-class>` to key the row. A line it cannot parse yields no entry at all — the release is excluded as *unkeyable*: the accessor's report counts it, and names it only under `--verbose`. The contract is therefore stated against that grammar rather than re-derived, so a producer and a gate cannot encode the same token shape twice and drift apart.

| # | Element | Status | Why |
|---|---|---|---|
| **N1** | The field line begins `**Velocity:**` at column 0, inside the `#### Deployment Log <version>` block, bounded by the next `#### ` heading or EOF | **NORMATIVE** | The consumer scopes by block and anchors on the line prefix. A field outside its block belongs to whichever release the parser was last inside. |
| **N2** | It is the FIRST `**Velocity:**` line in the block | **NORMATIVE** | The consumer takes the first and ignores the rest. A second line is dead text that reads as authoritative. |
| **N3** | A non-N/A field carries an unbolded `planned <N> pts` **and** a `class <release-class>` (lowercase, hyphens allowed) | **NORMATIVE** | Both are required to key the row. Either alone yields no entry. |
| **N4** | An N/A field begins `**Velocity:** N/A` | **NORMATIVE** | The explicit-N/A discipline of § 5. Distinguishes "no sized membership" from "nobody wrote the field". |
| **N5** | **No emphasis inside the numerals.** `planned 28 pts`, never `planned **28** pts` | **NORMATIVE** | The consumer matches `planned <digits> pts` as an unbroken token. Bolding the numeral splits it, and the row is dropped as unkeyable — while still reading perfectly to a human, which is exactly why this failed silently in the corpus before it was stated. The producing tool never bolds; the risk is a hand-authored or hand-edited field. |
| **N6** | The field's position is immediately after `**Cycle-Time:**` (§ 3.3), or immediately after the block heading when the block carries no `**Cycle-Time:**` field | **NORMATIVE for placement, not for parsing** | The consumer does not check position; the reading-order convention does. Stated so a producer has one rule rather than a choice. |
| **I1** | The `mechanism:` marker, in any form — `; mechanism: compute-release-velocity.sh`, `(mechanism: \`compute-release-velocity.sh <args>\`)`, or absent | **INCIDENTAL** | Discoverability prose. No consumer reads it, and the `**Velocity:**` lines in `RELEASE_LOG.md` plus its `RELEASE_LOG_ARCHIVE-*.md` segments **carry both marker forms, and some carry no marker at all**. A gate asserting any one form verbatim would therefore red correct rows. |
| **I2** | `files-changed <F>` | **INCIDENTAL** | Legitimately `N/A` whenever the merge SHA is unknown at capture time. The § 9 recipe leaves such a row out and counts it as not read. |
| **I3** | `allocation <f>/<d>/<s> pts (feature/debt/protocol-slack)` | **INCIDENTAL** | Recorded to compare the 60/20/20 target with what shipped. It is not an input to the capacity weights. A machine reader takes it from the tool's `--json` output, not from the prose field. |
| **I4** | The trailing narrative tail (a parenthetical reason on an N/A field, a note on the ratio) | **INCIDENTAL** | Human context. It must not interrupt an N3 token, which N5 already forbids. |

**How to use this split.** A producer emits the preferred rendering and self-asserts N1–N5 on the composed line *before* writing — an emit-time rejection is a loud failure, whereas an unparseable field is a permanent silent one. A gate asserts N1–N5 and nothing below the line; asserting I1–I4 measures fashion, not correctness. When the preferred rendering and the normative core disagree for a given row, the normative core governs and the row is correct.

**Basis discipline for any consumer or gate.** Deployment-Log narrative older than the release log's hot window is relocated into sibling `RELEASE_LOG_ARCHIVE-*.md` segments that keep the same heading and the same field lines. Anything reading the velocity field across releases MUST read the ledger **plus** those segments — the shipped consumer does — or its population shrinks silently every time the archival chore runs. Correspondingly, a field written for a release whose block body has been relocated belongs in the **segment that holds that block's `**Result:**` line**, not in the hot stub: a field in one file and the rest of its record in another satisfies N1–N5 and is still a broken record.

## 4. Allocation work-class map (the one new classification)

The allocation actuals require mapping each delivered issue's labels onto the three work-classes the 60/20/20 mix names. This map is the single genuinely-new classification this standard introduces; it is grounded in the category-label and cluster-label sets defined at the platform label taxonomy (`core/specs/label-taxonomy.md`).

| Signal tier | Resolves from | Work-class | 60/20/20 role |
|---|---|---|---|
| **T1** declared category / cluster | `enhancement` | **feature** | the ~60% feature third |
| **T1** declared category / cluster | `protocol`, `cluster: process-protocol`, `routing-rules`, `tracker-schema` | **protocol-slack** | the ~20% protocol/process third |
| **T1** declared category / cluster | `bug`, `structure`, `skill-update`, `documentation`, `cluster: architecture` | **debt** | the ~20% debt third |
| **T2** declared work-item kind | `type:<kind_id>` for any kind the **selected** pack set declares — corpus packs *and* the deployment's operator-local (K4) packs | **feature** | the ~60% feature third |
| **T3** stated default | anything else | **debt** | the ~20% debt third |

**Every T1 token above is a declared `[[labels]]` row in the selected pack set — that is a checkable property, not a convention.** Three tokens were retired from this map at the v4.x re-derivation because they were *phantom*: named by the map, present in no live label set and in no pack row, so their arms read as coverage while covering nothing. They were `type:feature`, `feature`, and `cluster: tech-debt`; the live `type:*` set has no `feature` member, and the live cluster set has no `tech-debt` member. Retiring `cluster: tech-debt` does not change any issue's class — a `cluster: tech-debt`-labelled issue still resolves **debt**, now at T3 rather than through a dead arm. The producing tool asserts every surviving T1 token against the corpus pack set in its self-test, so the class cannot silently return; § 13 **FM6** names the failure mode.

**T2 is derived at run time, never enumerated here.** The declared-kind set is resolved by `check-label-parity.py --list-declared-kinds` over the selected pack set — one resolver, shared with the label-parity gate, so the two instruments cannot disagree about what a declared kind is. A kind a deployment adds to its own pack therefore resolves with **no edit to this standard and no edit to the tool**; a `type:*`-shaped label that no selected pack declares resolves at T3, so the derivation is not over-broad. When the resolver is unavailable the tool announces a degraded measurement on stderr and falls back to T1 + T3 — it never silently drops the tier, because a dropped kind tier *under*-reports the feature bucket and reads as a healthier mix than the truth.

**Resolution precedence (a multi-labelled issue resolves to exactly one class): T1 → T2 → T3.** Within T1 the order is unchanged: an explicit **feature** signal wins; then a **protocol-slack** signal; then a **debt** signal. **Default = debt** — an un-feature, un-protocol delivered issue is treated as debt-paydown, never silently dropped, so the three buckets always partition the delivered points (they sum to delivered exactly). This default-to-debt rule is conservative (it never inflates the feature third) and keeps the allocation reproducible rather than ad-hoc.

**Why the kind tier sits BELOW the category tier and not inside it.** A `type:<kind_id>` whose name is co-extensive with a live category row is *the same assertion at two altitudes*, not two competing signals — `core/specs/label-taxonomy.md` § Work-Item-Kind Labels states the binding, and Rule 1 carries it as a structural exception. So the category altitude must resolve first, or the projection contradicts its own parent. Folded into the T1 feature arm instead, a kind signal would invert every bug on any deployment that declares a `bug` kind: `bug` + `type:bug` would resolve **feature**, because the feature signal wins precedence. Precedence alone does this work — no runtime read of the category facet is needed, because wherever a kind name collides with a category row that row is present on the issue and resolves at T1. Recorded as **ADR-173**.

**Why `improvement` is not itself a work-class signal.** `improvement` is the most common label on the backlog and it is deliberately absent from every tier above. It is **template provenance, not a content class**: `.github/ISSUE_TEMPLATE/improvement.yml` carries a *required* Category dropdown offering seven options — Skill Update, Protocol, Structure, Documentation, Enhancement, Tracker Schema, Routing Rules — and `Improvement` is **not among them**; the template applies no category label at submission, and Triage applies the chosen category at CER Resolve (`core/specs/label-taxonomy.md` Rule 1). An `improvement`-carrying issue therefore already declares its content class through a *different* label, and treating the provenance marker as a class would double-count. What the v3.100 reading actually exposed was the absent T2 tier, not an absent `improvement` arm: an `improvement`-labelled **story** now registers as feature allocation through `type:story`, and `improvement` alone still correctly resolves nothing.

## 5. N/A semantics

A release whose milestone membership carries **zero** `size:*` labels records `**Velocity:** N/A` — points cannot be derived. The release is excluded from the calibration ratio population (§ 6). A `files-changed` count is still recorded in the N/A field when the merge SHA is available, and the Release Class is still carried — only the points-derived signals collapse to N/A.

**Explicit-N/A discipline:** `Velocity: N/A` is not blank-fill. The field is present on every post-cutover visible-H4 Deployment Log block; the value is `N/A` (with parenthetical reason) when no sized membership exists. A row either carries the full field (post-cutover, sized) or carries `N/A` (post-cutover, unsized) or carries no field at all (pre-cutover, grandfathered) — never a partial field.

**Why N/A and not zero:** a content-only release genuinely has no story-point throughput to measure; recording it as `0 pts` would put a release with no planned points into the calibration ratio and bias the very weights it feeds (the same synthesized-data-biases-baseline trap the deployment-cycle-time standard names for synthesized timestamps). The recalibration (§ 9) reads only non-N/A fields, so N/A and grandfathered rows are simply absent from the population, never zero-valued.

## 6. Baseline / calibration trigger

Every release records its field. The capacity weights are looked at again only when a **look** is due, and § 9 says how a look is taken.

**A look is due when a `routine` release closes and the count of `routine` rows merged since 2026-10-22 is at least ten higher than at the last recorded look.** The § 9 recipe prints today's count, and each look's record holds its own, so no counter is kept. The first look recorded 0.

- **Why `routine`.** It is the reference in every comparison and the scarcest class. More rows of another class barely sharpen the test.
- **Why not more often.** One look moves some weight by chance about 8% of the time. Two independent looks raise that to 15%, and five to 34%. Looking after every release would repeat one test on nearly the same rows, and a lucky gap would move the weight again each time.
- **Why ten and not three.** The platform's other seeds are reviewed after three releases (`gate-evaluation-spec.md § Layer 3 Calibration`). A test cannot work on three: with three rows a side, the smallest p a shuffle of the median gap can return is 0.20.

The weights do not use `[calibration].releases_since_calibration`. That counter serves the seeds that keep the three-release review.

## 7. Computation tool

Reference implementation: `release/tools/compute-release-velocity.sh`.

**Form factor:** a thin wrapper mirroring the `compute-cycle-time.sh` form factor and exit-code contract. It is stdlib-only (PATH pinned to system tools per the bypass-mode-readiness portability tier), takes `<version> --milestone <N>`, and emits the field value sourcing (a) `size:*`-derived points from the milestone membership via `gh` issue labels, (b) files-changed via `git diff --shortstat <merge-SHA>^..<merge-SHA>`, or from `--base <ref>` when one is given, (c) the declared Release Class from the milestone description, (d) the allocation split from `type:`/`cluster:` labels via the § 4 map. It ships a `--self-test` (point scale, round-half-up, work-class precedence, allocation-partitions-delivered invariant; the delivery predicate — both directions, spaced-**and-cased** label match fidelity, exclusion-constant shape, close-state independence carrying the pre-fix close-state rule as a firing sensitivity arm, non-degeneracy, and the allocation partition across an exclusion; and the **Phase-A2 candidate-selection pass**, run offline on synthetic JSON with a firing control per filter and a vacuity control on its completion sentinel) and a `--json` detail mode. The self-test does **not** cover the recovery's `demilestoned` title join — that needs the events API.

**Cost note.** Recovering the Phase-A2 set costs one issue-events read per candidate, where candidates are the repo's terminal-status issues that carry a `size:*` label and are not already on the milestone — tens of issues, not a repo scan. The bound is the terminal-status population, so it does not grow with repository size.

**CLI:**

```bash
./compute-release-velocity.sh <version> --milestone <N> --merge-sha <SHA>   # the **Velocity:** field value
./compute-release-velocity.sh <version> --milestone <N> --json             # JSON of all signals
./compute-release-velocity.sh <version> --milestone <N> --cost-row --out-dir <dir>   # the per-release cost row (§ 7a)
./compute-release-velocity.sh <version> --milestone <N> --quality-share        # the quality-share reading (§ 7b)
./compute-release-velocity.sh <version> --quality-share --window-json <file>   # the same reading over a fixture window
./compute-release-velocity.sh --self-test                                  # validate logic, no network
```

**Exit codes:**
- `0` — success (a release may legitimately produce N/A — content-only release with no sized membership, or files-changed unknown at call time)
- `1` — invalid args / required input missing / `gh` unavailable when needed
- `2` — malformed source (a `size:` label outside the closed `XS..XL` set, or a milestone that does not resolve — source-integrity violation; escalate), **or an implausible measurement**: a non-zero `planned` against `delivered 0` over a non-empty sized membership. The tool refuses to emit that reading rather than writing it into a permanent ledger row. The guard runs *after* the unsized-membership N/A return, so a legitimate content-only release still records `N/A` at exit 0 and never trips it.

**Consumer obligation on exit 2.** A caller must NOT fold exit 2 into its "tool unavailable" degrade. Exit 1 means *we could not measure* and correctly degrades to the explicit `N/A` field; exit 2 means *we measured and the result is not fit to record*, and must surface as a failure. Recording a refusal as an `N/A` converts a loud stop into a clean-parsing permanent row — the same class of trade this instrument's own defect history is made of. `automated-closeout.sh` phase 6.6 implements the split, non-blocking under `--dry-run` and fatal at `--apply`.

**Manual-fill fallback:** if the tool cannot run at capture time (e.g. `gh` unavailable in the close worktree), the Stage 13 spoke MAY compute the three numbers by hand from the membership and embed them in the field — exactly as the cycle-time field degraded gracefully to manual `N/A` during its own instrumentation gap. The field and the convention bind either way.

## 7a. Per-release cost row

A measurement separate from the `**Velocity:**` field, written by the same tool in its `--cost-row` mode: **one JSON row per release** recording what the release cost — per-response token totals by stage × role × token type, the planned and delivered points of § 2's delivery predicate, and weekly points at both ends of the cost unit's bracket. It is not a sub-signal of the field (§ 2's anatomy is unchanged), and it never enters `RELEASE_LOG.md`.

- **Unit.** Weekly points of one account, as ADR-240 defines them. This standard restates none of the unit's values. Every weekly-point figure in the row comes from the FinOps measurement layer's single conversion, `core/skills/finops-usage-extractor/scripts/convert-usage.sh`, which reads the `[cost_unit]` numeric home. The row stores the values the conversion used, and its raw per-type totals re-express under any later calibration.
- **Producer and home.** `compute-release-velocity.sh <version> --milestone <N> --cost-row --out-dir <dir>` writes `<dir>/release-cost/<slug>.json`, rewritten atomically; a re-run replaces only that slug's row. The row is local operator data and is never committed: the producer refuses (exit 2) a home that sits inside a git repository and is not ignored there.
- **Compact output.** Stdout is exactly two lines: one summary line, which is derived-only (no session id, no per-cell figure, no `.md` path), and the row path. Only derived figures can cross to a public surface.

### 7a.1 Row schema — `record: "release-cost-row"`, `schema_version: "1.0.0"`

| Field | Meaning |
|---|---|
| `slug`, `version`, `milestone` | The milestone title (the row's key), the claimed version (`null` for a version-less release), and the milestone number |
| `measured_utc`, `since_utc` | When the row was measured, and the start of the discovery window (the milestone's creation unless overridden) |
| `hub_trees[]` | `{id, via, counted}` per hub file. `via` is `predicate` or `explicit`; `counted` is false for a resume copy the subset rule left out (§ 7a.2 step 3) |
| `points` | `{planned, delivered, ratio, na_reason, flag}` from § 2's predicate. An unsized membership gives `null` points with `na_reason`; a non-zero planned against zero delivered keeps its numbers and carries `flag` (the field refuses that reading; the row records it) |
| `store` | `{source, schema_version, generator_version}`; `source` is `fresh` (the default), `fallback-full-root` or `injected` |
| `cells[]` | One per stage × role: `{stage, role, sessions, responses, incomplete_responses, unevaluated_responses, lower_bound, tokens, by_model, weekly_points, per_model}` |
| `total` | The same shape over every counted session, without stage and role |
| `weekly_points` | The release total's pair — absent when the unit is unresolved |
| `unit` | `{state: "fetched", params, label, label_source}` verbatim from the conversion, or `{state: "not-run", cause}` |
| `coverage` | The measurement's honesty fields, § 7a.3 |

- **`stage`** is an integer 1–13 or `null`. **`role`** is one of `hub` · `chip` · `spoke` · `reviewer` · `workflow-agent` · `subagent-other`.
- **`tokens`** has the usage store's shape — `input`, `output` (thinking included; there is no separate thinking type), `cache_creation {total, ephemeral_1h, ephemeral_5m}` and `cache_read` — summed over the cell's sessions, each counted once per API response within one transcript file. **`responses`** sums the store's `turns`.
- **`by_model`** is the store's exact per-model split, summed. It keeps a row re-expressible when a model gains its own calibration.
- **`weekly_points`** is a pair keyed by bracket end: `{at_w_low, at_w_high}`. Each end uses its own cache-read weight and its own `K`. The two are two estimates, not a range: which is larger depends on the cell's mix, so a consumer must not sort them or read either as a lower bound.
- **`incomplete_responses` and `unevaluated_responses`** sum the store's two counts. A contributing record that lacks either makes that sum `null` — not evaluated, never `0`. **`lower_bound`** is `true` when either sum is above zero, `null` when either is not evaluated and neither is above zero, and `false` otherwise; the store schema's § Incomplete responses owns what the bound covers. A killed spoke contributes at most one incomplete final response.

### 7a.2 Method

1. **Discover.** A main session is a **hub** when a spawn it made — an `Agent`, `Task` or `spawn_task` tool call — carries `Milestone <slug>`, token-bounded, in its prompt or description; that phrase is the first line of the hub-spoke spoke template. Everything under the hub's `<stem>/subagents/` belongs to its tree by path. A **chip** is a main session whose whitespace-normalized first message equals the prompt of a tree hub's `spawn_task` call (the call returns no session id, so the join is by content); an orphan chip is one whose first message carries the predicate phrase. `--hub-session <stem>` adds a tree the predicate cannot see. The walk covers the project directories one level under the transcript root, skips symlinked directories and duplicate inodes, and reads no main file older than the window's start.
2. **Count.** Through the FinOps usage extractor over a **fresh scratch store**: a hard-link view of exactly the counted files, one directory per file so each store record joins on its file path rather than its stem, inside a run directory removed on exit. It never reads or writes the operator's live store. A file with an assistant line that yields no record is retried once, then counted as unextracted. `--store` injects a store instead, joined on its real layout (parent directory and file stem); a key two files share joins neither, and is counted. A store below schema `2.0.0` — one that counted per transcript line — is refused.
3. **Leave out resume copies.** A tree file whose message-id set is contained in another tree file's is a resume or fork copy and is not counted; its `subagents/` stay, by path. Of two files with equal sets, the first path is kept.
4. **Classify** each session; the first rule that hits wins.
   - **Stage:** `executing Stage N` in its first message; else `Stage N` in the linked spawn's description; else `Stage N` in the first 2,000 characters of its first message; else its chip root's stage; else `null`.
   - **Role:** a tree root is `hub` or `chip`. A nested file under `workflows/` is `workflow-agent`. One whose linked spawn description or first message carries the review persona header (an adversarial design review) is `reviewer`; the agent type is only a secondary signal, because reviews are spawned as general-purpose agents. One with a stage is `spoke`, and the rest is `subagent-other`.
   - **Hub cells carry no stage**: partitioning a hub's turns by stage needs a per-turn classifier the row does not have. `stage_basis` and `role_basis` count the sessions each rule classified, so content classification is never presented as exact.
5. **Convert** every cell and the total through the one conversion, in one call.
6. **Write** the row, then the two-line summary.

### 7a.3 Coverage — what a row can and cannot claim

| Field | Meaning |
|---|---|
| `measurement_state` | `fetched`, or `degraded` when any cause below holds. A consumer branches on it before reading any counter (review-discipline § 8, PV-7) |
| `degraded_causes[]` | `cross-file-shared-responses` · `unextracted-files` · `ambiguous-store-key` · `fallback-source` · `malformed-store-record` · `unit-unresolved` |
| `counting_scope` | `once per API response within one transcript file` |
| `cross_file_shared_responses`, `hub_files`, `sharing_hub_pairs`, `subset_files_excluded` | The row's own cross-file exposure, measured by message-id identity with no token arithmetic |
| `advisor_iterations` | `not counted`: usage carried only in advisor or fallback sub-call iterations is outside the store |
| `stage_basis`, `role_basis`, `chips {spawn_task_calls, joined, unjoined, orphan}` | How each session was classified, and the chip joins. An unjoined spawn is counted, never dropped |
| `symlink_aliases_skipped`, `unextracted_files`, `ambiguous_store_keys`, `malformed_store_records` | What discovery and the join skipped |
| `measurement_boundary` | Spend written after `measured_utc` — the rest of the close-out, the running hub — is outside the row, so a row measured at a release's own Stage 13 is a lower bound |
| `discovery` | The predicate phrase, the counts of files scanned and found, and digests of the discovered files' paths. No path is stored |

**The cross-file residual is bimodal, not an average.** Count-once holds within a transcript file: a response that a resumed or forked session copies into a second file is counted in each. On a single-hub tree the residual is **0**; on trees whose hub was resumed or forked it was measured at up to **28 %** of the tree's per-file mass (2026-11-05). The subset rule removes pure copies, and ids still shared after it make the row `degraded` with their count, so no reader applies a population average to one release.

**A re-run never shrinks a row.** A re-run whose discovered file set does not contain the stored row's is refused (exit 2) unless `--force` is passed. The transcripts a row is computed from age out locally, so a smaller later row cannot be rebuilt into the larger one.

### 7a.4 Exit codes (cost-row mode)

`0` written, `fetched` or `degraded` · `1` invalid args, a missing dependency (`gh`, `jq`, `python3`), or no `--out-dir` · `2` refused: a store below the minimum schema, a home inside a repository and not ignored there, zero trees discovered, or a shrinking re-run · `3` the extractor or the write failed, and no row was written · `4` written with the unit **unresolved**: the raw totals kept, `unit.state: "not-run"`, no weekly points, the row `degraded`.

### 7a.5 Cutover

The row is owed from its introducing release's own Stage 13 onward. Until the Stage-13 close-out carries a step that writes it, each release's hub writes its row at Stage 13 with an explicit `--out-dir` into the install-scoped telemetry home. Unlike § 10, the introducing release is **not** exempt: measuring itself is that release's purpose, and a row is a local record rather than a permanent ledger field, so the reflexive-loop reason for exempting the field does not apply.

**Runner:** NONE — a registered named gap in the gate-coverage register of `core/standards/gate-efficacy-standard.md`. Nothing executes the hub-written row above until the Stage-13 close-out carries its write step. Until then, the declared observable is the row file at `<home>/release-cost/<slug>.json` after a release's Stage 13, or the cost-row mode's summary line in that release's Stage-13 output; a release that closes with neither is the gap made visible, read by a reviewer, not a gate.

### 7a.6 Design artifact — the cost-row data flow

<!-- design-artifact: flow-class=data-flow; name=release-cost-row; depicts=release/tools/compute-release-velocity.sh,core/skills/finops-usage-extractor/scripts/convert-usage.sh,core/skills/finops-usage-extractor/scripts/extract-usage.sh -->

| Step | Producer | Artifact | Consumer |
|---|---|---|---|
| 1 discover | the velocity tool, `--cost-row` | the tree set: hub stems, nested files, joined chips, `via` | step 2 |
| 2 count | `extract-usage.sh` (a scratch `STORE` over a hard-link view) | a scratch store at schema `2.0.0` or later | step 3 |
| 3 classify | the velocity tool | cells (stage × role): per-type tokens, both response counts, `by_model` | step 4 |
| 4 convert | `convert-usage.sh`, reading `[cost_unit]` | the pairs `{at_w_low, at_w_high}` per cell and total, the values used, the calibration label | step 5 |
| 5 write | the velocity tool | `<home>/release-cost/<slug>.json` and one summary line | the consumers in § 11 |

## 7b. Quality-share reading

A measurement separate from the `**Velocity:**` field, written by the same tool in its `--quality-share` mode: the standing quality initiative's share of the items a window of closed releases shipped, judged against its band. It is a separate mode, not a sixth sub-signal, and the field and its consumers are untouched by it.

- **Where the numbers and the rule live.** The band's floor and ceiling, the window length, the aggregation it is judged on, the release the values were set at, and the counting rule's three labels are the `[quality_share_band]` section of the platform-config template. That section is their single home; this section names them by role and states none of them. A value the reading cannot resolve at either rung (the global template and the individual configuration), or one out of range, makes the reading `NOT-EVALUATED`, naming the field. No built-in value is substituted.
- **The release set.**
  - The closing release (`--milestone <N>`) is the row of `release/releases/RELEASE_LOG.md` whose Milestone cell is its title. It must carry exactly one merge SHA.
  - The window is the closing release and the `window_releases − 1` other log rows whose merge SHA is on the closing merge's first-parent history, nearest first.
  - On that history, from the closing merge back to the window's oldest member, every merge of a `release/<slug>` branch must be accounted for by a log row, by its merge SHA or by its pull-request number. Otherwise the reading is `NOT-EVALUATED`, naming the merge, never a window shifted past a release whose row has not landed. A release merged after the closing one is not on that history, so its row cannot enter the window.
  - Too few rows, a missing or ambiguous closing row, a shallow clone or an absent merge commit are each `NOT-EVALUATED`.
  - The table rows are read by their header names (`Milestone`, `Release PR`, `Merge SHA`), the rule the release-index projector follows. The release index is not read: its rows land at each release's close, after later releases may already have merged.
- **Per release.** An item carrying the scaffolding label is not an item of the release. Any other item is shipped when it carries no terminal not-delivered status label — the delivery predicate of § 2, read through the same constant — and counted when it is shipped and carries the counted label. The counted label must be namespaced (`prefix:value`). A shipped item carrying no label in that namespace is unlabelled: it stays in the denominator and is reported as its own count. A shipped item carrying the bug-type label and another label in that namespace is reported beside the share as bug-typed under another initiative. A membership read that returns its own limit is refused as possibly truncated.
- **Aggregates.**
  - **Pooled** = counted ÷ shipped across the window.
  - **Mean of shares** = the mean, over the releases that shipped at least one item, of each release's counted ÷ shipped.
  - A release that shipped nothing contributes to neither, and its row reads `n/a`. If no release in the window shipped anything, the reading is `NOT-EVALUATED`.
  - Both aggregates are always reported. The band is judged on the one `judged_on` names; the other triggers nothing.
- **Judgment.** In exact rational arithmetic: `BELOW-FLOOR` below the floor, `ABOVE-CEILING` above the ceiling, `IN-BAND` otherwise, so a share exactly at either edge is inside the band. Displayed percentages round half-up at one decimal (§ 3.2). The verdict is never taken from the displayed figure.
- **The record.** A `#### Quality-share record` heading and one fenced block: the verdict line (the judged aggregate, the band, the window, and that it is an advisory reading, not a close verdict); this release's line; the window line, which marks the judged aggregate; one line per release; the counting-rule line; the values line (the rung each value came from, the release they were set at, and how many releases have been measured against them toward the re-set); the source line (the log, the closing merge and the guard's counts) and the mechanism line. A `NOT-EVALUATED` record carries only its reason and the mechanism line. `--json` gives the same fields. Stage 13 Phase A14.2 writes the block into the release plan's Verification Evidence.
- **The counted label must exist.** A counted label the repository does not carry makes the reading `NOT-EVALUATED`; a renamed label would otherwise read 0% as a below-floor finding.
- **Offline input.** `--window-json <file>` supplies the window's memberships in place of the GitHub, log and git reads; the band's values still come from the configuration. The committed fixtures under `release/tools/tests/fixtures/quality-share/` are such files: one a step above the ceiling, one exactly at it.
- **Exit codes (quality-share mode).** `0` — a reading, inside the band or not. `1` — invalid arguments. `3` — `NOT-EVALUATED`: the record is still printed and names the reason.
- **Known bounds.**
  - Prior releases are re-read from live labels, so relabelling a past item moves later readings; each record freezes its own per-release lines, so a later read can be compared with them.
  - A release merged by squash, whose subject is not a branch merge, is not seen by the completeness guard.
  - The reads of the clone (shallow, an absent commit), the membership reads and the label check run only live, so the self-test does not reach them.
  - The live first-parent list reaches the quality-share step as one argument, so Linux's per-argument cap (`MAX_ARG_STRLEN`, 131,072 bytes) bounds it. Read on `main` at `d293361e`, the list was 106,502 bytes, 81.3% of the cap, and it grows about 470–524 bytes a release. A reading past the cap fails closed: exit 3, `NOT-EVALUATED` with the reason `the quality-share step window did not complete (no OK sentinel)`, which names no cause.
- **Why this mode lives here.** The share must use this tool's label-based delivery predicate, because at Stage 13 a milestone's members are not reliably closed yet, and the mode split keeps the field path unchanged. A dedicated tool would duplicate that predicate, and a close-class telemetry indicator would measure what a release contained in an instrument that measures how it closed.

## 8. Boundary statement (release-pipeline velocity ≠ delivery-team capacity)

RELEASE_LOG velocity (this instrument) measures the **release pipeline's own throughput** — how the platform builds itself: story points planned-vs-delivered per release, files changed, and the realized feature/debt/slack mix of a release bundle. It is **NOT** a managed-delivery-team capacity model.

Delivery-team capacity — available-hours → effective capacity, the communication-overhead ceiling, onboarding ramp-down, the **team-standing** 60/20/20 allocation, focus-factor — is owned by `operations/skills/delivery-engine/references/capacity-model.md` and `operations/skills/delivery-engine/references/estimation-standards.md` at the project-delivery altitude. The two never share a value; this instrument does NOT read focus-factor, effective-capacity, or sprint-velocity history.

The two `60/20/20` allocations are disjoint concepts that share digits, already disambiguated in-corpus: the capacity-model standard's own disambiguation note distinguishes the **team-standing** 60/20/20 (its concern) from the **release-bundle** 60/20/20 used at Stage 3 Bundle ("Different concept, same digits"). This instrument's `allocation` signal measures the **release-bundle** mix — the same side of that boundary the release-class capacity weights operate on — not the team-standing split. Zero duplication: this instrument introduces structured *records* of release-pipeline throughput; the capacity model models *human-team* capacity.

## 9. Recalibration linkage (the heuristic half)

This standard is the **measurement half** of one calibration loop. The **heuristic half** is the release-class capacity weights: `bundle-composition-doctrine.md § 3 Step 5` says what they encode, and `platform-config.toml.template` holds the numbers. This section owns how they recalibrate.

**The calibration ratio is files changed per planned point.** Delivered over planned is not the input. It reads 1.00 unless a release defers work, so it measures deferral and would pull every weight to about 1.0.

**The method:**

1. **Rows.** Take each release whose field gives planned points, delivered points, files changed and class, and which delivered every point it planned. Count the rows that could not be read, and say what was missing.
2. **One rubric.** Since 2026-10-22 a point counts the surfaces a change touches. Never pool rows from the two sides of that date: the classes are spread unevenly across it, so a pooled test reads the change of rubric as a difference between classes. The merge date stands in for the sizing date. Rows from before it were judged once, in the first look below. Only rows from that date on can move a weight.
3. **Ratio.** Divide each class's median by `routine`'s median. `routine` stays at 1.0.
4. **Floor.** Test a class only when it and `routine` each have ten rows. Until then its weight stands.
5. **Noise test.** Shuffle the labels of the class and `routine`, and count how often the gap between their medians is at least as large as the real one. The weight moves only when that share, p, is 0.05 or less.
6. **Step.** Move the weight toward its ratio by at most 0.05 per look, rounded half up to two decimals. Make the move only if it also appears with the deferral rows included.
7. **Controls.** Record three with every look: a single-class population moves nothing, a planted threefold effect moves every tested weight, and shuffled labels move a weight in no more than 15% of runs (about 8% is usual). If one fails, the look moves nothing.

**`hotfix` stays at its seed until ten `hotfix` releases have closed since 2026-10-22.** The floor in item 4 then lets the next look test it.

**The recipe.** Run it from the repository root with `python3`. It needs only the standard library. The field has two spellings: `planned N pts / delivered M pts`, and an older `M pts delivered (planned N; ratio R)`. Some rows put the numerals in bold. The recipe reads all of these. It prints the three groups `since`, `before` and `pooled`; only `since` can move a weight, and the other two are for comparison.

```python
import glob, random, re
from math import floor
from statistics import median

RUBRIC = "2026-10-22"  # a release merged from this date on is sized on the current point rubric
random.seed(419)
config = open("core/config/platform-config.toml.template", encoding="utf-8").read()
table = re.search(r"^release_class_capacity_weights = \{(.*)\}", config, re.M)[1]
WEIGHT = {c: float(w) for c, w in re.findall(r"([\w-]+) = ([\d.]+)", table)}
log = open("release/releases/RELEASE_LOG.md", encoding="utf-8").read()
MERGED = dict(re.findall(r"^\| (\S+) .*\| (\d{4}-\d\d-\d\d) \|$", log, re.M))
PART = {"planned": r"planned (\d+)", "delivered": r"delivered (\d+) pts|(\d+) pts delivered",
        "files": r"files-changed (\d+)", "class": r"class `?(routine|novel|cross-cutting|hotfix)\b"}

rows, unread = [], {}
for name in sorted(glob.glob("release/releases/RELEASE_LOG*.md")):
    for line in open(name, encoding="utf-8"):
        if line.startswith("#### Deployment Log "):
            release = line.split()[3]
        elif line.startswith("**Velocity:**"):
            text = line.replace("*", "")
            got = {k: next(filter(None, m.groups())) for k, p in PART.items() if (m := re.search(p, text))}
            got.update({"merge date": MERGED[release]} if release in MERGED else {})
            missing = "N/A" if "Velocity: N/A" in text else next((k for k in (*PART, "merge date") if k not in got), None)
            if missing:
                unread[missing] = unread.get(missing, 0) + 1
            else:
                rows.append((got["class"], int(got["files"]) / int(got["planned"]),
                             got["planned"] == got["delivered"], got["merge date"]))
print("rows read:", len(rows), "| not read, by first missing part:", unread)

def look(pairs, runs=10000):
    ratio = {c: [r for k, r in pairs if k == c] for c in WEIGHT}
    base, weight, p = ratio["routine"], dict(WEIGHT), {}
    for c in WEIGHT:
        if c == "routine" or min(len(base), len(ratio[c])) < 10:
            continue
        pool, size, hits = base + ratio[c], len(base), 0
        gap = abs(median(ratio[c]) - median(base))
        for _ in range(runs):
            random.shuffle(pool)
            hits += abs(median(pool[size:]) - median(pool[:size])) >= gap
        p[c] = hits / runs
        if p[c] <= 0.05:
            step = max(-0.05, min(0.05, median(ratio[c]) / median(base) - WEIGHT[c]))
            weight[c] = floor(100 * (WEIGHT[c] + step) + 0.5 + 1e-9) / 100
    return "weights", weight, "p", p, "rows and median", {c: (len(r), round(median(r), 2)) for c, r in ratio.items() if r}

for era, keep in (("since", lambda d: d >= RUBRIC), ("before", lambda d: d < RUBRIC), ("pooled", lambda d: True)):
    full = [(c, r) for c, r, whole, d in rows if whole and keep(d)]
    routine = sum(c == "routine" for c, _ in full)
    print(f"\n{era}: {routine} routine rows")
    print("  deferral rows out:", *look(full))
    print("  deferral rows in: ", *look([(c, r) for c, r, _, d in rows if keep(d)]))
    if routine < 10:
        print("  fewer than ten routine rows: every weight stands, and no control can run")
        continue
    print("  single-class:     ", look([("novel", r) for _, r in full])[1])
    print("  planted effect:   ", look([(c, r if c == "routine" else 3 * r) for c, r in full])[1])
    label, moved = [c for c, _ in full], 0
    for _ in range(500):
        random.shuffle(label)
        moved += look([(c, r) for c, (_, r) in zip(label, full)], 200)[1] != WEIGHT
    print("  shuffled labels:   a weight moves in", moved, "of 500 runs")
```

**First look, 2026-12-22: no weight moves.** Figures run `routine` / `novel` / `cross-cutting` / `hotfix`.

| Rows merged | Count | Medians, deferral rows out | Medians, deferral rows in | p for `novel` and `cross-cutting` | Controls |
|---|---|---|---|---|---|
| Before 2026-10-22 | 13 / 49 / 26 / 2 | 1.12 / 1.42 / 1.23 / 1.73 | 1.17 / 1.42 / 1.23 / 1.73 | 0.29 and 0.72 | Single-class: nothing moves. Planted effect: both weights move by 0.05. Shuffled labels: a weight moves in 7% of runs |
| Since 2026-10-22 | 0 / 22 / 11 / 2 | none / 1.50 / 1.73 / 3.25 | the same | no test, for want of `routine` rows | cannot run |

**What the record can and cannot say.**

- It does not confirm the seeds. It only fails to overturn them.
- Files changed per planned point is the only measure found that ranks `routine`, `novel` and `cross-cutting` as the seeds do, and it does so only when the two rubrics are pooled. Repair commits, elapsed time and token usage per point each read `routine` as the heaviest.
- The test is weak at this size. An effect as large as the pooled one would be caught at most one time in five. Catching it four times in five takes about fifty `routine` releases.
- Under the current rubric a point is itself a count of surfaces, so the ratio also carries sizing error.
- Padding a release with files raises its ratio, and one mass sweep can skew a release. The median and the step limit bound both.

**Cost per planned point is a candidate, not the successor.** Once cost rows (§ 7a) exist for ten releases of `routine` and of another class, it is judged by the same noise test. Usage per point, read back for past releases, did not separate the classes.

**Runner:** the Stage 13 spoke, in Phase B-velocity of `stage-13-close.md`, whenever the closing release's class is `routine`. It records a due look in the release plan's Verification Evidence, and a weight that moves is filed as a work item. The close never edits a weight.

The field also informs the Stage 3 capacity heuristics and the review of the point band, which keep their own triggers.

## 10. Cutover / grandfather

**GRANDFATHER. No backfill.** Pre-cutover Deployment Log blocks carry **no** `**Velocity:**` field. The field is present **going-forward only**, on releases entering Stage 13 strictly AFTER this field's introducing-release merge SHA. **The introducing release itself is exempt** (reflexive-pipeline-loop discipline — a release shipping the velocity convention does not retroactively self-instrument).

This matches how the two sibling visible-H4 fields grandfathered (the cycle-time field is "Pre-cutover releases: exempt. No backfill"; the outcome field surveyed the pre-cutover blocks and added forward-only). **Why grandfather, not backfill:** the planned-vs-delivered ratio requires the Stage-3-commit membership snapshot AND the Stage-13-closed membership — for closed historical releases the planned-vs-delivered distinction is not reliably reconstructable (issues were re-milestoned and re-versioned across the repository's version lineage), so a backfilled ratio would be synthesized, not measured, biasing the very calibration baseline it feeds. Grandfathering is also the platform's established convention for pre-convention artifacts. The recalibration (§ 9) reads only non-N/A post-cutover fields, so grandfathered rows are simply absent from the population, never zero-valued.

## 11. Consumers

| Consumer | Role |
|---|---|
| `release/references/pipeline/stage-13-close.md` Phase B | Capture surface — the Stage 13 chore PR embeds the `**Velocity:**` field (via the tool, or manual-fill) in the same commit that transitions the row `DEPLOYED → VERIFIED` and adds `**Outcome:**` |
| `release/references/pipeline/stage-12-execute.md` Phase B5 | Forward-note only — the Stage-12 emit template stays cycle-time-only; the velocity field is appended at Stage 13 (mirrors how the outcome field is a Stage-13 addition to the same block) |
| `release/governance/release-process.md` Stage 13 | Documents the velocity-tracking convention (what is captured, when, how it feeds recalibration) — cites this standard by role; does NOT restate the field anatomy |
| `release/references/how-to/hub-spoke-bridge.md` Stage 13 chip pattern | The Stage-13 spoke's RELEASE_LOG-edit instruction carries the `**Velocity:**` field so spawned spokes emit it |
| `bundle-composition-doctrine.md § 3 Step 5` release-class capacity weights | The heuristic half — recalibrated from files changed per planned point, class by class, when a look is due (§ 6, § 9) |
| `release-planner` Mode B (durable release plan authoring) | Intended, not built: read velocity data for capacity calibration. The planner's instructions do not name this field; the recalibration look in § 9 is what reads it today |
| `automated-closeout.sh` (RELEASE_LOG row-parser) | Invariant against this field — its row-parsers anchor on master-table rows (`^| v<X.Y>`); the `**Velocity:**` H4 field line is structurally invisible to them (no master-table change; see § 12) |
| The token-efficiency outcome check's baseline | Intended, not built: read per-release cost rows (§ 7a) as its measured baseline — shares at each bracket end, after branching on `measurement_state` |
| The weekly-allowance axis of the quota budget | Intended, not built: read a row's weekly points as measured draw per release, in the cost unit |
| Release-class capacity calibration and bundle planning | May read measured cost per planned point (the row's weekly points over its raw planned points). For the capacity weights it is a candidate, judged by § 9's noise test once enough rows exist |
| The model-use policy record | Intended, not built: read the rows' per-model split (`by_model`) as cost evidence for a model choice |
| `release/references/pipeline/stage-13-close.md` Phase A14.2 | Capture surface for the quality-share reading (§ 7b) — the Stage 13 spoke writes the printed record into the release plan's Verification Evidence |

## 12. Parser-safety invariant

The `**Velocity:**` field lives in the `#### Deployment Log v<X.Y>` visible-H4 block, NOT in the master table. Every RELEASE_LOG row-parser anchors exclusively on master-table rows that begin with a pipe (`^| v<X.Y>`): the close-out tool's row locator and milestone-slug/state extractors operate only on the matched table row, and the corpus-completeness deploy-check enumerates only pipe-leading version rows (reading fields by position). A line beginning `**Velocity:**` does not start with `|`, so it matches none of those anchors and shifts no positional field index. No row-parser change and no deploy-check change is required; the master-table schema is untouched. The sibling `**Cycle-Time:**` and `**Outcome:**` fields have co-resided in the same block across the full release history with all row-parsers green — `**Velocity:**` is the third sibling in a proven-safe container.

## 13. Failure modes

Per `core/standards/failure-mode-standard.md`, every K1 standard documents ≥ 3 domain-specific "do NOT do X when Y, because Z" scenarios distinct from platform-wide guardrails. Each entry uses the 5-field schema (Signature / Conditional / Root cause / Mitigation / Principal-vs-junior response) and carries one of 5 category tags (TRIG / INPUT / PROC / OUT / HAND).

| # | Tag | Signature | Conditional | Root cause | Mitigation | Principal-vs-junior response |
|---|---|---|---|---|---|---|
| FM1 | **INPUT** | Backfilling a synthesized planned-vs-delivered ratio onto a historical release | When a pre-cutover release lacks the `**Velocity:**` field, do NOT reconstruct a planned-vs-delivered ratio from the current closed membership — emit nothing (grandfather) rather than a synthesized value | Convenience pressure: "the release closed cleanly, surely we can compute its velocity from the issues it shipped." But historical issues were re-milestoned and re-versioned across the repository lineage, so the Stage-3-commit planned snapshot is not reliably reconstructable — a synthesized ratio biases the calibration baseline it feeds | § 10 directs forward-only grandfathering; § 5 and § 9 read only non-N/A post-cutover fields; the planned figure is computed at the release's own Stage 13, never reconstructed for an older release | Principal: leaves the pre-cutover block field-less; the calibration population simply starts at the first post-cutover release. Junior: scrapes the closed membership and back-computes a ratio → injects a synthesized value that drags the per-class baseline and corrupts the weight recalibration |
| FM2 | **PROC** | Counting N/A (content-only) releases as zero in the calibration ratio | When computing the per-class calibration ratio (§ 9), do NOT count `Velocity: N/A` releases as `0 pts` or `0.00` ratio — they are excluded by § 5 design | "Just average the last N releases' ratios" shortcut: a content-only release has no story-point throughput; treating its N/A as zero crushes the median and biases the weights toward over-estimation | § 5 records N/A explicitly (not blank, not zero); § 9 reads only non-N/A fields; the producing tool emits the N/A field with a parenthetical reason and exit 0 | Principal: filters to non-N/A fields before computing the per-class ratio; documents the exclusion. Junior: takes the last-N rows blindly, includes N/A as zero → the calibration ratio drifts on every content-only release |
| FM3 | **PROC** | Deriving the allocation split from an out-of-set or unmapped label | When a delivered issue carries a `size:` label outside the closed `XS/S/M/L/XL` set, do NOT coerce it to a nearest bucket; and when an issue's labels reach no § 4 T1 or T2 signal, do NOT drop its points — resolve it at **T3**, the stated default, to debt | A size value the scale does not define is a source-integrity problem (a typo or a non-canonical label), not a rounding case; silently coercing it produces a wrong points total. Dropping an unmapped issue's points breaks the partition invariant (the three buckets no longer sum to delivered) | § 3.1 treats an out-of-set size as a tool-level exit-2 source-integrity violation; § 4 makes debt the explicit default so every delivered issue lands in exactly one bucket and the buckets always sum to delivered | Principal: on an out-of-set size, halts and surfaces the label for correction (exit 2); on an unmapped issue, lands it in debt per the default rule. Junior: coerces the odd size to "closest" → wrong total; or skips the unmapped issue → allocation under-counts and the partition invariant silently breaks |
| FM4 | **OUT** | Committing the velocity field direct-to-main, or at Stage 12 | When adding the `**Velocity:**` field, do NOT commit the visible-H4 edit directly to main, and do NOT emit it at Stage 12 — it lands via the Stage 13 chore PR | Direct-to-main is prohibited regardless of edit size (the git-workflow "What NOT To Do" rule does not exempt metadata edits). The field is a Stage-13 field because that is where the *disposition* is final: Phase A2 applies the terminal `status:` labels the delivery predicate reads, so a Stage-12 emit would measure a bundle nobody had dispositioned yet | § 3.3 + § 11 land the field at the Stage 13 chore PR (same commit as the `DEPLOYED → VERIFIED` transition and the outcome field); the Stage-12 emit template stays cycle-time-only with a forward-note | Principal: appends the field in the Stage 13 chore PR, after Phase A2 has dispositioned the membership. Junior: emits velocity at Stage 12, before any deferred member has been marked → records a ratio against an undispositioned bundle that the recalibration then reads as real |
| FM5 | **PROC** | Waiting for member closure before measuring `delivered` | Do NOT try to make `delivered` authoritative by moving the measurement after member close, and do NOT gate it on close state — the field lands in the Stage-13 chore PR, which the sequencing invariant requires to merge BEFORE milestone close, so "after the members close" is a point this field can never be written from | The reading is intuitive and wrong: "delivered means shipped, shipped means closed, so wait for the closes." Three constraints make it unsatisfiable together — the field lands in the chore PR (§ 3.3 / § 11), the chore PR lands before milestone close (`stage-13-close.md` § Phase C sequencing), and member close is at or after that. The historical fix attempts went the other way and produced the seven zero-delivered rows | § 2 defines `delivered` on a LABEL predicate that is invariant across the close, so the measurement is valid at any point after Phase A2 and identical under `--no-merge`, `--dry-run` and `--apply` | Principal: picks evidence that does not move across the close, then measures whenever it is convenient. Junior: chases the ordering — moves the dispatch point, or adds a retry — and ships a field whose value depends on whether GitHub's auto-close happened to fire |
| FM6 | **PROC** | Mapping a work-class signal to a token that is not a declared pack row | When adding or retaining a token in the § 4 T1 tier, do NOT keep an arm naming a label that does not exist in the selected pack set — confirm the token is a declared `[[labels]]` row first, and retire it if it is not | The map is hand-maintained while the label set is pack-declared, so the two drift independently. A retired or never-existing label leaves a **dead arm that reads as coverage**: the map looks like it handles the case, the arm can never fire, and the issues it was supposed to catch fall silently to the default. The failure has no signal of its own — a dead arm produces no error, only a quieter bucket — which is why three phantom tokens survived here across the full pre-`v4.x` ledger | § 4 states the declared-row property as checkable rather than conventional; the producing tool's self-test asserts **every** surviving T1 token against the corpus pack set, with a firing control on a known-retired token, so a phantom arm is a pre-merge failure rather than a silent drift. T2 sidesteps the class entirely by deriving from the pack source at run time instead of enumerating | Principal: removes the dead arm and adds the assertion that keeps it dead, then checks whether the *value* changed (a phantom whose issues still reach the same class via the default is a cleanup; one whose issues change class is a measurement correction that must be stated). Junior: reads the dead arm as evidence the label exists, adds the missing label beside it, and grows the enumeration — converting a documentation defect into a live taxonomy defect |
| FM7 | **INPUT** | A symlink alias double-counts a release's tree | When walking the transcript root for a release's cost row, do NOT follow a symlinked project directory or count a file whose inode was already seen — the alias reaches the same files under a second path | A real install's transcript root carries a symlinked project directory aliasing hundreds of files; a walk that followed it counted one release's hub twice, every response shared and one inode behind both paths. Nothing in the counts looks wrong: the release simply reads at twice its cost | § 7a.2 step 1: the walk skips symlinked directories and deduplicates by device and inode — the usage extractor's own walk semantics — and the row records what it skipped; a self-test arm plants an alias and asserts the tree count is unchanged | Principal: walks the way the extractor walks and counts the aliases it skipped. Junior: uses a recursive walk that follows links and reports the release at double its cost |
| FM8 | **OUT** | A resumed or forked hub's figures read as exact | When a cost row's hub files share message ids, do NOT quote its hub cells or total as exact — a response a resumed or forked session copied into a second file is counted once per file | Count-once holds within a transcript file only. The residual is 0 on a single-hub tree and was measured at up to 28 % on resumed trees, so a population average describes no single row, and a reader holding the average cannot tell which case a row is | § 7a.2 step 3 removes pure copies; ids still shared mark the row `degraded` with their count and the sharing pairs (§ 7a.3); a consumer branches on `measurement_state` before reading a counter | Principal: reads `measurement_state` and the shared count before quoting a figure, and states the residual for that row. Junior: quotes the total and cites the population average as its error bar |
| FM9 | **INPUT** | Per-line or harness totals enter a cost row | When computing a release's cost, do NOT sum usage per transcript line, read a store below schema `2.0.0`, or read a harness per-spawn token total — the first two inflate the figures, and the third is final context, not consumption | Three unit errors the cost unit's record names, each large enough to reverse a conclusion. The harness total sits in the very tool result the row reads to link a spawn to its transcript, so it is one field away from being read | § 7a.2: tokens come only from the extractor's per-response records; a store below the minimum schema is refused; the spawn link reads the agent id and nothing else; a self-test arm plants a decoy harness total and asserts it is unused | Principal: reads usage from one per-response reducer and refuses anything older. Junior: adds up the per-spawn totals the harness already reports — two orders of magnitude off |

## 14. Cross-references

| Surface | Reference | Role |
|---|---|---|
| Sibling visible-H4 field | `deployment-cycle-time.md` | The disjoint sibling instrument (GO-to-deploy latency); this standard mirrors its section structure, N/A discipline, grandfather policy, and failure-mode shape |
| Field-placement precedent | `decision-outcome-tracking.md` | The additive-H4-field-not-main-table-column precedent + the field-ordering convention this field extends |
| Point scale + rounding mode + recalibration consumer | `bundle-composition-doctrine.md § 3 Step 5` | Owns the `XS=1..XL=16` scale (reused), the round-half-up definitional home (taken by reference), and the release-class capacity weights (the heuristic half) |
| Capacity weights config home | `core/config/platform-config.toml.template` `[bundling].release_class_capacity_weights` | The single numeric home for the weights |
| Calibration threshold | `gate-evaluation-spec.md § Layer 3 Calibration` | The three-release review of the platform's other seeds; § 6 states why the capacity weights need ten `routine` releases |
| Decision record | ADR-252 | Why the input is files changed per planned point, and why a noise test gates every move |
| Stage 3 allocation target | `release/references/pipeline/stage-03-bundle.md` A4 | The 60/20/20 *target* this instrument's allocation signal measures the *realized* counterpart of |
| Label taxonomy | `core/specs/label-taxonomy.md` | The category-label + cluster-label sets the § 4 work-class map is grounded in |
| Capture surface | `release/references/pipeline/stage-13-close.md` Phase B | Where the field is embedded (Stage 13 chore PR) |
| Stage-12 forward-note | `release/references/pipeline/stage-12-execute.md` Phase B5 | Records that velocity is a Stage-13 field |
| Convention documentation | `release/governance/release-process.md` Stage 13 | Documents what/when/how the field feeds recalibration |
| Chip pattern | `release/references/how-to/hub-spoke-bridge.md` Stage 13 chip | Carries the field into the spawned Stage-13 spoke's instruction |
| Delivery-team boundary | `operations/skills/delivery-engine/references/capacity-model.md` + `estimation-standards.md` | The project-delivery-altitude capacity model this instrument is explicitly NOT (§ 8) |
| Chore-PR convention | `release/governance/release-process.md` Stage 13 § chore-PR mechanism | All RELEASE_LOG velocity edits land via chore PR, never direct-to-main |
| Failure-mode schema | `core/standards/failure-mode-standard.md` | 5-field schema + 5 category tags |
| K1 placement | `core/disciplines/knowledge-architecture.md § 3` | K1 standards live at the standards set |

## Version History

Tracked in git history.
