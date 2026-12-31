# shellcheck shell=bash
# hosted-body.sh — the one reader of the text a gh command posts to a hosted issue, pull request,
# comment, project item or release, for the PreToolUse guards that scan that text (#8332).
#
# SOURCED, never executed. No shebang: this file defines constants and functions.
#
# Sourced by:
#   core/hooks/block-gh-path-leak.sh       — fields "body,title"
#   core/hooks/block-scope-segregation.sh  — fields "body,title"
# Each guard calls hosted_body_canary, then the extractor exactly once, as a plain statement:
# never as a condition, never with `|| …`, never inside a command substitution.
#
# THE CONTRACT
#   hosted_body_extract COMMAND CWD JQ FIELDS
#     COMMAND  the Bash tool's command string, as the guard received it
#     CWD      the payload's working directory; empty means the process working directory
#     JQ       the guard's resolved jq, used only to read a `gh api --input` JSON payload
#     FIELDS   "body", or "body,title" to read titles as well
#   It sets six variables and returns 0 always:
#     HB_STATUS   ok | not-evaluated
#     HB_TEXT     the authored text, every source joined by one newline
#     HB_SOURCES  one row per source, in HB_TEXT order: <kind>\t<lines>, kind from the closed set
#                 title · inline · operand-file · heredoc · input · nested, and <lines> the number
#                 of HB_TEXT lines that source contributed. A guard that scopes anything per source
#                 (an override marker) walks HB_TEXT with these counts. title is a title, typed or
#                 read from a file. inline and operand-file are a body. input is a --input payload,
#                 whose title and body are one source. heredoc is any here-document in the command.
#                 nested is quoted program text.
#     HB_UNREAD   one row per operand the reader could not read: <reason>\t<operand-as-written>,
#                 reason from the closed set unresolved · absent · unreadable · stdin · oversize ·
#                 written-in-command
#     HB_FORMS    diagnostic tags, one per line. title-unread: at least one operand the reader could
#                 not read is a title.
#     HB_NO_TEXT  how many gh invocations the reader recognised, when every one of them is an edit,
#                 a close, a reopen or a project field change that is shown to post no text; else 0.
#                 Two things show it. The call: it stands where a command can begin, its command
#                 words stand plainly on one line, each flag is on a closed list of flags that carry
#                 no text, and the name of a flag and a word of its own are literal text. And the
#                 whole command, from its first character to its last: it is made only of the pieces
#                 that function plain_text names, and every other command in it is one that function
#                 known names. A call inside a substitution, a nested program string, any diagnostic
#                 tag or anything else gives 0. What the shell was told elsewhere, before this
#                 command, is not seen here. The number covers only what the reader recognised, so a
#                 guard that acts on it first checks that it equals its own count of posting forms in
#                 the raw command. gh project item-add, gh api and every create or comment always
#                 give 0: their present verdict is kept.
#   No gh invocation, or one with no body or title operand, gives ok with empty text: each guard
#   keeps its own empty-content verdict.
#
#   hosted_body_canary JQ
#     Runs the extractor on the fixed command  gh issue comment 1 --body 'hb-canary-7f3a'  and
#     returns 0. A guard compares HB_TEXT with its own copy of that literal before the real call;
#     a mismatch, or HB_STATUS other than ok, is treated as not-evaluated. A lib that parses and
#     sources yet reads nothing therefore fails closed instead of reporting an empty body.
#
# THE ERROR MODEL
#   Every function returns 0. A command in this file that can fail records its own failure, as
#   `x="$(…)" || HB_STATUS=not-evaluated`; the file never writes `local x="$(…)"`, which hides the
#   failure, and never relies on errexit. Neither guard sets errtrace, so a failing command inside a
#   sourced function would end the guard with that command's status and skip its ERR trap, and
#   exit 1 is non-blocking in the PreToolUse contract. Here-strings feed every subprocess, with the
#   empty-status detection the guards' GHSA-xxjm gates use; there is no `| grep -q` pipeline.
#   Every awk and jq call runs under LC_ALL=C. Lib-local binaries carry their own names (_HB_AWK,
#   _HB_WC), so this file never redefines a guard's readonly binaries.
#
# THE BOUNDS (as block-destructive.sh bounds its script reader)
#   A command longer than 65,536 characters is not read. A deadline relative to what SECONDS reads
#   at the call (120 seconds) is checked before each nested descent and between operands. Either
#   ceiling sets HB_STATUS=not-evaluated. A file over 1 MiB is oversize, never read; a FIFO or a
#   device is unreadable, so a guard can never block on a pipe. Nesting deeper than 3 is a stated
#   residual (tag depth-residual).
#
# WHAT IS READ — the closed resolution grammar
#   Families: gh issue|pr create|new|edit|comment|close|reopen (-b/--body, -F/--body-file including
#   --body-file=P, attached -FP and `-` for stdin, -t/--title; -c/--comment for close and reopen);
#   gh api (-f/--raw-field k=v, -F/--field k=v with @file and @-, --input file|-, keys body and, when
#   asked, title); gh project item-create|item-add|item-edit (--body, --title, --text, --value);
#   gh release create|new|edit (-n/--notes, -F/--notes-file, -t/--title). -F|--field body=@PATH is
#   read in every family but the release one. The invocation is any unquoted word gh or */gh followed
#   by a family, and runs to the end of its segment, so wrapper commands in front of it need no
#   enumeration. A backslash at the end of a line continues the command: it separates words and is
#   not one.
#   A word resolves only through: literal text; an unquoted ~ or ~/ (the guard's HOME); $NAME,
#   ${NAME}, ${NAME:-w} and ${NAME-w} from a literal assignment earlier in the same command (never w
#   when NAME is not so assigned); $(cat P), $(< P) and $(/bin/cat P) as file P; $(cat <<…) as that
#   here-document's payload. Stdin resolves through the gh invocation's own here-document, a
#   `cat <<…` stage piped into it, a here-string, or a `< path` redirect. Anything else is
#   unresolved, and nothing is evaluated.
#   A relative path resolves against the last literal cd target, else CWD; after a cd whose target
#   is not literal, it is unresolved. An operand whose path is the target of a >, >> or tee earlier
#   in the same command is written-in-command: the guard sees the world before the command runs.
#   A here-document payload counts as read for an operand in two cases only: it is that gh
#   invocation's own stdin, or its consumer (cat or tee) writes it with >, >> or tee to the operand's
#   path. Every payload is still scanned as content, each as its own source.
#   An inline value made only of unresolved expansions, or holding a substitution that is not one of
#   the cat forms, is unread; literal text beside unresolved variables is scanned and tagged
#   inline-residual. A --input payload that is valid JSON gives the string values of the asked keys
#   at any depth; anything else is scanned raw and sets not-evaluated (tag input-not-json).
#   The body of $( … ) or a backtick pair is read with these semantics, recursively. A quoted word
#   that itself holds a gh family invocation (bash -c '…', eval "…", echo "…") is read scan-only:
#   its readable titles and bodies are scanned, its unread operands are tagged nested-unread and
#   never reported, because a program string and prose about a command cannot be told apart.
#
# NOT REACHED: a gh form that isn't in the table of core/standards/gh-api-convention.md § 2.2; a
# nested operand the reader cannot read (tagged nested-unread, never reported); nesting deeper than
# 3; gh run inside a script the command runs. Both guards admit the same families.
#
# ONE OF THREE LEXICAL MODELS. This reader is the hooks' third lexical model, beside
# command-position.awk (ADR-187) and block-destructive.sh's script_word_scan and
# script_operand_resolve, from which nothing is extracted. ADR-187 rejected a parser (its
# alternative A1) for always-on hooks over two risks: divergence from the shell's grammar, and a new
# dependency in a fail-closed path. This reader takes A1's territory for a different coverage class
# and answers both: divergence is bounded by the closed resolution grammar, unread reporting and the
# per-form arms; the dependency fails closed through the canary, HB_STATUS and the guards' own
# missing-library checks.

if [ -n "${HOSTED_BODY_LOADED:-}" ]; then
  return 0 2>/dev/null || true
fi
HOSTED_BODY_LOADED=1

_HB_AWK=/usr/bin/awk
_HB_WC=/usr/bin/wc
_HB_MAX_CHARS=65536
_HB_MAX_BYTES=1048576
_HB_MAX_DEPTH=3
_HB_CEIL_SECONDS=120
_HB_NL=$'\n'
_HB_TAB=$'\t'

