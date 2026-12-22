---
title: ADR-252 — The capacity weights recalibrate from files changed per planned point, and a weight moves only on a clear noise test
status: Accepted — operator-ratified with the bundle-doctrine-runs-from-evidence Stage 9 GO, 2026-12-22, and applied at its Stage 13 Close (Phase A13); never inferred from milestone closure
date: 2026-12-22
release: bundle-doctrine-runs-from-evidence
deciders: "Workspace owner (approved the input, the noise test and the standing seeds at the plan gate, 2026-12-22); Stage 5 Solutioning spoke (method); Stage 6 Engineering spoke (authorship)"
tags: [architecture, release-ops, capacity, calibration, release-class, supersession, reversibility-cheap]
supersedes: ADR-027 in-part (Decision 5)
source_observations:
  - "2026-12-22: of 134 releases that record planned and delivered points, 131 delivered exactly what they planned. The other three deferred work."
  - "2026-12-22: the calibration counter in the platform config still read 0, so the recalibration it was meant to trigger had never been run."
  - "2026-12-22: every routine release on record merged before 2026-10-22, the date from which a point counts the surfaces a change touches."
  - "2026-12-22: usage per planned point, read back for 61 past releases, did not separate the release classes and read routine as the heaviest."
---

# ADR-252 — The capacity weights recalibrate from files changed per planned point, and a weight moves only on a clear noise test

## Status

**Accepted.** The workspace owner ratified this record by name together with the Stage 9 GO of the `bundle-doctrine-runs-from-evidence` release, 2026-12-22, and that release's Stage 13 close applied it (Phase A13). Ratification is verified in the frontmatter `status:` field and nowhere else.

**Numbering provenance.** The number in this file's name, title and heading is the next free number `release/tools/renumber-adr.py --detect` reported when the record was written. A branch claim never binds: the number binds at the Stage-12 claim, which renumbers this record if the mainline took the number first and stamps the release's slug citations of it.

## Context

ADR-027 multiplies a bundle's raw points by a weight for its release class. Its Decision 5 says the four seed weights recalibrate from delivered against planned points after three releases.

That input cannot do the job. Delivered over planned reads 1.00 for every release that ships what it planned. It measures deferral, and deferral is rare. Run as written, the rule would set every weight to about 1.0 and erase the difference the weights exist to express.

The rule also had no runner. It relied on a counter that nobody advanced.

A replacement has to vary between classes for a reason other than deferral. It has to come from what a close already records. And it has to keep chance from moving a weight, because the classes hold few releases and their values overlap.

## Decision

1. **The input is files changed per planned point.** Each class's median is divided by the median of `routine`.
2. **A weight moves only on a clear noise test.** The class and `routine` each need ten releases, and a two-sided shuffle test must give p of 0.05 or less. The weight then moves toward its ratio by at most 0.05 per look.
3. **Point rubrics are never pooled.** Releases sized on different rubrics are not compared in one test. Only releases merged from 2026-10-22 on can move a weight.
4. **A look is due once ten more `routine` releases have closed** than the last recorded look counted, counting those merged from that date on. The Stage 13 spoke takes it.
5. **The seeds stand.** The first look, on 2026-12-22, moved nothing. `hotfix` stays at its seed until it has ten releases of its own.
6. **The weight encodes ceremony, not size.** That larger bundles are often `cross-cutting` is out of scope for it, because raw points already count size.

ADR-027's class axis, multiplier, config home and rounding mode are unchanged. `release/references/standards/release-velocity-tracking.md` § 6 and § 9 hold the method and the recipe.

## Alternatives Considered

- **Keep delivered over planned.** Rejected: it is constant unless a release defers work.
- **Repair commits per point, or hours from first commit to merge per point.** Rejected: both read `routine` as the heaviest class, and neither passes the noise test.
- **Files beyond the size class's own count, per point.** Rejected: it exists only for releases sized on the current rubric, and none of those is `routine`.
- **Cost per planned point.** Not chosen, and not promised. It is judged by the same noise test once cost rows exist. Usage per point for past releases did not separate the classes.
- **The new input with the step limit but no noise test.** Rejected: with class labels shuffled at random, it moved a weight every time. With the test, chance moves one in about 8% of looks.
- **Pool every row until `routine` has ten releases on the current rubric.** Rejected: `routine` has none yet while the other classes keep growing. In simulation, ten more `cross-cutting` releases like the recent ones moved that weight about three times in four, with no new `routine` release at all.
- **Look again after a fixed number of releases of any class.** Rejected: more rows of the other classes barely sharpen a test whose reference is `routine`, so most looks would repeat the last one.
- **Register the runner as a named gap.** Rejected: the Stage 13 spoke already writes the field the recipe reads, and only a `routine` close adds a step.

## Consequences

**Positive.** The procedure no longer erases the weights. Chance rarely moves one, and never by more than 0.05 at a time. The loop has a runner and needs no counter.

**Negative.** The rule will say "no change" for a long time. With no `routine` release on the current rubric yet, no look is due until ten have closed. The record does not confirm the seeds; it only fails to overturn them. The new input is the only measure found that ranks `routine`, `novel` and `cross-cutting` as the seeds do, and only when the two rubrics are pooled. The ratio also carries sizing error, because a point is now itself a count of surfaces.

## Reversibility

**CHEAP.** The change is text. No weight, formula or band moves, and one revert restores the earlier rule.

## Related ADRs

- **ADR-027** — superseded in part by this record (Decision 5). Every other decision in it binds, and it stays Accepted.
- **ADR-240** — defines the cost unit that a cost-per-point candidate would be read in.
- **ADR-181** — an ADR citation binds at the Stage-12 claim; this record is cited by its slug token until then.
