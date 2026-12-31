#!/usr/bin/env bash
# block-scope-segregation.sh — PreToolUse hook: refuse to file PII / private-marked
# content to a scope:public work-tracker destination (#384).
# hook-owner: core/rules/bypass-mode-readiness/block-scope-segregation.md
#
# WHAT IT DOES (destination-sensitivity content gate — payload-triggered, per the
# ADR-031 precedent; NOT session-detection):
#   Fires on a call that can post text to a hosted work item, project item or release
#   (Bash: the gh forms in the table of core/standards/gh-api-convention.md § 2.2; MCP:
#   the filing write-verbs, and `save` and `transition`, whose text is optional). A call
#   shown to post no text is not a filing and leaves before any rule below
#   ({{ADR:filing-guard-posting-forms}}). For every other call the hook resolves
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
#     either scope, bound to a closed or an archived organization, two or more
#                              organizations → SEG-008 (always-block), whatever the content
#                              and before any scan of it. A reopened organization's tracker
#                              takes filings again.
#     scope:public           → CONTENT SCAN (reused PII substrate, a line at a time),
#                              then the localized entries again by the one matching rule
#                              every tracker shares. A non-exempt needle → BLOCK. A bound
#                              tracker whose organization cannot be placed, two or more
#                              organizations → SEG-007, after all of it found nothing.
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
# WHAT IT READS (#8332): on the Bash surface, the title and text the command posts,
#   through the shared reader lib/hosted-body.sh — inline titles, bodies, comments, release
#   notes and project field text, the files that hold them (quoted, variable or bare), a
#   `gh api --input` JSON payload, a here-document fed to the gh invocation, and the body of
#   a $( … ) — never the command string itself, so an operand PATH is not scanned as content.
#   The reader's closed resolution grammar is stated in its header. On a mapped scope:public
#   destination the readable text is scanned first, so a needle there is always blocked
#   (SEG-004); then an operand the reader could not read (a path built at run time, a file the
#   same command writes, an absent file, stdin it cannot see), a failed canary or an unusable
#   reader is CD-3's incomplete extraction (SEG-002). The read runs once, before routing, so
#   the private branch's organization scan reads the same text (#9289). The MCP surface reads
#   its content fields, the comment field (commentBody) included, whatever their shape. For `save`
#   and `transition` it reads every string outside a closed list of selector fields, and inside
#   a selector everything but its plain id, name or key.
#
# ORGANIZATIONS (#9289): two numbers need no resolver: the files in the operations root's
#   _config/ that are an Organization record or a damaged one, and the organizations shown, by
#   their id in the protection list's headers or in a key of a page in a record's place
#   (lib/org-scan.sh, org_survey). Then the resolver. An organization shown that it does not
#   read, or records it cannot read, is a count disagreement, a not-evaluated case (SEG-007
#   count-disagreement). A superseded organization and its successor are one. Organization ids
#   are compared, never printed: no reason, warn-log row or block-log row names one.
# ONE MATCHING RULE FOR EVERY TRACKER (#9290): an entry matches by the rule in org-scan.py's
#   header, the write guard's rule too, so a name split by spacing or by one line break is
#   found, at a private destination and at a public one. The scan core is handed the filing's
#   sources with a blank line between them, so a name is not read across a title and a body.
#   At a public destination every entry counts, whoever it is tagged for, at any number of
#   organizations. The line scan runs first and blocks on its own. When the scan core cannot
#   run, the line scan's answer stands and the missing pass is SEG-003, on the dial.
#
# NAMED LIMITS: the MCP destination and content field unions are best-effort per server. A verb
#   whose destination or body field is outside them is unplaceable or unread. A content field is
#   read whatever its shape: nested text, a list, a string or a number. A read that fails is an
#   incomplete extraction (SEG-002), never an empty one. The reader gives
#   a `gh api --input` payload as one source, its body and then its title, so a name can still
#   match from the end of that body to the start of that title, and the filing is refused.
#
# NOT REACHED: a gh form that isn't in the table of core/standards/gh-api-convention.md § 2.2;
#   a nested operand the reader cannot read (tagged nested-unread, never reported); nesting
#   deeper than 3; gh run inside a script the command runs. The path-leak guard admits the
#   same gh forms.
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
# Every gh form that can post text to a hosted work item, project item or release. The list is the
# table in core/standards/gh-api-convention.md § 2.2; both filing guards carry this same line.
readonly GH_POSTING_FORMS='gh[[:space:]]+(issue|pr)[[:space:]]+(create|new|edit|comment|close|reopen)|gh[[:space:]]+api[[:space:]]+[^|;&]*(issues|pulls)|gh[[:space:]]+project[[:space:]]+item-(create|add|edit)|gh[[:space:]]+release[[:space:]]+(create|new|edit)'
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

