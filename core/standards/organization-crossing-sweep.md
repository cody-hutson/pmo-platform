---
title: Organization-Crossing Sweep
purpose: The routine that reads files already on disk and reports where one organization's protected names stand in another organization's records — what it reads, what counts as a finding, how a finding is accepted, and what it does not see.
type: standard
status: ACTIVE
automation_id: [organization-crossing-sweep]
consumers: "core/automations/registry.md (the `organization-crossing-sweep` row that declares this routine); core/deploy/tools/sweep-organization-crossings.py (the tool that runs it); core/deploy/deploy.sh Check 86 (the same tool at deploy time); docs/organizations.md § Catching crossings (the operator's procedure)"
composes_with: [agent-handoff-framework.md, instance-data-placement-standard.md, gate-efficacy-standard.md]
reversibility: CHEAP / Confidence HIGH — a revert removes the routine and its check; the accepted findings stay in their folder, unread
---
<!-- reference-durability: allow-link -->

# Organization-Crossing Sweep

A crossing is one organization's private content standing in another organization's records. The [write guard](/core/hooks/block-org-write-guard.sh) stops an agent from writing one. This routine finds the ones already on disk: from a shell write, from an editor, or from before the guard existed.

One tool does the work, `core/deploy/tools/sweep-organization-crossings.py`. It runs in two places: on a schedule, as the routine this page is the entry point for, and in `deploy.sh --check`, as Check 86. It changes no record.

## The scheduled run

The run starts one command and nothing else:

```bash
python3 core/deploy/tools/sweep-organization-crossings.py --root <projects root> --workspace-root <workspace root>
```

Its report is the run summary, posted as printed. The agent that starts it opens none of the files the report counts, and does not try to work out which file a finding is in: showing and accepting a finding are the operator's acts (§ Accepting a finding).

The shipped cadence is weekly. The operator's own registration decides when it fires, and nothing runs until the routine is registered with the operator's scheduler.

## How a run is divided

This is class 3 work under the [per-organization fan-out rule](/core/standards/agent-handoff-framework.md) (§ 12). The tool is the dispatcher, and each pass is a separate process.

| Pass | Reads | Serves |
|---|---|---|
| The dispatcher | which organizations are active, and the owner of each file. It opens no file it places, apart from the records and frontmatter that decide placement | no organization |
| One pass per active organization | that organization's files only | that organization |
| One protection pass | the files no active organization owns: a closed organization's, neutral ones, and ones nothing can place | no organization, so it asks for none |

With fewer than two organizations there is nothing to compare. The run says `INERT`, walks nothing and exits 5. It says so only when nothing shows a second organization.

Whether something does is the scan core's answer (`several_organizations` in `core/deploy/tools/org-scan.py`), and the guards act on the same one: the records, the headers of the protection list, and each `organization_id` or `owner_org_id` on a page in a record's place, compared by id. An organization and the one it replaced are one. When a header or a page names an organization that has no record, the number is unknown, and the run is not evaluated.

Which files may be a record is not the sweep's to decide either. The record reader's one rule is the [write-back contract](/core/standards/portfolio-writeback-contract.md)'s (§ 8.1): an empty tracker file or a note with text is nothing, and beside another record a damaged one stops the run, not evaluated, before any file is placed. The sweep adds one case the reader passes over: a file in a record's place that cannot be read, whatever it is called, because a record is found by its type and not by its name.

## What it reads

- Every file under the projects root, and every folder an Organization record owns, whatever the organization's state. Each file is read once, as text.
- The name of each of those files, and of each folder above it, down from the outermost of those folders that holds it.
- A file that is not text, such as an image, a PDF or an Office file, or that is very large, is counted as `not-text`. Its name is read and its inside is not. That does not withhold the result, so read the count beside it.
- A copy the migration harness made before it wrote a file, `.<name>.pre-migration-<run-id>`, is read like any other file. It counts with the file it was made of when that file stands beside it and has a place itself, because the key a run writes is in the file and not in the copy. Any other copy is placed on its own.
- An owned folder that is a git repository is read through git: tracked files, and untracked ones git does not ignore.

What it leaves unread is in § Residuals, and every report counts it.

## What counts as a finding

Which entries a file is checked for, and what matches one, is the scan core's rule (`core/deploy/tools/org-scan.py`). The guards ask the same code, so the sweep and the guards never disagree about an entry. In the name of a file or a folder a run of hyphens, underscores, dots or spaces is one space, and a capital letter separates nothing. An entry with a dot between two letters or digits, such as a domain, is looked for with its dots. An accented letter is one letter, however the text or the list stores it.

