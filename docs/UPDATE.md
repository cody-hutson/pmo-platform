# UPDATE.md — Updating pmo-platform

User-facing update procedure for in-place version upgrades without re-installation.

For installation, see [INSTALL.md](INSTALL.md). For workspace architecture, see [workspace-setup.md](workspace-setup.md).

---

## TL;DR

```bash
cd ~/Claude/pmo-platform
git pull
./update.sh
```

The `update.sh` script regenerates package-managed content from current templates + your `operator.toml`, preserving your custom additions verbatim.

---

## 1. What gets updated

| Category | Update behavior |
|---|---|
| **Universal** (skill prompts, hook scripts, schemas) | Refreshed by `git pull`; no separate action |
| **Customizable** (`settings.json`) | Composed at install by `setup-workspace.sh`; **refreshed by `update.sh`** (whole-file re-render) under a guard that migrates any keys you added to `.claude/settings.local.json` and backs the file up first |
| **Composition-surface** (allowlists, exemption lists, `CLAUDE.md`) | Managed section regenerated; OPERATOR ADDITIONS section preserved verbatim |
| **Operator-instance** (`projects/`, `personal/`, `knowledge/`) | Never touched |

The contract is defined at [`core/standards/composition-surface-spec.md`](../core/standards/composition-surface-spec.md).

**Your workspace `CLAUDE.md` is refreshed by `update.sh`** (ADR-122). When the shipped template changes, its managed section is regenerated from the current template plus your `operator.toml`, and anything you put in its `OPERATOR ADDITIONS` section at the bottom of the file is preserved verbatim. A copy of the previous file is written to `<workspace-root>/.backup-pre-update-<timestamp>/CLAUDE.md` before every regeneration. Two consequences worth knowing: content placed **outside** both fences is not carried forward (put your additions inside the `OPERATOR ADDITIONS` fence), and re-running `setup-workspace.sh` no longer overwrites an existing `CLAUDE.md` — it is preserved, and `update.sh` is how it moves forward.

**Your `.claude/settings.json` is refreshed by `update.sh`** (ADR-121). This is the file that registers the platform's security hooks against the events they guard, so a workspace installed before a hook was wired used to hold that hook on disk while nothing ever invoked it. Phase 5d now re-renders the whole file from the current template plus your `operator.toml`, immediately after the hook scripts themselves are refreshed. Before it writes, a guard classifies what is there: an untouched platform copy is regenerated with no ceremony; anything you added is **moved into `.claude/settings.local.json`** and the previous file copied to `<workspace-root>/.backup-pre-update-<timestamp>/settings.json`, with every moved key named in the output. If a key being moved already exists in your overlay with a different value, the refresh **aborts for that run** and tells you so rather than guessing — resolve the conflict in the overlay and re-run.

### 1.1 Customizing your settings

Put your own Claude Code settings in **`<workspace-root>/.claude/settings.local.json`**, never in `.claude/settings.json`.

- `.claude/settings.json` is **platform-managed (Layer 1)**. It is re-rendered whole-file from the shipped template, so anything you add there is migrated out and replaced on the next update.
- `.claude/settings.local.json` is **yours (Layer 2)**. Claude Code merges it over the managed file natively, it is git-ignored, and the package never regenerates it — `setup-workspace.sh` and `update.sh` only create it empty (`{}`) if it does not exist.

Extra permissions, `env` values, and your own hooks all belong in the overlay. There is deliberately no pointer comment inside `.claude/settings.json` itself: JSON has no comment syntax, and the installer strips the template's one comment key so the runtime file is clean JSON.

## 2. What does NOT get updated

- Your work: `projects/`, `personal/notes/`, `knowledge/`
- OPERATOR ADDITIONS sections in composition-surface managed files (allowlists, exemption lists, `CLAUDE.md`)
- Values you've set in `~/.config/pmo-platform/operator.toml`
- **`.claude/settings.local.json`** — your settings overlay. Created empty once if absent, then never touched again.
- User-scoped Claude config at `~/.claude/` — including the `PreToolUse` hook wiring. Extending hook coverage to repo- and worktree-rooted sessions is an **operator step** that `update.sh` deliberately never performs: see § 3.6

## 3. Procedure

### 3.1 Pre-flight (manual)

```bash
cd ~/Claude/pmo-platform
git status                                  # Expect: clean (no uncommitted changes)
git pull                                    # Pull latest from upstream
cat .version                                # Note new version
```

