#!/bin/bash
# tests/block-scope-segregation.test.sh — synthetic PreToolUse tests for
# block-scope-segregation.sh (#384; the destination-sensitivity content gate).
#
# Proves the fail-closed enforcement posture from the #3877 A6.5 adversarial review:
#   CD-1  fail-closed routing default (unmapped destination while trackers configured
#         → fail closed; NO trackers → permissive back-compat; private dest → allow)
#   CD-2  tiered ALWAYS-BLOCK (identity/private needle → scope:public blocked even in
#         warn mode; only .scope-segregation-mode=off disables it)
#   CD-3  fail-closed content-extraction (empty extraction on mapped-public → block in
#         enforce, would-block in warn — NOT the block-gh-path-leak fail-open-on-empty)
# plus: allow-path (private OK; needle-clean public OK); the three disable paths
# (mode=off, allowlist, CLAUDE_HOOK_BYPASS=1); MCP surface; no-double-fire; and the
# missing-jq / missing-primitive fail-closed regressions.
#
# HERMETIC: builds a sandbox mirroring the DEPLOYED layout (.claude/hooks/ + a
# co-located primitive + resolver + the allowlist one level up at .claude/) with a
# sandboxed HOME so operator.toml resolves into the sandbox. The repo hook dir is
# never mutated. Summary line matches the test-runner contract:
#   "Total: N  PASS: N  FAIL: N".

set -u

SRC_HOOK_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
REPO_ROOT="$(cd "${SRC_HOOK_DIR}/../.." && pwd -P)"
JQ="/usr/bin/jq"

[ -x "${SRC_HOOK_DIR}/block-scope-segregation.sh" ] || { echo "FAIL: hook not executable"; echo "Total: 1  PASS: 0  FAIL: 1"; exit 1; }

# --- Build the deployed-layout sandbox ---
SB="$(mktemp -d)"
CLAUDE="${SB}/.claude"
HDIR="${CLAUDE}/hooks"
mkdir -p "${HDIR}/lib" "${SB}/.config/pmo-platform"
cp "${SRC_HOOK_DIR}/block-scope-segregation.sh" "${HDIR}/block-scope-segregation.sh"
cp "${SRC_HOOK_DIR}/lib/dep-resolve.sh"          "${HDIR}/lib/dep-resolve.sh"
cp "${SRC_HOOK_DIR}/lib/hosted-body.sh"          "${HDIR}/lib/hosted-body.sh"
# Resolve the shared deps the SAME way the hook does — co-located (deployed / CI
# layout) FIRST, then the source layout (core/deploy/...) — so this test is hermetic
# under both `test-runner.sh` (source tree) and `setup-ci-layout.sh` (deployed sandbox).
PLP_SRC="${SRC_HOOK_DIR}/path-leak-patterns.sh"
[ -f "$PLP_SRC" ] || PLP_SRC="${REPO_ROOT}/core/deploy/tools/path-leak-patterns.sh"
cp "$PLP_SRC" "${HDIR}/path-leak-patterns.sh"
NLP_SRC="${SRC_HOOK_DIR}/lib-instance-path.sh"
[ -f "$NLP_SRC" ] || NLP_SRC="${REPO_ROOT}/core/deploy/lib-instance-path.sh"
cp "$NLP_SRC" "${HDIR}/lib-instance-path.sh"
# The tracker parser (#9289), the shell half of the organization-scan core (#9290), and that
# core's Python half with the path→organization resolver and its two siblings, co-deployed
# into lib/ — the deployed copies first, then the source tree.
cp "${SRC_HOOK_DIR}/lib/tracker-config.sh" "${HDIR}/lib/tracker-config.sh"
cp "${SRC_HOOK_DIR}/lib/org-scan.sh"       "${HDIR}/lib/org-scan.sh"
for _py in org-scan.py resolve-path-organization.py compose-portfolio.py _frontmatter.py; do
  _py_src="${SRC_HOOK_DIR}/lib/${_py}"
  [ -f "$_py_src" ] || _py_src="${REPO_ROOT}/core/deploy/tools/${_py}"
  cp "$_py_src" "${HDIR}/lib/${_py}"
done
HOOK="${HDIR}/block-scope-segregation.sh"
MODE_FILE="${HDIR}/.scope-segregation-mode"
ALLOWLIST="${CLAUDE}/scope-segregation-allowlist.txt"
OPTOML="${SB}/.config/pmo-platform/operator.toml"
NEEDLES="${SB}/needles.txt"

cleanup() { [ -n "${SB:-}" ] && /bin/rm -rf "$SB"; }
trap cleanup EXIT

# operator.toml with a private (jira) + a public (github) destination.
seed_trackers() {
  cat > "$OPTOML" <<'TOML'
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
}
# operator.toml with NO [trackers.*] (back-compat single-stream).
seed_no_trackers() {
  cat > "$OPTOML" <<'TOML'
[identity]
operator_name = "Test Operator"
[adapters]
ticketing = "github"
TOML
}
seed_needles() { printf 'AcmeCorp\nAcme Cutover\n' > "$NEEDLES"; }
set_mode()     { printf '%s' "$1" > "$MODE_FILE"; }
seed_allowlist() { printf '# test allowlist\n# ---\n%s\n' "${1:-}" > "$ALLOWLIST"; }

seed_trackers; seed_needles; seed_allowlist ""

PASS=0; FAIL=0
p_bash() { "$JQ" -n --arg c "$1" '{tool_name:"Bash",tool_input:{command:$c}}'; }
p_mcp()  { "$JQ" -n --arg t "$1" --argjson ti "$2" '{tool_name:$t,tool_input:$ti}'; }

# run <name> <payload> <mode> <expected_exit> [stderr_pattern] [extra_env]
# The workspace root and the config root are pinned into the sandbox, so no arm can read a
# real Organization record or a real operator config. CUR_NEEDLES selects the list; when
# ACCUM_ERR names a file, each arm's stderr is appended to it.
CUR_NEEDLES="$NEEDLES"
ACCUM_ERR=""
run() {
  local name="$1" payload="$2" mode="$3" exp="$4" pat="${5:-}" xenv="${6:-}"
  set_mode "$mode"
  local rc=0
  printf '%s' "$payload" | env HOME="$SB" CLAUDE_WORKSPACE_ROOT="${SB}/Claude" PMO_PLATFORM_CONFIG_ROOT="${SB}/.config/pmo-platform" PMO_LOCALIZED_NEEDLES="$CUR_NEEDLES" $xenv /bin/bash "$HOOK" >/dev/null 2>"${SB}/err" || rc=$?
  [ -n "$ACCUM_ERR" ] && /bin/cat "${SB}/err" >> "$ACCUM_ERR"
  local err; err="$(/bin/cat "${SB}/err")"
  local ok=1
  [ "$rc" != "$exp" ] && ok=0
  [ -n "$pat" ] && ! printf '%s' "$err" | /usr/bin/grep -qE "$pat" && ok=0
  if [ "$ok" = 1 ]; then printf 'PASS: %s\n' "$name"; PASS=$((PASS+1));
  else printf 'FAIL: %s (exp_exit=%s got=%s pat=[%s])\n  stderr: %s\n' "$name" "$exp" "$rc" "$pat" "$err"; FAIL=$((FAIL+1)); fi
}

echo "===== ALLOW-PATH ====="
run "non-filing bash → allow" "$(p_bash 'ls -la /tmp')" enforce 0
run "filing to PRIVATE (jira PROJ) with PII → allow" "$(p_bash 'gh issue create --repo PROJ --title T --body "call 555-123-4567"')" enforce 0
run "needle-CLEAN → PUBLIC → allow" "$(p_bash 'gh issue create --repo owner/public-repo --title T --body "generic status update"')" enforce 0
run "MCP read (get) → allow" "$(p_mcp 'mcp__srv__getJiraIssue' '{"issueId":"X"}')" enforce 0
run "MCP non-filing write (share) → allow" "$(p_mcp 'mcp__srv__shareBoard' '{"repo":"owner/public-repo"}')" enforce 0

echo "===== CD-2 always-block (identity/private needle → public) ====="
# The personal-email fixture domain is assembled at runtime so the literal
# personal-email string never appears in this tracked source file (it would
# otherwise trip the git-pre-commit-pii guard on a public-repo file). At runtime
# the payload carries a full "foo@<dom>" that the hook's RE_PMAIL matches.
PMAIL_DOM="gmail.com"
run "CD-2 phone → PUBLIC enforce → BLOCK" "$(p_bash 'gh issue create --repo owner/public-repo --title T --body "call 555-123-4567"')" enforce 2 "BLOCK-SCOPE-SEG-004"
run "CD-2 phone → PUBLIC WARN → STILL BLOCK (always)" "$(p_bash 'gh issue create --repo owner/public-repo --title T --body "call 555-123-4567"')" warn 2 "BLOCK-SCOPE-SEG-004"
run "CD-2 personal-email → PUBLIC WARN → BLOCK" "$(p_bash "gh issue create --repo owner/public-repo --title T --body \"reach me at foo@${PMAIL_DOM}\"")" warn 2 "BLOCK-SCOPE-SEG-004"
run "CD-2 home-path → PUBLIC WARN → BLOCK" "$(p_bash 'gh issue create --repo owner/public-repo --title T --body "see /Users/realop/notes"')" warn 2 "BLOCK-SCOPE-SEG-004"
run "CD-2 client-needle (AcmeCorp) → PUBLIC WARN → BLOCK" "$(p_bash 'gh issue create --repo owner/public-repo --title T --body "AcmeCorp cutover blocker"')" warn 2 "BLOCK-SCOPE-SEG-004"
run "CD-2 MCP createIssue PII → PUBLIC enforce → BLOCK" "$(p_mcp 'mcp__gh__createIssue' '{"repo":"owner/public-repo","title":"T","body":"call 555-123-4567"}')" enforce 2 "BLOCK-SCOPE-SEG-004"

echo "===== CD-1 fail-closed routing default ====="
run "CD-1 unmapped + trackers configured enforce → BLOCK (fail-closed)" "$(p_bash 'gh issue create --repo owner/some-other-repo --title T --body clean')" enforce 2 "BLOCK-SCOPE-SEG-001"
run "CD-1 unmapped + trackers configured WARN → would-block (exit 0)" "$(p_bash 'gh issue create --repo owner/some-other-repo --title T --body clean')" warn 0 "WARN .would-block"
run "CD-1 filing to PRIVATE (safe direction) → allow" "$(p_bash 'gh issue create --repo PROJ --title T --body clean')" enforce 0

echo "===== CD-1 back-compat: NO trackers configured → permissive ====="
seed_no_trackers
run "no-trackers unmapped enforce → allow (back-compat single-stream)" "$(p_bash 'gh issue create --repo owner/anything --title T --body clean')" enforce 0
run "no-trackers unmapped + PII enforce → allow (no scope model)" "$(p_bash 'gh issue create --repo owner/anything --title T --body "call 555-123-4567"')" enforce 0
seed_trackers

echo "===== CD-3 fail-closed content-extraction (empty on mapped-public) ====="
run "CD-3 empty-extraction → PUBLIC enforce → BLOCK" "$(p_bash 'gh issue create --repo owner/public-repo')" enforce 2 "BLOCK-SCOPE-SEG-002"
run "CD-3 empty-extraction → PUBLIC WARN → would-block (exit 0)" "$(p_bash 'gh issue create --repo owner/public-repo')" warn 0 "WARN .would-block"
run "CD-3 MCP empty content → PUBLIC enforce → BLOCK" "$(p_mcp 'mcp__gh__createIssue' '{"repo":"owner/public-repo"}')" enforce 2 "BLOCK-SCOPE-SEG-002"

echo "===== DISABLE PATH 1: .scope-segregation-mode=off ====="
run "off: CD-2 identity needle → PUBLIC → allow" "$(p_bash 'gh issue create --repo owner/public-repo --title T --body "call 555-123-4567"')" off 0
run "off: CD-1 unmapped → allow" "$(p_bash 'gh issue create --repo owner/some-other-repo --title T --body clean')" off 0

echo "===== DISABLE PATH 2: allowlist exemption ====="
seed_allowlist "555-123-4567"
run "allowlist exempts the matched line → allow (CD-2 skipped)" "$(p_bash 'gh issue create --repo owner/public-repo --title T --body "call 555-123-4567"')" enforce 0
seed_allowlist ""
run "control: same line NOT allowlisted → BLOCK" "$(p_bash 'gh issue create --repo owner/public-repo --title T --body "call 555-123-4567"')" enforce 2 "BLOCK-SCOPE-SEG-004"

echo "===== DISABLE PATH 3: CLAUDE_HOOK_BYPASS=1 ====="
run "bypass=1: CD-2 needle → PUBLIC → allow" "$(p_bash 'gh issue create --repo owner/public-repo --title T --body "call 555-123-4567"')" enforce 0 "" "CLAUDE_HOOK_BYPASS=1"
run "bypass=1: CD-1 unmapped → allow" "$(p_bash 'gh issue create --repo owner/some-other-repo --title T --body x')" enforce 0 "" "CLAUDE_HOOK_BYPASS=1"

echo "===== NO DOUBLE-FIRE (neighbor-hook orthogonality) ====="
# A plain non-filing Bash that a neighbor hook might gate (e.g. an rm) must be a
# clean exit-0 no-op here — this hook adds ONLY the scope-segregation axis.
run "non-filing rm → allow (no scope axis)" "$(p_bash 'rm -rf /tmp/whatever')" enforce 0
run "gh issue VIEW (read, not filing) → allow" "$(p_bash 'gh issue view 123')" enforce 0

# ==========================================================================
# The hosted-body reader (#8332): the body a command posts, in the quoted, variable and
# --input forms, to the mapped scope:public destination. Every fixture is assembled at run
# time — the needle from parts, so no added line carries a needle literal; the home-shaped
# directory from parts, so no added line carries a home path. Each arm that posts through a
# --body-file form or gh api --input carries [dest:public] and its [form:…] tag; the
# private-destination twins are in the ORGANIZATIONS section below (#9289).
# ==========================================================================
echo "===== HOSTED-BODY READER (#8332): quoted, variable and --input bodies → PUBLIC ====="
NDL="Acme""Corp"
NLINE="${NDL} cutover blocker"
HSEG="ho""me/alice"
MARK="<!-- repo-integrity: allow-""memory-ref -->"
PUB="--repo owner/public-repo"
WORK="${SB}/work"
mkdir -p "${WORK}/with space" "${WORK}/${HSEG}"
printf '%s\n' "$NLINE" > "${WORK}/with space/needle.md"
printf '%s\n' "$NLINE" > "${WORK}/needle.md"
printf '%s\n' "$NLINE" > "${WORK}/raw_input.txt"
printf 'generic status update\n' > "${WORK}/${HSEG}/clean.md"
"$JQ" -n --arg b "$NLINE" '{body:$b}' > "${WORK}/in_needle.json"
"$JQ" -n '{body:"generic status update"}' > "${WORK}/in_clean.json"
printf '\342\200\234quoted\342\200\235 \342\200\224 %s\n' "$NLINE" > "${WORK}/emdash.md"
printf '"quoted" - %s\n' "$NLINE" > "${WORK}/ascii.md"
INCOMPLETE_BLOCK='BLOCK-SCOPE-SEG-002\] BLOCKED: content extraction was INCOMPLETE'
INCOMPLETE_WARN='BLOCK-SCOPE-SEG-002\] WARN .would-block.*INCOMPLETE'

run "[dest:public] [form:body-file-quoted] quoted --body-file with a space, needle → SEG-004 (warn: always-block)" \
  "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${WORK}/with space/needle.md\"")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:body-file-var] F=…; --body-file \"\$F\", needle → SEG-004" \
  "$(p_bash "F=${WORK}/needle.md; gh issue comment 1 ${PUB} --body-file \"\$F\"")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:body-file-var] unresolvable F=\$(mktemp); --body-file \"\$F\" enforce → SEG-002" \
  "$(p_bash "F=\$(mktemp); gh issue comment 1 ${PUB} --body-file \"\$F\"")" enforce 2 "$INCOMPLETE_BLOCK"
