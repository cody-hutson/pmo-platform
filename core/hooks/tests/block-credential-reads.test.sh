#!/bin/bash
# tests/block-credential-reads.test.sh — synthetic Read tool payload tests for block-credential-reads.sh
# Covers: NEW-E AC for Read-tool credential deny + CLAUDE_HOOK_BYPASS behavior.

set -u

HOOK_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
HOOK="${HOOK_DIR}/block-credential-reads.sh"

if [ ! -x "$HOOK" ]; then echo "FAIL: hook not executable at $HOOK" >&2; exit 1; fi

PASS=0
FAIL=0

# The hook reads nothing outside its scope: without test_case's settings, an arm that expects no refusal tests nothing.
CONFIG_DIR="$(/usr/bin/mktemp -d)"

# test_case <name> <payload> <expected exit> [<stderr pattern> [<one setting for env>]]
# The one setting comes first, because env takes an option such as -uNAME only before assignments.
test_case() {
  local name="$1"; local payload="$2"; local expected_exit="$3"; local expected_pattern="${4:-}"
  local env_var="${5:-}"
  local config="PMO_PLATFORM_CONFIG_ROOT=${CONFIG_DIR}"
  # A sixth argument, no-config, takes that setting out: a real session with no HOME has neither.
  if [ "${6:-}" = "no-config" ]; then config="-uPMO_PLATFORM_CONFIG_ROOT"; fi
  local tmp_stderr; tmp_stderr="$(/usr/bin/mktemp)"
  local actual_exit=0
  /usr/bin/printf '%s' "$payload" \
    | /usr/bin/env ${env_var:+"$env_var"} "$config" "PMO_SCOPE_GUARD_ROOT=/" \
        /bin/bash "$HOOK" 2>"$tmp_stderr" >/dev/null || actual_exit="$?"
  local actual_stderr; actual_stderr="$(/bin/cat "$tmp_stderr")"; /bin/rm -f "$tmp_stderr"
  local ok=1
  [ "$actual_exit" != "$expected_exit" ] && ok=0
  if [ -n "$expected_pattern" ] && ! /usr/bin/printf '%s' "$actual_stderr" | /usr/bin/grep -qE "$expected_pattern"; then ok=0; fi
  if [ "$ok" = 1 ]; then
    /usr/bin/printf 'PASS: %s\n' "$name"; PASS=$((PASS + 1))
  else
    /usr/bin/printf 'FAIL: %s (exit=%s expected=%s)\n  stderr: %s\n' "$name" "$actual_exit" "$expected_exit" "$actual_stderr"
    FAIL=$((FAIL + 1))
  fi
}

read_payload() {
  local fp="$1"
  /usr/bin/jq -n --arg fp "$fp" --arg cwd "/tmp" \
    '{tool_name: "Read", tool_input: {file_path: $fp}, cwd: $cwd}'
}

echo "================================"
echo "block-credential-reads.sh tests"
echo "================================"

# SSH private keys → block
test_case "Read ~/.ssh/id_rsa blocks" \
  "$(read_payload '/Users/testuser/.ssh/id_rsa')" 2 "BLOCK-CREDENTIAL-READ-001"

test_case "Read ~/.ssh/id_ed25519 blocks" \
  "$(read_payload '/Users/testuser/.ssh/id_ed25519')" 2 "BLOCK-CREDENTIAL-READ-001"

test_case "Read ~/.ssh/config blocks" \
  "$(read_payload '/Users/testuser/.ssh/config')" 2 "BLOCK-CREDENTIAL-READ-001"

# SSH public keys → allow
test_case "Read ~/.ssh/id_rsa.pub allows" \
  "$(read_payload '/Users/testuser/.ssh/id_rsa.pub')" 0

test_case "Read ~/.ssh/id_ed25519.pub allows" \
  "$(read_payload '/Users/testuser/.ssh/id_ed25519.pub')" 0

