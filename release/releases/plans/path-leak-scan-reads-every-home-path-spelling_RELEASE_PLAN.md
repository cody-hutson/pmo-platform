---
title: Release Plan — path-leak-scan-reads-every-home-path-spelling (the path-leak scanner reads the hyphen-encoded home-path spelling)
type: release-plan
plan_type: release
status: EXECUTING
release: versioned (bump-class patch on the latest shipped release at the claim; the concrete number binds only at the Stage-12 atomic claim)
milestone: path-leak-scan-reads-every-home-path-spelling
release_class: hotfix
reversibility: CHEAP / Confidence HIGH — one regex constant and its self-test fixtures, one new test-only hook suite, and two documentation hunks, on one branch, one pull request and one merge. A single-PR revert restores the slash-only class; a hook refresh then re-deploys the reverted primitive. A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `path-leak-scan-reads-every-home-path-spelling`

**Milestone:** `path-leak-scan-reads-every-home-path-spelling` (milestone 453). One card: **#8135** (bug, P2, `size:S`, cluster security) — the shared path-leak scanner passes a username written in the hyphen-encoded home-path form. The Stage-4 planning sub-task **#9591** carries the approved plan and the Stage-4 plan gate's Decision Recorded. The Stage-5 design is on **#9602**: the design, the independent adversarial review, the design addendum (which supersedes the design where they differ) and the hub's Stage-5 Decision Recorded. The Stage-6 Engineering sub-task is **#9603**. This file is Engineering Commit 0.

**Version identity:** **versioned** — bump-class **`patch`**, `patch_base` = the latest shipped release at the Stage-12 claim. The concrete number binds only at the Stage-12 atomic claim: the branch and this file stay slug-primary while in flight, and the Header **Version** cell carries the double-brace release-version placeholder, which this file reproduces in that cell only. The rule-computed next-free at Engineering Commit 0 is recorded in § Commit-0 Version Re-Verify Record.

**Topology:** D-C **SINGLE** — one release branch, `release/path-leak-scan-reads-every-home-path-spelling`; one pull request opened in **draft**; one merge into `main`.

**Concurrency posture:** **P0 fully serial** — Commit 0, then Commits 1 to 4 in order. Force-push, `--force-with-lease` included, is not used on the shared branch.

**Release class:** `hotfix`; Stage 9 review depth **Standard**.

> **Provenance and precedence.** This file transcribes the Stage-4 Release Planning output on #9591 and is amended, in order, by: the Stage-4 plan gate's Decision Recorded (operator); the Stage-5 design on #9602; the Stage-5 design addendum, which supersedes the design where they differ and carries the final constant, File Change Matrix, commit sequence, acceptance-criterion set and Stage-7 plan; and the hub's Stage-5 Decision Recorded. Where the plan and a later record differ, the later record wins, and each change is recorded in § Deviation Log. Every thread comment consumed is authored by the repository owner (Comment-Ingestion Trust Boundary).
>
> **Quoting rule (R7, binding from Commit 2 onward).** This file quotes the hyphen-encoded spelling only in placeholder form — `-Users-<name>-…`, `-home-<word>`, `<word>--home-<word>`, and the root-prefixed forms such as `-mnt-c-Users-<name>-…` — because once the widened class lands, a concrete spelling in any tracked file or public post is itself a finding.

---

## Header

