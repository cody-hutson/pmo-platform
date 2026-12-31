<!-- reference-durability: allow-link -->
## `block-credential-reads.sh` (BLOCK-CREDENTIAL-READ-001..006)

| Field | Value |
|---|---|
| Hook | `.claude/hooks/block-credential-reads.sh` |
| Matcher | Read |
| Scope | Claude Read-tool access to ~/.ssh, ~/.aws, ~/.config/gh, .env variants, SSH private keys, and the key and credential files listed under rule 006 |
| Mode | Always-enforce (narrow rules: each names a file, a file ending or a tool's own folder; not gated by `.claude/hooks/.mode`) |

### Rule registry

| Rule ID | Description |
|---|---|
| BLOCK-CREDENTIAL-READ-001 | Read of `~/.ssh/*` (allows `.pub` public keys) |
| BLOCK-CREDENTIAL-READ-002 | Read of `~/.aws/*` credentials |
| BLOCK-CREDENTIAL-READ-003 | Read of `~/.config/gh/*` auth config |
| BLOCK-CREDENTIAL-READ-004 | Read of `.env` and its variants (`local`, `*.local`, `dev`, `development`, `test`, `testing`, `qa`, `uat`, `stage`, `staging`, `prod`, `production`, `secret`, `secrets`, `keys`, `bak`, `backup`, `orig`, `old`), and `.envrc` (allows `.env.example` / `.env.sample` / `.env.template`) |
| BLOCK-CREDENTIAL-READ-005 | Read of SSH private keys outside `~/.ssh` |
| BLOCK-CREDENTIAL-READ-006 | Read of a key file, a tool's stored login, a credential file, or a file that stores secrets. The names are listed below |

### What rule 006 covers

| Kind | Names |
|---|---|
| Key files | `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.keystore`, `*.jks`, `*.ppk`, `AuthKey_*.p8` |
| Stored logins | `~/.npmrc`, `.pypirc`, `.netrc`, `_netrc`, `.git-credentials`, `.pgpass`, `.my.cnf`, `.htpasswd`, `.docker/config.json`, `.kube/config`, `kubeconfig`, `.config/gcloud/*`, `.azure/msal_token_cache.*`, `.azure/service_principal_entries.*`, `.azure/accessTokens.json`, `.gnupg/*` |
| Credential files | `credentials`, `credentials.json`, `credentials.toml`, `credentials.xml`, `credentials.tfrc.json`, `client_secret.json`, `client_secrets.json`, `client_secret_*.apps.googleusercontent.com.json`, `service-account.json`, `service_account.json`, `service-account-key.json`, `service_account_key.json` |
| Files that store secrets | `config/secrets.yml`, `.streamlit/secrets.toml`, `secrets.json`, `terraform.tfvars`, `*.tfstate`, `*.tfstate.backup`, `*.kdbx`, `*.ovpn` |

This rule refuses the names listed here. The list is not complete: the rules don't refuse every way to name such a file. A listed file is refused whether or not it holds a secret. A template beside a name that is written out whole, such as `.pgpass.example`, still opens. An entry with a star covers everything that the star takes, templates included, except the allowed names. When a file that holds nothing secret is refused, open it yourself and give Claude the part it needs. The other way is a restart with every security hook off for that session: see [`§ CLAUDE_HOOK_BYPASS — Escape Hatch Usage`](../bypass-mode-readiness.md).

This hook is Read-tool-matched, not Bash-verb-anchored — the absolute-path-prefix bypass is structurally irrelevant to it, and it performs no path normalization: the hook judges the path as it is handed over. Every rule ignores letter case, as a macOS disk does. The allowed names stay exact. See [`§ Known Limitations`](../bypass-mode-readiness.md) for the ssh-agent-socket side-channel residual (this hook gates *file reads* of credential paths, not *use of a key already loaded into the OS ssh-agent socket*).
