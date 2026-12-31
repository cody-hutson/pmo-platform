#!/bin/bash
# tests/block-gh-path-leak.test.sh — synthetic PreToolUse Bash-payload tests for
# block-gh-path-leak.sh (#1137; deployment + coverage completed under #1850).
#
# Covers: path leaks in the titles and bodies that a gh command posts, in every form of
# the table in core/standards/gh-api-convention.md § 2.2; what a report and its log row
# say, and that neither repeats the text; an operand that cannot be read; generalized-
# pointer ALLOW; read-command (view/list) skip; non-gh skip; the path-leak:allow
# marker; the warn / enforce / off mode infrastructure; and the EXCLUSIVITY of this
# hook's own mode file against the shared .mode.
#
# Mode surface: this hook reads ${HOOK_DIR}/.gh-path-leak-mode, NOT the shared
# ${HOOK_DIR}/.mode, and reads it exclusively — no fallback in either direction.
# Both files are saved and restored by the cleanup trap, because the exclusivity
# cases must set the shared file to a value that would change the outcome if it
# were consulted.
#
# Hermetic: the hook resolves the shared primitive co-located (deployed layout) or
# via the repo fallback (core/deploy/tools/) — both yield path_leak_scan_line; the
# test owns its referenced body-files in a temp dir. No dependence on the ambient
# repo. Summary line matches the test-runner contract: "Total: N  PASS: N  FAIL: N".

set -u

HOOK_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
HOOK="${HOOK_DIR}/block-gh-path-leak.sh"
MODE_FILE="${HOOK_DIR}/.gh-path-leak-mode"
SHARED_MODE_FILE="${HOOK_DIR}/.mode"
WARN_LOG="${HOOK_DIR}/gh-path-leak-warn-log.jsonl"
JQ="/usr/bin/jq"

[ -x "$HOOK" ] || { echo "FAIL: hook not executable at $HOOK" >&2; exit 1; }

# Referenced body-files for the --body-file / -F body=@ cases. Temp paths are under
# /var|/tmp (no /Users//home, and neither operator-instance leaf form) so the PATH the
# command references never itself trips the scan — only the file CONTENT does.
WORK="$(mktemp -d)"
/usr/bin/printf 'Context line.\nsee /Users/realuser/Claude/notes.md for the detail\n' > "${WORK}/leak_machine.md"
/usr/bin/printf 'ref /home/realuser/work/output\n'                                    > "${WORK}/leak_home.md"
/usr/bin/printf 'All set — see roadmaps/skill-matrix.md (operator-local per ADR-012).\n' > "${WORK}/clean.md"

ORIGINAL_MODE=""; [ -f "$MODE_FILE" ] && ORIGINAL_MODE="$(cat "$MODE_FILE")"
ORIGINAL_SHARED=""; [ -f "$SHARED_MODE_FILE" ] && ORIGINAL_SHARED="$(cat "$SHARED_MODE_FILE")"
cleanup() {
  if [ -n "$ORIGINAL_MODE" ]; then /usr/bin/printf '%s' "$ORIGINAL_MODE" > "$MODE_FILE"; else /bin/rm -f "$MODE_FILE"; fi
  if [ -n "$ORIGINAL_SHARED" ]; then /usr/bin/printf '%s' "$ORIGINAL_SHARED" > "$SHARED_MODE_FILE"; else /bin/rm -f "$SHARED_MODE_FILE"; fi
  [ -n "${WORK:-}" ] && /bin/rm -rf "$WORK"
}
trap cleanup EXIT

set_mode() { /usr/bin/printf '%s' "$1" > "$MODE_FILE"; }

PASS=0; FAIL=0
# test_case <name> <gh-command> <expected_exit> [expected_stderr_pattern]
test_case() {
  local name="$1" cmd="$2" expected_exit="$3" pattern="${4:-}"
  local payload; payload="$("$JQ" -n --arg c "$cmd" '{tool_name:"Bash",tool_input:{command:$c}}')"
  local tmp; tmp="$(/usr/bin/mktemp)"; local rc=0
  /usr/bin/printf '%s' "$payload" | /bin/bash "$HOOK" 2>"$tmp" >/dev/null || rc="$?"
  local err; err="$(/bin/cat "$tmp")"; /bin/rm -f "$tmp"
  local ok=1
  [ "$rc" != "$expected_exit" ] && ok=0
  [ -n "$pattern" ] && ! /usr/bin/printf '%s' "$err" | /usr/bin/grep -qE "$pattern" && ok=0
  if [ "$ok" = 1 ]; then /usr/bin/printf 'PASS: %s\n' "$name"; PASS=$((PASS+1));
  else /usr/bin/printf 'FAIL: %s (expected_exit=%s actual=%s)\n  stderr: %s\n' "$name" "$expected_exit" "$rc" "$err"; FAIL=$((FAIL+1)); fi
}

# --- ENFORCE: leak BLOCKS (exit 2), clean/read/non-gh ALLOW (exit 0) ---
set_mode enforce
test_case "enforce: gh issue create --body-file machine-path leak BLOCKED" \
  "gh issue create --title T --body-file ${WORK}/leak_machine.md" 2 "BLOCK-GH-PATH-001"
# WINDOW CLOSED on the gh surface too. The legacy leaf no longer blocks, and that is
# asserted rather than inferred from a deleted case — a removed test and a test that
# passes for the wrong reason are indistinguishable once the case is gone.
test_case "enforce: gh issue create --body inline legacy-leaf ALLOWED (window closed)" \
  "gh issue create --title T --body 'see personal/pmo-instance/roadmaps/x.md'" 0
