---
title: "ADR-251 — A CI change selection always reports, fails toward running, and keeps the executor census whole"
status: Accepted — operator-ratified at the macos-ci-tests-each-tree-once Stage 13 Close ratification beat (Phase A13), 2026-12-19; never inferred from milestone closure
date: 2026-12-12
release: macos-ci-tests-each-tree-once
deciders: "Workspace owner (Stage 4 plan gate; Collective Review scope lock and plan amendment) + Stage 5 Solutioning spokes (the timing-arm selection, identical-tree skip and hook-floor partition designs, consolidated) + independent adversarial design reviews + Stage 6 Engineering spoke (authorship)"
tags: [architecture, ci, workflows, change-selection, partition, reporting, reversibility-cheap]
supersedes: none
source_observations:
  - "The materialized hook layout draws 29 of its 97 source paths from outside core/hooks/ at the authoring baseline, and an in-flight change adds six more, so a hand-written trigger list goes stale on the next layout change."
  - "Timed call sites in the five hook suites usually grade behaviour and cost on the same run, so the unit a selection can skip is the whole arm, not a cost-only half."
  - "Before this record, the three skip designs in this release each carried their own annotation title and two of them emitted only on the skip branch, so a reader counting runs could not tell an evaluated run from an unevaluated one."
  - "No titled ::notice annotation existed in the repository at the authoring baseline; untitled ::notice was used 26 times."
  - "Nothing read a red differing-tree push run on main after a merge that was not a release's, and nothing read a red nightly, so a timing-arm skip decided on unchanged inputs alone would have inherited a red main and read green."
  - "14 successful install-tests runs, 2026-12-07 to 2026-12-12: the hook-test floor took a median 78% of install-regression's gating passes; the 30-day audit ending 2026-11-21 found no distinct deterministic hook result from the fresh-HOME pass."
---

# ADR-251 — A CI change selection always reports, fails toward running, and keeps the executor census whole

## Status

**Accepted** — operator-ratified at the `macos-ci-tests-each-tree-once` Stage 13 Close ratification beat (Phase A13), 2026-12-19, as one record of a decision rendered per record; Gate 13 row G-CL9 reads it on `main`. Authored at Stage 6 Engineering of the `macos-ci-tests-each-tree-once` release, from the Stage 5 consolidation of three designs as the Collective Review amended it. Ratification is that release's Stage 13 Close beat (Phase A13), which writes the terminal token in the frontmatter `status:` field and restates it here in one commit. The frontmatter field is where ratification is verified; it is never inferred from milestone closure.

**Numbering provenance.** The number in this file's name, title and heading is the next free number `release/tools/renumber-adr.py --detect` reported at the release's first Engineering commit. A branch claim is detection-only: the number binds at the Stage-12 claim, which renumbers this record if the mainline claimed the number first and stamps the release's slug citations of it.

**Numbering provenance — `249 → 251`.** Held **ADR-249** branch-local; renumbered to **ADR-251** at merge time by `release/tools/renumber-adr.py`, because the mainline already claimed 249. In-release citations that read "ADR-249" denote this record.

## Context

CI on this repository runs heavy macOS jobs on every pull request and every push to `main`. Three changes in one release leave work out of a run:

- **Identical-tree skip.** A push to `main` whose tree a pull-request run already passed skips the heavy suites.
- **Timing-arm selection.** A pull request that touches no hook-layout input skips the hook suites' timing arms.
- **Hook-floor partition.** The install-regression runner leaves out the hook suites and relies on `Hook harness phase join` in the same workflow run, which holds the verdict of both macOS hook halves: `Hook test harness (macOS)` (phase 1) and `Hook timing arms (macOS)` (phase 2).

A check that skips work still concludes success. A reader who counts runs, or a merge-time verification that reads them, cannot tell from the conclusion alone what ran. The three designs also disagreed on where a skip may live: one required every skip to be a step condition, which forbids an in-runner skip, and another allowed only a configuration partition inside a runner, which forbids a change-based skip of a unit smaller than a step.

