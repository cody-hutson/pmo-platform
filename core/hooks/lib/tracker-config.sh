# shellcheck shell=bash
# tracker-config.sh — the one reader of the operator config's [trackers.<id>] blocks, so
# every consumer parses the same file the same way.
#
# SOURCED, never executed. No shebang: this file defines functions only.
#
# Sourced by:
#   core/hooks/block-scope-segregation.sh  — the filing guard: destination → tracker row
#   core/deploy/deploy.sh                  — Check 85, tracker-organization-policy
#   core/deploy/tools/migration-harness.py — the plan and the verify of its
#                                            tracker-organization class
#
# THE CONTRACT
#   tracker_config_path
#     Prints ${PMO_PLATFORM_CONFIG_ROOT:-$HOME/.config/pmo-platform}/operator.toml. The
#     filing guard and Check 85 take the config path from here, so they always read the same
#     file; the migration harness is given its config root and has no default.
#
#   tracker_config_emit [FILE]
#     Prints one tab-separated row per [trackers.<id>] block, in file order:
#       id  platform  identifier  scope  organization
#     read section-aware: a key counts only inside its own [trackers.<id>] block. A key the
#     block does not carry prints as an empty field, so split a row with cut or awk -F'\t',
#     never with `read` (a tab is IFS whitespace, and adjacent tabs would collapse).
#     FILE defaults to tracker_config_path. An unreadable or absent file prints nothing.
#
#   tracker_resolve_dest DEST [FILE]
#     Prints the row (the emit format) whose identifier matches DEST, or nothing. Three
#     passes run over every tracker, and the first pass with a match decides:
#       1. exact: the identifier equals DEST;
#       2. normalized-exact: equal after a URL scheme (https://), a host prefix (a first
#          segment holding a dot) and a trailing .git are removed from both sides;
#       3. segment-bounded containment: the identifier occurs in DEST bounded by `/` or by
#          the string ends on both sides (raw, or both sides normalized); the longest
#          identifier wins, and a tie goes to the tracker listed first.
#     A tracker with an empty identifier never matches. So `owner/repo` never captures a
#     filing to `owner/repo-b`, and a private `owner/app` listed first never captures a
#     filing to `owner/app-docs`.
#
#   tracker_config_emit_served RC ANSWER [FILE]
#     Prints the blocks a run may use, in file order, as four tab-separated columns:
#       id  platform  identifier  scope
#     RC and ANSWER are the exit status and the one output line of
#     core/deploy/tools/resolve-run-organization.py. The caller runs it, and this function
#     applies its answer:
#       rung `inert`: RC 0, class `resolved` (one            every block
#       organization), or RC 10, class `neutral` (none)
#       RC 0, class `resolved`, rung named, anchor or        each block whose organization
#       only-active                                          is in the answer's chain; a
#                                                            block without one is left out
#       anything else, a line that is not ten fields too     no block
#     Status 0: answered, with zero or more rows. 1: no answer. 2: the answer names an
#     organization and the file has blocks, but none carries the key; the migration
#     harness adds it (--set-tracker-organization). 1 and 2 print nothing. FILE defaults
#     as above. The filing guard and Check 85 read tracker_config_emit, not this function.
#
# VALUES. A value is a TOML basic string ("…"), a literal string ('…') or a bare word.
#   An unquoted trailing `# …` is a comment and is stripped before the value is unquoted,
#   so `organization = "org-a"   # note` reads org-a; a `#` inside the quotes is kept.
#   Escape sequences inside a basic string are not interpreted.
#
# PRIVACY. This file prints only what the config holds, and only to its caller. An
#   organization value can name a real company, so the filing guard and Check 85 never echo
#   that field: the guard reads it into a variable, and Check 85 reports counts and ordinals.
#   The migration harness prints the organization its operator named, never one it read in
#   this file, and a redacted run prints none. tracker_config_emit_served prints no
#   organization column.
#
# Every awk call runs under LC_ALL=C, through the absolute path below. Bash 3.2 compatible.

_TC_AWK=/usr/bin/awk