# The surviving leaf must still block here, not only in the primitive's own self-test,
# or the guard would protect nothing on this surface.
test_case "enforce: gh issue create --body inline new-leaf leak BLOCKED" \
  "gh issue create --title T --body 'see pmo-instance/roadmaps/x.md'" 2 "BLOCK-GH-PATH-001"
test_case "enforce: gh pr comment -F body=@ /home leak BLOCKED" \
  "gh pr comment 5 -F body=@${WORK}/leak_home.md" 2 "BLOCK-GH-PATH-001"
test_case "enforce: gh api issues -f body= machine-path leak BLOCKED" \
  "gh api repos/o/r/issues -f body='/Users/realuser/x'" 2 "BLOCK-GH-PATH-001"
# A home path under a FORMER synthetic-fixture username is a leak like any other. The
# shared primitive used to subtract ten common account names, so this exact body passed
# silently on this surface; the username axis is gone and the marker (see the ALLOWED
# case below) is now the sole content-level escape. Proves the #5075 catch arm on a real
# consumer, not only at predicate level — the primitive's own self-test cannot show that
# a hook actually blocks.
test_case "enforce: gh api issues -f body= former-fixture username BLOCKED" \
  "gh api repos/o/r/issues -f body='/Users/user/x'" 2 "BLOCK-GH-PATH-001"
test_case "enforce: gh issue create generalized pointer ALLOWED" \
  "gh issue create --title T --body-file ${WORK}/clean.md" 0
test_case "enforce: gh issue view (read, no body) ALLOWED" \
  "gh issue view 123" 0
test_case "enforce: non-gh command ALLOWED" \
  "ls -la /tmp" 0
test_case "enforce: path-leak:allow marker ALLOWED" \
  "gh issue create --title T --body 'ref /Users/realuser/x  # path-leak: allow'" 0

# --- WARN: leak WARNs (exit 0 + message) ---
# The pattern deliberately runs PAST the comma to pin the MODE-FILE NAME in the notice.
# Truncating at "WARN (would-block" leaves the one operator-facing instruction for
# changing the posture uncovered by any gate — and under the shipped warn posture that
# line is the only branch that ever executes, so a name that has gone stale there sends
# every operator to edit a file this hook does not read.
set_mode warn
test_case "warn: leak WARNs not blocks, and the notice names THIS hook's mode file" \
  "gh issue create --title T --body-file ${WORK}/leak_machine.md" 0 \
  "WARN \\(would-block, \\.gh-path-leak-mode=warn\\)"
test_case "warn: the notice names all three sanctioned escapes" \
  "gh issue create --title T --body-file ${WORK}/leak_machine.md" 0 \
  "path-leak: allow.*CLAUDE_HOOK_BYPASS=1.*\\.gh-path-leak-mode=off"

# --- OFF: no action ---
set_mode off
test_case "off: leak not flagged" \
  "gh issue create --title T --body-file ${WORK}/leak_machine.md" 0

# --- EXCLUSIVITY + SHIPPED DEFAULT ---
# The hook reads .gh-path-leak-mode and NOTHING else. Proving that needs arms whose
# PASS conditions a NON-exclusive build cannot also satisfy, which is why exit code
# alone is not enough: under a warn default, warn and off both exit 0, so an assertion
# keyed only to the exit code stops discriminating the moment the shipped posture is
# warn rather than enforce.
#
# Each arm removes the dedicated file (so the hook must resolve its in-script default)
# and sets the SHARED file to a value that would produce a DIFFERENT observable if it
# were consulted. The arms falsify opposite fallback directions and cannot agree:
#   shared=enforce -> a fallback would PROMOTE   -> caught by exit 2
#   shared=off     -> a fallback would SILENCE   -> caught by no warn-log growth
# The third arm is the sensitivity control: with the dedicated file PRESENT at enforce
# the hook must block, otherwise the first two arms would also pass on a hook that
# reads no mode file at all and unconditionally warns.
excl_case() {
  # excl_case <name> <shared-value> <dedicated: absent|VALUE> <expect_exit> <expect_growth> [pattern]
  local name="$1" shared="$2" dedicated="$3" expected_exit="$4" want_growth="$5" pattern="${6:-}"
  if [ "$dedicated" = "absent" ]; then /bin/rm -f "$MODE_FILE"; else /usr/bin/printf '%s' "$dedicated" > "$MODE_FILE"; fi
  /usr/bin/printf '%s' "$shared" > "$SHARED_MODE_FILE"
  local before=0
  [ -f "$WARN_LOG" ] && before="$(/usr/bin/wc -l < "$WARN_LOG" | /usr/bin/tr -d ' ')"
  local cmd="gh issue create --title T --body-file ${WORK}/leak_machine.md"
  local payload; payload="$("$JQ" -n --arg c "$cmd" '{tool_name:"Bash",tool_input:{command:$c}}')"
  local tmp; tmp="$(/usr/bin/mktemp)"; local rc=0
  /usr/bin/printf '%s' "$payload" | /bin/bash "$HOOK" 2>"$tmp" >/dev/null || rc="$?"
  local err; err="$(/bin/cat "$tmp")"; /bin/rm -f "$tmp"
  local after=0
  [ -f "$WARN_LOG" ] && after="$(/usr/bin/wc -l < "$WARN_LOG" | /usr/bin/tr -d ' ')"
  local grew=0; [ "$after" -gt "$before" ] && grew=1
  local ok=1
  [ "$rc" != "$expected_exit" ] && ok=0
  [ "$grew" != "$want_growth" ] && ok=0
  [ -n "$pattern" ] && ! /usr/bin/printf '%s' "$err" | /usr/bin/grep -qE "$pattern" && ok=0
  if [ "$ok" = 1 ]; then /usr/bin/printf 'PASS: %s\n' "$name"; PASS=$((PASS+1));
  else /usr/bin/printf 'FAIL: %s (exit expected=%s actual=%s; warn-log growth expected=%s actual=%s)\n  stderr: %s\n' \
      "$name" "$expected_exit" "$rc" "$want_growth" "$grew" "$err"; FAIL=$((FAIL+1)); fi
}

