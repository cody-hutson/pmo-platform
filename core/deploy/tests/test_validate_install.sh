#!/usr/bin/env bash
# test_validate_install.sh — positive control for validate-install.sh check A9
#
# A9 (INSTALL-SKILL-ROSTER) asserts the `version:` frontmatter convention over
# the deployed skills mirror. That mirror is a SUPERSET of the platform roster,
# so the assertion is narrowed to skills the source tree declares at
#   <source-repo>/{core,operations,release}/skills/<name>/SKILL.md
# A narrowing predicate can fail in two directions, and this suite pins BOTH.
#
#   Arm 1 — SENSITIVITY. A genuine platform skill missing `version:` is still
#           caught, by name, after the narrowing. This is the per-skill loss
#           mode: the predicate silently excluding something it owns. If the
#           predicate is ever narrowed further — a module path that moves, a
#           glob typo, an over-eager exclusion — this arm goes red.
#
#   Arm 2 — SPECIFICITY. A deployed skill absent from the source tree is
#           reported INFO and excluded, never FAILed, and the exclusion is
#           visible in the output rather than silent. Also carries the
#           cascade limb: A9 must not be the reason Mode B is suppressed.
#
#   Arm 3 — HEALTHY BASELINE. A9 PASSes and its diagnostic states its own
#           denominator — platform count, non-platform count, oracle path.
#           A pass that reports the population it asserted over cannot
#           silently degrade into a zero-denominator pass.
#
#   Arm 4 — ANTI-VACUITY. The population-level loss mode, and the one the
#           card's acceptance criteria do not name. If the roster oracle
#           resolves to NOTHING, every deployed skill reads as non-platform,
#           the assertion runs over an empty set, and a wholly broken install
#           PASSes. Arm 4 repoints --source-repo at a tree with no skills and
#           requires FAIL-on-roster-resolution, never PASS.
#
# Arms 3 and 4 are a matched pair differing in EXACTLY ONE variable: arm 4's
# source tree is a copy of arm 3's with the skills directories removed, and
# the deployed mirror is byte-identical. That is what makes arm 4's FAIL
# attributable to the oracle and to nothing else. Without arm 4, arm 3's PASS
# and a total-oracle-failure PASS are indistinguishable — which is precisely
# the "silence indistinguishable from approval" inversion this suite exists to
# rule out.
#
# The T8024-V arms (after arm 6) are check A11's, INSTALL-LEAK-RISK-MODES: a leak-risk
# file or folder with any group or other permission bit FAILs it (V1, V4, V5, V6, V12),
# the same fixture at the policy PASSes (V2) and keeps every working-state near-miss
# untouched (V3), an owner-only deviation is an INFO beside a PASS (V11), and the check
# SKIPs only when neither library is in the source tree (V7a), FAILs when the resolver is
# there without the leak-risk library (V7b), and SKIPs honestly when no member is present
# (V8). It runs in both Mode A sub-modes (V9), and the emitted step count equals
# MODE_A_TOTAL (V10).
#
# The A6b arms (after the T8024-V arms) are check A6b's, INSTALL-HOOK-WIRING-REHOME: in the
# user-scope hook list only the platform's entries are graded. An operator's hook is counted
# and left alone, and so is an entry of another workspace whose folder is there or only out of
# reach. A broken platform entry and one of a workspace that moved FAIL, and a list that
# nothing can judge is SKIPped. The last one holds the rule itself to one text in the two scripts that carry it.
#
# HARD SANDBOX. Every arm runs under its own mktemp root with
# PMO_PLATFORM_DEPLOY_ROOT, HOME, --source-repo, --workspace-root and
# --validation-dir all redirected into it. The operator's live ~/.claude/skills
# is never read and never written.
#
# Run from anywhere (resolves repo root from its own location):
#   bash core/deploy/tests/test_validate_install.sh
#
# Portable (bash 3.2; Darwin + Linux). Returns non-zero on any failure.

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"
VALIDATE="${REPO_ROOT}/docs/scripts/validate-install.sh"
# The four path overrides the instance resolver and A11 honour. Unset once, here, so no
# arm reads a leak-risk path outside its sandbox.
unset PMO_INSTANCE_PATH PMO_LOCALIZED_NEEDLES PMO_PEOPLE_ROSTER PMO_PROJECT_KEYS

PASS=0
FAIL=0
FIXTURES=()          # every mktemp dir created; cleaned on EXIT

OUT=""               # last validate-install stdout+stderr capture
RC=0                 # last validate-install exit code

cleanup() {
  local d
  for d in "${FIXTURES[@]:-}"; do
    [ -n "${d}" ] && [ -d "${d}" ] && chmod -R u+rwx "${d}" 2>/dev/null
    [ -n "${d}" ] && [ -d "${d}" ] && rm -rf "${d}"
  done
  return 0
}
trap cleanup EXIT

report() {
  local name="$1" ok="$2" detail="${3:-}"
  if [ "${ok}" = "1" ]; then
    printf '  PASS: %s\n' "${name}"; PASS=$((PASS + 1))
  else
    printf '  FAIL: %s\n' "${name}"; [ -n "${detail}" ] && printf '        %s\n' "${detail}"
    FAIL=$((FAIL + 1))
  fi
}

# All three helpers below feed the haystack to grep through a HERE-STRING, never
# through a pipe, and the choice is load-bearing rather than stylistic.
#
# `grep -q` stops reading at its first match. Piped (`printf … | grep -q …`) that
# makes grep a short-circuiting reader: it closes the pipe while printf may still
# have output to push, printf's next write fails on the broken pipe, and under the
# `pipefail` this suite sets (line 51) printf's non-zero status becomes the
# PIPELINE's. The predicate then reads the opposite of the truth — a SUCCESSFUL
# match reports failure. It is a size-dependent latch, not a constant one: it can
# only fire once the haystack exceeds the pipe capacity, so a suite whose fixtures
# stay under it passes for years and then inverts the first time an arm's output
# grows. Where SIGPIPE is fatal it surfaces as 141; where the shell inherited it
# as SIG_IGN — what a GitHub-hosted runner hands a workflow step — it surfaces as
# a bare 1, indistinguishable from grep legitimately finding nothing.
#
# assert_absent is where that would do real damage, and it is worth naming because
# the damage is silent. Its arms are `match -> FAIL / no-match -> PASS`; an
# inverted status sends a genuine match down the no-match arm, so it would report
# PASS while the forbidden pattern sat in the output. That is a vacuous assertion
# inside the four-arm anti-vacuity control this suite exists to be.
#
# A here-string has no writer to signal. grep's own exit status IS the predicate,
# at every haystack size. `<<<"$1"` also reproduces `printf '%s\n'` exactly — it
# appends the same single trailing newline — so the substitution changes the
# failure mode and nothing else.

