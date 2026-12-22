#!/usr/bin/env bash
# test_lib_instance_path.sh — behavioural regression for core/deploy/lib-instance-path.sh.
#
# WHY THIS FILE EXISTS (#5666). The resolver is sourced by deploy.sh, the PII pre-commit
# hook, lib-composition.sh, the composition manifest, check-canonical-structure.sh,
# extract-roster-needles.sh, and the install/update/setup scripts. Before this file it had
# no dedicated test: two of its ten functions were exercised incidentally by
# test_check19_event_log_integrity.sh (pmo_evals_results_path) and
# test_check49_mode_identifier_unification.sh (pmo_instance_path), each as a means to some
# other subject, and test_doctor.sh referenced it only as a file-permission fixture.
#
# The specific risk is that the instance resolver has TWO forms whose disagreement is silent:
#   pmo_instance_path()          builds its own base from CLAUDE_WORKSPACE_ROOT (or $HOME)
#   pmo_instance_path_for(base)  uses whatever base the caller hands it
# A caller that holds an explicit workspace root and reaches for the no-arg form gets the
# ambient base instead of its own, with no error. The arms below pin that divergence
# explicitly rather than leaving it as a property someone re-derives from the source.
#
# Self-contained: sets and unsets its own environment; touches no workspace and no live
# surface. bash 3.2-safe.
#
# FILE-LEVEL SANDBOX (the class-resolver arms, 8020-* and CIAC-*). Before anything is
# sourced, every base a resolver reads is pointed at one fixture root, $FX: HOME, the
# config root, both XDG bases and TMPDIR; every direct override is unset; git's system,
# global and command-line config routes are closed and its identity is pinned. The live
# roots are saved first, for the containment detector only (8020-AC8): it reads the live
# shared surfaces for a per-run nonce and stats the live config root, and it never opens
# the live operator.toml. Cases 1-9 keep passing unchanged, because their expectations
# derive from $HOME or are pure strings.
#
# THE ROUTED RELEASE TOOLS (#8021: CIAC-1, CIAC-2, 8021-AC3, 8021-CD1, 8021-PR2). The nine
# release tools that read or write hub state, the event log or the registers run from tree
# copies under $FX, never from this checkout, and their arms sit before the containment
# block so its ledger, nonce scan and tree check cover them. Two read-only modes serve
# Stage 7's base-versus-head comparison: --ciac1-dump <tree> [--perturb] and
# --ciac2-follow <tree> (the #8021 harness block below states both).
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"
LIB="${REPO_ROOT}/core/deploy/lib-instance-path.sh"

PASS=0
FAIL=0
report() {
  local name="$1" passed="$2" detail="${3:-}"
  if [ "${passed}" = "1" ]; then printf '  PASS: %s\n' "${name}"; PASS=$((PASS + 1))
  else printf '  FAIL: %s\n' "${name}"; [ -n "${detail}" ] && printf '         %s\n' "${detail}"; FAIL=$((FAIL + 1)); fi
}

[ -f "${LIB}" ] || { printf 'FATAL: resolver not found at %s\n' "${LIB}"; exit 2; }

# --- the live roots, saved before any redirect (detector input only) -------------------
LIVE_HOME="${HOME:-}"
LIVE_CFG="${PMO_PLATFORM_CONFIG_ROOT:-${LIVE_HOME}/.config/pmo-platform}"
LIVE_WS="${CLAUDE_WORKSPACE_ROOT:-${LIVE_HOME}/Claude}"
LIVE_DATA="${XDG_DATA_HOME:-${LIVE_HOME}/.local/share}"
LIVE_STATE="${XDG_STATE_HOME:-${LIVE_HOME}/.local/state}"
LIVE_INST="${PMO_INSTANCE_PATH:-${LIVE_WS}/pmo-instance}"
LIVE_EVENT_LOG="${EVALS_RESULTS_PATH:-${LIVE_WS}/pmo-instance/evals/results}/pipeline-event-log.md"
LIVE_HUB_STATE="${HUB_STATE_PATH:-${LIVE_INST}/hub-state}"
LIVE_REGISTERS="${LIVE_INST}/releases/registers"
LIVE_FINOPS="${LIVE_INST}/finops"
# FM-B: the governed arm's own live target — the live designated main checkout's ignored
# local-state/ and analysis/, composed two ways, both read-only (the default repository
# name, because the live operator.toml is never opened; and this checkout's main worktree).
LIVE_MAIN_A="${LIVE_WS}/pmo-platform"
LIVE_MAIN_B="$( (git -C "${REPO_ROOT}" worktree list --porcelain 2>/dev/null || true) | awk 'NR==1 && /^worktree /{sub(/^worktree /,""); p=$0} END{print p}')"
NONCE="libpath-selftest-$$-$(date +%s)"
OUTSIDE_ROOT="$(cd -P "$(mktemp -d)" && pwd -P)" # a second root OUTSIDE the fixture (controls)
FX="$(cd -P "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "${FX}" "${OUTSIDE_ROOT}"' EXIT
MARK="${FX}/.mark"; : > "${MARK}"
TREE_BEFORE="$(git -C "${REPO_ROOT}" status --porcelain=v1 -uall 2>/dev/null || true)"

# --- redirect every base at the fixture root --------------------------------------------
mkdir -p "${FX}/home/.config/pmo-platform" "${FX}/xdg-data" "${FX}/xdg-state" "${FX}/tmp"
export HOME="${FX}/home" XDG_CONFIG_HOME="${FX}/home/.config" PMO_PLATFORM_CONFIG_ROOT="${FX}/home/.config/pmo-platform"
export XDG_DATA_HOME="${FX}/xdg-data" XDG_STATE_HOME="${FX}/xdg-state" TMPDIR="${FX}/tmp"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null PMO_REGRESSION_EMIT=0
export GIT_AUTHOR_NAME=fx GIT_AUTHOR_EMAIL=fx@example.invalid GIT_AUTHOR_DATE='2026-01-01T00:00:00Z'
export GIT_COMMITTER_NAME=fx GIT_COMMITTER_EMAIL=fx@example.invalid GIT_COMMITTER_DATE='2026-01-01T00:00:00Z'
unset WORKSPACE_ROOT PMO_INSTANCE_PATH EVALS_RESULTS_PATH HUB_STATE_PATH PMO_LOCALIZED_NEEDLES PMO_PEOPLE_ROSTER \
  PMO_SRC_ROOT PMO_PROJECT_KEYS STORE FINOPS_STORE_PATH FINOPS_HUB_STATE_DIR FINOPS_PIPELINE_EVENT_LOG \
  GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_CONFIG_COUNT GIT_CONFIG_PARAMETERS \
  GIT_CEILING_DIRECTORIES GIT_DISCOVERY_ACROSS_FILESYSTEM 2>/dev/null || true

# shellcheck source=/dev/null
. "${LIB}"

# Every arm below sets its own environment explicitly. Start from a known-clear state so a
# variable inherited from the caller cannot make an arm pass for the wrong reason.
unset PMO_INSTANCE_PATH CLAUDE_WORKSPACE_ROOT 2>/dev/null || true

# =====================================================================================
# #8021 HARNESS — the release tools route through the resolver. It sits right after the
# file-level sandbox, so the two read-only modes below run inside it and before any arm:
#   --ciac1-dump <tree> [--perturb]  every CIAC-1 row and functional case of the tools in
#                                    <tree>, one "tool<TAB>row<TAB>result" line each, with
#                                    the fixture root written <FX> and the nonce <NONCE>
#   --ciac2-follow <tree>            FOLLOWS or SPELLS per routed surface: the default-tier
#                                    value on a copy of <tree>, against the same copy with
#                                    the resolver's leaves perturbed
# Stage 7 runs both on a base-commit extract and on the head (the before/after comparison
# and its control). Every artifact lands under $FX; nothing outside it is written. The
# tools run from tree copies, never from this checkout, so a tool's own REPO_ROOT is the
# copy's root.
# =====================================================================================
C8="${FX}/c8021"; C8CFG="${PMO_PLATFORM_CONFIG_ROOT}/operator.toml"
mkdir -p "${C8}/fixtures" "${C8}/trees" "${C8}/v"
c8_guard() { case "$1" in "${FX}"/*) return 0 ;; *) printf 'c8021: refused %s (outside the fixture)\n' "$1" >&2; return 97 ;; esac; }
c8_reset() { c8_guard "$1" || return 97; rm -rf "$1"; mkdir -p "$1"; }   # an empty fixture folder
c8_norm() { local s="$1"; s="${s//"${FX}"/<FX>}"; s="${s//"${NONCE}"/<NONCE>}"; printf '%s' "${s}"; }
c8_sha() { shasum -a 256 | awk '{ print $1 }'; }
C8_UNSET="CLAUDE_WORKSPACE_ROOT WORKSPACE_ROOT PMO_INSTANCE_PATH EVALS_RESULTS_PATH HUB_STATE_PATH FINOPS_HUB_STATE_DIR FINOPS_PIPELINE_EVENT_LOG PMO_SRC_ROOT STORE FINOPS_STORE_PATH"

# The fixtures. The consumer log holds two fx-rel rows in the cycle-time RI fixture's shape
# and one learnings-triple row re-keyed from the synthesis tool's own self-test fixture;
# the release log binds fx-rel for --release. Every payload this card WRITES carries the
# run's nonce (the register triple's ids, the rollup store's session ids, the AC3 append),
# so the content-keyed containment detector at the end of this file can see a stray write.
printf '%s\n' '| Version | Milestone | Issues | Release PR | Merge SHA | Tag | State | Date |' \
  '|---|---|---|---|---|---|---|---|' '| v9.94 | fx-rel | n/a | n/a | n/a | v9.94 | VERIFIED | 2026-02-02 |' \
  > "${C8}/fixtures/RELEASE_LOG.md"
printf '%s\n' '| ts_iso | version | stage | event_type | event_subtype | actor | subject | reversibility | outcome | payload |' \
  '|---|---|---|---|---|---|---|---|---|---|' \
  '| 2026-02-02T09:00:00Z | fx-rel | 9 | gate-outcome | plan-review-go | operator | milestone:#13 | MODERATE | resolved | p |' \
  '| 2026-02-02T09:47:00Z | fx-rel | 12 | deployment-status | deploy-skill | hub | skill:s | CHEAP | resolved | p |' \
  '| 2026-02-02T10:00:00Z | fx-rel | 13 | release-synthesis | learnings-triple | skill:synthesize-release-learnings | release:fx-rel | CHEAP | resolved | surprise: fixture surprise; would-change: fixture would-change; watch-for: fixture watch-for |' \
  > "${C8}/fixtures/consumer-log.md"
printf '%s\n' '#### Release Learnings v0.00' '' "**Surprise:** S-8021-${NONCE}" "**Would-change:** W-8021-${NONCE}" \
  "**Watch-for:** H-8021-${NONCE}" > "${C8}/fixtures/triple.md"
C8_ROLLUP_SRC="${REPO_ROOT}/core/skills/finops-usage-extractor/test-fixtures/rollup"
C8_EVREC_SRC="${REPO_ROOT}/release/tools/tests/fixtures/event-record"
sed -E "s/(\"session_id\":\"[^\"]*)\"/\1-${NONCE}\"/" "${C8_ROLLUP_SRC}/usage.jsonl" > "${C8}/fixtures/usage.jsonl"

c8_tool() { # <tree> <tool> — the tool's path inside a tree
  case "$2" in
    rollup-attribution) printf '%s\n' "$1/core/skills/finops-usage-extractor/scripts/rollup-attribution.sh" ;;
    *) printf '%s\n' "$1/release/tools/$2.sh" ;;
  esac
}

# c8_tree <src-root> <dest> [--perturb | --perturb-keys] — copy the tools and what they read
# into <dest>. --perturb changes the COPIED resolver's three leaves and prints the per-leaf
# count of lines it changed; --perturb-keys renames the two member override keys there.
c8_tree() {
  local src="$1" dst="$2" lib a b c p
  c8_guard "${dst}" || return 97
  for p in release/tools core/deploy core/skills release/references/standards release/references/templates; do
    mkdir -p "${dst}/${p}" || return 1
  done
  cp -R "${src}/release/tools/." "${dst}/release/tools/" \
    && cp "${src}/core/deploy/lib-instance-path.sh" "${dst}/core/deploy/" \
    && cp -R "${src}/core/skills/finops-usage-extractor" "${dst}/core/skills/" \
    && cp "${src}/release/references/standards/pipeline-event-log-schema.md" "${dst}/release/references/standards/" \
    && cp "${src}/release/references/templates/release-learnings-register-template.md" "${dst}/release/references/templates/" \
    || return 1
  lib="${dst}/core/deploy/lib-instance-path.sh"
  case "${3:-}" in
    --perturb)
      a="$(grep -c '/hub-state' "${lib}")"; b="$(grep -c 'releases/registers' "${lib}")"; c="$(grep -c 'evals/results' "${lib}")"
      sed -e 's#/hub-state#/hub-statex#g' -e 's#releases/registers#releases/registersx#g' -e 's#evals/results#evals/resultsx#g' \
        "${lib}" > "${lib}.p" && mv "${lib}.p" "${lib}" || return 1
      if [ "$((a + b + c))" -eq 0 ]; then printf 'c8_tree: the perturbation changed no line: a broken probe\n' >&2; return 1; fi
      printf '%s %s %s\n' "${a}" "${b}" "${c}" ;;
    --perturb-keys)
      sed -e 's#operator_instance_hub_state_path#operator_instance_hub_state_pathx#g' \
          -e 's#operator_instance_evals_results_path#operator_instance_evals_results_pathx#g' \
        "${lib}" > "${lib}.p" && mv "${lib}.p" "${lib}" || return 1 ;;
  esac
  return 0
}

# c8_window <tool-file> <end-prefix> <epilogue> — the witness window, written beside the tool
# so BASH_SOURCE, SCRIPT_DIR and REPO_ROOT resolve as in production: the tool's own `set -`
# and `export PATH=` lines above `SCRIPT_DIR=`, its lines from `SCRIPT_DIR=` up to (not
# including) the end anchor, then one epilogue. Each anchor must occur exactly once (98).
c8_window() {
  local f="$1" e="$2" w n
  w="${f%/*}/.ciac-window-$(basename "${f}" .sh)"
  n="$(awk -v e="${e}" 'index($0, "SCRIPT_DIR=") == 1 { s++ } index($0, e) == 1 { t++ } END { print s + 0 ":" t + 0 }' "${f}")"
  if [ "${n}" != "1:1" ]; then printf 'c8_window: anchors in %s counted %s, want 1:1\n' "${f}" "${n}" >&2; return 98; fi
  awk -v e="${e}" '
    !on && index($0, "SCRIPT_DIR=") == 1 { on = 1 }
    !on && (index($0, "set -") == 1 || index($0, "export PATH=") == 1) { print; next }
    on && index($0, e) == 1 { exit }
    on { print }' "${f}" > "${w}" || return 1
  printf '%s\n' "$3" >> "${w}"
  printf '%s\n' "${w}"
}

# c8_witness <tree> <tool> [<version>] — the paths a tool resolves, as surface=value lines,
# or rc=<n> when it exits non-zero; its stderr is kept in ${C8}/.werr. The register script
# is asked through its own --print-path; the others through their witness windows.
c8_witness() {
  local tree="$1" tool="$2" ver="${3:-v0.00}" f w e epi out rc=0
  f="$(c8_tool "${tree}" "${tool}")"
  if [ "${tool}" = produce-learnings-register ]; then
    out="$(/bin/bash "${f}" "${ver}" --print-path 2>"${C8}/.werr")" || rc=$?
    if [ "${rc}" = 0 ]; then printf 'registers=%s\n' "${out}"; else printf 'rc=%s\n' "${rc}"; fi
    return 0
  fi
  case "${tool}" in
    automated-closeout) e='COMPUTE_CLOSE_CLASS_TELEMETRY='; epi='printf "release-runs=%s\n" "$HUB_STATE_PATH"' ;;
    check-event-record-integrity) e='die() {'; epi='printf "release-runs=%s\nevent-log=%s\n" "$HUB_STATE_PATH" "$EVALS_RESULTS_PATH"' ;;
    append-pipeline-event) e='LOG_FILE='; epi='printf "event-log=%s\n" "$EVALS_RESULTS_PATH"' ;;
    query-pipeline-event) e='die() {'; epi='printf "event-log=%s\n" "$EVALS_RESULTS_PATH"' ;;
    rollup-attribution) e='# ── Main ──'
      epi='d="$(resolve_hub_state_dir)" || exit 2; l="$(resolve_event_log)" || exit 2; printf "release-runs=%s\nevent-log=%s\n" "$d" "$l"' ;;
    *) printf 'rc=99\n'; return 0 ;;
  esac
  w="${f%/*}/.ciac-window-$(basename "${f}" .sh)"
  if [ ! -f "${w}" ]; then w="$(c8_window "${f}" "${e}" "${epi}")" || { printf 'rc=98\n'; return 0; }; fi
  out="$(/bin/bash "${w}" 2>"${C8}/.werr")" || rc=$?
  if [ "${rc}" = 0 ]; then printf '%s\n' "${out}"; else printf 'rc=%s\n' "${rc}"; fi
}

# c8_val SYM[/rest] — a row's literal: H is $HOME; L is the FINOPS event-log file; every
# other symbol is a fixture folder under ${C8}/v.
c8_val() {
  local s="${1%%/*}" r=""
  case "$1" in */*) r="/${1#*/}" ;; esac
  case "${s}" in
    H) printf '%s%s\n' "${HOME}" "${r}" ;;
    L) printf '%s%s\n' "${C8}/v/L.md" "${r}" ;;
    *) printf '%s%s\n' "${C8}/v/${s}" "${r}" ;;
  esac
}

# c8_row <tree> <tool> <surface> <tokens> — one CIAC-1 row: the tokens' settings applied to a
# clean environment and a fixture operator.toml with no switch, then the surface's value.
#   X  the tool's own direct override (HUB_STATE_PATH; FINOPS_HUB_STATE_DIR for the rollup)
#   T  the member's operator.toml key       K  operator.toml claude_workspace_root
#   P  PMO_INSTANCE_PATH  W  WORKSPACE_ROOT  C  CLAUDE_WORKSPACE_ROOT  E  EVALS_RESULTS_PATH
#   L  FINOPS_PIPELINE_EVENT_LOG  HSP  HUB_STATE_PATH  V  the version key not-a-version
c8_row() {
  local tree="$1" tool="$2" surf="$3" toks="$4"
  (
    t="" ver=v0.00 toml=""
    # shellcheck disable=SC2086
    unset ${C8_UNSET}
    for t in ${toks}; do
      case "${t}" in
        X) if [ "${tool}" = rollup-attribution ]; then export FINOPS_HUB_STATE_DIR="$(c8_val X)"; else export HUB_STATE_PATH="$(c8_val X)"; fi ;;
        HSP) export HUB_STATE_PATH="$(c8_val HSP)" ;;
        T) if [ "${surf}" = release-runs ]; then toml="${toml}operator_instance_hub_state_path = \"$(c8_val T)\"
"; else toml="${toml}operator_instance_evals_results_path = \"$(c8_val T)\"
"; fi ;;
        K) toml="${toml}claude_workspace_root = \"$(c8_val K)\"
" ;;
        E) export EVALS_RESULTS_PATH="$(c8_val E)" ;;
        L) export FINOPS_PIPELINE_EVENT_LOG="$(c8_val L)" ;;
        P) export PMO_INSTANCE_PATH="$(c8_val P)" ;;
        W) export WORKSPACE_ROOT="$(c8_val W)" ;;
        C) export CLAUDE_WORKSPACE_ROOT="$(c8_val C)" ;;
        V) ver=not-a-version ;;
      esac
    done
    printf '%s' "${toml}" > "${C8CFG}"
    out="$(c8_witness "${tree}" "${tool}" "${ver}")"
    case "${out}" in
      rc=*) printf '%s\n' "${out}" ;;
      *) printf '%s\n' "${out}" | awk -v s="${surf}=" 'index($0, s) == 1 { print substr($0, length(s) + 1) }' ;;
    esac
  )
}

# The CIAC-1 matrix: tool|surface|tokens|expected. "-" is the default tier. Each expected
# value is what the PRE-CHANGE code resolves for the same inputs (read from the tools'
# cascades at the Stage-4 baseline); Stage 7's base-versus-head cmp proves it per row.
C8_ROWS='automated-closeout|release-runs|-|H/Claude/pmo-instance/hub-state
automated-closeout|release-runs|X|X
automated-closeout|release-runs|T|T
automated-closeout|release-runs|P|P/hub-state
automated-closeout|release-runs|W|W/pmo-instance/hub-state
automated-closeout|release-runs|C|C/pmo-instance/hub-state
automated-closeout|release-runs|K|K/pmo-instance/hub-state
automated-closeout|release-runs|X T|X
automated-closeout|release-runs|T P|T
automated-closeout|release-runs|P W|P/hub-state
automated-closeout|release-runs|W C|W/pmo-instance/hub-state
automated-closeout|release-runs|C K|C/pmo-instance/hub-state
check-event-record-integrity|release-runs|-|H/Claude/pmo-instance/hub-state
check-event-record-integrity|release-runs|X|X
check-event-record-integrity|release-runs|T|T
check-event-record-integrity|release-runs|P|P/hub-state
check-event-record-integrity|release-runs|C|C/pmo-instance/hub-state
check-event-record-integrity|release-runs|W|H/Claude/pmo-instance/hub-state
check-event-record-integrity|release-runs|K|H/Claude/pmo-instance/hub-state
check-event-record-integrity|release-runs|X T|X
check-event-record-integrity|release-runs|T P|T
check-event-record-integrity|release-runs|P C|P/hub-state
check-event-record-integrity|event-log|-|H/Claude/pmo-instance/evals/results
check-event-record-integrity|event-log|E|E
check-event-record-integrity|event-log|T|T
check-event-record-integrity|event-log|W|W/pmo-instance/evals/results
check-event-record-integrity|event-log|C|C/pmo-instance/evals/results
check-event-record-integrity|event-log|K|K/pmo-instance/evals/results
check-event-record-integrity|event-log|P|H/Claude/pmo-instance/evals/results
check-event-record-integrity|event-log|E T|E
check-event-record-integrity|event-log|W C|W/pmo-instance/evals/results
append-pipeline-event|event-log|-|H/Claude/pmo-instance/evals/results
append-pipeline-event|event-log|E|E
append-pipeline-event|event-log|T|T
append-pipeline-event|event-log|W|W/pmo-instance/evals/results
append-pipeline-event|event-log|C|C/pmo-instance/evals/results
append-pipeline-event|event-log|K|K/pmo-instance/evals/results
append-pipeline-event|event-log|P|H/Claude/pmo-instance/evals/results
append-pipeline-event|event-log|E T|E
append-pipeline-event|event-log|W C|W/pmo-instance/evals/results
query-pipeline-event|event-log|-|H/Claude/pmo-instance/evals/results
query-pipeline-event|event-log|E|E
query-pipeline-event|event-log|T|T
query-pipeline-event|event-log|W|W/pmo-instance/evals/results
query-pipeline-event|event-log|C|C/pmo-instance/evals/results
query-pipeline-event|event-log|K|K/pmo-instance/evals/results
query-pipeline-event|event-log|P|H/Claude/pmo-instance/evals/results
query-pipeline-event|event-log|E T|E
query-pipeline-event|event-log|W C|W/pmo-instance/evals/results
produce-learnings-register|registers|-|H/Claude/pmo-instance/releases/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md
produce-learnings-register|registers|P|P/releases/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md
produce-learnings-register|registers|C|C/pmo-instance/releases/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md
produce-learnings-register|registers|W|H/Claude/pmo-instance/releases/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md
produce-learnings-register|registers|K|H/Claude/pmo-instance/releases/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md
produce-learnings-register|registers|HSP|H/Claude/pmo-instance/releases/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md
produce-learnings-register|registers|P V|P/releases/registers/_unversioned/not-a-version_RELEASE_LEARNINGS_REGISTER.md
rollup-attribution|release-runs|-|H/Claude/pmo-instance/hub-state
rollup-attribution|release-runs|X|X
rollup-attribution|release-runs|T|T
rollup-attribution|release-runs|C|C/pmo-instance/hub-state
rollup-attribution|release-runs|K|K/pmo-instance/hub-state
rollup-attribution|release-runs|P|H/Claude/pmo-instance/hub-state
rollup-attribution|release-runs|W|H/Claude/pmo-instance/hub-state
rollup-attribution|release-runs|HSP|H/Claude/pmo-instance/hub-state
rollup-attribution|release-runs|X T|X
rollup-attribution|release-runs|C K|C/pmo-instance/hub-state
rollup-attribution|event-log|-|H/Claude/pmo-instance/evals/results/pipeline-event-log.md
rollup-attribution|event-log|L|L
rollup-attribution|event-log|T|T/pipeline-event-log.md
rollup-attribution|event-log|C|C/pmo-instance/evals/results/pipeline-event-log.md
rollup-attribution|event-log|K|K/pmo-instance/evals/results/pipeline-event-log.md
rollup-attribution|event-log|E|H/Claude/pmo-instance/evals/results/pipeline-event-log.md
rollup-attribution|event-log|P|H/Claude/pmo-instance/evals/results/pipeline-event-log.md
rollup-attribution|event-log|W|H/Claude/pmo-instance/evals/results/pipeline-event-log.md
rollup-attribution|event-log|L T|L'

