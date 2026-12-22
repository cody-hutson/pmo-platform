#!/usr/bin/env bash
# lib/org-scan.sh — the shell half of the organization-scan core (org-scan.py). SOURCE it.
#
# WHAT IT GIVES A GUARD:
#   org_candidates OPS         the number of files under OPS/_config that may be Organization
#                              records, or "unknown". No resolver, no Python.
#   org_scan_invoke TEXT ARG…  one org-scan.py call, TEXT on its stdin. Returns 0 and sets
#                              OS_VERDICT OS_RULE OS_REASON OS_CAUSE OS_DIGEST; returns 1 when
#                              the module is missing, failed or gave no usable line. The caller
#                              fails closed on 1: it is never a clean result.
#
# Sourcing it runs no command and writes nothing. It uses only bash and the pinned tools below,
# so it needs no jq. It is bash 3.2-safe and `set -euo pipefail`-safe.
#
# org-scan.py is found beside this file (the deployed .claude/hooks/lib/ layout), else in the
# source layout (core/deploy/tools/).
#
# NOTHING HERE PRINTS an organization id, an entry's value, a path or a command. The module's
# stderr is discarded for the same reason: a traceback can carry any of them.

: "${GREP:=/usr/bin/grep}"
: "${PRINTF:=/usr/bin/printf}"

_OS_DIR="${BASH_SOURCE[0]%/*}"
_OS_PYTHON3="/usr/bin/python3"
_OS_MODULE="${_OS_DIR}/org-scan.py"
[ -f "$_OS_MODULE" ] || _OS_MODULE="${_OS_DIR}/../../deploy/tools/org-scan.py"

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

# org_scan_invoke TEXT ARG… — see the header. The text goes on stdin by here-string, never as
# an argument, so its length meets no per-argument limit. A here-string bash could not create
# leaves _os_rc unset, which reads as a failure.
#
# No PYTHON* variable of the session reaches the module: each is unset for this one call, so a
# PYTHONPATH cannot put another module in its way. The interpreter's own switch for that, -E, is
# not used: with it the system Python on macOS also ignores its compiled files, and one call
# takes three times as long. The price: the standard library and the resolver are read from the
# user's compiled-file cache, as in the other hooks that start Python, so a forged file there
# would be run. Forging one takes a shell write, which the write guard does not see anyway
# (its residual 1). To choose the other side of the trade, add -E before -s.
OS_VERDICT=""; OS_RULE=""; OS_REASON=""; OS_CAUSE=""; OS_DIGEST=""
org_scan_invoke() {
  local _os_text="$1" _os_out="" _os_rc=""
  shift
  OS_VERDICT=""; OS_RULE=""; OS_REASON=""; OS_CAUSE=""; OS_DIGEST=""
  [ -f "$_OS_MODULE" ] && [ -x "$_OS_PYTHON3" ] || return 1
  { _os_rc=0; _os_out="$(unset ${!PYTHON@}; "$_OS_PYTHON3" -s "$_OS_MODULE" "$@" 2>/dev/null)" || _os_rc=$?; } <<< "$_os_text" 2>/dev/null || true
  [ "$_os_rc" = 0 ] || return 1
  # Exactly one line: a second one means the output is not the contract's.
  case "$_os_out" in ''|*$'\n'*) return 1 ;; esac
  IFS=$'\t' read -r OS_VERDICT OS_RULE OS_REASON OS_CAUSE OS_DIGEST <<< "$_os_out" || return 1
  case "$OS_VERDICT" in allow|always|dial) ;; *) return 1 ;; esac
  [ -n "$OS_RULE" ] && [ -n "$OS_REASON" ] && [ -n "$OS_CAUSE" ] && [ -n "$OS_DIGEST" ] || return 1
  return 0
}