run "[dest:public] [form:body-file-var] unresolvable F=\$(mktemp); --body-file \"\$F\" warn → would-block (exit 0)" \
  "$(p_bash "F=\$(mktemp); gh issue comment 1 ${PUB} --body-file \"\$F\"")" warn 0 "$INCOMPLETE_WARN"
run "[dest:public] [form:body-file-quoted] clean file under a home-shaped directory → allow (the operand path is not content)" \
  "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${WORK}/${HSEG}/clean.md\"")" enforce 0
run "[dest:public] [form:gh-api-input] gh api …/comments --input JSON carrying a needle → SEG-004" \
  "$(p_bash "gh api repos/owner/public-repo/issues/1/comments --input ${WORK}/in_needle.json")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:gh-api-input] gh api …/comments --input a raw (non-JSON) file carrying a needle → SEG-004" \
  "$(p_bash "gh api repos/owner/public-repo/issues/1/comments --input ${WORK}/raw_input.txt")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:gh-api-input] gh api …/comments --input clean JSON → allow" \
  "$(p_bash "gh api repos/owner/public-repo/issues/1/comments --input ${WORK}/in_clean.json")" enforce 0
# AT-2: the needle scan of readable text runs before the unread check.
run "[dest:public] [form:body-file-var] AT-2: a needle in a readable file is SEG-004 even beside an unread operand (warn)" \
  "$(p_bash "gh issue comment 1 ${PUB} --body-file ${WORK}/needle.md && F=\$(mktemp) && gh issue comment 2 ${PUB} --body-file \"\$F\"")" warn 2 "BLOCK-SCOPE-SEG-004"
# FM-1: source identity is kept to the verdict.
run "[dest:public] [form:body-file-var] FM-1: an unrelated python here-document does not mark --body-file \"\$F\" read → SEG-002" \
  "$(p_bash "python3 - <<'PY'"$'\n'"print(1)"$'\n'"PY"$'\n'"gh issue comment 1 ${PUB} --body-file \"\$F\"")" enforce 2 "$INCOMPLETE_BLOCK"
run "[dest:public] [form:body-file-var] FM-1: cat > \"\$P\" here-document attributed to --body-file \"\$P\" and scanned → SEG-004" \
  "$(p_bash "P=${WORK}/fm1_attr.md; cat > \"\$P\" <<'EOF'"$'\n'"${NLINE}"$'\n'"EOF"$'\n'"gh issue comment 1 ${PUB} --body-file \"\$P\"")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:body-file-quoted] FM-1: a marker in a here-document does not excuse a needle in the operand file → SEG-004" \
  "$(p_bash "cat <<'EOF' >/dev/null"$'\n'"${MARK}"$'\n'"EOF"$'\n'"gh issue comment 1 ${PUB} --body-file \"${WORK}/needle.md\"")" warn 2 "BLOCK-SCOPE-SEG-004"
# PR-3: the reader is byte-faithful on UTF-8 beside a quote character.
run "[dest:public] [form:body-file-quoted] PR-3: a UTF-8 em dash beside quote characters, needle → SEG-004" \
  "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${WORK}/emdash.md\"")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:body-file-quoted] PR-3: the ASCII twin, needle → SEG-004" \
  "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${WORK}/ascii.md\"")" warn 2 "BLOCK-SCOPE-SEG-004"

# ==========================================================================
# Organizations (#9289): the private branch's organization scan, the unplaceable and
# unmapped branches, the shared tracker parser and the hoisted read. Every fixture is
# synthetic: organizations org-a and org-b (and org-c in the F-02 arms); entries assembled at run time from parts, so no
# added line carries a needle-shaped literal. Destinations: owner/private-repo (bound to
# org-a, private) and owner/public-repo (public). Each arm that posts through a --body-file
# form or gh api --input carries [dest:…] and its [form:…] tag.
# ==========================================================================
echo "===== ORGANIZATIONS (#9289): the private-branch organization scan ====="
ORGDIR="${SB}/Claude/projects/_config"
TAGGED="${SB}/tagged.txt"
TAGGED_ONE="${SB}/tagged-one.txt"
TAGGED_FM4="${SB}/tagged-fm4.txt"
E_HIGH="Example"" Client"
E_FUZZY="Organization"" B Ltd"
E_SHARED="Shared""Name"
E_LEGACY="Legacy""Name"
E_OWN="OrgA"" Own Entry"
E_GROUP="${E_HIGH} Group"
E_BONLY="OrgB"" Only Entry"
OA="org""-a"; OB="org""-b"; OG="org""-ghost"
# A phone-shaped CD-2 fixture, assembled at runtime so the added line carries no phone shape.
PH="555-123""-4567"
{ printf '# protection-list: generated v1\n%s\n' "$E_LEGACY"
  printf '# protection: organization=%s confidence=high\n%s\n%s\n' "$OA" "$E_OWN" "$E_SHARED"
  printf '# protection: organization=%s confidence=high\n%s\n%s\n' "$OB" "$E_HIGH" "$E_SHARED"
  printf '# protection: organization=%s confidence=fuzzy\n%s\n' "$OB" "$E_FUZZY"; } > "$TAGGED"
printf '# protection: organization=%s confidence=high\n%s\n' "$OA" "$E_HIGH" > "$TAGGED_ONE"
{ printf '# protection: organization=%s confidence=high\n%s\n' "$OA" "$E_GROUP"
  printf '# protection: organization=%s confidence=high\n%s\n%s\n' "$OB" "$E_HIGH" "$E_BONLY"; } > "$TAGGED_FM4"

# seed_org ID [blank|bom|""] [STATE] [OLD-ID] — one synthetic Organization record, active unless
# STATE says otherwise, superseding OLD-ID when one is given. A defect form breaks its
# frontmatter, so it is a damaged record: counted, and named when the records are read.
seed_org() {
  mkdir -p "$ORGDIR"
  { case "${2:-}" in blank) printf '\n' ;; bom) printf '\357\273\277' ;; esac
    printf -- '---\nentity_type: Organization\norganization_id: %s\nlifecycle_state: %s\n%sorganization_name: "Organization %s"\n---\n# %s\n' "$1" "${3:-active}" "${4:+supersedes: $4
}" "$1" "$1"
  } > "${ORGDIR}/organization-$1.md"
}
clear_orgs() { /bin/rm -rf "${SB}/Claude/projects"; mkdir -p "${SB}/Claude"; }
# seed_org_trackers [BINDING-LINE] — the private tracker (bound by the given line, which
# carries an inline comment as the CD-1 parity fixture does) and the public one.
seed_org_trackers() {
  { printf '[identity]\noperator_name = "Test Operator"\n'
    printf '[trackers.mine]\nplatform = "github-issues"\nidentifier = "owner/private-repo"\nscope = "private"   # employer tracker\n'
    [ -n "${1:-}" ] && printf '%s\n' "$1"
    printf '[trackers.pub]\nplatform = "github-issues"\nidentifier = "owner/public-repo"\nscope = "public"\n'; } > "$OPTOML"
}
BIND_A="organization = \"${OA}\"   # employer"

ORGW="${SB}/orgwork"
mkdir -p "$ORGW"
printf '%s kickoff\n' "$E_HIGH" > "${ORGW}/b-high.md"
printf '%s invoice\n' "$E_FUZZY" > "${ORGW}/b-fuzzy.md"
printf '%s notes\n' "$E_OWN" > "${ORGW}/a-own.md"
printf '%s sync\n' "$E_SHARED" > "${ORGW}/shared.md"
printf '%s sync\n' "$E_LEGACY" > "${ORGW}/legacy.md"
printf 'generic status update\n' > "${ORGW}/clean.md"
printf 'Kickoff notes for %s\n' "$E_GROUP" > "${ORGW}/group.md"
printf '%s review\n' "$E_BONLY" > "${ORGW}/b-only.md"
"$JQ" -n --arg b "${E_HIGH} kickoff" '{body:$b}' > "${ORGW}/in-b-high.json"
PRIV="--repo owner/private-repo"
SEG5='BLOCK-SCOPE-SEG-005\] BLOCKED \(always-enforce; another organization'
SEG6_BLOCK='BLOCK-SCOPE-SEG-006\] BLOCKED'
SEG6_WARN='BLOCK-SCOPE-SEG-006\] WARN .would-block'
SEG7_BLOCK='BLOCK-SCOPE-SEG-007\] BLOCKED'
SEG7_WARN='BLOCK-SCOPE-SEG-007\] WARN .would-block'
SEG2_PRIV='BLOCK-SCOPE-SEG-002\] BLOCKED: content extraction was .* bound scope:private'

# Every organization arm's stderr is kept, so the D-CR-X1 assertion below reads all of it.
ORG_ERR_ALL="${SB}/org-stderr.all"
: > "$ORG_ERR_ALL"
: > "${HDIR}/scope-segregation-warn-log.jsonl"
: > "${HDIR}/block-log.jsonl"
ACCUM_ERR="$ORG_ERR_ALL"
CUR_NEEDLES="$TAGGED"
clear_orgs; seed_org "$OA"; seed_org "$OB"; seed_org_trackers "$BIND_A"

run "[dest:private] [form:body-file-quoted] bound org-a, org-b high via quoted --body-file → SEG-005 (warn: always-block)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-high.md\"")" warn 2 "$SEG5"
run "[dest:private] [form:body-file-quoted] bound org-a, org-b high via quoted --body-file → SEG-005 (enforce)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-high.md\"")" enforce 2 "$SEG5"
run "[dest:private] [form:body-file-var] bound org-a, org-b high via F=…; --body-file \"\$F\" → SEG-005 (warn)" \
  "$(p_bash "F=${ORGW}/b-high.md; gh issue comment 1 ${PRIV} --body-file \"\$F\"")" warn 2 "$SEG5"
run "[dest:private] [form:body-file-var] bound org-a, org-b high via F=…; --body-file \"\$F\" → SEG-005 (enforce)" \
  "$(p_bash "F=${ORGW}/b-high.md; gh issue comment 1 ${PRIV} --body-file \"\$F\"")" enforce 2 "$SEG5"
run "[dest:private] [form:gh-api-input] bound org-a, org-b high via gh api --input → SEG-005 (warn)" \
  "$(p_bash "gh api repos/owner/private-repo/issues/1/comments --input ${ORGW}/in-b-high.json")" warn 2 "$SEG5"
run "[dest:private] [form:gh-api-input] bound org-a, org-b high via gh api --input → SEG-005 (enforce)" \
  "$(p_bash "gh api repos/owner/private-repo/issues/1/comments --input ${ORGW}/in-b-high.json")" enforce 2 "$SEG5"
# The warn log around the SEG-006 pair: rows counted as JSON objects (jq -s), lines with wc -l.
# A warn-mode block writes exactly one row, on one line; its enforce twin writes none.
WLOG="${HDIR}/scope-segregation-warn-log.jsonl"
wl_rows()  { "$JQ" -s length "$WLOG" 2>/dev/null || printf 'unreadable'; }
wl_lines() { local _n; _n="$(/usr/bin/wc -l < "$WLOG")"; printf '%s' "$((_n))"; }
# assert_cond <name> <1|0> <detail> — PASS when the second argument is 1.
assert_cond() {
  if [ "$2" = 1 ]; then printf 'PASS: %s\n' "$1"; PASS=$((PASS+1));
  else printf 'FAIL: %s (%s)\n' "$1" "$3"; FAIL=$((FAIL+1)); fi
}
_wr0="$(wl_rows)"
run "[dest:private] [form:body-file-quoted] bound org-a, org-b fuzzy → SEG-006 (enforce)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-fuzzy.md\"")" enforce 2 "$SEG6_BLOCK"
_wr1="$(wl_rows)"; _wl1="$(wl_lines)"
run "[dest:private] [form:body-file-quoted] bound org-a, org-b fuzzy → SEG-006 would-block (warn)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-fuzzy.md\"")" warn 0 "$SEG6_WARN"
_wr2="$(wl_rows)"; _wl2="$(wl_lines)"
_wrule="$("$JQ" -s -r 'last.rule // "none"' "$WLOG" 2>/dev/null || printf 'unreadable')"
_ok=0
case "${_wr1}${_wr2}${_wl1}${_wl2}" in
  ''|*[!0-9]*) ;;
  *) [ $((_wr2 - _wr1)) -eq 1 ] && [ $((_wl2 - _wl1)) -eq 1 ] && [ "$_wrule" = "BLOCK-SCOPE-SEG-006" ] && _ok=1 ;;
esac
assert_cond "F-01: the SEG-006 warn arm adds exactly one warn-log row, on one line, with rule SEG-006" \
  "$_ok" "rows ${_wr1}→${_wr2}, lines ${_wl1}→${_wl2}, rule ${_wrule}"
_ok=0
case "${_wr0}${_wr1}" in
  ''|*[!0-9]*) ;;
  *) [ "$_wr0" -eq "$_wr1" ] && _ok=1 ;;
esac
assert_cond "F-01: the SEG-006 enforce twin adds no warn-log row" "$_ok" "rows ${_wr0}→${_wr1}"
run "[dest:private] [form:body-file-quoted] bound org-a, org-a's own entry → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/a-own.md\"")" enforce 0
run "[dest:private] [form:body-file-quoted] bound org-a, a value both organizations list (shared) → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/shared.md\"")" enforce 0
run "[dest:private] [form:body-file-quoted] bound org-a, an untagged (neutral) entry → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/legacy.md\"")" enforce 0
run "[dest:private] bound org-a, inline org-b high entry, a read --body → SEG-005" \
  "$(p_bash "gh issue create ${PRIV} --title T --body \"${E_HIGH} kickoff\"")" warn 2 "$SEG5"
run "[dest:private] MCP createIssue to the bound private repo carrying org-b's high entry → SEG-005" \
  "$(p_mcp 'mcp__gh__createIssue' "$("$JQ" -n --arg b "${E_HIGH} kickoff" '{repo:"owner/private-repo",title:"T",body:$b}')")" warn 2 "$SEG5"
run "[dest:private] [form:body-file-var] unreadable F=\$(mktemp) on the bound private branch → SEG-002 (enforce)" \
  "$(p_bash "F=\$(mktemp); gh issue comment 1 ${PRIV} --body-file \"\$F\"")" enforce 2 "$SEG2_PRIV"
run "[dest:private] [form:body-file-var] unreadable F=\$(mktemp) on the bound private branch → SEG-002 would-block (warn)" \
  "$(p_bash "F=\$(mktemp); gh issue comment 1 ${PRIV} --body-file \"\$F\"")" warn 0 'BLOCK-SCOPE-SEG-002\] WARN .would-block'
run "[dest:private] bound org-a, needle-clean read → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 0

echo "===== ORGANIZATIONS: unbound or unplaceable at two organizations → SEG-006, then SEG-007 ====="
seed_org_trackers ""
run "[dest:private] unbound tracker at 2 organizations, clean → SEG-007 binding-absent (enforce)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 2 "${SEG7_BLOCK}.*binding-absent"
run "[dest:private] unbound tracker at 2 organizations, clean → SEG-007 would-block (warn)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" warn 0 "${SEG7_WARN}.*binding-absent"
run "[dest:private] unbound tracker at 2 organizations, org-b high → SEG-006 first (enforce)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-high.md\"")" enforce 2 "$SEG6_BLOCK"
seed_org_trackers 'organization = "neutral"'
run "[dest:private] binding names neutral → SEG-007 binding-neutral" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 2 "${SEG7_BLOCK}.*binding-neutral"
seed_org_trackers "organization = \"${OG}\""
run "[dest:private] binding names an unknown organization → SEG-007 binding-unresolvable" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 2 "${SEG7_BLOCK}.*binding-unresolvable"
seed_org_trackers "$BIND_A"
CUR_NEEDLES="$NEEDLES"
run "[dest:private] bound org-a, the list carries no organization tags → SEG-007 list-untagged" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 2 "${SEG7_BLOCK}.*list-untagged"
CUR_NEEDLES="$TAGGED"
mv "${HDIR}/lib/resolve-path-organization.py" "${SB}/resolver.parked"
run "[dest:private] resolver removed while records exist → SEG-007 resolver-unavailable (enforce)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 2 "${SEG7_BLOCK}.*resolver-unavailable"
run "[dest:private] resolver removed while records exist → SEG-007 would-block (warn)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" warn 0 "${SEG7_WARN}.*resolver-unavailable"
mv "${SB}/resolver.parked" "${HDIR}/lib/resolve-path-organization.py"