# assert_line HAYSTACK REGEX NAME — pass when REGEX is present.
assert_line() {
  if grep -qE -- "$2" <<<"$1"; then report "$3" 1; else report "$3" 0 "expected /$2/ in output"; fi
}
# assert_absent HAYSTACK REGEX NAME — pass when REGEX is absent.
assert_absent() {
  if grep -qE -- "$2" <<<"$1"; then report "$3" 0 "unexpected /$2/ in output"; else report "$3" 1; fi
}
# assert_contains HAYSTACK LITERAL NAME — fixed-string form, for asserting on
# sandbox paths whose '.' and '/' would otherwise be read as regex.
assert_contains() {
  if grep -qF -- "$2" <<<"$1"; then report "$3" 1; else report "$3" 0 "expected literal '$2' in output"; fi
}
# assert_eq GOT WANT NAME
assert_eq() {
  if [ "$1" = "$2" ]; then report "$3" 1; else report "$3" 0 "got '$1' want '$2'"; fi
}

# new_fixture / new_arm return through a GLOBAL rather than stdout, deliberately.
# The sibling suites spell this `SBX="$(new_fixture)"`, but a command
# substitution runs in a subshell, so the `FIXTURES+=` inside it is discarded
# and the EXIT trap never learns about the directory — every run leaks its
# sandboxes. These arms each build a skills mirror, so that leak is not
# theoretical. Assigning a global keeps the registration in the parent shell.
#
# The physical-path resolution is also load-bearing: on Darwin mktemp hands back
# a /var/... path whose realpath is /private/var/..., and validate-install.sh
# compares the validation dir against a `pwd`-resolved workspace root. Without
# it the comparison mismatches and every run emits a spurious out-of-workspace
# warning.
NEW_FIXTURE=""
new_fixture() {
  local d; d="$(mktemp -d -t validate-install-fix.XXXXXX)"
  d="$(cd "${d}" && pwd -P)"
  FIXTURES+=("${d}")
  NEW_FIXTURE="${d}"
}

# --- Fixture construction -------------------------------------------------- #
#
# A9 is the subject, but validate-install.sh runs every Mode A check and
# gates Mode B on Mode A's aggregate verdict. So the fixture is built HEALTHY
# across every other check. Two reasons, both load-bearing:
#   1. Each arm's A9 verdict is then attributable to the A9 variation alone.
#   2. Arm 2's cascade limb needs a run where Mode B is actually reached, which
#      is only observable when nothing else in Mode A fails.
#
# The A8 deploy-check stub is a fixture, not a shortcut: A8's contract is that
# `deploy.sh --check --warn` exits 0, and a stub satisfies it hermetically
# without invoking the real 11k-line deploy script from inside a unit test.

# write_skill <path-to-SKILL.md> <name> <with-version:0|1>
write_skill() {
  local md="$1" name="$2" with_version="$3"
  mkdir -p "$(dirname "${md}")"
  if [ "${with_version}" = "1" ]; then
    printf -- '---\nname: %s\nversion: v1.00\ndescription: fixture skill\n---\nbody\n' "${name}" > "${md}"
  else
    printf -- '---\nname: %s\ndescription: fixture skill\n---\nbody\n' "${name}" > "${md}"
  fi
}

# build_source_repo <src> — a minimal but structurally valid pmo-platform clone.
build_source_repo() {
  local src="$1"

  # A7 — core/ with at least one subdirectory.
  # A9 roster oracle — the source-tree skill declarations.
  write_skill "${src}/core/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 1

  # prompt-builder is DEMO_SKILL: its presence in the source tree lets Mode B's
  # B1 prereq check pass, which is what makes the arm-2 cascade limb meaningful.
  # It is deliberately NOT deployed into the mirror — the source roster
  # legitimately carries skills that are not deployed, and A9's predicate must
  # be an intersection filter rather than a completeness assertion. An oracle
  # that also asserted "every roster member is deployed" would fail this
  # healthy fixture, so this omission is itself an assertion.
  write_skill "${src}/core/skills/prompt-builder/SKILL.md" "prompt-builder" 1

  # A8 — deploy.sh present, executable, exits 0 under --check --warn.
  mkdir -p "${src}/core/deploy"
  printf '#!/usr/bin/env bash\nexit 0\n' > "${src}/core/deploy/deploy.sh"
  chmod +x "${src}/core/deploy/deploy.sh"

  # A3b — composition-surface manifest. One hook-tier row; the installed target
  # is seeded by build_workspace below.
  printf '#!/usr/bin/env bash\nCOMPOSITION_SURFACE_FILES=(\n  "core/config/fixture-surface.txt|hook|raw"\n)\n' \
    > "${src}/core/deploy/composition-surface-manifest.sh"

  # A6 registration parity is deliberately left un-exercised: with no
  # core/settings.json.template in the fixture, A6 reports parity SKIPPED and
  # still PASSes. settings.json wiring is test_install_end_to_end.sh's subject,
  # not this suite's.
}

