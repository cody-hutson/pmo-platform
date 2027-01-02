#!/usr/bin/env bash
# setup-workspace.sh — Workspace bootstrap for pmo-platform v2
#
# Creates the user-workspace layout, resolves template tokens, installs hooks,
# and configures Claude Code settings on a fresh device.
#
# Idempotent: safe to re-run; reads .workspace-setup.state at entry to determine
# fresh-install vs re-bootstrap vs guided-recovery routing.
#
# Source-of-truth spec: the workspace-bootstrap Stage 5 Solutioning spec.
# Adversarial counter-designs absorbed per the Phase A6.5 review:
#   - PR-1 (Major): hook count corrected to 10 (empirical via
#       `ls core/hooks/*.sh | wc -l` 2026-05-28); install loop is data-driven
#       (whatever .sh files appear in source core/hooks/)
#   - PR-3 + FM-6 (Major): `tests/` subdir declared OUT-OF-SCOPE (source-tree only;
#       NOT installed to workspace `.claude/hooks/` — developer tests stay
#       in the source repo)
#   - FM-1 (BLOCKER): `set -Eeuo pipefail` (note -E for errtrace) + EXIT-trap
#       with explicit INSTALL_COMPLETE flag; per-phase ROLLBACK_OPS sequence
#       iterated in reverse via temp-file-backed list
#   - FM-2 (Major): hook drift decisions cached in state schema
#       (`hook_drift_decisions` map: { basename: { source_sha_seen, operator_decision } })
#   - FM-3 (BLOCKER): `verification_passed` field; state file written AFTER
#       post-install verification gate; branch (c) routes on verification_passed != true
#   - FM-4 (Major): `install_mode` enum ("fresh-install" | "init-only-state" |
#       "rebootstrapped") + `verified_artifacts` flag map
#   - FM-5 (Major): active token set derived from templates via grep, NOT
#       hardcoded 11-token vocabulary; prompts only for tokens actually substituted
#   - CD-2 (Major): inherits checksum-based copy pattern semantics from
#       core/deploy/deploy.sh S-2 mechanism (per `.claude/rules/skill-deployment.md`)
#   - CD-4 (Minor): cross-platform deferral documented inline; script
#       references the Stage 5 spec deferral context (operator records the
#       tracking item at Stage 13 disposition per the spec — keeps the
#       script self-contained without placeholder leak)
#   - CD-5 (Major): hook verification runs a behavioral test (invokes hook
#       with benign JSON payload via stdin; asserts exit 0) NOT just SHA equality
#
# Token substitution: Python `str.replace()` (NOT sed) per the template-
#   substitution Tier 1 contract — sed has metacharacter edge cases (/, &,
#   single-quote, newline) and FM-1 + CD-1 of the adversarial review
#   canonicalized Python `str.replace()` as the choice.
#
# Bash version compatibility: written to run under macOS system bash 3.2.57
# (Darwin 25.x default). NO associative arrays (declare -A), NO parameter
# transformation (${var@Q}). State maps marshalled via JSON files + jq;
# heavy lifting delegated to Python (always-present via /usr/bin/python3
# on Darwin 23+).
#
# Usage:
#   ./setup-workspace.sh [--source-repo PATH] [--workspace-root PATH]
#                        [--init-only-state] [--reconcile-config]
#                        [--non-interactive] [--dry-run] [--help]
#
# Exit codes (sysexits(3)):
#   0   — success
#   1   — generic failure (validation, operator-cancel)
#   64  — EX_USAGE (invalid argv)
#   66  — EX_NOINPUT (a required input is unavailable and nothing was modified: the source repo, a template or a restore input is missing, its canonical root cannot be resolved, or an unattended run needs an operator's answer)
#   69  — EX_UNAVAILABLE (missing prerequisite)
#   73  — EX_CANTCREAT (mkdir/cp failed)
#   74  — EX_IOERR (write failure)
#   75  — EX_TEMPFAIL (--refresh-hooks DECLINED >=1 hook: the bundle is coherent, but a
#         deployed control is not the merged version. Distinct from the failed-to-run
#         codes above, which mean the refresh did not complete; this one means it
#         completed and left something behind. Raised AFTER the success mark, so it
#         never rolls the refreshed bundle back. --reconcile-hooks is the remedy.)
#   78  — EX_CONFIG (non-Darwin platform; cross-platform deferred)
#   130 — SIGINT (operator Ctrl-C)

# FM-1 absorption: -E enables errtrace; -e exits on first unhandled failure;
# -u exits on undefined-var reference; -o pipefail propagates non-rightmost
# pipeline failures. Combined with EXIT trap + INSTALL_COMPLETE flag.
set -Eeuo pipefail

# --- Section 1: Constants + defaults ---
readonly DEFAULT_WORKSPACE_ROOT="${HOME}/Claude"
readonly DEFAULT_SOURCE_REPO="${DEFAULT_WORKSPACE_ROOT}/pmo-platform"
readonly STATE_FILE_NAME=".workspace-setup.state"
readonly STATE_SCHEMA_VERSION="1.0"
readonly SCRIPT_VERSION="v1.04"
# Canonical operator config (per composition-surface-spec.md + depersonalization-spec.md §2).
# XDG-spec location; structured TOML. The key set this script emits is NOT enumerated
# here — it is DERIVED from core/config/operator-toml-schema.json (the sections whose
# `delivery` is "delivered"). Enumerating it in prose is what let the schema drift.
# Per-workspace override (optional). Loaded after operator.toml; fields here win.
readonly OPERATOR_LOCAL_TOML_BASENAME="operator.local.toml"
# Hook count safety floor; current expected count is 10. Loop is data-driven.
readonly EXPECTED_HOOK_COUNT_MIN=8
# Composition-surface install floor (per composition-surface-spec.md §1).
# Empirically 14 files at present; loop is data-driven from manifest.
readonly EXPECTED_SEED_FILE_COUNT_MIN=10
# Declared non-interactive defaults for the two required identity tokens that
# have NO environment source to derive from (unlike NAME/EMAIL/GIT_EMAIL, which
# derive from `git config --global`). Named constants rather than inline
# literals so they are greppable and single-sourced. Reachable ONLY under
# --non-interactive; the interactive path is unchanged and still has no default.
readonly NI_DEFAULT_ROLE_TITLE="Operator"
readonly NI_DEFAULT_ORGANIZATION="Unspecified"
# Composition library — provides Pattern C write primitive + manifest helpers.
# Sourced lazily in install_composition_surface_files (after SOURCE_REPO is set).
LIB_COMPOSITION_SOURCED=0

# Sandbox roots for test isolation (closes QA F9). Defaults match the canonical
# XDG-spec location; env var and CLI flag let integration tests and dry-runs
# isolate cleanly without writing into the operator's real $HOME.
#
#   Precedence: --config-root CLI flag > PMO_PLATFORM_CONFIG_ROOT env var
#               > $HOME-based default
readonly DEFAULT_CONFIG_ROOT="${PMO_PLATFORM_CONFIG_ROOT:-${HOME}/.config/pmo-platform}"
CONFIG_ROOT=""              # resolved in parse_argv → finalize_paths
OPERATOR_TOML=""            # derived from CONFIG_ROOT

# User-scope settings surface — the re-home target for the PreToolUse hook wiring
# (#4436). Same sandbox-root pattern as CONFIG_ROOT above: a --user-settings flag and
# a PMO_USER_SETTINGS_FILE env var let integration tests point this at a sandbox
# instead of the operator's real ${HOME}/.claude/settings.json.
#
#   Precedence: --user-settings CLI flag > PMO_USER_SETTINGS_FILE env var
#               > $HOME-based default
readonly DEFAULT_USER_SETTINGS="${PMO_USER_SETTINGS_FILE:-${HOME}/.claude/settings.json}"
USER_SETTINGS=""            # resolved in parse_argv

# The runtime-native operator settings overlay (ADR-121 §Decision 7). Layer 2:
# operator-owned, git-ignored, merged by Claude Code itself, and NEVER written by
# the platform beyond a create-once empty scaffold. It is the destination the
# settings guard migrates operator-added keys to before the managed
# .claude/settings.json is regenerated.
readonly SETTINGS_LOCAL_BASENAME="settings.local.json"

# --- Section 2: Mutable state (scalars only; bash-3.2-compatible) ---
WORKSPACE_ROOT=""
SOURCE_REPO=""
# The canonical root of the source repo and the resolver tier that supplied it, set once
# per recording flow by resolve_canonical_source_root (Section 8b).
CANONICAL_SOURCE_ROOT=""
CANONICAL_SOURCE_ROOT_SOURCE=""
INIT_ONLY_STATE=0
REFRESH_HOOKS=0
REHOME_HOOK_WIRING=0
REFRESH_SETTINGS=0
RECONCILE_CONFIG=0
RECONCILE_ANSWERS=""        # JSON of prompt answers for undefaulted keys (#5739)
RESTORE_HOOKS=0
RESTORE_GENERATION=""       # empty = newest durable generation (#5662)
LIST_HOOK_SNAPSHOTS=0
RECONCILE_HOOKS=0
FORCE_REGEN=0
NON_INTERACTIVE=0
DRY_RUN=0
INSTALL_COMPLETE=0

# Refresh-flow bookkeeping (#5251). Three space-delimited/counter globals, set by
# install_hook_with_checksum and read by refresh_hooks_flow and its post-conditions.
#
# RECONCILE_HOOKS_FORCE is the RECOVERY role, not the discriminator: it is set only by
# reconcile_hooks_flow, never by a plain refresh, and it makes the refresh-mode block
# overwrite without consulting either oracle. That separation is the whole reason the
# force path and the git-history discriminator can coexist -- one decides on evidence,
# the other executes an operator's decision about a copy only the operator can adjudicate.
#
# REFRESH_DEPLOYED_HOOKS is the FIELD SCOPE of persist_hook_checksums_to_state, and it is
# load-bearing rather than an optimization. See that function's header.
RECONCILE_HOOKS_FORCE=0
REFRESH_DEPLOYED_HOOKS=""   # space-delimited basenames this run actually deployed
REFRESH_DECLINED_NAMES=""   # space-delimited basenames this run declined to update
REFRESH_DECLINED_COUNT=0

# settings.json baseline (ADR-121 §Decision 2). Two hashes with ADR-014's exact
# semantics, relocated from an in-file marker fence — which JSON cannot carry
# (composition-surface-spec.md §2.3) — to the installer's durable state file:
#   SETTINGS_TEMPLATE_SHA  = SHA-256 of core/settings.json.template — the
#                            REGENERATION TRIGGER (managed_sha analogue).
#   SETTINGS_INSTALLED_SHA = SHA-256 of the file as the platform last wrote it —
#                            the TAMPER ANCHOR (installed_sha analogue).
# Empty means "no baseline recorded", which the guard treats as S-2 (classify
# structurally before writing) — never as "unchanged".
SETTINGS_TEMPLATE_SHA=""
SETTINGS_INSTALLED_SHA=""
SETTINGS_GUARD_STATE=""     # S-0..S-5, set by settings_guard_and_regen
SUPPRESS_VALIDATE_HINT=0    # set when guided-recovery exits without doing work
INSTALL_MODE=""             # "fresh-install" | "init-only-state" | "rebootstrapped"
STATE_FILE=""
ACTIVE_TOKENS=""            # space-delimited; computed from templates
SESSION_TMPDIR=""           # scratch dir for temp JSON files

# Per-run scratch JSON files (paths set in init_session_tmpdir; replace
# associative arrays). Each is a small JSON file under SESSION_TMPDIR.
TOKENS_FILE=""              # { "[OPERATOR_NAME]": "value", ... }
CHECKSUMS_FILE=""           # { "block-destructive.sh": "sha256", ... }
DRIFT_DECISIONS_FILE=""     # { "block-destructive.sh": {"operator_decision":"skip","source_sha_seen":"..."} }
ARTIFACTS_FILE=""           # { "templates_substituted": true, ... }
DIRS_CREATED_FILE=""        # newline-separated paths created this run
ROLLBACK_OPS_FILE=""        # newline-separated "kind:target" entries

