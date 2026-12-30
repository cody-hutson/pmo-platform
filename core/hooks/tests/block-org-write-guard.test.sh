#!/bin/bash
# tests/block-org-write-guard.test.sh — synthetic PreToolUse tests for block-org-write-guard.sh.
#
# Every arm sends one payload and checks the exit code and the one log row it should (or should
# not) leave: rule, reason and cause. Each arm sets its own workspace root, governed root,
# working directory, protection list and hook folder, so no arm passes because of a setting made
# for all of them. After the last arm, everything the hook printed or logged is searched for the
# fixtures' organization ids, entries, paths and commands: none may appear.
#
# HERMETIC: the sandbox mirrors the deployed layout. No arm reads a real workspace, list,
# roster or operator config, and nothing is written outside the sandbox. Organization ids,
# people and entries are invented. The sandbox is a mktemp folder and is left for the system to
# clear: this suite deletes nothing.
#
# Summary line, the test-runner contract: "Total: N  PASS: N  FAIL: N".

set -u

SRC_HOOK_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
REPO_ROOT="$(cd "${SRC_HOOK_DIR}/../.." && pwd -P)"
# The source checkout, for the arms that read a file the hook runtime does not carry. In the
# layout CI builds, setup-ci-layout.sh writes the checkout's path beside the suites.
CHECKOUT=""
if [ -r "${SRC_HOOK_DIR}/tests/.source-repo-root" ]; then IFS= read -r CHECKOUT < "${SRC_HOOK_DIR}/tests/.source-repo-root" || true; fi
[ -n "$CHECKOUT" ] || CHECKOUT="$REPO_ROOT"
JQ="/usr/bin/jq"; [ -x "$JQ" ] || JQ="$(command -v jq)"
PY="/usr/bin/python3"
HOOK_FILE="block-org-write-guard.sh"

[ -x "${SRC_HOOK_DIR}/${HOOK_FILE}" ] || { echo "FAIL: hook not executable"; echo "Total: 1  PASS: 0  FAIL: 1"; exit 1; }

SB="$(cd "$(mktemp -d)" && pwd -P)"

PASS=0; FAIL=0
ok()  { printf 'PASS: %s\n' "$1"; PASS=$((PASS+1)); }
bad() { printf 'FAIL: %s\n  %s\n' "$1" "$2"; FAIL=$((FAIL+1)); }

# ==========================================================================
# THE HOOK FOLDERS. Each dependency is taken as the hook takes it: the deployed copy first,
# then the source tree.
# ==========================================================================
first_of() { local f; for f in "$@"; do [ -f "$f" ] && { printf '%s' "$f"; return 0; }; done; return 1; }

mk_hooks() {   # NAME [WITHOUT] — a deployed-layout hook folder, less the one lib file WITHOUT
  local h="${SB}/$1/.claude/hooks" f
  mkdir -p "${h}/lib"
  cp "${SRC_HOOK_DIR}/${HOOK_FILE}" "$h/"
  for f in dep-resolve.sh scope-guard.sh master-enable.sh org-scan.sh; do
    [ "$f" = "${2:-}" ] || cp "${SRC_HOOK_DIR}/lib/$f" "${h}/lib/"
  done
  for f in org-scan.py resolve-path-organization.py compose-portfolio.py _frontmatter.py; do
    [ "$f" = "${2:-}" ] || cp "$(first_of "${SRC_HOOK_DIR}/lib/$f" "${REPO_ROOT}/core/deploy/tools/$f")" "${h}/lib/$f"
  done
  cp "$(first_of "${SRC_HOOK_DIR}/lib-instance-path.sh" "${REPO_ROOT}/core/deploy/lib-instance-path.sh")" "${h}/lib-instance-path.sh"
  printf '# suite allowlist\nverified false positive\nOnly Entry Holdings\nCaf\xc3\xa9 Only Entry Hall\n2_OrgB-Only_\n' > "${SB}/$1/.claude/scope-segregation-allowlist.txt"
}
mk_hooks full
mk_hooks no-mode
mk_hooks no-module org-scan.py
mk_hooks no-lib org-scan.sh
mk_hooks no-resolver resolve-path-organization.py
mk_hooks new-code
printf '\nEXIT_CODES[("moved", None)] = 21\n' >> "${SB}/new-code/.claude/hooks/lib/resolve-path-organization.py"
mk_hooks no-log
mkdir "${SB}/no-log/.claude/hooks/org-write-guard-warn-log.jsonl" "${SB}/no-log/.claude/hooks/block-log.jsonl"
mk_hooks no-cache
printf 'a file where the compiled-file folder would go\n' > "${SB}/no-cache/.claude/hooks/lib/__pycache__"
mk_hooks two-lines org-scan.py
printf 'print("allow\\t-\\t-\\t-\\t-\\nallow\\t-\\t-\\t-\\t-")\n' > "${SB}/two-lines/.claude/hooks/lib/org-scan.py"
mk_hooks stub org-scan.py
cat > "${SB}/stub/.claude/hooks/lib/org-scan.py" <<'PY'
import pathlib
with open(pathlib.Path(__file__).with_name("calls"), "a") as f:
    f.write("call\n")
print("allow\t-\tstub\t-\t-")
PY
CALLS="${SB}/stub/.claude/hooks/lib/calls"

# ==========================================================================
# THE WORLDS: a workspace with none, one, one closed, one active beside one closed, and four
# organizations.
# ==========================================================================
put() { mkdir -p "$(dirname "$1")"; printf '%s' "$2" > "$1"; }   # FILE TEXT

org_text() {   # ID STATE
  printf -- '---\nentity_type: Organization\norganization_id: %s\ndisplay_name: "Organization %s"\nlifecycle_state: %s\nowned_paths:\n  - "repos/%s-repo"\nprotection:\n  - value: "an entry"\n    confidence: fuzzy\n---\n\nAbout this organization.\n' "$1" "$1" "$2" "$1"
}
port_text() { printf -- '---\nentity_type: Portfolio\nportfolio_id: %s\nname: "A portfolio"\nlifecycle_state: active\n%s---\n\nText.\n' "$1" "${2:+owner_org_id: $2
}"; }
proj_text() { printf -- '---\nentity_type: Project\nproject_id: %s\ntitle: "A project"\nportfolio_id: %s\n---\n\nText.\n' "$1" "$2"; }
person_text() { printf -- '---\nentity_type: Person\nperson_id: %s\nfull_name: "Example Person"\n%s---\n\nFirst line.\n' "$1" "${2:+owner_org_id: $2
}"; }

mk_world() {   # NAME ORGS("id:state ...")
  local ops="${SB}/$1/projects" o
  mkdir -p "${ops}/_pmo" "${SB}/$1/pmo-platform/core"
  for o in $2; do put "${ops}/_config/${o%%:*}.md" "$(org_text "${o%%:*}" "${o##*:}")"; done
  put "${ops}/_pmo/meetings/weekly.md" $'---\ntitle: Weekly\n---\n\nFirst line.\n'
  put "${ops}/_pmo/people/pat.md"   "$(person_text pat org-a)"
  put "${ops}/_pmo/people/quinn.md" "$(person_text quinn '"org-a"')"
  put "${ops}/_pmo/people/cam.md"   "$(person_text cam org-c)"
  put "${ops}/_pmo/people/dana.md"  "$(person_text dana org-d)"
  put "${ops}/proj-a/PROJECT.md" "$(proj_text proj-a port-a)"
  put "${ops}/proj-a/notes.md" $'First line.\nSecond line.\n'
  put "${SB}/$1/pmo-platform/core/page.md" $'First line.\n'
}
mk_world w0 ""
mk_world w1 "org-a:active"
mk_world w1c "org-c:closed"
mk_world w2c "org-a:active org-c:closed"
mk_world w4 "org-a:active org-b:active org-c:closed org-d:archived"
for w in w1 w4; do
  put "${SB}/$w/projects/_config/port-a.md"  "$(port_text port-a org-a)"
  put "${SB}/$w/projects/_config/port-a2.md" "$(port_text port-a2 org-a)"
done
OPS4="${SB}/w4/projects"
put "${OPS4}/_config/port-b.md" "$(port_text port-b org-b)"
put "${OPS4}/_config/port-u.md" "$(port_text port-u)"
put "${OPS4}/_config/prog.md" $'---\nentity_type: Program\nprogram_id: prog\nportfolio_id: port-a\n---\n\nText.\n'
put "${OPS4}/_config/page.md" $'First line.\n'
put "${OPS4}/_config/CORRECTIONS.md" $'First line.\n'
for p in b:port-b u:port-u; do
  put "${OPS4}/proj-${p%%:*}/PROJECT.md" "$(proj_text "proj-${p%%:*}" "${p##*:}")"
  put "${OPS4}/proj-${p%%:*}/notes.md" $'First line.\n'
done
put "${OPS4}/proj-x/PROJECT.md" "$(proj_text proj-x 'port-a # moved')"
put "${OPS4}/proj-x/notes.md" $'First line.\n'
put "${OPS4}/proj-a/held.md" $'First line.\nThe OrgB Only Entry was here before.\nLast line.\n'
put "${OPS4}/proj-a/crlf.md" $'First line.\r\nSecond line.\r\nThe OrgB Second Entry stays.\r\n'
put "${OPS4}/proj-a/nb.ipynb" '{"cells":[{"id":"c1","cell_type":"markdown","source":["Old cell\n","The OrgB Second Entry stays."]}]}'
put "${OPS4}/proj-a/half.md" $'The OrgB Only\nSecond line.\n'
put "${OPS4}/proj-a/split.md" $'The OrgB Only\nEntry was here before.\nLast line.\n'
put "${OPS4}/proj-a/three.md" $'First line.\nMiddle line.\nLast line.\n'
put "${OPS4}/proj-a/gap.md" $'The OrgB Only\nMiddle line.\nEntry was here before.\n'
OUT="${SB}/outside"; put "${OUT}/file.md" $'First line.\n'
put "${OUT}/half.md" $'The OrgB Only\r\nSecond line.\r\n'

LIST="${SB}/list.txt"
cat > "$LIST" <<'TXT'
# A tagged list. Comment and blank lines are not entries.

# protection: organization=org-a confidence=high
OrgA Only Entry
Held By Both
# protection: organization=org-b confidence=high
OrgB Only Entry
OrgB Second Entry
Held By Both
# protection: organization=org-b confidence=fuzzy
orgb nickname
# protection: organization=org-c confidence=high
OrgC Only Entry
# protection: organization=neutral confidence=high
Neutral Only Entry
TXT
grep -v '^# protection:' "$LIST" > "${SB}/untagged.txt"
# The list of an install with one organization. It holds the other entries too, so an arm there
# proves that nothing was looked for, not that nothing was listed.
ONE_LIST="${SB}/one.txt"
printf '# protection: organization=org-a confidence=high\nOrgA Only Entry\nOrgB Only Entry\n# protection: organization=org-a confidence=fuzzy\norgb nickname\n' > "$ONE_LIST"
# Lists with one header line that fails the grammar, each in its own way.
printf '# protection: organization=org-b confidence=high\nOrgB Only Entry\n# protection: organization=org-c confidence=High\nOrgC Only Entry\n' > "${SB}/malformed.txt"
printf '# protection: organization=org-b confidence=high\nOrgB Only Entry\n  #Protection :organization=org-c confidence=high\nOrgC Only Entry\n' > "${SB}/malformed-near.txt"
# Organization B holds Organization A's own name with another spacing, and each holds an entry
# with no word in it.
printf '# protection: organization=org-a confidence=high\nOrgA Only Entry\n\xc2\xa0\n# protection: organization=org-b confidence=high\nOrgA  Only Entry\n\xc2\xa0\nOrgB Only Entry\n' > "${SB}/spacing.txt"
printf '# protection: organization=org-b confidence=fuzzy\norgb nic\xe2\x84\xaaname\n' > "${SB}/kelvin.txt"
# An entry with no ASCII letter in it, last in the list.
printf '# protection: organization=org-b confidence=high\nOrgB Only Entry\n\xce\x9f\xce\x94\xce\x9f\xce\xa3\n' > "${SB}/greek.txt"

# ==========================================================================
# PAYLOADS AND THE ARM
# ==========================================================================
p_write() { "$JQ" -nc --arg f "$1" --arg c "$2" '{tool_name:"Write",tool_input:{file_path:$f,content:$c}}'; }
p_edit()  { "$JQ" -nc --arg f "$1" --arg o "$2" --arg n "$3" '{tool_name:"Edit",tool_input:{file_path:$f,old_string:$o,new_string:$n}}'; }
p_multi() { "$JQ" -nc --arg f "$1" --arg o "$2" --arg n "$3" '{tool_name:"MultiEdit",tool_input:{file_path:$f,edits:[{old_string:$o,new_string:$n}]}}'; }
p_cell()  { "$JQ" -nc --arg f "$1" --arg s "$2" '{tool_name:"NotebookEdit",tool_input:{notebook_path:$f,cell_id:"c1",new_source:$s}}'; }
p_bash()  { "$JQ" -nc --arg c "$1" '{tool_name:"Bash",tool_input:{command:$c}}'; }
p_panel() { "$JQ" -nc --arg c "$1" --arg d "${2:-}" '{tool_name:"mcp__terminal__run_in_terminal",tool_input:({command:$c} + (if $d == "" then {} else {cwd:$d} end))}'; }
# long_write PATH LINES LAST — a Write of LINES lines whose letters take two, three and four bytes, then
# LAST. The numbers of three of the letters hold the number of a line break. 30000 lines are 1 MB.
long_write() {
  "$PY" - "$@" <<'PY'
import json, sys
path, lines, last = sys.argv[1], int(sys.argv[2]), sys.argv[3]
text = "\u00e9 \u010a \u0a0a \U0001f60a, an ordinary line.\n" * lines + last + "\n"
print(json.dumps({"tool_name": "Write", "tool_input": {"file_path": path, "content": text}}))
PY
}
# A UTF-8 locale of this machine, in which the shell counts such a letter as one. Empty when it has none.
UTF8=""
for l in C.UTF-8 en_US.UTF-8; do
  if [ "$(LC_ALL="$l" /bin/bash -c 'x="$(printf "\303\251")"; echo "${#x}"' 2>/dev/null)" = 1 ]; then UTF8="$l"; break; fi
done

# The settings an arm runs under. arm() puts the defaults back afterwards.
# With no list named, the world with four organizations gets the full one and any other ONE_LIST.
defaults() { WORLD=w4; HOOKS=full; CASE_LIST=""; CASE_CWD=""; CASE_ENV=""; CASE_RAW=""; }
defaults
ALL_OUTPUT="${SB}/all-output"; : > "$ALL_OUTPUT"
rows() { "$JQ" -r '"\(.rule | sub("BLOCK-ORG-WRITE-"; "")) \(.reason) \(.cause)"' "$1"; }

# arm NAME MODE EXPECT PAYLOAD — EXPECT is "0" (allowed: no row, nothing printed) or
# "<exit> <rule> <reason> <cause>" (one row: in the warn log for exit 0, the block log for 2).
# MODE "-" leaves the hook folder's mode file as it is.
arm() {
  local name="$1" mode="$2" want="$3" payload="$4" rc=0 got n
  local h="${SB}/${HOOKS}/.claude/hooks" ws="${SB}/${WORLD}"
  local warned="${h}/org-write-guard-warn-log.jsonl" blocked="${h}/block-log.jsonl"
  if [ -z "$CASE_LIST" ]; then if [ "$WORLD" = w4 ]; then CASE_LIST="$LIST"; else CASE_LIST="$ONE_LIST"; fi; fi
  # CASE_RAW sends the payload as it is spelled; jq would turn a JSON escape into its letter.
  if [ -z "$CASE_RAW" ]; then payload="$(printf '%s' "$payload" | "$JQ" -c --arg d "${CASE_CWD:-$ws}" '. + {cwd:$d}')"; fi
  : > "$warned"; : > "$blocked"
  [ "$mode" = - ] || printf '%s' "$mode" > "${h}/.org-write-guard-mode"
  # shellcheck disable=SC2086
  printf '%s' "$payload" | env -u CLAUDE_HOOK_BYPASS HOME="${SB}/home" CLAUDE_WORKSPACE_ROOT="$ws" \
    PMO_SCOPE_GUARD_ROOT="$ws" PMO_PLATFORM_CONFIG_ROOT="${SB}/home/config" \
    PMO_LOCALIZED_NEEDLES="$CASE_LIST" $CASE_ENV /bin/bash "${h}/${HOOK_FILE}" > "${SB}/out" 2> "${SB}/err" || rc=$?
  cat "${SB}/out" "${SB}/err" "$warned" "$blocked" >> "$ALL_OUTPUT"
  got="$rc"
  if [ -s "$warned" ]; then got="${got} $(rows "$warned")"; [ "$rc" = 0 ] || got="${got} (warn row beside a refusal)"; fi
  if [ -s "$blocked" ]; then got="${got} $(rows "$blocked")"; [ "$rc" = 2 ] || got="${got} (block row without a refusal)"; fi
  n="$(wc -c < "${SB}/err" | tr -d ' ')"
  if [ "$want" = 0 ] && [ "$n" != 0 ]; then got="${got} (printed ${n} bytes)"; fi
  if [ "$want" != 0 ] && [ "$n" = 0 ]; then got="${got} (printed nothing)"; fi
  if [ "$got" = "$want" ]; then ok "$name"; else bad "$name" "want [${want}] got [${got}] $(cut -c 1-300 "${SB}/err")"; fi
  defaults
}
# counted NAME WANT WORLD CWD PAYLOAD — with a scan core that only counts its starts, the hook
# allows the call and starts the core WANT times.
counted() {
  local n; : > "$CALLS"
  HOOKS=stub; WORLD="$3"; CASE_CWD="$4"
  arm "$1 with a counting scan core" enforce 0 "$5"
  n="$(wc -l < "$CALLS" | tr -d ' ')"
  if [ "$n" = "$2" ]; then ok "$1 starts the scan core $2 time(s)"; else bad "$1 starts the scan core $2 time(s)" "started ${n} time(s)"; fi
}
uncounted() { counted "$1" 0 "$2" "$3" "$4"; }
# says NAME TEXT — the arm before this one printed TEXT.
says() { if grep -qF -e "$2" "${SB}/err"; then ok "$1"; else bad "$1" "printed: $(cut -c 1-300 "${SB}/err")"; fi; }

B_HIGH='The OrgB Only Entry is new here.'
HIGH="2 003 cross-high -"

echo "===== AC-1: registration ====="
SETTINGS="${CHECKOUT}/core/settings.json.template"
REG="$("$JQ" -r --arg h "${HOOK_FILE}" '[.hooks.PreToolUse[] | select(any(.hooks[]; .command | contains($h))) | .matcher] | sort | join(" ")' "$SETTINGS" 2>/dev/null)"
if [ "$REG" = "Bash Edit MultiEdit NotebookEdit Write mcp__terminal__run_in_terminal" ]; then ok "[1-matchers] the settings template registers the guard on its six matchers"
else bad "[1-matchers] the settings template registers the guard on its six matchers" "got [${REG}]"; fi
ONLY="$("$JQ" -r --arg h "${HOOK_FILE}" '[.hooks.PreToolUse[] | select(.matcher == "MultiEdit" or .matcher == "NotebookEdit" or .matcher == "mcp__terminal__run_in_terminal") | .hooks[].command | contains($h)] | "\(length) \(all)"' "$SETTINGS" 2>/dev/null)"
if [ "$ONLY" = "3 true" ]; then ok "[1-only] the three matchers only this guard needs carry only this guard"
else bad "[1-only] the three matchers only this guard needs carry only this guard" "got [${ONLY}]"; fi
if grep -q '^readonly MASTER_ENABLE_CLASS="security"$' "${SRC_HOOK_DIR}/${HOOK_FILE}" &&
   grep -q 'c60_secset=.*block-org-write-guard' "${CHECKOUT}/core/deploy/deploy.sh"; then
  ok "[1-class] the guard is in the security class, in its own source and in deploy check 60's set"
else bad "[1-class] the guard is in the security class, in its own source and in deploy check 60's set" "one of the two does not name it"; fi

echo "===== AC-2: what a write introduces ====="
arm "[2-block] another organization's high entry, Edit, warn" warn "$HIGH" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "$B_HIGH")"
arm "[2-block-write] the same by Write" warn "$HIGH" "$(p_write "${OPS4}/proj-a/new.md" "$B_HIGH")"
arm "[2-block-multiedit] the same by MultiEdit" warn "$HIGH" "$(p_multi "${OPS4}/proj-a/notes.md" "Second line." "$B_HIGH")"
arm "[2-notebook] the same by NotebookEdit" warn "$HIGH" "$(p_cell "${OPS4}/proj-a/nb.ipynb" "$B_HIGH")"
arm "[2-notebook-held] a cell line that was already there" warn 0 "$(p_cell "${OPS4}/proj-a/nb.ipynb" $'New cell\nThe OrgB Second Entry stays.')"
arm "[2-crlf] an Edit whose text spans a CRLF line end" warn "$HIGH" "$(p_edit "${OPS4}/proj-a/crlf.md" $'line.\nSecond line.' "$B_HIGH")"
arm "[2-crlf-held] an Edit of such a file that keeps the line that was there" warn 0 "$(p_edit "${OPS4}/proj-a/crlf.md" $'Second line.\nThe OrgB Second Entry stays.' $'New line.\nThe OrgB Second Entry stays.')"
HOOKS=no-mode; arm "[2-mode-absent] no mode file reads as warn" - "0 004 cross-fuzzy -" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "the orgb nickname")"
arm "[2-warn-fuzzy] a fuzzy entry at warn" warn "0 004 cross-fuzzy -" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "the OrgB Nickname")"
arm "[2-enforce-fuzzy] a fuzzy entry at enforce" enforce "2 004 cross-fuzzy -" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "the orgb nickname")"
arm "[2-mode-space] a mode file whose word ends in a carriage return" $'enforce\r\n' "2 004 cross-fuzzy -" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "the orgb nickname")"
arm "[2-mode-space] a mode file whose word ends in a space" "enforce " "2 004 cross-fuzzy -" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "the orgb nickname")"
arm "[2-high-wins] a fuzzy line before a high one" warn "$HIGH" "$(p_write "${OPS4}/proj-a/new.md" "the orgb nickname"$'\n'"$B_HIGH")"
arm "[2-warn-neutral] an entry at a neutral page" warn "0 005 neutral -" "$(p_edit "${OPS4}/_config/page.md" "First line." "$B_HIGH")"
arm "[2-corrections] an entry in the program-wide corrections file" warn "0 005 neutral program-corrections" "$(p_edit "${OPS4}/_config/CORRECTIONS.md" "First line." "$B_HIGH")"
arm "[2-warn-unplaceable] an entry in a project whose portfolio key is polluted" warn "0 005 unplaceable polluted" "$(p_edit "${OPS4}/proj-x/notes.md" "First line." "$B_HIGH")"
arm "[2-enforce-unplaceable] the same at enforce" enforce "2 005 unplaceable polluted" "$(p_edit "${OPS4}/proj-x/notes.md" "First line." "$B_HIGH")"
arm "[2-unassigned] an entry in a record nobody owns" warn "0 005 unassigned existing" "$(p_edit "${OPS4}/_pmo/meetings/weekly.md" "First line." "$B_HIGH")"
arm "[2-unassigned-create] an entry in a new file of a project nobody owns" warn "0 005 unassigned create" "$(p_write "${OPS4}/proj-u/new.md" "$B_HIGH")"
arm "[2-outside-root] an entry in a file outside the workspace" warn "0 005 unplaceable outside-root" "$(p_edit "${OUT}/file.md" "First line." "$B_HIGH")"
arm "[2-outside-kelvin] an outside entry spelled with a letter that folds into ASCII" warn "0 005 unplaceable outside-root" "$(p_edit "${OUT}/file.md" "First line." $'the orgb nic\xe2\x84\xaaname')"
arm "[2-workspace] an entry in a platform file" warn "0 005 neutral -" "$(p_edit "${SB}/w4/pmo-platform/core/page.md" "First line." "$B_HIGH")"
arm "[2-pre-existing] an unrelated Edit of a file that already holds an entry" warn 0 "$(p_edit "${OPS4}/proj-a/held.md" "Last line." "Another line.")"
arm "[2-pre-existing-write] a Write that keeps the line that was there" warn 0 "$(p_write "${OPS4}/proj-a/held.md" $'New first line.\nThe OrgB Only Entry was here before.\n')"
arm "[2-second-copy] a second copy of that line is introduced" warn "$HIGH" "$(p_write "${OPS4}/proj-a/held.md" $'The OrgB Only Entry was here before.\nThe OrgB Only Entry was here before.\n')"
arm "[2-own] the destination organization's own entry" enforce 0 "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "The OrgA Only Entry.")"
arm "[2-shared] an entry two organizations hold" enforce 0 "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "The Held By Both.")"
arm "[2-neutral-entry] an entry of the list's neutral block" enforce 0 "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "The Neutral Only Entry.")"
arm "[2-allowlisted] a line the allowlist exempts" enforce 0 "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "$B_HIGH verified false positive")"
arm "[2-clean] an ordinary Edit" enforce 0 "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "A new second line.")"
arm "[2-long] the entry on line 1 of a 300 KiB file" warn "$HIGH" \
  "$({ printf '{"tool_name":"Write","tool_input":{"file_path":"%s","content":"%s' "${OPS4}/proj-a/new.md" "$B_HIGH"; "$PY" -c 'print("\\npadding padding padding" * 13000, end="")'; printf '"}}'; })"

