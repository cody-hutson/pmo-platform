#!/bin/bash
# block-gh-path-leak.sh — PreToolUse hook: catch operator-local path leaks in the
# text a gh command posts, before it reaches a PUBLIC repo (#1137).
# hook-owner: core/rules/git-workflow.md
#
# Extends the path-portability guard (#529) to the gh-issue-ops surface. The #529
# deploy-check covers tracked FILES; this hook covers the OTHER public surface —
# titles, bodies and comments authored via `gh`. Composed with #529's file-gate and
# the self-containment convention (core/rules/git-workflow.md § Draft / scratch).
#
# Consumes the SHARED primitive core/deploy/tools/path-leak-patterns.sh
# (PATH_LEAK_RE_* + path_leak_scan_line) — patterns + exempt predicate are shared;
# the gh-text corpus + the extraction below are this hook's per-surface job.
#
# WHAT IT READS (#8332): the text the command posts, in every gh form of the table in
# core/standards/gh-api-convention.md § 2.2, through the shared reader lib/hosted-body.sh —
# inline titles and bodies, comments, release notes and project field text, the files that hold
# them (quoted, variable or bare), a `gh api --input` JSON payload, a here-document fed to the gh
# invocation, and the body of a $( … ) — never the command string itself, so an operand PATH is
# not scanned as title or body text. The reader's closed resolution grammar is in its header.
# An operand it cannot read (a path built at run time, a file the same command writes, an
# absent file, stdin it cannot see) is NOT a clean result: it gets the mode-coupled
# INPUT-NOT-EVALUATED verdict (ADR-078 D2), with a notice saying how to make it readable.
#
# TWO CLASSES, ONE RULE ID. The text is scanned for an operator-local path (the shared
# primitive) and for a reference to the operator's local auto-memory store (the shape
# declared once in lib/memory-ref-patterns.sh, also read by the PR-time gate). Both
# report BLOCK-GH-PATH-001; each warn-log and block-log row carries `class` (path or
# memory), `shape` (one fixed word for the kind of path, `-` for a memory reference), `place`
# and a one-way digest of the first 80 characters, never the text; each notice of a match names
# the place and its own class's escape. A match doesn't hide an operand that could not be read: a
# second notice names its field and the reason and does not quote it, because the text that matched
# can stand in it. When nothing matched, the one notice quotes the operand as it was written.
#
# NOT REACHED: a gh form that isn't in the table of core/standards/gh-api-convention.md
# § 2.2; a nested operand the reader cannot read (tagged nested-unread, never reported);
# nesting deeper than 3; gh run inside a script the command runs. The scope-segregation
# guard admits the same gh forms.
#
# HONEST coverage limit: a PreToolUse hook fires only on Claude's OWN gh tool calls.
# It does NOT cover operator-typed gh in a separate shell or GitHub web-UI edits —
# that out-of-band residual is accepted (covered by the convention + #529's file-gate
# for anything that also lands in a tracked file).
#
# Matcher scope: Bash. Rule ID: BLOCK-GH-PATH-001.
#
# MODE SURFACE: own mode file `.gh-path-leak-mode` (NOT the shared `.mode`), read
# EXCLUSIVELY with no fallback. A fallback would re-couple this rule to a cohort dial
# in both directions — a later cohort flip would re-flip this rule, and a shared file
# set to `off` would resolve a public-surface security guard to `off`. Promoting this
# rule via the shared file would instead have silently promoted seven unrelated hooks.
#
# SHIPPED POSTURE: `warn`, carried in this script's default-when-absent, which IS the
# operative posture — a `.template` is not reliably installed, so a design that puts the
# posture only in a template is a design whose posture may never land. The template
# matches this default as a convenience, not as the source of truth.
#
# WHY warn AND NOT enforce: the warn window produced zero deployed warn-log lines, and
# that is no evidence either way, because the wiring that loads this hook is absent in
# the sessions that produced the leaks. A zero whose instrument was never connected
# measures the wiring, not the behavior. The flip waits for real log data.
#
# WHAT THE MODE DOES NOT FIX. Mode is condition 4 of the four-condition coverage
# boundary in core/rules/bypass-mode-readiness.md. Condition 1 — loading — is delivered
# by an operator-run `docs/scripts/setup-workspace.sh --rehome-hook-wiring`, and until it
# runs on an instance this hook is not active there at any mode. No mode setting is a
# substitute for it, and a flip is never the remedy for it.

set -euo pipefail
export PATH="/usr/bin:/bin"

