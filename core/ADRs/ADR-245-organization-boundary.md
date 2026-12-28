---
title: ADR-245 — The owning organization is the partition for shared records and session context
status: Accepted — operator-ratified on 2026-12-28, after the organization-boundary-founded release had closed with the record held at Proposed; never inferred from milestone closure
date: 2026-11-29
release: organization-boundary-founded
deciders: "Workspace owner (ratified the decision specification on 2026-11-29); design resolutions at Stage 5 Solutioning; authored at Stage 6 Engineering"
tags: [architecture, data-architecture, entity-model, organization, partition, owner-key, confidentiality, supersession, reversibility-moderate]
source_observations:
  - "Before this record, shared people, system and vendor records were one global set with no owner, every context surface loaded in every session, nothing detected a record or write crossing from one organization into another, and leak protection covered only the organizations someone added by hand."
  - "The knowledge architecture already classified institutional and operating-model facts as contextual to an organization, while the entity model carried no record above Portfolio to be that organization."
  - "Projects were already separated by portfolio key under the portfolio-selection decision; nothing above the portfolio separated organizations."
  - "The cross-boundary key-form decision's type tag reuses the entity short-code registry and mints no second code vocabulary, so a new roster member's short code is a tag member by construction."
supersedes: ADR-058 in-part (Decision item 2 one-representation clause)
---

# ADR-245 — The owning organization is the partition for shared records and session context

## Status

**Accepted** — operator-ratified on 2026-12-28, in one answer that named ADR-172, ADR-245 and ADR-253 and what each decides. The `organization-boundary-founded` release, which authored this record as `Proposed`, closed with it on hold, because two records it depends on had to read Accepted first: the portfolio-selection decision (ADR-243), which this record extends one tier, and the partial-supersession carrier (ADR-172), which carries the edge to ADR-058. Both read Accepted now; ADR-172 was ratified in the same decision round. The ratification is recorded in this file's frontmatter `status:` field and is never inferred from milestone closure.

**Numbering provenance.** Claimed as **244** against an anchor of **243** on `origin/main`, read from `release/tools/renumber-adr.py --detect` immediately before this file was created. A branch claim is detection-only and never binds; at authoring, sibling releases in flight held branch claims on the same slot. Whichever merges later is moved by the renumbering tool at merge time, which appends one provenance note per hop. Citations from other branch-authored artifacts use this record's slug as a citation token until the Stage-12 stamp binds the number.

**Numbering provenance — `244 → 245`.** Held **ADR-244** branch-local; renumbered to **ADR-245** at merge time by `release/tools/renumber-adr.py`, because the mainline already claimed 244. In-release citations that read "ADR-244" denote this record.

## Context

An operator who works for more than one organization — changing employers, or serving several clients — runs every organization from one workspace. Before this record, shared people, system and vendor records were one global set with no owner, the context surfaces loaded in every session, nothing detected a record or write that crossed from one organization into another, and leak protection covered only the organizations someone added by hand. The platform's knowledge model already classified institutional and operating-model facts as contextual to an organization; the entity model did not implement that. Projects were separated by portfolio key (the portfolio-selection decision, ADR-243), but nothing above the portfolio separated organizations.

The decision is driven by five constraints:

- Confidentiality follows the owner of the information.
- A single-organization install must see no change.
- Enforcement at the write layer, with reads open (one trusted workspace root).
- A public, organization-agnostic platform: no real organization names in the corpus.
- Reuse the shipped portfolio-selection mechanism rather than invent a second one.

This record is the founding slice of the organization-boundary epic. The operator ratified the decision below on 2026-11-29.

## Decision

**The owning organization is the partition for shared records and session context.**