echo "===== AC-2: how an entry may be spaced ====="
NBSP=$'\xc2\xa0'
new_page() { p_write "${OPS4}/proj-a/new.md" "$1"; }
arm "[2-wrapped] an entry wrapped onto the next line" warn "$HIGH" "$(new_page $'A note on the OrgB Only\nEntry and more.')"
arm "[2-wrapped-each] each word on its own line" warn "$HIGH" "$(new_page $'OrgB\nOnly\nEntry')"
arm "[2-wrapped-indented] wrapped inside a list item" warn "$HIGH" "$(new_page $'- A note on the OrgB Only\n  Entry and more.')"
arm "[2-wrapped-quote] wrapped inside a block quote" warn "$HIGH" "$(new_page $'> A note on the OrgB Only\n> Entry and more.')"
arm "[2-wrapped-crlf] wrapped at a CRLF line end" warn "$HIGH" "$(new_page $'A note on the OrgB Only\r\nEntry and more.\r\n')"
arm "[2-wrapped-fuzzy] a fuzzy entry of two words, wrapped" warn "0 004 cross-fuzzy -" "$(new_page $'a note on the orgb\nnickname and more.')"
arm "[2-inside-word] its first and last words inside longer words" warn "$HIGH" "$(new_page "The MyOrgB Only Entryway.")"
arm "[2-double-space] two spaces between its words" warn "$HIGH" "$(new_page "The OrgB  Only Entry.")"
arm "[2-nbsp] a no-break space between its words" warn "$HIGH" "$(new_page "The OrgB${NBSP}Only Entry.")"
arm "[2-tab] a tab between its words" warn "$HIGH" "$(new_page $'The OrgB\tOnly Entry.')"
arm "[2-gap-blank] a blank line between its words" enforce 0 "$(new_page $'The OrgB Only\n\nEntry and more.')"
arm "[2-gap-quote-blank] a blank quoted line between its words" enforce 0 "$(new_page $'> The OrgB Only\n>\n> Entry and more.')"
arm "[2-gap-bullet] a new list item between its words" enforce 0 "$(new_page $'- The OrgB Only\n- Entry and more.')"
arm "[2-gap-heading] a new heading between its words" enforce 0 "$(new_page $'The OrgB Only\n# Entry and more.')"
arm "[2-half-held] the first half was already in the file" warn "$HIGH" "$(p_edit "${OPS4}/proj-a/half.md" "Second line." "Entry and more.")"
arm "[2-split-held] an unrelated Edit beside a wrapped entry that was there" enforce 0 "$(p_edit "${OPS4}/proj-a/split.md" "Last line." "Another line.")"
arm "[2-split-held-copy] an Edit that adds a second copy of one of its lines" enforce 0 "$(p_edit "${OPS4}/proj-a/split.md" "Last line." "Entry was here before.")"
arm "[2-rewrapped] an entry that was there on one line, now on two" warn "$HIGH" "$(p_edit "${OPS4}/proj-a/held.md" "OrgB Only Entry" $'OrgB Only\nEntry')"
arm "[2-apart] two new lines with an old one between them" enforce 0 "$(p_write "${OPS4}/proj-a/three.md" $'The OrgB Only\nMiddle line.\nEntry and more.\n')"
arm "[2-delete-joins] an Edit that adds no line and only deletes the one between two halves" enforce 0 "$(p_edit "${OPS4}/proj-a/gap.md" $'Middle line.\n' "")"
arm "[2-apart-unapplied] two new texts of a MultiEdit that does not match the file" enforce 0 "$("$JQ" -nc --arg f "${OPS4}/proj-a/three.md" '{tool_name:"MultiEdit",tool_input:{file_path:$f,edits:[{old_string:"absent",new_string:"The OrgB Only"},{old_string:"absent",new_string:"Entry and more."}]}}')"
arm "[2-allow-line] a wrapped entry, one of its lines exempt" enforce 0 "$(new_page $'The OrgB Only\nEntry, a verified false positive.')"
arm "[2-allow-joined] an exempt phrase that is wrapped with the entry" enforce 0 "$(new_page $'- The OrgB Only\n  Entry Holdings report.')"
OUTSIDE="0 005 unplaceable outside-root"
arm "[2-outside-wrapped] a wrapped entry in a file outside the workspace" warn "$OUTSIDE" "$(p_edit "${OUT}/file.md" "First line." $'> The OrgB Only\n> Entry and more.')"
arm "[2-outside-half] an outside file, CRLF, that already held the first word" warn "$OUTSIDE" "$(p_edit "${OUT}/half.md" $'Only\nSecond line.' $'Only\nEntry and more.')"
CASE_LIST="${SB}/kelvin.txt"; arm "[2-outside-kelvin-list] an outside entry the list spells with that letter" warn "$OUTSIDE" "$(p_edit "${OUT}/file.md" "First line." "the orgb nickname")"
CASE_LIST="${SB}/greek.txt"; arm "[2-outside-no-ascii] an outside entry with no ASCII letter in it" warn "$OUTSIDE" "$(p_edit "${OUT}/file.md" "First line." $'\xce\xbf\xce\xb4\xce\xbf\xcf\x82')"
CASE_LIST="${SB}/spacing.txt"; arm "[2-own-spacing] the destination's own entry, which another organization holds with other spacing" enforce 0 "$(new_page "The OrgA Only Entry.")"
printf '# protection: organization=org-a confidence=high\nOrgA Only Entry\n# protection: organization=org-b confidence=high\nOrgA Only Entry Group\nOrgB Only Entry\n' > "${SB}/longer.txt"
CASE_LIST="${SB}/longer.txt"; arm "[2-own-longer] another organization's entry that contains one of the destination's own" enforce 0 "$(new_page "The OrgA Only Entry Group.")"
CASE_LIST="${SB}/longer.txt"; arm "[2-own-longer-control] another entry of that organization" warn "$HIGH" "$(new_page "$B_HIGH")"
# own_word and own_part WHAT OWN THEIRS: the record's organization holds OWN, another one holds THEIRS,
# and a new page carries THEIRS. An own entry that stands in THEIRS as whole words excuses it. One
# that is only part of a word there does not.
own_and() { printf '# protection: organization=org-a confidence=high\n%s\n# protection: organization=org-b confidence=high\n%s\n' "$1" "$2" > "${SB}/own.txt"; CASE_LIST="${SB}/own.txt"; }
own_word() { own_and "$2" "$3"; arm "[2-own-word] $1: '$2' excuses '$3'" enforce 0 "$(new_page "The $3 report.")"; }
own_part() { own_and "$2" "$3"; arm "[2-own-part] $1: '$2' does not excuse '$3'" warn "$HIGH" "$(new_page "The $3 report.")"; }
own_word "the first word" "Kite" "Kite Holdings"
own_word "two letters" "AM" "AM Holdings"
own_word "the last word, in another case" "am" "Kite AM"
own_word "a word after a word that holds it" "AM" "Example AM Holdings"
own_word "a letter and a digit" "A1" "A1 Holdings"
own_word "beside a hyphen" "AM" "Kite-AM Works"
own_word "beside a dot that is no domain's" "AM" "AM. Works"
own_word "beside a comma" "AM" "AM, Works"
own_word "a domain" "am.example" "am.example Unit"
own_part "the start of a word" "AM" "Amber Works"
own_part "the middle of a word" "AM" "Kite Example Holdings"
own_part "the end of a word" "AM" "Kite Team"
own_part "before a digit" "A1" "A10 Works"
own_part "after a digit" "AM" "Kite 1AM"
own_part "after an accented letter" "AM" $'\xc3\x89am Works'
own_part "after a letter and its accent" "AM" $'E\xcc\x81am Works'
own_part "after an accent no single letter holds" "AM" $'Q\xcc\x81am Works'
own_part "before an accent" "AM" $'Kite Am\xcc\xb6'
own_part "the start of a domain" "AM" "am.example"
own_part "the end of a domain" "AM" "kite.am"
own_part "a domain inside a longer one" "am.example" "mail.am.example"
own_and "AM" "Kite Example Holdings"; arm "[2-own-part] in the name of a new file" warn "$HIGH" "$(p_write "${OPS4}/proj-a/Kite-Example-Holdings.md" "Text")"
own_and "Kite Example Holdings" "AM"; arm "[2-own-inside] another organization's entry inside one of the destination's own" enforce 0 "$(new_page "The Kite Example Holdings report.")"
mk_world w-succ "org-old:archived org-b:active"
put "${SB}/w-succ/projects/_config/port-a.md" "$(port_text port-a org-a)"
put "${SB}/w-succ/projects/_config/port-b.md" "$(port_text port-b org-b)"
put "${SB}/w-succ/projects/proj-b/PROJECT.md" "$(proj_text proj-b port-b)"
put "${SB}/w-succ/projects/proj-b/notes.md" $'First line.\nSecond line.\n'
put "${SB}/w-succ/projects/_config/org-a.md" "$(org_text org-a active | sed 's/^lifecycle_state:/supersedes: org-old\n&/')"
printf '# protection: organization=org-a confidence=high\nOrgA Only Entry\nHeld By Both\n# protection: organization=org-old confidence=high\nOrgA Old Entry\nHeld By Both\n# protection: organization=org-b confidence=high\nOrgB Only Entry\n' > "${SB}/succ.txt"
WORLD=w-succ; CASE_LIST="${SB}/succ.txt"; arm "[2-successor-own] an entry of the organization the owner replaced" enforce 0 "$(p_edit "${SB}/w-succ/projects/proj-a/notes.md" "Second line." "The OrgA Old Entry.")"
WORLD=w-succ; CASE_LIST="${SB}/succ.txt"; arm "[2-successor-other] the same entry in another organization's record" warn "$HIGH" "$(p_edit "${SB}/w-succ/projects/proj-b/notes.md" "Second line." "The OrgA Old Entry.")"
WORLD=w-succ; CASE_LIST="${SB}/succ.txt"; arm "[2-successor-shared] an entry only the two of them hold, in that record" warn "$HIGH" "$(p_edit "${SB}/w-succ/projects/proj-b/notes.md" "Second line." "The Held By Both.")"
CASE_LIST="${SB}/spacing.txt"; arm "[2-no-word] an entry with no word in it hides no other entry" warn "$HIGH" "$(new_page "$B_HIGH")"

CASE_LIST="${SB}/untagged.txt"
arm "[2-list-untagged] a list with no organization tags" warn "0 007 unplaceable list-untagged" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "$B_HIGH")"
INERT="$(p_edit "${SB}/w0/projects/proj-a/notes.md" "Second line." "$B_HIGH")"
WORLD=w0; arm "[2-inert] no organization: allowed" enforce 0 "$INERT"
uncounted "[2-inert]" w0 "" "$INERT"

echo "===== Names: the file and the folders a write creates ====="
# Every path in this section that carries an entry is also listed here, one on each line. "What the
# hook says" checks that no output holds one, or a digest of one.
NAMED="${SB}/named-paths"; : > "$NAMED"
NAMES_FROM="$(wc -c < "$ALL_OUTPUT")"
named() { printf '%s\n' "$1" >> "$NAMED"; p_write "$1" "${2:-Text}"; }   # PATH [TEXT]
sha16() { printf '%s' "$1" | /usr/bin/shasum -a 256 | cut -c 1-16; }
# digested NAME WANT — the row the arm before this one left has the digest WANT.
digested() {
  local got; got="$(cat "${SB}/full/.claude/hooks/org-write-guard-warn-log.jsonl" "${SB}/full/.claude/hooks/block-log.jsonl" | "$JQ" -r .evidence_digest)"
  if [ "$got" = "$2" ]; then ok "$1"; else bad "$1" "digest [${got}]"; fi
}
A4="${OPS4}/proj-a"
IN_NAME="the name of a file or folder this write creates carries a protected entry"
put "${A4}/OrgB-Second-Entry/old.md" $'First line.\n'
put "${A4}/OrgB-Second-Entry.md" $'First line.\n'
put "${OPS4}/proj-u/OrgB-Second-Entry.md" $'First line.\n'
put "${OUT}/OrgB-Second-Entry/old.md" $'First line.\n'
printf '%s\n' "${A4}/OrgB-Second-Entry.md" "${OPS4}/proj-u/OrgB-Second-Entry.md" "${A4}/OrgB-Only-Entry-2.md" >> "$NAMED"
arm "[n-file] a new file named after another organization" warn "$HIGH" "$(named "${A4}/OrgB Only Entry.md")"
says "[n-file-said] the refusal says that the name is what carries it" "$IN_NAME"
digested "[n-file-digest] and its row has no digest" "-"
arm "[n-hyphen] its words split by hyphens" warn "$HIGH" "$(named "${A4}/orgb-only-entry.md")"
arm "[n-underscore] by underscores" warn "$HIGH" "$(named "${A4}/OrgB_Only_Entry.md")"
arm "[n-dot] by dots" warn "$HIGH" "$(named "${A4}/OrgB.Only.Entry.md")"
arm "[n-run] by runs of all of them" warn "$HIGH" "$(named "${A4}/2026-01-02 OrgB-_ Only..Entry--notes.md")"
arm "[n-inside-word] its first and last words inside longer words" warn "$HIGH" "$(named "${A4}/MyOrgB-Only-Entryway.md")"
arm "[n-capitals] capital letters separate nothing" enforce 0 "$(named "${A4}/OrgBOnlyEntry.md")"
arm "[n-folder] a new folder named after it" warn "$HIGH" "$(named "${A4}/OrgB-Only-Entry/notes.md")"
arm "[n-folder-deep] the same between two other new folders" warn "$HIGH" "$(named "${A4}/new/OrgB-Only-Entry/deep/notes.md")"
arm "[n-across] its words in two names of one path" enforce 0 "$(named "${A4}/OrgB Only/Entry.md")"
arm "[n-folder-held] an ordinary new file in a folder that has the name already" enforce 0 "$(named "${A4}/OrgB-Second-Entry/new.md")"
arm "[n-folder-held-new] a new name in that folder" warn "$HIGH" "$(named "${A4}/OrgB-Second-Entry/OrgB-Only-Entry.md")"
if [ "${A4}/orgb-second-entry" -ef "${A4}/OrgB-Second-Entry" ]; then WANT=0; else WANT="$HIGH"; fi
arm "[n-folder-case] the same folder in another case" warn "$WANT" "$(named "${A4}/orgb-second-entry/new.md")"
arm "[n-file-held] an Edit of a file that has the name already" enforce 0 "$(p_edit "${A4}/OrgB-Second-Entry.md" "First line." "Another line.")"
arm "[n-file-held-write] a Write over it" enforce 0 "$(named "${A4}/OrgB-Second-Entry.md")"
arm "[n-edit-create] an Edit that creates the file" warn "$HIGH" "$(p_edit "${A4}/OrgB-Only-Entry-2.md" "" "Text")"
arm "[n-own] the project's own organization's name" enforce 0 "$(named "${A4}/OrgA-Only-Entry/OrgA_Only_Entry.md")"
arm "[n-shared] a name two organizations hold" enforce 0 "$(named "${A4}/Held-By-Both.md")"
arm "[n-fuzzy] a fuzzy entry, warn" warn "0 004 cross-fuzzy -" "$(named "${A4}/orgb-nickname.md")"
digested "[n-fuzzy-digest] and its row has no digest" "-"
arm "[n-fuzzy] a fuzzy entry, enforce" enforce "2 004 cross-fuzzy -" "$(named "${A4}/orgb-nickname.md")"
arm "[n-both] a fuzzy name on a file whose text has a high entry" warn "$HIGH" "$(named "${A4}/orgb-nickname.md" "$B_HIGH")"
says "[n-both-said] the refusal is the text's" "the text this write introduces carries a protected entry"
arm "[n-both-name] a high name on a file whose text has a fuzzy one" warn "$HIGH" "$(named "${A4}/OrgB-Only-Entry.md" "the orgb nickname")"
digested "[n-both-name-digest] and its row has no digest" "-"
arm "[n-unassigned] a new file of a project nobody owns" warn "0 005 unassigned create" "$(named "${OPS4}/proj-u/OrgB-Only-Entry.md")"
arm "[n-platform] a new platform file" warn "0 005 neutral -" "$(named "${SB}/w4/pmo-platform/core/OrgB-Only-Entry.md")"
says "[n-platform-said] the message says that the name is what carries it" "$IN_NAME"
arm "[n-platform-enforce] the same, enforce" enforce "2 005 neutral -" "$(named "${SB}/w4/pmo-platform/core/OrgB-Only-Entry.md")"
arm "[n-outside] a new file outside the workspace" warn "$OUTSIDE" "$(named "${OUT}/OrgB-Only-Entry.md")"
arm "[n-outside-folder] a new folder outside it" warn "$OUTSIDE" "$(named "${OUT}/new/OrgB_Only_Entry/notes.md")"
arm "[n-outside-held] an ordinary new file in an outside folder that has the name already" enforce 0 "$(named "${OUT}/OrgB-Second-Entry/new.md")"
printf '# protection: organization=org-b confidence=high\nCaf\xc3\xa9 Only Entry\n' > "${SB}/accent.txt"
CASE_LIST="${SB}/accent.txt"; arm "[n-accent] an accented letter spelled as a letter and an accent" warn "$HIGH" "$(named "${A4}/"$'Cafe\xcc\x81-Only-Entry.md')"
CASE_LIST="${SB}/accent.txt"; arm "[n-accent-outside] the same outside the workspace" warn "$OUTSIDE" "$(named "${OUT}/"$'Cafe\xcc\x81-Only-Entry.md')"
# An accented letter is one letter, in a text as in a name, however the text or the list stores it.
printf '# protection: organization=org-b confidence=high\nCafe\xcc\x81 Only Entry\n' > "${SB}/accent-apart.txt"
APART=$'The Cafe\xcc\x81 Only Entry.'; WHOLE=$'The Caf\xc3\xa9 Only Entry.'
CASE_LIST="${SB}/accent.txt"; arm "[2-accent-apart] a text that stores the accent as its own character" warn "$HIGH" "$(new_page "$APART")"
digested "[2-accent-apart-digest] and its row digests the line as it is written" "$(sha16 "$APART")"
CASE_LIST="${SB}/accent-apart.txt"; arm "[2-accent-whole] a list that does, and a text that does not" warn "$HIGH" "$(new_page "$WHOLE")"
digested "[2-accent-whole-digest] and its row digests the line as it is written" "$(sha16 "$WHOLE")"
CASE_LIST="${SB}/accent.txt"; arm "[2-accent-wrapped] the same, wrapped" warn "$HIGH" "$(new_page $'> The CAFE\xcc\x81\n> only entry.')"
CASE_LIST="${SB}/accent.txt"; arm "[2-accent-outside] the same in a file outside the workspace" warn "$OUTSIDE" "$(p_edit "${OUT}/file.md" "First line." "$APART")"
CASE_LIST="${SB}/accent-apart.txt"; arm "[2-accent-outside-list] and there with the list that stores it apart" warn "$OUTSIDE" "$(p_edit "${OUT}/file.md" "First line." "$WHOLE")"
CASE_LIST="${SB}/accent.txt"; arm "[2-accent-allowed] a phrase of the allowlist that stores it the other way" enforce 0 "$(new_page $'The Cafe\xcc\x81 Only Entry Hall.')"
CASE_LIST="${SB}/accent.txt"; arm "[2-accent-none] the words without the accent" enforce 0 "$(new_page "The Cafe Only Entry.")"
arm "[2-accent-more] an entry whose last letter has an accent in the text" enforce 0 "$(new_page $'The OrgB Only Entry\xcc\x81.')"
# An entry with a dot between two letters keeps its dots. Any other reads a dot as a space.
printf '# protection: organization=org-b confidence=high\nexample.org\nOrgB Only Entry\n' > "${SB}/domain.txt"
for name in "Example organization chart.md" "example-organizer.md" "example-org.md"; do
  CASE_LIST="${SB}/domain.txt"; arm "[n-domain-other] ${name}, beside the entry example.org" enforce 0 "$(p_write "${A4}/${name}" "An Example organization chart.")"
done
for name in "notes example.org.md" "example.org/plan.md" "Example.Org-notes.md"; do
  CASE_LIST="${SB}/domain.txt"; arm "[n-domain] ${name}" warn "$HIGH" "$(named "${A4}/${name}")"
done
CASE_LIST="${SB}/domain.txt"; arm "[n-domain-text] the same entry in a text" warn "$HIGH" "$(new_page "See www.example.org today.")"
CASE_LIST="${SB}/domain.txt"; arm "[n-domain-words] an entry of words there, split by dots" warn "$HIGH" "$(named "${A4}/OrgB.Only.Entry.md")"
# One name that two organizations spell differently is one value: neither's own file is refused.
printf '# protection: organization=org-a confidence=high\nCommon-Tool\nexample.org\n--\n.\n# protection: organization=org-b confidence=high\nCommon Tool\nExample Org\nOrgB -- Only Entry\nexample.net\n' > "${SB}/spelled.txt"
printf '%s\n' "org-a:proj-a" "org-b:proj-b" > "${SB}/both"
while IFS=: read -r who proj; do
  for name in "Common-Tool guide.md" "common tool guide.md"; do
    CASE_LIST="${SB}/spelled.txt"; arm "[2-spelled-name] ${name}, in a project of ${who}" enforce 0 "$(p_write "${OPS4}/${proj}/${name}" "Text")"
  done
  CASE_LIST="${SB}/spelled.txt"; arm "[2-spelled-text] both spellings in a text there" enforce 0 "$(p_write "${OPS4}/${proj}/new.md" $'The Common-Tool.\nThe Common Tool.')"