readonly GREP="/usr/bin/grep"
readonly AWK="/usr/bin/awk"
readonly PRINTF="/usr/bin/printf"
readonly CAT="/bin/cat"
readonly TR="/usr/bin/tr"
readonly DATE="/bin/date"
readonly SHASUM="/usr/bin/shasum"
# Every gh form that can post text to a hosted work item, project item or release. The list is the
# table in core/standards/gh-api-convention.md § 2.2; both filing guards carry this same line.
readonly GH_POSTING_FORMS='gh[[:space:]]+(issue|pr)[[:space:]]+(create|new|edit|comment|close|reopen)|gh[[:space:]]+api[[:space:]]+[^|;&]*(issues|pulls)|gh[[:space:]]+project[[:space:]]+item-(create|add|edit)|gh[[:space:]]+release[[:space:]]+(create|new|edit)'
# jq is resolved below via lib/dep-resolve.sh (once HOOK_DIR is known), from a fixed
# absolute-path allowlist — never $PATH — so the anti-hijack PATH pin still holds
# (GHSA-9cjm-v22x-4x33).

readonly HOOK_NAME="block-gh-path-leak"
readonly HOOK_DIR="$(cd "$(dirname "$0")" && pwd -P)"
readonly ERROR_LOG="${HOOK_DIR}/hook-errors.log"
readonly BLOCK_LOG="${HOOK_DIR}/block-log.jsonl"
readonly BYPASS_LOG="${HOOK_DIR}/bypass-log.jsonl"
readonly WARN_LOG="${HOOK_DIR}/gh-path-leak-warn-log.jsonl"
readonly MODE_FILE="${HOOK_DIR}/.gh-path-leak-mode"

# --- MODE DETECTION (own .gh-path-leak-mode, NOT the shared .mode) — defined BEFORE the
# dependency gate so the gate's severity is mode-coupled and the value is resolvable
# without the helper. EXCLUSIVE read: the shared .mode is never consulted, at any point,
# in either direction. The default below is the SHIPPED posture (see the header). ---
get_mode() {
  local mode="warn"
  [ -f "$MODE_FILE" ] && mode="$("$CAT" "$MODE_FILE" 2>/dev/null | "$TR" -d '[:space:]' || echo warn)"
  case "$mode" in warn|enforce|off) "$PRINTF" '%s' "$mode" ;; *) "$PRINTF" 'warn' ;; esac
}

# --- LIB-GUARD MODE SNAPSHOT (resolved BEFORE the dependency guard, frozen readonly) ---
# The guard below sources $DEP_LIB inside its own condition, so by the time the guard's
# failure branch runs, everything that file defines is already in THIS shell — including
# a get_mode of its own. Resolving the mode inside the branch would let the artifact
# under adjudication choose its own verdict. Resolve it here and freeze it: a sourced
# file cannot overwrite a readonly. Routed through get_mode()/$MODE_FILE (never a
# literal mode path), so a hook that later moves to its own mode file follows for free.
LIB_GUARD_MODE="$(get_mode)"; readonly LIB_GUARD_MODE

# --- SHARED DEPENDENCY RESOLVER (mode-coupled: fail CLOSED in enforce, degrade in warn/off) ---
# Test readability BEFORE sourcing: bash 3.2 (macOS system bash) exits 1 on a failed
# `.` of a missing file even inside an `if !` condition, and exit 1 (unlike exit 2) is
# NON-blocking in the PreToolUse contract — i.e. a missing helper would fail OPEN.
readonly DEP_LIB="${HOOK_DIR}/lib/dep-resolve.sh"
# Precheck syntax with `bash -n` BEFORE sourcing: a truncated/corrupt lib (interrupted
# cp, disk-full) is a parse error, and sourcing a parse-error file is FATAL to this
# parent — with partial top-level execution the process can exit 1 (NON-blocking =
# fail-OPEN) instead of blocking. `bash -n` detects that non-fatally so we fail CLOSED
# (GHSA-g9g6-28c9-vrx5). Also require deny_missing_primitive so a valid-but-stale lib
# (pre-fix, no helper) fails closed here rather than fail-open at a later ERR trap.
# Severity is mode-coupled: a rule match in warn/off would not block, so an unusable
# helper must not block harder than a match would.
if [ ! -r "$DEP_LIB" ] || ! "${BASH:-/bin/bash}" -n "$DEP_LIB" 2>/dev/null || ! . "$DEP_LIB" 2>/dev/null || ! command -v resolve_jq >/dev/null 2>&1 || ! command -v deny_missing_primitive >/dev/null 2>&1; then
  if [ "$LIB_GUARD_MODE" = "enforce" ]; then
    "$PRINTF" '[CLAUDE-HOOK:%s:LIB-MISSING] BLOCKED (fail-closed): dependency helper lib/dep-resolve.sh unavailable or invalid.\n' "$HOOK_NAME" >&2
    exit 2
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:LIB-MISSING] WARN (degraded, %s=%s): dependency helper lib/dep-resolve.sh unavailable or invalid; ALL rules for this hook are skipped this run. Reinstall the hook bundle (re-run docs/scripts/setup-workspace.sh) to restore enforcement.\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$LIB_GUARD_MODE" >&2
  exit 0
