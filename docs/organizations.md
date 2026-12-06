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

The weekly roll-up can also compose one organization-level roll-up: a single dashboard across every portfolio an organization owns, beside the per-portfolio roll-ups, which stay as they are. If Organization A owns Portfolio A and Portfolio C, its organization-level roll-up holds exactly the projects of those two portfolios' roll-ups; a project that belongs to no portfolio stays out, even when it names Organization A itself. It is for you: it names no organization in its body, it is staged in a member project's generated-files folder after you approve it, and it is never a portfolio file. The portfolio write-back contract states the rule in [Two or more organizations — the served organization](../core/standards/portfolio-writeback-contract.md).

With zero or one organization nothing changes. With two or more, a portfolio or project whose owner the platform cannot place is left out of the output and listed for you, and the run continues. The one state that stops a run is two or more organizations, with shared records present, whose shared records — people, systems, vendors, portfolios and shared pages — carry no owner key at all: data from before your organizations existed. The run then names the add-organization tool, which creates the Organization records and keys your shared records. The [portfolio write-back contract](../core/standards/portfolio-writeback-contract.md) states the composer's rule in its organization-tier section (§ 8).

Every other surface that reads shared records follows the same order once per run, through the [per-run rule](../core/standards/portfolio-writeback-contract.md) in the contract's § 8.6, and names the organization it served in its run summary, never in what it hands a stakeholder. In a skill, that rule is its "Which organization this run serves" section: the skills that read people, portfolios or shared pages — project initiation, daily status, health check, the PPM agent, the communications writer, the delivery engine and the tracker manager — each carry one, and the weekly roll-up applies it in its organization-level step. If you name an organization when the run also works in a project, the run checks both together and stops if they differ.

Scheduled tasks never ask. A scheduled task that reads across your projects resolves once with no organization named. With zero or one organization it runs once, exactly as before. With two or more active organizations it starts one run per active organization, each naming it, and each run reads and writes only that organization's data. Any other answer stops the task with no output and a report in its run summary; a sweep that keeps a run-log also records the stop there, so it shows as an error rather than as a run that never happened. A task anchored on one project resolves by that project. The [agent handoff framework](../core/standards/agent-handoff-framework.md) states the rule in its per-organization fan-out section (§ 12).

Tools you run yourself — operator-local scripts and scheduled jobs outside the platform — adopt the same rule themselves: call `core/deploy/tools/resolve-run-organization.py` once per run and act on its exit code as § 8.6's table states. Nothing in the platform reaches them to enforce it.

## Changing live data safely

Your organization data changes through one tool, the migration harness (`core/deploy/tools/migration-harness.py`). It is the only writer of an owner key, and of an Organization record after the record is created; the lifecycle matrix names it as that writer (`core/schemas/entity-field-lifecycle-matrix.md`, rows CW-7 and CW-8, and § 6.20). It also creates the records the add-organization tool asks it to create, your Organization record and your own Person record in each organization, and when you take on a second organization it moves an initiative's sponsor to free text (row CW-9). You run it yourself; an update never does (UPDATE.md § 3.7). Applying and rolling back are yours to run: an agent session working on the platform never runs `--apply` or `--rollback … --apply` on your projects folder (`core/rules/operations-bridge.md`, rules 1 and 2).

A run has four steps, and nothing is written before the second:

1. **Preview.** Run it without `--apply`. It lists every file it would change, the lines it would write and the reason, and ends with a plan digest. It writes nothing.
2. **Apply.** Run the same command with `--apply --plan <digest>`. The digest is your confirmation of the plan you saw: if a file the plan depends on has changed since the preview, the digest no longer matches and the harness refuses. Before it writes a file, it copies it beside itself as `.<name>.pre-migration-<run-id>`, and it replaces each file in one step, so no file is left half-written. Only the planned lines change.
3. **Verify.** As soon as it has applied a run, the harness checks that the files it planned to change are exactly the files that changed, and that nothing else under your projects folder did. If a file it planned does not read as planned, or one of its copies changed, it puts its own changes back and says what failed. If only a file outside its plan changed, it keeps its own changes, names that file and reports a finding, so you can check the file and roll the run back if you need to. `--verify <run-id>` repeats the check later.
4. **Roll back.** `--rollback <run-id>` previews, and with `--apply --plan <digest>` performs, a byte-for-byte restore of every file the run changed. It refuses if one of those files has changed since the run, so it never overwrites later work. Records the run created are set aside as `.<name>.rolled-back-<run-id>`, never deleted, and folders it created stay.

**One run at a time.** While it applies or rolls back, the harness holds `_config/.migration-harness.lock` in your projects folder, and a second run refuses. The lock does not stop you, an agent or Cowork from editing during a run, so keep other work out of the projects folder while a run applies (see the [concurrency safeguards](../core/disciplines/concurrency-safeguards.md)); verify reports anything that slips through. The harness never removes the lock for you: if a run was interrupted, make sure none is in progress, delete the lock, and roll that run back.

**What it keeps.** Its copies stay beside the files they came from, and its journal, `_config/.migration-harness-journal.jsonl`, records every run. Both stay in your projects folder and never enter the platform repository. A rollback also leaves any record it set aside beside the record it came from. Delete a run's copies once you no longer need to roll it back.

**What it refuses.** It does not change an owner key that already names another organization: moving work between organizations is two acts, never a key edit (the lifecycle matrix, CW-7 and CW-8). When it keys a portfolio, it clears, in the same act, each of that portfolio's projects whose own key names the same organization, and it stops if one names a different organization (the entity schema, § 3.0d). It refuses a change that would leave an employer or client organization with no protection entry. It creates only the two records the add-organization tool names, and refuses an owner key, `sponsor` or `sponsor_external` inside a record it creates: keys arrive as their own changes. It moves an initiative's sponsor only while the initiative is proposed or active.