1. **The partition is the owning organization** — the party that owns the information and to whom confidentiality is owed. A new portfolio-tier record, **Organization** (the entity roster grows by one): `organization_id`, `organization_name`, `relationship` (the operator's relationship to it: `employer` · `client` · `self`), `lifecycle_state` (`active` · `closed` · `archived`, with a reopen path `closed → active` through the tool), start and end dates, `operator_person_id`, `owned_paths` (the folders it declares as its home), `protection` (names, domains and aliases, each high-confidence or fuzzy) and `policy` (allowed connector ids, model classes, retention days, export rule). It is created only by the add-organization tool. **Party companies** (vendors, and clients or partners that appear in the work) are Vendor records inside one owning organization: Vendor's definition is amended to cover external parties, and `vendor_category` reserves `vendor` · `client` · `partner`. Names: "Organization" and `owner_org_id`.
2. **Keys.** `owner_org_id` on Person, System, Vendor, Portfolio and non-entity shared pages (terms, meeting-registry entries). Records and pages anchored to a project inherit their owner through `project_id` and never carry a copy; whether a given project-anchored page is a record or a view is not decided here. A project takes its organization from its portfolio, else its own `owner_org_id`; records inside a project inherit by location.
3. **Defaults and the one stop.** Zero or one organization: no key required, behavior unchanged. Two or more: an unkeyed record is **unassigned** — excluded from every output and reported; nothing stops for it. The one stop: two or more organizations, at least one shared record exists, and none carries a key (the un-migrated state). Organization-scoped surfaces then stop and name the add-organization tool. Two organizations with no shared records yet do not stop.
4. **`neutral`.** A neutral record belongs to no organization and may reference only neutral records — except the level-0 crossing in item 6. Where a neutral record needs an owner (a level-0 initiative's sponsor), it uses the schema's existing external-name fallback to name the operator, never any organization's Person record. **Working projects are never neutral**: every project belongs to an organization (`self` for the operator's own work), because risks, resources, leads and decision makers must resolve to a real Person. Writes to a neutral record, or to any destination that cannot be placed, are scanned against every organization's needles.
5. **Identity.** `person_id` and the other shared ids stay globally unique, so the key form is unchanged. Two closed enumerations of the cross-boundary key-form decision (ADR-179) grow with the roster: Organization's short code joins the D1 `TAG` set, or Organization is declared never to be a polymorphic-reference target (Solutioning picks one), and Organization joins the D3 dual-key population (`organization_id` byte-equal to `id`). One human known in two organizations is two records, never linked; this supersedes in part the people-identity decision's "one person is never represented twice". The operator has one Person record per organization, named on each Organization record; operator identity stays in the workspace-owner parameter. Organization ids are never renamed: a change is a new id plus a supersession edge.
6. **Crossings.** Foreign keys resolve inside their record's organization. This is a validity constraint on the record a reference resolves to; it does not change how a reference resolves (ADR-179 R-REF-1). The one sanctioned crossing is level 0: initiatives may link programs in several organizations and read organization-level summaries only; the operator's cross-organization view is the same kind and masks project identities. A participating company and its people are records inside the owning organization. Where both sides are the operator's own organizations, the work runs as two projects joined only at level 0 — no Engagement entity. Cross-organization grants are deferred. Moving work between organizations is two acts through the harness, never a key edit.
7. **Resolution — per run and per payload; nothing stored.** Per run: the portfolio served chain lifted one tier — the named organization, else the anchor project's, else the single active one; with two or more active and nothing named or anchored, an interactive run asks. Per payload: a path inside an organization's `owned_paths` resolves to it; a project path through project → portfolio → organization; a shared page by its key or the payload's frontmatter; anything else is neutral.
8. **Write guard and at-rest sweep.** The guard is security/floor class (always enforces) and tiered: a high-confidence entry of another organization **always blocks when the destination resolves to a different organization**; fuzzy entries, destination resolution, and any hit at a neutral or unplaceable destination **warn under a `.mode` dial**. It fails closed on an unkeyed shared destination at two or more organizations; blocks writes into a closed or archived organization and edits to `owner_org_id` outside the harness; drops a needle present in two organizations' sets from the cross scan while keeping it in the commit union. Matchers: Write, Edit, MultiEdit, NotebookEdit; the tracker-filing guard reads the same tags. Residuals, stated: shell writes, MCP document writes, the hook-bypass variable, the memory store outside the workspace root, the open subagent hook-bypass gap. The sweep scans each organization's files against the others' needles, with an accepted-findings baseline and redacted reports.
9. **Protection.** The Organization record's `protection` is the source; the tagged needle list is generated (tags in comment headers, which the commit hook strips), with one writer. A coverage check fails closed on a missing entry or a stale list. Closed organizations stay in the union.
10. **Context.** Organization facts (K2/K3) live in the organization's home; memory holds K5 only (already doctrine). Handoff per organization plus an index; corrections in three scopes (project > organization > platform-wide); operator config blocks per organization; trackers bound to an organization, connectors checked against its `policy` at config time.
11. **Lifecycle.** Close, archive, reopen and export are tools. Disposal is Tier-0: it lists every file, needs explicit sign-off, moves files to the Trash and never runs `rm`, and states that emptying the Trash is irreversible. A closed organization is read by no surface except protection.
12. **Operation.** Each enforce flip follows a warn-log review on a stated cadence, shipped with its check; the flip is the operator's decision.
13. **Reversibility.** MODERATE for the model (a Tier-2 change, reversible by a superseding ADR); CHEAP per tool run (backup plus rollback); IRREVERSIBLE for disposal once the Trash is emptied.
14. **Out of scope.** Several operators sharing an install; hard read barriers; separate roots per organization; legal retention decisions.

### Resolutions recorded at design

**Item 5's open choice — Organization's short code joins the type tag.** Organization's short code, `ORG`, is registered in the entity schema's short-code registry, and so is a member of the cross-boundary key-form decision's D1 `TAG` set, which reuses that registry and mints no second code vocabulary. Organization is not carved out of any polymorphic target set: a field whose declared target is any roster entity admits it like every other roster member. This widens no crossing, because a reference to an Organization record is a foreign key under item 6 and resolves only inside the referencing record's organization. The owner key is monomorphic, so its values carry no type tag and no scope qualifier: `owner_org_id: org-a`.

**What this record says about the cross-boundary key-form decision (ADR-179).** It extends that decision and supersedes none of it. D1: the `TAG` alternation gains `ORG`, in `ENTITY_REF_RE` where the entity schema defines it. D3: Organization joins the dual-key population — `organization_id` is byte-identical to the core `id`, `organization_id` is the anchor and `id` its alias — so the population grows from eight entities to nine; this is separate from D2's binding of a Project's `id` to its `project_id`. D5: Organization takes the dual-key lane, so a reference to it declares `Organization.organization_id` as its target. R-REF-1 is unchanged. The schema rows that carry D1 and D3 belong to whichever of this milestone and `entity-key-and-referential-contract` lands second.

**Items 4 and 6 — a record of an organization may cite a neutral record (Collective Review).** A neutral record belongs to no organization and carries none of an organization's information, so a reference from an organization's record to a neutral one — for example to a Strategic Initiative or a terms page — crosses nothing and is admitted. It is not a second sanctioned crossing: a neutral record still references only neutral records, and the level-0 link from an initiative to programs stays the one crossing item 6 sanctions.

**Item 5's id change — the same organization (Collective Review).** An Organization superseded by another is the same organization as the head of its supersession chain. A key naming the superseded record resolves to that head, organizations are counted by chain heads, and the supersession edge joins two records of one organization, so it is not a crossing. A single-organization install that changes its id therefore still counts one organization.

## Alternatives Considered

1. **Key shared records by portfolio.** Rejected: one person working across two portfolios of the same organization would need two records, and brand, vendors and systems are organization facts, not portfolio facts.
2. **An Organization record above Portfolio, owning shared records (chosen).**
3. **Separate workspace roots per organization.** Rejected: guards and hooks go inert where the work happens.
4. **Subfolders per organization in the shared tier.** Rejected: meaning lives in frontmatter, not folder location.
5. **An Engagement entity for cross-organization projects.** Rejected: grows the roster by a second entity, and six reference classes have no external-name fallback to carry participants.

**For item 5's open choice** (Organization's place in the cross-boundary key-form decision's polymorphic-reference grammar):

- **Organization is never a polymorphic-reference target.** Rejected on the trade-off: the type tag would become the short-code registry minus one, the second code vocabulary ADR-179 D1 forbids, and it would need carve-outs on the roster-wide target sets that another milestone also edits — while item 6 already gives the protection it would buy.
- **Both — register `ORG` and carve Organization out of the roster-wide target sets.** Rejected as dominated: it carries the carve-outs of the option above and leaves a type-tag member no field can use.
- **An organization qualifier in the key body.** Rejected on governance conformance: item 5 holds the key form unchanged, because shared ids stay globally unique.
- **Defer the choice to whichever milestone lands second.** Rejected on governance conformance: item 5 assigns the pick to Solutioning, and this milestone registers the short code.

## Consequences

- A Tier-2 scope change to the frozen entity model: one new entity (Organization) and one new key. Its delivery limbs, carried by the Organization-record and owner-key cards of this milestone: the amendment note, a RE-FROZEN at 20 line, the establishing-issue header line, the § 5 chains and the owning-agent and storage-map rows, the lifecycle-matrix block and portfolio-tier protocol rows, the field-list amendments, and the 19 → 20 count cascade. Authorization: this milestone's Stage 9 GO.
- Supersedes in part the people-identity decision (ADR-058, Decision item 2 one-representation clause "one person is never represented twice"): within an organization once, across organizations deliberately twice, never linked. Both files carry the reciprocal frontmatter edge (ADR-172).
- Amends Vendor's definition to external parties.
- Extends the portfolio-selection decision (ADR-243) one tier. ADR-243 must read Accepted before this record is ratified at this milestone's Stage 13 and before the lifted-selection card merges; it does not gate this slice's start.
- ADR-172 (the partial-supersession carrier) is a ratification dependency of this record beside ADR-243. Both were Accepted when this record was ratified.
- Blocks every other child of the epic.
- **Terms.** Level 0 is the scope above Portfolio (canonical level 1 of the work-organization hierarchy), where Strategic Initiatives link programs, and the one scope that may span organizations; the entity schema defines it where it states the crossing rule. The non-entity shared pages the owner key covers are named, with their schema home, by the entity schema's owner-key section.
- **An Organization record belongs to itself — or, once superseded, to the head of its supersession chain (see the resolutions under Decision).** Its `operator_person_id` names the operator's Person record in that organization — a Person whose `owner_org_id` is that Organization — so the two records are created together, in the bootstrap order the entity schema states.
- **Restatements read within one organization.** Statements elsewhere that one person is represented once — the one-Person cap the project-entity seeding protocol honours, and the people-graph view — hold inside one organization; across organizations the same human is deliberately two records, never linked.

## Reversibility

**MODERATE / Confidence HIGH** for the model — a Tier-2 change, reversible by a superseding ADR. **CHEAP** per tool run — a backup plus a rollback. **IRREVERSIBLE** for disposal once the Trash is emptied; disposal is Tier-0, lists every file, needs explicit sign-off, and never runs `rm` (item 11).

## Related ADRs

- ADR-058 — supersedes in part the one-representation clause of Decision item 2: one person is represented once inside an organization, and deliberately twice across organizations, never linked.
- ADR-172 — the partial-supersession carrier this edge uses; a ratification dependency of this record.
- ADR-179 — extended: D1's type tag, D3's dual-key population and D5's dual-key lane each gain Organization; R-REF-1 unchanged.
- ADR-243 — extended one tier: portfolio selection lifted to the organization; a ratification dependency of this record.
- ADR-181 — in-release citations of this record use the slug token until the Stage-12 stamp.
- ADR-138 — its one-Person cap holds within one organization.
