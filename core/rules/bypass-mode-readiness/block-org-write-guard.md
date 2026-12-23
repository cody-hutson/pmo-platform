<!-- reference-durability: allow-link -->
## `block-org-write-guard.sh` (BLOCK-ORG-WRITE-001..099)

| Field | Value |
|---|---|
| Hook | `.claude/hooks/block-org-write-guard.sh` |
| Matcher | Write, Edit, MultiEdit, NotebookEdit; Bash and `mcp__terminal__run_in_terminal` for the two operator-act rules only |
| Scope | Two subjects. **A file write:** what the write introduces is scanned against the protection entries of every organization but the one that owns the destination, and the fields that say who owns a record (`owner_org_id`, an Organization record's frontmatter, a project's `portfolio_id`) are compared before and after it. **A command:** an apply of the migration harness or the add-organization tool on the live projects folder, and a command that shows or accepts a finding of the at-rest organization sweep, are refused, because only the operator does either. It composes with `block-scope-segregation.sh`, which reads filings to a tracker: both ask one scan core, `lib/org-scan.sh` and `lib/org-scan.py`. |
| Class | security / floor: master-OFF never makes it inert |
| Mode | Split posture. The **always tier** (`001`, `002`, `003`, `008`, `009`, `010`, `011`, `012`) refuses at `warn` as at `enforce`. The **dial tier** (`004`, `005`, `006`, `007`) follows this hook's **own** mode file, `.org-write-guard-mode` (warn / enforce / off), never the shared `.claude/hooks/.mode`, and ships at `warn`. `off` is the operator's full stop and disables the always tier too. The enforce flip is a separate operator gate, decided on the warn-log review in [`docs/organizations.md`](../../../docs/organizations.md) § Catching crossings. |

### Rule registry

The first rule that fires decides. **From** is the smallest number of Organization records at which the rule fires.

| Rule ID | Description | From |
|---|---|---|
| BLOCK-ORG-WRITE-001 | **Always.** The write adds, changes or clears a record's `owner_org_id`, or places an existing record under another owner through its payload. Only the migration harness writes that key. Quoting the same value differently, or an empty key on a record that has none, is not a change | 1 |
| BLOCK-ORG-WRITE-002 | **Always.** The destination belongs to an organization that is `closed` or `archived`; its records are read-only. This covers its records in the projects folder and the repositories it owns | 2 |
| BLOCK-ORG-WRITE-003 | **Always.** The write introduces a **high-confidence** entry of an organization other than the one that owns the record. An entry two organizations hold, or one contained in (or containing) an entry of the record's own organization, never counts | 2 |
| BLOCK-ORG-WRITE-004 | **Dial.** The same with a **fuzzy** entry | 2 |
| BLOCK-ORG-WRITE-005 | **Dial.** The write introduces any organization's entry, and no organization can be shown to own the destination: a neutral page, a record whose owner cannot be read, a record with no owner, or a file outside the workspace | 2 |
| BLOCK-ORG-WRITE-006 | **Dial.** No entry was found, but the existing record has no owning organization, or the write creates a file in a project that has none | 2 |
| BLOCK-ORG-WRITE-007 | **Dial.** The write could not be checked: the record's owner cannot be read, the number of organizations is in doubt, the protection list is absent, unreadable, carries no organization tags or holds a malformed header, or a part of the scan core is missing or gave no answer. A list that cannot be used is reported for a write anywhere: a record, a platform file, or a file outside the workspace. Never a silent pass: it leaves a log row, or the message alone, saying so, when the row cannot be written | 2; 1 when the scan core is missing |
| BLOCK-ORG-WRITE-008 | **Always.** The write creates a shared record (Person, System, Vendor, Portfolio) or a shared page under `_pmo/` with no owning organization | 2 |
| BLOCK-ORG-WRITE-009 | **Always.** The write changes the frontmatter of an Organization record, a damaged one included, creates one, or turns another record into one. Repairing a damaged record is the operator's edit, by hand. The text below the frontmatter is open | 0 |
| BLOCK-ORG-WRITE-010 | **Always.** The write changes an existing project's `portfolio_id` so that the project's organization changes. A change between two portfolios of one organization is allowed | 2 |
| BLOCK-ORG-WRITE-011 | **Always.** A command names the migration harness or the add-organization tool, spells `--apply` or a shortening of it, and gives a `--root` that is the live projects folder, holds it, lies in it, or cannot be known from the text. A preview, `--verify`, `--self-test`, and an apply on a literal folder outside the projects folder are allowed | 0 |
| BLOCK-ORG-WRITE-012 | **Always.** A command names the at-rest organization sweep and spells an option that shows or accepts a finding (`--show`, `--accept`, `--accept-current`, or a shortening of one). A plain sweep and its `--self-test` are allowed, and so is a command whose every program only reads text or records a commit (a search, a commit message). A command that cannot be read that plainly is refused | 0 |

