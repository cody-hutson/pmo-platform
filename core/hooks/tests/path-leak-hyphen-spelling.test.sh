#!/bin/bash
# tests/path-leak-hyphen-spelling.test.sh — end-to-end proof that both filing hooks stop
# the hyphen-encoded spelling of a home path, paired with a clean control, a marker
# control and a private-destination control.
#
# Both hooks run IN PLACE, so every dependency resolves exactly as the layout under test
# provides it: the source tree, or the deployed sandbox that setup-ci-layout.sh builds.
# Each hook's own mode file is saved and restored. Every input a hook reads from its
# environment is pinned into a sandbox: HOME and the platform config root (a synthetic
# tracker map, and no platform-config.toml, so the security-class master gate stays on);
# the workspace root and the payload cwd (the workspace-scope gate is in scope, and no
# real Organization record is read); and the needle list (empty). The bypass and
# scope-guard overrides are unset. Every account name is synthetic.
#
# The two body-file cases assert whichever body reader the tree carries. Without the
# shared hosted-body reader, each hook's inline arm reads the --body-file argument as
# text, so a clean body file staged under a hyphen-encoded-home directory trips both
# hooks: a known over-match, since the path is never published. With the reader, the
# argument is resolved, only the file's clean content is scanned, and neither hook fires.
#
# Summary line matches the test-runner contract: "Total: N  PASS: N  FAIL: N".

set -u

HOOK_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
GH_HOOK="${HOOK_DIR}/block-gh-path-leak.sh"
SEG_HOOK="${HOOK_DIR}/block-scope-segregation.sh"
GH_MODE="${HOOK_DIR}/.gh-path-leak-mode"
SEG_MODE="${HOOK_DIR}/.scope-segregation-mode"
GH_RULE="BLOCK-GH-PATH-001"
SEG_RULE="BLOCK-SCOPE-SEG-004"
JQ="/usr/bin/jq"

for h in "$GH_HOOK" "$SEG_HOOK"; do
  [ -f "$h" ] || { echo "FAIL: hook missing at $h"; echo "Total: 1  PASS: 0  FAIL: 1"; exit 1; }
done

SB="$(mktemp -d)"
ORIG_GH="";  [ -f "$GH_MODE" ]  && ORIG_GH="$(/bin/cat "$GH_MODE")"
ORIG_SEG=""; [ -f "$SEG_MODE" ] && ORIG_SEG="$(/bin/cat "$SEG_MODE")"
cleanup() {
  if [ -n "$ORIG_GH" ];  then /usr/bin/printf '%s' "$ORIG_GH"  > "$GH_MODE";  else /bin/rm -f "$GH_MODE";  fi
  if [ -n "$ORIG_SEG" ]; then /usr/bin/printf '%s' "$ORIG_SEG" > "$SEG_MODE"; else /bin/rm -f "$SEG_MODE"; fi
  [ -n "${SB:-}" ] && /bin/rm -rf "$SB"
}
trap cleanup EXIT

/bin/mkdir -p "${SB}/.config/pmo-platform" "${SB}/Claude"
/bin/cat > "${SB}/.config/pmo-platform/operator.toml" <<'TOML'
[identity]
operator_name = "Test Operator"
[trackers.work]
id = "work"
platform = "jira"
identifier = "PROJ"
scope = "private"
[trackers.personal]
id = "personal"
platform = "github-issues"
identifier = "owner/public-repo"
scope = "public"
TOML
: > "${SB}/needles.txt"

# One synthetic account name, encoded the way a harness names a directory after a path.
SYN="realop"
ENC_MAC="-Users-${SYN}-Claude-pmo-platform"
ENC_LNX="-home-${SYN}-work-repo"
ENC_WSL="-mnt-c-Users-${SYN}-Claude-x"
MAC_BODY="see ~/.claude/projects/${ENC_MAC}/notes"
CLEAN_BODY="see path-leak-scan-reads-every-home-path-spelling"
BF="${SB}/${ENC_MAC}/scratchpad/body.md"
/bin/mkdir -p "${BF%/*}"
/usr/bin/printf 'generic status update\n' > "$BF"

PASS=0; FAIL=0
pass() { /usr/bin/printf 'PASS: %s\n' "$1"; PASS=$((PASS + 1)); }
fail() { /usr/bin/printf 'FAIL: %s\n  %s\n' "$1" "$2"; FAIL=$((FAIL + 1)); }

