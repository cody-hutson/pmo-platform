#!/bin/bash
# test-runner.sh — run all *.test.sh files in this directory and aggregate results.
#
# Part of: the bypass-permissions-readiness hardening.
# Used by Engineering during hook changes; also runnable standalone.
#
# Exit code: 0 if all test files pass, 1 if any fail.
#
# TWO SHAPES OF RUN. The serial run is the run before lanes existed: each suite once, in the
# glob order of this directory, timing arms and all. The lanes run splits that work in two
# (the phase seam, timing-arm-selection.sh):
#   phase 1  the suites in parallel lanes, every timing arm deferred, the phase-only arms
#            (a one-sided watchdog or bound the selection does not enroll) included under
#            either verdict. Each lane has its own
#            materialized layout (one setup-ci-layout.sh run per lane), its own TMPDIR, its own
#            config root and its own timing-arm tally, so no two lanes share a sandbox, a temp
#            path or a tally. Lanes are balanced by the weight table below, longest first.
#   phase 2  after every lane has finished, each suite that deferred a timing arm runs again,
#            one at a time and alone, in this layout, with only its timing arms live: the tail
#            runs uncontended, and every suite's correctness work, helpers and inline arms
#            alike, is left out.
# WHOLE-SUITE TAIL. A suite whose verdict or assertion count can change with load as a whole,
# not in arms the selection can defer one by one (a race its own controls retry, say), runs
# entirely in phase 2: never in a lane, but alone, in the serial order among the tail's suites,
# after every lane has finished, under either verdict, exactly as the serial run runs it (no
# phase, so every arm runs as the verdict says). It marks itself with one line among the comments
# above its first command, spelled exactly
#   # hook-harness: tail — <why a contended lane could change its verdict or its count>
# The runner reads that line from the file; there is no list. A line there that starts
# `# hook-harness:` in any other form is an `ERROR: timing-arm-selection (runner)` line, fails the
# run, and the suite runs as unmarked. Its report is a lanes suite's: `phase1=0 + phase2=<T>`, and
# one `ELAPSED: <suite> phase=2` line. The serial run, PMO_HOOK_LANES=1, runs it in order.
# Every suite's output is then reported in the serial order, one block per suite, phase 1's
# lines before phase 2's, under one `----- running:` marker and one combined summary line, so
# a lanes run reads like a serial run to every tool that parses it.
#
# LANES. PMO_HOOK_LANES sets the count; unset, it is the runner's core count (sysctl hw.ncpu,
# else nproc, else getconf), capped at 3. PMO_HOOK_LANES=1 is the serial run, the control and the
# revert path. A lanes run falls back to serial, and says why, when the timing-arm selection did
# not load, when the layout builder cannot be reached through .source-repo-root, or when a lane's
# layout cannot be built.
#
# WHAT EVERY RUN PRINTS, beside today's lines. Per suite: `ELAPSED: <suite> phase=<p> ... <s>s`
# for each phase it ran in, the suite's own per-family `ELAPSED:` lines, and one accounting line,
#   ASSERTIONS: <suite> phase1=<a> + phase2=<b> = <T>  PASS: <P>  FAIL: <F>   (lanes)
#   ASSERTIONS: <suite> serial=<T> = <T>  PASS: <P>  FAIL: <F>                 (serial)
# whose `= <T>` is the suite's total either way, so a lanes run and a serial run of the same tree
# can be compared suite by suite. A lanes run also checks each suite that deferred an arm,
# enrolled or phase-only: the labels phase 1 deferred must be the labels phase 2 evaluated,
# every PASS or FAIL line of phase 2 must belong to one of them, each of them must print exactly
# one, and phase 2's PASS and FAIL lines must number its summary's count; a mismatch is an
# `ERROR: timing-arm-selection (runner)` line and fails the run. A TERM or INT to a lanes run
# stops every running suite, with the processes it started, and waits for it before the run's
# work directory is removed; a second signal does not cut that short. A suite still running
# STOP_GRACE seconds (30) after its TERM is killed with its process group, so the wait is bounded.
#
# SPLIT RUN. PMO_HOOK_SPLIT runs one part of a lanes run, so the two phases can run in two jobs and a
# third can read them as one run:
#   correctness  phase 1 alone, in lanes (one lane included), blind to the timing-arm selection as
#                phase 1 always is: it reads none, and every guarded arm is deferred. It writes each
#                lane's outputs and tallies and the suite list to PMO_HOOK_SPLIT_OUT
#   timing       phase 2 alone: the launch set read from the files (each suite that calls a timing
#                guard in its own code, and each that runs whole), one at a time, alone, with the
#                selection decided and applied. It writes its outputs, tally and record there too
#   join         reads PMO_HOOK_SPLIT_IN/correctness and PMO_HOOK_SPLIT_IN/timing, checks them first,
#                failing closed on anything missing, unreadable or disagreeing, then runs this
#                runner's own report over them: the per-suite blocks, the seam's checks, the
#                selection's consistency, the end line and the AGGREGATE line. It runs no suite.
#                A join that passes under the sanctioned selection skip carries one check-run
#                notice naming it, with the timing job's end line; under a run verdict, or red,
#                it carries none. Two halves that ran are read whole, whatever the join's own
#                identical-tree verdict (PMO_HOOK_JOIN_TREE). A half that took the identical-tree
#                skip passes the join only when the join's own identity step took it too, and the
#                join names every run relied on; otherwise it fails closed with the remedy
# Neither half's job prints an AGGREGATE line: the join's job is the one home for the totals, and
# the join prints them, or, where it takes its own identical-tree skip, the skip's AGGREGATE line.
# Unset, the run is the one-process run above. `--manifest` writes a half's manifest, its job's
# fields and the half's run record, on every outcome of its job; `--self-test` proves the join's
# fail-closed cases over artifacts it writes itself. A lanes run checks after phase 1 that the
# launch set read from the files is the set phase 1 deferred, so a timing job's launch set and
# phase 1 cannot drift apart.

set -u

TESTS_DIR="$(cd "$(dirname "$0")" && pwd -P)"
cd "$TESTS_DIR"

# #310: this harness exercises the ACTIVE-hook RULE logic. Post-#310 a workflow-class hook is
# inert under the default master-OFF (opt-in), so every subshell test below must run with the
# master-activation switch ON — otherwise the workflow-hook rule assertions would see an inert
# hook and fail. Establish an isolated master-ON config-root and export it so each
# `/bin/bash "$test_file"` subshell inherits it (PMO_PLATFORM_CONFIG_ROOT takes precedence over
# $HOME/.config in core/hooks/lib/master-enable.sh, so this is hermetic regardless of the
# operator's real config). Safe for the WHOLE suite: the security/floor-class hooks behave
# identically ON or OFF (they never inert on master-OFF per D-R9). The master-OFF inert path is
# verified out-of-band (spoke sandbox proof); a dedicated CI master-OFF-inert test can layer on later.
MASTER_CFG_ROOT="$(mktemp -d 2>/dev/null || echo "")"
if [ -n "$MASTER_CFG_ROOT" ]; then
  export PMO_PLATFORM_CONFIG_ROOT="$MASTER_CFG_ROOT"
  printf '[security_hooks]\nmaster_enabled = true\n' > "${MASTER_CFG_ROOT}/platform-config.toml"
  trap '[ -n "${MASTER_CFG_ROOT:-}" ] && /bin/rm -rf "$MASTER_CFG_ROOT"' EXIT
fi

# #4436: this harness exercises the ACTIVE-hook RULE logic. Post-#4436 every PreToolUse hook
# carries a layer-3 workspace-scope gate (core/hooks/lib/scope-guard.sh) that exits 0 when the
# tool call's working directory is outside the governed workspace root. The existing rule
# payloads carry `"cwd": "/tmp"` or omit cwd entirely, and the CI sandbox root is a mktemp dir
# — so without neutralization every rule assertion would see an out-of-scope (inert) hook and
# fail. Export the scope-guard's sandbox root override (the exact analogue of the
# PMO_PLATFORM_CONFIG_ROOT export above) as "/" so every absolute cwd is in scope and the rule
# suites test RULES. This does NOT leave the scope layer untested: scope-guard.test.sh owns it
# and sets PMO_SCOPE_GUARD_ROOT per case, including the out-of-scope and undeterminable arms.
# CLAUDE_WORKSPACE_ROOT is deliberately NOT used for this — the hooks also read it as
# PRIMARY_ROOT for their own destructive-write boundary, so re-pointing it would silently
# change what block-destructive / block-fs-boundary consider primary.
export PMO_SCOPE_GUARD_ROOT="/"

# The phase seam is the runner's to set, per suite run; a value inherited from outside is dropped.
unset PMO_HOOK_PHASE

# ── The split modes' entry points, read before any suite is found or run ──
# PMO_HOOK_SPLIT names which part of a split run this is (SPLIT RUN above). The runner takes no
# argument but these two: `--manifest` writes a half's manifest and `--self-test` proves the join's
# fail-closed cases; neither runs a suite. Anything else is refused here, so a slip in a mode's name
# or an argument never falls through to a full run.
SPLIT="${PMO_HOOK_SPLIT:-}"
# The split's settings are the runner's alone: kept as shell variables and never exported, so no suite
# it runs, and no runner a suite starts in turn, inherits a mode, an artifact directory or a job's
# result from the job's environment.
export -n PMO_HOOK_SPLIT PMO_HOOK_SPLIT_OUT PMO_HOOK_SPLIT_IN PMO_HOOK_JOB PMO_HOOK_TREE PMO_HOOK_TREE_RELIED_ON \
  PMO_HOOK_JOIN_CORRECTNESS_RESULT PMO_HOOK_JOIN_TIMING_RESULT PMO_HOOK_JOIN_TREE PMO_HOOK_JOIN_TREE_RELIED_ON 2>/dev/null || true

# split_manifest — writes manifest.txt in the PMO_HOOK_SPLIT_OUT directory for the half PMO_HOOK_SPLIT
# names, on every outcome of its job, the identical-tree skip included: the job's own fields, then the
# run's record (run.txt) when the runner wrote one. A run that never started leaves no `state=` line.
split_manifest() {
  local out="${PMO_HOOK_SPLIT_OUT:-}"
  case "$SPLIT" in
    correctness|timing) ;;
    *) /usr/bin/printf 'ERROR: hook harness manifest: PMO_HOOK_SPLIT is "%s", not correctness or timing\n' "$SPLIT"; return 2 ;;
  esac
  if [ -z "$out" ] || ! /bin/mkdir -p "$out"; then
    /usr/bin/printf 'ERROR: hook harness manifest: PMO_HOOK_SPLIT_OUT names no writable directory\n'; return 2
  fi
  { /usr/bin/printf 'half=%s\n' "$SPLIT"
    /usr/bin/printf 'job=%s\n' "${PMO_HOOK_JOB:-none}"
    /usr/bin/printf 'tree=%s\n' "${PMO_HOOK_TREE:-ran}"
    /usr/bin/printf 'relied_on=%s\n' "${PMO_HOOK_TREE_RELIED_ON:-none}"
    /usr/bin/printf 'head=%s\n' "${GITHUB_SHA:-none}"
    /usr/bin/printf 'run_attempt=%s\n' "${GITHUB_RUN_ATTEMPT:-none}"
    /usr/bin/printf 'image=%s/%s\n' "${ImageOS:-none}" "${ImageVersion:-none}"
    [ ! -r "${out}/run.txt" ] || /bin/cat "${out}/run.txt"
  } > "${out}/manifest.txt.part" && /bin/mv "${out}/manifest.txt.part" "${out}/manifest.txt" || return 2
  /usr/bin/printf 'hook harness manifest (%s):\n' "$SPLIT"
  /bin/cat "${out}/manifest.txt"
}

