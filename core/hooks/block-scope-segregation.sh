#!/usr/bin/env bash
# block-scope-segregation.sh — PreToolUse hook: refuse to file PII / private-marked
# content to a scope:public work-tracker destination (#384).
# hook-owner: core/rules/bypass-mode-readiness/block-scope-segregation.md
#
# WHAT IT DOES (destination-sensitivity content gate — payload-triggered, per the
# ADR-031 precedent; NOT session-detection):
#   Fires on tracker-FILING verbs (Bash `gh issue create` / `gh api … issues` /
#   `gh issue|pr comment` / `gh project item-*`; MCP filing write-verbs). Resolves
#   the filing DESTINATION → its `scope` (and its `organization` binding) from
#   operator.toml `[trackers.<id>]`, through lib/tracker-config.sh, then:
#     scope:private, one organization or none → ALLOW (PII is permitted on a private
#                              destination).
#     scope:private, two or more organizations (#9289) → ORGANIZATION SCAN. The tracker's
#                              bound organization is resolved to its chain head (the
#                              path→organization resolver, #9288), and the tagged list's
#                              entries for every OTHER organization are scanned: a high
#                              entry → SEG-005 (always-block), a fuzzy one → SEG-006, an
#                              empty or incomplete read → SEG-002. A tracker that is
#                              unbound, or whose organization cannot be placed, gets the
#                              every-organization scan (SEG-006), then SEG-007.
#     scope:public           → CONTENT SCAN (reused PII substrate). A non-exempt
#                              needle → BLOCK.
#     unmapped + trackers configured → FAIL CLOSED (CD-1). The operator opted into
#                              segregation; an unmapped filing target is unsafe by
#                              default (do NOT silently allow toward public). With two
#                              or more organizations the every-organization scan runs
#                              first (SEG-006).
#     unmapped + NO trackers configured → ALLOW (back-compat single-stream; the
#                              operator has not opted into multi-destination).
#
# ENFORCEMENT POSTURE (fail-closed, per the #3877 A6.5 adversarial review — the
# original design failed OPEN; these three amendments are load-bearing):
#   CD-1  Fail-closed routing default. A private-scope project with an unset
#         work_tracker must NOT resolve to the public destination. The primary
#         fix is the intake-desk routing read path; the hook's contribution is the
#         unmapped-destination fail-closed default above (mode-gated warn-first).
#   CD-2  Tiered ALWAYS-BLOCK. A high-confidence identity/private needle → a
#         scope:public destination is blocked regardless of mode (warn/off/enforce)
#         — mirroring git-pre-commit-pii.sh (unconditional exit on a real match)
#         and block-autonomy-ceiling.sh (always_block). Warn-mode-first applies
#         ONLY to the fuzzy / destination-resolution layer (CD-1 unmapped, CD-3
#         empty-extraction). The allowlist + CLAUDE_HOOK_BYPASS remain the escapes.
#   CD-3  Fail-closed content-extraction. On the mapped-public branch, an empty /
#         unparseable content extraction fails closed (would-block in warn, block
#         in enforce) — UNLIKE block-gh-path-leak.sh, which allows an empty body.
#         On the MCP surface (Jira ADF description, Smartsheet cell values, Linear
#         description) empty-extraction is the common case, not the edge case.
#
# WHAT IT READS (#8332): on the Bash surface, the title and body the command posts,
#   through the shared reader lib/hosted-body.sh — inline --title / --body, --body-file
#   and -F body=@ files (quoted, variable or bare), a `gh api --input` JSON payload, a
#   here-document fed to the gh invocation, and the body of a $( … ) — never the command
#   string itself, so an operand PATH is not scanned as content. The reader's closed
#   resolution grammar is stated in its header. On a mapped scope:public destination the
#   readable text is scanned first, so a needle there is always blocked (SEG-004); then an
#   operand the reader could not read (a path built at run time, a file the same command
#   writes, an absent file, stdin it cannot see), a failed canary or an unusable reader is
#   CD-3's incomplete extraction (SEG-002). The read runs once, before routing, so the
#   private branch's organization scan reads the same text (#9289). The MCP surface reads its
#   content fields, the comment field (commentBody) included.
#
# ORGANIZATIONS (#9289): the count comes from a fast path that needs no resolver (a grep of
#   the operations root's _config/ for Organization records), then the resolver. Either cheap
#   signal at two or more while the resolver reports one or none is a count disagreement, a
#   not-evaluated case (SEG-007 count-disagreement). Organization ids are compared, never
#   printed: no reason, warn-log row or block-log row names one.
#
# NAMED LIMITS: a stale list that still names a superseded id beside its head counts both
#   ids; the stale list is Check 84's finding. The MCP destination and content field unions
#   are best-effort per server. A verb whose destination or body field is outside them is
#   unplaceable or unread.
#
# NOT REACHED: a nested operand the reader cannot read (tagged nested-unread, never
#   reported); nesting deeper than 3; gh run inside a script the command runs. gh project
#   item-* IS read here (the path-leak guard's gate does not admit that family).
#
# DETECTOR REUSE (honors the AC#3 "reuse the existing PII surface" mandate — no
#   new detector). Inline-reuse variant (DD-4 fallback — avoids regressing the
#   shipped git-pre-commit-pii.sh this release; extracting a shared
#   pii-needle-patterns.sh both hooks source is a flagged fast-follow):
#     - home-path + bare-instance leaks : core/deploy/tools/path-leak-patterns.sh
#                                         (path_leak_scan_line — already shared).
#     - phone + personal-email regexes  : the two generic PATTERNS from
#                                         git-pre-commit-pii.sh (patterns, not PII).
#     - coworker / org / client-project : the gitignored operator-instance needle
#       needles                           file via lib-instance-path.sh
#                                         (pmo_localized_needles). CD-4 extends this
#                                         surface with a private-PROJECT needle class.
#   NO real PII is hardcoded in this tracked file — only detection patterns + a
#   pointer to the gitignored needle file.
#
# Matcher scope: Bash, mcp__.*  (filing surfaces only). Registered LAST per matcher
#   (safety barriers evaluate first). Fires on every Bash/MCP call → the filing-verb
#   early-exit is load-bearing.
# Rule IDs: BLOCK-SCOPE-SEG-001..099
# Mode gating: own .scope-segregation-mode (warn / enforce / off). Initial = warn.
#   The ENFORCE flip for the fuzzy layer is a SEPARATE operator gate, NOT this
#   release's default; CD-2's always-block tier fires even in warn mode.
# Release: v3.91 (cross-platform-install-experience)

set -euo pipefail

# --- PATH PINNING (tamper resistance) ---
export PATH="/usr/bin:/bin"

readonly GREP="/usr/bin/grep"
readonly PRINTF="/usr/bin/printf"
readonly CAT="/bin/cat"
readonly TR="/usr/bin/tr"
readonly DATE="/bin/date"
readonly SHASUM="/usr/bin/shasum"
readonly AWK="/usr/bin/awk"
readonly SED="/usr/bin/sed"
readonly HEAD="/usr/bin/head"
# jq is resolved below via lib/dep-resolve.sh (once HOOK_DIR is known), from a fixed
# absolute-path allowlist — never $PATH — so the anti-hijack PATH pin still holds
# (GHSA-9cjm-v22x-4x33).