# The word reader. One run reads one level of text and prints framed records, each header line
# beginning "@@HB<TAB>", ending with a mandatory "@@HB<TAB>E". Its input state (assignments, writes,
# attributions, the cd state) arrives in HB_AWK_STATE, so a nested level sees what its enclosing
# level had established. POSIX awk only: no interval expressions, no match() with an array, values
# through ENVIRON rather than -v, single quotes spelled \047.
_HB_PROG='
BEGIN {
  SQ = "\047"; DQ = "\042"; BQ = "\140"; BSL = "\134"; TB = "\t"; NL = "\n"
  META = " " TB NL ";&|()<>"
  MODE = ENVIRON["HB_AWK_MODE"]; if (MODE != "scan") MODE = "exec"
  WANT_TITLE = (index("," ENVIRON["HB_AWK_FIELDS"] ",", ",title,") > 0)
  HOMEV = ENVIRON["HB_AWK_HOME"]
  CWD0 = ENVIRON["HB_AWK_CWD"]
  CDS = "none"; CDP = ""
  # The words that carry no text, by form: _V takes a value, _B takes none.
  NT_EDIT_V = " -R --repo -m --milestone -B --base --type --parent --add-label --remove-label --add-assignee --remove-assignee --add-project --remove-project --add-reviewer --remove-reviewer --add-sub-issue --remove-sub-issue --add-blocked-by --remove-blocked-by --add-blocking --remove-blocking "
  NT_EDIT_B = " --remove-milestone --remove-parent --remove-type "
  NT_CLOSE_V = " -R --repo -r --reason --duplicate-of "; NT_CLOSE_B = " -d --delete-branch "
  NT_REL_V = " -R --repo --target "; NT_REL_B = " --draft --latest --prerelease --verify-tag "
  NT_ITEM_V = " --id --project-id --field --field-id --date --number --iteration-id --single-select-option-id --owner --url --format -q --jq -t --template "; NT_ITEM_B = " --clear "
  # What a command may be made of when it holds a call that posts no text: the characters outside
  # quotes, the redirections, the words where a command can begin, and the first words.
  PLAINC = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_./:,@%+=-"
  NPLAINR = split(">/dev/null 1>/dev/null 2>/dev/null &>/dev/null 2>&1 1>&2 >&2", PLAINR, " ")
  LEAD = " if then elif else while until do ! "
  FIRST = " gh echo cd sleep true false : cat head tail "
  # Only a nested level is handed a state.
  NESTED = (ENVIRON["HB_AWK_STATE"] != "")
  NPOST = 0; ODD = 0
  load_state(ENVIRON["HB_AWK_STATE"])
  TXT = ""; NIN = 0
}
{ if (NIN == 0) TXT = $0; else TXT = TXT NL $0; NIN++ }
END { run(TXT); if (NPOST && (ODD || !plain_text())) emit_post(0); print "@@HB" TB "E" }

