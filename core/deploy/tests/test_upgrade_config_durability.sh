#!/usr/bin/env bash
# test_upgrade_config_durability.sh — user-config durability across a version upgrade
#
# Closes the one real gap in the install/onboarding/update regression family
# (#706, epic #325 ticket C8): the existing harness proves a CLEAN install + a
# --dry-run no-op update (test_install_end_to_end.sh Stage 3), but NO test
# exercises a NON-dry-run update that actually regenerates a managed section
# while an operator addition is present. This test adds:
#
#   Suite G (real content-delta upgrade) — the core new assertion:
#     fresh sandbox install → inject an operator addition INSIDE the
#     OPERATOR ADDITIONS fence of a deployed composition-surface file →
#     simulate a version delta by editing a managed-section SOURCE TEMPLATE in
#     a sandboxed repo copy (<sbx>/repo-next) so its source SHA differs →
#     run that repo copy's update.sh (non-dry-run) → assert the managed section
#     REGENERATED (target now carries the repo-next delta; exit EX_OK 0, not
#     EX_NOCHANGE 64) AND the operator addition survives BYTE-FOR-BYTE.
#
#   Suite F (synthetic durability, non-dry-run no-op):
#     a non-dry-run update from the UNCHANGED source finds nothing to
#     regenerate (exit EX_NOCHANGE 64) and leaves the operator addition intact.
#
#   Suite C (CLAUDE.md workspace-root composition surface, ADR-122):
#     the CUSTOMIZABLE-refresh mechanism. Asserts the workspace-root manifest
#     tier resolves <ws>/CLAUDE.md with the `.template` suffix stripped; the
#     deployed file carries the MARKDOWN marker dialect with a resolved
#     managed_sha and no unresolved [TOKEN]; a template delta regenerates it
#     (EX_OK 0) while an operator addition inside the fence survives
#     byte-for-byte; an unconditional PRE-write backup exists (not tamper-gated);
#     a no-delta re-run returns EX_NOCHANGE 64 (the dialect-aware marker-grep
#     arm — a `#`-pinned grep regenerates forever and never reaches 64); and the
#     workspace-root resolver honors flag > env > $HOME-default, with a
#     specificity arm proving the absent-target signal is reachable.
#     It runs its OWN update invocations and edits no assertion of Suite F/G/T.
#
#   Suite P (non-interactive install + operator.toml preservation, #1531):
#     a FRESH install completes with stdin closed and no pre-existing tokens
#     file, resolving every token from its declared default; a required token
#     with no available default fails non-zero naming the token and writes
#     nothing; and a fully-populated operator.toml survives a fresh + a
#     re-bootstrap round-trip with no table and no key dropped. Its four
#     non-redundant deltas over Suite T, and the four things it deliberately
#     does NOT assert, are stated inline at the suite (Stage 5b) — read that
#     block before adding an assertion to it. P-9 repeats the unattended install
#     with stdin OPEN and silent, where no EOF ever arrives and the flag alone
#     must keep every prompt from reading; P-10 reads every human-answer read
#     in the installer and requires a guard in front of each.
#
#   AC-b2 (deployed-tree link integrity, partial — see LIMITATION below):
#     the check-doc-links.py primitive is healthy (--self-test green) and the
#     deployed managed composition-surface tree carries no broken intra-sandbox
#     reference that the tool can resolve.
#
# WHY edit cleanup-protect-list.txt as the delta source: it is a `raw` (NON-token)
# composition-surface entry, so a one-line managed-content change forces a real
# regeneration WITHOUT confounding the durability assertion with token-
# substitution differences. update.sh regenerates a managed section only when
# the source-template SHA != the stored managed_sha (update.sh
# regenerate_managed_sections), so editing the source template in a sandboxed
# repo copy is the deterministic way to force a regen without depending on an
# actual future release.
#
# R-8 (HARD sandbox invariant): every install/update invocation runs under a
# redirected config-root + workspace-root into a `mktemp -d` sandbox, so the
# operator's live install is never written. Those per-invocation roots are the
# PREVENTIVE half. Guards carried per test: (a) the mktemp -d sandbox, (b) trap
# cleanup on EXIT, and (c) the DETECTIVE half — a sorted-file + per-file-hash
# manifest of the live install's .claude/skills, captured BEFORE the first
# invocation and AFTER the last one, inside r8_finish, which is this file's only
# exit path once the sandbox exists, so every invocation above it is covered.
# The live install is PMO_REGRESSION_LIVE_HOME (the standing runner exports the
# account home) or, when that is unset, the account home read from the user
# database — never $HOME, which a caller-applied override would empty, leaving
# the compare to pass while asserting nothing. A subject holding no files
# reports SKIP with a reason, never PASS; any file appearing in it still fails.
# A subject the caller set to anything but the account home is marked
# [r8: caller] on R-8's line, so a fixture proof never reads as a live one.
# R-8b is the same proof for the deploy's other target, the Cowork install base. Its
# subjects are the bases a deploy can fall back to for that home: the one the home's
# own default config names, and the application's default place where that is another
# folder. Never the run's own config, whose base an update is meant to write. It
# compares the platform's own skills and packages in the sessions that exist at the
# start, so what the application writes there by itself does not trip it, and a session
# opened during the run is not watched.
# The Phase 5 redeploy needs BOTH roots to stay in the sandbox, by flag or by variable.
# update.sh takes the deploy root from the workspace root, which redirects the skills
# folder (#611 R-A), and hands the config root to the deploy, which reads the install
# base from that config.
#
# LIMITATION (AC-b2, routed to a sibling issue per the Stage 5 spec): the only
# deployed *.md file is the operator-workspace CLAUDE.md, whose cross-refs are
# RELATIVE TO A REAL OPERATOR WORKSPACE LAYOUT (a sibling pmo-platform/ clone),
# not resolvable inside an isolated /tmp sandbox; and check-doc-links.py resolves
# refs against its OWN repo root (WORKSPACE_ROOT = parents[3] of __file__), not
# the sandbox. So a literal "zero broken refs over the deployed CLAUDE.md"
# assertion would fail on environment-relative refs that are correct in a real
# install. The deployed-tree link integrity of the operator CLAUDE.md is covered
# by the repo's own link gates against the real tree; here we assert the
# primitive is healthy and the deployed MANAGED surface (the allowlists, which
# carry no markdown links) is link-clean by construction.
#
# Run from repo root (resolves repo root from its own location):
#   bash core/deploy/tests/test_upgrade_config_durability.sh
#
# Platform: Darwin-only (setup-workspace.sh's check_platform hard-fails
# elsewhere). On Linux/WSL this prints SKIP and exits 0.
#
# Returns non-zero on any failure.

set -uo pipefail

if [ "$(uname -s)" != "Darwin" ]; then
  printf 'SKIP: test_upgrade_config_durability.sh — setup-workspace.sh is Darwin-only\n'
  exit 0
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"
SETUP="${REPO_ROOT}/docs/scripts/setup-workspace.sh"
DOC_LINKS="${REPO_ROOT}/core/deploy/tools/check-doc-links.py"

# The managed-section SOURCE TEMPLATE whose SHA we perturb to force a regen.
# `raw` tier (no token substitution) → a managed-content edit is a clean
# regeneration trigger with no token noise.
DELTA_SOURCE_REL="core/config/allowlists/cleanup-protect-list.txt"
# Its deployed target basename (hook tier → ~/Claude/.claude/<basename>).
DELTA_TARGET_BASENAME="cleanup-protect-list.txt"
# The composition-surface file we inject the operator addition into. Its
# OPERATOR ADDITIONS fence is asserted present by test_install_end_to_end.sh.
ADDITION_TARGET_BASENAME="egress-allowlist.txt"
# A deliberately invalid sentinel (RFC-2606 .invalid TLD) so it can never be a
# live egress entry; uniquely greppable.
SENTINEL="example.c8-operator-addition-durability-probe.invalid"

PASS=0
FAIL=0
SKIP=0
SBX=""
R8_HOME=""
R8_BEFORE=""
R8_SESSIONS=""
R8_BASE_BEFORE=""
R8_NOTE=""

cleanup() {
  if [ -n "${SBX}" ] && [ -d "${SBX}" ]; then
    rm -rf "${SBX}"
  fi
}
trap cleanup EXIT

report() {
  local name="$1" passed="$2" detail="${3:-}"
  if [ "${passed}" = "1" ]; then
    printf '  PASS: %s\n' "${name}"
    PASS=$((PASS + 1))
  else
    printf '  FAIL: %s\n' "${name}"
    [ -n "${detail}" ] && printf '         %s\n' "${detail}"
    FAIL=$((FAIL + 1))
  fi
}

# skip_with_reason — the only non-pass, non-fail outcome (the convention
# test_refresh_surfaces.sh established): an arm that produced no evidence says
# why and is never counted as passing. Indented, so the standing runner's
# column-0 `^SKIP:` whole-member rule never mistakes it for a member skip.
skip_with_reason() {
  local name="$1" reason="$2"
  printf '  SKIP: %s\n' "${name}"
  printf '         reason: %s\n' "${reason}"
  SKIP=$((SKIP + 1))
}

# Portable per-file hash (macOS `md5 -q`, Linux `md5sum`). Mirrors
# test_deploy_sandbox.sh's hash_file so the safety proof is identical.
hash_file() {
  if command -v md5 >/dev/null 2>&1; then
    md5 -q "$1" 2>/dev/null
  else
    md5sum "$1" 2>/dev/null | awk '{print $1}'
  fi
}

# Manifest of a directory: sorted "relpath  hash" lines. Empty (exit 0) when the
# directory does not exist. An empty manifest is evidence of nothing — r8_classify
# decides what a pair of manifests proves.
manifest_dir() {
  local root="$1"
  [ -d "${root}" ] || return 0
  local f
  while IFS= read -r f; do
    printf '%s  %s\n' "${f#"${root}"/}" "$(hash_file "${f}")"
  done < <(find "${root}" -type f 2>/dev/null | LC_ALL=C sort)
}

# The account home, read from the user database — never from $HOME, which a
# caller may have redirected. Empty when python3 or the database entry is
# missing. The standing runner resolves the account home with this same
# expression, and the R-8r arms assert the two copies stay identical.
R8_ACCOUNT_HOME_PY='import os, pwd; print(pwd.getpwuid(os.getuid()).pw_dir)'
r8_account_home() {
  python3 -c "${R8_ACCOUNT_HOME_PY}" 2>/dev/null || true
}

# r8_live_home — the live-install home R-8 asserts over. PMO_REGRESSION_LIVE_HOME
# wins (the standing runner exports the account home; a verifier may point it at
# a fixture); otherwise the account home from the user database. Never $HOME.
r8_live_home() {
  if [ -n "${PMO_REGRESSION_LIVE_HOME:-}" ]; then
    printf '%s\n' "${PMO_REGRESSION_LIVE_HOME}"
  else
    r8_account_home
  fi
}

# r8_subject_source — "caller" when PMO_REGRESSION_LIVE_HOME names anything other
# than the account home (compared as physical paths), "account" otherwise.
r8_subject_source() {
  local acct acct_phys live_phys
  if [ -z "${PMO_REGRESSION_LIVE_HOME:-}" ]; then
    printf 'account\n'
    return 0
  fi
  acct=$(r8_account_home)
  acct_phys=""
  if [ -n "${acct}" ]; then
    acct_phys=$(cd "${acct}" 2>/dev/null && pwd -P)
  fi
  live_phys=$(cd "${PMO_REGRESSION_LIVE_HOME}" 2>/dev/null && pwd -P)
  if [ -n "${acct_phys}" ] && [ "${live_phys}" = "${acct_phys}" ]; then
    printf 'account\n'
  else
    printf 'caller\n'
  fi
}

# r8_classify <before> <after> — what a pair of manifests proves. One line:
#   pass <n>   identical and non-empty: n files proven untouched
#   empty      identical and empty: no subject, so no proof (report SKIP, never PASS)
#   drift <n>  different: n manifest lines changed — a write reached the subject
r8_classify() {
  local before="$1" after="$2"
  if [ "${before}" != "${after}" ]; then
    printf 'drift %s\n' "$(diff <(printf '%s\n' "${before}") <(printf '%s\n' "${after}") | grep -c '^[<>] ')"
  elif [ -z "${before}" ]; then
    printf 'empty\n'
  else
    printf 'pass %s\n' "$(printf '%s\n' "${before}" | grep -c .)"
  fi
}

# r8_drift_paths <before> <after> — up to five changed relpaths for a FAIL detail.
# Relative paths only: the report must not print the operator's home directory.
r8_drift_paths() {
  diff <(printf '%s\n' "$1") <(printf '%s\n' "$2") \
    | awk '/^[<>] / { p = substr($0, 3); sub(/  [^ ]+$/, "", p)
                      if (!(p in seen)) { seen[p] = 1; if (n < 5) out = out (n ? ", " : "") p; n++ } }
           END { if (n > 5) out = out ", +" (n - 5) " more"; print out }'
}

# r8_sessions <home> — the application sessions a deploy can reach for that home, one
# "<which base>|<skills folder>" a line. Two bases count: the one the home's own default
# config names, and the application's default place where that is another folder, because a
# new sandbox config names the default place whatever the account's own config says. Never
# the run's own config: an intended write into a sandbox base would then read as a live one.
r8_sessions() {
  local cfg="$1/.config/pmo-platform/operator.toml" named="" which base session
  local app="$1/Library/Application Support/Claude/local-agent-mode-sessions"
  if [ -r "${cfg}" ]; then
    named=$(awk -F'"' '/^[[:space:]]*cowork_install_path[[:space:]]*=/ { print $2; exit }' "${cfg}" 2>/dev/null)
  fi
  for which in "config-named" "default place"; do
    base="${app}"
    if [ "${which}" = "config-named" ]; then
      if [ -z "${named}" ] || [ "${named}" -ef "${app}" ]; then continue; fi
      base="${named}"
    fi
    while IFS= read -r session; do
      printf '%s|%s\n' "${which}" "${session}"
    done < <(find "${base}/skills-plugin" -maxdepth 3 -name skills -type d 2>/dev/null | LC_ALL=C sort)
  done
}

# r8_base_manifest <sessions> — "<which base>: <relpath>  <hash>" for the platform's own
# skills and packages in the sessions listed at the start, which is all a deploy writes there.
# The rest is the application's (session data, its own skills, sessions it opens meanwhile),
# and is left out so that the application running does not read as drift.
r8_base_manifest() {
  local which session src
  local -a watched
  while IFS='|' read -r which session; do
    [ -n "${session}" ] || continue
    watched=()
    for src in "${REPO_ROOT}"/core/skills/*/ "${REPO_ROOT}"/operations/skills/*/ "${REPO_ROOT}"/release/skills/*/; do
      src="${src%/}"
      watched+=("${session}/${src##*/}" "${session%/*}/packages/${src##*/}.skill")
    done
    find "${watched[@]}" -type f -exec shasum -a 256 {} + 2>/dev/null \
      | R8_WHICH="${which}" R8_ROOT="${session%/skills-plugin/*}" awk \
        '{ h = $1; sub(/^[^ ]+ +/, ""); print ENVIRON["R8_WHICH"] ": " substr($0, length(ENVIRON["R8_ROOT"]) + 2) "  " h }'
  done <<<"$1" | LC_ALL=C sort
}

# r8_capture <home> — record what the proof watches under one home, before the first
# invocation. r8_prove <home> <note> — compare with that record and print the verdict.
# Both take the home as an argument, so the probe-validity arms drive the very functions
# r8_finish uses, on fixture homes and in subshells that leave this run's record alone.
r8_capture() {
  R8_BEFORE=$(manifest_dir "$1/.claude/skills")
  R8_SESSIONS=$(r8_sessions "$1")
  R8_BASE_BEFORE=$(r8_base_manifest "${R8_SESSIONS}")
}

r8_prove() {
  local home="$1" note="$2" r8_after r8_verdict
  if [ -z "${home}" ]; then
    skip_with_reason "R-8 live-install byte-identity${note}" \
      "the account home could not be resolved (no user-database entry; PMO_REGRESSION_LIVE_HOME unset) — nothing was asserted"
    return 0
  fi
  r8_after=$(manifest_dir "${home}/.claude/skills")
  r8_verdict=$(r8_classify "${R8_BEFORE}" "${r8_after}")
  case "${r8_verdict}" in
    pass\ *)
      report "R-8 live install byte-identical before/after (${r8_verdict#pass } files under the live .claude/skills)${note}" 1 ;;
    empty)
      skip_with_reason "R-8 live-install byte-identity${note}" \
        "no live install: the live .claude/skills holds no files, so there is nothing to prove untouched (and none was created)" ;;
    *)
      report "R-8 live install byte-identical before/after${note}" 0 \
        "${r8_verdict#drift } manifest line(s) changed under the live .claude/skills: $(r8_drift_paths "${R8_BEFORE}" "${r8_after}")" ;;
  esac
  if [ -z "${R8_SESSIONS}" ]; then
    skip_with_reason "R-8b live install base byte-identity${note}" \
      "no install base: no folder a deploy can fall back to for this home holds an application session, so there is nothing to prove untouched"
    return 0
  fi
  r8_after=$(r8_base_manifest "${R8_SESSIONS}")
  r8_verdict=$(r8_classify "${R8_BASE_BEFORE}" "${r8_after}")
  case "${r8_verdict}" in
    pass\ *)
      report "R-8b live install base byte-identical before/after (${r8_verdict#pass } platform files in the application's sessions)${note}" 1 ;;
    empty)
      skip_with_reason "R-8b live install base byte-identity${note}" \
        "the application's sessions hold none of the platform's skills, so there is nothing to prove untouched (and none was written)" ;;
    *)
      report "R-8b live install base byte-identical before/after${note}" 0 \
        "${r8_verdict#drift } manifest line(s) changed under the live install base: $(r8_drift_paths "${R8_BASE_BEFORE}" "${r8_after}")" ;;
  esac
}

# r8_finish — the R-8 detective arm, then the summary, then the exit. This is the
# ONLY exit path once the sandbox exists: add new suites ABOVE its final call so
# the R-8 window covers them (a suite once appended below the old capture ran
# unwatched).
r8_finish() {
  printf '\nR-8 safety proof: the live install is untouched across every invocation above\n'
  r8_prove "${R8_HOME}" "${R8_NOTE}"
  printf '\n======================================================================\n'
  printf 'test_upgrade_config_durability.sh: %d passed, %d failed, %d skipped (bash %s)\n' \
    "${PASS}" "${FAIL}" "${SKIP}" "${BASH_VERSION:-unknown}"
  printf '======================================================================\n'
  if [ "${FAIL}" -ne 0 ]; then
    exit 1
  fi
  exit 0
}

# --- Preflight ---
if [ ! -f "${SETUP}" ]; then
  printf 'FAIL: setup-workspace.sh not found at %s\n' "${SETUP}"
  exit 1
fi
if [ ! -f "${REPO_ROOT}/${DELTA_SOURCE_REL}" ]; then
  printf 'FAIL: delta source template missing: %s\n' "${DELTA_SOURCE_REL}"
  exit 1
fi

SBX=$(mktemp -d -t upgrade-durability.XXXXXX)
mkdir -p "${SBX}/config" "${SBX}/ws" "${SBX}/home"

# R-8 guard (c): capture the live-install manifest BEFORE any invocation.
R8_HOME=$(r8_live_home)
if [ "$(r8_subject_source)" = "caller" ]; then
  R8_NOTE=" [r8: caller]"
fi
if [ -n "${R8_HOME}" ]; then
  r8_capture "${R8_HOME}"
fi

# --- Pre-seed operator.toml so setup-workspace.sh prompts skip (identical to
#     test_install_end_to_end.sh). ---
cat > "${SBX}/config/operator.toml" <<TOML
[meta]
schema_version = 1
managed_by = "pmo-platform"

[identity]
operator_name = "Test Operator"
operator_email = "test@example.com"
operator_git_email = "test@example.com"
operator_github = "test-handle"
operator_phone = ""
operator_role_title = "Test Role"
operator_organization = "Test Org"

[paths]
claude_workspace_root = "${SBX}/ws"
operator_homedir_path = "${SBX}/home"
cowork_install_path = "${SBX}/cowork"
pmo_platform_repo_name = "pmo-platform"

[platform]
work_board = "github"
comms_platform = ""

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
chmod 600 "${SBX}/config/operator.toml"

# --- Stage 1: fresh sandbox install ---
printf '\nStage 1: fresh sandbox install (setup-workspace.sh, real)\n'
install_log=$("${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${SBX}/ws" \
  --config-root "${SBX}/config" \
  < <(yes "") 2>&1)
install_exit=$?

if [ "${install_exit}" -eq 0 ]; then
  report "fresh install exits 0" 1
else
  tail_log=$(printf '%s' "${install_log}" | tail -5 | tr '\n' '|')
  report "fresh install exits 0" 0 "exit ${install_exit}; last lines: ${tail_log}"
fi

state_file="${SBX}/ws/.claude/.workspace-setup.state"
verification_passed=$(jq -r '.verification_passed // false' "${state_file}" 2>/dev/null)
if [ "${verification_passed}" = "true" ]; then
  report "install verification_passed=true" 1
else
  report "install verification_passed=true" 0 "actual: ${verification_passed}"
fi

ADDITION_TARGET="${SBX}/ws/.claude/${ADDITION_TARGET_BASENAME}"
DELTA_TARGET="${SBX}/ws/.claude/${DELTA_TARGET_BASENAME}"

if [ ! -f "${ADDITION_TARGET}" ]; then
  report "addition target deployed (${ADDITION_TARGET_BASENAME})" 0 "missing: ${ADDITION_TARGET}"
  # Without the target the rest is moot; r8_finish still runs R-8, prints the summary and exits non-zero.
  r8_finish
else
  report "addition target deployed (${ADDITION_TARGET_BASENAME})" 1
fi

if [ ! -f "${DELTA_TARGET}" ]; then
  report "delta target deployed (${DELTA_TARGET_BASENAME})" 0 "missing: ${DELTA_TARGET}"
  r8_finish
else
  report "delta target deployed (${DELTA_TARGET_BASENAME})" 1
fi

