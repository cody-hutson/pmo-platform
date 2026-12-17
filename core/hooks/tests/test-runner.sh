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
# stop_wait <pid> <seconds> — waits up to <seconds> for a child to end, then kills its process group,
# or the child alone where it leads none, and reaps it. bash reaps an ended child while it waits on
# the sleep, so kill -0 fails as soon as the child has ended.
# shellcheck disable=SC2329  # invoked by suite_stop and runner_cleanup
stop_wait() {
  local n=0
  while kill -0 "$1" 2>/dev/null && [ "$n" -lt $(( $2 * 10 )) ]; do /bin/sleep 0.1; n=$((n + 1)); done
  kill -0 "$1" 2>/dev/null && { kill -KILL -- "-$1" 2>/dev/null || kill -KILL "$1" 2>/dev/null; }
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
  timing_arm_decide "$TESTS_DIR"
  TAS_LOADED=1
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
/usr/bin/printf 'timing-arm selection: verdict=%s reason=%s base=%s changed=%s matched=%s\n' \
  "$TAS_VERDICT" "$TAS_REASON" "$TAS_BASE12" "$TAS_CHANGED" "$TAS_MATCHED"
TAS_N=0; TAS_SKIPPED=0; TAS_EXCLUDED=0; TAS_LINES=0

# ── The lane count, and whether this run can use lanes ──
SUITES=()
SUITES_ALL=0
for test_file in *.test.sh; do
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
if [ -z "$LANE_WHY" ] && [ "$LANES" -gt 1 ]; then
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
  # sizes — and a green run discards every PASS line, so without this the margin a family
  # holds at the authoritative runner is never seen until the run that crosses it.
  /usr/bin/grep -E '^MEASURED:' <<<"$2" || true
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
  local s1="" s2="" p1=0 f1=0 p2=0 f2=0 e1=0 k1=0 x1=0 e2 k2 x2 l1 l2 deferred live leaks verdicts graded first seam_ok=1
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
  # sibling: phase 2 must run what phase 1 left it, whichever guard left it. A suite that runs
  # whole is not split, so it has no seam: its phase 2 is the serial run's, every line of it.
  deferred=""; live=""
  if [ -z "$whole" ]; then
    deferred="$( { timing_arm_labels "${d}/tally" "$s" deferred
      timing_arm_labels "${d}/tally.phase-only" "$s" deferred; } | LC_ALL=C /usr/bin/sort)"
    live="$( { timing_arm_labels "${LANE_WORK}/tail/tally" "$s" run excluded
      timing_arm_labels "${LANE_WORK}/tail/tally.phase-only" "$s" run; } | LC_ALL=C /usr/bin/sort)"
  fi
  if [ -z "$whole" ] && { [ -n "$deferred" ] || [ "$ran2" = 1 ]; }; then
    if [ "$deferred" != "$live" ]; then
      # An empty side is no lines, not one empty line, so the first difference names a label.
      first="$(/usr/bin/diff <([ -z "$deferred" ] || /usr/bin/printf '%s\n' "$deferred") <([ -z "$live" ] || /usr/bin/printf '%s\n' "$live") 2>/dev/null \
        | /usr/bin/grep -E '^[<>]' | /usr/bin/tr '\n' ' ')"
      /usr/bin/printf 'ERROR: timing-arm-selection (runner): %s deferred %s arm(s) in phase 1 but evaluated %s in phase 2: %s\n' \
        "$s" "$(/usr/bin/printf '%s' "$deferred" | /usr/bin/grep -c .)" "$(/usr/bin/printf '%s' "$live" | /usr/bin/grep -c .)" "${first% }"
      seam_ok=0
    fi
    /usr/bin/printf '%s\n' "$live" > "${LANE_WORK}/tail/${s}.labels"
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

run_lanes() {
  local i k s t0 t1 n d deferred only rc secs
  # A TERM or INT to the runner ends it through the EXIT trap, which stops the lanes and any
  # phase-2 suite and waits for them before removing their work (runner_cleanup).
  trap 'exit 143' TERM
  trap 'exit 130' INT
  lanes_assign
  # Phase 1: the lanes, in parallel.
  t0="$SECONDS"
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

  # Phase 2: the timing tail, one suite at a time, alone, in this layout.
  t0="$SECONDS"
  n=0
  for (( i = 0; i < ${#SUITES[@]}; i++ )); do
    s="${SUITES[i]}"; d="${LANE_WORK}/L${SUITE_LANE[i]}"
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
    deferred="$(timing_arm_labels "${d}/tally" "$s" deferred | /usr/bin/grep -c .)"
    only="$(timing_arm_labels "${d}/tally.phase-only" "$s" deferred | /usr/bin/grep -c .)"
    [ "${deferred:-0}" -gt 0 ] || [ "${only:-0}" -gt 0 ] || continue
    n=$((n + 1))
    if [ "${only:-0}" -gt 0 ]; then
      /usr/bin/printf 'phase 2: %s runs its %s deferred timing arm(s) and %s phase-only arm(s)\n' "$s" "$deferred" "$only"
    else
      /usr/bin/printf 'phase 2: %s runs its %s deferred timing arm(s)\n' "$s" "$deferred"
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

  for (( i = 0; i < ${#SUITES[@]}; i++ )); do lanes_report_suite "$i"; done
}

LANE_TESTS=(); LANE_LOAD=(); SUITE_LANE=()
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
if [ "$TOTAL_FAIL" -gt 0 ] || [ "${#FAILED_FILES[@]}" -gt 0 ]; then
  timing_arm_annotate "$TAS_END"
  exit 1
fi
timing_arm_annotate "$TAS_END"
exit 0
