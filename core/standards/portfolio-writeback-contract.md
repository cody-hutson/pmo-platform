---
title: Portfolio Write-Back Contract — G7 Project-to-Portfolio Rollup
purpose: The G7 project-to-portfolio rollup publishing contract — the per-project 7-field schema, per-field cadence, staleness anchor, and PORTFOLIO.md section-schema map that ppm-agent emits, the deterministic composer renders, and the Cowork PORTFOLIO.md writer stages; and the portfolio-tier rule every portfolio-level surface selects its project set by, with the location of each portfolio's composed file (§7); and the organization tier the composer applies (§8), with the per-run rule by which every other surface learns the organization its run serves (§8.6).
type: standard
status: ACTIVE
reversibility: MODERATE / Confidence HIGH
consumers: weekly-status-rollup (Section 6 write-back composition); ppm-agent (per-project rollup-entity emission); the deterministic PORTFOLIO.md composer; the portfolio health-score freshness thresholds; the portfolio risk-profile aggregation; daily-status (multi-project selection, §7); health-check (rollup --scope portfolio, §7); project-initiator (Mode A registration and Mode B closure, §7); the per-run organization resolver (§8.6)
---
<!-- reference-durability: allow-link -->

# Portfolio Write-Back Contract — G7 Project-to-Portfolio Rollup

**Status:** Canonical (Stage 6 Engineering until merged)
**Owner:** `core/standards/portfolio-writeback-contract.md`
**Introduced:** release `pda-rollup-and-portfolio` — the G7 project-to-portfolio rollup-contract work item (project-data-architecture initiative, portfolio write-back layer).
**Architectural basis:** ADR-019 (compose-not-absorb) + the entity-roster freeze in [`../disciplines/project-entity-model.md`](../disciplines/project-entity-model.md) §4 (re-frozen at **20 entities** via ADR-245). The per-project rollup is a **COMPOSED read-surface over existing entities — NOT a roster entity**: the roster is frozen at 20 and this contract adds none. Each contract field READS its source entity and references that authoritative value; no field owns or duplicates one.

---

## §1 Purpose & Boundary

Project → portfolio rollup was implicit: `PORTFOLIO.md` was hand-synthesized by `weekly-status-rollup` Section 6 with no field contract, so skill-output drift propagated silently and the dashboard could read Green over a failing subsystem. This contract closes that gap. It defines **one** per-project publishing schema — a fixed set of fields, each typed, each with a cadence, each sourced from a frozen entity — so the deterministic composer renders `PORTFOLIO.md` sections **from fields**, not from agent-synthesized prose.

**Staging-only boundary (load-bearing).** This contract **STAGES composed content for the Cowork `PORTFOLIO.md` writer — it NEVER authorizes a Claude-side write into `projects/`.** `PORTFOLIO.md` is a Layer-2, Cowork-owned artifact ([`../rules/operations-bridge.md`](../rules/operations-bridge.md): Claude Code does not write any Layer-2 file). Every section this contract defines is composed content routed through `weekly-status-rollup` Section 6's existing human-in-the-loop checkpoint. No producer of this contract has an output path that resolves into `projects/`.

**Roster-rule exemption (explicit).** The per-project rollup record is a composed read-surface, so it is **exempt from `V-CORE-02`** (`entity_type` ∈ the frozen roster): its `entity_type: "Project Rollup (composed)"` is deliberately non-roster and is the composer's **discovery key** (`../deploy/tools/compose-portfolio.py`), not a roster claim — a roster-legal value would make the composer discover **zero** rollups. It is likewise exempt from **`V-CORE-03`/`V-CORE-03b`** (`lifecycle_state`) and **`V-CORE-06`** (`created_date`): the record carries no lifecycle of its own, and its freshness is carried by `last_published` per §3. No other Core rule is waived. **Honest enforcement status:** these rules are today *declared* L1-blocking in [`../schemas/entity-field-schemas.md`](../schemas/entity-field-schemas.md) §3.0 but are **mechanically unenforced** — the entire `V-CORE` family has **zero** executable references across the corpus's `.py`/`.sh` files, and the only executable reader of `entity_type` is the composer, which uses it as a discovery key rather than a validator. This exemption is therefore **governance-correctness**: it is stated so that a future mechanization does not fail a record the contract deliberately excludes. It closes no live enforcement gap and must not be cited as though it does.

**What this contract owns vs. what parameterizes it.** This contract owns the field set (§2), the `last_published` freshness field and the `[STALE]` render marker and the staleness **anchor definition** (§3), the `PORTFOLIO.md` section-schema map (§4), the portfolio-tier selection rule with the location of each portfolio's composed file (§7), the organization tier the composer applies (§8), and the per-run rule by which every other surface learns the organization its run serves (§8.6). The portfolio health-score work item supplies the threshold **values** that parameterize the one staleness mechanism in §3 — it introduces no second freshness field. The deterministic composer is the execution engine that renders §4 from §2; this contract is its input schema.

## §2 Per-project publishing schema (7 fields)

The per-project rollup entity (`[Project]_Rollup.md`, templated at [`../../operations/templates/project-rollup-template.md`](../../operations/templates/project-rollup-template.md)) carries exactly these seven fields. `Req` = required/optional. `Cadence` = the per-field refresh rhythm, drawn from the existing operational-artifact cadence vocabulary {daily, weekly, on-event}. `Source entity` names the frozen entity the field READS (entity numbers per [`../disciplines/project-entity-model.md`](../disciplines/project-entity-model.md) §4).

