#!/bin/bash
# tests/ghsa-g9g6-primitive-fail-closed.test.sh — regression for GHSA-g9g6-28c9-vrx5.
#
# GHSA-g9g6: warn/enforce security hooks fail OPEN when a co-shipped INTERNAL primitive
# is absent — block-gh-path-leak.sh (path-leak-patterns.sh) and block-fragile-refs.sh
# (positional-issueref.awk) skipped their check on a missing primitive regardless of
# .mode, including enforce. The fix extends the GHSA-9cjm mode-coupled posture to the
# internal primitives: enforce fails CLOSED (exit 2), warn/off degrade (exit 0), and a
# missing/stale/corrupt dep-resolve.sh fails closed at the readability+bash -n guard.
#
# PreToolUse exit contract: 2 = BLOCK (fail-closed) · 0 = allow · anything else = NON-
# blocking (fail-OPEN). Every "fail-closed" assertion below therefore demands EXACTLY 2.
#
# COORDINATION (milestone #271, separate release hub — do not duplicate here):
#   #3407 adds the comprehensive glob-derived fail-closed negative-dependency test across
#         ALL hooks; this file is the focused internal-primitive slice it should absorb.
#   #3410 extends the hook-registry check to a sourced-lib deploy-completeness closure +
#         a LIB-MISSING fail-closed test. This file asserts runtime behavior, not the
#         deploy-completeness gate — the two are complementary.
#
# #8332 (the hosted-body reader): block-gh-path-leak reads the posted body through the
# co-shipped lib/hosted-body.sh and scans it with lib/memory-ref-patterns.sh as well;
# block-scope-segregation reads through the first. Both libs are copied by default, and the
# reader's faults are injected here: its own pinned awk replaced by /usr/bin/false, a
# malformed `gh api --input` payload, a lib that parses yet reports ok with nothing read
# (caught by the canary), and each lib absent. Expected: path-leak exits 2 under enforce and
# 0 under warn; scope-seg exits 2 under enforce and 0 under warn (SEG-002) — never 1.
#
# Self-contained: builds its own throwaway HOOK_DIR per case (never touches the shared
# sandbox / live ~/Claude/.claude), so it runs identically in the source checkout and in
# the setup-ci-layout.sh deployed sandbox. bash 3.2-safe.

set -u

HOOK_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
JQ=/usr/bin/jq
PASS=0
FAIL=0

# Resolve the source files we materialize into each throwaway layout. The primitive
# resolves co-located first (deployed/sandbox), then the source-repo fallback — the SAME
# resolution order block-gh-path-leak.sh itself uses, so this test works in both layouts.
SRC_FRAG="${HOOK_DIR}/block-fragile-refs.sh"
SRC_GHPL="${HOOK_DIR}/block-gh-path-leak.sh"
SRC_DEPLIB="${HOOK_DIR}/lib/dep-resolve.sh"
SRC_AWK="${HOOK_DIR}/lib/positional-issueref.awk"
SRC_PATTERNS="${HOOK_DIR}/lib/fragile-ref-patterns.sh"
SRC_PRIM="${HOOK_DIR}/path-leak-patterns.sh"
[ -f "$SRC_PRIM" ] || SRC_PRIM="${HOOK_DIR}/../deploy/tools/path-leak-patterns.sh"
# The reference-durability path allowlist is a REQUIRED runtime surface for
# block-fragile-refs, not an optional extra: with it unreachable the hook fails closed on
# every in-scope write, so the CLEAN -> ALLOW controls below would fail for a reason no
# case names — the vacuous-control failure this suite exists to prevent, in the same shape
# the $patterns default already guards against. Same resolution order as SRC_PRIM:
# co-located deployed/sandbox form first (${HOOK_DIR}/.. is the hook's own contract), then
# the source-repo fallback.
SRC_ALLOWLIST="${HOOK_DIR}/../reference-durability-allowlist.txt"
[ -f "$SRC_ALLOWLIST" ] || SRC_ALLOWLIST="${HOOK_DIR}/../config/allowlists/reference-durability-allowlist.txt"

