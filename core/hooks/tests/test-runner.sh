#!/bin/bash
# test-runner.sh — run all *.test.sh files in this directory and aggregate results.
#
# Part of: the bypass-permissions-readiness hardening.
# Used by Engineering during hook changes; also runnable standalone.
#
# Exit code: 0 if all test files pass, 1 if any fail.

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
trap '[ -n "${MASTER_CFG_ROOT:-}" ] && /bin/rm -rf "$MASTER_CFG_ROOT"; [ -n "${TAS_TALLY:-}" ] && /bin/rm -f "$TAS_TALLY"' EXIT
# shellcheck disable=SC1091  # sourced from the layout at run time
if [ -n "$TAS_TALLY" ] && [ -r "${TESTS_DIR}/timing-arm-selection.sh" ] \
   && . "${TESTS_DIR}/timing-arm-selection.sh" 2>/dev/null && type timing_arm_decide >/dev/null 2>&1; then
  timing_arm_decide "$TESTS_DIR"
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

for test_file in *.test.sh; do
  [ -f "$test_file" ] || continue

  echo ""
  echo "----- running: $test_file -----"
  tas_from=0
  [ -n "$TAS_TALLY" ] && tas_from="$(/usr/bin/awk 'END { print NR }' "$TAS_TALLY" 2>/dev/null || echo 0)"
  output="$(/bin/bash "$test_file" 2>&1)"
  rc=$?
  read -r tas_n_eval tas_n_skip tas_n_excl <<< "$(timing_arm_counts "$TAS_TALLY" "$test_file" "${tas_from:-0}")"
  TAS_N=$((TAS_N + ${tas_n_eval:-0})); TAS_SKIPPED=$((TAS_SKIPPED + ${tas_n_skip:-0})); TAS_EXCLUDED=$((TAS_EXCLUDED + ${tas_n_excl:-0}))
  # This suite's own skip lines are counted here, before the summary is read, so a suite that
  # crashes after skipping arms (its output is echoed whole below) does not also read as a
  # selection inconsistency. Only lines whose suite field is this suite's own name count, so a
  # suite that prints another suite's skip line (the selection's own tests, say) cannot add to
  # the count the check after the loop compares.
  tas_k="$(/usr/bin/awk -v p="timing-arm skip: ${test_file} " 'index($0, p) == 1 { n++ } END { print n + 0 }' <<<"$output")"
  TAS_LINES=$((TAS_LINES + ${tas_k:-0}))

  # Parse the summary line. A suite's output reaches grep by here-string, never as an
  # argument to an external printf: Linux caps one argument at 128 KiB, and a suite
  # whose output passed that (block-destructive's does) failed the exec, lost its
  # summary line and was reported as having none — so none of its assertions were
  # counted. The RESIDUAL and FAIL pass-throughs below read it the same way.
  summary="$(/usr/bin/grep -E '^Total: [0-9]+  PASS: [0-9]+  FAIL: [0-9]+' <<<"$output" | /usr/bin/tail -1)"
  if [ -z "$summary" ]; then
    echo "ERROR: $test_file produced no summary line"
    echo "$output"
    TOTAL_FAIL=$((TOTAL_FAIL + 1))
    FAILED_FILES+=("$test_file (no summary)")
    continue
  fi

  pass="$(/usr/bin/printf '%s' "$summary" | /usr/bin/grep -oE 'PASS: [0-9]+' | /usr/bin/grep -oE '[0-9]+')"
  fail="$(/usr/bin/printf '%s' "$summary" | /usr/bin/grep -oE 'FAIL: [0-9]+' | /usr/bin/grep -oE '[0-9]+')"

  TOTAL_PASS=$((TOTAL_PASS + pass))
  TOTAL_FAIL=$((TOTAL_FAIL + fail))

  /usr/bin/printf '%s — %s\n' "$test_file" "$summary"

  # RESIDUAL pass-through. A suite's full output is captured above and, on every run
  # that yields a summary line, discarded — i.e. on every pass AND every ordinary
  # fail. Only a crash reaches the no-summary branch that echoes it. That made the
  # RESIDUAL disclosure — whose entire purpose is to qualify a GREEN run, so that a
  # passing suite is never read as a total guarantee — unreachable at exactly the
  # moment it is meant to speak, while three artifacts (including a ratifying ADR)
  # asserted it printed on every run. True locally, false at the authoritative
  # runner. Forward the lines so the claim and the behaviour agree.
  /usr/bin/grep -E '^RESIDUAL' <<<"$output" || true

  # MEASURED pass-through, by the same mechanism. A timing family's ratio arms print one
  # MEASURED line per run — its readings as fractions of their bounds, no seconds and no
  # sizes — and a green run discards every PASS line, so without this the margin a family
  # holds at the authoritative runner is never seen until the run that crosses it.
  /usr/bin/grep -E '^MEASURED:' <<<"$output" || true

  # FAIL pass-through, for the same reason and by the same mechanism. A summary line
  # reports HOW MANY assertions failed and never WHICH, so an ordinary red run at the
  # authoritative runner said "FAIL: 3" and discarded the three messages naming the
  # hook, the fixture state, the exit code and the stderr. Without these lines a red run
  # is diagnosable only by reproducing it locally — the layout helper's documented
  # invocation, which takes several minutes — and a red CI result should not require
  # that. Forwarding costs nothing on a green run (no lines match) and is the difference
  # between a red CI result that can be acted on and one that can only be re-run.
  /usr/bin/grep -E '^FAIL' <<<"$output" || true

  # Timing-arm skip pass-through: each arm this suite skipped (counted above), so the log names
  # every arm the run left out.
  /usr/bin/awk -v p="timing-arm skip: ${test_file} " 'index($0, p) == 1' <<<"$output"

  if [ "$rc" -ne 0 ] || [ "$fail" -gt 0 ]; then
    FAILED_FILES+=("$test_file")
  fi
done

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