# Functional cases. Each plants its fixtures, runs the real tool from a tree, and prints a
# token stable across runs (the fixture root and the nonce normalized away).
c8_clean_env() { # the assignments every functional run starts from
  # shellcheck disable=SC2086
  unset ${C8_UNSET}
  export RELEASE_LOG_FILE="${C8}/fixtures/RELEASE_LOG.md"
  : > "${C8CFG}"
}
c8_consumer() { # <tree> <tool> — cycle-time's iso line, DORA's deployment frequency, or the synthesis source-event count
  local f out raw rc=0
  f="$(c8_tool "$1" "$2")"
  case "$2" in
    compute-cycle-time) out="$(/bin/bash "${f}" --version fx-rel --iso 2>"${C8}/.cserr")" || rc=$?; raw="${out}" ;;
    compute-dora-metrics) out="$(/bin/bash "${f}" --window-occasions 10 --json 2>"${C8}/.cserr")" || rc=$?; raw="${out}"
      if [ "${rc}" = 0 ]; then out="df=$(printf '%s' "${out}" | jq -r '.deployment_frequency.value')"; fi ;;
    synthesize-release-learnings) out="$(/bin/bash "${f}" --mode per-release --version fx-rel 2>"${C8}/.cserr")" || rc=$?; raw="${out}"
      if [ "${rc}" = 0 ]; then out="$(printf '%s\n' "${out}" | awk 'index($0, "**Source events:** ") == 1 { print "source-events=" $3 }')"; fi ;;
  esac
  if [ "${rc}" != 0 ]; then out="rc=${rc}"; fi
  # The dump (C8_HASH=1) also compares the whole stdout, hashed after c8_cnorm, and whether
  # stderr stayed silent — the dump contract's out-sha256, beyond the token the suite pins.
  if [ "${C8_HASH:-0}" = 1 ]; then
    printf '%s' "${raw}" > "${C8}/.cout"
    out="${out} out-sha256=$(c8_norm "${raw}" | c8_cnorm | c8_sha) stderr=$([ -s "${C8}/.cserr" ] && echo non-empty || echo empty)"
  fi
  printf '%s\n' "${out}"
}
# c8_cnorm — the consumers' wall-clock fields, read from their code: DORA's window_ending
# (its run time; the occasions window reads no other clock) and synthesis's Synthesized-at
# stamp. Cycle-time prints no clock.
c8_cnorm() { sed -E -e 's/"window_ending": "[^"]*"/"window_ending": "<NOW>"/' -e 's/^(\*\*Synthesized at:\*\* ).*/\1<NOW>/'; }
# c8_consumer_case <tree> <tool> <rung: default|E|W> [<plant>] — the consumer fixture planted
# ONLY at <plant>'s folder (default: the rung's own), the tool run under <rung>'s setting.
c8_consumer_case() {
  local tree="$1" tool="$2" rung="$3" plant="${4:-$3}" dir=""
  c8_reset "${HOME}/Claude"; c8_reset "$(c8_val E)"; c8_reset "$(c8_val W)"
  case "${plant}" in
    default) dir="${HOME}/Claude/pmo-instance/evals/results" ;;
    E) dir="$(c8_val E)" ;;
    W) dir="$(c8_val W)/pmo-instance/evals/results" ;;
  esac
  mkdir -p "${dir}" && cp "${C8}/fixtures/consumer-log.md" "${dir}/pipeline-event-log.md"
  (
    c8_clean_env
    case "${rung}" in E) export EVALS_RESULTS_PATH="$(c8_val E)" ;; W) export WORKSPACE_ROOT="$(c8_val W)" ;; esac
    c8_consumer "${tree}" "${tool}"
  )
}
c8_closeout_case() { # <tree> — --check-paths: its rc, and the hash of its stderr, where check_paths() writes (FM-6)
  local err rc=0
  c8_reset "${HOME}/Claude"
  err="$( ( c8_clean_env; /bin/bash "$(c8_tool "$1" automated-closeout)" --check-paths ) 2>&1 >/dev/null )" || rc=$?
  printf 'rc=%s stderr=%s\n' "${rc}" "$(c8_norm "${err}" | c8_sha)"
}
c8_integrity_case() { # <tree> — the committed hub-state tree and log at the default-tier roots
  local out rc=0 hub="${HOME}/Claude/pmo-instance/hub-state" ev="${HOME}/Claude/pmo-instance/evals/results"
  c8_reset "${HOME}/Claude"; mkdir -p "${hub}" "${ev}"
  cp -R "${C8_EVREC_SRC}/hub-state-tree/." "${hub}/" && cp "${C8_EVREC_SRC}/log-m4.md" "${ev}/pipeline-event-log.md"
  out="$( c8_clean_env; /bin/bash "$(c8_tool "$1" check-event-record-integrity)" --surface=both --since 2020-01-01T00:00:00Z --format=json 2>/dev/null )" || rc=$?
  printf 'rc=%s out=%s\n' "${rc}" "$(c8_norm "${out}" | c8_sha)"
}
c8_register_case() { # <tree> — a dry-run render seeded by the fixture triple
  local out rc=0 s=unseeded
  c8_reset "${HOME}/Claude"
  out="$( c8_clean_env; /bin/bash "$(c8_tool "$1" produce-learnings-register)" v0.00 --triple-file "${C8}/fixtures/triple.md" --close-date 2026-01-15 2>/dev/null )" || rc=$?
  case "${out}" in *"S-8021-${NONCE}"*) s=seeded ;; esac
  printf 'rc=%s %s out=%s\n' "${rc}" "${s}" "$(c8_norm "${out}" | c8_sha)"
}
# c8_rollup_case <tree> <default|override> [<hub-dir> <log-file>] — --emit over the fixture
# store copy, with the rollup fixtures either planted at the given (default: default-tier)
# roots or named through the two FINOPS_* overrides. The projection is the rollup self-test's
# own normalization; it excludes `meta`, so the generator-version delta is not seen here (FM-6).
c8_rollup_case() {
  local tree="$1" how="$2" hub="${3:-${HOME}/Claude/pmo-instance/hub-state}" log="${4:-${HOME}/Claude/pmo-instance/evals/results/pipeline-event-log.md}"
  local st="${C8}/rstore-$2" rc=0 proj lin
  c8_reset "${st}"; cp "${C8}/fixtures/usage.jsonl" "${st}/usage.jsonl"
  if [ "${how}" = default ]; then
    mkdir -p "${hub}" "${log%/*}" && cp -R "${C8_ROLLUP_SRC}/hub-state/." "${hub}/" && cp "${C8_ROLLUP_SRC}/pipeline-event-log.md" "${log}"
  fi
  ( c8_clean_env; export STORE="${st}"
    if [ "${how}" = override ]; then export FINOPS_HUB_STATE_DIR="${C8_ROLLUP_SRC}/hub-state" FINOPS_PIPELINE_EVENT_LOG="${C8_ROLLUP_SRC}/pipeline-event-log.md"; fi
    if [ -n "${C8_CWR:-}" ]; then export CLAUDE_WORKSPACE_ROOT="${C8_CWR}"; fi
    if [ -n "${C8_SWITCH:-}" ]; then printf 'governed_homes = "%s"\n' "${C8_SWITCH}" > "${C8CFG}"; fi
    /bin/bash "$(c8_tool "${tree}" rollup-attribution)" --emit >/dev/null 2>&1 ) || rc=$?
  proj="$(c8_norm "$(jq -c 'select(.record=="rollup" or .record=="coverage") | del(.rolled_up_utc)' "${st}/usage.jsonl" 2>/dev/null)" | c8_sha)"
  lin="$(jq -s '[.[] | select(.record=="rollup" and .attribution_tier=="hub-state-lineage")] | length' "${st}/usage.jsonl" 2>/dev/null)"
  printf 'rc=%s lineage=%s projection=%s\n' "${rc}" "${lin:-?}" "${proj}"
}

c8_dump() { # <src-tree> [--perturb] — every CIAC-1 row and functional case, one TSV line each
  local t="${C8}/trees/dump" tool surf toks want
  c8_reset "${t}" || return 1   # a fixed name, so a base dump and a head dump name the same tree
  c8_tree "$1" "${t}" "${2:-}" >/dev/null || { printf 'ciac1-dump: the tools could not be copied from %s\n' "$1" >&2; return 1; }
  while IFS='|' read -r tool surf toks want; do
    [ -n "${tool}" ] || continue
    printf '%s\t%s:%s\t%s\n' "${tool}" "${surf}" "${toks}" "$(c8_norm "$(c8_row "${t}" "${tool}" "${surf}" "${toks}")")"
  done <<EOF
${C8_ROWS}
EOF
  printf 'automated-closeout\tfunctional:--check-paths\t%s\n' "$(c8_closeout_case "${t}")"
  printf 'check-event-record-integrity\tfunctional:--surface=both\t%s\n' "$(c8_integrity_case "${t}")"
  printf 'produce-learnings-register\tfunctional:render\t%s\n' "$(c8_register_case "${t}")"
  printf 'rollup-attribution\tfunctional:--emit default\t%s\n' "$(c8_rollup_case "${t}" default)"
  printf 'rollup-attribution\tfunctional:--emit override\t%s\n' "$(c8_rollup_case "${t}" override)"
  for tool in compute-cycle-time compute-dora-metrics synthesize-release-learnings; do
    for surf in default E W; do
      printf '%s\tfunctional:%s\t%s\n' "${tool}" "${surf}" "$(C8_HASH=1 c8_consumer_case "${t}" "${tool}" "${surf}")"
    done
    printf '%s\tfunctional:E with the log at the default\t%s\n' "${tool}" "$(C8_HASH=1 c8_consumer_case "${t}" "${tool}" E default)"
  done
  : > "${C8CFG}"
}

# c8_follow <src-tree> [plant] — FOLLOWS or SPELLS per routed surface: the default-tier value
# on a copy against the same copy with the resolver's leaves perturbed. A surface the tool
# spells itself does not move (SPELLS). With "plant", both copies of the register script
# spell their register folder inline first: the arm's own control.
C8_FOLLOW_SURFACES="automated-closeout:release-runs check-event-record-integrity:release-runs check-event-record-integrity:event-log produce-learnings-register:registers rollup-attribution:release-runs rollup-attribution:event-log append-pipeline-event:event-log query-pipeline-event:event-log"
c8_follow() {
  local p q spec tool surf a b reg
  p="$(mktemp -d "${C8}/trees/follow.XXXXXX")"; q="$(mktemp -d "${C8}/trees/follow.XXXXXX")"
  c8_tree "$1" "${p}" >/dev/null && c8_tree "$1" "${q}" --perturb >/dev/null || { printf 'ciac2-follow: the tools could not be copied from %s\n' "$1" >&2; return 1; }
  if [ "${2:-}" = plant ]; then
    for reg in "${p}" "${q}"; do
      reg="$(c8_tool "${reg}" produce-learnings-register)"
      sed 's#dir="$(pmo_working_state_path registers --repo "$REPO_ROOT")" || return 1#dir="$(pmo_instance_path)/releases/registers"#' \
        "${reg}" > "${reg}.p" && mv "${reg}.p" "${reg}"
    done
  fi
  for spec in ${C8_FOLLOW_SURFACES}; do
    tool="${spec%%:*}"; surf="${spec#*:}"
    a="$(c8_row "${p}" "${tool}" "${surf}" -)"; b="$(c8_row "${q}" "${tool}" "${surf}" -)"
    if [ "${a}" = "${b}" ]; then printf 'SPELLS\t%s\n' "${spec}"; else printf 'FOLLOWS\t%s\n' "${spec}"; fi
  done
  for tool in compute-cycle-time compute-dora-metrics synthesize-release-learnings; do
    a="$(c8_consumer_case "${p}" "${tool}" default)"; b="$(c8_consumer_case "${q}" "${tool}" default)"
    if [ "${a}" = "${b}" ]; then printf 'SPELLS\t%s:event-log\n' "${tool}"; else printf 'FOLLOWS\t%s:event-log\n' "${tool}"; fi
  done
  : > "${C8CFG}"
}

case "${1:-}" in
  --ciac1-dump)
    [ -d "${2:-}" ] || { printf 'usage: %s --ciac1-dump <tree> [--perturb]\n' "$0" >&2; exit 2; }
    c8_dump "$2" "${3:-}"; exit $? ;;
  --ciac2-follow)
    [ -d "${2:-}" ] || { printf 'usage: %s --ciac2-follow <tree>\n' "$0" >&2; exit 2; }
    c8_follow "$2"; exit $? ;;
esac

printf '\nCase 1: the no-arg resolver honours CLAUDE_WORKSPACE_ROOT, then falls back to HOME\n'
CLAUDE_WORKSPACE_ROOT="/tmp/ws-alpha"
got="$(pmo_instance_path)"
[ "${got}" = "/tmp/ws-alpha/pmo-instance" ] \
  && report "1a: pmo_instance_path builds from CLAUDE_WORKSPACE_ROOT" 1 \
  || report "1a: pmo_instance_path builds from CLAUDE_WORKSPACE_ROOT" 0 "got ${got}"
unset CLAUDE_WORKSPACE_ROOT
got="$(pmo_instance_path)"
[ "${got}" = "${HOME}/Claude/pmo-instance" ] \
  && report "1b: with no CLAUDE_WORKSPACE_ROOT it falls back to the HOME-based default" 1 \
  || report "1b: with no CLAUDE_WORKSPACE_ROOT it falls back to the HOME-based default" 0 "got ${got}"

printf '\nCase 2: PMO_INSTANCE_PATH is a direct-path override and outranks every base\n'
PMO_INSTANCE_PATH="/tmp/explicit-instance"
CLAUDE_WORKSPACE_ROOT="/tmp/ws-alpha"
got="$(pmo_instance_path)"
[ "${got}" = "/tmp/explicit-instance" ] \
  && report "2a: PMO_INSTANCE_PATH outranks CLAUDE_WORKSPACE_ROOT in the no-arg form" 1 \
  || report "2a: PMO_INSTANCE_PATH outranks CLAUDE_WORKSPACE_ROOT in the no-arg form" 0 "got ${got}"
got="$(pmo_instance_path_for /tmp/ws-beta)"
[ "${got}" = "/tmp/explicit-instance" ] \
  && report "2b: PMO_INSTANCE_PATH outranks an EXPLICIT base in the arg form" 1 \
  || report "2b: PMO_INSTANCE_PATH outranks an EXPLICIT base in the arg form" 0 "got ${got}"
unset PMO_INSTANCE_PATH

printf '\nCase 3: the two forms DIVERGE, which is the whole reason to pick one deliberately\n'
# Same ambient environment, two call shapes, two different answers. A caller holding an
# explicit root that reaches for the no-arg form silently gets the ambient base instead --
# no error, no warning, just the wrong directory.
CLAUDE_WORKSPACE_ROOT="/tmp/ws-ambient"
noarg="$(pmo_instance_path)"
witharg="$(pmo_instance_path_for /tmp/ws-explicit)"
if [ "${noarg}" = "/tmp/ws-ambient/pmo-instance" ] \
   && [ "${witharg}" = "/tmp/ws-explicit/pmo-instance" ] \
   && [ "${noarg}" != "${witharg}" ]; then
  report "3a: under one environment the two forms resolve to DIFFERENT directories" 1
else
  report "3a: under one environment the two forms resolve to DIFFERENT directories" 0 \
    "no-arg=${noarg} arg-form=${witharg}"
fi
# Specificity: the divergence is caused by the base, not by the leaf. Hand the arg form the
# same base the ambient environment supplies and the two must agree exactly -- otherwise the
# arm above would pass for some unrelated reason.
same="$(pmo_instance_path_for /tmp/ws-ambient)"
[ "${same}" = "${noarg}" ] \
  && report "3b-specificity: handed the SAME base, the two forms agree exactly" 1 \
  || report "3b-specificity: handed the SAME base, the two forms agree exactly" 0 \
     "no-arg=${noarg} arg-form=${same}"

printf '\nCase 4: pmo_operations_path_for has NO env tier, and that asymmetry is deliberate\n'
# This is the arm most worth having. The absence of a PMO_OPERATIONS_PATH override reads as
# an oversight next to pmo_instance_path_for, and "fixing" the symmetry would mint a new
# variable that ADR-032 forbids. Pin the current contract so that change has to be a
# deliberate, visible one rather than a tidy-up.
PMO_INSTANCE_PATH="/tmp/explicit-instance"
ops="$(pmo_operations_path_for /tmp/ws-gamma)"
[ "${ops}" = "/tmp/ws-gamma/projects" ] \
  && report "4a: the operations resolver ignores PMO_INSTANCE_PATH entirely" 1 \
  || report "4a: the operations resolver ignores PMO_INSTANCE_PATH entirely" 0 "got ${ops}"
unset PMO_INSTANCE_PATH
CLAUDE_WORKSPACE_ROOT="/tmp/ws-ambient"
ops="$(pmo_operations_path_for /tmp/ws-gamma)"
[ "${ops}" = "/tmp/ws-gamma/projects" ] \
  && report "4b: it also ignores CLAUDE_WORKSPACE_ROOT and uses only its argument" 1 \
  || report "4b: it also ignores CLAUDE_WORKSPACE_ROOT and uses only its argument" 0 "got ${ops}"

printf '\nCase 5: the needle and roster paths hang off the instance path, override included\n'
unset CLAUDE_WORKSPACE_ROOT
PMO_INSTANCE_PATH="/tmp/explicit-instance"
needles="$(pmo_localized_needles)"
roster="$(pmo_people_roster)"
[ "${needles}" = "/tmp/explicit-instance/localized-context-needles.txt" ] \
  && report "5a: the needle file resolves under the instance path" 1 \
  || report "5a: the needle file resolves under the instance path" 0 "got ${needles}"
[ "${roster}" = "/tmp/explicit-instance/people-roster.yaml" ] \
  && report "5b: the roster file resolves under the instance path" 1 \
  || report "5b: the roster file resolves under the instance path" 0 "got ${roster}"
PMO_LOCALIZED_NEEDLES="/tmp/needles-elsewhere.txt"
needles="$(pmo_localized_needles)"
[ "${needles}" = "/tmp/needles-elsewhere.txt" ] \
  && report "5c: PMO_LOCALIZED_NEEDLES overrides the derived location" 1 \
  || report "5c: PMO_LOCALIZED_NEEDLES overrides the derived location" 0 "got ${needles}"
unset PMO_LOCALIZED_NEEDLES PMO_INSTANCE_PATH

printf '\nCase 6: the NEEDLE-BEARING resolvers land OUTSIDE the repository tree\n'
# This is the invariant the operator-instance directory exists to protect, and it is
# narrower than "no operator-instance path is in-repo" on purpose. That broader claim is
# FALSE BY DESIGN: <OPERATOR_INSTANCE_ROADMAPS_PATH> and <OPERATOR_INSTANCE_ANALYSIS_PATH>
# both default to in-repo homes (folder + README tracked, contents git-ignored), and the
# working-state telemetry folder (Case 8) defaults to a subfolder of a third, so a test
# asserting it would fail on 3 of the codified tokens while the platform behaved
# correctly.  # depersonalization-token: allow — naming two codified tokens in an explanatory comment
#
# What actually must never be reachable by a git operation is the pair of files the PII
# detectors load at runtime: localized-context-needles.txt and people-roster.yaml. The
# .gitignore states the reason directly — hardcoding those values would make the detector
# itself a leak. A git-ignored in-repo home would protect them only while .gitignore stays
# correct and every tool honours it; a sibling directory outside the tree is unreachable by
# any git operation at all.
unset PMO_INSTANCE_PATH PMO_LOCALIZED_NEEDLES PMO_PEOPLE_ROSTER 2>/dev/null || true
CLAUDE_WORKSPACE_ROOT="/tmp/ws-outoftree"
needles="$(pmo_localized_needles)"
roster="$(pmo_people_roster)"
# REPO_ROOT is this checkout. The assertion is a prefix test against it, so it holds for a
# worktree, a sandboxed install, and a clone under any directory name.
case "${needles}" in
  "${REPO_ROOT}"/*) report "6a: the needle file resolves OUTSIDE the repository tree" 0 \
                      "resolved INSIDE the repo: ${needles}" ;;
  *)                report "6a: the needle file resolves OUTSIDE the repository tree" 1 ;;
esac
case "${roster}" in
  "${REPO_ROOT}"/*) report "6b: the people roster resolves OUTSIDE the repository tree" 0 \
                      "resolved INSIDE the repo: ${roster}" ;;
  *)                report "6b: the people roster resolves OUTSIDE the repository tree" 1 ;;
esac
# SENSITIVITY. Both arms above are "does NOT start with the repo root" — a shape that
# passes for free if the prefix test is broken, if REPO_ROOT is empty, or if the resolver
# returns nothing at all. So point the resolver INTO the repo deliberately and require the
# same test to catch it. Without this arm 6a/6b prove nothing.
PMO_INSTANCE_PATH="${REPO_ROOT}/pmo-instance"
inside="$(pmo_localized_needles)"
case "${inside}" in
  "${REPO_ROOT}"/*) report "6c-sensitivity: the same test CATCHES an in-repo resolution" 1 ;;
  *)                report "6c-sensitivity: the same test CATCHES an in-repo resolution" 0 \
                      "the in-repo probe was not detected: ${inside}" ;;
esac
# ...and the resolvers must have returned a real path, not an empty string that would
# satisfy every arm above vacuously.
[ -n "${needles}" ] && [ -n "${roster}" ] && [ "${needles}" != "${roster}" ] \
  && report "6d: both resolvers returned distinct non-empty paths (arms above are not vacuous)" 1 \
  || report "6d: both resolvers returned distinct non-empty paths (arms above are not vacuous)" 0 \
     "needles=${needles} roster=${roster}"
unset PMO_INSTANCE_PATH CLAUDE_WORKSPACE_ROOT 2>/dev/null || true

printf '\nCase 7: the skill-editor exemption list has one resolver pair, at the instance tier\n'
# Literal pins, per this file's doctrine: each arm compares a resolved value with the path
# it must be, never with another resolver's answer. 7e is the row invariant — the target
# the manifest row resolves to (the path the installer seeds and update.sh regenerates) is
# the path every reader resolves. The row's tier is read from the manifest, not assumed,
# so re-tiering the row turns 7e red.
EXEMPT_AT_WS="/ws/pmo-instance/skill-editor-exemption-list.txt"
# pin <name> <got> <want> [<detail>] — one arm: a resolved value against its literal.
pin() {
  if [ "$2" = "$3" ]; then report "$1" 1; else report "$1" 0 "${4:-got $2}"; fi
}
pin "7a: the explicit-root form lands under the given workspace root" \
  "$(pmo_skill_editor_exemption_list_for /ws)" "${EXEMPT_AT_WS}"
PMO_INSTANCE_PATH="/tmp/explicit-instance"
pin "7b: PMO_INSTANCE_PATH relocates it, as it relocates every instance file" \
  "$(pmo_skill_editor_exemption_list_for /ws)" "/tmp/explicit-instance/skill-editor-exemption-list.txt"
unset PMO_INSTANCE_PATH
CLAUDE_WORKSPACE_ROOT="/cw"
pin "7c: the no-argument form builds from CLAUDE_WORKSPACE_ROOT" \
  "$(pmo_skill_editor_exemption_list)" "/cw/pmo-instance/skill-editor-exemption-list.txt"
unset CLAUDE_WORKSPACE_ROOT
hook_read="$(pmo_hook_read_instance_files_for /ws)"
hook_read_n=0
while IFS= read -r _l; do
  if [ -n "${_l}" ]; then hook_read_n=$((hook_read_n + 1)); fi
done <<EOF
${hook_read}
EOF
pin "7d: the hook-read instance set is exactly the exemption list, one line" \
  "${hook_read_n}:${hook_read}" "1:${EXEMPT_AT_WS}" "lines=${hook_read_n} value=${hook_read}"
# row_target_for <workspace-root> — the manifest row's resolved target. A function whose
# body is a subshell, called through $( ): bash 3.2 mis-reads a case arm's closing
# parenthesis written directly inside $( ), and this file runs under bash 3.2 in CI.
row_target_for() {
  (
    unset PMO_INSTANCE_PATH CLAUDE_WORKSPACE_ROOT
    # shellcheck source=/dev/null
    . "${REPO_ROOT}/core/deploy/lib-composition.sh" >/dev/null 2>&1 || exit 0
    lib_compose_source_manifest "${REPO_ROOT}" >/dev/null 2>&1 || exit 0
    for entry in "${COMPOSITION_SURFACE_FILES[@]}"; do
      lib_compose_parse_entry "${entry}"
      case "${LIB_COMPOSE_ENTRY_SRC}" in
        */skill-editor-exemption-list.txt)
          lib_compose_resolve_target skill-editor-exemption-list.txt "${LIB_COMPOSE_ENTRY_TIER}" "$1"
          exit 0 ;;
      esac
    done
  )
}
row_target="$(row_target_for /ws)"
pin "7e: the manifest row resolves to the same path the readers resolve (the row invariant)" \
  "${row_target}" "${EXEMPT_AT_WS}" "row resolves to '${row_target}'"

