#!/usr/bin/env bash
# lib/org-scan.sh — the shell half of the organization-scan core (org-scan.py). SOURCE it.
#
# WHAT IT GIVES A GUARD:
#   org_survey OPS [LIST]      one read of the cheap signs of how many organizations there are.
#                              Sets OS_COUNT, OS_PAGES, OS_NAMED and OS_LIST (see below). No
#                              resolver, no Python.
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

: "${AWK:=/usr/bin/awk}"
: "${CAT:=/bin/cat}"
: "${TR:=/usr/bin/tr}"

_OS_DIR="${BASH_SOURCE[0]%/*}"
_OS_PYTHON3="/usr/bin/python3"
_OS_MODULE="${_OS_DIR}/org-scan.py"
[ -f "$_OS_MODULE" ] || _OS_MODULE="${_OS_DIR}/../../deploy/tools/org-scan.py"

# org_survey OPS [LIST] — OPS is the projects folder, LIST the protection list's path.
#   OS_COUNT  the number of files under <OPS>/_config that are an Organization record or a damaged
#             one; "unknown" when a folder or a file there cannot be read, which is never zero
#   OS_PAGES  the number of *.md names it looked at
#   OS_NAMED  the number of organizations shown: the distinct ids in the list's block headers, and
#             in organization_id and owner_org_id of every page it looked at, whatever the page
#             says it is. `neutral` and a key with no value are left out. Raw ids: a superseded
#             organization counts beside its successor, and the scan core then makes them one
#   OS_LIST   ok, absent, unreadable, untagged, or malformed: a line meant as a header fails the
#             grammar. A dead link is unreadable, and so is a file with a NUL byte in it.
#
# THE COUNT is the composer's own test (organization_text_defect and _organization_candidate in
# compose-portfolio.py; contract § 8.1) in the places the composer reads: _config/*.md and
# _config/<slug>/*.md, never releases/. The parity suite holds the two equal over one table of
# files. The names are judged by the shell. One awk then reads every page as far as its
# frontmatter goes, and the list, so a page adds no process. A slug-named page that shows no type
# is also searched for a NUL byte, which awk cannot see on every system.
#
# THE IDS are organizations_shown in org-scan.py: a sign that a record is missing or cannot be
# read, and nothing more. No id makes a page a record, and none is printed.
#
# No range such as a-z: outside the C locale it can hold a capital.
_OS_SLUG='^[abcdefghijklmnopqrstuvwxyz0123456789][abcdefghijklmnopqrstuvwxyz0123456789-]*$'
# One letter for each page, in the order given: c a record or a damaged one, o another type,
# b blank, t anything else. Then the number of ids shown, 1 when the list names an organization,
# and 1 for a malformed header. Bytes, not characters: BLANK and BREAK spell out what the
# composer's strip() and splitlines() go by.
# shellcheck disable=SC2016
_OS_SURVEY='
  function trim(s) { sub("^" BLANK "+", "", s); sub(BLANK "+$", "", s); return s }
  function bare(s,   q) {
    q = substr(s, 1, 1)
    if ((q == "\"" || q == "\047") && substr(s, length(s)) == q) s = substr(s, 2, length(s) - 2)
    return trim(s)
  }
  function word(v) {                       # bare_word in the composer, in lower case
    if (substr(v, 1, 1) == "#") return ""
    sub(BLANK "+#.*$", "", v); sub("^" EDGE "+", "", v); sub(EDGE "+$", "", v)
    return tolower(v)
  }
  function names_one(v) { return word(v) ~ /^organi[sz]ations?$/ }
  function shows(v) {                      # one id, counted once wherever it stands
    v = word(bare(trim(v)))
    if (v == "" || v ~ /^(neutral|null|~)$/ || v in shown) return
    shown[v] = 1; ids++
  }
  function line(s,   key, at) {
    if (state == "start") {
      if (first && trim(s) == "---") { state = "block"; first = 0; return }
      first = 0
      while (sub(/^([ \t\r\f\v]|\357\273\277)+/, "", s)) ;
      if (s != "") { state = trim(s) == "---" ? "block" : "done"; late = 1 }
    } else if (state == "block") {
      if (index(s, "---") && trim(s) == "---") { state = "done"; return }
      at = index(s, ":")
      if (!at || s ~ ("^" BLANK)) return
      key = trim(substr(s, 1, at - 1))
      if (key == "entity_type" && !typed) { typed = 1; type = bare(trim(substr(s, at + 1))) }
      if (key == "organization_id" && !id) { id = 1; shows(substr(s, at + 1)) }
      if (key == "owner_org_id" && !owner) { owner = 1; shows(substr(s, at + 1)) }
    }
  }
  function page_end() {
    if (!open) return
    open = 0
    if (state == "start") pages = pages "b"
    else if (type != "") pages = pages (names_one(type) ? "c" : late ? "t" : "o")
    else pages = pages (id && !late ? "c" : "t")
  }
  BEGIN {
    BLANK = "([ \t\r\f\v\034-\037]|\302\205|\302\240|\341\232\200|\342\200[\200-\212\250\251\257]|\342\201\237|\343\200\200)"
    BREAK = "\r|\v|\f|\034|\035|\036|\302\205|\342\200\250|\342\200\251"
    EDGE = "(" BLANK "|\"|\047|\342\200[\230-\237])"
    MEANT = "^" BLANK "*#((#|" BLANK ")*protection" BLANK "*:|.*(organi[sz]ation|confidence)" BLANK "*=)"
  }
  FNR == 1 { page_end(); open = part == "page"; state = "start"; first = 1; late = typed = id = owner = 0; type = "" }
  part == "page" {
    if (state == "done") { nextfile; next }
    sub(/\r$/, "")
    if ($0 !~ BREAK) line($0)
    else {
      n = split($0, piece, BREAK); pos = 0
      for (i = 1; i <= n; i++) {
        line(piece[i])
        # Only an ASCII break may stand before a fence.
        pos += length(piece[i]) + 1
        if (state == "start" && i < n && !index("\r\v\f", substr($0, pos, 1))) state = "done"
      }
    }
    next
  }
  FNR == 1 { sub(/^(\357\273\277)+/, "") }
  index($0, "#") && tolower($0) ~ MEANT {  # the same test as org-scan.py, _HEADER_MEANT
    if ($0 !~ /^# protection: organization=[a-z0-9][a-z0-9-]* confidence=(high|fuzzy)$/) { bad = 1; next }
    split($0, piece, /[= ]/)
    if (piece[4] != "neutral") { tagged = 1; shows(piece[4]) }
  }
  END { page_end(); printf "%s %d %d %d", pages, ids, tagged, bad }
'

# _os_has_nul FILE… — one of the files holds a NUL byte.
_os_has_nul() {
  local _os_byte
  IFS= read -r -d '' _os_byte < <("$CAT" -- "$@" 2>/dev/null | LC_ALL=C "$TR" -d '\001-\377' 2>/dev/null)
}

OS_COUNT=unknown; OS_PAGES=0; OS_NAMED=0; OS_LIST=absent
org_survey() {
  local cfg="$1/_config" list="${2:-}" entry page name slug n=0 unread="" out="" letters i byte
  local pages=() slugs=() plain=()
  OS_COUNT=unknown; OS_PAGES=0; OS_NAMED=0; OS_LIST=absent
  if [ -n "$list" ] && { [ -e "$list" ] || [ -L "$list" ]; }; then
    OS_LIST=unreadable
    # The read ends at a NUL byte, or fails at the end of a file that has none.
    if [ -f "$list" ] && [ -r "$list" ] && ! IFS= read -r -d '' byte < "$list"; then OS_LIST=untagged; fi
  fi
  if [ -d "$cfg" ] && [ -r "$cfg" ] && [ -x "$cfg" ]; then
    for entry in "$cfg" "$cfg"/*; do
      if [ "$entry" != "$cfg" ]; then
        name="${entry##*/}"
        if [ "$name" = releases ] || ! [[ "$name" =~ $_OS_SLUG ]]; then continue; fi
        if [ ! -d "$entry" ]; then
          if [ ! -e "$entry" ] && [ -L "$entry" ]; then unread=1; fi
          continue
        fi
        if [ ! -r "$entry" ] || [ ! -x "$entry" ]; then unread=1; continue; fi
      fi
      for page in "$entry"/*.md; do
        if [ ! -e "$page" ] && [ ! -L "$page" ]; then continue; fi
        OS_PAGES=$((OS_PAGES + 1))
        name="${page##*/}"; slug=""
        if [[ "${name%.md}" =~ $_OS_SLUG ]]; then slug=1; fi
        if [ -f "$page" ] && [ -r "$page" ] && [ -s "$page" ]; then
          pages+=("$page"); slugs+=("$slug")
        elif [ -f "$page" ] || [ ! -e "$page" ]; then
          # Empty, unreadable, or a dead link: the name is all there is to go by. A file that is
          # there and cannot be read is unknown under any other name.
          if [ -n "$slug" ]; then n=$((n + 1))
          elif [ -f "$page" ] && [ ! -r "$page" ]; then unread=1; fi
        fi
      done
    done
  elif [ -e "$cfg" ] || [ -L "$cfg" ] || { [ -d "$1" ] && [ ! -x "$1" ]; }; then unread=1
  fi
  if [ "$OS_LIST" != untagged ]; then list=""; fi
  if [ "${#pages[@]}" != 0 ] || [ -n "$list" ]; then
    out="$(LC_ALL=C "$AWK" "$_OS_SURVEY" part=page ${pages[@]+"${pages[@]}"} part=list ${list:+"$list"} 2>/dev/null)" || out=""
    letters="${out%% *}"; out="${out#* }"
    # A short answer is a failed read, of the pages or of the list.
    if [ -z "$out" ] || [ "${#letters}" != "${#pages[@]}" ]; then
      if [ -n "$list" ]; then OS_LIST=unreadable; fi
      return 0
    fi
    OS_NAMED="${out%% *}"
    case "${out#* }" in *" 1") OS_LIST=malformed ;; "1 "*) OS_LIST=ok ;; esac
    for ((i = 0; i < ${#letters}; i++)); do
      case "${letters:i:1}${slugs[i]}" in
        c*|b1) n=$((n + 1)) ;;
        t1) plain+=("${pages[i]}") ;;
      esac
    done
    if [ "${#plain[@]}" != 0 ] && _os_has_nul "${plain[@]}"; then
      for page in "${plain[@]}"; do if _os_has_nul "$page"; then n=$((n + 1)); fi; done
    fi
  fi
  if [ -z "$unread" ]; then OS_COUNT="$n"; fi
}

