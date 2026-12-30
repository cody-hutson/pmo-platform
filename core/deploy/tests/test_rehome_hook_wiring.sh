#!/usr/bin/env bash
# test_rehome_hook_wiring.sh — regression for #4436 (setup-workspace.sh --rehome-hook-wiring).
#
# The PreToolUse hook wiring lives only in the workspace-PROJECT settings file, which
# Claude Code loads only when the session's project root resolves to the workspace root.
# Sessions rooted in the repo or in a worktree — and every subagent they spawn — load no
# hooks at all, which is why the script allowlist has never governed the path release
# close-out actually runs on. `--rehome-hook-wiring` merges the PreToolUse object into the
# USER-scope settings surface, which every session resolves regardless of project root.
#
# Asserts the merge contract, which is where the blast radius lives:
#   1. PreToolUse is written, with the workspace-root token resolved
#   2. SessionStart and Stop are NOT written — installing the template wholesale would
#      register a per-assistant-turn Stop hook the operator never opted into
#   3. unrelated top-level keys in the target are preserved (the real
#      ~/.claude/settings.json carries operator keys a clobbering write would destroy)
#   4. a pre-existing UNRELATED hook event in the target is preserved
#   5. idempotent — a second run reports unchanged and leaves the file byte-equal
#   6. an absent target is created; a backup is taken only when one already existed and
#      the run changes something
#   7. --dry-run mutates nothing
#   8. an invalid existing target fails closed rather than silently replacing it
#   9. no OTHER flow performs the re-home (it writes outside the workspace root and
#      turns enforcement on, so it must stay an explicit operator act) — while still
#      SURFACING the command, or the enforcement point is undiscoverable
#  10. an entry that is not the platform's is kept, with its matcher, and named
#  11. an edited platform entry is reset; one that the template dropped goes only when an
#      earlier run saved its pair in the install record
#  12. order is not a change: a run with nothing to add or take out writes nothing
#  13. no copy is ever overwritten, neither the first one nor a dated one
#  14. a damaged target costs neither the target nor a copy
#  15. a missing install record is not fatal, and the step never creates one
#  16. one workspace never decides about the entries of another
#  17. the suite's own isolation: the installer runs in one place, under a clean
#      environment whose home and config folder are in the sandbox
#
# Cases 10 to 17 carry their arm's label in the reported name, in square brackets.
#
# Self-contained: every write lands under an mktemp sandbox, including the user-scope
# target (via --user-settings) and the home and config folder that run_setup sets.
# Never touches the operator's live ~/.claude. bash 3.2-safe.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"
SETUP="${REPO_ROOT}/docs/scripts/setup-workspace.sh"
SBX="$(mktemp -d -t rehome-wiring.XXXXXX)"
trap 'rm -rf "${SBX}"' EXIT

PASS=0
FAIL=0
report() {
  local name="$1" passed="$2" detail="${3:-}"
  if [ "${passed}" = "1" ]; then printf '  PASS: %s\n' "${name}"; PASS=$((PASS + 1))
  else printf '  FAIL: %s\n' "${name}"; [ -n "${detail}" ] && printf '         %s\n' "${detail}"; FAIL=$((FAIL + 1)); fi
}

# q FILE MODE [ARG] — small explicit-mode JSON reader (no eval; each mode is a named,
# auditable query rather than an arbitrary expression).
#   valid                -> "yes" | "no"
#   groups               -> number of PreToolUse matcher groups
#   registrations        -> total wired commands across all PreToolUse groups
#   has-event EVENT      -> "yes" | "no"
#   has-matcher M        -> "yes" | "no" (a PreToolUse matcher string)
#   top KEY              -> the top-level scalar at KEY (empty when absent)
#   env KEY              -> the scalar at .env.KEY (empty when absent)
#   first-command        -> the first wired PreToolUse command string
#   count MATCHER CMD    -> how often that pair is in the PreToolUse list
#   under PREFIX         -> how many wired commands start with PREFIX
#   with-key KEY         -> how many entries carry KEY (a timeout, for example)
#   distinct-pairs       -> how many different (matcher, script name) pairs there are
#   first-pair | last-pair -> "MATCHER SCRIPT" of the first or the last entry
#   saved-pairs          -> how many pairs a state file holds in hook_wiring_pairs
q() {
  python3 - "$@" <<'PY'
import json, sys
path, mode = sys.argv[1], sys.argv[2]
arg = sys.argv[3] if len(sys.argv) > 3 else ""
try:
    with open(path) as f:
        d = json.load(f)
except Exception:
    print("no" if mode == "valid" else "")
    sys.exit(0)
hooks = d.get("hooks", {}) if isinstance(d, dict) else {}
pre = hooks.get("PreToolUse", [])
if mode == "valid":
    print("yes")
elif mode == "groups":
    print(len(pre))
elif mode == "registrations":
    print(sum(len(g.get("hooks", [])) for g in pre))
elif mode == "has-event":
    print("yes" if arg in hooks else "no")
elif mode == "has-matcher":
    print("yes" if any(g.get("matcher") == arg for g in pre) else "no")
elif mode == "top":
    v = d.get(arg, "")
    print(v if isinstance(v, str) else json.dumps(v))
elif mode == "env":
    print(d.get("env", {}).get(arg, ""))
elif mode == "first-command":
    print(pre[0]["hooks"][0]["command"] if pre and pre[0].get("hooks") else "")
elif mode in ("count", "under", "with-key", "distinct-pairs", "first-pair", "last-pair"):
    found = [(g.get("matcher"), h) for g in pre for h in g.get("hooks", [])]
    pairs = [(m, h.get("command", "").rsplit("/", 1)[-1]) for m, h in found]
    if mode == "count":
        print(sum(m == arg and h.get("command") == sys.argv[4] for m, h in found))
    elif mode == "under":
        print(sum(h.get("command", "").startswith(arg) for _, h in found))
    elif mode == "with-key":
        print(sum(arg in h for _, h in found))
    elif mode == "distinct-pairs":
        print(len(set(pairs)))
    else:
        print(" ".join(pairs[0 if mode == "first-pair" else -1]) if pairs else "")
elif mode == "saved-pairs":
    print(len(d.get("hook_wiring_pairs") or []))
else:
    print("")
PY
}

# Minimal workspace: the mode only requires a deployed .claude/hooks directory.
make_ws() {
  local ws="$1" h
  mkdir -p "${ws}/.claude/hooks/lib"
  for h in "${REPO_ROOT}/core/hooks/"*.sh; do cp "${h}" "${ws}/.claude/hooks/"; done
  chmod +x "${ws}/.claude/hooks/"*.sh
}