| Field | Value |
|-------|-------|
| **Version** | {{RELEASE_VERSION}} |
| **Bump Class** | patch — the durable determination (D-Version, a recorded determination at the Stage-4 gate): a behavioral correction to a shipped release, shipped alone as a hotfix of it, per the Bump-Class Selection Guide's `patch` row, which applies on operator direction; the operator directed it at the plan gate. `patch_base` is the latest shipped release at the Stage-12 claim. The concrete number binds at the Stage-12 atomic claim |
| **Date Created** | 2026-12-11 (Friday, UTC) |
| **Release Manager** | Agent-assisted (release-hub, spawned Stage 6 Engineering spoke) |
| **Status** | Executing — Stage 6 Engineering: Engineering Commit 0 (this file) |
| **Branch** | `release/path-leak-scan-reads-every-home-path-spelling` |
| **PR** | opened in **draft** at Stage 6, after this commit |
| **Milestone** | `path-leak-scan-reads-every-home-path-spelling` |

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-11, domain: software }`

Rationale (the Stage-4 Mode-B classification, carried unchanged at Stage 5): every File Change Matrix path is an internal platform artifact, so the release is sourcing-exempt. The dominant change class is shell tooling plus a shell test suite (`software`); the two documentation hunks restate the tool's own shape.

## Commit-0 Version Re-Verify Record

### Version half (steps 1–3, pre-write)

1. `git fetch --tags origin` and `git fetch origin main` at Commit 0. `origin/main` is still `fb8f9fe37`, the Stage-4 baseline; the window from the baseline to `origin/main` is empty. The highest version tag on the remote is `v6.07`; no `v6.07.1` and no `v6.08` tag exists.
2. Recomputed next-free for bump-class `patch` with `patch_base` `v6.07` through the version-claim adapter (`release/tools/claim-version.sh --sha fb8f9fe37… --bump patch --patch-base v6.07 --dry-run`): **`v6.07.1`**. Control arm on the same instrument: `--bump minor` returns `v6.08`, so the bump class discriminates.
3. `v6.07.1` is not in the claimed set — the tag arm binds and reads it free (0 remote refs; the control ref `v6.07` reads 1), and the ledger arm corroborates (0 rows naming it in `origin/main`'s release log, against 13 naming the control `v6.07`) — and it equals the recomputed next-free: **PROCEED**. Residual, recorded rather than hidden: the `patch_base` follows merge order. If the in-flight organization release ships first as `v6.08`, this release's claim recomputes to `v6.08.1`; the Header cell carries the placeholder so nothing here changes when that happens.

### Manifest half (step 3b, post-write and pre-commit)

`release/tools/claim-version.sh --verify-stamp path-leak-scan-reads-every-home-path-spelling` — run after this file was written and before it was committed; its verdict line is recorded in the Engineering Commit 0 message.

### Commit-0 Survival Set

| # | Element | Where in this file |
|---|---|---|
| 1 | `domain_practice` label | under § Header |
| 2 | File Change Matrix (machine-readable) | § File Change Matrix |
| 3 | Cross-Issue Acceptance Criteria | § Cross-Issue Acceptance Criteria (none declared; the enumerated population is stated) |
| 4 | Verification Plan | § Verification Plan |
| 5 | the release-version stamp manifest | § Header, the **Version** cell |
| 6 | Stage Applicability Matrix | § Stage Applicability Matrix |
| 7 | Release Class declaration | § Release Class declaration |
| 8 | Implementation Sequence | § Implementation Sequence |
| 9 | Baseline pin | Stage 4 `fb8f9fe37`; branch cut at `fb8f9fe37` (the window is empty at Commit 0) |

## Summary (30 seconds)

- **Scope:** one card, #8135. The machine-path class of the shared primitive `core/deploy/tools/path-leak-patterns.sh` gains one wrapped alternative, so the hyphen-encoded spelling of a home path fires the way the slash spelling already does. Release Class **hotfix**, bump `patch`. One branch, one PR (D-C SINGLE), serial Engineering (P0). Stage 5 activated (T3, T4, T6).
- **The boundary is the design.** A naive arm matches 186 tracked lines in 59 files, 180 of them kebab `-home-` slugs. The final arm matches the encoded home only at a line start, after a character that is not a letter, digit, underscore or hyphen, or after the double hyphen of a nested encoded path, optionally behind one listed root prefix (the `/var/home`, `/usr/home`, WSL, Git Bash and macOS data-volume layouts). It adds 0 tracked lines beyond the Stage-5 arm, catches 202 of 202 encoded-home names in the one measured install, and leaves the kebab class clean.
- **Five files:** this plan; a new end-to-end hook suite proving both filing hooks stop the spelling; the primitive's constant, documentation and 32 new self-test fixtures (60 cases in all); the standard's gap clause; and the tools README row.
- **Accepted and asserted boundaries:** a single-dash flag-like token after a space is matched (it takes the per-line marker); a home under any other parent, such as an external volume, is not matched; the double-dash kebab shape is matched.
- **Cross-release:** the in-flight organization release (#9480) rewrites both filing hooks. Whichever of the two merges second runs the merge-second bundle INT-1 on the merged tree before its merge.

## Phase A0 — Triage→Design Re-Review (transcribed)

**G-PL5 cache read — HIT.** The Mode R briefing on #9591 was under one hour old; the currency conjunction (card-set fingerprint, milestone update time, milestone description digest, `main` head `fb8f9fe37`) was recomputed and matched. The adopted rows: criterion 1 C2 (the boundary is designed at Stage 5), criterion 2 C1, criterion 3 C2 (near-miss fixtures come from the measured kebab `-home-` class; the card's own example, lowercase "users" prose, cannot collide because the arm is case-sensitive).

**A0.8 / G-PL4 — admit still-valid.** Four one-line fixtures with a synthetic user, scanned with `--scan-file` at `fb8f9fe37`: hyphen `-Users-` form exit 0, hyphen `-home-` form exit 0, slash form exit 1 (the sensitivity arm), two kebab slugs exit 0 (the specificity arm). The primitive's last change predates `v6.07`, so `v6.07` ships the defect.

**A0.6 / G-PL2.** Structure passes; Documentation Impact omitted the standard's gap clause and the tools README row → Tier 1 [ADJUST], applied by the hub at the plan gate (§ Deviation Log DEV-1). **A0.7 / G-PL3 — SKIP** (empty window). **Parallelization Map** absent from the milestone description → Tier 1 [ADJUST], applied (DEV-2). **Account-handle spelling** (raised in a comment on #8135) is a different identity class and is out of scope; it is held for a Stage-13 follow-up observation.

## Dependency Graph

```
#8135  (the only work node)
  parent   : #7932 (epic; organizational membership, not a dependency)
  blockedBy: 0   blocking: 0   subIssues: 0