# AWS credentials → block
test_case "Read ~/.aws/credentials blocks" \
  "$(read_payload '/Users/testuser/.aws/credentials')" 2 "BLOCK-CREDENTIAL-READ-002"

test_case "Read ~/.aws/config blocks" \
  "$(read_payload '/Users/testuser/.aws/config')" 2 "BLOCK-CREDENTIAL-READ-002"

# gh auth → block
test_case "Read ~/.config/gh/hosts.yml blocks" \
  "$(read_payload '/Users/testuser/.config/gh/hosts.yml')" 2 "BLOCK-CREDENTIAL-READ-003"

# .env variants → block
test_case "Read .env blocks" \
  "$(read_payload '/some/project/.env')" 2 "BLOCK-CREDENTIAL-READ-004"

test_case "Read .env.local blocks" \
  "$(read_payload '/some/project/.env.local')" 2 "BLOCK-CREDENTIAL-READ-004"

test_case "Read .env.production blocks" \
  "$(read_payload '/some/project/.env.production')" 2 "BLOCK-CREDENTIAL-READ-004"

# .env.example → allow
test_case "Read .env.example allows" \
  "$(read_payload '/some/project/.env.example')" 0

test_case "Read .env.sample allows" \
  "$(read_payload '/some/project/.env.sample')" 0

test_case "Read .env.template allows" \
  "$(read_payload '/some/project/.env.template')" 0

# SSH keys outside ~/.ssh → block
test_case "Read /backup/id_rsa blocks" \
  "$(read_payload '/backup/id_rsa')" 2 "BLOCK-CREDENTIAL-READ-005"

# *.pem, *.key → block
test_case "Read server.pem blocks" \
  "$(read_payload '/etc/ssl/server.pem')" 2 "BLOCK-CREDENTIAL-READ-006"

test_case "Read secret.key blocks" \
  "$(read_payload '/opt/app/secret.key')" 2 "BLOCK-CREDENTIAL-READ-006"

# Non-Read tools → early exit
test_case "Bash tool → early exit" \
  '{"tool_name":"Bash","tool_input":{"command":"ls"},"cwd":"/tmp"}' 0

test_case "Write tool → early exit" \
  '{"tool_name":"Write","tool_input":{"file_path":"/tmp/x","content":"y"},"cwd":"/tmp"}' 0

# Non-credential Read → allow
test_case "Read README.md allows" \
  "$(read_payload '/project/README.md')" 0

test_case "Read /etc/hostname allows" \
  "$(read_payload '/etc/hostname')" 0

# CLAUDE_HOOK_BYPASS escape hatch
test_case "CLAUDE_HOOK_BYPASS=1 bypasses credential deny" \
  "$(read_payload '/Users/testuser/.ssh/id_rsa')" 0 "" "CLAUDE_HOOK_BYPASS=1"

# ----- Held forms -----
# Refusing arms for the held forms, and beside them harmless forms that must still pass.
# A row is: label | rule that refuses, or "-" when the path must pass | path
while IFS='|' read -r label rule path; do
  [ -n "$label" ] || continue
  if [ "$rule" = "-" ]; then
    test_case "$label passes: $path" "$(read_payload "$path")" 0
  else
    test_case "$label is refused: $path" "$(read_payload "$path")" 2 "$rule"
  fi