# join_self_test — the join's fail-closed cases, each required red with its own reason, and the
# green cases, each required to pass, over artifacts it writes itself: the join job runs it first,
# so a join that cannot tell a bad input from a good one never judges a run.
join_self_test() {
  local t ok=0 n=0 c want reason rc out notices got ga own own_url tres aggs aggwant
  local u0="https://github.com/o/r/actions/runs/2/job/20" u1="https://github.com/o/r/actions/runs/1/job/11" \
    u2="https://github.com/o/r/actions/runs/1/job/12" remedy="re-run all jobs: a later attempt runs every job"
  t="$(mktemp -d 2>/dev/null)" || { /usr/bin/printf 'JOIN-SELFTEST: no scratch directory\n'; return 1; }
  js_half() { # js_half <dir> <half> <job> — a finished half: one suite, one lane, nothing deferred
    /bin/mkdir -p "${1}/${2}"
    /usr/bin/printf 'a.test.sh\t%s\t\n' "$([ "$2" = correctness ] && echo 1 || echo 0)" > "${1}/${2}/suites.txt"
    { /usr/bin/printf 'half=%s\njob=%s\ntree=ran\nrelied_on=none\nhead=0123abcd\nrun_attempt=1\nimage=img/1\nstate=final\n' "$2" "$3"
      if [ "$2" = correctness ]; then
        /usr/bin/printf 'lanes=1\n'
      else
        /usr/bin/printf 'lanes=0\nselection=run\nselection_reason=not-a-pull-request\nselection_base=none\nselection_relied=none\n'
        /usr/bin/printf 'selection_line=timing-arm selection: verdict=run reason=not-a-pull-request base=none changed=none matched=none\n'
      fi; } > "${1}/${2}/manifest.txt"
    if [ "$2" = correctness ]; then
      /bin/mkdir -p "${1}/${2}/L1"
      /usr/bin/printf 'PASS: A-1\nTotal: 1  PASS: 1  FAIL: 0\n' > "${1}/${2}/L1/a.test.sh.out"
      /usr/bin/printf '0 1\n' > "${1}/${2}/L1/a.test.sh.rc"
      : > "${1}/${2}/L1/tally"; : > "${1}/${2}/L1/tally.phase-only"; /usr/bin/printf '1\n' > "${1}/${2}/L1/lane.secs"
    else
      /bin/mkdir -p "${1}/${2}/tail"; : > "${1}/${2}/launch.txt"
      : > "${1}/${2}/tail/tally"; : > "${1}/${2}/tail/tally.phase-only"
    fi
  }
  js_set() { # js_set <manifest> <key> <value> — replaces the key's line, or adds it
    /usr/bin/awk -F= -v k="$2" -v v="$3" '$1 == k { print k "=" v; done = 1; next } { print } END { if (!done) print k "=" v }' "$1" > "${1}.x" && /bin/mv "${1}.x" "$1"
  }
  js_del() { /usr/bin/awk -F= -v k="$2" '$1 != k' "$1" > "${1}.x" && /bin/mv "${1}.x" "$1"; }
  js_skip() { # js_skip <dir> <half> — the half took the identical-tree skip: no run, no record
    /bin/rm -rf "${1:?}/${2:?}"; /bin/mkdir -p "${1}/${2}"
    /usr/bin/printf 'half=%s\njob=%s job\ntree=identical-tree-skip\nrelied_on=https://github.com/o/r/actions/runs/1/job/%s\nhead=0123abcd\nrun_attempt=1\nimage=img/1\n' \
      "$2" "$2" "$([ "$2" = correctness ] && echo 11 || echo 12)" > "${1}/${2}/manifest.txt"
  }
  js_defer() { # js_defer <dir> <state> — a.test.sh deferred arm A-T in phase 1; phase 2 gave it <state>
    /usr/bin/printf 'a.test.sh\tA-T\tdeferred\n' > "${1}/correctness/L1/tally"
    /usr/bin/printf 'a.test.sh\tA-T\t%s\n' "$2" > "${1}/timing/tail/tally"
    if [ "$2" = skip ]; then
      /usr/bin/printf 'timing-arm skip: a.test.sh A-T: not run, no hook input changed since none, and every arm passed in none\nTotal: 0  PASS: 0  FAIL: 0\n'
    else
      /usr/bin/printf 'PASS: A-T\nTotal: 1  PASS: 1  FAIL: 0\n'
    fi > "${1}/timing/tail/a.test.sh.out"
    /usr/bin/printf '0 1\n' > "${1}/timing/tail/a.test.sh.rc"
  }
  # Each case: its name, then what the join must do, then the line its output must carry. agg names
  # the one AGGREGATE line it must print; agg=none, that it prints no AGGREGATE line and no skip line.
  for c in green deferred-green skip-green image-differs \
           own-skip-both-skipped own-skip-mixed own-skip-both-ran \
           own-skip-missing-artifact own-skip-sha-mismatch \
           own-skip-mixed-unfinished own-skip-mixed-no-suites own-skip-mixed-empty-suites \
           own-skip-join-relied-empty own-skip-half-relied-empty own-skip-half-relied-none \
           missing-artifact empty-artifact unreadable-manifest unfinished upstream-failure own-skip-upstream \
           sha-mismatch own-run-both-skipped own-run-mixed own-skip-seam \
           missing-verdict unsanctioned-skip suite-mismatch empty-suites no-phase2-result \
           notice-skip notice-run notice-red; do
    n=$((n + 1))
    /bin/rm -rf "${t:?}/${c}"; /bin/mkdir -p "${t}/${c}"
    js_half "${t}/${c}" correctness "Hook test harness (macOS)"; js_half "${t}/${c}" timing "Hook timing arms (macOS)"
    want=red; reason=""; notices=""; agg=""; own=ran; own_url=""
    case "$c" in
      green) want=green; reason="AGGREGATE: PASS=1  FAIL=0" ;;
      deferred-green) want=green; js_defer "${t}/${c}" run; reason="ASSERTIONS: a.test.sh phase1=1 + phase2=1 = 2  PASS: 2  FAIL: 0" ;;
      skip-green) want=green; js_defer "${t}/${c}" skip
        js_set "${t}/${c}/timing/manifest.txt" selection skip; js_set "${t}/${c}/timing/manifest.txt" selection_reason no-hook-input-changed
        reason="timing-arm selection: verdict=skip reason=no-hook-input-changed skipped=1 of 1 excluded=0" ;;
      # The identical-tree skip. A half that took it passes the join only beside the join's own
      # skip, which names its pull-request join and prints the skip's one AGGREGATE line; two halves
      # that ran are read whole whatever the join's own verdict, printing the totals as the one
      # AGGREGATE line and, under GitHub Actions, one notice that the skip its check allowed was not
      # taken, so a broken seam is still red; an upstream failure is red first.
      own-skip-both-skipped) want=green; own=identical-tree-skip; own_url="$u0"; js_skip "${t}/${c}" correctness; js_skip "${t}/${c}" timing
        agg="AGGREGATE: SKIPPED  relied-on=${u0}"
        reason="hook harness join: identical-tree skip taken: the join relied on ${u0}; correctness relied on ${u1}; timing relied on ${u2}" ;;
      own-skip-mixed) want=green; own=identical-tree-skip; own_url="$u0"; js_skip "${t}/${c}" correctness
        agg="AGGREGATE: SKIPPED  relied-on=${u0}"
        reason="hook harness join: identical-tree skip taken: the join relied on ${u0}; correctness relied on ${u1}; timing ran and succeeded" ;;
      own-skip-both-ran) want=green; own=identical-tree-skip; own_url="$u0"; notices=1; agg="AGGREGATE: PASS=1  FAIL=0"
        reason="hook harness join: both halves ran, so the join reads them whole; its own identical-tree skip is not taken" ;;
      # Under the join's own skip, what holds it red: a missing artifact and a head SHA mismatch,
      # both read above the skip; a half that ran and did not finish, or names no suite list or an
      # empty one; and no run relied on, named by the join's own check or by a half that skipped.
      # Each prints neither the skip line nor an AGGREGATE line.
      own-skip-missing-artifact) own=identical-tree-skip; own_url="$u0"; agg=none; js_skip "${t}/${c}" correctness
        /bin/rm -rf "${t:?}/${c}/timing"; reason="ERROR: hook harness join: missing artifact timing" ;;
      own-skip-sha-mismatch) own=identical-tree-skip; own_url="$u0"; agg=none; js_skip "${t}/${c}" correctness; js_skip "${t}/${c}" timing
        js_set "${t}/${c}/timing/manifest.txt" head 4567cdef; reason="ERROR: hook harness join: head SHA mismatch: correctness=0123abcd timing=4567cdef" ;;
      own-skip-mixed-unfinished) own=identical-tree-skip; own_url="$u0"; agg=none; js_skip "${t}/${c}" correctness
        js_set "${t}/${c}/timing/manifest.txt" state provisional; reason="ERROR: hook harness join: timing run did not finish (state=provisional)" ;;
      own-skip-mixed-no-suites) own=identical-tree-skip; own_url="$u0"; agg=none; js_skip "${t}/${c}" correctness
        /bin/rm -f "${t}/${c}/timing/suites.txt"; reason="ERROR: hook harness join: unreadable manifest timing (no suites.txt)" ;;
      own-skip-mixed-empty-suites) own=identical-tree-skip; own_url="$u0"; agg=none; js_skip "${t}/${c}" correctness
        : > "${t}/${c}/timing/suites.txt"; reason="ERROR: hook harness join: empty suite list (timing)" ;;
      own-skip-join-relied-empty) own=identical-tree-skip; agg=none; js_skip "${t}/${c}" correctness; js_skip "${t}/${c}" timing
        reason="ERROR: hook harness join: identical-tree skip with no run relied on (the join's own check)" ;;
      own-skip-half-relied-empty) own=identical-tree-skip; own_url="$u0"; agg=none; js_skip "${t}/${c}" correctness; js_skip "${t}/${c}" timing
        js_set "${t}/${c}/correctness/manifest.txt" relied_on ""; reason="ERROR: hook harness join: identical-tree skip with no run relied on (correctness)" ;;
      own-skip-half-relied-none) own=identical-tree-skip; own_url="$u0"; agg=none; js_skip "${t}/${c}" correctness
        js_set "${t}/${c}/correctness/manifest.txt" relied_on none; reason="ERROR: hook harness join: identical-tree skip with no run relied on (correctness)" ;;
      image-differs) want=green; js_set "${t}/${c}/timing/manifest.txt" image img/2; reason="the halves ran on different runner images" ;;
      missing-artifact) /bin/rm -rf "${t:?}/${c}/timing"; reason="ERROR: hook harness join: missing artifact timing" ;;
      empty-artifact) /bin/rm -rf "${t:?}/${c}/correctness"; /bin/mkdir -p "${t}/${c}/correctness"; reason="ERROR: hook harness join: missing artifact correctness" ;;
      unreadable-manifest) : > "${t}/${c}/correctness/manifest.txt"; reason="ERROR: hook harness join: unreadable manifest correctness" ;;
      unfinished) js_set "${t}/${c}/timing/manifest.txt" state provisional; reason="ERROR: hook harness join: timing run did not finish (state=provisional)" ;;
      upstream-failure) reason="ERROR: hook harness join: upstream timing job result=failure" ;;
      own-skip-upstream) own=identical-tree-skip; own_url="$u0"; js_skip "${t}/${c}" correctness; js_skip "${t}/${c}" timing
        reason="ERROR: hook harness join: upstream timing job result=failure" ;;
      sha-mismatch) js_set "${t}/${c}/timing/manifest.txt" head 4567cdef; reason="ERROR: hook harness join: head SHA mismatch: correctness=0123abcd timing=4567cdef" ;;
      own-run-both-skipped) js_skip "${t}/${c}" correctness; js_skip "${t}/${c}" timing
        reason="ERROR: hook harness join: both halves took the identical-tree skip, and the join's own identical-tree check did not: ${remedy}" ;;
      own-run-mixed) js_skip "${t}/${c}" correctness
        reason="ERROR: hook harness join: mixed identical-tree state: correctness=identical-tree-skip timing=ran, and the join's own identical-tree check did not: ${remedy}" ;;
      own-skip-seam) own=identical-tree-skip; own_url="$u0"; js_defer "${t}/${c}" run
        /bin/rm -f "${t}/${c}/timing/tail/a.test.sh.rc" "${t}/${c}/timing/tail/a.test.sh.out"
        reason="ERROR: timing-arm-selection (runner): a.test.sh deferred 1 arm(s) in phase 1 but phase 2 evaluated or skipped 1 (no phase-2 result)" ;;
      missing-verdict) js_del "${t}/${c}/timing/manifest.txt" selection; reason="ERROR: hook harness join: missing selection verdict" ;;
      unsanctioned-skip) js_set "${t}/${c}/timing/manifest.txt" selection skip; js_set "${t}/${c}/timing/manifest.txt" selection_reason base-unproven
        reason="ERROR: hook harness join: unsanctioned selection: verdict=skip reason=base-unproven" ;;
      suite-mismatch) /usr/bin/printf 'b.test.sh\t0\t\n' > "${t}/${c}/timing/suites.txt"; reason="ERROR: hook harness join: suite list mismatch between halves" ;;
      empty-suites) : > "${t}/${c}/correctness/suites.txt"; : > "${t}/${c}/timing/suites.txt"; reason="ERROR: hook harness join: empty suite list (correctness)" ;;
      no-phase2-result) js_defer "${t}/${c}" run; /bin/rm -f "${t}/${c}/timing/tail/a.test.sh.rc" "${t}/${c}/timing/tail/a.test.sh.out"
        reason="ERROR: timing-arm-selection (runner): a.test.sh deferred 1 arm(s) in phase 1 but phase 2 evaluated or skipped 1 (no phase-2 result)" ;;
      # The join's own notice, under GitHub Actions: one on a passing sanctioned skip, naming the
      # timing job's end line with a `%` sent as `%25`, so the line cannot corrupt the workflow
      # command; none on a run verdict; none on a red join over the same skip.
      notice-skip) want=green; notices=1; js_defer "${t}/${c}" skip
        js_set "${t}/${c}/timing/manifest.txt" selection skip; js_set "${t}/${c}/timing/manifest.txt" selection_reason no-hook-input-changed
        js_set "${t}/${c}/timing/manifest.txt" selection_end "timing-arm selection: verdict=skip reason=no-hook-input-changed skipped=1 of 1 excluded=0 base=100% attempt=1"
        reason="::notice title=hook harness join::the timing job took the sanctioned selection skip (no hook input changed), so its enrolled timing arms did not run; verdict=skip reason=no-hook-input-changed skipped=1 of 1 excluded=0 base=100%25 attempt=1" ;;
      notice-run) want=green; notices=0; js_defer "${t}/${c}" run; reason="ASSERTIONS: a.test.sh phase1=1 + phase2=1 = 2  PASS: 2  FAIL: 0" ;;
      notice-red) notices=0; js_defer "${t}/${c}" skip
        js_set "${t}/${c}/timing/manifest.txt" selection skip; js_set "${t}/${c}/timing/manifest.txt" selection_reason no-hook-input-changed
        /bin/rm -f "${t}/${c}/timing/tail/a.test.sh.rc" "${t}/${c}/timing/tail/a.test.sh.out"
        reason="(no phase-2 result)" ;;
    esac
    ga=(-u GITHUB_ACTIONS); [ -z "$notices" ] || ga=(GITHUB_ACTIONS=true)
    tres=success; case "$c" in upstream-failure|own-skip-upstream) tres=failure ;; esac
    out="$(/usr/bin/env -u GITHUB_ACTIONS -u GITHUB_STEP_SUMMARY -u PMO_HOOK_SPLIT_OUT "${ga[@]}" PMO_HOOK_SPLIT=join "PMO_HOOK_SPLIT_IN=${t}/${c}" \
      PMO_HOOK_JOIN_CORRECTNESS_RESULT=success \
      "PMO_HOOK_JOIN_TIMING_RESULT=${tres}" \
      "PMO_HOOK_JOIN_TREE=${own}" "PMO_HOOK_JOIN_TREE_RELIED_ON=${own_url}" \
      /bin/bash "${TESTS_DIR}/test-runner.sh" 2>&1)"
    rc=$?
    got="$(/usr/bin/printf '%s\n' "$out" | /usr/bin/grep -c '^::notice title=hook harness join::')"
    # Every AGGREGATE line the join printed; a case that names one wants exactly that one line, and
    # agg=none wants none of them and no skip line.
    aggs="$(/usr/bin/printf '%s\n' "$out" | /usr/bin/grep '^AGGREGATE:')"
    aggwant="${agg:+ and the one AGGREGATE line \"${agg}\"}"; [ "$agg" != none ] || aggwant=" and no skip line and no AGGREGATE line"
    if { { [ "$want" = green ] && [ "$rc" = 0 ]; } || { [ "$want" = red ] && [ "$rc" != 0 ]; }; } && [[ "$out" == *"$reason"* ]] \
       && { [ -z "$notices" ] || [ "$got" = "$notices" ]; } \
       && { [ -z "$agg" ] || { [ "$agg" = none ] && [ -z "$aggs" ] && [[ "$out" != *"identical-tree skip taken"* ]]; } \
            || { [ "$agg" != none ] && [ "$aggs" = "$agg" ]; }; }; then
      ok=$((ok + 1)); /usr/bin/printf 'JOIN-SELFTEST %s: %s, as required (%s)\n' "$c" "$want" "$reason"
    else
      /usr/bin/printf 'JOIN-SELFTEST %s: NOT as required: wanted %s with "%s"%s%s, the join exited %s%s\n' "$c" "$want" "$reason" \
        "${notices:+ and ${notices} join notice(s)}" "$aggwant" "$rc" \
        "${notices:+ with ${got} notice(s)}"
      /usr/bin/printf '%s\n' "$out" | /usr/bin/sed 's/^/  | /'
    fi
  done
  /bin/rm -rf "${t:?}"
  /usr/bin/printf 'JOIN-SELFTEST: %s of %s case(s) as required\n' "$ok" "$n"
  [ "$ok" = "$n" ]
}