# The ONE place this suite runs the installer. env -i drops the caller's home, config
# folder and every PMO_*, CLAUDE_* and XDG_* setting, so no case can reach a real one.
mkdir -p "${SBX}/home" "${SBX}/config" "${SBX}/tmp"
run_setup() {
  env -i PATH="${PATH}" HOME="${SBX}/home" TMPDIR="${SBX}/tmp" \
    XDG_CONFIG_HOME="${SBX}/home/.config" XDG_DATA_HOME="${SBX}/home/.local/share" \
    XDG_STATE_HOME="${SBX}/home/.local/state" PMO_PLATFORM_CONFIG_ROOT="${SBX}/config" \
    PMO_USER_SETTINGS_FILE="${SBX}/home/.claude/settings.json" \
    ${PMO_ALLOW_NON_DARWIN:+PMO_ALLOW_NON_DARWIN="${PMO_ALLOW_NON_DARWIN}"} \
    bash "${SETUP}" --config-root "${SBX}/config" --source-repo "${REPO_ROOT}" "$@" 2>&1
}
rehome() {
  local ws="$1" target="$2"; shift 2
  run_setup --rehome-hook-wiring --workspace-root "${ws}" --user-settings "${target}" "$@"
}

# --- Helpers of cases 10 to 16. Every fixture is built up in a fresh folder: a file that
# an arm needs to be absent never existed there.

# same NAME GOT WANT [DETAIL] — one equality assertion. An empty WANT never passes, so a
# fixture that could not be built cannot turn an arm green.
same() {
  local ok=0
  if [ -n "$3" ] && [ "$2" = "$3" ]; then ok=1; fi
  report "$1" "${ok}" "got=$2 want=$3${4:+ $4}"
}

# lines OUT PART... — how many lines of OUT hold every PART, taken as plain text.
lines() {
  local out="$1" line part all n=0
  shift
  while IFS= read -r line; do
    all=1
    for part in "$@"; do
      case "${line}" in *"${part}"*) ;; *) all=0 ;; esac
    done
    n=$((n + all))
  done <<<"${out}"
  printf '%s\n' "${n}"
}

# sha FILE — its checksum, or nothing when there is no such file.
sha() { if [ -f "$1" ]; then shasum -a 256 "$1" | awk '{print $1}'; fi; }

# copies TARGET — how many copies of a settings file there are, the first one included.
copies() {
  local f n=0
  for f in "$1.pmo-bak"*; do if [ -f "${f}" ]; then n=$((n + 1)); fi; done
  printf '%s\n' "${n}"
}

# dated_like TARGET FILE — how many of its dated copies have the bytes of FILE.
dated_like() {
  local f n=0
  for f in "$1.pmo-bak-"*; do if cmp -s "${f}" "$2"; then n=$((n + 1)); fi; done
  printf '%s\n' "${n}"
}

# edit FILE MODE ARG... — the writing side of q: named changes to a PreToolUse list. Each
# one builds the new list from the old one. An absent file counts as an empty list.
#   list WS               -> the template's groups for that workspace, behind what is there
#   add MATCHER CMD       -> one entry in a group of its own, at the end
#   second CMD            -> an entry in second place in the first group
#   move-first MATCHER    -> the first entry sits in a group under MATCHER, at the end
#   timeout MATCHER CMD   -> that entry carries a timeout
#   twice MATCHER CMD     -> that entry is there twice, in the same group
#   front CMD             -> the groups that hold CMD come first
#   all-but MATCHER       -> every group except those under MATCHER
edit() {
  python3 - "${TPL}" "$@" <<'PY'
import json, os, sys
template, path, mode, arg = sys.argv[1:5]
command = sys.argv[5] if len(sys.argv) > 5 else ""
d = {}
if os.path.exists(path):
    with open(path) as f:
        d = json.load(f)
hooks = d.get("hooks", {})
pre = hooks.get("PreToolUse", [])

def entry(c):
    return {"type": "command", "command": c}

def holds(g, c):
    return any(h["command"] == c for h in g["hooks"])

if mode == "list":
    with open(template) as f:
        raw = f.read().replace("[CLAUDE_WORKSPACE_ROOT]", arg)
    pre = pre + json.loads(raw)["hooks"]["PreToolUse"]
elif mode == "add":
    pre = pre + [{"matcher": arg, "hooks": [entry(command)]}]
elif mode == "second":
    first = pre[0]["hooks"]
    pre = [dict(pre[0], hooks=first[:1] + [entry(arg)] + first[1:])] + pre[1:]
elif mode == "move-first":
    first = pre[0]["hooks"]
    pre = [dict(pre[0], hooks=first[1:])] + pre[1:] + [{"matcher": arg, "hooks": first[:1]}]
elif mode == "timeout":
    pre = [dict(g, hooks=[dict(h, timeout=5) if g["matcher"] == arg and h["command"] == command else h
                          for h in g["hooks"]]) for g in pre]
elif mode == "twice":
    pre = [dict(g, hooks=g["hooks"] + [entry(command)]) if g["matcher"] == arg and holds(g, command) else g
           for g in pre]
elif mode == "front":
    pre = [g for g in pre if holds(g, arg)] + [g for g in pre if not holds(g, arg)]
elif mode == "all-but":
    pre = [g for g in pre if g["matcher"] != arg]
else:
    sys.exit("edit: no such mode: " + mode)
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w") as f:
    json.dump(dict(d, hooks=dict(hooks, PreToolUse=pre)), f, indent=2)
    f.write("\n")
PY
}

# seed TARGET WS — the template's list for that workspace in a settings file.
seed() { edit "$1" list "$2"; }

# seed_state WS [PAIRS_JSON] — an install record that knows every shipped script. It has a
# saved list of pairs only when one is given.
seed_state() {
  python3 - "${REPO_ROOT}/core/hooks" "$1/.claude/.workspace-setup.state" "${2:-}" <<'PY'
import json, os, sys
hooks, path, pairs = sys.argv[1:4]
state = {"hook_checksums": {n: "fixture" for n in sorted(os.listdir(hooks)) if n.endswith(".sh")},
         "kept_marker": "x"}
if pairs:
    state["hook_wiring_pairs"] = json.loads(pairs)
with open(path, "w") as f:
    json.dump(state, f, indent=2)
    f.write("\n")
PY
}

