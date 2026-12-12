---
title: Release Plan — egress-residual-spellings-refused-or-recorded (every residual spelling of a write BLOCK-EGRESS-007 exists to catch is refused or recorded, so a rollout phase can refuse what it records)
type: release-plan
plan_type: release
status: ACTIVE
release: versioned (WV-1, bump-class minor; the rule-computed next-free at the pin fb8f9fe3 is v6.08, display-only; the concrete number binds only at the Stage-12 atomic claim)
milestone: egress-residual-spellings-refused-or-recorded
release_class: novel
reversibility: MODERATE / Confidence HIGH — three cards (#8650, plus #9625 and #9630 from the Stage 5 split) on one branch, one pull request and one merge; the hook, its suite, its corpus and the readiness fragment are edited in place and the generated registry regenerates from the reverted fragment, so a revert of the merge commit restores the tree. A Stage-5 decision record, if one lands, is marked Superseded rather than reverted. A claimed version tag is retained and recorded, never deleted.
---
# Release Plan — `egress-residual-spellings-refused-or-recorded`

**Milestone:** `egress-residual-spellings-refused-or-recorded` (#456). Three cards since the Stage 5 split (DEV-3, DEV-4): **#8650**, BLOCK-EGRESS-007 admits the residual spellings an earlier egress batch left open, with no record; **#9625**, BLOCK-EGRESS-007 records nothing when a write's method or operands are supplied at run time; **#9630**, BLOCK-EGRESS-007 records nothing when a write's command name or subcommand is built from a variable at run time. The Stage 4 plan below was approved for #8650 alone and is kept verbatim apart from the rows re-bound at Stage 7.

**Approval.** The operator approved this plan, its Release Outcome Statement and all five recommendations at the Stage 4 plan gate on 2026-12-11 (Friday): Release Class `novel`; D-Crisp (A), the acceptance-criteria deltas landed on the card body; keep the card whole, with the conditional split of root cause (b); D-HookDeploy (A), propagate with a SHA-256 check. The plan of record is the Stage 4 comment on planning sub-task #9611; the decision record is the Decision Recorded comment on the same sub-task.

## Deviation Log

| # | Stage | Deviation | Authority |
|---|---|---|---|
| DEV-1 | 4 | #8650's acceptance criteria were refined in place (criterion count unchanged at 3) to carry the milestone-readiness re-review's C2 deltas; its Environment anchor and corpus line were refreshed. | Operator, D-Crisp (A), Stage 4 plan gate |
| DEV-2 | 4 | The milestone reached Stage 4 without its four Stage-3 outputs; they were added to the milestone description under a `[BUNDLE AMENDMENT]` entry after the plan gate (action item AI-001). | Operator, plan approval |
| DEV-3 | 5 | Root cause (b) was split from #8650 to a new card, #9625 (`size:M`), at the size gate. It carries #8650's former first criterion and is ordered first on the same branch and PR. #8650's body was edited to its two remaining criteria. | Operator, the conditional split pre-approved at the Stage 4 plan gate |
| DEV-4 | 5 | A card was added, #9630 (`size:M`), for the open class the adversarial review found: a write whose command name or subcommand is built from a variable at run time. It is built on the same branch and PR, after #9625 and after #8650's brace steps. Its residual, R-CD-NOTEXT, goes to Stage 9 GO. | Operator, Collective Review scope lock, option (B) |
| DEV-5 | 6 | R-CD-NOTEXT is held by the run-time determination's own decline: a pair of words that both keep no literal text once their expansions are wildcards is not read as the verb and its subcommand, wherever the command reaches the walk. Built first without it, the determination recorded read-shaped lines of the repository's own tooling. The decline is narrower than the design's wording (a word that keeps any literal text is read), which is the strict direction. | Stage 6, minor adjustment (B3); the residual itself goes to Stage 9 GO |
| DEV-6 | 6 | A residual the design did not name, R-BRACE-PAST-OPERAND: a method flag spelled inside an operand brace group whose shared prefix or suffix puts the group past the single-group bound is left as written and allowed, as decision 5 of ADR-249 leaves every such group. It is pinned by a limit arm and declared in the fragment and the ADR. | Raised to the hub for Stage 9 GO, with a successor card if accepted |
| DEV-7 | 6 | #9630's precision criterion: one read-shaped line of the repository's own tooling moves from allowed to recorded. Its command word is a variable and its one quoted operand opens with an expansion, so #9625's declared quoting limit records it, exactly as its plain twin is recorded; the design reads operands behind a run-time verb as written. It is the only read that moves in the real-world sample, with the fast path as shipped and with it admitting every line; the look-ahead site moves none. | Raised to the hub for Stage 9 GO |
| DEV-8 | 6 | The attached-group rewrite is stated in the fragment's cost paragraph as one of the scanner's tool passes, with its character-loop twin, rather than as a sixth no-fork step as the cascade sweep proposed; it forks one tool, and its equality arm pins it with the passes. The "five steps" sentences stay true and are preserved. | Stage 6, minor adjustment (B3) |
| DEV-9 | 6 | Two equality arms the design did not list are regenerated with the brace step. `AC-E007-NB-EQ` put back the brace step as it was before its linear rewrite, which declined the sub-forms this release expands, so byte equality could not hold. Its EQ copy now puts back the escape step and the splice only, the splice carrying this release's rule for a group that leaves no word, and `AC-E007-NG-EQ` holds the brace step to the code before wherever that code expanded; its CTL copy is unchanged. `AC-E007-NG-EQ`'s shell oracle now skips a word that ends in an unpaired backslash, because bash's reading of such a word depends on what follows it. | Stage 6, minor adjustment (B3) |
| DEV-10 | 6 | Two arms that predate #9630 are re-pointed because the run-time determination now reaches what they assumed nothing reached. `AC-E007-SP-A1`'s sensitivity copy takes out ANSI-C decoding and the determination together: without decoding, the undecoded verb reaches the determination as a whole-word variable, which it reads as the verb, in the strict direction, and a new arm holds that overlap. `AC-E007-K7-RUNS-NOGROUP`'s sixty words now each stand beside a plain word: standing together they also pass the determination's own bound, past which a pair behind a prefix word is read as the verb and its subcommand. That over-reading was declared for the head of a segment; it is now stated for a prefix word too, in the fragment and in ADR-249's declared movements, and pinned by a new arm with its bound-removed pair. | Stage 6, minor adjustment (B3) |
| DEV-11 | 6 | R-CD-NOTEXT's decline holds only within the run-time determination's per-invocation bound. In one command the fast path admits, once the determination has spent its bound, a later line that opens with two whole-word variables is read as the client and its subcommand, so an expansion-led operand there is recorded as a possible write, and refused once the phase advances. Within the bound every such line is declined. The real-world sample ran one line per invocation, so it cannot reach the bound and does not measure this cost. `AC-E007-CD-RUNS-DECLINE` pins it, with its edge and its bound-removed pair, and the fragment and ADR-249 state it. | Raised to the hub for Stage 9 GO |
| DEV-12 | 7 | Six `defect` rows were added to the Linux hook-harness job's known-failure list, one for each new egress arm that fails there: the larger-size K8-LIVE pair, the K8-OPERAND pair and the two K8-RATIO arms. Each arm hands the hook a tool payload above Linux's per-argument limit, and the hook's input check passes the whole payload to an external printf as one argument, so on Linux the call is refused as malformed input before any rule runs, on every run. All six rows are owned by #7835, the open card for that intake class. The K8-RATIO pair is refused at its largest size and takes no quotient there, so its failure is not R-K8-LINUX's cost ratio; if it fails on its quotient once #7835 lands, its row becomes a timing row under #9098. This revises the hub's Stage 5 determination under the scope lock (Decision Recorded 7634776295, "Hub determinations", items 4 to 6: the Linux legs not observed, no known-failure row), because the operator's merge rule needs every check green, required or not. ADR-249 and the readiness fragment are unchanged: their R-K8-LINUX sentences say only that those arms are not gated on the non-blocking Linux job, which stays true. Reversibility CHEAP: six rows in one list. Acceptance of every residual stays at the Stage 9 GO. | Hub, Stage 7 Pass 1 disposition: F-04 to F-06 routed Tier 1 [ADJUST], the hub revising its own Stage 5 determination |
| DEV-13 | 7 | R-BRACE-PAST-OPERAND's pin (DEV-6: `AC-E007-K8-OPERAND-LIMIT`, beside `AC-E007-K8-OPERAND-AT`) is observable on macOS only. On Linux both sides of the bound hand the hook a payload above the per-argument limit, so the hook refuses the command at intake, in the strict direction, before the brace step runs, and the pinned direction cannot run there (DEV-12's rows). The pin becomes observable on Linux when #7835 lands and the suite hands the payload over without an argument; removing the two rows then forces it to hold there. This changes DEV-6's Stage 9 GO entry: the GO reads the residual as pinned on macOS, and unreached on Linux while #7835 stands. | Raised to the hub for Stage 9 GO |

## Approved Stage 4 plan (verbatim)

### Summary (30 seconds)

- **Scope.** One card, #8650 (P1, `size:L`), in one PR on the existing release branch. The plan is pinned at `fb8f9fe3`, which is also `origin/main`.
- **Currency.** The Mode R cache read is a HIT: all five currency operands are equal, so its rows are adopted. Composition is unchanged. The refresh outcome is **amend**, limited to the milestone description.
- **Two root causes, confirmed in the hook.** (a) A respell step declines the form. (b) The method cannot be read from the command, so a new record is needed: *write possible, method undeterminable*. Two corrections to that split:
  - The over-cap class is neither. It is a cost bound in the unparseable branch, whose plain twin is refused at every rung, so a record alone does not meet AC2.
  - Class 7b and the brace group past the bound re-open alternatives that ADR-234 (Accepted) rejected on cost. Each is a constrained Stage-5 choice.
- **ADR.** Recording class 6 and settling the over-cap class change decisions of ADR-234. A Stage-5 ADR is likely.
- **Release Class proposal: `novel`.** Posture: Standard / Deep / ALL / 30-day.
- **D-Version (recorded, not a question).** `versioned` (WV-1), bump class `minor`, next-free **`v6.08`** at the pin. The number is for display only.
- **Branch and posture.** D-C **SINGLE**, D-Concurrency **P0**.
- **Contention.** One path is shared with the one other open PR, #9480: the generated readiness registry. The second PR to merge regenerates it and never hand-merges it.
- **Hub actions.**
  - Add four Stage-3 sections the milestone description lacks; drafts are below.
  - Decide D-Crisp: whether to land the AC deltas on #8650.
- **Recommendation.** Keep #8650 whole. Split root cause (b) into a sibling slice only if Stage 5 sizes the card above L.

---

### Phase A0 — currency, re-review and reconciliation

**G-PL5 — Mode R cache read: HIT.** The briefing is comment 7610663017 on #9611 (issuecomment-7610663017), `emitted_at` 2026-12-11T05:08:00Z, part 1/1, written by a trusted author. The recompute ran at 2026-12-11T05:12Z under `pipefail`, and every read exited 0.

| Operand | Briefing | Recomputed | Equal |
|---|---|---|---|
| L1+L2 card-set fingerprint | `8fd0af7c…828d` | `8fd0af7c…828d` | yes |
| L3a milestone `updated_at` | 2026-12-11T05:09:23Z | 2026-12-11T05:09:23Z | yes |
| L3b description SHA-256 | `e3b915ac…3d72` | `e3b915ac…3d72` | yes |
| L4 `origin/main` | `fb8f9fe3` | `fb8f9fe3` | yes |
| L5 age | — | about 4 minutes, under 7 days | yes |

- **Card set.** It has 2 members. #9611 is excluded because its title is a Stage title. The in-scope card is #8650.
- **Re-read at 05:29Z.** `origin/main` and the milestone's `updated_at` were unchanged.

**Re-review artifact.** Stage 4 authors the header itself. The rows are adopted verbatim from the briefing (`rows_source: mode-r-cache`) and are not restated here.

```
issue_number: #8650
release_milestone: egress-residual-spellings-refused-or-recorded
stage: 4
spoke_author: Stage 4 Release Planning spoke
re_review_date: 2026-12-10
issue_body_revision: 2026-11-22T00:14:10Z
triage_decision_date: 2026-11-21
effort_tier: complex
rows_source: mode-r-cache · briefing comment 7610663017 on #9611 · emitted_at 2026-12-11T05:08:00Z
```

Adopted rows:

- **C2:** AC1, AC2, AC3, PC-1, PC-2, PC-3.
- **C1:** PC-4, PC-5.

No row is C3 and none carries a premise problem, so nothing routes to Tier 0. The C2 deltas are carried into the per-class table (§ Implementation Sequence) as Stage-5 inputs.

**Ticket-architecture reconciliation — clean.**

- **Revision dates.** The card body's last revision (2026-11-22) is later than every surface that governs it:
  - ADR-234: 2026-11-07.
  - Hook, suite, corpus and readiness fragment: last changed 2026-11-21.
- **Stale reference.** The only stale reference is the card's Environment commit anchor, which predates the pin (Mode R counted 20 hook commits). That is a C2 refresh, not a premise problem.
- **Post-filing hook change.** One hook change landed after filing: decoding bytes above 0x7F as U+FFFD (#9094). It states that it changes no verdict, and it does not change the ASCII escapes the decoder handles.
- **Architecture lens (advisory).** The release reshapes the rule inside its own guard, not through the shared canonicalizer. That matches ADR-234 decision 1, so there is no finding.

**A0.5 — G-PL1 (AC currency): PASS.**

- **Paths.** All four paths the AC cite exist at the pin (4 of 4). Control: a misspelled path reads absent.
- **Constants.** The rollout phase constant reads `shadow` and the parse cap reads 1,048,576, as AC1 and AC2 state.
- **Named issues.** #8315 is closed and #6195 is open.
- **The C2 deltas** change what the AC cover. None of them is a stale reference.

**A0.6 — G-PL2 (crisping): PASS, with deltas.**

- G1-02 (description actionable): pass. The card has a reproduction and an affected-files list.
- G1-04 (names files): pass. It names four.
- G1-05 (AC verifiable): pass. Three refinements remain open (AC1's shape set, AC2's class list, AC3's wording); D-Crisp routes them.

**A0.7 — G-PL3 (placement forward-check): not triggered.** The release base is `fb8f9fe3`, which equals `origin/main`. The mover log over that window has 0 rename or delete rows. Control: the same classifier over the 200 commits before the pin returns 131.

**A0.8 — G-PL4 (empirical repro): pass-through, corroborated.** #8650's reproduction is a behavioral run against a sandboxed hook copy, not a machine-runnable count. G-PL4 therefore records a documented pass-through. Mode R's live hermetic run at the same pin saw every class admitted with no record, so the defect still reproduces. There is no close-resolved and no re-scope-changed verdict.

**Parallelization-Map currency check: FINDING, routed Tier 1 [ADJUST].**

- **What is missing.** The milestone description has no `## Parallelization Map` section.
- **Why it is required.** The milestone was created 2026-11-22, after the convention was adopted, so it must carry the map. A missing map on such a milestone is a finding.
- **Probe.** 19 of 51 open milestones carry the header, which is the sensitivity arm; this milestone does not.
- **Re-scan.** No new hard edge (§ Dependency Graph), so the route is [ADJUST], not [SCOPE CHANGE].
- **Other gaps on the same route.** The description also lacks three more Stage-3 Bundle outputs:
  - the `### Release Outcome Statement` H3, which Stage-3 gate G3-11 blocks on;
  - a `Release-identity mode:` line;
  - a `## Release Class` section.

  Drafts of all four are in § Recommendations, for the hub to amend after Phase B.

**A0 confidence gate: CONVERGENT, outcome amend.**

- **Composition** is unchanged: the fingerprint is equal and there is one card.
- **The HIT is corroborated** by Mode R's live run at the same pin, and no G-PL4 verdict supersedes it.
- **Every gap is nameable:** four missing description sections and three AC deltas.
- **Outcome.** Amend, under its existing authorization: a `[BUNDLE AMENDMENT]` to the description by the hub, after Phase B. Reversibility / Confidence: CHEAP / HIGH.

### Phase A1 — milestone validation: PASS

- **Membership.** One in-scope card. It is open, `status: bundled` and `size:L`, and was triaged 2026-11-21 (Saturday).
- **Members.** None is closed, and none is labelled a duplicate.
- **Composition Lock.** Dated 2026-12-10 (Thursday).

### Phase A1.5 — domain practice

`domain_practice: { source: N/A — pipeline-internal release, date: 2026-12-10, domain: security }`

The class comes from the File Change Matrix: a guard hook, its suite, its differential corpus and its readiness fragment. That is a security control. It matches the shipped guide `core/standards/domain-best-practices/security.md`, and the previous release on this hook used the same class. The secondary domain is `software` (hook source and tests).

---

### Dependency Graph

*Phase A2: dependency-ordered sequencing, read from the GitHub Dependencies API.*

```
#8387  epic (open) ───────────────────────── parent ──────────────▶ #8650
#8315  (shipped 2026-11-07) ─ predecessor: shipped the respell walk and ADR-234 ──▶ #8650
#9106  PR (merged 2026-11-22) ── merge-order "after" ── SATISFIED ──▶ #8650
#8650  ── writes the record that graduation reads (soft) ─────────▶ #6195 (open)
#6195  ── may advance the -007 phase constant (soft, semantic seam) ▶ #8650
#9098  (open) ── constraint: brace-path cost ratio on Linux ──────▶ #8650
#9096  (open) ── constraint: 1 MiB fixture lost on Linux ─────────▶ #8650 (over-cap arms)
#8650  ── candidate successor for a cost-bound residual (conditional) ▶ #8660 (open)
#8650  ── merge-order "before" ──▶ guards-parse-hosts-and-heredocs-as-the-shell-does  (no milestone of that title: binds nothing)
```

- **Native dependencies.** #8650 has 0 `blocked_by` and 0 `blocking` edges. Sensitivity: the same endpoint returns 2 for issue `9306`.
- **Dependencies section.** #8650 has none.
- **In-bundle edges.** 0, because there is one card. **Waves:** 1.
- **Downstream milestone.** In one all-state listing of 351 milestones, 0 carry the title the merge-order line uses (exact match). The same listing carries this milestone's title (1).

---

### Implementation Sequence

*Phases A2 and A3: the sequence and the per-issue change specification.*

**Root-cause split, confirmed in `core/hooks/block-egress.sh` at the pin, with two corrections.**

**(a) A respell step declines the form.** The spelling is lexical: the shell resolves it to the verb or the method, but a step of the walk does not. The fix extends the step that declines.

**(b) The method cannot be read from the command.** The operand walk's write test has two outcomes only, so when no method is visible the walk moves on and records nothing. The record function is reached only after a write has been determined. Two shapes hand the operands to the verb at run time:
- class 6;
- class 6's while-read loop, whose operands also come from standard input.

Both need a new determination, *write possible, method undeterminable*. It should carry a distinct cause or position key, so that #6195's graduation can tell possible reads from determined writes.

**Correction 1 — the over-cap class is neither (a) nor (b).**
- **Where it lives.** In the unparseable branch. ADR-234 decision 6 stops that branch's second reader at the parse cap.
- **Its plain twin** is a literal verb in a command the scanner cannot tokenize. That twin is refused at every rung, so AC2's "plain twin's rung" means *refused*. A record alone does not meet AC2.
- **Stage 5 chooses one of three:**
  - refuse the class, measuring the transport premise first;
  - use a reader whose cost stays linear above the cap;
  - keep it open as a residual the operator accepts at Stage 9 GO, with a named successor (#8660 is the candidate).

**Correction 2 — two lexical classes re-open alternatives ADR-234 rejected.**
- **Class 7b.** This is decision 3's keep rule. The alternative that reaches it, a two-pass join, was rejected for adding an outer loop and per-line state to a security hook, for a sub-shape that could only ever reach the record.
- **The brace group past the size bound.** That bound is the brace step's own cost guard, and NG-PAST pins it.
- **Both** are constrained Stage-5 choices, not free extensions.

**Per-class scope table.** This table carries content items 2 and 9 and is a Stage-5 input. Classes are named by class only. The table's "Plain twin's rung" column gives the verdict the same write receives in its plain spelling at the same position.

| # | Class (card's naming) | Root cause and step | Plain twin's rung | Shell the spelling executes under | Corpus | Pinned arm that inverts |
|---|---|---|---|---|---|---|
| K1 | class 6: a list-builder takes the method and path on standard input | (b) | recorded (it sits behind a prefix command). AC1: a would-fire row at the current phase | bash, zsh | EG145, which leaves `open-eg-unreached` | — |
| K2 | class 6's while-read loop, operands from standard input | (b) | **Stage-5 decision (AC1):** record, refuse, or residual, with a testable discriminator | bash, zsh | a new row if expressible on one line, otherwise a suite arm | — |
| K3 | class 7b: a continuation inside a prefix command's option run | (a) keep rule. Constrained by Correction 2 | recorded | bash, zsh | none (needs a newline), so a suite arm only | `AC-E007-SP-G5` |
| K4 | zsh equals-command form | (a) command-word normalization | refused at the head of a segment from day one; recorded behind a prefix command | **zsh only** | ES090, which leaves `open-es-resid` | — |
| K5 | pathname-pattern command word | (a) command-word normalization. The fix reads a pattern that could match the verb as the verb, which over-reads in the strict direction | as K4 | bash, zsh, where the pattern matches an installed path | ES091, which leaves `open-es-resid` | — |
| K6 | respelled verb in an untokenizable command above the parse cap | neither (Correction 1) | refused at every rung | depends on how the runtime delivers a command over 1 MiB. **Stage 5 states this transport premise first** | none (over the corpus reader's argument-size limit), so a suite arm only, on the lowered-cap copy | `AC-E007-SP-U11` |
| K7 | brace group the step does not expand: nested, sequence, escape-bearing, all-empty | (a) brace step | as K4 | all-empty: **bash only**. Stage 5 names the shell for each other sub-form | new rows | — |
| K8 | brace group past the step's size bound | boundary: (a) with a re-shaped bound, or (b) | as K4 | bash, zsh | Stage 5 decides (row length) | `AC-E007-NG-PAST` |
| K9 | ANSI-C escape outside the decoded set (assigned by the readiness fragment) | (a) ANSI-C decode | as K4 | Mode R found that one sub-form reaches a real write. Stage 5 names it and its shell | new row(s) | — |
| K10 | redirection written against the word before it (fragment-assigned) | (a) redirection-word test | as K4 | bash, zsh | new rows | — (see R-6) |
| K11 | escaped or brace-expanded method value (fragment-assigned) | (a) method-value read. The walk takes the method value as written | as K4 | bash, zsh | new rows | — |

**Mode R C2 deltas, carried as Stage-5 inputs:**

1. AC2 gains the three classes the fragment assigns: K9, K10 and K11.
2. Brace arms: one arm per decline branch of the brace step.
3. K6's transport premise is stated before its disposition is chosen.
4. Every arm names the shell its spelling executes under (column above).
5. AC3 reads: *no refused or recorded write moves to allow.* The three pinned arms and EG145, ES090 and ES091 each move away from allow. They are declared intended tightenings.
6. Corpus scope:
   - the corpus line covers EG145, ES090 and ES091;
   - one new seed block adds rows for the one-line classes that have none (K7, K9, K10, K11, and K2 if it fits on one line).
7. K3 and K6 stay suite-arm-only unless the corpus reader is extended. A reader extension is a Stage-5 option, not an assumption.
8. K2's read-loop policy is a Stage-5 decision.
9. Affected steps (Mode R PC-1):
   - the brace step;
   - the ANSI-C decode;
   - the redirection-word test;
   - method detection;
   - the continuation keep rule;
   - command-word normalization;
   - the unparseable branch's second reader;
   - the record function.

   The brace cost arms are constraints.

**Change specification (A3).** The steps are ordered commits on one branch, at posture P0.

0. **Engineering Commit 0.** The plan file, slug-primary. The Commit-0 Survival Set maps to this plan as follows:
   - `domain_practice` label: § Phase A1.5
   - File Change Matrix: § File Change Matrix
   - CIAC: § Cross-Issue Acceptance Criteria
   - Verification Plan: § Verification Plan
   - `{{RELEASE_VERSION}}` stamp: the header Version cell, with bump class `minor` in the Bump Class row
   - Stage Applicability: § Stage Applicability Matrix
   - Release Class: § Recommendations
   - Implementation Sequence: this section
   - Baseline pin: `fb8f9fe37eeaee07bd4a8be82265a5077ed402c2`
1. **Red arms first.**
   - Write every class arm and its plain-form control.
   - Run them against the pre-change hook in the worktree's hook CI layout, and keep that red run as executed evidence (G-PR4).
   - Never push a failing-fixture commit ahead of its fix.
2. **Root cause (b).**
   - Add the new determination and its cause key on the record path.
   - Record K1.
   - Handle K2 per its Stage-5 decision.

   This step comes first because K3 and K8 may route to it.
3. **Root cause (a).**
   - Extend the steps for K4, K5, K7, K9, K10 and K11.
   - Then handle K3 and K8 per their Stage-5 choices.
4. **K6** per its Stage-5 disposition.
5. **Re-pins and corpus moves.**
   - Re-pin `SP-G5`, `NG-PAST` and `SP-U11`, each in the commit that inverts it.
   - Move EG145, ES090 and ES091 out of their open groups in the commit that changes each verdict.
   - Add the seed block.
6. **Readiness text.** One commit for the readiness fragment and the regenerated registry. The fragment changes are:
   - the Write-detection row;
   - the undetermined-spellings line;
   - every stated count of record causes;
   - the rollout paragraph;
   - References.
7. **ADR.** The Stage-5 ADR and the ADR index, if D-S5-ADR fires.

---

### File Change Matrix

One path per line, as `<path>  <VERB>  <intent>`.

```
# ── Engineering Commit 0 ──
release/releases/plans/egress-residual-spellings-refused-or-recorded_RELEASE_PLAN.md  ADD
# ── #8650 ──
core/hooks/block-egress.sh  EDIT  -007: the new undeterminable-method determination and its cause key on the record path; the brace step, ANSI-C decode, redirection-word test, command-word normalization, method-value read and keep rule per the per-class table; the unparseable branch's over-cap disposition
core/hooks/tests/block-egress.test.sh  EDIT  one arm per class and per brace decline branch, each beside a plain-form control and naming its shell; SP-G5, NG-PAST and SP-U11 re-pinned as declared tightenings; ratio arms for any changed step
core/hooks/tests/fixtures/walk-payload-corpus.txt  EDIT  EG145, ES090 and ES091 moved out of their open groups at their new verdicts; one seed block for the one-line classes with no row
core/rules/bypass-mode-readiness/block-egress.md  EDIT  the Write-detection row, the undetermined-spellings line, the cause count, the rollout paragraph and References
core/rules/bypass-mode-readiness.md  EDIT  generated; regenerated in every commit that edits the fragment
# ── conditional ──
core/hooks/tests/fixtures/README.md  EDIT  CONDITIONAL:CORPUS-SEMANTICS (a new verdict or group convention for an undeterminable-method record)
core/ADRs/ADR-*-egress-undeterminable-method-and-residual-rungs.md  ADD  CONDITIONAL:ADR-S5 (amends or supersedes ADR-234 decisions 3, 4 and 6 and its residuals paragraph; the number binds next-free)
core/ADRs/README.md  EDIT  CONDITIONAL:ADR-S5
```

**Read-only inputs**

```
core/ADRs/ADR-234-egress-respelling-takes-the-resolved-positions-rung.md  READ
core/ADRs/ADR-226-egress-prefix-walk-stops-on-the-gated-verb.md  READ
core/ADRs/ADR-205-a-refusal-record-carries-structure-never-the-command.md  READ
core/hooks/tests/setup-ci-layout.sh  READ
core/deploy/tools/build-hook-registry.py  READ
docs/scripts/setup-workspace.sh  READ
```

**Release-wide explicit non-scope**

```
core/deploy/deploy.sh  NOT EDITED
core/hooks/tests/test-runner.sh  NOT EDITED
core/rules/bypass-mode-readiness/_cross-cutting.md  NOT EDITED
```

**Why each is out of scope:**

- `deploy.sh`: its secret-scan set names this hook, but the release changes no member of that set.
- The runner: it is unchanged.
- `_cross-cutting.md`: it does not list the -007 record causes; only the block-egress fragment does. Stage 5 re-reads this if a cause is added.

**Executables, moves and placeholders:**

- There is no `ADD` row for an executable.
- No path is renamed, moved or deleted, so the mover set is empty.
- The ADR row is named by a glob because its number binds next-free (ADR-249 at the pin).

### Agent-Editability Read (A3.5)

The controls were read at `fb8f9fe3`.

- **Tier-0 floor (BLOCK-AUTONOMY-001).** Its case arms match:
  - three governance basenames, CLAUDE.md, OPERATIONS.md and RELEASE_PROTOCOL.md, at named locations;
  - the deployed settings file and the deployed hooks and rules directories.

  Its second stage matches those three basenames in any working tree of this repository.
- **Skill gate.** Its pattern needs a module, then `skills`, then a skill-name directory in the path.

No matrix path matches either control.

| Card | Write-set paths | Tier-0 ∩ | Skill-gate ∩ | Card class | Execution path |
|---|---|---|---|---|---|
| Commit 0 | the plan file | ∅ | ∅ (the skill-segment condition is false) | `unconstrained` | ordinary Engineering spoke |
| #8650 | the hook, its suite, the corpus, the fragment, the registry, and the conditional fixtures README, ADR and ADR index | ∅ | ∅ (the skill-segment condition is false) | `unconstrained` | ordinary Engineering spoke |

**Outside this read (not a file-tool write):** the Stage-12 hook-tier publish writes the deployed hooks directory, which the Tier-0 floor covers. D-HookDeploy governs it.

---

### Stage Applicability Matrix

| Card | S5 | S6 | S7 | S8 | S9 | S10 | S11 | S12 | S13 | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| #8650 | yes | yes | yes | yes | release, **Deep** | platform-satisfied | platform-satisfied | release | release | egress suite, corpus and both-direction differential at Stage 7; per-criterion verdicts at Stage 8 |

**Why no stage is skipped:**

- **Stage 5.** AC1 itself requires a Stage-5 decision. K2, K3, K6 and K8, the cause key and the ADR are all open mechanism questions on a security control.
- **Stages 7 and 8.** Every class changes a guard's verdict.

**What each later stage does:**

- **Stages 10 and 11** are satisfied by the pull-request diff and git. The hook carrier's dry run and pre-refresh snapshot are the preview and the rollback point for the deployed tier.
- **Stage 12:** merge, the atomic version claim, the hook-tier publish, and SHA-256 verification.
- **Stage 13:** the 30-day outcome window and ratification of any ADR. Mark #8650 as closed at Stage 13 when its criteria are met.

---

### Contention Map

*Phase A4: file contention, cross-PR overlap, structural blast radius and the In-Flight Release Roster.*

**Within the release:** one card, so every file is edited serially.

**Across milestones and pull requests:**

| Sibling | Shared surface | Class | Resolution |
|---|---|---|---|
| organization-protection-and-placement (#9480, draft) | `core/rules/bypass-mode-readiness.md`, the generated registry; both PRs regenerate it | generated, MULTI-WAY | Whichever merges second rebases and regenerates it with `build-hook-registry.py`. Never hand-merge it. `--check` runs on the merged head |
| #9480 | `core/hooks/tests/setup-ci-layout.sh`, the suite layout this release's verification runs through (read-only here) | soft (read-path coupling) | If #9480 merges first, Stage 7 re-runs the harness on the rebased head |
| #9480 | `core/deploy/deploy.sh` (its secret-scan set names this hook) and the controls register (its row for this guard is generic) | soft; this release edits neither | No action; Stage 9 A6.5 re-reads both |
| evergreen-cleanup-batch (#6195) | the -007 rollout phase constant in `core/hooks/block-egress.sh` | semantic seam | Stage 5 states each class's verdict at each rung. Stage 9 and Stage 12 re-read the constant (R-2) |
| guards-parse-hosts-and-heredocs-as-the-shell-does | the same hook file | soft | No milestone carries that title (0 of 351, all states), so this binds nothing until one is created |

#### Cross-PR Overlap Audit

**Baseline SHA:** `12d890c3e7a5e0299b7689ab56989dcf0a5f6db7`, re-recorded at the Stage 9 GO (GO-10) after `main` was merged into the release branch as `3359b08df`. The display version at this baseline is `v6.09`, which binds only at the Stage-12 atomic claim. The A0 pin and the release branch's original base was `fb8f9fe37eeaee07bd4a8be82265a5077ed402c2`, which equalled `origin/main` then.

**In-Flight Release Roster**

**Measured at:** `fb8f9fe3` · 2026-12-11T05:40Z · **Population:** n=1 sibling(s)

| Slug | PR | Head SHA | Bump-class | Carried label | Recomputed next-free | EDITSET ∩ FCM |
|---|---|---|---|---|---|---|
| `organization-protection-and-placement` | #9480 | `afacba6a` | UNRESOLVABLE: only the file list was read, per the brief. Its milestone declares `versioned · when-to-version: WV-1` | UNRESOLVABLE | `v6.08` if it is `minor` (the same slot) | `core/rules/bypass-mode-readiness.md` |

**Probe:**

- **Open pull requests**, limit 200: 1, a `release/*` head in draft. Control: the same reader on merged pull requests, limit 3, returns 3.
- **#9480's file list** was read whole (81 files) and compared with this matrix by exact path. It was re-read at head `afacba6a`: the head had moved from `827044d8` since the first read, and the intersection was unchanged. Sensitivity: the same comparison finds `core/hooks/tests/setup-ci-layout.sh`, a path known to be in that list.

This is a pinned measurement with no verdict. Stage 9 Phase A6.6 re-measures it.

**Structural sub-audit**

- **Movers.** No file is renamed, moved or deleted, so the mover set is empty.
- **Surface.** `SURFACE(R)` = {a minor version token}. #9480 (WV-1) may carry the same token. That is a Tier-S serialization point, and the atomic claim resolves it.
- **Stage 9 entry** re-runs `git log fb8f9fe3..origin/main --name-status --find-renames` against `SURFACE(R)`.

---

### Risk Register

| # | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| R-1 | **Over-refusing reads (class 6).** The undeterminable-method record cannot tell a read from a write. At `shadow` it only records, but once #6195 graduates the phase, the same determination refuses possible reads | Med | High | A distinct cause or position key, so graduation can count, review or exempt these records apart from determined writes. K2's policy has a testable discriminator. Each class's verdict is stated at shadow, warn and enforce | Stage 5, #6195 |
| R-2 | **The phase constant moves first.** `EGRESS_007_WIDENING_PHASE` reads `shadow` at the pin. If #6195 advances it before this release merges, every new record lands as a warning or a refusal | Low | High | Arms force the phase per rung, as the existing arms do. Stages 9 and 12 re-read the constant. A moved phase re-opens R-1 at the operator gate | Hub |
| R-3 | **Brace-step cost.** A re-shaped bound or new sub-forms add work to a step whose cost ratio is already over its bound on Linux (#9098) | Med | Med | The existing brace ratio and sensitivity arms stay in force on both platforms. Stage 5 states the new bound's growth class. #9098 stays the owner of the existing overrun and is not absorbed | Stage 5/7 |
| R-4 | **1 MiB fixture portability.** Over-cap arms built on a 1 MiB literal fixture are lost on Linux (#9096) | High if built that way | Med | K6 arms use the lowered-cap copy the SP-U11 family already uses, never a 1 MiB fixture. Linux CI reads them | Stage 6 |
| R-5 | **Pinned arms invert.** `SP-G5`, `NG-PAST` and `SP-U11` pin today's admission and turn red when the fix lands. EG145, ES090 and ES091 fail the open-group assertion once their verdicts change | Certain | Low | Re-pin each arm in the commit that inverts it and declare it an intended tightening. Move each corpus row out of its open group in the same commit | Stage 6 |
| R-6 | **AC3 precision movement.** Splitting an attached redirection off the word before it can turn a write refused today into an allow, when the remaining path is allowlisted | Med | Med | Declare a precision improvement only where the real interpreter shows the write goes to the allowlisted path; otherwise keep the refusal. Show both directions in the differential | Stage 5/7 |
| R-7 | **The over-cap disposition over-refuses.** Refusing untokenizable commands above the cap refuses any large command that gets past the fast-path gate | Med | High | Measure the transport premise first. Refuse only on the gate's respelling signal, or take the residual route with an operator-accepted successor | Stage 5 |
| R-8 | **Drift from an Accepted ADR.** Recording class 6, changing the keep rule, changing the brace bound or changing the unparseable reader's cap each changes decision 3, 4 or 6 of ADR-234, which is Accepted | High | Med | A Stage-5 ADR amends or supersedes the decisions it changes and is ratified at Stage 13. The fragment cites it | Stage 5/13 |
| R-9 | **A new cause changes a stated count.** The fragment says the rule has four named causes | Certain if a cause is added | Low | Update every stated count in the same commit, using the rename-cascade sweep. The record keeps ADR-205's shape: enumerated structure only, never the command | Stage 6 |
| R-10 | **Registry contention with #9480.** Both PRs regenerate the generated registry | Certain | Low | Whichever merges second rebases and regenerates. `build-hook-registry.py --check` runs on the merged head | Hub |
| R-11 | **Version slot.** #9480 is also `versioned` (WV-1), so both releases may claim the same minor version | Med | Low | Expected. The Stage-12 atomic claim binds, and `v6.08` is a display label, not a reservation | Hub |
| R-12 | **Spokes run under the deployed pre-change hooks.** Payload text can trip them, and a suite run outside the runner reports false failures | High | Med | Write fixtures with the file tools. Measure only through the documented runner after the CI-layout setup, from the worktree root, never against the deployed tier | Each spoke |
| R-13 | **Wall clock.** The egress suite, and the whole harness, run longer than a foreground call allows | High | Low | Run in the background with a completion notice, and run a single suite when one answers the question | Stage 6/7 |
| R-14 | **The card grows past size L.** Four classes were already added at the predecessor's Stage 7, and this table has eleven rows | Med | Med | Conditional split of root cause (b) into a sibling slice in this milestone (§ Recommendations) | Hub |
| R-15 | **K6's transport premise is unknown.** If a command over 1 MiB never reaches the hook, K6 is unreachable and any code for it is dead weight | Med | Low | Stage 5 measures delivery before choosing a disposition | Stage 5 |
| R-16 | **Rollback complexity.** Reverting the merge does not revert the deployed hook tier. The day-one classes (K4, K5, K7, K9, K10, K11) and a refusing K6 change verdicts as soon as they land | Low | Med | Revert, republish and verify by SHA-256. For immediate relief, restore the pre-refresh snapshot. Changes at the shadow rung (K1–K3, and K8 if recorded) change only the record, so a revert is not urgent for them. The tag is retained | Operator |

---

### Cross-Issue Acceptance Criteria

**Cross-Issue Acceptance Criteria**

None. The population was enumerated, and re-enumerated at Stage 7 after the Stage 5 split (DEV-3, DEV-4); the Stage 4 text enumerated {#8650} and 0 pairs:

- **In-scope cards:** {#8650, #9625, #9630}. The stage sub-tasks are excluded by their Stage-title pattern.
- **Card pairs:** 3 — {#8650, #9625}, {#8650, #9630}, {#9625, #9630} — each weighed:
  - Every pair shares one integrated limb: the corpus differential on the merged hook. Each card's own zero-movement criterion already grades it (#8650 AC-2, #9625 AC-3, #9630 AC-2). How the second and third read while #8650's declared precision rows (the `K10-PREC` arms, R-6) sit in the same suite is a Stage 9 GO item, so no CIAC is declared here that would settle it ahead of the operator.
  - The residual criteria (#8650 AC-1, #9630 AC-3) each name their own residuals and successors; none needs another card's result to be graded.
  - #9625's and #9630's classes are disjoint (run-time method or operands versus run-time command name or subcommand), so no criterion of one is met or broken by the other's change alone.

The integrated-release limbs a CIAC would carry are graded by the per-issue rows and by the release-level checks below.

**CIAC lint** on this body (`release/tools/verify-release-plan.sh --ciac-lint`): declared 0, flagged 0, exit 0. Its control is in § Model Provenance.

---

### Verification Plan

#### Per-Issue Verification

- **Who executes the suite-graded rows.** The documented runner at Stage 7, and the CI hook-test job on the PR. The plan verifier does not run them.
- **When label rows are bound.** At Engineering Commit 0, once Stage 5 has named the arms.
- **Red-before evidence.** Every red-before run on the pre-change hook is kept as executed evidence (G-PR4).

| Issue | AC | Verification Method | Expected Result |
|---|---|---|---|
| #8650 | AC-1 | [DEFERRED — runner `.claude/hooks/tests/test-runner.sh` at Stage 7 and on the CI hook-test job; the K3 to K11, BR-DECL and SP arm families] | Each remaining class (7b, zsh `=command`, the pathname-pattern command word, the over-cap untokenizable respelling, the brace group the walk does not expand, the ANSI-C escape outside the decoded set, the attached redirection, and the escaped or brace-expanded method value) is recorded and brought to its plain twin's rung. Each has an arm that is red on the pre-fix hook and green after, beside a plain-form control, naming the shell its spelling runs under, and there is one arm per brace sub-form (nested, sequence, escape-bearing, all-empty, past the size bound). The over-cap arm states how the runtime delivers a command above the cap. A class left open is a residual the operator accepts at this card's Stage 9 GO with a named successor owner; a limit declared only in the readiness fragment does not count. |
| #8650 | AC-2 | [DEFERRED — runner, as #8650 AC-1, and the corpus differential at Stage 7] | Over the egress suite, refuse-to-allow and record-to-allow movements are 0 other than a declared precision improvement (the K10-PREC arms, R-6). The inversions of the three pinned residual arms (`SP-G5`, `NG-PAST`, `SP-U11`) and of the open corpus rows this card owns (ES090, ES091) move away from allow and are declared intended tightenings. Control: the corpus reader's determinism arms read non-zero in the same run. |
| #8650 | AC-2a | `grep -c -E '^ES09[01].block-egress.open-' core/hooks/tests/fixtures/walk-payload-corpus.txt` expect 0 | ES090 and ES091 have left `open-es-resid` (2 at the pin). |
| #9625 | AC-1 | [DEFERRED — runner, as #8650 AC-1; the MU-LB, MU-RL, MU-VAR-METHOD and MU-VAR-OPERAND arms, and MU-CAUSE] | Each run-time-supplied shape (a list-builder, a while-read loop, a method value that is not a literal, an expansion-led operand) writes a would-fire row at the rule's current phase under the cause `method-undeterminable`. Each arm is red on the pre-fix hook and green after, beside a refused plain-form control (`MU-CTL`), and names its shell. The row keeps the existing record shape: no key is added and the command is never written (`MU-CAUSE`). |
| #9625 | AC-2 | [DEFERRED — runner, as #8650 AC-1; MU-DETERMINED, MU-OKPATH, MU-ENFORCE and the suite's cause-set literal] | The determination fires only when the walk found no determined write: a determined write keeps its existing cause (`MU-DETERMINED`), and a visible literal path the rule's scope allowlists is allowed with no row (`MU-OKPATH`). At the enforce phase the verdict function refuses with the new cause's own remediation, not the add-an-allowlist-row remediation (`MU-ENFORCE`). Every surface that states the cause count or set names the new cause: the hook, the readiness fragment, the generated registry and the suite's cause-set literal. |
| #9625 | AC-3 | [DEFERRED — runner, as #8650 AC-1, and the corpus differential at Stage 7] | Over the egress suite and the corpus, refuse-to-allow and record-to-allow movements are 0. The only arms that move toward allow are the K10-PREC arms, #8650's declared precision improvement: Stage 8 grades this criterion on that card-attributed reading, and the literal whole-suite reading goes to the operator at the Stage 9 GO. EG145's move to recorded is declared an intended tightening. |
| #9625 | AC-3a | `grep -c -E '^EG145.block-egress.open-' core/hooks/tests/fixtures/walk-payload-corpus.txt` expect 0 | EG145 has left its open group (1 at the pin). |
| #9630 | AC-1 | [DEFERRED — runner, as #8650 AC-1; the CD arms at the command word, CD-SUB, CD-PFX and CD-GROUP] | Each write-shaped sub-form whose command word or subcommand is built from an expansion reaches the rung its plain spelling reads, at the command word, at the subcommand (`CD-SUB-*`) and behind a prefix (`CD-PFX-*`). Each arm is red on the pre-fix hook and green after, beside a refused plain-form control, and names its shell. The brace-group form (`CD-GROUP`) is covered once the brace-expansion step has run. |
| #9630 | AC-2 | [DEFERRED — runner, as #8650 AC-1, with the real-world line sample and the corpus differential at Stage 7] | Precision: read-shaped commands drawn from this repository's own usage, whose command word or subcommand carries an expansion, read the same before and after in both shells, except the one line DEV-7 records, which goes to the Stage 9 GO. The near controls, reads and allowlisted paths (`CD-READ`, `CD-SUB-READ`, `CD-ADJ-READ`, `CD-OKPATH`, `CD-NEAR-*`), do not move. Refuse-to-allow and record-to-allow movements over the egress suite and the corpus are 0, read as #9625 AC-3 reads them. |
| #9630 | AC-3 | [DEFERRED — reviewer read of the readiness fragment and ADR-249 at Stage 7, and of each residual's successor at the Stage 9 GO; W4c and W4c-pair] | The readiness fragment and ADR-249 state exactly the forms covered. The variable command word moves from known instance to covered only where `W4c` and `W4c-pair` assert the covered form, and every form left open, at least R-CD-NOTEXT, is named as a residual with its successor. |

**AC baseline.** The criterion counts, read from the three card bodies on 2026-12-12 (Saturday), after the Stage 5 split (DEV-3, DEV-4), against the release head at that read. The rows above were re-bound to those bodies at Stage 7, in the first DT→Engineering fix pass; the Stage 4 read was one card with three criteria, against the pin. If a count no longer matches, that is the mechanical signal to re-bind the rows.

`ac_baseline: { #8650: 2, #9625: 3, #9630: 3, read_at: 988d45b199a1830382d44242fe0d74f06ea3e697 }`

**Control for the corpus probes.** At the pin, each probe returns its non-zero count (1 and 2), read with both the local grep and the system grep. The same pattern shape over two open rows that no card in this release owns (EG146, EG148) returns 2, at the pin and at the release head. A post-fix 0 therefore reads movement, not a broken probe. The Stage 4 control named EG149, which #9630 now owns and moves.

#### Release-Level Verification

- [ ] **File integrity.** The delivered diff matches the unconditional rows, and every conditional that fires is promoted.
- [ ] **Hook suites.** The runner reads FAIL 0. The egress suite's Total is at or above its Total at Engineering Commit 0 plus the arms added. That Total is read by the runner at Commit 0; Stage 4 does not measure it.
- [ ] **Corpus identity.** At the pin: SHA-256 `ebf9689a7ca94e020979ca43358a990c30cecb65d8abbf881884f4266f70bc9f`, 1,895 rows. Of those, 1,453 are destructive (12 open) and 442 are egress (7 open). Recorded again at Stages 7 and 9.
- [ ] **Registry freshness.** `build-hook-registry.py --check` on the release head, and again after a rebase over #9480 if it merges first.
- [ ] **CIACs.** None (enumerated above).
- [ ] **Stage-12 instance verification.**
  - After the publish, the deployed `block-egress.sh` equals the merged source by SHA-256.
  - Sensitivity arm: before the publish, the deployed copy equals the pre-merge source, whose first 12 hex characters at the pin are `88807c6e7b7a`.
  - Then two fresh-session checks: a plain-form refused write is still refused, and a benign command is allowed.

---

### Delivery Strategy

*Phase A5: plan assembly.*

| Aspect | Decision |
|---|---|
| Implementation approach | Sequential, at posture **P0** |
| Commit strategy | Engineering Commit 0 is the plan alone. Then come the red arms, then each fix with its arms, then the readiness text with the regenerated registry. Messages carry the `release(egress-residual-spellings-refused-or-recorded):` prefix and a reference-only `(#8650)` |
| Review approach | One PR for the milestone (topology **SINGLE**), in draft until the Stage 9 gate. The close keyword appears only in the PR body's Issue References block |
| Rebase | Before Stage 12, if #9480 has merged: bring `main` into the branch, regenerate the registry, re-run the harness, and re-derive D-Version |
| Deployment mechanism | A git merge, then the hook-tier publish per **D-HookDeploy**. No skill package or mirror member changes |

### Rollback Strategy

| Path | When | Steps | Complexity |
|---|---|---|---|
| Pre-merge revert | A class misbehaves on the branch | Revert that class's commits (the history is linear), then re-run the runner. A re-pinned arm reverts together with its change | Low |
| Post-merge revert | A defect is found after the merge | Revert the merge commit on a fix branch, so the hook, suite, corpus, fragment and registry revert together. Republish the hook tier and verify by SHA-256 | Medium |
| Immediate relief | A refusal storm or a fail-closed loop on the instance | The operator restores the pre-refresh hook snapshot with the hook carrier's restore option, then follows the revert path. The version tag is retained, never deleted | MODERATE overall |
| Forward fix | A narrow, understood defect | A fix branch through the pipeline | Low |

Order matters. A revert of the merge does not reach the deployed tier, so every post-merge path ends in a republish. The cost of rollback sits in the classes that change a verdict on landing; the shadow-rung records do not.

---

### Quota Budget

*Phase A6: quota-budget pre-check, Checkpoint A (terminal).*

- **Verdict:** PASS, per `quota-budget-protocol.md` Checkpoint A.
- **Parallel-eligible spokes per parallel stage** (from the Stage Applicability Matrix): Stage 5: 1 · Stage 7: 1 · Stage 8: 1.
- **Per-spoke cost estimate:** an ordinal band by size: 1 × `size:L`, moderate to high (source: heuristic). Stage 7 also holds the harness run, which is wall clock, not draw.
- **Assumed or stated remaining usage-window envelope:** UNSTATED.
- **Estimated cumulative draw (worst parallel batch):** about 5 % of one window, for one spoke. [ASSUMPTION – CONFIRM: this projects an observed per-spoke figure; it is not a measurement.]
- **Routing:** PASS, proceed. Stage 6 is serial and does not batch.
- **Note:** Checkpoint B re-validates at every Agent-tool launch and is the load-bearing gate. It also gates the host-API quota, which this plan-time estimate does not read. The bands are `[CALIBRATE-AFTER-3]` MEDIUM.

---

### Recommendations

**Phase B (operator).** The operator approves, modifies, splits or holds the plan. On approval, the plan is committed to the release branch as its first file (Engineering Commit 0), and the operator renders the Release Class at B3. These five items are for the operator:

- the D-decisions below;
- the Release Outcome Statement;
- the Release Class;
- the Parallelization Map;
- the merge/split recommendation.

#### Hub actions (Tier 1 [ADJUST], after Phase B)

1. **Amend the milestone description** with the four drafts below, under a `[BUNDLE AMENDMENT]` entry:
   - the Release Outcome Statement;
   - the Release-identity mode line;
   - the Release Class section;
   - the Parallelization Map.
2. **D-Crisp**, below.

#### D-decisions (D-Gate Template)

##### D-ReleaseClass: which Release Class does this milestone carry?
- **Gate input:** this plan's trigger evidence (§ Release Class proposal) and `release-class-taxonomy.md`.
- **Gate decision:**
  - (A) `routine`
  - (B) `novel`
  - (C) `cross-cutting`
  - (D) `hotfix`
- **Blocks:** the milestone description's Release Class section (Stage 3 Phase B3 authoring, here a hub amendment), and the per-class posture downstream: Stage-5 activation bias, Stage-9 review depth and the Stage-13 outcome window.
- **Upstream compatibility:** N/A. Release Class is internal platform taxonomy and has no Anthropic upstream surface.
- **Reversibility / Confidence:** CHEAP / HIGH. The class can be re-classified later with operator approval, per the taxonomy's Re-Classification Protocol.
- **Design-Principle Conformance:** N/A. No design-principle `scope_predicate` matches a classification decision.
- **Recommendation: (B) `novel`.**

##### D-Version: recorded determination, not a question
- **Release-identity mode: `versioned`.** The when-to-version rule returns **WV-1**, because this release changes what a hook does (`RELEASE_PROTOCOL.md` § Versioning). The milestone has no `Release-identity mode:` line; the hub adds the draft below.
- **Bump class: `minor`.** This matches the Bump-Class Selection Guide row "Protocol text addition or modification": the guard logic and its readiness text change within the existing structure, which is the class the previous release on this hook used.
  - Not `major`: no new skill, no new governance file, and no change to a skill's behavior.
  - Not `patch`: the release is not shipped alone as a hotfix of one release.
- **Next-free at the pin: `v6.08`.** This is the adapter's own allocation: `release/tools/claim-version.sh --sha fb8f9fe3… --bump minor --dry-run` exited 0 and pushed no tag. The highest existing tag is `v6.07`, so the claimed-set reader was seen working.
- **What binds, and when.** The number is for display only. The plan stays slug-primary with `{{RELEASE_VERSION}}`. The number is re-verified at Engineering Commit 0 and binds at the Stage-12 atomic claim, where #9480 may take the slot first (R-11).
- **Escalation valves.** Neither (B) nor (C) holds:
  - (B) is a deliberate version-less close-out, which does not apply.
  - (C) would need a concurrent release KNOWN to be claiming the computed slot. #9480 is `versioned`, but its bump class cannot be resolved from its file list.

  So (A) is recorded, with no operator click.
- **Blocks:** the Stage-12 atomic version claim. The branch and plan-file names are slug-primary and are not blocked.
- **Upstream compatibility:** N/A. Version identity is internal to the platform.
- **Reversibility / Confidence:** CHEAP before Engineering; CHEAP for filesystem identity after Commit 0. The residual is MODERATE, limited to display values copied into sub-task bodies. Confidence: HIGH.

##### D-C Branch Topology: SINGLE or OPTION-A?
- **Gate input:** one card. The release branch `release/egress-residual-spellings-refused-or-recorded` exists at the pin.
- **Gate decision:**
  - (A) SINGLE: one branch, one PR.
  - (B) OPTION-A: stacked branches.
- **Blocks:** the Stage-6 dispatch shape.
- **Upstream compatibility:** N/A, because this is not a skill surface.
- **Reversibility / Confidence:** CHEAP / HIGH.
- **Design-Principle Conformance:** N/A, because no `scope_predicate` matches a branch-shape decision.
- **Recommendation: (A) SINGLE.** A single card has nothing to stack, and the milestone ships as one PR.

##### D-Concurrency Posture: the Stage-6 parallelism posture
- **Gate input:**
  - the Contention Map: one card, one generated-file edge outside the release;
  - D-C SINGLE;
  - one wave.
- **Gate decision:**
  - (A) P0, fully serial.
  - (B) a non-serial posture per `parallelism-posture-taxonomy.md`.
- **Blocks:** Stage-6 dispatch.
- **Upstream compatibility:** N/A.
- **Reversibility / Confidence:** CHEAP / HIGH.
- **Design-Principle Conformance:** N/A, because no `scope_predicate` matches a sequencing decision.
- **Recommendation: (A) P0.** SINGLE maps to P0, and every class lands in the same four files.

##### D-Crisp: land the Mode R C2 deltas on #8650's body before Stage 5?
- **Gate input:**
  - A0.6 passed with three refinements: AC1's shape set, AC2's three fragment-assigned classes, and AC3's wording ("no refused or recorded write moves to allow").
  - The Environment anchor needs a refresh.
- **Gate decision:**
  - (A) Edit the card body with `gh issue edit`, keeping the criterion ordinals so the AC baseline stays 3. Record a deviation-log entry.
  - (B) Carry the deltas only as Stage-5 inputs in this plan.
  - (C) Hold the deltas for Stage 5 to decide.
- **Blocks:** Stage 5 entry. Stage 8 grades the card's own criteria.
- **Upstream compatibility:** N/A.
- **Reversibility / Confidence:** CHEAP / HIGH.
- **Design-Principle Conformance:**
  - (A) ALIGNED with DP-3 (Maintainability, `build-philosophy.md:50`): the criteria keep a single source. ALIGNED with DP-6 (the body was read in full at A0).
  - (B) **CONFLICT** with DP-3: the criteria would live in two places, and Stage 8 grades the stale copy. Mitigation: Stage 8 reads this plan's table. MODERATE, so annotate and proceed.
  - (C) N-A.
- **Recommendation: (A).**

##### D-HookDeploy: how the merged hook reaches the deployed tier
- **Gate input:**
  - The Stage-12 Operational Deployment Manifest convention: a release that edits `core/hooks/**` is not propagated by the deploy script, and must propagate (the default) or record a tracked deferral.
  - The deployed hooks directory sits under the Tier-0 floor.
- **Gate decision:**
  - (A) **Propagate.** Run the targeted refresh, which is operator-side, or a full update. Verify every edited file by SHA-256 against its merged source. If Tier 0 refuses, fall back to a user-side handoff.
  - (B) **Record-deferred**, with a tracked follow-up.
- **Blocks:** the Stage-12 deployment step.
- **Upstream compatibility:** N/A.
- **Reversibility / Confidence:** MODERATE / HIGH.
- **Design-Principle Conformance:**
  - (A) ALIGNED with DP-5 (Stability: a stale deployed guard would be a silent failure). ALIGNED with DP-8 (Security: the deployed guard enforces the merged rule).
  - (B) **CONFLICT** with DP-8: the fix is merged but not enforced. Mitigation: a tracked deferral. EXPENSIVE, so HALT for operator sign-off.
- **Recommendation: (A).**

#### Stage-5 decision candidates (inputs to Stage 5, not Stage-4 gates)

- **D-S5-READLOOP (K2):** record, refuse, or residual, with a testable discriminator. The card's AC1 requires this decision.
- **D-S5-OVERCAP (K6):**
  - refuse, after the transport premise is measured;
  - a reader whose cost stays linear above the cap;
  - or a residual the operator accepts, with a named successor (#8660 is the candidate).
- **D-S5-OPTRUN (K3):**
  - a two-pass join, re-opening ADR-234's strongest rejected alternative;
  - a narrower keep-rule change;
  - or a residual the operator accepts.
- **D-S5-BRACEBOUND (K8):** a re-shaped bound whose growth class is stated, held to the existing ratio arms (R-3); or the record path.
- **D-S5-CAUSE:** a new cause value or a position key for the undeterminable-method record. Either keeps ADR-205's record shape, and every stated count is updated (R-9).
- **D-S5-ADR:** amend or supersede ADR-234 decisions 3, 4 and 6 and its residuals paragraph, for ratification at Stage 13.
- **D-S5-REDIR-PREC (K10):** which split movements are declared precision improvements (R-6).

#### Release Class proposal

**Class: `novel`.** Posture: engagement density **Standard**, Stage 9 review depth **Deep**, Stage 5 activation bias **ALL**, Stage 13 outcome window **30-day**.

Trigger evidence:

- **Novel (b) fires.** The release carries at least one D-class decision. The card's own AC1 requires a Stage-5 decision, and K3, K6, K8 and the cause key are open decisions.
- **Novel (a) fires conditionally**, through a Stage-5 ADR that amends ADR-234 (Accepted).
- **Routine (a) fails.** The card is P1 and `size:L`, not P3/P4 and S/M.
- **Cross-cutting does not fire:**
  - 0 pipeline or stage files;
  - one rule surface (the fragment and its generated registry), short of the three governance surfaces the trigger needs;
  - 0 in-bundle edges.
- **Hotfix is considered and rejected.** Triggers (a), (b), (c) and (d) all hold: a P1 defect in deployed behavior, one issue, corrective scope, and versioned mode. But the hotfix posture skips Stage 5, and this card's AC1 requires a Stage-5 decision. The undeterminable-method record is also a new rollout-record determination. A P1 fix that introduces a new protocol is not a hotfix (the taxonomy's anti-pattern).

#### Merge/split recommendation

**Keep #8650 whole: one card, one branch, one PR.**

Why:

- Every class lands in the same files: the record path, the egress suite, the corpus and the fragment. A split would serialize on identical files with no parallel gain at P0.
- Root cause (b) is a likely dependency of K3 and K8, so a split would create a cross-card edge.

**Conditional split.** If Stage 5 sizes the card above L, split root cause (b) into a sibling card in this milestone:

- the slice holds K1 and K2, plus K6 if its disposition is a record or a new reader;
- it stays on the same branch and in the same PR;
- it is ordered first.

It does not become a separate milestone.

#### Release Outcome Statement — draft for the milestone description

```markdown
### Release Outcome Statement

**AFTER** — Every residual spelling of a write that BLOCK-EGRESS-007 exists to catch reaches the rung its plain form reaches: refused at the head of a segment from day one, recorded behind a prefix command, and recorded as a possible write where the method cannot be read from the command, so a rollout phase can refuse what it records. A class left open is one the operator accepted at Stage 9 with a named successor owner.

**BEFORE** — The respelled forms the previous egress batch left open (arguments on standard input, a continuation inside a prefix command's option run, the zsh equals-command form, a pathname-pattern command word, a respelled verb above the parse cap, the brace groups the walk does not expand, ANSI-C escapes outside the decoded set, an attached redirection, and an escaped or brace-expanded method value) pass the rule with no record, so no rollout phase can ever refuse them.

**Actor(s):** any session whose commands pass through the egress guard; the deployed hook bundle; the -007 graduation work, which reads the record.

**Success Indicator:** each class's arm passes beside its plain-form control in the egress suite; corpus rows EG145, ES090 and ES091 leave their open groups at their new verdicts; the differential shows no refused or recorded write moving to allow except a declared precision improvement; and at Stage 12 the deployed `block-egress.sh` equals the merged source by SHA-256.

**Limb owners:** a residual spelling at the head of a segment is refused as its plain form is → #8650 · a residual spelling behind a prefix command is recorded as its plain form is → #8650 · a write whose method cannot be read from the command is recorded as a possible write → #8650
```

#### Release-identity and Release Class — drafts for the milestone description

```markdown
Release-identity mode: versioned · when-to-version: WV-1

## Release Class

Class: novel · engagement density Standard · Stage 9 review depth Deep · Stage 5 activation bias ALL · Stage 13 outcome window 30-day
```

#### Parallelization Map — draft for the milestone description

```markdown
## Parallelization Map (recorded 2026-12-10)

**Verdict:** Tier-B soft-coupled — bidirectional scan; no hard edge.

| Other milestone | Direction | Edge type | Body confirmation |
|---|---|---|---|
| organization-protection-and-placement | bidirectional | file-contention | Its PR's file list meets this release's matrix at one path, the generated readiness registry (exact-path comparison; sensitivity: the same comparison finds the suite layout script). The second merger regenerates the registry. Version slot: both are versioned (WV-1); the atomic claim resolves it. |
| evergreen-cleanup-batch | bidirectional | soft | The -007 graduation card advances the rollout phase this release records against, and consumes the record this release writes. |

The merge-order line names a successor milestone (guards-parse-hosts-and-heredocs-as-the-shell-does) that no milestone carries (0 of 351, all states); it binds nothing until created. The in-flight PR the line names first is merged (2026-11-22): satisfied. Native dependencies on the member card: 0 blocked-by, 0 blocking.

**Reconfirm procedure:** the Stage-3 A9.6 template's block, unchanged.
```

#### Held for Stage 13 (not filed during this run)

1. **Two open corpus rows have no owning card** in the readiness fragment: the `watch` command word and a variable command word. Carried from Mode R; a follow-up candidate for Phase A10.5.
2. **The merge-order line names a milestone no milestone carries** (0 of 351, all states). At Stage 13, reconcile the line or create the milestone.
3. **The milestone reached Stage 4 without four Stage-3 outputs**, one of them the Outcome Statement that Stage-3 gate G3-11 blocks on. This is a process observation about how the bundle was composed (it is described as "composed in a backlog review").

**Control firings:** BLOCK-TRASH-001, BLOCK-TRASH-003. Both fired on scratch cleanup, not on any planning action.

- **BLOCK-TRASH-001** refused a cleanup deletion written with a variable path. The command was reworded to explicit paths.
- **BLOCK-TRASH-003** then refused deleting a scratch control file outside the workspace. That deletion was not re-attempted; the file stays in the session's own scratch area.

---

### Model Provenance

Model: `opus`, resolved from `platform-config.toml [spoke_runtime].default_spoke_model`. The runtime reported the Opus model family.

CIAC lint (G4-06), run on this body: `declared=0 parsed=0 clean=0 declared-deferral=0 flagged=0`, exit 0. Control: the same lint on the previous release plan for this hook reads `declared=4 parsed=4`, so the reader is live.

Post-push mergeability: n/a (no push at Stage 4)

## Change Description

### Outcome

BLOCK-EGRESS-007 now reads every spelling of a `gh api` write that ADR-234 left unrecorded the way the shell resolves it, so each reaches the rung its plain spelling reads: refused at the head of a segment, recorded behind a prefix command. A call whose method or operands arrive only at run time is recorded under a fifth cause, `method-undeterminable`, and a command word or subcommand built from a parameter expansion is read as what it could be. ADR-249 records the decision and partially supersedes ADR-234.

### Issues resolved

| # | Outcome (one line) | Status |
|---|---|---|
| #9625 | A call whose method or operands the hook cannot see is recorded as a possible write, never allowed with no record and never refused on day one | DONE |
| #8650 | Every residual spelling ADR-234 declared — patterns, zsh's equals and attached-group forms, every brace form, escapes, attached redirections, continued option runs, over-cap respellings, respelled method values — reaches its plain twin's rung; one operand brace form past the bound stays open as residual R-BRACE-PAST-OPERAND | PARTIAL |
| #9630 | A command word or subcommand that carries a parameter expansion is read at the head, at the subcommand and behind a prefix; R-CD-NOTEXT stays open; one read of the repository's own tooling moves to recorded, as its plain twin is | PARTIAL |

### Key decisions

- **D-ReleaseClass:** `novel` — the rule gains new readings and a new cause.
- **D-C Branch Topology / D-Concurrency Posture:** SINGLE, P0 — three cards on one branch and one PR, built in order.
- **D-Crisp:** (A) — #8650's criteria were refined on the card before Stage 5.
- **D-HookDeploy:** (A) — the merged hook is propagated at Stage 12 and verified by SHA-256 against its source.
- **Collective Review, CD-1:** (B) — the whole run-time class built as #9630; its residual R-CD-NOTEXT goes to Stage 9 GO.
- **ZG-a:** built — the gate's paren and bar alternative, measured at 0.14 percentage points of the verb-free documentation lines against the 1-point fallback threshold.
- **W4c:** inverted — the look-ahead's run-time determination reaches a variable command word behind a prefix command's option run, and no read-shaped real-world line or near control moves for it.

### Reversibility

**MODERATE — MEDIUM confidence.** `git revert` of the release merge restores ADR-234's readings, effective on an instance once the hook bundle is republished; records already written under `method-undeterminable` keep their shape, and each locator, gate alternative and the decline sit on their own marked line.

### Downstream impact

- The egress graduation card must read the `method-undeterminable` population before the phase advances past `shadow`: two read shapes are recorded as possible writes (a quoted single operand that opens with an expansion, and a list-builder call whose appended operands are only a path).
- Stage 9 GO decides four items: R-CD-NOTEXT, R-BRACE-PAST-OPERAND, the one moved real-world read (DEV-5 to DEV-7), and where R-CD-NOTEXT's decline ends at the determination's bound (DEV-11).
- R-K8-LINUX: the brace step's ratio arm and the transport arm are not gated on the Linux job; the Linux cost-ratio card is their successor.
- The deployed hook changes only at Stage 12 propagation (D-HookDeploy (A)).

### Cross-references

- Release plan: this file, top section.
- Milestone: `egress-residual-spellings-refused-or-recorded`.
- Decision record: `core/ADRs/ADR-249-egress-residual-spellings-refused-or-recorded.md`; the rule's readiness fragment: `core/rules/bypass-mode-readiness/block-egress.md`.
- User-facing release notes: authored at Stage 13 Close per `release/references/standards/release-notes-standard.md`, at the path the Stage-12 version claim binds.