# build_workspace <ws> — a healthy deployed workspace layout.
build_workspace() {
  local ws="$1" d
  # The required set is DERIVED from check_a2_workspace_layout's own declaration, not
  # re-typed here. It used to be a hand-copied mirror, and that mirror is exactly what
  # drifted: when the validator gained the operations-tier members, this builder kept
  # producing a pre-widening workspace, so every "healthy run exits 0" arm went red for
  # a reason that had nothing to do with what those arms test — and one of them
  # suppressed Mode B, taking two further arms down with it. A fixture that disagrees
  # with the implementation reports on itself, not on the product.
  #
  # personal/ is NOT a member and never re-enters through this parse: the installer
  # stopped creating it when the operator-instance family became a workspace-root
  # sibling, and the declaration it is read from does not list it.
  #
  # THE TRADEOFF, STATED RATHER THAN GLOSSED. Deriving makes A2's healthy-baseline arm
  # true BY CONSTRUCTION here — this fixture can no longer catch an A2 membership bug.
  # That is deliberate and it costs nothing, because A2's load-bearing coverage is not
  # here: test_install_end_to_end.sh brackets it against a REAL install — PASS, remove a
  # required directory, FAIL, restore, PASS. A baseline whose job is to make the OTHER
  # arms attributable should be healthy by construction; the arm that must be able to
  # fail lives where a real installer produced the layout.
  local a2_dirs
  a2_dirs="$(grep -E '^[[:space:]]*(local[[:space:]]+)?required_dirs=' "${VALIDATE}" \
    | sed -e 's/^[^=]*="//' -e 's/".*$//' -e 's/\${required_dirs}//' \
    | tr '\n' ' ')"
  # A parse that silently yields nothing would build an empty workspace and hand every
  # arm below a fixture that proves nothing. Fail loudly instead, and pin a member that
  # has been in the set since before this check existed so the guard cannot be satisfied
  # by a partial extraction.
  case " ${a2_dirs} " in
    *" .claude "*) : ;;
    *)
      printf 'FIXTURE ERROR: could not derive A2 required dirs from %s (got: %s)\n' \
        "${VALIDATE}" "${a2_dirs}" >&2
      exit 1
      ;;
  esac
  for d in ${a2_dirs}; do
    mkdir -p "${ws}/${d}"
  done

  # A3 — at least 8 top-level *.sh hook entrypoints, all +x. One co-deployed
  # sourced library at mode 644 is included on purpose: a healthy install ships
  # sourced libs non-executable, and seeding one here keeps the entrypoint /
  # sourced-lib discriminator exercised rather than merely present.
  mkdir -p "${ws}/.claude/hooks"
  local i
  for i in 1 2 3 4 5 6 7 8; do
    printf '#!/usr/bin/env bash\ntrue\n' > "${ws}/.claude/hooks/block-fixture-${i}.sh"
    chmod +x "${ws}/.claude/hooks/block-fixture-${i}.sh"
  done
  printf '#!/usr/bin/env bash\n# sourced primitive; never invoked directly\n' \
    > "${ws}/.claude/hooks/lib-fixture-resolver.sh"
  chmod 644 "${ws}/.claude/hooks/lib-fixture-resolver.sh"

  # A3c — one entrypoint DECLARES a hooks/lib/ dependency, and the library is seeded beside
  # it. A3c derives its requirement from the deployed hooks, so without a declared dependency
  # it derives an empty set and SKIPs: the healthy fixture would never exercise its PASS path
  # and arm 6 would have no baseline to break. Same reasoning as the A5b anchor above — seed
  # the healthy state deliberately. The library lives one directory down, so it is invisible
  # to A3's maxdepth-1 entrypoint glob and cannot perturb A3's verdict.
  mkdir -p "${ws}/.claude/hooks/lib"
  printf '%s\n' '#!/usr/bin/env bash' \
                'readonly FIXTURE_DEP_LIB="${HOOK_DIR}/lib/fixture-dep.sh"' \
                'true' > "${ws}/.claude/hooks/block-fixture-1.sh"
  chmod +x "${ws}/.claude/hooks/block-fixture-1.sh"
  printf '#!/usr/bin/env bash\n# fixture shared library; sourced, never invoked\n' \
    > "${ws}/.claude/hooks/lib/fixture-dep.sh"
  chmod 644 "${ws}/.claude/hooks/lib/fixture-dep.sh"

  # A3b — the hook-tier target the fixture manifest declares.
  printf 'fixture composition surface\n' > "${ws}/.claude/fixture-surface.txt"

  # A4 — state marker.
  printf '{"schema_version":"1.0","setup_completed_at":"2026-01-01T00:00Z"}\n' \
    > "${ws}/.claude/.workspace-setup.state"

  # A5 — CLAUDE.md, >= 500 bytes, no unresolved [OPERATOR_*]/[CLAUDE_*] tokens.
  {
    printf '# Fixture CLAUDE.md\n\n'
    for i in 1 2 3 4 5 6 7 8 9 10; do
      printf 'Fixture workspace context line %d. This file exists so check A5 has a\n' "${i}"
      printf 'CLAUDE.md of realistic size with no unresolved operator tokens in it.\n'
    done
  } > "${ws}/CLAUDE.md"

  # A5b — the operations context anchor. This fixture's minimal source repo ships
  # no lib-instance-path.sh, so A5b currently SKIPs (it will not guess where the
  # anchor lives). The anchor is seeded anyway, deliberately: the fixture's
  # contract is a workspace that is HEALTHY on every check but A9, and the moment
  # the resolver appears in build_source_repo for some other check, an unseeded
  # anchor would FAIL A5b and — through the Mode-A -> Mode-B gate — silently
  # break arm 2's cascade limb rather than the check it belongs to.
  #
  # Deliberately NOT adding lib-instance-path.sh to build_source_repo here: that
  # would activate A2's ambient-directory limb, which this workspace does not
  # provision, turning A2 red for an unrelated reason.
  mkdir -p "${ws}/projects"
  {
    printf '# Fixture operations context anchor\n\n'
    for i in 1 2 3 4; do
      printf 'Pointer line %d. This file exists so check A5b has an anchor of\n' "${i}"
      printf 'realistic size with no unresolved operator tokens in it.\n'
    done
  } > "${ws}/projects/CLAUDE.md"

  # A6 — settings.json, valid JSON, no unresolved tokens.
  printf '{"hooks":{}}\n' > "${ws}/.claude/settings.json"

  # Pre-create the validation-dir parent so the subject's inside-the-workspace
  # prefix check resolves cleanly and emits no out-of-bounds warning.
  mkdir -p "${ws}/.workspace-validation"
}

# build_home <sbx> — operator-scope state: operator.toml (A10) + skills mirror.
build_home() {
  local sbx="$1"
  mkdir -p "${sbx}/.config/pmo-platform" "${sbx}/.claude/skills"
  printf '[meta]\nschema_version = 1\nmanaged_by = "pmo-platform"\n\n[identity]\noperator_name = "Fixture Operator"\n' \
    > "${sbx}/.config/pmo-platform/operator.toml"
}

# _run <sbx> <src> <mode> -> sets OUT, RC
#
# PMO_USER_SETTINGS_FILE points at a path that does not exist so A6b reports
# "not re-homed" and PASSes without reading the operator's real user-scope
# settings file. An arm that needs one sets A6B_USER_SETTINGS to a file in its
# own sandbox. HOME is redirected so A10 reads the fixture operator.toml.
_run() {
  local sbx="$1" src="$2" mode="$3"
  OUT="$(HOME="${sbx}" \
         PMO_PLATFORM_DEPLOY_ROOT="${sbx}" \
         PMO_USER_SETTINGS_FILE="${A6B_USER_SETTINGS:-${sbx}/no-such-user-settings.json}" \
         bash "${VALIDATE}" \
           --mode "${mode}" \
           --source-repo "${src}" \
           --workspace-root "${sbx}/Claude" \
           --validation-dir "${sbx}/Claude/.workspace-validation/run" 2>&1)"
  RC=$?
}

# new_arm -> sets NEW_ARM to a fresh, fully-healthy sandbox root. The caller
# then varies only the deployed mirror and/or which tree --source-repo names.
NEW_ARM=""
new_arm() {
  new_fixture
  local sbx="${NEW_FIXTURE}"
  build_source_repo "${sbx}/src"
  build_workspace "${sbx}/Claude"
  build_home "${sbx}"
  NEW_ARM="${sbx}"
}

# --- Preflight ------------------------------------------------------------- #
if [ ! -f "${VALIDATE}" ]; then
  printf 'FAIL: validate-install.sh not found at %s\n' "${VALIDATE}"
  printf 'test_validate_install.sh: 0 passed, 1 failed\n'
  exit 1