The three selections also rest on different evidence. The identical-tree skip leaves out a unit that a named run already executed and passed on the same tree. The timing-arm selection leaves out a unit that no run executed on this tree; it defers the execution to a later run. One rule for both either binds the first to a scheduled run that adds no evidence or lets the second inherit a red `main` unread.

The release's Collective Review set a standing condition on all of it: a speed-up keeps validation at or above its current level, so no skip happens without a recorded pass or a proven base behind it.

## Decision

A **selection** is any configuration or logic that leaves a unit of a check's work out of a run. Every selection obeys the clauses below.

**(a) It reports on both branches, once per check run.**
- A check run that evaluates a selection carries exactly one notice annotation of that kind, on the `run` branch and on the `skip` branch alike: title `<kind> selection`; message `verdict=run|skip reason=<reason>`, plus the kind's own fields.
- The registered titles are `identical-tree selection`, `timing-arm selection` and `hook-floor selection`. A new kind registers here.
- A job that evaluates a selection more than once in one check run still carries one annotation for that check run. Which step emits it is settled where the job is built.
- For each unit it leaves out, the job log carries one line starting `<kind> skip:` that names the unit and why, each time the unit is left out.
- The job still starts and concludes.

**(b) It fails toward running.**
- When a selection cannot read what changed, cannot read its input set, cannot prove the run or the base it relies on, or finds its switch unset or empty, it runs the unit and reports why.
- A failed deciding step and a deliberately absent input report different reasons, so a reader can tell a broken step from a deliberate full run.
- The deciding step writes its outputs, then emits its annotation as its last statement.
- A consumer gates on that step's outcome as well as its output (`steps.<id>.outcome == 'success' && …`). A step that failed after writing an output therefore cannot authorize a skip, and a step that failed before its report leaves no skip report and units that run.

**(c) Granularity decides where a selection lives, and the executor census is unchanged.**
- A skip of a whole step is a condition on that step, with the step's invocation written out, never a wrapper that decides inside the step.
- A skip of a unit smaller than a step, such as an arm within a suite or a suite set within a runner aggregate, is decided in the runner or suite, and reports per unit under (a).
- Either form is admissible only when the executor census is unchanged:
  - the step that invokes the runner keeps its invocation written out;
  - every left-out unit is executed by a named run. For a partition, that is the covering job in the same workflow run, or, where the covering job runs no suite itself, the jobs whose verdict it holds. For a backward-proven selection, it is the run that already passed the unit on the same tree. For a forward-deferred selection, it is the next run of the same job that does not select, and the paired scheduled run under (j).
- A partition inside a runner is admissible only when the census credits every left-out suite to a step of the covering job, or, where it holds other jobs' verdicts, to a step of every one of those jobs, both before and after the change.
- The event rules of the covering job, or of the jobs whose verdict it holds, govern what is executed: the timing-arm selection and the identical-tree skip.

**(d) Reliance direction decides the event and re-run rules.** A change-based selection has one of two reliance directions:

- **Backward-proven** (the identical-tree skip). The left-out unit has a passing execution on the same tree, by a named run.
  - It applies on `push` only.
  - It needs no paired scheduled run under (j), because its evidence already exists.
  - It names its residuals in the record that decides it.
- **Forward-deferred** (the timing-arm selection). No run executed the left-out unit on this tree.
  - It applies on `pull_request` only, and its runner enforces that by itself, reporting `verdict=run` on every other event.
  - It needs the paired scheduled run and a proven base, both under (j).

One re-run rule per direction: "A selection that relies on another run never skips on attempt > 1. A selection derived only from its own commit's diff re-evaluates on a re-run and reports `attempt=<n>`."

A change-based selection never applies on `schedule` or `workflow_dispatch`, so a scheduled run never takes a change-based skip. A partition is not change-based: it applies on every event the workflow triggers on, `schedule` included.

