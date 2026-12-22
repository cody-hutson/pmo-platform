#!/bin/bash
# shellcheck disable=SC2016  # the child programs are single-quoted by design
# timing-arm-selection.test.sh — the timing-arm selection's own arms (TAS-*).
#
# Covers core/hooks/tests/timing-arm-selection.sh and its use by test-runner.sh: the decision
# over constructed layouts (every reason, both verdicts), the proven-base read against a fake gh
# (which run it relies on, and every read that fails), the per-arm guard (skip line, defect
# exclusion, tally), the counts and their consistency check, the runner's report end to end over
# a constructed tests dir holding only fake suites, the Linux checker's verdict on that report,
# where the defect list is found, the live layout's input set, the runner's split run (its two
# halves, their manifests, and the join that reads them as one run, with each case it fails closed
# on), the launch set read from the files, and the enrolment in the five hook suites that carry
# timing arms.
#
# It never touches the live selection. The variables the runner exported are set aside before
# any arm runs, and every arm runs the library or the runner in a child with its own; TAS-ISOLATION
# proves it, against a control that shows the probe sees a leak.
#
# Runs standalone (bash core/hooks/tests/timing-arm-selection.test.sh) or under test-runner.sh.
# Platform: macOS / Linux. bash 3.2-safe (no associative arrays).

set -u

HERE="$(cd "$(dirname "$0")" && pwd -P)"
LIB="${HERE}/timing-arm-selection.sh"
SUITE="${0##*/}"
PASS=0
FAIL=0
pass() { PASS=$((PASS + 1)); /usr/bin/printf 'PASS: %s\n' "$1"; }
fail() { FAIL=$((FAIL + 1)); /usr/bin/printf 'FAIL: %s\n' "$1"; }
# check <name> <got> <want>
check() {
  if [ "$2" = "$3" ]; then pass "$1"; else fail "$1: got [$2], want [$3]"; fi
}

# The live selection, as the runner exported it, is set aside: no arm below can write to its
# tally or print into its skip-line stream.
LIVE_TALLY="${PMO_HOOK_TIMING_TALLY:-}"
LIVE_ROWS=-1
if [ -n "$LIVE_TALLY" ] && [ -r "$LIVE_TALLY" ]; then
  LIVE_ROWS="$(/usr/bin/awk 'END { print NR }' "$LIVE_TALLY")"
fi
unset PMO_HOOK_TIMING_ARMS PMO_HOOK_TIMING_TALLY PMO_HOOK_TIMING_DEFECTS PMO_HOOK_TIMING_BASE \
      PMO_HOOK_TIMING_RELIED PMO_HOOK_CHANGED_FILES PMO_HOOK_CHANGE_BASE PMO_HOOK_CHANGE_STEP \
      PMO_HOOK_BASE_PROOF TAS_AWK PMO_HOOK_PHASE PMO_HOOK_LANES
# So are the CI run's own variables: an arm that needs one sets it for its fixture alone, and no
# fixture runner or checker below writes into the real run's step summary.
unset GITHUB_ACTIONS GITHUB_EVENT_NAME GITHUB_RUN_ATTEMPT GITHUB_STEP_SUMMARY

if [ ! -r "$LIB" ]; then
  fail "TAS-PRECOND: the selection library is not readable beside this suite"
  /usr/bin/printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
  exit 1
fi

W="$(mktemp -d 2>/dev/null)" || W=""
if [ -z "$W" ] || [ ! -d "$W" ]; then
  fail "TAS-PRECOND: no scratch directory"
  /usr/bin/printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
  exit 1
fi
trap '/bin/rm -rf "$W"' EXIT

# clean <command...> — run a command with no CI variable in its environment, and no local suite
# filter: a runner this suite starts runs its own fixture suites, whatever named this suite.
clean() {
  /usr/bin/env -u GITHUB_ACTIONS -u GITHUB_EVENT_NAME -u GITHUB_RUN_ATTEMPT -u GITHUB_STEP_SUMMARY -u PMO_HOOK_SUITES \
    -u PMO_HOOK_SPLIT -u PMO_HOOK_SPLIT_OUT -u PMO_HOOK_SPLIT_IN -u PMO_HOOK_JOB -u PMO_HOOK_TREE -u PMO_HOOK_TREE_RELIED_ON \
    -u PMO_HOOK_JOIN_CORRECTNESS_RESULT -u PMO_HOOK_JOIN_TIMING_RESULT -u PMO_HOOK_JOIN_TREE -u PMO_HOOK_JOIN_TREE_RELIED_ON "$@"
}
# lines <file> <line...> — write each line to <file>.
lines() {
  local f="$1"; shift
  : > "$f"
  for l in "$@"; do /usr/bin/printf '%s\n' "$l" >> "$f"; done
}
TAB="$(/usr/bin/printf '\t')"
URL="https://github.com/o/r/actions/runs/1/job/2"
OK="success ${URL}"

# ── Fixtures: a source root holding a defect list, and a layout pointing at it ──
R="${W}/repo"
/bin/mkdir -p "${R}/core/hooks/tests"
lines "${R}/core/hooks/tests/linux-known-failures.txt" \
  "# suite|arm|class|reason" \
  "fake.test.sh|TA-DEF:|defect|a fixture defect" \
  "fake.test.sh|TA-PRE [|defect|a fixture defect, named by prefix" \
  "fake.test.sh|TA-TIM:|timing|a fixture timing row" \
  "other.test.sh|TA-1:|defect|another suite's defect"
L="${W}/layout"
/bin/mkdir -p "$L"
/usr/bin/printf '%s\n' "$R" > "${L}/.source-repo-root"
lines "${L}/.layout-digest" \
  ".claude/hooks/block-x.sh${TAB}h${TAB}core/hooks/block-x.sh${TAB}h" \
  ".claude/hooks/lib/y.sh${TAB}h${TAB}core/hooks/lib/y.sh${TAB}h" \
  ".claude/a.txt${TAB}h${TAB}core/config/allowlists/a.txt${TAB}h" \
  ".claude/b.sh${TAB}h${TAB}core/deploy/lib-instance-path.sh${TAB}h" \
  ".claude/c.py${TAB}h${TAB}core/deploy/tools/c.py${TAB}h" \
  ".claude/r.md${TAB}h${TAB}core/rules/bypass-mode-readiness.md${TAB}h" \
  ".claude/s.txt${TAB}h${TAB}-${TAB}-" \
  "-${TAB}-${TAB}core/hooks/tests/setup-ci-layout.sh${TAB}h" \
  "-${TAB}-${TAB}core/deploy/composition-surface-manifest.sh${TAB}h"

# decide <dir> [VAR=value ...] — "<verdict> <reason>" from timing_arm_decide over <dir>.
decide() {
  local d="$1"; shift
  clean "$@" /bin/bash -c '. "$1" && timing_arm_decide "$2" && /usr/bin/printf "%s %s\n" "$TAS_VERDICT" "$TAS_REASON"' tas "$LIB" "$d" 2>&1
}
PR="GITHUB_ACTIONS=true"
EV="GITHUB_EVENT_NAME=pull_request"

lines "${W}/disjoint" "core/deploy/tests/x"
lines "${W}/hook" "core/hooks/lib/new.sh"
lines "${W}/blank" "" ""

# ── The decision: every reason, and each rule's precedence over the next ──
check "TAS-NOLIST: no change list runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_BASE_PROOF=$OK")" "run no-change-list"
check "TAS-NOLIST-EMPTYVAR: an empty change-list variable runs every arm" \
  "$(decide "$L" "$PR" "$EV" PMO_HOOK_CHANGED_FILES= "PMO_HOOK_BASE_PROOF=$OK")" "run no-change-list"
check "TAS-STEPFAILED: a failed change-list step runs every arm, with its own reason" \
  "$(decide "$L" "$PR" "$EV" PMO_HOOK_CHANGE_STEP=failure "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "run change-list-step-failed"
check "TAS-STEPFAILED-NOLIST: a failed step is told apart from an absent list" \
  "$(decide "$L" "$PR" "$EV" PMO_HOOK_CHANGE_STEP=failure "PMO_HOOK_BASE_PROOF=$OK")" "run change-list-step-failed"
check "TAS-UNREADABLE: an unreadable change list runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/missing" "PMO_HOOK_BASE_PROOF=$OK")" "run change-list-unreadable"
check "TAS-EMPTY: a change list naming no path runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/blank" "PMO_HOOK_BASE_PROOF=$OK")" "run empty-change-list"

L2="${W}/nodigest"; /bin/mkdir -p "$L2"; /usr/bin/printf '%s\n' "$R" > "${L2}/.source-repo-root"
check "TAS-NODIGEST: a layout with no digest runs every arm" \
  "$(decide "$L2" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "run input-set-unreadable"
L3="${W}/nosrc"; /bin/mkdir -p "$L3"; /usr/bin/printf '%s\n' "$R" > "${L3}/.source-repo-root"
lines "${L3}/.layout-digest" ".claude/s.txt${TAB}h${TAB}-${TAB}-"
check "TAS-NOSRC: a digest that records no source runs every arm" \
  "$(decide "$L3" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "run input-set-unreadable"
L4="${W}/nodefects"; /bin/mkdir -p "$L4"; /bin/cp "${L}/.layout-digest" "${L4}/.layout-digest"
check "TAS-NODEFECTLIST: a layout whose defect list cannot be found runs every arm" \
  "$(decide "$L4" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "run defect-list-unreadable"

check "TAS-NOTPR: a push runs every arm, even with a change list and a proven base" \
  "$(decide "$L" "$PR" GITHUB_EVENT_NAME=push "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "run not-a-pull-request"
check "TAS-NOTPR-SCHEDULE: a scheduled run runs every arm" \
  "$(decide "$L" "$PR" GITHUB_EVENT_NAME=schedule "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "run not-a-pull-request"
check "TAS-NOTPR-NOEVENT: on CI with no event named, every arm runs" \
  "$(decide "$L" "$PR" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "run not-a-pull-request"
check "TAS-NOTPR-FIRST: the event rule holds before a failed change-list step" \
  "$(decide "$L" "$PR" GITHUB_EVENT_NAME=push PMO_HOOK_CHANGE_STEP=skipped "PMO_HOOK_BASE_PROOF=$OK")" "run not-a-pull-request"

check "TAS-SELECTOR-ERROR: a matcher that fails runs every arm" \
  "$(decide "$L" "$PR" "$EV" TAS_AWK=/usr/bin/false "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "run selector-error"
check "TAS-SELECTOR-MISSING: a matcher that cannot be started runs every arm" \
  "$(decide "$L" "$PR" "$EV" "TAS_AWK=${W}/no-such-awk" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "run selector-error"

n=0
for p in "/etc/passwd" "core/../core/hooks/x.sh" "core//deploy/x" '"core/hooks/caf\303\251.sh"' "./core/x" "core/deploy/tests/."; do
  n=$((n + 1))
  lines "${W}/unknown${n}" "core/deploy/tests/x" "$p"
  check "TAS-UNKNOWN-${n}: a path that is not plain and repository-relative runs every arm ($p)" \
    "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/unknown${n}" "PMO_HOOK_BASE_PROOF=$OK")" "run unclassifiable-path"
done

check "TAS-HOOK: a path under core/hooks/lib/ runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/hook" "PMO_HOOK_BASE_PROOF=$OK")" "run hook-input-changed"
lines "${W}/newhook" "core/hooks/block-new.sh"
check "TAS-HOOK-NEW: a new file directly under core/hooks/ runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/newhook" "PMO_HOOK_BASE_PROOF=$OK")" "run hook-input-changed"
lines "${W}/digest" "core/deploy/lib-instance-path.sh"
check "TAS-DIGEST: a source the digest records, under a module root, runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/digest" "PMO_HOOK_BASE_PROOF=$OK")" "run hook-input-changed"
lines "${W}/prefix" "core/deploy/tools/gone.py"
check "TAS-PREFIX: a deleted file beside a recorded source runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/prefix" "PMO_HOOK_BASE_PROOF=$OK")" "run hook-input-changed"
lines "${W}/prefix2" "core/config/allowlists/new.txt"
check "TAS-PREFIX-2: a new file beside a recorded allowlist runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/prefix2" "PMO_HOOK_BASE_PROOF=$OK")" "run hook-input-changed"
lines "${W}/workflow" ".github/workflows/install-tests.yml"
check "TAS-WORKFLOW: the workflow runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/workflow" "PMO_HOOK_BASE_PROOF=$OK")" "run hook-input-changed"
/usr/bin/printf 'core/deploy/tests/x\r\ncore/hooks/lib/y.sh\r\n' > "${W}/crlf"
check "TAS-CRLF: a CRLF change list is read line by line" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/crlf" "PMO_HOOK_BASE_PROOF=$OK")" "run hook-input-changed"
lines "${W}/mixed" "core/deploy/tests/x" "docs/a.md" "core/hooks/tests/linux-known-failures.txt"
check "TAS-MIXED: one input among other paths runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/mixed" "PMO_HOOK_BASE_PROOF=$OK")" "run hook-input-changed"
lines "${W}/roots" "core/deploy/other.sh" "core/rules/other.md" "core/hooksx/a.sh"
check "TAS-ROOT: a path directly under a module root, or a look-alike of core/hooks/, is not an input" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/roots" "PMO_HOOK_BASE_PROOF=$OK")" "skip no-hook-input-changed"

check "TAS-DISJOINT: a change list naming no input skips, on a proven base" \
  "$(decide "$L" "$PR" "$EV" PMO_HOOK_CHANGE_STEP=success "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "skip no-hook-input-changed"
check "TAS-DISJOINT-LOCAL: a local rehearsal skips the same way" \
  "$(decide "$L" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")" "skip no-hook-input-changed"

for proof in "failure ${URL}" "cancelled ${URL}" "timed_out ${URL}" "none"; do
  check "TAS-BASE-UNPROVEN: a base that did not succeed runs every arm (${proof%% *})" \
    "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$proof")" "run base-unproven"
done
check "TAS-BASE-UNREADABLE-UNSET: no base answer runs every arm" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/disjoint")" "run base-unreadable"
n=0
for proof in "" "success" "success http://github.com/o/r/actions/runs/1/job/2" "garbage ${URL}" "success ${URL} trailing"; do
  n=$((n + 1))
  check "TAS-BASE-UNREADABLE-${n}: an answer that cannot be read runs every arm [${proof}]" \
    "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$proof")" "run base-unreadable"
done
check "TAS-BASE-AFTER-INPUT: an input change is reported before the base is read" \
  "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/hook" "PMO_HOOK_BASE_PROOF=failure ${URL}")" "run hook-input-changed"

# ── The proven-base read: which run the base-reader job relies on ──
# timing_arm_base_read as the workflow's `Timing-arm proven base` job runs it, under bash -e,
# against a fake gh that serves fixture replies through jq and fails on an endpoint it holds no
# reply for. Each case's outputs are handed on as the job hands them (empty when the read failed),
# then decided over the disjoint change list, so a case reads the verdict each timing job reads.
# Its layout's digest records out-of-tree sources as the live layout does: exact files under the
# two module roots, a schema, a rules fragment, an allowlist and deploy tools.
BL="${W}/base-layout"
/bin/mkdir -p "$BL"
/usr/bin/printf '%s\n' "$R" > "${BL}/.source-repo-root"
lines "${BL}/.layout-digest" \
  ".claude/hooks/block-x.sh${TAB}h${TAB}core/hooks/block-x.sh${TAB}h" \
  ".claude/hooks/lib/y.sh${TAB}h${TAB}core/hooks/lib/y.sh${TAB}h" \
  ".claude/egress-allowlist.txt${TAB}h${TAB}core/config/allowlists/egress-allowlist.txt${TAB}h" \
  ".claude/hooks/lib/lib-instance-path.sh${TAB}h${TAB}core/deploy/lib-instance-path.sh${TAB}h" \
  ".claude/hooks/lib/path-leak-patterns.sh${TAB}h${TAB}core/deploy/tools/path-leak-patterns.sh${TAB}h" \
  ".claude/hooks/lib/_frontmatter.py${TAB}h${TAB}core/deploy/tools/_frontmatter.py${TAB}h" \
  ".claude/schemas/entity-field-schemas.md${TAB}h${TAB}core/schemas/entity-field-schemas.md${TAB}h" \
  ".claude/rules/bypass-mode-readiness.md${TAB}h${TAB}core/rules/bypass-mode-readiness.md${TAB}h" \
  ".claude/rules/b/block-egress.md${TAB}h${TAB}core/rules/bypass-mode-readiness/block-egress.md${TAB}h" \
  "-${TAB}-${TAB}core/hooks/tests/setup-ci-layout.sh${TAB}h"