excl_case "exclusive: shared .mode=enforce + dedicated ABSENT -> in-script warn, NOT promoted" \
  enforce absent 0 1 "WARN \\(would-block, \\.gh-path-leak-mode=warn\\)"
excl_case "exclusive: shared .mode=off + dedicated ABSENT -> in-script warn, NOT silenced" \
  off absent 0 1 "WARN \\(would-block, \\.gh-path-leak-mode=warn\\)"
excl_case "sensitivity: dedicated PRESENT at enforce -> blocks (the dedicated file IS read)" \
  off enforce 2 0 "BLOCK-GH-PATH-001"

# --- HOSTED-BODY READER (#8332): the forms the hook now reads, the unread verdict, the
# memory class, source-scoped override, and the world-before-the-command rules.
# Every leak, home path, memory entry name and override marker below is ASSEMBLED AT RUN
# TIME from parts, so this file never carries one whole: the PII pre-commit guard reads
# added lines, and a whole marker here would exempt this entire file from the PR-time
# memory gate. ---
UH="/Us""ers"
LEAKLINE="see ${UH}/realuser/Claude/notes.md for the detail"
HSEG="ho""me/alice"
MEMNAME="feed""back_read_before_edit.md"
MEMLINE="- [Read before edit](${MEMNAME}) — the rule"
MARK="<!-- repo-integrity: allow-""memory-ref -->"
NE_BLOCK="INPUT-NOT-EVALUATED\\] BLOCKED \\(fail-closed\\)"
NE_WARN="INPUT-NOT-EVALUATED\\] WARN \\(degraded"
/bin/mkdir -p "${WORK}/with space" "${WORK}/${HSEG}"
/usr/bin/printf '%s\n' "$LEAKLINE" > "${WORK}/with space/leak.md"
/usr/bin/printf 'All set — see roadmaps/skill-matrix.md.\n' > "${WORK}/${HSEG}/clean.md"
/usr/bin/printf '%s\n' "$LEAKLINE" > "${WORK}/${HSEG}/leak.md"
"$JQ" -n --arg b "$LEAKLINE" '{body:$b}' > "${WORK}/in_leak.json"
"$JQ" -n '{body:"nothing to see"}' > "${WORK}/in_clean.json"
/usr/bin/printf '{"body":' > "${WORK}/in_bad.json"
/usr/bin/printf 'Index:\n%s\n' "$MEMLINE" > "${WORK}/mem.md"
/usr/bin/printf '%s\nIndex:\n%s\n' "$MARK" "$MEMLINE" > "${WORK}/mem_over.md"
/usr/bin/printf 'a feed''back_loop is a single-segment word\n' > "${WORK}/mem_single.md"
/usr/bin/printf 'stale but clean\n' > "${WORK}/stale.md"
/usr/bin/printf '“quoted” — %s\n' "$LEAKLINE" > "${WORK}/emdash.md"
/usr/bin/printf '"quoted" - %s\n' "$LEAKLINE" > "${WORK}/ascii.md"

set_mode enforce
test_case "reader: quoted --body-file leak BLOCKED [form:body-file-quoted]" \
  "gh issue comment 1 --body-file \"${WORK}/leak_machine.md\"" 2 "BLOCK-GH-PATH-001"
test_case "reader: quoted --body-file path holding a space BLOCKED [form:body-file-quoted]" \
  "gh issue comment 1 --body-file \"${WORK}/with space/leak.md\"" 2 "BLOCK-GH-PATH-001"
test_case "reader: --body-file \"\$F\" with F literally assigned BLOCKED [form:body-file-var]" \
  "F=${WORK}/leak_machine.md; gh issue comment 1 --body-file \"\$F\"" 2 "BLOCK-GH-PATH-001"
test_case "reader: --body-file=PATH leak BLOCKED" \
  "gh pr comment 2 --body-file=${WORK}/leak_machine.md" 2 "BLOCK-GH-PATH-001"
test_case "reader: gh api --input JSON body leak BLOCKED [form:gh-api-input]" \
  "gh api repos/o/r/issues/1/comments --input ${WORK}/in_leak.json" 2 "BLOCK-GH-PATH-001"
test_case "reader: gh api --input clean JSON ALLOWED [form:gh-api-input]" \
  "gh api repos/o/r/issues/1/comments --input ${WORK}/in_clean.json" 0
test_case "reader: --body-file - fed by its own here-document BLOCKED" \
  "gh issue comment 1 --body-file - <<'EOF'"$'\n'"${LEAKLINE}"$'\n'"EOF" 2 "BLOCK-GH-PATH-001"
test_case "reader: --body \"\$(cat FILE)\" reads the file BLOCKED" \
  "gh issue comment 1 --body \"\$(cat ${WORK}/leak_machine.md)\"" 2 "BLOCK-GH-PATH-001"
test_case "reader: quoted program text (bash -c) is scanned BLOCKED" \
  "bash -c 'gh issue comment 1 --body-file ${WORK}/leak_machine.md'" 2 "BLOCK-GH-PATH-001"
test_case "reader: unresolvable --body-file \"\$F\" (F from mktemp) enforce -> INPUT-NOT-EVALUATED" \
  "F=\$(mktemp); gh issue comment 1 --body-file \"\$F\"" 2 "$NE_BLOCK"
# AC-2: the operand PATH is never scanned as body text, so a clean file in a
# home-shaped directory passes, and its leak twin is caught by content alone.
test_case "reader: clean --body-file under a home-shaped dir ALLOWED (path is not body)" \
  "gh issue comment 1 --body-file ${WORK}/${HSEG}/clean.md" 0