printf '\nCase 8: the working-state telemetry folder resolves to the main checkout, override first\n'
# Literal pins, per this file's doctrine. The resolver's operator.toml tier reads the
# config under $HOME, so every arm runs in a subshell with HOME pointed at a sandbox:
# an empty one for the default, a seeded one for the override. Without the redirect an
# arm would read the live operator config and could pass or fail for a reason that has
# nothing to do with the resolver. 8a is also the arm that fails if the folder is ever
# rooted under the instance container instead of the main checkout.
TEL_SBX="${FX}/case8"; mkdir -p "${TEL_SBX}"   # under the file-level sandbox; its one EXIT trap removes it
mkdir -p "${TEL_SBX}/empty" "${TEL_SBX}/seeded/.config/pmo-platform"
printf '[paths]\noperator_instance_working_state_telemetry_path = "/elsewhere/telemetry"\n' \
  > "${TEL_SBX}/seeded/.config/pmo-platform/operator.toml"
TEL_AT_WS="/ws/pmo-platform/local-state/telemetry"
pin "8a: with no override it resolves under the given root's main checkout" \
  "$( unset PMO_INSTANCE_PATH CLAUDE_WORKSPACE_ROOT; HOME="${TEL_SBX}/empty"
      pmo_telemetry_path_for /ws )" "${TEL_AT_WS}"
pin "8b: the operator.toml override key wins over the default" \
  "$( unset PMO_INSTANCE_PATH CLAUDE_WORKSPACE_ROOT; HOME="${TEL_SBX}/seeded"
      pmo_telemetry_path_for /ws )" "/elsewhere/telemetry"
pin "8c: PMO_INSTANCE_PATH does not relocate it (the folder is not under the instance container)" \
  "$( unset CLAUDE_WORKSPACE_ROOT; HOME="${TEL_SBX}/empty"; PMO_INSTANCE_PATH="/tmp/explicit-instance"
      pmo_telemetry_path_for /ws )" "${TEL_AT_WS}"
pin "8d: an ambient CLAUDE_WORKSPACE_ROOT does not displace the argument" \
  "$( unset PMO_INSTANCE_PATH; HOME="${TEL_SBX}/empty"; CLAUDE_WORKSPACE_ROOT="/cw"
      pmo_telemetry_path_for /ws )" "${TEL_AT_WS}"

printf '\nCase 9: the analysis workspace resolves to the main checkout, override first\n'
# Same sandboxing as Case 8, under Case 8's sandbox so its one EXIT trap removes both (a
# second trap would replace the first). 9c is the control: the override key moves the
# analysis home and nothing else, so the instance base read under the same seeded HOME
# stays where it was.
ANA_SBX="${TEL_SBX}/analysis-case"
mkdir -p "${ANA_SBX}/empty" "${ANA_SBX}/seeded/.config/pmo-platform"
printf '[paths]\noperator_instance_analysis_path = "/elsewhere/analysis"\n' \
  > "${ANA_SBX}/seeded/.config/pmo-platform/operator.toml"
ANA_AT_WS="/ws/pmo-platform/analysis"
pin "9a: with no override it resolves under the given root's main checkout" \
  "$( unset PMO_INSTANCE_PATH CLAUDE_WORKSPACE_ROOT; HOME="${ANA_SBX}/empty"
      pmo_analysis_path_for /ws )" "${ANA_AT_WS}"
pin "9b: the operator.toml override key wins over the default" \
  "$( unset PMO_INSTANCE_PATH CLAUDE_WORKSPACE_ROOT; HOME="${ANA_SBX}/seeded"
      pmo_analysis_path_for /ws )" "/elsewhere/analysis"
pin "9c: control — the same override leaves the instance base unmoved" \
  "$( unset PMO_INSTANCE_PATH CLAUDE_WORKSPACE_ROOT; HOME="${ANA_SBX}/seeded"
      pmo_instance_path_for /ws )" "/ws/pmo-instance"
pin "9d: neither PMO_INSTANCE_PATH nor an ambient CLAUDE_WORKSPACE_ROOT moves it" \
  "$( HOME="${ANA_SBX}/empty"; PMO_INSTANCE_PATH="/tmp/explicit-instance"; CLAUDE_WORKSPACE_ROOT="/cw"
      pmo_analysis_path_for /ws )" "${ANA_AT_WS}"

# =====================================================================================
# The class resolvers (#8020) — every arm below runs inside the file-level sandbox. Each
# row compares a resolved value with a literal, every path is physical, and every value
# a row resolves is appended to the containment ledger (8020-AC8).
# =====================================================================================
W="${FX}/ws"; H="${HOME}"; W1="${W}/widget/.claude/worktrees/w1"
CFG="${PMO_PLATFORM_CONFIG_ROOT}/operator.toml"
: > "${FX}/ledger"
cfg() { printf '%s\n' "$@" > "${CFG}"; }        # the fixture config root's operator.toml (also HOME's)
cfg_clear() { : > "${CFG}"; }
# run_r <cmd...> -> OUT, RC, ERR. With RUN_B set, the call runs bounded instead (run_b).
run_r() {
  if [ -n "${RUN_B:-}" ]; then run_b "${RUN_B}" "$@"; return 0; fi
  OUT="$("$@" 2>"${FX}/.err")"; RC=$?; ERR="$(cat "${FX}/.err")"
}
# run_b <cwd> [NAME=value ...] <fn> [args...] -> OUT, RC, ERR — the resolver function in a
# child bash that sources the library, run from <cwd> (which must lie under the fixture
# root) with the leading assignments exported, under a watchdog of RUN_B_TICKS tenths of a
# second (default 100). A call that never returns fails its row with RC "stopped" rather
# than hanging the suite.
run_b() {
  local cwd="$1" pid n=0; shift
  case "${cwd}" in "${FX}"/*) ;; *) OUT=""; RC=refused; ERR="run_b: ${cwd} is outside the fixture root"; return 0 ;; esac
  (
    cd "${cwd}" || exit 96
    while [ $# -gt 0 ]; do case "$1" in [A-Z_]*=*) export "$1"; shift ;; *) break ;; esac; done
    exec "${BASH32}" -c '. "$1"; shift; "$@"' _ "${LIB}" "$@"
  ) > "${FX}/.bout" 2>"${FX}/.err" &
  pid=$!
  while kill -0 "${pid}" 2>/dev/null; do
    if [ "${n}" -ge "${RUN_B_TICKS:-100}" ]; then
      kill -9 "${pid}" 2>/dev/null; wait "${pid}" 2>/dev/null
      RC=stopped; OUT="$(cat "${FX}/.bout")"; ERR="$(cat "${FX}/.err")"; return 0
    fi
    sleep 0.1; n=$((n + 1))
  done
  RC=0; wait "${pid}" || RC=$?
  OUT="$(cat "${FX}/.bout")"; ERR="$(cat "${FX}/.err")"
}
MODE=report; MISS=0
# chk <label> <want-rc> <want-out> <cmd...>
chk() {
  local label="$1" wrc="$2" wout="$3"; shift 3
  run_r "$@"
  if [ "${MODE}" = count ]; then
    if [ "${RC}" != "${wrc}" ] || [ "${OUT}" != "${wout}" ]; then MISS=$((MISS + 1)); fi
    return 0
  fi
  if [ "${RC}" = "${wrc}" ] && [ "${OUT}" = "${wout}" ]; then report "${label}" 1
  else report "${label}" 0 "rc=${RC} (want ${wrc}) out='${OUT}' (want '${wout}') err='${ERR}'"; fi
  # Every resolved PATH goes to the ledger; the on/off verdict of pmo_governed_homes_for is not a path.
  case "${RC}:${OUT}" in 0:on|0:off|0:) ;; 0:*) printf '%s\n' "${OUT}" >> "${FX}/ledger" ;; esac
}
# chk_fail <label> <want-rc> <stderr-substring or ""> <cmd...> — the failure contract:
# the code, stdout empty, exactly one stderr line beginning "lib-instance-path: ".
chk_fail() {
  local label="$1" wrc="$2" sub="$3" ok=1 nl; shift 3
  run_r "$@"
  nl="$(printf '%s' "${ERR}" | awk 'END{print NR}')"
  [ "${RC}" = "${wrc}" ] || ok=0
  [ -z "${OUT}" ] || ok=0
  [ "${nl}" = 1 ] || ok=0
  case "${ERR}" in "lib-instance-path: "*) ;; *) ok=0 ;; esac
  if [ -n "${sub}" ]; then case "${ERR}" in *"${sub}"*) ;; *) ok=0 ;; esac; fi
  report "${label}" "${ok}" "rc=${RC} (want ${wrc}) out='${OUT}' stderr-lines=${nl} err='${ERR}'"
}

# --- fixture builders: both refuse a path outside $FX ----------------------------------
fx_mkdir() {
  case "$1" in "${FX}"/*) mkdir -p "$1" ;; *) printf 'fx_mkdir: refused %s (outside the fixture)\n' "$1" >&2; return 97 ;; esac
}
fx_git() {
  if [ "${1:-}" = "-C" ]; then
    case "${2:-}" in "${FX}"/*) ;; *) printf 'fx_git: refused -C %s (outside the fixture)\n' "${2:-}" >&2; return 97 ;; esac
  fi
  command git -c core.hooksPath=/dev/null -c init.templateDir= -c commit.gpgsign=false "$@"
}
fx_repo() { # fx_repo <dir> <origin-or-empty> <label> — two plumbing commits on main
  local d="$1" o="$2" t c c2
  fx_mkdir "${d}" || return 1
  fx_git -C "${d}" init -q >/dev/null 2>&1 || return 1
  t="$(fx_git -C "${d}" hash-object -t tree -w /dev/null)" || return 1
  c="$(printf 'root %s %s\n' "$3" "${NONCE}" | fx_git -C "${d}" commit-tree "${t}")" || return 1
  c2="$(printf 'second %s\n' "$3" | fx_git -C "${d}" commit-tree "${t}" -p "${c}")" || return 1
  fx_git -C "${d}" update-ref refs/heads/main "${c2}" || return 1
  fx_git -C "${d}" symbolic-ref HEAD refs/heads/main || return 1
  if [ -n "${o}" ]; then fx_git -C "${d}" remote add origin "${o}" || return 1; fi
}
fx_clone() { # fx_clone <src> <dst> <origin-or-empty> [--depth1]
  case "$2" in "${FX}"/*) ;; *) return 97 ;; esac
  if [ "${4:-}" = "--depth1" ]; then fx_git clone -q --depth 1 "file://$1" "$2" >/dev/null 2>&1 || return 1
  else fx_git clone -q --no-local "$1" "$2" >/dev/null 2>&1 || return 1; fi
  if [ -n "$3" ]; then fx_git -C "$2" remote set-url origin "$3" || return 1
  else fx_git -C "$2" remote remove origin || return 1; fi
}
FXOK=1
fx_repo "${W}/widget" "https://example.invalid/acme/widget.git" widget || FXOK=0
fx_git -C "${W}/widget" worktree add -q --detach "${W1}" >/dev/null 2>&1 || FXOK=0
fx_mkdir "${W}/widget/local-state" && fx_mkdir "${W}/widget/analysis" && fx_mkdir "${W}/widget/data" || FXOK=0
fx_repo "${W}/plain" "https://example.invalid/acme/plain.git" plain || FXOK=0
fx_repo "${W}/bare-widget" "https://example.invalid/acme/bare-widget.git" bare-widget || FXOK=0
fx_repo "${FX}/elsewhere/widget-copy" "git@example.invalid:acme/widget.git" widget-copy || FXOK=0
fx_repo "${FX}/other/widget" "https://example.invalid/acme/other.git" widget-other || FXOK=0
fx_clone "${W}/widget" "${FX}/noorigin/widget" "" || FXOK=0
fx_clone "${W}/widget" "${FX}/forks/widget" "https://example.invalid/someone/widget.git" || FXOK=0
fx_clone "${W}/widget" "${FX}/shallow/widget" "https://example.invalid/third/widget.git" --depth1 || FXOK=0
fx_clone "${W}/widget" "${W}/widget-alt" "https://example.invalid/acme/widget.git" || FXOK=0
fx_mkdir "${FX}/gitfile/x" && printf 'gitdir: /nonexistent\n' > "${FX}/gitfile/.git" || FXOK=0
fx_git init -q --bare "${FX}/bare.git" >/dev/null 2>&1 || FXOK=0
ln -s "${W}/widget/data" "${FX}/link" || FXOK=0
fx_mkdir "${FX}/dangle" && ln -s "${FX}/no-such-target" "${FX}/dangle/.git" || FXOK=0
printf 'payload %s\n' "${NONCE}" > "${W}/widget/local-state/nonce-probe.txt" || FXOK=0
report "fixture: every fixture repository and planted path built inside the fixture root" "${FXOK}"

# =====================================================================================
printf '\n8020-AC1 one resolver per served class\n'
n=0
for f in pmo_working_state_path_for pmo_working_state_path pmo_install_state_path_for pmo_leak_risk_path_for pmo_leak_risk_path; do
  if declare -F "${f}" >/dev/null; then n=$((n + 1)); fi
done
pin "8020-AC1 one resolver per served class: the five class-resolver functions are defined" "${n}" "5"
cfg_clear
chk "8020-AC1 one resolver per served class: the run-class argument is accepted" 0 "${H}/Claude/pmo-instance/hub-state" \
  pmo_working_state_path release-runs --run-class working-state
chk "8020-AC1 one resolver per served class: the Operator PMO content resolver answers as before" 0 "${W}/projects" pmo_operations_path_for "${W}"
chk "8020-AC1 one resolver per served class: the ambient inbox resolver answers as before" 0 "${W}/pmo-instance/inbox" pmo_inbox_path_for "${W}"
chk "8020-AC1 one resolver per served class: the ambient intake resolver answers as before" 0 "${W}/pmo-instance/ambient-intake" pmo_ambient_intake_path_for "${W}"
chk "8020-AC1 one resolver per served class: the external-sync resolver answers as before" 0 "${W}/pmo-instance/external-sync" pmo_external_sync_path_for "${W}"

# =====================================================================================
printf '\n8020-AC2 switch unset — every member, every resolver-level rung, against a literal\n'
cfg_clear
ac2_release_runs() {
  cfg_clear
  chk "8020-AC2 switch unset: release-runs _for default" 0 "${W}/pmo-instance/hub-state" pmo_working_state_path_for "${W}" release-runs
  cfg "operator_instance_hub_state_path = \"${FX}/T\""
  chk "8020-AC2 switch unset: release-runs _for toml" 0 "${FX}/T" pmo_working_state_path_for "${W}" release-runs
  PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: release-runs _for toml beats PMO_INSTANCE_PATH" 0 "${FX}/T" pmo_working_state_path_for "${W}" release-runs
  cfg_clear
  PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: release-runs _for PMO_INSTANCE_PATH" 0 "${FX}/p/hub-state" pmo_working_state_path_for "${W}" release-runs
  CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "8020-AC2 switch unset: release-runs _for ignores an ambient CLAUDE_WORKSPACE_ROOT" 0 "${W}/pmo-instance/hub-state" pmo_working_state_path_for "${W}" release-runs
  chk "8020-AC2 switch unset: release-runs no-argument default" 0 "${H}/Claude/pmo-instance/hub-state" pmo_working_state_path release-runs
  CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "8020-AC2 switch unset: release-runs no-argument CLAUDE_WORKSPACE_ROOT" 0 "${FX}/c/pmo-instance/hub-state" pmo_working_state_path release-runs
  PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: release-runs no-argument PMO_INSTANCE_PATH" 0 "${FX}/p/hub-state" pmo_working_state_path release-runs
  cfg "operator_instance_hub_state_path = \"${FX}/T\""
  chk "8020-AC2 switch unset: release-runs no-argument toml" 0 "${FX}/T" pmo_working_state_path release-runs
  PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: release-runs no-argument toml beats PMO_INSTANCE_PATH" 0 "${FX}/T" pmo_working_state_path release-runs
  cfg "claude_workspace_root = \"${FX}/tr\""
  WORKSPACE_ROOT="${FX}/wr" chk "8020-AC2 switch unset: release-runs no-argument ignores WORKSPACE_ROOT" 0 "${H}/Claude/pmo-instance/hub-state" pmo_working_state_path release-runs
  chk "8020-AC2 switch unset: release-runs no-argument ignores the toml claude_workspace_root" 0 "${H}/Claude/pmo-instance/hub-state" pmo_working_state_path release-runs
  cfg_clear
}
ac2_release_runs
cfg "operator_instance_hub_state_path = \"${FX}/T\""
chk "8020-AC2 switch unset: release-runs-templates _for default, and the toml hub-state key does NOT apply (S-02)" 0 "${W}/pmo-instance/hub-state" \
  pmo_working_state_path_for "${W}" release-runs-templates
cfg_clear
chk "8020-AC2 switch unset: release-runs-templates _for default" 0 "${W}/pmo-instance/hub-state" pmo_working_state_path_for "${W}" release-runs-templates
PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: release-runs-templates _for PMO_INSTANCE_PATH" 0 "${FX}/p/hub-state" pmo_working_state_path_for "${W}" release-runs-templates
CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "8020-AC2 switch unset: release-runs-templates ignores an ambient CLAUDE_WORKSPACE_ROOT" 0 "${W}/pmo-instance/hub-state" pmo_working_state_path_for "${W}" release-runs-templates
chk_fail "8020-AC2 switch unset: release-runs-templates has no no-argument form" 2 "no no-argument form" pmo_working_state_path release-runs-templates

# event-log — the no-argument form, then the same ten rows through the public name.
ev_rows() { # ev_rows <label-prefix> <fn...>
  local p="$1"; shift
  cfg_clear
  chk "${p} default" 0 "${H}/Claude/pmo-instance/evals/results" "$@"
  EVALS_RESULTS_PATH="${FX}/e" chk "${p} EVALS_RESULTS_PATH" 0 "${FX}/e" "$@"
  cfg "operator_instance_evals_results_path = \"${FX}/T\""
  chk "${p} toml" 0 "${FX}/T" "$@"
  EVALS_RESULTS_PATH="${FX}/e" chk "${p} the variable beats toml" 0 "${FX}/e" "$@"
  cfg_clear
  WORKSPACE_ROOT="${FX}/wr" chk "${p} WORKSPACE_ROOT" 0 "${FX}/wr/pmo-instance/evals/results" "$@"
  CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "${p} CLAUDE_WORKSPACE_ROOT" 0 "${FX}/c/pmo-instance/evals/results" "$@"
  WORKSPACE_ROOT="${FX}/wr" CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "${p} WORKSPACE_ROOT beats CLAUDE_WORKSPACE_ROOT" 0 "${FX}/wr/pmo-instance/evals/results" "$@"
  cfg "claude_workspace_root = \"${FX}/tr\""
  chk "${p} toml claude_workspace_root" 0 "${FX}/tr/pmo-instance/evals/results" "$@"
  CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "${p} CLAUDE_WORKSPACE_ROOT beats the toml root" 0 "${FX}/c/pmo-instance/evals/results" "$@"
  cfg_clear
  PMO_INSTANCE_PATH="${FX}/p" chk "${p} ignores PMO_INSTANCE_PATH" 0 "${H}/Claude/pmo-instance/evals/results" "$@"
}
ev_rows "8020-AC2 switch unset: event-log no-argument" pmo_working_state_path event-log
ev_rows "8020-AC2 switch unset: event-log through pmo_evals_results_path" pmo_evals_results_path
chk "8020-AC2 switch unset: event-log _for default" 0 "${W}/pmo-instance/evals/results" pmo_working_state_path_for "${W}" event-log
cfg "operator_instance_evals_results_path = \"${FX}/T\""
chk "8020-AC2 switch unset: event-log _for toml" 0 "${FX}/T" pmo_working_state_path_for "${W}" event-log
cfg_clear
EVALS_RESULTS_PATH="${FX}/e" PMO_INSTANCE_PATH="${FX}/p" WORKSPACE_ROOT="${FX}/wr" CLAUDE_WORKSPACE_ROOT="${FX}/c" \
  chk "8020-AC2 switch unset: event-log _for ignores EVALS_RESULTS_PATH, PMO_INSTANCE_PATH, WORKSPACE_ROOT and CLAUDE_WORKSPACE_ROOT" 0 \
  "${W}/pmo-instance/evals/results" pmo_working_state_path_for "${W}" event-log
# The wrapper runs inside every set -u caller: pin it under /bin/bash (3.2 on macOS) with
# set -euo pipefail and no positional arguments.
BASH32="/bin/bash"; [ -x "${BASH32}" ] || BASH32="bash"
got="$(LIBP="${LIB}" "${BASH32}" -euo pipefail -c '. "$LIBP"; pmo_evals_results_path' 2>&1)"
pin "8020-AC2 switch unset: pmo_evals_results_path under ${BASH32} -euo pipefail with no arguments" "${got}" "${H}/Claude/pmo-instance/evals/results"

# registers, logs, allowlists (working state) and home (leak-risk).
for spec in "registers:/releases/registers:pmo_working_state_path:pmo_working_state_path_for" \
            "logs::pmo_working_state_path:pmo_working_state_path_for" \
            "allowlists::pmo_working_state_path:pmo_working_state_path_for" \
            "home::pmo_leak_risk_path:pmo_leak_risk_path_for"; do
  m="${spec%%:*}"; rest="${spec#*:}"; leaf="${rest%%:*}"; rest="${rest#*:}"; fna="${rest%%:*}"; fnf="${rest#*:}"
  chk "8020-AC2 switch unset: ${m} no-argument default" 0 "${H}/Claude/pmo-instance${leaf}" "${fna}" "${m}"
  CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "8020-AC2 switch unset: ${m} no-argument CLAUDE_WORKSPACE_ROOT" 0 "${FX}/c/pmo-instance${leaf}" "${fna}" "${m}"
  PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: ${m} no-argument PMO_INSTANCE_PATH" 0 "${FX}/p${leaf}" "${fna}" "${m}"
  chk "8020-AC2 switch unset: ${m} _for default" 0 "${W}/pmo-instance${leaf}" "${fnf}" "${W}" "${m}"
  PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: ${m} _for PMO_INSTANCE_PATH" 0 "${FX}/p${leaf}" "${fnf}" "${W}" "${m}"
  CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "8020-AC2 switch unset: ${m} _for ignores an ambient CLAUDE_WORKSPACE_ROOT" 0 "${W}/pmo-instance${leaf}" "${fnf}" "${W}" "${m}"
  cfg "claude_workspace_root = \"${FX}/tr\""
  WORKSPACE_ROOT="${FX}/wr" chk "8020-AC2 switch unset: ${m} no-argument ignores WORKSPACE_ROOT and the toml root" 0 "${H}/Claude/pmo-instance${leaf}" "${fna}" "${m}"
  cfg_clear
done
# telemetry and analysis — the unchanged resolvers, through the class resolver.
for spec in "telemetry:operator_instance_working_state_telemetry_path:pmo-platform/local-state/telemetry" \
            "analysis:operator_instance_analysis_path:pmo-platform/analysis"; do
  m="${spec%%:*}"; rest="${spec#*:}"; key="${rest%%:*}"; leaf="${rest#*:}"
  chk "8020-AC2 switch unset: ${m} _for default" 0 "${W}/${leaf}" pmo_working_state_path_for "${W}" "${m}"
  cfg "${key} = \"${FX}/T\""
  chk "8020-AC2 switch unset: ${m} _for toml" 0 "${FX}/T" pmo_working_state_path_for "${W}" "${m}"
  cfg_clear
  PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: ${m} _for ignores PMO_INSTANCE_PATH" 0 "${W}/${leaf}" pmo_working_state_path_for "${W}" "${m}"
  CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "8020-AC2 switch unset: ${m} _for ignores CLAUDE_WORKSPACE_ROOT" 0 "${W}/${leaf}" pmo_working_state_path_for "${W}" "${m}"
  chk_fail "8020-AC2 switch unset: ${m} has no no-argument form" 2 "no no-argument form" pmo_working_state_path "${m}"
done
# usage-store (install-scoped).
chk "8020-AC2 switch unset: usage-store _for default" 0 "${W}/pmo-instance/finops" pmo_install_state_path_for "${W}" usage-store
cfg "operator_instance_finops_store_path = \"${FX}/T\""
chk "8020-AC2 switch unset: usage-store _for toml" 0 "${FX}/T" pmo_install_state_path_for "${W}" usage-store
cfg_clear
PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: usage-store _for ignores PMO_INSTANCE_PATH" 0 "${W}/pmo-instance/finops" pmo_install_state_path_for "${W}" usage-store
# organization-sweep (install-scoped): one home, the same on both arms.
OX_HOME="${FX}/xdg-state/pmo-platform/organization-sweep"
for arm in "" "--home today" "--home governed"; do
  # shellcheck disable=SC2086
  chk "organization-sweep home: the arm '${arm:-default}'" 0 "${OX_HOME}" pmo_install_state_path_for "${W}" organization-sweep ${arm}
done
cfg "operator_instance_finops_store_path = \"${FX}/T\""
PMO_INSTANCE_PATH="${FX}/p" chk "organization-sweep home: neither PMO_INSTANCE_PATH nor the usage store's key moves it" 0 "${OX_HOME}" pmo_install_state_path_for "${W}" organization-sweep
cfg_clear
XDG_STATE_HOME="${FX}/xs2" chk "organization-sweep home: XDG_STATE_HOME moves it" 0 "${FX}/xs2/pmo-platform/organization-sweep" pmo_install_state_path_for "${W}" organization-sweep
for arm in today governed; do
  XDG_STATE_HOME="${W}/widget/data" chk_fail "organization-sweep home: refused in a work tree (${arm})" 3 "inside a git work tree" pmo_install_state_path_for "${W}" organization-sweep --home "${arm}"
  for xv in "" "relative/x"; do
    XDG_STATE_HOME="${xv}" chk_fail "organization-sweep home: refused beside a set config root with XDG_STATE_HOME='${xv}' (${arm})" 3 "sandboxed config root without XDG_STATE_HOME" pmo_install_state_path_for "${W}" organization-sweep --home "${arm}"
  done
done
# Its provisioning. Each script's own function runs with only its loggers stubbed and with no
# instance folder resolved; the call sites are read from the script.
for script in docs/scripts/setup-workspace.sh update.sh; do
  text="$(awk '/^scaffold_organization_sweep_home\(\) \{/,/^\}/' "${REPO_ROOT}/${script}")"
  provision() { # provision <state home> <dry-run 0|1> [--config-root value] -> OUT, RC
    run_r env XDG_STATE_HOME="$1" OX_CFG="${3:-${HOME}/.config/pmo-platform}" OX_TEXT="${text}" OX_DRY="$2" OX_W="${W}" OX_REPO="${REPO_ROOT}" OX_OPS="${FX}/ox-ops" "${BASH32}" -c '
      set -eu; . "$1"; info() { printf "%s\n" "$*"; }; warn() { printf "WARN %s\n" "$*"; }
      WORKSPACE_ROOT="${OX_W}" CONFIG_ROOT="${OX_CFG}" SOURCE_REPO="${OX_REPO}" DRY_RUN="${OX_DRY}" INSTANCE_DIR="" ROLLBACK_OPS_FILE="${OX_OPS}"
      eval "${OX_TEXT}"; scaffold_organization_sweep_home' _ "${LIB}"
  }
  base="${FX}/ox-${script##*/}"; home="${base}/pmo-platform/organization-sweep"
  provision "${base}" 1
  case "${RC}:${OUT}" in 0:*"[dry-run] would"*"${home}"*) ok=1 ;; *) ok=0 ;; esac
  if [ -e "${base}" ]; then ok=0; fi
  report "organization-sweep home: ${script} — a dry run names the folder and creates nothing" "${ok}" "rc=${RC} out='${OUT}' err='${ERR}'"
  provision "${base}" 0
  pin "organization-sweep home: ${script} — created, owner-only, with no instance folder resolved" \
    "${RC}:$(ls -ld "${home}" 2>/dev/null | cut -c1-10)" "0:drwx------" "rc=${RC} out='${OUT}' err='${ERR}'"
  printf 'kept\n' > "${home}/accepted" 2>/dev/null
  provision "${base}" 0
  pin "organization-sweep home: ${script} — a second run leaves its content alone" "${RC}:$(cat "${home}/accepted" 2>/dev/null)" "0:kept"
  provision "" 0; quiet="${OUT#*regenerated)}"
  pin "organization-sweep home: ${script} — no home named: nothing is said or created, and the run goes on" "${RC}:${quiet}" "0:"
  provision "" 1
  case "${RC}:${OUT}" in 0:*"[dry-run] would skip the organization-sweep home"*) ok=1 ;; *) ok=0 ;; esac
  report "organization-sweep home: ${script} — no home named: the dry run says so" "${ok}" "rc=${RC} out='${OUT}' err='${ERR}'"
  # A sandbox named by the flag alone, as an install test names it. The control is the same call
  # with the default config root: it does create the per-user home.
  live="${base}-user/.local/state/pmo-platform/organization-sweep"
  PMO_PLATFORM_CONFIG_ROOT="" HOME="${base}-user" provision "" 0 "${base}-config"
  if [ -e "${live}" ]; then ok=0; else ok=1; fi
  report "organization-sweep home: ${script} — --config-root alone keeps a sandboxed run out of the per-user home" "${ok}" "rc=${RC} out='${OUT}' err='${ERR}'"
  PMO_PLATFORM_CONFIG_ROOT="" HOME="${base}-user" provision "" 0
  if [ -d "${live}" ]; then ok=1; else ok=0; fi
  report "organization-sweep home: ${script} — control: with the default config root the per-user home is created" "${ok}" "rc=${RC} out='${OUT}' err='${ERR}'"