# --- METADATA ---
readonly HOOK_NAME="block-scope-segregation"
HOOK_DIR_RAW="$(cd "$(dirname "$0")" && pwd -P)"
readonly HOOK_DIR="$HOOK_DIR_RAW"
readonly ERROR_LOG="${HOOK_DIR}/hook-errors.log"
readonly BLOCK_LOG="${HOOK_DIR}/block-log.jsonl"
readonly BYPASS_LOG="${HOOK_DIR}/bypass-log.jsonl"
readonly WARN_LOG="${HOOK_DIR}/scope-segregation-warn-log.jsonl"
readonly MODE_FILE="${HOOK_DIR}/.scope-segregation-mode"
readonly ALLOWLIST="${HOOK_DIR}/../scope-segregation-allowlist.txt"

# Runtime operator config (the notify-version-skew.sh / block-autonomy-ceiling.sh
# runtime-read convention; XDG config dir). Read through lib/tracker-config.sh, the one
# tracker parser (shared with deploy.sh Check 85): its tracker_config_path honours
# PMO_PLATFORM_CONFIG_ROOT and is otherwise HOME-relative, so a sandboxed HOME (the test
# harness) redirects it deterministically. Sourced at STEP 2, for a filing verb only.
readonly TRACKER_CONFIG_LIB="${HOOK_DIR}/lib/tracker-config.sh"

# --- MODE DETECTION (own .scope-segregation-mode; default warn) — defined before
# the dependency gate so the gate's severity is mode-coupled and the value is
# resolvable without the helper. ---
get_mode() {
  local mode="warn"
  if [ -f "$MODE_FILE" ]; then
    mode="$("$CAT" "$MODE_FILE" 2>/dev/null | "$TR" -d '[:space:]' || echo warn)"
  fi
  case "$mode" in
    warn|enforce|off) "$PRINTF" '%s' "$mode" ;;
    *) "$PRINTF" 'warn' ;;
  esac
}

# --- LIB-GUARD MODE SNAPSHOT (resolved BEFORE the dependency guard, frozen readonly) ---
# The guard below sources $DEP_LIB inside its own condition, so by the time the guard's
# failure branch runs, everything that file defines is already in THIS shell — including
# a get_mode of its own. Resolving the mode inside the branch would let the artifact
# under adjudication choose its own verdict. Resolve it here and freeze it: a sourced
# file cannot overwrite a readonly. Routed through get_mode()/$MODE_FILE (never a
# literal mode path), so a hook that later moves to its own mode file follows for free.
LIB_GUARD_MODE="$(get_mode)"; readonly LIB_GUARD_MODE

# --- SHARED DEPENDENCY RESOLVER (mode-coupled: fail CLOSED in enforce, degrade in
# warn/off). Test readability BEFORE sourcing: bash 3.2 (macOS system bash) exits 1
# on a failed `.` of a missing file even inside an `if !` condition, and exit 1
# (unlike exit 2) is NON-blocking in the PreToolUse contract — a missing helper would
# fail OPEN. Also require deny_missing_primitive so a valid-but-stale lib (pre-fix, no
# helper) trips here. Severity is mode-coupled: a rule match in warn/off would not
# block, so an unusable helper must not block harder than a match would. ---
readonly DEP_LIB="${HOOK_DIR}/lib/dep-resolve.sh"
# shellcheck source=lib/dep-resolve.sh disable=SC1090,SC1091
if [ ! -r "$DEP_LIB" ] || ! "${BASH:-/bin/bash}" -n "$DEP_LIB" 2>/dev/null || ! . "$DEP_LIB" 2>/dev/null || ! command -v resolve_jq >/dev/null 2>&1 || ! command -v deny_missing_primitive >/dev/null 2>&1; then
  if [ "$LIB_GUARD_MODE" = "enforce" ]; then
    "$PRINTF" '[CLAUDE-HOOK:%s:LIB-MISSING] BLOCKED (fail-closed): dependency helper lib/dep-resolve.sh unavailable or invalid.\n' "$HOOK_NAME" >&2
    exit 2
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:LIB-MISSING] WARN (degraded, %s=%s): dependency helper lib/dep-resolve.sh unavailable or invalid; ALL rules for this hook are skipped this run. Reinstall the hook bundle (re-run docs/scripts/setup-workspace.sh) to restore enforcement.\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$LIB_GUARD_MODE" >&2
  exit 0
fi
JQ="$(resolve_jq)"; readonly JQ

# Shared path-leak primitive — co-located first (deployed .claude/hooks/ layout),
# then the repo/source layout (core/hooks/../deploy/tools/). Both yield
# path_leak_scan_line. Sourced lazily on the mapped-public branch (below) so an
# absent primitive never blocks unrelated Bash.
PRIMITIVE="${HOOK_DIR}/path-leak-patterns.sh"
[ -f "$PRIMITIVE" ] || PRIMITIVE="${HOOK_DIR}/../deploy/tools/path-leak-patterns.sh"
readonly PRIMITIVE

# Localized-needle resolver — co-located first (deployed layout co-ships it), then
# the source layout. Yields pmo_localized_needles.
NEEDLE_LIB="${HOOK_DIR}/lib-instance-path.sh"
[ -f "$NEEDLE_LIB" ] || NEEDLE_LIB="${HOOK_DIR}/../deploy/lib-instance-path.sh"
readonly NEEDLE_LIB

# The path→organization resolver (#9288) — co-deployed into lib/ with its two Python
# siblings (deployed layout), else the source layout. Called only on the private and
# unmapped branches, and only when Organization records exist.
RESOLVER="${HOOK_DIR}/lib/resolve-path-organization.py"
[ -f "$RESOLVER" ] || RESOLVER="${HOOK_DIR}/../deploy/tools/resolve-path-organization.py"
readonly RESOLVER
readonly PYTHON3="/usr/bin/python3"
readonly CUT="/usr/bin/cut"
# The tagged list's block header (#9286): one organization and one confidence per block.
readonly HEADER_RE='^# protection: organization=([a-z0-9][a-z0-9-]*) confidence=(high|fuzzy)$'

# --- ERROR HANDLERS ---
log_error() {
  local ts; ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
  "$PRINTF" '%s [%s] %s\n' "$ts" "$HOOK_NAME" "$1" >> "$ERROR_LOG" 2>/dev/null || true
}

# Fail-CLOSED on rule-evaluation error (exit 2 blocks) — a security control that
# errors must not fail open. Mirrors block-autonomy-ceiling.sh's ERR posture.
# shellcheck disable=SC2154
trap 'rc=$?; log_error "RULE-EVAL-ERROR at line $LINENO (exit $rc)"; "$PRINTF" "[CLAUDE-HOOK:%s:HOOK-ERROR] BLOCKED: rule-eval error at line %s (exit %s). See %s.\n" "$HOOK_NAME" "$LINENO" "$rc" "$ERROR_LOG" >&2; exit 2' ERR

# --- READ INPUT (jq-free; stdin is consumed exactly once) ---
INPUT="$(cat)"

# --- CLAUDE_HOOK_BYPASS escape hatch — evaluated BEFORE the jq gate so it works even
# when jq is unresolvable (GHSA-9cjm-v22x-4x33). Anti-injection protected mid-session
# by block-destructive.sh BLOCK-DESTRUCTIVE-023. ---
if [ "${CLAUDE_HOOK_BYPASS:-}" = "1" ]; then
  ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
  if [ -n "$JQ" ]; then
    btool="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '.tool_name // empty' 2>/dev/null || echo unknown)"
    # shellcheck disable=SC2016
    "$JQ" -c -n --arg ts "$ts" --arg hook "$HOOK_NAME" --arg tool "$btool" \
      '{ts:$ts, hook:$hook, tool:$tool, action:"bypass"}' >> "$BYPASS_LOG" 2>/dev/null || true
  else
    "$PRINTF" '{"ts":"%s","hook":"%s","action":"bypass","note":"jq-unresolved"}\n' "$ts" "$HOOK_NAME" >> "$BYPASS_LOG" 2>/dev/null || true
  fi
  exit 0