# The hosted-body reader and the memory-reference shape (#8332), and the scope-segregation
# hook that also reads through the reader. Copied by default, so every pre-existing gh case
# reaches the rule it names instead of failing closed at the libs gate — a control that
# blocked there would pass for a reason no case names.
SRC_SS="${HOOK_DIR}/block-scope-segregation.sh"
SRC_HB="${HOOK_DIR}/lib/hosted-body.sh"
SRC_MR="${HOOK_DIR}/lib/memory-ref-patterns.sh"
# The tracker parser the scope-segregation hook sources to read its [trackers.<id>] blocks.
# The hook loads it from its own lib/ with no source-repo fallback, so a layout without it
# fails closed with LIB-MISSING on every filing verb, before any rule a case names.
SRC_TC="${HOOK_DIR}/lib/tracker-config.sh"

for req in "$SRC_FRAG" "$SRC_GHPL" "$SRC_DEPLIB" "$SRC_AWK" "$SRC_PATTERNS" "$SRC_PRIM" "$SRC_ALLOWLIST" "$SRC_SS" "$SRC_HB" "$SRC_MR" "$SRC_TC"; do
  if [ ! -f "$req" ]; then
    echo "FAIL: required source missing: $req" >&2
    echo "Total: 1  PASS: 0  FAIL: 1"
    exit 1
  fi
done