# --- Section 3: Usage banner ---
usage() {
  cat <<'USAGE'
Usage: setup-workspace.sh [OPTIONS]

Bootstrap a workspace for pmo-platform.

Options:
  --source-repo PATH      Path to cloned pmo-platform (default: ${HOME}/Claude/pmo-platform)
  --workspace-root PATH   Workspace destination (default: ${HOME}/Claude).
                          There is no variable for this one: if
                          PMO_PLATFORM_WORKSPACE_ROOT names another folder and
                          the flag is missing, this script stops.
  --config-root PATH      Root for operator config writes (default:
                          ${HOME}/.config/pmo-platform; can also be set via
                          PMO_PLATFORM_CONFIG_ROOT env var). Used by integration
                          tests + sandboxed dry-runs to isolate from operator
                          state.
  --init-only-state       Bootstrap only the .workspace-setup.state marker;
                          empirically verify artifacts but perform no install operations
  --refresh-hooks         Re-deploy ONLY the security-hook bundle (hooks +
                          co-shipped primitives + lib/) into an EXISTING workspace,
                          reusing the same drift-preserving install path as a full
                          run. Skips the scaffold/token/skill phases. This is the
                          path update.sh uses so a hook/helper security fix reaches
                          an already-installed workspace (#3430).
  --restore-hooks [GEN]   Put the deployed hook bundle back to a durable snapshot captured
                          by --refresh-hooks. With no GEN, restores the NEWEST generation.
                          Snapshots live under <config-root>/hook-bundle-backups/ and
                          OUTLIVE the run that created them, so this works after a refresh
                          has already succeeded and after a kill that never ran the EXIT
                          trap -- the two shapes the in-run rollback cannot cover (#5662).
                          Files NOT present in the restored generation are REMOVED, so the
                          result is the generation exactly rather than the generation merged
                          with whatever a release added; the count is reported. Every
                          restored file is verified by recomputed SHA-256 before success is
                          claimed. Takes its own snapshot first, so a bad restore is itself
                          recoverable.
  --reconcile-hooks       Force the deployed security-hook bundle back to SOURCE, without a
                          full re-bootstrap. The recovery path for a hook --refresh-hooks
                          reports as DIVERGENT: it consults neither the recorded baseline
                          nor git history, because overriding them is what it is for. Same
                          scope as --refresh-hooks -- hooks, co-shipped primitives and lib/
                          only; no scaffold, token, template or skill phases. Takes the same
                          durable pre-write snapshot, so a reconcile is itself recoverable
                          via --restore-hooks. Use --refresh-hooks for routine updates; a
                          stale PLATFORM copy is refreshed by that path automatically and
                          needs no force.
  --list-hook-snapshots   List the durable hook-bundle snapshots and their file counts.
  --rehome-hook-wiring    Merge the PreToolUse hook wiring from
                          core/settings.json.template into the USER-scope settings
                          surface, so sessions rooted in the repo, in a worktree, or
                          anywhere outside the workspace project root resolve the
                          hooks at all (#4436). Merges the PreToolUse object ONLY,
                          and saves the list of its entries in the workspace's
                          install record -- never SessionStart, never Stop, never
                          any non-hooks key -- and preserves every unrelated key
                          already in the target. An entry that is not the platform's
                          stays, with its matcher, and is named. A platform entry
                          that was edited is reset. One the platform dropped is
                          removed if an earlier run wrote it. Idempotent: a run with
                          nothing to change leaves the settings file as it is.
                          Deliberately NOT part of any other flow: it writes outside
                          the workspace root and it turns enforcement on for sessions
                          that previously had none, so it is an explicit operator
                          act, ordered AFTER script-allowlist reconciliation. Copies
                          the target to .pmo-bak first; later runs that change
                          something write .pmo-bak-<time>-<pid>. No copy is ever
                          overwritten. With --dry-run it names what it would keep
                          and remove.
  --user-settings PATH    User-scope settings file (default:
                          ${HOME}/.claude/settings.json; can also be set via
                          PMO_USER_SETTINGS_FILE env var). Used by integration tests
                          + sandboxed dry-runs to isolate from operator state.
  --refresh-settings      Re-render ONLY the managed .claude/settings.json into an
                          EXISTING workspace, under the baseline-anchored guard
                          (ADR-121): an untouched platform copy is regenerated, and
                          operator-added keys are migrated to
                          .claude/settings.local.json and backed up BEFORE the
                          rewrite. Skips the scaffold/hook/skill phases. This is the
                          path update.sh uses so a hook REGISTRATION reaches an
                          already-installed workspace, the sibling of --refresh-hooks
                          (which delivers only the hook SCRIPTS).
  --force-regen           Force the settings re-render even when both recorded
                          baselines match (the S-0 no-op skip). The guard still runs
                          first — this never bypasses operator-key migration.
  --reconcile-config      Converge an EXISTING operator.toml on the declared schema
                          (core/config/operator-toml-schema.json) and exit. Backfills
                          a missing key from its declared default, preserves every
                          non-empty operator-set value, and never removes a key.
                          A missing key that carries NO default is prompted for;
                          declining leaves it absent. Under --non-interactive (or a
                          closed stdin) such a key is left absent and the run exits
                          66 naming it — no value is ever invented and nothing hangs.
                          Creates no directories, installs no hooks, deploys no
                          skills, writes no state file.
  --non-interactive       Resolve every token from its declared default and never
                          read stdin. A required token with no available default
                          fails with a non-zero exit naming the token; no value is
                          ever silently substituted. Intended for scripted /
                          sandboxed installs. Does not change interactive behavior.
  --dry-run               Preview planned actions; perform no state mutation
  --help                  Show this help

Idempotency:
  The script reads ${CLAUDE_WORKSPACE_ROOT}/.claude/.workspace-setup.state at
  entry to determine routing:
    (a) ABSENT        → fresh-install (creates dirs, resolves tokens, installs hooks)
    (b) VALID         → re-bootstrap (reads cache, reconciles drift)
    (c) CORRUPT       → guided recovery (prompts repair/backup/exit; under
                        --non-interactive it prompts nothing and exits 66 unmodified)

  Per-file hook drift decisions cached in state to avoid re-prompting on
  unchanged inputs across re-runs.

Platform:
  Darwin-only on current release. Cross-platform (Linux/WSL) deferred per
  Stage 5 Solutioning Recommendation #3.
USAGE
}

# --- Section 4: Logging helpers ---
log()  { printf '%s\n' "$*" >&2; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
err()  { printf 'ERROR: %s\n' "$*" >&2; }
info() { printf 'INFO: %s\n' "$*" >&2; }

# --- Section 5: Session tmpdir for scratch JSON files ---
init_session_tmpdir() {
  SESSION_TMPDIR=$(mktemp -d -t workspace-setup.XXXXXX)
  TOKENS_FILE="${SESSION_TMPDIR}/tokens.json"
  CHECKSUMS_FILE="${SESSION_TMPDIR}/checksums.json"
  DRIFT_DECISIONS_FILE="${SESSION_TMPDIR}/drift_decisions.json"
  ARTIFACTS_FILE="${SESSION_TMPDIR}/artifacts.json"
  DIRS_CREATED_FILE="${SESSION_TMPDIR}/dirs_created.txt"
  ROLLBACK_OPS_FILE="${SESSION_TMPDIR}/rollback_ops.txt"
  printf '{}\n' > "${TOKENS_FILE}"
  printf '{}\n' > "${CHECKSUMS_FILE}"
  printf '{}\n' > "${DRIFT_DECISIONS_FILE}"
  printf '{"templates_substituted":false,"hooks_installed":false,"tokens_resolved":false,"directories_created":false}\n' > "${ARTIFACTS_FILE}"
  : > "${DIRS_CREATED_FILE}"
  : > "${ROLLBACK_OPS_FILE}"
}

cleanup_session_tmpdir() {
  if [ -n "${SESSION_TMPDIR}" ] && [ -d "${SESSION_TMPDIR}" ]; then
    rm -rf "${SESSION_TMPDIR}" 2>/dev/null || true
  fi
}

# JSON map helpers (bash-3.2-compatible alternatives to declare -A)
json_set() {
  # json_set FILE KEY VALUE
  local file="$1" key="$2" value="$3"
  local tmp; tmp=$(mktemp -t json_set.XXXXXX)
  KEY="${key}" VALUE="${value}" python3 -c '
import json
import os
import sys
with open(sys.argv[1], "r") as f:
    data = json.load(f)
data[os.environ["KEY"]] = os.environ["VALUE"]
with open(sys.argv[2], "w") as f:
    json.dump(data, f, indent=2)
' "${file}" "${tmp}"
  mv "${tmp}" "${file}"
}

json_set_bool() {
  # json_set_bool FILE KEY (true|false)
  local file="$1" key="$2" value="$3"
  local tmp; tmp=$(mktemp -t json_set_bool.XXXXXX)
  KEY="${key}" VALUE="${value}" python3 -c '
import json
import os
import sys
with open(sys.argv[1], "r") as f:
    data = json.load(f)
data[os.environ["KEY"]] = (os.environ["VALUE"] == "true")
with open(sys.argv[2], "w") as f:
    json.dump(data, f, indent=2)
' "${file}" "${tmp}"
  mv "${tmp}" "${file}"
}

json_set_obj() {
  # json_set_obj FILE KEY SUBKEY1 VAL1 SUBKEY2 VAL2 ...
  local file="$1" key="$2"; shift 2
  local sub_kvs="" k v
  while [ $# -gt 0 ]; do
    k="$1"; v="$2"; shift 2
    sub_kvs="${sub_kvs}${k}=${v}"$'\n'
  done
  local tmp; tmp=$(mktemp -t json_set_obj.XXXXXX)
  KEY="${key}" SUB_KVS="${sub_kvs}" python3 -c '
import json
import os
import sys
with open(sys.argv[1], "r") as f:
    data = json.load(f)
obj = {}
for line in os.environ["SUB_KVS"].splitlines():
    if "=" in line:
        k, _, v = line.partition("=")
        obj[k] = v
data[os.environ["KEY"]] = obj
with open(sys.argv[2], "w") as f:
    json.dump(data, f, indent=2)
' "${file}" "${tmp}"
  mv "${tmp}" "${file}"
}

json_get() {
  # json_get FILE KEY -- prints value or empty
  local file="$1" key="$2"
  KEY="${key}" python3 -c '
import json
import os
import sys
try:
    with open(sys.argv[1], "r") as f:
        data = json.load(f)
    val = data.get(os.environ["KEY"], "")
    if isinstance(val, bool):
        print("true" if val else "false")
    elif isinstance(val, dict):
        print(json.dumps(val))
    else:
        print(val if val is not None else "")
except Exception:
    print("")
' "${file}" 2>/dev/null
}

json_has_key() {
  # json_has_key FILE KEY -- prints "true" or "false"
  local file="$1" key="$2"
  KEY="${key}" python3 -c '
import json
import os
import sys
try:
    with open(sys.argv[1], "r") as f:
        data = json.load(f)
    print("true" if os.environ["KEY"] in data else "false")
except Exception:
    print("false")
' "${file}" 2>/dev/null
}

json_get_obj_field() {
  # json_get_obj_field FILE KEY SUBKEY
  local file="$1" key="$2" subkey="$3"
  KEY="${key}" SUBKEY="${subkey}" python3 -c '
import json
import os
import sys
try:
    with open(sys.argv[1], "r") as f:
        data = json.load(f)
    obj = data.get(os.environ["KEY"], {})
    if isinstance(obj, dict):
        print(obj.get(os.environ["SUBKEY"], ""))
    else:
        print("")
except Exception:
    print("")
' "${file}" 2>/dev/null
}

json_keys() {
  # json_keys FILE — emits keys one per line
  local file="$1"
  python3 -c '
import json
import sys
with open(sys.argv[1], "r") as f:
    data = json.load(f)
for k in data:
    print(k)
' "${file}" 2>/dev/null
}

# --- Section 6: Platform detection (must run first; no state mutation) ---
# Non-Darwin is a SOFT, opt-in-bypassable gate (v3.91 / #303), not a hard fail.
# CI and #304's cross-platform matrix set PMO_ALLOW_NON_DARWIN=1 so the non-macOS
# legs can run past this point. Default (env unset) preserves the protective
# exit 78: the working bash-free cross-platform install is a later arc (#47/#48),
# so a silent proceed into the bash-only phases (setup + deploy.sh) would
# half-install on an unsupported platform. EX_CONFIG(78) is retained for the
# genuinely-unsupported (un-opted-in) case, per Stage-5 DD-4/REC-3.
check_platform() {
  if [ "$(uname -s)" != "Darwin" ]; then
    if [ -n "${PMO_ALLOW_NON_DARWIN:-}" ]; then
      warn "Non-Darwin platform ($(uname -s)); proceeding under PMO_ALLOW_NON_DARWIN."
      warn "Cross-platform install is in progress (#47/#48); bash-only phases may not complete."
      return 0
    fi
    err "setup-workspace.sh is Darwin-only on current release."
    err "Set PMO_ALLOW_NON_DARWIN=1 to proceed on non-macOS (CI / cross-platform matrix)."
    err "Current platform: $(uname -s)"
    exit 78
  fi
}

# --- Section 7: Argv parsing ---
parse_argv() {
  local ws_flag=0 ws_var="${PMO_PLATFORM_WORKSPACE_ROOT:-}"
  WORKSPACE_ROOT="$DEFAULT_WORKSPACE_ROOT"
  SOURCE_REPO="$DEFAULT_SOURCE_REPO"
  CONFIG_ROOT="$DEFAULT_CONFIG_ROOT"
  while [ $# -gt 0 ]; do
    case "$1" in
      --source-repo)
        if [ -z "${2:-}" ]; then err "--source-repo requires PATH"; exit 64; fi
        SOURCE_REPO="$2"; shift 2 ;;
      --workspace-root)
        if [ -z "${2:-}" ]; then err "--workspace-root requires PATH"; exit 64; fi
        WORKSPACE_ROOT="$2"; ws_flag=1; shift 2 ;;
      --config-root)
        if [ -z "${2:-}" ]; then err "--config-root requires PATH"; exit 64; fi
        CONFIG_ROOT="$2"; shift 2 ;;
      --init-only-state)
        INIT_ONLY_STATE=1; shift ;;
      --refresh-hooks)
        REFRESH_HOOKS=1; shift ;;
      --restore-hooks)
        RESTORE_HOOKS=1; shift
        # Optional positional generation. Anything starting with `-` is the NEXT flag, not a
        # generation id, so `--restore-hooks --dry-run` parses the way it reads.
        case "${1:-}" in
          ""|-*) : ;;
          *) RESTORE_GENERATION="$1"; shift ;;
        esac ;;
      --list-hook-snapshots)
        LIST_HOOK_SNAPSHOTS=1; shift ;;
      --reconcile-hooks)
        RECONCILE_HOOKS=1; shift ;;
      --rehome-hook-wiring)
        REHOME_HOOK_WIRING=1; shift ;;
      --user-settings)
        if [ -z "${2:-}" ]; then err "--user-settings requires PATH"; exit 64; fi
        USER_SETTINGS="$2"; shift 2 ;;
      --refresh-settings)
        REFRESH_SETTINGS=1; shift ;;
      --reconcile-config)
        RECONCILE_CONFIG=1; shift ;;
      --force-regen)
        FORCE_REGEN=1; shift ;;
      --non-interactive)
        NON_INTERACTIVE=1; shift ;;
      --dry-run)
        DRY_RUN=1; shift ;;
      --help|-h)
        usage; exit 0 ;;
      *)
        err "Unknown argument: $1"
        usage
        exit 64 ;;
    esac
  done

  # update.sh and doctor.sh read PMO_PLATFORM_WORKSPACE_ROOT; an install doesn't. Ignored in
  # silence, a sandbox given by variables would be set up in the default workspace, and
  # install.sh would go on to deploy into the account's own skills. So stop, unless the flag
  # decides or the variable names the default anyway. Every install entry comes through here,
  # and so do the maintenance calls (--refresh-hooks and its like), which act on a workspace too.
  if [ -n "${ws_var}" ] && [ "${ws_flag}" -eq 0 ]; then
    case "${ws_var}" in /*) ;; *) ws_var="${PWD}/${ws_var}" ;; esac
    if [ "${ws_var%/}" != "${DEFAULT_WORKSPACE_ROOT}" ] && [ ! "${ws_var}" -ef "${DEFAULT_WORKSPACE_ROOT}" ]; then
      err "PMO_PLATFORM_WORKSPACE_ROOT is set, but this script takes its workspace root from --workspace-root only."
      err "To use that folder, add: --workspace-root '${ws_var}'"
      if [ "${CONFIG_ROOT}" = "${HOME}/.config/pmo-platform" ]; then
        err "For a sandbox, add --config-root with a folder in it too. Without that flag your own config is used, and install.sh also updates your application's own skills."
      fi
      err "To use ${DEFAULT_WORKSPACE_ROOT}, unset the variable."
      exit 64
    fi
  fi

  finalize_paths
  STATE_FILE="${WORKSPACE_ROOT}/.claude/${STATE_FILE_NAME}"
}

# Derived paths — computed after parse_argv so --config-root overrides take
# effect before any write path is referenced. Made readonly to preserve the
# safety property the previous top-level constants gave.
finalize_paths() {
  OPERATOR_TOML="${CONFIG_ROOT}/operator.toml"
  [ -n "${USER_SETTINGS}" ] || USER_SETTINGS="${DEFAULT_USER_SETTINGS}"
  readonly OPERATOR_TOML CONFIG_ROOT USER_SETTINGS
}

# --- Section 8: Prerequisite checks ---
# jq must be at a hook-reachable ABSOLUTE path, not merely on $PATH: the security
# hooks pin PATH and probe a fixed allowlist, so a jq on $PATH but outside that
# allowlist (e.g. MacPorts) would satisfy `command -v` yet leave the hooks unable
# to find it. Keep this list in sync with the hook resolver (GHSA-9cjm-v22x-4x33).
hook_jq_present() {
  for cand in /usr/bin/jq /opt/homebrew/bin/jq /usr/local/bin/jq; do
    [ -x "$cand" ] && return 0
  done
  return 1
}
check_prereqs() {
  local missing=""
  command -v python3 >/dev/null 2>&1 || missing="${missing} python3"
  command -v shasum  >/dev/null 2>&1 || missing="${missing} shasum"
  command -v git     >/dev/null 2>&1 || missing="${missing} git"
  hook_jq_present || missing="${missing} jq"
  if [ -n "${missing}" ]; then
    err "Missing required tools:${missing}"
    err ""
    err "Hook-Blocked → User-Side Handoff per CLAUDE.md convention:"
    err "Run in your terminal:"
    err "  brew install${missing}"
    err "Then re-invoke this script."
    exit 69
  fi
  # `trash` is RECOMMENDED but not required (block-rm-prefer-trash.sh has
  # 3-tier fallback to osascript).
  if ! command -v trash >/dev/null 2>&1 && \
     [ ! -x "/opt/homebrew/opt/trash/bin/trash" ]; then
    warn "trash binary not found. block-rm-prefer-trash.sh will fall back to"
    warn "osascript (still functional). Recommended: brew install trash"
  fi
}

check_source_repo() {
  if [ ! -d "${SOURCE_REPO}" ]; then
    err "Source repo not found at: ${SOURCE_REPO}"
    err ""
    err "Clone pmo-platform first:"
    err "  git clone https://github.com/cody-hutson/pmo-platform.git ${SOURCE_REPO}"
    err ""
    err "Then re-invoke this script (optionally with --source-repo PATH)."
    exit 66
  fi
  if [ ! -d "${SOURCE_REPO}/core" ]; then
    err "Source repo does not contain core/ subdirectory: ${SOURCE_REPO}/core"
    err "Verify the clone is complete and on the correct branch."
    exit 66
  fi
  if [ ! -f "${SOURCE_REPO}/core/CLAUDE.md.template" ] || \
     [ ! -f "${SOURCE_REPO}/core/settings.json.template" ]; then
    err "Required templates not found:"
    err "  ${SOURCE_REPO}/core/CLAUDE.md.template"
    err "  ${SOURCE_REPO}/core/settings.json.template"
    err "Verify the source repo is on a branch that includes the config templates."
    exit 66
  fi
  # NOTE — the operator.toml schema declaration is deliberately NOT required here.
  # It is needed only by the flows that read or write operator.toml, and gating the
  # whole script on it aborts flows that never touch that file: --refresh-hooks
  # builds a partial mirror repo carrying only the two templates above, and a third
  # required file breaks it with an exit long before the flow it was aborting could
  # have failed on its own. The guard belongs at the point of use, and it is there:
  # both read_operator_toml and write_operator_toml exit non-zero with a named
  # message when the declaration is unreadable, and write_operator_toml additionally
  # refuses to write a truncated file when the declaration yields an empty key set.
}

# --- Section 8b: canonical source root (the install record) ---
# Resolved ONCE per recording flow and used TWICE: substituted for [PMO_PLATFORM_ROOT] by
# the composition install, and written to the state file as source_repo_path with the
# tier that supplied it — one value, so what the install bakes and what it records cannot
# differ for any surface this run writes. A source repo that is a linked worktree records
# its repository's main working tree. Computed, never asked: it reads no answer from stdin.
resolve_canonical_source_root() {
  [ -z "${CANONICAL_SOURCE_ROOT}" ] || return 0
  local lib="${SOURCE_REPO}/core/deploy/lib-composition.sh"
  if [ ! -f "${lib}" ] || [ ! -f "${SOURCE_REPO}/core/deploy/compose.py" ]; then
    warn "Composition library absent under ${SOURCE_REPO}; its canonical root cannot be resolved (see the state-file write)."
    return 0
  fi
  if [ "${LIB_COMPOSITION_SOURCED}" -eq 0 ]; then
    # shellcheck disable=SC1090
    source "${lib}"
    LIB_COMPOSITION_SOURCED=1
  fi
  local out="" rc=0
  out="$(lib_compose_resolve_root --declare-source "${SOURCE_REPO}")" || rc=$?
  if [ "${rc}" -ne 0 ] || [ -z "${out}" ]; then
    err "Cannot resolve a canonical root for the source repo ${SOURCE_REPO} (resolve-root exit ${rc})."
    err "Refusing to install; no install step has run. Install from the repository's main"
    err "checkout, or set PMO_PLATFORM_ROOT to it, then re-run."
    exit 66
  fi
  IFS=$'\t' read -r CANONICAL_SOURCE_ROOT CANONICAL_SOURCE_ROOT_SOURCE <<EOF
${out}
EOF
  info "Canonical source root: ${CANONICAL_SOURCE_ROOT} (${CANONICAL_SOURCE_ROOT_SOURCE}); recorded as source_repo_path"
}

# --- Section 9: Active token set computation (FM-5 absorption) ---
# The manifest is a THIRD grep input, not an accident of file layout (ADR-122
# §Decision 8). ADR-122 makes core/CLAUDE.md.template's whole body a managed
# section, so its authoring header — which declared the reserved token vocabulary
# — had to leave the template: an OPTIONAL token resolving empty would otherwise
# survive unsubstituted into the composed CLAUDE.md and fail run_verification_gate.
# The vocabulary declaration moved to core/deploy/composition-surface-manifest.sh
# and that file is grepped here, so ACTIVE_TOKENS is byte-identical across the
# move. Without this third input the set silently loses [OPERATOR_EMAIL],
# [OPERATOR_PHONE], [OPERATOR_GITHUB], [OPERATOR_HOMEDIR_PATH], and
# [COWORK_INSTALL_PATH_BASE] — the last being the token whose resolver/writer
# pairing was just repaired, so the regression would be a silent re-break.
compute_active_tokens() {
  ACTIVE_TOKENS=$(
    grep -hoE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' \
      "${SOURCE_REPO}/core/CLAUDE.md.template" \
      "${SOURCE_REPO}/core/settings.json.template" \
      "${SOURCE_REPO}/core/deploy/composition-surface-manifest.sh" \
      2>/dev/null \
    | sort -u \
    | tr '\n' ' '
  )
  if [ -z "${ACTIVE_TOKENS// /}" ]; then
    err "No substitution tokens found in templates. Templates may be malformed."
    exit 1
  fi
  info "Active token set: ${ACTIVE_TOKENS}"
}

# --- Section 10: State-marker detection + 3-branch routing ---
detect_state_and_route() {
  if [ ! -e "${STATE_FILE}" ]; then
    echo "fresh"
    return
  fi
  local schema_version
  schema_version=$(jq -r '.schema_version // empty' "${STATE_FILE}" 2>/dev/null || true)
  if [ -z "${schema_version}" ]; then
    echo "recovery"
    return
  fi
  if [ "${schema_version}" != "${STATE_SCHEMA_VERSION}" ]; then
    warn "State file schema version mismatch: found ${schema_version}, expected ${STATE_SCHEMA_VERSION}"
    echo "recovery"
    return
  fi
  # FM-3 absorption: state file lying about completion → guided recovery
  local verification_passed
  verification_passed=$(jq -r '.verification_passed // false' "${STATE_FILE}" 2>/dev/null)
  if [ "${verification_passed}" != "true" ]; then
    warn "State file present but verification_passed != true — routing to guided recovery"
    echo "recovery"
    return
  fi
  echo "rebootstrap"
}

# --- Section 11: operator.toml read/write (canonical per composition-surface-spec.md) ---
#
# THE SCHEMA IS DATA, NOT CODE. Both functions below derive everything they know
# about operator.toml — which keys exist, their type, their default-or-none, which
# sections are emitted, and the field→token map — from the declaration at
# core/config/operator-toml-schema.json. Adding a key is one JSON object and zero
# lines here. See ADR-140.
#
# This replaced three hand-maintained lists that had to be edited in lockstep and
# were not: MANAGED (16 tuples), MANAGED_SECTIONS (5), and field_to_token (10,
# whose own comment read "Edit BOTH or neither" after the v4.15 blanking defect —
# [paths].cowork_install_path resolves the token [COWORK_INSTALL_PATH_BASE], and
# the name asymmetry is exactly what drifted). Deriving them closes that class.
#
# [OPERATOR_FIRST_NAME] is derived from OPERATOR_NAME and not stored.

# Absolute path to the schema declaration. Deliberately a function rather than a
# file-header constant: SOURCE_REPO is not known until parse_argv runs.
operator_schema_file() {
  printf '%s\n' "${SOURCE_REPO}/core/config/operator-toml-schema.json"
}

read_operator_toml() {
  # Read operator.toml (canonical) into TOKENS_FILE. If absent, return 0 (no-op).
  # Per-workspace override at <WORKSPACE_ROOT>/operator.local.toml wins per-field.
  local primary="${OPERATOR_TOML}"
  local override="${WORKSPACE_ROOT:-${DEFAULT_WORKSPACE_ROOT}}/${OPERATOR_LOCAL_TOML_BASENAME}"
  if [ ! -f "${primary}" ] && [ ! -f "${override}" ]; then
    return 0
  fi
  S_TOKENS_FILE="${TOKENS_FILE}" \
  S_PRIMARY="${primary}" \
  S_OVERRIDE="${override}" \
  S_SCHEMA_FILE="$(operator_schema_file)" \
  python3 -c '
import json, os, sys

# DERIVED from the declaration — every key whose source is "token", paired with
# the token it resolves. No second hand-maintained list to drift out of step.
try:
    with open(os.environ["S_SCHEMA_FILE"], "r") as f:
        _schema = json.load(f)
except (IOError, OSError, ValueError) as e:
    sys.stderr.write("FATAL: cannot read operator.toml schema declaration at {}: {}\n".format(
        os.environ.get("S_SCHEMA_FILE", "<unset>"), e))
    sys.exit(1)

field_to_token = {}
for _sec in _schema["sections"]:
    for _k in _sec["keys"]:
        if _k.get("source") == "token":
            field_to_token[(_sec["name"], _k["key"])] = _k["token"]
if not field_to_token:
    sys.stderr.write("FATAL: schema declaration yielded an EMPTY token map; refusing to "
                     "silently resolve nothing.\n")
    sys.exit(1)

def parse_toml(path):
    """Minimal TOML reader: [section] header + key = "value" lines.
    No multiline strings, no nested tables — sufficient for operator.toml schema."""
    result = {}
    section = None
    try:
        with open(path, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("[") and line.endswith("]"):
                    section = line[1:-1].strip()
                    continue
                if "=" in line and section:
                    k, _, v = line.partition("=")
                    k = k.strip()
                    v = v.strip()
                    # Strip surrounding double quotes, unescape \" and \\
                    if v.startswith("\"") and v.endswith("\""):
                        v = v[1:-1].replace("\\\\", "\\").replace("\\\"", "\"")
                    result[(section, k)] = v
    except FileNotFoundError:
        pass
    return result

with open(os.environ["S_TOKENS_FILE"], "r") as f:
    tokens = json.load(f)

# Primary first, then override merges/wins per-field
for path in [os.environ["S_PRIMARY"], os.environ["S_OVERRIDE"]]:
    if not path or not os.path.isfile(path):
        continue
    for (section, key), token in field_to_token.items():
        val = parse_toml(path).get((section, key))
        if val is None or val == "":
            continue
        # Current-run resolutions win (already in tokens); only set if unset
        if token not in tokens:
            tokens[token] = val

with open(os.environ["S_TOKENS_FILE"], "w") as f:
    json.dump(tokens, f, indent=2)
'
}

write_operator_toml() {
  # Write resolved tokens to operator.toml (canonical). Creates parent dir
  # at ~/.config/pmo-platform/ if absent. Sets chmod 600.
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would write operator.toml: ${OPERATOR_TOML}"
    return 0
  fi
  mkdir -p "$(dirname "${OPERATOR_TOML}")"
  local tmp; tmp=$(mktemp -t operator-toml.XXXXXX)
  S_TOKENS_FILE="${TOKENS_FILE}" \
  S_OUT="${tmp}" \
  S_EXISTING="${OPERATOR_TOML}" \
  S_SCRIPT_VERSION="${SCRIPT_VERSION}" \
  S_SCHEMA_FILE="$(operator_schema_file)" \
  S_ANSWERS="${RECONCILE_ANSWERS:-}" \
  python3 -c '
import json, os, sys
from datetime import datetime, timezone

# The schema declaration drives the entire emit below. A missing or malformed
# declaration is a LOUD failure, never a quiet one that writes a truncated
# operator.toml over a good file.
try:
    with open(os.environ["S_SCHEMA_FILE"], "r") as f:
        schema = json.load(f)
except (IOError, OSError, ValueError) as e:
    sys.stderr.write("FATAL: cannot read operator.toml schema declaration at {}: {}\n".format(
        os.environ.get("S_SCHEMA_FILE", "<unset>"), e))
    sys.exit(1)

DECL_VERSION = schema["declaration_version"]
SECTIONS = schema["sections"]

def sec_delivery(sec):
    return sec.get("delivery", "delivered")

def key_delivery(sec, k):
    # A key inherits its section disposition unless it overrides it. This is what
    # lets [paths] deliver 4 keys while its 8 operator_instance_* overrides stay
    # opt-in.
    return k.get("delivery", sec_delivery(sec))

with open(os.environ["S_TOKENS_FILE"], "r") as f:
    tokens = json.load(f)

# --- #383 lossless round-trip: re-parse the EXISTING operator.toml from disk
# BEFORE the mv overwrites it (the mv runs after this writes tmp), so operator-
# added sections/keys outside the managed schema (e.g. [adapters], [methodology],
# [paths] override keys) survive a rewrite/re-bootstrap verbatim. [automation] is
# NOT an example of that class: since v4.23 it is a managed section this generator
# emits itself (through ovd(), below), and only operator-ADDED keys inside it ride
# passthrough("automation").
# Managed keys are re-emitted from tokens; the four operator-or-default fields
# below (pmo_platform_repo_name, work_board, comms_platform, automation_level)
# keep the operator value when set. NOTE: value + section preservation is the load-bearing
# guarantee; inline comments inside operator-added sections are not retained
# (documented residual).
prior = {}        # {section: [(key, raw_quoted_value), ...]} in file order
prior_order = []  # section names in file order
existing = os.environ.get("S_EXISTING", "")
if existing and os.path.isfile(existing):
    section = None
    with open(existing, "r") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("[") and s.endswith("]"):
                section = s[1:-1].strip()
                if section not in prior:
                    prior[section] = []
                    prior_order.append(section)
                continue
            if "=" in s and section is not None:
                k, _, v = s.partition("=")
                prior[section].append((k.strip(), v.strip()))

def esc(v):
    return str(v).replace("\\", "\\\\").replace("\"", "\\\"")

def get(token, default=""):
    return tokens.get(token, default)

def prior_val(section, key):
    for (k, v) in prior.get(section, []):
        if k == key:
            if v.startswith("\"") and v.endswith("\""):
                return v[1:-1].replace("\\\\", "\\").replace("\\\"", "\"")
            return v
    return None

def ovd(section, key, default):
    # operator-value-or-default: keep the operator value when set, else default
    pv = prior_val(section, key)
    return pv if (pv is not None and pv != "") else default

# DERIVED, not hand-listed. MANAGED is the ALREADY-EMITTED set the passthrough
# below skips, not an overwrite set. Membership does NOT mean "re-emitted from
# tokens": every `operator-or-default` row is emitted through ovd() and keeps
# whatever the operator set -- listed only so passthrough does not echo it a
# second time and produce a duplicate key.
MANAGED = set()
MANAGED_SECTIONS = set()
for _sec in SECTIONS:
    if sec_delivery(_sec) == "delivered":
        MANAGED_SECTIONS.add(_sec["name"])
    for _k in _sec["keys"]:
        if key_delivery(_sec, _k) == "delivered":
            MANAGED.add((_sec["name"], _k["key"]))
if not MANAGED or not MANAGED_SECTIONS:
    sys.stderr.write("FATAL: schema declaration yielded an EMPTY delivered key set; "
                     "refusing to overwrite operator.toml with a truncated file.\n")
    sys.exit(1)

def passthrough(section):
    # operator-added keys in a managed section (not in MANAGED) — preserve verbatim
    for (k, v) in prior.get(section, []):
        if (section, k) not in MANAGED:
            out.append("{} = {}".format(k, v))

def fmt_scalar(t, v):
    # Quoting is driven by the declared TYPE, not by guesswork. A non-string
    # scalar MUST round-trip unquoted: [meta].schema_version is an int and
    # [session_retro].enabled is a bool, and quoting either breaks the
    # consumer-shape arms in test_upgrade_config_durability.sh. A value read
    # back from the operator file arrives as a string and is emitted verbatim.
    if t in ("bool", "int"):
        if isinstance(v, bool):
            return "true" if v else "false"
        return str(v).strip()
    return "\"{}\"".format(esc(v))

# Answers supplied by the --reconcile-config prompt for keys that carry NO
# declared default. Keyed "section.key". Absent for every normal run.
ANSWERS = {}
_raw_answers = os.environ.get("S_ANSWERS", "")
if _raw_answers:
    try:
        for _ak, _av in json.loads(_raw_answers).items():
            _as, _, _akey = _ak.partition(".")
            ANSWERS[(_as, _akey)] = _av
    except ValueError:
        sys.stderr.write("FATAL: S_ANSWERS is not valid JSON; refusing to guess.\n")
        sys.exit(1)

def render(section, k):
    # Returns the rendered RHS, or None meaning DO NOT EMIT THIS KEY.
    src = k.get("source", "operator-or-default")
    t = k.get("type", "string")
    if src == "declaration-version":
        # Kills the hardcoded literal: the emitted schema_version IS the
        # declaration version, so the two can never disagree.
        return fmt_scalar(t, DECL_VERSION)
    if src == "literal":
        return fmt_scalar(t, k["default"])
    if src == "token":
        # Defence in depth against the blanking class. A token that did not
        # resolve must NEVER overwrite a non-empty value already on disk: the
        # additive-only invariant covers token-sourced keys too, not just the
        # operator-or-default ones. On a normal install prior is empty and the
        # token wins; on a re-bootstrap or reconcile the token was seeded FROM
        # that same prior value, so this changes nothing — it only removes the
        # path by which an unresolved token silently empties a real value.
        tv = get(k["token"], "")
        if tv == "":
            pv = prior_val(section, k["key"])
            if pv is not None and pv != "":
                return fmt_scalar(t, pv)
            return fmt_scalar(t, k.get("default", ""))
        return fmt_scalar(t, tv)
    # operator-or-default: keep a non-empty operator value, else the default.
    pv = prior_val(section, k["key"])
    if pv is not None and pv != "":
        return fmt_scalar(t, pv)
    if "default" in k:
        return fmt_scalar(t, k["default"])
    # No declared default and nothing on disk. An answer may have been supplied
    # by the reconcile prompt; otherwise the key is LEFT ABSENT rather than
    # written as an empty value. Declining a prompt must be safe.
    ans = ANSWERS.get((section, k["key"]))
    if ans is not None and ans != "":
        return fmt_scalar(t, ans)
    return None

now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
out = []
out.append("# operator.toml — pmo-platform operator-instance configuration")
out.append("# Canonical location: ~/.config/pmo-platform/operator.toml (XDG)")
out.append("# Schema: core/standards/depersonalization-spec.md §2")
script_version = os.environ["S_SCRIPT_VERSION"]
out.append("# Generated by setup-workspace.sh {} at {}".format(script_version, now))
out.append("# Edit directly or re-run setup-workspace.sh to update (operator additions preserved).")
out.append("")

# THE EMIT. Every delivered section, every delivered key, in declaration order.
# Nothing here names a key, a section, or a default -- adding a field is one JSON
# object in the declaration and zero lines here (AC-5). Each section still gets
# its passthrough() so operator-added keys inside a managed section survive.
for _sec in SECTIONS:
    if sec_delivery(_sec) != "delivered":
        continue
    _name = _sec["name"]
    out.append("[{}]".format(_name))
    for _k in _sec["keys"]:
        if key_delivery(_sec, _k) != "delivered":
            continue
        _rendered = render(_name, _k)
        if _rendered is None:
            continue
        out.append("{} = {}".format(_k["key"], _rendered))
    passthrough(_name)
    out.append("")

# pass-through every NON-MANAGED operator-added section verbatim (any section the
# declaration marks opt-in, plus any unknown section) in original file order. A
# delivered section is skipped here because it was emitted above WITH its own
# passthrough(), rather than a second time here.
for section in prior_order:
    if section in MANAGED_SECTIONS:
        continue
    out.append("[{}]".format(section))
    for (k, v) in prior[section]:
        out.append("{} = {}".format(k, v))
    out.append("")

with open(os.environ["S_OUT"], "w") as f:
    f.write("\n".join(out))
'
  mv "${tmp}" "${OPERATOR_TOML}"
  chmod 600 "${OPERATOR_TOML}"
  info "Wrote operator.toml: ${OPERATOR_TOML}"
}

# --- Section 12: Token resolution ---
resolve_token() {
  local token="$1"
  local prompt_text="$2"
  local default_value="${3:-}"
  local validator_regex="${4:-}"
  local required="${5:-true}"

  # Cache hit if key is explicitly present in the tokens file (distinguishes
  # "stored empty string from a previous run's optional answer" from "never
  # resolved before"). Without this, optional tokens stored as "" re-prompt
  # forever.
  local has_key; has_key=$(json_has_key "${TOKENS_FILE}" "${token}")
  if [ "${has_key}" = "true" ]; then
    info "Cached: ${token} (no prompt)"
    return 0
  fi

  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would prompt for: ${token}"
    json_set "${TOKENS_FILE}" "${token}" "<DRY-RUN-PLACEHOLDER>"
    return 0
  fi

  # --non-interactive: resolve from the token's DECLARED default and never read
  # stdin. Placed AFTER the cache check and AFTER the dry-run check so both of
  # those semantics are unchanged. The default is VALIDATED against the same
  # validator_regex the interactive path applies — storing it unvalidated would
  # write a config the interactive path would have rejected (e.g. a
  # `git config user.name` of "x" fails the >=2-char name pattern). A required
  # token with no default HARD-FAILS naming the token rather than silently
  # substituting an empty value.
  if [ "${NON_INTERACTIVE}" -eq 1 ]; then
    if [ -n "${default_value}" ]; then
      if [ -n "${validator_regex}" ] && \
         ! grep -qE "${validator_regex}" <<<"${default_value}"; then
        err "Non-interactive: default for ${token} does not match the required format."
        err "  default: '${default_value}'"
        err "  Set a valid value in <config-root>/operator.toml, then re-run."
        exit 1
      fi
      json_set "${TOKENS_FILE}" "${token}" "${default_value}"
      info "Non-interactive: ${token} = ${default_value} (declared default)"
      return 0
    fi
    if [ "${required}" != "true" ]; then
      json_set "${TOKENS_FILE}" "${token}" ""
      info "Non-interactive: ${token} = (empty; optional)"
      return 0
    fi
    err "Non-interactive: required token ${token} has no default and no cached value."
    err "  Provide it in <config-root>/operator.toml (default ~/.config/pmo-platform/operator.toml),"
    err "  or run without --non-interactive to be prompted."
    exit 1
  fi

  local attempts=0
  local max_attempts=3
  local value=""
  while [ "${attempts}" -lt "${max_attempts}" ]; do
    if [ -n "${default_value}" ]; then
      printf '%s [%s]: ' "${prompt_text}" "${default_value}" >&2
    else
      printf '%s: ' "${prompt_text}" >&2
    fi
    if ! read -r value; then
      err "Prompt input failed (stdin closed?)"
      exit 1
    fi
    if [ -z "${value}" ] && [ -n "${default_value}" ]; then
      value="${default_value}"
    fi
    if [ -z "${value}" ]; then
      if [ "${required}" = "true" ]; then
        warn "${token} is required. Please provide a value."
        attempts=$((attempts + 1))
        continue
      else
        json_set "${TOKENS_FILE}" "${token}" ""
        return 0
      fi
    fi
    if [ -n "${validator_regex}" ]; then
      if ! grep -qE "${validator_regex}" <<<"${value}"; then
        warn "${token} value did not match expected format. Please retry."
        attempts=$((attempts + 1))
        continue
      fi
    fi
    json_set "${TOKENS_FILE}" "${token}" "${value}"
    return 0
  done

  err "Failed to resolve ${token} after ${max_attempts} attempts."
  exit 1
}

resolve_all_tokens() {
  # Read cached tokens from the canonical operator.toml (~/.config/pmo-platform/).
  read_operator_toml

  local git_email_default=""
  local git_username_default=""
  if command -v git >/dev/null 2>&1; then
    git_email_default=$(git config --global user.email 2>/dev/null || true)
    git_username_default=$(git config --global user.name 2>/dev/null || true)
  fi

  # Declared non-interactive defaults for the three required identity tokens the
  # interactive path deliberately offers no default for. These stay EMPTY under
  # the interactive path so its behavior is byte-identical — offering a
  # git-derived name (or a literal role/org) at an interactive prompt would be a
  # behavior change outside this card's scope. [OPERATOR_EMAIL] and
  # [OPERATOR_GIT_EMAIL] already carry a git-derived default on both paths and
  # are therefore untouched.
  local ni_name_default=""
  local ni_role_title_default=""
  local ni_organization_default=""
  if [ "${NON_INTERACTIVE}" -eq 1 ]; then
    ni_name_default="${git_username_default}"
    ni_role_title_default="${NI_DEFAULT_ROLE_TITLE}"
    ni_organization_default="${NI_DEFAULT_ORGANIZATION}"
  fi

  # Resolve dependent-source tokens FIRST (so derived tokens can read from cache).
  # OPERATOR_NAME must precede OPERATOR_FIRST_NAME (derived as `name | head word`).
  # OPERATOR_EMAIL must precede OPERATOR_GIT_EMAIL (default = email value).
  # The alphabetical iteration in the loop below preserves this for already-cached
  # values; here we pre-resolve the source tokens before the loop runs.
  local pre_token
  for pre_token in "[OPERATOR_NAME]" "[OPERATOR_EMAIL]"; do
    case " ${ACTIVE_TOKENS} " in
      *" ${pre_token} "*)
        # resolve_token internally checks cache via json_has_key and skips if
        # already resolved — invoke unconditionally and let the cache check decide.
        case "${pre_token}" in
          "[OPERATOR_NAME]")
            resolve_token "${pre_token}" "Operator full name (e.g., Firstname Lastname)" \
              "${ni_name_default}" "^[A-Za-z][A-Za-z .-]+$" "true"
            ;;
          "[OPERATOR_EMAIL]")
            resolve_token "${pre_token}" "Operator email" \
              "${git_email_default}" "^[^@]+@[^@]+\\.[^@]+$" "true"
            ;;
        esac
        ;;
    esac
  done

  # FM-5 absorption: prompt only for tokens in active set (alphabetical order)
  local tok
  for tok in ${ACTIVE_TOKENS}; do
    case "${tok}" in
      "[OPERATOR_NAME]")
        resolve_token "${tok}" "Operator full name (e.g., Firstname Lastname)" \
          "${ni_name_default}" "^[A-Za-z][A-Za-z .-]+$" "true"
        ;;
      "[OPERATOR_FIRST_NAME]")
        local has_first; has_first=$(json_has_key "${TOKENS_FILE}" "${tok}")
        if [ "${has_first}" != "true" ]; then
          local fullname; fullname=$(json_get "${TOKENS_FILE}" "[OPERATOR_NAME]")
          if [ -n "${fullname}" ]; then
            local first="${fullname%% *}"
            json_set "${TOKENS_FILE}" "${tok}" "${first}"
            info "Derived ${tok}: ${first}"
          else
            resolve_token "${tok}" "Operator first name" "" "^[A-Za-z]+$" "true"
          fi
        else
          info "Cached: ${tok} (no prompt)"
        fi
        ;;
      "[OPERATOR_ROLE_TITLE]")
        resolve_token "${tok}" "Operator role title (e.g., Senior Program Manager)" \
          "${ni_role_title_default}" "^[A-Za-z ].+$" "true"
        ;;
      "[OPERATOR_ORGANIZATION]")
        resolve_token "${tok}" "Operator organization (e.g., Acme Corp)" \
          "${ni_organization_default}" "^[A-Za-z0-9 &.,'-]+$" "true"
        ;;
      "[OPERATOR_PROJECT_NAME]")
        resolve_token "${tok}" "Active PMO project name" \
          "Default Project" "^[A-Za-z0-9 _.,'-]+$" "false"
        ;;
      "[OPERATOR_EMAIL]")
        resolve_token "${tok}" "Operator email" \
          "${git_email_default}" "^[^@]+@[^@]+\\.[^@]+$" "true"
        ;;
      "[OPERATOR_GIT_EMAIL]")
        local default_git_email
        default_git_email=$(json_get "${TOKENS_FILE}" "[OPERATOR_EMAIL]")
        if [ -z "${default_git_email}" ]; then
          default_git_email="${git_email_default}"
        fi
        resolve_token "${tok}" "Operator git commit email (for Co-Authored-By)" \
          "${default_git_email}" "^[^@]+@[^@]+\\.[^@]+$" "true"
        ;;
      "[OPERATOR_HOMEDIR_PATH]")
        json_set "${TOKENS_FILE}" "${tok}" "${HOME}"
        info "Set ${tok}: ${HOME} (from \$HOME)"
        ;;
      "[CLAUDE_WORKSPACE_ROOT]")
        json_set "${TOKENS_FILE}" "${tok}" "${WORKSPACE_ROOT}"
        info "Set ${tok}: ${WORKSPACE_ROOT}"
        ;;
      "[OPERATOR_PHONE]")
        resolve_token "${tok}" "Operator phone (optional; Enter to skip)" \
          "" "" "false"
        ;;
      "[OPERATOR_GITHUB]")
        resolve_token "${tok}" "Operator GitHub handle (optional; Enter to skip)" \
          "${git_username_default}" "" "false"
        ;;
      "[COWORK_INSTALL_PATH_BASE]")
        # Paired with the reserved-token vocabulary line in
        # core/deploy/composition-surface-manifest.sh, which is one of the three
        # files compute_active_tokens greps to derive ACTIVE_TOKENS. ADR-122
        # §Decision 8 moved that declaration OUT of core/CLAUDE.md.template — whose
        # whole body became a managed section — and made the manifest the third
        # grep input; the template carries this token 0 times now, the manifest 2.
        # Both this resolver and the manifest carry the REGISTERED token name
        # (depersonalization-spec.md §1; compose.py maps
        # [paths].cowork_install_path to it). Before this pairing the resolver
        # stored [COWORK_INSTALL_PATH] while write_operator_toml read  # depersonalization-token: allow — historical narrative about the wrong variant; this line is Check 44's standing negative control
        # [COWORK_INSTALL_PATH_BASE], so cowork_install_path was written EMPTY on
        # every first install and the token re-prompted forever (read_operator_toml
        # skips empty values, so the cache never hit). Edit BOTH or neither.
        resolve_token "${tok}" "Cowork install path" \
          "${HOME}/Library/Application Support/Claude/local-agent-mode-sessions" "" "false"
        ;;
      *)
        warn "Token ${tok} appears in templates but has no resolver. Prompting generically."
        resolve_token "${tok}" "Value for ${tok}" "" "" "true"
        ;;
    esac
  done

  json_set_bool "${ARTIFACTS_FILE}" "tokens_resolved" "true"
  # Write the canonical operator.toml (per composition-surface-spec.md).
  write_operator_toml
}

# --- Section 13: Directory layout creation ---
# The last three entries are the ambient-intake capability's member directories.
# They are listed HERE, as ${WORKSPACE_ROOT}-relative literals, rather than
# resolved through lib-instance-path.sh: this function runs before the resolver
# is sourced (the roster scaffold sources it later in the same flow),
# every sibling entry in this list is already a workspace-relative literal, and
# the list-driven loop below is the one creation path that honors all three
# guarantees an operator-data directory needs -- skip-if-exists, dry-run, and a
# rollback op. Consistency inside the function wins here; the resolver is
# authoritative everywhere else this capability touches a path, so a relocation
# of the operator-instance family rewrites this list and nothing more.
#
# The instance home is a workspace-root sibling of projects/ and knowledge/ above,
# not a subdirectory of personal/. That is a deliberate consequence of the family's
# relocation and it has one visible effect here: this installer no longer creates
# personal/ at all. It never had a reason to beyond housing this family, and
# personal/ is the operator's own area — the platform provisions nothing inside it.
#
# Empty directories are the whole of what install provisions for ambient intake.
# Nothing is registered and nothing runs: the scheduled sweep is an operator-
# performed registration on an agent-runtime surface this script cannot reach,
# and it is documented as an activation step in docs/INSTALL.md rather than
# performed here. A directory has no behavior, which is what makes provisioning
# them safe to do unprompted.
#
# The nine entries under projects/ are the OPERATIONS TIER SCAFFOLD. They sit
# directly beneath their parent rather than at the end of the list precisely so
# the ambient trio stays LAST and the first sentence of this header stays true --
# a membership change that pushes those three off the end turns a correct comment
# into a stale one, silently. Every tier in that block has a pre-existing governed
# authority and none is invented here: _config/ is the Governance File Map's
# program-scoped ops-config row, _pmo/ and its six entity classes are ADR-058 plus
# the entity field schemas, and Archive/ is RECORDS_POLICY.md, which already names
# it as the retention destination. The seed READMEs that make each of them
# self-describing are copied by scaffold_operations_tiers() later in the same
# flow -- this function creates only the directories, because it runs before the
# resolver is available and a create-once template copy needs it.
create_dir_layout() {
  local dirs
  dirs="${WORKSPACE_ROOT}/.claude
${WORKSPACE_ROOT}/.claude/hooks
${WORKSPACE_ROOT}/projects
${WORKSPACE_ROOT}/projects/_config
${WORKSPACE_ROOT}/projects/_pmo
${WORKSPACE_ROOT}/projects/_pmo/people
${WORKSPACE_ROOT}/projects/_pmo/systems
${WORKSPACE_ROOT}/projects/_pmo/vendors
${WORKSPACE_ROOT}/projects/_pmo/workstreams
${WORKSPACE_ROOT}/projects/_pmo/decisions
${WORKSPACE_ROOT}/projects/_pmo/dependencies
${WORKSPACE_ROOT}/projects/Archive
${WORKSPACE_ROOT}/knowledge
${WORKSPACE_ROOT}/pmo-instance
${WORKSPACE_ROOT}/pmo-instance/inbox
${WORKSPACE_ROOT}/pmo-instance/ambient-intake
${WORKSPACE_ROOT}/pmo-instance/external-sync"

  local d
  while IFS= read -r d; do
    [ -z "${d}" ] && continue
    if [ -d "${d}" ]; then
      info "SKIPPED (exists): ${d}"
      continue
    fi
    if [ "${DRY_RUN}" -eq 1 ]; then
      info "[dry-run] would mkdir -p: ${d}"
      continue
    fi
    if ! mkdir -p "${d}"; then
      err "mkdir failed: ${d}"
      exit 73
    fi
    info "CREATED: ${d}"
    printf '%s\n' "${d}" >> "${DIRS_CREATED_FILE}"
    printf 'rmdir-if-empty:%s\n' "${d}" >> "${ROLLBACK_OPS_FILE}"
  done <<EOF
${dirs}
EOF
  json_set_bool "${ARTIFACTS_FILE}" "directories_created" "true"
}

# --- Section 14: Template substitution (Python str.replace per the Tier 1 contract) ---
substitute_template() {
  local src="$1"
  local target="$2"
  local strip_comment="${3:-no}"

  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would substitute: ${src} → ${target}"
    return 0
  fi

  python3 -c '
import json
import os
import sys

src_path = sys.argv[1]
target_path = sys.argv[2]
tokens_path = sys.argv[3]
strip_comment = sys.argv[4] == "yes"

with open(tokens_path, "r") as f:
    token_map = json.load(f)

with open(src_path, "r") as f:
    content = f.read()

# Python str.replace() handles all string content literally — no sed
# metacharacter edge cases per the adversarial review FM-1 + CD-1.
for token, value in token_map.items():
    content = content.replace(token, str(value))

if strip_comment:
    # The settings.json template carries a "_comment" key documenting the
    # template; strip it after substitution so the resolved settings.json
    # is a clean JSON document.
    try:
        data = json.loads(content)
        if "_comment" in data:
            data.pop("_comment")
            content = json.dumps(data, indent=2)
    except json.JSONDecodeError as e:
        sys.stderr.write("FATAL: substituted JSON not parseable: {}\n".format(e))
        sys.exit(1)

os.makedirs(os.path.dirname(target_path) or ".", exist_ok=True)
with open(target_path, "w") as f:
    f.write(content)
    if not content.endswith("\n"):
        f.write("\n")
' "${src}" "${target}" "${TOKENS_FILE}" "${strip_comment}" || {
    err "Template substitution failed: ${src} → ${target}"
    exit 74
  }

  if grep -qE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${target}" 2>/dev/null; then
    err "Substituted file still contains unresolved tokens: ${target}"
    err "Unresolved:"
    grep -oE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${target}" | sort -u >&2
    exit 1
  fi

  info "SUBSTITUTED: ${src} → ${target}"
  printf 'rm-file:%s\n' "${target}" >> "${ROLLBACK_OPS_FILE}"
}

substitute_templates() {
  # CLAUDE.md is NOT written here. ADR-122 re-categorized it from Customizable to
  # Composition-surface: it is a row in core/deploy/composition-surface-manifest.sh
  # and install_composition_surface_files (Section 15b) is its sole writer at
  # install, as ./update.sh is at update. Two writers on one file — a whole-file
  # substitution here plus a marker-fenced write there — is precisely the
  # divergence that produced the false-regeneration-marker defect this supersedes.
  # The settings.json arm is retained: it remains wholly Customizable (§2.3).
  #
  # It is NOT a bare substitute_template. ADR-121 §Decision 4 requires the guard on
  # every re-render of the managed file, and this function is reached by the
  # fresh/rebootstrap/recovery flows as well as by a first install. The dispatcher
  # is defined with the rest of the guard machinery in Section 14b.
  settings_install_or_guarded_rerender
  json_set_bool "${ARTIFACTS_FILE}" "templates_substituted" "true"
}

# --- Section 14b: settings.json operator-key guard + baseline-anchored refresh ---
# ADR-121. The managed .claude/settings.json is the registry binding the platform's
# security hooks to the events they guard. Before this section existed, update.sh
# refreshed the hook SCRIPTS (Phase 5c) and nothing refreshed their REGISTRATIONS,
# so a workspace could hold every current hook on disk with the events that would
# invoke them unwired. This section is the registration half.
#
# It is deliberately NOT a merge. settings.json is 100% platform-owned; the
# operator's surface is the runtime-native settings.local.json overlay, which
# Claude Code merges itself. So the contract is: DETECT -> MIGRATE -> REGENERATE.
#
# ORDERING (ADR-121 §Decision 4 + §Decision 8) — the guard is the refresh's
# precondition and there is no code path around it. settings_regenerate is called
# ONLY from settings_guard_and_regen, after a classification has been rendered.

# SHA-256 of a file; empty string when the file is absent (never an error, so a
# missing baseline reads as "unknown" rather than aborting under set -e).
settings_sha_of() {
  if [ ! -f "$1" ]; then
    printf ''
    return 0
  fi
  shasum -a 256 "$1" | awk '{print $1}'
}

# Record BOTH baselines from the current source template and the file as it now
# stands on disk. Called only by code that has just written settings.json from the
# current template, so "installed" genuinely means "what the platform wrote".
record_settings_baseline() {
  SETTINGS_TEMPLATE_SHA="$(settings_sha_of "${SOURCE_REPO}/core/settings.json.template")"
  SETTINGS_INSTALLED_SHA="$(settings_sha_of "${WORKSPACE_ROOT}/.claude/settings.json")"
}

# ADR-121 §Decision 7: create-once, empty, never regenerated. The `[ -f ]` guard IS
# that guarantee — identical in contract to scaffold_localized_roster. The body is
# exactly `{}` and nothing else: any
# commentary or default would make "has the operator customized this?" undecidable
# (Stage-5 trap T-7).
scaffold_settings_local() {
  local overlay="${WORKSPACE_ROOT}/.claude/${SETTINGS_LOCAL_BASENAME}"
  if [ -f "${overlay}" ]; then
    info "PRESERVED (operator data, never regenerated): ${overlay}"
    return 0
  fi
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would scaffold operator settings overlay → ${overlay}"
    return 0
  fi
  mkdir -p "$(dirname "${overlay}")"
  printf '{}\n' > "${overlay}"
  info "Scaffolded operator settings overlay → ${overlay}"
  if [ -n "${ROLLBACK_OPS_FILE}" ] && [ -f "${ROLLBACK_OPS_FILE}" ]; then
    printf 'rm-file:%s\n' "${overlay}" >> "${ROLLBACK_OPS_FILE}"
  fi
}

# Structural classifier (ADR-121 §Decision 3 + §Decision 10). Compares the LIVE
# file against the FRESHLY RESOLVED template — never a hardcoded key list, because
# the whole file is template-rendered and any fixed list is stale on its next
# revision.
#
# Registration identity is the (event, matcher, basename(command)) triple:
#   - basename, not full path, because [CLAUDE_WORKSPACE_ROOT] is baked into every
#     command string, so a path-keyed diff false-fires on any workspace move (T-6);
#   - over the RESOLVED file, not the raw template, because the template's _comment
#     key names setup-workspace.sh in prose and substitute_template strips that key
#     by design — a filename-shaped scan of the raw template counts a registration
#     a deployed file can never carry.
#
# Emits a JSON verdict on stdout:
#   {"verdict": "CLEAN"|"OPERATOR"|"CONFLICT"|"MALFORMED",
#    "operator_paths": [...], "platform_overrides": [...],
#    "conflicts": [...], "fragment": {...}}
#
# "operator_only" means: present in live, ABSENT from the resolved template. A
# same-path value difference is platform state and is REPLACED by the refresh (it
# is reported as a platform_override and preserved in the pre-write backup, never
# silently dropped) — promoting it into the overlay would pin a stale platform
# value forever, which is the worse failure.
#
# BOUNDED RESIDUAL (accepted, ADR-121 §Consequences): a key the PLATFORM retired
# since install also reads as absent-from-template. The byte-exact S-1 arm is what
# keeps that from mattering in the ordinary case — an untouched copy regenerates
# with no diff at all, so a retired key simply disappears. The residual is confined
# to "the operator edited the file AND the platform retired a key in the same
# window", where the bias is toward preservation: the key lands in the operator's
# own, editable overlay and is named in the warning.
settings_classify() {
  local resolved="$1" live="$2" overlay="$3"
  S_RESOLVED="${resolved}" S_LIVE="${live}" S_OVERLAY="${overlay}" python3 -c '
import json, os, sys

env = os.environ

def load(path, default=None):
    if not path or not os.path.isfile(path):
        return default
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (ValueError, OSError):
        return "__MALFORMED__"

resolved = load(env["S_RESOLVED"])
live = load(env["S_LIVE"])
overlay = load(env["S_OVERLAY"], {})

if live == "__MALFORMED__" or live is None:
    print(json.dumps({"verdict": "MALFORMED", "operator_paths": [], "platform_overrides": [], "conflicts": [], "fragment": {}}))
    sys.exit(0)
if resolved == "__MALFORMED__" or resolved is None:
    sys.stderr.write("FATAL: resolved settings template is not readable JSON\n")
    sys.exit(1)
if overlay == "__MALFORMED__" or overlay is None:
    overlay = {}

PERM_LISTS = ("deny", "allow", "ask")

operator_paths = []
platform_overrides = []
fragment = {}

def triple(event, matcher, cmd):
    return (event, matcher, os.path.basename(cmd or ""))

def hook_triples(doc):
    """(event, matcher, basename) -> the enclosing (matcher, entry) it came from."""
    out = {}
    for event, blocks in (doc.get("hooks") or {}).items():
        if not isinstance(blocks, list):
            continue
        for block in blocks:
            if not isinstance(block, dict):
                continue
            matcher = block.get("matcher", "")
            for entry in (block.get("hooks") or []):
                if not isinstance(entry, dict):
                    continue
                out[triple(event, matcher, entry.get("command", ""))] = (event, matcher, entry)
    return out

def frag_set(path_keys, value):
    node = fragment
    for k in path_keys[:-1]:
        node = node.setdefault(k, {})
    node[path_keys[-1]] = value

def walk(live_node, tpl_node, path):
    """Object-key set difference, recursing into shared object keys."""
    for key, lval in live_node.items():
        here = path + [key]
        dotted = ".".join(here)
        if key not in tpl_node:
            operator_paths.append(dotted)
            frag_set(here, lval)
            continue
        tval = tpl_node[key]
        if isinstance(lval, dict) and isinstance(tval, dict):
            walk(lval, tval, here)
        elif lval != tval:
            platform_overrides.append(dotted)

# (1)+(4) generic object-key difference, with the two modelled arrays carved out.
live_top = {k: v for k, v in live.items() if k not in ("permissions", "hooks")}
tpl_top = {k: v for k, v in resolved.items() if k not in ("permissions", "hooks")}
walk(live_top, tpl_top, [])

# (2) permissions.{deny,allow,ask} — string-set difference, both ways.
lperm = live.get("permissions") or {}
tperm = resolved.get("permissions") or {}
if isinstance(lperm, dict) and isinstance(tperm, dict):
    extra_perm = {}
    for name in PERM_LISTS:
        lv = lperm.get(name) or []
        tv = tperm.get(name) or []
        if isinstance(lv, list) and isinstance(tv, list):
            extras = [x for x in lv if x not in tv]
            if extras:
                extra_perm[name] = extras
                operator_paths.append("permissions.%s[+%d]" % (name, len(extras)))
    # any non-list / unmodelled key under permissions falls through the generic walk
    lrest = {k: v for k, v in lperm.items() if k not in PERM_LISTS}
    trest = {k: v for k, v in tperm.items() if k not in PERM_LISTS}
    walk(lrest, trest, ["permissions"])
    if extra_perm:
        node = fragment.setdefault("permissions", {})
        for name, extras in extra_perm.items():
            node[name] = extras
elif lperm != tperm:
    platform_overrides.append("permissions")

# (3) hook registrations — set difference over the identity triple.
ltrip = hook_triples(live)
ttrip = hook_triples(resolved)
live_only = [t for t in ltrip if t not in ttrip]
if live_only:
    hooks_frag = fragment.setdefault("hooks", {})
    grouped = {}
    for t in live_only:
        event, matcher, entry = ltrip[t]
        grouped.setdefault((event, matcher), []).append(entry)
        operator_paths.append("hooks.%s[%s]:%s" % (event, matcher, t[2]))
    for (event, matcher), entries in grouped.items():
        block = {"hooks": entries}
        if matcher:
            block["matcher"] = matcher
        hooks_frag.setdefault(event, []).append(block)

# Conflict detection (ADR-121 §Decision 5): a scalar/object leaf the overlay
# already defines with a DIFFERENT value. List merges are set-unions and cannot
# conflict.
conflicts = []

def check_conflicts(frag, ov, path):
    for key, fval in frag.items():
        here = path + [key]
        dotted = ".".join(here)
        if key not in ov:
            continue
        oval = ov[key]
        if isinstance(fval, dict) and isinstance(oval, dict):
            check_conflicts(fval, oval, here)
        elif isinstance(fval, list) and isinstance(oval, list):
            continue
        elif fval != oval:
            conflicts.append(dotted)

if isinstance(overlay, dict):
    check_conflicts(fragment, overlay, [])

if conflicts:
    verdict = "CONFLICT"
elif operator_paths:
    verdict = "OPERATOR"
else:
    verdict = "CLEAN"

print(json.dumps({
    "verdict": verdict,
    "operator_paths": sorted(operator_paths),
    "platform_overrides": sorted(platform_overrides),
    "conflicts": sorted(conflicts),
    "fragment": fragment,
}))
'
}

# Deep-merge the migration fragment into the operator overlay. Objects recurse,
# lists set-union (append only what is absent), and a scalar the overlay already
# defines is NEVER clobbered — the CONFLICT verdict has already aborted that case
# before this runs, so this is belt-and-braces on an already-guarded path.
settings_migrate_to_overlay() {
  local overlay="$1" fragment_json="$2"
  S_OVERLAY="${overlay}" S_FRAGMENT="${fragment_json}" python3 -c '
import json, os

env = os.environ
overlay_path = env["S_OVERLAY"]
fragment = json.loads(env["S_FRAGMENT"])

try:
    with open(overlay_path, "r") as f:
        overlay = json.load(f)
    if not isinstance(overlay, dict):
        overlay = {}
except (OSError, ValueError):
    overlay = {}

def merge(dst, src):
    for key, val in src.items():
        if key not in dst:
            dst[key] = val
        elif isinstance(dst[key], dict) and isinstance(val, dict):
            merge(dst[key], val)
        elif isinstance(dst[key], list) and isinstance(val, list):
            for item in val:
                if item not in dst[key]:
                    dst[key].append(item)
        # else: an existing scalar is left untouched (CONFLICT already aborted)

merge(overlay, fragment)

os.makedirs(os.path.dirname(overlay_path) or ".", exist_ok=True)
with open(overlay_path, "w") as f:
    json.dump(overlay, f, indent=2)
    f.write("\n")
'
}

# Render the template through substitute_template — the SAME writer the install
# path uses, so install-time and update-time bytes are identical by construction and
# the two shipped failure gates (hard-fail on unparseable substituted JSON, hard-fail
# on unresolved tokens) are inherited rather than re-implemented (SR-G3).
#
# The render targets the per-run SCRATCH tmpdir, never the live file, and the refresh
# then installs those verified bytes. That ordering is load-bearing, not stylistic:
# substitute_template writes its target BEFORE the unresolved-token gate runs and
# records an `rm-file:` rollback op against it, so rendering straight onto the live
# path would mean a token-resolution failure first writes a broken settings.json and
# then has the EXIT-trap DELETE it — leaving the workspace with no platform settings
# at all, strictly worse than the stale file this card exists to refresh. Rendering
# to scratch makes every failure mode leave the live file exactly as it was.
#
# Scratch is not operator state, so this runs under --dry-run too; that is what lets
# --dry-run report a real classification instead of guessing at one.
SETTINGS_RESOLVED=""
settings_render_to_scratch() {
  SETTINGS_RESOLVED="${SESSION_TMPDIR}/settings.resolved.json"
  local saved_dry="${DRY_RUN}"
  DRY_RUN=0
  substitute_template \
    "${SOURCE_REPO}/core/settings.json.template" \
    "${SETTINGS_RESOLVED}" \
    "yes"
  DRY_RUN="${saved_dry}"
}

# Install the already-verified scratch render over the live file. Called ONLY from
# settings_guard_and_regen, and only after a classification has been rendered.
settings_regenerate() {
  cp "${SETTINGS_RESOLVED}" "${WORKSPACE_ROOT}/.claude/settings.json"
  record_settings_baseline
}

# The guard. Renders exactly one of S-0..S-5 and is the ONLY caller of
# settings_regenerate.
settings_guard_and_regen() {
  local src="${SOURCE_REPO}/core/settings.json.template"
  local target="${WORKSPACE_ROOT}/.claude/settings.json"
  local overlay="${WORKSPACE_ROOT}/.claude/${SETTINGS_LOCAL_BASENAME}"
  SETTINGS_GUARD_STATE=""

  if [ ! -f "${src}" ]; then
    warn "settings template not found at ${src}; skipping settings refresh"
    SETTINGS_GUARD_STATE="SKIP-NOSRC"
    return 0
  fi
  if [ ! -f "${target}" ]; then
    info "No deployed settings.json at ${target}; a full setup-workspace.sh run installs it. Skipping refresh."
    SETTINGS_GUARD_STATE="SKIP-NOTARGET"
    return 0
  fi

  local src_sha live_sha
  src_sha="$(settings_sha_of "${src}")"
  live_sha="$(settings_sha_of "${target}")"

  # --- S-0: both baselines match and no force → no write, no flag flip. Mirrors
  # Phase 3's managed_sha short-circuit and is what keeps EX_NOCHANGE reachable.
  if [ "${FORCE_REGEN}" -eq 0 ] \
     && [ -n "${SETTINGS_TEMPLATE_SHA}" ] && [ "${src_sha}" = "${SETTINGS_TEMPLATE_SHA}" ] \
     && [ -n "${SETTINGS_INSTALLED_SHA}" ] && [ "${live_sha}" = "${SETTINGS_INSTALLED_SHA}" ]; then
    info "S-0 settings.json already current (template + installed baselines both match); no write."
    SETTINGS_GUARD_STATE="S-0"
    return 0
  fi

  # Render once, to scratch, before any decision. Every write path below installs
  # these already-verified bytes, so a render failure can never damage the live file.
  settings_render_to_scratch

  # --- S-1: live file is byte-identical to what the platform last wrote. That is
  # proof of an untouched platform copy, so no structural diff is needed and a
  # platform-retired key simply disappears with the rewrite.
  if [ -n "${SETTINGS_INSTALLED_SHA}" ] && [ "${live_sha}" = "${SETTINGS_INSTALLED_SHA}" ]; then
    if [ "${DRY_RUN}" -eq 1 ]; then
      info "[dry-run] S-1 untouched platform copy → would regenerate settings.json"
      SETTINGS_GUARD_STATE="S-1"
      return 0
    fi
    info "S-1 settings.json is an untouched platform copy; regenerating from the current template."
    settings_regenerate
    SETTINGS_GUARD_STATE="S-1"
    return 0
  fi

  # --- S-2..S-5: classify structurally against the freshly rendered template.
  local verdict_json
  verdict_json="$(settings_classify "${SETTINGS_RESOLVED}" "${target}" "${overlay}")"
  local verdict operator_paths platform_overrides conflicts fragment
  verdict="$(printf '%s' "${verdict_json}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["verdict"])')"
  operator_paths="$(printf '%s' "${verdict_json}" | python3 -c 'import json,sys; print(", ".join(json.load(sys.stdin)["operator_paths"]))')"
  platform_overrides="$(printf '%s' "${verdict_json}" | python3 -c 'import json,sys; print(", ".join(json.load(sys.stdin)["platform_overrides"]))')"
  conflicts="$(printf '%s' "${verdict_json}" | python3 -c 'import json,sys; print(", ".join(json.load(sys.stdin)["conflicts"]))')"
  fragment="$(printf '%s' "${verdict_json}" | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["fragment"]))')"

  case "${verdict}" in
    MALFORMED)
      # --- S-5: the runtime is loading NO platform settings at all, which is
      # strictly worse than any customization loss. Preserve the bytes on the
      # tamper convention, then regenerate.
      SETTINGS_GUARD_STATE="S-5"
      if [ "${DRY_RUN}" -eq 1 ]; then
        info "[dry-run] S-5 settings.json is not parseable JSON → would back up + regenerate"
        return 0
      fi
      local tamper_backup="${WORKSPACE_ROOT}/.backup-tampered-$(date -u +%Y%m%dT%H%M%SZ)"
      mkdir -p "${tamper_backup}"
      cp "${target}" "${tamper_backup}/settings.json"
      warn "S-5 settings.json is not parseable JSON; backed up to ${tamper_backup}/settings.json; regenerating from template."
      settings_regenerate
      return 0
      ;;
    CONFLICT)
      # --- S-4: the ONE case where migration would lose data. Write nothing at
      # all, name the conflict, and state plainly that the platform registrations
      # did not land. Non-fatal — the rest of the update continues.
      SETTINGS_GUARD_STATE="S-4"
      local conflict_backup="${WORKSPACE_ROOT}/.backup-pre-update-$(date -u +%Y%m%dT%H%M%SZ)"
      if [ "${DRY_RUN}" -eq 0 ]; then
        mkdir -p "${conflict_backup}"
        cp "${target}" "${conflict_backup}/settings.json"
      fi
      warn "S-4 settings refresh ABORTED — ${SETTINGS_LOCAL_BASENAME} already defines: ${conflicts}"
      warn "S-4 nothing was written. Platform security-hook REGISTRATIONS did NOT land in ${target}."
      warn "S-4 resolve the conflicting key(s) in ${overlay}, then re-run. Pre-abort copy: ${conflict_backup}/settings.json"
      return 0
      ;;
    OPERATOR)
      # --- S-3: migrate → back up → regenerate. Migration FIRST, so "apply the
      # platform version" is never destructive (ADR-121 §Decision 4).
      SETTINGS_GUARD_STATE="S-3"
      if [ "${DRY_RUN}" -eq 1 ]; then
        info "[dry-run] S-3 operator-added content in settings.json: ${operator_paths}"
        info "[dry-run] would migrate it to ${overlay}, back up, then regenerate"
        return 0
      fi
      scaffold_settings_local
      settings_migrate_to_overlay "${overlay}" "${fragment}"
      local backup_dir="${WORKSPACE_ROOT}/.backup-pre-update-$(date -u +%Y%m%dT%H%M%SZ)"
      mkdir -p "${backup_dir}"
      cp "${target}" "${backup_dir}/settings.json"
      warn "S-3 MIGRATED operator-added settings → ${overlay}: ${operator_paths}"
      warn "S-3 pre-migration copy of the managed file: ${backup_dir}/settings.json"
      if [ -n "${platform_overrides}" ]; then
        warn "S-3 platform-owned value(s) REPLACED by the platform version (recoverable from the copy above): ${platform_overrides}"
      fi
      settings_regenerate
      info "S-3 regenerated ${target} from the current template."
      return 0
      ;;
    CLEAN)
      # --- S-2 resolving to the S-1 outcome: the live file differs from the
      # resolved template only at platform-owned paths (or only in formatting), so
      # there is nothing to preserve. AC-3's no-false-fire arm.
      SETTINGS_GUARD_STATE="S-2"
      if [ "${DRY_RUN}" -eq 1 ]; then
        info "[dry-run] S-2 no operator-added content → would regenerate settings.json"
        return 0
      fi
      if [ -n "${platform_overrides}" ]; then
        local pv_backup="${WORKSPACE_ROOT}/.backup-pre-update-$(date -u +%Y%m%dT%H%M%SZ)"
        mkdir -p "${pv_backup}"
        cp "${target}" "${pv_backup}/settings.json"
        warn "S-2 platform-owned value(s) REPLACED by the platform version (pre-write copy: ${pv_backup}/settings.json): ${platform_overrides}"
      fi
      info "S-2 no operator-added content in settings.json; regenerating from the current template."
      settings_regenerate
      return 0
      ;;
    *)
      warn "settings guard returned an unrecognized verdict '${verdict}'; writing nothing."
      SETTINGS_GUARD_STATE="SKIP-UNKNOWN"
      return 0
      ;;
  esac
}

# The install-time entry point to the guard, called from substitute_templates and
# therefore reached by fresh_install, rebootstrap and guided_recovery.
#
# The Stage-5 design record for this card (sub-task #4790) scopes the guard to "the
# new --refresh-settings flow AND the existing fresh/rebootstrap flows". That scope is
# a Stage-5 decision, NOT an ADR clause: ADR-121 §Decision 4 is "Migration precedes
# regeneration; warning alone is not sufficient", which governs the guard's ORDER, not
# the set of flows it covers. The behaviour below conforms to both records.
#
# Only the first half of that scope shipped initially: a plain
# setup-workspace.sh re-run over a healthy workspace routes to rebootstrap, which
# called substitute_template directly and overwrote the managed file with no
# classification at all — measurably dropping operator-added keys with no migration,
# no backup and no warning, on the one path docs/UPDATE.md §6.4 names. This is the
# missing half, and it deliberately REUSES settings_guard_and_regen rather than
# adding a second classifier: one guard, one contract, one set of S-* verdicts.
#
# The two cases are genuinely different and must not be collapsed:
#
#   NO live file (a genuinely fresh workspace) — there is nothing to preserve, and
#   settings_guard_and_regen returns SKIP-NOTARGET without writing precisely because
#   it is a refresh, not an installer. The direct substitute_template IS the install
#   write; routing it through the guard instead would deploy no settings.json at all.
#
#   A live file EXISTS (rebootstrap, guided recovery, or a re-run over a workspace
#   someone hand-edited) — the write is a RE-RENDER and must be classified first,
#   exactly as the update path classifies it.
settings_install_or_guarded_rerender() {
  local target="${WORKSPACE_ROOT}/.claude/settings.json"

  if [ ! -f "${target}" ]; then
    substitute_template \
      "${SOURCE_REPO}/core/settings.json.template" \
      "${target}" \
      "yes"
    # The platform just wrote this file from the current template, so both baselines
    # are recordable. Without it the first update finds no baseline and runs the
    # structural diff on every run.
    record_settings_baseline
    return 0
  fi

  # The overlay is the migration DESTINATION, so it must exist before the guard can
  # migrate into it. scaffold_settings_local is create-once by contract, so calling
  # it here and again later in the flow is idempotent.
  scaffold_settings_local
  settings_guard_and_regen

  # Baseline re-anchoring is ARM-SCOPED, mirroring refresh_settings_flow. Every arm
  # that WROTE re-anchored both baselines inside settings_regenerate already. The
  # arms that wrote nothing (S-0, S-4, SKIP-*) must keep the baselines as read from
  # state: re-anchoring SETTINGS_INSTALLED_SHA to a file the platform did NOT write
  # is exactly what would make the NEXT run read an operator-edited file as an
  # "untouched platform copy" (the S-1 arm) and regenerate over it with no migration
  # — reintroducing the silent-drop this function exists to close, one run later.
  case "${SETTINGS_GUARD_STATE}" in
    S-1|S-2|S-3|S-5)
      : ;;
    *)
      info "Settings guard wrote nothing (${SETTINGS_GUARD_STATE:-none}); baselines left as recorded."
      ;;
  esac
}

# --- Section 14b: Pre-write backup + overwrite-safe rollback op ---
# The rollback ledger carried ONE verb, `rm-file`, and it is correct only for a write that
# CREATES a file that did not exist — undoing a creation is a delete. Every --refresh-hooks
# write OVERWRITES an already-deployed file, and for those `rm-file` is not merely wrong but
# actively harmful: rolling back a partial refresh would DELETE hooks and shared libraries
# that were present and healthy beforehand, converting a partial refresh into exactly the
# fail-closed denial storm the rollback exists to prevent.
#
# `restore-file` is the overwrite-safe verb. The pre-write bytes are copied aside first and
# the EXIT trap copies them back. The backup location is DERIVED from the target path by a
# pure function that both the writer and the trap call, so the ledger line carries a single
# field — no separator that a path character could be confused with, and no second file to
# keep in sync. This mirrors the unconditional pre-write backup update.sh takes before
# regenerating a composition surface (ADR-122 §Decision 7); the hook bundle is the one
# non-git deploy surface that had no equivalent.
prewrite_backup_path() {
  local target="$1" key
  key=$(printf '%s' "${target}" | shasum -a 256 | awk '{print $1}')
  printf '%s/prewrite/%s\n' "${SESSION_TMPDIR}" "${key}"
}

# record_write_rollback <target> — call IMMEDIATELY BEFORE writing <target>.
#   target absent  → ledger `rm-file:`      (undo the creation)
#   target present → copy the bytes aside, ledger `restore-file:` (undo the overwrite)
# A backup that cannot be taken is a hard failure: proceeding would perform an
# irreversible write on the one surface `git revert` cannot restore.
record_write_rollback() {
  local target="$1" backup
  [ "${DRY_RUN}" -eq 0 ] || return 0
  [ -n "${ROLLBACK_OPS_FILE}" ] || return 0
  if [ ! -e "${target}" ]; then
    printf 'rm-file:%s\n' "${target}" >> "${ROLLBACK_OPS_FILE}"
    return 0
  fi
  backup=$(prewrite_backup_path "${target}")
  mkdir -p "$(dirname "${backup}")" || { err "pre-write backup dir failed for ${target}"; exit 74; }
  cp "${target}" "${backup}" || { err "pre-write backup failed for ${target}"; exit 74; }
  printf 'restore-file:%s\n' "${target}" >> "${ROLLBACK_OPS_FILE}"
}

# --- Section 14c: Durable hook-bundle snapshot (#5662) ---
# WHY THIS EXISTS, AND WHY IT IS NOT SESSION_TMPDIR.
#
# Section 14b above is per-file, pre-write, byte-exact and ledger-ordered, and the EXIT trap
# replays it in reverse. It is precise, cheap, and mutation-verified (test_refresh_hooks.sh
# Cases 9a-9d). It is also scoped to SESSION_TMPDIR, which `mktemp -d` creates and
# cleanup_session_tmpdir destroys -- so its coverage is IN-RUN FAILURE ONLY. Two shapes fall
# entirely outside it, and neither is a defect in it:
#
#   1. A process killed without running the EXIT trap (SIGKILL, power loss, terminal
#      teardown) inside the window between the hook entrypoints being copied and the shared
#      libraries being co-deployed ~90 lines later in install_hooks. Ledger and backups both
#      die with the process. The bundle is left hooks-new / library-absent, which is the
#      fail-closed state: measured at 412 of 871 hook assertions flipping to deny and none to
#      allow, in enforce mode. In that state an agent's own shell calls are denied, so nothing
#      can self-repair and recovery is operator-side only.
#   2. A rollback wanted AFTER a refresh already succeeded. INSTALL_COMPLETE=1 means cleanup()
#      deliberately does not roll back -- correct -- and then destroys the backups, so the
#      pre-refresh bytes are gone.
#
# This section SUPPLEMENTS 14b; it replaces nothing. Not one line of the in-run path changes.
# The two mechanisms cover disjoint failure sets at different granularities and costs, and
# weakening the verified in-run guard to simplify this one would trade a guard that has been
# watched working for one that has not.
#
# WHERE IT LIVES. ${CONFIG_ROOT}/hook-bundle-backups/ -- CONFIG_ROOT being the installer's
# existing XDG operator-config root (${HOME}/.config/pmo-platform by default, overridable by
# --config-root and PMO_PLATFORM_CONFIG_ROOT). This root is REUSED rather than invented:
#   - it is a normal directory, not a mktemp dir, so no trap and no process exit removes it;
#   - it is outside the repository tree, so `git clean`, a branch switch, or a re-clone cannot
#     destroy it and it can never be accidentally committed to a public repo;
#   - it is outside <workspace-root>/.claude/hooks/, the surface being repaired -- a store kept
#     INSIDE the bundle would be eaten by the very restore pass that removes non-manifest
#     files (see restore_hooks_flow);
#   - it is ALREADY sandbox-parameterized, so the regression suite isolates with no new
#     plumbing and never touches operator state.
#
# HOW IT IS BOUNDED. One generation per capture, named by UTC timestamp so lexical order IS
# chronological (no ls -t, no mtime dependence). HOOK_BACKUP_RETAIN generations are kept and
# older ones pruned. Pruning runs AFTER the new generation is written and verified, never
# before -- pruning first would open a window in which a crash leaves fewer generations than
# the policy promises. Only directories matching the generation-name pattern are considered,
# so the store is never blind-rm'd. Steady-state bound: HOOK_BACKUP_RETAIN x one bundle.
readonly HOOK_BACKUP_DIRNAME="hook-bundle-backups"
readonly HOOK_BACKUP_RETAIN=5
readonly HOOK_BACKUP_MANIFEST_NAME="MANIFEST.tsv"

hook_backup_root() { printf '%s/%s\n' "${CONFIG_ROOT}" "${HOOK_BACKUP_DIRNAME}"; }

# hook_backup_latest_gen -- newest generation directory name, or empty if the store has none.
# Lexical sort on a UTC-timestamp name; `sort` is deliberately plain (a numeric sort would
# silently mis-order these names, and a wrong set difference is the failure mode).
hook_backup_latest_gen() {
  local root; root="$(hook_backup_root)"
  [ -d "${root}" ] || return 0
  ls -1 "${root}" 2>/dev/null \
    | grep -E '^[0-9]{8}T[0-9]{6}Z-[0-9]+$' \
    | sort \
    | tail -n 1
}

# capture_durable_hook_snapshot -- copy the ENTIRE deployed hook bundle aside, before the
# first byte of a refresh is written, into a generation that outlives this process.
#
# Hard-fails rather than warning. The posture is record_write_rollback's: a backup that cannot
# be taken is a hard failure, because proceeding performs an irreversible write on the one
# deploy surface `git revert` cannot restore.
capture_durable_hook_snapshot() {
  local src="${WORKSPACE_ROOT}/.claude/hooks"
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would capture a durable hook-bundle snapshot under $(hook_backup_root)/"
    return 0
  fi
  if [ ! -d "${src}" ]; then
    err "Durable snapshot: no deployed hook bundle at ${src}"
    exit 74
  fi

  # A symlink cannot be faithfully manifested-and-restored by this format, and a member of
  # the bundle that the restore would not put back is worse than no snapshot: the restore
  # would report N/N while silently dropping it, and its extras pass would then delete the
  # copy. Refuse to take a backup that cannot be honestly restored.
  local link_count
  link_count=$(find "${src}" -type l 2>/dev/null | wc -l | tr -d ' ')
  if [ "${link_count}" != "0" ]; then
    err "Durable snapshot: ${link_count} symlink(s) under ${src}"
    err "  This manifest format restores regular files only, so a snapshot taken here could"
    err "  not be honestly restored. Refusing to record a backup that cannot be replayed."
    exit 74
  fi

  # ATOMIC PUBLISH. The generation is assembled under a `.partial` name and renamed into
  # place only once its manifest and meta are written. This is not decoration: measured
  # (#5662) by SIGKILLing a capture, a directory-first scheme leaves a generation directory
  # that EXISTS but carries no manifest -- and hook_backup_latest_gen would then select that
  # empty shell as the newest generation, so the one interruption shape this substrate exists
  # to survive would hand the restore an empty snapshot. `.partial` does not match the
  # generation-name pattern, so a killed capture is invisible to both the selector and the
  # pruner, and `mv` within one directory is atomic.
  local root gen gen_dir staging
  root="$(hook_backup_root)"
  gen="$(date -u +%Y%m%dT%H%M%SZ)-$$"
  gen_dir="${root}/${gen}"
  staging="${root}/${gen}.partial"
  rm -rf "${staging}" 2>/dev/null || true
  mkdir -p "${staging}/bundle" || { err "mkdir failed: ${staging}/bundle"; exit 73; }

  # `src/.` copies dotfiles too -- .mode above all, which is operator state the refresh
  # preserves and a rollback must therefore put back exactly as it was found.
  cp -R "${src}/." "${staging}/bundle/" || { err "durable snapshot copy failed to ${staging}/bundle"; exit 74; }

  # MANIFEST.tsv -- sha256 <TAB> octal-mode <TAB> path-relative-to-bundle.
  # NOTE: this is deliberately NOT a `shasum -c` checkfile. `shasum -c` expects two fields and
  # misparses a three-field line into a wall of FAILED that is pure parse error, not drift.
  # Verification recomputes in the reader below; do not point `shasum -c` at this file.
  local n_files
  n_files=$(python3 - "${staging}/bundle" "${staging}/${HOOK_BACKUP_MANIFEST_NAME}" <<'PY'
import hashlib, os, sys
root, out = sys.argv[1], sys.argv[2]
rows = []
for dirpath, dirnames, filenames in os.walk(root):
    dirnames.sort()
    for fn in sorted(filenames):
        p = os.path.join(dirpath, fn)
        if os.path.islink(p) or not os.path.isfile(p):
            continue
        with open(p, "rb") as fh:
            h = hashlib.sha256(fh.read()).hexdigest()
        mode = "%03o" % (os.stat(p).st_mode & 0o777)
        rows.append((h, mode, os.path.relpath(p, root)))
with open(out, "w") as f:
    for h, mode, rel in rows:
        f.write("%s\t%s\t%s\n" % (h, mode, rel))
print(len(rows))
PY
  ) || { err "durable snapshot manifest failed for ${staging}"; exit 74; }

  # ASSERT THE INSTRUMENT RAN before reporting a green capture. A healthy bundle is never
  # empty, so zero rows never means "nothing to back up" -- it means the walk measured nothing
  # and this snapshot is a recorded lie that a later restore would replay as success.
  if [ -z "${n_files}" ] || [ "${n_files}" -eq 0 ] 2>/dev/null; then
    err "Durable snapshot: manifested ZERO files from ${src}"
    err "  A healthy hook bundle always contains entrypoints, so this is a FAILED PROBE, not"
    err "  an empty bundle. Refusing to record a snapshot that cannot restore anything."
    rm -rf "${staging}" 2>/dev/null || true
    exit 74
  fi

  {
    printf 'generation\t%s\n' "${gen}"
    printf 'captured_utc\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    printf 'workspace_root\t%s\n' "${WORKSPACE_ROOT}"
    printf 'source_repo\t%s\n' "${SOURCE_REPO}"
    printf 'install_mode\t%s\n' "${INSTALL_MODE:-unknown}"
    printf 'file_count\t%s\n' "${n_files}"
  } > "${staging}/meta.tsv" || { err "durable snapshot meta write failed"; exit 74; }

  # PUBLISH. Until this rename lands, nothing selects or prunes this generation.
  mv "${staging}" "${gen_dir}" || { err "durable snapshot publish failed: ${staging}"; exit 74; }

  info "DURABLE SNAPSHOT: ${n_files} file(s) -> $(hook_backup_root)/${gen}/"
  prune_durable_hook_snapshots
}

# prune_durable_hook_snapshots -- retention. Runs only AFTER a verified capture.
prune_durable_hook_snapshots() {
  local root; root="$(hook_backup_root)"
  [ -d "${root}" ] || return 0

  # Sweep ABANDONED staging dirs. A capture killed before its publishing rename leaves a
  # `.partial` behind; those are invisible to the generation selector by design, which means
  # nothing else would ever reclaim them and the store would grow without bound in exactly
  # the interruption case this substrate is for. The 60-minute floor cannot race a live
  # capture (a capture writes a few hundred KB and completes in well under a second).
  find "${root}" -maxdepth 1 -type d -name '*.partial' -mmin +60 -exec rm -rf {} + 2>/dev/null || true

  local gens total drop victim
  gens=$(ls -1 "${root}" 2>/dev/null | grep -E '^[0-9]{8}T[0-9]{6}Z-[0-9]+$' | sort) || true
  [ -n "${gens}" ] || return 0
  total=$(printf '%s\n' "${gens}" | wc -l | tr -d ' ')
  if [ "${total}" -le "${HOOK_BACKUP_RETAIN}" ]; then
    return 0
  fi
  drop=$((total - HOOK_BACKUP_RETAIN))
  # Oldest-first, and only names that matched the generation pattern above -- the store is
  # never blind-rm'd, and anything an operator parked here by hand is left untouched.
  for victim in $(head -n "${drop}" <<<"${gens}"); do
    rm -rf "${root:?}/${victim}" 2>/dev/null \
      && info "PRUNED durable snapshot (retention ${HOOK_BACKUP_RETAIN}): ${victim}" \
      || warn "could not prune durable snapshot ${victim}"
  done
}

# --- Section 15: Hook install with checksum drift detection ---

# The walk cap, adopted from the deploy checker's own drift classifier rather than chosen
# here, so the two copies of this algorithm cannot disagree about where a search stops.
readonly HOOK_HISTORY_WALK_CAP=60

# hook_history_revs <repo> <repo-relative path>
#   -> the revisions whose content the history search compares, newest first, one 40-hex
#      hash per line. Non-zero when either git read fails; the caller then preserves.
#
# THE ONE ENUMERATION. hook_history_classify searches this list, and the refresh-hooks
# suite reads this function out of this file to plant its historical fixtures, so the
# fixture and the publisher cannot search different lists. Check 79 in the deploy checker
# builds the same list in Python, in the same order, and the walk cap cuts both at the same
# point. Neither git listing is complete alone, so the list is the union of two:
#
#   1. `git log --follow` -- every non-merge commit that changed the path, including one on
#      a side branch whose changes a later merge discarded. It lists NO merge commit:
#      without -m a merge has no diff, so --follow never sees one.
#   2. `git log --merges` under default history simplification -- exactly the merges whose
#      content differs from EVERY parent. A merge where both sides changed the file writes
#      a version that exists at that merge and in no other commit, and only this listing
#      can reach it. A merge equal to one of its parents adds no version, is not listed,
#      and so uses no slot under the cap.
#
# The --follow merge forms (-m, --diff-merges=...) were measured and rejected: they also
# list merges equal to a parent. For block-destructive.sh on main, --follow lists 73
# revisions and --follow --diff-merges=combined lists over 15,000, which would push every
# real revision past the cap. A merge-only version on a side that a later
# merge pruned is not listed by (2); a deployed copy of one is preserved, the safe
# direction. The merges that (2) does list take slots under the cap like any revision, so
# on a history already longer than the cap each one moves the oldest searched revision
# out of the window. A version pushed out reads as an unfinished search and is preserved,
# the same safe direction.
#
# Ordered by committer time, newest first, ties by hash, under LC_ALL=C, so the order does
# not depend on locale and matches the Python copy exactly.
hook_history_revs() {
  local repo="$1" rel="$2" follow merges
  follow="$(git -C "${repo}" log --format='%ct %H' --follow -- "${rel}")" || return 1
  merges="$(git -C "${repo}" log --format='%ct %H' --merges -- "${rel}")" || return 1
  printf '%s\n%s\n' "${follow}" "${merges}" | LC_ALL=C sort -k1,1nr -k2,2 -u | awk 'NF == 2 { print $2 }'
}

# hook_history_classify <repo-relative source path> <deployed sha256>
#   -> "<VERDICT> <explanation>" on stdout, always exit 0.
#
# THE SECOND ORACLE. The recorded checksum baseline answers "does the deployed file still
# match what the installer last wrote?" -- which is a fine question and the wrong one, because
# the baseline is written only by a FULL installer run while the bundle is advanced by the
# update path. On any maintained instance the two diverge, and from that point a baseline
# mismatch says nothing about whether the deployed bytes are an operator's work or simply an
# older platform version. Git history answers the question the baseline cannot.
#
# SEMANTICS ARE ADOPTED VERBATIM from classify_drift in the deploy checker -- the same three
# verdicts, the same cap, and the same rule that an unfinished search is not a finding. That
# is deliberate duplication, registered rather than hidden: extracting a shared primitive would
# require editing a file this release declares explicit non-scope, and a new shared executable
# would carry an allowlist-and-CI companion obligation. Adopting the semantics word for word is
# what keeps the two copies from returning opposite verdicts on one input. The successor
# extraction is named in this release's ADR.
#
# EVERY DEGRADED OUTCOME RESOLVES TO UNCLASSIFIED-DEPTH, and the caller preserves on it. A
# shallow clone, an absent git, a source tree that is not a checkout, an unreadable history, or
# a history deeper than the cap all land on exactly the behaviour that shipped before this
# function existed. That direction is the whole safety argument: this change can only WIDEN
# what is recognised as refreshable, never narrow what is preserved.
hook_history_classify() {
  local rel="$1" deployed_sha="$2"
  local revs rev total=0 seen=0 blob_sha behind shallow

  if ! command -v git >/dev/null 2>&1; then
    printf 'UNCLASSIFIED-DEPTH git is not available, so the history search did not run\n'
    return 0
  fi
  if ! git -C "${SOURCE_REPO}" rev-parse --git-dir >/dev/null 2>&1; then
    printf 'UNCLASSIFIED-DEPTH the source tree is not a git checkout, so there is no history to search\n'
    return 0
  fi
  shallow="$(git -C "${SOURCE_REPO}" rev-parse --is-shallow-repository 2>/dev/null)" || shallow="true"
  if [ "${shallow}" != "false" ]; then
    printf 'UNCLASSIFIED-DEPTH the source repository is a shallow clone, so its history is truncated by construction\n'
    return 0
  fi
  revs="$(hook_history_revs "${SOURCE_REPO}" "${rel}" 2>/dev/null)" || revs=""
  if [ -z "${revs}" ]; then
    printf 'UNCLASSIFIED-DEPTH no revisions found for %s\n' "${rel}"
    return 0
  fi
  total="$(printf '%s\n' "${revs}" | grep -c .)" || total=0

  # Charset-constrained by --format=%H (40 hex chars), so word-splitting the set is safe and
  # bash 3.2-portable -- the same idiom assert_hook_lib_closure already uses.
  for rev in ${revs}; do
    seen=$((seen + 1))
    [ "${seen}" -le "${HOOK_HISTORY_WALK_CAP}" ] || break
    blob_sha="$(git -C "${SOURCE_REPO}" show "${rev}:${rel}" 2>/dev/null | shasum -a 256 | awk '{print $1}')" || continue
    [ -n "${blob_sha}" ] || continue
    if [ "${blob_sha}" = "${deployed_sha}" ]; then
      behind="$(git -C "${SOURCE_REPO}" rev-list --count "${rev}..HEAD" -- "${rel}" 2>/dev/null)" || behind=""
      [ -n "${behind}" ] || behind="?"
      printf 'STALE the deployed bytes ARE %s@%s, %s source commit(s) behind — a stale PLATFORM copy, not an operator edit\n' \
        "${rel}" "$(printf '%s' "${rev}" | cut -c1-12)" "${behind}"
      return 0
    fi
  done

  if [ "${total}" -gt "${HOOK_HISTORY_WALK_CAP}" ]; then
    printf 'UNCLASSIFIED-DEPTH no match in the most recent %s of %s revisions of %s — the search was truncated, so this is NOT a divergence finding\n' \
      "${HOOK_HISTORY_WALK_CAP}" "${total}" "${rel}"
    return 0
  fi
  printf 'DIVERGENT the deployed bytes match no revision of %s in its full %s-commit history — treat as an operator decision\n' \
    "${rel}" "${total}"
  return 0
}

install_hook_with_checksum() {
  local source_hook="$1"
  local basename target source_sha
  basename=$(basename "${source_hook}")
  target="${WORKSPACE_ROOT}/.claude/hooks/${basename}"
  source_sha=$(shasum -a 256 "${source_hook}" | awk '{print $1}')

  if [ ! -e "${target}" ]; then
    if [ "${DRY_RUN}" -eq 1 ]; then
      info "[dry-run] would install: ${basename}"
      return 0
    fi
    cp "${source_hook}" "${target}"
    chmod +x "${target}"
    json_set "${CHECKSUMS_FILE}" "${basename}" "${source_sha}"
    note_hook_deployed "${basename}"
    info "INSTALLED: ${basename}"
    printf 'rm-file:%s\n' "${target}" >> "${ROLLBACK_OPS_FILE}"
    return 0
  fi

  local target_sha
  target_sha=$(shasum -a 256 "${target}" | awk '{print $1}')
  if [ "${source_sha}" = "${target_sha}" ]; then
    # Content matches — which is NOT the same as the install being correct. The
    # checksum above is a CONTENT sha; a hook stripped of its executable bit is
    # byte-identical to a healthy one and does not run. A hook that does not run
    # enforces nothing and says nothing, so the drift is invisible by construction.
    #
    # Every other branch of this function copies and then chmods. This branch
    # copies nothing, so before this repair it was the ONE path that could observe
    # a deployed hook and leave it non-executable — mode-only drift was repaired by
    # no code path anywhere in the installer, and `update.sh` then reported success
    # over it. Repairing here (rather than in update.sh) keeps hook deployment in
    # the one function that owns it; update.sh asserts the invariant, it does not
    # re-implement the fix.
    #
    # This is the entrypoint population by construction: install_hooks iterates
    # ${SOURCE_REPO}/core/hooks/*.sh, which holds entrypoints only. The sourced
    # primitives (path-leak-patterns.sh, lib-instance-path.sh, lib/dep-resolve.sh)
    # are co-deployed further down by plain `cp` and correctly stay 644 — they are
    # read with `. "$LIB"` under an `[ -r ]` guard and never invoked.
    if [ ! -x "${target}" ]; then
      if [ "${DRY_RUN}" -eq 1 ]; then
        info "[dry-run] would restore +x: ${basename} (content unchanged; executable bit missing)"
      else
        chmod +x "${target}"
        info "MODE-REPAIRED: ${basename} (content unchanged; +x restored)"
      fi
    fi
    json_set "${CHECKSUMS_FILE}" "${basename}" "${source_sha}"
    note_hook_deployed "${basename}"
    info "SYNC: ${basename} (unchanged)"
    return 0
  fi

  # --- Refresh-hooks mode (#3430): non-interactive, checksum-aware drift handling.
  # A deployed hook that still matches its recorded baseline (or has no baseline) is an
  # UNEDITED platform copy → overwrite to APPLY the update, so a hook security fix actually
  # reaches an already-installed workspace through update.sh (the whole point of #3430). A
  # hook that DIVERGED from its baseline was operator-edited → preserve + warn (never
  # silently clobber). Confined to refresh mode; the interactive prompt path below (used by
  # the fresh / rebootstrap flows) is unchanged, so a full re-run keeps its exact semantics.
  if [ "${REFRESH_HOOKS}" -eq 1 ]; then
    # RECOVERY role, and deliberately ahead of both oracles. --reconcile-hooks is what an
    # operator invokes AFTER the discriminator has honestly reported a divergence it alone
    # can adjudicate, so it consults neither the baseline nor history -- consulting them is
    # what it exists to override. It is never set by a plain refresh, which is the separation
    # that lets a force path and an evidence-based discriminator coexist without the force
    # path becoming the discriminator.
    if [ "${RECONCILE_HOOKS_FORCE}" -eq 1 ]; then
      if [ "${DRY_RUN}" -eq 1 ]; then
        info "[dry-run] would RECONCILE: ${basename} (${target_sha:0:8} → ${source_sha:0:8})"
        return 0
      fi
      record_write_rollback "${target}"
      cp "${source_hook}" "${target}"
      chmod +x "${target}"
      json_set "${CHECKSUMS_FILE}" "${basename}" "${source_sha}"
      note_hook_deployed "${basename}"
      info "RECONCILED: ${basename} (${target_sha:0:8} → ${source_sha:0:8}) — forced to source by operator request"
      return 0
    fi
    local recorded_sha
    recorded_sha=$(json_get "${CHECKSUMS_FILE}" "${basename}")
    if [ -z "${recorded_sha}" ] || [ "${recorded_sha}" = "${target_sha}" ]; then
      if [ "${DRY_RUN}" -eq 1 ]; then
        info "[dry-run] would REFRESH: ${basename} (${target_sha:0:8} → ${source_sha:0:8})"
        return 0
      fi
      # Pre-write backup + rollback op. The FIRST-INSTALL branch above has recorded an
      # `rm-file` op since it was written; this branch — the only one that reaches an
      # already-installed workspace, and the whole point of --refresh-hooks — recorded
      # nothing and kept no copy. `git revert` restores the repository; it does not
      # restore .claude/hooks/, so without this the prior deployed bytes were simply
      # gone and a partial refresh had no way back.
      record_write_rollback "${target}"
      cp "${source_hook}" "${target}"
      chmod +x "${target}"
      json_set "${CHECKSUMS_FILE}" "${basename}" "${source_sha}"
      note_hook_deployed "${basename}"
      info "REFRESHED: ${basename} (${target_sha:0:8} → ${source_sha:0:8})"
      return 0
    fi

    # The baseline said "different from the record". That is NOT the same as "an operator
    # edited this", because the record is stale on any maintained instance -- which is the
    # whole defect. Consult a SECOND oracle before refusing.
    #
    # ONLY ON THIS BRANCH, and that scoping is what bounds the cost: the refresh arm above is
    # already decided, a healthy hook returned via the in-sync arm long before here, and the
    # walk is over ONE hook's own history. A healthy instance consults no history at all.
    local verdict_line verdict why
    verdict_line="$(hook_history_classify "core/hooks/${basename}" "${target_sha}")"
    verdict="${verdict_line%% *}"
    why="${verdict_line#* }"

    if [ "${verdict}" = "STALE" ]; then
      if [ "${DRY_RUN}" -eq 1 ]; then
        info "[dry-run] would REFRESH: ${basename} (${target_sha:0:8} → ${source_sha:0:8}) — ${why}"
        return 0
      fi
      record_write_rollback "${target}"
      cp "${source_hook}" "${target}"
      chmod +x "${target}"
      json_set "${CHECKSUMS_FILE}" "${basename}" "${source_sha}"
      note_hook_deployed "${basename}"
      info "REFRESHED: ${basename} (${target_sha:0:8} → ${source_sha:0:8}) — ${why}"
      return 0
    fi

    # DIVERGENT or UNCLASSIFIED-DEPTH. Both preserve, and the distinction is in the message
    # rather than in the action: an unfinished search must not be reported as a finding.
    #
    # The remedy this names has to be one that CHANGES the outcome. The message this replaces
    # said "re-run setup-workspace.sh to reconcile", and a re-run provably does not -- it takes
    # this same branch and preserves again, which is what made the failure silent AND
    # self-perpetuating.
    warn "PRESERVED (operator-edited): ${basename} — ${why}. Not overwritten. To force it back to source: docs/scripts/setup-workspace.sh --reconcile-hooks --workspace-root ${WORKSPACE_ROOT} --config-root ${CONFIG_ROOT} --source-repo ${SOURCE_REPO}. A plain --refresh-hooks re-run will preserve it again."
    json_set "${CHECKSUMS_FILE}" "${basename}" "${target_sha}"
    note_hook_declined "${basename}"
    return 0
  fi

  # Drift — check cached decision first (FM-2 absorption)
  local cached_sha cached_action
  cached_sha=$(json_get_obj_field "${DRIFT_DECISIONS_FILE}" "${basename}" "source_sha_seen")
  cached_action=$(json_get_obj_field "${DRIFT_DECISIONS_FILE}" "${basename}" "operator_decision")
  if [ -n "${cached_sha}" ] && [ "${cached_sha}" = "${source_sha}" ]; then
    case "${cached_action}" in
      skip)
        info "SKIPPED (cached): ${basename}"
        json_set "${CHECKSUMS_FILE}" "${basename}" "${target_sha}"
        return 0
        ;;
      overwrite)
        cp "${source_hook}" "${target}"
        chmod +x "${target}"
        json_set "${CHECKSUMS_FILE}" "${basename}" "${source_sha}"
        info "OVERWROTE (cached): ${basename}"
        return 0
        ;;
    esac
  fi

  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] DRIFT: ${basename} (source ${source_sha} ≠ target ${target_sha})"
    return 0
  fi

  # Interactive prompt
  warn "DRIFT: ${basename}"
  warn "  Source SHA: ${source_sha}"
  warn "  Target SHA: ${target_sha}"
  # --non-interactive never prompts and never reads stdin: the deployed copy is left in
  # place (the prompt's default, N). Nothing is recorded, deliberately. An
  # operator_decision that no operator made would silently suppress this prompt on the
  # next interactive run, and recording the deployed bytes as the baseline would let the
  # next --refresh-hooks read an operator edit as an unedited platform copy.
  if [ "${NON_INTERACTIVE}" -eq 1 ]; then
    warn "PRESERVED (non-interactive): ${basename} — not overwritten and no decision recorded. Re-run without --non-interactive to decide, or take the source version with: docs/scripts/setup-workspace.sh --reconcile-hooks --workspace-root ${WORKSPACE_ROOT} --config-root ${CONFIG_ROOT} --source-repo ${SOURCE_REPO}"
    return 0
  fi
  local response=""
  while true; do
    printf '  Overwrite? (y/N/diff): ' >&2
    if ! read -r response; then
      response="N"
    fi
    case "${response}" in
      y|Y)
        cp "${source_hook}" "${target}"
        chmod +x "${target}"
        json_set "${CHECKSUMS_FILE}" "${basename}" "${source_sha}"
        json_set_obj "${DRIFT_DECISIONS_FILE}" "${basename}" \
          "operator_decision" "overwrite" "source_sha_seen" "${source_sha}"
        info "OVERWROTE: ${basename}"
        return 0
        ;;
      n|N|"")
        json_set "${CHECKSUMS_FILE}" "${basename}" "${target_sha}"
        json_set_obj "${DRIFT_DECISIONS_FILE}" "${basename}" \
          "operator_decision" "skip" "source_sha_seen" "${source_sha}"
        info "SKIPPED: ${basename} (operator declined overwrite)"
        return 0
        ;;
      diff|d|D)
        diff -u "${target}" "${source_hook}" || true
        ;;
      *)
        warn "Please answer y, N, or diff."
        ;;
    esac
  done
}

install_mode_template_if_missing() {
  local template_name="$1"
  local mode_name="$2"
  local source="${SOURCE_REPO}/core/hooks/${template_name}"
  local target="${WORKSPACE_ROOT}/.claude/hooks/${mode_name}"
  if [ ! -f "${source}" ]; then
    return 0
  fi
  if [ -e "${target}" ]; then
    info "PRESERVED (operator-state): ${mode_name}"
    return 0
  fi
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would install mode template: ${mode_name}"
    return 0
  fi
  cp "${source}" "${target}"
  info "INSTALLED mode default: ${mode_name}"
  printf 'rm-file:%s\n' "${target}" >> "${ROLLBACK_OPS_FILE}"
}

# main_worktree_of <script>
#
# Prints the physical path of the source repo's MAIN worktree, the checkout whose
# core/hooks/<script> every git hook this installer wires must run, or nothing when it does
# not resolve. Linked worktrees share the repo's hooks dir, so a hook linked into a
# worktree's copy runs that branch's unreviewed content on every merge, commit or push, and
# dangles once the worktree is swept; git skips a dangling hook without a word.
main_worktree_of() {
  local mw_script="$1" mw_wl mw_main
  # Captured, then cut -- never piped into a reader that stops early. Under `set -Eeuo
  # pipefail` an early-exiting reader (awk … exit, head) makes git's EPIPE the pipeline's
  # status, and on a repo with a few hundred worktrees that aborted the install every time.
  mw_wl="$(git -C "${SOURCE_REPO}" worktree list --porcelain 2>/dev/null || true)"
  mw_main="${mw_wl%%$'\n'*}"
  case "${mw_main}" in "worktree "*) mw_main="${mw_main#worktree }" ;; *) mw_main="" ;; esac
  [ -n "${mw_main}" ] && mw_main="$(cd "${mw_main}" 2>/dev/null && pwd -P || true)"
  # Where that first entry names a git dir rather than a checkout (a separate git dir, a
  # submodule) and the source repo is not a linked worktree, its own top level is the checkout.
  if [ ! -f "${mw_main}/core/hooks/${mw_script}" ] \
     && [ "$(git -C "${SOURCE_REPO}" rev-parse --absolute-git-dir 2>/dev/null || true)" = \
          "$(git -C "${SOURCE_REPO}" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || true)" ]; then
    mw_main="$(git -C "${SOURCE_REPO}" rev-parse --show-toplevel 2>/dev/null || true)"
    [ -n "${mw_main}" ] && mw_main="$(cd "${mw_main}" 2>/dev/null && pwd -P || true)"
  fi
  printf '%s' "${mw_main}"
}

# wire_pii_git_hook <git-hook> <script> <label> <purpose> <subject> <reads> <scoped> <hooks-dir>
#
# Links <hooks-dir>/<git-hook> to the main worktree's core/hooks/<script>. The hook registry
# classes the PII guard as security/floor -- always enforce, never silently disabled -- and
# install_hooks' copy loop only places the scripts in .claude/hooks/, which git never reads.
# Without these links the guard is fully off.
#
# Same scope and the same target as the post-merge block (<scoped>, <hooks-dir>, the main
# worktree's copy per main_worktree_of), for the same reasons: the test suites pass the REAL
# checkout as --source-repo, and linked worktrees share this hooks dir. Two choices differ
# from that block:
#   - The link is relative when the hooks dir is <main>/.git/hooks (survives moving the
#     repo), absolute otherwise (a core.hooksPath elsewhere).
#   - An existing hook that is not ours is never replaced: it stays, and the run says
#     loudly that the guard is not active. A link of ours that is stale or points at a
#     worktree copy is re-pointed.
wire_pii_git_hook() {
  local pc_hook="$1" pc_script="$2" pc_label="$3" pc_purpose="$4" pc_subject="$5" pc_reads="$6"
  local pc_scoped="$7" pc_hdir="$8"
  local pc_dst pc_main pc_target pc_link pc_cur pc_hp_eff pc_hp_local
  pc_dst="${pc_hdir}/${pc_hook}"
  pc_main="$(main_worktree_of "${pc_script}")"
  pc_target="${pc_main}/core/hooks/${pc_script}"
  # A core.hooksPath set outside this repository's own config (global or system scope) names
  # a hooks dir other repositories share; wiring the guard there would scan their commits too.
  pc_hp_eff="$(git -C "${SOURCE_REPO}" config --get core.hooksPath 2>/dev/null || true)"
  pc_hp_local="$(git -C "${SOURCE_REPO}" config --local --get core.hooksPath 2>/dev/null || true)"
  if [ -n "${pc_hdir}" ] && [ "$(cd "${pc_hdir}" 2>/dev/null && pwd -P)" = "${pc_main}/.git/hooks" ]; then
    pc_link="../../core/hooks/${pc_script}"
  else
    pc_link="${pc_target}"
  fi
  if [ "${pc_scoped}" -eq 0 ]; then
    info "NOTE: ${pc_label} not auto-wired (source repo is outside this workspace root)."
    info "      It is a security/floor control; wire it from the repo root:"
    info "        ln -s ../../core/hooks/${pc_script} \"\$(git rev-parse --path-format=absolute --git-path hooks)/${pc_hook}\""
  elif [ -n "${pc_hp_eff}" ] && [ -z "${pc_hp_local}" ]; then
    info "NOTE: ${pc_label} not auto-wired: core.hooksPath (${pc_hp_eff}) is set outside this"
    info "      repository's config, a hooks dir other repositories share. Wire it there by hand if intended."
  elif [ -z "${pc_main}" ] || [ -z "${pc_hdir}" ] || [ ! -x "${pc_target}" ]; then
    warn "${pc_label} NOT installed: main worktree, hooks dir or an executable ${pc_target} did not resolve. ${pc_subject} are not scanned for PII."
  elif [ -L "${pc_dst}" ] || [ -e "${pc_dst}" ]; then
    pc_cur="$(readlink "${pc_dst}" 2>/dev/null || true)"
    if [ -L "${pc_dst}" ] && [ "$(cd "$(dirname "${pc_dst}")" && cd "$(dirname "${pc_cur}")" 2>/dev/null && pwd -P)/$(basename "${pc_cur}")" = "${pc_target}" ]; then
      info "OK: ${pc_label} already wired (${pc_dst})"
    elif [ -L "${pc_dst}" ] && [ "$(basename "${pc_cur}")" = "${pc_script}" ]; then
      if [ "${DRY_RUN}" -eq 1 ]; then
        info "[dry-run] would re-point the stale ${pc_label} link ${pc_dst} (now -> ${pc_cur})"
      else
        # Removed BEFORE the rollback record, deliberately: recording a live symlink makes
        # the ledger `cp` its target, and replaying that would write through the new link
        # into the main worktree's guard. A rolled-back re-point therefore leaves no hook,
        # which the next run (or validate-install A3d / A3e) reports.
        rm -f "${pc_dst}"
        record_write_rollback "${pc_dst}"
        ln -s "${pc_link}" "${pc_dst}"
        info "WIRED: ${pc_label} re-pointed (was -> ${pc_cur})"
      fi
    else
      warn "${pc_label} NOT active: ${pc_dst} is a different hook and was left in place."
      warn "  To keep both, have that hook also run ${pc_target} (${pc_reads})."
    fi
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would wire ${pc_label} → ${pc_dst}"
  else
    mkdir -p "${pc_hdir}"
    record_write_rollback "${pc_dst}"
    ln -s "${pc_link}" "${pc_dst}"
    # WIRED, not INSTALLED: update.sh counts REFRESHED/MODE-REPAIRED/RECONCILED/WIRED to
    # decide whether the update changed anything, and INSTALLED is logged on every run.
    info "WIRED: ${pc_label} (${pc_purpose})"
  fi
}

install_hooks() {
  if [ "${DRY_RUN}" -eq 0 ]; then
    if ! mkdir -p "${WORKSPACE_ROOT}/.claude/hooks"; then
      err "mkdir failed: ${WORKSPACE_ROOT}/.claude/hooks"
      exit 73
    fi
  fi

  # PR-1 + PR-3 + FM-6 absorption: data-driven; `*.sh` only; tests/ excluded.
  local source_hook installed_count=0
  for source_hook in "${SOURCE_REPO}/core/hooks/"*.sh; do
    [ -f "${source_hook}" ] || continue
    install_hook_with_checksum "${source_hook}"
    installed_count=$((installed_count + 1))
  done

  if [ "${installed_count}" -lt "${EXPECTED_HOOK_COUNT_MIN}" ] && [ "${DRY_RUN}" -eq 0 ]; then
    warn "Only ${installed_count} hooks installed (expected ≥ ${EXPECTED_HOOK_COUNT_MIN})"
  fi
  info "Hook install pass complete (${installed_count} hooks processed)"

  # Co-deploy the shared path-leak primitive NEXT TO the hooks. block-gh-path-leak.sh
  # (#1137) sources it from ${HOOK_DIR}/path-leak-patterns.sh at runtime; the source
  # primitive lives at core/deploy/tools/ (shared with deploy.sh Check 43), which the
  # deployed .claude/hooks/ cannot reach — so without this copy the deployed hook
  # fail-opens. It is a sourced lib, not a registered hook (no block-* name), so the
  # hook-registry checks correctly ignore it. (#1850)
  local primitive_src="${SOURCE_REPO}/core/deploy/tools/path-leak-patterns.sh"
  local primitive_dst="${WORKSPACE_ROOT}/.claude/hooks/path-leak-patterns.sh"
  if [ ! -r "${primitive_src}" ]; then
    warn "path-leak primitive not found at ${primitive_src}; block-gh-path-leak will fail-open"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy path-leak primitive → ${primitive_dst}"
  else
    record_write_rollback "${primitive_dst}"
    cp "${primitive_src}" "${primitive_dst}"
    info "INSTALLED: path-leak primitive (block-gh-path-leak dependency)"
  fi

  # Co-deploy the shared operator-instance / needle resolver NEXT TO the hooks.
  # block-scope-segregation.sh (#384) sources it from ${HOOK_DIR}/lib-instance-path.sh
  # at runtime to resolve the gitignored localized-context needle file (its CD-4
  # coworker/org/client-project needle scan); the source lib lives at core/deploy/
  # (shared with deploy.sh + git-pre-commit-pii.sh), which the deployed .claude/hooks/
  # cannot reach — so without this copy the hook's localized-needle class silently
  # no-ops. The Gate 2 skill-edit hook and allowlist-add.sh resolve the skill-editor
  # exemption list through it too: without the copy the hook grants no exemption and the
  # writer refuses the list. The list's seed path (the manifest row) is unchanged. It is
  # a sourced lib, not a registered hook (no block-* name), so the hook-registry checks
  # correctly ignore it. Mirrors the path-leak primitive co-deploy.
  local needlelib_src="${SOURCE_REPO}/core/deploy/lib-instance-path.sh"
  local needlelib_dst="${WORKSPACE_ROOT}/.claude/hooks/lib-instance-path.sh"
  if [ ! -r "${needlelib_src}" ]; then
    warn "lib-instance-path.sh not found at ${needlelib_src}; block-scope-segregation localized-needle scan will no-op"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy lib-instance-path.sh → ${needlelib_dst}"
  else
    record_write_rollback "${needlelib_dst}"
    cp "${needlelib_src}" "${needlelib_dst}"
    info "INSTALLED: lib-instance-path.sh (block-scope-segregation needle resolver)"
  fi

  # Co-deploy the shared jq/dependency resolver into .claude/hooks/lib/. Every security
  # hook sources it from ${HOOK_DIR}/lib/dep-resolve.sh at runtime (GHSA-9cjm-v22x-4x33)
  # and fails CLOSED without it — so a missing copy would make the deployed hooks block
  # every tool call (and verify_hooks_invokable would roll back this install). HARD
  # dependency; mirrors the source layout core/hooks/lib/.
  local depresolve_src="${SOURCE_REPO}/core/hooks/lib/dep-resolve.sh"
  local depresolve_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/dep-resolve.sh"
  if [ ! -r "${depresolve_src}" ]; then
    warn "dep-resolve.sh not found at ${depresolve_src}; deployed hooks will fail CLOSED"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy dep-resolve.sh → ${depresolve_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${depresolve_dst}"
    cp "${depresolve_src}" "${depresolve_dst}"
    info "INSTALLED: dep-resolve.sh (shared hook jq/dependency resolver)"
  fi

  # Install the post-merge deploy git hook into the SOURCE REPO's own hooks dir,
  # so a merge landing on main in the primary checkout redeploys changed skills
  # without the operator remembering to. The hook itself carries the guards that
  # keep it from firing in a worktree or off main.
  #
  # THIS BLOCK IS SCOPED, AND THE SCOPE IS LOAD-BEARING. Every co-deploy above
  # writes into ${WORKSPACE_ROOT}/.claude/hooks — a path the install test suites
  # sandbox by passing --workspace-root <mktemp>. This block is the only one that
  # writes into the SOURCE REPO, which those same suites pass as the REAL
  # repository (--source-repo "${REPO_ROOT}", in roughly ten test files). Firing
  # unconditionally therefore installs a live git hook into the operator's own
  # checkout every time the install regression runs — measured, not hypothesised.
  #
  # So the install is scoped to the case where this repo is demonstrably the one
  # this workspace was built from: the source repo resolves INSIDE the workspace
  # root, which is the documented default layout (workspace ~/Claude, repo
  # ~/Claude/pmo-platform). A sandbox workspace never contains the real repo, so
  # every test skips it. A repo cloned outside the workspace is a legitimate but
  # non-default layout: it is told how to install the hook rather than silently
  # skipped, and PMO_INSTALL_GIT_HOOKS=1 forces the install for it.
  #
  # The link targets the MAIN worktree's copy (main_worktree_of), never ${SOURCE_REPO}'s:
  # an install run from a linked worktree would otherwise make every merge in the primary
  # run that worktree's deploy script, unreviewed branch edits included, and leave the hook
  # dangling once the worktree is swept. An unresolved main worktree leaves gh_src empty,
  # which the unresolved branch below reports instead of linking anything.
  local gh_main gh_src=""
  gh_main="$(main_worktree_of git-post-merge-deploy.sh)"
  [ -n "${gh_main}" ] && gh_src="${gh_main}/core/hooks/git-post-merge-deploy.sh"
  local gh_dir gh_dst gh_repo_abs gh_ws_abs gh_scoped=0
  gh_repo_abs="$(cd "${SOURCE_REPO}" 2>/dev/null && pwd -P || true)"
  gh_ws_abs="$(cd "${WORKSPACE_ROOT}" 2>/dev/null && pwd -P || true)"
  if [ -n "${gh_repo_abs}" ] && [ -n "${gh_ws_abs}" ]; then
    case "${gh_repo_abs}/" in
      "${gh_ws_abs}"/*) gh_scoped=1 ;;
      *) gh_scoped=0 ;;
    esac
  fi
  [ "${PMO_INSTALL_GIT_HOOKS:-0}" = "1" ] && gh_scoped=1

  # Resolve the hooks dir through rev-parse, never a "${SOURCE_REPO}/.git/hooks"
  # literal: in a linked worktree .git is a FILE and the literal names nothing,
  # and a repo may set core.hooksPath, which only --git-path honours. The
  # ABSOLUTE form is requested explicitly, because plain `--git-path hooks`
  # returns a repo-relative path when core.hooksPath is unset — the ordinary case
  # for a fresh clone — and a relative destination would resolve against THIS
  # script's cwd rather than the repo. The fallback absolutizes by hand so an
  # older git predating --path-format is still correct rather than silently wrong.
  gh_dir="$(git -C "${SOURCE_REPO}" rev-parse --path-format=absolute --git-path hooks 2>/dev/null || true)"
  if [ -z "${gh_dir}" ]; then
    gh_dir="$(git -C "${SOURCE_REPO}" rev-parse --git-path hooks 2>/dev/null || true)"
    case "${gh_dir}" in
      "" | /*) : ;;
      *) gh_dir="${SOURCE_REPO}/${gh_dir}" ;;
    esac
  fi
  gh_dst="${gh_dir}/post-merge"
  if [ "${gh_scoped}" -eq 0 ]; then
    info "NOTE: post-merge deploy git hook not auto-installed (source repo is outside this workspace root)."
    info "      To enable automatic redeploy on merge, run from the repo root:"
    info "        ln -sf ../../core/hooks/git-post-merge-deploy.sh \"$(git rev-parse --git-path hooks)/post-merge\""
  elif [ ! -r "${gh_src}" ] || [ -z "${gh_dir}" ]; then
    # Never fatal. A SOURCE_REPO that is not a git checkout is a legitimate
    # install shape; the operator simply does not get the automatic redeploy.
    warn "post-merge deploy hook not installed (source or hooks dir unresolved); skill deploys stay manual"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would install post-merge git hook → ${gh_dst}"
  else
    mkdir -p "${gh_dir}"
    record_write_rollback "${gh_dst}"
    ln -sf "${gh_src}" "${gh_dst}"
    info "INSTALLED: post-merge deploy git hook (auto-redeploy on merge to main)"
  fi

  # Wire the PII guard into the source repo's git hooks (GHSA-c748): the commit-time guard as
  # pre-commit, and the push-time backstop as pre-push. git runs pre-commit only for `git
  # commit`; merge, cherry-pick, revert, rebase, stash and commit-tree make commits without
  # it, so pre-push is where those are read before they leave this machine. One helper wires
  # both, so they share every scope and ownership rule below.
  wire_pii_git_hook pre-commit git-pre-commit-pii.sh "PII pre-commit guard" "commit-time PII scan" \
    "Commits" "it reads the staged diff itself" "${gh_scoped}" "${gh_dir}"
  wire_pii_git_hook pre-push git-pre-push-pii.sh "PII pre-push guard" "push-time PII scan" \
    "Pushes" "it reads git's pre-push input on stdin" "${gh_scoped}" "${gh_dir}"

  # Co-deploy the shared positional-issue-ref classifier into .claude/hooks/lib/.
  # block-fragile-refs.sh sources it from ${HOOK_DIR}/lib/positional-issueref.awk at
  # runtime; the source lib lives at core/hooks/lib/ (shared with the fixture-runner and
  # the reference-durability CI), which the deployed .claude/hooks/ cannot reach. Without
  # this copy the deployed hook cannot run its positional detector (BLOCK-FRAGILE-REF-003)
  # and — post GHSA-g9g6-28c9-vrx5 — fails CLOSED in enforce (or degrades in warn). It is
  # a sourced lib, not a registered hook (no block-* name), so hook-registry checks ignore
  # it. HARD dependency; mirrors the dep-resolve.sh co-deploy above.
  local posawk_src="${SOURCE_REPO}/core/hooks/lib/positional-issueref.awk"
  local posawk_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/positional-issueref.awk"
  if [ ! -r "${posawk_src}" ]; then
    warn "positional-issueref.awk not found at ${posawk_src}; block-fragile-refs positional detector will fail closed in enforce"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy positional-issueref.awk → ${posawk_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${posawk_dst}"
    cp "${posawk_src}" "${posawk_dst}"
    info "INSTALLED: positional-issueref.awk (block-fragile-refs positional classifier)"
  fi

  # Co-deploy the shared command-position canonicalizer into .claude/hooks/lib/.
  # All FOUR anchor-carrying hooks (block-destructive, block-egress, block-fs-boundary,
  # block-rm-prefer-trash) read it from ${HOOK_DIR}/lib/command-position.awk at runtime to
  # decide where a command actually starts; without it their matchers see only start-of-line
  # and `;`/`&`/`|` positions, which is the blind spot this file exists to close. Each hook
  # canaries it and — post GHSA-g9g6-28c9-vrx5 posture — fails CLOSED in enforce (the
  # mode-gated pair degrade to the raw command in warn). HARD dependency; mirrors the
  # positional-issueref.awk co-deploy above. Sourced lib, not a registered hook (no block-*
  # name), so hook-registry checks ignore it.
  local cmdposawk_src="${SOURCE_REPO}/core/hooks/lib/command-position.awk"
  local cmdposawk_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/command-position.awk"
  # ABORT, do not warn-and-continue. Every other co-deploy above warns and proceeds, and
  # for a soft dependency that is right — the workspace degrades but keeps working. This
  # one is different in kind: the four hooks are copied into place BEFORE this point in
  # the same function, so a warn-and-continue here does not degrade the workspace, it
  # CREATES the fail-closed state. Measured: 412 of 871 assertions flip to deny and none
  # to allow, and the two unconditional deniers ignore the .mode escape hatch entirely, so
  # "flip to warn" recovers only half the bundle. A partial hook state without this file
  # is the failure mode, so the install refuses to create it and lets the EXIT trap put
  # the pre-write bundle back.
  #
  # Exit 74 (EX_IOERR) is deliberate: it is NOT one of the no-mutation codes cleanup()
  # skips rollback for (64/66/69/78), so the trap runs and the restore-file ops recorded
  # above are replayed.
  if [ ! -r "${cmdposawk_src}" ]; then
    err "command-position.awk not readable at ${cmdposawk_src}"
    err "  All four anchor-carrying hooks (block-destructive, block-egress, block-fs-boundary,"
    err "  block-rm-prefer-trash) read this file at startup and FAIL CLOSED without it."
    err "  Refusing to leave the hook bundle in that state; rolling back."
    exit 74
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy command-position.awk → ${cmdposawk_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${cmdposawk_dst}"
    cp "${cmdposawk_src}" "${cmdposawk_dst}"
    info "INSTALLED: command-position.awk (shared command-start canonicalizer, 4 hooks)"
  fi

  # Co-deploy the reference-durability detector constants into .claude/hooks/lib/.
  # block-fragile-refs.sh sources it from ${HOOK_DIR}/lib/fragile-ref-patterns.sh at runtime
  # to obtain EVERY detector pattern it evaluates; the source lib lives at core/hooks/lib/
  # (shared with the fixture-runner and the reference-durability CI), which the deployed
  # .claude/hooks/ cannot reach. Without this copy the hook has no patterns at all — and an
  # unset pattern is an EMPTY ERE that matches every line, so a missing copy would INVERT the
  # detector rather than disable it. The hook therefore fails CLOSED in enforce (blocking every
  # durable-corpus write) and stands down entirely in warn/off. Sourced lib, not a registered
  # hook (no block-* name), so hook-registry checks ignore it. HARD dependency; mirrors the
  # positional-issueref.awk co-deploy above.
  local patternslib_src="${SOURCE_REPO}/core/hooks/lib/fragile-ref-patterns.sh"
  local patternslib_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/fragile-ref-patterns.sh"
  if [ ! -r "${patternslib_src}" ]; then
    warn "fragile-ref-patterns.sh not found at ${patternslib_src}; block-fragile-refs will fail CLOSED in enforce (all detectors unavailable)"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy fragile-ref-patterns.sh → ${patternslib_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${patternslib_dst}"
    cp "${patternslib_src}" "${patternslib_dst}"
    info "INSTALLED: fragile-ref-patterns.sh (block-fragile-refs detector constants)"
  fi

  # Co-deploy the master-activation gate lib into .claude/hooks/lib/. Every block-* hook
  # sources it from ${HOOK_DIR}/lib/master-enable.sh at runtime (#310) to resolve the
  # durable opt-in master-enable state (default OFF). A MISSING copy is
  # fail-toward-current-behavior — the hook keeps its existing .mode enforcement, never
  # silently disabled — so this is a SOFT dependency (unlike the HARD dep-resolve.sh);
  # but without it the opt-in default-OFF cannot take effect. Sourced lib, not a registered
  # hook (no block-* name) → the hook-registry checks correctly ignore it. Mirrors the
  # dep-resolve.sh co-deploy above; reached by every flow (fresh / rebootstrap / the
  # refresh-hooks path update.sh delegates to), so a hook update keeps this lib fresh too.
  local masterlib_src="${SOURCE_REPO}/core/hooks/lib/master-enable.sh"
  local masterlib_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/master-enable.sh"
  if [ ! -r "${masterlib_src}" ]; then
    warn "master-enable.sh not found at ${masterlib_src}; block-* master-activation gate will fail-toward-current-behavior (hooks keep enforcing)"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy master-enable.sh → ${masterlib_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${masterlib_dst}"
    cp "${masterlib_src}" "${masterlib_dst}"
    info "INSTALLED: master-enable.sh (block-* master-activation gate)"
  fi

  # Co-deploy the workspace-scope gate lib into .claude/hooks/lib/. Every block-* PreToolUse
  # hook sources it from ${HOOK_DIR}/lib/scope-guard.sh at runtime (#4436) as precedence
  # layer 3, so a hook is inert for a tool call whose working directory is outside the
  # governed workspace root. A MISSING copy is fail-toward-current-behavior on the LIB axis —
  # the hook keeps enforcing rather than going silent — so this is a SOFT dependency, exactly
  # like master-enable.sh; but without it the re-homed PreToolUse wiring is unbounded and
  # hooks fire in unrelated repositories. Sourced lib, not a registered hook (no block-*
  # name) → the hook-registry checks correctly ignore it. Reached by every flow (fresh /
  # rebootstrap / the refresh-hooks path update.sh delegates to).
  local scopelib_src="${SOURCE_REPO}/core/hooks/lib/scope-guard.sh"
  local scopelib_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/scope-guard.sh"
  if [ ! -r "${scopelib_src}" ]; then
    warn "scope-guard.sh not found at ${scopelib_src}; block-* hooks will be UNBOUNDED (they enforce in every session that loads the wiring)"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy scope-guard.sh → ${scopelib_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${scopelib_dst}"
    cp "${scopelib_src}" "${scopelib_dst}"
    info "INSTALLED: scope-guard.sh (block-* workspace-scope gate)"
  fi

  # Co-deploy the shared repository-membership helper into .claude/hooks/lib/ (#6200).
  # block-autonomy-ceiling.sh and block-draft-files.sh source it for every "is this path in a working
  # tree of the platform?" question. A MISSING copy is NOT fail-toward-current-behavior for the
  # Tier-0 floor: block-autonomy-ceiling fails its governance and disclosure questions CLOSED without
  # it (only block-draft-files abstains). The Section 22a2 closure post-condition, which derives this
  # requirement from the deployed hooks, therefore refuses a refresh that omits it. Sourced lib, not a
  # registered hook (no block-* name), so the hook-registry checks correctly ignore it. Reached by
  # every flow (fresh / rebootstrap / the refresh-hooks path update.sh delegates to).
  local memberlib_src="${SOURCE_REPO}/core/hooks/lib/platform-membership.sh"
  local memberlib_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/platform-membership.sh"
  if [ ! -r "${memberlib_src}" ]; then
    warn "platform-membership.sh not found at ${memberlib_src}; block-autonomy-ceiling will fail its membership questions closed and block-draft-files will abstain at its identity gate"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy platform-membership.sh → ${memberlib_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${memberlib_dst}"
    cp "${memberlib_src}" "${memberlib_dst}"
    info "INSTALLED: platform-membership.sh (shared repository-membership helper)"
  fi

  # Co-deploy the hosted-body reader and the memory-reference shape into .claude/hooks/lib/ (#8332).
  # block-gh-path-leak.sh sources both, and block-scope-segregation.sh sources the reader, to read
  # the body a gh command posts. A MISSING copy fails toward the rule, not away from it: path-leak
  # reports PRIMITIVE-MISSING (enforce blocks every gh write it gates) and scope-seg blocks a mapped
  # public write with SEG-002. Sourced libs, not registered hooks, so the hook-registry checks
  # correctly ignore them. Reached by every flow (fresh / rebootstrap / the refresh-hooks path).
  local hostedbody_src="${SOURCE_REPO}/core/hooks/lib/hosted-body.sh"
  local hostedbody_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/hosted-body.sh"
  if [ ! -r "${hostedbody_src}" ]; then
    warn "hosted-body.sh not found at ${hostedbody_src}; block-gh-path-leak and block-scope-segregation will report their missing-library posture on every gh body write"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy hosted-body.sh → ${hostedbody_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${hostedbody_dst}"
    cp "${hostedbody_src}" "${hostedbody_dst}"
    info "INSTALLED: hosted-body.sh (shared hosted-body reader)"
  fi
  local memoryref_src="${SOURCE_REPO}/core/hooks/lib/memory-ref-patterns.sh"
  local memoryref_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/memory-ref-patterns.sh"
  if [ ! -r "${memoryref_src}" ]; then
    warn "memory-ref-patterns.sh not found at ${memoryref_src}; block-gh-path-leak will report its missing-library posture on every gh body write"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy memory-ref-patterns.sh → ${memoryref_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${memoryref_dst}"
    cp "${memoryref_src}" "${memoryref_dst}"
    info "INSTALLED: memory-ref-patterns.sh (memory-reference shape)"
  fi

  # Co-deploy the tracker parser and the organization resolver into .claude/hooks/lib/ (#9289).
  # block-scope-segregation.sh sources tracker-config.sh to read the [trackers.<id>] blocks and
  # resolve a filing's destination; deploy.sh Check 85 reads the same file through the same
  # parser. A MISSING parser fails toward the rule: under enforce the filing guard refuses every
  # filing verb (LIB-MISSING). At a private destination, when Organization records exist, the
  # guard asks the organization-scan core (#9290): it sources org-scan.sh, which runs
  # org-scan.py, which loads resolve-path-organization.py; the resolver loads
  # compose-portfolio.py and _frontmatter.py. Each finds the next in its own directory, so all
  # of them land side by side. A MISSING core or resolver at two or more organizations is
  # SEG-007 resolver-unavailable. block-org-write-guard.sh asks the same core about each write
  # and reports a missing part as BLOCK-ORG-WRITE-007. The schema lands beside them
  # too: the resolver's --self-test reads its ownership table, and every flow runs that
  # self-test after this function (assert_resolver_self_test). Sourced, called or read
  # helpers, not registered hooks. Reached by every flow (fresh / rebootstrap / refresh-hooks).
  local trackercfg_src="${SOURCE_REPO}/core/hooks/lib/tracker-config.sh"
  local trackercfg_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/tracker-config.sh"
  if [ ! -r "${trackercfg_src}" ]; then
    warn "tracker-config.sh not found at ${trackercfg_src}; block-scope-segregation will report its missing-library posture on every filing verb"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy tracker-config.sh → ${trackercfg_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${trackercfg_dst}"
    cp "${trackercfg_src}" "${trackercfg_dst}"
    info "INSTALLED: tracker-config.sh (shared tracker parser)"
  fi
  local orgscansh_src="${SOURCE_REPO}/core/hooks/lib/org-scan.sh"
  local orgscansh_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/org-scan.sh"
  if [ ! -r "${orgscansh_src}" ]; then
    warn "org-scan.sh not found at ${orgscansh_src}; block-scope-segregation and block-org-write-guard cannot run their organization scans"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy org-scan.sh → ${orgscansh_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${orgscansh_dst}"
    cp "${orgscansh_src}" "${orgscansh_dst}"
    info "INSTALLED: org-scan.sh (organization-scan library)"
  fi
  local orgscanpy_src="${SOURCE_REPO}/core/deploy/tools/org-scan.py"
  local orgscanpy_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/org-scan.py"
  if [ ! -r "${orgscanpy_src}" ]; then
    warn "org-scan.py not found at ${orgscanpy_src}; block-scope-segregation and block-org-write-guard cannot run their organization scans"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy org-scan.py → ${orgscanpy_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${orgscanpy_dst}"
    cp "${orgscanpy_src}" "${orgscanpy_dst}"
    info "INSTALLED: org-scan.py (organization-scan core)"
  fi
  local orgresolver_src="${SOURCE_REPO}/core/deploy/tools/resolve-path-organization.py"
  local orgresolver_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/resolve-path-organization.py"
  if [ ! -r "${orgresolver_src}" ]; then
    warn "resolve-path-organization.py not found at ${orgresolver_src}; when two or more organizations exist, block-scope-segregation will refuse a private filing as resolver-unavailable and block-org-write-guard cannot place a write"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy resolve-path-organization.py → ${orgresolver_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${orgresolver_dst}"
    cp "${orgresolver_src}" "${orgresolver_dst}"
    info "INSTALLED: resolve-path-organization.py (organization resolver)"
  fi
  local orgcomposer_src="${SOURCE_REPO}/core/deploy/tools/compose-portfolio.py"
  local orgcomposer_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/compose-portfolio.py"
  if [ ! -r "${orgcomposer_src}" ]; then
    warn "compose-portfolio.py not found at ${orgcomposer_src}; the organization resolver cannot load its record reader"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy compose-portfolio.py → ${orgcomposer_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${orgcomposer_dst}"
    cp "${orgcomposer_src}" "${orgcomposer_dst}"
    info "INSTALLED: compose-portfolio.py (organization record reader, for the resolver)"
  fi
  local orgfrontmatter_src="${SOURCE_REPO}/core/deploy/tools/_frontmatter.py"
  local orgfrontmatter_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/_frontmatter.py"
  if [ ! -r "${orgfrontmatter_src}" ]; then
    warn "_frontmatter.py not found at ${orgfrontmatter_src}; the organization resolver cannot load its frontmatter reader"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy _frontmatter.py → ${orgfrontmatter_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${orgfrontmatter_dst}"
    cp "${orgfrontmatter_src}" "${orgfrontmatter_dst}"
    info "INSTALLED: _frontmatter.py (shared frontmatter reader, for the resolver)"
  fi
  local orgschema_src="${SOURCE_REPO}/core/schemas/entity-field-schemas.md"
  local orgschema_dst="${WORKSPACE_ROOT}/.claude/hooks/lib/entity-field-schemas.md"
  if [ ! -r "${orgschema_src}" ]; then
    warn "entity-field-schemas.md not found at ${orgschema_src}; the organization resolver's self-test will fail its ownership-table arm"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would co-deploy entity-field-schemas.md → ${orgschema_dst}"
  else
    mkdir -p "${WORKSPACE_ROOT}/.claude/hooks/lib"
    record_write_rollback "${orgschema_dst}"
    cp "${orgschema_src}" "${orgschema_dst}"
    info "INSTALLED: entity-field-schemas.md (the schema the resolver's self-test reads)"
  fi

  # Surface the enforcement point rather than performing it (#4436). The hooks installed
  # above are loaded ONLY by sessions whose project root resolves to the workspace root —
  # a session rooted in the repo or a worktree resolves no settings file with a hooks key
  # and therefore loads no hooks at all, which is why the script allowlist has never
  # governed the spawned-session path. Re-homing the PreToolUse wiring to user scope
  # closes that, but it writes outside the workspace root and must be ordered after
  # script-allowlist reconciliation, so it is a separate, explicit operator act.
  info "NOTE: hooks installed above load only for sessions rooted under ${WORKSPACE_ROOT}."
  info "      Repo- and worktree-rooted sessions (and the subagents they spawn) load NONE."
  info "      To extend coverage to them, after reconciling the script allowlist run:"
  info "        bash ${SOURCE_REPO}/docs/scripts/setup-workspace.sh --rehome-hook-wiring"

  install_mode_template_if_missing ".mode.template" ".mode"
  install_mode_template_if_missing "deploy-check.mode.template" "deploy-check.mode"
  # block-gh-path-leak.sh reads its OWN mode file, not the shared .mode, so that its
  # posture can be promoted without silently promoting the shared cohort. The template
  # matches the hook's in-script default; the in-script default is the operative posture,
  # since a template that is never installed carries no posture at all.
  install_mode_template_if_missing ".gh-path-leak-mode.template" ".gh-path-leak-mode"
  # block-org-write-guard.sh reads its own mode file too, for the same reason.
  install_mode_template_if_missing ".org-write-guard-mode.template" ".org-write-guard-mode"
  # block-autonomy-ceiling.sh likewise reads its own .autonomy-mode. Its template was
  # tracked but had no install call site, so a fresh install never received it and the
  # hook fell through to its in-script `enforce` default -- contradicting the WARN-MODE-
  # INITIAL posture its own header declares. That gap became load-bearing in this release:
  # mode-coupling the dependency guard makes this hook newly trip on a stale helper, so
  # without the install the version-skew over-block does not clear, it relocates here
  # (Stage 7 F-01, measured before/after). Installing the template is the whole fix.
  # `.verify-session-config-mode` has the same missing-call-site defect and is deliberately
  # NOT fixed here -- it is not on this release's path and stays with #5073, which also
  # carries the durable remedy: an assertion that every tracked mode template has a call site.
  install_mode_template_if_missing ".autonomy-mode.template" ".autonomy-mode"

  # Ship a .version snapshot alongside the deployed hooks so notify-version-
  # skew.sh resolves "the version deployed into this workspace" via its sibling
  # (<ws>/.claude/.version) without guessing the source-clone path. The clone's
  # .version is the source of truth; update.sh refreshes this snapshot on
  # update. Advisory only — a missing source .version warns but never fails.
  local version_src="${SOURCE_REPO}/.version"
  local version_dst="${WORKSPACE_ROOT}/.claude/.version"
  if [ ! -r "${version_src}" ]; then
    warn ".version not found at ${version_src}; version-skew hook will stay inert"
  elif [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would install .version snapshot → ${version_dst}"
  else
    cp "${version_src}" "${version_dst}"
    info "INSTALLED: .version snapshot ($(head -1 "${version_dst}" | tr -d '[:space:]'))"
    printf 'rm-file:%s\n' "${version_dst}" >> "${ROLLBACK_OPS_FILE}"
  fi

  json_set_bool "${ARTIFACTS_FILE}" "hooks_installed" "true"
}

# --- Section 15b: Security-hook master-activation opt-in (#310) ---
# Install-time opt-in for the core/hooks/block-* PreToolUse hook layer. DEFAULT OFF: a fresh
# public clone imposes no WORKFLOW guards until the operator opts in. The choice is written
# to the durable XDG platform-config.toml [security_hooks].master_enabled — an
# Operator-instance surface update.sh never overwrites, so it survives version upgrades
# (AC-3). Per D-R9 the security/floor-class hooks (credential-read, egress, PII-leak,
# destructive-git, rm-guard, scope-segregation, shell-injection) ALWAYS enforce regardless
# of this toggle; it governs the workflow-class hooks only. Idempotent: an already-set value
# is PRESERVED (never re-prompted or clobbered), so a rebootstrap cannot reset a prior opt-in.
configure_hook_activation() {
  local cfg="${CONFIG_ROOT}/platform-config.toml"

  # Already configured? Preserve the operator's durable choice (AC-3) — never re-prompt or
  # clobber. master_enabled is a unique key across the schema, so a flat grep is sufficient.
  if [ -f "${cfg}" ] && grep -qE '^[[:space:]]*master_enabled[[:space:]]*=' "${cfg}" 2>/dev/null; then
    local cur
    cur="$(grep -m1 -E '^[[:space:]]*master_enabled[[:space:]]*=' "${cfg}" | sed -E 's/.*=[[:space:]]*//; s/[[:space:]]*#.*//; s/[[:space:]]*$//')"
    info "PRESERVED (operator-state): [security_hooks].master_enabled = ${cur} (hook activation unchanged)"
    return 0
  fi

  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would prompt for: workflow security-hook activation (default OFF), then write [security_hooks].master_enabled to ${cfg}"
    return 0
  fi

  # --non-interactive: take the declared default (OFF) without prompting or reading
  # stdin -- the same value a closed stdin reaches through the read fallback below.
  if [ "${NON_INTERACTIVE}" -eq 1 ]; then
    write_security_hooks_config "${cfg}" "false"
    info "Hook activation set: [security_hooks].master_enabled = false (${cfg}) — non-interactive: declared default, no prompt"
    return 0
  fi

  # Prompt — default OFF. EOF → OFF (the public-safe default); --non-interactive returned above.
  local response=""
  printf '\n' >&2
  printf 'Activate the pmo-platform WORKFLOW security hooks now?\n' >&2
  printf '  The always-enforce security/floor hooks (credential-read, egress, PII-leak,\n' >&2
  printf '  destructive-git, rm-guard, scope-segregation, shell-injection) are ALWAYS active\n' >&2
  printf '  and are NOT affected by this choice. This governs only the opt-in WORKFLOW hooks\n' >&2
  printf '  (draft-files, fragile-refs, fs-boundary, mcp-writes, skill-edit, autonomy-ceiling).\n' >&2
  printf '  Default is OFF; you can flip it anytime in\n' >&2
  printf '  %s ([security_hooks].master_enabled).\n' "${cfg}" >&2
  printf '  Activate workflow hooks now? (y/N): ' >&2
  if ! read -r response; then response="N"; fi

  local value="false"
  case "${response}" in
    y|Y|yes|YES|Yes) value="true" ;;
    *)               value="false" ;;
  esac

  write_security_hooks_config "${cfg}" "${value}"
  info "Hook activation set: [security_hooks].master_enabled = ${value} (${cfg})"
}