JQ="$(command -v jq 2>/dev/null)" || JQ=""
FGH="${W}/fake-gh"
/bin/mkdir -p "$FGH"
/bin/cat > "${FGH}/gh" <<'FAKEGH'
#!/bin/bash
# The fake gh: `gh api <endpoint> --jq <filter>` serves ${FAKE_GH_DIR}/<endpoint key>.json through
# jq -r, and exits 1 for an endpoint it holds no reply for. Each endpoint asked for is logged.
[ "$#" -eq 4 ] && [ "$1" = api ] && [ "$3" = --jq ] || exit 2
/usr/bin/printf '%s\n' "$2" >> "${FAKE_GH_DIR}/calls"
key="$(/usr/bin/printf '%s' "$2" | /usr/bin/tr -c 'A-Za-z0-9.' '_')"
[ -r "${FAKE_GH_DIR}/${key}.json" ] || exit 1
exec "$FAKE_JQ" -r "$4" "${FAKE_GH_DIR}/${key}.json"
FAKEGH
/bin/chmod +x "${FGH}/gh"
# br_sha <hex digit> — a 40-character SHA of that digit.
br_sha() { /usr/bin/printf '%040d' 0 | /usr/bin/tr 0 "$1"; }
BB="$(br_sha b)"; BM="$(br_sha c)"; HS="$(br_sha 1)"; HE="$(br_sha 2)"; HO="$(br_sha 3)"; HN="$(br_sha 4)"; HY="$(br_sha 5)"; HT="$(br_sha 6)"
RUNS_EP="repos/o/r/actions/workflows/install-tests.yml/runs?branch=main&status=completed&per_page=40"
# br_reply <fixture> <endpoint> <json> — the fake gh's reply for <endpoint>.
br_reply() { /usr/bin/printf '%s\n' "$3" > "${1}/$(/usr/bin/printf '%s' "$2" | /usr/bin/tr -c 'A-Za-z0-9.' '_').json"; }
# br_fixture <name> — a fixture whose merge commit's first parent is the base.
br_fixture() {
  local fx="${W}/br-$1"
  /bin/mkdir -p "$fx"
  br_reply "$fx" "repos/o/r/commits/${BM}" "{\"sha\":\"${BM}\",\"parents\":[{\"sha\":\"${BB}\"},{\"sha\":\"$(br_sha d)\"}]}"
  /usr/bin/printf '%s\n' "$fx"
}
# br_runs <fixture> <id>:<head>... — main's completed runs, newest first, each a push.
br_runs() {
  local fx="$1" j="" r; shift
  for r in "$@"; do j="${j:+${j},}{\"id\":${r%%:*},\"event\":\"push\",\"head_sha\":\"${r#*:}\"}"; done
  br_reply "$fx" "$RUNS_EP" "{\"workflow_runs\":[${j}]}"
}
# br_jobs <fixture> <id> [<macOS timing> <join> <Linux>] — the run's three jobs and their conclusions
# (default success), each having run its harness step; a conclusion "-" leaves that job out.
br_jobs() {
  local fx="$1" id="$2" tc="${3:-success}" jc="${4:-success}" lc="${5:-success}" j=""
  [ "$tc" = - ] || j="{\"name\":\"Hook timing arms (macOS)\",\"conclusion\":\"${tc}\",\"html_url\":\"https://github.com/o/r/actions/runs/${id}/job/1\",\"steps\":[{\"name\":\"Run hook test harness, phase 2 (timing arms)\",\"conclusion\":\"${tc}\"}]}"
  [ "$jc" = - ] || j="${j:+${j},}{\"name\":\"Hook harness phase join\",\"conclusion\":\"${jc}\",\"html_url\":\"https://github.com/o/r/actions/runs/${id}/job/2\",\"steps\":[]}"
  [ "$lc" = - ] || j="${j:+${j},}{\"name\":\"Hook test harness (Linux)\",\"conclusion\":\"${lc}\",\"html_url\":\"https://github.com/o/r/actions/runs/${id}/job/3\",\"steps\":[{\"name\":\"Run hook test harness against materialized deployed layout\",\"conclusion\":\"${lc}\"}]}"
  br_reply "$fx" "repos/o/r/actions/runs/${id}/jobs?per_page=100" "{\"jobs\":[${j}]}"
}
# br_compare <fixture> <head> <behind_by> <path>... — the comparison of <head> with the base.
br_compare() {
  local fx="$1" h="$2" behind="$3" j="" p; shift 3
  for p in "$@"; do j="${j:+${j},}{\"filename\":\"${p}\"}"; done
  br_reply "$fx" "repos/o/r/compare/${h}...${BB}" "{\"behind_by\":${behind},\"files\":[${j}]}"
}
# br_read <fixture> [<tests dir>] [VAR=value ...] — runs the read; prints its exit (0 or 1), the
# lines it wrote to GITHUB_OUTPUT and the two outputs as the job hands them on: empty when it failed.
br_read() {
  local fx="$1" td="$BL" rc=0 mac="" lin="" n; shift
  case "${1:-}" in /*) td="$1"; shift ;; esac
  : > "${fx}/out"; : > "${fx}/calls"
  clean "PATH=${FGH}:${PATH}" "FAKE_GH_DIR=${fx}" "FAKE_JQ=${JQ}" REPO=o/r "BASE_SHA=${BB}" "MERGE_SHA=${BM}" \
    "GITHUB_OUTPUT=${fx}/out" "$@" /bin/bash -e -c '. "$1"; timing_arm_base_read "$2"' tas "$LIB" "$td" \
    > "${fx}/log" 2>&1 || rc=1
  n="$(/usr/bin/awk 'END { print NR }' "${fx}/out")"
  if [ "$rc" -eq 0 ]; then
    mac="$(/usr/bin/sed -n 's/^macos=//p' "${fx}/out")"; lin="$(/usr/bin/sed -n 's/^linux=//p' "${fx}/out")"
  fi
  /usr/bin/printf '%s\n' "$mac" > "${fx}/handed-macos"; /usr/bin/printf '%s\n' "$lin" > "${fx}/handed-linux"
  /usr/bin/printf 'rc=%s out=%s macos=[%s] linux=[%s]\n' "$rc" "$n" "$mac" "$lin"
}
# br_handed <fixture> — the two timing jobs' decisions over what the read handed them.
br_handed() {
  /usr/bin/printf 'macOS:%s Linux:%s\n' \
    "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$(/bin/cat "${1}/handed-macos")")" \
    "$(decide "$L" "$PR" "$EV" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$(/bin/cat "${1}/handed-linux")")"
}
# br_url <run id> <job> — the attempt-specific job URL the fixture serves.
br_url() { /usr/bin/printf 'https://github.com/o/r/actions/runs/%s/job/%s' "$1" "$2"; }
NONE="rc=0 out=2 macos=[none] linux=[none]"
UNPROVEN="macOS:run base-unproven Linux:run base-unproven"
UNREADABLE="rc=1 out=0 macos=[] linux=[]"
UNREADABLE_D="macOS:run base-unreadable Linux:run base-unreadable"
SKIPS="macOS:skip no-hook-input-changed Linux:skip no-hook-input-changed"

if [ -z "$JQ" ]; then
  fail "TAS-BASEREAD-PRECOND: no jq on PATH to serve the fake gh's replies"
else
  # A stale run: its head is not the base, and its hook inputs differ from the base's.
  fx="$(br_fixture stale)"; br_runs "$fx" "11:${HS}"; br_jobs "$fx" 11
  br_compare "$fx" "$HS" 0 "core/hooks/lib/y.sh" ".github/workflows/install-tests.yml" "docs/a.md"
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-STALE: a run that tested other hook inputs is not relied on, and every arm runs" \
    "${got} $(br_handed "$fx")" "${NONE} ${UNPROVEN}"
  check "TAS-BASEREAD-STALE-JOBS: and its jobs are never read" \
    "$(/usr/bin/grep -c 'actions/runs/11/jobs' "${fx}/calls")" "0"

  # A run on the base commit itself: relied on, with no comparison asked for.
  fx="$(br_fixture basehead)"; br_runs "$fx" "12:${BB}"; br_jobs "$fx" 12
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-BASEHEAD: a run whose head is the base is relied on" \
    "${got} $(br_handed "$fx")" "rc=0 out=2 macos=[success $(br_url 12 1)] linux=[success $(br_url 12 3)] ${SKIPS}"
  check "TAS-BASEREAD-BASEHEAD-NOCOMPARE: and needs no comparison" "$(/usr/bin/grep -c '/compare/' "${fx}/calls")" "0"

  # A run on another commit whose differing paths are no hook-layout input.
  fx="$(br_fixture sameinputs)"; br_runs "$fx" "13:${HE}"; br_jobs "$fx" 13
  br_compare "$fx" "$HE" 0 "docs/a.md" "core/deploy/tests/x"
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-SAMEINPUTS: a run on another commit with the base's hook inputs is relied on" \
    "${got} $(br_handed "$fx")" "rc=0 out=2 macos=[success $(br_url 13 1)] linux=[success $(br_url 13 3)] ${SKIPS}"

  # The out-of-tree inputs: core/hooks and the workflow equal the base's, one other input differs.
  n=0
  for p in core/deploy/lib-instance-path.sh core/deploy/tools/path-leak-patterns.sh core/deploy/tools/new-tool.py \
           core/schemas/entity-field-schemas.md core/rules/bypass-mode-readiness.md \
           core/rules/bypass-mode-readiness/block-egress.md core/config/allowlists/new-allowlist.txt; do
    n=$((n + 1))
    fx="$(br_fixture "outoftree${n}")"; br_runs "$fx" "14:${HO}"; br_jobs "$fx" 14
    br_compare "$fx" "$HO" 0 "docs/a.md" "$p"
    got="$(br_read "$fx")"
    check "TAS-BASEREAD-OUTOFTREE-${n}: a run whose core/hooks and workflow match but whose ${p} differs is not relied on" \
      "${got} $(br_handed "$fx")" "${NONE} ${UNPROVEN}"
  done
  # Its pair: a path under a module root that is no source of the layout is no input.
  fx="$(br_fixture rootexact)"; br_runs "$fx" "15:${HN}"; br_jobs "$fx" 15
  br_compare "$fx" "$HN" 0 "core/deploy/other.sh" "core/rules/other.md"
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-ROOT-EXACT: a run differing only in a non-source path under core/deploy or core/rules is relied on" \
    "${got} $(br_handed "$fx")" "rc=0 out=2 macos=[success $(br_url 15 1)] linux=[success $(br_url 15 3)] ${SKIPS}"
  # A rename lists its old path: an input moved away is a difference.
  fx="$(br_fixture rename)"; br_runs "$fx" "16:${HO}"; br_jobs "$fx" 16
  br_reply "$fx" "repos/o/r/compare/${HO}...${BB}" \
    '{"behind_by":0,"files":[{"filename":"docs/moved.md","previous_filename":"core/schemas/entity-field-schemas.md","status":"renamed"}]}'
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-RENAME: a run before an input was renamed away is not relied on" "${got} $(br_handed "$fx")" "${NONE} ${UNPROVEN}"

  # The search goes on past a run it does not rely on.
  fx="$(br_fixture continue)"; br_runs "$fx" "21:${HS}" "22:${HE}"; br_jobs "$fx" 21; br_jobs "$fx" 22
  br_compare "$fx" "$HS" 0 "core/hooks/block-x.sh"; br_compare "$fx" "$HE" 0 "docs/a.md"
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-CONTINUE: a stale newest run is passed over for an older run of the base's inputs" \
    "${got} $(br_handed "$fx")" "rc=0 out=2 macos=[success $(br_url 22 1)] linux=[success $(br_url 22 3)] ${SKIPS}"
  # A run on a commit the base does not contain: the comparison lists none of what it tested.
  fx="$(br_fixture newer)"; br_runs "$fx" "23:${HY}"; br_jobs "$fx" 23
  br_compare "$fx" "$HY" 2
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-NEWER: a run on a commit the base does not contain is not relied on" "${got} $(br_handed "$fx")" "${NONE} ${UNPROVEN}"
  # A comparison at the API's cap of 300 paths may hold more than it lists.
  fx="$(br_fixture cap)"; br_runs "$fx" "24:${HT}"; br_jobs "$fx" 24
  cap=(); i=0
  while [ "$i" -lt 300 ]; do i=$((i + 1)); cap+=("docs/p${i}.md"); done
  br_compare "$fx" "$HT" 0 "${cap[@]}"
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-CAP: a comparison at the 300-path cap is not relied on" "${got} $(br_handed "$fx")" "${NONE} ${UNPROVEN}"
  # One head read once: a later run on a head already found stale stays passed over.
  fx="$(br_fixture cache)"; br_runs "$fx" "31:${HS}" "32:${BB}" "33:${HS}" "34:${HE}"
  br_jobs "$fx" 31; br_jobs "$fx" 32 - - success; br_jobs "$fx" 33; br_jobs "$fx" 34
  br_compare "$fx" "$HS" 0 "core/hooks/block-x.sh"; br_compare "$fx" "$HE" 0 "docs/a.md"
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-CACHE: a run on a head already found stale is passed over, after a run on the base" \
    "$got" "rc=0 out=2 macos=[success $(br_url 34 1)] linux=[success $(br_url 32 3)]"
  # The macOS join rule: a timing job that passed beside a join that did not is no proven base.
  fx="$(br_fixture join)"; br_runs "$fx" "41:${BB}"; br_jobs "$fx" 41 success failure success
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-JOIN: the macOS base reads failure beside a join that did not succeed" \
    "${got} $(br_handed "$fx")" "rc=0 out=2 macos=[failure $(br_url 41 1)] linux=[success $(br_url 41 3)] macOS:run base-unproven Linux:skip no-hook-input-changed"
  # The change list's base: a merge commit whose first parent is not the base relies on no run.
  fx="$(br_fixture parent)"; br_runs "$fx" "42:${BB}"; br_jobs "$fx" 42
  br_reply "$fx" "repos/o/r/commits/${BM}" "{\"sha\":\"${BM}\",\"parents\":[{\"sha\":\"$(br_sha e)\"},{\"sha\":\"$(br_sha d)\"}]}"
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-PARENT: a merge commit whose first parent is not the base relies on no run" \
    "${got} $(br_handed "$fx")" "${NONE} ${UNPROVEN}"

  # A read that fails leaves the outputs empty, and every arm runs.
  fx="$(br_fixture fail-runs)"; br_jobs "$fx" 12
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-FAIL-RUNS: a failed runs read leaves the outputs empty" "${got} $(br_handed "$fx")" "${UNREADABLE} ${UNREADABLE_D}"
  fx="$(br_fixture fail-jobs)"; br_runs "$fx" "12:${BB}"
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-FAIL-JOBS: a failed jobs read leaves the outputs empty" "${got} $(br_handed "$fx")" "${UNREADABLE} ${UNREADABLE_D}"
  fx="$(br_fixture fail-compare)"; br_runs "$fx" "13:${HE}"; br_jobs "$fx" 13
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-FAIL-COMPARE: a failed comparison leaves the outputs empty" "${got} $(br_handed "$fx")" "${UNREADABLE} ${UNREADABLE_D}"
  fx="$(br_fixture fail-compare-shape)"; br_runs "$fx" "13:${HE}"; br_jobs "$fx" 13
  br_reply "$fx" "repos/o/r/compare/${HE}...${BB}" '{"behind_by":0}'
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-FAIL-COMPARE-SHAPE: a comparison with no file list leaves the outputs empty" \
    "${got} $(br_handed "$fx")" "${UNREADABLE} ${UNREADABLE_D}"
  fx="$(br_fixture fail-commit)"; br_runs "$fx" "12:${BB}"; br_jobs "$fx" 12
  /bin/rm -f "${fx}/"*commits*.json
  got="$(br_read "$fx")"
  check "TAS-BASEREAD-FAIL-COMMIT: a failed read of the merge commit leaves the outputs empty" \
    "${got} $(br_handed "$fx")" "${UNREADABLE} ${UNREADABLE_D}"
  fx="$(br_fixture fail-basesha)"; br_runs "$fx" "12:${BB}"; br_jobs "$fx" 12
  got="$(br_read "$fx" BASE_SHA=main)"
  check "TAS-BASEREAD-FAIL-BASESHA: a base that is not a full SHA leaves the outputs empty" \
    "${got} $(br_handed "$fx")" "${UNREADABLE} ${UNREADABLE_D}"
  fx="$(br_fixture fail-digest)"; br_runs "$fx" "12:${BB}"; br_jobs "$fx" 12
  /bin/mkdir -p "${W}/no-digest"
  got="$(br_read "$fx" "${W}/no-digest")"
  check "TAS-BASEREAD-FAIL-DIGEST: a layout with no digest leaves the outputs empty" \
    "${got} $(br_handed "$fx")" "${UNREADABLE} ${UNREADABLE_D}"

  # The live layout: a source it draws from outside core/hooks is bound, as the base-reader job
  # binds it. The source is read from the layout's own digest, never named here.
  live_src=""
  [ -r "${HERE}/.layout-digest" ] && live_src="$(/usr/bin/awk -F '\t' \
    '$3 != "" && $3 != "-" && index($3, "core/hooks/") != 1 { print $3; exit }' "${HERE}/.layout-digest")"
  if [ -n "$live_src" ]; then
    fx="$(br_fixture live)"; br_runs "$fx" "51:${HO}"; br_jobs "$fx" 51
    br_compare "$fx" "$HO" 0 "$live_src"
    got="$(br_read "$fx" "$HERE")"
    check "TAS-BASEREAD-LIVE: over this layout, a run whose ${live_src} differs is not relied on" "$got" "$NONE"
  elif [ -r "${HERE}/.layout-digest" ]; then
    /usr/bin/printf 'RESIDUAL: TAS-BASEREAD-LIVE not evaluated here: this layout draws no source from outside core/hooks\n'
  else
    /usr/bin/printf 'RESIDUAL: TAS-BASEREAD-LIVE not evaluated here: no .layout-digest beside this suite (a source-tree run, not a materialized layout)\n'
  fi
fi

# ── The guard ──
G="${W}/guard"
/bin/mkdir -p "$G"
/bin/cat > "${G}/fake.test.sh" <<'GUARD'
set -u
. "$1"
shift
for l in "$@"; do
  if timing_arm_skip "$l"; then /usr/bin/printf 'S:%s\n' "$l"; else /usr/bin/printf 'R:%s\n' "$l"; fi
done
GUARD
DEFECTS="${R}/core/hooks/tests/linux-known-failures.txt"
guard() {
  clean "$@" /bin/bash "${G}/fake.test.sh" "$LIB" TA-1 TA-DEF "TA-PRE [C]" TA-DE TA-TIM TA-X 2>&1
}
# The two enrolled shapes, under the suites' own `set -u`: a loop cell's guard continues to the next
# cell, a single arm's guard returns from its function, and the suite goes on after both.
/bin/cat > "${G}/flow.test.sh" <<'FLOW'
set -u
. "$1"
n=0
for c in a b; do
  n=$(( n + 1 ))
  if timing_arm_skip "TA-L${n}"; then continue; fi
  /usr/bin/printf 'body %s\n' "$c"
done
tas_arm_one() {
  if timing_arm_skip "TA-ONE"; then return 0; fi
  /usr/bin/printf 'one\n'
}
tas_arm_one
/usr/bin/printf 'end %s\n' "$n"
FLOW
SKIPLINE="timing-arm skip: fake.test.sh TA-X: not run, no hook input changed since abcdef123456, and every arm passed in ${URL}"
out="$(guard PMO_HOOK_TIMING_ARMS=skip "PMO_HOOK_TIMING_TALLY=${W}/t1" "PMO_HOOK_TIMING_DEFECTS=${DEFECTS}" \
  PMO_HOOK_TIMING_BASE=abcdef123456 "PMO_HOOK_TIMING_RELIED=${URL}")"
marks="$(/usr/bin/printf '%s\n' "$out" | /usr/bin/awk '/^[RS]:/' | /usr/bin/tr '\n' ' ')"
check "TAS-GUARD-SKIP: skip mode skips every arm except the defect-named ones" \
  "$marks" "S:TA-1 R:TA-DEF R:TA-PRE [C] R:TA-DE S:TA-TIM S:TA-X "
check "TAS-DEFECT: an arm a defect row names runs in skip mode" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/awk '$0 == "R:TA-DEF"' | /usr/bin/wc -l | /usr/bin/tr -d ' ')" "1"
check "TAS-DEFECT-PREFIX: an arm whose label a defect row's arm prefixes runs" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/awk '$0 == "R:TA-PRE [C]"' | /usr/bin/wc -l | /usr/bin/tr -d ' ')" "1"
check "TAS-DEFECT-REVERSE: an arm whose label prefixes a defect row's arm runs" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/awk '$0 == "R:TA-DE"' | /usr/bin/wc -l | /usr/bin/tr -d ' ')" "1"
check "TAS-DEFECT-SUITE: another suite's defect row does not exclude an arm" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/awk '$0 == "S:TA-1"' | /usr/bin/wc -l | /usr/bin/tr -d ' ')" "1"
check "TAS-DEFECT-TIMING: a timing row does not exclude an arm" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/awk '$0 == "S:TA-TIM"' | /usr/bin/wc -l | /usr/bin/tr -d ' ')" "1"
check "TAS-LINE: the skip line's exact text" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/awk -v l="$SKIPLINE" '$0 == l' | /usr/bin/wc -l | /usr/bin/tr -d ' ')" "1"
check "TAS-LINE-COUNT: one skip line per skipped arm, and no other line starts that way" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/grep -c '^timing-arm skip: fake.test.sh ')" "3"
check "TAS-LINE-HYGIENE: no line carries PASS= or FAIL=, or starts like a verdict line" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/grep -cE 'PASS=|FAIL=|^(FAIL|RESIDUAL|AGGREGATE|-----)')" "0"
check "TAS-TALLY: one tally row per evaluation, suite field from the calling script" \
  "$(/usr/bin/tr '\t' '|' < "${W}/t1" | /usr/bin/tr '\n' ' ')" \
  "fake.test.sh|TA-1|skip fake.test.sh|TA-DEF|excluded fake.test.sh|TA-PRE [C]|excluded fake.test.sh|TA-DE|excluded fake.test.sh|TA-TIM|skip fake.test.sh|TA-X|skip "
out="$(guard PMO_HOOK_TIMING_ARMS=skip "PMO_HOOK_TIMING_TALLY=${W}/t2" "PMO_HOOK_TIMING_DEFECTS=${W}/missing")"
check "TAS-DEFECTS-UNREADABLE: an unreadable defect list makes every arm run" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/awk '/^[RS]:/' | /usr/bin/tr '\n' ' ')" "R:TA-1 R:TA-DEF R:TA-PRE [C] R:TA-DE R:TA-TIM R:TA-X "
out="$(guard PMO_HOOK_TIMING_ARMS=run "PMO_HOOK_TIMING_TALLY=${W}/t3" "PMO_HOOK_TIMING_DEFECTS=${DEFECTS}")"
check "TAS-GUARD-RUN: run mode runs every arm and prints no skip line" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/tr '\n' ' ')" "R:TA-1 R:TA-DEF R:TA-PRE [C] R:TA-DE R:TA-TIM R:TA-X "
check "TAS-GUARD-RUN-TALLY: run mode tallies each evaluation as run" \
  "$(/usr/bin/awk -F '\t' '$3 == "run"' "${W}/t3" | /usr/bin/wc -l | /usr/bin/tr -d ' ')" "6"
out="$(guard)"
check "TAS-GUARD-UNSET: with no mode set, every arm runs" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/tr '\n' ' ')" "R:TA-1 R:TA-DEF R:TA-PRE [C] R:TA-DE R:TA-TIM R:TA-X "
out="$(guard PMO_HOOK_TIMING_ARMS=skip "PMO_HOOK_TIMING_DEFECTS=${DEFECTS}")"
flow() { clean "$@" /bin/bash "${G}/flow.test.sh" "$LIB" 2>&1; }
check "TAS-GUARD-FLOW-RUN: in run mode both enrolled shapes run their arm" \
  "$(flow | /usr/bin/tr '\n' ';')" "body a;body b;one;end 2;"
check "TAS-GUARD-FLOW-SKIP: in skip mode a loop cell continues and a single arm returns, and the suite goes on" \
  "$(flow PMO_HOOK_TIMING_ARMS=skip "PMO_HOOK_TIMING_DEFECTS=${DEFECTS}" PMO_HOOK_TIMING_BASE=abcdef123456 "PMO_HOOK_TIMING_RELIED=${URL}" \
     | /usr/bin/sed 's/: not run.*$//' | /usr/bin/tr '\n' ';')" \
  "timing-arm skip: flow.test.sh TA-L1;timing-arm skip: flow.test.sh TA-L2;timing-arm skip: flow.test.sh TA-ONE;end 2;"
check "TAS-GUARD-NOTALLY: a suite run on its own skips and prints, and writes no tally" \
  "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/grep -c '^timing-arm skip: ')" "3"

# ── The counts and their consistency check ──
lines "${W}/tally" "a.test.sh${TAB}x${TAB}skip" "a.test.sh${TAB}y${TAB}excluded" "b.test.sh${TAB}z${TAB}skip" "a.test.sh${TAB}w${TAB}skip"
counts() { clean /bin/bash -c '. "$1" && timing_arm_counts "$2" "$3" "$4"' tas "$LIB" "$@"; }
check "TAS-COUNT: a suite's evaluations, skips and exclusions" "$(counts "${W}/tally" a.test.sh 0)" "3 2 1"
check "TAS-COUNT-SUITE: rows of another suite are not counted" "$(counts "${W}/tally" b.test.sh 0)" "1 1 0"
check "TAS-COUNT-FROM: only rows after those already read" "$(counts "${W}/tally" a.test.sh 2)" "1 1 0"
check "TAS-COUNT-NONE: no tally counts nothing" "$(counts "${W}/missing" a.test.sh 0)" "0 0 0"
consist() { clean /bin/bash -c '. "$1" && shift && timing_arm_consistency "$@" >/dev/null && echo ok || echo error' tas "$LIB" "$@"; }
check "TAS-CONSIST-RUN: run with nothing skipped agrees" "$(consist run 3 0 0 0)" "ok"
check "TAS-CONSIST-RUN-SKIPPED: run with a skipped arm disagrees" "$(consist run 3 1 0 1)" "error"
check "TAS-CONSIST-SKIP: skip with n = N - d agrees" "$(consist skip 3 2 1 2)" "ok"
check "TAS-CONSIST-SKIP-NONE: skip with no evaluation disagrees" "$(consist skip 0 0 0 0)" "error"
check "TAS-CONSIST-SKIP-COUNT: skip with n other than N - d disagrees" "$(consist skip 3 1 1 1)" "error"
check "TAS-CONSIST-LINES: skip lines other than n disagree" "$(consist skip 3 2 1 1)" "error"
endline() { clean PMO_HOOK_TIMING_BASE=abcdef123456 GITHUB_RUN_ATTEMPT=2 "PMO_HOOK_TIMING_RELIED=${URL}" /bin/bash -c '. "$1" && shift && timing_arm_end_line "$@"' tas "$LIB" "$@"; }
check "TAS-ENDLINE-SKIP: the end line on skip names the relied-on job" "$(endline skip no-hook-input-changed 3 2 1)" \
  "timing-arm selection: verdict=skip reason=no-hook-input-changed skipped=2 of 3 excluded=1 base=abcdef123456 attempt=2 relied-on=${URL}"
check "TAS-ENDLINE-RUN: the end line on run" "$(endline run hook-input-changed 3 0 0)" \
  "timing-arm selection: verdict=run reason=hook-input-changed skipped=0 of 3 excluded=0 base=abcdef123456 attempt=2"
check "TAS-ENDLINE-HYGIENE: the end line carries no PASS= or FAIL=" \
  "$(endline skip r 3 2 1 | /usr/bin/grep -cE 'PASS=|FAIL=')" "0"
annotate() { clean "$@" /bin/bash -c '. "$1" && timing_arm_annotate "$2"' tas "$LIB" "timing-arm selection: verdict=run reason=x%y skipped=0 of 1 excluded=0"; }
check "TAS-ANNOTATE: one titled notice on CI, a percent sign escaped" "$(annotate GITHUB_ACTIONS=true)" \
  "::notice title=timing-arm selection::verdict=run reason=x%25y skipped=0 of 1 excluded=0"
check "TAS-ANNOTATE-LOCAL: no notice off CI" "$(annotate)" ""

# ── Where the defect list is found ──
dpath() { clean /bin/bash -c '. "$1" && timing_arm_defects_path "$2" || echo none' tas "$LIB" "$1"; }
check "TAS-DEFECTPATH: a materialized layout finds the list through .source-repo-root" "$(dpath "$L")" "$DEFECTS"
L5="${W}/beside"; /bin/mkdir -p "$L5"; : > "${L5}/linux-known-failures.txt"
check "TAS-DEFECTPATH-BESIDE: a source tree finds the list beside the suites" "$(dpath "$L5")" "${L5}/linux-known-failures.txt"
L6="${W}/stale"; /bin/mkdir -p "$L6"; /usr/bin/printf '%s\n' "${W}/no-root" > "${L6}/.source-repo-root"
check "TAS-DEFECTPATH-NONE: neither place readable finds none" "$(dpath "$L6")" "none"
if [ -r "${HERE}/.source-repo-root" ]; then
  live_root="$(/usr/bin/head -n 1 "${HERE}/.source-repo-root")"
  check "TAS-DEFECTPATH-LIVE: this layout finds the list through its .source-repo-root" \
    "$(dpath "$HERE")" "${live_root}/core/hooks/tests/linux-known-failures.txt"
else
  check "TAS-DEFECTPATH-LIVE: this source tree finds the list beside the suites" \
    "$(dpath "$HERE")" "${HERE}/linux-known-failures.txt"
fi

# ── The live layout's input set ──
if [ -r "${HERE}/.layout-digest" ]; then
  lines "${W}/live-in" "core/hooks/tests/test-runner.sh"
  lines "${W}/live-out" "core/deploy/tests/run-install-regression.sh"
  live_in="$(clean /bin/bash -c '. "$1" && _tas_match "$2" "$3"' tas "$LIB" "${HERE}/.layout-digest" "${W}/live-in")"
  live_out="$(clean /bin/bash -c '. "$1" && _tas_match "$2" "$3"' tas "$LIB" "${HERE}/.layout-digest" "${W}/live-out")"
  read -r w1 w2 _ w4 <<< "$live_in"
  case "${w2:-}" in ''|*[!0-9]*) w2=0 ;; esac
  if [ "${w1:-}" = ok ] && [ "$w2" -gt 0 ] && [ "${w4:-}" = 1 ]; then
    pass "TAS-LIVE: the live digest yields ${w2} sources, and the runner is an input"
  else
    fail "TAS-LIVE: the live digest must yield sources with the runner among them: got [${live_in}]"
  fi
  read -r w1 _ _ w4 <<< "$live_out"
  check "TAS-LIVE-OUT: an install-regression suite is not an input of this layout" "${w1:-} ${w4:-}" "ok 0"
else
  /usr/bin/printf 'RESIDUAL: TAS-LIVE not evaluated here: no .layout-digest beside this suite (a source-tree run, not a materialized layout)\n'
fi

# ── The runner's report, end to end, over a tests dir holding only fake suites ──
mkrun() { # mkrun <dir> <with-lib:1|0> <defect list rows...>
  local d="$1" withlib="$2"; shift 2
  /bin/mkdir -p "$d" "${d}-root/core/hooks/tests"
  /bin/cp "${HERE}/test-runner.sh" "${d}/test-runner.sh"
  [ "$withlib" = 1 ] && /bin/cp "$LIB" "${d}/timing-arm-selection.sh"
  /bin/cp "${L}/.layout-digest" "${d}/.layout-digest"
  /usr/bin/printf '%s\n' "${d}-root" > "${d}/.source-repo-root"
  lines "${d}-root/core/hooks/tests/linux-known-failures.txt" "$@"
}
/bin/cat > "${W}/fake.test.sh" <<'FAKE'
#!/bin/bash
set -u
. "$(cd "$(dirname "$0")" && pwd -P)/timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }
PASS=0
FAIL=0
for a in TA-1 TA-2 TA-DEF; do
  if timing_arm_skip "$a"; then continue; fi
  if [ "$a" = TA-DEF ] && [ "${FAKE_DEFECT_FAILS:-0}" = 1 ]; then
    FAIL=$((FAIL + 1)); echo "FAIL: $a: the fixture defect"
  else
    PASS=$((PASS + 1)); echo "PASS: $a"
  fi
done
PASS=$((PASS + 1)); echo "PASS: BEHAV-1"
printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
FAKE
RUNROWS=("fake.test.sh|TA-DEF:|defect|the fixture defect" "fake.test.sh|TA-2:|timing|the fixture timing row")
D1="${W}/run1"
mkrun "$D1" 1 "${RUNROWS[@]}"
/bin/cp "${W}/fake.test.sh" "${D1}/fake.test.sh"
runner() { # runner <dir> [VAR=value ...] — sets RUNNER_OUT and RUNNER_RC
  local d="$1"; shift
  RUNNER_OUT="$(clean "$@" /bin/bash "${d}/test-runner.sh" 2>&1)"
  RUNNER_RC=$?
}
PRENV=(GITHUB_ACTIONS=true GITHUB_EVENT_NAME=pull_request GITHUB_RUN_ATTEMPT=1 PMO_HOOK_CHANGE_STEP=success PMO_HOOK_CHANGE_BASE=0123456789abcdef)
grab() { /usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/grep "$@"; }

runner "$D1" "${PRENV[@]}" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK" "GITHUB_STEP_SUMMARY=${W}/summary1"
check "TAS-RUNNER-SKIP: a non-hook pull request on a proven base exits 0" "$RUNNER_RC" "0"
# Capture, then take the first line: no reader closes a pipe on a writer.
tas_skip_lines="$(grab '^timing-arm selection: verdict=skip reason=')" || tas_skip_lines=""
check "TAS-RUNNER-SKIP-START: the opening selection line" \
  "${tas_skip_lines%%$'\n'*}" \
  "timing-arm selection: verdict=skip reason=no-hook-input-changed base=0123456789ab changed=1 matched=0"
check "TAS-RUNNER-SKIP-LINES: one forwarded skip line per skipped arm" \
  "$(grab -c '^timing-arm skip: fake.test.sh TA-[12]: not run, ')" "2"
check "TAS-RUNNER-SKIP-END: n = N - d on the end line" \
  "$(grab '^timing-arm selection: verdict=skip reason=no-hook-input-changed skipped=')" \
  "timing-arm selection: verdict=skip reason=no-hook-input-changed skipped=2 of 3 excluded=1 base=0123456789ab attempt=1 relied-on=${URL}"
check "TAS-RUNNER-SKIP-ANNOTATION: the annotation is the runner's last line" \
  "$(/usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/tail -n 1)" \
  "::notice title=timing-arm selection::verdict=skip reason=no-hook-input-changed skipped=2 of 3 excluded=1 base=0123456789ab attempt=1 relied-on=${URL}"
check "TAS-RUNNER-SKIP-AGGREGATE: AGGREGATE stays the last line carrying PASS=, and counts the defect-named arm that ran" \
  "$(/usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/grep 'PASS=' | /usr/bin/tail -n 1)" "AGGREGATE: PASS=2  FAIL=0"
check "TAS-RUNNER-SKIP-SUMMARY: the step summary carries the end line" \
  "$(/usr/bin/grep -c '^timing-arm selection: verdict=skip reason=no-hook-input-changed skipped=2 of 3 excluded=1 ' "${W}/summary1" 2>/dev/null)" "1"
check "TAS-RUNNER-SKIP-NOERROR: the counts agree" "$(grab -c '^ERROR: timing-arm-selection')" "0"

# The Linux shape: the defect-named arm fails there, and the checker, not the runner, is the verdict.
CHECKER=""
for c in "${HERE}/check-known-failures.py" "${live_root:-${W}/none}/core/hooks/tests/check-known-failures.py"; do
  if [ -r "$c" ]; then CHECKER="$c"; break; fi
done
if [ -n "$CHECKER" ]; then
  runner "$D1" "${PRENV[@]}" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK" FAKE_DEFECT_FAILS=1
  /usr/bin/printf '%s\n' "$RUNNER_OUT" > "${W}/linux.log"
  ck="$(python3 "$CHECKER" --run-log "${W}/linux.log" --list "${D1}-root/core/hooks/tests/linux-known-failures.txt" --tests-dir "$D1" 2>&1)"
  ck_rc=$?
  check "TAS-RUNNER-CHECKER: the Linux checker is GREEN on a skip run whose failures are known" "$ck_rc" "0"
  check "TAS-RUNNER-CHECKER-SKIPPED: a skipped timing row is reported SKIPPED" \
    "$(/usr/bin/printf '%s\n' "$ck" | /usr/bin/grep -c '^SKIPPED  fake.test.sh: TA-2:')" "1"
else
  fail "TAS-RUNNER-CHECKER: check-known-failures.py is readable neither beside this suite nor through .source-repo-root"
fi

runner "$D1" "${PRENV[@]}" "PMO_HOOK_CHANGED_FILES=${W}/hook" "PMO_HOOK_BASE_PROOF=$OK"
check "TAS-RUNNER-HOOK: a hook-input change runs every arm and skips none" \
  "$(grab '^timing-arm selection: verdict=run reason=hook-input-changed skipped=' | /usr/bin/cut -d' ' -f1-8)" \
  "timing-arm selection: verdict=run reason=hook-input-changed skipped=0 of 3 excluded=0"
check "TAS-RUNNER-HOOK-LINES: no skip line on run" "$(grab -c '^timing-arm skip: ')" "0"
check "TAS-RUNNER-HOOK-ANNOTATION: the run branch carries the annotation too" \
  "$(/usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/tail -n 1 | /usr/bin/cut -d' ' -f1-4)" \
  "::notice title=timing-arm selection::verdict=run reason=hook-input-changed"
runner "$D1" GITHUB_ACTIONS=true GITHUB_EVENT_NAME=push "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK"
check "TAS-RUNNER-NOTPR: a push runs every arm" \
  "$(grab '^timing-arm selection: verdict=run reason=not-a-pull-request skipped=' | /usr/bin/cut -d' ' -f1-8)" \
  "timing-arm selection: verdict=run reason=not-a-pull-request skipped=0 of 3 excluded=0"
runner "$D1" "${PRENV[@]}" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=failure ${URL}"
check "TAS-RUNNER-BASE-UNPROVEN: a red base runs every arm" \
  "$(grab -c '^timing-arm selection: verdict=run reason=base-unproven skipped=0 of 3 ')" "1"
runner "$D1" "${PRENV[@]}" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" PMO_HOOK_BASE_PROOF=
check "TAS-RUNNER-BASE-UNREADABLE: an empty reader output runs every arm" \
  "$(grab -c '^timing-arm selection: verdict=run reason=base-unreadable skipped=0 of 3 ')" "1"
runner "$D1" GITHUB_ACTIONS=true GITHUB_EVENT_NAME=pull_request PMO_HOOK_CHANGE_STEP=failure PMO_HOOK_CHANGED_FILES= PMO_HOOK_BASE_PROOF=
check "TAS-RUNNER-STEPFAILED: a failed change-list step is reported as such" \
  "$(grab -c '^timing-arm selection: verdict=run reason=change-list-step-failed skipped=0 of 3 ')" "1"

D2="${W}/run2"
mkrun "$D2" 0 "${RUNROWS[@]}"
/bin/cp "${W}/fake.test.sh" "${D2}/fake.test.sh"
runner "$D2" "${PRENV[@]}" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK"
check "TAS-RUNNER-NOLIB: a runner that cannot load the selection runs every arm" \
  "$(grab '^timing-arm selection: verdict=run reason=selector-error skipped=')" \
  "timing-arm selection: verdict=run reason=selector-error skipped=0 of 0 excluded=0 base=0123456789ab attempt=1"
check "TAS-RUNNER-NOLIB-RAN: the suites' fallback runs their arms" "$(grab -c '^timing-arm skip: ')" "0"
check "TAS-RUNNER-NOLIB-ANNOTATION: and the annotation still reports" \
  "$(/usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/tail -n 1 | /usr/bin/cut -d' ' -f1-4)" \
  "::notice title=timing-arm selection::verdict=run reason=selector-error"
check "TAS-RUNNER-NOLIB-RC: and the run passes" "$RUNNER_RC" "0"

D3="${W}/run3"
mkrun "$D3" 1 "# no rows"
/bin/cat > "${D3}/swallow.test.sh" <<'SWALLOW'
#!/bin/bash
set -u
. "$(cd "$(dirname "$0")" && pwd -P)/timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }
x="$(timing_arm_skip TA-S && echo skipped)"
echo "PASS: SW-1 ${x}"
printf 'Total: 1  PASS: 1  FAIL: 0\n'
/usr/bin/printf 'timing-arm skip: other.test.sh TA-FOREIGN: not run, a line naming another suite\n'
SWALLOW
runner "$D3" "${PRENV[@]}" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK"
check "TAS-RUNNER-SWALLOW: a skip line lost inside a command substitution is an ERROR" \
  "$(grab -c '^ERROR: timing-arm-selection (runner): 0 skip line(s) were forwarded for 1 skipped arm(s)$')" "1"
check "TAS-RUNNER-SWALLOW-RC: and the runner exits 1" "$RUNNER_RC" "1"
check "TAS-RUNNER-SWALLOW-ANNOTATION: and still annotates last" \
  "$(/usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/tail -n 1 | /usr/bin/cut -d' ' -f1-3)" "::notice title=timing-arm selection::verdict=skip"
check "TAS-RUNNER-FOREIGN: a skip line naming another suite is not forwarded" "$(grab -c 'TA-FOREIGN')" "0"
if [ -n "$CHECKER" ]; then
  /usr/bin/printf '%s\n' "$RUNNER_OUT" > "${W}/swallow.log"
  python3 "$CHECKER" --run-log "${W}/swallow.log" --list "${D3}-root/core/hooks/tests/linux-known-failures.txt" --tests-dir "$D3" >/dev/null 2>&1
  check "TAS-RUNNER-SWALLOW-CHECKER: the Linux checker turns the runner's ERROR line RED" "$?" "1"
fi

# ── The phase seam: the guard under each phase ──
# phase <tally> [VAR=value ...] — the guard fixture over TA-1, TA-DEF (a defect row) and TA-X.
phase() {
  local t="$1"; shift
  clean "PMO_HOOK_TIMING_TALLY=${t}" "PMO_HOOK_TIMING_DEFECTS=${DEFECTS}" PMO_HOOK_TIMING_BASE=abcdef123456 \
    "PMO_HOOK_TIMING_RELIED=${URL}" "$@" /bin/bash "${G}/fake.test.sh" "$LIB" TA-1 TA-DEF TA-X 2>&1
}
marks() { /usr/bin/printf '%s\n' "$1" | /usr/bin/awk '/^[RS]:/' | /usr/bin/tr '\n' ' '; }
rows() { /usr/bin/tr '\t' '|' < "$1" | /usr/bin/tr '\n' ' '; }
out="$(phase "${W}/p1" PMO_HOOK_TIMING_ARMS=run PMO_HOOK_PHASE=correctness)"
check "TAS-PHASE1-DEFER: in phase 1 every arm the verdict would run is deferred, not run" "$(marks "$out")" "S:TA-1 S:TA-DEF S:TA-X "
check "TAS-PHASE1-DEFER-TALLY: each deferral is a deferred row" "$(rows "${W}/p1")" \
  "fake.test.sh|TA-1|deferred fake.test.sh|TA-DEF|deferred fake.test.sh|TA-X|deferred "
check "TAS-PHASE1-DEFER-LINES: and prints no skip line" "$(/usr/bin/printf '%s\n' "$out" | /usr/bin/grep -c '^timing-arm skip: ')" "0"
out="$(phase "${W}/p1c" PMO_HOOK_TIMING_ARMS=run)"
check "TAS-PHASE1-DEFER-CTL: the same probe with no phase sees every arm run (control)" "$(marks "$out")" "R:TA-1 R:TA-DEF R:TA-X "
out_skip="$(phase "${W}/p2" PMO_HOOK_TIMING_ARMS=skip PMO_HOOK_PHASE=correctness)"
check "TAS-PHASE1-SKIP: phase 1 reads no verdict: under skip it defers every guarded arm, the defect-named one too, and prints no skip line" \
  "$(marks "$out_skip")|$(/usr/bin/printf '%s\n' "$out_skip" | /usr/bin/grep -c '^timing-arm skip: fake.test.sh ')|$(rows "${W}/p2")" \
  "S:TA-1 S:TA-DEF S:TA-X |0|fake.test.sh|TA-1|deferred fake.test.sh|TA-DEF|deferred fake.test.sh|TA-X|deferred "
check "TAS-PHASE1-BLIND: phase 1's lines and tally rows are the same under run and skip" \
  "$([ "$(phase "${W}/p1b" PMO_HOOK_TIMING_ARMS=run PMO_HOOK_PHASE=correctness)" = "$out_skip" ] && echo same || echo differs) $([ "$(rows "${W}/p1b")" = "$(rows "${W}/p2")" ] && echo same || echo differs)" \
  "same same"
check "TAS-PHASE1-BLIND-CTL: the same pair with no phase differs, in its lines and its rows (control)" \
  "$([ "$(phase "${W}/p1s" PMO_HOOK_TIMING_ARMS=run)" = "$(phase "${W}/p1t" PMO_HOOK_TIMING_ARMS=skip)" ] && echo same || echo differs) $([ "$(rows "${W}/p1s")" = "$(rows "${W}/p1t")" ] && echo same || echo differs)" \
  "differs differs"
out="$(phase "${W}/p3" PMO_HOOK_TIMING_ARMS=run PMO_HOOK_PHASE=timing)"
check "TAS-PHASE2-RUN: in phase 2 every arm the verdict runs runs, tallied as in a serial run" \
  "$(marks "$out")|$(rows "${W}/p3")" "R:TA-1 R:TA-DEF R:TA-X |fake.test.sh|TA-1|run fake.test.sh|TA-DEF|run fake.test.sh|TA-X|run "
out="$(phase "${W}/p4" PMO_HOOK_TIMING_ARMS=skip PMO_HOOK_PHASE=timing)"
check "TAS-PHASE2-SKIP: under skip, phase 2 decides every arm as a serial run does: it skips and reports the others, and runs the defect-named one" \
  "$(marks "$out")|$(/usr/bin/printf '%s\n' "$out" | /usr/bin/grep -c '^timing-arm skip: fake.test.sh ')|$(rows "${W}/p4")" \
  "S:TA-1 R:TA-DEF S:TA-X |2|fake.test.sh|TA-1|skip fake.test.sh|TA-DEF|excluded fake.test.sh|TA-X|skip "
coff() { clean "$@" /bin/bash -c '. "$1"; if tas_correctness_off; then echo off; else echo on; fi' tas "$LIB"; }
check "TAS-PHASE-COFF: correctness is off in phase 2 only" \
  "$(coff PMO_HOOK_PHASE=timing) $(coff PMO_HOOK_PHASE=correctness) $(coff) $(coff PMO_HOOK_PHASE=serial)" "off on on on"
# tdef [VAR=value ...] — the report decision (out = left out here, in = printed) for families F, G,
# "F G" and none, after family F guarded one arm and family G none. The probe's suite name is "tas",
# which no defect row names, so under skip its arm is skipped, not excluded.
tdef() {
  clean "PMO_HOOK_TIMING_DEFECTS=${DEFECTS}" "$@" /bin/bash -c '. "$1"
    tas_family_begin F; if timing_arm_skip TA-F > /dev/null; then :; fi; tas_family_end > /dev/null
    tas_family_begin G; tas_family_end > /dev/null
    for f in F G "F G" ""; do if tas_timing_deferred $f; then printf "out "; else printf "in "; fi; done' tas "$LIB"
}
check "TAS-PHASE-TDEF: a family's report is left out of phase 1 when the family deferred an arm, and printed in phase 2 when it evaluated one" \
  "$(tdef PMO_HOOK_PHASE=correctness)|$(tdef PMO_HOOK_PHASE=timing)|$(tdef)" "out in out in |in out in out |in in in in "
check "TAS-PHASE-TDEF-SKIP: under skip the decision is the run verdict's: phase 1 defers the family's arm and leaves its report out, and phase 2, which skips the arm, prints it once, as a serial run does" \
  "$(tdef PMO_HOOK_TIMING_ARMS=skip PMO_HOOK_PHASE=correctness)|$(tdef PMO_HOOK_TIMING_ARMS=skip PMO_HOOK_PHASE=timing)|$(tdef PMO_HOOK_TIMING_ARMS=skip)" \
  "out in out in |in out in out |in in in in "
# ponly <tally> [VAR=value ...] — tas_phase_only over PO-1 and TA-DEF, a label a defect row names
# for fake.test.sh, the probe's own name: R:/S: marks for run and skip. The tally starts empty.
PG="${W}/ponly"
/bin/mkdir -p "$PG"
/bin/cat > "${PG}/fake.test.sh" <<'PONLY'
. "$1"
for a in PO-1 TA-DEF; do if tas_phase_only "$a"; then echo "S:$a"; else echo "R:$a"; fi; done
PONLY
ponly() {
  local t="$1"; shift
  : > "$t"
  clean "PMO_HOOK_TIMING_TALLY=${t}" "PMO_HOOK_TIMING_DEFECTS=${DEFECTS}" "$@" /bin/bash "${PG}/fake.test.sh" "$LIB" 2>&1 | /usr/bin/tr '\n' ' '
}
PO="${W}/po"
# po_rows <tally> — "<tally rows>|<phase-only rows>|"
po_rows() { /usr/bin/printf '%s|' "$(rows "$1")" "$( [ -r "${1}.phase-only" ] && rows "${1}.phase-only")"; }
check "TAS-PHASE-ONLY: phase 1 skips a phase-only arm and records its deferral beside the tally, never in it" \
  "$(ponly "$PO" PMO_HOOK_PHASE=correctness)$(po_rows "$PO")" "S:PO-1 S:TA-DEF |fake.test.sh|PO-1|deferred fake.test.sh|TA-DEF|deferred |"
/bin/rm -f "${PO}.phase-only"
check "TAS-PHASE-ONLY-TIMING: phase 2 runs it under either verdict, a defect row's label too, and records the run beside the tally" \
  "$(ponly "$PO" PMO_HOOK_PHASE=timing PMO_HOOK_TIMING_ARMS=run)$(ponly "$PO" PMO_HOOK_PHASE=timing PMO_HOOK_TIMING_ARMS=skip)$(po_rows "$PO")" \
  "R:PO-1 R:TA-DEF R:PO-1 R:TA-DEF |fake.test.sh|PO-1|run fake.test.sh|TA-DEF|run fake.test.sh|PO-1|run fake.test.sh|TA-DEF|run |"
/bin/rm -f "${PO}.phase-only"
check "TAS-PHASE-ONLY-SERIAL: a serial run runs it under either verdict and records nothing" \
  "$(ponly "$PO" PMO_HOOK_TIMING_ARMS=run)$(ponly "$PO" PMO_HOOK_TIMING_ARMS=skip)$(po_rows "$PO")" "R:PO-1 R:TA-DEF R:PO-1 R:TA-DEF ||"
# The control: the enrolled guard over the same labels in a phase-2 skip run does consult the
# defect row and the tally, which is what the phase-only guard must not do.
: > "${PO}"
check "TAS-PHASE-ONLY-CTL: the enrolled guard in the same phase-2 skip run skips and reports the other arm, runs only the defect row's, and tallies both (control)" \
  "$(clean "PMO_HOOK_TIMING_TALLY=${PO}" "PMO_HOOK_TIMING_DEFECTS=${DEFECTS}" PMO_HOOK_PHASE=timing PMO_HOOK_TIMING_ARMS=skip \
      /bin/bash -c '. "$1"; for a in PO-1 TA-DEF; do if timing_arm_skip "$a"; then echo "S:$a"; else echo "R:$a"; fi; done' fake.test.sh "$LIB" 2>&1 | /usr/bin/tr '\n' ' ')$(po_rows "$PO")" \
  "timing-arm skip: fake.test.sh PO-1: not run, no hook input changed since none, and every arm passed in none S:PO-1 R:TA-DEF fake.test.sh|PO-1|skip fake.test.sh|TA-DEF|excluded ||"
# timing_arm_verdicts: one PASS or FAIL line per evaluated label, by exact text.
lines "${W}/vlab" "TA-1" "CAP [C]" "CAP [C]-edge" "TA-2"
lines "${W}/vout" "PASS: TA-1: fast" "FAIL: CAP [C]: slow" "PASS: CAP [C]-edge" "PASS: TA-2: once" "PASS: TA-10: other"
vcheck() { clean /bin/bash -c '. "$1" && timing_arm_verdicts "$2" "$3"' tas "$LIB" "$@" | /usr/bin/tr '\n' ';'; }
check "TAS-PHASE-VERDICTS: each evaluated label with exactly one verdict line of its own reads clean" "$(vcheck "${W}/vlab" "${W}/vout")" ""
lines "${W}/vout2" "PASS: TA-1: fast" "PASS: TA-1: again" "PASS: CAP [C]-edge" "PASS: TA-2"
check "TAS-PHASE-VERDICTS-CTL: a label with no line, or with two, is named with its count (control)" \
  "$(vcheck "${W}/vlab" "${W}/vout2")" "TA-1: 2 line(s);CAP [C]: 0 line(s);"
lines "${W}/ptally" "a.test.sh${TAB}x${TAB}deferred" "a.test.sh${TAB}y${TAB}run" "a.test.sh${TAB}z${TAB}skip" \
  "a.test.sh${TAB}v${TAB}deferred" "b.test.sh${TAB}u${TAB}deferred"
check "TAS-PHASE-COUNT: a deferred row is not an evaluation" "$(counts "${W}/ptally" a.test.sh 0)" "2 1 0"
labels() { clean /bin/bash -c '. "$1" && shift && timing_arm_labels "$@"' tas "$LIB" "$@" | /usr/bin/tr '\n' ' '; }
check "TAS-PHASE-LABELS: a suite's labels in the named states, sorted" \
  "$(labels "${W}/ptally" a.test.sh deferred)|$(labels "${W}/ptally" a.test.sh run skip)" "v x |y z "
lines "${W}/plab" "TA-1" "TA-2"
lines "${W}/pout" "PASS: TA-1: fast" "FAIL: TA-2: slow" "PASS: TA-1" "PASS: C-1" "PASS: TA-10: other" "timing-arm skip: x"
check "TAS-PHASE-LEAKS: a PASS or FAIL line of phase 2 outside its labels is a leak, an arm's own is not" \
  "$(clean /bin/bash -c '. "$1" && timing_arm_leaks "$2" "$3"' tas "$LIB" "${W}/plab" "${W}/pout" | /usr/bin/tr '\n' ';')" \
  "PASS: C-1;PASS: TA-10: other;"

# ── The phase seam: the runner's two phases, end to end, over fake suites in three lanes ──
# A fake layout builder copies the fixture tests dir into each lane's sandbox, as setup-ci-layout.sh
# materializes the real one; phase.test.sh carries correctness arms (C-*) and timing arms (TA-*).
PHASEROWS=("phase.test.sh|TA-DEF:|defect|the fixture defect" "phase.test.sh|TA-2:|timing|the fixture timing row")
mkbuilder() { # mkbuilder <fixture dir> — its layout builder, where the runner finds it
  { /usr/bin/printf "#!/bin/bash\nsrc='%s'\n" "$1"
    /bin/cat <<'BUILDER'
sb=""
while [ $# -gt 0 ]; do case "$1" in --sandbox) sb="$2"; shift 2 ;; --repo-root) shift 2 ;; *) shift ;; esac; done
[ -n "$sb" ] || exit 64
if [ "${FAKE_BUILD_FAILS:-0}" = 1 ]; then echo "fake build failure" >&2; exit 1; fi
t="${sb}/.claude/hooks/tests"
/bin/mkdir -p "$t" && /bin/cp -R "${src}/." "${t}/" && /usr/bin/printf '%s\n' "$t"
BUILDER
  } > "${1}-root/core/hooks/tests/setup-ci-layout.sh"
}
/bin/cat > "${W}/phase.test.sh" <<'PHASE'
#!/bin/bash
set -u
. "$(cd "$(dirname "$0")" && pwd -P)/timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }
type tas_correctness_off >/dev/null 2>&1 || { tas_correctness_off() { return 1; }; tas_timing_deferred() { return 1; }; tas_family_begin() { :; }; tas_family_end() { :; }; }
PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); echo "PASS: $1"; }
correct() {
  if tas_correctness_off; then return 0; fi
  ok "$1"
}
correct C-1
correct C-2
tas_family_begin TA
for a in TA-1 TA-2 TA-DEF; do
  # FAKE_LOST models a timing arm put inside a correctness guard by mistake.
  if [ "$a" = TA-2 ] && [ "${FAKE_LOST:-0}" = 1 ] && tas_correctness_off; then continue; fi
  if timing_arm_skip "$a"; then continue; fi
  if [ "$a" = TA-DEF ] && [ "${FAKE_DEFECT_FAILS:-0}" = 1 ]; then
    FAIL=$((FAIL + 1)); echo "FAIL: $a: the fixture defect"
  else
    ok "$a"
  fi
done
tas_family_end
tas_timing_deferred TA || echo "MEASURED: TA: the fixture's reading"
# FAKE_LEAK models a correctness arm left unguarded, so phase 2 grades it again.
if [ "${FAKE_LEAK:-0}" = 1 ] || ! tas_correctness_off; then ok C-3; fi
printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
PHASE
/bin/cat > "${W}/plain.test.sh" <<'PLAIN'
#!/bin/bash
echo "PASS: P-1"; echo "PASS: P-2"
printf 'Total: 2  PASS: 2  FAIL: 0\n'
PLAIN
/bin/cat > "${W}/plain2.test.sh" <<'PLAIN2'
#!/bin/bash
# FAKE_RC_DAMAGE models a damaged exit-status file: in a two-lane run this suite shares lane 1
# with phase.test.sh, after it, and empties that suite's .rc in the lane's work directory.
if [ "${FAKE_RC_DAMAGE:-0}" = 1 ]; then : > "${TMPDIR%/t}/phase.test.sh.rc"; fi
echo "PASS: Q-1"
printf 'Total: 1  PASS: 1  FAIL: 0\n'
PLAIN2
D4="${W}/run4"
mkrun "$D4" 1 "${PHASEROWS[@]}"
/bin/cp "${W}/phase.test.sh" "${W}/plain.test.sh" "${W}/plain2.test.sh" "$D4/"
mkbuilder "$D4"
# The serial order of the markers, and each suite's `= <total>  PASS  FAIL` from its ASSERTIONS line.
markers() { /usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/awk '/^----- running: / { printf "%s ", $3 }'; }
accounts() { /usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/awk '/^ASSERTIONS: / { printf "%s%s;", $2, substr($0, index($0, " = ")) }'; }
endsel() { grab '^timing-arm selection: verdict=[a-z]* reason=[^ ]* skipped='; }
RUNENV=("${PRENV[@]}" "PMO_HOOK_CHANGED_FILES=${W}/hook" "PMO_HOOK_BASE_PROOF=$OK")
SKIPENV=("${PRENV[@]}" "PMO_HOOK_CHANGED_FILES=${W}/disjoint" "PMO_HOOK_BASE_PROOF=$OK")

runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=1
S_RC="$RUNNER_RC"; S_MARK="$(markers)"; S_ACC="$(accounts)"; S_END="$(endsel)"; S_OUT="$RUNNER_OUT"
S_AGG="$(/usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/grep '^AGGREGATE: ')"
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=3
check "TAS-LANES-ON: PMO_HOOK_LANES=3 runs three lanes, and PMO_HOOK_LANES=1 is the serial run" \
  "$(grab -c '^hook harness lanes: 3 (cores=[0-9]*, PMO_HOOK_LANES)$') $(/usr/bin/printf '%s\n' "$S_OUT" | /usr/bin/grep -c '^hook harness lanes: 1 (cores=[0-9]*, PMO_HOOK_LANES)$')" "1 1"
check "TAS-LANES-RC: both runs pass" "${S_RC} ${RUNNER_RC}" "0 0"
check "TAS-LANES-PHASE1: phase 1 grades the correctness arms and defers every timing arm" \
  "$(grab -c '^phase 1: phase.test.sh lane=[0-9] [0-9]*s exit=0 deferred=3$') $(grab -c '^ASSERTIONS: phase.test.sh phase1=3 + ')" "1 1"
check "TAS-LANES-PHASE2: phase 2 runs the suite once more, alone, and grades only its timing arms" \
  "$(grab -c '^phase 2: phase.test.sh runs its 3 deferred timing arm(s)$') $(grab -c '^ASSERTIONS: phase.test.sh phase1=3 + phase2=3 = 6  PASS: 6  FAIL: 0$')" "1 1"
check "TAS-LANES-PHASE2-ONLY: a suite that deferred nothing does not run in phase 2" \
  "$(grab -c '^phase 2: plain') $(grab -c '^ELAPSED: phase=2 [0-9]*s suites=1$')" "0 1"
check "TAS-LANES-TOTAL: every suite's total is phase 1 plus phase 2, and equals its serial total" \
  "$(accounts)" "$S_ACC"
check "TAS-LANES-TOTAL-SERIAL: the serial run's accounting line" \
  "$(/usr/bin/printf '%s\n' "$S_OUT" | /usr/bin/grep '^ASSERTIONS: phase.test.sh ')" "ASSERTIONS: phase.test.sh serial=6 = 6  PASS: 6  FAIL: 0"
check "TAS-LANES-ORDER: one marker per suite, in the serial order" "$(markers)" "$S_MARK"
check "TAS-LANES-SUMMARY: one combined summary line per suite, as a serial run prints it" \
  "$(grab -c '^phase.test.sh — Total: 6  PASS: 6  FAIL: 0$') $(grab -c '^----- running: phase.test.sh -----$')" "1 1"
check "TAS-LANES-AGGREGATE: the aggregate is the serial run's" "$(grab '^AGGREGATE: ')" "$S_AGG"
check "TAS-LANES-END: the selection's end line is the serial run's" "$(endsel)" "$S_END"
check "TAS-LANES-FAMILY: each phase prints the family's elapsed line, and the arms it ran there" \
  "$(grab -cE '^ELAPSED: phase.test.sh phase=correctness family=TA [0-9]+s arms=0$') $(grab -cE '^ELAPSED: phase.test.sh phase=timing family=TA [0-9]+s arms=3$') $(/usr/bin/printf '%s\n' "$S_OUT" | /usr/bin/grep -cE '^ELAPSED: phase.test.sh phase=serial family=TA [0-9]+s arms=3$')" "1 1 1"
check "TAS-LANES-ELAPSED: each suite's time in each phase it ran in" \
  "$(grab -cE '^ELAPSED: phase.test.sh phase=1 lane=[1-3] [0-9]+s$') $(grab -cE '^ELAPSED: phase.test.sh phase=2 [0-9]+s$') $(grab -cE '^ELAPSED: plain.test.sh phase=2 ')" "1 1 0"
check "TAS-LANES-NOERROR: the seam's checks find nothing" "$(grab -c '^ERROR')" "0"
check "TAS-LANES-MEASURED: phase 1 leaves the timing report out and phase 2 prints it, once, as a serial run does" \
  "$(grab -c '^MEASURED: TA: ') $(/usr/bin/printf '%s\n' "$S_OUT" | /usr/bin/grep -c '^MEASURED: TA: ')" "1 1"
check "TAS-LANES-HYGIENE: no line the runner adds carries PASS= or FAIL=" \
  "$(grab -E '^(phase [12]: |ELAPSED: |ASSERTIONS: |hook harness lanes: )' | /usr/bin/grep -cE 'PASS=|FAIL=')" "0"

# Under verdict=skip phase 1 defers every timing arm, as under run; phase 2 skips and reports the
# others, and runs the defect-named one.
runner "$D4" "${SKIPENV[@]}" PMO_HOOK_LANES=1
S_END="$(endsel)"; S_ACC="$(accounts)"
runner "$D4" "${SKIPENV[@]}" PMO_HOOK_LANES=3
check "TAS-LANES-SKIP: under skip the lanes run's end line and totals are the serial run's" \
  "$(endsel)|$(accounts)" "${S_END}|${S_ACC}"
check "TAS-LANES-SKIP-SPLIT: phase 1 deferred all three timing arms; phase 2 skipped two and reported them, and ran the defect-named one" \
  "$(grab -c '^timing-arm skip: phase.test.sh TA-[12]: not run, ') $(grab -c '^ASSERTIONS: phase.test.sh phase1=3 + phase2=1 = 4  PASS: 4  FAIL: 0$') $(grab -c '^phase 1: phase.test.sh lane=[0-9] [0-9]*s exit=0 deferred=3$')" "2 1 1"
if [ -n "$CHECKER" ]; then
  runner "$D4" "${SKIPENV[@]}" PMO_HOOK_LANES=3 FAKE_DEFECT_FAILS=1
  /usr/bin/printf '%s\n' "$RUNNER_OUT" > "${W}/lanes-linux.log"
  ck="$(python3 "$CHECKER" --run-log "${W}/lanes-linux.log" --list "${D4}-root/core/hooks/tests/linux-known-failures.txt" --tests-dir "$D4" 2>&1)"
  ck_rc=$?
  check "TAS-LANES-FAILS: a failing timing arm in the tail fails the run" "$RUNNER_RC" "1"
  check "TAS-LANES-CHECKER: the Linux checker reads a lanes run as a serial one: GREEN on known failures, the timing row SKIPPED" \
    "${ck_rc} $(/usr/bin/printf '%s\n' "$ck" | /usr/bin/grep -c '^SKIPPED  phase.test.sh: TA-2:')" "0 1"
fi

# The controls: the seam's checks fail a suite that grades correctness twice, or loses a timing arm.
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_LEAK=1
check "TAS-LANES-LEAK-CTL: a correctness arm graded again in phase 2 is an ERROR, and the totals no longer agree (control)" \
  "${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): phase.test.sh graded 1 line(s) in phase 2 outside its timing arms, first: PASS: C-3$') $(grab -c '^ASSERTIONS: phase.test.sh phase1=3 + phase2=4 = 7 ')" "1 1 1"
if [ -n "$CHECKER" ]; then
  /usr/bin/printf '%s\n' "$RUNNER_OUT" > "${W}/lanes-leak.log"
  python3 "$CHECKER" --run-log "${W}/lanes-leak.log" --list "${D4}-root/core/hooks/tests/linux-known-failures.txt" --tests-dir "$D4" >/dev/null 2>&1
  check "TAS-LANES-LEAK-CHECKER: and the Linux checker turns it RED" "$?" "1"
fi
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_LOST=1
check "TAS-LANES-LOST-CTL: a timing arm deferred in phase 1 and never run in phase 2 is an ERROR (control)" \
  "${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): phase.test.sh deferred 3 arm(s) in phase 1 but phase 2 evaluated or skipped 2: < TA-2$')" "1 1"
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_LEAK=1
S_ACC="$(accounts)"
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=1 FAKE_LEAK=1
check "TAS-LANES-TOTAL-CTL: the serial run of a leaking suite keeps its total, so the comparison sees the drift (control)" \
  "$(accounts | /usr/bin/tr ';' '\n' | /usr/bin/grep '^phase.test.sh') $([ "$(accounts)" = "$S_ACC" ] && echo same || echo differs)" \
  "phase.test.sh = 6  PASS: 6  FAIL: 0 differs"
# A leak and a lost arm cancel in the total, which is why the seam checks the labels, not the count.
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_LEAK=1 FAKE_LOST=1
check "TAS-LANES-CANCEL-CTL: a leak and a lost arm that cancel in the total are each still an ERROR (control)" \
  "${RUNNER_RC} $(grab -c '^ASSERTIONS: phase.test.sh phase1=3 + phase2=3 = 6 ') $(grab -c '^ERROR: timing-arm-selection (runner): phase.test.sh deferred 3 arm(s) in phase 1 but phase 2 evaluated or skipped 2: < TA-2$') $(grab -c '^ERROR: timing-arm-selection (runner): phase.test.sh graded 1 line(s) in phase 2 outside its timing arms, first: PASS: C-3$')" \
  "1 1 1 1"
# A damaged exit-status file is a failure, never a pass: two lanes put plain2.test.sh after
# phase.test.sh in lane 1, and FAKE_RC_DAMAGE has it empty phase.test.sh's .rc.
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=2 FAKE_RC_DAMAGE=1
check "TAS-LANES-RC-DAMAGED: an emptied exit-status file fails its suite rather than reading as a pass (control)" \
  "${RUNNER_RC} $(grab -c '^phase 1: lane 1 runs 2 suite(s), weight 30$') $(grab -c '^  - phase.test.sh$')" "1 1 1"

# ── Phase-only arms and per-family reports, under both verdicts ──
# po.test.sh carries a phase-only arm and an enrolled family with a report; meas.test.sh carries
# an enrolled family with a report and nothing phase-only. Phase 1 defers every guarded arm under
# either verdict, so under skip both go to phase 2 too, where it skips and reports the enrolled
# arms and runs the phase-only one.
/bin/cat > "${W}/po.test.sh" <<'PONLYSUITE'
#!/bin/bash
set -u
. "$(cd "$(dirname "$0")" && pwd -P)/timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }
type tas_correctness_off >/dev/null 2>&1 || { tas_correctness_off() { return 1; }; tas_timing_deferred() { return 1; }; tas_family_begin() { :; }; tas_family_end() { :; }; }
type tas_phase_only >/dev/null 2>&1 || tas_phase_only() { return 1; }
PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); echo "PASS: $1"; }
if ! tas_correctness_off; then ok "C-P1: a correctness arm"; fi
tas_family_begin PB
for a in PB-1; do
  if timing_arm_skip "$a"; then continue; fi
  ok "$a"
done
tas_family_end
tas_timing_deferred PB || echo "MEASURED: PB: the fixture's reading"
tas_family_begin PO
for loc in C; do
  # FAKE_PONLY_LOST models a phase-only arm put inside a correctness guard by mistake.
  if [ "${FAKE_PONLY_LOST:-0}" = 1 ] && tas_correctness_off; then continue; fi
  if tas_phase_only "PO-1 [${loc}]"; then continue; fi
  echo "MEASURED: PO-1 [${loc}]: the fixture's reading"
  # FAKE_MUTE counts the verdict without printing it; FAKE_DOUBLE prints and counts it twice.
  if [ "${FAKE_MUTE:-0}" = 1 ]; then PASS=$((PASS + 1)); else ok "PO-1 [${loc}]: a one-sided bound"; fi
  if [ "${FAKE_DOUBLE:-0}" = 1 ]; then ok "PO-1 [${loc}]: again"; fi
done
tas_family_end
printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
PONLYSUITE
/bin/cat > "${W}/meas.test.sh" <<'MEASSUITE'
#!/bin/bash
set -u
. "$(cd "$(dirname "$0")" && pwd -P)/timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }
type tas_correctness_off >/dev/null 2>&1 || { tas_correctness_off() { return 1; }; tas_timing_deferred() { return 1; }; tas_family_begin() { :; }; tas_family_end() { :; }; }
PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); echo "PASS: $1"; }
if ! tas_correctness_off; then ok "C-M1: a correctness arm"; fi
tas_family_begin MB
for a in MB-1 MB-2; do
  if timing_arm_skip "$a"; then continue; fi
  ok "$a"
done
tas_family_end
tas_timing_deferred MB || echo "MEASURED: MB: the fixture's reading"
printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
MEASSUITE
D6="${W}/run6"
mkrun "$D6" 1 "# no rows"
/bin/cp "${W}/meas.test.sh" "${W}/plain.test.sh" "${W}/po.test.sh" "$D6/"
mkbuilder "$D6"
measured() { /usr/bin/printf '%s\n' "$RUNNER_OUT" | /usr/bin/grep '^MEASURED: ' | LC_ALL=C /usr/bin/sort | /usr/bin/tr '\n' ';'; }
for v in run skip; do
  if [ "$v" = run ]; then ENV6=("${RUNENV[@]}"); else ENV6=("${SKIPENV[@]}"); fi
  runner "$D6" "${ENV6[@]}" PMO_HOOK_LANES=1
  S_RC="$RUNNER_RC"; S_ACC="$(accounts)"; S_END="$(endsel)"; S_MEAS="$(measured)"
  runner "$D6" "${ENV6[@]}" PMO_HOOK_LANES=3
  check "TAS-PONLY-TOTAL-${v}: under verdict=${v} each suite's phase 1 plus phase 2 is its serial total, and the end line is the serial run's" \
    "${S_RC} ${RUNNER_RC}|$(accounts)|$(endsel)" "0 0|${S_ACC}|${S_END}"
  check "TAS-PONLY-TAIL-${v}: under verdict=${v} the phase-only arm and the enrolled one send po.test.sh to phase 2, and meas.test.sh goes there for its deferred arms" \
    "$(grab -c '^phase 1: po.test.sh lane=[0-9] [0-9]*s exit=0 deferred=1 phase-only=1$') $(grab -c '^phase 2: po.test.sh runs its 1 deferred timing arm(s) and 1 phase-only arm(s)$') $(grab -c '^phase 2: meas.test.sh runs its 2 deferred timing arm(s)$')" "1 1 1"
  check "TAS-PONLY-MEASURED-${v}: under verdict=${v} each family's report and the phase-only arm's reading print once, as in the serial run" \
    "${S_MEAS}|$(measured)" "MEASURED: MB: the fixture's reading;MEASURED: PB: the fixture's reading;MEASURED: PO-1 [C]: the fixture's reading;|${S_MEAS}"
  check "TAS-PONLY-NOERROR-${v}: under verdict=${v} the seam's checks find nothing" "$(grab -c '^ERROR')" "0"
done
check "TAS-PONLY-TALLY: the phase-only arm is in no count of the verdict's: the skip run's end line counts only the enrolled arms" \
  "$(endsel | /usr/bin/grep -oE 'skipped=[0-9]+ of [0-9]+ excluded=[0-9]+')" "skipped=3 of 3 excluded=0"
# The controls: a phase-only arm lost to phase 2, and an evaluated arm that grades silently or twice.
for v in run skip; do
  if [ "$v" = run ]; then ENV6=("${RUNENV[@]}"); else ENV6=("${SKIPENV[@]}"); fi
  runner "$D6" "${ENV6[@]}" PMO_HOOK_LANES=3 FAKE_PONLY_LOST=1
  check "TAS-PONLY-LOST-CTL-${v}: under verdict=${v} a phase-only arm deferred in phase 1 and never run in phase 2 is an ERROR (control)" \
    "${RUNNER_RC} $(grab -c "^ERROR: timing-arm-selection (runner): po.test.sh deferred 2 arm(s) in phase 1 but phase 2 evaluated or skipped 1: < PO-1 \[C\]$")" "1 1"
done
runner "$D6" "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_MUTE=1
check "TAS-PONLY-MUTE-CTL: an evaluated arm that counts its verdict and prints none is an ERROR twice over (control)" \
  "${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): po.test.sh printed other than one verdict line for 1 arm(s) it evaluated in phase 2, first: PO-1 \[C\]: 0 line(s)$') $(grab -c '^ERROR: timing-arm-selection (runner): po.test.sh counted 2 assertion(s) in phase 2 but printed 1 PASS or FAIL line(s)$')" \
  "1 1 1"
runner "$D6" "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_DOUBLE=1
check "TAS-PONLY-DOUBLE-CTL: an evaluated arm that prints two verdicts is an ERROR, though its lines match its count (control)" \
  "${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): po.test.sh printed other than one verdict line for 1 arm(s) it evaluated in phase 2, first: PO-1 \[C\]: 2 line(s)$') $(grab -c ' counted ')" \
  "1 1 0"

# ── A TERM to a lanes run stops every running suite, and what it started, before its work goes ──
# slow.test.sh records its pid and its TMPDIR, then waits on a sleeping child, as a timing arm
# waits on its harness; the child records its own pid. Each sleeps two minutes at most.
/bin/cat > "${W}/slow.test.sh" <<'SLOW'
#!/bin/bash
[ -n "${FAKE_PIDS:-}" ] || { printf 'Total: 0  PASS: 0  FAIL: 0\n'; exit 1; }
/usr/bin/printf '%s %s none\n' "$$" "${TMPDIR:-none}" >> "$FAKE_PIDS"
held="$(/bin/sh -c 'echo $$ >> "$FAKE_KIDS"; exec /bin/sleep 120')"
printf 'Total: 0  PASS: 0  FAIL: 0\n'
SLOW
# tail.test.sh is the same in phase 2: a phase-only arm, so the tail runs it, recording the config
# root and tally it was given. It waits on a sleeping child it started in the background, so its
# TERM trap runs at once and a TERM to the suite's shell alone leaves the child running. The trap
# notes that it ran, then holds the suite until the probe has sent its second signal (thirty
# seconds at most), so that signal reaches the runner while the runner still waits on the suite.
/bin/cat > "${W}/tail.test.sh" <<'TAILSUITE'
#!/bin/bash
. "$(cd "$(dirname "$0")" && pwd -P)/timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }
type tas_phase_only >/dev/null 2>&1 || tas_phase_only() { return 1; }
[ -n "${FAKE_PIDS:-}" ] || { printf 'Total: 0  PASS: 0  FAIL: 0\n'; exit 1; }
if ! tas_phase_only "TL-1"; then
  trap '/usr/bin/printf "trapped\n" >> "$FAKE_TRAPPED"; n=0
    while [ ! -e "$FAKE_RELEASE" ] && [ "$n" -lt 300 ]; do /bin/sleep 0.1; n=$((n + 1)); done; exit 143' TERM
  /usr/bin/printf '%s %s %s\n' "$$" "${PMO_PLATFORM_CONFIG_ROOT:-none}" "${PMO_HOOK_TIMING_TALLY:-none}" >> "$FAKE_PIDS"
  /bin/sleep 120 &
  /usr/bin/printf '%s\n' "$!" >> "$FAKE_KIDS"
  wait "$!"
fi
printf 'Total: 0  PASS: 0  FAIL: 0\n'
TAILSUITE
# tp_alive <pid> — the process exists and is not a zombie. A child whose parent the TERM ended is
# reaped by init or launchd in its own time, and kill -0 reports it until then. Only a stat
# reading of Z counts a process that exists as gone. A ps that reads nothing means the zombie was
# reaped between the two reads only if kill -0 now fails too; otherwise the process is running.
tp_alive() {
  local st
  [ -n "$1" ] && kill -0 "$1" 2>/dev/null || return 1
  st="$(/bin/ps -o stat= -p "$1" 2>/dev/null)"
  st="${st//[[:space:]]/}"
  case "$st" in
    Z*) return 1 ;;
    "") kill -0 "$1" 2>/dev/null || return 1 ;;
  esac
  return 0
}
# The runner's own temporary paths go under the probe's TMPDIR on every platform. macOS mktemp
# ignores TMPDIR when it is given no template, so without this shim a run cut short (the TWICE
# control) left its config root, work directory and tally in the system temp directory.
/bin/mkdir -p "${W}/tp-bin"
/bin/cat > "${W}/tp-bin/mktemp" <<'MKTEMP'
#!/bin/bash
for a in "$@"; do case "$a" in -*) ;; *) exec /usr/bin/mktemp "$@" ;; esac; done
exec /usr/bin/mktemp "$@" "${TMPDIR:-/tmp}/tmp.XXXXXXXXXX"
MKTEMP
/bin/chmod +x "${W}/tp-bin/mktemp"
# term_probe <fixture dir> <0|1> — runs the fixture's runner with two lanes in a TMPDIR of its own,
# waits until a suite has recorded "<pid> <dir> <tally|none>" and its child its pid, then sends
# TERM, and with 1 a second TERM once the suite's TERM trap has run; then it releases the trap and
# waits for the runner. The second TERM is sent before the release, so it is pending in the runner
# before the suite can end: the order is the signals', not a timer's.
# Sets TP_LIVE (suite and child running before the TERM), TP_RC, TP_SUITE and TP_KID (after),
# TP_DIR (the recorded dir), TP_WORK (the run's work directory, from a tail tally) and TP_HOME
# (inside when both recorded paths lie under the probe's TMPDIR). No fixture process or directory
# outlives it.
term_probe() {
  local d="$1" twice="$2" r n p suite="" dir="" tally="" kid="" rel
  TP_N=$(( ${TP_N:-0} + 1 )); rel="${W}/tp-release.${TP_N}"
  /bin/mkdir -p "${W}/tp-tmp"
  : > "${W}/tp-pids"; : > "${W}/tp-kids"; : > "${W}/tp-trapped"
  # env, not the clean function: a function run in the background is a subshell, so $! would be
  # the subshell's pid and the TERM would never reach the runner.
  /usr/bin/env -u GITHUB_ACTIONS -u GITHUB_EVENT_NAME -u GITHUB_RUN_ATTEMPT -u GITHUB_STEP_SUMMARY -u PMO_HOOK_SUITES \
    PMO_HOOK_LANES=2 "PATH=${W}/tp-bin:${PATH}" "TMPDIR=${W}/tp-tmp" "FAKE_PIDS=${W}/tp-pids" "FAKE_KIDS=${W}/tp-kids" \
    "FAKE_TRAPPED=${W}/tp-trapped" "FAKE_RELEASE=${rel}" /bin/bash "${d}/test-runner.sh" > "${d}.term.out" 2>&1 &
  r=$!
  n=0
  while { [ ! -s "${W}/tp-pids" ] || [ ! -s "${W}/tp-kids" ]; } && [ "$n" -lt 600 ]; do /bin/sleep 0.1; n=$((n + 1)); done
  read -r suite dir tally < "${W}/tp-pids"
  read -r kid < "${W}/tp-kids"
  TP_LIVE=unseen
  if tp_alive "$suite" && tp_alive "$kid"; then TP_LIVE=live; fi
  kill -TERM "$r" 2>/dev/null
  if [ "$twice" = 1 ]; then
    n=0
    while [ ! -s "${W}/tp-trapped" ] && [ "$n" -lt 100 ]; do /bin/sleep 0.1; n=$((n + 1)); done
    kill -TERM "$r" 2>/dev/null
  fi
  : > "$rel"
  wait "$r"
  TP_RC=$?
  # A process the TERM ended can still be tearing down when the runner returns: the reads below wait
  # up to three seconds for both to be gone, so a survivor is one still running after that.
  n=0
  while { tp_alive "$suite" || tp_alive "$kid"; } && [ "$n" -lt 30 ]; do /bin/sleep 0.1; n=$((n + 1)); done
  TP_SUITE=gone; if tp_alive "$suite"; then TP_SUITE=running; fi
  TP_KID=gone; if tp_alive "$kid"; then TP_KID=running; fi
  TP_DIR=removed; if [ -n "$dir" ] && [ -d "$dir" ]; then TP_DIR=present; fi
  tally="${tally%/tail/tally}"
  TP_HOME=inside; case "$dir" in "${W}/tp-tmp/"*) ;; *) TP_HOME=outside ;; esac
  case "$tally" in none|"${W}/tp-tmp/"*) ;; *) TP_HOME=outside ;; esac
  [ "$TP_HOME" = inside ] || TP_OUTSIDE=$(( ${TP_OUTSIDE:-0} + 1 ))
  TP_WORK=none; if [ -n "$tally" ] && [ "$tally" != none ]; then TP_WORK=removed; [ ! -d "$tally" ] || TP_WORK=present; fi
  [ -z "$suite" ] || /usr/bin/pkill -KILL -P "$suite" 2>/dev/null
  for p in "$suite" "$kid"; do [ -z "$p" ] || kill -KILL "$p" 2>/dev/null; done
  for p in "$dir" "$tally"; do case "$p" in "${W}/tp-tmp/"*) /bin/rm -rf "$p" ;; esac; done
}
D7="${W}/run7"
mkrun "$D7" 1 "# no rows"
/bin/cp "${W}/plain.test.sh" "${W}/slow.test.sh" "$D7/"
mkbuilder "$D7"
term_probe "$D7" 0
check "TAS-LANES-TERM: a TERM to a lanes run stops the lane's running suite and its sleeping child, waits for them, then removes the lane's TMPDIR" \
  "${TP_LIVE} ${TP_RC} ${TP_SUITE} ${TP_KID} ${TP_DIR}" "live 143 gone gone removed"
# The control: the same run with the suite left in the runner's process group, as before suites
# had groups of their own, stops the suite alone, and its child survives the run.
D7C="${W}/run7c"
mkrun "$D7C" 1 "# no rows"
/bin/cp "${W}/plain.test.sh" "${W}/slow.test.sh" "$D7C/"
mkbuilder "$D7C"
/usr/bin/sed 's/setpgrp(0, 0); //' "${D7}/test-runner.sh" > "${D7C}/test-runner.sh"
term_probe "$D7C" 0
check "TAS-LANES-TERM-CTL: without a process group of its own, the suite's sleeping child outlives the run (control)" \
  "$(/usr/bin/grep -c 'setpgrp(0, 0)' "${D7}/test-runner.sh") $(/usr/bin/grep -c 'setpgrp(0, 0)' "${D7C}/test-runner.sh") ${TP_LIVE} ${TP_RC} ${TP_SUITE} ${TP_KID}" \
  "1 0 live 143 gone running"
# A second TERM, sent while the runner waits for the phase-2 suite it stopped, does not cut the
# cleanup short: the config root and the work directory go all the same.
D9="${W}/run9"
mkrun "$D9" 1 "# no rows"
/bin/cp "${W}/plain.test.sh" "${W}/tail.test.sh" "$D9/"
mkbuilder "$D9"
term_probe "$D9" 1
check "TAS-LANES-TERM-TWICE: two TERMs to a lanes run in its timing tail stop the suite and its child, and still remove the config root and the work directory" \
  "${TP_LIVE} ${TP_RC} ${TP_SUITE} ${TP_KID} ${TP_DIR} ${TP_WORK}" "live 143 gone gone removed removed"
# The control: without the cleanup's ignore, the second TERM ends the runner mid-cleanup.
D9C="${W}/run9c"
mkrun "$D9C" 1 "# no rows"
/bin/cp "${W}/plain.test.sh" "${W}/tail.test.sh" "$D9C/"
mkbuilder "$D9C"
/usr/bin/sed "/trap '' TERM INT  # a second signal/d" "${D9}/test-runner.sh" > "${D9C}/test-runner.sh"
term_probe "$D9C" 1
check "TAS-LANES-TERM-TWICE-CTL: without the cleanup's ignore, a second TERM leaves the config root and the work directory behind (control)" \
  "$(/usr/bin/grep -c "^  trap '' TERM INT" "${D9}/test-runner.sh") $(/usr/bin/grep -c "^  trap '' TERM INT" "${D9C}/test-runner.sh") ${TP_LIVE} ${TP_DIR} ${TP_WORK}" \
  "1 0 live present present"
# Every probe's run made its temporary paths under the probe's own TMPDIR, so a run cut short, as
# in the control above, leaves nothing outside the suite's work directory.
check "TAS-LANES-TERM-HOME: each probe's recorded paths lie under its own TMPDIR, on every platform" \
  "${TP_N} ${TP_OUTSIDE:-0}" "4 0"
# tp_alive itself. A child that has ended under a parent that never reaps it stays a zombie: kill -0
# still finds it, and tp_alive reads it as gone. Its parent, asleep, reads as running. The parent
# is perl, which installs no child handler, so nothing reaps the child before the reads.
: > "${W}/zpid"
/usr/bin/perl -e 'my $k = fork; exit 0 unless $k; open(my $f, ">", $ARGV[0]) or die; print $f "$k\n"; close $f; sleep 120' \
  "${W}/zpid" &
zp=$!
n=0; zk=""; zs=""
while [ "$n" -lt 300 ]; do
  read -r zk < "${W}/zpid"
  if [ -n "$zk" ]; then
    zs="$(/bin/ps -o stat= -p "$zk" 2>/dev/null)"; zs="${zs//[[:space:]]/}"
    case "$zs" in Z*) break ;; esac
  fi
  /bin/sleep 0.1; n=$((n + 1))
done
z_kill=no; if [ -n "$zk" ] && kill -0 "$zk" 2>/dev/null; then z_kill=yes; fi
z_alive=gone; if tp_alive "$zk"; then z_alive=running; fi
p_alive=gone; if tp_alive "$zp"; then p_alive=running; fi
kill -KILL "$zp" 2>/dev/null; wait "$zp" 2>/dev/null
check "TAS-LANES-TERM-ZOMBIE: a child that has ended under a parent that never reaps it reads gone, though kill -0 still finds it; its sleeping parent reads running" \
  "${zs:0:1} ${z_kill} ${z_alive} ${p_alive}" "Z yes gone running"
# A suite that ignores TERM, as does the sleeping child it waits for (an ignored signal stays ignored
# across exec), is killed with its process group once STOP_GRACE has passed, so a cancelled run ends.
/bin/cat > "${W}/ign.test.sh" <<'IGN'
#!/bin/bash
[ -n "${FAKE_PIDS:-}" ] || { printf 'Total: 0  PASS: 0  FAIL: 0\n'; exit 1; }
trap '' TERM
/bin/sleep 120 &
/usr/bin/printf '%s %s %s\n' "$$" "${TMPDIR:-none}" "$!" >> "$FAKE_PIDS"
wait "$!"
printf 'Total: 0  PASS: 0  FAIL: 0\n'
IGN
# ign_probe <fixture dir> <deciseconds> — runs the fixture's runner with two lanes and a STOP_GRACE of
# one second, waits until ign.test.sh has recorded "<pid> <TMPDIR> <child>", sends one TERM, and waits
# up to <deciseconds> for the runner to end. Sets IG_LIVE, IG_END (ended or running), IG_RC, IG_SUITE,
# IG_KID and IG_DIR. Whatever the run leaves running is killed afterwards.
ign_probe() {
  local d="$1" bound="$2" r n p suite="" dir="" kid=""
  : > "${W}/ig-pids"
  /bin/mkdir -p "${W}/tp-tmp"
  /usr/bin/env -u GITHUB_ACTIONS -u GITHUB_EVENT_NAME -u GITHUB_RUN_ATTEMPT -u GITHUB_STEP_SUMMARY -u PMO_HOOK_SUITES \
    PMO_HOOK_LANES=2 PMO_HOOK_STOP_GRACE=1 "PATH=${W}/tp-bin:${PATH}" "TMPDIR=${W}/tp-tmp" "FAKE_PIDS=${W}/ig-pids" \
    /bin/bash "${d}/test-runner.sh" > "${d}.ign.out" 2>&1 &
  r=$!
  n=0
  while [ ! -s "${W}/ig-pids" ] && [ "$n" -lt 600 ]; do /bin/sleep 0.1; n=$((n + 1)); done
  read -r suite dir kid < "${W}/ig-pids"
  IG_LIVE=unseen; if tp_alive "$suite" && tp_alive "$kid"; then IG_LIVE=live; fi
  kill -TERM "$r" 2>/dev/null
  n=0
  while kill -0 "$r" 2>/dev/null && [ "$n" -lt "$bound" ]; do /bin/sleep 0.1; n=$((n + 1)); done
  IG_END=running; IG_RC=none
  if ! kill -0 "$r" 2>/dev/null; then IG_END=ended; wait "$r"; IG_RC=$?; fi
  n=0
  while { tp_alive "$suite" || tp_alive "$kid"; } && [ "$IG_END" = ended ] && [ "$n" -lt 30 ]; do /bin/sleep 0.1; n=$((n + 1)); done
  IG_SUITE=gone; if tp_alive "$suite"; then IG_SUITE=running; fi
  IG_KID=gone; if tp_alive "$kid"; then IG_KID=running; fi
  IG_DIR=removed; if [ -n "$dir" ] && [ -d "$dir" ]; then IG_DIR=present; fi
  /usr/bin/pkill -KILL -P "$r" 2>/dev/null
  kill -KILL "$r" 2>/dev/null; wait "$r" 2>/dev/null
  [ -z "$suite" ] || kill -KILL -- "-$suite" 2>/dev/null
  for p in "$suite" "$kid"; do [ -z "$p" ] || kill -KILL "$p" 2>/dev/null; done
  case "$dir" in "${W}/tp-tmp/"*) /bin/rm -rf "$dir" ;; esac
}
D11="${W}/run11"
mkrun "$D11" 1 "# no rows"
/bin/cp "${W}/plain.test.sh" "${W}/ign.test.sh" "$D11/"
mkbuilder "$D11"
ign_probe "$D11" 200
check "TAS-LANES-TERM-IGNORED: a lane suite that ignores TERM is killed with its child once STOP_GRACE has passed, and the run still ends and removes its work" \
  "${IG_LIVE} ${IG_END} ${IG_RC} ${IG_SUITE} ${IG_KID} ${IG_DIR}" "live ended 143 gone gone removed"
# The control: without the kill once the bound has passed, the same run is still waiting on that suite.
D11C="${W}/run11c"
mkrun "$D11C" 1 "# no rows"
/bin/cp "${W}/plain.test.sh" "${W}/ign.test.sh" "$D11C/"
mkbuilder "$D11C"
/usr/bin/sed '/^  stop_alive "\$1" && { kill -KILL/d' "${D11}/test-runner.sh" > "${D11C}/test-runner.sh"
ign_probe "$D11C" 50
check "TAS-LANES-TERM-IGNORED-CTL: without the kill once the bound has passed, that run is still waiting on the suite (control)" \
  "$(/usr/bin/grep -c '^  stop_alive "$1" && { kill -KILL' "${D11}/test-runner.sh") $(/usr/bin/grep -c '^  stop_alive "$1" && { kill -KILL' "${D11C}/test-runner.sh") ${IG_LIVE} ${IG_END}" \
  "1 0 live running"
# The kill reaches only a job of the runner's own shell. The runner's stop_wait, with no
# grace, over one of its own running jobs and over a live process that is not one of its jobs, which
# is what an ended child's pid becomes once another process takes it: the job is killed, the other
# process is left running. The control reads liveness from the pid alone, as kill -0 does, and
# kills the other process too.
STOP_SRC="$(/usr/bin/sed -n '/^stop_alive() {$/,/^}$/p; /^stop_wait() {$/,/^}$/p' "${HERE}/test-runner.sh")"
# shellcheck disable=SC2016  # a program for the probe shell: it expands its own variables
STOP_PROBE='
alive() { local st; st="$(/bin/ps -o stat= -p "$1" 2>/dev/null)"; st="${st//[[:space:]]/}"; case "$st" in ""|Z*) return 1 ;; esac; return 0; }
( /bin/sleep 30 > /dev/null 2>&1 & echo "$!" > "$1" )
read -r other < "$1"
/bin/sleep 30 &
own=$!
stop_wait "$own" 0
o=gone; if alive "$own"; then o=running; fi
stop_wait "$other" 0
n=0; while alive "$other" && [ "$n" -lt 20 ]; do /bin/sleep 0.1; n=$((n + 1)); done
x=gone; if alive "$other"; then x=running; fi
kill -KILL "$own" "$other" 2>/dev/null
echo "job=${o} other=${x}"'
stop_probe() { clean /bin/bash -c "${1}${STOP_PROBE}" stop-probe "${W}/stop-other.pid" 2>&1; }
check "TAS-LANES-STOP-JOBS: the runner's stop kills its own running job and leaves a process that is not one of its jobs running" \
  "$(/usr/bin/printf '%s\n' "$STOP_SRC" | /usr/bin/grep -c '^  stop_alive "$1" && { kill -KILL') $(stop_probe "$STOP_SRC")" "1 job=gone other=running"
check "TAS-LANES-STOP-JOBS-CTL: with liveness read from the pid alone, the same stop kills that other process too (control)" \
  "$(stop_probe "$(/usr/bin/printf '%s\n' "$STOP_SRC" | /usr/bin/sed 's/stop_alive "\$1" &&/kill -0 "$1" 2>\/dev\/null \&\&/')")" "job=gone other=gone"
# A job stopped by a signal is still one of the runner's jobs. Its stop_wait, with no grace, over its
# own job stopped by SIGSTOP and seen stopped by ps kills and reaps it rather than waiting on it. A
# watchdog ends the job after five seconds if the stop leaves it, and records the state it found it
# in. The control denies the job's liveness, as a job table read for running jobs alone does once
# bash records the stop, and the watchdog finds the job still stopped. The job leads a process group
# of its own, as a suite does in a lanes run, and is stopped only once it does: a stopped process in
# the probe shell's own group, which is orphaned where that shell leads its session, was seen
# running again before the read.
# shellcheck disable=SC2016  # a program for the probe shell: it expands its own variables
STOPPED_PROBE='
st() { local s; s="$(/bin/ps -o stat= -p "$1" 2>/dev/null)"; s="${s//[[:space:]]/}"; /usr/bin/printf "%s" "${s:0:1}"; }
pg() { local g; g="$(/bin/ps -o pgid= -p "$1" 2>/dev/null)"; /usr/bin/printf "%s" "${g//[[:space:]]/}"; }
/usr/bin/perl -e "setpgrp(0, 0); exec @ARGV or die" /bin/sleep 30 &
own=$!
n=0; while [ "$(pg "$own")" != "$own" ] && [ "$n" -lt 50 ]; do /bin/sleep 0.1; n=$((n + 1)); done
kill -STOP "$own"
n=0; while [ "$(st "$own")" != T ] && [ "$n" -lt 50 ]; do /bin/sleep 0.1; n=$((n + 1)); done
before="$(st "$own")"
( n=0; while [ ! -e "$1.done" ] && [ "$n" -lt 50 ]; do /bin/sleep 0.1; n=$((n + 1)); done
  [ -e "$1.done" ] || { st "$own" > "$1.dog"; kill -KILL "$own"; } ) &
dog=$!
stop_wait "$own" 0
: > "$1.done"
wait "$dog"
d=idle; [ ! -e "$1.dog" ] || d="$(/bin/cat "$1.dog")"
j=gone; case "$(st "$own")" in ""|Z) ;; *) j=running ;; esac
kill -KILL "$own" 2>/dev/null
echo "before=${before} job=${j} dog=${d}"'
stopped_probe() { clean /bin/bash -c "${1}${STOPPED_PROBE}" stopped-probe "$2" 2>&1; }
check "TAS-LANES-STOP-STOPPED: the runner's stop kills and reaps its own job stopped by a signal rather than waiting on it" \
  "$(/usr/bin/printf '%s\n' "$STOP_SRC" | /usr/bin/grep -cF 'j="$(jobs -pr; jobs -ps)"') $(stopped_probe "$STOP_SRC" "${W}/stopped-a")" \
  "1 before=T job=gone dog=idle"
check "TAS-LANES-STOP-STOPPED-CTL: with the stopped job's liveness denied, the same stop leaves it, and the watchdog finds it still stopped (control)" \
  "$(stopped_probe "$(/usr/bin/printf '%s\n' "$STOP_SRC" | /usr/bin/sed 's/^  j="\$(jobs -pr; jobs -ps)"$/  return 1/')" "${W}/stopped-c")" \
  "before=T job=gone dog=T"

# ── A suite marked for the whole-suite tail runs only in phase 2, alone, whole ──
# Three lane suites mark a file busy while they run and done when they finish; each carries the
# marker below its first command, where it is not read. whole.test.sh carries it in its header: it
# records the phase and the TMPDIR it ran with and how many lane suites were busy and done when it
# started, and has one enrolled timing arm, so both verdicts reach its tally.
/bin/cat > "${W}/busy.tmpl" <<'BUSY'
#!/bin/bash
[ -n "${FAKE_WHOLE:-}" ] || { printf 'Total: 0  PASS: 0  FAIL: 0\n'; exit 1; }
n="${0##*/}"; n="${n%.test.sh}"
: > "${FAKE_WHOLE}/busy.${n}"
/bin/sleep 0.2
/bin/mv "${FAKE_WHOLE}/busy.${n}" "${FAKE_WHOLE}/done.${n}"
# hook-harness: tail — below the first command, so not this suite's marker
echo "PASS: B-1"
printf 'Total: 1  PASS: 1  FAIL: 0\n'
BUSY
/bin/cat > "${W}/whole.test.sh" <<'WHOLE'
#!/bin/bash
# The whole-suite tail fixture.
# hook-harness: tail — a fixture that must see every other suite finished
. "$(cd "$(dirname "$0")" && pwd -P)/timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }
type tas_correctness_off >/dev/null 2>&1 || tas_correctness_off() { return 1; }
[ -n "${FAKE_WHOLE:-}" ] || { printf 'Total: 0  PASS: 0  FAIL: 0\n'; exit 1; }
busy=0; fin=0
for f in "${FAKE_WHOLE}"/busy.*; do [ -e "$f" ] && busy=$((busy + 1)); done
for f in "${FAKE_WHOLE}"/done.*; do [ -e "$f" ] && fin=$((fin + 1)); done
# own: exactly the TMPDIR the arm gave the runner; lane: a lane's (the runner makes its lanes'
# work directory with mktemp, which is not under that TMPDIR everywhere); other: anything else.
# The arm sets the runner's TMPDIR, so this suite never sees a lane TMPDIR inherited from a run
# of this suite that is itself in a lane.
case "${TMPDIR:-}" in
  "${FAKE_OWN_TMP:-/nonexistent}") where=own ;;
  */L[0-9]*/t) where=lane ;;
  *) where=other ;;