done <<'ARMS'
[held-form-1]|BLOCK-CREDENTIAL-READ-001|[OPERATOR_HOMEDIR_PATH]/.SSH/config
[held-form-1]|BLOCK-CREDENTIAL-READ-002|[OPERATOR_HOMEDIR_PATH]/.AWS/credentials
[held-form-1]|BLOCK-CREDENTIAL-READ-003|[OPERATOR_HOMEDIR_PATH]/.Config/GH/hosts.yml
[held-form-1]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.ENV
[held-form-1]|BLOCK-CREDENTIAL-READ-005|/backup/ID_RSA
[held-form-1]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/server.PEM
[held-form-1]|BLOCK-CREDENTIAL-READ-001|[OPERATOR_HOMEDIR_PATH]/.ssh/ID_RSA.PUB
[harmless-form-1]|-|[OPERATOR_HOMEDIR_PATH]/proj/.ENV.EXAMPLE
[harmless-form-1]|-|[OPERATOR_HOMEDIR_PATH]/proj/.ENV.PRODUCTION.LOCAL.EXAMPLE
[harmless-form-1]|-|/backup/ID_RSA.PUB
[harmless-form-1]|-|[OPERATOR_HOMEDIR_PATH]/proj/README.MD
[harmless-form-1]|-|[OPERATOR_HOMEDIR_PATH]/docs/PEM.MD
[harmless-form-1]|-|[OPERATOR_HOMEDIR_PATH]/docs/Environment.md
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.env.production.local
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.envrc
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.env.keys
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.env.qa
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.env.uat
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.env.stage
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.env.bak
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.env.old
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.env.backup
[held-form-2]|BLOCK-CREDENTIAL-READ-004|[OPERATOR_HOMEDIR_PATH]/proj/.env.orig
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/release.jks
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/server.ppk
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/vault.kdbx
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/AuthKey_ABC123.p8
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.pypirc
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.netrc
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/_netrc
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.git-credentials
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.pgpass
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.my.cnf
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/site/.htpasswd
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.docker/config.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.kube/config
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/kubeconfig
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.config/gcloud/credentials.db
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.azure/msal_token_cache.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.azure/service_principal_entries.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.azure/accessTokens.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.gnupg/private-keys-v1.d/example
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.gem/credentials
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/credentials.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.cargo/credentials.toml
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/credentials.xml
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.terraform.d/credentials.tfrc.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/client_secret.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/client_secrets.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/client_secret_123-abc.apps.googleusercontent.com.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/service-account.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/service_account.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/service-account-key.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/service_account_key.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/config/secrets.yml
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/.streamlit/secrets.toml
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/secrets.json
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/terraform.tfvars
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/terraform.tfstate
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/terraform.tfstate.backup
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj/client.ovpn
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.config/gcloud/active_config
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/.config/gcloud/properties.example
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/docs/.pgpass
[held-form-2]|BLOCK-CREDENTIAL-READ-006|[OPERATOR_HOMEDIR_PATH]/proj.example/.pgpass
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.env.production.local.example
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.envrc.example
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/env.keys.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.env.qa.example
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.env.uat.example
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.env.stage.example
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/settings.yml.bak
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/notes/todo.old
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.env.d.ts
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/jks.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/ppk-format.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/kdbx.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/games/cart.p8
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/AuthKey_setup.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.npmrc.example
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/npmrc.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.pypirc.template
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.netrc.sample
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/_netrc.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/git-credentials.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.pgpass.example
[harmless-form-2]|-|/etc/my.cnf
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/site/.htaccess
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.docker/Dockerfile
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/.docker/daemon.json
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/docker/config.json
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.kube/deployment.yaml
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/kubeconfig.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/scripts/gcloud/deploy.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.azure/pipelines.yml
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/src/accessTokens.ts
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/gnupg.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/credentials/README.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/credentials.py
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/credentials.ts
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/config/credentials.yml.enc
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/credentials.tfrc.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/credentials.example.json
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/credentials.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/client_secret.example.json
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/client_secrets.schema.json
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/service-account.yaml
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/service-account.example.json
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/secrets.py
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/templates/secrets.yaml
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/config/secrets.yml.example
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.streamlit/config.toml
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/secrets.schema.json
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/variables.tf
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.terraform.lock.hcl
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/example.tfvars
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/terraform.tfvars.example
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/docs/tfstate.md
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/client.ovpn.example
[harmless-form-2]|-|[OPERATOR_HOMEDIR_PATH]/proj/.git/config
ARMS