# short_source DIR MATCHER SCRIPT — a source folder of a later version, whose template
# lacks that one entry. It holds what the installer asks of a source, and the scripts.
short_source() {
  mkdir -p "$1/core/hooks"
  cp "${REPO_ROOT}/core/CLAUDE.md.template" "$1/core/"
  cp "${REPO_ROOT}/core/hooks/"*.sh "$1/core/hooks/"
  python3 - "${TPL}" "$1/core/settings.json.template" "$2" "$3" <<'PY'
import json, os, sys
source, path, matcher, script = sys.argv[1:5]
with open(source) as f:
    d = json.load(f)
groups = [dict(g, hooks=[h for h in g["hooks"]
                         if (g["matcher"], os.path.basename(h["command"])) != (matcher, script)])
          for g in d["hooks"]["PreToolUse"]]
d["hooks"]["PreToolUse"] = [g for g in groups if g["hooks"]]
with open(path, "w") as f:
    json.dump(d, f, indent=2)
    f.write("\n")
PY
}

# start NAME — a fresh workspace whose install record has no saved list, and the path of a
# settings file that does not exist yet. Sets WS, ST and TGT.
start() {
  WS="${SBX}/$1/ws"; ST="${WS}/.claude/.workspace-setup.state"; TGT="${SBX}/$1/home/settings.json"
  make_ws "${WS}"; seed_state "${WS}"; mkdir -p "${SBX}/$1/home"
}

# list_saved LABEL STATE_FILE — after a run with the full template: the record holds as many
# pairs as the template has different ones, and what else was in it is still there.
list_saved() {
  same "$1 the record holds the template's ${EXP_PAIRS} pairs after run 1" "$(q "$2" saved-pairs)" "${EXP_PAIRS}"
  same "$1 the rest of the record is still there after run 1" "$(q "$2" top kept_marker)" "x"
}

# start_drop LABEL NAME — what the arms about a dropped entry share: a list with only the
# operator's hook and an extra registration of a platform script, then one run with the full
# template. So the entry that SHORT lacks was written by the step itself.
start_drop() {
  start "$2"
  edit "${TGT}" add Bash "${MY_HOOK}"
  FIRST="${WS}/.claude/hooks/${S0}"
  edit "${TGT}" add "${UNDECLARED}" "${FIRST}"
  OUT="$(rehome "${WS}" "${TGT}")"
  same "$1 run 1 wrote the entry that will be dropped" "$(q "${TGT}" count "${M0}" "${FIRST}")" 1
  list_saved "$1" "${ST}"
}

printf '\nCase 1-4: PreToolUse merged · SessionStart/Stop excluded · unrelated keys and events preserved\n'
WS="${SBX}/ws1"; make_ws "${WS}"
TGT="${SBX}/home1/.claude/settings.json"
mkdir -p "$(dirname "${TGT}")"
cat > "${TGT}" <<'JSON'
{
  "model": "opus",
  "env": {"FOO": "bar"},
  "hooks": {
    "SessionEnd": [{"matcher": "*", "hooks": [{"type": "command", "command": "/bin/true"}]}]
  }
}
JSON
RC=0
OUT="$(rehome "${WS}" "${TGT}")" || RC=$?
[ "${RC}" -eq 0 ] && report "exit 0" 1 || report "exit 0" 0 "rc=${RC} out=${OUT}"
[ "$(q "${TGT}" valid)" = "yes" ] && report "target is valid JSON" 1 || report "target is valid JSON" 0 "${OUT}"

# The two expected counts are DERIVED from core/settings.json.template — the artifact
# of record the merge itself reads — never transcribed into this file. A transcribed
# count decays: this assertion carried a frozen `22` and turned RED the moment a release
# declared a 23rd registration, reporting a defect in a merge that had worked perfectly.
# The proposition worth asserting is not "the target holds 22" but "the merge dropped
# nothing", so the target is compared against its own source.
#
# NOTE: deliberately NOT named GROUPS. `GROUPS` is a bash-maintained special variable
# (the invoking user's group IDs); assigning to it is silently ignored, so the assertion
# would have compared the user's GID — a number that happens to be >= 1 on every macOS
# account — and passed regardless of what the merge produced. That is a false-green of
# exactly the shape this release exists to eliminate, caught here by cross-checking the
# count against an independent read of the same file.
TPL="${REPO_ROOT}/core/settings.json.template"
EXP_GROUPS="$(q "${TPL}" groups)"
EXP_REGS="$(q "${TPL}" registrations)"

# Anti-vacuity. A derived expectation is evidence only while it is non-degenerate: an
# unreadable, empty, or hook-less template yields "" or 0 on both sides and every
# comparison below becomes 0 -eq 0 — a green that proves nothing. Assert the source
# really declares a population before comparing anything to it. `regs >= groups` is the
# structural invariant (every matcher group wires at least one command).
is_num() { case "${1:-}" in ''|*[!0-9]*) return 1 ;; *) return 0 ;; esac; }
VAC=0
if [ "$(q "${TPL}" valid)" = "yes" ] && is_num "${EXP_GROUPS}" && is_num "${EXP_REGS}"; then
  if [ "${EXP_GROUPS}" -gt 0 ] && [ "${EXP_REGS}" -ge "${EXP_GROUPS}" ]; then VAC=1; fi
fi
[ "${VAC}" -eq 1 ] \
  && report "anti-vacuity: template declares a non-degenerate expectation (groups=${EXP_GROUPS} registrations=${EXP_REGS})" 1 \
  || report "anti-vacuity: template declares a non-degenerate expectation" 0 \
       "template=${TPL} valid=$(q "${TPL}" valid) groups=${EXP_GROUPS:-<empty>} registrations=${EXP_REGS:-<empty>}"

PRE_GROUPS="$(q "${TGT}" groups)"
[ "${PRE_GROUPS:-0}" -eq "${EXP_GROUPS:-0}" ] 2>/dev/null \
  && report "PreToolUse present with all ${EXP_GROUPS} matcher groups (derived)" 1 \
  || report "PreToolUse present with all ${EXP_GROUPS} matcher groups (derived)" 0 \
       "groups=${PRE_GROUPS} expected=${EXP_GROUPS}"

PRE_REGS="$(q "${TGT}" registrations)"
[ "${PRE_REGS:-0}" -eq "${EXP_REGS:-0}" ] 2>/dev/null \
  && report "all ${EXP_REGS} PreToolUse registrations merged (derived)" 1 \
  || report "all ${EXP_REGS} PreToolUse registrations merged (derived)" 0 \
       "registrations=${PRE_REGS} expected=${EXP_REGS}"