fi

# --- Master-activation gate (#310) — layer 2, AFTER CLAUDE_HOOK_BYPASS and BEFORE the
# .scope-segregation-mode read. CLASS=security (D-R9): master-OFF NEVER makes this hook
# inert — the security/floor class always enforces (public-surface security is paramount;
# a silently disabled public-PII->public-destination guard -> an IRREVERSIBLE leak). It
# goes inert ONLY on the operator's explicit, logged security_class_master_optout=true.
# Fail-toward-current-behavior: a missing lib does NOT gate. Read jq-free from the XDG config. ---
readonly MASTER_ENABLE_CLASS="security"
readonly MASTER_LIB="${HOOK_DIR}/lib/master-enable.sh"
if [ -r "$MASTER_LIB" ]; then . "$MASTER_LIB" 2>/dev/null || true; fi
if command -v master_enable_gate >/dev/null 2>&1; then master_enable_gate "$MASTER_ENABLE_CLASS"; fi

# --- DEPENDENCY GATE (mode-aware fail-closed — GHSA-9cjm-v22x-4x33). A control that
# cannot parse its input must not block SOFTER than a rule match would: enforce fails
# CLOSED (exit 2); warn/off degrade to a non-blocking note (a warn-mode match itself
# never blocks). Runs AFTER the bypass short-circuit + mode read. ---
if [ -z "$JQ" ]; then
  log_error "DEPENDENCY-MISSING: jq not found on the pinned tool path"
  _jqmiss_mode="$(get_mode)"
  if [ "$_jqmiss_mode" = "enforce" ]; then
    deny_missing_dep jq "$HOOK_NAME" "$PRINTF"
    exit 2   # caller owns the fail-closed exit (GHSA-g9g6) — never trust the callee to terminate
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:DEPENDENCY-DEGRADED] WARN (degraded, .scope-segregation-mode=%s): jq not found; scope-segregation scan skipped.\n' "$HOOK_NAME" "$_jqmiss_mode" >&2
  exit 0
fi

# --- VALIDATE INPUT ---
if ! "$PRINTF" '%s' "$INPUT" | "$JQ" -e . >/dev/null 2>&1; then
  log_error "INVALID-INPUT: malformed JSON"
  "$PRINTF" '[CLAUDE-HOOK:%s:INPUT-INVALID] BLOCKED: malformed hook input JSON.\n' "$HOOK_NAME" >&2
  exit 2
fi

TOOL_NAME="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '.tool_name // empty')"

# --- EARLY EXIT: out-of-scope tool calls (fires on every Bash/MCP call) ---
case "$TOOL_NAME" in
  Bash) ;;      # gh filing surface — evaluate
  mcp__*) ;;    # MCP filing surface — evaluate
  *) exit 0 ;;  # anything else — allow
esac

# --- Workspace-scope gate (#4436) — layer 3, AFTER the master-activation gate and
# BEFORE the .mode / rule path. Precedence: bypass -> master -> SCOPE -> .mode -> rule.
# CWD is extracted here (this hook did not previously need it) purely to feed the guard.
# Inverted fail direction on the cwd axis, NOT on the lib axis. See lib/scope-guard.sh. ---
CWD="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '.cwd // empty')"
readonly SCOPE_GUARD_LIB="${HOOK_DIR}/lib/scope-guard.sh"
if [ -r "$SCOPE_GUARD_LIB" ]; then . "$SCOPE_GUARD_LIB" 2>/dev/null || true; fi
if command -v scope_guard_gate >/dev/null 2>&1; then scope_guard_gate "$CWD"; fi

# --- LOGGING HELPERS ---
digest() {
  "$PRINTF" '%s' "$1" | "$SHASUM" -a 256 | "$GREP" -oE '^[a-f0-9]+' | "$HEAD" -c 16
}

log_warn() {
  local rule_id="$1"; local reason="$2"; local evidence_digest="$3"
  local ts; ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
  # shellcheck disable=SC2016
  "$JQ" -c -n --arg ts "$ts" --arg hook "$HOOK_NAME" --arg rule "$rule_id" \
    --arg tool "$TOOL_NAME" --arg reason "$reason" --arg evidence_digest "$evidence_digest" \
    '{ts:$ts, hook:$hook, rule:$rule, tool:$tool, reason:$reason, evidence_digest:$evidence_digest}' \
    >> "$WARN_LOG" 2>/dev/null || true
}

# log_block records a content DIGEST only — never raw matched PII (mirrors the
# suite's digest-logging convention).
log_block() {
  local rule_id="$1"; local evidence="$2"
  local ts; ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
  local evidence_digest; evidence_digest="$(digest "$evidence")"
  # shellcheck disable=SC2016
  "$JQ" -c -n --arg ts "$ts" --arg hook "$HOOK_NAME" --arg rule "$rule_id" \
    --arg tool "$TOOL_NAME" --arg evidence_digest "$evidence_digest" \
    '{ts:$ts, hook:$hook, rule:$rule, tool:$tool, evidence_digest:$evidence_digest}' \
    >> "$BLOCK_LOG" 2>/dev/null || true
}

# apply_block — MODE-GATED block (warn / off / enforce). Used by the fuzzy /
# destination-resolution layer (CD-1 unmapped, CD-3 empty-extraction).
apply_block() {
  local rule_id="$1"; local reason="$2"; local override="$3"; local evidence="${4:-$TOOL_NAME}"
  local mode; mode="$(get_mode)"
  case "$mode" in
    warn)
      log_warn "$rule_id" "$reason" "$(digest "$evidence")"
      "$PRINTF" '[CLAUDE-HOOK:%s:%s] WARN (would-block, .scope-segregation-mode=warn): %s\n' "$HOOK_NAME" "$rule_id" "$reason" >&2
      exit 0
      ;;
    off)
      exit 0
      ;;
    enforce|*)
      log_block "$rule_id" "$evidence"
      "$PRINTF" '[CLAUDE-HOOK:%s:%s] BLOCKED: %s\nOverride: %s\n' "$HOOK_NAME" "$rule_id" "$reason" "$override" >&2
      exit 2
      ;;
  esac
}

# always_block — UNCONDITIONAL block (mode-independent), for CD-2's high-confidence
# identity/private-needle → scope:public crown-jewel class. Mirrors
# block-autonomy-ceiling.sh always_block + git-pre-commit-pii.sh's unconditional
# exit. Honors .scope-segregation-mode=off ONLY as a full kill-switch (an explicit
# operator disable), but NOT warn — a warn window must not be a window of
# irreversible public PII exposure. The allowlist + CLAUDE_HOOK_BYPASS are the
# per-match / per-session escapes (both evaluated before this fires). The optional fifth
# argument is the posture phrase; its default is SEG-004's, so SEG-004's output is unchanged.
always_block() {
  local rule_id="$1"; local reason="$2"; local override="$3"; local evidence="${4:-$TOOL_NAME}"
  local posture="${5:-(always-enforce; identity/private PII → public destination)}"
  local mode; mode="$(get_mode)"
  if [ "$mode" = "off" ]; then
    exit 0
  fi
  log_block "$rule_id" "$evidence"
  "$PRINTF" '[CLAUDE-HOOK:%s:%s] BLOCKED %s: %s\nOverride: %s\n' "$HOOK_NAME" "$rule_id" "$posture" "$reason" "$override" >&2
  exit 2
}

