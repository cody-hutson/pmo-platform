---
title: ADR-255 — A damaged rollup of a closed or an archived organization halts no run
status: Accepted — operator-ratified at the organizations-close-cleanly Stage 13 Close ratification beat (Phase A13), 2026-12-27; never inferred from milestone closure
date: 2026-12-26
release: organizations-close-cleanly
deciders: "Release hub (the rule and its scope, Stage 6) + Stage 6 Engineering spoke (authorship); proposed to the workspace owner, who ratifies at this release's Stage 13 close"
tags: [architecture, data-architecture, organization, portfolio, composer, join-key-drift, confidentiality, supersession, reversibility-cheap]
supersedes: ADR-243 in-part (D6 join-key drift clause), ADR-247 in-part (Decision item 7 join-key drift clause)
source_observations:
  - "Before this record, one rollup with a damaged join key stopped every portfolio's and every organization's run, and the message named the file, whoever owned it."
  - "Closing or archiving an organization leaves its projects and their rollups where they are, so a file that nobody works on any more could stop the report of an organization that is active."
---

# ADR-255 — A damaged rollup of a closed or an archived organization halts no run

## Status

**Accepted** — operator-ratified at the `organizations-close-cleanly` Stage 13 Close ratification beat (Phase A13), 2026-12-27, as one record of a decision rendered per record; Gate 13 row G-CL9 reads it on `main`. Authored at Stage 6 Engineering for that release as `Proposed`. The ratification is recorded in this file's frontmatter `status:` field and is never inferred from milestone closure.

**Numbering provenance.** The number is the next free one `release/tools/renumber-adr.py --detect` reported immediately before this file was created. A branch claim is detection-only: the number binds at the Stage-12 claim, which renumbers this record if the mainline claimed the number first.

## Context

Two accepted records say that join-key drift halts every run: ADR-243 in D6, and ADR-247 in its Decision item 7. The reason is sound. A rollup whose join key cannot be read may belong to any portfolio, so a run that goes on could leave a project out without saying so.

With two or more organizations, the reason does not hold for one case. Whose a project is stands in its own `PROJECT.md`, in the Portfolio records and in the folders an organization owns, not in the damaged rollup. When that organization is closed or archived, no run composes the project, whatever its rollup says. The halt then protects no output. It only makes an active organization's report wait for another organization's file, and its message names that file to a reader who may not be told of it.

## Decision

A run, here, is one of the portfolio composer's. A rollup is damaged when a join key in it or its `entity_type` cannot be used. With two or more organizations:

1. **A damaged rollup of a closed or an archived organization halts no run.** The project's own record, the Portfolio records and, when none of them carries an owner key, the folder an organization owns say whose it is, never the damaged key. A portfolio id that no Portfolio record carries counts as none. The same reading says whose a project is for any message that would name it. Every run sets such a rollup aside, and its report line counts it without a name.
2. **Every other damaged rollup halts every run and is named**, as before. That includes one whose owner cannot be told, and one of an organization that was reopened.
3. **A damaged Portfolio record still halts every run**, whoever owns it, because every project's owner hangs on those records. When it belongs to a closed or an archived organization, the message counts it. Only that organization's own tools name it, in the operator's own terminal: its export in the preview, and its disposal in the message that stops a `--list-to` run.

With zero or one organization nothing changes. The rest of D6 and of item 7 stands, field drift included. The rule's text is in the portfolio write-back contract, in its sections on failing closed and on the report line.

## Alternatives Considered

- **Halt and name the file.** Rejected: work that another organization has ended decides whether an active one gets its report, and the message names that organization's file.
- **Halt and count it.** Rejected: nothing is disclosed, but an active organization's report waits for a file that its reader may not be told of, and so cannot mend.
- **Drop the rollup without a word.** Rejected: the count of what a run left out would be wrong, and nobody could see it.

## Consequences

- **Positive.** An organization that has ended can no longer stop the reports of one that is active.
- **Negative.** A damaged rollup can stay damaged for as long as its organization is closed or archived, because a run only counts it. When the organization is reopened, the file halts runs again, by name.
- **Neutral.** The composed bodies do not change: a closed or an archived organization's projects were in none of them.

## Reversibility

**CHEAP · Confidence HIGH.** Reverting the change brings the halt back. No record and no stored file depends on it.

## Related ADRs

- ADR-243 — superseded in part: the clause of D6 by which join-key drift halts every portfolio's run. The rest of the record stands.
- ADR-247 — superseded in part: the clause of its Decision item 7 by which join-key drift halts every run. The rest of the record stands.
- ADR-245 — the organization boundary this rests on: a closed organization still owns its records, and no surface but protection reads them. It is unchanged.