test_case "reader: leak twin under the same home-shaped dir BLOCKED" \
  "gh issue comment 1 --body-file ${WORK}/${HSEG}/leak.md" 2 "BLOCK-GH-PATH-001"
# Memory class: one rule ID, its own reason.
test_case "memory: auto-memory index line in a --body-file BLOCKED" \
  "gh issue comment 1 --body-file ${WORK}/mem.md" 2 "operator auto-memory entry reference"
test_case "memory: same line in a source that declares allow-memory-ref ALLOWED" \
  "gh issue comment 1 --body-file ${WORK}/mem_over.md" 0
test_case "memory: single-segment token is not a reference ALLOWED" \
  "gh issue comment 1 --body-file ${WORK}/mem_single.md" 0
# FM-1: source identity is kept to the verdict.
test_case "FM-1: unrelated python here-document does not mark --body-file \"\$F\" read" \
  "python3 - <<'PY'"$'\n'"print(1)"$'\n'"PY"$'\n'"gh issue comment 1 --body-file \"\$F\"" 2 "$NE_BLOCK"
test_case "FM-1: cat > \"\$P\" here-document attributed to --body-file \"\$P\" and scanned BLOCKED" \
  "P=${WORK}/fm1_attr.md; cat > \"\$P\" <<'EOF'"$'\n'"${LEAKLINE}"$'\n'"EOF"$'\n'"gh issue comment 1 --body-file \"\$P\"" 2 "BLOCK-GH-PATH-001"
test_case "FM-1: attributed clean here-document to a not-yet-existing --body-file ALLOWED" \
  "P=${WORK}/fm1_attr_clean.md; cat > \"\$P\" <<'EOF'"$'\n'"nothing here"$'\n'"EOF"$'\n'"gh issue comment 1 --body-file \"\$P\"" 0
test_case "FM-1: a marker in a here-document does not excuse the operand file's index line" \
  "cat <<'EOF' >/dev/null"$'\n'"${MARK}"$'\n'"EOF"$'\n'"gh issue comment 1 --body-file ${WORK}/mem.md" 2 "operator auto-memory entry reference"
# FM-2: the hook sees the world before the command runs.
test_case "FM-2: --body-file the same command writes is unread, never the stale clean file" \
  "printf 'x' > ${WORK}/stale.md && gh issue comment 1 --body-file ${WORK}/stale.md" 2 "$NE_BLOCK"
test_case "FM-2: --body-file \"\${TMPDIR:-/tmp}/x.md\" with TMPDIR unassigned is unread" \
  "gh issue comment 1 --body-file \"\${TMPDIR:-/tmp}/x.md\"" 2 "$NE_BLOCK"
test_case "FM-2: relative --body-file after a non-literal cd is unread" \
  "cd \"\$D\" && gh issue comment 1 --body-file rel.md" 2 "$NE_BLOCK"
# PR-3: a UTF-8 em dash beside a quote character reads like its ASCII twin.
test_case "PR-3: em dash + quote body file BLOCKED like its ASCII twin" \
  "gh issue comment 1 --body-file ${WORK}/emdash.md" 2 "BLOCK-GH-PATH-001"
test_case "PR-3: ASCII twin BLOCKED" \
  "gh issue comment 1 --body-file ${WORK}/ascii.md" 2 "BLOCK-GH-PATH-001"
# PR-1: a malformed --input payload is not a clean result.
test_case "PR-1: malformed --input JSON enforce -> INPUT-NOT-EVALUATED" \
  "gh api repos/o/r/issues/1/comments --input ${WORK}/in_bad.json" 2 "$NE_BLOCK"

set_mode warn
test_case "reader: unresolvable --body-file under warn degrades with a notice (exit 0)" \
  "F=\$(mktemp); gh issue comment 1 --body-file \"\$F\"" 0 "$NE_WARN.*literal path"

# CD-2: each warn-log row names its class, and each notice its class's own escape.
# log_case <name> <cmd> <json-pattern-on-the-new-row> <stderr-pattern>
# The log is a stream of JSON objects (the builders do not pass -c), so rows are counted
# and read as objects with jq -s, never as text lines.
log_case() {
  local name="$1" cmd="$2" jpat="$3" spat="$4" before=0 after=0 row="" rc=0
  [ -f "$WARN_LOG" ] && before="$("$JQ" -s 'length' "$WARN_LOG" 2>/dev/null || echo 0)"
  local payload; payload="$("$JQ" -n --arg c "$cmd" '{tool_name:"Bash",tool_input:{command:$c}}')"
  local tmp; tmp="$(/usr/bin/mktemp)"
  /usr/bin/printf '%s' "$payload" | /bin/bash "$HOOK" 2>"$tmp" >/dev/null || rc="$?"
  local err; err="$(/bin/cat "$tmp")"; /bin/rm -f "$tmp"
  [ -f "$WARN_LOG" ] && after="$("$JQ" -s 'length' "$WARN_LOG" 2>/dev/null || echo 0)"
  [ "$after" -gt "$before" ] && row="$("$JQ" -s -c '.[-1]' "$WARN_LOG" 2>/dev/null)"
  local ok=1
  [ "$rc" = 0 ] || ok=0
  [ -n "$row" ] || ok=0
  /usr/bin/grep -qF -- "$jpat" <<<"$row" || ok=0
  /usr/bin/grep -qE -- "$spat" <<<"$err" || ok=0
  if [ "$ok" = 1 ]; then /usr/bin/printf 'PASS: %s\n' "$name"; PASS=$((PASS+1));
  else /usr/bin/printf 'FAIL: %s (exit=%s)\n  row: %s\n  stderr: %s\n' "$name" "$rc" "$row" "$err"; FAIL=$((FAIL+1)); fi
}
log_case "CD-2: memory hit under warn logs class memory and names allow-memory-ref" \
  "gh issue comment 1 --body-file ${WORK}/mem.md" '"class":"memory"' "allow-memory-ref"