fi
# The subject hard-exits 69 without jq, so an environment lacking it cannot
# exercise A9 at all. Reported as a FAILURE rather than a skip on purpose: a
# suite whose absent-dependency path returns success is the exact vacuity this
# suite exists to rule out. CI guarantees jq before invoking the runner.
if ! command -v jq > /dev/null 2>&1; then
  printf 'FAIL: jq is required by validate-install.sh (it exits 69 without it); cannot exercise A9\n'
  printf 'test_validate_install.sh: 0 passed, 1 failed\n'
  exit 1
fi
# The subject is Darwin-gated by design; the opt-in bypass is what CI and the
# cross-platform matrix use, so the suite sets it rather than skipping on Linux.
export PMO_ALLOW_NON_DARWIN=1

# =========================================================================== #
# Arm 1 — SENSITIVITY: a genuine platform skill missing version: is caught     #
# =========================================================================== #
printf '\nArm 1. Sensitivity — platform skill missing version: is still caught by name\n'
new_arm; SBX="${NEW_ARM}"
write_skill "${SBX}/.claude/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 0
_run "${SBX}" "${SBX}/src" "install"

assert_line "${OUT}" '^\[A9\] FAIL'            "arm1: A9 FAILs on a platform skill missing version:"
assert_line "${OUT}" 'demo-platform-skill'     "arm1: the diagnostic names the offending skill"
assert_line "${OUT}" 'missing version field'   "arm1: the diagnostic names the missing field"
assert_line "${OUT}" 'deploy\.sh --deploy'     "arm1: the remediation hint is emitted (and is runnable — the subject is a roster member)"
assert_absent "${OUT}" '^\[A9\] PASS'          "arm1: A9 does not also PASS"
assert_eq "${RC}" "1"                          "arm1: run exits 1"

# =========================================================================== #
# Arm 2 — SPECIFICITY: a non-platform skill is INFO-reported, never FAILed     #
# =========================================================================== #
printf '\nArm 2. Specificity — non-platform skill excluded and reported, not failed\n'
new_arm; SBX="${NEW_ARM}"
write_skill "${SBX}/.claude/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 0
# Deployed but absent from the fixture source tree — the operator-authored case.
write_skill "${SBX}/.claude/skills/demo-personal-skill/SKILL.md" "demo-personal-skill" 0
_run "${SBX}" "${SBX}/src" "install"

assert_line "${OUT}" '^\[A9\] INFO'                     "arm2: the exclusion is reported as INFO"
assert_line "${OUT}" '^\[A9\] INFO.*demo-personal-skill' "arm2: the INFO record names the excluded skill"
assert_absent "${OUT}" '^\[A9\] FAIL.*demo-personal-skill' "arm2: the FAIL does not name the non-platform skill"
# The FAIL that IS present is arm 1's, still firing with the personal skill in
# the mirror — proving the exclusion narrowed the population without disarming
# the assertion over what remains.
assert_line "${OUT}" '^\[A9\] FAIL.*demo-platform-skill' "arm2: the platform skill is still caught alongside the exclusion"
assert_line "${OUT}" '1 of 1 platform skill'             "arm2: the FAIL diagnostic states its denominator"
assert_line "${OUT}" '1 non-platform excluded'           "arm2: the FAIL diagnostic reports the exclusion count"

# Arm 2b — the cascade limb. With every platform skill healthy, A9 must not be
# the reason Mode B is suppressed. This is the defect the card was filed on:
# two unownable skills suppressing all four first-task validations.
printf '\nArm 2b. Cascade — a non-platform skill no longer suppresses Mode B\n'
new_arm; SBX="${NEW_ARM}"
write_skill "${SBX}/.claude/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 1
write_skill "${SBX}/.claude/skills/demo-personal-skill/SKILL.md" "demo-personal-skill" 0
_run "${SBX}" "${SBX}/src" "all"

assert_line "${OUT}" '^\[A9\] PASS'                   "arm2b: A9 PASSes with a healthy roster + an excluded personal skill"
assert_line "${OUT}" '^\[A9\] INFO.*demo-personal-skill' "arm2b: the exclusion is still reported on the PASS path"
assert_absent "${OUT}" 'Mode A FAIL prevented Mode B' "arm2b: Mode B is reached — no Mode-A suppression"
assert_line "${OUT}" '^\[B1\] PASS'                   "arm2b: Mode B actually produces a finding"
# The failing-steps roll-up is the machine-checkable form of "A9 is not the
# suppressor": if A9 had failed, its check id would appear in that block.
assert_absent "${OUT}" '^  - \[A9\] INSTALL-SKILL-ROSTER' "arm2b: A9 contributes nothing to the failing-steps roll-up"

# =========================================================================== #
# Arm 3 — HEALTHY BASELINE: PASS that states its own denominator               #
# =========================================================================== #
# Arms 3 and 4 run in the SAME sandbox against the SAME deployed mirror. The
# only thing that changes between them is which tree --source-repo points at.
# That is what makes arm 4's FAIL attributable to the oracle and nothing else.
printf '\nArm 3. Healthy baseline — A9 PASSes and states its denominator\n'
new_arm; SBX="${NEW_ARM}"
write_skill "${SBX}/.claude/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 1
write_skill "${SBX}/.claude/skills/demo-personal-skill/SKILL.md" "demo-personal-skill" 1
_run "${SBX}" "${SBX}/src" "install"

assert_line "${OUT}" '^\[A9\] PASS'                   "arm3: A9 PASSes on a healthy mirror"
assert_line "${OUT}" '1 platform skill'               "arm3: PASS states the platform count it asserted over"
assert_line "${OUT}" '1 non-platform excluded'        "arm3: PASS states the excluded count"
assert_contains "${OUT}" "roster oracle ${SBX}/src"   "arm3: PASS names the oracle it derived the population from"
assert_absent "${OUT}" '^\[A9\] FAIL'                 "arm3: A9 does not FAIL on a healthy mirror"
assert_eq "${RC}" "0"                                 "arm3: healthy run exits 0 (whole fixture is genuinely healthy)"
# A healthy baseline is arm 4's control, so a broken baseline must be legible
# rather than merely red — dump the roll-up so Stage 7 can see which check drifted.
if [ "${RC}" != "0" ]; then
  printf '        --- arm3 diagnostic: failing steps ---\n'
  printf '%s\n' "${OUT}" | grep -E '^\[[AB][0-9b]*\] (FAIL|SKIP)' | sed 's/^/        /'
fi

# =========================================================================== #
# Arm 4 — ANTI-VACUITY: an unresolvable roster FAILs, it does not PASS         #
# =========================================================================== #
#
# Same sandbox, same mirror, same everything — except the source tree has no
# skill declarations. Arm 3 is arm 4's control: a green arm 3 followed by a red
# arm 4 proves the FAIL came from roster resolution. Without this arm, arm 3's
# PASS and a total-oracle-failure PASS are indistinguishable.
printf '\nArm 4. Anti-vacuity — an unresolvable roster FAILs rather than passing vacuously\n'
cp -R "${SBX}/src" "${SBX}/src-noskills"
rm -rf "${SBX}/src-noskills/core/skills"
_run "${SBX}" "${SBX}/src-noskills" "install"