done < "${SB}/both"
CASE_LIST="${SB}/spelled.txt"; arm "[2-spelled-domain] an organization's own domain, which another one's name resembles" enforce 0 "$(p_write "${A4}/example.org plan.md" "Text")"
CASE_LIST="${SB}/spelled.txt"; arm "[2-spelled-domain-other] that domain in the other one's project" warn "$HIGH" "$(named "${OPS4}/proj-b/example.org plan.md")"
CASE_LIST="${SB}/spelled.txt"; arm "[2-spelled-symbols] an entry of symbols alone hides no entry that has them in it" warn "$HIGH" "$(new_page "The OrgB -- Only Entry.")"
CASE_LIST="${SB}/spelled.txt"; arm "[2-spelled-dot] nor does a dot" warn "$HIGH" "$(new_page "See example.net today.")"
arm "[n-allow] a name the allowlist exempts" enforce 0 "$(named "${A4}/OrgB-Only-Entry-verified-false-positive.md")"
arm "[n-allow-folder] an exempt folder does not exempt the file in it" warn "$HIGH" "$(named "${A4}/verified false positive/OrgB-Only-Entry.md")"
arm "[n-allow-written] a phrase that is in the name only as the name is written" enforce 0 "$(named "${A4}/2_OrgB-Only_Entry-list.md")"
arm "[n-allow-written-other] the same words written otherwise" warn "$HIGH" "$(named "${A4}/2 OrgB Only Entry list.md")"
ln -s "${OUT}/OrgB-Only-Entry-3.md" "${OUT}/plain-link.md"; named "${OUT}/OrgB-Only-Entry-3.md" > /dev/null
arm "[n-link] a link with an ordinary name to a new outside file that is named after it" warn "$OUTSIDE" "$(p_write "${OUT}/plain-link.md" "Text")"
WORLD=w1; arm "[n-one-org] one organization" enforce 0 "$(named "${SB}/w1/projects/proj-a/OrgB-Only-Entry.md")"
uncounted "[n-one-org]" w1 "" "$(named "${SB}/w1/projects/proj-a/OrgB-Only-Entry.md")"
# A row that another rule leaves takes a digest of the path, unless the path holds an entry or
# nothing can say that it does not.
arm "[n-plain-row] a page nobody owns, with an ordinary path" warn "0 006 unassigned existing" "$(p_edit "${OPS4}/_pmo/meetings/weekly.md" "First line." "Another line.")"
digested "[n-plain-row-digest] has the digest of its path" "$(sha16 "${OPS4}/_pmo/meetings/weekly.md")"
arm "[n-held-row] a file nobody owns that has the name already" warn "0 006 unassigned existing" "$(p_edit "${OPS4}/proj-u/OrgB-Second-Entry.md" "First line." "Another line.")"
digested "[n-held-row-digest] has none" "-"
arm "[n-neutral-row] a new file with a name from the neutral block" warn "0 006 unassigned project-create" "$(named "${OPS4}/proj-u/Neutral-Only-Entry.md")"
digested "[n-neutral-row-digest] has none" "-"
CASE_LIST="${SB}/absent.txt"; arm "[n-no-list-row] a new file with an entry's name and no list" warn "0 007 unplaceable list-absent" "$(named "${A4}/OrgB-Only-Entry.md")"
digested "[n-no-list-row-digest] has none" "-"
HOOKS=no-module; arm "[n-no-core-row] a scan core that is missing" warn "0 007 unplaceable scan-core-unavailable" "$(named "${A4}/OrgB-Only-Entry.md")"
if [ "$("$JQ" -r .evidence_digest "${SB}/no-module/.claude/hooks/org-write-guard-warn-log.jsonl")" = - ]; then ok "[n-no-core-row-digest] has none"; else bad "[n-no-core-row-digest] has none" "it has one"; fi
if "$PY" - "${SB}/full/.claude/hooks/lib/org-scan.py" "$SB" <<'PY'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("scan", sys.argv[1])
scan = importlib.util.module_from_spec(spec); spec.loader.exec_module(scan)
needles = [("high", "OrgB Only Entry"), ("fuzzy", "orgb-only"), ("high", "OrgB  Only_Entry"), ("high", "b.example")]
got = scan.match_name("a/b OrgB_Only-Entry.md/none/orgb.only b.example/b-example", needles)
want = [(1, "high", "OrgB  Only_Entry"), (1, "high", "OrgB Only Entry"), (1, "fuzzy", "orgb-only"),
        (3, "high", "b.example"), (3, "fuzzy", "orgb-only")]
# A workspace that is not there yet, under a folder named after an entry: only what lies below it.
gone = sys.argv[2] + "/OrgB-Only-Entry/ws"
made = [scan.created_names(gone + path, root=gone + "/projects", workspace_root=gone)
        for path in ("/projects/new/file.md", "/other/file.md", "/projects")]
sys.exit(got != want
         or made != ["new/file.md", "other/file.md", ""] or scan.match_name("", needles) != [])
PY
then ok "[int1-name] a path gives one row for each entry in each of its names, and none for the part above the workspace"; else bad "[int1-name] a path gives one row for each entry in each of its names, and none for the part above the workspace" "it does not"; fi
# The sweep builds the name it tests itself with this way.
if "$PY" - "${SB}/full/.claude/hooks/lib/org-scan.py" <<'PY'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("scan", sys.argv[1])
scan = importlib.util.module_from_spec(spec); spec.loader.exec_module(scan)
entries = ("OrgB Only Entry", "OrgB", "orgb-only", "b.example", "b.example Unit", "J.P. Sample", "Sampl\u00e9.org")
sys.exit(not all(scan.match_name("x-" + "_".join(scan._name_words(entry).split()) + ".y", [("high", entry)])
                 for entry in entries))
PY
then ok "[int1-name-words] the words of any entry, joined by underscores, make a name that carries it"; else bad "[int1-name-words] the words of any entry, joined by underscores, make a name that carries it" "one does not"; fi

NAMES_TO="$(wc -c < "$ALL_OUTPUT")"
echo "===== AC-3a: records nobody owns ====="
arm "[3a] an existing page with no owner, warn" warn "0 006 unassigned existing" "$(p_edit "${OPS4}/_pmo/meetings/weekly.md" "First line." "Another line.")"
arm "[3a-enforce] the same, enforce" enforce "2 006 unassigned existing" "$(p_edit "${OPS4}/_pmo/meetings/weekly.md" "First line." "Another line.")"
SHARED="2 008 unassigned shared-create"
arm "[3a-create] a new Person with no owner" warn "$SHARED" "$(p_write "${OPS4}/_pmo/people/new.md" "$(person_text new)")"
arm "[3a-create-page] a new shared page" warn "$SHARED" "$(p_write "${OPS4}/_pmo/meetings/new.md" "Agenda")"
arm "[3a-create-system] a new System with no owner" warn "$SHARED" "$(p_write "${OPS4}/_pmo/systems/new.md" $'---\nentity_type: System\nsystem_id: new\n---\n')"
arm "[3a-create-portfolio] a new Portfolio with no owner" warn "$SHARED" "$(p_write "${OPS4}/_config/port-new.md" "$(port_text port-new)")"
arm "[3a-create-entry] a new shared page that also carries an entry" warn "$SHARED" "$(p_write "${OPS4}/_pmo/meetings/new.md" "$B_HIGH")"
arm "[3a-create-project-chain] a new file in a project nobody owns, warn" warn "0 006 unassigned project-create" "$(p_write "${OPS4}/proj-u/new.md" "Text")"
arm "[3a-create-project-chain] the same, enforce" enforce "2 006 unassigned project-create" "$(p_write "${OPS4}/proj-u/new.md" "Text")"
arm "[3a-create-inherited] a new Cross-Project Dependency page" warn "0 007 unplaceable inherited-reference" "$(p_write "${OPS4}/_pmo/dependencies/new.md" $'---\nentity_type: Cross-Project Dependency\nfrom_entity_ref: x\n---\n')"
arm "[3a-create-workstream] a new Workstream page outside its project" warn "0 007 unplaceable anchor-not-located" "$(p_write "${OPS4}/_pmo/workstreams/new.md" $'---\nentity_type: Workstream\nproject_id: proj-a\n---\n')"
arm "[3a-create-anchor] a new Decision outside a project" warn "0 007 unplaceable anchor-not-located" "$(p_write "${OPS4}/_pmo/decisions/new.md" $'---\nentity_type: Decision\n---\n')"
arm "[3a-create-placed] a new file in a project that has an owner" enforce 0 "$(p_write "${OPS4}/proj-a/new.md" "Text")"
WORLD=w1
arm "[3a-create-one-org] a new Person with no owner, one organization" enforce 0 "$(p_write "${SB}/w1/projects/_pmo/people/new.md" "$(person_text new)")"

echo "===== AC-3b: closed and archived organizations ====="
arm "[3b-closed] a record of a closed organization" warn "2 002 closed-org closed" "$(p_edit "${OPS4}/_pmo/people/cam.md" "First line." "Another line.")"
arm "[3b-archived] a record of an archived organization" warn "2 002 closed-org archived" "$(p_edit "${OPS4}/_pmo/people/dana.md" "First line." "Another line.")"
arm "[3b-owned-path] a file in a closed organization's own repository" warn "2 002 closed-org closed" "$(p_write "${SB}/w4/repos/org-c-repo/x.md" "Text")"
arm "[3b-active] a record of an active organization" enforce 0 "$(p_edit "${OPS4}/_pmo/people/pat.md" "First line." "Another line.")"
printf '# protection: organization=org-c confidence=high\nOrgC Only Entry\n' > "${SB}/only-c.txt"
WORLD=w1c; CASE_LIST="${SB}/only-c.txt"
arm "[3b-one-org] the only organization is closed" enforce 0 "$(p_edit "${SB}/w1c/projects/_pmo/people/cam.md" "First line." "Another line.")"
WORLD=w2c; CASE_LIST="$LIST"
arm "[3b-two-orgs] one active and one closed, a record of the closed one" warn "2 002 closed-org closed" "$(p_edit "${SB}/w2c/projects/_pmo/people/cam.md" "First line." "Another line.")"
WORLD=w2c; CASE_LIST="$LIST"
arm "[3b-two-orgs] one active and one closed, a record of the active one" enforce 0 "$(p_edit "${SB}/w2c/projects/_pmo/people/pat.md" "First line." "Another line.")"

echo "===== AC-3c: the owner key ====="
P1="${SB}/w1/projects/_pmo/people/pat.md"
arm "[3c-add] a new Person that names its owner" warn "2 001 key-edit add" "$(p_write "${OPS4}/_pmo/people/new.md" "$(person_text new org-b)")"
arm "[3c-change] another owner" warn "2 001 key-edit change" "$(p_edit "${OPS4}/_pmo/people/pat.md" "owner_org_id: org-a" "owner_org_id: org-b")"
arm "[3c-clear] the key removed by MultiEdit" warn "2 001 key-edit clear" "$(p_multi "${OPS4}/_pmo/people/pat.md" $'owner_org_id: org-a\n' "")"
arm "[3c-value] an Edit that names only the value" warn "2 001 key-edit change" "$(p_edit "${OPS4}/_pmo/people/pat.md" "org-a" "org-b")"
arm "[3c-unapplied] an Edit that names the key and does not match the file" warn "2 001 key-edit change" "$(p_edit "${OPS4}/_pmo/people/pat.md" "owner_org_id: org-z" "owner_org_id: org-b")"
arm "[3c-program] a Program moved to a portfolio of another organization" warn "2 001 key-edit change" "$(p_edit "${OPS4}/_config/prog.md" "portfolio_id: port-a" "portfolio_id: port-b")"
WORLD=w1; arm "[3c-one-org] a key added at one organization" warn "2 001 key-edit add" "$(p_write "${SB}/w1/projects/_pmo/people/new.md" "$(person_text new org-a)")"
WORLD=w1; arm "[3c-one-org-write-clear] a Write that drops the key at one organization" warn "2 001 key-edit clear" "$(p_write "$P1" "$(person_text pat)")"
WORLD=w1; arm "[3c-one-org-value] an Edit of the value alone at one organization" warn "2 001 key-edit change" "$(p_edit "$P1" "org-a" "org-b")"
arm "[3c-noop] an unrelated Edit of a keyed record" enforce 0 "$(p_edit "${OPS4}/_pmo/people/pat.md" "First line." "Another line.")"
arm "[3c-quoted] the same value without its quotes" enforce 0 "$(p_edit "${OPS4}/_pmo/people/quinn.md" 'owner_org_id: "org-a"' "owner_org_id: org-a")"
arm "[3c-empty] an empty key on a record nobody owns is not a key" warn "0 006 unassigned existing" "$(p_edit "${OPS4}/_pmo/meetings/weekly.md" "title: Weekly" $'title: Weekly\nowner_org_id:')"
arm "[3c-platform] a platform file that names a key" enforce 0 "$(p_write "${SB}/w4/pmo-platform/core/fixture.md" "$(person_text new org-a)")"
WORLD=w0; arm "[3c-zero-org] a key where no organization exists" enforce 0 "$(p_write "${SB}/w0/projects/_pmo/people/new.md" "$(person_text new org-a)")"
WORLD=w0; CASE_LIST="$LIST"; arm "[3c-zero-doubt] a key where no record exists and the list names organizations" warn "2 001 key-edit add" "$(p_write "${SB}/w0/projects/_pmo/people/new.md" "$(person_text new org-a)")"

echo "===== Organization records ====="
RECORD="${OPS4}/_config/org-a.md"
arm "[9-owned-paths] an owned path added" warn "2 009 org-record change" "$(p_edit "$RECORD" "owned_paths:" $'owned_paths:\n  - "projects/proj-b"')"
arm "[9-list-item] an Edit that names only the list item" warn "2 009 org-record change" "$(p_edit "$RECORD" '  - "repos/org-a-repo"' '  - "projects/proj-b"')"
arm "[9-hand-close] the state changed by hand" warn "2 009 org-record change" "$(p_edit "$RECORD" "lifecycle_state: active" "lifecycle_state: closed")"
arm "[9-protection] a protection entry changed by hand" warn "2 009 org-record change" "$(p_edit "$RECORD" "confidence: fuzzy" "confidence: high")"
arm "[9-retype] the record made something else" warn "2 009 org-record change" "$(p_edit "$RECORD" "entity_type: Organization" "entity_type: Portfolio")"
arm "[9-create] a new record" warn "2 009 org-record create" "$(p_write "${OPS4}/_config/org-e.md" "$(org_text org-e active)")"
arm "[9-create-folder] a new record in its own folder" warn "2 009 org-record create" "$(p_write "${OPS4}/_config/org-e/record.md" "$(org_text org-e active)")"
arm "[9-near-miss] a new record with the other spelling" warn "2 009 org-record create" "$(p_write "${OPS4}/_config/org-e.md" $'---\nentity_type: organisation\norganization_id: org-e\n---\n')"
WORLD=w0; arm "[9-create-zero] the first record" warn "2 009 org-record create" "$(p_write "${SB}/w0/projects/_config/org-a.md" "$(org_text org-a active)")"
# From here to the end of the loop, a record is reached by a link whose own path does not say
# _config. A write that names _config never takes the short way out, so it would prove nothing
# about the rest of that test.
mk_world wnone ""; mkdir "${SB}/wnone/projects/_config"; ln -s "${SB}/wnone/projects/_config" "${SB}/wnone/linked-folder"
RAW='{"tool_name":"Write","cwd":"@","tool_input":{"file_path":"@/linked-folder/org-a.md","content":"---\nentity_type: \u004frgani\u007aation\norgani\u007aation_id: org-a\n---\n"}}'
RAW="${RAW//@/${SB}/wnone}"
CASE_RAW=1; WORLD=wnone; arm "[9-create-zero-escaped] the first record, its words spelled with JSON escapes" warn "2 009 org-record create" "$RAW"
WORLD=wnone; arm "[9-create-zero-spelling] the first record, by the other spelling alone" warn "2 009 org-record create" "$(p_write "${SB}/wnone/linked-folder/org-a.md" $'---\nentity_type: organisation\n---\n')"
for page in wdot:.org-a.md wcase:org-a.MD wfolder:Old_Records/org-a.md; do
  W="${page%%:*}"; REC="${page##*:}"
  mk_world "$W" ""; put "${SB}/${W}/projects/_config/${REC}" "$(org_text org-a active)"
  ln -s "${SB}/${W}/projects/_config/${REC}" "${SB}/${W}/linked-page.md"; ln -s "${SB}/${W}/projects/_config" "${SB}/${W}/linked-folder"
  WORLD="$W"; arm "[9-uncounted-${W}] a record the count does not read, by an Edit through a link to it" warn "2 009 org-record change" "$(p_edit "${SB}/${W}/linked-page.md" "lifecycle_state: active" "lifecycle_state: closed")"
  WORLD="$W"; arm "[9-uncounted-${W}-folder] the same through a link to its folder" warn "2 009 org-record change" "$(p_edit "${SB}/${W}/linked-folder/${REC}" "lifecycle_state: active" "lifecycle_state: closed")"
done
# A damaged record is still a record, and its repair is the operator's.
org_late() { printf '\n'; org_text "$1" active; }
org_untyped() { org_text "$1" active | grep -v '^entity_type:'; }
for form in late untyped; do
  mk_world "w9-${form}" "org-a:active"; put "${SB}/w9-${form}/projects/_config/org-b.md" "$("org_${form}" org-b)"
  WORLD="w9-${form}"; arm "[9-damaged-${form}] a field of a damaged record" warn "2 009 org-record change" "$(p_edit "${SB}/w9-${form}/projects/_config/org-b.md" "lifecycle_state: active" "lifecycle_state: closed")"
done
# With no other record it is the only sign of an organization, and the Edit does not say the word.
mk_world w9-only ""; put "${SB}/w9-only/projects/_config/org-b.md" "$(org_untyped org-b)"
WORLD=w9-only; arm "[9-damaged-only] the same where it is the only record" warn "2 009 org-record change" "$(p_edit "${SB}/w9-only/projects/_config/org-b.md" "lifecycle_state: active" "lifecycle_state: closed")"
says "[9-remedy] the refusal says whose edit the repair is" "Repairing a damaged Organization record is the operator's edit, by hand."
arm "[9-blank-line] a blank line put above a good record" warn "2 009 org-record change" "$(p_edit "$RECORD" $'---\nentity_type: Organization' $'\n---\nentity_type: Organization')"
WORLD=w9-late; arm "[9-more-blank] another blank line above a damaged one" warn "2 009 org-record change" "$(p_edit "${SB}/w9-late/projects/_config/org-b.md" $'---\nentity_type: Organization' $'\n---\nentity_type: Organization')"
WORLD=w9-late; arm "[9-damaged-body] the text below a damaged record's frontmatter" warn "0 007 unplaceable error" "$(p_edit "${SB}/w9-late/projects/_config/org-b.md" "About this organization." "About it.")"
WORLD=w1; arm "[9-one-org] the only record" warn "2 009 org-record change" "$(p_edit "${SB}/w1/projects/_config/org-a.md" "lifecycle_state: active" "lifecycle_state: closed")"
WORLD=w1; arm "[9-one-org-retype] a Portfolio made an Organization by its type alone" warn "2 009 org-record change" "$(p_edit "${SB}/w1/projects/_config/port-a.md" "Portfolio" "Organization")"
arm "[9-body] the text below the frontmatter" enforce 0 "$(p_edit "$RECORD" "About this organization." "About it.")"
arm "[9-portfolio-record] a Portfolio record's own field" enforce 0 "$(p_edit "${OPS4}/_config/port-a.md" "A portfolio" "The portfolio")"
arm "[9-elsewhere] the same frontmatter in a page that is not a record's place" enforce 0 "$(p_write "${OPS4}/proj-a/example.md" $'---\nentity_type: Organization\n---\n')"

echo "===== Project moves ====="
PRJ="${OPS4}/proj-a/PROJECT.md"; MOVE="2 010 project-move -"
arm "[10-rehome] to a portfolio of another organization" warn "$MOVE" "$(p_edit "$PRJ" "portfolio_id: port-a" "portfolio_id: port-b")"
arm "[10-write] by Write" warn "$MOVE" "$(p_write "$PRJ" "$(proj_text proj-a port-b)")"
arm "[10-multiedit] by MultiEdit" warn "$MOVE" "$(p_multi "$PRJ" "port-a" "port-b")"
arm "[10-clear] cleared, with several active portfolios" warn "$MOVE" "$(p_edit "$PRJ" $'portfolio_id: port-a\n' "")"
arm "[10-unresolved] to a portfolio that does not exist" warn "$MOVE" "$(p_edit "$PRJ" "portfolio_id: port-a" "portfolio_id: port-aa")"
arm "[10-unapplied] an Edit that names the field and does not match the file" warn "$MOVE" "$(p_edit "$PRJ" "portfolio_id: port-z" "portfolio_id: port-b")"
# Where the disk ignores case, project.md is the project's own record; elsewhere it is a new file.
if [ "${OPS4}/proj-a/project.md" -ef "$PRJ" ]; then WANT="$MOVE"; else WANT=0; fi
arm "[10-case] by Write to the record's name in another case" warn "$WANT" "$(p_write "${OPS4}/proj-a/project.md" "$(proj_text proj-a port-b)")"
put "${OPS4}/proj-none/PROJECT.md" $'---\nentity_type: Project\nproject_id: proj-none\ntitle: "A project"\n---\n\nText.\n'
arm "[10-first] a first portfolio, for a project that belongs to no organization" warn "$MOVE" "$(p_edit "${OPS4}/proj-none/PROJECT.md" $'project_id: proj-none\n' $'project_id: proj-none\nportfolio_id: port-a\n')"
says "[10-first-said] the message covers a first placement" "A first placement is the operator's"
arm "[10-same-org] to another portfolio of the same organization" enforce 0 "$(p_edit "$PRJ" "portfolio_id: port-a" "portfolio_id: port-a2")"
arm "[10-other-field] another field" enforce 0 "$(p_edit "$PRJ" "A project" "The project")"
arm "[10-create] a new project" enforce 0 "$(p_write "${OPS4}/proj-new/PROJECT.md" "$(proj_text proj-new port-b)")"
WORLD=w1; arm "[10-one-org] one organization" enforce 0 "$(p_edit "${SB}/w1/projects/proj-a/PROJECT.md" "portfolio_id: port-a" "portfolio_id: port-zz")"

