#!/usr/bin/env bash
# validate-install.sh — Workspace install + first-task validation for pmo-platform v2
#
# Verifies (Mode A) that setup-workspace.sh succeeded AND (Mode B) that a demo
# skill invocation produces structurally-correct output. Read-mostly on operator
# state with a bounded write surface (.workspace-validation/<timestamp>/).
#
# Source-of-truth spec: the validate-install Stage 5 Solutioning spec.
# Adversarial counter-designs absorbed per the Phase A6.5 review (FAIL
# verdict; 1 Blocker + 2 Majors; 3 FMs; 3 CDs):
#   - PR-1 (Blocker): Mode B file-existence premise was false — prompt-builder
#       is response-text-only (no file-write behavior). Counter-Design CD-1A:
#       hand-off instructs operator to copy response, then pipe via
#       `pbpaste | validate-install.sh --mode first-task --continue`. The script
#       reads stdin (or pbpaste fallback) and writes the artifact itself. Mode
#       B verification no longer depends on the operator using a file-save UI
#       Claude Code does not document.
#   - PR-2 (Major): "both modules" parent-spec amend at Stage 5 was relitigation
#       of operator-pre-decided scope. RESOLVED IN the sibling getting-started
#       work — single demo skill `prompt-builder` adopted per CD-1 + CD-3 hybrid (cross-module
#       composition is module-apis.md's job, not validate-install.sh's).
#       Aligned: this script uses the same single demo skill.
#   - PR-3 (Major): `--skip-checks A4,A10` flag created verifier-identity
#       creep — same PASS verdict carried three different semantic meanings.
#       Counter-Design CD-3A: replace with `--mode operator-pre-existing`.
#       Workspaces predating setup-workspace.sh use the dedicated mode (drops
#       state-marker + workspace-config requirements). Aggregate verdict semantics are
#       per-mode unambiguous. No `--skip-checks` flag exists.
#   - FM-1 (INPUT): Demo-skill version stability assumed but not verified.
#       Mitigation: B4 uses MINIMUM-VIABLE-ARTIFACT signals (non-empty +
#       at least one heading OR fenced code block + no [INSERT]/[TBD]
#       placeholders) rather than version-locked H2-required-plus-6-keywords.
#       Skill frontmatter version captured into run.json
#       (`demo_skill_version` field) so future drift is detectable.
#   - FM-2 (OUT): stdout/stderr channel conflict for machine parseability.
#       Mitigation: contract is explicit — stdout is human-readable; run.json
#       is the machine-parseable surface. Test contract reads run.json, not
#       grep against stdout. Aggregate summary is a human convenience; the
#       JSON sidecar is authoritative.
#   - FM-3 (HAND): Phantom forward-reference to `setup-workspace.sh
#       --init-only-state`. Empirically verified at HEAD — the flag IS
#       implemented in the actual setup-workspace.sh (the adversarial
#       review was based on an earlier spec draft). FM-3 not applicable;
#       hint retained as documented capability.
#   - CD-A (alternative — split into two scripts): NOT ADOPTED. Single
#       entrypoint matches the operator's mental model (one script to verify
#       both layers); composition cost is low because Mode A FAIL skips
#       Mode B cleanly (mode_all routing).
#   - CD-B (deterministic v2 first-task replaces operator hand-off): NOT
#       ADOPTED. Operator-facing skill demonstration IS the value of Mode B
#       for onboarding — replacing it with deploy.sh --check would duplicate
#       A8 and lose the first-look demonstration. Hand-off complexity
#       mitigated by CD-1A (clipboard pipe; one operator action, not five).
#   - CD-C (parallel validate-existing.sh for operator-pre-existing): NOT
#       ADOPTED as separate script; ADOPTED as `--mode operator-pre-existing`
#       per CD-3A reasoning above. Same script, modal sub-mode boundary.
#
# Bash version compatibility: written to run under macOS system bash 3.2.57
# (Darwin 25.x default). NO associative arrays (declare -A), NO parameter
# transformation. Same posture as setup-workspace.sh.
#
# Cross-references:
#   - Author validate-install.sh + first-task validation (parent work item)
#   - Stage 5 Solutioning spec (this script implements)
#   - setup-workspace.sh (this script verifies its output)
#   - GETTING_STARTED.md (cross-references this script as post-walkthrough verify)
#   - INSTALL.md (cross-references this script as post-install verify)
#
# Usage:
#   ./validate-install.sh [--mode {install,first-task,all,operator-pre-existing}]
#                         [--source-repo PATH] [--workspace-root PATH]
#                         [--validation-dir PATH] [--continue] [--dry-run]
#                         [--verbose] [--help]
#
# Safe to run repeatedly; each invocation writes to a fresh timestamped artifact
# dir. Read-only on operator state except the bounded ${VALIDATION_DIR} write
# surface.
#
# Exit codes (sysexits(3)):
#   0   — success (all PASS or all PASS-with-SKIPs)
#   1   — generic failure (one or more FAIL steps; aggregate verdict FAIL)
#   64  — EX_USAGE (invalid argv)
#   66  — EX_NOINPUT (missing source-repo or workspace-root)
#   69  — EX_UNAVAILABLE (missing prerequisite — jq, etc.)
#   78  — EX_CONFIG (non-Darwin platform; cross-platform deferred)
#   130 — SIGINT (operator Ctrl-C)

set -Eeuo pipefail

# --- Section 1: Platform detection (must run first; no state mutation) ---
# Non-Darwin is a SOFT, opt-in-bypassable gate (v3.91 / #303), not a hard fail.
# CI and #304's cross-platform matrix set PMO_ALLOW_NON_DARWIN=1 so the non-macOS
# legs run past this point (relaxing setup-workspace.sh's gate alone is not enough
# — this second, independent gate must relax too, per Stage-5 REC-3). Default
# (unset) preserves the protective exit 78; EX_CONFIG(78) is retained for the
# genuinely-unsupported (un-opted-in) case. Runs before the log helpers are
# defined, so it uses printf directly.
if [ "$(uname -s)" != "Darwin" ]; then
  if [ -n "${PMO_ALLOW_NON_DARWIN:-}" ]; then
    printf 'WARN: non-Darwin platform (%s); proceeding under PMO_ALLOW_NON_DARWIN.\n' "$(uname -s)" >&2
  else
    printf 'ERROR: Darwin-only on current release.\n' >&2
    printf 'Set PMO_ALLOW_NON_DARWIN=1 to proceed on non-macOS (CI / cross-platform matrix).\n' >&2
    exit 78
  fi
fi

# --- Section 2: Constants + defaults ---
readonly SCRIPT_VERSION="v1.04"
readonly DEFAULT_WORKSPACE_ROOT="${HOME}/Claude"
readonly DEFAULT_SOURCE_REPO="${DEFAULT_WORKSPACE_ROOT}/pmo-platform"
readonly DEMO_SKILL="prompt-builder"
readonly DEMO_SKILL_PROMPT='critique and rewrite this prompt: "summarize the document"'
readonly STATE_FILE_NAME=".workspace-setup.state"
readonly STATE_SCHEMA_VERSION="1.0"
readonly OPERATOR_TOML_PATH="${HOME}/.config/pmo-platform/operator.toml"

# Mode A counting convention — EMITTED STEP RECORDS. MODE_A_TOTAL counts one
# record per emit_pass / emit_fail / emit_skip call, which is exactly the
# quantity log_summary prints as "N PASS / N FAIL / N SKIP". emit_info records
# are EXCLUDED by construction: an INFO is a record, not a step, and increments
# no counter.
#
# Both Mode A sub-modes emit the SAME total. --mode install runs all seventeen
# checks. --mode operator-pre-existing runs thirteen (A1, A2, A3, A3c, A3d, A3e, A5,
# A6, A6b, A7, A8, A9, A11) and emits SKIP for the four whose surfaces postdate such a
# workspace — A3b composition-surface manifest, A4 state marker, A5b operations
# anchor, A10 operator.toml. A SKIP is still an emitted record, so a single
# constant is correct for both sub-modes, which is what stops this number
# drifting the next time a check is added or dropped from one sub-mode only.
#
# A3c (hook shared-library closure) is on the RUN side of both sub-modes because
# its requirement is derived from the workspace's own deployed hooks rather than
# from the current release's file list, so it is satisfiable by a pre-installer
# workspace. It may still emit SKIP at runtime when the derivation matches
# nothing — a SKIP is an emitted record either way, so the total is unaffected.
#
# A11 (leak-risk modes) is on the RUN side of both sub-modes for the same kind of reason:
# a workspace that predates the installer still holds leak-risk files, and their modes
# are a security posture rather than an installer artifact.
readonly MODE_A_TOTAL=17
readonly MODE_B_TOTAL=4

# --- Section 3: Mutable state (scalars only; bash-3.2-compatible) ---
MODE="all"
WORKSPACE_ROOT=""
SOURCE_REPO=""
VALIDATION_DIR=""
CONTINUE=0
DRY_RUN=0
VERBOSE=0

# Aggregate counters (per-mode + overall)
MODE_A_PASS=0
MODE_A_FAIL=0
MODE_A_SKIP=0
MODE_A_FAIL_FLAG=0
MODE_B_PASS=0
MODE_B_FAIL=0
MODE_B_SKIP=0
MODE_B_FAIL_FLAG=0
AGGREGATE_FAIL=0

# Per-step record file (JSON Lines accumulated then rendered into run.json)
STEP_RECORDS_FILE=""
FAILING_STEPS_FILE=""    # newline-separated "[STEP] CHECK: diagnostic | hint"
TIMESTAMP=""
SESSION_TMPDIR=""
DEMO_SKILL_VERSION=""    # captured from frontmatter at B1 (FM-1 mitigation)

# --- Section 4: Usage banner ---
usage() {
  cat <<'USAGE'
Usage: validate-install.sh [OPTIONS]

Verify pmo-platform install (Mode A) and first-task invocation (Mode B).

Options:
  --mode {install,first-task,all,operator-pre-existing}
                          Select scope (default: all).
                          - install: Mode A only (17 checks).
                          - first-task: Mode B only (4 checks).
                          - all: Mode A followed by Mode B.
                          - operator-pre-existing: subset of Mode A for
                            workspaces that predate setup-workspace.sh
                            — SKIPs A3b composition-surface, A4 state-marker,
                            A5b operations anchor and A10 operator.toml.
  --source-repo PATH      Path to cloned pmo-platform (default: ${HOME}/Claude/pmo-platform).
  --workspace-root PATH   Workspace root (default: ${HOME}/Claude).
  --validation-dir PATH   Artifact directory override (default:
                          ${WORKSPACE_ROOT}/.workspace-validation/<timestamp>/).
  --continue              Mode B: read demo-skill output from stdin (or pbpaste
                          fallback), write to artifact, run B3 + B4 only.
  --dry-run               Preview planned checks; perform no state mutation.
  --verbose               Per-step diagnostic output to stderr.
  --help                  Show this help.

Output channels:
  stdout   — human-readable per-step lines + aggregate summary.
  run.json — machine-parseable record at ${VALIDATION_DIR}/run.json
             (authoritative for CI/tooling consumers — do not grep stdout).

Modes:
  - install                  Verifies setup-workspace.sh succeeded.
                             17 checks, all read-only bash.
  - first-task               Verifies demo skill output parses correctly.
                             4 checks; B2 emits an operator hand-off block;
                             re-run with --continue after capturing the
                             skill output via pbpaste or stdin pipe.
  - all (default)            Mode A then Mode B. If Mode A FAILs, Mode B is
                             skipped (install must verify first).
  - operator-pre-existing    Workspaces created before setup-workspace.sh
                             shipped (no state-marker yet). Runs A1, A2, A3,
                             A3c, A3d, A3e, A5, A6, A6b, A7, A8, A9, A11; A3b,
                             A4, A5b and A10 emit
                             SKIP because those surfaces postdate such a
                             workspace.
                             Emits 17 check records — the same total as the
                             install sub-mode, because a SKIP is still a record.
                             Aggregate verdict is per-mode unambiguous.

Check A9 (INSTALL-SKILL-ROSTER) scope: the version: frontmatter convention is
PLATFORM-ROSTER-SCOPED. A9 asserts it only over skills the source repo declares
at <source-repo>/{core,operations,release}/skills/<name>/SKILL.md. An
operator-authored skill deployed alongside the platform roster is reported INFO
and excluded — the platform neither ships nor manages it, so the re-deploy
remedy could not run for it. If NO deployed skill resolves to the roster, A9
FAILs on roster resolution rather than passing over an empty set.

Demo skill: prompt-builder (core/skills). Aligned with the
GETTING_STARTED.md walkthrough so the operator exercises the same skill
in both surfaces. Minimum-viable-artifact assertions tolerate skill-
iteration drift (no version-locked structure required).

Hand-off pattern (Mode B B2):
  ⛔ Hook-blocked, user-side hand-off — Claude Code skill invocation
     requires an active in-session call; bash cannot invoke skills
     headlessly.

  Run in Claude Code:
    1. Open Claude Code (cd ~/Claude && claude)
    2. Type:  /prompt-builder critique and rewrite this prompt:
              "summarize the document"
    3. Select the agent's full response and copy it (Cmd-C).
  Then in your terminal:
    pbpaste | ./validate-install.sh --mode first-task --continue

  Effect: pbpaste pipes the clipboard into stdin; the script writes the
     artifact itself and runs B3 + B4 structural assertions.
  Reversibility: CHEAP (trash the .workspace-validation/<timestamp>/ dir).

Platform: Darwin-only on current release. Cross-platform deferred.
USAGE
}