assert_line "${OUT}" '^\[A9\] FAIL'                       "arm4: A9 FAILs when the roster oracle resolves to nothing"
assert_absent "${OUT}" '^\[A9\] PASS'                     "arm4: A9 does NOT pass vacuously over an empty population"
assert_line "${OUT}" '^\[A9\] FAIL.*roster'               "arm4: the FAIL is attributed to roster resolution"
assert_line "${OUT}" '0 recognized'                       "arm4: the diagnostic states that nothing resolved"
assert_absent "${OUT}" '^\[A9\] FAIL.*missing version'    "arm4: the FAIL is NOT misattributed to skill health"
assert_line "${OUT}" 'complete pmo-platform clone'        "arm4: the hint points at the source repo, not at the skills"

# =========================================================================== #
# Arm 5 — A5b operations-anchor check: BOTH arms, present and absent           #
# =========================================================================== #
#
# A check that has never been observed FAILING is not known to fail. A5b's whole
# reason for existing is to report non-green when the operations anchor is
# absent, so the absent arm is the one that proves the check rather than the
# present one.
#
# This arm needs the real instance-path resolver in the source tree, because A5b
# resolves the anchor's location rather than guessing it — and with the resolver
# present, A2's ambient-directory limb activates too, so the three ambient dirs
# are provisioned here to keep A2's verdict attributable to A2.
printf '\nArm 5. A5b operations anchor — present PASSes, absent FAILs (both arms)\n'
new_arm; SBX="${NEW_ARM}"
write_skill "${SBX}/.claude/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 1
mkdir -p "${SBX}/src/core/deploy"
cp "${REPO_ROOT}/core/deploy/lib-instance-path.sh" "${SBX}/src/core/deploy/lib-instance-path.sh"
# The leak-risk library ships beside the resolver in a real checkout. A11 FAILs a source
# tree that carries the resolver without it, so the copy keeps this arm's healthy
# baseline healthy; with no leak-risk member seeded, A11 SKIPs here.
cp "${REPO_ROOT}/core/deploy/lib-leak-risk-modes.sh" "${SBX}/src/core/deploy/lib-leak-risk-modes.sh" 2>/dev/null
mkdir -p "${SBX}/Claude/pmo-instance/inbox" \
         "${SBX}/Claude/pmo-instance/ambient-intake" \
         "${SBX}/Claude/pmo-instance/external-sync"

# Precondition, asserted BEFORE any A5b verdict is read: the resolver really did
# load, so A5b is exercising its real path and not silently taking the
# resolver-unavailable SKIP. Without this, both arms below could be reporting on
# a check that never ran.
_run "${SBX}" "${SBX}/src" "install"
assert_absent "${OUT}" '^\[A5b\] SKIP'  "arm5 precondition: A5b is NOT taking the resolver-unavailable SKIP (the check actually ran)"
assert_line   "${OUT}" '^\[A5b\] PASS'  "arm5: A5b PASSes when the anchor is present"
assert_line   "${OUT}" '^\[A5b\] PASS.*projects/CLAUDE\.md' "arm5: the PASS names the resolved anchor path"
assert_eq     "${RC}" "0"               "arm5: healthy run with the anchor present exits 0"

# The absent arm — the one AC-6 is actually about.
rm -f "${SBX}/Claude/projects/CLAUDE.md"
_run "${SBX}" "${SBX}/src" "install"
assert_line   "${OUT}" '^\[A5b\] FAIL'   "arm5b: A5b FAILs when the anchor is absent"
assert_absent "${OUT}" '^\[A5b\] PASS'   "arm5b: A5b does not also PASS"
assert_line   "${OUT}" '^\[A5b\] FAIL.*missing' "arm5b: the FAIL names the absent artifact"
assert_eq     "${RC}" "1"                "arm5b: an absent anchor makes the whole run exit 1 (non-green, not a silent skip)"

# The pre-existing sub-mode must NOT fail on the same workspace: that population
# predates the installer that produces the anchor, so a real check there would
# fail workspaces that were healthy before this release.
_run "${SBX}" "${SBX}/src" "operator-pre-existing"
assert_line   "${OUT}" '^\[A5b\] SKIP'   "arm5c: A5b SKIPs in the operator-pre-existing sub-mode"
assert_absent "${OUT}" '^\[A5b\] FAIL'   "arm5c: the absent anchor does NOT fail a pre-installer workspace"

# =========================================================================== #
# Arm 6 — A3c hook shared-library closure: BOTH arms, present and absent       #
# =========================================================================== #
#
# Same discipline as arm 5, applied to the class this file had NO coverage of at
# all: before A3c, every co-deployed hook library was invisible to every check
# here, and the absent arm is again the one that proves the check.
#
# The predicate under test is DERIVED — "every library a deployed hook declares
# is present" — not "the current release's file list is installed". Arm 6c below
# is the arm that distinguishes those two readings, and it is the reason A3c can
# safely run in the operator-pre-existing sub-mode where A3b/A4/A5b/A10 SKIP.
printf '\nArm 6. A3c hook-library closure — present PASSes, absent FAILs (both arms)\n'
new_arm; SBX="${NEW_ARM}"
write_skill "${SBX}/.claude/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 1

# Precondition, asserted BEFORE any A3c verdict is read: the derivation actually
# matched something. An empty derived set makes A3c SKIP, and a PASS/FAIL read off
# a scan that matched nothing would be reporting on a check that never ran — the
# exact shape that let this class ship uncovered.
_run "${SBX}" "${SBX}/src" "install"
assert_absent "${OUT}" '^\[A3c\] SKIP'  "arm6 precondition: A3c is NOT taking the nothing-derived SKIP (the check actually ran)"
assert_line   "${OUT}" '^\[A3c\] PASS'  "arm6: A3c PASSes when every declared library is present"
assert_line   "${OUT}" '^\[A3c\] PASS.*1 declared' "arm6: the PASS reports a non-zero measured requirement"
assert_eq     "${RC}" "0"               "arm6: healthy run with the library present exits 0"

# The absent arm — delete ONLY the library, leaving the hook that declares it.
# This is the deployed shape of the release hazard: entrypoints present, the
# shared library they load at startup missing.
rm -f "${SBX}/Claude/.claude/hooks/lib/fixture-dep.sh"
_run "${SBX}" "${SBX}/src" "install"
assert_line   "${OUT}" '^\[A3c\] FAIL'  "arm6b: A3c FAILs when a declared library is absent"
assert_absent "${OUT}" '^\[A3c\] PASS'  "arm6b: A3c does not also PASS"
assert_line   "${OUT}" '^\[A3c\] FAIL.*fixture-dep\.sh' "arm6b: the FAIL names the absent library"
assert_eq     "${RC}" "1"               "arm6b: an absent hook library makes the whole run exit 1 (non-green, not a silent skip)"