If your working tree is not clean, commit or stash before proceeding — `update.sh` does not modify the package directory itself, but a clean tree makes the upgrade auditable.

### 3.2 Run update.sh

```bash
./update.sh
```

The script:

1. **Pre-flight**: verifies `~/.config/pmo-platform/operator.toml` is present. If absent, prompts you to run `docs/scripts/setup-workspace.sh` first.
2. **Schema reconcile**: compares your `operator.toml` against the declared schema at `core/config/operator-toml-schema.json` and converges it. A key the platform has added since your config was generated is **backfilled from its declared default**; a value you set yourself is **preserved** — a deliberate `automation_level = "off"` is never reset — and no key is ever removed. A key that carries **no** default is prompted for; declining leaves it absent rather than writing a guessed value, and under a non-interactive or unattended run the key is left absent and the update exits **66** naming it, so nothing hangs and nothing is invented. `schema_version` is now the **breaking-change** marker: a config written by a *newer* platform than your clone is refused rather than silently downgraded, and a config older than a breaking change routes to guided recovery. Additive key additions do not bump it — each key's `since` field carries that history.
3. **Regenerate composition-surface managed sections**: for each file in `core/deploy/composition-surface-manifest.sh`, computes source SHA; if installed `managed_sha` differs, backs up the runtime file then regenerates the MANAGED SECTION fence with current template content (token-substituted from `operator.toml`). OPERATOR ADDITIONS section preserved verbatim. Independently, it also **detects in-fence tampering**: if you hand-edited content inside a MANAGED SECTION, the live managed body no longer matches the stored `installed_sha` anchor, so the file is backed up to `~/Claude/.backup-tampered-<timestamp>/` and regenerated — distinct from the source-changed regeneration path, and caught even when the source template is unchanged. (Files installed before this anchor existed have no `installed_sha`; they are treated as "unknown, not tampered" and the anchor is back-filled on the next regeneration — run `./update.sh --force-regen` once after upgrading to back-fill all anchors immediately.) The one token not read from `operator.toml` is `[PMO_PLATFORM_ROOT]`, the platform checkout root that anchors the absolute rows of the script allowlist. `update.sh` resolves it once — from the install root your last `setup-workspace.sh` run recorded, else from the main checkout of the repository you run it from — prints the value and where it came from, and never uses a worktree's path. Running an update from a worktree deploys that worktree's templates without baking its location into your allowlists. An install record written before the recorded root carried its provenance is advisory: if it names a different checkout from the one you update from, the update warns, names both, and uses the main checkout of the repository you run it from — re-run `setup-workspace.sh` from the checkout you want recorded, then `./update.sh --force-regen`.
4. **Skill redeploy**: invokes `core/deploy/orchestrate.sh phase_deploy_skills`, which calls `core/deploy/deploy.sh --deploy`. This ensures any new skills shipped in the pulled release land in `~/.claude/skills/` without a separate operator step.
5. **State update**: writes timestamp to `~/.config/pmo-platform/.last-update`.

The five steps above are the procedural summary. The full effect list — including the roster scaffold, the security-hook bundle refresh, and the `.version` snapshot — is enumerated in § 3.5, which is also where you decide between a full update and a targeted `--surfaces-only` refresh.

### 3.3 Useful flags

| Flag | Purpose |
|---|---|
| `--dry-run` | Preview planned regenerations; perform no writes |
| `--force-regen` | Regenerate every composition-surface file unconditionally (default: only those whose source SHA changed) |
| `--surfaces-only` | **Targeted refresh.** Regenerate composition-surface managed sections and nothing else — no skill redeploy, no security-hook refresh, no `.version` restamp, no `.last-update` write. Use this to heal one stale allowlist without the blast radius of a full update. See § 3.5 |
| `--workspace-root PATH` | Workspace root for managed-section regen targets + backup dir (default: `~/Claude`; or `PMO_PLATFORM_WORKSPACE_ROOT` env var) |
| `--config-root PATH` | Root for operator config reads (operator.toml) + state writes (.last-update). Default: `~/.config/pmo-platform`; or `PMO_PLATFORM_CONFIG_ROOT` env var |
| `--help` | Show usage |