### Posture and coverage — block-org-write-guard.sh

**What a write introduces.** The guard rebuilds the text the file will hold and scans that. An entry counts when at least one of the lines it sits on is new, and it may be wrapped onto the next line or spaced with tabs, double or no-break spaces. An accented letter is one letter, whether the text or the list stores it as one character or as a letter and an accent. An unrelated edit of a file that already carries an entry is therefore not stopped, and the entry it already carries is the at-rest sweep's to report. When an edit cannot be rebuilt, each new text it brings is scanned on its own and counts as introduced.

**Names count too.** The name of every file and folder the write creates is read by the same matching, under the same rules (`003`, `004`, `005`). In a name, a run of hyphens, underscores, dots or spaces is one space, and a capital letter separates nothing. An entry with a dot between two letters or digits, such as a domain, keeps its dots there: `example.org` is found in `notes example.org.md` and not in `Example organization.md`. A file or folder that is there already is not this write's doing, so an edit in a folder whose name carries an entry is not stopped, and neither is a new file there with an ordinary name. Names are read from the projects folder down, or from the workspace folder down, never the part above. For a destination outside both, only the names that do not exist yet are read.

**How many organizations there are.** The guard reads two numbers before any Python starts: the files in `_config/` that are an Organization record or a damaged one, by the test the platform's record readers use ([the write-back contract](../../standards/portfolio-writeback-contract.md) § 8.1), and the organizations shown. An organization is shown by its id in a header of the protection list, or in the `organization_id` or `owner_org_id` of any page in a record's place, whatever that page says it is. Two or more by either number and the write is evaluated. The scan core then compares the ids with the records themselves, never one number with the other: a list that names one organization and a record of another are two, and a superseded organization and its successor are one. When something shows an organization the resolver does not read, or a record folder cannot be read, the number is in doubt: `007`, never "one organization". An id shown never makes a page a record.

**Scope is the session or the destination.** The guard calls the scope library's predicate, not its gate: a file write is evaluated when either the session's working directory or the destination is inside the governed root, so a session rooted elsewhere cannot write into a record unseen. The operator-act rules apply wherever the session is rooted: `011` reads its scope from the `--root` value, and `012` asks only whether the command could run the sweep.

**Operator acts are a table.** Each act is one line: the tools that perform it, the options that make it an act, and a test of its scope. A command is read as sent and again with its quotes and backslashes removed, so an option split by quoting is still seen.

**Fail direction.** A missing dependency helper or `jq` denies under `enforce` and degrades with a notice under `warn` or `off`, as in the rest of the mode-capable cohort. A scan core that is missing or fails is `007`. So is a protection list that cannot be used in full: the entries that can be read are still scanned, and a hit in one of them still decides. The operator-act rules need no part of it.

**What a row holds.** `org-write-guard-warn-log.jsonl` holds the rows of dial-tier rules at `warn`; `block-log.jsonl` holds every refusal. A row carries the rule, the tool, a reason and a cause from a fixed vocabulary, and a digest. The digest is `-` when the evidence is a path that carries an entry, because a digest of a short path can be matched by guessing. When a row cannot be written, the message says that it is the only record. No row and no message names an organization, an entry, a path or a command.

