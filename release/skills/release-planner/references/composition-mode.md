<!-- reference-durability: allow-link -->
# Composition mode — procedure (release-planner Mode E)

Mode E hosts the [composition method](../../../../core/disciplines/composition-method.md): it runs the method's proposing phases at the position the request resolves to and writes one **composition proposal**, a dated folder an operator approves before anything else happens ([ADR-233](../../../../core/ADRs/ADR-233-composition-method-is-core-and-enters-through-the-release-planner.md) D2, D4, D6). The method owns the phases, their inputs, outputs and exit gates; this file owns how Mode E records them, and restates none of them.

Mode E writes the proposal folder and nothing else. It creates no issue, label or sub-issue link, and it changes no tracked, governance or corpus file. Release-executor Mode H performs every write from the approved proposal, through its [composition execute procedure](../../release-executor/references/composition-execute.md) and the [approved-handoff filing contract](../../release-executor/references/approved-handoff-filing.md).

## Steps

1. **Resolve the position** — method Phase 1. Resolve through the selected pack's kinds whose `level_role` is `grouping` ([work-item-type schema](../../../../core/schemas/work-item-type-schema.md)), never through the requester's word or a kind or label name. When no grouping kind resolves, take the no-kind path and name the position, the resolved methodology and the owner of the missing declaration (ADR-233 D5). At the milestone position, stop and route to Mode A and the [bundle-composition doctrine](../../../references/standards/bundle-composition-doctrine.md); no proposal is written. Record the result in the proposal's Framing section and its `position`, `methodology` and `grouping_kind` fields.
2. **Run discovery** — method Phases 2 to 7, each skipped only under its own Optional-when condition. The operator routes a phase to the specialist that owns it (requirements and fit-gap to pmo-business-analyst, design grounding to pmo-architect) and returns the record to Mode E. Record each phase's output, or "skipped — optional when …" with the condition that held.
3. **Deliberate the grouping** — method Phase 8. Every candidate gets exactly one disposition: the grouping it coheres into, or an exclusion with its reason and the owner it routes to.
4. **Draft every new card literally** — method Phase 9. Write each new card's exact body to `issue-drafts/NNN-kebab-name.md`; the body is what Mode H files, byte for byte. Resolve each draft's labels the way the intake desk does ([type map](../../../../operations/skills/intake-desk/references/type-map.md) § Kind ↔ label ↔ level binding): the `labels:` array of the kind's emission form, or the `improvement.yml` array plus `type:<kind_id>`. On the label path, add the grouping label to each member draft. Write one Membership row per member, new or existing.
5. **Check every draft's readiness** — method Phase 9's exit gate. The operator routes each draft to intake-desk Mode B (Triage-readiness check); intake-desk is not on the auto-cascade allowlist, so nothing invokes it for you. Record each verdict in `intake_check`: `pass YYYY-MM-DD`, or `fail` with the failing test and where its rewrite lives. After each pass, run `python3 release/tools/compose-state.py seal --proposal <folder>` (it writes nothing) and record the draft's hash in `intake_sha256`. Revise a failing draft from the desk's rewrite and check it again. Set `proposal_state: checked` once every draft passes.
6. **Present the literal proposal and record the approval** — the rest of Phase 9's exit gate. Show every draft body in full, the Drafts and Membership tables and the exclusions; a summary is not what the operator approves. On explicit approval, run `seal` again and record each draft's `approved_sha256`, the `approved_tables_sha256` and the `approved` date, then set `proposal_state: approved`. An edit to a draft or a table row after its check re-opens step 5 for it, and after approval needs a new approval.

**Exit gate.** No `intake_check` is empty or `fail`; every draft's `intake_sha256` and `approved_sha256` equal the hash `seal` prints; `git status --porcelain` shows no tracked change; and Mode E reports the proposal folder by its path for the operator to hand to Mode H.

**Decision-class output.** Each grouping hypothesis and each exclusion carries a reversibility tier and a confidence level. The proposal itself is CHEAP: it is a git-ignored folder, and nothing reaches the tracker until the operator invokes Mode H.

## Proposal schema (SUMMARY.md)

