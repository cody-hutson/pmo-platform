#!/bin/bash
# shellcheck disable=SC2034  # the TAS_* outputs and the unread reason field are the sourcing caller's
# timing-arm-selection.sh — the hook harness's timing-arm selection: the `timing-arm` kind of the
# change-selection record (ADR-251).
#
# SOURCED, never executed. Three kinds of caller:
#   - the workflow's base-reader job reads the proven base (timing_arm_base_read, THE PROVEN
#     BASE) and hands it to the timing jobs as PMO_HOOK_BASE_PROOF;
#   - test-runner.sh decides once per run (timing_arm_decide), exports the decision, counts what
#     the suites did with it (timing_arm_counts), checks the counts agree (timing_arm_consistency)
#     and reports (timing_arm_end_line, timing_arm_annotate);
#   - each hook suite that carries timing arms sources this file and calls timing_arm_skip at the
#     top of every enrolled arm. A suite that cannot source it defines
#     `timing_arm_skip() { return 1; }`, so every arm runs.
#
# WHAT IS SELECTED. A timing arm is an arm whose verdict reads a measured cost of the run it
# grades: a wall-clock budget or watchdog stop, or a wall-clock or CPU-time ratio against a bound,
# including that measurement's sensitivity control. The skip unit is the whole arm. An arm is
# enrolled only when it has been read and its inputs are closed under the input set below; an
# unguarded arm runs in every mode. An arm a `defect` row of the Linux known-failure list names
# is never skipped: the guard refuses it at run time, whichever way the label and the row's arm
# prefix each other.
#
# WHEN ARMS ARE SKIPPED. Only on a pull request, only when the change list names no input of the
# materialized layout, and only when the proven base, main's latest all-arms run of the same job
# that tested the base's hook inputs (THE PROVEN BASE), passed. Every other case runs every arm
# and says why. The first rule that holds wins:
#   GITHUB_ACTIONS=true and GITHUB_EVENT_NAME is not pull_request  run  not-a-pull-request
#   PMO_HOOK_CHANGE_STEP set and not `success`                   run  change-list-step-failed
#   PMO_HOOK_CHANGED_FILES unset or empty                        run  no-change-list
#   the change-list file cannot be read                          run  change-list-unreadable
#   the layout's .layout-digest cannot be read                   run  input-set-unreadable
#   the defect list cannot be read                               run  defect-list-unreadable
#   the matcher itself failed                                    run  selector-error
#   a listed path is not a plain repository-relative path        run  unclassifiable-path
#   the change list names no path                                run  empty-change-list
#   the digest records no source                                 run  input-set-unreadable
#   a listed path is an input                                    run  hook-input-changed
#   PMO_HOOK_BASE_PROOF unset, empty or malformed                run  base-unreadable
#   PMO_HOOK_BASE_PROOF names a run that did not succeed         run  base-unproven
#   otherwise                                                    skip no-hook-input-changed
#
# THE PROVEN BASE. On a pull request the workflow's base-reader job reads, with
# timing_arm_base_read, main's newest completed push or scheduled run whose job of each name ran
# its harness step and which tested the pull request's base hook inputs. A run tested them when its
# head is the base commit, or when no path that differs between its head and the base is an input
# of the layout materialized from the base: those paths go through _tas_match over that layout's
# .layout-digest, the match made of the change list below, so the binding and the selection read
# one input set and cannot drift. A run that did not is passed over and older runs are read; none
# found is "none" (base-unproven). The macOS base reads success only beside a successful Hook
# harness phase join of the same run.
#
# THE INPUT SET is derived at run time, never listed by hand: every source path the layout's own
# .layout-digest records (its third column, '-' excluded); every path under core/hooks/, which
# holds the hooks, this file, the runner, the checker and the known-failure list; the parent
# directory of every other source, except the two module roots core/deploy/ and core/rules/,
# whose sources match by exact path only; and the workflow .github/workflows/install-tests.yml.
# A prefix is what catches a deleted or renamed input: the change list is taken with
# --no-renames, so it names the old path, which the new layout's digest no longer records.
#
# VARIABLES.
#   PMO_HOOK_CHANGED_FILES  path of a newline list of changed paths; unset or empty runs every arm
#   PMO_HOOK_CHANGE_BASE    the commit the list was taken against (reported, 12 characters)
#   PMO_HOOK_CHANGE_STEP    the outcome of the CI step that wrote the list
#   PMO_HOOK_BASE_PROOF     "<conclusion> <attempt-specific job URL>" of the proven base (THE PROVEN
#                           BASE), or "none"; written by the workflow's base-reader job
#   Exported by the runner for the suites: PMO_HOOK_TIMING_ARMS (run|skip), PMO_HOOK_TIMING_TALLY
#   (the tally file), PMO_HOOK_TIMING_DEFECTS (the defect list), PMO_HOOK_TIMING_BASE (base, 12
#   characters) and PMO_HOOK_TIMING_RELIED (the relied-on job URL, on skip).
#   TAS_AWK names the awk the matcher runs; it exists so the selection's own suite can make the
#   matcher fail. Nothing else sets it.
#   PMO_HOOK_PHASE          the phase seam, set by the runner per suite run (see THE PHASE SEAM)
#
# THE PHASE SEAM. The runner may split a run in two. Phase 1 runs the suites in parallel lanes
# with every timing arm deferred; phase 2, after every lane has finished, runs the suites that
# deferred an arm one at a time, alone, with only their timing arms live. The two phases may run
# in one process or in two jobs (the runner's PMO_HOOK_SPLIT). PMO_HOOK_PHASE says which phase a
# suite is in:
#   unset or empty  serial: every arm as the verdict says, the run before the seam existed
#   correctness     phase 1, blind to the verdict: every guarded arm is deferred (a `deferred`
#                   tally row, no line, the arm not run), whatever the verdict says
#   timing          phase 2, where the verdict is applied, as a serial run applies it: an arm
#                   the verdict runs runs and is tallied; an arm it skips prints its skip line
#                   and is tallied as skipped. tas_correctness_off returns 0, so each suite's
#                   correctness helpers and inline correctness arms return before their work:
#                   nothing is graded twice
# So phase 1 never reads the verdict, and every arm's outcome is decided in phase 2, under either
# verdict. A deferred row is never counted as an evaluation: the runner checks that the labels a
# suite deferred in phase 1 are the labels phase 2 evaluated or skipped, that each label it
# evaluated printed exactly one PASS or FAIL line there, and that phase 2's PASS and FAIL lines
# number its summary's count.
#
# PHASE-ONLY ARMS. A one-sided timing arm the selection does not enroll — a watchdog or a
# CPU-time bound that a contended lane could fail although the hook is sound — still belongs in
# the uncontended tail. Its guard, tas_phase_only, places it without enrolling it: phase 1 skips
# it, phase 2 runs it under either verdict, and a serial run runs it, so phase 1 plus phase 2 is
# the serial run under both verdicts. It writes no tally row, so the verdict's counts and its
# `of N` are unmoved and no defect row is consulted (an arm a defect row names may be phase-only);
# its rows go to the tally's sibling <tally>.phase-only, which the runner reads beside the tally
# to send the suite to phase 2 and to check that phase 2 ran what phase 1 left for it.
#
# FAMILY TIMES. A suite brackets each timing family with tas_family_begin <family> and
# tas_family_end, which prints `ELAPSED: <suite> phase=<p> family=<family> <s>s arms=<n>`: the
# family's wall-clock seconds in this phase and how many of its timing arms ran in it.
#
# A local rehearsal of a skip, over a materialized layout:
#   printf '%s\n' core/deploy/tests/x > /tmp/changed.txt
#   PMO_HOOK_CHANGED_FILES=/tmp/changed.txt PMO_HOOK_BASE_PROOF="success https://github.com/o/r/actions/runs/1/job/2" \
#     bash .claude/hooks/tests/test-runner.sh
#
# Platform: macOS / Linux. bash 3.2-safe (no associative arrays). Safe under `set -u`.