# --- Stage 2: inject an operator addition INSIDE the OPERATOR ADDITIONS fence ---
printf '\nStage 2: inject operator addition inside the OPERATOR ADDITIONS fence\n'
if ! grep -q "BEGIN OPERATOR ADDITIONS" "${ADDITION_TARGET}"; then
  report "OPERATOR ADDITIONS fence present in ${ADDITION_TARGET_BASENAME}" 0
  r8_finish
fi
report "OPERATOR ADDITIONS fence present in ${ADDITION_TARGET_BASENAME}" 1

# Insert the sentinel on the line immediately after the BEGIN OPERATOR ADDITIONS
# marker (squarely inside the preserved fence).
awk -v s="${SENTINEL}" '
  /BEGIN OPERATOR ADDITIONS/ { print; print s; next }
  { print }
' "${ADDITION_TARGET}" > "${ADDITION_TARGET}.tmp" && mv "${ADDITION_TARGET}.tmp" "${ADDITION_TARGET}"

# Record the sentinel's full line context (number + content) so durability is a
# byte-for-byte, position-stable assertion — not merely "still present somewhere".
ADDITION_BEFORE=$(grep -nF "${SENTINEL}" "${ADDITION_TARGET}")
if [ -n "${ADDITION_BEFORE}" ]; then
  report "operator addition injected inside fence" 1
else
  report "operator addition injected inside fence" 0
fi

# --- Stage 3: build <sbx>/repo-next with an edited managed-section source ---
printf '\nStage 3: build sandboxed repo-next + perturb a managed-section source SHA\n'
REPONEXT="${SBX}/repo-next"
# Copy the repository into the sandbox from the git index (its tracked files, as the
# working tree holds them) plus the .git entry, never the whole directory: an ignored
# path -- a registered in-repo home's contents, a linked worktree under
# .claude/worktrees/ -- is no part of the repository's next version and is never read.
# update.sh derives REPO_ROOT from its own path; .git is carried so the git-aware
# steps it reaches behave exactly as they did under the whole-directory copy.
mkdir -p "${REPONEXT}"
( cd "${REPO_ROOT}" && { git ls-files -z; printf '.git\0'; } \
    | while IFS= read -r -d '' f; do if [ -e "${f}" ]; then printf '%s\0' "${f}"; fi; done \
    | tar --null -T - -cf - ) | ( cd "${REPONEXT}" && tar -xf - )
DELTA_MARKER="# c8-version-delta-probe: simulated managed-content change (do not ship)"
printf '\n%s\n' "${DELTA_MARKER}" >> "${REPONEXT}/${DELTA_SOURCE_REL}"
if grep -qF "c8-version-delta-probe" <<<"$(tail -1 "${REPONEXT}/${DELTA_SOURCE_REL}")"; then
  report "repo-next managed source perturbed" 1
else
  report "repo-next managed source perturbed" 0
fi

# --- Stage 4 (Suite G): non-dry-run update FROM repo-next → real regen ---
printf '\nStage 4 (Suite G): non-dry-run update from repo-next (real content delta)\n'
# update.sh has no --source-repo flag; it derives its REPO_ROOT from its own
# location (update.sh REPO_ROOT=dirname "$0"). Invoking the repo-next COPY's
# update.sh is therefore how the edited source templates become the regen
# source — equivalent to the spec's "--source-repo <sbx>/repo-next" intent.
upd_out=$(bash "${REPONEXT}/update.sh" \
  --config-root "${SBX}/config" \
  --workspace-root "${SBX}/ws" 2>&1)
upd_exit=$?

# Exit-code contract: a real regeneration returns EX_OK (0); a no-op returns
# EX_NOCHANGE (64). Suite G perturbed the source, so EX_OK is required.
if [ "${upd_exit}" -eq 0 ]; then
  report "real-delta update exits EX_OK (0) — regeneration occurred" 1
else
  tail_out=$(printf '%s' "${upd_out}" | tail -4 | tr '\n' '|')
  report "real-delta update exits EX_OK (0) — regeneration occurred" 0 "exit ${upd_exit}; ${tail_out}"
fi

# Phase 3 reports a non-zero regenerated count.
if grep -qE 'Phase 3 complete: [0-9]+ files surveyed, [1-9][0-9]* regenerated' <<<"${upd_out}"; then
  report "update reports >=1 managed section regenerated" 1
else
  p3=$(grep -m1 -E 'Phase 3 complete' <<<"${upd_out}")
  report "update reports >=1 managed section regenerated" 0 "${p3}"
fi

# The deployed target now reflects the repo-next delta (regen actually landed).
if grep -qF "c8-version-delta-probe" "${DELTA_TARGET}"; then
  report "deployed managed section carries the repo-next delta" 1
else
  report "deployed managed section carries the repo-next delta" 0 \
    "delta marker not found in ${DELTA_TARGET}"
fi

# Suite G durability: the operator addition survives the regeneration
# BYTE-FOR-BYTE (same line number + same content as before the update).
ADDITION_AFTER_G=$(grep -nF "${SENTINEL}" "${ADDITION_TARGET}")
if [ "${ADDITION_BEFORE}" = "${ADDITION_AFTER_G}" ]; then
  report "operator addition preserved byte-for-byte across real-delta upgrade" 1
else
  report "operator addition preserved byte-for-byte across real-delta upgrade" 0 \
    "before=[${ADDITION_BEFORE}] after=[${ADDITION_AFTER_G}]"
fi

# --- Stage 4b (Suite T / INT-1): [trackers.<id>] subtable durability (#384) ---
# The load-bearing proof that Option B (named subtables) satisfies the #383 round-
# trip and Option A ([[trackers]] array-of-tables) would NOT: two DISTINCT
# [trackers.<id>] subtables seeded pre-install must survive the real-delta upgrade
# round-trip parseable + DISTINCT + field-complete (no collapse into one block, no
# dropped section, no merged keys).
printf '\nStage 4b (Suite T / INT-1): [trackers.<id>] subtable durability round-trip\n'
CFG_TOML="${SBX}/config/operator.toml"

# (a) exactly TWO distinct [trackers.<id>] section headers survived (Option A would
#     collapse both to a single [trackers] block → count 1 or 0).
tr_count=$(grep -cE '^\[trackers\.[^]]+\]' "${CFG_TOML}" 2>/dev/null | tr -d ' ')
if [ "${tr_count}" = "2" ]; then
  report "two distinct [trackers.<id>] subtables survived round-trip (Option B; not collapsed)" 1
else
  report "two distinct [trackers.<id>] subtables survived round-trip (Option B; not collapsed)" 0 \
    "expected 2 distinct [trackers.*] headers, found ${tr_count}"
fi

# (b) both named subtables present by name.
if grep -qE '^\[trackers\.work\]' "${CFG_TOML}" && grep -qE '^\[trackers\.personal\]' "${CFG_TOML}"; then
  report "both [trackers.work] and [trackers.personal] present after round-trip" 1
else
  report "both [trackers.work] and [trackers.personal] present after round-trip" 0 \
    "one or both subtable headers missing in ${CFG_TOML}"
fi