| Kind | Where | One finding for |
|---|---|---|
| `crossing` | a file an active or closed organization owns, or a name there | each entry of another organization, `high` or `fuzzy`, and the line or lines it stands on, or the name |
| `neutral-exposure` | a neutral record, such as an initiative or a shared page, or a name there | each organization whose `high` entry the record, or the name, carries |
| `mixed` | a file nothing places, or one that cannot be placed, or a name there | the file, or the name, when `high` entries of two or more organizations stand in it |

**A name is judged on its own, as a line of the same partition is.** A file's text, its name and each folder above it are separate findings. A folder is judged once in each partition that has a file under it, however many files that is, so a folder with files of two organizations is checked for each one's entries apart. Among the files no organization owns, a folder counts as a record when a record is under it.

A `FINDING` row does not say whether a line or a name carries the entry. `--show` does.

An entry that is not reported in the last two kinds of place is counted instead. A file that cannot be placed is also a configuration row, because the records need a key.

## Reading a report

No row holds a path, a matched word or an organization's id. A partition is `p-` and a finding is `f-`, each followed by a keyed digest. The tool's header states every row's fields.

| Row | Read it as |
|---|---|
| `SCOPE` | whether the run was evaluated, and how many organizations it compared |
| `DENOM` | the files walked, and where each one went. `scanned` were read as text, and `not-text` were not |
| `CONTROL` | `PASS` when every pass first found a planted entry and left a clean line alone. On `FAIL`, believe nothing else in the report |
| `PARTITION` | the files read for one organization, and its new and accepted findings. `NOT-EVALUATED` is not a clean result. With `zero-files`, the run counted no file for the organization, not even its own record, as when the run stopped early or the record is a link. An organization that nothing is keyed to reads `EVALUATED` instead, with a count of only its own record, any Person record in it and the harness's copies of those. With `empty-scan-set`, there was no entry to look for in the files and there should have been: add an entry to the record of the organization that has none of its own, or the `relationship` when the record does not give it, and generate the list again. With `spoke-stopped`, the process that reads that part gave no result, or printed a row outside this set, so nothing it said was used. When a row whose reason starts with `list-` stands beside it, that is why, and that row comes first. Otherwise run the sweep again. `EVALUATED` with `no-entries` is clean: every other organization is the operator's own (`self`), which needs no entry and has none, so nothing was missing. The files are read and counted all the same, and the `OK` line of Check 86 says how many organizations that was |
| `FINDING` | something to look at |
| `CONFIG` | files no organization can be shown to own. Give the record a key. A harness copy whose file is gone, and a record a rollback set aside, count here too: delete it once the run will not be undone |
| `ACCESS` | how many times a finding was shown or accepted, and how many accepted findings no such act recorded |
| `RESIDUAL` | what a run leaves unread by design. `owned-path-absent` counts the folders an Organization record lists that are not there, and `special-file` the entries that are neither a file nor a folder |
| `NOT-EVALUATED` | what this run could not read or finish, with the reason. Only what is no longer there counts as gone: any other failure to look at, list, open or read something is a row here. `list-absent` means the workspace has no protection list. The sweep reads the workspace's own list, whatever `PMO_LOCALIZED_NEEDLES` names, so pointing that variable at another list neither replaces it nor makes up for a missing one. `list-untagged` means the protection list does not say whose entry is whose, or holds no organization's entry. `list-malformed` means a header line of the list is not well formed, so entries may be missing from the search. The well-formed blocks are searched all the same, and a finding in them is reported. `dispatcher-stop` and `organization-records` mean the organizations could not be settled, so nothing was searched: a record is damaged or cannot be read, or the list or a page names an organization that has no record. Check the Organization records |

| Exit | Meaning |
|---|---|
| 0 | every file it reads as text was read, and nothing new was found. `not-text` counts the files it did not read as text |
| 1 | new findings |
| 2 or 3 | the run broke, or something it needs is missing or cannot be read |
| 4 | some part was not evaluated. This is never a clean result |
| 5 | inert |

A run stops itself at its time budget, whether it is listing folders or reading files, and reports what it did not reach as `NOT-EVALUATED`.

## Accepting a finding

Some findings are right as they stand: an initiative that names both organizations it serves, for one. The operator accepts those, and later runs count them without reporting them.

