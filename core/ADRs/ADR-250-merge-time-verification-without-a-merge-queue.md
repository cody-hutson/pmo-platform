---
title: "ADR-250 — Merge-time verification without a merge queue — up-to-date branches stay optional, the post-merge run on main verifies the merged tree, and every residual is named"
status: Accepted — operator-ratified at the macos-ci-tests-each-tree-once Stage 13 Close ratification beat (Phase A13), 2026-12-19; never inferred from milestone closure
date: 2026-12-12
release: macos-ci-tests-each-tree-once
deciders: "Workspace owner (decision rendered at the Stage 4 plan gate, 2026-12-12 UTC; Collective Review scope lock and plan amendment; Stage 13 ratification) + Stage 5 Solutioning spokes (the merge-time verification and identical-tree skip designs, co-authored) + independent adversarial design reviews + Stage 6 Engineering spoke (authorship)"
tags: [architecture, ci, branch-protection, merge-time-verification, identical-tree, gate-coverage, reversibility-cheap]
supersedes: none
source_observations:
  - "2026-11-22: a pull request whose checks ran on a base that predated a just-merged release merged green, and the next push run on main failed the Linux hook-test job; 3 of its 20 failures came from tests the release had added and were not on the known-failures list. The two pull requests had never run together before the merge."
  - "2026-12-12: branch protection on main reads strict false with 25 required contexts. 16 belong to workflows that trigger on a push to main; 9 run on pull requests only, 7 of them judging what a pull request adds and 2 reading the whole tree. The only ruleset protects version tags; none adds a merge queue."
  - "2026-12-12: branch protection on main disables force pushes and deletions, does not apply its rules to administrators (enforce_admins off), and no branch-targeted ruleset exists."
  - "A merge queue is not offered to a repository owned by a personal account."
  - "Over the 30 days ending 2026-11-21: about two merges a day, pull-request time-to-green p50 about 226 minutes on five macOS runner slots, and 54 of 70 merges producing a tree identical to their pull-request head's tree."
  - "30 days ending 2026-12-11: 64 merges to main, all merge commits; in 53, main before the merge was an ancestor of the pull request's head, so the tree the pull request's run tested was the head's tree, and all 53 merges carried it; one further merge carried the head's tree while main was not an ancestor of the head, so no run had provably tested it. Recording the tested tree on each pull-request run would have added an estimated 2 of the 64."
---

# ADR-250 — Merge-time verification without a merge queue — up-to-date branches stay optional, the post-merge run on main verifies the merged tree, and every residual is named

## Status

**Accepted** — operator-ratified at the `macos-ci-tests-each-tree-once` Stage 13 Close ratification beat (Phase A13), 2026-12-19, as one record of a decision rendered per record; Gate 13 row G-CL9 reads it on `main`. Authored at Stage 6 Engineering of the `macos-ci-tests-each-tree-once` release, from the decision the workspace owner rendered at its Stage 4 plan gate on 2026-12-12 (UTC), as the Stage 5 designs recorded it and the Collective Review amended it. Ratification is that release's Stage 13 Close beat (Phase A13), which writes the terminal token in the frontmatter `status:` field and restates it here in one commit. The frontmatter field is where ratification is verified; it is never inferred from milestone closure.

**Numbering provenance.** The number in this file's name, title and heading is the next free number `release/tools/renumber-adr.py --detect` reported at the release's first Engineering commit, taken after its sibling change-selection record. A branch claim is detection-only: the number binds at the Stage-12 claim, which renumbers this record if the mainline claimed the number first and stamps the release's slug citations of it.

## Context

Branch protection on `main` lists required status checks and does not require a pull request's branch to be up to date before it merges. A pull request's checks run on its head merged with `main` as `main` stood when the run started. When `main` moves afterwards the pull request can still merge, and the tree the merge creates is one no pre-merge run tested. Two pull requests that are each green can break `main` together, and the break appears on `main` after the merge.

Three remedies exist. Requiring up-to-date branches makes a pull request that `main` has passed re-run before it merges. A merge queue tests each pull request against the queue ahead of it and merges what passes. Or the platform accepts the stale window, re-runs on `main` after the merge what it can, and names what it cannot.

Their costs differ. A merge queue is not offered to a repository owned by a personal account. Requiring up-to-date branches re-runs nearly every open pull request once for each merge ahead of it, on a handful of macOS runners, at a time-to-green measured in hours; a release train would re-sync once per merge ahead of it and slide by hours each time. Most merges already produce a tree identical to the one their pull request tested, so re-running the heavy macOS jobs on those merges spends runner time proving a tree already proven.

## Decision