# The awk program both readers share. MODE=emit prints each row as its block closes;
# MODE=resolve collects the rows and prints the one DEST matches. DEST is read from the
# environment (never -v, which would expand backslash escapes in it).
# shellcheck disable=SC2016
_TC_PROG='
function val(s,   q, r, i) {
  sub(/^[^=]*=[ \t]*/, "", s)
  q = substr(s, 1, 1)
  if (q == "\"" || q == "\047") {
    r = substr(s, 2)
    i = index(r, q)
    return (i > 0) ? substr(r, 1, i - 1) : r
  }
  sub(/[ \t]*#.*$/, "", s)
  sub(/[ \t]+$/, "", s)
  return s
}
function norm(s) {
  sub(/^[A-Za-z][A-Za-z0-9+.-]*:\/\//, "", s)
  if (s ~ /^[^\/]*\.[^\/]*\//) sub(/^[^\/]*\//, "", s)
  sub(/\.git$/, "", s)
  return s
}
function bounded(hay, ndl,   off, p, b, a) {
  if (ndl == "" || length(ndl) > length(hay)) return 0
  off = 0
  while ((p = index(substr(hay, off + 1), ndl)) > 0) {
    p += off
    b = (p == 1) ? "/" : substr(hay, p - 1, 1)
    a = (p + length(ndl) > length(hay)) ? "/" : substr(hay, p + length(ndl), 1)
    if (b == "/" && a == "/") return 1
    off = p
  }
  return 0
}
function close_block() {
  if (!intr) return
  n++
  R_ID[n] = tid; R_PL[n] = pl; R_IDENT[n] = ident; R_SC[n] = sc; R_ORG[n] = org
  if (MODE == "emit") printf "%s\t%s\t%s\t%s\t%s\n", tid, pl, ident, sc, org
}
function row(i) { return R_ID[i] "\t" R_PL[i] "\t" R_IDENT[i] "\t" R_SC[i] "\t" R_ORG[i] }
BEGIN { n = 0; intr = 0 }
/^[ \t]*\[/ {
  close_block()
  intr = 0; tid = ""; pl = ""; ident = ""; sc = ""; org = ""
  if ($0 ~ /^[ \t]*\[trackers\.[^]]+\]/) {
    intr = 1
    tid = $0
    sub(/^[ \t]*\[trackers\./, "", tid); sub(/\].*$/, "", tid); gsub(/["\047]/, "", tid)
  }
  next
}
intr && /^[ \t]*platform[ \t]*=/     { pl = val($0); next }
intr && /^[ \t]*identifier[ \t]*=/   { ident = val($0); next }
intr && /^[ \t]*scope[ \t]*=/        { sc = val($0); next }
intr && /^[ \t]*organization[ \t]*=/ { org = val($0); next }
END {
  close_block()
  if (MODE != "resolve") exit 0
  d = ENVIRON["_TC_DEST"]
  if (d == "") exit 0
  for (i = 1; i <= n; i++) if (R_IDENT[i] != "" && R_IDENT[i] == d) { print row(i); exit 0 }
  nd = norm(d)
  for (i = 1; i <= n; i++) if (R_IDENT[i] != "" && norm(R_IDENT[i]) == nd) { print row(i); exit 0 }
  best = 0
  for (i = 1; i <= n; i++) {
    if (R_IDENT[i] == "") continue
    if (bounded(d, R_IDENT[i]) || bounded(nd, norm(R_IDENT[i]))) {
      if (best == 0 || length(R_IDENT[i]) > length(R_IDENT[best])) best = i
    }
  }
  if (best > 0) print row(best)
}
'

tracker_config_path() {
  printf '%s/operator.toml\n' "${PMO_PLATFORM_CONFIG_ROOT:-$HOME/.config/pmo-platform}"
}

tracker_config_emit() {
  local f="${1:-}"
  [ -n "$f" ] || f="$(tracker_config_path)"
  [ -r "$f" ] || return 0
  LC_ALL=C "$_TC_AWK" -v MODE=emit "$_TC_PROG" "$f" 2>/dev/null || return 0
}

tracker_resolve_dest() {
  local d="${1:-}" f="${2:-}"
  [ -n "$d" ] || return 0
  [ -n "$f" ] || f="$(tracker_config_path)"
  [ -r "$f" ] || return 0
  _TC_DEST="$d" LC_ALL=C "$_TC_AWK" -v MODE=resolve "$_TC_PROG" "$f" 2>/dev/null || return 0
}

# The program tracker_config_emit_served runs over tracker_config_emit's rows. The answer
# is read from the environment (never -v) and every test on it is a string test. Rows are
# held until the end, so the reader never writes to a closed pipe. A row that is not five
# fields holds a tab in a value: its organization cannot be placed, so it is not served.
# shellcheck disable=SC2016
_TC_SERVED_PROG='
BEGIN {
  rc = ENVIRON["_TC_RC"] ""
  answer = ENVIRON["_TC_ANSWER"] ""
  mode = "none"; n = 0; keyed = 0
  if (split(answer, A, "\t") == 10 && index(answer, "\n") == 0) {
    if (((rc == "0" && A[1] == "resolved") || (rc == "10" && A[1] == "neutral")) && A[5] == "inert")
      mode = "all"
    else if (rc == "0" && A[1] == "resolved" && A[8] != "-" &&
             (A[5] == "named" || A[5] == "anchor" || A[5] == "only-active")) {
      mode = "served"
      c = split(A[8], C, ",")
      for (i = 1; i <= c; i++) if (C[i] != "") CHAIN[C[i]] = 1
    }
  }
}
{
  n++
  ROW[n] = $1 "\t" $2 "\t" $3 "\t" $4
  ORG[n] = (NF == 5) ? $5 : ""
  if (ORG[n] != "") keyed++
}
END {
  if (mode == "none") exit 1
  if (mode == "served" && n > 0 && keyed == 0) exit 12
  for (i = 1; i <= n; i++)
    if (mode == "all" || (ORG[i] != "" && (ORG[i] in CHAIN))) print ROW[i]
}
'

tracker_config_emit_served() {
  local st=0
  tracker_config_emit "${3:-}" \
    | _TC_RC="${1:-}" _TC_ANSWER="${2:-}" LC_ALL=C "$_TC_AWK" -F'\t' "$_TC_SERVED_PROG" 2>/dev/null \
    || st=$?
  case "$st" in
    0) return 0 ;;
    12) return 2 ;;
    *) return 1 ;;
  esac
}