done
flow() { awk -v f="$2" '$0 ~ "^" f, /^}/' "${REPO_ROOT}/$1" | grep -c '^  scaffold_organization_sweep_home$'; }
pin "organization-sweep home: called once by the fresh install, the re-bootstrap and the update, and not by --surfaces-only" \
  "$(flow docs/scripts/setup-workspace.sh 'fresh_install\\(\\)') $(flow docs/scripts/setup-workspace.sh 'rebootstrap\\(\\)') $(grep -c '^  scaffold_organization_sweep_home$' "${REPO_ROOT}/update.sh") $(flow update.sh 'surfaces_only_flow\\(\\)')" "1 1 1 0"
# needles and roster (leak-risk).
for spec in "needles:localized-context-needles.txt:PMO_LOCALIZED_NEEDLES" "roster:people-roster.yaml:PMO_PEOPLE_ROSTER"; do
  m="${spec%%:*}"; rest="${spec#*:}"; leaf="${rest%%:*}"; var="${rest#*:}"
  chk "8020-AC2 switch unset: ${m} no-argument default" 0 "${H}/Claude/pmo-instance/${leaf}" pmo_leak_risk_path "${m}"
  CLAUDE_WORKSPACE_ROOT="${FX}/c" chk "8020-AC2 switch unset: ${m} no-argument CLAUDE_WORKSPACE_ROOT" 0 "${FX}/c/pmo-instance/${leaf}" pmo_leak_risk_path "${m}"
  PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: ${m} no-argument PMO_INSTANCE_PATH" 0 "${FX}/p/${leaf}" pmo_leak_risk_path "${m}"
  run_r env "${var}=${FX}/direct" "${BASH32}" -c '. "$1"; pmo_leak_risk_path "$2"' _ "${LIB}" "${m}"
  pin "8020-AC2 switch unset: ${m} no-argument direct variable ${var}" "${OUT}" "${FX}/direct"
  chk "8020-AC2 switch unset: ${m} _for default" 0 "${W}/pmo-instance/${leaf}" pmo_leak_risk_path_for "${W}" "${m}"
  PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC2 switch unset: ${m} _for PMO_INSTANCE_PATH" 0 "${FX}/p/${leaf}" pmo_leak_risk_path_for "${W}" "${m}"
  run_r env "${var}=${FX}/direct" "${BASH32}" -c '. "$1"; pmo_leak_risk_path_for "$2" "$3"' _ "${LIB}" "${W}" "${m}"
  pin "8020-AC2 switch unset: ${m} _for direct variable ${var}" "${OUT}" "${FX}/direct"
done
# The switch's off states, and --repo not read while it is off (no git process runs).
# Every TOML-valid empty or blank string is off: either quote style, with or without a
# trailing comment, a comment that names repositories included.
for val in "ABSENT" '""' '"  "' "''" '"" # not yet' '"" # widget,bare-widget' "'  ' # blank"; do
  if [ "${val}" = ABSENT ]; then cfg_clear; else cfg "governed_homes = ${val}"; fi
  PMO_SRC_ROOT="${W}/widget" chk "8020-AC2 switch unset: governed_homes ${val} gives the default, --repo and PMO_SRC_ROOT set" 0 \
    "${W}/pmo-instance/hub-state" pmo_working_state_path_for "${W}" release-runs --repo "${W1}"
  chk "8020-AC2 switch unset: governed_homes ${val} — pmo_governed_homes_for prints off" 0 "off" pmo_governed_homes_for "${W}" "${W1}"
done
# Control: a non-empty value is not read as empty (the entry-grammar loop below holds a
# second one, a # inside the string, which is not a comment).
cfg 'governed_homes = "widget"'
chk "8020-AC2 switch unset: control — governed_homes \"widget\" is not read as empty: pmo_governed_homes_for prints on" 0 "on" pmo_governed_homes_for "${W}" "${W1}"
cfg_clear
git() { printf 'x' >> "${FX}/.gitcalls"; command git "$@"; }
chk "8020-AC2 switch unset: pmo_evals_results_path --repo is not read while the switch is off" 0 "${H}/Claude/pmo-instance/evals/results" \
  pmo_evals_results_path --repo /nonexistent
chk "8020-AC2 switch unset: pmo_working_state_path_for --repo is not read while the switch is off" 0 "${W}/pmo-instance/hub-state" \
  pmo_working_state_path_for "${W}" release-runs --repo /nonexistent
unset -f git
pin "8020-AC2 switch unset: no git process ran for a switch-off resolution" "$(cat "${FX}/.gitcalls" 2>/dev/null)" ""
# SENSITIVITY: a copy of the resolver with the hub-state leaf perturbed must mismatch.
sed 's#/hub-state#/hub-statex#g' "${LIB}" > "${FX}/lib-perturbed.sh"
miss="$( MODE=count; MISS=0; . "${FX}/lib-perturbed.sh"; ac2_release_runs; printf '%s' "${MISS}" )"
if [ "${miss:-0}" -ge 1 ]; then report "8020-AC2 switch unset: SENSITIVITY — the perturbed resolver mismatches ${miss} release-runs row(s)" 1
else report "8020-AC2 switch unset: SENSITIVITY — the perturbed resolver mismatches at least one release-runs row" 0 "0 mismatches: a broken probe"; fi
. "${LIB}"

# =====================================================================================
printf '\n8020-AC3 switch set — fixture repository and fixture XDG roots\n'
cfg 'governed_homes = "widget,bare-widget"'
export PMO_SRC_ROOT="${W}/widget"
for m in release-runs event-log registers logs allowlists telemetry; do
  chk "8020-AC3 switch set: ${m} from the worktree, _for" 0 "${W}/widget/local-state/${m}" pmo_working_state_path_for "${W}" "${m}" --repo "${W1}"
done
chk "8020-AC3 switch set: analysis from the worktree, _for" 0 "${W}/widget/analysis" pmo_working_state_path_for "${W}" analysis --repo "${W1}"
for m in release-runs event-log registers logs allowlists; do
  CLAUDE_WORKSPACE_ROOT="${W}" chk "8020-AC3 switch set: ${m} from the worktree, no-argument" 0 "${W}/widget/local-state/${m}" pmo_working_state_path "${m}" --repo "${W1}"
done
CLAUDE_WORKSPACE_ROOT="${W}" chk "8020-AC3 switch set: pmo_evals_results_path --repo the worktree" 0 "${W}/widget/local-state/event-log" pmo_evals_results_path --repo "${W1}"
chk "8020-AC3 switch set: needles, _for" 0 "${FX}/xdg-data/pmo-platform/pmo-private/localized-context-needles.txt" pmo_leak_risk_path_for "${W}" needles
chk "8020-AC3 switch set: roster, _for" 0 "${FX}/xdg-data/pmo-platform/pmo-private/people-roster.yaml" pmo_leak_risk_path_for "${W}" roster
chk "8020-AC3 switch set: home, _for" 0 "${FX}/xdg-data/pmo-platform/pmo-private" pmo_leak_risk_path_for "${W}" home
CLAUDE_WORKSPACE_ROOT="${W}" chk "8020-AC3 switch set: home, no-argument" 0 "${FX}/xdg-data/pmo-platform/pmo-private" pmo_leak_risk_path home
chk "8020-AC3 switch set: usage-store" 0 "${FX}/xdg-state/pmo-platform/telemetry" pmo_install_state_path_for "${W}" usage-store
# controls
chk "8020-AC3 switch set: control — an unlisted repository keeps today's path (per repository)" 0 "${W}/pmo-instance/hub-state" \
  pmo_working_state_path_for "${W}" release-runs --repo "${W}/plain"
chk "8020-AC3 switch set: control — pmo_inbox_path_for unchanged" 0 "${W}/pmo-instance/inbox" pmo_inbox_path_for "${W}"
chk "8020-AC3 switch set: control — pmo_operations_path_for unchanged" 0 "${W}/projects" pmo_operations_path_for "${W}"
chk "8020-AC3 switch set: control — pmo_instance_path_for unchanged" 0 "${W}/pmo-instance" pmo_instance_path_for "${W}"
CLAUDE_WORKSPACE_ROOT="${W}" chk "8020-AC3 switch set: control — pmo_localized_needles unchanged (not switch-aware this release)" 0 \
  "${W}/pmo-instance/localized-context-needles.txt" pmo_localized_needles
chk_fail "8020-AC3 switch set: a listed repository with no local-state/ fails loud" 3 "is absent" pmo_working_state_path_for "${W}" logs --repo "${W}/bare-widget"
chk_fail "8020-AC3 switch set: U5 near-miss — an unregistered member resolves to no home" 2 "unknown working-state member" \
  pmo_working_state_path_for "${W}" scratch --repo "${W1}"
pin "8020-AC3 switch set: U5 near-miss — nothing exists under local-state/scratch" "$([ -e "${W}/widget/local-state/scratch" ] && echo exists)" ""
for bad in '"../escape"' '"a/b"' '["widget"]' '"widget#x"'; do
  cfg "governed_homes = ${bad}"
  chk_fail "8020-AC3 switch set: entry grammar — governed_homes = ${bad} is refused" 3 "entry grammar" pmo_working_state_path_for "${W}" logs --repo "${W1}"
done
cfg 'governed_homes = "widget,bare-widget"' "operator_instance_hub_state_path = \"${FX}/T\""
chk "8020-AC3 switch set: the member's own override wins on the governed arm (D-Overrides)" 0 "${FX}/T" pmo_working_state_path_for "${W}" release-runs --repo "${W1}"
cfg 'governed_homes = "widget,bare-widget"'
XDG_DATA_HOME="relative/x" PMO_PLATFORM_CONFIG_ROOT="" chk "8020-AC3 switch set: a relative XDG_DATA_HOME is ignored (config root unset)" 0 \
  "${H}/.local/share/pmo-platform/pmo-private" pmo_leak_risk_path_for "${W}" home
chk "8020-AC3 switch set: --home today returns today's arm" 0 "${W}/pmo-instance/hub-state" pmo_working_state_path_for "${W}" release-runs --repo "${W1}" --home today
fx_mkdir "${W}/plain/local-state"
chk "8020-AC3 switch set: --home governed reaches an unlisted repository's governed arm" 0 "${W}/plain/local-state/logs" \
  pmo_working_state_path_for "${W}" logs --repo "${W}/plain" --home governed
# CD-4 — run-scoped members name their repository once the switch is non-empty.
cfg 'governed_homes = "widget"'
for m in release-runs event-log registers; do
  chk_fail "8020-AC3 switch set: CD-4 — run-scoped ${m} with no --repo exits 2" 2 "needs --repo" pmo_working_state_path_for "${W}" "${m}"
done
CLAUDE_WORKSPACE_ROOT="${W}" chk_fail "8020-AC3 switch set: CD-4 — a bare pmo_evals_results_path exits 2" 2 "needs --repo" pmo_evals_results_path
chk "8020-AC3 switch set: CD-4 control — logs with no --repo resolves the platform context" 0 "${W}/widget/local-state/logs" pmo_working_state_path_for "${W}" logs
chk "8020-AC3 switch set: CD-4 control — release-runs --home today with no --repo" 0 "${W}/pmo-instance/hub-state" pmo_working_state_path_for "${W}" release-runs --home today
# CD-2 — a set family-wide relocation is refused on the governed arm, not dropped.
cfg 'governed_homes = "widget,bare-widget"'
for m in release-runs release-runs-templates registers logs allowlists; do
  PMO_INSTANCE_PATH="${FX}/p" chk_fail "8020-AC3 switch set: CD-2 — PMO_INSTANCE_PATH refused for ${m}" 3 "PMO_INSTANCE_PATH" \
    pmo_working_state_path_for "${W}" "${m}" --repo "${W1}"
done
for m in needles roster home; do
  PMO_INSTANCE_PATH="${FX}/p" chk_fail "8020-AC3 switch set: CD-2 — PMO_INSTANCE_PATH refused for ${m}" 3 "PMO_INSTANCE_PATH" pmo_leak_risk_path_for "${W}" "${m}"
done
PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC3 switch set: CD-2 — event-log ignores PMO_INSTANCE_PATH, so it is not refused" 0 "${W}/widget/local-state/event-log" \
  pmo_working_state_path_for "${W}" event-log --repo "${W1}"
PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC3 switch set: CD-2 — telemetry is not refused" 0 "${W}/widget/local-state/telemetry" pmo_working_state_path_for "${W}" telemetry --repo "${W1}"
PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC3 switch set: CD-2 — analysis is not refused" 0 "${W}/widget/analysis" pmo_working_state_path_for "${W}" analysis --repo "${W1}"
PMO_INSTANCE_PATH="${FX}/p" chk "8020-AC3 switch set: CD-2 — usage-store is not refused" 0 "${FX}/xdg-state/pmo-platform/telemetry" pmo_install_state_path_for "${W}" usage-store
WORKSPACE_ROOT="${FX}/wr" CLAUDE_WORKSPACE_ROOT="${W}" chk_fail "8020-AC3 switch set: CD-2 — WORKSPACE_ROOT refused for the no-argument event-log form" 3 "WORKSPACE_ROOT" \
  pmo_working_state_path event-log --repo "${W1}"
WORKSPACE_ROOT="${FX}/wr" chk "8020-AC3 switch set: CD-2 — the _for event-log form does not honor WORKSPACE_ROOT, so it is not refused" 0 \
  "${W}/widget/local-state/event-log" pmo_working_state_path_for "${W}" event-log --repo "${W1}"
# One direct-override set per member: both forms agree.
EVALS_RESULTS_PATH="${FX}/e" CLAUDE_WORKSPACE_ROOT="${W}" chk "8020-AC3 switch set: one override set — EVALS_RESULTS_PATH, no-argument" 0 "${FX}/e" pmo_working_state_path event-log --repo "${W1}"
EVALS_RESULTS_PATH="${FX}/e" chk "8020-AC3 switch set: one override set — EVALS_RESULTS_PATH, _for" 0 "${FX}/e" pmo_working_state_path_for "${W}" event-log --repo "${W1}"
cfg 'governed_homes = "widget,bare-widget"' "operator_instance_evals_results_path = \"${FX}/t\""
CLAUDE_WORKSPACE_ROOT="${W}" chk "8020-AC3 switch set: one override set — the config-root key, no-argument" 0 "${FX}/t" pmo_working_state_path event-log --repo "${W1}"
chk "8020-AC3 switch set: one override set — the config-root key, _for" 0 "${FX}/t" pmo_working_state_path_for "${W}" event-log --repo "${W1}"
cfg 'governed_homes = "widget,bare-widget"'
chk "8020-AC3 switch set: S-02 governed — release-runs-templates resolves S-01's home" 0 "${W}/widget/local-state/release-runs" \
  pmo_working_state_path_for "${W}" release-runs-templates --repo "${W1}"
chk_fail "8020-AC3 switch set: S-02 — release-runs-templates is not run-scoped" 2 "run-scoped" \
  pmo_working_state_path_for "${W}" release-runs-templates --repo "${W1}" --run-class leak-risk

# =====================================================================================
printf '\n8020-AC4 embargoed run — the leak-risk home whatever the switch says\n'
EMB="${FX}/xdg-data/pmo-platform/pmo-private/embargoed/widget"
for state in absent set; do
  if [ "${state}" = absent ]; then cfg_clear; else cfg 'governed_homes = "widget"'; fi
  for m in release-runs event-log registers; do
    chk "8020-AC4 embargoed run: ${m}, switch ${state}" 0 "${EMB}/${m}" pmo_working_state_path_for "${W}" "${m}" --run-class leak-risk --repo "${W1}"
  done
  chk_fail "8020-AC4 embargoed run: no --repo exits 2, switch ${state}" 2 "needs --repo" pmo_working_state_path_for "${W}" release-runs --run-class leak-risk
done
cfg_clear
chk "8020-AC4 embargoed run: control — --run-class working-state, switch absent, is today" 0 "${W}/pmo-instance/hub-state" \
  pmo_working_state_path_for "${W}" release-runs --run-class working-state --repo "${W1}"
cfg 'governed_homes = "widget"'
chk "8020-AC4 embargoed run: control — --run-class working-state, switch set, is governed" 0 "${W}/widget/local-state/release-runs" \
  pmo_working_state_path_for "${W}" release-runs --run-class working-state --repo "${W1}"
chk_fail "8020-AC4 embargoed run: an empty --run-class exits 2" 2 "unknown run class" pmo_working_state_path_for "${W}" release-runs --run-class "" --repo "${W1}"
chk_fail "8020-AC4 embargoed run: an unknown --run-class exits 2" 2 "unknown run class" pmo_working_state_path_for "${W}" release-runs --run-class embargoed --repo "${W1}"
chk_fail "8020-AC4 embargoed run: leak-risk on a non-run-scoped member exits 2" 2 "run-scoped" pmo_working_state_path_for "${W}" logs --run-class leak-risk --repo "${W1}"
chk "8020-AC4 embargoed run: --home today wins, giving S-01's today path" 0 "${W}/pmo-instance/hub-state" \
  pmo_working_state_path_for "${W}" release-runs --home today --run-class leak-risk