# Mode-file names, DERIVED from the hook sources rather than hardcoded. Each hook reads
# whichever file its own MODE_FILE names and ignores the rest, so writing the requested
# mode into every declared name drives all of them without per-hook knowledge.
#
# This is not defensive tidying. This file writes only `.mode` historically, and the
# moment one hook moved to its own mode file every `enforce` case here resolved that
# hook's in-script default instead — five assertions silently stopped testing what they
# name. The empty-set guard below exists for the same reason: if the derivation returns
# nothing, no mode is written anywhere and the enforce cases become default cases that
# still report PASS.
MODE_FILE_NAMES="$(sed -nE 's/^readonly MODE_FILE="\$\{HOOK_DIR\}\/([^"]+)".*/\1/p' "$HOOK_DIR"/*.sh 2>/dev/null | sort -u | tr '\n' ' ')"
if [ -z "$(printf '%s' "$MODE_FILE_NAMES" | tr -d '[:space:]')" ]; then
  echo "FAIL: no mode-file names derived from ${HOOK_DIR}/*.sh — every enforce case below would silently test the in-script default. Check the MODE_FILE declaration shape." >&2
  echo "Total: 1  PASS: 0  FAIL: 1"
  exit 1
fi

# build_layout <dir> <mode> <awk:0|1|empty|trunc> <primitive:0|1|empty> <deplib: ok|stale|trunc|noop>
#              [patterns: 1|0|empty|trunc|badsyntax|badere|nopred]   (default 1 = present and valid)
#              [allowlist: 1|0]              (default 1 = present)
#              [hosted-body: 1|0|awkfalse|broken]   (default 1 = present and valid)
#              [memory-ref: 1|0]             (default 1 = present)
# The 6th argument is the co-shipped detector-constant lib (lib/fragile-ref-patterns.sh).
# It defaults to PRESENT so every pre-existing case keeps testing the primitive it names —
# a case that omitted it would fail closed at the constants gate and pass for the wrong
# reason, which is the vacuous-control failure this suite exists to prevent.
#
# The 7th is the path allowlist, and it defaults to PRESENT for exactly the same reason.
# It is written to <dir>/.. rather than <dir> because the hook resolves it at
# ${HOOK_DIR}/.., alongside the other hook-tier allowlists. <dir> is rebuilt per case but
# its parent is the shared WORK root, so the allowlist persists across cases; that is
# correct here, since every case in this suite means to exercise a MISSING PRIMITIVE
# against an otherwise-complete runtime surface. A case that wants the allowlist absent
# passes 0 and gets it removed.
#
# The 8th and 9th are the #8332 libs, present by default for the same reason as the 6th.
# `awkfalse` swaps the reader's own pinned awk (its `_HB_AWK=` line) for /usr/bin/false;
# `broken` appends an extractor that reports ok with nothing read, which only the canary
# can tell from a clean empty body.
build_layout() {
  local d="$1" mode="$2" awk="$3" prim="$4" deplib="$5" patterns="${6:-1}" allowlist="${7:-1}" hb="${8:-1}" mr="${9:-1}"
  rm -rf "$d"; mkdir -p "$d/lib"
  case "$allowlist" in
    1)     cp "$SRC_ALLOWLIST" "$d/../reference-durability-allowlist.txt" ;;
    empty) : > "$d/../reference-durability-allowlist.txt" ;;   # present, zero active entries
    0)     rm -f "$d/../reference-durability-allowlist.txt" ;;
  esac
  cp "$SRC_FRAG" "$SRC_GHPL" "$SRC_SS" "$d/"
  cp "$SRC_TC" "$d/lib/tracker-config.sh"
  case "$hb" in
    1)        cp "$SRC_HB" "$d/lib/hosted-body.sh" ;;
    awkfalse) /usr/bin/sed 's#^_HB_AWK=/usr/bin/awk$#_HB_AWK=/usr/bin/false#' "$SRC_HB" > "$d/lib/hosted-body.sh" ;;
    broken)   { /bin/cat "$SRC_HB"
                printf '%s\n' 'hosted_body_extract() { HB_STATUS=ok; HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""; HB_FORMS=""; return 0; }'
              } > "$d/lib/hosted-body.sh" ;;
    # 0 = absent
  esac
  case "$mr" in
    1) cp "$SRC_MR" "$d/lib/memory-ref-patterns.sh" ;;
    # 0 = absent
  esac
  case "$patterns" in
    1)     cp "$SRC_PATTERNS" "$d/lib/fragile-ref-patterns.sh" ;;
    empty) : > "$d/lib/fragile-ref-patterns.sh" ;;                       # present-but-empty (constants unset)
    trunc) head -c 200 "$SRC_PATTERNS" > "$d/lib/fragile-ref-patterns.sh" ;;  # truncated mid-comment
    badsyntax) printf "LINK_RE='unterminated\n" > "$d/lib/fragile-ref-patterns.sh" ;;  # parse error
    badere) { /bin/cat "$SRC_PATTERNS"; printf "LINK_RE='('\n"; } > "$d/lib/fragile-ref-patterns.sh" ;;  # parses; LINK_RE is not a valid ERE
    nopred) # the constants WITHOUT is_durable: a stale copy deployed beside a newer hook
            /usr/bin/awk 'BEGIN{skip=0}
              /^is_durable\(\) \{/{skip=1}
              skip==0{print}
              skip==1 && /^\}/{skip=0}' "$SRC_PATTERNS" > "$d/lib/fragile-ref-patterns.sh" ;;
    # 0 = absent
  esac
  case "$deplib" in
    ok)    cp "$SRC_DEPLIB" "$d/lib/dep-resolve.sh" ;;
    stale) # valid lib WITHOUT deny_missing_primitive (a pre-fix / out-of-sync lib)
           /usr/bin/awk 'BEGIN{skip=0}
             /^deny_missing_primitive\(\) \{/{skip=1}
             skip==0{print}
             skip==1 && /^\}/{skip=0}' "$SRC_DEPLIB" > "$d/lib/dep-resolve.sh" ;;
    trunc) head -c 220 "$SRC_DEPLIB" > "$d/lib/dep-resolve.sh" ;;  # parse error
    noop)  cat > "$d/lib/dep-resolve.sh" <<'NOOP'
resolve_jq() { printf '%s' /usr/bin/jq; }
resolve_python3() { :; }
deny_missing_dep() { :; }
deny_missing_primitive() { :; }
NOOP
           ;;  # valid lib whose deny_ fns are silent no-ops (corrupt-lib shape)
  esac
  case "$awk" in
    1)     cp "$SRC_AWK" "$d/lib/positional-issueref.awk" ;;
    empty) : > "$d/lib/positional-issueref.awk" ;;           # present-but-empty (valid-no-op)
    trunc) head -20 "$SRC_AWK" > "$d/lib/positional-issueref.awk" ;;  # truncated
    # 0 = absent
  esac
  case "$prim" in
    1)     cp "$SRC_PRIM" "$d/path-leak-patterns.sh" ;;
    empty) : > "$d/path-leak-patterns.sh" ;;                 # present-but-empty (sources to nothing)
    # 0 = absent
  esac
  local mf
  for mf in $MODE_FILE_NAMES; do
    printf '%s\n' "$mode" > "$d/$mf"
  done
}