# The organization-scan core (#9290): lib/org-scan.sh, which reaches org-scan.py and, through
# it, the path→organization resolver (#9288), co-deployed into lib/ with its Python siblings.
# Sourced lazily: on the private and unmapped branches only when Organization records can
# exist, and on the public branch once the line scan has found nothing. It needs two more
# files beside it, named here in the deployed form because the install's library-closure check
# reads what a hook needs from such references:
#   ${HOOK_DIR}/lib/org-scan.py
#   ${HOOK_DIR}/lib/resolve-path-organization.py
readonly ORG_SCAN_LIB="${HOOK_DIR}/lib/org-scan.sh"
readonly CUT="/usr/bin/cut"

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

# evidence_digest_of EVIDENCE — what a log row records. The organization scans run in the scan
# core, which returns the digest of the line it hit and never the line; ORG_EVIDENCE_DIGEST
# holds it and is recorded as it is. Every other rule's evidence text is digested here.
ORG_EVIDENCE_DIGEST=""
evidence_digest_of() {
  if [ -n "$ORG_EVIDENCE_DIGEST" ]; then
    "$PRINTF" '%s' "$ORG_EVIDENCE_DIGEST"
  else
    digest "$1"
  fi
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
  local evidence_digest; evidence_digest="$(evidence_digest_of "$evidence")"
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
      log_warn "$rule_id" "$reason" "$(evidence_digest_of "$evidence")"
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
# Only a call that can post text to a hosted work item, project item or release is in
# scope. Everything else (reads, non-filing writes, arbitrary Bash) → allow.
COMMAND=""
FILING=0
TOOL_TEXT_OPTIONAL=0
case "$TOOL_NAME" in
  Bash)
    COMMAND="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '.tool_input.command // empty')"
    [ -z "$COMMAND" ] && exit 0
    # A command may go on over several lines. The gate reads line by line, so it is given the text
    # with its continued lines joined. The reader always gets the command as it was received.
    COMMAND_CMDPOS="$COMMAND"
    case "$COMMAND" in
      *"\\"$'\n'*)
        COMMAND_CMDPOS="$(LC_ALL=C "$AWK" '{ if (sub(/\\$/, "")) printf "%s", $0; else print }' <<< "$COMMAND" 2>/dev/null)" || COMMAND_CMDPOS=""
        if [ -z "$COMMAND_CMDPOS" ]; then COMMAND_CMDPOS="$COMMAND"; fi ;;
    esac
    # Every gh form that can post text (GH_POSTING_FORMS).
    # FED BY HERE-STRING, NEVER BY A PIPE (GHSA-xxjm-mhfm-xq5v). Piped into `grep -q`, a filing
    # command longer than the pipe's capacity (64 KiB) killed its writer with SIGPIPE,
    # `pipefail` turned that into this test's status, and the filing read as "not a filing" —
    # every rule below was skipped. An empty _gate_rc means bash could not create the temp file
    # behind the here-string: filing_gate_not_evaluated (mode-coupled). Pinned by
    # tests/ghsa-xxjm-long-input-matchers.test.sh — keep the gate line's shape in step with
    # that suite's to_old_shape.
    _gate_rc=
    { _gate_rc=0; "$GREP" -qE "$GH_POSTING_FORMS" || _gate_rc=$?; } <<< "$COMMAND_CMDPOS" || true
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
    # The second class: verbs that may post text and often post none. Their text is optional, so
    # STEP 3 reads it by its own rule and a call that holds none leaves early.
    elif "$PRINTF" '%s' "$TOOL_NAME" | "$GREP" -qE '^mcp__[^_]+__(save|transition)(_|[A-Z]|$)'; then
      FILING=1; TOOL_TEXT_OPTIONAL=1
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
# lib/hosted-body.sh (#8332), fields body,title. MCP: the content-bearing fields, or, for a verb
# whose text is optional, everything outside the selector fields. The read runs once, here, above every scope exit: the private branch scans for other organizations'
# entries at two or more organizations, so it reads the same text the public scan reads.
# An install with one organization or none takes the same exits as before; it only pays the
# read. NE_WHAT is set when the read was incomplete — an operand the reader could not read, a
# failed canary, an unusable reader, or a tool call whose arguments could not be read. NO_TEXT is
# 1 when the call was shown to post no text. Every branch reports NE_WHAT only AFTER its own
# needle scan (AT-2: the order is load-bearing, so a needle in readable text is always
# reported even when a sibling operand is unread).
CONTENT=""
NE_WHAT=""
NO_TEXT=0
HB_STATUS=not-evaluated; HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""; HB_FORMS=""; HB_NO_TEXT=0
# The text of an MCP filing. TEXTS walks a value of any shape: strings, numbers and the names of
# nested fields, at any depth. Booleans and null hold none. PICK says where to look, by verb class.
readonly MCP_TEXTS='def texts: .. | if type == "object" then keys_unsorted[] elif type == "string" then . elif type == "number" then tostring else empty end;
    def beside: if type == "array" then .[] | beside elif type == "object" then with_entries(select((.key as $k | ["id","name","key"] | index($k) | not) or (.value | type == "object" or type == "array"))) else empty end;'