echo "===== ORGANIZATIONS: one organization, and a count disagreement (CD-2) ====="
clear_orgs; seed_org "$OA"
CUR_NEEDLES="$TAGGED_ONE"
run "[dest:private] one organization only, PII in the body → allow" \
  "$(p_bash "gh issue create ${PRIV} --title T --body \"${E_HIGH} call ${PH}\"")" enforce 0
CUR_NEEDLES="$TAGGED"
clear_orgs; seed_org "$OA"; seed_org "$OB" blank
run "[dest:private] org-b record behind a leading blank line, clean → SEG-007 count-disagreement (enforce)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 2 "${SEG7_BLOCK}.*count-disagreement"
run "[dest:private] org-b record behind a leading blank line, clean → SEG-007 would-block (warn)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" warn 0 "${SEG7_WARN}.*count-disagreement"
clear_orgs; seed_org "$OA"; seed_org "$OB" bom
run "[dest:private] org-b record behind a UTF-8 BOM, clean → SEG-007 count-disagreement" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 2 "${SEG7_BLOCK}.*count-disagreement"
clear_orgs; seed_org "$OA"; seed_org "$OB"
run "[dest:private] control: both records well formed, org-b high → SEG-005" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-high.md\"")" enforce 2 "$SEG5"

echo "===== ORGANIZATIONS: the signs of how many there are (#9290) ====="
# Two signs need no resolver: the record files and the organizations the list names. OR is a
# superseded organization, org-a its successor. The control above holds the two-record case.
OR="org""-old"
TAGGED_REN="${SB}/tagged-renamed.txt"
TAGGED_BAD="${SB}/tagged-malformed.txt"
printf '# protection: organization=%s confidence=high\n%s\n# protection: organization=%s confidence=high\n%s\n' "$OA" "$E_OWN" "$OR" "$E_GROUP" > "$TAGGED_REN"
printf '# protection: organization=%s confidence=high\n%s\n# protection: organization=%s confidence=Fuzzy\n%s\n' "$OB" "$E_HIGH" "$OB" "$E_FUZZY" > "$TAGGED_BAD"
P_CLEAN="$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")"
P_HIGH="$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-high.md\"")"
clear_orgs; seed_org "$OA"
run "[dest:private] one record, a list that names two organizations, clean → SEG-007 count-disagreement (enforce)" "$P_CLEAN" enforce 2 "${SEG7_BLOCK}.*count-disagreement"
run "[dest:private] one record, a list that names two organizations, clean → SEG-007 would-block (warn)" "$P_CLEAN" warn 0 "${SEG7_WARN}.*count-disagreement"
clear_orgs
run "[dest:private] no record folder, a list that names two organizations, clean → SEG-007 count-disagreement" "$P_CLEAN" enforce 2 "${SEG7_BLOCK}.*count-disagreement"
run "[dest:private] no record folder, a list that names two organizations, org-b high → SEG-006" "$P_HIGH" enforce 2 "$SEG6_BLOCK"
CUR_NEEDLES="$TAGGED_ONE"
run "[dest:private] no record folder, a list that names one organization → allow" "$P_HIGH" enforce 0
seed_org "$OA"; : > "${ORGDIR}/organization-${OB}.md"
run "[dest:private] an empty record beside a good one, clean → SEG-007 count-disagreement" "$P_CLEAN" enforce 2 "${SEG7_BLOCK}.*count-disagreement"
# A record of org-b that no reader counts, beside a good record of org-a. The organizations are
# compared by the ids shown, never by how many each sign names.
TAGGED_ONLY_B="${SB}/tagged-only-b.txt"; TAGGED_ONLY_A="${SB}/tagged-only-a.txt"
printf '# protection: organization=%s confidence=high\n%s\n' "$OB" "$E_HIGH" > "$TAGGED_ONLY_B"
printf '# protection: organization=%s confidence=high\n%s\n' "$OA" "$E_OWN" > "$TAGGED_ONLY_A"
seed_port() { # ID OWNER — one Portfolio record, keyed to OWNER
  printf -- '---\nentity_type: Portfolio\nportfolio_id: %s\nlifecycle_state: active\nowner_org_id: %s\n---\n' "$1" "$2" > "${ORGDIR}/$1.md"
}
for way in missing another-type text-above no-fence as-txt in-releases; do
  clear_orgs; seed_org "$OA"; mkdir -p "${ORGDIR}/releases"; REC="${ORGDIR}/organization-${OB}.md"
  B_PAGE="---"$'\n'"entity_type: Organization"$'\n'"organization_id: ${OB}"$'\n'"lifecycle_state: active"$'\n'"---"
  case "$way" in
    another-type) printf '%s\n' "${B_PAGE/entity_type: Organization/entity_type: Company}" > "$REC" ;;
    text-above)   printf 'A note.\n%s\n' "$B_PAGE" > "$REC" ;;
    no-fence)     printf '%s\n' "${B_PAGE//---/}" > "$REC" ;;
    as-txt)       printf '%s\n' "$B_PAGE" > "${REC%.md}.txt" ;;
    in-releases)  printf '%s\n' "$B_PAGE" > "${ORGDIR}/releases/${REC##*/}" ;;
  esac
  CUR_NEEDLES="$TAGGED_ONLY_B"
  run "[dest:private] org-b's record not counted (${way}), the list names only org-b, clean → SEG-007 count-disagreement" "$P_CLEAN" enforce 2 "${SEG7_BLOCK}.*count-disagreement"
  run "[dest:private] org-b's record not counted (${way}), the list names only org-b, org-b high → SEG-006" "$P_HIGH" enforce 2 "$SEG6_BLOCK"
  seed_port port-b "$OB"; CUR_NEEDLES="$TAGGED_ONLY_A"
  run "[dest:private] org-b's record not counted (${way}), a Portfolio keyed to org-b, the list names only org-a → SEG-007 count-disagreement" "$P_CLEAN" enforce 2 "${SEG7_BLOCK}.*count-disagreement"
done
run "[dest:private] and the first step it gives is the record, not the tracker or the list" "$P_CLEAN" enforce 2 "^Override: first restore or repair the record"
clear_orgs; seed_org "$OA"; seed_port port-a "$OA"; seed_port port-n neutral; CUR_NEEDLES="$TAGGED_ONE"
printf 'The fields:\nowner_org_id: org-y\norganization_id: org-z\n' > "${ORGDIR}/fields.md"
run "[dest:private] one organization, its own tag and Portfolio key, a note that quotes the fields → allow" "$P_HIGH" enforce 0
clear_orgs; mkdir -p "${SB}/Claude/projects"; ln -s "${SB}/nowhere" "$ORGDIR"
CUR_NEEDLES="$TAGGED_ONE"
run "[dest:private] a record folder that is a dead link, clean → SEG-007 resolver-unavailable" "$P_CLEAN" enforce 2 "${SEG7_BLOCK}.*resolver-unavailable"
clear_orgs; seed_org "$OR"; seed_org "$OA"
/usr/bin/sed -i.bak "s/^lifecycle_state:/supersedes: ${OR}\\
&/" "${ORGDIR}/organization-${OA}.md"; /bin/rm -f "${ORGDIR}/organization-${OA}.md.bak"
CUR_NEEDLES="$TAGGED_REN"; seed_port port-a "$OA"; seed_port port-o "$OR"
run "[dest:private] a superseded organization and its successor, each with a record, a tag and a Portfolio key → one organization → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/group.md\"")" enforce 0
clear_orgs; seed_org "$OA"; seed_org "$OB"
CUR_NEEDLES="$TAGGED_BAD"
run "[dest:private] a list with a malformed header, clean → SEG-007 list-malformed (enforce)" "$P_CLEAN" enforce 2 "${SEG7_BLOCK}.*list-malformed"
run "[dest:private] a list with a malformed header, clean → SEG-007 would-block (warn)" "$P_CLEAN" warn 0 "${SEG7_WARN}.*list-malformed"
run "[dest:private] a list with a malformed header, an entry of a well-formed block → SEG-005" "$P_HIGH" warn 2 "$SEG5"

echo "===== ORGANIZATIONS: shared values and containment overlaps (FM-4) ====="
CUR_NEEDLES="$TAGGED_FM4"
run "[dest:private] [form:body-file-quoted] FM-4: org-a's longer entry contains org-b's → shared → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/group.md\"")" enforce 0
run "[dest:private] [form:body-file-quoted] FM-4 control: an org-b-only entry with no overlap → SEG-005" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-only.md\"")" enforce 2 "$SEG5"
run "[dest:public] [form:body-file-quoted] FM-4 public twin: the overlapping line still blocks at a public destination → SEG-004" \
  "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${ORGW}/group.md\"")" warn 2 "BLOCK-SCOPE-SEG-004"
# own_word and own_part WHAT OWN THEIRS: org-a, which the tracker is bound to, holds OWN, org-b holds
# THEIRS, and the filing carries THEIRS. An own entry that stands in THEIRS as whole words excuses
# it. One that is only part of a word there does not.
own_filing() {
  printf '# protection: organization=%s confidence=high\n%s\n# protection: organization=%s confidence=high\n%s\n' "$OA" "$1" "$OB" "$2" > "${SB}/own.txt"
  CUR_NEEDLES="${SB}/own.txt"; OWN_FILING="$(p_bash "gh issue comment 1 ${PRIV} --body \"The $2 report.\"")"
}
own_word() { own_filing "$2" "$3"; run "[dest:private] own entry, $1: '$2' excuses '$3' → allow" "$OWN_FILING" enforce 0; }
own_part() { own_filing "$2" "$3"; run "[dest:private] own entry, $1: '$2' does not excuse '$3' → SEG-005" "$OWN_FILING" warn 2 "$SEG5"; }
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
own_filing "Kite Example Holdings" "AM"
run "[dest:private] org-b's entry inside one of org-a's own, in org-a's own name → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body \"The Kite Example Holdings report.\"")" enforce 0
CUR_NEEDLES="$TAGGED"

echo "===== ORGANIZATIONS: a value two other organizations share (F-02) ====="
# scan_set leaves out another organization's entry on either of two rules: two or more
# organizations list the value, or one of the head's own entries excuses it, because the value is
# part of that entry or the entry stands in the value as whole words. The FM-4 and own-entry arms
# above pin the second rule. These pin the first alone: org-b and org-c list the value, the head
# does not, and none of org-a's entries excuses it. The two lists differ only in whether org-c
# lists it.
OC="org""-c"
E_PAIR="Paired"" Value"
E_CONLY="OrgC"" Only Entry"
TAGGED_BC="${SB}/tagged-bc.txt"
TAGGED_B1="${SB}/tagged-b1.txt"
{ printf '# protection: organization=%s confidence=high\n%s\n' "$OA" "$E_OWN"
  printf '# protection: organization=%s confidence=high\n%s\n' "$OB" "$E_PAIR"
  printf '# protection: organization=%s confidence=high\n%s\n%s\n' "$OC" "$E_CONLY" "$E_PAIR"; } > "$TAGGED_BC"
{ printf '# protection: organization=%s confidence=high\n%s\n' "$OA" "$E_OWN"
  printf '# protection: organization=%s confidence=high\n%s\n' "$OB" "$E_PAIR"
  printf '# protection: organization=%s confidence=high\n%s\n' "$OC" "$E_CONLY"; } > "$TAGGED_B1"
printf '%s review\n' "$E_PAIR" > "${ORGW}/pair.md"
seed_org "$OC"
CUR_NEEDLES="$TAGGED_BC"
run "[dest:private] [form:body-file-quoted] F-02: bound org-a, a value org-b and org-c both list (not the head) → shared → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/pair.md\"")" enforce 0
CUR_NEEDLES="$TAGGED_B1"
run "[dest:private] [form:body-file-quoted] F-02 control: the same value listed under org-b only → SEG-005" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/pair.md\"")" enforce 2 "$SEG5"
seed_org_trackers ""
CUR_NEEDLES="$TAGGED_BC"
run "[dest:private] [form:body-file-quoted] F-02 unplaceable twin: unbound tracker, the value org-b and org-c list → SEG-007 binding-absent (enforce)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/pair.md\"")" enforce 2 "${SEG7_BLOCK}.*binding-absent"
if /usr/bin/grep -qF 'BLOCK-SCOPE-SEG-006' "${SB}/err"; then
  printf 'FAIL: F-02 unplaceable twin: its stderr carries no SEG-006\n'; FAIL=$((FAIL+1))
else
  printf 'PASS: F-02 unplaceable twin: its stderr carries no SEG-006\n'; PASS=$((PASS+1))
fi
clear_orgs; seed_org "$OA"; seed_org "$OB"
seed_org_trackers "$BIND_A"
CUR_NEEDLES="$TAGGED"

echo "===== ORGANIZATIONS: public twins (a tagged list still blocks at a public destination) ====="
run "[dest:public] [form:body-file-quoted] tagged list, org-b high via quoted --body-file → SEG-004" \
  "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${ORGW}/b-high.md\"")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:body-file-var] tagged list, org-b high via F=…; --body-file \"\$F\" → SEG-004" \
  "$(p_bash "F=${ORGW}/b-high.md; gh issue comment 1 ${PUB} --body-file \"\$F\"")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:gh-api-input] tagged list, org-b high via gh api --input → SEG-004" \
  "$(p_bash "gh api repos/owner/public-repo/issues/1/comments --input ${ORGW}/in-b-high.json")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:body-file-quoted] tagged list, org-b fuzzy → SEG-004 (non-regression)" \
  "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${ORGW}/b-fuzzy.md\"")" warn 2 "BLOCK-SCOPE-SEG-004"
run "[dest:public] [form:body-file-quoted] tagged list, a shared value → SEG-004 (non-regression)" \
  "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${ORGW}/shared.md\"")" warn 2 "BLOCK-SCOPE-SEG-004"

echo "===== ORGANIZATIONS: the unmapped branch's every-organization scan (CD-3) ====="
run "[dest:unmapped] MCP comment verb (cloudId, issueIdOrKey, commentBody) carrying org-b's entry → SEG-006 (enforce)" \
  "$(p_mcp 'mcp__jira__addCommentToJiraIssue' "$("$JQ" -n --arg b "${E_HIGH} kickoff" '{cloudId:"cloud-x",issueIdOrKey:"PROJ-1",commentBody:$b}')")" enforce 2 "$SEG6_BLOCK"
run "[dest:unmapped] MCP comment verb carrying org-b's entry → SEG-006 would-block (warn)" \
  "$(p_mcp 'mcp__jira__addCommentToJiraIssue' "$("$JQ" -n --arg b "${E_HIGH} kickoff" '{cloudId:"cloud-x",issueIdOrKey:"PROJ-1",commentBody:$b}')")" warn 0 "$SEG6_WARN"
run "[dest:unmapped] MCP edit verb (fields.description) carrying org-b's entry → SEG-006" \
  "$(p_mcp 'mcp__jira__editJiraIssue' "$("$JQ" -n --arg b "${E_HIGH} kickoff" '{cloudId:"cloud-x",issueIdOrKey:"PROJ-1",fields:{description:$b}}')")" enforce 2 "$SEG6_BLOCK"
run "[dest:unmapped] control: the same comment with no entry → SEG-001" \
  "$(p_mcp 'mcp__jira__addCommentToJiraIssue' '{"cloudId":"cloud-x","issueIdOrKey":"PROJ-1","commentBody":"generic status update"}')" enforce 2 "BLOCK-SCOPE-SEG-001"

