---
title: "ADR-257 — Both filing guards read one list of posting forms, and a call that posts no text is not a filing"
status: Proposed
date: 2026-12-30
release: guards-fit-a-single-organization
deciders: "Stage 5 Solutioning spoke (design and two amendments) + independent adversarial design review + Stage 6 Engineering spoke (authorship); acceptance is the workspace owner's and is pending"
tags: [security, hooks, pretooluse, scope-segregation, path-leak, fail-closed, reversibility-cheap]
supersedes: ADR-091 in-part (Decision opening sentence and item 4)
source_observations:
  - "Two hooks read the text a gh command posts, through one shared reader. Each hook carried its own list of the command forms it acts on."
  - "ADR-091 limits the scope-segregation hook to tracker-filing verbs, and says that an empty extraction at a public destination fails closed."
  - "An edit, a close or a reopen of a work item, a project field change and a release can all post text. Ordinary uses of the same commands change a label, a milestone or a status and post none."
  - "The arguments of a tool-server call are JSON of any shape. The hook read its text fields as if each were a string or an object with known names."
---

# ADR-257 — Both filing guards read one list of posting forms, and a call that posts no text is not a filing

## Status

**Proposed.** Acceptance is the workspace owner's. Until then the frontmatter `status:` field reads `Proposed`, and nothing here is ratified.

**Numbering provenance.** `release/tools/renumber-adr.py --detect`, run immediately before this file was created, reported the mainline's highest number and one earlier claim on the same branch. This record takes the number after that claim. A branch claim is detection-only: the number binds at the Stage-12 claim, which renumbers this record if the mainline claimed the number first. Prose elsewhere in the release cites this record by its slug token until the release's last sync with the mainline.

## Context

Two hooks look at the text a command is about to post. The path-leak guard looks for an operator-local path and for a reference to the operator's local memory store. The scope-segregation guard, which ADR-091 set up, looks for private content on its way to a destination that must not get it. Both take the text from one shared reader.

Which commands they looked at was decided twice, once in each hook, and the two lists could drift apart. A reader of one hook could not tell what the other one covered.

One shared list raises a second question. Several commands on it can post text and most often don't: a label, a milestone, a status, a project field. ADR-091 item 4 says that an empty extraction fails closed at a public destination, for a good reason: an empty result usually means that the text could not be read. Applied to a label change it would refuse ordinary work that holds nothing to check.

A tool-server call raises a third. Its arguments are JSON, and a field that usually holds a string can also hold a list, a number or nested text. A read that expects one shape can fail on another, and a failed read must not look like an empty one.

## Decision

**Both filing guards read the text that one list of gh forms posts. A call that a plainly written command shows to post no text is not a filing. Every other empty or failed read fails closed as before.**

1. **One list.** Both guards read the text that the gh forms of one list post to a hosted work item, project item or release. The list is the table in `core/standards/gh-api-convention.md` § 2.2 and is not restated here. Both gates carry one pattern.
2. **A call that posts no text is not a filing,** so neither the destination rules nor the content rules apply to it. The command has to show it: the call by its own words, against a closed list, and the whole command, from its first character to its last, by being made only of a short closed list of plain pieces. An empty read of any other call still fails closed, as ADR-091 item 4 says.
3. **No verdict that rests on a completed read gets looser,** and no call that was judged before leaves early. The early exit is taken only when the command shows exactly as many posting forms as the reader has vouched for; otherwise the earlier rules decide. One kind of refusal changes: it came only from a read that failed on the shape of a call's arguments. That text is now read, and the call gets the verdict of its text.
4. **Tool-server verbs whose text is optional.** The scope-segregation guard's tool-server branch has a second class of verbs, whose text is optional. In a call of that class that the guard judges, it reads every string outside a closed list of selector fields, and inside a selector everything but its plain id, name or key.
5. **The arguments of a tool call that the guard judges are read whatever their shape.** A read that fails is an incomplete extraction in the sense of ADR-091 item 4, never an empty one.

### What changes in ADR-091

- **The opening sentence** says that the hook fires "on tracker-FILING verbs only". A release is not a tracker filing, and an edit or a close files nothing new. The hook now judges the listed forms and verbs that can post text to a hosted work item, project item or release.
- **Item 4** says that an empty extraction fails closed at a public destination. That stands, with one exception: a call that is shown to post no text.
- **Everything else in ADR-091 stands,** the routing default, the always-block tier, the needle coverage, the mode file and the escapes included. ADR-091 does not govern the path-leak guard. That guard already lets a command pass when there is nothing to scan and nothing went unread.

## Alternatives Considered

| Alternative | Why it was not chosen |
|---|---|
| A second pattern in the guard that recognizes a call without text | It drifts from the reader, and it fails open when gh adds a flag that carries text |
| Drop the rule on empty reads for the added forms | It fails open: a text the reader could not read would pass |
| Admit the added forms and have no early exit | It refuses ordinary changes that post nothing |
| The early exit without comparing the two counts of posting forms | The reader vouches only for the calls it recognized, so a call it could not see would leave together with the one beside it |
| Change the code and write no record | It contradicts an accepted decision and leaves no trace of why |

## Consequences

**Positive.**

- One table answers which gh forms are read, for both guards, and one pattern stands behind it.
- A label, milestone, status or project field change whose own words show that it posts no text, in a command that is written plainly, passes without a notice, also at a public destination and in `enforce`.
- A tool call that the guard judges gets the verdict of its text when its arguments have an unusual shape, not a refusal for the shape.
- A read that fails says so, in the notice and in the error log.

**Negative, and accepted.**

- The list of words that carry no text is closed. When gh adds a harmless flag, a call that uses it is judged as a filing until the list has the flag.
- A change that posts nothing is judged as a filing when its command does not show it. When the scope guard refuses one as an unread text, it says how to write it.
- A command that names a posting form anywhere else, in a comment or in a quoted note, is judged as well. That errs on the safe side.
- A text edit at a destination that no tracker declares gets the routing rule, as a create does.
- Text that a command takes from a variable with no value in the command cannot be read, for a release as for an issue body. The standard's § 2.2 gives a wording that can.
- The selector fields differ from one tool server to another, and the list is best effort. A selector it does not hold is scanned as text: a false match is possible there, a missed text is not.

**Neutral.**

- At a tracker bound to a closed or an archived organization, every call that the guard judges is still refused. A call shown to post no text passes there too.
- Neither guard's posture changes. Both ship at `warn`, and the always-block tier of ADR-091 is untouched.

## Reversibility

**CHEAP · Confidence HIGH.** Reverting the change restores both earlier patterns and the earlier read. No data is migrated, and no setting on an install changes its meaning.

## Related ADRs

- ADR-091 — superseded in part: the Decision's opening sentence, and item 4 for a call that is shown to post no text.
- ADR-078 — its rule for an input that could not be evaluated, a refusal in `enforce` and a notice in `warn`, governs a failed read here too.
- ADR-245 — the organization boundary, whose scans at a private destination read the same text.