if [ "$TOOL_TEXT_OPTIONAL" = 1 ]; then
  # Selectors name the item, its place or its state. Of a selector's own value only a plain id, name
  # or key is left out (BESIDE gives the rest); everything else in the payload is read.
  readonly MCP_PICK='.tool_input | if type == "object" then ( to_entries[] | if (.key as $k |
      ["cloudId","issueIdOrKey","issueKey","issueId","issue_id","id","key","projectKey","project",
       "projectId","repo","repository","owner","teamId","team_id","team","sheetId","sheet_id","boardId",
       "board_id","board","space","spaceKey","sprint","assignToBacklog","transition","transitionId",
       "transition_id","targetStatus","state","stateId","status","statusId","priority","estimate",
       "actionSource","assignee","assigneeId","assignee_id","assigneeAccountId","labels","labelIds",
       "label_ids","dueDate","due_date","duedate","cycle","cycleId","cycle_id","parent","parentId",
       "parent_id","parentKey","resolution","resolutionId","resolution_id"] | index($k))
      then (.value | beside) else .value end ) else . end'
else
  readonly MCP_PICK='.tool_input | if type == "object" then ( .title, .body, .description, .text,
      .comment, .commentBody, .summary, .name,
      ( .fields | if type == "object" then ( .summary, .description ) else . end ) ) else . end'
