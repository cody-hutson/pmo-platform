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

With zero or one organization nothing changes. With two or more, a portfolio or project whose owner the platform cannot place is left out of the output and listed for you, and the run continues. The one state that stops a run is two or more organizations, with shared records present, whose shared records — people, systems, vendors, portfolios and shared pages — carry no owner key at all: data from before your organizations existed. The run then names the add-organization tool, which creates the Organization records and keys your shared records. The [portfolio write-back contract](../core/standards/portfolio-writeback-contract.md) states the composer's rule in its organization-tier section (§ 8).

Every other surface that reads shared records follows the same order once per run, through the [per-run rule](../core/standards/portfolio-writeback-contract.md) in the contract's § 8.6, and names the organization it served in its run summary, never in what it hands a stakeholder. In a skill, that rule is its "Which organization this run serves" section: the skills that read people, portfolios or shared pages — project initiation, daily status, health check, the PPM agent, the communications writer, the delivery engine and the tracker manager — each carry one, and the weekly roll-up applies it in its organization-level step. If you name an organization when the run also works in a project, the run checks both together and stops if they differ.

Scheduled tasks never ask. A scheduled task that reads across your projects resolves once with no organization named. With zero or one organization it runs once, exactly as before. With two or more active organizations it starts one run per active organization, each naming it, and each run reads and writes only that organization's data. Any other answer stops the task with no output and a report in its run summary; a sweep that keeps a run-log also records the stop there, so it shows as an error rather than as a run that never happened. A task anchored on one project resolves by that project. The [agent handoff framework](../core/standards/agent-handoff-framework.md) states the rule in its per-organization fan-out section (§ 12).

Tools you run yourself — operator-local scripts and scheduled jobs outside the platform — adopt the same rule themselves: call `core/deploy/tools/resolve-run-organization.py` once per run and act on its exit code as § 8.6's table states. Nothing in the platform reaches them to enforce it.

**Each organization keeps its own session handoff.** With two or more organizations, an organization's own context has one place, its home: the first folder under `projects/` that its current record lists in `owned_paths`, or, when that record lists none, the newest record it superseded that does. Its session handoff is `_config/HANDOFF.md` there, and `SESSION_STATE.md` becomes a generated index that lists each organization's handoff file. If a session serves Organization A, it reads Organization A's handoff and no other; a platform-engineering session reads none. Until every active organization has a home, `SESSION_STATE.md` stays the one handoff they share. The [operational artifact inventory](../core/specs/operational-artifact-inventory.md) states the rule in its session-handoff section (§ 11), and [Take on a client](#take-on-a-client) has the steps.

**Corrections have three scopes.** A redirect you give applies to one project, to every project of one organization, or everywhere. A project's corrections win over its organization's, and an organization's over the platform-wide ones. Organization A's corrections are `_config/CORRECTIONS.md` in its home, beside its handoff, and only a session that serves Organization A reads or writes them. They start when the handoff does: with zero or one organization, and until the one-time split has run, there are only the project files and the platform-wide `projects/_config/CORRECTIONS.md`, as before. You review an organization's corrections yourself, in a session that serves it; the scheduled corrections review does not read them. The [memory contract](../core/disciplines/memory-architecture.md) states the rule (§ 2 and § 4).

## Protection

Each employer or client organization's record carries `protection`: the names, domains and aliases that would identify it, each rated `high` or `fuzzy`. An employer or client needs at least one entry; your own organization (`self`) may have none. The entity schema defines the field and that rule (§ 3.20, V-ORG-08).

