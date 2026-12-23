<!-- reference-durability: allow-link -->
# Release Notes Standard — User-Facing Notes (Runbook + Template)

## Purpose

Defines the canonical structure, voice, and content rules for **user-facing release notes** produced at Stage 13 Close. Every pmo-platform release emits exactly one user-facing note at `release/releases/notes/vX.Y_RELEASE_NOTES.md`, in addition to the engineering-facing `RELEASE_LOG.md` row and the implementation-facing release plan file.

**Three-artifact chain.** Release notes are the user-facing third artifact in the Outcome (pre-execution intent, per the Stage 3 outcome-statement spec → see [`release-outcome-statement-template.md`](../specs/release-outcome-statement-template.md)) → Change Description (post-engineering operator-facing, per the Stage 6 Change Description Protocol → see [`release/governance/RELEASE_PROTOCOL.md`](../../governance/RELEASE_PROTOCOL.md) § Change Description Protocol) → Release Notes (post-merge user-facing, this standard, Stage 13) chain. Outcome anchors WHAT WILL CHANGE; Change Description summarizes WHAT DID CHANGE for the operator; Release Notes communicate WHAT IT MEANS for the user.

This document is both a **runbook** (guidance for authoring a note — tone, depth, topic selection) and a **template** (Part 1: a copy-paste scaffold the agent literally copies as its starting draft). The frontmatter contract is defined separately in [release-corpus-schema.md](release-corpus-schema.md) and composed in at authoring time.

## Audience

Notes serve two audiences with one document, layered.

**Layer A — Anyone using the platform.** Project leads who consume status outputs, anyone who invokes a skill, anyone who reads project artifacts. They want a one-line answer to *"did anything change for me?"* and a path to action if it did. They will not open `core/rules/` or read git diffs. Layer A content uses plain language and the user-observability filter (§2.1).

**Layer B — The workspace operator.** The person auditing what shipped, when, and why. They want enough operator-grade detail to confirm the release plan was executed faithfully. Layer B content uses narrative — not raw audit trail — and links to `RELEASE_LOG.md` for the dense audit record.

The two layers are physically separated in the note (Sections 6a vs. 6b — see Part 1 Template). Layer A appears above Layer B. A reader who only needs the user-facing answer stops at the end of Section 6a; an operator continues to Section 6b for the audit narrative.

## Definition

A user-facing release note is a versioned markdown file that answers, in plain language:

1. What changed for me, the platform user, in this release?
2. Does this affect me?
3. Do I need to do anything?
4. What if it breaks?
5. Where do I report problems?

The note is NOT:

- An engineering audit trail (that is `<OPERATOR_INSTANCE_RELEASE_LOG_PATH>` + release plan files)
- A commit log (git history is canonical)
- A marketing announcement
- An exhaustive list of every change — completeness is a non-goal; user-relevance is the goal

## File Location, Naming, Frontmatter

