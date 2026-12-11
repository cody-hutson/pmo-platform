---
title: Analysis-Workspace Standard
purpose: Defines the in-repo git-ignored analysis workspace for read-once platform analysis (audits, reviews, gap analyses) — folder + frontmatter schema + sunset rule + the egress boundary governing what corpus content may cross onto a public issue/PR surface — so analysis stays operator working material, never shipped corpus.
type: standard
status: ACTIVE
reversibility: CHEAP / Confidence HIGH
consumers: CLAUDE.md §Governance File Map (Program-scoped analysis row); operators and agents creating audit/review/gap-analysis artifacts; the analysis-folder convention cited across the disciplines; the release hub's spoke launch and return (the release-hub skill's spoke-launch reference)
---
# Analysis-Workspace Standard

## Purpose

Read-once analysis — release analysis, backlog analysis, audits, reviews, gap analyses
about the platform itself — is **operator working material, not shipped platform
content**. It must not be committed to the repo, yet agents and operators need a
**known, in-repo location** to store and reference it without re-deciding placement
each time.

This standard defines that location, the artifact **frontmatter**, and the **sunset
rule** that prevents unbounded accumulation. It is the tracked *framework* for the
git-ignored `analysis/` workspace. The workspace is a registered in-repo home of the
working-state class: its placement, its admission rule and its protection are set by the
instance-data placement standard (`core/standards/instance-data-placement-standard.md`),
which codifies once the folder-plus-README-tracked idiom this folder shares with the
roadmaps home.

## 1. Location & mechanics

| Aspect | Rule |
|---|---|
| **Path** | The repo-root `analysis/` folder. Cross-cutting working material owned by no single module → sited at the root, parallel to the git-ignored `audit-output/` working dir. |
| **Placement** | A registered in-repo working-state home that applies the folder-plus-README-tracked idiom of the instance-data placement standard (`core/standards/instance-data-placement-standard.md`). For this home: `analysis/README.md` is the only tracked file; every `<name>-YYYY-MM-DD/` subfolder is git-ignored by the `/analysis/*` and `!/analysis/README.md` pair; and the folder ships on clone, so no install or resolver step creates it. Operator-written analysis never enters git history. |
| **Write path** | A session whose file tools reach the main checkout — a main session, or a spawned spoke launched without worktree isolation — writes a dated subfolder of the main checkout's workspace, `analysis/<sub>/…`, with the file-write tools (`Write`/`Edit`) or the shell, and **no hook bypass**. `BLOCK-DESTRUCTIVE-019` admits that shape from any working directory, as the registered-homes carve-out in `core/rules/git-workflow.md` § Primary Checkout Discipline states. The carve-out is enforced on the file-write channel; inside the workspace, in that exact shape, a write is permitted on any channel for a session whose file tools reach the main checkout, and the shell channel carries no guard. That is the platform's permission, and a guard of the harness narrows it for every spawned spoke: it refuses an Agent-tool subagent's file-tool write of a report file, such as a folder's `SUMMARY.md`, whatever the spoke's launch shape. So a spawned spoke that runs an audit mode writes its folder on no channel, in either shape: it returns the folder's files as text, and the main session that launched it writes them (§ 1.1, Spoke-run analysis). A write that any control refused is never re-attempted through the shell. The tracked `analysis/README.md` is **not** admitted and is edited from a worktree like any other tracked file. |

**Scope boundary.** This workspace is for analysis **about the platform/repo** (release,
backlog, platform audits/reviews/gap analyses). It is **not** for:

- **Project** analysis → lives with the project (the Operations domain, `projects/`).
- **Operator personal / cross-cutting** analysis unrelated to the repo → the operator-local
  personal analysis space (outside the repo entirely; an operator-instance location, never tracked).

Both exclusions are the placement standard's admission test applied to this home: a
repository's in-repo homes admit only content about that repository.

### 1.1 Spoke-run analysis