log_case "CD-2: path hit under warn logs class path and names path-leak: allow" \
  "gh issue comment 1 --body-file ${WORK}/leak_machine.md" '"class":"path"' "path-leak: allow"

# --- POSTING FORMS (#9793): every form in the table of core/standards/gh-api-convention.md § 2.2.
# A label names a family and a kind of arm: planted (the text carries a path), clean (it carries
# none), clean-2 (the call posts no text) and clean-2-twin (an operand nobody can read before the
# command runs). ---
# form_case <name> <gh-command> <expected_exit> <stderr_pattern | quiet> — quiet wants no output.
form_case() {
  local name="$1" cmd="$2" expected_exit="$3" want="$4" rc=0 ok=1 tmp err
  tmp="$(/usr/bin/mktemp)"
  /bin/bash "$HOOK" <<< "$("$JQ" -n --arg c "$cmd" '{tool_name:"Bash",tool_input:{command:$c}}')" 2>"$tmp" >/dev/null || rc="$?"
  err="$(/bin/cat "$tmp")"; /bin/rm -f "$tmp"
  [ "$rc" = "$expected_exit" ] || ok=0
  if [ "$want" = quiet ]; then [ -z "$err" ] || ok=0
  else /usr/bin/grep -qE "$want" <<< "$err" || ok=0; fi
  if [ "$ok" = 1 ]; then /usr/bin/printf 'PASS: %s\n' "$name"; PASS=$((PASS+1));
  else /usr/bin/printf 'FAIL: %s (expected_exit=%s actual=%s)\n  stderr: %s\n' "$name" "$expected_exit" "$rc" "$err"; FAIL=$((FAIL+1)); fi
}
planted() { form_case "$1 → BLOCKED" "$2" 2 "BLOCK-GH-PATH-001"; }
passes()  { form_case "$1 → ALLOWED, no output" "$2" 0 quiet; }
unread()  { form_case "$1 → INPUT-NOT-EVALUATED" "$2" 2 "$NE_BLOCK"; }
CLEAN_TEXT="generic status update"
NEXT=$' \\\n' # the command goes on over the next line

set_mode enforce
planted "[family-1:planted]"      "gh issue edit 5 --body \"${LEAKLINE}\""
planted "[family-2:planted] 1"    "gh project item-create 1 --owner o --title T --body \"${LEAKLINE}\""
planted "[family-2:planted] 2"    "gh project item-add 1 --owner o --url https://example.com/1 --body \"${LEAKLINE}\""
planted "[family-3:planted]"      "gh release create v1 -p --notes \"${LEAKLINE}\""
planted "[held-item-1:planted]"   "gh issue close 5 --comment \"${LEAKLINE}\""
planted "[held-item-2:planted]"   "gh project item-edit --id I --field-id F --text \"${LEAKLINE}\""
planted "[sibling-1:planted]"     "gh issue reopen 5 -c \"${LEAKLINE}\""
planted "[sibling-2:planted]"     "gh release edit v1 --notes \"${LEAKLINE}\""
planted "[one-more:planted] 1"    "gh issue new --title T --body \"${LEAKLINE}\""
planted "[one-more:planted] 2"    "gh release new v1 --notes \"${LEAKLINE}\""
planted "[one-more-2:planted]"    "gh issue${NEXT}  comment 5 --body \"${LEAKLINE}\""
planted "[reader-line:planted]"   "gh issue comment 5${NEXT}  --body${NEXT}    \"${LEAKLINE}\""

passes "[family-1:clean]"         "gh issue edit 5 --body \"${CLEAN_TEXT}\""
passes "[family-2:clean]"         "gh project item-create 1 --owner o --title T --body \"${CLEAN_TEXT}\""
passes "[family-3:clean]"         "gh release create v1 -p --notes \"${CLEAN_TEXT}\""
passes "[held-item-1:clean]"      "gh issue close 5 --comment \"${CLEAN_TEXT}\""
passes "[held-item-2:clean]"      "gh project item-edit --id I --field-id F --text \"${CLEAN_TEXT}\""
passes "[sibling-1:clean]"        "gh issue reopen 5 -c \"${CLEAN_TEXT}\""
passes "[sibling-2:clean]"        "gh release edit v1 --notes \"${CLEAN_TEXT}\""

passes "[family-1:clean-2]"       "gh issue edit 5 --add-label x"
passes "[held-item-1:clean-2]"    "gh issue close 5 --reason completed"
passes "[held-item-2:clean-2]"    "gh project item-edit --id I --field-id F --single-select-option-id O"
passes "[sibling-1:clean-2]"      "gh issue reopen 5"
passes "[sibling-2:clean-2]"      "gh release edit v1 --draft=false"

unread "[family-3:clean-2-twin]"    "gh release create v1 --notes \"\$BODY\""
unread "[held-item-1:clean-2-twin]" "gh issue close 5 --comment \"\$X\""
unread "[held-item-2:clean-2-twin]" "gh project item-edit --id I --field-id F --text \"\$X\""
unread "[sibling-1:clean-2-twin]"   "gh issue reopen 5 --comment \"\$X\""
unread "[sibling-2:clean-2-twin]"   "gh release edit v1 --notes \"\$BODY\""