fi
JQ="$(resolve_jq)"; readonly JQ

# Shared primitive resolves co-located FIRST (deployed layout: .claude/hooks/, where
# setup-workspace.sh co-deploys it next to the hooks), then the repo/source layout
# (core/hooks/../deploy/tools/, the DevTest + CI-check path). Both yield the same
# path_leak_* API. Without the co-located copy a DEPLOYED hook fail-opens, since
# .claude/hooks/../deploy/tools/ does not exist post-install. (#1850)
PRIMITIVE="${HOOK_DIR}/path-leak-patterns.sh"
[ -f "$PRIMITIVE" ] || PRIMITIVE="${HOOK_DIR}/../deploy/tools/path-leak-patterns.sh"
readonly PRIMITIVE

log_error() {
  local ts; ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
  "$PRINTF" '%s [%s] %s\n' "$ts" "$HOOK_NAME" "$1" >> "$ERROR_LOG" 2>/dev/null || true
}
trap 'rc=$?; log_error "RULE-EVAL-ERROR at line $LINENO (exit $rc)"; "$PRINTF" "[CLAUDE-HOOK:%s:HOOK-ERROR] rule-eval error at line %s (exit %s).\n" "$HOOK_NAME" "$LINENO" "$rc" >&2; exit 0' ERR

# --- READ INPUT (jq-free; stdin is consumed exactly once) ---
INPUT="$(cat)"

# --- CLAUDE_HOOK_BYPASS escape hatch — evaluated BEFORE the jq gate so it works even
# when jq is unresolvable (GHSA-9cjm-v22x-4x33). ---
if [ "${CLAUDE_HOOK_BYPASS:-}" = "1" ]; then
  ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
  if [ -n "$JQ" ]; then
    "$JQ" -n --arg ts "$ts" --arg hook "$HOOK_NAME" '{ts:$ts,hook:$hook,action:"bypass"}' >> "$BYPASS_LOG" 2>/dev/null || true
  else
    "$PRINTF" '{"ts":"%s","hook":"%s","action":"bypass","note":"jq-unresolved"}\n' "$ts" "$HOOK_NAME" >> "$BYPASS_LOG" 2>/dev/null || true
  fi
  exit 0
fi

# --- Master-activation gate (#310) — layer 2, AFTER CLAUDE_HOOK_BYPASS and BEFORE the
# mode read (this hook's own `.gh-path-leak-mode`, never the shared `.mode`). CLASS=security (D-R9): master-OFF NEVER makes this hook inert — the
# security/floor class always enforces (public-surface security is paramount; a silently
# disabled guard -> an IRREVERSIBLE leaked commit/PR). It goes inert ONLY on the operator's
# explicit, logged security_class_master_optout=true. Fail-toward-current-behavior: a
# missing lib does NOT gate. Read jq-free from the durable XDG platform-config.toml. ---
readonly MASTER_ENABLE_CLASS="security"
readonly MASTER_LIB="${HOOK_DIR}/lib/master-enable.sh"
if [ -r "$MASTER_LIB" ]; then . "$MASTER_LIB" 2>/dev/null || true; fi
if command -v master_enable_gate >/dev/null 2>&1; then master_enable_gate "$MASTER_ENABLE_CLASS"; fi

# --- DEPENDENCY GATE (mode-gated posture — GHSA-9cjm-v22x-4x33). This hook ships
# warn, so a missing jq must not block harder than a rule match would: only a
# resolved mode of `enforce` fails CLOSED (exit 2); warn/off degrade to a stderr
# note + exit 0. Runs AFTER the bypass short-circuit.
#
# The mode read here is the EXCLUSIVE one defined above — this hook's own
# `.gh-path-leak-mode`, never the shared `.mode`. This comment previously wrote
# the resolved value as `.mode=enforce`, which named the shared file the hook
# deliberately does not consult; a maintainer reading only this block could have
# reintroduced the shared-file fallback the exclusive read exists to remove. ---
if [ -z "$JQ" ]; then
  log_error "DEPENDENCY-MISSING: jq not found on the pinned tool path"
  _mode="$(get_mode)"
  if [ "$_mode" = "enforce" ]; then
    deny_missing_dep jq "$HOOK_NAME" "$PRINTF"
    exit 2   # caller owns the fail-closed exit — never trust the callee to terminate (GHSA-g9g6)
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:DEPENDENCY-MISSING] WARN (degraded, %s=%s): jq not found on the pinned tool path; gh path-leak scan skipped.\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$_mode" >&2
  exit 0