# filing_gate_not_evaluated — the filing-verb gate's here-string could not be created, so
# nothing read the command and no rule below can run. Mode-coupled (ADR-078 D2), as this hook's
# missing-jq posture is: enforce refuses; warn and off stand down loudly. Never returns.
filing_gate_not_evaluated() {
  log_error "INPUT-NOT-EVALUATED: the filing-verb gate's here-string could not be created (temp file)"
  if [ "$LIB_GUARD_MODE" = "enforce" ]; then
    "$PRINTF" '[CLAUDE-HOOK:%s:INPUT-NOT-EVALUATED] BLOCKED (fail-closed): the command could not be handed to the filing-verb gate (bash could not create the temp file behind its here-string); this is not a clean result: the hook could not evaluate its input. See %s.\n' "$HOOK_NAME" "$ERROR_LOG" >&2
    exit 2
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:INPUT-NOT-EVALUATED] WARN (degraded, .scope-segregation-mode=%s): the command could not be handed to the filing-verb gate (bash could not create the temp file behind its here-string); this is not a clean result: scope-segregation scan skipped.\n' "$HOOK_NAME" "$LIB_GUARD_MODE" >&2
  exit 0
}

# ==========================================================================
# STEP 1 — FILING-VERB EARLY EXIT (performance: fires on every Bash/MCP call)
# ==========================================================================
# Only content-BEARING filing verbs to a work tracker are in scope. Everything
# else (reads, non-filing writes, arbitrary Bash) → allow.
COMMAND=""
FILING=0
case "$TOOL_NAME" in
  Bash)
    COMMAND="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '.tool_input.command // empty')"
    [ -z "$COMMAND" ] && exit 0
    # gh issue/pr create|comment ; gh api POST-ish to issues/pulls ; gh project item-*
    # FED BY HERE-STRING, NEVER BY A PIPE (GHSA-xxjm-mhfm-xq5v). Piped into `grep -q`, a filing
    # command longer than the pipe's capacity (64 KiB) killed its writer with SIGPIPE,
    # `pipefail` turned that into this test's status, and the filing read as "not a filing" —
    # every rule below was skipped. An empty _gate_rc means bash could not create the temp file
    # behind the here-string: filing_gate_not_evaluated (mode-coupled). Pinned by
    # tests/ghsa-xxjm-long-input-matchers.test.sh — keep the gate line's shape in step with
    # that suite's to_old_shape.
    _gate_rc=
    { _gate_rc=0; "$GREP" -qE 'gh[[:space:]]+(issue|pr)[[:space:]]+(create|comment)|gh[[:space:]]+api[[:space:]]+[^|;&]*(issues|pulls)|gh[[:space:]]+project[[:space:]]+item-(create|add)' || _gate_rc=$?; } <<< "$COMMAND" || true
    [ -n "$_gate_rc" ] || filing_gate_not_evaluated
    if [ "$_gate_rc" = 0 ]; then
      FILING=1
    fi
    ;;
  mcp__*)
    # Narrowed FILING subset of the block-mcp-writes write-verb set: verbs that
    # create or add CONTENT to a work item (create/add/comment/post/insert/
    # update/edit/replace). Non-filing MCP writes (share/permission/…) and all
    # MCP reads are out of scope.
    if "$PRINTF" '%s' "$TOOL_NAME" | "$GREP" -qE '^mcp__[^_]+__(create|add|comment|post|insert|update|edit|replace)(_|[A-Z]|$)'; then
      FILING=1
    fi
    ;;
esac
[ "$FILING" -eq 1 ] || exit 0

# ==========================================================================
# STEP 2 — DESTINATION → TRACKER RESOLUTION (operator.toml [trackers.<id>])
# ==========================================================================
# The tracker parser is gated like the dependency helper: readable, parseable (bash -n),
# sourced inside the condition and its API verified. The failure is mode-coupled
# (ADR-078 D6): enforce refuses; warn and off stand down loudly, since a rule match there
# would not block either. A filing whose destination cannot be resolved is never judged on
# a guess.
# shellcheck source=lib/tracker-config.sh disable=SC1090,SC1091
if [ ! -r "$TRACKER_CONFIG_LIB" ] || ! "${BASH:-/bin/bash}" -n "$TRACKER_CONFIG_LIB" 2>/dev/null || ! . "$TRACKER_CONFIG_LIB" 2>/dev/null || ! command -v tracker_resolve_dest >/dev/null 2>&1 || ! command -v tracker_config_path >/dev/null 2>&1; then
  log_error "LIB-MISSING: $TRACKER_CONFIG_LIB did not provide the tracker parser"
  if [ "$LIB_GUARD_MODE" = "enforce" ]; then
    "$PRINTF" '[CLAUDE-HOOK:%s:LIB-MISSING] BLOCKED (fail-closed): tracker parser lib/tracker-config.sh unavailable or invalid.\n' "$HOOK_NAME" >&2
    exit 2
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:LIB-MISSING] WARN (degraded, %s=%s): tracker parser lib/tracker-config.sh unavailable or invalid; this filing was not checked. Reinstall the hook bundle (re-run docs/scripts/setup-workspace.sh) to restore enforcement.\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$LIB_GUARD_MODE" >&2
  exit 0
fi
OPERATOR_TOML="$(tracker_config_path)"; readonly OPERATOR_TOML

# trackers_configured — 0 (yes, ≥1 [trackers.*] section) / 1 (no).
trackers_configured() {
  [ -r "$OPERATOR_TOML" ] || return 1
  "$GREP" -qE '^[[:space:]]*\[trackers\.[^]]+\]' "$OPERATOR_TOML" 2>/dev/null
}