# write_security_hooks_config FILE VALUE — set [security_hooks].master_enabled = VALUE in the
# durable XDG platform-config.toml, creating the file + section if absent and preserving any
# other content. bash-3.2 portable; no TOML library (the field is a flat scalar).
write_security_hooks_config() {
  local cfg="$1" value="$2"
  local dir
  dir="$(dirname "${cfg}")"
  mkdir -p "${dir}" 2>/dev/null || true
  if [ ! -f "${cfg}" ]; then
    {
      printf '# pmo-platform — platform-config.toml (operator-instance VALUES; XDG individual rung).\n'
      printf '# Written by docs/scripts/setup-workspace.sh; update.sh never overwrites this file\n'
      printf '# (Operator-instance category), so values set here survive version upgrades.\n\n'
      printf '[security_hooks]\n'
      printf 'master_enabled = %s\n' "${value}"
    } > "${cfg}"
    printf 'rm-file:%s\n' "${cfg}" >> "${ROLLBACK_OPS_FILE}"
    return 0
  fi
  if grep -qE '^[[:space:]]*\[security_hooks\][[:space:]]*$' "${cfg}" 2>/dev/null; then
    # Section present, master_enabled absent (guaranteed by the caller's early-return) —
    # insert the key immediately after the section header.
    local tmp
    tmp="$(mktemp)"
    awk -v val="${value}" '
      { print }
      /^[[:space:]]*\[security_hooks\][[:space:]]*$/ && !ins { print "master_enabled = " val; ins=1 }
    ' "${cfg}" > "${tmp}" && mv "${tmp}" "${cfg}"
  else
    { printf '\n[security_hooks]\nmaster_enabled = %s\n' "${value}"; } >> "${cfg}"
  fi
  return 0
}