fi

if ! "$PRINTF" '%s' "$INPUT" | "$JQ" -e . >/dev/null 2>&1; then
  log_error "INVALID-INPUT"; exit 0   # fail-open on malformed input (warn-posture)
fi
TOOL_NAME="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '.tool_name // empty')"
[ "$TOOL_NAME" = "Bash" ] || exit 0

# --- Workspace-scope gate (#4436) — layer 3, AFTER the master-activation gate and
# BEFORE the mode / rule path. Precedence: bypass -> master -> SCOPE ->
# `.gh-path-leak-mode` -> rule. Named explicitly: the shared `.mode` is not in this
# hook's precedence chain at any position.
# CWD is extracted here (this hook did not previously need it) purely to feed the guard.
# Inverted fail direction on the cwd axis, NOT on the lib axis. See lib/scope-guard.sh. ---
CWD="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '.cwd // empty')"
readonly SCOPE_GUARD_LIB="${HOOK_DIR}/lib/scope-guard.sh"
if [ -r "$SCOPE_GUARD_LIB" ]; then . "$SCOPE_GUARD_LIB" 2>/dev/null || true; fi
if command -v scope_guard_gate >/dev/null 2>&1; then scope_guard_gate "$CWD"; fi

COMMAND="$("$PRINTF" '%s' "$INPUT" | "$JQ" -r '.tool_input.command // empty')"
[ -z "$COMMAND" ] && exit 0

# A command may go on over several lines. The gate reads line by line, so it is given the text with
# its continued lines joined. The reader always gets the command as it was received.
COMMAND_CMDPOS="$COMMAND"
case "$COMMAND" in
  *"\\"$'\n'*)
    COMMAND_CMDPOS="$(LC_ALL=C "$AWK" '{ if (sub(/\\$/, "")) printf "%s", $0; else print }' <<< "$COMMAND" 2>/dev/null)" || COMMAND_CMDPOS=""
    if [ -z "$COMMAND_CMDPOS" ]; then COMMAND_CMDPOS="$COMMAND"; fi ;;
esac

# Only act on a gh form that can post text (GH_POSTING_FORMS). Reads (view/list) carry no
# authored text → skip.
#
# FED BY HERE-STRING, NEVER BY A PIPE (GHSA-xxjm-mhfm-xq5v). Piped into `grep -q`, a write
# command longer than the pipe's capacity (64 KiB) killed its writer with SIGPIPE, `pipefail`
# turned that into the gate's status, and the write read as "not a gh write" — the scan was
# skipped. An empty _gate_rc means bash could not create the temp file behind the here-string,
# so nothing read the command: mode-coupled (ADR-078 D2), like the primitive gate below.
# Pinned by tests/ghsa-xxjm-long-input-matchers.test.sh — keep the gate line's shape in step
# with that suite's to_old_shape.
_gate_rc=
{ _gate_rc=0; "$GREP" -qE "$GH_POSTING_FORMS" || _gate_rc=$?; } <<< "$COMMAND_CMDPOS" || true
if [ -z "$_gate_rc" ]; then
  log_error "INPUT-NOT-EVALUATED: the gh-write gate's here-string could not be created (temp file)"
  _pmode="$(get_mode)"
  if [ "$_pmode" = "enforce" ]; then
    "$PRINTF" '[CLAUDE-HOOK:%s:INPUT-NOT-EVALUATED] BLOCKED (fail-closed): the command could not be handed to the gh-write gate (bash could not create the temp file behind its here-string); this is not a clean result: the hook could not evaluate its input. See %s.\n' "$HOOK_NAME" "$ERROR_LOG" >&2
    exit 2
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:INPUT-NOT-EVALUATED] WARN (degraded, %s=%s): the command could not be handed to the gh-write gate (bash could not create the temp file behind its here-string); this is not a clean result: gh path-leak scan skipped.\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$_pmode" >&2
  exit 0
fi
[ "$_gate_rc" = 0 ] || exit 0