# assert <desc> <expected_exit> <hook_basename> <layout_dir> <json> [stderr_ere]
# The optional 6th argument is an ERE the hook's stderr must also match. It exists for the
# warn-mode arms, where the exit code alone cannot tell two cases apart: a gate that stood
# the hook down and a hook that ran and found nothing both exit 0, and only the notice
# separates them. With five arguments the verdict and its output are what they always were.
assert() {
  local desc="$1" exp="$2" hook="$3" d="$4" json="$5" must="${6:-}" rc ok=1
  printf '%s' "$json" | /bin/bash "$d/$hook" >/dev/null 2>"$d/_err"; rc=$?
  [ "$rc" = "$exp" ] || ok=0
  if [ -n "$must" ] && ! /usr/bin/grep -qE -- "$must" "$d/_err"; then ok=0; fi
  if [ "$ok" = 1 ]; then
    printf 'PASS: %s [exit %s]\n' "$desc" "$rc"; PASS=$((PASS + 1))
  else
    printf 'FAIL: %s [exit %s, want %s%s]\n  stderr: %s\n' "$desc" "$rc" "$exp" "${must:+ with stderr /$must/}" "$(head -1 "$d/_err")"; FAIL=$((FAIL + 1))
  fi
}

# assert_ss <desc> <expected_exit> <layout_dir> <json> [stderr_ere] — assert for
# block-scope-segregation. Its HOME is the suite's own sandbox home, whose operator.toml maps
# owner/public-repo as scope:public, so a filing there reaches the content scan. The tracker
# parser reads PMO_PLATFORM_CONFIG_ROOT ahead of HOME, so the root is pinned to the same
# directory: an inherited root would otherwise point the hook at another operator.toml.
assert_ss() {
  local desc="$1" exp="$2" d="$3" json="$4" must="${5:-}" rc ok=1
  printf '%s' "$json" | env HOME="$SSHOME" PMO_PLATFORM_CONFIG_ROOT="$SSHOME/.config/pmo-platform" /bin/bash "$d/block-scope-segregation.sh" >/dev/null 2>"$d/_err"; rc=$?
  [ "$rc" = "$exp" ] || ok=0
  if [ -n "$must" ] && ! /usr/bin/grep -qE -- "$must" "$d/_err"; then ok=0; fi
  if [ "$ok" = 1 ]; then
    printf 'PASS: %s [exit %s]\n' "$desc" "$rc"; PASS=$((PASS + 1))
  else
    printf 'FAIL: %s [exit %s, want %s%s]\n  stderr: %s\n' "$desc" "$rc" "$exp" "${must:+ with stderr /$must/}" "$(head -1 "$d/_err")"; FAIL=$((FAIL + 1))
  fi
}

# injected <file> <ERE> <desc> — a fault arm is only evidence when the fault is in the copy;
# a substitution that matched nothing would test the healthy reader under a fault's name.
injected() {
  if /usr/bin/grep -qE -- "$2" "$1"; then return 0; fi
  printf 'FAIL: %s [the fault was not injected: no /%s/ in the copy]\n' "$3" "$2"; FAIL=$((FAIL + 1))
  return 1
}

frag_json() { "$JQ" -nc --arg fp "/repo/core/standards/x.md" --arg c "$1" \
  '{tool_name:"Write",tool_input:{file_path:$fp,content:$c}}'; }
gh_json()   { "$JQ" -nc --arg c "$1" '{tool_name:"Bash",tool_input:{command:$c}}'; }

FRAGILE=$'# T\n\nWe fixed it in #42 last sprint.\n'   # bare positional #N, no L/V/U triggers
CLEAN=$'# T\n\nA clean durable doc, no fragile references.\n'
GHLEAK='gh issue create --title x --body "see /Users/victim/private/secret.md"'
NONGH='ls -la /tmp'

WORK="$(mktemp -d -t g9g6-fc.XXXXXX)"
trap 'rm -rf "$WORK"' EXIT
D="$WORK/hd"

