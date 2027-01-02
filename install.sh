#!/usr/bin/env bash
# install.sh — pmo-platform install entry
#
# Public-facing install command for first-touch onboarding. Thin entry over
# docs/scripts/setup-workspace.sh (workspace bootstrap + composition-surface
# install + token resolution) plus the skill-deployment phase from
# core/deploy/orchestrate.sh.
#
# Closes QA findings F3 ($PWD-detection at preflight so the README's
# three-command flow works from any clone location), F5 (skills actually
# deploy at the end of install), and the asymmetric-placement issue
# (install.sh now lives at repo root next to update.sh).
#
# Usage:
#   ./install.sh [--dry-run] [--init-only-state] [--non-interactive]
#                [<options-forwarded-to-setup>]
#
# Bash version: 3.2.57-safe.

set -Eeuo pipefail

# --- Resolve repo root ---
# install.sh sits at the repo root; we use its own location as the source-repo
# anchor (closes F3: works regardless of which directory the operator ran
# `git clone` from, as long as they `cd` into the clone before running ./install.sh).
REPO_ROOT="$(cd "$(dirname "$0")" && pwd)"
readonly REPO_ROOT

readonly SETUP_WORKSPACE_SCRIPT="${REPO_ROOT}/docs/scripts/setup-workspace.sh"
readonly ORCHESTRATE_LIB="${REPO_ROOT}/core/deploy/orchestrate.sh"
readonly VERSION_FILE="${REPO_ROOT}/.version"
readonly MANIFEST_FILE="${REPO_ROOT}/core/deploy/composition-surface-manifest.sh"

# --- Logging ---
err()  { printf 'ERROR: %s\n' "$*" >&2; }
info() { printf 'INFO: %s\n' "$*" >&2; }

