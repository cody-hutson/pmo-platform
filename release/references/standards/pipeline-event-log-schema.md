---
title: Pipeline Event Log Schema
purpose: Unified 10-field schema and 12 event-type enum for the additive append-only audit-trail capture surface at `<OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/pipeline-event-log.md`
applies_to: hub-spoke-bridge.md, release-personas.md (Stages 2-13), pipeline/stage-{02..09,12,13}.md §11, skills release-planner / release-executor / pmo-principal-engineer
parallel_to: gate-evaluation-spec.md (calibration-data surface), handoff-coordinator-spec.md (iteration-log surface), decision-discipline.md § 4 (observation surface)
source: Stage 5 Solutioning + Collective Review scope-lock APPROVED 2026-05-16
framework_version_anchor: "v11.07a"
---
<!-- reference-durability: allow-link -->

# Pipeline Event Log Schema

> **Status:** Active (schema is published; capture begins one release after schema publication per § Cutover).

## 1. Purpose

Define the unified schema for `<OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/pipeline-event-log.md` — an additive, append-only event stream that captures decisions, escalations, self-repairs, gate outcomes, and other auditable events during automated pipeline execution.

The schema is the SOURCE OF TRUTH for pipeline events. Four existing audit surfaces continue as TYPED PROJECTIONS (read-models) of the same underlying behavior:

| Existing surface | Projection role | Authority preserved |
|---|---|---|
| `<OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/calibration-data.md` | gate-outcome view | gate-evaluation-spec.md path writes; pipeline-event-log carries `projects_to:` pointer |
| `<OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/iteration-log.md` | iteration view | handoff-coordinator writes; pipeline-event-log carries `projects_to:` pointer |
| The observation log (user auto-memory store) | operator-correction view | operator-write-only per [decision-discipline.md § 4.1 D-5](../../../core/disciplines/decision-discipline.md); pipeline-event-log REFERENCES by (date, domain, theme), never duplicates |
| Release-synthesizer Stage 13 self-learning | release-synthesis view | pipeline-event-log emits one `event_type=release-synthesis` row per release; the release-synthesizer JOINs against those rows. See § 11 for the synthesizer contract. |

Additive design (NOT retrofit) preserves author-authority across the 4 existing surfaces while filling the gap in events not previously captured anywhere.

## 2. Schema — 10 fields

The `pipeline-event-log.md` body is a markdown table. Header:

```markdown
| ts_iso | version | stage | event_type | event_subtype | actor | subject | reversibility | outcome | payload |
|---|---|---|---|---|---|---|---|---|---|
```

| # | Field | Type | Domain | Example |
|---|---|---|---|---|
| 1 | `ts_iso` | ISO8601 UTC timestamp | event time | `2026-05-15T14:22:01Z` |
| 2 | `version` | string | release join key — the Milestone SLUG (§ 2a) | `version-binding-lifecycle` |
| 3 | `stage` | int 1..13 | pipeline stage number | `5` |
| 4 | `event_type` | enum (see § 3) | top-level event category | `decision` |
| 5 | `event_subtype` | enum scoped to event_type (see § 3) | refinement of event_type | `scope-lock` |
| 6 | `actor` | enum: `hub` / `spoke:#N` / `operator` / `skill:NAME` | who emitted the event | `spoke:#N` |
| 7 | `subject` | string | reference to the entity acted upon | `#N`, `milestone:#N`, `release-level`, `sub-task:#N` |
| 8 | `reversibility` | enum: `CHEAP` / `MODERATE` / `EXPENSIVE` / `IRREVERSIBLE` | reversibility tier per [reversibility-protocol.md](../../../core/specs/reversibility-protocol.md) | `EXPENSIVE` |
| 9 | `outcome` | enum: `resolved` / `pending` / `escalated` / `superseded` | terminal state of the event | `resolved` |
| 10 | `payload` | inline event-specific details (≤ 300 chars) OR pointer | compact JSON-in-markdown or `; `-separated key:value pairs (pipe grammar per § 4.3a); longer content → pointer to existing surface | `projects_to:calibration-data.md; verdict:Approved; structural_pass:1.0` |

### 2a. Release join key (canonical)

The `version` column is the release join key. It carries the release's GitHub
Milestone SLUG, written at emission time. The slug is bound pre-claim, is 1:1
with the release, and does not move when a release is re-versioned mid-pipeline
(ADR-092). Writers ALWAYS pass the slug to `--version` (orchestration-playbook
§ 4a.2). The `vX.Y` shipped version is NOT a key: it is assigned at the Stage-12
ref-CAS, after emission has begun, and pre-cutover rows carry a provisional value
that is neither unique across releases nor stable within one.

**Resolving a row to a release (READ ladder — first match wins):**

1. `version` matches a `RELEASE_LOG` `Milestone` cell → that release. **[canonical]**
2. `subject` is `milestone:#N` → that milestone's release.
3. `version` matches a `RELEASE_LOG` `Version` cell → that release. **[legacy, may be
   ambiguous** — a legacy value can span releases; the row is release-INDETERMINATE
   when the match is not unique, and MUST be reported as such, never silently bound.**]**
4. otherwise → UNRESOLVED.

**Resolving a release to its rows (WRITE-side inverse):** read the release's
`RELEASE_LOG` row, take its `Milestone` cell → the slug → select rows whose
`version` equals it. The shipped-version binding is additionally recorded in the
log itself by the Stage-12 Phase B3.1 `d:version-claim` row (payload `claimed:` /
`prov:`), so the log is self-describing without the repo.

**Ambiguity is reported, never resolved by guessing.** Rung 3 exists so pre-cutover
history stays readable; it is explicitly non-unique and a consumer that needs 1:1
must treat a multi-match as INDETERMINATE. Rung 3 is deliberately EXCLUDED from any
gate that asserts an emission obligation — an ambiguous legacy match must never
count as satisfying an obligation.

**Enforced at the writer, not by convention.** `append-pipeline-event.sh` REJECTS a
`--version` value that matches the canonical release-version grammar, and rejects an
unresolved `{{…}}` substitution token. The rejection is loud and immediate: the emit
exits non-zero naming the observed value, and no row is written. The grammar is not
restated in the writer — it is SOURCED from `release/tools/version-grammar.sh`, the
platform's sole canonical version grammar, whose consumer contract forbids copying it
inline. The predicate is deliberately NEGATIVE (reject the version form) rather than
POSITIVE (assert a slug form): milestone slugs carry no enforced grammar — the shipped
set contains uppercase segments, leading digits, and a parenthetical — so asserting one
would reject real slugs, while the version grammar has exactly one definition and
matches no real slug.

Why a write-side gate rather than a warning: this log is append-only and Vital
retention (§ 4.1, § 7), so a bad row can never be deleted, only redacted. That is the
same rationale § 11.8 already states for the payload-label gate — *only a write-side
gate stops the bad row existing.*

The reserved literal **`(none)`** is admitted for an emission with **no release context
at all**, per `RELEASE_PROTOCOL.md` § Versioning, which already uses `(none)` where a
version key would sit and explicitly forbids synthesizing a placeholder version. A
`version-less` RELEASE is a different case — it still keys by its own slug. Do not pass
`v0.0.0` or any other version-shaped placeholder: it sorts into the version space and is
indistinguishable from a real release to every consumer.

**Scope truth.** 1:1 resolution is achievable only forward. Rows written before the
write-slug cutover carry a `vX.Y` value that genuinely spans multiple releases, and
no reader can undo that without mutating an append-only log (§ 4.1). Legacy rows are
best-effort-with-declared-ambiguity by design, not by defect.

**Legacy scope, quantified — and why it is not backfilled.** Measured on the operator
instance at the enforcement boundary, 2026-08-04:

| Population | Count |
|---|---|
| data rows total | 338 |
| version-keyed (legacy, non-key form) | 207 |
| unresolved `{{…}}` token accepted as a key before enforcement | 1 |
| slug-keyed (compliant) | 130 |
| attributable to an owning milestone | 317 |
| **provably unattributable** | **21** |

Five legacy values resolve to more than one milestone and are therefore permanently
INDETERMINATE: `v3.97` (3 milestones), `v3.98`, `v3.93`, `v3.78`, `v3.75` (2 each).
The 21 unattributable rows sit under one of those values AND carry neither a
`milestone:#N` subject nor an `ms:#N` payload token — nothing in the record identifies
their release.

Historical rows are **NOT** rewritten, for two independently sufficient reasons.
**Prohibited:** § 4.1 forbids direct edits and § 7 makes the log Vital / append-only
forever; the row-count parity control that guards the invariant would not move for an
in-place cell rewrite, so a backfill would be structurally invisible to its own check.
**Impossible:** attributing those 21 rows would mean inventing attribution the record
does not contain, which No-invention forbids. Readers date the boundary from the
enforcement date above: rows after it are slug-keyed by enforcement, rows before it are
best-effort by construction.

