---
title: Check workspace, config and operator-instance surfaces (Checks 4, 8, 9, 11, 30, 33, 36, 40, 70, 77, 78, 85)
purpose: Assert that the surfaces a deploy lays down beside the repository — governance files, the rules mirror, session paths, harness artifacts, config instances, the memory store and the touchpoint inventory — are present, in sync and inside their budgets
type: reference
status: ACTIVE
reversibility: CHEAP / Confidence HIGH
flow_class: agent-process
depicts: [core/deploy/deploy.sh, core/deploy/tools/check-operator-toml-schema.sh, core/deploy/tools/check-mirror-pair-parity.py, core/deploy/tools/check-rules-budget.py, core/hooks/lib/tracker-config.sh, core/deploy/tools/resolve-path-organization.py, core/rules/harness-deployment.md]
id: check-workspace-config-surfaces
level: L3
universe: engineering-harness
parent: run-check-suite
precedes: [check-corpus-conventions]
triggered_by: [run-check-suite]
actors: [script:deploy.sh, operator, external:repo-host]
owner: operator
lens_status: unobserved
last_verified_commit: 7fae37579a54714fa6c56f469ab067b389219ad6
pack_version: 2
---
# Check workspace, config and operator-instance surfaces (Checks 4, 8, 9, 11, 30, 33, 36, 40, 70, 77, 78, 85)

## Summary

This family reads what lives outside the tracked skill tree: the governance files at their canonical paths, the
deployed rules mirror and every holder of its path set, the canonical session-path artifacts, harness artifacts and
slash commands, the platform-config and operator-config surfaces, the auto-memory entries tied to corpus homes, the
touchpoint inventory, the deployed rules set's byte budget, and each tracker's organization binding against that
organization's connector policy. Two members are dormant — Check 11's harness roster
is empty and the harness tree Check 30 reads is absent, so each skips and asserts nothing — and the lifecycle index
records them as parked with their reactivation anchors. Checks 77 and 78 are the family's pre-merge members: the
workflow that runs `--check-required-subset` calls their verdict functions again on every pull request. Check 85
is advisory by construction: no emit under its id can move the exit code. Its
[ICOM](/core/process-catalog/definitions/pack.json) table (inputs, controls, outputs, mechanisms)
follows.

## ICOM

| Inputs | Controls | Outputs | Mechanisms |
|---|---|---|---|
| The deploy root's governance files and rules mirror; the mirror-pair set declaration and its holders; the install path's session-path artifacts; the harness and commands trees; the platform-config template and instance; the operator-config declaration, template and live instance; the auto-memory store and the host issues it cites; the touchpoint inventory instance; the admitted rules set; the operator config's `[trackers.<id>]` blocks and the Organization records under the operations root | Always-enforce for Check 4, Check 11 (vacuous) and Check 70's parity arms; a per-check mode with a `warn` default for Check 70's schema arm and for Check 85, whose every emit is advisory; the shared `deploy-check.mode` for the rest; the lifecycle registry's dormant dispositions; the rules-corpus admission standard's byte ceiling | `OK` / `MISSING` / `DRIFT` / `FAIL` / `WARN` / `SKIP` / `N/A` / `NOT-EVAL` / `INFO` / `CTRL` / `DENOM` / `ADVISORY` lines; `ISSUES` increments; warn-log rows under each warn-mode check's keys | Inline bash in `cmd_check` with diff; the operator-config schema script; the mirror-pair parity and rules-budget primitives (shared with the pre-merge runner); host reads for Check 36; the filing guard's tracker parser and the organization resolver for Check 85 |

## Flow

```mermaid
flowchart TD
    start([cmd_check reaches the family]) --> gate{DEPLOY_CHECK_MODE off?}
    gate -->|off: all but 4 11 skip| next([next family])
    gate -->|on| pop{Population present?}
    pop -->|empty: 11 harness roster, 30 commands tree| skip[/SKIP line, dormant/]
    pop -->|yes| run[Read the surface and compare to source]
    run --> f{Finding?}
    f -->|no| ok[/OK line/]
    f -->|yes, 4 11 70-parity| fail[/FAIL line; ISSUES++/]
    f -->|yes, 85| adv[/ADVISORY line; warn-log row; no ISSUES++/]
    f -->|yes, others| mode{resolved mode}
    mode -->|enforce| fail
    mode -->|warn| warn[/WARN line; warn-log row/]
    skip --> next
    ok --> next
    fail --> next
    warn --> next
    adv --> next
    classDef automated fill:#D4EDDA,stroke:#28A745,color:#155724;
    classDef gate fill:#FFF3CD,stroke:#FFC107,color:#856404;
    class run automated;
    class gate,pop,f,mode gate;
```

## Steps