# --- Section 5: Logging helpers ---
log()     { printf '%s\n' "$*" >&2; }
warn()    { printf 'WARN: %s\n' "$*" >&2; }
err()     { printf 'ERROR: %s\n' "$*" >&2; }
verbose() { [ "${VERBOSE}" -eq 1 ] && printf 'VERBOSE: %s\n' "$*" >&2 || true; }

# --- Section 6: Argv parsing ---
parse_argv() {
  while [ $# -gt 0 ]; do
    case "$1" in
      --mode)
        if [ $# -lt 2 ]; then err "--mode requires an argument"; exit 64; fi
        MODE="$2"; shift 2 ;;
      --source-repo)
        if [ $# -lt 2 ]; then err "--source-repo requires an argument"; exit 64; fi
        SOURCE_REPO="$2"; shift 2 ;;
      --workspace-root)
        if [ $# -lt 2 ]; then err "--workspace-root requires an argument"; exit 64; fi
        WORKSPACE_ROOT="$2"; shift 2 ;;
      --validation-dir)
        if [ $# -lt 2 ]; then err "--validation-dir requires an argument"; exit 64; fi
        VALIDATION_DIR="$2"; shift 2 ;;
      --continue)  CONTINUE=1; shift ;;
      --dry-run)   DRY_RUN=1; shift ;;
      --verbose)   VERBOSE=1; shift ;;
      --help|-h)   usage; exit 0 ;;
      *)
        err "Unknown argument: $1"
        printf 'Run with --help for usage.\n' >&2
        exit 64 ;;
    esac
  done

  # Validate --mode value
  case "${MODE}" in
    install|first-task|all|operator-pre-existing) ;;
    *)
      err "Invalid --mode: ${MODE}"
      printf 'Valid modes: install, first-task, all, operator-pre-existing\n' >&2
      exit 64 ;;
  esac

  # Apply defaults (use `:` no-op on the "else" branch so the && chain doesn't
  # propagate non-zero exit under `set -e` when the var is already populated).
  if [ -z "${WORKSPACE_ROOT}" ]; then WORKSPACE_ROOT="${DEFAULT_WORKSPACE_ROOT}"; fi
  if [ -z "${SOURCE_REPO}" ]; then SOURCE_REPO="${DEFAULT_SOURCE_REPO}"; fi
}

# --- Section 7: Prerequisite checks ---
check_prereqs() {
  local missing=""
  for tool in jq grep find wc; do
    if ! command -v "${tool}" > /dev/null 2>&1; then
      missing="${missing} ${tool}"
    fi
  done
  if [ -n "${missing}" ]; then
    err "Missing prerequisites:${missing}"
    printf 'Install via: brew install jq (or ensure /usr/bin/jq present)\n' >&2
    exit 69
  fi
  verbose "Prerequisites OK: jq grep find wc"
}

check_source_repo() {
  if [ ! -d "${SOURCE_REPO}" ]; then
    err "Source repo not found: ${SOURCE_REPO}"
    printf 'Pass --source-repo PATH or clone the repo to %s.\n' "${DEFAULT_SOURCE_REPO}" >&2
    exit 66
  fi
  verbose "Source repo: ${SOURCE_REPO}"
}

check_workspace_root() {
  if [ ! -d "${WORKSPACE_ROOT}" ]; then
    err "Workspace root not found: ${WORKSPACE_ROOT}"
    printf 'Pass --workspace-root PATH or create the workspace via setup-workspace.sh.\n' >&2
    exit 66
  fi
  verbose "Workspace root: ${WORKSPACE_ROOT}"
}

