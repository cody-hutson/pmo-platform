---
title: Release Plan — one-resolver-and-release-tool-routing (one resolver per data class, and the release tools route through it)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class minor; the concrete number binds only at the Stage-12 atomic claim)
milestone: one-resolver-and-release-tool-routing
release_class: novel
reversibility: MODERATE / Confidence HIGH — one resolver file, its configuration declaration, its tests, two guard and check consumers, a decision record and the release tools that call the resolver, on one branch, one pull request and one merge. With the switch shipped off nothing moves, so a single-PR revert restores every surface; a claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `one-resolver-and-release-tool-routing`

**Milestone:** `one-resolver-and-release-tool-routing`. Two cards on a hard chain: **#8020** (one resolver per data class, with a switch that still returns today's homes) and **#8021** (the release tools route through it). The Stage-4 planning sub-task **#9202** carries the approved two-part plan, the Stage-4 plan gate's Decision Recorded, the `[BUNDLE AMENDMENT]`, and the two Collective Review Decision Recorded comments (round 1, the rulings; round 2, the scope lock). The Stage-5 design for #8020 is on **#9204** (the round-0 three parts, its adversarial design review, the revision-1 four-part delta, the revision-1 erratum and the focused adversarial re-review); #8021's design is on **#9222**. The Stage-6 Engineering sub-task for #8020 is **#9233**. This file is Engineering Commit 0.

**Version identity:** **versioned** — bump-class **`minor`**. The concrete number binds only at the Stage-12 atomic claim: the branch and this file stay slug-primary while in flight, and the Header **Version** cell carries the double-brace release-version placeholder, which this file reproduces in that cell only. The rule-computed next-free at Engineering Commit 0 is recorded in § Commit-0 Version Re-Verify Record.

**Topology:** D-C **SINGLE** — one release branch, `release/one-resolver-and-release-tool-routing`; one pull request opened in **draft**; one merge into `main`.

**Concurrency posture:** **P0 fully serial** — Commit 0, then #8020's slices, then #8021's. Force-push, `--force-with-lease` included, is not used on the shared branch.

**Release class:** `novel`; Stage 9 review depth **Deep**.

> **Provenance and precedence.** This file transcribes the Stage-4 Release Planning output on #9202 and is amended, in order, by: the Stage-4 plan gate's Decision Recorded; the `[BUNDLE AMENDMENT]`; the Collective Review round-1 Decision Recorded; the Stage-5 revision-1 deltas and errata; and the Collective Review round-2 scope-lock Decision Recorded, whose binding Stage-6 inputs are part of the specification. Where the plan and a later record differ, the later record wins, and each change is recorded in § Deviation Log. Every thread comment consumed is authored by the repository owner (Comment-Ingestion Trust Boundary).

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | minor — the durable determination (D-Version, a recorded determination at the Stage-4 gate): a resolver gains per-class functions behind a configuration switch that ships off, a configuration template and schema gain one opt-in key, and two consumers harden against the resolver's new failure contract and inputs, per the Bump-Class Selection Guide's rows for protocol and configuration changes within existing structure. No new skill and no new governance file. The concrete number binds at the Stage-12 atomic claim |
| **Date Created** | 2026-11-28 (Saturday, UTC) |
| **Release Manager** | Agent-assisted (release-hub, spawned Stage 6 Engineering spokes) |
| **Status** | Executing — Stage 6 Engineering: Engineering Commit 0 (this file) |
| **Branch** | `release/one-resolver-and-release-tool-routing` |
| **PR** | opened in **draft** at Stage 6, after this commit |
| **Milestone** | `one-resolver-and-release-tool-routing` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-11-27, domain: software }`

Rationale (the Stage-4 Mode-B classification): every File Change Matrix path is an internal platform artifact, so the release is sourcing-exempt. The dominant change class is shell tooling plus configuration schema plus tests (`software`); the secondary class is `governance`, for the placement-standard edit and the decision record.

## Commit-0 Version Re-Verify Record

### Version half (steps 1–3, pre-write)

1. `git fetch --tags origin` and `git fetch origin main` at Commit 0. `origin/main` had advanced from the Stage-4 baseline `8ed5e273` to `7499df9f`, the merge of the sibling release `issue-body-is-the-scope-of-record`. The highest version tag on the remote is `v5.14`; no `v5.15` or later tag exists.
2. Recomputed next-free for bump-class `minor` through the version-claim adapter (`release/tools/claim-version.sh --bump minor --sha <origin/main> --dry-run`), at both `8ed5e273` and `7499df9f`: **`v5.15`** each time.
3. `v5.15` is not in the claimed set (the tag arm binds, and it reads free) and equals the recomputed next-free: **PROCEED**. Residual, recorded rather than hidden: the sibling that just merged showed the same provisional slot, and its own atomic claim may take `v5.15` after this re-verify. Provisional-display is not a claim; under defer-to-merge this release is allocated the next free number at its own Stage-12 claim, and the Header cell above carries the placeholder so nothing here needs to change when that happens.

### Manifest half (step 3b, post-write and pre-commit)

`release/tools/claim-version.sh --verify-stamp one-resolver-and-release-tool-routing` — run after this file was written and before it was committed; its verdict line is recorded in the Engineering Commit 0 message and in § Verification Evidence.

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | under § Header |
| 2 | File Change Matrix (machine-readable) | § File Change Matrix |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria |
| 4 | Verification Plan | § Verification Plan |
| 5 | the release-version stamp manifest | § Header, the **Version** cell |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class declaration | § Release Class declaration |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | Stage 4 `8ed5e273`; branch cut at `7499df9f` (the window is the sibling merge of `issue-body-is-the-scope-of-record`; it touches one File Change Matrix path, `core/ADRs/README.md`, the overlap the Stage-5 design serialized behind it — § Deviation Log DEV-12) |

## Summary (30 seconds)

- **Scope:** two `size:L` cards on a hard chain, #8020 → #8021. Release Class **novel**. One branch, one PR (D-C SINGLE), serial Engineering (P0). Stage 5 activated for the whole release.
- **#8020** adds, in `core/deploy/lib-instance-path.sh`, one resolver per served class — working state per repository, working state install-scoped, and leak-risk — plus a run-class argument, the designated-main-checkout rule, a git-work-tree refusal for the per-user homes, and a switch, `operator.toml [adapters] governed_homes`, that ships off. With the switch off every resolver returns today's path by today's rungs. The switch is declared in the template and schema and catalogued in the configuration catalog; a decision record captures the contract; the two `core/deploy/deploy.sh` readers of the event-log path stop reading a refused path as a benign absence, with the file's line count held; and the commit-time PII guard's anchored read stops honoring the class resolvers' inputs.
- **#8021** routes the release tools that read or write hub state, the pipeline event log or the close-out registers through those functions, with each tool's own override cascade kept at today's precedence while the switch is off.
- **Behavior preservation is a matrix:** each consumer keeps its own cascade with the switch off (ADR-231 carried-forward clause 2); convergence is a switch-on property.

## Phase A0 — Triage→Design Re-Review (transcribed)

**G-PL5 cache read — MISS.** No `mode-r-briefing` comment was on #9202; PT-1..4 ran in full. **No Tier-0 premise problem.** Each card had one C2 row group, each routed Tier 1 [ADJUST], applied by the hub at the plan gate (§ Deviation Log DEV-1).

**Ticket-architecture reconciliation.** Both cards were Stage-2 approved on 2026-09-28 (Monday). Every governing surface they now sit under is newer: the operator layering review (2026-10-27), ADR-231 (accepted 2026-11-07, Saturday) and the placement standard (shipped 2026-11-07). The C2 rows below are the reconciliation.

| Card | Requirement | Classification | Delta |
|---|---|---|---|
| #8020 | AC-1 (one resolver per class + run-class argument) | C2 | name the served classes: working state per repository, working state install-scoped, leak-risk; Operator PMO content keeps its resolvers; Tool-owned is out of scope |
| #8020 | AC-2 (switch unset → today's path for every member) | C2 | "every member" is every register row resolving today through this resolver or the container, asserted per member on the default tier and on each override rung its consumers honor today |
| #8020 | AC-3 (switch set → `/local-state/` and the leak-risk home) | C2 | the leak-risk home is spelled in its XDG-rooted form, against a fixture repository and a fixture XDG root |
| #8020 | AC-4 (embargoed run → leak-risk home whatever the switch says) | C1 | verbatim; Stage 5 answered the isolation-key question |
| #8020 | AC-5 (switch declared in template and schema) | C1 | verbatim |
| #8020 | Proposed change (mechanism deferred to Stage 5) | C1 | carries the T3 abstraction-altitude and structural-premise riders into Stage 5 |
| #8020 | Risk (a wrong default moves state early) | C2 | add: no new member under the out-of-tree container; the U5 near-miss is asserted |
| #8021 | Evidence (14 event-log / 10 hub-state) | C2 | re-measured 15 / 10 at `8ed5e273` |
| #8021 | AC-1 (no listed tool builds a container path itself) | C2 | narrowed per D-FinopsStoreArm (A) to hub-state, event-log and register paths |
| #8021 | AC-2 (switch unset → each suite passes unchanged) | C2 | add the before/after parity comparison and its perturbed-path control |
| #8021 | AC-3 (switch set → reads and writes under the fixture's `/local-state/`) | C1 | verbatim |
| #8021 | Proposed change | C2 | record the per-tool route class in the Affected Files |
| #8021 | Risk (a missed call site) | C1 | verbatim; the wave-3 conformance test is the backstop |

**A0.5 / G-PL1 — CURRENCY-MISMATCH** on #8020's AC-1 and AC-3 and #8021's evidence line → Tier 1 [ADJUST]. **A0.6 / G-PL2:** both bodies pass G1-02, G1-04 and G1-05. **A0.7 / G-PL3 — SKIP** (the window from the release base to `origin/main` was empty at Stage 4). **A0.8 / G-PL4:** #8020 is a general card (pass-through); #8021 is admit-still-valid (four of the nine tools build a path in code at `35dbf418`, `7813457d` and `8ed5e273` alike).

## Dependency Graph

```
#8017 (CLOSED, placement standard) ──▶ #8020 ──▶ #8021
                                          │          ├──▶ #8026 (wave 3, conformance test)
                                          │          └──▶ #8031 (wave 5)
                                          ├──▶ #8025 (wave 3)  ├──▶ #8027 (wave 4)
                                          ├──▶ #8029 (wave 4)  ├──▶ #8030 (wave 5)
                                          └──▶ #8037 (wave 7)