# Extract the filing destination identifier from the payload (best-effort per the
# feasibility note — v1 covers the shapes an operator actually declares; an
# unknown shape resolves to "" → unmapped → CD-1 branch).
DEST_ID=""
case "$TOOL_NAME" in
  Bash)
    # gh --repo <owner/name>  |  gh api …/repos/<owner/name>/…
    DEST_ID="$("$PRINTF" '%s' "$COMMAND" | "$GREP" -oE -- '--repo[[:space:]]+[^[:space:];&|]+' | "$HEAD" -1 | "$AWK" '{print $2}' || true)"
    if [ -z "$DEST_ID" ]; then
      DEST_ID="$("$PRINTF" '%s' "$COMMAND" | "$GREP" -oE 'repos/[^/[:space:]]+/[^/[:space:]]+' | "$HEAD" -1 | "$SED" 's#repos/##' || true)"
    fi
    ;;
  mcp__*)
    # Common id fields across declared MCP servers (Jira projectKey/cloudId,
    # Smartsheet sheetId, Linear teamId, GitHub owner/repo). Best-effort union.
    DEST_ID="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '
      .tool_input // {} |
      ( .projectKey // .project // .repo // .repository // .owner // .sheetId
        // .sheet_id // .teamId // .team_id // .cloudId // .boardId // .board_id
        // .space // .spaceKey // empty ) | tostring' 2>/dev/null || true)"
    [ "$DEST_ID" = "null" ] && DEST_ID=""
    ;;
esac

# Resolve DEST_ID to its tracker row: exact first, then normalized, then segment-bounded
# containment, the longest identifier winning (lib/tracker-config.sh). SCOPE is the row's
# fourth field and the organization BINDING its fifth. BINDING names an organization: it is
# passed to the resolver and compared, never printed.
SCOPE=""
BINDING=""
if [ -n "$DEST_ID" ]; then
  _row="$(tracker_resolve_dest "$DEST_ID" "$OPERATOR_TOML")"
  if [ -n "$_row" ]; then
    SCOPE="$("$PRINTF" '%s\n' "$_row" | "$CUT" -f4)"
    BINDING="$("$PRINTF" '%s\n' "$_row" | "$CUT" -f5)"
  fi
fi

# ==========================================================================
# STEP 3 — CONTENT EXTRACTION (one read, before any routing)
# ==========================================================================
# Extract the authored content (title + body + comment). Bash: through the shared reader
# lib/hosted-body.sh (#8332), fields body,title. MCP: the content-bearing fields. The read
# runs once, here, above every scope exit: the private branch scans for other organizations'
# entries at two or more organizations, so it reads the same text the public scan reads.
# An install with one organization or none takes the same exits as before; it only pays the
# read. NE_WHAT is set when the Bash read was incomplete — an operand the reader could not
# read, a failed canary, or an unusable reader. Every branch reports it only AFTER its own
# needle scan (AT-2: the order is load-bearing, so a needle in readable text is always
# reported even when a sibling operand is unread).
CONTENT=""
NE_WHAT=""
HB_STATUS=not-evaluated; HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""; HB_FORMS=""
case "$TOOL_NAME" in
  Bash)
    # Reader gate (DD-5; ADR-078 D6/D7). Missing, syntactically broken (bash -n), or
    # sourcing cleanly yet defining nothing → SEG-002, not SEG-003 (SEG-003 names the PII
    # primitive only). Sourced only for a filing verb, so an absent reader never blocks
    # unrelated Bash. The API is verified (command -v), never mere file existence, and
    # through the canary entry point, so this source names the extractor only at its one
    # call below.
    readonly HOSTED_BODY_LIB="${HOOK_DIR}/lib/hosted-body.sh"
    _hb_lib_ok=0
    if [ -f "$HOSTED_BODY_LIB" ] && "${BASH:-/bin/bash}" -n "$HOSTED_BODY_LIB" 2>/dev/null; then
      # shellcheck source=/dev/null
      . "$HOSTED_BODY_LIB" 2>/dev/null || true
      command -v hosted_body_canary >/dev/null 2>&1 && _hb_lib_ok=1
    fi
    if [ "$_hb_lib_ok" -ne 1 ]; then
      log_error "PRIMITIVE-MISSING-OR-INVALID: $HOSTED_BODY_LIB did not provide the hosted-body reader"
      NE_WHAT="the hosted-body reader lib/hosted-body.sh is absent, unparseable or defines nothing"
    else
      # The canary runs first: a reader that parses and sources yet reads nothing (a broken
      # awk, a stale or tampered lib) must fail closed rather than report an empty body. The
      # extractor is then called once, as a plain statement — never a condition, never with
      # `|| …`, never in a command substitution — so a fault inside it can only surface
      # through HB_STATUS.
      hosted_body_canary "$JQ"
      if [ "$HB_STATUS" = "ok" ] && [ "$HB_TEXT" = "hb-canary-7f3a" ]; then
        hosted_body_extract "$COMMAND" "$CWD" "$JQ" body,title
        CONTENT="$HB_TEXT"
        if [ -n "$HB_UNREAD" ]; then
          _first="${HB_UNREAD%%$'\n'*}"
          _op="${_first#*$'\t'}"
          NE_WHAT="the body operand '${_op:0:120}' could not be read (${_first%%$'\t'*})"
        elif [ "$HB_STATUS" != "ok" ]; then
          NE_WHAT="the body could not be read (${HB_FORMS//$'\n'/, })"
        fi
      else
        HB_STATUS=not-evaluated; HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""
        NE_WHAT="the hosted-body reader failed its canary, so nothing it reports can be trusted"
      fi
    fi
    ;;
  mcp__*)
    CONTENT="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '
      .tool_input // {} |
      [ .title, .body, .description, .text, .comment, .commentBody, .summary, .name,
        ( .fields // {} | .summary ), ( .fields // {} | .description | tostring ) ]
      | map(select(. != null and . != "")) | join("\n")' 2>/dev/null || true)"
    [ "$CONTENT" = "null" ] && CONTENT=""
    ;;
esac

CONTENT_STRIPPED="$("$PRINTF" '%s' "$CONTENT" | "$TR" -d '[:space:]' || true)"

# --- Allowlist exemption (fixed-string, whole-line): a known-safe content line the
# operator has registered as a false-positive escape. ---
line_is_allowlisted() {
  local line="$1"
  [ -f "$ALLOWLIST" ] || return 1
  # A non-comment, non-blank allowlist entry that appears as a substring of the line.
  local entry
  while IFS= read -r entry; do
    case "$entry" in ''|'#'*) continue ;; esac
    case "$line" in *"$entry"*) return 0 ;; esac
  done < "$ALLOWLIST"
  return 1
}

# line_matches_needles LINE SET — 0 when LINE carries one of SET's newline-separated needles
# (fixed-string, case-insensitive). SEG-004's needle clause, factored so the organization
# scans reuse it. The line is fed by here-string, never piped into a short-circuiting grep
# (GHSA-xxjm-mhfm-xq5v). A here-string bash could not create, or a grep error, counts as a
# match: this is a fail-closed scan, so an unevaluated line is never read as clean.
line_matches_needles() {
  local _lm_rc=
  [ -n "$2" ] || return 1
  { _lm_rc=0; "$GREP" -iFqf <("$PRINTF" '%s\n' "$2") || _lm_rc=$?; } <<< "$1" || true
  [ "$_lm_rc" != 1 ]
}

# scan_content_for SET — print the first non-allowlisted CONTENT line that carries one of
# SET's needles, or nothing. The line is evidence only: callers digest it, never print it.
scan_content_for() {
  local _sc_line
  [ -n "$1" ] || return 0
  while IFS= read -r _sc_line || [ -n "$_sc_line" ]; do
    [ -z "$_sc_line" ] && continue
    line_is_allowlisted "$_sc_line" && continue
    if line_matches_needles "$_sc_line" "$1"; then
      "$PRINTF" '%s' "$_sc_line"
      return 0
    fi
  done <<EOF
$CONTENT
EOF
}

# evidence_of LINE — the digest input logged for an organization-scan hit: the line,
# left-trimmed, its first 80 characters. Parameter expansion, not a pipe into head.
evidence_of() {
  local _ev="$1"
  _ev="${_ev#"${_ev%%[![:space:]]*}"}"
  "$PRINTF" '%s' "${_ev:0:80}"
}

# Localized needles (coworker / org / CD-4 client-project) via the single resolver
# (pmo_localized_needles, CIAC-4). Idempotent; every branch that scans calls it.
NEEDLE_FILE=""
NEEDLE_CLEANED=""
_needles_loaded=0
load_needles() {
  [ "$_needles_loaded" = 1 ] && return 0
  _needles_loaded=1
  if [ -f "$NEEDLE_LIB" ]; then
    # shellcheck source=/dev/null
    . "$NEEDLE_LIB" 2>/dev/null || true
    command -v pmo_localized_needles >/dev/null 2>&1 && NEEDLE_FILE="$(pmo_localized_needles 2>/dev/null || true)"
  fi
  if [ -n "$NEEDLE_FILE" ] && [ -r "$NEEDLE_FILE" ]; then
    NEEDLE_CLEANED="$("$GREP" -vE '^[[:space:]]*(#|$)' "$NEEDLE_FILE" 2>/dev/null || true)"
  fi
  return 0
}

