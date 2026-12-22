---
title: Release Plan — needle-pass-refuses-an-empty-needle-file (Check 25 reports its operator-and-coworker needle pass as not evaluated when the needle list holds no needles)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (bump-class patch on the latest shipped release at the claim; the concrete number binds only at the Stage-12 atomic claim)
milestone: needle-pass-refuses-an-empty-needle-file
release_class: hotfix
reversibility: CHEAP / Confidence HIGH — one script gains two hoisted helpers, one self-test group and three marked verdict lines; one catalog row and the catalog's line anchors follow. A single-PR revert restores the silent skip; nothing is migrated and no operator data is touched.
---
# Release Plan: needle-pass-refuses-an-empty-needle-file — Check 25 refuses an empty needle list

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | patch — the durable determination. The concrete number binds only at the Stage-12 atomic claim (ADR-092). Patch base: the latest shipped release at the claim. |
| **Date Created** | 2026-12-21 (Monday) |
| **Release Manager** | Agent-assisted |
| **Status** | Approved — Stage 4 plan gate, 2026-12-22 (Tuesday) UTC |
| **Branch** | release/needle-pass-refuses-an-empty-needle-file |
| **PR** | #9809 |
| **Milestone** | needle-pass-refuses-an-empty-needle-file |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-21, domain: software }`

**Baseline SHA (Stage 4):** `25f17a8807750bbad1b14b74794ef892771c6571` (`origin/main`, fetched 2026-12-22T02:51Z, Tuesday UTC / Monday 2026-12-21 local). [SOURCE: `git rev-parse origin/main`]

**Release class:** `hotfix` — Light engagement, Light Stage 9 review, Stage 5 bias SKIP-where-trivial, outcome window immediate. [RECOMMENDED; evidence in § Operator Decisions]

**Topology:** D-C SINGLE — one branch, one pull request, one merge. **Concurrency posture:** P0 fully serial.

### Release Outcome Statement

**AFTER** — Check 25's operator-and-coworker needle pass refuses an empty needle file instead of passing silently: a readable list holding zero needles produces one not-evaluated line that names the needle count, and every verdict line of that run says the pass did not run.

**BEFORE** — the pass is skipped silently when its file holds no needles, so the check reads as passing while it checks nothing.

**Success Indicator** — `bash core/deploy/deploy.sh --self-test` passes with group NP present, and group NP fails when the zero-needle branch is removed.

**Limb owners** — #8467 owns every limb.

## Scope

### Issues Included

| # | Issue | Title | Priority | Category | Labels |
|---|-------|-------|----------|----------|--------|
| 1 | #8467 | Check 25's operator and coworker needle pass is skipped silently when the needle file holds no needles | P2 (the card's Severity field) | bug | bug, type:bug, cluster: security, size:S, status: bundled, project:platform-quality |

### Dependency Graph

One card, so the graph is one root. [SOURCE: native dependency read of #8467 — blockedBy 0, blocking 0, sub-issues 0; the same query resolved the card's parent epic, which shows the query reads]

#### Topologically Sorted Sequence

| Position | Issue | Priority | Status | Dependencies (in-release) | Edge Type |
|---|---|---|---|---|---|
| 1 | #8467 | P2 | bundled | (none — root) | — |

#### Artifact Relationship Graph

| Source | Type | Target | Direction | Derived from |
|---|---|---|---|---|
| #8467 | DEPENDS_ON | core/deploy/deploy.sh | #8467 → file | File Change Matrix (edit) |

#### Mermaid Visualization

```mermaid
graph TD
  A["#8467 needle pass refuses an empty list"]
