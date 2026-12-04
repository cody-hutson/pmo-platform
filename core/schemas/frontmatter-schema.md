---
title: Frontmatter Schema — Document Ecosystem Metadata
purpose: Defines the Schema Layer of the document ecosystem — the entity model governing what the PMO tracks for operational K4 artifacts, their fields, valid relationships, and lifecycle states.
type: schema
status: ACTIVE
reversibility: CHEAP / Confidence HIGH
consumers: the document-ecosystem Storage Layer (frontmatter on operational K4 files); the SQLite index; file-router and health-check; platform-doc-frontmatter-standard.md (disjoint-population sibling)
---
<!-- reference-durability: allow-link -->
# Frontmatter Schema — Document Ecosystem Metadata

## Purpose

Defines the **Schema Layer** of the document ecosystem — the entity model that governs what the PMO tracks, what fields each entity has, what relationships are valid, and what lifecycle states apply. This is the source of truth for entity definitions. The Storage Layer (frontmatter on files, SQLite index) persists this schema. The Presentation Layer (Obsidian vault, Teams messages) renders it.

Frontmatter is the storage mechanism: YAML metadata that agents maintain on every file. The SQLite index is a disposable cache rebuilt from these fields.

**Predecessor:** Prototype evaluation (Phase 3) — proven fields: `type`, `managed_by`, `parent`, `health`, `phase`
**Grounding:** Design brief §9 (three domains), §14 (trust model), §15 (lifecycle model); C17 (12 relationship types, files-as-source-of-truth); C12 (three lifecycle patterns, artifact catalogs per gate); C02 (15-stage universal lifecycle)
**Three-Layer context:** See `document-ecosystem-design.md` §6 — this spec is the Schema Layer

## Consumers

| Consumer | Access | Purpose |
|----------|--------|---------|
| Agent skills (PPM Agent, File Router, Artifact Generator, etc.) | Read/Write | Maintain metadata during processing |
| SQLite index builder | Read | Rebuild index tables from frontmatter |
| Navigation layer generator | Read (via index) | Generate navigation pages from file metadata |
| Health check engine | Read (via index) | Validate completeness, consistency, freshness |
| QA Auditor | Read | Validate frontmatter contract compliance |

## Scope

- **Applies to:** all files in `projects/[Project]/01-08/` folders
- **Markdown files (.md):** embedded YAML frontmatter block (standard `---` delimiters)
- **Non-markdown files (.txt, .csv, .xlsx, .pdf, .docx, .html):** sidecar `.meta.yml` file (see Sidecar Specification below)
- **Exclusions:** navigation layer pages (`_pmo/`) have their own simplified frontmatter — except that the non-entity shared pages there carry the owner-key fields of § Organization ownership; governance files at `projects/_config/` are exempt (governed by CLAUDE.md tier system)
- **Generated-vs-source separation:** the `domain` (`source`/`managed`/`generated`, Category 6) and `folder` (`08-generated` vs `01-07`, Category 6) fields, together with the source-vs-generated field split, are the schema's canonical generated-vs-source boundary — a generated artifact is `domain: generated` + `folder: 08-generated`; a source artifact is `domain: source` + an `01-07` folder.

---

## Field Categories

Seven categories. Every file has core fields (required across all domains). Domain-specific fields apply based on the file's `domain` classification.

### Category 1: Identity

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `type` | String | Yes | See Type Taxonomy below | File classification — what kind of artifact this is |
| `managed_by` | String | Yes | Skill name (e.g., `ppm-agent`, `file-router`, `artifact-generator`) | Which skill maintains this file's frontmatter |
| `parent` | String | Yes | Project name or workstream identifier | Hierarchical parent in the portfolio→program→project→workstream chain |

**Type Taxonomy:**

| Domain | Valid Types |
|--------|------------|
| A (Source) | `transcript`, `fdd`, `test-plan`, `email`, `export`, `presentation`, `spreadsheet`, `plan`, `process-map`, `architecture-diagram`, `training-material`, `reference` |
| B (Knowledge) | `tracker`, `project-page`, `decision-record`, `risk-register`, `dependency-register`, `status-log`, `communications-log`, `meetings-log`, `transcript-register` |
| C (Synthesis) | `executive-summary`, `decision-package`, `readiness-assessment`, `weekly-rollup`, `daily-status-output`, `processing-run`, `draft-communication`, `sop`, `runbook`, `analysis` |

### Category 2: Lifecycle

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `lifecycle_state` | String | Yes | Per-domain state sets (see below) | Current lifecycle state |
| `lifecycle_changed` | ISO Date | Yes | `YYYY-MM-DD` | Date of last state change |
| `lifecycle_trigger` | String | No | Free text | What caused the last state change (e.g., `human-approval`, `staleness-detection`, `source-modification`) |

**Lifecycle States by Domain:**

