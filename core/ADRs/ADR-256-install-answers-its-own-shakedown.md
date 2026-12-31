---
title: "ADR-256 — An install answers Check 86's shakedown deadline on the install"
status: Accepted — operator-ratified at this release's Stage 9 decision, 2026-12-31, and set at the guards-fit-a-single-organization Stage 13 Close ratification beat (Phase A13); never inferred from milestone closure
date: 2026-12-28
release: guards-fit-a-single-organization
deciders: "Stage 5 Solutioning spoke (design and amendment) + independent adversarial design review + Stage 6 Engineering spoke (authorship); accepted by the workspace owner at this release's Stage 9 decision, 2026-12-31"
tags: [gate-efficacy, warn-mode, organization, confidentiality, flip-decision-register, reversibility-cheap]
supersedes: ADR-167 in-part (W2 exit criterion for Check 86 on an install that has answered)
source_observations:
  - "Check 86 reads an install's own files. Its findings, its warn-log rows and the number of organizations exist only on that install; no pull request, CI run or fresh clone holds any of them."
  - "Before this record, every recorded answer to the check's deadline was a commit: a changed default, a declined flip or a new start date. Each one applied to every install, and none could be made without write access to the repository."
  - "Before this record, `off` in an install's mode file already ended the deadline there with no commit, because the check and its deadline sit behind the same setting. It ended the check as well."
  - "The setting lookup returns a word without its source, and the check ships at `warn`, so a file that says `warn` could not be told from no file."
---

# ADR-256 — An install answers Check 86's shakedown deadline on the install

## Status

**Accepted** — operator-ratified at this release's Stage 9 decision, 2026-12-31, and set at the `guards-fit-a-single-organization` Stage 13 Close ratification beat (Phase A13), as one record of a decision rendered per record; Gate 13 row G-CL9 reads it on `main`. Authored at Stage 6 Engineering for that release as `Proposed`. The ratification is recorded in this file's frontmatter `status:` field and is never inferred from milestone closure.

**Numbering provenance.** The number is the next free one `release/tools/renumber-adr.py --detect` reported immediately before this file was created. A branch claim is detection-only: the number binds at the Stage-12 claim, which renumbers this record if the mainline claimed the number first. Prose elsewhere in the release cites this record by its slug token until the release's last sync with the mainline.

## Context

ADR-167 rules that a warn-mode shakedown must end on something the repository can show. Check 86 (`organization-crossings`) follows that rule: its start date and both windows are committed, and after the second window it raises a finding until a decision is committed.

That rule was written for checks on the repository's own files. Check 86's subject is an install's own private files, and three things follow:

- **The evidence exists only on the install.** Nobody who reads the repository can check it, and it should not be copied there.
- **A committed answer is for everyone.** A new start date moves the window on every install, and a changed default changes every install. One operator could not answer for one install, and an operator without write access could not answer at all.
- **A committed answer is public**, and it cannot be taken back.

The graduation clause of the gate-efficacy standard had the same effect. It asked for a reading's classification and denominator in a public table, and for this check both are counts of private events.

## Decision

**An install may answer Check 86's shakedown deadline for itself, on the install, and keeps the reading behind its answer there. The repository holds the start date, the windows and this rule.**

1. **The answer is a file.** It is the install's own `organization-crossings.mode` file, found by the check's ordinary setting lookup and holding `warn` or `enforce`. The setting alone is not an answer, because the check ships at `warn`. No file, an empty file and a file with any other word are no answer. Neither is `off`, which stops the check and its deadline together, as it did before. The last place the lookup reads is `.claude/hooks/` under the folder a run starts in. A full check starts only at the root of a copy of the platform repository, so an answer there counts only for runs from that copy.
2. **What an answer does.** The deadline stands down on that install and nowhere else. An answer also silences the `FAIL` that says the deadline cannot be evaluated, because nothing evaluates it there any more. The check goes on running there at the setting in the file. Each run prints one local line that says the install has decided and how to take that back: delete the file.
3. **An answer is not a flip.** A flip is for every install and has one form, the committed default. An answer graduates nothing.
4. **Until there is an answer, the deadline applies,** on every install where the check has a subject. Where it has none, because there are fewer than two organizations to compare, there is no shakedown on that install to end, and the deadline is not applied.
5. **Readings stay with the operator.** The graduation clause now says that a check whose subject is an install's private files keeps its reading in the operator's own note. The repository states the rule, and never whether an install has answered or has a reading.
6. **Scope.** Items 1 to 4 bind Check 86 alone. Another check of this kind needs its own decision. Item 5 is as wide as the clause that carries it.