TAS_ENGINE_PATHS=".github/workflows/install-tests.yml"

# timing_arm_defects_path <tests dir> — print the Linux known-failure list's path: through the
# layout's .source-repo-root when the tests dir is a materialized layout (the layout copies only
# *.sh files, so the list is never beside the runner there), else beside the tests themselves.
# Returns 1, printing nothing, when neither is readable.
timing_arm_defects_path() {
  local d="$1" root=""
  if [ -r "${d}/.source-repo-root" ]; then
    IFS= read -r root < "${d}/.source-repo-root" || root=""
    if [ -n "$root" ] && [ -r "${root}/core/hooks/tests/linux-known-failures.txt" ]; then
      printf '%s\n' "${root}/core/hooks/tests/linux-known-failures.txt"
      return 0
    fi
  fi
  if [ -r "${d}/linux-known-failures.txt" ]; then
    printf '%s\n' "${d}/linux-known-failures.txt"
    return 0
  fi
  return 1
}

# _tas_match <digest> <change list> — the matcher. Prints one line:
#   ok <sources> <changed> <matched> | unknown <line> | empty | nosrc
# and exits non-zero only when awk itself fails.
_tas_match() {
  # shellcheck disable=SC2016  # the awk program is single-quoted by design
  LC_ALL=C "${TAS_AWK:-/usr/bin/awk}" -F '\t' -v engine="$TAS_ENGINE_PATHS" '
    BEGIN { n = split(engine, e, " "); for (i = 1; i <= n; i++) exact[e[i]] = 1; nsrc = 0; changed = 0; matched = 0 }
    FILENAME == ARGV[1] {
      if ($3 == "" || $3 == "-") next
      if (!($3 in exact)) { exact[$3] = 1; nsrc++ }
      d = $3; sub(/\/[^\/]*$/, "", d)
      if (d != $3 && d != "core/deploy" && d != "core/rules" && index($3, "core/hooks/") != 1) pre[d "/"] = 1
      next
    }
    {
      p = $0; sub(/\r$/, "", p)
      if (p == "") next
      changed++
      if (p ~ /^[\/"]/ || p ~ /\/\// || p ~ /(^|\/)\.\.?(\/|$)/ || p ~ /[\\[:cntrl:]]/) { print "unknown " changed; bad = 1; exit }
      hit = (p in exact) || index(p, "core/hooks/") == 1
      if (!hit) for (q in pre) if (index(p, q) == 1) { hit = 1; break }
      if (hit) matched++
    }
    END {
      if (bad) exit 0
      if (nsrc == 0) { print "nosrc"; exit 0 }
      if (changed == 0) { print "empty"; exit 0 }
      print "ok " nsrc " " changed " " matched
    }' "$1" "$2"
}

# timing_arm_decide <tests dir> — the selection's one decision. Sets TAS_VERDICT (run|skip),
# TAS_REASON, TAS_BASE12, TAS_CHANGED, TAS_MATCHED, TAS_SOURCES, TAS_RELIED and TAS_DEFECTS. It
# never fails: anything it cannot read runs every arm.
timing_arm_decide() {
  local d="$1" list="${PMO_HOOK_CHANGED_FILES:-}" out="" w1="" w2="" w3="" w4="" proof="${PMO_HOOK_BASE_PROOF:-}" concl="" url=""
  TAS_VERDICT=run; TAS_REASON=""; TAS_CHANGED=none; TAS_MATCHED=none; TAS_SOURCES=none; TAS_RELIED=""
  TAS_BASE12="${PMO_HOOK_CHANGE_BASE:-}"; TAS_BASE12="${TAS_BASE12:0:12}"; [ -n "$TAS_BASE12" ] || TAS_BASE12=none
  TAS_DEFECTS="$(timing_arm_defects_path "$d" 2>/dev/null)" || TAS_DEFECTS=""
  if [ "${GITHUB_ACTIONS:-}" = true ] && [ "${GITHUB_EVENT_NAME:-}" != pull_request ]; then TAS_REASON=not-a-pull-request; return 0; fi
  if [ -n "${PMO_HOOK_CHANGE_STEP:-}" ] && [ "${PMO_HOOK_CHANGE_STEP}" != success ]; then TAS_REASON=change-list-step-failed; return 0; fi
  if [ -z "$list" ]; then TAS_REASON=no-change-list; return 0; fi
  if [ ! -f "$list" ] || [ ! -r "$list" ]; then TAS_REASON=change-list-unreadable; return 0; fi
  if [ ! -f "${d}/.layout-digest" ] || [ ! -r "${d}/.layout-digest" ]; then TAS_REASON=input-set-unreadable; return 0; fi
  if [ -z "$TAS_DEFECTS" ]; then TAS_REASON=defect-list-unreadable; return 0; fi
  if ! out="$(_tas_match "${d}/.layout-digest" "$list" 2>/dev/null)"; then TAS_REASON=selector-error; return 0; fi
  read -r w1 w2 w3 w4 <<< "$out"
  case "$w1" in
    unknown) TAS_REASON=unclassifiable-path; return 0 ;;
    empty) TAS_REASON=empty-change-list; TAS_CHANGED=0; return 0 ;;
    nosrc) TAS_REASON=input-set-unreadable; return 0 ;;
    ok) ;;
    *) TAS_REASON=selector-error; return 0 ;;
  esac
  case "${w2}${w3}${w4}" in ''|*[!0-9]*) TAS_REASON=selector-error; return 0 ;; esac
  TAS_SOURCES="$w2"; TAS_CHANGED="$w3"; TAS_MATCHED="$w4"
  if [ "$w4" -gt 0 ]; then TAS_REASON=hook-input-changed; return 0; fi
  concl="${proof%% *}"; url=""
  [ "$concl" = "$proof" ] || url="${proof#* }"
  case "$url" in *' '*) url="" ;; esac
  case "$concl" in
    success|failure|cancelled|timed_out|skipped|neutral|action_required|startup_failure|stale|none) ;;
    *) concl="" ;;
  esac
  if [ -z "$concl" ] || { [ "$concl" = success ] && case "$url" in https://github.com/*) false ;; *) true ;; esac; }; then
    TAS_REASON=base-unreadable; return 0
  fi
  TAS_RELIED="$url"
  if [ "$concl" != success ]; then TAS_REASON=base-unproven; return 0; fi
  TAS_VERDICT=skip; TAS_REASON=no-hook-input-changed
  return 0
}