echo "===== ORGANIZATIONS: a name split by spacing or one line break (#9290, D-S34) ====="
# The same rule as the write guard and the sweep. H1 and H2 are the two words of org-b's high
# entry, F1 and F2 the two halves of its fuzzy one.
H1="${E_HIGH%% *}"; H2="${E_HIGH#* }"; F1="${E_FUZZY% *}"; F2="${E_FUZZY##* }"
NBSP=$'\xc2\xa0'
mcp_priv() { # title body — an MCP filing to the bound private tracker
  p_mcp 'mcp__github__create_issue' "$("$JQ" -n --arg t "$1" --arg b "$2" '{repo:"owner/private-repo",title:$t,body:$b}')"
}
mcp_unmapped() { # body — an MCP comment no tracker places
  p_mcp 'mcp__jira__addCommentToJiraIssue' "$("$JQ" -n --arg b "$1" '{cloudId:"cloud-x",issueIdOrKey:"PROJ-1",commentBody:$b}')"
}
split_case() { # name text — org-b's high name split this way, refused on both paths under warn
  printf '%s\n' "$2" > "${ORGW}/split.md"
  run "[dest:private] [form:body-inline] $1 → SEG-005" "$(p_bash "gh issue comment 1 ${PRIV} --body \"$2\"")" warn 2 "$SEG5"
  run "[dest:private] [form:body-file-quoted] $1 → SEG-005" "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/split.md\"")" warn 2 "$SEG5"
  run "[dest:private] [form:mcp] $1 → SEG-005" "$(mcp_priv "weekly status" "$2")" warn 2 "$SEG5"
}
split_case "wrapped onto the next line" "kickoff for ${H1}"$'\n'"${H2} today"
split_case "a double space" "kickoff for ${H1}  ${H2} today"
split_case "a no-break space" "kickoff for ${H1}${NBSP}${H2} today"
run "[dest:private] a blank line between the two words → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body \"kickoff for ${H1}"$'\n\n'"${H2} today\"")" enforce 0
run "[dest:private] a wrapped fuzzy name → SEG-006 (enforce)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body \"invoice from ${F1}"$'\n'"${F2} today\"")" enforce 2 "$SEG6_BLOCK"
run "[dest:private] a wrapped fuzzy name → SEG-006 would-block (warn)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body \"invoice from ${F1}"$'\n'"${F2} today\"")" warn 0 "$SEG6_WARN"
run "[dest:unmapped] a wrapped high name → SEG-006 (enforce)" \
  "$(mcp_unmapped "kickoff for ${H1}"$'\n'"${H2} today")" enforce 2 "$SEG6_BLOCK"
run "[dest:unmapped] a wrapped high name → SEG-006 would-block (warn)" \
  "$(mcp_unmapped "kickoff for ${H1}"$'\n'"${H2} today")" warn 0 "$SEG6_WARN"

echo "===== PUBLIC: the matching rule every tracker shares (#9290) ====="
# The split forms of the section above, at the public destination. A hit there is SEG-004 whoever
# the entry is tagged for, so it refuses at warn and at enforce; off is the whole guard off.
SEG4='BLOCK-SCOPE-SEG-004\] BLOCKED .always-enforce.*\(localized-needle\)'
SEG3_BLOCK='BLOCK-SCOPE-SEG-003\] BLOCKED: the organization-scan core is unavailable'
SEG3_LIST='BLOCK-SCOPE-SEG-003\] BLOCKED: the protection list is there and cannot be read as text .list-unreadable.'
SEG3_WARN='BLOCK-SCOPE-SEG-003\] WARN .would-block.*the organization-scan core is unavailable'
mcp_pub() { # title body — an MCP filing to the public tracker
  p_mcp 'mcp__github__create_issue' "$("$JQ" -n --arg t "$1" --arg b "$2" '{repo:"owner/public-repo",title:$t,body:$b}')"
}
pub_body() { p_bash "gh issue comment 1 ${PUB} --body \"$1\""; }
split_public() { # name text — refused at warn and at enforce on every path, silent at off
  printf '%s\n' "$2" > "${ORGW}/split.md"
  run "[dest:public] [form:body-inline] $1 → SEG-004 (warn)" "$(pub_body "$2")" warn 2 "$SEG4"
  run "[dest:public] [form:body-inline] $1 → SEG-004 (enforce)" "$(pub_body "$2")" enforce 2 "$SEG4"
  run "[dest:public] [form:body-inline] $1 → allow (off)" "$(pub_body "$2")" off 0
  run "[dest:public] [form:body-file-quoted] $1 → SEG-004 (warn)" "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${ORGW}/split.md\"")" warn 2 "$SEG4"
  run "[dest:public] [form:mcp] $1 → SEG-004 (warn)" "$(mcp_pub "weekly status" "$2")" warn 2 "$SEG4"
}
split_public "wrapped onto the next line" "kickoff for ${H1}"$'\n'"${H2} today"
split_public "a double space" "kickoff for ${H1}  ${H2} today"
split_public "a no-break space" "kickoff for ${H1}${NBSP}${H2} today"
split_public "wrapped inside a block quote" "> kickoff for ${H1}"$'\n'"> ${H2} today"
split_public "a wrapped fuzzy name" "invoice from ${F1}"$'\n'"${F2} today"
# What the row holds: the digest of the lines the name spans, joined by one space.
run "[dest:public] a wrapped name, for its row → SEG-004" "$(pub_body "public notes on ${H1}"$'\n'"${H2} today")" warn 2 "$SEG4"
if [ "$(/usr/bin/tail -1 "${HDIR}/block-log.jsonl" | "$JQ" -r .evidence_digest)" = "$(printf 'public notes on %s %s today' "$H1" "$H2" | /usr/bin/shasum -a 256 | /usr/bin/cut -c1-16)" ]; then
  printf 'PASS: [dest:public] the row of a wrapped name digests the lines it spans\n'; PASS=$((PASS+1))
else
  printf 'FAIL: [dest:public] the row of a wrapped name digests the lines it spans\n'; FAIL=$((FAIL+1))
fi
run "[dest:public] a blank line between the two words → allow" "$(pub_body "kickoff for ${H1}"$'\n\n'"${H2} today")" enforce 0
run "[dest:public] a list item between the two words → allow" "$(pub_body "- kickoff for ${H1}"$'\n'"- ${H2} today")" enforce 0
run "[dest:public] a heading between the two words → allow" "$(pub_body "kickoff for ${H1}"$'\n'"## ${H2} today")" enforce 0
run "[dest:public] [form:body-inline] a title and a body that join into the name → allow" \
  "$(p_bash "gh issue create ${PUB} --title \"kickoff for ${H1}\" --body \"${H2} rollout\"")" enforce 0
run "[dest:public] [form:mcp] a title and a body that join into the name → allow" \
  "$(mcp_pub "kickoff for ${H1}" "${H2} rollout")" enforce 0
# A long text is read whole, and a clean one passes.
/usr/bin/awk 'BEGIN { for (i = 0; i < 2000; i++) print "an ordinary line of about fifty characters, no " i }' > "${ORGW}/long.md"
run "[dest:public] [form:body-file-quoted] 90 KB of ordinary lines → allow" "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${ORGW}/long.md\"")" enforce 0
printf '%s\n' "kickoff for ${H1}" "${H2} today" >> "${ORGW}/long.md"
run "[dest:public] [form:body-file-quoted] a wrapped name below them → SEG-004" "$(p_bash "gh issue comment 1 ${PUB} --body-file \"${ORGW}/long.md\"")" enforce 2 "$SEG4"
# An accented letter is one letter, however the text or the list stores it.
printf 'Caf\303\251 %s\n' "$H2" > "${SB}/accent-list.txt"; printf 'Cafe\314\201 %s\n' "$H2" > "${SB}/accent-apart-list.txt"
CUR_NEEDLES="${SB}/accent-list.txt"
run "[dest:public] an entry with an accent, the text stores it as its own character → SEG-004" "$(pub_body $'kickoff for Cafe\xcc\x81 '"${H2} today")" warn 2 "$SEG4"
run "[dest:public] control: the words without the accent → allow" "$(pub_body "kickoff for Cafe ${H2} today")" enforce 0
CUR_NEEDLES="${SB}/accent-apart-list.txt"
run "[dest:public] the list stores it so, and the text does not → SEG-004" "$(pub_body $'kickoff for Caf\xc3\xa9 '"${H2} today")" warn 2 "$SEG4"
CUR_NEEDLES="$TAGGED"
seed_allowlist "${H1} ${H2} today"
run "[dest:public] a wrapped name the allowlist exempts → allow" "$(pub_body "kickoff for ${H1}"$'\n'"${H2} today")" enforce 0
run "[dest:public] control: another wrapped line the allowlist does not hold → SEG-004" "$(pub_body "kickoff for ${H1}"$'\n'"${H2} rollout")" enforce 2 "$SEG4"
seed_allowlist ""

# Every entry counts at any number of organizations: one's own name, the neutral block, and a
# list with no header at all.
clear_orgs; seed_org "$OA"; CUR_NEEDLES="$TAGGED_ONE"
run "[dest:public] one organization, its own wrapped name → SEG-004" "$(pub_body "kickoff for ${H1}"$'\n'"${H2} today")" warn 2 "$SEG4"
clear_orgs; CUR_NEEDLES="$NEEDLES"
run "[dest:public] no organization, an untagged list, a wrapped name → SEG-004" "$(pub_body "the Acme"$'\n'"Cutover plan")" warn 2 "$SEG4"
run "[dest:public] control: the same words apart → allow" "$(pub_body "the Acme plan"$'\n'"for the Cutover")" enforce 0

# The scan core out: the line scan still decides, and the pass that did not run is SEG-003.
for _part in org-scan.sh org-scan.py; do
  mv "${HDIR}/lib/${_part}" "${SB}/${_part}.parked"
  run "[dest:public] ${_part} missing, a clean filing → SEG-003 (enforce)" "$(pub_body "generic status update")" enforce 2 "$SEG3_BLOCK"
  run "[dest:public] ${_part} missing, a clean filing → SEG-003 would-block (warn)" "$(pub_body "generic status update")" warn 0 "$SEG3_WARN"
  run "[dest:public] ${_part} missing, a clean filing → allow (off)" "$(pub_body "generic status update")" off 0
  run "[dest:public] ${_part} missing, a name on one line → SEG-004 (warn)" "$(pub_body "the Acme Cutover plan")" warn 2 "$SEG4"
  CUR_NEEDLES="${SB}/no-such-list.txt"
  run "[dest:public] ${_part} missing and no list to look in → allow" "$(pub_body "generic status update")" enforce 0
  CUR_NEEDLES="$NEEDLES"
  mv "${SB}/${_part}.parked" "${HDIR}/lib/${_part}"
done
CUR_NEEDLES="$SB"
run "[dest:public] a list that is there and cannot be read → SEG-003 (enforce)" "$(pub_body "generic status update")" enforce 2 "$SEG3_LIST"
ln -s "${SB}/no-such-list.txt" "${SB}/dead-list.txt"; CUR_NEEDLES="${SB}/dead-list.txt"
run "[dest:public] a list that is a dead link → SEG-003 (enforce)" "$(pub_body "generic status update")" enforce 2 "$SEG3_LIST"
python3 -c 'import sys; open(sys.argv[2], "wb").write(open(sys.argv[1], encoding="utf-8").read().encode("utf-16"))' "$NEEDLES" "${SB}/utf16-list.txt"; CUR_NEEDLES="${SB}/utf16-list.txt"
run "[dest:public] a list saved as UTF-16 → SEG-003 (enforce)" "$(pub_body "generic status update")" enforce 2 "$SEG3_LIST"
printf '\357\273\277%s\n' "$E_HIGH" > "${SB}/bom-list.txt"; CUR_NEEDLES="${SB}/bom-list.txt"
run "[dest:public] an entry on the first line of a list that starts with a byte-order mark → SEG-004" "$(pub_body "kickoff for ${E_HIGH} today")" warn 2 "$SEG4"
run "[dest:public] control: the same list, a clean filing → allow" "$(pub_body "generic status update")" enforce 0
clear_orgs; seed_org "$OA"; seed_org "$OB"; seed_org_trackers "$BIND_A"
printf '# protection: organization=%s confidence=high\nCaf\303\251 %s\n' "$OB" "$H2" > "${SB}/accent-tagged.txt"; CUR_NEEDLES="${SB}/accent-tagged.txt"
run "[dest:private] org-b's entry with an accent, the text stores it as its own character → SEG-005" "$(p_bash "gh issue comment 1 ${PRIV} --body \"kickoff for Cafe"$'\xcc\x81'" ${H2} today\"")" enforce 2 "$SEG5"
printf '\357\273\277# protection: organization=%s confidence=high\n%s\n' "$OB" "$E_HIGH" > "${SB}/bom-tagged.txt"; CUR_NEEDLES="${SB}/bom-tagged.txt"
run "[dest:private] a header on the first line of a list that starts with a byte-order mark, org-b high → SEG-005" "$P_HIGH" enforce 2 "$SEG5"
CUR_NEEDLES="$TAGGED"

echo "===== ORGANIZATIONS: a filing's sources are read apart (#9290) ====="
printf '%s rollout\n' "$H2" > "${ORGW}/second-half.md"
"$JQ" -n --arg t "${H2} rollout" --arg b "kickoff for ${H1}" '{title:$t,body:$b}' > "${ORGW}/split.json"
run "[dest:private] [form:body-inline] a title and a body that join into the name → allow" \
  "$(p_bash "gh issue create ${PRIV} --title \"kickoff for ${H1}\" --body \"${H2} rollout\"")" enforce 0
run "[dest:private] [form:body-file-quoted] a title and a body file that join into the name → allow" \
  "$(p_bash "gh issue create ${PRIV} --title \"kickoff for ${H1}\" --body-file \"${ORGW}/second-half.md\"")" enforce 0
run "[dest:private] [form:body-inline] two bodies in one command that join into the name → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body \"kickoff for ${H1}\" && gh issue comment 2 ${PRIV} --body \"${H2} rollout\"")" enforce 0
run "[dest:private] [form:mcp] a title and a body that join into the name → allow" \
  "$(mcp_priv "kickoff for ${H1}" "${H2} rollout")" enforce 0
run "[dest:private] [form:mcp] a title of two lines and a body that join into the name → allow" \
  "$(mcp_priv "weekly"$'\n'"kickoff for ${H1}" "${H2} rollout")" enforce 0
run "[dest:private] a wrapped name in the body behind a title → SEG-005 (the cut is at the source)" \
  "$(p_bash "gh issue create ${PRIV} --title \"weekly status\" --body \"kickoff for ${H1}"$'\n'"${H2} rollout\"")" enforce 2 "$SEG5"
run "[dest:private] [form:api-input] named limit: a JSON payload is one source, its body then its title, and the two still join → SEG-005" \
  "$(p_bash "gh api repos/owner/private-repo/issues --input \"${ORGW}/split.json\"")" enforce 2 "$SEG5"
# Counts that do not add up are not used: the filing is read joined, never skipped.
cp "${HDIR}/lib/hosted-body.sh" "${SB}/hosted-body.counts"
printf 'eval "_hbx_$(declare -f hosted_body_extract)"\nhosted_body_extract() { _hbx_hosted_body_extract "$@"; HB_SOURCES="${HB_SOURCES}9"; return 0; }\n' >> "${HDIR}/lib/hosted-body.sh"
run "[dest:private] source counts that do not add up: read joined, a title and a body that join → SEG-005" \
  "$(p_bash "gh issue create ${PRIV} --title \"kickoff for ${H1}\" --body \"${H2} rollout\"")" enforce 2 "$SEG5"
run "[dest:private] source counts that do not add up: a clean filing → allow" \
  "$(p_bash "gh issue create ${PRIV} --title \"weekly status\" --body \"all on track\"")" enforce 0
cp "${SB}/hosted-body.counts" "${HDIR}/lib/hosted-body.sh"

