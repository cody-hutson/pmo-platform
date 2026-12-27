---
title: ADR-247 — An organization-level roll-up is a distinct run over the portfolios one organization owns
status: Accepted — operator-ratified at the readers-select-by-organization Stage 13 Close ratification beat (Phase A13), 2026-12-06; never inferred from milestone closure
date: 2026-12-04
release: readers-select-by-organization
deciders: "Workspace owner (re-scoped the card to an organization-level roll-up on 2026-12-04); design resolutions at Stage 5 Solutioning and Collective Review; authored at Stage 6 Engineering"
tags: [architecture, data-architecture, organization, portfolio, rollup, composer, reversibility-moderate]
source_observations:
  - "Before this record, the portfolio composer served one portfolio per run, and the organization of that portfolio; no output covered every portfolio of one organization."
  - "The workspace owner asked that project, program, portfolio and organization roll-ups all exist, be distinct, and be coordinated across any number of organizations, portfolios, programs and projects."
supersedes: none
superseded_by: ADR-255 in-part (Decision item 7 join-key drift clause)
---

# ADR-247 — An organization-level roll-up is a distinct run over the portfolios one organization owns

## Status

**Accepted** — operator-ratified at the `readers-select-by-organization` Stage 13 Close ratification beat (Phase A13), 2026-12-06, as one record of a decision rendered per record; Gate 13 row G-CL9 reads it on `main`. Authored at Stage 6 Engineering for that release as `Proposed`. The ratification is recorded in this file's frontmatter `status:` field and is never inferred from milestone closure. This record does not depend on the organization-boundary record (ADR-245) being ratified first: it applies that record's rules as the portfolio write-back contract already states them.

**Numbering provenance.** Claimed as **246** against an anchor of **245** on `origin/main`, read from `release/tools/renumber-adr.py --detect` at authoring. A branch claim is detection-only and never binds, and at authoring a sibling branch held the same slot. The number is re-claimed at Stage 12; should the mainline claim it first, the renumbering tool moves this record at merge time and appends one provenance note per hop. Citations from other branch-authored artifacts use the slug token, which resolves at the claim.

**Numbering provenance — `246 → 247`.** Held **ADR-246** branch-local; renumbered to **ADR-247** at merge time by `release/tools/renumber-adr.py`, because the mainline already claimed 246. In-release citations that read "ADR-246" denote this record.

## Context

The organization-boundary record gives each portfolio exactly one owning organization, and the portfolio-selection record (ADR-243) gives each portfolio-level run exactly one portfolio. Each roll-up the platform composes therefore covers one portfolio, and an operator whose organization owns several portfolios has no single view across them.

The workspace owner framed the need in four tiers: any number of organizations, each owning any number of portfolios, with programs as subsets of a portfolio's projects. Every count at every tier is valid, the roll-ups at each tier are distinct outputs, and the roll-up of a tier agrees with the roll-ups of the tier beneath it.

The forces:

- A portfolio-unassigned project stays in no output (ADR-243 D2), even when its own owner key names the organization.
- A scoped run reads the records itself and is never an unscoped run widened (ADR-243 D5).
- A stakeholder-facing body never reveals that a second organization exists, and masking stays the portfolio tier's (ADR-243 D7).
- A single-organization install sees no change.

The program tier is outside this record.

## Decision