**Escapes.** `.claude/scope-segregation-allowlist.txt`, shared with the filing guard, exempts a verified false positive; it does not reach the ownership rules (`001`, `002`, `006`, `008` to `012`). `CLAUDE_HOOK_BYPASS=1` and `.org-write-guard-mode=off` are the operator's.

### Residuals — block-org-write-guard.sh

What the guard does not see, and what shows it happening. The hook's header carries the same list.

| # | Residual | Monitor |
|---|---|---|
| 1 | Shell writes | the at-rest sweep reads every file under the projects root and each organization's owned paths, whatever its placement (an active or a closed organization, neutral, or unplaceable); a sweep finding of any kind with no guard row for that file is a shell-write signal. A shell write the sweep does not read has no at-rest monitor: outside those roots, a symlink's target, a git-ignored file in an organization's own repository, or the inside of a not-text file, whose name the sweep does read. A write the sweep reads but does not report is counted, not reported: a fuzzy-only entry, or one organization's entries in a file nothing places. Commits to the platform repository are the commit-time PII hook's. A sweep finding in an operations record with no guard row also signals an out-of-scope session. |
| 2 | Document writes through an MCP server, trackers aside (the filing guard reads those) | reviewed at each Stage 13 close |
| 3 | The hook-bypass variable | `bypass-log.jsonl` rows naming this hook, at each review |
| 4 | The agent memory store, outside the workspace root | the count of rows reading `unplaceable` / `outside-root` |
| 5 | A subagent whose tool calls run no PreToolUse hook | the platform's subagent hook-inheritance work item, which owns the gap and its probe |
| 6 | Roster names the protection list holds in its neutral block, which no scan uses | deploy check 84's `roster-unassigned` count |
| 7 | A filing to the tracker of a closed or an archived organization | owned by the organization-closure milestone; the filing guard does not test the state until it ships |
| 8 | Operator configuration outside the workspace root | the count of rows reading `unplaceable` / `outside-root`; closes when configuration is held per organization |
| 9 | The program-wide corrections file, which no organization owns | the count of rows reading `neutral` / `program-corrections`, and the sweep's neutral partition count |
| 10 | An agent's apply that spells no visible `--apply` (a variable, a glob, a brace, `printf` or `xargs`; a copied, renamed or linked tool; an import of the module), or a renamed terminal-panel tool | harness journal `intent` rows with `agent_session: true` that carry an applied act. The flag can be removed with `env -u`, so its absence proves nothing |
| 11 | A session that loads no hooks, on an install without the re-homed wiring | the `INSTALL-HOOK-WIRING-REHOME` verdict at each review, and a sweep finding with no guard row |
| 12 | Placement moves the field compare does not see: a Portfolio state change that re-homes the projects carrying no `portfolio_id`, or a new `PROJECT.md` that claims a folder of files | the sweep's cross-organization findings |
| 13 | An agent that shows or accepts a sweep finding through a spelling `012` cannot read (a script file, an alias, a copied or renamed tool, an import of the module) and removes the agent-session marker the sweep itself refuses on | the process names on each line of the sweep's access journal, and the `ACCESS` row of its report |
| 14 | An organization whose record is gone or cannot be recognized as one, and that nothing else names any more: no header of the protection list, and no key of a page in a record's place. Or the whole `_config` folder is gone, and the list names one organization or none | the number of organizations, lower than at the last warn-log review: `organizations=` on the `SCOPE` row of the at-rest sweep's report, and `head(s)` on the `OK` line of deploy check 84, which says there are no Organization records when the folder is gone |

**Design source.** {{ADR:organization-write-guard}}, under [`core/ADRs/`](../../ADRs/README.md), which extends the founding organization-boundary record. See [`§ CLAUDE_HOOK_BYPASS Escape Hatch`](../bypass-mode-readiness.md) for the operator escape this hook honors.
