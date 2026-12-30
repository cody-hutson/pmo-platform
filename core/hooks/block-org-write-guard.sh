#!/usr/bin/env bash
# block-org-write-guard.sh — PreToolUse hook: keep one organization's private content out of
# another organization's records, and keep the fields that say who owns a record out of an
# agent's hands.
# hook-owner: core/rules/bypass-mode-readiness/block-org-write-guard.md
#
# TWO SUBJECTS:
#   1. A Write, Edit, MultiEdit or NotebookEdit. The text the file will hold is scanned against
#      the protection list, and an entry counts when at least one line it sits on is new. The
#      fields that place a record are compared before and after.
#   2. A command (Bash, or the Terminal panel's run_in_terminal). An act only the operator runs
#      is refused by its spelling. The operator's own run is typed in their terminal and never
#      reaches a PreToolUse hook, so no marker is needed to tell the two apart, and none is read.
#
# RULES. The first that fires decides. "always" refuses at warn as at enforce; "dial" follows
# .org-write-guard-mode. The last column is the smallest organization count the rule fires at.
#   -001 always  the write adds, changes or clears a record's owner_org_id              1
#   -002 always  the destination belongs to a closed or an archived organization        2
#   -003 always  a high-confidence entry of another organization, at a placed record    2
#   -004 dial    a fuzzy entry of another organization, at a placed record              2
#   -005 dial    any organization's entry, at a destination no organization owns        2
#   -006 dial    no entry; an existing record, or a new one in a project, has no owner  2
#   -007 dial    no entry, but the record's owner cannot be read, the number of         2
#                organizations is in doubt, the protection list cannot be used, or the
#                scan could not run (1 when the scan core is missing)
#   -008 always  a new shared record or shared page with no owner                       2
#   -009 always  the frontmatter of an Organization record changes, or one is created   0
#   -010 always  a project's portfolio_id changes so that its organization changes      2
#   -011 always  a command applies the migration harness or the add-organization tool   0
#                to the live projects folder, or the harness to the live operator config
#                folder or the live memory store; or it applies a rollback, on any folder
#   -012 always  a command shows or accepts a finding of the at-rest sweep, or lists,   0
#                exports, disposes of or puts back an organization's files
# Order for a file write: -001, -009, -010, -002, -008, -003, -004, -005, -006, -007.
#
# WHAT MATCHES AN ENTRY. Its words in order, in any case, with only whitespace between them: any
# run of spaces, tabs or no-break spaces, with at most one line break. Quote markers after the
# break do not separate the words. A blank line, a new list item or a new heading does. The first
# and last words may be part of a longer word. A name split by markup, a hyphen or an
# abbreviation is another spelling, and needs its own entry. An accented letter is one letter,
# however the text or the list stores it.
#
# NAMES COUNT TOO. The name of a file the write creates, and of each folder that does not exist
# yet, is read by the same rule, and there a hyphen, an underscore or a dot is a space as well. An
# entry with a dot between two letters or digits, such as a domain, is looked for with its dots. A
# name that exists already is not this write's, so an entry in it stops nothing below it.
#
# HOW MANY ORGANIZATIONS. Two numbers are read before any Python starts: the files that are an
# Organization record or a damaged one, by the test the platform's record readers use; and the
# organizations shown, which are the distinct ids in the protection list's headers and in the
# organization_id and owner_org_id of every page in a record's place. Two or more by either and
# the write is evaluated. The scan core then compares the ids with the records themselves, by
# chain head, so a list that names one organization and a record of another are two. When they
# and the resolver disagree the number is in doubt, which is -007, never "one". An id shown is a
# doubt and nothing more: it makes no page a record.
#
# SCOPE. A file write is evaluated when the session's working directory OR the destination is
# inside the governed workspace, so a session rooted elsewhere cannot write into a record
# unseen. A command is evaluated wherever the session is rooted; -011's own test of the
# folders the command names (--root, and the harness's --config-root and --memory-root) is its
# scope, and -012 has none.
#
# COST. The shell half runs on every matched call, whatever the number of organizations. Below two
# organizations an ordinary write starts no Python, and with none it leaves before its destination
# is worked out. Every evaluated write starts exactly one process of the scan core. A write
# outside the workspace starts one only when a text match says an entry may be there, or when the
# list the match needs cannot be used. Below two organizations the limit for a file write is 1.25
# resolver calls; the suite's Cost section measures it, grades it on a person's machine and prints
# it on CI. The suite also holds the programs such a write starts as a list, so one more program
# from the system's folders is seen on every machine.
#
# FAILURE. A scan core that is missing, fails or answers badly is -007, on the dial: a row at
# warn, a refusal at enforce, never a silent allow. A row that cannot be written is said in the
# message, which is printed either way. -011 and -012 need no part of the scan core. When a
# workspace setting, CLAUDE_WORKSPACE_ROOT or PMO_SCOPE_GUARD_ROOT, names a folder that was not
# found, the guard may not have run its checks. The sign is a notice and a WORKSPACE-MISSING line in
# hook-errors.log, one a day, or more when calls come at the same moment.
#
# NOTHING THIS HOOK WRITES names an organization, an entry's value, a path or a command. A row
# carries the rule, a reason and a cause from a fixed vocabulary, and a digest. The digest is `-`
# for a hit in a name, and wherever the path it would be taken from holds an entry.
#
# RESIDUALS. What this guard does not see, and what shows it happening:
#   1  Shell writes. Monitor: the at-rest sweep reads every file under the projects root and each
#      organization's owned paths, whatever its placement (an active or a closed organization,
#      neutral, or unplaceable); a sweep finding of any kind with no guard row for that file is a
#      shell-write signal. A shell write the sweep does not read has no at-rest monitor: outside
#      those roots, a symlink's target, a git-ignored file in an organization's own repository, or
#      the inside of a not-text file, whose name the sweep does read. A write the sweep reads but does not report is counted, not reported: a
#      fuzzy-only entry, or one organization's entries in a file nothing places. Commits to the
#      platform repository are the commit-time PII hook's. A sweep finding in an operations record
#      with no guard row also signals an out-of-scope session.
#   2  Document writes through an MCP server, trackers aside (the filing guard reads those).
#      Monitor: the connected system's own history, read at each review.
#   3  The hook-bypass variable. Monitor: bypass-log.jsonl rows naming this hook, each review.
#   4  The agent memory store, outside the workspace root. Monitor: the count of rows reading
#      unplaceable / outside-root.
#   5  A subagent whose tool calls run no PreToolUse hook. Monitor: the platform's subagent
#      hook-inheritance work item, which owns the gap and its probe.
#   6  Names of people the protection list holds in its neutral block, which no scan uses.
#      Monitor: deploy check 84's roster-unassigned count.
#   7  Operator configuration outside the workspace root. Monitor: the count of rows reading
#      unplaceable / outside-root; closes when configuration is held per organization.
#   8  The program-wide corrections file, which no organization owns. Monitor: the count of rows
#      reading neutral / program-corrections, and the sweep's neutral partition count.
#   9  An agent's apply or applied rollback whose option or tool the text does not show (a
#      variable, a glob, a brace, printf or xargs; a copied, renamed or linked tool; an import
#      of the module in a script file), or a renamed terminal-panel tool. Monitor: harness
#      journal intent rows with agent_session true that carry an applied act, and any restored,
#      set-aside or rolled-back row the operator does not recognize, since those do not say who
#      ran it.
#      The flag can be removed with env -u, so its absence proves nothing.
#   10 A session that loads no hooks, on an install without the re-homed wiring. Monitor: the
#      INSTALL-HOOK-WIRING-REHOME verdict at each review, and a sweep finding with no guard row.
#   11 Placement moves the field compare does not see: a Portfolio state change that re-homes the
#      projects carrying no portfolio_id, or a new PROJECT.md that claims a folder of files.
#      Monitor: the sweep's cross-organization findings.
#   12 An agent that takes an act of -012 (the sweep's, the export tool's or the disposal tool's)
#      through a spelling -012 cannot read (a script file, an alias, a copied or renamed tool, an
#      import of the module) and removes the agent-session marker the tool itself refuses on.
#      Monitor: the process names on each line of the sweep's access journal, and the ACCESS row
#      of its report; and the disposal lines of the harness's journal.
#   13 An organization whose record is gone or cannot be recognized as one, and that nothing else
#      names any more: no header of the protection list, and no key of a page in a record's place.
#      Or the whole _config folder is gone, and the list names one organization or none. Monitor:
#      the number of organizations, lower than at the last warn-log review: organizations= on the
#      SCOPE row of the at-rest sweep's report, and head(s) on the OK line of deploy check 84,
#      which says there are no Organization records when the folder is gone.
#   14 A workspace setting, CLAUDE_WORKSPACE_ROOT or PMO_SCOPE_GUARD_ROOT, that names a folder that
#      was not found: the guard may not have run its checks. Monitor: this hook's WORKSPACE-MISSING
#      lines in hook-errors.log, one a day, or more when calls come at the same moment, at each
#      review. A missing line is no proof that the setting is right.
#
# Matcher scope: Write, Edit, MultiEdit, NotebookEdit, Bash, mcp__terminal__run_in_terminal.
#   Registered after the hooks already on the shared matchers.
# Rule IDs: BLOCK-ORG-WRITE-001..099
# Mode gating: own .org-write-guard-mode (warn / enforce / off). Initial = warn. off is the
#   operator's full stop and disables the always rules too.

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
readonly READLINK="/usr/bin/readlink"
# jq is resolved below via lib/dep-resolve.sh, from a fixed absolute-path allowlist and never
# from $PATH, so the pin above still holds (GHSA-9cjm-v22x-4x33).