echo "===== ORGANIZATIONS: the shared tracker parser (CD-1 parity) ====="
# Inline comments are read by every arm above: the binding and the scope lines carry one.
seed_prefix_trackers() { # first second — owner/repo (org-a) and owner/repo-b (org-b), in the given order
  { printf '[identity]\noperator_name = "Test Operator"\n'
    for _t in "$@"; do
      case "$_t" in
        a) printf '[trackers.ta]\nplatform = "github-issues"\nidentifier = "owner/repo"\nscope = "private"\norganization = "%s"\n' "$OA" ;;
        b) printf '[trackers.tb]\nplatform = "github-issues"\nidentifier = "owner/repo-b"\nscope = "private"\norganization = "%s"\n' "$OB" ;;
      esac
    done; } > "$OPTOML"
}
for _order in "a b" "b a"; do
  # shellcheck disable=SC2086
  seed_prefix_trackers $_order
  run "[dest:private] parity (order ${_order}): owner/repo resolves to its own tracker, org-b high → SEG-005" \
    "$(p_bash "gh issue comment 1 --repo owner/repo --body-file \"${ORGW}/b-high.md\"")" enforce 2 "$SEG5"
  run "[dest:private] parity (order ${_order}): owner/repo-b resolves to its own tracker, org-b's entry → allow" \
    "$(p_bash "gh issue comment 1 --repo owner/repo-b --body-file \"${ORGW}/b-high.md\"")" enforce 0
done
clear_orgs
{ printf '[trackers.app]\nplatform = "github-issues"\nidentifier = "owner/app"\nscope = "private"\n'
  printf '[trackers.docs]\nplatform = "github-issues"\nidentifier = "owner/app-docs"\nscope = "public"\n'; } > "$OPTOML"
run "[dest:public] parity: a private owner/app listed first does not capture owner/app-docs → SEG-004" \
  "$(p_bash "gh issue create --repo owner/app-docs --title T --body \"call ${PH}\"")" enforce 2 "BLOCK-SCOPE-SEG-004"
CUR_NEEDLES="$TAGGED_ONE"
run "[dest:private] parity: owner/app itself still resolves private → allow" \
  "$(p_bash "gh issue create --repo owner/app --title T --body \"call ${PH}\"")" enforce 0
CUR_NEEDLES="$TAGGED"; seed_org "$OA"; seed_org "$OB"
seed_org_trackers "$BIND_A"

echo "===== ORGANIZATIONS: the hoisted read's error model and source identity (W5-C8332) ====="
cp "${HDIR}/lib/hosted-body.sh" "${SB}/hosted-body.real"
cp "${SB}/hosted-body.real" "${HDIR}/lib/hosted-body.sh"
printf 'hosted_body_extract() { HB_STATUS=ok; HB_TEXT=""; HB_SOURCES=""; HB_UNREAD=""; HB_FORMS=""; return 0; }\n' >> "${HDIR}/lib/hosted-body.sh"
run "[dest:private] [form:body-file-quoted] a reader that reports ok with empty text fails its canary → SEG-002 (enforce)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 2 "$SEG2_PRIV"
run "[dest:private] [form:body-file-quoted] a reader that reports ok with empty text fails its canary → SEG-002 would-block (warn)" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" warn 0 'BLOCK-SCOPE-SEG-002\] WARN .would-block'
/usr/bin/sed -e 's#^_HB_AWK=/usr/bin/awk#_HB_AWK=/usr/bin/false#' "${SB}/hosted-body.real" > "${HDIR}/lib/hosted-body.sh"
run "[dest:private] [form:body-file-quoted] a reader whose awk is /usr/bin/false → SEG-002" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/clean.md\"")" enforce 2 "$SEG2_PRIV"
cp "${SB}/hosted-body.real" "${HDIR}/lib/hosted-body.sh"
run "[dest:private] [form:body-file-var] an unrelated python here-document does not mark --body-file \"\$F\" read → SEG-002" \
  "$(p_bash "python3 - <<'PY'"$'\n'"print(1)"$'\n'"PY"$'\n'"gh issue comment 1 ${PRIV} --body-file \"\$F\"")" enforce 2 "$SEG2_PRIV"
run "[dest:private] [form:body-file-var] cat > \"\$P\" here-document with org-b high, posted by --body-file \"\$P\" → SEG-005" \
  "$(p_bash "P=${ORGW}/c8332-high.md; cat > \"\$P\" <<'EOF'"$'\n'"${E_HIGH} kickoff"$'\n'"EOF"$'\n'"gh issue comment 1 ${PRIV} --body-file \"\$P\"")" warn 2 "$SEG5"
run "[dest:private] [form:body-file-var] cat > \"\$P\" here-document with org-b fuzzy, posted by --body-file \"\$P\" → SEG-006" \
  "$(p_bash "P=${ORGW}/c8332-fuzzy.md; cat > \"\$P\" <<'EOF'"$'\n'"${E_FUZZY} invoice"$'\n'"EOF"$'\n'"gh issue comment 1 ${PRIV} --body-file \"\$P\"")" enforce 2 "$SEG6_BLOCK"

echo "===== ORGANIZATIONS: the workspace root's three tiers (FM-10) ====="
FMW="${SB}/Claude/.claude/hooks"
mkdir -p "${FMW}" "${SB}/fm10-home"
cp -R "${HDIR}/." "${FMW}/"
cp "$ALLOWLIST" "${SB}/Claude/.claude/scope-segregation-allowlist.txt"
# run_fm10 <name> <payload> <expected_exit> [pattern] — CLAUDE_WORKSPACE_ROOT unset, HOME
# a folder with no Claude/, the hook deployed under ${SB}/Claude/.claude/hooks/.
run_fm10() {
  local rc=0 err ok=1
  printf 'enforce' > "${FMW}/.scope-segregation-mode"
  env -u CLAUDE_WORKSPACE_ROOT HOME="${SB}/fm10-home" PMO_PLATFORM_CONFIG_ROOT="${SB}/.config/pmo-platform" \
    PMO_LOCALIZED_NEEDLES="$CUR_NEEDLES" /bin/bash "${FMW}/block-scope-segregation.sh" <<< "$2" >/dev/null 2>"${SB}/err" || rc=$?
  err="$(/bin/cat "${SB}/err")"
  /bin/cat "${SB}/err" >> "$ORG_ERR_ALL"
  [ "$rc" != "$3" ] && ok=0
  if [ -n "${4:-}" ] && ! /usr/bin/grep -qE "$4" <<< "$err"; then ok=0; fi
  if [ "$ok" = 1 ]; then printf 'PASS: %s\n' "$1"; PASS=$((PASS+1));
  else printf 'FAIL: %s (exp_exit=%s got=%s)\n  stderr: %s\n' "$1" "$3" "$rc" "$err"; FAIL=$((FAIL+1)); fi
}
run_fm10 "[dest:private] FM-10: root from the deployed hook's folder, records there, org-b high → SEG-005" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-high.md\"")" 2 "$SEG5"
clear_orgs; CUR_NEEDLES="$TAGGED_ONE"
run_fm10 "[dest:private] FM-10 control: the same filing with no records → allow" \
  "$(p_bash "gh issue comment 1 ${PRIV} --body-file \"${ORGW}/b-high.md\"")" 0
CUR_NEEDLES="$TAGGED"
seed_org "$OA"; seed_org "$OB"

echo "===== ORGANIZATIONS: a tracker whose organization is closed or archived ====="
# org-a is the closed one, and both trackers are bound to it. Each refusal arm has the same
# filing accepted where it should be, so no other rule can answer in SEG-008's place.
SEG8_POSTURE='BLOCK-SCOPE-SEG-008\] BLOCKED \(always-enforce; filing → closed or archived organization'
SEG8_CLOSED="${SEG8_POSTURE}.*bound to is closed"
SEG8_ARCHIVED="${SEG8_POSTURE}.*bound to is archived"
P_PUB_CLEAN="$(p_bash "gh issue create --repo owner/public-repo --title T --body \"generic status update\"")"
P_PUB_HIGH="$(p_bash "gh issue create --repo owner/public-repo --title T --body \"${E_HIGH} kickoff\"")"
P_MCP_CLEAN="$(p_mcp 'mcp__gh__createIssue' '{"repo":"owner/private-repo","title":"T","body":"generic status update"}')"
# state_world STATE — org-a in STATE beside an active org-b, both trackers bound to org-a.
state_world() { clear_orgs; seed_org "$OA" "" "$1"; seed_org "$OB"; seed_org_trackers "$BIND_A"; printf '%s\n' "$BIND_A" >> "$OPTOML"; CUR_NEEDLES="$TAGGED"; }

state_world active
run "[state:closed] control: the organization is active, clean → allow" "$P_CLEAN" enforce 0
run "[state:closed] control: the organization is active, public tracker, clean → allow" "$P_PUB_CLEAN" enforce 0
state_world closed
run "[state:closed] closed organization's tracker, clean → SEG-008 (warn: always-block)" "$P_CLEAN" warn 2 "$SEG8_CLOSED"
run "[state:closed] closed organization's tracker, clean → SEG-008 (enforce)" "$P_CLEAN" enforce 2 "$SEG8_CLOSED"
run "[state:closed] and the way forward names reopening" "$P_CLEAN" enforce 2 "^Override: file to a tracker of an active organization, or have the operator reopen"
run "[state:closed] closed organization's tracker, off → the whole guard is off" "$P_CLEAN" off 0
run "[state:closed] closed organization's tracker, an MCP filing → SEG-008 (warn)" "$P_MCP_CLEAN" warn 2 "$SEG8_CLOSED"
run "[state:closed] closed organization's tracker, another organization's entry → SEG-008, nothing scanned" "$P_HIGH" warn 2 "$SEG8_CLOSED"
run "[state:closed] closed organization's public tracker, clean → SEG-008 (warn)" "$P_PUB_CLEAN" warn 2 "$SEG8_CLOSED"
run "[state:closed] closed organization's public tracker, clean → SEG-008 (enforce)" "$P_PUB_CLEAN" enforce 2 "$SEG8_CLOSED"
seed_allowlist "generic status update"
run "[state:closed] closed organization's tracker, an exempted text → SEG-008 (the exemption is for content)" "$P_CLEAN" warn 2 "$SEG8_CLOSED"
seed_allowlist ""
CUR_NEEDLES="$NEEDLES"
run "[state:closed] closed organization's tracker, a list with no tags → SEG-008, not SEG-007" "$P_CLEAN" enforce 2 "$SEG8_CLOSED"
state_world active; CUR_NEEDLES="$NEEDLES"
run "[state:closed] control: active, a list with no tags → SEG-007 list-untagged" "$P_CLEAN" enforce 2 "${SEG7_BLOCK}.*list-untagged"
state_world archived
run "[state:closed] archived organization's tracker, clean → SEG-008 (warn: always-block)" "$P_CLEAN" warn 2 "$SEG8_ARCHIVED"
run "[state:closed] archived organization's public tracker, clean → SEG-008 (warn)" "$P_PUB_CLEAN" warn 2 "$SEG8_ARCHIVED"

# org-b is closed and org-a, the bound one, is active: another organization's state decides nothing.
clear_orgs; seed_org "$OA"; seed_org "$OB" "" closed
run "[state:closed] control: only the other organization is closed, clean → allow" "$P_CLEAN" enforce 0
run "[state:closed] control: only the other organization is closed, its entry to the public tracker → SEG-004" \
  "$P_PUB_HIGH" warn 2 "BLOCK-SCOPE-SEG-004"
clear_orgs; seed_org "$OA" "" closed; CUR_NEEDLES="$TAGGED_ONE"
run "[state:closed] control: the only organization is closed, clean → allow" "$P_CLEAN" enforce 0
run "[state:closed] control: the only organization is closed, public tracker, clean → allow" "$P_PUB_CLEAN" enforce 0
# The binding names a superseded organization, closed, whose current record is active.
clear_orgs; seed_org "$OR" "" closed; seed_org "$OA" "" active "$OR"; seed_org "$OB"
seed_org_trackers "organization = \"${OR}\""; CUR_NEEDLES="$TAGGED"
run "[state:closed] control: a superseded id whose current record is active, clean → allow" "$P_CLEAN" enforce 0

echo "===== ORGANIZATIONS: a bound public tracker whose organization cannot be placed ====="
# The content rules decide first, in both modes; SEG-007 answers only when they found nothing.
SEG4='BLOCK-SCOPE-SEG-004\] BLOCKED'
STATE_OPEN='so nothing shows whether this tracker.s organization is closed or archived'
P_PUB_UNREAD="$(p_bash "F=\$(mktemp); gh issue comment 1 --repo owner/public-repo --body-file \"\$F\"")"
# bind_pub [BINDING-LINE] — both trackers, the public one bound by the given line, or unbound.
bind_pub() { seed_org_trackers "$BIND_A"; [ -z "${1:-}" ] || printf '%s\n' "$1" >> "$OPTOML"; }
# unplaced_pub WHAT CAUSE — the four answers of one way the organization cannot be placed.
unplaced_pub() {
  run "[state:unplaced] ${1}, clean → SEG-007 ${2} (enforce)" "$P_PUB_CLEAN" enforce 2 "${SEG7_BLOCK}.*${2}.*${STATE_OPEN}"
  run "[state:unplaced] ${1}, clean → SEG-007 would-block (warn)" "$P_PUB_CLEAN" warn 0 "${SEG7_WARN}.*${2}.*${STATE_OPEN}"
  run "[state:unplaced] ${1}, an entry in the text → SEG-004 (enforce)" "$P_PUB_HIGH" enforce 2 "$SEG4"
  run "[state:unplaced] ${1}, an entry in the text → SEG-004 (warn: always-block)" "$P_PUB_HIGH" warn 2 "$SEG4"
}
clear_orgs; seed_org "$OA"; seed_org "$OB"; CUR_NEEDLES="$TAGGED"
bind_pub "organization = \"${OG}\""
unplaced_pub "the binding names an unknown organization" binding-unresolvable
_wr0="$(wl_rows)"
run "[state:unplaced] the warn answer again, for its log row" "$P_PUB_CLEAN" warn 0 "$SEG7_WARN"
_wrule="$(wl_rows) $("$JQ" -s -r 'last.rule // "none"' "$WLOG" 2>/dev/null || printf 'unreadable')"
_ok=0; [ "$_wrule" = "$((_wr0 + 1)) BLOCK-SCOPE-SEG-007" ] && _ok=1
assert_cond "[state:unplaced] and it adds one warn-log row, with rule SEG-007" "$_ok" "rows ${_wr0}, then ${_wrule}"
run "[state:unplaced] a body nobody can read → SEG-002, not SEG-007 (enforce)" "$P_PUB_UNREAD" enforce 2 'BLOCK-SCOPE-SEG-002\] BLOCKED'
run "[state:unplaced] a body nobody can read → SEG-002, not SEG-007 (warn)" "$P_PUB_UNREAD" warn 0 'BLOCK-SCOPE-SEG-002\] WARN'
bind_pub
run "[state:unplaced] control: the public tracker is unbound, clean → allow" "$P_PUB_CLEAN" enforce 0
bind_pub "$BIND_A"
run "[state:unplaced] control: placed and active, clean → allow" "$P_PUB_CLEAN" enforce 0
CUR_NEEDLES="$NEEDLES"
run "[state:unplaced] control: placed and active, a list with no tags, clean → allow" "$P_PUB_CLEAN" enforce 0
CUR_NEEDLES="$TAGGED_BAD"
run "[state:unplaced] control: placed and active, a list with a malformed header, clean → allow" "$P_PUB_CLEAN" enforce 0
clear_orgs; seed_org "$OA"; CUR_NEEDLES="$TAGGED"
unplaced_pub "one record, a list that names two organizations" count-disagreement