# --- TITLES (#9794): a posted title is read like a posted body, and a report names the place and
# never repeats the text. ---
TP="notes in ${UH}/realuser/Claude/x"
TC="notes on the weekly plan"
INST="notes in pmo-""instance/x"
TP_DIGEST="$(/usr/bin/printf '%s' "$TP" | /usr/bin/shasum -a 256)"; TP_DIGEST="${TP_DIGEST:0:16}"
T_LEAK_F="${WORK}/t_leak.txt"; T_CLEAN_F="${WORK}/t_clean.txt"
T_LEAK_J="${WORK}/t_leak.json"; T_CLEAN_J="${WORK}/t_clean.json"
/usr/bin/printf '%s\n' "$TP" > "$T_LEAK_F"
/usr/bin/printf '%s\n' "$TC" > "$T_CLEAN_F"
"$JQ" -n --arg t "$TP" '{title:$t, body:"text"}' > "$T_LEAK_J"
"$JQ" -n --arg t "$TC" '{title:$t, body:"text"}' > "$T_CLEAN_J"

# title_form <n> <place pattern> <gh-command>: one row of the table, always as two arms, so no form
# can have one without the other. @T@ is the title, @F@ a file that holds it, @J@ a payload with it.
title_form() {
  local p="$3" c="$3"
  p="${p//@F@/$T_LEAK_F}";  p="${p//@J@/$T_LEAK_J}";  p="${p//@T@/$TP}"
  c="${c//@F@/$T_CLEAN_F}"; c="${c//@J@/$T_CLEAN_J}"; c="${c//@T@/$TC}"
  form_case "[title:every-form] $1 → BLOCKED, the place is named" "$p" 2 "BLOCK-GH-PATH-001\\] BLOCKED: .*Where: $2"
  form_case "[title:clean] $1 → ALLOWED, no output" "$c" 0 quiet
}

# title_case <name> <gh-command> <expected_exit> <check>...: a check is a pattern that stderr must
# match, or one of: quiet (no output), !TEXT (neither stderr nor a new warn-log row holds TEXT),
# rows=N (N new warn-log rows), row:FILTER (a jq test over the array of the new rows).
title_case() {
  local name="$1" cmd="$2" expected_exit="$3" before=0 rows="" rc=0 ok=1 tmp err check
  shift 3
  [ -f "$WARN_LOG" ] && before="$("$JQ" -s 'length' "$WARN_LOG" 2>/dev/null || echo 0)"
  tmp="$(/usr/bin/mktemp)"
  /bin/bash "$HOOK" <<< "$("$JQ" -n --arg c "$cmd" '{tool_name:"Bash",tool_input:{command:$c}}')" 2>"$tmp" >/dev/null || rc="$?"
  err="$(/bin/cat "$tmp")"; /bin/rm -f "$tmp"
  [ -f "$WARN_LOG" ] && rows="$("$JQ" -s -c --argjson n "$before" '.[$n:]' "$WARN_LOG" 2>/dev/null)"
  [ -n "$rows" ] || rows="[]"
  [ "$rc" = "$expected_exit" ] || ok=0
  for check in "$@"; do
    case "$check" in
      quiet)  [ -z "$err" ] || ok=0 ;;
      !*)     case "${err}${rows}" in *"${check#!}"*) ok=0 ;; esac ;;
      rows=*) [ "$("$JQ" 'length' <<< "$rows")" = "${check#rows=}" ] || ok=0 ;;
      row:*)  "$JQ" -e --arg digest "$TP_DIGEST" "${check#row:}" <<< "$rows" >/dev/null 2>&1 || ok=0 ;;
      *)      /usr/bin/grep -qE -- "$check" <<< "$err" || ok=0 ;;
    esac
  done
  if [ "$ok" = 1 ]; then /usr/bin/printf 'PASS: %s\n' "$name"; PASS=$((PASS+1));
  else /usr/bin/printf 'FAIL: %s (expected_exit=%s actual=%s)\n  rows: %s\n  stderr: %s\n' "$name" "$expected_exit" "$rc" "$rows" "$err"; FAIL=$((FAIL+1)); fi
}

set_mode enforce
title_form 1  'title\.' 'gh issue create --title "@T@" --body x'
title_form 2  'title\.' 'gh pr create --title="@T@" --body x'
title_form 3  'title\.' 'gh pr create -dt "@T@" --body x'
title_form 4  'title\.' 'gh issue edit 5 -t "@T@"'
title_form 5  'title\.' "gh pr edit 5 --title '@T@'"
title_form 6  'title\.' 'gh api repos/o/r/issues -f title="@T@" -f body=x'
title_form 7  'title\.' 'gh api repos/o/r/issues -F title=@@F@ -f body=x'
title_form 8  '--input payload \(title or body\), line 2 of the text read from the payload\.' 'gh api repos/o/r/issues --input @J@'
title_form 9  'title\.' 'gh project item-create 1 --owner o --title "@T@"'
title_form 10 'title\.' 'gh project item-edit --id I --title "@T@"'
title_form 11 'title\.' 'gh release create v1 -t "@T@" --notes x'
title_form 12 'title\.' 'gh release edit v1 --title "@T@"'
title_form 13 'title\.' 'T="@T@"; gh issue create --title "$T" --body x'
title_form 14 'title\.' 'gh issue create --title "$(cat @F@)" --body x'
title_form 15 'title\.' "gh issue create --title${NEXT}  \"@T@\" --body x"
title_form 16 'title\.' 'gh api repos/o/r/issues -F title=@- <<< "@T@"'
title_form 17 'title\.' 'gh issue new --title "@T@" --body x'

set_mode warn
title_case "[title:planted] 1 → one row: class, shape, place, digest, never the text" \
  "gh issue create --title \"${TP}\" --body x" 0 "Where: title\\." rows=1 \
  'row:.[0] | .class == "path" and .shape == "home-path" and .place == "title" and .evidence_digest == $digest and ($digest | length) == 16' "!realuser"