# timing_arm_base_read <tests dir> — the proven-base read (THE PROVEN BASE), run by the workflow's
# base-reader job over a layout materialized from the pull request's base commit, whose
# .layout-digest is in <tests dir>. Writes macos= and linux= to $GITHUB_OUTPUT, last, and returns 0;
# returns 1, writing nothing, when any read fails or an input is missing, so the outputs stay
# empty and the timing jobs run every arm (base-unreadable). Needs REPO (owner/name), BASE_SHA
# (the pull request's base), MERGE_SHA (the merge commit under test), GITHUB_OUTPUT and an
# authenticated gh on PATH. Every read is checked where it is made: the caller's `set -e` does
# not reach a function called on the left of `||`.
timing_arm_base_read() {
  local list="" rc=0
  list="$(/usr/bin/mktemp "${TMPDIR:-/tmp}/tas-base.XXXXXX")" || return 1
  _tas_base_read "$1" "$list" || rc=1
  /bin/rm -f "$list"
  return "$rc"
}

# _tas_base_bound <digest> <scratch file> <head> — "yes" when the run on <head> tested BASE_SHA's
# hook inputs, "no" when it did not; returns 1 when a read fails. The comparison of <head> with the
# base lists the paths that differ between them, a rename by both its paths. It is read only when
# the base contains <head> (behind_by 0: otherwise the list is the difference from a merge base,
# not from <head>) and lists fewer than 300 paths (the API's cap: it may hold more); otherwise
# "no". Its paths are matched by _tas_match over <digest>, the match this file makes of a change
# list: "no" when any is an input, or cannot be classified.
_tas_base_bound() {
  local cmp="" behind="" nfiles="" m="" w1="" w2="" w3="" w4=""
  cmp="$(gh api "repos/${REPO}/compare/${3}...${BASE_SHA}" \
    --jq '"\(.behind_by) \(.files | if type == "array" then length else "none" end)", (.files[] | .filename, (.previous_filename // empty))')" || return 1
  read -r behind nfiles <<< "$cmp" || return 1
  case "$behind" in ''|*[!0-9]*) return 1 ;; esac
  case "$nfiles" in ''|*[!0-9]*) return 1 ;; esac
  if [ "$behind" -ne 0 ] || [ "$nfiles" -ge 300 ]; then /usr/bin/printf 'no\n'; return 0; fi
  /usr/bin/awk 'NR > 1' <<< "$cmp" > "$2" || return 1
  m="$(_tas_match "$1" "$2")" || return 1
  read -r w1 w2 w3 w4 <<< "$m" || return 1
  case "$w1" in
    empty) /usr/bin/printf 'yes\n' ;;
    unknown) /usr/bin/printf 'no\n' ;;
    ok)
      case "$w4" in ''|*[!0-9]*) return 1 ;; esac
      if [ "$w4" -eq 0 ]; then /usr/bin/printf 'yes\n'; else /usr/bin/printf 'no\n'; fi ;;
    *) return 1 ;;
  esac
  return 0
}