| Field | Type | Req | Cadence | Source entity (READS) | Notes |
|---|---|---|---|---|---|
| `status` | enum {`green`, `yellow`, `red`} (RAG) | Required | weekly (published) · daily (refreshed) | Project (entity 1) — `health_rag`; ppm-agent derives + maintains | worst-component dominance — the existing Section-1 health rule + the watermelon gate (`weekly-status-rollup` § Watermelon Scan); a subsystem `red` cannot roll up to portfolio `green`. Source is the **derived projection**, not a self-reported value: the bands and the transparent worst-component roll-up rule are owned by `comms-writer/references/channel-formats.md` § RAG Threshold Standards (ADR-065, retained owner), the metric→band **index** is `weekly-status-rollup/references/metric-registry.md` § Project Metrics, and composition is executed in `weekly-status-rollup` Section 1. `health_derived_date` is `health_rag`'s required companion stamp (V-PRJ-11) |
| `top_risks[]` | array&lt;{`risk`, `owner`, `mitigation`}&gt;, ≤ 5 | Required | weekly | RAID Item (entity 6) — `impact` / `owner_person_id` / `action_plan`; tracker-manager maintains | passive-voice-free triples (platform guardrail); `impact` is the field the portfolio-rollup query keys on |
| `key_dependencies[]` | array&lt;{`from`, `to`, `state`}&gt; | Required | weekly · on-event (break) | Cross-Project Dependency / XPD (entity 15) — `from_entity_ref` / `to_entity_ref` / `lifecycle_state` (`open → satisfied \| broken \| waived`); ppm-agent maintains | — |
| `capacity_signal` | {`utilization`: float, `gap_rag`: enum} | Required | weekly | Resource (entity 8) — `allocation_pct`; delivery-engine maintains | the effective-capacity + Demand-Supply-Gap synthesis is owned by `weekly-status-rollup` §7.5 + `capacity-model.md` §1/§9 — **cite that synthesis by reference; do not re-derive it** |
| `milestone_delta` | {`next_milestone`, `target`, `actual`?, `state`} | Required | weekly · on-event (state change) | Milestone (entity 2) — `milestone_name` / `target_date` / `actual_date` / `lifecycle_state` (`planned → in-progress → completed \| cancelled`); delivery-engine maintains | — |
| `cross_project_conflicts[]` | array&lt;{`conflict`, `projects_affected[]`, `owner`, `mitigation`}&gt; | Required | weekly · on-event (detect) | Cross-Project Resource Conflict / XRC (entity 16) — `conflict_id` / `competing_project_ids` / `person_id` (`detected → acknowledged → resolved`); delivery-engine maintains | makes §4 S6 (Cross-Project RAID) and S8 (Resource Conflicts) **fully contract-driven** — the composer renders them from this field, not from agent-synthesized prose |
| `last_published` | ISO 8601 datetime | Required | on every publish | rollup meta | the **single** freshness field — drives the `[STALE]` marker per §3; no parallel freshness field exists |

**Join keys (outside the seven).** Beside the seven contract fields the rollup carries two join keys, neither of which is a contract field: `project_id`, its join key to its Project record, and — when its Project names one — `portfolio_id`, the same value as that Project's `portfolio_id` (`../schemas/entity-field-schemas.md` § Project (PRJ)), the key §7 selects on. A project that names no portfolio gets **no** `portfolio_id` line: the key is never written empty, and never carries an inline comment (the shared frontmatter reader keeps a trailing `# …` as part of the value). Neither key counts toward the seven.

**Absent-source behaviour for `status` (no silent default).** `health_rag` is an **optional** Project field while the rollup's `status` is **required**. When a project carries no `health_rag`, `ppm-agent` **emits no rollup for that project** — an honest coverage gap, mirroring the composer's existing `Unclassified` honesty pattern for an unset `investment_class` (§4 S4). It **must never default to `green`**: a defaulted health value is indistinguishable from a derived one at the render surface, which is precisely the watermelon failure the watermelon gate (`weekly-status-rollup` § Watermelon Scan) exists to prevent.

**`completeness_score` is deliberately OMITTED.** No live producer emits it (0 producers / 0 consumers at authoring). A required field nothing populates is a spec-vs-reality defect; an optional stub invites divergence. The field is added atomically with its producer when a producer ships — not carried as an empty contract slot now.

**Drift detection.** A rollup field whose value type deviates from the type declared above is flagged for repair. The rollup is a composed surface: a field is valid only when it reads its named source entity's authoritative value.

## §3 The `[STALE]` staleness mechanism — pinned anchor

**Anchor (pinned by this contract).** A rollup's staleness age is measured as:

> **age = `today − last_published`, in BUSINESS days.**

The anchor is `today` (the current date at composition), **not** `max(last_published)` across projects. The fixed-`--as-of` form is scoped **only** to the composer's `--self-test` fixture (which pins a deterministic date so the fixture output is reproducible); in production the composer is invoked with **`--as-of=today`**. `weekly-status-rollup` Section 6 passes `--as-of=today` and, on an install that holds an active Portfolio record, `--portfolio <served portfolio_id>` at the projects root (§7).

**Unit is business days** (the calendar-vs-business-day ambiguity is resolved here to business days, uniformly):

| Threshold | Effect |
|---|---|
| age `> 3 business days` | render `[STALE]` inline next to the aged field in the composed `PORTFOLIO.md` section |
| age `> 5 business days` | auto-degrade the field (the health-score layer treats an auto-degraded field as not-Green) |

This contract owns the `last_published` field, the `[STALE]` render marker, and the anchor definition above. The portfolio health-score work item supplies the two threshold **values** (`3` and `5` business days) that parameterize this one mechanism — it does **not** invent a second freshness field.

**Idempotency.** Because age anchors on `today − last_published`, re-running the composer with the same `--as-of` over an unchanged rollup produces byte-identical output — the freshness computation is a pure function of `(as_of, last_published)`.

## §4 PORTFOLIO.md section-schema map (Part A — the shared composition anchor)

The deterministic composer renders these `PORTFOLIO.md` sections from the §2 fields. `[EXISTING]` = a section `weekly-status-rollup` already writes (extend in place); `[NEW]` = net-new. This is the ONE section schema the four portfolio write-back work items in this release compose — the composer engine, the health score, and the risk profile each render or populate a slice of it.

| Sec | `PORTFOLIO.md` section | State | §2 contract field(s) | Backing entity |
|---|---|---|---|---|
| **S1** | `## Portfolio Health Summary` (per-project row: Phase · Health RAG · Critical-Path · Go-Live · **Last-Validated**) | EXISTING → extend | `status`, `milestone_delta`, `last_published` | Project (1), Milestone (2) |
| **S2** | per-project `### Health Indicators` (Schedule / Scope / Quality / Stakeholders / Integration, **each resolved independently**, in a `Dimension · Status · Source` table; the composed roll-up line beneath the table carries `[STALE]` when aged, while a dimension cell rendering `UNSOURCED` carries no marker — §4.1 R2) | EXISTING | — (the five dimensions are derivation **inputs** to `health_rag`, not a §2 contract field; indexed by `weekly-status-rollup/references/metric-registry.md` § Project Metrics under a **non-1:1** mapping — Quality composes Risk + Integration Risk, and Stakeholders is an optional `UNSOURCED-DOMAIN` row that may not exist). Per-dimension backing is governed in **§4.1**; the composer resolves each dimension independently and renders `UNSOURCED` for any dimension no §2 field backs | Project (1) |
| **S3** | `## Capacity Dashboard` (per-project utilization + portfolio demand-supply gap RAG) | NEW | `capacity_signal` | Resource (8) |
| **S4** | `## Portfolio R-G-T Allocation` (Run / Grow / Transform shares; `Unclassified` coverage gap) | NEW | — (reads `PROJECT.md` `investment_class`) | Project (1) |
| **S5** | per-project `### Top Risks` (≤ 5 rows: risk · owner · mitigation) | EXISTING → extend | `top_risks[]` | RAID Item (6) |
| **S6** | `## Cross-Project RAID` (aggregated 6-column shell: `Type · Item · Owner · Mitigation · Source-Tier · Projects-Affected`; `Type` = source leg {Risk, Dependency, Conflict}, `Source-Tier` = `Project` for the RAID leg · `Portfolio` for XPD/XRC; a risk-bearing row missing an owner/mitigation renders an inline `[DRIFT: incomplete risk record]` repair flag) | NEW | `top_risks[]` + `key_dependencies[]` + `cross_project_conflicts[]` | RAID Item (6) + XPD (15) + XRC (16) |
| **S7** | `## Cross-Project Dependencies` | EXISTING | `key_dependencies[]` | XPD (15) |
| **S8** | per-project `### Resource Conflicts` | EXISTING | `cross_project_conflicts[]` | XRC (16) |
| **meta** | `Last Updated` (portfolio-level) + inline `[STALE]` markers | mechanism | `last_published` + per-field cadence | — |