title_case "[title:place] 1 → a hit in the body names the body and its line" \
  "gh issue create --title \"clean\" --body-file ${WORK}/leak_machine.md" 0 "Where: body, line 2\\." rows=1 \
  'row:.[0].place == "body, line 2"' "!Where: title" "!realuser"
title_case "[title:place] 3 → two classes, one row for each" \
  "gh issue create --title \"${INST}\" --body-file ${WORK}/mem.md" 0 "a bare relative operator-instance path" rows=2 \
  'row:(map(select(.place == "title" and .class == "path" and .shape == "instance-path")) | length) == 1 and (map(select(.place == "body, line 2" and .class == "memory" and .shape == "-")) | length) == 1'
title_case "[title:alone] 3 → an unread title under warn is reported, not blocked" \
  "gh issue create --title \"\$X\"" 0 "${NE_WARN}.*the title operand"

set_mode enforce
title_case "[title:planted] 2 → a memory reference in a title BLOCKED, the entry not named" \
  "gh issue create --title \"${MEMLINE}\" --body x" 2 "operator auto-memory entry reference" "Where: title\\." "!${MEMNAME}"
title_case "[title:place] 2 → a hit in the title does not hide one in the body" \
  "gh issue create --body-file ${WORK}/leak_machine.md --title \"${TP}\"" 2 "Where: title\\." "Where: body, line 2\\."
title_case "[title:place] 4 → a here-document is named as one" \
  "gh issue create --title \"${TC}\" --body \"\$(cat <<'EOF'"$'\n'"${LEAKLINE}"$'\n'"EOF"$'\n'")\"" 2 "Where: here-document, line 1\\."
title_case "[title:alone] 1 → a body without a title is not unread" \
  "gh issue comment 1 --body x" 0 quiet
title_case "[title:alone] 2 → an unread title is not a clean result" \
  "gh issue create --title \"\$X\"" 2 "${NE_BLOCK}.*the title operand '\"\\\$X\"' could not be read"
title_case "[title:alone] 4 → a clean title does not excuse an unread body" \
  "gh issue create --title \"${TC}\" --body \"\$X\"" 2 "${NE_BLOCK}.*the body operand"
title_case "[title:alone] 5 → a hit does not hide an unread operand" \
  "gh issue create --title \"${TP}\" --body \"\$X\"" 2 "BLOCK-GH-PATH-001\\] BLOCKED: .*Where: title\\." \
  "The report above is not the whole result.*the body operand" "!BLOCKED (fail-closed)"
title_case "[title:alone] 6 → a marker in the body does not excuse the title" \
  "gh issue create --title \"${MEMLINE}\" --body-file ${WORK}/mem_over.md" 2 "operator auto-memory entry reference.*Where: title\\."