The proposal is one folder, `<OPERATOR_INSTANCE_ANALYSIS_PATH>/composition-<slug>-YYYY-MM-DD/`, in the main checkout's analysis workspace ([analysis-workspace standard](../../../../core/standards/analysis-workspace-standard.md) § 1 and § 2). It is git-ignored working state, kept under that workspace's sunset rule. A spawned spoke running Mode E writes the folder on no channel: it returns each file as text, and the session that launched it writes them (§ 1.1 of that standard).

| Path in the folder | Written by | Holds |
|---|---|---|
| `SUMMARY.md` | Mode E; Mode H at step 6 | the frontmatter and sections below |
| `issue-drafts/NNN-kebab-name.md` | Mode E | one literal card body per new card |
| `evidence/` | `compose-state.py` only, during Mode H | `snapshot.json`, `filed.json`, `verdict.json` |

`release/tools/compose-state.py` parses this schema; its docstring states the parse contract, and the two must agree. Its `--self-test` builds a proposal in exactly this shape.

### Frontmatter

One `key: value` per line between the first two lines that read `---`.

| Key | Value | Written by | Read by `compose-state.py` |
|---|---|---|---|
| `analysis_type` | `composition` | Mode E | no |
| `work_item` | the card the set serves; with no card yet, the milestone or initiative named in prose, back-filled by Mode H with the first filed grouping card | Mode E; Mode H | no |
| `created` | `YYYY-MM-DD` | Mode E | no |
| `sunset` | the earlier of `created` + 90 days and the work item's close + 30 days | Mode E | no |
| `status` | `active` → `stale` → `archived`, the analysis workspace's staleness lifecycle; never the approval gate | Mode E sets `active`; the operator advances it once `sunset` passes | yes: must be `active` |
| `proposal_state` | `draft` → `checked` → `approved` → `executed`, or `partial` when a Mode H halt follows a filing | Mode E to `approved`; Mode H after | yes: must be `approved` (`approved` or `partial` on a resume) |
| `repo` | `owner/name`, taken from `seal`; every Mode H call is pinned to it | Mode E | yes: must equal the current checkout's repository |
| `position` | `grouping` or `coordination` (a milestone never produces a proposal) | Mode E | no |
| `methodology` | the methodology the position resolved through | Mode E | no |
| `grouping_kind` | the resolved grouping kind's id, or `none` on the no-kind path | Mode E | no |
| `approved` | the approval date, `YYYY-MM-DD` | Mode E | yes: must be present |
| `approved_tables_sha256` | the tables hash `seal` prints at approval | Mode E | yes: must match |

### Sections