# _tas_base_read <tests dir> <scratch file> — timing_arm_base_read's body.
_tas_base_read() {
  local d="$1" list="$2" pr_base="${BASE_SHA:-}" merge="${MERGE_SHA:-}" parent="" runs="" run="" id="" head=""
  local bound="" seen="" seen_bound="" jobs="" timing="" join="" name="" concl="" url="" mac="" lin=""
  case "${pr_base}${merge}" in *[!0-9a-f]*) return 1 ;; esac
  { [ "${#pr_base}" -eq 40 ] && [ "${#merge}" -eq 40 ]; } || return 1
  { [ -n "${REPO:-}" ] && [ -n "${GITHUB_OUTPUT:-}" ] && [ -r "${d}/.layout-digest" ]; } || return 1
  # The change list is taken against the merge commit's first parent, so a base that is not that
  # commit relies on no run.
  parent="$(gh api "repos/${REPO}/commits/${merge}" --jq '.parents[0].sha')" || return 1
  if [ "$parent" = "$pr_base" ]; then
    runs="$(gh api "repos/${REPO}/actions/workflows/install-tests.yml/runs?branch=main&status=completed&per_page=40" \
      --jq '.workflow_runs[] | select(.event == "push" or .event == "schedule") | "\(.id):\(.head_sha)"')" || return 1
  else
    /usr/bin/printf 'the merge commit'\''s first parent %s is not the base %s: no run is relied on\n' "${parent:-none}" "$pr_base"
  fi
  for run in ${runs}; do
    id="${run%%:*}"; head="${run#*:}"
    # The binding, before the run's jobs are read: a run that did not test the base's hook inputs
    # is passed over, and older runs are read. A head just compared is not compared again.
    if [ "$head" = "$pr_base" ]; then
      bound=yes
    else
      if [ "$head" != "$seen" ]; then
        seen_bound="$(_tas_base_bound "${d}/.layout-digest" "$list" "$head")" || return 1
        seen="$head"
      fi
      bound="$seen_bound"
    fi
    if [ "$bound" != yes ]; then
      /usr/bin/printf 'run %s on %s passed over: it did not test the hook inputs of the base %s\n' "$id" "${head:0:12}" "${pr_base:0:12}"
      continue
    fi
    # The jobs of the run's latest attempt: each timing job that ran its harness step,
    # and the macOS join, whatever it did.
    jobs="$(gh api "repos/${REPO}/actions/runs/${id}/jobs?per_page=100" \
      --jq '.jobs[] | select(.name == "Hook timing arms (macOS)" or .name == "Hook test harness (Linux)" or .name == "Hook harness phase join")
        | select(.name == "Hook harness phase join" or ([.steps[]? | select((.name | startswith("Run hook test harness")) and .conclusion != null and .conclusion != "skipped")] | length > 0))
        | "\(.name)\t\(.conclusion)\t\(.html_url)"')" || return 1
    timing=""; join=""
    while IFS=$'\t' read -r name concl url; do
      case "${name}" in
        "Hook timing arms (macOS)") timing="${concl} ${url}" ;;
        "Hook harness phase join") join="${concl}" ;;
        "Hook test harness (Linux)") [ -n "${lin}" ] || lin="${concl} ${url}" ;;
      esac
    done <<< "${jobs}"
    # The run's timing job is the base; it reads success only beside a join that succeeded.
    if [ -z "${mac}" ] && [ -n "${timing}" ]; then
      if [ "${timing%% *}" = success ] && [ "${join}" = success ]; then
        mac="${timing}"
      else
        mac="failure ${timing#* }"
      fi
    fi
    if [ -n "${mac}" ] && [ -n "${lin}" ]; then break; fi
  done
  mac="${mac:-none}"; lin="${lin:-none}"
  /usr/bin/printf 'macOS timing job base: %s\n' "$mac"
  /usr/bin/printf 'Linux hook job base: %s\n' "$lin"
  /usr/bin/printf 'macos=%s\nlinux=%s\n' "$mac" "$lin" >> "${GITHUB_OUTPUT}" || return 1
  return 0
}