## Runbooks

Both runbooks use the add-organization tool, `core/deploy/tools/add-organization.py`. It reads a spec you write, a small JSON file, and does only what the spec says: nothing the spec leaves out is guessed. It creates records and asks the migration harness for every key, so a run previews, applies, verifies and rolls back the way [Changing live data safely](#changing-live-data-safely) describes. Keep each spec outside every repository, and delete it after a verified apply: it holds your organizations' names. The tool refuses a spec inside the platform repository.

To try a runbook first, copy `core/deploy/tools/tests/fixtures/portfolio-composer-single-portfolio` to a folder outside the repository and use that copy as `--root`.

### Add an organization

1. Write a spec naming the organization and your Person record in it:

   ```json
   {
     "spec_version": 1,
     "organizations": [{
       "organization_id": "org-a",
       "organization_name": "Organization A",
       "relationship": "employer",
       "protection": [{"kind": "name", "value": "Organization A", "confidence": "high"}],
       "operator_person": {"person_id": "person-org-a-operator", "full_name": "<your name>", "primary_role": "<your role>"}
     }]
   }
   ```

   An employer or client needs at least one `protection` entry. If your Person record already exists, give only its `person_id`.
2. Preview: `python3 core/deploy/tools/add-organization.py --root <projects folder> --spec <spec file>`. It lists the records it will create and the key it will write, then a plan digest.
3. Apply: run the same command with `--apply --plan <digest>`. With one organization, no existing record changes, except your own Person record if you named an existing one: it gets its owner key.
4. Keep the run id it prints. To undo the run, preview the rollback with `python3 core/deploy/tools/add-organization.py --root <projects folder> --rollback <run-id>`, then run the same command with `--apply --plan <digest>`, using the digest that preview prints. Keys are restored, and the created records are set aside as `.<name>.rolled-back-<run-id>`, never deleted.

### Take on a client

1. Write a spec that adds the client (for example "Example Client", `relationship: client`) with your Person record in it, and lists your existing organization by id alone (`{"organization_id": "org-a"}`).
2. Preview once with no `keys`. The preview lists every record that would belong to no organization at two organizations: shared records, and projects whose portfolio carries no key and that carry none of their own. It lists apart any owner key it cannot read after the plan: one that names no organization, carries a comment, holds `neutral` on a record other than a shared page, or differs between two Portfolio records of one portfolio. Repair those keys by hand, then preview again; the migration harness refuses to re-key or clear them.
3. Add a `keys` map that keys each listed shared record, the Portfolio record included, to its organization, or a shared page that belongs to no organization to `neutral`; give each path relative to `--root`. Leave out the projects of any Portfolio record you key in the same map: keying the Portfolio places them, and the run refuses a project key beside it (exit 2). A project belongs to the portfolio its `portfolio_id` names; one that names none belongs to the only active portfolio, when there is exactly one. Key a listed project only when it belongs to no portfolio, or when its `portfolio_id` names a portfolio that has no Portfolio record (correct that `portfolio_id` instead if it is wrong). If any initiative names a sponsor, add `"initiative_sponsor"` with your own name: an initiative belongs to no organization, so it names you as free text. An initiative already completed or cancelled keeps its sponsor: the run lists it, and changing it goes through the operator-gated correction protocol for locked fields (`core/schemas/entity-field-lifecycle-matrix.md`, the `L` cell).
4. Preview again, check the list is empty, and apply with `--apply --plan <digest>`. The portfolio composer's stop clears once any shared record carries a key, and the run always keys your own Person record.
5. If you leave a record out, the run keys the rest and lists it. Add it to `keys` and run again. Records already keyed are left alone, except that keying a Portfolio record clears the keys its projects carry, in the same act. When you add a Portfolio record, remove its projects from `keys`.

The tool records `protection` on the Organization. It does not build the protection list a scan reads; that list is generated from these records.

## What the boundary does today

The platform ships the boundary's data contract: the Organization record, the owner key, and the rule that a foreign key resolves only inside its own record's organization, all stated in the entity schema. The portfolio composer applies the organization tier: it serves the organization that owns its portfolio, leaves out and lists what it cannot place, and stops only on data from before your organizations existed ([Which organization a run serves](#which-organization-a-run-serves)). It also composes the organization-level roll-up across the portfolios one organization owns, from the same selection, so the two never disagree. Scheduled tasks follow the per-organization rule because their instructions state it: a test checks the rule's call shape on a fixture, and nothing checks a task you register yourself. The add-organization tool creates Organization records, and your own Person record in each organization ([Runbooks](#runbooks)); apart from it, the composer and the migration harness, the skills that read shared records apply the per-run rule by the text of their instructions — no runtime guard checks that they do — and no write guard or check enforces the rules on this page. The migration harness applies the keying rules to the writes it makes, and refuses a key change that would move a record between organizations; nothing stops a hand edit of an owner key. No tool performs a move between organizations yet; until one does, `--rollback <run-id>` is the way to undo a key, so keep a run's copies until you have checked its keys.

## Related

- [The organization-boundary decision record](../core/ADRs/ADR-245-organization-boundary.md)
- [The entity schema](../core/schemas/entity-field-schemas.md) — the Organization record, the owner key and the crossing rule
- [The frontmatter schema](../core/schemas/frontmatter-schema.md) — the shared-page class and its owner key
- [The entity model](../core/disciplines/project-entity-model.md) — the entity roster and the Vendor definition