| Step | Action | Actor | Inputs → outputs (shape) | Controls | Mechanism | Harness | Model need | Source |
|---|---|---|---|---|---|---|---|---|
| verify-governance-presence | Check 4 — Governance presence | script:deploy.sh | the governance files at their canonical paths → verdict lines OK/MISSING; ISSUES++ at 2 site(s) | C-122: code-enforce | inline bash in `cmd_check` | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L9094)<!-- source-anchor: line=9094; fp=eff7dc7d678fcd35 --> |
| verify-session-path-freshness | Check 8 — Canonical-session-path freshness | script:deploy.sh | the deployed canonical-session-path artifacts against source → verdict lines SKIP/OK; warn keys `canonical-session-path` | C-127: code-warn | inline bash in `cmd_check` | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L10091)<!-- source-anchor: line=10091; fp=a082f0850e283215 --> |
| verify-mirror-pair-sync | Check 9 — Mirror-pair sync (source to workspace) | script:deploy.sh | each declared mirror pair: byte identity and, on a deployed workspace, existence → verdict lines OK/NOT-EVAL/SKIP; warn keys `mirror-sync`, `mirror-undeclared-entry`, `operations-ssot` | C-128: code-warn | inline bash in `cmd_check` | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L10124)<!-- source-anchor: line=10124; fp=86a3d34b8fe3ad96 --> |
| verify-harness-sync | Check 11 — Harness sync (dormant: empty roster) | script:deploy.sh | each registered harness artifact's runtime copy (the roster array is empty) → verdict lines SKIP/FAIL/DRIFT/WARN/OK; ISSUES++ at 7 site(s) | C-130: code-enforce (vacuous) | inline bash in `cmd_check` | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L10386)<!-- source-anchor: line=10386; fp=1b3f7cdc38a794c1 --> |
| lint-slash-command-quoting | Check 30 — Slash-command quoting lint (dormant) | script:deploy.sh | pmo-authored slash commands under the harness commands tree (the harness tree is absent) → verdict lines SKIP/OK; warn keys `slash-command-quoting` | C-150: code-warn | inline bash in `cmd_check` | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L13374)<!-- source-anchor: line=13374; fp=b0124c15ce935988 --> |
| verify-platform-config-surface | Check 33 — Platform-config surface integrity | script:deploy.sh | the platform-config template and instance surfaces → verdict lines OK; warn keys `platform-config-surface` | C-155: code-warn | inline bash in `cmd_check` | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L14036)<!-- source-anchor: line=14036; fp=6aef9d72439cc35d --> |
| detect-memory-corpus-tie-drift | Check 36 — Memory-to-corpus tie-drift | script:deploy.sh | auto-memory entries tied to corpus homes, read against the host, and the operator config's tracker blocks against the closed key set `{id, platform, identifier, scope, organization}` → verdict lines SKIP/N/A/INFO/OK; warn keys `memory-corpus-tie-drift` | C-158: code-warn | host read via `gh auth`, `gh issue` | file-and-shell-tools, git-and-gh-cli | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L14297)<!-- source-anchor: line=14297; fp=62e3c36b4fa76319 --> |
| validate-touchpoint-inventory | Check 40 — Touchpoint-inventory structural validation | script:deploy.sh | the touchpoint-inventory instance → verdict lines SKIP/OK; warn keys `touchpoint-schema` | C-162: code-warn | inline bash in `cmd_check` | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L14915)<!-- source-anchor: line=14915; fp=66d0315faa68020b --> |
| verify-operator-toml-schema | Check 70 — operator.toml declared-schema conformance | script:deploy.sh | the operator-config declaration, template and registry (parity arms) plus the live instance (schema arm) → verdict lines FAIL/CTRL/DENOM/WARN/OK; ISSUES++ at 5 site(s); mode resolved per check (`operator-toml-schema`) | C-190: code-enforce (parity arms) / code-warn (schema arm) | [check-operator-toml-schema.sh](/core/deploy/tools/check-operator-toml-schema.sh) | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L17899)<!-- source-anchor: line=17899; fp=3f4eb436668e54f6 --> |
| verify-mirror-pair-path-set-parity | Check 77 — Mirror-pair path-set parity | script:deploy.sh | every marker-registered holder of the mirror-pair source set → verdict lines OK; warn keys `mirror-pair-parity` | C-197: code-warn | `_c77_compute_verdict` over [check-mirror-pair-parity.py](/core/deploy/tools/check-mirror-pair-parity.py) | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L18655)<!-- source-anchor: line=18655; fp=94a7e232b4fd9688 --> |
| verify-rules-corpus-budget | Check 78 — Rules-corpus admission and byte budget | script:deploy.sh | the deployed rules set: byte ceiling and admission frontmatter → verdict lines OK; warn keys `rules-budget` | C-198: code-warn | `_c78_compute_verdict` over [check-rules-budget.py](/core/deploy/tools/check-rules-budget.py) | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L18705)<!-- source-anchor: line=18705; fp=2bc74874c168851f --> |
| verify-tracker-organization-policy | Check 85 — Tracker organization policy | script:deploy.sh | the operator config's `[trackers.<id>]` blocks, each tracker's `organization` binding resolved to its chain head, and that head's `policy.allowed_connector_ids` → verdict lines OK/INFO/ADVISORY/NOT-EVAL; warn keys `tracker-organization-policy`; mode resolved per check (`tracker-organization-policy`); never ISSUES++ | C-461: code-warn | `_c85_compute_verdict` over [tracker-config.sh](/core/hooks/lib/tracker-config.sh) and [resolve-path-organization.py](/core/deploy/tools/resolve-path-organization.py) | file-and-shell-tools | XS/none/read/scriptable/batch | [deploy.sh](/core/deploy/deploy.sh#L20068)<!-- source-anchor: line=20068; fp=aaf3c2001aa04d52 --> |