soft: in-repo-home-is-guarded (ships /local-state/ and its guard: gates the switch flip, not this merge)
soft: worktree-sessions-reach-in-repo-homes (shared files, see § Contention Map)
```

The edges were read from the native dependencies API at Stage 4: #8020 is blocked by #8017 (closed) and blocks #8021, #8025, #8027, #8029, #8030 and #8037; #8021 is blocked by #8020 and blocks #8026 and #8031. Circular chains: 0.

## Implementation Sequence

Amended by the Stage-5 revision-1 "Order of work" (§ Deviation Log DEV-6). One commit per change, each depending on the one before it:

0. **Engineering Commit 0** — this file, after the Commit-0 version re-verify.
1. **#8020, Change 1** — `core/deploy/lib-instance-path.sh`: the class resolvers, the switch, the run class, the designation rule and the work-tree refusal, appended as a new section; the event-log, needle and roster bodies moved to private today-arm functions with their public names kept as wrappers; the optional file argument on the one operator.toml reader; the header.
2. **#8020, Changes 2 and 3 together** — the switch in `core/config/operator.toml.template` and `core/config/operator-toml-schema.json` (the schema parity check needs both in one commit).
3. **#8020, Change 4** — `core/standards/instance-data-placement-standard.md`: the concept model, the switch sentence, and the S-01, S-04 and S-19 cells.
4. **#8020, Change 5** — `core/deploy/deploy.sh`: the decision-emission gate engine and Check 19 capture-then-check, twelve lines rewritten in place, line count held.
5. **#8020, Changes 6 and 7 together** — `core/hooks/git-pre-commit-pii.sh`'s anchored read and `core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh` group A.
6. **#8020, Change 8** — `core/deploy/tests/test_lib_instance_path.sh`: the fixture sandbox and every `8020-*` arm, `CIAC-3` and `CIAC-4`.
7. **#8020, Changes 9 and 10 together** — the decision record in `core/ADRs/` (number taken immediately before the file is created) and its `core/ADRs/README.md` index entry.
8. **#8020, Change 11** — the `governed_homes` rows in `docs/platform-config-reference.md` and `core/schemas/platform-config-schema.md`.
9. **#8021** — one commit per tool class per its Stage-5 design on #9222: the code routings, the query-status checks, the header edits, the usage-extractor package rebuild, and the `CIAC-1`, `CIAC-2` and `8021-*` arms.
10. **Release-integrated verification** — a full self-test and install-regression run on the release head (`PMO_REGRESSION_EMIT=0`).

## Agent-Editability Read

**Derivation** — controls read at `8ed5e273` (Stage 4 and Stage 5 revision 1):

- **Tier-0 floor:** `core/hooks/block-autonomy-ceiling.sh`, two `case` blocks invoking `always_block "BLOCK-AUTONOMY-001"`. Their arms project, in repository-relative form, onto the three governance basenames (`CLAUDE.md`, `OPERATIONS.md`, `RELEASE_PROTOCOL.md`) and the workspace root's own `.claude/` entries, which the repository does not track.
- **Sanctioned-session gate:** `core/hooks/block-skill-direct-edit.sh`, `SKILL_SCOPE_RE` = `(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$`, armed by `^skill_discipline_migrated_v10_2:[[:space:]]*true`.

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Card class | Execution path |
|---|---|---|---|---|---|
| #8020 | every path in its File Change Matrix block | no | no (conjunct 1) | unconstrained | ordinary Engineering spoke |
| #8021 | every tool and test path in its block | no | no (conjunct 1; `scripts/` is outside the scope regex) | unconstrained | ordinary Engineering spoke |
| #8021 | `core/skills/finops-usage-extractor/SKILL.md` | no | no (conjunct 2: arming key absent) | unconstrained | ordinary Engineering spoke |
| #8021 | the package and its `.sha256` | no (generated) | no (generated) | unconstrained | produced by the package build |
| release | this file | no | no | unconstrained | first Engineering spoke (Commit 0) |

Result: 0 floored, 0 gated. No path is floored or skill-gated.

## Stage Applicability Matrix

| Issue | 5 Solutioning | 6 Engineering | 7 Dev Testing | 8 QA | 9 Plan Review | 10 Dry Run | 11 Snapshot | 12 Execute | 13 Close |
|---|---|---|---|---|---|---|---|---|---|
| #8020 | **APPLY** — T3 (the body deferred the mechanism to Stage 5) and T4 (switch-carrier options); ran first | APPLY | APPLY (functional: resolver behavior) | APPLY (12 criteria) | release-scoped APPLY, Deep depth (novel) | APPLY (compressed, git-native) | APPLY (compressed, git-native) | APPLY | APPLY |
| #8021 | **APPLY** — whole-release activation, plus T6; ran after #8020's Stage 5 | APPLY | APPLY (functional: nine tools) | APPLY (4 criteria) | release-scoped | release-scoped | release-scoped | release-scoped | release-scoped |

No stage is skipped: both cards change behavior (resolution) and neither is trivial.

## Contention Map

**Within-release.** #8020 and #8021 share `core/deploy/tests/test_lib_instance_path.sh` (append-pattern arms, written serially under P0) and this file. The edge between them is an interface dependency: #8021 calls the functions #8020 adds, through the frozen interface v2 on #9204.

**#8021 call-site set** (re-measured at `8ed5e273`):

| File | Builds a container path in code | Route |
|---|---|---|
| `release/tools/automated-closeout.sh` | yes: hub-state leaf plus its own workspace-root cascade | code routing |
| `release/tools/check-event-record-integrity.sh` | yes: hub-state leaf; event log already through the resolver | code routing |
| `release/tools/produce-learnings-register.sh` | yes: the registers subfolder | code routing |
| `core/skills/finops-usage-extractor/scripts/rollup-attribution.sh` | yes: the container leaf inline (usage store, hub state, event log) | code routing (hub-state and event-log arms; the store arm is a release follow-up) |
| `release/tools/append-pipeline-event.sh` | no: the event-log resolver | names its repository to the event-log member |
| `release/tools/query-pipeline-event.sh` | no: the event-log resolver | names its repository; passes a refused path's status through |
| `release/tools/compute-cycle-time.sh` | no: through the query tool | header |
| `release/tools/compute-dora-metrics.sh` | no: through the query tool | checks the query tool's status, and header |
| `release/tools/synthesize-release-learnings.sh` | no: through the query tool | checks the query tool's status, and header |

**Cross-PR Overlap Audit (A4).** Baseline SHA `8ed5e273` at 2026-11-28T03:26Z. One open PR at Stage 4 (`issue-body-is-the-scope-of-record`), intersecting the Stage-4 matrix at 0 paths. The Stage-5 decision-record row added `core/ADRs/README.md`, the one overlap with that PR, serialized behind it; it merged before this commit (DEV-12).

**Sibling milestones in flight** (re-read at Commit 0):

| Sibling | File overlap with this matrix | Class |
|---|---|---|
| `worktree-sessions-reach-in-repo-homes` (draft PR open) | `core/deploy/lib-instance-path.sh` (two comment blocks in the telemetry and analysis region, which this release leaves untouched), `core/config/operator.toml.template` (one line in place, above the anchored line), the placement standard (rows this release does not edit) | **Tier-S serialization edge.** It merges first; this release re-baselines on it and re-reads every cited line by content |
| `in-repo-home-is-guarded` (draft PR open) | `core/hooks/git-pre-commit-pii.sh` and its env-inputs suite (inserts at lines this release does not edit) | ships `/local-state/` and its commit guard, which gate the **flip**, not this merge |
| `rollups-select-projects-by-portfolio` (draft PR open) | `core/deploy/deploy.sh` (conditional at its plan) | re-read the twelve rewritten lines by content before Stage 9 |
| `fs-boundary-judges-every-listed-verb-operand` (draft PR open) | none (hooks only) | — |

### In-Flight Release Roster

**Measured at:** `8ed5e273` · `2026-11-28T03:26:47Z` · **Population:** n=1 sibling (open `release/*` PRs, drafts included, plus remote `release/*` heads with no PR, minus this release)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `issue-body-is-the-scope-of-record` | `#9201` | `dd36fbed` | `minor` | `v5.15` | `v5.15` | — |

That sibling merged at 2026-11-28T15:31Z (merge `7499df9f`); the roster is the Stage-4 pinned measurement and carries no verdict. Stage 9 Phase A6.6 re-measures it fresh.

## File Change Matrix

One path per line, `<path>  <VERB>`. Amended at Commit 0 per § Deviation Log DEV-7 and DEV-8: the Stage-5 revision-1 write set for #8020 is carried in full, the fired conditional is promoted, and every unfired conditional is resolved with its basis recorded.

```
# ── #8020 — one resolver per class, the switch, the run class ──
core/deploy/lib-instance-path.sh  edit
core/config/operator.toml.template  edit
core/config/operator-toml-schema.json  edit
core/deploy/tests/test_lib_instance_path.sh  edit
core/standards/instance-data-placement-standard.md  edit
core/ADRs/ADR-248-class-homes-switch-and-designation.md  add
core/ADRs/README.md  edit
docs/platform-config-reference.md  edit
core/schemas/platform-config-schema.md  edit
core/deploy/deploy.sh  edit
core/hooks/git-pre-commit-pii.sh  edit
core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh  edit
# ── #8021 — route the release tools through the resolver ──
release/tools/automated-closeout.sh  edit
release/tools/check-event-record-integrity.sh  edit
release/tools/produce-learnings-register.sh  edit
core/skills/finops-usage-extractor/scripts/rollup-attribution.sh  edit
release/tools/append-pipeline-event.sh  edit
release/tools/query-pipeline-event.sh  edit
release/tools/compute-cycle-time.sh  edit
release/tools/compute-dora-metrics.sh  edit
release/tools/synthesize-release-learnings.sh  edit
core/skills/finops-usage-extractor/SKILL.md  edit
# ── #8021 — generated by the package build from the edited skill ──
packages/finops-usage-extractor.skill  edit
packages/finops-usage-extractor.skill.sha256  edit
# ── release record ──
release/releases/plans/one-resolver-and-release-tool-routing_RELEASE_PLAN.md  add
```

The decision record's number was taken by `release/tools/renumber-adr.py` immediately before the file was created (`--next-free` 243; `--detect` → BINDS), and the commit that adds it re-spelled its row here. Should the mainline claim 243 first, the renumbering tool moves the record at merge and this row with it.

#### Read-only inputs

```
core/ADRs/ADR-231-non-tracked-data-homed-by-risk-class.md  READ
core/standards/hub-session-continuity.md  READ
core/deploy/tools/check-operator-toml-schema.sh  READ
core/deploy/tests/run-install-regression.sh  READ
core/deploy/tests/test_check19_event_log_integrity.sh  READ
core/skills/finops-usage-extractor/scripts/rank-command-templates.sh  READ
.github/workflows/release-tooling-smoke.yml  READ
.github/workflows/install-tests.yml  READ
.github/workflows/decision-emission.yml  READ
release/references/pipeline/stage-13-close.md  READ
```

#### Release-wide explicit non-scope

```
core/deploy/composition-surface-manifest.sh  NOT EDITED
core/deploy/lib-composition.sh  NOT EDITED
docs/scripts/setup-workspace.sh  NOT EDITED
core/deploy/tools/path-leak-patterns.sh  NOT EDITED
core/deploy/tools/check-enum-parity.sh  NOT EDITED
core/standards/depersonalization-spec.md  NOT EDITED
core/deploy/tests/test_instance_path_roundtrip.sh  NOT EDITED
release/tools/tests/test_resolver_routing.sh  NOT EDITED
core/config/allowlists/script-execution-allowlist.txt  NOT EDITED
core/skills/finops-usage-extractor/scripts/estimate-usage.sh  NOT EDITED
core/skills/finops-usage-extractor/scripts/extract-usage.sh  NOT EDITED
core/skills/finops-usage-extractor/scripts/report-usage.sh  NOT EDITED
release/tools/compute-front-cluster-telemetry.sh  NOT EDITED
release/tools/compute-middle-cluster-telemetry.sh  NOT EDITED
```

Two paths sit outside the matrix fences because the matrix parser reads only module-rooted paths: `.gitignore` is read, not edited, and `local-state/README.md` is not edited here — it ships with the `in-repo-home-is-guarded` release. (Moved out of the fences at the Stage 9 evidence repair, G-PR11.)

The deploy and install consumers other than the two `deploy.sh` event-log reads are wave-3 and wave-4 scope (#8025, #8027). The two cluster-telemetry tools reach the log only through the query tool. `/local-state/` and its README ship with `in-repo-home-is-guarded`. The five formerly conditional rows above are non-scope because their conditions did not fire (DEV-8).

**New-executable companion obligation:** no `add` row is a tracked executable script, so no allowlist row is owed. The resolver test already runs in CI through `core/deploy/tests/run-install-regression.sh` in `install-tests.yml`, and is allowlisted in all four invocation forms.

## Risk Register

| ID | Risk | Severity | Mitigation | Reversibility / Confidence |
|---|---|---|---|---|
| R1 | **Interface churn.** Five later slices (#8025, #8027, #8029, #8030, #8037) and #8021 consume #8020's interface | High | Frozen interface v2 on #9204, recorded in the decision record; adversarial design review and focused re-review | MODERATE / MEDIUM |
| R2 | **Early state move.** A switch that defaults on, or a doc that says to flip it, before `/local-state/` and its guard exist sends writes to a home with no README and no commit guard | High | Ships off; an absent, empty or blank switch reads as off; no header, template comment or doc tells an operator to set it; CIAC-3 asserts it | EXPENSIVE if it fires / HIGH |
| R3 | **Override-precedence regression.** The three hub-state cascades differ today (closeout, integrity, rollup) | High | With the switch off each consumer's cascade is reproduced at its current precedence (ADR-231 carried-forward clause 2); `8020-AC2` pins every resolver-level rung, CIAC-1 every consumer-held rung | MODERATE / HIGH |
| R4 | **Live-state writes during testing.** Five concurrent hubs use these tools | High | Fixture-only arms: `HOME`, the config root, the workspace root and both XDG bases at a fixture root, direct overrides unset; a content-keyed nonce detector over the shared live surfaces (including the live designated checkout's ignored `local-state/` and `analysis/`), a modification-time detector over the live config root only; the live operator config is never written | CHEAP to prevent, MODERATE if missed / HIGH |
| R5 | **Merge timing.** This release changes tools sibling hubs run at Stages 12 and 13 | High | It must not merge while any sibling sits between its Stage-12 merge and its Stage-13 close-out (hub AI-001); a plain merge, never an admin bypass | MODERATE / HIGH |
| R6 | **Missed call site** | Medium | 0 unlisted release-tool builders at Stage 4; deploy and install consumers are wave 3; the usage-store family and the swallow-idiom lint are release follow-ups | MODERATE / MEDIUM |
| R7 | **Deployed-copy reachability** of `rollup-attribution.sh` | Medium | Checkout discovery on the `rank-command-templates.sh` precedent; package rebuilt in the same PR | CHEAP / HIGH |
| R8 | **Sibling file contention** on the resolver, the template, the placement standard, `deploy.sh` and the PII guard | Medium | Siblings merge first; this release re-baselines on each and re-reads every cited line by content; `deploy.sh` holds its line count and `anchors resolve --check` is re-run after each sibling merge and on the PR head (R-v1-Lines) | CHEAP / HIGH |
| R9 | **Version slot** shared with a sibling | Low | Defer-to-merge: the Stage-12 atomic claim settles it | CHEAP / HIGH |
| R10 | **Scope growth** under D-ResolverScope (A) | Medium | Stage 5 re-sized at L; the operator kept L knowingly at the scope lock (DEV-11) | CHEAP / MEDIUM |
| R11 | **Embargoed-run class propagation.** No tool carries a run's class this release | Medium (latent until cutover) | The `--run-class` argument ships; the positive, fail-closed run-class record is a reserved contract the leak-risk migration card implements | MODERATE / MEDIUM |
| R12 | **Rollback complexity** | Medium | § Rollback Strategy | MODERATE / HIGH |
| R13 | **The live event log written by a modified writer before merge** | High | Hub AI-002: until this release merges, every event-log row is emitted from tool copies identical to `origin/main`; hub AI-003: every Stage 6–8 run of the install-regression runner sets `PMO_REGRESSION_EMIT=0` | CHEAP / HIGH |
| R14 | **A refused event-log path read as a benign absence** (the swallow idiom) | Major | `deploy.sh`'s two sites capture then check (PR-1, `8020-PR1`); the calling pattern puts the check at each consumer's outermost assignment; the swallow-idiom lint for the conformance card is a release follow-up | CHEAP / HIGH |

## Cross-Issue Acceptance Criteria

**Cross-Issue Acceptance Criteria**
- [ ] **CIAC-1 (#8020 × #8021 on `core/deploy/tests/test_lib_instance_path.sh`):** With the switch at its shipped default, every routed tool resolves the same hub-state, event-log and register paths as the pre-change code on the same fixture inputs, and produces byte-identical output, on the default tier and on each override rung the tool honors today. The resolver can return no container leaf it could not return before, and a control arm that perturbs one resolved path is caught by the same comparison. *Method:* `grep -c -F "CIAC-1 switch-off parity" core/deploy/tests/test_lib_instance_path.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-2 (#8020 × #8021 on `core/deploy/lib-instance-path.sh`):** No routed tool constructs a hub-state, event-log or register path in executable code; each obtains it from a function the resolver defines. The arm scans the nine tools' non-comment lines for a path assembled from the container leaf or the hub-state, evals-results or registers leaf. It excludes header documentation and the self-test literals that pin each rung's expected value, and its control plants one assembled path in a fixture copy and must be flagged. *Method:* `grep -c -F "CIAC-2 single resolution site" core/deploy/tests/test_lib_instance_path.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-3 (#8020 × #8021 on `core/config/operator.toml.template`):** The switch ships off in the template and in the schema's default, and an absent or empty switch reads as off. No header, template comment or doc this release changes tells an operator to set it. The arm checks the shipped value and scans the changed headers for a flip instruction, and its control seeds one in a fixture copy and must be flagged. *Method:* `grep -c -F "CIAC-3 default-off" core/deploy/tests/test_lib_instance_path.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*
- [ ] **CIAC-4 (#8020 × #8021 on the test environment of both cards' arms):** Every test arm either card adds or extends runs with HOME, the workspace root and both XDG bases pointed at a fixture root and the direct overrides unset, and shows that no file outside the fixture root changed. Its control writes one file outside the root and must be caught. *Method:* `grep -c -F "CIAC-4 sandbox parity" core/deploy/tests/test_lib_instance_path.sh` at least 1. *Graded at Stage 9 QC3.5 on the merged PR.*

Each method is a label-presence probe; the arm's behavior is graded by the suite's own CI run (install-tests, through the install-regression runner). #8026's wave-3 conformance test may later absorb CIAC-2's arm.

Lint record (G4-06), from `release/tools/verify-release-plan.sh --ciac-lint` on the Stage-4 drafted plan, and re-run on this committed file at Stage-6 A1 (§ Verification Evidence):

    CIAC-LINT-SUMMARY	declared=4	parsed=4	clean=4	declared-deferral=0	flagged=0

**Integration criterion INT-1 (#8020 vs #8017).** On `core/standards/instance-data-placement-standard.md` (the class table and the Surface register), the resolver's served-member table and each member's governed home equal the register rows they name — S-01, S-02 (`release-runs-templates`), S-03, S-04, S-05/S-16, S-07, S-20, S-45, S-06/S-38, S-08, S-09, S-10/S-15/S-33 and S-19 — so no member resolves to a governed path the register does not state, and every served row's class matches its class function. Graded at Stage 8 Phase B.

## Verification Plan

**AC baseline.** The counts read at plan time against `8ed5e273`: #8020 5 · #8021 3. The counts the cards carry at Commit 0, after the plan-gate refinement and the scope-lock body text: #8020 12 · #8021 4. Each criterion is bound by its own row below; a later amendment of either side updates the other in the same change.

`ac_baseline: { #8020: 12, #8021: 4, read_at: 7499df9f74d5089d46f358956efb43104ef5787e }`

**Arm-label convention.** Test arms carry the labels below verbatim.

### Per-Issue Verification

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #8020 | AC-1 | `grep -c -F "8020-AC1 one resolver per served class" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; it asserts the five class-resolver functions and the run-class argument, and that the Operator PMO content resolvers still answer as before (the diff carrying no hunk in their bodies is a Stage 8 named read) |
| #8020 | AC-2 | `grep -c -F "8020-AC2 switch unset" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; its per-member, per-rung pins and its perturbed-copy sensitivity row run in install-tests |
| #8020 | AC-3 | `grep -c -F "8020-AC3 switch set" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; fixture repository `local-state/` and fixture XDG roots |
| #8020 | AC-4 | `grep -c -F "8020-AC4 embargoed run" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; the leak-risk home is returned in both switch states |
| #8020 | AC-5 | `grep -c -F "governed_homes" core/config/operator-toml-schema.json` at least 1 | declared in the schema; the template line and the parity check (`check-operator-toml-schema.sh --repo-integrity`, its CI run) grade the rest |
| #8020 | AC-6 | `grep -c -F "8020-AC6 work-tree refusal" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; a planted in-tree leak-risk root fails loud |
| #8020 | AC-7 | `grep -c -F "8020-AC7 designated main checkout" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; a relocated-checkout fixture |
| #8020 | AC-8 | `grep -c -F "8020-AC8 fixture-root containment" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; every arm runs with HOME, the workspace root and both XDG bases pointed at a fixture root, and no file outside that root changes; its detector controls (a value resolved outside the root, a write outside the root) fire on their sensitivity inputs |
| #8020 | AC-9 | `grep -c -F "class-homes-switch-and-designation" core/ADRs/README.md` at least 1 | the index entry exists; the record's status and sections are a Stage 8 named read |
| #8020 | AC-10 | `grep -c -F "governed_homes" docs/platform-config-reference.md` at least 1 | the catalog row exists; its schema twin and the third-person wording are graded by the CIAC-3 arm |
| #8020 | AC-11 | `grep -c -F "8020-PR1 deploy.sh refusal" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; its mutation controls fail; `build-process-catalog.py anchors resolve --check` reads no moved or gone citation (its CI run) |
| #8020 | AC-12 | `grep -c -F "A4 structure" core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh` at least 1 | group A is present; its positive rows fail against the guard as it stood before this release (Stage 7 runs them against `origin/main`'s guard) |
| #8021 | AC-1 | `grep -c -F "CIAC-2 single resolution site" core/deploy/tests/test_lib_instance_path.sh` at least 1 | no listed tool builds a hub-state, event-log or register path itself |
| #8021 | AC-2 | `grep -c -F "CIAC-1 switch-off parity" core/deploy/tests/test_lib_instance_path.sh` at least 1 | each tool's suite passes with no assertion weakened, and the before/after comparison is byte-identical on every rung |
| #8021 | AC-3 | `grep -c -F "8021-AC3 switch set" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; each tool reads and writes under the fixture's `/local-state/`, every row with its switch-absent control (its run graded in install-tests and at Stage 7) |
| #8021 | AC-4 | `grep -c -F "8021-CD1 query status" core/deploy/tests/test_lib_instance_path.sh` at least 1 | the arm is present; a refused event-log path makes the two consumers exit non-zero naming the read, output unchanged with the switch off, and each tool's CQ-1 self-test arm fails on a mutant |

**Before/after comparison (constraint 1).** Each routed tool's path-resolution entry point runs at the base commit and at the head on byte-identical fixture inputs and is compared byte for byte, on the default tier and on one row per override rung the tool honors today. Its control perturbs one resolved path in a fixture copy of the resolver and must be caught; a comparison whose control also matches is a broken probe. It runs once at Stage 7 on a full clone.

**Fixture pointing.** Every arm exports the fixture environment (§ Risk Register R4). No live path is passed to any tool.

## Delivery Strategy · Rollback Strategy

- **Branch and PR:** single branch `release/one-resolver-and-release-tool-routing`; Engineering Commit 0 is this file; ordered commits, #8020's slices then #8021's; one PR, opened in draft after Commit 0, merged once.
- **Stage 7/8:** one spoke per card, parallel-eligible after Engineering.
- **Stage 12:** a plain merge, in a quiet window (R5), with the schema `since` value restamped to the claimed version if the claim lands on a number other than the one authored (Collective Review fix package, R5 release item). The same claim restamps `core/skills/finops-usage-extractor/SKILL.md`'s `version:` (authored `v5.15`, provisional, ruling D-4; `v5.15` is already a sibling's tag, so this restamp is expected) and rebuilds `packages/finops-usage-extractor.skill` and its `.sha256` with `core/deploy/tools/build-skill-packages.sh finops-usage-extractor` in the same change. Both restamps are manual steps: `claim-version.sh --verify-stamp` reads a plan-only stamp manifest (no `--stamp-file` entries), so nothing mechanical restamps the schema `since` value or the skill's `version:`.
- **Rollback:** a single-PR revert of the merge commit restores the resolver, template, schema, consumers and tools. No data moves while the switch is off, and no new file lands in the container. A hub that synced main between the merge and the revert runs the new code until it re-syncs. Tier **MODERATE**, rollback feasible. A switch flipped before its guard shipped would make rollback EXPENSIVE (data to move back), which is why it ships off.

## Quota Budget

**Verdict:** PASS (per `quota-budget-protocol.md` Checkpoint A) [ASSUMPTION – CONFIRM] — basis UNSTATED, so the conservative default applies and no draw figure is rendered. PASS rests on the ordinal estimate: the worst batch is two `size:L` spokes, the smallest non-singleton batch a two-card release can form.
**Parallel-eligible spokes per parallel stage (from the Stage Applicability Matrix):** Stage 5: 1 (serialized by the interface dependency) · Stage 7: 2 · Stage 8: 2
**Per-spoke cost estimate:** size-bucket ordinal band `size:L` = moderate–high (source: heuristic; no telemetry median used)
**Assumed/stated remaining usage-window envelope:** UNSTATED → the conservative default (W_max 2)
**Estimated cumulative draw % (worst parallel batch):** not synthesized; the basis is UNSTATED
**Routing:** PASS: proceed
**Note:** Checkpoint B re-validates at every `Agent`-tool launch, wave or singleton, at every stage, and also gates on the host-API axis at runtime. The bands are `[CALIBRATE-AFTER-3]` MEDIUM.

## Release Outcome Statement (approved at the Stage-4 gate)

**AFTER** — Every release tool that reads or writes hub state, the pipeline event log or the close-out registers gets its path from one resolver per data class, which takes a run class and sits behind a per-repository switch that ships off. With the switch off, every tool resolves exactly today's paths and keeps today's override order (ADR-231 carried-forward clause 2), but no tool spells a home itself any more, so a later cutover flips one switch per repository instead of editing each tool.

**BEFORE** — There is one container resolver, and four release tools build their own hub-state, register or container paths through override orders that differ, so two tools can resolve different hub-state roots under the same overrides and moving a home means editing every tool.

**Actor(s):** hub + novel-class spokes.

**Success Indicator:** at Stage 13, the CIAC-1 switch-off parity arm and the CIAC-2 single-resolution arm pass on the merged head, and the release's test runs changed no file outside their fixture roots (CIAC-4).

**Limb owners:** one resolver per class with the switch and run class → #8020 · tools obtain paths from the resolver → #8021 · switch-off parity → #8020, #8021.

## Release Class declaration

**Release Class:** novel (D-ReleaseClass). Trigger (b): at least one D-class decision in the plan (D-ResolverScope, D-FinopsStoreArm). Not cross-cutting: no pipeline stage file and none of the six rule-defining surfaces is edited, and the bundle carries one in-bundle edge. Not routine: both cards are `size:L` and new D-decisions exist. Per-class posture: engagement Standard, Stage 9 Deep, Stage 5 ALL, a 30-day outcome window.

## Operator Decisions — rendered

### Stage 4 plan gate (operator, 2026-11-27, Friday local)

Recorded on #9202: plan approved; Release Outcome Statement approved in the hub-revised form above; **D-ReleaseClass** novel; **D-ResolverScope (A)** — amend the resolver card to its full assignment; **D-FinopsStoreArm (A)** — narrow the routing card's first criterion, with the usage-store family a release follow-up. Recorded determinations (hub): **D-Version** versioned, WV-1, bump `minor`, provisional `v5.15`; **D-C** SINGLE; **D-Concurrency** P0. Hub-added commitments: AI-001 (no merge while a sibling sits between its Stage-12 merge and its Stage-13 close-out) and AI-002 (event-log rows emitted only from tool copies identical to `origin/main` until this release merges).

### Collective Review, round 1 (operator, 2026-11-27, Friday local)

Recorded on #9202: return both cards to Solutioning with rulings. **D-BlastTier** structural, accepted. **SC-1** a decision record for the resolver contract, accepted. **SC-2** two configuration-catalog rows, accepted. **PR-1** the two `deploy.sh` swallow sites, fixed in this release. **R4** the PII guard's anchored read, fixed in this release. **D-ConfigRoot (D)** split by arm. **CD-2** refuse a family-wide relocation under the governed arm. **CD-3** a positive, fail-closed run-class record. **CD-4** run-scoped members name their repository once the switch is non-empty. The fix package for both cards accepted with the disposition. Hub-added control AI-003: every Stage 6–8 brief sets `PMO_REGRESSION_EMIT=0`.

### Collective Review, round 2: scope lock (operator, 2026-11-28, Saturday UTC)

Recorded on #9202: scope hard-locked through Stage 9 and Engineering authorized. **D-RepoSource (ii)** — the target-checkout swap becomes a Stage-5 input to the platform-flip card. **Resolver card size** kept at L, with the rubric deviation recorded (DEV-11). Binding Stage-6 inputs: FM-B, FM-C, FM-D, FM-E, FM-F, INT-5 graded on the platform-flip card's Stage-5 input, the derived rows D-v1-HomePin, D-v1-WsRoot, D-v1-RepoAlways and D-v1-Token kept, R-v1-Lines, and `PMO_REGRESSION_EMIT=0` in every Stage 6–8 brief.

### Stage 9 Plan Review (operator, 2026-12-05, Saturday UTC)

Recorded on #9228 (comment 7440927306, with the ledger addendum in comment 7441066781): **GO WITH CONDITIONS**. **C1**, all CI green on the head that merges, was discharged on `325d6a67` and is re-read on the Stage-12 sync head before the Execute gate (AI-005). **C2**: the Stage-12 merge waits until v6.04 and v6.05 have closed Stage 13 (AI-001). **#8021 L3-2** accepted: AC-2 and AC-4 are read on the comparison's inputs, with D-3, FM-6 and FM-E as the ruled exceptions, and goal-conformance is recorded DIVERGED-WITH-RATIONALE. **#8020 L3-1** accepted: AC-12 rests on Engineering's 42/4 base-guard run. **QA-04**, the `core.worktree` boundary: no follow-up. **R9** and **R13** accepted as residuals with rationale. **Version**: advisory `v6.06`; the claim binds the number at the merge SHA. The Stage-12 merge is its own gate.

**Follow-up ledger, asked twice more after corrections.** The Stage 9 briefing said follow-ups F1–F7 would be filed at Stage 13, but the Stage 9 ledger files only its proposed rows. The Stage 4 record had also said FU-1 would be filed. Asked with that correction, the operator kept the ledger as is. The hub then corrected its own claim that every unfiled row had an owner: L2 and FU-2 had none. Asked a second time, the operator ruled that Stage 13 files one platform sweep holding FU-4 (L9) and L2, counts the security row L5 there with no description for the operator's private report, and comments FU-2 onto its owner card #8026. FU-1, FU-3 and FU-5 stay with their owners, unfiled. The re-rendered ledger reads `net=-1 → EXCESS 1`, accepted by that ruling (AI-006).

### Stage 12 merge order (operator, 2026-12-05, Saturday UTC)

Recorded on #9231 (comment 7448161526): **the epic's M5 release (#9481) merges first**. Both releases had added an ADR numbered 247 and expected v6.06. So this release waits until v6.06 has closed Stage 13 (AI-001), and its one Stage-12 sync renumbers this release's ADR to **ADR-248** with the corpus tool. The advisory version moves to **v6.07**, and the restamps follow it. The claim still binds the number at the merge SHA, and the Execute gate carries accepting it.

## Release follow-ups (Stage 9 ledger)

The Stage 9 ruling on #9228 (comment 7441066781) decides what Stage 13 files; the Stage 13 column records it.

| ID | Follow-up | Owner card or wave | Source | Stage 13 |
|---|---|---|---|---|
| FU-1 | Route the usage-store path the four usage-extractor scripts build inline (the rollup's store arm, and the estimate, extract and report scripts) through the install-scoped resolver, before the wave-3 conformance test lands | the consumer-routing wave | D-FinopsStoreArm (A); `[BUNDLE AMENDMENT]` | not filed; stays with the wave |
| FU-2 | A swallow-idiom lint for the conformance card: flag `local x="$(pmo_…)"`, `"$(pmo_…)/leaf"` and an unchecked capture inside a function a script without `-e` calls, over every switch-aware function; first sensitivity rows `core/deploy/tests/test_check19_event_log_integrity.sh` (its two live-log reads) and the PII guard's unanchored needle read | the conformance card (#8026) | PR-1's paired lint; FM-C (round-2 binding input) | a comment on #8026 |
| FU-3 | The consumer-routing card's Stage-5 inputs: discovery consolidation (D-6); the PreToolUse scope-segregation hook's unanchored needle read; converting the telemetry and analysis wrappers needs their bodies moved to private today-arm functions first (erratum E1); the needle and roster accessors become switch-aware there | the consumer-routing card (#8025) | D-6; R4 coverage; erratum E1 | not filed; its security item is counted in the sweep with no description, for the operator's private report |
| FU-4 | The anchored PII floor's leak-risk source after the leak-risk class cuts over: the container is not retired until it is decided | the leak-risk migration card (#8032) | D-v1-HomePin; FM-D | filed in the platform sweep |
| FU-5 | The target-checkout `--repo` swap at each run-scoped call site | the platform-flip card (#8034) | D-RepoSource (ii); INT-5 | not filed; a recorded input on its card |
| FU-6 | The hub-state target-home wording in `core/standards/hub-session-continuity.md`, before the cutover card rewords that file | none: the epic leaves it to the next slicing pass | Stage 4 Recommendations (ledger row L2) | filed in the platform sweep |

## Deviation Log

| ID | Stage | Deviation | Decision |
|---|---|---|---|
| DEV-1 | 4 | **Plan-gate body refinements.** #8020's body: the served-class set named; the switch-off criterion per member and per override rung; the leak-risk home in its XDG-rooted form with fixture roots; the work-tree refusal, designated main checkout, isolation-key answer and sandbox-parity criteria added; the no-new-member risk line. Criteria 5 → 8. #8021's body: evidence re-measured at `8ed5e273`; route class per listed file; first criterion narrowed to hub-state, event-log and register paths; the before/after parity comparison added to the switch-off criterion | operator, Stage-4 plan gate; applied by the hub under the `[BUNDLE AMENDMENT]` (issues added 0, removed 0) |
| DEV-2 | 4 | **Milestone-description sections.** The Release Outcome Statement, the release-identity line, `## Release Class` (novel), `## Parallelization Map (recorded 2026-11-27)` and the A6 quota line, appended after the Composition Lock block with the prior text intact | operator, Stage-4 plan gate; hub |
| DEV-3 | 4 | **D-ResolverScope (A).** #8020 carries the full resolver assignment ADR-231 and the placement standard give it — three served classes, the XDG-rooted leak-risk home, the work-tree refusal, the designated main checkout, the isolation-key answer, and this slice's share of the sandbox-parity and loud-failure obligations | operator, Stage-4 plan gate |
| DEV-4 | 4 | **D-FinopsStoreArm (A).** #8021's first criterion is narrowed to hub-state, event-log and register paths; the usage-store family is a release follow-up (FU-1) | operator, Stage-4 plan gate |
| DEV-5 | 5 | **Collective Review round 1 rulings.** Scope additions SC-1 (a decision record and its index entry), SC-2 (two configuration-catalog rows), PR-1 here (the two `deploy.sh` event-log reads, in place) and R4 here (the PII guard's anchored read and its env-inputs suite); D-ConfigRoot (D) (the governed arm reads every key through the config root and refuses a config-root sandbox with no XDG base); CD-2 (a set family-wide relocation is refused under the governed arm; one direct-override set per member); CD-3 (a positive, fail-closed run-class record, a reserved contract); CD-4 (run-scoped members require `--repo` once the switch is non-empty); the fix package (FM-1 the check at each consumer's outermost assignment; FM-2 a filesystem walk decides the work-tree refusal; PR-4 S-02 as its own member; FM-4 git's config and hook routes closed in the fixtures; FM-5 and FM-6 as written; the routing card's D-1 to D-6, CD-1, CD-2, FM-1 to FM-6 and PR-2). #8020's write set grows from 4 to 12 surfaces and its body gains four criteria (8 → 12); #8021 gains a fourth criterion | operator, Collective Review round 1; Stage-5 revision 1 |
| DEV-6 | 5 | **Implementation Sequence** re-ordered to the Stage-5 revision-1 order of work (§ Implementation Sequence) | Stage-5 revision 1, Tier 1 |
| DEV-7 | 6 | **File Change Matrix — #8020 rows.** The eight paths SC-1, SC-2, PR-1 and R4 add enter the unconditional set; `core/deploy/deploy.sh` leaves the release-wide non-scope block, rewritten in place with its line count held; `CONDITIONAL:NEW_RESOLVER_FUNCTION` fired and its row is promoted | Collective Review round 1; Stage-5 revision 1 |
| DEV-8 | 6 | **File Change Matrix — unfired conditionals resolved.** `NEW_PATH_TOKEN` did not fire (the switch is not an `operator_instance_*` key and no `[paths]` key is added), so `depersonalization-spec.md` is non-scope; `EVALS_CASCADE_REPOINTED` did not fire (no rename, and the switch-off arm is byte-identical), so `test_instance_path_roundtrip.sh` is non-scope; `NEW_TEST_SCRIPT` did not fire (every arm stays in the resolver test), so the new suite and its allowlist row are non-scope; `FINOPS_ARM_B` did not fire (D-FinopsStoreArm A), so the three usage-extractor scripts are non-scope. `SKILL_VERSION_BUMP` fired (the routing card's D-4: the skill's version bump, restamped at Stage 12) and `core/skills/finops-usage-extractor/SKILL.md` is promoted. `core/deploy/tests/test_lib_instance_path.sh` carries #8021's arms as well | Stage-5 designs on #9204 and #9222 |
| DEV-9 | 5 | **Round-2 D-RepoSource (ii).** The run-scoped release tools pass their own checkout as `--repo` (R1 kept at the call sites); the target-checkout swap becomes a Stage-5 input to the platform-flip card (#8034, FU-5). The decision record's entry-gating item therefore states the platform clause against that card's input, and INT-5 is graded on that input, not on a sentence in the record | operator, Collective Review round 2 |
| DEV-10 | 5 | **Round-2 binding Stage-6 inputs.** FM-B: the containment detector also watches the live designated checkout's ignored `local-state/` and `analysis/`. FM-C: the swallow-idiom lint is a release follow-up for the conformance card (FU-2), and `test_check19_event_log_integrity.sh` joins the decision record's consumer list. FM-D: the decision record gains a gating clause for the PII anchored floor's `HOME` pin (FU-4). FM-E: a missing resolver library is not read as a legitimate empty — that change sits in `release/tools/query-pipeline-event.sh`, #8021's file. FM-F: four wording fixes in frozen interface v2, applied in the resolver header and the decision record. The derived rows D-v1-HomePin, D-v1-WsRoot, D-v1-RepoAlways and D-v1-Token are kept. R-v1-Lines binds Stage 6 and Stage 7 | operator, Collective Review round 2 |
| DEV-11 | 5 | **Size-rubric deviation.** The size rubric reads the resolver card as XL by its second limb (the PII-guard hardening could ship on its own). The operator keeps it at L knowingly: the hardening is two surfaces the operator deliberately kept in this release, and L describes the release's capacity draw honestly | operator, Collective Review round 2 |
| DEV-12 | 6 | **Branch base.** The release branch was cut at `7499df9f`, not at the Stage-4 baseline `8ed5e273`. The window is the merge of `issue-body-is-the-scope-of-record`; of this matrix it touches only `core/ADRs/README.md`, the overlap the Stage-5 design had serialized behind it (that release's index entry now sits after this release's insertion point, so the two do not share a hunk). The release branch did not exist on the remote at Commit 0 (the hub's local branch sat at `8ed5e273`); Commit 0's push creates it, and `7499df9f` descends from `8ed5e273` on its first parent | Stage-6 spoke, recorded determination |
| DEV-13 | 6 | **Stage-6 spec steps not run by this spoke, with reason.** The A1–A2 operator checkpoint is discharged by the Collective Review scope lock, which authorized Engineering; the A2 decomposition container is this plan's Implementation Sequence plus the Stage-6 sub-task, with no new sub-issues created; the `test-run` event is handed to the hub as a payload rather than emitted (AI-002, R13); a full `deploy.sh --check` is not run locally (it appends to the live warn log) and CI runs it | Stage-6 brief; hub controls |
| DEV-14 | 6 | **#8020 commit order.** The resolver suite (Change 8) landed after the decision record and the catalog rows (Changes 9 to 11), not before them, because its CIAC-3 arm requires all eight scanned surfaces to exist; an earlier commit of the suite would have been red at its own head. Content unchanged | Stage-6 spoke, Tier 1 |
| DEV-15 | 6 | **#8020 test-design readings under the revision-1 text.** (a) Round 0's "no-origin same-name clone exits 3" row is re-derived under frozen interface v2's history rule: a same-name clone with no origin and shared root commits is designated (on), and identity that cannot be confirmed from history (a shallow clone) is the row that refuses; (b) the work-tree-refusal rows that assert no git process ran use `--home governed`, which needs no designation, while the embargoed in-tree row and the designation git-error row run real git; (c) the relative-`XDG_DATA_HOME` row runs with the config root unset, because with it set the D-ConfigRoot refusal answers first, as the 8020-D rows assert; (d) the schema check reads the multi-line JSON object the schema file uses; (e) the config-root workspace-root refusal (D-v1-WsRoot) is applied somewhat wider than the frozen text states: it also fires on a no-argument embargoed call with a non-empty switch, and it fires before designation could read "off". Both widenings fail closed and reach no normal path, since `PMO_PLATFORM_CONFIG_ROOT` is set only in sandboxes; the resolver header and the decision record's item 2 now state that scope (DEV-23) | Stage-6 spoke, Tier 1 |
| DEV-16 | 6 | **Agent-side runs a control refused.** `core/deploy/tools/check-operator-toml-schema.sh` is in no form of the script-execution allowlist, so its parity verdict is graded by CI's repo-integrity run; the spoke read the same key-set parity directly (0 template-only, 0 schema-only keys). A full `deploy.sh --self-test` was not run (its writes could not be confirmed sandboxed); CI runs it | Stage-6 spoke, recorded |
| DEV-17 | 6 | **#8021 commit grouping.** The routing card landed in five commits by route class, as the Stage-6 brief groups it, rather than the design's one commit per change: the four code-routed tools; the event-log writer and reader (with FM-E); the DORA and synthesis status checks with the three consumer headers; the skill file and its package pair; the resolver suite. Content unchanged | Stage-6 spoke, Tier 1 |
| DEV-18 | 6 | **#8021 recorded readings of the design text.** (a) The producer's self-test gains the empty config-root folder its Change 3 says to create, with a three-line comment, so its self-test diff is the six T7–T9 prefixes plus those four added lines (P2b, read from `git diff -U0 origin/main` against each tool's self-test region: close-out's four TK lines, the producer's six prefixes and four added lines, one CQ-1 arm and one summary line each in the DORA and synthesis tools, nothing in the other five); no assertion changed. (b) The skill's roll-up sentence says the checkout is needed when *either* `FINOPS_*` override is unset (the design text read "neither … set"): discovery runs whenever one default is needed, so the sentence states the code's condition. (c) The FM-3 hub-state run-key sentinel is not planted: no #8021 arm writes hub state (the close-out, integrity and roll-up arms only read it), so it would have no writer to catch; the nonce is carried by every payload this card writes (the switch-set append and its control, the refusal-row append, the register triple's ids, the roll-up store's session ids), and the resolver card's name scan over live hub state stays. (d) The refusal rows use the invocation whose switch-absent control can exit 0 on fixtures alone: the integrity check's `--version`, the writer's `--dry-run` for its control, and the consumer log planted at the default for the reader's and the three consumers' controls | Stage-6 spoke, Tier 1 |
| DEV-19 | 6 | **#8021 runs a control refused, and what ran instead.** The session's worktree-isolation guard refuses any command that sets `HOME`, so each tool's own `--self-test` ran with the config root at an empty fixture folder, both XDG bases and `TMPDIR` at fixture folders and every direct override unset, `HOME` live — the design's P2a form; the resolver suite, which sets `HOME` itself, is fixture-only end to end. `core/deploy/tests/test_version_stamping.sh`, `core/deploy/tests/test_instance_path_roundtrip.sh` and `core/deploy/tests/test_check19_event_log_integrity.sh` were each tried once by their repository-relative path and refused (BLOCK-DESTRUCTIVE-022: in no allowlisted invocation form); the install-tests job runs all three. The `test-run` event is handed to the hub as a payload, not emitted (AI-002, R13) | Stage-6 spoke, recorded |
| DEV-20 | 6 | **Per-issue rows for #8021's third and fourth criteria.** The two `[DEFERRED …]` method cells became label-presence probes now that the `8021-AC3 switch set` and `8021-CD1 query status` arms have landed, the same form as every other row | Stage-6 spoke, Tier 1 |
| DEV-21 | 6 | **Skill version slot.** `core/skills/finops-usage-extractor/SKILL.md` is authored `version: v5.15`, as the design and brief state, although `v5.15` is already the sibling release's tag on `main`. The Stage-12 claim restamps it and rebuilds the package pair (§ Delivery Strategy · Rollback Strategy); the roll-up stamps `generator_version` from that field, so the store's `meta` follows the restamp with no further edit | Stage-6 spoke, recorded |
| DEV-22 | 6 | **DT iteration 1 — the work-tree refusal anchors or refuses every input (#8020's Stage-7 F-01 and F-02).** The walk assumed an absolute path: a relative per-user override (needles, roster, or a config-root usage-store value such as an unexpanded `~/`) looped forever when it did not exist and came back bare with exit 0 when it did, and an untraversable first existing ancestor fell back to `/` and passed. Now a path that is not absolute is refused (3), an ancestor that cannot be made physical is refused (3), and the ancestor loop refuses if it ever stops making progress, so it ends on every input. The governed working-state override, which skips the walk because working state lives in a repository, is refused (3) when it is not absolute, which meets frozen interface v2's absolute-path return contract. The resolver header (step 8 and the work-tree paragraph) and the decision record (items 6 and 10) state both. `8020-AC6` gains 14 rows, each refusal with its control: the bounded runner's own stop arm; the relative needles, roster and `~/` usage-store cases, run bounded so a hang fails the row; the in-tree relative needles case; the untraversable ancestor with its precondition; and the relative working-state override | Stage-6 spoke, DT↔Engineering iteration 1, Tier 1 |
| DEV-23 | 6 | **DT iteration 1 — the workspace-root refusal's stated scope (#8020's Stage-7 F-03).** The resolver header (§ WHICH REPOSITORY A CALL IS ABOUT) and the decision record's item 2 scoped the D-v1-WsRoot refusal to "a governed working-state no-argument resolution", the FM-F 1 sentence, while the code applies it at every point a no-argument working-state call reads the workspace root: any call that reads a non-empty switch, the embargoed arm included, before designation can read off; and any call under `--home governed` with no `--repo`. Text-only: both surfaces now state the code's scope, and say the per-user no-argument forms do not take it. Four `8020-D` rows (D7) pin the two newly stated cases, each with its control | Stage-6 spoke, DT↔Engineering iteration 1, Tier 1 |
| DEV-24 | 6 | **DT iteration 1 — the embargoed arm's relocation rule, as the interface states it (#8020's Stage-7 F-04).** The decision record's item 6 said a family-wide relocation the member's today arm honors is refused "on the governed arm and on the embargoed arm". Frozen interface v2's step 5, which the code implements, says otherwise for the embargoed arm: it applies no direct override, refuses a set `PMO_INSTANCE_PATH` for every run-scoped member (event-log included, whose today arm does not honor it), and never reads `WORKSPACE_ROOT`. Text-only: item 6 now states step 5's rule; the frozen interface is unchanged. Two `8020-AC4` rows pin it on the no-argument event-log form: `PMO_INSTANCE_PATH` refused, and its control, `WORKSPACE_ROOT` set and the call resolving | Stage-6 spoke, DT↔Engineering iteration 1, Tier 1 |
| DEV-25 | 6 | **DT iteration 1 — #8020's eighth row names its criterion (#8020's Stage-7 F-05).** `release/tools/check-ac-binding.py --fetch` read the AC-8 row UNBOUND: its Expected Result carried no discriminative term of the criterion. The cell now names the criterion's own terms — HOME, the workspace root and both XDG bases pointed at a fixture root, and no file outside that root changing — beside the detector controls it already named; the method cell is unchanged. The binder reads all 16 rows BOUND (verdict BOUND, exit 0) | Stage-6 spoke, DT↔Engineering iteration 1, Tier 1 |
| DEV-26 | 6 | **DT iteration 1 — the dump hashes the three consumers' output (#8021's Stage-7 F-04).** The design's dump contract has each functional case print `out-sha256=` of its stdout ("pinned by token in the suite; hashed in the dump"), but the dump printed only a token for cycle-time, DORA and synthesis and discarded their stderr, so the before/after comparison never saw their full output or their stderr silence. In dump mode their line now carries the token, the hash of the normalized stdout and `stderr=empty` or `stderr=non-empty`; the suite's pinned tokens are unchanged. The normalization (`c8_cnorm`) covers the two wall-clock fields read from the tools' code: DORA's `window_ending` (under the occasions window no other value reads the clock) and synthesis's `Synthesized at:` stamp; cycle-time prints no clock. `CIAC-1` gains 8 rows: each consumer's dump line has the shape; each normalizer meets its field in the raw output; and, with its precondition, a copy whose synthesis prints one more stdout line and whose DORA writes one stderr line keeps the pinned token but changes the dump line | Stage-6 spoke, DT↔Engineering iteration 1, Tier 1 |
| DEV-27 | 6 | **DT iteration 1 — FM-E's missing-library exit is pinned (#8021's Stage-7 F-01).** The query tool's `exit 3` on a missing resolver library was in the code, but no test anywhere in the tree asserted it, so a regression to `exit 1` would have let DORA and synthesis read a missing library as "no events" unseen. `8021-CD1` gains 7 rows on a tree copy with the library removed (its precondition asserted): the query tool exits exactly 3 naming the library; DORA and synthesis each exit 1, with no report, naming the query tool's 3. The mutation control rewrites that exit to 1 in place (its precondition asserted, the file's executable bit kept), and DORA then reports today's empty, `df=null`, and synthesis 0 events — the defect the rows catch | Stage-6 spoke, DT↔Engineering iteration 1, Tier 1 |
| DEV-28 | 6 | **DT iteration 1b — the work-tree refusal follows a symlink to its target (H-01: iteration 1's unmeasured observation, routed by the hub; #8020).** When the walk's first existing entry was not a directory, it took the physical form of the link's own folder and never read the link. So a per-user override that is a symlink outside every tree, pointing at a file inside a work tree, came back with exit 0; measured here, as were a chain of two such links, a cycle of links and a dangling link into a tree. Now the walk follows each link to its final target first (a relative target against the link's own folder) and walks from there, so a dangling link is judged from its target's first existing ancestor. A link that cannot be read, or more than 40 links (a cycle), is refused (3), so the walk still ends on every input. Stdout is the path as given, and only the governed and embargoed arms reach the walk. The resolver header's work-tree paragraph states the link rule. The decision record's item 10 does not yet name links: read literally, its first-existing-ancestor sentence does not decide a dangling link or a cycle, and the edit adding the header's link sentences to it was refused by a session control, so it is routed to the hub. Frozen interface v2's FM-2 is silent on a dangling link: its "any error refuses" covers git errors in designation. So walking a dangling link from its target, and returning one that leads outside every tree, is this spoke's reading of the brief's "follow every link to its final target". `8020-AC6` gains 6 bounded rows and 6 precondition pins: the link to an in-tree file, the two-link chain (its first hop relative) and the cycle are each refused, and so is the dangling link into a tree; the controls, a link to a file outside every tree and a dangling link whose target lies outside, are each returned as given | Stage-6 spoke, DT↔Engineering iteration 1b, Tier 1 |
| DEV-29 | 6 | **DT iteration 3 — the work-tree refusal decides on a normalized path (F-08: Stage 7 Pass 2; #8020).** The walk stripped the path string as written, so two shapes reached a work tree with exit 0, measured here: a `..` after a folder that does not exist yet (a home written as a missing folder, `..` twice, then a folder inside the tree, which a consumer's `mkdir -p` creates inside the tree), and a dangling link whose target carries a `.git` component, which the component screen never read. Now the walk never strips a `.` or `..` as a name. After a folder that exists, the filesystem resolves it (the existing `-e` test and `cd -P`). After a folder that does not exist, or cannot be entered, it is refused (3), in the path or in a link's target. Every link target the walk follows also gets the input's `.git` component screen. Neither of the brief's two literal options was taken. Refusing every `.` or `..` would refuse the required control, a `..` after an existing folder that leads outside every tree, which returns exit 0. A string collapse before the walk would open a new fail-open: a link to a folder inside the tree, then `..`, collapses to the link's own folder but leads into the tree, and today's walk refuses it. The cost is stated: a `.` or `..` after a folder that does not exist is refused even where it would stay outside. Stdout, termination, iteration 1b's link-following and switch-off parity are unchanged, and the resolver header's work-tree paragraph states the rule. The decision record's item 10 is not edited here (it is held for the operator). `8020-AC6` gains 8 bounded rows and 6 precondition pins. Refused: the `..` into the tree; the `..` that would stay outside; the `.`; the dangling link whose target has a `..` after a missing folder; and the dangling link whose target has a `.git` component. Controls: a `..` after an existing folder, through the tree's name and out of every tree, is returned as given; a `..` after a link into the tree is refused by the walk (the case a string collapse would open); and a dangling link whose target has a `.github` component is returned as given | Stage-6 spoke, DT↔Engineering iteration 3, Tier 1 |
| DEV-30 | 6 | **Pre-Stage-9 final fix batch: one red check, two Stage 8 findings and an operator-authorized decision-record edit (#8020, #8021).** (a) The close-out automation smoke job's plan-identity lint refused this file's frontmatter `status: EXECUTING`. The plan-status enum is `ACTIVE`, `CLOSED` or `ABANDONED`, and a plan in flight is `ACTIVE`, so the field now reads `ACTIVE`. The Header table's Status cell is a narrative note, not that field, and is unchanged. (b) #8020's Stage 8 QA-01: two TOML-valid empty spellings of the switch, `''` and `""` with an inline comment, read as non-empty, so every class-resolver call that reads the switch refused. The switch now decides emptiness on its own raw line, the same first match the shared key reader takes, before that reader's quote-stripping. An empty or blank string in either quote style, with or without a trailing comment, is off. Every other value takes the shared reader's result unchanged, and the shared reader is not changed, so every other key reads as before. Two other spellings still fail the entry grammar (exit 3), as before: a non-empty single-quoted value, and a non-empty value with an inline comment. Both fail closed and lie outside this finding. `8020-AC2` gains 9 rows and the entry-grammar loop gains 1. (c) #8021's Stage 8 QA-01: § Change Description → Downstream impact now names the three operator-ruled switch-empty output changes: D-3 with its version-skew branch, FM-6 and FM-E. It no longer says the consumers' loud failure cannot happen. The dated record under § Verification Evidence for #8021 ("the two recorded output deltas stand") is left as it was read. (d) ADR-248 items 9 and 10, under the operator's chat authorization of 2026-11-28; an earlier edit to item 10 had been refused by a session control. Item 10 now states the walk's rules as the resolver implements them (DEV-28, DEV-29): link-following to the final target, the dot-segment refusal, the link-target `.git` screen, and the unreadable-link and cycle refusals. Item 9 now names each deploy-time reader's refusal output: the decision-emission engine prints an `UNRESOLVED` verdict, and Check 19 raises a `path-resolution failure` flag (#8020's Stage 8 QA-02). Status stays Proposed. The Alternatives entry that chose the `UNRESOLVED` verdict stays true and is unchanged. Stage 8's QA-04 (a work tree with no `.git` entry, which the walk cannot see) is not part of this edit | Stage-6 spoke, pre-Stage-9 final fix batch, Tier 1; (d) operator-authorized |
| DEV-31 | 6 | **Pre-Stage-9 re-baseline on main: risk R8 fired (#8020, #8021).** The sibling release `rollups-select-projects-by-portfolio` merged first, with a Stage-12 release-log chore after it, so `origin/main` moved from `7499df9f` to `a490868b`. Main was merged into this branch with a signed merge commit, not a rebase, because the release branch is published. Main changes four files this release also changes: `core/ADRs/README.md`, `core/deploy/deploy.sh`, `core/schemas/platform-config-schema.md` and `docs/platform-config-reference.md`. None conflicted textually, and each keeps both sides: the merged file differs from main by exactly this release's lines, and from this release's previous head by exactly main's. `core/deploy/deploy.sh` now has main's line count, 23588 (23529 before), and this release's 12 lines (Check 19 and the decision-emission gate's event-log reads) are still edited in place, one physical line each. Main also now holds ADR-243 (`portfolio-scoped-selection`), a different record, so this release's decision record moved to the next-free number, ADR-244, through `release/tools/renumber-adr.py --renumber 243 244 --apply`: the rename, 18 citations, the index entry, a Renumber-log line after the sibling's, and the record's provenance note. No `--exclude-path` was needed: the sibling's record is not in this branch's diff, and the tool read the sibling's Renumber-log line as not this branch's. Status stays Proposed. The tool named one site for review, part (d) of DEV-30, and its one token was edited by hand. The dated evidence lines below were renumbered by the tool too, so a line such as "ADR-244 BINDS … contiguous 001..243" records the earlier check under the record's new number. The resolver header, the resolver suite, the two configuration-catalog rows and the placement standard cite the record by slug token or by a number-free glob, so they carry no number and did not change | Stage-6 spoke, pre-Stage-9 re-baseline, Tier 1 |
| DEV-32 | 6 | **Pre-Stage-9 re-sync on main: risk R8 fired again (#8020, #8021).** Five releases merged after the re-baseline, each with its Stage-12 and Stage-13 chores, so `origin/main` moved from `a490868b` to `15d2dcc7`: `fs-boundary-judges-every-listed-verb-operand`, `organization-boundary-founded`, `organization-data-adopts-safely`, `worktree-sessions-reach-in-repo-homes` and `in-repo-home-is-guarded`. Main was merged into this branch with a signed merge commit, not a rebase. Main changes six files this release also changes: `core/ADRs/README.md`, `core/config/operator.toml.template`, `core/deploy/lib-instance-path.sh`, `core/hooks/git-pre-commit-pii.sh`, `core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh` and `core/standards/instance-data-placement-standard.md`. One conflicted textually: the index's Renumber log, where both sides had appended a line after the same row; main's five lines stay as main has them, and this release's line follows them. The other five merged cleanly and were read hunk by hunk against both parents: main's edits there are comment rewordings, placement-standard rows and paragraphs this release does not edit, the sandbox's copy of the in-repo home guard, and the guard's call at the top of the PII hook, which moved the hook's own-folder resolution ahead of it; the anchored read this release hardens still reads that folder after it is set, and none of main's edits touches a line this release edits. Each of the six differs from main by exactly this release's lines and from this release's previous head by exactly main's. `core/deploy/deploy.sh` is not changed by main and keeps main's 23588 lines, with this release's 12 lines edited in place. Main now also holds ADR-244 (`fs-boundary-second-pass-reads-skipped-operands`), ADR-245 and ADR-246, so this release's decision record moved again, to the next-free number ADR-247, through `release/tools/renumber-adr.py --renumber 244 247 --apply`: the rename, 18 citations in this file, the record's title and heading, the index entry's heading and file link, a Renumber-log line after this record's earlier one, and the record's second provenance note. The nine files on main that cite the other ADR-244 were passed as `--exclude-path` and matched no in-scope file, because after the merge they lie outside the branch diff; the index's four lines that name the other record were left alone by the tool's line attribution. Status stays Proposed. The tool named two sites for review: part (d) of DEV-30, whose one token was edited by hand to ADR-247, as at the earlier renumber; and DEV-31, kept as written, because its two ADR-244 tokens record the move from 243 to 244 and what the evidence read after it. The dated evidence lines below were renumbered by the tool again, under DEV-31's convention: the line DEV-31 quotes as "ADR-244 BINDS … contiguous 001..243" now reads "ADR-247 BINDS … contiguous 001..243", and the re-baseline section names the record ADR-247 beside the 001..244 range its checks read then | Stage-6 spoke, pre-Stage-9 re-sync, Tier 1 |
| DEV-33 | 12 | **Stage 12 sync on main after v6.04, v6.05 and v6.06: risk R8 fired again (#8020, #8021).** Under the Stage 9 conditions and the Stage 12 merge order, this release waited for three sibling releases to close Stage 13. Since the pre-Stage-9 re-sync, `origin/main` moved from `15d2dcc7` to `01b25e48` through six merges: v6.05's Stage-12 release-log chore, the Stage-13 close-outs of v6.04 and v6.05, the release `readers-select-by-organization` (v6.06), and v6.06's Stage-12 release-log chore and Stage-13 close-out. Main was merged into this branch with a signed merge commit, not a rebase. Main changes one file this release also changes, `core/ADRs/README.md`, and it conflicted textually in the index's Renumber log, where both sides had appended lines after the same row: main's line stays as main has it, and this release's two lines follow it. `core/deploy/deploy.sh` is not changed by main in this window and keeps main's 23588 lines, with this release's 12 lines edited in place. Main now also holds ADR-247 (`organization-level-rollup`), so this release's decision record moved again, to the next-free number ADR-248, through `release/tools/renumber-adr.py --renumber 247 248 --apply`: the rename, 23 citations in this file, the record's title and heading, the index entry's heading and file link, a Renumber-log line after this record's earlier ones, and the record's third renumber provenance note. The index's 4 tokens that name the other ADR-247 were left alone by the tool's line attribution, and main's 5 files that cite it lie outside the branch diff and are unchanged. The tool named two sites for review: part (d) of DEV-30, whose one token was edited by hand to ADR-248, as at the earlier renumbers; and DEV-32, kept as written, because its ADR-247 tokens record the move from 244 to 247. The dated evidence lines under the pre-Stage-9 re-sync were renumbered by the tool again, under DEV-31's convention. Stage 12's deferred-citation stamp (A.5.7e) then ran on the renumbered tree and resolved six slug tokens. Five cite this release's record and now read ADR-248. The other was already on `origin/main` before this release: the v6.05 release's unstamped citation at line 58 of `core/hooks/git-pre-commit-pii.sh`, which now reads ADR-246; the stamp reached it because this branch changes that file. Its twin at line 32 of `core/hooks/git-pre-commit-homes.sh` is outside this release's file set and was left as found. The same push transcribes the Stage 9 decision (AI-004) and the Stage 12 merge order (AI-007) into § Operator Decisions — rendered, and reconciles § Release follow-ups to the Stage 9 ledger ruling: the heading no longer says every row is filed at Stage 13, a Stage 13 column records each row's disposition, and FU-6 records the ledger row L2 | Stage-12 hub sync, Tier 1 |

## Verification Evidence

### Engineering Commit 0

- **Stamp manifest (step 3b):** `release/tools/claim-version.sh --verify-stamp one-resolver-and-release-tool-routing` — its verdict line is quoted in the Commit 0 message.
- **Plan verifier, Commit-0 families:** `release/tools/verify-release-plan.sh` on this file (no `--emit-events`, so no event-log write; no row declares the deploy check) — the provenance-survival, fcm-delivery and per-issue families; and `--ciac-lint` on this file. Their summary lines are quoted in the Commit 0 message. The per-issue label-presence rows read their floors only once the arms land, so at Commit 0 they are expected to read short; the row set is the binding, not the count.

### #8020 (Stage 6, head `bdd03726`)

Read 2026-11-28 (Saturday, UTC) by the Stage-6 spoke in its session worktree. Every arm ran inside a fixture root; nothing live was written.

- `bash core/deploy/tests/test_lib_instance_path.sh` — 282 PASS, 0 FAIL (bash 3.2.57). Every `8020-*` arm, `CIAC-3` and `CIAC-4` passed, and each sensitivity or mutation control fired.
- `bash core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh` — 46 PASS, 0 FAIL. Against a copy of `origin/main`'s guard: 42 PASS, 4 FAIL, exactly A1, A2, A3 and A4 — the suite's can-fail doctrine, measured.
- `core/deploy/deploy.sh` — 23529 lines, the same as `origin/main`; 12 lines rewritten in place. `python3 core/deploy/tools/build-process-catalog.py anchors resolve --check` — current=486 moved=0 gone=0.
- Template and schema key-set parity, read directly over every section — 0 template-only and 0 schema-only keys (the parity checker script is graded by CI, DEV-16).
- `python3 release/tools/check-adr-numbers.py` — PASS, contiguous 001..243. `renumber-adr.py --detect` — ADR-248 BINDS. `check-adr-durability.py --diff-base origin/main` on ADR-248 — COUNT 0; a planted copy reads 3.
- `renumber-adr.py --stamp` (dry run) — 5 slug tokens across 4 files, all in scope for the Stage-12 stamp.
- ADR index: N/A for `release/ADRs/` — this release adds no record there (ADR-248 is under `core/ADRs/`, whose index is curated).
- `release/tools/verify-release-plan.sh` on this file (no `--emit-events`) — #8020's 12 per-issue rows PASS; CIAC-3 and CIAC-4 PASS; CIAC-1 and CIAC-2 and #8021's two label rows read short until #8021's arms land (expected); fcm-delivery PASS; provenance-survival PASS.

### #8021 (Stage 6, head `75d65939`)

Read 2026-11-28 (Saturday, UTC) by the Stage-6 spoke in its session worktree. Every arm of the resolver suite ran inside its fixture root; each tool's own self-test ran with the config root, both XDG bases and `TMPDIR` at fixture folders and every direct override unset (DEV-19); nothing live was written.

- **Criterion 1 (no listed tool builds or reads a home itself).** `CIAC-2 single resolution site` in `core/deploy/tests/test_lib_instance_path.sh`: (a) 0 leaf lines outside the six declared regions over the nine tools, exactly 1 inside the roll-up's store arm, all six regions found once; (e) 0 override-key reads outside the regions in the four code-routed tools; (b) 0 swallow idioms; (c) each of the eight call sites counted once; (h) all twelve capture lines carry their check; (f) the five key rows FOLLOW. Every scan's planted control fired (a leaf outside the region 1, inside 0, a comment 0; a key read 1; an idiom 1; an unchecked capture 1; an inline register folder reads SPELLS).
- **Criterion 2 (switch unset: no assertion weakened; paths and output byte-identical).** `CIAC-1 switch-off parity`: 75 path rows and the functional cases pass against their literals; the perturbed resolver is missed by all nine tools. The Stage-7 comparison, run here on the merge base `7499df9f` and this head: `--ciac1-dump` byte-identical (92 lines, `cmp` 0); the perturbed head dump differs (`cmp` 1, 60 lines); `--ciac2-follow` reads 5 SPELLS on the base (close-out, integrity and roll-up hub state, the register folder, the roll-up event log) and 0 on the head. Self-tests, each rc 0: close-out (TK-1 at floor 3), integrity (84/84), the register producer (64 assertions), the event-log writer, cycle-time, DORA and synthesis (their CQ-1 arms over 2 and 3 reads), the roll-up, and the estimate and report parity self-tests (SE-1 and SM-1, 6/6 helpers byte-identical). External suites run here: `test_corpus_home_tolerance.sh`, `test_plan_status_terminal_transition.sh` (23/0), `test_verify_release_plan.sh` (645/0); the three named in DEV-19 run in install-tests. The two recorded output deltas stand: the deployed roll-up's exit 2 with no checkout (D-3, pinned by `8021-PR2`) and the store's `meta.generator_version` (FM-6; the roll-up projection excludes `meta`).
- **Criterion 3 (switch set: reads and writes under the fixture's `/local-state/`).** `8021-AC3 switch set`: all nine tools, each row with its switch-absent control, plus the CD-4 row outside every work tree (five tools refuse, the precondition asserted).
- **Criterion 4 (a refused read is not "no events").** `8021-CD1 query status`: the DORA and synthesis tools exit 1 naming the read with no report; with the switch absent and no log they report today's empty; each tool's CQ-1 arm passes, and a mutant with one check deleted fails it.
- **The suite:** `bash core/deploy/tests/test_lib_instance_path.sh` — 491 PASS, 0 FAIL (bash 3.2.57), the resolver card's 282 included; its containment block now covers 259 ledger values, and the switch-set event log carries the run's nonce (the FM-3 sensitivity arm).
- `python3 core/deploy/tools/build-process-catalog.py anchors resolve --check` — current=486 moved=0 gone=0. `bash core/deploy/deploy.sh --check-package-freshness` — 55 rostered packages content-fresh; `--skills-for-paths` over the changed paths names `finops-usage-extractor` only.
- `release/tools/verify-release-plan.sh --stage4-comment <the Stage-4 plan comment>` on this file — 26 PASS, 0 FAIL, 1 SKIP: all 16 per-issue rows and the four CIAC rows pass; FCM-COVERAGE reads SKIP (`fcm-rows-uninterpreted:2`; the two are inferred, not read from the tool, to be the prose-named `release/tools/renumber-adr.py` and `/local-state/`, which carry no intent marker; the matrix itself is unchanged by this card). `--ciac-lint`: declared=4 parsed=4 clean=4 flagged=0. `core/deploy/tools/check-doc-links.py --require-targets` over the two changed markdown files reads 0 broken (its `--self-test` passes 12 fixtures).
- ADR index: N/A — this release adds no record under `release/ADRs/`.

### DT↔Engineering iteration 1 (Stage 6, head `0d80f9c6`)

Read 2026-11-28 (Saturday, UTC) by the Stage-6 spoke in its session worktree, after the fixes DEV-22 to DEV-27 record. Every arm ran inside the resolver suite's fixture root; nothing live was written.

- `bash core/deploy/tests/test_lib_instance_path.sh` — 526 PASS, 0 FAIL (bash 3.2.57): the 491 rows before this iteration and 35 new ones — `8020-AC6` 14, `8020-D` 4, `8020-AC4` 2, `CIAC-1` 8, `8021-CD1` 7. Red first: before the resolver change, the six new `8020-AC6` refusal rows failed (three stopped by the bounded runner, three returned exit 0) and their controls passed.
- `bash core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh` — 46 PASS, 0 FAIL.
- The Stage-7 comparison, re-run on a `git archive` of the merge base `7499df9f` and this head: `--ciac1-dump` byte-identical (92 lines, `cmp` 0), with the three consumers' lines now carrying their stdout hash and stderr flag; a second head dump about a minute later is byte-identical, so the clock normalization holds; the perturbed head dump differs on 60 lines, across all nine tools; `--ciac2-follow` reads 5 SPELLS on the base and 0 on the head.
- `release/tools/check-ac-binding.py --fetch` — all 16 rows BOUND (verdict BOUND, exit 0). `release/tools/verify-release-plan.sh` on this file (no `--emit-events`) — 25 PASS, 0 FAIL, 2 SKIP; `--ciac-lint` clean=4 flagged=0.
- `core/deploy/deploy.sh` is untouched (23529 lines); `build-process-catalog.py anchors resolve --check` — current=486 moved=0 gone=0. `check-adr-durability.py --diff-base origin/main` on ADR-248 — COUNT 0; `check-adr-numbers.py` — PASS, contiguous 001..243. `check-doc-links.py --require-targets` over the two changed markdown files — 0 broken.
- Not changed: #8021's Stage-7 F-03 (Cosmetic, the `domain_practice` label's heading). Moving the label under § Release Class declaration also moves its rationale paragraph and changes row 1 of the Commit-0 Survival Set, so it is not the one-line fix the iteration brief admits; it stays accepted, as Stage 7 recommended.

### DT↔Engineering iteration 1b (Stage 6, head `cf378072`)

Read 2026-11-28 (Saturday, UTC) by the Stage-6 spoke in its session worktree, after the fix DEV-28 records. Every arm ran inside the resolver suite's fixture root; nothing live was written.

- `bash core/deploy/tests/test_lib_instance_path.sh` — 538 PASS, 0 FAIL (bash 3.2.57): the 526 rows before this iteration and 12 new `8020-AC6` ones (6 rows, 6 precondition pins). Red first: against the unchanged resolver at `cd57520f` the suite read 534 PASS, 4 FAIL — exactly the four new refusal rows, each returning exit 0 with the link's own path — and the two controls and six preconditions passed.
- `bash core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh` — 46 PASS, 0 FAIL.
- Switch-off parity, re-run on a `git archive` of the merge base `7499df9f` and of this head: `--ciac1-dump` byte-identical (92 lines, `cmp` 0, both stderr empty); the perturbed head dump differs on 60 lines, across all nine tools (the control).
- `build-process-catalog.py anchors resolve --check` — current=486 moved=0 gone=0. `core/deploy/deploy.sh` and ADR-248 are not in this iteration's diff.
- `release/tools/check-ac-binding.py --fetch` — verdict BOUND, exit 0. `release/tools/verify-release-plan.sh` on this file (no `--emit-events`) — 25 PASS, 0 FAIL, 2 SKIP, the same two SKIPs as iteration 1; `--ciac-lint` clean=4 flagged=0. `check-doc-links.py --require-targets` over this file — 0 broken.

### DT↔Engineering iteration 3 (Stage 6, head `6710c28b`)

Read 2026-11-28 (Saturday, UTC) by the Stage-6 spoke in its session worktree, after the fix DEV-29 records. Every arm ran inside the resolver suite's fixture root; nothing live was written.

- `bash core/deploy/tests/test_lib_instance_path.sh` — 552 PASS, 0 FAIL (bash 3.2.57): the 538 rows before this iteration and 14 new `8020-AC6` ones (8 rows, 6 precondition pins), so `8020-AC6` now reads 57. Red first: with the rows added and the resolver unchanged from `f4457cb7`, the suite read 547 PASS, 5 FAIL — exactly the five new refusal rows, each returning exit 0 with the path as given — and the three controls and six preconditions passed.
- `bash core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh` — 46 PASS, 0 FAIL.
- Switch-off parity, re-run on a `git archive` of the merge base `7499df9f` and of this head: `--ciac1-dump` byte-identical (92 lines, `cmp` 0, both stderr empty); the perturbed head dump differs on 60 lines, across all nine tools (the control).
- `build-process-catalog.py anchors resolve --check` — current=486 moved=0 gone=0. `core/deploy/deploy.sh` and ADR-248 are not in this iteration's diff.
- `release/tools/check-ac-binding.py --fetch` — all 16 rows BOUND (verdict BOUND, exit 0). `release/tools/verify-release-plan.sh` on this file (no `--emit-events`) — 25 PASS, 0 FAIL, 2 SKIP, the same two SKIPs as iteration 1; `--ciac-lint` clean=4 flagged=0. `check-doc-links.py --require-targets` over this file — 0 broken.

### Pre-Stage-9 final fix batch (Stage 6, head `18af49e4`)

Read 2026-11-28 (Saturday, UTC) by the Stage-6 spoke in its session worktree, after the fixes DEV-30 records. Every arm ran inside the resolver suite's fixture root; nothing live was written.

- `/usr/bin/python3 core/deploy/tools/lint_release_corpus.py --check plan-identity` — exit 0. Before the status fix it exited 1 on `PLAN-STATUS-ENUM`, the smoke job's failure.
- `bash core/deploy/tests/test_lib_instance_path.sh` — 562 PASS, 0 FAIL (bash 3.2.57): the 552 rows before this batch and 10 new ones. Those are 8 off-state rows (`''`, `""` with a comment, `""` with a comment naming repositories, and a blank literal string with a comment, two rows each) and two controls (`"widget"` reads on; `"widget#x"` is refused by the entry grammar). Red first: with the rows added and the resolver unchanged, the suite read 554 PASS, 8 FAIL. Exactly the eight off-state rows failed, each exit 3 on the entry grammar, and both controls passed.
- `bash core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh` — 46 PASS, 0 FAIL.
- Switch-off parity, re-run on a `git archive` of the merge base `7499df9f` and of this head: `--ciac1-dump` byte-identical (92 lines, `cmp` 0, all stderr empty); the perturbed head dump differs on 60 lines, across all nine tools (the control).
- The smoke job's steps after the plan-identity lint, which its failure had kept from running on this branch, run here: `test_plan_status_terminal_transition.sh` 23/0; `test_verify_release_plan.sh` 645/0; `test_corpus_walker_parity.py`, `test_av_verify.py`, `test_native_dep_mirror.py` and `test_compute_chain_head_rollup.py` each pass.
- ADR-248: `check-adr-numbers.py` — PASS, contiguous 001..243. `check-adr-durability.py --diff-base origin/main` — COUNT 0; a planted copy reads 3.
- Run after this record was written: `release/tools/check-ac-binding.py --fetch` — all 16 rows BOUND (verdict BOUND, exit 0). `release/tools/verify-release-plan.sh` on this file (no `--emit-events`) — 25 PASS, 0 FAIL, 2 SKIP, the same two SKIPs as iteration 1; `--ciac-lint` clean=4 flagged=0. `check-doc-links.py --require-targets` over this file and ADR-248 — 0 broken (its `--self-test` passes 12 fixtures).

### Pre-Stage-9 re-baseline on main (Stage 6, head `7e65ec1b`)

Read 2026-11-28 (Saturday, UTC) by the Stage-6 spoke in its session worktree, after the merge of `origin/main` at `a490868b` (merge commit `b26bf687`) and the renumber that DEV-31 records. Every arm ran inside a fixture root or on `git archive` extracts in the spoke's run directory. Nothing live was written, the install-regression emit stayed off (`PMO_REGRESSION_EMIT=0`, which the resolver suite sets itself), and neither a full `deploy.sh --check` nor the full local hook runner ran.

- The merge: `core/deploy/deploy.sh` has 23588 lines, main's count. Against `origin/main` it differs by exactly this release's 12 changed lines; against this release's previous head `6015a6c6` it differs by exactly main's changes. `bash -n` passes. `build-process-catalog.py anchors resolve --check` reads current=486 moved=0 gone=0; the same check with one line inserted near the top of the file reads moved=180 (the control). The other three shared files keep both sides' rows, compared the same two ways.
- `bash core/deploy/tests/test_lib_instance_path.sh` on bash 3.2.57 — 562 PASS, 0 FAIL. Its CIAC-3 row "exactly one decision record carries the contract" finds the renamed file.
- `bash core/hooks/tests/git-pre-commit-pii-env-inputs.test.sh` — 46 PASS, 0 FAIL.
- Switch-off parity against the new merge base: `--ciac1-dump` on a `git archive` of `a490868b` and of this head — byte-identical (92 lines, `cmp` 0, all stderr empty). The perturbed head dump differs on 60 lines, across all nine tools (the control).
- ADR-248: `check-adr-numbers.py` — PASS, contiguous 001..244, no duplicates. The same check on the merge commit's tree, before the renumber, fails on a duplicate ADR-243 (the control). `generate-adr-index.py --verify` — COUNT 0. `renumber-adr.py --detect` — ADR-248 BINDS, no DUPLICATE. Two other in-flight branches also hold 244 branch-local; that claim is detection only and never binds. `check-adr-durability.py --diff-base origin/main` on ADR-248 — COUNT 0.
- Skill packages: `build-skill-packages.sh --skills-for-paths` names seven skills for main's changes, and main rebuilt each of those packages itself. For this release's changes it names only `finops-usage-extractor`, whose package this branch already rebuilt. The package-freshness probe itself is left to its CI gate, because it is a `deploy.sh` mode.
- Reference cascade, over this release's 25 changed files: the path-exact name of this record's pre-renumber file occurred 4 times in those files before the renumber and 0 after (this sentence quotes it only by description). Bare `ADR-243` tokens naming this record: 19 before, 0 after. The tokens that remain name the old number on purpose: the record's provenance note (two) and its Renumber-log line. The sibling's Renumber-log line in `core/ADRs/README.md` is unchanged, one before and one after (the specificity arm). DEV-31 and this record name the sibling's ADR-243 and the duplicate the renumber cleared.
- Run after this record was written: `/usr/bin/python3 core/deploy/tools/lint_release_corpus.py --check plan-identity` — exit 0. `release/tools/verify-release-plan.sh` on this file (no `--emit-events`) — 25 PASS, 0 FAIL, 2 SKIP, and the File Change Matrix's declared addition resolves to the ADR-248 path; `--ciac-lint` clean=4 flagged=0. `release/tools/check-ac-binding.py --fetch` — all 16 rows BOUND. `check-doc-links.py --require-targets` over this file, ADR-248 and `core/ADRs/README.md` — 0 broken. The same check on the pre-renumber index, with the record renamed, flags its link to the old file (the control). `check-commit-close-keywords.py --base origin/main --head HEAD` — CLEAN.

### Pre-Stage-9 re-sync on main (Stage 6, head `f1c3a2f9`)

Read 2026-12-05 (Saturday, UTC) by the Stage-6 spoke in its session worktree, after the merge of `origin/main` at `15d2dcc7` (merge commit `bf1ddb4d`) and the renumber that DEV-32 records. Every arm ran inside a fixture root or on `git archive` extracts in the spoke's run directory. Nothing live was written, the install-regression emit stayed off (`PMO_REGRESSION_EMIT=0`), and neither a full `deploy.sh --check` nor the full local hook runner ran.

- The merge: each of the six shared files differs from `origin/main` by exactly this release's lines and from this release's previous head `776d4424` by exactly main's, compared as the signed lines of both diffs. `core/deploy/deploy.sh` has 23588 lines, main's count, and differs from main by exactly this release's 12 lines. `bash -n` passes on the three shell files among the six and on `core/deploy/deploy.sh`. `build-process-catalog.py anchors resolve --check` reads current=486 moved=0 gone=0; the same check with one line inserted near the top of `core/deploy/deploy.sh` reads moved=180 (the control). Against `origin/main` the branch adds no path under the three in-repo homes; against the previous head the same probe lists the home README that main ships (the control).
- `bash core/deploy/tests/test_lib_instance_path.sh` on bash 3.2.57 — 562 PASS, 0 FAIL. Its CIAC-3 row "exactly one decision record carries the contract" finds the renamed file.
- The hook suites, each by its repository-relative path: `git-pre-commit-pii-env-inputs.test.sh` 46 PASS, 0 FAIL, group A's eight rows included, against the merged guard, which now runs the in-repo home guard first; `git-pre-commit-pii.test.sh` 12/0; `git-pre-push-pii.test.sh` 59/0; `git-pre-commit-homes.test.sh` 40/0, its T8022-N7 row (`--tree HEAD` over this checkout) included, with 2458 paths examined.
- Not run here: `core/deploy/tests/test_instance_path_roundtrip.sh` and `core/deploy/tests/test_tree_walk_skips_homes.sh`. Each was refused by the script-execution guard (BLOCK-DESTRUCTIVE-022) in its repository-relative form, because the deployed allowlist holds no form of either. The install-tests job runs the first directly and the second through the install-regression runner.
- Switch-off parity against the new merge base: `--ciac1-dump` on a `git archive` of `15d2dcc7` and of this head — byte-identical (92 lines, `cmp` 0, all stderr empty). The perturbed head dump differs on 60 lines, across all nine tools (the control).
- ADR-248: `check-adr-numbers.py` and its `--self-test` — PASS, contiguous 001..247, no duplicates. The same check on the merge commit's tree, before the renumber, fails on a duplicate ADR-244 (the control). `generate-adr-index.py --verify` — COUNT 0. `renumber-adr.py --detect` — ADR-248 BINDS, no DUPLICATE; `--next-free` on `origin/main` reads 247. `check-adr-durability.py --diff-base origin/main` on ADR-248 — COUNT 0.
- Reference cascade: the path-exact name of this record's pre-renumber file occurred 4 times across the tracked tree before the renumber and 0 after (quoted here only by description). Bare `ADR-244` tokens naming this record, over this release's 25 changed files: 28 before; after it, no citation, and the tokens that remain name the old number on purpose: the record's two provenance notes, its two Renumber-log lines, DEV-31, DEV-32 and this record. Tokens naming main's ADR-244, over the ten tracked files that carried them before the renumber: 29 before and 29 after, the index's four lines among them (the specificity arm). DEV-32 and this record now name it too.
- Skill packages: `build-skill-packages.sh --skills-for-paths` names five skills for main's changes in this window, and main rebuilt each of those packages itself. For this release's changes it still names only `finops-usage-extractor`, whose package this branch already rebuilt; none of main's changes feeds it. The package-freshness probe itself is left to its CI gate, because it is a `deploy.sh` mode.
- Run after this record was written: `/usr/bin/python3 core/deploy/tools/lint_release_corpus.py --check plan-identity` — exit 0. `release/tools/verify-release-plan.sh` on this file (no `--emit-events`) — 26 PASS, 0 FAIL, 1 SKIP over 27 records; main's window changed the verifier itself, and the one SKIP is its provenance-delta row, which has no Stage-4 comment to compare. The File Change Matrix's declared addition resolves to the ADR-248 path. `--ciac-lint` clean=4 flagged=0. `release/tools/check-ac-binding.py --fetch` — all 16 rows BOUND. `check-doc-links.py --require-targets` over this file, ADR-248 and `core/ADRs/README.md` — 0 broken (its `--self-test` passes 12 fixtures). `check-commit-close-keywords.py --base origin/main --head HEAD` — CLEAN over 41 commits.

### Stage 12 sync on main (Stage 12, head `463d270e`)

Read 2026-12-06 (Sunday, UTC) by the hub in this branch's hub worktree, after the merge of `origin/main` at `01b25e48` (merge commit `eaed275e`) and the renumber and stamp that DEV-33 records. Every arm ran inside a fixture root, on `git archive` extracts in the hub's run directory, or in that checkout, read-only except for the anchors control's one inserted line, which `git restore` removed (the tree was clean before and after). Nothing live was written, the install-regression emit stayed off (`PMO_REGRESSION_EMIT=0`), and neither a full `deploy.sh --check` nor the full local hook runner ran.

- The merge: `core/ADRs/README.md` differs from `origin/main` only by this release's 8 added lines (its Renumber-log lines and its index entry) and removes 0. It is the only file both sides changed. `core/deploy/deploy.sh` has 23588 lines, main's count, and differs from main by exactly this release's 12 lines. `bash -n` passes on it and on `core/deploy/lib-instance-path.sh`. `build-process-catalog.py anchors resolve --check` reads current=486 moved=0 gone=0; the same check with one line inserted near the top of `core/deploy/deploy.sh` reads moved=180 (the control). Against `origin/main` the branch adds no path under the three in-repo homes; the same probe over the tracked tree sees three home files (the control).
- `bash core/deploy/tests/test_lib_instance_path.sh` on bash 3.2.57 — 562 PASS, 0 FAIL. Its CIAC-3 row "exactly one decision record carries the contract" finds the renamed file.
- The hook suites, each by its repository-relative path: `git-pre-commit-pii-env-inputs.test.sh` 46 PASS, 0 FAIL; `git-pre-commit-pii.test.sh` 12/0; `git-pre-push-pii.test.sh` 59/0; `git-pre-commit-homes.test.sh` 40/0, its T8022-N7 row (`--tree HEAD` over this checkout) included, with 2466 paths examined.
- `bash core/deploy/tests/test_tree_walk_skips_homes.sh` — 29 PASS, 0 FAIL. Not run here: `core/deploy/tests/test_instance_path_roundtrip.sh`, refused by the script-execution guard (BLOCK-DESTRUCTIVE-022) in its repository-relative form; the install-tests job runs it directly.
- Switch-off parity against the new main: `--ciac1-dump` on a `git archive` of `01b25e48` and of this head — byte-identical (92 lines, `cmp` 0, all stderr empty). The perturbed head dump differs on 60 lines (the control).
- ADR-248: `check-adr-numbers.py` and its `--self-test` — PASS, contiguous 001..248, no duplicates. The same check on the merge commit's tree, before the renumber, fails on a duplicate ADR-247 (the control). `generate-adr-index.py --verify` — COUNT 0. `renumber-adr.py --detect` — ADR-248 BINDS, no DUPLICATE; `--next-free` on `origin/main` reads 248. `check-adr-durability.py --diff-base origin/main` — COUNT 0.
- The deferred citations (A.5.7e), stamped in commit `463d270e` after the renumber: `renumber-adr.py --stamp --apply` resolved six tokens across five files, over 24 in-scope files. Five cite this release's record and now read ADR-248. The other one was already on `origin/main`: line 58 of `core/hooks/git-pre-commit-pii.sh`, which the v6.05 release left unstamped. It is a stamp of a pre-existing token. The stamp covers every line of a file the branch changes, and this branch changes that hook, so the line now reads ADR-246, the record that carries the token's slug. Its twin at line 32 of `core/hooks/git-pre-commit-homes.sh` is outside this release's file set and was left as found. The process-catalog checks (A.5.8a) on the stamped tree exit 0, 0, 1 and 0 (the third is the staleness report, which decides nothing at this step), giving `process-catalog repair = not needed`.
- Reference cascade: the path-exact name of this record's pre-renumber file occurred 4 times across the tracked tree before the renumber and 0 after (quoted here only by description). `ADR-247` tokens in this release's own files outside the index: 31 before and 7 after, and each one left is a history line: the record's provenance notes and DEV-32. The index's 4 tokens naming main's record are untouched, since this release only adds lines there. Tokens naming main's ADR-247, over the 5 files outside the branch diff that cite it on `origin/main`: 18 before and 18 after (the specificity arm).
- Skill packages: `build-skill-packages.sh --skills-for-paths` names eight skills for main's changes in this window, and main rebuilt each of those packages itself. For this release's changes it still names only `finops-usage-extractor`, whose package this branch already rebuilt; none of main's changes feeds it.
- Run after this record was written: `/usr/bin/python3 core/deploy/tools/lint_release_corpus.py --check plan-identity` — exit 0. `release/tools/verify-release-plan.sh` on this file (no `--emit-events`) — 26 PASS, 0 FAIL, 1 SKIP over 27 records; the one SKIP is its provenance-delta row, as at the re-sync. `--ciac-lint` clean=4 flagged=0. `release/tools/check-ac-binding.py --fetch` — all 16 rows BOUND. `check-doc-links.py --require-targets` over this file, ADR-248 and `core/ADRs/README.md` — 0 broken (its `--self-test` passes 12 fixtures). `check-release-links.py --roots core release --files <the same three> --check-anchors --images` — 0 broken; the same invocation on an extract whose index carries one planted broken link reads 1 (the control). `renumber-adr.py --stamp --check` — 0 residual tokens, 0 in link position, over 24 in-scope files. `check-commit-close-keywords.py --base origin/main --head HEAD` — CLEAN over 46 commits.

Later slices append their verification under this heading.

## Change Description

(Authored by the last Stage 6 Engineering spoke per `release/governance/RELEASE_PROTOCOL.md` § Change Description Protocol, once both cards' commits had landed on this branch. Operator-facing, pre-merge.)

### Outcome

`core/deploy/lib-instance-path.sh` now has one resolver per data class — working state per repository, working state install-scoped, and leak-risk — behind a per-repository switch, `operator.toml [adapters] governed_homes`, that ships empty. With the switch empty every resolver returns today's path by today's rungs and runs no git process. The nine release tools that read or write hub state, the pipeline event log or the close-out registers now take those paths from it, each keeping its own override order, so the later cutover of a repository changes one switch value and no tool.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #8020 | The class resolvers, the run-class argument, the designated-main-checkout rule, the work-tree refusal and the shipped-off switch; ADR-248 records the contract; `deploy.sh`'s two event-log reads and the PII guard's anchored read hardened against the new failure contract | DONE |
| #8021 | The close-out tool, the integrity check, the register producer and the usage roll-up route through the resolver; the event-log writer and reader name their repository and the reader passes a refusal through; the DORA and synthesis tools check the query tool's own status; the resolver suite grades all nine tools | DONE |

### Key decisions

Every verdict below is recorded in § Operator Decisions — rendered and § Deviation Log.

- **D-ResolverScope (A):** the resolver card carries the full resolver assignment ADR-231 and the placement standard give it.
- **D-FinopsStoreArm (A):** the usage-store paths are out of this release (follow-up FU-1); only hub-state, event-log and register paths are routed.
- **D-ConfigRoot (D):** the switch and the governed arm read through the config root; today's arm keeps reading the operator's own `operator.toml`.
- **CD-2 / CD-3 / CD-4:** a family-wide relocation is refused, not dropped, on the governed arm; the run-class record is a reserved, fail-closed contract; a run-scoped member names its repository once the switch is non-empty.
- **D-RepoSource (ii):** each run-scoped release tool names its own checkout; the target-checkout swap is a Stage-5 input to the platform-flip card (FU-5).
- **D-1:** the close-out tool's key-read floor moves from 4 to 3 with the population this release shrinks; no assertion is weakened.
- **D-3 / D-4:** a deployed roll-up with no discoverable checkout now exits 2; the usage skill's version is bumped and restamped at the Stage-12 claim.
- **Size:** the resolver card stays L with the rubric deviation recorded (DEV-11).

### Reversibility

**MODERATE — HIGH confidence.** A single-PR revert of the merge commit restores the resolver, the configuration declaration, the hardened consumers and the nine tools. No data moves while the switch is empty, and no new file lands in the out-of-tree container; the claimed version tag is retained and recorded, never deleted.

### Downstream impact

- Five later cards bind to frozen interface v2 through ADR-248: consumer routing (#8025), home provisioning (#8027), migration dual-read (#8030), the leak-risk migration and run-class helper (#8032), and external targets (#8037). The wave-3 conformance card (#8026) may absorb the CIAC-2 scan.
- Three output changes with the switch empty, each an operator ruling: a deployed roll-up that finds no usable platform checkout exits 2 instead of resolving the container default, and so does one whose checkout's resolver library predates the class resolvers (D-3, Collective Review round 1); the roll-up store's `meta.generator_version` follows the skill version (FM-6, round 1); and with the resolver library missing, the query tool exits 3 where it exited 1, so the DORA and synthesis tools exit 1 naming that 3 where they reported today's empty, and cycle-time, which already stopped, names exit 3 instead of 1 (FM-E, the round-2 scope lock). The release note's behavior-change line carries the first.
- The DORA and synthesis tools now fail loudly on an event log the query tool could not read. With the switch empty no path is refused, so on an install whose resolver library is present their output is unchanged; a missing library is the one switch-empty case that reaches that failure (FM-E, above).
- At Stage 12: the schema `since` value, the usage skill's `version:` and its package pair are restamped to the claimed version (`v5.15` is already a sibling's tag), and ADR-248's slug tokens are stamped.
- Carried forward: FU-1 to FU-5 in § Release follow-ups.
- No repository is listed in the switch by this release; each repository's entry is added by its own cutover change.

### Cross-references

- Release plan: this file, top section.
- Milestone: `one-resolver-and-release-tool-routing` (milestone 451).
- Decision record: `core/ADRs/ADR-248-class-homes-switch-and-designation.md`.
- User-facing release notes: authored at Stage 13 Close per the release-notes standard.