The scanners that keep these names out of what you commit and publish do not read your records. They read one generated file, the needle list, whose sources are the records and the [people roster](#people-on-the-roster). `core/deploy/generate-protection-needles.py` is the list's only writer: install and update never create or change it, and the only hand edit the list takes is deleting a line, as described below. The instance-path library sets where the list lives, and `PMO_LOCALIZED_NEEDLES` points it elsewhere.

**What the list holds.** Entries sit under whole-line headers, one block per organization and confidence:

```text
# protection: organization=example-client confidence=high
Example Client
example.org
```

A header is always a line of its own, and nothing follows a needle on its line: every reader treats the whole line, a trailing `# …` included, as the needle. The last block is always `neutral`. It holds the entries no record owns: a line carried over from an older, hand-filled list, an entry a record has dropped, or a line someone added by hand. It is tagged `high` as a fail-safe, so a reader that rates entries by confidence still blocks on every one of them; `neutral` means "no organization", as it does for the owner key (§ 3.0d).

**Nothing is dropped.** The generator never removes an entry. When a record stops listing one, the entry moves to the `neutral` block on the next write. Removing an entry for good takes two steps: take it out of the record and regenerate, then delete its line from the `neutral` block by hand.

**Backups.** The generator backs the list up only when a write would lose information: the first time it replaces a list it did not write, or when the old list holds a line it did not write, such as a comment you added, that the new list will not carry. The backup sits beside the list as `localized-context-needles.txt.bak.<time>`, readable and writable only by you (mode 0600). Backups are yours to delete: each holds no entry the live list lacks, only the lines it was made to keep. The generator refuses to write while the list's folder is inside a git work tree, where a backup could be committed; move the list with `PMO_LOCALIZED_NEEDLES` or `PMO_INSTANCE_PATH` first.

**What it prints.** No mode prints an organization's id, a record's path or an entry's value. The preview and `--apply` name an organization by its position in id order, with its relationship and lifecycle state; `--check` prints only counts, a staleness reason, and an organization's relationship and lifecycle state. Even so, keep the output out of public places. To find the record behind a finding, open your records: the generator does not name it.

**Check 84.** `deploy.sh --check` runs the generator's `--check` as Check 84 (`protection-coverage`). It fails when an employer or client organization, active, closed or archived, carries no protection entry, and when the list is stale against the records: absent, not generated, or holding a different set of entries than the records produce. With no Organization records it reads NOT-EVALUATED: nothing was compared, which is not a clean result. Check 84 ships enforcing, so a finding fails the check. A `protection-coverage.mode` file holding `warn` or `off`, in your operator-instance folder, is your override for this workspace; it is never committed.

**Runbook.**

1. Check that every employer and client organization carries `protection`; Example Client's record, for example, lists `Example Client` as a `name` and `example.org` as a `domain`, both `high`. A new organization takes its entries from its spec ([Runbooks](#runbooks)); an existing record changes only through the migration harness ([Changing live data safely](#changing-live-data-safely)).
2. Preview: `python3 core/deploy/generate-protection-needles.py`. It writes nothing. It lists each organization's entry counts, what `--apply` would change, whether it would make a backup, and anything it would refuse.
3. Apply: `python3 core/deploy/generate-protection-needles.py --apply`. It refuses, writing nothing, while an employer or client organization has no entry, when the list is a symbolic link, or when the list's folder is inside a git work tree.
4. Check: run `deploy.sh --check` and read its Check 84 line.
5. If a CI job scans for these names, update its `PII_NEEDLES` secret from the generated list. Check 84 cannot read that copy, so nothing tells you when it falls behind.

**Where the data flows.** The list has one writer and six readers: the commit hook, the push guard, the CI job, the tracker-filing guard, Check 25's needle pass and the intake-desk scan.

| Producer | Artifact | Consumer | Crossing (STRIDE) | Control and fail mode |
|---|---|---|---|---|
| records (`protection`) | — | generator | Tampering: a hand-edited record | the value check add-organization uses (`_text_problem`); exit 3 with an id-free class token |
| generator | list (0600) | 6 readers | Disclosure: a list in git; an id in output | work-tree refusal; gitignore; no organization id, path or value in any generator output |
| generator | backup (0600), only on information loss | operator | Disclosure: a backup in a repo | the same refusal; `O_EXCL\|O_NOFOLLOW` |
| operator | `PII_NEEDLES` | CI job | Drift: an unsynced copy | re-synced by the operator after each regeneration (runbook step 5); a named residual, since no check can read it |
| records ↔ list | — | Check 84 | Denial: missing entry, stale list | FAIL at the committed `enforce` (the operator may dial `warn`); zero records NOT-EVAL |
| people roster | — | generator `read_roster` | Disclosure: a name in a report | reports by `person_id` and class counts; exit 3 names line and field, never the value |
| `.exempt` file | — | generator filter | Elevation: an exemption silences a real name | whole-value match; roster values only; never an organization value or a carried line; counted |
| flat list | — | `--migrate-protection`, then harness `org-field`, then records | Tampering: a list edit between preview and apply. Disclosure: a value, an organization id or a record path in the migration's output | the digest covers the moved values; `--verify`/`--rollback`; the run is redacted in every mode (organizations by ordinal; no value, path or stop text), and the choice is recorded in its intent; `--map` refused inside the platform repository (keep it outside every repository) |

### People on the roster

The generator also writes the names on your people roster into the list: each entry's `preferred_name` and `name_spelling`, and no other name of a person. The roster is an operator-instance file the instance-path library names, and `PMO_PEOPLE_ROSTER` points it elsewhere; the generator only reads it. `core/deploy/extract-roster-needles.sh` remains as an entry point that runs the generator's `--apply` and writes nothing itself. A name added to the roster is not a needle until the generator runs again; the people coverage graph's roster-touch trigger, TE-1, runs it ([§ 3.3](../core/disciplines/people-coverage-graph.md#33-roster-touch-auto-invoke-of-the-protection-generator)). A departed person's name stays on the list.

Each name goes under its person's organization, by the first rule that applies:

1. The person is an organization's operator, the Person its record names in `operator_person_id`: the name is not written.
2. There are no Organization records: the `neutral` block.
3. The person's Person record carries an owner key: that organization.
4. There is no Person record for the person, and the roster entry carries `owner_org_hint`: that organization.
5. Neither, and there is one organization: that organization.
6. Neither, and there are two or more: the `neutral` block.

A key or hint that holds `neutral`, names no organization or cannot be read puts the name in the `neutral` block; an id that another record supersedes resolves to the record that supersedes it. A roster entry with no Person record may carry `owner_org_hint`, an operator hint naming its organization. The hint never satisfies the ownership rule in `core/schemas/entity-field-schemas.md` § 3.0d: once a Person record exists for that `person_id`, the record alone decides, and a hint that disagrees is reported.

A roster name the generator cannot attribute is written to the `neutral` block. `neutral` means no organization: the name still blocks at commit and at a public destination, but the write guard does not check it against another organization's private destination until its owner is keyed. `deploy.sh --check` reports how many such names there are as `roster-unassigned` on Check 84's OK line when the list is current; the generator's `--check` row, which Check 84 reads, always carries it, and TE-1 surfaces a non-zero count.

**Confidence by form.** A name of two or more words is written as `high`, a one-word name as `fuzzy`, because a single word is often an ordinary word as well. The commit hook blocks on every entry whatever its confidence; only a reader that rates entries by confidence treats the two differently.

**What is left out.** Three kinds of roster name are not written, and the preview and `--apply` count each kind: an operator's own name (rule 1), a name in the [exemption file](#exemptions), and a name under five characters, since a short fragment matches too much ordinary text. The five-character floor applies only to a new roster name: a name shorter than five characters is not added to the list. An entry already in the list, whatever its length, is carried forward and keeps blocking (it moves to the `neutral` block if no record owns it), and an organization's own protection values are never filtered.

**What it reports.** The preview and `--apply` name each person by `person_id` and each roster line by number, with what happened: an operator skipped, a person with no organization, a key or hint that cannot be used, a hint that disagrees with a Person record, a name written in a form the roster template does not use, or a name before any `person_id`. They never print a name. `--check` prints no roster row, only the `roster-unassigned` count. A name line in any other form, or a name the value rule refuses, stops the run with exit 3, naming the line and field but not the value.

### Aliases

When an organization's name is an ordinary word, an entry for the bare name would block every use of that word. Leave the bare name out and record the forms that do identify the organization, such as its name with its legal suffix or a product name, as `kind: alias` entries, for example `{"kind": "alias", "value": "Example Client Ltd", "confidence": "high"}`. An alias is a `protection` entry like any other: it satisfies the at-least-one rule, the generator writes it under its organization, and an existing record gains one only through the migration harness. The generator reads an organization's names only from its `protection`.

### Exemptions

A roster name that is also an ordinary word would block every use of the word. The exemption file keeps such a name out of the list. It sits beside the list as `localized-context-needles.txt.exempt`, and like the list it is an operator-instance file: it is never committed, and the repository ignores the name. To start one, copy `core/config/localized-context-needles.txt.exempt.example` beside the list and drop the `.example` suffix.

It holds one value per line; blank lines and lines whose first non-space character is `#` are skipped. A roster name equal to a whole line, ignoring ASCII case, is not written to the list, and the preview and `--apply` count the names it filtered. It filters roster names only: it never filters an organization's `protection` entry, and it never removes a line already in the list. To drop such a line, delete it from the `neutral` block by hand.

### Migrating an existing list

A list filled by hand before your organizations existed keeps its entries in the `neutral` block, owned by no organization. `add-organization.py --migrate-protection` moves each entry it can attribute into its organization's `protection` through the migration harness, so the move previews, applies, verifies and rolls back as [Changing live data safely](#changing-live-data-safely) describes. It never writes the list, the roster or a Person record: the generator re-creates the list afterwards.

1. Preview: `python3 core/deploy/tools/add-organization.py --root <projects folder> --migrate-protection`. It writes nothing. It gives each entry line, by its number in the file, a class: already in a record or placed from the roster (the generator writes it), filtered (listed for you to delete), refused by the value rule, matched (equal, ignoring ASCII case, to exactly one organization's name or to an entry it already has), ambiguous (it matches two or more organizations), or unowned. A matched line moves to its organization, and the generator writes a line already in a record, or a roster name it attributes, under that organization; every other line stays in the `neutral` block.

   The migration prints no protected value and no record path in any mode: the preview, `--apply`, and `--verify` and `--rollback` for its run. It names each receiving organization by its ordinal: its position in the sorted list of organization ids, counting only records that no other record supersedes. The report gives each moved line the same ordinal, and any other file appears as "a file (name withheld)". `--apply --plan` takes the digest it prints. To see which files a failed run named, read that run's entries in `_config/.migration-harness-journal.jsonl`.

   To move a matched, ambiguous or unowned line to an organization you choose, write a map file outside every repository that names the line by its number, `{"map_version": 1, "lines": {"2": {"organization": "example-client", "kind": "alias", "confidence": "high"}}}`, and preview again with `--map <map file>`. The tool refuses a map inside the platform repository. An edit to the list after the preview changes what moves, so the digest no longer matches and the apply refuses.
2. Apply: run the same command with `--apply --plan <digest>`, and keep the run id it prints. Lines left unowned or ambiguous stay in the `neutral` block and keep blocking; while any remain, or while an employer or client organization would have no protection entry, the run exits 1.
3. Verify: `python3 core/deploy/tools/add-organization.py --root <projects folder> --verify <run-id>`. To undo the run, preview `--rollback <run-id>`, then apply it with `--apply --plan <digest>`.
4. Regenerate: `python3 core/deploy/generate-protection-needles.py --apply`. The moved entries now come from their records, so the list carries them under their organizations.
5. Check: run `deploy.sh --check` and read its Check 84 line.
6. Delete by hand each line left in the `neutral` block that you no longer want, the lines the preview listed as filtered among them. The generator never removes a line for you.

## Changing live data safely

Your organization data changes through one tool, the migration harness (`core/deploy/tools/migration-harness.py`). It is the only tool that writes an owner key, or an Organization record after the record is created; the lifecycle matrix names it as that writer (`core/schemas/entity-field-lifecycle-matrix.md`, rows CW-7 and CW-8, and § 6.20). The one field of that record you add by hand is `owned_paths` ([Take on a client](#take-on-a-client), step 6). It also creates the records the add-organization tool asks it to create, your Organization record and your own Person record in each organization, and when you take on a second organization it moves an initiative's sponsor to free text (row CW-9). With two or more organizations it also [moves the notes you name out of your memory store](#move-organization-facts-out-of-memory), and it can [add the missing organization key to a tracker](platform-config-reference.md#adding-the-key-to-an-existing-tracker) in your operator config. You run it yourself; an update never does (UPDATE.md § 3.7). Applying and rolling back are yours to run: an agent session working on the platform never runs `--apply` or `--rollback … --apply` on your projects folder or your memory store (`core/rules/operations-bridge.md`, rules 1 and 2), nor on your operator config, which is your own file.

A run has four steps, and nothing is written before the second:

1. **Preview.** Run it without `--apply`. It lists every file it would change, the lines it would write and the reason, and ends with a plan digest. It writes nothing.
2. **Apply.** Run the same command with `--apply --plan <digest>`. The digest is your confirmation of the plan you saw: if a file the plan depends on has changed since the preview, the digest no longer matches and the harness refuses. Before it writes a file, it copies it beside itself as `.<name>.pre-migration-<run-id>`, and it replaces each file in one step, so no file is left half-written. Only the planned lines change.
3. **Verify.** As soon as it has applied a run, the harness checks that the files it planned to change are exactly the files that changed, and that nothing else under your projects folder did, nor, in a run that moves memory notes, anything else in your memory store. A run that keys a tracker checks `operator.toml` and no other file in your config folder. If a file it planned does not read as planned, or one of its copies changed, it puts its own changes back and says what failed. If only a file outside its plan changed, it keeps its own changes, names that file and reports a finding, so you can check the file and roll the run back if you need to. `--verify <run-id>` repeats the check later.
4. **Roll back.** `--rollback <run-id>` previews, and with `--apply --plan <digest>` performs, a byte-for-byte restore of every file the run changed. It refuses if one of those files has changed since the run, so it never overwrites later work. Records the run created are set aside as `.<name>.rolled-back-<run-id>`, never deleted, and folders it created stay.

**One run at a time.** While it applies or rolls back, the harness holds `_config/.migration-harness.lock` in your projects folder, and a second run refuses. The lock does not stop you, an agent or Cowork from editing during a run, so keep other work out of the projects folder while a run applies (see the [concurrency safeguards](../core/disciplines/concurrency-safeguards.md)). An edit to a file the run is about to change stops the run, and verify reports a change to any other file in the folder. An edit in the instant before the harness replaces a file can still be lost. The harness never removes the lock for you: if a run was interrupted, make sure none is in progress, delete the lock, and roll that run back.

**What it keeps.** Its copies stay beside the files they came from: in your projects folder, in your memory store for the notes a run moved and for `MEMORY.md`, or beside `operator.toml` for a run that keyed a tracker. Its journal, `_config/.migration-harness-journal.jsonl` in your projects folder, records every run. Neither enters the platform repository. A rollback also leaves any record it set aside beside the record it came from. Delete a run's copies once you no longer need to roll it back.

**What it refuses.** It does not change an owner key that already names another organization: moving work between organizations is two acts, never a key edit (the lifecycle matrix, CW-7 and CW-8). When it keys a portfolio, it clears, in the same act, each of that portfolio's projects whose own key names the same organization, and it stops if one names a different organization (the entity schema, § 3.0d). It refuses a change that would leave an employer or client organization with no protection entry. It creates only the two records the add-organization tool names, and refuses an owner key, `sponsor` or `sponsor_external` inside a record it creates: keys arrive as their own changes. It moves an initiative's sponsor only while the initiative is proposed or active. It adds a tracker's missing organization key, and never changes one that is there.

## Runbooks

The first two runbooks use the add-organization tool, `core/deploy/tools/add-organization.py`; the third uses the migration harness itself. The add-organization tool reads a spec you write, a small JSON file, and does only what the spec says: nothing the spec leaves out is guessed. It creates records and asks the migration harness for every key, so a run previews, applies, verifies and rolls back the way [Changing live data safely](#changing-live-data-safely) describes. Keep each spec outside every repository, and delete it after a verified apply: it holds your organizations' names. The tool refuses a spec inside the platform repository.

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
2. Preview once with no `keys`. The preview lists every record that would belong to no organization at two organizations: shared records, and projects whose portfolio carries no key and that carry none of their own. It lists apart any owner key it cannot read after the plan: one that names no organization, carries a comment, holds `neutral` on a record other than a shared page, or differs between two Portfolio records of one portfolio. Repair those keys by hand, then preview again; the migration harness refuses to re-key or clear them.
3. Add a `keys` map that keys each listed shared record, the Portfolio record included, to its organization, or a shared page that belongs to no organization to `neutral`; give each path relative to `--root`. Leave out the projects of any Portfolio record you key in the same map: keying the Portfolio places them, and the run refuses a project key beside it (exit 2). A project belongs to the portfolio its `portfolio_id` names; one that names none belongs to the only active portfolio, when there is exactly one. Key a listed project only when it belongs to no portfolio, or when its `portfolio_id` names a portfolio that has no Portfolio record (correct that `portfolio_id` instead if it is wrong). If any initiative names a sponsor, add `"initiative_sponsor"` with your own name: an initiative belongs to no organization, so it names you as free text. An initiative already completed or cancelled keeps its sponsor: the run lists it, and changing it goes through the operator-gated correction protocol for locked fields (`core/schemas/entity-field-lifecycle-matrix.md`, the `L` cell).
4. Preview again, check the list is empty, and apply with `--apply --plan <digest>`. The portfolio composer's stop clears once any shared record carries a key, and the run always keys your own Person record.
5. If you leave a record out, the run keys the rest and lists it. Add it to `keys` and run again. Records already keyed are left alone, except that keying a Portfolio record clears the keys its projects carry, in the same act. When you add a Portfolio record, remove its projects from `keys`.
6. Give each organization you already had a home too, if it has none. Run `python3 core/deploy/tools/build-handoff-index.py --root <projects folder> --workspace-root <workspace folder> --check`. It names each active organization that has no home. Add a folder for those and for no other: an organization it does not name has a home already, perhaps through a record it superseded, and a folder you add would move that home away from the handoff in it. No command sets `owned_paths` on an existing record, so add it by hand, as the one field of an Organization record you edit yourself. End your operations sessions first, and do this step and the next in one sitting: once every active organization has a home, sessions stop until the split has run.

   ```yaml
   owned_paths:
     - "projects/org-a"
   ```

   Then run the same command again. It exits 5 when every active organization has a home and the split is due.
7. Split the session handoff, once. Choose the organization whose work `SESSION_STATE.md` holds, and preview: the same command with `--split-to org-a` in place of `--check`. It lists each project the file mentions and the organization that owns it. If any owner it lists is not Organization A, the split is refused: move that project's part into its own organization's `_config/HANDOFF.md`, or take it out, and preview again. A project the file does not name is not listed, so read the file yourself too. Then run it with `--apply`. The whole file goes to Organization A's `_config/HANDOFF.md`, a copy is archived beside `SESSION_STATE.md` as `.SESSION_STATE.md.pre-split-<run-id>`, and `SESSION_STATE.md` becomes the index.
8. Check the new handoff against the archive, then delete the archive yourself. It holds your whole old handoff in a folder every organization's sessions read, and no tool removes it.
9. Move each organization's own corrections out of the platform-wide file, once. Do this only after the split: before it, no session reads an organization's corrections file. In `projects/_config/CORRECTIONS.md`, find each entry that holds for every project of one organization but not for another. Take one entry at a time, in an operations session that serves that organization: create the organization's `_config/` folder and `CORRECTIONS.md` first if they do not exist, add the entry word for word to that file, read it back, and only then trim it from the platform-wide file. An entry that holds whatever the organization stays where it is. Until you move an entry, every organization's sessions keep following it. To undo a move, make it in the other direction.
10. Give each tracker in your operator config its organization, the ones you already had included: [Adding the key to an existing tracker](platform-config-reference.md#adding-the-key-to-an-existing-tracker). Until a tracker has one, Check 85 reports it as bound to none, and the filing guard cannot tell whose it is.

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
2. List the notes: `python3 core/deploy/tools/migration-harness.py --root <projects folder> --workspace-root <workspace folder> --memory-root <memory store>`. It moves none. With zero or one organization, or while an active organization has no home, it says so and offers no move. Read each note and decide whose it is. A note moves whole, so if one mixes what you learned by working with an organization's facts, split it first: put the organization's part in a note of its own, with its own line in `MEMORY.md`, and list again.
3. Preview the moves: add `--relocate-note <note file>=<organization id>` once for each note, for example `--relocate-note org-a-calendar.md=org-a`. The preview shows where each note goes, the numbers of the `MEMORY.md` lines that go with it, the numbers of any other lines that may name it in another form, and the other notes that link to it. The last two stay as they are: read each line it lists, and take out by hand one that states an organization's fact.
4. Check that every note named is an organization's and that each goes to the right one. A note you did not name reads `stays`.
5. Apply: run the same command with `--apply --plan <digest>`, and keep the run id it prints. The harness writes each note into `organization-facts/` in the organization's home, takes its lines out of `MEMORY.md`, and checks both folders. `--root <projects folder> --verify <run-id>` repeats the check, but reports your later edits too, so run it before step 6.
6. Repair the links the preview listed in other notes, then start your sessions again.
7. Delete the copies, `.<name>.pre-migration-<run-id>` in your memory store, once you will not undo the run. Until you do, the memory store still holds those facts. A run you undid leaves its copies there too: delete those as well, with that run's id.

To undo a run, preview `--root <projects folder> --rollback <run-id>`, then add `--apply --plan <digest>`. Each note and `MEMORY.md` go back as they were, and the note in the organization's home is set aside as `.<name>.rolled-back-<run-id>`. It refuses if you have edited a moved note, or `MEMORY.md`, since the run.

## What the boundary does today

The platform ships the boundary's data contract: the Organization record, the owner key, and the rule that a foreign key resolves only inside its own record's organization, all stated in the entity schema. The portfolio composer applies the organization tier: it serves the organization that owns its portfolio, leaves out and lists what it cannot place, and stops only on data from before your organizations existed ([Which organization a run serves](#which-organization-a-run-serves)). It also composes the organization-level roll-up across the portfolios one organization owns, from the same selection, so the two never disagree. Scheduled tasks follow the per-organization rule because their instructions state it: a test checks the rule's call shape on a fixture, and nothing checks a task you register yourself. The add-organization tool creates Organization records, and your own Person record in each organization ([Runbooks](#runbooks)). The protection generator writes the needle list from the records' `protection` and from the people roster: a roster name it can attribute goes under its organization, and the rest go in the `neutral` block. Check 84 fails when an employer or client organization has no entry or the list is stale. The list's readers are named in [Protection](#protection); among them, the commit hook blocks on every entry. With two or more organizations, the tracker-filing guard also checks a filing bound for an organization's private tracker against the other organizations' entries. A `high` entry is refused at every setting of the guard's mode dial but `off` (`BLOCK-SCOPE-SEG-005`). A `fuzzy` entry follows the dial (`BLOCK-SCOPE-SEG-006`): under `enforce` the filing is refused, and under `warn`, the setting the dial ships at, a would-block is logged and the filing goes through. When the guard cannot place the destination's organization, it scans for every organization's entries (`BLOCK-SCOPE-SEG-006`). If it finds none, it fails closed (`BLOCK-SCOPE-SEG-007`). Both follow the same dial. Check 85 (`tracker-organization-policy`) reports a tracker whose organization binding is not that organization's chain head, names a closed or archived organization, or names one whose policy does not allow the tracker's connector; with two or more organizations, it also reports a tracker bound to none. It is advisory: no finding moves `deploy.sh --check`'s exit code. The migration harness adds a tracker's missing binding and never changes one. A read that prints only the served organization's trackers exists ([Served tracker read](platform-config-reference.md#served-tracker-read)), and nothing calls it yet. The handoff index tool names the one session handoff a session may read, from the live records, and refuses to split a handoff that names another organization's project; a session reads only that file, and only its own organization's corrections beside it, because its instructions say so, and nothing checks that it does. The same holds for an organization's facts: the harness moves the notes you name into its home, but nothing stops a session from saving an organization's fact to memory, or from reading another organization's folder. Apart from these, the composer and the migration harness, the skills that read shared records apply the per-run rule by the text of their instructions — no runtime guard checks that they do — and no guard or check enforces the keying rules or the per-run rule. The migration harness applies the keying rules to the writes it makes, and refuses a key change that would move a record between organizations; nothing stops a hand edit of an owner key. No tool performs a move between organizations yet; until one does, `--rollback <run-id>` is the way to undo a key, so keep a run's copies until you have checked its keys.

## Related

- [The organization-boundary decision record](../core/ADRs/ADR-245-organization-boundary.md)
- [The entity schema](../core/schemas/entity-field-schemas.md) — the Organization record, the owner key and the crossing rule
- [The frontmatter schema](../core/schemas/frontmatter-schema.md) — the shared-page class and its owner key
- [The entity model](../core/disciplines/project-entity-model.md) — the entity roster and the Vendor definition