# --- METADATA ---
readonly HOOK_NAME="block-org-write-guard"
case "$0" in */*) HOOK_DIR_RAW="${0%/*}/" ;; *) HOOK_DIR_RAW=. ;; esac
HOOK_DIR_RAW="$(cd "$HOOK_DIR_RAW" && pwd -P)"
readonly HOOK_DIR="$HOOK_DIR_RAW"
readonly ERROR_LOG="${HOOK_DIR}/hook-errors.log"
readonly BLOCK_LOG="${HOOK_DIR}/block-log.jsonl"
readonly BYPASS_LOG="${HOOK_DIR}/bypass-log.jsonl"
readonly WARN_LOG="${HOOK_DIR}/org-write-guard-warn-log.jsonl"
readonly MODE_FILE="${HOOK_DIR}/.org-write-guard-mode"
# The filing guard's list, so one verified false positive is exempted once for both.
readonly ALLOWLIST="${HOOK_DIR}/../scope-segregation-allowlist.txt"

# --- MODE DETECTION (own .org-write-guard-mode; default warn) — defined before the dependency
# gate, whose severity is mode-coupled. ---
get_mode() {
  local mode="warn"
  if [ -f "$MODE_FILE" ]; then
    { mode="$(< "$MODE_FILE")"; } 2>/dev/null || mode=warn
    mode="${mode//[[:space:]]/}"
  fi
  case "$mode" in
    warn|enforce|off) printf '%s' "$mode" ;;
    *) printf 'warn' ;;
  esac
}

# --- LIB-GUARD MODE SNAPSHOT — resolved before the dependency guard sources anything and frozen
# readonly, so the file under judgement cannot choose its own verdict. ---
LIB_GUARD_MODE="$(get_mode)"; readonly LIB_GUARD_MODE

# --- SHARED DEPENDENCY RESOLVER (mode-coupled: fail closed at enforce, degrade at warn and
# off). Readability is tested before sourcing: bash 3.2 exits 1 on a failed `.` of a missing
# file, and exit 1 does not block in the PreToolUse contract. ---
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

# The instance-path library: the projects folder's name and the protection list's path.
# Co-located first (the deployed layout), then the source layout.
INSTANCE_LIB="${HOOK_DIR}/lib-instance-path.sh"
[ -f "$INSTANCE_LIB" ] || INSTANCE_LIB="${HOOK_DIR}/../deploy/lib-instance-path.sh"
readonly INSTANCE_LIB

# The organization-scan core, sourced only for a write that needs it. It needs two more files
# beside it, named here in the deployed form because the install's library-closure check reads
# what a hook needs from such references:
#   ${HOOK_DIR}/lib/org-scan.py
#   ${HOOK_DIR}/lib/resolve-path-organization.py
readonly ORG_SCAN_LIB="${HOOK_DIR}/lib/org-scan.sh"

# --- ERROR HANDLERS ---
log_error() {
  local ts; ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
  "$PRINTF" '%s [%s] %s\n' "$ts" "$HOOK_NAME" "$1" 2>/dev/null >> "$ERROR_LOG" || true
}

# workspace_missing — a workspace setting names a folder that was not found, so the checks may not
# have run. One line a UTC day: the log is the memory, and today's line is looked for first. Calls
# at the same moment can each leave one. It never refuses, and both texts name the two settings and
# carry nothing of their values or of the call.
workspace_missing() {
  local day; day="$("$DATE" -u +%Y-%m-%d 2>/dev/null || echo unknown)"
  if "$GREP" -q "^${day}[^ ]* \[${HOOK_NAME}\] WORKSPACE-MISSING" "$ERROR_LOG" 2>/dev/null; then return 0; fi
  log_error "WORKSPACE-MISSING: a workspace setting, CLAUDE_WORKSPACE_ROOT or PMO_SCOPE_GUARD_ROOT, names a folder that was not found; the checks may not have run"
  "$PRINTF" '[CLAUDE-HOOK:%s:WORKSPACE-MISSING] WARN (degraded, %s=%s): a workspace setting names a folder that was not found, so this guard may not have run its checks. Correct the setting: CLAUDE_WORKSPACE_ROOT or PMO_SCOPE_GUARD_ROOT.\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$LIB_GUARD_MODE" >&2
}

# A control that errors must not fail open: exit 2 blocks.
# shellcheck disable=SC2154
trap 'rc=$?; log_error "RULE-EVAL-ERROR at line $LINENO (exit $rc)"; "$PRINTF" "[CLAUDE-HOOK:%s:HOOK-ERROR] BLOCKED: rule-eval error at line %s (exit %s). See %s.\n" "$HOOK_NAME" "$LINENO" "$rc" "$ERROR_LOG" >&2; exit 2' ERR
# The ERR trap is not inherited by functions and does not see an unset variable. Whatever ended
# the hook, a status other than 0 or 2 is turned into the one that blocks.
trap 'case $? in 0|2) ;; *) log_error "ABNORMAL-EXIT"; "$PRINTF" "[CLAUDE-HOOK:%s:HOOK-ERROR] BLOCKED: the hook ended abnormally. See %s.\n" "$HOOK_NAME" "$ERROR_LOG" >&2; exit 2 ;; esac' EXIT

# --- READ INPUT (jq-free; stdin is consumed exactly once) ---
INPUT="$("$CAT")"

# input_field FILTER — jq over the payload. The shell's own printf feeds it: the external one
# takes the text as an argument, which a large file's content does not fit in.
input_field() { printf '%s' "$INPUT" | "$JQ" -r "$1"; }

# --- CLAUDE_HOOK_BYPASS escape hatch — before the jq gate, so it works when jq does not. ---
if [ "${CLAUDE_HOOK_BYPASS:-}" = "1" ]; then
  ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
  if [ -n "$JQ" ]; then
    btool="$(input_field '.tool_name // empty' 2>/dev/null || echo unknown)"
    # shellcheck disable=SC2016
    "$JQ" -c -n --arg ts "$ts" --arg hook "$HOOK_NAME" --arg tool "$btool" \
      '{ts:$ts, hook:$hook, tool:$tool, action:"bypass"}' >> "$BYPASS_LOG" 2>/dev/null || true
  else
    "$PRINTF" '{"ts":"%s","hook":"%s","action":"bypass","note":"jq-unresolved"}\n' "$ts" "$HOOK_NAME" >> "$BYPASS_LOG" 2>/dev/null || true
  fi
  exit 0
fi

# --- Master-activation gate — after the bypass, before the mode read. CLASS=security: master
# off never makes this hook inert; only the operator's explicit, logged
# security_class_master_optout does. A missing lib does not gate. ---
readonly MASTER_ENABLE_CLASS="security"
readonly MASTER_LIB="${HOOK_DIR}/lib/master-enable.sh"
# shellcheck source=lib/master-enable.sh disable=SC1090,SC1091
if [ -r "$MASTER_LIB" ]; then . "$MASTER_LIB" 2>/dev/null || true; fi
if command -v master_enable_gate >/dev/null 2>&1; then master_enable_gate "$MASTER_ENABLE_CLASS"; fi

# --- DEPENDENCY GATE (mode-aware fail-closed) ---
if [ -z "$JQ" ]; then
  log_error "DEPENDENCY-MISSING: jq not found on the pinned tool path"
  if [ "$LIB_GUARD_MODE" = "enforce" ]; then
    deny_missing_dep jq "$HOOK_NAME" "$PRINTF"
    exit 2   # the caller owns the fail-closed exit
  fi
  "$PRINTF" '[CLAUDE-HOOK:%s:DEPENDENCY-DEGRADED] WARN (degraded, %s=%s): jq not found; the organization write guard is skipped.\n' "$HOOK_NAME" "${MODE_FILE##*/}" "$LIB_GUARD_MODE" >&2
  exit 0
