---
title: Runtime Suite Selection Map
purpose: K1 cross-stage data contract mapping a changed code path to the runtime test suite that gates it. Deterministic (most-specific glob wins); an un-matched path is an explicit `test-run/suite-skip`, not a silent gap.
applies_to: pipeline/stage-06-engineering.md (C4 self-verification), pipeline/stage-07-dev-testing.md (Phase A8 runtime-suite gate), the install/onboarding/update regression suite
parallel_to: pipeline-event-log-schema.md (the event record the gate emits), finding-disposition-framework.md (sibling cross-stage data contract)
source: Stage 5 Solutioning + Collective Review scope-lock (v1.12)
framework_version_anchor: "v1.12"
---
<!-- reference-durability: allow-link -->

# Runtime Suite Selection Map
<!-- design-artifact: flow-class=data-flow; name=runtime-suite-selection; depicts=release/references/pipeline/stage-06-engineering.md,release/references/pipeline/stage-07-dev-testing.md,release/references/pipeline/stage-08-qa-testing.md -->

> **Status:** Active. K1 cross-stage data contract. Maps a changed code path → the runtime test suite that gates it.

## 1. Purpose

The release pipeline's quality gates were designed for a documentation/governance corpus (content quality review + structural validation + contract verification). As the platform ships code with runtime implications (`core/deploy/`, `core/hooks/`), a changed code path must select the runtime test suite that gates it — **deterministically**, so any human or agent reads *what was tested* without re-deriving the mapping per release.

This map is the single source of truth for that selection. It is consumed by three surfaces:

- **Stage 6 Engineering self-verification (C4)** — the author runs the selected suite under the sandbox isolation below and emits a `test-run` event (`stage=6`) as self-verification evidence in the PR body before handoff to Dev Testing.
- **Stage 7 Dev Testing Phase A8 (runtime-suite gate)** — Dev Testing runs the selected suite as a gate input; a `suite-fail` is a Blocker (→ FAIL per Stage 7 Phase D).
- **The install/onboarding/update regression suite** — registers its own row (its suite is its own regression floor) and emits `test-run` events.

The map is keyed on **path-glob, not version**, so it stays accurate without manual updates as releases come and go (the "prefer durable structures over static examples" + "parameterize over hardcode" discipline). It does NOT overlap the skill-NAME-keyed Skill-to-Check Mapping in `core/standards/regression-checks.md` — that maps a *skill* to its contract-regression checks; this maps a *changed code path* to its runtime suite.

## 2. Selection table

Selection is **deterministic**. Three rules make it so: one glob grammar, a resolver that implements it, and one precedence rule. The last row is the explicit no-match fallback — a change that matches no runtime path records `test-run/suite-skip`, never a silent gap.

**Glob grammar.** A pattern in the *Changed-path glob* column is matched against the repository-relative path of each changed file — added, modified, renamed or deleted — and is anchored at the repository root:

- `*` matches any run of characters inside one path segment. It never matches `/`, so `release/tools/*.sh` names the tools directly under `release/tools/` and nothing below them.
- `?` matches one character other than `/`, and `[...]` matches one character from the set, never `/`.
- `**` is written only as a whole path segment. `/**/` matches zero or more whole directories, and a trailing `/**` matches every path below that directory, at any depth. A leading `**`, and a `**` that shares its segment with another character, are never written in this column: git reads a leading `**/` as "in every directory" and documents any other placement as invalid, so a pattern written either way would select one set under the reference resolver below and another under a matcher that implements only these rules.
- Every other character matches itself. A pattern with no wildcard names one path; when that path is a directory, the pattern also covers every path below it, as a trailing `/**` does.

**Resolver.** A matcher that implements this grammar is conformant. The reference resolver is git's pathspec with the `top` and `glob` magic words, applied to the change set. `--no-renames` lists both sides of a rename, so a path moved out of a row's reach still selects that row; the resolver sees deleted paths; and `top` gives the same answer from any working directory:

```bash
git diff --name-only --no-renames "$(git merge-base origin/main HEAD)" HEAD -- ':(top,glob)<pattern>'
```

Three common matchers are **not** conformant. A verification that uses one measures a different map:

| Matcher | How it departs from the grammar |
|---|---|
| Python `fnmatch`, or a git pathspec without the `glob` magic word | `*` crosses `/`, so `release/tools/*.sh` also matches the suites under `release/tools/tests/` and the fixtures below them |
| Python `PurePath.match` | it anchors at the right-hand end, and it reads `**` as `*`, so `core/deploy/**` matches only the direct children of `core/deploy/` |
| Python `Path.glob` over the checked-out tree | depending on the Python version, a trailing `**` yields directories and no files, and a deleted path is no longer on disk to be found |

