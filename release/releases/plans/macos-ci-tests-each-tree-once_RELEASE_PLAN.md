---
title: Release Plan — macos-ci-tests-each-tree-once (the seven Stage 4 cards and the card amendment A1 added, on one branch, one pull request and one merge)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump-class minor; the Stage 4 provisional display v6.08 is stale, because v6.08 has since been tagged; the concrete number binds only at the Stage-12 atomic claim)
milestone: macos-ci-tests-each-tree-once
release_class: cross-cutting
reversibility: MODERATE / Confidence HIGH (the Stage 4 rollback strategy; amendment A1 states MEDIUM for its own design) — eight cards on one branch, one pull request and one merge. The Stage 4 rollback strategy rates a revert of the single merge commit CHEAP and the two decision records MODERATE (superseded, never deleted); amendment A2 rates its two-job split MODERATE, because the branch-protection change it adds is undone by the operator. A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `macos-ci-tests-each-tree-once`

**Milestone:** `macos-ci-tests-each-tree-once` (milestone 464). Eight cards. The seven planned at Stage 4, by the titles the Stage 4 plan comments carry: **#9129** — Stop running the hook test harness inside both of install-regression's CI passes; **#9139** — Drop the macOS leg of the cross-platform install matrix and run ./qa.sh in install-regression; **#9130** — Run the hook suites' timing arms only when a hook input changes, with an in-job skip that still reports; **#9116** — The hook suites' remaining wall-clock ratio arms follow runner load and can fail the required macOS check; **#8838** — Reword the four remaining failure-path print lines of the hook suites' timed arms to the class; **#9135** — Skip post-merge macOS re-runs when the merged tree equals a tree the pull request already passed; **#9119** — Re-test pull requests against current main before they merge. The eighth, **#9688**, joined by amendment A1 (operator ruling, 2026-12-14, Monday). Its outcome: on a hook-changing pull request, the slowest of at least five macOS hook-job runs takes 82.5 min or less, so the 110 limit stays the run time plus a third, and every assertion is kept. The Stage 4 planning sub-task is **#9638**; it carries every source of this file.

**Version identity:** **versioned** (WV-1) — bump-class **`minor`**. The concrete number binds only at the Stage-12 atomic claim: the branch and this file stay slug-primary while in flight, and the Header **Version** cell carries the double-brace release-version placeholder, which this file reproduces in that cell only.

**Topology:** D-C **SINGLE** — one release branch, `release/macos-ci-tests-each-tree-once`; one pull request, #9679; one merge into `main`.

**Concurrency posture:** **P0 fully serial** — one Engineering chip at a time, each waiting for the prior commit to land on the release branch.

**Release class:** `cross-cutting`; Stage 9 review depth **Deep**.

**Baseline SHA (Stage 4):** `cbea4f27046685f283b393c88f7beafe81c00036` (`origin/main`, read 2026-12-12T03:37Z, Saturday UTC / Friday 2026-12-11 local).

**Merge hold (Stage 4):** no merge to `main` until the coordinator releases it. The Stage 4 sentence holding the `release-tooling-smoke.yml` edit until #9480 lands is withdrawn by the Collective Review amendment (§ 1, carried in § Plan Amendments): #9480 has merged, and this release does not edit that workflow.

> **Provenance and precedence.** This file was **reconstructed at Stage 9 Plan Review**. It was **not committed at Engineering Commit 0**: no plan file existed on the release branch before this commit, and the operator ruled at Stage 9 to commit one. Its only sources are comments on the Stage 4 planning sub-task #9638, each authored by the repository owner (Comment-Ingestion Trust Boundary), consumed in this order; where two differ, the later one governs:
>
> 1. **The Stage 4 plan comments** — "Stage 4 Release Planning — macos-ci-tests-each-tree-once", Part 1/2 (the plan, transcribed below) and Part 2/2 (the Phase A0 re-review artifact for G-PL5 criterion (d); cited, not transcribed, because it is evidence for the plan rather than plan content).
> 2. **The Collective Review scope-lock comment** — "Collective Review: scope lock (Stage 5 → 6)", carried in § Operator Decisions.
> 3. **The plan amendments** — "Plan amendment: Collective Review", which amends the Stage 4 plan section by section under the scope lock's authority; "Plan amendment A1: #9688 joins ms464", which added #9688 as the eighth card; and "Plan amendment A2 — #9688: two macOS hook jobs and a fail-closed join", which amends A1's design. The Collective Review amendment and A2 are read as part of the amendment chain that added #9688, because CIAC-3's expected count, three of the declared ADDs and the first exception below rest on them.
>
> **How the amendments are applied.** The Collective Review amendment's changes to the Stage 4 File Change Matrix, Contention Map, Risk Register, Cross-Issue Acceptance Criteria, Delivery Strategy and Verification Plan are applied in place in those sections, each marked where it lands. Every section of that amendment, A1 and A2 are also carried as posted in § Plan Amendments, so each in-place change can be read against its source. The File Change Matrix rows the Collective Review amendment imports from the Stage 5 designs "as posted" are outside these sources and are not transcribed. Not consumed: the milestone readiness briefing, the Stage 4 plan gate's decision record, the decision-record-issues note, and plan amendment 2 (scope cut). Consumed for one Stage 12 step only, the `enforce_admins` change: the Stage 6 decision record on the identical-tree skip precondition, which records the operator's decision to turn `enforce_admins` on at Stage 12, and the withdrawal of amendment 2, whose standing Stage 12 step says the same (DEV-10).
>
> **The two exceptions — the only changes of scope or criterion this file makes beyond its sources** (each also in § Deviation Log):
> 1. **The AGGREGATE line is placed on `Hook harness phase join`** rather than `Hook test harness (macOS)`, in CIAC-10's method, in CIAC-1, and in the #9129 AC-3 row's method: after #9688's split (amendment A2) the joined check prints the AGGREGATE line and the runtime-suite selection map names it (Stage 8 finding F-S8-04).
> 2. **Nine File Change Matrix rows** are added for delivered files the matrix lacked, each with the card that delivered it: `core/automations/registry.md` (#9130), `core/deploy/tools/resolve-automation-binding.sh` (#9130, #9135), `core/hooks/tests/ghsa-xxjm-long-input-matchers.test.sh` (#9688), `core/deploy/tools/README.md` (#9135, #9688), and five pages under `core/process-catalog/engineering-harness/`: `flip-gate-to-enforce.md`, `graduate-gate-modes.md` and `review-warn-log-drains.md` (#9135), and `route-scan-verdicts.md` and `run-scheduled-audit.md` (#9130, #9135).
>
> The five conditional matrix rows still open after the Collective Review are resolved by what the branch delivered, under the same rule the Collective Review applied (DEV-9).
>
> Every other change from the source text is form only and is listed in § Deviation Log (DEV-8).

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — the durable determination (D-Version, a recorded determination at Stage 4: WV-1; workflow, test-harness and rule edits are material; no new skill and no new governance file). The Stage 4 provisional display was `v6.08`; `v6.08` has since been tagged, so the slot is computed by the Stage-12 atomic claim at the merge SHA and nothing is pre-reserved |
| **Date Created** | 2026-12-12 (Saturday, UTC) — the Stage 4 plan; this file committed 2026-12-18 (Friday) at Stage 9 |
| **Release Manager** | Agent-assisted (release-hub) |
| **Status** | Executing — Stage 9 Plan Review: this file reconstructed and committed |
| **Branch** | `release/macos-ci-tests-each-tree-once` |
| **PR** | #9679 |
| **Milestone** | `macos-ci-tests-each-tree-once` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-12, domain: software }`

Every matrix path is an internal platform artifact (CI workflows, test harness, ADRs, rule text), so external sourcing does not apply (Form X); the deliverable class is `software`.

## Summary (30 seconds)

- **Plan state:** ready for the Phase B D-Gate. This spoke edited no card and no milestone; five Tier-1 [ADJUST] items go to the hub, one of them the G-PL4 re-scope of #8838 that the operator renders (below).
- **Scope:** 7 cards, 21 raw / 27 effective. *[Stage 9 note, DEV-8: eight cards with #9688, amendment A1.]* The G3-15 override stands and is not re-opened. One branch, one PR, P0 fully serial.
- **Sequence:** W0 two ADRs at Stage 5 → W1 #9129 → W2 #9139 → W3 #9116 → W4 #9130 then #8838 → W5 #9119 then #9135. Every file #9480 also edits lands in W5 or later; the block-egress parts wait for milestone `egress-residual-spellings-refused-or-recorded` (456) or re-sync with it.
- **Release Class (proposed):** `cross-cutting` — keep the milestone's declaration. The taxonomy's trigger (c) fires only when the bundle-declared design edges count as compositional edges (the corpus defines no other reading); `novel` triggers (b) and (c) fire unambiguously. Operator renders.
- **D-Version (recorded determination, not a choice):** `versioned` (WV-1: workflow, test-harness and rule edits are material), bump-class `minor`, provisional display `v6.08`. #9480 is also `minor` and computes the same slot; the Stage-12 atomic claim settles it by merge order. *(Collective Review amendment § 1: `v6.08` is now tagged, so this provisional display is stale; the Stage 12 atomic claim computes the slot at the merge SHA.)*
- **Operator decisions:** D-ReleaseClass, D-Concurrency (P0), D-C topology (SINGLE), and the #8838 re-scope (widen or narrow).
- **Branch protection at Stage 12:** remove `Cross-platform install/QA (macos-latest)` **before** the merge, because the release PR's own run no longer publishes that context and a still-required context it never publishes blocks the merge. No other required-context change: enumerated over all 25 required contexts. *(Amendment A2 adds `Hook timing arms (macOS)` and `Hook harness phase join` as required contexts at Stage 12 and keeps enforce_admins on.)* *[Stage 9 correction, DEV-10: the operator turns `enforce_admins` on, since it is off on `main`.]*
- **Findings against the hub-injected context:**
  1. #9129 AC3 ("the full harness on every pull request and every push to `main`") is false once #9130 and #9135 ship in the same PR.
  2. #8838's own AC scan reads 2 more lines on `main` than the card names (two `block-fs-boundary.test.sh` FAIL lines added after it was filed) and 1 more on the 456 head. This is G-PL4 re-scope-changed.
  3. #9139's "Documentation Impact: None" misses process-catalog control C-217 ("three OS runners (3 contexts)") and its generated views.
  4. Milestone 464 carries no `## Parallelization Map` and no `Release-identity mode:` line.
  5. #9480 also edits the process-catalog register and two generated views, beyond the three files the description names.

## Dependency Graph

**Native dependencies:** 0 edges on all 7 cards, both directions. Probe: REST `issues/<N>/dependencies/blocked_by` and `/blocking`, plus GraphQL `issueDependenciesSummary.totalBlockedBy/totalBlocking`, over the 7 cards → 0 / 0 each. Sensitivity arm (same API, same call shape): #9289 → `blocked_by` returns 3 issues; 6 of the 100 most recently updated issues carry native edges. The zero is real; every edge below is bundle-declared (card text or the milestone's internal sequence).

```
W0  ADR-A "CI change selection always reports" ──► #9130, #9135, #9129
W0  ADR-B "Merge-time verification without a merge queue" ──► #9119, #9135

#9119 ──design──► #9135      #9135 AC4 records #9119's decision before Stage 5 closes
#9135 ──design──► #9130      #9130 AC3's push-to-main cadence is defined against identical-tree skipping
#9116 ──design──► #9130      the timing-arm set and its unit are designed once (milestone step 4)
#9116 ──co-edit──► #8838     the same four FAIL print calls
#9129 ──contention──► #9139  the same install-regression step list (milestone steps 2–3)
```

| Edge | Type | Basis |
|---|---|---|
| #9119 → #9135 | design | #9135 AC4; the `strict` decision changes #9135's saving (card text) |
| #9135 → #9130 | design | #9130 AC3 ("until identical-tree skipping lands"). Both land in one merge, so #9130 is authored to the end state (finding F2) |
| #9116 → #9130 | design | Milestone step 4: measure first, then selection and skip state |
| #9116 → #8838 | co-edit | `block-rm-prefer-trash.test.sh:2181`, `block-egress.test.sh:3891` and `:4743`, `command-position-fp-control.test.sh:777` are #8838's lines and #9116's arms |
| #9129 → #9139 | contention | Both edit install-regression's step list in `install-tests.yml` |