# Precondition: the sandbox path carries no home segment, so only a case's own text can
# trip a hook.
case "$SB" in
  */Users/*|*/home/*|*-Users-*|*-home-*) fail "precondition: sandbox path carries no home segment" "SB=${SB}" ;;
  *) pass "precondition: sandbox path carries no home segment" ;;
esac

# run <name> <hook> <mode> <command> <expected-exit> <hit|none> [stderr-ERE]
run() {
  local name="$1" hook="$2" mode="$3" cmd="$4" exp="$5" want="$6" pat="${7:-}"
  local rule mfile payload err rc=0 why=""
  if [ "$hook" = "$SEG_HOOK" ]; then rule="$SEG_RULE"; mfile="$SEG_MODE"; else rule="$GH_RULE"; mfile="$GH_MODE"; fi
  /usr/bin/printf '%s' "$mode" > "$mfile"
  payload="$("$JQ" -n --arg c "$cmd" --arg d "${SB}/Claude" '{tool_name:"Bash",tool_input:{command:$c},cwd:$d}')"
  err="$(/usr/bin/printf '%s' "$payload" | /usr/bin/env -u CLAUDE_HOOK_BYPASS -u PMO_SCOPE_GUARD_ROOT \
    HOME="$SB" CLAUDE_WORKSPACE_ROOT="${SB}/Claude" PMO_PLATFORM_CONFIG_ROOT="${SB}/.config/pmo-platform" \
    PMO_LOCALIZED_NEEDLES="${SB}/needles.txt" /bin/bash "$hook" 2>&1 >/dev/null)" || rc=$?
  [ "$rc" = "$exp" ] || why="exit ${rc}, wanted ${exp}"
  if [ "$want" = hit ]; then
    /usr/bin/grep -qF -- "$rule" <<<"$err" || why="${why:+${why}; }${rule} absent"
  else
    ! /usr/bin/grep -qF -- "$rule" <<<"$err" || why="${why:+${why}; }${rule} present"
  fi
  if [ -n "$pat" ]; then
    /usr/bin/grep -qE -- "$pat" <<<"$err" || why="${why:+${why}; }[${pat}] absent"
  fi
  if [ -z "$why" ]; then pass "$name"; else fail "$name" "${why} | stderr: ${err}"; fi
}

echo "===== block-gh-path-leak.sh ====="
run "gh enforce: hyphen -Users- body BLOCKED"        "$GH_HOOK" enforce "gh issue create --title T --body '${MAC_BODY}'" 2 hit
run "gh warn: hyphen -Users- body WARNs, not blocks" "$GH_HOOK" warn    "gh issue create --title T --body '${MAC_BODY}'" 0 hit 'WARN \(would-block'
run "gh enforce: hyphen -home- body BLOCKED"         "$GH_HOOK" enforce "gh issue create --title T --body 'ref ${ENC_LNX}/output'" 2 hit
run "gh enforce: root-prefixed WSL home BLOCKED"     "$GH_HOOK" enforce "gh issue create --title T --body 'ref ${ENC_WSL}/output'" 2 hit
run "gh enforce: same body + marker ALLOWED"         "$GH_HOOK" enforce "gh issue create --title T --body '${MAC_BODY}  # path-leak: allow'" 0 none
run "gh enforce: kebab -home- slug ALLOWED"          "$GH_HOOK" enforce "gh issue create --title T --body '${CLEAN_BODY}'" 0 none
if /usr/bin/grep -qF hosted_body_extract "$GH_HOOK"; then
  run "gh enforce: clean body file under a hyphen-home dir ALLOWED (reader resolves the operand)" "$GH_HOOK" enforce "gh issue create --title T --body-file ${BF}" 0 none
else
  run "gh enforce: clean body file under a hyphen-home dir BLOCKED (inline arm reads the operand: known over-match)" "$GH_HOOK" enforce "gh issue create --title T --body-file ${BF}" 2 hit
fi

echo "===== block-scope-segregation.sh ====="
run "seg warn: hyphen -Users- body to PUBLIC BLOCKED (always-block)" "$SEG_HOOK" warn    "gh issue create --repo owner/public-repo --title T --body '${MAC_BODY}'" 2 hit
run "seg enforce: hyphen -home- body to PUBLIC BLOCKED"              "$SEG_HOOK" enforce "gh issue create --repo owner/public-repo --title T --body 'ref ${ENC_LNX}/output'" 2 hit
run "seg warn: same body + marker ALLOWED"                           "$SEG_HOOK" warn    "gh issue create --repo owner/public-repo --title T --body '${MAC_BODY}  # path-leak: allow'" 0 none
run "seg warn: kebab -home- slug to PUBLIC ALLOWED"                  "$SEG_HOOK" warn    "gh issue create --repo owner/public-repo --title T --body '${CLEAN_BODY}'" 0 none
run "seg enforce: hyphen body to PRIVATE ALLOWED (content scan needs a non-private scope)" "$SEG_HOOK" enforce "gh issue create --repo PROJ --title T --body '${MAC_BODY}'" 0 none
if /usr/bin/grep -qF hosted_body_extract "$SEG_HOOK"; then
  run "seg warn: clean body file under a hyphen-home dir to PUBLIC ALLOWED (reader resolves the operand)" "$SEG_HOOK" warn "gh issue create --repo owner/public-repo --title T --body-file ${BF}" 0 none
else
  run "seg warn: clean body file under a hyphen-home dir to PUBLIC BLOCKED (inline arm reads the operand: known over-match)" "$SEG_HOOK" warn "gh issue create --repo owner/public-repo --title T --body-file ${BF}" 2 hit
fi

echo ""
/usr/bin/printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