**Precedence.** Row order does not decide. When more than one row matches a path, the row whose matching pattern has the **longest literal prefix** wins — the characters before the pattern's first `*`, `?` or `[`, with a wildcard-free pattern counting its full length. Rows that tie are all selected.

**Runner input.** Every selected runner runs with stdin on the null device. A runner that reads its inherited input can consume the rest of a caller's loop over the selected paths and end that loop early, while every suite it did run passes. The per-path runner forms in rows 6 and 7 therefore carry the redirect, and a caller gives a fixed runner the same redirect. Row 3's two commands are spelled without it, as the layout helper documents them, so the caller adds `</dev/null` to each, as to any fixed runner.

| # | Changed-path glob | Gating suite | Runner invocation | Sandbox | Notes |
|---|---|---|---|---|---|
| 1 | `core/deploy/compose.py`, `core/deploy/lib-composition.sh` | compose / composition units | `python3 -m pytest core/deploy/tests/test_compose.py` + `bash core/deploy/tests/test_lib_composition.sh` | none (hermetic) · resolution-sensitive (pytest) | composition surface (manifest-count tie-in). Both runners are hermetic by construction — pytest writes only under its `tmp_path` fixture and `test_lib_composition.sh` works inside its own `mktemp -d` — so no install path is reachable and there is nothing for an outer override to protect. Resolution-sensitive: `python3 -m pytest` resolves pytest from the per-user site, which a bare `HOME` override removes. |
| 2 | `core/deploy/**` (other) | deploy suite | the deploy `run:` steps in `.github/workflows/install-tests.yml` (sandbox / install / exit-propagation / version-skew) | self (per-test) · resolution-sensitive (PyYAML, transitive) | install/onboarding/update substrate |
| 3 | `core/hooks/**` | hook suite | `bash core/hooks/tests/setup-ci-layout.sh` then `bash .claude/hooks/tests/test-runner.sh`, both from the checkout root, both every time and in that order: the first materializes the deployed hook layout at the checkout's `.claude/` — a snapshot the runner grades, so the runner line on its own after a source edit grades old code — and the runner aggregates every per-hook `*.test.sh`. The full harness takes several minutes, so give the runner a tool budget of at least ten minutes. The source-tree runner `core/hooks/tests/test-runner.sh` resolves no allowlist and cannot return a clean verdict | self (per-runner) | security-hook regression. **Timing-arm selection.** The runner decides once per run whether the enrolled timing arms run — the arms whose verdict reads a measured cost, each one's sensitivity control included — and the suites ask it at each arm ({{ADR:ci-change-selection-always-reports}}). It skips them only on a pull request whose change list names no input of the materialized layout (every path under `core/hooks/`, every other source the layout digest records and that source's directory, and `.github/workflows/install-tests.yml`) and only when the same job's latest completed all-arms run on `main` succeeded; an arm a `defect` row of `core/hooks/tests/linux-known-failures.txt` names always runs. Every other run, and every change list, path or base it cannot read, runs every arm, and the log says why in one `timing-arm selection` line plus one `timing-arm skip:` line per arm left out. A local run has no change list, so every arm runs. To rehearse a skip, set `PMO_HOOK_CHANGED_FILES` to a file listing the changed paths, one per line, and `PMO_HOOK_BASE_PROOF` to `success <the relied-on job URL>`. **Two-phase order.** The runner grades in two phases. Phase 1 runs every suite but those marked for the whole-suite tail across `PMO_HOOK_LANES` parallel lanes (unset: the core count, capped at 3), each lane in its own materialized layout, temp directory, config root and timing-arm tally, with every timing arm deferred, including the phase-only arms (one-sided timing arms the selection does not enroll, guarded by `tas_phase_only`). Phase 2 starts only once every lane has finished: each suite that deferred an arm runs again, one suite at a time and alone, with only those arms live and its correctness work left out. `PMO_HOOK_LANES=1` is the serial run — each suite once, timing arms in place — and is the control and the revert path; a lanes run that cannot build its layouts falls back to it and says why. Either way the output is reported in the serial order, each suite prints one `ASSERTIONS:` line whose phase-1 and phase-2 counts sum to the total a serial run of the same tree prints, and each timing family prints an `ELAPSED:` line in every phase. A label phase 1 deferred that phase 2 did not evaluate fails the run. So does a phase-2 PASS or FAIL line outside the timing arms, an evaluated arm that prints other than one PASS or FAIL line of its own, or a phase 2 whose PASS and FAIL lines do not match its count. The skip verdict above holds in both shapes: an arm it skips is reported skipped in phase 1 and never reaches the tail. A phase-only arm is outside the selection, so it runs in the tail under either verdict, as a serial run runs it, and moves none of the verdict's counts. **Whole-suite tail.** A suite whose verdict or assertion count a contended lane could change as a whole, rather than in arms the selection can defer one by one, marks itself with one line among the comments above its first command, spelled exactly `# hook-harness: tail — <reason>`, the reason naming what load would change. The runner reads the marker from the file, so there is no list to keep. A marked suite takes no lane: it runs once, whole, in phase 2, alone and after every lane, under either verdict, exactly as the serial run runs it, and its `ASSERTIONS:` line reads `phase1=0 + phase2=<total>`. A `# hook-harness:` line there in any other form fails the run, and the suite runs unmarked. The serial run runs a marked suite in its serial place |
| 4 | `release/tools/*.sh`, `release/tools/*.py`, `core/deploy/tools/*.py`, `core/deploy/tools/*.sh` | discovered tool self-tests | `python3 release/tools/check-selftest-coverage.py --run` (add `--reconcile` to also assert the manifest floor) | none (read-only) | self-test path. The tool set is **discovered**, not enumerated: the four globs above are the `# scope:` directives committed in `core/deploy/allowlists/selftest-coverage-manifest.txt`, and the gating set is derived from them by a dispatch predicate over each tool's own text. This row previously named a single tool (`check-doc-links.py`), which is the same enumerate-don't-discover drift the CI gate retired — the tool is still covered, now by discovery. Enforced pre-merge by the `selftest-discovery` job in `.github/workflows/release-tooling-smoke.yml`, so Stage 7 cites an enforced gate rather than a hand-run command. |
| 5 | `install.sh`, `update.sh`, `docs/scripts/**`, `core/CLAUDE.md.template`, `core/*.template`, `core/config/*.template`, `core/config/allowlists/**` | install/onboarding/update standing regression suite | `bash core/deploy/tests/run-install-regression.sh` | self (per-invocation redirected roots; the durability member's R-8 detective) · resolution-sensitive (PyYAML, transitive) | the standing install/onboarding/update regression suite. Aggregates the install/onboarding/update deploy-test subset plus the hook-test floor, which runs wherever `PMO_REGRESSION_HOOK_FLOOR_RELIED_ON` is unset or empty, which is every local run. In CI both gating passes set it to `Hook harness phase join`: there the floor does not run, the runner prints a `hook-floor skip:` line and a `hook-floor selection` line saying why, and the hook suites' CI verdict is that context's, which reads the two macOS hook halves as one run under their own selections. It emits ONE `test-run` event for the whole suite (subject `suite:install-onboarding-update`). It is its own regression floor. Prevention is per invocation: members pass redirected roots (`--workspace-root`, `--config-root`; `update.sh` derives the deploy root from the former). The detective this cell names is `test_upgrade_config_durability.sh`'s R-8: a before/after manifest of the live install's `.claude/skills` whose subject is the account home rather than `$HOME`, and which reports a skip when that subject holds no files. Five other members carry live-install proofs of their own, and each still takes its subject from `$HOME` — `test_refresh_surfaces.sh` for every subject its leakage backstop compares — so under a caller-applied `HOME` override each compares an empty subject with itself; this cell does not name them. The verdict line carries the § 4 stamp. |
| 6 | `release/tools/tests/*.sh`, `release/tools/tests/*.py`, `core/deploy/tools/tests/*.sh`, `core/deploy/tools/tests/*.py` | the changed tool test suite | the matched suite, by its own bare invocation: `bash <path> </dev/null` for `.sh`, `python3 <path> </dev/null` for `.py` | none (a membership rule, not a description of each member: every member is hermetic or read-only by Axis 1, and a suite that is not gets a row of its own) | Tool test suites are bare-invocation entry points, not `--self-test` dispatchers, so row 4's discovery runner never executes them — the `tests/` trees sit outside the self-test scope by decision (ADR-119). The four patterns are the `TEST_SUITE_GLOBS` constant of `release/tools/check-selftest-coverage.py`, verbatim — the trees its Arm D surveils for workflow wiring — so a change to either is a visible decision on both. **Depth bound: one level.** The suites sit directly under `tests/`; everything deeper is `tests/fixtures/`, whose files are suite inputs — several are named after real tools — and are never run as suites. A change to a fixture, a library or a tool does not select the suites that read it: a path-keyed row cannot say which suites read a given input, and CI runs every workflow-named suite on any change under `release/tools/**` or `core/deploy/tools/**`. CI (authoritative) is the workflow step that names the suite; a suite no workflow names — Arm D of `check-selftest-coverage.py` reports it — runs locally at C4 / A8. |
| 7 | `core/skills/*/scripts/*.sh` | the changed skill script's self-test | `bash <path> --self-test </dev/null`, for a script that dispatches `--self-test` | none (a membership rule, not a description of each member: every member is hermetic or read-only by Axis 1, and a script that is not gets a row of its own) | Skill-owned scripts sit outside both declared tool trees, so row 4's discovery does not reach them; the self-test exclusions file names each one. The runner applies only to a matched script that ADR-119's advertise predicate accepts — `advertises()` in `release/tools/check-selftest-coverage.py`, a dispatch on `--self-test` rather than a mention of it. Any other matched script is a gap in this map: it records `test-run/suite-skip` with `reason:map-gap-no-self-test` and is never invoked. CI (authoritative) is the workflow that names a script's self-test; a script no workflow names runs locally at C4 / A8. |
| 8 | (no match) | NONE — emit `test-run/suite-skip` | n/a | n/a | No row matches the path, so the map selects no suite. For a doc, governance or spec change that is the honest no-op. A path that carries runtime behaviour — executable code, or an input a suite reads — and still lands here is outside this map's coverage: a gap in the map, not a no-op. |

When a path matches more than one row, the precedence rule above decides: a change to `core/deploy/compose.py` selects row 1, not the broader row 2, and a change to `core/deploy/tools/check-doc-links.py` selects row 4, not row 2. A change spanning multiple rows runs each selected suite and emits one `test-run` event per suite. Row 5 (the standing install/onboarding/update regression suite) is the install-substrate-wide gate; a change to the install/update entrypoints, the workspace-setup scripts, the CLAUDE.md/composition-surface and config templates, or the managed-section allowlist sources selects it and the suite emits a single `test-run` event for the aggregate verdict.

**Per-path runners.** Rows 6 and 7 fill in their runner once for each matched path, so three guarantees hold beside the runner-input rule above. A runner is applied only to a matched path present at `HEAD`: a matched path the change deletes records `test-run/suite-skip` with `reason:matched-path-deleted`, and no missing file is invoked. Row 7 runs `--self-test` only on a script that dispatches it, as its Notes cell states; any other matched script is a named gap in this map. And the Sandbox cell of both rows is a membership rule rather than a description of each member: a suite or script that is not hermetic or read-only by Axis 1 (§ 3) gets a row of its own, whose Sandbox cell names its isolation.

## 3. Sandbox requirement

A suite's **isolation** need and its **dependency-resolution** need are two independent properties, and the recipe is a function of both. Read them off the row's `Sandbox` cell in § 2.

**Axis 1 — isolation** (the token the cell opens with):

| Token | Meaning | Caller-applied `HOME` override |
|---|---|---|
| `outer` | the runner writes into a real install path and establishes no sandbox of its own | **required** — `HOME=$(mktemp -d)` before invocation |
| `self (…)` | the runner establishes its own sandbox — a redirected deploy root, a redirected config root, or a per-probe `HOME` — and the parenthetical names which | **not required.** The named mechanism is what replaces it |
| `none (…)` | the runner is hermetic or read-only: it writes only inside its own `mktemp -d` or its test framework's temp fixture, and never reaches an install path | **not required**, and applying one is **not neutral** — see Axis 2 |

An unsandboxed run of an `outer` suite mutates a real install path and corrupts the operator's live `~/.claude/`. That is what the override is for. It is not a reason to apply it where Axis 1 reads `self` or `none`.

**What a `self (…)` parenthetical names, and in what order.** It names what *prevents* a write to a live install path — a redirected root or a per-probe `HOME` — first. A before/after manifest of a live path is a *detective*: it reports a write after it happened, so on its own it cannot stand in for the override, and a cell that names one names it after the preventive mechanism. A cell names a detective only when that detective is evidence under the override it stands in for: its subject is resolved independently of `$HOME`, and it reports a skip rather than a pass when that subject holds no files. A detective whose subject derives from `$HOME` is emptied by the very override it would replace, and one whose subject is absent compares empty with empty; neither is named.

**Axis 2 — resolution sensitivity** (`· resolution-sensitive (<module>)` when present):

A `HOME` override relocates the Python **user base**. `site.USER_BASE` and `site.USER_SITE` are derived from `$HOME`, so overriding it drops the per-user `site-packages` directory out of `sys.path` entirely, and any module installed with `pip install --user` — directly, or transitively by anything the runner invokes — becomes unimportable. The runner then fails **before executing a single assertion**, for a reason that has nothing to do with the code under test. A bare override on a resolution-sensitive row does not isolate the suite; it removes a dependency the suite needs.

Where a row is marked resolution-sensitive, an applied override **MUST** be paired with a user-base pin, and **the pin must be computed before the override**:

```bash
# Compute the real user base FIRST, in its own statement.
USER_BASE="$(python3 -c 'import site; print(site.USER_BASE)')"
SBX="$(mktemp -d)"
HOME="$SBX" PYTHONUSERBASE="$USER_BASE" <runner>
```

The ordering is load-bearing, not a style point. Shell variable assignments in a command prefix take effect **left to right, in both `bash` and `zsh`**, so writing `HOME="$SBX" USER_BASE="$(python3 -c …)" <runner>` expands the substitution under the *already-overridden* `HOME` and pins a path that does not exist — reproducing the very failure the pin exists to prevent.

The obligation is on the **property**, not on one spelling: the pin must restore the per-user site resolution of **the interpreter that imports the named module**, so it is computed with that interpreter. For row 1's pytest that is the `python3` on `PATH`, which `python3 -m pytest` runs. For `PyYAML (transitive)` it is `/usr/bin/python3`, which `deploy.sh` invokes by absolute path, so on rows 2 and 5 the recipe's first statement reads `/usr/bin/python3` where it reads `python3`. On a host where the two interpreters differ, a pin computed from the wrong one restores nothing. `.github/workflows/install-tests.yml` discharges the same property two ways: its shell-harness job exports the `/usr/bin/python3` user site on `PYTHONPATH` for the whole job, which likewise survives `HOME` redirection, and its install-regression job's override step sets `PYTHONUSERBASE` from `/usr/bin/python3` before the override. All are instances of this one rule.

**A skipped override is never silently equivalent to a satisfied one.** Where Axis 1 reads `self` or `none`, what replaces the override is named in the row itself — the runner's own sandbox mechanism, or its hermeticity — so a reader sees *why* it was skipped rather than inferring that it was forgotten.

Two execution loci, same result surface:

1. **CI (authoritative).** The deploy and hook suites run as discrete steps in `.github/workflows/install-tests.yml`. Those steps apply **no caller-side `HOME` override** — each suite sandboxes itself per Axis 1 — and the shell-harness job pins the user site per Axis 2. One exception is deliberate: the install-regression job also runs row 5's runner under the row-5 recipe, a fresh `HOME` with the user base pinned first (for the deploy members only; CI no longer runs the hook suites under a fresh `HOME`), as the observer of the override half of its verdict, beside a probe that the durability member's R-8 catches a write to the subject it watches. The hook suites run there only in the hook-harness jobs: both install-regression gating passes partition the hook-test floor out (row 5), so `Hook harness phase join`, which reads the two macOS hook halves as one run, is their CI verdict. The preferred evidence is the CI run result, carried in the `test-run` event payload as `projects_to:actions-run:<url>`.

   A run is not always evidence of its commit. When a newer commit reaches a pull request, the host cancels the runs still in progress for the commit it replaced, in every workflow that carries superseded-run cancellation. A job cancelled that way has no result for that commit: it reports neither a pass nor a fail. A cancel acts only on the jobs still running, so a job that had already finished keeps its conclusion. So for a commit superseded within minutes, such as a RED-arm commit followed by its fix, the record of its result is either a job that concluded before the next push, or the `test-run` event written when its suite was run locally at that commit.
2. **Local DT fallback.** When CI evidence is unavailable at review time, the Dev Testing spoke runs the selected runner locally under the recipe this section derives from that row's two axes, and records the pass/fail counts, plus the runner's verdict-line stamp verbatim where it prints one (§ 4).

## 4. Selection → verdict → event

The selection outcome maps to a `test-run` event (per `pipeline-event-log-schema.md` § 3), at Stage 7 to the gate verdict, and to one reading in the outcome vocabulary the plan verifier emits:

| Suite result | Severity at Stage 7 A8 | Phase D verdict effect | `test-run` subtype | Reads as |
|---|---|---|---|---|
| All selected suites pass | — (no finding) | no effect | `suite-pass` | PASS |
| Any selected suite fails | **Blocker** | FAIL (any Blocker → FAIL); routes to Engineering as Tier 1 `fix(dt):` when fixable-in-scope, else Tier 2/3 | `suite-fail` | FAIL |
| No path matches (the no-match row) | — (not applicable) | no effect | `suite-skip` | a named SKIP |
| A matched path runs no suite: the change deletes it, or it is a row-7 script that does not dispatch `--self-test` | — (not applicable) | no effect | `suite-skip` with `reason:matched-path-deleted` or `reason:map-gap-no-self-test` | a named SKIP |
| Suite selected but runner errors (infra) | Warning | logged; operator / CI investigates (not an Engineering code fix) | `suite-fail` with `reason:runner-error` | can't run here (UNRUNNABLE) |

A failing runtime suite is the strongest possible "the code does not work" signal — stronger than any content-quality dimension — so it is a Blocker, consistent with Stage 7 Phase D's "any blocker → FAIL".

The **Reads as** column states each outcome in the plan verifier's own vocabulary — PASS, FAIL, SKIP, UNRUNNABLE and ERROR — so a runtime-suite result means the same thing to every gate that also reads plan verdicts. A suite that ran reads PASS or FAIL. A change that runs no suite reads a named SKIP, and carries its reason. A runner error, where zero units executed, reads can't run here: unverified, never a pass.

**Verdict-line stamp.** The row-5 runner appends a bracketed stamp to its verdict line: `… — VERDICT <PASS|FAIL> [env: <E>; skipped: <S>]`. The stamp never changes the verdict. It records the environment the verdict was produced in, so two runs of one tree can be told apart, and it counts the proofs that produced no evidence. When a caller pointed the members' live-install subject away from the account home, a second bracket follows: `[r8: caller]`. When the hook-test floor was partitioned out, a further bracket follows: `[hook-floor: skipped]`. The verdict then covers no hook suite, and the hook suites' verdict is the job the runner's `hook-floor skip:` line names.

| Field | Values | Produced by | Consumed by |
|---|---|---|---|
| `env` | `home-account` (`HOME` is the account's home in the user database) · `home-override` (a caller redirected `HOME`) · `home-unresolved` (the user database could not be read) | the row-5 runner, once per run | the Stage 7 A8 **Test-results** `Env` cell, verbatim; the same vocabulary serves every row, with the DT spoke recording it where a runner does not stamp · the runner's `test-run` event payload (`env:`) · Stage 8 runtime-evidence citations |
| `skipped` | the number of member arms that reported `SKIP` — arms that produced no evidence, such as a live-install proof whose subject holds no files | the row-5 runner, summed from each member's summary line (`N passed, M failed, K skipped`) | the same three consumers; a PASS whose `skipped` is non-zero rests partly on arms that asserted nothing, and says so |
| `r8` (the second bracket, present only when set) | `caller` — `PMO_REGRESSION_LIVE_HOME` named something other than the account home, so the members' live-install proofs watched the caller's subject | the row-5 runner, from the subject it was handed | the same three consumers (payload `r8:caller`); a run that carries it proves nothing about the live install |
| `hook-floor` (a further bracket, present only when set) | `skipped` — `PMO_REGRESSION_HOOK_FLOOR_RELIED_ON` named the job that holds the hook suites' verdict, so the floor did not run in this verdict | the row-5 runner, from that switch | the same three consumers (payload `hook-floor:skipped`); a run that carries it says nothing about the hook suites, whose verdict is the named job's |

## 5. Cutover

Applies to releases entering Stage 6 / Stage 7 going forward.

## 6. References

- [`pipeline-event-log-schema.md`](pipeline-event-log-schema.md) § 3 — the `test-run` event type + subtypes the gate emits
- [`../pipeline/stage-06-engineering.md`](../pipeline/stage-06-engineering.md) § 5 Phase C C4 — the author self-verification consumer
- [`../pipeline/stage-07-dev-testing.md`](../pipeline/stage-07-dev-testing.md) § 5 Phase A8 — the Dev Testing gate consumer
- [`../../../core/standards/regression-checks.md`](../../../core/standards/regression-checks.md) § Skill-to-Check Mapping — the distinct skill-NAME-keyed regression bank (not overlapped by this map)
- [`../../tools/append-pipeline-event.sh`](../../tools/append-pipeline-event.sh) — the `test-run` event writer