esac
/usr/bin/printf '%s %s %s %s\n' "${PMO_HOOK_PHASE:-unset}" "$where" "$busy" "$fin" >> "${FAKE_WHOLE}/record"
PASS=0
if ! tas_correctness_off; then
  echo "PASS: W-1"; echo "PASS: W-2"; PASS=$((PASS + 2))
fi
if ! timing_arm_skip W-T; then echo "PASS: W-T"; PASS=$((PASS + 1)); fi
FAILN=0
if [ "${FAKE_WHOLE_FAIL:-0}" = 1 ]; then echo "FAIL: W-F"; FAILN=1; fi
[ "${FAKE_WHOLE_NOSUM:-0}" = 1 ] && exit 1
printf 'Total: %d  PASS: %d  FAIL: %d\n' "$((PASS + FAILN))" "$PASS" "$FAILN"
exit "$FAILN"
WHOLE
# mkwhole <dir> <marker sed script> — a fixture run of the three lane suites and whole.test.sh,
# its header marker edited by the sed script (an empty script leaves it as it is).
mkwhole() {
  local d="$1" b
  mkrun "$d" 1 "# no rows"
  for b in busy1 busy2 busy3; do /bin/cp "${W}/busy.tmpl" "${d}/${b}.test.sh"; done
  LC_ALL=C /usr/bin/sed "${2:-}" "${W}/whole.test.sh" > "${d}/whole.test.sh"
  mkbuilder "$d"
}
# whole_run <dir> <tag> [VAR=value ...] — the fixture's runner, with a fresh record directory and
# a TMPDIR of its own, which the marked suite compares its own TMPDIR with.
whole_run() {
  local d="$1" t="$2"; shift 2
  /bin/mkdir -p "${W}/wh-${t}/tmp"
  runner "$d" "FAKE_WHOLE=${W}/wh-${t}" "TMPDIR=${W}/wh-${t}/tmp" "FAKE_OWN_TMP=${W}/wh-${t}/tmp" "$@"
  WH_REC="$(/bin/cat "${W}/wh-${t}/record" 2>/dev/null | /usr/bin/tr '\n' '|')"
  # Where its first run was, without the busy and done counts, which a lane run races.
  WH_WHERE="$(/usr/bin/awk 'NR == 1 { print $1, $2 }' "${W}/wh-${t}/record" 2>/dev/null)"
}
WHMARK='^# hook-harness: tail — a fixture that must see every other suite finished$'
D10="${W}/run10"
mkwhole "$D10" ""
whole_run "$D10" s1 "${RUNENV[@]}" PMO_HOOK_LANES=1
S_RC="$RUNNER_RC"; S_MARK="$(markers)"; S_ACC="$(accounts)"; S_END="$(endsel)"; S_REC="$WH_REC"
S_AGG="$(grab '^AGGREGATE: ')"
whole_run "$D10" l1 "${RUNENV[@]}" PMO_HOOK_LANES=3
check "TAS-TAIL-RUN: a marked suite takes no lane and runs whole in phase 2, alone, after every lane, with no phase and the run's own TMPDIR" \
  "${RUNNER_RC} $(grab -c '^hook harness lanes: 3 ') $(grab -c '^phase 1: whole.test.sh runs whole in phase 2, alone: a fixture that must see every other suite finished$') $(grab -c '^phase 2: whole.test.sh runs whole, alone$') ${WH_REC}" \
  "0 1 1 1 unset own 0 3|"