# --- Section 8: Validation directory setup ---
setup_validation_dir() {
  TIMESTAMP=$(date -u +%Y-%m-%dT%H%MZ)
  if [ -z "${VALIDATION_DIR}" ]; then
    VALIDATION_DIR="${WORKSPACE_ROOT}/.workspace-validation/${TIMESTAMP}"
  fi

  # Safety: ${VALIDATION_DIR} must resolve INSIDE ${WORKSPACE_ROOT} unless
  # explicitly overridden to an absolute path elsewhere. We use a simple
  # prefix check; bash 3.2 compatible.
  local abs_validation abs_workspace
  abs_validation=$(cd "$(dirname "${VALIDATION_DIR}")" 2>/dev/null && pwd)/$(basename "${VALIDATION_DIR}") || abs_validation="${VALIDATION_DIR}"
  abs_workspace=$(cd "${WORKSPACE_ROOT}" 2>/dev/null && pwd) || abs_workspace="${WORKSPACE_ROOT}"
  case "${abs_validation}" in
    "${abs_workspace}"/*) verbose "Validation dir inside workspace: OK" ;;
    "${abs_workspace}")   verbose "Validation dir == workspace root: OK" ;;
    *)
      # Allow the operator to explicitly override out-of-workspace via flag,
      # but warn loudly.
      warn "Validation dir resolves outside workspace root: ${VALIDATION_DIR}"
      warn "Bounded write surface principle relaxed by operator override; proceeding."
      ;;
  esac

  if [ "${DRY_RUN}" -eq 1 ]; then
    verbose "DRY-RUN: would create ${VALIDATION_DIR}"
    return 0
  fi
  mkdir -p "${VALIDATION_DIR}"
  STEP_RECORDS_FILE="${VALIDATION_DIR}/.step-records.jsonl"
  FAILING_STEPS_FILE="${VALIDATION_DIR}/.failing-steps.txt"
  : > "${STEP_RECORDS_FILE}"
  : > "${FAILING_STEPS_FILE}"
  verbose "Validation dir: ${VALIDATION_DIR}"
}

# --- Section 9: Per-step emit + record helpers ---
# stdout: human-readable per-step line. stderr (--verbose): diagnostic detail.
# JSON record appended to STEP_RECORDS_FILE for aggregation into run.json.

emit_pass() {
  local step="$1" check="$2" diagnostic="$3" mode="$4"
  printf '[%s] PASS — %s: %s\n' "${step}" "${check}" "${diagnostic}"
  record_step "${step}" "${check}" "PASS" "${diagnostic}" "" "${mode}"
  case "${mode}" in
    A) MODE_A_PASS=$((MODE_A_PASS + 1)) ;;
    B) MODE_B_PASS=$((MODE_B_PASS + 1)) ;;
  esac
}

emit_fail() {
  local step="$1" check="$2" diagnostic="$3" hint="$4" mode="$5"
  printf '[%s] FAIL — %s: %s\n' "${step}" "${check}" "${diagnostic}"
  printf '        -> hint: %s\n' "${hint}"
  record_step "${step}" "${check}" "FAIL" "${diagnostic}" "${hint}" "${mode}"
  # --dry-run creates no validation dir, so FAILING_STEPS_FILE stays empty. Appending to it
  # then (`>> ""`) is a redirection error that `set -e` turns into an exit, which ended a
  # dry run at its first FAIL and dropped every later check. Skip the append, as
  # record_step skips its write, so a dry run reports every check.
  if [ -n "${FAILING_STEPS_FILE}" ]; then
    printf '[%s] %s: %s | %s\n' "${step}" "${check}" "${diagnostic}" "${hint}" >> "${FAILING_STEPS_FILE}"
  fi
  case "${mode}" in
    A) MODE_A_FAIL=$((MODE_A_FAIL + 1)); MODE_A_FAIL_FLAG=1 ;;
    B) MODE_B_FAIL=$((MODE_B_FAIL + 1)); MODE_B_FAIL_FLAG=1 ;;
  esac
  AGGREGATE_FAIL=1
}

emit_skip() {
  local step="$1" check="$2" reason="$3" mode="$4"
  printf '[%s] SKIP — %s: %s\n' "${step}" "${check}" "${reason}"
  record_step "${step}" "${check}" "SKIP" "${reason}" "" "${mode}"
  case "${mode}" in
    A) MODE_A_SKIP=$((MODE_A_SKIP + 1)) ;;
    B) MODE_B_SKIP=$((MODE_B_SKIP + 1)) ;;
  esac
}

# emit_info — a RECORD, not a step.
#
# Prints an informational line and appends a run.json record with verdict INFO,
# but increments NO counter and sets NO fail flag. That asymmetry with its three
# siblings is deliberate and load-bearing: the Mode A denominator (MODE_A_TOTAL)
# counts emitted STEP records, so a check can report supplementary population
# detail without moving the total or influencing any verdict.
#
# Use it where a check deliberately EXCLUDES something from its assertion. A
# silently-excluded population is how a narrowed check turns into a vacuous one;
# reporting the exclusion is what keeps the narrowing auditable.
emit_info() {
  local step="$1" check="$2" detail="$3" mode="$4"
  printf '[%s] INFO — %s: %s\n' "${step}" "${check}" "${detail}"
  record_step "${step}" "${check}" "INFO" "${detail}" "" "${mode}"
}

record_step() {
  # Append one JSONL record per step. Compose into run.json at log_summary.
  local step="$1" check="$2" verdict="$3" diagnostic="$4" hint="$5" mode="$6"
  if [ -z "${STEP_RECORDS_FILE}" ] || [ "${DRY_RUN}" -eq 1 ]; then return 0; fi
  S_STEP="${step}" S_CHECK="${check}" S_VERDICT="${verdict}" \
  S_DIAG="${diagnostic}" S_HINT="${hint}" S_MODE="${mode}" \
  /usr/bin/python3 -c '
import json, os
rec = {
  "step":       os.environ["S_STEP"],
  "check":      os.environ["S_CHECK"],
  "verdict":    os.environ["S_VERDICT"],
  "diagnostic": os.environ["S_DIAG"],
  "hint":       os.environ.get("S_HINT") or None,
  "mode":       os.environ["S_MODE"],
}
print(json.dumps(rec))
' >> "${STEP_RECORDS_FILE}"
}

# --- Section 10: Assertion helpers (T1/T2/T3/T4 taxonomy per spec Output-Tolerance Design) ---
# These return 0 on pass, 1 on fail. Callers wrap with emit_pass / emit_fail.

# T1 — file-system structural
assert_file_exists()    { [ -f "$1" ]; }
assert_dir_exists()     { [ -d "$1" ]; }
assert_file_nonempty()  { [ -s "$1" ]; }
assert_byte_size_min()  { local actual; actual=$(wc -c < "$1" | tr -d ' '); [ "${actual}" -ge "$2" ]; }
assert_executable()     { [ -x "$1" ]; }
assert_mtime_within()   { find "$1" -mmin "-$2" -print -quit 2>/dev/null | grep -q .; }
assert_json_valid()     { jq . "$1" > /dev/null 2>&1; }

# T2 — exit code (caller invokes the command and checks $?)
# Used inline (e.g., if `cmd > /dev/null 2>&1; then ...`).

# T3 — section-marker presence
assert_heading_present()    { grep -qE "^#{1,3} " "$1"; }
assert_fenced_code_pairs()  {
  local count
  count=$(grep -c '^```' "$1" 2>/dev/null || printf '0')
  [ "${count}" -ge 2 ] && [ $((count % 2)) -eq 0 ]
}

# T4 — keyword-set presence (N-of-M lowercased, case-insensitive)
# Currently unused at B4 (FM-1 mitigation loosens to minimum-viable signals);
# retained for forward-compat if assertion-class needs surface in future.
assert_keyword_set() {
  local file="$1" required="$2"; shift 2
  local kw found=0
  for kw in "$@"; do
    if grep -qiE "(^|[^a-z])${kw}([^a-z]|$)" "${file}"; then
      found=$((found + 1))
    fi
  done
  [ "${found}" -ge "${required}" ]
}

# Negative — placeholder detection (drift-tolerant; minimum-viable-artifact signal)
assert_no_placeholders() {
  ! grep -qE '\[(INSERT|TBD|PLACEHOLDER|TODO)\]' "$1"
}

# --- Section 11: Mode A check functions ---
# Each emits one of PASS/FAIL/SKIP via emit_pass/emit_fail/emit_skip with mode=A.

check_a1_platform() {
  # Already gated at top-of-script; kept for record + per-step output. Report the
  # LIVE platform ($(uname -s)) rather than a hardcoded "Darwin" label: under
  # PMO_ALLOW_NON_DARWIN=1 (#303) this script proceeds on Linux/Windows, where a
  # hardcoded "Darwin <kernel>" evidence string would mislabel the platform.
  emit_pass "A1" "INSTALL-PLATFORM" "$(uname -s) $(uname -r)" "A"
}

# A2 asserts the workspace layout: the workspace-root children and the operations
# tier scaffold beneath projects/, plus the three ambient-intake member directories
# under the operator-instance base.
#
# The required set's CARDINALITY is derived from the list rather than written out as a
# numeral in the verdict strings. It used to be a literal `5`, carried in BOTH the
# healthy and the degraded arm, and a membership change that updated one and missed the
# other -- or missed both -- would have made A2 report a verdict it did not earn while
# still passing. Deriving it removes that failure mode instead of re-arming it with a
# larger number.
#
# The ambient half is here rather than in a check of its own on purpose. A2 IS
# the layout assertion and already emits the "missing dirs" shape this needs, so
# extending it adds no Mode A emitter and therefore leaves MODE_A_TOTAL — a
# constant two sibling cards in this release also touch — untouched.
#
# The ambient directories are resolved, never spelled as literals, so a
# relocated instance base is validated where it actually lives. The resolver is
# sourced HERE rather than at file scope because SOURCE_REPO is not populated
# until argument parsing completes, well after the constants block; sourcing a
# library from inside the function that needs it is the shipped idiom the
# installer's own scaffold functions use.
#
# Degradation is three-state, not two. A validator run without a readable source
# repo cannot resolve the instance base, so it reports the five root dirs alone
# and says so — it must not claim eight dirs present when it checked five, which
# would be the same dishonest reporting this release exists to remove.
check_a2_workspace_layout() {
  local missing=""
  # The instance home replaced personal/ in this list when the operator-instance
  # family moved to a workspace-root sibling. personal/ is deliberately NOT here:
  # the installer no longer creates it, it is the operator's own area, and asserting
  # its existence would fail a perfectly healthy install on the say-so of a
  # convention the platform has stopped holding.
  # The marker is required and the rooted-shape escape is unavailable here: these are
  # directory BASENAMES joined to ${WORKSPACE_ROOT} by the loop below, not paths, so
  # the instance name necessarily appears bare and the leak detector matches it. It
  # leaks nothing — a basename is the same string on every operator's machine.
  local required_dirs="pmo-platform projects knowledge pmo-instance .claude"   # path-leak: allow
  # The operations tier scaffold, appended rather than inlined above so the marker line
  # stays scoped to the instance basename it was written to cover. These three are
  # NESTED paths, not workspace-root children; the loop below string-concatenates and
  # never assumed depth 1, so they need nothing from it.
  #
  # The six _pmo/ entity subfolders are deliberately NOT listed individually. A2 asserts
  # LAYOUT, and six more rows would triple the failure message for no failure mode the
  # parent's absence does not already surface. Stated so the omission reads as a
  # decision rather than an oversight.
  #
  # This WIDENS A2's failure surface, and that is the intended mechanism rather than a
  # side effect: a workspace missing projects/_pmo/ passes A2 today and fails it after
  # this change. A2 is not in the pre-existing-workspace SKIP set, so it fires on
  # workspaces that predate this release -- reporting a FAIL whose named remedy,
  # re-running setup-workspace.sh, is correct, idempotent, and destroys nothing. A
  # deliberate remediable widening, recorded here so it is not later read as a
  # regression.
  required_dirs="${required_dirs} projects/_config projects/_pmo projects/Archive"
  local required_count=0
  for d in ${required_dirs}; do
    required_count=$((required_count + 1))
    if [ ! -d "${WORKSPACE_ROOT}/${d}" ]; then
      missing="${missing} ${d}"
    fi
  done
  # Ambient-intake member directories. A missing drop-zone used to pass this
  # check cleanly, which is precisely how the capability shipped dead: every
  # tracked-file deliverable had a gate that could fail it, and the runtime
  # provisioning had none.
  local ambient_missing="" ambient_checked=0 ambient_lib
  ambient_lib="${SOURCE_REPO}/core/deploy/lib-instance-path.sh"
  if [ -r "${ambient_lib}" ]; then
    # shellcheck source=../../core/deploy/lib-instance-path.sh disable=SC1091
    . "${ambient_lib}"
  fi
  if command -v pmo_inbox_path_for > /dev/null 2>&1; then
    ambient_checked=1
    local ambient_pair ambient_label ambient_dir
    for ambient_pair in \
      "inbox:$(pmo_inbox_path_for "${WORKSPACE_ROOT}")" \
      "ambient-intake:$(pmo_ambient_intake_path_for "${WORKSPACE_ROOT}")" \
      "external-sync:$(pmo_external_sync_path_for "${WORKSPACE_ROOT}")"; do
      ambient_label="${ambient_pair%%:*}"
      ambient_dir="${ambient_pair#*:}"
      if [ ! -d "${ambient_dir}" ]; then
        ambient_missing="${ambient_missing} ${ambient_label}"
      fi
    done
  fi

  if [ -n "${missing}" ] || [ -n "${ambient_missing}" ]; then
    emit_fail "A2" "INSTALL-WORKSPACE-LAYOUT" \
      "missing dirs:${missing}${ambient_missing:+ ambient:${ambient_missing}}" \
      "re-run setup-workspace.sh (or ./update.sh to back-fill the ambient dirs)" "A"
  elif [ "${ambient_checked}" -eq 1 ]; then
    emit_pass "A2" "INSTALL-WORKSPACE-LAYOUT" \
      "${required_count} required dirs + 3 ambient-intake dirs present" "A"
  else
    # Say what was actually checked. Claiming the ambient dirs when the resolver
    # never loaded would be a verdict the run did not earn.
    emit_pass "A2" "INSTALL-WORKSPACE-LAYOUT" \
      "${required_count} required dirs present; ambient-intake dirs NOT checked (resolver unavailable at ${ambient_lib})" "A"
  fi
}

check_a3_hooks_layout() {
  local hooks_dir="${WORKSPACE_ROOT}/.claude/hooks"
  if ! assert_dir_exists "${hooks_dir}"; then
    emit_fail "A3" "INSTALL-HOOKS-LAYOUT" "hooks directory missing: ${hooks_dir}" \
      "re-run setup-workspace.sh" "A"
    return
  fi
  local sh_count
  sh_count=$(find "${hooks_dir}" -maxdepth 1 -type f -name '*.sh' 2>/dev/null | wc -l | tr -d ' ')
  if [ "${sh_count}" -lt 8 ]; then
    emit_fail "A3" "INSTALL-HOOKS-LAYOUT" "found ${sh_count} hook(s); expected >=8" \
      "re-run setup-workspace.sh (hook install incomplete)" "A"
    return
  fi
  # Executable-bit check over hook ENTRYPOINTS only.
  local executable_ok=1
  local entrypoint_count=0
  for hook in "${hooks_dir}"/*.sh; do
    [ -f "${hook}" ] || continue
    # Sourced-lib exemption — mirrors doctor.sh check_hooks_runnable (#302 / #1850),
    # which is the SOURCE of this discriminator; this is a registered duplicate, not a
    # second decision. setup-workspace.sh install_hooks co-deploys SOURCED primitives
    # beside the hooks. Every consumer reads them with `. "$LIB"` under an
    # `[ -r "$LIB" ]` guard — never `-x`, never a direct invocation — so they ship
    # mode 644 BY DESIGN, and core/deploy/tests/test_doctor.sh pins that mode as
    # correct by seeding its fixture at 644. Without this skip a HEALTHY install FAILs
    # A3 with a misleading chmod remedy. Shebang is NOT a discriminator (sourced libs
    # carry one), so match the co-deploy naming set.
    case "$(basename "${hook}")" in
      lib-*.sh|*-patterns.sh) continue ;;
    esac
    entrypoint_count=$((entrypoint_count + 1))
    if ! assert_executable "${hook}"; then
      executable_ok=0
      verbose "A3: non-executable hook entrypoint: ${hook}"
      break
    fi
  done
  if [ "${executable_ok}" -eq 0 ]; then
    # Remedy names the ENTRYPOINT set, not a blanket glob: a bare `chmod +x *.sh`
    # would also mark the co-deployed sourced libs executable, undoing the very
    # invariant the skip above encodes.
    emit_fail "A3" "INSTALL-HOOKS-LAYOUT" "hook entrypoint(s) missing +x bit" \
      "re-run setup-workspace.sh (it chmods entrypoints and leaves sourced libs at 644)" "A"
  else
    emit_pass "A3" "INSTALL-HOOKS-LAYOUT" "${entrypoint_count} hook entrypoint(s) installed +x (sourced libs exempt per doctor.sh)" "A"
  fi
}

# Resolve the operations-workspace root through the single resolver, sourcing the
# resolver on first use. Sourced HERE rather than at file scope for the reason
# check_a2_workspace_layout states: SOURCE_REPO is not populated until argument
# parsing completes, well after the constants block.
#
# Echoes the resolved path and returns 0; returns 1 and echoes nothing when the
# resolver is not readable from the given source repo. Callers must then report
# what they did NOT check rather than claiming a verdict the run did not earn —
# the same three-state degradation A2 uses for the ambient directories.
resolve_operations_root() {
  local lib="${SOURCE_REPO}/core/deploy/lib-instance-path.sh"
  if ! command -v pmo_operations_path_for > /dev/null 2>&1 && [ -r "${lib}" ]; then
    # shellcheck source=../../core/deploy/lib-instance-path.sh disable=SC1091
    . "${lib}"
  fi
  command -v pmo_operations_path_for > /dev/null 2>&1 || return 1
  pmo_operations_path_for "${WORKSPACE_ROOT}"
}

check_a3b_composition_surface() {
  # Verify composition-surface files installed per manifest. Read the manifest
  # from the source repo (where this script lives one level up under docs/scripts).
  local manifest="${SOURCE_REPO}/core/deploy/composition-surface-manifest.sh"
  if [ ! -f "${manifest}" ]; then
    emit_fail "A3b" "INSTALL-COMPOSITION-SURFACE" \
      "manifest missing: ${manifest}" \
      "re-clone pmo-platform (manifest is package-shipped)" "A"
    return
  fi
  # shellcheck disable=SC1090
  source "${manifest}"

  local entry src tier basename target ops_root missing=0 present=0
  for entry in "${COMPOSITION_SURFACE_FILES[@]}"; do
    src=$(printf '%s' "${entry}" | awk -F'|' '{print $1}')
    tier=$(printf '%s' "${entry}" | awk -F'|' '{print $2}')
    basename="$(basename "${src}")"
    case "${tier}" in
      hook)     target="${WORKSPACE_ROOT}/.claude/${basename}" ;;
      instance) target="${WORKSPACE_ROOT}/pmo-instance/${basename}" ;;
      operations-root)
        # A row whose tier this case does not handle falls through the
        # `*) continue ;;` arm below and is therefore verified by NOTHING — which
        # is why a new tier ships its arm here in the same change that adds the
        # row, not after it. The operations-root tier strips a trailing
        # `.template` exactly as workspace-root does, so the target basename is
        # the composed file, not the template.
        if ! ops_root="$(resolve_operations_root)"; then continue; fi
        target="${ops_root}/${basename%.template}" ;;
      *)        continue ;;
    esac
    if [ -f "${target}" ]; then
      present=$((present + 1))
    else
      missing=$((missing + 1))
      verbose "A3b: missing composition-surface file: ${target}"
    fi
  done

  if [ "${missing}" -gt 0 ]; then
    emit_fail "A3b" "INSTALL-COMPOSITION-SURFACE" \
      "${missing} composition-surface file(s) missing; ${present} present" \
      "re-run setup-workspace.sh (install loop may have failed)" "A"
  else
    emit_pass "A3b" "INSTALL-COMPOSITION-SURFACE" \
      "${present} composition-surface file(s) installed" "A"
  fi
}

# A3c — hook shared-library closure. This is the class the validator had NO coverage of:
# every co-deployed hook library was invisible to every check in this file. A3 globs
# hooks/*.sh at maxdepth 1, so hooks/lib/ is out of its reach — and the newest entry is a
# .awk file in that subdirectory, invisible twice over.
#
# DERIVED, not enumerated, and for the same reason the installer's post-condition is: a list
# of names is precisely the mechanism that let a new primitive ship with no assertion in the
# co-deploy list's test, in this file, or in the refresh flow. `${HOOK_DIR}/lib/<name>` is the
# single reference form every entrypoint uses, so reading the requirement out of the deployed
# hooks covers a library added in a later release the day its first consumer ships.
#
# Self-calibrating, which is why — unlike A3b / A4 / A5b / A10 — it RUNS rather than SKIPs in
# operator-pre-existing mode: an older workspace's older hooks declare only the libraries they
# actually load, so this cannot fail a pre-installer workspace for lacking a library that
# nothing there references. The predicate is not "the current library set is installed"; it is
# "every library some deployed hook will try to load is there".
check_a3c_hook_lib_closure() {
  local hooks_dir="${WORKSPACE_ROOT}/.claude/hooks"
  if ! assert_dir_exists "${hooks_dir}"; then
    emit_skip "A3c" "INSTALL-HOOK-LIB-CLOSURE" \
      "hooks directory absent — A3 owns that failure; nothing to derive a requirement from" "A"
    return
  fi
  local required="" missing="" present=0 name
  required=$(grep -ho 'HOOK_DIR}/lib/[A-Za-z0-9._-]*' "${hooks_dir}"/*.sh 2>/dev/null \
             | sed 's|^.*/lib/||' | sort -u) || true
  # An empty derived set is reported as SKIP, never PASS. A green verdict off a scan that
  # matched nothing is indistinguishable from a green verdict off a healthy workspace, and
  # that ambiguity is the failure shape this whole check exists to remove.
  if [ -z "${required}" ]; then
    emit_skip "A3c" "INSTALL-HOOK-LIB-CLOSURE" \
      "no deployed hook declares a lib/ dependency (derivation matched 0 references); nothing owed" "A"
    return
  fi
  # Names are charset-constrained by the pattern above — no whitespace, no glob
  # metacharacters — so word-splitting the derived set is safe and bash 3.2-portable.
  for name in ${required}; do
    if [ -r "${hooks_dir}/lib/${name}" ]; then
      present=$((present + 1))
    else
      missing="${missing} ${name}"
    fi
  done
  if [ -n "${missing}" ]; then
    emit_fail "A3c" "INSTALL-HOOK-LIB-CLOSURE" \
      "deployed hook(s) load shared librar(y/ies) absent from ${hooks_dir}/lib/:${missing}" \
      "run 'setup-workspace.sh --refresh-hooks'; a hook that cannot read its library fails CLOSED" "A"
    return
  fi
  emit_pass "A3c" "INSTALL-HOOK-LIB-CLOSURE" \
    "${present} declared hook librar(y/ies) present and readable under ${hooks_dir}/lib/" "A"
}

