# Platform Config Reference — pmo-platform

<!-- reference-durability: allow-link -->

> Human-readable catalog of every platform configuration field: what it does, what values it takes, its default, and where to set it. This is a **derived navigation surface** — the canonical schema is [`core/schemas/platform-config-schema.md`](../core/schemas/platform-config-schema.md). On any field change, update the schema first; this catalog follows.

<!-- platform-config-reference.md is a derived catalog. Canonical detail: core/schemas/platform-config-schema.md + the field comments in core/config/platform-config.toml.template + core/config/operator.toml.template. -->

## 1. About this document

- **Audience:** Operators tuning platform behavior; anyone asking "what config knobs does the platform have, and where do I set them?"
- **Two surfaces, one resolver.** Platform configuration lives in two files split by concern (per [ADR-022](../core/ADRs/ADR-022-platform-config-vs-operator-toml-split.md)):
  - **`operator.toml`** — operator-ENVIRONMENT / IDENTITY: identity, paths, host-adapter selectors, methodology default. Security-sensitive (`chmod 600`).
  - **`platform-config.toml`** — platform-BEHAVIOR: bundling frame, release-size target, release-class default, relationship-mapping tuning, and the behavior categories added since (calibration accrual, failure-mode detector thresholds, progressive-rollout logging, spoke-runtime model posture, security-hook master activation, git-native release-automation toggles, the behavioral-regression floor, the release cost unit's calibration). Freely tunable; no PII. Section 4 below is the current catalog.
- **How a value is resolved.** Both surfaces feed one **5-rung resolver** (global default → portfolio → program → project → individual; most-specific wins). The full resolver, the 3-level fallback, and the two-track update governance are in [`core/governance/OPERATIONS.md § Platform-Config Resolution Protocol`](../core/governance/OPERATIONS.md).
- **Two ways to change config:**
  - **Track A (default / schema change):** edit a Layer-1 default or the schema → a governed PR (this is a governance file).
  - **Track B (set your own value):** set a value for your own portfolio / program / project / individual scope → an operator-instance write, no PR (like setting `delivery_approach: Kanban` in PROJECT.md). For a value that is just yours, the surface is `~/.config/pmo-platform/platform-config.toml` — see § 2.

## 2. Where to set a value (the 5 rungs)

| Rung (lowest → highest precedence) | Surface | Scope |
|---|---|---|
| 1 — global default | `core/config/platform-config.toml.template` + `core/config/operator.toml.template` (Layer 1, ships) — read in place from your clone; **not** installed to a runtime copy | all installs |
| 2 — portfolio | the portfolio's composed `PORTFOLIO.md` frontmatter `platform_config: {...}` — `projects/_config/<portfolio_id>/PORTFOLIO.md`, or `projects/_config/PORTFOLIO.md` with no Portfolio record | a portfolio |
| 3 — program | `projects/<Program>/_config/program-config.toml` | a program |
| 4 — project | `projects/<Project>/PROJECT.md` frontmatter `platform_config: {...}` | a project |
| 5 — individual | `~/.config/pmo-platform/platform-config.toml` `[overrides]` (and `operator.toml` for identity/adapters) | one operator (highest precedence) |

A field set at a higher rung overrides the same field set at a lower rung. A field set nowhere falls back to the global default; a field absent even there falls back to the consuming surface's documented hardcoded default (logged).

**To set a value just for yourself, edit `~/.config/pmo-platform/platform-config.toml`.** That file — rung 5, the highest-precedence rung — is the operator's own edit surface, and it is the only one for a personal value. Two things to know about it:

- **It does not exist on a fresh install, and that is normal.** The package never creates it and never regenerates it, so nothing you put there is overwritten by `update.sh`. Create it yourself, add an `[overrides]` section, and set only the fields you want to change — every unset field keeps resolving from the global default.
- **There is no installed copy of the shipped template to edit.** The Layer-1 template is read in place from your clone. Editing it changes the global default for every install and is a governed (Track A) change — not a personal override. Earlier versions installed a copy of that template into the operator instance directory; nothing ever read it, so it has been removed. If your instance still has that stale copy, it is inert and can be ignored or deleted.

## 3. operator.toml fields (environment / identity)

> Canonical: the field comments in [`core/config/operator.toml.template`](../core/config/operator.toml.template).
>
> **Which keys exist** is declared as data at `core/config/operator-toml-schema.json` — key, section, type, valid values, default-or-none, and whether the generator delivers the key into every config or leaves it opt-in. The template above carries what each key *means*; the declaration carries what *exists*, and a deploy check asserts the two agree in both directions. If your `operator.toml` is missing a key the platform has added since it was generated, `./update.sh` reconciles it, or run `docs/scripts/setup-workspace.sh --reconcile-config` directly; values you set yourself are preserved.

### `[adapters]` — adapter selectors (the onboarding seam)

| Field | What it selects | Allowed values | Default |
|---|---|---|---|
| `repo_host` | repository host (git surface + code review) | `github` (GitHub via `gh`) | `github` |
| `ticketing` | work-tracking surface (issues / milestones / board) | `github` (GitHub issues + Projects) · `jira+github` · `gitlab+jira` | `github` |
| `kb` | knowledge-base / documentation surface | `markdown` (generic Markdown KB) | `markdown` |
| `ai_tool` | agent runtime the skills + hub run on | `claude-code` (Claude Code CLI/Desktop) | `claude-code` |
| `scheduler` | backend that fires a session-fired registered routine on its declared cadence (routines whose entrypoint is a repository workflow are fired by the repository host and do not consult it) | `agent-runtime` (the scheduled-task surface of the runtime `ai_tool` names) · `none` (no scheduler on this install — every routine stays manually invocable) | `none` |
| `corpus_home` | where this install's release corpus lives — a placement selector, not a host surface; **declared, not yet read**: the release tooling resolves the corpus by presence, the tracked tree first | `tracked` (tracked in this repository under `release/releases/`) — the only value; a home other than `tracked` is decided, and its value added, by the change that teaches the corpus resolver to read this key | `tracked` — shipped opt-in: setup and reconcile never write it, and an absent key reads as `tracked` |
| `governed_homes` | which repositories' non-tracked data resolves to the governed homes `core/standards/instance-data-placement-standard.md` names, instead of today's paths — a placement selector, not a host surface; read by `core/deploy/lib-instance-path.sh` through the config root | `""`, or comma-separated repository names, each matching `^[A-Za-z0-9][A-Za-z0-9._-]*$`; a name designates the main checkout at `<claude_workspace_root>/<name>`, and the platform repository's entry also moves the install's per-user classes | `""` — shipped opt-in: setup and reconcile never write it; an absent, empty or blank value keeps every repository on today's paths, and each repository's entry is added by that repository's cutover change |

The host selectors — every row except `corpus_home` and `governed_homes` — are the seam onboarding writes operator choices into; `corpus_home` and `governed_homes` are placement choices: ADR-231 defines the release corpus and records where non-tracked data lives, and ADR-248 records the switch's grammar and designation rule. Finer-grained per-project relationship tuning lives in `platform-config.toml [relationship_mapping]` (below) and composes with — does not replace — these install-level selectors.

### `[methodology]` — methodology default

| Field | What it sets | Allowed values | Default |
|---|---|---|---|
| `default_delivery_approach` | the methodology a project starts from when it sets no `delivery_approach` of its own | the 8 archetypes: `Scrum` · `Kanban` · `XP` · `Waterfall` · `PRINCE2` · `SAFe` · `Hybrid` · `Custom` | `Scrum` |
| `default_work_item_kit` | the work-item kit a deployment tracks when a project sets no `work_item_kit` of its own | the `pack_id` of a pack authored with `role = "kit"` — not enumerated here, because which kits exist is deployment data | `""` (no kit selected) |

**The two fields are independent axes.** A deployment picks a methodology and a work-item kit separately; neither lookup reads the other's field, so changing one leaves the other's resolved value unchanged. Selecting no kit is an ordinary state — it is the arrangement that predates kits. The kit unit and its composition position are decided in [ADR-180](../core/ADRs/ADR-180-work-item-kit-first-class-unit.md), and selection and precedence are documented in [`core/packs/README.md`](../core/packs/README.md).

This is only the global default + resolver fallback. The enum, validation, and Custom block are canonical in [`core/schemas/project-schema.md`](../core/schemas/project-schema.md) and [`release/references/specs/methodology-parameterization-v1.md`](../release/references/specs/methodology-parameterization-v1.md). A project's own `delivery_approach` overrides this.

### `[automation]` — ambient-intake automation governor

| Field | What it sets | Allowed values | Default |
|---|---|---|---|
| `automation_level` | the single dial that governs how much the platform does on its own during ambient intake (scheduled transcript / email ingest + external-tracker sync) — a **ceiling**, not a switch: `effective = min(automation_level, per-action max)` | `off` ("Off" — proposes nothing) · `recommend` ("Brief me" — drafts/surfaces, you approve before any write) · `bounded_auto` ("Handle the routine" — auto-handles low-stakes routine within scope) | `recommend` |

A ceiling can only LOWER a per-action autonomy, never raise one. The irreducible Tier-0 set (financial / account-creation / security-permission / governance-file / cross-domain bridge / Stage 9 / Stage 12, plus RAID-Log closes) never unlocks at any level — canonical list in [`core/specs/autonomy-tiers.md`](../core/specs/autonomy-tiers.md) § Irreducible Human Tasks. **Enforcement posture:** advisory/soft today; the C5 PreToolUse hook lands in this release warn-mode-initial (reports, does not block), and the operator flips it warn→enforce after the shakedown window. Once flipped, the hook hard-blocks only the payload-detectable Tier-0 classes (governance-file + cross-domain bridge paths); the remaining irreducible classes stay operator-irreducible by convention. Canonical detail: the field comments in [`core/config/operator.toml.template`](../core/config/operator.toml.template).

### `[platform]` — legacy adapter selectors (deprecated alias)

| Field | Status | Notes |
|---|---|---|
| `work_board` | **DEPRECATED ALIAS** | Kept as a deprecation alias (no current reader); superseded by `[adapters].ticketing`. It ships in the template and `setup-workspace.sh` generates it into operator configs, so it is deprecated-not-removed to preserve a clean migration path. New consumers should read `[adapters].ticketing`. |
| `comms_platform` | active | Team-comms surface comms-writer defaults to. Values: `""` (none) · `slack` · `teams` · `email`. Default `""`. |

### `[paths]` — operator-instance data homes

Each field resolves an `<OPERATOR_INSTANCE_*_PATH>` token to an operator-local, git-ignored location: set = explicit override, empty = the canonical default under `${claude_workspace_root}/pmo-instance/`. The full token vocabulary + defaults are canonical in [`core/standards/depersonalization-spec.md`](../core/standards/depersonalization-spec.md) §4.

| Field | What it resolves | Default |
|---|---|---|
| `operator_instance_finops_store_path` | the Agent-FinOps runtime token-spend store (`usage.jsonl`) — per-session/per-subagent usage records the `finops-usage-extractor` skill writes; git-ignored operator-instance data (never commits on the public repo) | `${claude_workspace_root}/pmo-instance/finops` |

Other `[paths]` fields (`operator_instance_hub_state_path`, `…_evals_results_path`, etc.) follow the same override-or-default resolution; see the depersonalization-spec §4 vocabulary table for the complete set.

### Tracker organization binding

Each `[trackers.<id>]` block may carry an `organization` key beside `platform`, `identifier` and `scope`:

```toml
[trackers.work]
platform     = "jira"
identifier   = "PROJ"
scope        = "private"
organization = "org-a"   # the Organization record this tracker belongs to
```

| Field | What it sets | Allowed values | Default |
|---|---|---|---|
| `organization` | the Organization record this tracker belongs to ([`docs/organizations.md`](organizations.md)) | an `organization_id` that names a chain head | absent: the tracker is unbound |

- **When it matters.** With one Organization record or none, the binding changes nothing. With two or more, the scope-segregation filing guard refuses another organization's high-confidence protection entries bound for this tracker's `scope: private` destination, and fails closed (under enforce) when the tracker's organization cannot be placed: a value no record carries as its id, or `neutral`, at either scope, and an unbound tracker at a `scope: private` destination. At either scope it also refuses every filing to a tracker whose organization is closed or archived, whatever the text says.
- **The connector check.** A tracker's connector id is its `platform` value. `deploy.sh --check` Check 85 (`tracker-organization-policy`) reports, as advisory findings that never move the exit code, a bound tracker whose connector id is not in its organization head's `policy.allowed_connector_ids`, a binding to a superseded, closed or archived record, and an unbound tracker when two or more organizations exist. `allowed_connector_ids` draws from one connector-id set, defined at [`core/schemas/entity-field-schemas.md`](../core/schemas/entity-field-schemas.md) § 3.20 (the `policy` row): the tracker `platform` values (`github-issues`, `github-projects`, `jira`, `linear`, `asana`, `azure-boards`) and the non-tracker connectors `confluence`, `gdrive`, `sharepoint` and `smartsheet`. Check 85 checks tracker-bound connector ids only; the four non-tracker connectors are not checked. A policy with no `allowed_connector_ids` never reads as allowing, and an empty list allows nothing.
- **A trailing comment is allowed.** An unquoted `# …` after a value on a tracker line is a comment, so `organization = "org-a"   # employer` binds `org-a`.
- **Where the file is read from.** The filing guard and Check 85 read one file through one parser: `${PMO_PLATFORM_CONFIG_ROOT}/operator.toml` when `PMO_PLATFORM_CONFIG_ROOT` is set, else `~/.config/pmo-platform/operator.toml`. A config root that holds no `operator.toml` reads as no trackers configured. The served read and the migration harness, both below, use the same parser; the harness reads the folder its `--config-root` names.
- **Keep it out of tracked files.** An organization id can name a real company. The value lives only in this gitignored file, and neither the filing guard nor Check 85 prints it: Check 85 names a tracker by its position and connector id, and an organization by its relationship and lifecycle state. The served read prints no organization, and the migration harness prints none that it reads in this file.

### Adding the key to an existing tracker

With two or more organizations, give every tracker the key. Type the line yourself, or have the migration harness add it, which shows you the change first and can undo it:

```bash
python3 core/deploy/tools/migration-harness.py --root <projects folder> --config-root <config folder> \
  --set-tracker-organization <organization id> <tracker id> [<tracker id>...]
```

`<config folder>` is the folder that holds `operator.toml`, and `<tracker id>` is the `<id>` of a `[trackers.<id>]` block. The command previews: it names each tracker and the line its key goes in after, writes nothing, and ends with a plan digest. Run it again with `--apply --plan <digest>` to write, and keep the run id it prints. [Changing live data safely](organizations.md#changing-live-data-safely) describes applying, verifying and rolling back. One run keys trackers for one organization, and every run changes the same file. So with trackers in two organizations, check each run with `--verify <run-id>` before you start the next, and undo them newest first: once a later run is in the file, an earlier one no longer verifies or rolls back.

- **It adds a missing key and never changes one.** A tracker that carries the organization already stays as it is. One that carries another organization, or an empty key, is refused.
- **It refuses** an organization that no record carries, that is superseded or that is not active; a tracker the file does not hold, or holds twice; a tracker whose block has an array that does not end on the line it starts on, because the harness cannot tell where that block's keys end (put the array on one line, or move the block's other keys above it and add the `organization` line there by hand if it has none); and a file with a multi-line string, which the parser cannot tell from a key.
- **It refuses a config folder** that holds no `operator.toml`, or that lies inside the platform repository or the projects folder.
- **What it leaves.** A copy of the file as it was, `.operator.toml.pre-migration-<run-id>`, beside it. The run's journal and lock are in the projects folder.

### Served tracker read
<!-- design-artifact: flow-class=data-flow; name=served-tracker-read; depicts=core/hooks/lib/tracker-config.sh,core/deploy/tools/resolve-run-organization.py,core/deploy/tools/migration-harness.py -->

`tracker_config_emit_served` in `core/hooks/lib/tracker-config.sh` prints the trackers one run may use. It takes the exit code and the output line of the per-run resolver ([Which organization a run serves](organizations.md#which-organization-a-run-serves)) and applies that answer; it decides nothing about organizations itself. No consumer calls it yet: the filing guard and Check 85 read every block.

| The resolver's answer | Trackers printed | Status |
|---|---|---|
| One organization or none | every block | 0 |
| The organization this run serves | each block that names it, or an id it supersedes; a block with no key is left out | 0 |
| The organization this run serves, when no block in the file carries the key | none | 2: add the keys, as above |
| Any stop, such as two active organizations and none named | none | 1 |

Each printed row holds the tracker's `id`, `platform`, `identifier` and `scope`, separated by tabs, and never its organization.

| Step | Producer | Artifact | Consumer |
|---|---|---|---|
| 1 | you, or the migration harness with `--config-root` | `operator.toml`, with an `organization` key in each `[trackers.<id>]` block | the parser, `tracker_config_emit` |
| 2 | the parser | one five-column row for each block, its organization last | the served read, the filing guard, Check 85, and the harness when it plans and verifies |
| 3 | the per-run resolver, `resolve-run-organization.py` | its exit code and one ten-field answer line | the served read |
| 4 | the served read | the four-column rows this run may use, and a status | whatever calls it |

## 4. platform-config.toml fields (platform behavior)

> Canonical: [`core/schemas/platform-config-schema.md`](../core/schemas/platform-config-schema.md) + the field comments in [`core/config/platform-config.toml.template`](../core/config/platform-config.toml.template).

### `[bundling]`

| Field | What it tunes | Allowed values | Default | Calibration |
|---|---|---|---|---|
| `bundle_doctrine_frame` | the bundle-composition frame release-planner applies | frame ids per [`bundle-composition-doctrine.md § 1`](../release/references/standards/bundle-composition-doctrine.md): `F1` (SAFe Feature-Slicing + Vertical Slice) + surveyed alternatives | `F1` | — |
| `release_size_target_pts` | the story-points band the bundle size-check evaluates against | a `"low-high"` range string | `15-25` | CALIBRATE-AFTER-3 |

### `[release_class]`

| Field | What it tunes | Allowed values | Default |
|---|---|---|---|
| `default_release_class` | the class applied when a milestone has no explicit `## Release Class` H2 | the CLOSED 4-value enum per [`release-class-taxonomy.md`](../release/references/specs/release-class-taxonomy.md): `routine` · `novel` · `cross-cutting` · `hotfix` | `novel` |

### `[relationship_mapping]`

| Field | What it tunes | Allowed values | Default |
|---|---|---|---|
| `source_systems` | which external system(s) are active relationship sources | comma-separated system ids (per the active `[adapters]` selectors) | `github` |
| `maintenance_posture` | relationship round-trip posture | `read-only` · `one-way-push` · `two-way-round-trip` | `read-only` |
| `type_mapping_overrides` | canonical→native relationship-type deviations | a TOML table; `{}` = none | `{}` |

### `[calibration]`

| Field | What it tracks | Allowed values | Default |
|---|---|---|---|
| `releases_since_calibration` | releases accrued toward a CALIBRATE-AFTER-3 re-calibration | non-negative integer | `0` |

### `[failure_mode_detectors]`

Operator/portfolio-specific threshold seeds for the `pmo-qa-auditor` Failure-Mode Detector Battery. Only two detectors read a config threshold; the other six carry their thresholds inline. Canonical detector definitions: `core/skills/pmo-qa-auditor/references/failure-mode-detectors.md`.

| Field | What it tunes | Allowed values | Default |
|---|---|---|---|
| `concurrency_ceiling` | the max sustainable count of concurrent active workstreams above which detector **D6** (breadth burnout) fires (in conjunction with a depth-metric decline) | a positive integer | `5` |
| `walk_back_rate_floor` | the walk-back / retraction rate floor above which detector **D8** (trust erosion) fires | a decimal in `[0.0, 1.0]` | `0.15` |

### `[progressive_rollout]`

Persistence surface (LOCATION + FORMAT only) for the `release-executor` progressive-rollout outcome-log. The behavioral contract is canonical in `release/skills/release-executor/references/progressive-rollout.md`.

| Field | What it tunes | Allowed values | Default |
|---|---|---|---|
| `rollout_log_dir` | directory (repo-relative) where per-rule rollout-logs are written | a repo-relative directory path | `core/hooks` |
| `rollout_log_filename_pattern` | per-rule rollout-log filename pattern (the `<rule-id>` placeholder is replaced with the emitting rule/gate id) | a filename pattern with the `<rule-id>` placeholder + `.jsonl` | `<rule-id>-rollout-log.jsonl` |
| `rollout_log_format` | on-disk log format (append-only JSON Lines) | `jsonl` | `jsonl` |

### `[spoke_runtime]`

The **single canonical, operator-discoverable edit surface** for hub-spawned-spoke model + effort posture. Change the default spoke model here (one edit, one place), then run `./deploy.sh --check` to confirm no drift across consumers (Check 27).

| Field | What it tunes | Allowed values | Default |
|---|---|---|---|
| `default_spoke_model` | the default model for **subagent-path** spoke work (Agent-tool subagents; inherited via agent-definition frontmatter). The canonical entry point for the spoke-model default. | `sonnet` · `opus` · `haiku` | `opus` |
| `chip_model` | the model the hub injects into `spawn_task` **chip-path** prompts (chips do not inherit; normally equal to `default_spoke_model`, a separate knob only so the two spawn classes stay independently tunable) | `sonnet` · `opus` · `haiku` | `opus` |

**Effort posture is a pointer, not a field.** Effort is MAX for all spoke work per the immutable model-preference directive; the section stores no `effort` value (a stored value would shadow that directive and drift). To change effort, change the directive. **Per-stage model overrides** live in the companion `core/config/allowlists/agents-model-overrides.txt` (`<agent-name> <model>` per line), read by Check 27 alongside this default.

### `[security_hooks]`

Master activation for the `core/hooks/block-*` PreToolUse hook layer. **Opt-in, default OFF:** a fresh public clone imposes no *workflow* guards until the operator opts in — at install (`docs/scripts/setup-workspace.sh` prompts, default OFF) or by setting `master_enabled` here. The durable value lives in the individual-tier XDG file `~/.config/pmo-platform/platform-config.toml`, which `update.sh` never overwrites, so the choice survives version upgrades. Read by `core/hooks/lib/master-enable.sh`; precedence inside each hook is `CLAUDE_HOOK_BYPASS` → `master_enabled` → per-hook `.mode` → rule.

**Security scope (D-R9).** Master-OFF governs the **workflow-class** hooks only (`block-draft-files`, `block-external-seam-shape`, `block-fragile-refs`, `block-fs-boundary`, `block-mcp-writes`, `block-skill-direct-edit`, and the mode-gated ceiling of `block-autonomy-ceiling`). The **security/floor-class** hooks (`block-credential-reads`, `block-destructive`, `block-rm-prefer-trash`, `block-egress`, `block-gh-path-leak`, `block-org-write-guard`, `block-scope-segregation`, `block-shell-injection`) plus the `block-autonomy-ceiling` Tier-0 floor and `git-pre-commit-pii` ALWAYS enforce and are never silently disabled by master-OFF — public-surface security is paramount (a silently-disabled egress/PII guard → an irreversible leaked commit/PR). `CLAUDE_HOOK_BYPASS` remains the per-session, audit-logged escape.

| Field | What it tunes | Allowed values | Default |
|---|---|---|---|
| `master_enabled` | whether the **workflow-class** `block-*` hooks are active. `false` = a fresh clone's workflow hooks are inert (opt-in); security/floor-class hooks enforce regardless | `true` · `false` | `false` |
| `security_class_master_optout` | explicit, logged operator acknowledgment that the security/floor-class hooks may ALSO go inert under `master_enabled = false` — a public-surface-safety downgrade. Never silently defaulted true | `true` · `false` | `false` |

### `[git_release_automation]`

Capability switches for git-native release automation. **All three default OFF**, and the capability is inert on any install that has not opted in.

| Field | What it tunes | Allowed values | Default |
|---|---|---|---|
| `review_process_integration` | whether release automation participates in the review process (reviewer assignment, review-state transitions) | `true` · `false` | `false` |
| `ci_auto_resolve` | whether release automation auto-resolves CI outcomes rather than surfacing them for operator action | `true` · `false` | `false` |
| `comment_auto_resolution` | whether release automation auto-resolves review comments rather than leaving them for the operator | `true` · `false` | `false` |

**Two facets are ALWAYS ON and have no key here — deliberately.** Feature-branch creation timing + naming, and PR statusing (draft on create → ready at the Stage-9 gate), fire whenever the git-based path is detected and expose no dial. Their absence from the table above **is** the non-toggleable declaration: there is no `branch`- or `status`-named key to set, so there is nothing to turn them off with.

**Absent config resolves OFF from an in-code constant, not from this template.** An absent `platform-config.toml`, an absent `[git_release_automation]` section, an absent key, an empty value, and any non-boolean value all resolve to OFF. Only the literal `true` turns a toggle on. This matters more than it looks: the runtime `platform-config.toml` does **not** exist on a stock install, so the shipped template default never reaches a consumer on its own — the constant in `release/tools/lib/platform-toggle.sh` is what makes an install that never received the file behave identically to a fresh install with everything off.

**Where you can set these: 2 rungs, not 5.** Set a value in the global template (a governed Track A change) or in your individual `~/.config/pmo-platform/platform-config.toml` (Track B). The portfolio / program / project rungs do not apply — the fact being configured is platform-scoped (one release pipeline per install), not per-portfolio or per-project.

**Off the git-based path, everything here is a silent no-op.** The git-based path is detected as: the release working tree is a git work tree, AND `operator.toml` `[adapters].repo_host` resolves `github`, AND `[adapters].ai_tool` resolves `claude-code`. When the predicate is false, every facet — toggled and always-on alike — does nothing: no action, no warning, no error, and no non-zero exit. Note that `[adapters]` is now **delivered** into a stock runtime `operator.toml` (it was absent before the declared-schema work; an existing config gains it on the next update or reconcile). Both keys ship their documented defaults (`github` / `claude-code`), which are also the only shipped values, so the predicate still reduces in practice to the work-tree clause alone — the difference is that the values are now readable in the operator's own config rather than resolved from a fallback. The two adapter clauses are a forward host-agnosticism seam, not a live three-way test.

**Not related to `[automation].automation_level`.** That dial (in `operator.toml`, § 3 above) is the autonomy *ceiling*; these are capability *switches*. Turning one on never raises the ceiling — an action stays clamped by `min(automation_level, per-action max)` — so no toggle here can authorize something `automation_level` forbids. Different files, different readers, and no shared key name or key prefix.

### `[behavioral_regression]`

The pass-rate floor the behavioural-regression corpus must hold. This is the **single numeric home** for that floor — what the number *means* lives in `release/ADRs/ADR-183-behavioral-regression-floor-and-major-release-binding-boundary.md` and `core/standards/regression-checks.md`, which name it by role and never restate its magnitude. Change it here, in one place, and nothing else needs editing.

| Field | What it tunes | Allowed values | Default | Calibration |
|---|---|---|---|---|
| `pass_rate_floor` | the pass rate the corpus at `core/disciplines/evals/behavioral-regression/` must hold for the gate to report green | a decimal in `[0.0, 1.0]` | `1.00` | CALIBRATE-AFTER-3 |

**Why the default is `1.00` rather than the `0.90` of the other rate floor.** A regression corpus's members are must-hold assertions — any failing scenario *is* a regression, by the corpus's own definition — so a sub-1.0 floor is a standing regression budget you may draw on forever while staying green. A genuinely known-open defect is carried instead as an expected-FAIL assertion in the corpus, which holds the rate at the floor while keeping the exception named in every run and retirable when it is fixed.

**How the value reaches the gate.** The workflow reads this field and passes it to the scenario runner as `--fail-under`; the runner performs the comparison and sets its exit code; the gate consumes **only** that exit code and never parses the report. A consumer that cannot resolve the field must fail closed — read as zero, a floor satisfies every comparison and the gate would report green forever.

### `[cost_unit]`

The calibrated values of the release cost unit — weekly points of one account's shared all-models weekly allowance, counted once per API response within a transcript file and reported as a (low, high) pair. This is the **single numeric home** for those values: what they *mean*, and when one may move, lives in the cost-unit decision record (`release/ADRs/`, slug `release-graph-cost-unit`), which names them by role and never restates their magnitude. Every tool that states a cost in weekly points gets it from the FinOps measurement layer's single conversion, which reads this section.

| Field | What it tunes | Allowed values | Default | Calibration |
|---|---|---|---|---|
| `cache_read_weight_low` | the cache-read weight at the low end of its bracket, where the meter readings point | a decimal > 0, below the high end | `0.0075` | CALIBRATE-AFTER-3 |
| `cache_read_weight_high` | the cache-read weight at the high end, the API list-price ratio | a decimal above the low end, at most `1.0` | `0.10` | CALIBRATE-AFTER-3 |
| `tokens_per_weekly_point_low` | weighted tokens per weekly point (`K`) at the low end | a positive integer | `3940000` | CALIBRATE-AFTER-3 |
| `tokens_per_weekly_point_high` | `K` at the high end | a positive integer | `12390000` | CALIBRATE-AFTER-3 |
| `cache_write_5m_weight` | the price-relative weight of a five-minute cache write (and of an untiered one) | a decimal > 0 | `1.25` | CALIBRATE-AFTER-3 (an assumption, not fitted) |
| `cache_write_1h_weight` | the price-relative weight of a one-hour cache write | a decimal > 0 | `2.0` | CALIBRATE-AFTER-3 (an assumption, not fitted) |
| `output_weight` | the price-relative weight of an output token, thinking included | a decimal > 0 | `5.0` | CALIBRATE-AFTER-3 (an assumption, not fitted) |
| `calibration_model` | the model the current `K` values were fitted on, which every draw multiplier is relative to | a model id, or empty | `""` | set by a calibration revisit |
| `model_draw_multipliers` | per model: its draw per weighted token relative to the calibration model's | an inline table, quoted model id → decimal > 0 | `{}` | set from a recorded probe |
| `model_weekly_windows` | per model: the weekly window or windows its usage moves — `all-models` and/or `model-specific` | an inline table, quoted model id → comma-separated string | `{}` | set from a recorded probe |

**Every figure is a pair.** The low end uses the low weight with the low `K`, the high end the high weight with the high `K`; a single number, a midpoint, or one end's weight with the other's `K` is not a figure in this unit.

**An absent per-model entry means unprobed, not free.** A model with no entry in the two tables uses the shared values above and its figures carry the unprobed label. While `calibration_model` is empty — the shipped state, because the authoring calibration recorded no per-model split — every model's figures carry that label.

**Where you can set these: 2 rungs, not 5.** The calibration is per plan and per account, so the values resolve from the global template (a governed Track A change) or from your individual `~/.config/pmo-platform/platform-config.toml` (Track B) — the place to put your own calibration if your plan differs. The portfolio, program and project rungs do not apply.

**Unresolvable means UNRESOLVED.** A consumer that cannot resolve one of the seven numeric values here (both ends' cache-read weight and `K`, and the three price-relative weights) yields an unresolved figure that names the field — never zero and never a built-in constant, because a zero `K` divides by zero and a zero weight erases a token type from every figure. The calibration model and the per-model axis are optional by design: absent reads as "none named" / "none probed", which is their documented meaning, not a substituted value.

### `[quality_share_band]`

The band the standing quality initiative's share of shipped items is judged against, the rule that counts the share, and the window it is judged over. This is the **single home** for those values: `core/specs/label-taxonomy.md` declares the initiative standing and governed by this band and names this section by role, and the method that reads it is `release/references/standards/release-velocity-tracking.md` § 7b. Every Stage 13 close records a reading against it (`stage-13-close.md` Phase A14.2).

| Field | What it tunes | Allowed values | Default | Calibration |
|---|---|---|---|---|
| `counted_label` | the label whose shipped items the band counts | a namespaced label (`prefix:value`) that exists on the repository | `"project:platform-quality"` | revisited at the re-set |
| `scaffolding_label` | the label marking stage scaffolding, excluded from every count | a label name | `"sub-task"` | revisited at the re-set |
| `bug_type_label` | the label typing an item as a bug, for the count reported beside the share | a label name | `"type:bug"` | revisited at the re-set |
| `share_floor` | the lowest share inside the band | a decimal in `[0.0, 1.0]`, not above the ceiling | `0.15` | CALIBRATE-AFTER-3 |
| `share_ceiling` | the highest share inside the band | a decimal in `[0.0, 1.0]`, not below the floor | `0.35` | CALIBRATE-AFTER-3 |
| `window_releases` | how many closed releases the band is judged over, the closing release included | a positive integer | `5` | CALIBRATE-AFTER-3 |
| `judged_on` | which aggregate the band is judged on; the other is printed beside it and triggers nothing | `pooled` · `mean-of-shares` | `"pooled"` | revisited at the re-set |
| `values_set_at` | the release the current values took effect at | a release milestone slug | `"obligation-runners-declared"` | moved by each re-set |

**An edge is inside the band.** A share exactly at the floor or the ceiling reads in band. The reading compares exact fractions, never its rounded display.

**Unlabelled items stay in the denominator.** They are reported beside the share as their own count, together with bug-typed items carried under another initiative label, so the counted label's under-count stays visible.

**The window follows merge order.** It is the closing release and the releases merged before it that carry a release-log row. A release merged before it whose row has not landed yet makes the reading `NOT-EVALUATED` instead of a shifted window.

**Where you can set these: 2 rungs, not 5.** The global template (a governed Track A change), or your individual `~/.config/pmo-platform/platform-config.toml` (Track B) under a `[quality_share_band]` section header in that file. The reader is section-aware, so a value placed under `[overrides]` is not read. The record names the rung each value came from, so an individual override is never silent.

**Unresolvable means NOT-EVALUATED.** A value absent at both rungs, or out of range, gives a `NOT-EVALUATED` reading naming the field — never a built-in band.

## 5. Consumer examples (how the platform reads these)

The wired examples, enumerated rather than totalled — the list grows as fields are added, and a stated count goes stale on the day a release adds one:

1. **`bundle_doctrine_frame` → release-planner.** release-planner Mode A resolves `bundle_doctrine_frame` at session start and anchors bundle-composition to that frame; Mode B persists the resolved frame into the release plan's `## Summary`.
2. **`default_release_class` → release hub.** The hub resolves `default_release_class` as the fallback when a milestone description carries no `## Release Class` H2.
3. **`default_delivery_approach` → methodology fallback.** A project with no `delivery_approach` set resolves to the global `default_delivery_approach` (instead of the old implicit "sprint-centric Agile" default).
4. **`default_work_item_kit` → work-item-kit fallback.** A project with no `work_item_kit` set resolves to the global `default_work_item_kit`; when neither rung sets it, no kit is selected and the deployment tracks exactly the kinds its archetype pack declares.

## 6. See also

- [`core/schemas/platform-config-schema.md`](../core/schemas/platform-config-schema.md) — canonical field schema (type / allowed-values / default / calibration / consuming-surface / cutover-SHA).
- [`core/governance/OPERATIONS.md § Platform-Config Resolution Protocol`](../core/governance/OPERATIONS.md) — the 5-rung resolver, fallback, and Track A/B governance.
- [`core/ADRs/ADR-022-platform-config-vs-operator-toml-split.md`](../core/ADRs/ADR-022-platform-config-vs-operator-toml-split.md) — the operator.toml vs platform-config.toml split decision.
- [`core/config/operator.toml.template`](../core/config/operator.toml.template) · [`core/config/platform-config.toml.template`](../core/config/platform-config.toml.template) — the two surfaces themselves.