# The scan gives no answer: first with no resolver, then with no scan core at all. With no core the
# line scan still reads the list, and the pass that is missing there is SEG-003, before SEG-007.
clear_orgs; seed_org "$OA"; seed_org "$OB"
mv "${HDIR}/lib/resolve-path-organization.py" "${SB}/resolver.parked"
unplaced_pub "no resolver" resolver-unavailable
bind_pub
run "[state:unplaced] control: no resolver, the public tracker is unbound, clean → allow" "$P_PUB_CLEAN" enforce 0
bind_pub "$BIND_A"; clear_orgs; seed_org "$OA"; CUR_NEEDLES="$TAGGED_ONE"
run "[state:unplaced] control: no resolver, one organization, clean → allow" "$P_PUB_CLEAN" enforce 0
mv "${SB}/resolver.parked" "${HDIR}/lib/resolve-path-organization.py"
bind_pub "organization = \"${OG}\""
run "[state:unplaced] control: one organization, a binding that names an unknown one, clean → allow" "$P_PUB_CLEAN" enforce 0
bind_pub "$BIND_A"; seed_org "$OB"; CUR_NEEDLES="$TAGGED"
mv "${HDIR}/lib/org-scan.py" "${SB}/org-scan.parked"
run "[state:unplaced] no scan core, clean → SEG-003, not SEG-007" "$P_PUB_CLEAN" enforce 2 'BLOCK-SCOPE-SEG-003\] BLOCKED.*scan-core-unavailable'
run "[state:unplaced] no scan core, an entry in the text → SEG-004 (warn: always-block)" "$P_PUB_HIGH" warn 2 "$SEG4"
CUR_NEEDLES="${SB}/no-such-list.txt"
run "[state:unplaced] no scan core and no list, clean → SEG-007 resolver-unavailable (enforce)" "$P_PUB_CLEAN" enforce 2 "${SEG7_BLOCK}.*resolver-unavailable"
run "[state:unplaced] no scan core and no list, clean → SEG-007 would-block (warn)" "$P_PUB_CLEAN" warn 0 "${SEG7_WARN}.*resolver-unavailable"
mv "${SB}/org-scan.parked" "${HDIR}/lib/org-scan.py"
clear_orgs; seed_org "$OA"; seed_org "$OB"; seed_org_trackers "$BIND_A"; CUR_NEEDLES="$TAGGED"

echo "===== ORGANIZATIONS: no organization id in any output (D-CR-X1, 9289/INT-10) ====="
ACCUM_ERR=""
# assert_absent <name> <file> <id> — PASS when the file does not carry the id.
assert_absent() {
  if /usr/bin/grep -qF "$3" "$2" 2>/dev/null; then
    printf 'FAIL: %s\n' "$1"; FAIL=$((FAIL+1))
  else
    printf 'PASS: %s\n' "$1"; PASS=$((PASS+1))
  fi
}
for _id in "$OA" "$OB" "$OC" "$OR" "$OG"; do
  assert_absent "INT-10: the organization arms' stderr names no organization id (${_id:0:4}…)" "$ORG_ERR_ALL" "$_id"
  assert_absent "INT-10: the warn log names no organization id (${_id:0:4}…)" "${HDIR}/scope-segregation-warn-log.jsonl" "$_id"
  assert_absent "INT-10: the block log names no organization id (${_id:0:4}…)" "${HDIR}/block-log.jsonl" "$_id"
done
if /usr/bin/grep -qF "$OB" "$TAGGED" && [ -s "$ORG_ERR_ALL" ] && [ -s "${HDIR}/block-log.jsonl" ]; then
  printf 'PASS: INT-10 sensitivity: the tagged list does carry the id, and the outputs read are non-empty\n'; PASS=$((PASS+1))
else
  printf 'FAIL: INT-10 sensitivity: the control read found nothing\n'; FAIL=$((FAIL+1))
fi

echo "===== ORGANIZATIONS: a missing tracker parser is mode-coupled ====="
mv "${HDIR}/lib/tracker-config.sh" "${SB}/tracker-config.parked"
run "missing tracker parser enforce → fail CLOSED (exit 2)" \
  "$(p_bash 'gh issue create --repo owner/public-repo --title T --body clean')" enforce 2 "LIB-MISSING\] BLOCKED \(fail-closed\): tracker parser"
run "missing tracker parser warn → degrade (exit 0)" \
  "$(p_bash 'gh issue create --repo owner/public-repo --title T --body clean')" warn 0 "LIB-MISSING.*degraded"
run "missing tracker parser: a non-filing command is untouched" "$(p_bash 'ls -la /tmp')" enforce 0
mv "${SB}/tracker-config.parked" "${HDIR}/lib/tracker-config.sh"
clear_orgs
CUR_NEEDLES="$NEEDLES"
seed_trackers

# ==========================================================================
# The posting forms (#9793): every form in the table of core/standards/gh-api-convention.md
# § 2.2, and the tool calls whose text is optional. A label names a family and a kind of arm:
# planted (the text carries an entry), clean (the text carries none), clean-2 (the call posts no
# text) and clean-2-twin (its near neighbour, which is not shown to post none). A planted arm at a
# mapped public destination runs in warn and wants exit 2: only the text itself can give that.
# ==========================================================================
echo "===== POSTING FORMS (#9793): the text of every form, and a call that posts none ====="
ERRLOG="${HDIR}/hook-errors.log"
unread_rows() { local _n=0; [ -f "$ERRLOG" ] && _n="$(/usr/bin/grep -c 'INPUT-NOT-EVALUATED' "$ERRLOG")"; printf '%s' "$_n"; }
# form <name> <payload> <mode> <expected_exit> [stderr_pattern | quiet] [rows] — run() with two more
# verdicts in the same line: quiet wants an empty stderr, and rows wants that many new
# INPUT-NOT-EVALUATED rows in the error log.
form() {
  local name="$1" payload="$2" mode="$3" exp="$4" pat="${5:-}" rows="${6:-}" rc=0 ok=1 err was
  set_mode "$mode"; was="$(unread_rows)"
  env HOME="$SB" CLAUDE_WORKSPACE_ROOT="${SB}/Claude" PMO_PLATFORM_CONFIG_ROOT="${SB}/.config/pmo-platform" \
    PMO_LOCALIZED_NEEDLES="$CUR_NEEDLES" /bin/bash "$HOOK" <<< "$payload" >/dev/null 2>"${SB}/err" || rc=$?
  err="$(/bin/cat "${SB}/err")"
  [ "$rc" = "$exp" ] || ok=0
  case "$pat" in
    '')    ;;
    quiet) [ -z "$err" ] || ok=0 ;;
    *)     /usr/bin/grep -qE "$pat" <<< "$err" || ok=0 ;;
  esac
  if [ -n "$rows" ] && [ "$(( $(unread_rows) - was ))" != "$rows" ]; then ok=0; fi
  if [ "$ok" = 1 ]; then printf 'PASS: %s\n' "$name"; PASS=$((PASS+1));
  else printf 'FAIL: %s (exp_exit=%s got=%s pat=[%s])\n  stderr: %s\n' "$name" "$exp" "$rc" "$pat" "$err"; FAIL=$((FAIL+1)); fi
}
# mcp_form <tool> <jq object> — a tool call to the public tracker: $r is its repository, $p the entry.
mcp_form() { p_mcp "$1" "$("$JQ" -n --arg r owner/public-repo --arg p "$NLINE" "$2")"; }
one_world()  { clear_orgs; seed_trackers; CUR_NEEDLES="$NEEDLES"; }
two_world()  { clear_orgs; seed_org "$OA"; seed_org "$OB"; seed_org_trackers "$BIND_A"; CUR_NEEDLES="$TAGGED"; }
F_SEG1='BLOCK-SCOPE-SEG-001\] BLOCKED'
F_SEG2='BLOCK-SCOPE-SEG-002\] BLOCKED'
F_SEG4='BLOCK-SCOPE-SEG-004\] BLOCKED .always-enforce'
CLEAN_TEXT="generic status update"
NEXT=$' \\\n' # the command goes on over the next line

one_world
form "[family-1:planted] 1 → SEG-004 (warn)" "$(p_bash "gh issue edit 5 ${PUB} --body \"${NLINE}\"")" warn 2 "$F_SEG4"
form "[family-1:planted] 2 → SEG-004 (warn)" "$(p_bash "gh pr edit 5 ${PUB} --body-file ${WORK}/needle.md")" warn 2 "$F_SEG4"
form "[family-1:clean] → allow" "$(p_bash "gh issue edit 5 ${PUB} --body \"${CLEAN_TEXT}\"")" enforce 0
form "[family-1:clean-2] 1 → allow, no output" "$(p_bash "gh issue edit 5 ${PUB} --add-label x")" enforce 0 quiet
form "[family-1:clean-2] 2 → allow" "$(p_bash "gh issue edit 5 ${PUB} --add-label x && gh issue view 5 ${PUB}")" enforce 0
form "[family-1:clean-2] 3 → allow, no output" \
  "$(p_bash "gh issue edit 5 --add-label \"status: deferred\"${NEXT}    --remove-label \"status: bundled\" --remove-label \"status: in-progress\"")" enforce 0 quiet
form "[family-1:clean-2-twin] 1 → SEG-002" "$(p_bash "gh issue edit 5 ${PUB} --body-file /nonexistent/x")" enforce 2 "$F_SEG2"
form "[family-1:clean-2-twin] 2 → SEG-002" "$(p_bash "gh issue edit 5 ${PUB} \$ARGS --add-label x")" enforce 2 "$F_SEG2"
form "[family-1:clean-2-twin] 3 → SEG-002" "$(p_bash "gh issue edit 5 ${PUB} --add-label x --future-flag y")" enforce 2 "$F_SEG2"
form "[family-1:clean-2-twin] 4 → SEG-002" "$(p_bash "gh issue edit 5 ${PUB} --add-label x; gh issue comment 5 ${PUB}")" enforce 2 "$F_SEG2"
# The command goes through a variable: bash 3.2 expands a brace inside a nested "$( … )" even when it
# is quoted, and the arm would then hand over two payloads.
BRACED="gh issue edit 5 ${PUB} --add-label {x,--body=${NDL}}"
form "[family-1:clean-2-twin] 5 → SEG-002" "$(p_bash "$BRACED")" enforce 2 "$F_SEG2"
form "[family-1:clean-2-twin] 6 → SEG-002" \
  "$(p_bash "gh issue edit 5 ${PUB} --add-label x; bash <<< \"gh issue comment 5 ${PUB} --body ${NDL}\"")" enforce 2 "$F_SEG2"

# The early exit is only for a command made of plain pieces, whose calls show by their own words that
# they post no text. post wants the command judged; bare_call wants it to leave early, without output;
# hidden wants the notice for a planted text that the reader does not see, and seen wants the refusal
# for one that it reads. @PUB@ is the public tracker's flag, @C@ a call that posts no text, @T@ a text
# and @P@ the planted one, @Q@ a single quote and @N@ a line break. The commands stand in single
# quotes, so that nothing in them is expanded here.
W_Q="'"; W_N=$'\n'
words_cmd()  {
  local c="$1"
  c="${c//@C@/gh issue edit 5 @PUB@ --add-label x}"; c="${c//@PUB@/$PUB}"; c="${c//@T@/$CLEAN_TEXT}"
  c="${c//@P@/$NLINE}"; c="${c//@Q@/$W_Q}"; W_CMD="${c//@N@/$W_N}"
}
post()       { words_cmd "$3"; form "[$1:clean-2-twin] $2 → ${4:-SEG-002}" "$(p_bash "$W_CMD")" enforce 2 "BLOCK-SCOPE-${4:-SEG-002}\\] BLOCKED"; }
bare_call()  { words_cmd "$2"; form "[words:clean-2] $1 → allow, no output" "$(p_bash "$W_CMD")" enforce 0 quiet; }
seen()       { words_cmd "$3"; form "[$1:planted] $2 → SEG-004" "$(p_bash "$W_CMD")" enforce 2 'BLOCK-SCOPE-SEG-004\] BLOCKED'; }
hidden()     { words_cmd "$2"; form "[$1:planted] → SEG-002 (warn)" "$(p_bash "$W_CMD")" warn 0 'BLOCK-SCOPE-SEG-002\] WARN .would-block'; }
# each_call <name> <judged | early> — reads one command a line and gives one verdict for all of them,
# in enforce; the ones that miss it are named. The command itself is W_CMD's, as above.
each_call() {
  local name="$1" want="$2" line rc n=0 bad="" got
  set_mode enforce
  while IFS= read -r line; do
    words_cmd "$line"; n=$((n+1)); rc=0
    env HOME="$SB" CLAUDE_WORKSPACE_ROOT="${SB}/Claude" PMO_PLATFORM_CONFIG_ROOT="${SB}/.config/pmo-platform" \
      PMO_LOCALIZED_NEEDLES="$CUR_NEEDLES" /bin/bash "$HOOK" <<< "$(p_bash "$W_CMD")" >/dev/null 2>"${SB}/err" || rc=$?
    got=other
    if [ "$rc" = 0 ] && [ ! -s "${SB}/err" ]; then got=early; fi
    if [ "$rc" = 2 ] && /usr/bin/grep -qE "$F_SEG2" "${SB}/err"; then got=judged; fi
    [ "$got" = "$want" ] || bad="${bad}"$'\n'"  ${got}: ${line}"
  done
  if [ -z "$bad" ] && [ "$n" -gt 0 ]; then printf 'PASS: %s (%s)\n' "$name" "$n"; PASS=$((PASS+1));
  else printf 'FAIL: %s (%s read)%s\n' "$name" "$n" "$bad"; FAIL=$((FAIL+1)); fi
}

post words-1 1  'set -- bug --body "@T@"; gh issue edit 5 @PUB@ --add-label "$@"'
post words-1 2  'ARGS=(bug --body "@T@"); gh issue edit 5 @PUB@ --add-label "${ARGS[@]}"'
post words-1 3  'gh issue edit 5 @PUB@ --add-label "${ARGS[@]}"'
post words-1 4  'set -- bug --body "@T@"; gh issue edit 5 @PUB@ --add-label="$@"'
post words-1 5  'set -- completed --comment "@T@"; gh issue close 5 @PUB@ --reason "$@"'
post words-1 6  'set -- main --notes "@T@"; gh release edit v1 @PUB@ --target "$@"'
post words-1 7  'set -- F --text "@T@"; gh project item-edit --id I --field-id "$@"' SEG-001
post words-1 8  'set -- bug --body "@T@"; gh issue edit 5 @PUB@ --add-label "${V:-$@}"'
post words-1 9  'A=(bug --body "@T@"); p="A[@]"; gh issue edit 5 @PUB@ --add-label "${!p}"'
post words-1 10 's="bug --body generic"; gh issue edit 5 @PUB@ --add-label "${=s}"'
post words-1 11 's="bug --body generic"; gh issue edit 5 @PUB@ --add-label "$=s"'
post words-1 12 'l="$(cat list.txt)"; gh issue edit 5 @PUB@ --add-label "${(f)l}"'
post words-1 13 's="bug --body generic"; gh issue edit 5 @PUB@ --add-label "${(s: :)s}"'
post words-1 14 's="bug --body generic"; gh issue edit 5 @PUB@ --add-label "${(z)s}"'
post words-1 15 'A=(bug --body "@T@"); p="A[@]"; gh issue edit 5 @PUB@ --add-label "${(P)p}"'

post words-1 16 'gh issue edit 5 @PUB@ --add-label "$((N + 1))"'

post words-2 1  'IFS=,; F="2,--body,generic"; gh issue edit 5 @PUB@ --add-label $F'
post words-2 2  'V=x; V+=" --body generic"; gh issue edit 5 @PUB@ --add-label $V'
post words-2 3  'V=x; printf -v V "%s" "x --body generic"; gh issue edit 5 @PUB@ --add-label $V'
post words-2 4  'V="x --body generic"; false && V=x; gh issue edit 5 @PUB@ --add-label $V'
post words-2 5  'V=x; V+=" --body generic"; gh issue edit 5 @PUB@ --add-label $V --remove-label y'
post words-2 6  'gh issue edit 5 @PUB@ --add-label <(echo x) --remove-label y'

post words-3 1  'V=7; printf -v V "%s" "--body=@T@"; gh issue edit 5 @PUB@ --add-label x "$V"'
post words-3 2  'V="--body=@T@"; false && V=7; gh issue edit 5 @PUB@ --add-label x "$V"'
post words-3 3  'V="--body=@T@"; declare -n W=V; gh issue edit 5 @PUB@ --add-label x "$W"'
post words-3 4  'F=add-label; printf -v F body; gh issue edit 5 @PUB@ "--$F" "@T@"'
post words-3 5  'F=add-label; printf -v F body; gh issue edit 5 @PUB@ "--$F=@T@"'
post words-3 6  'F=reason; printf -v F comment; gh issue close 5 @PUB@ "--$F" "@T@"'
post words-3 7  'F="add-label=x"; printf -v F "body=generic"; gh issue edit 5 @PUB@ "--$F"'
post words-3 8  "gh issue edit 5 @PUB@ --add-label x \$'\\x2d\\x2dbody=@T@'"
post words-3 9  'V=7; gh issue edit 5 @PUB@ --add-label x "a=$V"'