# --- Section 15b: Composition-surface file install ---
# Installs files declared in core/deploy/composition-surface-manifest.sh
# with managed-section + operator-extension fences per composition-surface-spec.md §2.
# Install-if-missing semantics: never clobbers a target that already exists
# (operator additions preserved); use ./update.sh to refresh managed sections.
#
# Uses lib-composition.sh helpers: lib_compose_source_manifest to load the
# manifest, lib_compose_parse_entry + lib_compose_resolve_target to compute
# target paths, lib_compose_write to do the marker-fenced write via compose.py.
install_composition_surface_files() {
  if [ "${LIB_COMPOSITION_SOURCED}" -eq 0 ]; then
    local lib="${SOURCE_REPO}/core/deploy/lib-composition.sh"
    if [ ! -f "${lib}" ]; then
      warn "Composition library not found at ${lib}; skipping composition-surface install"
      return 0
    fi
    # shellcheck disable=SC1090
    source "${lib}"
    LIB_COMPOSITION_SOURCED=1
  fi

  # Hard-fail (not warn) on manifest-sourcing failure. A successful install
  # with zero composition-surface files would leave runtime hooks reading
  # empty/default allowlists — a security-relevant silent regression.
  if ! lib_compose_source_manifest "${SOURCE_REPO}"; then
    err "Composition-surface manifest sourcing failed; aborting install"
    err "Re-run with --dry-run to inspect; if the issue persists report it."
    exit 73
  fi
  # Caller-scope assert catches the bash-3.2 `declare -a` regression
  # in the manifest (the lib cannot detect it from its own scope).
  if ! lib_compose_assert_manifest_loaded; then
    err "COMPOSITION_SURFACE_FILES not visible after manifest sourcing"
    err "If the manifest was recently edited, ensure plain assignment (no 'declare -a')"
    exit 73
  fi

  if [ "${DRY_RUN}" -eq 0 ]; then
    mkdir -p "${WORKSPACE_ROOT}/.claude" || { err "mkdir failed: ${WORKSPACE_ROOT}/.claude"; exit 73; }
    mkdir -p "${WORKSPACE_ROOT}/pmo-instance" || { err "mkdir failed: ${WORKSPACE_ROOT}/pmo-instance"; exit 73; }
    # hub-state-tier parent for <OPERATOR_INSTANCE_HUB_STATE_PATH> templates
    # per core/deploy/composition-surface-manifest.sh hub-state tier.
    mkdir -p "${WORKSPACE_ROOT}/pmo-instance/hub-state" || { err "mkdir failed: ${WORKSPACE_ROOT}/pmo-instance/hub-state"; exit 73; }
    # operations-root-tier parent for the operations-workspace context anchor.
    # Resolved, not spelled: the operations leaf lives in lib-instance-path.sh so
    # a relocation re-points one function rather than every caller. The resolver
    # is guaranteed loaded here — lib-composition.sh sources it at its own file
    # scope, and this block is unreachable unless that source succeeded (the
    # early return above).
    local operations_root; operations_root="$(pmo_operations_path_for "${WORKSPACE_ROOT}")"
    mkdir -p "${operations_root}" || { err "mkdir failed: ${operations_root}"; exit 73; }
  fi

  local override_toml="${WORKSPACE_ROOT}/${OPERATOR_LOCAL_TOML_BASENAME}"
  local entry installed_count=0 preserved_count=0
  for entry in "${COMPOSITION_SURFACE_FILES[@]}"; do
    lib_compose_parse_entry "${entry}"
    local src="${LIB_COMPOSE_ENTRY_SRC}"
    local tier="${LIB_COMPOSE_ENTRY_TIER}"
    local tokens_flag="${LIB_COMPOSE_ENTRY_TOKENS_FLAG}"
    local dialect="${LIB_COMPOSE_ENTRY_DIALECT}"

    local source_file="${SOURCE_REPO}/${src}"
    if [ ! -f "${source_file}" ]; then
      warn "Source missing in manifest: ${src}"
      continue
    fi

    local basename; basename="$(basename "${src}")"
    local target
    if ! target=$(lib_compose_resolve_target "${basename}" "${tier}" "${WORKSPACE_ROOT}"); then
      continue
    fi
    # The resolver may strip a suffix (workspace-root tier drops `.template`), so
    # operator-facing messages name the TARGET file, not the source template.
    local target_basename; target_basename="$(basename "${target}")"

    if [ -e "${target}" ]; then
      preserved_count=$((preserved_count + 1))
      info "PRESERVED (operator-state): ${target_basename}"
      continue
    fi

    if [ "${DRY_RUN}" -eq 1 ]; then
      info "[dry-run] would install: ${target_basename} (tier=${tier}, tokens=${tokens_flag}, dialect=${dialect})"
      installed_count=$((installed_count + 1))
      continue
    fi

    if lib_compose_write "${source_file}" "${target}" "${tokens_flag}" "${OPERATOR_TOML}" "${override_toml}" "" "${dialect}" "${CANONICAL_SOURCE_ROOT}"; then
      installed_count=$((installed_count + 1))
      info "INSTALLED: ${target_basename}"
      printf 'rm-file:%s\n' "${target}" >> "${ROLLBACK_OPS_FILE}"
    else
      err "Install failed: ${target_basename}"
      exit 73
    fi
  done

  if [ "${installed_count}" -lt "${EXPECTED_SEED_FILE_COUNT_MIN}" ] \
     && [ "${preserved_count}" -lt "${EXPECTED_SEED_FILE_COUNT_MIN}" ] \
     && [ "${DRY_RUN}" -eq 0 ]; then
    warn "Only ${installed_count} composition-surface files installed (+${preserved_count} preserved); expected ≥ ${EXPECTED_SEED_FILE_COUNT_MIN}"
  fi
  info "Composition-surface install pass complete (${installed_count} installed, ${preserved_count} preserved)"
}