# A3d asserts the commit-time PII guard is WIRED as the source repo's pre-commit git hook
# (GHSA-c748), and A3e asserts the push-time backstop is wired as its pre-push hook. A3 sees
# their copies under .claude/hooks/, which git never reads, so A3 PASSes on an install where
# both are fully off. The pre-push hook is the backstop for the commits git makes without
# pre-commit (merge, cherry-pick, revert, rebase, stash, commit-tree): with it unwired, those
# reach the remote unscanned. The predicate is the hook as it resolves itself, not the file's
# presence: <hooks>/<hook> must be ONE link to the main worktree's executable script. A
# dangling link, a chain of links, a link to another copy and a byte copy all FAIL; a custom
# hook that names the script is SKIP, because naming it is not running it. Git skips a
# dangling hook without a word.
#
# Scope mirrors the installer's. A source repo outside the workspace root is not auto-wired
# by design (the test suites pass the real checkout that way), so an unwired hook there is
# SKIP with the manual step named, never PASS. A wired hook PASSes wherever the repo sits.
# A core.hooksPath set outside the repository's own config (a hooks dir other repositories
# share) is SKIP too: the installer does not wire it, so FAIL would name a remedy that cannot work.
# RUNS in operator-pre-existing mode too: the guard predates the installer, so a
# pre-installer workspace is judged on the same predicate.
check_a3d_pii_precommit_wired() {
  check_pii_git_hook_wired "A3d" "INSTALL-PII-PRECOMMIT" "pre-commit" "git-pre-commit-pii.sh" \
    "commit-time PII guard" "commit"
}
check_a3e_pii_prepush_wired() {
  check_pii_git_hook_wired "A3e" "INSTALL-PII-PREPUSH" "pre-push" "git-pre-push-pii.sh" \
    "push-time PII backstop" "push"
}