# (c) field-complete + DISTINCT values (parsed section-aware): work→jira/PROJ/private,
#     personal→github-issues/owner/public-repo/public. Distinct field values prove no
#     key-merge across the two blocks.
tr_parsed=$(awk '
  function unq(v){ gsub(/^[ \t]+|[ \t]+$/,"",v); gsub(/^"|"$/,"",v); return v }
  /^\[/ { intr=(/^\[trackers\.[^]]+\]/); if(intr){ sec=$0 } next }
  intr && /^[[:space:]]*platform[[:space:]]*=/   { split($0,a,"="); print sec "|platform="   unq(a[2]) }
  intr && /^[[:space:]]*identifier[[:space:]]*=/ { split($0,a,"="); print sec "|identifier=" unq(a[2]) }
  intr && /^[[:space:]]*scope[[:space:]]*=/      { split($0,a,"="); print sec "|scope="      unq(a[2]) }
' "${CFG_TOML}" 2>/dev/null)

check_field() { # desc  needle
  if grep -qF "$2" <<<"${tr_parsed}"; then
    report "$1" 1
  else
    report "$1" 0 "missing [$2] in parsed trackers: $(printf '%s' "${tr_parsed}" | tr '\n' ';')"
  fi
}
check_field "trackers.work field-complete (jira/PROJ/private)"                 "[trackers.work]|platform=jira"
check_field "trackers.work identifier survived"                               "[trackers.work]|identifier=PROJ"
check_field "trackers.work scope=private survived"                            "[trackers.work]|scope=private"
check_field "trackers.personal field-complete (github-issues/public)"         "[trackers.personal]|platform=github-issues"
check_field "trackers.personal identifier survived"                           "[trackers.personal]|identifier=owner/public-repo"
check_field "trackers.personal scope=public survived (distinct from work)"    "[trackers.personal]|scope=public"

# --- Stage 5 (Suite F): non-dry-run NO-OP update (re-run from the SAME source) ---
printf '\nStage 5 (Suite F): non-dry-run no-op update (re-run from repo-next)\n'
# A true no-op runs from the SAME source whose SHA is now stored as managed_sha
# — i.e. repo-next, which Stage 4 just regenerated against. Running from the
# ORIGINAL REPO_ROOT here would NOT be a no-op: its source SHA differs from the
# stored repo-next SHA, so update.sh would (correctly) regenerate again. The
# honest "nothing changed since the last update" case is a second run from
# repo-next → EX_NOCHANGE (64), addition intact.
noop_out=$(bash "${REPONEXT}/update.sh" \
  --config-root "${SBX}/config" \
  --workspace-root "${SBX}/ws" 2>&1)
noop_exit=$?

if [ "${noop_exit}" -eq 64 ]; then
  report "no-op update exits EX_NOCHANGE (64)" 1
else
  tail_out=$(printf '%s' "${noop_out}" | tail -4 | tr '\n' '|')
  report "no-op update exits EX_NOCHANGE (64)" 0 "exit ${noop_exit}; ${tail_out}"
fi

ADDITION_AFTER_F=$(grep -nF "${SENTINEL}" "${ADDITION_TARGET}")
if [ "${ADDITION_BEFORE}" = "${ADDITION_AFTER_F}" ]; then
  report "operator addition preserved byte-for-byte across no-op update" 1
else
  report "operator addition preserved byte-for-byte across no-op update" 0 \
    "before=[${ADDITION_BEFORE}] after=[${ADDITION_AFTER_F}]"
fi

# --- Stage 5b (Suite P): non-interactive install + operator.toml preservation ---
# Covers #1531 AC-1 / AC-2 / AC-3. Appended as a NEW named suite; Suites F, G and
# T above are not modified. Runs under the SAME ${SBX} and the SAME trap-cleanup
# EXIT, so the R-8 HARD sandbox invariant (and its live-~/.claude/skills manifest
# proof below) covers every invocation here too — deliberately NOT a second
# `mktemp -d`.
#
# WHY these four deltas and not a re-assertion of Suite T: [trackers.<id>]
# already traverses write_operator_toml's `prior_order` pass-through loop, which
# is the IDENTICAL code path [adapters] / [methodology] traverse. [automation] no
# longer belongs in that list: since v4.23 it is a MANAGED section, so the
# prior_order loop skips it and the generator emits the [automation] header and
# automation_level itself, keeping an operator-set value through ovd(). The
# fixture's automation_level is still asserted durable below, but as a MANAGED key
# (D4) — with passthrough() carrying any operator-ADDED key inside [automation],
# of which the fixture seeds none — and not via the prior_order loop.
# "An unknown operator-added table survives" is therefore already covered. The
# four genuinely uncovered deltas are:
#   D1 value-TYPE fidelity  — every Suite T fixture value is a quoted string, so a
#                             refactor that re-quotes pass-through values would turn
#                             `false` into `"false"` and still pass Suite T.
#   D2 the passthrough() branch — operator-added keys inside a MANAGED section go
#                             through a DIFFERENT function than the prior_order
#                             loop, and had zero coverage.
#   D3 column-0 line-anchoring — five production consumers read operator.toml with a
#                             COLUMN-0 line-anchored key probe. Three of the five are
#                             still section-blind `grep -E '^key'`; the two autonomy-
#                             ceiling readers were hardened to section-AWARE in this
#                             release and deliberately KEPT the column-0 anchor (strict
#                             parity). COLUMN-0 anchoring — not section-blindness — is
#                             therefore the property all five still share, and the one
#                             P-7 rests on. Suite T's section-aware awk is whitespace-
#                             tolerant and would PASS on an indented re-emit that every
#                             one of those five would MISS — silently dropping the
#                             autonomy ceiling to its fallback. P-7 probes with the
#                             consumers' own shape so this suite fails IFF a consumer
#                             would. (See the fuller note at P-7 itself.)
#   D4 MANAGED-key durability — Suite T asserts only non-managed subtables.
#
# NEGATIVE SCOPE — deliberately NOT asserted. Do not "strengthen" this suite by
# adding any of these: each is shipped, documented, or separately routed behaviour,
# and asserting it would make a correct build red.
#   (a) Comments inside operator-added sections — write_operator_toml's own header
#       documents that inline comments are not retained (accepted residual).
#   (b) [[array-of-tables]] preservation — two [[trackers]] blocks verifiably merge
#       into one. This is WHY named [trackers.<id>] subtables (Option B) were chosen;
#       it is documented on purpose in operator.toml.template.
#   (c) Duplicate-section preservation — a section appearing twice merges. TOML-legal
#       outcome; accepted residual.
#   (d) Multi-line array preservation — `k = [` survives and its continuation lines
#       are dropped, producing invalid TOML. A real defect, but undocumented and
#       routed to its own next-release issue rather than fixed here.
printf '\nStage 5b (Suite P): non-interactive install + operator.toml preservation\n'

mkdir -p "${SBX}/gitcfg" \
         "${SBX}/ni-ws" "${SBX}/ni-config" \
         "${SBX}/nifail-ws" "${SBX}/nifail-config" \
         "${SBX}/pres-ws" "${SBX}/pres-config"

# Git-identity isolation is the lever for both non-interactive arms: a populated
# global config for the success arm, an EMPTY one for the failure arm (so
# [OPERATOR_NAME] genuinely has no default). GIT_CONFIG_GLOBAL requires git >= 2.32.
printf '[user]\n\tname = Test Operator\n\temail = test@example.com\n' > "${SBX}/gitcfg/ok"
: > "${SBX}/gitcfg/empty"

# Probe-validity precondition: prove the isolation lever actually works, with BOTH
# arms observed, before any assertion depends on it. Without this a silently
# ignored GIT_CONFIG_GLOBAL would make P-3 read the operator's REAL identity and
# turn a broken lever into a confusing failure rather than a named one.
gitcfg_ok_arm=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" git config --global user.name 2>/dev/null || true)
gitcfg_empty_arm=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/empty" git config --global user.name 2>/dev/null || true)
if [ "${gitcfg_ok_arm}" = "Test Operator" ] && [ -z "${gitcfg_empty_arm}" ]; then
  report "P-0 GIT_CONFIG_GLOBAL isolation live (sensitivity + specificity arms both observed)" 1
else
  report "P-0 GIT_CONFIG_GLOBAL isolation live (sensitivity + specificity arms both observed)" 0 \
    "ok-arm='${gitcfg_ok_arm}' (expected 'Test Operator'); empty-arm='${gitcfg_empty_arm}' (expected empty); git >= 2.32 required"
fi

# Generalized "SECTION|key=rawvalue" extraction over EVERY table and key — Suite T's
# section-aware awk idiom widened from [trackers.*] to the whole file. Comment and
# blank lines are skipped (the generated header carries a timestamp comment that
# legitimately differs run to run). Output is sorted for comm(1).
extract_kv() {
  awk '
    function trim(s){ gsub(/^[ \t]+|[ \t]+$/,"",s); return s }
    /^[[:space:]]*#/ { next }
    /^[[:space:]]*$/ { next }
    /^[[:space:]]*\[/ { sec=trim($0); next }
    {
      eq=index($0,"=")
      if (eq==0) next
      k=trim(substr($0,1,eq-1))
      v=trim(substr($0,eq+1))
      if (k=="") next
      print sec "|" k "=" v
    }
  ' "$1" | LC_ALL=C sort
}

# --- P-1 (AC-1): fresh non-interactive install, stdin CLOSED, no tokens file ---
if [ ! -f "${SBX}/ni-config/operator.toml" ]; then
  report "P-1 precondition: no pre-existing operator.toml at the non-interactive config root" 1
else
  report "P-1 precondition: no pre-existing operator.toml at the non-interactive config root" 0 \
    "unexpected pre-existing ${SBX}/ni-config/operator.toml"
fi

ni_log=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${SBX}/ni-ws" \
  --config-root "${SBX}/ni-config" \
  --non-interactive 0<&- 2>&1)
ni_exit=$?

if [ "${ni_exit}" -eq 0 ]; then
  report "P-1 fresh --non-interactive install exits 0 with stdin closed" 1
else
  ni_tail=$(printf '%s' "${ni_log}" | tail -5 | tr '\n' '|')
  report "P-1 fresh --non-interactive install exits 0 with stdin closed" 0 "exit ${ni_exit}; ${ni_tail}"
fi

NI_TOML="${SBX}/ni-config/operator.toml"
if [ -f "${NI_TOML}" ]; then
  report "P-1 operator.toml written by the unattended run" 1
else
  report "P-1 operator.toml written by the unattended run" 0 "missing: ${NI_TOML}"
fi

ni_verified=$(jq -r '.verification_passed // false' "${SBX}/ni-ws/.claude/.workspace-setup.state" 2>/dev/null)
if [ "${ni_verified}" = "true" ]; then
  report "P-1 unattended install verification_passed=true" 1
else
  report "P-1 unattended install verification_passed=true" 0 "actual: ${ni_verified}"
fi

# --- P-2 (AC-1): fully resolved — no surviving markers AND no empty identity ---
# The two halves catch DIFFERENT failures and neither is redundant: the install's
# own verification gate rejects UNRESOLVED [TOKEN] markers only, and an EMPTY
# substitution leaves no marker behind — so a blank-identity install passes the
# gate. The non-empty half is the load-bearing new assertion.
NI_CLAUDE_MD="${SBX}/ni-ws/CLAUDE.md"
if [ -f "${NI_CLAUDE_MD}" ]; then
  ni_markers=$(grep -cE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${NI_CLAUDE_MD}" 2>/dev/null | tr -d ' ')
  # Sensitivity arm: the SOURCE template must match the same regex, proving the
  # probe can see a marker. A zero from a regex that matches nothing is a broken
  # probe, not a clean result.
  ni_marker_ctl=$(grep -cE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${REPO_ROOT}/core/CLAUDE.md.template" 2>/dev/null | tr -d ' ')
  if [ "${ni_markers}" = "0" ] && [ "${ni_marker_ctl}" != "0" ]; then
    report "P-2 rendered CLAUDE.md carries zero unresolved tokens (control: template matches ${ni_marker_ctl})" 1
  else
    report "P-2 rendered CLAUDE.md carries zero unresolved tokens (control: template matches ${ni_marker_ctl})" 0 \
      "rendered=${ni_markers} (expected 0); control=${ni_marker_ctl} (expected non-zero)"
  fi
else
  report "P-2 rendered CLAUDE.md present" 0 "missing: ${NI_CLAUDE_MD}"
fi

ni_empty_identity=$(grep -cE '^(operator_name|operator_email|operator_role_title|operator_organization) = ""$' "${NI_TOML}" 2>/dev/null | tr -d ' ')
ni_identity_present=$(grep -cE '^(operator_name|operator_email|operator_role_title|operator_organization) = ' "${NI_TOML}" 2>/dev/null | tr -d ' ')
if [ "${ni_empty_identity}" = "0" ] && [ "${ni_identity_present}" = "4" ]; then
  report "P-2 every required identity key resolved NON-empty (4 of 4 present, 0 empty)" 1
else
  report "P-2 every required identity key resolved NON-empty (4 of 4 present, 0 empty)" 0 \
    "empty=${ni_empty_identity} (expected 0); present=${ni_identity_present} (expected 4)"
fi

# P-2c (D4 — MANAGED-key durability on the FRESH path). Every managed [paths] key
# must land NON-EMPTY on an install that had no pre-existing operator.toml.
#
# This arm is NOT a duplicate of P-4 and P-4 structurally cannot replace it. A
# managed key is written from the token whose name write_operator_toml reads; if a
# resolver arm stores under a DIFFERENT token name than the writer reads, the key
# is emitted blank. P-4's populated fixture masks exactly that class of defect,
# because read_operator_toml back-fills the writer's token from the seeded file
# before the writer runs — so the round-trip looks clean while a fresh install is
# silently losing the value. Only the fresh path, with nothing to back-fill from,
# exposes it. That is the live defect this card fixes for
# [paths].cowork_install_path, and this is its regression guard.
ni_empty_paths=$(grep -cE '^(claude_workspace_root|operator_homedir_path|cowork_install_path|pmo_platform_repo_name) = ""$' "${NI_TOML}" 2>/dev/null | tr -d ' ')
ni_paths_present=$(grep -cE '^(claude_workspace_root|operator_homedir_path|cowork_install_path|pmo_platform_repo_name) = ' "${NI_TOML}" 2>/dev/null | tr -d ' ')
if [ "${ni_empty_paths}" = "0" ] && [ "${ni_paths_present}" = "4" ]; then
  report "P-2c every managed [paths] key NON-empty on a FRESH install (4 of 4 present, 0 empty)" 1
else
  report "P-2c every managed [paths] key NON-empty on a FRESH install (4 of 4 present, 0 empty)" 0 \
    "empty=${ni_empty_paths} (expected 0); present=${ni_paths_present} (expected 4) — a managed key was written blank, which means a resolver arm and write_operator_toml disagree on the token name"
fi

# --- P-3 (AC-2): required token with NO default fails loud, before any write ---
nifail_log=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/empty" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${SBX}/nifail-ws" \
  --config-root "${SBX}/nifail-config" \
  --non-interactive 0<&- 2>&1)
nifail_exit=$?

if [ "${nifail_exit}" -ne 0 ]; then
  report "P-3 required token with no default exits NON-ZERO (does not hang, does not substitute)" 1
else
  report "P-3 required token with no default exits NON-ZERO (does not hang, does not substitute)" 0 \
    "exit 0 — an unattended install completed with no identity source"
fi

# The token name must appear on an ERROR line. Grepping the log for the bare
# token would be a BROKEN PROBE: the routine "Active token set:" INFO line lists
# every active token, so it matches whether or not the failure names one.
# Both conditions hold on the SAME line, so they fold into one grep over a
# here-string. An intervening filter stage is not a fix: `writer | grep -F … |
# grep -q` still ends in a reader that closes the pipe on its first match, and
# the surviving producer takes the broken pipe just as `printf` did.
if grep -qE '^ERROR:.*\[OPERATOR_NAME\]' <<<"${nifail_log}"; then
  nifail_named=1
else
  nifail_named=0
fi
# Specificity arm: the SUCCESSFUL P-1 log must NOT satisfy the same predicate.
if grep -qE '^ERROR:.*\[OPERATOR_NAME\]' <<<"${ni_log}"; then
  nifail_ctl=1
else
  nifail_ctl=0
fi
if [ "${nifail_named}" = "1" ] && [ "${nifail_ctl}" = "0" ]; then
  report "P-3 failure names [OPERATOR_NAME] on an ERROR line (specificity: success log does not)" 1
else
  report "P-3 failure names [OPERATOR_NAME] on an ERROR line (specificity: success log does not)" 0 \
    "fail-arm=${nifail_named} (expected 1); success-arm=${nifail_ctl} (expected 0)"
fi

if [ ! -f "${SBX}/nifail-config/operator.toml" ]; then
  report "P-3 fail-before-write: no operator.toml written on the failing run" 1
else
  report "P-3 fail-before-write: no operator.toml written on the failing run" 0 \
    "an operator.toml was written despite the abort"
fi

# --- P-4 / P-5 / P-6 / P-7 (AC-3, D1-D4): preservation over a populated fixture ---
# Every managed key is seeded NON-EMPTY (read_operator_toml skips empty values, so
# an empty seed could not distinguish "preserved" from "never read"). Managed
# claude_workspace_root / operator_homedir_path are seeded to the values the
# installer itself derives, so a difference there would be a real drop rather than
# an expected re-derivation.
PRES_TOML="${SBX}/pres-config/operator.toml"
cat > "${PRES_TOML}" <<TOML
[meta]
schema_version = 1
managed_by = "pmo-platform"

[identity]
operator_name = "Preservation Operator"
operator_email = "pres@example.com"
operator_git_email = "pres-git@example.com"
operator_github = "pres-handle"
operator_phone = "555-0100"
operator_role_title = "Preservation Role"
operator_organization = "Preservation Org"
operator_custom_key = "keep-me"

[paths]
claude_workspace_root = "${SBX}/pres-ws"
operator_homedir_path = "${HOME}"
cowork_install_path = "/tmp/pres-cowork"
pmo_platform_repo_name = "pmo-platform"
operator_instance_evals_results_path = "/tmp/pres-evals"
operator_instance_roadmaps_path = "/tmp/pres-roadmaps"

[platform]
work_board = "github"
comms_platform = "teams"

[adapters]
doc_system = "confluence"
plan_system = "jira"

[methodology]
delivery_approach = "Scrum"

[automation]
automation_level = "bounded_auto"

[session_retro]
enabled = false
min_tool_calls = 12
custom_array = ["a", "b"]

[zz_operator_unknown]
some_string = "kept"
some_int = 7
some_inline_array = ["x", "y"]
TOML
chmod 600 "${PRES_TOML}"

extract_kv "${PRES_TOML}" > "${SBX}/pres-before.kv"
grep -E '^\[' "${PRES_TOML}" | LC_ALL=C sort > "${SBX}/pres-before.tables"

# Run 1 = fresh install; Run 2 = re-bootstrap. Both non-interactive, stdin closed.
# The two runs exercise DIFFERENT flows (fresh_install vs rebootstrap), and both
# route through resolve_all_tokens -> write_operator_toml.
pres_log1=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${SBX}/pres-ws" \
  --config-root "${SBX}/pres-config" \
  --non-interactive 0<&- 2>&1)
pres_exit1=$?
pres_log2=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${SBX}/pres-ws" \
  --config-root "${SBX}/pres-config" \
  --non-interactive 0<&- 2>&1)
pres_exit2=$?

if [ "${pres_exit1}" -eq 0 ] && [ "${pres_exit2}" -eq 0 ]; then
  report "P-4 fresh + re-bootstrap runs both exit 0 over a populated operator.toml" 1
else
  pres_tail=$(printf '%s' "${pres_log2}" | tail -4 | tr '\n' '|')
  report "P-4 fresh + re-bootstrap runs both exit 0 over a populated operator.toml" 0 \
    "run1 exit ${pres_exit1}; run2 exit ${pres_exit2}; ${pres_tail}"
fi

if grep -q 'RE-BOOTSTRAP flow' <<<"${pres_log2}"; then
  report "P-4 second run took the RE-BOOTSTRAP branch (both write paths exercised)" 1
else
  report "P-4 second run took the RE-BOOTSTRAP branch (both write paths exercised)" 0 \
    "run 2 did not report the re-bootstrap flow"
fi

extract_kv "${PRES_TOML}" > "${SBX}/pres-after.kv"
grep -E '^\[' "${PRES_TOML}" | LC_ALL=C sort > "${SBX}/pres-after.tables"

# P-4: no key dropped. comm -23 = present before, absent after.
pres_dropped=$(comm -23 "${SBX}/pres-before.kv" "${SBX}/pres-after.kv")
pres_before_n=$(wc -l < "${SBX}/pres-before.kv" | tr -d ' ')
if [ -z "${pres_dropped}" ] && [ "${pres_before_n}" -gt 0 ]; then
  report "P-4 zero keys dropped across the round-trip (denominator ${pres_before_n} section/key pairs)" 1
else
  report "P-4 zero keys dropped across the round-trip (denominator ${pres_before_n} section/key pairs)" 0 \
    "dropped: $(printf '%s' "${pres_dropped}" | tr '\n' ';') (denominator ${pres_before_n})"
fi

# P-5: table-set equality.
if diff -q "${SBX}/pres-before.tables" "${SBX}/pres-after.tables" >/dev/null 2>&1; then
  report "P-5 table set identical before/after ($(wc -l < "${SBX}/pres-before.tables" | tr -d ' ') tables)" 1
else
  report "P-5 table set identical before/after" 0 \
    "$(diff "${SBX}/pres-before.tables" "${SBX}/pres-after.tables" | tr '\n' ';')"
fi

# P-6 (D1): value-TYPE fidelity, exact and UNQUOTED. A pass-through refactor that
# re-quoted values would turn `false` into `"false"` and `12` into `"12"` while an
# all-string fixture still passed.
p6_fail=""
for p6_expect in 'enabled = false' 'min_tool_calls = 12' 'custom_array = ["a", "b"]' 'some_int = 7'; do
  p6_n=$(grep -Fxc "${p6_expect}" "${PRES_TOML}" 2>/dev/null | tr -d ' ')
  [ "${p6_n}" = "1" ] || p6_fail="${p6_fail} [${p6_expect} -> ${p6_n}]"
done
if [ -z "${p6_fail}" ]; then
  report "P-6 non-string TOML scalars round-trip UNQUOTED (bool, int, inline array; 4 of 4)" 1
else
  report "P-6 non-string TOML scalars round-trip UNQUOTED (bool, int, inline array; 4 of 4)" 0 \
    "expected exactly 1 exact-line match each; got:${p6_fail}"
fi

# P-7 (D3): probe with the CONSUMERS' own shape — COLUMN-0 LINE-ANCHORED. Five
# production readers resolve operator.toml with a column-0 key anchor. Exactly 1 is the
# contract: 0 means the key moved off column 0 or was dropped (the consumer silently
# falls back), >1 means an ambiguous resolution.
#
# The two autonomy-ceiling readers (block-autonomy-ceiling.sh,
# prime-autonomy-ceiling-cache.sh) were ALSO section-blind when this probe was written
# and are now section-AWARE. That hardening deliberately preserved the column-0 anchor —
# strict parity — precisely so this probe's premise stays true of them; only their
# out-of-section behaviour changed, which this probe does not exercise. The remaining
# three readers are still section-blind, so "column-0" rather than "section-blind" is
# the property this probe actually rests on, and the one to keep true.
#
# SCOPE: the subject is the SEEDED preservation fixture below, not a stock install.
# Three of the four keys probed here — automation_level, operator_github and
# pmo_platform_repo_name — ARE emitted at column 0 by a stock write_operator_toml;
# automation_level has been since v4.23, when [automation] became a managed section
# the generator seeds with a "recommend" default. The fourth,
# operator_instance_evals_results_path, is operator-added and the generator never
# emits it, so on a stock install its count is legitimately 0. That is why this
# asserts against a fixture seeding all four keys at column 0 rather than against a
# live operator.toml.
p7_fail=""
for p7_key in automation_level operator_github pmo_platform_repo_name operator_instance_evals_results_path; do
  p7_n=$(grep -c "^${p7_key}" "${PRES_TOML}" 2>/dev/null | tr -d ' ')
  [ "${p7_n}" = "1" ] || p7_fail="${p7_fail} [${p7_key} -> ${p7_n}]"
done
# Specificity arm: a key that does not exist must return 0 under the same probe.
p7_ctl=$(grep -c '^zzz_key_that_does_not_exist' "${PRES_TOML}" 2>/dev/null | tr -d ' ')
if [ -z "${p7_fail}" ] && [ "${p7_ctl}" = "0" ]; then
  report "P-7 consumer-shape probe: 4 of 4 consumer-read keys resolve exactly once at column 0 (specificity arm 0)" 1
else
  report "P-7 consumer-shape probe: 4 of 4 consumer-read keys resolve exactly once at column 0 (specificity arm 0)" 0 \
    "misses:${p7_fail:- none}; specificity arm=${p7_ctl} (expected 0)"
fi

# --- P-8 (probe validity): the assertions above must be PROVABLY able to fail ---
# Mirrors the install-tests precision-probe idiom. Two mutations, one per probe,
# because the two probes catch different things: extract_kv trims leading
# whitespace by design (it is a set comparator), so an INDENTED key is invisible to
# P-4 and visible only to P-7's column-0 shape. That is exactly why D3 needs its
# own probe rather than being folded into the set comparison.
PRES_MUT="${SBX}/pres-mutated.toml"
awk '
  /^\[adapters\]/ { drop=1; next }
  /^\[/           { drop=0 }
  drop            { next }
  { print }
' "${PRES_TOML}" > "${PRES_MUT}"
sed -i.bak 's/^automation_level/  automation_level/' "${PRES_MUT}" && rm -f "${PRES_MUT}.bak"

extract_kv "${PRES_MUT}" > "${SBX}/pres-mutated.kv"
mut_dropped=$(comm -23 "${SBX}/pres-after.kv" "${SBX}/pres-mutated.kv")
if [ -n "${mut_dropped}" ]; then
  report "P-8 negative control (a): the P-4 comparator DOES report a dropped table" 1
else
  report "P-8 negative control (a): the P-4 comparator DOES report a dropped table" 0 \
    "comparator returned empty against a copy with [adapters] deleted — BROKEN PROBE"
fi

mut_anchor=$(grep -c '^automation_level' "${PRES_MUT}" 2>/dev/null | tr -d ' ')
# Mutation-applied precondition (the P-0 idiom, applied to the control itself): an
# ABSENT key also yields 0 at column 0, so `mut_anchor == 0` alone passes vacuously
# on an empty subject — including the exact key-drop P-7 exists to catch. Prove the
# sed bit before drawing the conclusion: the key must now be present INDENTED.
mut_indented=$(grep -c '^[[:space:]][[:space:]]*automation_level' "${PRES_MUT}" 2>/dev/null | tr -d ' ')
if [ "${mut_anchor}" = "0" ] && [ "${mut_indented}" -ge 1 ]; then
  report "P-8 negative control (b): the P-7 column-0 probe DOES report an indented key (mutation applied: ${mut_indented} indented)" 1
else
  report "P-8 negative control (b): the P-7 column-0 probe DOES report an indented key" 0 \
    "expected column-0 count 0 WITH the key present indented; got column-0=${mut_anchor}, indented=${mut_indented} — BROKEN PROBE (indented=0 means the mutation never applied)"
fi

# --- P-9 (stdin OPEN): --non-interactive never reads stdin, whatever stdin is ---
# P-1..P-8 close the descriptor (0<&-). A closed descriptor delivers EOF, and every
# prompt in the installer falls back to its default on EOF -- so a prompt that
# ignores the flag still completes under 0<&-, yet blocks forever for a caller whose
# stdin is a terminal or an inherited pipe. The flag promises "never read stdin";
# only an arm whose stdin stays OPEN and silent can observe that promise broken, so
# these arms run under run_open_stdin, and P-9a proves that harness's stdin really is
# open before any install is judged by it. One install arm per guarded prompt site:
# hook activation (fresh install), hook drift (re-bootstrap over an edited hook),
# guided recovery (unverified state). Each install arm also proves it ran under the
# harness (the START marker) and reached its own prompt site, so an arm that stops
# using the harness, or never reaches its prompt, fails by name. P-9g checks the
# other direction: without the flag, an install fed answers on a pipe is still
# prompted.
printf '\nStage 5b-open (Suite P, P-9): non-interactive install with stdin OPEN\n'
# run_open_stdin BUDGET_S CMD [ARGS...] — run CMD with its stdin attached to a pipe
# that this harness holds OPEN and never writes: a read on it blocks (no data, no
# EOF), which is how a terminal nobody types into, or a pipe inherited from a CI
# runner or an agent session, behaves. `0<&-`, `< /dev/null` and `< <(yes "")` all
# deliver EOF or data, so no arm built on them can see a prompt that blocks.
# stdout/stderr pass through, after an OPEN-STDIN-HARNESS START marker on stderr.
# Returns CMD's exit status, or 124 when CMD is still running after BUDGET_S
# seconds; its process group is then terminated (TERM, then KILL) and the
# OPEN-STDIN-HARNESS TIMEOUT sentinel is written to stderr. python3 (already a hard
# prerequisite of the installer under test) supplies the timeout, because coreutils
# `timeout` is absent from the macOS runner and from a stock macOS host.
OPEN_STDIN_BUDGET_S="${OPEN_STDIN_BUDGET_S:-300}"
run_open_stdin() {
  python3 - "$@" <<'PY'
import os
import signal
import subprocess
import sys

budget = float(sys.argv[1])
sys.stderr.write("OPEN-STDIN-HARNESS: START budget=%ss\n" % sys.argv[1])
sys.stderr.flush()
proc = subprocess.Popen(sys.argv[2:], stdin=subprocess.PIPE, start_new_session=True)
try:
    rc = proc.wait(timeout=budget)
except subprocess.TimeoutExpired:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            break
        try:
            proc.wait(timeout=15)
            break
        except subprocess.TimeoutExpired:
            continue
    sys.stderr.write("OPEN-STDIN-HARNESS: TIMEOUT after %ss (process group terminated)\n" % sys.argv[1])
    rc = 124
finally:
    proc.stdin.close()
sys.exit(rc)
PY
}

# nio_trace LOG NEEDLE — the harness evidence an install arm reports when it fails:
# whether the run was under the harness, whether the harness timed it out, and how
# many lines of the arm's own prompt the run printed. A timed-out run that printed
# its own prompt was held AT that prompt.
nio_trace() {
  printf 'harness start=%s; timeout sentinel=%s; own-prompt lines=%s' \
    "$(grep -c '^OPEN-STDIN-HARNESS: START' <<<"$1")" \
    "$(grep -c 'OPEN-STDIN-HARNESS: TIMEOUT' <<<"$1")" \
    "$(grep -cF "$2" <<<"$1")"
}

mkdir -p "${SBX}/nio-ws" "${SBX}/nio-config"
NIO_STATE="${SBX}/nio-ws/.claude/.workspace-setup.state"
NIO_ACT_NEEDLE='WORKFLOW security hooks now?'
NIO_DRIFT_NEEDLE='Overwrite? (y/N/diff)'
NIO_REC_NEEDLE='Recovery action (R/B/E)'
NIO_SCHEMA_NEEDLE='schema_version is missing or is not'

# Needle sensitivity: each prompt string must be present in the installer, or an
# "absent from the run" assertion below passes vacuously.
nio_needles_missing=""
for nio_n in "${NIO_ACT_NEEDLE}" "${NIO_DRIFT_NEEDLE}" "${NIO_REC_NEEDLE}"; do
  nio_c=$(grep -cF "${nio_n}" "${SETUP}" 2>/dev/null | tr -d ' ')
  [ "${nio_c:-0}" -ge 1 ] || nio_needles_missing="${nio_needles_missing} [${nio_n}]"
done
if [ -z "${nio_needles_missing}" ]; then
  report "P-9 precondition: the 3 prompt strings are present in the installer (absence checks can fail)" 1
else
  report "P-9 precondition: the 3 prompt strings are present in the installer (absence checks can fail)" 0 \
    "not found:${nio_needles_missing} -- a prompt was reworded; move the needle with it"
fi

# P-9a / P-9b -- harness controls, before any install is judged by the harness.
nio_sens_log=$(run_open_stdin 3 bash -c 'read -r _; exit 0' 2>&1)
nio_sens_rc=$?
if [ "${nio_sens_rc}" -eq 124 ] && grep -q 'OPEN-STDIN-HARNESS: TIMEOUT' <<<"${nio_sens_log}"; then
  report "P-9a harness sensitivity: a stub that reads stdin is held, then timed out (stdin open and silent)" 1
else
  report "P-9a harness sensitivity: a stub that reads stdin is held, then timed out (stdin open and silent)" 0 \
    "exit ${nio_sens_rc} (want 124) -- the harness stdin delivered EOF or data, so every P-9 install arm below is vacuous"
fi
nio_spec_log=$(run_open_stdin 3 bash -c 'exit 0' 2>&1)
nio_spec_rc=$?
if [ "${nio_spec_rc}" -eq 0 ] && grep -q '^OPEN-STDIN-HARNESS: START' <<<"${nio_spec_log}" \
   && ! grep -q 'OPEN-STDIN-HARNESS: TIMEOUT' <<<"${nio_spec_log}"; then
  report "P-9b harness specificity: a stub that exits is not reported as a timeout (START marker present)" 1
else
  report "P-9b harness specificity: a stub that exits is not reported as a timeout (START marker present)" 0 \
    "exit ${nio_spec_rc} (want 0); START marker lines=$(grep -c '^OPEN-STDIN-HARNESS: START' <<<"${nio_spec_log}") (want 1); TIMEOUT sentinel lines=$(grep -c 'OPEN-STDIN-HARNESS: TIMEOUT' <<<"${nio_spec_log}") (want 0)"
fi

# P-9c (AC-1): fresh unattended install, stdin OPEN -- the P-1 shape with the stdin
# shape as the only change. Same identity lever as P-1.
nio_log=$(run_open_stdin "${OPEN_STDIN_BUDGET_S}" env GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${SBX}/nio-ws" \
  --config-root "${SBX}/nio-config" \
  --non-interactive 2>&1)
nio_exit=$?
nio_verified=$(jq -r '.verification_passed // false' "${NIO_STATE}" 2>/dev/null)
if [ "${nio_exit}" -eq 0 ] && [ "${nio_verified}" = "true" ] \
   && grep -q '^OPEN-STDIN-HARNESS: START' <<<"${nio_log}"; then
  report "P-9c fresh non-interactive install completes with stdin OPEN (exit 0, verification_passed=true)" 1
else
  report "P-9c fresh non-interactive install completes with stdin OPEN (exit 0, verification_passed=true)" 0 \
    "exit ${nio_exit} (124 = still waiting on stdin after ${OPEN_STDIN_BUDGET_S}s); verification_passed=${nio_verified:-unset}; $(nio_trace "${nio_log}" "${NIO_ACT_NEEDLE}"); $(printf '%s' "${nio_log}" | tail -4 | tr '\n' '|')"
fi

# P-9d (AC-3): hook activation takes its declared default with no prompt. The durable
# key is the content assertion; the log is the conjunct.
nio_master=$(grep -cxF 'master_enabled = false' "${SBX}/nio-config/platform-config.toml" 2>/dev/null | tr -d ' ')
nio_act_prompt=$(grep -cF "${NIO_ACT_NEEDLE}" <<<"${nio_log}" | tr -d ' ')
if [ "${nio_master:-0}" = "1" ] && [ "${nio_act_prompt:-0}" = "0" ]; then
  report "P-9d hook activation writes master_enabled = false and prints no prompt" 1
else
  report "P-9d hook activation writes master_enabled = false and prints no prompt" 0 \
    "master_enabled = false lines=${nio_master:-0} (want 1); prompt lines in the run=${nio_act_prompt:-0} (want 0)"
fi

# P-9e and P-9f reuse P-1's workspace (${SBX}/ni-ws, ${SBX}/ni-config): a closed-stdin
# install that completes on a build with or without the guards, and whose config
# already carries master_enabled. Each arm therefore reaches ITS OWN prompt first, so
# a missing guard fails the arm named for that prompt rather than an earlier one.
NIO_FIX_WS="${SBX}/ni-ws"
NIO_FIX_CFG="${SBX}/ni-config"
NIO_FIX_STATE="${NIO_FIX_WS}/.claude/.workspace-setup.state"

# P-9e: hook DRIFT on a re-bootstrap, stdin OPEN. Edit one deployed hook so its bytes
# differ from source, then re-run. Under the flag the deployed copy stays, nothing is
# prompted or read, and nothing is recorded: the baseline keeps the source hash, and
# no operator decision is written for a decision no operator made. The precondition
# proves the run reached the drift branch (its DRIFT line prints before the prompt,
# guarded or not); the pass proves the flag's branch took it.
nio_hooks_src=("${REPO_ROOT}/core/hooks/"*.sh)
nio_drift_name="$(basename "${nio_hooks_src[0]}")"
nio_drift="${NIO_FIX_WS}/.claude/hooks/${nio_drift_name}"
nio_fix_verified=$(jq -r '.verification_passed // false' "${NIO_FIX_STATE}" 2>/dev/null)
nio_fix_master=$(grep -cE '^[[:space:]]*master_enabled[[:space:]]*=' "${NIO_FIX_CFG}/platform-config.toml" 2>/dev/null | tr -d ' ')
nio_base_before=$(jq -r --arg h "${nio_drift_name}" '.hook_checksums[$h] // ""' "${NIO_FIX_STATE}" 2>/dev/null)
printf '\n# drift probe: an operator edit\n' >> "${nio_drift}"
nio_drift_hash=$(hash_file "${nio_drift}")
nio_src_hash=$(hash_file "${nio_hooks_src[0]}")
nio_drift_log=$(run_open_stdin "${OPEN_STDIN_BUDGET_S}" env GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${NIO_FIX_WS}" \
  --config-root "${NIO_FIX_CFG}" \
  --non-interactive 2>&1)
nio_drift_exit=$?
nio_base_after=$(jq -r --arg h "${nio_drift_name}" '.hook_checksums[$h] // ""' "${NIO_FIX_STATE}" 2>/dev/null)
nio_decided=$(jq -r --arg h "${nio_drift_name}" '(.hook_drift_decisions // {}) | has($h)' "${NIO_FIX_STATE}" 2>/dev/null)
nio_drift_prompt=$(grep -cF "${NIO_DRIFT_NEEDLE}" <<<"${nio_drift_log}" | tr -d ' ')
nio_drift_kept=no
[ "$(hash_file "${nio_drift}")" = "${nio_drift_hash}" ] && nio_drift_kept=yes
if [ "${nio_fix_verified}" = "true" ] && [ "${nio_fix_master:-0}" = "1" ] && [ -n "${nio_base_before}" ] \
   && [ "${nio_drift_hash}" != "${nio_src_hash}" ] && grep -q 'RE-BOOTSTRAP flow' <<<"${nio_drift_log}" \
   && grep -qF "DRIFT: ${nio_drift_name}" <<<"${nio_drift_log}"; then
  report "P-9e precondition: a real drift on a real re-bootstrap past hook activation (verified fixture, master_enabled set, baseline recorded, drift branch reached)" 1
else
  report "P-9e precondition: a real drift on a real re-bootstrap past hook activation (verified fixture, master_enabled set, baseline recorded, drift branch reached)" 0 \
    "fixture verified=${nio_fix_verified:-unset}; master_enabled lines=${nio_fix_master:-0} (want 1); baseline='${nio_base_before}'; edited==source? $([ "${nio_drift_hash}" = "${nio_src_hash}" ] && echo yes || echo no); re-bootstrap lines=$(grep -c 'RE-BOOTSTRAP flow' <<<"${nio_drift_log}"); DRIFT lines=$(grep -cF "DRIFT: ${nio_drift_name}" <<<"${nio_drift_log}")"
fi
if [ "${nio_drift_exit}" -eq 0 ] && [ "${nio_drift_kept}" = "yes" ] \
   && [ "${nio_base_after}" = "${nio_base_before}" ] && [ "${nio_decided}" = "false" ] \
   && [ "${nio_drift_prompt:-0}" = "0" ] && grep -q '^OPEN-STDIN-HARNESS: START' <<<"${nio_drift_log}" \
   && grep -qF "PRESERVED (non-interactive): ${nio_drift_name}" <<<"${nio_drift_log}"; then
  report "P-9e drifted hook left in place under the flag: no prompt, no decision recorded, baseline unchanged" 1
else
  report "P-9e drifted hook left in place under the flag: no prompt, no decision recorded, baseline unchanged" 0 \
    "exit ${nio_drift_exit} (want 0; 124 = waiting on stdin); kept=${nio_drift_kept}; baseline ${nio_base_before:0:12} -> ${nio_base_after:0:12}; decision recorded=${nio_decided:-unset}; PRESERVED (non-interactive) lines=$(grep -cF "PRESERVED (non-interactive): ${nio_drift_name}" <<<"${nio_drift_log}"); $(nio_trace "${nio_drift_log}" "${NIO_DRIFT_NEEDLE}")"
fi

# P-9f: guided RECOVERY, stdin OPEN. An unverified state routes to guided recovery;
# under the flag nothing is prompted or read, nothing is modified, and the run exits
# 66 -- the installer's code for an unattended run that cannot obtain a required
# operator input -- so a caller never reads success from a run that installed nothing.
# The refusal names the schema-mismatch trigger too: a state whose schema_version is
# missing or stale routes here as well, so an upgrade that changes the schema stops
# every unattended re-run at 66 until an operator chooses.
jq '.verification_passed = false' "${NIO_FIX_STATE}" > "${NIO_FIX_STATE}.tmp" && mv "${NIO_FIX_STATE}.tmp" "${NIO_FIX_STATE}"
nio_state_hash=$(hash_file "${NIO_FIX_STATE}")
nio_rec_log=$(run_open_stdin "${OPEN_STDIN_BUDGET_S}" env GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${NIO_FIX_WS}" \
  --config-root "${NIO_FIX_CFG}" \
  --non-interactive 2>&1)
nio_rec_exit=$?
nio_bak=$(find "${NIO_FIX_WS}/.claude" -maxdepth 1 -name '.workspace-setup.state.bak.*' 2>/dev/null | wc -l | tr -d ' ')
nio_rec_prompt=$(grep -cF "${NIO_REC_NEEDLE}" <<<"${nio_rec_log}" | tr -d ' ')
nio_state_kept=no
[ "$(hash_file "${NIO_FIX_STATE}")" = "${nio_state_hash}" ] && nio_state_kept=yes
if grep -q 'routing to guided recovery' <<<"${nio_rec_log}" \
   && [ "${nio_rec_exit}" -eq 66 ] && [ "${nio_state_kept}" = "yes" ] \
   && [ "${nio_bak:-0}" = "0" ] && [ "${nio_rec_prompt:-0}" = "0" ] \
   && grep -q '^OPEN-STDIN-HARNESS: START' <<<"${nio_rec_log}" \
   && grep -qF "${NIO_SCHEMA_NEEDLE}" <<<"${nio_rec_log}"; then
  report "P-9f guided recovery under the flag: routed, exits 66 naming the schema-mismatch trigger, no prompt, state unmodified, no backup" 1
else
  report "P-9f guided recovery under the flag: routed, exits 66 naming the schema-mismatch trigger, no prompt, state unmodified, no backup" 0 \
    "exit ${nio_rec_exit} (want 66; 124 = waiting on stdin); routed=$(grep -c 'routing to guided recovery' <<<"${nio_rec_log}"); state kept=${nio_state_kept}; backups=${nio_bak:-0}; schema trigger named=$(grep -cF "${NIO_SCHEMA_NEEDLE}" <<<"${nio_rec_log}"); $(nio_trace "${nio_rec_log}" "${NIO_REC_NEEDLE}")"
fi

# P-9g: the interactive path is unchanged. Stage 1 installed WITHOUT the flag, answers
# fed on a pipe (< <(yes "")) -- it must still have been prompted. A guard keyed on
# "stdin is not a terminal" instead of on the flag would silence this prompt.
nio_ia_prompt=$(grep -cF "${NIO_ACT_NEEDLE}" <<<"${install_log}" | tr -d ' ')
if [ "${nio_ia_prompt:-0}" -ge 1 ]; then
  report "P-9g without the flag, a piped-answer install is still prompted (interactive behavior unchanged)" 1
else
  report "P-9g without the flag, a piped-answer install is still prompted (interactive behavior unchanged)" 0 \
    "hook-activation prompt lines in the Stage 1 run=${nio_ia_prompt:-0} (want >= 1)"
fi

# --- P-10 (static census): every human-answer read in the installer is guarded ---
# A behavioral arm sees only the prompts on its own path; this census reads every
# `read` in the installer. WHAT IT CHECKS, which is all it claims:
#   * a `read` at command position -- line start, after a separator, after
#     then/do/else/if [!], or after || or && -- optionally behind an IFS=
#     assignment and a `builtin` or `command` prefix;
#   * such a read is a DATA read, and is not counted, when its own line carries an
#     input redirection from anything but the terminal (a heredoc, a here-string,
#     a file, a process substitution): it reads that input, never stdin. Split an
#     output that way freely -- never wrap such a read in a NON_INTERACTIVE branch,
#     which would leave its variables empty under the flag;
#   * a while/until loop whose condition is a read is a data loop only when a pipe
#     leads into it or its condition or `done` carries an input redirection
#     (`done` matched at the loop's own indentation); otherwise it reads stdin;
#   * every other read waits for a human answer, and is guarded only when an
#     earlier line of the same function opens `if [ "${NON_INTERACTIVE}" -eq 1 ]`
#     (no && in the test, no else/elif), at no deeper indentation than the read,
#     closed before it, with a block that ends in return or exit -- so that under
#     the flag control never reaches the read.
# Outside that boundary -- another spelling of the flag test, a read reached through
# eval, a read in a sourced library or a child script -- the census does not look;
# a guard it does not recognize reads as unguarded, so it fails closed. It first
# runs over a fixture with known answers: a census that cannot tell a guarded read
# from an unguarded one, that misses a stdin-reading loop, a `builtin read` or a
# guard that does not stop control, or that counts a data loop, a heredoc-fed read
# or heredoc prose, proves nothing about the installer.
nio_census() {
  python3 - "$1" <<'PY'
import re
import sys

CMD_READ = re.compile(
    r"(^\s*|[;&|!({]\s*|\bthen\s+|\bdo\s+|\belse\s+|\bif\s+!?\s*|\|\|\s*|&&\s*)"
    r"(IFS=\S*\s+)?((builtin|command)\s+)?read(\s|$)")
LOOP_READ = re.compile(r"\b(while|until)\s+(IFS=\S*\s+)?((builtin|command)\s+)?read\b")
FUNC = re.compile(r"^[a-z_][a-z0-9_]*\(\)\s*\{")
HEREDOC = re.compile(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?")
GUARD = re.compile(r"^\s*if\s+\[\s*\"\$\{NON_INTERACTIVE\}\"\s+-eq\s+1\s*\]")
EXITS = re.compile(r"^(return|exit)\b")
IN_REDIR = re.compile(r"(?:^|(?<=[\s;|&]))\d*(<<<|<<-?|<&|<)(?!\()\s*(\S*)")
TERMINAL = ("/dev/tty", "/dev/stdin", "/dev/fd/0")

lines = open(sys.argv[1], encoding="utf-8", errors="replace").read().split("\n")
n = len(lines)
body = [False] * (n + 1)
code = [""] * (n + 1)
term = None
for i, raw in enumerate(lines, 1):
    if term is not None:
        body[i] = True
        if raw.strip() == term:
            term = None
        continue
    code[i] = "" if raw.strip().startswith("#") else re.sub(r"\s#.*$", "", raw)
    m = HEREDOC.search(code[i])
    if m and "<<<" not in code[i]:
        term = m.group(1)


def indent(i):
    return len(lines[i - 1]) - len(lines[i - 1].lstrip())


def reads_data(text):
    for m in IN_REDIR.finditer(text):
        op, src = m.group(1), m.group(2).strip("'\"")
        if (op == "<&" and src in ("0", "")) or (op == "<" and src in TERMINAL):
            continue
        return True
    return False


def piped(text):
    s = text.rstrip().rstrip("\\").rstrip()
    return s.endswith("|") and not s.endswith("||")


def loop_is_fed(i):
    text = code[i]
    head = text[:LOOP_READ.search(text).start()]
    if piped(head):
        return True
    if not head.strip():
        for j in range(i - 1, 0, -1):
            if body[j] or not code[j].strip():
                continue
            if piped(code[j]):
                return True
            break
    parts = re.split(r"\bdo\b", text, maxsplit=1)
    if reads_data(parts[0]):
        return True
    if len(parts) == 2 and re.search(r"\bdone\b", parts[1]):
        return reads_data(re.split(r"\bdone\b", parts[1])[-1])
    for k in range(i + 1, n + 1):
        if not body[k] and indent(k) == indent(i) and re.match(r"\s*done\b", code[k]):
            return reads_data(re.split(r"\bdone\b", code[k], maxsplit=1)[1])
    return False


def dominating_guard(j, i):
    text = code[j]
    if not GUARD.search(text) or indent(j) > indent(i):
        return False
    if "&&" in re.split(r"\bthen\b", text, maxsplit=1)[0]:
        return False
    if re.search(r"\bthen\b", text) and re.search(r"\bfi\s*;?\s*$", text):
        inner = re.sub(r"\bfi\s*;?\s*$", "", re.split(r"\bthen\b", text, maxsplit=1)[1])
        if re.search(r"\b(else|elif)\b", inner):
            return False
        stmts = [s.strip() for s in inner.split(";") if s.strip()]
        return bool(stmts) and bool(EXITS.match(stmts[-1]))
    last = None
    for k in range(j + 1, i):
        if body[k] or not code[k].strip():
            continue
        if indent(k) == indent(j):
            if re.match(r"\s*(else|elif)\b", code[k]):
                return False
            if re.match(r"\s*fi\b", code[k]):
                return last is not None and bool(EXITS.match(last))
        last = code[k].strip()
    return False


func_start, human, unguarded = None, 0, []
for i in range(1, n + 1):
    if body[i]:
        continue
    if FUNC.match(lines[i - 1]):
        func_start = i
    text = code[i]
    if not text.strip():
        continue
    if LOOP_READ.search(text):
        if loop_is_fed(i):
            continue
    elif not CMD_READ.search(text) or reads_data(text):
        continue
    human += 1
    if func_start is None or not any(dominating_guard(j, i) for j in range(func_start, i)):
        unguarded.append(str(i))
print("%d %d %s" % (human, human - len(unguarded), ",".join(unguarded) or "-"))
PY
}
# The fixture's first five functions carry the census's original cases: one guarded
# read, two unguarded (before and after a guard), two data loops, heredoc prose. The
# last four carry the cases a narrower census got wrong: a loop that reads stdin, a
# `builtin read`, a guard that does not stop control -- each must be flagged -- and a
# heredoc-fed read, which must not be.
cat > "${SBX}/nio-census-fixture.sh" <<'NIOFIX'
guarded_prompt() {
  if [ "${NON_INTERACTIVE}" -eq 1 ]; then
    return 0
  fi
  if ! read -r answer; then answer="N"; fi
}
unguarded_prompt() {
  if ! read -r answer; then answer="N"; fi
}
guard_after_read() {
  read -r late || late=""
  if [ "${NON_INTERACTIVE}" -eq 1 ]; then return 0; fi
}
data_loops() {
  while IFS= read -r line; do :; done <<EOF
x
EOF
  printf 'a\n' | while IFS= read -r k; do :; done
}
usage_text() {
  cat <<USAGE
           read stdin. (heredoc prose)
USAGE
}
unfed_loop() {
  while IFS= read -r line; do :; done
}
builtin_prompt() {
  builtin read -r answer || answer="N"
}
guard_not_dominating() {
  if [ "${NON_INTERACTIVE}" -eq 1 ]; then
    printf 'unattended\n' >&2
  fi
  read -r answer || answer="N"
}
heredoc_fed() {
  IFS=$'\t' read -r first second <<EOF
a b
EOF
}
NIOFIX
nio_fix_census=$(nio_census "${SBX}/nio-census-fixture.sh")
nio_inst_census=$(nio_census "${SETUP}")
read -r nio_inst_human nio_inst_guarded nio_inst_unguarded <<<"${nio_inst_census}"
if [ "${nio_fix_census}" = "6 1 8,11,26,29,35" ]; then
  report "P-10 census control: on the fixture it finds 6 human reads, 1 guarded, and names the 5 unguarded lines (a heredoc-fed read not counted)" 1
else
  report "P-10 census control: on the fixture it finds 6 human reads, 1 guarded, and names the 5 unguarded lines (a heredoc-fed read not counted)" 0 \
    "fixture census='${nio_fix_census}' (want '6 1 8,11,26,29,35') -- the census is broken; the installer result below proves nothing"
fi
if [ "${nio_inst_human:-0}" -ge 1 ] && [ "${nio_inst_guarded:-x}" = "${nio_inst_human}" ]; then
  report "P-10 every human-answer read in the installer is NON_INTERACTIVE-guarded (${nio_inst_guarded} of ${nio_inst_human})" 1
else
  report "P-10 every human-answer read in the installer is NON_INTERACTIVE-guarded" 0 \
    "guarded ${nio_inst_guarded} of ${nio_inst_human}; unguarded line(s): ${nio_inst_unguarded}"
fi

# --- Stage 5c (Suite C): CLAUDE.md workspace-root composition surface (ADR-122) ---
# The CUSTOMIZABLE-refresh mechanism. Mirrors Suite G's <sbx>/repo-next
# SHA-perturbation mechanics verbatim, against a different manifest row: the
# workspace-root tier, the markdown marker dialect, and the operator's top-level
# governance file as the target.
#
# Runs its OWN update invocations rather than folding into Stage 3/4, so Suites
# F, G, and T are untouched (Stage-4 test-file contention constraint).
printf '\nStage 5c (Suite C): CLAUDE.md workspace-root composition surface (ADR-122)\n'

CLAUDE_TARGET="${SBX}/ws/CLAUDE.md"
CLAUDE_SOURCE_REL="core/CLAUDE.md.template"
CLAUDE_SENTINEL="c3831-claude-md-operator-addition-durability-probe"

# C-1: the workspace-root tier resolved to <ws>/CLAUDE.md, with the `.template`
#      suffix STRIPPED. The negative limb is the specificity arm: a tier that
#      failed to strip would have written <ws>/CLAUDE.md.template instead, and a
#      presence-only check could not tell the two apart.
if [ -f "${CLAUDE_TARGET}" ]; then
  report "C-1a workspace-root tier deployed <ws>/CLAUDE.md" 1
else
  report "C-1a workspace-root tier deployed <ws>/CLAUDE.md" 0 "missing: ${CLAUDE_TARGET}"
fi
if [ ! -e "${SBX}/ws/CLAUDE.md.template" ]; then
  report "C-1b .template suffix stripped (no <ws>/CLAUDE.md.template)" 1
else
  report "C-1b .template suffix stripped (no <ws>/CLAUDE.md.template)" 0 \
    "unstripped target present — resolver did not strip .template"
fi

if [ ! -f "${CLAUDE_TARGET}" ]; then
  printf '  (Suite C cannot continue without the deployed target)\n'
else

# C-2: the fence is the MARKDOWN dialect, not the plain one. A plain-dialect
#      fence in a markdown governance file renders as visible `# ===` noise AND
#      is what update.sh's pre-ADR-122 `#`-pinned grep expected — so asserting
#      the markdown form is what makes C-8 below meaningful.
c2_pass=1
c2_detail=""
for needle in \
  "<!-- === BEGIN MANAGED SECTION (regenerated by update.sh; do not edit) === -->" \
  "<!-- === END MANAGED SECTION === -->" \
  "<!-- === BEGIN OPERATOR ADDITIONS (preserved across updates) === -->" \
  "<!-- === END OPERATOR ADDITIONS === -->" ; do
  if ! grep -qF "${needle}" "${CLAUDE_TARGET}"; then
    c2_pass=0
    c2_detail="missing markdown fence line: ${needle}"
  fi
done
if grep -qE '^# === BEGIN MANAGED SECTION' "${CLAUDE_TARGET}"; then
  c2_pass=0
  c2_detail="plain-dialect fence leaked into the markdown target"
fi
report "C-2 deployed CLAUDE.md carries the markdown marker dialect" "${c2_pass}" "${c2_detail}"

# C-2b: markdown marker LINES (not just fences), with field 3 = the hex digest —
#       the field index update.sh's awk depends on for both dialects.
c2b_sha=$(grep -m1 -E '^<!-- managed_sha:' "${CLAUDE_TARGET}" | awk '{print $3}')
if grep -qE '^[0-9a-f]{64}$' <<<"${c2b_sha}"; then
  report "C-2b managed_sha marker is markdown-form with a resolved 64-hex digest" 1
else
  report "C-2b managed_sha marker is markdown-form with a resolved 64-hex digest" 0 \
    "awk field 3 of the managed_sha line = [${c2b_sha}]"
fi

# C-3: no unresolved token survived into the composed governance file. This is
#      the same predicate setup-workspace.sh's own verification gate applies; a
#      failure here is the token-coverage blocker the design named.
c3_unresolved=$(grep -oE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${CLAUDE_TARGET}" 2>/dev/null | sort -u | tr '\n' ' ')
if [ -z "${c3_unresolved}" ]; then
  report "C-3 composed CLAUDE.md carries no unresolved [TOKEN]" 1
else
  report "C-3 composed CLAUDE.md carries no unresolved [TOKEN]" 0 \
    "unresolved: ${c3_unresolved}"
fi
# C-3b sensitivity control: the probe CAN see a token. Without this arm a
#      silently-broken grep would report the same clean zero as a correct file.
c3b_seen=$(printf '[OPERATOR_PROJECT_NAME] x\n' | grep -coE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]')
if [ "${c3b_seen}" = "1" ]; then
  report "C-3b sensitivity control: the unresolved-token probe detects a seeded token" 1
else
  report "C-3b sensitivity control: the unresolved-token probe detects a seeded token" 0 \
    "control returned ${c3b_seen}, expected 1 — BROKEN PROBE, C-3's zero is meaningless"
fi

# C-4: inject an operator addition INSIDE the OPERATOR ADDITIONS fence, perturb
#      the CLAUDE.md source template in repo-next, and run a real update.
awk -v s="${CLAUDE_SENTINEL}" '
  /BEGIN OPERATOR ADDITIONS/ { print; print s; next }
  { print }
' "${CLAUDE_TARGET}" > "${CLAUDE_TARGET}.tmp" && mv "${CLAUDE_TARGET}.tmp" "${CLAUDE_TARGET}"

# Slice the additions region with an INDEPENDENT awk extractor rather than
# compose.py's own `extract` subcommand: verifying the writer's preservation with
# the writer's own reader would be circular — a matched pair of bugs would pass.
#
# The comparison is on the additions-section CONTENT plus the sentinel's offset
# WITHIN the fence, not on its absolute line number. Suite G can assert an
# absolute line number because its delta file and its addition file are
# different; here they are the SAME file, so a template delta legitimately grows
# the managed body and shifts the additions section down. An absolute-line
# assertion would fail on correct behavior.
extract_additions_block() {
  awk '
    /BEGIN OPERATOR ADDITIONS/ { f=1; next }
    /END OPERATOR ADDITIONS/   { f=0 }
    f
  ' "$1"
}
offset_in_fence() {
  # Snapshot the producer before the bounded reader sees it. `grep -m1` closes
  # its input on the first match exactly as `head -1` did, so with a live
  # producer upstream the `| head -N` -> `-mN` rewrite relocates the SIGPIPE
  # hazard rather than removing it. A here-string has no writer to signal.
  local _fence_block
  _fence_block="$(extract_additions_block "$1")"
  grep -m1 -nF "${CLAUDE_SENTINEL}" <<<"$_fence_block" | cut -d: -f1
}

CLAUDE_ADDITIONS_BEFORE=$(extract_additions_block "${CLAUDE_TARGET}")
CLAUDE_OFFSET_BEFORE=$(offset_in_fence "${CLAUDE_TARGET}")
if grep -qF "${CLAUDE_SENTINEL}" <<<"${CLAUDE_ADDITIONS_BEFORE}"; then
  report "C-4a operator addition injected inside CLAUDE.md additions fence" 1
else
  report "C-4a operator addition injected inside CLAUDE.md additions fence" 0
fi

CLAUDE_DELTA_MARKER="<!-- c3831-claude-md-version-delta-probe: simulated template change (do not ship) -->"
printf '\n%s\n' "${CLAUDE_DELTA_MARKER}" >> "${REPONEXT}/${CLAUDE_SOURCE_REL}"

cupd_out=$(bash "${REPONEXT}/update.sh" \
  --config-root "${SBX}/config" \
  --workspace-root "${SBX}/ws" 2>&1)
cupd_exit=$?

if [ "${cupd_exit}" -eq 0 ]; then
  report "C-4b CLAUDE.md template delta → update exits EX_OK (0), not EX_NOCHANGE (64)" 1
else
  report "C-4b CLAUDE.md template delta → update exits EX_OK (0), not EX_NOCHANGE (64)" 0 \
    "exit ${cupd_exit}; $(printf '%s' "${cupd_out}" | tail -4 | tr '\n' '|')"
fi

# C-5: the regeneration actually landed in the operator's file.
if grep -qF "c3831-claude-md-version-delta-probe" "${CLAUDE_TARGET}"; then
  report "C-5 deployed CLAUDE.md carries the repo-next template delta" 1
else
  report "C-5 deployed CLAUDE.md carries the repo-next template delta" 0 \
    "delta marker not found in ${CLAUDE_TARGET}"
fi

# C-6: the operator addition survived BYTE-FOR-BYTE. Two limbs: the whole
#      additions-section content is byte-identical, AND the sentinel sits at the
#      same offset within the fence (so preservation is position-stable, not
#      merely "the string is still somewhere in the file").
CLAUDE_ADDITIONS_AFTER=$(extract_additions_block "${CLAUDE_TARGET}")
CLAUDE_OFFSET_AFTER=$(offset_in_fence "${CLAUDE_TARGET}")
if [ "${CLAUDE_ADDITIONS_BEFORE}" = "${CLAUDE_ADDITIONS_AFTER}" ]; then
  report "C-6a operator additions section byte-identical across CLAUDE.md regeneration" 1
else
  report "C-6a operator additions section byte-identical across CLAUDE.md regeneration" 0 \
    "before=[${CLAUDE_ADDITIONS_BEFORE}] after=[${CLAUDE_ADDITIONS_AFTER}]"
fi
if [ -n "${CLAUDE_OFFSET_BEFORE}" ] && [ "${CLAUDE_OFFSET_BEFORE}" = "${CLAUDE_OFFSET_AFTER}" ]; then
  report "C-6b addition holds its position within the fence (offset ${CLAUDE_OFFSET_BEFORE})" 1
else
  report "C-6b addition holds its position within the fence" 0 \
    "offset before=[${CLAUDE_OFFSET_BEFORE}] after=[${CLAUDE_OFFSET_AFTER}]"
fi
# C-6c: the managed body DID move (the delta grew it), so C-6a is proving
#       preservation across a real rewrite rather than across a no-op. Without
#       this arm, C-6a would also pass if nothing had been regenerated at all.
c6c_line_after=$(grep -m1 -nF "${CLAUDE_SENTINEL}" "${CLAUDE_TARGET}" | cut -d: -f1)
if [ -n "${c6c_line_after}" ] && [ "${c6c_line_after}" -gt "${CLAUDE_OFFSET_AFTER}" ]; then
  report "C-6c sensitivity control: the managed body precedes the fence and was rewritten" 1
else
  report "C-6c sensitivity control: the managed body precedes the fence and was rewritten" 0 \
    "absolute line ${c6c_line_after} vs in-fence offset ${CLAUDE_OFFSET_AFTER}"
fi

# C-7: the unconditional pre-write backup (ADR-122 §Decision 7). No installed
#      CLAUDE.md has ever carried an installed_sha marker, so the tamper-backup
#      path cannot fire on a first rewrite; this asserts the recovery copy the
#      EXPENSIVE-reversibility write depends on exists REGARDLESS.
# The backup filename is tier-qualified (tier-basename), because a basename is
# not unique across the manifest — two tiers resolve a target named CLAUDE.md.
# A basename-only glob here would match whichever row happened to be backed up
# and could not tell them apart.
c7_backup=$(find "${SBX}/ws" -maxdepth 2 -path '*/.backup-pre-update-*/workspace-root-CLAUDE.md' -print -quit 2>/dev/null)
if [ -n "${c7_backup}" ] && [ -f "${c7_backup}" ]; then
  report "C-7a pre-write backup of CLAUDE.md exists (unconditional, not tamper-gated)" 1
else
  report "C-7a pre-write backup of CLAUDE.md exists (unconditional, not tamper-gated)" 0 \
    "no .backup-pre-update-*/workspace-root-CLAUDE.md under ${SBX}/ws"
fi
# The backup must be the PRE-regeneration content: it must NOT carry the delta.
if [ -n "${c7_backup}" ] && ! grep -qF "c3831-claude-md-version-delta-probe" "${c7_backup}"; then
  report "C-7b backup captured the PRE-regeneration content (no delta marker)" 1
else
  report "C-7b backup captured the PRE-regeneration content (no delta marker)" 0 \
    "backup already contains the delta — it was taken AFTER the write, not before"
fi

# C-8: THE DIALECT-AWARENESS ARM. Re-run with no further source change. The
#      marker greps in update.sh must PARSE the markdown managed_sha line and
#      find it equal to the source SHA, yielding EX_NOCHANGE (64). A `#`-pinned
#      grep returns empty against this target, so stored != source on EVERY run
#      and the file regenerates forever — EX_NOCHANGE becomes unreachable. This
#      arm is what fails on a dialect-blind parse; C-4b alone does not.
cnoop_out=$(bash "${REPONEXT}/update.sh" \
  --config-root "${SBX}/config" \
  --workspace-root "${SBX}/ws" 2>&1)
cnoop_exit=$?
if [ "${cnoop_exit}" -eq 64 ]; then
  report "C-8a re-run with no delta exits EX_NOCHANGE (64) — markdown managed_sha parsed" 1
else
  report "C-8a re-run with no delta exits EX_NOCHANGE (64) — markdown managed_sha parsed" 0 \
    "exit ${cnoop_exit}; $(grep -m1 -E 'Phase 3 complete' <<<"${cnoop_out}")"
fi
if grep -qE 'Phase 3 complete: [0-9]+ files surveyed, 0 regenerated' <<<"${cnoop_out}"; then
  report "C-8b no-delta re-run regenerates 0 files (no perpetual-regen loop)" 1
else
  report "C-8b no-delta re-run regenerates 0 files (no perpetual-regen loop)" 0 \
    "$(grep -m1 -E 'Phase 3 complete' <<<"${cnoop_out}")"
fi

# C-9: workspace-root resolver precedence — flag > env var > $HOME default.
#      Observable signal: update.sh reports "Target absent (CLAUDE.md, <tier>
#      tier)" when the resolved root holds no CLAUDE.md for that tier, and a
#      would-regenerate / unchanged line when it does. Run under --dry-run so no
#      arm writes anything.
#
#      The probe is TIER-QUALIFIED, and must stay so. More than one manifest row
#      resolves to a target named CLAUDE.md — the workspace-root charter and the
#      operations-root context anchor — in different directories. A basename-only
#      grep cannot tell which row reported absent, so it silently reports the
#      WRONG file's absence and the C-9 precedence arms stop meaning what they
#      say. Suite C's subject is the workspace-root tier; the probe names it.
resolves_claude_md() {
  # Echoes 1 when the run resolved a PRESENT workspace-root CLAUDE.md, 0 when it
  # reported that target absent. Reads the survey line rather than the exit code,
  # because the exit code aggregates every manifest row.
  local out="$1"
  if grep -qE 'Target absent \(CLAUDE\.md, workspace-root tier\)' <<<"${out}"; then
    printf '0'
  else
    printf '1'
  fi
}

c9a_out=$(bash "${REPONEXT}/update.sh" --dry-run \
  --config-root "${SBX}/config" --workspace-root "${SBX}/ws" 2>&1)
report "C-9a --workspace-root flag resolves <ws>/CLAUDE.md" \
  "$(resolves_claude_md "${c9a_out}")" "flag arm reported target absent"

c9b_out=$(PMO_PLATFORM_WORKSPACE_ROOT="${SBX}/ws" bash "${REPONEXT}/update.sh" --dry-run \
  --config-root "${SBX}/config" 2>&1)
report "C-9b PMO_PLATFORM_WORKSPACE_ROOT env resolves <ws>/CLAUDE.md (no flag)" \
  "$(resolves_claude_md "${c9b_out}")" "env arm reported target absent"

# HOME-default arm. HOME is redirected INTO the sandbox (R-8), so the real
# ~/.claude is never a candidate; the before/after manifest at the end of this
# file is the proof.
mkdir -p "${SBX}/homedef/Claude"
cp "${CLAUDE_TARGET}" "${SBX}/homedef/Claude/CLAUDE.md"
c9c_out=$(env -u PMO_PLATFORM_WORKSPACE_ROOT HOME="${SBX}/homedef" \
  bash "${REPONEXT}/update.sh" --dry-run --config-root "${SBX}/config" 2>&1)
report "C-9c \$HOME/Claude default resolves <home>/Claude/CLAUDE.md (no flag, no env)" \
  "$(resolves_claude_md "${c9c_out}")" "HOME-default arm reported target absent"

# C-9d SPECIFICITY ARM: point the flag at a root with NO CLAUDE.md. The probe
#      MUST report absent. Without this, C-9a/b/c could all be passing because
#      the "Target absent" string never appears for any reason — a probe whose
#      negative case is unreachable proves nothing about its positive cases.
mkdir -p "${SBX}/emptyroot"
c9d_out=$(bash "${REPONEXT}/update.sh" --dry-run \
  --config-root "${SBX}/config" --workspace-root "${SBX}/emptyroot" 2>&1)
if [ "$(resolves_claude_md "${c9d_out}")" = "0" ]; then
  report "C-9d specificity control: an empty root DOES report 'Target absent (CLAUDE.md, workspace-root tier)'" 1
else
  report "C-9d specificity control: an empty root DOES report 'Target absent (CLAUDE.md, workspace-root tier)'" 0 \
    "empty root did not report absent — BROKEN PROBE, C-9a/b/c are meaningless"
fi

fi  # end Suite C target-present guard

# --- Stage 5d (Suite S): settings.json operator-key guard + refresh (ADR-121) ---
# Covers #1355 AC-1 / AC-3 / AC-5 / AC-6 / AC-7. Appended as a NEW named suite;
# Suites F, G, T, P and C above are not modified. Runs under the SAME ${SBX} and the
# SAME trap-cleanup EXIT, so the R-8 HARD sandbox invariant (and its
# live-~/.claude/skills manifest proof below) covers every invocation here too —
# deliberately NOT a second `mktemp -d`.
#
# WHAT THIS SUITE GUARDS, stated as the defect it must fail on: update.sh refreshed
# the hook SCRIPTS and nothing refreshed their REGISTRATIONS, so a workspace could
# hold every current hook on disk with the events that would invoke them unwired.
# The field instance was four registration entries across three scripts, plus the
# whole Stop event block. S-1 and S-3 assert that exact set lands; run either
# against a build without the guard and they go red.
#
# THE DENOMINATOR IS THE TEMPLATE'S OWN REGISTRATION SET, enumerated at runtime —
# never a hardcoded count. Registration identity is the (event, matcher, basename)
# triple over the RESOLVED file: basename because the workspace root is baked into
# every command string, and resolved because the template's _comment key names a
# script in prose that substitute_template strips by design. A filename-shaped scan
# of the RAW template counts 19 scripts where the hooks block holds 17; the TWO
# phantoms (setup-workspace.sh and update.sh — both named only in the _comment prose,
# which substitute_template strips) can never appear in a deployed file. S-0a is the
# arm that pins that distinction so the suite cannot be "fixed" toward the wrong
# population. S-0a derives BOTH figures at runtime and asserts only `raw > hooks-block`,
# so the numbers written here are a worked illustration, never the assertion — the
# _comment gained its second phantom (update.sh) in this same release when the Layer-1
# / Layer-2 sentence was added, which is exactly why the arm is not hardcoded.
#
# NEGATIVE SCOPE — deliberately NOT asserted. Each is correct shipped behaviour and
# asserting it would make a correct build red:
#   (a) The overlay's own contents surviving a refresh beyond create-once + migration
#       merge — Claude Code owns overlay precedence, not the platform.
#   (b) A same-path value difference being migrated. It is platform state and is
#       REPLACED (reported + backed up, never silently dropped); promoting it to the
#       overlay would pin a stale platform value forever.
#   (c) Backup-directory uniqueness within the same UTC second — the shipped
#       convention is second-resolution and two writes in one second share a dir.
printf '\nStage 5d (Suite S): settings.json operator-key guard + refresh (ADR-121)\n'

mkdir -p "${SBX}/set-ws" "${SBX}/set-config"

SET_WS="${SBX}/set-ws"
SET_CONFIG="${SBX}/set-config"
SET_JSON="${SET_WS}/.claude/settings.json"
SET_OVERLAY="${SET_WS}/.claude/settings.local.json"
SET_STATE="${SET_WS}/.claude/.workspace-setup.state"
SET_TEMPLATE="${REPO_ROOT}/core/settings.json.template"
# The field-observed gap: 4 registration entries across 3 distinct scripts, plus the
# entire Stop event block. Held as data so every arm probes the same subject.
SET_MISSING_SCRIPTS="block-scope-segregation.sh verify-session-config.sh session-retro-trigger.sh"

sed -e "s|^claude_workspace_root = .*|claude_workspace_root = \"${SET_WS}\"|" \
    -e "s|^operator_homedir_path = .*|operator_homedir_path = \"${SBX}/home\"|" \
    "${SBX}/config/operator.toml" > "${SET_CONFIG}/operator.toml"
chmod 600 "${SET_CONFIG}/operator.toml"

# Enumerate (event, matcher, basename) triples of a settings JSON document.
# Prints one "event|matcher|basename" per line, sorted. Empty output for a file that
# is absent or unparseable — callers distinguish those cases explicitly.
set_triples() {
  python3 -c '
import json, os, sys
try:
    with open(sys.argv[1]) as f:
        doc = json.load(f)
except Exception:
    sys.exit(0)
out = []
for event, blocks in (doc.get("hooks") or {}).items():
    for b in blocks:
        for h in (b.get("hooks") or []):
            out.append("%s|%s|%s" % (event, b.get("matcher", ""), os.path.basename(h.get("command", ""))))
print("\n".join(sorted(out)))
' "$1" 2>/dev/null
}

# Strip the field-observed registrations from a deployed settings.json, dropping any
# event block left empty (which is how the Stop block disappears).
set_strip_registrations() {
  python3 -c '
import json, os, sys
path, missing = sys.argv[1], set(sys.argv[2].split())
with open(path) as f:
    doc = json.load(f)
hooks = doc.get("hooks") or {}
for event in list(hooks):
    kept_blocks = []
    for b in hooks[event]:
        kept = [h for h in (b.get("hooks") or []) if os.path.basename(h.get("command", "")) not in missing]
        if kept:
            nb = dict(b); nb["hooks"] = kept; kept_blocks.append(nb)
    if kept_blocks:
        hooks[event] = kept_blocks
    else:
        del hooks[event]
with open(path, "w") as f:
    json.dump(doc, f, indent=2); f.write("\n")
' "$1" "$2"
}

# Write the two ADR-121 baselines into the state file. "" for either means "absent",
# which the guard must treat as "classify structurally", never as "unchanged".
set_state_baseline() {
  python3 -c '
import json, sys
path, tpl_sha, inst_sha = sys.argv[1], sys.argv[2], sys.argv[3]
with open(path) as f:
    state = json.load(f)
for key, val in (("settings_template_sha", tpl_sha), ("settings_installed_sha", inst_sha)):
    if val == "":
        state.pop(key, None)
    else:
        state[key] = val
with open(path, "w") as f:
    json.dump(state, f, indent=2); f.write("\n")
' "$1" "$2" "$3"
}

set_sha() { shasum -a 256 "$1" | awk '{print $1}'; }

set_refresh() {
  bash "${SETUP}" --source-repo "${REPO_ROOT}" --workspace-root "${SET_WS}" \
    --config-root "${SET_CONFIG}" --refresh-settings "$@" 0<&- 2>&1
}

# --- S-0a (probe validity): the comparison population is the RESOLVED hooks block,
#     not a filename scan of the raw template. Both arms observed. ---
set_tpl_hook_scripts=$(python3 -c '
import json, os, sys
doc = json.load(open(sys.argv[1]))
print(len({os.path.basename(h.get("command","")) for _e, bs in (doc.get("hooks") or {}).items() for b in bs for h in (b.get("hooks") or [])}))
' "${SET_TEMPLATE}")
set_tpl_raw_scan=$(grep -oE '[A-Za-z0-9_.-]+\.sh' "${SET_TEMPLATE}" | LC_ALL=C sort -u | wc -l | tr -d ' ')
if [ "${set_tpl_raw_scan}" -gt "${set_tpl_hook_scripts}" ]; then
  report "S-0a raw-filename scan over-counts the registration population (${set_tpl_raw_scan} vs ${set_tpl_hook_scripts}) — the suite keys on the resolved hooks block" 1
else
  report "S-0a raw-filename scan over-counts the registration population" 0 \
    "raw scan=${set_tpl_raw_scan}, hooks-block distinct=${set_tpl_hook_scripts}; expected raw > hooks-block (the _comment key names a script in prose). If the template's _comment changed, re-derive — do NOT relax this to >=."
fi

# --- S-0b: fresh install establishes the baseline and scaffolds the overlay ---
set_install_log=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${SET_WS}" \
  --config-root "${SET_CONFIG}" \
  --non-interactive 0<&- 2>&1)
set_install_exit=$?
if [ "${set_install_exit}" -eq 0 ] && [ -f "${SET_JSON}" ]; then
  report "S-0b fresh install for Suite S deployed settings.json" 1
else
  report "S-0b fresh install for Suite S deployed settings.json" 0 \
    "exit ${set_install_exit}; $(printf '%s' "${set_install_log}" | tail -3 | tr '\n' '|')"
fi

if [ -f "${SET_OVERLAY}" ] && [ "$(tr -d ' \n' < "${SET_OVERLAY}")" = "{}" ]; then
  report "S-0b install scaffolds an EMPTY settings.local.json overlay (create-once contract)" 1
else
  report "S-0b install scaffolds an EMPTY settings.local.json overlay (create-once contract)" 0 \
    "present=$([ -f "${SET_OVERLAY}" ] && echo yes || echo no); body=$(tr -d ' \n' < "${SET_OVERLAY}" 2>/dev/null)"
fi

set_state_tpl=$(jq -r '.settings_template_sha // ""' "${SET_STATE}" 2>/dev/null)
set_state_inst=$(jq -r '.settings_installed_sha // ""' "${SET_STATE}" 2>/dev/null)
if [ -n "${set_state_tpl}" ] && [ -n "${set_state_inst}" ] && [ "${set_state_tpl}" != "${set_state_inst}" ]; then
  report "S-0b install records BOTH baselines, and they are distinct (trigger != anchor)" 1
else
  report "S-0b install records BOTH baselines, and they are distinct (trigger != anchor)" 0 \
    "template_sha='${set_state_tpl}' installed_sha='${set_state_inst}'"
fi

# Guard the rest of the suite on a deployed target — without it every arm below is
# vacuous rather than failing.
if [ ! -f "${SET_JSON}" ]; then
  report "S-* preconditions (deployed settings.json present)" 0 "missing: ${SET_JSON}"
else

# --- S-1 (AC-4 + AC-6, the headline arm): a workspace installed at an OLDER
#     template — untouched platform copy, stale trigger — receives every missing
#     registration. This is the field defect, reproduced exactly. ---
set_strip_registrations "${SET_JSON}" "${SET_MISSING_SCRIPTS}"
# The platform DID write this file (from the older template), so the anchor matches
# it and the trigger is stale. That is precisely the pre-ADR-121 install shape.
set_state_baseline "${SET_STATE}" "0000000000000000000000000000000000000000000000000000000000000000" "$(set_sha "${SET_JSON}")"

# Probe-validity precondition: the registrations must be ABSENT now, or the
# post-refresh assertion proves nothing. Sensitivity arm with an observed non-zero.
set_before_count=$(set_triples "${SET_JSON}" | grep -c . || true)
set_tpl_count=$(set_triples "${SET_TEMPLATE}" | grep -c . || true)
set_before_missing=$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | grep -c . || true)
if [ "${set_before_missing}" -gt 0 ] && [ "${set_before_count}" -lt "${set_tpl_count}" ]; then
  report "S-1 precondition: ${set_before_missing} of ${set_tpl_count} template registrations are ABSENT before the refresh (assertion is not vacuous)" 1
else
  report "S-1 precondition: registrations are ABSENT before the refresh" 0 \
    "missing=${set_before_missing} live=${set_before_count} template=${set_tpl_count}"
fi
if grep -q '^Stop|' <<<"$(set_triples "${SET_JSON}")"; then
  report "S-1 precondition: the Stop event block is absent before the refresh" 0 "Stop block unexpectedly present"
else
  report "S-1 precondition: the Stop event block is absent before the refresh" 1
fi

set_s1_log=$(set_refresh); set_s1_exit=$?
if [ "${set_s1_exit}" -eq 0 ]; then
  report "S-1 --refresh-settings exits 0 on an untouched stale copy" 1
else
  report "S-1 --refresh-settings exits 0 on an untouched stale copy" 0 \
    "exit ${set_s1_exit}; $(printf '%s' "${set_s1_log}" | tail -3 | tr '\n' '|')"
fi
if grep -q 'S-1 settings.json is an untouched platform copy' <<<"${set_s1_log}"; then
  report "S-1 guard classified the untouched copy as S-1 (byte-exact anchor arm, no structural diff)" 1
else
  report "S-1 guard classified the untouched copy as S-1" 0 \
    "$(grep -m2 -E 'S-[0-5]' <<<"${set_s1_log}" | tr '\n' '|')"
fi

set_after_missing=$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | grep -c . || true)
if [ "${set_after_missing}" -eq 0 ]; then
  report "S-1 ALL ${set_tpl_count} template registrations reach the previously-deployed install (0 missing, was ${set_before_missing})" 1
else
  report "S-1 ALL template registrations reach the previously-deployed install" 0 \
    "still missing ${set_after_missing}: $(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | tr '\n' ' ')"
fi

# Name the field-observed scripts explicitly, so the arm reads as the defect it
# closes rather than as an anonymous set difference.
set_named_missing=0
for set_script in ${SET_MISSING_SCRIPTS}; do
  if ! grep -q "|${set_script}$" <<<"$(set_triples "${SET_JSON}")"; then
    set_named_missing=$((set_named_missing + 1))
  fi
done
if [ "${set_named_missing}" -eq 0 ]; then
  report "S-1 the three field-observed scripts are registered after the refresh (block-scope-segregation / verify-session-config / session-retro-trigger)" 1
else
  report "S-1 the three field-observed scripts are registered after the refresh" 0 \
    "${set_named_missing} of 3 still unregistered"
fi
if grep -q '^Stop|' <<<"$(set_triples "${SET_JSON}")"; then
  report "S-1 the Stop event block reaches the previously-deployed install" 1
else
  report "S-1 the Stop event block reaches the previously-deployed install" 0 "no Stop registration after refresh"
fi
if grep -qE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${SET_JSON}" 2>/dev/null; then
  report "S-1 refreshed settings.json carries no unresolved token" 0 \
    "$(grep -oE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${SET_JSON}" | sort -u | tr '\n' ' ')"
else
  report "S-1 refreshed settings.json carries no unresolved token" 1
fi
if jq -e 'has("_comment")' "${SET_JSON}" >/dev/null 2>&1; then
  report "S-1 refreshed settings.json is a clean JSON document (_comment stripped)" 0 "_comment survived the refresh"
else
  report "S-1 refreshed settings.json is a clean JSON document (_comment stripped)" 1
fi
if [ "$(tr -d ' \n' < "${SET_OVERLAY}")" = "{}" ]; then
  report "S-1 the overlay is NOT written when there is nothing to migrate" 1
else
  report "S-1 the overlay is NOT written when there is nothing to migrate" 0 "overlay body: $(tr -d ' \n' < "${SET_OVERLAY}")"
fi

# --- S-0 (AC-3): an immediate re-run is a true no-op — both baselines match, so
#     nothing is written. This is what keeps update.sh's EX_NOCHANGE reachable. ---
set_s0_before=$(set_sha "${SET_JSON}")
set_s0_log=$(set_refresh); set_s0_exit=$?
set_s0_after=$(set_sha "${SET_JSON}")
if [ "${set_s0_exit}" -eq 0 ] && [ "${set_s0_before}" = "${set_s0_after}" ] \
   && grep -q 'S-0 settings.json already current' <<<"${set_s0_log}"; then
  report "S-0 idempotent re-run writes nothing (both baselines match; byte-identical)" 1
else
  report "S-0 idempotent re-run writes nothing" 0 \
    "exit ${set_s0_exit}; hash_changed=$([ "${set_s0_before}" = "${set_s0_after}" ] && echo no || echo YES); $(grep -m1 -E 'S-[0-5]' <<<"${set_s0_log}")"
fi

# --- S-0 force arm: --force-regen overrides the no-op skip but STILL runs the
#     guard first, so forcing can never bypass operator-key migration. ---
set_sf_log=$(set_refresh --force-regen); set_sf_exit=$?
if [ "${set_sf_exit}" -eq 0 ] && ! grep -q 'S-0 settings.json already current' <<<"${set_sf_log}"; then
  report "S-0 --force-regen overrides the no-op skip (classification still rendered)" 1
else
  report "S-0 --force-regen overrides the no-op skip" 0 \
    "exit ${set_sf_exit}; $(grep -m1 -E 'S-[0-5]' <<<"${set_sf_log}")"
fi

# --- S-2 (AC-3, no false fire): a formatting-only difference is NOT a
#     customization. Re-indent the deployed file and drop the anchor, forcing the
#     structural path; it must find nothing operator-only and touch no overlay. ---
python3 -c '
import json, sys
p = sys.argv[1]
doc = json.load(open(p))
with open(p, "w") as f:
    json.dump(doc, f, indent=6)   # same content, different bytes
    f.write("\n\n")
' "${SET_JSON}"
set_state_baseline "${SET_STATE}" "" ""
set_overlay_before=$(set_sha "${SET_OVERLAY}")
set_s2_log=$(set_refresh); set_s2_exit=$?
set_overlay_after=$(set_sha "${SET_OVERLAY}")
if [ "${set_s2_exit}" -eq 0 ] && grep -q 'S-2 no operator-added content' <<<"${set_s2_log}"; then
  report "S-2 a formatting-only difference does NOT fire the operator-key guard (AC-3)" 1
else
  report "S-2 a formatting-only difference does NOT fire the operator-key guard (AC-3)" 0 \
    "exit ${set_s2_exit}; $(grep -m1 -E 'S-[0-5]' <<<"${set_s2_log}")"
fi
if [ "${set_overlay_before}" = "${set_overlay_after}" ]; then
  report "S-2 the overlay is untouched on a no-customization refresh" 1
else
  report "S-2 the overlay is untouched on a no-customization refresh" 0 "overlay hash changed"
fi
if [ "$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | grep -c . || true)" -eq 0 ]; then
  report "S-2 the full template registration set is still present after the reformat path" 1
else
  report "S-2 the full template registration set is still present after the reformat path" 0
fi

# --- S-3 (AC-1 + AC-5, the guard-gated arm): operator content AND a stale file in
#     one fixture. The operator key must survive (migrated), AND every template
#     registration must land. Both halves, or the refresh is not guard-gated. ---
set_strip_registrations "${SET_JSON}" "${SET_MISSING_SCRIPTS}"
python3 -c '
import json, sys
p = sys.argv[1]
doc = json.load(open(p))
doc["env"] = {"SUITE_S_OPERATOR_KEY": "operator-value"}                  # unknown top-level key
doc["permissions"]["allow"].append("Bash(suite-s-operator-tool *)")      # permissions list extra
doc["hooks"]["PreToolUse"].append({"matcher": "Task",
    "hooks": [{"type": "command", "command": "/opt/suite-s/operator-hook.sh"}]})
with open(p, "w") as f:
    json.dump(doc, f, indent=2); f.write("\n")
' "${SET_JSON}"
set_state_baseline "${SET_STATE}" "" ""
set_s3_missing_before=$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | grep -c . || true)
set_s3_log=$(set_refresh); set_s3_exit=$?

# The name says MIGRATED, so the assertion must be CONTENT, not the log line that
# announces it. Asserting only `grep 'S-3 MIGRATED'` would stay green under exactly
# the rejected alternative this arm exists to exclude — warn about the operator's
# keys but never move them — because that build still prints the warning. Under
# gate-efficacy Requirement (a) a log line is a proxy signal and is forbidden as the
# sole verdict-bearing assertion (the S-10 -> S-10b remedy, applied here).
# The log grep is RETAINED as a conjunct: it pins the classification that produced
# the migration, so the arm cannot pass off some other write path as an S-3.
set_s3_overlay_keys=$(python3 -c '
import json, sys
try:
    doc = json.load(open(sys.argv[1]))
except Exception:
    print(0); sys.exit(0)
print(len(doc) if isinstance(doc, dict) else 0)
' "${SET_OVERLAY}")
if [ "${set_s3_exit}" -eq 0 ] \
   && [ "${set_s3_overlay_keys}" -gt 0 ] \
   && grep -q 'SUITE_S_OPERATOR_KEY' "${SET_OVERLAY}" \
   && grep -q 'S-3 MIGRATED operator-added settings' <<<"${set_s3_log}"; then
  report "S-3 operator-added content is MIGRATED, not merely warned about (AC-1)" 1
else
  report "S-3 operator-added content is MIGRATED, not merely warned about (AC-1)" 0 \
    "exit ${set_s3_exit}; overlay_keys=${set_s3_overlay_keys} (expected >0); operator key in overlay=$(grep -q 'SUITE_S_OPERATOR_KEY' "${SET_OVERLAY}" && echo yes || echo NO); $(grep -m2 -E 'S-[0-5]' <<<"${set_s3_log}" | tr '\n' '|')"
fi
set_s3_named=0
for set_key in SUITE_S_OPERATOR_KEY 'Bash(suite-s-operator-tool \*)' operator-hook.sh; do
  grep -q "${set_key}" "${SET_OVERLAY}" || set_s3_named=$((set_s3_named + 1))
done
if [ "${set_s3_named}" -eq 0 ]; then
  report "S-3 all three operator shapes reach settings.local.json (top-level key, permissions entry, hook registration)" 1
else
  report "S-3 all three operator shapes reach settings.local.json" 0 \
    "${set_s3_named} of 3 absent from ${SET_OVERLAY}"
fi
if grep -q 'SUITE_S_OPERATOR_KEY' "${SET_JSON}"; then
  report "S-3 the managed file is regenerated clean (operator content no longer in it)" 0 "operator key still present in the managed file"
else
  report "S-3 the managed file is regenerated clean (operator content no longer in it)" 1
fi
set_s3_missing_after=$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | grep -c . || true)
if [ "${set_s3_missing_before}" -gt 0 ] && [ "${set_s3_missing_after}" -eq 0 ]; then
  report "S-3 the template addition ALSO lands in the same run (${set_s3_missing_before} missing -> 0) — refresh and preservation both, which is AC-5" 1
else
  report "S-3 the template addition ALSO lands in the same run" 0 \
    "missing before=${set_s3_missing_before} after=${set_s3_missing_after}"
fi
if ls -d "${SET_WS}"/.backup-pre-update-* >/dev/null 2>&1; then
  report "S-3 a pre-migration backup of the managed file exists" 1
else
  report "S-3 a pre-migration backup of the managed file exists" 0 "no .backup-pre-update-* under ${SET_WS}"
fi

# --- S-4: the one case that must never be resolved silently. The overlay already
#     defines a migrating key with a DIFFERENT value -> abort, write NOTHING. ---
python3 -c '
import json, sys
sp, ov = sys.argv[1], sys.argv[2]
doc = json.load(open(sp)); doc["env"] = {"SUITE_S_OPERATOR_KEY": "managed-file-value"}
with open(sp, "w") as f: json.dump(doc, f, indent=2); f.write("\n")
o = json.load(open(ov)); o.setdefault("env", {})["SUITE_S_OPERATOR_KEY"] = "overlay-DIFFERENT-value"
with open(ov, "w") as f: json.dump(o, f, indent=2); f.write("\n")
' "${SET_JSON}" "${SET_OVERLAY}"
set_state_baseline "${SET_STATE}" "" ""
set_s4_before=$(set_sha "${SET_JSON}")
set_s4_overlay_before=$(set_sha "${SET_OVERLAY}")
set_s4_log=$(set_refresh); set_s4_exit=$?
set_s4_after=$(set_sha "${SET_JSON}")
set_s4_overlay_after=$(set_sha "${SET_OVERLAY}")
if [ "${set_s4_exit}" -eq 0 ] && [ "${set_s4_before}" = "${set_s4_after}" ] \
   && [ "${set_s4_overlay_before}" = "${set_s4_overlay_after}" ]; then
  report "S-4 a migration conflict writes NOTHING — managed file and overlay both byte-identical" 1
else
  report "S-4 a migration conflict writes NOTHING" 0 \
    "exit ${set_s4_exit}; managed_changed=$([ "${set_s4_before}" = "${set_s4_after}" ] && echo no || echo YES); overlay_changed=$([ "${set_s4_overlay_before}" = "${set_s4_overlay_after}" ] && echo no || echo YES)"
fi
if grep -q 'S-4 settings refresh ABORTED' <<<"${set_s4_log}" \
   && grep -q 'SUITE_S_OPERATOR_KEY' <<<"${set_s4_log}" \
   && grep -q 'REGISTRATIONS did NOT land' <<<"${set_s4_log}"; then
  report "S-4 the abort names the conflicting key AND states that registrations did not land" 1
else
  report "S-4 the abort names the conflicting key AND states that registrations did not land" 0 \
    "$(grep -m3 -E 'S-4' <<<"${set_s4_log}" | tr '\n' '|')"
fi

# --- S-5: an unparseable live file means the runtime is loading NO platform
#     settings — strictly worse than any customization loss. Back up, regenerate. ---
printf '{ this is not valid json ' > "${SET_JSON}"
set_state_baseline "${SET_STATE}" "" ""
set_s5_log=$(set_refresh); set_s5_exit=$?
if [ "${set_s5_exit}" -eq 0 ] && grep -q 'S-5 settings.json is not parseable JSON' <<<"${set_s5_log}"; then
  report "S-5 an unparseable settings.json is classified as the tamper case" 1
else
  report "S-5 an unparseable settings.json is classified as the tamper case" 0 \
    "exit ${set_s5_exit}; $(grep -m1 -E 'S-[0-5]' <<<"${set_s5_log}")"
fi
if ls -d "${SET_WS}"/.backup-tampered-* >/dev/null 2>&1; then
  report "S-5 the unparseable bytes are preserved on the tamper backup convention" 1
else
  report "S-5 the unparseable bytes are preserved on the tamper backup convention" 0 "no .backup-tampered-* under ${SET_WS}"
fi
if jq -e . "${SET_JSON}" >/dev/null 2>&1 \
   && [ "$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | grep -c . || true)" -eq 0 ]; then
  report "S-5 the file is regenerated to valid JSON carrying the full registration set" 1
else
  report "S-5 the file is regenerated to valid JSON carrying the full registration set" 0
fi

# --- S-6: --dry-run classifies and writes nothing. ---
python3 -c '
import json, sys
p = sys.argv[1]; doc = json.load(open(p))
doc["env"] = {"SUITE_S_DRYRUN_KEY": "x"}
with open(p, "w") as f: json.dump(doc, f, indent=2); f.write("\n")
' "${SET_JSON}"
set_state_baseline "${SET_STATE}" "" ""
set_s6_before=$(set_sha "${SET_JSON}")
set_s6_overlay_before=$(set_sha "${SET_OVERLAY}")
set_s6_log=$(set_refresh --dry-run); set_s6_exit=$?
if [ "${set_s6_exit}" -eq 0 ] \
   && [ "${set_s6_before}" = "$(set_sha "${SET_JSON}")" ] \
   && [ "${set_s6_overlay_before}" = "$(set_sha "${SET_OVERLAY}")" ] \
   && grep -q '\[dry-run\] S-3' <<<"${set_s6_log}"; then
  report "S-6 --dry-run reports the classification and writes nothing" 1
else
  report "S-6 --dry-run reports the classification and writes nothing" 0 \
    "exit ${set_s6_exit}; $(grep -m1 -E 'dry-run\] S-' <<<"${set_s6_log}")"
fi

# --- S-7 (AC-7): ADR-121 is Accepted. The design gates the refresh mechanism on
#     the ADR's status FIELD, so the check reads that field rather than inferring
#     acceptance from the file existing. ---
SET_ADR="${REPO_ROOT}/core/ADRs/ADR-121-settings-json-baseline-anchored-refresh.md"
if [ -f "${SET_ADR}" ]; then
  set_adr_status=$(awk '/^---$/{n++; next} n==1 && /^status:/{sub(/^status:[[:space:]]*/, ""); print; exit}' "${SET_ADR}")
  case "${set_adr_status}" in
    Accepted*)
      report "S-7 ADR-121 status field reads Accepted (AC-7)" 1 ;;
    *)
      report "S-7 ADR-121 status field reads Accepted (AC-7)" 0 "status: ${set_adr_status:-<unreadable>}" ;;
  esac
else
  report "S-7 ADR-121 present" 0 "missing: ${SET_ADR}"
fi

# --- S-8 (probe validity): the arms above must be PROVABLY able to fail. Mirrors
#     Suite P's P-8 and Suite C's C-9. A zero whose control also returns zero is a
#     broken probe, so the comparator is exercised on a known-bad subject. ---
set_probe_tmp="${SBX}/set-probe.json"
python3 -c '
import json, sys
doc = json.load(open(sys.argv[1]))
del doc["hooks"]["SessionStart"]
with open(sys.argv[2], "w") as f: json.dump(doc, f, indent=2)
' "${SET_JSON}" "${set_probe_tmp}"
set_probe_missing=$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${set_probe_tmp}") | grep -c . || true)
set_control_missing=$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | grep -c . || true)
if [ "${set_probe_missing}" -gt 0 ] && [ "${set_control_missing}" -eq 0 ]; then
  report "S-8 the registration comparator discriminates (mutated subject ${set_probe_missing} missing / control 0) — the S-1/S-3 zeros are real" 1
else
  report "S-8 the registration comparator discriminates" 0 \
    "mutated=${set_probe_missing} (expected >0); control=${set_control_missing} (expected 0). Equal values mean a BROKEN PROBE and every S-* zero above is meaningless."
fi
set_absent_probe=$(set_triples "${SBX}/set-does-not-exist.json" | grep -c . || true)
if [ "${set_absent_probe}" -eq 0 ]; then
  report "S-8 the comparator returns empty for an absent file (specificity arm)" 1
else
  report "S-8 the comparator returns empty for an absent file (specificity arm)" 0 "returned ${set_absent_probe} triples for a nonexistent path"
fi

# --- S-9 (AC-4 + AC-6, end-to-end): the SHIPPED update path — not the flow it
#     delegates to — carries the missing registrations into a previously-deployed
#     install. S-1 proves the guard; this proves update.sh actually invokes it. ---
set_strip_registrations "${SET_JSON}" "${SET_MISSING_SCRIPTS}"
set_state_baseline "${SET_STATE}" "0000000000000000000000000000000000000000000000000000000000000000" "$(set_sha "${SET_JSON}")"
rm -f "${SET_OVERLAY}"           # also exercises Phase 2.5d on an existing workspace
set_s9_missing_before=$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | grep -c . || true)
if [ "${set_s9_missing_before}" -gt 0 ]; then
  report "S-9 precondition: ${set_s9_missing_before} registrations absent before ./update.sh (assertion is not vacuous)" 1
else
  report "S-9 precondition: registrations absent before ./update.sh" 0 "nothing missing — the fixture did not seed"
fi

set_s9_out=$(bash "${REPO_ROOT}/update.sh" \
  --config-root "${SET_CONFIG}" \
  --workspace-root "${SET_WS}" 2>&1)
set_s9_exit=$?

set_s9_missing_after=$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | grep -c . || true)
if [ "${set_s9_missing_after}" -eq 0 ]; then
  report "S-9 ./update.sh carries ALL missing registrations into a previously-deployed install (${set_s9_missing_before} -> 0) — AC-4 + AC-6 end-to-end" 1
else
  report "S-9 ./update.sh carries ALL missing registrations into a previously-deployed install" 0 \
    "still missing ${set_s9_missing_after}: $(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${SET_JSON}") | tr '\n' ' '); update exit ${set_s9_exit}"