**Two generated files are expected here.** The handoff index, `_config/SESSION_STATE.md`, and the migration harness's journal, `_config/.migration-harness-journal.jsonl`, name organizations by id, and the index gives each one's home folder. Where two or more organizations have a `high` entry that is also such an id or folder name, as a one-word name can be, each file is a `mixed` finding. It is accepted once: the tools may write the file again, and it comes back only when the organizations found in it change.

**Showing and accepting are the operator's acts, in their own terminal.** `--show <f-id>` prints the file and the line, or the path down to the name that carries the entry. `--accept <f-id>` and `--accept-current` record an acceptance. An agent runs none of them: the write guard refuses the command, and any command that only mentions it (`BLOCK-ORG-WRITE-012`), and the tool refuses inside an agent session or without a terminal. The agent hands the operator the command instead. Each act the tool allows is written to an access journal first, with the names of the processes that started it.

**What an acceptance covers.** For a `crossing`: one organization, one file, one entry and the text of its line. Moving the line inside the file changes nothing. Editing the line raises the finding again.

For a `neutral-exposure` it covers one organization's entries in that record, whatever the lines say, so accepting it means the record is shared with that organization. Editing a line, or adding one with that organization's entry, raises nothing. A second organization's entry is a new finding.

For a `mixed` finding it covers the file and the organizations found in it, whatever the lines say. Editing a line raises nothing. Any other set of organizations is a new finding.

Each of these is held by the file's path. Renaming or moving the file, or a folder above it, raises the finding again.

For a name, an acceptance covers the path down to that name in place of the text, with the organizations as above, and nothing about what the file or folder holds. Renaming the file or folder ends the finding. Under a new name that still carries the entry it is a new one.

**Closing a project raises nothing again,** because the `Archive/` folder is left out of the path an acceptance covers. A new Organization record that supersedes the owner, or an organization a `neutral-exposure` or `mixed` finding is about, does raise the accepted findings again: the organization has changed, so the decision is the operator's to make once more.

**A real crossing is fixed, not accepted,** by moving or rewording the text in the record, or by renaming the file or folder. A false match, where the text is an ordinary word and not the other organization's content, is accepted.

## Per-organization state

The accepted findings are the only state a run keeps. There is one file per partition, so one per organization, in `${XDG_STATE_HOME:-$HOME/.local/state}/pmo-platform/organization-sweep/` (the [placement standard](/core/standards/instance-data-placement-standard.md)'s row for this surface). The same folder holds the key for the digests and the access journal. The installer and the update create it. Without it a run still reports, but nothing can be accepted, and its ids change on every run.

A pass reads only its own partition's file.

## When the operator reviews it

At each warn-log review, and at each release's Stage 13 close:

1. Read the `FINDING` and `CONFIG` rows, and act on each.
2. Read the file counts of each `PARTITION`. One that dropped to a few files means the sweep stopped looking there. One of 1 or 2, or one more for each copy the harness left of those files, is an organization with nothing keyed to it but its own records.
3. Read the `RESIDUAL` and `NOT-EVALUATED` rows against the list below.
4. Read the access journal, `access.log`. Each line should be an act the operator remembers, started from a terminal program and not from an agent.

The steps, with the commands, are in [`docs/organizations.md`](/docs/organizations.md) § Catching crossings. Whether Check 86 moves from a warning to a failure is the operator's decision, on the evidence the [gate-efficacy standard](/core/standards/gate-efficacy-standard.md) lists in its flip-decision row.

## Residuals

What the sweep does not see, and what shows it.

| # | Residual | Monitor |
|---|---|---|
| 1 | The operator's configuration and the agent memory store, both outside the workspace | every report names them on a `RESIDUAL` row, read at each review |
| 2 | Entries that are counted and not reported: a `fuzzy` entry outside an organization's own files, and one organization's entries in a file nothing places, the program-wide corrections file among them, or in a name there | `fuzzy=` and `single=` on the neutral and unplaceable partitions |
| 3 | What the walk leaves unread: a symlink's target, a git-ignored file in an organization's own repository, the platform's working trees and state folders, a root outside the workspace, and the content of a file that is not text | each has its own count on a `RESIDUAL`, `DENOM` or `NOT-EVALUATED` row |
| 4 | An agent path neither gate on showing and accepting sees: a spelling the hook cannot read together with removal of the agent-session marker, or the terminal-panel tool under a new name | the process names on each journal line, and the `ACCESS` row |
| 5 | An acceptance written into a file by hand | `unjournaled=` on the `ACCESS` row, which Check 86 warns on. It does not catch one that also forges a journal line |