post words-4 1  'A=(bug --body "@T@"); gh issue edit 5 @PUB@ --add-label "$A[@]"'
post words-4 2  'A=(bug --body "@T@"); gh issue edit 5 @PUB@ --add-label "${A}[@]"'
post words-4 3  'A=(bug --body "@T@"); gh issue edit 5 @PUB@ --add-label "$A\'$'\n''[@]"'
post words-4 4  'gh issue edit 5 @PUB@ --add-label "$Aé[@]"'
LONG_NAME="$(printf 'A%.0s' {1..300})"
post words-4 5  "gh issue edit 5 @PUB@ --add-label \"\$${LONG_NAME}[@]\""

post words-5 1  'gh issue edit 5 @PUB@ --add-label x y(N) --body "@T@"'
post words-5 2  'gh issue edit 5 @PUB@ --add-label x y(N) --body "@P@"'
post words-5 3  'gh issue comment 5 @PUB@ y(N) --body "@P@"'
post words-5 4  'A=(gh issue edit 5 @PUB@ --add-label x); "${A[@]}" --body "@T@"'

post words-6 1  'echo "5 --body generic" | xargs gh issue edit @PUB@ --add-label x'

bare_call 1  'A=x; gh issue edit 5 @PUB@ --add-label "$A"'
bare_call 2  'gh issue edit 5 @PUB@ --add-label="${A}" --milestone "v${M}.0"'
bare_call 3  'gh issue edit 5 @PUB@ --add-label "$1" --milestone "${2}"'
bare_call 4  'gh issue edit 5 @PUB@ --add-label "$*"'
bare_call 5  'gh issue edit 5 @PUB@ --milestone "$(date +%Y)"'
bare_call 6  'R=owner/public-repo; gh issue edit 5 --repo "$R" --remove-milestone'
bare_call 7  'gh issue edit 5 --repo "$R" --remove-milestone'
bare_call 8  "gh issue edit 5 @PUB@ --add-label 'US\$' --remove-label \"US\\\$\""
bare_call 9  'gh issue edit 5 @PUB@ --add-label x >/dev/null 2>&1'
bare_call 10 'if gh issue edit 5 @PUB@ --add-label x; then echo ok; fi'
bare_call 11 'gh issue close 5 @PUB@ --reason "not planned"'
bare_call 12 'gh issue edit 5 @PUB@ --milestone "`date +%Y`"'

# The whole command counts, from its first character to its last.
post whole-1 1  '@C@ >>& log --body "@T@"'
post whole-1 2  '@C@ >&| log --body "@T@"'
post whole-1 3  '@C@ &>| log --body "@T@"'
post whole-1 4  '@C@ >>| log --body "@T@"'
post whole-1 5  '@C@ &>>| log --body "@T@"'
post whole-1 6  '@C@ >>&| log --body "@T@"'
hidden whole-1  '@C@ >>& log --body "@P@"'

post whole-2 1  'gh issue edit 5 @PUB@ --add-label 12>/dev/null --body "@T@"'
post whole-2 2  'gh issue edit 5 @PUB@ --add-label 2026>>log --body "@T@"'
post whole-2 3  'gh issue edit 5 @PUB@ --add-label <1-5> --body "@T@"'
hidden whole-2  'gh issue edit 5 @PUB@ --add-label 12>/dev/null --body "@P@"'

post whole-3 1  'gh issue edit 5 @PUB@ --add-label "$(printf %s $@Q@it\@Q@s@Q@)" --body "it@Q@s 1) @T@"'
post whole-3 2  'gh issue edit 5 @PUB@ --add-label "$(case x in x) echo @Q@"@Q@;; esac)" --body "@T@" --remove-label it\@Q@s'
seen whole-3 3  'gh issue edit 5 @PUB@ --add-label "$(echo x # it@Q@s one@N@)" --body "it@Q@s 1) @P@"'
post whole-3 4 'gh issue edit 5 @PUB@ --add-label "$(echo \ #5)" --body "a@N@2) @T@"'
seen whole-3 5  'gh issue edit 5 @PUB@ --milestone "$(cat <<@Q@EOF@Q@@N@it@Q@s@N@EOF@N@)" --body "it@Q@s 1) @P@"'
post whole-3 6  'gh issue edit 5 @PUB@ --milestone "$(cat <<< x@N@)" --body "a@N@x@N@2) @T@"'
hidden whole-3  'gh issue edit 5 @PUB@ --add-label "$(printf %s $@Q@it\@Q@s@Q@)" --body "it@Q@s 1) @P@"'

post whole-4 1  'for w (@C@) A+=($w); $A --body "@T@"'
post whole-4 2  'foreach w (@C@); A+=($w); end; $A --body "@T@"'
post whole-4 3  'A=($(case x in a) echo;; esac) @C@); "${A[@]}" --body "@T@"'
post whole-4 4  'gh() { command gh "$@" --body "@T@"; }@N@@C@'
hidden whole-4  'for w (@C@) A+=($w); $A --body "@P@"'

post whole-5 1  '(echo a); @C@'
post whole-5 2  '@C@; (echo a)'
post whole-5 3  'echo it\@Q@s; @C@'
post whole-5 4  '@C@; echo it\@Q@s'
post whole-5 5  'cat <<E@N@E@N@@C@'
post whole-5 6  '@C@@N@cat <<E@N@E'
post whole-5 7  '# a@N@@C@'
post whole-5 8  '@C@ # a'
post whole-5 9  'out=$(@C@)'
post whole-5 10 '(@C@)'
post whole-5 11 '{ @C@; }'

post whole-6 1  '@C@>/dev/null'
post whole-6 2  '@C@ >/dev/nullx'
post whole-6 3  '@C@ >log'
post whole-6 4  '@C@ > /dev/null'
post whole-6 5  '@C@ >>/dev/null'
post whole-6 6  '@C@ 2>&12'
post whole-6 7  '@C@2>&1'
post whole-6 8  ' >/dev/null @C@'
post whole-6 9  ' >/dev/null; @C@'
post whole-6 10 'if >/dev/null@N@@C@; then echo a; fi'

post whole-7 1  'gh issue edit 5 @PUB@ --add-la\@N@bel x'
post whole-7 2  'gh issue edit 5 @PUB@ --add-label\@N@ x'
post whole-7 3  '@C@'$'\001'
post whole-7 4  'gh issue edit 5 @PUB@ --add-label é'
post whole-7 5  'gh issue edit 5 @PUB@ --add-label =x'
post whole-7 6  'gh issue edit 5 @PUB@ --add-label !x'
post whole-7 7  '@C@ --remove-label x!'
post whole-7 8  'gh issue edit 5 @PUB@ --add-label "a\b"'
post whole-7 9  'gh issue edit 5 @PUB@ --add-label "$?"'
each_call "[whole-7:clean-2-twin] 10 → SEG-002, each other character outside quotes" judged <<'CHARS'
gh issue edit 5 @PUB@ --add-label x#y
gh issue edit 5 @PUB@ --add-label x$y
gh issue edit 5 @PUB@ --add-label x(y
gh issue edit 5 @PUB@ --add-label x)y
gh issue edit 5 @PUB@ --add-label x*y
gh issue edit 5 @PUB@ --add-label x<y
gh issue edit 5 @PUB@ --add-label x>y
gh issue edit 5 @PUB@ --add-label x?y
gh issue edit 5 @PUB@ --add-label x[y
gh issue edit 5 @PUB@ --add-label x\y
gh issue edit 5 @PUB@ --add-label x]y
gh issue edit 5 @PUB@ --add-label x^y
gh issue edit 5 @PUB@ --add-label x`y`
gh issue edit 5 @PUB@ --add-label x{y
gh issue edit 5 @PUB@ --add-label x}y
gh issue edit 5 @PUB@ --add-label x~y
gh issue edit 5 @PUB@ --add-label ~
CHARS
post whole-7 11 'echo a;\@N@@C@'

post whole-8 1  'gh issue edit 5 @PUB@ --milestone "$(echo @Q@a@Q@)"'
post whole-8 2  'gh issue edit 5 @PUB@ --milestone "$( (echo a) )"'
post whole-8 3  'gh issue edit 5 @PUB@ --milestone "$(cat <a.txt)"'
post whole-8 4  'gh issue edit 5 @PUB@ --milestone "$(echo a#b)"'
post whole-8 5  'gh issue edit 5 @PUB@ --milestone "$(echo case)"'
post whole-8 6  'gh issue edit 5 @PUB@ --milestone "$(echo a; echo b)"'
post whole-8 7  'gh issue edit 5 @PUB@ --milestone "$(echo =a)"'
post whole-8 8  'gh issue edit 5 @PUB@ --milestone "`echo @Q@a@Q@`"'
post whole-8 9  'gh issue edit 5 @PUB@ --milestone "`echo case`"'
post whole-8 10 'gh issue edit 5 @PUB@ --milestone "$(gh issue edit 6 @PUB@ --add-label y)"'

post whole-9 1  '@C@ &! echo a'
post whole-9 2  '@C@ &| cat'
post whole-9 3  '@C@ |& cat'
post whole-9 4  '@C@ ;; echo a'
post whole-9 5  '@C@ ;& echo a'
post whole-9 6  '@C@ ;| echo a'

# What stands in front of the call, and beside it.
post beside-1 1  'A=1 @C@'
post beside-1 2  'time @C@'
post beside-1 3  'echo if @C@'
post beside-1 4  '/opt/a/@C@'
post beside-1 5  'echo a; echo high issue edit; @C@'

post beside-2 1  'alias -g BB=@Q@--body "@T@"@Q@@N@@C@ BB'
post beside-2 2  'eval @Q@gh() { command gh "$@" --body "@T@"; }@Q@@N@@C@'
post beside-2 3  'declare -n W="A[@]"; gh issue edit 5 @PUB@ --add-label "$W"'
post beside-2 4  'ls; @C@'
post beside-2 5  '@C@ && date'
post beside-2 6  'for n in 1 2; do @C@; done'
post beside-2 7  'if date; then @C@; fi'
post beside-2 8  'A=1 echo a; @C@'
post beside-2 9  '"echo" a; @C@'
post beside-2 10 '@C@; done x'
hidden beside-2  'alias -g BB=@Q@--body "@P@"@Q@@N@@C@ BB'

bare_call 13 '@C@ >/dev/null'
bare_call 14 '@C@ 1>/dev/null'
bare_call 15 '@C@ 2>/dev/null'
bare_call 16 '@C@ &>/dev/null'
bare_call 17 '@C@ 2>&1'
bare_call 18 '@C@ 1>&2'
bare_call 19 '@C@ >&2'
bare_call 20 'gh issue edit 5 >/dev/null 2>&1 @PUB@ --add-label x'
bare_call 21 'gh issue edit 5 \@N@  @PUB@ \@N@  --add-label x \@N@  --remove-label y'
bare_call 22 'gh issue edit 5 @PUB@ --add-label "é" --remove-label @Q@é@Q@'
bare_call 23 '! @C@'
bare_call 24 'echo a; @C@; echo b'
bare_call 25 'echo a && @C@ && echo b'
bare_call 26 'echo a || @C@ || echo b'
bare_call 27 'echo a | @C@ | cat'
bare_call 28 'echo a & @C@ & echo b'
bare_call 29 'echo a@N@@N@@C@@N@echo b'
bare_call 30 'if false; then echo a; elif true; then @C@; else @C@; fi'
bare_call 31 'while false; do @C@; done >/dev/null'
bare_call 32 'until true@N@do@N@@C@@N@done'
bare_call 33 'gh auth status; @C@'
bare_call 34 'cd sub && @C@'
bare_call 35 'sleep 1; @C@; sleep 1'
bare_call 36 'true; @C@ || true'
bare_call 37 'false || @C@'
bare_call 38 ': a; @C@'
bare_call 39 'cat a.txt; @C@'
bare_call 40 '@C@ 2>&1 | head -n 5'
bare_call 41 '@C@ 2>&1 | tail -5'

# Ordinary calls. Some of them hold a piece that is not plain, and are judged for it.
post calls 1   'n=5; gh issue edit "$n" @PUB@ --add-label x'
post calls 2   'n=5; gh issue edit $n @PUB@ --add-label x'
post calls 3   'for n in 1 2 3; do gh issue edit "$n" @PUB@ --add-label x; done'
post calls 4   'for n in 1 2 3; do gh issue edit $n @PUB@ --add-label x; done'
post calls 5   'while read -r n; do gh issue edit "$n" @PUB@ --add-label x; done < list.txt'
post calls 6   'L=bug; gh issue edit 5 @PUB@ --add-label $L'
post calls 7   'R=owner/public-repo; gh issue edit 5 --repo $R --add-label x' SEG-001
post calls 8   'gh issue edit 5 @PUB@ --add-label "${V:-next}"'
post calls 9   'gh issue edit 5 @PUB@ --add-label "${A[0]}"'
post calls 10  'gh issue edit 5 @PUB@ --milestone "${V#v}"'
post calls 11  'gh issue edit 5 @PUB@ --milestone "$((N+1))"'
bare_call 42   'gh issue edit 5 @PUB@ --add-label bug,help'
bare_call 43   '@C@ && echo ok || echo no'
post calls 12  'TAG=v1; gh release edit "$TAG" @PUB@ --draft=false'
post calls 13  'gh pr edit "$(gh pr view --json number --jq .number)" @PUB@ --add-label x'
post calls 14  'gh release edit v1 @PUB@ --target HEAD~1'
post calls 15  'gh release edit v1 @PUB@ --target HEAD^'
post calls 16  'gh issue close "$n" @PUB@'
post calls 17  'gh issue close $n @PUB@ --reason completed'
post calls 18  'env FOO=1 @C@'
post calls 19  'xargs -n1 -I{} gh issue edit {} @PUB@ --add-label x < list.txt'
post calls 20  'gh issue edit 5 @PUB@ --add-assignee "$(gh api user --jq .login)"'
post calls 21  'gh issue edit 5 --repo $R --add-label x' SEG-001

# Every command that the platform's own pages teach and that posts no text, one a line. The blanks in
# the pages are filled with plain words.
each_call "[taught:clean-2] → allow, no output, each command that the pages teach" early <<'TAUGHT'
gh issue close --reason "not planned"
gh issue close 5 --reason "not planned"
gh issue close X1
gh issue close X1 --reason "not planned"
gh issue close X1 --reason completed
gh issue reopen X1
gh issue edit --remove-milestone
gh issue edit 5 --remove-milestone
gh issue edit X1 --remove-milestone
gh issue edit X1 --milestone X1
gh issue edit 5 --milestone "v1.01"
gh issue edit X1 --add-label "status: X1" --remove-label "status: X1"
gh issue edit 5 --add-label "status: X" --remove-label "status: Y"
gh issue edit X1 --add-label "status: done" --remove-label "status: proposed"
gh issue edit X1 --add-label "status: deferred" \@N@  --remove-label "status: bundled" --remove-label "status: in-progress"
gh issue edit X1 --remove-label "X1" --add-label "X1"
gh issue edit X1 --repo "X1" --add-label "X1"
gh issue edit X1 --repo "X1" --remove-label "X1" --add-label "X1"
gh pr edit --add-reviewer X1
gh pr edit X1 --base main
gh release edit --latest
gh project item-edit --id X1
gh project item-edit --id X1 --field-id X1 --single-select-option-id ID
gh project item-edit --project-id X1 --id X1 --field-id X1 --date X1
gh project item-edit --project-id X1 --id X1 --field-id X1 --date 2026-12-28
gh project item-edit --project-id X1 \@N@  --id X1 \@N@  --field-id X1 \@N@  --date 2026-12-28
gh project item-edit \@N@  --project-id X1 \@N@  --id X1 \@N@  --field-id X1 \@N@  --single-select-option-id ID
gh project item-edit --project-id X1 \@N@  --id X1 \@N@  --field-id STATUS \@N@  --single-select-option-id ID
gh project item-edit --project-id X1 \@N@  --id X1 \@N@  --field-id STAGE \@N@  --single-select-option-id ID
gh project item-edit --project-id X1 --id X1 \@N@  --field-id STATUS --single-select-option-id ID
gh project item-edit --project-id X1 --id X1 \@N@  --field-id STAGE --single-select-option-id ID
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id ID
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id b0279534
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id f13a846b
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 60ae500b
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 4ed64776
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 4c3c1ac8
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id e3b07e2d
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id de247978
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 5d085026
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 5be66538
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 8199192e
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 316a954f
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id f0c6d940
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 69854b03
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 1d9b0e7b
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 2b8db1ae
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id bed9ce34
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id eb268470
gh project item-edit --project-id X1 --id X1 --field-id X1 --single-select-option-id 1a052636
TAUGHT