# Unlike A5b, A3c must FAIL here too. The requirement is derived from the
# workspace's own hooks, so a pre-installer workspace is measured against its own
# declarations — a hook that declares a library it cannot read fails closed
# whether or not the workspace predates the installer.
_run "${SBX}" "${SBX}/src" "operator-pre-existing"
assert_line   "${OUT}" '^\[A3c\] FAIL'  "arm6c: A3c also FAILs in the operator-pre-existing sub-mode (derived requirement, not a release file list)"
assert_absent "${OUT}" '^\[A3c\] SKIP'  "arm6c: A3c does not SKIP its way out of a real fault"

# Restore, then remove the DECLARATION instead of the library: nothing is owed,
# so the honest verdict is SKIP rather than PASS. This separates "checked and
# clean" from "found nothing to check" — the distinction whose absence is how a
# green result off an empty scan becomes indistinguishable from a healthy one.
printf '#!/usr/bin/env bash\n# fixture shared library; sourced, never invoked\n' \
  > "${SBX}/Claude/.claude/hooks/lib/fixture-dep.sh"
printf '#!/usr/bin/env bash\ntrue\n' > "${SBX}/Claude/.claude/hooks/block-fixture-1.sh"
chmod +x "${SBX}/Claude/.claude/hooks/block-fixture-1.sh"
_run "${SBX}" "${SBX}/src" "install"
assert_line   "${OUT}" '^\[A3c\] SKIP'  "arm6d: A3c SKIPs (not PASSes) when no deployed hook declares a dependency"
assert_absent "${OUT}" '^\[A3c\] PASS'  "arm6d: an empty derived set is never reported as a clean PASS"

# =========================================================================== #
# T8024-V — A11 leak-risk modes: FAIL on a group or other bit, PASS at policy #
# =========================================================================== #
#
# The fixture is arm 5's healthy shape (both libraries in the source tree, the ambient
# dirs provisioned) plus one member of each resolvable Leak-risk file row and one S-40
# copy, all at the policy, so each arm below varies exactly one mode. Paths are resolved
# through the libraries, never typed. No arm reads a leak-risk file's contents.
LEAK_LIB="${REPO_ROOT}/core/deploy/lib-leak-risk-modes.sh"
RESOLVER_LIB="${REPO_ROOT}/core/deploy/lib-instance-path.sh"
# leak_path <ws> <row> — the row's primary path, or nothing while the library is absent.
leak_path() {
  ( . "${RESOLVER_LIB}"
    if [ -r "${LEAK_LIB}" ]; then . "${LEAK_LIB}"; lib_leak_risk_primary_for "$1" "$2"
    elif [ "$2" = "S-09" ]; then pmo_people_roster_for "$1"; fi ) 2>/dev/null
}
if stat -c '%a' / > /dev/null 2>&1; then mode_of() { stat -c '%a' "$1" 2>/dev/null; }
else mode_of() { stat -f '%Lp' "$1" 2>/dev/null; }; fi
# seed_mode <path> <mode> — a fixture file at an explicit mode.
seed_mode() { mkdir -p "$(dirname "$1")"; printf 'fixture\n' > "$1"; chmod "$2" "$1"; }

NEW_LEAK_ARM=""
LEAK_TREE=""
new_leak_arm() {
  new_arm
  local sbx="${NEW_ARM}" ws row p
  ws="${sbx}/Claude"
  write_skill "${sbx}/.claude/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 1
  mkdir -p "${sbx}/src/core/deploy"
  cp "${RESOLVER_LIB}" "${sbx}/src/core/deploy/"
  cp "${LEAK_LIB}" "${sbx}/src/core/deploy/" 2>/dev/null
  ( . "${RESOLVER_LIB}"
    mkdir -p "$(pmo_inbox_path_for "${ws}")" "$(pmo_ambient_intake_path_for "${ws}")" \
             "$(pmo_external_sync_path_for "${ws}")" )
  for row in S-08 S-09 S-10 S-15 S-49; do
    p="$(leak_path "${ws}" "${row}")"
    [ -n "${p}" ] && seed_mode "${p}" 600
  done
  LEAK_TREE="${ws}/.backup-pre-update-instance-20260101T000000Z"
  mkdir -p "${LEAK_TREE}/sub"
  seed_mode "${LEAK_TREE}/a" 600; seed_mode "${LEAK_TREE}/sub/b" 600
  chmod 700 "${LEAK_TREE}" "${LEAK_TREE}/sub"
  NEW_LEAK_ARM="${sbx}"
}

printf '\nArm T8024-V. A11 leak-risk modes\n'
new_leak_arm; SBX="${NEW_LEAK_ARM}"; WSV="${SBX}/Claude"
P09V="$(leak_path "${WSV}" S-09)"
P10V="$(leak_path "${WSV}" S-10)"
P15V="$(leak_path "${WSV}" S-15)"
P49V="$(leak_path "${WSV}" S-49)"

chmod 644 "${P09V}"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] FAIL — INSTALL-LEAK-RISK-MODES:.*S-09 .* 644' "T8024-V1: a roster at 0644 FAILs A11, naming S-09 and 644"
assert_eq "${RC}" "1"                                                         "T8024-V1: the run exits 1"
_run "${SBX}" "${SBX}/src" "operator-pre-existing"
assert_line "${OUT}" '^\[A11\] FAIL'                                          "T8024-V9: A11 runs and FAILs in the operator-pre-existing sub-mode too"

chmod 600 "${P09V}"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] PASS — INSTALL-LEAK-RISK-MODES: .*file.*folder' "T8024-V2: the same fixture at the policy PASSes, stating its file and folder counts"
assert_line "${OUT}" '^\[A11\] INFO — .*S-19.*S-46'                          "T8024-V2: the deferred rows S-19 and S-46 are reported as INFO"
assert_eq "${RC}" "0"                                                         "T8024-V2: the healthy run exits 0"
mode_a_total="$(sed -n 's/^readonly MODE_A_TOTAL=\([0-9][0-9]*\)$/\1/p' "${VALIDATE}")"
steps="$(grep -cE '^\[A[0-9]+[a-z]?\] (PASS|FAIL|SKIP)' <<<"${OUT}")"
assert_eq "${steps}" "${mode_a_total}"                                        "T8024-V10: the Mode A step records equal MODE_A_TOTAL (${mode_a_total:-unparsed})"

# V3 — working state and an S-41-shaped copy are not in A11's population (AC-3).
NM_LS="${SBX}/src/local-state/release-runs/fixture-run.md"
NM_C="$( . "${RESOLVER_LIB}"; pmo_instance_path_for "${WSV}" )/hub-state/fixture-run.md"
NM_41="${WSV}/.backup-pre-update-20260101T000000Z"
seed_mode "${NM_LS}" 640; seed_mode "${NM_C}" 640; seed_mode "${NM_41}/fixture.txt" 640; chmod 750 "${NM_41}"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] PASS'                                          "T8024-V3: working state under /local-state/, in the container and in an S-41 copy does not FAIL A11"
assert_eq "$(mode_of "${NM_LS}") $(mode_of "${NM_C}") $(mode_of "${NM_41}")" "640 640 750" "T8024-V3: and the validator changes none of their modes"