case "$#:${1:-}" in
  0:) ;;
  1:--manifest) split_manifest; exit $? ;;
  1:--self-test) join_self_test; exit $? ;;
  *) /usr/bin/printf 'ERROR: hook harness runner: unknown argument(s) "%s"; it takes none, --manifest or --self-test\n' "$*"; exit 2 ;;
esac
case "$SPLIT" in
  ''|correctness|timing|join) ;;
  *) /usr/bin/printf 'ERROR: hook harness runner: PMO_HOOK_SPLIT is "%s", not correctness, timing or join\n' "$SPLIT"; exit 2 ;;
esac
if [ "$SPLIT" = correctness ] || [ "$SPLIT" = timing ]; then
  if [ -z "${PMO_HOOK_SPLIT_OUT:-}" ] || ! /bin/mkdir -p "${PMO_HOOK_SPLIT_OUT}"; then
    /usr/bin/printf 'ERROR: hook harness runner: PMO_HOOK_SPLIT=%s needs PMO_HOOK_SPLIT_OUT, a writable directory\n' "$SPLIT"; exit 2
  fi
fi

TOTAL_PASS=0
TOTAL_FAIL=0
FAILED_FILES=()

echo "========================================"
echo "hook test harness"
echo "========================================"

# Timing-arm selection ({{ADR:ci-change-selection-always-reports}}, kind `timing-arm`). Decided
# once, here, by timing-arm-selection.sh; every enrolled timing arm in the suites then asks
# timing_arm_skip whether to run. Only a pull request whose change list names no input of this
# layout, on a base whose latest all-arms run passed, skips them; anything the decision cannot
# read runs every arm and says why. A runner that cannot load the selection runs every arm
# (reason=selector-error). The run reports the decision three ways: the line below, one
# `timing-arm skip:` line per skipped arm, and the selection line and annotation at the end,
# after a check that the suites' tally agrees with the verdict.
TAS_TALLY="$(mktemp 2>/dev/null || echo "")"
LANE_WORK=""
LANE_PIDS=()
TAIL_PID=""
# A lanes run starts each suite in a process group of its own, which perl makes (setpgrp, then
# exec, so the suite keeps its pid) where it is there; without it the suite shares the runner's.
SUITE_GROUP=()
[ -x /usr/bin/perl ] && SUITE_GROUP=(/usr/bin/perl -e 'setpgrp(0, 0); exec @ARGV or die "exec: $!\n"')
# STOP_GRACE — the seconds a stopped suite has to end after its TERM before its process group is
# killed. A timing harness's TERM handler kills its hook's session and exits at once, and a suite's
# own EXIT trap removes its sandbox in well under a second; thirty seconds covers both on a loaded
# host, and still ends a suite that ignores the TERM. PMO_HOOK_STOP_GRACE sets it in whole seconds,
# for the probe that proves the bound.
STOP_GRACE="${PMO_HOOK_STOP_GRACE:-30}"
case "$STOP_GRACE" in ''|*[!0-9]*) STOP_GRACE=30 ;; esac
# stop_alive <pid> — the pid is one of this shell's jobs and has not ended: running, or stopped by a
# signal, which bash lists apart from the running jobs once it records the stop, so a stopped suite
# is killed and reaped rather than waited on. bash reaps an ended child while it waits on the sleep,
# which frees its pid for any process to take; kill -0 would then find that other process, so
# liveness is read from the job table instead, never from the pid alone.
# shellcheck disable=SC2329  # invoked by stop_wait
stop_alive() {
  local j
  j="$(jobs -pr; jobs -ps)"
  case $'\n'"$j"$'\n' in *$'\n'"$1"$'\n'*) return 0 ;; esac
  return 1
}
# stop_wait <pid> <seconds> — waits up to <seconds> for a child to end, then kills its process group,
# or the child alone where it leads none, and reaps it. A pid that is not, or no longer, a job of
# this shell is left alone.
# shellcheck disable=SC2329  # invoked by suite_stop and runner_cleanup
stop_wait() {
  local n=0
  while stop_alive "$1" && [ "$n" -lt $(( $2 * 10 )) ]; do /bin/sleep 0.1; n=$((n + 1)); done
  stop_alive "$1" && { kill -KILL -- "-$1" 2>/dev/null || kill -KILL "$1" 2>/dev/null; }
  wait "$1" 2>/dev/null
}
# suite_stop <pid> — TERM to the suite's process group, so whatever the suite started (a timing
# harness, its watchdog, a sleeping child) stops with it, or to the suite alone where it has no
# group of its own; then waits for it, for STOP_GRACE at most. A process that left the group (a
# harness's own session) is not reached; the harness stops it itself.
# shellcheck disable=SC2329  # invoked by runner_cleanup and by a lane's TERM trap
suite_stop() {
  kill -TERM -- "-$1" 2>/dev/null || kill -TERM "$1" 2>/dev/null
  stop_wait "$1" "$STOP_GRACE"
}
# shellcheck disable=SC2329  # invoked by the EXIT trap below
runner_cleanup() {
  local p
  trap '' TERM INT  # a second signal does not cut the cleanup short
  # A lane still running is stopped and waited for before anything it reads goes: on TERM a lane
  # stops its own running suite and waits for it (lane_run), so no suite outlives the run or runs
  # on in a TMPDIR or config root removed under it. A phase-2 suite still running, which reads the
  # run's own config root, is stopped the same way, first.
  for p in ${LANE_PIDS[@]+"${LANE_PIDS[@]}"}; do kill -TERM "$p" 2>/dev/null; done
  [ -z "$TAIL_PID" ] || suite_stop "$TAIL_PID"
  # A lane stops its own suite within STOP_GRACE, so it has that and ten seconds more before it is
  # killed: a lane killed sooner would leave its suite running.
  for p in ${LANE_PIDS[@]+"${LANE_PIDS[@]}"}; do stop_wait "$p" $(( STOP_GRACE + 10 )); done
  [ -n "${MASTER_CFG_ROOT:-}" ] && /bin/rm -rf "$MASTER_CFG_ROOT"
  [ -n "${TAS_TALLY:-}" ] && /bin/rm -f "$TAS_TALLY"
  [ -n "${LANE_WORK:-}" ] && /bin/rm -rf "$LANE_WORK"
  return 0
}
trap runner_cleanup EXIT
TAS_LOADED=0
# shellcheck disable=SC1091  # sourced from the layout at run time
if [ -n "$TAS_TALLY" ] && [ -r "${TESTS_DIR}/timing-arm-selection.sh" ] \
   && . "${TESTS_DIR}/timing-arm-selection.sh" 2>/dev/null && type timing_arm_decide >/dev/null 2>&1; then
  TAS_LOADED=1
  if [ "$SPLIT" = correctness ] || [ "$SPLIT" = join ]; then
    # Phase 1 reads no selection, and the join reads the one the timing job applied.
    TAS_VERDICT=run; TAS_REASON=not-read; TAS_CHANGED=none; TAS_MATCHED=none; TAS_RELIED=""; TAS_BASE12=none
    TAS_DEFECTS="$(timing_arm_defects_path "$TESTS_DIR" 2>/dev/null)" || TAS_DEFECTS=""
  else
    timing_arm_decide "$TESTS_DIR"
  fi
else
  TAS_VERDICT=run; TAS_REASON=selector-error; TAS_CHANGED=none; TAS_MATCHED=none; TAS_RELIED=""
  TAS_BASE12="${PMO_HOOK_CHANGE_BASE:-}"; TAS_BASE12="${TAS_BASE12:0:12}"; [ -n "$TAS_BASE12" ] || TAS_BASE12=none
  TAS_DEFECTS=""
  timing_arm_counts() { /usr/bin/printf '0 0 0\n'; }
  timing_arm_consistency() { return 0; }
  timing_arm_end_line() {
    /usr/bin/printf 'timing-arm selection: verdict=%s reason=%s skipped=%s of %s excluded=%s base=%s attempt=%s\n' \
      "$1" "$2" "$4" "$3" "$5" "${PMO_HOOK_TIMING_BASE:-none}" "${GITHUB_RUN_ATTEMPT:-none}"
  }
  timing_arm_annotate() {
    [ "${GITHUB_ACTIONS:-}" = true ] || return 0
    /usr/bin/printf '::notice title=timing-arm selection::%s\n' "${1#timing-arm selection: }"
  }
fi
export PMO_HOOK_TIMING_ARMS="$TAS_VERDICT" PMO_HOOK_TIMING_TALLY="$TAS_TALLY" PMO_HOOK_TIMING_DEFECTS="$TAS_DEFECTS"
export PMO_HOOK_TIMING_BASE="$TAS_BASE12" PMO_HOOK_TIMING_RELIED="$TAS_RELIED"
if [ -n "$SPLIT" ] && [ "$TAS_LOADED" != 1 ]; then
  /usr/bin/printf 'ERROR: hook harness runner: PMO_HOOK_SPLIT=%s needs the timing-arm selection, which did not load\n' "$SPLIT"
  exit 1
fi
TAS_START="$(/usr/bin/printf 'timing-arm selection: verdict=%s reason=%s base=%s changed=%s matched=%s' \
  "$TAS_VERDICT" "$TAS_REASON" "$TAS_BASE12" "$TAS_CHANGED" "$TAS_MATCHED")"
case "$SPLIT" in
  correctness) /usr/bin/printf 'hook harness correctness: phase 1 reads no timing-arm selection; every guarded arm is deferred, and the timing job applies the selection\n' ;;
  join) ;;
  *) /usr/bin/printf '%s\n' "$TAS_START" ;;
esac
TAS_N=0; TAS_SKIPPED=0; TAS_EXCLUDED=0; TAS_LINES=0