**(e) Reliance is named and claimed by conclusion.**
- A skip names the job it relies on.
- A skip that relies on another run also names that run and its attempt, by the attempt-specific job URL.
- A relied-on run is trusted by its conclusion: the skip line says the tree "passed in" that run, never that it was "tested" there. Whatever that run itself skipped is disclosed by its own annotations, reached through the link.
- A partition relies on a job, never on that job having passed.

**(f) A timing arm is defined by function.** It is an arm whose verdict reads a measured cost of the run it grades: a wall-clock budget or watchdog stop, or a wall-clock or CPU-time ratio against a bound, including that measurement's sensitivity control.
- A timed call site that grades only behaviour is not a timing arm.
- The skip unit is the whole arm, so a skipped arm's behavioural conditions are also ungraded on that run.
- This is admissible only because the arm's inputs are closed under (i), its base is proven under (j), and the differing-tree push and scheduled runs execute it.

**(g) Known-defect units are never skipped.** A unit listed as a known defect runs in every mode. The guard refuses it at run time, and the enrolled set excludes it statically.

**(h) The change set is injectable.** A change-based selection reads its change set from one variable naming a file. When it is unset, everything runs, so a local run of the CI invocation is a full run and a rehearsal is an injected list.

**(i) The input set is derived, never hand-listed.** A change-based selection's input set is computed at run time from the materialized layout's own record of its sources, their parent directories (excluding module roots, which match by exact path), and the fixed engine paths (the workflow, the selection code, the runner). The closure is claimed for the selected units only, and a selected unit that reads a path outside the set is not selected.

**(j) A forward-deferred selection skips only on a proven base, and is paired with an unselected scheduled run.**
- **Proven base.** Before it skips, the selection reads `main`'s latest completed all-arms run of the same job that tested the pull request's base hook inputs: a scheduled run, or a push run whose own selection reported `verdict=run`. A run tested them when its head is the base commit, or when the comparison of its head with the base shows it an ancestor of the base (`behind_by` 0), lists fewer than 300 paths, and lists no path in the input set (i) derives, read from a layout materialized from the base: that layout's digest and the workflow. A run that did not is passed over and older runs are read; where none did, or the merge commit's first parent is not the base, the base reads `none`. On macOS that job is `Hook timing arms (macOS)`, and its run counts as `success` only where the same run's `Hook harness phase join` also succeeded, because the join is where the two halves are read as one run. It skips only when that run concluded `success`. Otherwise it runs every unit, with `reason=base-unproven`, or `reason=base-unreadable` when the answer cannot be read.
- **Token scope.** The base read sits in its own pull-request-only job, which holds `actions: read` and `contents: read`, checks out the base commit, which is code already on `main`, with `persist-credentials: false`, and passes each consuming job its one output through `needs:`. No step that runs pull-request code is handed the wider token.
- **The identical-tree identity step is the one read inside the jobs it gates.** It reads those jobs' own checkout, so it cannot move to a job of its own without re-proving the tree it gates. The jobs carry `actions: read` and `pull-requests: read` at job level; their checkouts keep no token (`persist-credentials: false`); and the identity step, which runs on a push to `main` alone, is the only step handed it. The residual is stated: a job-level scope cannot vary by event, so on a pull-request run the job token is wider than `contents: read` although no step is handed it, and on this public repository the two scopes read only what the repository already publishes.
- **The edge cannot fail open.** The consuming job carries `if: ${{ !cancelled() }}`, so it runs whatever the reader job's result. It treats a missing or empty output as run-all. A job whose needed job failed or was skipped is otherwise itself skipped, and a skipped required check does not block a merge.
- **Paired scheduled run.** Every forward-deferred selection on a required check is paired with a scheduled run of the same job that does not select. Under the proven-base rule a red scheduled run has a reader: the next pull request runs every unit.
- **The backward-proven backstop.** A weekly scheduled run executes the backward-proven skip set in full on `main`, push-shaped. It backs up a failure that would appear only in a push-shaped checkout of a tree a pull-request run passed. It shares the workflow's one `schedule:` block with the paired run and is told apart by `github.event.schedule`.
- A red scheduled run is read by a named consumer, or recorded as a named gap in the gate-coverage register with its observable.