**Coherence rules (bind every producer of this schema):**
- **One staleness mechanism.** §3 is the sole freshness apparatus: one `last_published` field, one `[STALE]` marker, one anchor. Threshold values parameterize it; they do not fork it.
- **One cross-project risk surface.** S6 is a single aggregated section. S5 (per-project) and S6 (cross-project) are distinct scopes of one risk model — composed, never duplicated. `cross_project_conflicts[]` makes S6/S8 render deterministically from fields.
- **Staging-only.** Every section is composed content staged via `weekly-status-rollup` Section 6's human-in-the-loop checkpoint (§1 boundary). No producer writes `projects/`.
- **One served portfolio per output.** Every section is composed from the served portfolio's member rollups only (§7); the section schema is identical for every portfolio, and the composed body never names the portfolio it serves. The one exception is the organization-level roll-up (§8.3): composed from the member rollups of every portfolio one organization owns, each selected as that portfolio's own run selects it, under the same section schema; its body names no portfolio and no organization, and it passes the same Section-6 checkpoint into `08-Generated/` rather than to the `PORTFOLIO.md` writer.

### §4.1 S2 Health-Indicator dimension → metric mapping (governed)

The five S2 dimensions are derivation **inputs** to `health_rag`, not §2 contract fields. This table is the single governed statement of which metric backs which dimension and which §2 field, if any, carries it. It is the SSOT the composer's `HEALTH_DIMENSIONS` table points at; the composer holds no second copy of the mapping's meaning.

| Dimension | Backing metric (and the source that metric reads) | §2 field carrying it | Renders today |
|---|---|---|---|
| Schedule | Schedule Performance Index (SPI) — `PROJECT.md` milestone %-complete + plan baseline (EVM tracker) | none | `UNSOURCED` |
| Scope | Scope — `PROJECT.md` + change log | none | `UNSOURCED` |
| Quality | **composes two metrics** — Risk (RAID Log) **+** Integration Risk (`PROJECT.md` Health Indicators + technical-analyst findings) | none — and `top_risks[]` cannot substitute: its type is `{risk, owner, mitigation}` with no severity, while the Risk band keys on *any critical risk unmitigated OR ≥3 high risks* | `UNSOURCED` |
| Stakeholders | Stakeholder Engagement — **optional**, unsourced at the metric registry, and no row for it exists today | none | `UNSOURCED` |
| Integration | Integration Risk — unsourced at the metric registry (`PROJECT.md` Health Indicators + technical-analyst findings) | none | `UNSOURCED` |

Two mappings are deliberately **not 1:1** and both are stated rather than smoothed over: **Quality** composes two metrics into one dimension, and **Stakeholders** has no metric row at all. A third asymmetry follows from the same table — Integration Risk backs two dimensions, while the Budget (CPI) metric backs none.

**R1 — A dimension renders its own resolved value or `UNSOURCED`.** It never borrows another dimension's value and never borrows the composed project RAG. Five dimension labels carrying one scalar present a single signal as five corroborating ones — the watermelon shape the watermelon gate (`weekly-status-rollup` § Watermelon Scan) and this contract exist to prevent.

**R2 — `UNSOURCED` carries no `[STALE]` marker.** The §3 freshness marker qualifies a value; a cell reporting the absence of a value has nothing for it to qualify. The composed project RAG rendered alongside the table does carry its marker, because it is a real value. This is why the S2 row above scopes the marker to the roll-up line rather than to the dimension cells: with every dimension unbacked, no dimension cell can carry `[STALE]` at all, and a schema row claiming otherwise would assert something the composer cannot produce.

**R3 — Backing arrives with its producer.** A per-dimension field enters §2 atomically with the producer that emits it, exactly as §2 states for `completeness_score`; it is never added as an empty slot so this table can read as delivered.

## §5 Emit / consume wiring

**Emit (ppm-agent).** `ppm-agent` maintains the Project entity, runs the daily processing cycle, and is the emitter for entity-lifecycle transitions. On its scheduled cadence it emits / refreshes the per-project rollup entity per this contract — **READING** each source entity (§2) and staging its value into the rollup field, never re-deriving an authoritative value the source entity owns. The emission rides the existing `TRACKER_UPDATE` carrier (`../../operations/skills/ppm-agent/SKILL.md` § 8.7 / § 8.8) — no new mechanism. The evidence gate binds unchanged: a source value that is `[ASSUMPTION – CONFIRM]` is surfaced as a "Decisions needed" line, not emitted.

**Consume (weekly-status-rollup).** `weekly-status-rollup` Section 6 CONSUMES the per-project rollup entity and composes the `PORTFOLIO.md` sections (§4) from the contract fields rather than re-deriving each field. In production the deterministic composer is invoked with `--as-of=today` (§3) and, on an install that holds an active Portfolio record, `--portfolio <served portfolio_id>` (§7), honors the `[STALE]` marker, and stages the result for the Cowork writer at the Section-6 human checkpoint. For the organization-level roll-up it is invoked with `--organization <served organization_id>` in place of `--portfolio` (§8.3).

## §6 Cutover & provenance

**Cutover discipline.** Applies to all portfolio write-back composition going forward. The contract is additive — it formalizes the schema the prior hand-synthesis already read; no data migration is required (the `PORTFOLIO.md` restructure replaces handwritten content in place).

**Reversibility:** MODERATE / Confidence HIGH — the contract, the template, and the skill wiring are git-revertable up to the release gate; the `PORTFOLIO.md` restructure is cosmetic (replaces handwritten content, no stored data lost).

## §7 Portfolio scoping

**Scope.** This section is the one portfolio-tier selection rule. Every portfolio-level surface — a surface that chooses which projects to compose, report, validate, register or close for a portfolio — selects its project set by this rule and cites this heading rather than restating it: the deterministic composer; `weekly-status-rollup` (the roll-up and Section 6); `daily-status` (a multi-project run); `health-check` `rollup --scope portfolio`; `ppm-agent` (a status answer and its rollup emission); and `project-initiator` (Mode A registration and validation, Mode B closure). It is a **read and selection rule**: it authors no Portfolio or Project record and gives no producer an output path into the operations tree (§1).