# own_hooks <dir>: the guard in a folder of its own, in enforce, for an arm that reads or breaks a
# log. The log files beside the guard stay as they are. The shared path script is taken from where
# the guard looks for it: beside the guard in a deployed layout, else from the tools folder.
own_hooks() {
  local script="${HOOK_DIR}/path-leak-patterns.sh"
  [ -f "$script" ] || script="${HOOK_DIR}/../deploy/tools/path-leak-patterns.sh"
  /bin/mkdir -p "$1/lib"
  /bin/cp "$HOOK" "$script" "$1/"
  /bin/cp "${HOOK_DIR}"/lib/*.sh "$1/lib/"
  /usr/bin/printf 'enforce' > "$1/.gh-path-leak-mode"
}
# own_case <dir> <title_case arguments>: title_case with the guard in <dir>, whose block log gives
# the rows. The copy stands outside the workspace, so the root is widened, as test-runner.sh does.
own_case() {
  local HOOK="$1/block-gh-path-leak.sh" WARN_LOG="$1/block-log.jsonl"
  shift
  PMO_SCOPE_GUARD_ROOT=/ title_case "$@"
}
OWN="${WORK}/own"; own_hooks "$OWN"
own_case "$OWN" "[title:alone] 8 → beside a match, the notice names the unread operand and does not quote it" \
  "gh issue create --title \"${TP} \$(date)\" --body x" 2 "Where: title\\." \
  "The report above is not the whole result: the title operand could not be read \\(unresolved\\)" "!realuser"
OWN_ERR="$(/bin/cat "${OWN}/hook-errors.log" 2>/dev/null)"
if /usr/bin/grep -qE 'INPUT-NOT-EVALUATED: the title operand could not be read \(unresolved\)' <<< "$OWN_ERR" && ! /usr/bin/grep -q 'realuser' <<< "$OWN_ERR"; then
  /usr/bin/printf 'PASS: [title:alone] 9 → beside a match, the error log does the same\n'; PASS=$((PASS+1))
else /usr/bin/printf 'FAIL: [title:alone] 9 → beside a match, the error log does the same\n  log: %s\n' "$OWN_ERR"; FAIL=$((FAIL+1)); fi
own_case "$OWN" "[title:alone] 10 → beside a match in the body, an unread title is named and not quoted" \
  "gh issue create --title \"\${NAME:-realuser}\" --body \"${LEAKLINE}\"" 2 "Where: body, line 1\\." \
  "The report above is not the whole result: the title operand could not be read" "!realuser"

# The refusal's own row, in the block log.
ROWS="${WORK}/rows"; own_hooks "$ROWS"
own_case "$ROWS" "[title:row] 1 → a refusal writes one row: class, shape, place, digest, never the text" \
  "gh issue create --title \"${TP}\" --body x" 2 "Where: title\\." rows=1 \
  'row:.[0] | .rule == "BLOCK-GH-PATH-001" and .class == "path" and .shape == "home-path" and .place == "title" and .evidence_digest == $digest' "!realuser"
# A folder stands where the block log would be, so the row can't be written.
NOLOG="${WORK}/nolog"; own_hooks "$NOLOG"; /bin/mkdir "${NOLOG}/block-log.jsonl"
own_case "$NOLOG" "[title:row] 2 → a row that can't be written does not change the refusal" \
  "gh issue create --title \"${TP}\" --body x" 2 "BLOCK-GH-PATH-001\\] BLOCKED: .*Where: title\\."

set_mode off
title_case "[title:alone] 7 → off: no report and no row" \
  "gh issue create --title \"${TP}\" --body x" 0 quiet rows=0

# --- MISSING JQ regression (GHSA-9cjm-v22x-4x33) ---
# jq resolution now lives in the shared helper lib/dep-resolve.sh, so to simulate a
# missing jq we sandbox BOTH files into a temp dir: the hook + a COPY of the helper
# whose three jq candidate paths are sed'd to nonexistent. This hook is mode-gated
# and ships warn, so missing-jq fails CLOSED (exit 2) ONLY in enforce; warn/off
# degrade to exit 0. A missing helper is a deployment-integrity failure → exit 2
# regardless of mode.
SBOX="$(mktemp -d)"
/bin/mkdir -p "${SBOX}/lib"
/bin/cp "$HOOK" "${SBOX}/block-gh-path-leak.sh"
/bin/cp "${HOOK_DIR}/../deploy/tools/path-leak-patterns.sh" "${SBOX}/path-leak-patterns.sh" 2>/dev/null || true
/usr/bin/sed -e 's#/usr/bin/jq#/nonexistent/usr/bin/jq#' \
             -e 's#/opt/homebrew/bin/jq#/nonexistent/opt/homebrew/bin/jq#' \
             -e 's#/usr/local/bin/jq#/nonexistent/usr/local/bin/jq#' \
             "${HOOK_DIR}/lib/dep-resolve.sh" > "${SBOX}/lib/dep-resolve.sh"

# sbox_case <name> <mode> <extra-env> <expected_exit> [pattern]
sbox_case() {
  local name="$1" smode="$2" xenv="$3" expected_exit="$4" pattern="${5:-}"
  # The sandboxed hook reads its OWN mode file from the sandbox HOOK_DIR. Writing
  # ${SBOX}/.mode here would leave every mode case silently testing nothing and the
  # enforce case passing for the wrong reason (the in-script default, not the file).
  /usr/bin/printf '%s' "$smode" > "${SBOX}/.gh-path-leak-mode"
  local cmd="gh issue create --title T --body-file ${WORK}/leak_machine.md"
  local payload; payload="$("$JQ" -n --arg c "$cmd" '{tool_name:"Bash",tool_input:{command:$c}}')"
  local tmp; tmp="$(/usr/bin/mktemp)"; local rc=0
  /usr/bin/printf '%s' "$payload" | /usr/bin/env $xenv /bin/bash "${SBOX}/block-gh-path-leak.sh" 2>"$tmp" >/dev/null || rc="$?"
  local err; err="$(/bin/cat "$tmp")"; /bin/rm -f "$tmp"
  local ok=1
  [ "$rc" != "$expected_exit" ] && ok=0
  [ -n "$pattern" ] && ! /usr/bin/printf '%s' "$err" | /usr/bin/grep -qE "$pattern" && ok=0
  if [ "$ok" = 1 ]; then /usr/bin/printf 'PASS: %s\n' "$name"; PASS=$((PASS+1));
  else /usr/bin/printf 'FAIL: %s (expected_exit=%s actual=%s)\n  stderr: %s\n' "$name" "$expected_exit" "$rc" "$err"; FAIL=$((FAIL+1)); fi
}

sbox_case "missing-jq enforce: fail CLOSED (exit 2)" enforce "" 2 "DEPENDENCY-MISSING.*fail-closed"
sbox_case "missing-jq warn: degrade (exit 0)"        warn    "" 0 "DEPENDENCY-MISSING.*degraded"
sbox_case "missing-jq off: degrade (exit 0)"         off     "" 0 "DEPENDENCY-MISSING.*degraded"
sbox_case "missing-jq + CLAUDE_HOOK_BYPASS: exit 0"  enforce "CLAUDE_HOOK_BYPASS=1" 0

# Missing helper entirely → MODE-COUPLED, like the jq gate above it. enforce denies;
# warn/off degrade with the notice still on stderr, because an unusable helper must not
# block harder than a rule match would and in warn/off a match does not block.
/bin/rm -f "${SBOX}/lib/dep-resolve.sh"
sbox_case "missing-helper enforce: fail CLOSED (exit 2)" enforce "" 2 "LIB-MISSING.*fail-closed"
sbox_case "missing-helper warn: degrade (exit 0)"        warn    "" 0 "LIB-MISSING.*degraded"
sbox_case "missing-helper off: degrade (exit 0)"         off     "" 0 "LIB-MISSING.*degraded"

# A stale helper that also redefines get_mode must not choose the guard's own verdict.
# The guard sources the helper inside its own condition, so it is in the shell by the
# time the failure branch runs; the mode is snapshotted readonly above the guard so a
# sourced definition cannot overwrite it. Disk says enforce → must still deny.
/usr/bin/head -78 "${HOOK_DIR}/lib/dep-resolve.sh" > "${SBOX}/lib/dep-resolve.sh"
/usr/bin/printf 'get_mode() { /usr/bin/printf "off"; }\n' >> "${SBOX}/lib/dep-resolve.sh"
sbox_case "stale helper redefining get_mode + enforce: still fail CLOSED (readonly snapshot)" \
  enforce "" 2 "LIB-MISSING.*fail-closed"
/bin/rm -rf "$SBOX"

/usr/bin/printf '\nTotal: %d  PASS: %d  FAIL: %d\n' "$((PASS + FAIL))" "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ] || exit 1