# #8332 fixtures. The scope-segregation payloads are derived from GHLEAK at run time, so no
# added line carries a home-path literal; the malformed --input payload is a truncated object.
SSHOME="$WORK/sshome"
mkdir -p "$SSHOME/.config/pmo-platform"
printf '%s\n' '[trackers.personal]' 'id = "personal"' 'platform = "github-issues"' \
  'identifier = "owner/public-repo"' 'scope = "public"' > "$SSHOME/.config/pmo-platform/operator.toml"
SSLEAK="${GHLEAK/gh issue create/gh issue create --repo owner/public-repo}"
SSCLEAN='gh issue create --repo owner/public-repo --title x --body "generic status update"'
GHCLEAN='gh issue create --title x --body "generic status update"'
printf '{"body":' > "$WORK/bad-input.json"
GH_BADIN="gh api repos/owner/public-repo/issues/1/comments --input $WORK/bad-input.json"

echo "----- block-fragile-refs.sh (positional-issueref.awk) -----"
build_layout "$D" enforce 0 1 ok;    assert "enforce+classifier-absent+fragile -> FAIL-CLOSED"      2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 0 1 ok;    assert "enforce+classifier-absent+CLEAN -> FAIL-CLOSED"         2 block-fragile-refs.sh "$D" "$(frag_json "$CLEAN")"
build_layout "$D" warn    0 1 ok;    assert "warn+classifier-absent+fragile -> DEGRADE"              0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" off     0 1 ok;    assert "off+classifier-absent+fragile -> STAND DOWN"            0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 1 1 ok;    assert "enforce+classifier-present+fragile -> BLOCK (control)"  2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 1 1 ok;    assert "enforce+classifier-present+CLEAN -> ALLOW (no false-pos)" 0 block-fragile-refs.sh "$D" "$(frag_json "$CLEAN")"
build_layout "$D" enforce 1 1 stale; assert "enforce+STALE-lib(no helper) -> FAIL-CLOSED at guard"   2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 1 1 trunc; assert "enforce+TRUNCATED-lib -> FAIL-CLOSED at guard"          2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
# GHSA-g9g6 adversarial-review hardening: a PRESENT-but-empty/truncated classifier must not
# silently no-op (sources/runs to nothing) — it must fail closed in enforce like a missing one.
build_layout "$D" enforce empty 1 ok; assert "enforce+classifier-EMPTY(present) -> FAIL-CLOSED"       2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce trunc 1 ok; assert "enforce+classifier-TRUNCATED(present) -> FAIL-CLOSED"   2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" warn    empty 1 ok; assert "warn+classifier-EMPTY -> DEGRADE"                       0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
# A stale lib is MODE-COUPLED at the guard. The unconditional-deny posture this line used
# to assert was superseded: for a hook that HAS a mode surface, an unusable helper denies in
# enforce (the enforce arm two lines above) and degrades with a loud stderr notice in
# warn/off, because in those modes a rule match would not have blocked either. The recovery
# is unchanged — reinstall the bundle. The unconditional posture is retained, deliberately,
# on the always-enforce hooks that carry no mode surface; that floor is what makes degrading
# this cohort safe, and it is asserted in hook-fail-closed.test.sh section (6).
build_layout "$D" off     1 1 stale;  assert "off+STALE-lib -> DEGRADE at guard (mode-coupled)"       0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
# Caller-owns-exit: a lib whose deny_ fns are silent no-ops (corrupt-lib shape) must still
# fail closed in enforce — the exit-2 lives at the call site, not only inside the callee.
build_layout "$D" enforce 0 1 noop;   assert "enforce+NO-OP-deny lib+classifier-absent -> FAIL-CLOSED" 2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"