**Where it binds.** The composer applies this section in code, and only when it runs: production composition is operator-driven through `weekly-status-rollup` Section 6. Every other surface applies it in its own steps, so the surfaces' own text is this section's primary control and the composer's self-test is its executable half.

### §7.1 Inputs

- **Portfolio records.** A Portfolio record (entity 13) is a markdown file directly in `projects/_config/`, or in one folder below it whose name is a kebab slug, outside dot-leading paths, whose frontmatter `entity_type` is exactly `Portfolio`. The config folder's own `releases/` folder is not a record location, and a file nested deeper than one folder is not read (its portfolio's projects then read as unresolved). Its key set is the one `../schemas/project-schema.md` § Entity-Seeding Protocol enumerates at its Portfolio-tier step; its physical form is stated in `../disciplines/project-entity-model.md` § Storage-Location Map. A record is located by that key and its `portfolio_id`, never by its filename or folder — with one narrow exception: **a composed `PORTFOLIO.md` is never a Portfolio record**, so a file of that name that carries `entity_type: Portfolio` is a configuration error, and a record always lives in its own file. Its recommended home is its portfolio's folder (§7.5). Only a record whose `lifecycle_state` is `active` is served.
- **The portfolio count.** The install's active portfolios are the **distinct** `portfolio_id` values of its active records. Two active records with one `portfolio_id` count once and are reported to the operator as a duplicate (V-PORT-02). One `portfolio_id` held by records in different states — an active record and an archived one — is a configuration error, and so is a `portfolio_id` that names the config folder's own `releases/` folder.
- **Membership key.** A Project's optional `portfolio_id` (`../schemas/entity-field-schemas.md` § Project (PRJ)); the rollup carries the same value as its `portfolio_id` join key (§2). Both are read with one test, the kebab slug `^[a-z0-9][a-z0-9-]*$`. A `PROJECT.md` value that fails it — a trailing `# …` included — is **polluted**: the project is held out of every output and reported as such until the line is corrected. An empty `PROJECT.md` value reads as absent.

### §7.2 Membership

| Active portfolios | The project's `portfolio_id` | In the output of | Listed to the operator as |
|---|---|---|---|
| none | any | — unscoped: every active project, keyed or not, exactly as before — **except** that when the projects' `portfolio_id` values (the composer reads its rollups') name two or more portfolios, the run stops and names the Portfolio records to create — the remedy, since no scoped run is possible without them | a present key: unresolved |
| one (P) | absent, or P | P | — |
| one or more | another active portfolio Q | Q only | — |
| two or more | absent | no portfolio | unassigned |
| one or more | the id of an archived record | no portfolio | names an inactive Portfolio record |
| one or more | an id no record carries | no portfolio | unresolved `portfolio_id` (V-PRJ-05) |
| any | present but empty, not a kebab slug `^[a-z0-9][a-z0-9-]*$`, or written under a near-miss key name | the run halts — join-key drift; it does not when the rollup belongs to a closed or an archived organization (§8.5) | the drift line; of such an organization, a count |

A trailing `# …` on the `portfolio_id:` line is content to the shared frontmatter reader, so it fails the slug test. An empty key is never read as "no portfolio" — omit the key instead.

**Why a key naming no record is excluded even with one active portfolio.** It may name a second portfolio whose record does not exist yet. Excluding and listing it keeps that portfolio's projects out of the first portfolio's output while an install moves from one portfolio to two.

- **Nothing stops for a per-project state.** An unassigned, unresolved or inactive project, or one held for a polluted `PROJECT.md` key, is excluded from every output and listed to the operator; the run continues.
- **A rollup and its own `PROJECT.md` agree.** When a rollup's `portfolio_id` and its own `PROJECT.md`'s place the project in different portfolios — a project with no key, on an install with one active portfolio, is in that portfolio — the rollup is **held** out of every output until it is re-emitted, and reported. The composer applies this whenever its root holds that `PROJECT.md`.
- **Moving a project** to another portfolio is two acts, never an edit of `portfolio_id` alone: the project's row is removed from the old portfolio's composed file — with no closure recorded there, since the project is not closed — and registered in the new one's (`project-initiator`), and its rollup is re-emitted. Until it is, the rollup is held. When the move is to another organization, the migration harness does both acts (`../schemas/entity-field-lifecycle-matrix.md`, CW-8) and writes the rollup's `portfolio_id` in the same run as the project's, so the rollup is not held; ppm-agent then re-emits the seven fields.

### §7.3 The served portfolio

A run of a portfolio-level surface serves exactly one portfolio, **S** — or, with no active portfolio, runs unscoped. S is, in order: the portfolio the request names; else the portfolio of the project the run is anchored on; else, with one active portfolio, that portfolio. With two or more active portfolios, no portfolio named and no anchoring project, an interactive run asks which, listing them; a scheduled run produces one output per active portfolio.

A surface whose output stages in its anchor project (`health-check`) serves the anchor's portfolio and refuses a request that names another. When the named portfolio is not active, or the anchor project is unassigned, unresolved or inactive, the surface stops and reports it; it never falls back to serving another portfolio.

The calling surface passes S to the composer (`--portfolio`). The composer reads the Portfolio records under `<root>/_config/` itself and refuses a run that names a portfolio at a root holding no active record, or names none at a root holding one — so narrowing its `--root` cannot change membership.

### §7.4 Fail closed; report off the stakeholder surface

- No project enters a portfolio's output on a guess.
- **The report line.** Each surface states, in its own run summary or approval checkpoint, `Portfolio: <served portfolio_id, or unscoped> — unassigned: <project ids or none>; unresolved portfolio_id: <project ids or none>`. The composer writes the same leading fields to standard error, with what it alone can compute besides — the member count, the active Portfolio records, inactive, held and polluted-key projects, another portfolio's projects (counted, never named), and contract drift outside the served portfolio. With two or more organizations, §8.5 decides which of these ids the composer prints and which it only counts. The line is **never** in the stakeholder-facing output: the composed body is selection-only and names no portfolio, so a single-portfolio install composes the bytes it composed before.
- **Drift.** Join-key drift in any rollup halts every portfolio's run, because membership is undecidable. With two or more organizations a damaged rollup of a closed or an archived organization halts no run: no run composes its project, so it is set aside and counted (§8.5). Contract-field drift halts only the run of the portfolio its rollup belongs to, and is counted, not named, in every other run.
- **Cross-portfolio references.** In S's output, a member's cross-project reference (`key_dependencies[]` `from` / `to`; `cross_project_conflicts[]` `projects_affected`, a list or a comma-separated value) to a rollup the composer discovered outside S renders `[OTHER PORTFOLIO]` in its place — whether the reference is that project's `project_id`, an entity id that `project_id` prefixes (`<project_id>-…`), or exactly its `PROJECT.md` `id`. A `PROJECT.md` `id` matches exactly, never as a prefix, so a portfolio-neutral id that merely shares its first words is not rewritten; where a prefix matches both a member's `project_id` and another's, the longer one decides. This is defense in depth, not the selection guarantee: an identifier the composer did not discover renders unchanged, and free text is never rewritten.