# --- SHARED PRIMITIVE gate (mode-gated posture — GHSA-g9g6-28c9-vrx5). We are now
# committed to scanning the text a gh command posts, which REQUIRES the co-shipped primitive's API
# (path_leak_scan_line). Missing, syntactically broken (bash -n), OR present-but-empty/
# truncated (sources cleanly yet defines nothing) all mean the scan cannot run — treat
# exactly like a missing jq (GHSA-9cjm posture): enforce fails CLOSED (deny the gh write),
# warn/off degrade to a note + exit 0. Verifying the API (command -v), not mere file
# existence, closes the partial-install fail-open where an empty primitive let the
# `if path_leak_scan_line` condition swallow a 127 "command not found" as a no-match.
# Placed AFTER the non-gh short-circuits so an absent primitive never blocks unrelated Bash. ---
_primitive_ok=0
if [ -f "$PRIMITIVE" ] && "${BASH:-/bin/bash}" -n "$PRIMITIVE" 2>/dev/null; then
  # shellcheck source=/dev/null
  . "$PRIMITIVE" 2>/dev/null || true
  command -v path_leak_scan_line >/dev/null 2>&1 && _primitive_ok=1
fi
if [ "$_primitive_ok" -ne 1 ]; then
  log_error "PRIMITIVE-MISSING-OR-INVALID: $PRIMITIVE did not provide path_leak_scan_line"
  _pmode="$(get_mode)"
  if [ "$_pmode" = "enforce" ]; then
    deny_missing_primitive "path-leak-patterns.sh" "$HOOK_NAME" "$PRINTF"
    exit 2   # caller owns the fail-closed exit — never trust the callee to terminate (GHSA-g9g6)
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:PRIMITIVE-MISSING] WARN (degraded, %s=%s): co-shipped primitive path-leak-patterns.sh absent or invalid; gh path-leak scan skipped.\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$_pmode" >&2
  exit 0
fi

# --- READER + MEMORY-SHAPE gate (DD-5; ADR-078 D6/D7, same posture as the primitive gate
# above). The text is read through lib/hosted-body.sh and the memory class needs
# lib/memory-ref-patterns.sh. Either one missing, syntactically broken (bash -n), or
# sourcing cleanly yet defining nothing means the scan cannot run: enforce fails CLOSED,
# warn/off degrade to a note + exit 0. The API is verified (command -v, and the three
# constants non-empty — an empty ERE matches every line), never mere file existence. The
# reader is checked through its canary entry point, so this source names the extractor
# only at its one call below. Placed after the gh-write gate and the primitive gate, so a
# missing lib never blocks an unrelated Bash command. ---
readonly HOSTED_BODY_LIB="${HOOK_DIR}/lib/hosted-body.sh"
readonly MEMORY_REF_LIB="${HOOK_DIR}/lib/memory-ref-patterns.sh"
_libs_ok=0
if [ -f "$HOSTED_BODY_LIB" ] && "${BASH:-/bin/bash}" -n "$HOSTED_BODY_LIB" 2>/dev/null \
   && [ -f "$MEMORY_REF_LIB" ] && "${BASH:-/bin/bash}" -n "$MEMORY_REF_LIB" 2>/dev/null; then
  # shellcheck source=/dev/null
  . "$HOSTED_BODY_LIB" 2>/dev/null || true
  # shellcheck source=/dev/null
  . "$MEMORY_REF_LIB" 2>/dev/null || true
  if command -v hosted_body_canary >/dev/null 2>&1 && command -v memory_ref_scan_line >/dev/null 2>&1 \
     && [ -n "${MEMORY_REF_RE:-}" ] && [ -n "${MEMORY_REF_EXCLUDE_RE:-}" ] && [ -n "${MEMORY_REF_OVERRIDE_RE:-}" ]; then
    _libs_ok=1
  fi
fi
if [ "$_libs_ok" -ne 1 ]; then
  log_error "PRIMITIVE-MISSING-OR-INVALID: lib/hosted-body.sh or lib/memory-ref-patterns.sh absent, unparseable or empty"
  _pmode="$(get_mode)"
  if [ "$_pmode" = "enforce" ]; then
    deny_missing_primitive "lib/hosted-body.sh or lib/memory-ref-patterns.sh" "$HOOK_NAME" "$PRINTF"
    exit 2   # caller owns the fail-closed exit — never trust the callee to terminate (GHSA-g9g6)
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:PRIMITIVE-MISSING] WARN (degraded, %s=%s): co-shipped lib/hosted-body.sh or lib/memory-ref-patterns.sh absent or invalid; gh path-leak scan skipped.\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$_pmode" >&2
  exit 0
fi