check "TAS-TAIL-HEADER: a marker below a suite's first command is not its marker: the lane suites run in lanes, and no ERROR" \
  "$(grab -c '^phase 1: busy[123].test.sh lane=[1-3] ') $(grab -c '^ERROR')" "3 0"
check "TAS-TAIL-REPORT: its report is phase1=0 + phase2=<total>, with one phase-2 ELAPSED line and no phase-1 one" \
  "$(grab -c '^ASSERTIONS: whole.test.sh phase1=0 + phase2=3 = 3  PASS: 3  FAIL: 0$') $(grab -cE '^ELAPSED: whole.test.sh phase=2 [0-9]+s$') $(grab -c '^ELAPSED: whole.test.sh phase=1') $(grab -c '^----- running: whole.test.sh -----$')" \
  "1 1 0 1"
check "TAS-TAIL-TOTAL: under verdict=run the lanes run's markers, totals, aggregate and end line are the serial run's, and the serial run ran it in order" \
  "$(markers)|$(accounts)|$(grab '^AGGREGATE: ')|$(endsel)|${S_RC} ${S_REC}" "${S_MARK}|${S_ACC}|${S_AGG}|${S_END}|0 unset own 0 3|"
whole_run "$D10" s2 "${SKIPENV[@]}" PMO_HOOK_LANES=1
S_RC="$RUNNER_RC"; S_ACC="$(accounts)"; S_END="$(endsel)"; S_AGG="$(grab '^AGGREGATE: ')"
whole_run "$D10" l2 "${SKIPENV[@]}" PMO_HOOK_LANES=3
check "TAS-TAIL-SKIP: under verdict=skip it still runs whole in phase 2, reports its skipped arm once, and the totals, aggregate and end line are the serial run's" \
  "${S_RC} ${RUNNER_RC} $(grab -c '^phase 2: whole.test.sh runs whole, alone$') $(grab -c '^timing-arm skip: whole.test.sh W-T: not run, ') $(grab -c '^ASSERTIONS: whole.test.sh phase1=0 + phase2=2 = 2  PASS: 2  FAIL: 0$') ${WH_REC}|$(accounts)|$(grab '^AGGREGATE: ')|$(endsel)" \
  "0 0 1 1 1 unset own 0 3||${S_ACC}|${S_AGG}|${S_END}"