# ── The lane count, and whether this run can use lanes ──
SUITES=()
SUITES_ALL=0
for test_file in *.test.sh; do
  [ "$SPLIT" != join ] || break  # the join's suites are the halves', read from their artifacts
  [ -f "$test_file" ] || continue
  SUITES_ALL=$((SUITES_ALL + 1))
  # PMO_HOOK_SUITES, a space-separated list of suite names, runs only those: a local aid for
  # running a few small suites, never a gate. It is ignored on CI, so it cannot narrow a check.
  if [ -n "${PMO_HOOK_SUITES:-}" ] && [ "${GITHUB_ACTIONS:-}" != true ]; then
    case " ${PMO_HOOK_SUITES} " in *" ${test_file} "*) ;; *) continue ;; esac
  fi
  SUITES+=("$test_file")
done
if [ "${#SUITES[@]}" -ne "$SUITES_ALL" ]; then
  /usr/bin/printf 'hook harness suites: %s of %s, named by PMO_HOOK_SUITES (a local run, not a result)\n' "${#SUITES[@]}" "$SUITES_ALL"
fi
# The whole-suite tail (WHOLE-SUITE TAIL above): each suite's marker, read from its file.
TAIL_MARK='# hook-harness: tail — '
# suite_tail_reason <suite> — the reason the suite's marker gives, or nothing. Only the comments
# above its first command are read, so a marker a suite writes into a fixture further down is not
# its own. Returns 2, printing the line, on a `# hook-harness:` line there in any other form.
suite_tail_reason() {
  LC_ALL=C /usr/bin/awk -v m="$TAIL_MARK" '
    NR == 1 && /^#!/ { next }
    /^[[:space:]]*$/ { next }
    !/^#/ { exit }
    index($0, m) == 1 && substr($0, length(m) + 1) ~ /[^[:space:]]/ { print substr($0, length(m) + 1); exit }
    tolower($0) ~ /^#[[:space:]]*hook-harness[[:space:]]*:/ { print; bad = 1; exit }
    END { exit (bad ? 2 : 0) }' "$1"
}
SUITE_TAIL=()
SUITES_LANED=0
for (( ti = 0; ti < ${#SUITES[@]}; ti++ )); do
  SUITE_TAIL[ti]="$(suite_tail_reason "${SUITES[ti]}")"
  if [ $? -eq 2 ]; then
    /usr/bin/printf 'ERROR: timing-arm-selection (runner): %s carries a hook-harness marker the runner does not read, so it runs unmarked: %s (the form is "%s<reason>")\n' \
      "${SUITES[ti]}" "${SUITE_TAIL[ti]}" "$TAIL_MARK"
    FAILED_FILES+=("${SUITES[ti]} (hook-harness marker)")
    SUITE_TAIL[ti]=""
  fi
  [ -n "${SUITE_TAIL[ti]}" ] || SUITES_LANED=$((SUITES_LANED + 1))
done
LANE_CORES=""
if [ "$(/usr/bin/uname -s 2>/dev/null)" = Darwin ]; then
  LANE_CORES="$(/usr/sbin/sysctl -n hw.ncpu 2>/dev/null)"
fi
[ -n "$LANE_CORES" ] || LANE_CORES="$(nproc 2>/dev/null)"
[ -n "$LANE_CORES" ] || LANE_CORES="$(getconf _NPROCESSORS_ONLN 2>/dev/null)"
case "$LANE_CORES" in ''|*[!0-9]*|0) LANE_CORES=1 ;; esac
LANE_FROM="core count, capped at 3"
LANES="$LANE_CORES"; [ "$LANES" -le 3 ] || LANES=3
LANE_WHY=""
if [ -n "${PMO_HOOK_LANES:-}" ]; then
  case "$PMO_HOOK_LANES" in
    *[!0-9]*|0) LANE_WHY="PMO_HOOK_LANES=${PMO_HOOK_LANES} is not a lane count" ;;
    *) LANES="$PMO_HOOK_LANES"; LANE_FROM="PMO_HOOK_LANES" ;;
  esac
fi
# A suite that runs whole in the tail takes no lane.
[ "$LANES" -le "$SUITES_LANED" ] || LANES="$SUITES_LANED"
[ "$LANES" -ge 1 ] || LANES=1
LANE_BUILDER=""; LANE_SRC_ROOT=""
if [ -z "$LANE_WHY" ] && { [ "$LANES" -gt 1 ] || [ "$SPLIT" = correctness ]; }; then
  if [ "$TAS_LOADED" != 1 ]; then
    LANE_WHY="the timing-arm selection did not load"
  elif [ ! -r "${TESTS_DIR}/.source-repo-root" ]; then
    LANE_WHY="no .source-repo-root beside the runner, so no layout builder"
  else
    IFS= read -r LANE_SRC_ROOT < "${TESTS_DIR}/.source-repo-root" || LANE_SRC_ROOT=""
    LANE_BUILDER="${LANE_SRC_ROOT}/core/hooks/tests/setup-ci-layout.sh"
    [ -n "$LANE_SRC_ROOT" ] && [ -r "$LANE_BUILDER" ] || LANE_WHY="no layout builder at ${LANE_BUILDER}"
  fi
fi

# The per-suite weight table that balances the lanes: a suite's serial seconds on the macOS
# runner, read from the job logs before lanes existed. A suite not listed weighs 15. Re-measure
# from the per-suite ELAPSED lines every run prints.
lane_weight() {
  case "$1" in
    block-egress.test.sh) echo 3000 ;;
    block-destructive.test.sh) echo 2040 ;;
    block-fs-boundary.test.sh) echo 660 ;;
    block-rm-prefer-trash.test.sh) echo 210 ;;
    *) echo 15 ;;
  esac
}

# suite_summary <output> — the suite's summary line, or nothing. A suite's output reaches grep by
# here-string, never as an argument to an external printf: Linux caps one argument at 128 KiB,
# and a suite whose output passed that (block-destructive's does) failed the exec, lost its
# summary line and was reported as having none — so none of its assertions were counted. The
# RESIDUAL and FAIL pass-throughs read it the same way.
suite_summary() {
  /usr/bin/grep -E '^Total: [0-9]+  PASS: [0-9]+  FAIL: [0-9]+' <<<"$1" | /usr/bin/tail -1
}
summary_field() { # summary_field <summary> <Total|PASS|FAIL>
  /usr/bin/printf '%s' "$1" | /usr/bin/grep -oE "$2: [0-9]+" | /usr/bin/grep -oE '[0-9]+'
}
# skip_lines <suite> <output> — the suite's own timing-arm skip lines, those whose suite field is
# its own name, so a suite that prints another suite's skip line (the selection's own tests, say)
# cannot add to the count the check after the loop compares.
skip_lines() {
  /usr/bin/awk -v p="timing-arm skip: ${1} " 'index($0, p) == 1' <<<"$2"
}
# forward <suite> <output> — the lines of a suite's output that the run log keeps.
forward() {
  # RESIDUAL pass-through. A suite's full output is captured and, on every run that yields a
  # summary line, discarded — i.e. on every pass AND every ordinary fail. Only a crash reaches
  # the no-summary branch that echoes it. That made the RESIDUAL disclosure — whose entire
  # purpose is to qualify a GREEN run, so that a passing suite is never read as a total
  # guarantee — unreachable at exactly the moment it is meant to speak, while three artifacts
  # (including a ratifying ADR) asserted it printed on every run. True locally, false at the
  # authoritative runner. Forward the lines so the claim and the behaviour agree.
  /usr/bin/grep -E '^RESIDUAL' <<<"$2" || true
  # MEASURED pass-through, by the same mechanism. A timing family's ratio arms print one
  # MEASURED line per run — its readings as fractions of their bounds, no seconds and no
  # sizes — and a green run discards every PASS line that states no reading, so without
  # this the margin a family holds at the authoritative runner is never seen until the
  # run that crosses it.
  /usr/bin/grep -E '^MEASURED:' <<<"$2" || true
  # Reading pass-through, by the same mechanism. A ratio arm whose PASS line states its measured
  # CPU-time ratio has that line kept, so each cell's margin at the authoritative runner can be
  # read on a green run, where the family's MEASURED line gives only its largest reading. A
  # reading that is not a number does not match.
  /usr/bin/grep -E '^PASS: .*measured CPU-time ratio [0-9]' <<<"$2" || true
  # FAIL pass-through, for the same reason and by the same mechanism. A summary line
  # reports HOW MANY assertions failed and never WHICH, so an ordinary red run at the
  # authoritative runner said "FAIL: 3" and discarded the three messages naming the
  # hook, the fixture state, the exit code and the stderr. Without these lines a red run
  # is diagnosable only by reproducing it locally — the layout helper's documented
  # invocation, which takes several minutes — and a red CI result should not require
  # that. Forwarding costs nothing on a green run (no lines match) and is the difference
  # between a red CI result that can be acted on and one that can only be re-run.
  /usr/bin/grep -E '^FAIL' <<<"$2" || true
  # Timing-arm skip pass-through: each arm this suite skipped (counted by the caller), so the
  # log names every arm the run left out.
  skip_lines "$1" "$2"
}

# ── The serial run ──
run_serial() {
  local test_file output rc tas_from tas_n_eval tas_n_skip tas_n_excl tas_k summary pass fail t0 secs
  for test_file in ${SUITES[@]+"${SUITES[@]}"}; do
    echo ""
    echo "----- running: $test_file -----"
    tas_from=0
    [ -n "$TAS_TALLY" ] && tas_from="$(/usr/bin/awk 'END { print NR }' "$TAS_TALLY" 2>/dev/null || echo 0)"
    t0="$SECONDS"
    output="$(/bin/bash "$test_file" 2>&1)"
    rc=$?
    secs=$(( SECONDS - t0 ))
    read -r tas_n_eval tas_n_skip tas_n_excl <<< "$(timing_arm_counts "$TAS_TALLY" "$test_file" "${tas_from:-0}")"
    TAS_N=$((TAS_N + ${tas_n_eval:-0})); TAS_SKIPPED=$((TAS_SKIPPED + ${tas_n_skip:-0})); TAS_EXCLUDED=$((TAS_EXCLUDED + ${tas_n_excl:-0}))
    # This suite's own skip lines are counted here, before the summary is read, so a suite that
    # crashes after skipping arms (its output is echoed whole below) does not also read as a
    # selection inconsistency.
    tas_k="$(/usr/bin/awk -v p="timing-arm skip: ${test_file} " 'index($0, p) == 1 { n++ } END { print n + 0 }' <<<"$output")"
    TAS_LINES=$((TAS_LINES + ${tas_k:-0}))

    summary="$(suite_summary "$output")"
    if [ -z "$summary" ]; then
      echo "ERROR: $test_file produced no summary line"
      echo "$output"
      /usr/bin/printf 'ELAPSED: %s phase=serial %ss\n' "$test_file" "$secs"
      TOTAL_FAIL=$((TOTAL_FAIL + 1))
      FAILED_FILES+=("$test_file (no summary)")
      continue
    fi
    pass="$(summary_field "$summary" PASS)"
    fail="$(summary_field "$summary" FAIL)"
    TOTAL_PASS=$((TOTAL_PASS + pass))
    TOTAL_FAIL=$((TOTAL_FAIL + fail))
    /usr/bin/printf '%s — %s\n' "$test_file" "$summary"
    forward "$test_file" "$output"
    /usr/bin/grep -E '^ELAPSED:' <<<"$output" || true
    /usr/bin/printf 'ELAPSED: %s phase=serial %ss\n' "$test_file" "$secs"
    /usr/bin/printf 'ASSERTIONS: %s serial=%s = %s  PASS: %s  FAIL: %s\n' "$test_file" "$((pass + fail))" "$((pass + fail))" "$pass" "$fail"
    if [ "$rc" -ne 0 ] || [ "$fail" -gt 0 ]; then
      FAILED_FILES+=("$test_file")
    fi
  done
}

# ── The lanes run ──
# lanes_setup — the work directory and one layout per lane. Returns 1, with LANE_WHY set, when a
# lane cannot be set up; the caller then runs serially.
lanes_setup() {
  local k d t0="$SECONDS"
  LANE_WORK="$(mktemp -d 2>/dev/null)" || LANE_WORK=""
  if [ -z "$LANE_WORK" ] || [ ! -d "$LANE_WORK" ]; then LANE_WHY="no work directory"; LANE_WORK=""; return 1; fi
  for (( k = 1; k <= LANES; k++ )); do
    d="${LANE_WORK}/L${k}"
    /bin/mkdir -p "${d}/t" "${d}/c" || { LANE_WHY="lane ${k}: no directories"; return 1; }
    printf '[security_hooks]\nmaster_enabled = true\n' > "${d}/c/platform-config.toml"
    : > "${d}/tally"; : > "${d}/tally.phase-only"
    LANE_TESTS[k]="$(/bin/bash "$LANE_BUILDER" --repo-root "$LANE_SRC_ROOT" --sandbox "${d}/s" 2>"${d}/build.log")" \
      || { LANE_WHY="lane ${k}: the layout build failed: $(/usr/bin/tail -1 "${d}/build.log" 2>/dev/null)"; return 1; }
    [ -n "${LANE_TESTS[k]}" ] && [ -r "${LANE_TESTS[k]}/test-runner.sh" ] \
      || { LANE_WHY="lane ${k}: the layout build printed no tests directory"; return 1; }
  done
  /bin/mkdir -p "${LANE_WORK}/tail" || { LANE_WHY="no tail directory"; return 1; }
  : > "${LANE_WORK}/tail/tally"; : > "${LANE_WORK}/tail/tally.phase-only"
  LANE_LAYOUT_SECS=$(( SECONDS - t0 ))
  return 0
}