# _tas_tally <suite> <label> <run|skip|excluded> — one row per evaluation, into the runner's tally.
# A suite run on its own has no tally and writes none.
_tas_tally() {
  [ -n "${PMO_HOOK_TIMING_TALLY:-}" ] || return 0
  /usr/bin/printf '%s\t%s\t%s\n' "$1" "$2" "$3" >> "$PMO_HOOK_TIMING_TALLY" 2>/dev/null || true
}

# _tas_phase_only_row <suite> <label> <deferred|run> — one row per phase-only arm a phase defers or
# runs, into the tally's sibling <tally>.phase-only, in the tally's format. It is never the tally:
# a phase-only arm moves no count of the verdict's (PHASE-ONLY ARMS).
_tas_phase_only_row() {
  [ -n "${PMO_HOOK_TIMING_TALLY:-}" ] || return 0
  /usr/bin/printf '%s\t%s\t%s\n' "$1" "$2" "$3" >> "${PMO_HOOK_TIMING_TALLY}.phase-only" 2>/dev/null || true
}

# _tas_family_mark <deferred|evaluated> — notes that the open timing family deferred or evaluated
# an arm, for tas_timing_deferred. Outside a family it notes nothing.
_tas_family_mark() {
  [ -n "${_TAS_FAMILY:-}" ] || return 0
  if [ "$1" = deferred ]; then
    _TAS_FAMILIES_DEFERRED="${_TAS_FAMILIES_DEFERRED:-} ${_TAS_FAMILY}"
  else
    _TAS_FAMILIES_EVALUATED="${_TAS_FAMILIES_EVALUATED:-} ${_TAS_FAMILY}"
  fi
}

