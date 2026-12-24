#!/usr/bin/env bash
# test_refresh_hooks.sh — regression for #3430 (update.sh / setup-workspace.sh --refresh-hooks).
#
# deploy.sh deploys skills + packages but NOT hooks, so a hook/helper security fix reaches
# an already-installed workspace only through the new `setup-workspace.sh --refresh-hooks`
# path (which update.sh's Phase 5c delegates to). This test drives that path directly.
#
# Asserts the checksum-aware, non-interactive refresh contract:
#   1. a STALE deployed hook is refreshed to source
#   2. a never-deployed co-shipped primitive is co-deployed — asserted for BOTH hook-lib
#      primitives (positional-issueref.awk and fragile-ref-patterns.sh), because the
#      co-deploy list in setup-workspace.sh is enumerated per named file, so each primitive
#      is a separate way for the list to be incomplete
#   3. the operator's mode files are preserved (install-if-missing) -- ALL FIVE that
#      setup-workspace.sh installs through install_mode_template_if_missing (.mode,
#      deploy-check.mode, .gh-path-leak-mode, .org-write-guard-mode, .autonomy-mode), one named assertion per
#      file, each seeded with a value DERIVED to differ from ITS OWN shipped template
#      default, so "preserved" and "overwritten from the template" leave observably
#      different state. Do not re-hardcode any of these seeds: a literal equal to that
#      file's template default makes its assertion pass in both directions, which is
#      how .mode shipped uncovered -- and three others shipped with no assertion at
#      all, in this suite or any other (#6111).
#   4. an operator-EDITED hook (diverged from its recorded baseline) is preserved, not clobbered
#   5. a true no-op (all hooks match source) emits ZERO "REFRESHED" (so update.sh's EX_NOCHANGE
#      contract is not broken by the hook phase)
#   6. --dry-run mutates nothing
#   7. a non-existent workspace fails closed (exit non-zero) rather than scaffolding
#   8. every deployed hook ENTRYPOINT carries +x, while a co-deployed SOURCED lib needs
#      only to be readable — the #4449 acceptance criterion as reframed and ratified
#      (entrypoint implies executable; sourced library implies readable)
#   9. a missing shared-library SOURCE ABORTS the refresh and ROLLS BACK, rather than
#      warning and completing — the abort is attributed to the co-deploy guard ITSELF
#      rather than to a bare non-zero exit (9a), and the rollback RESTORES overwritten
#      bytes instead of deleting them (9b, 9c) while REMOVING what the refresh newly
#      created (9d) (Cases 9a-9d)
#  10. the hook-library closure post-condition FAILS when a deployed hook references a
#      library that is not present, and PASSES on a healthy refresh (Cases 10a-10d)
#  11. a deployed version that exists ONLY at a merge commit -- both sides changed the hook --
#      is recognised as a platform copy and refreshed, by the installer AND by the deploy
#      checker's copy of the same classifier, while an operator edit against the same source
#      is still preserved; and the historical fixtures pick their revision from the
#      publisher's own enumeration, so fixture and publisher search one list (Case 18)
#
# NOTE ON ASSERTION SHAPE (carried forward, and now the known limitation of this file).
# Contract item 2 asserts co-deployment PER NAMED PRIMITIVE because the co-deploy list in
# setup-workspace.sh is itself enumerated per named file. That shape is why a newly-added
# primitive is invisible here until someone remembers to add its name — which is exactly
# how command-position.awk reached a release with no assertion in this file, in the install
# validator, or in the refresh flow. The per-name assertions below are kept (they pin each
# named entry), and command-position.awk is added to them; the DURABLE fix is the derived
# closure post-condition items 9-10 exercise, which reads the required set out of the
# deployed hooks themselves and therefore covers a library added in a later release with no
# list to update. Rewriting the per-name arms into that derived form is a separate change.
#
# Self-contained: builds throwaway workspaces under an mktemp sandbox; never touches the
# operator's live ~/.claude. bash 3.2-safe.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"
SETUP="${REPO_ROOT}/docs/scripts/setup-workspace.sh"
SBX="$(mktemp -d -t refresh-hooks.XXXXXX)"
trap 'rm -rf "${SBX}"' EXIT

# CONFIG_ROOT ISOLATION (#5662). --refresh-hooks now captures a DURABLE snapshot, which by
# design lives outside the workspace and outlives the run — so unless this suite pins
# --config-root into its own sandbox, every refresh below would deposit generations into the
# operator's real ${HOME}/.config/pmo-platform. Observed doing exactly that before this line
# existed. Every invocation of ${SETUP} in this file MUST carry --config-root.
CFGROOT="${SBX}/config"
mkdir -p "${CFGROOT}"

PASS=0
FAIL=0
SKIP=0
# REFRESH_HOOKS_ALLOW_SKIP — the ONLY thing that lets a SKIPPED arm leave this suite with
# exit 0. Unset (the default), a run with SKIP > 0 exits non-zero even when FAIL is 0: an arm
# that did not measure its subject must not be reported as a clean run to a reader who sees
# only the exit status — see the terminal block. A runner that is DELIBERATELY shallow and
# accepts the unmeasured arms sets it to 1 on purpose; the skips are still reported, and the
# exit status is then keyed to FAIL alone, exactly as it was before this rule existed.
REFRESH_HOOKS_ALLOW_SKIP="${REFRESH_HOOKS_ALLOW_SKIP:-}"
report() {
  local name="$1" passed="$2" detail="${3:-}"
  if [ "${passed}" = "1" ]; then printf '  PASS: %s\n' "${name}"; PASS=$((PASS + 1))
  else printf '  FAIL: %s\n' "${name}"; [ -n "${detail}" ] && printf '         %s\n' "${detail}"; FAIL=$((FAIL + 1)); fi
}
sha() { shasum -a 256 "$1" | awk '{print $1}'; }

# ============================================================================
# HISTORICAL-FIXTURE PRECONDITION — the environment probe, and why a SKIP exists here
# ============================================================================
#
# Cases 13/14/15 plant a REAL historical revision of a hook's own source path as the
# DEPLOYED bytes, so the publisher's history discriminator has a genuine stale-platform
# copy to recognise. That fixture is constructible only where the repository carries the
# history it names. CI checks this suite out at depth 1, so it is not constructible there,
# and five arms carrying AC-1 / AC-2 / AC-4 / AC-9 failed closed for an ENVIRONMENT reason
# while reading as a build defect.
#
# DEEPENING WAS MEASURED AND REJECTED as the remedy, on two independent grounds:
#   1. The nearest revision of core/hooks/block-egress.sh whose content differs from
#      current source is ~1757 commits behind HEAD. No bounded `git fetch --deepen`
#      reaches it; only a full `--unshallow` would, which is a whole-history network
#      fetch executed from inside a test suite.
#   2. It would not help even then. The production discriminator hook_history_classify()
#      in setup-workspace.sh returns UNCLASSIFIED-DEPTH — and its caller PRESERVES —
#      whenever `git rev-parse --is-shallow-repository` is anything but `false`. A partial
#      deepen leaves that `true`. The STALE verdict these arms assert is therefore
#      unreachable in a shallow checkout BY THE SHIPPED CODE'S OWN DESIGN, not merely
#      unplantable by the fixture. A fixture that deepened far enough to plant would still
#      be asserting against a classifier that had already declined to classify.
#
# So the arms are recorded SKIP, with the reason printed per arm AND a banner on the
# summary. A SKIP IS NOT A PASS: it says the subject was not measured here and names what
# would measure it. That distinction is this release's whole thesis applied to its own
# test suite — a run that cannot check something must not report success for it.
#
# The skip is conditioned on the ENVIRONMENT PROBE ALONE, never on "the fixture failed for
# some reason". On a full-history checkout HIST_REASON is empty, every arm below routes to
# the ordinary report(), and a genuine regression that breaks fixture construction still
# FAILS. Widening this condition to "plant_historical returned non-zero" would convert the
# skip into a hiding place for real defects.
#
# AND A SKIP IS NOT A CLEAN EXIT EITHER. The terminal expression exits non-zero when SKIP > 0
# unless REFRESH_HOOKS_ALLOW_SKIP=1 was set on purpose. The banner alone was disclosure, not
# enforcement: with the exit keyed to FAIL only, removing the single `fetch-depth: 0` line
# from the CI job that runs this suite routed these five arms to SKIP while the required
# check stayed GREEN with AC-1 / AC-2 / AC-4 / AC-9 unmeasured — observed in CI, not
# hypothesised. A gate that reports success while its subject goes unmeasured is the same
# failure class the publisher under test had, and this suite does not get to keep it.
HIST_REASON=""
hist_precondition_probe() {
  local shallow
  if ! command -v git >/dev/null 2>&1; then
    HIST_REASON="git is not available, so no historical revision can be planted"; return 0
  fi
  if ! git -C "${REPO_ROOT}" rev-parse --git-dir >/dev/null 2>&1; then
    HIST_REASON="the test tree is not a git checkout (e.g. a git-archive extraction), so it carries no history to plant from"
    return 0
  fi
  shallow="$(git -C "${REPO_ROOT}" rev-parse --is-shallow-repository 2>/dev/null)" || shallow="true"
  if [ "${shallow}" != "false" ]; then
    HIST_REASON="the checkout is SHALLOW — hook_history_classify() returns UNCLASSIFIED-DEPTH on a shallow source repo by design, so the STALE verdict these arms assert cannot be reached here at any depth short of full history. Run with a full-history checkout (fetch-depth: 0) to measure them."
    return 0
  fi
  HIST_REASON=""
}
hist_precondition_probe

skip_arm() {
  printf '  SKIP: %s\n' "$1"
  printf '        NOT MEASURED — %s\n' "$2"
  SKIP=$((SKIP + 1))
}

# report_hist <name> <passed> <detail> — report(), except that when the historical fixture
# is unconstructible for the environmental reason probed above, the arm is recorded SKIP
# rather than FAIL. Used ONLY by the arms that require a planted historical revision.
report_hist() {
  if [ -n "${HIST_REASON}" ]; then skip_arm "$1" "${HIST_REASON}"; else report "$1" "$2" "${3:-}"; fi
}

# Operator mode-file seeds -- the install-if-missing preserve COHORT.
#
# setup-workspace.sh installs FIVE mode defaults through install_mode_template_if_missing,
# and --refresh-hooks routes through that same install path, so all five carry the
# IDENTICAL preserve-vs-overwrite contract. Each member gets its own seed here and its own
# named assertion in Case 1-3.
#
# The contract is only OBSERVABLE when the seeded value differs from what the refresh would
# install from THAT FILE'S template: if they are equal, "preserved" and "overwritten from
# the template" leave byte-equivalent state and the assertion passes either way. Derive each
# seed from its own shipped template at run time rather than hardcoding it, so a future
# change to any template default cannot silently re-create that collapse. Legal mode values
# are the closed set {warn, enforce, off} for all five readers; prefer the fail-closed
# member unless it IS that file's default.
#
# `seed != default` is NOT left as an argument about the derivation -- Case 1-3 asserts it,
# per member, so a template edit that collapses any one of them is reported rather than
# silently turning that member's preserve assertion vacuous.
mode_default_of() { tr -d '[:space:]' < "$1" 2>/dev/null || true; }
mode_seed_for()   { if [ "$1" = "enforce" ]; then printf 'off'; else printf 'enforce'; fi; }

MODE_TEMPLATE="${REPO_ROOT}/core/hooks/.mode.template"
MODE_DEFAULT="$(mode_default_of "${MODE_TEMPLATE}")"
MODE_SEED="$(mode_seed_for "${MODE_DEFAULT}")"
readonly MODE_TEMPLATE MODE_DEFAULT MODE_SEED

DCMODE_TEMPLATE="${REPO_ROOT}/core/hooks/deploy-check.mode.template"
DCMODE_DEFAULT="$(mode_default_of "${DCMODE_TEMPLATE}")"
DCMODE_SEED="$(mode_seed_for "${DCMODE_DEFAULT}")"
readonly DCMODE_TEMPLATE DCMODE_DEFAULT DCMODE_SEED

GHLMODE_TEMPLATE="${REPO_ROOT}/core/hooks/.gh-path-leak-mode.template"
GHLMODE_DEFAULT="$(mode_default_of "${GHLMODE_TEMPLATE}")"
GHLMODE_SEED="$(mode_seed_for "${GHLMODE_DEFAULT}")"
readonly GHLMODE_TEMPLATE GHLMODE_DEFAULT GHLMODE_SEED

OWGMODE_TEMPLATE="${REPO_ROOT}/core/hooks/.org-write-guard-mode.template"
OWGMODE_DEFAULT="$(mode_default_of "${OWGMODE_TEMPLATE}")"
OWGMODE_SEED="$(mode_seed_for "${OWGMODE_DEFAULT}")"
readonly OWGMODE_TEMPLATE OWGMODE_DEFAULT OWGMODE_SEED

AUTOMODE_TEMPLATE="${REPO_ROOT}/core/hooks/.autonomy-mode.template"
AUTOMODE_DEFAULT="$(mode_default_of "${AUTOMODE_TEMPLATE}")"
AUTOMODE_SEED="$(mode_seed_for "${AUTOMODE_DEFAULT}")"
readonly AUTOMODE_TEMPLATE AUTOMODE_DEFAULT AUTOMODE_SEED

# deploy_ws <dir> — materialize a workspace with the CURRENT hook bundle + a baseline state.
deploy_ws() {
  local ws="$1" h
  mkdir -p "${ws}/.claude/hooks/lib"
  for h in "${REPO_ROOT}/core/hooks/"*.sh; do cp "${h}" "${ws}/.claude/hooks/"; done
  cp "${REPO_ROOT}/core/hooks/lib/positional-issueref.awk" "${REPO_ROOT}/core/hooks/lib/dep-resolve.sh" "${REPO_ROOT}/core/hooks/lib/fragile-ref-patterns.sh" "${ws}/.claude/hooks/lib/"
  cp "${REPO_ROOT}/core/deploy/tools/path-leak-patterns.sh" "${ws}/.claude/hooks/" 2>/dev/null || true
  printf '%s\n' "${MODE_SEED}" > "${ws}/.claude/hooks/.mode"
  # record baselines = current source SHAs
  python3 - "${REPO_ROOT}" "${ws}/.claude/.workspace-setup.state" <<'PY'
import hashlib, json, glob, os, sys
repo, out = sys.argv[1], sys.argv[2]
cs = {os.path.basename(h): hashlib.sha256(open(h, "rb").read()).hexdigest()
      for h in glob.glob(os.path.join(repo, "core/hooks/*.sh"))}
json.dump({"hook_checksums": cs}, open(out, "w"))
PY
}
refresh() { bash "${SETUP}" --refresh-hooks --workspace-root "$1" --source-repo "${REPO_ROOT}" --config-root "${CFGROOT}" "${@:2}" 2>&1; }
# restore <ws> [args...] — the #5662 recovery path, same CONFIG_ROOT so it sees the snapshots
# the refreshes above deposited.
restore() { bash "${SETUP}" --restore-hooks --workspace-root "$1" --source-repo "${REPO_ROOT}" --config-root "${CFGROOT}" "${@:2}" 2>&1; }
# n_bundle_files <dir> — regular files in a deployed bundle, dotfiles included. The file
# COUNT is the unit every #5662 recovery arm reports in, so it is derived once here.
n_bundle_files() { find "$1" -type f 2>/dev/null | wc -l | tr -d ' '; }