| Domain A (Source Artifacts) | Domain B (Managed Knowledge) | Domain C (Synthesized Intelligence) |
|-----------------------------|------------------------------|--------------------------------------|
| `created` | `created` | `draft` |
| `draft` | `emerging` | `validated` |
| `active` | `current` | `published` |
| `superseded` | `needs-review` | `stale` |
| `archived` | `stale` | `archived` |
| | `superseded` | |
| | `archived` | |

**Lifecycle pattern mapping (C12):**
- Domain A files follow the **Baselined Document** pattern (formal state changes, explicit approval)
- Domain B files follow the **Living Document** pattern (continuous updates, no formal baseline)
- Domain C files follow a **hybrid** pattern (agent-initiated states + human-gated promotion) — full protocol in `domain-c-lifecycle-protocol.md`

**Content-maturity vs. promotion-location (the two-concern separation).** `lifecycle_state` is the canonical **content-maturity** field — *how authoritative the content is* (this is the Artifact's Axis-1 delegation per `project-entity-model.md §4 entity 9`; `artifact_state` is **deprecated** as a content-maturity carrier, see `lifecycle-states-canonical.md §3.2`). A generated artifact's **promotion-location** — *where the file physically sits* (`08-Generated/` vs. its promoted `01-07` folder) — is a separate, orthogonal concern carried by the `promotion_state` Domain-C field (see § Domain C below), **not** by `lifecycle_state`. The two vary independently: a `published` artifact may still be `staged`. Full protocol: [`artifact-workflow-protocol.md`](../artifact-workflow-protocol.md).

### Category 3: Provenance

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `id` | String | No | Stable slug: `<type-slug>-<project-slug>-<YYYY-MM-DD>-<nn>` (e.g., `decision-package-acme-2026-04-09-01`) | A **stable, filename-independent** artifact identifier, assigned at generation and never changed on rename/move. Decouples addressability from `original_filename` so a back-link survives a rename and a **missing back-link is a detectable dangling edge** (a referrer cites an `id` that resolves to no artifact). Distinct from the SQLite `file_id` (a disposable cache key, rebuilt per index) and from the tracker-row entity `id` in [`entity-field-schemas.md`](entity-field-schemas.md) (which identifies a RAID/decision *row*, not a generated *file*). **On a file that *backs* an entity record** — e.g. `PROJECT.md` backs the Project entity (`project-entity-model.md` §7 row 1) — `id` carries the **entity** id (V-CORE-01) and the artifact-id form above does not apply to that file. The two senses never co-occur on one file, so which one is meant resolves from whether the file is an entity backing file, never from the value's shape. The structured `source_ref` tracker field + `relationships[]` edge population that consume this id are defined by the **edge-population / emit contract** (see § Relationship Edge Population below); this row defines the `id` field, that section defines how writing agents emit the edges that resolve against it. |
| `created_date` | ISO Date | Yes | `YYYY-MM-DD` | When the file entered the ecosystem |
| `created_by` | String | Yes | Person name or skill name | Who created or ingested this file |
| `source_system` | String | No | `teams`, `jira`, `email`, `confluence`, `manual`, `agent-generated`, `smartsheet`, `sharepoint`, `gdrive`, `github` | Originating system. **This row is the canonical value domain for the system-of-origin concept platform-wide** — the entity-level external-identity field of the same name ([`entity-field-schemas.md`](entity-field-schemas.md) §3.0c) references this enum rather than restating it, and the external-sync path's snapshot names the same value domain in its own persistence dialect. The four members beyond the original six were added with the systems the platform mirrors against but could not previously name. |
| `original_filename` | String | No | Original filename | Preserved if file was renamed during routing |
| `generated_by` | String | No | `<skill-name> v<semver>` (e.g., `ppm-agent v6.3`) | The generating skill **plus its version** that synthesized this artifact **instance**. Distinct from `created_by`: `created_by` is *who* (person-or-skill name, no version) ingested/created the file; `generated_by` is the *versioned generator* of an AI-synthesized artifact, so a regression can be traced to the exact skill version that produced it. Recommended for any AI-derived artifact (Domain C in particular). Carries **dual semantics** across the template/instance boundary — see the dual-semantics note below. |
| `source_inputs` | Array | No | List of `TR-###` \| `MSG-###` \| source-file path strings | The list of **upstream human evidence** this artifact derives from — transcript-register IDs (`TR-###`), communication IDs (`MSG-###`), or source-file paths/filenames. The **cross-domain** provenance carrier (Domain A and Domain C); generalizes the Domain-C-only `synthesis_scope` (now its deprecated alias — see Domain C). Provenance scope (outward, to human evidence), distinct from the `parent_artifact` lineage edge (horizontal, to a generated artifact) — see Lineage Fields vs. Provenance Fields. |

### Category 4: Connections

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `relationships` | Array | No | Array of relationship objects (see below) | Explicit connections to other files |

**Relationship Object Schema:**

```yaml
relationships:
  - type: DEPENDS_ON           # One of the 7 MVP relationship types
    target: "target-filename"  # Filename (wiki-link compatible, no path)
    evidence: "SteerCo transcript 2026-03-15"  # What established this connection
    created_date: 2026-03-15   # When the relationship was identified
```

**MVP Relationship Types (7 of 12 from C17):**

| Type | Direction | Description | Example |
|------|-----------|-------------|---------|
| `GENERATES` | Source → Product | This file produced the target file | Transcript GENERATES decision-package |
| `DEPENDS_ON` | Dependent → Dependency | This file depends on the target for its validity | Test plan DEPENDS_ON FDD |
| `BLOCKS` | Blocker → Blocked | This file's state blocks progress on the target | Risk BLOCKS milestone |
| `SUPERSEDES` | New → Old | This file replaces the target file | FDD v2 SUPERSEDES FDD v1 |
| `BELONGS_TO` | Part → Whole | This file is part of the target entity | File BELONGS_TO project |
| `RELATES_TO` | Peer → Peer | General association without directionality | Risk RELATES_TO workstream |
| `ASSIGNED_TO` | Work → Person | This file is assigned to the target person/role | Action ASSIGNED_TO owner |

**Phase 2 expansion (not MVP):** `FOLLOWS_UP`, `PARTICIPATED_IN`, `ESCALATED_TO`, `AUDIENCE_OVERLAP`, plus 1 extension slot.

### Relationship Edge Population

The object schema above defines the **shape** of an edge; this subsection defines **who emits which edge, when, and how** — the write-time population contract that fills the otherwise-empty `relationships[]` on operational artifacts. The emit shape binds **byte-for-byte** to the object above and to the SQLite `relationships` table (`relationship_type` 7-verb `CHECK`, `UNIQUE(source, target, type)`) in [`sqlite-index-schema.md`](sqlite-index-schema.md), so the index builder ingests emitted edges with **no read-side change**.

| Emitting agent | Edge type(s) | Emitted at | Carrier |
|---|---|---|---|
| **file-router** | `BELONGS_TO` (target = resolved project) | Direction-1 Inbound + Direction-4 Cross-project routing write (Directions 2/3 do NOT emit — the artifact already carries its binding) | routed file's frontmatter (md) / `.meta.yml` sidecar |
| **ppm-agent** | `GENERATES`, `DEPENDS_ON`, `BLOCKS`, `SUPERSEDES` | §8.6 dependency scan + §8.7 cascades (promoted from transient Impact-Matrix rows to durable objects) | generated/affected artifact frontmatter; `GENERATES` `target` resolves to the child's stable `id` (stamped in the ppm-agent §3 header) |

**RAID rows are the carrier exception.** A RAID Log row is a CSV row with no frontmatter/sidecar, so its provenance is **not** a `relationships[]` edge — it is the dedicated RAID **`source_ref`** field (value domain `TR-###` | `MSG-###` | artifact `id`-slug | source-file path; see [`raid-log.schema.json`](raid-log.schema.json)), supplied by ppm-agent and written by tracker-manager on RAID `ADD`.

**Emit rules (invariant across agents):**
- `target` is a **bare filename or `id` — never a path** (the SQLite builder resolves `target` → `file_id`).
- **Evidence-gated:** an edge whose establishing evidence is `[ASSUMPTION – CONFIRM]` is **not** emitted; it surfaces as a decision-needed line. `BELONGS_TO` is the exception — a routed file's project is always safely derivable, so it is never suppressed.
- **Idempotent:** do not append a duplicate edge with the same `(source, target, type)` — the read table is `UNIQUE` on that triple.
- **Backfill of existing artifacts is additive and evidence-gated** — `BELONGS_TO` from the folder path is always recoverable; `GENERATES` / `source_ref` are backfilled only where a machine-recoverable evidence anchor exists (an in-header source id, a Transcript-Register row, or a legacy `Tags` back-link migrated to `source_ref`); unrecoverable provenance is **logged as an orphan-candidate, not guessed**.

### Lineage Fields vs. Provenance Fields

The horizontal-lineage scalar fields (`parent_artifact`, `sibling_topic`, `supersedes`/`superseded_by`) record edges *between generated artifacts* so parent→child and supersede relationships survive the session that created them. They are distinct from provenance, which records the *upstream human evidence* an artifact derives from. The table below fixes the boundary so the two are never conflated.

| Field | Points to | Direction | Class |
|-------|-----------|-----------|-------|
| `source_inputs` | Upstream human evidence (transcripts, messages, source files) | Outward from the AI/agent system | Provenance |
| `parent_artifact` | Upstream generated artifact in the lineage graph | Horizontal within AI/agent outputs | Lineage |
| `sibling_topic` | Scope descriptor for strict-sibling dedup match | Lateral — disambiguates siblings | Lineage |
| `supersedes` / `superseded_by` | Sibling artifact in a dedup/version chain | Horizontal, temporal | Lineage |

**Field vs. verb (composition).** These lineage entries are **scalar frontmatter keys**, NOT `relationships[]` MVP-type verbs. They **compose against** the 7 MVP relationship types above rather than extending them: a `supersedes:` scalar denotes the same edge a `type: SUPERSEDES` relationship entry expresses, but is the lightweight per-artifact carrier. No new enum value is added and the 7-MVP-type constraint is unchanged.

**`source_inputs` scope note.** `source_inputs` is a separate **provenance** scope (upstream human evidence, outward) and is **not** part of this lineage field set; it is **defined as a Category 3 Provenance field** (see Category 3 above) and is referenced here only to fix the lineage-vs-provenance boundary.

**`generated_by` dual-semantics note.** `generated_by` is a **dual-semantics field name** shared with the L4 template schema in [`template-protocol.md`](../standards/template-protocol.md) §4.2/§8. **Here (the artifact-instance schema) it is the versioned generating skill of a Domain-C instance** (e.g., `ppm-agent v6.3`); **there (`operations/templates/`) it is the template-authoring skill OR operator name.** Same field NAME, scope-localized value — NOT a naming conflict. This note satisfies the both-locations flag mandated by `template-protocol.md` §8.2 **drift-prevention rule 5** ("Dual-semantics field names MUST be flagged in BOTH locations"), and closes the §4.2/§4.3/§8.1 forward-reference that names this instance-side field as its comparison anchor. File scope distinguishes the two populations: templates at `operations/templates/`; instances at `projects/*/08-Generated/`.

**Decision:** keep `generated_by` (do not collapse into `created_by`-with-version), scoped to the creator≠generator divergence case — an artifact ingested by one actor then regenerated by a skill needs the versioned-generator trace a regression relies on; rationale per the dual-semantics note above (§ this file).

### Category 5: Trust

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `trust_category` | String | Yes | `evidence`, `controlled-truth`, `interpretation`, `working-context`, `historical-record` | Trust classification per design brief §14 |
| `evidence_quality` | String | No | `source`, `corroborated`, `inferred`, `assumed` | Evidence strength — extends existing evidence quality labels to file level |

**Trust Category Definitions (Brief §14):**

| Category | Meaning | Typical Domain | Example |
|----------|---------|---------------|---------|
| `evidence` | Original artifact or directly captured factual record | A | Transcript, signed-off design, export |
| `controlled-truth` | Explicitly accepted as current operational/governance view | B | Active RAID register, approved baseline, current scope |
| `interpretation` | Summary, comparison, analytical view, or inferred reasoning | C | Executive summary, impact assessment, contradiction analysis |
| `working-context` | In-progress or exploratory material not yet stabilized | A/C | Draft notes, scratch analyses, open questions |
| `historical-record` | No longer current but retained for audit trail or learning | A/B/C | Superseded designs, old summaries, closed project docs |

**Trust-lifecycle consistency rules:**
- `archived` lifecycle state requires `historical-record` trust category
- `draft` lifecycle state (Domain C) cannot be `controlled-truth`
- `published` lifecycle state (Domain C) can be `controlled-truth` if human-confirmed
- `superseded` lifecycle state shifts trust to `historical-record`

### Category 6: Classification

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `domain` | String | Yes | `source`, `managed`, `generated` | Three-domain classification (Brief §9). **`A`/`B`/`C` are DEPRECATED aliases** of `source`/`managed`/`generated` (mirrors the `synthesis_scope → source_inputs` deprecation-alias pattern). During the migration window, readers MAY find either vocabulary; writers SHOULD emit the human-readable value. Migration tail (emit sites in `agent-processing-contracts.md` + the `sqlite-index-schema.md` domain CHECK/queries + the `entity-field-schemas.md` V-ART-04 enum) is sequenced in the build; on completion, exactly **one live vocabulary** (`source`/`managed`/`generated`) carries the concept (duplicate-source-discipline §1). Enum-validating consumers accept the union `{source, managed, generated, A, B, C}` during the window. **Which `domain` this is:** concept 2 (artifact-provenance) of the six the bare token names — see `core/specs/domain-token-registry.md`. It is not the template-provenance `domain` (`project`/`software`/`platform-internal`), though both are called *"three-domain classification"*; that one classifies a template structure, this one classifies an artifact instance. |
| `file_format` | String | Yes | `md`, `txt`, `csv`, `xlsx`, `pdf`, `docx`, `html` | File format for index queries |
| `project` | String | Yes | Project name | Project this file belongs to |
| `folder` | String | Yes | **Legacy 8** (DEPRECATED): `01-governance`, `02-design`, `03-testing`, `04-operations`, `05-transcripts`, `06-emails`, `07-reference`, `08-generated` · **New closed 5-bin set** (ADR-080): `1-Governance`, `2-Delivery`, `3-Operations`, `4-Evidence`, `5-Reference` + transient `_inbox`, `_generated` + the NON-BIN sentinel `_project-root` | Originating folder in the project structure. **The legacy 8-folder taxonomy is being reshaped to the closed 5-bin set (ADR-080)** via the additive-union deprecation-window pattern (mirrors the `domain` A/B/C→source/managed/generated migration above). During the migration window, enum-validating consumers accept the **union** `{01-governance, 02-design, 03-testing, 04-operations, 05-transcripts, 06-emails, 07-reference, 08-generated, 1-Governance, 2-Delivery, 3-Operations, 4-Evidence, 5-Reference, _inbox, _generated, _project-root}`; writers scaffolding new projects SHOULD emit the new closed-set value. **`_project-root` is a NON-BIN SENTINEL, not a sixth bin (ADR-139):** it names a project's own governance files (`PROJECT.md`, `README.md`, `CORRECTIONS.md`), which sit at the project ROOT and in no bin at all. ADR-080's closed-set invariant is therefore unchanged — the value describes a location *outside* the taxonomy rather than adding a member *to* it, which is why it carries the `_` prefix the schema already uses to mark a non-bin area. Agents route into the five bins and never into `_project-root`. Migration tail (`sqlite-index-schema.md` folder queries, `entity-field-schemas.md` V-ART folder rule, `agent-processing-contracts.md` emit sites, `artifact-workflow-protocol.md` promotion rule) is sequenced in the build; on convergence, exactly **one live taxonomy** (the 5-bin set) carries the concept (duplicate-source-discipline §1). Existing-project migration is deferred. 8→5 mapping: `01-governance`→`1-Governance`; `02-design`+`03-testing`→`2-Delivery`; `04-operations`→`3-Operations`; `05-transcripts`+`06-emails`→`4-Evidence`; `07-reference`→`5-Reference`; `08-generated`→`_generated`. |

### Category 7: Tags

Tags serve dual purpose: graph cluster anchors in Obsidian (green nodes that visually group related files) and search/filter targets. Applied by agents during processing, not manually by humans.

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `tags` | Array of Strings | Yes | Hierarchical tag strings (see taxonomy below) | Obsidian-compatible tags for clustering and filtering |

**Tag Taxonomy:**

| Tag Pattern | Applied To | Purpose |
|-------------|-----------|---------|
| `project/{slug}` | All content files in a project | Primary cluster — separates projects visually |
| `delivery/{domain}` | Content files by area | Values: `governance`, `design`, `testing`, `operations`, `transcripts`, `comms`, `synthesis`. **Which `domain` this is:** concept 3 (content-area tag) — see `core/specs/domain-token-registry.md`. Here `{domain}` is a placeholder inside a tag pattern, never a field name; the value `governance` is shared with the deliverable-class `domain` on a different axis. |
| `artifact/{type}` | Content files by kind | Values: `transcript`, `design-doc`, `tracker`, `report`, `plan`, `email`, `export` |
| `status/{state}` | Content files by lifecycle | Values: `active`, `draft`, `stale`, `archived`, `validated` |
| `workstream/{slug}` | Files related to a workstream | By keyword matching during agent processing |
| `level/{pmo-level}` | Navigation pages only | Values: `portfolio`, `program`, `project`, `project-risks`, `project-phases`, `team` |

**Hierarchical behavior:** Obsidian's tag pane groups by prefix. `project/acme-implementation` creates a `project` parent and `project/acme-implementation` child. The parent connects all projects; the child connects one project's files.

**Agent application:** File Router assigns `project/`, `delivery/`, `artifact/` tags on intake. PPM Agent adds `workstream/` tags during processing. Navigation generator adds `level/` tags to nav pages.

## Organization ownership — `owner_org_id` and `neutral`

This section is the file dialect of the entity owner key (`entity-field-schemas.md` §3.0d). It applies to every file in this schema's scope and, for these fields only, to the non-entity shared pages defined below, which the Scope section otherwise leaves out with the rest of `_pmo/`.

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `owner_org_id` | String | No — see the rules below | an Organization's `organization_id` (bare, untagged), or the reserved literal `neutral` | The organization that owns a shared page. Empty counts as absent. No inline comment on the line (a trailing `# …` is kept as part of the value). Written only by the migration harness, never by hand. |

**`neutral`** is a reserved literal meaning "belongs to no organization". No Organization may take it as its `organization_id` (`entity-field-schemas.md` V-ORG-02). Writes to a neutral page are scanned against every organization's protection entries; that scan belongs to the write guard, not to this schema.

**Files in a project's 01–08 folders carry no key.** Every file in this schema's scope sits in a project folder and inherits its owner from that project by location, through the project's `project_id` (`PROJECT.md`) — never through the `project` field above, which is a display name. Records and pages anchored to a project inherit their owner through `project_id` and never carry a copy. A key present on such a file is a **copied key** and is flagged (Validation Checklist). `PROJECT.md`, outside this scope, may carry the Project's fallback key under `project-schema.md` §3b.

**Non-entity shared pages — the class.** An authored page in the cross-project-shared tier (`_pmo/`) is a non-entity shared page when all four hold:

- (a) it backs no entity record (it carries no `entity_type`);
- (b) it is anchored to no project (it carries no `project_id`, and it is not the page of a project-anchored entity — a `_pmo/workstreams/` or `_pmo/decisions/` page inherits through its record's `project_id`);
- (c) it is not a generated navigation page (`navigation-layer-schema.md`);
- (d) it is not an installer-seeded orientation card — a `README.md` the install lays down in `_pmo/` or its subfolders. Those cards are platform text, belong to no organization, and carry no key.

The class is open: any page meeting (a)–(d) carries the key, whatever it is called. Two kinds are named today:

- **Terms page** — shared vocabulary (terms, acronyms, definitions) used across projects; the cross-project counterpart of a project's Key Terms Glossary.
- **Meeting-registry entry** — one page per standing or recurring meeting series that is not one project's; the cross-project counterpart of a project's Open Meetings Tracker row.

**One page, one owner.** A shared page carries exactly one `owner_org_id`. A glossary or registry holding entries of two organizations is split into one page per organization.

**Rules for shared pages.** Organizations are counted as `entity-field-schemas.md` §3.0d counts them: chain heads, in every lifecycle state.

- **Zero or one organization:** the key is optional, and behaviour is unchanged.
- **Two or more organizations:** a page with an absent or empty key is **unassigned** — excluded from every output and reported. It is never read as neutral, and it stops nothing on its own.
- **When the key is present:** it is either `neutral` or resolves to an Organization record (the shared-page owner-key row in `entity-field-schemas.md` §4). Every reference the page carries obeys the organization boundary (`entity-field-schemas.md` §4.1).

---

## Domain-Specific Fields

### Domain A — Source Artifacts (source bins: legacy `01-07` · new `1-Governance` / `2-Delivery` / `4-Evidence` / `5-Reference` per ADR-080)

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `approval_state` | String | No | `draft`, `under-review`, `approved`, `rejected` | Approval status for formal artifacts (plans, FDDs, test plans) |
| `version` | String | No | Semantic version `X.Y` | Version for baselined documents |
| `superseded_by` | String | No | Filename of replacing document | Points to the superseding file (if `lifecycle_state` = `superseded`) |
| `supersedes` | String | No | Filename of the document this one replaces | Backward inverse of `superseded_by` — points to the prior artifact this one supersedes in a dedup/version chain. Documented inverse pair with `superseded_by` (see Lineage Fields vs. Provenance Fields). Distinct from the `SUPERSEDES` relationship verb — this is a lightweight per-artifact scalar carrier, not a `relationships[]` entry. |
| `parent_artifact` | String | No | Path/filename of the upstream generated artifact | The upstream generated artifact in the lineage graph that this artifact derives from. Horizontal lineage within AI/agent outputs (distinct from `source_inputs` upstream human evidence — see Lineage Fields vs. Provenance Fields). |
| `sibling_topic` | String | No | Scope descriptor string | Topic/scope descriptor that groups strict siblings for dedup matching. Lateral disambiguator within a sibling set. Verbatim-aligned with `lifecycle-states-canonical.md §3.2`. |

### Domain B — Managed Knowledge (trackers: legacy `04-operations` · new `3-Operations` per ADR-080)

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `last_evidence_date` | ISO Date | No | `YYYY-MM-DD` | Date of the most recent evidence incorporated |
| `staleness_threshold_days` | Integer | No | Default: `14` | Days without new evidence before `needs-review` transition |
| `entry_count` | Integer | No | Positive integer | Number of active entries (for trackers) |

### Domain C — Synthesized Intelligence (generated staging: legacy `08-generated` · new `_generated` per ADR-080)

| Field | Type | Required | Valid Values | Description |
|-------|------|----------|-------------|-------------|
| `trigger_source` | String | Yes (Domain C) | Filename or event description | What triggered this synthesis (e.g., transcript, SteerCo meeting, user request) |
| `synthesis_scope` | Array | No | List of filenames | **DEPRECATED → alias of `source_inputs` (Category 3).** The Domain-C-only narrower instance of the cross-domain `source_inputs` provenance carrier. During the migration window, readers MAY find either field; writers SHOULD emit `source_inputs`. Migration tail (emit sites + the `sqlite-index-schema.md` junction table) is sequenced in the build; on completion, exactly **one live field** (`source_inputs`) carries the concept (duplicate-source-discipline §1). `trigger_source` is a **distinct** concern and is NOT deprecated — see note below. |
| `validation_state` | String | No | `pending`, `passed`, `failed` | Agent consistency check result |
| `promotion_state` | String | No | `staged`, `promoted`, `archived-in-place` | **Promotion-location** of the generated artifact's file — *where it physically sits*, orthogonal to `lifecycle_state` (which carries content-maturity). `staged` = in `08-Generated/`; `promoted` = physically moved to its `01-07` target folder; `archived-in-place` = moved to `08-Generated/_archived/` by the Auto-Archive sweep (a location terminal, distinct from the content terminal `lifecycle_state: archived`). Owner: `artifact-generator`. Full protocol: [`artifact-workflow-protocol.md`](../artifact-workflow-protocol.md) §4. Absent ⇒ not-yet-staged / not-applicable. |
| `promoted_from` | String | No | Filename | If promoted from another synthesis, links to predecessor |
| `parent_artifact` | String | No | Path/filename of the upstream generated artifact | The upstream generated artifact this synthesis derives from (horizontal lineage). A lineage edge MAY point at a Domain-A baselined parent — both Domain A and Domain C carry the field so an A↔C chain resolves. See Lineage Fields vs. Provenance Fields. |
| `sibling_topic` | String | No | Scope descriptor string | Topic/scope descriptor that groups strict siblings for dedup matching. Verbatim-aligned with `lifecycle-states-canonical.md §3.2`. |
| `supersedes` | String | No | Filename of the artifact this one replaces | Backward inverse of `superseded_by` — points to the prior artifact this one supersedes in a dedup/version chain. Distinct from the `SUPERSEDES` relationship verb (a per-artifact scalar carrier, not a `relationships[]` entry). |

**Promotion-location consistency rules:**
- `promotion_state: promoted` requires `folder ∉ {08-generated, _generated}` (a promoted file has physically left the staging area — both the legacy `08-generated` and the new ADR-080 `_generated` staging bin; this is the rule artifact-lint Check 4 enforces, now schema-declared on the dedicated `promotion_state` field rather than inferred from the deprecated `artifact_state: PROMOTED`).
- `promotion_state` (location) and `lifecycle_state` (content-maturity) are **orthogonal** — neither value constrains the other. Full transition rules: [`artifact-workflow-protocol.md`](../artifact-workflow-protocol.md) §4.
- `domain` records **origin** and is **preserved across the `staged → promoted` move** — a `promotion_state: promoted` artifact keeps `domain: generated` (only `folder` + `promotion_state` change on promotion), so it stays queryable as generated after it leaves the staging bin. See [`artifact-workflow-protocol.md`](../artifact-workflow-protocol.md) §4.1.1 (move-with-preserve).

**`trigger_source` vs `source_inputs` (distinct concerns — both live).** `trigger_source` records **what triggered** the synthesis (the event/file that prompted generation — e.g., a SteerCo meeting, a user request); `source_inputs` (Category 3) records **what evidence** the synthesis drew from. A synthesis may be *triggered by* one transcript while *drawing on* several. These are orthogonal and both remain live fields; only `synthesis_scope` (the "what evidence" duplicate) is deprecated.

**Live Domain-C provenance stamp set (emitted by `artifact-generator` on every generated artifact).** Four provenance/origin fields form the queryable record of a synthesized artifact, stamped at emit (artifact-generator Step 5) and **preserved across promotion**: `domain: generated` (Category 6 — origin classification; emit the live value, not the deprecated alias `C`), `generated_by` (Category 3 — the versioned generating skill), `source_inputs` (Category 3 — the upstream human evidence drawn on), and `trigger_source` (Domain C — what triggered the run). Together they let a regression trace to the generating skill version and the evidence/trigger behind any generated artifact; `domain: generated` in particular **survives promotion** (see the consistency rule above), so a promoted artifact remains queryable as generated. Full emit + promotion-preserve protocol: [`artifact-workflow-protocol.md`](../artifact-workflow-protocol.md) §4.

---

## Sidecar File Specification

For non-markdown files that cannot embed YAML frontmatter.

### Naming Convention

```
{original-filename}.meta.yml
```

Examples:
- `SteerCo_2026-03-15.txt` → `SteerCo_2026-03-15.txt.meta.yml`
- `RAID_Export_Q1.xlsx` → `RAID_Export_Q1.xlsx.meta.yml`
- `Cutover_Plan_v2.pdf` → `Cutover_Plan_v2.pdf.meta.yml`

### Sidecar Structure

Identical YAML field set to embedded frontmatter. No `---` delimiters (plain YAML file). This includes the horizontal-lineage fields (`parent_artifact`, `sibling_topic`, `supersedes`): sidecar `.meta.yml` files carry them identically to embedded frontmatter, so lineage edges on non-markdown artifacts are equally grep-discoverable.

```yaml
# Sidecar metadata for: SteerCo_2026-03-15.txt
type: transcript
managed_by: file-router
parent: [PROJECT_KEY] Implementation
domain: source
file_format: txt
project: [PROJECT_KEY] Implementation
folder: 05-transcripts
lifecycle_state: active
lifecycle_changed: 2026-03-15
trust_category: evidence
evidence_quality: source
created_date: 2026-03-15
created_by: file-router
source_system: teams
relationships:
  - type: GENERATES
    target: "[PROJECT_KEY]_SteerCo_Decision_Package_2026-03-15"
    evidence: "PPM Agent processing run 2026-03-15"
    created_date: 2026-03-15
```

### Agent Creation Rules

| Condition | Agent Behavior |
|-----------|---------------|
| Markdown file, no frontmatter | Add embedded YAML frontmatter block |
| Non-markdown file, no sidecar | Create `.meta.yml` sidecar |
| Sidecar already exists | Update existing sidecar (merge, don't overwrite) |
| File type unknown | Create sidecar with `type: reference`, `trust_category: working-context` |

### Index Builder Behavior

The SQLite index builder treats embedded frontmatter and sidecar metadata identically:
1. Scan for `.md` files → parse YAML frontmatter
2. Scan for `.meta.yml` files → parse as sidecar metadata, associate with parent file
3. Files with neither embedded nor sidecar metadata → flag as orphan candidates

---

## Complete Frontmatter Example

### Domain A — Markdown source artifact

```yaml
---
type: fdd
managed_by: ppm-agent
parent: [PROJECT_KEY] Implementation
domain: source
file_format: md
project: [PROJECT_KEY] Implementation
folder: 02-design
lifecycle_state: active
lifecycle_changed: 2026-03-20
lifecycle_trigger: human-approval
trust_category: controlled-truth
evidence_quality: source
created_date: 2026-02-15
created_by: [OPERATOR_NAME]
source_system: manual
approval_state: approved
version: "2.0"
superseded_by: null
relationships:
  - type: SUPERSEDES
    target: "[PROJECT_KEY]_FDD_Inventory_v1"
    evidence: "Design review 2026-03-18"
    created_date: 2026-03-20
  - type: DEPENDS_ON
    target: "[PROJECT_KEY]_Requirements_Matrix"
    evidence: "Traceability mapping"
    created_date: 2026-02-15
---
```

### Domain B — Tracker

```yaml
---
type: tracker
managed_by: tracker-manager
parent: [PROJECT_KEY] Implementation
domain: managed
file_format: md
project: [PROJECT_KEY] Implementation
folder: 04-operations
lifecycle_state: current
lifecycle_changed: 2026-04-09
trust_category: controlled-truth
created_date: 2026-01-15
created_by: ppm-agent
last_evidence_date: 2026-04-09
staleness_threshold_days: 14
entry_count: 42
relationships:
  - type: BELONGS_TO
    target: "[PROJECT_KEY] Implementation"
    evidence: "Project structure"
    created_date: 2026-01-15
---
```

### Domain C — Generated synthesis

```yaml
---
id: decision-package-acme-2026-04-09-01
type: decision-package
managed_by: artifact-generator
parent: [PROJECT_KEY] Implementation
domain: generated
file_format: md
project: [PROJECT_KEY] Implementation
folder: 08-generated
lifecycle_state: draft
lifecycle_changed: 2026-04-09
lifecycle_trigger: ppm-agent-processing
trust_category: interpretation
created_date: 2026-04-09
created_by: artifact-generator
generated_by: artifact-generator v3.1
trigger_source: "SteerCo_2026-04-08.txt"
source_inputs:
  - "TR-034"
  - "MSG-047"
  - "[PROJECT_KEY]_RAID_Log"
  - "05-transcripts/SteerCo_2026-04-08.txt"
validation_state: pending
relationships:
  - type: GENERATES
    target: null
    evidence: "SteerCo transcript processing"
    created_date: 2026-04-09
---
```

---

## Validation Checklist

- [ ] Every frontmatter block has at minimum: `type`, `managed_by`, `lifecycle_state`, `trust_category`, `domain`, `file_format`, `project`, `folder`
- [ ] `type` value is valid for the file's `domain` (see Type Taxonomy)
- [ ] `lifecycle_state` value is valid for the file's `domain` (see Lifecycle States by Domain)
- [ ] Trust-lifecycle consistency rules are satisfied
- [ ] Relationship `target` values resolve to existing files in the ecosystem
- [ ] (WARN) Lineage-field path values (`parent_artifact`, `supersedes`, `superseded_by`) resolve to existing artifacts — WARN, not BLOCK (consistent with relationship-target resolution; a dangling lineage pointer is a flag, not a hard failure)
- [ ] Relationship `type` values are one of the 7 MVP types
- [ ] A file in this schema's scope (a project's 01–08 folders) carries no `owner_org_id` (its owner is its project's; a present key is a copied key); `PROJECT.md`'s fallback key is governed by `project-schema.md` §3b
- [ ] (Shared pages) `owner_org_id`, when present and not empty, is `neutral` or resolves to an existing Organization record
- [ ] Domain C files have `trigger_source` populated
- [ ] (Domain C) if `promotion_state: promoted`, then `folder ≠ 08-generated` (promotion-location consistency)
- [ ] Sidecar files follow the `{filename}.meta.yml` naming convention
- [ ] `created_date` is not in the future
- [ ] `lifecycle_changed` is not earlier than `created_date`