### The exception to ADR-167

W2 says: "The exit criterion must be evaluable from **committed state**: a deadline arm, a committed phase constant, or another repo-derivable forcing function."

For the platform that sentence still holds for Check 86. The start date, the windows and this rule are committed, and a flip, a declined flip or a new start date is a commit. For one install that has answered, it does not hold: the answer ends the deadline there, and no commit shows it.

- **Why.** The repository cannot hold the answer without also holding something about the install's private files.
- **What is given up.** The repository cannot see that an install has answered. ADR-167 accepts a re-dated deadline because "each extension is a visible, attributable commit rather than silence, which is the whole difference from an undated deferral". An install's answer is silence as far as the repository can tell, and an install can stay at `warn` for good.
- **What stays.** The deadline applies until there is an answer. The deadline arm still reads committed constants and today's date and nothing else. The evidence still triggers nothing.
- **What is not new.** `off` in the same file already ended the deadline on one install with no commit. This record adds a way to end the reminder and keep the check.

## Alternatives Considered

| Alternative | Why it was not chosen |
|---|---|
| Keep the rule: only a commit answers the deadline | One install's answer would go on moving or ending the deadline for every install, in public, and an operator without write access would have no answer to give |
| Decline the flip for every install, as `RATIFIED ADVISORY` | It ends the deadline everywhere, so an install that has something to compare is never asked |
| Re-date the constant in public, in fixed words that give no reason | The commit itself still shows that somebody had to answer, and the new window opens on every install |
| Re-date the constant at every release, for everyone | It shows nothing about any install, but the deadline never arrives, so nobody is ever asked |

## Consequences

**Positive.**

- One operator can answer for one install, without write access and without a public trace.
- An answer changes nothing on any other install.
- The check keeps running after the answer. Before, the only local way to stop the reminder was to stop the check.
- The answer is easy to find and to undo: a line on each run, and one file.

**Negative, and accepted.**

- The repository cannot tell an install that has answered from one that has not been asked, and cannot show that a review was skipped. The operator's own note can.
- An answer has no end date. It also covers an organization that joins later. The line on each run and the review at each release's close are what bring it back to mind.
- An install that already had a valid mode file counts as decided from the first run after this change.
- The gate that applies this rule trusts the sweep's count. A record that is gone reads as one organization fewer, and the deadline can stand down for that reason. The operator compares the number at each review.

**Neutral.**

- CI and a fresh clone see no change. A clone has no projects folder to count, so the deadline applies there as before.
- The write guard's dial rules already work this way: their setting is a file on the install, and the operator changes it there.

## Reversibility

**CHEAP · Confidence HIGH.** Reverting the change makes the committed forms the only answers again. No data is migrated, and a mode file left on an install keeps its older meaning as a setting. On one install, deleting the file is enough.

## Related ADRs

- ADR-167 — superseded in part: W2's exit criterion, for Check 86 on an install that has answered. W1, the subordinate rulings and W2 for every other check stand.
- ADR-166 — a disposition names its blocker and not only its schedule. Kept: Check 86's row still names what a flip needs.
- ADR-245 — item 12, that each flip follows a warn-log review and is the operator's decision, is kept.
- ADR-253 — the write guard, whose setting is already a file on the install.