# --- Section 15d: people-roster scaffold (#2040) ---
# Create the operator's people-roster.yaml from the tracked de-identified template
# ONLY IF it does not already exist (create-once — NEVER clobbers a filled roster,
# which is operator PII; a clobber is IRREVERSIBLE). This is the PRIMARY seed site
# (the install.sh guard is belt-and-suspenders; update.sh preserves). It resolves
# the path via pmo_people_roster_for (keyed on WORKSPACE_ROOT so a sandboxed
# install lands inside the sandbox).
scaffold_localized_roster() {
  local lib="${SOURCE_REPO}/core/deploy/lib-instance-path.sh"
  if [ ! -f "${lib}" ]; then
    warn "Instance-path resolver not found at ${lib}; skipping roster scaffold"
    return 0
  fi
  # shellcheck source=/dev/null
  source "${lib}"
  local template="${SOURCE_REPO}/operations/templates/people-roster-template.yaml"
  if [ ! -f "${template}" ]; then
    warn "Roster template not found at ${template}; skipping roster scaffold"
    return 0
  fi
  # Resolve via the single accessor, keyed on WORKSPACE_ROOT (honors
  # PMO_PEOPLE_ROSTER / PMO_INSTANCE_PATH overrides; falls back to
  # <workspace-root>/pmo-instance/people-roster.yaml — never the $HOME
  # default — so a sandboxed --workspace-root is respected).
  local roster_file; roster_file="$(pmo_people_roster_for "${WORKSPACE_ROOT}")"
  if [ -f "${roster_file}" ]; then
    info "PRESERVED (operator-state): people-roster.yaml"
    return 0
  fi
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would scaffold roster → ${roster_file}"
    return 0
  fi
  mkdir -p "$(dirname "${roster_file}")" || { err "mkdir failed: $(dirname "${roster_file}")"; exit 73; }
  # Created at the leak-risk policy (0600).
  ( umask 077; cp "${template}" "${roster_file}" ) || { err "roster scaffold copy failed → ${roster_file}"; exit 74; }
  info "INSTALLED roster template: ${roster_file}"
  printf 'rm-file:%s\n' "${roster_file}" >> "${ROLLBACK_OPS_FILE}"
}