### §7.5 Where each portfolio's composed output lives

| Install | Composed file |
|---|---|
| no active Portfolio record | `projects/_config/PORTFOLIO.md` |
| one or more active portfolios | `projects/_config/<portfolio_id>/PORTFOLIO.md`, one per active portfolio |

- **The folder** is the portfolio's output home, named by its `portfolio_id` (never by the record's `id`). It does not classify: membership stays by `portfolio_id`. A `portfolio_id` equal to an existing folder under `projects/_config/` that is not that portfolio's is a configuration error; the config folder's own `releases/` is reserved, and the composer refuses that id.
- **The folder file exists from the moment a portfolio is active.** A Portfolio record is seeded together with its folder and an empty composed file in the section shape (project-initiator creates one in the same shape on demand), so each active portfolio has exactly one composed file — which is what the configuration reader's portfolio rung counts.
- **Migration.** When an install gains its first active Portfolio record, `projects/_config/PORTFOLIO.md` is moved, whole and with its frontmatter, into that portfolio's folder. While it remains beside an active record, every portfolio-level surface stops and names the move — the composer exits 2 — and no surface composes into, registers in, or creates a per-portfolio file. An archived portfolio's folder is left as it is and read by no surface.
- **Staging.** A portfolio-level artifact a surface persists to `08-Generated/` keeps its name and is staged under a project that belongs to the served portfolio, for every portfolio alike — never under a project of another portfolio.

### §7.6 Data flow
<!-- design-artifact: flow-class=data-flow; name=portfolio-scoping; depicts=core/standards/portfolio-writeback-contract.md,core/deploy/tools/compose-portfolio.py,operations/skills/weekly-status-rollup/SKILL.md,operations/skills/ppm-agent/SKILL.md -->

```mermaid
flowchart LR
    prj[/"PROJECT.md — portfolio_id, optional"/] --> ppm["ppm-agent rollup emission — stamps portfolio_id beside project_id"]
    ppm --> rollup[/"Project rollup — project_id, portfolio_id and the seven fields"/]
    recs[/"Portfolio records — entity_type Portfolio, under the projects config folder"/] --> resolve{"Resolve the served portfolio — the calling surface, per §7.3"}
    resolve -->|"--portfolio S"| comp["compose-portfolio.py — read records, select per §7.2, cross-check PROJECT.md, render"]
    orgres{"Resolve the served organization — the calling surface, per §8.6"} -->|"--organization O — the organization-level run, §8.3"| comp
    orgs --> orgres
    stage -->|"organization-level roll-up, approved"| orgout[/"08-Generated in a member project — never a PORTFOLIO.md"/]
    recs --> comp
    orgs[/"Organization records — entity_type Organization, under the projects config folder"/] --> comp
    comp -.->|"exit 2: un-migrated organization data — names the add-organization tool"| stage
    rollup --> comp
    prj --> comp
    comp -->|"stdout: S's members only; stderr: the report line"| stage[["weekly-status-rollup Section 6 — human-in-the-loop checkpoint"]]
    hc["health-check rollup, portfolio scope — S is the active project's portfolio"] -->|invokes| stage
    stage --> writer[("Cowork writer")]
    writer --> out[/"PORTFOLIO.md in the served portfolio's folder; the config folder's own PORTFOLIO.md with no active record"/]
    recs --> direct["daily-status multi-project run; ppm-agent status; project-initiator Steps 5, 5a, B1, B6"]
    prj --> direct
    classDef automated fill:#D4EDDA,stroke:#28A745,color:#155724;
    classDef human fill:#D1ECF1,stroke:#17A2B8,color:#0C5460;
    classDef gate fill:#FFF3CD,stroke:#FFC107,color:#856404;
    classDef external fill:#E2E3E5,stroke:#6C757D,color:#383D41;
    class ppm,comp,hc,direct automated;
    class stage human;
    class resolve,orgres gate;
    class writer external;
```

## §8 Organization tier

**Scope.** This section is the organization-tier selection rule, and the deterministic composer is the reader that applies it: on top of the portfolio tier (§7), a composer run serves one organization and composes only that organization's projects. Every other surface that reads shared records learns the organization its run serves by the per-run rule in §8.6, which applies the same inputs and dispositions. Ownership itself — the owner key, `org(record)`, and how organizations are counted — is defined in [`../schemas/entity-field-schemas.md`](../schemas/entity-field-schemas.md) § 3.0d and is not restated here. The decision record is [`../ADRs/ADR-245-organization-boundary.md`](../ADRs/ADR-245-organization-boundary.md): its Decision item 3 sets when an unkeyed record is unassigned and when a surface stops, and its Decision item 7 sets the order in which the served organization is chosen.

### §8.1 Inputs

- **Organization records.** An Organization record is read from the record locations §7.1 names for a Portfolio record, by the same bounded read, and is located by frontmatter `entity_type` exactly `Organization`. The composer reads its `organization_id`, its `lifecycle_state` and its supersession edge. It accepts the edge in either carrier the frontmatter schema admits: a `relationships` entry of `type: SUPERSEDES`, or the `supersedes:` scalar. An edge's target resolves by `organization_id` first, then by the filename stem of an Organization record. The candidates are the Organization records plus every damaged file in those locations that may be one, as the next item sets out. With two or more candidates each defect below is a configuration error (exit 2): the organization count, which decides whether any key is read, is then undecidable. With one candidate the count is at most one under every reading, so a defect in it is reported on standard error, that record is not read, and the composed body and the report line are unchanged.
- **A damaged file is a candidate** when any of these holds:
  - its type key is a near-miss of `Organization`: the word in another case, in the British spelling, in the plural, with straight or curly quote marks at either end that are not one matching straight pair, or with a trailing comment;
  - its frontmatter carries `organization_id`, which only an Organization record does, and names no type;
  - only blank lines or a byte-order mark stand before its opening `---`, and the type key in that block is `Organization` or a near-miss of it;
  - it is empty, holds NUL bytes, cannot be read or is a dead link, and its name without `.md` is a kebab slug.

  A name is never enough on its own. A note that has text and no frontmatter is not a candidate, whatever it is called, and one stray invalid byte is not damage. A file that names another type is a record of that type. The last form is a suspicion, not an identification, so its message asks for the file to be restored or moved.