function load_state(st,    n, i, a, f, nf) {
  if (st == "") return
  n = split(st, a, NL)
  for (i = 1; i <= n; i++) {
    nf = split(a[i], f, TB)
    if (f[1] == "A" && nf >= 2) { ASG[f[2]] = (nf >= 3 ? f[3] : ""); ASGL[f[2]] = 1 }
    else if (f[1] == "a" && nf >= 2) ASGL[f[2]] = 0
    else if (f[1] == "W" && nf >= 2) WRITTEN[f[2]] = 1
    else if (f[1] == "H" && nf >= 3) HDATTR[f[2]] = f[3]
    else if (f[1] == "C" && nf >= 2) { CDS = f[2]; CDP = (nf >= 3 ? f[3] : "") }
  }
}
function snapshot(    s, k) {
  s = "C" TB CDS TB CDP
  for (k in ASGL) {
    if (ASGL[k] == 1 && index(ASG[k], TB) == 0 && index(ASG[k], NL) == 0) s = s NL "A" TB k TB ASG[k]
    else s = s NL "a" TB k
  }
  for (k in WRITTEN) if (index(k, TB) == 0 && index(k, NL) == 0) s = s NL "W" TB k
  for (k in HDATTR) if (index(k, TB) == 0 && index(k, NL) == 0) s = s NL "H" TB k TB HDATTR[k]
  return s
}
function nlines(s,    t) { t = s; return gsub(NL, "", t) + 1 }
function clean(s) { gsub(/[\t\n]/, " ", s); return s }
function nonblank(s) { return (s ~ /[^ \t\n]/) }
function emit_text(kind, form, s) {
  if (s == "") return
  if (MODE == "scan") kind = "nested"
  print "@@HB" TB "T" TB kind TB form TB nlines(s)
  print s
}
function emit_file(kind, form, p, raw, flag) {
  if (MODE == "scan") kind = "nested"
  if (index(p, TB) || index(p, NL)) { emit_unread("unresolved", form, raw); return }
  print "@@HB" TB "F" TB kind TB form TB flag TB p TB clean(raw)
}
function emit_unread(reason, form, raw) {
  if (MODE == "scan") { emit_form("nested-unread"); return }
  print "@@HB" TB "U" TB reason TB form TB clean(raw)
}
function emit_form(tag) { print "@@HB" TB "R" TB tag }
function emit_post(none) { if (none) NPOST++; print "@@HB" TB "P" TB (none ? 1 : 0) }
function emit_nested(body, nmode,    st) {
  st = snapshot()
  print "@@HB" TB "N" TB nmode TB nlines(body) TB nlines(st)
  print body
  print st
}
function emit_payload(s) { emit_text("heredoc", "heredoc", s) }
function wants_descent(b) { return (index(b, "gh") > 0 || index(b, "<<") > 0) }
function has_gh(v) { return (" " v " ") ~ /[^A-Za-z0-9_.-]gh[ \t\n]+(issue|pr|api|project|release)[ \t\n]/ }
function bn(v) { sub(/.*\//, "", v); return v }

function norm(p,    q) {
  q = p
  while (index(q, "//")) gsub(/\/\/+/, "/", q)
  while (index(q, "/./")) gsub(/\/\.\//, "/", q)
  sub(/\/\.$/, "", q)
  if (length(q) > 1) sub(/\/+$/, "", q)
  while (substr(q, 1, 2) == "./") q = substr(q, 3)
  return q
}
function resolve_path(v,    base) {
  if (v == "") return ""
  if (substr(v, 1, 1) == "/") return norm(v)
  if (CDS == "nonlit") return ""
  base = (CDS == "lit") ? CDP : CWD0
  if (base == "") return norm(v)
  return norm(base "/" v)
}
function unquote_delim(r,    i, c, o) {
  o = ""
  for (i = 1; i <= length(r); i++) { c = substr(r, i, 1); if (c != SQ && c != DQ && c != BSL) o = o c }
  return o
}

# ---- span skippers (return the position of the closing character, 0 when unterminated) ----
function skip_sq(i) { while (i <= SL && substr(S, i, 1) != SQ) i++; return (i <= SL) ? i : 0 }
function skip_bq(i,    c) {
  while (i <= SL) { c = substr(S, i, 1); if (c == BSL) { i += 2; continue } if (c == BQ) return i; i++ }
  return 0
}
function skip_dq(i,    c, e) {
  while (i <= SL) {
    c = substr(S, i, 1)
    if (c == BSL) { i += 2; continue }
    if (c == DQ) return i
    if (c == "$" && substr(S, i + 1, 1) == "(") {
      if (substr(S, i + 2, 1) == "(") e = cap_arith(i + 3); else e = cap_paren(i + 2)
      if (e == 0) return 0
      i = e + 1; continue
    }
    if (c == BQ) { e = skip_bq(i + 1); if (e == 0) return 0; i = e + 1; continue }
    i++
  }
  return 0
}
function cap_arith(i,    c, d) {
  d = 2
  while (i <= SL) { c = substr(S, i, 1); if (c == "(") d++; else if (c == ")") { d--; if (d == 0) return i } i++ }
  return 0
}
function wordstart(i,    c) { if (i <= 1) return 1; c = substr(S, i - 1, 1); return (index(" " TB NL ";&|(", c) > 0) }
function hd_span(i, d, strip,    j, line, t) {
  HS_START = i
  while (i <= SL) {
    j = i; while (j <= SL && substr(S, j, 1) != NL) j++
    line = substr(S, i, j - i); t = line
    if (strip) sub(/^\t+/, "", t)
    if (t == d) { HS_END = (i > HS_START) ? i - 1 : HS_START; HS_NEXT = j + 1; return }
    i = j + 1
  }
  HS_END = SL + 1; HS_NEXT = SL + 1
}
# read a here-document delimiter word starting at i (blanks allowed first); sets DL_WORD, returns the next position
function read_delim(i,    c, st, e) {
  while (i <= SL && (substr(S, i, 1) == " " || substr(S, i, 1) == TB)) i++
  st = i
  while (i <= SL) {
    c = substr(S, i, 1)
    if (index(META, c)) break
    if (c == SQ) { e = skip_sq(i + 1); if (e == 0) { i = SL + 1; break } i = e + 1; continue }
    if (c == DQ) { e = skip_dq(i + 1); if (e == 0) { i = SL + 1; break } i = e + 1; continue }
    if (c == BSL) { i += 2; continue }
    i++
  }
  DL_WORD = unquote_delim(substr(S, st, i - st))
  return i
}
# matching close of a $( ... ) body that starts at i; here-documents inside are skipped whole
function cap_paren(i,    c, d, e, pend, np, k, ds, dd) {
  d = 1; np = 0
  while (i <= SL) {
    c = substr(S, i, 1)
    if (c == BSL) { i += 2; continue }
    if (c == SQ) { e = skip_sq(i + 1); if (e == 0) return 0; i = e + 1; continue }
    if (c == DQ) { e = skip_dq(i + 1); if (e == 0) return 0; i = e + 1; continue }
    if (c == BQ) { e = skip_bq(i + 1); if (e == 0) return 0; i = e + 1; continue }
    if (c == "#" && wordstart(i)) { while (i <= SL && substr(S, i, 1) != NL) i++; continue }
    if (c == "<" && substr(S, i + 1, 1) == "<" && substr(S, i + 2, 1) != "<") {
      i += 2; ds = 0
      if (substr(S, i, 1) == "-") { ds = 1; i++ }
      i = read_delim(i); np++; pend[np] = DL_WORD; dd[np] = ds
      continue
    }
    if (c == NL) {
      i++
      for (k = 1; k <= np; k++) { hd_span(i, pend[k], dd[k]); i = HS_NEXT }
      np = 0
      continue
    }
    if (c == "(") { d++; i++; continue }
    if (c == ")") { d--; if (d == 0) return i; i++; continue }
    i++
  }
  return 0
}
function find_brace(i,    c, d, e) {
  d = 1
  while (i <= SL) {
    c = substr(S, i, 1)
    if (c == BSL) { i += 2; continue }
    if (c == SQ) { e = skip_sq(i + 1); if (e == 0) return 0; i = e + 1; continue }
    if (c == DQ) { e = skip_dq(i + 1); if (e == 0) return 0; i = e + 1; continue }
    if (c == "{") d++
    else if (c == "}") { d--; if (d == 0) return i }
    i++
  }
  return 0
}

# ---- a single plain word (the operand of $(cat P) or $(< P)): literal, quoted, $NAME, ${NAME}, ~ ----
function sw_var(nm) { if ((nm in ASGL) && ASGL[nm] == 1) SW_v = SW_v ASG[nm]; else SW_r = 0 }
function simple_word(w,    i, n, c, e, nm) {
  SW_v = ""; SW_r = 1; n = length(w); i = 1
  if (n == 0) return 0
  if (substr(w, 1, 1) == "~" && (n == 1 || substr(w, 2, 1) == "/")) { if (HOMEV == "") SW_r = 0; else SW_v = HOMEV; i = 2 }
  while (i <= n) {
    c = substr(w, i, 1)
    if (index(META, c)) return 0
    if (c == BQ) return 0
    if (c == BSL) { SW_v = SW_v substr(w, i + 1, 1); i += 2; continue }
    if (c == SQ) {
      e = i + 1; while (e <= n && substr(w, e, 1) != SQ) e++
      if (e > n) return 0
      SW_v = SW_v substr(w, i + 1, e - i - 1); i = e + 1; continue
    }
    if (c == "$") {
      if (substr(w, i + 1, 1) == "{") {
        e = index(substr(w, i + 2), "}"); if (e == 0) return 0
        nm = substr(w, i + 2, e - 1)
        if (nm !~ /^[A-Za-z_][A-Za-z0-9_]*$/) return 0
        sw_var(nm); i = i + 2 + e; continue
      }
      if (match(substr(w, i + 1), /^[A-Za-z_][A-Za-z0-9_]*/)) { sw_var(substr(w, i + 1, RLENGTH)); i = i + 1 + RLENGTH; continue }
      return 0
    }
    if (c == DQ) {
      i++
      while (i <= n && substr(w, i, 1) != DQ) {
        c = substr(w, i, 1)
        if (c == BQ) return 0
        if (c == BSL) { c = substr(w, i + 1, 1); if (c == "$" || c == DQ || c == BSL || c == BQ) { SW_v = SW_v c; i += 2; continue } SW_v = SW_v BSL; i++; continue }
        if (c == "$") {
          if (substr(w, i + 1, 1) == "{") {
            e = index(substr(w, i + 2), "}"); if (e == 0) return 0
            nm = substr(w, i + 2, e - 1)
            if (nm !~ /^[A-Za-z_][A-Za-z0-9_]*$/) return 0
            sw_var(nm); i = i + 2 + e; continue
          }
          if (match(substr(w, i + 1), /^[A-Za-z_][A-Za-z0-9_]*/)) { sw_var(substr(w, i + 1, RLENGTH)); i = i + 1 + RLENGTH; continue }
          return 0
        }
        SW_v = SW_v c; i++
      }
      if (i > n) return 0
      i++; continue
    }
    SW_v = SW_v c; i++
  }
  return 1
}
# ---- is a substitution body a read of one file or of one here-document? ----
function cat_form(b,    t, rest, d, q, j, strip, n, k, line, tt, pay, done, rlen) {
  CF_kind = ""; CF_path = ""; CF_r = 0; CF_payload = ""
  t = b; sub(/^[ \t\n]+/, "", t); sub(/[ \t\n]+$/, "", t)
  if (match(t, /^((\/usr)?\/bin\/)?cat[ \t]+<</)) {
    rest = substr(t, RLENGTH + 1); strip = 0
    if (substr(rest, 1, 1) == "-") { strip = 1; rest = substr(rest, 2) }
    sub(/^[ \t]+/, "", rest)
    q = substr(rest, 1, 1)
    if (q == SQ || q == DQ) {
      j = index(substr(rest, 2), q); if (j == 0) return
      d = substr(rest, 2, j - 1); rest = substr(rest, j + 2)
    } else {
      if (!match(rest, /^[^ \t\n;&|()<>]+/)) return
      d = unquote_delim(substr(rest, 1, RLENGTH)); rest = substr(rest, RLENGTH + 1)
    }
    sub(/^[ \t]+/, "", rest)
    if (substr(rest, 1, 1) != NL) return
    rest = substr(rest, 2)
    n = split(rest, CFL, NL); pay = ""; done = 0
    for (k = 1; k <= n; k++) {
      line = CFL[k]; tt = line
      if (strip) sub(/^\t+/, "", tt)
      if (!done && tt == d) { done = k; continue }
      if (done) { if (nonblank(line)) return; continue }
      pay = (k == 1) ? line : pay NL line
    }
    if (!done) return
    CF_kind = "hd"; CF_payload = pay; return
  }
  if (match(t, /^((\/usr)?\/bin\/)?cat[ \t]+/)) {
    if (simple_word(substr(t, RLENGTH + 1))) { CF_kind = "file"; CF_path = SW_v; CF_r = SW_r }
    return
  }
  if (substr(t, 1, 1) == "<") {
    rest = substr(t, 2); sub(/^[ \t]+/, "", rest)
    if (simple_word(rest)) { CF_kind = "file"; CF_path = SW_v; CF_r = SW_r }
  }
}

# ---- the word lexer ----
function flush(seg) { if (P > seg) W_v = W_v substr(S, seg, P - seg) }
function wvar(nm) { if ((nm in ASGL) && ASGL[nm] == 1) W_v = W_v ASG[nm]; else W_r = 0 }
function subst(body) {
  cat_form(body)
  if (CF_kind == "file") { if (CF_r && CF_path != "") { W_catn++; W_cat[W_catn] = CF_path } else W_u = 1; return }
  if (CF_kind == "hd") { emit_payload(CF_payload); W_hdn++; return }
  W_u = 1
  if (wants_descent(body)) emit_nested(body, MODE)
}
function param(inner,    nm, op, w) {
  if (inner ~ /^[A-Za-z_][A-Za-z0-9_]*$/) { wvar(inner); return }
  if (match(inner, /^[A-Za-z_][A-Za-z0-9_]*:?-/)) {
    nm = inner; sub(/:?-.*/, "", nm)
    op = substr(inner, length(nm) + 1, RLENGTH - length(nm))
    w = substr(inner, RLENGTH + 1)
    if (!((nm in ASGL) && ASGL[nm] == 1)) { W_r = 0; return }
    if (op == ":-" && ASG[nm] == "") { if (w ~ /[$`\\"]/ || index(w, SQ)) W_r = 0; else W_v = W_v w; return }
    W_v = W_v ASG[nm]; return
  }
  W_r = 0
}
function lex_dollar(inq,    c, e, body, nm) {
  c = substr(S, P + 1, 1)
  if (c == "(") {
    if (substr(S, P + 2, 1) == "(") { e = cap_arith(P + 3); if (e == 0) { LEXFAIL = 1; P = SL + 1; return } W_r = 0; P = e + 1; return }
    e = cap_paren(P + 2); if (e == 0) { LEXFAIL = 1; P = SL + 1; return }
    body = substr(S, P + 2, e - P - 2); P = e + 1
    subst(body); return
  }
  if (c == "{") {
    e = find_brace(P + 2); if (e == 0) { LEXFAIL = 1; P = SL + 1; return }
    body = substr(S, P + 2, e - P - 2); P = e + 1
    param(body); return
  }
  if (c ~ /[A-Za-z_]/) {
    match(substr(S, P + 1, 256), /^[A-Za-z_][A-Za-z0-9_]*/)
    nm = substr(S, P + 1, RLENGTH); P = P + 1 + RLENGTH
    wvar(nm); return
  }
  if (!inq && c == SQ) {
    W_q = 1; P += 2
    while (P <= SL && substr(S, P, 1) != SQ) {
      if (substr(S, P, 1) == BSL) {
        c = substr(S, P + 1, 1)
        if (c == "n") W_v = W_v NL; else if (c == "t") W_v = W_v TB; else W_v = W_v c
        P += 2; continue
      }
      W_v = W_v substr(S, P, 1); P++
    }
    if (P > SL) { LEXFAIL = 1; return }
    P++; return
  }
  if (!inq && c == DQ) { P++; return }
  if (c != "" && index("0123456789@*#?$!-", c)) { W_r = 0; P += 2; return }
  W_v = W_v "$"; P++
}
function lex_backtick(    e, body) {
  e = skip_bq(P + 1); if (e == 0) { LEXFAIL = 1; P = SL + 1; return }
  body = substr(S, P + 1, e - P - 1); P = e + 1
  gsub(/\\\$/, "$", body); gsub(/\\`/, "`", body); gsub(/\\\\/, "\\", body)
  subst(body)
}
function lex_dq(    seg, c, n) {
  seg = P
  while (P <= SL) {
    c = substr(S, P, 1)
    if (c == DQ) { flush(seg); P++; return }
    if (c == BSL) {
      n = substr(S, P + 1, 1)
      if (n == "$" || n == BQ || n == DQ || n == BSL) { flush(seg); W_v = W_v n; P += 2; seg = P; continue }
      if (n == NL) { flush(seg); P += 2; seg = P; continue }
      P++; continue
    }
    if (c == "$") { flush(seg); lex_dollar(1); seg = P; continue }
    if (c == BQ) { flush(seg); lex_backtick(); seg = P; continue }
    P++
  }
  LEXFAIL = 1
}
function lex_tilde(    e) {
  P++
  if (P > SL || substr(S, P, 1) == "/" || index(META, substr(S, P, 1))) { if (HOMEV == "") W_r = 0; else W_v = W_v HOMEV; return }
  while (P <= SL && substr(S, P, 1) != "/" && !index(META, substr(S, P, 1))) P++
  W_r = 0
}
# W_at: where the word starts.
function lex_word(    start, c, seg, e, aeq) {
  start = P; W_v = ""; W_r = 1; W_u = 0; W_q = 0; W_catn = 0; W_hdn = 0; W_asg = 0; W_at = P
  aeq = 0
  if (match(substr(S, P, 256), /^[A-Za-z_][A-Za-z0-9_]*=/)) { W_asg = RLENGTH; aeq = P + RLENGTH }
  if (substr(S, P, 1) == "~") lex_tilde()
  seg = P
  while (P <= SL) {
    c = substr(S, P, 1)
    if (index(META, c)) break
    if (P == aeq && c == "~") { flush(seg); lex_tilde(); seg = P; continue }
    if (c == BSL) {
      flush(seg); P++
      if (P <= SL) { if (substr(S, P, 1) != NL) W_v = W_v substr(S, P, 1); P++ }
      seg = P; continue
    }
    if (c == SQ) {
      flush(seg); W_q = 1
      e = skip_sq(P + 1); if (e == 0) { LEXFAIL = 1; P = SL + 1; return }
      W_v = W_v substr(S, P + 1, e - P - 1); P = e + 1; seg = P; continue
    }
    if (c == DQ) { flush(seg); W_q = 1; P++; lex_dq(); if (LEXFAIL) { P = SL + 1; return } seg = P; continue }
    if (c == "$") { flush(seg); lex_dollar(0); if (LEXFAIL) return; seg = P; continue }
    if (c == BQ) { flush(seg); lex_backtick(); if (LEXFAIL) return; seg = P; continue }
    P++
  }
  flush(seg)
  W_raw = substr(S, start, P - start)
}

# ---- the current simple command ----
function reset_cmd() { NW = 0; NRD = 0; CMD_HD = 0; PEND_OP = ""; CMDSEQ++ }
function store_word(    i) {
  if (PEND_OP != "") {
    if (PEND_OP == "<<") { PH_N++; PH_D[PH_N] = unquote_delim(W_raw); PH_S[PH_N] = HD_STRIP; PH_O[PH_N] = CMDSEQ; CMD_HD++ }
    else {
      NRD++; RD_op[NRD] = PEND_OP; RD_v[NRD] = W_v; RD_r[NRD] = W_r; RD_u[NRD] = W_u; RD_raw[NRD] = W_raw
      RD_x[NRD] = (W_catn > 0 || W_hdn > 0)
    }
    PEND_OP = ""; return
  }
  if (W_raw ~ /^[0-9]+$/ && (substr(S, P, 1) == "<" || substr(S, P, 1) == ">")) return
  NW++; CW_v[NW] = W_v; CW_r[NW] = W_r; CW_u[NW] = W_u; CW_q[NW] = W_q; CW_raw[NW] = W_raw
  CW_asg[NW] = W_asg; CW_hdn[NW] = W_hdn; CW_catn[NW] = W_catn; CW_at[NW] = W_at; CW_nrd[NW] = NRD
  for (i = 1; i <= W_catn; i++) CW_cat[NW, i] = W_cat[i]
}
function set_redir(op) { PEND_OP = op }
function plain(k) { return (CW_r[k] && !CW_u[k] && CW_catn[k] == 0 && CW_hdn[k] == 0) }
function rplain(k) { return (RD_r[k] && !RD_u[k] && !RD_x[k]) }
function is_reserved(v) { return (v == "if" || v == "then" || v == "else" || v == "elif" || v == "do" || v == "while" || v == "until" || v == "!" || v == "{" || v == "time") }
function mark_nonlit(nm) { if (nm ~ /^[A-Za-z_][A-Za-z0-9_]*$/) { ASGL[nm] = 0; if (GDEPTH > 0) GRP_ASG[GDEPTH] = GRP_ASG[GDEPTH] " " nm } }
function set_asg(k,    eq, nm) {
  eq = CW_asg[k]; nm = substr(CW_raw[k], 1, eq - 1)
  if (plain(k)) { ASG[nm] = substr(CW_v[k], eq + 1); ASGL[nm] = 1 } else ASGL[nm] = 0
  if (GDEPTH > 0) GRP_ASG[GDEPTH] = GRP_ASG[GDEPTH] " " nm
}
function close_group(    n, a, i) {
  if (GDEPTH <= 0) return
  n = split(GRP_ASG[GDEPTH], a, " ")
  for (i = 1; i <= n; i++) if (a[i] != "") ASGL[a[i]] = 0
  if (GRP_CD[GDEPTH]) CDS = "nonlit"
  GDEPTH--
}
function do_cd(c, cw,    k, t, v) {
  if (GDEPTH > 0) GRP_CD[GDEPTH] = 1
  if (cw == "popd") { CDS = "nonlit"; return }
  t = 0
  for (k = c + 1; k <= NW; k++) { if (CW_v[k] == "-" || substr(CW_v[k], 1, 1) != "-" || CW_q[k]) { t = k; break } }
  if (t == 0) { if (HOMEV != "") { CDS = "lit"; CDP = norm(HOMEV) } else CDS = "nonlit"; return }
  if (!plain(t) || CW_v[t] == "-" || CW_v[t] == "") { CDS = "nonlit"; return }
  v = CW_v[t]
  if (substr(v, 1, 1) == "/") { CDS = "lit"; CDP = norm(v); return }
  if (CDS == "nonlit") return
  if (CDS == "lit") { CDP = norm(CDP "/" v); return }
  if (CWD0 == "") { CDS = "nonlit"; return }
  CDS = "lit"; CDP = norm(CWD0 "/" v)
}
function add_written(p) { if (p != "") { WRITTEN[p] = 1; if (p in HDATTR) delete HDATTR[p] } }
function add_attr(p, mode) { if (p != "") { HDATTR[p] = mode; WRITTEN[p] = 1 } }

# ---- a call that posts no text ----
# plain_text: the whole text of the level, from its first character to its last, is made only of the
# pieces named here: a blank; a separator with a word before it; a redirection that stands as a word
# by itself; and a word, made of plain characters, single quotes and what plain_dq takes. It reads the
# text once. The first character that fits no piece gives 0.
function plain_text(    i, c, d, e, sp, had) {
  i = 1; sp = 0; had = 0
  while (i <= SL) {
    c = substr(S, i, 1); d = substr(S, i + 1, 1)
    if (c == " " || c == TB) { i++; sp = 1; continue }
    if (c == NL) { i++; sp = 0; had = 0; continue }
    if (c == BSL) { if (!sp || d != NL) return 0; i += 2; continue }
    if (sp) { e = plain_redir(i); if (e) { i = e; sp = 0; continue } }
    if (c == ";" || c == "&" || c == "|") {
      if (!had) return 0
      sp = 0; had = 0
      if (c != ";" && c == d) { i += 2; continue }
      if (c == "&" && d == "!") return 0
      i++; continue
    }
    if (c == "=") return 0
    if (c == "!") { if (d != "" && d != " " && d != TB && d != NL) return 0; i++; sp = 0; had = 1; continue }
    for (; i <= SL; i++) {
      c = substr(S, i, 1)
      if (index(" " TB NL ";&|", c)) break
      if (index(PLAINC, c)) continue
      if (c == SQ) i = skip_sq(i + 1); else if (c == DQ) i = plain_dq(i + 1); else return 0
      if (!i) return 0
    }
    sp = 0; had = 1
  }
  return 1
}
# plain_redir: the position after the redirection that starts at i, when it is one of PLAINR and a
# word by itself; else 0.
function plain_redir(i,    k, n) {
  for (k = 1; k <= NPLAINR; k++) {
    n = length(PLAINR[k])
    if (substr(S, i, n) != PLAINR[k]) continue
    if (i + n > SL || index(" " TB NL ";&|", substr(S, i + n, 1))) return i + n
  }
  return 0
}
# plain_dq: the position of the closing double quote, from i inside it, when the quotes hold only
# ordinary characters, a backslash before one of $ ` " \, $NAME, ${NAME}, a numbered parameter, $* and
# what plain_sub takes, each of these followed by a character that cannot belong to it; else 0.
function plain_dq(i,    c, d) {
  while (i <= SL) {
    c = substr(S, i, 1); d = substr(S, i + 1, 1)
    if (c == DQ) return i
    if (c == BSL) { if (d != "$" && d != BQ && d != DQ && d != BSL) return 0; i += 2; continue }
    if (c != "$" && c != BQ) { i++; continue }
    if (c == BQ) i = plain_sub(i + 1, BQ)
    else if (d == "(") i = plain_sub(i + 2, ")")
    else if (match(substr(S, i, 256), /^\$([A-Za-z_][A-Za-z0-9_]*|[0-9]+|\*|\{([A-Za-z_][A-Za-z0-9_]*|[0-9]+)\})/) && RLENGTH < 256) i += RLENGTH
    else return 0
    if (!i || substr(S, i, 1) !~ /[ -Z\]-~]/) return 0
  }
  return 0
}
# plain_sub: the position after fin, the closing mark of a command substitution, from i inside it,
# when it holds only plain words and blanks, and not the word case; else 0. So the first closing mark
# is its end.
function plain_sub(i, fin,    c, w) {
  for (w = i; i <= SL; i++) {
    c = substr(S, i, 1)
    if (c == fin || c == " " || c == TB) {
      if (substr(S, w, i - w) == "case") return 0
      if (c == fin) return i + 1
      w = i + 1
    } else if (!index(PLAINC, c) || (c == "=" && i == w)) return 0
  }
  return 0
}
# known: the current command is one that cannot change what a word of another command means. Where a
# command can begin, the words of LEAD may stand. Behind them stands a word of FIRST, or an assignment
# by itself, or fi or done by itself, or nothing.
function known(    k) {
  for (k = 1; k <= NW && index(LEAD, " " CW_raw[k] " "); k++) ;
  if (k > NW) return (NW > 0 && NRD == 0)
  if (CW_nrd[k] > 0) return 0
  if (CW_asg[k] > 0) { while (k <= NW) if (CW_asg[k++] == 0) return 0; return (NRD == 0) }
  if (CW_raw[k] == "fi" || CW_raw[k] == "done") return (NW == 1)
  return (index(FIRST, " " CW_raw[k] " ") > 0)
}
# bare: the command words from word g stand plainly on one line, as a pattern over the raw text
# sees them.
function bare(g) {
  return (substr(S, CW_at[g], 256) ~ /^([^ \t\n]*\/)?gh[ \t]+(issue|pr|project|release)[ \t]+(edit|close|reopen|item-edit)/)
}
# no_text: 0 when the words from j on cannot be classed; 1 when they carry no text and hold nothing
# but a repository flag; 2 when they carry no text and hold at least one listed change. The name of a
# flag and a word of its own hold no expansion. That a value is one word is what plain_text shows.
function no_text(j, vals, bools,    v, eq, f) {
  for (f = 1; j <= NW; j++) {
    v = CW_v[j]; eq = (substr(v, 1, 1) == "-") ? index(CW_raw[j], "=") : 0
    if (substr(CW_raw[j], 1, eq ? eq : length(CW_raw[j])) ~ /[$\140]/) return 0
    if (substr(v, 1, 1) != "-") { if (v == "") return 0; continue }
    if (CW_raw[j] !~ /^[\042\047]?-/) return 0
    if (eq) v = substr(v, 1, index(v, "=") - 1)
    if (v != "-R" && v != "--repo") f = 2
    if (index(bools, " " v " ")) continue
    if (!index(vals, " " v " ")) return 0
    if (eq) { if (substr(v, 1, 2) != "--") return 0; continue }
    if (++j > NW) return 0
  }
  return f
}

function finish_cmd(sep,    c, k, cw, cb, nf, hdsrc, teeapp, p, op, g, fam, sub1, thiscathd, own) {
  PEND_OP = ""
  PIPED = (LAST_SEP == "|")
  if (NW == 0 && NRD == 0 && CMD_HD == 0) {
    if (sep != "|") PREV_CAT_HD = 0
    LAST_SEP = sep; return
  }
  if (!NESTED && !known()) ODD = 1
  for (k = 1; k <= NW; k++) if (CW_q[k] && has_gh(CW_v[k])) { emit_nested(CW_v[k], "scan"); emit_post(0) }
  c = 1
  while (c <= NW && (CW_asg[c] > 0 || (!CW_q[c] && is_reserved(CW_v[c])))) c++
  cw = (c <= NW) ? CW_v[c] : ""; cb = bn(cw)
  if ((cw == "for" || cw == "select") && c + 1 <= NW) mark_nonlit(CW_v[c + 1])
  # a cat stage with no file operand and its own here-document puts that payload on stdout
  thiscathd = 0
  if (cb == "cat" && CMD_HD > 0) {
    nf = 0
    for (k = c + 1; k <= NW; k++) { if (CW_v[k] == "-") continue; if (!CW_q[k] && substr(CW_v[k], 1, 1) == "-") continue; nf++ }
    for (k = 1; k <= NRD; k++) if (RD_op[k] == "<" || RD_op[k] == "<<<") nf++
    if (nf == 0) thiscathd = 1
  }
  # where this command writes, and whether a here-document payload is what it writes
  hdsrc = ((cb == "cat" && thiscathd) || (cb == "tee" && (CMD_HD > 0 || (PIPED && PREV_CAT_HD))))
  for (k = 1; k <= NRD; k++) {
    op = RD_op[k]
    if (op == ">" || op == ">>" || op == ">|" || op == "&>" || op == "&>>" || (op == ">&" && RD_v[k] !~ /^([0-9]+|-)$/)) {
      if (!rplain(k)) continue
      p = resolve_path(RD_v[k])
      if (hdsrc) add_attr(p, (op ~ />>/) ? "append" : "trunc"); else add_written(p)
    }
  }
  if (cb == "tee") {
    teeapp = 0
    for (k = c + 1; k <= NW; k++) if (!CW_q[k] && CW_v[k] ~ /^-[a-z]*a/) teeapp = 1
    for (k = c + 1; k <= NW; k++) {
      if (!CW_q[k] && substr(CW_v[k], 1, 1) == "-") continue
      if (!plain(k)) continue
      p = resolve_path(CW_v[k])
      if (hdsrc) add_attr(p, teeapp ? "append" : "trunc"); else add_written(p)
    }
    if (hdsrc) thiscathd = 1
  }
  # the gh invocation, wherever it sits in the segment. emit_post says whether the call was shown to
  # post no text. That takes a call of the top level where a command can begin (g == c); known and
  # plain_text judge what stands in front of it and the rest of the text.
  for (g = 1; g < NW; g++) {
    if (CW_q[g] || !plain(g)) continue
    if (CW_v[g] != "gh" && CW_v[g] !~ /\/gh$/) continue
    fam = CW_v[g + 1]; sub1 = (g + 2 <= NW) ? CW_v[g + 2] : ""
    own = (!NESTED && g == c && bare(g))
    if ((fam == "issue" || fam == "pr") && (sub1 == "create" || sub1 == "new" || sub1 == "edit" || sub1 == "comment" || sub1 == "close" || sub1 == "reopen")) {
      emit_post(own && ((sub1 == "edit" && no_text(g + 3, NT_EDIT_V, NT_EDIT_B) == 2) || ((sub1 == "close" || sub1 == "reopen") && no_text(g + 3, NT_CLOSE_V, NT_CLOSE_B) > 0)))
      parse_issue(g + 3, sub1); break
    }
    if (fam == "api") { emit_post(0); parse_api(g + 2); break }
    if (fam == "project" && (sub1 == "item-create" || sub1 == "item-add" || sub1 == "item-edit")) {
      emit_post(own && sub1 == "item-edit" && no_text(g + 3, NT_ITEM_V, NT_ITEM_B) == 2)
      parse_project(g + 3); break
    }
    if (fam == "release" && (sub1 == "create" || sub1 == "new" || sub1 == "edit")) {
      emit_post(own && sub1 == "edit" && no_text(g + 3, NT_REL_V, NT_REL_B) == 2)
      parse_release(g + 3); break
    }
  }
  if (cb == "cd" || cb == "pushd" || cb == "popd") do_cd(c, cb)
  if (c > NW) { for (k = 1; k <= NW; k++) if (CW_asg[k] > 0) set_asg(k) }
  else if (cb == "export" || cb == "readonly" || cb == "declare" || cb == "typeset" || cb == "local") {
    for (k = c + 1; k <= NW; k++) if (CW_asg[k] > 0) set_asg(k)
  } else if (cb == "read" || cb == "unset" || cb == "mapfile" || cb == "readarray") {
    for (k = c + 1; k <= NW; k++) if (substr(CW_v[k], 1, 1) != "-") mark_nonlit(CW_v[k])
  }
  if (sep == "|") {
    PREV_CAT_HD = thiscathd; PREV_CAT_SEQ = CMDSEQ
  } else PREV_CAT_HD = 0
  LAST_SEP = sep
  reset_cmd()
}

# ---- operands ----
function op_path(v, kind, form, raw,    p) {
  p = resolve_path(v)
  if (p == "") { emit_unread("unresolved", form, raw); return }
  if (p in HDATTR) { if (HDATTR[p] == "append") emit_file(kind, form, p, raw, "append"); else emit_form("attributed"); return }
  if (p in WRITTEN) { emit_unread("written-in-command", form, raw); return }
  emit_file(kind, form, p, raw, "read")
}
function op_stdin(kind, form, raw,    k) {
  if (CMD_HD > 0) { if (kind == "input") HD_INPUT[CMDSEQ] = 1; emit_form("stdin-heredoc"); return }
  for (k = 1; k <= NRD; k++) if (RD_op[k] == "<<<") {
    if (!rplain(k)) { emit_unread("stdin", form, raw); return }
    emit_text((kind == "input" || kind == "title") ? kind : "inline", "herestring", RD_v[k]); return
  }
  for (k = 1; k <= NRD; k++) if (RD_op[k] == "<") {
    if (!rplain(k)) { emit_unread("unresolved", form, raw); return }
    op_path(RD_v[k], kind, form, RD_raw[k]); return
  }
  if (PIPED) {
    if (PREV_CAT_HD) { if (kind == "input") HD_INPUT[PREV_CAT_SEQ] = 1; emit_form("stdin-heredoc"); return }
  }
  emit_unread("stdin", form, raw)
}
function op_file(k, off, kind, form,    v) {
  if (k > NW) return
  if (!plain(k)) { emit_unread("unresolved", form, CW_raw[k]); return }
  v = substr(CW_v[k], off)
  if (v == "-") { op_stdin(kind, form, CW_raw[k]); return }
  if (v == "") { emit_unread("unresolved", form, CW_raw[k]); return }
  op_path(v, kind, form, CW_raw[k])
}
function op_inline(k, off, kind, form,    v, i) {
  if (k > NW) return
  for (i = 1; i <= CW_catn[k]; i++) op_path(CW_cat[k, i], (kind == "title") ? kind : "operand-file", (kind == "title") ? kind : "cat-subst", CW_raw[k])
  v = substr(CW_v[k], off)
  if (CW_u[k]) { if (nonblank(v)) emit_text(kind, form, v); emit_unread("unresolved", form, CW_raw[k]); return }
  if (CW_r[k]) { if (v != "") emit_text(kind, form, v); return }
  if (nonblank(v) || CW_catn[k] > 0 || CW_hdn[k] > 0) { emit_text(kind, form, v); emit_form("inline-residual"); return }
  emit_unread("unresolved", form, CW_raw[k])
}
function field_body(k, off) { return (substr(CW_v[k], off, 6) == "body=@") }
function api_field(k, off, typed,    s, eq, key, vo) {
  if (k > NW) return
  s = substr(CW_v[k], off); eq = index(s, "=")
  if (eq == 0) return
  key = substr(s, 1, eq - 1)
  if (!(key == "body" || (key == "title" && WANT_TITLE))) return
  vo = off + eq
  if (typed && substr(CW_v[k], vo, 1) == "@") { op_file(k, vo + 1, (key == "title") ? key : "operand-file", (key == "title") ? key : "field-file"); return }
  if (key == "title") op_inline(k, vo, "title", "title"); else op_inline(k, vo, "inline", "field-body")
}
function pre(v, p) { return (substr(v, 1, length(p)) == p) }
function short_attached(v, f) { return (substr(v, 1, 2) == f && length(v) > 2) }
# unbundle: -dc TEXT is -d and -c TEXT. SET lists the one-letter flags that take no value.
function unbundle(j, set) { while (CW_v[j] ~ /^-[a-z][A-Za-z]/ && index(set, substr(CW_v[j], 2, 1))) CW_v[j] = "-" substr(CW_v[j], 3) }
function parse_issue(j, sub1,    v) {
  for (; j <= NW; j++) {
    unbundle(j, "defw"); v = CW_v[j]
    if (v == "--" && !CW_q[j]) break
    if (sub1 == "close" || sub1 == "reopen") {
      if (v == "-c" || v == "--comment") { op_inline(j + 1, 1, "inline", "comment"); j++; continue }
      if (pre(v, "--comment=")) { op_inline(j, 11, "inline", "comment"); continue }
      if (short_attached(v, "-c")) { op_inline(j, 3, "inline", "comment"); continue }
      if (v == "--duplicate-of") { j++; continue }
    }
    if (v == "-b" || v == "--body") { op_inline(j + 1, 1, "inline", "body"); j++; continue }
    if (pre(v, "--body=")) { op_inline(j, 8, "inline", "body"); continue }
    if (v == "-F" || v == "--body-file" || v == "--field") {
      if (j + 1 <= NW && field_body(j + 1, 1)) op_file(j + 1, 7, "operand-file", "field-file")
      else if (v != "--field") op_file(j + 1, 1, "operand-file", "body-file")
      j++; continue
    }
    if (pre(v, "--body-file=")) { op_file(j, 13, "operand-file", "body-file"); continue }
    if (short_attached(v, "-F")) { if (field_body(j, 3)) op_file(j, 9, "operand-file", "field-file"); else op_file(j, 3, "operand-file", "body-file"); continue }
    if (short_attached(v, "-b")) { op_inline(j, 3, "inline", "body"); continue }
    if (v == "-t" || v == "--title") { if (WANT_TITLE) op_inline(j + 1, 1, "title", "title"); j++; continue }
    if (pre(v, "--title=")) { if (WANT_TITLE) op_inline(j, 9, "title", "title"); continue }
    if (short_attached(v, "-t")) { if (WANT_TITLE) op_inline(j, 3, "title", "title"); continue }
    if (v == "-R" || v == "--repo" || v == "-a" || v == "--assignee" || v == "-l" || v == "--label" || v == "-m" || v == "--milestone" || v == "-p" || v == "--project" || v == "-B" || v == "--base" || v == "-H" || v == "--head" || v == "-T" || v == "--template" || v == "--recover" || v == "-r" || v == "--reviewer" || v == "--add-label" || v == "--remove-label" || v == "--add-assignee" || v == "--remove-assignee" || v == "--add-project" || v == "--remove-project" || v == "--add-reviewer" || v == "--remove-reviewer" || v == "--type") { j++; continue }
  }
}
function parse_api(j,    v) {
  for (; j <= NW; j++) {
    v = CW_v[j]
    if (v == "--" && !CW_q[j]) break
    if (v == "-f" || v == "--raw-field") { api_field(j + 1, 1, 0); j++; continue }
    if (pre(v, "--raw-field=")) { api_field(j, 13, 0); continue }
    if (short_attached(v, "-f")) { api_field(j, 3, 0); continue }
    if (v == "-F" || v == "--field") { api_field(j + 1, 1, 1); j++; continue }
    if (pre(v, "--field=")) { api_field(j, 9, 1); continue }
    if (short_attached(v, "-F")) { api_field(j, 3, 1); continue }
    if (v == "--input") { op_file(j + 1, 1, "input", "input"); j++; continue }
    if (pre(v, "--input=")) { op_file(j, 9, "input", "input"); continue }
    if (v == "-H" || v == "--header" || v == "-X" || v == "--method" || v == "-q" || v == "--jq" || v == "-t" || v == "--template" || v == "--hostname" || v == "-p" || v == "--preview" || v == "--cache") { j++; continue }
  }
}
function parse_project(j,    v) {
  for (; j <= NW; j++) {
    v = CW_v[j]
    if (v == "--" && !CW_q[j]) break
    if (v == "--body") { op_inline(j + 1, 1, "inline", "body"); j++; continue }
    if (pre(v, "--body=")) { op_inline(j, 8, "inline", "body"); continue }
    if (v == "--text" || v == "--value") { op_inline(j + 1, 1, "inline", "field-text"); j++; continue }
    if (pre(v, "--text=")) { op_inline(j, 8, "inline", "field-text"); continue }
    if (pre(v, "--value=")) { op_inline(j, 9, "inline", "field-text"); continue }
    if (v == "--title") { if (WANT_TITLE) op_inline(j + 1, 1, "title", "title"); j++; continue }
    if (pre(v, "--title=")) { if (WANT_TITLE) op_inline(j, 9, "title", "title"); continue }
    if (v == "-F" || v == "--field") { if (j + 1 <= NW && field_body(j + 1, 1)) op_file(j + 1, 7, "operand-file", "field-file"); j++; continue }
    if (v == "--owner" || v == "--project-id" || v == "--url" || v == "--format" || v == "-q" || v == "--jq" || v == "-t" || v == "--template" || v == "--id" || v == "--field-id" || v == "--date" || v == "--number" || v == "--iteration-id" || v == "--single-select-option-id") { j++; continue }
  }
}
# parse_release is its own function: -p takes a value for issue|pr create and none for a release, so
# one shared list of flags to skip could not serve both.
function parse_release(j,    v) {
  for (; j <= NW; j++) {
    unbundle(j, "dp"); v = CW_v[j]
    if (v == "--" && !CW_q[j]) break
    if (v == "-n" || v == "--notes") { op_inline(j + 1, 1, "inline", "notes"); j++; continue }
    if (pre(v, "--notes=")) { op_inline(j, 9, "inline", "notes"); continue }
    if (short_attached(v, "-n")) { op_inline(j, 3, "inline", "notes"); continue }
    if (v == "-F" || v == "--notes-file") { op_file(j + 1, 1, "operand-file", "notes-file"); j++; continue }
    if (pre(v, "--notes-file=")) { op_file(j, 14, "operand-file", "notes-file"); continue }
    if (short_attached(v, "-F")) { op_file(j, 3, "operand-file", "notes-file"); continue }
    if (v == "-t" || v == "--title") { if (WANT_TITLE) op_inline(j + 1, 1, "title", "title"); j++; continue }
    if (pre(v, "--title=")) { if (WANT_TITLE) op_inline(j, 9, "title", "title"); continue }
    if (short_attached(v, "-t")) { if (WANT_TITLE) op_inline(j, 3, "title", "title"); continue }
    if (v == "-R" || v == "--repo" || v == "--target" || v == "--tag" || v == "--notes-start-tag" || v == "--discussion-category") { j++; continue }
  }
}

# ---- the level driver ----
function read_heredocs(    i) {
  for (i = 1; i <= PH_N; i++) {
    hd_span(P, PH_D[i], PH_S[i])
    if (HS_END > HS_START) {
      if (PH_O[i] in HD_INPUT) emit_text("input", "heredoc", substr(S, HS_START, HS_END - HS_START))
      else emit_payload(substr(S, HS_START, HS_END - HS_START))
    }
    P = HS_NEXT
  }
  PH_N = 0
}
function procsub(    e, body) {
  e = cap_paren(P); if (e == 0) { LEXFAIL = 1; P = SL + 1; return }
  body = substr(S, P, e - P)
  W_raw = substr(S, P - 2, e - P + 3); P = e + 1
  W_v = ""; W_r = 0; W_u = 1; W_q = 0; W_catn = 0; W_hdn = 0; W_asg = 0
  if (wants_descent(body)) emit_nested(body, MODE)
  store_word()
}
function run(s,    c, c2, c3) {
  S = s; SL = length(s); P = 1
  reset_cmd(); GDEPTH = 0; PH_N = 0; LAST_SEP = ""; PREV_CAT_HD = 0; LEXFAIL = 0; HD_STRIP = 0
  while (P <= SL) {
    c = substr(S, P, 1)
    if (c == " " || c == TB) { P++; continue }
    if (c == BSL && substr(S, P + 1, 1) == NL) { P += 2; continue }
    if (c == NL) { P++; finish_cmd(NL); read_heredocs(); continue }
    if (c == "#") { while (P <= SL && substr(S, P, 1) != NL) P++; continue }
    if (c == ";") { P++; if (substr(S, P, 1) == ";") P++; finish_cmd(";"); continue }
    if (c == "&") {
      c2 = substr(S, P + 1, 1)
      if (c2 == "&") { P += 2; finish_cmd("&&"); continue }
      if (c2 == ">") { P += 2; if (substr(S, P, 1) == ">") { P++; set_redir("&>>") } else set_redir("&>"); continue }
      P++; finish_cmd("&"); continue
    }
    if (c == "|") {
      c2 = substr(S, P + 1, 1)
      if (c2 == "|") { P += 2; finish_cmd("||"); continue }
      if (c2 == "&") { P += 2; finish_cmd("|"); continue }
      P++; finish_cmd("|"); continue
    }
    if (c == "(") { P++; finish_cmd("("); GDEPTH++; GRP_ASG[GDEPTH] = ""; GRP_CD[GDEPTH] = 0; continue }
    if (c == ")") { P++; finish_cmd(")"); close_group(); continue }
    if (c == "<") {
      c2 = substr(S, P + 1, 1)
      if (c2 == "(") { P += 2; procsub(); if (LEXFAIL) break; continue }
      if (c2 == "<") {
        c3 = substr(S, P + 2, 1)
        if (c3 == "<") { P += 3; set_redir("<<<"); continue }
        P += 2; HD_STRIP = 0
        if (substr(S, P, 1) == "-") { HD_STRIP = 1; P++ }
        set_redir("<<"); continue
      }
      if (c2 == "&") { P += 2; set_redir("<&"); continue }
      if (c2 == ">") { P += 2; set_redir("<>"); continue }
      P++; set_redir("<"); continue
    }
    if (c == ">") {
      c2 = substr(S, P + 1, 1)
      if (c2 == "(") { P += 2; procsub(); if (LEXFAIL) break; continue }
      if (c2 == ">") { P += 2; set_redir(">>"); continue }
      if (c2 == "|") { P += 2; set_redir(">|"); continue }
      if (c2 == "&") { P += 2; set_redir(">&"); continue }
      P++; set_redir(">"); continue
    }
    lex_word()
    if (LEXFAIL) break
    store_word()
  }
  if (LEXFAIL) {
    if (MODE == "scan") emit_form("scan-residual")
    else print "@@HB" TB "X" TB "unterminated"
    return
  }
  finish_cmd("")
  read_heredocs()
}
'

_hb_form() {
  HB_FORMS="${HB_FORMS}${HB_FORMS:+$_HB_NL}${1-}"
  return 0
}

_hb_unread() {
  HB_UNREAD="${HB_UNREAD}${HB_UNREAD:+$_HB_NL}${1-}${_HB_TAB}${2-}"
  return 0
}

# _hb_miss KIND REASON OPERAND — an operand the reader could not read. Scan-only text never
# reports one: it is tagged instead.
_hb_miss() {
  if [ "${1-}" = nested ]; then
    _hb_form nested-unread
  else
    if [ "${1-}" = title ]; then _hb_form title-unread; fi
    _hb_unread "${2-}" "${3-}"
  fi
  return 0
}

# _hb_add KIND TEXT — append one source to HB_TEXT and its row to HB_SOURCES.
_hb_add() {
  local _hb_k="${1-}" _hb_t="${2-}" _hb_n="" _hb_rc=""
  if [ -z "$_hb_t" ]; then return 0; fi
  { _hb_rc=0; _hb_n="$(LC_ALL=C "$_HB_WC" -l 2>/dev/null)" || _hb_rc=$?; } <<< "$_hb_t" || true
  _hb_n="${_hb_n//[!0-9]/}"
  if [ "$_hb_rc" != 0 ] || [ -z "$_hb_n" ]; then
    HB_STATUS=not-evaluated
    _hb_form count-failed
    return 0
  fi
  if [ -n "$HB_SOURCES" ]; then
    HB_TEXT="${HB_TEXT}${_HB_NL}${_hb_t}"
  else
    HB_TEXT="$_hb_t"
  fi
  HB_SOURCES="${HB_SOURCES}${HB_SOURCES:+$_HB_NL}${_hb_k}${_HB_TAB}${_hb_n}"
  return 0
}

# _hb_input KIND TEXT — a --input payload: the asked keys' string values when it is JSON.
_hb_input() {
  local _hb_k="${1-}" _hb_t="${2-}" _hb_j="" _hb_rc="" _hb_f
  if [ "$_hb_k" = nested ]; then _hb_add nested "$_hb_t"; return 0; fi
  if [ "$_HB_WANT_TITLE" = 1 ]; then
    _hb_f='[.. | objects | (.body?, .title?) | strings] | .[]'
  else
    _hb_f='[.. | objects | .body? | strings] | .[]'
  fi
  if [ -n "$_HB_JQ" ] && command -v "$_HB_JQ" >/dev/null 2>&1; then
    { _hb_rc=0; _hb_j="$(LC_ALL=C "$_HB_JQ" -r "$_hb_f" 2>/dev/null)" || _hb_rc=$?; } <<< "$_hb_t" || true
  fi
  if [ "$_hb_rc" = 0 ]; then
    _hb_add input "$_hb_j"
    return 0
  fi
  HB_STATUS=not-evaluated
  _hb_form input-not-json
  _hb_add input "$_hb_t"
  return 0
}

# _hb_file KIND FORM FLAG PATH OPERAND — read one resolved operand file.
_hb_file() {
  local _hb_k="${1-}" _hb_fl="${3-}" _hb_p="${4-}" _hb_raw="${5-}" _hb_sz="" _hb_c=""
  if [ ! -e "$_hb_p" ] && [ ! -L "$_hb_p" ]; then
    if [ "$_hb_fl" = append ]; then _hb_form attributed; return 0; fi
    _hb_miss "$_hb_k" absent "$_hb_raw"
    return 0
  fi
  if [ ! -f "$_hb_p" ] || [ ! -r "$_hb_p" ]; then
    _hb_miss "$_hb_k" unreadable "$_hb_raw"
    return 0
  fi
  _hb_sz="$(LC_ALL=C "$_HB_WC" -c < "$_hb_p" 2>/dev/null)" || _hb_sz=""
  _hb_sz="${_hb_sz//[!0-9]/}"
  if [ -z "$_hb_sz" ]; then
    _hb_miss "$_hb_k" unreadable "$_hb_raw"
    return 0
  fi
  if [ "$_hb_sz" -gt "$_HB_MAX_BYTES" ]; then
    _hb_miss "$_hb_k" oversize "$_hb_raw"
    return 0
  fi
  _hb_c="$(< "$_hb_p")" || { _hb_miss "$_hb_k" unreadable "$_hb_raw"; return 0; }
  if [ "$_hb_k" = input ] || [ "$_hb_k" = nested ]; then
    _hb_input "$_hb_k" "$_hb_c"
  elif [ "$_hb_k" = title ]; then
    _hb_add title "$_hb_c"
  else
    _hb_add operand-file "$_hb_c"
  fi
  return 0
}

# _hb_take — move the next line of _HB_REST into _HB_LINE (_HB_GOT=1), or set _HB_GOT=0.
_hb_take() {
  if [ "$_HB_MORE" != 1 ]; then
    _HB_LINE=""
    _HB_GOT=0
    return 0
  fi
  _HB_GOT=1
  case "$_HB_REST" in
    *"$_HB_NL"*)
      _HB_LINE="${_HB_REST%%"$_HB_NL"*}"
      _HB_REST="${_HB_REST#*"$_HB_NL"}"
      ;;
    *)
      _HB_LINE="$_HB_REST"
      _HB_REST=""
      _HB_MORE=0
      ;;
  esac
  return 0
}

# _hb_cut FIELDS — split a header's fields on tabs into _HB_F1 … _HB_F5 (the fifth keeps any rest).
_hb_cut() {
  local _hb_r="${1-}" _hb_i=1 _hb_v
  _HB_F1=""; _HB_F2=""; _HB_F3=""; _HB_F4=""; _HB_F5=""
  while [ "$_hb_i" -le 5 ]; do
    if [ "$_hb_i" -lt 5 ]; then
      _hb_v="${_hb_r%%"$_HB_TAB"*}"
      if [ "$_hb_v" = "$_hb_r" ]; then _hb_r=""; else _hb_r="${_hb_r#*"$_HB_TAB"}"; fi
    else
      _hb_v="$_hb_r"
    fi
    case "$_hb_i" in
      1) _HB_F1="$_hb_v" ;;
      2) _HB_F2="$_hb_v" ;;
      3) _HB_F3="$_hb_v" ;;
      4) _HB_F4="$_hb_v" ;;
      5) _HB_F5="$_hb_v" ;;
    esac
    _hb_i=$(( _hb_i + 1 ))
  done
  return 0
}