The root flags + env-var counterparts let integration tests sandbox an update without modifying the operator's real `$HOME` state. Use both roots together, as the two flags, the two variables or one of each: the workspace, the config and every skill then stay inside the sandbox, and your application's own folder is left alone. One root is not enough. `--workspace-root` on its own moves the skills folder but not the Cowork copy, and `PMO_PLATFORM_WORKSPACE_ROOT` on its own doesn't move the deploy. For a sandbox leave `PMO_PLATFORM_DEPLOY_ROOT` unset: it wins over `PMO_PLATFORM_WORKSPACE_ROOT`, so the skills would go where it points. For an everyday workspace in another folder, set it to that folder as well, because `doctor.sh` looks for the skills in the folder it names. A relative path, given by a flag or by its variable, counts from the folder you run the script in. Two kinds of settings still lead an update outside the sandbox. If you export `XDG_STATE_HOME`, point it into the sandbox as well, and if you export `PMO_INSTANCE_PATH` or `PMO_PEOPLE_ROSTER`, unset it. And if your own config names a folder for the intake inbox, the intake run log or the external sync, an update creates that folder when it is missing. Precedence: CLI flag > env var > `$HOME`-based default.

### 3.4 Verify

```bash
./docs/scripts/validate-install.sh
```

The validate script asserts: hooks installed, composition-surface files present, settings.json valid, CLAUDE.md tokens resolved.

**Running this after an update is a required follow-up, not a suggestion.** `update.sh` regenerates only the composition surfaces that are already present; it never installs an absent one. When a surface is missing it says so — and for a surface a **security hook reads** (every hook-tier allowlist, and the skill-editor exemption list at the instance tier) it stops with exit 75 rather than proceeding (see § 6.3), because installing an enforcement control whose escape surface is absent would leave the workspace more restrictive than intended. Run `./docs/scripts/setup-workspace.sh` to install the missing surface, then re-run `./update.sh`.

### 3.5 Blast radius of a full update, and when to use `--surfaces-only`