# --- Extraction through the shared reader (#8332), titles and bodies in one call. The canary
# runs first: a reader that parses and sources yet reads nothing (a broken awk, a stale or
# tampered lib) must fail closed rather than report empty text. The extractor is then called
# once, as a plain statement — never a condition, never with `|| …`, never in a command
# substitution — so a fault inside it can only surface through HB_STATUS. ---
HB_STATUS=not-evaluated; HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""; HB_FORMS=""
_canary_ok=0
hosted_body_canary "$JQ"
if [ "$HB_STATUS" = "ok" ] && [ "$HB_TEXT" = "hb-canary-7f3a" ]; then
  _canary_ok=1
  hosted_body_extract "$COMMAND" "$CWD" "$JQ" body,title
else
  HB_STATUS=not-evaluated; HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""
fi

# --- Scan, source by source. HB_SOURCES gives each source's kind and line count in HB_TEXT
# order, so the allow-memory-ref override applies to the source that carries it (the PR-time
# gate's per-file semantics) and a marker in one here-document cannot excuse a line in a
# different operand, nor a marker in a body its title. 'path-leak: allow' stays per line,
# inside the primitive. Pass 1 marks the overridden sources; pass 2 checks the path class,
# then the memory class. A loop whose here-string could not be created never ran, so it
# records not-evaluated. ---
SRC_KIND=(); SRC_LINES=(); SRC_OVER=(); SRC_COUNT=0
_rest="$HB_SOURCES"
while [ -n "$_rest" ]; do
  _row="${_rest%%$'\n'*}"
  if [ "$_row" = "$_rest" ]; then _rest=""; else _rest="${_rest#*$'\n'}"; fi
  _n="${_row##*$'\t'}"
  case "$_n" in ''|*[!0-9]*) _n=0; HB_STATUS=not-evaluated ;; esac
  SRC_KIND[$SRC_COUNT]="${_row%%$'\t'*}"; SRC_LINES[$SRC_COUNT]="$_n"; SRC_OVER[$SRC_COUNT]=0
  SRC_COUNT=$((SRC_COUNT+1))
done

SCAN_NE=0
_over_check() {
  local _oc_rc=""
  { _oc_rc=0; LC_ALL=C "$GREP" -qE -- "$MEMORY_REF_OVERRIDE_RE" 2>/dev/null || _oc_rc=$?; } <<< "${1-}" || true
  case "$_oc_rc" in
    0) SRC_OVER[$2]=1 ;;
    1) ;;
    *) SCAN_NE=1 ;;
  esac
  return 0
}
if [ "$SRC_COUNT" -gt 0 ]; then
  _si=0; _left="${SRC_LINES[0]}"; _cur=""
  while IFS= read -r line || [ -n "$line" ]; do
    [ "$_si" -lt "$SRC_COUNT" ] || break
    _cur="${_cur}${_cur:+$'\n'}${line}"
    _left=$((_left-1))
    if [ "$_left" -le 0 ]; then
      _over_check "$_cur" "$_si"
      _si=$((_si+1)); _cur=""; _left="${SRC_LINES[$_si]-0}"
    fi
    :
  done <<< "$HB_TEXT" || SCAN_NE=1
fi

# The words for one source, by the reader's kind. A notice and a log row carry these words, a line
# number and a one-way digest, never the text.
_place_of() {
  PLACE_OF=""
  case "${1-}" in
    title)               PLACE="title" ;;
    inline|operand-file) PLACE="body" ;;
    input)               PLACE="--input payload (title or body)"; PLACE_OF=" of the text read from the payload" ;;
    heredoc)             PLACE="here-document" ;;
    nested)              PLACE="quoted command" ;;
    *)                   PLACE="posted text" ;;
  esac
  return 0
}