fi
if grep -q '^Stop|' <<<"$(set_triples "${SET_JSON}")"; then
  report "S-9 the Stop event block reaches the install via ./update.sh" 1
else
  report "S-9 the Stop event block reaches the install via ./update.sh" 0
fi
if grep -q 'Phase 5d: settings.json content changed' <<<"${set_s9_out}"; then
  report "S-9 Phase 5d reports a real byte delta (the EX_NOCHANGE flag is keyed to content, not to 'the phase ran')" 1
else
  report "S-9 Phase 5d reports a real byte delta" 0 \
    "$(grep -m2 -E 'Phase 5d' <<<"${set_s9_out}" | tr '\n' '|')"
fi

# --- S-10 (AC-2, the discoverability half): the update PATH restores the Layer-2
#     overlay to a workspace that already exists. Shipping it only at fresh install
#     would leave every deployed workspace with no signposted home for operator
#     settings.
#
#     SCOPE, stated precisely because a mutation run proved the naive form
#     mislabelled: this arm asserts the OUTCOME (the overlay exists and is empty),
#     which is reachable from TWO scaffolds — update.sh Phase 2.5d and the
#     --refresh-settings flow. Removing Phase 2.5d alone therefore leaves this arm
#     green, so it must NOT be labelled the Phase-2.5d gate. S-10b is that gate, and
#     S-11 independently pins the phase's position. The redundancy is deliberate:
#     Phase 2.5d is what scaffolds the overlay on a workspace where Phase 5d does not
#     run at all (no deployed settings.json), so neither scaffold subsumes the other.
if [ -f "${SET_OVERLAY}" ] && [ "$(tr -d ' \n' < "${SET_OVERLAY}")" = "{}" ]; then
  report "S-10 the update path restores an EMPTY settings.local.json to an EXISTING workspace (outcome arm; two scaffolds reach it)" 1
