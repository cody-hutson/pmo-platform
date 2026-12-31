# Organizations — who owns a record

<!-- Section order for this page. A section joins at its place in this order:
     Concepts · How a record is keyed · Which organization a run serves · Protection ·
     Catching crossings · Changing live data safely · Runbooks · What the boundary does today · Related.
     A section with no content is absent, never stubbed. Examples use synthetic names only.
     A rule appears here as a plain-language gloss plus a pointer to the schema section that states it;
     the rule text itself lives in the schema, never on this page. -->

One workspace can hold work for more than one organization — an employer, the clients you serve, and your own work. This page explains how the platform knows which organization owns a record, and what it does with a record whose owner it cannot place.

If your workspace serves one organization, nothing here changes how it behaves, except that an agent cannot edit an Organization record or an owner key, apply the organization tools to your projects folder, show or accept a finding of the sweep, or list, export or dispose of an organization's files ([Catching crossings](#catching-crossings)), and that a query of the document index has to name your projects folder ([Which organization a run serves](#which-organization-a-run-serves)). The [protection list](#protection) works the same way with one organization: it holds the names on your Person records, so a commit or a push with one of them is stopped, and so is a push of a commit that names one of these people as its author or co-author. What an agent files on a public tracker is checked against the list too, once that tracker is in your operator config. One more thing shows while a record needs repair. A second record that cannot be read as an Organization record, such as one whose type is misspelt, may be a second organization. Until you repair it, the two tools that label files for the document index stop with exit 2 and write nothing, and a setting on a portfolio page is not read.