# _tas_is_defect <suite> <label> — 0 when a defect row of <suite> names the arm, or when the
# defect list cannot be read. The checker matches a row when the FAIL text after "FAIL: "
# starts with the row's arm, and an arm's FAIL text starts "<label>:", so a row matches when
# "<label>:" starts with its arm. The other direction is taken too: over-matching only makes an
# arm run.
_tas_is_defect() {
  local suite="$1" label="$2" s a c r
  [ -n "${PMO_HOOK_TIMING_DEFECTS:-}" ] && [ -r "${PMO_HOOK_TIMING_DEFECTS}" ] || return 0
  while IFS='|' read -r s a c r || [ -n "$s" ]; do
    s="${s#"${s%%[![:space:]]*}"}"; s="${s%"${s##*[![:space:]]}"}"
    case "$s" in ''|'#'*) continue ;; esac
    [ "$s" = "$suite" ] || continue
    a="${a#"${a%%[![:space:]]*}"}"; a="${a%"${a##*[![:space:]]}"}"
    c="${c#"${c%%[![:space:]]*}"}"; c="${c%"${c##*[![:space:]]}"}"
    [ "$c" = defect ] || continue
    [ -n "$a" ] || continue
    case "${label}:" in "$a"*) return 0 ;; esac
    case "$a" in "$label"*) return 0 ;; esac
  done < "${PMO_HOOK_TIMING_DEFECTS}"
  return 1
}

# timing_arm_skip <label> — the guard, called at the top of an enrolled arm with the arm's report
# label (the text its PASS and FAIL lines begin with, without the colon). Returns 0 to skip the
# arm, after printing its skip line; returns 1 to run it. The suite field is the calling script's
# own name, never an argument. Never call it inside $(...) or a pipeline: its skip line must reach
# the suite's own output. Under PMO_HOOK_PHASE it defers, or decides, as THE PHASE SEAM says.
timing_arm_skip() {
  local label="$1" suite="${0##*/}" state=run
  # Phase 1 reads no verdict: the arm is deferred, and phase 2 decides it.
  if [ "${PMO_HOOK_PHASE:-}" = correctness ]; then
    _tas_tally "$suite" "$label" deferred; _tas_family_mark deferred; return 0
  fi
  if [ "${PMO_HOOK_TIMING_ARMS:-run}" = skip ]; then
    if _tas_is_defect "$suite" "$label"; then state=excluded; else state=skip; fi
  fi
  if [ "$state" = skip ]; then
    /usr/bin/printf 'timing-arm skip: %s %s: not run, no hook input changed since %s, and every arm passed in %s\n' \
      "$suite" "$label" "${PMO_HOOK_TIMING_BASE:-none}" "${PMO_HOOK_TIMING_RELIED:-none}"
    _tas_tally "$suite" "$label" skip
    # In phase 2 a skip is this arm's outcome, so its family's report is printed here, as a
    # serial run that skips the arm prints it (tas_timing_deferred).
    [ "${PMO_HOOK_PHASE:-}" != timing ] || _tas_family_mark evaluated
    return 0
  fi
  _tas_tally "$suite" "$label" "$state"
  _tas_family_mark evaluated
  _TAS_FAMILY_RAN=$(( ${_TAS_FAMILY_RAN:-0} + 1 ))
  return 1
}