# Control arm: a matcher the template does NOT declare must be absent. Without a
# known-negative the two counts above only prove the object is non-empty. The name is one no
# tool has: a real tool's name stops being a known-negative when a release registers it.
UNDECLARED="NoSuchToolForThisTest"
[ "$(q "${TGT}" has-matcher "${UNDECLARED}")" = "no" ] && report "control: undeclared matcher absent" 1 \
  || report "control: undeclared matcher absent" 0 "${UNDECLARED} present"

# The excluded events are the whole point of the PreToolUse-only scoping.
[ "$(q "${TGT}" has-event Stop)" = "no" ] && report "Stop event NOT registered (no per-turn hook added)" 1 \
  || report "Stop event NOT registered" 0 "Stop present"
[ "$(q "${TGT}" has-event SessionStart)" = "no" ] && report "SessionStart event NOT registered" 1 \
  || report "SessionStart event NOT registered" 0 "SessionStart present"

# Preservation.
[ "$(q "${TGT}" top model)" = "opus" ] && report "unrelated top-level key preserved (model)" 1 || report "unrelated top-level key preserved (model)" 0 "lost"
[ "$(q "${TGT}" env FOO)" = "bar" ] && report "unrelated nested key preserved (env.FOO)" 1 || report "unrelated nested key preserved (env.FOO)" 0 "lost"
[ "$(q "${TGT}" has-event SessionEnd)" = "yes" ] && report "pre-existing unrelated hook event preserved (SessionEnd)" 1 || report "pre-existing unrelated hook event preserved" 0 "SessionEnd lost"