# org_scan_invoke TEXT ARG… — see the header. The text goes on stdin by here-string, never as
# an argument, so its length meets no per-argument limit. A here-string bash could not create
# leaves _os_rc unset, which reads as a failure.
#
# No PYTHON* variable of the session reaches the module: -E makes the interpreter ignore them all,
# so a PYTHONPATH cannot put another module in its way. With -E alone the system Python on macOS
# also stops using compiled files, and one call takes three times as long, so the call names a
# folder for them: __pycache__ beside the scan core. The user's shared cache is neither read nor
# written. A folder that cannot be written costs time, never a verdict.
OS_VERDICT=""; OS_RULE=""; OS_REASON=""; OS_CAUSE=""; OS_DIGEST=""
org_scan_invoke() {
  local _os_text="$1" _os_out="" _os_rc=""
  shift
  OS_VERDICT=""; OS_RULE=""; OS_REASON=""; OS_CAUSE=""; OS_DIGEST=""
  [ -f "$_OS_MODULE" ] && [ -x "$_OS_PYTHON3" ] || return 1
  { _os_rc=0; _os_out="$("$_OS_PYTHON3" -E -s -X pycache_prefix="${_OS_MODULE%/*}/__pycache__" "$_OS_MODULE" "$@" 2>/dev/null)" || _os_rc=$?; } <<< "$_os_text" 2>/dev/null || true
  [ "$_os_rc" = 0 ] || return 1
  # Exactly one line: a second one means the output is not the contract's.
  case "$_os_out" in ''|*$'\n'*) return 1 ;; esac
  IFS=$'\t' read -r OS_VERDICT OS_RULE OS_REASON OS_CAUSE OS_DIGEST <<< "$_os_out" || return 1
  case "$OS_VERDICT" in allow|always|dial) ;; *) return 1 ;; esac
  [ -n "$OS_RULE" ] && [ -n "$OS_REASON" ] && [ -n "$OS_CAUSE" ] && [ -n "$OS_DIGEST" ] || return 1
  return 0
}
