---
title: "ADR-257 — A Trash move is allowed wherever its target is, except a protected list and emptying the Trash"
status: Accepted — operator-approved on 2026-12-31, before the change was built
date: 2026-12-31
release: standalone fix (no milestone)
deciders: "Workspace owner (operator); design and authorship by the agent session that investigated the refusals"
tags: [hooks, block-rm-prefer-trash, autonomy-tiers, irreducible-human-tasks, tier-0, security-control-scope, deletion-guard, reversibility-cheap]
supersedes: ADR-216 in-part (Decisions 1 to 4 for a Trash move), ADR-239 in-part (Decision 3 for a Trash call)
source_observations:
  - "The operator's direction: if things that are being moved to the Trash are getting blocked, that is a failure of this tool."
  - "On one install, from August 15 to December 31, 2026, the hook refused 243 Trash commands that could be matched to their text. 110 named a target outside the workspace, 91 of them temporary files. In 133 the hook could not read how the path was written, and about 95 of those were moves of something inside the workspace, where the Trash was the approved route."
  - "The first draft of the rule covered permanent-deletion verbs only and said a Trash call is allowed. A review of that draft added the Trash refusal minutes later, on the ground that the requirement is about deletion and not the verb. The question whether a Trash move is a deletion was not listed among the choices put to the operator."
  - "On at least five occasions an agent emptied a scratch file in place after its Trash move was refused. The first report of the refusal was answered by handing the operator a permanent delete to run."
  - "The hook's own test suite asserted the refusal, so a passing suite could not show the gap."
  - "Before this record, no guard refused a command that empties the Trash through the Finder."
---

# ADR-257 — A Trash move is allowed wherever its target is, except a protected list and emptying the Trash

## Status

**Accepted.** The operator approved the design and its protected list on 2026-12-31, before the change was built.

**Numbering provenance.** The number is the next free one `release/tools/renumber-adr.py --detect` reported when this file was created. If the mainline claims it first, that tool renumbers this record.

## Context

The deletion guard has one purpose: to turn a permanent delete, which cannot be undone, into a Trash move, which can. It also refused most Trash moves outside the workspace, and any Trash move whose path it could not read. Tier-0 item 8 of the Irreducible Human Tasks recorded the outside refusal as permanent, and gave the hook's own enforcement as the reason.

That worked against the purpose. An agent that was refused the recoverable route either stopped and gave the operator the command, or found a permanent one. ADR-216 had already recorded that item 8 never says what it is scoped to, and freed one class, the auto-memory entry. The rest of the item kept the same missing reason.

A Trash move is not harmless in every case. Some things do damage before anyone restores them: the guards' own settings, a sign-in key, a whole home folder.

## Decision

1. **A Trash move is allowed wherever its target is and however its path is written.** This covers the `trash` command and the Finder delete, inside the workspace and outside it.
2. **A protected list stays refused.** It covers system folders, whole top-level and home folders, chat history, sign-in keys, and the guards' own files and settings. A folder that holds a protected item is protected too. The hook's registry entry states the list, and this record does not restate it.
3. **Emptying the Trash is refused**, through a Trash program's option and through the Finder. The Trash is the safe route only while its contents can be restored.
4. **Permanent-deletion verbs are unchanged.** `rm`, `rmdir` and `unlink` stay refused inside and outside the workspace. One that sits in a command substitution on a Trash call is refused as well.
5. **An unreadable part of a path does not refuse the move.** The hook reads such a part as empty, and as a wildcard beside the text around it. It refuses the move if either reading is on the list, or if the command names a sign-in key or a guard's file. If the reader cannot run, does not finish in time, or finds more possible targets than it reads, the move is refused.
6. **An allowed move outside the workspace leaves one log row, on a best-effort basis.** A row that cannot be written does not stop the move.
7. **Item 8 is re-scoped to match.** It covers permanent deletion outside the workspace, a Trash move of a protected item, and emptying the Trash. Item 8a covers every other Trash move, at Tier 1.

## Alternatives Considered

- **Allow a chat's own scratch folder and ask the operator about everything else.** This is the strongest losing option. It asks before touching anything the agent did not make. Rejected because the operator's direction is that a Trash move should not be stopped, because an unattended run has nobody to answer, and because how the runtime treats a hook's question inside a helper agent is not documented.
- **Allow named places only.** Rejected: a clean-up the operator has already approved would still come back as a command to run by hand.
- **Allow every Trash move, with no list.** Rejected: one move could switch off the guards that make unattended work safe.
- **Keep the refusal and improve its message.** Rejected: it leaves the operator doing work the guard exists to make safe for the agent.

## Consequences

- **+** Agents clear their own temporary files, and an approved clean-up runs without a hand-off.
- **+** The hook no longer pushes an agent from a recoverable act to a permanent one.
- **+** Emptying the Trash is refused for the first time through the Finder, and through an option that sits beside a named file.
- **−** The guard fails open for anything harmful that the list does not name. An application's support files and the scratch folder of another chat that is still running are two known examples. Each can be restored from the Trash.
- **−** A protected item that reaches the command only through a list the line does not show is not seen. Neither is a Trash call behind `find … -exec`, which hides an `rm` in the same way.
- **−** A Trash move frees no disk space until the operator empties the Trash.
- **−** The hook allows the act and does not check that anyone approved it. At Tier 1 that stays a matter of conduct.

## Reversibility

CHEAP — revert the change and republish the hook, since the installed copy is what fires. A Trash move already made is undone from the Trash until it is emptied.

## Related ADRs

- ADR-216 — freed the auto-memory entry from item 8. This record applies the same reasoning to every Trash move that is not on the protected list.
- ADR-239 — every segment of a line is judged. That still holds. Its refusal of a Trash call that names no target, or that sits on a continued line, is replaced here.
- ADR-149 — the earlier re-scope of an Irreducible Human Task drafted more widely than its reason.

## References

- #10026 — the request for this change, with the measured refusals.
- #9043 and #9048 — two clean-up stories whose sixth acceptance criterion asked for a narrower exception. Both are reworded to match this record.