```

#### Tie-Breaker Trace

N/A — enumerated over the one card in the bundle; no tie exists to break.

### File Change Matrix

```
release/releases/plans/needle-pass-refuses-an-empty-needle-file_RELEASE_PLAN.md  ADD  (Commit 0)
core/deploy/deploy.sh  EDIT  (#8467)
core/process-catalog/engineering-harness/check-corpus-conventions.md  EDIT  (#8467; the Check 25 row, plus re-resolved anchors)
core/standards/gate-efficacy-standard.md  EDIT  (#8467; one gate-coverage register row and one Version History row)
core/deploy/tests/test_warn_log_json_escape.sh  EDIT  (#8467; three pinned call-site counts and the comment that lists the sites; added at Stage 7)
# ── mechanical: line anchors into deploy.sh that move when lines are added above them (`anchors resolve --write`) ──
core/process-catalog/engineering-harness/check-backlog-hygiene.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/check-control-layer-registries.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/check-deployed-skill-parity.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/check-orchestration-surfaces.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/check-public-surface-hygiene.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/check-release-corpus-integrity.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/check-skill-corpus-integrity.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/check-workspace-config-surfaces.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/flip-gate-to-enforce.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/graduate-gate-modes.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/report-platform-health.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/review-warn-log-drains.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/run-check-probes.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/run-check-suite.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/run-required-subset.md  EDIT  (#8467; anchors only)
core/process-catalog/engineering-harness/run-single-check-probe.md  EDIT  (#8467; anchors only)
# ── generated catalog output: the `build` step rewrites these only if the row edit changes them ──
core/process-catalog/views/*.md  EDIT  CONDITIONAL:CATALOG-REGEN
core/process-catalog/INDEX.md  EDIT  CONDITIONAL:CATALOG-REGEN
core/process-catalog/graph.json  EDIT  CONDITIONAL:CATALOG-REGEN
```

The sixteen anchor-only rows are the catalog pages that cite `deploy.sh` at a line below where the two helpers land (beside `_population_report`). [SOURCE: a python count over the catalog at the baseline — 193 line anchors into `deploy.sh` on 21 pages, 17 pages with an anchor past that point; control: the Check 25 page reads 12] The tool decides the final set; a page it does not rewrite is not a defect. Three of those pages (`flip-gate-to-enforce.md`, `graduate-gate-modes.md`, `review-warn-log-drains.md`) also cite `core/standards/gate-efficacy-standard.md` by line, 13 anchors in all, and the ones below the register move when the register row is added; the same write re-resolves them and no further page joins the matrix. [SOURCE: a python count over the catalog at the baseline; control: the same count finds the 193 `deploy.sh` anchors]

#### Read-only inputs

```
core/deploy/tests/test_generate_protection_needles.py  READ  (arm P-D asserts two substrings of deploy.sh; they must survive)
core/deploy/lib-instance-path.sh  READ  (the needle-list resolver)
core/disciplines/review-discipline-principles.md  READ  (the measurement-state rider)
.github/workflows/decision-emission.yml  READ  (runs the self-test on every pull request)
core/process-catalog/definitions/controls-register.tsv  READ  (row C-145 carries no line anchor and no verdict list)
```

#### Release-wide explicit non-scope

```
core/deploy/tests/test_generate_protection_needles.py  NOT EDITED  (two in-flight cards edit it; this release adds no arm there)
core/deploy/generate-protection-needles.py  NOT EDITED  (the two thread leftovers are follow-ups)
core/hooks/git-pre-commit-pii.sh  NOT EDITED  (a second reader of the needle list; follow-up)
core/hooks/block-scope-segregation.sh  NOT EDITED  (a third reader of the needle list; follow-up)
core/process-catalog/definitions/controls-register.tsv  NOT EDITED
```

### File Contention Map

No file contention detected inside the release: one card. Cross-release contention is in § Cross-PR Overlap Audit.

**Parse-quality:** 1 issue parsed cleanly · 0 deferred · 0 parse-failed.

### Cross-Milestone Dependency Validation

#### G3-07 Status

PASS — #8467 has no native blocked-by edge. [SOURCE: native dependency read; control as in § Dependency Graph]

#### Violations

None — enumerated over the card's native blocked-by edges (0) and its body Dependencies field.

#### Resolved Edges (B is Done)

None — enumerated over the same set.

#### Registered Exceptions

One stale sequencing sentence, not an edge: the milestone description says "rebase over ms381". That milestone (`deploy-decomposes-per-check`) has 5 open cards, 0 done and no branch. [SOURCE: milestone 381 read; `git ls-remote --heads origin` lists 3 heads, none of them its] This release goes first and that milestone rebases over it. [RECOMMENDED — a Tier 1 [ADJUST] to the milestone description, for the hub]

One inbound body-only edge: #9763 names this card as its predecessor for its Check 25 edit, with no native edge. [SOURCE: #9763 body; native read blockedBy 0] It is unmilestoned, so nothing waits on it here.

### Bundle Refresh State

Mode R briefing consumed as current — see § Phase A0 Results.

### Exclusions

Items explicitly NOT in this release and why:
- The DC3 project-key pass has the same silent skip on an absent or empty file, by a choice its own comment documents. Recorded as a Stage 13 sweep finding; not added to scope.
- A needle list that counts a needle and can never match (CRLF endings, a byte-order mark, UTF-16, a NUL byte, a byte-order mark before a comment). Out: the second criterion says a list with at least one needle behaves as today. Detail and disposition in § Risk Register row 4.
- The unreadable-list state gains the verdict-line marker only; its WARN text and its lack of a warn-log row are unchanged.
- Thread leftover 1 (operator identity excluded from the generated list) and leftover 2 (a collision test of generated needles against the tracked corpus). Dispositions in § Follow-ups.
- The combined "allowlist, needle source and class set" record #7892 asks three cards to state together. This release supplies the needle-source limb only; the other two cards are unmilestoned.

## Implementation Sequence

Stage 5 is skipped (§ Stage Applicability Matrix), so this section is the engineering input.

### Issue #8467: Check 25's operator and coworker needle pass is skipped silently when the needle file holds no needles

**Change Specification:**
- **Files modified:** `core/deploy/deploy.sh`; `core/process-catalog/engineering-harness/check-corpus-conventions.md`; `core/standards/gate-efficacy-standard.md`; the anchor-only catalog pages; any generated catalog file the build rewrites.
- **Change description:**
  1. **Hoist, byte-for-byte.** Move Check 25's DC1 needle pass (the strip line, its guard and the fixed-string match loop) out of `cmd_check` into a top-level helper `_c25_needle_pass`, placed beside `_population_report`. Move Check 25's verdict tail (the OK, FAIL and WARN lines and the ten-line excerpt) into a top-level helper `_c25_report <mode>`. Both read and write the caller's `c23_*` variables by those names. The OK line and the DC1 FAIL line move verbatim. The DC2-DC6 line cannot: today it goes through `flag_warn_or_issue`, which is defined inside `cmd_check` and does not exist when the self-test runs. So the caller resolves the check's mode and hands it in, and the helper prints what `flag_warn_or_issue` prints for a check with no graduation clause: under `enforce` a FAIL line and one issue; under `warn` a WARN line ending `(warn-mode)` and one warn-log row; under any other mode nothing, as today. This is the form `_c82_report` already uses for the same constraint. [SOURCE: `core/deploy/deploy.sh`, the header comment of `_c82_report`] The strip line keeps the variable name `c23_needles`, and the match keeps `/usr/bin/grep -nFf`, because arm P-D of `core/deploy/tests/test_generate_protection_needles.py` asserts both as substrings of `deploy.sh`. This follows the hoisted-verdict-tail convention the file already uses (`_c47_report`, `_c82_report`, `_pc_report`), which exists so a self-test group can drive the real code.
  2. **Add self-test group NP** at the tail of `cmd_self_test`, in the pattern of group DP: a `declare -F` guard, a `mktemp -d` sandbox, `local WARN_LOG` and `local ISSUES`, output captured by redirect, the shared `_dp_count` / `_dp_line` / `_dp_fail` helpers, and one summary echo line. Arms are listed below. Commit this with step 1 and before step 3, so the group is red on unchanged behaviour.
  3. **The fix.** In `_c25_needle_pass`, classify the needle list into three states and set one variable, `C25_NEEDLE_MARKER`:
     - **at least one needle** — no new line, no marker, the match loop runs as today.
     - **readable, zero needles** — exactly one `flag_not_evaluated "universal-vs-localized-context"` emit whose detail carries `status=degraded`, the phrase `needles=0`, the list's path, a statement that the generic patterns were still scanned, and the clause `this is not a clean result`. The marker is set.
     - **unreadable** — no new emit (the existing WARN, text untouched, is that state's one finding). The marker is set.
     - When the declared population is not-run (`c23_proceed` is 0), the helper emits nothing and sets no marker: the population's terminal not-evaluated line already withholds the whole check.
  4. **Mark every verdict line.** In `_c25_report`, the OK line, the DC1 FAIL line and the DC2-DC6 WARN message each end `${POP_MARKER:-}${C25_NEEDLE_MARKER:-}`. The marker reads ` [DEGRADED — the DC1 operator/coworker needle pass did not run (see NOT-EVAL or WARN above); this verdict covers the generic patterns only; this is not a clean result]`, the form two sibling checks already print.
  5. **Catalog.** In the Check 25 row of `check-corpus-conventions.md`, add `NOT-EVAL` to the verdict-line list and name the two helpers in place of "inline bash" for the parts that moved. Then run `python3 core/deploy/tools/build-process-catalog.py anchors resolve --write` and `python3 core/deploy/tools/build-process-catalog.py build`, commit any generated file the build rewrites, and confirm `anchors resolve --check` and `build --check` both pass.
  6. **Register.** In `core/standards/gate-efficacy-standard.md`, add one gate-coverage register row beside the population row that names Check 25, and one Version History row. The register's rule is that a release touching a gate adds or updates that gate's row. [SOURCE: that standard § Coverage gap] The row states the invariant (a readable needle list with zero needles is reported not evaluated and marks every verdict line), the gate (Check 25 through `_c25_needle_pass` and `_c25_report`, with `runner-def: core/deploy/deploy.sh::_c25_needle_pass`), the runners (the deploy check, and self-test group NP, CI-run), the posture (advisory, deploy-time-only, as the population row reads) and the falsification test (remove the zero-needle branch and NP-3 fails). The row carries no issue number and no link.
- **Design decisions, each settled by an existing rule:**
  - *Marker, not withhold.* The generic DC1-DC4 + DC6 scans did run, so the check is a partial measurement. The state table in `core/standards/gate-efficacy-standard.md` § Population shortfall gives a partial measurement one not-evaluated emit plus an inline DEGRADED marker on each verdict line, and reserves withholding the clean token for an examined population of zero. [SOURCE] On the live tree Check 25 prints the WARN verdict, never the OK line, so marking only the OK line would change nothing an operator sees. [SOURCE: the Stage 4 runs in § Phase A0 Results]
  - *Population also degraded.* Two emits, one per unmeasured input. The population emit must name every zero-yield root "and nothing else" (same table), so the needle cause cannot fold into it; PV-7c forbids one finding per item, not one per cause. Both markers print. [SOURCE: `review-discipline-principles.md` § 8 PV-7c] No consumer counts `evaluated:false` rows per check. [SOURCE: a search of `core/deploy`, `release/tools` and `.github` outside test suites found one writer and no reader; control: the same search finds the writer]
  - *Unreadable list.* Same consequence as zero needles (the pass did not run), so it gets the same verdict-line marker. It keeps its one existing finding; a second emit would be two findings for one cause.
- **Group NP arms:**

| Arm | Fixture | Must observe |
|---|---|---|
| NP-0 | — | both helpers are defined |
| NP-1 (control) | a list with one synthetic needle; a scanned file that contains it | one DC1 finding naming the file and line; no NOT-EVAL line; no `[DEGRADED`; no warn-log row; the FAIL line prints without the needle marker and `ISSUES` rises by one |
| NP-2 | the same list; a scanned file that does not contain it | zero findings; no NOT-EVAL line; the OK line prints without the needle marker |
| NP-3 | a list of comments and blank lines only | exactly one `NOT-EVAL: universal-vs-localized-context` line carrying `needles=0` and `this is not a clean result`; exactly one `evaluated:false` row; `ISSUES` unchanged by the helper; the OK line carries `[DEGRADED` |
| NP-4 | the NP-3 list, with generic DC1 and DC2 findings handed to the tail, mode `warn`, then mode `enforce` | under `warn`: the FAIL line and the WARN line both carry the needle marker, the WARN line starts `  WARN:  universal-vs-localized-context — ` and ends `(warn-mode)`, and one warn-log row is written. Under `enforce`: the DC2-DC6 message is a FAIL line carrying the marker |
| NP-5 | a list path that does not exist | no NOT-EVAL line from the helper; the verdict line carries the needle marker |
| NP-6 | the NP-3 list, with a degraded population marker already set | the verdict line carries both markers; the helper emits exactly one NOT-EVAL line |
| NP-7 | the NP-3 list, with the population not-run | the helper emits nothing; no OK line prints |

- **Red, then green.** The baseline carries no group NP, so "red on the baseline" is shown one commit later: Commit 1 moves the code without changing behaviour and adds the group, and on it NP-3 to NP-6 fail while NP-0, NP-1, NP-2 and NP-7 pass. Commit 2 adds step 3 and step 4 and the group passes. Stage 7 adds the mutation: remove the zero-needle branch and NP-3 fails while NP-1 and NP-2 still pass.
- **Acceptance criteria:** the card's three, verbatim, mapped in § Verification Plan.
- **Estimated complexity:** Low.
- **Dependencies:** None.

**How CI runs the arm.** `.github/workflows/decision-emission.yml` runs `bash core/deploy/deploy.sh --self-test`, every assertion group, on each pull request, on an ubuntu runner. [SOURCE: the workflow's self-test step] That run uses GNU grep; the local Stage 7 run uses BSD grep, so both greps execute the arm.

**Never run locally:** `core/deploy/tests/run-install-regression.sh`, or any sandboxed install or update. They overwrite the operator's live install.

### Agent-Editability Read

**Derivation** — controls read at commit `25f17a880`:
- Tier-0 floor: `core/hooks/block-autonomy-ceiling.sh` — every `case` block whose arms invoke `always_block "BLOCK-AUTONOMY-001"`: 2 block(s) observed. Block 1 arms, anchored at the primary checkout root: `/CLAUDE.md`, `/projects/CLAUDE.md`, `/pmo-platform/CLAUDE.md`, `/pmo-platform/*/CLAUDE.md`, `/pmo-platform/OPERATIONS.md`, `/pmo-platform/*/OPERATIONS.md`, `/pmo-platform/RELEASE_PROTOCOL.md`, `/pmo-platform/*/RELEASE_PROTOCOL.md`, `/.claude/settings.json`, `/.claude/hooks/*`, `/.claude/rules/*`. Block 2 (repository membership): `*/CLAUDE.md|*/OPERATIONS.md|*/RELEASE_PROTOCOL.md`.
- Sanctioned-session gate: `core/hooks/block-skill-direct-edit.sh` — `SKILL_SCOPE_RE` = `(^|/)(operations|release|core|pmo-platform)/skills/[^/]+/(SKILL\.md|references?/.+\.md)$`; arming key = `skill_discipline_migrated_v10_2: true`; exemption list — `undetermined` (not read; conjunct 1 is false for every row, so it decides nothing).

| Card | Write-set path | Tier-0 ∩ | Skill-gate ∩ | Path class | Card class | Execution path |
|------|----------------|----------|--------------|-----------|-----------|----------------|
| #8467 | core/deploy/deploy.sh | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #8467 | core/process-catalog/engineering-harness/*.md (17 pages) | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #8467 | core/standards/gate-efficacy-standard.md | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #8467 | core/process-catalog/views/*.md, INDEX.md, graph.json (generated, conditional) | no | no (conjunct 1 false) | unconstrained | unconstrained | ordinary Engineering spoke |
| #8467 | release/releases/plans/needle-pass-refuses-an-empty-needle-file_RELEASE_PLAN.md | no | no (conjunct 1 false) | unconstrained | unconstrained | the hub, as Commit 0 |

## Stage Applicability Matrix

| Issue | T1 | T2 | T3 | T4 | T5 | T6 | Verdict | Rationale |
|---|---|---|---|---|---|---|---|---|
| #8467 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | SKIP | T1: no new file besides this plan; the arm lives in `deploy.sh`. T2: no skill path. T3: the card body carries none of the flag phrases (python scan of the body: 0 of 12 patterns; control: "Affected Files" reads 1); no schema, contract or identifier is chosen. T4: marker-versus-withhold, the two-cause case and the unreadable state are each decided by a standing rule cited in § Implementation Sequence, so no open trade-off remains. T5: zero governance files. T6: blast radius is one script plus mechanical anchors, enumerated in the File Change Matrix. |

| Stage | Runs? | Why |
|---|---|---|
| 5 Solutioning | **SKIP** — compressed into § Implementation Sequence | zero triggers fire (`planning-solutioning-handoff.md` § 5); `hotfix` bias is SKIP-where-trivial |
| 5 Phase A6.5 adversarial design review | does not apply | it reviews a Stage 5 spoke's output, and no Stage 5 spoke runs |
| Collective Review | does not fire | it needs two or more cards with Solutioning active |
| 6 Engineering | runs — one spoke, two commits | the hub lands Commit 0 (this plan); the spoke lands Commit 1 hoist plus group NP (red) and Commit 2 fix, catalog and register row (green) |
| 7 Dev Testing | **runs for real** — one spoke | the self-test on Commit 1 and on the head, the mutation, the P-D suite, the catalog checks, the plan verifier |
| 8 QA Testing | **runs for real** — one spoke | an independent read of the three criteria against the diff and the CI run |
| 9 Plan Review | runs — Light | hotfix posture: defect fixed, regression-clean, rollback feasible |
| 10 Dry Run · 11 Snapshot | compressed into 9 | git-native release; the pull request diff is the dry run and git history is the snapshot |
| 12 Execute | runs | merge, patch claim, deploy |
| 13 Close | runs | close-out plus the follow-up sweep in § Follow-ups |

**Where the SKIP could be wrong.** T4 reads ✗ because each choice is decided by a standing rule, but three of those readings are this plan's own: that the standard's partial-measurement row covers a list input as it covers a file root; that the population emit's "and nothing else" wording means two emits when both inputs are unmeasured; and that the `_c82_report` form is the precedent for the report helper. [INFERRED] If the operator wants a different verdict-line behaviour than those readings give, T4 fires and Stage 5 runs.

## Risk Register

| # | Risk | Likelihood | Impact | Mitigation | Owner |
|---|------|-----------|--------|-----------|-------|
| 1 | Moving live code in a security check changes what it matches | Low | High | The needle pass, the OK line and the DC1 FAIL line move byte-for-byte; the DC2-DC6 line is re-expressed in the helper, and NP-4 pins its text in both modes; NP-1 proves a real needle still raises a DC1 finding through the moved loop; arm P-D still finds both substrings; Stage 7 runs the P-D suite | Engineering spoke |
| 2 | Group NP passes without discriminating | Low | High | Commit 1 must show NP-3 to NP-6 red with NP-1 and NP-2 green; Stage 7 repeats it by mutation | Dev Testing spoke |
| 3 | The catalog's citation gate fails because line anchors moved | High if skipped | Low | `anchors resolve --write` in Commit 2; `anchors resolve --check` and `build --check` are Stage 7 rows; the baseline reads 487 current, 0 moved | Engineering spoke |
| 4 | A list that counts a needle but can never match still reads as evaluated | Low | Medium | Out of scope by the second criterion. Measured on BSD grep with synthetic fixtures: CRLF, a byte-order mark, UTF-16, a NUL byte, and a byte-order mark before a comment each count one needle and match nothing; control: an LF list matches. Not measured on GNU grep. The sanctioned writer emits UTF-8 with LF and no byte-order mark, so these arise only from a hand edit. Recorded as a Stage 13 sweep finding | Close spoke |
| 5 | An in-flight release edits `deploy.sh` and merges first | Medium | Low | See § Cross-PR Overlap Audit; the second merger re-resolves anchors and re-reads the `cmd_self_test` tail | Hub |
| 6 | The new marker makes an operator's existing run look newly degraded | Medium | Low | That is the fix. It appears only when the pass did not run, and it raises no failure count: `flag_not_evaluated` has no mode branch and no counter | — |

## Delivery Strategy

| Aspect | Decision |
|--------|---------|
| **Implementation approach** | Sequential — one card |
| **Commit strategy** | Commit 0 (this plan, landed by the hub) · Commit 1 (hoist plus group NP, red) · Commit 2 (fix, catalog row, anchors, register row, green). Push after Commit 2 so CI grades the head |
| **Review approach** | Single PR for entire release |
| **Deployment mechanism** | Git merge, then `deploy.sh --deploy`; no skill package changes |
| **Stacked-base cleanup posture** | N/A — enumerated over the release's one branch; no stacked base |

## Cross-PR Overlap Audit

### Baseline SHA

`25f17a8807750bbad1b14b74794ef892771c6571`

### In-Flight Release Roster

| Release | Branch state | Touches `deploy.sh`? | Overlap with this release |
|---|---|---|---|
| `cross-organization-writes-are-caught` (milestone 460) | local release branch at the baseline, 0 commits ahead; no remote branch; no pull request | yes — #9290 (the Check 60 set and the hook publish rows) and #9291 (a new Check 86), per its Stage 4 plan | No Check 25 hunk. Two predictable touch points: the tail of `cmd_self_test` if #9291 adds a group, and the catalog line anchors. It also edits `core/deploy/tests/test_generate_protection_needles.py`, which this release only reads. It also edits `core/standards/gate-efficacy-standard.md` and regenerates catalog output (`graph.json` and views), per its Stage 4 plan; this release adds one register row and one Version History row to that standard, so the two releases meet there too |
| `context-surfaces-scope-by-organization` (milestone 462) | the same: at the baseline, 0 ahead, no remote, no pull request | yes — #9300, one line in a map, per its Stage 4 plan | No Check 25 hunk; catalog anchors, and one conditional regenerated catalog view |
| `deploy-decomposes-per-check` (milestone 381) | no branch; 0 of 5 done | would restructure the file | Not started. This release goes first |

Open pull requests: 0. [SOURCE: `gh pr list --state open` → 0; control: the merged list returns rows] Remote heads: 3 (`main` and two unrelated). None visible means none pushed, not none planned: both in-flight plans declare `deploy.sh` edits, read from their Stage 4 comments.

**Sequencing.** Whichever release merges second re-runs `anchors resolve --write` and the catalog `build`, re-reads the `cmd_self_test` tail, and re-syncs the tail of the standard's Version History table, where each release appends a row. This release is the smallest, so it should merge first. [RECOMMENDED]

## Verification Plan

### Per-Issue Verification

The verifier runs single read commands only and reads the comparator from the method cell, so each row is a proxy bound to an arm of group NP. Behavioural proof is the Stage 7 self-test run and the CI self-test step, listed under Release-Level Verification. All three rows read FAIL on the baseline, which is the red reading; the tool rows below read UNRUNNABLE in the verifier by design and are run by Stage 7.

| Issue | AC | Verification Method | Expected Result |
|-------|----|-------------------|----------------|
| #8467 | AC-1 | `grep -c -F 'NP-3 ' core/deploy/deploy.sh` at least 1 — arm NP-3 is the criterion's own run: a readable needle file with zero needles makes Check 25 report its DC1 operator/coworker pass as not evaluated, naming the needle count | at least 1. It reads 0 on `25f17a880`; control, same instrument and file: the string `DP-3 ` is present there |
| #8467 | AC-2 | `grep -c -F 'NP-1 ' core/deploy/deploy.sh` at least 1 — arms NP-1 and NP-2: a needle file with at least one needle runs the pass as today, with no new WARN | at least 1. It reads 0 on `25f17a880`; control as AC-1 |
| #8467 | AC-3 | `grep -c -F '_c25_needle_pass' core/deploy/deploy.sh` at least 3 — the regression arm, group NP, drives this helper; the arm fails against the current code and passes after the fix | at least 3: the definition, the call in Check 25 and the group's guard. It reads 0 on `25f17a880`; control as AC-1 |

`ac_baseline: { #8467: 3, read_at: 25f17a8807750bbad1b14b74794ef892771c6571 }`

### Release-Level Verification

| Check | Method | Expected |
|---|---|---|
| Red on unchanged behaviour | Stage 7: `bash core/deploy/deploy.sh --self-test` on Commit 1 | FAIL, naming NP-3, NP-4, NP-5 and NP-6 and no other arm |
| Green on the head | [DEFERRED — Stage 7 runs the self-test on the head, and the CI self-test step runs it on the pull request] | PASS, with the group NP summary line |
| Falsification | [DEFERRED — Stage 7 removes the zero-needle branch in a scratch copy of the head and re-runs the self-test] | NP-3 fails; NP-1 and NP-2 pass |
| P-D substrings survive | `python3 core/deploy/tests/test_generate_protection_needles.py` | passes, arm P-D included |
| The P-D suite is untouched | `git diff --name-only origin/main...HEAD -- core/deploy/tests/test_generate_protection_needles.py` expect 0 | 0 lines. Control: the same command on `-- core/deploy/deploy.sh` reads 1 |
| Catalog citations | `python3 core/deploy/tools/build-process-catalog.py anchors resolve --check` | status=pass, moved=0, gone=0 |
| Catalog generated output | `python3 core/deploy/tools/build-process-catalog.py build --check` | status=pass, differing=0 |
| Live read | [DEFERRED — Stage 13: the close spoke runs the full deploy check once, after the deploy. It needs the operator's real install and list, and it writes to the live warn log, so Stages 6 to 8 ran only sandboxed checks] | Check 25 prints no needle marker on an install whose list holds needles, the run's failure count does not rise, and the register-pointer check resolves the new row's `runner-def` |

Per verification-checklist.md:
- [ ] File Integrity
- [ ] Content Correctness
- [ ] Cross-Reference Validity
- [ ] Skill Invocation — N/A, no skill changes
- [ ] Output Contract Compliance

## Cross-Issue Acceptance Criteria

None declared — one card, so no criterion spans two cards.

CIAC-LINT-SUMMARY	declared=0	parsed=0	clean=0	declared-deferral=0	flagged=0

## Rollback Strategy

### Per-Issue Rollback

| Issue | Rollback Method | Rollback Complexity |
|-------|----------------|-------------------|
| #8467 | `git revert` of the merge commit | Low — one script, two rows of one standard, and catalog text |

### Whole-Release Rollback

| Strategy | Trigger | Procedure |
|----------|---------|-----------|
| **Partial Revert** | N/A — one card | — |
| **Full Restore** | the check misreports on a live install | Revert the merge commit per rollback-protocol.md, then `deploy.sh --deploy`. The release tag is retained |
| **Forward Fix** | a wording or anchor defect | Fix branch per rollback-protocol.md |

## Operational Deployment Manifest

N/A — enumerated over skill packages, mirrored rules, hooks, harness artifacts and config templates; none changes in this release. `deploy.sh` is run from the repository, so the merge itself delivers it.

### Schema Migrations (if applicable)

N/A — enumerated over frontmatter schemas, tracker schemas, config keys and the warn-log row shape; none changes. The new warn-log row uses the existing `evaluated:false` shape.

### Memory Evictions (if applicable)

N/A — enumerated over file propagation, schema migration and memory eviction; this release codifies no rule held in the auto-memory store, so nothing is evicted.

## Phase A0 Results

- **G-PL5 (Mode R cache): HIT.** The briefing on the planning sub-task (comment 7934824239, emitted 2026-12-22T02:47:14Z, by the repository owner) records card-set fingerprint `7f19d3b9…f408`, milestone update time `2026-12-22T02:46:51Z`, description hash `8cabc0b9…a03f` and main head `25f17a88…6571`. All four were recomputed at 2026-12-22T02:51Z and match; the briefing is minutes old. [SOURCE]
- **G-PL1 to G-PL3:** the card is open, bundled and in this milestone; no file in its write set moved or was renamed since the briefing, because main has not moved. [SOURCE: the L4 match]
- **G-PL4 (the defect still reproduces): confirmed.** Four `deploy.sh --check` runs at the baseline, each with a sandboxed instance directory and a synthetic needle list. The runs were read at their Check 25 section while still in progress; no exit code is claimed.

| Needle list | Check 25 lines |
|---|---|
| comments and blank lines only | population record, then the DC2-DC6 WARN — nothing about the needle pass |
| one needle that matches nothing | the same two lines |
| one needle known to appear in the corpus | population record, a DC1 FAIL (12 findings), the WARN |
| a path that does not exist | the existing "needle file unresolved" WARN, the population record, the DC2-DC6 WARN with no marker |

The first two rows are indistinguishable, which is the defect. The third row is the sensitivity arm: the pass does fire when it has a needle.

- **Parallelization Map:** absent from the milestone description. One card, so nothing to parallelize; listed as a Tier 1 [ADJUST].

## Operator Decisions (D-Gate Block)

**Approved by the operator at the Stage 4 plan gate, 2026-12-22 UTC:** this plan, the Release Outcome Statement as drafted, release class `hotfix`, bump class `patch`, one branch and one pull request. Not chosen: widening the release to lists that hold a needle but can never match; that stays follow-up F-4. [SOURCE: the Decision Recorded comment on planning sub-task #9789]

### D-ReleaseClass

**Recommendation: `hotfix`.** (a) the source defect is P2, raised against shipped behaviour — the card's Severity field reads "P2 - Material", and the unguarded strip line reads 1 in `deploy.sh` at the latest tag. [SOURCE: `git show` of the file at that tag] (b) the bundle holds 1 card. (c) the scope is corrective. (d) versioned mode: a trailing patch number. No `novel` or `cross-cutting` trigger fires: no new reference doc, schema or skill; no stage file; none of the six rule-defining governance surfaces. Reversibility CHEAP, confidence HIGH. This is the one judgment gate; it rides on plan approval.

### D-Version (recorded determination)

Versioned, bump-class patch, patch base the latest shipped release at the claim. A dry-run claim at the baseline returned the next free patch on the latest tag. [SOURCE: `claim-version.sh --bump patch --dry-run`, no tag pushed] The number binds only at the Stage-12 claim.

### D-C Branch Topology

SINGLE.

### D-Concurrency Posture

P0 fully serial — one card.

## Quota Budget

**Verdict:** PASS (Checkpoint A, advisory) — basis UNSTATED, so the conservative default applies and no draw figure is rendered.
**Parallel-eligible spokes per parallel stage (from the Stage Applicability Matrix):** Stage 5: 0 · Stage 7: 1 · Stage 8: 1
**Per-spoke cost estimate:** size-bucket ordinal band `size:S`, the lowest band (source: heuristic)
**Assumed/stated remaining usage-window envelope:** UNSTATED → the conservative default
**Estimated cumulative draw % (worst parallel batch):** not synthesized; the basis is UNSTATED
**Routing:** PASS: proceed
**Note:** Checkpoint B re-validates at every `Agent`-tool launch.

## Follow-ups

Recorded now; filed at Stage 13 Phase A10.5 as findings on the release's follow-up sweep. Nothing is filed before Stage 9. No open issue owns F-1 to F-9. [SOURCE: a python scan of all 771 open issue bodies — the count was read first and matched the fetch — plus a read of the bodies of #9763 and #7892 and the titles of the 31 children of #9279; control: the scan's "needle" pattern returns 50] F-10 to F-12 came from Stages 7 and 8, after that scan. QA found no open issue that names F-10 or F-11; the rows for F-10 and F-12 say how #9772 relates.

| # | Finding | Disposition |
|---|---|---|
| F-1 | Thread leftover 1 — operator identity excluded from the needle list | Largely delivered already: the generator skips the operator Person of each organization head and counts it in its summary. It resolves the operator from the Organization record, not from operator config as the thread worded it. Sweep finding: confirm the record-based exclusion covers the thread's case, then retire the leftover |
| F-2 | Thread leftover 2 — a collision test of generated needles against the tracked corpus | Not delivered: the generator carries no such test. Sweep finding |
| F-3 | The DC3 project-key pass skips silently on an absent or empty key file | Sweep finding; the skip is a documented choice, so the finding asks whether it should report |
| F-4 | A needle list that counts a needle and can never match. Encodings (five, Risk 4). List forms: leading spaces, a trailing `# comment`, quotes, a `;` comment line, a zero-width space, and an accent composed differently from the text. [SOURCE: the Stage 7 probes on #9801] Also the wording for a directory given as the list: it is reported, never silent, but the line says the file "is readable and holds no needle" | Sweep finding |
| F-5 | Two other readers of the needle list (the pre-commit hook and the scope-segregation hook) were not read for the same silent skip at planning | Sweep finding. A later read found that the pre-commit hook reports an empty list as unconfigured; in the scope-segregation hook no message for an empty list was found, so the finding is about that hook [INFERRED: from its needle lines only] |
| F-6 | Thirteen tracked files outside the catalog cite `deploy.sh` by a bare line number that nothing re-resolves | Sweep finding; pre-existing, not worsened in kind by this release |
| F-7 | The unreadable-list state writes no warn-log row | Sweep finding |
| F-8 | A scanned file that `grep` cannot read counts as holding no needle, because the error is dropped; the generic scans drop errors the same way [INFERRED: from the code]. Found and probed at Stage 6. The same holds for a folder that cannot be read inside a scanned root (the examined count falls by the files in it and the status stays `fetched`), for a scanned file in UTF-16, and for a needle that the scanned text splits over two lines. [SOURCE: the Stage 7 probes on #9801] | Outside the card, whose criteria are about the needle list. Sweep finding: a scanned file or folder that cannot be read or searched belongs in the population record |
| F-9 | Letter case: a needle in a different case from the text is not found. The 2026-12-04 notice on #8467 left "case handling" with this card. Check 25 matches case-sensitively by documented choice, while the other readers of the list ignore case. [SOURCE: `core/config/localized-context-needles.txt.example`] | Not changed: the second criterion keeps today's behaviour for a list with a needle. Sweep finding |
| F-10 | On macOS, in a UTF-8 locale, one badly encoded entry makes the match error. The pass drops the error and takes it as no match, so the whole list is silently off: no line, no marker, and the good names are not found either. It predates this release. The shipped generator can write such an entry from a badly saved roster, so Risk 4's "only from a hand edit" does not hold for this case. [SOURCE: QA-02 in the Stage 8 report on #9802] | `follow-up: privacy · bug`. Extend #9772 to Check 25, or file its own card that cites it: #9772 names seven other surfaces and not this one. Likely remedy: `LC_ALL=C` on the match, and a `grep` exit of 2 read as "did not run" [RECOMMENDED] |
| F-11 | A run whose name pass did not run can still end with "All checks passed.", because a not-evaluated check never counts as an issue. It holds for every check that can withhold a verdict. [SOURCE: QA-04 in the Stage 8 report on #9802] | `follow-up: user-visible · bug`. A closing count of not-evaluated checks would settle it [RECOMMENDED] |
| F-12 | A deploy check that stops on an unbound variable never reaches the later checks and still ends with exit 0. Seen in a sandboxed run of a mutated copy, read twice on bash 3.2; the shipped code does not reach that state, and the cause is not established. [SOURCE: F-12 in the Stage 7 re-review on #9801] | Sweep finding. #9772 does not hold it as written: its criteria cover a failed `gh` call and an unreadable directory, not a run that stops part-way |

Note for #9763, not a follow-up of its own: when a listed name is found, the FAIL line gives a count but no file, and the ten-line excerpt can fill with other hits first (5 name hits, 0 of them shown). That card retires most of the other hits. [SOURCE: QA-05 in the Stage 8 report on #9802]

At Stage 13, mark #8467 as closed through the pull request's Issue References block; the two leftovers travel on F-1 and F-2, so the merge orphans neither.

## Deviation Log

| # | Stage | Deviation |
|---|---|---|
| DEV-1 | 4 | The milestone description carries no Release Class section, no Release Outcome Statement heading, no release-identity mode and no Parallelization Map. This plan supplies all four as recommendations; the description edit is a Tier 1 [ADJUST] for the hub. **Applied 2026-12-22** after the plan gate and read back |
| DEV-2 | 4 | The description's "rebase over ms381" sentence is stale (§ Registered Exceptions). **Applied 2026-12-22:** it now says this release goes first |
| DEV-3 | 4 | The card's Documentation Impact reads "None". One catalog row, the catalog's line anchors and one gate-coverage register row do change; they are in the File Change Matrix |
| DEV-4 | 4 | The card's Affected Files names `core/deploy/tests/` for the arm. The arm lands in `deploy.sh`'s own self-test instead, because only a hoisted helper driven by that self-test executes the check's own code |
| DEV-5 | 6 | Group NP does not delete its own temp sandbox, where group DP does. The delete-guard hook refused the cleanup line while the group was being written, so the group leaves a few small synthetic fixtures to the system's temp cleanup and says so in its header. No arm depends on it. **Accepted by the hub 2026-12-22:** the fixtures are synthetic and a few hundred bytes, and a refused line is not re-added another way |
| DEV-6 | 6 | Three arms assert slightly more than the arm table asks, and none asserts less. NP-3 runs a zero-byte list as well as a comments-only one, and checks that no line prints the list's content. NP-4 also covers mode `off` and the marker in the warn-log row. NP-1 and NP-2 start from a stale marker, so a pass that ran must clear it |
| DEV-7 | 6 | The not-evaluated line also names the command that generates the list, as the existing WARN for an unreadable list does. The catalog row's issue-increment count reads 2, not 1, because the tail now holds the DC2-DC6 enforce increment that `flag_warn_or_issue` held |
| DEV-8 | 7 | Stage 7 repairs, on the release branch before QA. **F-01:** `test_warn_log_json_escape.sh` pins how many places in `deploy.sh` call the JSON-escape helper, and `_c25_report` is the fourteenth, so A7 and A8 read 14 and A9 reads 12. The file joins the File Change Matrix. Planning did not name it, and Stage 6 missed it by reading the runtime-suite map as having no row for `deploy.sh`; row 2, `core/deploy/**`, covers it. **F-02:** new arm NP-8 reads the parsed body of `cmd_check` and requires one bare call to the needle pass before the first report, and the gate-coverage register row names it. **F-03:** the needle now holds a dot, and NP-2 scans a near miss that only a pattern would match |
| DEV-9 | 7 | The repair mutations ran in place on the committed branch, one at a time, each restored and compared by hash, not in a scratch copy. The script guard admits `deploy.sh` at its repository path, and a copy elsewhere would have passed only because the guard reads the path as written |
| DEV-10 | 8 | One wording-only commit after QA, which recommended acceptance and asked for it. **QA-03:** the gate-coverage register row now claims only an unreadable list and a list with zero needles, and names what the pass does not detect. Its exit-status clause now speaks of the emit alone, and two comments beside the pass are corrected the same way. **QA-06:** the catalog row says how the mode is resolved, and the register row states the project-key pass and the mode-`off` case. **Stage 7 re-review, its F-10 and F-11 (not this plan's numbers):** group NP's header and arm NP-8's comment name the arm's further blind spots, and the split needle moves from F-4 to F-8. Two gaps stay, because they are in printed strings: the marker's "covers the generic patterns only", and the WARN that calls an unreadable list "unresolved", whose words predate this release. No executable line changes. The comments add four lines to `deploy.sh`, so 22 catalog anchors were re-resolved and one generated view rebuilt |

## Verification Evidence

Stage 6 rows, then the Stage 7 rows, then the Stage 8 rows. The full deploy check on an install whose list holds needles is deferred to Stage 13 (the Live read row of § Release-Level Verification).

| Check | Result | Reading |
|---|---|---|
| Red on unchanged behaviour (Commit 1) | as planned | The self-test exits 1. NP-3, NP-4, NP-5 and NP-6 fail and no other arm does. NP-0, NP-1, NP-2 and NP-7 pass. The same self-test on the baseline exits 0 |
| Green on the fix (Commit 2) | PASS | The self-test exits 0 and prints the group NP summary line. Local run: bash 3.2 and BSD grep |
| Check 25 end to end, comments-only list | PASS | One `NOT-EVAL` line with `needles=0`; the WARN line carries the marker; one `evaluated:false` row |
| The same list with the check's dial at `enforce` | PASS | The DC2-DC6 line is a FAIL line and carries the marker |
| Check 25 end to end, a list path that does not exist | PASS | The existing WARN, no `NOT-EVAL` line, and the marker on the verdict line |
| Check 25 end to end, one needle that matches nothing | PASS | No new line and no marker |
| Check 25 end to end, one needle present in the corpus | PASS | 12 DC1 findings, no marker. An independent python count over the same 487 files also reads 12 lines |
| P-D substrings survive | PASS | `test_generate_protection_needles.py`: 80 of 80, arm P-D included; the suite is not edited |
| Catalog citations and generated output | PASS | `anchors resolve --check`: 487 of 487 current, moved=0, gone=0. `build --check`: differing=0. Page validation: errors=0 |
| Emitter contract and Check 56 suites | PASS | 19 of 19 and 8 of 8, the same as on the baseline. The contract's census of `flag_warn_or_issue` reads 209 call sites, 210 before, because Check 25's DC2-DC6 line now prints from its own helper |
| Required subset, commit-message, issue-reference, link and PV-7 vocabulary checks | PASS | Each exits 0 with zero findings |
| Gate-declaration suite and posture reconciler | PASS | 52 of 52 workflow declarations agree with their triggers. The reconciler's self-test passes all 40 arms and its live read is RECONCILED. Both need PyYAML, read from the user site through `PYTHONPATH`, as the install-tests workflow does |
| Stage 7, falsification | PASS | 22 mutations in scratch copies of the head; 17 turn an arm red. Of the five that did not, three were the caller (F-02), one was pattern matching (F-03) and one changes no printed line. [SOURCE: the Stage 7 report on #9801] |
| Stage 7, base against head with one needle | PASS | The printed section and the warn-log rows are identical in `warn`, `enforce` and `off`, and with a needle that matches nothing [SOURCE: the Stage 7 report on #9801] |
| Stage 7, other suites | FAIL, then repaired | `test_warn_log_json_escape.sh` read 8 of 11 on the head Stage 7 tested. After the repair it reads 11 of 11 |
| Repair, NP-8 by mutation | PASS | NP-8 alone turns red when the call is deleted, moved below the report, commented out, run in a subshell, redirected or doubled, and when a report comes before it. The shipped code is green |
| Repair, NP-2 by mutation | PASS | NP-2 alone turns red when needles are matched as basic or as extended patterns. The shipped code is green |
| Repair, stated limit | as stated | Sending `warn` to the silent branch in Check 25 still turns no arm red. Group NP's header names the dispatch as something it cannot see |
| Stage 8, acceptance | ACCEPT recommended | 3 of 3 criteria met on `1b3027158`, on the first QA pass. All 26 required checks passed on that head [SOURCE: the Stage 8 report on #9802] |
| Stage 8, lists with zero needles | PASS | A comments-only list and a zero-byte list each give one `NOT-EVAL` line with `needles=0`, a marked verdict line and one `evaluated:false` row. The base, run on the comments-only list, prints neither the line nor the marker [SOURCE: the Stage 8 report on #9802] |
| Stage 8, a list with one name | PASS | A name that is present gives 5 hits on base and head, and the printed section is identical in `warn`, `enforce` and `off` [SOURCE: the Stage 8 report on #9802] |
| Stage 8, the regression arm | PASS | The self-test fails on Commit 1 with 15 failures in NP-3 to NP-6, passes on the head, and gives the same 15 when the zero-needle branch is removed [SOURCE: the Stage 8 report on #9802] |
| Stage 8, known boundary | open, on F-4 | A comments-only list saved with a byte-order mark or as UTF-16 still reads as searched (QA-01). The operator decides at Stage 9 whether the first criterion covers it [SOURCE: the Stage 8 report on #9802] |
| Stage 8, the wording commit | PASS | Every changed line of `deploy.sh` is a comment, and `declare -f` prints the same `cmd_check`, `_c25_needle_pass`, `_c25_report` and `cmd_self_test` before and after; no test file changes |

The Stage 6 end-to-end runs used a sandboxed instance directory and a synthetic list. Each was stopped once Check 25 had printed, so no exit code is claimed.

## Deployment Execution Log

*(blank at creation; populated during execution)*

## Change Description

### Outcome

When the operator's private name list is empty or cannot be read, Check 25 of the deploy check now says that it did not search for the names. A readable needle list with zero needles prints one not-evaluated line that names the count and the list's path, and every verdict line of the check says that the name search did not run. A list that cannot be read gets the same marker beside its existing WARN, and a list with one needle or more behaves as before.

### Issues resolved

| # | Outcome | Status |
|---|---|---|
| #8467 | Check 25 reports a needle pass that did not run, and self-test group NP tests that behaviour on every pull request, in a job that is not a required check | DONE |

### Key decisions

- **D-ReleaseClass:** `hotfix` — one card correcting shipped behaviour, with no new surface (§ Operator Decisions).
- **D-Version:** versioned, bump class patch; the number binds at the Stage-12 claim.
- **D-C Branch Topology:** SINGLE — one card, one branch, one pull request.
- **Marker, not a withheld verdict:** the generic patterns were scanned, so the check is a partial measurement, and the gate standard gives a partial measurement a marked verdict.

### Reversibility

CHEAP / HIGH confidence — `git revert` of the merge commit restores the previous behaviour; no stored data or configuration changes shape.

### Downstream impact

- **What changes for the operator:** on an install whose list holds needles, nothing. On an install with an empty or missing list, the Check 25 verdict line is longer and says what was not searched. The not-evaluated line never moves the exit status.
- **What this enables next:** `_c25_needle_pass` and `_c25_report` are top-level functions, so a later change to Check 25 can be driven by the self-test.
- **Affected surfaces:**
  - `core/deploy/deploy.sh` — the two helpers, Check 25's calls to them, and self-test group NP
  - `core/standards/gate-efficacy-standard.md` — one gate-coverage register row and one Version History row
  - `core/process-catalog/` — the Check 25 row, one generated view, and line anchors on 17 pages
  - `core/deploy/tests/test_warn_log_json_escape.sh` — its pinned count of escape call sites
- **Carried forward:** follow-ups F-1 to F-12 (§ Follow-ups). The project-key pass below the needle pass still skips silently by design (F-3), a list that counts a needle but can never match it still reads as searched (F-4), and one badly encoded entry can still switch off the whole list on macOS (F-10).

### Cross-references

- Release plan: § Header, at the top of this file
- Milestone: `needle-pass-refuses-an-empty-needle-file` (milestone 452)
- Planning sub-task: #9789
- Engineering sub-task: #9800
- User-facing release note: `release/releases/notes/`, named by version at the Stage-12 claim