# ==========================================================================
# THE ORGANIZATION SCANS (#9289) — used on the private and unmapped branches only
# ==========================================================================
# The tagged list's header grammar (#9286): a whole line `# protection: organization=<id>
# confidence=<high|fuzzy>` opens a block. An entry before any header, or after a header that
# fails the grammar, is neutral. Organization ids from the list, from the binding and from the
# resolver are held in variables and compared; none is ever printed, logged or put in a reason.

# list_tag_orgs — the distinct non-neutral organization ids the list's headers name.
list_tag_orgs() {
  [ -n "$NEEDLE_FILE" ] && [ -r "$NEEDLE_FILE" ] || return 0
  _HDR_RE="$HEADER_RE" LC_ALL=C "$AWK" '
    $0 ~ ENVIRON["_HDR_RE"] { split($0, p, /[= ]/); if (p[4] != "neutral" && !(p[4] in s)) { s[p[4]] = 1; print p[4] } }
  ' "$NEEDLE_FILE" 2>/dev/null || true
}

# tagged_entries — "organization<TAB>confidence<TAB>value" for every entry in the list.
tagged_entries() {
  [ -n "$NEEDLE_FILE" ] && [ -r "$NEEDLE_FILE" ] || return 0
  _HDR_RE="$HEADER_RE" LC_ALL=C "$AWK" '
    BEGIN { org = "neutral"; conf = "high" }
    /^# protection:/ {
      if ($0 ~ ENVIRON["_HDR_RE"]) { split($0, p, /[= ]/); org = p[4]; conf = p[6] }
      else { org = "neutral"; conf = "high" }
      next
    }
    /^[[:space:]]*(#|$)/ { next }
    { printf "%s\t%s\t%s\n", org, conf, $0 }
  ' "$NEEDLE_FILE" 2>/dev/null || true
}

# workspace_root — CLAUDE_WORKSPACE_ROOT when set; else the workspace this hook is deployed
# in (${HOOK_DIR}/../..) when that directory exists; else $HOME/Claude. The convention of
# lib/scope-guard.sh and lib/platform-membership.sh.
workspace_root() {
  if [ -n "${CLAUDE_WORKSPACE_ROOT:-}" ]; then
    "$PRINTF" '%s' "$CLAUDE_WORKSPACE_ROOT"
  elif [ -d "${HOOK_DIR}/../.." ]; then
    "$PRINTF" '%s' "${HOOK_DIR}/../.."
  else
    "$PRINTF" '%s' "${HOME}/Claude"
  fi
}

# org_candidates OPS — the fast path, which needs no resolver: the number of files under
# <OPS>/_config/*.md and <OPS>/_config/*/*.md holding a line that matches
# entity_type:.*organi[sz]ation (case-insensitive). It is a superset of the resolver's
# discovery, so it can report a false candidate, never a false zero. Prints "unknown" when
# _config, a folder in it, or a file in it exists but cannot be listed or read: a read
# failure is never taken for zero.
org_candidates() {
  local cfg="$1/_config" f d n=0 rc
  if [ ! -e "$cfg" ]; then "$PRINTF" '0'; return 0; fi
  if [ ! -d "$cfg" ] || [ ! -r "$cfg" ] || [ ! -x "$cfg" ]; then "$PRINTF" 'unknown'; return 0; fi
  for d in "$cfg"/*/; do
    [ -d "$d" ] || continue
    if [ ! -r "$d" ] || [ ! -x "$d" ]; then "$PRINTF" 'unknown'; return 0; fi
  done
  for f in "$cfg"/*.md "$cfg"/*/*.md; do
    [ -f "$f" ] || continue
    if [ ! -r "$f" ]; then "$PRINTF" 'unknown'; return 0; fi
    rc=0
    "$GREP" -qiE 'entity_type:.*organi[sz]ation' "$f" 2>/dev/null || rc=$?
    case "$rc" in
      0) n=$((n + 1)) ;;
      1) ;;
      *) "$PRINTF" 'unknown'; return 0 ;;
    esac
  done
  "$PRINTF" '%s' "$n"
}

# resolve_org VALUE — one resolver --org call (resolve-path-organization.py, #9288). Sets
# R_RC to its exit code, or "unavailable" when the resolver or Python is missing or printed
# nothing; R_COUNT to organization_count ("" when unknown); R_HEAD to organization_id. The
# resolver's stderr is discarded and its organization_id is never echoed.
R_RC=unavailable; R_COUNT=""; R_HEAD=""
resolve_org() {
  local _ro_out="" _ro_rc=0
  R_RC=unavailable; R_COUNT=""; R_HEAD=""
  [ -f "$RESOLVER" ] && [ -x "$PYTHON3" ] || return 0
  _ro_out="$("$PYTHON3" -E -s "$RESOLVER" --org "$1" --root "$ORG_OPS" --workspace-root "$ORG_WS" --json 2>/dev/null)" || _ro_rc=$?
  if [ -z "$_ro_out" ]; then
    # No answer on stdout. A usage or path error (2, 3) leaves the count unknown; anything
    # else means the resolver could not run.
    case "$_ro_rc" in 2|3) R_RC="$_ro_rc" ;; esac
    return 0
  fi
  R_COUNT="$("$PRINTF" '%s' "$_ro_out" | "$JQ" -r '.organization_count // empty | tostring' 2>/dev/null || true)"
  case "$R_COUNT" in ''|*[!0-9]*) R_COUNT=""; return 0 ;; esac
  R_HEAD="$("$PRINTF" '%s' "$_ro_out" | "$JQ" -r '.organization_id // empty' 2>/dev/null || true)"
  R_RC="$_ro_rc"
  return 0
}

# org_norm_map — "raw<TAB>head" for each organization a header names, each normalized through
# its own resolver --org call (one fork per distinct id; INT-7). An id the resolver cannot
# resolve maps to itself, so it still counts as an organization.
org_norm_map() {
  local _nm_raw
  for _nm_raw in $(list_tag_orgs); do
    resolve_org "$_nm_raw"
    if [ "$R_RC" = 0 ] && [ -n "$R_HEAD" ]; then
      "$PRINTF" '%s\t%s\n' "$_nm_raw" "$R_HEAD"
    else
      "$PRINTF" '%s\t%s\n' "$_nm_raw" "$_nm_raw"
    fi
  done
}

# org_scan_set HEAD — "confidence<TAB>value" for every needle an organization scan checks:
# each entry whose normalized organization is neither HEAD nor neutral, minus the shared
# values (ADR-245 item 8; FM-4). Shared means:
#   - a value that appears, case-folded, under two or more distinct normalized organizations;
#   - with a HEAD, an entry that, case-folded, is a substring of one of HEAD's own entries,
#     or contains one.
# A shared value is still in the full list, so it still blocks at a public destination. An
# empty HEAD is the every-organization scan (the unplaceable and unmapped branches).
org_scan_set() {
  local _os_map
  _os_map="$(org_norm_map)"
  _OS_HEAD="$1" LC_ALL=C "$AWK" -F'\t' '
    BEGIN { H = ENVIRON["_OS_HEAD"]; n = 0; h = 0 }
    NR == FNR { if ($1 != "") m[$1] = $2; next }
    {
      o = ($1 == "neutral") ? "neutral" : (($1 in m) ? m[$1] : $1)
      k = tolower($3)
      n++; O[n] = o; C[n] = $2; V[n] = $3; K[n] = k
      if (o != "neutral" && !((k, o) in seen)) { seen[k, o] = 1; cnt[k]++ }
      if (H != "" && o == H) hv[++h] = k
    }
    END {
      for (i = 1; i <= n; i++) {
        if (O[i] == "neutral" || (H != "" && O[i] == H) || cnt[K[i]] >= 2) continue
        sh = 0
        for (j = 1; j <= h; j++) if (index(hv[j], K[i]) || index(K[i], hv[j])) { sh = 1; break }
        if (!sh) printf "%s\t%s\n", C[i], V[i]
      }
    }' <("$PRINTF" '%s\n' "$_os_map") <(tagged_entries) 2>/dev/null || true
}