A spawned spoke that runs an audit mode writes its dated folder on no channel, in either
launch shape. A guard of the harness, outside the platform, refuses an Agent-tool subagent's
file-tool write of a report file, a folder's `SUMMARY.md` among them, whether the spoke runs in
its own worktree or shares the launching session's working tree; its refusal asks the subagent
to return its findings as text. That guard is a control, and its refusal attaches to the action
rather than to the tool, so the spoke never reaches the same write through the shell, before a
refusal or after one. The spoke returns the folder's files as text instead, and the main session
that launched it, whose file tools reach the main checkout, writes them at the workspace.

| Step | Who | What |
|---|---|---|
| Return | The spoke | Its final message to the launching session carries every file of the folder: each file's path relative to the folder, then that file's full content. Its public output comment carries none of that content (§ 6); it carries only the `Analysis output:` line below |
| Write | The launching main session | Writes each returned file at `<OPERATOR_INSTANCE_ANALYSIS_PATH>/<name>-YYYY-MM-DD/<its relative path>` with the file-write tools, in the routing turn the spoke returns in, then confirms the folder by its listing, its file count against the count the spoke reported, and `git check-ignore` on its `SUMMARY.md` |
| Hand-off | The operator | Receives, as a one-line copy command, any file the launching session cannot write in one write and any write a control refused. The launching session never writes such a file through the shell: a write that any control refused is never re-attempted through the shell |

**Which shape an audit run takes.** The shape is decided by the run's tracked change alone; the
folder's placement does not depend on it. A run that changes no tracked file is launched
without isolation. A run that also changes a tracked file is launched with isolation, as its
stage requires: an audit mode that overwrites its committed summary, or a content-modifying
stage that runs an audit. An isolated worktree that holds a tracked change is kept when the
spoke returns, so the change survives until it is committed or carried onto the release branch.

**What protects the returned files until they are written.** They exist only in the spoke's
final message, which the launching session holds, and nothing else carries a copy. A release
hub that launches an audit spoke records the write as an action item before the launch, and
writes the folder in the same routing turn as the return; the item blocks the release's close
until it is resolved. A hub cut off before that write, whose resumed session no longer holds the
spoke's final message, has nothing to write from: the item stays open and goes to the operator.
The steps are in the release-hub skill's spoke-launch reference, § Audit output.

**A folder left in a worktree.** A dated folder in a spoke's own `analysis/` is what a run left
there with no brief, or against one: as much of the folder as the harness let through. It is
git-ignored there. The release tooling's orphan-state sweep never removes a worktree that holds
git-ignored files, and a hand-run `git worktree remove` deletes them without `--force`, so a
manual sweep checks for them first, as the git-workflow rule's sweep-deletion safety requires.

**What the spoke reports.** Every spoke briefed to run an audit mode ends its output with one
line, whether or not its run produced a folder:

- `Analysis output: returned (<N> files)`
- `Analysis output: none — <reason>`

**Counting runs.** A count of dated folders at the workspace sees every run whose returned
folder the launching session wrote. For the runs a release hub launched with the audit-output
clause, a run whose folder is not yet written is counted by its open action item in the
launching hub's run folder, so the workspace count plus those open items is the whole
population of briefed runs. A run no brief predicted has no item until the hub finds its
folder: at each spoke's return, and before the release close's orphan-state sweep, the hub
lists the `analysis/` of every worktree its own spokes ran in, and a dated folder found there
opens an item and is written at the workspace. A run no brief predicted whose writes the guard
refused leaves no folder in any tree, and no count sees it. A count taken inside a worktree's
own `analysis/` is not a count of runs.

## 2. Folder convention