`SUMMARY.md` carries these sections, in order: `## Framing` · `## Discovery` (per phase, or "skipped — optional when …") · `## Candidate grouping hypotheses` · `## Excluded candidates` (each with its reason and the owner it routes to) · `## Drafts` · `## Membership` · `## Disposition queue` (Mode H copies `verdict.json`'s queue here at step 6). The two headings `## Drafts` and `## Membership` are read exactly, with nothing after the word; the first pipe table under each is the one parsed, so a sentence may precede it but nothing may interrupt it.

### Drafts table

| Column | Value |
|---|---|
| `file` | the draft's path relative to the folder, normally `issue-drafts/NNN-kebab-name.md` |
| `title` | the card's title, filed as written; it may not contain a pipe character |
| `labels` | comma-separated; every label the card is filed with — at least one, and each one existing at approval or created by a Membership label row; a created label also needs a label row for it whose `member` is this draft, since Mode H applies a created label only to the members its rows name |
| `intake_check` | `pass YYYY-MM-DD`, or `fail` with the failing test; only a value that begins with `pass` is executed |
| `intake_sha256` | the draft's hash recorded at its intake pass |
| `approved_sha256` | the draft's hash recorded at approval; Mode H files only these bytes |

Columns are found by header name, in any order. A table with a header and no rows is valid: the proposal then files no new card and only wires membership. A proposal that files nothing and links nothing halts.

### Membership table

| Column | Value |
|---|---|
| `member` | a Drafts `file` value, or an existing issue number (a leading `#` is allowed) |
| `mechanism` | `native` (a parent link) when a grouping kind resolved; `label` (a grouping label) on the no-kind path |
| `target` | `native`: the parent, a Drafts `file` value or an existing issue number. `label`: the grouping label's full name, in a namespace the label taxonomy registers |
| `re-home` | `yes` or `no`; blank reads as `no`. Only `yes` lets Mode H move a member that already has another parent or another label in the namespace; otherwise that member goes to the disposition queue |
| `colour` | on a label row, six hex digits with no leading `#`: the approved colour when the proposal creates the label, the same on every label row for that label (Mode H creates it once, and step 1 halts when its rows differ), or the label's current colour when it exists (Mode H never recolours a label). `-` on a native row |

Mode E proposes the [label taxonomy](../../../../core/specs/label-taxonomy.md) row's colour where the row names one, and asks the operator where the row says per-label. Backticks around a cell are ignored.

### Hashes

Every hash is a hex SHA-256 over normalized UTF-8 text: CRLF and CR become LF, and trailing whitespace at the end of the text is removed; nothing else changes. A draft's hash covers its file. `approved_tables_sha256` covers the Drafts table and then the Membership table, each row re-serialised from its stripped cells, separator rows dropped, header rows kept, and the two Drafts hash columns blanked — so it binds titles, labels, membership, `re-home` flags and colours. `seal` computes all of them and writes nothing; never compute them by hand. The rules are stated once, in the [approved-handoff filing contract](../../release-executor/references/approved-handoff-filing.md) § Hash binding.

### Skeleton

```markdown
---
analysis_type: composition
work_item: <the card or milestone the set serves>
created: YYYY-MM-DD
sunset: YYYY-MM-DD
status: active
proposal_state: draft
repo: <owner/name from seal>
position: grouping
methodology: <resolved methodology>
grouping_kind: <kind id, or none>
approved:
approved_tables_sha256:
---

## Framing
## Discovery
## Candidate grouping hypotheses
## Excluded candidates
## Drafts

| file | title | labels | intake_check | intake_sha256 | approved_sha256 |
|---|---|---|---|---|---|
| issue-drafts/001-grouping.md | <title> | <label>, <label> | pass YYYY-MM-DD | <sha256> | <sha256> |

## Membership

| member | mechanism | target | re-home | colour |
|---|---|---|---|---|
| issue-drafts/002-member.md | native | issue-drafts/001-grouping.md | no | - |

## Disposition queue
```

## Handoff flow

<!-- design-artifact: flow-class=agent-process; name=composition-handoff; depicts=release/skills/release-planner/references/composition-mode.md,release/skills/release-executor/references/composition-execute.md -->

```mermaid
flowchart LR
  P[release-planner Mode E: propose] --> I{intake-desk check per draft<br/>operator-routed}
  I -- fail: rewrite --> P
  I -- all pass --> O{operator approves<br/>the literal proposal}
  O -- no --> P
  O -- yes --> X[release-executor Mode H: execute]
  X --> V[compose-state verify]
  V --> Q[verdict + disposition queue]
```

Two gates stand between proposing and writing: every draft's readiness check, and the operator's approval of the literal proposal, bound by hash. Mode E never crosses either on the operator's behalf.

## Proposal contract

<!-- design-artifact: flow-class=data-flow; name=composition-proposal; depicts=release/skills/release-planner/references/composition-mode.md,release/skills/release-executor/references/composition-execute.md,release/tools/compose-state.py,release/skills/release-executor/references/approved-handoff-filing.md -->

| Producer | Data | Consumer |
|---|---|---|
| release-planner Mode E | `SUMMARY.md` and `issue-drafts/*` | the operator, Mode H, `compose-state.py` |
| intake-desk Mode B (operator-routed) | a per-draft verdict: pass, or the failing test and its rewrite | Mode E (the Drafts table) |
| `compose-state.py seal` | `repo`, each draft's hash, the tables hash | Mode E (frontmatter and Drafts) |
| the operator | explicit approval, recorded with its date and hashes | Mode H step 1 |
| `compose-state.py snapshot` and `verify` | `evidence/snapshot.json`; `evidence/verdict.json` with the disposition queue | the operator, Mode H steps 5 and 6 |
| Mode H step 3 | `evidence/filed.json` (draft → issue number) | `compose-state.py verify` and `restore-plan` |