- **A record folder that cannot be read** is a configuration error at any count, because what it holds is unknown: `_config/` as a dead link, as a file, or as a folder that cannot be listed and searched, and the same for a slug-named entry in it other than `releases/`. With no `_config/` there is no record.

| Defect | One candidate | Two or more candidates |
|---|---|---|
| a type key that is a near-miss of `Organization` | reported | exit 2 |
| `organization_id` in a frontmatter that names no type | reported | exit 2 |
| frontmatter that opens below blank lines or a byte-order mark | reported | exit 2 |
| a slug-named file that is empty, holds NUL bytes, cannot be read or is a dead link | reported | exit 2 |
| a composed `PORTFOLIO.md` carries the record | reported | exit 2 |
| `organization_id` absent, not a kebab slug, or `neutral` | reported | exit 2 |
| `lifecycle_state` not `active`, `closed` or `archived` | reported | exit 2 |
| a supersession edge whose target resolves to no Organization record | reported | exit 2 |
| a record that supersedes itself | reported | exit 2 |
| two records carrying one `organization_id` | — | exit 2 |
| a fork: two records superseding one, or one record whose edges name two targets | — | exit 2 |
| a cycle across records | — | exit 2 |

- **The organization count.** Organizations are counted by `SUPERSEDES` chain head, in every lifecycle state (§ 3.0d).
- **Owner keys.** The composer reads `owner_org_id` on Portfolio records in every lifecycle state, and on a project's `PROJECT.md` as the fallback § 3.0d allows when the project's Portfolio carries none. It reads no key on a rollup. Each key read takes one disposition:

| The key | Disposition |
|---|---|
| absent or empty | unkeyed |
| not a kebab slug `^[a-z0-9][a-z0-9-]*$` — a trailing `# …` included | unreadable: polluted |
| `neutral` | unreadable: neutral |
| a slug no Organization record carries | unreadable: unresolved |
| an Organization's `organization_id` | that organization's chain head |

Two records holding one `portfolio_id` whose keys name different organizations make that portfolio's key unreadable: conflicting.

### §8.2 Zero or one organization

With zero or one organization the tier is inert: no key is read, no project is excluded for its key, and the composed body and the report line are the bytes they are without Organization records. A defect in a lone Organization record is reported on standard error and changes nothing else; only a defect among two or more candidates, or a record folder that cannot be read, stops such a run (§8.1).

### §8.3 Two or more organizations — the served organization

A portfolio-level run takes no organization flag. A portfolio belongs to exactly one organization, so the served portfolio decides the served organization, **O**:

| Run | O |
|---|---|
| scoped (`--portfolio S`) | the organization S's Portfolio record names; none when S's key is unkeyed or unreadable |
| unscoped (no active Portfolio record) | the one active organization; none when two or more are active, or none is |

The composer never falls back to another organization: a run whose S names none serves none. When O is closed or archived, no project is composed, and the report line counts O's own ids and does not name them (§8.5).

A project's organization is that of its Portfolio record, in any state; when that record carries no key, its own key; a carried key decides, and an unreadable key excludes the project as owner key unreadable. An unscoped run takes the portfolio from the rollup, but a project that §8.5's reading gives to a closed or an archived organization is another organization's there too, whatever its rollup names. Within the portfolio tier's output (§7.2):

| The project's organization | In the output | Listed to the operator as |
|---|---|---|
| O | yes | — |
| another organization | no | counted, never named |
| none — an unkeyed Portfolio and no key of its own | no | an unassigned project |
| the deciding key is unreadable | no | owner key unreadable, with the reason |

An excluded project's identifiers render `[OTHER PORTFOLIO]`, as §7.4 sets for another portfolio's projects. **Nothing stops for a record**: an unassigned project, an unassigned Portfolio record and an unreadable key are each excluded and reported, and the run continues.

**The organization-level run.** `--organization O` composes one organization-level roll-up: a distinct organization-tier output beside the per-portfolio roll-ups. It is not a run of a portfolio-level surface (§7.3) — it serves no portfolio and is never combined with `--portfolio` — so each portfolio roll-up still serves exactly one portfolio. The decision record is ADR-247.

- **Owned portfolios.** With two or more organizations, the active Portfolio records whose owner key resolves to O's chain head. An active record that is unkeyed, unreadable or conflicting is owned by no organization: it is listed, and its projects enter no organization-level roll-up. With zero or one organization the tier is inert (§8.2): every active portfolio is owned, and no owner key and no lifecycle state is read.
- **Members.** The union of the owned portfolios' member sets, each selected exactly as that portfolio's own run selects it (§7.2 and the table above). A project unassigned to any portfolio enters no organization-level roll-up, even when its own owner key names O. This is the coordination rule: the organization roll-up's subject rows are its portfolios' subject rows and nothing else.
- **Masking.** A member's reference to a discovered rollup outside the union renders `[OTHER PORTFOLIO]` (§7.4). A reference between two of O's own portfolios is not masked.
- **Refusals (exit 2, no body).** `--organization` with `--portfolio`; a root holding no active Portfolio record, so narrowing the root cannot change membership — worded by cause: at a root whose config folder holds Organization records the refusal names the missing Portfolio records and the remedy, to create them, each keyed to its organization; the un-migrated layout of §7.5; the one stop (§8.4); a value that is empty, not a slug, `neutral`, or carried by no Organization record. With two or more organizations a closed or archived O composes nothing; with zero or one no lifecycle state is read, so a lone closed organization composes every active portfolio's members. Field drift in a member halts the run (exit 1); drift elsewhere is counted, never named. A malformed Portfolio record refuses the run whoever owns it, because every project's owner hangs on the records; §8.5 sets what the message names.
- **Output.** §4's sections under the heading `Organization Dashboard`, naming no organization and no portfolio. It has no composed-file home (§7.5 is unchanged) and is never a `PORTFOLIO.md`: the calling surface presents it at its Section-6 checkpoint and stages it in `08-Generated/` under one of its member projects, and never under a project outside the members. An anchored run stages under its anchor and stops when the anchor is not a member; when the request also names an organization, the surface passes both to the resolver in one call and stops on exit 33 (§8.6). Any other run stages under the member with the lowest `project_id`, read from each member's `PROJECT.md`. When a shared home for cross-project roll-ups is defined, whichever of the two lands second keys that home by `organization_id`.
- **Report line.** §8.5.

### §8.4 The one stop