Each analysis is one **dated subfolder**: `<name>-YYYY-MM-DD/` (e.g.
`tree-audit-2026-04-18/`, `milestone-194-readiness-prework-2026-06-27/`). Expected
contents: a top-level `SUMMARY.md`; optional `_templates/` / `_scores/` / `_cache/` /
`evidence/` support folders; an optional `issue-drafts/` folder with `NNN-kebab-name.md`
files ready for `gh issue create`. Dating + naming keeps multiple analyses separable and
**links each to the work item it serves** (name the folder for the milestone/issue where
useful).

If an analysis produces a `recommendations.md`, each recommendation carries a per-rec
status badge per `core/standards/audit-recommendation-status-badges.md`
so shipped recommendations stop reading as open scope. That standard governs
*recommendation status*; this one governs *artifact lifecycle* (the sunset rule, §4).

## 3. Frontmatter

Every analysis artifact (at minimum its `SUMMARY.md`) carries:

```yaml
---
analysis_type: release | backlog | audit | review | gap-analysis | research | design | ...   # open enum
work_item: "<#issue | milestone-NNN | epic #NNN>"   # the work item this analysis serves — REQUIRED
created: YYYY-MM-DD
sunset: YYYY-MM-DD          # the date this artifact goes stale (see §4)
status: active | stale | archived          # set per §4 (active until sunset; then stale)
---
```

| Field | Required | Meaning |
|---|---|---|
| `analysis_type` | ✅ | The kind of analysis. **Open enum** — common values are `release` / `backlog` / `audit` / `review` / `gap-analysis` / `research` / `design`; add a lowercase-kebab type when none fits (validate shape, not a closed set — mirrors the `delivery_approach` / `work_item_type` / `deliverable_type` openness). |
| `work_item` | ✅ | The linked work item (issue / milestone / epic). **Analysis is linked to its work item** — this is the back-reference that lets a reader find why the analysis exists and whether it is still live. |
| `created` | ✅ | Authoring date (YYYY-MM-DD). |
| `sunset` | ✅ | The staleness date (§4). |
| `status` | ✅ | `active` → `stale` → `archived`. These values are **analysis-artifact-scoped** — they are field values in this frontmatter, not the cross-machine state vocabularies catalogued in `core/standards/lifecycle-states-canonical.md` (which excludes YAML field-value contexts from its collision rule). |

## 4. Sunset rule (anti-buildup)

Analysis accumulates silently — old audits read as current, and the workspace becomes a
drift surface. The sunset rule bounds it:

1. **Set `sunset` at authoring.** Default: **`created + 90 days`**, OR **`work_item`
   close + 30 days**, whichever is **first**. (An analysis whose work item ships is stale
   30 days later; one whose work item lingers is stale at 90 days regardless.) An operator
   may set an explicit later `sunset` with a one-line reason in the artifact.
2. **Past `sunset` → `status: stale`.** `status` is operator-maintained: an artifact is
   authored `active` and advances to `stale` once its `sunset` passes (the operator flips
   it at review, or simply deletes the artifact) — until the §4 Enforcement automation
   flags it. A stale analysis is no longer current evidence; anything still needed from it
   should have been promoted to its work item or to governance (per the K5 promotion path
   in `core/disciplines/knowledge-architecture.md`: observation → pattern → (maybe) governance).
3. **Stale → archived or deleted.** Because the workspace is git-ignored, removal is a
   local delete (CHEAP, reversible only from local backups) — there is no history to
   prune and no CI to gate it.

> **Enforcement (how `stale` is detected).** This standard ships the convention +
> frontmatter; `status` is operator-maintained today (advanced to `stale` at review when
> `sunset` passes). The intended automation — a **deferred follow-up** — wires staleness
> into the **platform health-tooling / lint** surface: the health/lint pass flags every
> past-`sunset` artifact (and any analysis missing the required frontmatter) so staleness
> is *detected*, not relied upon, and a one-pass purge of stale artifacts becomes
> actionable. The folder being git-ignored means that pass is an operator-local health
> check, not a CI gate.

## 5. Knowledge-tier placement