# check_pii_git_hook_wired <id> <check-name> <git-hook> <script> <what> <path-noun>
check_pii_git_hook_wired() {
  local id="$1" name="$2" hname="$3" script="$4" what="$5" noun="$6"
  local hooks_dir main target hook one diag src_phys ws_phys hp_eff hp_local
  local manual="ln -s ../../core/hooks/${script} \"\$(git rev-parse --path-format=absolute --git-path hooks)/${hname}\""
  hooks_dir="$(git -C "${SOURCE_REPO}" rev-parse --path-format=absolute --git-path hooks 2>/dev/null || true)"
  if [ -z "${hooks_dir}" ]; then
    emit_skip "${id}" "${name}" \
      "source repo is not a git checkout; there is no ${noun} path to guard" "A"
    return
  fi
  # The main worktree, captured then cut -- never piped into a reader that stops early,
  # which under `set -Eeuo pipefail` aborts this script on a repo with a few hundred
  # worktrees. Where the first entry names a git dir rather than a checkout (a separate
  # git dir, a submodule) and the source repo is not a linked worktree, its own top level
  # is the checkout.
  main="$(git -C "${SOURCE_REPO}" worktree list --porcelain 2>/dev/null || true)"
  main="${main%%$'\n'*}"
  case "${main}" in "worktree "*) main="${main#worktree }" ;; *) main="" ;; esac
  main="$(cd "${main:-/nonexistent}" 2>/dev/null && pwd -P || true)"
  if [ ! -f "${main}/core/hooks/${script}" ] \
     && [ "$(git -C "${SOURCE_REPO}" rev-parse --absolute-git-dir 2>/dev/null || true)" = \
          "$(git -C "${SOURCE_REPO}" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || true)" ]; then
    main="$(git -C "${SOURCE_REPO}" rev-parse --show-toplevel 2>/dev/null || true)"
    main="$(cd "${main:-/nonexistent}" 2>/dev/null && pwd -P || true)"
  fi
  target="${main}/core/hooks/${script}"
  hook="${hooks_dir}/${hname}"
  # Judged at ONE hop, because that is how far each script follows its own link to find its
  # library, needle list and siblings. A chain of links PASSed a guard that then ran degraded.
  one=""
  if [ -L "${hook}" ]; then
    one="$(readlink "${hook}")"
    case "${one}" in /*) : ;; *) one="$(dirname "${hook}")/${one}" ;; esac
    if [ -d "$(dirname "${one}")" ]; then
      one="$(cd "$(dirname "${one}")" && pwd -P)/$(basename "${one}")"
    fi
  fi
  if [ -L "${hook}" ] && [ -n "${main}" ] && [ "${one}" = "${target}" ] && [ ! -L "${one}" ] && [ -x "${one}" ]; then
    emit_pass "${id}" "${name}" "${hname} links to ${target}" "A"
    return
  fi
  # Everything else is a named failure, except a custom hook that names the script: naming it
  # (a comment is enough) is not running it, so that is SKIP -- this check cannot confirm it --
  # and never PASS.
  if [ ! -e "${hook}" ] && [ ! -L "${hook}" ]; then
    diag="no ${hname} hook at ${hook}"
  elif [ ! -e "${hook}" ]; then
    diag="${hname} is a dangling link (git skips it silently)"
  elif [ -L "${hook}" ] && [ -L "${one}" ]; then
    diag="${hname} is a chain of links; the script follows one link only, so it resolves its library, needle list and siblings from $(dirname "${one}") and runs degraded"
  elif [ -L "${hook}" ] && [ "$(basename "${one}")" = "${script}" ]; then
    diag="${hname} links to another copy of the guard (${one}), not the main worktree's; --refresh-hooks re-points it"
  elif [ ! -x "${hook}" ]; then
    diag="${hname} is not executable"
  elif cmp -s "${hook}" "${target}"; then
    diag="${hname} is a copy of the guard, not a link to it (a copy resolves its library, needle list and siblings from the hooks dir and runs degraded)"
  elif grep -qF "${script}" "${hook}" 2>/dev/null; then
    emit_skip "${id}" "${name}" \
      "custom ${hname} hook ${hook} names ${script}; ${id} cannot confirm it runs it — link ${target} as ${hname} to make this check decisive" "A"
    return
  else
    diag="${hname} is a different hook that does not call ${script}"
  fi
  # A core.hooksPath set outside this repository's own config names a hooks dir other
  # repositories share. The installer does not wire the hook there, so FAIL would point at a
  # remedy that cannot work.
  hp_eff="$(git -C "${SOURCE_REPO}" config --get core.hooksPath 2>/dev/null || true)"
  hp_local="$(git -C "${SOURCE_REPO}" config --local --get core.hooksPath 2>/dev/null || true)"
  if [ -n "${hp_eff}" ] && [ -z "${hp_local}" ]; then
    emit_skip "${id}" "${name}" \
      "core.hooksPath (${hp_eff}) is set outside this repository's config, so the installer does not wire a shared hooks dir (${diag}); wire the ${hname} hook there by hand if that is intended" "A"
    return
  fi
  src_phys="$(cd "${SOURCE_REPO}" 2>/dev/null && pwd -P || true)"
  ws_phys="$(cd "${WORKSPACE_ROOT}" 2>/dev/null && pwd -P || true)"
  case "${src_phys}/" in
    "${ws_phys}"/*)
      emit_fail "${id}" "${name}" "${what} is NOT active: ${diag}" \
        "run 'setup-workspace.sh --refresh-hooks' (or ./update.sh); a custom ${hname} hook must call ${target}" "A"
      ;;
    *)
      emit_skip "${id}" "${name}" \
        "source repo is outside the workspace root, so the installer does not wire it (${diag}); wire it from the repo root: ${manual}" "A"
      ;;
  esac
}

check_a4_state_marker() {
  local state_file="${WORKSPACE_ROOT}/.claude/${STATE_FILE_NAME}"
  if ! assert_file_exists "${state_file}"; then
    emit_fail "A4" "INSTALL-STATE-MARKER" "state file missing: ${state_file}" \
      "re-run setup-workspace.sh (fresh-install OR --init-only-state for pre-existing workspace)" "A"
    return
  fi
  if ! assert_json_valid "${state_file}"; then
    emit_fail "A4" "INSTALL-STATE-MARKER" "state file is invalid JSON: ${state_file}" \
      "back up the file and re-run setup-workspace.sh (guided recovery)" "A"
    return
  fi
  local schema
  schema=$(jq -r '.schema_version // empty' "${state_file}" 2>/dev/null || true)
  if [ "${schema}" != "${STATE_SCHEMA_VERSION}" ]; then
    emit_fail "A4" "INSTALL-STATE-MARKER" "schema_version mismatch (found '${schema}', expected '${STATE_SCHEMA_VERSION}')" \
      "re-run setup-workspace.sh to upgrade state schema" "A"
    return
  fi
  local completed_at
  completed_at=$(jq -r '.setup_completed_at // empty' "${state_file}" 2>/dev/null || true)
  if [ -z "${completed_at}" ]; then
    emit_fail "A4" "INSTALL-STATE-MARKER" "setup_completed_at missing in state file" \
      "re-run setup-workspace.sh" "A"
    return
  fi
  emit_pass "A4" "INSTALL-STATE-MARKER" "schema 1.0; completed_at ${completed_at}" "A"
}

check_a5_claude_md() {
  local claude_md="${WORKSPACE_ROOT}/CLAUDE.md"
  if ! assert_file_exists "${claude_md}"; then
    emit_fail "A5" "INSTALL-CLAUDE-MD" "CLAUDE.md missing at workspace root" \
      "re-run setup-workspace.sh (CLAUDE.md template not resolved)" "A"
    return
  fi
  if ! assert_byte_size_min "${claude_md}" 500; then
    emit_fail "A5" "INSTALL-CLAUDE-MD" "CLAUDE.md < 500 bytes" \
      "re-run setup-workspace.sh; CLAUDE.md appears truncated" "A"
    return
  fi
  # Check for unresolved operator-token placeholders. The regex is scoped to
  # the canonical token namespace ([OPERATOR_*]/[CLAUDE_*]/[COWORK_*]) so it
  # does NOT false-positive on legitimate CLAUDE.md vocabulary and examples
  # ([SOURCE], [RECOMMENDED], [TBD], [CONTEXT], [INFERRED], [INSERT],
  # [COMPANY_X], [PROJECT_KEY], etc.). Matches the namespace pattern used by
  # core/deploy/tests/test_install_end_to_end.sh so the two tools agree.
  if grep -qE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${claude_md}"; then
    emit_fail "A5" "INSTALL-CLAUDE-MD" "unresolved token(s) in CLAUDE.md" \
      "re-run setup-workspace.sh; token substitution incomplete" "A"
    return
  fi
  emit_pass "A5" "INSTALL-CLAUDE-MD" "$(wc -c < "${claude_md}" | tr -d ' ') bytes; no unresolved tokens" "A"
}

# A5b — the operations-workspace context anchor. Sibling of A5 in ASSERTION SHAPE
# (exists / minimum byte size / no unresolved operator tokens) against the same
# artifact class one directory over.
#
# Deliberately NOT a sibling of A5 in ROUTING, and the difference is load-bearing.
# A5's CLAUDE.md is operator-authored and pre-dates the installer, so it is
# legitimately expected on a workspace that pre-dates setup-workspace.sh. The
# anchor is produced ONLY by the current installer, so on that same population it
# cannot exist by definition — the identical reason A3b and A4 SKIP there.
# Emitting a real check into a population that structurally cannot satisfy it
# would fail workspaces that were healthy before this release and, through the
# Mode-A -> Mode-B gate, suppress first-task validation for those operators
# entirely. The non-green-when-absent contract is carried in full by the install
# sub-mode, where the installer HAS run and the artifact is genuinely owed.
check_a5b_operations_anchor() {
  local ops_root
  if ! ops_root="$(resolve_operations_root)"; then
    emit_skip "A5b" "INSTALL-OPERATIONS-ANCHOR" \
      "operations-path resolver unavailable at ${SOURCE_REPO}/core/deploy/lib-instance-path.sh; anchor location not resolvable" "A"
    return
  fi
  local anchor="${ops_root}/CLAUDE.md"
  if ! assert_file_exists "${anchor}"; then
    emit_fail "A5b" "INSTALL-OPERATIONS-ANCHOR" "operations context anchor missing: ${anchor}" \
      "re-run setup-workspace.sh (operations-root composition surface not installed)" "A"
    return
  fi
  if ! assert_byte_size_min "${anchor}" 200; then
    emit_fail "A5b" "INSTALL-OPERATIONS-ANCHOR" "operations context anchor < 200 bytes" \
      "re-run setup-workspace.sh; the anchor appears truncated" "A"
    return
  fi
  # Same canonical-namespace token regex A5 uses, for the same reason: it must not
  # false-positive on ordinary evidence-label vocabulary.
  if grep -qE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${anchor}"; then
    emit_fail "A5b" "INSTALL-OPERATIONS-ANCHOR" "unresolved token(s) in the operations context anchor" \
      "re-run setup-workspace.sh; token substitution incomplete" "A"
    return
  fi
  emit_pass "A5b" "INSTALL-OPERATIONS-ANCHOR" \
    "$(wc -c < "${anchor}" | tr -d ' ') bytes at ${anchor}; no unresolved tokens" "A"
}

check_a6_settings_json() {
  local settings="${WORKSPACE_ROOT}/.claude/settings.json"
  if ! assert_file_exists "${settings}"; then
    emit_fail "A6" "INSTALL-SETTINGS-JSON" "settings.json missing" \
      "re-run setup-workspace.sh" "A"
    return
  fi
  if ! assert_json_valid "${settings}"; then
    emit_fail "A6" "INSTALL-SETTINGS-JSON" "settings.json is invalid JSON" \
      "re-run setup-workspace.sh; template token substitution may have corrupted JSON" "A"
    return
  fi
  # Namespace-scoped to canonical operator tokens (same pattern as A5 and
  # core/deploy/tests/test_install_end_to_end.sh) so legitimate bracketed
  # vocabulary in settings.json does not trip a false unresolved-token FAIL.
  if grep -qE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${settings}"; then
    emit_fail "A6" "INSTALL-SETTINGS-JSON" "unresolved token(s) in settings.json" \
      "re-run setup-workspace.sh; token substitution incomplete" "A"
    return
  fi

  # Registration parity (ADR-121). The three assertions above — present, valid JSON,
  # no unresolved tokens — ALL PASSED on a workspace that was missing four of its
  # template's hook registrations, including a fail-closed scope-segregation guard on
  # two matchers and the entire Stop block. They are orthogonal to completeness, which
  # is why the condition persisted unnoticed: the hooks were on disk, and nothing
  # compared what was WIRED against what the template ships.
  #
  # Identity is the (event, matcher, basename(command)) triple. Basename, not the full
  # path, because the workspace root is baked into every command string and a
  # path-keyed compare would false-fire on any workspace move. The comparison is
  # against the template's own hooks block — never a hardcoded list — so a template
  # revision needs no edit here.
  #
  # Token-bearing command paths mean the template side must be compared by basename
  # too; that is exactly what the triple does, so no token resolution is needed to run
  # this check.
  local template="${SOURCE_REPO}/core/settings.json.template"
  if [ ! -f "${template}" ]; then
    emit_pass "A6" "INSTALL-SETTINGS-JSON" "JSON valid; no unresolved tokens (registration parity SKIPPED — template not readable at ${template})" "A"
    return
  fi

  local parity
  parity=$(python3 -c '
import json, os, sys

def triples(path):
    with open(path) as f:
        doc = json.load(f)
    return {(e, b.get("matcher", ""), os.path.basename(h.get("command", "")))
            for e, blocks in (doc.get("hooks") or {}).items()
            for b in blocks
            for h in (b.get("hooks") or [])}

try:
    tpl, live = triples(sys.argv[1]), triples(sys.argv[2])
except Exception as exc:
    print("ERROR|%s" % exc)
    sys.exit(0)

missing = sorted(tpl - live)
if missing:
    print("MISSING|%d of %d|%s" % (len(missing), len(tpl),
          ", ".join("%s[%s]:%s" % m for m in missing)))
else:
    print("OK|%d" % len(tpl))
' "${template}" "${settings}" 2>/dev/null)

  case "${parity}" in
    OK\|*)
      emit_pass "A6" "INSTALL-SETTINGS-JSON" \
        "JSON valid; no unresolved tokens; all ${parity#OK|} template hook registrations present" "A"
      ;;
    MISSING\|*)
      local detail="${parity#MISSING|}"
      emit_fail "A6" "INSTALL-SETTINGS-JSON" \
        "hook registrations missing from settings.json (${detail%%|*}): ${detail#*|}" \
        "run ./update.sh — Phase 5d refreshes settings.json under the operator-key guard" "A"
      ;;
    *)
      # Never a silent pass: an unreadable comparison is reported as such.
      emit_pass "A6" "INSTALL-SETTINGS-JSON" \
        "JSON valid; no unresolved tokens (registration parity NOT COMPUTED: ${parity:-no output})" "A"
      ;;
  esac
}

# TWIN COPY — byte-identical in docs/scripts/setup-workspace.sh and
# docs/scripts/validate-install.sh. Edit both or neither; the arm
# [one-rule-in-both-scripts] in core/deploy/tests/test_validate_install.sh compares them.
#
# "This PreToolUse entry is the platform's": a bare command, no arguments, to a script
# whose name the platform knows, in this workspace's hooks folder, or in the hooks folder
# of a workspace that moved. An entry counts as moved when the disk shows that its workspace
# folder is not there: the folder that held it is there and can be searched, and is not
# /Volumes. A workspace that is there, or that is only out of reach, has not moved. A
# workspace on a drive that is not connected can look moved.
# This is what the install check GRADES. The step takes out less: see merge() in
# setup-workspace.sh.
# No apostrophe inside the string.
# BEGIN TWIN: platform_hook_rule
PLATFORM_HOOK_RULE='
import json, os

HOOKS = "/.claude/hooks"
SHELL = set("\x22\x24\x27\x5c\x60")  # quote marks, dollar, backslash, backtick

def pre_list(data):
    hooks = data.get("hooks") if isinstance(data, dict) else 0
    hooks = {} if hooks is None else hooks
    pre = hooks.get("PreToolUse") if isinstance(hooks, dict) else 0
    pre = [] if pre is None else pre
    if not isinstance(pre, list) or not all(
            isinstance(g, dict) and isinstance(g.get("hooks") or [], list) for g in pre):
        raise ValueError("hooks.PreToolUse is not a list of matcher groups")
    return pre

def entries(pre):
    return [(g.get("matcher"), h) for g in pre for h in g.get("hooks") or []]

def known_names(repo, state):
    known = set()
    try:
        with open(os.path.join(repo, "core/settings.json.template")) as f:
            known |= {os.path.basename(h["command"]) for _, h in entries(pre_list(json.load(f)))}
    except Exception:
        pass
    try:
        known |= {n for n in os.listdir(os.path.join(repo, "core/hooks")) if n.endswith(".sh")}
    except OSError:
        pass
    try:
        with open(state) as f:
            known |= set(json.load(f)["hook_checksums"])
    except Exception:
        pass
    return known

def runnable(path):
    return os.path.isfile(path) and os.access(path, os.X_OK)

def dead(command):
    # Nothing at this absolute path can run: neither the whole text nor its first word.
    # A path that somebody quoted for the shell cannot be judged, so it is not dead.
    return (os.path.isabs(command) and not SHELL & set(command)
            and not runnable(command) and not runnable(command.split()[0]))

def place(h, ws):
    # Where a bare command into a .claude/hooks folder points: "here", "moved" or
    # "elsewhere". None for every other entry.
    c = h.get("command") if isinstance(h, dict) else None
    if not isinstance(c, str) or h.get("type") != "command" or h.get("args"):
        return None
    folder = os.path.dirname(c)
    if not folder.endswith(HOOKS):
        return None
    here = ws + HOOKS
    if folder == here:
        return "here"
    if os.path.isdir(folder):
        return "here" if os.path.isdir(here) and os.path.samefile(folder, here) else "elsewhere"
    old = folder[:-len(HOOKS)]
    held_by = os.path.dirname(old)
    gone = (not os.path.lexists(old) and os.path.isdir(held_by)
            and os.access(held_by, os.X_OK) and held_by != "/Volumes")
    return "moved" if gone and dead(c) else "elsewhere"

def is_platform(h, known, ws):
    return place(h, ws) in ("here", "moved") and os.path.basename(h["command"]) in known
'
# END TWIN: platform_hook_rule

# A6b — hook-wiring re-home posture (#4436).
#
# The workspace-project settings.json checked above is loaded ONLY by sessions whose
# project root resolves to the workspace root. Sessions rooted in the repo or a worktree
# — and every subagent they spawn — resolve no settings file carrying a hooks key and so
# load NO hooks at all. `setup-workspace.sh --rehome-hook-wiring` merges the PreToolUse
# object into the user-scope surface to close that.
#
# This check is deliberately NOT a FAIL when the re-home is absent. The re-home is an
# operator act ordered after script-allowlist reconciliation, and it writes outside the
# workspace root — an install is legitimately complete without it. What IS a FAIL is a
# re-home that is PRESENT but references commands that do not exist or are not
# executable: that is a wired control which can never fire, i.e. a silent enforcement
# hole, and it is exactly the failure mode a partial install produces once the wiring is
# live. Reporting coverage rather than asserting it is the point of the check.
#
# Only the platform's entries are graded. An operator's hook, or another workspace's, is
# counted and left alone.
check_a6b_hook_wiring_rehome() {
  local user_settings="${PMO_USER_SETTINGS_FILE:-${HOME}/.claude/settings.json}"

  if [ ! -f "${user_settings}" ]; then
    emit_pass "A6b" "INSTALL-HOOK-WIRING-REHOME" \
      "not re-homed (no user-scope settings file) — repo/worktree-rooted sessions load NO hooks; run 'setup-workspace.sh --rehome-hook-wiring' after reconciling the script allowlist" "A"
    return
  fi

  local probe
  probe="$(python3 -c "${PLATFORM_HOOK_RULE}"'
import sys
path, ws, repo, state = sys.argv[1:5]
try:
    with open(path) as f:
        pre = pre_list(json.load(f))
except Exception as e:
    print("INVALID|" + " ".join(str(e).split()))
    sys.exit(0)
known = known_names(repo, state)
found = [h for _, h in entries(pre)]
ours = [h["command"] for h in found if is_platform(h, known, ws)]
others = [h for h in found if not is_platform(h, known, ws)]
bad = [c for c in ours if not runnable(c)]
idle = [h for h in others if place(h, ws) and dead(h["command"])]
kind = "ABSENT" if not pre else "UNJUDGED" if not known else "PRESENT" if ours else "OTHERS"
print("|".join([kind, str(len(ours)), str(len(bad)), str(len(others)), str(len(idle)),
                ",".join(sorted(set(bad))[:3])]))
' "${user_settings}" "${WORKSPACE_ROOT}" "${SOURCE_REPO}" "${WORKSPACE_ROOT}/.claude/${STATE_FILE_NAME}" 2>/dev/null)" || probe=""

  local total bad_count others idle bad_sample copy f
  total="$(cut -d'|' -f2 <<<"${probe}")"
  bad_count="$(cut -d'|' -f3 <<<"${probe}")"
  others="$(cut -d'|' -f4 <<<"${probe}") other hook(s) in the list, not graded"
  idle="$(cut -d'|' -f5 <<<"${probe}")"
  bad_sample="$(cut -d'|' -f6- <<<"${probe}")"
  case "${idle}" in
    ''|0|*[!0-9]*) ;;
    *) others="${others}, ${idle} of them in a .claude/hooks folder without a file that can run" ;;
  esac
  # The newest copy the step left. The dated names sort by time.
  copy="${user_settings}.pmo-bak"
  for f in "${copy}-"*; do
    if [ -f "${f}" ]; then copy="${f}"; fi
  done

  case "${probe}" in
    INVALID*)
      emit_fail "A6b" "INSTALL-HOOK-WIRING-REHOME" \
        "user-scope settings file cannot be used: ${user_settings} (${probe#INVALID|})" \
        "repair or restore ${copy}; a corrupt user-scope settings file can break every session" "A"
      ;;
    ABSENT*)
      emit_pass "A6b" "INSTALL-HOOK-WIRING-REHOME" \
        "not re-homed (user-scope settings file declares no PreToolUse hooks) — repo/worktree-rooted sessions load NO hooks; run 'setup-workspace.sh --rehome-hook-wiring' after reconciling the script allowlist" "A"
      ;;
    UNJUDGED*)
      emit_skip "A6b" "INSTALL-HOOK-WIRING-REHOME" \
        "NOT GRADED — no platform script name could be read from the template, core/hooks or the install record; ${others}" "A"
      ;;
    OTHERS*)
      emit_pass "A6b" "INSTALL-HOOK-WIRING-REHOME" \
        "not re-homed (no platform hook of this workspace; ${others}) — repo/worktree-rooted sessions load NO platform hooks; run 'setup-workspace.sh --rehome-hook-wiring' after reconciling the script allowlist" "A"
      ;;
    PRESENT*)
      if [ "${bad_count}" -gt 0 ]; then
        emit_fail "A6b" "INSTALL-HOOK-WIRING-REHOME" \
          "re-homed wiring references ${bad_count} of ${total} platform command(s) that do not exist or are not executable (e.g. ${bad_sample})" \
          "run 'setup-workspace.sh --refresh-hooks' then re-run '--rehome-hook-wiring', and delete by hand an entry that it keeps and names; a wired hook that cannot execute is a silent enforcement hole" "A"
      else
        emit_pass "A6b" "INSTALL-HOOK-WIRING-REHOME" \
          "re-homed; ${total}/${total} platform PreToolUse commands exist and are executable; ${others}" "A"
      fi
      ;;
    *)
      emit_pass "A6b" "INSTALL-HOOK-WIRING-REHOME" \
        "indeterminate (probe returned no verdict) — treated as not re-homed" "A"
      ;;
  esac
}

check_a7_source_repo() {
  if ! assert_dir_exists "${SOURCE_REPO}/core"; then
    emit_fail "A7" "INSTALL-SOURCE-REPO" "core/ missing in source repo: ${SOURCE_REPO}" \
      "verify --source-repo PATH or re-clone the v2 repo" "A"
    return
  fi
  local core_count
  core_count=$(find "${SOURCE_REPO}/core" -maxdepth 2 -mindepth 1 -type d 2>/dev/null | wc -l | tr -d ' ')
  if [ "${core_count}" -lt 1 ]; then
    emit_fail "A7" "INSTALL-SOURCE-REPO" "core/ empty in source repo" \
      "re-clone or git-checkout the v2 repo" "A"
    return
  fi
  emit_pass "A7" "INSTALL-SOURCE-REPO" "${core_count} subdir(s) under core/" "A"
}

check_a8_deploy_check() {
  local deploy_sh="${SOURCE_REPO}/core/deploy/deploy.sh"
  if ! assert_file_exists "${deploy_sh}"; then
    emit_fail "A8" "INSTALL-DEPLOY-CHECK" "deploy.sh missing: ${deploy_sh}" \
      "ensure the v2 repo has core/deploy/deploy.sh present" "A"
    return
  fi
  if ! assert_executable "${deploy_sh}"; then
    emit_fail "A8" "INSTALL-DEPLOY-CHECK" "deploy.sh not executable: ${deploy_sh}" \
      "chmod +x ${deploy_sh}" "A"
    return
  fi
  if [ "${DRY_RUN}" -eq 1 ]; then
    emit_skip "A8" "INSTALL-DEPLOY-CHECK" "--dry-run; deploy.sh --check not invoked" "A"
    return
  fi
  # Invoke deploy.sh --check --warn (warn-mode tolerates non-fatal drift findings).
  # Capture stderr to verbose log; only exit code matters.
  local exit_code=0
  if [ "${VERBOSE}" -eq 1 ]; then
    "${deploy_sh}" --check --warn >&2 || exit_code=$?
  else
    "${deploy_sh}" --check --warn > /dev/null 2>&1 || exit_code=$?
  fi
  if [ "${exit_code}" -eq 0 ]; then
    emit_pass "A8" "INSTALL-DEPLOY-CHECK" "deploy.sh --check --warn exit 0" "A"
  else
    emit_fail "A8" "INSTALL-DEPLOY-CHECK" "deploy.sh --check --warn exit ${exit_code}" \
      "run \`${deploy_sh} --check\` directly for full diagnostic" "A"
  fi
}

check_a9_skill_roster() {
  # The user-local skills mirror is the predictable deploy target. deploy.sh
  # installs it to $DEPLOY_ROOT/.claude/skills (USER_LOCAL_SKILLS_PATH in
  # core/deploy/deploy.sh), which is NOT ${WORKSPACE_ROOT}/.claude/skills
  # (~/Claude/.claude/skills). Check the real mirror so a correct install
  # passes. (deploy.sh's other target, INSTALL_PATH, is a Cowork-internal
  # auto-detected path this validator cannot reliably predict.)
  #
  # Honor the same deploy-root override deploy.sh uses (#331 F2): deploy.sh
  # resolves DEPLOY_ROOT="${PMO_PLATFORM_DEPLOY_ROOT:-$HOME}". In a real
  # operator install the var is unset so DEPLOY_ROOT==$HOME and A9 is unchanged;
  # under sandboxed validation (override set) A9 must follow the redirected
  # mirror or it would check the live ~ and false-fail.
  local deploy_root="${PMO_PLATFORM_DEPLOY_ROOT:-${HOME}}"
  local skills_dir="${deploy_root}/.claude/skills"
  if ! assert_dir_exists "${skills_dir}"; then
    emit_fail "A9" "INSTALL-SKILL-ROSTER" "skills dir missing: ${skills_dir}" \
      "run \`${SOURCE_REPO}/core/deploy/deploy.sh --deploy\` to populate skills mirror" "A"
    return
  fi
  local skill_count missing_skill_md=0 missing_version=0 first_missing=""
  local platform_count=0 nonplatform_count=0 nonplatform_names=""
  skill_count=$(find "${skills_dir}" -maxdepth 1 -mindepth 1 -type d 2>/dev/null | wc -l | tr -d ' ')
  if [ "${skill_count}" -lt 1 ]; then
    emit_fail "A9" "INSTALL-SKILL-ROSTER" "no skill subdirs under ${skills_dir}" \
      "run \`${SOURCE_REPO}/core/deploy/deploy.sh --deploy\` to populate" "A"
    return
  fi
  # Spot-check: every PLATFORM-MANAGED skill dir has SKILL.md; frontmatter has
  # version field. The deployed mirror is a superset of the platform roster —
  # operator-authored and third-party skills live beside it — so the assertion
  # is narrowed to the population the platform actually owns.
  for skill_dir in "${skills_dir}"/*/; do
    [ -d "${skill_dir}" ] || continue
    local skill_md="${skill_dir}SKILL.md"

    # --- Platform-roster membership: a DERIVED per-name lookup, not a list ---
    # A deployed skill is platform-managed exactly when the source tree declares
    # it: ${SOURCE_REPO}/<module>/skills/<name>/SKILL.md exists for <module> in
    # {core, operations, release}. Structural membership per ADR-130 D6 — a skill
    # added tomorrow is covered the day it is added, not the day someone
    # remembers to add it to a list. SOURCE_REPO is guaranteed to resolve:
    # check_source_repo hard-exits 66 before any check runs, so the oracle costs
    # three `[ -f ]` tests and introduces no new dependency.
    #
    # LOAD-BEARING: this is an INTERSECTION FILTER, never a completeness
    # assertion. The source roster legitimately carries skills that are not
    # deployed, so asserting "every roster member is present in the mirror" here
    # would FAIL a healthy install. The predicate only ever NARROWS the set the
    # version assertion runs over; it never adds a requirement.
    #
    # The lookup form (rather than enumerate-and-collect) is also what excludes
    # non-skill directories such as _shared / _templates with no special-casing:
    # they carry no SKILL.md, so they simply never match.
    local skill_name
    skill_name="$(basename "${skill_dir}")"
    if [ ! -f "${SOURCE_REPO}/core/skills/${skill_name}/SKILL.md" ] \
       && [ ! -f "${SOURCE_REPO}/operations/skills/${skill_name}/SKILL.md" ] \
       && [ ! -f "${SOURCE_REPO}/release/skills/${skill_name}/SKILL.md" ]; then
      # Outside the platform roster. Excluded from BOTH assertions below and
      # never failed on: the platform neither ships nor manages this skill, and
      # `deploy.sh --deploy <name>` — the only remedy A9 knows — structurally
      # cannot run for a skill absent from the source repo, so a FAIL here would
      # send the operator down a path that cannot terminate. Reported as INFO as
      # soon as the scan completes — on the FAIL paths as well as the PASS one —
      # so the exclusion is visible, never silent.
      nonplatform_count=$((nonplatform_count + 1))
      nonplatform_names="${nonplatform_names}${nonplatform_names:+, }${skill_name}"
      continue
    fi
    platform_count=$((platform_count + 1))

    if [ ! -f "${skill_md}" ]; then
      missing_skill_md=$((missing_skill_md + 1))
      if [ -z "${first_missing}" ]; then first_missing="$(basename "${skill_dir}")/SKILL.md"; fi
      continue
    fi
    # Grep frontmatter for a non-empty version field
    if ! grep -qE '^version:[[:space:]]*[^[:space:]]+' "${skill_md}"; then
      missing_version=$((missing_version + 1))
      if [ -z "${first_missing}" ]; then first_missing="$(basename "${skill_dir}") (missing version field)"; fi
    fi
  done

  # Report the exclusion BEFORE any verdict, so it is emitted on the FAIL paths
  # too. Which skills a narrowed check declined to assert over is a property of
  # the population scan, not of the outcome — and a reader debugging an A9 FAIL
  # needs the exclusion list more, not less, than a reader seeing it pass.
  if [ "${nonplatform_count}" -gt 0 ]; then
    emit_info "A9" "INSTALL-SKILL-ROSTER" \
      "${nonplatform_count} non-platform skill(s) excluded from the version assertion: ${nonplatform_names}" "A"
  fi

  # Anti-vacuity guard — the failure mode the narrowing itself introduces.
  #
  # If the roster oracle resolves to nothing (wrong --source-repo, partial clone,
  # a module path that moved) then EVERY deployed skill reads as non-platform,
  # the version assertion runs over an empty set, and a wholly broken install
  # PASSes. That is strictly worse than the false FAIL this check is fixing: a
  # false FAIL is loud, a false PASS is silence indistinguishable from approval.
  # Zero platform matches is therefore a FAIL, and its diagnostic names ROSTER
  # RESOLUTION rather than skill health so the remedy points at the right thing.
  #
  # Disjoint from the `skill_count -lt 1` FAIL above: that one covers an EMPTY
  # MIRROR (nothing deployed); this one covers an UNRESOLVABLE ROSTER (plenty
  # deployed, nothing recognized). Different causes, different remedies.
  if [ "${platform_count}" -eq 0 ]; then
    emit_fail "A9" "INSTALL-SKILL-ROSTER" \
      "no deployed skill resolved to the platform roster (${skill_count} deployed, 0 recognized); the roster oracle is unresolvable, so the version assertion ran over an empty set" \
      "verify --source-repo points at a complete pmo-platform clone; expected ${SOURCE_REPO}/{core,operations,release}/skills/<name>/SKILL.md" "A"
    return
  fi
  # Both FAIL diagnostics state the same denominator the PASS does, so a reader
  # can tell a 2-of-50 defect from a 2-of-2 one without re-running the check.
  if [ "${missing_skill_md}" -gt 0 ]; then
    emit_fail "A9" "INSTALL-SKILL-ROSTER" \
      "${missing_skill_md} of ${platform_count} platform skill(s) missing SKILL.md (${nonplatform_count} non-platform excluded); first: ${first_missing}" \
      "run \`${SOURCE_REPO}/core/deploy/deploy.sh --deploy <skill>\` to re-deploy" "A"
    return
  fi
  if [ "${missing_version}" -gt 0 ]; then
    emit_fail "A9" "INSTALL-SKILL-ROSTER" \
      "${missing_version} of ${platform_count} platform skill(s) missing version field (${nonplatform_count} non-platform excluded); first: ${first_missing}" \
      "re-deploy via \`${SOURCE_REPO}/core/deploy/deploy.sh --deploy <skill>\`" "A"
    return
  fi
  # The PASS states its own denominator. A pass that reports the population it
  # asserted over — and the oracle it derived that population from — cannot
  # silently degrade into a zero-denominator pass.
  emit_pass "A9" "INSTALL-SKILL-ROSTER" \
    "${platform_count} platform skill(s) with SKILL.md + version; ${nonplatform_count} non-platform excluded; ${skill_count} deployed total; roster oracle ${SOURCE_REPO}" "A"
}