cfg 'governed_homes = "widget"' "operator_instance_hub_state_path = \"${FX}/T\""
chk "8020-AC4 embargoed run: a hub-state override does not capture the embargoed result" 0 "${EMB}/release-runs" \
  pmo_working_state_path_for "${W}" release-runs --run-class leak-risk --repo "${W1}"
cfg 'governed_homes = "widget"'
PMO_INSTANCE_PATH="${FX}/p" chk_fail "8020-AC4 embargoed run: a set PMO_INSTANCE_PATH is refused" 3 "PMO_INSTANCE_PATH" \
  pmo_working_state_path_for "${W}" release-runs --run-class leak-risk --repo "${W1}"
XDG_DATA_HOME="" chk_fail "8020-AC4 embargoed run: a sandboxed config root with no XDG_DATA_HOME is refused" 3 "sandboxed config root without XDG_DATA_HOME" \
  pmo_working_state_path_for "${W}" release-runs --run-class leak-risk --repo "${W1}"
# The embargoed arm's relocation rule: PMO_INSTANCE_PATH refused for every run-scoped member,
# WORKSPACE_ROOT never read — the no-argument event-log form, the switch empty.
cfg_clear
PMO_INSTANCE_PATH="${FX}/p" chk_fail "8020-AC4 embargoed run: a set PMO_INSTANCE_PATH is refused for event-log too" 3 "PMO_INSTANCE_PATH" \
  pmo_working_state_path event-log --repo "${W1}" --run-class leak-risk
WORKSPACE_ROOT="${FX}/wr" chk "8020-AC4 embargoed run: control — WORKSPACE_ROOT is not read there, and the same call resolves" 0 "${EMB}/event-log" \
  pmo_working_state_path event-log --repo "${W1}" --run-class leak-risk

# =====================================================================================
printf '\n8020-AC6 work-tree refusal — a filesystem walk; git is never asked\n'
cfg 'governed_homes = "widget"'
git() { : > "${FX}/.gitmarker"; return 99; }
XDG_DATA_HOME="${W}/widget/data" chk_fail "8020-AC6 work-tree refusal: an untracked folder inside the tree" 3 "inside a git work tree" \
  pmo_leak_risk_path_for "${W}" home --home governed
printf 'data/\n' > "${W}/widget/.gitignore"
XDG_DATA_HOME="${W}/widget/data" chk_fail "8020-AC6 work-tree refusal: a git-ignored folder inside the tree (ignored or not)" 3 "inside a git work tree" \
  pmo_leak_risk_path_for "${W}" home --home governed
XDG_DATA_HOME="${W}/widget/.git/x" chk_fail "8020-AC6 work-tree refusal: inside the .git directory" 3 "inside a git work tree" \
  pmo_leak_risk_path_for "${W}" home --home governed
XDG_STATE_HOME="${W}/widget/data" chk_fail "8020-AC6 work-tree refusal: usage-store under an in-tree XDG_STATE_HOME" 3 "inside a git work tree" \
  pmo_install_state_path_for "${W}" usage-store --home governed
PMO_LOCALIZED_NEEDLES="${W}/widget/needles.txt" chk_fail "8020-AC6 work-tree refusal: a needles override pointing into the tree" 3 "inside a git work tree" \
  pmo_leak_risk_path_for "${W}" needles --home governed
GIT_CEILING_DIRECTORIES="${W}/widget" XDG_DATA_HOME="${W}/widget/data/sub" chk_fail "8020-AC6 work-tree refusal: GIT_CEILING_DIRECTORIES cannot open it (the reproduced fail-open)" 3 \
  "inside a git work tree" pmo_leak_risk_path_for "${W}" home --home governed
XDG_DATA_HOME="${FX}/gitfile/x" chk_fail "8020-AC6 work-tree refusal: a .git FILE at an ancestor" 3 "inside a git work tree" pmo_leak_risk_path_for "${W}" home --home governed
XDG_DATA_HOME="${FX}/bare.git/sub" chk_fail "8020-AC6 work-tree refusal: a git directory by structure (bare)" 3 "inside a git work tree" pmo_leak_risk_path_for "${W}" home --home governed
XDG_DATA_HOME="${FX}/plain/.git/x" chk_fail "8020-AC6 work-tree refusal: a .git path component that does not exist" 3 "inside a git work tree" pmo_leak_risk_path_for "${W}" home --home governed
XDG_DATA_HOME="${FX}/link" chk_fail "8020-AC6 work-tree refusal: a symlink into a tree" 3 "inside a git work tree" pmo_leak_risk_path_for "${W}" home --home governed
XDG_DATA_HOME="${FX}/dangle/d" chk_fail "8020-AC6 work-tree refusal: an ancestor whose .git is a dangling symlink" 3 "inside a git work tree" pmo_leak_risk_path_for "${W}" home --home governed
fx_mkdir "${FX}/outside"
XDG_DATA_HOME="${FX}/outside" chk "8020-AC6 work-tree refusal: control — a path outside every tree resolves" 0 "${FX}/outside/pmo-platform/pmo-private" \
  pmo_leak_risk_path_for "${W}" home --home governed
GIT_DIR="${W}/plain/.git" XDG_DATA_HOME="${FX}/outside" chk "8020-AC6 work-tree refusal: control — an exported GIT_DIR does not change the verdict" 0 \
  "${FX}/outside/pmo-platform/pmo-private" pmo_leak_risk_path_for "${W}" home --home governed
unset -f git
pin "8020-AC6 work-tree refusal: the walk ran no git process (the marker is absent)" "$([ -e "${FX}/.gitmarker" ] && echo present)" ""
XDG_DATA_HOME="${W}/widget/data" chk_fail "8020-AC6 work-tree refusal: the embargoed arm under an in-tree XDG_DATA_HOME" 3 "inside a git work tree" \
  pmo_working_state_path_for "${W}" release-runs --run-class leak-risk --repo "${W1}"
chk_fail "8020-AC6 work-tree refusal: designation's git error (a .git file pointing nowhere) refuses" 3 "" pmo_working_state_path_for "${W}" logs --repo "${FX}/gitfile/x"
cfg_clear
PMO_INSTANCE_PATH="${W}/widget/inst" chk "8020-AC6 work-tree refusal: control — switch off, an in-tree PMO_INSTANCE_PATH is today's path, untouched" 0 \
  "${W}/widget/inst" pmo_leak_risk_path_for "${W}" home
# A path the walk cannot anchor: a relative override, and an ancestor that cannot be made
# physical. Each row runs bounded (run_b) from a folder under the fixture root, so a walk
# that never ends fails its row instead of hanging the suite; the first row is the
# watchdog's own sensitivity arm.
fx_mkdir "${FX}/rel/cwd" && fx_mkdir "${FX}/rel/out" && fx_mkdir "${FX}/rel/tree/open" && fx_mkdir "${FX}/rel/tree/locked" \
  && printf 'gitdir: /nonexistent\n' > "${FX}/rel/tree/.git" && : > "${FX}/rel/tree/open/needles.txt"
RUN_B_TICKS=10 run_b "${FX}/rel/cwd" eval 'while :; do :; done'
pin "8020-AC6 work-tree refusal: SENSITIVITY — the bounded runner stops a call that never returns" "${RC}" "stopped"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a relative needles override that does not exist is refused, not walked forever" 3 \
  "is not an absolute path" PMO_LOCALIZED_NEEDLES=rel-needles.txt pmo_leak_risk_path_for "${W}" needles --home governed
RUN_B="${FX}/rel/cwd" chk "8020-AC6 work-tree refusal: control — the needles override, absolute and outside every tree, resolves" 0 \
  "${FX}/rel/out/needles.txt" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/needles.txt" pmo_leak_risk_path_for "${W}" needles --home governed
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a relative roster override that does not exist is refused, not walked forever" 3 \
  "is not an absolute path" PMO_PEOPLE_ROSTER=rel-roster.yaml pmo_leak_risk_path_for "${W}" roster --home governed
RUN_B="${FX}/rel/cwd" chk "8020-AC6 work-tree refusal: control — the roster override, absolute and outside every tree, resolves" 0 \
  "${FX}/rel/out/roster.yaml" PMO_PEOPLE_ROSTER="${FX}/rel/out/roster.yaml" pmo_leak_risk_path_for "${W}" roster --home governed
cfg 'operator_instance_finops_store_path = "~/finops"'
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: an unexpanded ~/ usage-store override is refused, not walked forever" 3 \
  "is not an absolute path" pmo_install_state_path_for "${W}" usage-store --home governed
cfg "operator_instance_finops_store_path = \"${FX}/rel/out/finops\""
RUN_B="${FX}/rel/cwd" chk "8020-AC6 work-tree refusal: control — the usage-store override, absolute and outside every tree, resolves" 0 \
  "${FX}/rel/out/finops" pmo_install_state_path_for "${W}" usage-store --home governed
cfg_clear
RUN_B="${FX}/rel/tree/open" chk_fail "8020-AC6 work-tree refusal: a relative needles override that exists inside a work tree is refused, not returned bare" 3 \
  "is not an absolute path" PMO_LOCALIZED_NEEDLES=needles.txt pmo_leak_risk_path_for "${W}" needles --home governed
RUN_B="${FX}/rel/tree/open" chk_fail "8020-AC6 work-tree refusal: control — the same file named absolutely is refused as inside the work tree" 3 \
  "inside a git work tree" PMO_LOCALIZED_NEEDLES="${FX}/rel/tree/open/needles.txt" pmo_leak_risk_path_for "${W}" needles --home governed
chmod 000 "${FX}/rel/tree/locked"
pin "8020-AC6 work-tree refusal: precondition — this user cannot enter the mode-000 folder" "$( (cd "${FX}/rel/tree/locked") 2>/dev/null && echo entered)" ""
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: an untraversable first existing ancestor inside a work tree is refused, not passed" 3 \
  "cannot be made physical" XDG_DATA_HOME="${FX}/rel/tree/locked/sub" pmo_leak_risk_path_for "${W}" home --home governed
chmod 700 "${FX}/rel/tree/locked"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: control — the traversable sibling inside the same work tree is refused by the walk" 3 \
  "inside a git work tree" XDG_DATA_HOME="${FX}/rel/tree/open/sub" pmo_leak_risk_path_for "${W}" home --home governed
# A symbolic link outside every tree whose target is a FILE: `-d` does not follow it, so
# the walk must follow the link to its final target and walk from that target's physical
# parent. Every link lives in rel/out, outside every tree; the chain's first hop is
# relative, so it resolves against the link's own folder, never the call's cwd (rel/cwd).
# A cycle is refused rather than followed forever, and a dangling link is walked from
# its target. Each row runs bounded, with a precondition pin on its fixture.
ln -s "${FX}/rel/tree/open/needles.txt" "${FX}/rel/out/link-in-tree.txt" \
  && ln -s "link-in-tree.txt" "${FX}/rel/out/chain-in-tree.txt" \
  && : > "${FX}/rel/out/plain.txt" && ln -s "${FX}/rel/out/plain.txt" "${FX}/rel/out/link-outside.txt" \
  && ln -s "cycle-b.txt" "${FX}/rel/out/cycle-a.txt" && ln -s "cycle-a.txt" "${FX}/rel/out/cycle-b.txt" \
  && ln -s "${FX}/rel/tree/open/missing.txt" "${FX}/rel/out/dangling-in-tree.txt" \
  && ln -s "${FX}/rel/out/missing.txt" "${FX}/rel/out/dangling-outside.txt"
pin "8020-AC6 work-tree refusal: precondition — link-in-tree is a symbolic link to a file inside the work tree" \
  "$([ -L "${FX}/rel/out/link-in-tree.txt" ] && [ -f "${FX}/rel/out/link-in-tree.txt" ] && [ -f "${FX}/rel/tree/.git" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a symlink outside every tree to a FILE inside a work tree is refused" 3 \
  "inside a git work tree" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/link-in-tree.txt" pmo_leak_risk_path_for "${W}" needles --home governed
pin "8020-AC6 work-tree refusal: precondition — chain-in-tree is a relative link to a second link, ending at that file" \
  "$([ -L "${FX}/rel/out/chain-in-tree.txt" ] && [ "$(readlink "${FX}/rel/out/chain-in-tree.txt")" = link-in-tree.txt ] \
      && [ -L "${FX}/rel/out/link-in-tree.txt" ] && [ -f "${FX}/rel/out/chain-in-tree.txt" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a chain of two symlinks ending at a file inside a work tree is refused" 3 \
  "inside a git work tree" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/chain-in-tree.txt" pmo_leak_risk_path_for "${W}" needles --home governed
pin "8020-AC6 work-tree refusal: precondition — link-outside is a symbolic link to a file outside every tree" \
  "$([ -L "${FX}/rel/out/link-outside.txt" ] && [ -f "${FX}/rel/out/link-outside.txt" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk "8020-AC6 work-tree refusal: control — a symlink outside every tree to a file outside every tree is returned, as given" 0 \
  "${FX}/rel/out/link-outside.txt" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/link-outside.txt" pmo_leak_risk_path_for "${W}" needles --home governed
pin "8020-AC6 work-tree refusal: precondition — cycle-a and cycle-b are links to each other, so neither has an end" \
  "$([ -L "${FX}/rel/out/cycle-a.txt" ] && [ -L "${FX}/rel/out/cycle-b.txt" ] && [ ! -e "${FX}/rel/out/cycle-a.txt" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a cycle of symlinks is refused, not followed forever" 3 \
  "cannot be followed to its end" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/cycle-a.txt" pmo_leak_risk_path_for "${W}" needles --home governed
pin "8020-AC6 work-tree refusal: precondition — dangling-in-tree is a dangling link whose target's folder is inside the work tree" \
  "$([ -L "${FX}/rel/out/dangling-in-tree.txt" ] && [ ! -e "${FX}/rel/out/dangling-in-tree.txt" ] && [ -d "${FX}/rel/tree/open" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a dangling symlink whose target lies inside a work tree is refused" 3 \
  "inside a git work tree" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/dangling-in-tree.txt" pmo_leak_risk_path_for "${W}" needles --home governed
pin "8020-AC6 work-tree refusal: precondition — dangling-outside is a dangling link whose target's folder is outside every tree" \
  "$([ -L "${FX}/rel/out/dangling-outside.txt" ] && [ ! -e "${FX}/rel/out/dangling-outside.txt" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk "8020-AC6 work-tree refusal: control — a dangling symlink whose target lies outside every tree is returned, as given" 0 \
  "${FX}/rel/out/dangling-outside.txt" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/dangling-outside.txt" pmo_leak_risk_path_for "${W}" needles --home governed
# The walk decides where a path leads, not what its string says. A . or .. after a folder
# that exists is resolved by the filesystem; one after a folder that does not exist yet
# names no place until that folder is created (rel/out/missing/../../tree/open becomes a
# folder inside the tree once a consumer creates it), so the walk refuses it rather than
# strip it as a name. A string collapse is not the fix either: dirlink/.. leads into the
# tree, though the collapsed string reads rel/out. A link's target gets the input's .git
# component screen. Nothing here creates a fixture path through a . or .. component.
ln -s "${FX}/rel/tree/open" "${FX}/rel/out/dirlink" \
  && ln -s "${FX}/rel/out/missing/../../tree/open/x.txt" "${FX}/rel/out/dl-dotdot.txt" \
  && ln -s "${FX}/rel/out/.git/needles.txt" "${FX}/rel/out/dl-gitcomp.txt" \
  && ln -s "${FX}/rel/out/.github/needles.txt" "${FX}/rel/out/dl-github.txt"
pin "8020-AC6 work-tree refusal: precondition — rel/out/missing does not exist, and rel/tree, marked by a .git file, holds open/" \
  "$([ ! -e "${FX}/rel/out/missing" ] && [ ! -L "${FX}/rel/out/missing" ] && [ -d "${FX}/rel/tree/open" ] && [ -f "${FX}/rel/tree/.git" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a .. after a folder that does not exist, leading into a work tree, is refused" 3 \
  "follows a folder that does not exist" XDG_DATA_HOME="${FX}/rel/out/missing/../../tree/open" pmo_leak_risk_path_for "${W}" home --home governed
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a .. after a folder that does not exist is refused even where it would lead outside every tree" 3 \
  "follows a folder that does not exist" XDG_DATA_HOME="${FX}/rel/out/missing/.." pmo_leak_risk_path_for "${W}" home --home governed
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a . after a folder that does not exist is refused, never removed as a name" 3 \
  "follows a folder that does not exist" XDG_DATA_HOME="${FX}/rel/out/missing/." pmo_leak_risk_path_for "${W}" home --home governed
pin "8020-AC6 work-tree refusal: precondition — rel/tree/open/../../out is, physically, rel/out" \
  "$(cd -P "${FX}/rel/tree/open/../../out" 2>/dev/null && pwd -P)" "${FX}/rel/out"
RUN_B="${FX}/rel/cwd" chk "8020-AC6 work-tree refusal: control — a .. after an existing folder, through the tree's name and out of every tree, is returned, as given" 0 \
  "${FX}/rel/tree/open/../../out/pmo-platform/pmo-private" XDG_DATA_HOME="${FX}/rel/tree/open/../../out" pmo_leak_risk_path_for "${W}" home --home governed
pin "8020-AC6 work-tree refusal: precondition — dirlink is a link to a folder inside the work tree, so dirlink/.. is, physically, rel/tree" \
  "$([ -L "${FX}/rel/out/dirlink" ] && [ "$(cd -P "${FX}/rel/out/dirlink/.." 2>/dev/null && pwd -P)" = "${FX}/rel/tree" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: control — a .. after a link to a folder inside a work tree is refused by the walk, not read as outside" 3 \
  "inside a git work tree" XDG_DATA_HOME="${FX}/rel/out/dirlink/.." pmo_leak_risk_path_for "${W}" home --home governed
pin "8020-AC6 work-tree refusal: precondition — dl-dotdot is a dangling link whose target has a .. after a folder that does not exist" \
  "$([ -L "${FX}/rel/out/dl-dotdot.txt" ] && [ ! -e "${FX}/rel/out/dl-dotdot.txt" ] \
      && [ "$(readlink "${FX}/rel/out/dl-dotdot.txt")" = "${FX}/rel/out/missing/../../tree/open/x.txt" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a dangling link whose target has a .. after a folder that does not exist is refused" 3 \
  "follows a folder that does not exist" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/dl-dotdot.txt" pmo_leak_risk_path_for "${W}" needles --home governed
pin "8020-AC6 work-tree refusal: precondition — dl-gitcomp is a dangling link to a .git component under rel/out, which holds no .git entry" \
  "$([ -L "${FX}/rel/out/dl-gitcomp.txt" ] && [ ! -e "${FX}/rel/out/dl-gitcomp.txt" ] && [ ! -e "${FX}/rel/out/.git" ] && [ ! -L "${FX}/rel/out/.git" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk_fail "8020-AC6 work-tree refusal: a dangling link whose target has a .git path component is refused" 3 \
  "a .git path component of the link target" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/dl-gitcomp.txt" pmo_leak_risk_path_for "${W}" needles --home governed
pin "8020-AC6 work-tree refusal: precondition — dl-github is a dangling link to a .github component under rel/out, which holds neither" \
  "$([ -L "${FX}/rel/out/dl-github.txt" ] && [ ! -e "${FX}/rel/out/dl-github.txt" ] && [ ! -e "${FX}/rel/out/.github" ] && [ ! -e "${FX}/rel/out/.git" ] && echo ok)" "ok"
RUN_B="${FX}/rel/cwd" chk "8020-AC6 work-tree refusal: control — a dangling link whose target has a .github component, outside every tree, is returned, as given" 0 \
  "${FX}/rel/out/dl-github.txt" PMO_LOCALIZED_NEEDLES="${FX}/rel/out/dl-github.txt" pmo_leak_risk_path_for "${W}" needles --home governed
cfg 'governed_homes = "widget"' 'operator_instance_hub_state_path = "rel/hub"'
chk_fail "8020-AC6 work-tree refusal: a relative governed working-state override is refused, not returned" 3 "is not an absolute path" \
  pmo_working_state_path_for "${W}" release-runs --repo "${W1}"
cfg 'governed_homes = "widget"' "operator_instance_hub_state_path = \"${FX}/T\""
chk "8020-AC6 work-tree refusal: control — the same override, absolute, is returned" 0 "${FX}/T" pmo_working_state_path_for "${W}" release-runs --repo "${W1}"
cfg_clear

# =====================================================================================
printf '\n8020-AC7 designated main checkout — one rule, a relocated checkout\n'
cfg 'governed_homes = "widget"'
chk "8020-AC7 designated main checkout: a worktree designates its main checkout" 0 "${W}/widget" pmo_main_checkout_for "${W}" "${W1}"
run_r pmo_main_checkout_for "${W}" "${W1}"
pin "8020-AC7 designated main checkout: the rule is not a hard-coded pmo-platform path" "$([ "${OUT}" != "${W}/pmo-platform" ] && echo distinct)" "distinct"
chk "8020-AC7 designated main checkout: a second clone matched by origin (scp form) designates the listed checkout" 0 "${W}/widget" \
  pmo_main_checkout_for "${W}" "${FX}/elsewhere/widget-copy"
chk "8020-AC7 designated main checkout: that clone reads on" 0 "on" pmo_governed_homes_for "${W}" "${FX}/elsewhere/widget-copy"
chk "8020-AC7 designated main checkout: same name, different origin and distinct history is another repository (off)" 0 "${FX}/other/widget" \
  pmo_main_checkout_for "${W}" "${FX}/other/widget"
chk "8020-AC7 designated main checkout: that repository reads off" 0 "off" pmo_governed_homes_for "${W}" "${FX}/other/widget"
chk "8020-AC7 designated main checkout: same name, no origin, shared history designates the listed checkout" 0 "${W}/widget" \
  pmo_main_checkout_for "${W}" "${FX}/noorigin/widget"
chk "8020-AC7 designated main checkout: a fork-workflow clone (origins differ, roots intersect)" 0 "${W}/widget" pmo_main_checkout_for "${W}" "${FX}/forks/widget"
chk_fail "8020-AC7 designated main checkout: a shallow same-name clone cannot confirm identity" 3 "shallow" pmo_main_checkout_for "${W}" "${FX}/shallow/widget"
chk "8020-AC7 designated main checkout: an unlisted repository is its own main worktree" 0 "${W}/plain" pmo_main_checkout_for "${W}" "${W}/plain"
cfg 'governed_homes = "widget-alt,widget"'
chk "8020-AC7 designated main checkout: first-match order (widget-alt listed first)" 0 "${W}/widget-alt" pmo_main_checkout_for "${W}" "${FX}/elsewhere/widget-copy"
cfg 'governed_homes = "widget,widget-alt"'
chk "8020-AC7 designated main checkout: first-match order (widget listed first)" 0 "${W}/widget" pmo_main_checkout_for "${W}" "${FX}/elsewhere/widget-copy"
cfg_clear

# =====================================================================================
printf '\n8020-D split roots — HOME and the config root apart (D-ConfigRoot D)\n'
SH="${FX}/home-h"; SC="${FX}/cfg"
mkdir -p "${SH}/.config/pmo-platform" "${SC}"
hcfg() { printf '%s\n' "$@" > "${SH}/.config/pmo-platform/operator.toml"; }
ccfg() { printf '%s\n' "$@" > "${SC}/operator.toml"; }
ccfg 'governed_homes = "widget"' "operator_instance_hub_state_path = \"${FX}/T_cfg\""; hcfg "operator_instance_hub_state_path = \"${FX}/T_home\""
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" chk "8020-D split roots: D1 — the governed arm reads the override through the config root" 0 "${FX}/T_cfg" \
  pmo_working_state_path_for "${W}" release-runs --repo "${W1}"
ccfg ""; hcfg 'governed_homes = "widget"' "operator_instance_hub_state_path = \"${FX}/T_home\""
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" chk "8020-D split roots: D2 — a switch in HOME's toml is not read; today's arm reads HOME" 0 "${FX}/T_home" \
  pmo_working_state_path_for "${W}" release-runs --repo "${W1}"