# set_of CONF ROWS — the values of ROWS (org_scan_set output) at confidence CONF.
set_of() {
  "$PRINTF" '%s\n' "$2" | LC_ALL=C "$AWK" -F'\t' -v c="$1" '$1 == c { sub(/^[^\t]*\t/, ""); print }' 2>/dev/null || true
}

# org_picture BINDING — read the organization picture for this filing. Sets ORG_WS, ORG_OPS,
# ORG_CAND (the fast path's count, or "unknown") and:
#   ORG_STATE  none  (zero or one organization, the signals agreeing: nothing to scan)
#              bound (two or more organizations, the binding resolved to ORG_HEAD)
#              unplaceable (ORG_REASON names why: binding-absent, binding-unresolvable,
#              binding-neutral, resolver-unavailable, list-untagged or count-disagreement)
org_picture() {
  local _op_tags
  ORG_STATE=none; ORG_HEAD=""; ORG_REASON=""
  ORG_WS="$(workspace_root)"
  load_needles
  if command -v pmo_operations_path_for >/dev/null 2>&1; then
    ORG_OPS="$(pmo_operations_path_for "$ORG_WS")"
  else
    ORG_OPS="${ORG_WS}/projects"
  fi
  ORG_CAND="$(org_candidates "$ORG_OPS")"
  [ "$ORG_CAND" = 0 ] && return 0
  if [ "$ORG_CAND" = unknown ]; then ORG_STATE=unplaceable; ORG_REASON=resolver-unavailable; return 0; fi
  resolve_org "$1"
  if [ "$R_RC" = unavailable ]; then ORG_STATE=unplaceable; ORG_REASON=resolver-unavailable; return 0; fi
  if [ -z "$R_COUNT" ]; then
    ORG_STATE=unplaceable
    if [ -z "$1" ]; then ORG_REASON=binding-absent; else ORG_REASON=binding-unresolvable; fi
    return 0
  fi
  _op_tags="$(list_tag_orgs | "$GREP" -c . || true)"
  if [ "$R_COUNT" -le 1 ]; then
    # Count disagreement (CD-2): either cheap signal says two or more while the resolver says
    # at most one, so the count is unknown, not one.
    if [ "$ORG_CAND" -ge 2 ] || [ "${_op_tags:-0}" -ge 2 ]; then
      ORG_STATE=unplaceable; ORG_REASON=count-disagreement
    fi
    return 0
  fi
  if [ "$R_RC" = 0 ] && [ -n "$R_HEAD" ]; then
    if [ "${_op_tags:-0}" -eq 0 ]; then ORG_STATE=unplaceable; ORG_REASON=list-untagged; return 0; fi
    ORG_STATE=bound; ORG_HEAD="$R_HEAD"
    return 0
  fi
  ORG_STATE=unplaceable
  if [ -z "$1" ]; then
    ORG_REASON=binding-absent
  elif [ "$R_RC" = 15 ]; then
    ORG_REASON=binding-neutral
  else
    ORG_REASON=binding-unresolvable
  fi
  return 0
}

# every_org_scan — step 1 of the unplaceable and unmapped branches: scan for every
# organization's non-neutral entries, shared values dropped. A hit → SEG-006 (the warn tier:
# a hit at a destination that cannot be placed follows the dial). Returns when none hits.
every_org_scan() {
  local _eo_set _eo_hit _eo_conf=""
  _eo_set="$(org_scan_set "")"
  [ -n "$_eo_set" ] || return 0
  _eo_hit="$(scan_content_for "$(set_of high "$_eo_set")")"
  if [ -n "$_eo_hit" ]; then
    _eo_conf=high
  else
    _eo_hit="$(scan_content_for "$(set_of fuzzy "$_eo_set")")"
    [ -n "$_eo_hit" ] && _eo_conf=fuzzy
  fi
  [ -n "$_eo_hit" ] || return 0
  apply_block "BLOCK-SCOPE-SEG-006" \
    "an entry tagged for another organization (${_eo_conf}) bound for a destination whose organization cannot be placed ('${DEST_ID:-<none parsed>}') — one organization's private content must not reach another's tracker. Tool: ${TOOL_NAME}." \
    "bind this tracker with organization = \"<organization id>\" in operator.toml [trackers.<id>], route the filing to the organization the entry belongs to, add a verified false-positive exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "$(evidence_of "$_eo_hit")"
}

# unplaceable_block REASON — step 2 of the unplaceable branch: SEG-007, on the dial; under
# enforce it fails closed. REASON is a class token, never an organization id.
unplaceable_block() {
  apply_block "BLOCK-SCOPE-SEG-007" \
    "the destination's organization cannot be placed while two or more organizations exist (${1}), so another organization's entries cannot be ruled out (fail-closed). Destination hint: '${DEST_ID:-<none parsed>}', tool: ${TOOL_NAME}." \
    "bind the tracker with organization = \"<organization id>\" (a chain head that resolves) in operator.toml [trackers.<id>], regenerate the protection list from your Organization records, check that every Organization record parses, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "${DEST_ID}:${TOOL_NAME}:${1}"
}

# ==========================================================================
# STEP 4 — ROUTE BY SCOPE
# ==========================================================================
if [ "$SCOPE" = "private" ]; then
  # PII is permitted on a private destination, and with one organization or none that is
  # the whole rule: exit 0, without consulting the read's status. With two or more, the
  # destination's own organization is the only one whose entries may reach it.
  org_picture "$BINDING"
  case "$ORG_STATE" in
    none) exit 0 ;;
    unplaceable)
      every_org_scan
      unplaceable_block "$ORG_REASON"
      ;;
  esac
  # Bound (D5): the cross scan, high first, then fuzzy, then the read's completeness.
  _x_set="$(org_scan_set "$ORG_HEAD")"
  _x_hit="$(scan_content_for "$(set_of high "$_x_set")")"
  if [ -n "$_x_hit" ]; then
    always_block "BLOCK-SCOPE-SEG-005" \
      "an entry tagged for another organization (high) bound for this organization's scope:private destination ('${DEST_ID}') — one organization's private content must not reach another's tracker. Tool: ${TOOL_NAME}." \
      "route the filing to the organization the entry belongs to, remove the entry, add a verified false-positive exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
      "$(evidence_of "$_x_hit")" \
      "(always-enforce; another organization's entry → this organization's destination)"
  fi
  _x_hit="$(scan_content_for "$(set_of fuzzy "$_x_set")")"
  if [ -n "$_x_hit" ]; then
    apply_block "BLOCK-SCOPE-SEG-006" \
      "an entry tagged for another organization (fuzzy) bound for this organization's scope:private destination ('${DEST_ID}') — one organization's private content must not reach another's tracker. Tool: ${TOOL_NAME}." \
      "route the filing to the organization the entry belongs to, remove the entry, add a verified false-positive exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
      "$(evidence_of "$_x_hit")"
  fi
  # CD-3 on the bound private branch: an empty or incomplete read is not a clean result, so
  # it fails closed on the dial, after the scans (AT-2).
  if [ -z "$CONTENT_STRIPPED" ] || [ -n "$NE_WHAT" ]; then
    if [ -n "$NE_WHAT" ]; then _x_what="INCOMPLETE (${NE_WHAT})"; else _x_what="EMPTY / unparseable"; fi
    apply_block "BLOCK-SCOPE-SEG-002" \
      "content extraction was ${_x_what} for a filing to a bound scope:private destination ('${DEST_ID}') while two or more organizations exist — cannot verify the content carries no other organization's entries (fail-closed). Tool: ${TOOL_NAME}." \
      "make the body readable before the call (an inline --body, a --body-file with a literal path or a variable assigned a literal earlier in the same command; a recognized content field for MCP), reinstall the hook bundle if the reader is missing, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
      "${DEST_ID}:${TOOL_NAME}:private-extraction"
  fi
  exit 0
