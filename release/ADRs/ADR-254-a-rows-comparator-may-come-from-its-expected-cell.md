---
title: "ADR-254 — A row's grading route stays in its method cell; its comparator may be read from the Expected cell when the method states none, and a search that states none is not graded on its exit status"
status: Accepted
date: 2026-12-22
release: plan-verifier-never-passes-unread-rows
deciders: "Workspace owner (operator), at the Stage-5 gate of this release + the Stage 5 Solutioning spoke (Principal Engineer — Architecture Assessment)"
tags: [architecture, release-pipeline, verify-release-plan, expected-cell, comparator, count-without-comparator, method-cell, reversibility-moderate]
supersedes: ADR-207 in-part (the no-other-cell sentence of Decision 4), ADR-208 in-part (the no-comparator reading of grep in Decision 11)
source_observations:
  - "As of the Stage-5 pin, a per-issue row whose method is a counting command with no comparator was graded on the command's exit status. A count of zero exits non-zero, so a row whose Expected cell said zero read FAIL on a conforming tree, and a row whose count was positive read PASS whatever its Expected cell said."
  - "As of the Stage-5 pin, the Expected cell was passed to the per-issue handler and not read; the Stage-4 table contract said so in words, and named the unread cell as the reason its null-result rule was unenforced."
  - "Measured at the Stage-5 pin over the committed plan corpus with the release's prototype: reading the Expected cell in a closed grammar corrected the rows whose Expected cell stated a readable value, and every counting row whose Expected cell stayed unreadable was reported as a named error instead of a pass."
---

# ADR-254 — A row's grading route stays in its method cell; its comparator may be read from the Expected cell when the method states none, and a search that states none is not graded on its exit status

## Status

Accepted by the operator at this release's Stage-5 gate on 2026-12-22.

**Numbering provenance — `252 → 254`.** Held **ADR-252** branch-local; renumbered to **ADR-254** at merge time by `release/tools/renumber-adr.py`, because the mainline already claimed 252. In-release citations that read "ADR-252" denote this record.

## Context

The record that fixed where a row's grading route is declared says two things that this decision separates. Its first decision item says the route is declared in the method cell alone. Its fourth says the executor reads no cell but the method cell to decide how a row is graded.

The route and the comparison are different questions. The route says which handler grades the row and which command it runs. The comparison says what result of that command counts as met. Plans state the comparison in the Expected cell far more often than in the method cell, because the table gives it a column.

With the comparison unread, a counting command without a comparator in its method was graded on its exit status. That reading is wrong in both directions: a count of zero that the row expects reads FAIL, and a positive count reads PASS against any expectation, including one of zero.

The record that set the reader table made the exit status of a search the claim whenever its method states no comparator. A search exits zero when a line matched. That is the whole claim only where the author asked for nothing else, and the search command has a flag that says so. Any other search prints lines that could be counted, and beside an Expected cell that says zero its exit status read PASS on the rows the cell said must be absent.

## Decision