A full `./update.sh` performs, in order: an operator-instance backup · a create-once roster scaffold · composition-surface managed-section regeneration across **every entry** of `core/deploy/composition-surface-manifest.sh` (only drifted entries are rewritten; OPERATOR ADDITIONS are preserved) · a full skill redeploy via `deploy.sh --deploy` · a security-hook bundle refresh across **every hook** under `core/hooks/` plus the co-shipped primitives, installing any hook that is missing · a one-time reconcile of a legacy copy of the skill-editor exemption list beside the allowlists under `~/Claude/.claude/`: once the refreshed Gate 2 hook reads the instance-tier list, a copy whose every entry that list already carries is retired to a backup, and a copy carrying more is kept, each extra entry named with the `allowlist-add.sh` command that re-adds it · a `.version` snapshot refresh · a `.last-update` state write. Update never writes the needle list: it is generated from your Organization records ([organizations.md § Protection](organizations.md#protection)).

**The two denominators — the manifest's entries and the shipped hooks — change only with a release; how many actually change on your instance is state-dependent. Run `./update.sh --dry-run` for the current magnitudes.** A full update is **not** a drop-in substitute for a targeted refresh: when all you need is to bring one composition surface current, use `./update.sh --surfaces-only`, which touches nothing else.

**`core/deploy/deploy.sh --deploy` cannot refresh a composition surface.** It reads three change sets — skills, packages, and harness artifacts — and never sources the composition-surface manifest, so it exits 0 reporting that there is nothing to deploy while leaving a stale allowlist exactly as it was. If a document, issue, or runbook tells you to run `deploy.sh --deploy` to refresh an allowlist or other composition surface, that instruction is wrong; use `./update.sh --surfaces-only` (targeted) or a full `./update.sh` instead.

### 3.6 Re-home the PreToolUse hook wiring (operator-executed)

**`update.sh` does not do this for you, and neither does any other flow. If you never run it, the security hooks do not load for repo- or worktree-rooted sessions — or for the subagents those sessions spawn.**

The hooks `update.sh` installs are loaded **only** by sessions whose project root resolves to your workspace root. A session started inside the platform repo, inside a git worktree, or anywhere else outside the workspace project root resolves **no** settings file carrying a hooks key, and therefore **loads no hooks at all**. A subagent inherits whatever its parent session loaded, so it inherits nothing too. This is why a script allowlist can be complete and still not govern the path your automation actually runs on.

Re-homing the `PreToolUse` object into your **user-scope** settings file puts the wiring on every session's resolution path regardless of project root:

```bash
bash ~/Claude/pmo-platform/docs/scripts/setup-workspace.sh --rehome-hook-wiring
```

Preview first with `--dry-run` on the same command. The preview names every entry it would keep that isn't the platform's, names every platform entry it would remove or reset, and changes nothing. For a workspace in another folder, add `--workspace-root` with the folder's full path. If the platform's copy isn't at `~/Claude/pmo-platform`, start the script from where it is and add `--source-repo` with that folder's full path.

**Order this AFTER reconciling your script allowlist.** The command turns enforcement **on** for sessions that previously had none, so any gap between the paths your tooling invokes and the entries in the allowlist becomes a live block rather than a latent one. Bring the allowlist current first (§ 3.5, `./update.sh --surfaces-only`), then re-home.

**What it does and does not touch.** It merges the `PreToolUse` object **only** — never `SessionStart`, never `Stop`, never any non-hooks key — and preserves every unrelated key already in the target file. Inside that list it adds the platform's entries, resets the ones that were edited, and removes the ones the platform has dropped, if an earlier run on this workspace wrote them. After you move the workspace, it replaces the entries that still point to the old folder, provided that the old folder is gone. A workspace on a drive that isn't connected can look gone too, so connect every drive that holds a workspace before you run the step. Every other entry stays, with its matcher, and the command names it: a hook of your own, a platform script that you added under another matcher, and the entries of another workspace. If a line says when to delete an entry, that is for you to do by hand. A run with nothing to change leaves your settings file as it is, so re-running it is safe. Run it again when a release note says that the platform's hook list changed. Apart from your settings file and its copies, it writes one thing: the list of the platform's entries, in the workspace's own install record, `.claude/.workspace-setup.state`. Coverage stays bounded to your governed workspace root by a scope guard: a session rooted outside that root is still excluded by design.

**The copies.** Before it changes your settings file, the command copies it. The first copy is `settings.json.pmo-bak`, beside the file. If that name is already taken, the copy is called `settings.json.pmo-bak-<time>-<number>`. No copy is ever overwritten or deleted, so remove the ones you no longer need. The command names the copy it wrote. If there was no settings file before the run, there is nothing to copy, and no copy is made.

**If an older version of this command removed a hook of yours.** The older version replaced the whole list and overwrote its one copy, `settings.json.pmo-bak`, on each run. That copy therefore shows the list as it was before the *last* of those runs.

1. Open `settings.json.pmo-bak` and look for your hook under `hooks.PreToolUse`.
2. If it is there, copy that one entry, with its matcher, into the `PreToolUse` list of your settings file. Don't put the whole copy back, because that also undoes everything else that has changed in the file since.
3. If it isn't there, the command kept no other copy. Add the hook again by hand, or take it from a backup of your own.
4. Run the command with `--dry-run`. It names your hook as kept.

Don't run an older version of this command afterwards. It would replace the list again, and it would overwrite the first copy, `settings.json.pmo-bak`, too.

**Why it is a separate operator act rather than part of `update.sh`.** It writes **outside** the workspace root, which every other flow is forbidden to do, and it changes live enforcement state. Merging a release must not, by itself, alter what is enforced on your machine.

**Reversibility: CHEAP.** To undo a run, put the copy it names at the end back over your settings file. That also takes back anything else that changed in the file since. It can bring back an entry that the platform has dropped, and later runs then keep that entry and name it: delete it by hand. To take the platform's hooks out and keep the rest, run the command with `--dry-run`, and delete the entries under your workspace's `.claude/hooks/` folder that it does not name as kept. Do this before you remove the workspace: without its hooks folder the command stops. Compare the matcher as well as the command, because the same script can be there under two matchers. Don't delete the whole `PreToolUse` key: your own hooks can be in it.

### 3.7 Organization data changes — offered, never run

**`update.sh` never changes organization data, and never runs the migration harness or the add-organization tool, the tools that do.** Your `projects/` tree is outside everything an update touches (§ 2). An organization change — keying your existing records to an organization, for example — is a separate operator act that this procedure offers rather than performs.

When you need one, run it yourself with the migration harness: preview it, apply the plan you previewed, and verify it. [organizations.md § Changing live data safely](organizations.md#changing-live-data-safely) is the procedure.

To add an organization or take on a client, run the add-organization tool yourself; [organizations.md § Runbooks](organizations.md#runbooks) walks both.

**Why it is a separate operator act.** A change to your live records should be seen before it is made, and the harness applies only a plan whose preview you confirmed. An update runs without that step, so it is not where such a change belongs.

**Reversibility: CHEAP** per run. Every run keeps a copy of each file it changes and rolls back byte-for-byte. A rolled-back add-organization run also sets aside the records it created; nothing is deleted.

---

## 4. Adding new operator additions after an update

To extend an allowlist (e.g., add a new permitted host to `egress-allowlist.txt`):

1. Open the runtime file: `~/Claude/.claude/egress-allowlist.txt` (hook-tier) or `~/Claude/pmo-instance/<file>.txt` (instance-tier).
2. Add entries **inside the OPERATOR ADDITIONS fence** (between `=== BEGIN OPERATOR ADDITIONS ===` and `=== END OPERATOR ADDITIONS ===`).
3. Save. `update.sh` on future runs will preserve your additions verbatim.

**`egress-allowlist.txt` serves two match domains.** A row is either a curl upload **host** (`BLOCK-EGRESS-004`) or a `gh api` write **path** (`BLOCK-EGRESS-007`). Only curl is checked against the host rows: wget uploads are denied unconditionally (`BLOCK-EGRESS-005`), and no row can permit one. To confine a row to one domain, put a scope directive on the line directly above it:

```text
# egress-scope: host
my-internal-host.example.com
# egress-scope: gh-api-path
repos/my-org/*
```

A row with no directive above it is matched in both domains, exactly as before directives existed. One exception applies whatever the directive: a pattern whose first path segment contains `*`, `?` or `[` (for example `*.example.com`) is never matched against a `gh api` path, so a host wildcard can never grant a GitHub write. That exception works in one direction only and does nothing at the host check, so an undeclared row with no `/` — a glob such as `gist*` or a word such as `gists` — is still matched as a curl host. Give every row you add a directive.

Editing **inside the MANAGED SECTION fence** is detected as tampering at the next `update.sh` (the live managed body stops matching the stored `installed_sha` anchor): your hand-edited file is backed up to `~/Claude/.backup-tampered-<timestamp>/` and the managed section is regenerated (per [`composition-surface-spec.md` §2.5](../core/standards/composition-surface-spec.md)). Always add operator content to the OPERATOR ADDITIONS section instead.

Programmatic addition is also supported:

```bash
./.claude/hooks/allowlist-add.sh .claude/egress-allowlist.txt 'my-internal-host.example.com' --scope host
```

This writes the directive and the entry into the OPERATOR ADDITIONS section. Without `--scope` the row is still added, with no directive, and the helper prints how it will be matched. Running the same command again with `--scope` on a row you added without one declares that row in place.

---

## 5. Version-skew notification

A SessionStart hook at [`core/hooks/notify-version-skew.sh`](../core/hooks/notify-version-skew.sh) compares your local `.version` to the `tag_name` of the latest published GitHub Release (queried via the Releases API, cached daily) and prints a one-line notice whenever the two differ — an exact-match check, so a `.version` that is *ahead* of the latest Release also triggers the notice:

```
→ pmo-platform vX.Y → vX.Z available. Run ./update.sh to apply.
```

The hook is passive — it does NOT auto-apply updates. Operator decides when to run `update.sh`.

`.version` is **release-cut-owned**: for a versioned release it is stamped to the shipped version by the Stage 13 close-out (`release/tools/automated-closeout.sh` `phase_bump_version`, per [`release/references/pipeline/stage-13-close.md` § Phase B5.7](../release/references/pipeline/stage-13-close.md)); a version-less release leaves it unchanged. `update.sh` only *propagates* the source value to the deployed `<ws>/.claude/.version` snapshot (per ADR-017) — it does not author it, so a clone on current `main` reads the version that shipped, and the banner above clears once the stamped value matches the latest published Release.

---

## 6. Troubleshooting

### 6.1 `update.sh` exits 65 — `operator.toml` not found, or the platform root cannot be resolved

The script could not locate `~/.config/pmo-platform/operator.toml`. You have not yet completed initial install — run `docs/scripts/setup-workspace.sh` first.

The same exit code is used when the canonical platform root cannot be resolved; the output names the reason — for example, the recorded root no longer exists and the update runs from a copy that is not a git checkout. Re-run `docs/scripts/setup-workspace.sh` from the platform's main checkout to re-record the install root, or set `PMO_PLATFORM_ROOT` to that checkout for one run, then run `./update.sh --force-regen` so every composed surface is rebuilt on the recorded root: a surface is otherwise regenerated only when its template changes.

### 6.2 `update.sh` exits 73 — regeneration failure

A composition-surface file regeneration failed. The script:

- Restored the file from its in-script backup.
- Printed the failing file path.

Check `~/Claude/.backup-pre-update-<timestamp>/` for the pre-attempt content. Re-run `./update.sh --dry-run` to inspect what was attempted; report a bug if the failure mode is non-obvious.

### 6.3 `update.sh` exits 75 — install incomplete

A deployed control is present but not operable. Two conditions produce this exit, and the output names the offending file either way.

**6.3a — a composition surface a security hook reads is absent.** An allowlist under `~/Claude/.claude/`, or the skill-editor exemption list under `~/Claude/pmo-instance/`, is missing, so `update.sh` refused to refresh the security-hook bundle and stopped.

`update.sh` regenerates composition surfaces that already exist; it does **not** install absent ones. That is `setup-workspace.sh`'s job. Refreshing hooks while an escape surface is missing would install an enforcement control with no matching escape hatch, leaving the workspace strictly **more** restrictive than either tool intends — so the run stops before the refresh rather than after it, and nothing lands in that asymmetric state.

```bash
./docs/scripts/setup-workspace.sh     # installs the missing surface(s)
./update.sh                           # re-run; the gate goes quiet
```

This condition also fires under `--dry-run`. A preview that reported "no update needed" over a missing security-control allowlist would be making a claim it has not earned; the preview writes nothing either way, but it stops at the same point and reports the same reason.

**6.3b — a deployed hook is not executable after the refresh.** A hook without its executable bit does not run, and does not report that it did not run: the control is silently disabled while everything around it looks healthy. That is why this is an error rather than a warning.

The refresh restores a stripped executable bit by itself, including on a hook whose content is unchanged — so reaching this exit means the refresh tried and did not succeed. Re-running `update.sh` on its own is therefore unlikely to help. Reinstall the bundle, then check the named file:

```bash
./docs/scripts/setup-workspace.sh     # reinstalls the hook bundle
ls -l ~/Claude/.claude/hooks/         # confirm the named hook now shows +x
./update.sh                           # re-run
```

A file under `~/Claude/.claude/hooks/` that is **not** a platform hook — something added by hand — is the usual cause, because the refresh only ever reinstalls hooks the platform ships. Either make it executable or move it out of the hooks directory.

Unlike 6.3a, this condition does **not** stop a `--dry-run`; it reports a warning and continues. A preview has not run the refresh that repairs the bit, so failing the preview would report a blocker that a real run resolves on its own.

The two sourced primitives that ship alongside the hooks — `path-leak-patterns.sh` and `lib-instance-path.sh`, plus everything under `hooks/lib/` — are read, never invoked, and are correctly not executable. They are exempt from this check and do not need `chmod +x`.

### 6.4 An allowlist no longer respects an entry I added

Likely the entry was added inside the MANAGED SECTION instead of OPERATOR ADDITIONS. Check the affected file:

```bash
less ~/Claude/.claude/<allowlist>.txt
```

Move your entries into the OPERATOR ADDITIONS section. The next `update.sh` detects the in-fence edit (via the `installed_sha` anchor), backs up your hand-edited file to `~/Claude/.backup-tampered-<timestamp>/`, and regenerates the managed section (your OPERATOR ADDITIONS are preserved). Recover your edited entries from the backup, then re-add them inside OPERATOR ADDITIONS.

### 6.5 SessionStart shows no version-skew notice

The hook fails silently on any error to avoid blocking session start. Common causes:

- The hook is not registered as a `SessionStart` hook in `.claude/settings.json`. A workspace installed before the hook was wired won't carry the entry — run `./update.sh`, whose Phase 5d refreshes `settings.json` under the operator-key guard and installs the `.version` snapshot the hook reads (`.claude/.version`). A full `setup-workspace.sh` re-run also works and passes the same operator-key guard before it re-renders, but it is no longer necessary for this.
- `gh` CLI not authenticated. Run `gh auth status`.
- `operator_github` not set in `operator.toml`. Required to query the release API.
- Network unavailable. The hook caches results for 24h; you'll see the notice after connectivity returns.

---

## 7. References

- [INSTALL.md](INSTALL.md) — initial installation
- [workspace-setup.md](workspace-setup.md) — workspace architecture
- [GETTING_STARTED.md](GETTING_STARTED.md) — first-task walkthrough
- [`core/standards/composition-surface-spec.md`](../core/standards/composition-surface-spec.md) — durability contract spec
- [`core/standards/depersonalization-spec.md`](../core/standards/depersonalization-spec.md) — token vocabulary