# Two hits at most: the first in a title and the first in any other text, so a hit in the title
# cannot hide one in the body. After a hit, the lines of that half are walked and not matched: a
# scan that read on for every hit would make a long text with an early hit as slow as a clean one.
T_CLASS=""; T_AT=""; T_TEXT=""; T_SHAPE=""   # the first hit in a title
B_CLASS=""; B_AT=""; B_TEXT=""; B_SHAPE=""   # the first hit in any other text
if [ "$SRC_COUNT" -gt 0 ]; then
  _si=0; _ln=0; _left="${SRC_LINES[0]}"
  while IFS= read -r line || [ -n "$line" ]; do
    [ "$_si" -lt "$SRC_COUNT" ] || break
    _ln=$((_ln+1)); _kind="${SRC_KIND[$_si]-}"; _cls=""
    if [ "$_kind" = title ]; then _seen="$T_CLASS"; else _seen="$B_CLASS"; fi
    if [ -z "$_seen" ]; then
      if path_leak_scan_line "$line"; then
        _cls="path"
      elif [ "${SRC_OVER[$_si]-0}" != 1 ]; then
        memory_ref_scan_line "$line"
        if [ "$MEMORY_REF_SCAN_STATUS" != "ok" ]; then SCAN_NE=1; fi
        if [ "$MEMORY_REF_MATCH" = 1 ]; then _cls="memory"; fi
      fi
    fi
    if [ -n "$_cls" ]; then
      _l="${line#"${line%%[![:space:]]*}"}"; _l="${_l:0:80}"
      _place_of "$_kind"
      # Which kind of path: one fixed word, never the text. A shell test, so it starts no process
      # and a fault in it costs neither the report nor the exit code.
      _shape="-"
      if [ "$_cls" = path ]; then
        _shape="instance-path"
        if [ -n "${PATH_LEAK_RE_MACHINE-}" ] && [[ "$line" =~ $PATH_LEAK_RE_MACHINE ]]; then _shape="home-path"; fi
      fi
      if [ "$_kind" = title ]; then T_CLASS="$_cls"; T_AT="$PLACE"; T_TEXT="$_l"; T_SHAPE="$_shape"
      else B_CLASS="$_cls"; B_AT="${PLACE}, line ${_ln}${PLACE_OF}"; B_TEXT="$_l"; B_SHAPE="$_shape"; fi
    fi
    if [ -n "$T_CLASS" ] && [ -n "$B_CLASS" ]; then break; fi
    _left=$((_left-1))
    if [ "$_left" -le 0 ]; then _si=$((_si+1)); _ln=0; _left="${SRC_LINES[$_si]-0}"; fi
    :
  done <<< "$HB_TEXT" || SCAN_NE=1
fi

mode="$(get_mode)"
ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"

# --- Not evaluated (DD-4, Option A; ADR-078 D2). The reader could not read every operand,
# failed its canary, or a scan could not run: that is not a clean result. With no hit it is
# the verdict, mode-coupled: log_error + stderr; enforce exits 2, warn/off exit 0 with a
# notice that says how to make the operand readable. A hit above outranks this — a leak the
# reader did see is reported as a leak, and the unread operand is named after it. ---
_ne_what=""
if [ "$HB_STATUS" != ok ] || [ -n "$HB_UNREAD" ] || [ "$SCAN_NE" -ne 0 ]; then
  if [ -n "$HB_UNREAD" ]; then
    _first="${HB_UNREAD%%$'\n'*}"
    _op="${_first#*$'\t'}"
    # Which field: the reader tags an unread title. One row and the tag: it is the title.
    case $'\n'"${HB_FORMS}"$'\n' in
      *$'\n'title-unread$'\n'*)
        if [ "$HB_UNREAD" = "$_first" ]; then _field="title"; else _field="title or body"; fi ;;
      *) _field="body" ;;
    esac
    # Beside a match the operand is not quoted: the text that matched can stand in it.
    _quote=" '${_op:0:120}'"
    if [ -n "${T_CLASS}${B_CLASS}" ]; then _quote=""; fi
    _ne_what="the ${_field} operand${_quote} could not be read (${_first%%$'\t'*})"
  elif [ "$_canary_ok" -ne 1 ]; then
    _ne_what="the hosted-body reader failed its canary, so nothing it reports can be trusted"
  elif [ "$SCAN_NE" -ne 0 ]; then
    _ne_what="a scan could not run (here-string or grep failure)"
  else
    _ne_what="the text could not be read (${HB_FORMS//$'\n'/, })"
  fi
fi
_fix="Make the text readable before the call: type a title in the command, or assign it as a literal earlier in the same command; give --body-file a literal path, or a variable assigned a literal earlier in the same command; write a body file in an earlier command, not in the one that posts it."

if [ -z "$T_CLASS" ] && [ -z "$B_CLASS" ]; then
  if [ -z "$_ne_what" ]; then exit 0; fi
  log_error "INPUT-NOT-EVALUATED: ${_ne_what}"
  if [ "$mode" = "enforce" ]; then
    "$PRINTF" '[CLAUDE-HOOK:%s:INPUT-NOT-EVALUATED] BLOCKED (fail-closed): %s; this is not a clean result: the hook could not read the text it would scan. %s See %s.\n' "$HOOK_NAME" "$_ne_what" "$_fix" "$ERROR_LOG" >&2
    exit 2
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:INPUT-NOT-EVALUATED] WARN (degraded, %s=%s): %s; this is not a clean result: gh path-leak scan incomplete. %s\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$mode" "$_ne_what" "$_fix" >&2
  exit 0