- Path: `release/releases/notes/vX.Y_RELEASE_NOTES.md`
- Path, version-less release: `release/releases/notes/_unversioned/<slug>_RELEASE_NOTES.md` — a release that ships with Tag `(none)` has no version stem to name, so its note is written to the `_unversioned/` bucket
- One file per release, a patch release included
- Filename version matches the Milestone version exactly (e.g., `v1.03_RELEASE_NOTES.md`)
- Notes are flat in `releases/notes/`. The one permitted subfolder is `_unversioned/`, which holds the notes of version-less releases; it is written by `release/tools/automated-closeout.sh` `notes_rel_path()` and mirrors `plans/_unversioned/` and `releases/registers/_unversioned/`. **No other subfolder is permitted** — in particular, notes are not sharded by major version (that scheme governs `releases/plans/` only, per ADR-092).
- **PLAN-filename note:** the corpus linter (`core/deploy/tools/lint_release_corpus.py` `CANONICAL_FILENAME_RE`) admits the three-component patch form `vX.Y.Z` for a release **PLAN** filename (e.g., `v3.65.1_RELEASE_PLAN.md` for a hotfix that carries its own plan). This concerns the **plan** filename; a hotfix that ships as `vX.Y.Z` also has its own `vX.Y.Z_RELEASE_NOTES.md`, which the close-out writes.
- Frontmatter schema: see [release-corpus-schema.md](release-corpus-schema.md). Required fields (6): `version`, `date`, `type`, `issues`, `pr`, `links`. Optional fields (7): `reversibility-tier`, `themes`, `summary`, `requires_action`, `breaking`, `components`, `followups`. Five of the seven optional fields exist specifically to make the release-notes corpus searchable by agents — see [release-corpus-schema.md §Field-utility notes for agent search](release-corpus-schema.md#field-utility-notes-for-agent-search).

---

## Part 1 — Template (copy-paste scaffold)

Copy the block below as the starting draft for any release note. Inline guidance lives in HTML comments (`<!-- agent: ... -->`) — strip them before commit (Stage 13 lint enforces).

```markdown
---
version: vX.Y
date: YYYY-MM-DD
type: note
issues: ["#N", "#M"]
pr: "#PRN"
links:
  plan: release/releases/plans/v<MAJOR>/vX.Y_RELEASE_PLAN.md
  log_anchor: "#vX-Y-slug"
reversibility-tier: CHEAP | MODERATE | EXPENSIVE | IRREVERSIBLE
themes: ["cluster:<name>", ...]
summary: "<one-sentence ≤140 chars; plain language; agent-search target>"
requires_action: true | false
breaking: true | false
components: ["<canonical-name>", ...]
followups: ["#A", "#B"]
---

# <Headline — user-visible capability, ≤80 chars>

YYYY-MM-DD · vX.Y

<Summary — 2 sentences max. Impact before mechanism. JTBD framing.>

<!-- agent: Include the skip-gate only if the release does not affect everyone using the platform. Omit otherwise. -->
> **Skip the rest** unless you <specific trigger>.

<!-- agent: Section 4 — Who this affects. Omit when scope is universal (everyone). -->
## Who this affects

- <role / plan tier / environment>

<!-- agent: Section 5 — only if requires_action=true. Place ABOVE 6a per directive-before-explanation rule. -->
## What you need to do

1. <step>
2. <step>

## What changed for everyone using the platform

<!-- agent: SECTION 6a — Layer A.
  - Max 5–7 bullets.
  - Apply the user-observability filter (§2.1): include only changes a user can OBSERVE through their interaction with the platform. If the filter removes everything, write "No user-visible behavior changes — see operator detail below" and omit the bullet list.
  - Each bullet:
      (a) one-sentence plain-language WHAT
      (b) *Why it matters:* beat with one-sentence consequence
      (c) NO internal IDs as primary nouns
      (d) NO file paths in the bullet body (link via inline anchor text)
      (e) NO banned jargon (§2.4)
  - Keep-a-Changelog labels (Added / Changed / Deprecated / Removed / Fixed / Security) are OPTIONAL in 6a — use only when ≥2 bullets share a label. Otherwise lead with the capability. -->

- **<Capability>.** <one-sentence what>. *Why it matters:* <one-sentence consequence for the user>.

## Known limits

- <boundary condition, scope limit, known gap>

Report issues at <single channel>.

<!-- agent: Section 8 — Reversibility. Required when state mutates. Omit when additive-only. -->
## Reversibility

<TIER> / <CONFIDENCE>. <one-sentence rollback path>. <window>.

---

<!-- agent: SECTION 6b — Layer B (Operator and engineering detail).
  - Filter-failing changes live here (foundations not directly observable, schema bumps, mirror-pair byte-identity, audit-trail cleanups, cutover-clause discipline).
  - Narrative, not bullet-paragraph dumps. Max 1 paragraph per theme.
  - Heavy detail belongs in RELEASE_LOG.md and the release plan, not here. Link to those for the audit trail.
  - Banned-jargon list (§2.4) does NOT apply to 6b — operator-grade terms allowed.
  - Schema/format-changing release (§2.8): carry the fenced sample block here — one
    sentence naming what it shows, then the fence. When the shape genuinely cannot be
    illustrated, carry the §2.8 `sample-block: n/a` HTML-comment marker instead.
  - Omit this section entirely when the release has no operator-grade additions to surface. -->

### Operator and engineering detail

**<Theme A>** — <narrative paragraph>.

**<Theme B>** — <narrative paragraph>.

For full implementation detail see the [RELEASE_LOG.md entry](<OPERATOR_INSTANCE_RELEASE_LOG_PATH>#<anchor>) and [the release plan](https://github.com/{REPO}/blob/main/release/releases/plans/<file>.md).

### References

- Milestone: [vX.Y-slug](https://github.com/{REPO}/milestone/<N>)
- Integration PR: [#PRN](https://github.com/{REPO}/pull/PRN) at `<merge-sha>`
- Closed issues: [#A] · [#B] · ...
- Follow-up: [#X] (...) · [#Y] (...)
```

---

## Part 2 — Runbook

### 2.1 The user-observability filter

Before any bullet enters Section 6a, apply this test:

> **Can a user observe this change through their interaction with the platform — skill output, file behavior, agent response, command behavior, or visible artifact?**

| Test result | Where the content goes |
|---|---|
| YES — user can observe it | Section 6a (Layer A — user-facing) |
| NO — operator-grade detail only | Section 6b (Layer B — operator-facing) OR omit entirely and link to RELEASE_LOG.md |
| BORDERLINE — surface a hint in 6a, full detail in 6b | Both, with the 6a entry written for the user, 6b for the operator |

**Examples of filter-failing content** (belongs only in 6b or omitted from the note):
- Schema version bumps with no observable behavior change
- Mirror-pair byte-identity preservation
- Reflexive-pipeline self-exemption clauses
- Audit-trail backfill (N links added to LOG)
- Frontmatter additions to existing files
- Cutover-effective-date clauses (mention only if the release in question is user-visible; otherwise note in 6b)

**Grounding:** PostgreSQL release-notes principle — *"The release notes do not contain changes that affect only a few users or changes that are internal and therefore not user-visible."* The user-facing note answers "what changed for me"; the engineering record (`RELEASE_LOG.md` + release plan) answers "what shipped."

### 2.2 The "Why it matters" beat

Every Section 6a bullet ends with `*Why it matters:*` followed by one plain-language consequence. The mechanism is the WHAT; the consequence is the WHY.

**Pattern:**
> **<Capability>.** <one-sentence what>. *Why it matters:* <one-sentence consequence for the user>.

**Worked — good:**
> **Cross-milestone dependency check.** Bundle planning now validates dependency edges against milestone position before approving a bundle. *Why it matters:* sequence violations are caught at Bundle time, not after Engineering burns effort on an unimplementable plan.

**Worked — bad:**
> Gate G3-07 cross-milestone sequence validation added to release-planner Mode A Step 4.5; halts Bundle finalization on FAIL without registered exception per gate-criteria-spec.md.

(The "bad" example is the mechanism with no consequence. A reader cannot tell whether to care.)

**Escape hatch.** When a change is genuinely foundational with no user-observable consequence but is significant enough to mention in 6a anyway (rare), mark the bullet with the HTML comment `<!-- impact:foundational -->` immediately after the bullet body. Lint check 11 honors the marker as a Pass.

### 2.3 Layered disclosure — content-type to section mapping

| Content type | Section |
|---|---|
| New user-visible capability | 6a |
| Behavior change with user-visible impact | 6a |
| Bug fix affecting user interaction | 6a |
| Action required by user (migration, setup) | 5 (and `requires_action: true`) |
| Breaking change (deprecation, removal, state-mutating default) | 5 + 6a, and `breaking: true`; trigger Stage 9 Plan Review per §2.5 Rule 3 |
| Foundational additions, no immediate visible effect | 6b |
| Doc-internal corrections | 6b |
| Schema versions, mirror-pair checks | 6b |
| Sample block for a new or changed schema / enum / format / taxonomy (§2.8) | 6b (or its own section after 6a when the shape is user-authored) |
| Cutover-clause discipline (for releases that triggered it) | 6b |
| Audit-trail backfill | RELEASE_LOG.md only (omit from the note) |

### 2.4 Banned-jargon list

The agent MUST NOT use the phrases below in Section 6a (Layer A). They MAY appear in Section 6b (Layer B) when the operator-grade detail genuinely requires them.

| Banned in 6a | Plain-language equivalent for 6a |
|---|---|
| reflexive-pipeline self-exemption | (move concept to 6b; usually has no user impact) |
| mirror byte-identity | (move concept to 6b) |
| warn-mode posture / warn-mode initially | "logged but not blocking" |
| cutover effective date | "applies to releases after vX.Y" |
| reversibility tier (as standalone phrase) | (use the tier value itself: CHEAP / MODERATE / EXPENSIVE / IRREVERSIBLE) |
| schema vX.Y → vX.Z | (omit version arithmetic; describe the behavior change) |
| all-or-nothing rule | (describe the actual behavior) |
| structurally gate-blocking / gate-blocking | "stops the release until fixed" |
| reflexive | (move to 6b or omit) |
| sub-window mutability | (move to 6b) |
| disjoint scope | (omit; describe what each scans instead) |
| forward-only | "applies to new files only" (when user can observe) OR move to 6b |
| reflexive-pipeline loop | (move to 6b) |
| collective review CR-X / CR-Y | (move to 6b) |

The list grows over time. Additions require operator approval; deletions require explicit justification (the term has become unambiguous to all Layer A readers). Every row above is either mapped to at least one of the patterns §3.2 check 10 enforces, or is a deliberate exclusion — and a deliberate exclusion is **both** registered in the lint with its reason **and** marked here, in the row's own second cell, which begins with the literal `NOT ENFORCED` followed by the reason it is not enforced. Registration alone is not enough, because a registry entry is visible only to someone reading the lint's source, which is the disagreement this table's reader cannot see and the reason the pairing is graded at all. To find out whether any row is excluded right now, read the table above — an excluded row says so in its own second cell, which is the whole point of marking it there.

The lint's `--self-test` fails when a row is neither mapped nor excluded; when a mapped or excluded row is not in this table; when a registered exclusion is not marked here; when a row marked here is not registered; when a marked row states no reason after the marker; and when a pattern does not fire on the specimen the lint holds for it. Those six are what its arms assert about this table, and two things they do **not** assert are worth stating plainly. It does not compare the reason written here against the reason written in the lint — both are required to be non-empty, neither is required to say the same thing as the other. And it never tests a row's own published words: each specimen is written in the lint, separately from this table, so a pattern and a specimen written from the same mistyped term both pass while the row as published here is not enforced. When adding a row, confirm by hand that its pattern matches the row's own words.

### 2.5 Voice rules

These three rules govern how an agent (or skill) authors a release note. They are structural — not stylistic preferences. The author applies them while drafting. The Stage 13 Close lint does not check voice, so a violation is caught only by a person reading the note.

#### Rule 1 — Fabricate-or-omit

When a template section has no grounded input from the release content, the agent **omits the section** rather than generalizing.

- An empty `Fixed` category is more honest than `Fixed — various issues addressed`.
- An absent Section 4 (Who this affects) is appropriate when the release applies to everyone — do not invent an audience to fill the section.
- An absent Section 8 (Reversibility) is appropriate when no state mutates — do not invent a rollback path.
- An empty Section 6a is appropriate when the release has no user-visible content (the §2.1 filter removed everything) — write *"No user-visible behavior changes — see operator detail below"* and let Section 6b carry the release.

The presence of a section is itself a claim. Empty sections weaken every other claim in the note.

#### Rule 2 — Voice constraint

The agent may use the **structural voice**:

- "X is now available."
- "Y is fixed."
- "Z is deprecated and will be removed in v1.05."
- "The default for Q has changed from A to B."

The agent may NOT author:

- Named first-person voice ("I think this will help…", "Sarah from Finance loves this…")
- Customer quotes or testimonials
- Named credit ("Built by the agents team", "Thanks to a contributor for catching this")
- Marketing-style enthusiasm ("We're so excited to ship this!", "This is going to be huge")
- Stability promises the change cannot support ("This bug won't happen again", "Now bulletproof")
- Invented percentages or impact metrics

Any named-voice content requires verified human attribution and human authorship — agents cannot synthesize it.

#### Rule 3 — Review surface

For any release shipping one of the following, a human gate at Stage 9 Plan Review confirms the note before the merge that publishes it:

- Deprecation
- Breaking change
- State-mutating default change
- Removal of a previously-available capability
- New restriction (rate limit, permission, audit log)

For purely-additive releases without state mutation there is no separate human note-review gate. The Stage 13 Close lint still runs, but it does not check voice, so the author's own read is the only check.

The frontmatter `breaking: true` flag records that Rule 3 applies. No script or gate reads the flag, and the close-out scaffold writes it as `false`. release-executor Mode E works the condition out from the closed issues and posts its draft on the release PR for the Stage 9 review; anyone else drafting the note sets the flag and asks for that review.

### 2.6 Specificity rule

Applies to every bullet in Sections 4, 5, 6a, 6b, 7, 8.

Replace adjectives with measured fact where possible. Where no measurement exists, name the concrete behavior change instead of a quality adjective.

**Good:** *"Report generation dropped from 12s to 3s on portfolios with ≥10 projects."*
**Good (no measurement available):** *"Risk register now re-sorts when the date filter changes."*
**Bad:** *"Performance improvements."*
**Bad:** *"Better handling of edge cases."*

The single most-criticized pattern in the release-notes literature is the "various improvements" / "bug fixes and minor improvements" anti-pattern. The specificity rule is the structural defense against it.

### 2.7 Anti-patterns (Never)

- "Various improvements", "bug fixes", or "minor enhancements" as a standalone bullet
- Leading with the engineering mechanism instead of user impact
- Customer story or named credit the agent cannot verify
- Stability promises without supporting evidence
- Boilerplate opening repeated verbatim across releases
- Breaking change buried inside an `Added` list
- Internal Issue ID as the primary noun (`Closes #N` as a bullet)
- Wall of unbroken paragraphs longer than ~5 lines
- Invented severity, percentages, or impact metrics
- Silent state-mutating migration with no rollback path stated
- Section 6a listing every change in the release including ones with no user impact (violates §2.1 filter)
- Section 6a bullets missing the "Why it matters:" beat (§2.2)
- Banned-jargon term (§2.4) appearing in Section 6a content
- File paths inside Section 6a bullet bodies (link via inline anchor text instead)
- Use of strikethrough in a generated artifact (per CLAUDE.md `No strikethrough in generated artifacts`)

### 2.8 Sample block for schema/format changes

**A release is *schema/format-changing* when it adds or changes a shape contract someone must produce or parse** — a schema, an enum, a taxonomy, a file format, a frontmatter field set, or a template's required structure. Renaming a file, editing prose, or adding a gate does not make a release schema/format-changing; adding a field, adding a value to an enum, or introducing a new machine-read file shape does.

**A schema/format-changing release MUST include a fenced sample block in its release note** — one short, realistic instance of the new or changed shape, so a reader sees what it looks like instead of inferring it from prose.

**Placement.** The sample block belongs in **Section 6b (Operator and engineering detail)**, immediately after the theme paragraph that introduces the shape. When the shape is one a Layer-A reader authors or reads directly (a user-editable file's frontmatter, a user-visible enum), the block MAY instead sit in its own short section placed after Section 6a and before Section 6b. It MUST NOT appear inside a Section 6a bullet — the "Why it matters" check reads any line inside it that begins with `- ` as a new bullet (§3.2 check 11).

**Shape.** One sentence naming what the block shows, then the fence. Keep the block under about a dozen lines, and keep markdown links out of it (§3.2 check 13 scans the whole published body, fenced content included).

**Worked example** — one entry of a newly-added taxonomy, carried in Section 6b:

```yaml
parallelism_posture:
  id:      string                                  # required, kebab-case
  scope:   enum{serial, file-partitioned, parallel}
  applies: [stage-06]                              # required, at least one stage
```

**When there is nothing to show.** A schema/format-changing release whose shape genuinely cannot be illustrated (an internal contract with no reader-facing instance) carries the marker `<!-- sample-block: n/a — <one-line reason> -->` in the note body instead. Per the fabricate-or-omit rule (§2.5 Rule 1), an honest marker beats a decorative block. The marker follows the same escape-hatch convention as the `<!-- impact:foundational -->` marker in §2.2.

**Why this is not auto-detected.** Whether a release is schema/format-changing is **declared, not detected**. Detection from the note itself was designed, measured against the whole notes corpus, and rejected: every candidate signal either missed the release that motivated this rule or fired on roughly half the corpus, because a note that omits the sample block also omits the vocabulary that would betray the omission. The signal and the defect are negatively correlated by construction, so no regex on the note can be both sensitive and precise. The authoritative declaration is the release plan's File Change Matrix, which the closer already reads to author the note. This is a closed question, not a deferred one.

---

## Part 3 — Enforcement

### 3.1 Stage 9 Plan Review (human gate)

When a release contains any Review-Surface trigger per Voice Rule 3 (or sets `breaking: true`), the operator reviews the draft note, posted as a comment on the release PR, before merge. The note is not in that PR's diff: the file is written at Stage 13. The note is treated as a release artifact, not a separate concern.

### 3.2 Stage 13 Close lint (mechanical)

The §3.2 lint runs on **any Stage-13 close that authors a note, regardless of authoring path** — bound to the close *event*, not to a single skill. It runs via `lint_release_corpus.py --check note-content` on all three close paths: [release-executor Mode E](../../skills/release-executor/SKILL.md) (which first checks its draft by reading these rules, advisory; the script runs when the close resumes), the [`automated-closeout.sh`](../../tools/automated-closeout.sh) close phase `phase_lint_release_notes` (the authoritative in-script close gate, inserted between note-scaffold and the chore commit), and the pure-hub-direct / Phase-B chore-PR close (verified at [`hub-spoke-bridge.md`](../how-to/hub-spoke-bridge.md) Procedure 7 Step 4 cmd #1b, which runs the lint directly and not the close-out script). On every path, **a finding for the release version blocks Milestone close** — the block fires before the milestone-close action (in-script on the script path, at the Step 4 gate on the hand-assembled path). A pre-existing finding for a *different* version does not block this close (audit-baseline discipline). The same structural checks 9-13 are ALSO run post-hoc, corpus-wide, by [deploy.sh Check 20](../../../core/deploy/deploy.sh) whenever `deploy.sh --check` is run (warn-mode-initial; no CI workflow runs that command); check 14 is advisory and Stage-13-invoked only — it is not part of the corpus-wide run. That every released version has a note is asserted by [deploy.sh Checks 32 and 48](../../../core/deploy/deploy.sh); the close-completeness workflow also runs Check 48 on pull requests that change the release records. Check 26 asks the same question of a release log and notes folder in the operator instance, not of the tracked ones, so do not rely on it for this corpus. The Must-Have Checklist below is the content reference for all paths (also expressed as the [release-notes eval rubric](../../../core/skills/eval-writer/references/release-notes-eval-rubric.md)).

**Existing checks (applied by whoever drafts the note, as release-executor Mode E does at its Step 4; the lint implements none of the eight):**

1. File exists at `release/releases/notes/vX.Y_RELEASE_NOTES.md` and version matches the Milestone version.
2. ISO 8601 date present.
3. Headline ≤80 chars, single line.
4. Summary present, ≤2 sentences.
5. Section 6a present with at least one Keep a Changelog label OR plain-capability lead.
6. Section 7 (Known limits) present with both sub-bullets (known-limits + report-issues channel).
7. No standalone "various improvements" / "bug fixes" / "minor enhancements" bullets.
8. No strikethrough (per CLAUDE.md `No strikethrough in generated artifacts`).

**New checks (implemented in `core/deploy/tools/lint_release_corpus.py` under `--check note-content`; invoked by `deploy.sh` Check 20):**

9. **Section 6a presence.** Section 6a present with ≥1 bullet OR explicit "No user-visible behavior changes" placeholder. Empty Section 6a without the placeholder is a lint failure.
10. **Banned-jargon scan.** Section 6a content (between the section header and the next `##` header) contains no entries from the §2.4 banned-jargon list. Case-insensitive match. **The enforced set is not restated here.** §2.4 is the published list; the lint holds the enforcing patterns — some as a literal substring, some as a bounded regex, because a parameterized row such as `schema vX.Y → vX.Z` has no literal form. The lint's own `--self-test` asserts that the two agree row for row: a §2.4 row with no enforcing pattern, or an enforcing pattern with no §2.4 row, fails the self-test, and a row deliberately left unenforced is registered in the lint with the reason it is not **and** marked as unenforced in the §2.4 row itself — doing only one of the two fails the self-test, in either direction. A restated count here would be a third holder of the same value with nothing asserting the three agree — which is how the previous count came to be wrong. Failure → lint error citing the matched term and the §2.4 plain-language replacement. **Finding cardinality:** one finding per matching deny-list pattern, not one per span — each row carries its own §2.4 replacement and the author needs every one that applies, so a span violating two rows yields two findings; and one finding per pattern per note, not one per occurrence.
11. **"Why it matters" beat presence.** Each bullet in Section 6a contains either `*Why it matters:*` text OR the `<!-- impact:foundational -->` HTML comment marker. Failure → lint error citing the offending bullet.
12. **File-path purity in 6a.** Section 6a bullet bodies contain zero raw `pmo-platform/...` or `.claude/...` paths. Inline anchor text via markdown links (e.g., `[the new index table](path)`) is permitted; bare paths in prose are not.
13. **Whole-body link purity (Surface-1 link resolvability).** Every markdown-link target in the frontmatter-stripped note body — the exact bytes that publish to the GitHub Release page (Surface 1) — is absolute (`https://`, `http://`, an intra-page `#anchor`, or `mailto:`). A repo-relative target (`](../`, `](./`, `](release/`, `](core/`, `](docs/`, `](.claude/`, `](pmo-platform/`) resolves in the file tree but 404s on the published Release page, so it is a lint failure citing the target and line number. This is the whole-body successor to check 12's 6a-only scope: it catches a repo-relative link anywhere in the body, including the Section 6b operator-detail block. The rule keys on "renders on the Release surface" — it is NOT a blanket ban on relative links in the committed file (the note file legitimately lives in `release/releases/notes/`, so a relative link is correct *in the file*); it requires absolute URLs only for the body that publishes to Surface 1. Use the absolute `https://github.com/{REPO}/blob/main/...` form for in-repo targets that must render on the Release page.
14. **Schema/format sample block (advisory).** For a release **declared** schema/format-changing (§2.8), the note body carries at least one fenced block positioned outside the Section 6a bullet span, or carries the `<!-- sample-block: n/a — <reason> -->` marker. **Advisory: this check never contributes to the lint's blocking exit status and never blocks Milestone close.** It is **not** auto-detected and therefore **not** run corpus-wide by Check 20 — it runs only when the Stage-13 closer passes the declaration explicitly, sourced from the release plan's File Change Matrix: `lint_release_corpus.py --check note-content --sample-block-advisory v<version>`. The rationale for the declared trigger, and the measurement that rejected auto-detection, are in §2.8.

**Forward-only from the cutover release.** Pre-cutover notes are exempt — the lint maintains explicit exempt sets inside the script (`PRE_CUTOVER_EXEMPT_VERSIONS` for checks 9-12; `NOTE_LINK_EXEMPT_VERSIONS` for check 13's link rule) to handle the version-tuple/chronology mismatch (some releases carry higher version-tuples than the cutover release but shipped earlier, because major version signals work-mode rather than chronology). Checks 9-12 floor at the lowest live family; check 13 floors at `NOTE_LINK_CUTOVER` (the release that introduces it), so the historical notes carrying the legacy Section-6b template link are not retroactively failed. Warn-mode initial per the established Check 14/15/18/19 shakedown precedent; flip-to-enforce after ≥3-day warn-log review with zero false positives.

**Version-less notes are IN SCOPE for checks 9-12.** A release note whose filename is keyed by a slug rather than by a version — the form the close-out tooling itself writes for a version-less release — is a canonical release note and **is** linted by checks 9-12. It is not exempt, and a "0 findings" result for such a note means *validated*, not *not-scanned*.

The mechanism matters, because getting it wrong reintroduces the blind spot. A version-less note carries **no version at all**, so the forward-only content floor simply does not apply to it: "no version" is not "older than the floor". The lint therefore admits it through an explicit **version-less branch**, keyed on the sentinel the version parser returns for an unversioned name — **not** by lowering the floor. Lowering the floor to that sentinel would additionally admit every note whose filename *does* parse to a real version sorting below the cutover: a `v0.5`-keyed note parses to `(0, 5, …)` and is correctly out of scope today, and a lowered floor would pull it in. That is the distinction the branch keeps, and it is a distinction about **version ordering**, not about filename well-formedness. A malformed name and a deliberately slug-keyed name both parse to the *same* sentinel and are therefore both **in scope** under either arm — the branch neither makes nor needs a malformed-vs-version-less call. Filename well-formedness is not this branch's concern — and for a **note** it is currently no check's concern: the canonical-filename rule has a single call site and it walks the **plans** directory only. A malformed note filename is linted for *content* like any other in-scope note, while its *shape* goes unchecked. That gap is pre-existing and is tracked separately; it is not what the version-less branch exists to address.

Discovery must match the same population. The note-discovery rule keys on the `_RELEASE_NOTES.md` suffix — the corpus's own type discriminator, and the same token the canonical-filename rule anchors on — so filename authority and discovery agree by construction. A discovery rule keyed on a leading version character silently excludes every slug-keyed note while the filename rule still calls those files canonical, which is a lint that declares a file in-scope and is then structurally unable to read it. The discovery rule is stated **layout-independently**: it names no bucket directory and no major-version directory, so it holds regardless of how the notes tree is arranged.

Version-less notes remain **exempt from check 13** (whole-body link purity), and the exemption is deliberate rather than incidental. They are historical artifacts of the same class the check's forward-only floor exists to grandfather — their Section 6b links are the legacy repo-relative template form the floor was introduced to stop *going forward* without retroactively failing the notes that already carry it. This is the same accepted-residual rationale the check's named exempt set encodes for the older lineage whose version tuples sort above the floor but which shipped before it.

Check 14 needs no exempt set: it is flag-gated, so it can only evaluate a release whose closer declared it — there is no historical population to grandfather. It takes effect from its introducing release onward; that release is itself exempt as a gate, though it may satisfy the mandate voluntarily as live-fire evidence.

### 3.3 Eval rubric

The note is "verifiably helpful" per the research grounding. A binary pass/fail eval rubric owned by the [eval-writer skill](../../../core/skills/eval-writer/SKILL.md) scores notes against the Must-Have Checklist; the rubric file lives at [release-notes-eval-rubric.md](../../../core/skills/eval-writer/references/release-notes-eval-rubric.md). The rubric covers all 14 lint checks (existing checks 1-8 + checks 9-12 added at the cutover release + check 13 whole-body link purity + check 14 schema/format sample block). Check 14 is advisory — the rubric scores it and reports a FAIL, but it does not contribute to the lint's blocking exit status. [release-executor Mode E](../../skills/release-executor/SKILL.md) applies §3.2 checks 1-12 to the draft at its Step 4, before presenting it; that step works from §3.2 and does not open the rubric file. Calibration corpus is the set of post-cutover notes under `release/releases/notes/` (per the `PRE_CUTOVER_EXEMPT_VERSIONS` set in `lint_release_corpus.py`).

---

## Part 4 — Worked Examples

### 4.1 Good — additive routine release (self-test)

> ```markdown
> ---
> version: v1.18
> date: 2026-05-17
> type: note
> issues: ["#N"]
> pr: "#NNN"
> links:
>   plan: release/releases/plans/v1.18_RELEASE_PLAN.md
>   log_anchor: "#v1-18-release-notes-runbook-template"
> reversibility-tier: CHEAP
> themes: ["cluster:documentation", "cluster:templates-schemas"]
> summary: "Release notes now follow a layered runbook+template; agent-search frontmatter expanded."
> requires_action: false
> breaking: false
> components: ["release-notes-standard.md", "release-corpus-schema.md", "Stage 13 Close"]
> followups: []
> ---
>
> # Release notes now have a layered structure and a copy-paste template.
>
> 2026-05-17 · v1.18
>
> User-facing release notes are now authored from a standardized template with a two-layer structure: a short user-facing section that anyone can read, and an operator-facing section underneath for engineering audit detail. Five new optional frontmatter fields make the release-notes corpus searchable by agents.
>
> ## What changed for everyone reading release notes
>
> - **New layered structure.** Each release note now opens with a short "for everyone" section, followed by an "operator and engineering detail" section underneath. *Why it matters:* you get the user-facing answer in 30 seconds without scrolling through engineering audit detail.
> - **"Why it matters" on every user-facing bullet.** Each user-facing bullet now states the consequence in plain language, not just the mechanism. *Why it matters:* you can tell whether a change applies to you without inferring it.
> - **Historical notes unchanged.** Only releases from v1.18 forward use the new format. *Why it matters:* prior notes stay as authored; no archive disruption.
>
> ## Known limits
>
> - Historical notes pre-v1.18 are not rewritten.
> - The lint runs in "logged but not blocking" mode initially; after a short shakedown the operator flips it to blocking.
>
> Report issues at https://github.com/{REPO}/issues with the `cluster: documentation` label.
>
> ## Reversibility
>
> CHEAP / HIGH confidence. `git revert <sha>` reverses the integration PR; the new optional frontmatter fields are additive. No historical notes modified. Standard 7-day rollback window.
>
> ---
>
> ### Operator and engineering detail
>
> **Standard restructure** — `release-notes-standard.md` reorganized as a runbook + template (Parts 1–4). New §2.1 user-observability filter (PostgreSQL principle), §2.2 "Why it matters" beat pattern, §2.3 content-type-to-section mapping, §2.4 banned-jargon deny-list. Existing voice rules (Rules 1–3) and specificity rule preserved.
>
> **Frontmatter schema additions** — five new optional fields added to `release-corpus-schema.md`: `summary`, `requires_action`, `breaking`, `components`, `followups`. Schema additions are additive and forward-only; pre-v1.18 notes remain conformant.
>
> **Lint implementation** — Stage 13 Close mechanical checks 9–12 (Section 6a presence, banned-jargon scan, "Why it matters" beat per bullet, file-path purity) implemented in `lint_release_corpus.py` `check_note_content()` and wired into `deploy.sh` Check 20. Warn-mode initial per Check 14/15/18/19 shakedown precedent; flip-to-enforce after ≥3-day review.
>
> For full implementation detail see the [RELEASE_LOG.md entry](<OPERATOR_INSTANCE_RELEASE_LOG_PATH>) and [the release plan](https://github.com/{REPO}/blob/main/release/releases/plans/v1.18_RELEASE_PLAN.md).
>
> ### References
>
> - Issue: [#N](URL)
> - Integration PR: [#NNN](https://github.com/{REPO}/pull/NNN)
> ```

### 4.2 Good — breaking release with directive-first ordering

> # API tokens renamed: 1-week migration window opens today
>
> 2026-06-04 · v2.0
>
> A new token format ships today and replaces the old format on 2026-06-11. Every script that authenticates against the platform API needs one update.
>
> **Who this affects**
> - Any custom skill or external script that authenticates against the platform API
>
> **What you need to do**
> 1. Regenerate your token in Settings → API → Regenerate.
> 2. Replace the old token wherever it is referenced.
> 3. Verify by running `<your script> --health-check`.
>
> **What changed for everyone using the platform**
>
> - **Token format changed.** Tokens moved from `pmo_<16hex>` to `pmo_<32hex>`. *Why it matters:* the new format carries a stronger signature and resists guessing attacks.
> - **Old format accepted through 2026-06-11.** *Why it matters:* you have a 1-week migration window. After 2026-06-11, requests with the old format fail with HTTP 401.
>
> **Known limits + where to report**
> - None at release time.
> - Report issues at https://github.com/{REPO}/issues with the `auth-token` label.
>
> **Reversibility**
> Tokens are regeneratable on demand; the old token can be re-issued via Support before 2026-06-11. After 2026-06-11, only new-format tokens work.

### 4.3 Bad — counter-example (pre-restructure pattern)

> # v1.03 release
>
> 2026-05-22
>
> This release includes various improvements and bug fixes to make the platform better and more reliable.
>
> **What changed**
> - Various improvements
> - Bug fixes
> - Closes #N, #N, #N, #N
> - 30% faster
>
> Thanks for using pmo-platform! We hope you enjoy this release.

**Why it fails:**
- Engineering-style headline (no user-visible capability named)
- No JTBD framing in summary
- "Various improvements" violates §2.6 specificity rule
- Internal Issue IDs as primary nouns (`Closes #N` as bullet) — anti-pattern in §2.7
- Invented percentage (30% faster) with no measurement → §2.5 Rule 2 violation
- Named voice ("Thanks for using…") → §2.5 Rule 2 violation
- No Who-this-affects, no Known-limits, no Report-issues channel
- No categorized change-type structure
- No "Why it matters" beat on any bullet → §2.2 violation

---

## Part 5 — Layer-1 Dual-Write Mechanism

Part 5 codifies the **Layer-1 dual-write mechanism** for pmo-platform release announcements. The release note authored at Stage 13 per Parts 1–4 above does not stand alone — its content emits to **three downstream surfaces** with different audiences, lengths, and update mechanisms. This Part documents the surface fan-out: what each surface is, what content it carries, when it is written, and how the three writes coordinate to maintain a single source of truth.

**Anti-pattern disambiguation.** The "dual-write" framing in this Part refers to **publication dual-writes** — emitting a single source to multiple read-only consumer surfaces with deterministic transforms. This is structurally distinct from **state-persistence dual-writes** — two writers mutating the same authoritative file — which is the `execution-framework.md` FM-EF-3 anti-pattern. The two share a name but address different concerns; readers triggering FM-EF-3 alarms when reading Part 5 should stop at this paragraph.

### 5.1 Three emit surfaces (data-flow surface table)

The single `release/releases/notes/vX.Y_RELEASE_NOTES.md` file (authored once at Stage 13 per §3.2 above) emits to three downstream surfaces:

| # | Surface | Location | Audience | Role | Privacy | Length target | Format |
|---|---|---|---|---|---|---|---|
| 1 | **GitHub Releases** | `https://github.com/<owner>/<repo>/releases/tag/v<X.Y>` (the published Release object; emit invocation per §5.5/§5.6 — never `--notes-file`) | Anyone with repo read access (public after Phase 4 public-flip) | **Canonical public surface** — discoverable via the Releases tab; queryable via `gh release list` | Public post-flip (private pre-flip) | Full (mirrors Sections 1–8 of `vX.Y_RELEASE_NOTES.md`) | GitHub-flavored Markdown; release-tag metadata + tag-target SHA |
| 2 | **CHANGELOG.md** | `CHANGELOG.md` at repo root (created by the sibling CHANGELOG.md scaffold ticket) | Offline / raw-git readers; package-manager-style discovery | **In-repo fallback** — exists for users who cannot reach GitHub Releases UI (raw-git clones, archived snapshots, offline reviews) | Tracks repo privacy (public/private follows repo state) | Lightweight — one summary line and one line of links per release; see §5.3 length convention notes | Plain markdown, [Keep-a-Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/); newest-first ordering |
| 3 | **RELEASE_LOG.md** | `<OPERATOR_INSTANCE_RELEASE_LOG_PATH>` — see footnote below | The operator and PMO platform engineering audit consumers | **Full pipeline-context audit trail** — release plan link, deployment log, verification evidence, decision-outcome capture | **Tracks repo privacy** — the log is tracked repository content, decided by ADR-231, which supersedes ADR-032 Decision 1's operator-instance home; no corpus migration is pending. The `corpus_home` selector naming that home is declared, not yet read | Full audit (~50-100 lines per release; includes Cycle-Time, Outcome, deployed-files manifest) | Tabular row + visible-H4 Deployment Log block per [`stage-12-execute.md § Phase B5`](../pipeline/stage-12-execute.md) emit format |

**Surface roles (memorable framing):**
- Surface 1 (Releases) = **what users discover**
- Surface 2 (CHANGELOG) = **what users grep**
- Surface 3 (RELEASE_LOG) = **what the operator audits**

**Frontmatter handling (Surface 1).** Surface 1 publishes the note's **body** (Sections 1–8), not the file verbatim — the leading YAML frontmatter is stripped so the machine metadata does not render on the Releases UI. The committed `vX.Y_RELEASE_NOTES.md` is the source of record; the Release page is the rendered copy people read. The emit therefore uses `--notes "$BODY"`, not `--notes-file <path>`.

**The transform has one implementation, and these are its semantics.** `strip_frontmatter()` lives in `release/tools/lib/frontmatter-strip.sh` and is sourced by every shell tool that derives a published body; two Python mirrors (`release/tools/preflight-release-body-reemit.py`, `core/deploy/tools/lint_release_corpus.py`) model it for prediction and linting. All three are bound to one committed conformance fixture at `core/deploy/tools/fixtures/frontmatter-strip/`, so a divergent reimplementation fails a test rather than publishing quietly. The frozen semantics:

| ID | Rule |
|---|---|
| **S1** | Any lead-in before the opening `---` fence is dropped. (A note carrying a lint directive above its frontmatter would otherwise publish its raw YAML — three shipped notes did.) |
| **S2** | The opening fence and every frontmatter line are dropped. |
| **S3** | The closing fence is dropped; everything after it is emitted verbatim, so a `---` horizontal rule inside the body survives. |
| **S4** | Fewer than two `^---$` lines anywhere yields an **empty** body — fail-CLOSED. Every publishing caller MUST refuse an empty result rather than forward it: `gh release edit --notes ""` blanks a published Release body, and GitHub keeps no body history for a Release, so no revert recovers it. |
| **S5** | The fence match is exact `^---$`. A fence carrying trailing whitespace does not close the block. |

Do **not** re-implement this transform inline in a new caller, and in particular do not reach for the `sed`-address form this library replaced: that form yields an empty body on GNU userlands while returning the body on BSD, which is how a Stage-13 drift gate came to report "no drift" because it was comparing nothing against nothing.

**Enforced deterministic emit (Surface 1 is never hand-assembled).** The published Release body MUST be the deterministic frontmatter-strip transform of the in-repo source-of-record note (`strip_frontmatter(vX.Y_RELEASE_NOTES.md)`) — never an ad-hoc draft string passed to `gh release create`. This is not a convention but an enforced invariant on a single mechanism: every emit path derives the body from the note by the same transform. The script path (`automated-closeout.sh` `phase_publish_github_release`) and the Stage-12 spoke emit both apply the shared `strip_frontmatter()` transform to the note; neither composes a body by hand, and neither carries its own copy of the transform. A standing drift gate verifies the invariant holds after the fact — `published Release body == strip_frontmatter(in-repo note)` — implemented once in `release/tools/check-release-body-drift.sh` (the single source of the equality logic) and surfaced by `deploy.sh` Check 47 (an **enforcing** standing audit gate — a divergence FAILS the check and counts as an issue, it is not logged and waved through; gh-guarded — when GitHub or git gives no usable answer (unreachable, not signed in, out of quota, refused or unreadable) the row is not evaluated (N/A), never drift) and by `automated-closeout.sh`'s post-emit verification phase, where a genuine divergence **blocks the close**: the canonical note is corrected first, then every surface re-emits from it per §5.6. The drift gate is **detective-only**: it flags a divergence, it never re-emits (auto-remediation would raise an autonomy-tier decision). Read *detective-only* as a statement about **remediation, not severity** — the gate detects and reports rather than repairing, and it does so in a failing, close-blocking posture; the two properties are independent, and collapsing them would misread the gate's autonomy tier. Both surfaces read the same cutoff variable (`RELEASE_BODY_DRIFT_CHECK_CUTOFF`), so the standing gate and the close gate can never disagree about the same release: a release outside the cutoff's range is reported without failing, and an operator can dial the standing gate down locally (or disable it via the cutoff's documented opt-out sentinel) without editing this standard. Why an enforced transform rather than a prompt-level mandate: a chip-prompt instruction to "emit from the note" does not *guarantee* the emit — the canonical incident (the v2.26 close) shipped a hand-assembled body that diverged from the in-repo note and stayed stale through a note-correction PR, undetected until the operator caught it. Binding the body to the transform on the mechanism, plus a standing detective gate, closes that gap; the prompt mandate alone did not.

> **Footnote on `<OPERATOR_INSTANCE_RELEASE_LOG_PATH>`:** Readers use the in-repo `release/releases/RELEASE_LOG.md`. The release log is tracked repository content: ADR-231 records it under `release/releases/` in the repository whose releases it records, and supersedes ADR-032 Decision 1's operator-instance home, so no corpus migration is pending. The `operator.toml [adapters] corpus_home` selector names that home; its only value, `tracked`, is the default, and the release tooling does not read the selector yet. A home other than `tracked` for the log would be decided, with its path, by the change that teaches the corpus resolver to read the selector.

This data-flow table is the **Tier-A activated design artifact** per [`design-artifact-standard.md § 7`](../../../core/standards/design-artifact-standard.md) (data-flow class, single producer × 3 consumers). It is embedded here in the standard rather than centralized per [`design-artifact-standard.md § 3`](../../../core/standards/design-artifact-standard.md) (single-doc reference, below the ≥3-parent-doc centralization threshold).

### 5.2 Single source-of-truth principle

The dual-write mechanism is **NOT triple-authoring**. The operator (or `release-executor` Mode E per §3.3 above) authors `vX.Y_RELEASE_NOTES.md` ONCE at Stage 13. Three surface emits then derive from that single file via deterministic transform rules:

| Surface | Transform from `vX.Y_RELEASE_NOTES.md` |
|---|---|
| GitHub Releases (1) | Full file body verbatim (excluding YAML frontmatter; GitHub renders frontmatter as raw text). Title = `vX.Y — <headline>` (the H1 headline text, leading `# ` stripped, prefixed with the version and an em-dash). |
| CHANGELOG.md (2) | Append a new `## [vX.Y] - YYYY-MM-DD` section at top-of-file under "Unreleased" containing the note's frontmatter `summary:` line and links to the full note and the Release. A note with no `summary:` gets the text `(see release notes)`. Transform is **lossy by design** — the Section 6a bullets and the operator-grade detail (Section 6b) stay in the canonical note. |
| `<OPERATOR_INSTANCE_RELEASE_LOG_PATH>` (3) | Append row + visible-H4 Deployment Log block per [`stage-12-execute.md § Phase B5`](../pipeline/stage-12-execute.md) emit format and Stage 13 chore PR `DEPLOYED → VERIFIED` transition. **Already-codified mechanism;** dual-write does not modify it. |

**Principle statement:**

> The user-facing release note at `release/releases/notes/vX.Y_RELEASE_NOTES.md` is the **single source of truth** for release-notes content. The dual-write mechanism emits the same content to three surfaces with per-surface transforms applied at emit time — never re-authoring. When content needs to change post-emit, the canonical file changes first; the surfaces re-emit from the updated source via the same transform rules (see §5.6 Post-VERIFIED corrections).

### 5.3 Per-surface length + format conventions

| Surface | Length convention | Format constraint | Section-mapping from canonical note |
|---|---|---|---|
| **GitHub Releases** | Full — no truncation; mirrors entire `vX.Y_RELEASE_NOTES.md` body (Sections 1-8 + References) | GitHub-flavored Markdown; tag = `v<X.Y>`; title = `vX.Y — <headline>` (the H1 headline prefixed with the version and an em-dash); body = file contents excluding YAML frontmatter | All sections (1-8 + References) |
| **CHANGELOG.md** | **One summary line plus one line of links**, written by the close-out. An operator may expand an entry by hand after it lands: **5-15 lines** (median target 8 lines), and the length-budget escape-hatch below when it needs more. | Keep-a-Changelog 1.1.0: `## [vX.Y] - YYYY-MM-DD` H2 per release; `### Added/Changed/Deprecated/Removed/Fixed/Security` H3 per category present in an expanded entry | **The `summary:` frontmatter field.** The close-out copies no Section 6a bullet. An expanded entry takes its lines from Section 6a, one per bullet, under the applicable Keep-a-Changelog label. Section 6b never replicates to CHANGELOG. |
| **`<OPERATOR_INSTANCE_RELEASE_LOG_PATH>`** | Full audit — ~50-100 lines per release (existing convention) | Tabular row + visible-H4 Deployment Log block (existing format) | Cross-references the canonical note path; does not duplicate body content |

**CHANGELOG line shape in an entry expanded by hand (one bullet per change, per existing standard's voice rules):**

```
- **<Capability>.** <one-sentence what>. *Why it matters:* <one-sentence consequence>. ([#N](https://github.com/{REPO}/issues/N))
```

**Linked Issue references are MANDATORY in an entry expanded by hand** (provides traceability when raw-git readers cannot reach GitHub Releases). The line-shape uses fully-qualified GitHub URLs of the form `[#N](https://github.com/{REPO}/issues/N)` — readers seeing the literal placeholder `[#N](...)` in this standard MUST perform URL substitution at emit time (replace `N` with the actual issue number in both the link text and the URL).

**Length-budget escape hatch.** The 5-15 line cap is a soft target; the per-bullet shape mandate (capability + WHAT + *Why it matters* beat + linked issue) typically produces 2-4 visual markdown lines per bullet, so a release with ≥6 bullets may exceed 15 lines. When that happens, the operator MUST choose one of:

1. **Trim** — drop bullets with the lowest user-impact severity until the cap holds; the canonical note (Surface 1) carries the full bullet set.
2. **Link out** — write a single CHANGELOG entry pointing to the canonical note (`See [v<X.Y> release notes](release/releases/notes/v<X.Y>_RELEASE_NOTES.md) for full change list.`) and skip per-bullet enumeration entirely.
3. **Drop the beat** — for the affected release ONLY, emit `**<Capability>.** <one-sentence WHAT>. ([#N](...))` without the *Why it matters* beat in CHANGELOG.md. The beat stays present in Surface 1 (GitHub Releases) at full length. This option preserves bullet cardinality at the cost of dropping the inherited §2.2 voice rule for CHANGELOG only; the operator must document the trade-off in the Stage 13 sub-task comment.

The default is option 1 (Trim). Option 2 is the one to take when a release has >10 Section 6a bullets; nothing counts them, so the operator makes that call. Option 3 requires explicit operator authorization per release.

### 5.4 Stage 12 + Stage 13 emit sequence (D-DualWriteEmitSequence — Option A selected)

Selected at Stage 5 Solutioning per the dual-write release plan D-DualWriteEmitSequence: **Option A — Sequential GitHub Releases first → CHANGELOG append → RELEASE_LOG `VERIFIED` transition.**

| Option | Sequence | Failure-mode profile | Verdict |
|---|---|---|---|
| **(A) Sequential — Releases → CHANGELOG → RELEASE_LOG** | `gh release create` (or `gh release edit`; see retry semantics §5.5) → CHANGELOG append commit on Stage 13 chore-PR branch → RELEASE_LOG `DEPLOYED → VERIFIED` transition on same chore-PR branch | Surface 1 fails → surfaces 2+3 never written → operator retries from clean state. Surface 2 fails → Surface 1 already public but easily re-edited. Surface 3 lands last (chore-PR merge IS the durable commit). | **SELECTED** |
| **(B) Sequential — RELEASE_LOG → CHANGELOG → Releases** | RELEASE_LOG transition → CHANGELOG append → `gh release create` | If RELEASE_LOG lands but `gh release create` fails, audit trail shows release complete while public surface is missing — **observable inconsistency**. | REJECTED |
| **(C) Parallel emit with reconciliation barrier** | Fire all three emits concurrently; reconcile in barrier step | Requires implementing a barrier the existing chore-PR mechanism does not have. | REJECTED |

**Option A rationale:**

> The canonical emit sequence is **GitHub Releases → CHANGELOG.md → RELEASE_LOG `VERIFIED`**, in that order. The sequence places the public-facing emit (Releases) first because failure of the public surface BEFORE the audit trail records `VERIFIED` keeps the audit trail honest: the design intends a release to be "VERIFIED" only when all three surfaces have landed. In that design the RELEASE_LOG `VERIFIED` transition is the **last** mutation, because it is the durability anchor: the chore PR that carries it is meant to merge after the other two surfaces are out. `VERIFIED` alone does not prove that Surface 1 is published: when the note did not exist at Stage 12, the close-out publishes the Release at phase 15.5, after the chore PR that carries `VERIFIED` has merged. `deploy.sh --check` Check 48 confirms all three.

**Stage-anchored sequencing (Surface 1 at Stage 12; Surfaces 2+3 at Stage 13).** The three surfaces emit at two stage anchors because they have mechanically-distinct execution surfaces — Surface 1 is a GitHub API mutation against an existing tag (requires `git tag` to be pushed first, which happens at Stage 12 Phase B); Surfaces 2+3 are git commits that land via the Stage 13 chore PR per the chore-PR convention:

```
Stage 12 — Execute (existing per pipeline/stage-12-execute.md)
├── Phase B — `gh pr merge` → main; annotated tag `v<X.Y>` pushed
├── Phase B5 — RELEASE_LOG row authored at DEPLOYED state (existing per the chore-PR convention)
└── SURFACE 1 EMIT (NEW — after tag push, after Phase B5)
       Mechanism: `gh release create v<X.Y>` per §5.5 view-then-create-or-edit pattern
       Output: canonical public surface live at https://github.com/<owner>/<repo>/releases/tag/v<X.Y>

Stage 13 — Close (existing per pipeline/stage-13-close.md)
├── Phase A — Verification (QC4-01..06; G-CL6; G-CL7; G-CL8)
├── Phase B — chore PR (existing per the chore-PR convention)
│   ├── SURFACE 2 EMIT (NEW)
│   │   Mechanism: edit CHANGELOG.md at repo root per §5.3 transform rule
│   │   Output: Keep-a-Changelog entry under newest release H2
│   ├── SURFACE 3 EMIT
│   │   Mechanism: edit RELEASE_LOG.md row state DEPLOYED → VERIFIED
│   │   Output: visible-H4 Deployment Log block updated
│   └── existing chore-PR scope (INDEX + DIGEST + RELEASE_NOTES per stage-13-close.md § Phase B)
└── Phase C — Milestone close (Standing-GO Tier-1)
```

**The Stage-13 backstop, and why it is not a second anchor.** `automated-closeout.sh` phase 15.5 runs the same § 5.5 state machine at Stage 13. It is an idempotent **backstop** for a Surface 1 that Stage 12 did not emit — the stage anchor above is unaffected, because a backstop firing is the record of an anomaly, not an alternative emit point. Phase 15.5 records its path as `SURFACE1-STATE=CREATED | EDITED | NO-OP`; `CREATED` is a Stage-12 omission and is reported as such at [`stage-13-close.md § Phase B5.6`](../pipeline/stage-13-close.md).

**Pipeline-shard codification:** The Stage 12 + Stage 13 pipeline shards (`release/references/pipeline/stage-12-execute.md` + `release/references/pipeline/stage-13-close.md`), the `release-executor` SKILL.md Mode update, and the `hub-spoke-bridge.md` Stage 12/13 chip pattern amendments are owned by the sibling pipeline-shard codification ticket. Readers seeking the pipeline-execution detail consult that ticket's deliverables; this standard records the contract (sequence, transforms, failure semantics) only.

### 5.5 Idempotency + retry semantics — Surface 1 view-then-create-or-edit pattern

Surface 1 (`gh release create`) is **NOT independently idempotent** — re-running with a tag that already has a release returns HTTP 422 (`Validation Failed: already_exists`), not a silent update. The idempotent operations are `gh release edit` (existing release) and `gh release upload --clobber` (existing assets).

To compose Surface 1 into an idempotent SEQUENCE, the emit MUST follow a 3-state state machine (`gh release view` discriminates between create-vs-edit before mutation):

| State | Pre-condition | Action | Post-condition |
|---|---|---|---|
| **State 0 — no release for tag** | `gh release view v<X.Y>` returns "release not found" (exit code 1) | `gh release create v<X.Y> --notes "$BODY" --title "vX.Y — <headline>" --target <merge-sha> --latest="$LATEST"` where `BODY="$(strip_frontmatter <canonical-note-path>)"` — the frontmatter-stripped note body per the §5.1 enforced-transform invariant, NOT `--notes-file <canonical-note-path>` (which would publish the YAML frontmatter as raw text). **Refuse to publish an empty `$BODY`** (S4). On success → State 2; on transient failure (network / 5xx) → retry once → on second failure → HALT and escalate Tier 2 [SCOPE CHANGE] per [`release-process.md § Inter-Stage Feedback Protocol`](../../governance/release-process.md) | release present at desired content; auditable via `gh release view` |
| **State 1 — release exists; content may differ** | `gh release view v<X.Y> --json body` returns body content (any value) | Compare returned body against canonical note body (excluding frontmatter). If MATCH → State 2 PASS no-op. If DIFFER → `gh release edit v<X.Y> --notes "$BODY"` where `BODY="$(strip_frontmatter <canonical-note-path>)"` — the same frontmatter-stripped body per the §5.1 invariant, NOT `--notes-file <canonical-note-path>` (idempotent) → State 2. **Refuse to publish an empty `$BODY`** (S4): this is the one irreversible step in the sequence — an empty edit blanks a live Release body with no history to restore from | release present at desired content |
| **State 2 — release present with current content** | view + diff verification passes | No mutation needed; PASS; proceed to Surface 2 emit | sequence complete for Surface 1 |

**`--latest` MUST be resolved explicitly on create, never omitted — and this clause is the single canonical home of that rule.** The other construction sites (`automated-closeout.sh` `phase_publish_github_release`, the Stage-12 chip pattern in `hub-spoke-bridge.md`, `stage-12-execute.md § Phase B5.5`, and `release-executor` Mode F) **cite this clause rather than restating the policy**. Without the flag, `gh` applies `make_latest=legacy` — *"automatic based on date and version"* — a vendor heuristic the platform neither pins nor tests, so publishing a **lower** version after a higher one can move the repo's **Latest** badge backwards. That badge is not cosmetic: it is the anchor read by `core/hooks/notify-version-skew.sh` **and** by `deploy.sh` Check 39, so a regressed badge silently re-bases every workspace's version-skew comparison.

**The policy is fail-closed, and its executable form is single-sourced.** Resolve the flag before the state branch from the version-grammar SSOT, never by re-rendering the comparison:

```bash
. release/tools/version-grammar.sh ""
ANCHOR="$(gh api "repos/{REPO}/releases/latest" --jq '.tag_name' 2>/dev/null | tr -d '[:space:]')"
LATEST=false; [ "$(version_badge_latest "$ANCHOR" "v<X.Y>")" = ADVANCE ] && LATEST=true
```

`version_badge_latest` returns `ADVANCE` only when the anchor is **not higher** than the target; **every** other verdict (`WITHHOLD_HIGHER`, `WITHHOLD_UNORDERABLE`, `WITHHOLD_NO_ANCHOR`) withholds the badge. Both operands are gated inside the helper, so a non-canonical value can never reach the comparison and be read as "not higher". Withholding is the correct default because the two errors are not symmetric: a badge we decline to take is recoverable with one `gh release edit --latest`, while a badge taken wrongly regresses every consumer silently — same recovery cost, opposite detectability. Record the resolved value and the anchor it was computed against alongside the emit.

**Do NOT add `--latest` to the State-1 `gh release edit`.** `create` documents a default and therefore needs an explicit value; `edit` documents none, so omitting the flag leaves the badge untouched. A flag there converts a safe idempotent refresh into a badge mutation on every re-emit.

**Why the state machine matters:** Without the view-then-create-or-edit pattern, a Stage 12 retry-after-partial-success would fail on `already_exists` regardless of cause — exactly the operational class the dual-write mechanism is designed to avoid. The state machine treats the SEQUENCE as idempotent even when the individual `gh release create` call is not.

**Failure-handling state machine for the full 3-surface emit:**

| State | Action on failure | Recovery |
|---|---|---|
| Surface 1 lands (State 2); Surface 2/3 not started | Continue to Surface 2 | N/A — happy path |
| Surface 1 fails after retry (HALT in State 0 → transient) | Tier 2 [SCOPE CHANGE]; operator decides: fix `gh` auth / network, re-run from State 0; or accept-as-residual (rare) | CHEAP — no surface state corrupted; release tag pushed but no Release object exists |
| Surface 1 lands; Surface 2 written; Surface 3 not started | Continue to Surface 3 (chore-PR commit captures both 2+3 atomically) | N/A — single chore-PR commit handles 2+3 together |
| Surface 1 lands; chore-PR fails to merge | Re-create chore-PR (idempotent; same branch, same diff) | CHEAP — branch is intact, no surface state corrupted |

### 5.6 Post-VERIFIED corrections (single-source-of-truth re-emit procedure)

The §5.2 principle promises that "when content needs to change post-emit, the canonical file changes first; the surfaces re-emit from the updated source via the same transform rules." This subsection specifies the concrete re-emit procedure for the **post-VERIFIED state** (release shipped; operator discovers prose error days later):

**Three-surface re-emit rule (the canonical contract).** A post-VERIFIED note correction re-emits exactly the surfaces that derive their prose body from the note, in source order:

1. **In-repo note (the source)** — corrected first; every other surface derives from it.
2. **Surface 1 (GitHub Release body)** — re-emitted **always** (it is the full mirror of the note body).
3. **Surface 2 (CHANGELOG.md)** — re-emitted **conditionally**, only when the correction changes the note's `summary:` line, or a Section 6a bullet that an entry expanded by hand repeats.

**Surface 3 (RELEASE_LOG.md) is NOT re-emitted by design** — it recorded the deployment *event* (timestamp, SHA, tag, deployed files), not the prose body, so a prose correction leaves it untouched. (Note: the issue framing's "all three surfaces" resolves to {note + Surface 1 + Surface 2}, NOT the standard's Surface 1/2/3 trio — RELEASE_LOG is deliberately excluded. The two "threes" are different sets; this rule names the correct one so the collision cannot recur.) The standing drift gate (`deploy.sh` Check 47 / `release/tools/check-release-body-drift.sh`) is the **verifier** that the Surface 1 re-emit actually landed — after the correction PR merges, the gate confirms `published Release body == strip_frontmatter(corrected note)`.

The concrete steps:

1. **Author the correction.** Edit canonical `release/releases/notes/vX.Y_RELEASE_NOTES.md` on a `fix/release-notes-vX.Y` branch with PR (governed per "No ungoverned changes" — small commit, single-file scope; PR title `fix(release-notes): correct v<X.Y> <field>`).
2. **Re-emit Surface 1 (GitHub Releases).** After PR merge, re-emit the Release body as the §5.1 deterministic transform of the corrected note — source `release/tools/lib/frontmatter-strip.sh`, then `gh release edit v<X.Y> --notes "$(strip_frontmatter release/releases/notes/vX.Y_RELEASE_NOTES.md)"` against the existing release object, refusing an empty result per S4. In practice, prefer `release/tools/reemit-release-bodies.sh`, which already carries that guard. Use `--notes "$BODY"` (the frontmatter-stripped body), NOT `--notes-file <path>` — `--notes-file` would publish the YAML frontmatter as raw text, violating the §5.1 enforced-transform invariant. This invocation is idempotent (see §5.5 State 1 → State 2 transition); no view-then-edit dance required because the release definitely exists. (`release-executor` Mode F exposes the same transform for a standalone re-emit.)
3. **Re-emit Surface 2 (CHANGELOG.md) — conditional.** If the correction changes the `summary:` line, or a Section 6a bullet that an entry expanded by hand repeats, edit CHANGELOG.md in a second commit on the same `fix/release-notes-vX.Y` branch to mirror the corrected wording. If the correction is operator-grade only (Section 6b), no CHANGELOG mutation needed (Section 6b never replicates to CHANGELOG per §5.3).
4. **Surface 3 (RELEASE_LOG.md) — no action.** The RELEASE_LOG entry recorded the deployment event (timestamp, SHA, tag, deployed files), not the prose body. RELEASE_LOG remains unchanged by post-VERIFIED prose corrections; the canonical note path is already cross-referenced.
5. **Verify the re-emit landed.** Run `release/tools/check-release-body-drift.sh v<X.Y>` (or `deploy.sh --check` Check 47) — it asserts the published Release body now equals the frontmatter-stripped corrected note (exit 0 = clean; exit 1 = the Surface 1 re-emit was missed or stale; exit 2 = it could not check; exit 3 = the note or the published Release is missing). The check is detective-only; it confirms the re-emit, it does not perform it.

**Reversibility note:** Post-VERIFIED corrections are CHEAP / HIGH confidence — `git revert` of the correction PR restores the prior state; `gh release edit` re-applies cleanly.

### 5.7 Voice-rule preservation across surfaces

The existing standard's three voice rules (§2.5 Rules 1-3: fabricate-or-omit / voice constraint / review surface) apply uniformly to the canonical note. Per-surface deltas:

| Voice rule | GitHub Releases (Surface 1) | CHANGELOG.md (Surface 2) | RELEASE_LOG.md (Surface 3) |
|---|---|---|---|
| **Rule 1 — Fabricate-or-omit** | INHERITED — full note body emits verbatim; cannot fabricate at emit time | **TIGHTENED** — one summary line per release; an operator who expands an entry may NOT pad it to look fuller, and omits an empty change-type label entirely | INHERITED — existing RELEASE_LOG convention |
| **Rule 2 — Voice constraint** | INHERITED | INHERITED — by the `summary:` line; an entry expanded by hand also keeps the *Why it matters:* beat from Section 6a (unless the operator takes escape-hatch option 3 per §5.3) | INHERITED — operator-grade voice acceptable per existing convention |
| **Rule 3 — Review surface** | INHERITED + **AMPLIFIED** — public surface; any Voice-Rule-3 trigger (deprecation / breaking change / state-mutating default / removal / new restriction) MUST be reviewed at Stage 9 BEFORE merge | INHERITED — same Stage 9 gate covers CHANGELOG content because the note IS the source | INHERITED |

**Banned-jargon list (§2.4) applies to Section 6a of canonical note, and to the `summary:` line that CHANGELOG.md carries.** The lint scans Section 6a only, so the author checks the `summary:` line. Section 6b operator-grade jargon stays in canonical note + RELEASE_LOG only.

**Illustrative example.** See [`_examples/dual-write-illustrative-v2.01.md`](_examples/dual-write-illustrative-v2.01.md) for a worked back-cast of an example release through all three surface transforms — Surface 1 GitHub Release body, Surface 2 CHANGELOG.md entry, Surface 3 RELEASE_LOG row + visible-H4 Deployment Log block.

---

## Must-Have Checklist

Every release note must satisfy all of these:

- [ ] Frontmatter present per [release-corpus-schema.md](release-corpus-schema.md): required fields populated; optional fields populated where applicable
- [ ] `summary:` frontmatter field present (encouraged; will become required after N=3 post-cutover notes per schema's promotion rule)
- [ ] ISO 8601 date in Section 2; version matches Milestone exactly
- [ ] Headline ≤80 chars, names a user-visible capability (not engineering noun)
- [ ] Summary ≤2 sentences, leads with impact before mechanism
- [ ] Plain language in Section 6a — no internal IDs as primary nouns; no skill names as headers
- [ ] Section 4 present when scope is non-universal; absent when universal
- [ ] Section 5 present when release contains breaking change, deprecation, migration, or required-setup feature
- [ ] Section 6a present with ≥1 bullet OR explicit "No user-visible behavior changes" placeholder
- [ ] Every Section 6a bullet contains the "Why it matters:" beat (§2.2) OR carries the `<!-- impact:foundational -->` escape-hatch marker
- [ ] No banned-jargon term (§2.4) appears in Section 6a content
- [ ] No file paths in Section 6a bullet bodies — use inline anchor text instead
- [ ] Whole-body link purity — every markdown-link target in the published (frontmatter-stripped) body is absolute (`https://`, `#anchor`, or `mailto:`); no repo-relative `](../` / `](release/` / `](core/` link anywhere in the body (it would 404 on the GitHub Release page)
- [ ] Schema/format-changing release (§2.8) carries a fenced sample block outside Section 6a — or the `<!-- sample-block: n/a — <reason> -->` marker
- [ ] Section 7 (Known limits) present with both Known-limits and Report-issues sub-bullets
- [ ] Section 8 (Reversibility) present when state mutates
- [ ] Section 6b (Operator and engineering detail) present when release has operator-grade additions to surface; omitted when not
- [ ] References block at note foot (milestone, PR, issues, follow-ups)
- [ ] Specificity rule (§2.6) passed per bullet — no "various improvements" or equivalent vague filler
- [ ] Voice constraint (§2.5 Rule 2) passed — no named-voice content fabricated by agent
- [ ] Review-surface gate (§2.5 Rule 3) satisfied — `breaking: true` flag set if applicable; Stage 9 review confirmed if triggered
- [ ] HTML-comment template guidance stripped before commit

## Cross-References

- [release-corpus-schema.md](release-corpus-schema.md) — frontmatter contract (required + optional fields, validation discipline, agent-search field-utility notes)
- [<OPERATOR_INSTANCE_ANALYSIS_PATH>/release-notes-research-2026-05-10/SUMMARY.md](<OPERATOR_INSTANCE_ANALYSIS_PATH>/release-notes-research-2026-05-10/SUMMARY.md) — source corpus for the 2026-05-10 grounding (7-exemplar teardown + Keep a Changelog + ProductPlan/Appcues/Archbee + Engineering Interface framework)
- [release/governance/release-process.md Stage 13 Close](../../governance/release-process.md) — wires the note into the release pipeline
- [release/governance/RELEASE_PROTOCOL.md](../../governance/RELEASE_PROTOCOL.md) — cross-references this standard from the canonical release protocol
- [release/references/pipeline/stage-12-execute.md](../pipeline/stage-12-execute.md) — Part 5 Surface 1 emit anchor (post-Phase-B5; pipeline-shard codification owned by the sibling ticket)
- [release/references/pipeline/stage-13-close.md](../pipeline/stage-13-close.md) — adds note-output to the Stage 13 checklist; Part 5 Surfaces 2+3 emit anchor (pipeline-shard codification owned by the sibling ticket); Phase A8.1 invokes the §2.8 sample-block advisory at close
- [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) — canonical source for the six change-type labels; Part 5 §5.3 references it as the CHANGELOG.md format authority
- [design-artifact-standard.md](../../../core/standards/design-artifact-standard.md) — Part 5 §5.1 data-flow surface table activated as Tier-A design artifact per § 7 criteria
- [execution-framework.md FM-EF-3](../../../core/disciplines/execution-framework.md) — state-persistence dual-write anti-pattern; Part 5 disambiguates publication dual-writes from state-persistence dual-writes
- PostgreSQL release-notes principle — *"The release notes do not contain changes that affect only a few users or changes that are internal and therefore not user-visible."* The §2.1 user-observability filter operationalizes this rule.
- NN/G two-level progressive disclosure — the 6a/6b split applies this principle (the literature's "three+ depth levels confuses readers" finding bounds the layering to exactly two visible levels in a single note).

## Reversibility

The runbook+template restructure is reversible by reverting the establishing PR. Reversion restores the prior prose-only standard. Schema additions are additive optional fields — historical notes remain conformant either way. No data migration. **Tier: CHEAP / HIGH confidence.**

The prior version of this standard (the original baseline) is preserved in git history; reverting this PR restores it intact.

**Part 5 — Layer-1 Dual-Write Mechanism (added in the dual-write release).** Part 5 is reversible by git revert of the establishing PR. Reversion restores the 4-Part structure (Template / Runbook / Enforcement / Worked Examples). CHANGELOG.md at repo root and the Stage 12/13 chip patterns are owned by independent PRs and remain unchanged by reverting Part 5 alone — those follow their own reversal paths. **Tier: CHEAP / HIGH confidence.** The path-shift event for Surface 3's <OPERATOR_INSTANCE_RELEASE_LOG_PATH> is captured in the plan deviation log of any future corpus-migration release as a one-time event; Part 5 stays valid whether or not such a migration ever runs.