echo "----- block-fragile-refs.sh (fragile-ref-patterns.sh) -----"
# The detector constants are a co-shipped primitive with the same D6 posture as the
# classifier above, and a STRICTER warn/off behavior: every class reads its pattern from
# this lib, so there is no partial degrade to fall back to. An unset pattern is an EMPTY
# ERE, which matches every line — a broken constants lib inverts the detector rather than
# disabling it, so warn/off must stand the hook down entirely rather than let it run.
build_layout "$D" enforce 1 1 ok 0;    assert "enforce+constants-absent+fragile -> FAIL-CLOSED"        2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 1 1 ok 0;    assert "enforce+constants-absent+CLEAN -> FAIL-CLOSED"          2 block-fragile-refs.sh "$D" "$(frag_json "$CLEAN")"
build_layout "$D" warn    1 1 ok 0;    assert "warn+constants-absent -> STAND DOWN (no empty-ERE run)" 0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" off     1 1 ok 0;    assert "off+constants-absent -> STAND DOWN"                     0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
# PRESENT-but-unusable variants. `empty` and `trunc` both PARSE cleanly (the lib's head is
# all comments) and source to nothing, so they are caught by the constants-non-empty gate,
# not by `bash -n`. `badsyntax` is the complementary arm caught by `bash -n` before sourcing.
build_layout "$D" enforce 1 1 ok empty;     assert "enforce+constants-EMPTY(present) -> FAIL-CLOSED"     2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 1 1 ok trunc;     assert "enforce+constants-TRUNCATED(present) -> FAIL-CLOSED" 2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 1 1 ok badsyntax; assert "enforce+constants-PARSE-ERROR -> FAIL-CLOSED at bash -n" 2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" warn    1 1 ok empty;     assert "warn+constants-EMPTY -> STAND DOWN"                  0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
# PRESENT, PARSEABLE, NON-EMPTY — and still unusable. A constant that is valid bash but not a
# valid ERE passes `bash -n` and the non-empty test, and every detector's grep would exit 2 on
# it. The gate's ERE compile canary catches it once, before any detector, so it takes the same
# mode-coupled path as an absent lib: fail closed in enforce, stand down with the notice in
# warn — never a HOOK-ERROR block in warn, never read as "no findings". The warn arm asserts
# the notice, because a stood-down hook and a hook that ran and found nothing both exit 0.
build_layout "$D" enforce 1 1 ok badere; assert "enforce+invalid-ERE detector constant+CLEAN -> FAIL-CLOSED (detector cannot evaluate)" 2 block-fragile-refs.sh "$D" "$(frag_json "$CLEAN")" 'PRIMITIVE-MISSING'
build_layout "$D" warn    1 1 ok badere; assert "warn+invalid-ERE detector constant -> STAND DOWN with the PRIMITIVE-MISSING notice" 0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")" 'PRIMITIVE-MISSING'
# The scope predicate is_durable ships in the same file. A copy carrying the constants but not
# the predicate (a stale lib deployed beside a newer hook) must fail closed in enforce and
# stand down in warn: at the scope gate an undefined predicate would otherwise read every path
# as "not durable" and pass it unexamined.
build_layout "$D" enforce 1 1 ok nopred; assert "enforce+constants-present+predicate-ABSENT+CLEAN -> FAIL-CLOSED (stale lib)" 2 block-fragile-refs.sh "$D" "$(frag_json "$CLEAN")" 'PRIMITIVE-MISSING'
build_layout "$D" warn    1 1 ok nopred; assert "warn+constants-present+predicate-ABSENT -> STAND DOWN with the PRIMITIVE-MISSING notice" 0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")" 'PRIMITIVE-MISSING'
# CONTROL (specificity): the same layout with a VALID constants lib must reach the real
# detectors — BLOCK on a fragile payload, ALLOW on a clean one. Without this pair the cases
# above would pass for any hook that always exits 2.
build_layout "$D" enforce 1 1 ok 1;    assert "enforce+constants-present+fragile -> BLOCK (control)"    2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 1 1 ok 1;    assert "enforce+constants-present+CLEAN -> ALLOW (control)"      0 block-fragile-refs.sh "$D" "$(frag_json "$CLEAN")"

echo "----- block-fragile-refs.sh (reference-durability-allowlist.txt) -----"
# The path allowlist is the ONLY exemption mechanism for BLOCK-FRAGILE-REF-003 — the other
# three classes each carry a per-file override marker, the positional rule carries none. An
# unreachable allowlist therefore does not degrade that rule, it removes the sole escape
# from it, so the gate treats it like the co-shipped primitives above.
build_layout "$D" enforce 1 1 ok 1 0;     assert "enforce+allowlist-absent+fragile -> FAIL-CLOSED"        2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 1 1 ok 1 0;     assert "enforce+allowlist-absent+CLEAN -> FAIL-CLOSED"          2 block-fragile-refs.sh "$D" "$(frag_json "$CLEAN")"
build_layout "$D" warn    1 1 ok 1 0;     assert "warn+allowlist-absent+fragile -> DEGRADE"               0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" off     1 1 ok 1 0;     assert "off+allowlist-absent+fragile -> STAND DOWN"             0 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"