# lanes_assign — each suite to a lane, heaviest first, to the lane with the least weight so far
# (the lowest-numbered on a tie). Sets SUITE_LANE[i] for SUITES[i]: 0 for a suite that runs whole
# in the tail, which takes no lane.
lanes_assign() {
  local i k best w order
  for (( k = 1; k <= LANES; k++ )); do LANE_LOAD[k]=0; done
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do SUITE_LANE[i]=0; done
  order="$(for (( i = 0; i < ${#SUITES[@]}; i++ )); do
      [ -n "${SUITE_TAIL[i]}" ] || /usr/bin/printf '%s %s\n' "$(lane_weight "${SUITES[i]}")" "$i"; done \
    | LC_ALL=C /usr/bin/sort -k1,1nr -k2,2n)"
  while read -r w i; do
    [ -n "${i:-}" ] || continue
    best=1
    for (( k = 2; k <= LANES; k++ )); do
      [ "${LANE_LOAD[k]}" -lt "${LANE_LOAD[best]}" ] && best="$k"
    done
    SUITE_LANE[i]="$best"
    LANE_LOAD[best]=$(( LANE_LOAD[best] + w ))
  done <<<"$order"
}

# lane_run <k> — phase 1 of lane <k>: its suites in the serial order, in its own layout, each
# with every timing arm deferred. Writes <suite>.out and <suite>.rc ("<exit> <seconds>"). Each
# suite runs in the background, in a process group of its own, and the lane waits for it, so a
# TERM from the runner reaches the lane at once (bash holds a trap until a foreground child
# exits): the lane then stops its running suite and what it started (suite_stop), waits for it,
# and exits, before the runner removes the lane's TMPDIR. INT is not trapped here: bash runs a
# lane, an asynchronous subshell, with SIGINT ignored, so the runner relays an INT as TERM.
lane_run() {
  local k="$1" d="${LANE_WORK}/L${1}" i s t0 rc
  LANE_CHILD=""
  trap 'trap "" TERM; if [ -n "$LANE_CHILD" ]; then suite_stop "$LANE_CHILD"; fi; exit 143' TERM
  export TMPDIR="${d}/t" PMO_PLATFORM_CONFIG_ROOT="${d}/c" PMO_HOOK_TIMING_TALLY="${d}/tally" PMO_HOOK_PHASE=correctness
  cd "${LANE_TESTS[k]}" || exit 1
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do
    [ "${SUITE_LANE[i]}" = "$k" ] || continue
    s="${SUITES[i]}"
    t0="$SECONDS"
    ${SUITE_GROUP[@]+"${SUITE_GROUP[@]}"} /bin/bash "$s" > "${d}/${s}.out" 2>&1 &
    LANE_CHILD=$!
    wait "$LANE_CHILD"
    rc=$?
    LANE_CHILD=""
    /usr/bin/printf '%s %s\n' "$rc" "$(( SECONDS - t0 ))" > "${d}/${s}.rc"
  done
  /usr/bin/printf '%s\n' "$(( SECONDS - LANE_T0 ))" > "${d}/lane.secs"
}

# lanes_report_suite <i> — one suite's block in the serial order, both phases combined.
lanes_report_suite() {
  local i="$1" s="${SUITES[$1]}" k="${SUITE_LANE[$1]}" whole="${SUITE_TAIL[$1]}" d o1="" o2="" rc1=1 secs1=0 rc2=0 secs2=0 ran2=0
  local s1="" s2="" p1=0 f1=0 p2=0 f2=0 e1=0 k1=0 x1=0 e2 k2 x2 l1 l2 deferred live evald nores leaks verdicts graded first seam_ok=1
  d="${LANE_WORK}/L${k}"
  # A suite that runs whole has no phase 1: nothing of it is read from a lane.
  if [ -n "$whole" ]; then
    rc1=0
  else
    o1="$(/bin/cat "${d}/${s}.out" 2>/dev/null)"
    [ -r "${d}/${s}.rc" ] && read -r rc1 secs1 < "${d}/${s}.rc"
  fi
  # An exit status that is not a number (an empty or damaged .rc) is a failure, never a pass.
  case "$rc1" in ''|*[!0-9]*) rc1=1 ;; esac
  if [ -r "${LANE_WORK}/tail/${s}.rc" ]; then
    ran2=1
    o2="$(/bin/cat "${LANE_WORK}/tail/${s}.out" 2>/dev/null)"
    read -r rc2 secs2 < "${LANE_WORK}/tail/${s}.rc"
    case "$rc2" in ''|*[!0-9]*) rc2=1 ;; esac
  fi
  echo ""
  echo "----- running: $s -----"
  # Each suite ran in one lane, so its rows in that lane's tally and in the tail's are all its own:
  # phase 1's skips, phase 2's evaluations and exclusions; deferred rows are not counted.
  if [ -z "$whole" ]; then read -r e1 k1 x1 <<< "$(timing_arm_counts "${d}/tally" "$s" 0)"; fi
  read -r e2 k2 x2 <<< "$(timing_arm_counts "${LANE_WORK}/tail/tally" "$s" 0)"
  TAS_N=$((TAS_N + ${e1:-0} + ${e2:-0})); TAS_SKIPPED=$((TAS_SKIPPED + ${k1:-0} + ${k2:-0}))
  TAS_EXCLUDED=$((TAS_EXCLUDED + ${x1:-0} + ${x2:-0}))
  l1="$(/usr/bin/awk -v p="timing-arm skip: ${s} " 'index($0, p) == 1 { n++ } END { print n + 0 }' <<<"$o1")"
  l2="$(/usr/bin/awk -v p="timing-arm skip: ${s} " 'index($0, p) == 1 { n++ } END { print n + 0 }' <<<"$o2")"
  TAS_LINES=$((TAS_LINES + ${l1:-0} + ${l2:-0}))

  [ -n "$whole" ] || s1="$(suite_summary "$o1")"
  [ "$ran2" = 1 ] && s2="$(suite_summary "$o2")"
  if { [ -z "$whole" ] && [ -z "$s1" ]; } || { [ -n "$whole" ] && [ -z "$s2" ]; } || { [ "$ran2" = 1 ] && [ -z "$s2" ]; }; then
    echo "ERROR: $s produced no summary line"
    [ -n "$whole" ] || echo "$o1"
    [ "$ran2" = 1 ] && echo "$o2"
    [ -n "$whole" ] || /usr/bin/printf 'ELAPSED: %s phase=1 lane=%s %ss\n' "$s" "$k" "$secs1"
    [ "$ran2" = 1 ] && /usr/bin/printf 'ELAPSED: %s phase=2 %ss\n' "$s" "$secs2"
    TOTAL_FAIL=$((TOTAL_FAIL + 1))
    FAILED_FILES+=("$s (no summary)")
    return 0
  fi
  [ -n "$whole" ] || { p1="$(summary_field "$s1" PASS)"; f1="$(summary_field "$s1" FAIL)"; }
  if [ "$ran2" = 1 ]; then p2="$(summary_field "$s2" PASS)"; f2="$(summary_field "$s2" FAIL)"; fi
  TOTAL_PASS=$((TOTAL_PASS + p1 + p2))
  TOTAL_FAIL=$((TOTAL_FAIL + f1 + f2))
  /usr/bin/printf '%s — Total: %s  PASS: %s  FAIL: %s\n' "$s" "$((p1 + f1 + p2 + f2))" "$((p1 + p2))" "$((f1 + f2))"
  forward "$s" "${o1}${o2:+$'\n'}${o2}"
  /usr/bin/grep -E '^ELAPSED:' <<<"${o1}${o2:+$'\n'}${o2}" || true
  [ -n "$whole" ] || /usr/bin/printf 'ELAPSED: %s phase=1 lane=%s %ss\n' "$s" "$k" "$secs1"
  [ "$ran2" = 1 ] && /usr/bin/printf 'ELAPSED: %s phase=2 %ss\n' "$s" "$secs2"
  /usr/bin/printf 'ASSERTIONS: %s phase1=%s + phase2=%s = %s  PASS: %s  FAIL: %s\n' \
    "$s" "$((p1 + f1))" "$((p2 + f2))" "$((p1 + f1 + p2 + f2))" "$((p1 + p2))" "$((f1 + f2))"

  # The seam's checks, on a suite that deferred an arm or ran in the tail. Its phase-only arms
  # (timing-arm-selection.sh, PHASE-ONLY ARMS) count beside its enrolled ones, from each tally's
  # sibling: phase 2 must decide what phase 1 left it, whichever guard left it. Phase 2 decides an
  # arm by evaluating it or, under verdict=skip, by skipping it, so the labels phase 1 deferred are
  # the labels phase 2 evaluated or skipped; only the evaluated ones grade a line. A suite that runs
  # whole is not split, so it has no seam: its phase 2 is the serial run's, every line of it.
  deferred=""; live=""; evald=""
  if [ -z "$whole" ]; then
    deferred="$( { timing_arm_labels "${d}/tally" "$s" deferred
      timing_arm_labels "${d}/tally.phase-only" "$s" deferred; } | LC_ALL=C /usr/bin/sort)"
    evald="$( { timing_arm_labels "${LANE_WORK}/tail/tally" "$s" run excluded
      timing_arm_labels "${LANE_WORK}/tail/tally.phase-only" "$s" run; } | LC_ALL=C /usr/bin/sort)"
    live="$( { [ -z "$evald" ] || /usr/bin/printf '%s\n' "$evald"
      timing_arm_labels "${LANE_WORK}/tail/tally" "$s" skip; } | LC_ALL=C /usr/bin/sort)"
  fi
  if [ -z "$whole" ] && { [ -n "$deferred" ] || [ "$ran2" = 1 ]; }; then
    # A suite that deferred an arm and has no phase-2 result is a lost result, whatever its tally
    # says: a split run's tally and outputs arrive in one artifact, and either can be damaged.
    if [ "$deferred" != "$live" ] || { [ -n "$deferred" ] && [ "$ran2" != 1 ]; }; then
      # An empty side is no lines, not one empty line, so the first difference names a label.
      first="$(/usr/bin/diff <([ -z "$deferred" ] || /usr/bin/printf '%s\n' "$deferred") <([ -z "$live" ] || /usr/bin/printf '%s\n' "$live") 2>/dev/null \
        | /usr/bin/grep -E '^[<>]' | /usr/bin/tr '\n' ' ')"
      first="${first% }"
      nores=""; [ "$ran2" = 1 ] || nores=" (no phase-2 result)"
      /usr/bin/printf 'ERROR: timing-arm-selection (runner): %s deferred %s arm(s) in phase 1 but phase 2 evaluated or skipped %s%s%s\n' \
        "$s" "$(/usr/bin/printf '%s' "$deferred" | /usr/bin/grep -c .)" "$(/usr/bin/printf '%s' "$live" | /usr/bin/grep -c .)" "$nores" "${first:+: ${first}}"
      seam_ok=0
    fi
    /usr/bin/printf '%s\n' "$evald" > "${LANE_WORK}/tail/${s}.labels"
    /usr/bin/printf '%s\n' "$o2" > "${LANE_WORK}/tail/${s}.graded"
    leaks="$(timing_arm_leaks "${LANE_WORK}/tail/${s}.labels" "${LANE_WORK}/tail/${s}.graded")"
    if [ -n "$leaks" ]; then
      /usr/bin/printf 'ERROR: timing-arm-selection (runner): %s graded %s line(s) in phase 2 outside its timing arms, first: %s\n' \
        "$s" "$(/usr/bin/printf '%s\n' "$leaks" | /usr/bin/grep -c .)" "${leaks%%$'\n'*}"
      seam_ok=0
    fi
    # One verdict per evaluated arm, and every counted assertion a line: an arm that graded
    # silently, or twice, is caught here, not only when it cancels against a leak in the total.
    verdicts="$(timing_arm_verdicts "${LANE_WORK}/tail/${s}.labels" "${LANE_WORK}/tail/${s}.graded")"
    if [ -n "$verdicts" ]; then
      /usr/bin/printf 'ERROR: timing-arm-selection (runner): %s printed other than one verdict line for %s arm(s) it evaluated in phase 2, first: %s\n' \
        "$s" "$(/usr/bin/printf '%s\n' "$verdicts" | /usr/bin/grep -c .)" "${verdicts%%$'\n'*}"
      seam_ok=0
    fi
    graded="$(/usr/bin/awk '/^(PASS|FAIL):/ { n++ } END { print n + 0 }' "${LANE_WORK}/tail/${s}.graded")"
    if [ "$ran2" = 1 ] && [ "$graded" != "$((p2 + f2))" ]; then
      /usr/bin/printf 'ERROR: timing-arm-selection (runner): %s counted %s assertion(s) in phase 2 but printed %s PASS or FAIL line(s)\n' \
        "$s" "$((p2 + f2))" "$graded"
      seam_ok=0
    fi
  fi
  if [ "$rc1" -ne 0 ] || [ "$rc2" -ne 0 ] || [ "$((f1 + f2))" -gt 0 ]; then
    FAILED_FILES+=("$s")
  fi
  [ "$seam_ok" = 1 ] || FAILED_FILES+=("$s (phase seam)")
}