# Token resolution: an unresolved command path would be a wired hook that can never fire.
UNRES="$(grep -c 'CLAUDE_WORKSPACE_ROOT' "${TGT}" 2>/dev/null || true)"
[ "${UNRES:-0}" -eq 0 ] && report "workspace-root token resolved (0 residual)" 1 || report "workspace-root token resolved" 0 "${UNRES} residual"
CMD="$(q "${TGT}" first-command)"
case "${CMD}" in
  "${WS}"/*) report "commands point at the deployed workspace hooks" 1 ;;
  *) report "commands point at the deployed workspace hooks" 0 "got ${CMD}" ;;
esac

# Backup of a pre-existing target.
[ -f "${TGT}.pmo-bak" ] && report "pre-existing target backed up" 1 || report "pre-existing target backed up" 0 "no .pmo-bak"

printf '\nCase 5: idempotent — a second run leaves the file equal and says so\n'
BEFORE="$(shasum -a 256 "${TGT}" | awk '{print $1}')"
OUT2="$(rehome "${WS}" "${TGT}")"
AFTER="$(shasum -a 256 "${TGT}" | awk '{print $1}')"
[ "${BEFORE}" = "${AFTER}" ] && report "second run leaves the target byte-identical" 1 || report "second run leaves the target byte-identical" 0 "sha changed"
printf '%s' "${OUT2}" | grep -q 'unchanged (idempotent re-run)' \
  && report "second run reports unchanged" 1 || report "second run reports unchanged" 0 "${OUT2}"

printf '\nCase 6: absent target is created\n'
WS2="${SBX}/ws2"; make_ws "${WS2}"
TGT2="${SBX}/home2/.claude/settings.json"
OUT3="$(rehome "${WS2}" "${TGT2}")"
if [ -f "${TGT2}" ] && [ "$(q "${TGT2}" groups)" -eq "${EXP_GROUPS:-0}" ] 2>/dev/null; then
  report "absent target created with PreToolUse" 1
else
  report "absent target created with PreToolUse" 0 "${OUT3}"
fi
[ -f "${TGT2}.pmo-bak" ] && report "no backup written when no target existed" 0 "stray .pmo-bak" \
  || report "no backup written when no target existed" 1

printf '\nCase 7: --dry-run mutates nothing\n'
WS3="${SBX}/ws3"; make_ws "${WS3}"
TGT3="${SBX}/home3/.claude/settings.json"
OUT4="$(rehome "${WS3}" "${TGT3}" --dry-run)"
[ ! -e "${TGT3}" ] && report "--dry-run created no target" 1 || report "--dry-run created no target" 0 "file exists"
printf '%s' "${OUT4}" | grep -q 'dry-run' && report "--dry-run announced the planned merge" 1 || report "--dry-run announced the planned merge" 0 "${OUT4}"

printf '\nCase 8: an invalid existing target fails closed\n'
WS4="${SBX}/ws4"; make_ws "${WS4}"
TGT4="${SBX}/home4/.claude/settings.json"
mkdir -p "$(dirname "${TGT4}")"
printf 'this is not json' > "${TGT4}"
RC4=0
OUT5="$(rehome "${WS4}" "${TGT4}")" || RC4=$?
[ "${RC4}" -ne 0 ] && report "invalid target exits non-zero" 1 || report "invalid target exits non-zero" 0 "rc=0 out=${OUT5}"
[ "$(cat "${TGT4}")" = "this is not json" ] && report "invalid target left untouched" 1 || report "invalid target left untouched" 0 "target was rewritten"

printf '\nCase 9: no other flow performs the re-home (it must stay an explicit operator act)\n'
WS5="${SBX}/ws5"; make_ws "${WS5}"
TGT5="${SBX}/home5/.claude/settings.json"
NOTE="$(run_setup --refresh-hooks --workspace-root "${WS5}" --user-settings "${TGT5}" || true)"
[ ! -e "${TGT5}" ] && report "--refresh-hooks does NOT write the user-scope surface" 1 \
  || report "--refresh-hooks does NOT write the user-scope surface" 0 "target was written"
printf '%s' "${NOTE}" | grep -q -- '--rehome-hook-wiring' \
  && report "hook install surfaces the re-home command" 1 \
  || report "hook install surfaces the re-home command" 0 "notice absent"

# What cases 10 to 16 share. The names and the counts are read from the template: its first
# entry (the one that a later version drops), its last one, and its number of different pairs.
read -r M0 S0 <<<"$(q "${TPL}" first-pair)"
read -r LAST_M LAST_S <<<"$(q "${TPL}" last-pair)"
EXP_PAIRS="$(q "${TPL}" distinct-pairs)"
SHORT="${SBX}/short-source"
short_source "${SHORT}" "${M0}" "${S0}"
same "anti-vacuity: the short source lacks one entry" "$(q "${SHORT}/core/settings.json.template" registrations)" "$((EXP_REGS - 1))"
# The operator's own hook. It takes an argument, as no platform entry does.
printf '#!/bin/sh\nexit 0\n' > "${SBX}/my-hook.sh"
chmod +x "${SBX}/my-hook.sh"
MY_HOOK="${SBX}/my-hook.sh --flag"
# What the step says about an entry that it keeps, and about one that it resets or drops.
EXTRA_LINE="a platform script under a matcher the template does not have"
IDLE_LINE="nothing at that path can run"
RESET_LINE="or reset to the template: "

printf '\nCase 10: an entry that is not the platform'"'"'s stays, with its matcher, and is named\n'
start operator-hook
edit "${TGT}" add Bash "${MY_HOOK}"
OUT="$(rehome "${WS}" "${TGT}")"
same "[operator-hook-kept] the operator's hook is there once, under its matcher" "$(q "${TGT}" count Bash "${MY_HOOK}")" 1
same "[operator-hook-kept] the list holds the template's entries and that one" "$(q "${TGT}" registrations)" "$((EXP_REGS + 1))"
same "[operator-hook-kept] the output names it as kept" "$(lines "${OUT}" "kept, " "[Bash] ${MY_HOOK}")" 1

# The operator's hook sits second in the first platform group, and another group is missing.
start mixed-group
seed "${TGT}" "${WS}"
edit "${TGT}" second "${MY_HOOK}"
edit "${TGT}" all-but "${LAST_M}"
same "[mixed-group-kept] fixture: the last platform group is not there yet" "$(q "${TGT}" has-matcher "${LAST_M}")" "no"
OUT="$(rehome "${WS}" "${TGT}")"
same "[mixed-group-kept] the operator's hook is there once, under that group's matcher" "$(q "${TGT}" count "${M0}" "${MY_HOOK}")" 1
same "[mixed-group-kept] the missing group is back" "$(q "${TGT}" has-matcher "${LAST_M}")" "yes"
same "[mixed-group-kept] the list holds the template's entries and that one" "$(q "${TGT}" registrations)" "$((EXP_REGS + 1))"

start same-script-twice
edit "${TGT}" add Bash "${MY_HOOK}"
edit "${TGT}" add Edit "${MY_HOOK}"
OUT="$(rehome "${WS}" "${TGT}")"
same "[same-script-twice-kept] the operator's command is there once under Bash" "$(q "${TGT}" count Bash "${MY_HOOK}")" 1
same "[same-script-twice-kept] and once under Edit" "$(q "${TGT}" count Edit "${MY_HOOK}")" 1

# A complete list, and one platform script under a matcher that the template does not have.
# The saved list of the second run knows that script, under the template's own matcher only.
start extra-matcher
EXTRA="${WS}/.claude/hooks/${S0}"
seed "${TGT}" "${WS}"
edit "${TGT}" add "${UNDECLARED}" "${EXTRA}"
OUT="$(rehome "${WS}" "${TGT}")"
same "[extra-matcher-kept] without a saved list the entry stays" "$(q "${TGT}" count "${UNDECLARED}" "${EXTRA}")" 1
same "[extra-matcher-kept] and the output names it" "$(lines "${OUT}" "kept, ${EXTRA_LINE}" "[${UNDECLARED}] ${EXTRA}")" 1
seed_state "${WS}" "[[\"${M0}\", \"${S0}\"]]"
OUT="$(rehome "${WS}" "${TGT}")"
same "[extra-matcher-kept] with a saved list that lacks the pair the entry stays" "$(q "${TGT}" count "${UNDECLARED}" "${EXTRA}")" 1
same "[extra-matcher-kept] and the output names it again" "$(lines "${OUT}" "kept, ${EXTRA_LINE}" "[${UNDECLARED}] ${EXTRA}")" 1

# Two entries with a platform script's name, under that script's own matcher: a command that
# wraps the platform's copy, and a script of the operator's in another folder.
start lookalikes
WRAPPED="bash ${WS}/.claude/hooks/${S0}"
NAMESAKE="${SBX}/lookalikes/my-tools/${S0}"
mkdir -p "${SBX}/lookalikes/my-tools"
cp "${SBX}/my-hook.sh" "${NAMESAKE}"
edit "${TGT}" add "${M0}" "${WRAPPED}"
edit "${TGT}" add "${M0}" "${NAMESAKE}"
OUT="$(rehome "${WS}" "${TGT}")"
same "[lookalikes-kept] a command that wraps a platform script stays" "$(q "${TGT}" count "${M0}" "${WRAPPED}")" 1
same "[lookalikes-kept] a script with a platform name in another folder stays" "$(q "${TGT}" count "${M0}" "${NAMESAKE}")" 1

printf '\nCase 11: an edited platform entry is reset, and a dropped one goes only with a saved list\n'
# One platform entry moved to another matcher, and another one that carries a timeout.
start moved-hook
MOVED="${WS}/.claude/hooks/${S0}"
TIMED="${WS}/.claude/hooks/${LAST_S}"
seed "${TGT}" "${WS}"
edit "${TGT}" move-first "${UNDECLARED}"
edit "${TGT}" timeout "${LAST_M}" "${TIMED}"
same "[moved-platform-hook-returned] fixture: the first entry is not in its place" "$(q "${TGT}" count "${M0}" "${MOVED}")" 0
same "[moved-platform-hook-returned] fixture: one entry carries a timeout" "$(q "${TGT}" with-key timeout)" 1
OUT="$(rehome "${WS}" "${TGT}")"
same "[moved-platform-hook-returned] the platform's entry is back in its place" "$(q "${TGT}" count "${M0}" "${MOVED}")" 1
same "[moved-platform-hook-returned] the moved one stays" "$(q "${TGT}" count "${UNDECLARED}" "${MOVED}")" 1
same "[moved-platform-hook-returned] and the output names it" "$(lines "${OUT}" "kept, ${EXTRA_LINE}" "[${UNDECLARED}] ${MOVED}")" 1
same "[moved-platform-hook-returned] the entry with a timeout is there once" "$(q "${TGT}" count "${LAST_M}" "${TIMED}")" 1
same "[moved-platform-hook-returned] without the timeout" "$(q "${TGT}" with-key timeout)" 0
same "[moved-platform-hook-returned] and the output names it as reset" "$(lines "${OUT}" "${RESET_LINE}[${LAST_M}] ${TIMED}")" 1

# By the step itself: run 1 writes the entry and saves its list, and run 2 has a template
# without that entry. The extra registration is the same script under another matcher.
start_drop "[dropped-entry-removed]" dropped-entry
OUT="$(rehome "${WS}" "${TGT}" --source-repo "${SHORT}")"
same "[dropped-entry-removed] the entry that the template dropped is gone" "$(q "${TGT}" count "${M0}" "${FIRST}")" 0
same "[dropped-entry-removed] and the output names it" "$(lines "${OUT}" "${RESET_LINE}[${M0}] ${FIRST}")" 1
same "[dropped-entry-removed] the operator's hook is still there" "$(q "${TGT}" count Bash "${MY_HOOK}")" 1
same "[dropped-entry-removed] so is the extra registration" "$(q "${TGT}" count "${UNDECLARED}" "${FIRST}")" 1
# Beside it, with a list written by hand: a script that no longer ships.
start retired-entry
RETIRED="${WS}/.claude/hooks/block-retired-fixture.sh"
seed_state "${WS}" "[[\"${M0}\", \"block-retired-fixture.sh\"]]"
seed "${TGT}" "${WS}"
edit "${TGT}" add "${M0}" "${RETIRED}"
OUT="$(rehome "${WS}" "${TGT}")"
same "[dropped-entry-removed] a retired script whose pair is in the saved list is gone" "$(q "${TGT}" count "${M0}" "${RETIRED}")" 0
same "[dropped-entry-removed] and the output names that one too" "$(lines "${OUT}" "${RESET_LINE}[${M0}] ${RETIRED}")" 1

start_drop "[dry-run-names-kept]" dry-run
BYTES="$(sha "${TGT}")"; RECORD="$(sha "${ST}")"; COPIES="$(copies "${TGT}")"
OUT="$(rehome "${WS}" "${TGT}" --source-repo "${SHORT}" --dry-run)"
same "[dry-run-names-kept] the preview names the operator's hook as kept" "$(lines "${OUT}" "[dry-run] kept, " "[Bash] ${MY_HOOK}")" 1
same "[dry-run-names-kept] and the extra registration" "$(lines "${OUT}" "[dry-run] kept, " "[${UNDECLARED}] ${FIRST}")" 1
same "[dry-run-names-kept] and the dropped entry as one that would go" "$(lines "${OUT}" "[dry-run] " "${RESET_LINE}[${M0}] ${FIRST}")" 1
same "[dry-run-names-kept] the settings file has the same bytes" "$(sha "${TGT}")" "${BYTES}"
same "[dry-run-names-kept] the install record has the same bytes" "$(sha "${ST}")" "${RECORD}"
same "[dry-run-names-kept] there is no new copy" "$(copies "${TGT}")" "${COPIES}"

# A plain re-run of the installer rebuilds the record. In this small workspace it then exits
# 1, because most of an install is not there. The marker shows whether it was rebuilt at all:
# without that, the list proves nothing.
start rebuild
seed_state "${WS}" "[[\"${M0}\", \"${S0}\"], [\"${LAST_M}\", \"${LAST_S}\"]]"
PAIRS="$(q "${ST}" top hook_wiring_pairs)"
RC=0
OUT="$(run_setup --init-only-state --workspace-root "${WS}")" || RC=$?
MARKER="$(q "${ST}" top kept_marker)"
same "[saved-list-survives-rebuild] the record was rebuilt: it reads as JSON and its marker is gone" \
  "$(q "${ST}" valid) ${MARKER:-gone}" "yes gone" "rc=${RC} out=${OUT}"
if [ -z "${MARKER}" ]; then
  same "[saved-list-survives-rebuild] the saved list is the same after it" "$(q "${ST}" top hook_wiring_pairs)" "${PAIRS}"
else
  report "[saved-list-survives-rebuild] the saved list is the same after it" 0 "not shown: the record was never rebuilt"
fi

printf '\nCase 12: a run with nothing to add or take out writes nothing, whatever the order\n'
start_drop "[second-run-same]" second-run
OUT="$(rehome "${WS}" "${TGT}" --source-repo "${SHORT}")"
BYTES="$(sha "${TGT}")"; COPIES="$(copies "${TGT}")"
OUT="$(rehome "${WS}" "${TGT}" --source-repo "${SHORT}")"
same "[second-run-same] the settings file has the same bytes" "$(sha "${TGT}")" "${BYTES}"
same "[second-run-same] the operator's hook is there once" "$(q "${TGT}" count Bash "${MY_HOOK}")" 1
same "[second-run-same] the output says unchanged" "$(lines "${OUT}" "unchanged (idempotent re-run)")" 1
same "[second-run-same] there is no new copy" "$(copies "${TGT}")" "${COPIES}"
# The same entries in another order.
edit "${TGT}" front "${MY_HOOK}"
same "[second-run-same] fixture: the operator's group is in front" "$(q "${TGT}" first-command)" "${MY_HOOK}"
BYTES="$(sha "${TGT}")"
OUT="$(rehome "${WS}" "${TGT}" --source-repo "${SHORT}")"
same "[second-run-same] with the operator's group in front the bytes stay the same" "$(sha "${TGT}")" "${BYTES}"
same "[second-run-same] and there is no new copy" "$(copies "${TGT}")" "${COPIES}"
# A platform entry that is there twice is a change.
TWICE="${WS}/.claude/hooks/${LAST_S}"
edit "${TGT}" twice "${LAST_M}" "${TWICE}"
same "[second-run-same] fixture: one platform entry is there twice" "$(q "${TGT}" count "${LAST_M}" "${TWICE}")" 2
OUT="$(rehome "${WS}" "${TGT}" --source-repo "${SHORT}")"
same "[second-run-same] a doubled platform entry is there once again" "$(q "${TGT}" count "${LAST_M}" "${TWICE}")" 1

printf '\nCase 13: no copy is ever overwritten\n'
# two_changes — two runs that each change something: the first on the operator's hook alone,
# the second on a list that lacks one platform group. BEFORE1 and BEFORE2 keep the bytes.
two_changes() {
  BEFORE1="${TGT}.before-run-1"; BEFORE2="${TGT}.before-run-2"
  edit "${TGT}" add Bash "${MY_HOOK}"
  cp "${TGT}" "${BEFORE1}"
  OUT="$(rehome "${WS}" "${TGT}")"
  edit "${TGT}" all-but "${LAST_M}"
  cp "${TGT}" "${BEFORE2}"
  OUT="$(rehome "${WS}" "${TGT}")"
}
start first-copy
two_changes
same "[first-backup-survives] .pmo-bak has the bytes from before run 1" "$(sha "${TGT}.pmo-bak")" "$(sha "${BEFORE1}")"
same "[first-backup-survives] one dated copy has those from before run 2" "$(dated_like "${TGT}" "${BEFORE2}")" 1
same "[first-backup-survives] there are two copies" "$(copies "${TGT}")" 2
# An older version of the step left a copy.
start older-copy
printf 'an older copy\n' > "${TGT}.pmo-bak"
two_changes
same "[first-backup-survives] an older .pmo-bak keeps its text" "$(cat "${TGT}.pmo-bak")" "an older copy"
same "[first-backup-survives] one dated copy has the bytes from before run 1" "$(dated_like "${TGT}" "${BEFORE1}")" 1
same "[first-backup-survives] another has those from before run 2" "$(dated_like "${TGT}" "${BEFORE2}")" 1
same "[first-backup-survives] there are three copies" "$(copies "${TGT}")" 3

# The settings file is a link into another folder, and the file behind it has mode 640.
start settings-link
BEHIND="${SBX}/settings-link/dotfiles/settings.json"
mkdir -p "${SBX}/settings-link/dotfiles"
printf '{"model": "opus"}\n' > "${BEHIND}"
chmod 640 "${BEHIND}"
ln -s "${BEHIND}" "${TGT}"
OUT="$(rehome "${WS}" "${TGT}")"
same "[settings-link-kept] the settings file is still a link" "$(if [ -L "${TGT}" ]; then echo link; fi)" "link"
same "[settings-link-kept] the file behind it has the new list" "$(q "${BEHIND}" registrations)" "${EXP_REGS}"
same "[settings-link-kept] and still mode 640" \
  "$(python3 -c 'import os, sys; print(oct(os.stat(sys.argv[1]).st_mode & 0o777))' "${BEHIND}")" "0o640"
LEFT=0
for f in "${SBX}/settings-link/home/.pmo-tmp-"* "${SBX}/settings-link/dotfiles/.pmo-tmp-"*; do
  if [ -e "${f}" ]; then LEFT=$((LEFT + 1)); fi
done
same "[settings-link-kept] no temporary file is left in either folder" "${LEFT}" 0

printf '\nCase 14: a damaged settings file costs neither itself nor a copy\n'
# damaged NAME WHAT TEXT — a settings file with TEXT beside an older copy, one real run and
# one preview.
damaged() {
  start "$1"
  printf '%s' "$3" > "${TGT}"
  printf 'an older copy\n' > "${TGT}.pmo-bak"
  RC=0; OUT="$(rehome "${WS}" "${TGT}")" || RC=$?
  same "[damaged-target-untouched] $2: exit 74" "${RC}" 74 "out=${OUT}"
  RC=0; OUT="$(rehome "${WS}" "${TGT}" --dry-run)" || RC=$?
  same "[damaged-target-untouched] $2: exit 74 with --dry-run" "${RC}" 74 "out=${OUT}"
  same "[damaged-target-untouched] $2: the settings file is unchanged" "$(cat "${TGT}")" "$3"
  same "[damaged-target-untouched] $2: the older copy is unchanged" "$(cat "${TGT}.pmo-bak")" "an older copy"
  same "[damaged-target-untouched] $2: there is no other copy" "$(copies "${TGT}")" 1
}
damaged cut-off "cut-off JSON" '{"hooks": {"PreToolUse": ['
damaged wrong-shape "a hooks value of the wrong type" '{"hooks": []}'

printf '\nCase 15: a missing install record does not stop the step, and the step never makes one\n'
# no_record NAME WHAT — the run that both halves share, on a list with one shipped script
# under the extra matcher. The caller has made the workspace and set WS and TGT.
no_record() {
  EXTRA="${WS}/.claude/hooks/${S0}"
  edit "${TGT}" add "${UNDECLARED}" "${EXTRA}"
  RC=0; OUT="$(rehome "${WS}" "${TGT}")" || RC=$?
  same "[record-missing] $1: exit 0" "${RC}" 0 "out=${OUT}"
  same "[record-missing] $1: a warning says so" "$(lines "${OUT}" "WARN: " "the install record " "cannot be read")" 1
  same "[record-missing] $1: the extra registration stays" "$(q "${TGT}" count "${UNDECLARED}" "${EXTRA}")" 1
  same "[record-missing] $1: and the output names it" "$(lines "${OUT}" "kept, ${EXTRA_LINE}" "[${UNDECLARED}] ${EXTRA}")" 1
  same "[record-missing] $1: the platform's entries are complete beside it" "$(q "${TGT}" registrations)" "$((EXP_REGS + 1))"
}
WS="${SBX}/no-record/ws"; TGT="${SBX}/no-record/home/settings.json"
make_ws "${WS}"
no_record "no record"
same "[record-missing] no record: the run made none" "$(if [ -e "${WS}/.claude/.workspace-setup.state" ]; then echo made; else echo none; fi)" "none"
WS="${SBX}/damaged-record/ws"; TGT="${SBX}/damaged-record/home/settings.json"
make_ws "${WS}"
printf 'this is not json' > "${WS}/.claude/.workspace-setup.state"
no_record "a record that is not JSON"
same "[record-missing] a record that is not JSON: it keeps its bytes" "$(cat "${WS}/.claude/.workspace-setup.state")" "this is not json"

printf '\nCase 16: one workspace never decides about the entries of another\n'
# The workspace was moved: its old folder never existed here, and the folder that would
# hold it does.
start moved-workspace
seed "${TGT}" "${WS} Old"
same "[moved-workspace-cleaned] fixture: every entry points to the old folder" "$(q "${TGT}" under "${WS} Old/")" "${EXP_REGS}"
OUT="$(rehome "${WS}" "${TGT}")"
same "[moved-workspace-cleaned] no entry points to the old folder" "$(q "${TGT}" under "${WS} Old/")" 0
same "[moved-workspace-cleaned] the list holds the template's entries and no other" "$(q "${TGT}" registrations)" "${EXP_REGS}"

# A complete list that also holds the entries of three other workspaces: AWAY, whose parent
# folder does not exist, as on a drive that is not mounted; NEAR, which is there but never
# got one script; and BARE, which is there with nothing in it.
start unreachable
AWAY="${SBX}/unreachable/no-such-drive/ws"
NEAR="${SBX}/unreachable/near"
BARE="${SBX}/unreachable/bare"
mkdir -p "${NEAR}/.claude/hooks" "${BARE}"
for h in "${REPO_ROOT}/core/hooks/"*.sh; do
  if [ "$(basename "${h}")" != "${S0}" ]; then cp "${h}" "${NEAR}/.claude/hooks/"; fi
done
chmod +x "${NEAR}/.claude/hooks/"*.sh
seed "${TGT}" "${WS}"
seed "${TGT}" "${AWAY}"
seed "${TGT}" "${NEAR}"
seed "${TGT}" "${BARE}"
IDLE_NEAR="$(q "${TGT}" under "${NEAR}/.claude/hooks/${S0}")"
OUT="$(rehome "${WS}" "${TGT}")"
same "[unreachable-workspace-kept] every entry of the workspace that is out of reach stays" "$(q "${TGT}" under "${AWAY}/")" "${EXP_REGS}"
same "[unreachable-workspace-kept] each one is named as one that cannot run" "$(lines "${OUT}" "kept, ${IDLE_LINE}" "${AWAY}/")" "${EXP_REGS}"
same "[unreachable-workspace-kept] every entry of the workspace that lacks a script stays" "$(q "${TGT}" under "${NEAR}/")" "${EXP_REGS}"
same "[unreachable-workspace-kept] only those of that script are named as such" "$(lines "${OUT}" "kept, ${IDLE_LINE}" "${NEAR}/")" "${IDLE_NEAR}"
same "[unreachable-workspace-kept] every entry of the workspace without a hooks folder stays" "$(q "${TGT}" under "${BARE}/")" "${EXP_REGS}"
same "[unreachable-workspace-kept] and each one is named as kept" "$(lines "${OUT}" "kept, ${IDLE_LINE}" "${BARE}/")" "${EXP_REGS}"

# The same for three more that are only out of reach, so nobody can see whether their folder
# is gone: LINKED, whose path is a link to a target that cannot be reached; CLOSED, in a
# folder that this user may not search; and DRIVE, the top folder of a drive that is not
# mounted. DRIVE has the name that mktemp made up for this sandbox, and nothing is created
# under /Volumes. For root no folder is closed, so CLOSED is left out there.
start out-of-reach
LINKED="${SBX}/out-of-reach/linked"
CLOSED="${SBX}/out-of-reach/closed/ws"
DRIVE="/Volumes/$(basename "${SBX}")"
ln -s "${SBX}/out-of-reach/never-made" "${LINKED}"
mkdir -p "${SBX}/out-of-reach/closed"
seed "${TGT}" "${WS}"
seed "${TGT}" "${LINKED}"
seed "${TGT}" "${DRIVE}"
if [ "$(id -u)" != "0" ]; then seed "${TGT}" "${CLOSED}"; fi
# The permission is back before the first assertion, and so before the trap cleans up.
chmod 600 "${SBX}/out-of-reach/closed"
OUT="$(rehome "${WS}" "${TGT}")"
chmod 700 "${SBX}/out-of-reach/closed"
same "[unreachable-workspace-kept] every entry of the workspace behind a link without a target stays" "$(q "${TGT}" under "${LINKED}/")" "${EXP_REGS}"
same "[unreachable-workspace-kept] each one behind that link is named as kept" "$(lines "${OUT}" "kept, ${IDLE_LINE}" "${LINKED}/")" "${EXP_REGS}"
same "[unreachable-workspace-kept] every entry of the workspace on a drive that is not mounted stays" "$(q "${TGT}" under "${DRIVE}/")" "${EXP_REGS}"
same "[unreachable-workspace-kept] each one on that drive is named as kept" "$(lines "${OUT}" "kept, ${IDLE_LINE}" "${DRIVE}/")" "${EXP_REGS}"
if [ "$(id -u)" = "0" ]; then
  printf '  SKIP: %s\n' "[unreachable-workspace-kept] a folder that this user may not search: the suite runs as root, which may search every folder"
else
  same "[unreachable-workspace-kept] every entry of the workspace in a folder that this user may not search stays" "$(q "${TGT}" under "${CLOSED}/")" "${EXP_REGS}"
  same "[unreachable-workspace-kept] each one in that folder is named as kept" "$(lines "${OUT}" "kept, ${IDLE_LINE}" "${CLOSED}/")" "${EXP_REGS}"
fi

# Two workspaces, A and B, share one settings file.
start two-workspaces-b
WS_B="${WS}"; ST_B="${ST}"
start two-workspaces-a
OUT="$(rehome "${WS}" "${TGT}")"
list_saved "[two-workspaces] A:" "${ST}"
OUT="$(rehome "${WS_B}" "${TGT}")"
list_saved "[two-workspaces] B:" "${ST_B}"
same "[two-workspaces] A's entries are complete" "$(q "${TGT}" under "${WS}/")" "${EXP_REGS}"
same "[two-workspaces] B's entries are complete" "$(q "${TGT}" under "${WS_B}/")" "${EXP_REGS}"
BYTES="$(sha "${TGT}")"; COPIES="$(copies "${TGT}")"
OUT="$(rehome "${WS}" "${TGT}")"
OUT="$(rehome "${WS_B}" "${TGT}")"
same "[two-workspaces] another run in each leaves the same bytes" "$(sha "${TGT}")" "${BYTES}"
same "[two-workspaces] and no new copy" "$(copies "${TGT}")" "${COPIES}"
OUT="$(rehome "${WS}" "${TGT}" --source-repo "${SHORT}")"
same "[two-workspaces] A's dropped entry is gone" "$(q "${TGT}" count "${M0}" "${WS}/.claude/hooks/${S0}")" 0
same "[two-workspaces] B's is still there" "$(q "${TGT}" count "${M0}" "${WS_B}/.claude/hooks/${S0}")" 1

printf '\nCase 17: the suite itself stays in its sandbox\n'
# The refresh in case 9 writes a hook snapshot into the config folder, so it shows which
# config folder the installer used.
SNAPSHOTS="$(find "${SBX}/config/hook-bundle-backups" -name MANIFEST.tsv 2>/dev/null | wc -l | tr -d ' ')"
[ "${SNAPSHOTS:-0}" -ge 1 ] && report "[suite-isolated] the hook snapshot is in the sandbox config folder" 1 \
  || report "[suite-isolated] the hook snapshot is in the sandbox config folder" 0 "snapshots=${SNAPSHOTS}"
STRAY="$(ls -A "${SBX}/home/.config/pmo-platform" 2>/dev/null)"
[ -z "${STRAY}" ] && report "[suite-isolated] nothing is under the home folder's default config folder" 1 \
  || report "[suite-isolated] nothing is under the home folder's default config folder" 0 "found: ${STRAY}"
# The search text is built from two pieces, so these lines do not count themselves.
USES='${SET'; USES="${USES}UP}"
STARTS="$(grep -c -F -- "${USES}" "${SCRIPT_DIR}/$(basename "$0")")"
[ "${STARTS}" = "1" ] && report "[suite-isolated] the installer is started on exactly one line of this file" 1 \
  || report "[suite-isolated] the installer is started on exactly one line of this file" 0 "lines=${STARTS}"

printf '\nTotal: %d  PASS: %d  FAIL: %d\n' "$((PASS + FAIL))" "${PASS}" "${FAIL}"
[ "${FAIL}" -eq 0 ] || exit 1
exit 0