1. **A distinct output.** The organization-level roll-up is an organization-tier output beside the per-portfolio roll-ups. It is not a run of a portfolio-level surface, and each portfolio roll-up still serves exactly one portfolio.
2. **A scoped composer run (keeps ADR-243 D5).** The composer's `--organization` flag composes it. The run reads the Portfolio and Organization records itself and refuses the inputs the portfolio write-back contract lists under its section on two or more organizations: the flag combined with `--portfolio`; a root holding no active Portfolio record, worded by cause, so that a projects root holding Organization records but no Portfolio record is told to create them; the un-migrated layout; the one organization-tier stop; and a value that is empty, not a slug, `neutral`, or carried by no Organization record. It never loads the per-run organization resolver: a caller resolves, the composer composes.
3. **Membership (keeps D2).** With two or more organizations the owned portfolios are the active Portfolio records whose owner key resolves to the organization's chain head; below two the tier is inert, every active portfolio is owned, and no owner key and no lifecycle state is read. Members are the union of the owned portfolios' member sets, each selected as that portfolio's own run selects it. A portfolio-unassigned project is in no output, even when its own key names the organization. With two or more organizations a closed or archived organization composes nothing.
4. **Coordination.** By construction: the same selection function, the same section schema and the same freshness anchor. The report line's member count equals the sum of its portfolio counts, and a self-test arm asserts that the organization roll-up equals the union of its portfolio roll-ups.
5. **Home (keeps D4).** No composed-file home, and never a `PORTFOLIO.md`. The calling surface stages it in a member project's generated-files folder. An anchored run stages under its anchor and stops when the anchor is not a member; when the request also names an organization, the surface passes both to the resolver in one call and stops when they disagree. Any other run stages under the member with the lowest `project_id`, read from each member's PROJECT.md. When a shared home for cross-project roll-ups is defined, whichever of the two lands second keys that home by `organization_id`.
6. **Masking (keeps D7).** `[OTHER PORTFOLIO]` for every reference to a rollup outside the union. References among the organization's own portfolios are shown. No organization-named token, because a stakeholder must not learn that a second organization exists.
7. **Drift (keeps D6).** Field drift in a member halts the run; drift elsewhere is counted, never named; join-key drift halts every run.
8. **Operator-facing.** The run's report line names the organization, off the stakeholder body. Each project the line lists is placed by its own organization: the served one, or none, is named; another organization's is counted, never named; an unreadable key is listed with its reason. Registering the output as a cross-domain read surface is outside this record. It names its organization's project identities, so it is not a masked organization summary. The work-organization ladder tops out at Portfolio, and naming this level in it is left open.
9. **Schedule.** With two or more organizations, each organization's scheduled run includes one organization-level roll-up when it owns two or more active portfolios. With zero or one organization the schedule is unchanged. On request, any install with an Organization record can produce one.

## Alternatives Considered

- **The roll-up skill concatenates the per-portfolio bodies.** Rejected: references between the organization's own portfolios stay masked, which breaks D7's intent, and the cross-project sections are duplicated rather than aggregated.
- **A separate organization composer tool.** Rejected on reuse-first grounds: it duplicates D5's selection as a second engine that can drift from the first, and it costs a new tool with its registration sites.
- **The composer loads the per-run resolver.** Rejected: the composer stays the one reader the resolver delegates to, and never the other way round.
- **Widen the unscoped run.** Rejected: an unscoped run is legal only at a root with no active Portfolio record (D5).
- **Select by each project's own organization.** Rejected: a portfolio-unassigned project would enter (breaks D2), and the result would diverge from the portfolio runs it must agree with.
- **A composed file under the organization's own configuration folder.** Rejected: no stakeholder consumer needs a persisted copy, and it would add a second composed-file class beside D4's.
- **Wait for the shared cross-project roll-up home.** Deferred to item 5's constraint: that home is not built.
- **An `[OTHER ORGANIZATION]` masking token.** Rejected: it would tell a stakeholder that a second organization exists.
- **Partial output, or drift markers, on member drift.** Rejected: both would render a known-bad state.
- **Compose a portfolio-less install's projects by their own keys.** Rejected at Collective Review: it breaks D2, and the refusal stays, worded by cause.
- **Amend the organization-boundary record instead of writing this one.** Rejected: that record is pending ratification, and an amendment would couple this output's fate to it.

## Consequences

- **Positive.** One coordinated cross-portfolio view per organization, built on the portfolio tier's own selection, with no second selection engine.
- **Negative.** A new skill output, which is a major version-bump class. The section titles read "Portfolio" inside an organization dashboard, because the section schema is shared — which is also what keeps the rows comparable.
- **Neutral.** Every byte of every portfolio-level run is unchanged.

## Reversibility

**MODERATE / Confidence HIGH.** The change is additive. Removing the flag, the skill section and the contract block restores the prior state, and the staged files are operator outputs that nothing else reads.

## Related ADRs

- ADR-243 — portfolio-scoped selection: this record extends one output upward; D2, D4, D5, D6 and D7 are kept, and its file is not edited.
- ADR-245 — the organization boundary: its items 3, 6, 7 and 11 are applied as the contract states them; it stays Proposed, and this record does not depend on its ratification.
- ADR-044 — a rendering with no owner.
- ADR-019 — compose, don't absorb.
- ADR-181 — in-release citations use the slug token.