**(k) A selected verdict is evidence only for what it executed.**
- A gate, review or merge-time verification that needs a left-out unit's result reads the run that executed it, and records skip lines as skips, never as passes.
- A partitioned verdict is never evidence for the unit it left out: the install-regression verdict is not hook evidence.
- A partition line is not a skipped-arm line.
- The reader is the content clause of merge-time verification in ADR-250: on a merge whose tree differs from the tree its pull request tested, no required check run carries a `<kind> selection` annotation with `verdict=skip`, except `hook-floor selection` whose covering job in the same run carries `timing-arm selection verdict=run`, or holds the verdict of a job that carries it.
- That clause's runner is Stage 12 Phase B1.2 for a release merge. Between releases it has no runner, and the standing case is the named-gap row the gate-coverage register keeps for it (MF-7 in that record).

**Partition specifics (hook-floor).**
- The runner's verdict line carries a bracket while the partition is in force. The bracket is a field separate from any count of skipped arms, because a suite set and an arm are different units.
- The switch's value is the covering job's name, and only the CI configuration sets it.
- A probe in the same job proves three things on every pull-request run, and on every push run that executes the probe:
  - the unit runs when the switch is unset or empty;
  - when the switch is set, a deliberately failing copy of the unit leaves the verdict green;
  - the switch names exactly one job of the workflow.
- A partition that drops a configuration records the drop as a consequence of the decision that made it.

**How a reader counts skips.**
- Read the latest attempt's check runs.
- List each check run's annotations, and read those whose title ends in ` selection`.
- `verdict=skip` marks a skip and carries its reliance. Follow the reliance into the relied-on job's own `<kind> selection` annotations: the covering job in the same run for a partition, or, where it runs no suite itself, the jobs whose verdict it holds; the named run for a backward-proven skip.
- On a check run concluding `success`, the absence of a kind the job evaluates is legitimate only when an enclosing selection in the same check run carries `verdict=skip`. Otherwise it is a contract violation, and the verifier reads it as red.
- The job log carries one `<kind> skip:` line per left-out unit.
- A check run's conclusion alone never distinguishes a skip.

| Kind | Unit | Reliance direction | Events | Annotation | Reliance named |
|---|---|---|---|---|---|
| `identical-tree` | the heavy suite steps of a job; in a job that holds skip-set jobs' verdict, its reading of them, inside the step that reads them | backward-proven | `push`, first attempt only | one per check run, from the identity step; the step conditions consume its outputs, and in a job that holds skip-set jobs' verdict, the reading step's environment, which takes the skip only where one of those jobs took it | the pull-request run, job and attempt that passed the same tree |
| `timing-arm` | a timing arm | forward-deferred | `pull_request` (reports `verdict=run` on every other event) | one per check run, from the hook test runner | `main`'s latest completed all-arms run of the same job that tested the pull request's base hook inputs, the proven base; on macOS the timing job's, counted only beside a join that succeeded |
| `hook-floor` | the hook suite set inside install-regression | partition (not change-based) | every event | one per check run, from the install-regression job | the covering job in the same run |

## Alternatives Considered