fi

# _report CLASS PLACE TEXT SHAPE — one notice and one log row for one hit. TEXT is only digested:
# the row's evidence_digest covers the first 80 characters of the line, without the spaces in
# front. The ERR trap is not inherited by a function, so every command here that can fail ends in
# `|| …`: a failing digest, row or notice must not end the hook with a status that does not block.
_report() {
  local _rp_d="" _rp_why="" _rp_esc="" _rp_kind=""
  _rp_d="$("$PRINTF" '%s' "${3-}" | "$SHASUM" -a 256 2>/dev/null)" || _rp_d=""
  _rp_d="${_rp_d:0:16}"
  if [ "${1-}" = memory ]; then
    _rp_why="operator auto-memory entry reference: encode the principle inline instead. Where: ${2-}. The text a gh command posts to a PUBLIC repo cites an entry in the operator's local memory store that no reader of the public record can open; state the rule it carries in the text itself."
    # The class's own escape is the allow-memory-ref marker, named here by its stem only: the
    # marker's full comment form in this file would exempt the whole file from the PR-time gate.
    _rp_esc="Escapes: when the reference in a body is a deliberately documented exception, declare the allow-memory-ref marker in the source that carries it; a title is posted as typed, so reword it; set CLAUDE_HOOK_BYPASS=1 for the session; or set ${MODE_FILE##*/}=off. Never alter the text's spelling to avoid the match — that evades the control rather than answering it."
  else
    if [ "${4-}" = home-path ]; then _rp_kind="an absolute machine path with a username segment"
    else _rp_kind="a bare relative operator-instance path"; fi
    _rp_why="operator-local path leak in the text a gh command posts to a PUBLIC repo. Where: ${2-}. It is ${_rp_kind}. Rewrite it in a sanctioned form per core/standards/analysis-workspace-standard.md section 6.1 — repo-relative, \$HOME-relative, the \${VAR:-\$HOME/Claude} default-expansion, or a registered operator-instance token."
    # The three sanctioned escapes, named in BOTH postures. Under the shipped warn posture the
    # enforce branch never executes, so an escape list that lives only there is an escape list
    # no operator ever reads. ${MODE_FILE##*/} rather than a literal: parameter expansion, so
    # the notice stays accurate if this hook's mode file is ever renamed again, and it takes no
    # dependency on an external binary resolving.
    _rp_esc="Escapes: in a body, mark a worked-example line with 'path-leak: allow'; a title is posted as typed, so reword it; set CLAUDE_HOOK_BYPASS=1 for the session; or set ${MODE_FILE##*/}=off. Never alter the text's spelling to avoid the match — that evades the control rather than answering it."
  fi
  "$JQ" -n --arg ts "$ts" --arg hook "$HOOK_NAME" --arg rule "BLOCK-GH-PATH-001" --arg class "${1-}" \
    --arg shape "${4:--}" --arg place "${2-}" --arg evidence_digest "$_rp_d" \
    '{ts:$ts,hook:$hook,rule:$rule,class:$class,shape:$shape,place:$place,evidence_digest:$evidence_digest}' >> "$_dest" 2>/dev/null || true
  "$PRINTF" '[CLAUDE-HOOK:%s:BLOCK-GH-PATH-001] %s: %s\n%s\n' "$HOOK_NAME" "$_word" "$_rp_why" "$_rp_esc" >&2 || true
  return 0
}

# The exit code is set before the first report, so nothing in a report can change it.
if [ "$mode" = off ]; then exit 0; fi
if [ "$mode" = warn ]; then
  _dest="$WARN_LOG"; _word="WARN (would-block, ${MODE_FILE##*/}=${mode})"; _rc=0
else
  _dest="$BLOCK_LOG"; _word="BLOCKED"; _rc=2
fi
if [ -n "$T_CLASS" ]; then _report "$T_CLASS" "$T_AT" "$T_TEXT" "$T_SHAPE"; fi
if [ -n "$B_CLASS" ]; then _report "$B_CLASS" "$B_AT" "$B_TEXT" "$B_SHAPE"; fi
# A match must not hide that another operand was not read. The exit code stays the match's own.
if [ -n "$_ne_what" ]; then
  log_error "INPUT-NOT-EVALUATED: ${_ne_what}" || true
  "$PRINTF" '[CLAUDE-HOOK:%s:INPUT-NOT-EVALUATED] The report above is not the whole result: %s. %s\n' "$HOOK_NAME" "$_ne_what" "$_fix" >&2 || true
fi
exit "$_rc"