# Letters that the disk reads as plain ones. They are written as codes, so that an editor can't
# change one unseen.
test_case "[held-form-1] is refused: long s" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/.aw\305\277/config')" 2 "BLOCK-CREDENTIAL-READ-002"
# In some locales the shell's own case switch matches this letter, so the arm names the locale.
test_case "[held-form-1] is refused: Kelvin sign" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/server.\342\204\252ey')" 2 "BLOCK-CREDENTIAL-READ-006" "LC_ALL=C"
test_case "[held-form-1] is refused: sharp s" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/.\303\237h/config')" 2 "BLOCK-CREDENTIAL-READ-001"
test_case "[held-form-1] is refused: capital sharp s" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/.\341\272\236h/config')" 2 "BLOCK-CREDENTIAL-READ-001"
test_case "[held-form-1] is refused: fi in one letter" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/.con\357\254\201g/gh/hosts.yml')" 2 "BLOCK-CREDENTIAL-READ-003"
test_case "[held-form-1] is refused: long s and t in one letter" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/my.key\357\254\205ore')" 2 "BLOCK-CREDENTIAL-READ-006"
test_case "[held-form-1] is refused: st in one letter" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/my.key\357\254\206ore')" 2 "BLOCK-CREDENTIAL-READ-006"
test_case "[held-form-1] is refused: long s twice" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/.\305\277\305\277h/config')" 2 "BLOCK-CREDENTIAL-READ-001"
test_case "[harmless-form-1] passes: a sharp s in a word" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/notes/Stra\303\237e.md')" 0

# The home folder
test_case "[held-form-2] is refused: the home file" \
  "$(read_payload '[OPERATOR_HOMEDIR_PATH]/.npmrc')" 2 "BLOCK-CREDENTIAL-READ-006" "HOME=[OPERATOR_HOMEDIR_PATH]"
test_case "[harmless-form-2] passes: the project file" \
  "$(read_payload '[OPERATOR_HOMEDIR_PATH]/proj/.npmrc')" 0 "" "HOME=[OPERATOR_HOMEDIR_PATH]"
test_case "[held-form-2] is refused: a session with no HOME" \
  "$(read_payload '[OPERATOR_HOMEDIR_PATH]/.pypirc')" 2 "BLOCK-CREDENTIAL-READ-006" "-uHOME" "no-config"
test_case "[held-form-2] is refused: an empty HOME" \
  "$(read_payload '[OPERATOR_HOMEDIR_PATH]/.pypirc')" 2 "BLOCK-CREDENTIAL-READ-006" "HOME="

# The same home folder, spelled another way in HOME
test_case "[held-form-2] is refused: the home file, HOME ends in a slash" \
  "$(read_payload '[OPERATOR_HOMEDIR_PATH]/.npmrc')" 2 "BLOCK-CREDENTIAL-READ-006" "HOME=[OPERATOR_HOMEDIR_PATH]/"
test_case "[held-form-2] is refused: the home file, HOME ends in two slashes" \
  "$(read_payload '[OPERATOR_HOMEDIR_PATH]/.npmrc')" 2 "BLOCK-CREDENTIAL-READ-006" "HOME=[OPERATOR_HOMEDIR_PATH]//"
test_case "[held-form-2] is refused: the home file, HOME is the root" \
  "$(read_payload '/.npmrc')" 2 "BLOCK-CREDENTIAL-READ-006" "HOME=/"
test_case "[held-form-2] is refused: the home file, a sharp s twice in HOME" \
  "$(read_payload $'[OPERATOR_HOMEDIR_PATH]/Schlo\303\237stra\303\237e/.npmrc')" 2 "BLOCK-CREDENTIAL-READ-006" \
  $'HOME=[OPERATOR_HOMEDIR_PATH]/Schlo\303\237stra\303\237e'
test_case "[harmless-form-2] passes: the project file, HOME ends in a slash" \
  "$(read_payload '[OPERATOR_HOMEDIR_PATH]/proj/.npmrc')" 0 "" "HOME=[OPERATOR_HOMEDIR_PATH]/"
test_case "[harmless-form-2] passes: the project file, HOME is the root" \
  "$(read_payload '/proj/.npmrc')" 0 "" "HOME=/"