else
  report "S-10 the update path restores an EMPTY settings.local.json to an EXISTING workspace" 0 \
    "present=$([ -f "${SET_OVERLAY}" ] && echo yes || echo no); body=$(tr -d ' \n' < "${SET_OVERLAY}" 2>/dev/null)"
fi

# --- S-10b: Phase 2.5d specifically RAN. This is the phase-scoped arm S-10 is not:
#     it goes red when the scaffold is dropped from the update sequence, which the
#     outcome arm above cannot detect. ---
if grep -q 'Phase 2.5d: operator settings-overlay scaffold' <<<"${set_s9_out}"; then
  report "S-10b Phase 2.5d ran in the update sequence (phase-scoped arm)" 1
else
  report "S-10b Phase 2.5d ran in the update sequence (phase-scoped arm)" 0 \
    "no 'Phase 2.5d' line in the update output — the scaffold phase is not wired"
fi

# --- S-11: phase ORDER. Scripts (5c) must land before the registrations that name
#     them (5d), and the overlay (2.5d) before the migration that targets it. The
#     assertion is on observed line order in one real run, not on source reading. ---
set_l25d=$(grep -m1 -n 'Phase 2.5d' <<<"${set_s9_out}" | cut -d: -f1)
set_l5c=$(grep -m1 -n 'Phase 5c' <<<"${set_s9_out}" | cut -d: -f1)
set_l5d=$(grep -m1 -n 'Phase 5d' <<<"${set_s9_out}" | cut -d: -f1)
if [ -n "${set_l25d}" ] && [ -n "${set_l5c}" ] && [ -n "${set_l5d}" ] \
   && [ "${set_l25d}" -lt "${set_l5c}" ] && [ "${set_l5c}" -lt "${set_l5d}" ]; then
  report "S-11 phase order holds in a real run: 2.5d (${set_l25d}) < 5c (${set_l5c}) < 5d (${set_l5d})" 1