## Step profile

| Field | Value |
|---|---|
| Deterministic steps | 12 of 12 (determinism `scriptable`, counted from the Steps table) |
| Judgment steps | 0 |
| Harness features relied on | file-and-shell-tools, git-and-gh-cli (Check 36's host read) |
| Context read | XS (under 2k tokens) |

## Evidence

| Lens | Source | Observation | Label |
|---|---|---|---|
| designed | [`core/deploy/deploy.sh`](/core/deploy/deploy.sh), the twelve check blocks in `cmd_check` and the lifecycle index in `cmd_check_lifecycle`; [`core/rules/harness-deployment.md`](/core/rules/harness-deployment.md) § Drift Check Semantics | Check 11 is specified against the harness roster and Check 9 against the single mirror-pair declaration; the lifecycle index parks 11 and 30 as DORMANT with auto-reactivation on a non-empty roster or commands tree | [SOURCE] |
| built | [the controls register](/core/process-catalog/definitions/controls-register.tsv), C-122, C-127, C-128, C-130, C-150, C-155, C-158, C-162, C-190, C-197, C-198, C-209, C-461; [`deploy-check-ci.yml`](/.github/workflows/deploy-check-ci.yml); [`deploy-check-ci.enforce`](/.github/deploy-check-ci.enforce) | the register classes Check 11 `code-enforce (vacuous)` — enforcing code over an empty population; Checks 77 and 78 are two of the four members of the pre-merge `--check-required-subset` roster (C-209), which the workflow declares required and whose committed sentinel reads `enforce`; at deploy time the two stay on the shared warn dial, independent of that sentinel; the register classes Check 85 `code-warn` and states it ADVISORY ONLY, never enforce-capable | [SOURCE] |
| executed | no measure — what would show which members fire at deploy time is the deploy-check warn log, where each warning arm appends its row. | No measure in the measures register reads the warn log | [SOURCE] |
| executed | measure `workflow-runs-deploy-probes` — [workflow-run-history.py](/core/deploy/tools/process-catalog-measures/workflow-run-history.py) (population: every run of each named workflow created in the trailing window, read in slices and verified against the host's total for each slice) · [`deploy-check-ci.yml`](/.github/workflows/deploy-check-ci.yml) | The measure reports, per named workflow, its run total and its runs by conclusion. The workflow runs `--check-required-subset` on every pull request, and that command calls the verdict functions of Check 77 and Check 78 among its members. No workflow named on this page runs the other steps, so the page reads `unobserved`. covers: `verify-mirror-pair-path-set-parity`, `verify-rules-corpus-budget` | [SOURCE] |

## Navigation

<!-- nav:begin -->
Up: [run-check-suite](run-check-suite.md) · Previous: [check-skill-corpus-integrity](check-skill-corpus-integrity.md) · Next: [check-corpus-conventions](check-corpus-conventions.md)
<!-- nav:end -->

## Sources

- [`core/deploy/deploy.sh`](/core/deploy/deploy.sh) — the twelve check blocks, the mode-file resolution block and the lifecycle index
- [`check-operator-toml-schema.sh`](/core/deploy/tools/check-operator-toml-schema.sh), [`check-mirror-pair-parity.py`](/core/deploy/tools/check-mirror-pair-parity.py), [`check-rules-budget.py`](/core/deploy/tools/check-rules-budget.py), [`tracker-config.sh`](/core/hooks/lib/tracker-config.sh), [`resolve-path-organization.py`](/core/deploy/tools/resolve-path-organization.py) — the primitives
- [`core/rules/harness-deployment.md`](/core/rules/harness-deployment.md) — the harness roster and the Check 9 / Check 11 drift semantics
- [`core/process-catalog/definitions/controls-register.tsv`](/core/process-catalog/definitions/controls-register.tsv) — C-122, C-127, C-128, C-130, C-150, C-155, C-158, C-162, C-190, C-197, C-198, C-209, C-461
- [`.github/workflows/deploy-check-ci.yml`](/.github/workflows/deploy-check-ci.yml), [`.github/deploy-check-ci.enforce`](/.github/deploy-check-ci.enforce) — the pre-merge subset's workflow, whose run history the executed row reads, and its sentinel
