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

The shipped cadence is weekly. The operator's own registration decides when it fires.

## How a run is divided

This is class 3 work under the [per-organization fan-out rule](/core/standards/agent-handoff-framework.md) (§ 12). The tool is the dispatcher, and each pass is a separate process.

| Pass | Reads | Serves |
|---|---|---|
| The dispatcher | which organizations are active, and the owner of each file. It opens no file it places, apart from the records and frontmatter that decide placement | no organization |
| One pass per active organization | that organization's files only | that organization |
| One protection pass | the files no active organization owns: a closed organization's, neutral ones, and ones nothing can place | no organization, so it asks for none |

With fewer than two organizations there is nothing to compare. The run says `INERT`, walks nothing and exits 5. It says so only when no other record may be a second organization's. A record that cannot be read, or that looks like an Organization record and was not taken as one, leaves the run not evaluated instead.

## What it reads

- Every file under the projects root, and every folder an Organization record owns, whatever the organization's state. Each file is read once, as text.
- A file that is not text, such as an image or a PDF, or that is very large, is counted as `not-text` and not searched. That does not withhold the result, so read the count beside it.
- An owned folder that is a git repository is read through git: tracked files, and untracked ones git does not ignore.

What it leaves unread is in § Residuals, and every report counts it.

## What counts as a finding

Which entries a file is checked for, and what matches one, is the scan core's rule (`core/deploy/tools/org-scan.py`). The guards ask the same code, so the sweep and the guards never disagree about a name.

| Kind | Where | One finding for |
|---|---|---|
| `crossing` | a file an active or closed organization owns | each entry of another organization, `high` or `fuzzy`, and the line or lines it stands on |
| `neutral-exposure` | a neutral record, such as an initiative or a shared page | each organization whose `high` entry the record carries |
| `mixed` | a file nothing places, or one that cannot be placed | the file, when `high` entries of two or more organizations stand in it |

An entry that is not reported in the last two kinds of file is counted instead. A file that cannot be placed is also a configuration row, because the records need a key.

## Reading a report

No row holds a path, a matched word or an organization's id. A partition is `p-` and a finding is `f-`, each followed by a keyed digest. The tool's header states every row's fields.

| Row | Read it as |
|---|---|
| `SCOPE` | whether the run was evaluated, and how many organizations it compared |
| `DENOM` | the files walked, and where each one went. `scanned` were read as text, and `not-text` were not |
| `CONTROL` | `PASS` when every pass first found a planted entry and left a clean line alone. On `FAIL`, believe nothing else in the report |
| `PARTITION` | the files read for one organization, and its new and accepted findings. `NOT-EVALUATED` with `zero-files` means the organization has no file where the sweep looks. That is not a clean result |
| `FINDING` | something to look at |
| `CONFIG` | files no organization can be shown to own. Give the record a key |
| `ACCESS` | how many times a finding was shown or accepted, and how many accepted findings no such act recorded |
| `RESIDUAL` | what a run leaves unread by design |
| `NOT-EVALUATED` | what this run could not read or finish, with the reason. Only what is no longer there counts as gone: any other failure to look at, list, open or read something is a row here. `list-untagged` means the protection list does not say whose entry is whose. `dispatcher-stop` means the organizations could not be settled, so nothing was walked. `organization-records` beside partitions means the run went on, but a record may be one more organization's. For both, check the Organization records |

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

**Showing and accepting are the operator's acts, in their own terminal.** `--show <f-id>` prints the file and the line. `--accept <f-id>` and `--accept-current` record an acceptance. An agent runs none of them: the write guard refuses the command (`BLOCK-ORG-WRITE-012`), and the tool refuses inside an agent session or without a terminal. The agent hands the operator the command instead. Each act the tool allows is written to an access journal first, with the names of the processes that started it.

**What an acceptance covers.** One organization, one file, one entry and the text of its line. Moving the line inside the file changes nothing. Editing the line raises the finding again. For a neutral record it covers one organization's entries in that record, so accepting it means the record is shared with that organization; a second organization's entry is a new finding.

**Closing a project raises nothing again,** because the `Archive/` folder is left out of the path an acceptance covers. A new Organization record that supersedes the owner does raise the accepted findings again: the owner has changed, so the decision is the operator's to make once more.

**A real crossing is fixed, not accepted,** by moving or rewording the text in the record. A false match, where the text is an ordinary word and not the other organization's content, is accepted.

## Per-organization state

The accepted findings are the only state a run keeps. There is one file per partition, so one per organization, in `${XDG_STATE_HOME:-$HOME/.local/state}/pmo-platform/organization-sweep/` (the [placement standard](/core/standards/instance-data-placement-standard.md)'s row for this surface). The same folder holds the key for the digests and the access journal. The installer and the update create it. Without it a run still reports, but nothing can be accepted, and its ids change on every run.

A pass reads only its own partition's file.

## When the operator reviews it

At each warn-log review, and at each release's Stage 13 close:

1. Read the `FINDING` and `CONFIG` rows, and act on each.
2. Read the file counts of each `PARTITION`. One that dropped to a few files means the sweep stopped looking there.
3. Read the `RESIDUAL` and `NOT-EVALUATED` rows against the list below.
4. Read the access journal, `access.log`. Each line should be an act the operator remembers, started from a terminal program and not from an agent.

The steps, with the commands, are in [`docs/organizations.md`](/docs/organizations.md) § Catching crossings. Whether Check 86 moves from a warning to a failure is the operator's decision, on the evidence the [gate-efficacy standard](/core/standards/gate-efficacy-standard.md) lists in its flip-decision row.

## Residuals

What the sweep does not see, and what shows it.

| # | Residual | Monitor |
|---|---|---|
| 1 | The operator's configuration and the agent memory store, both outside the workspace | every report names them on a `RESIDUAL` row, read at each review |
| 2 | Entries that are counted and not reported: a `fuzzy` entry outside an organization's own files, and one organization's entries in a file nothing places, the program-wide corrections file among them | `fuzzy=` and `single=` on the neutral and unplaceable partitions |
| 3 | What the walk leaves unread: a symlink's target, a git-ignored file in an organization's own repository, the platform's working trees and state folders, a root outside the workspace, and the content of a file that is not text | each has its own count on a `RESIDUAL`, `DENOM` or `NOT-EVALUATED` row |
| 4 | An agent path neither gate on showing and accepting sees: a spelling the hook cannot read together with removal of the agent-session marker, or the terminal-panel tool under a new name | the process names on each journal line, and the `ACCESS` row |
| 5 | An acceptance written into a file by hand | `unjournaled=` on the `ACCESS` row, which Check 86 warns on. It does not catch one that also forges a journal line |