A run stops — exit 2, no body — when the install has two or more organizations, at least one shared record in any state, and no shared record carrying `owner_org_id`: the un-migrated organization state. The shared records are the records § 3.0d keys directly: the Portfolio records, read where §7.1 reads them; and the Person, System and Vendor records and the non-entity shared pages, found by the composer's existing corpus walk. A non-entity shared page is a page under `_pmo/` that meets the four conditions `core/schemas/frontmatter-schema.md` § Organization ownership sets: it carries no `entity_type`, it carries no `project_id`, it is not a generated navigation page, and it is not an installer-seeded `README.md`. A key that is present but unreadable counts as carried, and a project's own key does not count. The message names the remedy: run the add-organization tool, which creates the Organization records and keys the shared records. An install with two or more organizations and no shared record does not stop. The stop is tested after the configuration errors of §7 and §8.1 and after join-key drift (§7.4), and before selection.

### §8.5 The report line

With two or more organizations the composer appends to its §7.4 report line:

`; Organization: <O> (<N> organizations) — unassigned Portfolio record(s): <portfolio_id list or none>; unassigned project(s): <project id list or none>; owner key unreadable: <id (reason) list or none>; excluded, another organization: <count><aside><own>`

`<O>` is `none`, an `organization_id`, or an `organization_id` followed by ` [closed]` or ` [archived]`. `<own>` is there only when `<O>` is followed by one of those two; it is `; served organization's own, not named: <count>`. `<aside>` is there only when the run set a rollup aside; it is `; damaged rollup(s) set aside, of a closed or archived organization: <count>`. An unscoped run prints the line whenever the segment is present. With zero or one organization the segment is absent. The segment is never in the composed body.

The organization-level run (§8.3) prints its own line in place of the portfolio line, at every organization count:

`compose-portfolio: Organization: <O> (<N> organizations) — portfolios: <portfolio_id (member count) list or none>; <M> member rollup(s); unassigned: <project ids or none>; unresolved portfolio_id: <…>; names an inactive Portfolio record: <…>; held for re-emission (rollup key disagrees with its PROJECT.md): <…>; PROJECT.md portfolio_id polluted (remove the inline comment): <…>; unassigned Portfolio record(s): <portfolio_id list or none>; owner key unreadable: <portfolio_id or project id (reason) list or none>; excluded, another organization: <count>; contract drift outside the served organization: <count><aside><own>`

`<O>`, `<aside>` and `<own>` take the forms above; with zero or one organization `<O>` is the bare `organization_id` and the other two are absent, because no lifecycle state is read. `<M>` is the number of rollups the body composes, and equals the sum of the portfolio counts. An unreadable key is listed under `owner key unreadable` with its reason. The line is never in the composed body.

**Which ids are printed.** With two or more organizations one rule holds for every project and portfolio id in every list of both lines, the §7.4 fields included:

| The id belongs to | In the line |
|---|---|
| O, while O is active | named |
| O, while O is closed or archived | counted in `<own>` |
| another organization, in any state | counted under `excluded, another organization` |
| no organization, or its owner key is unreadable | named |

So `excluded, another organization` adds two things: the projects of another organization that §8.3 leaves out of the output, and the project and portfolio ids of another organization that this rule leaves out of the lists.

- **A refusal that lists portfolios** serves no organization. It names those of every active organization, those of none and those whose key is unreadable, and closes the list with `not named, of a closed or archived organization: <count>` when there are others.
- **What the run was given** may be repeated: the `--portfolio` or `--organization` value stays in the line and in a refusal, whoever owns it. The check and the undo of a migration-harness run may name the files that run changed: the operator approved each of them by its path in the run's own preview.
- **Whose a project is, for a message that would name it.** One reading says it, for the project, its folder, its rollup and its ids. A polluted `portfolio_id` in its `PROJECT.md` tells nobody. Otherwise it goes as §8.3 sets, where a `portfolio_id` that no Portfolio record carries counts as none; and when neither its Portfolio record nor the project itself carries an owner key, it goes to the one organization whose `owned_paths` hold it, read from the workspace folder, the one that the projects folder lies in. A rollup with no `PROJECT.md` above it goes by that folder too. A key that is there and gives no organization leaves the project named. A tool may count more than this reading asks. Where a file may be placed is a stricter question, and the path resolver's.
- **How a listed id is placed.** A project goes by that reading; when it gives no organization, by the portfolio its rollup names. An unscoped run, which composes by the rollup's key, asks the rollup first, except for a project the reading gives to a closed or an archived organization. A portfolio goes by its record. One with no record goes by the projects whose rollups name it, and is named when one of them may be.

**What a stop or a notice may name.** With two or more organizations the same rule holds for a damaged file, its ids and the value found in it, in the composer and in every tool that reads through its functions:

| The damaged file | Whose it is | What the run does |
|---|---|---|
| a rollup, damaged in its `entity_type` or a join key | its project's, by the reading above — never by the damaged key | of a closed or an archived organization: every run sets it aside and counts it in `<aside>`. Any other: named, and the run stops where §7.4 says so |
| a Portfolio record, malformed or one id in two states | its own `owner_org_id`'s, each record by itself | every run stops (exit 2). Of a closed or an archived organization the message counts it, as `organization <id> [<state>]: <count> damaged Portfolio record(s), not named here`, and sends the operator to the preview of that organization's own export. Any other is named |

- **A file whose owner cannot be told is named**, and so is a file of an active organization: somebody has to mend it. The id of a portfolio in two states is named when one of its records may be named.
- **Nothing has to be mended while the organization is closed or archived.** No run composes the rollup, and the export copies the file as it is. When the organization is reopened, the file is named again, as §7.4 sets.
- **The export and the disposal of the organization that owns a damaged record name it**, in the operator's own terminal: the export in its preview, the disposal in the message that stops a `--list-to` run. A run for another organization does not.
- **A tool built on the composer's functions gets the counted text without asking.** A line of its own that names what an organization owns takes whose a project is from the same reading (`naming_rule`) and asks the same rule (`ended_owner`). An organization's id and state may always be said.

### §8.6 The per-run rule for surfaces other than the composer

**Scope.** Every surface other than the composer that reads shared records, or that opens, writes, moves or deletes a project's files — a skill, a scheduled task, an operator-local tool — serves one organization per run, and learns which by asking the per-run organization resolver, `core/deploy/tools/resolve-run-organization.py`. It never derives the answer itself. The resolver applies §8.1's inputs and dispositions in the order ADR-245 Decision item 7 sets, and it reads records only through the composer's own binding functions, so the composer and the resolver cannot disagree about a project's organization. It writes nothing. A portfolio's composed page is read under the same rule as its record: with two or more organizations, a run opens it only when the portfolio is in the `portfolios` of the answer.

**Input.** `--root <projects folder>`, which has no default, and the run's own inputs: `--org <organization_id>` when the request names an organization, `--project <path>` when the run is anchored on a project, both, or neither. A relative `--project` resolves against `--root`, never against the working directory.

**Order.** The first step that applies decides:

1. **Usage, configuration, the one stop.** No `--root`, or an empty `--org`, exits 2; a `--root` that is not a directory exits 3. Then a configuration error of §8.1, or, with two or more organizations, a malformed Portfolio record (§7.1), or the one stop (§8.4): exit 2, with the message and no answer. A damaged rollup stops nothing here: it is a notice beside the answer, on standard error and under `notices`, which names the file or counts it as §8.5 sets.
2. **Zero or one organization.** The rung is `inert`, and the run proceeds exactly as it does without Organization records (§8.2). No owner key and no anchor is read. Only `--org` is judged: an id an Organization record carries is `inert`, and any other id exits 13.
3. **Path validation.** `--project` names an existing path inside a project under `--root`; otherwise exit 3.
4. **The rungs, in order.** *Named*: the organization `--org` names, by its chain head. *Anchor*: the organization of the project `--project` sits in — its effective portfolio's, read by §7.1 and §7.2 (its own `portfolio_id`; when that is absent, the one active portfolio when exactly one is active), and when that Portfolio record carries no key, the project's own key (§8.3). *Only active*: with neither flag, the one active organization.
5. **Both flags.** Each is judged as its own rung, and a stop in either decides. When both name an organization, equal chain heads exit 0 with rung `named`, and different heads exit 33 `mismatch` with both heads in `reason`. Exit 33 never fires below two organizations.

**The answer.** One tab-separated line of ten fields:

| # | Field | Value |
|---|---|---|
| 1 | `class` | the class the exit code names |
| 2 | `reason` | the disposition or lifecycle state behind a stop; for `mismatch`, `named=<head>;anchor=<head>` |
| 3 | `organization_id` | the served organization's chain head |
| 4 | `lifecycle_state` | that organization's lifecycle state |
| 5 | `rung` | `inert`, `named`, `anchor` or `only-active` |
| 6 | `organization_count` | the organizations, counted by chain head (§8.1) |
| 7 | `active_organizations` | the active chain heads |
| 8 | `chain` | every `organization_id` whose chain head is the served organization's — only when an organization is served at a rung other than `inert` |
| 9 | `portfolios` | the active Portfolio records whose owner key resolves to the served organization — only when field 8 is filled |
| 10 | `unowned` | the active Portfolio records whose owner key is absent or unreadable, each as `portfolio_id:disposition` — on every answer at two or more organizations |

`-` marks a field that is empty or does not apply; no field is ever empty. With `--json` the answer is one object with these ten keys plus `notices` and `exit_code`; there a field that does not apply is `null` and an empty list is `[]`. At two or more organizations every active Portfolio record is in exactly one of three places: one active organization's `portfolios`, `unowned`, or the portfolios of a closed or archived organization. No list reports the third, because §8.3 composes nothing for such an organization.

**Exit codes.** Any code not in this table is an error, never a class.

| Exit | Class | When | The surface |
|---|---|---|---|
| 0 | `resolved` | an organization is served, or one organization makes the run `inert` | serves it; at `inert`, changes nothing |
| 10 | `neutral` | zero organizations | changes nothing (§8.2) |
| 11 | `unassigned` | the anchor project's deciding key is absent | stops |
| 12 / 13 / 14 / 15 | `unreadable` | the deciding key, or the named id, is polluted / unresolved / conflicting / neutral (§8.1) | stops, naming the reason |
| 30 | `choose` | two or more active organizations and no input | asks which; a run that cannot ask does not guess |
| 31 | `inactive` | the named or anchored organization is closed or archived | stops |
| 32 | `no-active` | no active organization and no input | stops |
| 33 | `mismatch` | the named and the anchored organization differ | stops |
| 2 | — | usage, a configuration error, or the one stop | stops and relays the message |
| 3 | — | `--root` or `--project` does not resolve | stops |

**Never falls back.** A stop is never followed by a later rung: a closed named organization does not fall back to the anchor's or to the only active one, and an unreadable anchor does not fall back to the only active one. A surface that stages or writes into an anchor project, and whose request also names an organization, passes both flags in one call and treats exit 33 as a stop. A caller that wants the named organization to win omits `--project`.

**A run on a project.** Before a run opens, writes, moves or deletes any file of a project, it asks the resolver with `--project <absolute project folder>`, and with `--org` when the request names an organization. `--org` takes an `organization_id`, or the exact name of an Organization record passed as its id, and never a client, vendor or other company the request mentions. The run finds the folder by its name or by a listing, not by opening a file in it. A skill that has to read `PROJECT.md` files to tell which project an item belongs to asks for each project first, reads only those that answer 0 or 10, and says how many it left out. A project that does not exist yet is not asked about: the run asks without `--project`, and a new destination is judged by its nearest existing parent folder. **One project:** on exit 0 or 10 it goes on; on any other exit it opens, writes, moves and deletes nothing of that project and tells the operator the class and the reason. For the two stops the operator can repair, the message also names the section of `docs/organizations.md` that says how: "Close, archive or reopen an organization" for exit 31, an organization that has ended, and "Which organization a run serves" for exit 11, a project with no owner. A scheduled run gives no output and says so in its run summary. **Several projects:** it asks for each one, leaves out every project that does not answer 0 or 10, and tells the operator how many. A file the run did not open is reported as not read, never as absent, empty or without a match, and a step that depends on it waits. A skill that calls another passes its answer on and says which project it asked about; the answer covers that project alone. When the resolver cannot run, the rule below for that case holds. With zero or one organization the run's output is unchanged.

**Locating the resolver, and when it cannot run.** A surface finds `core/deploy/tools/resolve-run-organization.py` under `PMO_SRC_ROOT`, else under the checkout it sits in, else under `<workspace-root>/pmo-platform`. When the resolver can run, the surface always calls it. When it cannot, the surface counts the Organization-record candidates as §8.1 defines them. At most one candidate: the run proceeds unchanged, as §8.2 allows. Two or more, or a count the surface cannot read: the run stops and hands the operator the resolver command to run. An undercount is the unsafe direction, so a damaged file counts and an unreadable count stops. A surface with no unchanged run to fall back to stops and relays the command.

**Report off the stakeholder surface.** The served organization, and a stop's class and reason, are reported to the operator, never in a stakeholder-facing body, as §7.4 sets for the portfolio tier.

## Provenance

The G7 project-to-portfolio rollup-contract work item in the `pda-rollup-and-portfolio` release (project-data-architecture initiative, portfolio write-back layer). Composes: the deterministic `PORTFOLIO.md` composer work item (renders §4 from §2), the portfolio health-score work item (supplies the §3 threshold values + the freshness hard-gate), the portfolio risk-profile work item (populates S6 aggregation), and the operational tier-taxonomy work item (the `project_id` kebab-case `*_id` convention the rollup entity conforms to).
