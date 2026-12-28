---
title: "ADR-253 — A write is checked against the other organizations' protection entries before it lands"
status: Accepted — operator-ratified on 2026-12-28, after the cross-organization-writes-are-caught release had closed with the record held at Proposed; never inferred from milestone closure
date: 2026-12-21
release: cross-organization-writes-are-caught
deciders: "Workspace owner (Stage 4 plan gate; Collective Review scope lock and plan amendments) + Stage 5 Solutioning spoke (design and addendum) + independent adversarial design reviews + Stage 6 Engineering spoke (authorship)"
tags: [architecture, hooks, organization, confidentiality, partition, write-guard, reversibility-cheap]
supersedes: none
source_observations:
  - "Before this record, one hook compared content with another organization's protection entries, and it read filings to a tracker only. A file write into an organization's record was compared with nothing."
  - "Before this record, the rule that only the migration harness writes an owner key, and that only the operator applies it to live data, was text. No control refused an agent's edit of the key or an agent's apply."
  - "The filing guard held its own bash copy of the entry list's grammar, the placement logic and the shared-entry rule, so a second guard and a sweep would each have added another copy."
  - "Measured on the authoring machine at Stage 5, starting Python cost about 37 ms and one resolver call about 170 to 190 ms, so a design that called the resolver once per organization grew with the number of organizations."
---

# ADR-253 — A write is checked against the other organizations' protection entries before it lands

## Status

**Accepted** — operator-ratified on 2026-12-28, in one answer that named ADR-172, ADR-245 and ADR-253 and what each decides. The `cross-organization-writes-are-caught` release, which authored this record as `Proposed`, closed with it on hold, because the founding organization-boundary record (ADR-245), which this record extends, had to read Accepted first. ADR-245 was ratified in the same decision round. The ratification is recorded in this file's frontmatter `status:` field and is never inferred from milestone closure.

**Numbering provenance.** The number is the next free one `release/tools/renumber-adr.py --detect` reported immediately before this file was created. A branch claim is detection-only: the number binds at the Stage-12 claim, which renumbers this record if the mainline claimed the number first. Citations elsewhere in the release used this record's slug token until its last sync with the mainline.

**Numbering provenance — `252 → 253`.** Held **ADR-252** branch-local; renumbered to **ADR-253** at merge time by `release/tools/renumber-adr.py`, because the mainline already claimed 252. In-release citations that read "ADR-252" denote this record.

## Context

ADR-245 made the owning organization the partition for shared records, and its item 8 decided that a write guard enforces it: the write layer is the boundary, and reads stay open. This record settles how that guard works, where item 8 left a choice, and one clause of item 8 it changes.

Five forces shape it:

- **Three readers need the same answer.** The new guard, the tracker-filing guard and the at-rest sweep must agree on which entries count against a destination. A copy in each would drift, and drift in a security control is silent.
- **A hook runs on every write.** An install with no organization must not pay for the comparison, and the cost must not grow with the number of organizations.
- **The agent can set anything the guard can read.** A marker that says "this is the migration harness" could be set by an agent too.
- **Records already exist without owner keys.** An operator who adds a second organization has a backlog to key. Refusing every write into those records would stop work on the day the boundary starts.
- **Prose did not hold.** The rule that an agent never applies the harness to live data was written in three places and enforced in none.

## Decision

**A file write is compared with the protection entries of every organization except the one that owns its destination, before it lands. The fields that decide ownership can be changed only by the tools that own them, and only the operator applies those tools to live data.** The guard is `core/hooks/block-org-write-guard.sh`; its rule registry is its shard under `core/rules/bypass-mode-readiness/`.