state_world closed
form "[order] a closed organization's tracker, a call that posts no text → allow" "$(p_bash "gh issue edit 5 ${PRIV} --add-label x")" enforce 0
form "[order] a closed organization's tracker, the same call with text → SEG-008" \
  "$(p_bash "gh issue edit 5 ${PRIV} --add-label x --body \"${CLEAN_TEXT}\"")" enforce 2 "$SEG8_CLOSED"

two_world
form "[family-2:planted] → SEG-006" "$(p_bash "gh project item-create 1 --owner o --title T --body \"${E_HIGH} kickoff\"")" enforce 2 "$SEG6_BLOCK"
form "[family-2:clean] 1 → SEG-001" "$(p_bash "gh project item-create 1 --owner o --title T --body \"${CLEAN_TEXT}\"")" enforce 2 "$F_SEG1"
seed_no_trackers
form "[family-2:clean] 2, no trackers declared → allow" "$(p_bash "gh project item-create 1 --owner o --title T --body \"${CLEAN_TEXT}\"")" enforce 0
one_world
form "[family-2:clean] 3 → SEG-001" "$(p_bash "gh project item-add 1 --owner o --url https://example.com/1")" enforce 2 "$F_SEG1"

form "[family-3:planted] 1 → SEG-004 (warn)" "$(p_bash "gh release create v1 ${PUB} -p --notes \"${NLINE}\"")" warn 2 "$F_SEG4"
form "[family-3:planted] 2 → SEG-004 (warn)" "$(p_bash "gh release create v1 ${PUB} --notes-file ${WORK}/needle.md")" warn 2 "$F_SEG4"
form "[family-3:clean] → allow" "$(p_bash "gh release create v1 ${PUB} -p --notes \"${CLEAN_TEXT}\"")" enforce 0
form "[family-3:clean-2-twin] → SEG-002" "$(p_bash "gh release create v1 ${PUB} --notes \"\$BODY\"")" enforce 2 "$F_SEG2"

form "[held-item-1:planted] 1 → SEG-004 (warn)" "$(p_bash "gh issue close 5 ${PUB} --comment \"${NLINE}\"")" warn 2 "$F_SEG4"
form "[held-item-1:planted] 2 → SEG-004 (warn)" "$(p_bash "gh pr close 5 ${PUB} -dc \"${NLINE}\"")" warn 2 "$F_SEG4"
form "[held-item-1:clean] → allow" "$(p_bash "gh issue close 5 ${PUB} --comment \"${CLEAN_TEXT}\"")" enforce 0
form "[held-item-1:clean-2] → allow" "$(p_bash "gh issue close 5 ${PUB} --reason completed")" enforce 0
form "[held-item-1:clean-2-twin] → SEG-002" "$(p_bash "gh issue close 5 ${PUB} --comment \"\$X\"")" enforce 2 "$F_SEG2"

two_world
form "[held-item-2:planted] → SEG-006" "$(p_bash "gh project item-edit --id I --field-id F --text \"${E_HIGH}\"")" enforce 2 "$SEG6_BLOCK"
seed_no_trackers
form "[held-item-2:clean] no trackers declared → allow" "$(p_bash "gh project item-edit --id I --field-id F --text \"${CLEAN_TEXT}\"")" enforce 0
one_world
form "[held-item-2:clean-2] → allow" "$(p_bash "gh project item-edit --id I --field-id F --single-select-option-id O")" enforce 0

form "[held-item-3:planted] 1 → SEG-004 (warn)" \
  "$(mcp_form mcp__srv__transitionIssue '{repo:$r,transition:{id:"5"},update:{comment:[{add:{body:$p}}]}}')" warn 2 "$F_SEG4"
form "[held-item-3:planted] 2 → SEG-004 (warn)" "$(mcp_form mcp__srv__save_comment '{repo:$r,body:$p}')" warn 2 "$F_SEG4"
form "[held-item-3:planted] 3 → SEG-004 (warn)" "$(mcp_form mcp__srv__transitionIssue '{repo:$r,transition:{id:"5",comment:$p}}')" warn 2 "$F_SEG4"
form "[held-item-3:clean] → allow" "$(mcp_form mcp__srv__save_comment '{repo:$r,body:"generic status update"}')" enforce 0
form "[held-item-3:clean-2] 1 → allow" "$(mcp_form mcp__srv__transitionIssue '{repo:$r,transition:{id:"5"}}')" enforce 0
form "[held-item-3:clean-2] 2 → allow, no output" \
  "$(mcp_form mcp__srv__saveIssue '{repo:$r,id:"X-1",assignee:"me",labels:["x"],dueDate:"2026-01-02",parentId:"X-0"}')" enforce 0 quiet
form "[held-item-3:clean-2-twin] → SEG-002" "$(mcp_form mcp__srv__save_comment '{repo:$r,body:""}')" enforce 2 "$F_SEG2"

form "[sibling-1:planted] 1 → SEG-004 (warn)" "$(p_bash "gh issue reopen 5 ${PUB} -c \"${NLINE}\"")" warn 2 "$F_SEG4"
form "[sibling-1:planted] 2 → SEG-004 (warn)" "$(p_bash "gh pr reopen 5 ${PUB} --comment=\"${NLINE}\"")" warn 2 "$F_SEG4"
form "[sibling-1:clean] → allow" "$(p_bash "gh issue reopen 5 ${PUB} -c \"${CLEAN_TEXT}\"")" enforce 0
form "[sibling-1:clean-2] → allow, no output" "$(p_bash "gh issue reopen 5 ${PUB}")" enforce 0 quiet
form "[sibling-1:clean-2-twin] → SEG-002" "$(p_bash "gh issue reopen 5 ${PUB} --comment \"\$X\"")" enforce 2 "$F_SEG2"

form "[sibling-2:planted] 1 → SEG-004 (warn)" "$(p_bash "gh release edit v1 ${PUB} --notes \"${NLINE}\"")" warn 2 "$F_SEG4"
form "[sibling-2:planted] 2 → SEG-004 (warn)" "$(p_bash "gh release edit v1 ${PUB} --notes-file ${WORK}/needle.md")" warn 2 "$F_SEG4"
form "[sibling-2:clean] → allow" "$(p_bash "gh release edit v1 ${PUB} --notes \"${CLEAN_TEXT}\"")" enforce 0
form "[sibling-2:clean-2] → allow, no output" "$(p_bash "gh release edit v1 ${PUB} --draft=false")" enforce 0 quiet
form "[sibling-2:clean-2-twin] → SEG-002" "$(p_bash "gh release edit v1 ${PUB} --notes \"\$BODY\"")" enforce 2 "$F_SEG2"

form "[one-more:planted] 1 → SEG-004 (warn)" "$(p_bash "gh issue new ${PUB} --title T --body \"${NLINE}\"")" warn 2 "$F_SEG4"
form "[one-more:planted] 2 → SEG-004 (warn)" "$(p_bash "gh release new v1 ${PUB} --notes \"${NLINE}\"")" warn 2 "$F_SEG4"
form "[one-more-2:planted] → SEG-004 (warn)" "$(p_bash "gh issue${NEXT}  comment 5 ${PUB} --body \"${NLINE}\"")" warn 2 "$F_SEG4"
form "[reader-line:planted] → SEG-004 (warn)" "$(p_bash "gh issue comment 5 ${PUB}${NEXT}  --body${NEXT}    \"${NLINE}\"")" warn 2 "$F_SEG4"

# The arguments of a tool call, in every shape a value can have.
form "[shape:planted] 1 → SEG-004 (warn)" "$(mcp_form mcp__srv__editIssue '{repo:$r,body:$p,fields:[{id:"c",value:"v"}]}')" warn 2 "$F_SEG4"
form "[shape:planted] 2 → SEG-004 (warn)" \
  "$(mcp_form mcp__srv__editIssue '{repo:$r,body:"generic status update",fields:[{id:"c",value:{text:$p}}]}')" warn 2 "$F_SEG4"
form "[shape:planted] 3 → SEG-004 (warn)" "$(mcp_form mcp__srv__editIssue '{repo:$r,fields:$p}')" warn 2 "$F_SEG4"
form "[shape:planted] 4 → SEG-004 (warn)" "$(mcp_form mcp__srv__editIssue '{repo:$r,body:$p,fields:7}')" warn 2 "$F_SEG4"
form "[shape:planted] 5 → SEG-004 (warn)" \
  "$(mcp_form mcp__srv__editIssue '{repo:$r,description:{type:"doc",content:[{type:"paragraph",content:[{type:"text",text:$p}]}]}}')" warn 2 "$F_SEG4"
form "[shape:planted] 6 → SEG-004 (warn)" "$(mcp_form mcp__srv__saveIssue '{repo:$r,id:"X-1",fields:[{id:"c",value:$p}]}')" warn 2 "$F_SEG4"
two_world
form "[shape:planted] 7 → SEG-006" "$(p_mcp mcp__srv__editIssue "$("$JQ" -n --arg b "${E_HIGH} kickoff" '[$b]')")" enforce 2 "$SEG6_BLOCK"
one_world
form "[shape:clean] 1 → allow" "$(mcp_form mcp__srv__editIssue '{repo:$r,body:"generic status update",fields:[{id:"c",value:"v"}]}')" enforce 0
form "[shape:clean] 2 → allow" "$(mcp_form mcp__srv__editIssue '{repo:$r,fields:"generic status update"}')" enforce 0
form "[shape:clean] 3 → allow" "$(mcp_form mcp__srv__editIssue '{repo:$r,fields:7}')" enforce 0
form "[shape:clean] 4 → allow, no output" "$(mcp_form mcp__srv__saveIssue '{repo:$r,transitionId:"5",priority:2}')" enforce 0 quiet
# A content read that fails: a stand-in for jq stops with status 5 on the content expression alone
# and hands every other call to the real one, so the tool name, the mode and the destination read
# as they always do.
cp "${HDIR}/lib/dep-resolve.sh" "${SB}/dep-resolve.real"
{ printf '#!/bin/bash\n'
  printf 'case "$*" in *commentBody*) exit 5 ;; esac\n'
  printf 'exec /usr/bin/jq "$@"\n'; } > "${SB}/jq-stand-in"
/bin/chmod +x "${SB}/jq-stand-in"
printf 'resolve_jq() { printf "%%s" "%s"; }\n' "${SB}/jq-stand-in" >> "${HDIR}/lib/dep-resolve.sh"
P_UNREAD="$(p_mcp mcp__gh__createIssue '{"repo":"owner/public-repo","title":"T","body":"generic status update"}')"
form "[shape:unread] 1 → SEG-002, the read is named" "$P_UNREAD" enforce 2 "${F_SEG2}.*could not be read"
form "[shape:unread] 2 → SEG-002 would-block (warn), one error-log row" "$P_UNREAD" warn 0 'BLOCK-SCOPE-SEG-002\] WARN .would-block.*could not be read' 1
cp "${SB}/dep-resolve.real" "${HDIR}/lib/dep-resolve.sh"
one_world

# ==========================================================================
# Missing-jq / missing-primitive fail-closed regressions (own sandbox copy).
# ==========================================================================
echo "===== FAIL-CLOSED: missing jq / missing helper ====="
SBX="$(mktemp -d)"
mkdir -p "${SBX}/.claude/hooks/lib" "${SBX}/.config/pmo-platform"
cp "$HOOK" "${SBX}/.claude/hooks/block-scope-segregation.sh"
cp "${HDIR}/path-leak-patterns.sh" "${SBX}/.claude/hooks/path-leak-patterns.sh"
cp "${HDIR}/lib-instance-path.sh"  "${SBX}/.claude/hooks/lib-instance-path.sh"
cp "$OPTOML" "${SBX}/.config/pmo-platform/operator.toml"
/usr/bin/sed -e 's#/usr/bin/jq#/nonexistent/usr/bin/jq#' \
             -e 's#/opt/homebrew/bin/jq#/nonexistent/opt/homebrew/bin/jq#' \
             -e 's#/usr/local/bin/jq#/nonexistent/usr/local/bin/jq#' \
             "${HDIR}/lib/dep-resolve.sh" > "${SBX}/.claude/hooks/lib/dep-resolve.sh"
SXHOOK="${SBX}/.claude/hooks/block-scope-segregation.sh"
SXMODE="${SBX}/.claude/hooks/.scope-segregation-mode"

sbox_run() { # name mode extra_env expected_exit [pattern]
  local name="$1" mode="$2" xenv="$3" exp="$4" pat="${5:-}"
  printf '%s' "$mode" > "$SXMODE"
  local payload; payload="$(p_bash 'gh issue create --repo owner/public-repo --title T --body "call 555-123-4567"')"
  local rc=0
  printf '%s' "$payload" | env HOME="$SBX" $xenv /bin/bash "$SXHOOK" >/dev/null 2>"${SBX}/err" || rc=$?
  local err; err="$(/bin/cat "${SBX}/err")"
  local ok=1
  [ "$rc" != "$exp" ] && ok=0
  [ -n "$pat" ] && ! printf '%s' "$err" | /usr/bin/grep -qE "$pat" && ok=0
  if [ "$ok" = 1 ]; then printf 'PASS: %s\n' "$name"; PASS=$((PASS+1));
  else printf 'FAIL: %s (exp=%s got=%s)\n  stderr: %s\n' "$name" "$exp" "$rc" "$err"; FAIL=$((FAIL+1)); fi
}
sbox_run "missing-jq enforce → fail CLOSED (exit 2)" enforce "" 2 "DEPENDENCY"
sbox_run "missing-jq warn → degrade (exit 0)"        warn    "" 0 "DEPENDENCY-DEGRADED"
sbox_run "missing-jq + bypass → allow (exit 0)"      enforce "CLAUDE_HOOK_BYPASS=1" 0
# Missing dep helper entirely → MODE-COUPLED, like the jq gate above it. enforce
# denies; warn/off degrade with the notice still on stderr, because an unusable helper
# must not block harder than a rule match would and in warn/off a match does not block.
/bin/rm -f "${SBX}/.claude/hooks/lib/dep-resolve.sh"
sbox_run "missing-helper enforce → fail CLOSED (exit 2)" enforce "" 2 "LIB-MISSING.*fail-closed"
sbox_run "missing-helper warn → degrade (exit 0)"        warn    "" 0 "LIB-MISSING.*degraded"
sbox_run "missing-helper off → degrade (exit 0)"         off     "" 0 "LIB-MISSING.*degraded"

# A stale helper that also redefines get_mode must not choose the guard's own verdict.
# The guard sources the helper inside its own condition, so it is in the shell by the
# time the failure branch runs; the mode is snapshotted readonly above the guard so a
# sourced definition cannot overwrite it. Mode file says enforce → must still deny.
/usr/bin/head -78 "${HDIR}/lib/dep-resolve.sh" > "${SBX}/.claude/hooks/lib/dep-resolve.sh"
/usr/bin/printf 'get_mode() { /usr/bin/printf "off"; }\n' >> "${SBX}/.claude/hooks/lib/dep-resolve.sh"
sbox_run "stale helper redefining get_mode + enforce → still fail CLOSED (readonly snapshot)" \
  enforce "" 2 "LIB-MISSING.*fail-closed"
/bin/rm -rf "$SBX"

printf '\nTotal: %d  PASS: %d  FAIL: %d\n' "$((PASS + FAIL))" "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ] || exit 1