Analysis is **contextual, fast-mutating working knowledge** — K5-adjacent on the
`core/disciplines/knowledge-architecture.md` tier model (situational,
not the universal K1 corpus). That is precisely why it is git-ignored: committing it would
embed contextual K4/K5 material in the tracked K1 surface. Durable findings graduate out of
`analysis/` via the K5 promotion path (into a work item, a governance change, or a
codified standard) — they are never left to rot in the workspace.

## 6. Egress boundary — what may cross onto a public surface

The workspace is git-ignored, so nothing in it reaches the repository tree. **Issue and
pull-request bodies and comments on the work tracker are a second, separate public
surface**, and a git-ignore rule says nothing about them. This section states what
analysis-corpus content may cross onto that surface. §1's Scope boundary governs what
belongs *in* the workspace; this section governs what may *leave* it.

The boundary is permissive on *derived* content and bounded on *verbatim* content,
deliberately. Grounding a finding in the corpus is what makes the finding checkable; a
blanket prohibition would remove the evidence a reader needs to overturn a wrong
conclusion.

**Permitted without qualification.** Findings and analysis written in the author's own
words. Derived quantities — counts, rates, distributions, N-of-M results, and the probe
records that produce them. Non-identifying citation anchors that let a reader locate the
source in their own copy: a path in a §6.1 sanctioned form, a heading, a line number, a
record or turn identifier. Reproducible commands, provided every path in them uses a §6.1
form.

**Permitted, bounded — verbatim corpus text.** Publish an excerpt only when the finding
does not survive paraphrase: when the exact wording *is* the evidence. One contiguous
excerpt per finding, no longer than the span that carries it, rendered as a blockquote or
fenced block with its citation anchor so the quoted region is delimited and attributable.
A sequence of excerpts that reconstructs a passage is bulk transcription regardless of how
it is split across findings or comments, and bulk transcription is never permitted.

**Prohibited — never published, quoted or paraphrased.** Any absolute operator-local path,
or any leak class named in §6.1. Any operator-identity value catalogued in
`core/standards/depersonalization-spec.md` §1. Any third-party name, client name, project
code, or internal-system name — including any needle the operator has declared in their
localized-context needle file. Any secret category in
`core/standards/secrets-handling-policy.md`.

**Default on doubt: abstract.** The corpus is the evidence; the public surface gets the
finding. An excerpt you cannot justify under the bounded rule is an excerpt to paraphrase.

**Why the rule is stated ahead of the work.** Editing a published issue or comment does not
scrub its edit history, and a tracker's issue surface is world-readable independently of the
repository tree. Crossing this boundary is IRREVERSIBLE, so it is bounded in advance rather
than adjudicated afterward.

**Enforcement — stated, not implied.** Three layers cover this boundary and none covers all
of it.

1. `core/hooks/block-scope-segregation.sh` refuses private- or PII-marked content bound for
   a destination the operator has declared `scope: public`, on the needle classes it can
   detect and within the coverage boundary recorded in
   `core/standards/public-repo-vs-operator-instance-taxonomy.md` §2b.
2. `core/hooks/block-gh-path-leak.sh` (rule `BLOCK-GH-PATH-001`) refuses the §6.1 path
   classes on the authoring session's own tracker writes. It reads its own mode file
   `.gh-path-leak-mode` and **ships at `warn`** — it records and surfaces, it does not
   block. Read it as available, never as in force.
3. Everything else — verbatim non-needle prose at volume — is convention-backed. There is
   no detector for it, and no reading of this section should assume one.

Both hooks are PreToolUse hooks and are therefore subject to the **four-condition coverage
boundary** stated in `core/rules/bypass-mode-readiness.md` — loading, bypass,
master-activation class, and mode. Naming fewer than four overstates the coverage. Condition
1 (loading) is the one that most often fails in practice and it is **not** remedied by any
mode setting: a session rooted in a repo worktree resolves no hook wiring at all until the
operator runs the workspace-setup script's hook-wiring re-home. That step is operator-run,
outside this repository's reach, and its completion is reported by the install validator's
`INSTALL-HOOK-WIRING-REHOME` check. Until it has run on a given instance, layers 1 and 2 are
not active there — a mode change cannot substitute for it.