fi
readonly MCP_FIELDS="${MCP_TEXTS} [ ${MCP_PICK} | texts ] | map(select(. != \"\"))"
readonly MCP_COUNT="${MCP_TEXTS} if (.tool_input | type) == \"object\" then ( [ ${MCP_PICK} | texts ] | length ) else 1 end"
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
        # A call that posts no text leaves early, further down ({{ADR:filing-guard-posting-forms}}).
        # The reader vouches only for the calls it recognised. If the raw command shows more posting
        # forms than that, one of them is hidden from the reader, and the rules below decide as they
        # always did.
        if [ "${HB_NO_TEXT:-0}" -gt 0 ]; then
          _forms="$("$GREP" -oE "$GH_POSTING_FORMS" <<< "$COMMAND_CMDPOS")" || _forms=""
          _nl=$'\n'; _breaks="${_forms//[!$_nl]/}"
          case "$_forms" in
            ''|*[[:space:]]api[[:space:]]*) ;;
            *) if [ $(( ${#_breaks} + 1 )) -le "$HB_NO_TEXT" ]; then NO_TEXT=1; fi ;;
          esac
        fi
        if [ -n "$HB_UNREAD" ]; then
          _first="${HB_UNREAD%%$'\n'*}"
          _op="${_first#*$'\t'}"
          NE_WHAT="the title or body operand '${_op:0:120}' could not be read (${_first%%$'\t'*})"
        elif [ "$HB_STATUS" != "ok" ]; then
          NE_WHAT="the title or body could not be read (${HB_FORMS//$'\n'/, })"
        fi
      else
        HB_STATUS=not-evaluated; HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""
        NE_WHAT="the hosted-body reader failed its canary, so nothing it reports can be trusted"
      fi
    fi
    ;;
  mcp__*)
    # A read that fails is an incomplete extraction, never an empty one: it is reported after the
    # needle scan like an operand the reader could not read (SEG-002, mode-coupled).
    _mcp_rc=0
    CONTENT="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r "${MCP_FIELDS} | join(\"\\n\")" 2>/dev/null)" || _mcp_rc=$?
    if [ "$_mcp_rc" -ne 0 ]; then
      CONTENT=""
      log_error "INPUT-NOT-EVALUATED: the tool call's arguments could not be read (jq exit ${_mcp_rc})"
      NE_WHAT="the tool call's arguments could not be read (jq exit ${_mcp_rc})"
    elif [ "$TOOL_TEXT_OPTIONAL" = 1 ]; then
      _mcp_n="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r "$MCP_COUNT" 2>/dev/null)" || _mcp_n="unread"
      if [ "$_mcp_n" = 0 ]; then NO_TEXT=1; fi
    fi
    ;;
esac

CONTENT_STRIPPED="$("$TR" -d '[:space:]' <<< "$CONTENT" || true)"

# A call that posts no text is not a filing ({{ADR:filing-guard-posting-forms}}): no destination
# rule and no content rule applies. The reader or the payload has to show it; an empty read alone
# never does.
if [ "$NO_TEXT" = 1 ] && [ -z "$CONTENT_STRIPPED" ] && [ -z "$NE_WHAT" ]; then exit 0; fi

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
# (fixed-string, case-insensitive). SEG-004's needle clause. The line is fed by here-string, never piped into a short-circuiting grep
# (GHSA-xxjm-mhfm-xq5v). A here-string bash could not create, or a grep error, counts as a
# match: this is a fail-closed scan, so an unevaluated line is never read as clean.
line_matches_needles() {
  local _lm_rc=
  [ -n "$2" ] || return 1
  { _lm_rc=0; "$GREP" -iFqf <("$PRINTF" '%s\n' "$2") || _lm_rc=$?; } <<< "$1" || true
  [ "$_lm_rc" != 1 ]
}

# evidence_of LINE — the digest input logged for a needle hit: the line, left-trimmed, its
# first 80 characters (the scan core's rule too). Parameter expansion, not a pipe into head.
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
# THE SCAN CORE'S SCANS — the organization scans (#9289), used on the private and unmapped
# branches and to place a bound public tracker's organization, and the public branch's scan of
# the localized entries (#9290)
# ==========================================================================
# The list's grammar, the shared-value rule and the match live in the scan core (org-scan.py),
# which this guard and the write guard share. This hook asks it one question per filing and
# keeps what is its own: the rule IDs, the dial and the wording. No answer holds an
# organization id.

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

# fields_apart — set FILING_TEXT to CONTENT with a blank line after each source but the last. The
# scan core matches a name across one line break, and CONTENT holds one between two sources, so a
# title that ends in half a name and a body that starts with the other half would read as one.
# The line counts are the reader's own rows (HB_SOURCES); for MCP they are taken from the fields
# the read joined, the last one counting as the rest. Counts that do not add up to CONTENT's
# lines are not used, and the text stays joined: that reading can only match more. CONTENT is
# left as it is for the public branch's line scan, which reads one line at a time.
FILING_TEXT=""
fields_apart() {
  local _fa_rows="$HB_SOURCES" _fa_out="" _fa_rc=""
  FILING_TEXT="$CONTENT"
  case "$TOOL_NAME" in
    mcp__*)
      _fa_rows="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r "$MCP_FIELDS"' | (.[:-1][] | tostring | split("\n") | length), "-"' 2>/dev/null || true)" ;;
  esac
  case "$_fa_rows" in *$'\n'*) ;; *) return 0 ;; esac
  { _fa_rc=0; _fa_out="$(FIELD_ROWS="$_fa_rows" LC_ALL=C "$AWK" '
      BEGIN {
        n = split(ENVIRON["FIELD_ROWS"], row, "\n")
        for (i = 1; i <= n; i++) {
          sub(/^.*\t/, "", row[i])
          if (row[i] !~ /^[1-9][0-9]*$/ && !(i == n && row[i] == "-")) bad = 1
          if (i < n) { at += row[i]; cut[at] = 1 }
        }
      }
      { print }
      NR in cut { print "" }
      END { exit bad || at >= NR || (row[n] != "-" && at + row[n] != NR) }' 2>/dev/null)" || _fa_rc=$?; } <<< "$CONTENT" || true
  if [ "$_fa_rc" = 0 ]; then FILING_TEXT="$_fa_out"; fi
}

# load_org_scan — source the scan core's shell half. Fails when it is missing or does not parse.
load_org_scan() {
  if [ -f "$ORG_SCAN_LIB" ] && "${BASH:-/bin/bash}" -n "$ORG_SCAN_LIB" 2>/dev/null; then
    # shellcheck source=/dev/null
    . "$ORG_SCAN_LIB" 2>/dev/null || true
  fi
  command -v org_scan_invoke >/dev/null 2>&1
}

# public_scan — the localized entries by the matching rule every tracker shares, for a public
# destination. Sets OS_RULE to SEG-004 on a hit, with ORG_EVIDENCE_DIGEST, and to SEG-003 when
# the scan did not run, with OS_CAUSE: list-unreadable, or scan-core-unavailable. An install with
# no list has no entry to look for, so nothing is missing.
public_scan() {
  OS_RULE="-"
  if [ ! -e "$NEEDLE_FILE" ] && [ ! -L "$NEEDLE_FILE" ]; then return 0; fi
  if load_org_scan; then
    fields_apart
    if org_scan_invoke "$FILING_TEXT" public --needles="$NEEDLE_FILE" --allowlist="$ALLOWLIST"; then
      if [ "$OS_DIGEST" != "-" ]; then ORG_EVIDENCE_DIGEST="$OS_DIGEST"; fi
      return 0
    fi
  fi
  log_error "ORG-SCAN-UNAVAILABLE: lib/org-scan.sh or org-scan.py is missing or gave no answer"
  OS_RULE=SEG-003; OS_CAUSE=scan-core-unavailable
}

# org_filing_scan BINDING — ask the scan core about this filing. Sets OS_VERDICT, OS_RULE and
# OS_CAUSE, and ORG_EVIDENCE_DIGEST on a hit:
#   allow            zero or one organization, the signals agreeing (OS_REASON none), or a bound
#                    destination with no cross-organization entry (OS_REASON bound)
#   always SEG-005   a high entry of another organization, at a bound destination
#   dial   SEG-006   a fuzzy one there, or any entry at a destination that cannot be placed
#   always SEG-008   the binding's organization is closed or archived: OS_REASON closed-org, and
#                    OS_CAUSE its state. Nothing was scanned
#   dial   SEG-007   no hit, and OS_CAUSE names why the destination cannot be placed:
#                    binding-absent, binding-unresolvable, binding-neutral,
#                    resolver-unavailable, list-untagged, list-malformed or
#                    count-disagreement
# A scan core that is missing or gave no answer is resolver-unavailable: nothing could place
# the destination.
org_filing_scan() {
  local _of_ws _of_ops
  OS_VERDICT=allow; OS_RULE="-"; OS_REASON=none; OS_CAUSE="-"; ORG_EVIDENCE_DIGEST=""
  _of_ws="$(workspace_root)"
  load_needles
  if command -v pmo_operations_path_for >/dev/null 2>&1; then
    _of_ops="$(pmo_operations_path_for "$_of_ws")"
  else
    _of_ops="${_of_ws}/projects"
  fi
  # With no _config and no list that holds a block header, nothing shows an organization.
  [ -e "${_of_ops}/_config" ] || [ -L "${_of_ops}/_config" ] ||
    { [ -f "$NEEDLE_FILE" ] && "$GREP" -q '^# protection:' "$NEEDLE_FILE" 2>/dev/null; } || return 0
  if load_org_scan; then
    org_survey "$_of_ops" "$NEEDLE_FILE"
    if [ "$OS_COUNT" = 0 ] && [ "$OS_NAMED" -lt 2 ]; then OS_VERDICT=allow; OS_RULE="-"; OS_REASON=none; OS_CAUSE="-"; return 0; fi
    fields_apart
    if org_scan_invoke "$FILING_TEXT" filing --root "$_of_ops" --workspace-root "$_of_ws" \
         --needles="$NEEDLE_FILE" --allowlist="$ALLOWLIST" --candidates "$OS_COUNT" --binding="$1"; then
      if [ "$OS_DIGEST" != "-" ]; then ORG_EVIDENCE_DIGEST="$OS_DIGEST"; fi
      return 0
    fi
  fi
  log_error "ORG-SCAN-UNAVAILABLE: lib/org-scan.sh or org-scan.py is missing or gave no answer"
  OS_VERDICT=dial; OS_RULE=SEG-007; OS_REASON=unplaceable; OS_CAUSE=resolver-unavailable
}

# unplaceable_hit CONF — step 1 of the unplaceable and unmapped branches: the scan for every
# organization's non-neutral entries, shared values dropped, found one → SEG-006 (the warn
# tier: a hit at a destination that cannot be placed follows the dial).
unplaceable_hit() {
  apply_block "BLOCK-SCOPE-SEG-006" \
    "an entry tagged for another organization (${1}) bound for a destination whose organization cannot be placed ('${DEST_ID:-<none parsed>}') — one organization's private content must not reach another's tracker. Tool: ${TOOL_NAME}." \
    "bind this tracker with organization = \"<organization id>\" in operator.toml [trackers.<id>], route the filing to the organization the entry belongs to, add a verified false-positive exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional"
}

# unplaceable_block REASON — step 2 of the unplaceable branch: SEG-007, on the dial; under
# enforce it fails closed. REASON is a class token, never an organization id. When the number of
# organizations is in doubt, the first step is the record that is missing: a list regenerated
# without it no longer shows that organization. What is left open depends on the scope: at a private
# destination whose entries may reach it, at a public one, where none may, the organization's state.
unplaceable_block() {
  local open="another organization's entries cannot be ruled out"
  if [ "$SCOPE" != private ]; then open="nothing shows whether this tracker's organization is closed or archived"; fi
  local what="the destination's organization cannot be placed while two or more organizations exist (${1})"
  local remedy="bind the tracker with organization = \"<organization id>\" (a chain head that resolves) in operator.toml [trackers.<id>], regenerate the protection list from your Organization records, check that every Organization record parses"
  if [ "$1" = count-disagreement ]; then
    what="the Organization records show fewer organizations than the protection list or an owner key does (${1})"
    remedy="first restore or repair the record of the organization that is missing, or correct an owner key that names none (python3 core/deploy/tools/resolve-run-organization.py --root <projects folder> names a damaged record). Only when that organization is really gone, regenerate the protection list"
  fi
  apply_block "BLOCK-SCOPE-SEG-007" \
    "${what}, so ${open} (fail-closed). Destination hint: '${DEST_ID:-<none parsed>}', tool: ${TOOL_NAME}." \
    "${remedy}, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "${DEST_ID}:${TOOL_NAME}:${1}"
}

# inactive_org_block — SEG-008, when org_filing_scan answered it; returns otherwise. Always on: no
# content and no allowlist entry makes a closed organization's tracker the right destination. The
# reason names the state and never the organization.
inactive_org_block() {
  [ "$OS_RULE" = SEG-008 ] || return 0
  always_block "BLOCK-SCOPE-SEG-008" \
    "the organization this tracker is bound to is ${OS_CAUSE} ('${DEST_ID}') — with two or more organizations, the tracker of a closed or an archived organization takes no filing. Tool: ${TOOL_NAME}." \
    "file to a tracker of an active organization, or have the operator reopen the organization (a closed one can be reopened, an archived one cannot; docs/organizations.md), or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "" \
    "(always-enforce; filing → closed or archived organization's tracker)"
}

# What SEG-002 says to do about an empty read, in the same words at either destination: how to post a
# text that can be read, and how to write a call that posts none.
readonly SEG2_HOW="post the text so that it can be read: in gh as an inline --body, as --comment on a close, --notes on a release or --text on a project field, or as a --body-file with a literal path or a variable assigned a literal earlier in the same command; for MCP, as a string in the call's text field. For a call that posts no text, write its words as they are, put a variable that is a flag's value in double quotes, start the command with gh, and name no other posting command in it, not even in a comment"

# ==========================================================================
# STEP 4 — ROUTE BY SCOPE
# ==========================================================================
if [ "$SCOPE" = "private" ]; then
  # PII is permitted on a private destination, and with one organization or none that is
  # the whole rule: exit 0, without consulting the read's status. With two or more, the
  # destination's own organization is the only one whose entries may reach it.
  org_filing_scan "$BINDING"
  if [ "$OS_REASON" = none ]; then exit 0; fi
  inactive_org_block
  # Bound (D5): the cross scan, high first, then fuzzy, then the read's completeness.
  if [ "$OS_RULE" = SEG-005 ]; then
    always_block "BLOCK-SCOPE-SEG-005" \
      "an entry tagged for another organization (high) bound for this organization's scope:private destination ('${DEST_ID}') — one organization's private content must not reach another's tracker. Tool: ${TOOL_NAME}." \
      "route the filing to the organization the entry belongs to, remove the entry, add a verified false-positive exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
      "" \
      "(always-enforce; another organization's entry → this organization's destination)"
  fi
  if [ "$OS_REASON" = unplaceable ]; then
    [ "$OS_RULE" = SEG-006 ] && unplaceable_hit "$OS_CAUSE"
    unplaceable_block "$OS_CAUSE"
  fi
  if [ "$OS_RULE" = SEG-006 ]; then
    apply_block "BLOCK-SCOPE-SEG-006" \
      "an entry tagged for another organization (fuzzy) bound for this organization's scope:private destination ('${DEST_ID}') — one organization's private content must not reach another's tracker. Tool: ${TOOL_NAME}." \
      "route the filing to the organization the entry belongs to, remove the entry, add a verified false-positive exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional"
  fi
  # CD-3 on the bound private branch: an empty or incomplete read is not a clean result, so
  # it fails closed on the dial, after the scans (AT-2).
  if [ -z "$CONTENT_STRIPPED" ] || [ -n "$NE_WHAT" ]; then
    if [ -n "$NE_WHAT" ]; then _x_what="INCOMPLETE (${NE_WHAT})"; else _x_what="EMPTY / unparseable"; fi
    apply_block "BLOCK-SCOPE-SEG-002" \
      "content extraction was ${_x_what} for a filing to a bound scope:private destination ('${DEST_ID}') while two or more organizations exist — cannot verify the content carries no other organization's entries (fail-closed). Tool: ${TOOL_NAME}." \
      "${SEG2_HOW}. Or reinstall the hook bundle if the reader is missing, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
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
    org_filing_scan ""
    if [ "$OS_RULE" = SEG-006 ]; then unplaceable_hit "$OS_CAUSE"; fi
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

# A public tracker may be bound to an organization too, and its state decides first. When the
# organization cannot be placed its state is unknown, so the cause is kept here and SEG-007
# answers at the end of STEP 5. It has to wait: under warn a rule on the dial ends the hook, and
# an entry in the text must still be blocked. STEP 5 finds every entry this scan can (SEG-006
# included), whoever it is tagged for.
# Two causes are not kept. list-*: the organization was placed and is active, and only the list's
# tags are at fault, which decide nothing at a public destination. resolver-unavailable beside one
# record and no second organization shown: that is one organization, whose state refuses nothing.
# The scan's answer is then cleared, so STEP 5 starts from its own.
PUBLIC_UNPLACED=""
if [ -n "$BINDING" ]; then
  org_filing_scan "$BINDING"
  inactive_org_block
  if [ "$OS_RULE" = SEG-007 ]; then
    case "${OS_CAUSE}:${OS_COUNT:-unknown}:${OS_NAMED:-0}" in
      list-*|resolver-unavailable:1:[01]) ;;
      *) PUBLIC_UNPLACED="$OS_CAUSE" ;;
    esac
  fi
  OS_VERDICT=allow; OS_RULE="-"; OS_REASON=none; OS_CAUSE="-"; ORG_EVIDENCE_DIGEST=""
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
    "${SEG2_HOW}. Or add an exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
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
  if "$GREP" -qE -- "${RE_PHONE}|${RE_PMAIL}" <<< "$line"; then
    HIT_LINE="$line"; HIT_CLASS="identity-contact"; break
  fi
  # (c) coworker / org / client-project localized needles (fixed-string, case-insens.)
  if line_matches_needles "$line" "$NEEDLE_CLEANED"; then
    HIT_LINE="$line"; HIT_CLASS="localized-needle"; break
  fi