# tas_phase_only <label> — the guard of a phase-only arm (PHASE-ONLY ARMS), called as
# timing_arm_skip is, at the top of the arm, with the arm's report label. Returns 0 to skip the
# arm and 1 to run it. It reads no verdict and writes no tally row; it only places the arm:
#   correctness  skipped, and a `deferred` row in <tally>.phase-only: phase 2 runs it
#   timing       run, and a `run` row in <tally>.phase-only, under either verdict
#   serial       run, as before the seam existed
# Never call it inside $(...) or a pipeline, for the same reason as timing_arm_skip.
tas_phase_only() {
  local label="$1" suite="${0##*/}"
  case "${PMO_HOOK_PHASE:-}" in
    correctness) _tas_phase_only_row "$suite" "$label" deferred; _tas_family_mark deferred; return 0 ;;
    timing) _tas_phase_only_row "$suite" "$label" run ;;
  esac
  _tas_family_mark evaluated
  _TAS_FAMILY_RAN=$(( ${_TAS_FAMILY_RAN:-0} + 1 ))
  return 1
}

# tas_correctness_off — 0 in the timing tail (PMO_HOOK_PHASE=timing), where a suite's correctness
# helpers and inline correctness arms return before their work, since phase 1 graded them; 1
# otherwise. A suite that cannot source this file defines it to return 1, so all its work runs.
tas_correctness_off() {
  [ "${PMO_HOOK_PHASE:-}" = timing ]
}

# tas_timing_deferred <family>... — 0 when a suite leaves out here the report it prints on the
# named timing families' arms (a MEASURED line), so that a lanes run prints it once, as a serial
# run does, under either verdict; 1 to print it. Each family is named as tas_family_begin named it.
#   correctness  0 when any named family deferred an arm: phase 2 decides that arm and prints it
#   timing       0 when no named family evaluated or skipped an arm here: phase 1 printed it,
#                deferring nothing
#   serial       1
# Phase 1 defers every guarded arm whatever the verdict, so a family with a guarded arm prints its
# report in phase 2 under either verdict: readings under run, and under skip the same report a
# serial run prints over arms it skipped. A suite that cannot source this file defines it to
# return 1.
tas_timing_deferred() {
  local f list hit=1
  case "${PMO_HOOK_PHASE:-}" in
    correctness) list="${_TAS_FAMILIES_DEFERRED:-}" ;;
    timing) list="${_TAS_FAMILIES_EVALUATED:-}" ;;
    *) return 1 ;;
  esac
  for f in "$@"; do
    case " ${list} " in *" ${f} "*) hit=0 ;; esac
  done
  if [ "$PMO_HOOK_PHASE" = correctness ]; then return "$hit"; fi
  [ "$hit" = 1 ]
}

# tas_family_begin <family> / tas_family_end — bracket one timing family; the end prints the
# family's elapsed line (FAMILY TIMES). Families do not nest: a begin ends no earlier family.
tas_family_begin() {
  _TAS_FAMILY="$1"; _TAS_FAMILY_T0="$SECONDS"; _TAS_FAMILY_RAN=0
}
tas_family_end() {
  [ -n "${_TAS_FAMILY:-}" ] || return 0
  /usr/bin/printf 'ELAPSED: %s phase=%s family=%s %ss arms=%s\n' "${0##*/}" "${PMO_HOOK_PHASE:-serial}" \
    "$_TAS_FAMILY" "$(( SECONDS - ${_TAS_FAMILY_T0:-$SECONDS} ))" "${_TAS_FAMILY_RAN:-0}"
  _TAS_FAMILY=""
}

# timing_arm_counts <tally> <suite> <rows already read> — "<N> <n> <d>" over the rows after the
# first <rows already read>: evaluations, skips and exclusions whose suite field is <suite>. Rows
# with any other suite field are not counted, and neither are deferred rows: a deferral is not an
# evaluation, the arm is evaluated in phase 2.
timing_arm_counts() {
  [ -r "$1" ] || { /usr/bin/printf '0 0 0\n'; return 0; }
  /usr/bin/awk -F '\t' -v s="$2" -v from="$3" '
    NR > from && $1 == s && $3 != "deferred" { N++; if ($3 == "skip") n++; else if ($3 == "excluded") d++ }
    END { printf "%d %d %d\n", N, n, d }' "$1"
}