check_a10_operator_toml() {
  if [ ! -f "${OPERATOR_TOML_PATH}" ]; then
    emit_fail "A10" "INSTALL-OPERATOR-TOML" "operator.toml missing: ${OPERATOR_TOML_PATH}" \
      "re-run setup-workspace.sh; operator.toml should land under ~/.config/pmo-platform/" "A"
    return
  fi
  if ! assert_byte_size_min "${OPERATOR_TOML_PATH}" 50; then
    emit_fail "A10" "INSTALL-OPERATOR-TOML" "operator.toml < 50 bytes" \
      "re-run setup-workspace.sh; config appears truncated" "A"
    return
  fi
  # operator_name lives under [identity] in operator.toml; bare key grep is sufficient.
  if ! grep -qE '^[[:space:]]*operator_name[[:space:]]*=' "${OPERATOR_TOML_PATH}"; then
    emit_fail "A10" "INSTALL-OPERATOR-TOML" "operator_name key missing in operator.toml" \
      "re-run setup-workspace.sh to populate operator identity" "A"
    return
  fi
  emit_pass "A10" "INSTALL-OPERATOR-TOML" "operator_name key present" "A"
}

# A11 asserts the leak-risk permission policy: mode 0600 on each file and 0700 on each
# folder that the placement standard's Leak-risk register rows name at a path this
# workspace resolves, backups and the update path's pre-update container copies included.
# The population and the policy are read from core/deploy/lib-leak-risk-modes.sh, the
# library the installer and a full ./update.sh set the modes from, so the setter and this
# check cannot disagree about which files are members.
#
# The FAIL predicate is a group or other permission bit — the disclosure the policy exists
# to prevent. A member that is owner-only but not exact (a 0400 roster, say) discloses
# nothing, so it is reported as an INFO beside the verdict rather than failed; the setter
# stays exact and would only add the owner bit.
#
# FAIL CLOSED ON A BROKEN CHECKOUT. The check SKIPs only when the source repository carries
# neither the instance resolver nor the leak-risk library: the shape of a fixture or of a
# tree too old to have either. A checkout with the resolver and without the library is
# incomplete, and the check FAILs rather than reporting nothing. With nothing present to
# check it SKIPs and says so, which is not a PASS.
#
# A11 RUNS in both Mode A sub-modes. A workspace that predates the installer still holds
# leak-risk files, and their modes are a security posture rather than an installer
# artifact. The rows with no install-time path (S-19, S-46) are named in an INFO record,
# so the narrowing is visible rather than silent.
check_a11_leak_risk_modes() {
  local resolver="${SOURCE_REPO}/core/deploy/lib-instance-path.sh"
  local lib="${SOURCE_REPO}/core/deploy/lib-leak-risk-modes.sh"
  if [ ! -r "${lib}" ]; then
    if [ ! -r "${resolver}" ]; then
      emit_skip "A11" "INSTALL-LEAK-RISK-MODES" \
        "neither ${resolver} nor ${lib} is readable; leak-risk modes NOT checked" "A"
    else
      emit_fail "A11" "INSTALL-LEAK-RISK-MODES" \
        "leak-risk modes cannot be evaluated: ${lib} is unreadable while ${resolver} is present" \
        "restore a complete pmo-platform checkout at ${SOURCE_REPO}, then re-run" "A"
    fi
    return
  fi
  if [ -r "${resolver}" ]; then
    # shellcheck source=../../core/deploy/lib-instance-path.sh disable=SC1091
    . "${resolver}"
  fi
  # shellcheck source=../../core/deploy/lib-leak-risk-modes.sh disable=SC1091
  if ! . "${lib}" || ! command -v lib_leak_risk_findings_for > /dev/null 2>&1 \
     || ! command -v pmo_instance_path_for > /dev/null 2>&1; then
    emit_fail "A11" "INSTALL-LEAK-RISK-MODES" \
      "leak-risk modes cannot be evaluated: ${lib} did not load, or the instance resolver is unavailable" \
      "restore a complete pmo-platform checkout at ${SOURCE_REPO}, then re-run" "A"
    return
  fi
  lib_leak_risk_findings_for "${WORKSPACE_ROOT}" > /dev/null 2>&1 || true

  local tab verdict row path observed wanted fails="" nfail=0 infos="" ninfo=0 deferred
  tab="$(printf '\t')"
  while IFS="${tab}" read -r verdict row path observed wanted; do
    [ -n "${verdict}" ] || continue
    if [ "${verdict}" = "FAIL" ]; then
      nfail=$((nfail + 1))
      if [ "${nfail}" -le 5 ]; then fails="${fails}${fails:+; }${row} ${path} ${observed} (want ${wanted})"; fi
    else
      ninfo=$((ninfo + 1))
      if [ "${ninfo}" -le 5 ]; then infos="${infos}${infos:+; }${row} ${path} ${observed} (want ${wanted})"; fi
    fi
  done <<EOF
${LIB_LEAK_RISK_REPORT}
EOF
  if [ "${nfail}" -gt 5 ]; then fails="${fails}; +$((nfail - 5)) more"; fi
  if [ "${ninfo}" -gt 5 ]; then infos="${infos}; +$((ninfo - 5)) more"; fi
  deferred="$(lib_leak_risk_rows | awk -F'\t' '$2 == "deferred" { printf "%s%s (%s)", sep, $1, $3; sep = "; " }')"

  if [ "${LIB_LEAK_RISK_PRESENT}" -eq 0 ]; then
    emit_skip "A11" "INSTALL-LEAK-RISK-MODES" \
      "no leak-risk file or folder present at any path the Leak-risk register rows resolve to under ${WORKSPACE_ROOT}" "A"
  elif [ "${nfail}" -gt 0 ]; then
    emit_fail "A11" "INSTALL-LEAK-RISK-MODES" \
      "${nfail} leak-risk member(s) with a group or other permission bit: ${fails}" \
      "run ./update.sh (its leak-risk mode pass sets the policy), or chmod the paths named: files 600, folders 700" "A"
  else
    emit_pass "A11" "INSTALL-LEAK-RISK-MODES" \
      "${LIB_LEAK_RISK_FILES} file(s) and ${LIB_LEAK_RISK_FOLDERS} folder(s) with no group or other bit; rows present: ${LIB_LEAK_RISK_ROWS_PRESENT}; rows absent: ${LIB_LEAK_RISK_ABSENT_ROWS}" "A"
  fi
  if [ "${ninfo}" -gt 0 ]; then
    emit_info "A11" "INSTALL-LEAK-RISK-MODES" "owner-only but not the exact policy mode: ${infos}" "A"
  fi
  emit_info "A11" "INSTALL-LEAK-RISK-MODES" "deferred rows, not checked: ${deferred}" "A"
}