fi

# --- ONE READ OF THE CALL. One jq prints four values, a line each: the tool, the working
# directory, the path as it was sent, and the call's input as compact text, which never holds a line
# break. So the read counts only with exactly three line breaks: a break inside a value makes more,
# and a value that is not text, an input that is not an object, or a second document makes jq fail.
# Then AT_ONCE stays "no", and each value is read by itself where it is needed. ---
AT_ONCE=no; TOOL_NAME=""; CWD=""; SENT_PATH=""; TOOL_INPUT=""
FIELDS="$(printf '%s' "$INPUT" | "$JQ" -rcs '
  def text: if type == "string" then . else error("not text") end;
  if length == 1 then .[0] else error("not one call") end |
  (.tool_name | text), (.cwd // "" | text),
  (.tool_input | if type == "object" then . else error("not an object") end |
    (.file_path // .notebook_path // "" | text), .)' 2>/dev/null)" || FIELDS=""
# The two patterns read the whole text, which is slow on a very long one when the shell compares
# characters. So they alone run in the C locale, where it compares bytes: jq prints UTF-8, in which a
# line break is one byte that is part of no other character. Then LC_ALL is what it was: set, empty
# or unset. A newer bash warns of a locale it cannot load, once at its start and not again here.
LOCALE_SET="${LC_ALL+yes}"; LOCALE_WAS="${LC_ALL:-}"; LC_ALL=C
case "$FIELDS" in
  *$'\n'*$'\n'*$'\n'*$'\n'*) ;;
  *$'\n'*$'\n'*$'\n'*) AT_ONCE=yes ;;
esac
if [ -n "$LOCALE_SET" ]; then { LC_ALL="$LOCALE_WAS"; } 2>/dev/null; else unset LC_ALL; fi
if [ "$AT_ONCE" = yes ]; then
  TOOL_NAME="${FIELDS%%$'\n'*}"; FIELDS="${FIELDS#*$'\n'}"
  CWD="${FIELDS%%$'\n'*}"; FIELDS="${FIELDS#*$'\n'}"
  SENT_PATH="${FIELDS%%$'\n'*}"; TOOL_INPUT="${FIELDS#*$'\n'}"
fi

# --- VALIDATE INPUT ---
if [ "$AT_ONCE" = no ]; then
  if ! input_field . >/dev/null 2>&1 || [ -z "$INPUT" ]; then
    log_error "INVALID-INPUT: malformed JSON"
    "$PRINTF" '[CLAUDE-HOOK:%s:INPUT-INVALID] BLOCKED: malformed hook input JSON.\n' "$HOOK_NAME" >&2
    exit 2
  fi
  TOOL_NAME="$(input_field '.tool_name // empty')"
fi
case "$TOOL_NAME" in
  Write|Edit|MultiEdit|NotebookEdit|Bash|mcp__terminal__run_in_terminal) ;;
  *) exit 0 ;;
