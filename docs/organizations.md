# Organizations — who owns a record

<!-- Section order for this page. A section joins at its place in this order:
     Concepts · How a record is keyed · Which organization a run serves · Protection ·
     Catching crossings · Changing live data safely · Runbooks · What the boundary does today · Related.
     A section with no content is absent, never stubbed. Examples use synthetic names only.
     A rule appears here as a plain-language gloss plus a pointer to the schema section that states it;
     the rule text itself lives in the schema, never on this page. -->

One workspace can hold work for more than one organization — an employer, the clients you serve, and your own work. This page explains how the platform knows which organization owns a record, and what it does with a record whose owner it cannot place.

If your workspace serves one organization, nothing here changes how it behaves.

This page describes the rules of the model. [What the boundary does today](#what-the-boundary-does-today) says which of them the platform enforces.

## Concepts

### Organization

An organization is the party that owns the information you hold, and to whom you owe confidentiality. Each one is an Organization record, and the model allows only the add-organization tool to create one. The record names your relationship to the organization — `employer`, `client` or `self` — and its lifecycle: `active`, `closed` or `archived`, and a closed organization can reopen through the tool.

Your own work is an organization too, with the relationship `self`.

An organization's id never changes. A new id is a new record that supersedes the old one, and the two are one organization; the entity schema says how ownership follows that chain (its owner-key section, § 3.0d).

### Portfolio, and the levels below it

An organization sits above its portfolios. Each portfolio belongs to exactly one organization, and so does everything under it: programs, projects, and the records inside a project. A project takes its organization from its portfolio. When its portfolio carries no owner key, the project carries its own.

Level 0 is the scope above Portfolio, where Strategic Initiatives link programs. An organization is not a level: levels 1 and below sit inside an organization, and level 0 is the one scope outside every organization. Level 0 may span organizations, and it reads only organization-level summaries. The entity schema defines level 0 where it states the crossing rule (§ 4.1).

### Party

A party is a company that appears in an organization's work without owning it: a vendor, or a client or partner of that organization. A party is a Vendor record inside the organization whose work it appears in, with `vendor_category` set to `vendor`, `client` or `partner`. The same company met in two organizations is two records.

A client you serve directly, and to whom you owe confidentiality, is an organization. A client that appears in someone else's work is a party in that organization.

Example: Organization A buys a service from Example Vendor and delivers a project for Example Client. Both companies are Vendor records owned by Organization A.

### Neutral

A neutral record belongs to no organization. Every Strategic Initiative is neutral, by its level, and so is a shared page whose owner key holds `neutral`.

A record that belongs to an organization may cite a neutral record, such as an initiative or a terms page. A neutral record may cite only other neutral records; the one exception is level 0, where an initiative links programs in any organization. A neutral record that needs an owner names you through the external-name fallback, never through an organization's Person record. Working projects are never neutral. The entity schema states these rules with the crossing rule (§ 4.1).

### Unassigned

With two or more organizations, a shared record that carries no owner key is unassigned. It is left out of every output and reported to you; nothing stops for it. Unassigned is not neutral: neutral is a value someone chose, and unassigned is the absence of one. The entity schema defines unassigned in its owner-key section (§ 3.0d).

One state does stop: two or more organizations, shared records present, and no key on any of them. In that state the model requires organization-scoped surfaces to stop and name the add-organization tool (the decision record, item 3).

## How a record is keyed

Shared records — people, systems, vendors, portfolios, and shared pages such as terms and meeting-registry entries — carry the owner key `owner_org_id`, which names an Organization record. Only a shared page, such as a terms page, may instead hold `neutral`. Records and pages anchored to a project carry no copy: they inherit their owner through `project_id`. The entity schema's owner-key section (§ 3.0d) lists where each kind of record takes its owner from, and the frontmatter schema defines which pages count as shared pages.

A person you know in two organizations is two Person records, never linked. You have one Person record of your own in each organization.

With zero or one organization, no record needs a key.

## Which organization a run serves

A run that composes or reports for your organizations serves one organization at a time, and never guesses. The decision record sets the order it is chosen in (item 7): the organization you name, else the organization of the project the run is anchored on, else the only active organization; with several and nothing to choose by, an interactive run asks.

The portfolio composer serves the organization that owns the portfolio it composes. If Organization A owns Portfolio A, a run for Portfolio A composes only Organization A's projects.

With zero or one organization nothing changes. With two or more, a portfolio or project whose owner the platform cannot place is left out of the output and listed for you, and the run continues. The one state that stops a run is two or more organizations whose shared records — people, systems, vendors, portfolios and shared pages — carry no owner key at all: data from before your organizations existed. The run then names the add-organization tool, which creates the Organization records and keys your shared records. The [portfolio write-back contract](../core/standards/portfolio-writeback-contract.md) states the composer's rule in its organization-tier section (§ 8).

## What the boundary does today

The platform ships the boundary's data contract: the Organization record, the owner key, and the rule that a foreign key resolves only inside its own record's organization, all stated in the entity schema. The portfolio composer applies the organization tier: it serves the organization that owns its portfolio, leaves out and lists what it cannot place, and stops only on data from before your organizations existed ([Which organization a run serves](#which-organization-a-run-serves)). No tool in the platform creates an Organization record, and no other surface, write guard or check enforces the rules on this page.

## Related

- [The organization-boundary decision record](../core/ADRs/ADR-245-organization-boundary.md)
- [The entity schema](../core/schemas/entity-field-schemas.md) — the Organization record, the owner key and the crossing rule
- [The frontmatter schema](../core/schemas/frontmatter-schema.md) — the shared-page class and its owner key
- [The entity model](../core/disciplines/project-entity-model.md) — the entity roster and the Vendor definition
