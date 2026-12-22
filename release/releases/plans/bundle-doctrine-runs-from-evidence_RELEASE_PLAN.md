---
title: Release Plan — bundle-doctrine-runs-from-evidence
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor; the number binds only at the Stage-12 atomic claim)
milestone: bundle-doctrine-runs-from-evidence
release_class: novel
reversibility: CHEAP / Confidence HIGH — text and configuration comments on one branch, one pull request and one merge
---
# Release Plan — `bundle-doctrine-runs-from-evidence`

**Milestone:** `bundle-doctrine-runs-from-evidence` (milestone 419). Three cards: **#5870** — the bundling doctrine gets an entry that forms groups from evidence, a cohesion test and a disposition rule; **#4933** — the capacity-weight recalibration reads a signal that tracks what the weights encode; **#6856** — § 4 splits on points, as § 3 Step 5 sizes, and the churn rule agrees.

**Baseline SHA (Stage 4):** `aaed832565c0dcf3cfe6be6d5dbf12d18d9a6629` (`origin/main`, read 2026-12-22, Tuesday UTC).

> **Provenance.** Transcribed at Engineering Commit 0 from the Stage 4 comment on planning sub-task #9810, and amended by the operator's plan approval recorded there on 2026-12-22. The re-review rows (Phase A0) stay on that sub-task: they are evidence for the plan, not plan content. Text the approval changed is marked *[plan approval, 2026-12-22]*.

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — a recorded determination. The concrete number binds only at the Stage-12 atomic claim |
| **Date Created** | 2026-12-22 (Tuesday) |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Approved |
| **Branch** | `release/bundle-doctrine-runs-from-evidence` |
| **PR** | #9852 |
| **Milestone** | `bundle-doctrine-runs-from-evidence` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-22, domain: governance }`

The subject is how this platform bundles its own releases, so no outside practice governs it.

## Outcome

- **Forming a group.** Before: the doctrine starts after a group is picked. After: an entry builds groups from a set of cards, a cohesion test can fail a convenience batch, and every candidate gets a disposition.
- **Too-big milestones.** Before: § 4 splits on more than 15 tickets. After: it splits on points, and the ticket count is a prompt to look.
- **Weight recalibration.** Before: run as written, it would reset every class weight to about 1.0. After: it reads files changed per planned point and moves a weight only when the evidence is clear. Today it moves nothing.

These rules apply to future bundling. No existing milestone is re-bundled, re-sized or re-labelled.

## Operator Decisions

Rendered 2026-12-22 (Tuesday) at the plan gate and recorded on #9810.

| # | Decision | Outcome |
|---|---|---|
| 1 | Plan and Outcome Statement | Approved; all three cards carried |
| 2 | #4933's input: files changed per planned point, moved only when a noise test is clear | Approved; the four seed weights stand |
| 3 | #4933's first two criteria: direction shown, seeds held | Accepted, with the weak spot below stated first |
| 4 | #6856's first criterion: the ticket count prompts a look, and points decide | Settled by rule: the one reading that satisfies the card's third criterion and #5870's sixth |
| 5 | The new decision record | In scope; ratification is asked with Stage 9 GO |

Rendered 2026-12-22 (Tuesday) at Stage 9 and recorded on #9841.

| # | Decision | Outcome |
|---|---|---|
| 6 | Stage 9, and Stage 12 Execute | GO |
| 7 | The lock on the Stage 5 designs, which the build went ahead without | Given |
| 8 | The four files added after the plan was approved (Deviation Log rows 1 and 7) | Accepted |
| 9 | The new decision record | Ratified. Its status changes at Stage 13 |
| 10 | A chain where only the last card delivers can pass the cohesion test | Accepted as it is. A stricter rule would have wrongly failed 1 to 3 of 20 sound milestones |

**Weak spot.** Files changed per planned point is the only measure found that ranks the classes as the seeds do. Repair commits, elapsed time and token usage per point all read routine work as heaviest.

**Amendment to the Stage 4 text.** Cost per planned point is a candidate judged by the same noise test, not a promised successor. Usage per point, joined to 61 past releases on #4212, does not separate the classes either.

| Gate | Determination |
|---|---|
| D-Version | Recorded, not a question. Bump class minor. The highest of 257 tags is `v7.02`, so the provisional number is `v7.03`. It binds only at the Stage 12 claim |
| D-C topology | SINGLE. Every card edits the doctrine |
| D-Concurrency Posture | P0, serial. One writer on the doctrine |

**Parallelization Map:** none needed. One branch, one writer, no blocking edges.

## Dependency Graph

No native blocking edge exists on any card, and there is no cycle (3 nodes, 0 native edges; control: the same read returns 3 native edges on milestone #461) [SOURCE].

```
#5870 ──(same § 4 trigger; DEPENDS_ON for text)──► #6856
#5870 ──(same file, § 3 Step 5)──────────────────► #4933   sequencing only
```

**Critical path:** #5870 → #6856. #4933 is independent in meaning and shares only the file.

**Merge/split:** fold #6856's § 4 work into #5870's edit. Keep #6856's churn clause as its own commit. No split. #5870 has 8 criteria, which trips the oversize check (7 or more): keep it as one, because the entry, the cohesion test and the disposition rule are one procedure in one section, and splitting them would put three writers on it.

## Implementation Sequence

One branch, `release/bundle-doctrine-runs-from-evidence`. One Stage 6 writer.

| Commit | Cards | Content |
|---|---|---|
| 0 | all | The release plan, with the release-version placeholder in the Header version cell and the survival set |
| 1 | #5870, #6856 | Doctrine § 4: trigger, algorithm step 1, step 4 end case. The two restatements in `release-process.md` A9 and `stage-03-bundle.md` |
| 2 | #5870 | Doctrine § 3 entry block, disposition rule, cohesion test. § 8 worked deliberation. § 11 rows. Glossary consumers |
| 3 | #4933 | Velocity standard § 6, § 9 and their restatements. Doctrine § 3 Step 5 recalibration text. Config comments. The velocity paragraph in `release-process.md`. The look step in `stage-13-close.md` and its chip line in `hub-spoke-bridge.md`. The new decision record, ADR-027's pointer and the index |
| 4 | #6856 | `release-process.md` A7: the churn clause |
| 5 | #5870 | `release-planner` Mode A Step 4 and version, the `release-hub` group 6 sub-checks and version, inside a pmo-skill-editor session. Both packages rebuilt. The gate-efficacy rows |
| 6 | all | Doctrine date and § 14 row, the velocity standard's version, the gate-efficacy history row |

**Commit-0 survival set:** domain_practice label · File Change Matrix · CIACs · Verification Plan · release-version placeholder · Stage Applicability Matrix · Release Class · this sequence · baseline pin `aaed83256`.

## Stage Applicability Matrix

| Stage | #5870 | #4933 | #6856 | Spokes |
|---|---|---|---|---|
| 5 Solutioning | APPLY | APPLY | FOLDED into #5870 | 2, may run together (read-only) |
| 6 Engineering | APPLY | APPLY | APPLY | 1, single writer |
| 7 Dev Testing | APPLY | APPLY | APPLY | 1, runs for real |
| 8 QA | APPLY | APPLY | APPLY | 1, a different fresh reader |
| 9 Plan Review | APPLY, Deep | APPLY, Deep | APPLY, Deep | hub and operator |
| 10–11 | compressed into 9 (git-native) | same | same | 0 |
| 12 Execute | APPLY | APPLY | APPLY | 1 |
| 13 Close | APPLY | APPLY | APPLY | 1 |

**Stage 7 and Stage 8 execute the text, they do not only read it.** A reader with no part in the writing gets the doctrine and these real card sets, and returns a disposition for each:

| Fixture | Real set | Expected |
|---|---|---|
| Convenience batch, must fail | Milestone #388 `deploy-checks-hardening-batch`: 8 members, 0 recorded edges, and 6 of the 8 name the same script [SOURCE] | Fails limb 1, although six members share one script. It proves that a shared file does not stand in for an edge. Six of the eight name one shared source, so those six may ship as a declared batch |
| Loose tail batch, must fail | Milestone #254 `105-knowledge-corpus-tail-closeout`: 3 members, 0 edges, three unrelated subjects | Fails. Each item goes to standalone or unbundled |
| Sound milestone, must pass | Milestone #461 `readers-select-by-organization`: 4 members, 5 firm linked pairs and one marked to confirm, 3 of them native. One member is a resolver, an enabler for the other three | Passes, with the enabler declared |
| Cohesive but component-shaped, must fail on the member limb | The 16-item list in #5870's comment of 2026-08-30. I searched for its milestone and found no match, so the reader works from the comment | Fails the member limb on the comment's own words: no item says what its user can see once it lands. It states 4 relations, so it is short on edges too |
| § 4 arithmetic | 16 XS; 5 XL; 8 tickets above band; one in-band bundle; one fully linked bundle above band | No · yes · yes · no · the end-case rule |
| Recalibration | The procedure in § 9, run as written on the release log | The vectors in § Design Inputs, "The replacement signal for #4933", both control arms, and the shuffled rate |

These are test inputs only. No existing milestone is re-bundled, re-sized or re-labelled.

## Contention Map

| File | Cards | Severity | Order |
|---|---|---|---|
| `bundle-composition-doctrine.md` | all three | MULTI-WAY | commits 1, 2, 3 |
| `release-process.md` | #5870 and #6856 (A9), #6856 (A7) | BINARY | commits 1, 4 |

No structural move or rename is in scope, so the mover sub-audit has no subject.

## File Change Matrix

```
release/releases/plans/bundle-doctrine-runs-from-evidence_RELEASE_PLAN.md  ADD
release/references/standards/bundle-composition-doctrine.md  EDIT
release/references/standards/release-velocity-tracking.md  EDIT
core/config/platform-config.toml.template  EDIT
release/governance/release-process.md  EDIT
release/references/pipeline/stage-03-bundle.md  EDIT
release/references/pipeline/stage-13-close.md  EDIT
release/references/how-to/hub-spoke-bridge.md  EDIT
core/schemas/platform-config-schema.md  EDIT
release/tools/compute-release-velocity.sh  EDIT
core/specs/terminology-glossary.md  EDIT
core/standards/gate-efficacy-standard.md  EDIT
core/process-catalog/engineering-harness/flip-gate-to-enforce.md  EDIT
core/process-catalog/engineering-harness/graduate-gate-modes.md  EDIT
core/process-catalog/engineering-harness/review-warn-log-drains.md  EDIT
core/ADRs/ADR-252-capacity-weights-recalibrate-from-files-per-point.md  ADD
core/ADRs/ADR-027-release-bundle-risk-weight-keys-on-release-class.md  EDIT
core/ADRs/README.md  EDIT
release/skills/release-planner/SKILL.md  EDIT
release/skills/release-hub/references/milestone-readiness-checklist.md  EDIT
release/skills/release-hub/SKILL.md  EDIT
packages/release-planner.skill  EDIT
packages/release-planner.skill.sha256  EDIT
packages/release-hub.skill  EDIT
packages/release-hub.skill.sha256  EDIT
```

The record number 252 is provisional. Fields to update: the doctrine's `last-updated` and § 14 row; the velocity standard's `version` (its history is kept in git); the gate-efficacy history row; the `version` of `release-planner` and `release-hub`. Stage 5 confirmed the runner, so no row is conditional.

Only two packages carry an edited file [SOURCE: every file in all 55 packages compared by content hash; it finds the two expected files and no other]. No eval or schema row changes. No new executable, so no allowlist row.

Read, not edited:

```
core/disciplines/composition-method.md  READ
core/disciplines/review-discipline-principles.md  READ
core/schemas/gate-criteria-spec.md  READ
core/standards/failure-mode-standard.md  READ
core/specs/engagement-charter.md  READ
release/governance/RELEASE_PROTOCOL.md  READ
release/ADRs/ADR-110-composition-lock-at-stage-4-entry.md  READ
release/skills/release-planner/references/release-plan-template.md  READ
release/tools/compute-release-velocity.sh  READ
```

`failure-mode-standard.md` and `engagement-charter.md` also say "15 tickets". They ask for edge evidence above that count and do not trigger a split, so they agree with the new wording.

## Agent-Editability Read

Tier-0 arms, `core/hooks/block-autonomy-ceiling.sh`, quoted:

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

Its second stage matches a file name anywhere in the platform repository: `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`. No write-set path matches either stage.

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #5870 | the doctrine, `stage-03-bundle.md`, `release-process.md`, the glossary, the gate-efficacy standard | no | no | unconstrained | sanctioned-session-required | Stage 6 spoke |
| #5870 | `release/skills/release-planner/SKILL.md`, `release/skills/release-hub/references/milestone-readiness-checklist.md`, and `release/skills/release-hub/SKILL.md` if its row fires | no | yes | sanctioned-session-required | sanctioned-session-required | Stage 6 spoke inside a pmo-skill-editor session |
| #4933 | the velocity standard, the doctrine, the config template, the decision records and index | no | no | unconstrained | unconstrained | Stage 6 spoke |
| #6856 | the doctrine, `release-process.md` | no | no | unconstrained | unconstrained | Stage 6 spoke |
| all | `packages/*` | no | no | unconstrained | unconstrained | Stage 6 spoke, generated |

Result: 0 floored, 2 gated, 1 more gated if its conditional row fires.

## Integration Points

The three cards meet on the doctrine. #5870 and #6856 share the § 4 trigger and its two restatements; #4933 and #5870 share § 3 Step 5. The Cross-Issue Acceptance Criteria below test each meeting point.

## In-Flight Release Roster

Read 2026-12-22T06:06:44Z. Both sibling branches without a pull request moved while I worked; these are the latest heads.

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `needle-pass-refuses-an-empty-needle-file` | #9809, draft | `1b3027158` | patch | none | `v7.02.1` | `gate-efficacy-standard.md` |
| `cross-organization-writes-are-caught` | none | `7311b82de` | major recorded, minor proposed | `v8.00` provisional | `v8.00`, or `v7.03` if minor | `platform-config.toml.template`, `core/ADRs/README.md`, `packages/release-hub.skill` and its digest. Its plan also adds a gate-efficacy row |
| `context-surfaces-scope-by-organization` | none | `e1b72d3f2` | UNRESOLVABLE (left to its Stage 9) | none | UNRESOLVABLE | none (47 files read; control: `core/governance/OPERATIONS.md` is found in its set) |

Every overlap is additive text or a rebuilt package. Whoever merges second re-syncs, rebuilds `release-hub.skill` and re-reads the row positions. The next free decision-record number is 252, and a sibling branch already holds 252, so cite ours by its slug token until the claim.

## Cross-PR Overlap Audit

### Baseline SHA

`f142bef0da8511fcc672de07d066f605fd067ee7`

`origin/main` when the GO was given on 2026-12-22. The branch already held it, and no release file had changed on `main` since.

## Risk Register

| # | Risk | Type | Rating | Mitigation · owner |
|---|---|---|---|---|
| R1 | The new signal is read as stronger than it is, and a later run moves weights on noise | Quality | MODERATE | The noise test, the 10-release minimum and the 0.05 cap. The standard prints the shuffled rate next to the vector · Stage 5 |
| R2 | Repeated looks. One look on random labels moves a weight 7.9% of the time; looking after every 3 releases compounds that | Quality | MODERATE | A look is due only after ten more `routine` releases than the last recorded look counted · settled at Stage 5 |
| R3 | The rule says "no change" for a long time. At today's effect size it has about a 23% chance of firing. It needs about four times today's record (52 routine releases) for 86%, and there are 13 routine releases, none since 2026-10-22 | Value | HIGH likelihood, low harm | State it in § 9. Cost per planned point is a candidate, judged by the same noise test, not a promised successor *[plan approval, 2026-12-22]* · Stage 5 |
| R4 | The cohesion test is applied as a hard gate and stops sound work, because edges are often not written down | Adoption | HIGH if made a gate | Keep it as a required, recorded evaluation (§ Design Inputs, "Cohesion: hard predicate or guidance") · Stage 5 |
| R5 | Shapes 3 and 4 in § 8 are zero-edge batches by design, so they contradict the new test | Consistency | MODERATE | Stage 5 settles the wording; recommendation in § Design Inputs, "Cohesion: hard predicate or guidance" |
| R6 | A baselined count preamble is touched and the count check fails | Regression | LOW | Do not edit doctrine L54, or velocity standard L16 and L31 |
| R7 | A sibling merges first and moves the shared rows, package or record number | Contention | LOW | Re-sync before Stage 9 and Stage 12 · hub |
| R8 | The signal changes meaning. All 13 routine rows predate the 2026-10-22 rubric. Since then a point is itself a count of files, so the ratio drifts toward measuring sizing error | Quality | MODERATE | § 9 never pools rows from the two sides of that date. It prints the medians for each side, and only later rows can move a weight · settled at Stage 5 |

## Delivery Strategy

One branch, one pull request, one merge commit. One Stage 6 writer, commits in the order above, each pushed as it lands. Merge current `main` before the pull request opens, and again before the merge if it moved. The skill edits run inside a pmo-skill-editor session, and the packages are rebuilt with `build-skill-packages.sh`. Full suites run on CI only.

## Rollback Strategy

**Rollback:** revert the merge commit. Text and comments only, no data migration. The version tag stays. `[CHEAP · confidence: HIGH]`

## Cross-Issue Acceptance Criteria

- [ ] **CIAC-1 (#5870 × #6856 on the § 4 trigger):** the doctrine never gives a ticket count alone as the reason to split. *Shared surface:* doctrine § 4. *Verification method:* `grep -c -F '(>15 tickets' release/references/standards/bundle-composition-doctrine.md` expect 0. Baseline 1.
- [ ] **CIAC-2 (#5870 × #6856 on the first restatement):** `release-process.md` A9 does not restate the ticket trigger. *Shared surface:* `release/governance/release-process.md` A9. *Verification method:* `grep -c -F '(>15 tickets' release/governance/release-process.md` expect 0. Baseline 1.
- [ ] **CIAC-3 (#5870 × #6856 on the second restatement):** `stage-03-bundle.md` does not restate the ticket trigger. *Shared surface:* `release/references/pipeline/stage-03-bundle.md`. *Verification method:* `grep -c -F '(>15 tickets' release/references/pipeline/stage-03-bundle.md` expect 0. Baseline 1.
- [ ] **CIAC-4 (#4933 × #5870 on the old input):** doctrine § 3 Step 5 no longer names the old recalibration input. *Shared surface:* doctrine § 3 Step 5. *Verification method:* `grep -c -F 'delivered-vs-planned ratio' release/references/standards/bundle-composition-doctrine.md` expect 0. Baseline 1.
- [ ] **CIAC-5 (#4933 × #5870 on the new input):** doctrine § 3 Step 5 names the input that velocity standard § 9 defines. *Shared surface:* doctrine § 3 Step 5 and velocity standard § 9. *Verification method:* `grep -c -i -F 'files changed per planned point' release/references/standards/bundle-composition-doctrine.md` at least 1. Baseline 0.
- [ ] **CIAC-6 (#4933 × #5870 × #6856 on the size bound):** the seed weights are unchanged. *Shared surface:* `core/config/platform-config.toml.template`. *Verification method:* `grep -c -F 'release_class_capacity_weights = { routine = 1.0, novel = 1.15, cross-cutting = 1.3, hotfix = 0.9 }' core/config/platform-config.toml.template` expect 1. Baseline 1.
- [ ] **CIAC-7 (#5870 × #4933 on the step numbers):** Steps 1–7 keep their numbers. *Shared surface:* doctrine § 3. *Verification method:* `grep -c -E '^### Step [1-7] — ' release/references/standards/bundle-composition-doctrine.md` expect 7. Baseline 7.

`CIAC-LINT-SUMMARY	declared=7	parsed=7	clean=7	declared-deferral=0	flagged=0`

## Release Class

**Release Class: `novel`** (as the milestone declares). Trigger (b), a D-class decision in the plan, and trigger (c), a decision record, both fire. `cross-cutting` does not: 1 stage file, 1 of the 6 rule-defining surfaces, 1 or 2 internal edges, against 3 for each. Posture: Standard engagement, Deep Stage 9 review, Stage 5 bias ALL, 30-day outcome window.

## Verification Plan

### Per-Issue Verification

`ac_baseline: { #5870: 8, #4933: 5, #6856: 4, read_at: aaed832565c0dcf3cfe6be6d5dbf12d18d9a6629 }`

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #5870 | AC-1 | `grep -c -F 'candidate work-item set' release/references/standards/bundle-composition-doctrine.md` at least 1 [READER-GRADED — the entry sits before Step 1, takes a candidate set, returns hypotheses, and Steps 1–7 are not renumbered] | at least 1. Baseline 0 |
| #5870 | AC-2 | `grep -c -F 'Rule 14' release/references/standards/bundle-composition-doctrine.md` at least 1 [READER-GRADED — both limbs required, evidence source and failing condition named, co-location ruled out; fixtures #388 and #254 fail, #461 passes, the 16-item set fails the member limb] | at least 1. Baseline 0 |
| #5870 | AC-3 | `grep -c -i -F 'leave unbundled' release/references/standards/bundle-composition-doctrine.md` at least 1 [READER-GRADED — all four outcomes and the no-signal path] | at least 1. Baseline 0 |
| #5870 | AC-4 | `grep -c -e 'A5\.1' -e 'A1\.1' release/references/standards/bundle-composition-doctrine.md` at least 2 [READER-GRADED — one § 11 row each, with a boundary] | at least 2. Baseline 0 |
| #5870 | AC-5 | `grep -c -F 'group_by(.labels[].name' release/references/standards/bundle-composition-doctrine.md` expect 0 [READER-GRADED — no A5.1 or A1.1 predicate, threshold or command is restated] | expect 0. Control: the same grep on `stage-03-bundle.md` returns 1 |
| #5870 | AC-6 | `grep -c -F 'total tickets > 15' release/references/standards/bundle-composition-doctrine.md` expect 0 [READER-GRADED — 16 XS does not fire, 5 XL does] | expect 0. Baseline 1 |
| #5870 | AC-7 | `grep -c -i -F 'did not cohere' release/references/standards/bundle-composition-doctrine.md` at least 1 [READER-GRADED — the candidate set is larger than the bundle, with a reason per excluded item] | at least 1 |
| #5870 | AC-8 | `grep -c -i -F 'cohesion test' release/skills/release-planner/SKILL.md` at least 1 [READER-GRADED — Step 4 names the doctrine as the resolver when file overlap and dependency order disagree] | at least 1 |
| #4933 | AC-1 | `grep -c -i -F 'files changed per planned point' release/references/standards/release-velocity-tracking.md` at least 1 [READER-GRADED — per-class medians recorded with and without deferral rows, under the reading in decision 2] | at least 1. Baseline 0 |
| #4933 | AC-2 | `grep -c -i -F 'shuffled' release/references/standards/release-velocity-tracking.md` at least 1 [READER-GRADED — Stage 7 runs the recipe as written and records both vectors and the shuffled rate, under the reading in decision 2] | at least 1. Vector today: the seeds |
| #4933 | AC-3 | `grep -c -i -F 'out of scope for the weight' release/references/standards/bundle-composition-doctrine.md` at least 1 [READER-GRADED — larger cross-cutting bundles are stated as out of scope, with the reason] | at least 1. Baseline 0 |
| #4933 | AC-4 | `grep -c -i -F 'hotfix' release/references/standards/release-velocity-tracking.md` at least 2 [READER-GRADED — held at its seed until 10 releases] | at least 2. Baseline 1 |
| #4933 | AC-5 | `grep -c -i -F 'single-class' release/references/standards/release-velocity-tracking.md` at least 1 [READER-GRADED — both control arms recorded with their results] | at least 1 |
| #6856 | AC-1 | `grep -c -F 'release_size_target_pts' release/references/standards/bundle-composition-doctrine.md` at least 3 [READER-GRADED — § 4 names the Step 5 disposition and cites the band, under the reading in decision 4] | at least 3. Baseline 2 |
| #6856 | AC-2 | `grep -c -F 'whatever the ticket count' release/references/standards/bundle-composition-doctrine.md` at least 1 [READER-GRADED — 8 tickets above band route to § 4] | at least 1 |
| #6856 | AC-3 | `grep -c -F 'triggers nothing' release/references/standards/bundle-composition-doctrine.md` at least 1 [READER-GRADED — control: a within-band bundle, 16 XS cards included, triggers nothing] | at least 1 |
| #6856 | AC-4 | `grep -c -F 'measures identity, not size' release/governance/release-process.md` at least 1 [READER-GRADED — the bundle-mutability protocol's churn classification agrees with the doctrine: A7 routes a band breach to § 4 whatever the delta reads] | at least 1 |

Release-level: `deploy.sh --check`, doc links, reference durability, record-number integrity, package freshness. Full suites run on CI only. Four more probes cover the files Stage 5 added:

| Verification Method | Expected Result | Baseline |
|---|---|---|
| `grep -c -F 'recalibration-look' release/references/pipeline/stage-13-close.md` expect 1 | expect 1 | 0 |
| `grep -c -F 'delivered-vs-planned ratio' release/governance/release-process.md` expect 0 | expect 0 | 1 |
| `grep -c -F 'N=3 recalibration' release/references/pipeline/stage-13-close.md` expect 0 | expect 0 | 1 |
| `grep -c -F 'N=3 recalibration' release/references/how-to/hub-spoke-bridge.md` expect 0 | expect 0 | 1 |

## Quota Budget

**Verdict: PASS** (Checkpoint A). Parallel-eligible spokes: Stage 5: 2 · Stage 7: 1 · Stage 8: 1. Worst batch: two spokes, one `size:L` and one `size:M`, about 10% of a window [INFERRED: roughly 5% per spoke on earlier runs]. The remaining window was not stated, so the conservative default applies. Checkpoint B still gates every launch.

## Design Inputs

What Stage 5 starts from. Text marked [RECOMMENDED] is a starting point; Stage 5 owns the final wording.

### The replacement signal for #4933

**What the criteria constrain.** AC1 and AC5 constrain the signal's per-class values. AC2 constrains the returned weights and what drives them. The signal can vary while the weights stand still, and that is what happens today.

**The hub's numbers reproduce, with one exception** [SOURCE: release log and archives at `aaed83256`; 134 releases mapped to their merges; recorded file counts equal git's in 125 of 126 comparable rows].

| Reading | Hub | Mine |
|---|---|---|
| Records · planned and delivered · at 1.00 · deferrals | 168 · 134 · 131 · 3 | same |
| Medians, routine / novel / cross-cutting / hotfix | 1.12 / 1.50 / 1.55 / 2.62 (n 13 / 71 / 37 / 4) | same |
| Shuffle p: routine–novel, routine–cross-cutting, novel–cross-cutting | 0.20 / 0.09 / 0.86 | 0.200 / 0.099 / 0.868 |
| Order the same in both halves | yes | **No.** Routine is lowest in both. In the older half cross-cutting is 1.25 and novel 1.61; in the newer half 1.55 and 1.50 |

95% bootstrap intervals overlap: 0.96–1.41, 1.27–1.77, 1.22–1.79, 0.70–4.00.

**The three alternates**

| Signal | Routine / novel / cross-cutting | n | Best p vs routine | Verdict |
|---|---|---|---|---|
| Repair commits per point | 0.74 / 0.39 / 0.55 | 126 | 0.074 | Reject. Routine reads as the heaviest class |
| Hours, first commit to merge, per point | 2.31 / 1.50 / 1.20 | 126 | 0.136 | Reject. The order is fully reversed; it follows fixed overhead |
| Files beyond the size class's own count, per point | none / −0.07 / 0.26 | 32 | cannot be computed | Reject. No routine release since the rubric began, 11 of 32 values are negative, and novel–cross-cutting p is 0.39. Three of the 35 releases are left out because their size labels do not add up to the planned points |

One line each, not chased: event rows per point follow fixed overhead; points over the band is circular; cost per planned point is already named in §§ 7a and 11 and has no rows yet.

**Confounds.**
- *Bundle size:* not the driver. The signal falls slightly with size (rank correlation −0.20), and the seed order holds in both small and large bundles.
- *Time:* weak (0.11).
- *Rubric change of 2026-10-22:* real. Before it, cross-cutting (1.23) sat below novel (1.42). After it, 1.73 against 1.50, with no routine release at all. The pooled order leans on two different meanings of a point.

**Noise control.** I fixed the procedure and the decision rule in writing before any shuffle or alternate ran, and changed neither afterwards.

| Rule | Real labels, deferral rows out | Real labels, deferral rows in | One class only | Shuffled labels, 10,000 runs |
|---|---|---|---|---|
| Bare: weight = median ratio to routine | 1.0 / 1.33 / 1.37 / 2.33 | 1.0 / 1.28 / 1.32 / 2.24 | no weight for absent classes | Not all 1.0: **100%**. Real order: **19.2%** (chance 16.7%) |
| Capped at 0.05, no noise test | 1.0 / 1.20 / 1.35 / 0.9 | 1.0 / 1.20 / 1.32 / 0.9 | seeds | Moves a weight: **100%** |
| **Capped, with noise test (recommended)** | **1.0 / 1.15 / 1.3 / 0.9** | **1.0 / 1.15 / 1.3 / 0.9** | **seeds** | Moves a weight: **7.9%** (2,000 runs) |

Order in every vector: routine / novel / cross-cutting / hotfix. A second null, one class split into random groups of the real sizes, gives 7.7%.

**Plainly:** shuffled labels pass "not all 1.0" as often as real ones. "Change nothing unless the separation is clear" and a weight set moved by evidence cannot both hold on today's data. The recommended vector is not all 1.0 only because it starts from the seeds. I do not count that as AC2 met on substance.

**The rule to write in § 9** [RECOMMENDED]
1. Take releases that delivered all their planned points and record a class and a file count.
2. Per class, take the median of files changed ÷ planned points. Divide by routine's median.
3. A class is eligible at 10 or more releases, with routine also at 10 or more.
4. Move an eligible weight only if a two-sided shuffle test against routine gives p ≤ 0.05.
5. Move it toward the ratio by at most 0.05 per recalibration, rounded half up to two decimals.
6. Record the population, the vector with and without deferral rows, the single-class control and the shuffled rate.
7. `hotfix` stays at its seed until it has 10 releases. It has 4.

8. Never pool rows merged before and after 2026-10-22. Print the medians for each side. The earlier rows were judged once, at the first look; only later rows can move a weight.

It ships as a short recipe in § 9, run for real at Stage 7. No new tool.

**Nobody runs this loop today:** `releases_since_calibration` still reads 0 after 134 usable records. A rule that states a trigger and an act must name its runner, so § 9 needs a row in the gate-efficacy register. Recommendation: record it as a named gap, unless Stage 5 finds an existing Stage 13 step to carry it.

**Against spike #4212's criteria**

| Criterion | Reading |
|---|---|
| Varies across releases | Yes. Across classes, weakly |
| Mechanical at Stage 13 | Yes. The Velocity field already carries both numbers |
| Gameable | Partly. Padding files raises it, and mass sweeps skew one release (93 files on 16 points). The median and the cap limit that |
| Content-only releases | Degrades safely. The field may be N/A and the row drops out |
| Negative result | Valid, and recorded: no candidate separates the classes at 5% today |

Record this verdict on #4212 at Stage 13, as its comment asks.

**AC3 wording:** the weight encodes ceremony, not size. Larger cross-cutting bundles (27 points on average, novel 17) are out of scope for the weight, because raw points already carry size and the signal divides it out.

**Why a decision record:** ADR-027 decision 5 fixes the input as delivered-versus-planned actuals. The authoring guide requires a new record that supersedes that clause in part, and a pointer on ADR-027. ADR-027 stays Accepted.

### The § 4 trigger

| Wording | 16 XS, in band | 5 XL, far over | 8 tickets, over | In band | Names the disposition |
|---|---|---|---|---|---|
| Today: more than 15 tickets | fires ✗ | silent ✗ | silent ✗ | can fire ✗ | ✗ |
| Literal "points **or** tickets" | fires ✗ | fires ✓ | fires ✓ | can fire ✗ | ✓ |
| **Step 5 says split; ticket count prompts a look only** | silent ✓ | fires ✓ | fires ✓ | silent ✓ | ✓ |

**What cannot be met as written.** #6856's first criterion gives the Step 5 disposition as "`> 25` effective pts, **or** `> 15` tickets". Taken literally, 16 one-point tickets fire it. The card's own third criterion says an in-band bundle triggers nothing, and #5870's sixth says the trigger must not fire on a raw count.

**The reading that works.** The criterion points at Step 5, and Step 5 has no ticket row and says points govern. So the trigger names both numbers and only points fire. The other four criteria then hold as written. This reads the operator's text rather than quoting it, so it is decision 4.

Proposed lead [RECOMMENDED]:

> When § 3 Step 5 resolves a bundle to *split* — effective points above the upper bound of `[bundling].release_size_target_pts`, whatever the ticket count — re-apply Step 1 per sub-capability. More than 15 tickets is a prompt to check readability and cohesion. On its own it triggers nothing.

Algorithm step 1 takes the same condition. The band is cited, so a recalibrated band moves the trigger.

### The § 4 step 4 end case

An edge justifies a merge. It does not exempt the merged milestone from the band. Proposed step 5 [RECOMMENDED]:

> Re-run Step 5 on each resulting milestone. In band: done. Still above: cut at the weakest edge, so that each side answers Step 1, sits in band and meets Step 7, and declare each cut edge as a cross-milestone dependency. If no such cut exists, stop and take gate G3-15's disposition menu to the operator. The agent never approves the overrun itself.

It always ends: each pass either cuts or stops.

### The churn unit

**`composition_delta_pct` stays in issues and is reconciled in words.** It asks "is this still the same bundle?" The band asks "how big is it?" Moving it to points would change a gate and an accepted record without answering either question better.

The real gap is that v4.48 grew in points while the churn read zero. Add to A7 [RECOMMENDED]:

> The delta counts issues because it measures identity, not size. Any change to membership, to a member's size class or to the release class also re-runs § 3 Step 5. A band breach routes to § 4, whatever the delta reads.

| Consumer | Edit |
|---|---|
| `release-process.md` A7 | yes, the clause above |
| `stage-03-bundle.md` A9.7 | no, it cites A7's threshold |
| `gate-criteria-spec.md` G-BR2 | no, the unit is unchanged |
| ADR-110 | no, accepted, and its statement stays true |
| `release-plan-template.md` | no, it prints the percentage |

The new clause also states a trigger and an act, so it needs a runner line. Recommendation: the same register treatment as § 9.

These are all five consumers [SOURCE: python scan of tracked files outside `release/releases/`; the control file, `release-process.md`, returns 4 hits].

### Placement and ownership

The entry is an unnumbered block, *Entry — from a candidate set to a grouping*, between the § 3 lead and Step 1. Steps 1–7 keep their numbers, so every "7-step" citation stays true.

- **In:** a candidate work-item set. **Out:** one or more candidate grouping hypotheses. Both terms are cited from the glossary, not redefined.
- **Each hypothesis** names its members, why they cohere, and each excluded item with its reason. It then enters Step 1.

| Surface | Owns |
|---|---|
| The doctrine | Milestone-level grouping, the cohesion test, the four dispositions |
| `composition-method.md` | Grouping above the milestone. At the milestone position it does nothing and routes here |
| Stage 3 A5.1 | The cluster-detection predicate, its threshold and the tracking container |
| Stage 3 A1.1 | Whether a candidate is still unclaimed and not already subsumed |

**Dispositions** [RECOMMENDED]

| Outcome | When |
|---|---|
| Single bundle | Passes the cohesion test, answers Step 1 as one capability, and is not above the band |
| Epic-equivalent container | Passes cohesion but needs two or more releases. A5.1 picks the container, and each slice is bundled on its own |
| Standalone item | Answers Step 1 alone and has no edge to another candidate |
| Leave unbundled | Cannot answer Step 1 alone, or A1.1 does not return it clear. Record the reason |

A candidate with **no clustering signal** goes to standalone if it answers Step 1 alone, otherwise to unbundled.

### Cohesion: hard predicate or guidance

**Guidance with a required, recorded result. No blocking gate** [RECOMMENDED].

Of 295 past milestones with two or more members, only 95 (32%) record the N-1 edges Rule 14 asks for, and 80 record none [SOURCE: issue bodies naming a fellow member, 7,474 issues read; controls: #461 returns 6, #388 returns 0]. Body mentions under-count true edges. A hard gate would mostly measure note-taking.

**How the limbs combine:** a bundle passes only if limb 1 **and** limb 2 both hold. Nothing substitutes for an edge.

- **Limb 1, edges.** Cite Rule 14. Also require one connected group: 16 of those 95 pass the count while split into separate groups. A common surface counts only when it is written as a relation between two named members, such as one defining what the other reads. Editing the same file is not a relation.
- **Limb 2, members.** Each member delivers an observable increment, or is a declared enabler naming the member it enables. A set with no independently deliverable member fails.
- **The criterion's case**, no edge and no common surface, fails limb 1. So does a batch that shares only a file.
- **On failure:** cut at the weakest edge, route the pieces through the dispositions, or record an operator override.
- **Shapes 3 and 4** [for Stage 5]: keep them, but as declared batches with a measurable AFTER, never as a capability slice.
- **Runner:** `release-hub` Mode R group 6, through a new sub-check `cohesion-test-performed`. It asks whether the test ran and was recorded, not whether it passed. A missing record is reported and blocks nothing. The register gains two rows, one for the cohesion test and one for A7's size line.

### Folding

#6856's § 4 work folds into #5870's edit (commit 1). Its churn clause ships as commit 4. All four of its criteria keep their own verification rows.

### Applicability

Seven spokes, as in the matrix above. Stage 5 runs as two because #4933's decision record and #5870's method need different reading. Everything after it is single.

### Notes for Stage 6

- **This milestone would fail its own new test.** It has 3 members and 1 recorded edge where Rule 14 asks for 2. The rules apply forward only, so nothing changes here [SOURCE].
- The doctrine's § 11 intro says nine siblings and lists ten. Reconcile it in commit 2 when the two rows land.

## Tier-A Activated Design Artifacts

| Card | Artifact path | Flow class | Trigger | Tier |
|---|---|---|---|---|
| #5870 | `release/references/standards/bundle-composition-doctrine.md` § 3 *Dispositions*, marker name `bundle-candidate-disposition` | decision-tree | process-flow row of `design-artifact-standard.md` § 7: the table routes through gate G3-15 and `release-planner` cites it as canonical | A — new |
| #5870, #6856 | Tier-B: NOT ACTIVATED. The doctrine's `size-class-assignment` and `release-process.md`'s `ciac-verdict-reading` depict edited files, and no edit falls inside either region | — | — | — |

## Operational Deployment Manifest

N/A — enumerated over skill copies, schema migrations and memory evictions. The two skill packages deploy through the standard Stage 13 skill deployment; no schema migration and no memory eviction is present in this release.

## Deviation Log

| # | Stage | Change from the approved plan | Why |
|---|---|---|---|
| 1 | 5 | Two files added: `stage-13-close.md` and `hub-spoke-bridge.md` | Both described the old recalibration method, and the first names who takes a look |
| 2 | 5 | Two stricter rules in the design were taken out before the build: a missing record that fails readiness, and a bundle that needs two members that deliver | Neither is in the approved plan, and no acceptance criterion needs either |
| 3 | 5 | The signal's class order matches the seed weights only when rows from both sides of 2026-10-22 are pooled. Before that date the medians read routine 1.12, cross-cutting 1.23, novel 1.42, and no routine release has closed since | Found at Stage 5, after the plan was approved. The approved rule, that weights stand until the evidence is clear, is unchanged |
| 4 | 6 | Three process-catalog pages added, for line citations only | The new register rows move the lines those pages cite. The catalog's own resolver rewrote them |
| 5 | 6 | One more commit than planned: "one of these forms" became "either of these forms" | The count-structure check read "one" as a stated count above a list of two |
| 6 | 6 | `main` merged into the branch before testing | `main` moved during the build and four files conflicted. Both history rows were kept, and the citations were resolved again |
| 7 | 7 | Two more files added, one comment each: `platform-config-schema.md` and `compute-release-velocity.sh` | This release made both comments false. The operator rules on them at Stage 9 with the two files added at Stage 5 |
| 8 | 7 | The entry and the dispositions leave out a card that is not Approved | As built, an unapproved card read as a milestone of one. Stage 3 takes only Approved cards |

## Deferred Items

None. All three cards are delivered in full.

Four follow-ups are folded into the open epic #6388, with their evidence: a rule that two members must each deliver, the two new register rows that have no members until a later milestone is created, and the wording of Step 7's dependency limit.

## Verification Evidence

#### Recalibration look

The first look, taken at Stage 7 on 2026-12-22 with the recipe in `release-velocity-tracking.md` § 9. Every weight stands. The next look counts from the `since:` line.

```text
rows read: 128 | not read, by first missing part: {'N/A': 10, 'files': 5, 'class': 1, 'delivered': 2, 'planned': 22}

since: 0 routine rows
  deferral rows out: weights {'routine': 1.0, 'novel': 1.15, 'cross-cutting': 1.3, 'hotfix': 0.9} p {} rows and median {'novel': (22, 1.5), 'cross-cutting': (11, 1.73), 'hotfix': (2, 3.25)}
  deferral rows in:  weights {'routine': 1.0, 'novel': 1.15, 'cross-cutting': 1.3, 'hotfix': 0.9} p {} rows and median {'novel': (22, 1.5), 'cross-cutting': (11, 1.73), 'hotfix': (2, 3.25)}
  fewer than ten routine rows: every weight stands, and no control can run

before: 13 routine rows
  deferral rows out: weights {'routine': 1.0, 'novel': 1.15, 'cross-cutting': 1.3, 'hotfix': 0.9} p {'novel': 0.2919, 'cross-cutting': 0.7247} rows and median {'routine': (13, 1.12), 'novel': (49, 1.42), 'cross-cutting': (26, 1.23), 'hotfix': (2, 1.73)}
  deferral rows in:  weights {'routine': 1.0, 'novel': 1.15, 'cross-cutting': 1.3, 'hotfix': 0.9} p {'novel': 0.2886, 'cross-cutting': 0.8938} rows and median {'routine': (14, 1.17), 'novel': (49, 1.42), 'cross-cutting': (28, 1.23), 'hotfix': (2, 1.73)}
  single-class:      {'routine': 1.0, 'novel': 1.15, 'cross-cutting': 1.3, 'hotfix': 0.9}
  planted effect:    {'routine': 1.0, 'novel': 1.2, 'cross-cutting': 1.35, 'hotfix': 0.9}
  shuffled labels:   a weight moves in 37 of 500 runs

pooled: 13 routine rows
  deferral rows out: weights {'routine': 1.0, 'novel': 1.15, 'cross-cutting': 1.3, 'hotfix': 0.9} p {'novel': 0.2048, 'cross-cutting': 0.0982} rows and median {'routine': (13, 1.12), 'novel': (71, 1.5), 'cross-cutting': (37, 1.55), 'hotfix': (4, 2.62)}
  deferral rows in:  weights {'routine': 1.0, 'novel': 1.15, 'cross-cutting': 1.3, 'hotfix': 0.9} p {'novel': 0.1995, 'cross-cutting': 0.1127} rows and median {'routine': (14, 1.17), 'novel': (71, 1.5), 'cross-cutting': (39, 1.55), 'hotfix': (4, 2.62)}
  single-class:      {'routine': 1.0, 'novel': 1.15, 'cross-cutting': 1.3, 'hotfix': 0.9}
  planted effect:    {'routine': 1.0, 'novel': 1.2, 'cross-cutting': 1.35, 'hotfix': 0.9}
  shuffled labels:   a weight moves in 39 of 500 runs
```

#### Stage 7

PASS at `33239a025`, by a reader with no part in the design or the build. All 17 criteria, 7 cross-issue criteria and 4 release-level probes pass. #4933's first two criteria and #6856's first pass on the readings in operator decisions 2 to 4, not on their literal words. Milestones #388 and #254 fail the cohesion test, #461 passes, and the 16-item list fails both parts. Two minor and two cosmetic defects were found and fixed.

#### Stage 8

PASS at `95f59039c`, by a second reader with no part in the design, the build or Stage 7. All 17 criteria pass. From 14 mixed cards the entry rebuilt milestone #371 exactly and refused milestone #394 as a collection; the reader had seen milestone titles while choosing, so this was not blind. One minor and one cosmetic defect were found and fixed.

## Deployment Execution Log

(Populated during Stage 12.)

## Change Description

### Outcome

Milestones can now be formed from a plain list of cards. The bundling doctrine builds the groups, tests whether each one holds together, and gives every card a recorded place. Points decide when a group is too big, and the release-class weights can only move when the release record shows a clear difference.

### Issues resolved

| # | Outcome | Status |
|---|---|---|
| #5870 | The doctrine starts from a set of cards. An entry builds groups from what one card needs from another, a cohesion test can fail a convenience batch, and every candidate gets a disposition | DONE |
| #4933 | Recalibration reads files changed per planned point, where it read a ratio that only moved when work was deferred. A weight moves only on a clear noise test, and today none does | DONE |
| #6856 | A group splits on points. The ticket count prompts a look, and the churn rule says what happens when only one of the two is breached | DONE |

### Key decisions

- **D-ReleaseClass:** `novel`. The doctrine gains an entry and a test it did not have (§ Release Class).
- **D-Version:** versioned, bump class minor. The number binds at the Stage 12 claim.
- **D-C Branch Topology:** SINGLE. All three cards edit the doctrine.
- **The cohesion test is required and recorded, and it blocks nothing.** Links between cards are often not written down, so a hard gate would stop sound work (R4).
- **The entry sits ahead of Step 1 and the steps keep their numbers,** so no citing file had to change.
- **The four seed weights stand.** The record does not confirm them. It only fails to overturn them (Deviation Log row 3).

### Reversibility

**CHEAP / HIGH confidence.** `git revert` of the merge commit restores the old text and both skill packages. No stored data changes shape, and the version tag stays.

### Downstream impact

- **What changes for the operator:** a request to group cards can start from the cards alone. The answer names each group, why it holds together, and where every leftover card goes. Existing milestones are not re-bundled, re-sized or re-labelled.
- **What to expect from the weights:** "no change" for a long time. No routine release has closed since 2026-10-22, and the next look waits for ten.
- **What this enables next:** later bundling runs produce the cohesion and size-line records that the two new register rows count.
- **Affected surfaces:**
  - `release/references/standards/bundle-composition-doctrine.md`: the entry, the cohesion test, the dispositions and the split trigger
  - `release/references/standards/release-velocity-tracking.md` § 9: the recalibration method and its recipe
  - `release/governance/release-process.md`: the churn rule
  - `release/skills/release-planner/` and `release/skills/release-hub/`: both run the new rules, and both packages are rebuilt
  - `core/ADRs/`: one new decision record, which supersedes one decision of ADR-027
  - `core/config/platform-config.toml.template`: the calibration comment. No value changed
- **Known limit:** a chain where only the last card delivers can pass the cohesion test. The doctrine prompts a look and does not fail it.
- **Carried forward:** § Deferred Items.

### Cross-references

- Release plan: § Header, at the top of this file
- Milestone: `bundle-doctrine-runs-from-evidence` (milestone 419)
- Planning sub-task: #9810
- User-facing release note: `release/releases/notes/`, named by version at the Stage 12 claim