# EMPTY is deliberately NOT absent. Zero exemptions is a legitimate authored state, so a
# present-but-empty allowlist must not deny — the hook emits a non-blocking ALLOWLIST-EMPTY
# note and carries on evaluating. This pair is the whole of that decision: the CLEAN arm
# separates it from the absent case above (which denies), and the fragile arm proves the
# detectors still run rather than the gate short-circuiting them.
build_layout "$D" enforce 1 1 ok 1 empty; assert "enforce+allowlist-EMPTY+CLEAN -> ALLOW (empty is authored, not broken)" 0 block-fragile-refs.sh "$D" "$(frag_json "$CLEAN")"
build_layout "$D" enforce 1 1 ok 1 empty; assert "enforce+allowlist-EMPTY+fragile -> BLOCK via RULE (detectors still ran)" 2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"

# Controls — without these the four deny arms above could pass with the hook simply broken.
build_layout "$D" enforce 1 1 ok 1 1;     assert "enforce+allowlist-present+fragile -> BLOCK (control)"   2 block-fragile-refs.sh "$D" "$(frag_json "$FRAGILE")"
build_layout "$D" enforce 1 1 ok 1 1;     assert "enforce+allowlist-present+CLEAN -> ALLOW (control)"     0 block-fragile-refs.sh "$D" "$(frag_json "$CLEAN")"

echo "----- block-gh-path-leak.sh (path-leak-patterns.sh) -----"
build_layout "$D" enforce 1 0 ok;    assert "enforce+primitive-absent+gh-write-leak -> FAIL-CLOSED"  2 block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")"
build_layout "$D" warn    1 0 ok;    assert "warn+primitive-absent+gh-write-leak -> DEGRADE"         0 block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")"
build_layout "$D" off     1 0 ok;    assert "off+primitive-absent+gh-write-leak -> STAND DOWN"       0 block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")"
build_layout "$D" enforce 1 0 ok;    assert "enforce+primitive-absent+NON-gh -> ALLOW (no over-block)" 0 block-gh-path-leak.sh "$D" "$(gh_json "$NONGH")"
build_layout "$D" enforce 1 1 ok;    assert "enforce+primitive-present+gh-write-leak -> BLOCK (control)" 2 block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")"
build_layout "$D" enforce 1 1 ok;    assert "enforce+primitive-present+gh-read -> ALLOW (control)"    0 block-gh-path-leak.sh "$D" "$(gh_json 'gh issue list')"
build_layout "$D" enforce 1 1 trunc; assert "enforce+TRUNCATED-lib(gh hook) -> FAIL-CLOSED at guard"  2 block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")"
# PRESENT-but-empty primitive (sources to nothing, path_leak_scan_line undefined) must fail
# closed in enforce — not swallow the 127 in the `if path_leak_scan_line` condition.
build_layout "$D" enforce 1 empty ok; assert "enforce+primitive-EMPTY(present) -> FAIL-CLOSED"        2 block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")"
build_layout "$D" warn    1 empty ok; assert "warn+primitive-EMPTY -> DEGRADE"                        0 block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")"
build_layout "$D" enforce 1 0 noop;   assert "enforce+NO-OP-deny lib+primitive-absent -> FAIL-CLOSED" 2 block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")"

echo "----- hosted-body reader + memory shape (#8332): fault injection and canary -----"
# Controls first: with both libs healthy each hook reaches its RULE, and a clean body passes.
# Without these the fault arms below could pass with either hook simply broken.
build_layout "$D" enforce 1 1 ok; assert    "path-leak enforce+libs-present+leak -> BLOCK via RULE (control)" 2 block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")" 'BLOCK-GH-PATH-001'
build_layout "$D" enforce 1 1 ok; assert    "path-leak enforce+libs-present+CLEAN -> ALLOW (control)"         0 block-gh-path-leak.sh "$D" "$(gh_json "$GHCLEAN")"
build_layout "$D" enforce 1 1 ok; assert_ss "scope-seg enforce+libs-present+leak -> SEG-004 (control)"        2 "$D" "$(gh_json "$SSLEAK")" 'BLOCK-SCOPE-SEG-004'
build_layout "$D" enforce 1 1 ok; assert_ss "scope-seg enforce+libs-present+CLEAN -> ALLOW (control)"         0 "$D" "$(gh_json "$SSCLEAN")"

