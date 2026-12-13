<!-- reference-durability: allow-link -->
# Composition execute — procedure (release-executor Mode H)

Mode H performs the execute step of the [composition method](../../../../core/disciplines/composition-method.md), in the six steps [ADR-233](../../../../core/ADRs/ADR-233-composition-method-is-core-and-enters-through-the-release-planner.md) D3 fixes. Its one input is `--proposal <folder>`: the approved proposal folder release-planner Mode E reported, named by the operator. Every `gh` call passes `--repo "<repo>"`, the proposal's own `repo:` value. The contract the steps cite — approved input, hash binding, filing, labels, read-back and recovery — is [approved-handoff-filing.md](approved-handoff-filing.md); nothing in it is restated here.

1. **Validate the input** — `python3 release/tools/compose-state.py check --proposal <folder>` (add `--resume` only to continue a halted run); HALT stops before any write. Contract: [approved-handoff-filing.md](approved-handoff-filing.md) § Approved input and § Hash binding.
2. **Snapshot** — `python3 release/tools/compose-state.py snapshot --proposal <folder>`; skipped on a resume.
3. **File each approved card body verbatim** — per [approved-handoff-filing.md](approved-handoff-filing.md) § File verbatim and § Labels, wrapping each create in `record --creating` and `record --url`.
4. **Wire membership** — per `check`'s prior-state classes: `gh api --method POST repos/<repo>/issues/<parent>/sub_issues -F sub_issue_id=<id>` (`replace_parent` only on `re-home: yes`), or `gh label create` with the approved colour when the label is absent, then apply it.
5. **Read both back** — `python3 release/tools/compose-state.py verify --proposal <folder>`; exit 1 halts and sets `proposal_state: partial`.
6. **Record a validation verdict** — report evidence/verdict.json and the proposal's Disposition queue; set `proposal_state: executed`; back-fill `work_item`.

## Where Mode H runs

The proposal folder lives in the main checkout's analysis workspace, and Mode H writes inside it: `compose-state.py` writes `evidence/`, and step 6 edits `SUMMARY.md`. Mode H therefore runs in a session whose file tools reach that workspace. A spawned spoke writes the analysis workspace on no channel ([analysis-workspace standard](../../../../core/standards/analysis-workspace-standard.md) § 1.1), so a spoke never runs Mode H. `compose-state.py` never writes the tracker: it reads it, writes `evidence/`, and prints the restore commands.

## Step 1 — reading `check`

`check` exits 0 with `decision: GO`, 1 with `decision: HALT` and the reasons in `halts`, or 2 when the proposal cannot be read, `gh` or the repository cannot be resolved, or a tracker read fails. Anything but GO stops the run; nothing has been written. Beyond the § Approved input conditions, `check` halts when a draft label neither exists nor is created by a Membership label row, when a draft carries a label the proposal creates and no label row for that label names the draft, when the label rows that create one label state different colours, and when the proposal files nothing and links nothing.

For each Membership row, `check` prints `class` and `sub_issue_id`. The class is the member's prior state, and it decides step 4's call. `sub_issue_id` is the member's REST `id`, not its issue number; it is null for a draft, which has no id until step 3 files it.

## Step 3 — order and halts

File the drafts in Drafts-table order, one create per draft. A create that fails halts the run; if any card was already filed, set `proposal_state: partial`. Every grouping card a member draft names as its parent is a draft in the same table, so by the end of step 3 every parent exists.

## Step 4 — the call for each class

First, for each label the snapshot records as absent (`labels.<name>.exists: false` in `evidence/snapshot.json`), confirm it is still absent — a resumed run may already have created it — with `gh label list --repo "<repo>" --search "<label>" --json name`, matching the name exactly. Create each one still absent once, deliberately: `gh label create "<label>" --repo "<repo>" --color <colour> --description "<one line naming the grouping>"`, with the approved `colour` that every label row for it states (step 1 halts when they differ). An existing label is never recoloured. Then make one call per Membership row:

| Class | Native row | Label row |
|---|---|---|
| `new` — a draft filed in step 3 | read the card's id, `gh api repos/<repo>/issues/<number> --jq .id`, then POST it to the parent's `sub_issues`; the number comes from `evidence/filed.json` | `gh issue edit <number> --repo "<repo>" --add-label "<label>"` |
| `link` — no parent yet | POST `-F sub_issue_id=<sub_issue_id>` to the parent's `sub_issues` | — |
| `apply` — no label in the namespace | — | `gh issue edit <number> --repo "<repo>" --add-label "<label>"` |
| `already` — already the target | no call | no call |
| `queue` — another parent, or another label in the namespace, with `re-home: no` | no call; the member goes to the disposition queue | no call; the member goes to the disposition queue |
| `rehome` — the same, with `re-home: yes` | POST with `-F sub_issue_id=<sub_issue_id> -F replace_parent=true` | `gh issue edit <number> --repo "<repo>" --remove-label "<the other label>" --add-label "<label>"` |

A parent given as a draft resolves to its number through `evidence/filed.json`. Unlinking is `restore-plan`'s, never step 4's: the remove call is `DELETE repos/<repo>/issues/<parent>/sub_issue`, singular, while the add call's path ends `sub_issues`. A call that fails halts the run with `proposal_state: partial`.

## Step 5 and step 6 — verdict and close

`verify` writes `evidence/verdict.json` and exits 0 on PASS, 1 on MISMATCH after its bounded retry, or 2 when there is no snapshot. On MISMATCH, set `proposal_state: partial`, report the findings and stop: a mismatch is the operator's decision — resume, recover, or accept — never something to correct by filing again.

On PASS: copy the verdict's `disposition_queue` into the proposal's `## Disposition queue` section, one row per member with its reason; set `proposal_state: executed`; and when `work_item` names no card, write the number of the first filed card that a native Membership row names as its `target`. A label-only grouping keeps its prose `work_item`. Report the verdict, the findings, the queue and the filed cards by number. Nothing in the queue is moved, closed or deferred without the operator's decision.

## Resume

Run `check --resume` on a proposal whose `evidence/filed.json` is not empty; without `--resume`, `check` refuses it. The resume rewrites `filed.json`: a draft recorded `filed` is skipped; a draft recorded `creating` is searched for by its exact title and approved body hash, and recorded as filed when one issue matches, or treated as not filed when none does; two or more matches halt for resolution by hand. Skip step 2, since the snapshot is written once and a resume never retakes it. Step 3 then files only what is not filed, and step 4 makes each call again from the classes `check` printed on this run, so a member wired in the halted run reads `already`.

## Recovery

Run `restore-plan`; execute its commands only on explicit operator approval; re-run until it prints nothing. Contract: [approved-handoff-filing.md](approved-handoff-filing.md) § Recovery.

**Reversibility.** A run whose read-back passed is MODERATE · confidence HIGH: every filed card can be closed as not planned and every member's parent and labels restored from the snapshot. A halt at step 1 or step 2 is CHEAP: nothing on the tracker changed.