### 6.1 Sanctioned path forms

Any path published onto a public surface — in prose, in a command, in a citation anchor, or
in a brief an orchestrator emits to a spawned session — uses one of four forms:

| # | Form | Shape |
|---|---|---|
| P1 | Repo-relative | `core/hooks/block-gh-path-leak.sh` |
| P2 | `$HOME`-relative | `$HOME/Claude/pmo-platform` |
| P3 | Sanctioned default-expansion | `${CLAUDE_WORKSPACE_ROOT:-$HOME/Claude}/…` |
| P4 | A registered operator-instance path token | `<OPERATOR_INSTANCE_ANALYSIS_PATH>/…` |

Three forms are prohibited, and they are exactly the classes the shared detection primitive
`core/deploy/tools/path-leak-patterns.sh` flags: an absolute machine path carrying a
username segment, in its slash form or in the hyphen-encoded form a harness uses when it
names a directory after a path; a bare relative operator-instance path with no rooting
prefix; and any form the primitive's exemption predicate does not clear. The permitted list is derived as
the set-complement of the detector's active classes, so a form on one list is off the other
**for every class the detector knows about**.

**Where that derivation does not reach, stated rather than glossed.** A path form the
detector does not model is on neither list — it is not permitted by P1–P4 and it is not
flagged. The known instance is a hyphen-encoded home whose parent is neither a filesystem
root nor one of the root prefixes the detector lists: the encoding glues a letter or digit
directly before the encoded home, a shape the detector cannot tell apart from an ordinary
hyphenated word. A home on an external volume is that case. A harness-supplied ephemeral
scratch directory is still published **by its relative name only** — the variable name plus
the unique directory, never the resolved absolute path — because its parent can carry the
operator's username. Treat any other unmodelled form the same way: reduce it to a relative
name, or abstract it.

A line that legitimately must carry a flagged form — a worked example of the leak itself —
declares the per-line `path-leak: allow` marker the primitive already honors.

That marker is the **only** way to exempt a home-path-shaped string, and the username in the
path buys nothing: a home path is flagged whatever account name it carries — `user`, `alice`,
`testuser` and any other plausible-looking fixture name are detected exactly like a real
operator's, on the `/Users/` and `/home/` forms and on their hyphen-encoded spellings. A
username can never distinguish a fixture from a real path, because the two are the same
string. So a test fixture, a rendered brief, or a `gh` body that must embed a home path
carries the marker on that line; there is no file-scope escape on the runtime surfaces, and
the deploy check's path-portability allowlist is reserved for files that *define* the
detection, never extended for fixture convenience.

**One boundary, stated so the claim above is not over-read.** "Whatever account name it carries" holds within the segment shape the detector matches — a lowercase initial followed by one or more characters drawn **only** from `[a-z0-9._-]`. A capitalised or non-alpha initial, a single-character segment, and any segment whose run is interrupted by a character outside that class (an internal capital, for instance) are not matched. That is a property of the pattern rather than of the exemption, and it predates the removal of the username allowlist. In the hyphen-encoded spelling the encoding erases the segment boundary, so the matched run continues into the next encoded segment: a single-character username followed by a further segment is matched there, though not in the slash form. That spelling is matched only where the encoded home begins a line, follows a character that is not a letter, digit, underscore or hyphen, or follows the double hyphen that joins a nested encoded path, optionally behind one listed root prefix (the `/var/home`, `/usr/home`, WSL, Git Bash and macOS data-volume layouts); a home under any other parent, such as an external volume, is not matched. A single-dash flag-like token after a space is matched too, and carries the per-line marker when it must stay.