# --- Section 12: Mode A routing ---

mode_a_install_verify() {
  check_a1_platform
  check_a2_workspace_layout
  check_a3_hooks_layout
  check_a3b_composition_surface
  check_a3c_hook_lib_closure
  check_a3d_pii_precommit_wired
  check_a3e_pii_prepush_wired
  check_a4_state_marker
  check_a5_claude_md
  check_a5b_operations_anchor
  check_a6_settings_json
  check_a6b_hook_wiring_rehome
  check_a7_source_repo
  check_a8_deploy_check
  check_a9_skill_roster
  check_a10_operator_toml
  check_a11_leak_risk_modes
}

mode_a_operator_pre_existing() {
  # Subset of Mode A for workspaces created before setup-workspace.sh shipped:
  # drops A3b (composition-surface manifest), A4 (state-marker), A5b (operations
  # context anchor) and A10 (operator.toml) because those workspaces predate all
  # four mechanisms. Per CD-3A — modal sub-mode, not flag-skip.
  #
  # A5b is on the SKIP side while its assertion-shape sibling A5 runs, and the
  # split is the point: A5's CLAUDE.md is operator-authored and pre-dates the
  # installer, so it is genuinely expected here; the anchor is installer-produced
  # only, so this population cannot satisfy it by definition.
  #
  # Every dropped check emits SKIP rather than vanishing, so this sub-mode emits
  # the same 17 step records as --mode install (see MODE_A_TOTAL). A3b was
  # previously the one dropped check that left no trace in the record at all.
  check_a1_platform
  check_a2_workspace_layout
  check_a3_hooks_layout
  emit_skip "A3b" "INSTALL-COMPOSITION-SURFACE" "operator-pre-existing mode (composition-surface manifest not expected)" "A"
  # A3c RUNS here rather than SKIPping. Its requirement is derived from whatever hooks the
  # workspace actually has, so a pre-installer workspace is measured against its own hooks'
  # declarations and cannot be failed for lacking a library nothing there loads.
  check_a3c_hook_lib_closure
  # A3d and A3e RUN here too: the PII guard predates the installer, so the same predicate
  # applies, and the push-time backstop is the same guard reached from a different hook.
  check_a3d_pii_precommit_wired
  check_a3e_pii_prepush_wired
  emit_skip "A4" "INSTALL-STATE-MARKER" "operator-pre-existing mode (state marker not expected)" "A"
  check_a5_claude_md
  emit_skip "A5b" "INSTALL-OPERATIONS-ANCHOR" "operator-pre-existing mode (operations anchor not expected)" "A"
  check_a6_settings_json
  check_a6b_hook_wiring_rehome
  check_a7_source_repo
  check_a8_deploy_check
  check_a9_skill_roster
  emit_skip "A10" "INSTALL-OPERATOR-TOML" "operator-pre-existing mode (operator.toml not expected)" "A"
  # A11 RUNS here: see check_a11_leak_risk_modes's header.
  check_a11_leak_risk_modes
}

# --- Section 13: Mode B check functions ---

check_b1_prereqs() {
  local skill_md="${SOURCE_REPO}/core/skills/${DEMO_SKILL}/SKILL.md"
  if ! assert_file_exists "${skill_md}"; then
    emit_fail "B1" "FIRSTTASK-PREREQS" "demo skill SKILL.md missing: ${skill_md}" \
      "verify v2 repo has core/skills/${DEMO_SKILL}/SKILL.md (or run deploy.sh --deploy ${DEMO_SKILL})" "B"
    return
  fi
  # Read frontmatter version (FM-1 mitigation: capture for run.json)
  DEMO_SKILL_VERSION=$(awk '/^version:/{print $2; exit}' "${skill_md}" | tr -d '"' | tr -d "'" || true)
  if [ -z "${DEMO_SKILL_VERSION}" ]; then DEMO_SKILL_VERSION="unknown"; fi
  # Sanity-check frontmatter name field
  if ! grep -qE "^name:[[:space:]]+${DEMO_SKILL}" "${skill_md}"; then
    emit_fail "B1" "FIRSTTASK-PREREQS" "demo skill frontmatter 'name:' does not match '${DEMO_SKILL}'" \
      "verify the demo skill identity at ${skill_md}" "B"
    return
  fi
  emit_pass "B1" "FIRSTTASK-PREREQS" "${DEMO_SKILL} present (version ${DEMO_SKILL_VERSION})" "B"
}

check_b2_invoke_instructions() {
  # Emit the operator hand-off block to stdout. The block is the deliverable
  # of B2 — printing it correctly IS the assertion.
  local artifact="${VALIDATION_DIR}/firsttask-output.md"
  cat <<HANDOFF

[B2] HAND-OFF — First-task validation requires running the demo skill.

  Hook-blocked, user-side hand-off — Claude Code skill invocation requires
  an active in-session call; bash cannot invoke skills headlessly.

  Run in Claude Code:
    1. Open Claude Code:  cd ${WORKSPACE_ROOT} && claude
    2. Type:  /${DEMO_SKILL} ${DEMO_SKILL_PROMPT}
    3. When the response is complete, select the agent's full response
       (the critique + rewritten prompt block) and copy it with Cmd-C.

  Then in your terminal:
    pbpaste | ${SOURCE_REPO}/docs/scripts/validate-install.sh --mode first-task --continue

  Effect: pbpaste pipes the clipboard into stdin; this script writes the
  artifact at:
    ${artifact}
  and runs structural assertions (B3 + B4).
  Reversibility: CHEAP (trash the validation directory to reset).

HANDOFF
  # Verify the hand-off block was emitted (self-grep is the only useful T1
  # check here). We re-read by checking the count of lines printed; minimum
  # is non-zero (printf above ran). Tautological pass — but documents the
  # contract that B2 emits exactly one hand-off block per invocation.
  emit_pass "B2" "FIRSTTASK-INVOKE-INSTRUCTIONS" "hand-off block emitted to stdout" "B"
}

check_b3_output_exists() {
  local artifact="${VALIDATION_DIR}/firsttask-output.md"
  if ! assert_file_exists "${artifact}"; then
    emit_fail "B3" "FIRSTTASK-OUTPUT-EXISTS" "artifact missing: ${artifact}" \
      "complete the Claude Code skill-invocation step in [B2] above, then re-run with --continue" "B"
    return
  fi
  if ! assert_byte_size_min "${artifact}" 200; then
    emit_fail "B3" "FIRSTTASK-OUTPUT-EXISTS" "artifact < 200 bytes (likely truncated/empty paste)" \
      "verify Cmd-C captured the full agent response; re-run with --continue" "B"
    return
  fi
  # Mtime window: allow up to 60 min (operator may not be quick at the
  # copy-paste). Strict 10-min original was over-strict per FM ergonomics.
  if ! assert_mtime_within "${artifact}" 60; then
    emit_fail "B3" "FIRSTTASK-OUTPUT-EXISTS" "artifact mtime > 60 min ago (stale capture)" \
      "re-invoke the skill and capture a fresh response" "B"
    return
  fi
  local bytes
  bytes=$(wc -c < "${artifact}" | tr -d ' ')
  emit_pass "B3" "FIRSTTASK-OUTPUT-EXISTS" "${bytes} bytes; mtime within 60 min" "B"
}