else
  report "S-11 phase order holds in a real run: 2.5d < 5c < 5d" 0 \
    "2.5d=${set_l25d:-absent} 5c=${set_l5c:-absent} 5d=${set_l5d:-absent}"
fi

# --- S-12 (T-1): a second update with nothing to do must NOT flip the change flag
#     off Phase 5d. Keying that flag to "the phase ran" is precisely what made
#     EX_NOCHANGE unreachable once before. ---
set_s12_before=$(set_sha "${SET_JSON}")
set_s12_out=$(bash "${REPO_ROOT}/update.sh" \
  --config-root "${SET_CONFIG}" \
  --workspace-root "${SET_WS}" 2>&1)
set_s12_after=$(set_sha "${SET_JSON}")
if [ "${set_s12_before}" = "${set_s12_after}" ] \
   && grep -q 'Phase 5d: settings.json byte-identical' <<<"${set_s12_out}"; then
  report "S-12 a no-delta re-run leaves settings.json byte-identical and Phase 5d reports no change (EX_NOCHANGE stays reachable)" 1
else
  report "S-12 a no-delta re-run leaves settings.json byte-identical and Phase 5d reports no change" 0 \
    "hash_changed=$([ "${set_s12_before}" = "${set_s12_after}" ] && echo no || echo YES); $(grep -m1 -E 'Phase 5d' <<<"${set_s12_out}")"