esac
if [ "$LIB_GUARD_MODE" = off ]; then exit 0; fi

# ==========================================================================
# VERDICTS
# ==========================================================================

digest() {
  local d; d="$(printf '%s' "$1" | "$SHASUM" -a 256)"
  "$PRINTF" '%s' "${d:0:16}"
}

# log_row FILE RULE REASON CAUSE DIGEST — append one row. Fails when it could not be written.
log_row() {
  local file="$1" ts; ts="$("$DATE" -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
  # shellcheck disable=SC2016
  "$JQ" -c -n --arg ts "$ts" --arg hook "$HOOK_NAME" --arg rule "$2" --arg tool "$TOOL_NAME" \
    --arg reason "$3" --arg cause "$4" --arg evidence_digest "$5" \
    '{ts:$ts, hook:$hook, rule:$rule, tool:$tool, reason:$reason, cause:$cause, evidence_digest:$evidence_digest}' \
    2>/dev/null >> "$file"
}

# rule_text RULE CAUSE DIGEST — sets WHAT (what was refused) and REMEDY (what to do instead). The
# scan core gives a hit in a file or folder name no digest, and only such a hit.
rule_text() {
  local fp="add a verified false positive to .claude/scope-segregation-allowlist.txt"
  local where="the text this write introduces" out="take that organization's content out"
  local infile="A text that only mentions the command is refused too: put it in a file with the file tool and pass the file (git commit -F, gh --body-file). To search the tool's code, leave the dashes off the option or read the file with the file tool. In another option of the line, write a variable's value out. Another tool's --apply goes in a call of its own"
  if [ "$3" = - ]; then
    where="the name of a file or folder this write creates"; out="choose a name without it"
  fi
  case "$1" in
    001)
      WHAT="this write touches a record's owner_org_id (${2}), the key that says which organization owns the record. Only the migration harness writes it"
      REMEDY="leave the key as it is, or hand the operator the harness step: migration-harness.py --set-key <organization> <record>, or --clear-key <record>, previewed first and then applied from their own terminal (docs/organizations.md § Changing live data safely)" ;;
    002)
      WHAT="the destination belongs to an organization that is ${2}. Its records are read-only"
      REMEDY="write to a record of an active organization. If this organization should take writes again, that is the operator's change to its Organization record" ;;
    003|004)
      WHAT="${where} carries a protected entry of another organization, and this record belongs to a different one"
      REMEDY="${out}, write it to a record that organization owns, or ${fp}" ;;
    005)
      WHAT="${where} carries a protected entry of an organization, and no organization can be shown to own the destination (${2})"
      REMEDY="write it to a record that organization owns, ${out}, or ${fp}" ;;
    006)
      WHAT="this record has no owning organization while two or more organizations exist (${2})"
      REMEDY="hand the operator the keying step for the record or its portfolio (docs/organizations.md § Changing live data safely)" ;;
    007)
      WHAT="the write could not be checked for another organization's content (${2}), so it cannot be ruled out"
      REMEDY="check that every Organization and Portfolio record parses and that the record's keys name one that exists, regenerate the protection list, or re-run docs/scripts/setup-workspace.sh when a part of the scan core is missing"
      case "$2" in
        count-disagreement)
          WHAT="the Organization records show fewer organizations than the protection list or an owner key does (${2}), so another organization's content in this write cannot be ruled out"
          REMEDY="first have the operator restore or repair the record of the organization that is missing, or correct an owner key that names none. Only when that organization is really gone, regenerate the protection list" ;;
        error)
          REMEDY="hand the operator this command, which names a damaged Organization record and what is wrong with it: python3 core/deploy/tools/resolve-run-organization.py --root <projects folder>. The repair is the operator's, by hand" ;;
      esac ;;
    008)
      WHAT="this write creates a shared record or shared page with no owning organization while two or more organizations exist"
      REMEDY="draft the record and hand the operator the create-and-key steps" ;;
    009)
      WHAT="this write changes the frontmatter of an Organization record (${2}). An Organization record is written only by the add-organization tool and the migration harness (ADR-245 item 1)"
      REMEDY="hand the operator the change. Repairing a damaged Organization record is the operator's edit, by hand. The text below the frontmatter is open to edits" ;;
    010)
      WHAT="this write changes which organization the project's own record gives it, through its portfolio_id. A first placement is the operator's, and a move is two acts, never a field edit (ADR-245 item 6)"
      REMEDY="a portfolio change within one organization is allowed; hand the operator the change" ;;
    011)
      local tool="the migration harness" class="projects folder" option="--root"
      case "$2" in
        config-*) class="operator config folder"; option="--config-root" ;;
        memory-*) class="memory store"; option="--memory-root" ;;
        rollback)
          WHAT="--apply of a rollback is an operator act: it restores every folder its run changed, so a copy is no scratch run (docs/organizations.md § Changing live data safely)"
          REMEDY="preview the rollback without --apply, or hand the operator the command to run in their terminal. ${infile}"
          return 0 ;;
        *) tool="the migration harness or the add-organization tool" ;;
      esac
      WHAT="--apply of ${tool} on the live ${class} is an operator act (docs/organizations.md § Changing live data safely)"
      REMEDY="preview without --apply; for a scratch run, pass a literal folder outside the live ${class} as ${option}; otherwise hand the operator the apply command to run in their terminal. ${infile}"
      case "$2" in
        *-live-unknown)
          WHAT="--apply of ${tool} is an operator act on the live ${class}, and the live ${class} cannot be known: the home folder, an environment variable or the user settings file gives no full path for it"
          REMEDY="preview without --apply, or hand the operator the apply command to run in their terminal. ${infile}" ;;
        *-unresolvable)
          WHAT="--apply of ${tool} names a folder that cannot be told from the live ${class}, and an apply there is an operator act (docs/organizations.md § Changing live data safely)" ;;
      esac ;;
    012)
      WHAT="revealing or accepting a sweep finding is the operator's act: it shows text an agent session must not read, or clears it"
      REMEDY="hand the operator the command, to run in their own terminal. ${infile}"
      case "$2" in
        export)
          WHAT="listing or exporting an organization's files is the operator's act: the list and the bundle hold what an agent session must not read (docs/organizations.md § Export an organization)"
          REMEDY="preview without the option, which prints counts and no name, or ${REMEDY}" ;;
        dispose)
          WHAT="listing, disposing of or putting back an organization's files is the operator's act, signed off at their own terminal (docs/organizations.md § Dispose of an organization)"
          REMEDY="preview without the option, which prints counts and no name, or ${REMEDY}" ;;
      esac ;;
  esac
}