# The path, counted from the caller's folder when it is relative.
absolute_path() {
  case "$1" in
    /*) printf '%s\n' "$1" ;;
    *)  printf '%s\n' "${PWD}/$1" ;;
  esac
}

usage() {
  cat <<'USAGE'
Usage: ./install.sh [OPTIONS]

Public install entry for pmo-platform. Runs in two phases:

  Phase 1 — workspace bootstrap (docs/scripts/setup-workspace.sh)
  Phase 2 — skill deployment    (core/deploy/orchestrate.sh phase_deploy_skills)

Options:
  --dry-run             Preview planned actions in the bootstrap phase;
                        skill deployment is skipped under dry-run.
  --init-only-state     Verify artifacts empirically without performing
                        install operations (forwarded to setup-workspace.sh).
  --non-interactive     Resolve every token from its declared default and never
                        read stdin (forwarded to setup-workspace.sh). A required
                        token with no available default fails with a non-zero
                        exit naming the token; no value is silently substituted.
  --workspace-root PATH Workspace destination (default: ${HOME}/Claude).
                        Forwarded to setup-workspace.sh, AND used as the
                        deploy-target root for Phase 2 (skills land under
                        PATH/.claude/skills instead of the live ~). To
                        sandbox an install, redirect both roots. A relative
                        PATH, in either, counts from the current folder.
                        There is no variable for this one: if
                        PMO_PLATFORM_WORKSPACE_ROOT names another folder and the
                        flag is missing, the install stops.
  --config-root PATH    Root for operator config writes (default:
                        ${HOME}/.config/pmo-platform; or PMO_PLATFORM_CONFIG_ROOT
                        env var). Used by integration tests + sandboxed dry-runs
                        to isolate from operator state. Forwarded to
                        setup-workspace.sh, AND read by Phase 2 for the
                        Cowork install path.
  --help                Show this help and exit.

Any other options are forwarded to docs/scripts/setup-workspace.sh.

For the canonical install procedure including prerequisites and troubleshooting,
see docs/INSTALL.md.
USAGE
}

# --- Preflight: confirm this directory looks like a valid pmo-platform clone ---
preflight() {
  local missing=0
  for required in "${VERSION_FILE}" "${MANIFEST_FILE}" "${SETUP_WORKSPACE_SCRIPT}" "${ORCHESTRATE_LIB}"; do
    if [ ! -f "${required}" ]; then
      err "Required file missing: ${required}"
      missing=1
    fi
  done
  if [ "${missing}" -ne 0 ]; then
    err
    err "install.sh must be run from the root of a pmo-platform clone."
    err "Detected repo root: ${REPO_ROOT}"
    err "If you just cloned, ensure you ran: cd \$(basename pmo-platform)"
    exit 65
  fi

  if ! command -v python3 >/dev/null 2>&1; then
    err "python3 not found on PATH."
    err "On macOS, install via Xcode Command Line Tools: xcode-select --install"
    exit 69
  fi
}

# --- Phase 1: workspace bootstrap (delegates to setup-workspace.sh) ---
phase_workspace_bootstrap() {
  info "Phase 1: workspace bootstrap (docs/scripts/setup-workspace.sh)"
  # Forward operator args; force --source-repo to this clone so the README's
  # `git clone … && cd … && ./install.sh` flow works without operator-side
  # path math.
  #
  # Exit-code capture pattern: `cmd || rc=$?` — capture BEFORE testing. The
  # natural-looking alternative `if ! cmd; then rc=$?; fi` is broken in every
  # bash, including bash 3.2: the `!` operator resets `$?` to 0 before the
  # `then` block runs. CI systems checking $? would see exit 0 even on a
  # hard failure. This is the canonical bash idiom for "run command, capture
  # exit code, decide based on it."
  local rc=0
  "${SETUP_WORKSPACE_SCRIPT}" --source-repo "${REPO_ROOT}" "$@" || rc=$?
  if [ "${rc}" -ne 0 ]; then
    err "Workspace bootstrap (setup-workspace.sh) failed with exit code ${rc}."
    err "Skill deployment NOT attempted. Re-run with --dry-run to inspect."
    exit "${rc}"
  fi
}

# --- Phase 2: skill deployment (closes QA F5) ---
# $1: the config root to hand to deploy.sh, or empty. Set for this one call, in a
# subshell, so nothing else in the run sees it.
phase_skill_deploy() {
  local config_root="${1:-}"
  info "Phase 2: skill deployment (core/deploy/deploy.sh --deploy)"
  # shellcheck disable=SC1090
  source "${ORCHESTRATE_LIB}"
  (
    if [ -n "${config_root}" ]; then
      info "Phase 2 deploy config root: ${config_root}"
      export PMO_PLATFORM_CONFIG_ROOT="${config_root}"
    fi
    phase_deploy_skills
  )
}

# --- people-roster scaffold (#2040) ---
# Create-once: copy the tracked de-identified template to the operator's
# people-roster.yaml ONLY IF absent. Phase 1 (setup-workspace.sh) already does
# this on a normal install; this is an idempotent belt-and-suspenders guard keyed
# on the same resolver, so it is a no-op when the file already exists — and it
# NEVER clobbers a filled roster (operator PII; a clobber is IRREVERSIBLE).
# <ws_root> empty → resolver default. No dry-run branch: install main returns
# before this is reached under --dry-run.
scaffold_roster() {
  local ws_root="$1"
  local lib="${REPO_ROOT}/core/deploy/lib-instance-path.sh"
  local template="${REPO_ROOT}/operations/templates/people-roster-template.yaml"
  [ -f "${lib}" ] || { info "Resolver lib absent; roster scaffold handled by Phase 1."; return 0; }
  [ -f "${template}" ] || { info "Roster template absent; skipping scaffold."; return 0; }
  # shellcheck disable=SC1090
  source "${lib}"
  local roster_file
  if [ -n "${ws_root}" ]; then
    roster_file="$(pmo_people_roster_for "${ws_root}")"
  else
    roster_file="$(pmo_people_roster)"
  fi
  if [ -f "${roster_file}" ]; then
    return 0
  fi
  mkdir -p "$(dirname "${roster_file}")"
  # Created at the leak-risk policy (0600).
  ( umask 077; cp "${template}" "${roster_file}" )
  info "Scaffolded people-roster → ${roster_file}"
}

# --- Main ---
main() {
  # Short-circuit on --help so we don't run skill deployment after a usage print.
  for arg in "$@"; do
    case "${arg}" in
      --help|-h) usage; exit 0 ;;
    esac
  done

  # Make both roots absolute before any phase reads them. The Phase 2 deploy runs from the
  # clone, where a relative one names another folder. An empty value stays empty, so that
  # setup-workspace.sh refuses it as before. A value that starts with "-" is refused here: the
  # folder was left out and the next option taken for it, and made absolute that name would
  # pass for a folder.
  local left=$# prev="" ws_flag=0
  while [ "${left}" -gt 0 ]; do
    arg="$1"
    shift
    case "${prev}" in
      --workspace-root|--config-root)
        [ "${prev}" = "--workspace-root" ] && ws_flag=1
        case "${arg}" in
          '') ;;
          -*) err "${prev} needs a folder; '${arg}' starts with '-' (for a folder of that name, write ./${arg})"; exit 64 ;;
          *)  arg="$(absolute_path "${arg}")" ;;
        esac ;;
    esac
    set -- "$@" "${arg}"
    prev="${arg}"
    left=$((left - 1))
  done
  if [ -n "${PMO_PLATFORM_CONFIG_ROOT:-}" ]; then
    PMO_PLATFORM_CONFIG_ROOT="$(absolute_path "${PMO_PLATFORM_CONFIG_ROOT}")"
    export PMO_PLATFORM_CONFIG_ROOT
  fi

  # update.sh and doctor.sh read PMO_PLATFORM_WORKSPACE_ROOT; this script doesn't. Ignored in
  # silence, a sandbox given by variables would be installed into ${HOME}/Claude, with the
  # account's own skills as deploy targets. So stop, unless the flag decides or the variable
  # names that default anyway.
  local ws_var="${PMO_PLATFORM_WORKSPACE_ROOT:-}"
  if [ -n "${ws_var}" ] && [ "${ws_flag}" -eq 0 ]; then
    ws_var="$(absolute_path "${ws_var}")"
    if [ "${ws_var%/}" != "${HOME}/Claude" ] && [ ! "${ws_var}" -ef "${HOME}/Claude" ]; then
      err "PMO_PLATFORM_WORKSPACE_ROOT is set, but the installer takes its workspace root from the flag only."
      err "To install into that folder, add: --workspace-root '${ws_var}'"
      err "To install into ${HOME}/Claude, unset the variable."
      exit 64
    fi
  fi

  preflight
  phase_workspace_bootstrap "$@"

  # Under --dry-run, skill deployment would be a no-op preview; skip cleanly.
  for arg in "$@"; do
    if [ "${arg}" = "--dry-run" ]; then
      info "Skipping skill deployment phase under --dry-run."
      return 0
    fi
  done

  # --- Bridge --workspace-root to the Phase 2 deploy root (#611, R-A) ---
  # Phase 1 forwards --workspace-root to setup-workspace.sh; Phase 2 invokes
  # deploy.sh as a subprocess (via orchestrate.sh), which derives its targets
  # from PMO_PLATFORM_DEPLOY_ROOT (env-inherited). So when the operator sandboxes
  # the workspace, export the same root for deploy → skills land under
  # <PATH>/.claude/skills, never the live ~. Exported ONLY when the flag is
  # present; absent it, deploy.sh's $HOME default applies (byte-identical to the
  # normal install). Last occurrence wins (matches getopt-style override).
  # --config-root is picked up here as well, because deploy.sh takes
  # [paths].cowork_install_path from that root. It is handed to phase_skill_deploy and
  # not exported: the roster scaffold below sources lib-instance-path.sh, which acts on
  # a set PMO_PLATFORM_CONFIG_ROOT itself. Given by variable, deploy.sh inherits it.
  local ws_root="" cfg_root=""
  prev=""
  for arg in "$@"; do
    case "${prev}" in
      --workspace-root) ws_root="${arg}" ;;
      --config-root)    cfg_root="${arg}" ;;
    esac
    prev="${arg}"
  done
  if [ -n "${ws_root}" ]; then
    export PMO_PLATFORM_DEPLOY_ROOT="${ws_root}"
    info "Phase 2 deploy root set from --workspace-root: ${ws_root}"
  fi

  # Idempotent roster scaffold (no-op if Phase 1 already created it; never clobbers).
  scaffold_roster "${ws_root}"

  phase_skill_deploy "${cfg_root}"

  printf '\n' >&2
  printf '======================================================================\n' >&2
  printf 'pmo-platform install complete.\n' >&2
  printf '  Next: read docs/GETTING_STARTED.md for the first-task walkthrough.\n' >&2
  printf '======================================================================\n' >&2
}

main "$@"