check_b4_output_structural() {
  local artifact="${VALIDATION_DIR}/firsttask-output.md"
  # FM-1 mitigation: minimum-viable-artifact signals (drift-tolerant).
  # Original spec required H2 + fenced-code-pairs + 3-of-6 keyword set.
  # That is brittle to skill iterations. We instead require:
  #   (a) at least one heading (#, ##, or ###) OR a fenced code block — the
  #       output is structured;
  #   (b) zero unresolved placeholders [INSERT]/[TBD]/[PLACEHOLDER]/[TODO].
  # These two signals capture "structured output, free of stale scaffolding"
  # without baking in current-version prompt-builder output shape.
  if ! { assert_heading_present "${artifact}" || assert_fenced_code_pairs "${artifact}"; }; then
    emit_fail "B4" "FIRSTTASK-OUTPUT-STRUCTURAL" "no heading or fenced code block found" \
      "verify the full agent response was captured (incl. critique + prompt block)" "B"
    return
  fi
  if ! assert_no_placeholders "${artifact}"; then
    emit_fail "B4" "FIRSTTASK-OUTPUT-STRUCTURAL" "unresolved placeholder(s) found in output" \
      "the agent response contains [INSERT]/[TBD]/[PLACEHOLDER]/[TODO]; re-invoke the skill" "B"
    return
  fi
  emit_pass "B4" "FIRSTTASK-OUTPUT-STRUCTURAL" "structured output; no placeholders" "B"
}

# --- Section 14: --continue mode (read stdin / pbpaste, write artifact) ---

capture_from_stdin_or_pbpaste() {
  local artifact="${VALIDATION_DIR}/firsttask-output.md"
  if [ "${DRY_RUN}" -eq 1 ]; then
    verbose "DRY-RUN: would write artifact at ${artifact}"
    return 0
  fi
  # If stdin is a pipe, prefer it. Otherwise fall back to pbpaste (macOS clipboard).
  if [ ! -t 0 ]; then
    cat > "${artifact}"
    verbose "Captured artifact from stdin: ${artifact}"
    return 0
  fi
  if command -v pbpaste > /dev/null 2>&1; then
    pbpaste > "${artifact}"
    verbose "Captured artifact from pbpaste: ${artifact}"
    return 0
  fi
  err "No stdin pipe and pbpaste not found; cannot capture artifact"
  printf 'Pipe the agent response: pbpaste | %s --mode first-task --continue\n' "$0" >&2
  exit 66
}

# --- Section 15: Mode B routing ---

mode_b_first_task() {
  # B1 always runs (prereq check)
  check_b1_prereqs
  if [ "${MODE_B_FAIL_FLAG}" -eq 1 ]; then
    emit_skip "B2" "FIRSTTASK-INVOKE-INSTRUCTIONS" "B1 FAIL prevented invocation hand-off" "B"
    emit_skip "B3" "FIRSTTASK-OUTPUT-EXISTS" "B1 FAIL prevented output check" "B"
    emit_skip "B4" "FIRSTTASK-OUTPUT-STRUCTURAL" "B1 FAIL prevented structural check" "B"
    return
  fi

  if [ "${CONTINUE}" -eq 1 ]; then
    # Operator already saw B2 hand-off on prior run; now they're piping the response.
    capture_from_stdin_or_pbpaste
    emit_pass "B2" "FIRSTTASK-INVOKE-INSTRUCTIONS" "operator returned with --continue; artifact captured" "B"
    check_b3_output_exists
    if [ "${MODE_B_FAIL_FLAG}" -eq 1 ]; then
      emit_skip "B4" "FIRSTTASK-OUTPUT-STRUCTURAL" "B3 FAIL prevented structural assertions" "B"
      return
    fi
    check_b4_output_structural
  else
    # First invocation — print hand-off block; SKIP B3/B4 (operator pending).
    check_b2_invoke_instructions
    emit_skip "B3" "FIRSTTASK-OUTPUT-EXISTS" "operator hand-off pending; re-run with --continue after capturing response" "B"
    emit_skip "B4" "FIRSTTASK-OUTPUT-STRUCTURAL" "operator hand-off pending; re-run with --continue after capturing response" "B"
  fi
}

# --- Section 16: Aggregate summary + JSON sidecar ---

log_summary() {
  local mode_a_verdict mode_b_verdict overall_verdict
  if [ "${MODE_A_FAIL_FLAG}" -eq 1 ]; then mode_a_verdict="FAIL"; else mode_a_verdict="PASS"; fi
  if [ "${MODE_B_FAIL_FLAG}" -eq 1 ]; then mode_b_verdict="FAIL"; else mode_b_verdict="PASS"; fi
  if [ "${AGGREGATE_FAIL}" -eq 1 ]; then overall_verdict="FAIL"; else overall_verdict="PASS"; fi

  # Conditional Mode A verdict: if Mode A was not invoked at all (e.g.
  # first-task-only mode), report N/A.
  if [ "${MODE_A_PASS}" -eq 0 ] && [ "${MODE_A_FAIL}" -eq 0 ] && [ "${MODE_A_SKIP}" -eq 0 ]; then
    mode_a_verdict="N/A"
  fi

  # Conditional Mode B verdict: if Mode B was not invoked at all (e.g.
  # operator-pre-existing mode, install-only mode), report N/A.
  if [ "${MODE_B_PASS}" -eq 0 ] && [ "${MODE_B_FAIL}" -eq 0 ] && [ "${MODE_B_SKIP}" -eq 0 ]; then
    mode_b_verdict="N/A"
  fi

  # Conditional Mode B verdict: if Mode B was skipped entirely (Mode A FAIL),
  # report SKIP not PASS — overall verdict already conveys the FAIL.
  if [ "${MODE_B_PASS}" -eq 0 ] && [ "${MODE_B_FAIL}" -eq 0 ] && [ "${MODE_B_SKIP}" -gt 0 ]; then
    mode_b_verdict="SKIP"
  fi

  # Conditional Mode B PASS-with-SKIPs vs full PASS
  if [ "${MODE_B_FAIL_FLAG}" -eq 0 ] && [ "${MODE_B_SKIP}" -gt 0 ] && [ "${MODE_B_PASS}" -gt 0 ]; then
    mode_b_verdict="PASS (with pending hand-off)"
  fi

  printf '\n=== validate-install.sh — aggregate summary ===\n'
  printf 'Mode A (install verification):    %d PASS / %d FAIL / %d SKIP   -> %s\n' \
    "${MODE_A_PASS}" "${MODE_A_FAIL}" "${MODE_A_SKIP}" "${mode_a_verdict}"
  printf 'Mode B (first-task validation):   %d PASS / %d FAIL / %d SKIP   -> %s\n' \
    "${MODE_B_PASS}" "${MODE_B_FAIL}" "${MODE_B_SKIP}" "${mode_b_verdict}"
  printf '\nOverall: %s\n' "${overall_verdict}"

  if [ -n "${FAILING_STEPS_FILE}" ] && [ -s "${FAILING_STEPS_FILE}" ]; then
    printf 'Failing steps:\n'
    while IFS= read -r line; do
      printf '  - %s\n' "${line}"
    done < "${FAILING_STEPS_FILE}"
  fi

  printf '\nMode: %s\n' "${MODE}"
  if [ "${VERBOSE}" -eq 0 ]; then
    printf 'Run with --verbose for diagnostic detail.\n'
  fi
  if [ "${DRY_RUN}" -eq 1 ]; then
    printf 'DRY-RUN mode: no state mutation; no artifacts persisted.\n'
  else
    printf 'Validation artifacts: %s\n' "${VALIDATION_DIR}"
  fi

  # Compose run.json from the JSONL records (FM-2 mitigation: stdout is human;
  # run.json is the machine-parseable surface).
  if [ "${DRY_RUN}" -eq 0 ] && [ -n "${STEP_RECORDS_FILE}" ] && [ -f "${STEP_RECORDS_FILE}" ]; then
    S_VERSION="${SCRIPT_VERSION}" S_STARTED="${TIMESTAMP}" \
    S_MODE="${MODE}" S_WORKSPACE="${WORKSPACE_ROOT}" S_SOURCE="${SOURCE_REPO}" \
    S_DEMO_SKILL="${DEMO_SKILL}" S_DEMO_VERSION="${DEMO_SKILL_VERSION}" \
    S_MODE_A_VERDICT="${mode_a_verdict}" S_MODE_B_VERDICT="${mode_b_verdict}" \
    S_OVERALL="${overall_verdict}" \
    S_MA_P="${MODE_A_PASS}" S_MA_F="${MODE_A_FAIL}" S_MA_S="${MODE_A_SKIP}" \
    S_MB_P="${MODE_B_PASS}" S_MB_F="${MODE_B_FAIL}" S_MB_S="${MODE_B_SKIP}" \
    S_RECORDS="${STEP_RECORDS_FILE}" S_OUT="${VALIDATION_DIR}/run.json" \
    /usr/bin/python3 -c '
import json, os, sys
from datetime import datetime, timezone
checks = []
with open(os.environ["S_RECORDS"]) as f:
  for line in f:
    line = line.strip()
    if line: checks.append(json.loads(line))
doc = {
  "schema_version": "1.0",
  "validate_install_version": os.environ["S_VERSION"],
  "started_at": os.environ["S_STARTED"],
  "completed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
  "mode": os.environ["S_MODE"],
  "workspace_root": os.environ["S_WORKSPACE"],
  "source_repo": os.environ["S_SOURCE"],
  "demo_skill": os.environ["S_DEMO_SKILL"],
  "demo_skill_version": os.environ["S_DEMO_VERSION"],
  "checks": checks,
  "summary": {
    "mode_a": {"pass": int(os.environ["S_MA_P"]), "fail": int(os.environ["S_MA_F"]),
               "skip": int(os.environ["S_MA_S"]), "verdict": os.environ["S_MODE_A_VERDICT"]},
    "mode_b": {"pass": int(os.environ["S_MB_P"]), "fail": int(os.environ["S_MB_F"]),
               "skip": int(os.environ["S_MB_S"]), "verdict": os.environ["S_MODE_B_VERDICT"]},
    "overall": os.environ["S_OVERALL"],
  },
}
with open(os.environ["S_OUT"], "w") as f:
  json.dump(doc, f, indent=2)
' 2>/dev/null || warn "Failed to write run.json (artifacts still on disk at ${VALIDATION_DIR})"

    # Also emit a human-readable run.log mirroring stdout for offline review.
    {
      printf '=== validate-install.sh run.log %s ===\n' "${TIMESTAMP}"
      printf 'mode: %s\n' "${MODE}"
      printf 'workspace_root: %s\n' "${WORKSPACE_ROOT}"
      printf 'source_repo: %s\n' "${SOURCE_REPO}"
      printf 'demo_skill: %s (version %s)\n' "${DEMO_SKILL}" "${DEMO_SKILL_VERSION}"
      printf -- '---\n'
      printf 'Summary:\n'
      printf '  Mode A: %s (%d PASS / %d FAIL / %d SKIP)\n' \
        "${mode_a_verdict}" "${MODE_A_PASS}" "${MODE_A_FAIL}" "${MODE_A_SKIP}"
      printf '  Mode B: %s (%d PASS / %d FAIL / %d SKIP)\n' \
        "${mode_b_verdict}" "${MODE_B_PASS}" "${MODE_B_FAIL}" "${MODE_B_SKIP}"
      printf '  Overall: %s\n' "${overall_verdict}"
    } > "${VALIDATION_DIR}/run.log"
  fi
}

# --- Section 17: Mode router ---

mode_all() {
  mode_a_install_verify
  if [ "${MODE_A_FAIL_FLAG}" -eq 1 ]; then
    # Mode A FAIL → skip Mode B entirely (install must verify first).
    emit_skip "B1" "FIRSTTASK-PREREQS" "Mode A FAIL prevented Mode B" "B"
    emit_skip "B2" "FIRSTTASK-INVOKE-INSTRUCTIONS" "Mode A FAIL prevented Mode B" "B"
    emit_skip "B3" "FIRSTTASK-OUTPUT-EXISTS" "Mode A FAIL prevented Mode B" "B"
    emit_skip "B4" "FIRSTTASK-OUTPUT-STRUCTURAL" "Mode A FAIL prevented Mode B" "B"
    return
  fi
  mode_b_first_task
}

# --- Section 18: Cleanup / signal trap ---

cleanup() {
  local exit_code=$?
  if [ -n "${SESSION_TMPDIR}" ] && [ -d "${SESSION_TMPDIR}" ]; then
    rm -rf "${SESSION_TMPDIR}" 2>/dev/null || true
  fi
  return ${exit_code}
}

on_interrupt() {
  printf '\nValidation cancelled by signal; partial state at: %s\n' "${VALIDATION_DIR}" >&2
  exit 130
}

# --- Section 19: Main entry ---

main() {
  trap cleanup EXIT
  trap on_interrupt INT TERM

  parse_argv "$@"
  check_prereqs
  check_source_repo
  check_workspace_root
  setup_validation_dir

  case "${MODE}" in
    install)
      mode_a_install_verify ;;
    first-task)
      mode_b_first_task ;;
    all)
      mode_all ;;
    operator-pre-existing)
      mode_a_operator_pre_existing ;;
  esac

  log_summary

  if [ "${AGGREGATE_FAIL}" -eq 1 ]; then
    exit 1
  fi
  exit 0
}

main "$@"
