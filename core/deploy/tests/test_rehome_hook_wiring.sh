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
#   6. an absent target is created; a backup is taken only when one already existed
#   7. --dry-run mutates nothing
#   8. an invalid existing target fails closed rather than silently replacing it
#   9. no OTHER flow performs the re-home (it writes outside the workspace root and
#      turns enforcement on, so it must stay an explicit operator act) — while still
#      SURFACING the command, or the enforcement point is undiscoverable
#  10. the suite's own isolation: the installer runs in one place, under a clean
#      environment whose home and config folder are in the sandbox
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

printf '\nCase 10: the suite itself stays in its sandbox\n'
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