ccfg 'governed_homes = "widget"'; hcfg ""
for xv in "" "relative/x"; do
  HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" XDG_DATA_HOME="${xv}" chk_fail "8020-D split roots: D3 — needles refused with XDG_DATA_HOME='${xv}'" 3 \
    "sandboxed config root without XDG_DATA_HOME" pmo_leak_risk_path_for "${W}" needles
done
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" XDG_DATA_HOME="${FX}/xd" chk "8020-D split roots: D3 — with XDG_DATA_HOME set it resolves" 0 \
  "${FX}/xd/pmo-platform/pmo-private/localized-context-needles.txt" pmo_leak_risk_path_for "${W}" needles
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" XDG_STATE_HOME="" chk_fail "8020-D split roots: D4 — usage-store refused with no XDG_STATE_HOME" 3 \
  "sandboxed config root without XDG_STATE_HOME" pmo_install_state_path_for "${W}" usage-store
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" XDG_STATE_HOME="${FX}/xs" chk "8020-D split roots: D4 — with XDG_STATE_HOME set it resolves" 0 \
  "${FX}/xs/pmo-platform/telemetry" pmo_install_state_path_for "${W}" usage-store
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" CLAUDE_WORKSPACE_ROOT="" chk_fail "8020-D split roots: D5 — a no-argument governed call with no workspace root is refused" 3 \
  "no workspace root" pmo_working_state_path logs
ccfg 'governed_homes = "widget"' "claude_workspace_root = \"${W}\""
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" CLAUDE_WORKSPACE_ROOT="" chk "8020-D split roots: D5 — with the config root's claude_workspace_root it resolves" 0 \
  "${W}/widget/local-state/logs" pmo_working_state_path logs
ccfg 'governed_homes = "widget"'; hcfg "claude_workspace_root = \"${W}\""
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" CLAUDE_WORKSPACE_ROOT="" chk_fail "8020-D split roots: D6 — the key in HOME's toml only is not read by the governed arm" 3 \
  "no workspace root" pmo_working_state_path logs
# D7: the refusal's stated scope — the embargoed arm reading a non-empty switch, and
# --home governed with no --repo while the switch is empty; each with its control.
ccfg 'governed_homes = "widget"'; hcfg ""
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" CLAUDE_WORKSPACE_ROOT="" chk_fail "8020-D split roots: D7 — a no-argument embargoed call reading a non-empty switch is refused too" 3 \
  "no workspace root" pmo_working_state_path release-runs --run-class leak-risk --repo "${W1}"
ccfg 'governed_homes = "widget"' "claude_workspace_root = \"${W}\""
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" CLAUDE_WORKSPACE_ROOT="" chk "8020-D split roots: D7 — control — with the config root's claude_workspace_root the embargoed call resolves" 0 \
  "${EMB}/release-runs" pmo_working_state_path release-runs --run-class leak-risk --repo "${W1}"
ccfg ""
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" CLAUDE_WORKSPACE_ROOT="" chk_fail "8020-D split roots: D7 — with the switch empty, --home governed and no --repo is refused too" 3 \
  "no workspace root" pmo_working_state_path logs --home governed
ccfg "claude_workspace_root = \"${W}\""
HOME="${SH}" PMO_PLATFORM_CONFIG_ROOT="${SC}" CLAUDE_WORKSPACE_ROOT="" chk "8020-D split roots: D7 — control — with the config root's claude_workspace_root that call resolves" 0 \
  "${W}/widget/local-state/logs" pmo_working_state_path logs --home governed
unset PMO_SRC_ROOT

# =====================================================================================
printf '\n8020-PR1 deploy.sh refusal — a refused event-log path is never a benign SKIP\n'
DEPLOY="${REPO_ROOT}/core/deploy/deploy.sh"
DE_TEXT="$(sed -n '/^_de_compute_verdict() {/,/^}/p' "${DEPLOY}")"
pin "8020-PR1 deploy.sh refusal: the gate engine extracts with exactly one closing brace" "$(printf '%s\n' "${DE_TEXT}" | grep -c '^}$')" "1"
A1N="$(grep -c '^    local c19_evals_dir=' "${DEPLOY}")"
A2N="$(grep -c '^    elif \[\[ ! -f "\$c19_write_log" \]\]; then$' "${DEPLOY}")"
pin "8020-PR1 deploy.sh refusal: each Check 19 window anchor occurs exactly once" "${A1N}:${A2N}" "1:1"
C19_TEXT="$(awk '/^    local c19_evals_dir=/{on=1} /^    elif \[\[ ! -f "\$c19_write_log" \]\]; then$/{on=0} on{print}' "${DEPLOY}")"
pr1_engine() { # pr1_engine <function text> — the verdict line, run from the repository root
  printf '%s\n' "$1" > "${FX}/de.sh"
  ( cd "${REPO_ROOT}" || exit 1; unset DE_LOG DE_RELEASE_LOG DE_ASSERTED; . "${FX}/de.sh"; _de_compute_verdict lifecycle 2>/dev/null )
}
pr1_c19() { # pr1_c19 <window text> — the Check 19 window's log and flag lines
  { printf 'c19_run() {\n'; printf '%s\n' "$1"; printf '    fi\n}\n'; } > "${FX}/c19.sh"
  ( cd "${REPO_ROOT}" || exit 1
    log() { printf 'LOG:%s\n' "$*"; }
    flag_warn_or_issue() { printf 'FLAG:%s:%s\n' "$1" "$2"; }
    . "${FX}/c19.sh"; c19_run 2>/dev/null )
}
export CLAUDE_WORKSPACE_ROOT="${FX}/pr1"
cfg 'governed_homes = "a/b"'
v="$(pr1_engine "${DE_TEXT}")"
case "${v}" in "UNRESOLVED "*) report "8020-PR1 deploy.sh refusal: PR1-a gate engine, refused → UNRESOLVED" 1 ;; *) report "8020-PR1 deploy.sh refusal: PR1-a gate engine, refused → UNRESOLVED" 0 "got '${v}'" ;; esac
v="$(DECISION_EMISSION_CUTOVER_SLUG=__none__ pr1_engine "${DE_TEXT}")"
pin "8020-PR1 deploy.sh refusal: PR1-c refused but dormant — the dormant sentinel wins" "${v}" "SKIP decision-emission gate dormant (DECISION_EMISSION_CUTOVER_SLUG=__none__)"
c19="$(pr1_c19 "${C19_TEXT}")"
nflag="$(printf '%s\n' "${c19}" | grep -c 'FLAG:pipeline-event-log-integrity:path-resolution failure: core/deploy/lib-instance-path.sh refused')"
nskip="$(printf '%s\n' "${c19}" | grep -c 'SKIP:')"
pin "8020-PR1 deploy.sh refusal: PR1-d Check 19, refused → one flag line, no SKIP" "${nflag}:${nskip}" "1:0"
cfg_clear
v="$(pr1_engine "${DE_TEXT}")"
pin "8020-PR1 deploy.sh refusal: PR1-b gate engine, switch absent → today's SKIP text" "${v}" \
  "SKIP no event log at ${FX}/pr1/pmo-instance/evals/results/pipeline-event-log.md (operator-instance state — fresh install / CI; nothing to assert)"
c19="$(pr1_c19 "${C19_TEXT}")"
nflag="$(printf '%s\n' "${c19}" | grep -c 'FLAG:')"
nskip="$(printf '%s\n' "${c19}" | grep -c "SKIP:  no event log at ${FX}/pr1/pmo-instance/evals/results/pipeline-event-log.md")"
pin "8020-PR1 deploy.sh refusal: PR1-e Check 19, switch absent → no flag, today's SKIP" "${nflag}:${nskip}" "0:1"
cfg 'governed_homes = "a/b"'
v="$(pr1_engine "${DE_TEXT// || de_unresolved=1/}")"
case "${v}" in "UNRESOLVED "*) report "8020-PR1 deploy.sh refusal: PR1-f mutation — without the gate's check, PR1-a must fail" 0 "the mutated engine still printed UNRESOLVED: a broken probe" ;;
  *) report "8020-PR1 deploy.sh refusal: PR1-f mutation — without the gate's check, PR1-a fails" 1 ;; esac