whole_run "$D10" l3 "${RUNENV[@]}" PMO_HOOK_LANES=3 PMO_HOOK_PHASE=correctness
check "TAS-TAIL-NOPHASE: a PMO_HOOK_PHASE in the runner's own environment does not reach the suite that runs whole" \
  "${RUNNER_RC} ${WH_REC}" "0 unset own 0 3|"
# A marked suite that fails fails the run as it does serially; one that prints no summary is the
# no-summary ERROR. FAKE_WHOLE_FAIL adds one FAIL line and exit 1; FAKE_WHOLE_NOSUM ends it
# before its summary.
whole_run "$D10" f1 "${RUNENV[@]}" PMO_HOOK_LANES=1 FAKE_WHOLE_FAIL=1
S_RC="$RUNNER_RC"; S_ACC="$(accounts)"; S_AGG="$(grab '^AGGREGATE: ')"
S_F="$(grab -c '^FAIL: W-F$') $(grab -c '^  - whole.test.sh$')"
whole_run "$D10" f3 "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_WHOLE_FAIL=1
check "TAS-TAIL-FAIL: a marked suite's FAIL line and exit fail a lanes run as they fail the serial run: forwarded once, counted in its totals, the suite listed failed" \
  "${RUNNER_RC} $(grab -c '^FAIL: W-F$') $(grab -c '^whole.test.sh — Total: 4  PASS: 3  FAIL: 1$') $(grab -c '^ASSERTIONS: whole.test.sh phase1=0 + phase2=4 = 4  PASS: 3  FAIL: 1$') $(grab -c '^  - whole.test.sh$')|$(accounts)|$(grab '^AGGREGATE: ')|${S_RC} ${S_F}" \
  "1 1 1 1 1|${S_ACC}|${S_AGG}|1 1 1"