- **Every skip is a step condition.** Rejected. It forbids sub-step units, so the floor partition would need a separate floor runner and the timing arms suites split by arm.
- **Only partitions may live in a runner.** Rejected. It forbids an arm-level change-based selection, which has no step to condition.
- **Per-kind annotation titles, emitted on skip only.** Rejected. A reader cannot tell "evaluated, ran" from "never evaluated".
- **One annotation per evaluation**, such as one per install-regression gating pass. Rejected. A reader counting skips per check run would count one skip twice.
- **Report before the outputs.** Rejected. With the consumer's outcome gate in place, an early report prevents no silent skip and adds a false `verdict=skip` after a late failure.
- **One event, re-run and scheduled-run rule for every change-based selection.** Rejected. It contradicts itself on re-runs, and it binds the backward-proven skip to a scheduled run that adds no evidence the relied-on run lacks.
- **A timing-arm skip decided on unchanged inputs alone.** Rejected. Closed inputs make the skipped verdict equal to the base's, not green. A red `main` followed by a non-hook pull request and its identical-tree merge would read green, because nothing read a red differing-tree push after a merge that was not a release's, or a red nightly.
- **The base read inside the consuming job.** Rejected. It widens the token of a job that runs pull-request code. The identical-tree identity step takes that cost knowingly, because its read is of the consuming job's own checkout; its residual is stated under (j).
- **A hand-listed trigger set.** Rejected. Layout inputs grow, and a list goes stale silently.
- **Selecting timing arms on push as well as on pull requests.** Rejected. A push-side skip would inherit the before-commit's verdict without re-checking it.
- **A nightly in its own workflow, or a reusable workflow.** Rejected. It adds a second executor text, and a reusable workflow renames the required check.
- **For the partition switch:** a boolean switch (it cannot name the covering job without hard-coding the workflow's job name into the runner, and can outlive that job), a command-line flag, a separate floor runner, and deleting the floor.

## Consequences

**Positive:**
- One reading rule covers every skip, and a reader can tell a skip, a run and a missing report apart from the annotations alone.
- Every skip has a passing run of the same tree behind it, or a proven base and a deferred execution that a named run performs.
- A red nightly turns the next pull request's timing arms back on, on a check people read.
- A local run is a full run.
- New layout inputs are covered without an edit.
- The executor census and the always-reports declarations are unaffected.

**Negative:**
- On a pull request that changes no hook-layout input, the timing arms, including their behavioural conditions, run only on the next differing-tree push to `main` and nightly. A break the runner environment introduces is caught there, not on the pull request.
- An identical-tree push relies on a pull-request run that may itself have skipped timing arms; that run's annotations disclose it.
- The proven base costs one more pull-request-only job, a `needs:` edge to each consuming job, a one-commit checkout of the base with a layout materialized from it, and these API reads per pull request: the merge commit and `main`'s run list (the second skipped when the first parent is not the base), then, newest run first until both jobs' bases are found, one comparison for each run whose head differs from the base and from the head compared last, and one jobs read for each run that tested the base's hook inputs, so at most 82 reads within the run list's 40-run page; and the `!cancelled()` guard on each consuming job must hold for its edge not to fail open.
- A daily scheduled run and a weekly full push-shaped run cost macOS runner minutes.
- CI no longer runs the hook suites under a fresh `HOME`, which only install-regression's second gating pass exercised; the parent epic accepted the drop.
- The timed arms lose their two repeat executions inside install-regression on each pull request.
- A skipped timing row reports as skipped, not passed, so evidence that needs a timing arm's pass counts only runs whose selection reported `verdict=run`.

## Reversibility

**CHEAP · Confidence HIGH.** Unsetting a selection's variable or switch makes it run everything, and a missing base-reader output makes the consuming job run every arm. Reverting the commits removes the selections. A skipped unit leaves no partial state.

## Related ADRs

- ADR-241 — superseded-run cancellation. Its concurrency key gives a scheduled run and a push run on `main` groups of their own, so the paired scheduled run, the weekly run and the push runs a selection relies on are never cancelled.
- ADR-250 — its content clause is the reader under (k), and the identical-tree skip it decides is this record's backward-proven kind.
- ADR-181 — the release cites this record by slug token until the Stage-12 claim.

## References

- #9677 — the decision-record issue for this record.
- #9130 — the timing-arm selection in the hook harness, with the proven base and the nightly (lead card of this record).
- #9135 — the identical-tree skip on a push to main, with the weekly push-shaped run.
- #9129 — the hook-floor partition in install-regression.
- #9119 — merge-time verification without a merge queue, whose content clause reads these annotations.
- #9116 — CPU-time measurement and the FAIL-line form of the ratio arms.
- #9121 — the parent epic for macOS CI cost.
- #9638 — the release plan, whose Collective Review amendment records this record's build inputs.