# timing_arm_labels <tally> <suite> <state...> — the labels of <suite>'s rows in any <state>, one
# per line, sorted. The runner compares phase 1's deferred labels with phase 2's run and excluded.
timing_arm_labels() {
  local t="$1" s="$2"; shift 2
  [ -r "$t" ] || return 0
  /usr/bin/awk -F '\t' -v s="$s" -v want=" $* " '$1 == s && index(want, " " $3 " ") { print $2 }' "$t" | LC_ALL=C /usr/bin/sort
}

# timing_arm_leaks <labels file> <suite output file> — the PASS and FAIL lines of a phase-2 run
# whose text is not one of the labels (one per line in <labels file>), alone or followed by its
# colon: work phase 2 graded outside its timing arms. Prints them; prints nothing when there are
# none. The colon is required, so a line of arm TA-10 does not pass for an arm labelled TA-1.
timing_arm_leaks() {
  /usr/bin/awk 'FNR == NR { if ($0 != "") lab[$0] = 1; next }
    /^(PASS|FAIL):/ { t = $0; sub(/^(PASS|FAIL):[ ]*/, "", t); ok = 0
      for (l in lab) if (t == l || index(t, l ":") == 1) { ok = 1; break }
      if (!ok) print }' "$1" "$2"
}

# timing_arm_verdicts <labels file> <suite output file> — each label phase 2 evaluated whose own
# PASS and FAIL lines (alone, or followed by its colon, as timing_arm_leaks reads them) number
# other than the times it was evaluated, as "<label>: <lines> line(s)". Prints nothing when every
# evaluated arm printed exactly one verdict. Exact text, never a pattern: labels carry brackets.
timing_arm_verdicts() {
  /usr/bin/awk 'FILENAME == ARGV[1] { if ($0 != "") { if (!($0 in want)) lab[++n] = $0; want[$0]++ }; next }
    /^(PASS|FAIL):/ { t = $0; sub(/^(PASS|FAIL):[ ]*/, "", t)
      for (i = 1; i <= n; i++) if (t == lab[i] || index(t, lab[i] ":") == 1) got[i]++ }
    END { for (i = 1; i <= n; i++) if (got[i] + 0 != want[lab[i]]) printf "%s: %d line(s)\n", lab[i], got[i] + 0 }' "$1" "$2"
}

# timing_arm_consistency <verdict> <N> <n> <d> <skip lines> — 0 when the counts agree with the
# verdict; otherwise prints what disagrees and returns 1.
timing_arm_consistency() {
  local v="$1" N="$2" n="$3" d="$4" k="$5"
  if [ "$v" = run ] && [ "$n" -gt 0 ]; then
    /usr/bin/printf 'verdict run but %s arm(s) were skipped\n' "$n"; return 1
  fi
  if [ "$v" = skip ] && [ "$N" -eq 0 ]; then
    /usr/bin/printf 'verdict skip but no enrolled arm was evaluated\n'; return 1
  fi
  if [ "$v" = skip ] && [ "$n" -ne $(( N - d )) ]; then
    /usr/bin/printf 'verdict skip but skipped=%s is not %s evaluations less %s exclusions\n' "$n" "$N" "$d"; return 1
  fi
  if [ "$k" -ne "$n" ]; then
    /usr/bin/printf '%s skip line(s) were forwarded for %s skipped arm(s)\n' "$k" "$n"; return 1
  fi
  return 0
}

# timing_arm_end_line <verdict> <reason> <N> <n> <d> — the run's selection line, printed before
# AGGREGATE. It carries no PASS= or FAIL= token.
timing_arm_end_line() {
  local relied=""
  [ "$1" = skip ] && relied=" relied-on=${PMO_HOOK_TIMING_RELIED:-none}"
  /usr/bin/printf 'timing-arm selection: verdict=%s reason=%s skipped=%s of %s excluded=%s base=%s attempt=%s%s\n' \
    "$1" "$2" "$4" "$3" "$5" "${PMO_HOOK_TIMING_BASE:-none}" "${GITHUB_RUN_ATTEMPT:-none}" "$relied"
}

# timing_arm_annotate <end line> — the check run's one `timing-arm selection` notice, on both
# branches, when GITHUB_ACTIONS=true. The runner calls it as its last statement.
timing_arm_annotate() {
  local msg="${1#timing-arm selection: }"
  [ "${GITHUB_ACTIONS:-}" = true ] || return 0
  /usr/bin/printf '::notice title=timing-arm selection::%s\n' "${msg//\%/%25}"
}