# _hb_lines N — gather the next N lines into _HB_BLOCK; _HB_BAD=1 when fewer remain.
_hb_lines() {
  local _hb_want="${1-0}" _hb_j=0
  _HB_BLOCK=""
  while [ "$_hb_j" -lt "$_hb_want" ]; do
    _hb_take
    if [ "$_HB_GOT" != 1 ]; then _HB_BAD=1; return 0; fi
    if [ "$_hb_j" -eq 0 ]; then
      _HB_BLOCK="$_HB_LINE"
    else
      _HB_BLOCK="${_HB_BLOCK}${_HB_NL}${_HB_LINE}"
    fi
    _hb_j=$(( _hb_j + 1 ))
  done
  return 0
}

# _hb_records OUTPUT DEPTH — act on one level's records; nested levels join the queue.
_hb_records() {
  local _hb_d="${2-0}" _hb_h _hb_body
  _HB_REST="${1-}"; _HB_MORE=1; _HB_END=0; _HB_BAD=0
  if [ -z "$_HB_REST" ]; then _HB_MORE=0; fi
  while :; do
    _hb_take
    if [ "$_HB_GOT" != 1 ]; then break; fi
    case "$_HB_LINE" in
      "@@HB${_HB_TAB}"*) _hb_h="${_HB_LINE#@@HB"$_HB_TAB"}" ;;
      *) _HB_BAD=1; break ;;
    esac
    _hb_cut "$_hb_h"
    case "$_HB_F1" in
      E)
        _HB_END=1
        break
        ;;
      T)
        case "$_HB_F4" in ''|*[!0-9]*) _HB_BAD=1; break ;; esac
        _hb_lines "$_HB_F4"
        if [ "$_HB_BAD" = 1 ]; then break; fi
        case "$_HB_F2" in
          input) _hb_input input "$_HB_BLOCK" ;;
          title|inline|heredoc|nested|operand-file) _hb_add "$_HB_F2" "$_HB_BLOCK" ;;
          *) _HB_BAD=1; break ;;
        esac
        ;;
      F)
        if [ "$SECONDS" -ge "$_HB_DEADLINE" ]; then
          HB_STATUS=not-evaluated
          _hb_form deadline
          _HB_END=1
          break
        fi
        # F kind form flag path operand: _HB_F5 holds "path<TAB>operand"
        _hb_body="${_HB_F5%%"$_HB_TAB"*}"
        if [ "$_hb_body" = "$_HB_F5" ]; then _HB_F5=""; else _HB_F5="${_HB_F5#*"$_HB_TAB"}"; fi
        _hb_file "$_HB_F2" "$_HB_F3" "$_HB_F4" "$_hb_body" "$_HB_F5"
        ;;
      U)
        if [ "$_HB_F3" = title ]; then _hb_form title-unread; fi
        _hb_unread "$_HB_F2" "${_HB_F4}${_HB_F5:+$_HB_TAB}${_HB_F5}"
        ;;
      R)
        _hb_form "$_HB_F2"
        ;;
      P)
        case "$_HB_F2" in 1) _HB_P1=$(( _HB_P1 + 1 )) ;; *) _HB_P0=1 ;; esac
        ;;
      N)
        case "$_HB_F3" in ''|*[!0-9]*) _HB_BAD=1; break ;; esac
        case "$_HB_F4" in ''|*[!0-9]*) _HB_BAD=1; break ;; esac
        _hb_lines "$_HB_F3"
        if [ "$_HB_BAD" = 1 ]; then break; fi
        _hb_body="$_HB_BLOCK"
        _hb_lines "$_HB_F4"
        if [ "$_HB_BAD" = 1 ]; then break; fi
        _HBQ_T[$_HBQ_N]="$_hb_body"
        _HBQ_M[$_HBQ_N]="$_HB_F2"
        _HBQ_S[$_HBQ_N]="$_HB_BLOCK"
        _HBQ_D[$_HBQ_N]=$(( _hb_d + 1 ))
        _HBQ_N=$(( _HBQ_N + 1 ))
        ;;
      X)
        HB_STATUS=not-evaluated
        _hb_form "unparsed-${_HB_F2}"
        ;;
      *)
        _HB_BAD=1
        break
        ;;
    esac
  done
  return 0
}