Cycles: 0, enumerated over 7 nodes and 5 edges; a topological order exists (#9119, #9129, #9116, #9139, #9135, #9130, #8838). Taxonomy trigger (c) count: 3 design edges (#9119→#9135, #9135→#9130, #9116→#9130); the co-edit and contention edges are not counted.

Design edges are discharged at Stage 5 (W0 and the per-card designs), not by build order. The build waves below follow file contention and the #9480 and 456 holds, which is why #9119 and #9135 build last even though they design first.

### Cross-milestone edges

| Other milestone / item | Direction | Edge type | Class | Evidence |
|---|---|---|---|---|
| `egress-residual-spellings-refused-or-recorded` (456; branch `87d5cd86e`, no PR) | 456 → this | file-contention + input | **Ship-gating** for #9130's skip list (re-take the timing-arm census on the post-456 tree); **not build-blocking** for #9116 / #8838 (re-sync) | It edits `block-egress.test.sh`: 75 hunks over base lines 1955–4842; it adds timed arms (`AC-E007-NX` via `e007_n_timed`, `AC-E007-K8-RATIO`). Hunk intersection: 0 with #8838's lines 3891 / 4743, 0 with the E007_N bound definitions; 7 hunks at base lines 4699–4725 sit immediately above `e007_ng_timed` (adjacent, not overlapping). It also edits `core/rules/bypass-mode-readiness*`, an input of #9130's widened trigger set (C2-6) |
| `organization-protection-and-placement` (#9480, head `0c793ed4f`, open, BLOCKED) | #9480 → this | file-contention + input | **Build-ordering by coordinator directive** for `release-tooling-smoke.yml`; re-sync for the rest; generated views are regenerated, never hand-merged | Path ∩ with this plan's matrix = 6: `.github/workflows/release-tooling-smoke.yml`, `core/standards/gate-efficacy-standard.md`, `core/process-catalog/definitions/controls-register.tsv` (it edits C-061 / C-067 and adds C-458..C-461; this release edits C-217), `core/process-catalog/views/controls-cited.md`, `core/process-catalog/views/jobs.md`, and the conditional `core/config/allowlists/script-execution-allowlist.txt` row. Inputs it edits: `core/hooks/tests/setup-ci-layout.sh`, `core/hooks/lib/{hosted-body,memory-ref-patterns,tracker-config}.sh`, `core/rules/bypass-mode-readiness*` |
| `every-ci-job-bounded-and-tiered` (#9131, #9132) | this → it | soft + downstream file-contention | Neither | #9135 builds ahead of #9131 (Dependency Exception: merge-time capacity binds). #9132 also lowers `live-population-floor`; the later milestone re-syncs |
| #8489 (approved, unmilestoned) | constraint on #9135 | soft | Neither | The push-range secret scan stays unskipped |
| `epics-compose-by-a-codified-method` (#9624, head `5fda7a941`) | — | conditional file-contention | Neither | Path ∩ = 1 of its 24 paths: `core/config/allowlists/script-execution-allowlist.txt`, and only if Stage 5 adds a helper script (`CONDITIONAL:NEW-HELPER-SCRIPT`); distinct rows, re-sync (control: the same comparison returns 6 for #9480) |
| #9134 → #7889 | outside | — | — | Excluded from this milestone; 0 native edges on either (prose-only) |

### Parallelization Map — absent (Tier 1 [ADJUST] for the hub)

Milestone 464 carries no `## Parallelization Map (recorded YYYY-MM-DD)` section (sibling milestone 465 has none either; sensitivity: 456 and 459 carry one). Milestone 464 was bundled after the convention was adopted, so the Stage-3 A9.6 map is owed. The hub adds it; this spoke cannot edit the milestone. Draft, from the edges above:

```
## Parallelization Map (recorded 2026-12-12)

**Verdict:** Tier-B soft-coupled — bidirectional scan; no hard edge.

| Other milestone | Direction | Edge type | Body confirmation |
|---|---|---|---|
| egress-residual-spellings-refused-or-recorded | 456 → this | file-contention | Both edit core/hooks/tests/block-egress.test.sh; #9130's timing-arm census is re-taken after 456 lands. |
| organization-protection-and-placement | #9480 → this | file-contention | Five shared paths (release-tooling-smoke.yml, gate-efficacy-standard.md, the controls register and two generated catalog views), plus the script-execution allowlist if Stage 5 adds a helper script. release-tooling-smoke.yml stays off this branch until #9480 merges. Version slot: both minor; the atomic claim resolves it. |
| every-ci-job-bounded-and-tiered | this → it | soft | #9135 builds ahead of #9131 (merge-time capacity binds); #9132 re-syncs live-population-floor. |

epics-compose-by-a-codified-method: no edge unless Stage 5 adds a helper script; then both edit the script-execution allowlist, on distinct rows.

Tier-S: no sibling declares a rename, relocate or delete (0 R/D rows across three in-flight siblings).
Native dependencies on the member cards: 0 blocked-by, 0 blocking.

**Reconfirm procedure:** the Stage-3 A9.6 template's block, unchanged.
```

Adding it edits the milestone description, which moves G-PL5 operands L3a and L3b. A later Stage-4 re-spawn would then MISS the cache and re-run PT-1..4 — expected, not a defect.

Amendment A1 adds #9688 as the eighth card. The sources record no dependency edge for it beyond A1's sequencing (§ Implementation Sequence).

## Implementation Sequence

P0 fully serial: one Engineering chip at a time, each waiting for the prior commit to land on the release branch.

| Wave | Work | Gate before it starts | Notes |
|---|---|---|---|
| W0 (Stage 5) | ADR-A "CI change selection always reports" (#9130, #9135, #9129) and ADR-B "Merge-time verification without a merge queue" (#9119, #9135) | Stage 5 activation | Numbers come from `release/tools/renumber-adr.py --detect` when each is authored, not now. Placement `core/ADRs/` (ADR-241 precedent), each with its `core/ADRs/README.md` entry |
| W1 | #9129 — the hook floor out of both install-regression CI passes | W0 ADR-A accepted | First, so the release's own pushes stop paying for the triple harness run |
| W2 | #9139 — the matrix leg out, `./qa.sh` into install-regression | W1 landed | Same step list as W1. The C-217 register row and its regenerated views move to W5 (#9480 edits the same register) |
| W3 | #9116 — load-stable unit for the ratio arms | W2 landed | The `block-rm-prefer-trash` and `command-position-fp-control` parts first; the `block-egress` part after 456 merges, or re-synced with it |
| W4 | #9130, then #8838 | W3 landed; 456 merged or re-synced; #9480's selection inputs re-read | #9130's census is re-taken on the post-456 tree. #8838 rewords after #9116 settles the same print calls, to the scope the operator renders |
| W5 | #9119, then #9135, then the catalog commit | #9480 merged (for `release-tooling-smoke.yml`, `gate-efficacy-standard.md`, the controls register and views), or re-synced | #9135's `install-tests.yml` and other-workflow parts may start before #9480 lands; its `release-tooling-smoke.yml` part may not |

**Amendment A1 sequencing:** #9688 is built and verified before Stage 7, because the release's own run cannot be green without it.

## Delivery Strategy

One release PR (one milestone, one merge). Stage 10 and Stage 11 are platform-satisfied (the PR diff is the dry run; git history is the snapshot).

**Stage 12 order** — the Collective Review amendment's § 6, which replaces the Stage 4 plan's order:

1. The coordinator releases the merge hold.
2. A.5 settles: the final head, re-synced onto `main` with #9624 and #9672 merged; every required row green except the one expected-missing context; the filtered reconciler (section 8) reads RECONCILED on that head; and the `AC-E007-K8-RATIO` precondition is read (re-verifying its bounds in the CPU unit, now that this release carries milestone 456's arm). *[Stage 9 correction, DEV-10: after amendment A2 the filtered read models the whole step-3 change, removing `Cross-platform install/QA (macos-latest)` and adding `Hook timing arms (macOS)` and `Hook harness phase join`, 26 contexts; a read that only removes the macOS context reads DIVERGED on the two new contexts.]*
3. The operator removes the required context `Cross-platform install/QA (macos-latest)`. This is the operator's Stage 12 stop.
4. Re-run the whole `Gate posture reconciliation (declared vs live)` run with `gh run rerun <run-id>`, never `--failed`, because the verdict job only republishes the measurement. Confirm the attempt advanced and the summary reads `live-read status: fetched (24 context(s))`, then require RECONCILED. *[Stage 9 correction, DEV-10: after amendment A2 the summary reads `fetched (26 context(s))`. The reconciler reads required contexts only, never `enforce_admins`, so this step also reads the protection's `enforce_admins.enabled` directly and requires `true`.]*
5. The A.6 read.
6. Just before B1, re-read A.5.1's divergence, reports only; if it is not zero, list the commits that landed since A.5.
7. B1: a plain merge, never an admin override.
8. B1.2, after the merge: read every push-triggered required check on `$MERGE_SHA`, reports only, including the content clause #9119 states.
9. B3: the atomic version claim.
10. B4: the deploy; `deploy.sh --deploy` re-lays the `core/rules/git-workflow.md` mirror (Check 9).
11. Live reads of the first identical-tree and differing-tree pushes to `main` (this release's own merge is one of them), the first nightly and the first weekly run: the post-merge-only criteria.

**Abort arm:** any push after step 3, or any A.5 or A.6 halt, re-adds the context before anything else. Re-adding it is CHEAP; the version claim in step 9 is IRREVERSIBLE.

**Amendment A2** widens step 3's protection change, made by the operator before the merge: remove `Cross-platform install/QA (macos-latest)`; add `Hook timing arms (macOS)` and `Hook harness phase join`; keep enforce_admins on. Gate posture reconciliation then reads RECONCILED. *[Stage 9 correction, DEV-10: `enforce_admins` is off on `main`, so the operator turns it on in this step, per the Stage 6 decision record on the identical-tree skip precondition; A2's "keep" rested on a premise that it was already on.]*

## Stage Applicability Matrix

**Stage 5 activation** (planning-solutioning-handoff § 3; any trigger on any issue activates the whole release):

| Issue | T1 | T2 | T3 | T4 | T5 | T6 | Verdict | Rationale |
|---|---|---|---|---|---|---|---|---|
| #9129 | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ACTIVATE | T3: a CI-only skip switch read by two callers is a contract |
| #9139 | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ACTIVATE | T4: lower the ratchet floor or keep it (depends on the dead macOS-only step); T6: C-217 and its views are outside its Affected Files |
| #9130 | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ACTIVATE | T3: skip-line and summary-line format; T4: nightly in `install-tests.yml` versus its own workflow; T6: `check-known-failures.py` may change |
| #9116 | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ACTIVATE | Its body defers the mechanism and the budget-arm scope to Stage 5 (T3 fires automatically) |
| #8838 | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ACTIVATE | T4 and T6: widen or narrow (G-PL4 re-scope) |
| #9135 | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ACTIVATE | T3: tree-identity contract; T6: the workflow census was delegated to Planning (below) |
| #9119 | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ACTIVATE | T1: new ADR; T5 counts 1 governance-root file (`core/rules/git-workflow.md`) |

Release-level verdict: **ACTIVATE**. The T3 riders (abstraction-altitude; structural-premise-review) travel with #9129, #9130, #9116, #9135 and #9119.

**Stages 5–13 per issue:**

| Issue | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|
| #9129 | ✓ | ✓ | ✓ | ✓ | ✓ | PS | PS | ✓ | ✓ |
| #9139 | ✓ | ✓ | ✓ | ✓ | ✓ | PS | PS | ✓ (operator context removal) | ✓ |
| #9130 | ✓ | ✓ | ✓ | ✓ | ✓ | PS | PS | ✓ (first nightly read) | ✓ |
| #9116 | ✓ | ✓ | ✓ | ✓ | ✓ | PS | PS | ✓ | ✓ |
| #8838 | ✓ | ✓ | ✓ | ✓ | ✓ | PS | PS | ✓ | ✓ |
| #9135 | ✓ | ✓ | ✓ | ✓ | ✓ | PS | PS | ✓ (first identical-tree push read) | ✓ |
| #9119 | ✓ | ✓ | ✓ | ✓ | ✓ | PS | PS | ✓ (protection read; mirror deploy) | ✓ |

PS = platform-satisfied (compressed). Stages 7 and 8 apply to every issue: each changes CI or test behavior, or a rule a gate reads. Stage 13: mark each card as closed at Stage 13 after its criteria are graded.

The sources carry no Stage Applicability row for #9688; amendment A1 sequences it before Stage 7.

## Contention Map

Planned intra-release `overlap_class` is estimated from each card's named regions, because no release branch exists for `check-line-range-overlap.py` to read. P0 serial resolves every row.

| File | Issues | Planned overlap | Sibling contention | Resolution |
|---|---|---|---|---|
| `.github/workflows/install-tests.yml` | #9129, #9139, #9130, #9135 | line-range-overlap (header comments; install-regression step list) | none | W1 → W2 → W4 → W5 |
| `core/hooks/tests/block-egress.test.sh` | #9116, #9130, #8838 | line-range-overlap (the E007_N print calls) | 456 (adjacent at base 4699–4725) | W3 → W4, after 456 or re-synced |
| `core/hooks/tests/block-rm-prefer-trash.test.sh` | #9116, #9130, #8838 | line-range-overlap (`:2181`) | none | W3 → W4 |
| `core/hooks/tests/command-position-fp-control.test.sh` | #9116, #9130, #8838 | line-range-overlap (`:777`) | none | W3 → W4 |
| `core/hooks/tests/block-fs-boundary.test.sh` | #9130, #8838 if widened | line-range-overlap if widened (`:2686`, `:2698`) | none | W4 |
| `core/hooks/tests/block-destructive.test.sh` | #9130 | — | none | W4 |
| `release/references/standards/runtime-suite-selection-map.md` | #9129 (row 5), #9130 (row 3) | append-pattern (different rows) | none | W1, W4 |
| `core/process-catalog/definitions/controls-register.tsv` + views | #9139 (C-217), #9130 (trigger cells, conditional) | append-pattern (different rows) | #9480 (other rows; views regenerate) | W5, regenerate after re-sync |
| `core/standards/gate-efficacy-standard.md` | #9119 (the merge-freshness row and its named-gap row), #9130 (the nightly's register row) | — | #9480 | W5 |
| `core/rules/git-workflow.md` | #9119 | — | none | W5; mirror pair (Check 9) |
| `release/references/pipeline/stage-12-execute.md` | #9119 and #9135 (conditional) | append-pattern | none | W5 |

Probe records:
- Intra-release map: each card's Affected Files, plus files added by this plan's findings. The matrix holds 31 rows: 30 exact paths and 1 conditional glob (sensitivity: the self-intersection returns 31).
- Sibling ∩: exact-path `grep -xF` of each sibling's `git diff --name-only <merge-base>..<head>` against the 31 rows (the glob row matched as a pattern). #9480: 6 of 111. #9624: 1 of 24 (the conditional allowlist row only). 456: 1 of 6. The non-zero arms are the sensitivity.
- 456 hunk intersection: computed mechanically over all 75 hunks (old range 1955–4842).

**Collective Review amendment (§ 3), applied:** the `.github/workflows/release-tooling-smoke.yml` row is dropped, because this release no longer edits it; the `core/standards/gate-efficacy-standard.md` row's Issues cell is restated above; and the rows below are added. Each overlap is a **rebase baseline**: it is already on `main` or lands before this merge, so the release re-syncs onto it rather than racing it.

| File | Issues | Planned overlap | Sibling contention | Resolution |
|---|---|---|---|---|
| `core/standards/gate-efficacy-standard.md` | #9119, #9130 | append-pattern (register rows; Version History) | #9480, merged: two register rows inside the gate-coverage table, a flip-status row, two Version History rows | Rebase baseline. This release's register rows append at the table's tail on the re-synced file; its Version History row follows #9480's |
| `core/config/allowlists/script-execution-allowlist.txt` | #9135 | append-pattern (one group) plus the narrated count word | #9480, merged, and #9624, queued: both rewrite the same count-word line | Rebase baseline. Re-derive the count word from the re-synced file; never hand-merge it |
| `core/deploy/allowlists/selftest-coverage-manifest.txt` | #9135 | append-pattern | #9480, merged (one row); #9624, queued (one row) | Rebase baseline. Regenerate with `python3 release/tools/check-selftest-coverage.py --emit-manifest`; `--reconcile` exits 0 |
| `core/hooks/tests/linux-known-failures.txt` | #9116 (conditional), #8838 (three reasons) | different rows | #9672, queued: seventeen added lines, six of them `defect` rows | Rebase baseline. Rows are cited by arm label, never line number; the `defect` count becomes 11 (section 5) |
| `core/ADRs/README.md`, and the ADR number space | #9119, #9130 | append-pattern (README); structural (numbers) | #9672, queued: the ADR-249 entry and file | Rebase baseline. Numbers per section 1 |

## File Change Matrix

The Stage 4 matrix with the Collective Review amendment's § 2 dispositions applied (FCM rule 5: a conditional whose condition resolved at Collective Review is promoted to the unconditional set, or removed with a `NOT DELIVERED` row in § Deviation Log), plus the nine rows of exception 2, with the five conditionals still open after the Collective Review resolved at Stage 9 by what was delivered (DEV-9). The Stage 5 designs' own final rows, which that amendment imports "as posted", are outside this file's sources (§ Provenance).

```
# ── workflows ──
.github/workflows/install-tests.yml  EDIT
# ── install regression and ratchet ──
core/deploy/tests/run-install-regression.sh  EDIT
core/deploy/tests/fixtures/step-timeouts/labeled-steps.yml  EDIT  (#9139; resolved at Stage 9, DEV-9)
core/deploy/tests/test_gate_efficacy_declarations.py  EDIT  (#9129; Collective Review amendment)
# ── hook harness ──
core/hooks/tests/test-runner.sh  EDIT
core/hooks/tests/check-known-failures.py  EDIT  (#9116, #9130; resolved at Stage 9, DEV-9)
core/hooks/tests/linux-known-failures.txt  EDIT  (#8838; Collective Review amendment)
core/hooks/tests/block-egress.test.sh  EDIT
core/hooks/tests/block-destructive.test.sh  EDIT
core/hooks/tests/block-rm-prefer-trash.test.sh  EDIT
core/hooks/tests/block-fs-boundary.test.sh  EDIT
core/hooks/tests/command-position-fp-control.test.sh  EDIT
core/hooks/tests/timing-arm-selection.sh  ADD  (#9130; Collective Review amendment)
core/hooks/tests/timing-arm-selection.test.sh  ADD  (#9130; Collective Review amendment)
# ── protocol and rule text ──
release/references/pipeline/stage-09-plan-review.md  EDIT
release/references/pipeline/stage-12-execute.md  EDIT  (#9119; promoted at Collective Review)
release/references/standards/runtime-suite-selection-map.md  EDIT
core/rules/git-workflow.md  EDIT
core/standards/gate-efficacy-standard.md  EDIT
# ── decision records ──
core/ADRs/ADR-NNN-ci-change-selection-always-reports.md  ADD
core/ADRs/ADR-NNN-merge-time-verification-without-a-merge-queue.md  ADD
core/ADRs/README.md  EDIT  (the two decision records; resolved at Stage 9, DEV-9)
# ── process catalog (#9139 C-217; #9130 trigger cells) ──
core/process-catalog/definitions/controls-register.tsv  EDIT
core/process-catalog/views/controls-ci-job.md  EDIT
core/process-catalog/views/jobs.md  EDIT  (#9135; resolved at Stage 9, DEV-9)
# ── new executable companion (#9135; promoted at Collective Review) ──
core/deploy/tools/check-tested-tree.py  ADD  (#9135)
core/config/allowlists/script-execution-allowlist.txt  EDIT  (#9135)
core/deploy/allowlists/selftest-coverage-manifest.txt  EDIT  (#9135, a new row)
# ── delivered files the matrix lacked (Stage 9 reconstruction, exception 2) ──
core/automations/registry.md  EDIT  (#9130)
core/deploy/tools/resolve-automation-binding.sh  EDIT  (#9130, #9135)
core/hooks/tests/ghsa-xxjm-long-input-matchers.test.sh  EDIT  (#9688)
core/deploy/tools/README.md  EDIT  (#9135, #9688)
core/process-catalog/engineering-harness/flip-gate-to-enforce.md  EDIT  (#9135)
core/process-catalog/engineering-harness/graduate-gate-modes.md  EDIT  (#9135)
core/process-catalog/engineering-harness/review-warn-log-drains.md  EDIT  (#9135)
core/process-catalog/engineering-harness/route-scan-verdicts.md  EDIT  (#9130, #9135)
core/process-catalog/engineering-harness/run-scheduled-audit.md  EDIT  (#9130, #9135)
```

**Collective Review dispositions (amendment § 2):**

- **Promoted (TAKEN):** `release/references/pipeline/stage-12-execute.md` (`STAGE12-READ-AFFECTED`; taken by #9119: Phase B1.2 widened, and a divergence re-read before B1); `core/config/allowlists/script-execution-allowlist.txt` (`NEW-HELPER-SCRIPT`; taken for #9135, not for #9130). The same condition brings in `core/deploy/tools/check-tested-tree.py` (ADD) and `core/deploy/allowlists/selftest-coverage-manifest.txt` (a new row) for #9135.
- **Removed (NOT TAKEN):** `.github/workflows/release-tooling-smoke.yml` (`ORG-PROTECTION-MERGED`: close-out smoke stays out of the skip, and #9135 Change C is dropped); `.github/workflows/skill-package-freshness.yml`, `.github/workflows/close-completeness.yml`, `.github/workflows/version-freeness.yml`, `.github/workflows/deploy-check-ci.yml` and `.github/workflows/release-corpus-completeness.yml` (`CENSUS-INCLUDES`: the #9135 census); `.github/workflows/*nightly*.yml` (`NIGHTLY-OWN-WORKFLOW`: the ADD row drops). Recorded `NOT DELIVERED` in § Deviation Log (DEV-4).
- **Made unconditional:** `core/hooks/tests/linux-known-failures.txt` (#8838: three reason strings; #9116's `REMEDY-PASSES-ROW` stays conditional within the same file).
- **Added:** `core/deploy/tests/test_gate_efficacy_declarations.py` (#9129: the partition-coverage invariant; it leaves the read-only inputs); `core/hooks/tests/timing-arm-selection.sh` and `core/hooks/tests/timing-arm-selection.test.sh` (#9130).
- **Unresolved in the sources:** `DEAD-MACOS-STEP-REMOVED`, `SUMMARY-FORMAT-CHANGES`, `README-THEME-ENTRY` and `CATALOG-VIEW-CHANGES` stay conditional, because none of this file's sources records their resolution. *[Stage 9: resolved by what the branch delivered, DEV-9.]*

Amendment A1's file list adds no path the matrix lacks: `core/hooks/tests/test-runner.sh`, `core/hooks/tests/timing-arm-selection.sh`, `core/hooks/tests/timing-arm-selection.test.sh`, the four timing-bearing suites, `.github/workflows/install-tests.yml` (only if the lane count has to be passed in) and `release/references/standards/runtime-suite-selection-map.md`. Amendment A2 names no file.

Condition tokens: `ORG-PROTECTION-MERGED` (#9480 merges first; otherwise the close-out-smoke part re-syncs or holds). `CENSUS-INCLUDES` (Stage 5 keeps the job in #9135's skip set; see the census below). `DEAD-MACOS-STEP-REMOVED` (the macOS-only suite step leaves with the matrix leg). `SUMMARY-FORMAT-CHANGES` (the runner's per-suite summary line changes shape). `REMEDY-PASSES-ROW` (#9116 AC4's exception). `STAGE12-READ-AFFECTED` (#9119's Phase A.6 question). `CATALOG-VIEW-CHANGES` (regeneration changes the view). `README-THEME-ENTRY` (`core/ADRs/README.md` is a curated thematic document, not an index; an entry is added only if Stage 5 judges a reader needs it, as ADR-241 has). `NIGHTLY-OWN-WORKFLOW` (Stage 5 puts the nightly in its own workflow rather than a `schedule:` trigger in `install-tests.yml`; that file then carries the canonical workflow-level concurrency block the Workflow concurrency job checks, and its jobs enter the process catalog). The two ADR slugs are binding titles: Stage 5 authors under them in `core/ADRs/` (ADR-241, the superseded-run cancellation convention, is the placement precedent for a CI-workflow decision), and a rename or relocation updates these rows in the same commit so delivery reads the real file. `NEW-HELPER-SCRIPT`: if Stage 5 designs a tracked script for #9130's selection or #9135's identity check, the matrix gains its ADD row and this allowlist row in the same commit, and the plan names the job that runs it. #9480 and #9624 both edit that allowlist.

Read-only inputs, not edited: `core/hooks/tests/setup-ci-layout.sh`, `core/hooks/lib/*`, `core/rules/bypass-mode-readiness*`, `core/deploy/tests/test_install_tests_step_timeouts.py`. (`core/deploy/tests/test_gate_efficacy_declarations.py` left this list at Collective Review: #9129 edits it.)

### #9135 macOS census

The card delegated this to Planning. Population: 29 workflow files; 8 contain the token `macos`; 7 have a macOS job (`behavioral-regression.yml` names it only in a comment and runs on `ubuntu-latest`); 0 job-level reusable-workflow `uses:`. Minutes are from the last 3 completed `main` pushes per workflow.

| Workflow · job | `main`-push minutes | Census | Reason |
|---|---|---|---|
| `install-tests.yml` · Install/onboarding/update regression suite (macOS) | 216 / 240 / 222 | IN | The dominant cost |
| `install-tests.yml` · Hook test harness (macOS) | 69 / 74 / 68 | IN | Heavy; the timing-arm nightly must stay outside the skip (F3) |
| `install-tests.yml` · Shell harness (macOS) | 19 / 19 / 20 | IN | Heavy |
| `install-tests.yml` · Cross-platform install/QA (macos-latest) | <1 / <1 / <1 | OUT | Removed by #9139 |
| `release-tooling-smoke.yml` · Close-out automation smoke (macOS) | 9 / 7 / 7 | IN (after #9480) | Card-named |
| `close-completeness.yml` · Pre-merge close-completeness gate | 5 / 6 / 5 | Stage 5 | The card excludes its network leg |
| `version-freeness.yml` · Pre-merge version-freeness gate | 3 / 2 / 3 | Stage 5 | Light |
| `skill-package-freshness.yml` · Pre-merge .skill package content-freshness gate | <1 / <1 / <1 | Stage 5 | Card-named, but sub-minute on `main` |
| `deploy-check-ci.yml` · Pre-merge load-bearing check subset | <1 / <1 / <1 | Stage 5 | Sub-minute |
| `release-corpus-completeness.yml` · Pre-merge release-corpus completeness gate | <1 / <1 / <1 | Stage 5 | Sub-minute |

The Ubuntu exclusions the card names stay outside the skip: `Discovered tool self-tests (Ubuntu)`, `sibling-merge-dark-branch`, the security workflow's push-range scan (#8489), and the close-completeness network leg. Stage 12 Phase B1.2 reads the process-catalog checks on the merge commit, and those run on Ubuntu, so none is in the macOS set. [INFERRED] On a public repository the saving is macOS queue slots and wall-clock time, not billed minutes.

## Agent-Editability Read

**Derivation** — controls read at commit `c0b63c54b` (neither file differs at `cbea4f270`):
- Tier-0 floor: `core/hooks/block-autonomy-ceiling.sh`. The file has 4 `case "$ABS_TARGET"` blocks; 2 have arms that invoke `always_block "BLOCK-AUTONOMY-001"`. The other two (a domain classifier and the `projects/` tier map) invoke it from no arm.
  - Block 1 (anchored): `"${PRIMARY_ROOT}/CLAUDE.md"` · `"${PRIMARY_ROOT}/projects/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/CLAUDE.md"` · `"${PRIMARY_ROOT}/pmo-platform/OPERATIONS.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/OPERATIONS.md"` · `"${PRIMARY_ROOT}/pmo-platform/RELEASE_PROTOCOL.md"` · `"${PRIMARY_ROOT}/pmo-platform/"*"/RELEASE_PROTOCOL.md"` · `"${PRIMARY_ROOT}/.claude/settings.json"` · `"${PRIMARY_ROOT}/.claude/hooks/"*` · `"${PRIMARY_ROOT}/.claude/rules/"*`
  - Block 2 (membership): `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`
- Sanctioned-session gate: `core/hooks/block-skill-direct-edit.sh`. `SKILL_SCOPE_RE` = `(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$`. Arming key = `^skill_discipline_migrated_v10_2:[[:space:]]*true`. Exemption list: undetermined (resolved lazily by `pmo_skill_editor_exemption_list_for`). It cannot change any class, because conjunct 1 matches none of the paths.

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|---|---|---|---|---|---|---|
| #9129 | 4 matrix paths | 0 | 0 | unconstrained | unconstrained | agent (Stage 6) |
| #9139 | `install-tests.yml`, `labeled-steps.yml`, catalog register + views | 0 | 0 | unconstrained | unconstrained | agent; branch protection is operator-only (Stage 12) |
| #9130 | runner, 5 suites, `install-tests.yml`, conditional checker / list | 0 | 0 | unconstrained | unconstrained | agent |
| #9116 | 3 suites, conditional list | 0 | 0 | unconstrained | unconstrained | agent |
| #8838 | 3 or 4 suites | 0 | 0 | unconstrained | unconstrained | agent |
| #9135 | up to 7 workflows, conditional `stage-12-execute.md` | 0 | 0 | unconstrained | unconstrained | agent |
| #9119 | ADR, `core/ADRs/README.md`, `core/rules/git-workflow.md`, `gate-efficacy-standard.md` | 0 | 0 | unconstrained | unconstrained | agent; the deployed `.claude/rules/` mirror is written by `deploy.sh`, not by an agent edit |

Probe: 31 matrix rows × 14 Tier-0 arm patterns (11 anchored, 3 membership) → 0. `SKILL_SCOPE_RE` over the same rows → 0 (sensitivity: 219 tracked paths at `cbea4f270` match it). Sensitivity: tracked files with a Tier-0 basename = 3 (`core/governance/OPERATIONS.md`, `operations/OPERATIONS.md`, `release/governance/RELEASE_PROTOCOL.md`), none in the matrix. Tracked `.claude/*` = 0 (control: `core/hooks/*` = 95).

## Cross-PR Overlap Audit

### Baseline SHA
`cbea4f27046685f283b393c88f7beafe81c00036` · 2026-12-12T03:37Z.

### In-Flight Release Roster
**Measured at:** `cbea4f270` · `2026-12-12T03:37:12Z` · **Population:** n=3 siblings. The population is open PRs with a `release/*` head (2 of 2 open PRs) plus remote `release/*` heads with no PR (1).

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `organization-protection-and-placement` | `#9480` | `0c793ed4f` | `minor` | `v6.05` (plan frontmatter; stale) | `v6.08` | `release-tooling-smoke.yml`, `gate-efficacy-standard.md`, `controls-register.tsv`, `controls-cited.md`, `jobs.md`, `script-execution-allowlist.txt` (conditional row) |
| `epics-compose-by-a-codified-method` | `#9624` | `5fda7a941` | `major` | `v7.00` | `v7.00` | `script-execution-allowlist.txt` (conditional row) |
| `egress-residual-spellings-refused-or-recorded` | `—` | `87d5cd86e` | `UNRESOLVABLE` | — (no plan file on the branch) | `UNRESOLVABLE` | `core/hooks/tests/block-egress.test.sh` |

The next-free values follow the `compute_next_free` rule: anchor `v6.07.1`, minor → `v6.08`, major → `v7.00`. 0 remote tags match `v6.08*` or `v7*` (control: `v6.07*` = 4). This release (`minor`) and #9480 both recompute `v6.08`; whichever merges first takes it.

## Risk Register

**Finding key** (defined in full under Recommendations): F1 #9129 AC3 falsified in-PR · F2 #9130 AC3 phases collapse into one merge · F3 the identical-tree skip must be push-only · F4 a `schedule:` trigger runs every job in the file · F5 the runner forwards only RESIDUAL and FAIL lines, and the checker's summary regex is `$`-anchored · F6 the skip set must exclude the 5 `defect` rows · F7 #9139's Documentation Impact misses C-217 · G arm labels must stay literal FAIL prefixes.

| ID | Risk | Sev | Owner | Mitigation | Rollback |
|---|---|---|---|---|---|
| R1 | #9135 misreads tree identity, so a merge-borne break skips its only test | High | Stage 5 / #9135 | Compare the pushed commit's tree with the exact tree the PR-head run tested. If anything is unreadable, run the job. Keep a discrimination arm (#9135 AC2). | Revert the workflow edits (CHEAP) |
| R2 | The nightly takes the identical-tree skip and the timing arms never run (F3) | High | Stage 5 / #9130 × #9135 | Gate the skip to `push` events only (CIAC-2) | CHEAP |
| R3 | A `schedule:` trigger in `install-tests.yml` runs every job nightly, about 330 macOS minutes (F4) | Med | Stage 5 / #9130 | Gate the other jobs off `schedule`, or give the nightly its own workflow | CHEAP |
| R4 | The Linux checker goes red: a skip line, a summary-format change, or a skipped `defect` arm (F5, F6) | High | #9130 | The runner forwards skip lines. The summary keeps the `$`-anchored shape, or `check-known-failures.py` changes with it. The skip set excludes every `defect` row: 11 on the re-synced base (CIAC-3). | CHEAP |
| R5 | Rewording drops an arm label from its FAIL prefix, so a `timing` row stops matching (G) | Med | #9116, #8838 | Keep the label as the literal prefix after `FAIL: ` (CIAC-4..6) | CHEAP |
| R6 | #9129 AC3 and #9130 AC3 grade NOT MET as written (F1, F2) | Med | Hub (Tier 1 [ADJUST]) | Restate both before Stage 5 closes | n/a |
| R7 | Post-merge-only criteria: #9135 AC1–AC3, #9130 AC1–AC3, #9139 AC2 (branch protection), #9119 AC1. `install-tests.yml` runs `pull_request` only for base `main`; a throwaway PR cut from the release head carries the release's own `core/hooks/**` edits, so it cannot exercise the timing-arm skip before merge; and the first identical-tree firing is this release's own merge | Med | Stage 12/13 | Fixture arms before merge (#9130 selection fed an injected change list; #9135 identity check fed fixture trees); live reads at Stage 12/13, in declared-deferred form in the Verification Plan | CHEAP |
| R8 | The required context `Cross-platform install/QA (macos-latest)` is left in place, so the release PR can never merge | High | Operator, Stage 12 | Remove it at Stage 12 in the Delivery Strategy order (section 6). From W2's first push the release PR shows that context as expected and never reporting, and `Gate posture reconciliation (declared vs live)` reads DIVERGED (UNDECLARED: `Cross-platform install/QA (macos-latest)`). It is advisory and blocks nothing. After the operator's removal, re-run the whole reconciler run to RECONCILED before the merge. Between removal and merge, `main` and other pull requests read UNREGISTERED on that context; the window notice goes only to release PRs still open at this release's Stage 12. | Operator re-adds the context (CHEAP) |
| R9 | 456 re-sync on `block-egress.test.sh` (adjacent hunks; new timed arms change #9130's census) | Med | W3 / W4 | Build those parts after 456 merges, or re-sync; re-take the census | CHEAP |
| R10 | #9480 contention on 6 paths (one a conditional allowlist row), plus its edits to #9130's selection inputs | Med | W5 | Hold those files to W5; regenerate the catalog views; re-read the input list after #9480 lands | CHEAP |
| R11 | The step-timeout ratchet breaks: the floor is 37, and #9139, #9130 and #9135 change step counts | Low | #9139 | Lower the floor only with the dead step removed; the ratchet test is CIAC-11 | CHEAP |
| R12 | #8838's scope is unresolved (G-PL4) | Low | Operator | Render widen or narrow at the D-Gate | n/a |
| R13 | The `git-workflow.md` mirror is not redeployed | Low | Stage 12 | `deploy.sh --deploy`, then Check 9 | CHEAP |
| R14 | Version slot `v6.08` is contended with #9480 | Low | Stage 12 | The atomic claim recomputes; never hand-type a version | n/a |

R4's last mitigation sentence and R8's mitigation are restated by the Collective Review amendment (§ 4); R8's rollback cell is unchanged.

## Rollback Strategy

Revert the single release merge commit. That restores every workflow, runner and suite. If #9139 is reverted, the macOS leg returns as a non-required check; re-adding the required context is the operator's choice (CHEAP). The ADRs are decision records: supersede them, never delete them (MODERATE). The version tag is retained and the rollback recorded, per Tag Retention. Overall tier: **CHEAP**, confidence HIGH.

## Cross-Issue Acceptance Criteria

**Cross-Issue Acceptance Criteria**
- [ ] **CIAC-1 (#9129 × #9130 × #9135 on `Hook harness phase join`):** Every pull request and every push to `main` publishes the `Hook harness phase join` check-run with its AGGREGATE line. Timing arms skipped on a non-hook PR print one line each; an identical-tree push reports its skip and names the PR-head run it relied on. *Method:* declared, verification deferred to #9129 AC-3, #9130 AC-1, #9135 AC-1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-2 (#9130 × #9135 on scheduled runs):** A scheduled run, the timing-arm nightly or the weekly push-shaped run, never takes the identical-tree skip, and the nightly runs every timing arm. The identical-tree skip applies to `push` events only; the two scheduled runs share one `schedule:` block and are told apart by `github.event.schedule`. *Method:* declared, verification deferred to #9130 AC-3, #9135 AC-1, #9135 AC-7. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-3 (#9130 × #9116 × #8838 on `core/hooks/tests/linux-known-failures.txt`):** No `defect` row on the re-synced base is removed or masked, and the skip set never covers one. The expected count is the re-synced base's: 11 with #9672 merged, re-read and recorded at the A.5 re-sync. *Method:* `grep -c -F "|defect|" core/hooks/tests/linux-known-failures.txt` expect 11. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-4 (#9116 × #8838 on `core/hooks/tests/block-egress.test.sh`):** The `AC-E007-NB` arm labels survive the rewording, as the literal prefix the Linux `timing` rows match. *Method:* `grep -c -F "AC-E007-NB" core/hooks/tests/block-egress.test.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-5 (#9116 × #8838 on `core/hooks/tests/command-position-fp-control.test.sh`):** The `AC-CP-L` arm labels survive the rewording. *Method:* `grep -c -F "AC-CP-L" core/hooks/tests/command-position-fp-control.test.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-6 (#9116 × #8838 on `core/hooks/tests/block-rm-prefer-trash.test.sh`):** The dynamically built `AC-CPV-R-` arm labels survive the rewording. *Method:* `grep -c -F "AC-CPV-R-" core/hooks/tests/block-rm-prefer-trash.test.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-7 (#9129 × #9139 on `.github/workflows/install-tests.yml`):** The workflow header no longer names the removed macOS leg. *Method:* `grep -c -F "Cross-platform install/QA (macos-latest)" .github/workflows/install-tests.yml` expect 0. *Graded at Stage 9 QC3.5 on the merged PR.* Control: `grep -c -F "Cross-platform install/QA (ubuntu-latest)" .github/workflows/install-tests.yml` → 1 at `cbea4f270`.
- [ ] **CIAC-8 (#9130 × #9135 × #9139 on `.github/workflows/install-tests.yml`):** Every skip still reports: both gate-efficacy declarations (the macOS required set and the Linux harness) keep `always-reports=yes`; 2 at `cbea4f270`. *Method:* `grep -c -E "^# gate-efficacy: .*always-reports=yes" .github/workflows/install-tests.yml` at least 2. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-9 (#9130 × #9119 on `.github/workflows/install-tests.yml`):** With a `schedule:` trigger added, the canonical concurrency key still keys non-PR runs on their own run id, so a run on `main` is never cancelled. *Method:* `grep -c -F "github.event.pull_request.number || github.run_id" .github/workflows/install-tests.yml` expect 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-10 (#9129 × #9130 on `release/references/standards/runtime-suite-selection-map.md`):** The selection map names the hook-harness context that now carries the hook suites. *Method:* `grep -c -F "Hook harness phase join" release/references/standards/runtime-suite-selection-map.md` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-11 (#9139 × #9130 × #9135 on the step-timeout ratchet):** Every `install-tests.yml` step that invokes a `core/deploy/tests/` shell suite keeps its timeout, and the floor holds. *Method:* declared, verification deferred to `core/deploy/tests/test_install_tests_step_timeouts.py`. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-12 (#9119 × #9135 on the differing-tree push):** With no merge queue and `strict` false, a `main` push whose tree differs from every tree a pull request tested runs every push-triggered required check; the identical-tree skip never fires on it. *Method:* declared, verification deferred to #9119 AC-3, #9135 AC-2. *Graded at Stage 9 QC3.5 on the merged PR.*

CIAC-2 and CIAC-3 are the Collective Review amendment's restatements (§ 5). CIAC-10's method names `Hook harness phase join` (exception 1). Reading note, from the same amendment section: CIAC-1's "reports its skip" is read under the skip-report contract: one `<kind> selection` annotation per check run, with `verdict=run|skip` on both branches, written as the deciding step's last statement.

## Recommendations

### Phase A0 results

- **G-PL5 (Mode R cache-read): HIT.** Source: `#9638 issuecomment-7643219899`, `emitted_at` 2026-12-12T03:15:11Z, part 1/1. Recorded and recomputed operands are equal at 03:18:34Z, at 03:37:12Z, and at 03:53:05Z immediately before posting, each run with the literal § G-PL5 pipelines:
  - `card_set_fingerprint` `10f7e15bf91823736c2bdd9f990591f0421286e2f7c7a1a44e47388d3c2f0ecc`, over 7 non-sub-task members of 8 (limit 500, no truncation).
  - `milestone_updated_at` `2026-12-12T03:15:52Z`.
  - `milestone_description_sha256` `a6ddb94d096612126d20aefd5d5406357519c22cf757959acc8433c577a0ab8f`.
  - `main_head_sha` `cbea4f27046685f283b393c88f7beafe81c00036`.
  - Age at the last recompute: 38 minutes (limit 7 days).
  - Adopted: 60 rows in six-column form, 0 empty D1/D2/D3 cells. Classes: C1 50, C2 10, C3 0, so the § 3.1 PT-2 re-run does not apply.
  - `rows_source: mode-r-cache`, except #8838, which G-PL4 supersedes (re-derived in part 2). After supersession: 60 rows, C1 48 / C2 12 / C3 0.
- **G-PL4 (bundle-entry freshness):** 6 admit-still-valid; 1 re-scope-changed (#8838). Each check ran on pinned `main` with a control:
  - #9129: the floor member header is present; 0 skip variables in the floor (control: other `PMO_` variables are present).
  - #9139: matrix macOS entries = 1; `./qa.sh` in install-regression = 0 (control: 7 in the file).
  - #9130: 0 skip tokens in the runner (control: 16 FAIL tokens).
  - #9135: 0 tree-identity reads in the workflows (control: hits in `core/deploy/tools/*.py`).
  - #9116: the arms still divide wall-clock times.
  - #9119: `strict` false; 25 contexts; only the tag ruleset.
  - #8838: its four lines still carry a size, **and** a failure-line KB scan over all 32 suites reads 6 at `cbea4f270` (its 4, plus `block-fs-boundary.test.sh:2686` and `:2698`, added 2026-11-28, after it was filed 2026-11-08) and 7 on the 456 head (plus `AC-E007-K8-RATIO`). The scan is line-based and the card's four were found by joining continued strings, so read these as "at least 2 more on `main`, at least 1 more after 456".
- **G-PL1 (AC currency):** every AC reference is reconciled through the adopted D2 column at `cbea4f270`. Mismatches route Tier 1 [ADJUST]: C2-1 (#9129 AC2's stale 118–154 min baseline), F1, F2, and #8838's scan.
- **G-PL2 (crisping):** all 7 bodies pass G1-02 / G1-04 / G1-05 on substance; the form findings are C2-11 and C2-14. #9139 G1-04 is weak, because its Documentation Impact misses C-217 (F7).
- **G-PL3 (placement forward-check): SKIP is valid.** `git log c0b63c54b..origin/main --name-status --find-renames` gives 9 M and 1 A, 0 R and 0 D. The non-zero M/A counts are the sensitivity arm.
- **Ticket-architecture reconciliation:** three governing surfaces changed after the 2026-11-22 filings: `install-tests.yml` (11-29), `core/rules/git-workflow.md` (12-04), `gate-efficacy-standard.md` (12-05). The Mode R run-3 D2 reads at `cbea4f270` already reflect them. #8838 (filed 11-08) is the card where filing age hid drift: the fs-boundary lines date from 11-28.
- **Architecture lens (advisory):** no new component; the two ADRs reshape CI selection. No finding.
- **Currency-decision confidence gate:** the outcome is "proceed with adjustments". CONVERGENT: the cache HIT and an independent G-PL4 re-run agree on 6 cards. #8838 is DIVERGENT and routes to the operator. CHEAP × Tier 1.

### Tier-1 [ADJUST] items for the hub (no card or milestone was edited here)

1. **F1 — #9129 AC3.** Restate it to "`Hook test harness (macOS)` reports on every PR and every push to `main`, running the full harness except the reported timing-arm and identical-tree skips". CIAC-1 grades the integrated claim.
2. **F2 — #9130 AC3.** Both cards ship in one merge, so "every push until #9135 lands, then nightly" never exists on `main`. Restate it to the end state: on a `main` push whose tree differs, timing arms run or are reported skipped (Stage 5 defines which); nightly runs them all.
3. **F7 — #9139 Documentation Impact.** Add process-catalog control C-217 ("Install/QA passes on the three OS runners (3 contexts)") and its regenerated views.
4. **Milestone description.** Add the `## Parallelization Map` (draft above) and the `Release-identity mode: versioned · when-to-version: WV-1` line (0 matches for `identity|version|WV-` in the description today).
5. **G-PL4 #8838 re-scope** (operator decision below), then update its body.

### Placement of the 9 open C2 refinements

| C2 | Placement | Note |
|---|---|---|
| C2-1 (#9129 AC2 baseline) | Stage 4 plan note | Grade against ≈214 min (2026-12-11; floor 79.1 + 87.8 min), not 118–154 |
| C2-2 (#9129 "26-suite") | Stage 4 plan note | 32 `*.test.sh` at `cbea4f270` |
| C2-3 (#9119 "24 contexts") | Stage 4 plan note | 25 live |
| C2-4 (#9116 parent) | Stage 4 plan note | The native parent is #9121 |
| C2-6 (#9130 trigger set) | Stage 5 design input | Widen to `setup-ci-layout.sh`'s inputs. Re-read after #9480 and 456, which edit `core/hooks/lib/*` and `core/rules/bypass-mode-readiness*` |
| C2-10 (#9116 budget arms) | Stage 5 design input | Stage 5 decides `LIN_LIMIT` / `E007_T_LIMIT` / `E007_V_LIMIT` / `FSBX_LIMIT` / `FSBC_LIMIT` / `TRSC_LIMIT` |
| C2-11 (AC form) | Stage 4 plan note | The Verification Plan binds each criterion by ordinal; the form is restated at Stage 5 |
| C2-14 (#9116 headings) | Stage 4 plan note | G1-09 reads it as ambiguous; flagged for operator review, does not block |
| C2-15 (#9119 residuals) | Stage 5 design input | The three missing residual cases go into the register row |

### Stage 5 design inputs from this plan

- **F3:** gate #9135's skip to `push`, never `schedule` (CIAC-2).
- **F4:** keep the other jobs out of the nightly.
- **F5:** the runner forwards skip lines. If the summary line changes, `check-known-failures.py`'s `$`-anchored `SUMMARY` changes with it.
- **F6:** the skip set excludes AC-E007-V7c0, CEIL-AT-CAP-chars-far ×2, and Tests 4 and 26.
- **G:** labels stay literal FAIL prefixes; `AC-CPV-R-*` is built dynamically, so a literal search finds the stem only.
- **#9139 floor:** lower it only with the dead macOS-only step removed.
- **#9135:** its wrapper must not hide suite invocations from the ratchet's predicate.
- **#9130:** the selection must take an injectable change list, so AC-1 and AC-2 can be graded before the merge (R7).
- **#9119:** settle whether Stage 12 Phase A.6 changes.
- **ADR placement:** `core/ADRs/` (ADR-241 precedent).

### Merge / split

None. The design-once groupings in the milestone stand (the timed-arm contract #9116 / #9130 / #8838; the merge-time pair #9135 / #9119), and the dependency and contention evidence above supports them. No recommendation is made on size.

## Release Class

Class: cross-cutting
Rationale (max 2 sentences): Trigger (c) fires on 3 bundle-declared design edges (#9119→#9135, #9135→#9130, #9116→#9130); novel triggers (b) a D-class decision (#9119) and (c) two Stage-5 ADRs also fire, and cross-cutting outranks novel. Triggers (a) (1–2 stage files) and (b) (0 of the six governance surfaces) do not fire.
Differentiation posture:
  - Engagement density: Tight
  - Stage 9 review depth: Deep
  - Stage 5 activation bias: ALL
  - Stage 13 outcome-window: 30-day

## Verification Plan

### Per-Issue Verification

**AC baseline:** #9129 6 · #9139 4 · #9130 6 · #9116 5 · #8838 1 · #9135 4 · #9119 6 = **32 criteria**, read from each card's acceptance-criteria list at `cbea4f270` (the bodies' `updatedAt` values are recorded in part 2).

`ac_baseline: { #9129: 6, #9139: 4, #9130: 6, #9116: 5, #8838: 1, #9135: 4, #9119: 6, read_at: cbea4f27046685f283b393c88f7beafe81c00036 }`

**Collective Review amendment (§ 7), applied and carried.** The #9119 AC-2 row reads "Accepted at Stage 13 Phase A13" rather than "Accepted after Stage 9": the merge-time record ratifies there. Every original criterion keeps its ordinal, so the ordinal citations hold. New criteria are appended after the originals: #9116 AC-6 and AC-7; #9129 AC-7 and AC-8; #9130 AC-7 to AC-9; #9119 AC-7 and AC-8; #9135 AC-5 to AC-8. #9116 AC-5 and #8838 S-1 are replaced in place. That amendment binds the appended criteria by ordinal at Stage 6; no source of this file carries those rows, so none is written here, and the baseline above is the Stage 4 read. Amendment A1's acceptance for #9688 likewise carries no row in the sources. The Tier-A activated design-artifact entry the same amendment section adds is carried in § Plan Amendments (item 7); the Stage 4 plan carried no Tier-A list.

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #9129 | AC-1 | declared, verification deferred to the install-regression job log on the release PR | the floor's member header is absent from both gating passes · control: AC-4's run shows it |
| #9129 | AC-2 | declared, verification deferred to the install-regression job duration on the release PR | lower than ≈214 min by about the two passes (C2-1) |
| #9129 | AC-3 | declared, verification deferred to the `Hook harness phase join` log (criterion as restated per F1) | an AGGREGATE line on every PR and `main` push |
| #9129 | AC-4 | declared, verification deferred to a sandbox run of `core/deploy/tests/run-install-regression.sh` with the switch unset | the floor is present |
| #9129 | AC-5 | `grep -c -F "Hook test harness (macOS)" release/references/pipeline/stage-09-plan-review.md` at least 1 [READER-GRADED — row 5 of the selection map names both contexts] | ≥1 (0 at `cbea4f270`) |
| #9129 | AC-6 | declared, verification deferred to `core/deploy/tests/test_gate_efficacy_declarations.py` | passes; zero zero-executor hook suites |
| #9139 | AC-1 | declared, verification deferred to the install-regression job log | the `./qa.sh` step runs |
| #9139 | AC-2 | `grep -c -E "os: \[.*macos-latest" .github/workflows/install-tests.yml` expect 0 [READER-GRADED — branch protection read at Stage 12 lists no macOS leg] | 0 · control: `grep -c -E "os: \[.*ubuntu-latest" .github/workflows/install-tests.yml` → 1 |
| #9139 | AC-3 | declared, verification deferred to the release PR's check-runs | the ubuntu and windows legs report and stay required |
| #9139 | AC-4 | declared, verification deferred to `core/deploy/tests/test_install_tests_step_timeouts.py` | passes |
| #9130 | AC-1 | declared, verification deferred to a fixture run of the selection with an injected change list touching only `core/deploy/tests/` (pre-merge), then a throwaway PR cut from `main` after the merge (Stage 13) | every timing arm is skipped, one line each; green |
| #9130 | AC-2 | declared, verification deferred to the same fixture with an injected `core/hooks/lib/` change (pre-merge), then a throwaway PR from `main` (Stage 13) | 0 skipped arms · control: AC-1's run shows ≥1 skipped |
| #9130 | AC-3 | declared, verification deferred to a Stage-12/13 read of the first `main` push and the first nightly (criterion as restated per F2) | timing arms run nightly |
| #9130 | AC-4 | declared, verification deferred to the `Hook test harness (Linux)` checker output | no unmatched `defect` row |
| #9130 | AC-5 | declared, verification deferred to a forced-fail fixture run of `HDATA-COST` | its FAIL line prints the measured ratio beside the bound |
| #9130 | AC-6 | declared, verification deferred to the implementing PR body | per-arm block-egress timing, before and after |
| #9116 | AC-1 | declared, verification deferred to the Stage-5-set run series on macOS, including loaded runs | every named arm passes every run |
| #9116 | AC-2 | declared, verification deferred to the standing sensitivity arm or a recorded mutation | red on a slowed copy |
| #9116 | AC-3 | declared, verification deferred to a forced-fail fixture run | the FAIL line shows the measured values |
| #9116 | AC-4 | declared, verification deferred to `core/hooks/tests/linux-known-failures.txt` (its 5 `defect` rows and 16 `timing` rows at `cbea4f270`) | no row changed except one a remedy here makes pass; the 5 `defect` rows remain |
| #9116 | AC-5 | [DEFERRED — an [ASSUMPTION – CONFIRM] mechanism statement that the Stage 5 design closes; not gradable as written (C2-11)] | — |
| #8838 | AC-1 | declared, verification deferred to the line-joined print-string scan the card names, over `core/hooks/tests/*.test.sh`, at the scope the operator renders | 0 · baseline: the line-based scan reads 6 at `cbea4f270` · control: a planted line reads non-zero |
| #9135 | AC-1 | declared, verification deferred to a Stage-12/13 read of the merge's runs | listed jobs skip and name the PR-head run |
| #9135 | AC-2 | declared, verification deferred to the differing-tree fixture arm (Stage 5) | 0 skips |
| #9135 | AC-3 | declared, verification deferred to the first `main` push's runs of the excluded workflows | all run |
| #9135 | AC-4 | declared, verification deferred to the #9135 body at Stage 5 close | records the #9119 decision |
| #9119 | AC-1 | declared, verification deferred to the branch-protection read at Stage 12 | `strict` false; no merge-queue rule |
| #9119 | AC-2 | declared, verification deferred to ADR-B (`core/ADRs/`) | decision, basis, post-merge path and revisit trigger; Accepted at Stage 13 Phase A13 |
| #9119 | AC-3 | declared, verification deferred to #9135 AC-2's fixture arm | runs every push-triggered required check |
| #9119 | AC-4 | declared, verification deferred to the register row in `core/standards/gate-efficacy-standard.md` | coverage by check class; both residuals named |
| #9119 | AC-5 | declared, verification deferred to `core/rules/git-workflow.md` and `core/standards/gate-efficacy-standard.md` (the wording is set at Stage 5) | both carry the rule |
| #9119 | AC-6 | declared, verification deferred to the Workflow concurrency job in `repo-integrity.yml` | passes |

### Release-Level Verification

No source of this file carries a release-level row. The Cross-Issue Acceptance Criteria above and the Stage 9 integration rows of the Collective Review amendment (§ Plan Amendments, item 10) are the release-level reads.

## Quota Budget

**Verdict:** PASS (Checkpoint A, advisory)
**Parallel-eligible spokes per parallel stage (from A2 Stage Applicability Matrix):** Stage 5: 7 · Stage 7: 7 · Stage 8: 7
**Per-spoke cost estimate:** a size-bucket ordinal band (heuristic, § 5): 1 XS, 2 S, 4 M. Planning estimate ≈5% of the window per spoke [ASSUMPTION – CONFIRM].
**Assumed/stated remaining usage-window envelope:** UNSTATED — conservative default [ASSUMPTION – CONFIRM]
**Estimated cumulative draw % (worst parallel batch):** about 35% (7 × ≈5%)
**Routing:** PASS: proceed. Under the UNSTATED basis, Checkpoint B caps wave width at 2, so 7 spokes run as 4 sub-waves, each re-gated.
**Note:** Checkpoint B re-validates at every `Agent`-tool launch, wave or singleton, on both the usage-window axis and the host-API axis.

## Operator Decisions (D-Gate Block)

### D-ReleaseClass
Options: (A) `cross-cutting` — keep the declaration; Tight / Deep / ALL / 30-day. (B) `novel` — Standard engagement density; otherwise identical. **Recommend A.** It keeps the class the G3-15 weight was computed on, and trigger (c) fires on the declared design edges. The corpus defines "compositional edge" nowhere beyond the trigger itself, which is an observation for the taxonomy's owner. Reversibility CHEAP, confidence MEDIUM.

### D-Concurrency Posture
Options: P0 fully serial · P1 serialized commit lane · P2 per-sub-task branches · P3 parallel-push rebase-retry. **Recommend P0.** `install-tests.yml` is shared by 4 cards and three suites by 3; there are two cross-release re-sync points; topology is SINGLE. Reversibility CHEAP, confidence HIGH.

### D-C Branch Topology
Options: SINGLE (one branch, one PR) · OPTION-A (per-issue PRs). **Recommend SINGLE**: one milestone, one merge, and every CIAC is graded on the integrated PR. CHEAP, HIGH.

### D-Version (recorded determination)
`versioned` (WV-1), bump-class `minor`. The guide's rows are protocol-text modification and tool/harness behavior; there is no new skill and no new governance file. Provisional display `v6.08`. The release-version placeholder stays in the Header Version cell; the atomic claim binds the number. *(Collective Review amendment § 1: `v6.08` is now tagged, so the provisional display is stale.)*

### #8838 scope (G-PL4 re-scope-changed)
Options: (A) **widen** — add `block-fs-boundary.test.sh:2686` / `:2698`, which #9130 already edits, and the 456 `AC-E007-K8-RATIO` line after re-sync; the AC scan stays at 0. (B) **narrow** — restate the AC to the four named calls; file the rest as a sweep item. **Recommend A.** The AC's whole-population scan is the card's control, the extra lines are the same class in files this release already edits, and the size stays XS. CHEAP, HIGH.

The Stage 4 plan gate's decision record, which records the operator's renderings of the decisions above, is not a source of this file. The Collective Review scope lock below records that scope locked and Engineering is authorized for all seven cards.

### Collective Review: scope lock (Stage 5 → 6)

**Decision:** Approve, with adjustments. Scope locks; Engineering is authorized for all seven cards. Rendered by the operator on 2026-12-12 (Saturday).

Inputs: seven Stage 5 designs and seven adversarial design reviews, posted on the Stage 5 sub-tasks of this milestone. The consolidated decision register and edit ledger are kept in the hub's staging.

| Question | Decisions | Outcome |
|---|---|---|
| Q1 No real trade-off | G1-5, G1-7, G4-2, G4-3, G4-6, plus G4-1's wording-only amendments | Approved as recommended. ADR-A clauses (d) and (j) are split by reliance. #9119's residual list is reworded (R-n → MF-n). CIAC-3 and INT-6 / INT-7 are restated relative to the re-synced base. #9135 owns the install-regression +5 minutes. Neither new ADR gets an issue-reference marker. |
| Q2 Skip-report contract | G1-1, G1-2, G1-3 | Adopt the recommended contract: one `<kind> selection` report per check run, written last, and readers also require the step's success. #9119 gains a content clause that reads the reports. Adds the INT-HF, X-1, late-crash and census-coverage tests. |
| Q3 Identical-tree reach and hidden red | G1-4, G1-6, G2-3, G2-6 | The operator rejected accepting a hidden-red residual: validation must stay at or above its current level. The decision was then delegated to the hub, which chose: a skip happens only when main's latest full timing run passed, and otherwise everything runs (base-green proof in #9130), plus a weekly full push-shaped run as a backstop. Close-out smoke stays out of the skip. The purity probe runs at Stage 6. |
| Q4 Widen the timing-test cards | G2-1, G2-2, G2-5 | Widen as recommended. #9116 converts CEIL-CTL and FSB-P2, with a control multiplier. #8838 takes the known-failure reason column and outside-vocabulary scan controls. The runner forwards `MEASURED:` and `RESIDUAL:` lines. |
| Q5 Retiring the macOS required check | G2-4, G3-1 to G3-4 | Recommended sequence. Exactly one expected-missing required row, from W2, and any other miss is a Blocker. The filtered reconciler must read RECONCILED on every head. Stage 12 order: A.5 settles, then the context is removed, then the whole reconciler run is re-run, then A.6, then a plain merge. An abort re-adds the context. Stage 12's divergence re-read and its post-merge check are widened. The context removal itself remains the operator's Stage 12 stop. |

**Hub-applicable (no operator action):** G2-7, G2-8, G2-9 (one follow-up recorded for Stage 13 Phase A10.5; nothing filed before Stage 9), G3-5, G3-6, G4-4, G4-5.

**Composition lock:** no issue is added. The widenings refine existing cards' acceptance criteria.

**Merge queue (coordinator):** the two release PRs for milestones 454 and 456 merge before this release. Designs and CIAC-3 target the re-synced base.

## Required-context changes

Only `Cross-platform install/QA (macos-latest)` (#9139), removed by the operator at Stage 12 before the merge. Enumerated over all 25 required contexts (`strict` false): #9130 and #9135 keep every job name and skip in-job, so their contexts still report; no other card adds, renames or removes a job.

Amendment A2 changes this at Stage 12: the operator also adds `Hook timing arms (macOS)` and `Hook harness phase join` as required contexts and keeps enforce_admins on. *[Stage 9 correction, DEV-10: the operator turns `enforce_admins` on, since it is off on `main`.]*

## Pattern-cache scan

Confirmed release-ops patterns applied, cited by name: composition is judgment, not bin-packing; dependency versus release gate; coordination is not relocation; one milestone, one PR; never merge red CI; no hedge-defer at planning; assertions over prose in releases; structured probe, not substring; surface cross-release holds. Open candidates: none live.

## Evidence (Stage 4)

Control firings: none. No hook, guard or permission control blocked, warned or denied any tool call in this spoke.

**Probe records** (PV-0..PV-7, cited by ID):
- Native dependencies: 7 cards × 2 directions → 0; sensitivity #9289 → 3. PV-1, PV-2.
- G-PL3: diff-names → 9 M / 1 A / 0 R / 0 D; the M/A counts are the sensitivity arm. PV-2.
- Agent-editability: 31 rows × 14 arms → 0; sensitivity: the same arms over all tracked paths at `cbea4f270` → 3 Tier-0 basenames; skill gate 0 versus 219; `.claude/*` 0 versus `core/hooks/*` 95. PV-2, PV-4.
- Sibling ∩: #9480 6/111, #9624 1/24, 456 1/6; self-intersection 31/31. PV-1, PV-3.
- macOS census: 29 files; 8 token hits; 7 with a macOS job (one comment-only hit read and excluded); 0 job-level `uses:`. PV-5, PV-7.
- Context name: the literal `Cross-platform install/QA (macos-latest)` is in `install-tests.yml:3` only (outside `release/releases/`; control: the ubuntu literal → 1). The register cites it as C-217 "three OS runners". PV-2.
- #8838 scan: 32 suites → 6 at `cbea4f270`, 7 on the 456 head; sensitivity: the card's 4 are present. A line-based probe under-counts joined strings. PV-6.
- CIAC lint: `release/tools/verify-release-plan.sh --ciac-lint` on this plan → `CIAC-LINT-SUMMARY declared=12 parsed=12 clean=8 declared-deferral=4 flagged=0`, exit 0. Control: the same plan with a planted `| wc -l` in CIAC-5 → `FLAG shell-operator:|`, flagged=1, exit 3. PV-2.

**Canonical-checklist attestation** (`stage-04-planning.md`): each step ran, or is N/A with its reason.
- **A0:** G-PL5 cache-read ✓ · ticket-architecture reconciliation ✓ · architecture lens ✓ (advisory, no finding) · A0.5 G-PL1 ✓ · A0.6 G-PL2 ✓ · A0.7 G-PL3 ✓ (SKIP with a sensitivity arm) · A0.8 G-PL4 ✓ · Parallelization-Map currency check ✓ (absent → ADJUST), with the Tier-S re-derivation ✓ (0 R/D) · currency-decision confidence gate ✓.
- **A1–A6:** A1 milestone validation ✓ (7 members; Composition Lock present) · A1.5 domain practice ✓ (Form X) · A2 sequencing ✓ · A3 change specification ✓ (the File Change Matrix) · A3.5 agent-editability ✓ · A4 contention, with the Cross-PR Overlap Audit ✓, the structural-blast-radius sub-audit ✓ (no mover in any sibling) and the roster ✓ · A5 assembly ✓ · A6 quota ✓.
- **D-gates:** D-Concurrency ✓.
- **N/A:** Phase B is the operator's. Commit-0 is Stage 6's.

## Plan Amendments

Carried as posted on #9638, apart from the form changes DEV-8 lists. The Collective Review amendment's sections 2–7 are also applied in place in the sections above; where the two read differently, the text below is the source. The one exception is a marked Stage 9 correction (DEV-10): where it corrects an in-place step, the correction governs, and the copy below keeps its as-posted wording only as the record of what was posted.

### Collective Review plan amendment (2026-12-12)

**Date:** 2026-12-12 (Saturday, UTC). **Authority:** the scope-lock decision recorded above ("Collective Review: scope lock (Stage 5 → 6)"), rendered by the operator, with Q3 delegated to the hub. This comment amends the Stage 4 plan (Part 1/2 above) section by section; where the two differ, this text governs. Card-level changes are in the seven card bodies, edited in place on the same date, each with dated "Refined at Collective Review" Notes lines. Nothing here files an issue: the two decision-record issues and the follow-up records are the hub's to file at their stages.

#### 1. Merge hold, cross-milestone edges, version and ADR numbers

- **Merge queue.** The release PRs of `epics-compose-by-a-codified-method` (#9624) and `egress-residual-spellings-refused-or-recorded` (#9672) merge before this release, #9624 first. The designs, CIAC-3 and the integration counts target the base after both have merged (below, "the re-synced base").
- **#9480 has merged (2026-12-12).** The Merge Hold sentence "The `release-tooling-smoke.yml` edit stays off the release branch until #9480 lands" is withdrawn: close-out smoke stays out of #9135's skip, because its result reads `origin/main` and the tag set and so is not a function of the tree. This release does not edit that workflow (#9135 Change C drops). W5's remaining #9480 entry condition is met by a main-sync.
- **Version.** `v6.08` is now tagged, so the provisional display `v6.08` is stale. The Stage 12 atomic claim computes the slot at the merge SHA; nothing is pre-reserved.
- **ADR numbers.** Each record's number is stamped at the Stage 6 commit that authors it, from `python3 release/tools/renumber-adr.py --detect`, and the two records take two distinct numbers. #9672 adds ADR-249, so on the re-synced base the expected pair is 250 and 251. Stage 12 A.5.7 re-checks freeness.

#### 2. File Change Matrix

The designs' final FCM rows, posted on their Stage 5 sub-tasks, apply as posted, except where this section or a card body says otherwise.

```
.github/workflows/release-tooling-smoke.yml  EDIT  CONDITIONAL:ORG-PROTECTION-MERGED      -> NOT TAKEN (close-out smoke OUT of the skip; #9135 Change C dropped)
.github/workflows/skill-package-freshness.yml  EDIT  CONDITIONAL:CENSUS-INCLUDES          -> NOT TAKEN (#9135 census)
.github/workflows/close-completeness.yml  EDIT  CONDITIONAL:CENSUS-INCLUDES               -> NOT TAKEN
.github/workflows/version-freeness.yml  EDIT  CONDITIONAL:CENSUS-INCLUDES                 -> NOT TAKEN
.github/workflows/deploy-check-ci.yml  EDIT  CONDITIONAL:CENSUS-INCLUDES                  -> NOT TAKEN
.github/workflows/release-corpus-completeness.yml  EDIT  CONDITIONAL:CENSUS-INCLUDES      -> NOT TAKEN
release/references/pipeline/stage-12-execute.md  EDIT  CONDITIONAL:STAGE12-READ-AFFECTED  -> TAKEN by #9119 (Phase B1.2 widened; a divergence re-read before B1)
core/deploy/tools/check-tested-tree.py  ADD  CONDITIONAL:NEW-HELPER-SCRIPT                -> TAKEN (#9135)
core/config/allowlists/script-execution-allowlist.txt  EDIT  CONDITIONAL:NEW-HELPER-SCRIPT -> TAKEN (#9135; not taken for #9130)
core/deploy/allowlists/selftest-coverage-manifest.txt  EDIT  CONDITIONAL:NEW-HELPER-SCRIPT -> TAKEN (#9135, a new row)
core/deploy/tests/test_gate_efficacy_declarations.py  EDIT                                (#9129: the partition-coverage invariant; leaves the read-only inputs)
core/hooks/tests/timing-arm-selection.sh  ADD                                             (#9130)
core/hooks/tests/timing-arm-selection.test.sh  ADD                                        (#9130)
core/hooks/tests/linux-known-failures.txt  EDIT                                           (#8838: three reason strings; #9116's REMEDY-PASSES-ROW stays conditional)
.github/workflows/*nightly*.yml  ADD  CONDITIONAL:NIGHTLY-OWN-WORKFLOW                     -> NOT TAKEN (row drops)
```

#### 3. Contention Map

- Drop the `.github/workflows/release-tooling-smoke.yml` row: this release no longer edits it.
- The `core/standards/gate-efficacy-standard.md` row's Issues cell reads "#9119 (the merge-freshness row and its named-gap row), #9130 (the nightly's register row)".
- Add the rows below. Each overlap is a **rebase baseline**: it is already on `main` or lands before this merge, so the release re-syncs onto it rather than racing it.

| File | Issues | Planned overlap | Sibling contention | Resolution |
|---|---|---|---|---|
| `core/standards/gate-efficacy-standard.md` | #9119, #9130 | append-pattern (register rows; Version History) | #9480, merged: two register rows inside the gate-coverage table, a flip-status row, two Version History rows | Rebase baseline. This release's register rows append at the table's tail on the re-synced file; its Version History row follows #9480's |
| `core/config/allowlists/script-execution-allowlist.txt` | #9135 | append-pattern (one group) plus the narrated count word | #9480, merged, and #9624, queued: both rewrite the same count-word line | Rebase baseline. Re-derive the count word from the re-synced file; never hand-merge it |
| `core/deploy/allowlists/selftest-coverage-manifest.txt` | #9135 | append-pattern | #9480, merged (one row); #9624, queued (one row) | Rebase baseline. Regenerate with `python3 release/tools/check-selftest-coverage.py --emit-manifest`; `--reconcile` exits 0 |
| `core/hooks/tests/linux-known-failures.txt` | #9116 (conditional), #8838 (three reasons) | different rows | #9672, queued: seventeen added lines, six of them `defect` rows | Rebase baseline. Rows are cited by arm label, never line number; the `defect` count becomes 11 (section 5) |
| `core/ADRs/README.md`, and the ADR number space | #9119, #9130 | append-pattern (README); structural (numbers) | #9672, queued: the ADR-249 entry and file | Rebase baseline. Numbers per section 1 |

#### 4. Risk Register

- **R4**, mitigation, last sentence → "The skip set excludes every `defect` row: 11 on the re-synced base (CIAC-3)."
- **R8**, mitigation → "Remove it at Stage 12 in the Delivery Strategy order (section 6). From W2's first push the release PR shows that context as expected and never reporting, and `Gate posture reconciliation (declared vs live)` reads DIVERGED (UNDECLARED: `Cross-platform install/QA (macos-latest)`). It is advisory and blocks nothing. After the operator's removal, re-run the whole reconciler run to RECONCILED before the merge. Between removal and merge, `main` and other pull requests read UNREGISTERED on that context; the window notice goes only to release PRs still open at this release's Stage 12." The rollback cell is unchanged.

#### 5. Cross-Issue Acceptance Criteria

- **CIAC-2**, restated → "**CIAC-2 (#9130 × #9135 on scheduled runs):** A scheduled run, the timing-arm nightly or the weekly push-shaped run, never takes the identical-tree skip, and the nightly runs every timing arm. The identical-tree skip applies to `push` events only; the two scheduled runs share one `schedule:` block and are told apart by `github.event.schedule`. *Method:* declared, verification deferred to #9130 AC-3, #9135 AC-1, #9135 AC-7. *Graded at Stage 9 QC3.5 on the merged PR.*"
- **CIAC-3**, restated → "**CIAC-3 (#9130 × #9116 × #8838 on `core/hooks/tests/linux-known-failures.txt`):** No `defect` row on the re-synced base is removed or masked, and the skip set never covers one. The expected count is the re-synced base's: 11 with #9672 merged, re-read and recorded at the A.5 re-sync. *Method:* `grep -c -F "|defect|" core/hooks/tests/linux-known-failures.txt` expect 11. *Graded at Stage 9 QC3.5 on the merged PR.*"
- CIAC-1's "reports its skip" is read under the skip-report contract: one `<kind> selection` annotation per check run, with `verdict=run|skip` on both branches, written as the deciding step's last statement.

#### 6. Delivery Strategy (Stage 12 order; replaces the plan's order)

1. The coordinator releases the merge hold.
2. A.5 settles: the final head, re-synced onto `main` with #9624 and #9672 merged; every required row green except the one expected-missing context; the filtered reconciler (section 8) reads RECONCILED on that head; and the `AC-E007-K8-RATIO` precondition is read (re-verifying its bounds in the CPU unit, now that this release carries milestone 456's arm).
3. The operator removes the required context `Cross-platform install/QA (macos-latest)`. This is the operator's Stage 12 stop.
4. Re-run the whole `Gate posture reconciliation (declared vs live)` run with `gh run rerun <run-id>`, never `--failed`, because the verdict job only republishes the measurement. Confirm the attempt advanced and the summary reads `live-read status: fetched (24 context(s))`, then require RECONCILED.
5. The A.6 read.
6. Just before B1, re-read A.5.1's divergence, reports only; if it is not zero, list the commits that landed since A.5.
7. B1: a plain merge, never an admin override.
8. B1.2, after the merge: read every push-triggered required check on `$MERGE_SHA`, reports only, including the content clause #9119 states.
9. B3: the atomic version claim.
10. B4: the deploy; `deploy.sh --deploy` re-lays the `core/rules/git-workflow.md` mirror (Check 9).
11. Live reads of the first identical-tree and differing-tree pushes to `main` (this release's own merge is one of them), the first nightly and the first weekly run: the post-merge-only criteria.

**Abort arm:** any push after step 3, or any A.5 or A.6 halt, re-adds the context before anything else. Re-adding it is CHEAP; the version claim in step 9 is IRREVERSIBLE.

#### 7. Verification Plan and Tier-A artifacts

- **#9119 AC-2 row**: "Accepted after Stage 9" → "Accepted at Stage 13 Phase A13". The merge-time record ratifies there.
- **Criterion ordinals.** Every original criterion keeps its ordinal, so the plan's ordinal citations still hold. New criteria are appended after the originals: #9116 AC-6 and AC-7; #9129 AC-7 and AC-8; #9130 AC-7 to AC-9; #9119 AC-7 and AC-8; #9135 AC-5 to AC-8. #9116 AC-5 and #8838 S-1 are replaced in place. The Verification Plan binds the appended criteria by ordinal at Stage 6.
- **Tier-A activated design artifacts**, add one entry: `core/ADRs/ADR-NNN-merge-time-verification-without-a-merge-queue.md` § Decision item (4), the check-class table · flow class: concept model (structured table) · trigger: a new concept named in a governance file (merge-time verification and its three check classes, named in `core/rules/git-workflow.md`) · tier: A NEW · G-CL6 grades it at Stage 13 over the release range. The record carries no flow diagram; Decision items (2) and (3) state the merge path in prose.

#### 8. Stage 7 / 8 disposition and the hub's CI watch (from W2)

- **P2 expected shortfall (Stages 7 and 8 cite this):** "P2 expected shortfall: exactly one required row, `Cross-platform install/QA (macos-latest)`, absent by design from W2 until the Stage 12 removal. P2 grades 24 of 25 with that row named as satisfied. Any other missing row, or a different count, is a Blocker as written."
- **CI watch, from W2's first push:** exactly one required context never reports (`Cross-platform install/QA (macos-latest)`), and exactly one advisory check is red (`Gate posture reconciliation (declared vs live)`, DIVERGED with that one UNDECLARED context). Anything else is a finding.
- **Filtered reconciler on every release head** (each Stage 6 push, Stage 7, and Stage 8 Phase A): `python3 core/deploy/tools/reconcile-gate-posture.py --live-branch-json <a fresh live read with the macOS context removed> --live-rules-json <a fresh rules read>` reads RECONCILED, so a second divergence cannot hide behind the expected one.

#### 9. N-way values (Stage 6)

- install-regression job `timeout-minutes`: **220**. #9129 takes the two gating steps from 135 to 95, which moves the job bound from 290 to 210; #9139's `./qa.sh` step adds 5; #9135's identity step adds the last 5 (Change B).
- #9135's install-regression gated step count: **6**.
- Step-timeout ratchet: **37 of 37** on the base, **36 of 36** after W2. #9130's and #9135's Stage 6 outputs expect 36 of 36.
- At each wave that touches install-regression, check that its `timeout-minutes` equals the sizing rule over the current step list, and check `shell-tests` and `hook-tests` for the same raise.

#### 10. Stage 9 integration rows

Spoke-drafted rows, applied as posted on the Stage 5 sub-tasks: #9130 INT-1 to INT-6; #9135 INT-1 to INT-6; #8838 INT-1 to INT-7. Collective Review amends them:

- #9130 INT-6 and #8838 INT-7: the `defect` count is 11 on the re-synced base, not 5.
- #9130 INT-1 and INT-2, and #9135 INT-2: the annotation titles are `identical-tree selection`, `timing-arm selection` and `hook-floor selection`, each with `verdict=run|skip` on both branches, written last; consumers gate on `steps.<id>.outcome == 'success'` as well as the output.
- #9135 INT-2: the residual it adds to #9119's list is **MF-9** (its R-8, environment drift under an identical tree). Its review's R-10 is **MF-8**.
- #8838 INT-6: `MEASURED:` and `RESIDUAL:` lines are forwarded (#9116), so the scan population includes them.

Reviewer-added rows:

- **INT-HF (#9129 × ADR-A):** one `hook-floor selection` notice per check run, `verdict=run|skip`, with the kinds table saying "one per check run", and #9129's P5 restatement replaced by a pointer to clause (c). Method: the HF-ANNOT arm, which exercises both annotation branches with `GITHUB_ACTIONS` set, plus a read of the release PR's install-regression annotations.
- **INT-7 (#9135 × #9119):** #9119's register row carries the content clause: on a differing-tree merge, no required check run carries a `<kind> selection` annotation with `verdict=skip`, except `hook-floor selection` whose covering job in the same run carries `timing-arm selection verdict=run`. #9135's aggregation trace names #9119's register row and Stage 12 B1.2 as push-time consumers, and the skip line, the AGGREGATE line and `relied-on` carry the job's attempt-specific `html_url`.
- **X-1 (#9119 × #9130):** on a differing-tree push the timing arms run (`reason=not-a-pull-request`), and #9119's record item (2) says so.
- **Census coverage (#9129):** `test_gate_efficacy_declarations.py`'s partition-coverage invariant binds each gating step's relied-on job name to a job that executes every hook suite and is declared `posture=required`, with a sensitivity arm (the named job's layout call mutated) and a specificity arm (the Linux job mutated).
- **Identity arms (#9135):** `TT-LATECRASH`, `TT-EARLYPASS`, `TT-INPROGRESS` and `TT-OLDERPASS`, plus a static `--job` wiring arm.

#### 11. Stage 6 checks

- `./qa.sh` step (#9139): read its durations over the plan's 30-day window and record the maximum and the run count beside its 5-minute budget, with "re-derive past a third of the budget" as the trigger.
- The W5 catalog commit's expected view diff is the union of #9139's C-217 delta and #9130's C-215 delta, each verified by a build before and after on the re-synced base.
- Purity probe (#9135): run each skip-set job's suite entry points on one tree under a pull-request-shaped and a push-shaped checkout, and diff every result line. Sensitivity arm: a suite known to read `origin/main` (for example `check-release-body-drift.sh --self-test`) shows at least one difference.
- #8838: re-count the 8 class units on #9672's merged head; run the class scan after every main-sync and apply the K8 edit whenever that unit is present; re-read the locale argument of #9116's CPU-timer runs.
- Reconcile the token designs on `hook-tests`: #9130 puts `actions: read` in its own pull-request-only base-reader job, and #9135 adds job-level `actions: read` and `pull-requests: read` to `hook-tests` for its identity step, with `persist-credentials: false` on the checkouts.
- The `shell-tests` comment "other three jobs" reads four. Recorded for the milestone sweep.

#### 12. Hidden red, the nightly and the weekly run (Q3, hub-decided)

- **The hidden red is closed, not accepted.** A red timing arm on `main`, followed by a non-hook pull request and its identical-tree push, would have read green. #9130's base-green proof removes that path: a pull-request-only job with `actions: read` and no checkout reads `main`'s latest all-arms run, passes one output to `hook-tests` through a `needs:` edge, and `hook-tests` carries `if: ${{ !cancelled() }}`. The skip is taken only when that run concluded `success`; otherwise every arm runs (`reason=base-unproven`, or `base-unreadable`).
- **Weekly push-shaped run (#9135):** the three skip-set jobs run in full on `main` once a week as a backstop for a failure that appears only in a push-shaped checkout.
- **Readers.** Under the base-green proof a red nightly makes the next pull request run every arm, so #9130's nightly register row (its DR-4 named gap) is re-derived at Stage 6. The weekly run's red has no named reader yet: Stage 6 either names one or registers it as a named gap with the observable "a failed weekly scheduled run of `install-tests.yml`".

#### 13. Decision-record build inputs (Stage 6)

**The record `ci-change-selection-always-reports`** (the consolidated draft on #9130's Stage 5 sub-task, plus):

- **(a)** One `<kind> selection` annotation per check run, on both branches, titled `identical-tree selection`, `hook-floor selection` or `timing-arm selection`.
- **(b)** The deciding step writes its outputs, then emits its annotation as its last statement; consumers also require `steps.<id>.outcome == 'success'`. The reader rule gains two sentences: "On a check run concluding `success`, the absence of a kind the job evaluates is legitimate only when an enclosing selection in the same check run carries `verdict=skip`. Otherwise it is a contract violation, and the verifier reads it as red." and "Read the latest attempt's check runs."
- **(c)** Restore the second sentence of #9129's P6: "The covering job's own event rules govern what that job executes: the timing-arm selection (#9130) and the identical-tree skip (#9135)." The reader rule adds: reliance is followed into the covering job's own `<kind> selection` annotations.
- **(d) and (j), split by reliance direction.** Backward-proven (identical-tree): the left-out unit has a passing execution on the same tree by a named run; it never skips on attempt > 1, needs no paired nightly, and names its residuals. Forward-deferred (timing-arm): no run executed the left-out unit on this tree; it re-evaluates on a re-run, needs the paired scheduled run under (j), and needs a proven base. One re-run rule per kind: "A selection that relies on another run never skips on attempt > 1. A selection derived only from its own commit's diff re-evaluates on a re-run and reports `attempt=<n>`."
- **(k)** The reader is #9119's content clause. Its runner is Stage 12 B1.2 for a release merge; between releases the standing case is MF-7's named-gap row. A reader ships, so the review's alternative rewording of (k) is not needed.
- No `allow-issue-ref` marker. Issue references sit in a designated reference block. This supersedes #9129's line that the file carries the marker.

**The record `merge-time-verification-without-a-merge-queue`** (#9119's draft, Stage 5 output Change 1, plus):

- #9135's six edits as posted: Decision (2)'s last sentence replaced; Decision item (6), the identical-tree skip; the corrected `source_observations` bullet and the appended one; two Alternatives Considered; one Consequence (environment drift, now MF-9); the Related ADRs bullet.
- Decision (6)'s precondition reads "no account can rewrite `main`", and names the settings that make it true (`enforce_admins`, or a branch ruleset with no bypass actors), read live.
- Decision (6) adds "and the workflow's `pull_request` trigger is filtered to `main`"; the identity tool reads that from the workflow at `HEAD`, and reason `pr-trigger-unfiltered` means run.
- Consequences also name MF-8: a failure that appears only in a push-shaped checkout of an identical tree is seen only on the next differing-tree push or the weekly run.
- Residual labels are MF-1 to MF-9. The record ratifies at Stage 13 Phase A13. No `allow-issue-ref` marker.

#### 14. Follow-up records (recorded now; filed at Stage 13 Phase A10.5; nothing filed before Stage 9)

- One card giving #8838's class rule a governed home (today it lives only in a past release plan, and the class has recurred three times), a committed guard, and the one `bypass-mode-readiness.md` sentence. It carries the review's caveat: a scan built from its own vocabulary missed all 15 reviewer-written print shapes, so a guard needs outside controls. This replaces #8838's observations 5a and 5b.
- Candidates from #9119's design, kept for the same step: Stage 12 Phase A.6 has no arm for an unlisted state (`DRAFT`, `HAS_HOOKS`, `BEHIND`); nine process-catalog pages that depict `gate-efficacy-standard.md` are stale; the register's ADR-number row still declares `advisory` while branch protection lists `ADR-number integrity gate` as required.

#### 15. Open points for the hub at Stage 6

- **Stage 12's read of the skip-set jobs.** #9135's documentation row says to exclude from the skip any check Stage 12 reads on the merge commit. #9119's B1.2 widening now reads every push-triggered required check, including the three skip-set jobs. The consistent reading is that those jobs stay in the skip and B1.2 reads their `identical-tree selection` report, where `verdict=skip` is legitimate on an identical-tree merge and the content clause binds only a differing-tree merge. Under that reading, the documentation row on #9135 is not taken. Confirm before Stage 6 writes either file.
- **Hook-floor emitter placement.** The contract is one report per check run, while install-regression runs two gating passes. Which pass emits, or whether a final step emits for both, is a Stage 6 build point.
- **No outbound notes now.** The K8 obligation became step 2 of section 6, and the window notice is sent only at Stage 12. The E7 note to milestone 456's hub is unnecessary: 456 merges first, so #8838 applies E7 at this release's re-sync.


### Amendment A1 — #9688 joins this release (operator ruling, 2026-12-14)

**What changed.** Operator ruling, verbatim: "Add it to ms464 (Recommended)". #9688 (P1 - Blocker) is the release's eighth card. Outcome: on a hook-changing pull request, the slowest of at least five macOS hook-job runs takes 82.5 min or less, so the 110 limit stays the run time plus a third, and every assertion is kept. Two of the five runs start alongside another full-harness run. The 110 limit is unchanged.

**Sequencing.** #9688 is built and verified before Stage 7, because the release's own run cannot be green without it.

**Evidence the design rests on.**
- The v7.01 egress release (main merge 81adf28b7) took the egress suite from 30.1 to 49.7 min and the macOS hook job from 88.3 to 105.8 min.
- Byte-identical hook code ran 78.9, 108.7 and 105.8 min on three runs, a 1.38x spread from the host alone. Main before v7.01 already reached 95.5 and 96.0 min. Cutting v7.01's cost alone cannot bring the slowest run to 82.5.
- The job logs carry per-suite totals only, so the split between v7.01's timing arms and its added hook work is measured by the build itself (design item 3).

**Design (Stage 5).**
1. **Phase 1, correctness lanes in parallel.** `test-runner.sh` runs the suites in lanes sized to the runner's cores and balanced by each suite's last measured time, with every timing arm deferred through the timing-arm selection seam. Each lane gets its own materialized layout (one `setup-ci-layout.sh` run per lane) and its own TMPDIR, so no two lanes share a sandbox or a temp path.
2. **Phase 2, the timing tail, serial and uncontended (as #9116 requires).** After every lane has finished, the four suites that carry timing arms (egress, destructive, fs-boundary, rm-prefer-trash) run one at a time with only their timing arms live. Their correctness helpers short-circuit in this phase, so no correctness work runs twice.
3. **Per-family elapsed lines print on every run,** in both phases.
4. **Sensitivity read, in the pull request.** For each suite, the phase 1 and phase 2 assertion totals add up to main's total exactly, and the timing arms' BROKEN-PROBE controls still fire in the tail.

**Files.** This closes the Stage 5 assumption that the change reaches beyond `block-egress.test.sh`:
- `core/hooks/tests/test-runner.sh`: the lanes, per-lane layout and TMPDIR, the phase 2 tail, the per-family elapsed lines and the totals check.
- `core/hooks/tests/timing-arm-selection.sh`: the phase seam (defer in phase 1, timing-only in phase 2), beside the existing selection verdict.
- `core/hooks/tests/timing-arm-selection.test.sh`: arms for the phase seam and its controls.
- The four timing-bearing suites: a phase guard in their shared correctness helpers (egress: `e007_sp_arm`, `test_case`; destructive: `test_case`, `sv_arm`, `sandbox_case`; fs-boundary: `fsbp_form`, `fsbp_row`, `test_case`; rm-prefer-trash: `test_case`, `ra_pair`, `mem_case`), plus any inline correctness arm outside those helpers. [ASSUMPTION – CONFIRM at build: the build enumerates the inline arms, and the sensitivity read proves none was missed.]
- `.github/workflows/install-tests.yml`: only if the lane count has to be passed in. The job's 110 `timeout-minutes` is not touched.
- `release/references/standards/runtime-suite-selection-map.md`: the two-phase order.

**Acceptance (from #9688).** At least five macOS hook-job runs on the pull request, the slowest at 82.5 min or less, two of them started alongside another full-harness run. Per-suite assertion totals equal main's. The timing tail runs uncontended.

**Reversibility.** CHEAP: the change is test harness only, and a revert restores the serial runner. Confidence MEDIUM, because the phase 2 guard's coverage of inline arms is read at build time. The operator reviews this design at the Stage 9 GO.

### Amendment A2 — #9688: two macOS hook jobs and a fail-closed join

**Why.** The measured macOS run of the two-phase runner (A1) took 88.5 minutes. Phase 1, the correctness lanes, took 40.2 minutes. Phase 2, the uncontended timing tail, took 47.7 minutes and is entirely timing-arm work. With the tail fixed at about 48 minutes, one runner's floor is about 81 minutes before host variance, so the 82.5-minute target cannot be met on one runner. The operator ruled for two macOS jobs, and for a third required check to hold the cross-job seam check.

**Design.**
- `Hook test harness (macOS)`, the existing job: runs phase 1 only, the correctness lanes. Phase 1 defers every guarded timing arm whatever the selection verdict. It uploads its phase-1 results and a manifest declaring its own verdict: ran, or identical-tree skip.
- `Hook timing arms (macOS)`, new, macos-latest, `timeout-minutes: 110`: runs phase 2 only.
  - It runs the serial, uncontended timing tail plus any whole-suite tail suite.
  - It is the only job that computes the timing-arm selection verdict.
  - It has its own identical-tree decide step, and it uploads its results and a manifest that declares its selection verdict and reason.
  - It reports on every event, including pull requests whose selection skips the timing arms.
- `Hook harness phase join`, new, ubuntu, `needs` both macOS jobs, `if: !cancelled()`: downloads both artifacts and runs the runner's existing seam and report code over them. It checks that:
  - each arm phase 1 deferred was evaluated or selection-skipped in phase 2;
  - each evaluated arm printed one verdict line;
  - each phase-2 PASS or FAIL line belongs to an evaluated arm.

  It prints the combined per-suite report and the AGGREGATE, the one home for the totals read. It fails closed on any of these:
  - a missing or unreadable artifact;
  - a missing selection verdict;
  - a commit mismatch;
  - an upstream job that did not succeed;
  - a mixed identical-tree state.

  A self-test step plants a missing artifact and must read red before the join judges the run.
- **Moves with the timing arms:**
  - The proven base reads the timing job, together with its join.
  - The nightly and weekly schedules run all three jobs.
  - The identical-tree skip set gains the timing job.
- **Linux** stays one job and runs both phases in one process.
- **Unchanged:** no assertion is removed or loosened, and the existing job keeps `timeout-minutes: 110`.

**Acceptance, as amended on #9688.** AC1 and AC2 apply to each macOS job. The timing job and the join each report on every pull request and become required checks. The join fails closed, as above.

**Stage 12 protection change, before the merge, by the operator:**
- remove `Cross-platform install/QA (macos-latest)`;
- add `Hook timing arms (macOS)` and `Hook harness phase join`;
- keep enforce_admins on.

Gate posture reconciliation then reads RECONCILED.

**Reversibility:** MODERATE. Reverting the merge restores the single job; the protection change is undone by the operator.

## Deviation Log

Departures from the Stage 4 plan of record, and from the source text, in the order they arose.

| # | Stage | Deviation | Authority |
|---|---|---|---|
| DEV-1 | 5 | Collective Review restated CIAC-2 and CIAC-3 (expected `defect` count 11 on the re-synced base), the #9119 AC-2 row's ratification point, R4 and R8, the Contention Map and the Stage 12 order, and appended criteria to five cards; applied in place above. | Collective Review scope lock; the Collective Review plan amendment |
| DEV-2 | 5 | Conditional File Change Matrix rows whose condition resolved TAKEN at Collective Review are promoted to the unconditional set: `release/references/pipeline/stage-12-execute.md`, `core/config/allowlists/script-execution-allowlist.txt`, and with them `core/deploy/tools/check-tested-tree.py` (ADD) and `core/deploy/allowlists/selftest-coverage-manifest.txt`. Rows added unconditionally: `core/deploy/tests/test_gate_efficacy_declarations.py`, `core/hooks/tests/timing-arm-selection.sh` (ADD), `core/hooks/tests/timing-arm-selection.test.sh` (ADD); `core/hooks/tests/linux-known-failures.txt` becomes unconditional. | The Collective Review plan amendment, § 2; FCM rule 5 |
| DEV-3 | 5–8 | #9688 joined as the eighth card (amendment A1), and its design was amended to two macOS hook jobs and a fail-closed join (amendment A2), which adds `Hook timing arms (macOS)` and `Hook harness phase join` as required contexts at Stage 12. | Operator rulings recorded in amendments A1 and A2 |
| DEV-4 | 5 | File Change Matrix conditional rows resolved NOT TAKEN at Collective Review are removed from the matrix, each NOT DELIVERED: `.github/workflows/release-tooling-smoke.yml` (`ORG-PROTECTION-MERGED`); `.github/workflows/skill-package-freshness.yml`, `.github/workflows/close-completeness.yml`, `.github/workflows/version-freeness.yml`, `.github/workflows/deploy-check-ci.yml` and `.github/workflows/release-corpus-completeness.yml` (`CENSUS-INCLUDES`); `.github/workflows/*nightly*.yml`, a conditional ADD (`NIGHTLY-OWN-WORKFLOW`; the row drops). | The Collective Review plan amendment, § 2 |
| DEV-5 | 9 | This file was reconstructed at Stage 9 from the sources § Provenance names and committed then. It was not committed at Engineering Commit 0. | Operator ruling at Stage 9: "Commit the plan file (Recommended)" |
| DEV-6 | 9 | Exception 1: CIAC-10's method names `Hook harness phase join` rather than `Hook test harness (macOS)`. After #9688's split the runtime-suite selection map names the joined check (Stage 8 finding F-S8-04). CIAC-10's sentence is unchanged. The same correction places the AGGREGATE line on `Hook harness phase join` in CIAC-1's sentence and in the #9129 AC-3 row's method, because the joined check is the one that prints it; `Hook test harness (macOS)` still reports on every pull request, running phase 1. | The Stage 9 ruling's brief (CIAC-10); the operator's Stage 9 ruling "Yes, fold them in" (CIAC-1 and #9129 AC-3) |
| DEV-7 | 9 | Exception 2: nine rows are added to the File Change Matrix for delivered files it lacked, each with its delivering card: `core/automations/registry.md` EDIT (#9130); `core/deploy/tools/resolve-automation-binding.sh` EDIT (#9130, #9135); `core/hooks/tests/ghsa-xxjm-long-input-matchers.test.sh` EDIT (#9688); `core/deploy/tools/README.md` EDIT (#9135, #9688); `core/process-catalog/engineering-harness/flip-gate-to-enforce.md`, `graduate-gate-modes.md` and `review-warn-log-drains.md` EDIT (#9135); `core/process-catalog/engineering-harness/route-scan-verdicts.md` and `run-scheduled-audit.md` EDIT (#9130, #9135). This plan file is the one delivered file without a row: a plan of record does not list itself. | The Stage 9 ruling's brief (the first three); the operator's Stage 9 ruling "Yes, fold them in" (the other six) |
| DEV-8 | 9 | Form-only changes from the source text: heading levels follow the plan-file shape; the Verification Plan gains its `### Per-Issue Verification` heading and the machine-read `ac_baseline` line beside the unchanged prose baseline, with every row unchanged apart from DEV-1; the D-Version sentence names the release-version placeholder in words, so that the placeholder appears in the Header Version cell only; the Collective Review amendment's two late-binding ADR citation tokens are named by slug, so that this file adds no token for the Stage 12 stamp; the census heading becomes a sub-heading; the Release Class block is unfenced; the Stage 4 Evidence line naming an operator-local run directory is omitted; the Stage 4 baseline sentences about the then-unpushed release branch and the planning checkout's commit `c0b63c54b`, one merge behind `cbea4f270`, are omitted, and the later citations of `c0b63c54b` name the commit the Stage 4 controls were read at; and the Collective Review amendment's in-place changes carry a marker where they land; and a marked note in the Summary gives the eighth card (#9688, amendment A1). | Stage 9 reconstruction |
| DEV-9 | 9 | The five conditional File Change Matrix rows no source resolves are resolved by what the branch delivered, under FCM rule 5. Promoted to the unconditional set, each delivered: `core/deploy/tests/fixtures/step-timeouts/labeled-steps.yml` (`DEAD-MACOS-STEP-REMOVED`; W2, #9139); `core/hooks/tests/check-known-failures.py` (`SUMMARY-FORMAT-CHANGES`; W3, #9116, and W4, #9130); `core/ADRs/README.md` (`README-THEME-ENTRY`; Wave 0's two decision records, and the W3c re-sync); `core/process-catalog/views/jobs.md` (`CATALOG-VIEW-CHANGES`; W5, #9135). Removed from the matrix, NOT DELIVERED: `core/process-catalog/views/controls-cited.md` (`CATALOG-VIEW-CHANGES`; the branch leaves it unchanged). | The operator's Stage 9 ruling "Yes, fold them in"; FCM rule 5 |
| DEV-10 | 9 | The Stage 12 steps are corrected in place where amendment A2 left them stale; each correction is marked where it lands, and the amendments carried as posted keep their wording. `enforce_admins` is off on `main`, so the operator turns it on in the step-3 protection change; A2's "keep enforce_admins on" rested on a premise that it was already on. The filtered reconciler in step 2 models the whole step-3 change, 26 contexts: on 2026-12-18 the live protection read gave DIVERGED, and the same read with that change modelled gave RECONCILED. Step 4 expects `fetched (26 context(s))` and also reads `enforce_admins.enabled` true directly, because the reconciler reads required contexts only. | The operator's Stage 6 decision on the identical-tree skip precondition ("turn it on at Stage 12"), the standing Stage 12 step of the amendment 2 withdrawal, and amendment A2; a Tier 1 [ADJUST] at Stage 9 |

## Verification Evidence

Blank at creation; populated after execution. The Stage 9 executor records for this file are read by the hub on the release head.

## Deployment Execution Log

Blank at creation; populated during the Stage 12 execution.

## Change Description

Not authored in this reconstruction: none of this file's sources carries a change description. The release pull request's description carries it.