# ── The timing launch set, read from the files ──
# GUARD_SCAN — an awk program that prints 1 when a suite calls a timing guard (timing_arm_skip or
# tas_phase_only) at command position in its own code, and 0 otherwise. Its own code is what lies
# outside comments, outside heredoc bodies and outside quoted strings, a command substitution
# inside a double-quoted string included, so a guard a suite writes into a fixture or a probe
# string is not its own. A definition (`timing_arm_skip() {`) is not a call. Command position
# survives a `command` prefix and a `NAME=value` assignment prefix, and returns after a case arm's
# pattern: open case statements are tracked per substitution level, so a pattern's `)` closes the
# pattern, never the substitution, and a word in a pattern is not a call.
# shellcheck disable=SC2016  # an awk program: awk reads its $ fields, the shell expands nothing
GUARD_SCAN='
BEGIN { st = "N"; nd = 0; found = 0; cont = 0; sp = 0; cdep = 0; chead = 0; asg = 0 }
{
  if (st == "H") {
    l = $0; if (hstrip[1]) sub(/^\t+/, "", l)
    if (l == hdelim[1]) { for (k = 1; k < nd; k++) { hdelim[k] = hdelim[k + 1]; hstrip[k] = hstrip[k + 1] } nd--; if (nd == 0) st = hret }
    next
  }
  line = $0; n = length(line); i = 1
  if (st == "N" && !cont) { cmd = 1; asg = 0 }
  cont = 0
  while (i <= n) {
    c = substr(line, i, 1)
    if (st == "S") { if (c == "\047") st = "N"; i++; continue }
    if (st == "A") { if (c == "\\") { i += 2; continue } if (c == "\047") st = "N"; i++; continue }
    if (st == "D") {
      if (c == "\\") { i += 2; continue }
      if (c == "\"") { st = "N"; i++; continue }
      if (c == "$" && substr(line, i + 1, 1) == "(") { sp++; fret[sp] = "D"; fdep[sp] = 0; st = "N"; cmd = 1; i += 2; continue }
      i++; continue
    }
    if (c == "\\") { if (i == n) cont = 1; i += 2; continue }
    if (c == "\047") { st = "S"; cmd = 0; i++; continue }
    if (c == "\"") { st = "D"; cmd = 0; i++; continue }
    if (c == "$" && substr(line, i + 1, 1) == "\047") { st = "A"; cmd = 0; i += 2; continue }
    if (c == "$" && substr(line, i + 1, 1) == "(") { sp++; fret[sp] = "N"; fdep[sp] = 0; cmd = 1; i += 2; continue }
    if (c == "#" && (i == 1 || substr(line, i - 1, 1) ~ /[ \t;&|(]/)) break
    if (c == "<" && substr(line, i, 2) == "<<" && substr(line, i + 2, 1) != "<" && (i == 1 || substr(line, i - 1, 1) != "<")) {
      r = substr(line, i + 2)
      if (match(r, /^-?[ \t]*["\047]?[A-Za-z_][A-Za-z0-9_]*["\047]?/)) {
        tok = substr(r, 1, RLENGTH); s = (substr(tok, 1, 1) == "-")
        d = tok; sub(/^-?[ \t]*/, "", d); gsub(/["\047]/, "", d)
        nd++; hdelim[nd] = d; hstrip[nd] = s
        i += 2 + RLENGTH; cmd = 0; continue
      }
      i += 2; continue
    }
    pat = (cdep > 0 && clev[cdep] == sp && cpat[cdep])
    if (c == "(") { asg = 0; if (pat) { i++; continue } if (sp > 0) fdep[sp]++; cmd = 1; i++; continue }
    if (c == ")") {
      if (pat) { cpat[cdep] = 0; cmd = 1; i++; continue }
      if (sp > 0) { if (fdep[sp] > 0) fdep[sp]--; else { st = fret[sp]; sp-- } } cmd = 0; i++; continue
    }
    if (c == ";" && cdep > 0 && clev[cdep] == sp && substr(line, i + 1, 1) ~ /[;&]/) {
      cpat[cdep] = 1; asg = 0; cmd = 1; i += 2; if (substr(line, i, 1) == "&") i++
      continue
    }
    if (c ~ /[;&|{!]/) { asg = 0; cmd = 1; i++; continue }
    if (c ~ /[A-Za-z_]/) {
      w = substr(line, i); match(w, /^[A-Za-z0-9_]+/); w = substr(w, 1, RLENGTH); nx = substr(line, i + RLENGTH, 1)
      if (pat) {
        if (w == "esac") { cdep--; cmd = 0 }
        i += RLENGTH; continue
      }
      if (chead && w == "in") { chead = 0; cdep++; clev[cdep] = sp; cpat[cdep] = 1; cmd = 0; i += RLENGTH; continue }
      if (cmd && w == "esac" && cdep > 0 && clev[cdep] == sp) { cdep--; cmd = 0; i += RLENGTH; continue }
      if (cmd && w == "case") { chead = 1; cmd = 0; i += RLENGTH; continue }
      if (cmd && nx == "=") { asg = 1; asgl = sp; cmd = 0; i += RLENGTH + 1; continue }
      if (cmd && (w == "timing_arm_skip" || w == "tas_phase_only") && nx ~ /[ \t]/) found = 1
      if (!(cmd && w ~ /^(if|elif|then|do|else|while|until|time|command)$/)) cmd = 0
      i += RLENGTH; continue
    }
    if (c ~ /[ \t]/ && asg && sp == asgl) { asg = 0; cmd = 1; i++; continue }
    if (c !~ /[ \t]/) cmd = 0
    i++
  }
  if (nd > 0) { hret = st; st = "H" }
}
END { print found }'

# timing_launch_set — the suites a timing job runs, one per line in the serial order, chosen from
# the files with no list: each suite that calls a timing guard in its own code (GUARD_SCAN), and
# each that runs whole in the tail. A suite that defers an arm in phase 1 is one of them; the lanes
# run checks that, so the two never drift apart.
timing_launch_set() {
  local i
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do
    if [ -n "${SUITE_TAIL[i]}" ] || [ "$(LC_ALL=C /usr/bin/awk "$GUARD_SCAN" "${SUITES[i]}" 2>/dev/null)" = 1 ]; then
      /usr/bin/printf '%s\n' "${SUITES[i]}"
    fi
  done
}

# phase1_deferral_set — the suites phase 1 sent to phase 2: each that deferred an arm, enrolled or
# phase-only, and each that runs whole. One per line, in the serial order.
phase1_deferral_set() {
  local i d
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do
    if [ -n "${SUITE_TAIL[i]}" ]; then /usr/bin/printf '%s\n' "${SUITES[i]}"; continue; fi
    d="${LANE_WORK}/L${SUITE_LANE[i]}"
    if [ -n "$( { timing_arm_labels "${d}/tally" "${SUITES[i]}" deferred
                  timing_arm_labels "${d}/tally.phase-only" "${SUITES[i]}" deferred; } )" ]; then
      /usr/bin/printf '%s\n' "${SUITES[i]}"
    fi
  done
}

# launch_cross_check — after phase 1: the launch set a timing job would read from the files must be
# the set phase 1 actually deferred. A mismatch is an ERROR naming the suites on each side.
launch_cross_check() {
  local stat dyn diffs
  stat="$(timing_launch_set)"; dyn="$(phase1_deferral_set)"
  [ "$stat" != "$dyn" ] || return 0
  diffs="$(/usr/bin/diff <([ -z "$stat" ] || /usr/bin/printf '%s\n' "$stat") <([ -z "$dyn" ] || /usr/bin/printf '%s\n' "$dyn") 2>/dev/null \
    | /usr/bin/awk '/^</ { printf "%s read from its file but deferred nothing; ", $2 } /^>/ { printf "%s deferred in phase 1 but not read from its file; ", $2 }')"
  /usr/bin/printf 'ERROR: timing-arm-selection (runner): the launch set read from the files is not the set phase 1 deferred: %s\n' "${diffs%; }"
  FAILED_FILES+=("timing-arm-selection (launch set)")
}

# run_phase1 — the lanes, in parallel: every suite but those that run whole, in its own lane's
# layout, with every guarded arm deferred.
run_phase1() {
  local i k s n d rc secs only
  lanes_assign
  local t0="$SECONDS"
  LANE_T0="$SECONDS"
  for (( k = 1; k <= LANES; k++ )); do
    n=0; for (( i = 0; i < ${#SUITES[@]}; i++ )); do [ "${SUITE_LANE[i]}" = "$k" ] && n=$((n + 1)); done
    /usr/bin/printf 'phase 1: lane %s runs %s suite(s), weight %s\n' "$k" "$n" "${LANE_LOAD[k]}"
    ( lane_run "$k" ) &
    LANE_PIDS+=("$!")
  done
  for (( k = 1; k <= LANES; k++ )); do
    wait "${LANE_PIDS[k - 1]}"
    rc=$?
    # A lane's own exit status is its own: each suite's is in its .rc. A lane that did not end
    # cleanly is said here, not dropped.
    [ "$rc" = 0 ] || /usr/bin/printf 'phase 1: lane %s exited %s\n' "$k" "$rc"
  done
  LANE_PIDS=()
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do
    s="${SUITES[i]}"; d="${LANE_WORK}/L${SUITE_LANE[i]}"
    if [ -n "${SUITE_TAIL[i]}" ]; then
      /usr/bin/printf 'phase 1: %s runs whole in phase 2, alone: %s\n' "$s" "${SUITE_TAIL[i]}"
    elif [ -r "${d}/${s}.rc" ]; then
      read -r rc secs < "${d}/${s}.rc"
      only="$(timing_arm_labels "${d}/tally.phase-only" "$s" deferred | /usr/bin/grep -c .)"
      if [ "${only:-0}" -gt 0 ]; then only=" phase-only=${only}"; else only=""; fi
      /usr/bin/printf 'phase 1: %s lane=%s %ss exit=%s deferred=%s%s\n' "$s" "${SUITE_LANE[i]}" "$secs" "$rc" \
        "$(timing_arm_labels "${d}/tally" "$s" deferred | /usr/bin/grep -c .)" "$only"
    else
      /usr/bin/printf 'phase 1: %s lane=%s did not finish\n' "$s" "${SUITE_LANE[i]}"
    fi
  done
  for (( k = 1; k <= LANES; k++ )); do
    /usr/bin/printf 'ELAPSED: lane=%s %ss\n' "$k" "$(/bin/cat "${LANE_WORK}/L${k}/lane.secs" 2>/dev/null || echo unknown)"
  done
  /usr/bin/printf 'ELAPSED: phase=1 %ss lanes=%s layouts=%ss\n' "$(( SECONDS - t0 ))" "$LANES" "${LANE_LAYOUT_SECS:-0}"
}

# run_phase2 <deferred|launch> — the timing tail, one suite at a time, alone, in this layout: the
# suites phase 1 deferred (one process), or the launch set read from the files (a timing job, which
# has no phase 1 to read).
run_phase2() {
  local how="$1" i s d n=0 t1 rc deferred only launch=""
  local t0="$SECONDS"
  [ "$how" != launch ] || launch="$(timing_launch_set)"
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do
    s="${SUITES[i]}"; d="${LANE_WORK}/L${SUITE_LANE[i]}"
    if [ "$how" = launch ]; then
      case $'\n'"${launch}"$'\n' in *$'\n'"${s}"$'\n'*) ;; *) continue ;; esac
    fi
    if [ -n "${SUITE_TAIL[i]}" ]; then
      n=$((n + 1))
      /usr/bin/printf 'phase 2: %s runs whole, alone\n' "$s"
      t1="$SECONDS"
      # A suite that runs whole runs as the serial run runs it: with no phase (the runner unset
      # any it inherited) and the tail's tally; stopped on a TERM as the timing tail's suite is.
      PMO_HOOK_TIMING_TALLY="${LANE_WORK}/tail/tally" \
        ${SUITE_GROUP[@]+"${SUITE_GROUP[@]}"} /bin/bash "$s" > "${LANE_WORK}/tail/${s}.out" 2>&1 &
      TAIL_PID=$!
      wait "$TAIL_PID"
      rc=$?
      TAIL_PID=""
      /usr/bin/printf '%s %s\n' "$rc" "$(( SECONDS - t1 ))" > "${LANE_WORK}/tail/${s}.rc"
      continue
    fi
    n=$((n + 1))
    if [ "$how" = launch ]; then
      /usr/bin/printf 'phase 2: %s runs its timing arms\n' "$s"
    else
      deferred="$(timing_arm_labels "${d}/tally" "$s" deferred | /usr/bin/grep -c .)"
      only="$(timing_arm_labels "${d}/tally.phase-only" "$s" deferred | /usr/bin/grep -c .)"
      if [ "${deferred:-0}" -eq 0 ] && [ "${only:-0}" -eq 0 ]; then n=$((n - 1)); continue; fi
      if [ "${only:-0}" -gt 0 ]; then
        /usr/bin/printf 'phase 2: %s runs its %s deferred timing arm(s) and %s phase-only arm(s)\n' "$s" "$deferred" "$only"
      else
        /usr/bin/printf 'phase 2: %s runs its %s deferred timing arm(s)\n' "$s" "$deferred"
      fi
    fi
    t1="$SECONDS"
    # The tail runs alone, so it keeps the serial run's environment: no lane TMPDIR, the run's
    # own config root; only the phase and a tally of its own differ. It runs in the background
    # and is waited for, in a process group of its own, as a lane's suite is, so a TERM to the
    # runner is not held behind it and reaches what it started.
    PMO_HOOK_PHASE=timing PMO_HOOK_TIMING_TALLY="${LANE_WORK}/tail/tally" \
      ${SUITE_GROUP[@]+"${SUITE_GROUP[@]}"} /bin/bash "$s" > "${LANE_WORK}/tail/${s}.out" 2>&1 &
    TAIL_PID=$!
    wait "$TAIL_PID"
    rc=$?
    TAIL_PID=""
    /usr/bin/printf '%s %s\n' "$rc" "$(( SECONDS - t1 ))" > "${LANE_WORK}/tail/${s}.rc"
  done
  /usr/bin/printf 'ELAPSED: phase=2 %ss suites=%s\n' "$(( SECONDS - t0 ))" "$n"
}

run_lanes() {
  local i
  # A TERM or INT to the runner ends it through the EXIT trap, which stops the lanes and any
  # phase-2 suite and waits for them before removing their work (runner_cleanup).
  trap 'exit 143' TERM
  trap 'exit 130' INT
  run_phase1
  launch_cross_check
  run_phase2 deferred
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do lanes_report_suite "$i"; done
}

# ── A split run's halves (SPLIT RUN above) ──
# split_record <state> [end line] — the half's run record, <out>/run.txt, rewritten whole: provisional
# when the half starts, final when it has written everything the join reads. A half killed in between
# leaves it provisional, which the join names. The timing half's final record carries its end line.
split_record() {
  local out="$PMO_HOOK_SPLIT_OUT"
  { /usr/bin/printf 'state=%s\n' "$1"
    /usr/bin/printf 'lanes=%s\n' "$([ "$SPLIT" = correctness ] && echo "$LANES" || echo 0)"
    if [ "$SPLIT" = timing ]; then
      /usr/bin/printf 'selection=%s\nselection_reason=%s\nselection_base=%s\nselection_relied=%s\n' \
        "$TAS_VERDICT" "$TAS_REASON" "$TAS_BASE12" "${TAS_RELIED:-none}"
      /usr/bin/printf 'selection_line=%s\n' "$TAS_START"
      [ -z "${2:-}" ] || /usr/bin/printf 'selection_end=%s\n' "$2"
    fi
  } > "${out}/run.txt.part" && /bin/mv "${out}/run.txt.part" "${out}/run.txt"
}
# split_suites — <out>/suites.txt: each suite in the serial order, its lane (0 for none) and the
# reason it runs whole (empty for none), tab-separated. The join takes its suite list from here.
split_suites() {
  local i
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do
    /usr/bin/printf '%s\t%s\t%s\n' "${SUITES[i]}" "${SUITE_LANE[i]:-0}" "${SUITE_TAIL[i]}"
  done > "${PMO_HOOK_SPLIT_OUT}/suites.txt"
}
# split_half_suite <phase> <suite> <out file> <rc file> — one suite's lines in a half: its summary,
# the lines a serial run forwards, its elapsed lines. Sets HALF_P, HALF_F and HALF_OK.
split_half_suite() {
  local s="$2" o="" rc=1 secs=0 summary
  HALF_P=0; HALF_F=0; HALF_OK=1
  o="$(/bin/cat "$3" 2>/dev/null)"
  [ -r "$4" ] && read -r rc secs < "$4"
  case "$rc" in ''|*[!0-9]*) rc=1 ;; esac
  summary="$(suite_summary "$o")"
  if [ -z "$summary" ]; then
    /usr/bin/printf 'ERROR: %s produced no summary line in phase %s\n' "$s" "$1"
    /usr/bin/printf '%s\n' "$o"
    HALF_OK=0; return 0
  fi
  HALF_P="$(summary_field "$summary" PASS)"; HALF_F="$(summary_field "$summary" FAIL)"
  /usr/bin/printf '%s — phase %s: Total: %s  PASS: %s  FAIL: %s  exit=%s\n' "$s" "$1" "$((HALF_P + HALF_F))" "$HALF_P" "$HALF_F" "$rc"
  forward "$s" "$o"
  /usr/bin/grep -E '^ELAPSED:' <<<"$o" || true
  /usr/bin/printf 'ELAPSED: %s phase=%s %ss\n' "$s" "$1" "$secs"
  if [ "$rc" -ne 0 ] || [ "$HALF_F" -gt 0 ]; then HALF_OK=0; fi
}

# split_correctness — phase 1 alone: the lanes, the launch-set check, and the artifact the join
# reads. Its own verdict is phase 1's: a failing suite or a launch-set mismatch fails it.
split_correctness() {
  local i k s out="$PMO_HOOK_SPLIT_OUT" bad=0
  trap 'exit 143' TERM
  trap 'exit 130' INT
  run_phase1
  launch_cross_check
  split_suites
  for (( k = 1; k <= LANES; k++ )); do
    /bin/mkdir -p "${out}/L${k}"
    for f in "${LANE_WORK}/L${k}"/*.out "${LANE_WORK}/L${k}"/*.rc "${LANE_WORK}/L${k}/tally" "${LANE_WORK}/L${k}/tally.phase-only" "${LANE_WORK}/L${k}/lane.secs"; do
      [ ! -f "$f" ] || /bin/cp "$f" "${out}/L${k}/"
    done
  done
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do
    [ -z "${SUITE_TAIL[i]}" ] || continue
    s="${SUITES[i]}"
    split_half_suite 1 "$s" "${LANE_WORK}/L${SUITE_LANE[i]}/${s}.out" "${LANE_WORK}/L${SUITE_LANE[i]}/${s}.rc"
    [ "$HALF_OK" = 1 ] || FAILED_FILES+=("$s")
  done
  split_record final
  echo "========================================"
  /usr/bin/printf 'hook harness correctness: %s suite(s) in phase 1; the totals are the join'"'"'s\n' "$(/usr/bin/grep -c . "${out}/suites.txt")"
  if [ "${#FAILED_FILES[@]}" -gt 0 ]; then
    echo "Failed files:"
    for f in "${FAILED_FILES[@]}"; do echo "  - $f"; done
    bad=1
  fi
  echo "========================================"
  return "$bad"
}

# split_timing — phase 2 alone: the launch set read from the files, each suite alone, the
# selection applied, and the artifact the join reads. Its own verdict covers what phase 2 can see
# without phase 1: each suite's result, the seam's checks on its own lines, and the selection's
# counts, which phase 2 now holds whole.
split_timing() {
  local i s out="$PMO_HOOK_SPLIT_OUT" labels leaks verdicts graded e k x l bad=0 tas_end
  trap 'exit 143' TERM
  trap 'exit 130' INT
  LANE_WORK="$(mktemp -d 2>/dev/null)" || LANE_WORK=""
  if [ -z "$LANE_WORK" ] || ! /bin/mkdir -p "${LANE_WORK}/tail"; then
    /usr/bin/printf 'ERROR: hook harness runner: PMO_HOOK_SPLIT=timing has no work directory\n'; return 1
  fi
  : > "${LANE_WORK}/tail/tally"; : > "${LANE_WORK}/tail/tally.phase-only"
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do SUITE_LANE[i]=0; done
  timing_launch_set > "${out}/launch.txt"
  run_phase2 launch
  split_suites
  /bin/mkdir -p "${out}/tail"
  for f in "${LANE_WORK}/tail"/*.out "${LANE_WORK}/tail"/*.rc "${LANE_WORK}/tail/tally" "${LANE_WORK}/tail/tally.phase-only"; do
    [ ! -f "$f" ] || /bin/cp "$f" "${out}/tail/"
  done
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do
    s="${SUITES[i]}"
    [ -r "${LANE_WORK}/tail/${s}.rc" ] || continue
    split_half_suite 2 "$s" "${LANE_WORK}/tail/${s}.out" "${LANE_WORK}/tail/${s}.rc"
    [ "$HALF_OK" = 1 ] || FAILED_FILES+=("$s")
    read -r e k x <<< "$(timing_arm_counts "${LANE_WORK}/tail/tally" "$s" 0)"
    TAS_N=$((TAS_N + ${e:-0})); TAS_SKIPPED=$((TAS_SKIPPED + ${k:-0})); TAS_EXCLUDED=$((TAS_EXCLUDED + ${x:-0}))
    l="$(skip_lines "$s" "$(/bin/cat "${LANE_WORK}/tail/${s}.out" 2>/dev/null)" | /usr/bin/grep -c .)"
    TAS_LINES=$((TAS_LINES + ${l:-0}))
    # A suite that runs whole is not split, so every line of it is its own.
    [ -z "${SUITE_TAIL[i]}" ] || continue
    labels="${LANE_WORK}/tail/${s}.labels"
    { timing_arm_labels "${LANE_WORK}/tail/tally" "$s" run excluded
      timing_arm_labels "${LANE_WORK}/tail/tally.phase-only" "$s" run; } | LC_ALL=C /usr/bin/sort > "$labels"
    leaks="$(timing_arm_leaks "$labels" "${LANE_WORK}/tail/${s}.out")"
    if [ -n "$leaks" ]; then
      /usr/bin/printf 'ERROR: timing-arm-selection (runner): %s graded %s line(s) in phase 2 outside its timing arms, first: %s\n' \
        "$s" "$(/usr/bin/printf '%s\n' "$leaks" | /usr/bin/grep -c .)" "${leaks%%$'\n'*}"
      FAILED_FILES+=("$s (phase seam)")
    fi
    verdicts="$(timing_arm_verdicts "$labels" "${LANE_WORK}/tail/${s}.out")"
    if [ -n "$verdicts" ]; then
      /usr/bin/printf 'ERROR: timing-arm-selection (runner): %s printed other than one verdict line for %s arm(s) it evaluated in phase 2, first: %s\n' \
        "$s" "$(/usr/bin/printf '%s\n' "$verdicts" | /usr/bin/grep -c .)" "${verdicts%%$'\n'*}"
      FAILED_FILES+=("$s (phase seam)")
    fi
    graded="$(/usr/bin/awk '/^(PASS|FAIL):/ { n++ } END { print n + 0 }' "${LANE_WORK}/tail/${s}.out")"
    if [ "$graded" != "$((HALF_P + HALF_F))" ]; then
      /usr/bin/printf 'ERROR: timing-arm-selection (runner): %s counted %s assertion(s) in phase 2 but printed %s PASS or FAIL line(s)\n' \
        "$s" "$((HALF_P + HALF_F))" "$graded"
      FAILED_FILES+=("$s (phase seam)")
    fi
  done
  echo ""
  if ! tas_problem="$(timing_arm_consistency "$TAS_VERDICT" "$TAS_N" "$TAS_SKIPPED" "$TAS_EXCLUDED" "$TAS_LINES")"; then
    echo "ERROR: timing-arm-selection (runner): ${tas_problem}"
    FAILED_FILES+=("timing-arm-selection (runner)")
  fi
  tas_end="$(timing_arm_end_line "$TAS_VERDICT" "$TAS_REASON" "$TAS_N" "$TAS_SKIPPED" "$TAS_EXCLUDED")"
  /usr/bin/printf '%s\n' "$tas_end"
  split_record final "$tas_end"
  echo "========================================"
  /usr/bin/printf 'hook harness timing: %s suite(s) in phase 2; the totals are the join'"'"'s\n' "$(/usr/bin/grep -c . "${out}/launch.txt")"
  if [ "${#FAILED_FILES[@]}" -gt 0 ]; then
    echo "Failed files:"
    for f in "${FAILED_FILES[@]}"; do echo "  - $f"; done
    bad=1
  fi
  echo "========================================"
  if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
    /usr/bin/printf '%s\n' "$tas_end" >> "${GITHUB_STEP_SUMMARY}" 2>/dev/null || true
  fi
  timing_arm_annotate "$tas_end"
  return "$bad"
}

# ── The join ──
# mget <half> <key> — one field of a half's manifest; empty when the field is absent.
mget() {
  /usr/bin/awk -v k="$2" 'index($0, k "=") == 1 { print substr($0, length(k) + 2); exit }' "${JOIN_IN}/${1}/manifest.txt" 2>/dev/null
}
join_fail() { JOIN_REASONS+=("$1"); }
# join_skip_notice — on a passing join under GitHub Actions, one check-run notice when the timing job
# took the sanctioned selection skip, naming it with that job's end line (the join's own when the
# record carries none), each `%` sent as `%25` as timing_arm_annotate sends it. Nothing under a run
# verdict; the caller does not reach it on a red join.
join_skip_notice() {
  local end
  [ "$SPLIT" = join ] && [ "${GITHUB_ACTIONS:-}" = true ] && [ "$TAS_VERDICT" = skip ] \
    && [ "$TAS_REASON" = no-hook-input-changed ] || return 0
  end="$(mget timing selection_end)"; [ -n "$end" ] || end="$TAS_END"
  end="${end#timing-arm selection: }"
  /usr/bin/printf '::notice title=hook harness join::the timing job took the sanctioned selection skip (no hook input changed), so its enrolled timing arms did not run; %s\n' \
    "${end//\%/%25}"
}
join_say_reasons() {
  local r
  for r in ${JOIN_REASONS[@]+"${JOIN_REASONS[@]}"}; do /usr/bin/printf 'ERROR: hook harness join: %s\n' "$r"; done
}

# join_half_checks <half> — what a half that ran must show on its own, with no partner read beside
# it: its run finished, and its suite list is readable and not empty. Both reading paths run it: the
# join of two halves that ran, and the join's own skip beside a half that ran.
join_half_checks() {
  [ "$(mget "$1" state)" = final ] || join_fail "${1} run did not finish (state=$(mget "$1" state | /usr/bin/grep . || echo none))"
  [ -r "${JOIN_IN}/${1}/suites.txt" ] || join_fail "unreadable manifest ${1} (no suites.txt)"
  [ ! -r "${JOIN_IN}/${1}/suites.txt" ] || [ -n "$(/usr/bin/tr -d '[:space:]' < "${JOIN_IN}/${1}/suites.txt")" ] \
    || join_fail "empty suite list (${1})"
}
# join_take_skip — the join's own identical-tree skip, beside a half that took the skip. Before it
# prints anything it requires a run relied on, named by the join's own check and by each half that
# skipped (an empty value, or the manifest's `none`, names none), and runs a half that ran through
# join_half_checks; any failure is red. Then the skip line, naming every run relied on, and the
# skip's one AGGREGATE line, which deliberately does not match `AGGREGATE: PASS=<n>  FAIL=<n>`, so
# a skip never reads as a passing harness.
join_take_skip() {
  local h line rel
  case "${PMO_HOOK_JOIN_TREE_RELIED_ON:-none}" in none) join_fail "identical-tree skip with no run relied on (the join's own check)" ;; esac
  for h in correctness timing; do
    if [ "$(mget "$h" tree)" = identical-tree-skip ]; then
      rel="$(mget "$h" relied_on)"
      case "${rel:-none}" in none) join_fail "identical-tree skip with no run relied on (${h})" ;; esac
    else
      join_half_checks "$h"
    fi
  done
  if [ "${#JOIN_REASONS[@]}" -gt 0 ]; then join_say_reasons; return 1; fi
  line="hook harness join: identical-tree skip taken: the join relied on ${PMO_HOOK_JOIN_TREE_RELIED_ON}"
  for h in correctness timing; do
    if [ "$(mget "$h" tree)" = identical-tree-skip ]; then line="${line}; ${h} relied on $(mget "$h" relied_on)"
    else line="${line}; ${h} ran and succeeded"; fi
  done
  /usr/bin/printf '%s\n' "$line"
  /usr/bin/printf 'AGGREGATE: SKIPPED  relied-on=%s\n' "$PMO_HOOK_JOIN_TREE_RELIED_ON"
  JOIN_SKIPPED=1
  return 0
}

# split_join — the two halves' artifacts, read as one run: every input checked first, failing
# closed on anything it cannot read or that does not agree, then the lanes run's own report code
# over them, then the totals. It runs no suite.
split_join() {
  local h tree_c tree_t i k s lane rest sel why img_c img_t res own state
  JOIN_IN="${PMO_HOOK_SPLIT_IN:-}"; JOIN_REASONS=()
  # The join's own identical-tree verdict, from its identity step: only that exact value is a skip.
  case "${PMO_HOOK_JOIN_TREE:-}" in identical-tree-skip) own=identical-tree-skip ;; *) own=ran ;; esac
  for h in correctness timing; do
    if [ -z "$JOIN_IN" ] || [ ! -d "${JOIN_IN}/${h}" ] || [ -z "$(/bin/ls -A "${JOIN_IN}/${h}" 2>/dev/null)" ]; then
      join_fail "missing artifact ${h}"; continue
    fi
    if [ ! -f "${JOIN_IN}/${h}/manifest.txt" ] || [ ! -r "${JOIN_IN}/${h}/manifest.txt" ] || [ "$(mget "$h" half)" != "$h" ] \
       || [ -z "$(mget "$h" job)" ] || [ -z "$(mget "$h" head)" ]; then
      join_fail "unreadable manifest ${h}"; continue
    fi
    case "$(mget "$h" tree)" in ran|identical-tree-skip) ;; *) join_fail "unreadable manifest ${h} (tree=$(mget "$h" tree))" ;; esac
  done
  for h in correctness timing; do
    if [ "$h" = correctness ]; then res="${PMO_HOOK_JOIN_CORRECTNESS_RESULT:-unset}"; else res="${PMO_HOOK_JOIN_TIMING_RESULT:-unset}"; fi
    [ "$res" = success ] || join_fail "upstream ${h} job result=${res}"
  done
  if [ "${#JOIN_REASONS[@]}" -gt 0 ]; then join_say_reasons; return 1; fi

  for h in correctness timing; do
    /usr/bin/printf 'hook harness join: %s from "%s", attempt %s, head %s, tree %s, image %s\n' "$h" "$(mget "$h" job)" \
      "$(mget "$h" run_attempt)" "$(mget "$h" head)" "$(mget "$h" tree)" "$(mget "$h" image)"
  done
  [ "$(mget correctness head)" = "$(mget timing head)" ] \
    || join_fail "head SHA mismatch: correctness=$(mget correctness head) timing=$(mget timing head)"
  img_c="$(mget correctness image)"; img_t="$(mget timing image)"
  if [ "$img_c" != "$img_t" ]; then
    /usr/bin/printf 'hook harness join: the halves ran on different runner images: correctness %s, timing %s\n' "$img_c" "$img_t"
    [ "${GITHUB_ACTIONS:-}" != true ] || /usr/bin/printf '::notice title=hook harness join::the halves ran on different runner images: correctness %s, timing %s\n' "$img_c" "$img_t"
  fi
  tree_c="$(mget correctness tree)"; tree_t="$(mget timing tree)"
  if [ "${#JOIN_REASONS[@]}" -gt 0 ]; then join_say_reasons; return 1; fi
  # The identical-tree skip, after every upstream result has been read. Two halves that ran are read
  # whole below, whatever the join's own verdict. A half that took the skip leaves the seam nothing
  # to read, so the join passes only on its own skip, which rests on its pull request's join of the
  # same tree (join_take_skip): it names every run relied on and holds a half that ran beside it to
  # that half's own checks; it prints the skip's AGGREGATE line, its identity step reports the skip,
  # and the halves' own check runs report theirs, so it adds no notice.
  # Otherwise nothing in this attempt holds the halves' verdict: a re-run attempt never skips, so a
  # re-run of every job reads them whole. Two halves that ran beside its own skip are read whole,
  # and one notice says so, so the identity step's verdict=skip does not read as a skip alone.
  if [ "$tree_c" = ran ] && [ "$tree_t" = ran ]; then
    if [ "$own" = identical-tree-skip ]; then
      /usr/bin/printf 'hook harness join: both halves ran, so the join reads them whole; its own identical-tree skip is not taken\n'
      [ "${GITHUB_ACTIONS:-}" != true ] \
        || /usr/bin/printf '::notice title=hook harness join::both halves ran, so the join read them whole, although its own identical-tree check allowed a skip\n'
    fi
  elif [ "$own" = identical-tree-skip ]; then
    join_take_skip
    return $?
  else
    if [ "$tree_c" = "$tree_t" ]; then state="both halves took the identical-tree skip"
    else state="mixed identical-tree state: correctness=${tree_c} timing=${tree_t}"; fi
    join_fail "${state}, and the join's own identical-tree check did not: re-run all jobs: a later attempt runs every job"
    join_say_reasons; return 1
  fi

  for h in correctness timing; do join_half_checks "$h"; done
  sel="$(mget timing selection)"; why="$(mget timing selection_reason)"
  case "$sel" in
    run) [ -n "$why" ] || join_fail "missing selection verdict (verdict=run with no reason)" ;;
    skip) [ "$why" = no-hook-input-changed ] || join_fail "unsanctioned selection: verdict=skip reason=${why:-none}" ;;
    *) join_fail "missing selection verdict" ;;
  esac
  if [ -r "${JOIN_IN}/correctness/suites.txt" ] && [ -r "${JOIN_IN}/timing/suites.txt" ] \
     && [ "$(/usr/bin/cut -f1,3 "${JOIN_IN}/correctness/suites.txt")" != "$(/usr/bin/cut -f1,3 "${JOIN_IN}/timing/suites.txt")" ]; then
    join_fail "suite list mismatch between halves"
  fi
  if [ "${#JOIN_REASONS[@]}" -gt 0 ]; then join_say_reasons; return 1; fi

  # The lanes run's own layout, rebuilt from the two artifacts, and its own report code over it.
  LANE_WORK="$(mktemp -d 2>/dev/null)" || { join_fail "no work directory"; join_say_reasons; return 1; }
  for k in "${JOIN_IN}/correctness"/L*; do [ ! -d "$k" ] || /bin/cp -R "$k" "${LANE_WORK}/"; done
  /bin/mkdir -p "${LANE_WORK}/tail"
  [ ! -d "${JOIN_IN}/timing/tail" ] || /bin/cp -R "${JOIN_IN}/timing/tail/." "${LANE_WORK}/tail/"
  SUITES=(); SUITE_LANE=(); SUITE_TAIL=()
  while IFS=$'\t' read -r s lane rest || [ -n "$s" ]; do
    [ -n "$s" ] || continue
    SUITES+=("$s"); SUITE_LANE+=("${lane:-0}"); SUITE_TAIL+=("$rest")
  done < "${JOIN_IN}/correctness/suites.txt"
  TAS_VERDICT="$sel"; TAS_REASON="$why"
  PMO_HOOK_TIMING_BASE="$(mget timing selection_base)"; PMO_HOOK_TIMING_RELIED="$(mget timing selection_relied)"
  [ "$PMO_HOOK_TIMING_RELIED" != none ] || PMO_HOOK_TIMING_RELIED=""
  export PMO_HOOK_TIMING_BASE PMO_HOOK_TIMING_RELIED
  /usr/bin/printf '%s\n' "$(mget timing selection_line)"
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do lanes_report_suite "$i"; done
  return 0
}

LANE_TESTS=(); LANE_LOAD=(); SUITE_LANE=()
JOIN_SKIPPED=0
case "$SPLIT" in
  join)
    split_join || exit 1
    [ "$JOIN_SKIPPED" != 1 ] || exit 0
    ;;
  timing)
    split_record provisional
    split_timing
    exit $?
    ;;
  correctness)
    split_record provisional
    # A split phase 1 is lanes or nothing: a serial fallback would run the timing arms here.
    if [ -n "$LANE_WHY" ] || ! lanes_setup; then
      /usr/bin/printf 'ERROR: hook harness runner: PMO_HOOK_SPLIT=correctness runs phase 1 in lanes, and cannot: %s\n' "$LANE_WHY"
      exit 1
    fi
    /usr/bin/printf 'hook harness lanes: %s (cores=%s, %s)\n' "$LANES" "$LANE_CORES" "$LANE_FROM"
    split_correctness
    exit $?
    ;;
  *)
    if [ -z "$LANE_WHY" ] && [ "$LANES" -gt 1 ] && lanes_setup; then
      /usr/bin/printf 'hook harness lanes: %s (cores=%s, %s)\n' "$LANES" "$LANE_CORES" "$LANE_FROM"
      run_lanes
    else
      if [ -n "$LANE_WHY" ]; then
        /usr/bin/printf 'hook harness lanes: 1 (cores=%s, serial: %s)\n' "$LANE_CORES" "$LANE_WHY"
      else
        /usr/bin/printf 'hook harness lanes: 1 (cores=%s, %s)\n' "$LANE_CORES" "$LANE_FROM"
      fi
      [ -n "$LANE_WORK" ] && /bin/rm -rf "$LANE_WORK"; LANE_WORK=""
      run_serial
    fi
    ;;
esac

echo ""
if ! tas_problem="$(timing_arm_consistency "$TAS_VERDICT" "$TAS_N" "$TAS_SKIPPED" "$TAS_EXCLUDED" "$TAS_LINES")"; then
  echo "ERROR: timing-arm-selection (runner): ${tas_problem}"
  FAILED_FILES+=("timing-arm-selection (runner)")
fi
TAS_END="$(timing_arm_end_line "$TAS_VERDICT" "$TAS_REASON" "$TAS_N" "$TAS_SKIPPED" "$TAS_EXCLUDED")"
/usr/bin/printf '%s\n' "$TAS_END"
echo "========================================"
/usr/bin/printf 'AGGREGATE: PASS=%d  FAIL=%d\n' "$TOTAL_PASS" "$TOTAL_FAIL"
if [ "${#FAILED_FILES[@]}" -gt 0 ]; then
  echo "Failed files:"
  for f in "${FAILED_FILES[@]}"; do
    echo "  - $f"
  done
fi
echo "========================================"

# The timing-arm selection report: the step summary, then the check run's one annotation, on
# both branches and on a red run too, as the runner's last statement before it exits.
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  /usr/bin/printf '%s\n' "$TAS_END" >> "${GITHUB_STEP_SUMMARY}" 2>/dev/null || true
fi
# A join reports the selection in its log: the timing job, which applied it, carries the selection's
# annotation. A passing join under the sanctioned skip adds its own one notice; a red one adds none.
if [ "$TOTAL_FAIL" -gt 0 ] || [ "${#FAILED_FILES[@]}" -gt 0 ]; then
  [ "$SPLIT" = join ] || timing_arm_annotate "$TAS_END"
  exit 1
fi
[ "$SPLIT" = join ] || timing_arm_annotate "$TAS_END"
join_skip_notice
exit 0