[ -n "${P10V}" ] && seed_mode "${P10V%/*}/.${P10V##*/}" 644
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] FAIL.*S-10 '                                   "T8024-V4: a dot-prefixed S-10 backup at 0644 FAILs A11, naming S-10"
[ -n "${P10V}" ] && chmod 600 "${P10V%/*}/.${P10V##*/}"

chmod 755 "${LEAK_TREE}"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] FAIL.*S-40 '                                   "T8024-V5: an S-40 copy whose top folder reads 0755 FAILs A11, naming S-40"
chmod 700 "${LEAK_TREE}"

[ -n "${P15V}" ] && chmod 755 "${P15V}"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] FAIL.*S-15 '                                   "T8024-V6: the S-15 script at 0755 FAILs A11"
[ -n "${P15V}" ] && chmod 600 "${P15V}"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] PASS'                                          "T8024-V6: and at 0600 it PASSes (D-ScanExec B)"

chmod 400 "${P09V}"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] PASS'                                          "T8024-V11: a roster at 0400 (owner-only) does not FAIL A11"
assert_line "${OUT}" '^\[A11\] INFO — .*S-09 .* 400'                          "T8024-V11: it is reported as an INFO naming S-09 and 400"
chmod 600 "${P09V}"

[ -n "${P49V}" ] && chmod 644 "${P49V}"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] FAIL.*S-49 '                                   "T8024-V12: the second PII scan list (S-49) at 0644 FAILs A11"
[ -n "${P49V}" ] && chmod 600 "${P49V}"

# V7a / V7b — the library-absence branches (adversarial PR-2).
new_arm; SBX="${NEW_ARM}"
write_skill "${SBX}/.claude/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 1
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] SKIP'                                          "T8024-V7a: with neither library in the source tree A11 SKIPs"
assert_absent "${OUT}" '^\[A11\] PASS'                                        "T8024-V7a: and never PASSes"
mkdir -p "${SBX}/src/core/deploy"
cp "${RESOLVER_LIB}" "${SBX}/src/core/deploy/"
( . "${RESOLVER_LIB}"
  mkdir -p "$(pmo_inbox_path_for "${SBX}/Claude")" "$(pmo_ambient_intake_path_for "${SBX}/Claude")" \
           "$(pmo_external_sync_path_for "${SBX}/Claude")" )
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] FAIL.*cannot be evaluated'                     "T8024-V7b: with the resolver present and the leak-risk library absent A11 FAILs"

# V8 — both libraries, no member present: an honest SKIP, never a PASS.
cp "${LEAK_LIB}" "${SBX}/src/core/deploy/" 2>/dev/null
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A11\] SKIP.*no leak-risk file or folder present'     "T8024-V8: with no leak-risk member present A11 SKIPs, naming why"
assert_eq "${RC}" "0"                                                         "T8024-V8: and the run still exits 0"

# =========================================================================== #
# A6b — only the platform's entries in the user-scope hook list are graded    #
# =========================================================================== #
printf '\nA6b arms. The user-scope hook list — only the platform entries are graded\n'

# a6b_arm — a healthy sandbox, and the settings file that _run hands to the check. The
# fixture's source repo gets no settings template: that would wake A6's own comparison. So
# the check knows the platform's scripts from the install record alone.
a6b_arm() {
  new_arm; SBX="${NEW_ARM}"
  write_skill "${SBX}/.claude/skills/demo-platform-skill/SKILL.md" "demo-platform-skill" 1
  HOOKS_DIR="${SBX}/Claude/.claude/hooks"
  A6B_USER_SETTINGS="${SBX}/user-settings.json"
}
# a6b_record NAME... — an install record that knows these platform scripts.
a6b_record() {
  jq -n --args '{schema_version: "1.0", setup_completed_at: "2026-01-01T00:00Z",
                 hook_checksums: ([$ARGS.positional[] | {(.): "x"}] | add)}' "$@" \
    > "${SBX}/Claude/.claude/.workspace-setup.state"
}
# a6b_list COMMAND... — a settings file with these commands in one PreToolUse group.
a6b_list() {
  jq -n --args '{hooks: {PreToolUse: [{matcher: "Bash",
                 hooks: [$ARGS.positional[] | {type: "command", command: .}]}]}}' "$@" \
    > "${A6B_USER_SETTINGS}"
}

# The third of the others is a live hook of another workspace: it is counted, and not among
# those that cannot run.
a6b_arm
a6b_record block-fixture-1.sh block-fixture-2.sh
mkdir -p "${SBX}/live-ws/.claude/hooks"
printf '#!/usr/bin/env bash\ntrue\n' > "${SBX}/live-ws/.claude/hooks/block-fixture-1.sh"
chmod +x "${SBX}/live-ws/.claude/hooks/block-fixture-1.sh"
a6b_list "${HOOKS_DIR}/block-fixture-1.sh" "${HOOKS_DIR}/block-fixture-2.sh" "${SBX}/my-hook.sh --flag" \
  "${SBX}/no-such-drive/ws/.claude/hooks/block-fixture-1.sh" "${SBX}/live-ws/.claude/hooks/block-fixture-1.sh"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A6b\] PASS.*2/2 platform'  "[kept-hook-with-arguments] A6b PASSes and grades the two platform entries"
assert_contains "${OUT}" "3 other hook(s) in the list, not graded, 1 of them in a .claude/hooks folder without a file that can run" \
                                                    "[kept-hook-with-arguments] it counts the other three and the one that cannot run"
assert_eq "${RC}" "0"                               "[kept-hook-with-arguments] run exits 0"

# Another workspace whose folder is there has not moved. Only that folder was made here, and
# nothing in it: the workspace folder decides, not a folder inside it.
a6b_arm
a6b_record block-fixture-1.sh block-fixture-2.sh
mkdir -p "${SBX}/standing-ws"
a6b_list "${HOOKS_DIR}/block-fixture-1.sh" "${HOOKS_DIR}/block-fixture-2.sh" \
  "${SBX}/standing-ws/.claude/hooks/block-fixture-1.sh"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A6b\] PASS.*2/2 platform'  "[standing-workspace-not-graded] A6b PASSes and grades the two platform entries"
assert_contains "${OUT}" "1 other hook(s) in the list, not graded, 1 of them in a .claude/hooks folder without a file that can run" \
                                                    "[standing-workspace-not-graded] it counts the entry of the workspace that is there among the others"
assert_eq "${RC}" "0"                               "[standing-workspace-not-graded] run exits 0"