fi

# --- S-13: THE REBOOTSTRAP PATH. A plain setup-workspace.sh re-run — no flags at
#     all — over a healthy workspace routes main() -> detect_state_and_route() ->
#     rebootstrap(), which re-renders the managed settings.json. The Stage-5 design
#     record (sub-task #4790) scopes the guard to "the new --refresh-settings flow
#     AND the existing fresh/rebootstrap flows", and this is the arm for the second
#     half. That scope is a Stage-5 decision, NOT an ADR clause — ADR-121 §Decision 4
#     is "Migration precedes regeneration; warning alone is not sufficient", which
#     governs the guard's ORDER, not the set of flows it covers. This arm conforms to
#     both records.
#
# THE DEFECT THIS MUST FAIL ON, stated concretely: rebootstrap() called
# substitute_templates -> substitute_template directly, overwriting the managed file
# with no classification. Measured on that build, all three operator shapes were
# dropped — not migrated, not backed up, zero WARN lines — while --refresh-settings
# migrated all three from the identical fixture. Suite S had NO rebootstrap arm, so
# nothing caught it. Remove settings_install_or_guarded_rerender's guarded branch and
# this arm goes red.
#
# A DEDICATED WORKSPACE, deliberately. S-1..S-12 drive ${SET_WS} through a long
# sequence of hand-written baselines and stripped registrations; routing a
# no-flag re-run through that state would make the fixture ambiguous. This is a
# clean install whose ONLY perturbation is the operator injection, so a red result
# has exactly one cause. Still under ${SBX}, so the R-8 invariant below covers it.
#
# ASSERTIONS ARE CONTENT, NOT LOG LINES (gate-efficacy Requirement (a)): the verdict
# is "the keys are in the overlay and gone from the managed file", which a
# warn-but-do-not-migrate build fails. The log grep is a conjunct, never the sole
# assertion — the same S-10 -> S-10b remedy applied to S-3 above.
printf '\nS-13: the rebootstrap path (a plain re-run) is guard-gated (ADR-121 D-4)\n'

REB_WS="${SBX}/reb-ws"
REB_CONFIG="${SBX}/reb-config"
REB_JSON="${REB_WS}/.claude/settings.json"
REB_OVERLAY="${REB_WS}/.claude/settings.local.json"
mkdir -p "${REB_WS}" "${REB_CONFIG}"
sed -e "s|^claude_workspace_root = .*|claude_workspace_root = \"${REB_WS}\"|" \
    -e "s|^operator_homedir_path = .*|operator_homedir_path = \"${SBX}/home\"|" \
    "${SBX}/config/operator.toml" > "${REB_CONFIG}/operator.toml"
chmod 600 "${REB_CONFIG}/operator.toml"

reb_install_log=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" --workspace-root "${REB_WS}" \
  --config-root "${REB_CONFIG}" --non-interactive 0<&- 2>&1)
reb_install_exit=$?

if [ "${reb_install_exit}" -eq 0 ] && [ -f "${REB_JSON}" ]; then
  report "S-13 precondition: fresh install deployed a managed settings.json (the guarded re-render must not break first install)" 1
else
  report "S-13 precondition: fresh install deployed a managed settings.json" 0 \
    "exit ${reb_install_exit}; $(printf '%s' "${reb_install_log}" | tail -3 | tr '\n' '|')"
fi

if [ ! -f "${REB_JSON}" ]; then
  report "S-13 rebootstrap arms (deployed settings.json present)" 0 "missing: ${REB_JSON}"
else

# Inject the same three operator shapes S-3 uses, into the MANAGED file.
python3 -c '
import json, sys
p = sys.argv[1]
doc = json.load(open(p))
doc["env"] = {"REBOOT_OPERATOR_KEY": "operator-value"}
doc["permissions"]["allow"].append("Bash(reboot-operator-tool *)")
doc["hooks"]["PreToolUse"].append({"matcher": "RebootMatcher",
    "hooks": [{"type": "command", "command": "/opt/reboot/operator-hook.sh"}]})
with open(p, "w") as f:
    json.dump(doc, f, indent=2); f.write("\n")
' "${REB_JSON}"

# PRECONDITION (the arm must not be vacuous): all three shapes ARE in the managed
# file, and NONE are in the overlay, before the re-run.
reb_before=0
for reb_key in REBOOT_OPERATOR_KEY 'reboot-operator-tool' 'operator-hook.sh'; do
  grep -q "${reb_key}" "${REB_JSON}" && reb_before=$((reb_before + 1))
done
reb_overlay_before=0
for reb_key in REBOOT_OPERATOR_KEY 'reboot-operator-tool' 'operator-hook.sh'; do
  grep -q "${reb_key}" "${REB_OVERLAY}" 2>/dev/null && reb_overlay_before=$((reb_overlay_before + 1))
done
if [ "${reb_before}" -eq 3 ] && [ "${reb_overlay_before}" -eq 0 ]; then
  report "S-13 precondition: 3 of 3 operator shapes present in the managed file, 0 in the overlay (assertion is not vacuous)" 1
else
  report "S-13 precondition: 3 of 3 operator shapes present in the managed file, 0 in the overlay" 0 \
    "managed=${reb_before} (expected 3); overlay=${reb_overlay_before} (expected 0)"
fi

# Confirm the route really is rebootstrap — otherwise a green result below could
# come from some other flow and the arm would be measuring the wrong subject.
reb_state_ok=$(jq -r '.verification_passed // false' "${REB_WS}/.claude/.workspace-setup.state" 2>/dev/null)

# THE RE-RUN. No flags: exactly what an operator types.
reb_log=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" --workspace-root "${REB_WS}" \
  --config-root "${REB_CONFIG}" --non-interactive 0<&- 2>&1)
reb_exit=$?

if [ "${reb_state_ok}" = "true" ] && grep -q 'RE-BOOTSTRAP flow' <<<"${reb_log}"; then
  report "S-13 the no-flag re-run really did route to rebootstrap (subject control)" 1
else
  report "S-13 the no-flag re-run really did route to rebootstrap (subject control)" 0 \
    "verification_passed=${reb_state_ok}; flow=$(grep -m1 -E '(FRESH-INSTALL|RE-BOOTSTRAP|REFRESH-[A-Z]+) flow' <<<"${reb_log}")"
fi

# THE HEADLINE ASSERTION — content, not a log line. All three shapes must be in the
# overlay after a plain re-run, exactly as they are after --refresh-settings.
reb_migrated=0
for reb_key in REBOOT_OPERATOR_KEY 'reboot-operator-tool' 'operator-hook.sh'; do
  grep -q "${reb_key}" "${REB_OVERLAY}" 2>/dev/null && reb_migrated=$((reb_migrated + 1))
done
if [ "${reb_exit}" -eq 0 ] && [ "${reb_migrated}" -eq 3 ]; then
  report "S-13 a plain re-run MIGRATES all 3 operator shapes to the overlay (was 0 of 3 — silently dropped — before the guard reached this path)" 1
else
  report "S-13 a plain re-run MIGRATES all 3 operator shapes to the overlay" 0 \
    "exit ${reb_exit}; migrated=${reb_migrated} of 3. 0 of 3 means the rebootstrap re-render is UNGUARDED again — operator keys are being destroyed, not preserved."
fi

# The other half of the contract: the managed file regenerates clean.
if grep -q 'REBOOT_OPERATOR_KEY' "${REB_JSON}"; then
  report "S-13 the managed file is regenerated clean after the re-run" 0 "operator key still present in ${REB_JSON}"
else
  report "S-13 the managed file is regenerated clean after the re-run" 1
fi

# Migration is not destruction: a pre-migration copy must exist.
if ls -d "${REB_WS}"/.backup-pre-update-* >/dev/null 2>&1; then
  report "S-13 a pre-migration backup of the managed file exists (migration is recoverable, not destructive)" 1
else
  report "S-13 a pre-migration backup of the managed file exists" 0 "no .backup-pre-update-* under ${REB_WS}"
fi

# The re-render must still deliver the platform registrations it exists to deliver.
reb_missing=$(comm -23 <(set_triples "${SET_TEMPLATE}") <(set_triples "${REB_JSON}") | grep -c . || true)
if [ "${reb_missing}" -eq 0 ]; then
  report "S-13 the full template registration set is present after the re-run (preservation did not cost the refresh)" 1
else
  report "S-13 the full template registration set is present after the re-run" 0 \
    "${reb_missing} registration(s) missing after rebootstrap"
fi

# S-13 probe validity: the shape-counting comparator used above must be provably
# able to return a non-3. A count whose control cannot move is a broken probe.
reb_control=0
for reb_key in REBOOT_ABSENT_SENTINEL_KEY 'reboot-absent-sentinel-tool' 'reboot-absent-sentinel.sh'; do
  grep -q "${reb_key}" "${REB_OVERLAY}" 2>/dev/null && reb_control=$((reb_control + 1))
done
if [ "${reb_control}" -eq 0 ] && [ "${reb_migrated}" -eq 3 ]; then
  report "S-13 the shape comparator discriminates (3 real shapes found / 0 sentinel shapes found) — the 3 above is a real 3" 1
else
  report "S-13 the shape comparator discriminates" 0 \
    "sentinel=${reb_control} (expected 0); real=${reb_migrated} (expected 3). Equal values mean a BROKEN PROBE and the S-13 counts are meaningless."
fi

# --- S-13d: the no-write arms must NOT re-anchor the baseline. ---
# settings_regenerate re-anchors both baselines on every arm that WROTE. The arms
# that wrote nothing (S-4 CONFLICT, SKIP-*) must leave the baselines as read from
# state. Re-anchoring SETTINGS_INSTALLED_SHA to a file the platform did NOT write is
# a delayed-fuse version of the very defect S-13 closes: the NEXT run would match
# that sha, classify the operator-edited file as an "untouched platform copy" (S-1),
# and regenerate over it with no migration at all. One run later, keys gone.
#
# Added because a mutation proved it uncovered: deleting the arm-scoping left the
# suite 112/0 green. This arm is what makes that mutation red.
#
# The fixture reuses the overlay the S-13 arms just populated: env.REBOOT_OPERATOR_KEY
# now lives there, so re-introducing the SAME key with a DIFFERENT value into the
# managed file is a genuine migration conflict -> CONFLICT -> S-4 -> write nothing.
python3 -c '
import json, sys
p = sys.argv[1]
doc = json.load(open(p))
doc["env"] = {"REBOOT_OPERATOR_KEY": "managed-file-DIFFERENT-value"}
with open(p, "w") as f:
    json.dump(doc, f, indent=2); f.write("\n")
' "${REB_JSON}"

reb_d_live_sha=$(set_sha "${REB_JSON}")
reb_d_state_before=$(jq -r '.settings_installed_sha // ""' "${REB_WS}/.claude/.workspace-setup.state" 2>/dev/null)
reb_d_log=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" --workspace-root "${REB_WS}" \
  --config-root "${REB_CONFIG}" --non-interactive 0<&- 2>&1)
reb_d_live_after=$(set_sha "${REB_JSON}")
reb_d_state_after=$(jq -r '.settings_installed_sha // ""' "${REB_WS}/.claude/.workspace-setup.state" 2>/dev/null)

# Precondition: the run really did hit a no-write arm. Without this the baseline
# assertion below could pass for the wrong reason (a normal write path re-anchoring
# to a file it legitimately wrote).
if grep -q 'S-4 settings refresh ABORTED' <<<"${reb_d_log}" \
   && [ "${reb_d_live_sha}" = "${reb_d_live_after}" ]; then
  report "S-13d precondition: the conflicting re-run hit a NO-WRITE arm (S-4) and left the managed file byte-identical" 1
else
  report "S-13d precondition: the conflicting re-run hit a NO-WRITE arm (S-4)" 0 \
    "managed_changed=$([ "${reb_d_live_sha}" = "${reb_d_live_after}" ] && echo no || echo YES); $(grep -m2 -E 'S-[0-5] ' <<<"${reb_d_log}" | tr '\n' '|')"
fi

# THE ASSERTION: the recorded anchor must NOT have become the sha of the
# operator-edited file the platform declined to overwrite.
if [ -n "${reb_d_state_after}" ] && [ "${reb_d_state_after}" != "${reb_d_live_sha}" ]; then
  report "S-13d a no-write arm does NOT re-anchor settings_installed_sha to the operator-edited file (next run still classifies structurally)" 1
else
  report "S-13d a no-write arm does NOT re-anchor settings_installed_sha to the operator-edited file" 0 \
    "state anchor after='${reb_d_state_after}' equals the operator-edited live sha='${reb_d_live_sha}'. The NEXT run would read this file as an untouched platform copy (S-1) and regenerate over it with NO migration — the silent drop, one run later. (anchor before='${reb_d_state_before}')"
fi

fi  # end S-13 target-present guard

fi  # end Suite S target-present guard

# --- Stage 6 (AC-b2): deployed-tree link integrity (primitive health + managed
#     surface). See LIMITATION in the header for why this is scoped. ---
printf '\nStage 6 (AC-b2): deployed-tree link integrity\n'
if [ -f "${DOC_LINKS}" ]; then
  if python3 "${DOC_LINKS}" --self-test >/dev/null 2>&1; then
    report "check-doc-links.py primitive healthy (--self-test)" 1
  else
    report "check-doc-links.py primitive healthy (--self-test)" 0
  fi
else
  report "check-doc-links.py present" 0 "missing: ${DOC_LINKS}"
fi