readonly UNLOGGED=$'This is the only record of it: the log row could not be written.\n'

# decide TIER RULE REASON CAUSE DIGEST — act on a rule that fired. Never returns. An "always"
# rule refuses at warn as at enforce; a "dial" rule records a row and lets the call through at
# warn. Mode off has already left.
decide() {
  local id="BLOCK-ORG-WRITE-$2" posture="" unlogged=""
  WHAT="this write was refused"; REMEDY="see docs/organizations.md § Protection"
  rule_text "$2" "$4" "$5"
  if [ "$1" = dial ] && [ "$LIB_GUARD_MODE" = warn ]; then
    if ! log_row "$WARN_LOG" "$id" "$3" "$4" "$5"; then unlogged="$UNLOGGED"; fi
    "$PRINTF" '[CLAUDE-HOOK:%s:%s] WARN (would-block, .org-write-guard-mode=warn): %s.\nInstead: %s.\n%s' \
      "$HOOK_NAME" "$id" "$WHAT" "$REMEDY" "$unlogged" >&2
    exit 0
  fi
  if [ "$1" != dial ]; then posture=" (always-enforce)"; fi
  if ! log_row "$BLOCK_LOG" "$id" "$3" "$4" "$5"; then unlogged="$UNLOGGED"; fi
  "$PRINTF" '[CLAUDE-HOOK:%s:%s] BLOCKED%s: %s.\nInstead: %s.\n%s' \
    "$HOOK_NAME" "$id" "$posture" "$WHAT" "$REMEDY" "$unlogged" >&2
  exit 2
}

# ==========================================================================
# PATHS
# ==========================================================================

if [ "$AT_ONCE" = no ]; then CWD="$(input_field '.cwd // empty')"; fi
readonly SCOPE_GUARD_LIB="${HOOK_DIR}/lib/scope-guard.sh"
# shellcheck source=lib/scope-guard.sh disable=SC1090,SC1091
if [ -r "$SCOPE_GUARD_LIB" ]; then . "$SCOPE_GUARD_LIB" 2>/dev/null || true; fi

# The workspace this hook governs: CLAUDE_WORKSPACE_ROOT, else the one it is deployed in, else
# $HOME/Claude. The convention of lib/scope-guard.sh and the filing guard.
WS="${CLAUDE_WORKSPACE_ROOT:-}"
if [ -z "$WS" ]; then
  if [ -d "${HOOK_DIR}/../.." ]; then WS="${HOOK_DIR}/../.."; else WS="${HOME:-}/Claude"; fi
fi
if [ -d "$WS" ]; then WS="$(cd -- "$WS" && pwd -P)"; fi
if [ -f "$INSTANCE_LIB" ] && "${BASH:-/bin/bash}" -n "$INSTANCE_LIB" 2>/dev/null; then
  # shellcheck source=/dev/null
  . "$INSTANCE_LIB" 2>/dev/null || true
fi
OPS="${WS}/projects"
if command -v pmo_operations_path_for >/dev/null 2>&1; then OPS="$(pmo_operations_path_for "$WS")"; fi
readonly WS OPS