printf '\nCase 1-3: stale hook refreshed · missing hook libs co-deployed (awk + constants) · all FIVE mode files preserved\n'
# Fixture precondition. install_mode_template_if_missing returns early when its SOURCE is
# absent, so a deleted or renamed template would leave .mode untouched and make the
# preserve assertion below pass VACUOUSLY. Assert the template exists so that vacancy is
# reported rather than mistaken for a pass.
#
# FALSIFIED BY MUTATION, NOT ARGUED. Rename ${MODE_TEMPLATE} away and re-run: THIS
# assertion fails ALONE, while `.mode preserved (operator choice)` further below still
# reports PASS, because the seed the refresh never touched still equals MODE_SEED. That
# surviving PASS is precisely the vacuous pass this precondition exists to report, so
# the mutation demonstrates both arms at once.
#
# Unmutated on THIS tree: 83 passed / 0 failed — re-measured here after the hist-enum
# and Case 18 merge-history arms landed (77 before them, measured after the DT-1 and
# DT-5 arms). The MUTATED half of the pair was last measured at 74 passed /
# 1 failed on the 75-arm tree and is NOT re-run here, so it is recorded as the
# superseded pair rather than renumbered: the 74/75 pair predates the DT arms, the
# 50/51 pair before it predates the Case 13-17 platform-version arms, the 49/50 pair
# before that predates the Case-4 confinement guard, and the 44/45 pair before that
# predates .mode's three siblings. RE-MEASURED means exactly that: a half is re-run on
# the tree it is quoted against, never derived by adding the new arm count to the old
# total, because an arithmetic update cannot notice that a mutation stopped being
# caught. A half that has not been re-run is therefore said to predate the tree rather
# than being carried forward as if it had.
[ -f "${MODE_TEMPLATE}" ] \
  && report "mode template present (fixture precondition)" 1 \
  || report "mode template present (fixture precondition)" 0 "absent: ${MODE_TEMPLATE}"

# The same precondition for the other four cohort members. Their templates are a
# SEPARATE way for the same vacancy to arise -- install_mode_template_if_missing returns
# early per template, so a renamed deploy-check.mode.template leaves .mode's precondition
# green while deploy-check.mode's preserve assertion below passes for the wrong reason.
# One arm rather than four: this is a fixture-validity check, and it names the missing
# member in its detail, so attribution is preserved without four more output lines.
missing_tpl=""
for t in "${DCMODE_TEMPLATE}" "${GHLMODE_TEMPLATE}" "${OWGMODE_TEMPLATE}" "${AUTOMODE_TEMPLATE}"; do
  [ -f "${t}" ] || missing_tpl="${missing_tpl} $(basename "${t}")"
done
[ -z "${missing_tpl}" ] \
  && report "cohort mode templates present (fixture precondition)" 1 \
  || report "cohort mode templates present (fixture precondition)" 0 "absent:${missing_tpl}"

# ANTI-VACUITY FOR THE WHOLE COHORT. Every preserve assertion below is only meaningful
# while its seed differs from its own template default; if any pair collapses, that
# member's assertion passes under BOTH "preserved" and "overwritten" and measures nothing.
# The derivation above is built to guarantee this, but a guarantee that is never observed
# is indistinguishable from one that has quietly stopped holding -- so it is measured here
# rather than argued in the comment.
seed_collapse=""
check_seed_distinct() {   # <mode file> <template default> <derived seed>
  [ "$2" = "$3" ] && seed_collapse="${seed_collapse} $1(both='$2')"
  return 0
}
check_seed_distinct ".mode"               "${MODE_DEFAULT}"     "${MODE_SEED}"
check_seed_distinct "deploy-check.mode"   "${DCMODE_DEFAULT}"   "${DCMODE_SEED}"
check_seed_distinct ".gh-path-leak-mode"  "${GHLMODE_DEFAULT}"  "${GHLMODE_SEED}"
check_seed_distinct ".org-write-guard-mode" "${OWGMODE_DEFAULT}" "${OWGMODE_SEED}"
check_seed_distinct ".autonomy-mode"      "${AUTOMODE_DEFAULT}" "${AUTOMODE_SEED}"
[ -z "${seed_collapse}" ] \
  && report "every cohort seed DIFFERS from its own template default (AC-3)" 1 \
  || report "every cohort seed DIFFERS from its own template default (AC-3)" 0 \
       "collapsed:${seed_collapse} — preserve and overwrite leave identical bytes for these"

WS="${SBX}/ws1"; deploy_ws "${WS}"
# Seed the other four cohort members into THIS workspace only -- deliberately NOT into
# deploy_ws, which builds the fixture for every case in this file. In every OTHER case
# these four are legitimately absent, and that absence is what exercises
# install_mode_template_if_missing's INSTALL branch: the `cp` and the `rm-file` rollback op
# it records, which Cases 9d / 11 / 12 read. Seeding them globally would retire that
# coverage to buy nothing here, since the preserve contract is only asserted in this case.
printf '%s\n' "${DCMODE_SEED}"   > "${WS}/.claude/hooks/deploy-check.mode"
printf '%s\n' "${GHLMODE_SEED}"  > "${WS}/.claude/hooks/.gh-path-leak-mode"
printf '%s\n' "${OWGMODE_SEED}"  > "${WS}/.claude/hooks/.org-write-guard-mode"
printf '%s\n' "${AUTOMODE_SEED}" > "${WS}/.claude/hooks/.autonomy-mode"
printf '#!/bin/bash\n# STALE\nexit 0\n' > "${WS}/.claude/hooks/block-gh-path-leak.sh"   # stale
rm -f "${WS}/.claude/hooks/lib/positional-issueref.awk"                                 # never-deployed
rm -f "${WS}/.claude/hooks/lib/fragile-ref-patterns.sh"                                 # never-deployed
# make the stale hook look edited-from-baseline? No — record its baseline as the source SHA so
# it is treated as an unedited (old) platform copy and gets refreshed:
python3 - "${REPO_ROOT}" "${WS}/.claude/.workspace-setup.state" <<'PY'
import hashlib, json, glob, os, sys
repo, st = sys.argv[1], sys.argv[2]
d = json.load(open(st)); cs = d.get("hook_checksums", {})
# baseline for the stale hook == its (empty/absent) recorded value; leaving it as the source
# SHA makes target(stale) != baseline -> would PRESERVE. We want the "unedited old version"
# path, so record the STALE hook's baseline as the stale content's SHA:
p = os.path.join(os.path.dirname(st), "hooks", "block-gh-path-leak.sh")
cs["block-gh-path-leak.sh"] = hashlib.sha256(open(p, "rb").read()).hexdigest()
d["hook_checksums"] = cs; json.dump(d, open(st, "w"))
PY
OUT="$(refresh "${WS}")"
grep -q 'path_leak_scan_line' "${WS}/.claude/hooks/block-gh-path-leak.sh" && report "stale hook refreshed to source" 1 || report "stale hook refreshed to source" 0 "still stale"
[ -f "${WS}/.claude/hooks/lib/positional-issueref.awk" ] && report "never-deployed awk co-deployed" 1 || report "never-deployed awk co-deployed" 0
# Same assertion for the detector-constant lib. It is a SEPARATE named entry in
# setup-workspace.sh's co-deploy list, so the awk's presence proves nothing about it — and its
# absence is worse than the awk's: block-fragile-refs.sh reads EVERY pattern from this file, so
# a missing copy fails the hook CLOSED in enforce and blocks every durable-corpus write.
[ -f "${WS}/.claude/hooks/lib/fragile-ref-patterns.sh" ] && report "never-deployed detector constants co-deployed" 1 || report "never-deployed detector constants co-deployed" 0
# Third named entry. deploy_ws never seeds this one, so it is "never-deployed" in every
# workspace this file builds — and until now nothing here, in validate-install.sh, or in the
# refresh flow asserted it landed. All FOUR anchor-carrying hooks read it at startup and fail
# CLOSED without it, so its absence is the widest-blast-radius entry in the co-deploy list.
[ -f "${WS}/.claude/hooks/lib/command-position.awk" ] && report "never-deployed command-position.awk co-deployed" 1 || report "never-deployed command-position.awk co-deployed" 0
# Mode-file preserve cohort -- the enumeration this assertion's siblings owed, now paid.
# setup-workspace.sh installs FIVE mode defaults install-if-missing (.mode,
# deploy-check.mode, .gh-path-leak-mode, .org-write-guard-mode, .autonomy-mode) and
# --refresh-hooks routes through that same install path, so all five carry the identical
# preserve-vs-overwrite contract. Until #6111 only .mode was asserted, and three others appeared in this
# comment and nowhere else -- no preserve assertion in this suite or any other, so a
# regression clobbering an operator's chosen posture in any of them was undetectable.
# (Two of those three DO carry an assertion in test_install_end_to_end.sh, but of a
# DIFFERENT contract -- that a fresh install LANDS the template default -- which is
# satisfied precisely by the overwrite this cohort exists to forbid.)
#
# Each member carries its OWN named assertion below rather than one cohort arm, so a
# clobber is attributable to the file it happened to instead of reddening all five.
#
# STILL A PER-FILE ENUMERATION, and that is the known limitation -- the same shape as the
# co-deploy list noted at the top of this file. A mode template added in a later release
# is invisible here until someone adds its name; the durable remedy is a single assertion
# driven from the tracked mode-template set, tracked separately. A sixth tracked template,
# .verify-session-config-mode, has no install call site at all, so it carries no preserve
# contract to assert; that is a different defect and is likewise tracked separately.
[ "$(cat "${WS}/.claude/hooks/.mode")" = "${MODE_SEED}" ] \
  && report ".mode preserved (operator choice)" 1 \
  || report ".mode preserved (operator choice)" 0 \
       "seeded ${MODE_SEED}, found $(cat "${WS}/.claude/hooks/.mode"); template default is ${MODE_DEFAULT}"
[ "$(cat "${WS}/.claude/hooks/deploy-check.mode")" = "${DCMODE_SEED}" ] \
  && report "deploy-check.mode preserved (operator choice)" 1 \
  || report "deploy-check.mode preserved (operator choice)" 0 \
       "seeded ${DCMODE_SEED}, found $(cat "${WS}/.claude/hooks/deploy-check.mode"); template default is ${DCMODE_DEFAULT}"
[ "$(cat "${WS}/.claude/hooks/.gh-path-leak-mode")" = "${GHLMODE_SEED}" ] \
  && report ".gh-path-leak-mode preserved (operator choice)" 1 \
  || report ".gh-path-leak-mode preserved (operator choice)" 0 \
       "seeded ${GHLMODE_SEED}, found $(cat "${WS}/.claude/hooks/.gh-path-leak-mode"); template default is ${GHLMODE_DEFAULT}"
[ "$(cat "${WS}/.claude/hooks/.org-write-guard-mode")" = "${OWGMODE_SEED}" ] \
  && report ".org-write-guard-mode preserved (operator choice)" 1 \
  || report ".org-write-guard-mode preserved (operator choice)" 0 \
       "seeded ${OWGMODE_SEED}, found $(cat "${WS}/.claude/hooks/.org-write-guard-mode"); template default is ${OWGMODE_DEFAULT}"
[ "$(cat "${WS}/.claude/hooks/.autonomy-mode")" = "${AUTOMODE_SEED}" ] \
  && report ".autonomy-mode preserved (operator choice)" 1 \
  || report ".autonomy-mode preserved (operator choice)" 0 \
       "seeded ${AUTOMODE_SEED}, found $(cat "${WS}/.claude/hooks/.autonomy-mode"); template default is ${AUTOMODE_DEFAULT}"

printf '\nCase 4: operator-edited hook preserved (not clobbered)\n'
WS="${SBX}/ws2"; deploy_ws "${WS}"

# CONFINEMENT GUARD for the four cohort seeds written into ws1 above. Those writes
# are deliberately NOT in deploy_ws, because their ABSENCE everywhere else is what exercises
# install_mode_template_if_missing's INSTALL branch -- the `cp` and the `rm-file` rollback op
# Cases 9d / 11 / 12 consume. Until this arm, that rationale lived in a comment and was
# enforced by NOTHING. Both halves measured on the same tree rather than computed: WITHOUT
# this arm, moving the three writes into deploy_ws runs 74 passed / 0 failed with a
# BYTE-IDENTICAL arm list — the `[counts]` diagnostics DID shift (bundle 29 -> 32, removals
# 7 -> 4 and 8 -> 5, a drop of exactly the three) and nothing reads them, because every
# `[counts]` line is a bare printf and not a report. WITH this arm the same move runs
# 74 passed / 1 failed and exactly ONE arm changes: this one. That is the whole
# difference between a silent retirement and a named failure, and it is the same doctrine
# the AC-3 arm above states -- a guarantee that is never observed is indistinguishable from
# one that has quietly stopped holding.
#
# BOTH halves of that pair were measured on the 75-arm tree and are NOT re-run here; this
# tree delivers 77 arms unmutated (re-measured). The denominator is deliberately dropped
# from the sentence above rather than advanced to 77, because "exactly ONE arm changes" is
# the claim the mutation establishes and it holds at any arm count, whereas quoting a
# denominator the mutated halves were never measured against would assert a pair that was
# not observed. Per the RE-MEASURED rule stated at the Case 1-3 precondition, a half that
# has not been re-run is said to predate the tree, never renumbered to match it.
#
# The counterfactual half is re-measured by EXCISING this arm and applying the same move,
# not by subtracting one from the mutated total. Subtraction would report the number this
# arm's own absence is supposed to produce, which is the vacuity it exists to catch.
#
# SITED at the FIRST non-Case-1-3 workspace, so a retirement fails as early as it is
# observable and BEFORE this workspace's refresh consumes the state. The invariant is a
# property of deploy_ws rather than of Case 4, so any deploy_ws workspace would serve; this
# one is simply the earliest.
#
# SHAPE: the fixture-validity form the cohort precondition above uses -- one arm, offending
# member named in the detail -- plus the anti-vacuity form Case 9d uses. The anti-vacuity
# limb is load-bearing rather than decorative: "the others are absent" is satisfied EQUALLY by
# a deploy_ws that built nothing at all, so this asserts the one mode file deploy_ws IS
# contracted to seed (.mode) is present FIRST, and only then reads the others' absence.
seeded_cohort=""
for cm in deploy-check.mode .gh-path-leak-mode .org-write-guard-mode .autonomy-mode; do
  [ -e "${WS}/.claude/hooks/${cm}" ] && seeded_cohort="${seeded_cohort} ${cm}"
done
if [ ! -f "${WS}/.claude/hooks/.mode" ]; then
  report "cohort seeds confined to Case 1-3 (INSTALL branch stays live elsewhere)" 0 \
    "vacuity control: deploy_ws left no .mode in ${WS} — the workspace was not built, so the absence of the others proves nothing"
elif [ -z "${seeded_cohort}" ]; then
  report "cohort seeds confined to Case 1-3 (INSTALL branch stays live elsewhere)" 1
else
  report "cohort seeds confined to Case 1-3 (INSTALL branch stays live elsewhere)" 0 \
    "present before refresh:${seeded_cohort} — deploy_ws now seeds these, so install_mode_template_if_missing's INSTALL branch and the rm-file rollback op it records are no longer exercised outside Case 1-3"
fi

printf '\n# OPERATOR EDIT\n' >> "${WS}/.claude/hooks/block-egress.sh"   # diverge from recorded baseline
OUT="$(refresh "${WS}")"
if grep -q 'OPERATOR EDIT' "${WS}/.claude/hooks/block-egress.sh" && grep -q 'PRESERVED (operator-edited): block-egress.sh' <<<"${OUT}"; then
  report "operator-edited hook preserved + warned" 1
else report "operator-edited hook preserved + warned" 0 "edit was clobbered or not warned"; fi

printf '\nCase 5: true no-op emits ZERO REFRESHED (EX_NOCHANGE contract intact)\n'
WS="${SBX}/ws3"; deploy_ws "${WS}"
OUT="$(refresh "${WS}")"
n_ref="$(printf '%s' "${OUT}" | grep -c 'REFRESHED:')"
[ "${n_ref}" = "0" ] && report "no-op refresh emits 0 REFRESHED" 1 || report "no-op refresh emits 0 REFRESHED" 0 "got ${n_ref}"

printf '\nCase 6: --dry-run mutates nothing\n'
WS="${SBX}/ws4"; deploy_ws "${WS}"
printf '#!/bin/bash\n# STALE\nexit 0\n' > "${WS}/.claude/hooks/block-egress.sh"
before="$(sha "${WS}/.claude/hooks/block-egress.sh")"
OUT="$(refresh "${WS}" --dry-run)"
after="$(sha "${WS}/.claude/hooks/block-egress.sh")"
[ "${before}" = "${after}" ] && report "--dry-run performs no mutation" 1 || report "--dry-run performs no mutation" 0