# The deployed MANAGED composition surface (the *.txt allowlists) carries no
# markdown link sequence by construction — assert none of the deployed managed
# allowlists contains a markdown inline link. This is the portion of "deployed-
# tree link integrity" that IS resolvable inside an isolated sandbox; the
# operator-workspace CLAUDE.md's environment-relative refs are out of scope here
# (covered by the repo's own link gates — see header LIMITATION + sibling issue).
managed_md_links=$(grep -rlE '\]\([^)]+\)' "${SBX}/ws/.claude"/*.txt 2>/dev/null | wc -l | tr -d ' ')
if [ "${managed_md_links}" = "0" ]; then
  report "deployed managed allowlists carry no markdown links (link-clean by construction)" 1
else
  report "deployed managed allowlists carry no markdown links (link-clean by construction)" 0 \
    "${managed_md_links} allowlist file(s) unexpectedly contain a markdown link"
fi

# --- Suite RC (#5739): PRE-EXISTING-INSTANCE reconcile ---
#
# THE GAP THIS CLOSES, STATED PRECISELY. Every other operator.toml arm in this file
# asserts over a FRESHLY GENERATED file — Suite P installs into an empty config root
# and grades what the generator wrote. That is exactly the arm that could not have
# caught the defect #5739 reports: [automation] shipped, every NEW install emitted
# it, every EXISTING instance kept the key set it was born with, and the install
# suite was green throughout because it never looked at an instance that predates
# the change. #5273 records the same observation from the coverage side. This suite
# is the missing population: a config that ALREADY EXISTS and is BEHIND.
#
# The fixture is deliberately a PRE-v4.23 key set with no [automation] at all — the
# literal shape of the instance in the card's Reproduction Steps.
#
# It is behind in BOTH of the two shapes a lagging instance can take, because AC-5
# asks for the mechanism demonstrated with a SECOND field and two copies of one shape
# would not be a demonstration:
#   (a) an absent SECTION            — [automation].automation_level (the #5739 shape)
#   (b) an absent KEY inside a section the instance ALREADY HAS
#                                    — [session_retro].min_tool_calls
# (b) is the shape AC-5 literally describes: a field added TOMORROW to a section that
# already ships. It is also declared `int` where automation_level is `string`, so it
# travels write_operator_toml's unquoted fmt_scalar branch — the branch a per-field
# propagation shim would be likeliest to get wrong. The seeded [session_retro] carries
# an operator-set `enabled = true` against a declared default of false, so the same
# arm shows the backfill did not trample the section it landed in.
printf '\nSuite RC (#5739): pre-existing-instance reconcile against the declared schema\n'

RC_CFG="${SBX}/rc-config"
RC_TOML="${RC_CFG}/operator.toml"
mkdir -p "${RC_CFG}" "${SBX}/rc-ws"

cat > "${RC_TOML}" <<TOML
# operator.toml — pmo-platform operator-instance configuration
[meta]
schema_version = 1
managed_by = "pmo-platform"

[identity]
operator_name = "Reconcile Operator"
operator_email = "rc@example.com"
operator_git_email = "rc-git@example.com"
operator_github = "rc-handle"
operator_phone = "555-0199"
operator_role_title = "Reconcile Role"
operator_organization = "Reconcile Org"

[paths]
claude_workspace_root = "${SBX}/rc-ws"
operator_homedir_path = "${HOME}"
cowork_install_path = "/tmp/rc-cowork"
pmo_platform_repo_name = "rc-fork-name"

[platform]
work_board = "github"
comms_platform = "teams"

[session_retro]
enabled = true
mode = "enforce"

[rc_operator_unknown]
kept_key = "kept-value"
TOML
chmod 600 "${RC_TOML}"

extract_kv "${RC_TOML}" > "${SBX}/rc-before.kv"
rc_before_n=$(wc -l < "${SBX}/rc-before.kv" | tr -d ' ')

# RC-0 (control arm, and it must come FIRST). The fixture must genuinely LACK a key
# the declaration marks delivered. If it does not, every assertion below is vacuous —
# a reconcile that had nothing to do would pass RC-1 trivially. A test whose subject
# is already in the target state is not a test.
rc_seeded_missing=$(grep -c '^automation_level' "${RC_TOML}" 2>/dev/null | tr -d ' ')
if [ "${rc_seeded_missing}" = "0" ] && [ "${rc_before_n}" -gt 0 ]; then
  report "RC-0 control: fixture is genuinely BEHIND (automation_level absent; ${rc_before_n} keys seeded)" 1
else
  report "RC-0 control: fixture is genuinely BEHIND (automation_level absent; ${rc_before_n} keys seeded)" 0 \
    "automation_level count ${rc_seeded_missing} (want 0), seeded keys ${rc_before_n} (want >0)"
fi

# RC-0b (the SECOND key's control arm — the premise RC-2b rests on). Both halves are
# asserted, not just the absence: the key must be absent AND its section must already
# be present. Absence alone is ambiguous — if [session_retro] were missing too this
# would silently be a second copy of RC-0's absent-section case, and RC-2b would grade
# the same code path twice while reporting a widened denominator. Proving the section
# is there is what makes it a different case.
rc_seeded_missing2=$(grep -c '^min_tool_calls' "${RC_TOML}" 2>/dev/null | tr -d ' ')
rc_seeded_section2=$(grep -Fxc '[session_retro]' "${RC_TOML}" 2>/dev/null | tr -d ' ')
if [ "${rc_seeded_missing2}" = "0" ] && [ "${rc_seeded_section2}" = "1" ]; then
  report "RC-0b control: fixture is behind on a SECOND key of a different shape ([session_retro].min_tool_calls absent from a section that IS present)" 1
else
  report "RC-0b control: fixture is behind on a SECOND key of a different shape ([session_retro].min_tool_calls absent from a section that IS present)" 0 \
    "min_tool_calls count ${rc_seeded_missing2} (want 0), [session_retro] header count ${rc_seeded_section2} (want 1)"
fi

# The reconcile itself: non-interactive, stdin CLOSED. On the current declaration no
# delivered key lacks a default, so this MUST exit 0 — it must neither hang nor
# invent a value (AC-4).
rc_log=$(GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${SBX}/rc-ws" \
  --config-root "${RC_CFG}" \
  --reconcile-config --non-interactive 0<&- 2>&1)
rc_exit=$?

if [ "${rc_exit}" -eq 0 ]; then
  report "RC-1 --reconcile-config exits 0 non-interactively with stdin closed (no hang, no invented value)" 1
else
  report "RC-1 --reconcile-config exits 0 non-interactively with stdin closed (no hang, no invented value)" 0 \
    "exit ${rc_exit}; $(printf '%s' "${rc_log}" | tail -4 | tr '\n' '|')"
fi

extract_kv "${RC_TOML}" > "${SBX}/rc-after.kv"

# RC-2 (AC-1): the missing delivered key is BACKFILLED, at column 0, exactly once.
rc_backfilled=$(grep -c '^automation_level' "${RC_TOML}" 2>/dev/null | tr -d ' ')
if [ "${rc_backfilled}" = "1" ]; then
  report "RC-2 a delivered key missing from a pre-existing instance is BACKFILLED (automation_level, column 0, exactly once)" 1
else
  report "RC-2 a delivered key missing from a pre-existing instance is BACKFILLED (automation_level, column 0, exactly once)" 0 \
    "automation_level resolved ${rc_backfilled} time(s), want exactly 1"
fi

# RC-2b (AC-5): the SAME reconcile backfills a SECOND declared key, and no per-field
# code was written for either — none exists to write. write_operator_toml's emit
# (docs/scripts/setup-workspace.sh) loops the declaration's sections and keys and names
# no key, no section and no default; check-operator-toml-schema.sh's C70a computes its
# delivered set the same way. Adding [session_retro].min_tool_calls to the covered set
# cost one JSON object in core/config/operator-toml-schema.json and zero lines of
# propagation code, which is the claim AC-5 makes and this arm is the evidence for.
#
# Three probes, one fact about one key, so they report together:
#   backfilled — it landed exactly once at column 0, as RC-2 requires of the first key;
#   typed      — it rendered UNQUOTED (`= 12`, not `= "12"`) per its declared int type.
#                A presence-only grep passes either way, so without this probe the
#                string-shaped half of the mechanism would be the only half graded;
#   kept       — the operator's own `enabled = true` in that section survived, against
#                a declared default of false. Landing a key into a live section must
#                not reset the section.
rc_backfilled2=$(grep -c '^min_tool_calls' "${RC_TOML}" 2>/dev/null | tr -d ' ')
rc_typed2=$(grep -Fxc 'min_tool_calls = 12' "${RC_TOML}" 2>/dev/null | tr -d ' ')
rc_kept2=$(grep -Fxc 'enabled = true' "${RC_TOML}" 2>/dev/null | tr -d ' ')
if [ "${rc_backfilled2}" = "1" ] && [ "${rc_typed2}" = "1" ] && [ "${rc_kept2}" = "1" ]; then
  report "RC-2b AC-5: a SECOND declared key is backfilled by the same declaration-driven emit ([session_retro].min_tool_calls, int, unquoted, into a live section whose operator value survives)" 1
else
  report "RC-2b AC-5: a SECOND declared key is backfilled by the same declaration-driven emit ([session_retro].min_tool_calls, int, unquoted, into a live section whose operator value survives)" 0 \
    "min_tool_calls at column 0 ${rc_backfilled2} (want 1), rendered unquoted as \`min_tool_calls = 12\` ${rc_typed2} (want 1), operator \`enabled = true\` survived ${rc_kept2} (want 1); got: $(grep -E '^(min_tool_calls|enabled)' "${RC_TOML}" | tr '\n' ';')"
fi

# RC-3 (AC-2): an operator-set value is PRESERVED, not reset to the declared default.
# pmo_platform_repo_name is seeded "rc-fork-name" against a declared default of
# "pmo-platform" — so a reset is unmistakable rather than inferred.
if grep -Fxq 'pmo_platform_repo_name = "rc-fork-name"' "${RC_TOML}"; then
  report "RC-3 an operator-set value survives the reconcile (declared default did NOT overwrite it)" 1
else
  report "RC-3 an operator-set value survives the reconcile (declared default did NOT overwrite it)" 0 \
    "expected the operator value to survive; got: $(grep '^pmo_platform_repo_name' "${RC_TOML}" | tr '\n' ';')"
fi

# RC-4 (the additive-only invariant): NOTHING is dropped — not a managed key, not an
# operator-added section. comm -23 = present before, absent after.
rc_dropped=$(comm -23 "${SBX}/rc-before.kv" "${SBX}/rc-after.kv")
if [ -z "${rc_dropped}" ] && [ "${rc_before_n}" -gt 0 ]; then
  report "RC-4 additive-only: zero keys dropped by the reconcile (denominator ${rc_before_n} section/key pairs)" 1
else
  report "RC-4 additive-only: zero keys dropped by the reconcile (denominator ${rc_before_n} section/key pairs)" 0 \
    "dropped: $(printf '%s' "${rc_dropped}" | tr '\n' ';')"
fi

# RC-5 (idempotence — feeds CIAC-3): a SECOND reconcile changes nothing at all. The
# generated-at stamp is the one legitimately-varying line, so it is normalised out;
# everything else must be byte-identical.
sed 's/^# Generated by .*/# Generated by <NORMALISED>/' "${RC_TOML}" > "${SBX}/rc-pass1.toml"
GIT_CONFIG_GLOBAL="${SBX}/gitcfg/ok" "${SETUP}" \
  --source-repo "${REPO_ROOT}" \
  --workspace-root "${SBX}/rc-ws" \
  --config-root "${RC_CFG}" \
  --reconcile-config --non-interactive 0<&- >/dev/null 2>&1
sed 's/^# Generated by .*/# Generated by <NORMALISED>/' "${RC_TOML}" > "${SBX}/rc-pass2.toml"
if diff -q "${SBX}/rc-pass1.toml" "${SBX}/rc-pass2.toml" >/dev/null 2>&1; then
  report "RC-5 idempotent: a second reconcile is a zero-byte change (CIAC-3 input)" 1
else
  report "RC-5 idempotent: a second reconcile is a zero-byte change (CIAC-3 input)" 0 \
    "$(diff "${SBX}/rc-pass1.toml" "${SBX}/rc-pass2.toml" | sed -n '1,8p' | tr '\n' ';')"
fi

# RC-6 (the check's own two arms, over instance state). The delta primitive must be
# SILENT on the now-current config, and must FIRE on a deliberately stale one. Both
# arms are required: a check that never fires and a check that always fires are
# indistinguishable from a single run.
RC_PROBE="${REPO_ROOT}/core/deploy/tools/check-operator-toml-schema.sh"
if [ -f "${RC_PROBE}" ]; then
  rc_probe_rc=0
  bash "${RC_PROBE}" --emit-delta --config-root "${RC_CFG}" >/dev/null 2>&1 || rc_probe_rc=$?
  mkdir -p "${SBX}/rc-stale"
  grep -v '^automation_level' "${RC_TOML}" > "${SBX}/rc-stale/operator.toml"
  rc_stale_rc=0
  bash "${RC_PROBE}" --emit-delta --config-root "${SBX}/rc-stale" >/dev/null 2>&1 || rc_stale_rc=$?
  if [ "${rc_probe_rc}" -eq 0 ] && [ "${rc_stale_rc}" -eq 1 ]; then
    report "RC-6 delta check: SILENT on the reconciled config (0) and FIRES on a stale one (1) — both arms" 1
  else
    report "RC-6 delta check: SILENT on the reconciled config (0) and FIRES on a stale one (1) — both arms" 0 \
      "reconciled arm exit ${rc_probe_rc} (want 0), stale arm exit ${rc_stale_rc} (want 1)"
  fi
else
  report "RC-6 delta check: primitive present" 0 "missing ${RC_PROBE}"
fi

# --- R-8c (probe validity): the R-8 classifier discriminates, on a fixture home
#     inside the sandbox (never the live one), on every run. R-8's verdict is only
#     as good as r8_classify. ---
printf '\nR-8c: the R-8 classifier discriminates (fixture home inside the sandbox)\n'
R8C_SKILLS="${SBX}/r8c-home/.claude/skills"
mkdir -p "${R8C_SKILLS}/probe"
printf 'x\n' > "${R8C_SKILLS}/probe/SKILL.md"
r8c_before=$(manifest_dir "${R8C_SKILLS}")
r8c_untouched=$(r8_classify "${r8c_before}" "$(manifest_dir "${R8C_SKILLS}")")
printf 'y\n' >> "${R8C_SKILLS}/probe/SKILL.md"
r8c_mutated=$(r8_classify "${r8c_before}" "$(manifest_dir "${R8C_SKILLS}")")
r8c_created=$(r8_classify "" "${r8c_before}")
r8c_absent=$(r8_classify "$(manifest_dir "${SBX}/r8c-absent")" "$(manifest_dir "${SBX}/r8c-absent")")
if [ "${r8c_untouched}" = "pass 1" ] && [ "${r8c_mutated%% *}" = "drift" ] \
   && [ "${r8c_created%% *}" = "drift" ] && [ "${r8c_absent}" = "empty" ]; then
  report "R-8c classifier discriminates: untouched=pass, mutated=drift, created=drift, absent=empty (SKIP, never PASS)" 1
else
  report "R-8c classifier discriminates" 0 \
    "untouched=[${r8c_untouched}] want 'pass 1'; mutated=[${r8c_mutated}] want drift; created=[${r8c_created}] want drift; absent=[${r8c_absent}] want empty — every R-8 verdict rests on this classifier"
fi

# --- R-8r (probe validity): R-8's SUBJECT, which is where the defect this proof
#     once carried lived. The resolver must ignore HOME — a resolver that fell back
#     to $HOME would empty the subject under the very override R-8 stands in for,
#     and R-8 would then SKIP where it should prove — and a caller-set subject must
#     win and be marked. Both run in subshells with HOME pointed at a sandbox
#     directory, so they grade the same way in every environment. Paths are
#     classified, never printed. ---
printf '\nR-8r: the R-8 subject resolver ignores HOME and marks a caller-set subject\n'
r8r_sbx_home="${SBX}/r8r-home"
r8r_fixture="${SBX}/r8r-fixture"
mkdir -p "${r8r_sbx_home}" "${r8r_fixture}"
r8r_sbx_phys=$(cd "${r8r_sbx_home}" && pwd -P)
r8r_default=$(unset PMO_REGRESSION_LIVE_HOME; HOME="${r8r_sbx_home}"; export HOME; r8_live_home)
r8r_default_src=$(unset PMO_REGRESSION_LIVE_HOME; HOME="${r8r_sbx_home}"; export HOME; r8_subject_source)
r8r_caller=$(PMO_REGRESSION_LIVE_HOME="${r8r_fixture}"; export PMO_REGRESSION_LIVE_HOME; HOME="${r8r_sbx_home}"; export HOME; r8_live_home)
r8r_caller_src=$(PMO_REGRESSION_LIVE_HOME="${r8r_fixture}"; export PMO_REGRESSION_LIVE_HOME; HOME="${r8r_sbx_home}"; export HOME; r8_subject_source)
r8r_default_kind="empty"
if [ -n "${r8r_default}" ]; then
  if [ "$(cd "${r8r_default}" 2>/dev/null && pwd -P)" = "${r8r_sbx_phys}" ]; then
    r8r_default_kind="the sandbox HOME"
  else
    r8r_default_kind="a home outside the sandbox"
  fi
fi
r8r_caller_kind="other"
[ "${r8r_caller}" = "${r8r_fixture}" ] && r8r_caller_kind="the fixture"
if [ "${r8r_default_kind}" = "a home outside the sandbox" ] && [ "${r8r_default_src}" = "account" ] \
   && [ "${r8r_caller_kind}" = "the fixture" ] && [ "${r8r_caller_src}" = "caller" ]; then
  report "R-8r subject resolver: with HOME at a sandbox and no caller subject it returns the account home, not the sandbox; a caller subject wins and is marked caller" 1
else
  report "R-8r subject resolver ignores HOME and marks a caller subject" 0 \
    "no caller subject: got ${r8r_default_kind} (source ${r8r_default_src}), want a home outside the sandbox (source account); caller subject: got ${r8r_caller_kind} (source ${r8r_caller_src}), want the fixture (source caller)"
fi

# The standing runner resolves the account home too — for its verdict stamp and
# for the subject it exports to members — so its copy of the expression must stay
# identical to r8_account_home's, or the arm above would grade only one of them.
R8_RUNNER="${SCRIPT_DIR}/run-install-regression.sh"
r8r_runner_copies=$(grep -c -F "python3 -c '${R8_ACCOUNT_HOME_PY}'" "${R8_RUNNER}" 2>/dev/null || true)
if [ "${r8r_runner_copies:-0}" -ge 1 ]; then
  report "R-8r the standing runner resolves the account home with this member's expression (byte-identical)" 1
else
  report "R-8r the standing runner resolves the account home with this member's expression (byte-identical)" 0 \
    "run-install-regression.sh carries ${r8r_runner_copies:-0} copies of the expression, so its stamp and exported subject can drift from R-8's resolver"
fi

# --- [install-base:*] (probe validity): the proof also watches the deploy step's other
#     target, the install base a deploy falls back to for the home it watches. Each arm
#     drives r8_capture and r8_prove on fixture homes, in a subshell, so this run's own
#     record and counters stay as they are. ---
printf '\n[install-base]: the live-install proof watches the install base too (fixture homes inside the sandbox)\n'
IB_SESSION_REL="skills-plugin/fixture-a/fixture-b/skills"
IB_DEFAULT_REL="Library/Application Support/Claude/local-agent-mode-sessions"
# ib_home <home> <base>: a home with one skill, and a base holding one session with one
# platform skill and one of the application's own.
ib_home() {
  mkdir -p "$1/.claude/skills/probe" "$2/${IB_SESSION_REL}/pmo-qa-auditor" "$2/${IB_SESSION_REL}/docx"
  printf 'x\n' > "$1/.claude/skills/probe/SKILL.md"
  printf 'x\n' > "$2/${IB_SESSION_REL}/pmo-qa-auditor/SKILL.md"
  printf 'x\n' > "$2/${IB_SESSION_REL}/docx/SKILL.md"
}
# ib_sees <home> <base> <which base>: "seen" when the proof passes the untouched base, then
# fails once a platform skill under it changes, and names that base and that file.
ib_sees() {
  local home="$1" skill="$2/${IB_SESSION_REL}/pmo-qa-auditor/SKILL.md" untouched changed
  untouched=$(r8_capture "${home}"; r8_prove "${home}" "")
  changed=$(r8_capture "${home}"; printf 'y\n' >> "${skill}"; r8_prove "${home}" "")
  if grep -q '^  PASS: R-8b ' <<<"${untouched}" && grep -q '^  FAIL: R-8b ' <<<"${changed}" \
     && grep -qF "$3: ${IB_SESSION_REL}/pmo-qa-auditor/SKILL.md" <<<"${changed}"; then
    printf 'seen\n'
  else
    printf 'not seen\n'
  fi
}

# The base at the application's default place, a base the home's own config names, and the
# default place of that same home: a new sandbox config names it, so it is watched as well.
ib_home "${SBX}/ib-default" "${SBX}/ib-default/${IB_DEFAULT_REL}"
ib_home "${SBX}/ib-named" "${SBX}/ib-named-base"
ib_home "${SBX}/ib-named" "${SBX}/ib-named/${IB_DEFAULT_REL}"
mkdir -p "${SBX}/ib-named/.config/pmo-platform"
printf '[paths]\ncowork_install_path = "%s"\n' "${SBX}/ib-named-base" \
  > "${SBX}/ib-named/.config/pmo-platform/operator.toml"
ib_default_verdict=$(ib_sees "${SBX}/ib-default" "${SBX}/ib-default/${IB_DEFAULT_REL}" "default place")
ib_named_verdict=$(ib_sees "${SBX}/ib-named" "${SBX}/ib-named-base" "config-named")
ib_beside_verdict=$(ib_sees "${SBX}/ib-named" "${SBX}/ib-named/${IB_DEFAULT_REL}" "default place")
if [ "${ib_default_verdict}" = "seen" ] && [ "${ib_named_verdict}" = "seen" ] \
   && [ "${ib_beside_verdict}" = "seen" ]; then
  report "[install-base:seen] the proof fails, and names the file, when a platform skill under the install base changes (default place and config-named)" 1
else
  report "[install-base:seen] the proof fails, and names the file, when a platform skill under the install base changes (default place and config-named)" 0 \
    "default place: ${ib_default_verdict}; named by the home's own config: ${ib_named_verdict}; default place beside a named base: ${ib_beside_verdict}"
fi

# What the application does by itself while a long run is going: it rewrites its own skill,
# saves session data and opens a new session. None of it is a write by this platform.
ib_home "${SBX}/ib-clean" "${SBX}/ib-clean/${IB_DEFAULT_REL}"
ib_clean=$(
  r8_capture "${SBX}/ib-clean"
  ib_clean_base="${SBX}/ib-clean/${IB_DEFAULT_REL}"
  printf 'y\n' >> "${ib_clean_base}/${IB_SESSION_REL}/docx/SKILL.md"
  printf 'y\n' > "${ib_clean_base}/session-data.json"
  mkdir -p "${ib_clean_base}/skills-plugin/fixture-c/fixture-d/skills/pmo-qa-auditor"
  printf 'y\n' > "${ib_clean_base}/skills-plugin/fixture-c/fixture-d/skills/pmo-qa-auditor/SKILL.md"
  r8_prove "${SBX}/ib-clean" ""
)
if grep -q '^  PASS: R-8b ' <<<"${ib_clean}" && ! grep -q '^  FAIL: ' <<<"${ib_clean}"; then
  report "[install-base:clean] the proof stays quiet when only the application itself writes under the install base" 1
else
  report "[install-base:clean] the proof stays quiet when only the application itself writes under the install base" 0 \
    "$(tr '\n' '|' <<<"${ib_clean}")"
fi

# A home with a live skills folder and no application: nothing to prove, and said so.
mkdir -p "${SBX}/ib-absent/.claude/skills/probe"
printf 'x\n' > "${SBX}/ib-absent/.claude/skills/probe/SKILL.md"
ib_absent=$(r8_capture "${SBX}/ib-absent"; r8_prove "${SBX}/ib-absent" "")
if grep -q '^  SKIP: R-8b ' <<<"${ib_absent}" && ! grep -q '^  PASS: R-8b ' <<<"${ib_absent}"; then
  report "[install-base:absent] with no install base the proof says SKIP with its reason, never PASS" 1
else
  report "[install-base:absent] with no install base the proof says SKIP with its reason, never PASS" 0 \
    "$(tr '\n' '|' <<<"${ib_absent}")"
fi

# --- [runner:own-roots]: the standing runner starts each member without the three root
#     variables its caller may have exported, so one that a shell keeps set reaches no member.
#     The arm runs a copy of the runner inside the sandbox whose list is one probe member,
#     which prints what it was given. The copy is written only with its list replaced, and no
#     real member lies beside it, so it can start nothing else. ---
printf '\n[runner:own-roots]: the standing runner starts its members without the root variables of its caller\n'
RO_ROOT="${SBX}/runner-own-roots"
RO_TESTS="${RO_ROOT}/core/deploy/tests"
RO_COPY="${RO_TESTS}/run-install-regression.sh"
RO_PROBE="test_own_roots_probe.sh"
mkdir -p "${RO_TESTS}"
cat > "${RO_TESTS}/${RO_PROBE}" <<'PROBE'
#!/usr/bin/env bash
printf 'own-roots: config=[%s] workspace=[%s] deploy=[%s]\n' "${PMO_PLATFORM_CONFIG_ROOT:-}" \
  "${PMO_PLATFORM_WORKSPACE_ROOT:-}" "${PMO_PLATFORM_DEPLOY_ROOT:-}"
printf 'test_own_roots_probe.sh: 1 passed, 0 failed\n'
PROBE
ro_lists=$(python3 - "${R8_RUNNER}" "${RO_COPY}" "${RO_PROBE}" <<'PY'
import re, sys
src = open(sys.argv[1], encoding="utf-8").read()
out, n = re.subn(r"(?ms)^REGRESSION_MEMBERS=\(\n.*?^\)$",
                 'REGRESSION_MEMBERS=(\n  "%s"\n)' % sys.argv[3], src, count=1)
if n == 1:
    open(sys.argv[2], "w", encoding="utf-8").write(out)
print(n)
PY
)
ro_seen=""
if [ "${ro_lists}" = "1" ] && [ -f "${RO_COPY}" ]; then
  ro_out=$(env -u GITHUB_ACTIONS -u PMO_REGRESSION_HOOK_FLOOR_ANNOTATE GITHUB_STEP_SUMMARY=/dev/null \
    PMO_REGRESSION_EMIT=0 PMO_REGRESSION_HOOK_FLOOR_RELIED_ON='own-roots fixture' \
    PMO_PLATFORM_CONFIG_ROOT="${RO_ROOT}/config" PMO_PLATFORM_WORKSPACE_ROOT="${RO_ROOT}/ws" \
    PMO_PLATFORM_DEPLOY_ROOT="${RO_ROOT}/deploy" bash "${RO_COPY}" </dev/null 2>&1); ro_rc=$?
  ro_seen=$(grep '^own-roots: ' <<<"${ro_out}")
  ro_detail="the probe member saw ${ro_seen#own-roots: }; want three empty values"
  [ -n "${ro_seen}" ] || ro_detail="the probe member never ran (the runner copy ended with exit ${ro_rc})"
else
  ro_detail="the runner's member list was not found, so no copy was written and nothing was run"
fi
if [ "${ro_seen}" = "own-roots: config=[] workspace=[] deploy=[]" ]; then
  report "[runner:own-roots] a member started by the standing runner gets none of the three root variables its caller exported" 1
else
  report "[runner:own-roots] a member started by the standing runner gets none of the three root variables its caller exported" 0 \
    "${ro_detail}"
fi

# --- Finish: the R-8 detective arm, the summary and the exit. Keep this the LAST
#     statement; add new suites ABOVE it so the R-8 window covers them. ---
r8_finish