done <<EOF
$CONTENT
EOF

# The localized entries again, by the matching rule every tracker shares. It adds hits and takes
# none away: the line scan above has already found nothing.
if [ -z "$HIT_LINE" ]; then
  public_scan
  if [ "$OS_RULE" = SEG-004 ]; then HIT_CLASS="localized-needle"; fi
fi

if [ -n "$HIT_CLASS" ]; then
  EVIDENCE="$(evidence_of "$HIT_LINE")"
  # CD-2 — high-confidence identity/private needle → scope:public : ALWAYS block.
  always_block "BLOCK-SCOPE-SEG-004" \
    "private/PII-marked content (${HIT_CLASS}) bound for a scope:public destination ('${DEST_ID}') — public and private work must not cross-contaminate. Tool: ${TOOL_NAME}." \
    "route to a scope:private destination, remove the private marker, add a verified false-positive exemption to .claude/scope-segregation-allowlist.txt, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "$EVIDENCE"
fi

# The localized entries were not all checked by the full matching rule: the protection list is
# there and cannot be used, or the scan core gave no answer and the line scan alone read it. On a
# public destination that is a missing primitive like the one above: the same rule, on the dial.
if [ "$OS_RULE" = SEG-003 ]; then
  case "$OS_CAUSE" in
    list-*)
      NS_WHAT="the protection list is there and cannot be read as text (${OS_CAUSE}), so the localized entries in it were not checked (fail-closed)"
      NS_DO="make the list a UTF-8 text file that this account can read, or regenerate it from your Organization records" ;;
    *)
      NS_WHAT="the organization-scan core is unavailable (${OS_CAUSE}), so the localized entries were checked one line at a time and not by the full matching rule (fail-closed)"
      NS_DO="re-run docs/scripts/setup-workspace.sh to restore lib/org-scan.sh and lib/org-scan.py" ;;
  esac
  apply_block "BLOCK-SCOPE-SEG-003" "${NS_WHAT}. Tool: ${TOOL_NAME}." \
    "${NS_DO}, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "${DEST_ID}:${TOOL_NAME}:${OS_CAUSE}"