printf '\nCase 7: non-existent workspace fails closed\n'
rc=0; bash "${SETUP}" --refresh-hooks --workspace-root "${SBX}/nonexistent" --source-repo "${REPO_ROOT}" --config-root "${CFGROOT}" >/dev/null 2>&1 || rc=$?
[ "${rc}" -ne 0 ] && report "missing workspace exits non-zero" 1 || report "missing workspace exits non-zero" 0 "exit ${rc}"

printf '\nCase 8: entrypoints carry +x; sourced libs need only be readable (#4449 AC-1 reframed)\n'
# The discriminator is doctor.sh check_hooks_runnable's (#302 / #1850): a co-deployed
# sourced lib (lib-*.sh, *-patterns.sh) is consumed with `. "$LIB"` under an
# `[ -r "$LIB" ]` guard — never executed — so it ships mode 644 BY DESIGN, and
# test_doctor.sh pins that mode as correct by seeding its fixture at 644. Asserting
# +x over a naive *.sh glob would FAIL a healthy install; that false positive is the
# defect #4449 actually carries.
WS="${SBX}/ws5"; deploy_ws "${WS}"
refresh "${WS}" >/dev/null 2>&1

# Shared detector: names every deployed hook ENTRYPOINT lacking +x, sourced libs exempt.
nonexec_entrypoints() {
  local d="$1" h out=""
  for h in "${d}"/*.sh; do
    [ -f "${h}" ] || continue
    case "$(basename "${h}")" in lib-*.sh|*-patterns.sh) continue ;; esac
    [ -x "${h}" ] || out="${out} $(basename "${h}")"
  done
  printf '%s' "${out}"
}

# POSITIVE ARM — after a refresh, every entrypoint carries +x.
ne="$(nonexec_entrypoints "${WS}/.claude/hooks")"
[ -z "${ne}" ] \
  && report "every deployed hook ENTRYPOINT carries +x after a refresh" 1 \
  || report "every deployed hook ENTRYPOINT carries +x after a refresh" 0 "non-exec:${ne}"

# SPECIFICITY ARM — a sourced lib really IS deployed at 644 here. Without this the
# positive arm could be passing because nothing is 644 at all, which would prove
# nothing about the exemption; the exemption would be untested, not satisfied.
if [ -f "${WS}/.claude/hooks/path-leak-patterns.sh" ] && [ ! -x "${WS}/.claude/hooks/path-leak-patterns.sh" ]; then
  report "specificity: a co-deployed sourced lib IS present at 644 (exemption is exercised)" 1
else
  report "specificity: a co-deployed sourced lib IS present at 644 (exemption is exercised)" 0 \
    "no non-executable sourced lib deployed — the exemption above is untested, not satisfied"
fi

# ANTI-VACUITY ARM — strip +x from one entrypoint; the detector MUST name it. An
# assertion never shown capable of failing is not evidence of anything.
chmod -x "${WS}/.claude/hooks/block-destructive.sh"
ne="$(nonexec_entrypoints "${WS}/.claude/hooks")"
case " ${ne} " in
  *" block-destructive.sh "*)
    report "anti-vacuity: the +x assertion DETECTS a stripped entrypoint bit" 1 ;;
  *)
    report "anti-vacuity: the +x assertion DETECTS a stripped entrypoint bit" 0 \
      "detector stayed silent on a stripped bit — the assertion above is vacuous" ;;
esac
chmod +x "${WS}/.claude/hooks/block-destructive.sh"

# READABILITY ARM — sourced libs carry no +x requirement, but they DO fail closed when
# unreadable (block-fragile-refs reads every pattern from one of them), so readability
# is the property that actually matters for this class.
unreadable=""
for l in "${WS}/.claude/hooks/lib/"*; do
  [ -f "${l}" ] || continue
  [ -r "${l}" ] || unreadable="${unreadable} $(basename "${l}")"
done
[ -z "${unreadable}" ] \
  && report "every sourced lib under hooks/lib/ is readable" 1 \
  || report "every sourced lib under hooks/lib/ is readable" 0 "unreadable:${unreadable}"

printf '\nCase 9: a missing shared-library SOURCE aborts + rolls back (PLANTED FAILURE)\n'
# The condition being planted is the one Stage 10 measured: hook entrypoints land, the
# shared library they load does not. Before this change the co-deploy WARNED and the
# install completed, leaving a bundle in which all four anchor-carrying hooks fail closed
# (412 of 871 assertions flip to deny, none to allow) with no backup and no rollback op.
#
# An abort that has never been observed aborting is indistinguishable from one that cannot
# abort, so the failure is planted here rather than reasoned about: a mirror of the source
# tree with exactly one file removed.
mk_src_mirror() {
  local dst="$1"
  mkdir -p "${dst}/core/hooks/lib" "${dst}/core/deploy/tools"
  cp "${REPO_ROOT}/core/CLAUDE.md.template" "${REPO_ROOT}/core/settings.json.template" "${dst}/core/"
  cp "${REPO_ROOT}/core/hooks/"*.sh "${dst}/core/hooks/"
  cp "${REPO_ROOT}/core/hooks/lib/"* "${dst}/core/hooks/lib/"
  cp "${REPO_ROOT}/core/hooks/".*.template "${dst}/core/hooks/" 2>/dev/null || true
  cp "${REPO_ROOT}/core/hooks/"*.template "${dst}/core/hooks/" 2>/dev/null || true
  cp "${REPO_ROOT}/core/deploy/tools/path-leak-patterns.sh" "${dst}/core/deploy/tools/" 2>/dev/null || true
  # The organization-scan core (its shell half came with hooks/lib/ above), and the organization
  # resolver set the refresh co-deploys into lib/ and then self-tests there: the resolver, the
  # two Python files it loads, and the schema its ownership-table arm reads.
  # Not optional, so no error is suppressed: without them the refresh exits 74 and the
  # control arm below reports the mirror unusable.
  mkdir -p "${dst}/core/schemas"
  cp "${REPO_ROOT}/core/deploy/tools/org-scan.py" \
     "${REPO_ROOT}/core/deploy/tools/resolve-path-organization.py" \
     "${REPO_ROOT}/core/deploy/tools/compose-portfolio.py" \
     "${REPO_ROOT}/core/deploy/tools/_frontmatter.py" "${dst}/core/deploy/tools/"
  cp "${REPO_ROOT}/core/schemas/entity-field-schemas.md" "${dst}/core/schemas/"
  cp "${REPO_ROOT}/core/deploy/lib-instance-path.sh" "${dst}/core/deploy/" 2>/dev/null || true
  cp "${REPO_ROOT}/.version" "${dst}/" 2>/dev/null || true
}
# CONTROL ARM FIRST. Run the UNMODIFIED mirror and require it to succeed. Without this,
# 9a's non-zero exit could be attributable to the mirror being an unusable source repo
# rather than to the missing library, and the whole case would prove nothing.
SRC_GOOD="${SBX}/src-good"; mk_src_mirror "${SRC_GOOD}"
WS="${SBX}/ws6a"; deploy_ws "${WS}"
rc=0
OUT="$(bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${SRC_GOOD}" --config-root "${CFGROOT}" 2>&1)" || rc=$?
if [ "${rc}" -eq 0 ] && [ -f "${WS}/.claude/hooks/lib/command-position.awk" ]; then
  report "9-control: the same mirror WITH the library refreshes cleanly (exit 0, library lands)" 1
else
  report "9-control: the same mirror WITH the library refreshes cleanly (exit 0, library lands)" 0 \
    "exit ${rc}; the sandbox mirror is not a working source repo, so the plant below proves nothing"
fi

# THE PLANT — the same mirror, one file removed.
SRC_BROKEN="${SBX}/src-broken"; mk_src_mirror "${SRC_BROKEN}"
rm -f "${SRC_BROKEN}/core/hooks/lib/command-position.awk"        # <-- the planted failure

WS="${SBX}/ws6"; deploy_ws "${WS}"
# Plant a STALE hook and record its baseline as the stale content, so the refresh classifies
# it as an unedited old platform copy and OVERWRITES it. Without an overwrite in flight there
# is nothing for the rollback to restore and the restore arm below would be vacuous.
printf '#!/bin/bash\n# STALE-FOR-ROLLBACK\nexit 0\n' > "${WS}/.claude/hooks/block-egress.sh"
python3 - "${WS}/.claude/.workspace-setup.state" <<'PY'
import hashlib, json, os, sys
st = sys.argv[1]
d = json.load(open(st)); cs = d.get("hook_checksums", {})
p = os.path.join(os.path.dirname(st), "hooks", "block-egress.sh")
cs["block-egress.sh"] = hashlib.sha256(open(p, "rb").read()).hexdigest()
d["hook_checksums"] = cs; json.dump(d, open(st, "w"))
PY
stale_sha="$(sha "${WS}/.claude/hooks/block-egress.sh")"
depresolve_sha_before="$(sha "${WS}/.claude/hooks/lib/dep-resolve.sh")"

rc=0
OUT="$(bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${SRC_BROKEN}" --config-root "${CFGROOT}" 2>&1)" || rc=$?

# 9a — the abort fires, AND it is THIS guard that fired.
#
# The old shape asserted only `rc != 0`, which attributes a failure to nothing. `exit 74`
# appears 11 times in setup-workspace.sh, so the exit CODE alone names no guard, and a bare
# non-zero is satisfied equally by three different states this arm must tell apart: the
# deliberate co-deploy abort, the Case-10 closure post-condition catching the SAME condition
# one step later, and an unrelated incidental failure.
#
# Measured, not reasoned about (#5663): with the co-deploy abort removed ENTIRELY — the exact
# regression this case exists to catch — the suite still reported 22 passed / 0 failed,
# because assert_hook_lib_closure independently exits 74 on the same input and held this arm
# green. Under a different mutation the arm passed on an incidental `cp` failure that exited 1.
#
# So the arm pins the two properties that are true ONLY of the co-deploy abort:
#   - its own refusal line. The closure backstop rolls back too, but says something else
#     ("Hook-library closure FAILED … rolling back to the pre-refresh bundle"), so this
#     string separates the guard from its backstop.
#   - exit 74 specifically, not merely non-zero. cleanup() skips rollback for 64/66/69/78,
#     so an abort that exited one of those would leave the half-refreshed bundle in place.
abort_sig='Refusing to leave the hook bundle in that state; rolling back.'
sig_seen=no; grep -qF "${abort_sig}" <<<"${OUT}" && sig_seen=yes
if [ "${rc}" -eq 74 ] && [ "${sig_seen}" = "yes" ]; then
  report "9a: the co-deploy guard ITSELF aborts the refresh (exit 74 + its own refusal)" 1
else
  report "9a: the co-deploy guard ITSELF aborts the refresh (exit 74 + its own refusal)" 0 \
    "exit ${rc}, co-deploy refusal seen=${sig_seen} — a bare non-zero is also produced by the closure backstop and by incidental failures, so it cannot attribute this abort"
fi

# 9b — the overwritten hook is RESTORED. This is the rollback limb Stage 10 could not
# validate: git revert restores the repo, it does not restore .claude/hooks/.
[ "$(sha "${WS}/.claude/hooks/block-egress.sh")" = "${stale_sha}" ] \
  && report "9b: the OVERWRITTEN hook is restored to its pre-refresh bytes" 1 \
  || report "9b: the OVERWRITTEN hook is restored to its pre-refresh bytes" 0 "hook left half-refreshed"

# 9c — the regression guard on the rollback VERB. Under the old unconditional `rm-file`,
# rolling back a partial refresh DELETED co-deployed libraries that were present and healthy
# beforehand — turning a partial refresh into the very denial storm the rollback exists to
# prevent. A pre-existing library must survive its own rollback.
if [ -r "${WS}/.claude/hooks/lib/dep-resolve.sh" ] && \
   [ "$(sha "${WS}/.claude/hooks/lib/dep-resolve.sh")" = "${depresolve_sha_before}" ]; then
  report "9c: rollback RESTORES a pre-existing shared lib (does not delete it)" 1
else
  report "9c: rollback RESTORES a pre-existing shared lib (does not delete it)" 0 \
    "a healthy pre-existing library did not survive the rollback"
fi

# 9d — the rollback REMOVES a library this refresh created (the `rm-file` limb).
#
# The old shape asserted the ABSENCE of command-position.awk in ws6 above, and was vacuous
# (#5663): deploy_ws never seeds that file and the plant deletes its only source, so the
# co-deploy aborts BEFORE the file is ever written and the postcondition is already true
# before the code under test runs. It passed in all five guard configurations measured —
# including one where rollback deleted files outright, and one where no rollback op was
# recorded at all. An assertion that holds equally under "rollback works", "rollback deletes
# everything" and "no rollback at all" is not measuring rollback.
#
# Seeding the file into ws6 does NOT repair it. Measured: with command-position.awk seeded
# into ws6, it is present before the refresh and still present after, because the abort fires
# before the co-deploy touches it. That is CORRECT — deleting an operator's healthy copy is
# the denial storm 9c exists to catch — so asserting its absence there would pin the
# regression as the expected result.
#
# The limb 9d was reaching for ("no partial library left behind") is record_write_rollback's
# rm-file branch: a target that did NOT exist pre-refresh is created, and the EXIT trap must
# undo the creation. Nothing else in this file covers it — 9b and 9c both cover restore-file.
# Observing it requires the file to actually BE created and then removed, so this arm uses its
# own workspace and a HEALTHY source (command-position.awk co-deploys normally) and triggers
# the abort one step later, with a deployed hook whose library nothing can satisfy.
#
# ANTI-VACUITY: the arm asserts the file WAS created, from the co-deploy's own INSTALLED line,
# BEFORE reading its absence. Without that the postcondition is satisfied equally by "never
# written at all" — which is precisely how the old arm passed.
WS="${SBX}/ws6d"; deploy_ws "${WS}"
printf '%s\n' '#!/bin/bash' 'readonly FAKE_LIB="${HOOK_DIR}/lib/no-such-lib.sh"' 'exit 0' \
  > "${WS}/.claude/hooks/zz-rollback-fixture.sh"
chmod +x "${WS}/.claude/hooks/zz-rollback-fixture.sh"
rc=0; OUT="$(refresh "${WS}")" || rc=$?
created=no; grep -qF 'INSTALLED: command-position.awk' <<<"${OUT}" && created=yes
left=no; [ -f "${WS}/.claude/hooks/lib/command-position.awk" ] && left=yes
if [ "${created}" = "yes" ] && [ "${rc}" -eq 74 ] && [ "${left}" = "no" ]; then
  report "9d: rollback REMOVES a library this refresh created (rm-file limb)" 1
else
  report "9d: rollback REMOVES a library this refresh created (rm-file limb)" 0 \
    "created=${created} exit=${rc} still-present=${left} — created=no would make the absence vacuous; still-present=yes means the creation was never undone"
fi

# 9e — the organization resolver's self-test fails the refresh, and only on its own cause.
#
# The refresh co-deploys the resolver, its two Python files and the schema into lib/, then runs
# the deployed resolver's --self-test. The plant is a mirror without the schema. The co-deploy
# only warns about it, and the closure post-condition passes, since no hook names the schema in
# lib/. The self-test then FAILs its ownership-table arm, and the refresh must exit 74 with the
# self-test's own refusal and that FAIL line, then roll back the resolver it created. Exit 74
# alone names no guard (see 9a).
#
# CONTROL: the same refresh from the full mirror exits 0 and prints the self-test's PASS line.
# Without it, 9e could pass on a flow that fails for another reason, and 9-control could pass
# on a flow that never calls the self-test.
SRC_NOSCHEMA="${SBX}/src-noschema"; mk_src_mirror "${SRC_NOSCHEMA}"
rm -f "${SRC_NOSCHEMA}/core/schemas/entity-field-schemas.md"        # <-- the planted failure
WS="${SBX}/ws6e-control"; deploy_ws "${WS}"
rc=0
OUT="$(bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${SRC_GOOD}" --config-root "${CFGROOT}" 2>&1)" || rc=$?
pass_seen=no; grep -qF 'Organization resolver self-test: PASS' <<<"${OUT}" && pass_seen=yes
if [ "${rc}" -eq 0 ] && [ "${pass_seen}" = "yes" ]; then
  report "9e-control: the full mirror refreshes and the resolver self-test reports PASS" 1
else
  report "9e-control: the full mirror refreshes and the resolver self-test reports PASS" 0 \
    "exit ${rc}, self-test PASS line seen=${pass_seen} — without it the plant below proves nothing"
fi
WS="${SBX}/ws6e"; deploy_ws "${WS}"
rc=0
OUT="$(bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${SRC_NOSCHEMA}" --config-root "${CFGROOT}" 2>&1)" || rc=$?
refusal_seen=no; grep -qF 'Organization resolver self-test FAILED' <<<"${OUT}" && refusal_seen=yes
arm_seen=no; grep -qF 'FAIL ownership-table' <<<"${OUT}" && arm_seen=yes
created=no; grep -qF 'INSTALLED: resolve-path-organization.py' <<<"${OUT}" && created=yes
left=no; [ -f "${WS}/.claude/hooks/lib/resolve-path-organization.py" ] && left=yes
if [ "${rc}" -eq 74 ] && [ "${refusal_seen}" = "yes" ] && [ "${arm_seen}" = "yes" ] \
   && [ "${created}" = "yes" ] && [ "${left}" = "no" ]; then
  report "9e: a deployed resolver whose self-test FAILs aborts the refresh (exit 74 + its refusal) and rolls back" 1
else
  report "9e: a deployed resolver whose self-test FAILs aborts the refresh (exit 74 + its refusal) and rolls back" 0 \
    "exit=${rc} refusal=${refusal_seen} ownership-table=${arm_seen} created=${created} still-present=${left}"
fi

# 9f — the deployed organization-scan core answers from where it landed. The scan core has no
# self-test, so this arm runs the DEPLOYED org-scan.py once, over a fixture workspace with two
# organizations and a tagged list, and requires the refusal only a working chain can give: the
# core, the resolver, its composer and its frontmatter reader, all found in lib/.
#
# PLANT: the same refresh from a mirror without org-scan.py. A hook names the file in the
# form the closure post-condition reads, so the refresh must exit 74 and NAME it.
WS="${SBX}/ws6f"; deploy_ws "${WS}"
rc=0
OUT="$(bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${SRC_GOOD}" --config-root "${CFGROOT}" 2>&1)" || rc=$?
mkdir -p "${SBX}/scan/projects/_config"
for _o in org-a org-b; do
  printf -- '---\nentity_type: Organization\norganization_id: %s\nlifecycle_state: active\n---\n' "${_o}" \
    > "${SBX}/scan/projects/_config/organization-${_o}.md"
done
printf '# protection: organization=org-a confidence=high\nOwn Entry\n# protection: organization=org-b confidence=high\nExample Client\n' \
  > "${SBX}/scan/needles.txt"
: > "${SBX}/scan/allow.txt"
row="$(printf 'a note about Example Client\n' | /usr/bin/python3 -E -s "${WS}/.claude/hooks/lib/org-scan.py" filing \
  --root "${SBX}/scan/projects" --workspace-root "${SBX}/scan" --needles "${SBX}/scan/needles.txt" \
  --allowlist "${SBX}/scan/allow.txt" --binding org-a --candidates 2 2>/dev/null | cut -f1-4)" || row="(no answer)"
want="$(printf 'always\tSEG-005\tcross-high\thigh')"
if [ "${rc}" -eq 0 ] && [ -f "${WS}/.claude/hooks/lib/org-scan.sh" ] && [ "${row}" = "${want}" ]; then
  report "9f: the deployed organization-scan core refuses another organization's entry" 1
else
  report "9f: the deployed organization-scan core refuses another organization's entry" 0 "exit=${rc} answer=${row}"
fi
SRC_NOSCAN="${SBX}/src-noscan"; mk_src_mirror "${SRC_NOSCAN}"
rm -f "${SRC_NOSCAN}/core/deploy/tools/org-scan.py"                  # <-- the planted failure
WS="${SBX}/ws6f-plant"; deploy_ws "${WS}"
rc=0
OUT="$(bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${SRC_NOSCAN}" --config-root "${CFGROOT}" 2>&1)" || rc=$?
named=no; grep -qE '^.*missing:.* org-scan\.py' <<<"${OUT}" && named=yes
if [ "${rc}" -eq 74 ] && [ "${named}" = "yes" ]; then
  report "9f-plant: a refresh without org-scan.py aborts (exit 74) and names it" 1
else
  report "9f-plant: a refresh without org-scan.py aborts (exit 74) and names it" 0 "exit=${rc} named=${named}"
fi

printf '\nCase 10: hook-library closure post-condition (PLANTED FAILURE + specificity)\n'
# The refresh flow is the only flow with no verification gate. The closure post-condition is
# the narrow one that matters: every library a DEPLOYED hook loads must be present. It is
# DERIVED from the deployed hooks rather than enumerated, so the plant is a deployed hook
# that declares a dependency nothing can satisfy.
WS="${SBX}/ws7"; deploy_ws "${WS}"
printf '%s\n' '#!/bin/bash' 'readonly FAKE_LIB="${HOOK_DIR}/lib/no-such-lib.sh"' 'exit 0' \
  > "${WS}/.claude/hooks/zz-fixture-dependent.sh"
chmod +x "${WS}/.claude/hooks/zz-fixture-dependent.sh"
rc=0; OUT="$(refresh "${WS}")" || rc=$?

# 10a — the post-condition detects the unsatisfiable dependency.
[ "${rc}" -ne 0 ] \
  && report "10a: closure post-condition FAILS the refresh on a missing library (exit ${rc})" 1 \
  || report "10a: closure post-condition FAILS the refresh on a missing library" 0 \
     "refresh completed with a deployed hook whose library is absent"

# 10b — and NAMES it, so the failure is actionable rather than a bare non-zero.
case "${OUT}" in
  *no-such-lib.sh*) report "10b: the failure NAMES the missing library" 1 ;;
  *) report "10b: the failure NAMES the missing library" 0 "exit was non-zero for some other reason" ;;
esac

# 10c — SPECIFICITY. Remove the planted dependent and the same refresh must PASS. Without
# this arm 10a could be passing because the refresh fails for an unrelated reason, which
# would prove nothing about the post-condition.
rm -f "${WS}/.claude/hooks/zz-fixture-dependent.sh"
rc=0; OUT="$(refresh "${WS}")" || rc=$?
[ "${rc}" -eq 0 ] \
  && report "10c: specificity — the same workspace PASSES once the dependent is removed" 1 \
  || report "10c: specificity — the same workspace PASSES once the dependent is removed" 0 \
     "refresh still fails; 10a is not attributable to the closure check"

# 10d — the check reports itself, and reports a NON-ZERO required set. An empty derived set
# would make the PASS vacuous, so the post-condition treats zero as a failed probe rather
# than a clean result; assert the healthy path really did measure something.
case "${OUT}" in
  *"Hook-library closure: PASS"*)
    case "${OUT}" in
      *"(0 required"*) report "10d: the PASS is measured, not vacuous (non-zero required set)" 0 "derived set was empty" ;;
      *) report "10d: the PASS is measured, not vacuous (non-zero required set)" 1 ;;
    esac ;;
  *) report "10d: the PASS is measured, not vacuous (non-zero required set)" 0 "no closure PASS line emitted" ;;
esac

printf '\nCase 11: DURABLE rollback substrate — survives success AND untrapped kill (#5662)\n'
# The in-run ledger (Cases 9a-9d) lives in SESSION_TMPDIR and dies with the run, so it covers
# in-run failure ONLY. Case 11 exercises the substrate that outlives the run, and every arm
# below is written so that it is FALSE before the code under test runs and TRUE after — the
# vacuity defect #5663 found in the old 9d.

gens_in() { ls -1 "$1/hook-bundle-backups" 2>/dev/null | grep -E '^[0-9]{8}T[0-9]{6}Z-[0-9]+$' | sort; }
latest_gen_in() { gens_in "$1" | tail -n 1; }

# --- 11-control: a refresh CREATES a durable generation, and the store was empty first.
# Without the emptiness pre-check, "a generation exists" is satisfied by one left behind by
# an earlier case in this file, and the arm would measure nothing.
CFG11="${SBX}/cfg11"; mkdir -p "${CFG11}"
pre_gens="$(gens_in "${CFG11}" | wc -l | tr -d ' ')"
WS="${SBX}/ws11"; deploy_ws "${WS}"
printf '#!/bin/bash\n# STALE-11\nexit 0\n' > "${WS}/.claude/hooks/block-egress.sh"
python3 - "${WS}/.claude/.workspace-setup.state" <<'PY'
import hashlib, json, os, sys
st = sys.argv[1]
d = json.load(open(st)); cs = d.get("hook_checksums", {})
p = os.path.join(os.path.dirname(st), "hooks", "block-egress.sh")
cs["block-egress.sh"] = hashlib.sha256(open(p, "rb").read()).hexdigest()
d["hook_checksums"] = cs; json.dump(d, open(st, "w"))
PY
pre_sha11="$(sha "${WS}/.claude/hooks/block-egress.sh")"
pre_n11="$(n_bundle_files "${WS}/.claude/hooks")"
rc=0; OUT="$(bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11}" 2>&1)" || rc=$?
post_gens="$(gens_in "${CFG11}" | wc -l | tr -d ' ')"
gen11="$(latest_gen_in "${CFG11}")"
if [ "${pre_gens}" = "0" ] && [ "${rc}" -eq 0 ] && [ "${post_gens}" = "1" ]; then
  report "11-control: a successful refresh creates exactly 1 durable generation (0 -> 1)" 1
else
  report "11-control: a successful refresh creates exactly 1 durable generation (0 -> 1)" 0 \
    "pre=${pre_gens} exit=${rc} post=${post_gens} — pre must be 0 or the arm is vacuous"
fi
printf '    [counts] pre-refresh bundle=%s file(s); durable generation=%s\n' "${pre_n11}" "${gen11:-none}"

# --- 11-order: the capture PRECEDES the first write. This is the property that makes an
# untrapped kill survivable at all: if the snapshot were taken after the hooks were copied,
# a kill inside the window would still have nothing to restore from.
first_snap="$(grep -n -m1 'DURABLE SNAPSHOT:' <<<"${OUT}" | cut -d: -f1)"
first_write="$(grep -nE -m1 'REFRESHED:|INSTALLED:' <<<"${OUT}" | cut -d: -f1)"
if [ -n "${first_snap}" ] && [ -n "${first_write}" ] && [ "${first_snap}" -lt "${first_write}" ]; then
  report "11-order: the durable capture is emitted BEFORE the first bundle write" 1
else
  report "11-order: the durable capture is emitted BEFORE the first bundle write" 0 \
    "snapshot-line=${first_snap:-none} first-write-line=${first_write:-none}"
fi

# --- 11a (AC-1): roll back AFTER a refresh that already SUCCEEDED.
# cleanup() has run with INSTALL_COMPLETE=1, so every in-run pre-write backup is gone. This
# is the shape the ledger structurally cannot cover.
post_sha11="$(sha "${WS}/.claude/hooks/block-egress.sh")"
if [ "${post_sha11}" != "${pre_sha11}" ]; then
  report "11a-pre: the refresh actually CHANGED the hook (so the rollback has work to do)" 1
else
  report "11a-pre: the refresh actually CHANGED the hook (so the rollback has work to do)" 0 \
    "hook unchanged — the restore arm below would be vacuous"
fi
rc=0; ROUT="$(bash "${SETUP}" --restore-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11}" 2>&1)" || rc=$?
back_sha11="$(sha "${WS}/.claude/hooks/block-egress.sh")"
post_n11="$(n_bundle_files "${WS}/.claude/hooks")"
if [ "${rc}" -eq 0 ] && [ "${back_sha11}" = "${pre_sha11}" ]; then
  report "11a (AC-1): a SUCCEEDED refresh is rolled back from the durable snapshot" 1
else
  report "11a (AC-1): a SUCCEEDED refresh is rolled back from the durable snapshot" 0 \
    "exit=${rc}; hook did not return to its pre-refresh bytes"
fi
printf '    [counts] %s\n' "$(printf '%s\n' "${ROUT}" | grep -E 'RESTORED:|REMOVED \(' | tr '\n' ' ')"

# --- 11b (AC-2): an UNTRAPPED KILL leaves a recoverable state.
# Two properties, measured separately.
#   11b-1: the store SURVIVES SIGKILL. The refresh is backgrounded and killed with -9 once its
#          generation is on disk; -9 runs no EXIT trap, so nothing cleans up after it.
#   11b-2: recovery from the exact damaged state that window leaves (hooks new, library
#          absent) succeeds, with counts.
CFG11B="${SBX}/cfg11b"; mkdir -p "${CFG11B}"
WS="${SBX}/ws11b"; deploy_ws "${WS}"
bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11B}" >/dev/null 2>&1 &
bg_pid=$!
i=0; gen11b=""
while [ "${i}" -lt 4000 ]; do
  gen11b="$(latest_gen_in "${CFG11B}")"
  [ -n "${gen11b}" ] && break
  i=$((i + 1))
done
kill -9 "${bg_pid}" 2>/dev/null
wait "${bg_pid}" 2>/dev/null
# The generation must be on disk AND complete after a kill that ran no trap.
man11b="${CFG11B}/hook-bundle-backups/${gen11b}/MANIFEST.tsv"
if [ -n "${gen11b}" ] && [ -s "${man11b}" ]; then
  n_man11b="$(wc -l < "${man11b}" | tr -d ' ')"
  report "11b-1 (AC-2): the durable generation survives SIGKILL (no EXIT trap ran)" 1
else
  n_man11b=0
  report "11b-1 (AC-2): the durable generation survives SIGKILL (no EXIT trap ran)" 0 \
    "generation=${gen11b:-none} manifest=${man11b}"
fi
printf '    [counts] generation %s carries %s manifested file(s) after SIGKILL\n' "${gen11b:-none}" "${n_man11b}"

# 11b-2 — reproduce the hooks-copied / library-absent state the window leaves, then recover.
# This is the state Stage 10 measured at 412/871 assertions flipping to deny, in which an
# agent's own shell calls are denied and nothing can self-repair.
rm -rf "${WS}/.claude/hooks/lib"
damaged_n="$(n_bundle_files "${WS}/.claude/hooks")"
lib_before="$([ -d "${WS}/.claude/hooks/lib" ] && echo present || echo absent)"
rc=0; ROUT="$(bash "${SETUP}" --restore-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11B}" 2>&1)" || rc=$?
recovered_n="$(n_bundle_files "${WS}/.claude/hooks")"
lib_after="$([ -d "${WS}/.claude/hooks/lib" ] && echo present || echo absent)"
if [ "${lib_before}" = "absent" ] && [ "${rc}" -eq 0 ] && [ "${lib_after}" = "present" ] && [ "${recovered_n}" = "${n_man11b}" ]; then
  report "11b-2 (AC-2): the hooks-new/library-absent state is recovered from the durable snapshot" 1
else
  report "11b-2 (AC-2): the hooks-new/library-absent state is recovered from the durable snapshot" 0 \
    "lib before=${lib_before} after=${lib_after} exit=${rc} recovered=${recovered_n} expected=${n_man11b}"
fi
printf '    [counts] damaged=%s file(s) -> recovered=%s file(s) (manifest=%s)\n' "${damaged_n}" "${recovered_n}" "${n_man11b}"

# --- 11c (AC-3): the restore REMOVES a file the restored generation does not carry.
# ANTI-VACUITY is the whole point here: the arm asserts the file is PRESENT before the
# restore. Asserting only its absence afterwards passes equally when it was never created.
CFG11C="${SBX}/cfg11c"; mkdir -p "${CFG11C}"
WS="${SBX}/ws11c"; deploy_ws "${WS}"
rc=0; bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11C}" >/dev/null 2>&1 || rc=$?
# A file introduced AFTER the snapshot — the "release-added file" `cp -R` would leave behind.
printf '# added by a later release\n' > "${WS}/.claude/hooks/lib/zz-release-added.sh"
added_before="$([ -f "${WS}/.claude/hooks/lib/zz-release-added.sh" ] && echo present || echo absent)"
keeper_sha="$(sha "${WS}/.claude/hooks/lib/dep-resolve.sh")"
rc=0; ROUT="$(bash "${SETUP}" --restore-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11C}" 2>&1)" || rc=$?
added_after="$([ -f "${WS}/.claude/hooks/lib/zz-release-added.sh" ] && echo present || echo absent)"
if [ "${added_before}" = "present" ] && [ "${rc}" -eq 0 ] && [ "${added_after}" = "absent" ]; then
  report "11c (AC-3): the restore REMOVES a release-added file (present before, absent after)" 1
else
  report "11c (AC-3): the restore REMOVES a release-added file (present before, absent after)" 0 \
    "before=${added_before} exit=${rc} after=${added_after} — before=absent makes this vacuous"
fi
# SPECIFICITY — removal is targeted, not a wipe: a file the manifest DOES carry survives, byte-identical.
if [ -f "${WS}/.claude/hooks/lib/dep-resolve.sh" ] && [ "$(sha "${WS}/.claude/hooks/lib/dep-resolve.sh")" = "${keeper_sha}" ]; then
  report "11c-specificity: a manifested file SURVIVES the same restore, byte-identical" 1
else
  report "11c-specificity: a manifested file SURVIVES the same restore, byte-identical" 0 \
    "the removal pass is deleting manifested files — that is a wipe, not a restore"
fi
printf '    [counts] %s\n' "$(printf '%s\n' "${ROUT}" | grep -E 'RESTORED:|REMOVED \(' | tr '\n' ' ')"

# --- 11d: MUTATION — the capture's zero-file FAILED-PROBE guard.
# A guard that has not been watched firing is not accepted as working. `exit 74` appears many
# times in setup-workspace.sh, so the arm pins the guard's OWN message, not the exit code.
CFG11D="${SBX}/cfg11d"; mkdir -p "${CFG11D}"
WS="${SBX}/ws11d"; mkdir -p "${WS}/.claude/hooks"          # an EMPTY bundle — the plant
rc=0; OUT="$(bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11D}" 2>&1)" || rc=$?
if grep -qF 'manifested ZERO files' <<<"${OUT}" && [ "${rc}" -eq 74 ]; then
  report "11d MUTATION: the zero-file capture guard FIRES on an empty bundle (own message + 74)" 1
else
  report "11d MUTATION: the zero-file capture guard FIRES on an empty bundle (own message + 74)" 0 \
    "exit=${rc}; guard message not seen — a bare non-zero here is also produced by other guards"
fi
# and it leaves NO half-written generation behind.
n_d="$(gens_in "${CFG11D}" | wc -l | tr -d ' ')"
[ "${n_d}" = "0" ] \
  && report "11d: the failed capture records no generation (no half-written snapshot)" 1 \
  || report "11d: the failed capture records no generation (no half-written snapshot)" 0 "found ${n_d}"

# --- 11e: MUTATION — the restore's N/N verification guard.
# Corrupt one file INSIDE a captured generation so the bytes the restore lays down no longer
# match the manifest sha. The restore must refuse rather than report a green recovery.
CFG11E="${SBX}/cfg11e"; mkdir -p "${CFG11E}"
WS="${SBX}/ws11e"; deploy_ws "${WS}"
bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11E}" >/dev/null 2>&1
gen11e="$(latest_gen_in "${CFG11E}")"
# CONTROL ARM FIRST — the untouched generation restores cleanly. Without it, the failure
# below could be attributable to the generation being unusable rather than to the corruption.
# The generation is named EXPLICITLY: a restore takes its own snapshot first, so "newest"
# after the control run is the control's own snapshot, not gen11e — naming it is what keeps
# the plant and the control pointed at the same bytes.
rc=0; bash "${SETUP}" --restore-hooks "${gen11e}" --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11E}" >/dev/null 2>&1 || rc=$?
[ "${rc}" -eq 0 ] \
  && report "11e-control: the UNCORRUPTED generation restores cleanly (exit 0)" 1 \
  || report "11e-control: the UNCORRUPTED generation restores cleanly (exit 0)" 0 "exit ${rc}"
# THE PLANT — same generation, one file's bytes changed, manifest left alone.
printf 'corrupted\n' > "${CFG11E}/hook-bundle-backups/${gen11e}/bundle/lib/dep-resolve.sh"
rc=0; OUT="$(bash "${SETUP}" --restore-hooks "${gen11e}" --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11E}" 2>&1)" || rc=$?
if grep -qF 'RESTORE INCOMPLETE' <<<"${OUT}" && [ "${rc}" -eq 74 ]; then
  report "11e MUTATION: the restore's N/N verification FIRES on a corrupted generation" 1
else
  report "11e MUTATION: the restore's N/N verification FIRES on a corrupted generation" 0 \
    "exit=${rc}; 'RESTORE INCOMPLETE' not seen — the restore reported success over bytes that do not match"
fi

# --- 11g: MUTATION — the workspace-binding guard.
# Found by this suite (#5662): before the guard, a restore run against a config root holding
# ANOTHER workspace's generations laid that foreign bundle down and reported "27/27 verified
# identical", because the manifest verification is self-consistent and cannot notice the
# snapshot belongs elsewhere. CONTROL first, then the plant.
CFG11G="${SBX}/cfg11g"; mkdir -p "${CFG11G}"
WS_A="${SBX}/ws11g-a"; deploy_ws "${WS_A}"
WS_B="${SBX}/ws11g-b"; deploy_ws "${WS_B}"
bash "${SETUP}" --refresh-hooks --workspace-root "${WS_A}" --source-repo "${REPO_ROOT}" --config-root "${CFG11G}" >/dev/null 2>&1
gen11g="$(latest_gen_in "${CFG11G}")"
# CONTROL — restoring that generation into its OWN workspace succeeds.
rc=0; bash "${SETUP}" --restore-hooks "${gen11g}" --workspace-root "${WS_A}" --source-repo "${REPO_ROOT}" --config-root "${CFG11G}" >/dev/null 2>&1 || rc=$?
[ "${rc}" -eq 0 ] \
  && report "11g-control: a generation restores into the workspace it came FROM" 1 \
  || report "11g-control: a generation restores into the workspace it came FROM" 0 "exit ${rc}"
# THE PLANT — same generation, different workspace.
rc=0; OUT="$(bash "${SETUP}" --restore-hooks "${gen11g}" --workspace-root "${WS_B}" --source-repo "${REPO_ROOT}" --config-root "${CFG11G}" 2>&1)" || rc=$?
if grep -qF 'captured from a DIFFERENT workspace' <<<"${OUT}" && [ "${rc}" -eq 66 ]; then
  report "11g MUTATION: a FOREIGN generation is refused (own message + 66)" 1
else
  report "11g MUTATION: a FOREIGN generation is refused (own message + 66)" 0 \
    "exit=${rc}; guard message not seen — a foreign hook bundle would be importable"
fi

# --- 11h: a half-written capture is INVISIBLE to the selector.
# The SIGKILL arm (11b-1) originally failed because a directory-first scheme published the
# generation name before the manifest existed, so the selector picked an empty shell. The
# staging name must not be selectable.
CFG11H="${SBX}/cfg11h"; mkdir -p "${CFG11H}/hook-bundle-backups"
mkdir -p "${CFG11H}/hook-bundle-backups/20260101T000000Z-999.partial/bundle"
sel11h="$(latest_gen_in "${CFG11H}")"
[ -z "${sel11h}" ] \
  && report "11h: a .partial staging dir is NOT selectable as a generation" 1 \
  || report "11h: a .partial staging dir is NOT selectable as a generation" 0 "selector returned ${sel11h}"

# --- 11f: retention is BOUNDED, and bounded selectively.
# HOOK_BACKUP_RETAIN generations are kept; the oldest is evicted, and a directory that is not
# a generation is left alone (the store is never blind-rm'd).
CFG11F="${SBX}/cfg11f"; mkdir -p "${CFG11F}"
WS="${SBX}/ws11f"; deploy_ws "${WS}"
mkdir -p "${CFG11F}/hook-bundle-backups"
printf 'operator parked this here\n' > "${CFG11F}/hook-bundle-backups/NOTES.txt"
i=0
while [ "${i}" -lt 7 ]; do
  bash "${SETUP}" --refresh-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG11F}" >/dev/null 2>&1
  i=$((i + 1))
done
n_f="$(gens_in "${CFG11F}" | wc -l | tr -d ' ')"
if [ "${n_f}" = "5" ]; then
  report "11f: retention BOUNDS the store at 5 generations after 7 refreshes" 1
else
  report "11f: retention BOUNDS the store at 5 generations after 7 refreshes" 0 "found ${n_f}"
fi
[ -f "${CFG11F}/hook-bundle-backups/NOTES.txt" ] \
  && report "11f-specificity: pruning leaves a NON-generation entry untouched (no blind rm)" 1 \
  || report "11f-specificity: pruning leaves a NON-generation entry untouched (no blind rm)" 0 \
     "the prune deleted an entry it did not create"
printf '    [counts] 7 refreshes -> %s generation(s) retained (bound = 5)\n' "${n_f}"


printf '\nCase 12: rebootstrap captures a durable snapshot BEFORE rewriting the bundle (#5669)\n'
# refresh_hooks_flow was the only capture-bearing write path #5662 covered. rebootstrap also
# calls install_hooks, and it is the flow a plain re-run over a HEALTHY workspace routes to --
# so it is the path most likely to overwrite a live bundle, and it had no capture at all.
# Nothing in this file exercised rebootstrap before this case, which is why that survived.
CFG12="${SBX}/cfg12"; mkdir -p "${CFG12}"
pre_gens12="$(gens_in "${CFG12}" | wc -l | tr -d ' ')"
WS="${SBX}/ws12"; deploy_ws "${WS}"
# Unlike --refresh-hooks, rebootstrap resolves the full operator token set and PROMPTS for any
# it cannot find. With no operator.toml under CFG12 the run dies on "Prompt input failed
# (stdin closed?)" before install_hooks is ever reached -- observed, and the reason this arm
# needs a fixture identity where the refresh arms do not. Values are deliberately synthetic:
# this file ships in a public repository.
{
  printf '[meta]\nschema_version = 1\n\n[identity]\n'
  printf 'operator_name = "Test Operator"\n'
  printf 'operator_email = "operator@example.invalid"\n'
  printf 'operator_git_email = "operator@example.invalid"\n'
  printf 'operator_github = "example-operator"\n'
  printf 'operator_phone = ""\n'
  printf 'operator_role_title = "Test Role"\n'
  printf 'operator_organization = "Example Org"\n\n[paths]\n'
  printf 'claude_workspace_root = "%s"\n' "${WS}"
  printf 'operator_homedir_path = "%s"\n' "${SBX}/home12"
  printf 'cowork_install_path = "%s"\n' "${SBX}/cowork12"
} > "${CFG12}/operator.toml"
# Route the dispatcher to rebootstrap. It picks that branch only for a state file whose schema
# matches AND whose verification_passed is true -- i.e. what an already-installed, healthy
# workspace looks like. Anything else lands on fresh-install or guided recovery, and this arm
# would then be measuring a different flow entirely.
python3 - "${WS}/.claude/.workspace-setup.state" <<'PY'
import json, sys
st = sys.argv[1]
d = json.load(open(st))
d["schema_version"] = "1.0"
d["verification_passed"] = True
json.dump(d, open(st, "w"))
PY
pre_n12="$(n_bundle_files "${WS}/.claude/hooks")"
# Bytes of a hook as they stand BEFORE rebootstrap runs. This -- not the post-rebootstrap
# value -- is what a restore must return, because the capture is taken before the first write.
pre_sha_egress12="$(sha "${WS}/.claude/hooks/block-egress.sh")"
rc12=0
# --non-interactive resolves every token from its declared default instead of prompting.
# Required here: [OPERATOR_PROJECT_NAME] is not an operator.toml field at all, and an
# operator_phone set to "" is read as unset, so even a complete fixture still blocks on a
# prompt. No flag is passed to the refresh arms because that path resolves no tokens.
OUT12="$(bash "${SETUP}" --non-interactive --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG12}" 2>&1)" || rc12=$?
post_gens12="$(gens_in "${CFG12}" | wc -l | tr -d ' ')"
post_n12="$(n_bundle_files "${WS}/.claude/hooks")"
mode12="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("install_mode",""))' "${WS}/.claude/.workspace-setup.state" 2>/dev/null || true)"

# --- 12-mode: the anti-vacuity control. If the dispatcher did not actually route to
# rebootstrap, every arm below is measuring some other flow and proves nothing about #5669.
if [ "${mode12}" = "rebootstrapped" ]; then
  report "12-mode: the run actually routed to rebootstrap (not fresh-install or recovery)" 1
else
  report "12-mode: the run actually routed to rebootstrap (not fresh-install or recovery)" 0 \
    "install_mode=${mode12:-unset} exit=${rc12} -- the arms below are vacuous unless this is rebootstrapped"
  # A failing anti-vacuity control has to say WHY, or the next reader re-derives it from
  # scratch. Print the run's own tail rather than making them reproduce the invocation.
  printf '         --- rebootstrap run tail ---\n'
  printf '%s\n' "${OUT12}" | tail -n 12 | sed 's/^/         | /'
fi

# --- 12-control: a rebootstrap over a healthy workspace deposits exactly one generation.
# pre must be 0 or the count proves nothing about THIS run.
if [ "${pre_gens12}" = "0" ] && [ "${post_gens12}" = "1" ]; then
  report "12-control: rebootstrap creates exactly 1 durable generation (0 -> 1)" 1
else
  report "12-control: rebootstrap creates exactly 1 durable generation (0 -> 1)" 0 \
    "pre=${pre_gens12} post=${post_gens12} exit=${rc12} -- pre must be 0 or the arm is vacuous"
fi

# --- 12-order: the capture PRECEDES the first bundle write, the same property Case 11 pins
# for the refresh flow. A capture taken after install_hooks would leave an untrapped kill
# inside the write window with nothing to restore from, which is the whole point of #5669.
snap12="$(grep -n -m1 'DURABLE SNAPSHOT:' <<<"${OUT12}" | cut -d: -f1)"
write12="$(grep -nE -m1 'REFRESHED:|INSTALLED:' <<<"${OUT12}" | cut -d: -f1)"
if [ -n "${snap12}" ] && [ -n "${write12}" ] && [ "${snap12}" -lt "${write12}" ]; then
  report "12-order: rebootstrap emits the durable capture BEFORE its first bundle write" 1
else
  report "12-order: rebootstrap emits the durable capture BEFORE its first bundle write" 0 \
    "snapshot-line=${snap12:-none} first-write-line=${write12:-none} exit=${rc12}"
fi
printf '    [counts] pre-rebootstrap bundle=%s file(s); post=%s; generation=%s\n' \
  "${pre_n12}" "${post_n12}" "$(latest_gen_in "${CFG12}")"

# --- 12a (AC-2): the captured generation is actually RECOVERABLE. Capture plus correct
# ordering still proves nothing if the snapshot cannot be restored from -- that is the
# difference between a backup and a directory of files. Damage the rebootstrapped bundle,
# then recover from the generation rebootstrap itself deposited.
# The generation holds the PRE-rebootstrap bundle, so a correct restore lands on pre_n12
# files and the pre-rebootstrap bytes -- NOT on the post-rebootstrap state. Asserting the
# post-state here would pass only if the capture had been taken AFTER the write, which is
# precisely the defect #5669 exists to prevent. Observed 34 -> 33 -> 27 while getting this
# expectation backwards.
dmg12="${WS}/.claude/hooks/block-egress.sh"
printf '#!/bin/bash\n# DAMAGED-12\nexit 0\n' > "${dmg12}"
rm -f "${WS}/.claude/hooks/lib/positional-issueref.awk"
dmg_n12="$(n_bundle_files "${WS}/.claude/hooks")"
rc12r=0
bash "${SETUP}" --restore-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFG12}" >/dev/null 2>&1 || rc12r=$?
rec_n12="$(n_bundle_files "${WS}/.claude/hooks")"
rec_sha12="$(sha "${dmg12}")"
if [ "${dmg_n12}" -lt "${post_n12}" ]; then
  report "12a-pre: the damage actually removed a file (so recovery has work to do)" 1
else
  report "12a-pre: the damage actually removed a file (so recovery has work to do)" 0 \
    "post=${post_n12} damaged=${dmg_n12} -- the recovery arm below would be vacuous"
fi
if [ "${rc12r}" -eq 0 ] && [ "${rec_n12}" = "${pre_n12}" ] && [ "${rec_sha12}" = "${pre_sha_egress12}" ]; then
  report "12a (AC-2): a damaged bundle is recovered to its PRE-rebootstrap state" 1
else
  report "12a (AC-2): a damaged bundle is recovered to its PRE-rebootstrap state" 0 \
    "exit=${rc12r} files ${dmg_n12}->${rec_n12} (expected ${pre_n12}); bytes restored=$([ "${rec_sha12}" = "${pre_sha_egress12}" ] && echo yes || echo no)"
fi
printf '    [counts] rebootstrapped=%s file(s) -> damaged=%s -> recovered=%s\n' \
  "${post_n12}" "${dmg_n12}" "${rec_n12}"

# ============================================================================
# Cases 13-16 (#5251) — the PLATFORM-VERSION axis.
#
# WHY THESE FIXTURES DID NOT EXIST. Every workspace above is built by deploy_ws, which
# records baseline = source SHA for every hook. With deployed also equal to source, every
# hook returns via the `source_sha = target_sha` arm and the REFRESH_HOOKS block is never
# entered at all. The two cases that do reach it (Case 1-3, Case 9/11) plant baseline =
# DEPLOYED, which is the REFRESHABLE case -- not the latch. So no arm in this file, before
# these, exercised a latched baseline, and none ran two refreshes against a fixture that
# could reach the preserve branch.
#
# THE TWO FIXTURES:
#   L (latched) — deployed content is a REAL historical revision of the hook's own source
#                 path, and the recorded baseline is a THIRD value matching neither
#                 deployed nor source. This is the genuine reported defect.
#   E (edited)  — an operator marker appended to a hook, baseline left at the source SHA.
#                 The content is in NO commit, which is what makes it a real edit.
# The distinction between L and E IS the discriminator; an assertion on either alone is
# satisfied by a publisher that always refreshes, or always preserves.
# ============================================================================

# THE FIXTURE ENUMERATES HISTORY WITH THE PUBLISHER'S OWN FUNCTION, not a second copy of it.
# plant_historical used to pick its revision with a plain `git log`, while the publisher
# searched with `git log --follow`. Those are two different lists: plain log lists a merge
# whose content exists only at that merge, and --follow lists no merge at all. So the fixture
# could plant a version the publisher was structurally unable to find, and an arm failed for
# a reason none of them named. hook_history_revs is read out of setup-workspace.sh and
# defined here, so the revision the fixture plants comes from the same list the publisher
# searches, and the two cannot drift apart again.
#
# The extraction is the one idiom this tree already uses to call a script's function without
# running the script: a top-level `name() {` ... `}` range, evaluated in this shell. It is
# asserted rather than assumed: an extraction that matched nothing would leave no function
# behind, and every historical arm would then fail for an unnamed reason.
HIST_REVS_FN="$(sed -n '/^hook_history_revs() {$/,/^}$/p' "${SETUP}")"
eval "${HIST_REVS_FN}"
if declare -F hook_history_revs >/dev/null 2>&1; then
  report "hist-enum: the publisher's history enumeration (hook_history_revs) is read from setup-workspace.sh" 1
else
  report "hist-enum: the publisher's history enumeration (hook_history_revs) is read from setup-workspace.sh" 0 \
    "no top-level hook_history_revs() in ${SETUP} — plant_historical has nothing to enumerate with, and Cases 13-15 and 18 cannot mean what they claim"
fi

# plant_historical <ws> <hook-basename> — overwrite the DEPLOYED hook with a real historical
# revision of its own source path: the most recent revision whose content differs from
# current source, within the first 25 the publisher would search. Echoes the revision;
# returns non-zero when no differing revision exists within that window, so a fixture that
# could not be built is REPORTED rather than mistaken for one that was.
plant_historical() {
  local ws="$1" h="$2" rel cur rev blob n=0
  rel="core/hooks/$2"
  cur="$(sha "${REPO_ROOT}/${rel}")"
  for rev in $(hook_history_revs "${REPO_ROOT}" "${rel}" 2>/dev/null); do
    n=$((n + 1))
    [ "${n}" -le 25 ] || break
    blob="$(git -C "${REPO_ROOT}" show "${rev}:${rel}" 2>/dev/null | shasum -a 256 | awk '{print $1}')"
    [ -n "${blob}" ] || continue
    [ "${blob}" != "${cur}" ] || continue
    git -C "${REPO_ROOT}" show "${rev}:${rel}" > "${ws}/.claude/hooks/${h}" 2>/dev/null || return 1
    printf '%s' "${rev}"
    return 0
  done
  return 1
}

# plant_third_baseline <ws> <hook-basename> — record a baseline matching NEITHER the
# deployed bytes NOR source. An all-zero digest is used deliberately: it is well-formed for
# the reader and no real file hashes to it, so the fixture cannot accidentally coincide with
# either real value the way a copied-and-tweaked digest could.
plant_third_baseline() {
  python3 - "$1/.claude/.workspace-setup.state" "$2" <<'PY'
import json, sys
st, h = sys.argv[1], sys.argv[2]
d = json.load(open(st)); cs = d.get("hook_checksums", {})
cs[h] = "0" * 64
d["hook_checksums"] = cs; json.dump(d, open(st, "w"))
PY
}

# baseline_of <ws> <hook-basename> — the PERSISTED baseline, read back from the state file.
# The persister's whole subject is this value, so it is read from disk rather than inferred
# from a log line.
baseline_of() {
  python3 -c 'import json,sys; print((json.load(open(sys.argv[1])).get("hook_checksums") or {}).get(sys.argv[2],""))' \
    "$1/.claude/.workspace-setup.state" "$2" 2>/dev/null || true
}

SRC_EGRESS="$(sha "${REPO_ROOT}/core/hooks/block-egress.sh")"

printf '\nCase 13: the platform-version axis — a stale PLATFORM copy refreshes, a genuine operator edit preserves\n'

WS="${SBX}/ws13L"; deploy_ws "${WS}"
L_REV="$(plant_historical "${WS}" block-egress.sh)" || L_REV=""
plant_third_baseline "${WS}" block-egress.sh
l_deployed_before="$(sha "${WS}/.claude/hooks/block-egress.sh")"
l_recorded_before="$(baseline_of "${WS}" block-egress.sh)"

# 13-L-pre — FIXTURE PRECONDITION. Three DISTINCT values is what "latched" means. Without
# this the arm below could be measuring the ordinary refreshable case (recorded = deployed),
# which every existing fixture already covers and which the shipped predicate already
# handles, and it would prove nothing about the reported defect.
if [ -n "${L_REV}" ] && [ "${l_deployed_before}" != "${SRC_EGRESS}" ] \
   && [ "${l_recorded_before}" != "${l_deployed_before}" ] \
   && [ "${l_recorded_before}" != "${SRC_EGRESS}" ]; then
  report_hist "13-L-pre: fixture L is genuinely LATCHED (recorded != deployed != source; deployed IS a real revision)" 1
else
  report_hist "13-L-pre: fixture L is genuinely LATCHED (recorded != deployed != source; deployed IS a real revision)" 0 \
    "rev=${L_REV:-none} recorded=${l_recorded_before:0:8} deployed=${l_deployed_before:0:8} source=${SRC_EGRESS:0:8} — the arms below are vacuous unless all three differ"
fi

rcL=0; OUTL="$(refresh "${WS}")" || rcL=$?
l_deployed_after="$(sha "${WS}/.claude/hooks/block-egress.sh")"

# 13-L — MUST-FLAG ARM (AC-1). The deployed bytes ARE a platform version, so the publisher
# must recognise them as one and refresh. Baseline equality alone cannot: it says only
# "different from the record", and the record is stale on every maintained instance.
if grep -q 'REFRESHED: block-egress.sh' <<<"${OUTL}" && [ "${l_deployed_after}" = "${SRC_EGRESS}" ]; then
  report_hist "13-L (AC-1): a LATCHED stale PLATFORM copy is REFRESHED to source" 1
else
  report_hist "13-L (AC-1): a LATCHED stale PLATFORM copy is REFRESHED to source" 0 \
    "exit=${rcL}; deployed ${l_deployed_after:0:8} vs source ${SRC_EGRESS:0:8} — the merged fix did not reach the workspace"
fi

WS_E="${SBX}/ws13E"; deploy_ws "${WS_E}"
printf '\n# OPERATOR EDIT - fixture E\n' >> "${WS_E}/.claude/hooks/block-egress.sh"
e_deployed_before="$(sha "${WS_E}/.claude/hooks/block-egress.sh")"
rcE=0; OUTE="$(refresh "${WS_E}")" || rcE=$?

# 13-E-pre — anti-vacuity. If the seeded edit equalled source, "preserved" and "overwritten"
# would leave identical bytes and the arm below would pass in both directions.
[ "${e_deployed_before}" != "${SRC_EGRESS}" ] \
  && report "13-E-pre: the seeded edit DIFFERS from source (preserve and overwrite are distinguishable)" 1 \
  || report "13-E-pre: the seeded edit DIFFERS from source (preserve and overwrite are distinguishable)" 0

# 13-E — MUST-NOT-FLAG ARM (AC-4). Content in no commit is an operator decision.
if grep -q 'PRESERVED (operator-edited): block-egress.sh' <<<"${OUTE}" \
   && grep -q 'OPERATOR EDIT - fixture E' "${WS_E}/.claude/hooks/block-egress.sh"; then
  report "13-E (AC-4): a GENUINE operator edit is preserved, marker intact" 1
else
  report "13-E (AC-4): a GENUINE operator edit is preserved, marker intact" 0 \
    "exit=${rcE} — the edit was clobbered or not warned"
fi

# 13-control — AC-4's CONTROL-ARM CLAUSE, and the reason the pair above is evidence rather
# than assertion. Same instrument, same hook name, two fixtures, two DIFFERENT verdicts. A
# publisher that always refreshes satisfies 13-L; one that always preserves satisfies 13-E;
# only a real discriminator satisfies both, and this arm is what says so.
l_verdict=none; grep -q 'REFRESHED: block-egress.sh' <<<"${OUTL}" && l_verdict=REFRESHED
e_verdict=none; grep -q 'PRESERVED (operator-edited): block-egress.sh' <<<"${OUTE}" && e_verdict=PRESERVED
if [ "${l_verdict}" = "REFRESHED" ] && [ "${e_verdict}" = "PRESERVED" ]; then
  report_hist "13-control (AC-4): the SAME instrument returns DIFFERENT verdicts on L and E" 1
else
  report_hist "13-control (AC-4): the SAME instrument returns DIFFERENT verdicts on L and E" 0 \
    "L=${l_verdict} E=${e_verdict} — a discriminator that cannot reach both verdicts is not a discriminator"
fi

printf '\nCase 14: two-refresh SEQUENCES — the arms a single refresh structurally cannot reach\n'

# --- S-1 REPUBLISH (fixture L). Run 1 refreshes AND advances the baseline; run 2 finds the
# hook in sync and emits no second PRESERVED. The property under test is the baseline
# advance: without a persister the refresh still works, but the state file keeps the stale
# third value forever and every run re-derives the same answer from history.
WS="${SBX}/ws14S1"; deploy_ws "${WS}"
S1_REV="$(plant_historical "${WS}" block-egress.sh)" || S1_REV=""
plant_third_baseline "${WS}" block-egress.sh
O1="$(refresh "${WS}")" || true
b_after1="$(baseline_of "${WS}" block-egress.sh)"
O2="$(refresh "${WS}")" || true
n_pres2="$(grep -c 'PRESERVED (operator-edited): block-egress.sh' <<<"${O2}")" || n_pres2=0
if [ -n "${S1_REV}" ] && grep -q 'REFRESHED: block-egress.sh' <<<"${O1}" \
   && [ "${b_after1}" = "${SRC_EGRESS}" ] && [ "${n_pres2}" = "0" ]; then
  report_hist "14-S1 (AC-2/AC-9): run 1 REFRESHES and ADVANCES the baseline; run 2 emits no PRESERVED" 1
else
  report_hist "14-S1 (AC-2/AC-9): run 1 REFRESHES and ADVANCES the baseline; run 2 emits no PRESERVED" 0 \
    "rev=${S1_REV:-none} baseline-after-run-1=${b_after1:0:8} source=${SRC_EGRESS:0:8} preserved-on-run-2=${n_pres2}"
fi

# --- S-2 STABILITY (fixture E) — THE ANTI-REGRESSION ARM, and the most important in this file.
#
# The preserve branch does not only warn: it RE-ANCHORS the recorded baseline to the DEPLOYED
# bytes. Compose that with the refresh predicate one line above it -- which overwrites when
# recorded == deployed -- and a persister that writes the WHOLE checksum map back to the state
# document makes the SECOND refresh overwrite what the first one preserved. The operator edit
# is not protected; its destruction is deferred by exactly one run.
#
# A SINGLE REFRESH CANNOT SEE THIS. Case 4 runs one refresh and stays green while the clobber
# ships. This arm was authored against a deliberately whole-map persister and OBSERVED FAILING
# before the field-scoped one landed -- an arm that was never RED measures nothing.
WS="${SBX}/ws14S2"; deploy_ws "${WS}"
printf '\n# OPERATOR EDIT - fixture E (S-2)\n' >> "${WS}/.claude/hooks/block-egress.sh"
e_sha="$(sha "${WS}/.claude/hooks/block-egress.sh")"
P1="$(refresh "${WS}")" || true
mid_sha="$(sha "${WS}/.claude/hooks/block-egress.sh")"
P2="$(refresh "${WS}")" || true
end_sha="$(sha "${WS}/.claude/hooks/block-egress.sh")"
if [ "${mid_sha}" = "${e_sha}" ] && [ "${end_sha}" = "${e_sha}" ] \
   && grep -q 'PRESERVED (operator-edited): block-egress.sh' <<<"${P2}" \
   && grep -q 'OPERATOR EDIT - fixture E (S-2)' "${WS}/.claude/hooks/block-egress.sh"; then
  report "14-S2 (AC-9): an operator edit survives a SECOND refresh (no deferred clobber)" 1
else
  report "14-S2 (AC-9): an operator edit survives a SECOND refresh (no deferred clobber)" 0 \
    "seeded ${e_sha:0:8} -> after run 1 ${mid_sha:0:8} -> after run 2 ${end_sha:0:8}; a whole-map persister writes the preserve branch's re-anchor, so run 2 reads recorded == deployed and overwrites"
fi

# --- S-3 IDEMPOTENCE (healthy) — contract item 5 held across a REPEAT. Case 5 pins it for one
# run; a persister that wrote the wrong value would make run 2 of a healthy workspace start
# refreshing, which is the EX_NOCHANGE contract breaking one release later.
WS="${SBX}/ws14S3"; deploy_ws "${WS}"
Q1="$(refresh "${WS}")" || true
Q2="$(refresh "${WS}")" || true
n_q="$(grep -c 'REFRESHED:' <<<"${Q2}")" || n_q=0
[ "${n_q}" = "0" ] \
  && report "14-S3: a healthy workspace refreshed TWICE still emits 0 REFRESHED" 1 \
  || report "14-S3: a healthy workspace refreshed TWICE still emits 0 REFRESHED" 0 "got ${n_q}"

printf '\nCase 15: the decline is LOUD — summary line + non-zero status (AC-3) · the baseline advance is FIELD-SCOPED (AC-2/AC-9)\n'

WS="${SBX}/ws15"; deploy_ws "${WS}"
printf '\n# OPERATOR EDIT - fixture E (decline)\n' >> "${WS}/.claude/hooks/block-egress.sh"
rc15=0; OUT15="$(refresh "${WS}")" || rc15=$?

# 15a (AC-3) — the reported defect in one assertion: the run that left a security control on
# a superseded version must not read as success.
[ "${rc15}" -ne 0 ] \
  && report "15a (AC-3): a refresh that DECLINES a hook does not exit 0" 1 \
  || report "15a (AC-3): a refresh that DECLINES a hook does not exit 0" 0 \
     "exit 0 — the decline is visible only as an inline warning, which is the reported defect"

# 15a-code (AC-3/AC-12) — PIN THE VALUE, not merely its non-zeroness. 15a above asserts
# `rc != 0`, which four other guards in setup-workspace.sh also satisfy: the script returns
# a bare literal 74 in four places and 66 in one. If the decline return drifted to any of
# them, 15a would stay green while the DOCUMENTED discriminator silently inverted — 75 is
# what Stage 12/13 teaches operators to read as "the bundle deployed and one named control
# was deliberately left behind", and any other non-zero as "the refresh failed to run".
# That is the AC-12 failure class one level up: a status whose meaning is carried by prose
# and by nothing executable.
[ "${rc15}" -eq 75 ] \
  && report "15a-code (AC-3/AC-12): the decline status is EXACTLY 75, not merely non-zero" 1 \
  || report "15a-code (AC-3/AC-12): the decline status is EXACTLY 75, not merely non-zero" 0 \
     "exit=${rc15} — setup-workspace.sh returns 74 in four other guards and 66 in one; a drift to any of them keeps 15a green and inverts the documented 75-vs-other discriminator"

# 15f (AC-12) — THE CROSS-FILE CONTRACT, held by a test rather than by prose. update.sh
# declares `readonly EX_INCOMPLETE=75` and BRANCHES on it to decide whether the delegate
# declined or failed. Nothing asserted that the two constants agree. They live in different
# files, neither reads the other, and a change to either alone is invisible: the suite would
# stay green while update.sh's decline branch stopped matching the value the delegate
# actually returns, and a declined hook would be reported as an ordinary execution failure.
# Read from update.sh's source rather than re-stated here — a literal 75 on both sides of
# this comparison would assert nothing about the file that has to agree.
#
# The reader is one awk with no pipe, for the SIGPIPE reason recorded at the Case-17 block.
# The -n guard is anti-vacuity: an awk that matched nothing yields an empty string, and
# `[ "" = "" ]` would pass this arm for free on a reader that had silently stopped working.
ex_incomplete="$(awk -F= '/^readonly EX_INCOMPLETE=/ { print $2; exit }' "${REPO_ROOT}/update.sh")"
if [ -n "${ex_incomplete}" ] && [ "${ex_incomplete}" = "${rc15}" ]; then
  report "15f (AC-12): update.sh EX_INCOMPLETE equals the status the delegate actually returned" 1
else
  report "15f (AC-12): update.sh EX_INCOMPLETE equals the status the delegate actually returned" 0 \
    "update.sh EX_INCOMPLETE=${ex_incomplete:-<unread>} vs delegate return ${rc15} — update.sh Phase 5c branches on its own constant, so a disagreement makes it report a DECLINE as an ordinary failure"
fi

# 15b (AC-3) — the summary line is the INDEPENDENT limb. Exit status is machine-readable but
# carries no names; a caller that logs stdout and drops the status still sees this.
grep -q 'DECLINED: 1 hook(s) not updated' <<<"${OUT15}" \
  && report "15b (AC-3): the decline emits a machine-readable SUMMARY line naming the count" 1 \
  || report "15b (AC-3): the decline emits a machine-readable SUMMARY line naming the count" 0

case "${OUT15}" in
  *"DECLINED: 1 hook(s) not updated (block-egress.sh)"*)
    report "15c (AC-3): the summary line NAMES the declined hook" 1 ;;
  *)
    report "15c (AC-3): the summary line NAMES the declined hook" 0 \
      "a count with no names is not actionable" ;;
esac

# 15-specificity — a CLEAN refresh must exit 0 and emit NO decline signal. Without this,
# 15a/15b are satisfied equally by a publisher that declines unconditionally, which would
# turn every healthy update red.
WS="${SBX}/ws15c"; deploy_ws "${WS}"
rc15c=0; OUT15c="$(refresh "${WS}")" || rc15c=$?
if [ "${rc15c}" -eq 0 ] && ! grep -q 'DECLINED:' <<<"${OUT15c}"; then
  report "15-specificity: a CLEAN refresh exits 0 and emits NO decline signal" 1
else
  report "15-specificity: a CLEAN refresh exits 0 and emits NO decline signal" 0 \
    "exit=${rc15c} — the decline arms above are over-matching, not discriminating"
fi

# --- MIXED fixture: one hook latched (deployed), one hook edited (declined), in ONE run.
# This is what separates a field-scoped persister from a whole-map one: both advance the
# deployed hook's baseline, and only the field-scoped one leaves the DECLINED hook's alone.
WS="${SBX}/ws15d"; deploy_ws "${WS}"
D_REV="$(plant_historical "${WS}" block-destructive.sh)" || D_REV=""
plant_third_baseline "${WS}" block-destructive.sh
printf '\n# OPERATOR EDIT - fixture E (mixed)\n' >> "${WS}/.claude/hooks/block-egress.sh"
edit_sha="$(sha "${WS}/.claude/hooks/block-egress.sh")"
rc15d=0; OUT15d="$(refresh "${WS}")" || rc15d=$?
bd_after="$(baseline_of "${WS}" block-destructive.sh)"
be_after="$(baseline_of "${WS}" block-egress.sh)"
bd_src="$(sha "${REPO_ROOT}/core/hooks/block-destructive.sh")"

if [ -n "${D_REV}" ] && [ "${bd_after}" = "${bd_src}" ]; then
  report_hist "15d (AC-2): the baseline IS advanced for a hook this run DEPLOYED" 1
else
  report_hist "15d (AC-2): the baseline IS advanced for a hook this run DEPLOYED" 0 \
    "rev=${D_REV:-none} recorded=${bd_after:0:8} source=${bd_src:0:8} — the baseline stays stale against the bundle it describes"
fi

# 15e (AC-9) — THE FIELD-SCOPING ASSERTION. The preserve branch's re-anchor must not reach
# the state file. Persisting it is what converts "preserved" into "clobbered next run".
if [ "${be_after}" != "${edit_sha}" ] && [ "${be_after}" = "${SRC_EGRESS}" ]; then
  report "15e (AC-9): the baseline is NOT advanced for the hook this run DECLINED (field-scoped)" 1
else
  report "15e (AC-9): the baseline is NOT advanced for the hook this run DECLINED (field-scoped)" 0 \
    "recorded=${be_after:0:8} deployed-edit=${edit_sha:0:8} source=${SRC_EGRESS:0:8} — a whole-map persister writes the deployed-edit value here, and the next refresh reads it as permission to overwrite"
fi

printf '\nCase 16: --reconcile-hooks converges a DIVERGENT copy (AC-5/AC-10/AC-11) · whole-bundle currency assertion (AC-7)\n'

WS="${SBX}/ws16"; deploy_ws "${WS}"
printf '\n# OPERATOR EDIT - fixture E (reconcile)\n' >> "${WS}/.claude/hooks/block-egress.sh"
pre16="$(sha "${WS}/.claude/hooks/block-egress.sh")"
rc16a=0; OUT16a="$(refresh "${WS}")" || rc16a=$?
mid16="$(sha "${WS}/.claude/hooks/block-egress.sh")"

# 16a (AC-10) — the printed remedy must name a flag that EXISTS and that changes the outcome.
# The shipped message said "re-run setup-workspace.sh to reconcile", and this same run is the
# proof that it does not: the state is byte-identical after the run that printed it.
if [ "${mid16}" = "${pre16}" ] && grep -q -- '--reconcile-hooks' <<<"${OUT16a}"; then
  report "16a (AC-10): the PRESERVED message names --reconcile-hooks as a remedy that converges" 1
else
  report "16a (AC-10): the PRESERVED message names --reconcile-hooks as a remedy that converges" 0 \
    "a printed remedy that leaves the state unchanged is not a remedy"
fi

# 16b (AC-5/AC-11) — run EXACTLY the remedy the message names; the state must actually change.
# This is AC-11's demonstration end to end: plant, observe the preservation, apply the named
# remedy, show the state moved.
rc16b=0
OUT16b="$(bash "${SETUP}" --reconcile-hooks --workspace-root "${WS}" --source-repo "${REPO_ROOT}" --config-root "${CFGROOT}" 2>&1)" || rc16b=$?
post16="$(sha "${WS}/.claude/hooks/block-egress.sh")"
if [ "${rc16b}" -eq 0 ] && [ "${post16}" = "${SRC_EGRESS}" ] && [ "${post16}" != "${pre16}" ]; then
  report "16b (AC-5/AC-11): --reconcile-hooks converges the divergent copy to source without a full bootstrap" 1
else
  report "16b (AC-5/AC-11): --reconcile-hooks converges the divergent copy to source without a full bootstrap" 0 \
    "exit=${rc16b}; ${pre16:0:8} -> ${post16:0:8} (source ${SRC_EGRESS:0:8})"
fi

# 16c (AC-7) — the whole-bundle currency assertion reports itself AND reports a non-zero
# population. A 0-of-0 "every hook matches source" is a failed probe, not a clean result --
# the same doctrine Case 10d applies to the closure post-condition.
case "${OUT16b}" in
  *"Hook-bundle currency: PASS"*)
    case "${OUT16b}" in
      *"(0 hook"*) report "16c (AC-7): the bundle currency assertion is measured, not vacuous" 0 "population was empty" ;;
      *) report "16c (AC-7): the bundle currency assertion is measured, not vacuous" 1 ;;
    esac ;;
  *) report "16c (AC-7): the bundle currency assertion is measured, not vacuous" 0 "no currency PASS line emitted" ;;
esac

# 16d / 16e (AC-7 accounting) — the two-sided discrimination available at this interface.
# A PRESERVED operator edit is a LEGITIMATE mismatch against source, so an assertion that
# reddened on it would make every preserve a failure; one that ignored mismatches entirely
# would assert nothing. The accounting must therefore TRACK the decline set: 1 on the run
# that declined one hook, 0 on the clean run.
#
# BOUND STATED: the assertion's ABORT path is not reachable through the public flags -- an
# UNACCOUNTED mismatch requires a copy that silently failed, which no flag produces. These
# two arms pin the accounting, not the abort, and say so rather than implying coverage.
case "${OUT16a}" in
  *"1 accounted for by a recorded decline"*)
    report "16d (AC-7): a DECLINED hook is ACCOUNTED FOR by the bundle assertion, not failed" 1 ;;
  *)
    report "16d (AC-7): a DECLINED hook is ACCOUNTED FOR by the bundle assertion, not failed" 0 \
      "the assertion did not report the declined hook in its accounting" ;;
esac
case "${OUT15c}" in
  *"0 accounted for by a recorded decline"*)
    report "16e (AC-7 specificity): a CLEAN refresh accounts for ZERO declines" 1 ;;
  *)
    report "16e (AC-7 specificity): a CLEAN refresh accounts for ZERO declines" 0 \
      "the accounting reports a constant rather than tracking the decline set" ;;
esac

printf '\nCase 17: update.sh Phase 5c SURFACES a declined hook instead of swallowing it (AC-12)\n'
# SCOPE, STATED RATHER THAN IMPLIED. These are SOURCE-ORDER assertions over update.sh, not a
# live update run. Driving ./update.sh end to end needs a full sandboxed instance -- operator
# config, a composition surface, a skills roster -- and against anything less it exits in
# preflight, so an arm built that way would report on preflight rather than on Phase 5c.
#
# Source order is not a weaker proxy HERE, it is the property itself. The defect this case
# pins is an ORDERING defect: the non-zero branch's `return 0` sat ABOVE the read that sets
# the deployed flag, so a run that refreshed several hooks and declined one returned before
# recording that it had deployed anything -- and the EX_NOCHANGE reduction at the foot of the
# file then reported "no changes" over a workspace that was genuinely written to. Where the
# read sits relative to the branch IS the bug and IS the fix.
UPD="${REPO_ROOT}/update.sh"

# ONE awk PER READ, NOT `grep … | head -n 1`. The piped form is the SIGPIPE idiom the
# repo-integrity gate forbids on added lines: head closes after the first line, the
# upstream grep dies on the broken pipe, and under `pipefail` (set at the top of this
# file) that status becomes the pipeline's — so a SUCCESSFUL read reports failure. It is
# 141 only where SIGPIPE is fatal; on a GitHub-hosted runner the shell inherits SIG_IGN
# and the writer returns 1 instead, indistinguishable from "found nothing".
#
# The sanctioned `-m1` rewrite does NOT apply to the first read: `-m1` folds into the
# LAST grep only, and folding it into the first would discard the very line the
# `redeploy` filter exists to keep. awk does both the match and the exclusion in one
# pass, prints NR directly (so `cut` goes too), and takes no pipe at all — which is why
# the gate's IDIOM_A, whose pattern requires a pipe before `awk`, does not fire on it.
ln_flag="$(awk '/PHASE5_DEPLOYED=1/ && !/redeploy/ { print NR; exit }' "${UPD}")"
ln_incomplete="$(awk 'index($0, "rc}\" -eq \"${EX_INCOMPLETE}") { print NR; exit }' "${UPD}")"
ln_generic="$(awk '/Hook refresh returned non-zero/ { print NR; exit }' "${UPD}")"
ln_terminal="$(awk 'index($0, "HOOK_REFRESH_DECLINED}\" -eq 1") { print NR; exit }' "${UPD}")"
ln_nochange="$(awk 'index($0, "exit \"${EX_NOCHANGE}\"") { print NR; exit }' "${UPD}")"

# 17-control — the reader resolves. Every line number above must be non-empty, or the arms
# below would be comparing empty strings and passing for free. A zero from a reader that
# never matched is indistinguishable from a real absence, which is what this arm separates.
if [ -n "${ln_flag}" ] && [ -n "${ln_incomplete}" ] && [ -n "${ln_generic}" ] \
   && [ -n "${ln_terminal}" ] && [ -n "${ln_nochange}" ]; then
  report "17-control: every Phase-5c landmark RESOLVES in update.sh (the reader is live)" 1
else
  report "17-control: every Phase-5c landmark RESOLVES in update.sh (the reader is live)" 0 \
    "flag=${ln_flag:-none} incomplete=${ln_incomplete:-none} generic=${ln_generic:-none} terminal=${ln_terminal:-none} nochange=${ln_nochange:-none} — the arms below are vacuous unless all five resolve"
fi

# 17a (R9) — the deployed flag is computed BEFORE either rc branch can return.
if [ -n "${ln_flag}" ] && [ -n "${ln_incomplete}" ] && [ -n "${ln_generic}" ] \
   && [ "${ln_flag}" -lt "${ln_incomplete}" ] && [ "${ln_flag}" -lt "${ln_generic}" ]; then
  report "17a (R9): PHASE5_DEPLOYED is computed BEFORE Phase 5c branches on the delegate's status" 1
else
  report "17a (R9): PHASE5_DEPLOYED is computed BEFORE Phase 5c branches on the delegate's status" 0 \
    "flag at ${ln_flag:-none}, EX_INCOMPLETE branch at ${ln_incomplete:-none}, generic branch at ${ln_generic:-none} — a mixed refresh-plus-decline run loses the flag and can report EX_NOCHANGE over a real deployment"
fi

# 17b (AC-12) — the decline status is DISCRIMINATED from a failed-to-run status. Folding
# every non-zero into one warn-and-continue is what made the decline unhearable end to end.
if [ -n "${ln_incomplete}" ] && [ -n "${ln_generic}" ] && [ "${ln_incomplete}" -lt "${ln_generic}" ]; then
  report "17b (AC-12): Phase 5c discriminates the DECLINE status from a failed-to-run status" 1
else
  report "17b (AC-12): Phase 5c discriminates the DECLINE status from a failed-to-run status" 0 \
    "the EX_INCOMPLETE arm must precede the catch-all non-zero arm or it is unreachable"
fi

# 17c (AC-12) — a TERMINAL non-zero path exists for the decline, and it is evaluated before
# the EX_NOCHANGE reduction: a run that changed nothing AND left a control superseded must
# report the decline rather than stopping at "no changes".
if [ -n "${ln_terminal}" ] && [ -n "${ln_nochange}" ] && [ "${ln_terminal}" -lt "${ln_nochange}" ]; then
  report "17c (AC-12): the terminal decline status precedes the EX_NOCHANGE reduction" 1
else
  report "17c (AC-12): the terminal decline status precedes the EX_NOCHANGE reduction" 0 \
    "terminal=${ln_terminal:-none} nochange=${ln_nochange:-none}"
fi

# 17d (AC-12 specificity) — Phase 5c ASSERTS on the delegate's code; it does not re-implement
# the decision. A second opinion computed here could disagree with the first, and the
# disagreement would be undetectable. Reads the refresh_hooks function body only.
p5c="$(awk '/^refresh_hooks\(\) \{/,/^\}/' "${UPD}")"
if ! grep -qE 'shasum|hook_checksums|git .*log|classify' <<<"${p5c}"; then
  report "17d (AC-12): Phase 5c asserts on the delegate's status and re-implements no classification" 1
else
  report "17d (AC-12): Phase 5c asserts on the delegate's status and re-implements no classification" 0 \
    "Phase 5c grew its own hash comparison, baseline read or history walk — a second opinion that can silently disagree with the first"
fi

printf '\nCase 18: a version written ONLY at a merge commit is a PLATFORM copy (AC-1) — in both copies of the classifier\n'
# THE DEFECT. `git log --follow` lists no merge commit: without -m a merge has no diff, so
# --follow never sees one. A merge where both sides changed a hook writes a version that
# exists at that merge and in no other commit. A search built on --follow alone cannot find
# it, so a deployed copy of it is declined as an operator edit. That is the safe direction,
# since the copy is kept, but a later security fix then never reaches it.
#
# OBSERVED, not hypothesised. A release branch that merged main mid-flight held the only copy
# of one block-destructive.sh version at that sync merge; plant_historical, which then used a
# plain `git log` that does list such merges, planted it, and 15d failed. main itself already
# held merge-only versions of five hooks when this case was written.
#
# WHY A THROWAWAY REPOSITORY. The arms need a merge-only version whose place in history is
# known, at any checkout depth. A repository built here carries its own full history, so,
# unlike Cases 13-15, these arms are measured in a shallow CI checkout too and use report(),
# never report_hist().
#
# ISOLATION. Every git call below runs with the inherited GIT_DIR / GIT_WORK_TREE /
# GIT_INDEX_FILE removed and the global and system config ignored. A suite run from inside a
# git hook inherits GIT_DIR, which overrides -C and would aim every command at the checkout
# under test (the skip-path procedure at the foot of this file sets it on purpose); a global
# commit.gpgsign or core.hooksPath would make the fixture's commits need a signing key or
# run someone's own hooks.
SRC_M="${SBX}/src-merge"; mk_src_mirror "${SRC_M}"
M_HOOK=block-egress.sh; M_REL="core/hooks/${M_HOOK}"
fx_git() {
  env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
    git -C "${SRC_M}" -c user.name=fixture -c user.email=fixture@example.invalid \
      -c commit.gpgsign=false -c core.hooksPath=/dev/null "$@"
}
fx_refresh() {
  env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE \
    bash "${SETUP}" --refresh-hooks --workspace-root "$1" --source-repo "${SRC_M}" --config-root "${CFGROOT}" 2>&1
}
# fx_blob <rev> — the sha256 of the fixture hook's content at <rev>, the unit the publisher compares.
fx_blob() { fx_git show "$1:${M_REL}" 2>/dev/null | shasum -a 256 | awk '{print $1}'; }

# Both sides change the hook, in different hunks, so the merge is a clean automatic one and
# its result equals neither parent. The side edit is written back with `cat >`, not moved
# into place, so the file keeps its mode and a mode change cannot be any commit's only
# difference. The commit after the merge makes source differ from the merge's version, which
# is what makes a deployed copy of that version STALE rather than current.
fx_ok=1; M_REV=""
{
  fx_git init -q \
  && fx_git add -A -f . \
  && fx_git commit -q -m "fixture: base" \
  && fx_git checkout -q -b fixture-trunk \
  && fx_git checkout -q -b fixture-side \
  && awk 'NR == 2 { print "# fixture: side-branch edit" } { print }' "${SRC_M}/${M_REL}" > "${SBX}/fx-side.tmp" \
  && cat "${SBX}/fx-side.tmp" > "${SRC_M}/${M_REL}" \
  && fx_git commit -q -a -m "fixture: side-branch edit" \
  && fx_git checkout -q fixture-trunk \
  && printf '# fixture: trunk edit\n' >> "${SRC_M}/${M_REL}" \
  && fx_git commit -q -a -m "fixture: trunk edit" \
  && fx_git merge -q --no-ff --no-edit -m "fixture: merge the side branch" fixture-side \
  && M_REV="$(fx_git rev-parse HEAD)" \
  && printf '# fixture: after the merge\n' >> "${SRC_M}/${M_REL}" \
  && fx_git commit -q -a -m "fixture: after the merge"
} >/dev/null 2>&1 || fx_ok=0
M_SRC_SHA="$(sha "${SRC_M}/${M_REL}")"
m_blob=""; m_p1=""; m_p2=""; m_follow=""
if [ -n "${M_REV}" ]; then
  m_blob="$(fx_blob "${M_REV}")"; m_p1="$(fx_blob "${M_REV}^1")"; m_p2="$(fx_blob "${M_REV}^2")"
  m_follow="$(fx_git log --format=%H --follow -- "${M_REL}" 2>/dev/null)"
fi

# 18-pre — FIXTURE PRECONDITION. The version planted below must be one that exists only at the
# merge: different from both parents and from source, and absent from what `git log --follow`
# lists. Without this the arms below could be measuring an ordinary revision, which Case 13
# already covers, and would prove nothing about merges.
if [ "${fx_ok}" -eq 1 ] && [ -n "${m_blob}" ] && [ -n "${m_p1}" ] && [ -n "${m_p2}" ] \
   && [ "${m_blob}" != "${m_p1}" ] && [ "${m_blob}" != "${m_p2}" ] && [ "${m_blob}" != "${M_SRC_SHA}" ] \
   && ! grep -qxF -- "${M_REV}" <<<"${m_follow}"; then
  report "18-pre: the fixture version exists ONLY at a merge, and git log --follow does not list that merge" 1
else
  report "18-pre: the fixture version exists ONLY at a merge, and git log --follow does not list that merge" 0 \
    "built=${fx_ok} merge=${M_REV:0:12} merge-blob=${m_blob:0:8} parents=${m_p1:0:8}/${m_p2:0:8} source=${M_SRC_SHA:0:8} — the arms below are vacuous unless every one of these holds"
fi

# 18-enum — the enumeration itself. The publisher and the fixture share it (see hist-enum),
# so this is the list both of them search.
m_revs="$(unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE; hook_history_revs "${SRC_M}" "${M_REL}" 2>/dev/null)" || m_revs=""
if [ -n "${M_REV}" ] && grep -qxF -- "${M_REV}" <<<"${m_revs}"; then
  report "18-enum: the shared history enumeration lists the merge that holds the only copy of a version" 1
else
  report "18-enum: the shared history enumeration lists the merge that holds the only copy of a version" 0 \
    "merge ${M_REV:0:12} is not among the $(printf '%s\n' "${m_revs}" | grep -c .) revision(s) listed — a search that lists no merge cannot find a version that exists only at one"
fi

# 18-M — MUST-REFRESH ARM. A deployed copy of the merge-only version, behind a stale baseline:
# exactly fixture L of Case 13, with the version moved onto a merge. The REFRESHED line must
# name the merge as the revision it matched, so the arm cannot pass on some other match.
WS="${SBX}/ws18M"; deploy_ws "${WS}"
fx_git show "${M_REV}:${M_REL}" > "${WS}/.claude/hooks/${M_HOOK}" 2>/dev/null
plant_third_baseline "${WS}" "${M_HOOK}"
rc18m=0; OUT18m="$(fx_refresh "${WS}")" || rc18m=$?
m_after="$(sha "${WS}/.claude/hooks/${M_HOOK}")"
m_line="$(grep -F "REFRESHED: ${M_HOOK}" <<<"${OUT18m}")" || m_line=""
case "${M_REV:+built}:${rc18m}:${m_after}:${m_line}" in
  "built:0:${M_SRC_SHA}:"*"@${M_REV:0:12}"*)
    report "18-M (AC-1): a deployed MERGE-ONLY platform version is recognised and REFRESHED to source" 1 ;;
  *)
    report "18-M (AC-1): a deployed MERGE-ONLY platform version is recognised and REFRESHED to source" 0 \
      "exit=${rc18m}; deployed ${m_after:0:8} vs source ${M_SRC_SHA:0:8}; refresh line: ${m_line:-none} — the version exists only at merge ${M_REV:0:12}, and a search that skips merges declines it as an operator edit" ;;
esac

# 18-E — CONTROL ARM, against the SAME merge-carrying source. Content in no commit is still an
# operator decision. Without this, 18-M is satisfied by a publisher that refreshes everything
# whenever the source history contains a merge.
WS="${SBX}/ws18E"; deploy_ws "${WS}"
cat "${SRC_M}/${M_REL}" > "${WS}/.claude/hooks/${M_HOOK}"
printf '\n# OPERATOR EDIT - fixture E (merge source)\n' >> "${WS}/.claude/hooks/${M_HOOK}"
rc18e=0; OUT18e="$(fx_refresh "${WS}")" || rc18e=$?
if grep -qF "PRESERVED (operator-edited): ${M_HOOK}" <<<"${OUT18e}" \
   && grep -qF 'OPERATOR EDIT - fixture E (merge source)' "${WS}/.claude/hooks/${M_HOOK}"; then
  report "18-E (AC-4): a GENUINE operator edit against a merge-carrying source is still PRESERVED" 1
else
  report "18-E (AC-4): a GENUINE operator edit against a merge-carrying source is still PRESERVED" 0 \
    "exit=${rc18e} — the edit was clobbered or not warned"
fi

# 18-twin — THE OTHER COPY. The deploy checker's hook-parity check (Check 79) carries the same
# history classifier in Python, and ADR-203 holds the two to one rule: they must never return
# opposite verdicts on one input. This is that input. The check's verdict body and the two
# declarations it reads are pulled out of deploy.sh with the same top-level-function idiom
# as hist-enum and run against the fixture repository and a deployed tree holding the
# merge-only version. Its DRIFT note for the hook must read STALE and name the same merge.
#
# The sed range is built in a variable first, on purpose: written inline inside
# "$( ... "..." ... )", bash 3.2 drops the escaped `$` anchors, sed rejects the script, and
# nothing is defined. That was observed here, and it is why the arm below checks each
# function is defined rather than trusting the eval.
c79_missing=""
for fn in hook_publish_set hook_parity_remedy _c79_compute_verdict; do
  fn_range="/^${fn}() {\$/,/^}\$/p"
  eval "$(sed -n "${fn_range}" "${REPO_ROOT}/core/deploy/deploy.sh")"
  declare -F "${fn}" >/dev/null 2>&1 || c79_missing="${c79_missing} ${fn}"
done
hist_cap="$(awk -F= '/^readonly HOOK_HISTORY_WALK_CAP=/ { print $2; exit }' "${SETUP}")"
WS="${SBX}/ws18T"; deploy_ws "${WS}"
fx_git show "${M_REV}:${M_REL}" > "${WS}/.claude/hooks/${M_HOOK}" 2>/dev/null
# The compiled files a hook's Python call leaves beside the scan core, for the arm after this one.
mkdir -p "${WS}/.claude/hooks/lib/__pycache__/a/lib"
printf 'compiled' > "${WS}/.claude/hooks/lib/__pycache__/a/lib/_frontmatter.cpython-39.pyc"
OUT18t=""
if [ -z "${c79_missing}" ] && [ -n "${hist_cap}" ]; then
  OUT18t="$(unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE; _c79_compute_verdict "${SRC_M}" "${WS}/.claude/hooks" "${SETUP}" "${hist_cap}" 2>&1)"
fi
t_line="$(grep -F "DRIFT ${M_HOOK} — " <<<"${OUT18t}")" || t_line=""
case "${M_REV:+built}:${t_line}" in
  "built:"*"— STALE: "*"@${M_REV:0:12}"*)
    report "18-twin: the deploy checker's classifier ALSO reads the merge-only version as STALE (no opposite verdicts)" 1 ;;
  *)
    report "18-twin: the deploy checker's classifier ALSO reads the merge-only version as STALE (no opposite verdicts)" 0 \
      "not extracted from deploy.sh:${c79_missing:- none}; cap=${hist_cap:-<unread>}; drift note: ${t_line:-none} — the installer and the deploy check now disagree about one deployed file" ;;
esac

# The same run of the check, read for the compiled files: the publish map has a row for them, so
# the check counts every deployed file as known and names none of them.
c79_denom="$(grep -oE 'deployed_unclassified=[0-9]+' <<<"${OUT18t}")" || c79_denom=""
if [ "${c79_denom}" = "deployed_unclassified=0" ] && ! grep -q '__pycache__' <<<"${OUT18t}"; then
  report "18-compiled: the deploy checker reads the scan core's compiled files as neither unknown nor drifted" 1
else
  report "18-compiled: the deploy checker reads the scan core's compiled files as neither unknown nor drifted" 0 \
    "${c79_denom:-no denominator line}; named: $(grep -c '__pycache__' <<<"${OUT18t}")"
fi

printf '\n======================================================================\n'
printf 'test_refresh_hooks.sh: %d passed, %d failed, %d skipped (bash %s)\n' \
  "${PASS}" "${FAIL}" "${SKIP}" "${BASH_VERSION}"
printf '======================================================================\n'

# A skipped arm is UNMEASURED, and an unmeasured arm must not read as a clean run. The
# count is on the summary line above so a conclusion-only reader of CI sees it without
# opening the log, and the banner below names which acceptance criteria went unmeasured
# and what would measure them. A skip is not a defect in the code under test, it is an
# absence of evidence — and an absence of evidence is not a pass, so the EXIT STATUS says
# so as well: the run fails on SKIP > 0 unless REFRESH_HOOKS_ALLOW_SKIP=1 permits it.
# Keying the exit to FAIL alone was the earlier shape, and it was measured wrong in CI:
# the banner printed, the required check stayed green, and four acceptance criteria went
# unmeasured behind it.
#
# To exercise this rule on a full-history checkout without touching the tree, make the
# environment probe fail on purpose: GIT_DIR=<a path that does not exist> makes the
# `rev-parse --git-dir` read fail, the five arms route to SKIP, and the suite must exit
# non-zero without the permit and 0 with it — the same 78 / 0 / 5 both ways. Case 18's
# arms stay measured under that probe: they build their own repository and strip the
# inherited GIT_DIR, so the checkout's history is not what they read.
if [ "${SKIP}" -gt 0 ]; then
  printf '\n!! NOT FULL COVERAGE: %d arm(s) were SKIPPED and did NOT measure their subject.\n' "${SKIP}"
  printf '!! Reason: %s\n' "${HIST_REASON}"
  printf '!! Unmeasured here: AC-1, AC-2, AC-4, AC-9 — the Case 13/14/15 arms that require a\n'
  printf '!! planted historical revision (13-L-pre, 13-L, 13-control, 14-S1, 15d).\n'
  printf '!! These arms PASS on a full-history checkout; this run is not evidence either way.\n'
  if [ "${REFRESH_HOOKS_ALLOW_SKIP}" = "1" ]; then
    printf '!! REFRESH_HOOKS_ALLOW_SKIP=1 is set: the skip is PERMITTED for this run, and the exit status is keyed to FAIL alone.\n'
  else
    printf '!! FAILING this run because of it: an unmeasured arm does not exit 0. A deliberately shallow runner sets REFRESH_HOOKS_ALLOW_SKIP=1 to permit the skip.\n'
  fi
fi
# Exit: FAIL must be 0, AND either nothing was skipped or the skip was explicitly permitted.
[ "${FAIL}" -eq 0 ] && { [ "${SKIP}" -eq 0 ] || [ "${REFRESH_HOOKS_ALLOW_SKIP}" = "1" ]; }