# abs_path PATH BASE — PATH made absolute against BASE, its `.` and `..` segments collapsed.
abs_path() {
  local p="$1" out="" seg
  case "$p" in /*) ;; *) p="${2}/${p}" ;; esac
  local IFS=/
  set -f
  for seg in $p; do
    case "$seg" in
      ''|.) ;;
      ..) out="${out%/*}" ;;
      *) out="${out}/${seg}" ;;
    esac
  done
  set +f
  printf '%s' "${out:-/}"
}

# path_under PATH FOLDER — PATH (absolute, collapsed) is FOLDER or lies under it. The walk asks
# the disk, so another spelling of the same folder, a different case included, is the same folder.
# The scope library compares spellings after resolving links. Either yes is a yes, and the walk
# comes first because it starts no subshell.
path_under() {
  local p="$1"
  while :; do
    if [ "$p" = "$2" ] || [ "$p" -ef "$2" ]; then return 0; fi
    if [ "$p" = / ] || [ -z "$p" ]; then break; fi
    p="${p%/*}"
    if [ -z "$p" ]; then p=/; fi
  done
  command -v scope_guard_in_scope >/dev/null 2>&1 && scope_guard_in_scope "$1" "$2"
}

# ==========================================================================
# COMMANDS — the acts only the operator runs
# ==========================================================================
# COMMAND is the text as sent. BARE is the same text with quotes and backslashes removed, so an
# option or a name split by quoting reads as the shell will read it. Both are tested. Nothing
# here stops reading its input early or needs a temporary file.

COMMAND=""; BARE=""; COMMAND_BASE=""; OP_CAUSE=""

# text_has TEXT PATTERN — a line of TEXT matches the extended PATTERN. The count reads all of
# TEXT, and a grep that failed prints no count, which reads as a match.
text_has() { [ "$(printf '%s\n' "$1" | "$GREP" -cE -e "$2")" != 0 ]; }

# option_re SPEC — a pattern for each spelling of the option SPEC names. SPEC is
# <shortest>:<full>: argparse accepts any prefix the tool's other options leave unambiguous.
option_re() {
  local min="${1%%:*}" full="${1#*:}" re tail="" rest i
  re="$min"; rest="${full#"$min"}"
  for ((i = 0; i < ${#rest}; i++)); do re="${re}(${rest:i:1}"; tail="${tail})?"; done
  printf '%s' "${re}${tail}"
}

# has_option SPEC — COMMAND spells the option SPEC names. A word that begins with the shortest
# form and carries a character the shell expands counts too.
has_option() {
  local re
  re="(^|[^[:alnum:]_-])($(option_re "$1")([^[:alnum:]_-]|\$)|${1%%:*}[^[:space:]]*[\$\`{*?[])"
  text_has "$COMMAND" "$re" || text_has "$BARE" "$re"
}

# option_values TEXT SPEC — each value the option SPEC names may carry in TEXT, one per line. A
# value is read three ways, because a command can nest one shell's quoting in another's: up to
# the next separator, up to the quote that opened it, and as one shell word. A reading that is
# only a fragment costs a refusal, never an escape.
option_values() {
  # shellcheck disable=SC2016
  printf '%s' "$1" | "$AWK" -v option="$(option_re "$2")" '
    BEGIN { RS = "\001"; quotes = "\"" "\047" }
    function emit(v) { sub(/\n.*/, "", v); sub(/\\+$/, "", v); if (v != "") print v }
    {
      s = $0
      while (match(s, option)) {
        before = RSTART > 1 ? substr(s, RSTART - 1, 1) : ""
        s = substr(s, RSTART + RLENGTH)
        if (before ~ /[A-Za-z0-9_-]/ || substr(s, 1, 1) ~ /[A-Za-z0-9_-]/) continue
        # One shell word, its own quotes and escapes read.
        w = s; sub(/^["\047]?([ \t\n=,]|\\\n)+/, "", w)
        v = ""; q = ""
        for (i = 1; i <= length(w) && i <= 4096; i++) {
          c = substr(w, i, 1)
          if (q != "") { if (c == q) q = ""; else v = v c; continue }
          if (index(quotes, c)) { q = c; continue }
          if (c == "\\") { i++; v = v substr(w, i, 1); continue }
          if (c ~ /[ \t\n;&|()<>]/) break
          v = v c
        }
        emit(v)
        # Past the separators and quotes, noting the quote the value opens with.
        opened = (before != "" && index(quotes, before)) ? before : ""
        while ((c = substr(s, 1, 1)) != "" && index(" \t\n,=\\" quotes, c)) {
          if (index(quotes, c)) opened = c
          else if (c != "\\" && c != "=") opened = ""
          s = substr(s, 2)
        }
        v = s; if (match(v, /[ \t\n;&|()<>,"\047]/)) v = substr(v, 1, RSTART - 1)
        emit(v)
        if (opened != "") { v = s; i = index(v, opened); if (i) v = substr(v, 1, i - 1); emit(v) }
      }
    }'
}

# op_names_live SPEC CLASS FOLDER... — the command gives the option SPEC names a live FOLDER, a
# folder in one, or one that holds one; or a value this hook cannot know. A FOLDER that is not a
# full path is a live folder nobody can name, and then no value is known to be another. CLASS
# says which folder it is in OP_CAUSE.
op_names_live() {
  local spec="$1" class="$2" live="$2-apply" v values folder; shift 2
  if [ "$class" = root ]; then live="apply"; fi
  values="$(option_values "$COMMAND" "$spec"; option_values "$BARE" "$spec")"
  local IFS=$'\n'
  set -f
  for v in $values; do
    # One backtick after a path closes a code span in prose. Any other is a command to run.
    case "$v" in \`*|*\`*\`*) ;; *) v="${v%%\`*}" ;; esac
    case "$v" in ''|-*) continue ;; esac
    OP_CAUSE="${class}-unresolvable"
    case "$v" in *[\$\`*?[\{]*) return 0 ;; esac
    # shellcheck disable=SC2088
    case "$v" in
      '~'|'~/'*) v="${HOME:-}${v#\~}" ;;
      '~'*) return 0 ;;
    esac
    case "$v" in
      /*) ;;
      *)
        # A relative folder is read from the one the command starts in, which a cd changes.
        if [ -z "$COMMAND_BASE" ]; then return 0; fi
        if text_has "$BARE" '(^|[^[:alnum:]_./-])(cd|pushd|chdir)([^[:alnum:]_-]|$)'; then return 0; fi ;;
    esac
    v="$(abs_path "$v" "$COMMAND_BASE")"
    for folder in "$@"; do
      OP_CAUSE="${class}-live-unknown"
      case "$folder" in /*) ;; *) return 0 ;; esac
      OP_CAUSE="$live"
      if path_under "$v" "$folder" || path_under "$folder" "$v"; then return 0; fi
    done
  done
  set +f
  return 1
}

# memory_store — the folder autoMemoryDirectory names in the user settings file, or the user's
# agent folder when it names none. When the file is there and is not one JSON document, or the key
# holds something that is no folder's path, it prints nothing. One key is read, and nothing else
# from the file is kept or shown.
memory_store() {
  local agent="${HOME:-}/.claude" file="${HOME:-}/.claude/settings.json" named
  if [ ! -e "$file" ] && [ ! -L "$file" ]; then printf '%s' "$agent"; return 0; fi
  named="$("$JQ" -rs 'if length == 1 then .[0].autoMemoryDirectory // "" else error end' "$file" 2>/dev/null)" || return 0
  # shellcheck disable=SC2088
  case "$named" in
    '') printf '%s' "$agent" ;;
    '~/'*) printf '%s' "${HOME:-}${named#\~}" ;;
    /*) printf '%s' "$named" ;;
  esac
}

# The scopes of BLOCK-ORG-WRITE-011: the projects folder, for both tools; and the harness's two
# other folders. The settings file is read only when the command names a memory store.
op_root_is_live() { op_names_live --roo:--root root "$OPS"; }
op_other_folder_is_live() {
  local home="${HOME:-}"
  if op_names_live --co:--config-root config "${home:+${home}/.config/pmo-platform}" \
       "${PMO_PLATFORM_CONFIG_ROOT:-${home}/.config/pmo-platform}"; then return 0; fi
  has_option --m:--memory-root &&
    op_names_live --m:--memory-root memory "${home:+${home}/.claude}" "$(memory_store)"
}

# op_rollback_applies — the command applies a rollback, wherever its --root is. A rollback
# restores every folder its run changed, so a copy of the projects folder is no scratch run.
op_rollback_applies() { OP_CAUSE="rollback"; has_option --a:--apply; }

# op_reveals, op_exports, op_disposes — the scopes of BLOCK-ORG-WRITE-012, one for each tool:
# every command that spells one of the options its line names. They only say which tool it was.
op_reveals() { OP_CAUSE="reveal"; }
op_exports() { OP_CAUSE="export"; }
op_disposes() { OP_CAUSE="dispose"; }

# operator_act RULE TOOLS OPTIONS SCOPE — one act. It fires when the command names one of TOOLS
# (file names, matched without case because the disk is), spells one of OPTIONS (see
# has_option), and SCOPE, a function that may set OP_CAUSE, agrees. A tool's name counts without
# its ending too, as `python3 -m` takes it, but not as the start of a longer name: the harness's
# journal is not the harness. A text that only mentions an act is refused like a run of it: which
# of the two a shell will do cannot be told from the text, because an ordinary program, a hook of
# git's or a subscript can run a part of what it is given.
operator_act() {
  local name text option named=0 spelled=0
  shopt -s nocasematch
  for name in $2; do
    name="${name%.py}"
    for text in "$COMMAND" "$BARE"; do
      case "$text" in *"$name"|*"$name"[![:alnum:]_-]*) named=1 ;; esac
    done
  done
  shopt -u nocasematch
  if [ "$named" = 0 ]; then return 0; fi
  for option in $3; do
    if has_option "$option"; then spelled=1; fi
  done
  if [ "$spelled" = 0 ]; then return 0; fi
  OP_CAUSE="apply"
  if "$4"; then decide always "$1" "operator-act" "$OP_CAUSE" "$(digest "$COMMAND")"; fi
}

# The table: one line per act, and one rule_text entry for each rule it names.
operator_acts() {
  #            rule  tools                                      options           scope
  operator_act 011   "migration-harness.py add-organization.py" "--a:--apply"     op_root_is_live
  operator_act 011   "migration-harness.py"                     "--a:--apply"     op_other_folder_is_live
  operator_act 011   "migration-harness.py add-organization.py" "--rol:--rollback" op_rollback_applies
  operator_act 012   "sweep-organization-crossings.py" "--s:--show --a:--accept-current" op_reveals
  operator_act 012   "export-organization.py"  "--l:--list-to --b:--bundle" op_exports
  operator_act 012   "dispose-organization.py" "--l:--list-to --d:--dispose --p:--put-back" op_disposes
}

if [ "$TOOL_NAME" = Bash ] || [ "$TOOL_NAME" = mcp__terminal__run_in_terminal ]; then
  COMMAND="$(input_field '.tool_input.command // empty | tostring')"
  if [ -z "$COMMAND" ]; then exit 0; fi
  BARE="$COMMAND"
  case "$COMMAND" in
    *[\"\'\\]*) BARE="$(printf '%s' "$COMMAND" | "$TR" -d "\"'\\\\")" ;;
  esac
  COMMAND_BASE="$CWD"
  if [ "$TOOL_NAME" != Bash ]; then
    # A Terminal tab starts in the call's own cwd, else the session's. A call that types into a
    # tab already open says nothing about where that tab is.
    tab_cwd="$(input_field '.tool_input.cwd // empty | tostring')"
    # shellcheck disable=SC2088
    case "$tab_cwd" in
      '') if [ -n "$(input_field '.tool_input.tab_id // empty | tostring')" ]; then COMMAND_BASE=""; fi ;;
      '~'|'~/'*) COMMAND_BASE="${HOME:-}${tab_cwd#\~}" ;;
      *) COMMAND_BASE="$(abs_path "$tab_cwd" "$CWD")" ;;
    esac
  fi
  operator_acts
  exit 0
fi

# ==========================================================================
# FILE WRITES
# ==========================================================================

# survey — one read of what every step below needs: TOOL_INPUT, the call's input as parsed text,
# when the one read has not given it; NEEDLES, the protection list's path; and what
# lib/org-scan.sh reads of how many organizations there are: OS_NAMED, the ids shown, and
# CANDIDATES, the record files, "unknown", or "" when that library is missing. With no _config and
# no list that holds a block header, nothing shows an organization, and the library is not needed.
survey() {
  if [ "$AT_ONCE" = no ]; then TOOL_INPUT="$(printf '%s' "$INPUT" | "$JQ" -c '.tool_input')"; fi
  CANDIDATES=0; NEEDLES=""; OS_NAMED=0; OS_LIST=absent; OS_PAGES=0
  if command -v pmo_localized_needles >/dev/null 2>&1; then NEEDLES="$(pmo_localized_needles 2>/dev/null || true)"; fi
  if [ ! -e "${OPS}/_config" ] && [ ! -L "${OPS}/_config" ] &&
     ! { [ -f "$NEEDLES" ] && "$GREP" -q '^# protection:' "$NEEDLES" 2>/dev/null; }; then return 0; fi
  if [ -r "$ORG_SCAN_LIB" ] && "${BASH:-/bin/bash}" -n "$ORG_SCAN_LIB" 2>/dev/null; then
    # shellcheck source=lib/org-scan.sh disable=SC1090,SC1091
    . "$ORG_SCAN_LIB" 2>/dev/null || true
  fi
  if command -v org_survey >/dev/null 2>&1 && command -v org_scan_invoke >/dev/null 2>&1; then
    org_survey "$OPS" "$NEEDLES"
    CANDIDATES="$OS_COUNT"
  else CANDIDATES=""
  fi
}

# at_most_one — neither number says two organizations or more. A record shows its own id, so one
# record beside an id of another organization is two here.
at_most_one() {
  case "$CANDIDATES" in 0|1) [ "$OS_NAMED" -lt 2 ] ;; *) return 1 ;; esac
}

# holds TEXT WORD… — TEXT holds one of the words, in any case. The callers pass the call's input
# as parsed text, where a JSON escape has already become its letter.
holds() {
  local text="$1" word rc=1
  shift
  shopt -s nocasematch
  for word in "$@"; do if [[ "$text" == *"$word"* ]]; then rc=0; fi; done
  shopt -u nocasematch
  return "$rc"
}

# uncounted_page — _config holds a page in a record's place that the count does not read: a
# dot-name, another case of .md, or a folder no record is read from. Rule -009 judges such a
# page, so the count says nothing of it.
uncounted_page() {
  local cfg="${OPS}/_config"
  shopt -s nullglob dotglob nocaseglob
  set -- "$cfg"/*.md "$cfg"/*/*.md
  shopt -u nullglob dotglob nocaseglob
  [ "$#" != "$OS_PAGES" ]
}

# --- THE SHORT WAY OUT. With no organization only -009 can fire, and only for a write that names
# one or that lands on a page the count did not read, so any other write leaves before its
# destination is worked out. A write that names _config keeps the order below, where a missing
# scan core is still reported. So does a session rooted elsewhere: its scope test comes first and
# costs less than the count. ---
SURVEYED=no
if [[ "${CWD}/" == "${WS}/"* ]]; then
  survey; SURVEYED=yes
  if [ "$CANDIDATES" = 0 ] && at_most_one && ! holds "${CWD} ${TOOL_INPUT}" organization organisation _config &&
     ! uncounted_page; then exit 0; fi
fi

DEST="$SENT_PATH"
if [ "$AT_ONCE" = no ]; then DEST="$(input_field '.tool_input.file_path // .tool_input.notebook_path // empty | tostring')"; fi
if [ -z "$DEST" ]; then exit 0; fi       # the tool refuses a call that names no file
DEST="$(abs_path "$DEST" "${CWD:-$PWD}")"

# A link is written through, so the record is the file it leads to.
real_dest() {
  local p="$1" target i
  for ((i = 0; i < 16; i++)); do
    if [ ! -L "$p" ]; then break; fi
    target="$("$READLINK" "$p")" || break
    p="$(abs_path "$target" "${p%/*}")"
  done
  printf '%s' "$p"
}
DEST="$(real_dest "$DEST")"
readonly DEST

# --- SCOPE: the session, else the destination. The library's predicate is called here rather
# than its gate, because the gate knows only the working directory. A missing library does not
# narrow anything. ---
if command -v scope_guard_in_scope >/dev/null 2>&1 && ! scope_guard_in_scope "$CWD"; then
  SCOPE_ROOT="$(scope_guard_root)"
  if ! path_under "$DEST" "$SCOPE_ROOT"; then
    if [ ! -d "$SCOPE_ROOT" ]; then workspace_missing; fi
    exit 0
  fi
fi

if [ "$SURVEYED" = no ]; then survey; fi

# Where the destination is: in the projects folder, elsewhere in the workspace, or outside.
if path_under "$DEST" "$OPS"; then CLASS=ops
elif path_under "$DEST" "$WS"; then CLASS=ws
else CLASS=out; fi

# unavailable — the scan core is missing or gave no answer.
unavailable() {
  log_error "ORG-SCAN-UNAVAILABLE: lib/org-scan.sh or org-scan.py is missing or gave no answer"
  decide dial 007 unplaceable scan-core-unavailable -     # no digest: the path may hold a name
}

# file_has PATTERN — the file at the destination holds a line matching PATTERN. A file that
# exists and cannot be read may hold one.
file_has() {
  local rc=0
  if [ ! -f "$DEST" ]; then return 1; fi
  "$GREP" -qiE -e "$1" "$DEST" 2>/dev/null || rc=$?
  [ "$rc" != 1 ]
}

if [ -z "$CANDIDATES" ]; then unavailable; fi

# --- BELOW TWO ORGANIZATIONS only the ownership fields matter: the owner key, once an
# organization exists, and an Organization record, at any count. Everything else is allowed
# without starting the scan core. The first test asks for every word the tests after it look for,
# in one read of the file. An ordinary write holds none, and is not compared with _config. ---
needs_field_check() {
  local key='^owner_org_id[[:space:]]*:' record='entity_type:.*organi[sz]ation|^organization_id[[:space:]]*:'
  if [ "$CLASS" != ops ]; then return 1; fi
  if ! holds "$TOOL_INPUT" owner_org_id organization organisation && ! file_has "${key}|${record}"; then return 1; fi
  if [ "$CANDIDATES" = 1 ]; then
    if [[ "$TOOL_INPUT" == *owner_org_id* ]] || file_has "$key"; then return 0; fi
  fi
  if ! path_under "$DEST" "${OPS}/_config"; then return 1; fi
  if holds "$TOOL_INPUT" organization organisation; then return 0; fi
  file_has "$record"
}

# written_text — every string of the call's input, the path included, and, for an Edit or a
# MultiEdit, the text it leaves in the file, in which a name can be half old and half new. The file
# is read as it is and with LF line ends, as the scan core reads it. Fails when either cannot be
# worked out.
written_text() {
  local file=/dev/null
  case "$TOOL_NAME" in Edit|MultiEdit) if [ -f "$DEST" ]; then file="$DEST"; fi ;; esac
  printf '%s' "$TOOL_INPUT" | "$JQ" -r --rawfile now "$file" '
    def apply($e): split($e.old_string) as $p
      | if $e.old_string == "" or ($p | length) < 2 then .
        elif $e.replace_all == true or $e.replace_all == "true" then $p | join($e.new_string)
        else $p[0] + $e.new_string + ($p[1:] | join($e.old_string)) end;
    (.edits // if has("old_string") then [.] else [] end) as $edits
    | (.. | strings), (($now, ($now | split("\r\n") | join("\n")))
                       | reduce $edits[] as $e (.; apply($e)))' | LC_ALL=C "$TR" -d '\000'
}

# may_carry_entry — a fast text match for a write outside the workspace, where most writes have
# nothing to do with an organization. It may say yes wrongly and never no wrongly: with no list
# it can use, it says yes and the scan core reports the list. The text includes the path as it was
# sent and the file it leads to. Entries and text are compared with all but their ASCII letters
# and digits taken out, so no spacing, line break or quote marker hides an entry, and no hyphen or
# dot in a name. Any reading it cannot settle that way is a yes: a path with an accented letter, or
# an accent stored as its own character, which are two spellings of one letter.
may_carry_entry() {
  local entries text rc="" k=$'\xe2\x84\xaa' i=$'\xc4\xb0'
  if [ "$OS_LIST" != ok ] || [[ "$DEST" == *[^[:ascii:]]* ]]; then return 0; fi
  entries="$("$GREP" -vE '^[[:space:]]*(#|$)' "$NEEDLES" 2>/dev/null || true)"
  if [ -z "$entries" ]; then return 1; fi
  text="$(written_text 2>/dev/null)"$'\n'"$DEST" || return 0
  # The two letters outside ASCII whose lower case is inside it, then an entry with nothing left.
  case "${text}${entries}" in *"$k"*|*"$i"*) return 0 ;; esac
  if LC_ALL=C "$GREP" -qv '[A-Za-z0-9]' <<< "$entries"; then return 0; fi
  # \314 and \315 begin every accent, U+0300 to U+036F, that can follow an ASCII letter.
  entries="$(LC_ALL=C "$TR" -cd 'A-Za-z0-9\314\315\n' <<< "$entries")" || return 0
  text="$(LC_ALL=C "$TR" -cd 'A-Za-z0-9\314\315' <<< "$text")" || return 0
  # The text is one long line, on which awk's index is many times faster than grep.
  { rc=0; LC_ALL=C "$AWK" 'index($0, "\314") || index($0, "\315") { hit = 1; exit }
                           NR == 1 { text = tolower($0); next }
                           index(text, tolower($0)) { hit = 1; exit }
                           END { exit !hit }' || rc=$?; } <<< "${text}"$'\n'"${entries}" 2>/dev/null || true
  [ "$rc" != 1 ]
}

if at_most_one; then
  if ! needs_field_check; then exit 0; fi
elif [ "$CLASS" = out ] && ! may_carry_entry; then exit 0
fi

# --- ONE QUESTION TO THE SCAN CORE ---
if ! command -v org_scan_invoke >/dev/null 2>&1; then
  if [ -r "$ORG_SCAN_LIB" ] && "${BASH:-/bin/bash}" -n "$ORG_SCAN_LIB" 2>/dev/null; then
    # shellcheck source=lib/org-scan.sh disable=SC1090,SC1091
    . "$ORG_SCAN_LIB" 2>/dev/null || true
  fi
  if ! command -v org_scan_invoke >/dev/null 2>&1; then unavailable; fi
fi
if ! org_scan_invoke "$TOOL_INPUT" write --root="$OPS" --workspace-root="$WS" --needles="$NEEDLES" \
     --allowlist="$ALLOWLIST" --tool "$TOOL_NAME" --destination="$DEST" --candidates "$CANDIDATES"; then
  unavailable
fi
if [ "$OS_VERDICT" = allow ]; then exit 0; fi
decide "$OS_VERDICT" "$OS_RULE" "$OS_REASON" "$OS_CAUSE" "$OS_DIGEST"