**Mixed-arity note for windowed reads.** `query-pipeline-event.sh --window N`
restricts to the trailing N DISTINCT `version` values. Post-cutover the column holds
slugs beside legacy versions, so a trailing-N window may span a different number of
real releases than N. Use `--release` (which resolves through this ladder) when the
question is "which rows belong to release X"; `--version` remains the raw-column
filter.

#### 2a.1 Marking a deliberately version-keyed site

A read site that binds this column to the release-version form instead of the slug
join key is a defect by default. A site where the version form is genuinely correct —
the raw-column filter this section retains, or an argument whose surviving role is
display rather than row selection — is marked **on its own line**:

```
event-log-key: allow — <one-line reason>
```

**The reason is mandatory.** A bare `event-log-key: allow`, or one whose reason is
whitespace, does NOT suppress and remains a finding. This is the whole point of the
marker: a site that is merely unconverted must never read as deliberate.

**There is no file-scoped tier.** The marker binds one line. A whole-file suppressor
would let a single intentional site silence an unconverted sibling in the same file,
which is the failure the marker exists to prevent.

**A `--release` on the same statement is a structural exemption, not a marker.** An
invocation that routes through the READ ladder proves its own conformance, so it needs
no decoration and carries none. A marker therefore always means *deliberate*, and never
*false positive suppressed*.

**The exemption is applied lexically, not semantically.** The detector exempts a line on
which the token `--release` appears **anywhere** — in an invocation, in prose, in a
comment, or inside a marker's own reason string. It does not parse the statement to
decide whether the flag is actually being passed. Two consequences follow, and both bite
in practice: a line that merely *mentions* the flag is exempted even though it routes
through nothing, and — the one that has already occurred — **a marker whose reason text
names `--release` silently exempts its own line, so the marker never fires and the site
leaves the suppressed-count denominator instead of entering it, with no failure either
way.** When writing a marker reason, name the flag by description rather than by token.

**What is scanned.** Four enumerated shapes, and nothing else: a query invocation
carrying the raw-column flag with no `--release` on the same statement; a documented
read recipe that filters the log on the backticked version column; the § 11.3 rendered
contract string when its filter is keyed on version rather than release; and a
per-release synthesis invocation whose release argument is a version literal.

**What is out of class.** A fixture event-log **data row** is the input a read site
consumes, not a read site. Such rows are counted and reported on the denominator line
rather than flagged, so they are never silently dropped from the population.

**Reproducible probe.** `bash core/deploy/tools/check-convention.sh` — the
`[event-log-key]` dimension. It emits one `FAIL:` per unmarked finding and one `OK:`
denominator line stating files scanned, lines scanned, marked sites suppressed, and
fixture rows out of class, so "zero found" is always distinguishable from "nothing
examined". An empty scan scope exits 3 (scan-surface error), never 0.

## 3. Event-Type Enum (12 values) with Subtypes
<!-- design-artifact: flow-class=data-flow; name=pipeline-event-row-identity; depicts=release/tools/append-pipeline-event.sh,release/tools/compute-front-cluster-telemetry.sh,release/references/pipeline/stage-04-planning.md,release/references/pipeline/stage-05-solutioning.md -->