# Three workspaces that are out of reach, so nobody can see whether their folder is gone. Each
# has an arm of its own, and its entry is one of the others.
# a6b_out_of_reach WS — the list: the two platform entries, and one of the workspace at WS.
a6b_out_of_reach() {
  a6b_list "${HOOKS_DIR}/block-fixture-1.sh" "${HOOKS_DIR}/block-fixture-2.sh" "$1/.claude/hooks/block-fixture-1.sh"
}
# a6b_not_graded LABEL — the last run graded the two platform entries, and not the third.
a6b_not_graded() {
  assert_line "${OUT}" '^\[A6b\] PASS.*2/2 platform'  "[$1] A6b PASSes and grades the two platform entries"
  assert_contains "${OUT}" "1 other hook(s) in the list, not graded, 1 of them in a .claude/hooks folder without a file that can run" \
                                                      "[$1] it counts the entry of the workspace that is out of reach among the others"
  assert_eq "${RC}" "0"                               "[$1] run exits 0"
}

# The workspace path is a link, and its target cannot be reached.
a6b_arm
a6b_record block-fixture-1.sh block-fixture-2.sh
ln -s "${SBX}/never-made" "${SBX}/linked-ws"
a6b_out_of_reach "${SBX}/linked-ws"
_run "${SBX}" "${SBX}/src" "install"
a6b_not_graded "linked-workspace-not-graded"

# The folder that holds the workspace is there, and this user may not search it. The
# permission is back before the first assertion. For root no folder is closed.
if [ "$(id -u)" = "0" ]; then
  printf '  SKIP: %s\n' "[closed-parent-not-graded] the suite runs as root, which may search every folder"
else
  a6b_arm
  a6b_record block-fixture-1.sh block-fixture-2.sh
  mkdir -p "${SBX}/closed"
  a6b_out_of_reach "${SBX}/closed/ws"
  chmod 600 "${SBX}/closed"
  _run "${SBX}" "${SBX}/src" "install"
  chmod 700 "${SBX}/closed"
  a6b_not_graded "closed-parent-not-graded"
fi

# The workspace is the top folder of a drive that is not mounted. The name is the one that
# mktemp made up for this sandbox, and nothing is created under /Volumes.
a6b_arm
a6b_record block-fixture-1.sh block-fixture-2.sh
a6b_out_of_reach "/Volumes/$(basename "${SBX}")"
_run "${SBX}" "${SBX}/src" "install"
a6b_not_graded "unmounted-drive-not-graded"

# A workspace that moved is graded: its folder can be seen to be gone.
a6b_arm
a6b_record block-fixture-1.sh block-fixture-2.sh
a6b_list "${HOOKS_DIR}/block-fixture-1.sh" "${HOOKS_DIR}/block-fixture-2.sh" \
  "${SBX}/moved-ws/.claude/hooks/block-fixture-1.sh"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A6b\] FAIL.*references 1 of 3 platform'  "[moved-workspace-graded] A6b FAILs for the entry of the workspace whose folder is gone"
assert_eq "${RC}" "1"                                             "[moved-workspace-graded] run exits 1"

a6b_arm
a6b_record block-fixture-1.sh block-fixture-2.sh block-fixture-9.sh
a6b_list "${HOOKS_DIR}/block-fixture-1.sh" "${HOOKS_DIR}/block-fixture-2.sh" "${SBX}/my-hook.sh --flag" \
  "${HOOKS_DIR}/block-fixture-9.sh"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A6b\] FAIL.*block-fixture-9\.sh'  "[broken-platform-entry] a platform entry without its file FAILs A6b by name"
assert_eq "${RC}" "1"                                      "[broken-platform-entry] run exits 1"
# There, and not executable. Only the A6b line is asserted: A3 turns red for the same file.
printf '#!/usr/bin/env bash\ntrue\n' > "${HOOKS_DIR}/block-fixture-9.sh"
chmod 644 "${HOOKS_DIR}/block-fixture-9.sh"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A6b\] FAIL.*block-fixture-9\.sh'  "[broken-platform-entry] a platform entry that is not executable FAILs A6b by name"

a6b_arm
a6b_record block-fixture-1.sh
printf '#!/usr/bin/env bash\ntrue\n' > "${SBX}/my-hook.sh"
chmod +x "${SBX}/my-hook.sh"
a6b_list "${SBX}/my-hook.sh"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A6b\] PASS.*not re-homed'  "[own-hooks-only-not-rehomed] a list with only the operator's hook reads as not re-homed"

# The record of build_workspace has no hook_checksums, and the source repo has neither a
# settings template nor core/hooks: no source of platform names at all.
a6b_arm
a6b_list "${HOOKS_DIR}/block-fixture-1.sh"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A6b\] SKIP.*NOT GRADED'    "[nothing-to-judge-by] with no platform name to go by A6b SKIPs and says so"

a6b_arm
a6b_record block-fixture-1.sh
printf '{"hooks": []}\n' > "${A6B_USER_SETTINGS}"
printf 'first\n' > "${A6B_USER_SETTINGS}.pmo-bak"
printf 'later\n' > "${A6B_USER_SETTINGS}.pmo-bak-20260101T000000Z-200"
printf 'last\n'  > "${A6B_USER_SETTINGS}.pmo-bak-20260102T000000Z-100"
_run "${SBX}" "${SBX}/src" "install"
assert_line "${OUT}" '^\[A6b\] FAIL'                "[wrong-shape-reported] a hooks value of the wrong type FAILs A6b"
assert_contains "${OUT}" "repair or restore ${A6B_USER_SETTINGS}.pmo-bak-20260102T000000Z-100;" \
                                                    "[wrong-shape-reported] the hint names the newest copy"
assert_line "${OUT}" 'aggregate summary'            "[wrong-shape-reported] the run goes on to its summary"
unset A6B_USER_SETTINGS

# The step and the check each carry the rule that says which entries are the platform's.
platform_hook_rule() { awk '/^# BEGIN TWIN: platform_hook_rule$/,/^# END TWIN: platform_hook_rule$/' "$1"; }
RULE_IN_STEP="$(platform_hook_rule "${REPO_ROOT}/docs/scripts/setup-workspace.sh")"
RULE_IN_CHECK="$(platform_hook_rule "${VALIDATE}")"
if [ -z "${RULE_IN_STEP}" ] || [ -z "${RULE_IN_CHECK}" ]; then
  report "[one-rule-in-both-scripts] both scripts carry the same rule" 0 "a marked block is empty or missing"
elif [ "${RULE_IN_STEP}" != "${RULE_IN_CHECK}" ]; then
  report "[one-rule-in-both-scripts] both scripts carry the same rule" 0 "the two blocks differ"
else
  report "[one-rule-in-both-scripts] both scripts carry the same rule" 1
fi

# --- Summary --------------------------------------------------------------- #
printf '\n======================================================================\n'
printf 'test_validate_install.sh: %d passed, %d failed (bash %s)\n' "${PASS}" "${FAIL}" "${BASH_VERSION:-unknown}"
printf '======================================================================\n'

if [ "${FAIL}" -ne 0 ]; then
  exit 1
fi
exit 0
