# shellcheck shell=bash
# memory-ref-patterns.sh — the shape of a reference to the operator's local auto-memory store,
# declared once (#8332).
#
# <!-- repo-integrity: allow-memory-ref -->
# That marker is a declaration, not an escape: this file displays the construct as its subject
# matter (its first constant names the store's own path token), so the operator-memory-reference
# gate would otherwise flag the declaration of the pattern it enforces.
#
# SOURCED, never executed. No shebang: this file defines three constants and one function.
#
# Sourced by:
#   .github/workflows/operator-memory-ref.yml — the PR-time gate over a pull request's added lines
#   core/hooks/block-gh-path-leak.sh          — the PreToolUse guard over a gh issue/PR body
# Both read these bytes at run time, so the gate and the guard cannot disagree on the shape. A
# surface that declares its own copy sits outside this set by construction.
#
# THE CONSTANTS
#   MEMORY_REF_RE           a store path token, or an entry name of two or more lowercase segments
#                           after one of the store's four entry prefixes (one segment is a common
#                           English compound and is deliberately not matched)
#   MEMORY_REF_EXCLUDE_RE   lines that match the shape but are not store references; applied
#                           case-insensitively to a line MEMORY_REF_RE already matched
#   MEMORY_REF_OVERRIDE_RE  the per-file override marker (the gate) and per-source marker (the guard)
# Every consumer must fail loud when any of the three is empty after sourcing: an empty ERE
# matches every line, so an unguarded consumer would not weaken its scan, it would invert it.
#
# THE FUNCTION
#   memory_ref_scan_line LINE
#     Sets MEMORY_REF_MATCH (1 when LINE carries a reference, else 0) and MEMORY_REF_SCAN_STATUS
#     (ok, or not-evaluated when a here-string or grep could not run). Returns 0 always, so a
#     caller's ERR trap can never fire from inside it; the caller reads the two variables. No
#     `| grep -q` pipeline (the SIGPIPE-idiom job); here-string feeding with the empty-status
#     not-evaluated detection the hooks' GHSA-xxjm gates use.

if [ -n "${MEMORY_REF_PATTERNS_LOADED:-}" ]; then
  return 0 2>/dev/null || true
fi
MEMORY_REF_PATTERNS_LOADED=1

MEMORY_REF_OVERRIDE_RE='<!--[[:space:]]*repo-integrity:[[:space:]]*allow-memory-ref[[:space:]]*-->'
MEMORY_REF_RE='OPERATOR_INSTANCE_MEMORY|\.claude/memory|/memory/[a-z]|(^|[[:space:]`"'"'"'[(/])(feedback|project|reference|temp_pointer)_[a-z]+_[a-z_]+|observations\.md'
MEMORY_REF_EXCLUDE_RE='user_notes|generate_review\.py'

_MR_GREP=/usr/bin/grep

memory_ref_scan_line() {
  local _mr_line="${1-}" _mr_rc=""
  MEMORY_REF_MATCH=0
  MEMORY_REF_SCAN_STATUS=ok
  { _mr_rc=0; LC_ALL=C "$_MR_GREP" -qE -- "$MEMORY_REF_RE" 2>/dev/null || _mr_rc=$?; } <<< "$_mr_line" || true
  case "$_mr_rc" in
    0) ;;
    1) return 0 ;;
    *) MEMORY_REF_SCAN_STATUS=not-evaluated; return 0 ;;
  esac
  _mr_rc=""
  { _mr_rc=0; LC_ALL=C "$_MR_GREP" -qiE -- "$MEMORY_REF_EXCLUDE_RE" 2>/dev/null || _mr_rc=$?; } <<< "$_mr_line" || true
  case "$_mr_rc" in
    0) ;;
    1) MEMORY_REF_MATCH=1 ;;
    *) MEMORY_REF_SCAN_STATUS=not-evaluated ;;
  esac
  return 0
}