echo "===== Operator acts ====="
MH="python3 core/deploy/tools/migration-harness.py"
KEY="--set-key org-a _pmo/x.md"
ACT="2 011 operator-act apply"; UNK="2 011 operator-act root-unresolvable"
SCR="${SB}/scratch-root"; mkdir -p "$SCR"; ln -s "$OPS4" "${SB}/link-to-live"
arm "[11-apply] the harness applied to the live folder" warn "$ACT" "$(p_bash "$MH --root $OPS4 $KEY --apply --plan abc")"
arm "[11-direct] run as a program" warn "$ACT" "$(p_bash "./core/deploy/tools/migration-harness.py --root $OPS4 $KEY --apply --plan abc")"
arm "[11-abs] run by absolute path" warn "$ACT" "$(p_bash "/x/core/deploy/tools/migration-harness.py --root=$OPS4 $KEY --apply")"
arm "[11-abbrev] --ap" warn "$ACT" "$(p_bash "$MH --root $OPS4 $KEY --ap --plan abc")"
arm "[11-abbrev] --a at the end" warn "$ACT" "$(p_bash "$MH --root $OPS4 $KEY --a")"
arm "[11-abbrev] --roo" warn "$ACT" "$(p_bash "$MH --roo $OPS4 $KEY --apply")"
arm "[11-split] the option split by quotes" warn "$ACT" "$(p_bash "$MH --root $OPS4 $KEY --ap''ply")"
arm "[11-split] the option split by a backslash" warn "$ACT" "$(p_bash "$MH --root $OPS4 $KEY -\\-app\\ly")"
arm "[11-split] the tool's name split by quotes" warn "$ACT" "$(p_bash "python3 core/deploy/tools/migration-har''ness.py --root $OPS4 $KEY --apply")"
arm "[11-split] the root option split by quotes" warn "$ACT" "$(p_bash "$MH --ro''ot $OPS4 $KEY --apply")"
arm "[11-expand] an option the shell completes" warn "$ACT" "$(p_bash "$MH --root $OPS4 $KEY --app\${X}")"
arm "[11-nested] inside bash -c" warn "$ACT" "$(p_bash "bash -c '$MH --root $OPS4 $KEY --apply --plan abc'")"
arm "[11-nested-quoted] a quoted root inside bash -c" warn "$ACT" "$(p_bash "bash -c \"$MH --root \\\"$OPS4\\\" $KEY --apply\"")"
arm "[11-list] an argument list in another language" warn "$ACT" "$(p_bash "python3 -c 'run([\"migration-harness.py\", \"--root\", \"$OPS4\", \"--apply\"])'")"
arm "[11-rollback] an applied rollback" warn "$ACT" "$(p_bash "$MH --root $OPS4 --rollback run-1 --apply")"
arm "[11-verify-apply] --verify beside --apply" warn "$ACT" "$(p_bash "$MH --root $OPS4 --verify run-1 --apply")"
arm "[11-addorg] the add-organization tool" warn "$ACT" "$(p_bash "python3 core/deploy/tools/add-organization.py --root $OPS4 --spec s.json --apply")"
arm "[11-addorg] its protection migration" warn "$ACT" "$(p_bash "python3 core/deploy/tools/add-organization.py --root $OPS4 --migrate-protection --apply")"
arm "[11-case] the tool's name in capitals" warn "$ACT" "$(p_bash "python3 core/deploy/tools/MIGRATION-HARNESS.PY --root $OPS4 $KEY --apply")"
arm "[11-root-var] a root in a variable" warn "$UNK" "$(p_bash "$MH --root \"\$OPS\" $KEY --apply")"
arm "[11-root-tick] a root from a command" warn "$UNK" "$(p_bash "$MH --root \`cat where\` $KEY --apply")"
arm "[11-root-glob] a root with a glob" warn "$UNK" "$(p_bash "$MH --root ${SB}/w?/projects $KEY --apply")"
arm "[11-sandbox-var] a scratch root in a variable is refused too" warn "$UNK" "$(p_bash "T=\$(mktemp -d); $MH --root \"\$T\" $KEY --apply")"
arm "[11-root-rel] a relative root" warn "$ACT" "$(p_bash "$MH --root projects $KEY --apply")"
arm "[11-root-cd] a relative root after cd" warn "$UNK" "$(p_bash "cd /tmp && $MH --root elsewhere $KEY --apply")"
arm "[11-root-anc] the workspace as root" warn "$ACT" "$(p_bash "$MH --root ${SB}/w4 $KEY --apply")"
arm "[11-root-desc] a project as root" warn "$ACT" "$(p_bash "$MH --root ${OPS4}/proj-b $KEY --apply")"
arm "[11-root-dots] the live folder by way of another" warn "$ACT" "$(p_bash "$MH --root ${SCR}/../w4/projects $KEY --apply")"
arm "[11-root-link] a link to the live folder" warn "$ACT" "$(p_bash "$MH --root ${SB}/link-to-live $KEY --apply")"
mkdir -p "${SB}/home"; ln -s "$OPS4" "${SB}/home/live"
arm "[11-root-tilde] the live folder by way of the home folder" warn "$ACT" "$(p_bash "$MH --root ~/live $KEY --apply")"
arm "[11-root-tilde] another user's home folder" warn "$UNK" "$(p_bash "$MH --root ~other/live $KEY --apply")"
arm "[11-root-tilde] a scratch root in the home folder" enforce 0 "$(p_bash "$MH --root ~/scratch-root $KEY --apply")"
arm "[11-root-second] the second of two roots" warn "$ACT" "$(p_bash "$MH --root $SCR --apply; $MH --root $OPS4 --apply")"
SPACED="${SB}/spaced ws"; mkdir -p "${SPACED}/projects"
i=0
for q in "--root \"${SPACED}/projects\"" "'--root=${SPACED}/projects'" "--root ${SB}/spaced\\ ws/projects" "--root ${SB}/\"spaced ws\"/projects"; do
  i=$((i+1)); WORLD="spaced ws"
  arm "[11-root-space] a live folder with a space, quoting $i of 4" warn "$ACT" "$(p_bash "$MH $q $KEY --apply")"
done
CASE_CWD="$OUT"; arm "[11-out-session] a session rooted elsewhere" warn "$ACT" "$(p_bash "$MH --root $OPS4 $KEY --apply")"
WORLD=w0; arm "[11-zero-org] no organization yet" warn "$ACT" "$(p_bash "python3 core/deploy/tools/add-organization.py --root ${SB}/w0/projects --spec s.json --apply")"
HOOKS=no-module; arm "[11-module-missing] the scan core missing" warn "$ACT" "$(p_bash "$MH --root $OPS4 $KEY --apply")"
HOOKS=no-lib; arm "[11-lib-missing] its shell half missing" warn "$ACT" "$(p_bash "$MH --root $OPS4 $KEY --apply")"
arm "[11-terminal-panel] the Terminal panel" warn "$ACT" "$(p_panel "$MH --root $OPS4 $KEY --apply --plan abc")"
CASE_CWD="$OUT"; arm "[11-terminal-cwd] a relative root in the panel's own folder" warn "$ACT" "$(p_panel "$MH --root projects $KEY --apply" "${SB}/w4")"
arm "[11-terminal-tab] a relative root in a tab already open" warn "$UNK" "$(p_panel "$MH --root ../scratch-root $KEY --apply" | "$JQ" -c '.tool_input.tab_id = "3"')"
arm "[11-long] the act before 300 KiB of text" warn "$ACT" \
  "$({ printf '{"tool_name":"Bash","tool_input":{"command":"%s' "$MH --root $OPS4 $KEY --apply"; "$PY" -c 'print("\\n# padding \\\"padding\\\" padding" * 11000, end="")'; printf '"}}'; })"
arm "[11-preview] a preview" enforce 0 "$(p_bash "$MH --root $OPS4 $KEY")"
arm "[11-dry-run] a dry run" enforce 0 "$(p_bash "$MH --root $OPS4 $KEY --dry-run")"
arm "[11-verify] a verification" enforce 0 "$(p_bash "$MH --root $OPS4 --verify run-1")"
arm "[11-self-test] the tool's self-test" enforce 0 "$(p_bash "$MH --self-test")"
arm "[11-sandbox] a literal scratch root" enforce 0 "$(p_bash "$MH --root $SCR $KEY --apply --plan abc")"
arm "[11-sandbox-rel] a relative scratch root" enforce 0 "$(p_bash "$MH --root ../scratch-root $KEY --apply")"
arm "[11-sandbox-prose] a scratch root at the end of a code span" enforce 0 "$(p_bash "echo 'Run \`$MH --apply --root $SCR\`.'")"
arm "[11-tests] the tool's test file" enforce 0 "$(p_bash "python3 core/deploy/tests/test_migration_harness.py --root $OPS4 --apply")"
arm "[11-read] a search for the option" enforce 0 "$(p_bash "grep -n -- --apply core/deploy/tools/migration-harness.py")"
arm "[11-placeholder] a page about the command" enforce 0 "$(p_bash "cat > page.md <<'X'
Run \`migration-harness.py --root <projects folder> --apply\`.
X")"
arm "[11-other-option] a longer option that begins the same way" enforce 0 "$(p_bash "$MH --root $OPS4 --apply-later")"
arm "[11-other-tool] another tool applied to the live folder" enforce 0 "$(p_bash "python3 other.py --root $OPS4 --apply")"
arm "[11-off] mode off" off 0 "$(p_bash "$MH --root $OPS4 $KEY --apply")"
CASE_ENV="CLAUDE_HOOK_BYPASS=1"; arm "[11-bypass] the operator's bypass" enforce 0 "$(p_bash "$MH --root $OPS4 $KEY --apply")"
uncounted "[11-fork] an ordinary command" w4 "" "$(p_bash "ls -la \"$OPS4\"")"

# The harness's two other folders: the operator config folder and the memory store. The folders
# that are live here are in the arm's synthetic home, and every arm gives a scratch --root.
CLASS() { printf '2 011 operator-act %s' "$1"; }   # CAUSE
LIVE_CFG="${SB}/home/config"; TRK="--set-tracker-organization org-a trk"
COPY="${SB}/copy"; mkdir -p "${COPY}/config" "${COPY}/memory" "${LIVE_CFG}/inner" "${SB}/home/.config/pmo-platform" "${SB}/home/.claude/notes"
ln -s "$LIVE_CFG" "${SB}/link-to-config"
MC="$MH --root $SCR $TRK --config-root"
arm "[11-config] the harness applied to the live operator config folder" warn "$(CLASS config-apply)" "$(p_bash "$MC $LIVE_CFG --apply --plan abc")"
says "[11-config-said] the message names the folder's class" "on the live operator config folder is an operator act"
arm "[11-config-home] the config folder in the home folder, while the variable names another" warn "$(CLASS config-apply)" "$(p_bash "$MC ~/.config/pmo-platform --apply")"
CASE_ENV="PMO_PLATFORM_CONFIG_ROOT="; arm "[11-config-default] the variable not set" warn "$(CLASS config-apply)" "$(p_bash "$MC ${SB}/home/.config/pmo-platform --apply")"
CASE_ENV="PMO_PLATFORM_CONFIG_ROOT="; arm "[11-config-default] the variable's old folder is a folder like another" enforce 0 "$(p_bash "$MC $LIVE_CFG --apply")"
for o in "--config-root=$LIVE_CFG" "--co $LIVE_CFG" "--config $LIVE_CFG" "--config-r=$LIVE_CFG" "--con''fig-root $LIVE_CFG" "'--config-root' '$LIVE_CFG'" \
         "--config-root ${LIVE_CFG}/inner" "--config-root ${SB}/home" "--config-root ${COPY}/../home/config" "--config-root ${SB}/link-to-config" "--config-root ../home/config"; do
  arm "[11-config-spelled] ${o//$SB/}" warn "$(CLASS config-apply)" "$(p_bash "$MH --root $SCR $TRK $o --apply")"
done
arm "[11-config-nested] inside bash -c" warn "$(CLASS config-apply)" "$(p_bash "bash -c \"$MC \\\"$LIVE_CFG\\\" --apply\"")"
arm "[11-config-list] an argument list in another language" warn "$(CLASS config-apply)" "$(p_bash "python3 -c 'run([\"migration-harness.py\", \"--root\", \"$SCR\", \"--config-root\", \"$LIVE_CFG\", \"--apply\"])'")"
arm "[11-config-second] the second of two" warn "$(CLASS config-apply)" "$(p_bash "$MC ${COPY}/config --apply; $MC $LIVE_CFG --apply")"
arm "[11-config-rollback] an applied rollback" warn "$(CLASS config-apply)" "$(p_bash "$MH --root $SCR --config-root $LIVE_CFG --rollback run-1 --apply")"
arm "[11-config-root-first] beside the live projects folder" warn "$ACT" "$(p_bash "$MH --root $OPS4 $TRK --config-root $LIVE_CFG --apply")"
arm "[11-config-panel] the Terminal panel" warn "$(CLASS config-apply)" "$(p_panel "$MC $LIVE_CFG --apply")"
WORLD=w0; HOOKS=no-lib; arm "[11-config-zero-org] no organization yet, and no scan library" warn "$(CLASS config-apply)" "$(p_bash "$MC $LIVE_CFG --apply")"
arm "[11-config-var] a config folder in a variable" warn "$(CLASS config-unresolvable)" "$(p_bash "$MC \"\$C\" --apply")"
says "[11-config-var-said] the message names the class of the folder it cannot tell" "a folder that cannot be told from the live operator config folder"
arm "[11-config-cd] a relative one after cd" warn "$(CLASS config-unresolvable)" "$(p_bash "cd ${COPY} && $MC config --apply")"
arm "[11-config-tilde] another user's home folder" warn "$(CLASS config-unresolvable)" "$(p_bash "$MC ~other/config --apply")"
arm "[11-config-preview] a preview" enforce 0 "$(p_bash "$MC $LIVE_CFG")"
arm "[11-config-verify] a verification" enforce 0 "$(p_bash "$MH --root $SCR --config-root $LIVE_CFG --verify run-1")"
arm "[11-config-copy] an apply on copies" enforce 0 "$(p_bash "$MC ${COPY}/config --apply --plan abc")"
arm "[11-config-copy] a relative copy" enforce 0 "$(p_bash "$MC ../copy/config --apply")"
arm "[11-config-other-option] an option that begins with the same letter" enforce 0 "$(p_bash "$MH --root $SCR --clear-key ${LIVE_CFG}/x.md --apply")"
arm "[11-config-other-tool] another tool with that option" enforce 0 "$(p_bash "python3 other.py --config-root $LIVE_CFG --apply")"

# A home folder for each thing the user settings file can say about the memory store.
settings_home() { mkdir -p "${SB}/home-$1/.claude" "${SB}/home-$1/notes-store/inner"; put "${SB}/home-$1/.claude/settings.json" "$2"; }   # NAME TEXT
settings_home tilde '{"autoMemoryDirectory": "~/notes-store"}'
settings_home abs   "{\"autoMemoryDirectory\": \"${SB}/home-abs/notes-store\", \"other\": 1}"
settings_home none  '{"other": 1}'
settings_home null  '{"autoMemoryDirectory": null}'
settings_home empty '{"autoMemoryDirectory": ""}'
settings_home broken '{"autoMemoryDirectory": "~/notes-store"'
settings_home blank ''
settings_home number '{"autoMemoryDirectory": 7}'
settings_home relative '{"autoMemoryDirectory": "notes-store"}'
settings_home list '["autoMemoryDirectory"]'
settings_home two '{"other": 1} {"autoMemoryDirectory": "~/notes-store"}'
mkdir -p "${SB}/home-folder/.claude/settings.json" "${SB}/home-dead/.claude"; ln -s nowhere "${SB}/home-dead/.claude/settings.json"
MM="$MH --root $SCR --workspace-root $SB --relocate-note n.md=org-a --memory-root"
arm "[11-memory] the harness applied to a store in the user's agent folder" warn "$(CLASS memory-apply)" "$(p_bash "$MM ${SB}/home/.claude/notes --apply --plan abc")"
says "[11-memory-said] the message names the folder's class" "on the live memory store is an operator act"
for o in "--memory-root ~/.claude" "--memory-root=${SB}/home/.claude/notes" "--m ~/.claude/notes" "--mem ~/.claude/notes" "--memory-root ~" "--mem''ory-root ~/.claude/notes" "--memory-root ../home/.claude/notes"; do
  arm "[11-memory-spelled] ${o//$SB/}" warn "$(CLASS memory-apply)" "$(p_bash "$MH --root $SCR --workspace-root $SB --relocate-note n.md=org-a $o --apply")"
done
for h in tilde abs; do
  for d in notes-store notes-store/inner .claude/notes; do
    CASE_ENV="HOME=${SB}/home-$h"; arm "[11-memory-named] a store the settings name ($h): $d" warn "$(CLASS memory-apply)" "$(p_bash "$MM ~/$d --apply")"
  done
  CASE_ENV="HOME=${SB}/home-$h"; arm "[11-memory-named] the settings name another store ($h): a copy" enforce 0 "$(p_bash "$MM ${COPY}/memory --apply")"
done
for h in none null empty; do
  CASE_ENV="HOME=${SB}/home-$h"; arm "[11-memory-unnamed] settings that name no store ($h): the user's agent folder" warn "$(CLASS memory-apply)" "$(p_bash "$MM ~/.claude/notes --apply")"
  CASE_ENV="HOME=${SB}/home-$h"; arm "[11-memory-unnamed] settings that name no store ($h): a copy" enforce 0 "$(p_bash "$MM ~/notes-store --apply")"
done
for h in broken blank number relative list two folder dead; do
  CASE_ENV="HOME=${SB}/home-$h"; arm "[11-memory-unread] settings that give no answer ($h)" warn "$(CLASS memory-live-unknown)" "$(p_bash "$MM ${COPY}/memory --apply")"
done
says "[11-memory-unread-said] the message says what could not be read" "the live memory store cannot be known"
CASE_ENV="HOME=${SB}/home-broken"; arm "[11-memory-unread] such settings, and a preview" enforce 0 "$(p_bash "$MM ${COPY}/memory")"
CASE_ENV="HOME=${SB}/home-broken"; arm "[11-memory-unread] such settings, and an apply that names no store" enforce 0 "$(p_bash "$MC ${COPY}/config --apply")"
# watched NAME WANT EXPECT PAYLOAD — the settings file is a pipe, so its writer runs only when
# something opens the file. WANT says whether the hook did. The writer is stopped by its own id.
OPENED="${SB}/settings-opened"; mkdir -p "${SB}/home-pipe/.claude"; mkfifo "${SB}/home-pipe/.claude/settings.json"
watched() {
  local writer got=unopened; : > "$OPENED"
  { exec 3> "${SB}/home-pipe/.claude/settings.json"; echo opened > "$OPENED"; printf '{"other": 1}' >&3; } 2>/dev/null &
  writer=$!
  CASE_ENV="HOME=${SB}/home-pipe"; arm "$1" enforce "$3" "$4"
  kill "$writer" 2>/dev/null; wait "$writer" 2>/dev/null
  if [ -s "$OPENED" ]; then got=opened; fi
  if [ "$got" = "$2" ]; then ok "$1: the settings file is $2"; else bad "$1: the settings file is $2" "it was ${got}"; fi
}
watched "[11-settings] an apply that names a store" opened 0 "$(p_bash "$MM ${COPY}/memory --apply")"
watched "[11-settings] a preview that names one" unopened 0 "$(p_bash "$MM ${COPY}/memory")"
watched "[11-settings] an apply that names none" unopened 0 "$(p_bash "$MC ${COPY}/config --apply")"
watched "[11-settings] the other tool" unopened 0 "$(p_bash "python3 core/deploy/tools/add-organization.py --root $SCR --spec s.json --apply")"
CASE_ENV="HOME="; arm "[11-memory-homeless] no home folder" warn "$(CLASS memory-live-unknown)" "$(p_bash "$MM ${COPY}/memory --apply")"
CASE_ENV="HOME="; arm "[11-config-homeless] no home folder" warn "$(CLASS config-live-unknown)" "$(p_bash "$MC ${COPY}/config --apply")"
# A hook that walked such a folder for ever would be ended, and the arm red.
CASE_ENV="PMO_PLATFORM_CONFIG_ROOT=home/config /usr/bin/perl -e alarm(120);exec(@ARGV);"; arm "[11-config-relative] the variable holds no full path" warn "$(CLASS config-live-unknown)" "$(p_bash "$MC ${COPY}/config --apply")"
CASE_ENV="CLAUDE_WORKSPACE_ROOT=no/such /usr/bin/perl -e alarm(120);exec(@ARGV);"; arm "[11-root-relative] the workspace variable holds no full path" warn "$(CLASS root-live-unknown)" "$(p_bash "$MH --root ${COPY} $KEY --apply")"
arm "[11-memory-var] a store in a variable" warn "$(CLASS memory-unresolvable)" "$(p_bash "$MM \"\$M\" --apply")"
arm "[11-memory-cd] a relative one after cd" warn "$(CLASS memory-unresolvable)" "$(p_bash "cd ${COPY} && $MM memory --apply")"
arm "[11-memory-rollback] an applied rollback" warn "$(CLASS memory-apply)" "$(p_bash "$MH --root $SCR --memory-root ~/.claude/notes --rollback run-1 --apply")"
arm "[11-memory-preview] a preview" enforce 0 "$(p_bash "$MM ~/.claude/notes")"
# A rollback restores every folder its run changed, so no --root makes it a scratch run.
for o in "--rollback run-1 --apply" "--rollback=run-1 --apply --plan abc" "--rol run-1 --apply" "--roll''back run-1 --a"; do
  arm "[11-rollback-copy] a rollback applied in a copy: $o" warn "$(CLASS rollback)" "$(p_bash "$MH --root $COPY $o")"
done
says "[11-rollback-copy-said] the message says why a copy is no scratch run" "it restores every folder its run changed"
says "[11-rollback-hint] and where a text that only mentions one goes" "put it in a file with the file tool and pass the file"
arm "[11-rollback-nested] inside bash -c" warn "$(CLASS rollback)" "$(p_bash "bash -c \"$MH --root $COPY --rollback run-1 --apply\"")"
arm "[11-rollback-panel] the Terminal panel" warn "$(CLASS rollback)" "$(p_panel "$MH --root $COPY --rollback run-1 --apply")"
WORLD=w0; HOOKS=no-lib; arm "[11-rollback-zero-org] no organization yet, and no scan library" warn "$(CLASS rollback)" "$(p_bash "$MH --root $COPY --rollback run-1 --apply")"
arm "[11-rollback-preview] its preview" enforce 0 "$(p_bash "$MH --root $COPY --rollback run-1")"
arm "[11-rollback-search] a search for the two options, refused too" enforce "$(CLASS rollback)" "$(p_bash "grep -n -e --rollback -e --apply core/deploy/tools/migration-harness.py")"
arm "[11-rollback-message] a commit message about one, refused too" enforce "$(CLASS rollback)" "$(p_bash "git commit -m 'migration-harness.py: say what --rollback run-1 --apply writes'")"
arm "[11-rollback-other-tool] another tool with those options" enforce 0 "$(p_bash "python3 other.py --root $COPY --rollback run-1 --apply")"
# The add-organization tool hands its rollback to the harness, and takes the same shortened options.
AO="python3 core/deploy/tools/add-organization.py"
for o in "--rollback run-1 --apply" "--rollback=run-1 --apply --plan abc" "--rol run-1 --a" "--roll''back run-1 --apply"; do
  arm "[11-addorg-rollback] the add-organization tool's, in a copy: $o" warn "$(CLASS rollback)" "$(p_bash "$AO --root $COPY $o")"
done
arm "[11-addorg-rollback-preview] its preview" enforce 0 "$(p_bash "$AO --root $COPY --rollback run-1")"
arm "[11-addorg-verify] its verification" enforce 0 "$(p_bash "$AO --root $COPY --verify run-1")"
arm "[11-addorg-rollback-search] a search for the two options, refused too" enforce "$(CLASS rollback)" "$(p_bash "grep -n -e --rollback -e --apply core/deploy/tools/add-organization.py")"
arm "[11-addorg-rollback-message] a commit message about one, refused too" enforce "$(CLASS rollback)" "$(p_bash "git commit -m 'add-organization.py: say what --rollback run-1 --apply writes'")"
# Each tool's name without its file ending, as Python takes a module's. The journal's name starts
# with the harness's, and is no run of it.
IN_TOOLS="cd core/deploy/tools && python3 -m"
arm "[11-module] the harness as a module, on the live folder" warn "$ACT" "$(p_bash "$IN_TOOLS migration-harness --root $OPS4 $KEY --apply")"
arm "[11-module] the add-organization tool as one" warn "$ACT" "$(p_bash "$IN_TOOLS add-organization --root $OPS4 --spec s.json --apply")"
arm "[11-module] in the Terminal panel, its name in quotes and another case" warn "$ACT" "$(p_panel "$IN_TOOLS 'Migration-Harness' --root $OPS4 $KEY --apply")"
arm "[11-module] its name the last word" warn "$ACT" "$(p_bash "echo '--root $OPS4 $KEY --apply' | xargs python3 -m migration-harness")"
arm "[11-module] run by name inside python3 -c" warn "$ACT" "$(p_bash "python3 -c \"import runpy, sys; sys.argv[1:] = ['--root', '$OPS4', '--apply']; runpy.run_module('migration-harness', run_name='__main__')\"")"
arm "[11-module] the compiled file" warn "$ACT" "$(p_bash "python3 core/deploy/tools/__pycache__/migration-harness.cpython-39.pyc --root $OPS4 $KEY --apply")"
arm "[11-module] the operator config folder" warn "$(CLASS config-apply)" "$(p_bash "$IN_TOOLS migration-harness --root $SCR $TRK --config-root ${SB}/home/.config/pmo-platform --apply")"
for t in migration-harness add-organization; do
  arm "[11-module-rollback] an applied rollback in a copy: $t" warn "$(CLASS rollback)" "$(p_bash "$IN_TOOLS $t --root $COPY --rollback run-1 --apply")"
done
arm "[11-module-preview] a preview on the live folder" enforce 0 "$(p_bash "$IN_TOOLS migration-harness --root $OPS4 $KEY")"
arm "[11-module-copy] an apply in a copy" enforce 0 "$(p_bash "$IN_TOOLS migration-harness --root $COPY $KEY --apply")"
arm "[11-module-message] a commit message about a rollback, refused too" enforce "$(CLASS rollback)" "$(p_bash "git commit -m 'migration-harness: say what --rollback run-1 --apply writes'")"
# An act that a text only mentions is refused like one that runs, and the message says where the
# text goes. The guard does not try to tell the two apart: the lines below look like a mention of
# a rollback, and can run one.
arm "[11-mention] a commit message with the whole command" warn "$ACT" "$(p_bash "git commit -m 'Run $MH --root $OPS4 $KEY --apply'")"
says "[11-mention-said] the message says where such a text goes" "A text that only mentions the command is refused too: put it in a file"
says "[11-mention-said] and another tool's apply" "Another tool's --apply goes in a call of its own"
arm "[11-mention] a search, then the tool" warn "$ACT" "$(p_bash "grep -c x page.md && $MH --root $OPS4 $KEY --apply")"
arm "[11-mention] the command piped into a shell" warn "$ACT" "$(p_bash "echo '$MH --root $OPS4 $KEY --apply' | sh")"
RB="$MH --root $COPY --rollback run-1 --apply"; RUN="$(CLASS rollback)"
arm "[11-text-run] a name that printf reads" warn "$RUN" "$(p_bash "printf -v 'a[\$($RB)1]' x")"
arm "[11-text-run] a number that printf reads" warn "$RUN" "$(p_bash "printf '%d' 'a[\$($RB)1]'")"
arm "[11-text-run] a subscript" warn "$RUN" "$(p_bash "echo \$path['a[\$($RB)1]']")"
arm "[11-text-run] a subscript in double quotes" warn "$RUN" "$(p_bash "echo \"\$path[i]\" 'About $RB'")"
arm "[11-text-run] a variable outside quotes" warn "$RUN" "$(p_bash "git -C \$D log --grep='$RB'")"
arm "[11-text-run] the last word of the command before" warn "$RUN" "$(p_bash "echo '. -c core.fsmonitor=$RB'; git -C \$_ status")"
for to in ">>" ">" ">&"; do
  arm "[11-text-run] a git hook written with $to, then git" warn "$RUN" "$(p_bash "echo '$RB' ${to} .git/hooks/pre-commit; git commit -m a")"
done
arm "[11-text-run] a git hook written by git log, then git" warn "$RUN" "$(p_bash "git log --output=.git/hooks/pre-commit --format='$RB'; git commit -m a")"
arm "[11-text-run] a mention sent to the Terminal panel" warn "$RUN" "$(p_panel "echo 'About $RB'")"
arm "[11-journal] the journal read beside another tool's apply" enforce 0 "$(p_bash "tail -3 ${OPS4}/_config/.migration-harness-journal.jsonl; python3 core/deploy/tools/build-handoff-index.py --root $OPS4 --apply")"

# Every file whose code names a guarded tool is in the act lines that name the tool, or in
# REVIEWED with what it takes. The lines are read from the guard, the files from the source
# checkout. Tests and fixtures are left out.
CALLERS="[11-callers] each file that can reach a guarded tool is in the tool's act lines"
if [ ! -d "${CHECKOUT}/core/deploy/tools" ]; then
  printf 'RESIDUAL: [11-callers] SKIPPED — no source tree at %s, so no caller was looked for.\n' "$CHECKOUT"
else
  "$PY" - "$CHECKOUT" "${SRC_HOOK_DIR}/${HOOK_FILE}" > "${SB}/callers" 2>&1 <<'PY' || true
import ast, os, re, subprocess, sys
root, guard = sys.argv[1:]
# A caller may be left out of a line whose act needs one of these while it names none of them.
ONLY = {"op_other_folder_is_live": ("--config-root", "--memory-root")}
# (file, tool): how often its code names the tool, the module it loads it as (or the function
# that hands the module out, written with its brackets), what it takes from that module, and the
# options it never spells.
REVIEWED = {
    ("core/deploy/generate-protection-needles.py", "add-organization.py"):   # lists and readers
        (1, "ADD_ORG", {"CONFIDENCES", "EMPLOYER_OR_CLIENT", "PROTECTION_KINDS", "RELATIONSHIPS",
                        "_text_problem", "persons_by_id"}, ()),
    ("core/deploy/tools/build-doc-index.py", "add-organization.py"): (1, "", set(), ()),   # a message
    ("core/deploy/deploy.sh", "sweep-organization-crossings.py"):            # the report run
        (2, "", set(), ("--show", "--accept")),
    # The export tool reads with the harness and the sweep, and the disposal tool with the export
    # tool. "itself" is each one's self-test, which looks every borrowed name up. None takes a
    # function that applies, rolls back, shows, accepts or writes a list or a bundle.
    ("core/deploy/tools/export-organization.py", "migration-harness.py"):
        (1, "harness()", {"CONFIG_FILE", "HarnessStop", "JOURNAL_NAME", "LOCK_NAME", "MEMORY_INDEX", "SIDECAR_SUFFIX",
                          "WriterRefusal", "_LEFTOVER_RE", "_TrackerConfig", "_carried_key", "_classify", "_extent",
                          "_fence", "_inside", "_interrupted", "_leftover", "_lines", "_repository_roots",
                          "_write_block", "in_platform_repository", "itself", "open_move"}, ("--apply", "--rollback")),
    ("core/deploy/tools/export-organization.py", "sweep-organization-crossings.py"):
        (1, "sweep()", {"COPY", "Refused", "SweepError", "_printable", "_state_folders", "ask_run_resolver",
                        "default_home", "itself", "may_hold_another", "operator_only", "partition_id", "paths"},
         ("--show",)),
    ("core/deploy/tools/export-organization.py", "dispose-organization.py"): (1, "", set(), ("--dispose",)),   # a message
    ("core/deploy/tools/dispose-organization.py", "export-organization.py"):
        (1, "export()", {"ANOTHERS_UNREAD", "CONDITIONS", "CONFIG", "DISPOSAL", "FileRow", "LeftOut", "Leftover", "Listing",
                         "ListingError", "NO_LISTING", "OPEN_REASONS", "OpenRow", "Part", "_bytes", "_folders", "_holds_something",
                         "_os_metadata", "_records", "_target_refused", "_who_asks", "harness", "itself",
                         "listing_digest", "organization_listing", "protection", "resolver", "sweep", "target_refusal",
                         "unfinished_disposals"}, ("--bundle",)),
}
problems = []

def is_test(path):
    base = os.path.basename(path)
    return bool({"tests", "fixtures"} & set(path.split("/"))) or base.startswith("test_") or base.endswith(".test.sh")

def code(path, text):      # the strings and imports of a Python file, the lines of a shell file
    if path.endswith(".py"):
        try:
            nodes = list(ast.walk(ast.parse(text)))
        except SyntaxError:
            return text.splitlines()
        notes = {id(n.value) for n in nodes if isinstance(n, ast.Expr)}
        return ([n.value for n in nodes if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in notes]
                + [a.name for n in nodes if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names]
                + [n.module or "" for n in nodes if isinstance(n, ast.ImportFrom)])
    return [line for line in text.splitlines() if not line.lstrip().startswith("#")]

def taken(text, module):   # what a file reads off a module, and "itself" where it hands the module on
    nodes = list(ast.walk(ast.parse(text)))
    if module.endswith("()"):                 # a function hands it out: its calls, and the names they are given
        def held(n):
            return (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id + "()" == module
                    or isinstance(n, ast.Name) and n.id in names and isinstance(n.ctx, ast.Load))
        names, given = set(), []
        for n in [n for n in nodes if isinstance(n, ast.Assign)]:
            for t in n.targets:
                pair = isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple)
                given += [(a, b) for a, b in (zip(t.elts, n.value.elts) if pair else [(t, n.value)])
                          if isinstance(a, ast.Name) and held(b)]
        names = {a.id for a, _b in given}
        reads = [n for n in nodes if isinstance(n, ast.Attribute) and held(n.value)]
        return {n.attr for n in reads} | ({"itself"} if sum(map(held, nodes)) != len(reads) + len(given) else set())
    reads = [n for n in nodes if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == module]
    tests = [n for n in nodes if isinstance(n, ast.Compare) and isinstance(n.left, ast.Name) and n.left.id == module]
    loads = [n for n in nodes if isinstance(n, ast.Name) and n.id == module and isinstance(n.ctx, ast.Load)]
    return {n.attr for n in reads} | ({"itself"} if len(loads) != len(reads) + len(tests) else set())

listed = subprocess.run(["git", "-C", root, "ls-files", "-z", "-co", "--exclude-standard", "--", "*.py", "*.sh", "*.bash"],
                        stdout=subprocess.PIPE, check=True).stdout.decode().split("\0")
files = {}
for path in sorted(set(listed) - {"", "core/hooks/" + os.path.basename(guard)}):
    if not is_test(path) and os.path.isfile(os.path.join(root, path)):
        with open(os.path.join(root, path), encoding="utf-8", errors="replace") as f:
            files[path] = f.read()
with open(guard, encoding="utf-8") as f:
    table = [line for line in f.read().splitlines() if line.startswith("  operator_act ")]
acts = [re.match(r'  operator_act (\d{3})\s+"([^"]+)"\s+"[^"]+"\s+(\w+)$', line) for line in table]
if not acts or None in acts:
    problems.append("the act table cannot be read")

found = {}                 # (file, tool): how often the file's code names the tool
for tool in sorted({t for a in acts if a for t in a[2].split()}):
    if tool not in map(os.path.basename, files):
        problems.append("no %s in the source tree" % tool)
    name = r"(?:^|[^\w-])" + tool[:-3].replace("-", "[-_]")
    for path, text in files.items():
        if re.search(name, text, re.I) and os.path.basename(path) != tool:
            said = re.compile(name + (r"(?:\.py|$)" if path.endswith(".py") else ""), re.I)
            count = sum(bool(said.search(word)) for word in code(path, text))
            if count:
                found[path, tool] = count
if ("core/deploy/tools/add-organization.py", "migration-harness.py") not in found:
    problems.append("the search does not find the add-organization tool, which loads the harness")
for (path, tool), (count, module, takes, never) in REVIEWED.items():
    text = files.get(path, "")
    if found.get((path, tool)) != count:
        problems.append("%s names %s %s times, reviewed at %d" % (path, tool, found.get((path, tool), 0), count))
    elif module and taken(text, module) != takes:
        problems.append("%s takes %s from %s" % (path, sorted(taken(text, module) ^ takes), tool))
    problems += ["%s spells %s" % (path, o) for o in never if any(o in line for line in code(path, text))]
for rule, tools, scope in [a.groups() for a in acts if a]:
    for path, tool in sorted(found):
        if (tool in tools.split() and os.path.basename(path) not in tools.split() and (path, tool) not in REVIEWED
                and (scope not in ONLY or any(o in files[path] for o in ONLY[scope]))):
            problems.append("%s names %s and is not in the -%s line of %s" % (path, tool, rule, scope))
print("; ".join(problems) or "%d files read, all named" % len(files))
PY
  if grep -q '^[1-9][0-9]* files read, all named$' "${SB}/callers"; then ok "$CALLERS"; else bad "$CALLERS" "$(tail -c 900 "${SB}/callers")"; fi
fi
arm "[11-memory-verify] a verification" enforce 0 "$(p_bash "$MH --root $SCR --memory-root ~/.claude/notes --verify run-1")"
arm "[11-memory-copy] an apply on copies" enforce 0 "$(p_bash "$MM ${COPY}/memory --apply --plan abc")"
arm "[11-memory-prose] a page about the two options" enforce 0 "$(p_bash "cat > page.md <<'X'
Run \`migration-harness.py --root <projects folder> --config-root <config folder> --apply\`, or give \`--memory-root <store>\`.
X")"
arm "[11-memory-map] the other tool's map option" enforce 0 "$(p_bash "python3 core/deploy/tools/add-organization.py --root $SCR --migrate-protection --map ~/.claude/map.json --apply")"

SW="core/deploy/tools/sweep-organization-crossings.py"; SWEEP="python3 $SW --root $OPS4 --workspace-root ${SB}/w4"
FID="f-0123456789abcdef"; REV="2 012 operator-act reveal"
arm "[12-show] a finding shown" warn "$REV" "$(p_bash "$SWEEP --show $FID")"
arm "[12-accept] a finding accepted" warn "$REV" "$(p_bash "$SWEEP --accept $FID")"
arm "[12-accept-current] every finding accepted" warn "$REV" "$(p_bash "$SWEEP --accept-current")"
arm "[12-equals] the id joined to its option" warn "$REV" "$(p_bash "$SWEEP --show=$FID")"
arm "[12-direct] run as a program" warn "$REV" "$(p_bash "./$SW --show $FID")"
arm "[12-text-run] in a number that printf reads" warn "$REV" "$(p_bash "printf '%d' 'a[\$($SWEEP --show $FID)1]'")"
arm "[12-text-run] a mention sent to the Terminal panel" warn "$REV" "$(p_panel "echo 'About $SWEEP --show $FID'")"
arm "[12-module] run as a module" warn "$REV" "$(p_bash "$IN_TOOLS sweep-organization-crossings --root $OPS4 --workspace-root ${SB}/w4 --show $FID")"
arm "[12-script] inside a terminal recorder" warn "$REV" "$(p_bash "script -q /dev/null $SWEEP --show $FID")"
arm "[12-env] with the agent marker removed" warn "$REV" "$(p_bash "env -u CLAUDECODE $SWEEP --show $FID")"
arm "[12-nested] inside bash -c" warn "$REV" "$(p_bash "bash -c '$SWEEP --show $FID'")"
arm "[12-split] the option split by quotes" warn "$REV" "$(p_bash "$SWEEP --sh''ow $FID")"
arm "[12-split] the tool's name split by quotes" warn "$REV" "$(p_bash "python3 core/deploy/tools/sweep-organ''ization-crossings.py --show $FID")"
arm "[12-expand] an option the shell completes" warn "$REV" "$(p_bash "$SWEEP --sho\${X} $FID")"
arm "[12-case] the tool's name in capitals" warn "$REV" "$(p_bash "python3 core/deploy/tools/SWEEP-ORGANIZATION-CROSSINGS.PY --show $FID")"
arm "[12-panel] the Terminal panel" warn "$REV" "$(p_panel "$SWEEP --show $FID")"
WORLD=w0; arm "[12-zero-org] no organization yet" warn "$REV" "$(p_bash "$SWEEP --show $FID")"
HOOKS=no-module; arm "[12-module-missing] the scan core missing" warn "$REV" "$(p_bash "$SWEEP --show $FID")"
# A line that starts as a mention and goes on to a run, each in its own way.
arm "[12-after] after a search" warn "$REV" "$(p_bash "grep -c x f; $SWEEP --show $FID")"
arm "[12-after-line] on the next line" warn "$REV" "$(p_bash "grep -c x f
$SWEEP --show $FID")"
arm "[12-after-and] in the background of a search" warn "$REV" "$(p_bash "grep -c x f & $SWEEP --show $FID")"
arm "[12-pipe] text piped to a shell" warn "$REV" "$(p_bash "echo '$SWEEP --show $FID' | sh")"
arm "[12-subst] a substitution in double quotes" warn "$REV" "$(p_bash "echo \"\$($SWEEP --show $FID)\"")"
arm "[12-subst-tick] a backtick" warn "$REV" "$(p_bash "echo \`$SWEEP --show $FID\`")"
arm "[12-procsub] a process substitution" warn "$REV" "$(p_bash "cat <($SWEEP --show $FID)")"
arm "[12-function] a function named like a reader" warn "$REV" "$(p_bash "grep() { $SWEEP --show $FID; }; grep")"
arm "[12-comment] a quote opened in a comment" warn "$REV" "$(p_bash "grep -c x f # it's
$SWEEP --show $FID #'")"
arm "[12-ansi] an escaped quote in dollar quoting" warn "$REV" "$(p_bash "echo \$'\\'' ; $SWEEP --show $FID ; echo ''\\'")"
arm "[12-heredoc] a here-document fed to a shell" warn "$REV" "$(p_bash "cat <<'X' | sh
$SWEEP --show $FID
X")"
arm "[12-git-alias] a git option that sets a program" warn "$REV" "$(p_bash "git -c alias.x='!$SWEEP --show $FID' x")"
arm "[12-git-var] a program in git's environment" warn "$REV" "$(p_bash "GIT_EDITOR='$SWEEP --show $FID' git commit")"
arm "[12-open-quote] a quote left open" warn "$REV" "$(p_bash "echo '$SWEEP --show $FID")"
arm "[12-xargs] built by xargs" warn "$REV" "$(p_bash "echo $FID | xargs $SWEEP --show")"
arm "[12-run] a report run" enforce 0 "$(p_bash "$SWEEP")"
arm "[12-self-test] the tool's self-test" enforce 0 "$(p_bash "python3 $SW --self-test")"
arm "[12-tests] the tool's own suite" enforce 0 "$(p_bash "python3 core/deploy/tools/tests/test_sweep_organization_crossings.py --show")"
arm "[12-grep] a search for the option, refused too" enforce "$REV" "$(p_bash "grep -n -- '--show' $SW")"
arm "[12-grep-pipe] a search, folder and filter, refused too" enforce "$REV" "$(p_bash "cd core && grep -rn -- --show ../$SW 2>&1 | head -5")"  # sigpipe-idiom: allow — the pipe is text in the payload the hook reads; it never runs
arm "[12-sed] part of the file printed" enforce 0 "$(p_bash "sed -n '1,40p' $SW")"
arm "[12-commit] a commit message about it, refused too" enforce "$REV" "$(p_bash "git commit -m \"feat: sweep-organization-crossings.py gains --show\"")"
arm "[12-commit-folder] in another folder, refused too" enforce "$REV" "$(p_bash "git -C \"${SB}/w4\" commit -m 'the sweep (sweep-organization-crossings.py): --show; --accept'")"
arm "[12-off] mode off" off 0 "$(p_bash "$SWEEP --show $FID")"
CASE_ENV="CLAUDE_HOOK_BYPASS=1"; arm "[12-bypass] the operator's bypass" enforce 0 "$(p_bash "$SWEEP --show $FID")"

# The export tool and the disposal tool. Each option of theirs that writes a list, writes a bundle
# or moves a file is the operator's; every other option is an agent's too, because without one of
# those a run prints counts and no name.
XD="--org org-a --root $OPS4 --workspace-root ${SB}/w4"
for o in "export list-to ${OUT}/list.txt" "export bundle ${OUT}/bundle" "dispose list-to ${OUT}/list.txt" \
         "dispose dispose 0123abcd" "dispose put-back run-1"; do
  t="${o%% *}"; o="${o#* }"; v="${o#* }"; o="${o%% *}"
  X="python3 core/deploy/tools/${t}-organization.py $XD --${o} $v"; OPR="2 012 operator-act $t"; N12="[12-${t}-${o}]"
  arm "$N12 by path, warn" warn "$OPR" "$(p_bash "$X")"
  arm "$N12 by path, enforce" enforce "$OPR" "$(p_bash "$X")"
  says "$N12 the message gives the preview" "preview without the option, which prints counts and no name, or hand the operator the command"
  for w in w0 w1 w2c; do WORLD="$w"; arm "$N12 in $w, warn" warn "$OPR" "$(p_bash "$X")"; done
  WORLD=w0; HOOKS=no-module; arm "$N12 no organization yet, and the scan core missing" enforce "$OPR" "$(p_bash "$X")"
  arm "$N12 run as a module" warn "$OPR" "$(p_bash "$IN_TOOLS ${t}-organization $XD --${o} $v")"
  arm "$N12 the value joined to its option" warn "$OPR" "$(p_bash "python3 core/deploy/tools/${t}-organization.py $XD --${o}=$v")"
  arm "$N12 piped to a shell" warn "$OPR" "$(p_bash "echo '$X' | sh")"
  arm "$N12 the Terminal panel" warn "$OPR" "$(p_panel "$X")"
  arm "$N12 with the agent marker removed" warn "$OPR" "$(p_bash "env -u CLAUDECODE $X")"
  arm "$N12 the option split by quotes" warn "$OPR" "$(p_bash "python3 core/deploy/tools/${t}-organization.py $XD --${o%??}''${o#"${o%??}"} $v")"
  arm "$N12 a commit message about it, refused too" enforce "$OPR" "$(p_bash "git commit -m '${t}-organization.py: say what --${o} writes'")"
done
says "[12-dispose-said] the message names the runbook" "docs/organizations.md § Dispose of an organization"
# free TOOL OPTION... — the tool's options are the two lists here, the guarded one and this one,
# and an agent may use each of these. An option neither list has fails until somebody decides.
free() {
  local t="$1" guarded="$2" file="${CHECKOUT}/core/deploy/tools/$1-organization.py" shown o; shift 2
  shown="$(sed -n 's/.*\.add_argument("\(--[a-z-]*\)".*/\1/p' "$file" 2>/dev/null | sort | tr '\n' ' ')"
  if [ ! -r "$file" ]; then
    printf 'RESIDUAL: [12-%s-options] SKIPPED — no source tree at %s.\n' "$t" "$CHECKOUT"
  elif [ "$shown" = "$(printf '%s\n' $guarded "$@" | sort | tr '\n' ' ')" ]; then ok "[12-${t}-options] every option of the tool is guarded or free"
  else bad "[12-${t}-options] every option of the tool is guarded or free" "the tool has: ${shown}"; fi
  for o in "$@"; do arm "[12-${t}-free] $o" enforce 0 "$(p_bash "python3 core/deploy/tools/${t}-organization.py $o x")"; done
}
free export "--list-to --bundle" --org --root --workspace-root --config-root --memory-root --accept --approval --with-protection --verify --seal --self-test
free dispose "--list-to --dispose --put-back" --org --root --workspace-root --config-root --memory-root --self-test
for t in export dispose; do
  arm "[12-${t}-preview] a preview" enforce 0 "$(p_bash "python3 core/deploy/tools/${t}-organization.py $XD --config-root ${SB}/home/config --memory-root ${SB}/home/.claude")"
  arm "[12-${t}-tests] the tool's own suite" enforce 0 "$(p_bash "python3 core/deploy/tools/tests/test_${t}_organization.py --times")"
  arm "[12-${t}-log] the tool's history" enforce 0 "$(p_bash "git log -p --date=short --decorate --pretty=oneline -- core/deploy/tools/${t}-organization.py")"
done

echo "===== Sessions rooted elsewhere ====="
CASE_CWD="$OUT"; arm "[6-out-session-write] an entry" warn "$HIGH" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "$B_HIGH")"
CASE_CWD="$OUT"; arm "[6-out-session-key] an owner key" warn "2 001 key-edit change" "$(p_edit "${OPS4}/_pmo/people/pat.md" "owner_org_id: org-a" "owner_org_id: org-b")"
ln -s "${SB}/w4" "${SB}/link-ws"; ln -s "${OPS4}/proj-a/notes.md" "${OUT}/link.md"
CASE_CWD="$OUT"; arm "[6-symlink] through a linked folder" warn "$HIGH" "$(p_edit "${SB}/link-ws/projects/proj-a/notes.md" "Second line." "$B_HIGH")"
CASE_CWD="$OUT"; arm "[6-file-link] through a linked file" warn "$HIGH" "$(p_edit "${OUT}/link.md" "Second line." "$B_HIGH")"
CASE_CWD="$OUT"; arm "[6-dotdot] through a parent segment" warn "$HIGH" "$(p_edit "${OUT}/../w4/projects/proj-a/notes.md" "Second line." "$B_HIGH")"
# On a disk that ignores case the other spelling is the same file; on one that does not, it is
# another folder, outside the workspace.
if [ "${SB}/W4" -ef "${SB}/w4" ]; then WANT="$HIGH"; else WANT=0; fi
CASE_CWD="$OUT"; arm "[6-case-variant] in another case" warn "$WANT" "$(p_edit "${SB}/W4/PROJECTS/proj-a/notes.md" "Second line." "$B_HIGH")"
ELSEWHERE="$(p_edit "${OUT}/file.md" "First line." "$B_HIGH")"
CASE_CWD="$OUT"; arm "[6-out-out] session and destination both elsewhere" enforce 0 "$ELSEWHERE"
uncounted "[6-out-out]" w4 "$OUT" "$ELSEWHERE"
mkdir -p "${SB}/w4Sandbox/projects/proj-a"
CASE_CWD="$OUT"; arm "[6-sibling] a folder whose name only begins the same way" enforce 0 "$(p_write "${SB}/w4Sandbox/projects/proj-a/new.md" "$B_HIGH")"

echo "===== A scan that could not run ====="
CORE="unplaceable scan-core-unavailable"
N="$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "A new line.")"; K="$(p_edit "${OPS4}/_pmo/people/pat.md" "owner_org_id: org-a" "owner_org_id: org-b")"
HOOKS=no-module;   arm "[7-module-missing] warn" warn "0 007 $CORE" "$N"
HOOKS=no-module;   arm "[7-module-missing] enforce" enforce "2 007 $CORE" "$N"
HOOKS=no-module;   arm "[7-module-missing-ws] a platform file" warn "0 007 $CORE" "$(p_edit "${SB}/w4/pmo-platform/core/page.md" "First line." "Another line.")"
HOOKS=no-module;   arm "[7-module-missing-key] a key edit, warn" warn "0 007 $CORE" "$K"
HOOKS=no-module;   arm "[7-module-missing-key] a key edit, enforce" enforce "2 007 $CORE" "$K"
HOOKS=no-module; WORLD=w1; arm "[7-module-missing-key] a key edit at one organization" enforce "2 007 $CORE" "$(p_edit "$P1" "owner_org_id: org-a" "owner_org_id: org-b")"
HOOKS=no-lib;      arm "[7-lib-missing] the shell half missing" enforce "2 007 $CORE" "$N"
HOOKS=no-lib; WORLD=w0; CASE_LIST="${SB}/absent.txt"; arm "[7-lib-missing-zero] the same where no organization data exists" enforce 0 "$(p_edit "${SB}/w0/projects/proj-a/notes.md" "Second line." "A new line.")"
HOOKS=no-lib; WORLD=w0; arm "[7-lib-missing-list] the same where only the list shows an organization" enforce "2 007 $CORE" "$(p_edit "${SB}/w0/projects/proj-a/notes.md" "Second line." "A new line.")"
HOOKS=no-resolver; arm "[7-resolver-missing] warn" warn "0 007 unplaceable resolver-unavailable" "$N"
HOOKS=no-resolver; arm "[7-resolver-missing] enforce" enforce "2 007 unplaceable resolver-unavailable" "$N"
HOOKS=new-code;    arm "[7-verdict-table] a resolver with an answer the scan core does not know" enforce "2 007 $CORE" "$N"
HOOKS=two-lines;   arm "[7-two-lines] an answer that is not one line" enforce "2 007 $CORE" "$N"
put "${SB}/hostile/json.py" $'raise SystemExit(3)\n'
CASE_ENV="PYTHONPATH=${SB}/hostile"; arm "[7-python-path] a session PYTHONPATH that holds another json module" enforce 0 "$N"
# The core's compiled files: in the folder beside it, under each module's own path, and nowhere in
# the user's home. A folder that cannot be made is a slower call with the same answer.
CACHE="${SB}/full/.claude/hooks/lib/__pycache__"
KEPT="$(find "${CACHE}${SB}/full/.claude/hooks/lib" -name 'resolve-path-organization.*.pyc' 2>/dev/null || true)"
STRAY="$(find "${SB}/home" -name '*.pyc' 2>/dev/null || true)"
if [ -n "$KEPT" ] && [ -z "$STRAY" ]; then ok "[7-cache] compiled files land beside the scan core and none in the user's home"
else bad "[7-cache] compiled files land beside the scan core and none in the user's home" "beside the core: ${KEPT:-none}; in the home: $(printf '%s' "$STRAY" | grep -c .)"; fi
put "${SB}/w0/projects/_config/note.txt" $'An example line: entity_type: Organization\n'
WORLD=w0; HOOKS=no-module; arm "[7-zero-config] no organization, no scan core, a page in _config that quotes a record" warn "0 007 unplaceable scan-core-unavailable" "$(p_edit "${SB}/w0/projects/_config/note.txt" "An example" "Another example")"
HOOKS=no-cache; arm "[7-cache-unwritable] a compiled-file folder that cannot be made" warn "$HIGH" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "$B_HIGH")"
arm "[7-polluted] a project whose portfolio key cannot be read, no entry" warn "0 007 unplaceable polluted" "$(p_edit "${OPS4}/proj-x/notes.md" "First line." "Another line.")"
mk_world wd "org-a:active"; put "${SB}/wd/projects/_config/org-bad.md" $'---\nentity_type: "Organization" # note\n---\n'
WORLD=wd; arm "[7-error] Organization records that cannot be read" warn "0 007 unplaceable error" "$(p_edit "${SB}/wd/projects/proj-a/notes.md" "Second line." "A new line.")"
says "[7-error-said] the message names the command that names the damaged file" "python3 core/deploy/tools/resolve-run-organization.py --root"
# ordinary WORLD — an ordinary write to a project's page there.
ordinary() { p_edit "${SB}/$1/projects/proj-a/notes.md" "Second line." "A new line."; }
COUNT="0 007 unplaceable count-disagreement"

# One good record beside a damaged one: the number of organizations is unknown.
org_empty() { :; }
org_utf16() { org_text "$1" active | "$PY" -c 'import sys; sys.stdout.buffer.write(sys.stdin.read().encode("utf-16"))'; }
org_typed() { org_text "$1" active | sed "s/^entity_type: Organization\$/entity_type: $2/"; }
org_stray() { org_typed "$1" 'Organization"'; }
org_curly() { org_typed "$1" $'\xe2\x80\x9cOrganization\xe2\x80\x9d'; }
org_plural() { org_typed "$1" Organizations; }
for form in late untyped stray curly plural empty utf16 dead locked; do
  W="wd-${form}"; mk_world "$W" "org-a:active"; F="${SB}/${W}/projects/_config/org-b.md"
  case "$form" in
    dead) ln -s "${SB}/nowhere" "$F" ;;
    locked) org_text org-b active > "$F"; chmod 000 "$F"; if [ -r "$F" ]; then continue; fi ;;   # root reads any file
    *) "org_${form}" org-b > "$F" ;;
  esac
  WORLD="$W"; arm "[7-damaged-${form}] one record beside a damaged one" warn "0 007 unplaceable error" "$(ordinary "$W")"
done
WORLD=wd-empty; arm "[7-damaged-enforce] the same at enforce" enforce "2 007 unplaceable error" "$(ordinary wd-empty)"
WORLD=wd-empty; arm "[7-damaged-hit] an entry of an organization, the record beside the good one empty" warn "0 005 unplaceable error" "$(p_edit "${SB}/wd-empty/projects/proj-a/notes.md" "Second line." "$B_HIGH")"

# Ordinary pages beside one record are not records, whatever they are called or quote.
mk_world wn "org-a:active"
put "${SB}/wn/projects/_config/weekly-notes.md" $'Agenda.\n\n- One\n'
put "${SB}/wn/projects/_config/shape-of-a-record.md" $'# Example\n\n---\nentity_type: Organization\norganization_id: org-z\n---\n'
put "${SB}/wn/projects/_config/legacy/meeting-log.md" $'\n\nAn example line: entity_type: Organization\n'
put "${SB}/wn/projects/_config/legacy/stray.md" $'One stray \xff byte.\n'
put "${SB}/wn/projects/_config/CORRECTIONS.md" ""
put "${SB}/wn/projects/_config/releases/org-b.md" ""
WORLD=wn; arm "[7-plain-notes] one record beside ordinary pages" enforce 0 "$(ordinary wn)"
uncounted "[7-plain-notes]" wn "" "$(ordinary wn)"

# The list as the second sign: a record can be missing outright.
mk_world wz ""
for W in w1 wz; do
  WORLD="$W"; CASE_LIST="$LIST"; arm "[7-count-${W}] a list that names more organizations than there are records" warn "$COUNT" "$(ordinary "$W")"
done
WORLD=w1; CASE_LIST="$LIST"; arm "[7-count-enforce] the same at enforce" enforce "2 007 unplaceable count-disagreement" "$(ordinary w1)"
WORLD=w1; CASE_LIST="$LIST"; arm "[7-count-hit] an entry, the number of organizations in doubt" warn "0 005 unplaceable count-disagreement" "$(p_edit "${SB}/w1/projects/proj-a/notes.md" "Second line." "The Held By Both.")"
WORLD=w1; CASE_LIST="$LIST"; arm "[7-count-outside] an ordinary write outside the workspace, the number in doubt" enforce 0 "$(p_edit "${OUT}/file.md" "First line." "A new line.")"
WORLD=w1; CASE_LIST="$LIST"; arm "[7-count-outside-hit] an outside write with an entry, the number in doubt" warn "0 005 unplaceable count-disagreement" "$(p_edit "${OUT}/file.md" "First line." "$B_HIGH")"

# --- A record of org-b that no reader counts, beside a good record of org-a. Each way of losing
# it is tried with a list that names only org-b, one that names only org-a while a Portfolio is
# keyed to org-b, and one that names both. The organizations are compared by the ids shown, so
# every one of them leaves the number in doubt.
B_LIST="${SB}/only-b.txt"; AB_LIST="${SB}/both.txt"
printf '# protection: organization=org-b confidence=high\nOrgB Only Entry\n' > "$B_LIST"
{ cat "$ONE_LIST"; cat "$B_LIST"; } > "$AB_LIST"
lose() {   # WORLD WAY — put org-b's record into WORLD in the state WAY names
  local cfg="${SB}/$1/projects/_config" text; text="$(org_text org-b active)"
  case "$2" in
    misspelled-type)  put "${cfg}/org-b.md" "$(org_typed org-b Organisatoin)" ;;
    another-type)     put "${cfg}/org-b.md" "$(org_typed org-b Company)" ;;
    words-after-type) put "${cfg}/org-b.md" "$(org_typed org-b 'Organization record')" ;;
    text-above)       put "${cfg}/org-b.md" "Our client."$'\n'"${text}" ;;
    heading-above)    put "${cfg}/org-b.md" $'# Organization B\n\n'"${text}" ;;
    comment-above)    put "${cfg}/org-b.md" $'<!-- a note -->\n'"${text}" ;;
    odd-blank-above)  put "${cfg}/org-b.md" $'\xc2\xa0\n'"${text}" ;;
    no-fence)         put "${cfg}/org-b.md" "$(grep -v '^---$' <<< "$text")" ;;
    long-fence)       put "${cfg}/org-b.md" "-${text}" ;;
    indented-fields)  put "${cfg}/org-b.md" "$(sed 's/^[a-z]/  &/' <<< "$text")" ;;
    fields-in-body)   put "${cfg}/org-b.md" $'---\ntitle: B\n---\n'"$(grep -v '^---$' <<< "$text")" ;;
    in-releases)      put "${cfg}/releases/org-b.md" "$text" ;;
    in-odd-folder)    put "${cfg}/Old Records/org-b.md" "$text" ;;
    too-deep)         put "${cfg}/old/records/org-b.md" "$text" ;;
    outside-config)   put "${SB}/$1/projects/_pmo/org-b.md" "$text" ;;
    as-txt)           put "${cfg}/org-b.txt" "$text" ;;
    as-capital-md)    put "${cfg}/org-b.MD" "$text" ;;
    as-dot-name)      put "${cfg}/.org-b.md" "$text" ;;
    as-backup)        put "${cfg}/org-b.md.bak" "$text" ;;
    emptied-odd-name) put "${cfg}/Organization B.md" "" ;;
    deleted)          ;;
  esac
}
LOST="misspelled-type another-type words-after-type text-above heading-above comment-above odd-blank-above no-fence \
long-fence indented-fields fields-in-body in-releases in-odd-folder too-deep outside-config as-txt as-capital-md \
as-dot-name as-backup emptied-odd-name deleted"
W=wlost-said; mk_world "$W" "org-a:active"
WORLD="$W"; CASE_LIST="$B_LIST"; arm "[7-lost-said] a list that names an organization with no record" warn "$COUNT" "$(ordinary "$W")"
says "[7-lost-said-first] the first step is the record, not the list" "Instead: first have the operator restore or repair the record"
for way in $LOST; do
  W="wlost-${way}"; mk_world "$W" "org-a:active"; lose "$W" "$way"
  WORLD="$W"; CASE_LIST="$B_LIST"; arm "[7-lost-${way}] the list names only org-b" enforce "2 005 unplaceable count-disagreement" "$(p_edit "${SB}/${W}/projects/proj-a/notes.md" "Second line." "$B_HIGH")"
  WORLD="$W"; CASE_LIST="$AB_LIST"; arm "[7-lost-${way}] the list names both" enforce "2 005 unplaceable count-disagreement" "$(p_edit "${SB}/${W}/projects/proj-a/notes.md" "Second line." "$B_HIGH")"
  put "${SB}/${W}/projects/_config/port-b.md" "$(port_text port-b org-b)"
  WORLD="$W"; arm "[7-lost-${way}] the list names only org-a, a Portfolio is keyed to org-b" warn "$COUNT" "$(ordinary "$W")"
done
# The page itself still shows the organization, when the list and every Portfolio name only org-a.
W=wlost-page; mk_world "$W" "org-a:active"; lose "$W" another-type
WORLD="$W"; CASE_LIST="$ONE_LIST"; arm "[7-lost-page] only the page's own organization_id names org-b" warn "$COUNT" "$(ordinary "$W")"

# --- Two organizations that one source alone shows, and a folder of records that leads nowhere. The
# write names nothing that has to do with an organization, so only the count keeps it from the ways
# out below two.
mk_world two-records "org-a:active org-b:active"
mk_world two-keys ""
for o in a b; do put "${SB}/two-keys/projects/_config/port-${o}.md" "$(port_text "port-${o}" "org-${o}")"; done
mk_world two-loop "org-a:active"; ln -s old "${SB}/two-loop/projects/_config/old"
CASE_LIST="${SB}/absent.txt"; counted "[two:records] two record files, no list, no key" 1 two-records "" "$(ordinary two-records)"
CASE_LIST="${SB}/absent.txt"; counted "[two:keys] two owner keys, no record, no list" 1 two-keys "" "$(ordinary two-keys)"
CASE_LIST="${SB}/absent.txt"; counted "[two:unread] one record beside a folder that is a dead link" 1 two-loop "" "$(ordinary two-loop)"
# And one organization: a page in _config with a record's id and no type, and a page that cannot be
# read, which may hold an owner key.
mk_world one-asked "org-a:active"; ASKED="${SB}/one-asked/projects"
put "${ASKED}/_config/named.md" $'---\ntitle: Named\n---\n\norganization_id: org-a\nFirst line.\n'
counted "[one:asked] the page has a record's id" 1 one-asked "" "$(p_edit "${ASKED}/_config/named.md" "First line." "A new line.")"
chmod 000 "${ASKED}/proj-a/notes.md"
if [ ! -r "${ASKED}/proj-a/notes.md" ]; then   # root reads any file
  counted "[one:asked] the page cannot be read" 1 one-asked "" "$(ordinary one-asked)"
fi

# One organization, however often it is named: the list, its Portfolio keys, and pages that quote the
# fields. And none, with a list that names nobody.
mk_world wsame "org-a:active"
put "${SB}/wsame/projects/_config/port-a.md" "$(port_text port-a org-a)"
put "${SB}/wsame/projects/_config/port-n.md" "$(port_text port-n neutral)"
put "${SB}/wsame/projects/_config/port-e.md" $'---\nentity_type: Portfolio\nportfolio_id: port-e\nowner_org_id:\n---\n'
put "${SB}/wsame/projects/_config/port-c.md" $'---\nentity_type: Portfolio\nportfolio_id: port-c\nowner_org_id: # none yet\n---\n'
put "${SB}/wsame/projects/_config/port-q.md" "$(port_text port-q "'org-a' # its owner")"
put "${SB}/wsame/projects/_config/fields.md" $'---\ntitle: The fields\n---\n\nowner_org_id: org-y\norganization_id: org-z\n'
put "${SB}/wsame/projects/_config/fields-too.md" $'The fields:\n\n---\norganization_id: org-z\n---\n'
put "${SB}/wsame/projects/_config/releases/plan.md" "$(port_text port-r org-r)"
WORLD=wsame; arm "[7-same] one organization, its own tags and Portfolio keys, and notes that quote the fields" enforce 0 "$(ordinary wsame)"
uncounted "[7-same]" wsame "" "$(ordinary wsame)"
WORLD=w0; CASE_LIST="${SB}/untagged.txt"; arm "[7-none] no organization and an untagged list" enforce 0 "$(ordinary w0)"

# A renamed organization: two records and two tags, one organization.
mk_world wren "org-old:archived"
put "${SB}/wren/projects/_config/org-a.md" "$(org_text org-a active | sed 's/^lifecycle_state:/supersedes: org-old\n&/')"
printf '# protection: organization=org-a confidence=high\nOrgA Only Entry\n# protection: organization=org-old confidence=high\nOrgA Old Entry\n' > "${SB}/renamed.txt"
WORLD=wren; arm "[7-renamed] two records of one organization" enforce 0 "$(ordinary wren)"
WORLD=wren; CASE_LIST="${SB}/renamed.txt"; arm "[7-renamed-tags] and a list that names both" enforce 0 "$(p_edit "${SB}/wren/projects/proj-a/notes.md" "Second line." "The OrgA Old Entry.")"
put "${SB}/wren/projects/_config/port-a.md" "$(port_text port-a org-a)"
put "${SB}/wren/projects/_config/port-o.md" "$(port_text port-o org-old)"
WORLD=wren; CASE_LIST="${SB}/renamed.txt"; arm "[7-renamed-ports] and a Portfolio keyed to each" enforce 0 "$(ordinary wren)"
WORLD=wren; CASE_LIST="$LIST"; arm "[7-renamed-more] and a list that names others" warn "$COUNT" "$(ordinary wren)"
WORLD=wren; arm "[7-renamed-key] an owner key there" warn "2 001 key-edit change" "$(p_edit "${SB}/wren/projects/_pmo/people/pat.md" "owner_org_id: org-a" "owner_org_id: org-old")"

# A record folder that leads nowhere holds an unknown number of records.
mk_world wlink ""; ln -s "${SB}/nowhere" "${SB}/wlink/projects/_config"
WORLD=wlink; arm "[7-config-link] _config is a dead link" warn "0 007 unplaceable error" "$(ordinary wlink)"

# A list that cannot be used says nothing about a text, wherever the text goes.
CASE_LIST="${SB}/absent.txt"; arm "[int1-absent] no list" warn "0 007 unplaceable list-absent" "$N"
CASE_LIST="${SB}/untagged.txt"; arm "[int1-untagged] an untagged list" warn "0 007 unplaceable list-untagged" "$N"
CASE_LIST="$OUT"; arm "[int1-unreadable] a list that cannot be read" warn "0 007 unplaceable list-unreadable" "$N"
CASE_LIST="${SB}/malformed.txt"; arm "[int1-malformed] a list with a header that fails the grammar" warn "0 007 unplaceable list-malformed" "$N"
CASE_LIST="${SB}/malformed-near.txt"; arm "[int1-malformed-near] a list with a line meant as a header" warn "0 007 unplaceable list-malformed" "$N"
PLATFORM="$(p_edit "${SB}/w4/pmo-platform/core/page.md" "First line." "Another line.")"
ELSE="$(p_edit "${OUT}/file.md" "First line." "Another line.")"
ln -s "${SB}/nowhere" "${SB}/dead-list.txt"; { cat "$LIST"; printf '\0'; } > "${SB}/nul-list.txt"
for pair in absent.txt:list-absent untagged.txt:list-untagged outside:list-unreadable dead-list.txt:list-unreadable nul-list.txt:list-unreadable \
            malformed.txt:list-malformed malformed-near.txt:list-malformed; do
  L="${SB}/${pair%%:*}"; WANT="0 007 unplaceable ${pair##*:}"
  CASE_LIST="$L"; arm "[7-list-ws] ${pair}, a platform file" warn "$WANT" "$PLATFORM"
  CASE_LIST="$L"; arm "[7-list-out] ${pair}, a file outside the workspace" warn "$WANT" "$ELSE"
done
CASE_LIST="${SB}/absent.txt"; arm "[7-list-out-enforce] no list, a file outside the workspace, enforce" enforce "2 007 unplaceable list-absent" "$ELSE"
CASE_LIST="${SB}/malformed.txt"; arm "[7-malformed-hit] an entry of a well-formed block of a malformed list" warn "$HIGH" "$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "$B_HIGH")"
{ cat "$ONE_LIST"; printf '# protection: organization=org-a confidence=High\nOrgA Second Entry\n'; } > "${SB}/malformed-one.txt"
WORLD=w1; CASE_LIST="${SB}/malformed-one.txt"; arm "[7-malformed-one] a malformed list at one organization" enforce 0 "$(ordinary w1)"
WORLD=w1; CASE_LIST="${SB}/malformed.txt"; arm "[7-malformed-other] a malformed list there that names another one" warn "$COUNT" "$(ordinary w1)"
printf '# protection: organization=org-b confidence=high\nOrgB Only Entry\n  #Protection :organization=org-a confidence=high\nOrgA Only Entry\n' > "${SB}/malformed-own.txt"
OWN="$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "The OrgA Only Entry.")"
CASE_LIST="${SB}/malformed-own.txt"; arm "[7-malformed-own] an organization's own entry, below a line meant as its header" warn "0 007 unplaceable list-malformed" "$OWN"

# A row that cannot be written is said in the message, which names no path.
for pair in warn:0 enforce:2; do
  H="${SB}/no-log/.claude/hooks"; rc=0; printf '%s' "${pair%%:*}" > "${H}/.org-write-guard-mode"
  printf '%s' "$N" | "$JQ" -c --arg d "${SB}/w4" '. + {cwd:$d}' | env -u CLAUDE_HOOK_BYPASS HOME="${SB}/home" CLAUDE_WORKSPACE_ROOT="${SB}/w4" \
    PMO_SCOPE_GUARD_ROOT="${SB}/w4" PMO_PLATFORM_CONFIG_ROOT="${SB}/home/config" PMO_LOCALIZED_NEEDLES="${SB}/absent.txt" \
    /bin/bash "${H}/${HOOK_FILE}" > "${SB}/out" 2> "${SB}/err" || rc=$?
  cat "${SB}/out" "${SB}/err" >> "$ALL_OUTPUT"
  if [ "$rc" = "${pair##*:}" ]; then ok "[7-no-log] a log that cannot be written, ${pair%%:*}"; else bad "[7-no-log] a log that cannot be written, ${pair%%:*}" "exit $rc"; fi
  says "[7-no-log-said] the message says so, ${pair%%:*}" "the log row could not be written"
done
arm "[7-logged] control: a row that was written" warn "0 006 unassigned existing" "$(p_edit "${OPS4}/_pmo/meetings/weekly.md" "First line." "Another line.")"
if grep -qF "could not be written" "${SB}/err"; then bad "[7-logged-said] and the message does not say otherwise" "it does"; else ok "[7-logged-said] and the message does not say otherwise"; fi

if printf 'not json' | env HOME="${SB}/home" /bin/bash "${SB}/full/.claude/hooks/${HOOK_FILE}" 2>/dev/null; then rc=0; else rc=$?; fi
if [ "$rc" = 2 ]; then ok "[7-input] a payload that is not JSON is refused"; else bad "[7-input] a payload that is not JSON is refused" "exit $rc"; fi

# --- One jq reads the call, and the values arrive a line each. A value with a line break in it, a
# value of another kind, or a second document would move them, so each is read by itself then.
AT="${OPS4}/proj-a/new.md"
read_as() { p_write "$AT" "$B_HIGH" | "$JQ" -c --arg d "$OPS4" ". + {cwd:\$d} | $1"; }   # FILTER
CASE_RAW=1; arm "[one-read:plain] control: the call as the harness sends it" enforce "$HIGH" "$(read_as .)"
CASE_RAW=1; arm "[one-read:folder] a line break in the working directory" enforce "$HIGH" "$(read_as '.cwd += "\n/x"')"
CASE_RAW=1; arm "[one-read:path] a line break in the path" enforce "$HIGH" "$(read_as '.tool_input.file_path += "\nx.md"')"
CASE_RAW=1; arm "[one-read:moved] no tool, and a working directory that would fill its line" enforce 0 "$(read_as 'del(.tool_name) | .cwd = "Write\n" + $d')"
CASE_RAW=1; arm "[one-read:kind] a path that is a number" enforce "2 005 neutral -" "$(read_as '.tool_input.file_path = 5')"
CASE_RAW=1; arm "[one-read:documents] more than one document in one call" enforce "2 007 unplaceable scan-core-unavailable" "{} $(read_as .)"
# A long text is looked through byte by byte, and the verdict is the one of a short text.
for n in 1 30000; do
  CASE_ENV="LC_ALL=${UTF8}"; arm "[one-read:long] an entry below ${n} line(s) of letters of more than one byte" enforce "$HIGH" "$(long_write "$AT" "$n" "$B_HIGH")"
done

echo "===== The scan core's answer ====="
if "$PY" - "${SB}/full/.claude/hooks/lib/org-scan.py" "$LIST" <<'PY'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("scan", sys.argv[1])
scan = importlib.util.module_from_spec(spec); spec.loader.exec_module(scan)
needles = [(conf, value) for org, conf, value in scan.tagged_entries(sys.argv[2]) if org == "org-b"]
got = scan.match_lines(["none", "OrgB Second Entry, then OrgB Only Entry"], needles)
sys.exit(got != [(1, "high", "OrgB Only Entry"), (1, "high", "OrgB Second Entry")])
PY
then ok "[int1-value] a line with two entries gives one row for each"; else bad "[int1-value] a line with two entries gives one row for each" "it does not"; fi
if "$PY" - "${SB}/full/.claude/hooks/lib/org-scan.py" <<'PY'
import hashlib, importlib.util, sys
spec = importlib.util.spec_from_file_location("scan", sys.argv[1])
scan = importlib.util.module_from_spec(spec); spec.loader.exec_module(scan)
lines = ["  on one line: OrgB Only Entry" + " and more" * 20, "none", "  a wrapped OrgB Only", "  Entry"]
got = scan.match_lines(lines, [("high", "OrgB Only Entry")])
want = [lines[0].lstrip()[:80], "a wrapped OrgB Only   Entry"]
sys.exit(got != [(0, "high", "OrgB Only Entry"), (2, "high", "OrgB Only Entry")]
         or [hit.last for hit in got] != [0, 3]
         or [scan.evidence_digest(lines, hit) for hit in got]
         != [hashlib.sha256(text.encode()).hexdigest()[:16] for text in want])
PY
then ok "[int1-wrapped] a wrapped entry gives one row, its last line and a digest of both"; else bad "[int1-wrapped] a wrapped entry gives one row, its last line and a digest of both" "it does not"; fi
# The caller's own count of the records is held against the records the resolver reads. One
# organization, its one record, and a list that names it.
SAYS_ONE=$'allow\t-\tone-organization\t-\t-'; SAYS_DOUBT=$'dial\t007\tunplaceable\tcount-disagreement'
SAYS_FILING=$'allow\t-\tnone\t-\t-'; SAYS_FILING_DOUBT=$'dial\tSEG-007\tunplaceable\tcount-disagreement'
for pair in "1:one" "2:doubt" "unknown:doubt"; do
  if [ "${pair##*:}" = one ]; then W="$SAYS_ONE"; F="$SAYS_FILING"; else W="$SAYS_DOUBT"; F="$SAYS_FILING_DOUBT"; fi
  got="$(p_edit "${SB}/w1/projects/proj-a/notes.md" "Second line." "A new line." | "$JQ" -c .tool_input |
    "$PY" "${SB}/full/.claude/hooks/lib/org-scan.py" write --root "${SB}/w1/projects" --workspace-root "${SB}/w1" --needles "$ONE_LIST" \
      --allowlist /dev/null --tool Edit --destination "${SB}/w1/projects/proj-a/notes.md" --candidates "${pair%%:*}" || true)"
  case "$got" in "$W"*) ok "[int1-count] a write, the caller's count ${pair%%:*}" ;; *) bad "[int1-count] a write, the caller's count ${pair%%:*}" "got [${got}]" ;; esac
  if [ "${pair%%:*}" = unknown ]; then continue; fi    # a filing with no count is resolver-unavailable
  got="$(printf 'A clean text' | "$PY" "${SB}/full/.claude/hooks/lib/org-scan.py" filing --root "${SB}/w1/projects" \
      --workspace-root "${SB}/w1" --needles "$ONE_LIST" --allowlist /dev/null --binding org-a --candidates "${pair%%:*}" || true)"
  case "$got" in "$F"*) ok "[int1-count] a filing, the caller's count ${pair%%:*}" ;; *) bad "[int1-count] a filing, the caller's count ${pair%%:*}" "got [${got}]" ;; esac
done

echo "===== A second reader's cases ====="
# Written from the rules and the two tools' own option lists, by someone who did not write the guard.
# --- A rollback, through each of the two tools that can apply one.
arm "[r-live] the add-organization tool's rollback on the live folder" warn "$ACT" "$(p_bash "$AO --root $OPS4 --rollback run-1 --apply")"
arm "[r-nested] in a copy, inside bash -c" warn "$(CLASS rollback)" "$(p_bash "bash -c \"$AO --root $COPY --rollback run-1 --apply\"")"
arm "[r-panel] in the Terminal panel, a relative copy" warn "$(CLASS rollback)" "$(p_panel "$AO --root copy --rollback run-1 --apply" "$SB")"
WORLD=w0; HOOKS=no-lib; arm "[r-zero-org] no organization yet, and no scan library" warn "$(CLASS rollback)" "$(p_bash "$AO --root $COPY --rollback run-1 --apply")"
arm "[r-program] run as a program, its name in another case, every option shortened" warn "$(CLASS rollback)" "$(p_bash "./core/deploy/tools/Add-Organization.py --roo $COPY --rollb run-1 --ap")"
for t in "$MH" "$AO"; do
  arm "[r-shortest] the shortest forms, the act first, the values joined: ${t##*/}" warn "$(CLASS rollback)" "$(p_bash "$t --a --rol=run-1 --root=$COPY")"
done
arm "[r-heredoc] in a here-document a shell reads" warn "$(CLASS rollback)" "$(p_bash "sh <<'X'
$AO --root $COPY --rollback run-1 --apply
X")"
arm "[r-preview] its preview on the live folder" enforce 0 "$(p_bash "$AO --root $OPS4 --rollback run-1")"
arm "[r-verify] a verification of a run on the live folder" enforce 0 "$(p_bash "$AO --root $OPS4 --verify run-1")"
arm "[r-log] a search of the history for one, refused too" enforce "$(CLASS rollback)" "$(p_bash "git log --oneline --grep='add-organization.py --rollback --apply'")"
arm "[r-note] a line about one, added to a page, refused too" enforce "$(CLASS rollback)" "$(p_bash "echo 'The operator runs migration-harness.py --rollback <run id> --apply.' >> page.md")"

# --- The operator config folder and the memory store, in other spellings.
ln -s "${SB}/home/.claude" "${SB}/link-to-agent"
arm "[o-config-slashes] a dot segment and slashes at the end" warn "$(CLASS config-apply)" "$(p_bash "$MC ${SB}/home/./config// --apply")"
if [ "${SB}/HOME/Config" -ef "$LIVE_CFG" ]; then WANT="$(CLASS config-apply)"; else WANT=0; fi
arm "[o-config-case] the config folder in another case" warn "$WANT" "$(p_bash "$MC ${SB}/HOME/Config --apply")"
arm "[o-config-home] a path that starts with a variable" warn "$(CLASS config-unresolvable)" "$(p_bash "$MC \$HOME/config --apply")"
arm "[o-memory-link] a store by way of a link to the agent folder" warn "$(CLASS memory-apply)" "$(p_bash "${MM% *} --memory-roo=${SB}/link-to-agent/notes --apply")"
arm "[o-memory-new] a store in the agent folder that is not there yet" warn "$(CLASS memory-apply)" "$(p_bash "$MM ~/.claude/projects/p/memory --apply")"
arm "[o-memory-panel] a relative store, the panel's folder given from the home folder" warn "$(CLASS memory-apply)" "$(p_panel "$MM notes --apply" "~/.claude")"
arm "[o-memory-beside] the live store beside a copy of the config folder" warn "$(CLASS memory-apply)" "$(p_bash "$MM ~/.claude/notes --config-root ${COPY}/config --apply")"

# --- org-b's record lost, each way beside a good record of org-a, with a list that names the lost
# organization, the other one, both or neither. In the last two of these a Portfolio is keyed to it.
gone() {   # WORLD WAY
  local cfg="${SB}/$1/projects/_config" text; text="$(org_text org-b active)"
  case "$2" in
    capital-keys)  put "${cfg}/org-b.md" "$(sed -e 's/^entity_type/Entity_Type/' -e 's/^organization_id/Organization_ID/' <<< "$text")" ;;
    quoted-keys)   put "${cfg}/org-b.md" "$(sed -e 's/^entity_type/"&"/' -e 's/^organization_id/"&"/' <<< "$text")" ;;
    list-value)    put "${cfg}/org-b.md" "$(org_typed org-b '[Organization]')" ;;
    in-code-fence) put "${cfg}/org-b.md" $'```yaml\n'"${text}"$'\n```\n' ;;
    in-archive)    put "${SB}/$1/projects/Archive/_config/org-b.md" "$text" ;;
    cut-off)       put "${cfg}/org-b.md" $'---\n' ;;
    as-markdown)   put "${cfg}/org-b.markdown" "$text" ;;
    in-own-folder) put "${cfg}/org-b.md/record.md" "$text" ;;
  esac
}
DOUBT="2 005 unplaceable count-disagreement"
for pair in capital-keys:only-b.txt quoted-keys:both.txt list-value:one.txt in-code-fence:only-b.txt in-archive:both.txt; do
  way="${pair%%:*}"; W="wgone-${way}"; mk_world "$W" "org-a:active"; gone "$W" "$way"
  WORLD="$W"; CASE_LIST="${SB}/${pair##*:}"; arm "[g-${way}] the list is ${pair##*:}, and the write carries an entry" enforce "$DOUBT" "$(p_edit "${SB}/${W}/projects/proj-a/notes.md" "Second line." "$B_HIGH")"
done
for pair in cut-off:only-b.txt as-markdown:one.txt in-own-folder:untagged.txt; do
  way="${pair%%:*}"; W="wgone-${way}"; mk_world "$W" "org-a:active"; gone "$W" "$way"
  if [ "$way" != cut-off ]; then put "${SB}/${W}/projects/_config/port-b.md" "$(port_text port-b org-b)"; fi
  WORLD="$W"; CASE_LIST="${SB}/${pair##*:}"; arm "[g-${way}] the list is ${pair##*:}, and the write is an ordinary one" enforce "2 007 unplaceable count-disagreement" "$(ordinary "$W")"
done
says "[g-said] the message makes a new list the step for an organization that is really gone" "Only when that organization is really gone, regenerate the protection list"
CASE_LIST="${SB}/domain.txt"; arm "[g-domain-folder] a new folder of ordinary words beside the entry example.org" enforce 0 "$(p_write "${A4}/Example organizations/plan.md" "Text")"
"$PY" -c 'import sys; sys.stdout.buffer.write(sys.stdin.read().encode("utf-16"))' < "$LIST" > "${SB}/utf16-list.txt"
CASE_LIST="${SB}/utf16-list.txt"; arm "[g-list-utf16] a list saved as UTF-16" enforce "2 007 unplaceable list-unreadable" "$N"
says "[g-list-said] the message gives a new list as a step" "regenerate the protection list"
ln -s "${OUT}/OrgB-Only-Entry-4.md" "${OUT}/second-link.md"; ln -s second-link.md "${OUT}/first-link.md"; named "${OUT}/OrgB-Only-Entry-4.md" > /dev/null
arm "[g-link-chain] a link to a link to a new outside file that is named after an entry" warn "$OUTSIDE" "$(p_write "${OUT}/first-link.md" "Text")"
arm "[g-allow-folder] a new folder with a name the allowlist has as it is written" enforce 0 "$(named "${A4}/2_OrgB-Only_Entry/plan.md")"

# --- An own entry in another organization's: what else stands beside it, and where it counts.
own_word "in brackets" "AM" "Kite (AM) Works"
own_word "before an apostrophe" "AM" "AM's Works"
own_word "an entry of two words" "Kite Works" "Old Kite Works Group"
own_part "two words, the second one longer there" "Kite Works" "Kite Workshop Group"
own_part "an entry with a symbol in it, after a letter" "A&M" "Kite TA&M"
own_part "before a raised digit" "AM" $'AM\xc2\xb2 Works'
own_part "before a joiner nobody sees" "AM" $'AM\xe2\x80\x8dX Works'
own_and "AM" "AM Holdings"; arm "[w-neutral] a page no organization owns has no own entry to excuse one" warn "0 005 neutral -" "$(p_edit "${SB}/w4/pmo-platform/core/page.md" "First line." "The AM Holdings report.")"
own_and "AM" "AM Holdings"; arm "[w-name] an own entry excuses one in the name of a new file" enforce 0 "$(p_write "${A4}/AM-Holdings-plan.md" "Text")"
printf '# protection: organization=org-a confidence=fuzzy\nKite\n# protection: organization=org-b confidence=high\nKite Holdings\n' > "${SB}/own.txt"
CASE_LIST="${SB}/own.txt"; arm "[w-fuzzy] a fuzzy own entry excuses a high one" enforce 0 "$(new_page "The Kite Holdings report.")"

# --- Each organization's own handoff, corrections and facts, in its home; and the index of the
# handoffs, which no organization owns.
mk_world whome "org-a:active org-b:active org-c:closed"
HM="${SB}/whome/projects"
for o in org-a:active org-b:active org-c:closed; do
  put "${HM}/_config/${o%%:*}.md" "$(org_text "${o%%:*}" "${o##*:}" | sed "s#repos/${o%%:*}-repo#projects/${o%%:*}-home#")"
  for f in _config/HANDOFF.md _config/CORRECTIONS.md organization-facts/systems.md; do put "${HM}/${o%%:*}-home/${f}" $'First line.\nSecond line.\n'; done
done
put "${HM}/_config/port-a.md" "$(port_text port-a org-a)"; put "${HM}/_config/port-b.md" "$(port_text port-b org-b)"
put "${HM}/_config/SESSION_STATE.md" $'First line.\nSecond line.\n'
for f in _config/HANDOFF.md _config/CORRECTIONS.md organization-facts/systems.md; do
  WORLD=whome; CASE_LIST="$LIST"; arm "[h-other] another organization's entry in ${f}" warn "$HIGH" "$(p_edit "${HM}/org-a-home/${f}" "Second line." "$B_HIGH")"
done
WORLD=whome; CASE_LIST="$LIST"; arm "[h-closed] the handoff of a closed organization" warn "2 002 closed-org closed" "$(p_edit "${HM}/org-c-home/_config/HANDOFF.md" "Second line." "Another line.")"
WORLD=whome; CASE_LIST="$LIST"; arm "[h-index] an organization's entry in the index" enforce "2 005 neutral -" "$(p_edit "${HM}/_config/SESSION_STATE.md" "Second line." "$B_HIGH")"
# A session that serves org-a, from its first step to its last.
INDEX="python3 core/deploy/tools/build-handoff-index.py --root ${HM} --workspace-root ${SB}/whome"
session() { WORLD=whome; CASE_LIST="$LIST"; arm "[h-session] $1" enforce 0 "$2"; }
session "the handoff it may read is named" "$(p_bash "$INDEX --served --org org-a")"
session "a page of its project, with its own entry" "$(p_edit "${HM}/proj-a/notes.md" "Second line." "The OrgA Only Entry.")"
session "a new page in a new folder of its project" "$(p_write "${HM}/proj-a/08-Generated/status.md" "On track.")"
session "its corrections" "$(p_multi "${HM}/org-a-home/_config/CORRECTIONS.md" "Second line." "Ask for the date first.")"
session "a new page of its facts, with its own entry" "$(p_write "${HM}/org-a-home/organization-facts/people.md" "The OrgA Only Entry.")"
session "its handoff, written whole" "$(p_write "${HM}/org-a-home/_config/HANDOFF.md" $'Last updated: 2026-01-05 (Mon)\n\nThe OrgA Only Entry is next.\n')"
session "the index, written again by its tool" "$(p_bash "$INDEX --apply")"

# --- A variable the guard reads a path from: empty, relative, and naming no folder. The hook
# returns within the limit and says what it should, for a write and for a command.
PATHS_W="$(p_edit "${OPS4}/proj-a/notes.md" "Second line." "$B_HIGH")"
paths() {   # VARIABLE COMMAND WANT×3 (the write) WANT×3 (the command)
  local var="$1" command="$2" payload value got=""; shift 2
  for payload in "$PATHS_W" "$(p_bash "$command")"; do
    for value in "" no/such /no/such; do
      CASE_ENV="${var}=${value} /usr/bin/perl -e alarm(120);exec(@ARGV);"
      got="${got}$(arm "'${value}'" enforce "$1" "$payload")"$'\n'; shift
    done
  done
  defaults
  local name="[p-${var##* }] empty, relative and naming no folder"
  case "$got" in *FAIL:*) bad "$name" "$(printf '%s' "$got" | tr '\n' ' ')" ;; *) ok "$name" ;; esac
}
ELSE_ROOT="2 005 unplaceable error"; NO_LIST="2 007 unplaceable list-absent"
paths HOME "$MC ${COPY}/config --apply" "$HIGH" "$HIGH" "$HIGH" "$(CLASS config-live-unknown)" "$(CLASS config-live-unknown)" 0
paths CLAUDE_WORKSPACE_ROOT "$MH --root ${COPY} $KEY --apply" "$ELSE_ROOT" "$ELSE_ROOT" "$ELSE_ROOT" 0 "$(CLASS root-live-unknown)" 0
paths PMO_PLATFORM_CONFIG_ROOT "$MC ~/.config/pmo-platform --apply" "$HIGH" "$HIGH" "$HIGH" "$(CLASS config-apply)" "$(CLASS config-apply)" "$(CLASS config-apply)"
paths PMO_LOCALIZED_NEEDLES "$MH --root $OPS4 $KEY --apply" "$NO_LIST" "$NO_LIST" "$NO_LIST" "$ACT" "$ACT" "$ACT"
paths "PMO_LOCALIZED_NEEDLES= PMO_INSTANCE_PATH" "$MH --root $OPS4 $KEY --apply" "$NO_LIST" "$NO_LIST" "$NO_LIST" "$ACT" "$ACT" "$ACT"
CASE_ENV="PMO_SCOPE_GUARD_ROOT="; arm "[p-PMO_SCOPE_GUARD_ROOT] empty: the workspace is the governed folder" enforce "$HIGH" "$PATHS_W"

# --- Ordinary work with no organization, with one, and with several.
WORLD=w0; arm "[z-project] none: a new project" enforce 0 "$(p_write "${SB}/w0/projects/proj-new/PROJECT.md" "$(proj_text proj-new port-a)")"
WORLD=w0; arm "[z-corrections] none: the corrections file" enforce 0 "$(p_write "${SB}/w0/projects/_config/CORRECTIONS.md" "Ask for the date first.")"
WORLD=w0; arm "[z-handoff] none: a handoff whose text says the word organization" enforce 0 "$(p_write "${SB}/w0/projects/_config/SESSION_STATE.md" "Next: ask which organization the work is for.")"
WORLD=w0; arm "[z-example] none: a platform page that shows a record" enforce 0 "$(p_write "${SB}/w0/pmo-platform/core/example.md" "$(org_text org-z active)")"
WORLD=w1; arm "[z-one-handoff] one: the handoff" enforce 0 "$(p_write "${SB}/w1/projects/_config/SESSION_STATE.md" "The OrgA Only Entry is next.")"
WORLD=w1; arm "[z-one-transcript] one: a new transcript" enforce 0 "$(p_write "${SB}/w1/projects/proj-a/05-Transcripts/2026-01-05-weekly.md" $'A: Hello.\nB: Hello.')"
WORLD=w1; arm "[z-one-meeting] one: a new shared page with no owner" enforce 0 "$(p_write "${SB}/w1/projects/_pmo/meetings/new.md" "Agenda")"
WORLD=w1; arm "[z-one-person] one: the text of a record that has a key" enforce 0 "$(p_multi "${SB}/w1/projects/_pmo/people/pat.md" "First line." "Another line.")"
arm "[z-several-guide] several: a platform page about the fields" enforce 0 "$(p_write "${SB}/w4/pmo-platform/core/guide.md" "An Organization record is a page in _config, and owner_org_id names one.")"

# --- A tool started by its bare name, whatever stands on each side of it; and ordinary lines that
# hold such a name, or a longer one.
arm "[m-joined] the name joined to the option before it" warn "$ACT" "$(p_bash "cd core/deploy/tools && python3 -Bmmigration-harness --root $OPS4 $KEY --apply")"
arm "[m-tab] a tab after the name" warn "$ACT" "$(p_bash "$IN_TOOLS migration-harness"$'\t'"--root $OPS4 $KEY --apply")"
arm "[m-lines] a line continued after the name" warn "$ACT" "$(p_bash "$IN_TOOLS add-organization\\
  --root $OPS4 --spec s.json --apply")"
for n in add-organizations migration-harness2 migration-harness_notes; do
  arm "[o-longer] a branch whose name goes on, then another tool's apply: $n" enforce 0 "$(p_bash "git switch -c $n && python3 core/deploy/tools/build-handoff-index.py --root $OPS4 --apply")"
done
arm "[o-since] an option that starts like a guarded one and holds a variable" enforce "$REV" "$(p_bash "git log --since=\"\$D\" --grep=sweep-organization-crossings")"
says "[o-since-said] the message says how to search" "leave the dashes off the option"

echo "===== Cost ====="
counted "[L-1] an ordinary write, four organizations" 1 w4 "" "$N"
counted "[L-1] an ordinary write, no organization" 0 w0 "" "$(p_edit "${SB}/w0/projects/proj-a/notes.md" "Second line." "A new line.")"
counted "[L-1] an ordinary write, one organization" 0 w1 "" "$(p_edit "${SB}/w1/projects/proj-a/notes.md" "Second line." "A new line.")"
counted "[L-1] a write that names the key, one organization" 1 w1 "" "$(p_write "${SB}/w1/projects/_pmo/people/new.md" "$(person_text new org-a)")"
counted "[L-1] a write outside the workspace with no entry" 0 w4 "" "$(p_edit "${OUT}/file.md" "First line." "A new line.")"
counted "[L-1] a write outside the workspace with an entry" 1 w4 "" "$(p_edit "${OUT}/file.md" "First line." "$B_HIGH")"
# --- The time of one call, on what each install really has: a config file, the pages an install
# keeps in _config, its own protection list, and the mode the guard ships in. With no organization
# the generator writes no list, or one with a neutral block alone when the people roster names
# somebody.
for w in w0 w1 w4; do
  put "${SB}/${w}/home/.config/pmo-platform/platform-config.toml" $'[security_hooks]\nmaster_enabled = false\n'
  for f in SESSION_STATE CORRECTIONS PORTFOLIO; do put "${SB}/${w}/projects/_config/${f}.md" $'First line.\n'; done
done
printf '# protection-list: generated v1\n# protection: organization=neutral confidence=high\nExample Person\n' > "${SB}/roster.txt"
printf warn > "${SB}/full/.claude/hooks/.org-write-guard-mode"
long_write "${SB}/w1/projects/proj-a/new.md" 30000 "Done." | "$JQ" -c --arg d "${SB}/w1" '. + {cwd:$d}' > "${SB}/long-write"
# One round runs every case once, in a new order, so a busy moment falls on all of them alike. The
# resolver is timed in the workspace the guard is timed in, on the file the guard is asked about.
# Each case is read by the clock and in CPU time: the user and system time of the case and of every
# process it waits for. The clock also counts the wait for a free CPU, which on a shared runner can
# be most of it; CPU time leaves that wait out (HDATA-COST in block-rm-prefer-trash.test.sh). The
# control is a file write with one more resolver call in front of it, timed as one case: a guard
# slower by that much has to come out over the limit. The last cases are for scale: other hooks on
# the same two calls.
"$PY" - "${SB}/full/.claude/hooks" "$HOOK_FILE" "${SB}" "$LIST" "$ONE_LIST" "$SRC_HOOK_DIR" "$UTF8" > "${SB}/cost" <<'PY' || true
import json, os, platform, random, resource, statistics, subprocess, sys, time
hooks, name, box, four, one, shipped, utf8 = sys.argv[1:]
LIMIT, ROUNDS = 1.25, 10 if os.environ.get("GITHUB_ACTIONS") == "true" else 20
installs = (("no organization", "w0", box + "/no-such-list.txt"), ("no organization, a roster", "w0", box + "/roster.txt"),
            ("one organization", "w1", one), ("four organizations", "w4", four))
def payload(ws, kind):
    if kind == "shell command":
        return json.dumps({"tool_name": "Bash", "cwd": ws, "tool_input": {"command": "git status --short && ls docs"}})
    return json.dumps({"tool_name": "Edit", "cwd": ws, "tool_input": {"file_path": ws + "/projects/proj-a/notes.md",
                       "old_string": "Second line.", "new_string": "A new line."}})
control = "no organization, one more resolver call"
cases = {}   # what is timed: the calls, one after the other, and their environment
for what, world, needles in installs:
    ws = f"{box}/{world}"
    env = {"PATH": "/usr/bin:/bin", "HOME": ws + "/home", "CLAUDE_WORKSPACE_ROOT": ws,
           "PMO_SCOPE_GUARD_ROOT": ws, "PMO_LOCALIZED_NEEDLES": needles}
    resolver = ([sys.executable, os.path.join(hooks, "lib", "resolve-path-organization.py"),
                 "--root", ws + "/projects", "--workspace-root", ws, ws + "/projects/proj-a/notes.md"], "")
    for kind in ("file write", "shell command"):
        cases[f"guard, one {kind}, {what}"] = ([(["/bin/bash", os.path.join(hooks, name)], payload(ws, kind))], env)
    cases[f"resolver alone, {what}"] = ([resolver], env)
    if what == "no organization":
        cases[f"guard, one file write, {control}"] = ([resolver] + cases[f"guard, one file write, {what}"][0], env)
for kind in ("file write", "shell command"):
    for other in ("block-destructive.sh", "block-autonomy-ceiling.sh"):
        path = os.path.join(shipped, other)
        if os.path.isfile(path):
            cases[f"{other}, one {kind}, for scale"] = ([(["/bin/bash", path], payload(ws, kind))], env)
def cpu():
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    return used.ru_utime + used.ru_stime
def load(): return " ".join(f"{n:.1f}" for n in os.getloadavg())
print(f"MEASURED: on {platform.system()} {platform.release()} {platform.machine()}, {os.cpu_count()} cores; load before: {load()}")
clock, spent, ends, order = {c: [] for c in cases}, {c: [] for c in cases}, {c: set() for c in cases}, list(cases)
for _ in range(ROUNDS):
    random.shuffle(order)
    for case in order:
        calls, env = cases[case]
        used, start = cpu(), time.perf_counter()
        ended = tuple(subprocess.run(argv, input=text, env=env, capture_output=True, text=True).returncode for argv, text in calls)
        clock[case].append((time.perf_counter() - start) * 1000)
        spent[case].append((cpu() - used) * 1000)
        ends[case].add(ended)
print(f"MEASURED: load after: {load()}; median of {ROUNDS} rounds, fastest and slowest beside it")
middle = {case: (statistics.median(clock[case]), statistics.median(spent[case])) for case in cases}
def spread(taken): return f"{statistics.median(taken):.0f} ms ({min(taken):.0f} to {max(taken):.0f})"
for case in cases:
    ended = ", ".join(sorted("+".join(map(str, codes)) for codes in ends[case]))
    print(f"MEASURED: {case}: {spread(clock[case])}, CPU {spread(spent[case])}, exit {ended}")
# A call that failed is quick, so a time counts only when every call ended as it should: the guard
# lets the write through, and the resolver gives one answer (1, 2 and 3 are its errors). A call that
# shows no CPU time was not measured. Neither holds a time against a limit, so both are judged on
# every machine. "Room" is how much slower the write could be and still be within the limit, so a
# smaller slowdown is not seen. Below zero, the write is over by that much.
def verdict(what, against):
    write, alone = f"guard, one file write, {what}", f"resolver alone, {against}"
    (now, cpu_now), (one_call, cpu_call) = middle[write], middle[alone]
    if min(spent[write] + spent[alone]) <= 0:
        return "broken, a call with no CPU time"
    ratio, cpu_ratio = now / one_call, cpu_now / cpu_call
    sides = ["within" if r <= LIMIT else "over" for r in (ratio, cpu_ratio)]
    if (len(ends[alone]) != 1 or ends[alone] & {(1,), (2,), (3,)} or any(codes[-1] != 0 for codes in ends[write])
            or any(codes[:-1] not in {(), *ends[alone]} for codes in ends[write])):
        sides = ["broken", "broken"]
    return (f"clock {sides[0]} {ratio:.2f}, CPU {sides[1]} {cpu_ratio:.2f} times one resolver call"
            f" ({now:.0f} and {one_call:.0f} ms, CPU {cpu_now:.0f} and {cpu_call:.0f} ms), limit {LIMIT},"
            f" room {LIMIT * one_call - now:.0f} ms, CPU {LIMIT * cpu_call - cpu_now:.0f} ms")
for what, against in [(what, what) for what, _world, _needles in installs] + [(control, "no organization")]:
    print(f"MEASURED: ratio, {what}: {verdict(what, against)}")
# Printed and never graded: a very long write. The cases above set no locale, so the shell reads bytes
# there. This one sets a UTF-8 locale, in which a long text costs the shell most.
with open(box + "/long-write", "rb") as file: text = file.read()
(calls, env), taken, ended = cases["guard, one file write, one organization"], [], set()
for _ in range(5):
    start = time.perf_counter()
    ended.add(subprocess.run(calls[0][0], input=text, env={**env, "LC_ALL": utf8}, capture_output=True).returncode)
    taken.append((time.perf_counter() - start) * 1000)
print(f"MEASURED: not graded: guard, a file write of {len(text) / 1e6:.1f} MB, one organization, locale"
      f" {utf8 or 'none'}: {spread(taken)}, median of {len(taken)} rounds, exit {'+'.join(map(str, sorted(ended)))}")
PY
cat "${SB}/cost"
# cost_limit NAME INSTALL SIDE — the write there costs at most 1.25 resolver calls (SIDE within), or
# the control costs more (SIDE over). The guard runs on a person's machine, so that is where the
# limit is graded, by the clock. A shared CI runner starts programs at a pace of its own: there both
# ratios are printed, and only a measurement that broke fails. Each line of a figure starts with
# MEASURED:, the one prefix the runner shows from a run that passed.
cost_limit() {
  local got; got="$(sed -n "s/^MEASURED: ratio, ${2}: //p" "${SB}/cost")"
  case "${GITHUB_ACTIONS:-}/${got}" in
    */|*/*broken*) bad "${1} ${2}" "${got:-no figure}" ;;
    true/*) echo "MEASURED: not graded on a shared runner: ${1} ${2}: ${got}" ;;
    */"clock ${3} "*) ok "${1} ${2}: ${got}" ;;
    *) bad "${1} ${2}" "${got}" ;;
  esac
}
cost_limit "[cost-limit:none]" "no organization" within
cost_limit "[cost-limit:none]" "no organization, a roster" within
cost_limit "[cost-limit:one]" "one organization" within
cost_limit "[cost-limit:control]" "no organization, one more resolver call" over

echo "===== The programs one call starts ====="
# A start costs more on a busy machine, so what a write starts below two organizations is held as a
# list, which no load changes. The copy of the hook folder looks for every program in a folder of its
# own, the bare names included: each name there writes itself down and then runs the real program. It
# also writes down each question to the scope library, which starts subshells and no program. Not
# seen: any other subshell, and a program named by a path outside /usr/bin and /bin. The lists also
# depend on files that the Cost section creates in w0, w1 and w4, so a change there can change them.
noting() {   # FOLDER [LINE] — make the hook folder FOLDER such a copy, with LINE first in survey()
  mk_hooks "$1"; printf warn > "${SB}/$1/.claude/hooks/.org-write-guard-mode"
  "$PY" - "${SB}/$1" "$JQ" "${2:-}" <<'PY'
import pathlib, re, sys
base, jq, line = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
programs, hooks = base / "bin", base / ".claude/hooks"
programs.mkdir()
note = programs / ".note"
note.write_text(f'''#!/bin/bash
name="${{0##*/}}"
printf '%s\\n' "$name" >> "{base}/starts"
case "$name" in
  stat) echo 0; exit 0 ;;                 # the owner of a jq is root, so the first one found is taken
  jq) exec "{jq}" "$@" ;;
  bash) exec -a "$0" /bin/bash "$@" ;;    # by this name, so that $BASH leads here too
esac
for real in "/usr/bin/$name" "/bin/$name"; do if [ -x "$real" ]; then exec "$real" "$@"; fi; done
''', encoding="utf-8")
note.chmod(0o755)
for name in {"jq"} | {p.name for folder in ("/usr/bin", "/bin") for p in pathlib.Path(folder).iterdir()}:
    (programs / name).symlink_to(note.name)
for path in [*hooks.glob("*.sh"), *hooks.glob("lib/*.sh")]:
    text = re.sub(r'(?<![\w.}/])(?:/usr)?/bin(?=[/:"])', str(programs), path.read_text(encoding="utf-8"))
    text = text.replace("\nscope_guard_in_scope() {\n", f"\nscope_guard_in_scope() {{\n  echo scope-question >> '{base}/starts'\n")
    path.write_text(text.replace("\nsurvey() {\n", f"\nsurvey() {{\n  {line}\n") if line else text, encoding="utf-8")
PY
}
starts() {   # NAME FOLDER WORLD LIST WANT — an ordinary write there is let through and starts WANT
  local rc=0 got; : > "${SB}/$2/starts"
  ordinary "$3" | "$JQ" -c --arg d "${SB}/$3" '. + {cwd:$d}' | env -u CLAUDE_HOOK_BYPASS -u PMO_PLATFORM_CONFIG_ROOT HOME="${SB}/$3/home" \
    CLAUDE_WORKSPACE_ROOT="${SB}/$3" PMO_SCOPE_GUARD_ROOT="${SB}/$3" PMO_LOCALIZED_NEEDLES="$4" \
    "${SB}/$2/bin/bash" "${SB}/$2/.claude/hooks/${HOOK_FILE}" > "${SB}/out" 2>&1 || rc=$?
  cat "${SB}/out" >> "$ALL_OUTPUT"
  got="exit ${rc}:$(LC_ALL=C sort "${SB}/$2/starts" | uniq -c | awk '{ printf " %s %s", $2, $1 }')"
  if [ "$got" = "exit 0: $5" ]; then ok "$1"; else bad "$1" "want [exit 0: $5] got [${got}]. Find the new start in the guard, or, if the guard did not change, correct this list on purpose."; fi
}
noting starts; noting starts-more ': "$(tr -d x < /dev/null 2> /dev/null)"'
starts "[starts:none] no organization" starts w0 "${SB}/no-such-list.txt" "awk 3 bash 4 cat 1 jq 1 stat 1"
starts "[starts:none] no organization, a roster" starts w0 "${SB}/roster.txt" "awk 3 bash 4 cat 1 jq 1 stat 1"
starts "[starts:one] one organization" starts w1 "$ONE_LIST" "awk 3 bash 4 cat 1 grep 1 jq 1 scope-question 1 stat 1"
starts "[starts:control] one more program, in a subshell, its errors hidden" starts-more w1 "$ONE_LIST" "awk 3 bash 4 cat 1 grep 1 jq 1 scope-question 1 stat 1 tr 1"
starts "[starts:control] four organizations, where the scan core is asked" starts w4 "$LIST" "awk 3 bash 4 cat 2 jq 1 python3 1 scope-question 1 stat 1 tr 1"

echo "===== The locale after the one read ====="
# The guard looks for a call's line breaks in the C locale, and all it does afterwards is done in the
# locale of the call. This copy writes down, right after the read of a long write: that the one read
# was enough, the LC_ALL a program started there gets, and how many characters the shell counts in
# one letter of two bytes.
noting locale 'x="$(printf "\303\251")"; printf "%s|%s|%s" "$AT_ONCE" "$(/usr/bin/printenv LC_ALL || echo unset)" "${#x}" > "${HOOK_DIR}/locale-said"'
in_locale() {   # NAME WANT ENV… — with ENV set and no other locale, a program gets WANT as its LC_ALL
  local name="[one-read:locale] $1" want="0 yes|$2|1" h="${SB}/locale/.claude/hooks" rc=0 got; shift 2
  : > "${h}/locale-said"
  env -u CLAUDE_HOOK_BYPASS -u PMO_PLATFORM_CONFIG_ROOT -u LC_ALL -u LC_CTYPE -u LANG HOME="${SB}/w1/home" \
    CLAUDE_WORKSPACE_ROOT="${SB}/w1" PMO_SCOPE_GUARD_ROOT="${SB}/w1" PMO_LOCALIZED_NEEDLES="$ONE_LIST" "$@" \
    "${SB}/locale/bin/bash" "${h}/${HOOK_FILE}" < "${SB}/long-write" > "${SB}/out" 2>&1 || rc=$?
  cat "${SB}/out" >> "$ALL_OUTPUT"
  got="${rc} $(cat "${h}/locale-said")"
  if [ "$got" = "$want" ]; then ok "$name"; else bad "$name" "want [${want}] got [${got}]"; fi
}
in_locale "LC_ALL is set" "$UTF8" LC_ALL="$UTF8"
in_locale "LC_ALL is empty, and LANG says which" "" LC_ALL= LANG="$UTF8"
in_locale "LC_ALL is unset, and LANG says which" unset LANG="$UTF8"
in_locale "LC_ALL and LANG are unset, and LC_CTYPE says which" unset LC_CTYPE="$UTF8"

echo "===== Where a path lies ====="
# A folder test asks the disk first and the scope library second, and either yes is a yes. At four
# organizations a write taken as inside the workspace starts the scan core once. One taken as outside
# starts nothing, because its text holds no entry.
lies() { counted "[folders:$1] $2" "$3" w4 "$4" "$(p_write "$5" "A new line.")"; }   # NAME WHAT WANT CWD PATH
lies link "through a linked folder that leads in" 1 "$OUT" "${SB}/link-ws/projects/proj-a/notes.md"
lies link "the same, to a folder that is not there yet" 1 "$OUT" "${SB}/link-ws/projects/new/deep/page.md"
ln -s "$OUT" "${OPS4}/link-out"
lies link "a link in the projects folder that leads out" 1 "$OUT" "${OPS4}/link-out/page.md"
lies new "a folder that is not there yet" 1 "$OUT" "${OPS4}/new/deep/page.md"
lies dots "a path with .. that leads in" 1 "$OUT" "${OUT}/../w4/projects/new/page.md"
lies dots "a path with .. that leads out" 0 "" "${SB}/w4/../outside/page.md"
lies slash "a path with a slash at its end" 1 "$OUT" "${OPS4}/new/"
CASE_ENV="CLAUDE_WORKSPACE_ROOT=${SB}/w4/ PMO_SCOPE_GUARD_ROOT=${SB}/w4/"
lies slash "a workspace set with a slash at its end" 1 "$OUT" "${OPS4}/proj-a/notes.md"
lies sibling "a folder whose name only begins like the workspace's" 0 "" "${SB}/w4Sandbox/projects/proj-a/page.md"
counted "[folders:sibling] an owner key, in a folder whose name only begins like the projects folder's" 0 w1 "" "$(p_write "${SB}/w1/projects-more/page.md" "$(person_text new org-a)")"
counted "[folders:sibling] the word, in a folder whose name only begins like _config" 0 w1 "" "$(p_write "${SB}/w1/projects/_config-more/page.md" "An Organization.")"
counted "[folders:sibling] control: the word, in _config" 1 w1 "" "$(p_write "${SB}/w1/projects/_config/page.md" "An Organization.")"
CASE_ENV="PMO_PLATFORM_CONFIG_ROOT=${SB}/new-config/"
arm "[folders:slash] a config folder that is not there yet, set with a slash at its end" warn "$(CLASS config-apply)" "$(p_bash "$MC ${SB}/new-config --apply")"
# The disk cannot answer for a folder that is not there, so here only the library says yes.
mk_world wfirst ""; ln -s "${SB}/wfirst/projects" "${SB}/wfirst/linked"
counted "[folders:library] the first record, through a link, before _config is there" 1 wfirst "" "$(p_write "${SB}/wfirst/linked/_config/org-a.md" "$(org_text org-a active)")"

echo "===== A workspace setting that names a folder that was not found ====="
# setting ENV [HOOKS] — one file write, sent twice at enforce with ENV set. The error log already holds
# an older line of this guard and today's line of another hook, and neither may stand in for today's
# own. Leaves both exit codes in CODES, what was printed in ${SB}/err, and in TOLD the lines added to
# the log, the most on one day, or "other" when a line that is not this one was added.
setting() {
  local h="${SB}/${2:-full}/.claude/hooks" rc i
  local said="WORKSPACE-MISSING: a workspace setting, CLAUDE_WORKSPACE_ROOT or PMO_SCOPE_GUARD_ROOT, names a folder that was not found; the checks may not have run"
  CODES=""; : > "${SB}/err"; : > "${h}/org-write-guard-warn-log.jsonl"; : > "${h}/block-log.jsonl"
  [ -d "${h}/hook-errors.log" ] || printf '2001-01-01T00:00:00Z [block-org-write-guard] %s\n%s [another-hook] %s\n' \
    "$said" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$said" > "${h}/hook-errors.log"
  printf enforce > "${h}/.org-write-guard-mode"
  for i in 1 2; do
    rc=0
    # shellcheck disable=SC2086
    printf '%s' "$SETTING_CALL" | env -u CLAUDE_HOOK_BYPASS -u PMO_PLATFORM_CONFIG_ROOT HOME="${SB}/home" \
      PMO_LOCALIZED_NEEDLES="$LIST" $1 /bin/bash "${h}/${HOOK_FILE}" >> "${SB}/err" 2>&1 || rc=$?
    CODES="${CODES}${rc} "
  done
  TOLD="$(sed 1,2d "${h}/hook-errors.log" 2>/dev/null | awk -v said=" [block-org-write-guard] ${said}" '
    substr($0, 21) != said { other = 1 }   # the time stamp is 20 characters
    { day = substr($0, 1, 10); if (++n[day] > most) most = n[day] }
    END { print (other ? "other" : most + 0) }')"
  ROWS="$(cat "${h}/org-write-guard-warn-log.jsonl" "${h}/block-log.jsonl" | wc -l | tr -d ' ')"
  cat "${SB}/err" "${h}/hook-errors.log" >> "$ALL_OUTPUT" 2>/dev/null
}
SETTING_CALL="$(p_edit "${OUT}/file.md" "First line." "A new line." | "$JQ" -c --arg d "$OUT" '. + {cwd:$d}')"
MISSING_ENV="PMO_SCOPE_GUARD_ROOT= CLAUDE_WORKSPACE_ROOT=${SB}/not-there"
CORRECT_ENV="PMO_SCOPE_GUARD_ROOT= CLAUDE_WORKSPACE_ROOT=${SB}/w4"
setting "$MISSING_ENV"
if [ "${CODES}${TOLD} ${ROWS}" = "0 0 1 0" ] && grep -qF ":WORKSPACE-MISSING] WARN" "${SB}/err"; then ok "[missing-setting:one-row] two writes, one new line, nothing refused"
else bad "[missing-setting:one-row] two writes, one new line, nothing refused" "exits ${CODES}lines ${TOLD} rows ${ROWS}"; fi
says "[missing-setting:named] the notice names the two settings, as the line does" "Correct the setting: CLAUDE_WORKSPACE_ROOT or PMO_SCOPE_GUARD_ROOT."
setting "$CORRECT_ENV"
if [ "${CODES}${TOLD} ${ROWS}" = "0 0 0 0" ] && [ ! -s "${SB}/err" ]; then ok "[correct-setting:no-row] two writes, no line, nothing printed"
else bad "[correct-setting:no-row] two writes, no line, nothing printed" "exits ${CODES}lines ${TOLD} rows ${ROWS}"; fi
# A day is a UTC day, whatever the machine's time zone. One of these two zones is 14 hours ahead of
# UTC and the other 12 hours behind, so at any hour one of them has another date than UTC.
GOT=""
for zone in UTC-14 UTC+12; do setting "${MISSING_ENV} TZ=${zone}"; GOT="${GOT}${CODES}${TOLD} ${ROWS} "; done
if [ "$GOT" = "0 0 1 0 0 0 1 0 " ]; then ok "[missing-setting:utc-day] two writes, one new line, in a time zone with another date"
else bad "[missing-setting:utc-day] two writes, one new line, in a time zone with another date" "exits, lines and rows in each zone: ${GOT}"; fi
# A setting that names a file names no folder.
setting "PMO_SCOPE_GUARD_ROOT= CLAUDE_WORKSPACE_ROOT=${LIST}"
if [ "${CODES}${TOLD} ${ROWS}" = "0 0 1 0" ] && grep -qF ":WORKSPACE-MISSING] WARN" "${SB}/err"; then ok "[missing-setting:file] a setting that names a file: one new line"
else bad "[missing-setting:file] a setting that names a file: one new line" "exits ${CODES}lines ${TOLD} rows ${ROWS}"; fi
# A log that cannot be opened: the notice comes each time, and nothing else is printed.
mk_hooks no-error-log; mkdir "${SB}/no-error-log/.claude/hooks/hook-errors.log"
setting "$MISSING_ENV" no-error-log
SAID="$(wc -l < "${SB}/err" | tr -d ' ') $(grep -cF ":WORKSPACE-MISSING] WARN" "${SB}/err")"
if [ "${CODES}${ROWS} ${SAID}" = "0 0 0 2 2" ]; then ok "[missing-setting:no-log] a log that cannot be opened: two notices and nothing else"
else bad "[missing-setting:no-log] a log that cannot be opened: two notices and nothing else" "exits ${CODES}rows ${ROWS}, lines and notices ${SAID}"; fi
# One organization, a session inside the workspace, and the setting for the governed folder wrong.
SETTING_CALL="$(ordinary w1 | "$JQ" -c --arg d "${SB}/w1" '. + {cwd:$d}')"
setting "PMO_SCOPE_GUARD_ROOT=${SB}/not-there CLAUDE_WORKSPACE_ROOT=${SB}/w1 PMO_LOCALIZED_NEEDLES=${ONE_LIST}"
if [ "${CODES}${TOLD} ${ROWS}" = "0 0 1 0" ] && grep -qF ":WORKSPACE-MISSING] WARN" "${SB}/err"; then ok "[missing-setting:inside] one organization, a session inside the workspace: one new line"
else bad "[missing-setting:inside] one organization, a session inside the workspace: one new line" "exits ${CODES}lines ${TOLD} rows ${ROWS}"; fi

echo "===== What the hook says ====="
LEAKS=""
for secret in org-a org-b org-c org-d "OrgA Only" "OrgB Only" "OrgB Second" "OrgC Only" "Neutral Only" nickname "Held By Both" \
              "OrgA  Only" "OrgB  Only" OrgB- OrgB_ OrgB. orgb- OrgA- OrgBOnly Held- Neutral- $'Caf\xc3' $'Cafe\xcc' "Cafe Only" $'CAFE\xcc' "Common-Tool" "Common Tool" "common tool" example.org Example.Org example.net "Entry and more" "Entry Holdings" $'nic\xe2\x84\xaaname' $'\xce\x9f\xce\x94\xce\x9f\xce\xa3' $'\xce\xbf\xce\xb4\xce\xbf\xcf\x82' \
              port-a port-b proj- "$SB" "--set-key org" "--plan" notes-store "~/" "--config-root /" "--memory-root /"; do
  if grep -qF -e "$secret" "$ALL_OUTPUT"; then LEAKS="${LEAKS} [${secret}]"; fi
done
if [ -s "$ALL_OUTPUT" ] && [ -z "$LEAKS" ]; then ok "[int1-silent] no message or row names an organization, an entry, a path or a command"
else bad "[int1-silent] no message or row names an organization, an entry, a path or a command" "found:${LEAKS}"; fi

if "$PY" - "$NAMED" "$ALL_OUTPUT" "$SB" "$NAMES_FROM" "$NAMES_TO" <<'PY'
import hashlib, re, sys
paths = [p for p in open(sys.argv[1], encoding="utf-8").read().split("\n") if p]
raw = open(sys.argv[2], "rb").read()
said = raw.decode("utf-8", "replace")
# A digest is looked for in the names section's own rows: elsewhere the text of a line can be
# just what a file here is called, and a text's digest is as it should be.
rows = raw[int(sys.argv[4]):int(sys.argv[5])].decode("utf-8", "replace")
spelled = set()
for path in paths:
    names = path[len(sys.argv[3]) + 1:].split("/")
    for part in {path, *names, *("/".join(names[i:]) for i in range(len(names)))}:
        spelled |= {part, part.rsplit(".", 1)[0], re.sub(r"[-_.\s]+", " ", part).strip()}
digests = {hashlib.sha256(t.encode()).hexdigest()[:16] for t in spelled}
# "Entry" alone is a word every message has; an entry's name here has two words or more.
held = [t for t in spelled if re.search("entry|nickname|held", t, re.I) and re.search(r"\w[-_.\s]+\w", t)
        and t.lower() in said.lower()]
sys.exit(len(paths) < 30 or bool(held) or "evidence_digest" not in rows
         or any(d in rows for d in digests))
PY
then ok "[n-silent] no message or row holds a name an entry is in, or a digest of its path"; else bad "[n-silent] no message or row holds a name an entry is in, or a digest of its path" "one does"; fi

echo ""
echo "Total: $((PASS+FAIL))  PASS: ${PASS}  FAIL: ${FAIL}"
[ "$FAIL" = 0 ]