c19="$(pr1_c19 "${C19_TEXT// || c19_unresolved=1/}")"
nflag="$(printf '%s\n' "${c19}" | grep -c 'path-resolution failure: core/deploy/lib-instance-path.sh refused')"
if [ "${nflag}" = 0 ]; then report "8020-PR1 deploy.sh refusal: PR1-f mutation — without Check 19's check, PR1-d fails" 1
else report "8020-PR1 deploy.sh refusal: PR1-f mutation — without Check 19's check, PR1-d must fail" 0 "the mutated window still flagged: a broken probe"; fi
cfg_clear
unset CLAUDE_WORKSPACE_ROOT
PR1G_ALL='pmo_evals_results_path'
PR1G_OK='pmo_evals_results_path[^)]*\)" *\|\| '
pr1g() { grep -v '^[[:space:]]*#' "$1" | grep -cE "$2"; }
pin "8020-PR1 deploy.sh refusal: PR1-g exactly two non-comment lines name the event-log resolver, both checked" \
  "$(pr1g "${DEPLOY}" "${PR1G_ALL}"):$(pr1g "${DEPLOY}" "${PR1G_OK}")" "2:2"
sed -e 's/)" || de_unresolved=1/)"/' -e 's/)" || c19_unresolved=1/)"/' "${DEPLOY}" > "${FX}/deploy-mutated.sh"
pin "8020-PR1 deploy.sh refusal: PR1-g sensitivity — the same predicate on an unchecked copy counts 0" "$(pr1g "${FX}/deploy-mutated.sh" "${PR1G_OK}")" "0"

# =====================================================================================
printf '\nCIAC-3 default-off — the switch ships off, and nothing tells an operator to set it\n'
ADR_FILES="$(ls "${REPO_ROOT}"/core/ADRs/ADR-*-class-homes-switch-and-designation.md 2>/dev/null)"
pin "CIAC-3 default-off: exactly one decision record carries the contract" "$(printf '%s\n' "${ADR_FILES}" | grep -c 'class-homes-switch-and-designation')" "1"
pin "CIAC-3 default-off: the template ships the switch empty" "$(grep -cx 'governed_homes = ""' "${REPO_ROOT}/core/config/operator.toml.template")" "1"
pin "CIAC-3 default-off: the schema declares it opt-in with an empty default" \
  "$(awk '/"key": "governed_homes"/{on=1} on && /"delivery": "opt-in"/{d=1} on && /"default": ""/{e=1} on && /^[[:space:]]*}/{on=0} END{print d+0 ":" e+0}' \
     "${REPO_ROOT}/core/config/operator-toml-schema.json")" "1:1"
CIAC3_SET='governed_homes[[:space:]]*=[[:space:]]*"[^"]'
CIAC3_IMP='(^|[.!?:;][[:space:]]+|^[[:space:]]*#[[:space:]]*|^[[:space:]]*[-*|][[:space:]]*)(Set|Add|List|Flip|Enable)[[:space:]]+[^.]*governed_homes'
CIAC3_N=0; CIAC3_SEEN=0
for f in core/deploy/lib-instance-path.sh core/config/operator.toml.template core/config/operator-toml-schema.json \
         core/standards/instance-data-placement-standard.md docs/platform-config-reference.md core/schemas/platform-config-schema.md \
         core/ADRs/README.md ${ADR_FILES}; do
  case "${f}" in /*) p="${f}" ;; *) p="${REPO_ROOT}/${f}" ;; esac
  if [ -f "${p}" ]; then
    CIAC3_SEEN=$((CIAC3_SEEN + 1))
    CIAC3_N=$((CIAC3_N + $(grep -cE "${CIAC3_SET}" "${p}") + $(grep -cE "${CIAC3_IMP}" "${p}")))
  fi
done
pin "CIAC-3 default-off: the scan read all eight surfaces" "${CIAC3_SEEN}" "8"
pin "CIAC-3 default-off: no non-empty assignment and no imperative to set the switch" "${CIAC3_N}" "0"
printf '# Set governed_homes = "pmo-platform" to cut over.\n' > "${FX}/ciac3-planted.txt"
pin "CIAC-3 default-off: SENSITIVITY — a planted flip instruction is flagged by both patterns" \
  "$(grep -cE "${CIAC3_SET}" "${FX}/ciac3-planted.txt"):$(grep -cE "${CIAC3_IMP}" "${FX}/ciac3-planted.txt")" "1:1"

# =====================================================================================
# The routed release tools (#8021). Every arm runs inside the file-level sandbox; each tool
# runs from a tree copy under $FX; every path value is appended to the containment ledger;
# every writer's payload carries the run's nonce (8020-AC8 / CIAC-4 below read both).
# =====================================================================================
c8_pin() { # <label> <got> <want> — a pin whose path value also enters the ledger
  pin "$1" "$2" "$3"
  case "$2" in "${FX}"/*) printf '%s\n' "$2" >> "${FX}/ledger" ;; esac
}
c8_has() { case "$2" in *"$3"*) report "$1" 1 ;; *) report "$1" 0 "${4:-got '$2'}" ;; esac; }
# c8_sw <switch|""> [NAME=value ...] <cmd...> — a subshell with the switch-set environment:
# the fixture repository's workspace root, the given switch value, the given assignments.
c8_sw() {
  local sw="$1"; shift
  (
    c8_clean_env
    export CLAUDE_WORKSPACE_ROOT="${W}"
    if [ -n "${sw}" ]; then printf 'governed_homes = "%s"\n' "${sw}" > "${C8CFG}"; fi
    while [ $# -gt 0 ]; do case "$1" in [A-Z]*=*) export "$1"; shift ;; *) break ;; esac; done
    "$@"
  )
}
C8_HEAD="${C8}/trees/head"
C8OK=1; c8_tree "${REPO_ROOT}" "${C8_HEAD}" || C8OK=0
report "8021 fixture: the head tree (the nine tools and what they read) copied under the fixture root" "${C8OK}"

# =====================================================================================
printf '\nCIAC-1 switch-off parity — each routed tool, each rung it honors today, against a literal\n'
while IFS='|' read -r c8t c8s c8k c8w; do
  [ -n "${c8t}" ] || continue
  c8_pin "CIAC-1 switch-off parity: ${c8t} ${c8s} [${c8k}]" "$(c8_row "${C8_HEAD}" "${c8t}" "${c8s}" "${c8k}")" "$(c8_val "${c8w}")"
done <<EOF
${C8_ROWS}
EOF
# Functional cases: the real tools, run end to end on planted fixtures.
c8_v="$(c8_closeout_case "${C8_HEAD}")"
c8_has "CIAC-1 switch-off parity: closeout --check-paths exits 0 (gh at a standard path is its precondition)" "${c8_v}" "rc=0 "
c8_v="$(c8_integrity_case "${C8_HEAD}")"
c8_has "CIAC-1 switch-off parity: integrity --surface=both over the fixtures at the default-tier roots exits 0" "${c8_v}" "rc=0 "
c8_v="$(c8_register_case "${C8_HEAD}")"
c8_has "CIAC-1 switch-off parity: the register render exits 0 seeded by the fixture triple" "${c8_v}" "rc=0 seeded "
c8_rd="$(c8_rollup_case "${C8_HEAD}" default)"; c8_ro="$(c8_rollup_case "${C8_HEAD}" override)"
pin "CIAC-1 switch-off parity: rollup --emit through the default-tier roots equals the run through both FINOPS_* overrides" "${c8_rd}" "${c8_ro}"
case "${c8_rd}" in "rc=0 lineage=0 "*|"rc=0 lineage=? "*) report "CIAC-1 switch-off parity: that roll-up carries a hub-state-lineage record" 0 "${c8_rd}" ;;
  "rc=0 lineage="*) report "CIAC-1 switch-off parity: that roll-up carries a hub-state-lineage record" 1 ;;
  *) report "CIAC-1 switch-off parity: that roll-up carries a hub-state-lineage record" 0 "${c8_rd}" ;; esac
C8_TOK_CT='T_GO=2026-02-02T09:00:00Z; T_DEPLOY=2026-02-02T09:47:00Z; delta=2820s'
for c8_r in default E W; do
  pin "CIAC-1 switch-off parity: cycle-time reads the log at the ${c8_r} rung" "$(c8_consumer_case "${C8_HEAD}" compute-cycle-time "${c8_r}")" "${C8_TOK_CT}"
  pin "CIAC-1 switch-off parity: DORA reads the log at the ${c8_r} rung" "$(c8_consumer_case "${C8_HEAD}" compute-dora-metrics "${c8_r}")" "df=1"
  pin "CIAC-1 switch-off parity: synthesis reads the log at the ${c8_r} rung" "$(c8_consumer_case "${C8_HEAD}" synthesize-release-learnings "${c8_r}")" "source-events=1"
done
for c8_t in compute-cycle-time compute-dora-metrics synthesize-release-learnings; do
  c8_v="$(c8_consumer_case "${C8_HEAD}" "${c8_t}" E default)"
  case "${c8_v}" in "${C8_TOK_CT}"|df=1|source-events=1) report "CIAC-1 switch-off parity: control — ${c8_t} with EVALS_RESULTS_PATH set and the log only at the default misses it" 0 "got ${c8_v}" ;;
    *) report "CIAC-1 switch-off parity: control — ${c8_t} with EVALS_RESULTS_PATH set and the log only at the default misses it" 1 ;; esac
done
# The perturbation control: the same default-tier rows on a copy whose resolver leaves are
# perturbed must mismatch for EVERY tool. A tool with no mismatch is a broken probe.
c8_counts="$(c8_tree "${REPO_ROOT}" "${C8}/trees/pert" --perturb)"
c8_n0=0; for c8_c in ${c8_counts}; do [ "${c8_c}" -ge 1 ] || c8_n0=$((c8_n0 + 1)); done
pin "CIAC-1 switch-off parity: the head resolver spells each perturbed leaf (hub-state releases/registers evals/results: ${c8_counts})" "${c8_n0}" "0"
for c8_t in automated-closeout check-event-record-integrity produce-learnings-register rollup-attribution append-pipeline-event query-pipeline-event; do
  c8_miss=0
  while IFS='|' read -r c8a c8s c8k c8w; do
    [ "${c8a}" = "${c8_t}" ] && [ "${c8k}" = "-" ] || continue
    [ "$(c8_row "${C8_HEAD}" "${c8a}" "${c8s}" -)" = "$(c8_row "${C8}/trees/pert" "${c8a}" "${c8s}" -)" ] || c8_miss=$((c8_miss + 1))
  done <<EOF
${C8_ROWS}
EOF
  if [ "${c8_miss}" -ge 1 ]; then report "CIAC-1 switch-off parity: CONTROL — ${c8_t} default-tier rows mismatch on the perturbed resolver (${c8_miss})" 1
  else report "CIAC-1 switch-off parity: CONTROL — ${c8_t} default-tier rows mismatch on the perturbed resolver" 0 "0 mismatches: a broken probe"; fi
done
for c8_t in compute-cycle-time compute-dora-metrics synthesize-release-learnings; do
  if [ "$(c8_consumer_case "${C8_HEAD}" "${c8_t}" default)" != "$(c8_consumer_case "${C8}/trees/pert" "${c8_t}" default)" ]; then
    report "CIAC-1 switch-off parity: CONTROL — ${c8_t} default-tier token mismatches on the perturbed resolver" 1
  else report "CIAC-1 switch-off parity: CONTROL — ${c8_t} default-tier token mismatches on the perturbed resolver" 0 "0 mismatches: a broken probe"; fi
done
# The dump's consumer lines (C8_HASH=1) carry the whole stdout, hashed after the clock fields
# are normalized, and whether stderr stayed silent. Controls: each normalizer meets its field
# in the raw output; and a copy whose synthesis prints one more stdout line, and whose DORA
# writes one stderr line, keeps the token the suite pins but changes the dump's line.
for c8_t in compute-cycle-time compute-dora-metrics synthesize-release-learnings; do
  c8_v="$(C8_HASH=1 c8_consumer_case "${C8_HEAD}" "${c8_t}" default)"
  case "${c8_v}" in *" out-sha256="?*" stderr=empty") report "CIAC-1 switch-off parity: the dump's ${c8_t} line hashes stdout and reads stderr silent" 1 ;;
    *) report "CIAC-1 switch-off parity: the dump's ${c8_t} line hashes stdout and reads stderr silent" 0 "got ${c8_v}" ;; esac
  case "${c8_t}" in
    compute-dora-metrics) pin "CIAC-1 switch-off parity: the dump normalizes DORA's window_ending (raw:normalized)" \
      "$(grep -c -F '"window_ending": "20' "${C8}/.cout"):$(c8_cnorm < "${C8}/.cout" | grep -c -F '"window_ending": "<NOW>"')" "1:1" ;;
    synthesize-release-learnings) pin "CIAC-1 switch-off parity: the dump normalizes synthesis's Synthesized-at stamp (raw:normalized)" \
      "$(grep -c -F '**Synthesized at:** 20' "${C8}/.cout"):$(c8_cnorm < "${C8}/.cout" | grep -c -F '**Synthesized at:** <NOW>')" "1:1" ;;
  esac
done
c8_mc="${C8}/trees/mut-consumers"; C8OK=1; c8_tree "${REPO_ROOT}" "${c8_mc}" >/dev/null || C8OK=0
c8_f="$(c8_tool "${c8_mc}" synthesize-release-learnings)"
awk '{ print } index($0, "echo \"**Synthesized at:** $now_iso\"") > 0 { print "  echo \"fx-extra-line\"" }' "${c8_f}" > "${c8_f}.m" && mv "${c8_f}.m" "${c8_f}" || C8OK=0
c8_g="$(c8_tool "${c8_mc}" compute-dora-metrics)"
awk '{ print } index($0, "NOW_ISO=\"$(date -u") == 1 { print "echo fx-stderr-line >&2" }' "${c8_g}" > "${c8_g}.m" && mv "${c8_g}.m" "${c8_g}" || C8OK=0
pin "CIAC-1 switch-off parity: precondition — one stdout line planted in synthesis, one stderr line in DORA" \
  "${C8OK}:$(grep -c -F 'fx-extra-line' "${c8_f}"):$(grep -c -F 'fx-stderr-line' "${c8_g}")" "1:1:1"
for c8_t in compute-dora-metrics synthesize-release-learnings; do
  c8_a="$(c8_consumer_case "${C8_HEAD}" "${c8_t}" default)"; c8_b="$(c8_consumer_case "${c8_mc}" "${c8_t}" default)"
  c8_ha="$(C8_HASH=1 c8_consumer_case "${C8_HEAD}" "${c8_t}" default)"; c8_hb="$(C8_HASH=1 c8_consumer_case "${c8_mc}" "${c8_t}" default)"
  if [ "${c8_a}" = "${c8_b}" ] && [ "${c8_ha}" != "${c8_hb}" ]; then
    report "CIAC-1 switch-off parity: CONTROL — a ${c8_t} change its token cannot see changes the dump's line" 1
  else report "CIAC-1 switch-off parity: CONTROL — a ${c8_t} change its token cannot see changes the dump's line" 0 "token '${c8_a}' / '${c8_b}'; dump '${c8_ha}' / '${c8_hb}'"; fi
done

# =====================================================================================
printf '\nCIAC-2 single resolution site — no routed tool builds or reads a home itself\n'
# (a) leaf scan, (b) idiom scan and (e) key scan over the tools' non-comment lines; the
# self-test literals and the out-of-scope store arm are excluded by DECLARED region, each
# region found exactly once and non-empty (D-2).
C8_SCAN_PY='
import re, sys
LEAF = r"(pmo-instance|hub-state|evals/results|releases/registers)"
F1 = re.compile(r"/" + LEAF + r"(?![A-Za-z0-9_-])")
F2 = re.compile(r"=[\"\x27]?" + LEAF + r"[\"\x27]?(?=\s|;|$)")
KEY = re.compile(r"operator_instance_(hub_state|evals_results)_path")
IDIOM = re.compile(r"\$\{[A-Za-z_]+:-\$\(pmo_|local [A-Za-z_]+=\"\$\(pmo_working")
SELFIF = "if [[ \"$SELF_TEST\" == \"true\" ]]; then"
REGIONS = {
  "automated-closeout.sh": [("self_test() {", "}")],
  "rollup-attribution.sh": [("self_test() {", "}"), ("resolve_store() {", "}")],
  "produce-learnings-register.sh": [(SELFIF, "fi")],
  "append-pipeline-event.sh": [(SELFIF, "fi")],
  "check-event-record-integrity.sh": [(SELFIF, "fi")],
}
for path in sys.argv[1:]:
    name = path.rsplit("/", 1)[-1]
    if "::" in path:
        path, name = path.split("::")
    lines = open(path, encoding="utf-8").read().split("\n")
    regs, bad = [], 0
    for s, e in REGIONS.get(name, []):
        idx = [i for i, l in enumerate(lines) if l == s]
        end = None
        if len(idx) == 1:
            end = next((k for k in range(idx[0] + 1, len(lines)) if lines[k] == e), None)
        if len(idx) != 1 or end is None or end - idx[0] < 2:
            bad += 1
            continue
        regs.append((idx[0], end, s))
    leaf_out = leaf_store = key_out = idiom = 0
    for i, l in enumerate(lines):
        if l.lstrip().startswith("#"):
            continue
        r = next((s for a, b, s in regs if a <= i <= b), None)
        if F1.search(l) or F2.search(l):
            if r is None:
                leaf_out += 1
                print("LEAF %s:%d %s" % (name, i + 1, l.strip()))
            elif r == "resolve_store() {":
                leaf_store += 1
        if KEY.search(l) and r is None:
            key_out += 1
            print("KEY %s:%d %s" % (name, i + 1, l.strip()))
        if IDIOM.search(l):
            idiom += 1
            print("IDIOM %s:%d %s" % (name, i + 1, l.strip()))
    print("COUNT %s leaf_out=%d leaf_store=%d key_out=%d idiom=%d regions=%d/%d" % (
        name, leaf_out, leaf_store, key_out, idiom, len(regs), len(REGIONS.get(name, []))))
'
C8_PY="/usr/bin/python3"; [ -x "${C8_PY}" ] || C8_PY="python3"
c8_scan() { "${C8_PY}" -I -c "${C8_SCAN_PY}" "$@"; }
c8_field() { awk -v k="$2=" '{ for (i = 1; i <= NF; i++) if (index($i, k) == 1) s += substr($i, length(k) + 1) } END { print s + 0 }' <<<"$1"; }
C8_NINE=""; for c8_t in automated-closeout check-event-record-integrity produce-learnings-register rollup-attribution \
  append-pipeline-event query-pipeline-event compute-cycle-time compute-dora-metrics synthesize-release-learnings; do
  C8_NINE="${C8_NINE} $(c8_tool "${REPO_ROOT}" "${c8_t}")"
done
C8_FOUR="$(c8_tool "${REPO_ROOT}" automated-closeout) $(c8_tool "${REPO_ROOT}" check-event-record-integrity) $(c8_tool "${REPO_ROOT}" produce-learnings-register) $(c8_tool "${REPO_ROOT}" rollup-attribution)"
# shellcheck disable=SC2086
c8_out="$(c8_scan ${C8_NINE})"
pin "CIAC-2 single resolution site: (a) the scan read the nine tools" "$(grep -c '^COUNT ' <<<"${c8_out}")" "9"
pin "CIAC-2 single resolution site: (a) every declared region is found once and non-empty (6 regions)" \
  "$(awk '/^COUNT /{ split($NF, r, "[=/]"); got += r[2]; want += r[3] } END { print got ":" want }' <<<"${c8_out}")" "6:6"
pin "CIAC-2 single resolution site: (a) no assembled home leaf outside the regions" "$(c8_field "${c8_out}" leaf_out)" "0" \
  "$(grep '^LEAF ' <<<"${c8_out}" | tr '\n' ' ')"
pin "CIAC-2 single resolution site: (a) exactly one leaf inside the rollup's out-of-scope store arm" "$(c8_field "${c8_out}" leaf_store)" "1"
# shellcheck disable=SC2086
c8_out4="$(c8_scan ${C8_FOUR})"
pin "CIAC-2 single resolution site: (e) no code-routed tool names a member override key outside its regions" "$(c8_field "${c8_out4}" key_out)" "0" \
  "$(grep '^KEY ' <<<"${c8_out4}" | tr '\n' ' ')"
pin "CIAC-2 single resolution site: (b) no code-routed tool carries a swallow idiom" "$(c8_field "${c8_out4}" idiom)" "0" \
  "$(grep '^IDIOM ' <<<"${c8_out4}" | tr '\n' ' ')"
# Controls on planted copies of the integrity check (a fixture copy; the tool is not touched).
c8_int="$(c8_tool "${REPO_ROOT}" check-event-record-integrity)"; c8_pl="${C8}/plant"; mkdir -p "${c8_pl}"
c8_plant() { # <after-line-prefix> <planted line> <out> — insert one line after the first line that starts with the prefix
  awk -v a="$1" -v l="$2" '{ print } !d && index($0, a) == 1 { print l; d = 1 }' "${c8_int}" > "$3"
}
c8_plant 'WRITE_LOG="$EVALS_RESULTS_PATH/' 'X="${WS}/pmo-instance/hub-state"' "${c8_pl}/leaf-out.sh"
c8_plant 'if [[ "$SELF_TEST" == "true" ]]; then' 'X="${WS}/pmo-instance/hub-state"' "${c8_pl}/leaf-in.sh"
c8_plant 'WRITE_LOG="$EVALS_RESULTS_PATH/' '# X="${WS}/pmo-instance/hub-state"' "${c8_pl}/leaf-comment.sh"
c8_plant 'WRITE_LOG="$EVALS_RESULTS_PATH/' "_x=\$(/usr/bin/grep -m1 -E '^operator_instance_hub_state_path' f || true)" "${c8_pl}/key.sh"
c8_plant 'WRITE_LOG="$EVALS_RESULTS_PATH/' 'HUB_STATE_PATH="${HUB_STATE_PATH:-$(pmo_working_state_path release-runs)}"' "${c8_pl}/idiom.sh"
c8_n="$(c8_scan "${c8_pl}/leaf-out.sh::check-event-record-integrity.sh")"
pin "CIAC-2 single resolution site: (a) SENSITIVITY — a leaf planted outside the region is flagged" "$(c8_field "${c8_n}" leaf_out)" "1"
c8_n="$(c8_scan "${c8_pl}/leaf-in.sh::check-event-record-integrity.sh")"
pin "CIAC-2 single resolution site: (a) SPECIFICITY — the same leaf planted inside the self-test region is not" "$(c8_field "${c8_n}" leaf_out)" "0"
c8_n="$(c8_scan "${c8_pl}/leaf-comment.sh::check-event-record-integrity.sh")"
pin "CIAC-2 single resolution site: (a) SPECIFICITY — a planted comment line is not" "$(c8_field "${c8_n}" leaf_out)" "0"
c8_n="$(c8_scan "${c8_pl}/key.sh::check-event-record-integrity.sh")"
pin "CIAC-2 single resolution site: (e) SENSITIVITY — an inline override-key read is flagged" "$(c8_field "${c8_n}" key_out)" "1"
c8_n="$(c8_scan "${c8_pl}/idiom.sh::check-event-record-integrity.sh")"
pin "CIAC-2 single resolution site: (b) SENSITIVITY — a planted \${X:-\$(pmo_…)} capture is flagged" "$(c8_field "${c8_n}" idiom)" "1"

# (c) the eight call sites, each exactly once.
c8_site() { pin "CIAC-2 single resolution site: (c) $1 calls '$3' exactly once" "$(grep -c -F -- "$3" "$(c8_tool "${REPO_ROOT}" "$2")")" "1"; }
c8_site closeout automated-closeout 'pmo_working_state_path_for "$WORKSPACE_ROOT" release-runs --repo "$REPO_ROOT"'
c8_site integrity check-event-record-integrity 'pmo_working_state_path release-runs --repo "$REPO_ROOT"'
c8_site integrity check-event-record-integrity 'pmo_evals_results_path --repo "$REPO_ROOT"'
c8_site register produce-learnings-register 'pmo_working_state_path registers --repo "$REPO_ROOT"'
c8_site rollup rollup-attribution 'pmo_working_state_path_for "$(workspace_root)" release-runs --repo "$_rl_src"'
c8_site rollup rollup-attribution 'pmo_working_state_path_for "$(workspace_root)" event-log --repo "$_rl_src"'
c8_site append append-pipeline-event 'pmo_evals_results_path --repo "$REPO_ROOT"'
c8_site query query-pipeline-event 'pmo_evals_results_path --repo "$REPO_ROOT"'

# (h) the positive call-site form: each resolver call line, and each outermost consumer of a
# resolving function, carries its check on the line or its continuation, and none is a
# `local x="$(…)"` capture or a "$(pmo_…)/leaf" composition.
C8_FORM_PY='
import re, sys
CHECK = re.compile(r"\|\|\s*(exit|return|die|\{)")
BAN = re.compile(r"local [A-Za-z_]+=\"\$\(|\"\$\(pmo_[^)]*\)/")
bad = 0
for spec in sys.argv[1:]:
    path, needle = spec.split("::", 1)
    lines = open(path, encoding="utf-8").read().split("\n")
    hits = [i for i, l in enumerate(lines) if needle in l and not l.lstrip().startswith("#")]
    if len(hits) != 1:
        print("MISSING %s %r (%d)" % (path.rsplit("/", 1)[-1], needle, len(hits))); bad += 1; continue
    i = hits[0]; seg = lines[i]
    while seg.rstrip().endswith("\\") and i + 1 < len(lines):
        i += 1; seg += "\n" + lines[i]
    if not CHECK.search(seg) or BAN.search(seg):
        print("UNCHECKED %s:%d %s" % (path.rsplit("/", 1)[-1], hits[0] + 1, lines[hits[0]].strip())); bad += 1
print("FORM-BAD %d" % bad)
'
c8_form() { "${C8_PY}" -I -c "${C8_FORM_PY}" "$@"; }
c8_C="$(c8_tool "${REPO_ROOT}" automated-closeout)"; c8_I="${c8_int}"; c8_R="$(c8_tool "${REPO_ROOT}" produce-learnings-register)"
c8_U="$(c8_tool "${REPO_ROOT}" rollup-attribution)"; c8_A="$(c8_tool "${REPO_ROOT}" append-pipeline-event)"; c8_Q="$(c8_tool "${REPO_ROOT}" query-pipeline-event)"
c8_out="$(c8_form \
  "${c8_C}::pmo_working_state_path_for \"\$WORKSPACE_ROOT\" release-runs --repo \"\$REPO_ROOT\"" \
  "${c8_I}::pmo_working_state_path release-runs --repo \"\$REPO_ROOT\"" \
  "${c8_I}::pmo_evals_results_path --repo \"\$REPO_ROOT\"" \
  "${c8_R}::pmo_working_state_path registers --repo \"\$REPO_ROOT\"" \
  "${c8_U}::pmo_working_state_path_for \"\$(workspace_root)\" release-runs --repo \"\$_rl_src\"" \
  "${c8_U}::pmo_working_state_path_for \"\$(workspace_root)\" event-log --repo \"\$_rl_src\"" \
  "${c8_A}::pmo_evals_results_path --repo \"\$REPO_ROOT\"" \
  "${c8_Q}::pmo_evals_results_path --repo \"\$REPO_ROOT\"" \
  "${c8_U}::hub_dir=\"\$(resolve_hub_state_dir)\"" \
  "${c8_U}::log=\"\$(resolve_event_log)\"" \
  "${c8_R}::  resolve_target_path ||" \
  "${c8_R}::TARGET=\"\$(resolve_target_path)\"")"
pin "CIAC-2 single resolution site: (h) all twelve capture lines carry their check, and none is a banned shape" "$(tail -1 <<<"${c8_out}")" "FORM-BAD 0" \
  "$(grep -v '^FORM-BAD' <<<"${c8_out}" | tr '\n' ' ')"
sed 's#dir="$(pmo_working_state_path registers --repo "$REPO_ROOT")" || return 1#dir="$(pmo_working_state_path registers --repo "$REPO_ROOT")"#' "${c8_R}" > "${c8_pl}/form.sh"
pin "CIAC-2 single resolution site: (h) SENSITIVITY — a planted copy whose capture lost its check is flagged" \
  "$(c8_form "${c8_pl}/form.sh::pmo_working_state_path registers --repo \"\$REPO_ROOT\"" | tail -1)" "FORM-BAD 1"

# (d) the follow arm: perturbing the resolver's leaves moves every routed surface.
c8_out="$(c8_follow "${REPO_ROOT}")"
pin "CIAC-2 single resolution site: (d) every routed surface FOLLOWS the resolver (11 surfaces)" \
  "$(grep -c '^FOLLOWS' <<<"${c8_out}"):$(grep -c '^SPELLS' <<<"${c8_out}")" "11:0" "$(grep '^SPELLS' <<<"${c8_out}" | tr '\n' ' ')"
c8_out="$(c8_follow "${REPO_ROOT}" plant)"
pin "CIAC-2 single resolution site: (d) CONTROL — a register copy that spells its folder inline reads SPELLS" \
  "$(grep -c -F "$(printf 'SPELLS\tproduce-learnings-register:registers')" <<<"${c8_out}")" "1"
# (f) the key-perturbation follow: renaming the member override keys in the copied resolver
# makes each code-routed tool LOSE its operator.toml-key rung. A tool still reading the key
# itself would keep it (SPELLS).
c8_tree "${REPO_ROOT}" "${C8}/trees/keys" --perturb-keys >/dev/null
for c8_spec in automated-closeout:release-runs check-event-record-integrity:release-runs check-event-record-integrity:event-log \
               rollup-attribution:release-runs rollup-attribution:event-log; do
  c8_t="${c8_spec%%:*}"; c8_s="${c8_spec#*:}"
  c8_a="$(c8_row "${C8_HEAD}" "${c8_t}" "${c8_s}" T)"; c8_b="$(c8_row "${C8}/trees/keys" "${c8_t}" "${c8_s}" T)"
  if [ "${c8_a}" != "${c8_b}" ]; then report "CIAC-2 single resolution site: (f) ${c8_spec} FOLLOWS the resolver's key (it loses the T rung)" 1
  else report "CIAC-2 single resolution site: (f) ${c8_spec} FOLLOWS the resolver's key" 0 "SPELLS: the tool reads the key itself (${c8_b})"; fi
done

# (g) refusal rows (#8020's FM-1 rows): with a switch value that breaks the entry grammar, each
# tool exits non-zero, prints no path, writes nothing, and its stderr carries the refusal's own
# text — the resolver's line, or for the three consumers their die naming the query tool's 3
# (erratum E1: a row that exits non-zero without its token FAILs as a precondition miss).
# Control: the same row with the switch absent exits 0.
c8_reset "${HOME}/Claude"
c8_g() { # <label> <tree> <token> <cmd...> — one refusal row under governed_homes = "a/b"
  local label="$1" tree="$2" tok="$3" out rc=0 ok=1; shift 3
  out="$( c8_clean_env; printf 'governed_homes = "a/b"\n' > "${C8CFG}"; "$@" 2>"${C8}/.gerr" )" || rc=$?
  [ "${rc}" != 0 ] || ok=0
  case "${out}" in *"${FX}"*|/*) ok=0 ;; esac
  case "$(cat "${C8}/.gerr")" in *"${tok}"*) ;; *) ok=0 ;; esac
  report "CIAC-2 single resolution site: (g) refusal — ${label}" "${ok}" "rc=${rc} out='${out}' err='$(head -c 300 "${C8}/.gerr")'"
  return 0
}
C8_LIBTOK='lib-instance-path: '; C8_QTOK='query-pipeline-event.sh exited 3'
c8_g "closeout --check-paths" "${C8_HEAD}" "${C8_LIBTOK}" /bin/bash "$(c8_tool "${C8_HEAD}" automated-closeout)" --check-paths
c8_g "integrity --version" "${C8_HEAD}" "${C8_LIBTOK}" /bin/bash "$(c8_tool "${C8_HEAD}" check-event-record-integrity)" --version
c8_g "register --print-path" "${C8_HEAD}" "${C8_LIBTOK}" /bin/bash "$(c8_tool "${C8_HEAD}" produce-learnings-register)" v0.00 --print-path
c8_g "register --apply" "${C8_HEAD}" "${C8_LIBTOK}" /bin/bash "$(c8_tool "${C8_HEAD}" produce-learnings-register)" v0.00 \
  --triple-file "${C8}/fixtures/triple.md" --close-date 2026-01-15 --apply
pin "CIAC-2 single resolution site: (g) refusal — the register --apply wrote no register (today's target is absent)" \
  "$([ -e "${HOME}/Claude/pmo-instance/releases/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md" ] && echo written)" ""
C8_APPEND_ARGS="--version fx-rel --stage 13 --event-type decision --event-subtype empirical-verification-finding --actor operator --subject milestone:#1 --reversibility CHEAP --outcome resolved"
# shellcheck disable=SC2086
c8_g "append (a real append)" "${C8_HEAD}" "${C8_LIBTOK}" /bin/bash "$(c8_tool "${C8_HEAD}" append-pipeline-event)" ${C8_APPEND_ARGS} --payload "fx-8021-g-${NONCE}"
pin "CIAC-2 single resolution site: (g) refusal — the append wrote no log (today's target is absent)" \
  "$([ -e "${HOME}/Claude/pmo-instance/evals/results/pipeline-event-log.md" ] && echo written)" ""
c8_g "query --count" "${C8_HEAD}" "${C8_LIBTOK}" /bin/bash "$(c8_tool "${C8_HEAD}" query-pipeline-event)" --count
c8_reset "${C8}/gstore"; cp "${C8}/fixtures/usage.jsonl" "${C8}/gstore/usage.jsonl"; c8_h0="$(c8_sha < "${C8}/gstore/usage.jsonl")"
c8_g "rollup --emit" "${C8_HEAD}" "${C8_LIBTOK}" env STORE="${C8}/gstore" /bin/bash "$(c8_tool "${C8_HEAD}" rollup-attribution)" --emit
pin "CIAC-2 single resolution site: (g) refusal — the rollup left its store byte-identical" "$(c8_sha < "${C8}/gstore/usage.jsonl")" "${c8_h0}"
c8_g "cycle-time" "${C8_HEAD}" "${C8_QTOK}" /bin/bash "$(c8_tool "${C8_HEAD}" compute-cycle-time)" --version fx-rel --iso
c8_g "DORA" "${C8_HEAD}" "${C8_QTOK}" /bin/bash "$(c8_tool "${C8_HEAD}" compute-dora-metrics)" --window-occasions 10 --json
c8_g "synthesis" "${C8_HEAD}" "${C8_QTOK}" /bin/bash "$(c8_tool "${C8_HEAD}" synthesize-release-learnings)" --mode per-release --version fx-rel
# Controls: the switch absent, each row exits 0 (the query consumers with the log planted).
c8_ctl() { local label="$1" rc=0; shift; ( c8_clean_env; "$@" ) >/dev/null 2>&1 || rc=$?; pin "CIAC-2 single resolution site: (g) control — ${label}, switch absent, exits 0" "${rc}" "0"; }
c8_ctl "closeout --check-paths" /bin/bash "$(c8_tool "${C8_HEAD}" automated-closeout)" --check-paths
c8_ctl "integrity --version" /bin/bash "$(c8_tool "${C8_HEAD}" check-event-record-integrity)" --version
c8_ctl "register --print-path" /bin/bash "$(c8_tool "${C8_HEAD}" produce-learnings-register)" v0.00 --print-path
# shellcheck disable=SC2086
c8_ctl "append --dry-run" /bin/bash "$(c8_tool "${C8_HEAD}" append-pipeline-event)" ${C8_APPEND_ARGS} --payload "fx-8021-g-${NONCE}" --dry-run
c8_ctl "rollup --emit" env STORE="${C8}/gstore" /bin/bash "$(c8_tool "${C8_HEAD}" rollup-attribution)" --emit
c8_reset "${HOME}/Claude"; mkdir -p "${HOME}/Claude/pmo-instance/evals/results"
cp "${C8}/fixtures/consumer-log.md" "${HOME}/Claude/pmo-instance/evals/results/pipeline-event-log.md"
c8_ctl "query --count" /bin/bash "$(c8_tool "${C8_HEAD}" query-pipeline-event)" --count
c8_ctl "cycle-time" /bin/bash "$(c8_tool "${C8_HEAD}" compute-cycle-time)" --version fx-rel --iso
c8_ctl "DORA" /bin/bash "$(c8_tool "${C8_HEAD}" compute-dora-metrics)" --window-occasions 10 --json
c8_ctl "synthesis" /bin/bash "$(c8_tool "${C8_HEAD}" synthesize-release-learnings)" --mode per-release --version fx-rel
c8_reset "${HOME}/Claude"
# MUTATION controls (the review's two bash-3.2 reproductions): with the outer check deleted from
# the rollup, or the inner one from the register script, the same (g) predicate must FAIL.
c8_mut() { # <tree-name> <tool> <sed expression> — a head-tree copy with one check deleted
  local t="${C8}/trees/$1" f
  c8_tree "${REPO_ROOT}" "${t}" >/dev/null || return 1
  f="$(c8_tool "${t}" "$2")"; sed "$3" "${f}" > "${f}.m" && mv "${f}.m" "${f}"
  printf '%s\n' "${t}"
}
c8_mt="$(c8_mut mut-rollup rollup-attribution 's#hub_dir="$(resolve_hub_state_dir)" || exit 2#hub_dir="$(resolve_hub_state_dir)"#; s#log="$(resolve_event_log)" || exit 2#log="$(resolve_event_log)"#')"
c8_reset "${C8}/mstore"; cp "${C8}/fixtures/usage.jsonl" "${C8}/mstore/usage.jsonl"; c8_h0="$(c8_sha < "${C8}/mstore/usage.jsonl")"
c8_rc=0; ( c8_clean_env; printf 'governed_homes = "a/b"\n' > "${C8CFG}"; STORE="${C8}/mstore" /bin/bash "$(c8_tool "${c8_mt}" rollup-attribution)" --emit ) >/dev/null 2>&1 || c8_rc=$?
if [ "${c8_rc}" = 0 ] || [ "$(c8_sha < "${C8}/mstore/usage.jsonl")" != "${c8_h0}" ]; then
  report "CIAC-2 single resolution site: (g) MUTATION — the rollup without do_emit's check fails the refusal predicate" 1
else report "CIAC-2 single resolution site: (g) MUTATION — the rollup without do_emit's check fails the refusal predicate" 0 "the mutant still refused (rc ${c8_rc}): a broken probe"; fi
c8_mt="$(c8_mut mut-register produce-learnings-register 's#dir="$(pmo_working_state_path registers --repo "$REPO_ROOT")" || return 1#dir="$(pmo_working_state_path registers --repo "$REPO_ROOT")"#')"
c8_rc=0; c8_o="$( c8_clean_env; printf 'governed_homes = "a/b"\n' > "${C8CFG}"; /bin/bash "$(c8_tool "${c8_mt}" produce-learnings-register)" v0.00 --print-path 2>/dev/null )" || c8_rc=$?
if [ "${c8_rc}" = 0 ] || [ -n "${c8_o}" ]; then
  report "CIAC-2 single resolution site: (g) MUTATION — the register script without its inner check fails the refusal predicate (it printed '${c8_o}')" 1
else report "CIAC-2 single resolution site: (g) MUTATION — the register script without its inner check fails the refusal predicate" 0 "the mutant still refused (rc ${c8_rc}): a broken probe"; fi
: > "${C8CFG}"

# =====================================================================================
printf '\n8021-AC3 switch set — each tool reads and writes under the fixture repository'"'"'s /local-state/\n'
# The tools are copied INTO the fixture repository's worktree, so each tool's own REPO_ROOT is
# that worktree and its --repo designates ${W}/widget through its main worktree, exactly as a
# session worktree reaches the main checkout (CD-4). PMO_SRC_ROOT is unset: the rollup finds
# its library through its own checkout. Every row has its control: the switch absent.
G="${W}/widget/local-state"
C8OK=1; c8_tree "${REPO_ROOT}" "${W1}" >/dev/null || C8OK=0
report "8021-AC3 switch set: the tools copied into the fixture repository's worktree" "${C8OK}"
c8_ac3() { # <label> <want-on> <want-off> <tool> <surface>
  c8_pin "8021-AC3 switch set: $1" "$(c8_sw widget c8_witness "${W1}" "$4" | awk -v s="$5=" 'index($0, s) == 1 { print substr($0, length(s) + 1) }')" "$2"
  c8_pin "8021-AC3 switch set: $1 — control, switch absent" "$(c8_sw "" c8_witness "${W1}" "$4" | awk -v s="$5=" 'index($0, s) == 1 { print substr($0, length(s) + 1) }')" "$3"
}
c8_ac3 "closeout release-runs" "${G}/release-runs" "${W}/pmo-instance/hub-state" automated-closeout release-runs
c8_pin "8021-AC3 switch set: closeout honors HUB_STATE_PATH with the switch on" \
  "$(c8_sw widget HUB_STATE_PATH="$(c8_val X)" c8_witness "${W1}" automated-closeout | sed 's/^release-runs=//')" "$(c8_val X)"
c8_ac3 "integrity release-runs" "${G}/release-runs" "${W}/pmo-instance/hub-state" check-event-record-integrity release-runs
c8_ac3 "integrity event-log" "${G}/event-log" "${W}/pmo-instance/evals/results" check-event-record-integrity event-log
c8_reset "${G}/release-runs"; c8_reset "${G}/event-log"
cp -R "${C8_EVREC_SRC}/hub-state-tree/." "${G}/release-runs/" && cp "${C8_EVREC_SRC}/log-m4.md" "${G}/event-log/pipeline-event-log.md"
c8_rc=0; c8_sw widget /bin/bash "$(c8_tool "${W1}" check-event-record-integrity)" --surface=both --since 2020-01-01T00:00:00Z --format=json >/dev/null 2>&1 || c8_rc=$?
pin "8021-AC3 switch set: integrity --surface=both reads the fixtures under local-state/ (rc 0)" "${c8_rc}" "0"
c8_rc=0; c8_sw "" /bin/bash "$(c8_tool "${W1}" check-event-record-integrity)" --surface=both --since 2020-01-01T00:00:00Z --format=json >/dev/null 2>&1 || c8_rc=$?
pin "8021-AC3 switch set: integrity — control, switch absent, finds no surface (rc 2)" "${c8_rc}" "2"
c8_ac3 "register --print-path" "${G}/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md" "${W}/pmo-instance/releases/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md" produce-learnings-register registers
pin "8021-AC3 switch set: register --apply writes under local-state/registers/" \
  "$(c8_sw widget /bin/bash "$(c8_tool "${W1}" produce-learnings-register)" v0.00 --triple-file "${C8}/fixtures/triple.md" --close-date 2026-01-15 --apply 2>/dev/null)" "written"
c8_has "8021-AC3 switch set: the register it wrote carries the fixture triple" "$(cat "${G}/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md" 2>/dev/null)" "S-8021-${NONCE}"
printf '%s\n' "${G}/registers/v0.00_RELEASE_LEARNINGS_REGISTER.md" >> "${FX}/ledger"
c8_ac3 "rollup release-runs" "${G}/release-runs" "${W}/pmo-instance/hub-state" rollup-attribution release-runs
c8_ac3 "rollup event-log" "${G}/event-log/pipeline-event-log.md" "${W}/pmo-instance/evals/results/pipeline-event-log.md" rollup-attribution event-log
c8_pin "8021-AC3 switch set: rollup honors FINOPS_HUB_STATE_DIR with the switch on" \
  "$(c8_sw widget FINOPS_HUB_STATE_DIR="$(c8_val X)" c8_witness "${W1}" rollup-attribution | awk 'index($0, "release-runs=") == 1 { print substr($0, 14) }')" "$(c8_val X)"
c8_reset "${G}/release-runs"; c8_reset "${G}/event-log"
c8_v="$(C8_SWITCH=widget C8_CWR="${W}" c8_rollup_case "${W1}" default "${G}/release-runs" "${G}/event-log/pipeline-event-log.md")"
case "${c8_v}" in "rc=0 lineage=0 "*|"rc=0 lineage=? "*) c8_ok=0 ;; "rc=0 lineage="*) c8_ok=1 ;; *) c8_ok=0 ;; esac
report "8021-AC3 switch set: rollup --emit with the fixtures under local-state/ carries a hub-state-lineage record" "${c8_ok}" "${c8_v}"
c8_v="$(C8_CWR="${W}" c8_rollup_case "${W1}" control)"
case "${c8_v}" in "rc=0 lineage=0 "*) c8_ok=1 ;; *) c8_ok=0 ;; esac
report "8021-AC3 switch set: rollup — control, switch absent, finds no lineage" "${c8_ok}" "${c8_v}"
c8_reset "${G}/event-log"; cp "${C8}/fixtures/consumer-log.md" "${G}/event-log/pipeline-event-log.md"
c8_pin "8021-AC3 switch set: cycle-time reads local-state/event-log" "$(c8_sw widget c8_consumer "${W1}" compute-cycle-time)" "${C8_TOK_CT}"
c8_pin "8021-AC3 switch set: DORA reads local-state/event-log" "$(c8_sw widget c8_consumer "${W1}" compute-dora-metrics)" "df=1"
c8_pin "8021-AC3 switch set: synthesis reads local-state/event-log" "$(c8_sw widget c8_consumer "${W1}" synthesize-release-learnings)" "source-events=1"
c8_reset "${W}/pmo-instance"
for c8_t in compute-cycle-time compute-dora-metrics synthesize-release-learnings; do
  c8_v="$(c8_sw "" c8_consumer "${W1}" "${c8_t}")"
  case "${c8_v}" in "${C8_TOK_CT}"|df=1|source-events=1) c8_ok=0 ;; *) c8_ok=1 ;; esac
  report "8021-AC3 switch set: ${c8_t} — control, switch absent, misses the fixture" "${c8_ok}" "got ${c8_v}"
done
c8_ac3 "append event-log" "${G}/event-log" "${W}/pmo-instance/evals/results" append-pipeline-event event-log
c8_ac3 "query event-log" "${G}/event-log" "${W}/pmo-instance/evals/results" query-pipeline-event event-log
c8_reset "${G}/event-log"
c8_rc=0
# shellcheck disable=SC2086
c8_sw widget /bin/bash "$(c8_tool "${W1}" append-pipeline-event)" ${C8_APPEND_ARGS} --payload "fx-8021-ac3-${NONCE}" --dry-run >/dev/null 2>&1 || c8_rc=$?
pin "8021-AC3 switch set: append --dry-run exits 0" "${c8_rc}" "0"
# shellcheck disable=SC2086
c8_sw widget /bin/bash "$(c8_tool "${W1}" append-pipeline-event)" ${C8_APPEND_ARGS} --payload "fx-8021-ac3-${NONCE}" >/dev/null 2>&1
pin "8021-AC3 switch set: the append lands in local-state/event-log/ (its payload counted once)" \
  "$(grep -c -F "fx-8021-ac3-${NONCE}" "${G}/event-log/pipeline-event-log.md" 2>/dev/null)" "1"
# shellcheck disable=SC2086
c8_sw "" /bin/bash "$(c8_tool "${W1}" append-pipeline-event)" ${C8_APPEND_ARGS} --payload "fx-8021-ac3-ctl-${NONCE}" >/dev/null 2>&1
pin "8021-AC3 switch set: append — control, switch absent, lands in today's folder" \
  "$(grep -c -F "fx-8021-ac3-ctl-${NONCE}" "${W}/pmo-instance/evals/results/pipeline-event-log.md" 2>/dev/null)" "1"
printf '%s\n' "${G}/event-log/pipeline-event-log.md" "${W}/pmo-instance/evals/results/pipeline-event-log.md" >> "${FX}/ledger"
pin "8021-AC3 switch set: query --payload-contains counts the switch-set row" \
  "$(c8_sw widget /bin/bash "$(c8_tool "${W1}" query-pipeline-event)" --payload-contains "fx-8021-ac3-${NONCE}" --count 2>/dev/null)" "1"
pin "8021-AC3 switch set: query — control, switch absent, does not see the switch-set row" \
  "$(c8_sw "" /bin/bash "$(c8_tool "${W1}" query-pipeline-event)" --payload-contains "fx-8021-ac3-${NONCE}" --count 2>/dev/null)" "0"
# CD-4: the same tree OUTSIDE every git work tree. Its checkout cannot be designated, so each
# run-scoped tool refuses naming the resolver. The precondition — the fixture root lies
# outside every work tree — is asserted, or the row would not be evidence.
c8_rc=0; _pmo_refuse_in_tree "${FX}" >/dev/null 2>&1 || c8_rc=$?
pin "8021-AC3 switch set: CD-4 precondition — the fixture root lies outside every git work tree" "${c8_rc}" "0"
C8OK=1; c8_tree "${REPO_ROOT}" "${C8}/trees/ac3-out" >/dev/null || C8OK=0
for c8_t in automated-closeout check-event-record-integrity produce-learnings-register append-pipeline-event query-pipeline-event; do
  c8_v="$(c8_sw widget c8_witness "${C8}/trees/ac3-out" "${c8_t}")"
  case "${c8_v}:$(cat "${C8}/.werr")" in rc=*"${C8_LIBTOK}"*) c8_ok="${C8OK}" ;; *) c8_ok=0 ;; esac
  report "8021-AC3 switch set: CD-4 — ${c8_t} outside a work tree names no repository and refuses" "${c8_ok}" "got ${c8_v}: $(head -c 200 "${C8}/.werr")"
done

# =====================================================================================
printf '\n8021-CD1 query status — a refused event-log read is not "no events"\n'
for c8_t in compute-dora-metrics synthesize-release-learnings; do
  c8_rc=0
  case "${c8_t}" in
    compute-dora-metrics) set -- --window-occasions 10 --json; c8_read="reading the deployment-status rows" ;;
    *) set -- --mode per-release --version fx-rel; c8_read="reading the release-synthesis rows for fx-rel" ;;
  esac
  c8_o="$( c8_clean_env; printf 'governed_homes = "a/b"\n' > "${C8CFG}"; /bin/bash "$(c8_tool "${C8_HEAD}" "${c8_t}")" "$@" 2>"${C8}/.cerr" )" || c8_rc=$?
  c8_ok=1; [ "${c8_rc}" = 1 ] || c8_ok=0; [ -z "${c8_o}" ] || c8_ok=0
  case "$(cat "${C8}/.cerr")" in *"${C8_QTOK} ${c8_read}"*) ;; *) c8_ok=0 ;; esac
  report "8021-CD1 query status: ${c8_t} exits 1 naming the read, with no report, when the path is refused" "${c8_ok}" "rc=${c8_rc} out='${c8_o}' err='$(head -c 300 "${C8}/.cerr")'"
  set --
done
c8_reset "${HOME}/Claude"
pin "8021-CD1 query status: with the switch absent and no log, DORA reports today's empty (status 1 is the legitimate empty)" \
  "$( c8_clean_env; c8_consumer "${C8_HEAD}" compute-dora-metrics )" "df=null"
pin "8021-CD1 query status: with the switch absent and no log, synthesis reports today's 0 events" \
  "$( c8_clean_env; c8_consumer "${C8_HEAD}" synthesize-release-learnings )" "source-events=0"
for c8_t in compute-dora-metrics synthesize-release-learnings; do
  c8_rc=0; ( c8_clean_env; /bin/bash "$(c8_tool "${C8_HEAD}" "${c8_t}")" --self-test ) > "${C8}/.st" 2>&1 || c8_rc=$?
  c8_ok=0; [ "${c8_rc}" = 0 ] && grep -q 'CQ-1: all' "${C8}/.st" && c8_ok=1
  report "8021-CD1 query status: ${c8_t} --self-test passes, its CQ-1 arm included" "${c8_ok}" "rc=${c8_rc}"
  c8_m="$(c8_tool "${C8_HEAD}" "${c8_t}")"; c8_m="${c8_m%.sh}-mut.sh"
  awk '!d && index($0, "query_read_ok \"$_q_rc\"") > 0 && index($0, "#") != 1 { d = 1; next } { print }' "$(c8_tool "${C8_HEAD}" "${c8_t}")" > "${c8_m}"
  c8_rc=0; ( c8_clean_env; /bin/bash "${c8_m}" --self-test ) > "${C8}/.st" 2>&1 || c8_rc=$?
  c8_ok=0; [ "${c8_rc}" != 0 ] && grep -q 'CQ-1' "${C8}/.st" && c8_ok=1
  report "8021-CD1 query status: MUTATION — ${c8_t} with one query_read_ok line deleted fails its CQ-1 arm" "${c8_ok}" "rc=${c8_rc}: $(tail -1 "${C8}/.st")"
done
# FM-E: with the resolver library missing, the query tool exits exactly 3 — never its 1 ("log
# file missing"), which the consumers read as a legitimate empty — and DORA and synthesis die
# naming that 3. Control: the same tree with that exit mutated to 1 reads as today's empty.
C8_NOLIB="${C8}/trees/nolib"; C8OK=1
c8_tree "${REPO_ROOT}" "${C8_NOLIB}" >/dev/null || C8OK=0
c8_guard "${C8_NOLIB}/core/deploy/lib-instance-path.sh" && rm -f "${C8_NOLIB}/core/deploy/lib-instance-path.sh"
pin "8021-CD1 query status: precondition — the tree holds the tools and no resolver library" \
  "${C8OK}:$([ -e "${C8_NOLIB}/core/deploy/lib-instance-path.sh" ] && echo present)" "1:"
c8_reset "${HOME}/Claude"
c8_rc=0; c8_o="$( c8_clean_env; /bin/bash "$(c8_tool "${C8_NOLIB}" query-pipeline-event)" --count 2>"${C8}/.cerr" )" || c8_rc=$?
c8_ok=1; [ "${c8_rc}" = 3 ] || c8_ok=0; [ -z "${c8_o}" ] || c8_ok=0
case "$(cat "${C8}/.cerr")" in *"instance-path resolver missing"*) ;; *) c8_ok=0 ;; esac
report "8021-CD1 query status: FM-E — with the resolver library missing the query tool exits exactly 3, naming it" "${c8_ok}" \
  "rc=${c8_rc} out='${c8_o}' err='$(head -c 300 "${C8}/.cerr")'"
for c8_t in compute-dora-metrics synthesize-release-learnings; do
  c8_rc=0
  case "${c8_t}" in
    compute-dora-metrics) set -- --window-occasions 10 --json; c8_read="reading the deployment-status rows" ;;
    *) set -- --mode per-release --version fx-rel; c8_read="reading the release-synthesis rows for fx-rel" ;;
  esac
  c8_o="$( c8_clean_env; /bin/bash "$(c8_tool "${C8_NOLIB}" "${c8_t}")" "$@" 2>"${C8}/.cerr" )" || c8_rc=$?
  c8_ok=1; [ "${c8_rc}" = 1 ] || c8_ok=0; [ -z "${c8_o}" ] || c8_ok=0
  case "$(cat "${C8}/.cerr")" in *"${C8_QTOK} ${c8_read}"*) ;; *) c8_ok=0 ;; esac
  report "8021-CD1 query status: FM-E — ${c8_t} exits 1 naming the query tool's 3 when the resolver library is missing" "${c8_ok}" \
    "rc=${c8_rc} out='${c8_o}' err='$(head -c 300 "${C8}/.cerr")'"
  set --
done
c8_q="$(c8_tool "${C8_NOLIB}" query-pipeline-event)"
# Written back in place, so the file keeps the executable bit its consumers check for.
awk 'index($0, "instance-path resolver missing at") > 0 { sub(/exit 3;/, "exit 1;") } { print }' "${c8_q}" > "${c8_q}.m" \
  && cat "${c8_q}.m" > "${c8_q}" && rm -f "${c8_q}.m"
pin "8021-CD1 query status: MUTATION precondition — the missing-library exit now reads 1, on its one line" \
  "$(grep -c -F 'resolver missing at $INSTANCE_LIB" >&2; exit 1; }' "${c8_q}"):$(grep -c -F 'resolver missing at $INSTANCE_LIB" >&2; exit 3; }' "${c8_q}")" "1:0"
for c8_t in compute-dora-metrics:df=null synthesize-release-learnings:source-events=0; do
  c8_v="$( c8_clean_env; c8_consumer "${C8_NOLIB}" "${c8_t%%:*}" )"
  if [ "${c8_v}" = "${c8_t#*:}" ]; then report "8021-CD1 query status: MUTATION — with that exit at 1, ${c8_t%%:*} reads a missing library as today's empty (${c8_t#*:})" 1
  else report "8021-CD1 query status: MUTATION — with that exit at 1, ${c8_t%%:*} reads a missing library as today's empty (${c8_t#*:})" 0 \
    "got '${c8_v}' err='$(head -c 300 "${C8}/.cserr")'"; fi
done

# =====================================================================================
printf '\n8021-PR2 discovery — the rollup'"'"'s last rung reads the platform repository name\n'
# A deployed-shaped copy: four levels below a folder that holds no library, outside any checkout.
C8_DEP="${C8}/pr2/a/b"; mkdir -p "${C8_DEP}" "${C8}/pr2ws/fork-x/core/deploy"
cp -R "${REPO_ROOT}/core/skills/finops-usage-extractor" "${C8_DEP}/" && cp "${LIB}" "${C8}/pr2ws/fork-x/core/deploy/"
c8_pr2() { # <operator.toml line or ""> — --emit through the deployed copy; prints rc
  local rc=0
  c8_reset "${C8}/pr2store"; cp "${C8}/fixtures/usage.jsonl" "${C8}/pr2store/usage.jsonl"
  ( c8_clean_env; export CLAUDE_WORKSPACE_ROOT="${C8}/pr2ws" STORE="${C8}/pr2store"; printf '%s\n' "$1" > "${C8CFG}"
    /bin/bash "${C8_DEP}/finops-usage-extractor/scripts/rollup-attribution.sh" --emit ) >/dev/null 2>"${C8}/.perr" || rc=$?
  printf '%s\n' "${rc}"
}
pin "8021-PR2 discovery: pmo_platform_repo_name = fork-x finds <ws>/fork-x and --emit exits 0" "$(c8_pr2 'pmo_platform_repo_name = "fork-x"')" "0"
pin "8021-PR2 discovery: with the key absent there is no <ws>/pmo-platform, and --emit exits 2 (D-3)" "$(c8_pr2 '')" "2"
c8_has "8021-PR2 discovery: its FATAL line names the rung it tried" "$(cat "${C8}/.perr")" "<workspace-root>/<pmo_platform_repo_name, default pmo-platform>"
: > "${C8CFG}"

# CIAC-4 extension (FM-3): the switch-set writer's own target carries the nonce, the sensitivity
# arm for the content-keyed live-surface scan below, which covers this block's writers too.
c8_n="$(grep -c -F "${NONCE}" "${G}/event-log/pipeline-event-log.md" 2>/dev/null)"
if [ "${c8_n:-0}" -ge 1 ]; then report "CIAC-4 sandbox parity: SENSITIVITY — the fixture's local-state/event-log carries this run's nonce (${c8_n})" 1
else report "CIAC-4 sandbox parity: SENSITIVITY — the fixture's local-state/event-log carries this run's nonce" 0 "0 hits: a broken probe"; fi
cfg_clear

# =====================================================================================
printf '\n8020-AC8 fixture-root containment, and CIAC-4 sandbox parity\n'
pre=1
for v in "${HOME}" "${PMO_PLATFORM_CONFIG_ROOT}" "${XDG_DATA_HOME}" "${XDG_STATE_HOME}" "${W}" "${TMPDIR}"; do
  case "${v}" in "${FX}"/*) ;; *) pre=0 ;; esac
done
for v in WORKSPACE_ROOT PMO_INSTANCE_PATH EVALS_RESULTS_PATH HUB_STATE_PATH PMO_LOCALIZED_NEEDLES PMO_PEOPLE_ROSTER PMO_SRC_ROOT CLAUDE_WORKSPACE_ROOT; do
  if eval "[ -n \"\${${v}+x}\" ]"; then pre=0; fi
done
report "8020-AC8 fixture-root containment: preflight — every base is under the fixture root and every direct override is unset" "${pre}"
outside="$(grep -v "^${FX}/" "${FX}/ledger" | grep -c '')"
nled="$(grep -c '' "${FX}/ledger")"
pin "8020-AC8 fixture-root containment: every one of the ${nled} resolved values lies under the fixture root" "${outside}" "0" \
  "outside: $(grep -v "^${FX}/" "${FX}/ledger" | tr '\n' ' ')"
run_r env HOME="${OUTSIDE_ROOT}" PMO_PLATFORM_CONFIG_ROOT= XDG_DATA_HOME= "${BASH32}" -c '. "$1"; pmo_leak_risk_path home --home governed' _ "${LIB}"
case "${OUT}" in "${FX}"/*) report "8020-AC8 fixture-root containment: control (a) — a value resolved outside the root is flagged" 0 "not flagged: ${OUT}" ;;
  "") report "8020-AC8 fixture-root containment: control (a) — a value resolved outside the root is flagged" 0 "the control resolved nothing: ${ERR}" ;;
  *) report "8020-AC8 fixture-root containment: control (a) — a value resolved outside the root (${OUT#"${OUT%/*/*/*}"}) is flagged" 1 ;; esac
fx_mkdir "${OUTSIDE_ROOT}/x" 2>/dev/null
pin "8020-AC8 fixture-root containment: control (b) — a fixture write outside the root is refused" "$([ -e "${OUTSIDE_ROOT}/x" ] && echo created)" ""
live_hits=0
if [ -f "${LIVE_EVENT_LOG}" ]; then live_hits=$((live_hits + $(grep -cF "${NONCE}" "${LIVE_EVENT_LOG}"))); fi
for d in "${LIVE_HUB_STATE}" "${LIVE_REGISTERS}" "${LIVE_FINOPS}" "${LIVE_DATA}/pmo-platform" "${LIVE_STATE}/pmo-platform" \
         "${LIVE_MAIN_A}/local-state" "${LIVE_MAIN_A}/analysis" "${LIVE_MAIN_B:-/nonexistent}/local-state" "${LIVE_MAIN_B:-/nonexistent}/analysis"; do
  if [ -d "${d}" ]; then live_hits=$((live_hits + $(grep -rIlF "${NONCE}" "${d}" 2>/dev/null | grep -c ''))); fi
done
if [ -d "${LIVE_HUB_STATE}" ]; then live_hits=$((live_hits + $(find "${LIVE_HUB_STATE}" -name "*${NONCE}*" 2>/dev/null | grep -c ''))); fi
pin "CIAC-4 sandbox parity: no live shared surface carries this run's nonce (content-keyed)" "${live_hits}" "0"
fx_hits="$(grep -rIlF "${NONCE}" "${W}/widget/local-state" 2>/dev/null | grep -c '')"
if [ "${fx_hits}" -ge 1 ]; then report "CIAC-4 sandbox parity: SENSITIVITY — the same scan finds the nonce in the fixture's local-state" 1
else report "CIAC-4 sandbox parity: SENSITIVITY — the same scan finds the nonce in the fixture's local-state" 0 "0 hits: a broken probe"; fi
cfg_newer=""
if [ -d "${LIVE_CFG}" ]; then cfg_newer="$(find "${LIVE_CFG}" -newer "${MARK}" -print 2>/dev/null)"; fi
pin "CIAC-4 sandbox parity: nothing under the live config root changed (modification time; nothing is opened)" "${cfg_newer}" ""
: > "${OUTSIDE_ROOT}/touched"
pin "CIAC-4 sandbox parity: SENSITIVITY — a file touched in a second root is listed by the same find" "$(find "${OUTSIDE_ROOT}" -newer "${MARK}" -name touched -print | grep -c '')" "1"
TREE_AFTER="$(git -C "${REPO_ROOT}" status --porcelain=v1 -uall 2>/dev/null || true)"
pin "CIAC-4 sandbox parity: the repository's working tree reads the same before and after" "${TREE_AFTER}" "${TREE_BEFORE}"

printf '\n======================================================================\n'
printf 'test_lib_instance_path.sh: %d passed, %d failed (bash %s)\n' "${PASS}" "${FAIL}" "${BASH_VERSION}"
printf '======================================================================\n'
[ "${FAIL}" -eq 0 ]