whole_run "$D10" n3 "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_WHOLE_NOSUM=1
check "TAS-TAIL-NOSUM: a marked suite that prints no summary fails a lanes run with the no-summary ERROR" \
  "${RUNNER_RC} $(grab -c '^ERROR: whole.test.sh produced no summary line$') $(grab -c '^  - whole.test.sh (no summary)$') $(grab -c '^ASSERTIONS: whole.test.sh ')" \
  "1 1 1 0"
# The control: with the marker removed, the same suite runs in a lane in phase 1.
D10C="${W}/run10c"
mkwhole "$D10C" "/^# hook-harness: tail /d"
whole_run "$D10C" c1 "${RUNENV[@]}" PMO_HOOK_LANES=3
check "TAS-TAIL-CTL: with the marker removed the suite runs in a lane in phase 1, its timing arm in phase 2 (control)" \
  "$(/usr/bin/grep -c "$WHMARK" "${D10}/whole.test.sh") $(/usr/bin/grep -c "$WHMARK" "${D10C}/whole.test.sh") ${RUNNER_RC} ${WH_WHERE} $(grab -c '^phase 1: whole.test.sh lane=[1-3] ') $(grab -c '^phase 2: whole.test.sh runs whole') $(grab -c '^ASSERTIONS: whole.test.sh phase1=2 + phase2=1 = 3  PASS: 3  FAIL: 0$')" \
  "1 0 0 correctness lane 1 0 1"
# A marker in another form is an error the Linux checker reads, in a lanes run and a serial one,
# and the suite runs unmarked.
D10M="${W}/run10m"
mkwhole "$D10M" "s/^# hook-harness: tail — /# hook-harness: tail - /"
whole_run "$D10M" m1 "${RUNENV[@]}" PMO_HOOK_LANES=3
wh_m="${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): whole.test.sh carries a hook-harness marker the runner does not read, so it runs unmarked: # hook-harness: tail - a fixture') $(grab -c '^  - whole.test.sh (hook-harness marker)$') ${WH_WHERE}"
whole_run "$D10M" m2 "${RUNENV[@]}" PMO_HOOK_LANES=1
check "TAS-TAIL-MALFORMED: a marker in another form fails the run with a seam ERROR, lanes or serial, and the suite runs unmarked" \
  "${wh_m} | ${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): whole.test.sh carries a hook-harness marker')" \
  "1 1 1 correctness lane | 1 1"
# The real tree. The runner's own marker reader, taken from the runner beside this suite, reads the
# tail reason of every suite beside it that carries the marker at the start of a line, ghsa-xxjm
# among them. A command or an indented comment above a marker ends the leading comment block, which
# would leave the suite unmarked and back in a contended lane.
TAIL_READER="$(LC_ALL=C /usr/bin/awk '/^TAIL_MARK=/ { print; next } /^suite_tail_reason\(\) \{$/ { f = 1 } f { print } f && /^}$/ { exit }' "${HERE}/test-runner.sh")"
# tail_scan <dir> — "<suite> <carries a marker line> <reader exit> <reason|none>" for each suite there.
tail_scan() {
  ( TAIL_MARK=""
    eval "$TAIL_READER"
    for f in "$1"/*.test.sh; do
      [ "${f##*/}" != "$SUITE" ] || continue
      c=0; if LC_ALL=C /usr/bin/awk -v m="$TAIL_MARK" 'index($0, m) == 1 { f = 1 } END { exit !f }' "$f"; then c=1; fi
      r="$(suite_tail_reason "$f")"; rc=$?
      r="${r:+reason}"
      /usr/bin/printf '%s %s %s %s\n' "${f##*/}" "$c" "$rc" "${r:-none}"
    done )
}
tail_sum() {
  /usr/bin/awk '$1 == "ghsa-xxjm-long-input-matchers.test.sh" { g = $2 " " $3 " " $4 }
    $2 == 1 && ($3 != 0 || $4 != "reason") { u++ } END { printf "ghsa=[%s] unread=%d", g, u }'
}
if [ ! -r "${HERE}/ghsa-xxjm-long-input-matchers.test.sh" ]; then
  fail "TAS-TAIL-REAL: ghsa-xxjm-long-input-matchers.test.sh is not readable beside this suite"
else
  check "TAS-TAIL-REAL: the runner's own reader reads the tail reason of every suite beside this one that carries the marker, ghsa-xxjm among them" \
    "$(/usr/bin/printf '%s\n' "$TAIL_READER" | /usr/bin/grep -c '^suite_tail_reason() {$') $(tail_scan "$HERE" | tail_sum)" "1 ghsa=[1 0 reason] unread=0"
  # The control: a copy with a command above the marker, and one with an indented comment there, read unmarked.
  /bin/mkdir -p "${W}/tail-real"
  LC_ALL=C /usr/bin/awk 'index($0, "# hook-harness: tail ") == 1 && !d { print "true"; d = 1 } { print }' \
    "${HERE}/ghsa-xxjm-long-input-matchers.test.sh" > "${W}/tail-real/ghsa-xxjm-long-input-matchers.test.sh"
  LC_ALL=C /usr/bin/awk 'index($0, "# hook-harness: tail ") == 1 && !d { print "  # an indented note"; d = 1 } { print }' \
    "${HERE}/ghsa-xxjm-long-input-matchers.test.sh" > "${W}/tail-real/indented.test.sh"
  check "TAS-TAIL-REAL-CTL: a command or an indented comment above the marker leaves a copy unmarked, and the scan reads both (control)" \
    "$(tail_scan "${W}/tail-real" | tail_sum)" "ghsa=[1 0 none] unread=2"
fi

# ── A split run: phase 1 and phase 2 in two jobs, and a join that reads them as one run ──
# D20 holds a suite of each kind: enrolled and defect-named timing arms (phase), a phase-only arm
# and an enrolled one (po), a family report (meas), no timing arm (plain), and one that runs
# whole (whole). Each half writes its artifact under ${W}/sp-<tag>/<half>, as a job uploads it.
D20="${W}/run20"
mkrun "$D20" 1 "${PHASEROWS[@]}"
/bin/cp "${W}/phase.test.sh" "${W}/plain.test.sh" "${W}/po.test.sh" "${W}/meas.test.sh" "${W}/whole.test.sh" "$D20/"
mkbuilder "$D20"
/bin/mkdir -p "${W}/wh-split"
# runner_arg <dir> <argument> [VAR=value ...] — the runner with one argument; sets RUNNER_OUT and RUNNER_RC.
runner_arg() {
  local d="$1" a="$2"; shift 2
  RUNNER_OUT="$(clean "$@" /bin/bash "${d}/test-runner.sh" "$a" 2>&1)"
  RUNNER_RC=$?
}
# join_run <dir> <artifacts dir> [VAR=value ...] — the join over the halves under <artifacts dir>,
# both upstream jobs reported successful unless the given environment says otherwise.
join_run() {
  local d="$1" o="$2"; shift 2
  runner "$d" "${PRENV[@]}" PMO_HOOK_JOIN_CORRECTNESS_RESULT=success PMO_HOOK_JOIN_TIMING_RESULT=success "$@" \
    PMO_HOOK_SPLIT=join "PMO_HOOK_SPLIT_IN=${o}"
}
# split_run <dir> <tag> [VAR=value ...] — the correctness half, the timing half, each followed by its
# manifest step, then the join, all with the given environment. Sets C_RC, C_OUT, T_RC, T_OUT, and
# RUNNER_OUT and RUNNER_RC from the join.
split_run() {
  local d="$1" o="${W}/sp-${2}"; shift 2
  /bin/rm -rf "$o"
  runner "$d" "$@" "FAKE_WHOLE=${W}/wh-split" PMO_HOOK_LANES=3 PMO_HOOK_SPLIT=correctness "PMO_HOOK_SPLIT_OUT=${o}/correctness"
  C_RC="$RUNNER_RC"; C_OUT="$RUNNER_OUT"
  runner_arg "$d" --manifest "$@" PMO_HOOK_SPLIT=correctness "PMO_HOOK_SPLIT_OUT=${o}/correctness" \
    "PMO_HOOK_JOB=Hook test harness (macOS)" GITHUB_SHA=0123abcd ImageOS=fixture ImageVersion=1
  runner "$d" "$@" "FAKE_WHOLE=${W}/wh-split" PMO_HOOK_SPLIT=timing "PMO_HOOK_SPLIT_OUT=${o}/timing"
  T_RC="$RUNNER_RC"; T_OUT="$RUNNER_OUT"
  runner_arg "$d" --manifest "$@" PMO_HOOK_SPLIT=timing "PMO_HOOK_SPLIT_OUT=${o}/timing" \
    "PMO_HOOK_JOB=Hook timing arms (macOS)" GITHUB_SHA=0123abcd ImageOS=fixture ImageVersion=1
  join_run "$d" "$o"
}
# cnt <output> <pattern> — the lines of <output> matching <pattern>.
cnt() { /usr/bin/printf '%s\n' "$1" | /usr/bin/grep -c "$2"; }
skiplines() { /usr/bin/printf '%s\n' "$1" | /usr/bin/grep '^timing-arm skip: ' | LC_ALL=C /usr/bin/sort | /usr/bin/tr '\n' ';'; }
# mkey <manifest> <key>... — the named keys' lines, in the order named; a key absent reads <key>=ABSENT.
mkey() {
  local m="$1" k; shift
  for k in "$@"; do
    /usr/bin/awk -v k="$k" 'index($0, k "=") == 1 { print; f = 1; exit } END { if (!f) print k "=ABSENT" }' "$m" 2>/dev/null
  done | /usr/bin/tr '\n' ' '
}
for v in run skip; do
  if [ "$v" = run ]; then ENV20=("${RUNENV[@]}"); else ENV20=("${SKIPENV[@]}"); fi
  runner "$D20" "${ENV20[@]}" "FAKE_WHOLE=${W}/wh-split" PMO_HOOK_LANES=1
  S_RC="$RUNNER_RC"; S_MARK="$(markers)"; S_ACC="$(accounts)"; S_END="$(endsel)"; S_AGG="$(grab '^AGGREGATE: ')"
  S_SKIPS="$(skiplines "$RUNNER_OUT")"; S_NSKIP="$(endsel | /usr/bin/sed -n 's/.* skipped=\([0-9]*\) of .*/\1/p')"
  split_run "$D20" "$v" "${ENV20[@]}"
  check "TAS-SPLIT-${v}: under verdict=${v} the two halves and the join each exit 0, and the join's markers, accounts, aggregate and end line are the serial run's" \
    "${S_RC} ${C_RC} ${T_RC} ${RUNNER_RC}|$(markers)|$(accounts)|$(grab '^AGGREGATE: ')|$(endsel)" "0 0 0 0|${S_MARK}|${S_ACC}|${S_AGG}|${S_END}"
  check "TAS-SPLIT-SEAM-${v}: under verdict=${v} the join's seam checks find nothing, and it reports each skip line the serial run printed, once" \
    "$(grab -c '^ERROR')|$(skiplines "$RUNNER_OUT")" "0|${S_SKIPS}"
  check "TAS-SPLIT-HALVES-${v}: under verdict=${v} neither half prints an AGGREGATE line, the correctness half prints no selection line and no skip line, and the timing half prints each skip line once" \
    "$(cnt "$C_OUT" '^AGGREGATE') $(cnt "$T_OUT" '^AGGREGATE') $(cnt "$C_OUT" '^timing-arm selection') $(cnt "$C_OUT" '^timing-arm skip: ') $([ "$(skiplines "$T_OUT")" = "$S_SKIPS" ] && echo same || echo differs)" \
    "0 0 0 0 same"
  check "TAS-SPLIT-LAUNCH-${v}: under verdict=${v} the timing half's launch set, read from the files, is the set phase 1 deferred" \
    "$(/usr/bin/tr '\n' ' ' < "${W}/sp-${v}/timing/launch.txt" 2>/dev/null)|$(/usr/bin/printf '%s\n' "$C_OUT" | /usr/bin/awk '/^phase 1: [^ ]+\.test\.sh / && (/ deferred=[1-9]/ || / runs whole in phase 2/) { printf "%s ", $3 }')" \
    "meas.test.sh phase.test.sh po.test.sh whole.test.sh |meas.test.sh phase.test.sh po.test.sh whole.test.sh "
  if [ "$v" = run ]; then
    NOTE_RUN="$(grab -c '^::notice title=hook harness join::')"
  else
    NOTE_SKIP="$(grab -c '^::notice title=hook harness join::')"; NOTE_TXT="$(grab '^::notice title=hook harness join::')"
    T_ENDL="$(/usr/bin/printf '%s\n' "$T_OUT" | /usr/bin/awk '/^timing-arm selection: verdict=/ && / skipped=/ { l = $0 } END { print l }')"
  fi