fi

if [ -z "$SCOPE" ]; then
  # Unmapped destination.
  if trackers_configured; then
    # CD-3 (#9289): with two or more organizations, the every-organization scan runs first,
    # so an MCP comment or edit whose destination field is outside the declared trackers
    # still meets it. First exit wins: a hit reports SEG-006, not SEG-001.
    org_picture ""
    if [ "$ORG_STATE" != none ]; then
      every_org_scan
    fi
    # CD-1 — fail-closed routing default (fuzzy/destination-resolution layer,
    # mode-gated warn-first). The operator opted into segregation; an unmapped
    # filing target must not silently pass toward a public destination.
    apply_block "BLOCK-SCOPE-SEG-001" \
      "filing to an UNMAPPED tracker destination while [trackers.*] are configured (fail-closed routing default; destination scope is unknown, so public exposure cannot be ruled out). Destination hint: '${DEST_ID:-<none parsed>}', tool: ${TOOL_NAME}." \
      "declare this destination in operator.toml [trackers.<id>] with its scope, select an explicit destination, add a false-positive exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
      "${DEST_ID}:${TOOL_NAME}"
  fi
  # No trackers configured at all → back-compat single-stream; allow.
  exit 0
fi

# ==========================================================================
# STEP 5 — CONTENT SCAN (mapped scope:public destination)
# ==========================================================================

# CD-3 — fail-closed content-extraction on the mapped-public branch. UNLIKE
# block-gh-path-leak.sh (an empty body is allowed there), an empty /
# unparseable extraction here is treated as would-block(warn)/block(enforce): we
# reached a KNOWN public destination and could not verify the content is clean.
# An incomplete Bash read (NE_WHAT) is reported after the needle scan instead, with
# its own reason, so the empty half here covers a read that was complete and empty.
if [ -z "$CONTENT_STRIPPED" ] && [ -z "$NE_WHAT" ]; then
  apply_block "BLOCK-SCOPE-SEG-002" \
    "content extraction was EMPTY / unparseable for a filing to a scope:public destination ('${DEST_ID}') — cannot verify the content carries no private markers (fail-closed; the MCP surface commonly yields empty extraction). Tool: ${TOOL_NAME}." \
    "file via an extractable form (inline --body / --body-file for gh; a recognized content field for MCP), add an exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "${DEST_ID}:${TOOL_NAME}:empty-extraction"
fi

# --- Needle scan (reused substrate). Any NON-EXEMPT match → CD-2 always-block. ---
# Source the shared path-leak primitive (home-path + bare-instance leaks). Missing /
# invalid on the mapped-public branch is itself fail-closed (we are committed to
# scanning a public filing): enforce blocks, warn would-block.
_primitive_ok=0
if [ -f "$PRIMITIVE" ] && "${BASH:-/bin/bash}" -n "$PRIMITIVE" 2>/dev/null; then
  # shellcheck source=/dev/null
  . "$PRIMITIVE" 2>/dev/null || true
  command -v path_leak_scan_line >/dev/null 2>&1 && _primitive_ok=1
fi
if [ "$_primitive_ok" -ne 1 ]; then
  log_error "PRIMITIVE-MISSING-OR-INVALID: $PRIMITIVE did not provide path_leak_scan_line"
  apply_block "BLOCK-SCOPE-SEG-003" \
    "the shared path-leak primitive is unavailable, so the public-destination content scan cannot run (fail-closed). Tool: ${TOOL_NAME}." \
    "restore core/deploy/tools/path-leak-patterns.sh (or the co-deployed copy), or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "${DEST_ID}:${TOOL_NAME}:primitive-missing"
fi

# Localized needles: the whole list, every organization's entries and the neutral block.
load_needles

# Generic identity PATTERNS (patterns, not PII) — the two from git-pre-commit-pii.sh.
# home-path is covered by path_leak_scan_line (PATH_LEAK_RE_MACHINE); phone +
# personal-email are inlined here with git-pre-commit-pii.sh as the sibling home.
readonly RE_PHONE='[0-9]{3}-[0-9]{3}-[0-9]{4}'
readonly RE_PMAIL='@(gmail|ymail|yahoo|outlook|hotmail|icloud|proton(mail)?)\.com'

HIT_LINE=""
HIT_CLASS=""
while IFS= read -r line || [ -n "$line" ]; do
  [ -z "$line" ] && continue
  line_is_allowlisted "$line" && continue
  # (a) home-path / bare-instance leak (shared primitive)
  if path_leak_scan_line "$line"; then
    HIT_LINE="$line"; HIT_CLASS="operator-path"; break
  fi
  # (b) phone / personal-email (inline generic patterns)
  if "$PRINTF" '%s' "$line" | "$GREP" -qE "${RE_PHONE}|${RE_PMAIL}"; then
    HIT_LINE="$line"; HIT_CLASS="identity-contact"; break
  fi
  # (c) coworker / org / client-project localized needles (fixed-string, case-insens.)
  if line_matches_needles "$line" "$NEEDLE_CLEANED"; then
    HIT_LINE="$line"; HIT_CLASS="localized-needle"; break
  fi
done <<EOF
$CONTENT
EOF

if [ -n "$HIT_LINE" ]; then
  EVIDENCE="$("$PRINTF" '%s' "$HIT_LINE" | "$SED" 's/^[[:space:]]*//' | "$HEAD" -c 80)"
  # CD-2 — high-confidence identity/private needle → scope:public : ALWAYS block.
  always_block "BLOCK-SCOPE-SEG-004" \
    "private/PII-marked content (${HIT_CLASS}) bound for a scope:public destination ('${DEST_ID}') — public and private work must not cross-contaminate. Tool: ${TOOL_NAME}." \
    "route to a scope:private destination, remove the private marker, add a verified false-positive exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "$EVIDENCE"
fi

# CD-3, the incomplete half (#8332 DD-4, Option A; ADR-091 CD-3). No needle in the text
# the reader did see, but the read was incomplete: an operand it could not read, a failed
# canary, or an unusable reader. On a KNOWN public destination that is not a clean result,
# so it fails closed as an empty extraction does: would-block in warn, block in enforce.
# It runs after the needle scan, so a needle the reader did see is always blocked (AT-2).
if [ -n "$NE_WHAT" ]; then
  apply_block "BLOCK-SCOPE-SEG-002" \
    "content extraction was INCOMPLETE for a filing to a scope:public destination ('${DEST_ID}'): ${NE_WHAT} — cannot verify the content carries no private markers (fail-closed). Tool: ${TOOL_NAME}." \
    "make the body readable before the call (give --body-file a literal path, or a variable assigned a literal earlier in the same command; write a body file in an earlier command, not in the one that posts it), reinstall the hook bundle if the reader is missing, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "${DEST_ID}:${TOOL_NAME}:incomplete-extraction"
fi

# Needle-clean content to a public destination → allow.
exit 0