1. The grading route is still declared in the method cell alone. The first decision item of the earlier record stands unchanged: no other cell selects the handler, the command, or a deferral.
2. When the method states no comparator, the executor reads one from the opening of the row's Expected cell, in a closed grammar: an optional comparator from the executor's one comparator vocabulary, then an integer or the word zero or none, then an optional unit word, then the end of the cell or a terminator. Text after the value, whether a bracketed note or what follows the terminator, is not read as part of the expectation; it is only checked for a second value at its start and for a second bound anywhere before a control clause, and a cell that has either is not read. Where the headers of two columns both match Expected, neither column is read, and a row that needs the value is an error naming both. A cell that opens with prose states no value and is not read. A cell that opens with a value and does not go on in the grammar is not read either. Item 6 applies to such a cell only on a row whose method states no comparator and whose command's claim is a count; items 3 and 4 say what happens on every other row.
3. The method cell wins. When the method states a comparator, the Expected cell is not used to grade. When the two cells state two readable values and those give different verdicts on the observed count, the row is an error naming both, never a pass. When the method states a comparator and the Expected cell opens with a value that cannot be read, the method's verdict stands and the record says the cell was not read.
4. The Expected cell is read only for a command whose count is its claim. Three commands keep the exit-status claim, and their Expected cell is never read as a count: a test expression, a search carrying its quiet flag, and a listing that names files. The count of a listed folder is stated in the method alone: that row's Expected cell is not read either, and without a comparator in the method the row is an error. A comparator stated for a test expression or for a search carrying its quiet flag has no count to compare, so the row is an error that says what to write instead.
5. A search that could be counted is not graded on its exit status. This replaces one cell of the reader table the earlier record set: with no comparator, the exit status of a search is the claim only when the search carries its quiet flag. The table's other cells stand, and so does that record's rule that a flag changing a verb's reading is a cell in the table, which is where this one lives; the grader and the authoring lint both read it there.
6. A row whose result was not compared with anything is not graded. There are three cases: a count or a search with no comparator in either cell; a count or a search whose Expected cell opens with a value outside the grammar; and a cross-issue criterion, which has no Expected cell, whose method states none. Each is reported as an error that names the command and says what was not read. None reads PASS, and none reads FAIL on its exit status.
7. The same rule applies wherever the executor grades a command without a comparator: a per-issue row, a cross-issue criterion and the designated command of a multi-command row. In a multi-command row the Expected cell speaks only for the first command the row names, so it is read only when the designated command is that one. The designated command's error is the row's verdict: the earlier record's Decision 8 already says a failure or an error from the designated command stands, and only a designated pass takes the can't-run outcome.
8. No schema version change is owed: no field and no verdict value is added. One family value is, for the rows of a table with two method columns, and by the executor's own version notes a family value is not a contract change.

## Alternatives Considered

- **Leave the Expected cell unread and report every comparator-less counting row as an error.** Rejected: it keeps the earlier record whole, and it turns every plan that states its expectation in the column the table provides into an error, including the rows that are right.
- **Read the Expected cell as free prose.** Rejected: a cell that mentions a number is not a cell that states one. An open reading would grade rows on numbers their authors wrote for another purpose, which is the failure this release exists to remove.
- **Let the Expected cell select the route as well.** Rejected: it reopens the question the earlier record settled, with the measured harm that record lists.
- **Grade a comparator-less counting row on "count greater than zero".** Rejected: it is the exit-status reading under another name, and it passes a row that expects zero.

## Consequences

- A row can no longer pass on a count nobody compared with anything.
- A plan author who writes a counting or searching command must state the expected count in a readable form, in the method or at the start of the Expected cell, or state a presence claim with the search's quiet flag. A result that was not compared is reported, and the report says what was not read.
- A multi-command row whose designated command states no comparator moves from the can't-run outcome to an error, which fails the run. That is the earlier record's Decision 8 applied to a command it used to pass on its exit status.
- Committed plans change verdicts where the old verdict was produced without reading the expectation. The release's design records each one.
- The Stage-4 table contract's statement that the executor reads no other cell is replaced, and so is its note that the Expected cell is received and not read. Its statements that a search with no comparator is graded on its exit status are replaced in the same change, with the executor's usage text and the reader table's own comments.
- The null-result rule's control arm is still not enforced: the executor reads the leading value of the Expected cell. The text after that value is checked for a second value at its start and for a second bound anywhere before a control clause, and is not graded.

## Reversibility

MODERATE. Returning to the earlier reading is a change confined to the functions that read the Expected cell and to one cell of the reader table, and it would move the same rows back.

## Related ADRs

- ADR-207 — superseded in part by this record: the sentence of its Decision 4 that says the executor reads no cell but the method cell to decide how a row is graded. Its Decisions 1 to 3, the rest of 4, and 5 to 7 stand.
- ADR-208 — superseded in part by this record: in its Decision 11, the reading that makes the exit status of a search the claim whenever no comparator is stated. The rest of Decision 11 stands, and so do its other decisions. Its Decision 8 is the rule item 7 applies to a designated command with no comparator.
- ADR-168 — its decisions stand: which table is an error for naming no method column, and the containment match that finds the method column. What happens when two headers of one table match the same column is new. For Expected, neither is read (Decision 2). For the method column, the one that reads Method or Verification Method and nothing else is read; where neither does, or both do, every row of the table is an error naming them.