for m in enforce warn; do
  if [ "$m" = enforce ]; then x=2; PL='INPUT-NOT-EVALUATED\] BLOCKED'; PM='PRIMITIVE-MISSING'; SS='BLOCK-SCOPE-SEG-002\] BLOCKED'
  else                        x=0; PL='INPUT-NOT-EVALUATED\] WARN';    PM='PRIMITIVE-MISSING\] WARN'; SS='BLOCK-SCOPE-SEG-002\] WARN'; fi
  # awk fault: the reader's own pinned awk is /usr/bin/false — it parses, sources, and reads nothing.
  build_layout "$D" "$m" 1 1 ok 1 1 awkfalse
  if injected "$D/lib/hosted-body.sh" '^_HB_AWK=/usr/bin/false$' "$m+reader-awk=/usr/bin/false (both hooks)"; then
    assert    "path-leak $m+reader-awk=/usr/bin/false+leak -> INPUT-NOT-EVALUATED [exit $x, never 1]" "$x" block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")" "$PL"
    assert_ss "scope-seg $m+reader-awk=/usr/bin/false+leak -> SEG-002 [exit $x, never 1]"             "$x" "$D" "$(gh_json "$SSLEAK")" "$SS"
  fi
  # malformed --input: a truncated JSON object is scanned raw and is still not a clean result.
  build_layout "$D" "$m" 1 1 ok
  assert    "path-leak $m+malformed --input -> INPUT-NOT-EVALUATED [exit $x, never 1]" "$x" block-gh-path-leak.sh "$D" "$(gh_json "$GH_BADIN")" "$PL"
  assert_ss "scope-seg $m+malformed --input -> SEG-002 [exit $x, never 1]"             "$x" "$D" "$(gh_json "$GH_BADIN")" "$SS"
  # broken but parsing: the extractor reports ok with nothing read — only the canary sees it.
  build_layout "$D" "$m" 1 1 ok 1 1 broken
  if injected "$D/lib/hosted-body.sh" '^hosted_body_extract\(\) \{ HB_STATUS=ok; HB_TEXT=""' "$m+reader-reports-ok-reads-nothing (both hooks)"; then
    assert    "path-leak $m+reader-reports-ok-reads-nothing+leak -> canary fails, INPUT-NOT-EVALUATED [exit $x]" "$x" block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")" "$PL"
    assert_ss "scope-seg $m+reader-reports-ok-reads-nothing+leak -> canary fails, SEG-002 [exit $x]"             "$x" "$D" "$(gh_json "$SSLEAK")" "$SS"
  fi
  # each lib absent.
  build_layout "$D" "$m" 1 1 ok 1 1 0 1
  assert    "path-leak $m+hosted-body-absent+leak -> PRIMITIVE-MISSING [exit $x]" "$x" block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")" "$PM"
  assert_ss "scope-seg $m+hosted-body-absent+leak -> SEG-002 [exit $x]"           "$x" "$D" "$(gh_json "$SSLEAK")" "$SS"
  build_layout "$D" "$m" 1 1 ok 1 1 1 0
  assert    "path-leak $m+memory-ref-absent+leak -> PRIMITIVE-MISSING [exit $x]" "$x" block-gh-path-leak.sh "$D" "$(gh_json "$GHLEAK")" "$PM"
done
# The memory shape is path-leak's alone: scope-seg with it absent still reaches its RULE.
build_layout "$D" enforce 1 1 ok 1 1 1 0; assert_ss "scope-seg enforce+memory-ref-absent+leak -> SEG-004 (it does not read the memory shape)" 2 "$D" "$(gh_json "$SSLEAK")" 'BLOCK-SCOPE-SEG-004'

echo ""
echo "================================"
printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
echo "================================"
[ "$FAIL" -gt 0 ] && exit 1
exit 0