**(1) Up-to-date branches stay optional, and no merge queue is adopted.** As on the canonical repository, read live: branch protection on `main` does not require an up-to-date branch, and no branch-targeted ruleset exists. A branch ruleset can require up-to-date branches or a merge queue on its own, so its absence is part of this premise. Requiring up-to-date branches (branch protection's `strict` setting, or a branch ruleset that requires it) and adopting a merge queue are repository-protection settings the repository owner changes, on the revisit path in item (5). This decision changes no host setting.

**(2) Merge-time verification is the post-merge run on `main`.** When the tree a merge creates differs from the tree its pull request's checks passed on, or their identity cannot be proven, every check whose workflow triggers on a push to `main` runs on the merge commit; the required checks are the subset that blocks a merge. A break two pull requests made together is detected there. It is not prevented, because branch protection judges a pull request's own head and never reads `main`. On such a push the hook suites' timing arms run (`timing-arm selection verdict=run reason=not-a-pull-request`), so a differing-tree merge carries no timing-arm skip. When the merge is proven to carry a tree its pull request's run already tested and passed, the heavy macOS jobs skip their suites on that push, still report, and name the run they relied on; item (6) states the proof and what is excluded.

**(3) A release pull request is re-tested on current `main`, and its merge is read.**
- Before the merge, Stage 12 Phase A.5 merges `origin/main` into the release branch, and the required checks run again on that head.
- Just before the merge, Stage 12 re-reads Phase A.5's divergence, reporting only. If it is not zero, it lists the commits that landed since, so the post-merge read knows which merges it is the first to verify.
- After the merge, Stage 12 Phase B1.2 reads every push-triggered required check on the merge commit, including the content clause in item (7). It reports and never halts.
- For a release, only the interval between the Phase A.5 sync and the merge goes untested before the merge, and the Phase B1.2 read covers the merged tree after it. Other pull requests carry no such step.

**(4) Coverage is recorded by check class, and every residual is named.** A check's class is read from its workflow's `on:` block against the required set branch protection holds, at the time of reading. Counts are not written into durable text, because a context added, removed or retriggered changes them.

| Class | At the merge | A concurrent pair that breaks it |
|---|---|---|
| Runs on a push to `main` (every push-triggered check, required or not; the required set blocks a merge) | re-runs on the merged tree when it differs from the tested tree | detected on `main`, not prevented |
| Runs on pull requests only and judges what a pull request adds | not re-run | caught only where the verdict on an added line reads nothing outside that line |
| Runs on pull requests only and reads the whole tree | not re-run | the next pull request's run turns red, for every open pull request, until a repair lands |

The residuals are each pair of merges the pre-merge checks pass and no check catches at the merge, plus the gaps in the verification path itself:

- **MF-1 ADR-number collision.** Two pull requests take the same ADR number (reads the whole tree).
- **MF-2 Home registered alongside a path under it.** One pull request registers an in-repo home while another adds a tracked path under it (reads the whole tree).
- **MF-3 Link to a deleted or renamed file.** A pull request adds a link whose target another pull request deletes or renames (judges additions).
- **MF-4 Stale skill-count claim.** Two pull requests each add a skill and state the new total, or one states a total before another adds a skill (judges additions).
- **MF-5 Context removed under an added line.** A verdict on an added line also read a file-scope override marker or its enclosing reference-block heading, and another pull request removes it (judges additions). Nothing re-reads it.
- **MF-6 Joint break among push-triggered checks.** Detected on `main` at the merge, not prevented (push-triggered).
- **MF-7 No reader of a red push run between releases.** A release merge's push run is read by Stage 12 Phase B1.2, and its tree carries every earlier merge's persistent break. A merge that is not a release's has no reader of its push run until then.
- **MF-8 A failure only a push-shaped checkout shows, on an identical tree.** When the identical-tree skip is taken, such a failure is seen only on the next differing-tree push or the weekly push-shaped run (push-triggered).
- **MF-9 Environment drift under an identical tree.** An image, toolchain or fetched dependency changes between the pull request's run and an identical-tree merge. The next pull request's run, which runs every skip-set job, or the weekly run catches it (push-triggered).

For MF-3 to MF-5 the concurrent pair is the merge-freshness half; the sequential half, where the later pull request merges after the first, would survive up-to-date branches too. MF-5 and MF-7 have no runner and are registered as named gaps. Each residual's runner, observable and posture are recorded in the gate-coverage register row for this decision in `core/standards/gate-efficacy-standard.md`, which is also where a new residual is added.

**(5) Revisit trigger.** Re-evaluate when pull-request time-to-green p50 is at or below 75 minutes over a 30-day window, or when the repository moves to an organization, where a merge queue becomes available. Either remedy changes what Stage 12 reads before a merge. Requiring up-to-date branches makes an out-of-date pull request read `BEHIND`, and a merge queue moves the merge off a direct merge call. The change that adopts one adds the new state or path, with its disposition, once in Stage 12 Phase A.6, and states whether the Stage 7 and Stage 8 pre-merge gates take it by citation or carry their own arm. Under this decision no such state arises, and Phase A.6 does not change.

**(6) The identical-tree skip.** On a push to `main`, never a scheduled, manual, pull-request or re-run attempt, a job in the skip set skips its suites only when all of these hold, each read at the time of the push:
- exactly one merged pull request produced the pushed commit;
- the pushed commit is a merge commit whose parents are `main` as it stood before the push and that pull request's head;
- that earlier `main` is an ancestor of the head;
- the pushed commit's tree equals the head's tree;
- the workflow's `pull_request` trigger is filtered to `main`, read from the workflow file at the pushed commit; an unfiltered trigger means run, with `reason=pr-trigger-unfiltered`;
- the latest pull-request run of the same workflow for that head, at its latest attempt, concluded the same job with success.

The proof rests on a precondition this decision states rather than assumes: **no account can rewrite `main`.** It holds when force pushes and deletions are disabled on `main` and branch protection applies that rule to administrators (`enforce_admins`), or when a branch ruleset on `main` blocks both with no bypass actors. It is read live, as on the canonical repository. Where it holds, `main` only advances, so every base a pull-request run merged the head with was an ancestor of the head, the tree that run tested is the head's tree, and the push carries it. Where it does not hold, the proof does not hold.

A job belongs in the skip set only when its verdict is a function of the checked-out tree alone, reading no live host state, tag, release or network, and the time it saves exceeds the check's own cost, or when it holds the verdict of skip-set jobs in the same run, so that a skip they take leaves it nothing to read. Such a job takes the skip only where a job whose verdict it holds took it, and only on its own proof: where every job whose verdict it holds ran, it reads them whole whatever its own verdict, and where one took the skip and its own proof does not hold, it fails, naming the remedy, a re-run of every job. The set is declared at the jobs, not here.

When any read fails, is ambiguous or is refused, the job runs its suites: the skip never fires on what it cannot prove.

A job in the skip set reports under ADR-251:
- it still starts and concludes;
- its check run carries one `identical-tree selection` annotation, `verdict=run|skip`, written as the deciding step's last statement;
- its gated steps require that step's success as well as its verdict;
- on skip, it names the relied-on run, job and attempt by the job's attempt-specific URL.

A weekly scheduled run executes the skip set in full on `main`, push-shaped, as the backstop for MF-8 and MF-9.

**(7) The content clause merge-time verification reads.**
- On a merge whose tree differs from the tree its pull request tested, no required check run carries a `<kind> selection` annotation with `verdict=skip`, except `hook-floor selection` whose covering job in the same run carries `timing-arm selection verdict=run`, or holds the verdict of a job that carries it.
- A `hook-floor skip:` line in the install-regression log is a standing partition, not a skipped arm, and the install-regression verdict is never read as hook evidence.
- On a check run concluding `success`, the absence of a kind the job evaluates is legitimate only when an enclosing selection in the same check run carries `verdict=skip`; otherwise it is a contract violation and is read as red.
- Read the latest attempt's check runs.
- On an identical-tree merge, `identical-tree selection verdict=skip` on a skip-set job is legitimate: it rests on a passing run of the same tree, and Stage 12 Phase B1.2 reads that report like any other. The clause binds only a merge whose tree differs. A skip-set job is therefore not excluded from the skip because Stage 12 reads it.
- The clause's runner is Stage 12 Phase B1.2 for a release merge. Between releases the standing case is MF-7's named-gap row.

## Alternatives Considered

- **Require up-to-date branches.** Rejected on cost. Nearly every open pull request re-runs once per merge ahead of it on scarce macOS runners, at a time-to-green measured in hours, and a release train slides by hours per merge ahead of it. The revisit trigger reopens it.
- **A merge queue.** Rejected: it is not offered to a repository owned by a personal account. The revisit trigger names the move to an organization.
- **Require whoever merges a behind pull request that is not a release's to update its branch and wait for green first.** Rejected for now. It is up-to-date branches enforced by conduct instead of by the host. It costs a full pull-request cycle for every behind merge, and nothing could observe whether it ran. It stays the cheapest lever if a residual starts to recur.
- **Add a push-to-`main` trigger to the pull-request-only checks that read the whole tree.** Rejected at the scope lock: it changes integrity workflows outside the release's scope, and a whole-tree break on `main` already turns the next pull request red, so it would move detection only one run earlier.
- **Re-run the checks that judge what a pull request adds over the whole tree on `main`.** Rejected: those checks judge additions by design, so that content already on `main` is not re-flagged. A whole-tree run would report every pre-existing finding.
- **Skip when the merged tree equals the pull-request head's tree.** Rejected: the head's tree is the tested tree only when `main` had not moved past the head's base; a merge in the measured window would have skipped a tree no run had tested.
- **Record the tested tree on each pull-request run and compare it on the push.** Not adopted: it would add few skips (see the source observations), at the cost of a recording step in every required macOS job and a display annotation read as data. It stays an additive extension.
- **Exclude from the identical-tree skip every check Stage 12 reads on the merge commit.** Not taken. Stage 12 Phase B1.2 now reads every push-triggered required check, so the exclusion would empty the skip set. An identical-tree skip rests on a passing run of the same tree, and B1.2 reads the skip-set jobs' own `identical-tree selection` report.

## Consequences

- **Positive.**
  - No host setting changes and no pull request waits ahead of its merge, so merge latency stays where it is; the identical-tree skip keeps the post-merge run cheap in the common case.
  - What a merge does not verify is written down where a reviewer reads coverage, instead of being assumed covered.
  - A release merge's push run is read, and the read covers every push-triggered required check, so every earlier merge's persistent break is seen at the next release at the latest.
- **Negative.**
  - A joint break among push-triggered checks lands on `main`, and every open pull request inherits it on its next run until a fix-forward merges (MF-6).
  - The pull-request-only checks leave residuals. Some are whole-tree collisions that turn every open pull request red until repaired (MF-1, MF-2). Others are verdicts on added lines whose context another pull request removed, which nothing re-reads (MF-3 to MF-5).
  - After a merge that is not a release's, no procedure reads the push run until the next release merge (MF-7).
  - On an identical-tree push, a failure that appears only in a push-shaped checkout is seen only on the next differing-tree push or the weekly push-shaped run (MF-8).
  - On an identical-tree push, a break the runner environment introduced after the pull-request run, an image, toolchain or fetched dependency changing while the tree does not, is not caught at the merge; the next pull request's run or the weekly run catches it (MF-9).
  - The weekly push-shaped run costs macOS runner minutes.
- **Stated limits.** The class split is a reading taken when it is needed, not a constant. This record governs the merge into `main` only.
- **Cross-release.** A later change that adds, removes or retriggers a required check changes the split without changing this record. The register row is where a new residual is recorded.

## Reversibility

**CHEAP · Confidence HIGH** that the decision reverses cleanly: it changes no host setting, and its rule text, register row, Stage 12 read, skip steps and this record revert with a pull request. **Confidence MEDIUM** that post-merge verification with the named residuals is enough until the revisit trigger fires. Requiring up-to-date branches later is one setting and itself CHEAP to undo, but it needs the Stage 12 Phase A.6 change in item (5) first.

## Open Questions

- **Settled at the release's Stage 13 Close: the precondition in item (6) is met on the canonical repository, and a job token cannot read it, so the skip does not fire there.** The live read on 2026-12-12 showed force pushes and deletions disabled on `main`, but `enforce_admins` off and no branch ruleset, so an administrator was not bound by the rule. The workspace owner turned `enforce_admins` on at the release's Stage 12, a host-setting step outside this record. Read live at the Stage 13 Close, the protection rule blocks force pushes and deletions and binds administrators, and no branch ruleset exists.
  - A branch ruleset would conflict with item (1)'s premise, which reads any branch ruleset as a change of host setting.
  - The identity step reads the precondition live on every first-attempt push, per path: one protection rule that blocks force pushes and deletions and binds administrators, or a ruleset with no bypass actors that blocks both. It reports every fact in its `identical-tree selection` annotation, and runs with `reason=main-rewritable` when both paths read no and with `reason=precondition-unread` when either cannot be read.
  - Answered: a job token cannot read the protection settings. The first push to `main` after the merge carried an identical tree. On it, the annotation read the force-push, deletion and administrator facts as `unread` and the ruleset path as `no`, so every heavy macOS job ran with `reason=precondition-unread`. The REST protection endpoint refused the token, and the GraphQL protection-rule fallback read nothing either.
  - Disposition: the workspace owner accepted full runs on 2026-12-18. Every push to `main` runs its suites, which is the posture item (6) already prescribes for an unread precondition, and the skip stays in the workflow, failing toward running. Only a token able to read the precondition would let the skip fire, and adopting one is a new decision rather than a change to this record.

## Related ADRs

- ADR-241 — runs on `main` are never cancelled, so the post-merge run this record relies on completes for every merge.
- ADR-251 — its sibling from the same release: a check that selects its work still reports a result. The identical-tree skip is a change selection whose change set is empty, and it reports under that record.
- ADR-181 — the release cites this record by slug token until the Stage-12 claim.

## References

- #9678 — the decision-record issue for this record.
- #9119 — the card that records this decision, its merge-freshness rule, its gate-coverage register row and the widened Stage 12 read (lead card of this record).
- #9135 — the identical-tree skip card, which co-authors this record and adds the weekly push-shaped run.
- #9130 — the timing-arm selection, whose arms run on a differing-tree push.
- #9638 — the release plan, whose Collective Review amendment records this record's build inputs.