fi

# CD-3, the incomplete half (#8332 DD-4, Option A; ADR-091 CD-3). No needle in the text
# the reader did see, but the read was incomplete: an operand it could not read, a failed
# canary, or an unusable reader. On a KNOWN public destination that is not a clean result,
# so it fails closed as an empty extraction does: would-block in warn, block in enforce.
# It runs after the needle scan, so a needle the reader did see is always blocked (AT-2).
if [ -n "$NE_WHAT" ]; then
  apply_block "BLOCK-SCOPE-SEG-002" \
    "content extraction was INCOMPLETE for a filing to a scope:public destination ('${DEST_ID}'): ${NE_WHAT} — cannot verify the content carries no private markers (fail-closed). Tool: ${TOOL_NAME}." \
    "make the body readable before the call (give --body-file a literal path, or a variable assigned a literal earlier in the same command; write a body file in an earlier command, not in the one that posts it; for MCP, send the text as a string in the call's text field), reinstall the hook bundle if the reader is missing, or set CLAUDE_HOOK_BYPASS=1 if intentional" \
    "${DEST_ID}:${TOOL_NAME}:incomplete-extraction"
fi

# The content is clean and was read in full, and the organization this tracker is bound to could
# not be placed: SEG-007 with the cause kept before STEP 5, on the dial, as on the private branch.
if [ -n "$PUBLIC_UNPLACED" ]; then unplaceable_block "$PUBLIC_UNPLACED"; fi

# Needle-clean content to a public destination → allow.
exit 0