| `event_type` | Description | Allowed `event_subtype` values |
|---|---|---|
| `gate-outcome` | Stage-gate evaluation verdict | `g1-g2` / `g3-release-readiness` / `dt-pass` / `dt-conditional-pass` / `dt-return` / `qa-acceptance` / `qa-rejection` / `plan-review-go` / `plan-review-no-go` / `plan-review-readiness-scan` (applies to releases entering Stage 9 going forward) / `goal-conformance` (Stage 9 G-PR7 verdict ALIGNED/DIVERGED-WITH-RATIONALE/MISALIGNED; applies to releases entering Stage 9 going forward) |
| `decision` | D-class or scope-locking decision rendered | `d-class` / `adr-closed` / `adr-opened` / `scope-lock` / `a6-new-track-rationale` / `a7-bundle-amend` / `a7-bundle-rebundle` / `a7-bundle-defer` / `cross-d-upstream-compat` / `empirical-verification-finding` / `action-item-opened` / `action-item-started` / `action-item-resolved` / `action-item-cancelled` / `action-item-superseded` / `queued-pending-approval` / `approval-deferred` / `cascade-sweep-block` / `outcome-statement-authored` (Stage 3 Phase B3 emits one row per Milestone created with the Outcome Statement payload) / `delegation` (the hub's spawn-vs-hub-direct execution-path fork, emitted only when the delegation merit test in decision-discipline.md § 3.1 fires — never for routine template routing; payload convention below) / `recommendation-choice-delta` (captures a prior agent recommendation against the rendered operator choice at any decision moment — D-Gate, pause-to-learn E3 escalation, Stage 4 bundle, Stage 5 design, or routing; payload convention below) / `decision-superseded` (an append-only record that a prior decision has been reversed, retired or retracted; the payload names BOTH IDs per the § 11.8.1 vocabulary. The superseded row is **never mutated** — § 4.1 forbids it, and the row-count parity control cannot see an in-place rewrite; payload convention below) |
| `escalation` | Operator escalation per Inter-Stage Feedback Protocol | `tier-0` / `tier-1` / `tier-2` / `tier-3` |
| `self-repair` | Autonomous retry / escalate / rollback per [autonomous-execution-model.md](../../../core/disciplines/autonomous-execution-model.md) | `retry` / `escalate` / `rollback` |
| `iteration` | Inter-stage re-entry per [handoff-coordinator-spec.md](../../../core/schemas/handoff-coordinator-spec.md) | `dt-eng-pass-N` / `qa-dt-pass-N` (N is the post-increment pass count; Tier 1 fixes use pass-0) |
| `scope-change` | Tier 1 [ADJUST] / Tier 2 [SCOPE CHANGE] / Tier 3 [PLAN REJECTION] / redaction | `tier-1-adjust` / `tier-2-scope-change` / `tier-3-plan-rejection` / `redaction` |
| `re-review` | Phase A0 / Phase 0.5 re-review row appended to instrumentation log | `phase-a0-row` / `phase-0.5-row` |
| `deployment-status` | Per-file or per-target deploy outcome at Stage 12 | `deploy-skill` / `deploy-harness` / `deploy-package` / `deploy-rules-mirror` / `deploy-helper` |
| `release-synthesis` | Per-release Stage 13 row carrying learnings triple + QC4-05 verdict | `learnings-triple` / `qc4-05-result` / `qc4-06-result` (Stage 13 QC4-06 verdict ATTAINED/PARTIALLY-ATTAINED/NOT-ATTAINED; applies going forward) |
| `test-run` | Runtime code-test suite execution at Stage 6 (author self-verification) or Stage 7 (DT gate); the suite is selected per [`runtime-suite-selection-map.md`](runtime-suite-selection-map.md) | `suite-pass` / `suite-fail` / `suite-skip` |
| `spoke-launch` | Per-spoke startup-token reservation telemetry declared for the quota-budget gate ([`quota-budget-protocol.md`](quota-budget-protocol.md) Checkpoint B); `tokens_used:` rides the payload. **Declared, but no tool emits it** — the gate itself renders its verdict in hub output and emits nothing, at every launch shape; hubs have written some rows by hand, none with a token figure, so the firing scope below describes what this event *would* cover if wired, not what runs today. Scope if wired: every `Agent`-tool spoke launch, wave or singleton, at every stage — matching Checkpoint B's own scope rather than the parallel-wave subset it was originally declared against | `quota-reservation` |
| `session-retro` | Per-session self-retrospective row emitted by the `session-retro` skill at a session boundary — the SESSION-grained learning-capture sibling of the RELEASE-grained `release-synthesis` row; signal-only (payload convention below) | `learning` / `operator-feedback` (a learning derived from operator feedback with NO preceding recommendation — the surface the decision-anchored recommendation-choice-delta path structurally cannot emit) / `no-learning` (the EXPLICIT zero-state, never a silent omission) |

Subtypes outside the lists above are **invalid** — `append-pipeline-event.sh` rejects unknown subtypes with non-zero exit. Adding a subtype requires a governance change per `release/governance/release-process.md` § Inter-Stage Feedback Protocol Tier 2 / Tier 3.

**Column 3 authoring constraint.** Column 3 of the table above is machine-read. `append-pipeline-event.sh` and `check-event-record-integrity.sh` each take, as an allowed subtype of that row, every backticked token of the cell that sits outside parentheses and is written in lowercase letters, digits, dots and hyphens; a parenthetical is prose and is not read, and a backticked token carrying any other character is not read either — the `iteration` row's two prefix patterns, whose trailing `N` is uppercase, are that case. A backticked token of that class outside parentheses in column 3 is therefore a subtype and nothing else: a file, a section or another subtype is cited unbackticked, or in column 2. A subtype written inside a parenthetical is not registered, and a parenthesis left unbalanced is not treated as a parenthetical, so a backticked citation after an unclosed one is read as a subtype. The first place that shows is the two-site lockstep: `append-pipeline-event.sh --self-test` compares the tokens read here with the tool's static mirror in both directions, and parses a seeded copy of this table to prove that a parenthetical citation changes nothing.

**`recommendation-choice-delta` payload convention.** A `recommendation-choice-delta` row reuses the standard 10 columns (no new fields); the `version` + `stage` columns are the release/stage anchor, and the delta-tuple lives in `payload`, keyed `rec:` (the agent's prior recommendation) / `chose:` (the rendered operator choice; pair with the row's `outcome`) / `delta:` (one of `aligned` / `diverged` / `partial` / `operator-deferred` — `aligned` records the zero-delta state EXPLICITLY, never silently omitted) / `why:` (divergence rationale) / `via:` (provenance — one of `hub-d-gate` / `pause-to-learn-e3` / `stage4-bundle` / `stage5-design` / `routing` / `session-retro`). `actor` is `spoke:#N`, `hub`, or `operator` per the decision moment. The `session-retro` provenance value marks a delta the per-session retro surfaced retrospectively rather than one captured live at the decision moment; the row is otherwise identical, so the existing look-back read-model needs no change to see it. **Signal-only surface:** this subtype NEVER auto-mutates the toolkit; the look-back read-model (§ 11 `--event-subtype recommendation-choice-delta`) is detective-only, and an auto-promote of ≥3 same-pattern `diverged` rows yields an `improvement.yml` CANDIDATE via the governance gate (issue → plan → PR per "No ungoverned changes"), never an auto-change. PII per § 4.2; redaction reuses `event_type=scope-change, event_subtype=redaction`. Examples (≤ 300 chars, escaped-pipe per § 4.3a):

```markdown
| 2026-06-29T14:00:00Z | 60-audit-cadence-and-learning | 4 | decision | recommendation-choice-delta | hub | milestone:#N | CHEAP | resolved | rec:bundle-A+B; chose:bundle-A-only; delta:diverged; why:B-blocked-on-dep; via:stage4-bundle |
| 2026-06-29T14:00:01Z | 60-audit-cadence-and-learning | 5 | decision | recommendation-choice-delta | spoke:#N | #N | CHEAP | resolved | rec:new-subtype; chose:new-subtype; delta:aligned; via:stage5-design |
```

**`test-run` payload convention.** A `test-run` row reuses the standard 10 columns (no new fields); the suite specifics live in `payload`, keyed `suite:` / `selected-by:` (the [`runtime-suite-selection-map.md`](runtime-suite-selection-map.md) row that matched) / `pass:` / `fail:` / `env:` / `sha:`. `stage` is `6` (author self-verification) or `7` (DT gate); `outcome` is `resolved` for pass/skip and `escalated` for a fail routed to Engineering. Examples (≤ 300 chars, escaped-pipe per § 4.3a):

```markdown
| 2026-06-13T14:00:00Z | corpus-durability-enforcement | 7 | test-run | suite-pass | spoke:#N | #N | CHEAP | resolved | suite:hook-suite; selected-by:glob-3; pass:268; fail:0; env:home-account; sha:abc1234 |
| 2026-06-13T14:00:01Z | corpus-durability-enforcement | 7 | test-run | suite-fail | spoke:#N | #N | CHEAP | escalated | suite:deploy-suite; selected-by:glob-2; pass:24; fail:1; env:home-account; sha:def5678 |
| 2026-06-13T14:00:02Z | corpus-durability-enforcement | 6 | test-run | suite-skip | spoke:#N | #N | CHEAP | resolved | suite:NONE; selected-by:no-match; reason:doc-only-change; sha:9abcdef |
```

**`session-retro` payload convention.** A `session-retro` row reuses the standard 10 columns (no new fields); the session-grained learning lives in `payload`, keyed `session:` (an opaque session handle — never a transcript path, never operator content) / `source:` (what produced the signal — one of `correction` / `preference` / `redirection` / `friction` / `delta`) / `theme:` (a short kebab-case clusterable key — **the only field the cross-session cluster read-model tokenizes**, so it carries the pattern identity) / `domain:` (the surface the learning touches) / `learning:` (one abstracted sentence). `actor` is `skill:session-retro`; `subject` is `session:<handle>`; `stage` is the pipeline stage the session was working in, or `13` for a non-pipeline conversational session (the retro is session-grained, not stage-grained — the column is an anchor, not a claim). `version` carries the milestone slug, not a release tag — the join key is the slug always, and the concrete version is a late-bound attribute recorded by the Stage-12 binding row once the atomic claim resolves it. A row emitted before that claim has no tag to carry.

**Signal-only surface, and the boundary that makes it one.** A `session-retro` row is a SENSOR reading, never an actuator: emitting one creates zero toolkit changes, and a cross-session cluster (§ 11.5, `cluster_min` ≥ 3 spanning ≥ 2 versions) yields an `improvement.yml` CANDIDATE through the governance gate (issue → plan → PR per "No ungoverned changes"), never a direct edit. The retro NEVER writes the operator's auto-memory store (operator-write-only per § 5.3) — the memory corpus is a promotion TARGET reachable only through that gate, never a write target of the retro itself.

**Explicit zero-state.** A session that produced no learning emits a `no-learning` row rather than nothing, so "the retro ran and found nothing" is distinguishable from "the retro never ran" — the same discipline as `delta:aligned` above and the release-synthesis explicit-N/A markers (§ 11.3). A `no-learning` row carries `session:` + `reason:` and carries **no `theme:`** — enforced at both ends, not left to emitter discipline: `append-pipeline-event.sh` rejects a `theme:` label on a `no-learning` row, and the synthesizer skips `no-learning` rows by subtype before clustering. So it contributes no cluster signal **by enforcement**, and a mis-emitted row cannot leak one.

**PII (§ 4.2 applies unchanged, and bites hardest here).** The retro reflects over session content, so every payload field is an ABSTRACTION, never a quotation: no verbatim operator text, no external-stakeholder names, no Cowork-owned Layer 2 content, no transcript excerpt. `learning:` states the pattern, not the utterance that revealed it. Examples (≤ 300 chars, escaped-pipe per § 4.3a):

```markdown
| 2026-07-22T22:10:00Z | close-out-reliability-hardening | 6 | session-retro | operator-feedback | skill:session-retro | session:a1b2c3 | CHEAP | resolved | session:a1b2c3; source:correction; theme:read-before-edit; domain:corpus-edit; learning:operator redirected a pattern-sweep toward per-file reading |
| 2026-07-22T22:10:01Z | close-out-reliability-hardening | 6 | session-retro | learning | skill:session-retro | session:a1b2c3 | CHEAP | resolved | session:a1b2c3; source:friction; theme:worktree-cwd-guard; domain:release-ops; learning:git writes needed an explicit cwd guard to stay in the worktree |
| 2026-07-22T22:10:02Z | close-out-reliability-hardening | 13 | session-retro | no-learning | skill:session-retro | session:d4e5f6 | CHEAP | resolved | session:d4e5f6; reason:below-sampling-threshold-no-novel-signal |
```

**`delegation` payload convention.** A `delegation` row reuses the standard 10 columns (no new fields); the fork lives in `payload`, keyed `chose:` (the elected execution path — one of `spoke` / `hub-direct`) / `unit:` (what was delegated — `stage-<N>` or `procedure-<N>`) / `merit:` (which merit condition fired — one of `context-boundary` / `budget-forced` / `recovery`, per `decision-discipline.md` § 3.1) / `quota:` (the Checkpoint-B verdict in force, per `quota-budget-protocol.md` § 4 — that enum is **cited, never restated here**; present only when `merit:budget-forced` fired, omitted rather than written as a noise value) / `why:` (a one-line kebab rationale). `actor` is always `hub` — the hub is the only spawner, per the recursion prohibition. `reversibility` is `CHEAP`: a delegation choice is undone by re-running the unit on the other path. `outcome` is `resolved`. Every row opens `payload` with the release-stable `ms:#<milestone-number>;` token per the orchestration playbook § 4a.2. PII per § 4.2 — `why:` states the structural reason, never operator text.

**Emitted at a merit fork only.** Silence is the correct signal for routine template routing (the sub-task exists, its dependency is met, the quota verdict was `PROCEED`, and the spawn is the template's default). A consumer that cannot name which merit condition fired has not established a fork and must not emit. The test itself is owned by `decision-discipline.md` § 3.1; this block is the write-side contract, not a second copy of the criterion.

**A `delegation` row at stage 4 MUST carry a `milestone:#N` subject.** The only Stage-4 delegation is the release-scoped planning spoke, so the release scope is the only honest subject: a `sub-task:#N` or `issue:#N` subject would present a phantom card to any reader that selects stage-4 `decision` rows by subject. The Stage-4 plan-survival indicator in `compute-front-cluster-telemetry.sh` does not depend on this rule — it admits only a card's Stage-4 gate decision, the `d-class` subtype on an `issue:#N` subject — so the rule is the write-side half of a two-sided defence: the reader keeps a mis-keyed row out of the population, and the writer keeps it out of an append-only log that cannot be repaired after the fact (§ 4.1). A `delegation` row at any other stage keeps a free subject. Enforcement: `append-pipeline-event.sh` `validate_row_identity` + `--self-test` — a stage-4 `decision`/`delegation` row with any other subject is rejected with a non-zero exit naming the observed subject, and no row is written. Examples (≤ 300 chars, escaped-pipe per § 4.3a):

```markdown
| 2026-07-28T06:38:10Z | decision-telemetry-emission | 6 | decision | delegation | hub | issue:#N | CHEAP | resolved | ms:#N; chose:spoke; unit:stage-6; merit:context-boundary; why:rename-is-a-graph-op-needs-branch-context |
| 2026-07-28T06:41:02Z | decision-telemetry-emission | 5 | decision | delegation | hub | milestone:#N | CHEAP | resolved | ms:#N; chose:hub-direct; unit:stage-5; merit:budget-forced; quota:REDUCE-scope; why:window-cannot-absorb-a-third-parallel-spoke |
| 2026-07-28T07:02:44Z | decision-telemetry-emission | 5 | decision | delegation | hub | sub-task:#N | CHEAP | resolved | ms:#N; chose:spoke; unit:stage-5; merit:recovery; why:prior-spoke-terminated-at-usage-cap-nothing-salvageable |
```

**A `d-class` row at stage 4 on a card MUST carry that card's gate disposition.** At the plan gate every card in the plan's composition is recorded on an `issue:#N` row, and a card the gate removes from the release is recorded as removed rather than omitted; the obligation, the emission point and the meaning of each value are owned by `stage-04-planning.md` § 11. The row carries exactly one payload segment `card-disposition:carried` or `card-disposition:removed`, beside the free-form labels any `d-class` row may carry — no vocabulary is registered for `d-class` (§ 11.8.1), so its other labels stay unvalidated. The rule is load-bearing for one reader: the Stage-4 plan-survival indicator reads the segment — a card removed at the first gate leaves that release's population, and a card removed at a re-plan is scored as a broken plan — and a removal written without the segment would be scored as a surviving plan, so the gate sits at the writer (§ 2a: only a write-side gate stops the bad row existing). A `d-class` row at any other stage, or on a `milestone:#N`, `sub-task:#N` or other non-card subject, is not governed by this rule. Enforcement: `append-pipeline-event.sh` `validate_row_identity` + `--self-test` — a stage-4 `decision`/`d-class` row on a card whose payload carries no `card-disposition` segment, more than one, or a value other than `carried` or `removed` is rejected with a non-zero exit, and no row is written.

**`decision-superseded` payload convention.** A `decision-superseded` row reuses the standard 10 columns (no new fields). `payload` carries the § 11.8.1 vocabulary and **nothing else**: `superseded:` (the RETIRED decision's ID) / `by:` (the SUPERSEDING decision's ID) / `reason:` (a one-line kebab rationale). `outcome` is `superseded`; `actor` is `hub` or `operator`; `subject` is the superseded decision's own subject. **Emitting this row is the ONLY sanctioned way to retire a decision.**

**No `ms:#N;` prefix on this subtype — and that is enforced, not stylistic.** The `ms:` opener belongs to the FREE-FORM `decision` subtypes (`delegation`, and the playbook's § 4a.2 default), which declare no vocabulary and are therefore unvalidated. This subtype **does** declare one, so `validate_payload_labels` rejects any label outside it: a row written with an `ms:` prefix does not emit at all. The milestone is not lost by the omission — it is already carried by the `version` column (the milestone slug) and by `subject`. A closed vocabulary and an "every row opens with `ms:`" habit cannot both hold; the vocabulary is the one with teeth.

**Each ID is written VERBATIM as the superseded row's own payload wrote it.** The platform carries two decision-ID conventions in live data — sequential (`D-7`) and issue-keyed (`D-4767-Scope`) — and this row is a **join, not a rename**. Canonicalizing here would break the join against the very rows it points at, and this subtype has no mandate to migrate an ID namespace.

**Label ORDER is load-bearing and is fixed by the rows already in the log.** `superseded:` names the row being retired and `by:` names the row retiring it. Reversing them would make every pre-existing supersession row non-conformant against its own newly-declared vocabulary, and — worse — would silently invert the meaning of every row a reader joins on.

**The superseded row is NEVER mutated.** § 4.1 forbids the edit outright, and Check 19's row-count parity control **structurally cannot see** an in-place cell rewrite, so a mutation is both prohibited and undetectable by the control that would otherwise catch it. Supersession is therefore an *append*, exactly like every other event: the retired decision keeps its original row and its original `outcome`, and this new row is what makes the retirement findable. Examples (≤ 300 chars, escaped-pipe per § 4.3a):

```markdown
| 2026-08-24T13:00:00Z | pipeline-spec-self-consistency | 5 | decision | decision-superseded | hub | sub-task:#N | CHEAP | superseded | superseded:D-7; by:D-37; reason:band-expansion-retired |
| 2026-08-24T13:00:01Z | pipeline-spec-self-consistency | 9 | decision | decision-superseded | operator | issue:#N | CHEAP | superseded | superseded:D-4767-Scope; by:D-4801-Scope; reason:scope-recut-at-collective-review |
```

**A `plan-review-go` or `plan-review-no-go` row MUST carry stage `9` and actor `operator`.** Each records exactly one decision, the operator's rendered Stage-9 verdict: `plan-review-go` the GO, which is the release authorization and includes a GO WITH CONDITIONS, and `plan-review-no-go` the NO-GO. Each is written once per rendered verdict, by the hub on the operator's behalf, with actor `operator`. Neither is the vehicle for another outcome, and a row that is not that verdict takes the class of what it records: a Stage-7 Dev Testing verdict is `dt-pass`, `dt-conditional-pass` or `dt-return`; a Stage-8 QA verdict is `qa-acceptance` or `qa-rejection`; a Stage-4 plan approval or a Collective Review outcome is a `decision`/`scope-lock` row; a Stage-12 execute authorization is a `decision`/`d-class` row; and a stage or milestone completion note is recorded as the sub-task comment alone, with no event row. Only the operator's own Stage-9 verdict, typed with another stage or actor, is re-emitted at stage `9` with actor `operator`. The rule is load-bearing rather than stylistic: `compute-cycle-time.sh` anchors T_GO on the earliest `plan-review-go` row of this identity, and a reader that selects on the subtype alone takes a Stage-7 verdict or a Stage-4 plan approval for the GO and reports an inflated cycle time that still looks plausible. Enforcement: `append-pipeline-event.sh` `validate_row_identity` + `--self-test` — a `gate-outcome`/`plan-review-go` or `gate-outcome`/`plan-review-no-go` row whose stage is not `9` or whose actor is not `operator` is rejected with a non-zero exit that names the observed stage and actor and where the row goes instead, and no row is written. The gate sits at the writer for the reason § 2a states: this log is append-only, so a warned row would still be a written row. Rows written before the writer enforced this identity may carry either subtype at another stage or under another actor. They are accepted as historical: § 4.1 forbids editing them, and `decision-superseded` retires a decision, not a gate outcome, so no supersession applies to them. They stay in the log, inert to every reader that selects the Stage-9 verdict by its identity.

## 4. Constraints

### 4.1 Append-only

- Writers MUST use `release/tools/append-pipeline-event.sh` — direct edits are forbidden.
- Enforcement: `deploy.sh --check` Check 19 (pipeline-event-log integrity) validates the file's row count against `pipeline-event-log-write.log` invocation count. Drift = direct edit; flag at Check 19 (warn-mode initial; flip-to-enforce per [bypass-mode-readiness.md](../../../core/rules/bypass-mode-readiness.md) Shakedown protocol).

**Integrity-validation cutover.** `release/tools/check-event-record-integrity.sh` grades rows at or after the instant declared here, and **parses this key rather than carrying its own constant** — the same single-authority pattern `parse_schema_enum` and `parse_schema_labels` already use, and the pattern whose absence let a tool drift from this document once already (§ 11.8). The key is machine-read, so keep it on one line, in this exact shape:

```
integrity_cutover: 2026-08-28T16:50:03Z
```

**Value contract.** An ISO-8601 UTC instant (`YYYY-MM-DDTHH:MM:SSZ`) binds the boundary: rows at or after it are graded and a violation **fails** the tool; rows before it report `LEGACY` and do **not**. The reserved sentinel `(unset)` means **no boundary is bound yet** — every finding reports `LEGACY`, the tool exits 0, and it prints an explicit UNRESOLVED banner. `(unset)` is a declared value with defined semantics, not a placeholder: it carries a parenthesis and no digits, so it can collide with no instant, and it is the same sentinel shape `VERSION_KEY_NONE` already uses for "no release context at all". Any value that is neither the sentinel nor a well-formed instant is a **hard error (exit 2)** — a cutover the tool cannot parse must never silently degrade to "grade everything" or to "grade nothing".

**Bind the instant at Stage 12, not at authoring.** The boundary is the merge instant, which does not exist while the change is still being built; writing a guess would date the boundary to a moment nothing happened at. The executor is [`stage-12-execute.md`](../pipeline/stage-12-execute.md) **Phase B3.2**, which derives the instant from the merge commit and then verifies the binding with `check-event-record-integrity.sh --assert-bound` — a deferral naming no executor is a sentence, not a handoff, and while the sentinel stands this validator exits 0 on every input, so the release hub's close-time rule (its orchestration playbook, Procedure 4a step 6: a violation from the closing release blocks the close) cannot fire.

**Why a boundary at all — this is not leniency.** § 4.1 forbids editing and § 7 makes this log Vital, so a violation committed before the validator existed is **permanently unrepairable**: it cannot be fixed, only reported forever. A validator with no boundary is therefore *born failing*, and a check that fails on its first run and every run after is muted within a week — which costs more than it ever caught. § 2a renders exactly this decision, on exactly this file, for exactly this reason: it dates its own enforcement boundary and instructs readers to date from it. **`LEGACY` means "does not gate", never "not reported"** — pre-cutover findings are printed with their denominator like every other finding.

### 4.2 PII discipline

Allowed in `payload`:

- Workspace owner handle (`{OWNER}`)
- Milestone numbers (`milestone:#N`)
- Issue / PR numbers (`#N`, `#N`)
- File paths under `pmo-platform/`, `.claude/`, or `~/.claude/`
- Commit SHAs (`abc1234`)
- Stage numbers + event subtype labels
- Cross-surface anchors (`projects_to:calibration-data.md:row-N`)

Disallowed:

- External-stakeholder names
- Customer data
- Cowork-owned Layer 2 content
- Operator-personal data beyond the workspace-owner handle

### 4.3 Payload format

- ≤ 300 characters per row (single-row PIPE_BUF safety on POSIX append)
- Compact JSON (`{"key":"value"}`) OR `; `-separated key:value pairs (`key:value; key:value`); pipe grammar per § 4.3a
- Longer content → pointer to existing surface (e.g., `comment:https://github.com/{REPO}/issues/<N>#issuecomment-N`)

### 4.3a Payload pipe grammar (multi-value fields)

The `payload` cell is the **last of the 10 columns**, so a stray delimiter inside it
appends spurious trailing fields; it can never shift a pre-payload column. Readers
split on the canonical delimiter `" | "` (space-pipe-space).

**Row-integrity invariant.** A payload is admissible iff the assembled row is exactly
one physical line and splits into exactly 10 fields under `" | "`.

| Form | Status |
|---|---|
| `\\|` (backslash-escaped) | **Canonical multi-value separator.** Admitted. |
| `\|` (bare, unescaped) | **Reserved.** Rejected. |
| `" \| "` (space-delimited) | Rejected — it *is* the column delimiter. |
| payload ending in `" \|"` | Rejected — forms the delimiter at the row-trailing junction. |
| newline / carriage return | Rejected — a row is one physical line. |

**Why escaped and not bare.** The log is a markdown table. A bare `|` renders a
spurious cell break, and with a space on each side it is the column delimiter itself.
`\|` avoids both. It is safe only for a reader that splits rows on `" | "`, as every
reader must: splitting on a bare `|` truncates the payload in either form.

**Separator selection.** Use `\|` for multi-value *lists* (`triggers:[T1\|T2\|T3]`).
Do **not** repurpose `/`: it is already a value character inside payloads
(`verdict: <UPDATE>/<PRESERVE>/<N/A>`), so a `/` list separator would be ambiguous.
Key:value pairs remain `; `-separated.

**Authoring a payload convention.** A convention block that renders enum alternatives
in `{a|b}` notation MUST either escape them (`{a\|b}`) or state the runtime form
(`chose:spoke`). Enforcement: `append-pipeline-event.sh` § 4.3a guard + `--self-test`.

Rationale and alternatives: ADR-100.

### 4.4 One row per event

- Multi-event composites (e.g., a self-repair retry sequence) emit one row per attempt
- The final row's `outcome` carries the terminal state (`resolved` after success; `escalated` after retry exhaustion)

### 4.5 Concurrency

- `append-pipeline-event.sh` uses atomic single-row append via shell `>>` (POSIX guarantees single-writer safety when row size < PIPE_BUF / 4096 bytes — satisfied by § 4.3 constraint)
- Concurrent readers safe (append-only file, no locking required)

## 5. Cross-References to 4 Existing Surfaces

### 5.1 calibration-data.md

Event types `gate-outcome` carry `projects_to: calibration-data.md:<row-anchor>` in payload when the gate-outcome was ALSO captured in calibration-data's 12-column row.

Example:

```markdown
| 2026-05-15T14:22:01Z | declarative-workitem-type-model | 2 | gate-outcome | g1-g2 | spoke:#N | #N | CHEAP | resolved | projects_to:calibration-data.md; verdict:Approved; structural_pass:1.0 |
```

calibration-data continues to be authored by the gate-evaluation-spec.md path. Pipeline-event-log adds a STREAM row referencing it.

### 5.2 iteration-log.md

Event types `iteration` carry `projects_to: iteration-log.md:<row-anchor>` when the iteration was ALSO captured in iteration-log's 9-column row.

iteration-log continues to be authored by handoff-coordinator Phase 4. Pipeline-event-log adds a stream row referencing it.

### 5.3 The observation log (user auto-memory; REFERENCE only, never duplicate)

Pipeline-event-log MAY carry a `cited: <date>/<domain>/<theme>` pointer in payload as a REFERENCE to an existing observation entry.

- Pipeline-event-log NEVER duplicates observation content into payload (Layer boundary discipline; the observation log lives in the user auto-memory store, not under `pmo-platform/`).
- Pipeline-event-log NEVER auto-writes to the observation log (per [decision-discipline.md § 4.1 D-5](../../../core/disciplines/decision-discipline.md) operator-write-only contract).

Example:

```markdown
| 2026-05-15T16:00:00Z | declarative-workitem-type-model | 5 | escalation | tier-0 | spoke:#N | #N | EXPENSIVE | resolved | pt:none-c3-found; decision:proceed; cited:2026-05-11/release-ops/cutover-date-discipline |
```

### 5.4 Release-synthesizer Stage 13 self-learning (see § 11)

Event type `release-synthesis` emits one row per release at Stage 13. The release-synthesizer reads pipeline-event-log via [`query-pipeline-event.sh`](../../tools/query-pipeline-event.sh) (`--event-type release-synthesis --event-subtype learnings-triple`) to compose the per-release learnings triple (surprise / would-change / watch-for) into the sibling H4 block in `RELEASE_LOG.md`. Full synthesizer contract: § 11.

Coordinate (NOT fold) — different milestone, different temporal anchor. Pipeline-event-log is the underlying event stream; the synthesizer at [`synthesize-release-learnings.sh`](../../tools/synthesize-release-learnings.sh) is the release-synthesis read-model + pattern-detection process layered on top.

Example:

```markdown
| 2026-05-16T15:00:00Z | declarative-workitem-type-model | 13 | release-synthesis | learnings-triple | hub | release-level | CHEAP | resolved | surprise:retro-X; would-change:retro-Y; watch-for:retro-Z; feeds:release-synthesizer-when-shipped |
```

## 6. Worked Example: Cross-Surface JOIN for an Issue

> "To retrieve all events for issue #N in the release whose milestone slug is
> `declarative-workitem-type-model` — including the rows in projected surfaces — run:
>
> ```bash
> # --release resolves through the § 2a ladder and is the right filter when the
> # question is "which rows belong to release X". --version is the RAW column
> # filter, so it matches only rows literally keyed by that string.
> ./release/tools/query-pipeline-event.sh --subject "#N" --release declarative-workitem-type-model
> grep -h '#N' <OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/calibration-data.md \
>                <OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/iteration-log.md
> ```
>
> Combined output: gate-outcome rows (from calibration-data), iteration rows (from iteration-log), plus the unified-stream rows from pipeline-event-log. For Stage 13 release retrospective, pipe pipeline-event-log to `awk -F'\\|' '{print $4, $6, $7, $8}'` for stage/subtype/actor/subject summary."

## 7. Retention / Archival Policy

| Aspect | Policy |
|---|---|
| **Active retention** | 6 months OR last 12 releases (whichever covers MORE rows) — appended in-place to `pipeline-event-log.md` |
| **Quarterly archive** | Rows older than 6 months migrate to `pipeline-event-log-archive-YYYY-QN.md` (same directory, same schema); preserves grep/query semantics. Archive trigger: first calendar day of each quarter (Jan 1 / Apr 1 / Jul 1 / Oct 1). No tool runs it; the move is done by hand |
| **Permanent retention** | Archive files retained ≥ 3 years per ISO 15489-1:2016 Vital classification (audit trail = vital record) |
| **Destruction policy** | None. Append-only forever; archive moves preserve content per the least-destructive-disposition discipline |
| **Operator override** | Operator MAY redact a specific row via `[REDACTED for <reason>]` replacement of payload field — preserves row presence (audit trail) while removing content. Redaction emits a new `event_type=scope-change, event_subtype=redaction` row referencing the redacted row |

Cross-reference: `pipeline-event-log.md` and its archives carry the Vital classification per the records-management policy.

## 8. Cutover

**Effective:** Events occurring on or after the first release entering Stage 2 after schema publication.

**The schema's own publishing release is exempt.** Rationale: the schema and capture surface ship in that release; applying the rule to its own pipeline run would create a reflexive-pipeline loop (the capture surface cannot capture events for the release that introduces it). Pattern documented in the observation log (2026-05-11, theme `cutover-date-discipline-on-self-modifying-pipeline-edits`, emergence-pending).

**Pre-cutover releases:** exempt. No backfill of historical events. `pipeline-event-log.md` starts empty post-merge; first writes occur during the first release after schema publication.

**Schema-publication vs. capture-start:**

- At schema publication: schema published (this file); helpers shipped (`append-pipeline-event.sh`, `query-pipeline-event.sh`); empty `pipeline-event-log.md` shipped with header row only; empty `pipeline-event-log-write.log` shipped.
- At the first post-publication release: writes begin at Stage 2 entry; first quarterly archive fires no earlier than 6 months later.

## 9. Future-Automation Context

Schema and capture surface are agent-agnostic. The `actor` enum (`hub` / `spoke:#N` / `operator` / `skill:NAME`) survives the planned hub→skill transition.

| Consumer | Today | Future |
|---|---|---|
| Primary writer | hub, per Procedure 4a of the release-hub orchestration playbook | `release-planner` skill, `release-executor` skill |
| Stage 4/5 writes | Stage 4/5 spokes for D-class + Tier 0 + re-review | unchanged (spokes always allowed) |
| Stage 6 writes | Engineering spokes for self-repairs + [ADJUST] commits | unchanged |
| Stage 12 writes | `deploy.sh --deploy --release <slug>` for deploy events; hub for retries | `release-executor` skill |
| Stage 13 synthesizer | [`synthesize-release-learnings.sh`](../../tools/synthesize-release-learnings.sh) invoked by the Stage 13 spoke + closeout-automation (per § 11) | unchanged; pattern-detect mode optionally promoted to Platform Health Audit |
| Cross-release pattern detection | The synthesizer's pattern-detect mode (per § 11) | Platform Health Audit |

## 10. References

- [`<OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/pipeline-event-log.md`](<OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/pipeline-event-log.md) — the capture surface (this schema describes it)
- [`release/tools/append-pipeline-event.sh`](../../tools/append-pipeline-event.sh) — write helper
- [`release/tools/query-pipeline-event.sh`](../../tools/query-pipeline-event.sh) — read helper (extended with `--event-subtype` per § 11)
- [`release/tools/synthesize-release-learnings.sh`](../../tools/synthesize-release-learnings.sh) — synthesizer (per § 11)
- [`<OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/pipeline-event-log-write.log`](<OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/pipeline-event-log-write.log) — write invocation log (consumed by `deploy.sh --check` Check 19)
- [`core/disciplines/decision-discipline.md`](../../../core/disciplines/decision-discipline.md) — § 4 pattern cache infrastructure; § 4.1 D-5 observation-log per-write operator approval
- [`release/governance/release-process.md`](../../governance/release-process.md) — 13-stage pipeline; Inter-Stage Feedback Protocol (Tier 0/1/2/3); QA checkpoints
- [`core/disciplines/autonomous-execution-model.md`](../../../core/disciplines/autonomous-execution-model.md) — Retry / Escalate / Rollback patterns
- [`core/specs/reversibility-protocol.md`](../../../core/specs/reversibility-protocol.md) — CHEAP / MODERATE / EXPENSIVE / IRREVERSIBLE tiers
- [`core/schemas/gate-evaluation-spec.md`](../../../core/schemas/gate-evaluation-spec.md) — calibration-data schema (gate-outcome projection)
- [`core/schemas/handoff-coordinator-spec.md`](../../../core/schemas/handoff-coordinator-spec.md) — iteration-log schema (iteration projection)
- [`core/standards/duplicate-source-discipline.md`](../../../core/standards/duplicate-source-discipline.md) — § 1 register-or-remove rule (rationale for merging § 11 here vs standalone `learnings-synthesis.md`)
- [`automation` roadmap](<OPERATOR_INSTANCE_ROADMAPS_PATH>/automation.md) § 1 Capability Outcome (operator-local) — "audit-trail capture" gap-closing
- Stage 5 Solutioning capture-surface — design ancestry (capture surface)
- Stage 5 Solutioning synthesizer — synthesizer design ancestry (relayed at first comment)
- Collective Review capture-surface — scope-lock APPROVED 2026-05-16 (capture surface)
- Collective Review synthesizer scope-lock — § 11 N-way consistency disagreement APPROVED 2026-05-23 (synthesizer + MERGE)

## 11. Release Synthesizer Contract

### 11.1 Synthesizer overview

The release synthesizer composes per-release learnings into a structured H4 block in `<OPERATOR_INSTANCE_RELEASE_LOG_PATH>` and runs cross-release pattern detection. It is a CONSUMER of `release-synthesis/learnings-triple` events captured in [`pipeline-event-log.md`](<OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/pipeline-event-log.md) per § 3 / § 5.4 — it does NOT write to that capture surface. The implementation is [`release/tools/synthesize-release-learnings.sh`](../../tools/synthesize-release-learnings.sh), composing over [`query-pipeline-event.sh`](../../tools/query-pipeline-event.sh) (with the `--event-subtype` filter).

The synthesizer is invoked at three surfaces:

1. The Stage 13 spoke at every release close (per-release mode), AFTER `append-pipeline-event.sh` has emitted the `release-synthesis/learnings-triple` row for the release, BEFORE the Stage 13 chore PR commits to `RELEASE_LOG.md` corpus-navigation update.
2. The `automated-closeout.sh` sibling capability — close-out automation which wraps the synthesizer invocation.
3. The operator, ad-hoc (pattern-detect mode).

### 11.2 Mode enum

| Mode flag | Trigger | Output | Invoker |
|---|---|---|---|
| `--mode per-release --version vX.Y` | At every Stage 13 close (post-learnings-triple-emit) | Renders the `#### Release Learnings vX.Y` sibling H4 block on stdout | Stage 13 spoke OR closeout-automation |
| `--mode pattern-detect --window N` | At every automated close-out, OR on demand (§ 11.4) | Renders cross-release pattern report (markdown) on stdout; with `--apply`, files Issues via `gh issue create` | Operator (ad-hoc) OR closeout-automation (runs by default, without `--apply`; `--no-pattern-scan` suppresses) |
| `--self-test` | Stage 7 DT verification + post-deploy verification | Validates parsing, sentinel detection, per-release-block emit, pattern-detect emit; no side effects | Stage 7 spoke, `deploy.sh --check` (future Check) |

Per [`compute-cycle-time.sh`](../../tools/compute-cycle-time.sh) sibling pattern, the synthesizer:
- Is `PATH`-pinned to `/usr/bin:/bin` (per `bypass-mode-readiness.md` BLOCK-DESTRUCTIVE-020).
- Uses `/usr/bin/python3` stdlib only for payload parsing and clustering.
- Carries a built-in `--self-test` that runs on a fixture log it writes to a temporary folder, never on the live `pipeline-event-log.md`.

### 11.3 Sibling H4 block schema

Per D-SchemaAdditivity (A) operator-approved at the D-Gate Resolution 2026-05-23, the synthesizer emits the following block IMMEDIATELY AFTER the existing `#### Deployment Log vX.Y` block in `RELEASE_LOG.md`:

```markdown
#### Release Learnings vX.Y

**Synthesized at:** <YYYY-MM-DDTHH:MM:SSZ>
**Source events:** N `release-synthesis/learnings-triple` row(s) from `pipeline-event-log.md` (filter: release=`<release-key>`)
**Source-row anchors:** `pipeline-event-log.md` row(s) at ts `<ts1>`[, `<ts2>`, …]

**Surprise:** <verbatim `surprise:` field from event payload(s); if N=1 single field; if N>1 joined with `; ` separator + per-row attribution `[from <ts>]`>
**Would-change:** <same composition rule for `would-change:` field>
**Watch-for:** <same composition rule for `watch-for:` field>

**Explicit-N/A markers (per AC8):** <count of source events whose triple fields were `N/A — no novel learning this release`; if N=N_total, the block renders the full triple as `N/A — no novel learning this release` without composition>
```

The three fields — `surprise`, `would-change`, `watch-for` — are inherited from the established `release-synthesis/learnings-triple` payload convention, in active use across captured events. The synthesizer does NOT rename these fields; it composes them into a reader-facing H4 block.

Field rationale (AC3 — ≥3 named fields with aggregation rationale per field):

| Field | Why this name | Aggregation rationale | Reading pattern supported |
|---|---|---|---|
| `surprise` | "What we did NOT predict at Stage 5 Solutioning / Stage 9 GO" — highest-signal class for forward-prediction calibration | Across multiple events (the pattern-detect mode), `surprise` clusters surface RECURRING blind spots — predictable-in-hindsight patterns the platform fails to anticipate | Operator at Stage 9 Plan Review of next release: "what did the last release surprise us about?" → reduces optimism bias in next release's risk register |
| `would-change` | "What we would do differently if we ran this release again" — actionable retro signal | Aggregating `would-change` across releases surfaces RECURRING wishes that justify protocol changes; ≥3 same-domain entries → auto-promotion trigger per § 11.5 | Operator at quarterly audit: "what did we keep wishing we had done differently?" → directly feeds the improvement backlog |
| `watch-for` | "What bears watching in subsequent releases as a downstream consequence of this one" — propagation signal | Aggregating `watch-for` validates whether expected consequences materialized (feeds calibration: were we right that X would surface?) | Stage 4 Planning agent for next release: "what did the prior release flag for us to monitor?" → seeds risk register without operator re-derivation |

### 11.4 Pattern-detection trigger modes (AC4)

Three modes; the first two run today and the third is intended, not built. The synthesizer is mode-agnostic; trigger surfaces vary:

| Mode | Trigger surface | Cadence | Default threshold | Operator override? |
|---|---|---|---|---|
| **Release-count interval** | closeout-automation, with `--window 5` (runs by default; `--no-pattern-scan` suppresses). A Stage 13 spoke closing by hand runs it when `(release_count % N) == 0`; no tool counts releases, so the spoke works that out | Every release when automated; every Nth by hand | **N=5** (CALIBRATE-AFTER-3 — operator tunes at any Stage 9 Plan Review) | YES — per-invocation `--window N` flag |
| **On-demand** | Operator invocation: `./synthesize-release-learnings.sh --mode pattern-detect --window 5` | Ad-hoc | N/A — operator specifies | YES — operator chooses window |
| **Quarterly audit** | Not built: no scheduled job runs the synthesizer, so the operator uses the On-demand mode. Intended: a scheduled task on the 1st calendar day of each quarter (Jan 1 / Apr 1 / Jul 1 / Oct 1), aligned with § 7 quarterly archive trigger | 4×/year | Trailing 1 quarter (matches § 7) | YES — operator runs additional ad-hoc passes |

`--window N` defaults to trailing N **distinct versions** (not rows); `--window-by-row` switches to N rows for explicit row-count semantics. Version-grained is the default because the window is applied to rows the query has ALREADY filtered to the selected source, and one release can contribute many of them — a `session-retro` read takes every session's row, a `release-synthesis` read every contributing event's triple. A row-count window can therefore be filled entirely by a single prolific release, while § 11.5's auto-promotion predicate requires a cluster to span ≥ 2 distinct version tags and the `cross_release_pattern_emergence_rate` denominator counts the events in that window. Windowing by version is what guarantees the window spans N releases regardless of per-release row volume.

### 11.5 Auto-promotion criteria (AC5)

When pattern-detect mode identifies a cluster of ≥`cluster_min` same-domain signals in the trailing window, AND the cluster spans ≥2 distinct version tags, AND the `--apply` flag is set, the synthesizer files a GitHub Issue via `gh issue create` with labels `improvement`, `auto-promoted-pattern`, `status: proposed`.

Auto-promotion trigger predicate:

```
emit Issue if (
  cluster_size >= cluster_min                              # default cluster_min=3
  AND cluster spans >= 2 distinct version tags             # not a single-release noise burst
  AND cluster_keyword length >= 4 chars                    # excludes pronouns / stopwords
  AND cluster_keyword NOT in synthesizer stopword list     # see § 11.5 stopwords
)
```

The conservative ≥3 threshold (above the N=2 operator-driven emergence rule for the observation log per `decision-discipline.md` § 4.1) reflects that the synthesizer auto-files Issues without operator pre-approval. Operators can tune the threshold via `--cluster-min N` per invocation.

Stopwords: a minimal default list ships in `synthesize-release-learnings.sh` (a few dozen high-frequency terms — common English function words, platform-internal terms like `release` / `stage` / `milestone`, and the three field labels themselves). Out-of-scope drift to a `core/config/allowlists/synthesizer-stopwords.txt` external file is deferred to a future release when false-positive volume warrants.

Issue body template (auto-populated):

```markdown
**Auto-promoted from synthesizer pattern-detect**

**Pattern:** <cluster_keyword>
**Cluster size:** <N> events spanning versions <v1, v2, …, vN>
**Field:** <surprise | would-change | watch-for>
**Source events (pipeline-event-log.md):**
- ts `<ts1>`, version `<v1>`, payload excerpt: <…cluster_keyword…>
- …

**Triage instruction:** Review per `intake-style-guide.md` 5-test rule; reclassify or close-as-not-planned if false-positive.
```

The `auto-promoted-pattern` label gates the schema-maintenance trigger in § 11.6.

### 11.6 Schema-maintenance trigger (AC6)

Event-bound + metric-bound (not calendar-only):

```
fire schema-review if (
  count(gh issue list --label "auto-promoted-pattern" --state closed
                      --search 'reason:"not planned" closed:>=<today-90d>')
  >= 3
)
```

I.e.: if 3+ auto-promoted Issues are closed-as-not-planned in any trailing 90-day window, the schema produces too many false positives and warrants review. No tool counts these: a person runs the query above and decides. Running it from the quarterly audit is intended, not built. Review scope on trigger: stopword list, cluster-min threshold, aggregation method (consider semantic-similarity scoring).

The trigger COMPOSES with existing platform cadences:
- 90-day window matches § 7 quarterly archive trigger (single durable cadence anchor)
- ≥3 threshold matches [`release-process.md`](../../governance/release-process.md) QC4-05 systemic-escalation threshold (single durable count anchor)

### 11.7 Forward-compatibility + cutover (AC7)

The sibling H4 block is **additive**. Consumer code MUST tolerate its absence on any release that lacks the `#### Release Learnings vX.Y` block.

| Consumer | Behavior on missing block |
|---|---|
| `release-planner` Mode B (next-release plan composition) | Intended, not built: the skill does not read the block today. When it does, `grep -A 5 "#### Release Learnings v<prior>" RELEASE_LOG.md` returning empty must default to "No prior-release learnings available (pre-cutover release)" prose |
| Stage 9 Plan Review | Intended, not built: no Stage 9 step reads the block today. When one does, it cites "Prior-release learnings: N/A (pre-cutover)" when no block exists for `v<prior>` |
| Synthesizer pattern-detect mode | Queries `pipeline-event-log.md` directly (event surface is older); does NOT depend on `RELEASE_LOG.md` H4 block presence |
| Synthesizer per-release on a missing version | Emits an N/A block (forward-compatible fallback) rather than failing |

**Cutover-applicability rule:** the synthesizer emits the H4 block in RELEASE_LOG.md for releases that enter Stage 13 going forward. **The rule's own publishing release is EXEMPT** — its Stage 13 close emits the release-synthesis/learnings-triple event per the existing capture-start protocol but does NOT trigger the synthesizer (a rule's own shipping release cannot fire it without a reflexive-pipeline loop).

Matches the reflexive-pipeline-loop discipline of prior protocol introductions: pipeline-event-log capture, Phase A.5 main-divergence pre-check, Stage 12/13 chore-PR convention, Phase A.6 mergeStateStatus polling, Phase B0 dependent-PR pre-merge check, Phase J.5 rebuild-then-commit hygiene, Stage 13 orphan state cleanup, G-CL6 design-artifact refresh-gate.

### 11.8 Pattern-detect source selection (`--source`)

Pattern-detect is **source-parameterized**, not source-fixed. The same trailing-window + cluster + auto-promotion machinery (§ 11.4 / § 11.5) runs over either grain; only the input filter and the clustered field-set differ. This is a REUSE of the shipped ≥ 3-cluster engine, not a second cluster implementation — a second implementation would be the producer/producer-disagreement failure the Indicator-4 pointer discipline already rejects.

| `--source` | Input filter | Labels recognized in payload | Field(s) clustered | Zero-state excluded from clustering |
|---|---|---|---|---|
| `release-synthesis` (default — the pre-existing behavior, unchanged) | `--event-type release-synthesis --event-subtype learnings-triple` | `surprise` / `would-change` / `watch-for` | all three | a field equal to the literal `N/A — no novel learning this release` |
| `session-retro` | `--event-type session-retro` | `session` / `source` / `theme` / `domain` / `learning` / `reason` | `theme` ONLY | a `no-learning` row (`theme:` is REJECTED on it at emit time and the row is skipped by subtype at read time, so it contributes nothing **by enforcement**) |

**Why `theme:` only.** Free-text `learning:` prose would cluster on incidental vocabulary and manufacture patterns out of shared phrasing — the same over-capture noise the sampling threshold exists to suppress. `theme:` is an author-chosen kebab-case key, so a cluster of ≥ 3 same-`theme` rows across ≥ 2 versions is a real recurrence of the same pattern rather than a vocabulary coincidence. The remaining labels are recognized so the parser terminates each field cleanly; they are not tokenized.

**This table is the single authority for the recognized-label set, and for the scope each set applies to.** `append-pipeline-event.sh` PARSES **two** columns from this table: the "Input filter" column, which declares the `(event_type, event_subtype)` scope the set governs, and the "Labels recognized in payload" column, which declares the set itself. It resolves a row's recognized set by `(event_type, event_subtype)` first, falls back to the event-type set when a row's filter names no subtype, and rejects any other segment-opening label at emit time; `synthesize-release-learnings.sh` reads to the same set. Restating the set in either tool instead of reading it here is what produced the drift where the schema listed five labels and the tool enforced six — `append-pipeline-event.sh` now asserts its static fallback against this table in `--self-test`, so a one-sided edit on the write path fails rather than ships. `synthesize-release-learnings.sh` does NOT: its label set is a static `SOURCE_CONTRACT` literal that is never read from, nor checked against, this table, so a read-side drift passes `--self-test` silently. Holding that literal in step with this table is a manual obligation, recorded as a PARTIAL acceptance condition in the v4.01 release.

**Why an unrecognized label is a defect, not a curiosity.** The reader terminates each payload field at the next recognized label. An unrecognized label is therefore swallowed into the **preceding** field's content and tokenized as if it were signal — one stray label after `theme:` turned a single real cluster into three. Because the log is append-only, such a row can never be deleted, only redacted. Enforcement is two-sided but bounded to the `;`-separated segment grammar both tools implement: the write-side gate splits the payload on `;` and rejects a stray label that opens a segment, and the read side terminates a field at a recognized label or at any `;`-opened label token and discards the content that follows. A stray label joined by any other separator opens no segment, so the write gate never sees it and the read side never terminates on it — it is swallowed into the preceding field verbatim and tokenized (a `theme:` value renders as `over-building mood:excited`). Over the 94 printable-ASCII separators a payload can carry, `;` is the only one the write gate rejects and the only one on which the read side returns a correct cluster count; of the remainder, 30 inflate one real cluster into three and 63 destroy the genuine `theme` token outright. Closing that residue is recorded as a PARTIAL acceptance condition in the v4.01 release. **Scope:** validation applies exactly as far as a row's declared **Input filter** reaches. A filter naming both an event type and a subtype governs that pair alone; a filter naming only an event type governs all of that type's subtypes. Anything outside a declared filter — an event type absent from this table, **and equally a subtype of a listed type that the row's filter does not name** — carries open free-form payload keys and is deliberately NOT label-validated. Do NOT add rows to **this** table to declare a label set for such a subtype: column 1 is the `--source` enum that `synthesize-release-learnings.sh` validates its `--source` argument against, and a third value there would be rejected by the read tool. Declare it in **§ 11.8.1** instead — a registry whose column 1 is a key rather than a `--source` value, parsed by the same col-2 filter rule and read by no `--source` consumer.

The auto-promotion predicate, the ≥ 2-distinct-version requirement, the `--apply` gate, and the `improvement.yml` CANDIDATE body are shared verbatim across both sources — a session-retro cluster promotes through exactly the same governance gate, never a direct change.

#### 11.8.1 Subtype payload-vocabulary registry

Column 1 here is a **registry key, NOT a `--source` value.** `synthesize-release-learnings.sh`
does not read this sub-table; its `--source` enum remains exactly the two values declared in
the § 11.8 table above. This sub-table exists because a subtype can owe a payload vocabulary
without being a pattern-detect grain — declaring it as a `--source` row would add a third
`--source` value the read tool rejects.

`append-pipeline-event.sh` parses this sub-table with the same rule it applies to the table
above: the key is the col-2 **Input filter**, the set is col-3. The parse is bounded by the
§ 11.8 heading, so this sub-table MUST stay under a `####` (or deeper) heading inside § 11.8.

| Registry key | Input filter | Labels recognized in payload | Field(s) clustered | Zero-state excluded from clustering |
|---|---|---|---|---|
| `qc4-05-result` | `--event-type release-synthesis --event-subtype qc4-05-result` | `invariant` / `verdict` / `files` | none — not a `--source` grain | n/a |
| `qc4-06-result` | `--event-type release-synthesis --event-subtype qc4-06-result` | `verdict` / `outcome_excerpt` / `evidence_anchor` | none — not a `--source` grain | n/a |
| `decision-superseded` | `--event-type decision --event-subtype decision-superseded` | `superseded` / `by` / `reason` | none — not a `--source` grain | n/a |

**Why every row here clusters nothing, and why that is enforced rather than chosen.** `synthesize-release-learnings.sh` filters `--source release-synthesis` to `--event-subtype learnings-triple`, so a QC4 row is excluded at the query layer before tokenization; `decision-superseded` is not a `release-synthesis` subtype at all, so no `--source` value reaches it. The `Field(s) clustered` cell records that enforcement; it does not create it. Making any of these participate in cross-release clustering would require a **third `--source` value**, which the paragraph above prohibits and the read tool rejects.

**Registering an exact `(event_type, event_subtype)` key binds THAT subtype only.** `labels_for` resolves the exact pair first and falls back to the type-level rung only when no exact row exists. `decision-superseded` is registered as an exact pair and `decision` declares no type-level set, so every *other* `decision` subtype still resolves to the empty set and stays **free-form** — registering one subtype's vocabulary does not silently impose it on its 21 siblings. That non-regression is asserted directly in `--self-test`, not left to inference.

**Charset contract.** The label tokens declared here are parsed with the charset `[A-Za-z0-9_-]`, which is **equal to** the write-side extractor's `[A-Za-z0-9_-]` and therefore satisfies the standing rule that the registry charset be a superset of the extractor's. It had shipped as `[a-z0-9_-]` — a strict subset — which held only by the coincidence that every declared token is lowercase today. Keeping the registry charset a superset of both the extractor's charset and every declared token is load-bearing: a narrower charset does not fail, it silently DROPS the label, and the conforming payload is then rejected as unrecognized. Widening was verified non-regressive by running the shipped parser over this schema under both charsets: 5 registry keys, byte-identical output.