soft: organization-protection-and-placement (#9480, draft) — rewrites both filing hooks that source the primitive (INT-1)
```

Read from the native dependency fields at Stage 4: 0 / 0 / 0, with a control on open issues that carry edges returning non-zero. Circular chains: 0.

## Implementation Sequence

Amended by the Stage-5 design addendum's final commit sequence (§ Deviation Log DEV-5). One commit per change, each pushed as it lands:

0. **Engineering Commit 0** — this file, after the Commit-0 version re-verify and the stamp-manifest assertion.
1. **Commit 1 (RED)** — `core/hooks/tests/path-leak-hyphen-spelling.test.sh`, new, mode 100755, exactly the addendum's suite. Run it against the shipped constant and record the failing-row count: 8 predicted, 6 on a base that already carries the organization release. A result of 0 failing rows would mean the suite cannot see the class — stop and surface it.
2. **Commit 2 (GREEN)** — `core/deploy/tools/path-leak-patterns.sh`: the final constant, the boundary wording in the header and the constant's comment, and the 32 new self-test fixtures after the MACHINE marker arm. The suite then reports `Total: 14  PASS: 14  FAIL: 0` and the self-test `SELF-TEST PASS (60 cases)`.
3. **Commit 3** — `core/standards/analysis-workspace-standard.md` § 6.1: the prohibited-class sentence, the gap clause replaced in full, the two-forms sentence and the boundary paragraph.
4. **Commit 4** — `core/deploy/tools/README.md`, the primitive's row, description cell only; the consumer count is untouched.

Then Stage 7 DevTest, Stage 8 QA, Stage 9 Plan Review (Stages 10–11 compressed into it), Stage 12 Execute (the version claim, then the hook refresh of § Operational Deployment Manifest), and Stage 13 Close.

## Agent-Editability Read

**Derivation** — controls read at `fb8f9fe37` (Stage 4, re-run for the new path at Stage 5):

- **Tier-0 floor:** `core/hooks/block-autonomy-ceiling.sh`, three `BLOCK-AUTONOMY-001` invocations across two `case` blocks. The anchored arms cover the context files, `.claude/settings.json`, and the deployed `.claude/hooks/*` and `.claude/rules/*` under the workspace root; the membership arm covers `*/CLAUDE.md`, `*/OPERATIONS.md` and `*/RELEASE_PROTOCOL.md`.
- **Sanctioned-session gate:** `core/hooks/block-skill-direct-edit.sh`, `SKILL_SCOPE_RE`.

| Path | Tier-0 ∩ | Skill-gate ∩ | Class | Execution path |
|---|---|---|---|---|
| this file | no | no | unconstrained | first Engineering spoke (Commit 0) |
| `core/hooks/tests/path-leak-hyphen-spelling.test.sh` | no (the hooks arm is the deployed `.claude/hooks/*`, not the source tests tree) | no | unconstrained | ordinary Engineering spoke |
| `core/deploy/tools/path-leak-patterns.sh` | no (repository source, not the deployed hooks directory) | no | unconstrained | ordinary Engineering spoke |
| `core/standards/analysis-workspace-standard.md` | no | no | unconstrained | ordinary Engineering spoke |
| `core/deploy/tools/README.md` | no | no | unconstrained | ordinary Engineering spoke |

Result: 0 floored, 0 gated.

## Stage Applicability Matrix

| Issue | T1 new file | T2 skill logic | T3 structural | T4 multi-approach | T5 ≥3 gov files | T6 blast radius | Verdict |
|---|---|---|---|---|---|---|---|
| #8135 | ✗ at Stage 4 (the Stage-5 suite is test-only) | ✗ | ✓ | ✓ | ✗ | ✓ | **ACTIVATE** |

T3: the regex is the primitive's declared seam contract, shared by every consumer; the abstraction-altitude rider names the shared primitive as the seam, and the structural-premise review of "one machine-path constant shared by every consumer" was reviewed at Stage 5 and **retained** (D-4). T4: two candidate arms with a measured precision trade-off at Stage 4, five at Stage 5. T6: a shared regex in grep-discoverable use whose verdict population is runtime payloads.

| Stage | #8135 |
|---|---|
| 5 Solutioning | APPLY (ACTIVATE) |
| 6 Engineering | APPLY |
| 7 DevTest | APPLY (behavioral probes on both grep engines, the hook suites, the ranker) |
| 8 QA | APPLY (5 criteria) |
| 9 Plan Review | APPLY |
| 10–11 | compressed into 9 (git-native release) |
| 12 Execute | APPLY (with the post-merge hook refresh) |
| 13 Close | APPLY |

## Contention Map

**Within-release.** One issue; no intra-release contention.

**Cross-release — the only open release PR: #9480** (draft, `organization-protection-and-placement`). Stage-4 head `827044d89`, Stage-5 head `afacba6af`, re-read at Commit 0 at head `11a5e17f0` (81 files).

| Surface | This release | #9480 | Class | Handling |
|---|---|---|---|---|
| `core/deploy/tools/README.md` | the primitive's row | hunks elsewhere in the file | file-contention, **line-disjoint** | a clean textual merge is expected; whichever merges second re-reads the row |
| the primitive (runtime surface) | constant + fixtures | sources it unchanged in both filing hooks, which it rewrites, with their tests and a shared hosted-body reader | **shared runtime predicate** | INT-1, run by the second merger |
| `core/hooks/tests/path-leak-hyphen-spelling.test.sh` | new | not carried (re-read at Commit 0) | none | a separate file is the reason the suite was not added to the two existing suites #9480 rewrites |
| version slot | `patch` — no shared slot | `minor` | none under `patch` | `patch_base` follows merge order and is re-read at the Stage-12 claim |
| `deploy.sh`, both hooks, the existing hook suites, `selftest-coverage-manifest.txt` | **read-only here** | edited | none | kept out of this matrix deliberately |

### In-Flight Release Roster

**Measured at:** `fb8f9fe37` · `2026-12-11` (Stage-4 A4 audit start) · **Population:** n=1 sibling (open `release/*` PRs, drafts included, plus remote `release/*` heads with no PR, minus this release)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `organization-protection-and-placement` | `#9480` | `827044d89` | `minor` | `v6.05` (stale) | `v6.08` | `core/deploy/tools/README.md` (line-disjoint) |

The roster is the Stage-4 pinned measurement and carries no verdict. At Commit 0 the population is unchanged (n=1; the same PR, head `11a5e17f0`, the same intersection). Stage 9 Phase A6.6 re-measures it fresh.

## File Change Matrix

One path per line, `<path>  <VERB>`. Amended at Commit 0 per the Stage-5 addendum (§ Deviation Log DEV-5): the end-to-end suite is added and the conditional catalog-page row is dropped.

```
# ── #8135 — the hyphen-encoded spelling joins the machine-path class ──
core/hooks/tests/path-leak-hyphen-spelling.test.sh  add
core/deploy/tools/path-leak-patterns.sh  edit
core/standards/analysis-workspace-standard.md  edit
core/deploy/tools/README.md  edit
# ── release record ──
release/releases/plans/path-leak-scan-reads-every-home-path-spelling_RELEASE_PLAN.md  add
```

#### Read-only inputs

```
core/hooks/block-gh-path-leak.sh  READ
core/hooks/block-scope-segregation.sh  READ
core/hooks/tests/block-gh-path-leak.test.sh  READ
core/hooks/tests/block-scope-segregation.test.sh  READ
core/hooks/tests/ghsa-g9g6-primitive-fail-closed.test.sh  READ
core/hooks/tests/test-runner.sh  READ
core/hooks/tests/setup-ci-layout.sh  READ
core/skills/finops-usage-extractor/scripts/rank-command-templates.sh  READ
core/skills/finops-usage-extractor/test-fixtures/report/usage.jsonl  READ
core/skills/finops-usage-extractor/test-fixtures/report/usage-no-rollup.jsonl  READ
core/config/allowlists/script-execution-allowlist.txt  READ
release/skills/release-hub/references/spoke-launch.md  READ
```

#### Release-wide explicit non-scope

```
core/deploy/deploy.sh  NOT EDITED
core/deploy/allowlists/selftest-coverage-manifest.txt  NOT EDITED
core/process-catalog/engineering-harness/check-public-surface-hygiene.md  NOT EDITED
core/hooks/tests/block-shell-injection.test.sh  NOT EDITED
```

The catalog page left the matrix at Stage 5 (D-5): its "four consumers" figure is accurate at its own verified commit, Phase A1.7 forbids editing it inside this card, and the organization release regenerates the catalog's outputs; the consumer count is reconciled on all three surfaces together by follow-up F-1. `deploy.sh`'s Check 43 comment and warning text also go to F-1. The selftest coverage manifest is unchanged because its discovery scopes do not include `core/hooks/tests/` and no new `--self-test` tool is added. The stale suite count in `block-shell-injection.test.sh` is a separate follow-up (preserve-with-reason; widening a hotfix for a comment is not warranted).

**New-executable companion obligation.** The one `add` row that is a tracked executable script is `core/hooks/tests/path-leak-hyphen-spelling.test.sh`. Its allowlist obligation is already met with no edit: `core/config/allowlists/script-execution-allowlist.txt` admits `core/hooks/tests/*.test.sh` by glob in all four invocation forms (the workspace-token form, the worktree form, the `./` form and the bare repository-relative form), and admits the runner. **CI wiring:** the hook-harness runner `core/hooks/tests/test-runner.sh` discovers every `*.test.sh` by glob, and `install-tests.yml` runs that runner in the `hook-tests` job (macOS) and the `hook-tests-linux` job against the layout `core/hooks/tests/setup-ci-layout.sh` materializes, on every pull request. The hook install path excludes `tests/`, so the suite is never deployed.

## Design (Stage 5, as amended by the addendum)

**The final constant** (addendum A-1; supersedes the design's D-1 string):

```
PATH_LEAK_RE_MACHINE='((/Users/|/home/)[a-z][a-z0-9._-]+|(^|[^A-Za-z0-9_-]|[A-Za-z0-9]-)-((var|usr|mnt-[a-z]|[a-z]|System-Volumes-Data)-)?(Users|home)-[a-z][a-z0-9._-]+)'
```

| Prefix alternative | Layout | Encoded shape (placeholder) |
|---|---|---|
| `mnt-[a-z]-` | WSL | `-mnt-c-Users-<name>-…` |
| `[a-z]-` | Git Bash | `-c-Users-<name>-…` |
| `var-` | atomic Linux `/var/home` | `-var-home-<name>-…` |
| `usr-` | BSD `/usr/home` | `-usr-home-<name>-…` |
| `System-Volumes-Data-` | macOS data-volume firmlink | `-System-Volumes-Data-Users-<name>-…` |

- **D-1 / CD-1 — the arm.** Five candidates were narrowed to arm C (anchored plus the nested join); the addendum adds the optional root-prefix group. Measured on BSD grep and Python `re`: 0 tracked lines beyond arm C; 202 of 202 encoded-home names in one install; 0 engine mismatches in 120 cells.
- **D-2 — R1, accept the over-match.** A single-dash flag-like token after a space (` -home-<word>`, and behind a listed root, ` -c-home-<word>`) is matched. Base rate 0 in the tracked corpus; it is asserted, and the same line with the marker is asserted clean.
- **D-3 — R5, accept the glued miss.** A letter or digit glued directly before the encoded home cannot be told from a kebab slug and is not matched; A-1 narrows the miss to parents outside the listed roots, with an external volume the known case. The nested dash join is caught.
- **D-4 — structure retained.** An alternative inside `PATH_LEAK_RE_MACHINE`, wrapped in an outer group, rather than a sibling constant: the same leak class in a second spelling, one reader (`path_leak_scan_line`), and `block-scope-segregation.sh`'s comment naming the constant stays true with no hook edit.
- **D-5 — consumer count: none in this change.** Follow-up F-1 reconciles the primitive header, the README row and the catalog page together.
- **D-6 — no markers on the six finops fixture lines** that now match: a marker would corrupt the JSONL rows and defeat the Success Indicator's sensitivity arm.
- **FM-1 — the end-to-end suite** (addendum A-5) runs both hooks in place with every environment input pinned into a sandbox. Binding: the case table and the 14-of-14 result. Adjustable with a recorded reason: harness plumbing.
- **A-6 — SEG-004's reach.** BLOCK-SCOPE-SEG-004 blocks in every mode except off, but only for a destination that `operator.toml` `[trackers.*]` maps to a non-private scope; for every other destination the live verdict is BLOCK-GH-PATH-001 at its mode, whose shipped default is warn.

## Risk Register

| ID | Class | Risk | Likelihood / Impact | Mitigation | Owner stage |
|---|---|---|---|---|---|
| R1 | scope / precision | The arm fires on a single-dash flag-like token after a space or at line start, with or without a listed root prefix (` -home-<word>`, ` -c-home-<word>`). Reach (A-6): it blocks under BLOCK-SCOPE-SEG-004 only for a destination mapped to a non-private scope; elsewhere it is BLOCK-GH-PATH-001 at its mode (warn by default). | L (base rate 0) / M | Accepted (D-2); asserted in the self-test with a marker-rescue arm; the suite's private-destination row asserts the reach predicate | 5, 7 |
| R2 | rollback / deployment | The hooks source the copy beside them in the deployed hooks directory. A green repository self-test does not prove the deployed hooks see the new arm until a hook refresh; Check 79 reports the drift meanwhile. | H / M | § Operational Deployment Manifest: refresh hooks → Check 79 PASS → the deployed copy's `--self-test` at 60 cases | 12, 13 |
| R3 | dependency / contention | The organization release rewrites both filing hooks and their tests; whichever merges second carries a primitive or hooks the other's tests never ran against. | M / H | INT-1 (§ Verification Plan), binding on the second merger, checked at Stage 9 A6.5/A6.6 and Stage 12 A.5 | 9, 12 |
| R4 | scope / doc drift | The standard's gap clause states a premise the fix makes false. | H if missed / L | In the matrix; the DOC verification row asserts the premise phrase is gone | 6, 8 |
| R5 | dependency / engine | Local runs use BSD grep, CI uses GNU grep. | M / M | Engine limb measured: BSD and Python parity, 0 mismatches in 120 cells; GNU in CI `selftest-discovery`. The arm is POSIX ERE with no GNU-only escape. Glued-prefix limb: an accepted, asserted miss (D-3), narrowed by A-1 | 5, 7 |
| R6 | scope / runtime verdicts | Verdicts change only on live payloads, which is the intent. The finops ranker FATALs on a hit in its rendered outputs; the intake-desk self-scan and the hub's pre-spawn brief scan now stop hyphen paths. 6 tracked lines in 4 finops files newly match; no consumer scans them. | L / M | Stage 7 runs the ranker's `--self-test` against the widened primitive; no markers (D-6) | 7 |
| R7 | process / self-reference | Once Commit 2 lands, every later spoke's pre-post scan run from the release tree flags a concrete hyphen-form path, flag token or double-dash kebab. | H / L | Addendum A-3: quote only placeholder forms; check the staged body file's own path with the scanner before use (exit 0 to proceed; exit 1 or 2 → do not post, surface to the hub; before Commit 2 an exit 0 is NOT-EVALUATED). The rule claims nothing about any session's scratch layout | 5–13 |
| R8 | rollback | Reverting is one regex line plus fixtures. | — | **CHEAP**: a revert PR, then a hook refresh. Confidence HIGH | 12 |
| item 11 (Stage-5 design) | scope / posting path | Without the organization release's hosted-body reader, both hooks read a `--body-file` argument as text, so a clean body file staged under a hyphen-encoded-home directory trips them — an over-match (the path is never published) that fails closed. Live only between this release's hook refresh and the organization release's merge and refresh, and only if this release merges first. | L / L | A-3's path check stops a spoke posting into it; INT-1 step 2 asserts the reader on the merged tree; the suite's two body-file rows assert whichever reader the tree carries. A bug is filed only if INT-1 step 2 fails (`follow-up: none · bug`) | 6–12 |

## Cross-Issue Acceptance Criteria

**None declared.** This is a single-issue release. Enumerated over the cohesion classes {shared surface, consumer verdict}: no predicate spans two or more issues, so there is nothing for the integration runner to execute. The cross-release obligation with the organization release is the per-issue integration criterion INT-1 (§ Verification Plan), graded per issue, not a CIAC.

Lint record (G4-06), from `release/tools/verify-release-plan.sh --ciac-lint` on the Stage-4 drafted plan, and re-run on this committed file at Stage-6 A1:

    CIAC-LINT-SUMMARY	declared=0	parsed=0	clean=0	declared-deferral=0	flagged=0

## Verification Plan

**AC baseline.** The count read at plan time against `fb8f9fe37`: #8135 3. The card's Acceptance Criteria section was changed at Stage 5 by the hub (the field's lifecycle matrix opens it there), adding the end-to-end suite and the merge-second condition: at Commit 0 the card carries 5 criteria, in this order — (1) the hyphen spelling fires, with a must-fire fixture for each form; (2) the slash fixtures still fire and the clean fixtures stay clean; (3) ordinary hyphenated prose stays clean; (4) the end-to-end suite of both filing hooks; (5) the merge-second condition. Each criterion is bound by its own row below, by its ordinal in the card; a later amendment of either side updates the other in the same change.

`ac_baseline: { #8135: 5, read_at: fb8f9fe37eeaee07bd4a8be82265a5077ed402c2 }`

**Label contracts.** AC-2's fixture label and the AC-1 / AC-3 fixture shapes are contracts: a change to the label or the fixture text updates its row in the same change. These rows are presence proxies: the verifier runs `grep` and grades the count; behavior is graded by the self-test and the suite.

### Per-Issue Verification

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #8135 | AC-1 | `grep -c -E -e '-(Users\|home)-[a-z]' core/deploy/tools/path-leak-patterns.sh` at least 2 | at least 2: must-fire fixtures for both hyphen forms. Baseline at `fb8f9fe37`: 0. Same-file control: `grep -c -E -e '/(Users\|home)/' core/deploy/tools/path-leak-patterns.sh` → 13 |
| #8135 | AC-2 | `grep -c -F '"real /Users/<op> path"' core/deploy/tools/path-leak-patterns.sh` exactly 1 | exactly 1: the slash-form must-fire fixture survives with its label unchanged. Baseline 1. Companion label `"real /home/<op> path"`: baseline 1 |
| #8135 | AC-3 | `grep -c -E -e '[a-z]-home-[a-z]' core/deploy/tools/path-leak-patterns.sh` at least 1 | at least 1: a kebab `-home-` near-miss fixture is present. Baseline 0. Control on a file known to carry the class: `core/hooks/git-pre-commit-homes.sh` → 1 |
| #8135 | AC-4 | `bash core/hooks/tests/path-leak-hyphen-spelling.test.sh` | `Total: 14  PASS: 14  FAIL: 0`, exit 0; the Commit 1 failing-row count is recorded and non-zero. The plan verifier names this row unrunnable (`bash` is outside its verb set): the suite's behavior is graded by Stage 7 and by CI `hook-tests` and `hook-tests-linux`, and the file's presence by the verifier's FCM-delivery limb |
| #8135 | AC-5 | [DEFERRED — graded by whichever of this release and the organization release merges second, on the merged tree before that merge: INT-1 steps 1 and 2 below] | all green before the second merge; a failure holds the merge and files a bug (`follow-up: none · bug`) |
| (plan) | DOC | `grep -c -F 'path-mangled segment the machine' core/standards/analysis-workspace-standard.md` expect 0 | expect 0: the false premise is gone. Baseline 1. Same-file control: `grep -c -F 'path-leak: allow' core/standards/analysis-workspace-standard.md` → 1 |

**INT-1 (the merge-second bundle; the card's fifth criterion; binding, AI-001).** Whichever of this release and the organization release merges second runs both steps on the merged tree before its merge. Shared surface: the primitive's predicate as sourced by both filing hooks.

1. **Suites.** All green: `bash core/hooks/tests/block-gh-path-leak.test.sh`, `bash core/hooks/tests/block-scope-segregation.test.sh`, `bash core/hooks/tests/ghsa-g9g6-primitive-fail-closed.test.sh`, `bash core/hooks/tests/path-leak-hyphen-spelling.test.sh`, and `bash core/deploy/tools/path-leak-patterns.sh --self-test`.
2. **Reader assertion.** For each of `core/hooks/block-gh-path-leak.sh` and `core/hooks/block-scope-segregation.sh`: `grep -c -F -- '--body|-b|' <hook>` prints 0, and `grep -c -F hosted_body_extract <hook>` prints at least 1. Control: at `fb8f9fe37` they print 1 and 0; at the organization release's Stage-5 head `afacba6af`, 0 and 1. When step 2 holds, step 1's suite runs its two body-file rows on the reader branch.

**Red baseline, verifier-run at Stage 4** (the four Stage-4 rows in a scratch plan, at `fb8f9fe37`): AC-1 FAIL (count 0, wanted ≥ 2) · AC-2 PASS (count 1) · AC-3 FAIL (count 0, wanted ≥ 1) · DOC FAIL (count 1, wanted 0); 0 UNRUNNABLE, 0 ERROR. These are the expected pre-fix verdicts.

**Behavioral probes** (Stage 7 runs these; the verifier names a `bash` probe unrunnable):

1. `bash core/deploy/tools/path-leak-patterns.sh --self-test` → `SELF-TEST PASS (60 cases)`, on BSD locally and on GNU in CI `selftest-discovery` (the primitive is listed in `core/deploy/allowlists/selftest-coverage-manifest.txt`, so its self-test runs on every pull request).
2. `--scan-file` on these shapes (fixtures built with a synthetic name):

| Shape | Exit |
|---|---|
| hyphen `-Users-<name>-…` | 1 |
| hyphen `-home-<name>-…` | 1 |
| root-prefixed `-mnt-c-Users-<name>-…` | 1 |
| slash | 1 |
| kebab `-home-` slugs | 0 |
| external volume `-Volumes-<Disk>-Users-<name>-…` (accepted miss) | 0 |
| flag-like ` -home-<word>` after a space (R1, accepted) | 1 |
| the same flag line plus `path-leak: allow` | 0 |

3. **Success Indicator:** `--scan-file` on `core/skills/finops-usage-extractor/test-fixtures/report/usage.jsonl` goes from exit 0 to exit 1, and on `usage-no-rollup.jsonl` from 0 to 1. Read the exit status straight after the call, never after a command substitution.
4. The end-to-end suite (AC-4) 14 of 14; the Commit 1 failing-row count non-zero; CI `hook-tests` and `hook-tests-linux` green on the PR head.
5. `bash core/skills/finops-usage-extractor/scripts/rank-command-templates.sh --self-test` passes.
6. Check 43: exactly 1 finding (the out-of-scope `core/deploy/tools/repair-warn-log-escapes.py` line 87), 0 new.
7. Pre-merge: INT-1 step 1 green on this branch. INT-1 on the merged tree, steps 1 and 2, belongs to the second merger.

## D-Decisions

**D-ReleaseClass (judgment gate) — `hotfix`, rendered by the operator at the plan gate.**

| Candidate | Trigger evidence |
|---|---|
| `hotfix` | (a) fires: a P2 defect in shipped behavior — the primitive's last change predates the `v6.07` tag and the repro reproduces at `fb8f9fe37`. (b) fires: 1 issue ≤ 3. (c) fires: corrective scope. (d) fires under `versioned` with bump `patch` and a `patch_base`. |
| `routine` | (a) does **not** fire: P2, not P3/P4. (b) first-parent merges on `main` per matrix file: primitive 5, README 39, standard 7; release-prefixed subjects 1 / 16 / 3. (c) reads: one new test file beyond the plan record — the end-to-end hook suite, test-only (amended at Stage 5). (d) holds: Stage 5 elevated no operator D-gate. |
| `novel` | (a) does not fire: no new doc, schema or skill. (b) does not fire. (c) does not fire: no ADR. |
| `cross-cutting` | does not fire: 0 stage shards, 0 rule-defining surfaces. |

Reversibility CHEAP; confidence MEDIUM at Stage 4 (the 5-merge versus 1-release-subject split on the primitive is the soft spot).

**D-Version (rule-determined → recorded determination).** The when-to-version rule returns **WV-1**: a material change to tool and hook behavior, so `versioned`. Bump `patch`, `patch_base` = the latest shipped release at the claim. Recorded determination: provisional **v6.07.1**, or **v6.08.1** if the organization release has shipped as `v6.08`; it binds at the Stage-12 atomic claim. Under `patch` there is no slot contention, so escalation (C) does not arise. Re-verified at Commit 0 (§ Commit-0 Version Re-Verify Record).

**D-C branch topology:** SINGLE. **D-Concurrency Posture:** P0 — fully serial.

**Design-principle register.** DP-8 Security applies (a security control's predicate); DP-5 Stability applies (version skew between the repository and the deployed copy, R2); DP-3 Maintainability applies (the consumer count is a fact held in three places, F-1); DP-2 Best Practice applies (POSIX ERE portability, R5); DP-4, DP-6 and DP-7 apply (the smallest arm; read before edit; tracked edits). DP-1 and DP-9 do not apply: no parameterization, placement, adapter or host-tool binding changes.

## Delivery Strategy · Rollback Strategy

- **Branch and PR:** single branch; Engineering Commit 0 is this file; Commits 1 to 4 in order, each pushed as it lands; one PR, opened in draft after Commit 0, merged once.
- **Stage 7/8:** one spoke each.
- **Stage 12:** a plain merge, then the version claim, then § Operational Deployment Manifest. The merge order with the organization release decides `patch_base` and which release carries INT-1.
- **Rollback:** a single-PR revert of the merge commit restores the slash-only class, the shipped fixtures and the documentation; the new suite goes with it. Then refresh the hooks so the deployed copy reads the reverted primitive. Tier **CHEAP**, rollback feasible, confidence HIGH. The claimed version tag is retained and recorded.

## Operational Deployment Manifest (Stage 12/13, line R2)

After merge: run `bash docs/scripts/setup-workspace.sh --refresh-hooks`; then require `./deploy.sh --check` Check 79 PASS with no drift on `path-leak-patterns.sh`; then run the deployed copy's `--self-test` and require 60 cases. Until the refresh, the deployed hooks read the slash-only class.

## Quota Budget

**Verdict:** PASS (per `quota-budget-protocol.md` Checkpoint A) — basis UNSTATED, so the conservative default applies and no draw figure is rendered.
**Parallel-eligible spokes per parallel stage (from the Stage Applicability Matrix):** Stage 5: 1 · Stage 7: 1 · Stage 8: 1
**Per-spoke cost estimate:** size-bucket ordinal band `size:S`, the lowest band (source: heuristic)
**Assumed/stated remaining usage-window envelope:** UNSTATED → the conservative default
**Estimated cumulative draw % (worst parallel batch):** not synthesized; the basis is UNSTATED
**Routing:** PASS: proceed
**Note:** Checkpoint B re-validates at every `Agent`-tool launch, and also gates on the host-API axis at runtime. The bands are `[CALIBRATE-AFTER-3]` MEDIUM.

## Release Outcome Statement (approved at the Stage-4 gate)

**AFTER** — The shared path-leak scanner flags a line carrying an OS username in the hyphen-encoded home-path form (`-Users-<name>-…`, `-home-<name>-…`) as it flags the slash form, so the deploy-time check, the two filing hooks and every mandated pre-post scan stop that spelling before it reaches a public surface; kebab-case slugs containing `-home-` stay clean.

**BEFORE** — The scanner's machine-path class matches only the slash forms, so the hyphen-encoded spelling of the same home path — the one a harness uses for per-project directories and scratch paths — passes every consumer's scan with exit 0.

**Success Indicator:** at the merge SHA, `--self-test` passes with must-fire fixtures for both hyphen forms and a kebab `-home-` near-miss, and `--scan-file` on `core/skills/finops-usage-extractor/test-fixtures/report/usage.jsonl` exits 1 where it exits 0 at `fb8f9fe37`.

**Limb owners:** hyphen-encoded home path flagged by every consumer → #8135 · kebab `-home-` slugs stay clean → #8135

## Release Class declaration

**Release Class:** hotfix (D-ReleaseClass, operator). Rationale: hotfix triggers (a)–(c) fire — a P2 defect in the shipped scanner, a one-card bundle, corrective scope — and (d) binds the bump to `patch` on the latest shipped base under operator direction; routine trigger (a) does not fire on a P2 card. Differentiation posture: engagement density Light; Stage 9 review depth Standard; Stage 5 activation bias DEFAULT (T3, T4 and T6 fire, so Stage 5 activated); Stage 13 outcome window 7 days.

## Operator Decisions — rendered

### Stage 4 plan gate (operator, 2026-12-11, Friday UTC)

Recorded on #9591: plan approved; Release Outcome Statement approved as drafted; **D-ReleaseClass** `hotfix`; bump class `patch`, `patch_base` the latest shipped release at the Stage-12 claim. Recorded determinations (hub): **D-Version** provisional `v6.07.1` (or `v6.08.1` if the organization release ships first); **D-C** SINGLE; card #8135 carried. Hub action item AI-001: whichever of this release and the organization release merges second re-runs the other's guard tests against the merged primitive (now INT-1).

### Stage 5 Decision Recorded (hub, 2026-12-11, Friday UTC)

Recorded on #9602, under the operator's plan approval and standing direction: the design accepted as amended by the addendum; the boundary (an external-volume home is an accepted, asserted miss; the flag-like over-match accepted with a marker escape); the review's CD-2 (reconcile two of the three count surfaces now) **not adopted**, so D-5 and F-1 stand; FM-2 (the merge-second condition's landing on the organization release) hub-owned; the File Change Matrix at 5 files; editability re-run, `unconstrained`; the card's Affected Files and Acceptance Criteria updated (5 criteria); follow-up F-2 withdrawn and recast as INT-1 step 2. Action items opened: AI-002 (F-1, the consumer count), AI-004 (the merge-second landing), AI-006 (the hook-refresh manifest line), AI-007 (isolation-guard false positives), AI-008 (the stale suite count); AI-003 opened and cancelled (F-2 recast); AI-005 (the missing adversarial agent type).

## Release follow-ups (held for Stage 13 filing)

| ID | Follow-up | Source |
|---|---|---|
| F-1 | After the organization release merges, reconcile the consumer enumeration in the primitive header, the tools README row and the catalog page together, with the page's re-verification and catalog regeneration; widen Check 43's comment and warning text in `deploy.sh` to name the hyphen spelling. Prefer an enumeration with no numeral in one home | D-5; AI-002 |
| FU-A | The account-handle spelling of an identity in a public post — a different identity class from the OS-username forms this release covers | Stage-4 gate (held) |
| FU-B | A pre-existing Check 43 instance-relative finding in `core/deploy/tools/repair-warn-log-escapes.py` at line 87 | Stage-4 gate (held) |
| FU-C | Remove the stale numeral in `core/hooks/tests/block-shell-injection.test.sh` that counts the other hook test files | addendum Decisions item 6; AI-008 |

## Deviation Log

| ID | Stage | Deviation | Decision |
|---|---|---|---|
| DEV-1 | 4 | **Card amendments.** #8135's Affected Files and Documentation Impact gained `core/standards/analysis-workspace-standard.md` (the gap clause) and `core/deploy/tools/README.md` (the primitive's row) | Tier 1 [ADJUST]; applied by the hub after the plan gate |
| DEV-2 | 4 | **Milestone-description sections.** The release-identity line, the Release Outcome Statement, `## Release Class` and `## Parallelization Map (recorded 2026-12-11)` appended after the Composition Lock, the prior text intact | Tier 1 [ADJUST]; operator plan gate; hub |
| DEV-3 | 5 | **Behavioral probe 2 amended.** Stage 4 expected the flag-like token to exit 0; under D-2 it exits 1 and the same line with the marker exits 0. The table now carries eight rows (the root-prefixed, external-volume and marker rows added by the addendum) | Stage-5 design and addendum; Tier 1 |
| DEV-4 | 5 | **Acceptance Criteria 3 → 5.** The hub added the end-to-end suite and the merge-second condition to #8135 at Stage 5, where the field's lifecycle matrix opens it; § Verification Plan records the baseline and binds rows AC-4 and AC-5 | hub, Stage-5 Decision Recorded |
| DEV-5 | 5 | **File Change Matrix and commit sequence.** The end-to-end suite added (mode 100755, its own file so it has no contention with the organization release's rewrite of the two existing suites); the conditional catalog-page row dropped (D-5); the Stage-4 three-commit sequence replaced by the addendum's five commits, the suite landing RED before the constant | Stage-5 addendum; hub Decision Recorded |
| DEV-6 | 5 | **Follow-up F-2 withdrawn**, recast as INT-1 step 2 (a merged-tree reader assertion) and the suite's two body-file rows; the design's item 11 drops from Major to Minor (§ Risk Register, the item 11 row) | Stage-5 addendum (PR-3); hub |
| DEV-7 | 6 | **AC identifiers bound by card ordinal.** The addendum labels the merge-second bundle "AC-4 / INT-1" and the end-to-end suite "AC-5". The card lists the end-to-end suite fourth and the merge-second condition fifth, and the AC column is the 1-based ordinal in the card. So this plan binds AC-4 to the suite and AC-5 to the merge-second bundle (INT-1); the bundle keeps the name INT-1. The addendum's "AC-5" and this plan's AC-4 are the same criterion; the addendum's "AC-4 / INT-1" and this plan's AC-5 are the same criterion | Stage-6 spoke, recorded determination; raised to the hub |
| DEV-8 | 6 | **Stage-6 spec steps not run by this spoke as separate steps, with reason.** The A1–A2 operator checkpoint is discharged by the operator's plan approval and the hub's Stage-5 Decision Recorded, which routed Engineering; the A2 decomposition container is the PR-body checklist (one card, five matrix rows, a single logical unit), with no sub-issues created; C3 deployed-copy sync is the Stage-12 hook refresh (R2), because the primitive deploys through the hook install path, not through `deploy.sh --deploy`; the `test-run` event is handed to the hub as a payload rather than emitted; this release adds no record under `release/ADRs/`, so the ADR index needs no action | Stage-6 brief; hub controls |

## Verification Evidence

### Engineering Commit 0

- **Stamp manifest (step 3b):** `release/tools/claim-version.sh --verify-stamp path-leak-scan-reads-every-home-path-spelling` — its verdict line is quoted in the Commit 0 message.
- **Plan verifier, Commit-0 families:** `release/tools/verify-release-plan.sh` on this file (no `--emit-events`), and `--ciac-lint` on this file; their summary lines are quoted in the Commit 0 message. At Commit 0 the per-issue rows read their pre-fix verdicts (AC-1, AC-3 and DOC fail; AC-4 is named unrunnable; AC-5 is deferred) and the FCM-delivery limb reads the suite absent until Commit 1; the row set is the binding, not the count.

The binding commit sequence touches this file only at Commit 0. The Stage-6 verification of Commits 1 to 4 — the Commit 1 failing-row count, the 14-of-14 suite result, the 60-case self-test, the hook harness, the verifier rows, the doc-link check and the `deploy.sh --check` classification — is carried in the release PR body's `### Verification Evidence` section and in the Stage-6 output comment on #9603.

## Change Description

(Authored by the Stage 6 Engineering spoke per `release/governance/RELEASE_PROTOCOL.md` § Change Description Protocol, at Engineering Commit 0, describing the release as the binding commit sequence delivers it. Operator-facing, pre-merge.)

### Outcome

`core/deploy/tools/path-leak-patterns.sh` now flags an OS username written in the hyphen-encoded home-path form — the spelling a harness uses when it names a directory after a path — the way it already flags the slash form. Every consumer of the shared primitive inherits it with no edit of its own: `deploy.sh` Check 43, the two filing hooks (once the hooks are refreshed), the release-hub pre-spawn brief scan, the finops ranker and the intake-desk self-scan. Kebab-case slugs containing `-home-` stay clean, and a new end-to-end suite proves both filing hooks stop the spelling.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #8135 | The machine-path class gains one wrapped alternative for the hyphen-encoded spelling, with 32 new self-test fixtures (60 cases), a 14-row end-to-end hook suite, and the standard's gap clause and the tools README row reconciled to it | DONE at the Stage-6 head (Commits 1 to 4 of § Implementation Sequence) |

### Key decisions

Every verdict below is recorded in § Design, § D-Decisions and § Operator Decisions — rendered.

- **D-ReleaseClass:** `hotfix`, bump `patch` on the latest shipped release at the claim (operator, plan gate).
- **D-1 / CD-1:** the arm matches the encoded home at a line start, after a non-word character, after a nested double-hyphen join, and behind five listed root prefixes; 0 tracked lines beyond the Stage-5 arm.
- **D-2:** the single-dash flag-like over-match is accepted, asserted, and rescued by the per-line marker.
- **D-3:** a home under any other parent (an external volume is the known case) is an accepted, asserted miss.
- **D-4:** one constant, wrapped; no sibling constant and no hook edit.
- **D-5:** no consumer-count edit in this hotfix; F-1 reconciles all three surfaces together.
- **FM-1:** the hook limb is proven by a new tracked suite rather than an ad-hoc probe, because only `core/hooks/tests/*.test.sh` is execution-allowlisted.

### Reversibility

**CHEAP — HIGH confidence.** A single-PR revert of the merge commit restores the slash-only class, its fixtures and the documentation, and removes the suite; a hook refresh then re-deploys the reverted primitive. The claimed version tag is retained and recorded, never deleted.

### Downstream impact

- The deployed hooks read the slash-only class until `bash docs/scripts/setup-workspace.sh --refresh-hooks` runs at Stage 12; Check 79 reports the drift until then (R2).
- Whichever of this release and the organization release merges second owes INT-1 on the merged tree before its merge (AC-5).
- Every mandated pre-post scan now stops a concrete hyphen-encoded path: later spokes quote only placeholder forms and check a body file's own path before posting (R7).
- The finops ranker now refuses to write a rendered report that carries the hyphen spelling (FATAL, exit 3).
- Carried forward: F-1 and FU-A to FU-C in § Release follow-ups.

### Cross-references

- Release plan: this file, top section.
- Milestone: `path-leak-scan-reads-every-home-path-spelling` (milestone 453).
- Stage-4 plan: #9591. Stage-5 design and addendum: #9602. Stage-6 Engineering: #9603.
- User-facing release notes: authored at Stage 13 Close per the release-notes standard.
