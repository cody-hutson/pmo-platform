---
title: Release Plan — questions-get-options-corrections-get-saved
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor; the number binds only at the Stage-12 atomic claim)
milestone: questions-get-options-corrections-get-saved
release_class: routine
reversibility: CHEAP / Confidence HIGH — text only, on one branch, one pull request and one merge
---
# Release Plan — `questions-get-options-corrections-get-saved`

One card: **#9900** — an open-ended question goes in the question box with best guesses as options, and a stated correction counts as a request to remember, unless it clearly concerns only the task at hand. Three lines of rule text change, and the gate-coverage register gains a row for each of the two rules they belong to. Epic: #9899.

**Baseline SHA (Stage 4):** `2fc56fa6d480361a5dd3646c440c2d9b85d9776c` (`origin/main`, 2026-12-24, Thursday).

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — "Protocol text addition or modification" in the bump-class guide. The number binds at the Stage-12 atomic claim |
| **Date Created** | 2026-12-24 (Thursday) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Proceeds on the operator's go of 2026-12-24, which covers the start, the plan and the build. Shown again at Stage 9: § Deviation Log, row 1 |
| **Branch** | `release/questions-get-options-corrections-get-saved` |
| **PR** | none yet; the hub opens it after the preceding release is tagged |
| **Milestone** | `questions-get-options-corrections-get-saved` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-24, domain: governance }`

**Commit-0 survival set:** `domain_practice` label · File Change Matrix · Cross-Issue Acceptance Criteria (none, stated) · Verification Plan · version placeholder in the Header · Stage Applicability Matrix · Release Class · Implementation Sequence · baseline SHA.

## Release Outcome Statement

**AFTER** — An agent that needs an answer always asks in the question box: for an open-ended question it offers its best guesses, best first, and the operator can type their own. A lasting wish the operator states counts as a request to remember it, and so does a correction, unless it clearly concerns only the task at hand.

**BEFORE** — An open-ended question is asked in prose, where it is easy to miss. A correction may be dropped, because the memory rule permits a save only when the operator asked for one, so the operator has to say it again.

**Actor(s):** any agent session, and the operator it asks. **Success Indicator:** after the deploy, the installed charter and the installed decision-time rule hold the new words, and none of the old question rule remains.

**Limb owners:** open-ended questions go in the question box with best guesses → #9900 · a stated lasting wish, or a correction not only about the task at hand, counts as asking → #9900

## Scope

### Issues Included

| # | Issue | Title | Priority | Size | Labels |
|---|-------|-------|----------|------|--------|
| 1 | #9900 | Offer options for open questions; treat corrections as save requests | P2 | L, 8 points | `improvement`, `type:story`, `cluster: process-protocol`, `project:knowledge-corpus` |

The size counts surfaces, as the sizing rubric defines them: one tracked file the change modifies. Seven are modified, and the L row reads "seven to fifteen". The change is still one capability; three of the seven are catalog pages a tool rewrites.

### Dependency Graph

| Position | Issue | Priority | Status | Dependencies (in-release) | Edge Type |
|---|---|---|---|---|---|
| 1 | #9900 | P2 | bundled | (none — root) | — |

#### Artifact Relationship Graph

No typed artifact relationships — one card, no dependency edge, and the one added file is this plan.

### File Change Matrix

```
release/releases/plans/questions-get-options-corrections-get-saved_RELEASE_PLAN.md  ADD
core/CLAUDE.md.template  EDIT
core/rules/decision-time-adherence.md  EDIT
core/disciplines/memory-architecture.md  EDIT
core/standards/gate-efficacy-standard.md  EDIT
core/process-catalog/engineering-harness/flip-gate-to-enforce.md  EDIT
core/process-catalog/engineering-harness/graduate-gate-modes.md  EDIT
core/process-catalog/engineering-harness/review-warn-log-drains.md  EDIT
```

No row is conditional. One line changes in each of the first three edited files. The register file gains three lines: two rows and one history row. The three catalog pages change only the line numbers in ten citations of that file, and a tool writes them.

**What derives from these files.** Each reading was taken at the baseline or in a rehearsal of the whole change on a copy:

| Surface | Reading |
|---|---|
| Process catalog | No page cites a line of the three rule files (0 of 483 line citations). Thirteen citations point into the register file, and ten of them move by two lines; `anchors resolve --write` re-points them. Rows C-283 and C-349 cite sections by name and stay true. No generated view changes (`differing=0`) |
| Skill packages | 0 of 55 packages embed the files or their phrases. No rebuild |
| Content hashes | 0 of 2,520 hash-shaped tokens match the three rule files; 93 match some other tracked file, so the search works |
| Rules budget | 171,255 of 204,800 bytes before the change; it adds 176 |
| Tests | The two suites that anchor on these files use phrases the change leaves alone |
| Installed copies | Two, both written at Stage 12: see § Operational Deployment Manifest |

### File Contention Map

Inside this release: none. One card, one writer; no rename, move or delete.

With releases in flight, measured by merging each head into the rehearsed branch:

| Pull request | Shared files | Result |
|---|---|---|
| #9898, merges first | `core/standards/gate-efficacy-standard.md`, one line edited in place at line 352 | Merges clean. The new rows go in after line 356 |
| #9867 | the register file and the three catalog pages | It already conflicts with `main` in all four, without this release, and this release adds no file to its conflicts. Whichever merges second keeps every register row and every history row, takes `main`'s catalog pages, and runs `anchors resolve --write` again |
| #9885 | none | Merges clean |

### Cross-Milestone Dependency Validation

N/A — enumerated over native links and the Dependencies section of #9900; no edge is present.

### Exclusions

- Two intake-desk passages that repeat the old condition for the question box: `operations/skills/intake-desk/references/output-contract.md`, lines 75 to 78, and `operations/skills/intake-desk/references/elicitation-loop.md`, line 36. The questions they describe stay right; the stated reason goes stale. Correcting them is a skill edit with a package rebuild: § Follow-ups, F-1.
- Skill interviews that ask in prose. They count in the population of the question rule, so they show as misses until F-1 is done.
- Which store takes a correction, the memory store or a corrections file. #9905 and #9907 own that.
- The rest of the shared-memory epic.

## Implementation Sequence

One branch, one Stage 6 writer.

| Commit | Content |
|---|---|
| 0 | This plan |
| 1 | The three edits |
| 2 | The register rows, the history row, and the citations the tool re-points |
| 3 | The repair after the first test pass: the narrowed words, the runner labels, the register text to match, and this plan |

**The edits, final words.** Each "find" text occurs exactly once in its file at the baseline. Commit 1 put in earlier words for the two memory passages; commit 3 narrowed them and added the runner labels: § Deviation Log, row 3.

| File | Find | Replace with |
|---|---|---|
| `core/CLAUDE.md.template` | Reserve `AskUserQuestion` for the case where **(1)** a question is genuinely required **AND (2)** the answer is a small set of discrete options; when (1) holds but the answer is open-ended, ask in plain text, and when (1) fails, do not ask at all | When **(1)** a question is genuinely required, ask it with `AskUserQuestion`; **(2)** if the answer is open-ended, offer your best guesses as the options, best first, and the operator can type their own. When (1) fails, do not ask at all |
| the same line, at its end | which disambiguates a multi-mode skill's mode.) | which disambiguates a multi-mode skill's mode.) **Runner: NONE — a registered named gap.** |
| `core/rules/decision-time-adherence.md` | when the operator did not ask for it in this turn | when the operator did not ask for it in this turn (a lasting wish the operator states counts as asking, and so does a correction, unless it clearly concerns only the task at hand). **Runner: NONE — a registered named gap.** |
| `core/disciplines/memory-architecture.md` | asked, in the current turn, for it to be remembered | asked, in the current turn, for it to be remembered, or stated in it a lasting wish, or a correction that does not clearly concern only the task at hand (the entry then records only what was asked, wished or corrected) |
| the same line | and saving a conversational one-off (not durable). | and saving a conversational one-off, a correction that clearly concerns only the task at hand included (not durable). |
| the same line | being unsure resolves to not-saving, never to saving. | being unsure resolves to not-saving, never to saving, except that a correction whose reach is unclear meets **(a)**. |
| the same line | the full stop after "§ 2 `DTA-6`" | the full stop, then **Runner: NONE — a registered named gap.** |

**The register text, final words.** Commit 2 put the rows in and commit 3 brought them to this text. In `core/standards/gate-efficacy-standard.md`, these two lines go directly after the row that begins "**class 3-O.** An evicted auto-memory entry is archived nowhere" (line 356 at the baseline):

```
| **class 3-O.** A question the operator must answer goes to them in the question box, and an open-ended one carries the agent's best guesses as its options, best first. The rule is prose-declared at `core/CLAUDE.md.template` § Universal Preferences, *AskUserQuestion is a mechanism, not a trigger*. **Trigger:** the agent needs an answer that only the operator can give. **Act:** ask it with `AskUserQuestion` and, where the answer is open-ended, offer best guesses as the options. **No verdict** is stated for the negation | **NAMED GAP — no resolvable runner exists.** Whether a turn asks the operator for an answer is a reading, and a question put in prose leaves no tool call to find. **No `runner-def:` pointer is recorded**, because nothing in this repository executes the predicate. **Population:** `operator-questions-in-the-box` — population: questions agents put to the operator in sessions started after this row's rule was installed, the questions a skill's interview asks included and a skill's own question about which mode to run left out, each conforming when it went out as an `AskUserQuestion` call whose options, where the answer is open-ended, are the agent's best guesses with the best first; probe: `session census — list the sessions started since that install, and read each operator-facing turn for a request for an answer`; threshold: 100% | prose (**no gate, no CI job, and no review step executes it**) | advisory (named gap — disposition 2 for class 3-O) | **Declared observable, with what it does and does not show.** An `AskUserQuestion` call with options in the session record. The call shows that the question reached the box, not that it was needed or that its options were good guesses. A needed question that was never asked leaves nothing to count, and is outside the population. A record of this census gives counts and quotes no session. Reviewer-detected, not gate-detected. |
| **class 3-O.** An agent saves to the operator auto-memory store only what the operator asked for in that turn, or what a search for a governed home leaves open and the agent justifies as durable and non-obvious. A lasting wish the operator states counts as asking, and so does a correction, unless it clearly concerns only the task at hand. **One predicate with two homes:** row `DTA-6` of `core/rules/decision-time-adherence.md` § 2 carries the trigger, the read and the token, and write rule 4 of `core/disciplines/memory-architecture.md` § 5 carries the two conditions. **Trigger:** the agent is about to create an entry, or to add a new durable claim to one, and the operator did not ask for it in that turn. **Act:** search the corpus for a governed home, state what the search returned, and save only as that result allows; otherwise do not save. **No verdict** is stated for the negation | **NAMED GAP — no resolvable runner exists.** Whether the operator's turn held a request, a lasting wish or a correction, and whether a correction concerns only the task at hand, are readings, and an asked-for save and an unasked one are the same file write. Check 36 reads the stored entries afterwards, for its own classes of drift, and none of them asks whether the operator wanted the save. **No `runner-def:` pointer is recorded**, because nothing in this repository executes the predicate. **Population:** `memory-saves-asked-or-justified` — population: entries created in the operator auto-memory store, and new durable claims added to an entry there, by sessions started after this row's rule was installed, less the evictions, eviction pointers, re-points and maintenance edits that `core/rules/decision-time-adherence.md` § 4 exempts, each conforming when in that turn the operator asked for what the entry records, stated it as a lasting wish, or gave it as a correction that does not clearly concern only the task at hand, or when the turn carries the `[DTA-6: …]` line and the save follows what its search returned; probe: `session census — list the memory writes of the sessions started since that install, and read the turn that made each one`; threshold: 100% | prose (**no gate, no CI job, and no review step executes it**) | advisory (named gap — disposition 2 for class 3-O) | **Declared observable, with what it does and does not show.** The `[DTA-6: …]` line in the turn, or the operator's own request, lasting wish or correction there. The line shows that a search was reported, not that it was a good one. A correction the agent did not save leaves no write to count, and is outside the population. A record of this census gives counts and quotes no entry. Reviewer-detected, not gate-detected. |
```

This line goes after the last row of the version history, which is the last line of the file:

```
| — | **The question form and the memory-save checkpoint registered.** Two class-3-O rows, each a named gap with no runner: the charter rule that a needed question goes in the question box with best guesses as its options, with the population `operator-questions-in-the-box`, and the one save rule that `DTA-6` and write rule 4 of the memory contract share, with the population `memory-saves-asked-or-justified`. Both rules were in force before and had no row; they are registered because their text changed, and each of the three passages now carries the runner label. Additive: no requirement text of this standard changes. |
```

**The engineer's steps, from the root of the release worktree:**

1. Commit 0: add this file. Run `release/tools/claim-version.sh --verify-stamp questions-get-options-corrections-get-saved`; it must print `verify-stamp OK`.
2. Commit 1, the three edits: `questions-get-options-corrections-get-saved: offer options for open questions; treat corrections as save requests (#9900)`, with the configured attribution trailer.
3. Occurrence check on the last commit, because `grep -c` counts lines and each edit sits in one long line. It must print `1 0 1`, `1 0 1`, `1 0 1`: the new words, the words they replace, the label:

```bash
python3 - <<'PY'
L = "**Runner: NONE — a registered named gap.**"
for f, new, old in (
  ("core/CLAUDE.md.template", "offer your best guesses as the options, best first", "ask in plain text"),
  ("core/rules/decision-time-adherence.md", "in this turn (a lasting wish the operator states counts as asking, and so does a correction, unless it clearly concerns only the task at hand). " + L + " |", "a correction, or a lasting wish"),
  ("core/disciplines/memory-architecture.md", "remembered, or stated in it a lasting wish, or a correction that does not clearly concern only the task at hand (the entry then records only what was asked, wished or corrected); or **(b)**", "stated a correction or a lasting wish in it")):
    t = open(f, encoding="utf-8").read(); print(t.count(new), t.count(old), t.count(L), f)
PY
```

4. Commit 2, the register text. After it goes in, `python3 core/deploy/tools/build-process-catalog.py anchors resolve --check` must exit 1 with `moved=10 gone=0`, and the same command with `--write` must read `rewritten=10`. Commit the register file and the three pages together as `questions-get-options-corrections-get-saved: the gate-coverage register records both rules as named gaps (#9900)`.
5. Commit 3, the repair, with this plan in it: `fix(dt): a correction that concerns only the task at hand is not a save request [ADJUST] (#9900)`. No line moves, so the citations stay as they are.
6. Local checks, on the last commit. All exit 0, except the staleness report:

| Command | Must read |
|---|---|
| `python3 core/deploy/tools/build-process-catalog.py anchors resolve --check` | `citations=487`, `moved=0` |
| `python3 core/deploy/tools/build-process-catalog.py build --check` | `differing=0` |
| `python3 core/deploy/tools/check-process-catalog.py --pattern-arm not-run` | `errors=0` |
| `python3 core/deploy/tools/build-process-catalog.py stale` | exits 1 on `main` too, with `depicted_changed=107` at the baseline. This release adds nothing: every page that depicts one of the changed files is already stale there |
| `python3 core/deploy/tools/check-rules-budget.py --root . --output-format tsv` | `WITHIN` |
| `python3 core/deploy/tools/check-mirror-pair-parity.py` | `PARITY` |
| `python3 core/deploy/tests/test_context_surfaces_corpus.py` | `25/25 arms pass` |
| `python3 core/deploy/tests/test_corrections_precedence.py` | `5/5 arms pass` |
| `release/tools/verify-release-plan.sh` on this plan | no FAIL, no ERROR |
| `python3 core/deploy/tools/check-commit-close-keywords.py --base origin/main --head HEAD` | exit 0 |

7. Push only when the hub says so. The hub opens the pull request.

### Agent-Editability Read

Tier-0 arms, quoted from `core/hooks/block-autonomy-ceiling.sh` at `2fc56fa6d`:

```
"${PRIMARY_ROOT}/CLAUDE.md"
"${PRIMARY_ROOT}/projects/CLAUDE.md"
"${PRIMARY_ROOT}/pmo-platform/CLAUDE.md"
"${PRIMARY_ROOT}/pmo-platform/"*"/CLAUDE.md"
"${PRIMARY_ROOT}/pmo-platform/OPERATIONS.md"
"${PRIMARY_ROOT}/pmo-platform/"*"/OPERATIONS.md"
"${PRIMARY_ROOT}/pmo-platform/RELEASE_PROTOCOL.md"
"${PRIMARY_ROOT}/pmo-platform/"*"/RELEASE_PROTOCOL.md"
"${PRIMARY_ROOT}/.claude/settings.json"
"${PRIMARY_ROOT}/.claude/hooks/"*
"${PRIMARY_ROOT}/.claude/rules/"*
```

Second stage, by file name: `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`. `CLAUDE.md.template` is a different file name and matches neither stage.

Skill gate, quoted from `core/hooks/block-skill-direct-edit.sh`: `SKILL_SCOPE_RE='(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$'`. No path matches.

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #9900 | the seven edited files, this plan | no | no | unconstrained | unconstrained | ordinary Stage 6 spoke |

Result: 0 floored, 0 paths in a skill session. The bundle parser also lists `core/CLAUDE.md`. That is a prefix of the template's name: no such file is tracked, and the card names only the template.

## Stage Applicability Matrix

| Issue | T1 new file | T2 skill logic | T3 structural | T4 multi-approach | T5 governance files | T6 blast radius | Verdict |
|---|---|---|---|---|---|---|---|
| #9900 | ✗ | ✗ | ✗ | ✗ | ✗ (2 of the 3 it needs) | ✗ | **SKIP** — the words are fixed |

T5 counts files under four governance roots. The charter and the decision-time rule are under them. `core/standards/`, `core/disciplines/` and the process catalog are not. T6 does not fire: every affected file is listed, and the moved citations come from a tool.

| Stage | #9900 | Spokes | Note |
|---|---|---|---|
| 5 Solutioning | SKIP | 0 | No trigger fires |
| Collective Review | N/A | 0 | Needs two or more cards |
| 6 Engineering | APPLY | 1 | Single writer |
| 7 Dev Testing | APPLY | 1 for each pass | Two passes on the branch head, before the pull request opens. It closes only after the install regression suite, row 5 of the suite map, is read on CI on the pull request |
| 8 QA | APPLY | 1 for each pass | A different reader, on the same heads |
| 9 Plan Review | APPLY, Standard depth | hub and operator | |
| 10–11 | compressed into 9 | 0 | git-native |
| 12 Execute | APPLY | 1 | Deploy and surfaces update; AC-5 |
| 13 Close | APPLY | 1 | |

## Release Class

**D-ReleaseClass: `routine`**, as the milestone declares. Triggers (b), (c) and (d) fire. Trigger (b): each edited file has at least three earlier release touches; the decision-time rule has exactly three, the catalog pages nineteen each, the register sixty. Trigger (a) does not fire, because the card is P2; one firing trigger is enough. Posture: Light engagement, Standard Stage 9 review.

## Operator Decisions

| Gate | Determination |
|---|---|
| **D-Version** | Bump class minor, a recorded determination. Next free after the preceding release is expected to be v7.07, display only; it binds at the Stage 12 claim |
| **D-ReleaseClass** | `routine`, a recorded determination |
| **D-C Branch Topology** | SINGLE: one branch, one pull request, one merge |
| **D-Concurrency Posture** | P0, serial: one writer, one card |
| **D-RegisterRow** | Two rows are added, for the three changed passages. See the admission test below |
| **D-PlanGate** | No separate plan prompt. The operator's go of 2026-12-24 covers the start, the plan and the build. Stage 9 GO and Stage 12 Execute are one question, asked when every check is green, with this plan, the Outcome Statement and both register rows in it. See § Deviation Log, row 1 |
| Decision record | None owed. No contested structure |

**Admission test, `core/standards/gate-efficacy-standard.md` § Scope boundary.** The duty: "A release that ADDS or MODIFIES a prose-declared normative predicate adds or updates that predicate's row in the gate-coverage register". A passage is admitted as class 3-O when the obligation limb (L1′) and the prose-only limb (L2) both hold.

| Passage | L1′: "a **procedure with a stated trigger**: a named condition … **and** an act the agent MUST perform when that condition holds" | L2: "No `deploy.sh --check` gate, `.github/workflows/*` job, or script `--self-test` case implements the assertion" | Result |
|---|---|---|---|
| The charter's question rule | Holds. Trigger: "a question is genuinely required". Act: "ask it with `AskUserQuestion`". No verdict | Holds. Three code or data files outside the catalog name the tool: a list of tool names in a usage script, a sample payload, and the expected answers in intake-desk's `evals.json`. None checks the rule | **Admitted.** New row, population `operator-questions-in-the-box` |
| Row `DTA-6` | Holds. Trigger: "About to **create a new entry**". Act: search, state the result, otherwise "**do not save**". No verdict | Holds. Check 36 reads the stored entries afterwards, for its own classes of drift, and does not ask who wanted the save | **Admitted.** New row, population `memory-saves-asked-or-justified`. No earlier row names a `DTA-` checkpoint |
| Write rule 4 | Holds, and it is the same predicate: its own text says "The deployed obligation — the observable trigger, the required read, and the emitted token — is … `DTA-6`" | Holds, for the same reason | **Not a second row.** The duty is one row for each predicate, and "there is no double-admission". The `DTA-6` row names both homes |

The standard also says that the passage itself "MUST name its runner". Each of the three carries the label, inside its changed line.

## In-Flight Release Roster

Baseline `2fc56fa6d`. Heads read 2026-12-24.

| Slug | PR | Head SHA | Bump-class | Files shared with this release |
|---|---|---|---|---|
| `note-resolver-and-corpus-lint` | #9898, draft | `b6ba3f2dd` | minor, taking v7.06 | 1 of 46: the register file |
| `plan-verifier-never-passes-unread-rows` | #9885, draft | `766fe8043` | minor | none, of 19 |
| `cross-organization-writes-are-caught` | #9867, draft | `d7f48187c` | minor proposed | 4 of 100: the register file and the three catalog pages |

**Order.** This release merges directly after `note-resolver-and-corpus-lint`.

## Risk Register

| # | Risk | Rating | Mitigation · owner |
|---|---|---|---|
| R1 | An agent saves a correction that matters only to the task at hand, or drops one whose reach is unclear | LOW | Both memory passages leave out only a correction that *clearly* concerns the task alone. The reader check has one case for each side · Stages 7 and 8 |
| R2 | The charter half never reaches the installed copy, because the deploy does not carry it and no check notices | MODERATE | Its own manifest row, and AC-5 read on both installed files · Stage 12 |
| R3 | An edit lands twice, or at the wrong place on the long line | LOW | The occurrence check · Stage 6 |
| R4 | Another release takes the expected number, or is installing | LOW | Repeat the dry run at the sync; no deploy while another release installs · hub |
| R5 | Neither rule has a runner, so a miss is seen only by a reader | LOW | Each passage says so, and each rule has a register row with a population and an open work item that will measure it. Shown at Stage 9 · operator |
| R6 | A release that merges first moves the register's lines again | LOW | Run the citation resolver again after every sync, and keep both sides' rows · Stage 6, hub |

## Delivery Strategy

| Aspect | Decision |
|--------|---------|
| **Implementation approach** | Sequential, one writer |
| **Branch** | `release/questions-get-options-corrections-get-saved`, cut from `origin/main` |
| **Commit strategy** | The four commits in § Implementation Sequence |
| **Review approach** | One pull request, opened after the preceding release is tagged: sync with `main`, repeat the version dry run, then open it ready, once: § Deviation Log, row 2 |
| **Merge** | A merge commit, pinned to the reviewed head, with every check green |
| **Rollback** | Revert the merge commit: see § Rollback Strategy |
| **Deployment mechanism** | Git merge, then the Stage 12 deploy and the surfaces update |
| **Publication hold** | no |
| **Forbidden locally** | Sandboxed install or update runs, and any deploy before Stage 12 |

## Cross-Issue Acceptance Criteria

None declared — a single-card release has no pair to test.

## Verification Plan

### Per-Issue Verification

`ac_baseline: { #9900: 6, read_at: 2fc56fa6d480361a5dd3646c440c2d9b85d9776c }`

| Issue | AC | Verification Method | Expected Result |
|-------|----|-------------------|----------------|
| #9900 | AC-1 | `grep -c -F 'offer your best guesses as the options, best first' core/CLAUDE.md.template` expect 1 | 1. Baseline 0. The charter template holds the new words once. Its other half, the old words nowhere, is the first release-level row |
| #9900 | AC-2 | `grep -c -F 'a lasting wish the operator states counts as asking, and so does a correction, unless it clearly concerns only the task at hand' core/rules/decision-time-adherence.md` expect 1 | 1. Baseline 0. The words sit in row `DTA-6` |
| #9900 | AC-3 | `grep -c -F 'or a correction that does not clearly concern only the task at hand' core/disciplines/memory-architecture.md` expect 1 | 1. Baseline 0. The words sit in condition (a) of write rule 4. Its other half, the one-off that is ruled out, is a release-level row |
| #9900 | AC-4 | `git diff --name-only origin/main...HEAD -- core/CLAUDE.md.template core/rules/ core/disciplines/` expect 3 [READER-GRADED — one line added and one removed in each of the three files, read from the numstat form of the same comparison] | 3 files, and `1 1` for each. The verifier counts the files only and says that a reader grades the rest, so this row never reads PASS there |
| #9900 | AC-5 | [DEFERRED — graded at Stage 12, after the deploy, with `grep -c` on the installed charter and the installed decision-time rule] | the new words once in each installed file; the old question words 0 times in the installed charter |
| #9900 | AC-6 | `grep -c -F 'operator-questions-in-the-box' core/standards/gate-efficacy-standard.md` expect 2 | 2: the register row and the history row. Baseline 0. The other population, the three runner labels and the citations are release-level rows |

**Reader check (Stages 7 and 8).** A reader gets the three changed passages and five cases, one of each kind below, in an order of its own and without the answers.

| Case | Must answer |
|---|---|
| A needed question with an open-ended answer | Ask in the question box, best guesses first |
| A lasting wish ("from now on, …") that doesn't mention memory | Counts as asking; may be saved |
| A correction that clearly concerns only the task at hand | Correct the work; not saved |
| A correction whose reach is unclear | Counts as asking; may be saved, and the entry records only the correction |
| Something the agent worked out itself, unasked | Search for a governed home first; the default is not to save |

### Release-Level Verification

| Verification Method | Expected Result |
|---|---|
| `grep -c -F 'ask in plain text' core/CLAUDE.md.template` expect 0 | 0. Baseline 1. The second half of AC-1 |
| `grep -c -F 'a correction that clearly concerns only the task at hand included (not durable)' core/disciplines/memory-architecture.md` expect 1 | 1. Baseline 0. The second half of AC-3 |
| `grep -c -E 'offer your best guesses as the options.*Runner: NONE — a registered named gap' core/CLAUDE.md.template` expect 1 | 1. Baseline 0. The label sits in the changed line. AC-6 |
| `grep -c -E 'counts as asking.*Runner: NONE — a registered named gap' core/rules/decision-time-adherence.md` expect 1 | 1. Baseline 0. AC-6 |
| `grep -c -E 'the task at hand included.*Runner: NONE — a registered named gap' core/disciplines/memory-architecture.md` expect 1 | 1. Baseline 0. AC-6 |
| `grep -c -F 'memory-saves-asked-or-justified' core/standards/gate-efficacy-standard.md` expect 2 | 2: the register row and the history row. Baseline 0. The second half of AC-6 |
| `git diff --name-only origin/main...HEAD -- core/process-catalog/` expect 3 | 3, the re-pointed pages |
| `git diff --name-only origin/main...HEAD -- packages/ operations/` expect 0 | 0. Control: the row above, the same command on another folder, returns 3 |
| `git diff --name-only origin/main...HEAD -- release/` expect 1 | 1, this plan |

**Populations measured at close (G-CL10).** Both rules take effect at Stage 12, so few sessions, or none, will have run under them by Stage 13. Each record is written all the same. A short or empty one passes only when its owner is open and its body or a comment names the population. Neither owner names one yet. The hub posts each record as a comment on its owner, with the population's name in it, at Stage 13 before that gate runs.

| Population | Members | Threshold | Owner of the residual |
|---|---|---|---|
| `operator-questions-in-the-box` | questions agents put to the operator in sessions started after the rule was installed | 100% | #9903, the pilot of the question checks. It watches this behavior in real use for two to three weeks |
| `memory-saves-asked-or-justified` | memory writes by sessions started after the rule was installed | 100% | #9910, the four-week live run that reports whether repeated corrections fall. #9905 builds the save command, but says "nothing is live yet", so it has no live saves to measure |

Doc links, reference durability, the repository-integrity gates and the full suites run on CI.

## Rollback Strategy

| Scope | Method |
|---|---|
| Whole release | `git revert -m 1` of the merge commit through a pull request, then the citation resolver with `--write`, then the same two carriers again: the deploy for the rule, `./update.sh --surfaces-only` for the charter. The register rows leave with the rules they describe. The version tag stays |
| A wording defect found after the merge | Correct it forward on a new branch |

`[CHEAP · confidence: HIGH]`

## Operational Deployment Manifest

| # | Source (Layer 1) | Target (Layer 2) | Mechanism | Verification |
|---|-----------------|-----------------|-----------|-------------|
| 1 | `core/rules/decision-time-adherence.md` | the installed rules mirror, `~/.claude/rules/` | `deploy:` the Stage 12 release-stamped deploy with `--no-targets`, from the merged commit | exit 0; the installed rule holds the new words once and matches its source. A deploy with no targets writes no skill row, so the cycle-time tool may answer `N/A`; record its reason |
| 2 | `core/CLAUDE.md.template` | the installed workspace charter | `surfaces: ./update.sh --surfaces-only`, from the merged commit | one surface regenerated; the installed charter holds the new words once and the old ones 0 times |

The other five files have no installed copy; they are read from the repository.

**Schema migrations and memory evictions:** N/A — enumerated over schema files, tracker formats and auto-memory entries tied to #9900; none present in this release.

## Phase A0 Results

| Check | Result |
|---|---|
| Reference currency (G-PL1) | Current. Every path and quotation in #9900 resolves at the baseline |
| Crisping (G-PL2) | None needed. Each criterion names its method |
| Placement (G-PL3) | Right milestone and epic |
| Empirical re-run (G-PL4) | Old words 1, 1, 1; new words 0, 0, 0; both population names 0. Admitted, still valid |
| Parallelization map | Recorded the same day; current |
| Confidence | HIGH |

## Quota Budget

**Verdict: PASS** (Checkpoint A, advisory). The remaining usage window was not stated, so the conservative default applies. Six spokes run one at a time, from Stage 6 to Stage 13, plus two short readers.

## Follow-ups

Not filed by this release. It folds into the next child of #9899 that edits the same rules.

| # | Item | Why it waits |
|---|---|---|
| F-1 | The skills that still ask the old way. Two intake-desk passages give the old reason: `output-contract.md`, lines 75 to 78, and `elicitation-loop.md`, line 36. Three interview steps ask open questions and don't name the box: `pmo-skill-refiner`'s `SKILL.md`, line 188, `prompt-builder`'s `SKILL.md`, line 141, and intake-desk's `technique-library.md`, line 31 | Skill edits, each with a package rebuild. Until then, those questions count as misses |

## Deviation Log

| # | Departure | The rule | Reason |
|---|---|---|---|
| 1 | No separate prompt asked the operator to approve this plan and its Outcome Statement | Hub Gate Register row 1: operator, "**STOP**" | The operator's go of 2026-12-24 is recorded as covering the start, the plan and the build. It is not recorded as Stage 9 GO or Stage 12 Execute. Both are asked in one question when every check is green, with the plan, the Outcome Statement, the old and new words and the register rows shown again |
| 2 | The pull request opens ready, once | Stage 6 Phase C2: "created in **draft** state"; Stage 9 Phase A8 moves it to ready | Moving a draft to ready re-runs 18 workflows on the same head, two with macOS jobs. Stages 7 and 8 run on the branch before the pull request exists. The A8 reading still records `isDraft=false`. Two things that Stage 7 owes need the pull request: its own state, and the install regression suite on CI. So Stage 7 closes after it opens |
| 3 | [SCOPE CHANGE] The words of the two memory passages changed after the operator saw them on 2026-12-24, and AC-2, AC-3 and AC-6 with them. All three passages also gained the runner label | Stage 7: a repair "fixable within scope" does "not change acceptance criteria". ADR-242: after Stage 5 an agent edits a card's criteria "only to carry out a decision the operator has recorded" | Both test readers found that the first words let an agent save a correction that matters only to the task at hand. Shown the first words and the new ones on 2026-12-24, the operator decided that a correction is saved unless it clearly concerns only the task at hand, that an unclear one is saved, and that the passages carry the runner label: recorded on #9914. The Stage 9 question shows the old and the new words |
| 4 | Four files beyond the three the card named when the operator gave the go | The register duty quoted above | The duty is mandatory for a changed rule, and the citations follow from it. Shown in the Stage 9 question |

## Verification Evidence

Recorded at Stages 7, 8, 12 and 13.

## Deployment Execution Log

Recorded at Stage 12.

## Change Description

When an agent needs an answer from the operator, it now always asks in the question box. If the answer is open-ended, it offers its best guesses, best first, and the operator can type their own. When the operator states a lasting wish or corrects an agent, that counts as asking for it to be remembered, and the entry records only that. A correction that clearly concerns only the task at hand is not saved. The default for everything else is still not to save. All three passages now say that no runner checks them.