hosted_body_extract() {
  local _hb_cmd="${1-}" _hb_cwd="${2-}" _hb_fields="${4-body}"
  local _hb_i=0 _hb_text _hb_mode _hb_state _hb_depth _hb_out _hb_rc
  HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""; HB_FORMS=""; HB_STATUS=ok
  HB_NO_TEXT=0; _HB_P0=0; _HB_P1=0
  _HB_JQ="${3-}"
  _HB_WANT_TITLE=0
  case ",${_hb_fields}," in *,title,*) _HB_WANT_TITLE=1 ;; esac
  if [ -z "$_hb_cwd" ]; then _hb_cwd="${PWD-}"; fi
  if [ "${#_hb_cmd}" -gt "$_HB_MAX_CHARS" ]; then
    HB_STATUS=not-evaluated
    _hb_form command-too-long
    return 0
  fi
  _HB_DEADLINE=$(( SECONDS + _HB_CEIL_SECONDS ))
  _HBQ_T=("$_hb_cmd"); _HBQ_M=(exec); _HBQ_S=(""); _HBQ_D=(0); _HBQ_N=1
  while [ "$_hb_i" -lt "$_HBQ_N" ]; do
    if [ "$SECONDS" -ge "$_HB_DEADLINE" ]; then
      HB_STATUS=not-evaluated
      _hb_form deadline
      return 0
    fi
    _hb_text="${_HBQ_T[$_hb_i]-}"
    _hb_mode="${_HBQ_M[$_hb_i]-exec}"
    _hb_state="${_HBQ_S[$_hb_i]-}"
    _hb_depth="${_HBQ_D[$_hb_i]-0}"
    _hb_i=$(( _hb_i + 1 ))
    if [ "$_hb_depth" -gt "$_HB_MAX_DEPTH" ]; then
      _hb_form depth-residual
      continue
    fi
    _hb_out=""; _hb_rc=""
    { _hb_rc=0; _hb_out="$(HB_AWK_STATE="$_hb_state" HB_AWK_MODE="$_hb_mode" HB_AWK_FIELDS="$_hb_fields" HB_AWK_HOME="${HOME-}" HB_AWK_CWD="$_hb_cwd" LC_ALL=C "$_HB_AWK" "$_HB_PROG" 2>/dev/null)" || _hb_rc=$?; } <<< "$_hb_text" || true
    if [ "$_hb_rc" != 0 ] || [ -z "$_hb_out" ]; then
      HB_STATUS=not-evaluated
      _hb_form reader-failed
      return 0
    fi
    _hb_records "$_hb_out" "$_hb_depth"
    if [ "$_HB_BAD" = 1 ] || [ "$_HB_END" != 1 ]; then
      HB_STATUS=not-evaluated
      _hb_form reader-output-malformed
      return 0
    fi
  done
  # Only here: every earlier return leaves HB_NO_TEXT at 0.
  if [ "$_HB_P0" = 0 ] && [ "$_HB_P1" -gt 0 ] && [ "$HB_STATUS" = ok ] && [ -z "${HB_TEXT}${HB_UNREAD}${HB_FORMS}" ]; then HB_NO_TEXT="$_HB_P1"; fi
  return 0
}

hosted_body_canary() {
  if command -v hosted_body_extract >/dev/null 2>&1; then
    hosted_body_extract "gh issue comment 1 --body 'hb-canary-7f3a'" "" "${1-}" body
  else
    HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""; HB_FORMS=""; HB_STATUS=not-evaluated; HB_NO_TEXT=0
  fi
  return 0
}