This page describes the rules of the model. [What the boundary does today](#what-the-boundary-does-today) says which of them the platform enforces.

## Concepts

### Organization

An organization is the party that owns the information you hold, and to whom you owe confidentiality. Each one is an Organization record, and the model allows only the add-organization tool to create one. The record names your relationship to the organization — `employer`, `client` or `self` — and its lifecycle: `active`, `closed` or `archived`. The migration harness [closes, archives and reopens one](#close-archive-or-reopen-an-organization). A closed organization can reopen; an archived one cannot.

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

With two or more organizations, a shared record that carries no owner key is unassigned. It is left out of every output and reported to you, and nothing stops for it, with one exception: while a Portfolio record carries no key, a project in it that has no key of its own has no owner, and a run on that project stops ([Which organization a run serves](#which-organization-a-run-serves)). Unassigned is not neutral: neutral is a value someone chose, and unassigned is the absence of one. The entity schema defines unassigned in its owner-key section (§ 3.0d).

One state does stop: two or more organizations, shared records present, and no key on any of them. In that state the model requires organization-scoped surfaces to stop and name the add-organization tool (the decision record, item 3).

New content meets the same rule on its way in, so you will see three kinds of hold:

- **A file the router cannot place.** With two or more organizations, the file router checks who owns each destination before it moves anything. An item stays where it arrived, and its summary lists it under `NOT PLACED (no organization)`, when the destination resolves to no organization or to one the run does not serve. Fix the record the answer points to — a portfolio's key, a project's `portfolio_id`, an Organization record's `owned_paths` — and the next run files it. An item that no project clearly matches waits too, with `no match` as its reason, whenever the run left a project out, because it may belong to that one. So as long as a closed or an archived organization's projects stay in place, or a project has no owner, an item without a clear match waits in the inbox and is listed on every run; the scheduled sweep gives the count alone. File such an item yourself.
- **A person you confirmed but have not keyed.** In the people clarification queue, a confirmed new person's row reads `unassigned` until you have keyed the record. The queue template gives you the four steps, from saving the page to regenerating the protection list (`operations/templates/people-graph-clarification-queue-template.md`, § Keying at two or more organizations).
- **A system or vendor a new project needs.** Project setup drafts the page and hands you two steps: save it with no owner, then key it with the migration harness. Until you do, the record is unassigned and [the sweep](#the-sweep) counts it on its `CONFIG` row. That row is a reminder that a key is owed, not a fault.

No agent writes an owner key, in any of the three. [The review](#reviewing-what-they-found) is where you check that none of them is forgotten.

### Where an organization's facts live

Some facts about an organization belong in no record: how it runs, its calendars, its standing arrangements, which systems and accounts it uses. With two or more organizations they are kept in a folder named `organization-facts/` in the organization's home, and only sessions that serve that organization read them. [Which organization a run serves](#which-organization-a-run-serves) says what the home is. Make it a folder of its own, never a project's folder: closing the project would archive the facts with it. If you change which folder is the home later, move `organization-facts/` yourself; nothing reports a folder left behind. Once the session handoff is split, move the old home's `_config/` folder too: it holds the organization's handoff and corrections, and until both are in the new home its sessions follow neither. Then run `python3 core/deploy/tools/build-handoff-index.py --root <projects folder> --workspace-root <workspace folder> --apply`, because the index still lists the handoff at its old place.

People, systems and vendors stay in their own records, keyed to the organization. Your own identity stays in the workspace charter. Your memory store holds what you and your agents learned by working, not facts about an organization, because every session reads it, whichever organization it serves.

An organization with no home keeps no organization facts. With zero or one organization there is no home, and nothing moves.

The folder is yours to write. A session that finds a fact worth keeping gives it to you with the folder to put it in; it does not write the folder, and it does not save the fact to memory. The [memory contract](../core/disciplines/memory-architecture.md) states the rule (§ 2 and § 5), and [Move organization facts out of memory](#move-organization-facts-out-of-memory) has the steps for notes you already have.

## How a record is keyed

Shared records — people, systems, vendors, portfolios, and shared pages such as terms and meeting-registry entries — carry the owner key `owner_org_id`, which names an Organization record. Only a shared page, such as a terms page, may instead hold `neutral`. Records and pages anchored to a project carry no copy: they inherit their owner through `project_id`. The entity schema's owner-key section (§ 3.0d) lists where each kind of record takes its owner from, and the frontmatter schema defines which pages count as shared pages.

A person you know in two organizations is two Person records, never linked. You have one Person record of your own in each organization.

With zero or one organization, no record needs a key.

## Which organization a run serves

A run that composes or reports for your organizations serves one organization at a time, and never guesses. The decision record sets the order it is chosen in (item 7): the organization you name, else the organization of the project the run is anchored on, else the only active organization; with several and nothing to choose by, an interactive run asks.

The portfolio composer serves the organization that owns the portfolio it composes. If Organization A owns Portfolio A, a run for Portfolio A composes only Organization A's projects.

The weekly roll-up can also compose one organization-level roll-up: a single dashboard across every portfolio an organization owns, beside the per-portfolio roll-ups, which stay as they are. If Organization A owns Portfolio A and Portfolio C, its organization-level roll-up holds exactly the projects of those two portfolios' roll-ups; a project that belongs to no portfolio stays out, even when it names Organization A itself. It is for you: it names no organization in its body, it is staged in a member project's generated-files folder after you approve it, and it is never a portfolio file. The portfolio write-back contract states the rule in [Two or more organizations — the served organization](../core/standards/portfolio-writeback-contract.md).

With zero or one organization nothing changes. With two or more, the composer leaves out a portfolio or project whose owner it cannot place, lists it for you, and goes on. The one state that stops it is two or more organizations, with shared records present, whose shared records — people, systems, vendors, portfolios and shared pages — carry no owner key at all: data from before your organizations existed. The run then names the add-organization tool, which creates the Organization records and keys your shared records. The [portfolio write-back contract](../core/standards/portfolio-writeback-contract.md) states the composer's rule in its organization-tier section (§ 8).

Every other surface that reads shared records or opens a project's files follows the same order, through the [per-run rule](../core/standards/portfolio-writeback-contract.md) in the contract's § 8.6, and names the organization it served in its run summary, never in what it hands a stakeholder. Every skill that does either carries that rule in its own text, and before it opens, writes, moves or deletes any file of a project, it asks whose project it is. A run that works on several projects asks for each one, leaves out those it may not open, and tells you how many. The file router also checks who owns each item's destination. The [operational artifact inventory](../core/specs/operational-artifact-inventory.md) lists these skills, and gives a reason for each skill that has nothing to ask (§ 10). If you name an organization when the run also works in a project, the run checks both together and stops if they differ.

With two or more organizations, a run on a project with no owner stops in every skill that opens a project's files (exit 11), because nothing says whose they are. To repair it, write the `portfolio_id` of the project's portfolio in its `PROJECT.md`, and key that Portfolio record if it carries no key. A project that belongs to no portfolio takes a key of its own. The migration harness writes both keys ([Changing live data safely](#changing-live-data-safely)).

Scheduled tasks never ask. A scheduled task that reads across your projects resolves once with no organization named. With zero or one organization it runs once, exactly as before. With two or more active organizations it starts one run per active organization, each naming it, and each run reads and writes only that organization's data. Any other answer stops the task with no output and a report in its run summary; a sweep that keeps a run-log also records the stop there, so it shows as an error rather than as a run that never happened. A task anchored on one project resolves by that project. The [agent handoff framework](../core/standards/agent-handoff-framework.md) states the rule in its per-organization fan-out section (§ 12).

The document index, the searchable database `core/deploy/tools/build-doc-index.py` builds from your files, stores the owner of every file inside a project in the column `owner_org_id`. The value is a chain head, and it is empty when the owner cannot be placed. A query given `--organization <organization_id>` and `--root <projects folder>` reads only that organization's files, and it refuses a closed or an archived organization, an id it does not know, and an index built before your organizations existed. Every query needs `--root`, and a folder the index was not built from is refused. With two or more organizations, so is every query that cannot check whose a file is: a workspace root that does not hold the projects folder, or records nobody can read, a folder list in one of them included. The refusal sends you to `resolve-run-organization.py` for the reason. When that tool gives none, `python3 core/deploy/tools/resolve-path-organization.py <any project's PROJECT.md> --root <projects folder> --workspace-root <workspace folder>` does: `class=owned-paths` means that the `owned_paths` list of an Organization record cannot be read. With two or more organizations, a query leaves out the files of a closed or an archived organization and the files it cannot place, and says how many of each; one given `--organization` says so only when it left some out. The two tools that label files for the index, `core/deploy/tools/stamp-node-frontmatter.py` and `core/deploy/tools/backfill-relationship-edges.py`, leave out the same files and count them too. With one organization or none a query reads every file, a closed organization's included. Rebuild the index in full after you change an owner key or move a project to another portfolio: `python3 core/deploy/tools/build-doc-index.py --rebuild --db <index file> --root <projects folder>`. An index built before the tool stored an owner needs that rebuild once on every install, with one organization or none too: until then an update of a single file is refused with exit 3, and says to rebuild first.

Tools you run yourself — operator-local scripts and scheduled jobs outside the platform — adopt the same rule themselves: call `core/deploy/tools/resolve-run-organization.py` once per run, and once for each project whose files they open, and act on its exit code as § 8.6's table states. Nothing in the platform reaches them to enforce it.

**Each organization keeps its own session handoff.** With two or more organizations, an organization's own context has one place, its home: the first folder under `projects/` that its current record lists in `owned_paths`, or, when that record lists none, the newest record it superseded that does. Its session handoff is `_config/HANDOFF.md` there, and `SESSION_STATE.md` becomes a generated index that lists each organization's handoff file. If a session serves Organization A, it reads Organization A's handoff and no other; a platform-engineering session reads none. Until every active organization has a home, `SESSION_STATE.md` stays the one handoff they share. The [operational artifact inventory](../core/specs/operational-artifact-inventory.md) states the rule in its session-handoff section (§ 11), and [Take on a client](#take-on-a-client) has the steps.

**Corrections have three scopes.** A redirect you give applies to one project, to every project of one organization, or everywhere. A project's corrections win over its organization's, and an organization's over the platform-wide ones. Organization A's corrections are `_config/CORRECTIONS.md` in its home, beside its handoff, and only a session that serves Organization A reads or writes them. They start when the handoff does: with zero or one organization, and until the one-time split has run, there are only the project files and the platform-wide `projects/_config/CORRECTIONS.md`, as before. You review an organization's corrections yourself, in a session that serves it; the scheduled corrections review does not read them. The [memory contract](../core/disciplines/memory-architecture.md) states the rule (§ 2 and § 4).

## Protection

Each employer or client organization's record carries `protection`: the names, domains and aliases that would identify it, each rated `high` or `fuzzy`. An employer or client needs at least one entry; your own organization (`self`) may have none. The entity schema defines the field and that rule (§ 3.20, V-ORG-08).

The scanners that keep these names out of what you commit and publish do not read your records. They read one generated file, the needle list, whose sources are those records, your Person records and the [people roster](#people-on-the-roster). `core/deploy/generate-protection-needles.py` is the list's only writer: install and update never create or change it, and the only hand edit the list takes is deleting a line, as described below. The instance-path library sets where the list lives, and `PMO_LOCALIZED_NEEDLES` points it elsewhere.

**What the list holds.** Entries sit under whole-line headers, one block per organization and confidence:

```text
# protection: organization=example-client confidence=high
Example Client
example.org
```

A header is always a line of its own, and nothing follows a needle on its line: every reader treats the whole line, a trailing `# …` included, as the needle. The last block is always `neutral`. It holds the entries no record owns: a line carried over from an older, hand-filled list, an entry a record has dropped, or a line someone added by hand. It is tagged `high` as a fail-safe, so a reader that rates entries by confidence still blocks on every one of them; `neutral` means "no organization", as it does for the owner key (§ 3.0d).

**Nothing is dropped.** The generator never removes an entry. When a record stops listing one, the entry moves to the `neutral` block on the next write. Removing an entry for good takes two steps: take it out of the record and regenerate, then delete its line from the `neutral` block by hand.

**Backups.** The generator backs the list up only when a write would lose information: the first time it replaces a list it did not write, or when the old list holds a line it did not write, such as a comment you added, that the new list will not carry. The backup sits beside the list as `localized-context-needles.txt.bak.<time>`, readable and writable only by you (mode 0600). Backups are yours to delete: each holds no entry the live list lacks, only the lines it was made to keep. The generator refuses to write while the list's folder is inside a git work tree, where a backup could be committed; move the list with `PMO_LOCALIZED_NEEDLES` or `PMO_INSTANCE_PATH` first.

**What it prints.** No mode prints an organization's id, a record's path or an entry's value. The preview and `--apply` name an organization by its position in id order, with its relationship and lifecycle state; `--check` prints only counts, a staleness reason, and an organization's relationship and lifecycle state. When names wait for your answer, the last line gives the exemption file's path in a form that names nobody. No mode prints a full path of your install. Even so, keep the output out of public places. To find the record behind a finding, open your records: the generator does not name it.

**Check 84.** `deploy.sh --check` runs the generator's `--check` as Check 84 (`protection-coverage`). It fails when an employer or client organization, active, closed or archived, carries no protection entry, and when the list is stale against the records: absent, not generated, or holding a different set of entries than the records produce. With no Organization records it reads NOT-EVALUATED: nothing was compared, which is not a clean result. Check 84 ships enforcing, so a finding fails the check. A `protection-coverage.mode` file holding `warn` or `off`, in your operator-instance folder, is your override for this workspace; it is never committed.

**Runbook.**

1. Check that every employer and client organization carries `protection`; Example Client's record, for example, lists `Example Client` as a `name` and `example.org` as a `domain`, both `high`. A new organization takes its entries from its spec ([Runbooks](#runbooks)). To an existing record you add an entry by hand ([Adding an entry](#adding-an-entry)); the lines of an older list move into records only through the migration harness ([Migrating an existing list](#migrating-an-existing-list)).
2. Preview: `python3 core/deploy/generate-protection-needles.py`. It writes nothing. It lists each organization's entry counts, what `--apply` would change, whether it would make a backup, and anything it would refuse. When names from your Person records wait for your answer, settle each row before the next step ([People on the roster](#people-on-the-roster)). Put an ordinary word into the [exemption file](#exemptions) now: once it is on the list, taking it off takes three steps.
3. Apply: `python3 core/deploy/generate-protection-needles.py --apply`. It refuses, writing nothing, while an employer or client organization has no entry, when the list is a symbolic link, when the list's folder is inside a git work tree, or while names wait for your answer. When only `ONE-WORD` rows for real names are left and you have read each one, type `--apply --names-read` instead.
4. Check: run `deploy.sh --check` and read its Check 84 line. If Check 25 fails after the list is rebuilt, a name on the list can also stand in the platform's own files: open the lines it shows. When it is a person's name that is also an ordinary word, take it off the list by the three steps in [Exemptions](#exemptions), then run the check again. The name of a real person doesn't belong in a platform file: leave it on the list and have it taken out of the file. For an organization's name, see [Aliases](#aliases).
5. If a CI job scans for these names, update its `PII_NEEDLES` secret from the generated list. Check 84 cannot read that copy, so nothing tells you when it falls behind.

**Where the data flows.** The list has one writer and eight readers: the commit hook, the push guard, the CI job, the tracker-filing guard, the write guard, the organization-crossing sweep, Check 25's needle pass and the intake-desk scan.

| Producer | Artifact | Consumer | Crossing (STRIDE) | Control and fail mode |
|---|---|---|---|---|
| records (`protection`) | — | generator | Tampering: a hand-edited record | the value check add-organization uses (`_text_problem`); exit 3 with an id-free class token |
| generator | list (0600) | 8 readers | Disclosure: a list in git; an id in output | work-tree refusal; gitignore; no organization id, full path or value in any generator output |
| generator | backup (0600), only on information loss | operator | Disclosure: a backup in a repo | the same refusal; `O_EXCL\|O_NOFOLLOW` |
| operator | `PII_NEEDLES` | CI job | Drift: an unsynced copy | re-synced by the operator after each regeneration (runbook step 5); a named residual, since no check can read it |
| records ↔ list | — | Check 84 | Denial: missing entry, stale list | FAIL at the committed `enforce` (the operator may dial `warn`); zero records NOT-EVAL |
| people roster | — | generator `read_roster` | Disclosure: a name in a report | reports by `person_id` and class counts; exit 3 names line and field, never the value |
| Person records (`full_name`, `aliases`) | — | generator `read_persons` | Disclosure: a name in a report | reports by `person_id` and class counts; exit 3 names record and field where it can, never the value |
| `.exempt` file | — | generator filter | Elevation: an exemption silences a real name | whole-value match; names of people only; never an organization value or a carried line; counted |
| flat list | — | `--migrate-protection`, then harness `org-field`, then records | Tampering: a list edit between preview and apply. Disclosure: a value, an organization id or a record path in the migration's output | the digest covers the moved values; `--verify`/`--rollback`; the run is redacted in every mode (organizations by ordinal; no value, path or stop text), and the choice is recorded in its intent; `--map` refused inside the platform repository (keep it outside every repository) |
| an agent's write | a record | write guard | Disclosure: another organization's name in a record | a `high` entry is refused at every dial setting but `off`; a `fuzzy` entry, or any entry where no organization owns the file, follows the dial |
| an agent's write | an owner key, an Organization record, a project's portfolio | write guard | Tampering: ownership changed outside its tools | refused at every dial setting but `off` |
| write guard | warn log, block log | operator | Disclosure: a name in a log | a rule, a fixed reason and cause, and a digest; no organization, entry, path or command |
| scan core, resolver, list | — | write guard | Denial: a part missing, failing or unreadable | reported as not checked, never as clean: a row at `warn`, a refusal at `enforce` |
| files at rest | report, warn log | operator, and the agent that starts a scheduled run | Disclosure: a name or a path in a report | keyed ids and counts; no organization, entry or path. Showing a finding is refused in an agent session |
| operator | accepted findings, access journal (0700 folder) | sweep | Tampering: a real crossing accepted to hide it | refused in an agent session; each acceptance is journaled first, and one with no journal line is counted and warned on |

### Adding an entry

No command adds a new entry to a record that exists. Write it by hand, in your own editor. This works in every state of the organization, `archived` included. An entry has three fields: `kind` is `name`, `domain` or `alias`, `value` is the text to protect, and `confidence` is `high` or `fuzzy`. For a name from the people roster, add one entry for each spelling the roster gives. Here Example Client's record gets its second entry, a person's name:

```yaml
protection:
  - kind: name
    value: "Example Client"
    confidence: high
  - kind: name
    value: "Ann Example"
    confidence: high
```

Put the entry in the list that is there, in the form shown, and keep to the one `protection:` line. If that line says `protection: []`, take the `[]` out first. Then regenerate the list and check it, by steps 2 to 5 of the runbook above. The preview counts each organization's entries: when this one's count has not gone up by one, compare your entry with the example before you go on.

If a field is missing, extra or misspelled, if `kind` or `confidence` holds another word, or if the value is empty or holds `#`, a double quote, a backslash or a tab, the generator stops. It prints `INPUT-FAILURE` with the class `value` or `enum`, does not say which record or entry it is, and writes nothing, so the old list stays in use. Check 84 fails until you correct the entry.

### People on the roster

The generator also writes the names of people into the list. It reads them from two places and changes neither: `preferred_name` and `name_spelling` of each entry on your people roster, and, once you have an Organization record, `full_name` and `aliases` of each Person record, whether the person is on the roster or not. The roster is an operator-instance file the instance-path library names, and `PMO_PEOPLE_ROSTER` points it elsewhere. A name is matched the way it is written, so write it the way it appears in text: `Ann Example`, not `Example, Ann`.

A name added to the roster or to a Person record is not a needle until the generator runs again, and until then Check 84 fails the list as stale. Run the generator after a roster edit, as the clarification queue's keying steps do, and each time you add a Person page or change a name, an alias or an owner key on one. TE-1, the people coverage graph's roster-touch trigger, names the run after a roster edit ([§ 3.3](../core/disciplines/people-coverage-graph.md#33-roster-touch-auto-invoke-of-the-protection-generator)), but no hook fires it. `core/deploy/extract-roster-needles.sh` remains as an entry point that runs the generator's `--apply`, with or without a roster, and writes nothing itself. It takes no arguments, so `--names-read`, described below, goes to the generator itself. A departed person's name stays on the list.

Each name goes under its person's organization, by the first rule that applies:

1. The person is an organization's operator, the Person its record names in `operator_person_id`: the name is not written.
2. There are no Organization records: the `neutral` block.
3. The person's Person record carries an owner key: that organization.
4. There is no Person record for the person, and the roster entry carries `owner_org_hint`: that organization.
5. Neither, and there is one organization: that organization.
6. Neither, and there are two or more: the `neutral` block.

A key or hint that holds `neutral`, names no organization or cannot be read puts the name in the `neutral` block; an id that another record supersedes resolves to the record that supersedes it. A roster entry with no Person record may carry `owner_org_hint`, an operator hint naming its organization. The hint never satisfies the ownership rule in `core/schemas/entity-field-schemas.md` § 3.0d: once a Person record exists for that `person_id`, the record alone decides, and a hint that disagrees is reported.

A person's name the generator cannot attribute is written to the `neutral` block. `neutral` means no organization: the name still blocks at commit and at a public destination, but the write guard does not check it against another organization's private destination until its owner is keyed. `deploy.sh --check` reports how many such names there are as `roster-unassigned` on Check 84's OK line when the list is current; the generator's `--check` row, which Check 84 reads, always carries it, so read that count after you edit the roster or a Person record too.

**Confidence by form.** A name of two or more words is written as `high`, a one-word name as `fuzzy`, because a single word is often an ordinary word as well. The commit hook blocks on every entry whatever its confidence; only a reader that rates entries by confidence treats the two differently.

**What is left out.** Three kinds of a person's name are not written, and the preview and `--apply` count each kind: an operator's own name (rule 1), a name in the [exemption file](#exemptions), and a name under five characters, since a short fragment matches too much ordinary text. An operator can have a second page: a name on another Person record that equals an operator's name (capitals and small letters count as the same for A to Z) is left out as well, with a `SKIP operator-name` row. The five-character floor applies only to a new name of a person: a name shorter than five characters is not added to the list. An entry already in the list, whatever its length, is carried forward and keeps blocking (it moves to the `neutral` block if no record owns it), and an organization's own protection values are never filtered.

If your own name is on the list already, for example from an older list, it stays there and goes on blocking. Delete its line from the `neutral` block. If your organization's `protection` holds it, take it out there first and run the generator.

**Names that wait for your answer.** Two kinds of new name on a Person record stop `--apply`. It ends with exit 2, writes nothing, and prints one row for each name: the `person_id`, the field, and the place in that field, so `value=2` is the second alias. The preview prints the same text after `--apply would refuse:`. Until each row is settled, the old list stays in use and Check 84 fails it as stale. A name that the roster or an organization's `protection` puts on the list is not asked about, and neither is one that is on it already.

| Row | What it means | What to do |
|---|---|---|
| `PART-OF-OPERATOR` | The name is part of an operator's own name | Add it to the [exemption file](#exemptions). That is the usual answer: on the list it would also stop your own pushes, because your name stands in each commit. Or [add it to the `protection`](#adding-an-entry) of the person's organization. With two or more organizations, a person without an owner key takes an exemption line, or gets the owner key first. Then run the generator again; `--names-read` does not settle this row |
| `ONE-WORD` | A one-word name. On the list, it stops every commit and push that holds the word, also inside a longer one | Add an ordinary word to the exemption file. For a real name, do nothing. When you have read each of these rows, run `python3 core/deploy/generate-protection-needles.py --apply --names-read` |

`--names-read` is your word that you have read the rows. An agent that meets this stop reports the rows to you: it answers none of them and does not add the flag.

**Person records that stop a run.** The generator takes names from two fields in the block at the top of a Person page, `full_name` and `aliases`, and from nothing else on the page. When a run stops for a reason in the table below, the generator writes nothing and ends with exit 3 and `INPUT-FAILURE class=person`. The old list stays in use. The preview and `--apply` also say what is wrong:

| What it says | What to do |
|---|---|
| Pages in the people folder say they are a Person, or cannot be opened, and give no usable record | If one is a copy or a note, move it out of the folder, or give it a name that begins with a dot. Otherwise compare the pages in `_pmo/people/`, subfolders included, with the Person template (`operations/templates/person-entity-template.md`), those you changed last first, and repair the one that differs in its fields |
| Person records give no `full_name` | Write the name on the page. `unknown` or a placeholder does not count |
| A Person record holds a form the generator does not read | Write it like this: `full_name: "Ann Example"`, `aliases: ["Annie Example"]` |
| A Person record holds a value the protection rules refuse | Write the name without a `#`, a double quote, a backslash or a control character |
| An Organization record's `operator_person_id` holds an id with no name on a Person record or the roster | Your own name is not known, so it cannot be left out. Give the Person page with that id a `full_name`, or make that page from the Person template |

Any other file in the people folder stops nothing. The preview and `--apply` count it and do not read it for names, and that includes a file that is not text, such as a photo. When two Person records share an id, the run stops with `INPUT-FAILURE class=discovery` and says no more: compare the `person_id` lines of your Person pages, and give one of the two an id of its own, or remove the copy.

**What it reports.** The preview and `--apply` name each person by `person_id` and each roster line by number, with what happened: an operator skipped, a name that equals an operator's, a person with no organization, a key or hint that cannot be used, a hint that disagrees with a Person record, a name that waits for your answer, a name written in a form the roster template does not use, or a name before any `person_id`. They never print a name. `--check` prints none of these rows, only the `roster-unassigned` count. A roster line that gives a name in any other form, or a name the value rule refuses, stops the run with exit 3, naming the line and field but not the value.

### Aliases

When an organization's name is an ordinary word, an entry for the bare name would block every use of that word. Leave the bare name out and record the forms that do identify the organization, such as its name with its legal suffix or a product name, as `kind: alias` entries, for example `{"kind": "alias", "value": "Example Client Ltd", "confidence": "high"}`. An alias is a `protection` entry like any other: it satisfies the at-least-one rule, the generator writes it under its organization, and you add one to an existing record by hand ([Adding an entry](#adding-an-entry)). Only a line that is already in the list moves into a record through the migration harness ([Migrating an existing list](#migrating-an-existing-list)). The generator reads an organization's own names only from its `protection`; the names of its people come from the roster and the Person records as well ([People on the roster](#people-on-the-roster)).

### Exemptions

A person's name that is also an ordinary word would block every use of the word. The exemption file keeps such a name out of the list. It sits beside the list as `localized-context-needles.txt.exempt`, and like the list it is an operator-instance file: it is never committed, and the repository ignores the name. To start one, from the platform checkout: `cp -n core/config/localized-context-needles.txt.exempt.example "${CLAUDE_WORKSPACE_ROOT:-$HOME/Claude}/pmo-instance/localized-context-needles.txt.exempt"`. This never overwrites a file that is there. The stop for waiting names gives the file's path in its last line, and says whether it is there yet. If you moved the list with `PMO_LOCALIZED_NEEDLES` or `PMO_INSTANCE_PATH`, use that path.

It holds one value per line; blank lines and lines whose first non-space character is `#` are skipped. A person's name equal to a whole line, ignoring ASCII case, is not written to the list, and the preview and `--apply` count the names it filtered. It filters names of people only: it never filters an organization's `protection` entry, and it never removes a line already in the list. To take an ordinary word off the list again: (1) add it to this file, (2) run the generator with `--apply`, which moves the entry to the `neutral` block, (3) delete its line there by hand.

### Migrating an existing list

A list filled by hand before your organizations existed keeps its entries in the `neutral` block, owned by no organization. `add-organization.py --migrate-protection` moves each entry it can attribute into its organization's `protection` through the migration harness, so the move previews, applies, verifies and rolls back as [Changing live data safely](#changing-live-data-safely) describes. It never writes the list, the roster or a Person record: the generator re-creates the list afterwards.

1. Preview: `python3 core/deploy/tools/add-organization.py --root <projects folder> --migrate-protection`. It writes nothing. It gives each entry line, by its number in the file, a class: already in a record or placed from the roster or a Person record (the generator writes it), filtered (listed for you to delete), refused by the value rule, matched (equal, ignoring ASCII case, to exactly one organization's name or to an entry it already has), ambiguous (it matches two or more organizations), or unowned. A matched line moves to its organization, and the generator writes a line already in a record, or a person's name it attributes, under that organization; every other line stays in the `neutral` block. A Person page the generator can't use stops the migration as well. It prints `INPUT-FAILURE class=person`, or `class=discovery` when two records share an id, and no more. The generator's preview says what it can about the cause, and **Person records that stop a run** above says what to do.

   The migration prints no protected value and no record path in any mode: the preview, `--apply`, and `--verify` and `--rollback` for its run. It names each receiving organization by its ordinal: its position in the sorted list of organization ids, counting only records that no other record supersedes. The report gives each moved line the same ordinal, and any other file appears as "a file (name withheld)". `--apply --plan` takes the digest it prints. To see which files a failed run named, read that run's entries in `_config/.migration-harness-journal.jsonl`.

   To move a matched, ambiguous or unowned line to an organization you choose, write a map file outside every repository that names the line by its number, `{"map_version": 1, "lines": {"2": {"organization": "example-client", "kind": "alias", "confidence": "high"}}}`, and preview again with `--map <map file>`. Map only a line that you know to be an organization's: an entry in `protection` is no longer reached by the exemption file. The tool refuses a map inside the platform repository. An edit to the list after the preview changes what moves, so the digest no longer matches and the apply refuses.
2. Apply: run the same command with `--apply --plan <digest>`, and keep the run id it prints. Lines left unowned or ambiguous stay in the `neutral` block and keep blocking; while any remain, or while an employer or client organization would have no protection entry, the run exits 1.
3. Verify: `python3 core/deploy/tools/add-organization.py --root <projects folder> --verify <run-id>`. To undo the run, preview `--rollback <run-id>`, then apply it with `--apply --plan <digest>`.
4. Regenerate: `python3 core/deploy/generate-protection-needles.py --apply`. The moved entries now come from their records, so the list carries them under their organizations.
5. Check: run `deploy.sh --check` and read its Check 84 line.
6. Delete by hand each line left in the `neutral` block that you no longer want, the lines the preview listed as filtered among them. The generator never removes a line for you.

## Catching crossings

A crossing is one organization's content landing in another's records. Two guards stop an agent from making one: the tracker-filing guard reads what an agent files to a tracker ([What the boundary does today](#what-the-boundary-does-today)), and the write guard reads what an agent writes to a file. Neither reads what you write in your own editor, or what a shell command writes. The sweep finds those afterwards: it reads the files already on disk and reports each crossing in them. It changes no file.

### The write guard

Before an agent's write lands, the write guard (`core/hooks/block-org-write-guard.sh`) works out which organization owns the file, then looks for any other organization's protection entries in what the write adds. If Organization A owns a project's risk log and an agent adds a line naming Example Client, a `high` entry of Organization B, the write is refused. What the file already held is not reported, so an old crossing does not block a new, unrelated edit.

**What matches an entry.** Its words, in order, in any case, with only space between them. A double space, a tab or a no-break space does not hide a name, and neither does a wrap onto the next line, inside a list item or a block quote too. A blank line, a new list item or a new heading between two words does separate them. A name split by markup, by a hyphen or by an abbreviation is another spelling: add each odd spelling you meet to the organization's `protection` as an entry of its own. An accented letter is one letter, however the text or the list stores it. Both guards and the sweep match this way, the filing guard at every tracker, private or public. A public tracker takes no entry of the list, whoever it belongs to.

The first and the last word of an entry may be part of a longer word: the entry `Example Co` also matches "an example cost report". A short or ordinary `high` entry therefore refuses text that has nothing to do with the organization. Record a fuller form instead, such as `Example Co Ltd` ([Aliases](#aliases)). For one match you have checked and know to be false, add a phrase from the line to the allowlist (**After a refusal**, below).

**An organization's own names excuse other entries.** In a record of Organization A, another organization's entry is not looked for when it is part of one of A's own entries, or when it holds one of A's own entries as whole words. So a short own name also excuses longer names that hold it as a word: with `AM` as A's entry, another organization's `AM Holdings` is not looked for in A's records. `Example Client` still is, because there `am` is only part of a word, and so is `am.example`, because a domain keeps its dots. If a short name of your own excuses too much, record its fuller form instead. A tracker bound to A, and the sweep of A's files, follow the same rule.

**Names count too.** The write guard reads the name of each file and folder a write creates. The sweep reads the names that are there. Both use the same rule as for text, and what follows is the same as for a line. In a name, a hyphen, an underscore or a dot is a space as well, so `example-client_plan.docx` carries the entry `Example Client`. An entry with a dot between two letters or digits, such as a domain, is looked for with its dots. A capital letter separates nothing, so `ExampleClient.docx` does not. A file or folder that has the name already stops no write: the sweep reports it. To clear one, rename the file or folder, or accept the finding by its id ([The sweep](#the-sweep)). A PDF or an Office file is checked by its name only.

It also refuses the changes that decide who owns what, because those belong to the tools in [Changing live data safely](#changing-live-data-safely) and [Runbooks](#runbooks), and to you.

| What an agent does | Organizations it takes | What happens |
|---|---|---|
| Adds another organization's `high` entry to a record | two or more | Refused |
| Adds another organization's `fuzzy` entry to a record | two or more | Follows the dial |
| Adds any organization's entry to a file no organization can be shown to own: a neutral page, an unassigned record, a file outside the workspace | two or more | Follows the dial |
| Writes to a record that has no owner, or adds a file to a project that has none | two or more | Follows the dial |
| Creates a person, system, vendor, portfolio or shared page with no owner | two or more | Refused |
| Writes to a record of a closed or archived organization | two or more | Refused |
| Adds, changes or clears `owner_org_id` | one or more | Refused |
| Changes a project's `portfolio_id` so that the organization its own record gives it changes, or so that a record that gave none now gives one or names a portfolio that has no record, even where the project's folder already places it | two or more | Refused |
| Creates an Organization record, or changes one's frontmatter | any number | Refused |
| Runs the migration harness or the add-organization tool with `--apply` on your projects folder, or the harness on your operator config or your memory store; or applies a rollback with either, on any folder | any number | Refused |
| Shows or accepts a finding of [the sweep](#the-sweep) | any number | Refused |
| Writes a list or a bundle with [the export tool](#export-an-organization); or writes a list, disposes of files or puts them back with [the disposal tool](#dispose-of-an-organization) | any number | Refused |
| Writes something the guard could not check | two or more; one when a part of the guard is missing | Follows the dial |

**The dial.** `.claude/hooks/.org-write-guard-mode` holds `warn`, `enforce` or `off`. It ships at `warn`: a write that follows the dial goes through and leaves a row in the guard's log. At `enforce` it is refused. `off` stops the whole guard, the refusals above included.

**After a refusal.** The message says why, names no organization, and gives the next step. Where that step is yours, such as keying a record, editing an Organization record, moving a project, applying a run, accepting a finding or disposing of an organization, the agent hands you the command or the change. If the refused text is not another organization's content, add a phrase from that line to `.claude/scope-segregation-allowlist.txt`; both guards and the sweep then pass every line, and every file or folder name, that holds the phrase. When the cause in the message or the row is `error`, `python3 core/deploy/tools/resolve-run-organization.py --root <projects folder>` names a damaged Organization record and what is wrong with it, and you repair that file by hand.

**A mention is judged like a run.** A command that names the migration harness, the add-organization tool, the sweep, the export tool or the disposal tool, and spells an option of it that only you may use, is refused wherever a run of it would be, even where the text only talks about it, as in a commit message or a search. Put such a text in a file and pass the file (`git commit -F`, `gh --body-file`). To search a tool's code, leave the dashes off the option.

**Before it can compare anything,** the needle list must say whose entry is whose. A list filled by hand before your organizations existed has no organization headers, so the guard reports each write as not checked, never as clean. [Migrate the list](#migrating-an-existing-list) first. The guard says the same of a list that is missing, cannot be read, or has a header line that is not well formed (`list-malformed`).

**What it does not see.** It reads an agent's file writes, and the commands the table above names: applying with either of the two tools, showing or accepting a finding, and listing, exporting or disposing of an organization's files. It reads nothing else. A file written by a shell command, a document written through a connector, and any write while hooks are bypassed all pass it. [The sweep](#the-sweep) finds what such a write leaves in your projects folder; a document outside your workspace it does not. The guard's own header lists its gaps, each with the sign that shows it happening, and the [hook registry](../core/rules/bypass-mode-readiness/block-org-write-guard.md) carries the same list.

### The sweep

The sweep (`core/deploy/tools/sweep-organization-crossings.py`) looks for what the guards never saw. `deploy.sh --check` runs it as Check 86, and you can schedule it weekly as the routine `organization-crossing-sweep`. Nothing runs on a schedule until that routine is registered, which is the last step of [taking on a client](#take-on-a-client). With fewer than two organizations it has nothing to compare: it says it is inert, and stops. It says so only when nothing shows another one: no other file that may be a record because it is damaged or cannot be read, and no other organization named by a header of the needle list or by an id on a page beside the records. The guards count the same way. When something does show another one, the run is not evaluated instead. To run it yourself:

```bash
python3 core/deploy/tools/sweep-organization-crossings.py --root <projects folder> --workspace-root <workspace folder>
```

It reads, as text, every file under your projects folder, archived projects included, and every folder an Organization record lists in `owned_paths`. It does not look inside a file that is not text, such as an image, a PDF or an Office file, or inside a very large one. The report counts those as `not-text`. It also reads names: the name of each of these files, `not-text` ones included, and of each folder above it, from your projects folder or the listed folder down. It matches entries the way the guards do. Its report names no organization, entry or file: an organization is an id that starts with `p-`, and a finding one that starts with `f-`. [The sweep's standard](../core/standards/organization-crossing-sweep.md) explains every row.

| Finding | What it found | What you do |
|---|---|---|
| `crossing` | another organization's entry in a file that an active, closed or archived organization owns, or in the name of that file or of a folder above it | Move or reword the text, or rename the file or folder. Accept it only when the match is false |
| `neutral-exposure` | an organization's `high` entry in a record that belongs to none, such as an initiative or a shared page, or in the name of that record or of a folder above it | Accept it if the record is shared with that organization. Otherwise take the entry out |
| `mixed` | `high` entries of two or more organizations in a file no organization can be shown to own, or in one name there | Give the file an owner, or split it. Accept it if it is meant to name them all. Two files of the platform's own are, both in `_config/` in your projects folder: the handoff index (`SESSION_STATE.md`) and the migration harness's journal (`.migration-harness-journal.jsonl`) name organizations by id. If two or more of your organizations have a `high` entry that is also their id, expect a finding for each file, and accept it once. The index also gives each organization's home folder, so an entry that is a word of a folder's name can make the index a finding on its own |

**What Check 86 says.**

| Line | Meaning |
|---|---|
| `OK` | every file it reads as text was read, and nothing new was found. The line says how many files that was, and how many it did not read because they are not text. It also says how many organizations had nothing to look for: one, when every other organization is your own (`self`) and has no entry, and that is as it should be. In the sweep's own report that organization's `PARTITION` row reads `EVALUATED` with `no-entries` |
| `WARN` | a new finding, a record that needs a key, or an accepted finding the access journal cannot explain. While the check is at `warn`, none of these fails `deploy.sh --check` |
| `NOT-EVAL` | part of the work was not done, so the result is not clean. The line gives the reason, and the next table says what to do about it |
| `FAIL` | the report cannot be trusted: it is incomplete, or the sweep missed the entry it plants to test itself. At `enforce`, a new finding also reads `FAIL`, and so does an accepted finding the access journal cannot explain |
| `FAIL` with `cannot be evaluated` | the check could not work out how many days have passed. That is a fault of the platform or of Python on this machine, not of your records |
| `INFO … inert` | fewer than two organizations, and nothing that shows another one. The line gives the number it counted and the folder it read. Compare the number with the last one you noted, because a lost record reads the same way |
| `… shakedown — …` | whether this check still wants your decision on its setting. `OK`: not yet. `WARN` with `GRADUATION-DUE`: it is due. `FAIL` with `GRADUATION-OVERDUE`: it is late. `INFO` with `shakedown — not applied`: fewer than two organizations, so there is nothing to decide. `INFO` with `decided on this install`: your own file holds your decision, and deleting that file takes it back |

**What a `NOT-EVAL` reason asks of you.**

| Reason | What it means | What you do |
|---|---|---|
| `zero-files` | The run counted no file for an organization, not even its own record. An organization that nothing is keyed to does not read this way: its record is a file, so its row says `EVALUATED` with `files=1`, or `files=2` with your Person record in it, and one more for each copy the migration harness left of either | If a `deadline` line stands beside it, the run stopped early: act on that line. Otherwise look at the organization's record first: it must be a file of its own and not a link, which the sweep does not follow |
| `empty-scan-set` | There was no entry to look for in some files, and there should have been: another organization has none on the list, or shares all of its entries, or its record does not give its `relationship` | Add an entry of its own to that organization's record, or the `relationship` when that is missing, and [generate the list](#protection) again |
| `spoke-stopped` | The process that reads one part of the files gave no result the sweep could use. When the needle list is why, a line whose reason starts with `list-` stands beside it | Act on that line first. With no such line, run the sweep again. If the reason comes back, run the sweep with `--self-test` alone, which reads none of your files, and report what it prints |
| `list-absent` | There is no needle list yet | [Generate it](#protection) |
| `list-untagged` | The list does not say whose entry is whose, or holds no organization's entry | [Migrate it](#migrating-an-existing-list). If no organization has an entry yet, add one to a record and [generate the list](#protection) |
| `list-malformed` | A header line in the list is not well formed, so the entries below it count for no organization. The rest of the list was still used, so read the findings too | Correct the line, or [generate the list](#protection) again |
| `dispatcher-stop`, `organization-records` | The sweep could not settle which organizations there are: a record is damaged or cannot be read, or the list or a page in `_config/` names an organization that has no record | Check that each Organization record opens and is well formed. If one is missing, restore it. [Generate the list](#protection) again only when that organization is really gone |
| `list-unreadable` | The list is there and cannot be read. Your account has no permission to read it, a folder or a link that leads nowhere stands in its place, or it is not plain text | No permission: make it readable for your account. A folder or a dead link: take it away and, if you still have the list, put the list itself in its place, not a link to it. Then [generate the list](#protection); without the old one, it holds only what your records and your roster hold. Not plain text, because it was saved as UTF-16 or has a NUL character in it: save it again as UTF-8 text without that character |
| `owned-paths`, `owned-path-outside-workspace` | An Organization record's `owned_paths` cannot be read, or lists a folder outside your workspace, which the sweep does not walk | Correct `owned_paths` in that record |
| `deadline` | The run reached its three-minute limit | Run the sweep yourself with a longer one, such as `--budget-seconds 600` |
| `file-unreadable`, `folder-unreadable`, `git-tree-unreadable` | A file, a folder or a repository could not be read | Make it readable for your account, and run again |
| `control`, `conservation`, `placement-error` | The sweep did not pass its own checks, or could not work out where a file belongs | Run it again. If the reason comes back, report it |

**The first run** reports at once every neutral record and mixed file that was there before the sweep, and every file and folder whose name carries another organization's entry. Work through them in your own terminal, adding one of these to the command above:

1. `--show <f-id>` prints the file and the line. When a name carries the entry, it prints the path and says so.
2. `--accept <f-id>` accepts it, when the table above says to. You can give several ids. If it answers `baseline-home-absent`, run the platform update once: the update creates the folder that keeps what you accept.
3. For a real crossing, fix the text, or rename the file or folder. Never accept one to clear the report.

`--accept-current` accepts everything a run would report now, real crossings included. Use it only when you have looked at every finding in the report.

**Showing and accepting are yours alone.** An agent may run the sweep and hand you the command for a finding. The write guard refuses an agent that runs `--show` or `--accept` itself (`BLOCK-ORG-WRITE-012`), and the sweep refuses too. Each use adds a line to `access.log`, beside the accepted findings in `~/.local/state/pmo-platform/organization-sweep/`.

**When an accepted finding comes back.** Archiving a project brings none back. Otherwise it depends on what you accepted:

| You accepted | It covers | It comes back when |
|---|---|---|
| a `crossing` in a text | the file, the entry and the line | the line is edited, the file or a folder above it is renamed or moved, or the file's owner changes, as when a new Organization record replaces the old one |
| a `neutral-exposure` in a text | the file and one organization, whatever its lines say. Editing the line, or adding another one that names the same organization, brings nothing back. Another organization's entry in the file is a finding of its own | the file or a folder above it is renamed or moved, or a new Organization record replaces that organization's |
| a `mixed` finding in a text | the file and the organizations it names, whatever its lines say. Editing the line brings nothing back | the file or a folder above it is renamed or moved, the file names one organization more, or one fewer with two or more left, or a new Organization record replaces one of theirs |
| any finding in a name | the path down to that name, and nothing about what the file or folder holds | the file or folder, or a folder above it, is renamed or moved and still carries the entry, or its owner or the organizations it names change, as in the rows above |

### Reviewing what they found

At `warn`, each write the guard would have refused is one row in `.claude/hooks/org-write-guard-warn-log.jsonl`. A row holds the time, the rule, the tool, a reason, a cause and a digest, and never an organization, an entry or a path. Refusals go to `.claude/hooks/block-log.jsonl`. The sweep's findings are in its report. The same review covers what waits for an owner ([Unassigned](#unassigned)).

**When.** At the end of the three-day shakedown after the guard is installed, at each release's Stage 13 close, whenever Check 86 warns, and before you set either dial to `enforce`. With fewer than two organizations the sweep is inert, and there may be nothing to review. Compare the number of organizations with your last note all the same (step 5): when a record is gone, the sweep can read as inert too.

**How.**

1. Check that both were working. For the guard, run `docs/scripts/validate-install.sh` and read its `INSTALL-HOOK-WIRING-REHOME` line: an empty log from sessions that loaded no hooks says nothing. Then run `grep -s 'block-org-write-guard\] WORKSPACE-MISSING' .claude/hooks/hook-errors.log`. Each line is from a day, in UTC, on which a workspace setting, `CLAUDE_WORKSPACE_ROOT` or `PMO_SCOPE_GUARD_ROOT`, named a folder that was not found, and the guard may not have run its checks. A day has one line, or more when calls came at the same moment. Correct the setting where you made it, since both are environment variables, and start a new session. No line, or no such file, means that no such day was recorded. It doesn't prove that the setting is right. For the sweep, run it and read `CONTROL`, which must say `PASS`, and the `files=` count of each organization's `PARTITION` row. A count that fell sharply means the sweep no longer looks where that organization's work is. A count of 1 or 2, or one more for each copy the migration harness left of those files, means that nothing is keyed to the organization but its own record and your Person record in it, although the row says `EVALUATED`. In both cases check that its portfolio and projects are keyed to it, and that its record lists its other folders in `owned_paths`. An inert run prints no `CONTROL` row: for that run, go to step 5 and compare the number of organizations.
2. Act on each of the sweep's findings, by the table in [The sweep](#the-sweep). A `CONFIG` row counts files whose record needs a key: preview the add-organization tool with a spec that lists your organizations by id alone ([Take on a client](#take-on-a-client)), and it names each record that has none, but for those of a closed or an archived organization, which it counts and leaves as they are. The row also counts what that tool does not name: a copy the migration harness left of a file that is gone, and a record a rollback set aside. Delete those once you will not undo the run ([Changing live data safely](#changing-live-data-safely)).
3. Clear what waits for an owner: the items still in an `_inbox/` folder that the file router listed under `NOT PLACED (no organization)`, the rows of the people clarification queue that read `unassigned`, and the system and vendor pages project setup handed you, which the sweep's `CONFIG` row counts until they are keyed. [Unassigned](#unassigned) says what clears each. Nothing else reminds you of a held file or a queue row.
4. Count the guard's rows for each rule, split by reason and cause: `jq -r '[.rule, .reason, .cause] | join(" · ")' .claude/hooks/org-write-guard-warn-log.jsonl | sort | uniq -c`.
5. Read the counts that watch known gaps. In the guard's log: `unplaceable · outside-root` (the agent's memory store, and configuration kept outside the workspace), `neutral · program-corrections` (the corrections file no organization owns), `unplaceable · conflicting` and `unplaceable · unresolved` (a folder two records claim, or a project whose portfolio has no record: the file router can still file there, because it asks the run-level resolver), and the rows of `.claude/hooks/bypass-log.jsonl` that name this hook. In the migration harness's journal, `_config/.migration-harness-journal.jsonl` in your projects folder: an `intent` row with `agent_session` true, and any `restored`, `set-aside` or `rolled-back` row from a time when you undid nothing. Each is a run the guard leaves to you and did not see. `jq -r 'select((.event == "intent" and .agent_session) or (.event | IN("restored", "set-aside", "rolled-back"))) | [.ts, .event, .run_id] | join(" · ")' <journal>` lists them. In the sweep's report: the `RESIDUAL` and `NOT-EVALUATED` rows, the counts on the `DENOM` row of what it did not read as text, and `fuzzy=` and `single=` on the neutral and unplaceable `PARTITION` rows. If you keep a document index, rebuild it in full when an owner key, a project's portfolio or an Organization record has changed since the last rebuild, and read its `owners` line: `unassigned`, `unreadable` and `error` count the files a query for one organization leaves out. An update of one file says the same about that file, as `owner=`. When it could not look the owner up it exits 5 and says why on one line: until you fix that and update the file again, or rebuild, every query for one organization leaves it out.

   Two `RESIDUAL` labels ask something of you. `owned-path-absent` counts folders that an Organization record lists in `owned_paths` and that are not there: create the folder, or correct its spelling in the record, because until the two agree, work in the real folder is not matched to that organization by its folder, and is not read at all if the folder is outside your projects folder. The folders of an organization you [disposed of](#dispose-of-an-organization) are counted too: leave those as they are. `special-file` counts entries that are neither a file nor a folder, such as a socket: move them out of your work folders.

   For each finding of the sweep, look in the guard's log for a row from the time the file last changed. The log holds no path, so match by time; its times are in UTC. No row suggests that the text did not come through the guard: you wrote it in your own editor, a shell command wrote it, or a session that loaded no hooks. It proves nothing by itself, because the text can be older than the guard, the second organization or the list entry, the guard can have been `off`, and a later edit to the same file moves its time. A document written through a connector into another system leaves nothing in either report. Look at what your connectors wrote since the last review, in the connected system's own history.

   Note the number of organizations each time, with the date, in a file of your own outside the platform repository. It is `organizations=` on the sweep's `SCOPE` row, and `head(s)` on Check 84's `OK` line, which gives way to `no Organization records` when there are none. If it is lower than the last number you noted, or did not rise when you added an organization, a record is gone or no longer reads as one: restore it. When nothing else names that organization, this number may be the only sign.
6. Read `access.log`. Each line should be something you remember doing, started from a terminal and not from an agent. `unjournaled=` on the sweep's `ACCESS` row should be 0.
7. Take a sample of each guard rule's rows, finding each write by its time, and of the sweep's findings. Judge each one: a true positive, benign, or required by a procedure.
8. Write one line for each guard rule and one for Check 86 in your own note, the file from step 5: `specificity reading YYYY-MM-DD: n sampled of N — TP n / benign n / mandated n`. Keep these lines out of the platform repository, its issues and its pull requests, because they count events in your own files. When there was nothing to review, write that, with the date and the number of organizations.

Set a dial to `enforce` when the sample shows that its rules catch real crossings and stop no work you need. With two or more organizations, finish every organization's home first ([Take on a client](#take-on-a-client), steps 6 and 7): until then they share one session handoff, and a session-end write to it that names any of them is refused. The guard's dial is described above. Check 86's setting is a default in `deploy.sh`; a file named `organization-crossings.mode` in your [instance folder](workspace-setup.md#25-tier-semantics--quick-reference), holding `warn`, `enforce` or `off`, overrides it on your install. The decision is yours; nothing sets either one for you.

**Check 86 asks for your decision.** With two or more organizations, and when the sweep cannot tell how many there are, it says from day 60 that your decision is due, and from day 90 it fails until there is one. The days run from the start date in `deploy.sh` (`ORGANIZATION_CROSSINGS_ROLLOUT_ARMED`), not from the day your second organization joined. A closed or an archived organization still counts. With fewer than two, it does not ask.

To answer, put `warn` or `enforce` in your own `organization-crossings.mode` file, before day 90 if you can. You can also answer before the check asks, whatever your number of organizations: from then on the result of a whole run does not depend on this check's dates. The check goes on running at that setting and stops asking, and each run says that this install has decided. The answer holds until you delete the file, also when another organization joins later. An empty file, or one with any other word, is no answer. Nothing about your answer goes into the platform repository. To change the setting for every install instead, see Check 86's row in the flip-decision table (`core/standards/gate-efficacy-standard.md`, § Flip-decision status).

## Changing live data safely

Your organization data changes through one tool, the migration harness (`core/deploy/tools/migration-harness.py`). It is the only tool that writes an owner key, or an Organization record after the record is created; the lifecycle matrix names it as that writer (`core/schemas/entity-field-lifecycle-matrix.md`, rows CW-7 and CW-8, and § 6.20). You add to three fields of that record by hand: `owned_paths` ([Take on a client](#take-on-a-client), step 6), `policy` ([Export an organization](#export-an-organization), step 1) and `protection` ([Adding an entry](#adding-an-entry)). It also creates the records the add-organization tool asks it to create, your Organization record and your own Person record in each organization, and when you take on a second organization it moves an initiative's sponsor to free text (row CW-9). When you [move work between organizations](#move-work-between-organizations), it also changes a project's `portfolio_id` and the copy in its rollup (row CW-8). It [closes, archives and reopens an organization](#close-archive-or-reopen-an-organization). With two or more organizations it also [moves the notes you name out of your memory store](#move-organization-facts-out-of-memory), and it can [add the missing organization key to a tracker](platform-config-reference.md#adding-the-key-to-an-existing-tracker) in your operator config. You run it yourself; an update never does (UPDATE.md § 3.7). Applying and rolling back are yours to run, from your own terminal: an agent never runs `--apply` or `--rollback … --apply` on your projects folder or your memory store (`core/rules/operations-bridge.md`, rules 1 and 2), nor on your operator config, which is your own file. The write guard refuses the command if one tries (`BLOCK-ORG-WRITE-011`). An agent may run the preview, `--verify`, and an apply in which every folder it names is a copy elsewhere, written out as a path and not held in a variable, but never an applied rollback.

A run has four steps, and nothing is written before the second:

1. **Preview.** Run it without `--apply`. It lists every file it would change, the lines it would write and the reason, and ends with a plan digest. When it closes, archives or reopens an organization, or moves a record between two, it also prints an `effect` line for each thing that follows from the change; an effect never stops a run. It writes nothing.
2. **Apply.** Run the same command with `--apply --plan <digest>`. The digest is your confirmation of the plan you saw: if a file the plan depends on has changed since the preview, the digest no longer matches and the harness refuses. Before it writes a file, it copies it beside itself as `.<name>.pre-migration-<run-id>`, and it replaces each file in one step, so no file is left half-written. Only the planned lines change.
3. **Verify.** As soon as it has applied a run, the harness checks that the files it planned to change are exactly the files that changed, and that nothing else under your projects folder did, nor, in a run that moves memory notes, anything else in your memory store. A run that keys a tracker checks `operator.toml` and no other file in your config folder. If a file it planned does not read as planned, or one of its copies changed, it puts its own changes back and says what failed. If only a file outside its plan changed, it keeps its own changes, names that file and reports a finding, so you can check the file and roll the run back if you need to. A file of a closed or an archived organization is counted instead, also after a run on that organization, and the message says which entry of the journal names it. `--verify <run-id>` repeats the check later.
4. **Roll back.** `--rollback <run-id>` previews, and with `--apply --plan <digest>` performs, a byte-for-byte restore of every file the run changed. It refuses if one of those files has changed since the run, so it never overwrites later work. Records the run created are set aside as `.<name>.rolled-back-<run-id>`, never deleted, and folders it created stay. It restores every folder the run changed, so rehearse one with the preview alone, never by applying it in a copy of your projects folder.

**One run at a time.** While it applies or rolls back, the harness holds `_config/.migration-harness.lock` in your projects folder, and a second run refuses. The lock does not stop you, an agent or Cowork from editing during a run, so keep other work out of the projects folder while a run applies (see the [concurrency safeguards](../core/disciplines/concurrency-safeguards.md)). An edit to a file the run is about to change stops the run, and verify reports a change to any other file in the folder. An edit in the instant before the harness replaces a file can still be lost. The harness never removes the lock for you: if a run was interrupted, make sure none is in progress, delete the lock, and roll that run back.

**What it keeps.** Its copies stay beside the files they came from: in your projects folder, in your memory store for the notes a run moved and for `MEMORY.md`, or beside `operator.toml` for a run that keyed a tracker. Its journal, `_config/.migration-harness-journal.jsonl` in your projects folder, records every run. Neither enters the platform repository. A rollback also leaves any record it set aside beside the record it came from. [The sweep](#the-sweep) reads each copy as it reads the file beside it, so text you take out of a file is still found in its copy. Delete a run's copies once you no longer need to roll it back.

**What it refuses.** `--set-key` does not change an owner key that already names another organization: `--move-record` moves the work, in two acts and never as a key edit (the lifecycle matrix, CW-7 and CW-8). While such a move is half done, the harness takes no other work but a reopen ([Move work between organizations](#move-work-between-organizations), step 6). When it keys a portfolio, it clears, in the same act, each of that portfolio's projects whose own key names the same organization, and it stops if one names a different organization (the entity schema, § 3.0d). With two or more organizations it also stops when that organization, or the one the projects belong to, is closed or archived, since the act would change that organization's projects. It refuses a change that would leave an employer or client organization with no protection entry. It creates only the two records the add-organization tool names, and refuses an owner key, `sponsor` or `sponsor_external` inside a record it creates: keys arrive as their own changes. It moves an initiative's sponsor only while the initiative is proposed or active. It adds a tracker's missing organization key, and never changes one that is there. It writes a field of an Organization record only while the record's state allows it, judged by the state the plan leaves: a closed organization keeps its relationship, and an archived one changes only its protection entries. While two or more organizations share one session handoff, it refuses to close or archive one, and to create one beside a closed or an archived one ([Close, archive or reopen an organization](#close-archive-or-reopen-an-organization)).

## Runbooks

The first two runbooks use the add-organization tool, `core/deploy/tools/add-organization.py`. The third, the fifth and the sixth use the migration harness itself, and the fourth, changing jobs, uses both. The seventh, exporting an organization, uses the export tool, `core/deploy/tools/export-organization.py`, which changes no record. The eighth, disposing of an organization, uses the disposal tool, `core/deploy/tools/dispose-organization.py`, which moves files to the Trash and changes the text of none. The add-organization tool reads a spec you write, a small JSON file, and does only what the spec says: nothing the spec leaves out is guessed. It creates records and asks the migration harness for every key, so a run previews, applies, verifies and rolls back the way [Changing live data safely](#changing-live-data-safely) describes. Keep each spec outside every repository, and delete it after a verified apply: it holds your organizations' names. The tool refuses a spec inside the platform repository.

To try either of the first two runbooks first, copy `core/deploy/tools/tests/fixtures/portfolio-composer-single-portfolio` to a folder outside the repository and use that copy as `--root`.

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

1. Write a spec that adds the client (for example "Example Client", `relationship: client`) with your Person record in it, and lists your existing organization by id alone (`{"organization_id": "org-a"}`). Give the client its home in the same spec: `"owned_paths": ["projects/example-client"]`, a folder of its own under `projects/`, never a project's folder.
2. Preview once with no `keys`. The preview lists every record that would belong to no organization at two organizations: shared records, and projects whose portfolio carries no key and that carry none of their own. It lists apart any owner key it cannot read after the plan: one that names no organization, carries a comment, holds `neutral` on a record other than a shared page, or differs between two Portfolio records of one portfolio. Repair those keys by hand in your own editor, then preview again: the migration harness refuses to re-key or clear them, and the write guard refuses an agent's edit of them. Files of a closed or an archived organization are counted, not named, and stay as they are, also when the spec lists that organization: the list its export writes names them ([Export an organization](#export-an-organization), step 4).
3. Add a `keys` map that keys each listed shared record, the Portfolio record included, to its organization, or a shared page that belongs to no organization to `neutral`; give each path relative to `--root`. Leave out the projects of any Portfolio record you key in the same map: keying the Portfolio places them, and the run refuses a project key beside it (exit 2). A project belongs to the portfolio its `portfolio_id` names; one that names none belongs to the only active portfolio, when there is exactly one. Key a listed project only when it belongs to no portfolio, or when its `portfolio_id` names a portfolio that has no Portfolio record (correct that `portfolio_id` instead if it is wrong). If any initiative names a sponsor, add `"initiative_sponsor"` with your own name: an initiative belongs to no organization, so it names you as free text. An initiative already completed or cancelled keeps its sponsor: the run lists it, and changing it goes through the operator-gated correction protocol for locked fields (`core/schemas/entity-field-lifecycle-matrix.md`, the `L` cell). An initiative of a closed or an archived organization keeps its sponsor too, an open one included: the run counts those.
4. Preview again, check the list is empty, and apply with `--apply --plan <digest>`. The portfolio composer's stop clears once any shared record carries a key, and the run always keys your own Person record.

   From now on Check 86 asks for your decision on its setting, and its days run from the start date in `deploy.sh`, not from today. If its `shakedown` line already reads `GRADUATION-OVERDUE`, nothing is wrong with your records. Answer on your own install: put `warn` in a file named `organization-crossings.mode` in your [instance folder](workspace-setup.md#25-tier-semantics--quick-reference). The sweep goes on running in the check and the reminder stops. Review what it finds as usual, and change the word to `enforce` when you are ready ([Reviewing what they found](#reviewing-what-they-found)). Do not use `off` for this: it stops the sweep in the check just when it starts to matter. If you maintain the platform, you can also decide for every install: change the committed default, decline the flip, or set a new start date. That change is public, so say nothing in it about your own install.
5. If you leave a record out, the run keys the rest and lists it. Add it to `keys` and run again. Records already keyed are left alone, except that keying a Portfolio record clears the keys its projects carry, in the same act. When you add a Portfolio record, remove its projects from `keys`.
6. Give each organization you already had a home too, if it has none. Run `python3 core/deploy/tools/build-handoff-index.py --root <projects folder> --workspace-root <workspace folder> --check`. It names each active organization that has no home. Add a folder for those and for no other: an organization it does not name has a home already, perhaps through a record it superseded, and a folder you add would move that home away from the handoff in it. No command sets `owned_paths` on an existing record, so add it by hand, as one of the three fields of an Organization record you edit yourself. End your operations sessions first, and do this step and the next in one sitting: once every active organization has a home, sessions stop until the split has run.

   ```yaml
   owned_paths:
     - "projects/org-a"
   ```

   Then run the same command again. It exits 5 when every active organization has a home and the split is due.
7. Split the session handoff, once. Choose the organization whose work `SESSION_STATE.md` holds, and preview: the same command with `--split-to org-a` in place of `--check`. It lists each project the file mentions and the organization that owns it; the projects of a closed or an archived organization it counts instead, with the numbers of the lines that name them. If any owner it lists is not Organization A, the split is refused: move that project's part into its own organization's `_config/HANDOFF.md`, or take it out, and preview again. A project the file does not name is not listed, so read the file yourself too. Then run it with `--apply`. The whole file goes to Organization A's `_config/HANDOFF.md`, a copy is archived beside `SESSION_STATE.md` as `.SESSION_STATE.md.pre-split-<run-id>`, and `SESSION_STATE.md` becomes the index.
8. Check the new handoff against the archive, then delete the archive yourself. It holds your whole old handoff in a folder every organization's sessions read, and no tool removes it.
9. Move each organization's own corrections out of the platform-wide file, once. Do this only after the split: before it, no session reads an organization's corrections file. In `projects/_config/CORRECTIONS.md`, find each entry that holds for every project of one organization but not for another. Take one entry at a time, in an operations session that serves that organization: create the organization's `_config/` folder and `CORRECTIONS.md` first if they do not exist, add the entry word for word to that file, read it back, and only then trim it from the platform-wide file. An entry that holds whatever the organization stays where it is. Until you move an entry, every organization's sessions keep following it. To undo a move, make it in the other direction.
10. Give each tracker in your operator config its organization, the ones you already had included: [Adding the key to an existing tracker](platform-config-reference.md#adding-the-key-to-an-existing-tracker). Until a tracker has one, Check 85 reports it as bound to none, and the filing guard cannot tell whose it is.
11. Have an agent session register the weekly sweep, once: the scheduled task `organization-crossing-sweep`, Mondays at 09:00, following [the sweep's standard](../core/standards/organization-crossing-sweep.md#the-scheduled-run): it starts the one command there, posts the report as printed, and opens none of the files the report counts. Before that, look at `scheduler` under `[adapters]` in your `operator.toml`: if it says `none` or is missing, set it to `agent-runtime` yourself, or the platform lists the sweep as not scheduled. The setting covers every routine an agent session runs, and registers none of them. Before the second organization there is nothing for it to compare. Skip this step if it is registered already.

**Going back to one organization after the split.** A rollback of the run that added the client does not undo the split: `SESSION_STATE.md` is still the index. From the rollback until you finish the step below, `build-handoff-index.py` refuses in every mode (exit 2), writes nothing and says what to do, so no session is given a handoff to read or to write. First keep a copy of `SESSION_STATE.md` and of the client's handoff outside the projects folder. Then roll the run back, and do one of two things. If your remaining organization has a handoff, move its `_config/HANDOFF.md` over `SESSION_STATE.md`, so that it takes the index's place; a copy would leave the old file there, and it would block the next split. If it has no handoff yet, move `SESSION_STATE.md` itself out of the projects folder; its next session writes a new one. Do the same when one organization's record supersedes the other's: the remaining organization is then the one that supersedes, and if its record lists no `owned_paths`, its handoff is the one in the other's home. Your remaining organization's corrections need the same care, because with one organization no session reads its `_config/CORRECTIONS.md`: add each entry word for word to `projects/_config/CORRECTIONS.md`, read it back, then trim it from the organization's file. Keep a copy of the client's corrections outside the projects folder too. No session reads its `organization-facts/` folder either: undo the run that moved the notes ([Move organization facts out of memory](#move-organization-facts-out-of-memory)), or, if that refuses because you have edited them since, copy each of your remaining organization's notes back to your memory store and give it its line in `MEMORY.md` again.

The add-organization tool records `protection` on the Organization. It does not build the protection list a scan reads; that list is [generated from these records](#protection); `add-organization.py --migrate-protection` moves an existing list's entries into these records.

### Move organization facts out of memory
<!-- design-artifact: flow-class=human-process; name=relocate-organization-notes; depicts=docs/organizations.md,core/deploy/tools/migration-harness.py -->

Do this once, after the handoff split ([Take on a client](#take-on-a-client), step 7). Before the split no session reads an organization's facts, so a moved fact would be out of sight. The harness lists every note in your memory store and never judges one: you name each note that moves, and the organization it belongs to.

```mermaid
flowchart TD
  subgraph O["You"]
    A["1. End every session that can write your memory store"]
    C{"2. For each note listed: whose is it?"}
    D["It mixes both kinds: split it into two notes, each with its line in MEMORY.md"]
    K["What you learned by working: leave it unnamed"]
    N["An organization's fact: name it, with its organization"]
    G{"4. Is the preview what you want?"}
    L["6. Repair the links in other notes, then start sessions again"]
    X["7. Delete the copies once you will not undo the run"]
  end
  subgraph H["Migration harness"]
    B["2. List every note; move none"]
    P["3. Preview each move and its MEMORY.md lines"]
    W["5. Move the named notes, then verify both folders"]
    R["Put its own changes back and say what failed"]
  end
  subgraph F["Organization's home"]
    E["organization-facts/ holds the note, byte for byte"]
  end
  A --> B --> C
  C -- "both" --> D --> B
  C -- "yours" --> K
  C -- "an organization's" --> N --> P --> G
  G -- "no" --> C
  G -- "yes: --apply --plan digest" --> W
  W -- "a planned file reads wrong" --> R
  W -- "clean" --> E --> L --> X
```

1. End every session that can write your memory store, and start none until step 6. If the store changes between the preview and the apply, the harness refuses the apply. A change while the apply runs can stop it part-way, and one in the instant before it replaces `MEMORY.md` can be lost.
2. List the notes: `python3 core/deploy/tools/migration-harness.py --root <projects folder> --workspace-root <workspace folder> --memory-root <memory folder>`. It moves none. With zero or one organization, or while an active organization has no home, it says so and offers no move. Read each note and decide whose it is. A note moves whole, so if one mixes what you learned by working with an organization's facts, split it first: put the organization's part in a note of its own, with its own line in `MEMORY.md`, and list again.
3. Preview the moves: add `--relocate-note <note file>=<organization id>` once for each note, for example `--relocate-note org-a-calendar.md=org-a`. The preview shows where each note goes, the numbers of the `MEMORY.md` lines that go with it, the numbers of any other lines that may name it in another form, and the other notes that link to it. The last two stay as they are: read each line it lists, and take out by hand one that states an organization's fact.
4. Check that every note named is an organization's and that each goes to the right one. A note you did not name reads `stays`.
5. Apply: run the same command with `--apply --plan <digest>`, and keep the run id it prints. The harness writes each note into `organization-facts/` in the organization's home, takes its lines out of `MEMORY.md`, and checks both folders. `--root <projects folder> --verify <run-id>` repeats the check, but reports your later edits too, so run it before step 6.
6. Repair the links the preview listed in other notes, then start your sessions again.
7. Delete the copies, `.<name>.pre-migration-<run-id>` in your memory store, once you will not undo the run. Until you do, the memory store still holds those facts. A run you undid leaves its copies there too: delete those as well, with that run's id.

To undo a run, preview `--root <projects folder> --rollback <run-id>`, then add `--apply --plan <digest>`. Each note and `MEMORY.md` go back as they were, and the note in the organization's home is set aside as `.<name>.rolled-back-<run-id>`. It refuses if you have edited a moved note, or `MEMORY.md`, since the run.

### Change jobs
<!-- design-artifact: flow-class=human-process; name=change-jobs; depicts=docs/organizations.md,core/deploy/tools/migration-harness.py -->

Do this when you leave one employer for another. Here Organization A is the job you leave and Organization B the one you start. Both stay active until the old one owns everything it should, because a closed organization takes no moved note, no tracker key and no filing.

```mermaid
flowchart TD
    A[Add the new organization] --> B[Key everything the old one owns]
    B --> C[Give each organization a home, split the handoff]
    C --> D[Move its notes, key its trackers, rebuild the index]
    D --> E[Preview the close]
    E --> F{Effects acceptable?}
    F -- no --> B
    F -- yes --> G[Apply with the digest]
    G --> H[Do what the effect lines asked]
    H --> I{Will it ever reopen?}
    I -- maybe --> J[Leave it closed]
    I -- no --> K[Archive it]
```

1. Add the new organization with the steps of [Take on a client](#take-on-a-client), its `relationship` set to `employer`. Close nothing yet.
2. Key everything the old organization owns: its Portfolio records, any project outside them, and its people, systems and vendors. The preview in step 2 of [Take on a client](#take-on-a-client) lists what has no key. A project with no key is not closed with it. If the old organization has a portfolio, write its `portfolio_id` in each of the old organization's projects that names none, in the project's `PROJECT.md` and in its rollup, before the close: when only one portfolio is left active, a project that names none counts as that portfolio's, even with a key of its own.
3. Give every active organization a home, the old one included, and split the session handoff, if you have not done both already ([Take on a client](#take-on-a-client), steps 6 and 7). Until then the close is refused. This names each active organization that has no home. Once every one has a home, it exits 5 until the split has run, and 0 after it:

   ```bash
   python3 core/deploy/tools/build-handoff-index.py --root <projects folder> --workspace-root <workspace folder> --check
   ```
4. While the old organization is still active, [move its notes out of memory](#move-organization-facts-out-of-memory), give its trackers their [`organization` key](platform-config-reference.md#adding-the-key-to-an-existing-tracker), and [move out any work](#move-work-between-organizations) that belongs to another organization. None of these can be done for it once it is closed.
5. Rebuild the document index in full, if you keep one, as after any change of an owner key:

   ```bash
   python3 core/deploy/tools/build-doc-index.py --rebuild --db <index file> --root <projects folder>
   ```
6. List the scheduled tasks that name one of the old organization's projects, and turn them off. One left on stops by itself after the close: it gives no output and says why in its run summary. Then preview the close, with the day the job ended as the end date:

   ```bash
   python3 core/deploy/tools/migration-harness.py --root <projects folder> --workspace-root <workspace folder> --close-organization org-a --end-date 2026-01-31
   ```

   Read each `effect` line. If one names a project that belongs to no organization and is the old job's, go back to step 2. Then run the same command with `--apply --plan <digest>`, and keep the run id it prints.
7. Do what the effect lines asked for. The handoff index is out of date after every close, so refresh it:

   ```bash
   python3 core/deploy/tools/build-handoff-index.py --root <projects folder> --workspace-root <workspace folder> --apply
   ```
8. Check which organization a run serves now. The first command exits 31, because the old organization is closed; the second exits 0:

   ```bash
   python3 core/deploy/tools/resolve-run-organization.py --root <projects folder> --org org-a
   python3 core/deploy/tools/resolve-run-organization.py --root <projects folder> --org org-b
   ```
9. Archive the old organization once nothing about it will reopen. Settle its `export_rule` first ([Export an organization](#export-an-organization), step 1). An archive is undone only by rolling that run back. Preview, apply with the digest, then refresh the handoff index as in step 7:

   ```bash
   python3 core/deploy/tools/migration-harness.py --root <projects folder> --workspace-root <workspace folder> --archive-organization org-a
   ```

*If the old job is your only organization,* add the new one first and follow the steps. If it is closed already, first move `SESSION_STATE.md` out of the projects folder. It holds the old organization's work, and the new one is not added while the two would share it.

### Close, archive or reopen an organization
<!-- design-artifact: flow-class=state-lifecycle; name=organization-lifecycle; depicts=core/standards/entity-lifecycle-protocol-shared-portfolio.md,core/deploy/tools/migration-harness.py -->

Close an organization when its work has ended, archive it when that work will not come back, and reopen a closed one when it does. The [lifecycle protocol](../core/standards/entity-lifecycle-protocol-shared-portfolio.md) states the transitions (§ 3.9). There are no others: an active organization is closed before it is archived, and an archived one cannot reopen. Before you close, [move out](#move-work-between-organizations) any work that belongs to another organization, because a move needs both organizations active. Also list the scheduled tasks that name one of its projects and turn them off; one left on stops by itself and gives no output. Before you archive, settle the `export_rule` ([Export an organization](#export-an-organization), step 1), because an archived record no longer takes it.

```mermaid
stateDiagram-v2
    [*] --> active: add-organization tool
    active --> closed: close, with an end date
    closed --> active: reopen
    closed --> archived: archive
    archived --> [*]
```

Each act is one run of the migration harness on one Organization record. Preview the one you need:

```bash
python3 core/deploy/tools/migration-harness.py --root <projects folder> --workspace-root <workspace folder> --close-organization org-a --end-date 2026-01-31
python3 core/deploy/tools/migration-harness.py --root <projects folder> --workspace-root <workspace folder> --archive-organization org-a
python3 core/deploy/tools/migration-harness.py --root <projects folder> --workspace-root <workspace folder> --reopen-organization org-a
```

The preview shows the change, then an `effect` line for each thing that follows from it, then the digest. Read each `effect` line. If one names a project that belongs to no organization and is this one's, key the project before you apply, and preview again. Then run the same command with `--apply --plan <digest>`, keep the run id it prints, and do what the other effect lines asked for.

- **The end date.** A close needs one, and it cannot be before the record's start date. A date after today is accepted, and the organization is still closed when you apply, not on that date. To correct the date, run the close again with the right one, before you archive.
- **A reopen** clears the end date. Turn the scheduled tasks you turned off for the close on again.

**The handoff comes first.** Before the split, `SESSION_STATE.md` is one file for every organization, so sessions would go on reading a closed organization's lines in it. With two or more organizations the harness therefore refuses to close or archive one while that file is still the shared handoff, and refuses to add one beside a closed or an archived one. It never refuses a reopen for this. The way forward:

1. Run `build-handoff-index.py --check`, as in step 3 of [Change jobs](#change-jobs). It names each active organization that has no home. Give each an `owned_paths` entry by hand ([Take on a client](#take-on-a-client), step 6).
2. Preview the split, naming the active organization whose work the file holds:

   ```bash
   python3 core/deploy/tools/build-handoff-index.py --root <projects folder> --workspace-root <workspace folder> --split-to org-a
   ```
3. If that is refused because the file names another organization's projects, move each such part into its own organization's `_config/HANDOFF.md`, or out of the projects folder, and preview again.
4. If it is refused because that organization already has a handoff, merge the file into it by hand and move `SESSION_STATE.md` out of the projects folder. The same command with `--apply` in place of `--split-to org-a` then writes the index.
5. Apply the split by adding `--apply` to the command in step 2, then preview the close again.
6. If no organization is active, or the file holds only a closed one's work, move the file out of the projects folder instead. The next session writes a new one.

**What changes for each reader.** With two or more organizations, a closed organization and an archived one read the same:

| Reader | Closed or archived | After a reopen |
|---|---|---|
| A session that names it | Is given none of its files, its projects' files included, and says why | Served |
| A skill run that names it or one of its projects, on demand or on a schedule | Stops, with the reason: the per-run resolver exits 31 | Served |
| The file router, or any other run that looks at several projects | Its projects are left out and counted. An item without a clear match waits in the inbox ([Unassigned](#unassigned)) | Looked at again |
| A scheduled task that runs once for each organization | No run for it | One run again |
| The portfolio composer and the organization-level roll-up | Its portfolios and projects are in no output | Composed again |
| The session handoff | No session is given it | Given to its sessions |
| The document index | A query, which always needs `--root`, leaves its files out and counts them; a dump is refused; a query with `--organization` naming it is refused | Read again, with no rebuild |
| The two tools that label files for the index | None of its files is listed or written; they are counted | Labelled again |
| A write to its records or into its folders | Refused by the [write guard](#the-write-guard) | Judged as before |
| A filing to one of its trackers | Refused by the filing guard, whatever the text says (`BLOCK-SCOPE-SEG-008`) | Judged as before |
| Protection: the needle list, Check 84 and the sweep | Still read it, so its names stay out of what you publish | The same |
| The [export tool](#export-an-organization) | Still reads it, and writes its bundle | The same |

With one organization the state is recorded and nothing else changes: every reader goes on as before, except that a document-index query with `--organization` naming that organization is refused (the same query without the name answers as before), and no write or filing is refused because of it. The state takes effect when you add a second organization.

**What stays.** The record, its protection, every owner key that names it, its portfolios, its projects and its files all stay as they are and where they are. No key changes and nothing is deleted: taking an archived organization's files out of the workspace is an act of its own ([Dispose of an organization](#dispose-of-an-organization)). The preview names each active portfolio that stays keyed to it. What the record itself still takes depends on its state: a closed one takes any change but one to its relationship, and an archived one takes changes to its protection entries alone (`core/schemas/entity-field-lifecycle-matrix.md`, § 6.20).

**To undo.** Reopen a closed organization, or roll its run back as [Changing live data safely](#changing-live-data-safely) describes. An archive is undone only by rolling its run back. Then refresh the handoff index, as in step 7 of [Change jobs](#change-jobs).

### Move work between organizations
<!-- design-artifact: flow-class=state-lifecycle; name=move-work; depicts=docs/organizations.md,core/deploy/tools/migration-harness.py -->

Do this when work passes from one of your organizations to another. Here it goes from Organization A to Organization B. Five kinds of record move, each with what belongs to it:

| You name | What goes with it |
|---|---|
| A project's `PROJECT.md` | Every file in its folder, its rollup included |
| A Portfolio record | Each project that names the portfolio, its Program records and, while it is active, the files its `_config/<portfolio_id>/` folder places |
| A System record, a Vendor record or a shared page | Nothing: it moves alone |

A Person does not move. Write that human's own record for Organization B instead.

**Ownership moves, and files do not.** The harness changes the fields that say whose the work is. Every file stays in the folder it is in, and what lies in Organization A's home stays Organization A's.

A move is two acts, each a run of its own, and one `--apply` does both. The first clears the fields that place the record, so no organization owns it. The second sets Organization B's.

```mermaid
stateDiagram-v2
    Old: Owned by the old organization
    Half: Half done, owned by none
    New: Owned by the new organization
    [*] --> Old
    Old --> Half: first act clears what places it
    Half --> New: second act, run at once
    Half --> New: finish, after a stop
    Half --> Old: put back, after a stop
    New --> Old: move it back
```

1. Get ready. Both organizations are active. For a project, Organization B has an active portfolio that carries its key. If the project names no portfolio, first write the `portfolio_id` of the one it is in now, in its `PROJECT.md` and in its rollup, before you create Organization B's. Until the move is done, leave the record, its folder and every portfolio's state alone, and let no other session write under the projects folder: a file that changes there while the first act runs leaves the move half done. If that file is the record itself, the harness can't put it back, and the record is left without an owner. The harness says so, and step 6 places it.
2. Preview the move. Name the new organization, then the record by its path under your projects folder. For a project, name the portfolio it joins too; the other kinds take no `--portfolio`:

   ```bash
   python3 core/deploy/tools/migration-harness.py --root <projects folder> --workspace-root <workspace folder> --move-record org-b proj-a/PROJECT.md --portfolio port-b
   ```
3. Read it. The `clear` lines are the first act. Each `effect (second-act)` line is a field the second act will set. The other effects say what follows:

   - `member` and `folder` say what goes along. A project inside the folder that has a `PROJECT.md` of its own does not.
   - `portfolio`, `rollup` and `index` name what to refresh after the move (steps 7 and 8).
   - `old-home` names a file in Organization A's home that mentions the work, such as its handoff. The file stays there (step 9).
   - `reference` names a field that will point from one organization into the other. The harness changes none of them: you repair each in the record that holds it (step 9). References in files of a closed or an archived organization are counted, not named: nothing there can be repaired while it is closed, so they stay as they are.
4. If it stops because the work lies in the old organization's home, remember that files do not move with a key: it lists those still there, and counts those of a closed or an archived organization. Move the folder or the file yourself, to a place under the projects folder that no organization owns, then preview again. Any other stop names the file and what to do first, such as clearing the owner key of a file in the folder.
5. Apply, with the digest. It prints two run ids: check the second with `--verify <run-id>`. The first run's check then exits 1 with `V1:` lines, such as `the reader still finds portfolio_id, planned cleared` for a project. They are the second run's changes, and that is as it should be.
6. **If it says the move is half done,** finish it or put it back with the command it prints, which is step 2's with other options. Until you do, the harness takes no other work but a reopen, and every organization's export waits. If the record is not at its path, or another record has taken its place, put it back there first. If the old organization has been archived, neither is open: write the lines it prints into the files it names, in your own editor. For a project that is `portfolio_id`, with the new portfolio's id, in `PROJECT.md` and in each rollup; for any other record, `owner_org_id`, with the new organization's id. The record's line ends the half-done state. No tool checks this edit, so run the sweep after it.

   If it says that a run of the move was interrupted, the move is not half done yet, and the record can read as nobody's or as Organization B's before it is. Follow **One run at a time** under [Changing live data safely](#changing-live-data-safely): once no run is in progress, delete the lock if it is there and roll that run back. Then give the same command again.
7. Refresh the outputs. Have ppm-agent re-emit the project's rollup, compose both portfolios again, and look for the project in the two files: it is in `_config/port-b/PORTFOLIO.md`, and no longer in `_config/port-a/PORTFOLIO.md`. To see what each now holds without writing a file:

   ```bash
   python3 core/deploy/tools/compose-portfolio.py --root <projects folder> --portfolio port-a
   python3 core/deploy/tools/compose-portfolio.py --root <projects folder> --portfolio port-b
   ```
8. Rebuild the document index in full, if you keep one. It stores each file's owner, so until then it gives these files to Organization A:

   ```bash
   python3 core/deploy/tools/build-doc-index.py --rebuild --db <index file> --root <projects folder>
   ```
9. Finish by hand. Go through the `old-home` and `reference` lines. If a tracker in your operator config served only this work, change its `organization` line. Run [the sweep](#the-sweep), because Organization A's protection entries may name the work that moved. Delete the runs' copies once you are sure. To go back, move it back the same way. Until you delete the copies you can also roll the runs back, the last one first: while a later run on that record stands, the harness refuses an earlier one and names the run to start with.

### Export an organization
<!-- design-artifact: flow-class=human-process; name=export-organization; depicts=docs/organizations.md,core/deploy/tools/export-organization.py -->

Do this to give an organization a copy of its records, or to keep one yourself. The export tool finds what belongs to one organization, whether it is active, closed or archived, and copies it into a bundle: a folder with the files, a manifest and a checksum for each file. It changes nothing where your records lie. A preview and a check run anywhere, and print counts and never a name. Writing a list or a bundle is yours: the tool refuses both in an agent's session and outside a terminal, and the [write guard](#the-write-guard) refuses an agent's command for either.

```mermaid
flowchart TD
  A[Operator: settle the rule, run the sweep, act on crossings] --> B[Operator: preview]
  B --> R{What does the rule say?}
  R -->|not allowed| Z[Stop: no bundle]
  R -->|approval needed| H[Operator: get the approval]
  R -->|allowed, or none set| C{Does anything wait?}
  H --> C
  C -->|yes| D[Operator: write and read the list]
  D --> E{Should a file be this organization's?}
  E -->|yes| F[Operator: key or move it]
  F --> B
  E -->|no| G[Operator: accept the digest]
  C -->|no| I[Tool: copy, checksum, check, rename]
  G --> I
  I --> J{Clean?}
  J -->|no| Y[Stop: nothing kept]
  J -->|yes| K[Operator: send the bundle, and the seal by another route]
  K --> L[Recipient: check with shasum and the seal]
```

1. **Settle the rule first.** `export_rule`, a field of `policy` in the Organization record, says whether the organization's records may leave. The records that this one replaced count too, and the tool goes by one rule for all of them. A `not-allowed` in any of them is that rule, whatever this record says. Otherwise it is this record's own. When this record holds none, it is the strictest of the records it replaced: anything else than the three values first, then `approval-needed`, then `allowed`. The preview says so when the rule stands in a record that this one replaced. What each rule does:

   | `export_rule` | What the tool does |
   |---|---|
   | absent from all of them | Exports: with no rule, an export is allowed. The preview and the manifest say `none-set` |
   | `allowed` | Exports |
   | `approval-needed` | Stops until you add `--approval "<who, and when>"`, and keeps that text in the manifest |
   | `not-allowed` | Stops. `--approval` does not change it |
   | anything else | Stops, as for `approval-needed`. The preview and the manifest say `unrecognized`, and never the value itself |

   No command sets the rule on a record that exists. Write it by hand, in your own editor:

   ```yaml
   policy:
     export_rule: approval-needed
   ```

   Do this before you archive the organization, because an archived record takes changes to its protection entries alone. After you archive, `not-allowed` is final, and it stays so for a record that replaces this one.
2. **Look for another organization's content.** The tool goes by who owns a file and cannot tell what is written in it. Run [the sweep](#the-sweep) and act on each `crossing` in this organization's files. Then open the files it counts as `not-text`: it does not read inside an image, a PDF or an Office file.
3. **Preview.** The config folder is the one with your `operator.toml`, and the memory folder the one with your agent's `MEMORY.md`:

   ```bash
   python3 core/deploy/tools/export-organization.py --org org-a --root <projects folder> --workspace-root <workspace folder> --config-root <config folder> --memory-root <memory folder>
   ```

   | Line | What it counts |
   |---|---|
   | `TAKE` | The files the bundle takes, by kind |
   | `PART` | This organization's entries in two files that several organizations share: the people roster, and the trackers in `operator.toml` |
   | `LEFT` | Its own entries that stay behind, by reason |
   | `NOT` | What is not this organization's, or what nothing shows to be |
   | `COPY` | Copies and run records that the platform's tools left. They stay behind too |
   | `OPEN` | What waits for you |

   The exit code is 1 while something waits or the rule stops the export. With two or more organizations 0 is rare (`unclassified`, below).

   For files, the tool looks in your projects folder and in the folders this organization's records list in `owned_paths`, and nowhere else in your workspace. If the organization has work in another folder, add that folder to `owned_paths` in its record by hand, below the entries that are there, and preview again.

   Four things stop the preview, the list and the bundle before anything is listed, for every organization: a harness run in progress, a harness run that was interrupted, a [move that is half done](#move-work-between-organizations), and, with two or more organizations, an owned path of any of them that reaches the folder all of them share, by itself or through a link in that folder (`owned-path-shared`). An interrupted run has to be rolled back first: until then a record may name no owner, or already the new one. **One run at a time**, under [Changing live data safely](#changing-live-data-safely), says how. The shared folder is `_config/` in your projects folder. An owned path may not be that folder, lie in it, or hold it, as the projects folder does. The same goes for what a link directly in `_config/` leads to. At your own terminal, the command of step 4 names the record and the path, and the link when it is a link's doing. Without a link, take that path out of the record's `owned_paths` by hand and list the organization's own folders in its place. With a link, the path is right and stays: remove the link, or, when `_config/` needs what it leads to, put the file itself in the link's place. Then preview again.
4. **Write the list, and read it.** It names every file the bundle takes and every one that waits. Another organization's files have a number there and no name. The same goes for one that waits in a project of another organization that is closed or archived, or in its folder outside any project: `detail` says whose it is, as in `owner=org-b`, and that organization's own list names it. A row with `owner=` can still be one that your organization claims, when its record lists that project's whole folder or the file carries its key: read it on the other organization's list before you take it as not yours. A folder inside such a project that another organization's record lists has no owner anybody can tell, so every list names what is in it. Choose a new file outside the workspace and outside every repository. The tool never writes over one:

   ```bash
   python3 core/deploy/tools/export-organization.py --org org-a --root <projects folder> --workspace-root <workspace folder> --config-root <config folder> --memory-root <memory folder> --list-to <list file>
   ```

   What waits is in no organization's bundle until you settle it. The `detail` column gives both sides of a disagreement:

   | Reason | What it means | What you do |
   |---|---|---|
   | `unclassified` | Nothing says whose it is | Move it into its project's folder or its organization's home. With two or more organizations five files of the workspace's own are always here, when you have them: `CLAUDE.md` at the top of the projects folder; `SESSION_STATE.md`, `CORRECTIONS.md` and `SWAP_HANDOFF.md` in `_config/`; and `_pmo/README.md`. They stay behind. Accepting them is right once the [session handoff is split](#take-on-a-client) |
   | `unassigned` | A shared record or a roster entry with no owner, or a project with no portfolio and no key | [Key the record](#changing-live-data-safely). Write the project's `portfolio_id`, as the next table says. For a roster entry, key that human's Person record or correct its hint |
   | `unplaceable` | Two things disagree on the owner: the file's own key and the folder it lies in, an owned folder and the project in it, or two records that own the same folder. Or a key names no organization | Correct the key, or move the file. When two records own the folder, `detail` says `owned-by=` with both ids: take the folder out of one record's `owned_paths` by hand |
   | `project-owner-unclear` | The project's own record does not settle whose it is: it names neither a portfolio nor an organization, and only your one active portfolio places it, or its key does not agree with its place | Use the next table |
   | `tracker-unbound` | A tracker in your `operator.toml` has no organization | [Add the key](platform-config-reference.md#adding-the-key-to-an-existing-tracker) |
   | `folder-unreadable`, `file-unreadable` | Your account cannot read it, or the tool cannot use what is there. A path that begins with `state:` is the platform's own: its working-state folder (`state:.`), a scheduled task's folder in it, the sweep's folder, or the sweep's key file, without which nobody can tell for whom you accepted a finding. A file in another organization's folder is not listed here: the preview counts it as `another-organization-unread`, since only its own key could say that it is this organization's. A folder there waits, because it can hide a project of this organization's. It has no path, and `detail` says whose it is, as in `owner=org-b` | Make it readable. When `detail` says `owner=`, write that organization's own list the same way: it names the folder. When `detail` holds a word, the second table below says what to do |
   | `roster-unreadable`, `config-unreadable` | The people roster or `operator.toml` cannot be read, so its entries for this organization are not known. In the roster, one line is enough, and `detail` names it. **What a roster line may look like**, below, says how the tool reads it. In `operator.toml`, a line that begins a `[trackers` heading and is not a whole one is enough, and `detail` names it too. The tool opens neither file when it is no plain file. A disposal gives `roster-unreadable` also for a Person record, an Organization record or an exemption file that the protection generator cannot use. An export does not read the exemption file | Repair the file. When `detail` is `link-to-nothing`, use the second table below |
   | `owned-path-absent` | A folder the record lists in `owned_paths` is not there | Put it back, or accept that it is gone |
   | `owned-path-outside-workspace`, `owned-path-not-entered` | A folder the record lists lies outside your workspace, is a link, or holds or lies in a place of the platform's own, such as its repository | Hand that folder over in another way |
   | `config-root-not-given`, `memory-root-not-given` | You left that option out, or the memory folder has no `MEMORY.md`, so nothing was looked at there | Give the folder. When `detail` is `link-to-nothing`, use the second table below |
   | `changed-while-listing` | It changed or went away while the list was made. Another organization's has no path, and `detail` says whose it is | End the session that writes there, and preview again |
   | `ownership-not-checked` | You have one organization, so there is nobody to compare with | Read **With one organization**, below |
   | `disposal-unfinished` | A run that removed an organization's files stopped before its end, and those files lie in `_config/.disposal/` | [Put them back](#dispose-of-an-organization) first. This one cannot be accepted |

   A project whose record does not settle its owner waits as a whole, in every organization's export. Say whose it is in its `PROJECT.md`, and give its rollup the same `portfolio_id`, if it has one. An agent may not make this edit; it is yours:

   | The project | What you do |
   |---|---|
   | belongs to the organization its portfolio places it with | Write that `portfolio_id`, if it names none. If it carries another organization's key, take that line out by hand: the harness refuses to clear it |
   | belongs to another organization, and names a portfolio of the wrong one | [Move it](#move-work-between-organizations) with `--move-record`, while both organizations are active and its own has an active portfolio. Otherwise change its `portfolio_id` by hand to a portfolio of its own organization, which may be archived |
   | belongs to another organization, and names no portfolio | Write the `portfolio_id` of that organization's portfolio. The harness then takes out a key that only repeats it, with `--clear-key` |
   | belongs to an organization that has no Portfolio record | Save a Portfolio record for that organization with no owner key, write its `portfolio_id` in the project, then key the Portfolio record with `--set-key`. The harness clears the project's own key in the same run. When that organization is closed or archived it stops instead: take the project's own key out by hand first |
   | has a block that is missing or damaged, or a key that names no organization | Restore the block, or take the key out by hand, then go on as above |

   A new Portfolio record saved as `active` ends the default for every project: with two active portfolios, each project that names none shows as `unassigned` or goes by its own key.

   What a word in `detail` asks of you, for a place outside the projects folder:

   | `detail` | What it means | What you do |
   |---|---|---|
   | `link-to-nothing` | The place is a link, or lies behind one, and what the link leads to is not there. A disk that is not connected, for one | Bring back what the link leads to, or put the thing itself in the place of the link. For the sweep's key file you can also accept the row, as for `missing` |
   | `is-a-link` | A scheduled task's folder is a link. The tool follows no link there, so it looked at nothing behind this one | Put the folder itself in the place of the link |
   | `not-named` | The platform names no folder for the sweep. Your account cannot enter that folder or one above it, or a link there leads in a circle. Or `PMO_PLATFORM_CONFIG_ROOT` is set and `XDG_STATE_HOME` is not. Or the folder would lie inside a repository, as when your home folder is one. Or `operator.toml`, which can say where the folder is, is a pipe or a device | Let your account enter the folders, correct the link, or put the plain file back. In the other two cases, set `XDG_STATE_HOME` for good to a folder outside every repository, **and move the platform's folder there along if there is one**: `pmo-platform/`, from `~/.local/state/`, or from where the setting pointed before. It holds the sweep's folder, `pmo-platform/organization-sweep/`, and it can hold your usage records. Left behind, the findings you accepted are passed over, and no row says so. Other programs can read this setting too |
   | `missing`, `not-32-bytes` | You accepted findings, and the sweep's key file is gone. Or the key file has another length, and is no key | Put the key file back from a backup, or accept the row (step 5): the sweep's own files are in no bundle |

   **What a roster line may look like.** Under the one `people:` list, each entry opens with `- person_id:` and one plain word. Its fields stand below that, each once and with a plain key. `owner_org_hint` is one of them, as `<id>` or as `{ value: <id> }` with other values after the first, and this word stands nowhere else in the file but in a comment. What a line opens with a quote, a brace or a bracket, it closes. Below a key at the margin that has a value on its own line, no indented line has a key, and no list item stands at the margin. A line that YAML allows can still make the roster wait: write it more plainly.

   Then preview again, and write a new list.
5. **Write the bundle.** Choose a new folder, outside the workspace and every repository, in a place that no cloud service copies:

   ```bash
   python3 core/deploy/tools/export-organization.py --org org-a --root <projects folder> --workspace-root <workspace folder> --config-root <config folder> --memory-root <memory folder> --bundle <new folder> --accept <digest>
   ```

   The digest is the last line of the list. It says that you have read the list and that what still waits stays behind. If the list has changed since, the tool refuses the digest: write the list again and read what is new. When nothing waits, leave `--accept` out. Add `--approval` when the rule asks for it. The run lists the files once more and then copies them. A file that appears after that is not in the bundle, and what changes during the run can be in it as it was when the run began. So end the sessions that write there first. The run stops, and keeps nothing, when a listed file is gone before it is copied, changes twice while it is copied or has another owner by then, and when the rule has changed. The run prints a seal. It also writes the list of this bundle beside the folder, as `<new folder>.list.tsv`.
6. **Check it.** Write the seal down, apart from the bundle, and run the check with it:

   ```bash
   python3 core/deploy/tools/export-organization.py --verify <new folder> --seal <seal>
   ```

   It finds a changed, a missing and an added file. The seal is what finds a bundle whose checksums were made again to fit. It does not find an added empty folder, a changed mode or time, or an added file with a name that the system gives its own files: `.DS_Store`, or one that begins with `._`. It counts those files in `system-files`. When that count is above 0, look at each of them before you rely on the bundle.
7. **Hand it over.** A name test does not find a secret inside an ordinary file. Look through each owned repository for local configuration before you hand over. Then pack and encrypt the folder with a tool of your choice, send it, and send the seal by another route. Never send the list: it names files that are not this organization's. `README.txt` in the bundle tells the recipient how to check it with ordinary tools.
8. **Clean up.** Delete the lists, and the bundle once it has arrived. If a run was killed, delete the unfinished folder it left beside the target too, `.<new folder>.partial-` and six characters: it is no bundle, and no tool removes it.

**What the bundle holds, and what it does not.**

| In the bundle | Not in the bundle |
|---|---|
| The Organization record, with each record it replaced and its `policy` | Its protection entries, unless you add `--with-protection`. The manifest marks a record they were taken out of |
| Its Portfolio, Person, System and Vendor records, and its shared pages | The composed `PORTFOLIO.md` of its portfolios, and the document index and the protection list, which the platform builds again |
| Its projects, archived ones included | Git history. A `.git` folder can hold what was taken out of the files. To hand it over as well, write it to a file with `git bundle create` |
| Its home: the handoff, the corrections and the facts in it | Notes about it that are still in your memory store. [Move them](#move-organization-facts-out-of-memory) first |
| Every folder in its `owned_paths`, files that git ignores included | Links, special files, and files whose name looks like a secret, such as `.env` or `*.key` |
| Its people in the roster, and five fields of each of its trackers: id, platform, identifier, scope and organization | What is in the tracker, or in any other outside system |
| | Copies that earlier runs left, and the state its scheduled tasks keep. If you moved the platform's working-state folder with a setting, look there yourself |
| | A file whose owner nothing settles |
| | What lies in your workspace, but outside the projects folder and the folders in its `owned_paths`. Nothing looks there (step 3) |

The manifest gives each entry that stayed behind a number and a reason. It names those that are this organization's own. For the others it gives no name, size or date, but the recipient does see how many there are for each reason, and so that you have another organization. If they ask about a number, look it up in the list beside the bundle. File permissions, extended attributes and owners are not kept, and a name that some disks cannot hold is changed: the manifest gives the original.

**With one organization** the platform compares nothing, so the list holds your whole projects folder, private work included, and always waits (`ownership-not-checked`). Read all of it. If one file on it is not that organization's, [take on a second organization](#take-on-a-client) first, key that work to it, and preview again.

**An export is a copy.** Every record and file stays where it was, and the organization's state does not change. The export removes nothing.

### Dispose of an organization
<!-- design-artifact: flow-class=human-process; name=dispose-organization; depicts=docs/organizations.md,core/deploy/tools/dispose-organization.py -->

Do this to take an archived organization's files out of your workspace, once you have decided that you no longer have to keep them. The disposal tool finds them the way the export tool does, gathers them in one folder, and moves that folder to your Mac's Trash. It never deletes a file: emptying the Trash is your own act. The Organization record stays, and so does everything that is not this organization's. A disposal needs macOS.

A preview runs anywhere, and prints counts and never a name. The rest is yours. The tool refuses to write the list, to dispose and to put files back in an agent's session and outside a terminal, and the [write guard](#the-write-guard) refuses an agent's command for any of the three. A disposal also needs the digest of the list you read and the organization's id, typed at its prompt. No option turns this off. The sign-off stops a mistake, and it stops an agent that follows its instructions; it can't stop a program on your account that sets out to imitate you.

```mermaid
flowchart TD
  A[Operator: move out what is not its own, archive, export, sweep] --> B[Agent or operator: preview, counts only]
  B --> C{Does anything stop it?}
  C -->|yes| D[Operator: settle it]
  D --> B
  C -->|no| E[Operator: write the list and read it]
  E --> F{Is every file right to remove?}
  F -->|no| G[Operator: stop and settle it by hand]
  G --> B
  F -->|yes| H[Operator: dispose, with the list's digest]
  H --> I{Digest fits, and the id typed?}
  I -->|no| X[Tool: refuse, nothing moved]
  I -->|yes| J[Tool: test the Trash, then gather each file after a check]
  J --> K{Did every file pass?}
  K -->|no| L[Tool: put every file back and stop]
  K -->|yes| M[Tool: move the one folder to the Trash and confirm it]
  M --> N[Operator: rebuild the index, preview again, run the sweep]
  N --> O{Sure?}
  O -->|no| P[Operator: take the folder out of the Trash, put back]
  O -->|yes| Q[Operator: edit shared lines, check protection]
  Q --> R[Operator: delete the folder from the Trash. Irreversible]
```

1. **Decide that it is time.** Disposal is yours to decide. The record's `retention_days` is a reminder, not a judgment.
2. **Move out what belongs to another organization, finish every open move, then archive.** In that order: a move needs both organizations active, and an archived one cannot reopen. See [Move work between organizations](#move-work-between-organizations) and [Close, archive or reopen an organization](#close-archive-or-reopen-an-organization).
3. **[Export it](#export-an-organization), check the bundle, and store it elsewhere.** Recommended, not required. After step 9 it may be your only copy.
4. **Run [the sweep](#the-sweep)** and settle what it finds.
5. **Preview.** An agent may do this for you. Settle what stops it.

   ```bash
   python3 core/deploy/tools/dispose-organization.py --org org-a --root <projects folder> --workspace-root <workspace folder> --config-root <config folder> --memory-root <memory folder>
   ```

   Each `STOP` line gives a reason and what to do about it. Most reasons are the export's ([Export an organization](#export-an-organization), step 4). Four are the disposal's own: `portfolio-default`, when projects that name no portfolio would pass to another organization; `protection-would-drop`, when names of people, on the people roster or on a Person record, would leave this organization's protection ([add each to its record](#adding-an-entry)); and `no-trash` and `other-volume`, which the table under **If it stopped** explains. A name that still [waits for your answer](#people-on-the-roster) counts for `protection-would-drop` until you settle it. `roster-unreadable` covers more here than in the export: also a Person record, an Organization record or an exemption file that the protection generator cannot use, a Person page of another organization included. Run the generator's preview: it gives the class of the failure and, where it can, the record and the field. **Person records that stop a run** says how to find a page that the preview does not name. The rows on the sweep's key file (`state:organization-sweep/.key`) do not stop a disposal, because a disposal leaves the findings you accepted where they are, with the key or without it.
6. **Write the list and read all of it:** what moves, what stays and why, what you edit. First close agent sessions and pause scheduled tasks. Until step 7 is done, start none of them again, and do not open these folders in the Finder: each of these can write files there, and then the list goes stale. If something should not go, settle that by hand and write the list again. The list is a new file outside the workspace and outside every repository:

   ```bash
   python3 core/deploy/tools/dispose-organization.py --org org-a --root <projects folder> --workspace-root <workspace folder> --config-root <config folder> --memory-root <memory folder> --list-to <list file>
   ```

   | Outcome | What it covers |
   |---|---|
   | `moves` | Every file that is this organization's, with its links and the copies the platform's tools left. A repository's `.git` goes too, unless something that stays needs it: a file of its work tree, a work tree linked to it, wherever that lies, or another repository that keeps its history in it, borrows its objects, or left out a part of the history when it was cloned from it. The row says what kind of need it is; the next table says how to settle each |
   | `stays` | The Organization record. Your own Person record. Each record that says whose a staying file is. A file your account cannot read. A link with its name among the folders the scheduled tasks keep: the row says `is-a-link`, and what it leads to is yours to deal with. What a link anywhere in `_config/` leads to, and everything below a folder it leads to: the row says `linked-from-config`. `find <projects folder>/_config -type l` names the links. Remove the link, and the file moves with the next list. An export takes such a file all the same, because it lies in a folder of the organization's own. What nothing shows to be this organization's for certain: your sign-off accepts that it stays. The files in other organizations' folders that your account cannot read are one row, `another-organization-unread`, with their number and no path: one of them could carry this organization's key. That organization's own export list names them |
   | `yours` | This organization's lines in files that several organizations share: the people roster and `operator.toml`. No tool edits them. Also each of its files that lies in the platform repository, such as the state its scheduled tasks keep when that is there: the tool takes nothing out of it |

   A `.git` that stays says `git-kept` and one of these words. The list never names an entry of another organization, so for some of them you look for it yourself:

   | Kept for | What needs the `.git` | How you settle it |
   |---|---|---|
   | `work-tree` | A file in the repository's own folder stays | Settle that file. If it is right that it stays, so is the `.git` |
   | `linked-work-tree` | A folder made with `git worktree add`. `git worktree list` names it | Done with it: `git worktree remove`. Its folder was deleted and made again for something else: `git worktree prune`. The new folder is a repository of its own: neither command helps, so take that folder's entry out of `.git/worktrees` by hand |
   | `work-tree-elsewhere` | Its settings, or a submodule's in it, name a work tree in another folder (`core.worktree`) | If that folder no longer uses it, take the setting out |
   | `shared-history` | Another repository keeps its history in this one, borrows its objects, or left out a part when it was cloned from it | Make that one whole. When it borrows, `git clone --dissociate` makes a new one that borrows nothing: use that in its place. When it left out a part, run `git fetch --refetch --no-filter origin` in it, and take `promisor` and `partialclonefilter`, or in an old one `partialClone`, out of its settings. When it was cloned with `--depth`, run `git fetch --unshallow` |
   | `unreadable-git` | A `.git` that cannot be read, its `worktrees` included, or whose settings the tool cannot follow as plain text: an include, a path in quotes, a value over two lines. Also a clone that left out a part of the history, when the address it came from is no whole path, or gets another name by `insteadOf`, or is noted nowhere, as after `git fetch --depth` with an address. Also a linked work tree under `git worktree lock` whose folder is not there now, as on a disk that is not connected. It can be this one, or anybody's in your folders: one of them keeps every `.git` of the organization | Look at the `config` file and the permissions of each `.git` in your projects folder and in the organization's own folders. Make it readable, or write the setting out in one plain line. Make such a clone whole, as in the row above; where no address is noted, `git fetch --unshallow <address>`. Connect the disk of a locked work tree, or, when it will not come back, `git worktree unlock` and `git worktree prune` |

   The tool cannot know every way in which one repository leans on another. One that lies outside the folders it lists **is not seen**, and loses its history. Before you sign off, ask of each repository that moves, also of a bare one (`name.git`): did anybody clone from it with `--shared`, `--reference`, `--filter` or `--depth`, fetch from it with `git fetch --depth`, or point another folder at it? Do your git settings give an address another name (`insteadOf`)? Make that one whole first.
7. **Dispose** with the last line of the list. First look in the Finder's settings whether it removes items from the Trash after 30 days: an undo lasts no longer. Read the summary, then type the id.

   ```bash
   python3 core/deploy/tools/dispose-organization.py --org org-a --root <projects folder> --workspace-root <workspace folder> --config-root <config folder> --memory-root <memory folder> --dispose <digest>
   ```

   Before a file moves, the tool sends a folder with nothing but an empty folder in it, `disposal-check-<run-id>`, to the Trash, to see that it arrives and that the tool can read it there. It also writes a line in the harness's journal and reads it back, because an undo goes by that line. The files follow in one folder, `disposed-org-a-<run-id>`.
8. **Check while you can still undo.** Rebuild the document index in full. Run the preview again: nothing is left to move. Run `build-handoff-index.py --check` and the sweep.

   ```bash
   python3 core/deploy/tools/build-doc-index.py --rebuild --db <index file> --root <projects folder>
   ```
9. **Finish when you are sure.** Edit the shared lines on your list; only the list names them all. Where it warns, [add the name to `protection`](#adding-an-entry) before you remove its roster line. [Regenerate the protection list and check it](#protection). The last message of step 7 names the folders that are now empty: put those in the Trash. Delete the written list. Then delete the disposed folder from the Trash, rather than emptying a Trash that holds other things. **That is irreversible.**

**To undo,** while the folder is in the Trash: drag it into `_config/.disposal` with Go to Folder, then run `--put-back`, with any id the organization has or had. It goes by the line that the run left in `_config/.migration-harness-journal.jsonl`, so leave that file as it is until you no longer want an undo. It makes any folder that is missing. A file goes back to the path it had, whatever folder lies at that path now: look there first, if somebody has moved folders since. A line `NOT KNOWN of` counts the files of the run that it did not find in the folder, and that the journal does not show to be back, as after a run that was killed half way: look for each file on your list at its path. Nothing shows then that each file it put back was the run's either, because the journal holds numbers and no names. It brings back files only: rebuild the index again, and write back by hand any shared line you removed.

```bash
python3 core/deploy/tools/dispose-organization.py --org org-a --root <projects folder> --workspace-root <workspace folder> --put-back <run-id>
```

**If it stopped,** the message gives a class, names the run and its folder, and says how many files are out of their places. A run that stops by itself first puts every file back that it can, and most messages say what to do. If it ended without a message, because the computer stopped or the window was closed, run the preview: it says whether files wait in the gather folder. If it says nothing of that, look in the Trash for a folder `disposed-org-a-<run-id>` from that time: the files are in it, all of them, and without such a folder none has left its place. These classes need more from you:

| Class | What it means | What you do |
|---|---|---|
| `unfinished` | An earlier run was killed, or could not put every file back. Its files lie whole in a folder in `_config/.disposal/`, each at the path it had. Until they are back, the tool takes no other disposal, and no organization can be exported | Run `--put-back` with the run id it names. If the message says that the journal has no line for the run, do what the next row says. If it says that the journal counts no file of the run as still out of its place, make the run's folder readable if it is not, and compare what lies there with your list. Move a file that is on it back into the workspace, to the path it has inside that folder, and anything else to where it belongs, out of `_config/.disposal/`. If a file lies there already, look whose it is before you replace it. Then look in the organization's own folders for a file that is not on your list, and move that one to where it belongs |
| `unknown-run` | The journal has no line for the start of this run, so `--put-back` cannot work: the journal was deleted, or an older copy took its place. Or the id you typed has a slip in it: the name of the run's folder ends with the right one. When there is no such folder, there or in the Trash, no file of the run had moved | Bring back a copy of `_config/.migration-harness-journal.jsonl` that has the run's `disposal-started` line. If the present journal has newer lines, add that one line to it instead. Or move each file by hand to the path it has inside the run's folder. If a file lies there already, look whose it is before you replace it. Then look in the organization's own folders for a file that is not on your list, and move that one to where it belongs. If that has to wait, move the run's folder to a place outside the workspace: then the other organizations can be listed again |
| `folder-mixed` | By the journal's count, the run's folder holds more files than the run can have out of their places. So some of them are not the run's, or an earlier `--put-back` took another's file for one of the run's. Nothing was put back | Compare the names below the message with your list. Move each one that is not on it to where it belongs, out of `_config/.disposal/`. Then `--put-back` again, if a file of the run is left there. If it stops here again with only files on your list, move each back into the workspace by hand, to the path it has inside the run's folder. If a file lies there already, look whose it is before you replace it. Then look in the organization's own folders for a file that is not on your list, and move that one to where it belongs |
| `put-back-blocked` | Some files could not go back. The lines below the message name each one and the system's reason | Put the reason right: free the place if something lies in it, make the folder writable, make room on the disk. Lay back into the run's folder what is not found. Then `--put-back` again. If the message says that the journal has no line for the run, do what the `unknown-run` row says first |
| `file-changed`, `rest-changed` | A file, a folder or the gather folder changed or left its place during the run, or something that the run did not move lay in the gather folder, or a file that stays would have another owner, or what others lean on is not what it was, or an Organization record was edited, whatever the edit says, or the organization is no longer archived | Close what writes there, look at the Organization record, and write the list again. If the message says that files are still in the gather folder, `--put-back` first. What a line calls `not-moved` is still in the run's folder, and is not the run's: move it to where it belongs before anything else |
| `trash-unconfirmed` | The folder left its place, and the tool could not see it arrive in the Trash, or could not see that it holds the files on your list and no others | Look in the Trash for the folder it names, and compare it with your list. Move what is not on your list out of it, to where it belongs. Then undo as above or go on with step 8. If the message says that the journal has no line for the run, an undo begins with what the `unknown-run` row says. A line `not-read` names a folder there that the system did not let the tool read: look into it in the Finder |
| `trash-failed` | The Trash program did not take the folder. The files are back, unless the message says that some are not | Try in the Finder whether something else goes to the Trash, then dispose again |
| `owned-path-shared` | An owned path of a record, or a link in `_config/`, makes an organization's own folder one that all share. No file has moved | Correct the record, or remove the link ([Export an organization](#export-an-organization), step 3) |
| `no-way-back` | The line that an undo goes by was not found in the journal again, or the journal is itself among what moves. No file is out of its place, unless the message says so | See that `_config/.migration-harness-journal.jsonl` is a plain file outside the folders that move, and that your account can read and write it. Then start again |
| `journal-unreadable`, `disposal-unreadable` | The harness's journal, or `_config/.disposal/` or a folder in it, cannot be read. Files of a run that did not finish are whole, and stay where they are | See that the journal is a plain file, that `_config/.disposal/` is a folder and no link, and that your account can read them. One line of the journal that a hand has changed can make all of it unreadable: put that line right, or bring back a copy |
| `io-error` | The system did not allow a step. Either no file has moved, or every file it could put back is back: the message says which | Look at the permissions of `_config/`, of `_config/.disposal/` and of the files' own folders, and at the room on the disk. Then start again |
| `no-trash`, `trash-untested`, `other-volume` | This computer has no Trash program the tool knows, the test folder did not arrive, or the system did not let the tool read it there, or a file lies on another disk than the Trash. No file has moved | For `no-trash`, install Homebrew's `trash` and start again: Apple's own came with macOS 15. Otherwise remove the files by hand, from the written list, or leave them |
| `open-items` | Something on the list has to be settled before anything moves. The message has a line for each reason, with what to do | Do what each line says, then write the list again |
| `usage` | An option is missing or does not fit. The message names it | Compare the command with the ones above. `--root` is the projects folder, and `--workspace-root` the folder that holds it |
| `interrupted` | You stopped the run. The files are back, unless the message says that some are not | Run the preview: it says whether a run did not finish, and how to end it |
| `internal` | An error the tool does not know | Do as after a run that ended without a message, above. Then report the error with the command you ran, and without the names on your list |

**Who still knows the files.** Most readers go on as before. Three wait for you:

| Reader | What it answers after a disposal | What you run |
|---|---|---|
| The document index | It still holds the removed files' text until it is rebuilt | A full rebuild (step 8) |
| The people roster and `operator.toml` | They still hold this organization's lines | Your own edits, from the list (step 9) |
| The protection list | It still protects the organization, because the record stays | Regenerate it, then check it (step 9) |
| The handoff index | Unchanged: it is built from the records, so it still lists the organization and its home | `build-handoff-index.py --check` (step 8) |
| The portfolio composer | It composes nothing for this organization, as before. If its Portfolio records were the last ones, the composer goes back to the form without them | Nothing |
| The per-run resolver | The same number of organizations, and the same state | Nothing |
| The path resolver | The same owner for every file that stays | Nothing |
| The sweep | It still searches every other organization's files for this one's protected names, and counts the folders that are gone | One run (step 8) |
| The migration harness | An earlier run that changed these files cannot be rolled back any more, and `--verify` of it names or counts them as removed. The run that archived the organization cannot either: the record stays, but the copy a rollback needs is gone | Nothing |

**What this does not reach.** Notes about it that are still in your memory store, and what lies in your workspace outside the projects folder and the folders in its `owned_paths`: the tool does not look for either, so look there yourself. Nor does it reach backups, cloud copies, a pushed repository's remote, exported bundles, agent transcripts, other machines, and the copies your list names as staying. A password or a key in one of these files still works until you revoke it where it was issued. The Organization record keeps the names of the folders in its `owned_paths`.

**With one organization** nobody can tell its files from the workspace's own, so the tool refuses. Export it if you want a copy, then remove the folder by hand; or [add the second organization](#take-on-a-client) first and dispose after that.

## What the boundary does today

The platform ships the boundary's data contract: the Organization record, the owner key, and the rule that a foreign key resolves only inside its own record's organization, all stated in the entity schema. The portfolio composer applies the organization tier: it serves the organization that owns its portfolio, leaves out and lists what it cannot place, and stops only on data from before your organizations existed ([Which organization a run serves](#which-organization-a-run-serves)). It also composes the organization-level roll-up across the portfolios one organization owns, from the same selection, so the two never disagree. Scheduled tasks follow the per-organization rule because their instructions state it: a test checks the rule's call shape on a fixture, and nothing checks a task you register yourself. The add-organization tool creates Organization records, and your own Person record in each organization ([Runbooks](#runbooks)). The protection generator writes the needle list from the records' `protection`, from the Person records and from the people roster: a person's name it can attribute goes under its organization, and the rest go in the `neutral` block. Check 84 fails when an employer or client organization has no entry or the list is stale. The list's readers are named in [Protection](#protection); among them, the commit hook blocks on every entry. With two or more organizations, the tracker-filing guard also checks a filing bound for an organization's private tracker against the other organizations' entries. A `high` entry is refused at every setting of the guard's mode dial but `off` (`BLOCK-SCOPE-SEG-005`). A `fuzzy` entry follows the dial (`BLOCK-SCOPE-SEG-006`): under `enforce` the filing is refused, and under `warn`, the setting the dial ships at, a would-block is logged and the filing goes through. When the guard cannot place a private tracker's organization, it scans for every organization's entries (`BLOCK-SCOPE-SEG-006`). If it finds none, it fails closed (`BLOCK-SCOPE-SEG-007`). Both follow the same dial. A public tracker takes no entry of the list in any case; when it names an organization the guard cannot place, a filing with nothing else wrong in it gets that same fail-closed answer, because the organization may be closed. With two or more organizations, a filing to a tracker whose organization is closed or archived is refused, private or public and whatever the text says, at every setting but `off` (`BLOCK-SCOPE-SEG-008`). Check 85 (`tracker-organization-policy`) reports a tracker whose organization binding is not that organization's chain head, names a closed or archived organization, or names one whose policy does not allow the tracker's connector; with two or more organizations, it also reports a tracker bound to none. It is advisory: no finding moves `deploy.sh --check`'s exit code. Check 86 runs the sweep: with two or more organizations, it reads the files already on disk and warns when one organization's entry stands where it does not belong ([The sweep](#the-sweep)). It reports, and blocks no write. With two or more organizations, and when the sweep cannot tell how many there are, the check itself fails from day 90 until you decide ([Reviewing what they found](#reviewing-what-they-found)). The migration harness adds a tracker's missing binding and never changes one. A read that prints only the served organization's trackers exists ([Served tracker read](platform-config-reference.md#served-tracker-read)), and nothing calls it yet. The handoff index tool names the one session handoff a session may read, from the live records, and refuses to split a handoff that names another organization's project; a session reads only that file, and only its own organization's corrections beside it, because its instructions say so, and nothing checks that it does. The same holds for an organization's facts: the harness moves the notes you name into its home, but nothing stops a session from saving an organization's fact to memory, or from reading another organization's folder. Apart from these, the composer and the migration harness, the skills that read shared records or open a project's files apply the per-run rule by the text of their instructions — a test checks that each one carries the text, no runtime guard checks that it is followed, and nothing enforces the per-run rule. The file router's check of each destination, and project setup's hand-off of a system or vendor page, are instructions in the same way; the write guard and the sweep stand behind them. The document index stores the owner of each file in a project. With two or more organizations every query leaves out the files of a closed or an archived organization and the files it cannot place, and so do the two tools that label files for it; among the active ones, it limits a query to one organization only when the query asks for it. The keying rules are enforced where a record is written by a tool or an agent. The migration harness applies them to the writes it makes, and refuses a key change that would move a record between organizations. It is also the only tool that closes, archives or reopens an organization ([Close, archive or reopen an organization](#close-archive-or-reopen-an-organization)); nothing stops your own hand edit of a record's state. The write guard refuses an agent's edit of an owner key or of an Organization record, an agent's new shared record with no owner, and an agent's write that carries another organization's `high` entry into a record; it logs the less certain cases until you set its dial to `enforce` ([Catching crossings](#catching-crossings)). Nothing stops your own hand edit of an owner key. `--move-record` moves work between organizations ([Move work between organizations](#move-work-between-organizations)). The export tool lists what is one organization's, in any state it is in, and writes a copy of it only from your own terminal ([Export an organization](#export-an-organization)); it goes by who owns a file, so another organization's text inside one is for the sweep and for you to find. The disposal tool moves an archived organization's files to the Trash, only after your sign-off at your own terminal, and never deletes one ([Dispose of an organization](#dispose-of-an-organization)). It leaves the organization's lines in the people roster and in `operator.toml` for you to edit. A Person does not move: undo a key set by mistake on one with `--rollback <run-id>`, so keep a run's copies until you have checked its keys.

## Related

- [The organization-boundary decision record](../core/ADRs/ADR-245-organization-boundary.md)
- [The entity schema](../core/schemas/entity-field-schemas.md) — the Organization record, the owner key and the crossing rule
- [The frontmatter schema](../core/schemas/frontmatter-schema.md) — the shared-page class and its owner key
- [The entity model](../core/disciplines/project-entity-model.md) — the entity roster and the Vendor definition