done
# The join's own notice over real halves, both joins run under GitHub Actions: none under run, and
# one under the sanctioned skip, quoting the timing half's end line.
check "TAS-SPLIT-NOTICE: over real halves the join carries no notice of its own under run, and one under the sanctioned skip that quotes the timing job's end line" \
  "${NOTE_RUN} ${NOTE_SKIP} $([ -n "$T_ENDL" ] && [ "$NOTE_TXT" = "::notice title=hook harness join::the timing job took the sanctioned selection skip (no hook input changed), so its enrolled timing arms did not run; ${T_ENDL#timing-arm selection: }" ] && echo quotes || echo differs)" "0 1 quotes"
# The skip-line count the once-check above compares is not vacuous: under skip the serial run printed
# one line per skipped arm, and skipped some.
check "TAS-SPLIT-SKIPLINES-CTL: the serial skip run printed one skip line per skipped arm, and at least one, so the once-check sees lines (control)" \
  "$(/usr/bin/printf '%s' "$S_SKIPS" | /usr/bin/tr ';' '\n' | /usr/bin/grep -c .) ${S_NSKIP:-none} $([ "${S_NSKIP:-0}" -gt 0 ] && echo some)" "${S_NSKIP:-none} ${S_NSKIP:-none} some"
# Phase 1 is blind to the verdict: the correctness half's tallies are the same under run and skip,
# where the timing half's, which apply it, are not.
tallies() { /bin/cat "${W}/sp-${1}/${2}"/*/tally 2>/dev/null | LC_ALL=C /usr/bin/sort | /usr/bin/tr '\t\n' '| '; }
check "TAS-SPLIT-BLIND: the correctness half's tally is the same under run and skip, and holds only deferred rows" \
  "$([ "$(tallies run correctness)" = "$(tallies skip correctness)" ] && echo same || echo differs) $(tallies run correctness | /usr/bin/tr ' ' '\n' | /usr/bin/grep -c '|deferred$') $(tallies run correctness | /usr/bin/tr ' ' '\n' | /usr/bin/grep -vc -e '|deferred$' -e '^$')" \
  "same 6 0"
check "TAS-SPLIT-BLIND-CTL: the timing half's tally, which applies the verdict, differs between them (control)" \
  "$([ "$(tallies run timing)" = "$(tallies skip timing)" ] && echo same || echo differs)" "differs"
check "TAS-SPLIT-MANIFEST: each half's manifest records its job, tree, head, attempt and image and its run's final state; the timing half's records the selection" \
  "$(mkey "${W}/sp-skip/correctness/manifest.txt" half job tree head run_attempt image state lanes selection)|$(mkey "${W}/sp-skip/timing/manifest.txt" half job tree head run_attempt image state lanes selection selection_reason)" \
  "half=correctness job=Hook test harness (macOS) tree=ran head=0123abcd run_attempt=1 image=fixture/1 state=final lanes=3 selection=ABSENT |half=timing job=Hook timing arms (macOS) tree=ran head=0123abcd run_attempt=1 image=fixture/1 state=final lanes=0 selection=skip selection_reason=no-hook-input-changed "
# The identical-tree skip: the runner never ran, and the manifest step still writes a manifest.
for h in correctness timing; do
  runner_arg "$D20" --manifest PMO_HOOK_SPLIT="$h" "PMO_HOOK_SPLIT_OUT=${W}/sp-its/${h}" "PMO_HOOK_JOB=${h} job" \
    PMO_HOOK_TREE=identical-tree-skip "PMO_HOOK_TREE_RELIED_ON=${URL}" GITHUB_SHA=0123abcd GITHUB_RUN_ATTEMPT=1
done
check "TAS-SPLIT-MANIFEST-SKIP: on the identical-tree skip the manifest is written with the tree and the job relied on, and no run state" \
  "${RUNNER_RC} $(mkey "${W}/sp-its/timing/manifest.txt" half tree relied_on state selection)" \
  "0 half=timing tree=identical-tree-skip relied_on=${URL} state=ABSENT selection=ABSENT "
# The join's own identical-tree verdict decides a half's skip: beside its own skip, which names the
# pull request's join it relied on, the join passes and names every run relied on; without it the
# join fails closed, naming the state and the remedy. The join prints the skip's one AGGREGATE line,
# naming the run it relied on, and no totals; its identity step reports the skip, so it adds no
# notice. Two halves that ran beside its own skip print the totals as the one AGGREGATE line and one
# notice that the skip its check allowed was not taken.
URL2="https://github.com/o/r/actions/runs/2/job/3"
OWNSKIP=(PMO_HOOK_JOIN_TREE=identical-tree-skip "PMO_HOOK_JOIN_TREE_RELIED_ON=${URL2}")
REMEDY="re-run all jobs: a later attempt runs every job"
join_run "$D20" "${W}/sp-its" "${OWNSKIP[@]}"
check "TAS-SPLIT-BOTHSKIP: both halves on the identical-tree skip beside the join's own skip is a success that names the join's run and both halves', with the skip's one AGGREGATE line, no totals and no notice of its own" \
  "${RUNNER_RC} $(grab -c "^hook harness join: identical-tree skip taken: the join relied on ${URL2}; correctness relied on ${URL}; timing relied on ${URL}$") $(grab -c '^AGGREGATE') $(grab -c "^AGGREGATE: SKIPPED  relied-on=${URL2}$") $(grab -c '^::notice title=hook harness join::')" "0 1 1 1 0"
join_run "$D20" "${W}/sp-its"
check "TAS-SPLIT-BOTHSKIP-CTL: the same halves without the join's own skip fail it, naming the state and the remedy, with no totals (control)" \
  "${RUNNER_RC} $(grab -c "^ERROR: hook harness join: both halves took the identical-tree skip, and the join's own identical-tree check did not: ${REMEDY}$") $(grab -c '^AGGREGATE')" "1 1 0"
/bin/rm -rf "${W}/sp-mix" && /bin/cp -R "${W}/sp-run" "${W}/sp-mix" && /bin/rm -rf "${W}/sp-mix/correctness" \
  && /bin/cp -R "${W}/sp-its/correctness" "${W}/sp-mix/correctness"
join_run "$D20" "${W}/sp-mix" "${OWNSKIP[@]}"
check "TAS-SPLIT-MIXSKIP: one half on the identical-tree skip beside the join's own skip is a success that names the join's run, the skipped half's and the half that ran, with the skip's one AGGREGATE line" \
  "${RUNNER_RC} $(grab -c "^hook harness join: identical-tree skip taken: the join relied on ${URL2}; correctness relied on ${URL}; timing ran and succeeded$") $(grab -c '^AGGREGATE') $(grab -c "^AGGREGATE: SKIPPED  relied-on=${URL2}$")" "0 1 1 1"
join_run "$D20" "${W}/sp-mix"
check "TAS-SPLIT-MIXSKIP-CTL: the same halves without the join's own skip fail it, naming the state and the remedy (control)" \
  "${RUNNER_RC} $(grab -c "^ERROR: hook harness join: mixed identical-tree state: correctness=identical-tree-skip timing=ran, and the join's own identical-tree check did not: ${REMEDY}$") $(grab -c '^AGGREGATE')" "1 1 0"
join_run "$D20" "${W}/sp-run"
A_RAN="$(grab '^AGGREGATE: ')"
join_run "$D20" "${W}/sp-run" "${OWNSKIP[@]}"
check "TAS-SPLIT-OWNSKIP-RAN: two halves that ran are read whole beside the join's own skip: the same totals print as the one AGGREGATE line, the skip is named as not taken, and one notice says so" \
  "${RUNNER_RC} $(grab -c '^hook harness join: both halves ran, so the join reads them whole; its own identical-tree skip is not taken$') $(grab -c '^hook harness join: identical-tree skip taken') $([ -n "$A_RAN" ] && [ "$(grab '^AGGREGATE: ')" = "$A_RAN" ] && echo same || echo differs) $(grab -c '^::notice title=hook harness join::both halves ran, so the join read them whole, although its own identical-tree check allowed a skip$') $(grab -c '^::notice title=hook harness join::')" \
  "0 1 0 same 1 1"
join_run "$D20" "${W}/sp-its" "${OWNSKIP[@]}" PMO_HOOK_JOIN_TIMING_RESULT=failure
check "TAS-SPLIT-OWNSKIP-UPSTREAM: an upstream job that did not succeed fails the join beside its own skip, before any skip is taken" \
  "${RUNNER_RC} $(grab -c '^ERROR: hook harness join: upstream timing job result=failure$') $(grab -c '^hook harness join: identical-tree skip taken')" "1 1 0"
# The join fails closed over real artifacts: one missing, an upstream job that failed, a run that did
# not finish, and a suite that deferred arms and has no phase-2 result.
/bin/rm -rf "${W}/sp-x" && /bin/cp -R "${W}/sp-run" "${W}/sp-x" && /bin/rm -rf "${W}/sp-x/timing"
join_run "$D20" "${W}/sp-x"
check "TAS-SPLIT-FC-MISSING: a missing artifact fails the join, named, with no totals" \
  "${RUNNER_RC} $(grab -c '^ERROR: hook harness join: missing artifact timing$') $(grab -c '^AGGREGATE')" "1 1 0"
join_run "$D20" "${W}/sp-run" PMO_HOOK_JOIN_TIMING_RESULT=failure
check "TAS-SPLIT-FC-UPSTREAM: an upstream job that did not succeed fails the join, named, with no totals" \
  "${RUNNER_RC} $(grab -c '^ERROR: hook harness join: upstream timing job result=failure$') $(grab -c '^AGGREGATE')" "1 1 0"
/bin/rm -rf "${W}/sp-x" && /bin/cp -R "${W}/sp-run" "${W}/sp-x"
LC_ALL=C /usr/bin/sed 's/^state=final$/state=provisional/' "${W}/sp-run/correctness/manifest.txt" > "${W}/sp-x/correctness/manifest.txt"
join_run "$D20" "${W}/sp-x"
check "TAS-SPLIT-FC-UNFINISHED: a half whose run did not finish fails the join, named" \
  "${RUNNER_RC} $(grab -c '^ERROR: hook harness join: correctness run did not finish (state=provisional)$')" "1 1"
/bin/rm -rf "${W}/sp-x" && /bin/cp -R "${W}/sp-run" "${W}/sp-x" && /bin/rm -f "${W}/sp-x/timing/tail/phase.test.sh.rc"
join_run "$D20" "${W}/sp-x"
check "TAS-SPLIT-FC-NORESULT: a suite that deferred arms in phase 1 and has no phase-2 result fails the join, though its tally rows arrived" \
  "${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): phase.test.sh deferred 3 arm(s) in phase 1 but phase 2 evaluated or skipped 3 (no phase-2 result)$') $(grab -c '^  - phase.test.sh (phase seam)$')" "1 1 1"
join_run "$D20" "${W}/sp-x" "${OWNSKIP[@]}"
check "TAS-SPLIT-FC-NORESULT-OWNSKIP: the join's own identical-tree skip does not excuse two halves that ran: the same broken seam still fails it" \
  "${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): phase.test.sh deferred 3 arm(s) in phase 1 but phase 2 evaluated or skipped 3 (no phase-2 result)$') $(grab -c '^hook harness join: identical-tree skip taken')" "1 1 0"
# The join's own self-test, and its control: a runner whose head-SHA check is disabled fails it.
runner_arg "$D20" --self-test
check "TAS-SPLIT-SELFTEST: the join's self-test finds every fail-closed case red and every green case green" \
  "${RUNNER_RC} $(grab '^JOIN-SELFTEST: ' | /usr/bin/awk '$2 == $4 && $2 > 0 && $5 == "case(s)" { print "all" }') $(grab -c 'NOT as required')" "0 all 0"
D20C="${W}/run20c"
mkrun "$D20C" 1 "# no rows"
LC_ALL=C /usr/bin/sed 's/|| join_fail "head SHA mismatch: /|| true "head SHA mismatch: /' "${HERE}/test-runner.sh" > "${D20C}/test-runner.sh"
runner_arg "$D20C" --self-test
check "TAS-SPLIT-SELFTEST-CTL: with the head-SHA check disabled the self-test names that case and fails (control)" \
  "${RUNNER_RC} $(/usr/bin/grep -c 'join_fail "head SHA mismatch: ' "${D20C}/test-runner.sh") $(grab -c '^JOIN-SELFTEST sha-mismatch: NOT as required')" "1 0 1"
# The join's tree-rule controls. own: its own verdict read as a skip whatever the step said, so a
# half's skip passes with no skip of its own, and the cases under GitHub Actions carry the both-ran
# notice, which none of them expects. order: its own skip taken before the both-ran test, so
# two halves that ran are not read. upstream: the upstream check disabled, so a failed half passes
# beside the join's own skip. empty: the empty-suite check disabled, in the join of two halves that
# ran and beside its own skip. notice: the both-ran notice disabled. skipline: the skip's AGGREGATE
# line disabled. doubleagg: a second AGGREGATE line on the both-ran path. head and artifact: its own
# skip taken ahead of the head-SHA check, and ahead of the artifact checks, so a skip stands on a
# mismatched head or a missing artifact. ranhalf: a half that ran beside its own skip not held to
# its own checks. relied: the checks for a run relied on disabled. printfirst: an AGGREGATE line
# printed ahead of the skip's checks, which every case that reaches them sees. Each fails exactly
# its cases.
EARLY='case "$own:$(mget correctness tree):$(mget timing tree)" in identical-tree-skip:ran:ran) ;; identical-tree-skip:*) join_take_skip; return $? ;; esac; '
for m in own:own-run-both-skipped,own-run-mixed,notice-red,notice-run,notice-skip order:own-skip-both-ran,own-skip-seam \
         upstream:own-skip-upstream,upstream-failure empty:empty-suites,own-skip-mixed-empty-suites notice:own-skip-both-ran \
         skipline:own-skip-both-skipped,own-skip-mixed doubleagg:own-skip-both-ran \
         head:own-skip-sha-mismatch artifact:own-skip-missing-artifact,own-skip-sha-mismatch,own-skip-upstream \
         ranhalf:own-skip-mixed-empty-suites,own-skip-mixed-no-suites,own-skip-mixed-unfinished \
         relied:own-skip-half-relied-empty,own-skip-half-relied-none,own-skip-join-relied-empty \
         printfirst:own-skip-both-skipped,own-skip-half-relied-empty,own-skip-half-relied-none,own-skip-join-relied-empty,own-skip-mixed,own-skip-mixed-empty-suites,own-skip-mixed-no-suites,own-skip-mixed-unfinished; do
  D20M="${W}/run20t-${m%%:*}"
  mkrun "$D20M" 1 "# no rows"
  case "${m%%:*}" in
    own) LC_ALL=C /usr/bin/sed 's/\*) own=ran ;; esac/*) own=identical-tree-skip ;; esac/' "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    order) LC_ALL=C /usr/bin/sed 's/^  if \[ "\$tree_c" = ran \] && \[ "\$tree_t" = ran \]; then$/  if [ "$own" != identical-tree-skip ] \&\& [ "$tree_c" = ran ] \&\& [ "$tree_t" = ran ]; then/' \
             "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    upstream) LC_ALL=C /usr/bin/sed 's/\[ "\$res" = success \] || join_fail "upstream /[ "$res" = success ] || true "upstream /' "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    empty) LC_ALL=C /usr/bin/sed 's/|| join_fail "empty suite list /|| true "empty suite list /' "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    notice) LC_ALL=C /usr/bin/sed "s/|| \/usr\/bin\/printf '::notice title=hook harness join::both halves ran/|| true '::notice title=hook harness join::both halves ran/" \
              "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    skipline) LC_ALL=C /usr/bin/sed "s/\/usr\/bin\/printf 'AGGREGATE: SKIPPED  relied-on=/true 'AGGREGATE: SKIPPED  relied-on=/" \
                "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    doubleagg) LC_ALL=C /usr/bin/sed "s/identical-tree skip is not taken\\\\n'\$/identical-tree skip is not taken\\\\nAGGREGATE: SKIPPED  relied-on=x\\\\n'/" \
                 "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    head) LC_ALL=C /usr/bin/sed 's/^  \[ "\$(mget correctness head)" = /  '"$EARLY"'[ "$(mget correctness head)" = /' \
            "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    artifact) LC_ALL=C /usr/bin/sed 's/^    if \[ -z "\$JOIN_IN" \] || /    '"$EARLY"'if [ -z "$JOIN_IN" ] || /' \
                "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    ranhalf) LC_ALL=C /usr/bin/sed 's/^      join_half_checks "\$h"$/      :/' "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    relied) LC_ALL=C /usr/bin/sed 's/join_fail "identical-tree skip with no run relied on (/true "identical-tree skip with no run relied on (/' \
              "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    printfirst) LC_ALL=C /usr/bin/sed 's/^  case "\${PMO_HOOK_JOIN_TREE_RELIED_ON:-none}" in none)/  echo "AGGREGATE: SKIPPED  relied-on=x"; &/' \
                  "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
  esac
  runner_arg "$D20M" --self-test
  nots="$(grab 'NOT as required' | /usr/bin/sed 's/^JOIN-SELFTEST \([^:]*\): .*/\1/' | LC_ALL=C /usr/bin/sort | /usr/bin/tr '\n' ',')"
  want="$(/usr/bin/printf '%s\n' "${m#*:}" | /usr/bin/tr ',' '\n' | LC_ALL=C /usr/bin/sort | /usr/bin/tr '\n' ',')"
  check "TAS-SPLIT-TREE-CTL-${m%%:*}: with the join's tree rule mutated (${m%%:*}) its self-test fails ${m#*:} and no other case (control)" \
    "${RUNNER_RC} $([ "$(/bin/cat "${D20M}/test-runner.sh")" = "$(/bin/cat "${HERE}/test-runner.sh")" ] && echo unmutated || echo mutated) ${nots}" \
    "1 mutated ${want}"
done
# The join's notice controls. drop: the notice's printf made a no-op, so the sanctioned-skip case
# finds none. any: its verdict and reason tests made true, so a run verdict carries one, in
# notice-run and in own-skip-both-ran, which wants exactly its own notice. red: the notice also
# called on the red branch, so a red join carries one. Each fails exactly its cases.
for m in drop:notice-skip any:notice-run,own-skip-both-ran red:notice-red; do
  D20M="${W}/run20n-${m%%:*}"
  mkrun "$D20M" 1 "# no rows"
  case "${m%%:*}" in
    drop) LC_ALL=C /usr/bin/sed '/^join_skip_notice() {$/,/^}$/s|/usr/bin/printf|:|' "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    any) LC_ALL=C /usr/bin/sed '/^join_skip_notice() {$/,/^}$/{s/\[ "\$TAS_VERDICT" = skip \]/true/;s/\[ "\$TAS_REASON" = no-hook-input-changed \]/true/;}' \
           "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
    red) LC_ALL=C /usr/bin/sed 's/^  \[ "\$SPLIT" = join \] || timing_arm_annotate "\$TAS_END"$/  join_skip_notice; &/' \
           "${HERE}/test-runner.sh" > "${D20M}/test-runner.sh" ;;
  esac
  runner_arg "$D20M" --self-test
  nots="$(grab 'NOT as required' | /usr/bin/sed 's/^JOIN-SELFTEST \([^:]*\): .*/\1/' | LC_ALL=C /usr/bin/sort | /usr/bin/tr '\n' ',')"
  want="$(/usr/bin/printf '%s\n' "${m#*:}" | /usr/bin/tr ',' '\n' | LC_ALL=C /usr/bin/sort | /usr/bin/tr '\n' ',')"
  check "TAS-SPLIT-NOTICE-CTL-${m%%:*}: with the join's notice mutated (${m%%:*}) its self-test fails ${m#*:} and no other case (control)" \
    "${RUNNER_RC} $([ "$(/bin/cat "${D20M}/test-runner.sh")" = "$(/bin/cat "${HERE}/test-runner.sh")" ] && echo unmutated || echo mutated) ${nots}" \
    "1 mutated ${want}"
done
# Over real halves too: with the notice removed, the same sanctioned-skip join passes and carries none.
D20N="${W}/run20n"
mkrun "$D20N" 1 "${PHASEROWS[@]}"
/bin/cp "${W}/phase.test.sh" "${W}/plain.test.sh" "${W}/po.test.sh" "${W}/meas.test.sh" "${W}/whole.test.sh" "$D20N/"
mkbuilder "$D20N"
LC_ALL=C /usr/bin/sed '/^join_skip_notice() {$/,/^}$/s|/usr/bin/printf|:|' "${HERE}/test-runner.sh" > "${D20N}/test-runner.sh"
split_run "$D20N" nskip "${SKIPENV[@]}"
check "TAS-SPLIT-NOTICE-CTL: with the notice removed the same sanctioned-skip join over real halves passes and carries no notice of its own (control)" \
  "${RUNNER_RC} $(grab -c '^::notice title=hook harness join::') $(grab -c '^timing-arm selection: verdict=skip reason=no-hook-input-changed skipped=')" "0 0 1"
# The modes are refused before any suite runs when they cannot be met.
runner "$D20" PMO_HOOK_SPLIT=timeing
r1="${RUNNER_RC} $(grab -c '^ERROR: hook harness runner: PMO_HOOK_SPLIT is "timeing", not correctness, timing or join$') $(grab -c '^----- running: ')"
runner_arg "$D20" --bogus
r2="${RUNNER_RC} $(grab -c '^ERROR: hook harness runner: unknown argument(s) "--bogus"')"
runner "$D20" PMO_HOOK_SPLIT=timing
check "TAS-SPLIT-MODE: an unknown mode, an unknown argument and a half with no artifact directory are refused before any suite runs" \
  "${r1}|${r2}|${RUNNER_RC} $(grab -c '^ERROR: hook harness runner: PMO_HOOK_SPLIT=timing needs PMO_HOOK_SPLIT_OUT') $(grab -c '^----- running: ')" \
  "2 1 0|2 1|2 1 0"
# D23 has no layout builder, so it cannot set lanes up.
D23="${W}/run23"
mkrun "$D23" 1 "${PHASEROWS[@]}"
/bin/cp "${W}/phase.test.sh" "${W}/plain.test.sh" "$D23/"
runner "$D23" "${RUNENV[@]}" PMO_HOOK_LANES=3 PMO_HOOK_SPLIT=correctness "PMO_HOOK_SPLIT_OUT=${W}/sp-nb/correctness"
check "TAS-SPLIT-NOLANES: a correctness half that cannot set lanes up fails closed, and runs no suite serially" \
  "${RUNNER_RC} $(grab -cF "ERROR: hook harness runner: PMO_HOOK_SPLIT=correctness runs phase 1 in lanes, and cannot: no layout builder at ${D23}-root/core/hooks/tests/setup-ci-layout.sh") $(grab -c 'serial: ') $(grab -c '^----- running: ')" \
  "1 1 0 0"
runner "$D20" "${RUNENV[@]}" "FAKE_WHOLE=${W}/wh-split" PMO_HOOK_LANES=1 PMO_HOOK_SPLIT=correctness "PMO_HOOK_SPLIT_OUT=${W}/sp-1l/correctness"
check "TAS-SPLIT-ONELANE: PMO_HOOK_LANES=1 takes the lanes path in a correctness half, phase 1 only" \
  "${RUNNER_RC} $(grab -c '^hook harness lanes: 1 (cores=[0-9]*, PMO_HOOK_LANES)$') $(grab -c '^phase 1: phase.test.sh lane=1 [0-9]*s exit=0 deferred=3$') $(grab -c '^phase 2: ')" "0 1 1 0"
# The split's settings stay the runner's: a suite it runs in a half sees none of them.
/bin/cat > "${W}/env.test.sh" <<'ENVSUITE'
#!/bin/bash
echo "SPLITENV: ${PMO_HOOK_SPLIT:-unset} ${PMO_HOOK_SPLIT_OUT:-unset} ${PMO_HOOK_JOB:-unset} ${PMO_HOOK_JOIN_TIMING_RESULT:-unset}"
echo "PASS: E-1"
printf 'Total: 1  PASS: 1  FAIL: 0\n'
ENVSUITE
D22="${W}/run22"
mkrun "$D22" 1 "# no rows"
/bin/cp "${W}/env.test.sh" "${W}/plain.test.sh" "$D22/"
mkbuilder "$D22"
runner "$D22" "${RUNENV[@]}" PMO_HOOK_LANES=2 PMO_HOOK_SPLIT=correctness "PMO_HOOK_SPLIT_OUT=${W}/sp-env/correctness" \
  "PMO_HOOK_JOB=Hook test harness (macOS)" PMO_HOOK_JOIN_TIMING_RESULT=success
check "TAS-SPLIT-NOENV: a suite run in a correctness half sees no split setting" \
  "${RUNNER_RC} $(/bin/cat "${W}/sp-env/correctness"/L*/env.test.sh.out 2>/dev/null | /usr/bin/grep '^SPLITENV: ')" "0 SPLITENV: unset unset unset unset"
check "TAS-SPLIT-NOENV-CTL: the same suite run with those settings in its environment reports them (control)" \
  "$(clean PMO_HOOK_SPLIT=correctness "PMO_HOOK_SPLIT_OUT=${W}/sp-env/x" PMO_HOOK_JOB=j PMO_HOOK_JOIN_TIMING_RESULT=success /bin/bash "${W}/env.test.sh" | /usr/bin/grep '^SPLITENV: ')" \
  "SPLITENV: correctness ${W}/sp-env/x j success"
# The launch set and phase 1 disagree when a suite's guard call never runs (dead.test.sh), or when a
# suite calls a guard the files do not show (hidden.test.sh, through a variable).
/bin/cat > "${W}/dead.test.sh" <<'DEAD'
#!/bin/bash
. "$(cd "$(dirname "$0")" && pwd -P)/timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }
type tas_correctness_off >/dev/null 2>&1 || tas_correctness_off() { return 1; }
P=0
if ! tas_correctness_off; then echo "PASS: D-1"; P=1; fi
if [ "${FAKE_DEAD_LIVE:-0}" = 1 ]; then
  if ! timing_arm_skip D-T; then echo "PASS: D-T"; P=$((P + 1)); fi
fi
printf 'Total: %d  PASS: %d  FAIL: 0\n' "$P" "$P"
DEAD
/bin/cat > "${W}/hidden.test.sh" <<'HIDDEN'
#!/bin/bash
. "$(cd "$(dirname "$0")" && pwd -P)/timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }
type tas_correctness_off >/dev/null 2>&1 || tas_correctness_off() { return 1; }
g=timing_arm_skip
P=0
if ! tas_correctness_off; then echo "PASS: H-1"; P=1; fi
if ! "$g" H-T; then echo "PASS: H-T"; P=$((P + 1)); fi
printf 'Total: %d  PASS: %d  FAIL: 0\n' "$P" "$P"
HIDDEN
D21="${W}/run21"
mkrun "$D21" 1 "# no rows"
/bin/cp "${W}/dead.test.sh" "${W}/hidden.test.sh" "${W}/phase.test.sh" "${W}/plain.test.sh" "$D21/"
mkbuilder "$D21"
runner "$D21" "${RUNENV[@]}" PMO_HOOK_LANES=3
check "TAS-LAUNCH-MISMATCH: a one-process lanes run names each suite where the launch set read from the files and the set phase 1 deferred part, and fails (control)" \
  "${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): the launch set read from the files is not the set phase 1 deferred: dead.test.sh read from its file but deferred nothing; hidden.test.sh deferred in phase 1 but not read from its file$') $(grab -c '^  - timing-arm-selection (launch set)$')" \
  "1 1 1"
split_run "$D21" mis "${RUNENV[@]}"
check "TAS-LAUNCH-MISMATCH-SPLIT: split, the correctness half fails on the same mismatch, and a join that reads past it finds the hidden suite's arm with no phase-2 result" \
  "${C_RC} $(cnt "$C_OUT" '^ERROR: timing-arm-selection (runner): the launch set read from the files is not the set phase 1 deferred: ') ${RUNNER_RC} $(grab -c '^ERROR: timing-arm-selection (runner): hidden.test.sh deferred 1 arm(s) in phase 1 but phase 2 evaluated or skipped 0 (no phase-2 result): < H-T$')" \
  "1 1 1 1"
D21G="${W}/run21g"
mkrun "$D21G" 1 "# no rows"
/bin/cp "${W}/dead.test.sh" "${W}/phase.test.sh" "${W}/plain.test.sh" "$D21G/"
mkbuilder "$D21G"
runner "$D21G" "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_DEAD_LIVE=1
check "TAS-LAUNCH-MATCH: with every guard call it reads also run, the same check finds nothing" \
  "${RUNNER_RC} $(grab -c '^ERROR')" "0 0"

# The fallbacks: a run that cannot set lanes up is the serial run, and says why.
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=3 FAKE_BUILD_FAILS=1
check "TAS-LANES-BUILDFAIL: a lane layout that cannot be built runs serially, and says why" \
  "${RUNNER_RC} $(grab -c '^hook harness lanes: 1 (cores=[0-9]*, serial: lane 1: the layout build failed: fake build failure)$') $(grab -c '^ASSERTIONS: phase.test.sh serial=6 = 6 ')" "0 1 1"
D5="${W}/run5"
mkrun "$D5" 1 "${PHASEROWS[@]}"
/bin/cp "${W}/phase.test.sh" "${W}/plain.test.sh" "${W}/plain2.test.sh" "$D5/"
runner "$D5" "${RUNENV[@]}" PMO_HOOK_LANES=3
check "TAS-LANES-NOBUILDER: no layout builder runs serially, and says why" \
  "$(grab -cF "hook harness lanes: 1 (cores=") $(grab -cF "serial: no layout builder at ${D5}-root/core/hooks/tests/setup-ci-layout.sh)") $(grab -c '^ASSERTIONS: phase.test.sh serial=6 ')" "1 1 1"
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=x3
check "TAS-LANES-BADCOUNT: a lane count that is not a number runs serially, and says why" \
  "$(grab -c '^hook harness lanes: 1 (cores=[0-9]*, serial: PMO_HOOK_LANES=x3 is not a lane count)$')" "1"
runner "$D4" "${RUNENV[@]}"
lanes_n="$(grab '^hook harness lanes: ' | /usr/bin/awk '{ print $4 }')"
check "TAS-LANES-DEFAULT: unset, the lane count is the core count, capped at 3" \
  "$(grab -c ', core count, capped at 3)$') $([ "${lanes_n:-0}" -ge 1 ] && [ "${lanes_n:-0}" -le 3 ] && echo in-range)" "1 in-range"
runner "$D4" "${RUNENV[@]}" PMO_HOOK_LANES=1 "PMO_HOOK_SUITES=plain.test.sh"
check "TAS-LANES-SUITES-CI: on CI a suite filter is ignored, so it cannot narrow a check" "$(markers)" "phase.test.sh plain.test.sh plain2.test.sh "
runner "$D4" PMO_HOOK_LANES=1 "PMO_HOOK_SUITES=plain.test.sh"
check "TAS-LANES-SUITES-LOCAL: off CI it runs the named suites, and says the run is not a result" \
  "$(markers)|$(grab -c '^hook harness suites: 1 of 3, named by PMO_HOOK_SUITES (a local run, not a result)$')" "plain.test.sh |1"

# ── Enrolment in the five suites that carry timing arms ──
DEFECTS_LIVE="$(dpath "$HERE")"
if [ "$DEFECTS_LIVE" = none ]; then
  fail "TAS-ENROL: the live defect list cannot be found, so no enrolled label can be checked against it"
  DEFECTS_LIVE=""
fi
ENROLLED="block-egress.test.sh block-destructive.test.sh block-rm-prefer-trash.test.sh block-fs-boundary.test.sh command-position-fp-control.test.sh"
SOURCE_LINE='timing-arm-selection.sh" 2>/dev/null || timing_arm_skip() { return 1; }'
PHASE_LINE='type tas_correctness_off >/dev/null 2>&1 || { tas_correctness_off() { return 1; }; tas_timing_deferred() { return 1; }; tas_family_begin() { :; }; tas_family_end() { :; }; }'
PONLY_LINE='type tas_phase_only >/dev/null 2>&1 || tas_phase_only() { return 1; }'
# The phase-only guards each suite carries: a guard lost or added changes the count here.
PONLY_CALLS="block-egress.test.sh=2 block-destructive.test.sh=6"
# REPORT_AWK — every family a report names (tas_timing_deferred <family>...) is one the suite
# begins with tas_family_begin, and every report names one: a misspelled or missing name would
# leave the report out of both phases, or print it in both, and only on the heavy suites.
REPORT_AWK='
  /^[[:space:]]*#/ { next }
  /^[[:space:]]*tas_family_begin / { fam[$2] = 1 }
  index($0, "tas_timing_deferred") && !index($0, "tas_timing_deferred()") {
    l = $0; a = NR
    while (l ~ /\\$/ && (getline nx) > 0) { sub(/\\$/, "", l); l = l " " nx }
    rep[++n] = l; at[n] = a
  }
  END {
    for (i = 1; i <= n; i++) {
      l = rep[i]; sub(/^.*tas_timing_deferred/, "", l); sub(/[|][|].*$/, "", l)
      k = split(l, w, " ")
      if (k == 0) { bad++; print "unnamed " at[i] }
      for (j = 1; j <= k; j++) if (!(w[j] in fam)) { bad++; print "unknown " at[i] " " w[j] }
    }
    printf "reports=%d bad=%d\n", n, bad
  }'
# Every call is the whole condition of an `if` that skips the arm, never inside $(...) or a
# pipeline. It stands at the top of the arm: the nearest line above it indented less is the loop
# opener a `continue` leaves a cell of, or the function opener a `return 0` leaves. Every literal
# label part names no defect row of this suite, either way round. The scan reads the guard `fn`
# names, timing_arm_skip by default; for the phase-only guard, tas_phase_only, it reads the same
# shape and placement and no defect row, since a phase-only arm may carry a defect row's label.
ENROL_AWK='
  BEGIN {
    if (fn == "") fn = "timing_arm_skip"
    shape = "^[[:space:]]*if " fn " \"[^\"]+\"; then (continue|return 0); fi$"
    while (list != "" && (getline row < list) > 0) {
      if (row ~ /^[[:space:]]*(#|$)/) continue
      split(row, c, "|"); gsub(/^[ \t]+|[ \t]+$/, "", c[1]); gsub(/^[ \t]+|[ \t]+$/, "", c[2]); gsub(/^[ \t]+|[ \t]+$/, "", c[3])
      if (c[1] == suite && c[3] == "defect" && c[2] != "") dfx[++nd] = c[2]
    }
  }
  /^[[:space:]]*#/ { next }
  index($0, fn) && !index($0, fn "() { return 1; }") {
    calls++
    if ($0 !~ shape) { bad++; print "shape " NR; next }
    ind = match($0, /[^ ]/) - 1; enc = ""
    for (j = nl; j >= 1; j--) if (match(ln[j], /[^ ]/) - 1 < ind) { enc = ln[j]; break }
    if ($0 ~ /continue; fi$/ && enc !~ /^[[:space:]]*(for|while|until)[[:space:]]/) { bad++; print "enclosure " NR " not-a-loop-cell" }
    if ($0 ~ /return 0; fi$/ && enc !~ /^[[:space:]]*[A-Za-z_][A-Za-z0-9_]*\(\)[[:space:]]*\{[[:space:]]*$/) { bad++; print "enclosure " NR " not-a-function-top" }
    l = $0; sub(/^[^"]*"/, "", l); sub(/".*$/, "", l)
    lit = l; sub(/\$.*$/, "", lit)
    if (lit == "") argl++
    else if (fn == "timing_arm_skip") for (i = 1; i <= nd; i++) {
      a = dfx[i]
      if ((lit == l && (index(l ":", a) == 1 || index(a, l) == 1)) || (lit != l && (index(a, lit) == 1 || index(lit, a) == 1))) { bad++; print "defect " NR " " l }
    }
  }
  /[^[:space:]]/ { ln[++nl] = $0 }
  END { printf "calls=%d bad=%d argl=%d\n", calls, bad, argl }'
enrol_scan() { /usr/bin/awk -v suite="$1" -v list="${3:-}" -v fn="${4:-}" "$ENROL_AWK" "$2"; }
for s in $ENROLLED; do
  f="${HERE}/${s}"
  if [ ! -r "$f" ]; then fail "TAS-ENROL ${s}: not readable beside this suite"; continue; fi
  check "TAS-ENROL-SOURCE ${s}: sources the selection once, with the run-every-arm fallback" \
    "$(/usr/bin/grep -cF "$SOURCE_LINE" "$f")" "1"
  check "TAS-ENROL-PHASE ${s}: carries the phase seam's fallback once, so it runs everything when the selection cannot load" \
    "$(/usr/bin/grep -cxF "$PHASE_LINE" "$f")" "1"
  fam="$(/usr/bin/awk '/^[[:space:]]*#/ { next } /^[[:space:]]*tas_family_begin / { b++ } /^[[:space:]]*tas_family_end[[:space:]]*$/ { e++ } END { printf "%d %d", b, e }' "$f")"
  if [ "${fam% *}" = "${fam#* }" ] && [ "${fam% *}" -gt 0 ]; then
    pass "TAS-ENROL-FAMILY ${s}: ${fam% *} timing families, each begun and ended"
  else
    fail "TAS-ENROL-FAMILY ${s}: family brackets begun/ended ${fam/ //}, want equal and at least one"
  fi
  res="$(enrol_scan "$s" "$f" "$DEFECTS_LIVE")"
  summary="$(/usr/bin/printf '%s\n' "$res" | /usr/bin/tail -n 1)"
  calls="${summary#calls=}"; calls="${calls%% *}"
  case "$summary" in
    *" bad=0 "*) if [ "${calls:-0}" -gt 0 ]; then pass "TAS-ENROL ${s}: ${summary}"; else fail "TAS-ENROL ${s}: no enrolled arm (${summary})"; fi ;;
    *) fail "TAS-ENROL ${s}: $(/usr/bin/printf '%s' "$res" | /usr/bin/tr '\n' ';')" ;;
  esac
  want=0
  case " ${PONLY_CALLS} " in *" ${s}="*) want="${PONLY_CALLS#*"${s}="}"; want="${want%% *}" ;; esac
  res="$(enrol_scan "$s" "$f" "" tas_phase_only)"
  check "TAS-ENROL-PONLY ${s}: its phase-only guards, each shaped and placed as an enrolled guard is" \
    "$(/usr/bin/printf '%s' "$res" | /usr/bin/tr '\n' ';')" "calls=${want} bad=0 argl=0"
  if [ "$want" -gt 0 ]; then
    check "TAS-ENROL-PONLY-FALLBACK ${s}: carries the phase-only guard's fallback once, so it runs every phase-only arm when the selection cannot load" \
      "$(/usr/bin/grep -cxF "$PONLY_LINE" "$f")" "1"
  fi
  res="$(/usr/bin/awk "$REPORT_AWK" "$f")"
  case "$res" in
    *" bad=0") pass "TAS-ENROL-REPORT ${s}: each report names begun families (${res##*$'\n'})" ;;
    *) fail "TAS-ENROL-REPORT ${s}: $(/usr/bin/printf '%s' "$res" | /usr/bin/tr '\n' ';')" ;;
  esac
done
# The runner's own launch-set scanner, taken from the runner beside this suite, over the real tree:
# the suites it reads a guard call in are exactly the five enrolled above, so the timing job's
# launch set is theirs and the marked suites' (TAS-TAIL-REAL).
GUARD_SCAN_SRC="$(/usr/bin/sed -n "/^GUARD_SCAN='/,/^END { print found }'\$/p" "${HERE}/test-runner.sh")"
launch_scan() { # launch_scan <file>... — one name per line, of each file the scanner reads a guard call in
  ( GUARD_SCAN=""
    eval "$GUARD_SCAN_SRC"
    [ -n "$GUARD_SCAN" ] || { echo "no-scanner"; exit 0; }
    for f in "$@"; do [ "$(LC_ALL=C /usr/bin/awk "$GUARD_SCAN" "$f")" != 1 ] || /usr/bin/printf '%s\n' "${f##*/}"; done ) \
    | LC_ALL=C /usr/bin/sort | /usr/bin/tr '\n' ' '
}
check "TAS-LAUNCH-REAL: the runner's own launch-set scanner reads a guard call in exactly the five enrolled suites of the real tree, and in no other" \
  "$(launch_scan "${HERE}"/*.test.sh)" "$(for s in $ENROLLED; do /usr/bin/printf '%s\n' "$s"; done | LC_ALL=C /usr/bin/sort | /usr/bin/tr '\n' ' ')"
/bin/mkdir -p "${W}/lscan"
/usr/bin/printf 'f() {\n  if timing_arm_skip "X-1"; then :; fi\n}\n' > "${W}/lscan/ctl-a.sh"
/usr/bin/printf 'x="$(echo "<<%sEOF%s")"\ntiming_arm_skip X-2 || true\n' "'" "'" > "${W}/lscan/ctl-b.sh"
/usr/bin/printf 'cat <<EOF\ntiming_arm_skip X-3\nEOF\n# timing_arm_skip X-4\necho "timing_arm_skip X-5"\nbash -c %stiming_arm_skip X-6%s\ntiming_arm_skip() { return 1; }\n' "'" "'" > "${W}/lscan/ctl-c.sh"
/usr/bin/printf 'y="$(tas_phase_only P-1 && echo hi)"\n' > "${W}/lscan/ctl-d.sh"
/usr/bin/printf 'case "$m" in\n  a|b) timing_arm_skip X-7 || true ;;\nesac\n' > "${W}/lscan/ctl-e.sh"
/usr/bin/printf 'command timing_arm_skip X-8 || true\n' > "${W}/lscan/ctl-f.sh"
/usr/bin/printf 'A="x y" LC_ALL=C timing_arm_skip X-9 || true\n' > "${W}/lscan/ctl-g.sh"
/usr/bin/printf 'y="$(case $a in b) timing_arm_skip X-10 ;; esac)"\n' > "${W}/lscan/ctl-h.sh"
/usr/bin/printf '%s\n' 'command -v timing_arm_skip >/dev/null' 'x=timing_arm_skip y' 'echo command timing_arm_skip X-11' \
  'case $a in' '  (timing_arm_skip | x) : ;;' 'esac' 'case timing_arm_skip in' '  x) : ;;' 'esac' 'z=1' 'echo timing_arm_skip X-12' \
  > "${W}/lscan/ctl-n.sh"
check "TAS-LAUNCH-REAL-CTL: the scanner reads a call in a function, one after a quoted here-document opener, one in a substitution, one after a case pattern, one after a command prefix, one after assignment prefixes and one after a pattern inside a substitution, and none in a here-document, a comment, a string, a quoted program, a definition, a pattern, an option, an argument or an assignment's value (control)" \
  "$(launch_scan "${W}"/lscan/ctl-*.sh)" "ctl-a.sh ctl-b.sh ctl-d.sh ctl-e.sh ctl-f.sh ctl-g.sh ctl-h.sh "
/bin/cat > "${W}/report-bad.test.sh" <<'REPORTBAD'
tas_family_begin AB
tas_family_end
tas_timing_deferred AC || echo "MEASURED: misspelled"
tas_timing_deferred || echo "MEASURED: unnamed"
tas_timing_deferred AB || echo "MEASURED: named"
tas_timing_deferred AB \
  AD || echo "MEASURED: continued"
REPORTBAD
check "TAS-ENROL-REPORT-CTL: the report scan reads a misspelled family, a report that names none, and a name on a continuation line (control)" \
  "$(/usr/bin/awk "$REPORT_AWK" "${W}/report-bad.test.sh" | /usr/bin/tr '\n' ';')" "unknown 3 AC;unnamed 4;unknown 6 AD;reports=4 bad=3;"
# The scan's control: a constructed suite with one misplaced guard of each kind, and one guard
# naming a defect row, reads every one of them; its well-placed twin reads none.
/usr/bin/printf '%s\n' 'x.test.sh | TA-DEF: | defect | -' > "${W}/enrol-defects"
/bin/cat > "${W}/enrol-bad.test.sh" <<'ENROLBAD'
f() {
  if timing_arm_skip "TA-A"; then continue; fi
}
for c in a; do
  if timing_arm_skip "TA-B"; then return 0; fi
done
if timing_arm_skip "TA-C"; then return 0; fi
x=$(timing_arm_skip "TA-D")
for c in a; do
  if timing_arm_skip "TA-DEF"; then continue; fi
done
ENROLBAD
/bin/cat > "${W}/enrol-good.test.sh" <<'ENROLGOOD'
f() {
  if timing_arm_skip "TA-A"; then return 0; fi
}
for c in a; do
  n=1
  if timing_arm_skip "TA-B${n}"; then continue; fi
done
ENROLGOOD
check "TAS-ENROL-CTL: the scan reads each misplaced guard, the call inside a substitution and the defect-named label (control)" \
  "$(enrol_scan x.test.sh "${W}/enrol-bad.test.sh" "${W}/enrol-defects" | /usr/bin/awk '{ print $1 }' | /usr/bin/sort | /usr/bin/uniq -c | /usr/bin/awk '{ printf "%s=%s ", $2, $1 }')" \
  "calls=5=1 defect=1 enclosure=3 shape=1 "
check "TAS-ENROL-CTL-GOOD: and its well-placed twin reads none" \
  "$(enrol_scan x.test.sh "${W}/enrol-good.test.sh" "${W}/enrol-defects")" "calls=2 bad=0 argl=0"

# ── Isolation: this suite leaves the live tally and skip-line stream untouched ──
if [ "${TAS_SUITE_INNER:-}" != 1 ]; then
  : > "${W}/iso-tally"
  iso_out="$(/usr/bin/env TAS_SUITE_INNER=1 PMO_HOOK_TIMING_ARMS=skip "PMO_HOOK_TIMING_TALLY=${W}/iso-tally" \
    "PMO_HOOK_TIMING_DEFECTS=${W}/none" PMO_HOOK_TIMING_BASE=isolation PMO_HOOK_TIMING_RELIED=isolation \
    /bin/bash "${HERE}/${SUITE}" 2>&1)"
  iso_rc=$?
  check "TAS-ISOLATION: the suite under a live skip-mode tally writes no tally row" \
    "$(/usr/bin/awk 'END { print NR }' "${W}/iso-tally")" "0"
  iso_po=absent; if [ -e "${W}/iso-tally.phase-only" ]; then iso_po=present; fi
  check "TAS-ISOLATION-PHASE-ONLY: and no phase-only row beside it" "$iso_po" "absent"
  check "TAS-ISOLATION-STREAM: and prints no skip line into the live stream" \
    "$(/usr/bin/printf '%s\n' "$iso_out" | /usr/bin/grep -c '^timing-arm skip: ')" "0"
  # The first arm that failed inside, named in this arm's own FAIL line: the runner forwards a
  # suite's FAIL lines and drops the rest, so it is the only line that reaches a CI log.
  iso_first="$(/usr/bin/awk '/^FAIL: / && !f { f = substr($0, 7) } END { print f }' <<<"$iso_out")"
  check "TAS-ISOLATION-GREEN: and passes there" \
    "${iso_rc} $(/usr/bin/printf '%s\n' "$iso_out" | /usr/bin/grep -oE 'FAIL: [0-9]+$' | /usr/bin/tail -n 1)${iso_first:+ first inner failure: ${iso_first}}" "0 FAIL: 0"
  # The control: the same probe on a script that calls the guard with no isolation sees the leak.
  : > "${W}/ctl-tally"
  /usr/bin/printf '. "%s"\ntiming_arm_skip TA-LEAK || true\n' "$LIB" > "${W}/leak.test.sh"
  ctl_out="$(/usr/bin/env PMO_HOOK_TIMING_ARMS=skip "PMO_HOOK_TIMING_TALLY=${W}/ctl-tally" "PMO_HOOK_TIMING_DEFECTS=${DEFECTS}" \
    /bin/bash "${W}/leak.test.sh" 2>&1)"
  check "TAS-ISOLATION-CTL: the probe sees a guard that leaks (control)" \
    "$(/usr/bin/awk 'END { print NR }' "${W}/ctl-tally") $(/usr/bin/printf '%s\n' "$ctl_out" | /usr/bin/grep -c '^timing-arm skip: ')" "1 1"
fi
if [ "$LIVE_ROWS" -ge 0 ]; then
  check "TAS-LIVETALLY: the live tally holds the rows it held when this suite started" \
    "$(/usr/bin/awk 'END { print NR }' "$LIVE_TALLY")" "$LIVE_ROWS"
fi

/usr/bin/printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
