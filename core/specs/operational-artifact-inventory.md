---
title: Operational-Artifact Inventory (first-pass)
purpose: The first-pass inventory of the platform's operational artifacts under an incremental-fill posture — the per-artifact record in the project-data-architecture cross-surface contract.
type: spec
status: ACTIVE
reversibility: CHEAP / Confidence HIGH
consumers: the project-data-architecture cross-surface memory contract; operational-artifacts.md; the entity-derivation inventory (incremental-fill posture)
---
<!-- repo-integrity: allow-issue-ref -->
# Operational-Artifact Inventory (first-pass)

**Status:** Canonical (first-pass — incremental-fill posture)
**Owner:** `core/specs/operational-artifact-inventory.md`
**Introduced:** project-data-foundation initiative (2026-05-16) — project-data-architecture initiative, roadmap `<OPERATOR_INSTANCE_ROADMAPS_PATH>/project-data-architecture.md` (operator-local)
**Establishing scope:** N1 — first-pass operational-artifact inventory, W1 work-stream
**Architectural basis:** the Two-Axis Entity Lifecycle ADR (**RATIFIED** at Collective Review, 2026-05-16)
**Source-entity authority:** [`project-entity-model.md`](../disciplines/project-entity-model.md) (20-entity roster + owning-agent matrix, FROZEN)
**Consumers (downstream):** N2 (template standard — consumes this inventory to scope entity-derived templatization) · N3 (templatization harness — consumes the `⚠ FINDING-3` set as its known-exception register)
**Cross-references:** see [§7](#7-cross-references).

---

## AC Build-Checklist (AC-1..AC-5 + Finding-3 catch traceability)

This doc satisfies the five acceptance criteria plus the task-mandated Finding-3 structural catch. Transcribed from the FROZEN Stage-5 spec — **no re-design; transcription + instantiation only**.

| AC | Discharged by | Verification |
|---|---|---|
| AC-1 (≥40 artifacts × 5 classes) | [§5](#5-the-inventory) via the D7 recipe (~48 rows) | `grep -c` §5 data rows ≥ 40; all 5 `class` values present |
| AC-2 (every row →  source-entity or `[ASSUMPTION – CONFIRM]`) | [§2](#2-column-schema) col 3 + [§4](#4-source-entity-derivation-rule); mandatory | no blank `source_entity`; values ∈ {#1..20, `RENDERING (ownerless — ADR-044)`, `[ASSUMPTION – CONFIRM]`, `⚠ NO-ENTITY-HOME (FINDING-3)`} |
| AC-3 (template-status + schema-status + owning-skill populated or explicit) | [§2](#2-column-schema) cols 5,6,7; mandatory | no blank in cols 5/6/7; `absent`/`unknown` explicit |
| AC-4 (`tracker-schemas.md` pointer) | additive line in `tracker-schemas.md` §Purpose | pointer link resolves; distinct from prior line |
| AC-5 (first-pass header string) | [§1](#1-purpose) verbatim disclaimer | exact-string grep |
| **Finding-3 catch (task mandate)** | [§2](#2-column-schema) col 8 + [§6](#6-derived-signals)(b); mandatory-coverage | every §5 row has non-blank `reconciliation_flag`; `grep "⚠ FINDING-3"` returns the class population |

---

## 1. Purpose

This document is a **first-pass authoritative inventory** of every operational artifact produced or maintained in the operational space (Layer 2 `projects/`), mapping each artifact to its source entity (per [`project-entity-model.md`](../disciplines/project-entity-model.md), ), its current template status, its current machine-schema status, its owning skill/tool, and its file format. It is the **W1 work-stream** of the reframed project-data-foundation capability — the spine from which the template standard (N2, ) and the enforcement harness (N3, ) derive. It is a Layer 1 reference doc *about* Layer 2 artifacts; it does not instantiate or write any Layer 2 file (identical posture to how `tracker-schemas.md` defines the schema for Layer 2 trackers — no boundary violation).

> This inventory is a first-pass consolidation — not exhaustive; gaps are marked [ASSUMPTION – CONFIRM] and tracked for incremental fill (templatization harness keeps it live going forward).

## 2. Column Schema

The inventory uses an **8-column FROZEN schema** (transcribed verbatim from  D2). The -body seed (7 columns) is extended by one load-bearing column — `reconciliation_flag` — the **structural catch for the Finding-3 gap class**: every row carries it, so `grep "⚠ FINDING-3"` returns the full gap-class population by construction (not ad-hoc discovery).

| # | Column | Type | Controlled values | Derivation rule (deterministic — Stage 6 does not interpret) |
|---|---|---|---|---|
| 1 | `artifact` | string | canonical filename pattern or artifact name | Verbatim from the seed source (file-pattern for trackers; artifact name for generated/typed) |
| 2 | `class` | enum(5) | `core-tracker` · `methodology-variant-tracker` · `structural-file` · `generated-artifact` · `typed-plan` | §3 ordered discriminator decision tree (top-down, first match wins) |
| 3 | `source_entity` | ref \| flag | `#N <EntityName>` (1..20 per project-entity-model §4 roster) · `RENDERING (ownerless — ADR-044)` · `[ASSUMPTION – CONFIRM]` · `⚠ NO-ENTITY-HOME (FINDING-3)` | §4 primary-entity rule (a **rendering** is a read-time projection of owned entities — ADR-044 §Decision.2 — that holds no data of its own, so it is ownerless: `source_entity = RENDERING`, `owning_skill = none`) |
| 4 | `format` | enum | `.csv` · `.md` · `.json` · `.csv (+Confluence dual)` | From file pattern in seed source; RAID Log = dual per `tracker-schemas.md` §Confluence Dual-Format |
| 5 | `template_status` | path \| enum | `operations/templates/<file>` · `absent` · `[ASSUMPTION – CONFIRM]` | Match artifact against the `templates/README.md` Registered-Templates table + `deploy.sh TEMPLATE_SYNC_MAP`; populate path if registered, else `absent` |
| 6 | `schema_status` | enum(EAD-aligned) | `entity-derived` · `prose-only` · `absent` · `[ASSUMPTION – CONFIRM]` | `entity-derived` iff an `EAD(E,C,D,mode)` machine-schema file exists; else `prose-only` iff a prose schema exists in `tracker-schemas.md`/a `schemas/` doc; else `absent` |
| 7 | `owning_skill` | string \| enum | skill name · `unknown` | The **Maintains** agent of `source_entity` from  §6 (owning-agent matrix), cross-checked against `per-skill-output-contracts.md`; `unknown` if `source_entity` is a FINDING-3 flag |
| 8 | `reconciliation_flag` | enum | `clean` · `context-implicit` · `composite-multi-entity` · `rendering-ownerless (ADR-044)` · `⚠ FINDING-3 (artifact-element-no-entity-home)` · `[ASSUMPTION – CONFIRM]` | §4 / §6 — EAD-crosswalk completeness, **both directions**. **Mandatory on every row.** (`rendering-ownerless` = an ADR-044 read-time projection, ownerless by design — the I4-exempt set the ownership-collision check reads.) |

**Why 8 and not more (anti-gold-plating, first-pass discipline):** an `ead_readiness` 9th column was considered and **rejected** — EAD-derivability is a *pure function* of columns 3+6+8 (`source_entity` resolves ∧ `schema_status`≠absent-blocked ∧ `reconciliation_flag`∈{clean,context-implicit}). It is specified as a derived **rule** in [§6](#6-derived-signals), not a stored column, to keep the first pass lean and avoid a denormalized column that drifts. The free-text `Notes` annotation in §5 is not a 9th controlled column — it carries the D4a secondary-entity enumeration and the D4b OOS-3 content-lifecycle seam, exactly as the frozen anchor table format prescribes.

## 3. Class Taxonomy + Decision Tree

The 5 class definitions are **mutually exclusive by construction** — classification runs the decision tree top-down, first-match-wins (the discriminator-rule discipline; Stage 6 never guesses a class).

| Class | Definition | Discriminator (the deterministic test) |
|---|---|---|
| `core-tracker` | One of the 5 canonical operational trackers populated for **every** project regardless of `delivery_approach`; carry-forward operational memory | Artifact appears as a numbered **Tracker 1–5** in `tracker-schemas.md` |
| `methodology-variant-tracker` | A tracker populated **conditionally** per `delivery_approach`; named in the §Methodology Variation matrix | Artifact appears in the `tracker-schemas.md` §Methodology Variation "Applies to" column **and is not** a Tracker 1–5 |
| `typed-plan` | A `Plan`-entity instance (`content_lifecycle_pattern = Baselined (A)`) discriminated by `plan_type` | `source_entity` resolves to **#4 Plan** |
| `generated-artifact` | A skill-produced **on-demand** output (produced fresh per invocation, not continuously maintained) | Artifact appears as a Skill-N **Output Contract** deliverable in `per-skill-output-contracts.md` |
| `structural-file` | A non-tracker file that persists an entity's **own state record** as primary content; one-per-scope (not an append-event-log) | Default — none of the four tests above matched; the file persists a single entity's record (e.g., PROJECT.md ⊇ Project #1) |

**Decision tree (applied in this exact order):** ① numbered Tracker 1–5? → `core-tracker`. ② else in §Methodology Variation? → `methodology-variant-tracker`. ③ else `source_entity == #4 Plan`? → `typed-plan`. ④ else a `per-skill-output-contracts.md` Output-Contract deliverable? → `generated-artifact`. ⑤ else → `structural-file`.

## 4. Source-Entity Derivation Rule

**Primary rule:** `source_entity` = the entity (per [`project-entity-model.md`](../disciplines/project-entity-model.md) §4, 20-roster) whose **record the artifact primarily persists or aggregates**, cross-validated by the owning-agent matrix (the artifact's owning skill should be that entity's Create/Maintain agent — per project-entity-model §6). A **rendering** (ADR-044 §Decision.2 — a read-time projection of owned entities that holds no data of its own) resolves to no persisting entity: `source_entity = RENDERING (ownerless — ADR-044)`.

**Three sub-rules (all FROZEN):**

- **(a) Aggregator/composite artifacts** (e.g., Daily Status Log carries Blockers≈RAID Item + Decisions≈Decision + Actions + Meetings): `source_entity` = the dominant record-type entity; `reconciliation_flag = composite-multi-entity`; the row Notes enumerate the secondary entities. Do **not** force a single clean entity onto a genuinely multi-entity aggregator.
- **(b) OOS-3 Artifact-seam** (per §4 entity #9): generated artifacts that are *themselves* "Artifacts" (reports, packages, transcripts-as-files) → `source_entity = #9 Artifact`; the row Notes record `content_lifecycle = inherits-per-file (A/B/C)` — the reconciliation seam to `frontmatter-schema.md`. G3/G4 physicalizes; **noted, not resolved here**.
- **(c) No-entity-home** (the Finding-3 macro case): if no roster entity primarily persists the artifact's records (the artifact tracks a concept absent from the frozen 20-roster), `source_entity = ⚠ NO-ENTITY-HOME (FINDING-3)`. Do **NOT** add an entity (redefining the frozen surface is forbidden — Tier-2 SCOPE CHANGE territory, not a spoke action). Flag the row; downstream triage (N2/N3 or a future roster reopen) decides disposition.

**Ratified Communications-Tracker policy (Collective Review 2026-05-16, decision item 4):** the Communications Tracker has no entity home in the frozen 17-roster [18-roster since ADR-018, 2026-06-07; 19-roster since ADR-044, 2026-07-12; 20-roster since ADR-245, 2026-11-30 — no Communication entity added at any] — recorded as `source_entity: ⚠ NO-ENTITY-HOME (FINDING-3)`, `reconciliation_flag: ⚠ FINDING-3`, **flag + carry as `out-of-standard-until-reconciled` known-exception**. Entity-roster expansion (adding a Communication entity) is a SEPARATE downstream decision (future roster reopen / later milestone) — **NOT in scope**. The flagged row *is* the deliverable; it routes the gap to downstream triage.

## 5. The Inventory

8-column FROZEN schema (§2); rows instantiated from the D7 deterministic enumeration recipe (5 core-tracker + 21 methodology-variant + 6 structural-file + 10 generated-artifact + 6 typed-plan = **48 ≥ AC-1's 40 floor by construction**). Class assigned via the §3 decision tree; every column derived per §2; every row carries a non-blank `reconciliation_flag` (the mandatory-coverage invariant — the Finding-3 catch enforcement point).

### 5.1 core-tracker (5) — from `tracker-schemas.md` Trackers 1–5

| artifact | class | source_entity | format | template_status | schema_status | owning_skill | reconciliation_flag | Notes |
|---|---|---|---|---|---|---|---|---|
| `[Project]_Daily_Status_Log.md` | core-tracker | entity 6 RAID Item | .md | `operations/templates/daily-status-log-template.md` | prose-only | tracker-manager | composite-multi-entity | Aggregator (D4a): dominant=entity 6 RAID Item; secondaries entity 5 Decision, entity 7 Meeting, entity 10 Person. Operational producer cross-check: `daily-status` |
| `[Project]_Communications_Tracker.md` | core-tracker | ⚠ NO-ENTITY-HOME (FINDING-3) | .md | `operations/templates/communications-tracker-template.md` | prose-only | unknown | ⚠ FINDING-3 (artifact-element-no-entity-home) | **RATIFIED decision item 4** — no Communication entity in frozen 20-roster (unchanged by ADR-044, which added Finding not Communication); out-of-standard-until-reconciled known-exception; flag + carry; entity-roster expansion NOT in scope; do **NOT** add an entity |
| `[Project]_Open_Meetings_Tracker.md` | core-tracker | entity 7 Meeting | .md | `operations/templates/open-meetings-tracker-template.md` | prose-only | ppm-agent | clean | Owning-agent cross-check: file-router creates, ppm-agent maintains ( §6) |
| `[Project]_Transcript_Register.md` | core-tracker | #9 Artifact `[ASSUMPTION – CONFIRM]` | .md | `operations/templates/transcript-register-template.md` | prose-only | ppm-agent (route: file-router) | context-implicit | Passive search/reference index of transcript-Artifacts; `project_id` filename-implicit; "index not tracker" behavioral nuance (tracker-schemas.md Tracker 4 note) flagged, not forced |
| `[Project]_RAID_Log.csv` | core-tracker | entity 6 RAID Item | .csv (+Confluence dual) | `operations/templates/raid-log-template.csv` | entity-derived | tracker-manager | clean | **EAD pilot proven** ([`raid-log.schema.json`](../schemas/raid-log.schema.json)) — the **only** first-pass `entity-derived` artifact; `impact`/`action_plan` re-frozen first-class per the Stage 5 Option-A spec |

### 5.2 methodology-variant-tracker (21) — from `tracker-schemas.md` §Methodology Variation "Applies to" (dedup union across 7 archetypes)

| artifact | class | source_entity | format | template_status | schema_status | owning_skill | reconciliation_flag | Notes |
|---|---|---|---|---|---|---|---|---|
| `sprint-burndown.md` | methodology-variant-tracker | #2 Milestone `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | Scrum/XP; sprint≈milestone-scale, entity fit first-pass-uncertain. Relates to `sprint-tracker-template.md` (not individually registered) |
| `sprint-velocity.md` | methodology-variant-tracker | #2 Milestone `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | FROZEN  D4 illustrative anchor (verbatim): Scrum-only; entity fit first-pass-uncertain |
| `risks.md` | methodology-variant-tracker | entity 6 RAID Item | .md | absent | absent | tracker-manager | context-implicit | Methodology-scoped projection of the Risk subset of RAID Items |
| `decisions.md` | methodology-variant-tracker | entity 5 Decision | .md | absent | absent | tracker-manager | context-implicit | Methodology-scoped Decision view (sprint/iteration-keyed) |
| `flow-efficiency.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | Kanban flow metric; no frozen entity persists "flow efficiency" — first-pass deferred |
| `cycle-time.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | Kanban flow metric; first-pass deferred to downstream triage |
| `throughput.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | Kanban flow metric; first-pass deferred |
| `ci-health.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | XP engineering-health; no frozen entity home — first-pass deferred |
| `test-coverage.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | XP engineering-health; first-pass deferred |
| `pair-rotation.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | XP; relates to entity 8 Resource / entity 10 Person allocation — entity fit first-pass-uncertain |
| `milestone-status.md` | methodology-variant-tracker | #2 Milestone | .md | absent | absent | delivery-engine | context-implicit | Waterfall; directly persists Milestone records (Maintains=#2 Milestone → delivery-engine). Relates to `milestone-tracker-template.md` (not individually registered) |
| `phase-gate-log.md` | methodology-variant-tracker | #2 Milestone `[ASSUMPTION – CONFIRM]` | .md | absent | absent | delivery-engine `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | Waterfall; phase-gate≈milestone-checkpoint — entity fit first-pass-uncertain |
| `change-control-log.md` | methodology-variant-tracker | entity 5 Decision `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | Waterfall; change requests≈Decision records — entity fit first-pass-uncertain |
| `stage-boundary.md` | methodology-variant-tracker | #2 Milestone `[ASSUMPTION – CONFIRM]` | .md | absent | absent | delivery-engine `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | PRINCE2 end-stage-assessment; stage≈milestone-scale — first-pass-uncertain |
| `highlight-reports.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | PRINCE2 highlight-report; tracker-classed per §3② (in §Methodology Variation) before generated-artifact test — entity fit first-pass-uncertain |
| `issue-register.md` | methodology-variant-tracker | entity 6 RAID Item | .md | absent | absent | tracker-manager | context-implicit | PRINCE2 REQUIRED; methodology-scoped projection of the Issue subset of RAID Items |
| `lessons-log.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | PRINCE2 REQUIRED; no "Lesson" entity in frozen roster — **candidate no-entity-home**, first-pass deferred (NOT anchored as FINDING-3 by the Stage 5 spec; downstream triage decides) |
| `pi-objectives.md` | methodology-variant-tracker | #2 Milestone `[ASSUMPTION – CONFIRM]` | .md | absent | absent | delivery-engine `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | SAFe PI-cadence; PI≈milestone-scale — first-pass-uncertain |
| `art-metrics.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | SAFe ART predictability/program-velocity metric; no frozen entity home — first-pass deferred |
| `feature-progress.md` | methodology-variant-tracker | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | tracker-manager `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | SAFe; relates to #2 Milestone / #3 Workstream — entity fit first-pass-uncertain |
| `dependencies-map.md` | methodology-variant-tracker | entity 15 Cross-Project Dependency | .md | absent | absent | ppm-agent | context-implicit | SAFe; methodology-scoped projection of Cross-Project Dependency records |

### 5.3 structural-file (6) — CLAUDE.md Governance File Map + `projects/_config/`

| artifact | class | source_entity | format | template_status | schema_status | owning_skill | reconciliation_flag | Notes |
|---|---|---|---|---|---|---|---|---|
| `PROJECT.md` | structural-file | #1 Project | .md | `operations/templates/project-md-template.md` | prose-only | ppm-agent | clean | Project entity ⊇ PROJECT.md ( §2 D1); `project-schema.md` is the persistence dialect (prose schema, not EAD machine-schema) |
| `PORTFOLIO.md` | structural-file | entity 13 Portfolio | .md | absent | absent | weekly-status-rollup | clean | Portfolio-level → `projects/_config/`, one per portfolio in `projects/_config/<portfolio_id>/` once Portfolio records exist; a composed file, never the Portfolio record itself (`portfolio-writeback-contract.md` § Portfolio scoping); Layer-2 bridge file (Claude Code read-only per operations-bridge.md) |
| `SESSION_STATE.md` | structural-file | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | Session-continuity bridge file; no frozen-entity home — first-pass deferred (candidate no-entity-home, NOT anchored by the Stage 5 spec) |
| `CORRECTIONS.md` | structural-file | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | Cowork-owned behavioral-corrections config; no frozen-entity home — first-pass deferred |
| `SWAP_HANDOFF.md` | structural-file | `[ASSUMPTION – CONFIRM]` | .md | absent | absent | `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | account-switcher harness-written; no frozen-entity home — first-pass deferred |
| `key-terms-glossary` | structural-file | `[ASSUMPTION – CONFIRM]` | .csv | `operations/templates/key-terms-glossary-template.csv` | absent | `[ASSUMPTION – CONFIRM]` | `[ASSUMPTION – CONFIRM]` | Stakeholder glossary index; registered template but no frozen-entity home — first-pass deferred |

### 5.4 generated-artifact (10) — from `per-skill-output-contracts.md` Skill-N Output Contracts

**ADR-044 reconciliation applied (2026-07-12).** These 10 skill-produced deliverables split three ways per ADR-044's output classification: **(a) 5 renderings** — read-time projections of owned entities that hold no data of their own (executive status report, weekly status roll-up, decision briefing, daily-status Teams update, comms drafts) → `source_entity = RENDERING (ownerless — ADR-044)`, `owning_skill = none (ownerless by design)`, `reconciliation_flag = rendering-ownerless`; **(b) 1 missing-entity** — the build-reviewer findings register, whose records ARE `Finding` entities now that ADR-044 promoted the findings register (#19) → `source_entity = #19 Finding`, `owning_skill = pmo-qa-lead` (the §6 Maintainer), `reconciliation_flag = clean`; **(c) 4 genuine Artifacts** — deliverables that hold their own analytical content (change-impact assessment, technical-analysis report, requirements/FRD, traceability matrix) → `source_entity = #9 Artifact` (OOS-3 Artifact-seam), `owning_skill = ppm-agent (route: file-router)`, `reconciliation_flag = context-implicit`, `content_lifecycle = inherits-per-file (A/B/C)`. The producing skill is the per-skill-output-contracts.md cross-check (Notes). The **rendering set is the I4-exempt input** the ownership-collision check (deploy.sh Check 54) reads.

| artifact | class | source_entity | format | template_status | schema_status | owning_skill | reconciliation_flag | Notes |
|---|---|---|---|---|---|---|---|---|
| executive status report | generated-artifact | RENDERING (ownerless — ADR-044) | .md | `operations/templates/executive-status-report-prompt-template.md` | absent | none (ownerless by design) | rendering-ownerless | **ADR-044 rendering** (executive brief — read-time projection of owned status). Producer: ppm-agent / comms-writer |
| weekly status roll-up | generated-artifact | RENDERING (ownerless — ADR-044) | .md | absent | absent | none (ownerless by design) | rendering-ownerless | **ADR-044 rendering** (status update — read-time projection of owned entities). Producer: weekly-status-rollup |
| decision briefing | generated-artifact | RENDERING (ownerless — ADR-044) | .md | absent | absent | none (ownerless by design) | rendering-ownerless | **ADR-044 rendering** (read-time projection of owned Decision entities). Producer: ppm-agent |
| change-impact assessment | generated-artifact | #9 Artifact | .md | absent | absent | ppm-agent (route: file-router) | context-implicit | Producer: change-management. `content_lifecycle = inherits-per-file (A/B/C)` — OOS-3 seam |
| technical-analysis report | generated-artifact | #9 Artifact | .md | absent | absent | ppm-agent (route: file-router) | context-implicit | Producer: pmo-technical-analyst. `content_lifecycle = inherits-per-file (A/B/C)` — OOS-3 seam |
| requirements / FRD | generated-artifact | #9 Artifact | .md | `operations/templates/requirements-template.md` | absent | ppm-agent (route: file-router) | context-implicit | Producer: pmo-process-designer. `content_lifecycle = inherits-per-file (A/B/C)` — OOS-3 seam |
| traceability matrix | generated-artifact | #9 Artifact | .md | absent | absent | ppm-agent (route: file-router) | context-implicit | Producer: pmo-process-designer. `content_lifecycle = inherits-per-file (A/B/C)` — OOS-3 seam |
| build-reviewer findings register | generated-artifact | #19 Finding | .md | absent | prose-only | pmo-qa-lead | clean | **ADR-044 missing-entity → Finding (#19)**: the findings-register records ARE Finding entities; field schema = `entity-field-schemas.md` §3.19 (prose-only, no EAD JSON yet); Maintains(#19 Finding)=pmo-qa-lead (§6). Producers: build-reviewer / pmo-qa-auditor / pmo-technical-analyst |
| daily-status Teams update | generated-artifact | RENDERING (ownerless — ADR-044) | .md | `operations/templates/daily-status-update-framework-template.md` | absent | none (ownerless by design) | rendering-ownerless | **ADR-044 rendering** (status update — read-time projection). Producer: daily-status |
| comms drafts | generated-artifact | RENDERING (ownerless — ADR-044) | .md | absent | absent | none (ownerless by design) | rendering-ownerless | **ADR-044 rendering** (communications draft — read-time projection). Producer: comms-writer |

### 5.5 typed-plan (6) — `source_entity == #4 Plan`

All `source_entity = #4 Plan`; `owning_skill` = Maintains(#4 Plan) = `ppm-agent` ( §6); `reconciliation_flag = clean` (Plan entity directly persists these). `plan_type` discriminator value domain is **resolved at v3.37, ADR-059** — an OPEN discriminator whose registry is `entity-field-schemas.md` §3.4a (the 6 go-live subtypes + an extension slot). The `release` / `implementation` / `project` / `test` values below are the documented §3.4a OPEN-tail anchors (no longer G5-deferred).

| artifact | class | source_entity | format | template_status | schema_status | owning_skill | reconciliation_flag | Notes |
|---|---|---|---|---|---|---|---|---|
| `v[X.Y]_RELEASE_PLAN.md` | typed-plan | #4 Plan | .md | absent | absent | ppm-agent | clean | D4 illustrative anchor: `plan_type=release` (§3.4a OPEN-tail anchor — resolved at v3.37) |
| implementation plan | typed-plan | #4 Plan | .md | absent | absent | ppm-agent | clean | `plan_type=implementation` (§3.4a OPEN-tail anchor) |
| project plan | typed-plan | #4 Plan | .md | absent | absent | ppm-agent | clean | `plan_type=project` (§3.4a OPEN-tail anchor) |
| test plan | typed-plan | #4 Plan | .md | absent | absent | ppm-agent | clean | `plan_type=test` (§3.4a OPEN-tail anchor) |
| comms plan | typed-plan | #4 Plan | .md | absent | absent | ppm-agent | clean | `plan_type=comms` (§3.4a registered subtype) |
| training plan | typed-plan | #4 Plan | .md | absent | absent | ppm-agent | clean | `plan_type=training` (§3.4a registered subtype; operational-terminal `delivered`) |

**Row count:** 5 + 21 + 6 + 10 + 6 = **48** (≥ AC-1's 40 floor by construction). All 5 `class` values present. Every row carries a non-blank `source_entity`, `format`, `template_status`, `schema_status`, `owning_skill`, and `reconciliation_flag` (mandatory-coverage invariant satisfied).

## 6. Derived Signals

**(a) EAD-readiness rule (derived — not a stored column).** An artifact is **EAD-derivable** iff:

> `source_entity` resolves to #1..20 **∧** `schema_status` ≠ absent-without-entity **∧** `reconciliation_flag` ∈ {`clean`, `context-implicit`}

At first pass exactly **one** artifact satisfies this with a live machine-schema: `[Project]_RAID_Log.csv` (`entity 6 RAID Item` ∧ `entity-derived` ∧ `clean`). This is the precise signal N2 ( template standard) and N3 ( harness) consume to know which artifacts are ready for entity-derived templatization versus which are reconciliation-blocked.

**(b) Gap-class query (the Finding-3 structural catch).** The complete downstream-triage population is a single queryable set:

```bash
grep "⚠ FINDING-3" core/specs/operational-artifact-inventory.md
```

This returns every artifact whose `source_entity`/`reconciliation_flag` is `⚠ FINDING-3 (artifact-element-no-entity-home)` — the legacy-artifact-element-with-no-entity-home gap class, surfaced **by construction** (mandatory `reconciliation_flag` on all 48 rows), not by ad-hoc discovery. At first pass this returns the **Communications Tracker** (RATIFIED decision item 4 — `out-of-standard-until-reconciled` known-exception; entity-roster expansion is NOT in scope). N2 consumes this to scope entity-derived templatization; N3 consumes it as its harness known-exception register. Per-instance disposition is downstream's job — the inventory surfaces the class, it does not adjudicate each instance.

> **First-pass note on `[ASSUMPTION – CONFIRM]` rows:** rows flagged `[ASSUMPTION – CONFIRM]` on `source_entity`/`reconciliation_flag` are first-pass-unresolved crosswalks (not asserted gaps). They are deliberately distinguished from `⚠ FINDING-3` (an asserted reverse-gap). Several methodology-variant trackers (`lessons-log.md`, flow/metric trackers) and `projects/_config/` structural files (`SESSION_STATE.md`, `CORRECTIONS.md`, `SWAP_HANDOFF.md`) are **candidate** no-entity-home cases that the prior pass did not anchor as FINDING-3 — they are flagged for downstream triage, neither silently forced onto an entity nor silently asserted as gaps. The templatization harness drains these incrementally as their entities' field schemas land.

## 7. Cross-References

| Reference | Role relative to this inventory |
|---|---|
| [`project-entity-model.md`](../disciplines/project-entity-model.md) | **Source-entity + owning-skill authority.** §4 20-entity roster → `source_entity` col 3; §6 owning-agent matrix (Maintains) → `owning_skill` col 7. FROZEN derivation surface. |
| [`schemas/entity-field-schemas.md`](../schemas/entity-field-schemas.md) | Per-entity field/validation schemas — the `schema_status` tri-state alignment authority (entity-derived vs prose-only). |
| [`schemas/raid-log.schema.json`](../schemas/raid-log.schema.json) | The one first-pass `entity-derived` exemplar — EAD machine-schema for the RAID Log, derived from the RAID Item entity. |
| [`schemas/tracker-schemas.md`](../schemas/tracker-schemas.md) | Seed for the 5 `core-tracker` rows (Trackers 1–5) + the 21 `methodology-variant-tracker` rows (§Methodology Variation matrix). Carries the additive §Purpose pointer back to this inventory (AC-4). |
| [`schemas/per-skill-output-contracts.md`](../schemas/per-skill-output-contracts.md) | Seed for the 10 `generated-artifact` rows (Skill-N Output Contract deliverables) + the `owning_skill` cross-check. |
| [`templates/README.md`](../../operations/templates/README.md) | Registered-Templates table — the `template_status` col 5 derivation source. |
| the Two-Axis Entity Lifecycle ADR | Ratified Two-Axis Entity Lifecycle — the architectural basis the entity model (and thus this inventory's `source_entity` axis) hangs off. |
| the Collective Review decision record | RATIFIED Communications-Tracker disposition policy (item 4) applied in §4 / §5.1. |
| [`memory-architecture.md`](../disciplines/memory-architecture.md) | **Cross-surface memory read/write contract.** The SSOT for the read/write *class* of every operational surface (who reads/writes under what Autonomy Tier). [§8](#8-operational-state-lifecycle) is the *lifecycle* view of those same surfaces and points back at this contract's per-surface row for the read/write authority — reference-by-row, no duplication. |

---

## 8. Operational-State Lifecycle

**This section is ADDITIVE — §1–§7 (the FROZEN §2 schema, §3 decision tree, §4 derivation rules, §5 all 48 rows, §6 derived-signals, §7 cross-references) and the AC Build-Checklist are unchanged by it.** It adds the **over-time lifecycle dimension** — how each operational surface *grows, is cleaned, archives, and retires* — which is a different concern from the entity-crosswalk axis (`source_entity` / `schema_status` / `reconciliation_flag`) the §2 schema owns. The two axes compose without collision (the same orthogonality the four-axis reconciliation establishes): §5.3 = *which entity's record a surface persists*; the cross-surface memory contract ([`memory-architecture.md`](../disciplines/memory-architecture.md)) = *who reads/writes it under what authority*; this §8 = *how it grows/cleans/retires over time*. The read/write *class* of every surface below is **governed-by** that cross-surface contract (single-home); this section is **governed-by** it for read/write authority and owns only the lifecycle axis. The §5.3 `[ASSUMPTION – CONFIRM]` `source_entity` cells are **not touched** — §8 adds no `source_entity` claim; the lifecycle axis is decidable independently of the unresolved entity axis (downstream-triage-owned).

The table is keyed by **surface-class** (the §3 taxonomy values, with the `structural-file` class split into its named state files because they have *divergent* growth-patterns), **not** by the 48 §5 artifact rows: growth / cleanup / archive / retention are properties of the surface *class*, not of each artifact — every core-tracker grows append-event; every generated-artifact is inherit-per-file. A class-keyed table is therefore the non-denormalized home, the same anti-gold-plating logic the §2 "why 8 and not 9 columns" note applies. **To resolve any §5 artifact's lifecycle: look up its §5 `class`, then read the §8 row for that class** (for the four named `structural-file` state files, read the file-specific row).

| surface / class | growth-pattern | cleanup-trigger | archive-path | retention / retirement | lifecycle SSOT |
|---|---|---|---|---|---|
| **core-tracker** (Daily Status Log, Comms Tracker, Open Meetings, Transcript Register, RAID Log) | `append-event-log` | per-artifact cadence (RAID: closure→ARCHIVE; Comms: weekly cleanup; Daily Status: carry-forward roll) | in-file `ARCHIVE` / `CORE` section (RAID, Comms); register stays an index | **never purged** — closed items move to the in-file ARCHIVE split (RAID Log: closed items archived, never purged) | `OPERATIONS.md §Operational Artifacts` cadence column + [`tracker-schemas.md`](../schemas/tracker-schemas.md); Work-type row in the cross-surface memory contract |
| **structural-state-file → `SESSION_STATE.md`** | `single-record-overwrite` | session-end overwrite (the Session-End Checklist) | n/a — overwrite (prior state not retained in-file) | **bounded — current handoff only**; refreshed in place when stale (the trim rule below), never accreted | `OPERATIONS.md §CORRECTIONS Graduation & Expiry Protocol` neighbor + Work-type row in the cross-surface memory contract; CLAUDE.md §Session Management |
| **structural-state-file → `PORTFOLIO.md`** | `single-record-overwrite` (per-project rows updated in place) | project state change (Cowork writes) | n/a — overwrite | **bounded** — current cross-project health snapshot; Claude Code read-only (operations-bridge) | Work-type row in the cross-surface memory contract (Cowork auto-write); [`operations-bridge.md`](../rules/operations-bridge.md) |
| **structural-state-file → `CORRECTIONS.md`** | `append-correction` (grows per correction; **the unbounded-drift surface this section targets**) | **scheduled graduation/expiry review** (the OPERATIONS.md protocol below) + the existing Pattern-Review event trigger | graduated → corpus (encode-and-evict); expired → Pattern-Review Decision-Briefing record (ARCHIVE-first) then trim | **graduate (Learning→codified) or expire** — no correction sits un-reviewed indefinitely; mature → governance, stale-and-ungeneralized → retire | **`OPERATIONS.md §CORRECTIONS Graduation & Expiry Protocol`** ⟶ [`ADR-029`](../ADRs/ADR-029-memory-corpus-ssot-boundary.md) encode-and-evict; Learning-type row in the cross-surface memory contract |
| **structural-state-file → `SWAP_HANDOFF.md`** | `single-record-overwrite` | auto-overwrite at next swap (harness) | n/a — overwrite (snapshot only on manual preserve) | **bounded** — last-swap only; do not hand-edit (CLAUDE.md §Cross-account handoff) | Work-type row in the cross-surface memory contract (Tier-3 harness auto-write) |
| **generated-artifact** (status reports, briefings, FRDs, comms drafts, …) | `inherit-per-file` | `08-Generated/` **10-business-day** auto-archive sweep if unreviewed | promoted → target 01–08 folder; unreviewed → archived | **per-file lifecycle (A/B/C)** inherited from [`frontmatter-schema.md`](../schemas/frontmatter-schema.md); staging is transient | CLAUDE.md §08-Generated + [`frontmatter-schema.md`](../schemas/frontmatter-schema.md); the cross-surface memory contract notes `08-Generated/` is a transient surface, not memory |
| **typed-plan** (release / implementation / project / test / comms / training plans) | `append-only-history` (baselined; superseded retained) | phase-gate baselining (`operational → baselined-at-phase-gate → superseded`) | Artifact Register superseded rows (append-only) | **superseded rows append-only** (configuration-management history) — never deleted | `OPERATIONS.md §Configuration Management` + [`tracker-schemas.md`](../schemas/tracker-schemas.md); #4 Plan entity |

**Reading note.** The two named `structural-file` splits (SESSION_STATE / PORTFOLIO / CORRECTIONS / SWAP_HANDOFF) are broken out because they have divergent growth-patterns within the one `structural-file` §3 class (the §5.3 rows the first pass flagged `[ASSUMPTION – CONFIRM]` on `source_entity`) — this §8 resolves their *lifecycle* without touching those frozen §5.3 cells. The `lifecycle SSOT` column (col 6) names two homes per surface: the cross-surface memory contract row (the read/write authority) **and** the artifact's own over-time protocol (its lifecycle). Neither this section nor the contract copies the other's cells — the contract owns *who reads/writes under what authority*; this section owns *how a surface grows/cleans/retires*. Copying the lifecycle fields into the contract would itself be a shadow SSOT (the no-shadow invariant the contract's §3 forbids), so the contract references this lifecycle home and this section references the contract row.

**CORRECTIONS three-scope note.** The `CORRECTIONS.md` row above governs all three scopes of the
corrections model, which share one lifecycle. The **platform-wide file** `projects/_config/CORRECTIONS.md`
holds redirects that apply whatever the organization or project, and is read at session start after
CLAUDE.md. The **organization file** is `_config/CORRECTIONS.md` in an organization's home; it holds
redirects for every project of that organization, and is read next, in operations-rooted sessions that
serve that organization. `core/disciplines/memory-architecture.md` § 2 defines the home and says when it
is in use; until then, and with zero or one organization, there is no organization file. The **project
file** `[Project]/CORRECTIONS.md` holds redirects for one project, and is read after that project's
PROJECT.md. On the same claim, project > organization > platform-wide.

Every file grows `append-correction`, and a correction at any scope graduates to the corpus or expires
on the same terms, so no scope accumulates un-reviewed. The scheduled graduation/expiry review enumerates
the platform-wide file and the project files. The operator reviews an organization file in an
operations-rooted session that serves that organization, on the same cadence; the scheduled review does
not read it. Which file a new correction belongs to is a scope test, not a lifecycle difference: the
project file when it references a project's systems, people, cadence, or artifacts (it would not fire
for a different project); the organization file when it holds for every project of one organization but
not for another; the platform-wide file only when it holds whatever the organization or project. When
unsure, the narrower file is the safer home.

**SESSION_STATE.md trim rule.** `SESSION_STATE.md` is `single-record-overwrite` — bounded to the *current* handoff. It is refreshed (overwritten) at session-end per the Session-End Checklist, **never accreted**. This binds to the existing CLAUDE.md staleness signal ("if `Last Updated` is older than 2 business days, flag and recommend a full-state refresh"): a stale SESSION_STATE is **refreshed in place, not appended to** — prior-session state is not retained in-file (the durable record is git history plus the project artifacts the handoff points at, mirroring the cross-surface contract's "metadata + pointers only" posture for the sibling SWAP_HANDOFF). No new trigger is invented — this reuses the 2-business-day staleness flag already in CLAUDE.md and the Session-End Checklist already in SESSION_STATE.md.

## 9. Scheduled Tasks per Organization

**This section is ADDITIVE — §1–§8 are unchanged.** It lists each scheduled task by the class it takes under `core/standards/agent-handoff-framework.md` § 12 (Dimension 11 — Per-Organization Fan-Out): what it reads, what it does at two or more organizations, and the state it keeps per organization. At zero or one organization every task below runs exactly as before.

| task | how it is registered | reads organization data | at two or more organizations | per-organization state |
|---|---|---|---|---|
| `weekly-status-rollup` scheduled run | a scheduled task the operator registers, per the skill's § Generation Schedule | yes: every active project's roll-up and the Portfolio records | class 3: one run per active organization, each producing the roll-ups § Generation Schedule gives that organization | none kept between runs |
| `ambient-intake-sweep` | an automation registry row; entry point `core/standards/c2-intake-sweep-path-a.md` | yes: the `PROJECT.md` files it places by, inbox files once placed, transcripts and the trackers the intake steps write | class 3: a dispatcher plus one pass per active organization; before that, its placement step asks for each active project and reads only those that answer 0 or 10 (C2 § 11) | the run-log, keyed per organization (C2 § 11); the inbox and its cursor stay organization-neutral |
| `external-sync-path-b` | an automation registry row; entry point `core/standards/c3-external-sync-path-b.md` | yes: each project's tracked external keys | class 3: a dispatcher plus one pass per active organization (C3 § 12) | the snapshot and the run-log, keyed per organization (C3 § 12) |
| `organization-crossing-sweep` | an automation registry row; entry point `core/standards/organization-crossing-sweep.md` | yes: where every file under the projects root and every owned folder belongs, and the content and name of each file in the pass that owns it, with the names of the folders above it | class 3: a dispatcher plus one pass per active organization, plus one protection pass that serves none (`core/standards/agent-handoff-framework.md` § 12); inert below two organizations | the accepted findings, one file per organization, in the install-level home the placement standard registers as S-52 |
| scheduled `health-check timeline` and `generated-cleanup` | a scheduled task that names one project | one project's records | class 2: one run, no fan-out; the project decides, and each of the two asks the resolver about its project before it opens a file of it | none |
| the registry's `security-scan`, `-sentinel` and `platform-health-` rows | automation registry rows | no | class 1: unchanged; no resolver call | none |

A scheduled task added later classifies itself against `core/standards/agent-handoff-framework.md` § 12 in its own entry point and adds a row here.

## 10. Shared-Record Read Sites

A surface **reads** an organization when it returns, to a session or in an output, the content or the index row of a file that organization owns, or composes from one. A file that holds the work of several organizations, such as the handoff before the split, is read for each of them. Looking at an Organization record's id, state, owned paths or key in order to refuse, leave out or place something is not a read.

**This section is ADDITIVE — §1–§9 and the AC Build-Checklist are unchanged by it.** It lists every platform surface that reads shared records (`core/standards/portfolio-writeback-contract.md` § 8.4) — the Portfolio records; the Person, System and Vendor records; the non-entity shared pages under `_pmo/` — and every skill that opens a project's files. For each surface it records how the read happens and where the per-run rule (contract § 8.6) it follows is written down. At zero or one organization no row below changes what a run reads.

**How the list was found.** Skills are listed by folder, because no search can tell a skill that opens a project's file from one that only names it: each folder `<module>/skills/<name>/` with a `SKILL.md` in it has a row in the table or a reason under "Skills that read none", and `core/deploy/tests/test_context_surfaces_corpus.py` holds the fixed list of the skills that read. Every other surface is found by its words. The search below runs from the repository root over every skill, deploy and hook file, leaving out evals, tests and fixtures:

```python
import re,subprocess
pop=[p for p in subprocess.run(["git","ls-tree","-r","--name-only","HEAD","--","operations/skills","core/skills","release/skills","core/deploy","core/hooks"],capture_output=True,text=True,check=True).stdout.split("\n") if p and not any(x in p for x in ("/evals/","/tests/","fixtures/")) and p.endswith((".md",".py",".sh",".yaml"))]
pat=re.compile(r"people[- ]roster|person_id|vendor_id|system_id|person record|system record|vendor record|entity_type|_pmo/|people layer|people-coverage|owner_org_id|shared record|portfolio record|served portfolio|portfolio scoping|portfolio-writeback-contract|organization record",re.I)
hits=[p for p in pop if pat.search(open(p,encoding="utf-8",errors="replace").read())]
print(len(pop),len(hits)); print("\n".join(hits))
```

- **Counts at the last reconciliation:** 391 files searched, 60 hits; at the reconciliation before, when 22 of the skills that open a project's files did not name the contract yet, they were 391 and 38. Every hit is either a row of the table or a near-miss below, so the two lists together account for all 60.
- **Scope:** the search covers skills, deploy tools and hooks, and does not cover a procedure in a governance or standards text.
- **Sensitivity arm:** `operations/skills/ppm-agent/SKILL.md`, a known reader, is among the hits.
- **Specificity arm:** `core/skills/registry.md`, which mentions a roster but reads no record, is not.
- A later run that prints different counts means a surface was added or removed: read each new hit and give it a row or a near-miss reason.

| Surface | Shared records and project files it reads | Read | Edit scope | Where its rule lives | Basis |
|---|---|---|---|---|---|
| ppm-agent | Person (escalation owner); the project's Portfolio record; the project's trackers | direct | in scope | the skill's "Which organization this run serves" block, which its `## Role` points to | search hit |
| comms-writer | Person (named person, owner, Strategic Initiative sponsor); `PROJECT.md` and the project's trackers | direct | in scope | the skill's "Which organization this run serves" block, which its `## Role` points to | search hit |
| delivery-engine | Person (Mode D coverage query); `PROJECT.md` | direct | in scope | the skill's "Which organization this run serves" block, which its `## Role` points to | search hit |
| tracker-manager | Person (RAID owner, Decision maker); the project's trackers | direct | in scope | the skill's "Which organization this run serves" block, which its `## Role` points to | search hit |
| project-initiator | Portfolio; Person and `_pmo/` pages (people linking); `PROJECT.md` and the project's folder | direct | in scope | the skill's "Which organization this run serves" block, which its `## Role` points to | search hit |
| health-check (and its `references/mode-intents.md`, `references/rollup-mode.md`) | Portfolio; `PROJECT.md`, the project's trackers, transcripts, emails and generated files | direct | in scope | the skill's "Which organization this run serves" block, which its `## Role` points to | search hit |
| daily-status | Portfolio; the ambient-sweep run-logs, keyed per organization; `PROJECT.md` and the Daily Status Log | direct | in scope | the skill's "Which organization this run serves" block, which its `## Role` points to, and `references/ambient-sweep-digest.md` § 1 | search hit |
| weekly-status-rollup (and its `references/metric-registry.md`, `references/roll-up-input-coverage-checklist.md`) | Portfolio; Person (`owner_person_id`); the served portfolio's composed file; the `PROJECT.md` and trackers of each project it opens, a member or not | direct | in scope | its own SKILL.md: **Whose projects** at the head of § Inputs, which its `## Role` points to; § Organization-Level Roll-Up step 1; and the Person-read sentence after the S6 per-leg table | search hit |
| file-router | Organization (`owned_paths`, chain heads); Portfolio and Project (the destination's chain); the owner key in the item's frontmatter; the `PROJECT.md` of each active project that answers 0 or 10, each asked for first | through the per-run and per-path resolvers; `PROJECT.md` direct | in scope | the skill's "Which organization this run serves" block, which its `## Role` points to, and the first sentence of its Layer 2 | search hit |
| artifact-generator | `PROJECT.md`, the project's trackers and generated files; it also moves, promotes and removes generated files | direct | in scope | the "Which organization this run serves" section in its `## Role` | its `SKILL.md` names the file it opens |
| artifact-lint | the project's generated files, staged and promoted | direct | in scope | the "Which organization this run serves" section in its `## Role` | its `SKILL.md` names the file it opens |
| generated-cleanup | the project's generated files, staged and promoted, and artifact-lint's report | direct | in scope | the "Which organization this run serves" section in its `## Role` | its `SKILL.md` names the file it opens |
| change-management | `PROJECT.md` and the project's change documents | direct | in scope | the "Which organization this run serves" section in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-process-designer | related documents of the project: FDDs, ticket exports, RAID log, transcripts | direct | in scope | the "Which organization this run serves" section in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-technical-analyst | `PROJECT.md`; related documents of the project: ticket exports, RAID log, FDDs, transcripts | direct | in scope | the "Which organization this run serves" section in its `## Role` | its `SKILL.md` names the file it opens |
| intake-desk | `PROJECT.md` (`work_tracker:`) | direct | in scope | the "Which organization this run serves" section in its `## Role` | its `SKILL.md` names the file it opens |
| eval-writer | one research file in one fixed project | direct | in scope | the "Which organization this run serves" section in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-business-analyst | a requirements source, an FDD, a ticket export | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-knowledge-manager | `PROJECT.md`, the project's `07-Reference/` index | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-ocm-lead | `PROJECT.md`, RAID log, change matrix | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-portfolio-manager | `PORTFOLIO.md`, a project's RAID log; Portfolio and Person through ppm-agent and weekly-status-rollup | direct, optional; the records through a composed skill | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-product-owner | a backlog source | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-program-coordinator | a project's status framework, a tracker, the carry-forward log | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-program-manager | a project's RAID log, a program's metric registry; Person and Portfolio through ppm-agent and delivery-engine | direct, optional; the records through a composed skill | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-project-manager | the project's RAID log and milestone plan | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-release-train-engineer | the program board, a metric registry | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-scrum-master | a team's sprint board and velocity history, RAID log | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-technical-program-manager | a project's RAID log, a program's metric registry | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-tier-1-support | a project reference, a runbook or an FAQ | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-tier-2-support | a project reference, a runbook or a knowledge base | direct, optional | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| pmo-qa-auditor | a project's outputs, and a weekly sample of about five generated files | direct | in scope | the "Whose project it is" sentence in its `## Role` | its `SKILL.md` names the file it opens |
| the organization-level roll-up | Organization; Portfolio; the served organization's projects | direct | listed; owners: weekly-status-rollup § Organization-Level Roll-Up and the portfolio composer | contract § 8.3, § 8.5 and § 8.6 | listed by design |
| the scheduled fan-out | each run it starts reads as its skill does. Ahead of those runs, the intake sweep's placement step places files as file-router does: it asks for each active project and reads the `PROJECT.md` of those that answer 0 or 10 | through a composed skill | listed; owner: `core/standards/agent-handoff-framework.md` § 12, with entry points `core/standards/c2-intake-sweep-path-a.md` § 11, `core/standards/c3-external-sync-path-b.md` § 12 and `operations/skills/weekly-status-rollup/SKILL.md` § Generation Schedule | contract § 8.6 and framework § 12 | listed by design |
| `core/deploy/tools/compose-portfolio.py` | Portfolio; Person (the § 8.4 walk only) | direct | listed | contract § 8 | search hit |
| `core/deploy/tools/resolve-run-organization.py` | Organization; Portfolio; Project (entity-field schema § 3.0d) | direct | listed; it implements the rule | contract § 8.6 | search hit |
| `core/deploy/tools/resolve-path-organization.py` | Organization (`owned_paths`, chain heads); Portfolio and Project (the project chain); the owner key in the destination's and the payload's frontmatter, Person, System, Vendor and `_pmo/` pages included (entity-field schema § 3.0d) | direct, through the composer's binding API | listed; it implements the per-payload rule | ADR-245 Decision item 7, and entity-field schema § 3.0d | search hit |
| `core/deploy/tools/org-scan.py` | Organization (chain heads, lifecycle state); Portfolio and Project (a project move); the record a write replaces, Person, System, Vendor and `_pmo/` pages included | direct, through the per-path resolver | listed; it applies the per-payload rule to a write and to a filing, and refuses both for a closed or an archived organization | ADR-253, and ADR-245 Decision items 7 and 8 | search hit |
| `core/deploy/tools/sweep-organization-crossings.py` | Organization (chain heads, lifecycle state, `relationship`, and whether `protection` holds an entry); Portfolio and Project (the project chain); and the content of every shared record, Person, System, Vendor and `_pmo/` pages included, read only to match protection entries | direct in the pass that holds the file; placement through `resolve-path-organization.py`, matching through `org-scan.py`; the Organization fields in the dispatcher, through `core/deploy/generate-protection-needles.py` | listed; a protection read, exempt by ADR-245 Decision item 11. Its passes are divided per organization all the same | `core/standards/organization-crossing-sweep.md` § How a run is divided | search hit |
| `core/deploy/tools/stamp-node-frontmatter.py` and `core/deploy/tools/backfill-relationship-edges.py` | Organization (chain heads, lifecycle state, `owned_paths`); Portfolio and Project (the project chain, and the Portfolio record of a `_config/<portfolio_id>/` folder); the name and the frontmatter of every file under the projects root, its owner key included where its path does not settle the owner. Neither labels a `_pmo/` page | direct, through `resolve-run-organization.py`'s and `resolve-path-organization.py`'s binding APIs, loaded by path; the second tool asks through the first | listed; the operator's labelling tools. With two or more organizations neither lists or writes a file of a closed or an archived one, or a file that cannot be placed; each gives the two counts, and refuses with nothing written when the records cannot be read | contract § 8.6 | search hit for the first; the second is listed because it asks through it |
| `core/deploy/tools/build-doc-index.py` | Organization; Portfolio; Project (per indexed file inside a project, the per-path resolver's answer; at query time, the per-run resolver for `--organization`, and for a query and a dump the state of each file's organization, by its stored owner, its folder and its own key) | direct, through `resolve-path-organization.py`'s and `resolve-run-organization.py`'s binding APIs, loaded by path | listed; it stores the owner and never writes a key. With two or more organizations a query leaves out the files of a closed or an archived one and those that cannot be placed, a dump that would print one is refused, and a dangling edge is listed only for a file a query would show and otherwise counted (an update given no `--root` lists none) | ADR-245 Decision item 7 (per payload) and contract § 8.6 (the filter) | search hit |
| `core/hooks/block-org-write-guard.sh` | none itself: it hands the write to `org-scan.py` | through `org-scan.py` | listed; the write guard | ADR-253 | search hit |
| `core/hooks/block-scope-segregation.sh` | none itself: it hands the filing and the tracker's organization to `org-scan.py` | through `org-scan.py` | listed; the filing guard | ADR-253, and ADR-245 Decision item 7 | search hit |
| `core/deploy/tools/build-handoff-index.py` | Organization (id, lifecycle, chain heads; `owned_paths` through the per-path resolver), and the ids and names of the projects the shared handoff mentions, at the one-time split only | direct, through the composer's binding API | listed; it names one organization's handoff to a session, and the organization comes from the per-run resolver | § 11 | search hit |
| `core/deploy/tools/add-organization.py` | Person; Organization; the state of the organization of each file it would name or change | direct; whose a file is through `resolve-path-organization.py`'s and `resolve-run-organization.py`'s binding APIs, loaded by path | listed; organization-aware already. With two or more organizations it counts the files of a closed or an archived one, names none of them and writes into none, also when the spec lists that organization | `core/schemas/entity-field-lifecycle-matrix.md`, rows CW-7 and CW-8 | search hit |
| `core/deploy/tools/migration-harness.py` | every keyed record; the Organization record it closes, archives or reopens, with the portfolios and projects its preview names; for a move, every rollup, a Portfolio's projects, the old organization's home and the frontmatter of each file that moves | direct | listed; organization-aware already | `core/schemas/entity-field-lifecycle-matrix.md`, rows CW-7 and CW-8 and § 6.20 | search hit |
| `core/deploy/tools/export-organization.py` | every shared record of one organization, with the Organization record itself (lifecycle state, `owned_paths`, `policy`, `protection`); its rows of the people roster; the owner key of every file it places | direct; placement through `resolve-path-organization.py`, a roster row's owner through `core/deploy/generate-protection-needles.py` | listed; the operator's export tool. It reads the organization it is given, in any state, under ADR-245 item 11 | `docs/organizations.md` § Export an organization | search hit |
| `core/deploy/tools/dispose-organization.py` | the same records as the export tool, of one archived organization; the state and the chain of every Organization record; each project's portfolio, to see whether a staying one would change hands | direct; through the export tool's listing, the per-run and per-path resolvers and the composer's binding API, and a person's name's owner through `core/deploy/generate-protection-needles.py` | listed; the operator's disposal tool. It reads the organization it is given, only while that one is archived, under ADR-245 item 11 | `docs/organizations.md` § Dispose of an organization | search hit |
| `core/deploy/generate-protection-needles.py` | Person (the roster's names and hints, and each Person record's `full_name`, `aliases` and `owner_org_id`), every organization; Organization (`protection`) | direct | listed; a protection read, exempt by ADR-245 Decision item 11 | none | search hit |
| `core/deploy/extract-roster-needles.sh` | none itself: it runs the generator's `--apply`, with or without a roster | through the generator | listed; a protection read, exempt by ADR-245 Decision item 11 | none | search hit |

**Near-misses.** Each of these hits was read, and none reads a shared record:

- `core/deploy/deploy.sh`: the skills mirror map; the configuration reader's portfolio rung, which reads a setting from a composed `PORTFOLIO.md` page only when the per-run resolver counts fewer than two organizations, and to pick that page counts composed files, not records; a layout check; Check 85's count of Organization records; and the synthetic Organization records that the self-tests of Checks 84, 85 and 86 write. It reads no shared record itself: Check 84 runs the protection generator and Check 86 runs the sweep, and each tool's row covers its read.
- `core/deploy/lib-instance-path.sh`: resolves the roster's path and reads no record.
- `core/deploy/lib-leak-risk-modes.sh`: its match is the phrase "people roster" in its list of leak-risk files. It resolves the roster's path only to read and set the file's mode, and never reads the file's contents.
- `core/hooks/block-external-seam-shape.sh`: its match is the phrase "the destination system records".
- `core/hooks/lib/org-scan.sh`: its match is its count of Organization records, damaged ones included, which both organization guards take before they start the scan core. For that count it reads the frontmatter of the pages in `_config/`, and it acts on no other record.
- `core/hooks/git-pre-commit-pii.sh`: its match is advice text, which says to generate the protection list from the Organization records. It reads the generated list and no record.
- `core/deploy/tools/README.md`: tool documentation.
- `release/skills/build-reviewer/references/dimension-packs/pmo-platform-dimensions.md` and `release/skills/pmo-skill-refiner/references/pmo-platform-context.md`: they describe the Layer-2 read rules and read nothing themselves.

**Skills that read none.** None of these skills opens a shared record or a project's file:

- adr-helper: it names no project file.
- context-budget-auditor: its script measures two platform files and returns counts. It puts its report into the project it runs in.
- finops-usage-extractor: it reads Claude Code's own session logs, in another folder that is also named `projects`.
- pmo-skill-router: it names no project file.
- prompt-builder: it names no project file.
- session-retro: it names no project file.
- skill-compliance-auditor: it measures platform files. It puts its report into the project it runs in.
- build-reviewer: it names `PROJECT.md` only as a tier in a hierarchy it checks, and reviews what it is handed.
- implementation-planner: its one step that reads `PROJECT.md` is a deferred TODO, which the skill says not to implement yet.
- pipeline-triage: it names no project file.
- pmo-architect: its one line on project files says how to read an optional reference, and sends the agent to no project.
- pmo-data-engineer: as pmo-architect: how to read an optional reference, and no project to open.
- pmo-devops-sre: it names no project file.
- pmo-principal-engineer: as pmo-architect: how to read an optional reference, and no project to open.
- pmo-qa-lead: as pmo-architect: how to read an optional reference, and no project to open.
- pmo-release-manager: it names no project file.
- pmo-skill-editor: it names project files only in rules and examples for writing skills.
- pmo-skill-refiner: it names project files only in rules and examples for writing skills.
- pmo-skill-refiner-selftest-canary: it is pmo-skill-refiner's test skill and names no project file.
- pmo-software-engineer: as pmo-architect: how to read an optional reference, and no project to open.
- release-executor: it names no project file.
- release-hub: it names no project file.
- release-planner: it names no project file.
- roadmap-curator: it names no project file.
- pmo-wms-specialist: it reads its own shipped documents. What it needs from a project it gets through artifact-generator and intake-desk, and each of those asks.

**Declared, with no read site.** The entity model § 6 names change-management as a reader of Vendor records, pmo-technical-analyst of System records, and all PMO skills of Person and Organization records. change-management and pmo-technical-analyst have no step that opens such a record, and a skill's row names a Person or an Organization record only where it has one. A skill that gains such a step adds the record to its row. A skill listed under "Skills that read none" that gains a step opening a shared record or a project's file loses its reason there, gets a row, joins the test's fixed list, and carries one of the texts the rows above name.

## 11. Session Handoff and Its Index

**This section is ADDITIVE — §1–§10 and the AC Build-Checklist are unchanged by it.** It is the contract for the session handoff: which file holds it, which file a session may read, who writes each one, and what changes when the workspace serves more than one organization. `core/deploy/tools/build-handoff-index.py` implements it. Organizations are counted by supersession chain, as `core/deploy/tools/resolve-run-organization.py` counts them.

**Which file is the handoff.** The tool works out the state at every run, from the Organization records and from `projects/_config/SESSION_STATE.md` itself. Nothing stores it.

| state | when | `SESSION_STATE.md` is | an organization's handoff is |
|---|---|---|---|
| `inert` | zero or one organization; the file is not an index | the handoff | `SESSION_STATE.md` |
| `shared` | two or more; the file is not an index; an active organization has no home, or none is active | the one handoff, shared by every organization | `SESSION_STATE.md` |
| `unsplit` | two or more; every active organization has a home; the file is still a handoff | a handoff waiting for the one-time split | not served until the split has run |
| `split` | two or more; the file is an index, or every active organization has a home and the file does not exist yet | the handoff index | `_config/HANDOFF.md` in its home; none when it has no home |

With zero or one organization the handoff stays `SESSION_STATE.md` and there is no index. If the file is still the index of an earlier split, it is no handoff: every mode refuses with exit 2, writes nothing, and says what to do. Either an Organization record is missing or cannot be read, and is put right; or the workspace went back to one organization, and that organization's handoff is moved over the file, or, if it has none yet, the file itself is moved out of the projects folder (`docs/organizations.md`, "Going back to one organization after the split"). Two rules hold at every count: platform release records stay out of the handoff (the last part of this section), and an `--org` value that names no Organization record reads no handoff.

**The two artifacts.**

| artifact | home | writer | lifecycle | layer |
|---|---|---|---|---|
| handoff index | `projects/_config/SESSION_STATE.md`, in state `split` | `build-handoff-index.py --apply`, and nothing else | `single-record-overwrite`: regenerated whole from the records, never edited by hand | Layer 2 |
| organization handoff | `_config/HANDOFF.md` in the organization home | the operations-rooted session that served the organization, at session end | `single-record-overwrite`: the current handoff only; the § 8 trim rule applies to it as it does to `SESSION_STATE.md` | Layer 2 |

**The organization home** is stated in `core/disciplines/memory-architecture.md` § 2 and computed by `organization_home()` in `core/deploy/tools/resolve-path-organization.py`. It refuses a home inside the platform repository, a home that does not resolve to its own organization, and a home that is `projects/_config/` or contains it. While one organization's home is refused, the tool exits 2 in every mode that reads the homes.

**The index.** The first line is the generated-file header. The table has one row per organization, for the current record of each supersession chain, sorted by `organization_id`, with the columns *Organization*, *Lifecycle* and *Handoff file*. An organization with no home shows `no handoff home`. No field names a current, served or last-served organization, and there is no time in the file: the served organization is asked for at every run and stored nowhere.

**Read order.** A session reads the handoff index `projects/_config/SESSION_STATE.md` first. An operations-rooted session then has `core/deploy/tools/resolve-run-organization.py` resolve the served organization, and reads the one file `core/deploy/tools/build-handoff-index.py --served` names, which is the served organization's handoff. It opens no other organization's handoff, and a platform-engineering session opens none. The charter states the rest of the session-start order (`core/CLAUDE.md.template` § Session Management).

**What the session does with the answer.** The command runs from the platform repository, with `--org <organization_id>` or `--project <path>` when the run names one:

```bash
python3 core/deploy/tools/build-handoff-index.py --served --root <projects folder> --workspace-root <workspace folder>
```

| exit | meaning | the session |
|---|---|---|
| 0, with a path | this file is the handoff | reads it, unless it is `SESSION_STATE.md`, already read, and goes on |
| 30 | two or more organizations are active and none was named | asks which one, reads no organization's file until one is named, then runs the command again with `--org` |
| 5 | state `unsplit` | stops until the one-time split has run; this is the only stop |
| 4 | state `split`, and the served organization has no home | reads no organization's file, says why, and goes on with the platform-wide and project files |
| 31 | the organization, or the named project's organization, is closed or archived | the same as 4, and leaves that project's files unopened as well |
| any other | no organization was served (the per-run resolver's 10 to 15, 32 and 33), or the tool refused (2) or could not resolve a folder (3) | the same as 4 |

Where the tool cannot run, `SESSION_STATE.md` is the handoff if `projects/_config/` holds at most one Organization record, as `core/standards/portfolio-writeback-contract.md` § 8.6 counts them. If it holds more, or the file is still the index (its first line says `GENERATED handoff index`), the session does the same as at 4.

**Session end.** An operations-rooted session overwrites the file it was served, per that file's Session-End Update Checklist. A session that was served no file writes no handoff and says so in its summary. Where `SESSION_STATE.md` is the index, the session then runs `build-handoff-index.py --check`, and `--apply` when that exits 1.

**Keeping the index current.** `--check` exits 0 when the index is current or there is none to compare, 1 when it is stale and 5 in state `unsplit`, and names each active organization that has no home. `--apply` regenerates the index in state `split`; it writes nothing in state `inert`, and refuses in `shared` and `unsplit`, where it would overwrite a handoff. Both refuse an index left with zero or one organization. A stale index misroutes no session, because `--served` reads the records and never the index.

**The one-time split.** `--split-to <organization_id>` moves the handoff in `SESSION_STATE.md` to that organization's own file and writes the index. It waits until every active organization has a home: until then the file stays the shared handoff, no session stops, and `--check` and `--served` name the organizations without one. By default it previews, listing each project the file mentions with the organization that owns it. The projects of a closed or an archived organization are counted, not named: their row gives the organization, its state and the numbers of the lines in `SESSION_STATE.md` that name them, so that the operator can take those lines out. It refuses while any of the projects the file mentions is not the target organization's, and it never writes over an existing handoff. With `--apply` it first archives the file, byte for byte, as `projects/_config/.SESSION_STATE.md.pre-split-<run-id>`; the operator removes the archive after checking the split. The steps are in `docs/organizations.md` § Take on a client.

**At rest.** The index is organization-neutral to the per-path resolver, so `--check` is what covers it. An organization's handoff lies inside its `owned_paths`, so it resolves to that organization at rung `owned-paths`, before the file exists too.

### Session handoff flow
<!-- design-artifact: flow-class=agent-process; name=session-handoff-flow; depicts=core/deploy/tools/build-handoff-index.py,core/deploy/tools/resolve-run-organization.py,core/CLAUDE.md.template,core/governance/OPERATIONS.md -->

```mermaid
flowchart TD
  S["Session start"] --> I["Read _config/SESSION_STATE.md: the handoff index, or the handoff itself"]
  I --> P{"Operations-rooted session?"}
  P -- "no" --> N["SWAP_HANDOFF.md, CLAUDE.md, corrections, OPERATIONS.md, PROJECT.md"]
  P -- "yes" --> R{"build-handoff-index.py --served, which asks resolve-run-organization.py"}
  R -- "0: SESSION_STATE.md (inert or shared)" --> H0["The handoff is already read"]
  R -- "0: one organization's file (split)" --> H1["Read that organization's handoff, and no other"]
  R -- "30: none named" --> Q["Ask which organization; read no organization's file"]
  Q --> R
  R -- "5: unsplit" --> X["Stop until the one-time split has run"]
  R -- "31: closed or archived" --> NC["Read no organization's file; say why; leave that project's files unopened"]
  R -- "4 or any other exit" --> NH["Read no organization's file; say why"]
  H0 --> N
  H1 --> N
  NC -- "without that project's files" --> N
  NH --> N
  E["Session end"] --> F{"Was a file served?"}
  F -- "no" --> D0["Write no handoff; say so in the summary"]
  F -- "yes" --> W["Overwrite the served file"]
  W --> C{"Is SESSION_STATE.md the index?"}
  C -- "no" --> D["Done"]
  C -- "yes" --> K{"build-handoff-index.py --check"}
  K -- "0" --> D
  K -- "1" --> A["build-handoff-index.py --apply"]
  A --> D
```

### Session handoff data
<!-- design-artifact: flow-class=data-flow; name=session-handoff-data; depicts=core/deploy/tools/build-handoff-index.py,core/deploy/tools/resolve-path-organization.py,core/deploy/tools/resolve-run-organization.py,core/deploy/tools/add-organization.py -->

| data | producer | store | consumer |
|---|---|---|---|
| Organization records (`owned_paths`, lifecycle, supersession chain) | `add-organization.py`; the operator | `projects/_config/` | `build-handoff-index.py` and both resolvers |
| handoff index | `build-handoff-index.py --apply` | `projects/_config/SESSION_STATE.md`, in state `split` | every session at start; `--check` |
| organization handoff | the operations-rooted session, at session end | `_config/HANDOFF.md` in the organization home | that organization's sessions only |
| served organization | `resolve-run-organization.py`, at every run | not stored | `--served` |
| pre-split archive | `--split-to <organization_id> --apply` | `projects/_config/.SESSION_STATE.md.pre-split-<run-id>` | the operator, to undo the split |

### Platform release records

No handoff and no index holds a platform release record, at any organization count. Each has its own home:

| record | home |
|---|---|
| a skill's version | the `version:` field of its `SKILL.md`; `core/skills/registry.md` is the catalog that cites it |
| a shipped release | the release log |
| the state of a release in flight | the hub state (`core/standards/hub-session-continuity.md`) |

---

*First-pass inventory complete. Incremental-fill posture: the templatization harness keeps this live going forward; `[ASSUMPTION – CONFIRM]` rows drain as entity field schemas land. The roster, decision tree, and column schema are FROZEN transcriptions of Stage-5 spec — changes require the Inter-Stage Feedback Protocol.*
