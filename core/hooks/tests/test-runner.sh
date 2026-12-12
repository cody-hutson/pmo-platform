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

for test_file in *.test.sh; do
  [ -f "$test_file" ] || continue

  echo ""
  echo "----- running: $test_file -----"
  output="$(/bin/bash "$test_file" 2>&1)"
  rc=$?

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

  if [ "$rc" -ne 0 ] || [ "$fail" -gt 0 ]; then
    FAILED_FILES+=("$test_file")
  fi
done

echo ""
echo "========================================"
/usr/bin/printf 'AGGREGATE: PASS=%d  FAIL=%d\n' "$TOTAL_PASS" "$TOTAL_FAIL"
if [ "${#FAILED_FILES[@]}" -gt 0 ]; then
  echo "Failed files:"
  for f in "${FAILED_FILES[@]}"; do
    echo "  - $f"
  done
fi
echo "========================================"

if [ "$TOTAL_FAIL" -gt 0 ] || [ "${#FAILED_FILES[@]}" -gt 0 ]; then
  exit 1
fi
exit 0