# --- Section 15f: leak-risk permission policy ---
# Mode 0600 on every leak-risk file and 0700 on every leak-risk folder the placement
# standard's Leak-risk register rows name at a path this install resolves, backups and the
# update path's pre-update container copies included. The population and the policy live
# in core/deploy/lib-leak-risk-modes.sh, which validate-install's check A11 reads too, so
# the setter and the check cannot disagree. Today's container itself is never chmod-ed: it
# holds working state beside the leak-risk files.
#
# NON-FATAL BY CONTRACT. The library's functions always return 0 and report a member they
# cannot set on a WARN-LEAK-RISK-MODE: line, so one immutable or foreign-owned file never
# stops the install. A mode change is not reverted by the rollback ops: the policy is the
# more protective state, and undoing it would leave the file more exposed than before.
apply_leak_risk_modes() {
  local lib="${SOURCE_REPO}/core/deploy/lib-leak-risk-modes.sh"
  if [ ! -r "${lib}" ]; then
    warn "Leak-risk permission library not found at ${lib}; leak-risk modes NOT set"
    return 0
  fi
  # shellcheck source=../../core/deploy/lib-leak-risk-modes.sh disable=SC1091
  if ! source "${lib}"; then
    warn "Leak-risk permission library at ${lib} did not load; leak-risk modes NOT set"
    return 0
  fi
  lib_leak_risk_enforce_for "${WORKSPACE_ROOT}" "${DRY_RUN}" >&2 \
    || warn "Leak-risk mode pass returned non-zero (continuing)"
  return 0
}

# --- Section 15e: operations-tier seed scaffold (#5829) ---
# Copy the tracked operations-tier orientation cards into the operator's operations
# workspace, per file, ONLY IF the target does not already exist (create-once — never
# clobbers operator data). A sibling of the roster seeder,
# scaffold_localized_roster(): tracked template in Layer 1, render in the git-ignored
# Layer 2, resolved via the single accessor and keyed on the passed WORKSPACE_ROOT so a
# sandboxed --workspace-root install lands inside its sandbox.
#
# THE SEED SET IS THE TEMPLATE TREE, WALKED — not a second list enumerated here. A list
# would be a shadow SSOT for the file set and would drift from the tree the moment a card
# was added or renamed; walking makes "add a seed" mean "add a file" and makes the two
# impossible to disagree. Ordering is forced to LC_ALL=C so the install log is stable
# across machines and a diff of two runs is readable.
#
# CALLED FROM BOTH INSTALL FLOWS, and that is load-bearing rather than merely tidy.
# create_dir_layout runs in fresh_install AND in rebootstrap, so a single call site here
# would leave every ALREADY-INSTALLED operator — the population re-bootstrap exists to
# serve, and the population this capability was built for — holding nine empty
# directories and no orientation whatsoever. The roster scaffold above is
# already dual-sited for exactly this reason; a one-site insertion "next to" it would
# have looked correct and reached only fresh clones.
#
# ORIENTATION, NEVER AUTHORITY. Each seed cites the governance that owns its folder and
# declares that the authority wins on disagreement. That matters because these cards land
# in the operator's own workspace, where a card read as authoritative becomes a shadow
# SSOT for the entity model and drifts from the governance it paraphrases.
scaffold_operations_tiers() {
  local lib="${SOURCE_REPO}/core/deploy/lib-instance-path.sh"
  if [ ! -f "${lib}" ]; then
    warn "Instance-path resolver not found at ${lib}; skipping operations-tier scaffold"
    return 0
  fi
  # shellcheck source=/dev/null
  source "${lib}"
  local tree="${SOURCE_REPO}/operations/templates/operations-tiers"
  if [ ! -d "${tree}" ]; then
    warn "Operations-tier template tree not found at ${tree}; skipping operations-tier scaffold"
    return 0
  fi

  local seeds
  seeds="$(cd "${tree}" && find . -type f -name '*.md' | sed 's|^\./||' | LC_ALL=C sort)"
  if [ -z "${seeds}" ]; then
    warn "Operations-tier template tree carries no seed cards at ${tree}; skipping"
    return 0
  fi

  # Resolved, never spelled. Unlike create_dir_layout — which runs before the resolver
  # exists and therefore MUST inline its literals — this function runs after the source
  # above, so the operations root comes from the single accessor.
  local ops_root; ops_root="$(pmo_operations_path_for "${WORKSPACE_ROOT}")"
  local rel target seeded=0 preserved=0
  while IFS= read -r rel; do
    [ -z "${rel}" ] && continue
    target="${ops_root}/${rel}"
    # Create-once. An operator who edited a seed keeps their edit on every later run;
    # an operator who deleted one does not have it silently restored underneath them.
    if [ -e "${target}" ]; then
      preserved=$((preserved + 1))
      continue
    fi
    if [ "${DRY_RUN}" -eq 1 ]; then
      info "[dry-run] would scaffold operations-tier seed → ${target}"
      seeded=$((seeded + 1))
      continue
    fi
    mkdir -p "$(dirname "${target}")" || { err "mkdir failed: $(dirname "${target}")"; exit 73; }
    cp "${tree}/${rel}" "${target}" || { err "operations-tier seed copy failed → ${target}"; exit 74; }
    printf 'rm-file:%s\n' "${target}" >> "${ROLLBACK_OPS_FILE}"
    seeded=$((seeded + 1))
  done <<EOF
${seeds}
EOF
  info "Operations-tier scaffold complete (${seeded} seeded, ${preserved} preserved)"
}

# --- Section 15g: organization-sweep home ---
# The at-rest organization sweep (core/standards/organization-crossing-sweep.md) keeps its
# accepted findings, its id key and its access journal in one install-level folder outside the
# workspace. Created once, empty and owner-only; never regenerated, because what the operator
# accepted lives in it. It needs the resolver and nothing else: no instance folder, no roster.
# Where the resolver names no home (a sandboxed config root with no XDG_STATE_HOME) there is
# nothing to create, and the sweep runs without accepted findings.
scaffold_organization_sweep_home() {
  local lib="${SOURCE_REPO}/core/deploy/lib-instance-path.sh" home config_root="${PMO_PLATFORM_CONFIG_ROOT:-}"
  if [ ! -f "${lib}" ]; then
    warn "Instance-path resolver not found at ${lib}; skipping the organization-sweep home"
    return 0
  fi
  # shellcheck source=/dev/null
  source "${lib}"
  # The resolver learns of a sandboxed config root from the environment alone, so one named by
  # --config-root is handed to it. Without this a sandboxed run would create the live home.
  if [ "${CONFIG_ROOT}" != "${HOME}/.config/pmo-platform" ]; then config_root="${CONFIG_ROOT}"; fi
  if ! home="$(PMO_PLATFORM_CONFIG_ROOT="${config_root}" pmo_install_state_path_for "${WORKSPACE_ROOT}" organization-sweep 2>/dev/null)"; then
    if [ "${DRY_RUN}" -eq 1 ]; then
      info "[dry-run] would skip the organization-sweep home: the resolver names none here"
    fi
    return 0
  fi
  if [ -d "${home}" ]; then
    info "PRESERVED (operator-state): ${home}"
    return 0
  fi
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would mkdir -p: ${home}"
    return 0
  fi
  if ! ( umask 077; mkdir -p "${home}" ); then
    warn "Could not create the organization-sweep home (continuing): ${home}"
    return 0
  fi
  printf 'rmdir-if-empty:%s\n' "${home}" >> "${ROLLBACK_OPS_FILE}"
  info "CREATED: ${home}"
}

# --- Section 16: Hook behavioral verification (CD-5 absorption) ---
verify_hooks_invokable() {
  local sample_hook="${WORKSPACE_ROOT}/.claude/hooks/block-destructive.sh"
  if [ ! -x "${sample_hook}" ]; then
    err "Hook not executable: ${sample_hook}"
    return 1
  fi
  local benign_payload
  benign_payload=$(printf '{"tool_name":"Bash","tool_input":{"command":"echo hello-from-verify"},"cwd":"%s"}' "${WORKSPACE_ROOT}")
  local exit_code=0
  printf '%s' "${benign_payload}" | "${sample_hook}" >/dev/null 2>&1 || exit_code=$?
  if [ "${exit_code}" -ne 0 ]; then
    err "Hook behavioral test failed: ${sample_hook} exited ${exit_code} on benign input"
    err "Check hook prerequisites (jq, python3) and re-run."
    return 1
  fi
  info "VERIFIED: hook behavioral test passed"
  return 0
}

# --- Section 17: Post-install verification gate (FM-3 absorption) ---
run_verification_gate() {
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] verification gate skipped (no artifacts to verify)"
    return 0
  fi
  local all_pass=true
  local target

  for target in "${WORKSPACE_ROOT}/CLAUDE.md" "${WORKSPACE_ROOT}/.claude/settings.json"; do
    if [ ! -f "${target}" ]; then
      err "Verification failed: missing ${target}"
      all_pass=false
      continue
    fi
    if grep -qE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${target}" 2>/dev/null; then
      err "Verification failed: unresolved tokens in ${target}"
      all_pass=false
    fi
  done

  if [ -f "${WORKSPACE_ROOT}/.claude/settings.json" ]; then
    if ! jq -e . "${WORKSPACE_ROOT}/.claude/settings.json" >/dev/null 2>&1; then
      err "Verification failed: settings.json not valid JSON"
      all_pass=false
    fi
  fi

  # Hooks present + executable
  local k
  json_keys "${CHECKSUMS_FILE}" | while IFS= read -r k; do
    [ -z "${k}" ] && continue
    local h="${WORKSPACE_ROOT}/.claude/hooks/${k}"
    if [ ! -x "${h}" ]; then
      err "Verification failed: hook missing or not executable: ${h}"
      printf 'fail\n' > "${SESSION_TMPDIR}/.verification_status"
    fi
  done
  if [ -f "${SESSION_TMPDIR}/.verification_status" ]; then
    all_pass=false
  fi

  # Behavioral test (CD-5)
  if ! verify_hooks_invokable; then
    all_pass=false
  fi

  if [ "${all_pass}" = "true" ]; then
    info "Verification gate: PASS"
    return 0
  else
    err "Verification gate: FAIL"
    return 1
  fi
}

# --- Section 18: State file write (FM-3 + FM-4 absorption) ---
write_state_file() {
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would write state file: ${STATE_FILE}"
    return 0
  fi
  local verification_passed_value="${1:-true}"

  local source_repo_sha=""
  if [ -d "${SOURCE_REPO}/.git" ]; then
    source_repo_sha=$(git -C "${SOURCE_REPO}" rev-parse HEAD 2>/dev/null || true)
  fi

  # Never an empty source_repo_path. When the canonical root was not resolved (the
  # source carries no composition library), record the --source-repo value as given
  # and OMIT the provenance key: a later update then treats the record as advisory
  # rather than honoring a value no resolver validated.
  local recorded_root="${CANONICAL_SOURCE_ROOT}" recorded_source="${CANONICAL_SOURCE_ROOT_SOURCE}"
  if [ -z "${recorded_root}" ]; then
    recorded_root="${SOURCE_REPO}"
    recorded_source=""
    warn "Recording source_repo_path as given (${SOURCE_REPO}): its canonical root was not resolved, so the record carries no source_repo_path_source and update.sh treats it as advisory."
  fi

  S_SCHEMA="${STATE_SCHEMA_VERSION}" \
  S_VERSION="${SCRIPT_VERSION}" \
  S_INSTALL_MODE="${INSTALL_MODE}" \
  S_VERIFICATION_PASSED="${verification_passed_value}" \
  S_SOURCE_REPO="${recorded_root}" \
  S_SOURCE_REPO_SOURCE="${recorded_source}" \
  S_SOURCE_SHA="${source_repo_sha}" \
  S_TOKENS_FILE="${TOKENS_FILE}" \
  S_CHECKSUMS_FILE="${CHECKSUMS_FILE}" \
  S_DRIFT_FILE="${DRIFT_DECISIONS_FILE}" \
  S_ARTIFACTS_FILE="${ARTIFACTS_FILE}" \
  S_DIRS_FILE="${DIRS_CREATED_FILE}" \
  S_SETTINGS_TEMPLATE_SHA="${SETTINGS_TEMPLATE_SHA}" \
  S_SETTINGS_INSTALLED_SHA="${SETTINGS_INSTALLED_SHA}" \
  S_WIRING_PAIRS="$(jq -c '.hook_wiring_pairs // empty' "${STATE_FILE}" 2>/dev/null || true)" \
  S_OUT="${STATE_FILE}" \
  python3 -c '
import json
import os
from datetime import datetime, timezone

env = os.environ

with open(env["S_TOKENS_FILE"], "r") as f:
    tokens = json.load(f)
with open(env["S_CHECKSUMS_FILE"], "r") as f:
    checksums = json.load(f)
with open(env["S_DRIFT_FILE"], "r") as f:
    drift = json.load(f)
with open(env["S_ARTIFACTS_FILE"], "r") as f:
    artifacts = json.load(f)
try:
    with open(env["S_DIRS_FILE"], "r") as f:
        dirs = [line.rstrip("\n") for line in f if line.strip()]
except FileNotFoundError:
    dirs = []

state = {
    "schema_version": env["S_SCHEMA"],
    "script_version": env["S_VERSION"],
    "setup_completed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "install_mode": env["S_INSTALL_MODE"],
    "verification_passed": (env["S_VERIFICATION_PASSED"] == "true"),
    # source_repo_path is the canonical root of the installed repository (never a
    # linked worktree); source_repo_path_source names the resolver tier that supplied
    # it, and is absent when the path was recorded as given; source_repo_sha is the
    # HEAD of the tree installed from, or empty when that tree is a linked worktree.
    "source_repo_path": env["S_SOURCE_REPO"],
    "source_repo_path_source": env.get("S_SOURCE_REPO_SOURCE", ""),
    "source_repo_sha": env["S_SOURCE_SHA"],
    "resolved_tokens": tokens,
    "hook_checksums": checksums,
    "hook_drift_decisions": drift,
    "verified_artifacts": artifacts,
    "directory_layout_created": dirs,
    # ADR-121 settings baseline. Flat, snake_case, subject-first, forming a
    # subject-prefixed pair — the convention the existing hook_checksums /
    # hook_drift_decisions and source_repo_path / source_repo_sha pairs already
    # set. settings_template_sha is the regeneration trigger; settings_installed_sha
    # is the tamper anchor (ADR-014 semantics, sidecar carrier).
    "settings_template_sha": env.get("S_SETTINGS_TEMPLATE_SHA", ""),
    "settings_installed_sha": env.get("S_SETTINGS_INSTALLED_SHA", ""),
}
if not state["source_repo_path_source"]:
    del state["source_repo_path_source"]
if env.get("S_WIRING_PAIRS"):
    state["hook_wiring_pairs"] = json.loads(env["S_WIRING_PAIRS"])

out_path = env["S_OUT"]
os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
with open(out_path, "w") as f:
    json.dump(state, f, indent=2)
    f.write("\n")
' || {
    err "State file write failed: ${STATE_FILE}"
    exit 74
  }

  if [ ! -f "${STATE_FILE}" ]; then
    err "State file write failed: ${STATE_FILE}"
    exit 74
  fi
  info "WROTE state file: ${STATE_FILE}"
}

# Surgical, field-scoped persistence of the two ADR-121 settings baselines.
#
# WHY NOT write_state_file: that function REBUILDS the whole state document from
# the per-run scratch JSON files. A refresh flow populates only three of them
# (tokens / checksums / drift, restored by read_existing_state) — verified_artifacts
# and directory_layout_created are still at their init defaults, and install_mode is
# the refresh mode. Calling it from a refresh flow would therefore overwrite a
# fully-verified artifact record with all-false and blank the recorded directory
# layout. That is why refresh_hooks_flow does not call it either.
#
# The invariant the settings baseline actually needs is "persist the two fields
# after a refresh, or the structural diff becomes the every-run path" — which this
# satisfies exactly, by updating those two keys in place and touching nothing else.
persist_settings_baseline_to_state() {
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would record settings baselines in ${STATE_FILE}"
    return 0
  fi
  if [ ! -f "${STATE_FILE}" ]; then
    warn "No state file at ${STATE_FILE}; settings baseline not recorded (next run classifies structurally)."
    return 0
  fi
  S_STATE="${STATE_FILE}" \
  S_SETTINGS_TEMPLATE_SHA="${SETTINGS_TEMPLATE_SHA}" \
  S_SETTINGS_INSTALLED_SHA="${SETTINGS_INSTALLED_SHA}" \
  python3 -c '
import json
import os

env = os.environ
path = env["S_STATE"]
with open(path, "r") as f:
    state = json.load(f)

state["settings_template_sha"] = env.get("S_SETTINGS_TEMPLATE_SHA", "")
state["settings_installed_sha"] = env.get("S_SETTINGS_INSTALLED_SHA", "")

with open(path, "w") as f:
    json.dump(state, f, indent=2)
    f.write("\n")
' || {
    warn "Could not record settings baseline in ${STATE_FILE}; next run will classify structurally."
    return 0
  }
  info "Recorded settings baselines in ${STATE_FILE}"
}

# note_hook_deployed / note_hook_declined — the two outcome ledgers the refresh flow reads.
#
# DEPLOYED means this run put the platform version on disk, or confirmed it already was:
# INSTALLED, REFRESHED, SYNC and MODE-REPAIRED. Those are exactly the hooks whose recorded
# baseline is now known-correct, and exactly the field scope of the persister below.
#
# DECLINED means this run left a control on something other than the merged version. It is
# the decline SUMMARY's population and the currency assertion's accounted-for set. A hook
# is never in both: the branches that call these are mutually exclusive by construction.
note_hook_deployed() {
  case " ${REFRESH_DEPLOYED_HOOKS} " in
    *" $1 "*) return 0 ;;
  esac
  REFRESH_DEPLOYED_HOOKS="${REFRESH_DEPLOYED_HOOKS} $1"
}
note_hook_declined() {
  case " ${REFRESH_DECLINED_NAMES} " in
    *" $1 "*) return 0 ;;
  esac
  REFRESH_DECLINED_NAMES="${REFRESH_DECLINED_NAMES} $1"
  REFRESH_DECLINED_COUNT=$((REFRESH_DECLINED_COUNT + 1))
}

# Surgical, FIELD-SCOPED persistence of the hook checksum baselines (#5251). The sibling
# persist_settings_baseline_to_state above already deserved; this is the one that never
# shipped, which is why the baseline self-latches.
#
# WHY NOT write_state_file: the same reason its sibling gives, verbatim in that header --
# that function REBUILDS the whole state document from per-run scratch, and a refresh flow
# populates only three of those files. Calling it here would overwrite a fully-verified
# artifact record with all-false and blank the recorded directory layout. That is why
# refresh_hooks_flow does not call it, and reversing that decision is not the fix.
#
# WHY FIELD-SCOPED RATHER THAN WHOLE-MAP, which is the load-bearing constraint and NOT an
# optimization. The PRESERVE branch of install_hook_with_checksum does not only warn: it
# re-anchors the in-memory baseline to the DEPLOYED bytes. Compose that with the refresh
# predicate one line above it -- which overwrites when recorded == deployed -- and a
# persister that wrote the WHOLE map would make the NEXT refresh overwrite whatever this
# one preserved. A genuine operator edit would not be protected; its destruction would be
# deferred by exactly one run, and a single-refresh test could never see it.
#
# So this writes ONLY the keys for hooks this run actually deployed. The preserve branch's
# re-anchor stays in memory, where it is harmless and where the interactive/skip path still
# legitimately records an acknowledged operator decision through write_state_file.
#
# Case 14's S-2 arm is the standing proof: it was authored against a deliberately whole-map
# persister, observed failing, and only then did this function replace it.
persist_hook_checksums_to_state() {
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would record hook checksum baselines in ${STATE_FILE}"
    return 0
  fi
  if [ ! -f "${STATE_FILE}" ]; then
    warn "No state file at ${STATE_FILE}; hook checksum baselines not recorded (the next refresh classifies from history)."
    return 0
  fi
  if [ -z "$(printf '%s' "${REFRESH_DEPLOYED_HOOKS}" | tr -d ' ')" ]; then
    info "No hook deployed this run; hook checksum baselines left untouched."
    return 0
  fi
  local persisted
  persisted=$(S_STATE="${STATE_FILE}" \
  S_CHECKSUMS_FILE="${CHECKSUMS_FILE}" \
  S_DEPLOYED="${REFRESH_DEPLOYED_HOOKS}" \
  python3 -c '
import json
import os

env = os.environ
path = env["S_STATE"]
with open(path, "r") as f:
    state = json.load(f)
with open(env["S_CHECKSUMS_FILE"], "r") as f:
    live = json.load(f)

names = [n for n in env["S_DEPLOYED"].split() if n]
recorded = state.get("hook_checksums") or {}
advanced = 0
for name in names:
    value = live.get(name)
    if not value:
        continue
    if recorded.get(name) != value:
        advanced += 1
    recorded[name] = value
state["hook_checksums"] = recorded

with open(path, "w") as f:
    json.dump(state, f, indent=2)
    f.write("\n")

print(advanced)
print(len(names))
') || {
    warn "Could not record hook checksum baselines in ${STATE_FILE}; the next refresh classifies from history."
    return 0
  }
  info "Recorded hook checksum baselines in ${STATE_FILE} ($(printf '%s\n' "${persisted}" | sed -n '2p') deployed this run; $(printf '%s\n' "${persisted}" | sed -n '1p') baseline(s) advanced)"
}

# --- Section 19: Re-bootstrap (branch b) — populate maps from existing state ---
read_existing_state() {
  if [ ! -f "${STATE_FILE}" ]; then
    return 0
  fi
  # The three map surfaces are restored to their scratch JSON files as before; the
  # two ADR-121 settings baselines are scalars, so they come back on stdout and are
  # assigned to their globals. An absent field restores to "" — which the guard
  # reads as "no baseline recorded" (S-2, classify before writing), never as
  # "unchanged". That is the correct degradation for a pre-ADR-121 state file.
  local restored
  restored=$(S_STATE="${STATE_FILE}" \
  S_TOKENS_FILE="${TOKENS_FILE}" \
  S_CHECKSUMS_FILE="${CHECKSUMS_FILE}" \
  S_DRIFT_FILE="${DRIFT_DECISIONS_FILE}" \
  python3 -c '
import json
import os

env = os.environ
with open(env["S_STATE"], "r") as f:
    state = json.load(f)

with open(env["S_TOKENS_FILE"], "w") as f:
    json.dump(state.get("resolved_tokens", {}), f, indent=2)
with open(env["S_CHECKSUMS_FILE"], "w") as f:
    json.dump(state.get("hook_checksums", {}), f, indent=2)
with open(env["S_DRIFT_FILE"], "w") as f:
    json.dump(state.get("hook_drift_decisions", {}), f, indent=2)

print(state.get("settings_template_sha", "") or "")
print(state.get("settings_installed_sha", "") or "")
') || return 1
  SETTINGS_TEMPLATE_SHA=$(printf '%s\n' "${restored}" | sed -n '1p')
  SETTINGS_INSTALLED_SHA=$(printf '%s\n' "${restored}" | sed -n '2p')
}

# --- Section 20: Guided recovery (branch c) ---
guided_recovery() {
  warn "State file present but invalid/incomplete: ${STATE_FILE}"
  warn ""
  warn "Options:"
  warn "  (R)epair  — backup state file + re-run fresh-install steps"
  warn "  (B)ackup  — rename state file to .bak.<timestamp> and run fresh-install"
  warn "  (E)xit    — exit without modification"
  warn ""

  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would prompt for recovery action; default E (exit) to avoid mutation"
    INSTALL_COMPLETE=1   # mark as 'safe' — no mutation; cleanup will skip rollback
    SUPPRESS_VALIDATE_HINT=1
    return 0
  fi

  # --non-interactive: recovery needs an operator decision an unattended run cannot
  # make. Take the documented no-mutation default (E) and exit 66 -- the code this
  # script already uses when an unattended run cannot obtain a required operator
  # input -- so a caller never reads success from a run that installed nothing.
  if [ "${NON_INTERACTIVE}" -eq 1 ]; then
    err "Non-interactive: guided recovery needs an operator decision; exiting without modification (exit 66)."
    err "  Recovery is entered when the state file's schema_version is missing or is not ${STATE_SCHEMA_VERSION} (a platform upgrade that changes the schema does this to every existing install), or when its last run did not pass verification."
    err "  Re-run without --non-interactive to choose, or move ${STATE_FILE} aside and re-run for a fresh install."
    exit 66
  fi

  local response=""
  while true; do
    printf 'Recovery action (R/B/E): ' >&2
    if ! read -r response; then
      response="E"
    fi
    case "${response}" in
      r|R|b|B)
        local ts; ts=$(date +%Y-%m-%d-%H%M%S)
        local bak="${STATE_FILE}.bak.${ts}"
        mv "${STATE_FILE}" "${bak}"
        info "Backed up state to: ${bak}"
        fresh_install
        return 0
        ;;
      e|E|"")
        info "Exiting without modification."
        INSTALL_COMPLETE=1   # mark as 'safe' — no mutation
        SUPPRESS_VALIDATE_HINT=1
        return 0
        ;;
      *)
        warn "Please answer R, B, or E."
        ;;
    esac
  done
}