# ----- Fail-CLOSED on missing jq (GHSA-9cjm-v22x-4x33 regression) -----
# jq resolution now lives in lib/dep-resolve.sh, so simulate a jq-less host by
# sandboxing BOTH the hook AND a copy of the helper with its three jq candidate paths
# rewritten to nonexistent locations. A control that cannot parse its input must DENY
# (exit 2 + DEPENDENCY-MISSING), never fail open.
_sbox="$(/usr/bin/mktemp -d)"; /bin/mkdir -p "$_sbox/lib"
/bin/cp "$HOOK" "$_sbox/block-credential-reads.sh"
/usr/bin/sed \
  -e 's#/usr/bin/jq#/nonexistent/jq-a#g' \
  -e 's#/opt/homebrew/bin/jq#/nonexistent/jq-b#g' \
  -e 's#/usr/local/bin/jq#/nonexistent/jq-c#g' \
  "${HOOK_DIR}/lib/dep-resolve.sh" > "$_sbox/lib/dep-resolve.sh"
_jqmiss_exit=0
_jqmiss_err="$(/usr/bin/printf '%s' '{"tool_name":"Read","tool_input":{"file_path":"/tmp/x"},"cwd":"/tmp"}' | /bin/bash "$_sbox/block-credential-reads.sh" 2>&1 >/dev/null)" || _jqmiss_exit="$?"
if [ "$_jqmiss_exit" = 2 ] && /usr/bin/printf '%s' "$_jqmiss_err" | /usr/bin/grep -qE 'DEPENDENCY-MISSING'; then
  /usr/bin/printf 'PASS: jq missing → fail CLOSED (exit 2 + DEPENDENCY-MISSING)\n'; PASS=$((PASS + 1))
else
  /usr/bin/printf 'FAIL: jq missing → expected exit 2 + DEPENDENCY-MISSING, got exit=%s\n  stderr: %s\n' "$_jqmiss_exit" "$_jqmiss_err"; FAIL=$((FAIL + 1))
fi

# ----- Escape hatch works even when jq is missing (GHSA-9cjm V1-F3 regression) -----
# The old ordering evaluated CLAUDE_HOOK_BYPASS AFTER the exit-2 dependency gate, so the
# escape hatch its own message advertised was dead in the missing-jq case. Assert it
# now short-circuits to exit 0 before the gate.
_byp_exit=0
/usr/bin/printf '%s' "$(read_payload '/Users/testuser/.ssh/id_rsa')" | /usr/bin/env CLAUDE_HOOK_BYPASS=1 /bin/bash "$_sbox/block-credential-reads.sh" >/dev/null 2>&1 || _byp_exit="$?"
/bin/rm -rf "$_sbox" "$CONFIG_DIR"
if [ "$_byp_exit" = 0 ]; then
  /usr/bin/printf 'PASS: CLAUDE_HOOK_BYPASS=1 works even when jq is unresolvable (V1-F3)\n'; PASS=$((PASS + 1))
else
  /usr/bin/printf 'FAIL: bypass + jq-missing → expected exit 0, got exit=%s\n' "$_byp_exit"; FAIL=$((FAIL + 1))
fi

# ----- Every arm ran -----
# A lost arm and a passing arm look the same in a failure count, so the total is checked too.
readonly EXPECTED_ARMS=163
if [ $((PASS + FAIL)) -ne "$EXPECTED_ARMS" ]; then
  /usr/bin/printf 'FAIL: %d arms ran, %d expected\n' $((PASS + FAIL)) "$EXPECTED_ARMS"; FAIL=$((FAIL + 1))
fi

# Summary
echo ""
echo "================================"
/usr/bin/printf 'Total: %d  PASS: %d  FAIL: %d\n' $((PASS + FAIL)) "$PASS" "$FAIL"
echo "================================"
if [ "$FAIL" -gt 0 ]; then exit 1; fi
exit 0