1. **One scan core.** `core/deploy/tools/org-scan.py` owns the entry list's header grammar, the set of entries that count against a destination, the shared-entry rule and the matching. `core/hooks/lib/org-scan.sh` holds the two answers that need no Python (how many organizations there may be, read from the record files, their keys and the list's headers, and the call itself), and a parity suite holds its reading equal to the core's. Both guards call the core and the sweep imports it. No hook decides what an entry matches, and the filing guard asks the core at every tracker, private or public. At a public one its own line scan runs first and refuses on its own.
2. **One process per evaluated write.** The core places the destination, reads the list and matches in a single process, whatever the number of organizations. An install that shows no organization starts none for an ordinary write.
3. **What the write introduces only.** The guard rebuilds the text the file will hold and matches over it, so a new line is read beside its real neighbours. An entry counts when at least one of the lines it sits on is new. An entry matches when its words appear in order with only whitespace between them, at most one line break included, so a name wrapped onto the next line is caught. The first and last words may be part of a longer word. A blank line, a new list item or a new heading separates the words. The names of the files and folders a write creates count as well, by the same matching, a run of hyphens, underscores, dots or spaces read as one space, and the dots of an entry such as a domain kept. What a file already carries is the sweep's subject. This is the line between the write-time control and the at-rest control.
4. **The owner key has no runtime exception.** Any write that adds, changes or clears `owner_org_id` is refused. The harness is the only writer by construction, because its file writes are not tool calls the guard sees. There is no marker, environment variable or allowlist entry that says "this is the harness".
5. **An Organization record's whole frontmatter belongs to its tools.** Creating one, turning another record into one, or changing any of its fields is refused at every organization count, zero included. The text below the frontmatter stays open.
6. **A project does not change organization through a field edit.** A `portfolio_id` change that changes the project's organization is refused, because ADR-245 item 6 makes that move two acts. A change between two portfolios of one organization is allowed.
7. **An operator act is refused to an agent, from any channel the guard is registered on.** A command that applies the migration harness or the add-organization tool to the live projects folder, or to a root the command text does not settle, is refused, from the shell and from the terminal panel. So is one that applies the harness to the live operator config folder or the live memory store. An applied rollback is refused on any folder, because it restores every folder its run changed. Previews and other applies on scratch copies are open. The rule reads the command's text and does not try to tell a mention from a run, so a commit message or a search that names the tool and spells the option is judged like a run of it, and is refused where the run would be. The acts are a table with one line per act, so a later tool adds a line and not a mechanism.
8. **Missing ownership: a create is refused, an existing record is on the dial.** At two or more organizations, creating a Person, System, Vendor, Portfolio or shared page with no owner is refused. A write into an existing record with no owner follows the mode dial. **This amends ADR-245 item 8 for existing records with no owner only:** item 8 says the guard fails closed on an unkeyed shared destination, and for an existing one it now does so when the dial reads `enforce`. Item 8 stands unchanged for creates.
9. **Two tiers and a dial of the guard's own.** The class is security / floor. The rules a verified fact decides (a key edit, a closed or archived organization, a high-confidence entry, an unowned create, an Organization record, a project move, an operator act) always refuse. The rules that rest on a fuzzy entry, on missing ownership or on a destination nothing can place follow `.org-write-guard-mode`, which ships at `warn`. The guard does not read the shared mode file, because promoting that file promotes unrelated hooks with it. Each flip follows the warn-log review ADR-245 item 12 requires.
10. **A rule starts at the organization count that gives it meaning.** The comparison rules start at two. The key edit starts at one, where the first key is written. Organization records and operator acts are guarded at zero, because the first Organization record is itself such an act. A count that cannot be read is treated as two, and so is a count of one beside the id of an organization no record accounts for: the signs are compared by the organizations they name, never by how many each names.
11. **Scope is the session or the destination.** A file write is evaluated when either the working directory or the destination is inside the workspace. The operator-act rule takes its scope from the folders the command itself names.
12. **Failure is a finding.** A scan core that is missing, fails or answers badly is a would-block at `warn` and a refusal at `enforce`, never a silent pass. The rules that need it degrade to that row together, the always tier included; the operator-act rule needs none of it. A protection list that cannot be used in full is the same finding when the rest of it shows no hit.
13. **Nothing the guard writes identifies an organization.** A message or a log row carries a rule, a reason and a cause from a fixed vocabulary, and a digest, which is left out when the evidence is a path that carries an entry.
14. **What it does not see is stated, with a monitor for each.** The hook's header and the shard carry the residuals: the ones ADR-245 item 8 names, and those this design adds.

## Alternatives Considered

**For the scan core:**

- **A bash library both guards source.** Rejected. It would call the resolver once per organization on every write, and the sweep would have to shell out for each one.
- **A Python module with each hook's own bash around it.** Rejected in favour of the chosen form, which adds the small library so that both hooks count organizations and call the core the same way.
- **A copy in each reader.** Rejected. Three copies of a security rule drift.

**For where the guard lives:**

- **Extend the tracker-filing guard to file writes.** Rejected. It would put two subjects under one mode file, so neither could be promoted on its own evidence.
- **Put the operator-act rule in the destructive-command hook.** Rejected. That hook judges a script by its path, not by its options, and the rule would sit apart from the key-edit rule it completes.

**For recognizing the harness:** a marker, an environment variable or an allowlist entry. Rejected. Anything the guard can read, the agent can set.

**For records with no owner:**

- **Fail closed on every one, as item 8 reads.** Rejected. It stops ordinary work on the whole keying backlog the day a second organization is added, and pushes the operator to turn the guard off.
- **Admit and report every one, creates included.** Rejected. Each admitted create grows the backlog the keying step exists to drain.

**For the operator-act rule:** a list of permitted options. Rejected. The add-organization tool has no preview option, only the absence of `--apply`, so a permitted list would refuse every preview.

**For what to scan:** the whole file after the edit. Rejected. One entry already in a file would block every later edit of it, whoever wrote the entry.

## Consequences

**Positive:**

- A name that belongs to one organization is caught before it reaches another's record, not at the next sweep.
- The guard, the filing guard and the sweep give one answer, and a fixture that runs all readers on the same data fails when they differ.
- Ownership changes only through a tool that previews, journals, verifies and rolls back.
- An install with no organization or one starts no Python for an ordinary write.

**Negative:**

- Every file write and every shell command waits for the guard's shell half, on an install with no organization too. At two or more organizations every write inside the workspace also waits for one Python process.
- An agent can no longer key a record, edit an Organization record, apply the harness or apply a rollback for the operator. Those steps are handed over.
- An operator's own hand edit is outside every tool event, so it is neither refused nor journaled.
- At the shipped `warn`, a fuzzy entry, an unowned existing record and an unplaceable destination are logged and allowed. The log has value only if it is read, so the review and its cadence ship with the guard in `docs/organizations.md`.
- A shell write is not seen. The sweep is its monitor.
- An apply on a scratch folder whose path the command text does not settle is refused, and has to be spelled as a literal folder outside the projects folder.

## Reversibility

**CHEAP · Confidence HIGH.** The guard's mode file set to `off` stops every rule at once. Removing its registrations removes it from the session, and reverting the commits restores the filing guard's own scan. The guard writes no record, so nothing has to be migrated back.

## Related ADRs

- ADR-245 — extended: item 8's write guard is built here, items 1, 2 and 6 gain a runtime control, and item 12's review ships with the guard. Item 8 is amended for existing records with no owner only.
- ADR-130 — the dependency-guard posture the guard follows as a mode-capable hook: deny at `enforce`, degrade with a notice at `warn` and `off`, judged on a mode read before the helper is sourced.
- ADR-030 — the registry shard and its generated index.
- ADR-181 — in-release citations use this record's slug token until the Stage-12 claim.