# --- Section 21: Fresh-install flow (branch a) ---
fresh_install() {
  # First, before any install step: a refusal here (exit 66) needs no rollback.
  resolve_canonical_source_root
  INSTALL_MODE="fresh-install"
  info "FRESH-INSTALL flow"
  compute_active_tokens
  create_dir_layout
  resolve_all_tokens
  substitute_templates
  # Both ADR-121 baselines are recorded inside settings_install_or_guarded_rerender,
  # arm-scoped: unconditionally re-recording here would anchor the baseline to a file
  # the platform did NOT write on the guard's no-write arms (S-4 / SKIP-*).
  scaffold_settings_local
  install_hooks
  assert_resolver_self_test
  configure_hook_activation
  install_composition_surface_files
  scaffold_localized_roster
  # After the roster scaffold, so the file it creates is already a member.
  apply_leak_risk_modes
  # Call site 1 of 2. The twin is in rebootstrap() — see that call site's note.
  scaffold_operations_tiers
  scaffold_organization_sweep_home
  if run_verification_gate; then
    write_state_file "true"
    INSTALL_COMPLETE=1
  else
    write_state_file "false"
    err "Fresh install completed phases but verification gate FAILED."
    err "State file written with verification_passed=false; re-run to enter guided recovery."
    exit 1
  fi
}

# --- Section 22: Re-bootstrap flow (branch b) ---
rebootstrap() {
  # First, before any install step: a refusal here (exit 66) needs no rollback.
  resolve_canonical_source_root
  INSTALL_MODE="rebootstrapped"
  info "RE-BOOTSTRAP flow"
  read_existing_state
  compute_active_tokens
  create_dir_layout
  resolve_all_tokens
  # substitute_templates routes the settings.json write through the ADR-121 guard
  # (settings_install_or_guarded_rerender): on this flow a live managed file almost
  # always exists, so the write is a RE-RENDER and is classified — and any
  # operator-added key migrated to the overlay — before anything is overwritten.
  # Baselines are recorded there, arm-scoped to the arms that actually wrote.
  substitute_templates
  scaffold_settings_local
  # Durable pre-write snapshot (#5669), the same guarantee refresh_hooks_flow takes and for
  # the same reason: this flow is where a plain re-run over a HEALTHY workspace lands, so a
  # live bundle almost always exists here and install_hooks is about to overwrite it. Taken
  # BEFORE the first byte, so an untrapped kill inside the hooks-copied / library-absent
  # window stays recoverable after SESSION_TMPDIR is gone. fresh_install deliberately takes
  # no snapshot -- it runs only when there is no existing bundle to capture.
  capture_durable_hook_snapshot
  install_hooks
  assert_resolver_self_test
  configure_hook_activation
  install_composition_surface_files
  scaffold_localized_roster
  # The re-bootstrap flow is the one an existing operator takes, so this is the call site
  # that reaches files an older install left at the process umask.
  apply_leak_risk_modes
  # Call site 2 of 2, and the one that actually matters. create_dir_layout runs on THIS
  # flow too, so omitting this line would give every already-installed operator the nine
  # tier directories and none of their orientation cards — empty folders with no
  # explanation, which is the failure this capability exists to prevent. Re-bootstrap is
  # the flow an existing operator takes; fresh-install alone reaches new clones only.
  scaffold_operations_tiers
  scaffold_organization_sweep_home
  if run_verification_gate; then
    write_state_file "true"
    INSTALL_COMPLETE=1
  else
    write_state_file "false"
    err "Re-bootstrap completed phases but verification gate FAILED."
    exit 1
  fi
}

# --- Section 22a2: Hook shared-library closure post-condition ---
# The whole partial-refresh hazard reduces to ONE checkable predicate: every shared library
# a DEPLOYED hook loads at startup is present in the deployed hooks/lib/. A mixed hook state
# — some entrypoints refreshed, some not — is harmless provided that holds, because each hook
# either carries a canary and finds its library, or predates the canary and never looks.
#
# DERIVED, not enumerated. The required set is read out of the deployed hooks themselves:
# `${HOOK_DIR}/lib/<name>` is the single reference form every entrypoint uses. An enumerated
# list is exactly what let command-position.awk ship with no assertion anywhere — the
# co-deploy list, the refresh regression test and the install validator each enumerate per
# named file, so a newly-added primitive is invisible to all three at once. Deriving the set
# from the consumers means a library added in a later release is covered the day its first
# consumer ships, with no list to remember to update.
#
# Called BEFORE INSTALL_COMPLETE=1 so a failure leaves the EXIT trap armed: the refresh is
# rolled back to the pre-write bundle rather than left half-applied.
assert_hook_lib_closure() {
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] hook-library closure not asserted (nothing was deployed)"
    return 0
  fi
  local hooks_dir="${WORKSPACE_ROOT}/.claude/hooks"
  local required="" missing="" present=0 name
  required=$(grep -ho 'HOOK_DIR}/lib/[A-Za-z0-9._-]*' "${hooks_dir}"/*.sh 2>/dev/null \
             | sed 's|^.*/lib/||' | sort -u) || true

  # Assert the INSTRUMENT ran before reading its result. Every deployed entrypoint
  # references at least lib/dep-resolve.sh, so an empty derived set never means "no
  # dependencies" — it means the scan matched nothing and this check is measuring nothing.
  # Reporting a green post-condition off a silent zero is how the gap it closes shipped.
  if [ -z "${required}" ]; then
    err "Hook-library closure: derived ZERO required libraries from ${hooks_dir}/*.sh"
    err "  A healthy bundle always references lib/dep-resolve.sh, so this is a FAILED PROBE,"
    err "  not a clean result. Refusing to report a post-condition that was never tested."
    exit 74
  fi

  # Names are charset-constrained by the grep pattern above (no whitespace, no glob
  # metacharacters), so word-splitting the derived set is safe and bash 3.2-portable.
  for name in ${required}; do
    if [ -r "${hooks_dir}/lib/${name}" ]; then
      present=$((present + 1))
    else
      missing="${missing} ${name}"
    fi
  done

  if [ -n "${missing}" ]; then
    err "Hook-library closure FAILED — deployed hooks load libraries that are not present:"
    err "  missing:${missing}"
    err "  Each of those is read at hook startup and the reader fails CLOSED without it."
    err "  Refusing to complete the refresh; rolling back to the pre-refresh bundle."
    exit 74
  fi
  info "Hook-library closure: PASS (${present} required librar(y/ies) present under ${hooks_dir}/lib/)"
}

# --- Section 22a3: Organization resolver self-test post-condition ---
# The closure above derives its set from the `${HOOK_DIR}/lib/<name>` references in the
# deployed hooks, so it sees the resolver but not what the resolver loads: compose-portfolio.py
# and _frontmatter.py, imported from its own directory, and the schema beside it that its
# ownership-table arm reads. Running the DEPLOYED resolver's own --self-test exercises all
# three where the filing guard calls it.
#
# A missing deployed resolver FAILS, never skips. The guard would then refuse every private
# filing as resolver-unavailable at two or more organizations, and a post-condition that
# passes over nothing measured is a failed probe read as a clean result.
#
# Every flow calls it before its success mark (fresh install, re-bootstrap, refresh-hooks), so
# a failure exits 74 with INSTALL_COMPLETE=0 and the EXIT trap rolls the run back, as the
# closure assertion does.
assert_resolver_self_test() {
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] organization resolver self-test not run (nothing was deployed)"
    return 0
  fi
  local lib_dir="${WORKSPACE_ROOT}/.claude/hooks/lib"
  local out rc=0
  if [ ! -r "${lib_dir}/resolve-path-organization.py" ]; then
    err "Organization resolver self-test: no deployed resolver at ${lib_dir}/"
    err "  The filing guard calls it at a private destination when two or more organizations"
    err "  exist, so its absence is a failure, not a skip. Refusing to complete; rolling back."
    exit 74
  fi
  out="$(python3 "${lib_dir}/resolve-path-organization.py" --self-test 2>&1)" || rc=$?
  if [ "${rc}" -ne 0 ]; then
    err "Organization resolver self-test FAILED (exit ${rc}) in ${lib_dir}/:"
    err "  ${out//$'\n'/; }"
    err "  The resolver, compose-portfolio.py, _frontmatter.py and entity-field-schemas.md are"
    err "  co-deployed side by side; a FAIL names the arm that could not pass there."
    err "  Refusing to complete; rolling back."
    exit 74
  fi
  info "Organization resolver self-test: PASS (${out})"
}

# --- Section 22b: Refresh-hooks flow (#3430) ---
# Re-deploy ONLY the security-hook bundle into an EXISTING workspace: the hook scripts
# (via install_hook_with_checksum in checksum-aware REFRESH mode — unedited platform hooks
# are updated, operator edits preserved), the co-shipped primitives (path-leak-patterns.sh,
# positional-issueref.awk, command-position.awk), lib/dep-resolve.sh, and the .version
# snapshot. It reuses
# install_hooks so the co-deploy list stays single-sourced (the drift trap that hid the
# awk in GHSA-g9g6 does not get a third copy). It does NOT scaffold dirs, resolve tokens,
# substitute templates, or redeploy skills. The hook-tier allowlists are composition-surface
# files refreshed by update.sh's regenerate_managed_sections, not here. This is the path
# update.sh delegates to so a hook/helper security fix reaches an already-installed workspace.

# assert_hook_bundle_current — the post-refresh WHOLE-BUNDLE currency post-condition.
#
# The closure assertion above answers "can every deployed hook load what it references?".
# This answers the different question the defect actually turns on: "is every deployed hook
# the MERGED version?". A run can satisfy closure completely while leaving a security control
# on superseded bytes -- that is the reported failure, and "the script reached the end" is not
# an answer to it.
#
# A DECLINED hook is a LEGITIMATE mismatch. A preserved operator edit differs from source by
# definition, so an assertion that reddened on it would make every preserve a failure and this
# post-condition would have to be removed within one release. The declined set is therefore
# ACCOUNTED FOR and reported, not ignored: the count is printed on every run, so a reader can
# tell "nothing was left behind" from "one thing was, and here it is".
#
# The population is the SOURCE hook set, not the deployed directory. A deployed-only file has
# no source counterpart to be current with, and install_hook_with_checksum never processed it.
assert_hook_bundle_current() {
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would assert whole-bundle currency against ${SOURCE_REPO}/core/hooks/"
    return 0
  fi
  local hooks_dir="${WORKSPACE_ROOT}/.claude/hooks"
  local source_hook basename target compared=0 accounted=0 stale=""
  local src_sha tgt_sha

  for source_hook in "${SOURCE_REPO}/core/hooks/"*.sh; do
    [ -f "${source_hook}" ] || continue
    basename=$(basename "${source_hook}")
    target="${hooks_dir}/${basename}"
    [ -f "${target}" ] || { stale="${stale} ${basename}(absent)"; continue; }
    compared=$((compared + 1))
    src_sha=$(shasum -a 256 "${source_hook}" | awk '{print $1}')
    tgt_sha=$(shasum -a 256 "${target}" | awk '{print $1}')
    [ "${src_sha}" = "${tgt_sha}" ] && continue
    case " ${REFRESH_DECLINED_NAMES} " in
      *" ${basename} "*) accounted=$((accounted + 1)); continue ;;
    esac
    stale="${stale} ${basename}"
  done

  # A zero population is a FAILED PROBE, not a clean result -- the same doctrine
  # assert_hook_lib_closure applies to its own derived set. Reporting "every hook matches
  # source" over nothing measured is how this post-condition would rot silently.
  if [ "${compared}" -eq 0 ]; then
    err "Hook-bundle currency: compared ZERO hooks against ${SOURCE_REPO}/core/hooks/"
    err "  A healthy bundle always has hooks to compare, so this is a FAILED PROBE, not a"
    err "  clean result. Refusing to report a post-condition that was never tested."
    exit 74
  fi

  if [ -n "${stale}" ]; then
    err "Hook-bundle currency FAILED — deployed hook(s) are not the merged version and were not declined:"
    err "  ${stale}"
    err "  Each of those is enforcing superseded bytes while this run reports success, which is"
    err "  the exact silence this assertion exists to remove."
    exit 74
  fi
  info "Hook-bundle currency: PASS (${compared} hook(s) compared; ${accounted} accounted for by a recorded decline)"
}

# reconcile_hooks_flow — the RECOVERY entry point (#5251 AC-5).
#
# Deliberately a thin wrapper rather than a parallel flow: it sets the force flag and reuses
# refresh_hooks_flow whole, so the durable snapshot, the co-deploy list, the closure
# post-condition, the currency post-condition and the persister are single-sourced. A second
# copy of that sequence is the drift trap this file has already been bitten by twice.
reconcile_hooks_flow() {
  RECONCILE_HOOKS_FORCE=1
  REFRESH_HOOKS=1
  refresh_hooks_flow "reconcile-hooks"
}

refresh_hooks_flow() {
  INSTALL_MODE="${1:-refresh-hooks}"
  if [ "${RECONCILE_HOOKS_FORCE}" -eq 1 ]; then
    info "RECONCILE-HOOKS flow — force the security-hook bundle back to source"
  else
    info "REFRESH-HOOKS flow — re-deploy the security-hook bundle only"
  fi
  if [ ! -d "${WORKSPACE_ROOT}/.claude/hooks" ]; then
    err "No deployed hooks at ${WORKSPACE_ROOT}/.claude/hooks — run a full setup-workspace.sh first."
    exit 1
  fi
  # Durable pre-refresh snapshot (#5662). Taken BEFORE the first byte is written, and it
  # outlives this process, so the two shapes SESSION_TMPDIR structurally cannot cover become
  # recoverable: an untrapped kill inside the hooks-copied / library-absent window, and a
  # rollback wanted after this refresh has already SUCCEEDED and cleanup() has discarded the
  # in-run backups. Hard-fails if it cannot be taken -- see Section 14c.
  capture_durable_hook_snapshot
  # Load the recorded hook_checksums baseline so REFRESH mode can distinguish an unedited
  # platform hook (safe to update) from an operator edit (preserve). Best-effort: a missing
  # or unreadable state leaves the baseline empty, which REFRESH mode treats as "no baseline
  # -> apply the platform version" (the security-priority default).
  read_existing_state || warn "Could not read existing state; refreshing all hooks from source."
  install_hooks
  # Advance the recorded baseline for what this run deployed (#5251). Without this the
  # baseline is written only by a FULL installer run while the bundle is advanced by the
  # update path, so the two diverge on any maintained instance and every later refresh
  # misclassifies a platform-updated hook as an operator edit.
  persist_hook_checksums_to_state
  # The verification gate fresh_install and rebootstrap both run does not reach this flow
  # (it asserts tokens, settings.json and dir scaffolding this flow deliberately skips), so
  # until now the ONE flow that upgrades an already-installed workspace was the one flow with
  # no post-condition of any kind. This is the narrow post-condition that actually matters
  # for the hook bundle, and it runs BEFORE the success mark below.
  assert_hook_lib_closure
  # Its sibling: closure asks whether every deployed hook can LOAD what it references;
  # currency asks whether every deployed hook IS the merged version. Both abort before the
  # success mark, so a failure rolls back rather than shipping a half-current bundle.
  assert_hook_bundle_current
  # The resolver's imports and its schema are invisible to the closure set; its own
  # --self-test, run where it was deployed, is the post-condition that reaches them.
  assert_resolver_self_test
  # Mark success so the EXIT-trap cleanup does NOT roll back the refreshed bundle. If
  # install_hooks or either post-condition aborts, this is not reached and the pre-write
  # bytes are restored, as intended.
  INSTALL_COMPLETE=1

  # THE DECLINE SIGNAL (#5251 AC-3), and the two limbs are INDEPENDENT on purpose.
  #
  # The summary line is machine-readable and carries the names; a caller that logs stdout and
  # drops the status still sees it. The exit status carries no names but survives a caller
  # that discards output. The reported defect is that NEITHER existed: the decline was an
  # inline warning inside a run that exited 0, so both the operator and update.sh read success
  # over a security control left on superseded bytes.
  #
  # SITED AFTER INSTALL_COMPLETE=1, which is what makes a non-zero exit safe here. cleanup()
  # tests INSTALL_COMPLETE FIRST and returns before any exit-code case, so this status cannot
  # roll back the hooks that DID refresh -- the bundle is coherent, and saying so is the point.
  #
  # RETURNED, NOT EXITED, and accumulated in a counter rather than returned from
  # install_hook_with_checksum: `set -Eeuo pipefail` is in force and that function is called
  # bare from install_hooks, so a non-zero return there would abort the whole run mid-bundle.
  #
  # NO DRY-RUN EXEMPTION, and the asymmetry with assert_hooks_executable in update.sh is
  # deliberate. That gate exempts a preview because a real run REPAIRS the condition, so
  # reporting it would name a blocker that will not exist. A decline is the opposite: a real
  # run declines identically. A preview that hid it would be the silence this release removes.
  if [ "${REFRESH_DECLINED_COUNT}" -gt 0 ]; then
    warn "DECLINED: ${REFRESH_DECLINED_COUNT} hook(s) not updated (${REFRESH_DECLINED_NAMES# }) — see the PRESERVED lines above for each one's classification and remedy"
    return 75
  fi
  return 0
}

# --- Section 22b-1: List durable hook-bundle snapshots (#5662) ---
# The operator-facing read side of the store: a restore is only usable if the generations
# are discoverable without knowing the naming scheme.
list_hook_snapshots_flow() {
  local root gens gen count
  root="$(hook_backup_root)"
  gens=$(ls -1 "${root}" 2>/dev/null | grep -E '^[0-9]{8}T[0-9]{6}Z-[0-9]+$' | sort) || true
  if [ -z "${gens}" ]; then
    info "No durable hook-bundle snapshots under ${root}/"
    INSTALL_COMPLETE=1
    return 0
  fi
  printf 'Durable hook-bundle snapshots (retention %s, newest last):\n' "${HOOK_BACKUP_RETAIN}" >&2
  for gen in ${gens}; do
    count=$(awk -F'\t' '$1=="file_count"{print $2}' "${root}/${gen}/meta.tsv" 2>/dev/null)
    printf '  %s  (%s file(s))\n' "${gen}" "${count:-unknown}" >&2
  done
  printf 'Restore the newest with:  %s --restore-hooks\n' "$0" >&2
  printf 'Restore a specific one:   %s --restore-hooks <generation>\n' "$0" >&2
  INSTALL_COMPLETE=1
}

# --- Section 22b-2: Restore-hooks flow (#5662) ---
# Put the hook bundle back to a durable generation captured by Section 14c. This is the
# mechanism the deploy path provides in place of a manually-taken, one-off release snapshot.
#
# TREATMENT OF RELEASE-ADDED FILES -- DECIDED, NOT INHERITED (#5662 AC-3).
# The previously documented restore used `cp -R`, which is additive: a file the release
# introduced survives the restore. This flow REMOVES files that are not in the restored
# generation's manifest, and reports how many. The reasoning:
#
#   1. A rollback exists to return the bundle to a KNOWN state. `cp -R` yields "the old state
#      UNION whatever the release added" -- a configuration that has never been shipped, never
#      been tested, and matches no manifest. That is a merge, not a restore, and its result
#      cannot be verified against anything.
#   2. assert_hook_lib_closure derives its required set FROM THE DEPLOYED HOOKS. A leftover
#      library is invisible to it by construction, so under `cp -R` leftovers accumulate
#      silently across refresh/rollback cycles and no platform check can ever see them.
#   3. The leftover was measured INERT for one specific delta (the pre-release hooks reference
#      command-position.awk 0 times, the release hooks 7/6/5/3). That is a property of that
#      delta, not of the procedure. The inverse delta is the live hazard: a release that
#      REMOVES a hook or a library, rolled back with `cp -R`, leaves the removed file in place,
#      and a later partial refresh can read bytes from a release that was rolled back.
#
# The removal is bounded: it is confined to the hook-bundle tree, driven by the manifest of
# the generation being restored (never by a diff against the source repo), and every removed
# path is logged by name. Operator state inside the bundle -- .mode above all -- is IN the
# snapshot, so it is restored, not removed. One consequence is documented rather than
# special-cased: a .mode changed AFTER the snapshot was taken reverts to its snapshot value,
# because "restore to the pre-refresh bundle" means exactly that. Carving out exceptions
# would forfeit the N/N manifest verification that makes the restore checkable at all.
restore_hooks_flow() {
  INSTALL_MODE="restore-hooks"
  local root gen gen_dir dst
  root="$(hook_backup_root)"
  dst="${WORKSPACE_ROOT}/.claude/hooks"

  if [ -n "${RESTORE_GENERATION}" ]; then
    gen="${RESTORE_GENERATION}"
  else
    gen="$(hook_backup_latest_gen)"
  fi
  if [ -z "${gen}" ]; then
    err "No durable hook-bundle snapshot found under ${root}/"
    err "  Nothing to restore. A snapshot is captured automatically by --refresh-hooks."
    exit 66
  fi
  gen_dir="${root}/${gen}"
  if [ ! -f "${gen_dir}/${HOOK_BACKUP_MANIFEST_NAME}" ]; then
    err "Durable snapshot ${gen} has no ${HOOK_BACKUP_MANIFEST_NAME}; refusing to restore from it."
    exit 66
  fi
  if [ ! -d "${dst}" ]; then
    err "No deployed hook bundle at ${dst} -- run a full setup-workspace.sh first."
    exit 66
  fi

  # WORKSPACE BINDING. A generation records the workspace it was taken from, and a restore
  # into a DIFFERENT workspace is refused. Measured (#5662): without this, a restore pointed
  # at a config root holding another workspace's generations happily laid that bundle down
  # and reported "27/27 verified identical" -- the verification is self-consistent, so it
  # cannot notice that the whole snapshot belongs to somewhere else. A restore that can
  # silently import a foreign bundle onto a security surface is worse than no restore.
  local gen_ws
  gen_ws=$(awk -F'\t' '$1=="workspace_root"{print $2}' "${gen_dir}/meta.tsv" 2>/dev/null)
  if [ -n "${gen_ws}" ] && [ "${gen_ws}" != "${WORKSPACE_ROOT}" ]; then
    err "Durable snapshot ${gen} was captured from a DIFFERENT workspace:"
    err "  snapshot workspace: ${gen_ws}"
    err "  this workspace:     ${WORKSPACE_ROOT}"
    err "  Refusing to restore a foreign hook bundle onto this workspace."
    exit 66
  fi

  info "RESTORE-HOOKS flow -- generation ${gen}"
  if [ "${DRY_RUN}" -eq 1 ]; then
    info "[dry-run] would restore ${dst} from ${gen_dir}/bundle and remove non-manifest files"
    INSTALL_COMPLETE=1
    return 0
  fi

  # The restore is itself a write to the one surface git cannot restore, so it gets the same
  # treatment every other write here gets: a durable copy first. This is what makes a BAD
  # restore recoverable, and it is why capture runs before the first byte is replaced.
  capture_durable_hook_snapshot

  local result
  result=$(python3 - "${gen_dir}/bundle" "${gen_dir}/${HOOK_BACKUP_MANIFEST_NAME}" "${dst}" <<'PY'
import hashlib, os, shutil, sys
bundle, manifest, dst = sys.argv[1], sys.argv[2], sys.argv[3]

entries = []
with open(manifest) as f:
    for line in f:
        line = line.rstrip("\n")
        if not line:
            continue
        # Three fields, split on TAB only: a path may legitimately contain spaces, and
        # whitespace-splitting here is how a manifest reader silently drops rows.
        parts = line.split("\t")
        if len(parts) != 3:
            sys.stderr.write("manifest row is not 3 fields: %r\n" % line)
            sys.exit(3)
        entries.append(tuple(parts))

if not entries:
    sys.stderr.write("manifest is empty\n")
    sys.exit(3)

want = set(rel for _, _, rel in entries)

restored = 0
for sha, mode, rel in entries:
    src_p = os.path.join(bundle, rel)
    dst_p = os.path.join(dst, rel)
    parent = os.path.dirname(dst_p)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    shutil.copyfile(src_p, dst_p)
    os.chmod(dst_p, int(mode, 8))
    restored += 1

# AC-3: remove what the manifest does not carry. Confined to the bundle tree, enumerated
# from the live tree, and every removal is named on stderr so the operator sees it.
removed = 0
removed_names = []
for dirpath, dirnames, filenames in os.walk(dst):
    dirnames.sort()
    for fn in sorted(filenames):
        p = os.path.join(dirpath, fn)
        rel = os.path.relpath(p, dst)
        if rel not in want:
            os.remove(p)
            removed += 1
            removed_names.append(rel)
for rel in removed_names:
    sys.stderr.write("removed (not in restored generation): %s\n" % rel)

# Verify by RECOMPUTING, not by shasum -c (this manifest is 3-field and would misparse).
verified = 0
mismatch = []
for sha, mode, rel in entries:
    p = os.path.join(dst, rel)
    if not os.path.isfile(p):
        mismatch.append(rel)
        continue
    with open(p, "rb") as fh:
        if hashlib.sha256(fh.read()).hexdigest() == sha:
            verified += 1
        else:
            mismatch.append(rel)
for rel in mismatch:
    sys.stderr.write("VERIFY MISMATCH: %s\n" % rel)

print("restored=%d removed=%d verified=%d total=%d" % (restored, removed, verified, len(entries)))
PY
  ) || { err "restore failed while replaying generation ${gen}"; exit 74; }

  # Parse the counts and assert N/N before claiming success. A restore that reports itself
  # green without comparing bytes is the class of defect this whole section exists to close.
  local n_restored n_removed n_verified n_total
  n_restored=$(printf '%s' "${result}" | sed -n 's/.*restored=\([0-9]*\).*/\1/p')
  n_removed=$(printf '%s' "${result}" | sed -n 's/.*removed=\([0-9]*\).*/\1/p')
  n_verified=$(printf '%s' "${result}" | sed -n 's/.*verified=\([0-9]*\).*/\1/p')
  n_total=$(printf '%s' "${result}" | sed -n 's/.*total=\([0-9]*\).*/\1/p')

  if [ -z "${n_total}" ] || [ "${n_total}" -eq 0 ] 2>/dev/null; then
    err "Restore: generation ${gen} manifested ZERO files -- FAILED PROBE, not a clean restore."
    exit 74
  fi
  if [ "${n_verified}" != "${n_total}" ]; then
    err "RESTORE INCOMPLETE: ${n_verified}/${n_total} files match generation ${gen}"
    err "  The bundle is NOT at a known state. A snapshot of the pre-restore bundle was taken"
    err "  first (see the DURABLE SNAPSHOT line above); investigate before running hooks."
    exit 74
  fi

  info "RESTORED: ${n_restored} file(s) from generation ${gen}; ${n_verified}/${n_total} verified identical"
  info "REMOVED (not in restored generation): ${n_removed} file(s)"
  INSTALL_COMPLETE=1
}

# TWIN COPY — byte-identical in docs/scripts/setup-workspace.sh and
# docs/scripts/validate-install.sh. Edit both or neither; the arm
# [one-rule-in-both-scripts] in core/deploy/tests/test_validate_install.sh compares them.
#
# "This PreToolUse entry is the platform's": a bare command, no arguments, to a script
# whose name the platform knows, in this workspace's hooks folder, or in the hooks folder
# of a workspace that moved. An entry counts as moved when the disk shows that its workspace
# folder is not there: the folder that held it is there and can be searched, and is not
# /Volumes. A workspace that is there, or that is only out of reach, has not moved. A
# workspace on a drive that is not connected can look moved.
# This is what the install check GRADES. The step takes out less: see merge() in
# setup-workspace.sh.
# No apostrophe inside the string.
# BEGIN TWIN: platform_hook_rule
PLATFORM_HOOK_RULE='
import json, os

HOOKS = "/.claude/hooks"
SHELL = set("\x22\x24\x27\x5c\x60")  # quote marks, dollar, backslash, backtick

def pre_list(data):
    hooks = data.get("hooks") if isinstance(data, dict) else 0
    hooks = {} if hooks is None else hooks
    pre = hooks.get("PreToolUse") if isinstance(hooks, dict) else 0
    pre = [] if pre is None else pre
    if not isinstance(pre, list) or not all(
            isinstance(g, dict) and isinstance(g.get("hooks") or [], list) for g in pre):
        raise ValueError("hooks.PreToolUse is not a list of matcher groups")
    return pre

def entries(pre):
    return [(g.get("matcher"), h) for g in pre for h in g.get("hooks") or []]

def known_names(repo, state):
    known = set()
    try:
        with open(os.path.join(repo, "core/settings.json.template")) as f:
            known |= {os.path.basename(h["command"]) for _, h in entries(pre_list(json.load(f)))}
    except Exception:
        pass
    try:
        known |= {n for n in os.listdir(os.path.join(repo, "core/hooks")) if n.endswith(".sh")}
    except OSError:
        pass
    try:
        with open(state) as f:
            known |= set(json.load(f)["hook_checksums"])
    except Exception:
        pass
    return known

def runnable(path):
    return os.path.isfile(path) and os.access(path, os.X_OK)

def dead(command):
    # Nothing at this absolute path can run: neither the whole text nor its first word.
    # A path that somebody quoted for the shell cannot be judged, so it is not dead.
    return (os.path.isabs(command) and not SHELL & set(command)
            and not runnable(command) and not runnable(command.split()[0]))

def place(h, ws):
    # Where a bare command into a .claude/hooks folder points: "here", "moved" or
    # "elsewhere". None for every other entry.
    c = h.get("command") if isinstance(h, dict) else None
    if not isinstance(c, str) or h.get("type") != "command" or h.get("args"):
        return None
    folder = os.path.dirname(c)
    if not folder.endswith(HOOKS):
        return None
    here = ws + HOOKS
    if folder == here:
        return "here"
    if os.path.isdir(folder):
        return "here" if os.path.isdir(here) and os.path.samefile(folder, here) else "elsewhere"
    old = folder[:-len(HOOKS)]
    held_by = os.path.dirname(old)
    gone = (not os.path.lexists(old) and os.path.isdir(held_by)
            and os.access(held_by, os.X_OK) and held_by != "/Volumes")
    return "moved" if gone and dead(c) else "elsewhere"

def is_platform(h, known, ws):
    return place(h, ws) in ("here", "moved") and os.path.basename(h["command"]) in known
'
# END TWIN: platform_hook_rule

# --- Section 22c: Re-home the PreToolUse hook wiring to user scope (#4436) ---
# THE ENFORCEMENT POINT FOR THE SPAWNED-SESSION PATH.
#
# The workspace-project settings file (<workspace-root>/.claude/settings.json) is the
# only surface that declares the hook wiring, and Claude Code loads it only when the
# session's project root resolves to the workspace root. A session rooted in the repo,
# in a worktree, or in any repo subdirectory has NO settings file with a hooks key on
# its resolution path, and a subagent it spawns inherits whatever that session loaded --
# which is nothing. Merging the PreToolUse object into the USER-scope surface puts the
# wiring on every session's resolution path regardless of project root.
#
# SCOPE: the PreToolUse object and nothing else from the template.
#   Installing the template wholesale would additionally register a Stop hook
#   (core/hooks/session-retro-trigger.sh) the harness invokes at EVERY assistant-turn
#   boundary, plus a SessionStart addition -- neither of which the operator opted into
#   by asking for a hook-wiring security fix. ADR-087 ships the Stop hook inert, but
#   inertness there is INSTANCE STATE (it depends on [session_retro] being absent from
#   operator.toml), not a property of this change. A fix whose blast radius depends on
#   a config key it never mentions is not bounded, so this refuses it. Measured delta
#   of the PreToolUse-only scoping: ONE additional script (block-scope-segregation.sh,
#   security class) and ZERO new events.
#
# AUTHORITY: core/settings.json.template, NOT the deployed workspace copy. The two have
#   drifted -- update.sh advances the hook SCRIPTS but nothing refreshes the wiring that
#   NAMES them, because settings.json is not a registered composition surface (tracked
#   separately as #4915; this function deliberately does not fix that). Re-homing the
#   deployed copy would perpetuate a stale wiring.
#
# WHY THIS IS ITS OWN MODE AND NOT PART OF ANY OTHER FLOW -- three independent reasons:
#   1. It writes OUTSIDE the workspace root. Every other flow honors the sandbox
#      invariant that a run with --workspace-root <sandbox> touches only that sandbox;
#      an automatic user-scope write would break it for every install and every test.
#   2. It turns enforcement ON for sessions that previously had none. The DEPLOYED
#      allowlist can be stale against exactly the paths release tooling runs even
#      when the in-repo source is complete, because deploy.sh --deploy never sources
#      the composition-surface manifest and so cannot refresh an allowlist -- it
#      exits 0 reporting nothing to deploy and leaves the stale file as it was
#      (#4447, open; refresh with update.sh --surfaces-only, not deploy.sh).
#      So this must be ordered AFTER allowlist reconciliation -- an ordering only
#      an operator can honor.
#   3. It is an operator-executed precondition: merging the repository change must not,
#      by itself, alter live enforcement state. (This previously cited a bare "AI-004".
#      Action-item ids are release-scoped and reused -- AI-001 appears in seven plans --
#      so an unqualified id resolves to several unrelated items, and this one matched
#      none of them. Cite such ids as "<release> AI-NNN" or not at all.)
#
# Idempotent, backup-first, and reversible: restore the copy the run names. To take only the
# platform's hooks out, run it with --dry-run and delete the entries under this workspace's
# hooks folder that it does not name as kept. Never the whole key: the operator's own hooks
# can be in it, and an entry of theirs can point into that folder too.
rehome_pretooluse_wiring() {
  local template="${SOURCE_REPO}/core/settings.json.template"
  local target="${USER_SETTINGS}"

  if [ ! -r "${template}" ]; then
    err "settings template not found at ${template}"
    exit 66
  fi

  info "Re-homing PreToolUse hook wiring"
  info "  source: ${template} (PreToolUse object only)"
  info "  target: ${target}"

  local mode="apply" copy=""
  if [ "${DRY_RUN}" -eq 1 ]; then mode="plan"; fi

  copy="$(python3 -c "${PLATFORM_HOOK_RULE}"'
import re, shutil, sys, tempfile, time

mode, target_path, ws, repo, state = sys.argv[1:6]
tag = "[dry-run] " if mode == "plan" else ""

def say(text, level="INFO"):
    sys.stderr.write("{}: {}{}\n".format(level, tag, text))

def stop(text):
    say(text, "FATAL")
    sys.exit(1)

def pair(matcher, h):
    return (matcher or "", os.path.basename(h["command"]))

def show(matcher, h):
    # A command, an address without its query, or the type. Never headers or a prompt.
    h = h if isinstance(h, dict) else {}
    what = h.get("command") or str(h.get("url") or "").split("?")[0]
    what = what or "{} hook".format(h.get("type") or "unreadable")
    return "[{}] {}".format(matcher or "*", " ".join(str(what).split())[:200])

def why(h, known, ws):
    where = place(h, ws)
    if where == "here" and is_platform(h, known, ws):
        return ("a platform script under a matcher the template does not have; "
                "delete it if you did not add it")
    if where and dead(h["command"]):
        return "nothing at that path can run; delete it if you moved that workspace"
    return "not a platform hook of this workspace"

def merge(have, want, saved, ws):
    # Take out an entry only when its matcher and script are a pair the template has, or
    # one an earlier run of this step wrote here. The saved list speaks for this workspace
    # only. Anything else stays: a bare difference cannot tell an entry the platform
    # dropped from one the operator added (ADR-121).
    template = {pair(m, h) for m, h in entries(want)}
    ours = {"here": template | saved, "moved": template}
    keep, gone, added = [], [], entries(want)
    for g in have:
        m, hooks, rest = g.get("matcher"), g.get("hooks") or [], []
        for h in hooks:
            pairs = ours.get(place(h, ws))
            if not pairs or pair(m, h) not in pairs:
                rest.append(h)
            elif (m, h) in added:
                added.remove((m, h))
            else:
                gone.append((m, h))
        if len(rest) == len(hooks):
            keep.append(g)
        elif rest:
            keep.append({**g, "hooks": rest})
    return want + keep, entries(keep), gone, added

def text(data):
    return (json.dumps(data, indent=2) + "\n").encode("utf-8")

def put(path, data, like):
    # Into an owner-only file beside the real one, then renamed: a run that is cut off
    # leaves the old file or the new one, never half of one. A link stays a link.
    path = os.path.realpath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".pmo-tmp-", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        if os.path.exists(like):
            shutil.copymode(like, tmp)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise

with open(os.path.join(repo, "core/settings.json.template")) as f:
    raw = f.read().replace("[CLAUDE_WORKSPACE_ROOT]", ws)
want = pre_list(json.loads(raw))
if not want:
    stop("template has no hooks.PreToolUse object")
# An unresolved command path is a wired hook that can never run.
unresolved = sorted(set(re.findall(r"\[(?:OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]", json.dumps(want))))
if unresolved:
    stop("unresolved token(s) in PreToolUse object: " + ", ".join(unresolved))

# Read and judge the target before anything is copied or written, so a damaged file
# never becomes a copy.
existed, body = os.path.exists(target_path), b""
try:
    if existed:
        with open(target_path, "rb") as f:
            body = f.read()
    target = json.loads(body.decode("utf-8")) if body.strip() else {}
    have = pre_list(target)
except (OSError, ValueError) as e:
    stop("existing {} cannot be used: {}. Nothing was written.".format(target_path, e))

record, saved = None, set()
try:
    with open(state) as f:
        record = json.load(f)
    saved = {(m, n) for m, n in record.get("hook_wiring_pairs") or []}
except Exception:
    pass
if not isinstance(record, dict):
    record = None
    say("the install record {} cannot be read. An entry the platform no longer has cannot be "
        "told from one of your own, so it is kept, and this run cannot save its list of "
        "platform entries".format(state), "WARN")

known = known_names(repo, state)
merged, kept, gone, added = merge(have, want, saved, ws)
for m, h in kept:
    say("kept, {}: {}".format(why(h, known, ws), show(m, h)))
for m, h in gone:
    say("platform entry removed or reset to the template: " + show(m, h))
hooks = dict(target.get("hooks") or {}, PreToolUse=merged)
# The entries decide, not their order: hooks run in parallel, so order has no effect.
changed = bool(added or gone)
say("platform entries: {} in {} matcher group(s); {} added, {} removed or reset; {} other hook(s) kept".format(
    len(entries(want)), len(want), len(added), len(gone), len(kept)))
say("preserved top-level keys: {}".format(", ".join(sorted(k for k in target if k != "hooks")) or "(none)"))
say("preserved hook events: {}".format(", ".join(sorted(k for k in hooks if k != "PreToolUse")) or "(none)"))

if changed and mode == "apply":
    copy = target_path + ".pmo-bak"
    if os.path.lexists(copy):
        # The first copy is never overwritten, and no later one is either.
        copy += time.strftime("-%Y%m%dT%H%M%SZ-", time.gmtime()) + str(os.getpid())
    try:
        if existed:
            put(copy, body, target_path)
            say("Backed up existing settings to " + copy)
        put(target_path, text(dict(target, hooks=hooks)), target_path)
    except OSError as e:
        stop("could not write: {}. The settings file was not changed.".format(e))
    if existed:
        print(copy)

# After the settings file, never before it: a list saved for a write that then failed would
# cost a dropped entry its proof. One key in an existing record, and never a new record: one
# without a schema version would send the next install into guided recovery.
pairs = sorted(list(p) for p in {pair(m, h) for m, h in entries(want)})
if mode == "apply" and record is not None and record.get("hook_wiring_pairs") != pairs:
    try:
        put(state, text(dict(record, hook_wiring_pairs=pairs)), state)
        say("saved the list of platform entries in " + state)
    except OSError as e:
        say("could not save the list of platform entries: {}. A later run keeps and names an "
            "entry the platform has dropped".format(e), "WARN")
say("result: " + ("unchanged (idempotent re-run)" if not changed else
                  "would be updated" if mode == "plan" else "updated"))
' "${mode}" "${target}" "${WORKSPACE_ROOT}" "${SOURCE_REPO}" "${STATE_FILE}")" || {
    err "PreToolUse re-home failed: ${template} → ${target}"
    exit 74
  }
  if [ "${mode}" = "plan" ]; then return 0; fi

  # Verify rather than assert: every wired command must exist and be executable, or the
  # wiring is a claimed control that cannot fire (the #4449 partial-install class, which
  # becomes load-bearing the moment this wiring goes live).
  local unresolvable
  unresolvable="$(python3 -c "${PLATFORM_HOOK_RULE}"'
import sys
path, ws, repo, state = sys.argv[1:5]
with open(path) as f:
    pre = pre_list(json.load(f))
known = known_names(repo, state)
ours = {h["command"] for _, h in entries(pre) if is_platform(h, known, ws)}
print("\n".join(sorted(c for c in ours if not runnable(c))))
' "${target}" "${WORKSPACE_ROOT}" "${SOURCE_REPO}" "${STATE_FILE}")"
  if [ -n "${unresolvable}" ]; then
    warn "Re-homed wiring references command(s) that do not exist or are not executable:"
    printf '%s\n' "${unresolvable}" | while IFS= read -r line; do
      [ -n "${line}" ] && warn "  ${line}"
    done
    warn "Run setup-workspace.sh --refresh-hooks first; a wired hook that cannot execute is a silent enforcement hole."
  else
    info "VERIFIED: every re-homed command exists and is executable"
  fi

  info ""
  info "Enforcement is now live for sessions rooted anywhere under ${WORKSPACE_ROOT}."
  info "Sessions outside that root remain uncovered (core/hooks/lib/scope-guard.sh, layer 3)."
  if [ -n "${copy}" ]; then
    info "To undo this run: put ${copy} back over ${target}. That also takes back any later change to that file."
  fi
  info "To take the platform hooks out: run this command with --dry-run, then delete from hooks.PreToolUse in ${target} the entries under ${WORKSPACE_ROOT}/.claude/hooks/ that it does not name as kept. Compare the matcher too."
  info "Do not delete the whole PreToolUse key: your own hooks can be in it."
}

rehome_hook_wiring_flow() {
  INSTALL_MODE="rehome-hook-wiring"
  info "REHOME-HOOK-WIRING flow — merge the PreToolUse object into the user-scope settings file, and save the list of its entries in the install record"
  if [ ! -d "${WORKSPACE_ROOT}/.claude/hooks" ]; then
    err "No deployed hooks at ${WORKSPACE_ROOT}/.claude/hooks — run a full setup-workspace.sh first."
    exit 1
  fi
  rehome_pretooluse_wiring
  SUPPRESS_VALIDATE_HINT=1
  INSTALL_COMPLETE=1
}

# --- Section 22c-bis: Reconcile-config flow (#5739) ---
# Converge an EXISTING operator.toml on the declared schema. The narrow-scope
# sibling of --refresh-settings / --refresh-hooks: it creates no directories,
# installs no hooks, deploys no skills and writes no state file. It reads the live
# file, computes what the declaration says should be there and is not, and calls
# the generator — which already preserves operator values through ovd() and
# operator-added sections through the passthrough loop.
#
# THE SAFETY INVARIANT, stated once: the reconciler is ADDITIVE-ONLY. It never
# removes a key, and never rewrites a NON-EMPTY value the operator set. (The
# non-empty qualifier is load-bearing and was corrected at Collective Review:
# ovd() treats "" as unset, so a deliberately-blanked value does take the
# declared default. That is existing generator semantics, stated honestly rather
# than papered over by an absolute the mechanism does not guarantee.)
#
# Exit codes: 0 reconciled or already in sync · 66 a required key carries no
# default and could not be resolved without prompting · 1 hard error.
operator_toml_delta() {
  # Emits a human-readable report on stdout. Exit: 0 in sync · 3 missing, all
  # defaulted · 4 missing incl. a required-undefaulted key · 5 live schema_version
  # NEWER than this clone's · 6 live OLDER (breaking change; guided recovery).
  S_SCHEMA_FILE="$(operator_schema_file)" \
  S_LIVE="${OPERATOR_TOML}" \
  python3 -c '
import json, os, re, sys

try:
    with open(os.environ["S_SCHEMA_FILE"], "r") as f:
        schema = json.load(f)
except (IOError, OSError, ValueError) as e:
    sys.stderr.write("FATAL: cannot read schema declaration: {}\n".format(e))
    sys.exit(1)

live_path = os.environ["S_LIVE"]
live = {}
section = None
try:
    with open(live_path, "r") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("[") and s.endswith("]"):
                section = s[1:-1].strip()
                continue
            if "=" in s and section is not None:
                k, _, v = s.partition("=")
                live[(section, k.strip())] = v.strip()
except (IOError, OSError) as e:
    sys.stderr.write("FATAL: cannot read {}: {}\n".format(live_path, e))
    sys.exit(1)

if not live:
    sys.stderr.write("FATAL: {} parsed to ZERO keys; refusing to treat that as "
                     "\"nothing missing\".\n".format(live_path))
    sys.exit(1)

declared_version = schema["declaration_version"]
raw_live_version = live.get(("meta", "schema_version"), "").strip().strip("\"")
try:
    live_version = int(raw_live_version)
except ValueError:
    live_version = None

if live_version is not None and live_version > declared_version:
    print("Config schema_version {} is NEWER than this clone declares ({}).".format(
        live_version, declared_version))
    print("This config was written by a newer platform. Update the clone rather than")
    print("reconciling backwards; refusing to touch it.")
    sys.exit(5)
if live_version is not None and live_version < declared_version:
    print("Config schema_version {} is OLDER than this clone declares ({}) — a".format(
        live_version, declared_version))
    print("BREAKING schema change shipped. Additive reconcile is not sufficient;")
    print("routing to guided recovery.")
    sys.exit(6)

missing = []
for sec in schema["sections"]:
    sd = sec.get("delivery", "delivered")
    if sd != "delivered":
        continue
    for k in sec["keys"]:
        if k.get("delivery", sd) != "delivered":
            continue
        if (sec["name"], k["key"]) in live:
            continue
        missing.append((sec["name"], k["key"], k.get("since", "?"),
                        "default" in k, bool(k.get("required", False))))

denom = sum(1 for sec in schema["sections"]
            if sec.get("delivery", "delivered") == "delivered"
            for k in sec["keys"]
            if k.get("delivery", sec.get("delivery", "delivered")) == "delivered")
print("DENOM: {} delivered key(s) declared; {} present in {}".format(
    denom, denom - len(missing), live_path))

if not missing:
    print("operator.toml is in sync with the declared schema.")
    sys.exit(0)

undefaulted_required = [m for m in missing if not m[3] and m[4]]
for (s, k, since, has_def, req) in missing:
    print("  MISSING [{}].{}  (declared since v{}){}".format(
        s, k, since,
        "" if has_def else "  <- NO DEFAULT" + (", REQUIRED" if req else "")))
sys.exit(4 if undefaulted_required else 3)
'
}

reconcile_config_flow() {
  INSTALL_MODE="reconcile-config"
  info "RECONCILE-CONFIG flow — converge operator.toml on the declared schema"

  if [ ! -f "${OPERATOR_TOML}" ]; then
    err "No operator.toml at ${OPERATOR_TOML} — nothing to reconcile."
    err "Run a full setup-workspace.sh first."
    exit 1
  fi

  # Populate the token map from the LIVE file before anything writes. Non-
  # interactive by construction — read_operator_toml parses and never prompts.
  #
  # THIS CALL IS LOAD-BEARING AND ITS ABSENCE IS SILENT. Every `source: token`
  # key renders from the token map; with an empty map they all render EMPTY, so
  # a reconcile would blank the operator's identity and paths while reporting
  # success. That is precisely the v4.15 cowork_install_path blanking defect
  # class this card exists to close. It is not hypothetical: the first cut of
  # this flow omitted this line and Suite RC's RC-4 arm caught it.
  read_operator_toml

  local report rc
  report=$(operator_toml_delta) && rc=0 || rc=$?
  printf '%s\n' "${report}"

  case "${rc}" in
    0)
      INSTALL_COMPLETE=1
      return 0
      ;;
    3)
      info "Backfilling missing keys from their declared defaults (operator-set values preserved)."
      ;;
    4)
      # A delivered key carries NO default and is REQUIRED. Interactive: prompt.
      # Non-interactive: never invent a value, never hang — name the keys and take
      # the reserved exit code. This is the population that is EMPTY today: every
      # delivered key carries a default, so this branch is defined and unreachable
      # until a future field lands that genuinely needs an operator answer.
      if [ "${NON_INTERACTIVE}" -eq 1 ] || [ ! -t 0 ]; then
        warn "A required key carries no default and cannot be resolved without prompting."
        warn "Non-interactive run: leaving the key(s) ABSENT rather than inventing a value."
        warn "Set them in ${OPERATOR_TOML} and re-run, or run interactively to be prompted."
        exit 66
      fi
      reconcile_prompt_missing || {
        warn "Reconcile incomplete — one or more required keys were declined and remain absent."
        exit 66
      }
      ;;
    5)
      err "Refusing to reconcile: this config was written by a NEWER platform than this clone."
      err "Update the clone (git pull) and re-run."
      exit 1
      ;;
    6)
      err "A breaking schema change shipped; additive reconcile is not sufficient."
      err "Re-run setup-workspace.sh for guided recovery."
      exit 1
      ;;
    *)
      err "operator.toml delta computation failed (exit ${rc})."
      exit 1
      ;;
  esac

  write_operator_toml
  INSTALL_COMPLETE=1
  info "Reconcile complete."
  # Re-report so the operator sees the post-state, not just the pre-state. A
  # non-zero here after a write is a real failure to converge, not noise.
  local after_rc
  operator_toml_delta >/dev/null && after_rc=0 || after_rc=$?
  if [ "${after_rc}" -ne 0 ]; then
    warn "operator.toml did not fully converge (delta exit ${after_rc}); see the report above."
  fi
  return 0
}

# Prompt for every delivered key that carries no declared default. Generic: it
# reads the key list from the declaration, so a future undefaulted field needs no
# code here. Answers are handed to the generator via S_ANSWERS; a declined answer
# leaves the key absent.
reconcile_prompt_missing() {
  # Defensive and currently a no-op: the only caller exits 66 under --non-interactive
  # before calling this. Local so the census (P-10) can verify the guard in place.
  if [ "${NON_INTERACTIVE}" -eq 1 ]; then return 1; fi
  local pending
  pending=$(
    S_SCHEMA_FILE="$(operator_schema_file)" \
    S_LIVE="${OPERATOR_TOML}" \
    python3 -c '
import json, os, sys
with open(os.environ["S_SCHEMA_FILE"], "r") as f:
    schema = json.load(f)
live = set(); section = None
with open(os.environ["S_LIVE"], "r") as f:
    for line in f:
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("[") and s.endswith("]"):
            section = s[1:-1].strip(); continue
        if "=" in s and section is not None:
            live.add((section, s.partition("=")[0].strip()))
for sec in schema["sections"]:
    sd = sec.get("delivery", "delivered")
    if sd != "delivered":
        continue
    for k in sec["keys"]:
        if k.get("delivery", sd) != "delivered":
            continue
        if (sec["name"], k["key"]) in live or "default" in k:
            continue
        print("{}.{}\t{}".format(sec["name"], k["key"], k.get("description", "")))
'
  )
  [ -z "${pending}" ] && return 0

  local answers="{}" line field desc value all_answered=1
  while IFS=$'\t' read -r field desc; do
    [ -z "${field}" ] && continue
    printf '%s\n' "${desc}" >&2
    printf '  %s (leave blank to skip): ' "${field}" >&2
    IFS= read -r value || value=""
    if [ -z "${value}" ]; then
      all_answered=0
      continue
    fi
    answers=$(S_ANS="${answers}" S_K="${field}" S_V="${value}" python3 -c '
import json, os, sys
a = json.loads(os.environ["S_ANS"])
a[os.environ["S_K"]] = os.environ["S_V"]
sys.stdout.write(json.dumps(a))
')
  done <<<"${pending}"

  RECONCILE_ANSWERS="${answers}"
  [ "${all_answered}" -eq 1 ]
}

# --- Section 22d: Refresh-settings flow (ADR-121) ---
# Re-render ONLY the managed .claude/settings.json into an EXISTING workspace,
# under the baseline-anchored guard. The key-granular sibling of --refresh-hooks:
# that flow delivers the hook SCRIPTS, this one delivers the REGISTRATIONS that
# make them fire. It does NOT scaffold dirs, install hooks, or redeploy skills.
#
# It DOES call write_state_file, which refresh_hooks_flow does not — and that
# omission is exactly why the hook checksum baseline is frozen at the last full
# setup on a live install. Repeating it here would freeze the settings baseline
# permanently and make the structural diff the every-run path, so the call is a
# hard requirement of this flow rather than a nicety (Stage-5 trap T-2).
refresh_settings_flow() {
  INSTALL_MODE="refresh-settings"
  info "REFRESH-SETTINGS flow — re-render the managed settings.json only"
  if [ ! -f "${WORKSPACE_ROOT}/.claude/settings.json" ]; then
    err "No deployed settings.json at ${WORKSPACE_ROOT}/.claude/settings.json — run a full setup-workspace.sh first."
    exit 1
  fi

  # Restore the recorded token map + both settings baselines. Best-effort: a
  # missing or unreadable state leaves the baselines empty, which the guard treats
  # as S-2 (classify structurally before writing) — the conservative default.
  read_existing_state || warn "Could not read existing state; classifying settings.json structurally."

  compute_active_tokens
  # If the state carried no token map (a pre-state install, or a state written
  # before tokens resolved), fall back to reading operator.toml directly. This is
  # non-interactive by construction — read_operator_toml parses the file and never
  # prompts — so an unattended update never blocks here. If BOTH are empty the
  # substituter's own unresolved-token gate fires loudly, which is the correct
  # outcome: better a named failure than a settings.json carrying raw tokens.
  local token_count
  token_count=$(json_keys "${TOKENS_FILE}" | grep -c . || true)
  if [ "${token_count}" -eq 0 ]; then
    info "No token map in state; reading operator.toml directly for the re-render."
    read_operator_toml
  fi

  # Part (a) before part (b): the overlay must exist as a migration destination
  # before the guard can migrate anything into it.
  scaffold_settings_local
  settings_guard_and_regen
  # Mark success as soon as the guard returns. The guard installs only
  # already-verified bytes and never leaves a partial write, so from here the
  # EXIT-trap rollback has nothing legitimate to undo — and must not be allowed to
  # remove a settings.json this flow just refreshed.
  INSTALL_COMPLETE=1

  # Persist the (possibly updated) baselines. Skipped only when the guard wrote
  # nothing at all, so an aborted S-4 never records a baseline it did not create.
  case "${SETTINGS_GUARD_STATE}" in
    S-1|S-2|S-3|S-5)
      persist_settings_baseline_to_state
      ;;
    *)
      info "Settings guard wrote nothing (${SETTINGS_GUARD_STATE:-none}); state file left unchanged."
      ;;
  esac
}

# --- Section 23: Init-only-state flow (FM-4 absorption) ---
# Empirically verifies each artifact rather than asserting completion.
init_only_state_flow() {
  # First: this flow writes the state file, so it records the canonical root too.
  resolve_canonical_source_root
  INSTALL_MODE="init-only-state"
  info "INIT-ONLY-STATE flow"
  compute_active_tokens

  # Templates: present + no unresolved tokens?
  local target templates_ok=true
  for target in "${WORKSPACE_ROOT}/CLAUDE.md" "${WORKSPACE_ROOT}/.claude/settings.json"; do
    if [ ! -f "${target}" ]; then
      templates_ok=false
      continue
    fi
    if grep -qE '\[(OPERATOR|CLAUDE|COWORK)_[A-Z_]+\]' "${target}" 2>/dev/null; then
      templates_ok=false
    fi
  done
  if [ "${templates_ok}" = "true" ]; then
    json_set_bool "${ARTIFACTS_FILE}" "templates_substituted" "true"
  fi

  # Tokens: operator.toml present?
  read_operator_toml
  local tokens_count
  tokens_count=$(json_keys "${TOKENS_FILE}" | grep -c . || true)
  if [ "${tokens_count}" -gt 0 ]; then
    json_set_bool "${ARTIFACTS_FILE}" "tokens_resolved" "true"
  fi

  # Hooks: every source hook has matching workspace target with matching SHA
  local source_hook bn target source_sha target_sha mismatches=0
  for source_hook in "${SOURCE_REPO}/core/hooks/"*.sh; do
    [ -f "${source_hook}" ] || continue
    bn=$(basename "${source_hook}")
    target="${WORKSPACE_ROOT}/.claude/hooks/${bn}"
    if [ ! -x "${target}" ]; then
      mismatches=$((mismatches + 1))
      continue
    fi
    source_sha=$(shasum -a 256 "${source_hook}" | awk '{print $1}')
    target_sha=$(shasum -a 256 "${target}" | awk '{print $1}')
    json_set "${CHECKSUMS_FILE}" "${bn}" "${target_sha}"
    if [ "${source_sha}" != "${target_sha}" ]; then
      mismatches=$((mismatches + 1))
    fi
  done
  if [ "${mismatches}" -eq 0 ]; then
    json_set_bool "${ARTIFACTS_FILE}" "hooks_installed" "true"
  else
    warn "${mismatches} hook(s) missing or drifted from source"
  fi

  # Directories
  local all_dirs=true d
  for d in "${WORKSPACE_ROOT}/.claude" "${WORKSPACE_ROOT}/.claude/hooks" \
           "${WORKSPACE_ROOT}/projects" "${WORKSPACE_ROOT}/knowledge" \
           "${WORKSPACE_ROOT}/pmo-instance"; do
    [ -d "${d}" ] || all_dirs=false
  done
  if [ "${all_dirs}" = "true" ]; then
    json_set_bool "${ARTIFACTS_FILE}" "directories_created" "true"
  fi

  # Behavioral test (only if hooks_installed flag is true)
  local hooks_installed
  hooks_installed=$(json_get "${ARTIFACTS_FILE}" "hooks_installed")
  if [ "${hooks_installed}" = "true" ]; then
    if ! verify_hooks_invokable; then
      json_set_bool "${ARTIFACTS_FILE}" "hooks_installed" "false"
    fi
  fi

  # Determine verification_passed for state file: only true if ALL artifacts true
  local any_false=false k v
  for k in templates_substituted hooks_installed tokens_resolved directories_created; do
    v=$(json_get "${ARTIFACTS_FILE}" "${k}")
    [ "${v}" != "true" ] && any_false=true
  done

  if [ "${any_false}" = "false" ]; then
    write_state_file "true"
    INSTALL_COMPLETE=1
    info "Init-only-state complete. All artifacts empirically verified."
  else
    write_state_file "false"
    err "Some artifacts not verified. Run without --init-only-state for a fresh install."
    exit 1
  fi
}

# --- Section 24: Cleanup + rollback (FM-1 absorption — EXIT trap pattern) ---
cleanup() {
  local exit_code=$?

  if [ "${INSTALL_COMPLETE}" -eq 1 ]; then
    if [ "${DRY_RUN}" -eq 0 ] && [ "${exit_code}" -eq 0 ] && [ "${SUPPRESS_VALIDATE_HINT}" -eq 0 ]; then
      emit_validate_install_command
    fi
    cleanup_session_tmpdir
    return "${exit_code}"
  fi

  # No-mutation exit codes — no rollback needed
  case "${exit_code}" in
    64|66|69|78)
      cleanup_session_tmpdir
      return "${exit_code}"
      ;;
  esac

  if [ "${DRY_RUN}" -eq 1 ]; then
    cleanup_session_tmpdir
    return "${exit_code}"
  fi

  if [ ! -f "${ROLLBACK_OPS_FILE:-/dev/null}" ]; then
    cleanup_session_tmpdir
    return "${exit_code}"
  fi

  warn "Rolling back partial state (INSTALL_COMPLETE=0, exit_code=${exit_code})"
  # Reverse the rollback ops
  local op kind target backup
  while IFS= read -r op; do
    [ -z "${op}" ] && continue
    kind="${op%%:*}"
    target="${op#*:}"
    case "${kind}" in
      rmdir-if-empty)
        if [ -d "${target}" ] && [ -z "$(ls -A "${target}" 2>/dev/null)" ]; then
          rmdir "${target}" 2>/dev/null && info "rolled back (rmdir): ${target}" || true
        fi
        ;;
      rm-file)
        if [ -f "${target}" ]; then
          rm "${target}" 2>/dev/null && info "rolled back (rm): ${target}" || true
        fi
        ;;
      restore-file)
        # Undo an OVERWRITE by putting the pre-write bytes back. A failure here is
        # reported loudly rather than swallowed: unlike a failed `rm-file` (which leaves
        # an extra file), a failed restore leaves a deployed hook or shared library in its
        # half-refreshed state, which is the fail-closed condition itself.
        backup=$(prewrite_backup_path "${target}")
        if [ -f "${backup}" ]; then
          if cp "${backup}" "${target}" 2>/dev/null; then
            info "rolled back (restore): ${target}"
          else
            err "ROLLBACK INCOMPLETE: could not restore ${target} from its pre-write backup"
          fi
        else
          err "ROLLBACK INCOMPLETE: no pre-write backup found for ${target}"
        fi
        ;;
    esac
  done < <(tail -r "${ROLLBACK_OPS_FILE}")

  cleanup_session_tmpdir
  return "${exit_code}"
}

# --- Section 25: validate-install.sh invocation hint ---
emit_validate_install_command() {
  printf '\n' >&2
  printf '======================================================================\n' >&2
  printf 'Workspace setup complete.\n' >&2
  printf '\n' >&2
  if [ -x "${SOURCE_REPO}/docs/scripts/validate-install.sh" ]; then
    printf 'Recommended next step (validate install):\n' >&2
    printf '  %s/docs/scripts/validate-install.sh\n' "${SOURCE_REPO}" >&2
  else
    printf 'Next step: run validate-install.sh once the script ships.\n' >&2
    printf '  (validate-install.sh not yet present at %s/docs/scripts/)\n' "${SOURCE_REPO}" >&2
  fi
  printf '======================================================================\n' >&2
}

# --- Section 26: Main entry ---
main() {
  trap cleanup EXIT
  trap 'err "Interrupted by signal"; exit 130' INT TERM

  check_platform
  parse_argv "$@"
  check_prereqs
  check_source_repo

  init_session_tmpdir

  if [ "${INIT_ONLY_STATE}" -eq 1 ]; then
    init_only_state_flow
    return 0
  fi

  if [ "${REHOME_HOOK_WIRING}" -eq 1 ]; then
    rehome_hook_wiring_flow
    return 0
  fi

  if [ "${LIST_HOOK_SNAPSHOTS}" -eq 1 ]; then
    list_hook_snapshots_flow
    return 0
  fi

  if [ "${RESTORE_HOOKS}" -eq 1 ]; then
    restore_hooks_flow
    return 0
  fi

  # PROPAGATE, do not hardcode. These two flows are the only ones that can complete
  # successfully AND still have something to report -- a declined hook leaves the bundle
  # coherent but a control superseded. A hardcoded `return 0` here would discard exactly the
  # status the decline signal exists to deliver, which is how the failure stayed silent.
  # The `|| rc=$?` form is required rather than stylistic: `set -e` is in force, and a bare
  # call would abort before the status could be read back.
  if [ "${RECONCILE_HOOKS}" -eq 1 ]; then
    local reconcile_rc=0
    reconcile_hooks_flow || reconcile_rc=$?
    return "${reconcile_rc}"
  fi

  if [ "${REFRESH_HOOKS}" -eq 1 ]; then
    local refresh_rc=0
    refresh_hooks_flow || refresh_rc=$?
    return "${refresh_rc}"
  fi

  if [ "${REFRESH_SETTINGS}" -eq 1 ]; then
    refresh_settings_flow
    return 0
  fi

  if [ "${RECONCILE_CONFIG}" -eq 1 ]; then
    reconcile_config_flow
    return 0
  fi

  local route
  route=$(detect_state_and_route)
  case "${route}" in
    fresh)
      fresh_install
      ;;
    rebootstrap)
      rebootstrap
      ;;
    recovery)
      guided_recovery
      ;;
    *)
      err "Unknown routing decision: ${route}"
      exit 1
      ;;
  esac

  return 0
}

main "$@"
