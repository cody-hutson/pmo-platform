---
title: Composition Method
purpose: The invokable method for deriving groupings of work from a candidate set — a thin entry that runs discovery, grouping deliberation and execution rigor, composing the capabilities that already own each piece
type: discipline
status: ACTIVE
reversibility: CHEAP / Confidence MEDIUM
applies_to: release-planner (composition mode, the host), release-executor (composition execute step), role skills that cite it
parallel_to:
  - ../disciplines/root-cause-analysis.md
  - ../disciplines/discovery-discipline.md
source: codified from one completed run of an archived operator-local readiness playbook (N=1); positive guidance with a calibration trigger, not a gate
---

<!-- reference-durability: allow-link -->

# Composition Method

The invokable method for deriving groupings of work from a candidate set. It answers *"which work coheres into a grouping, and why?"* and produces one artifact, a **composition proposal**, that an operator approves before anything is written. The method is thin, in the shape of the [root-cause-analysis method](root-cause-analysis.md): it names its invocation points and the order of its phases, and it uses each capability it composes where that capability already lives. It restates none of them.

The decision that this method exists, where it lives and how it is entered is [ADR-233](../ADRs/ADR-233-composition-method-is-core-and-enters-through-the-release-planner.md). This document is the method that decision calls for; the decision's reasoning is not repeated here.

---

## 1. Purpose

Composition-class work takes a set of work items and proposes how they group: which items belong together under one grouping, which do not, and why. Its output is a set of grouping hypotheses with their reasoning, the literal draft of every new card a grouping needs, and the membership each grouping is to carry. It fires at **activity-entry**, before the groupings exist, as the [discovery discipline](discovery-discipline.md) does. It is not review, which judges an artifact that exists, and not root-cause analysis, which explains a failure after it surfaced.

The method separates proposing from writing. The proposing phases change no tracker, governance or corpus state. Writes happen in one execute step, invoked by the operator on the approved proposal, and that step reads its own writes back before it reports.

**Calibration.** The phase set is codified from one completed run (N=1), so it is positive guidance, not a gate. When a second completed composition disagrees with a phase's exit gate or with an optional-phase entry condition, that disagreement is the trigger to revise the phase. Two independent observations is the promotion threshold the [failure-mode standard](../standards/failure-mode-standard.md) uses for the same reason.

## 2. Invocation points

| Caller | When | What it runs |
|---|---|---|
| release-planner, its composition mode (the host) | a requester asks to group a candidate set at a position | the phases the position calls for (§ 4), ending in a composition proposal |
| release-executor, its composition execute step | the operator invokes it on an approved proposal | Phase 10 and Phase 11 |
| role skills that cite the method (pmo-business-analyst, pmo-architect) | the host routes a discovery or design phase to them | the phase they own, returned to the host |

There is **one entry point**. A role skill that holds a phase of this method cites the method and never dispatches it. The host resolves the composed container's position before any phase runs, as ADR-233 D4 defines it: the position on the work-organization ladder, refined at the Work-Item level by the kind's declared `level_role` ([work-item-type schema](../schemas/work-item-type-schema.md)). A requester's words such as "epic" or "initiative" are hints. The host never branches on a kind name or a label name.

## 3. Terms

- **[Candidate work-item set](../specs/terminology-glossary.md#term-candidate-work-item-set)** — the method's input.
- **[Candidate grouping hypothesis](../specs/terminology-glossary.md#term-candidate-grouping-hypothesis)** — the method's output, one per proposed grouping.
- **Composition proposal**, **position** and **grouping label** carry the meanings ADR-233 gives them (D2, D4 and D5).

None of these is redefined here.

## 4. The composition phase set

### Phase-set map

<!-- design-artifact: flow-class=concept-model; name=composition-phase-set; depicts=core/disciplines/composition-method.md -->

The eleven phases fall into four groups, in order: the **inductive entry** (Phase 1), the **discovery front-end** (Phases 2–7), the **grouping deliberation** (Phase 8) and the **execution rigor** (Phases 9–11).

Which phases run depends on the resolved position:

| Position (ADR-233 D4) | Phases run |
|---|---|
| A milestone | None. The host routes to the release planner's backlog-analysis mode and the bundle-composition doctrine. |
| A grouping of work items | Phases 1 to 11. A discovery phase is skipped only under its own Optional-when condition. |
| A coordination container above the grouping position | Phases 2 to 7 over the whole container, then Phase 1 and Phases 8 to 11 for each grouping it yields. No discovery phase is optional here. Placement of the groupings goes to roadmap-curator. |

### Phase 1 — Frame the candidate set

- **Input:** a candidate work-item set and the position the requester asks for, in the requester's own words.
- **Output:** a framing record that states the resolved position and how it was resolved: through a kind the selected pack declares with `level_role = "grouping"`, through the entity model, or through the no-kind path, which names the position, the resolved methodology and the owner of the missing declaration (ADR-233 D5).
- **Exit gate:** the position is resolved or the no-kind path is stated, and no kind name or label literal was used as a branch condition.

At the milestone position the method stops here and routes. On the no-kind path the method still runs every phase whose output does not need the container to be a typed item, and the grouping is carried on a grouping label.

### Phase 2 — Current state

- **Input:** the framing record and the candidate set, with the open and recently closed work around it. At the coordination position no framing record exists yet, since Phase 1 runs later for each grouping, so the requested container and the position the host resolved stand in for it.
- **Output:** a current-state record: how the work the set touches is done today, who owns each part, and which systems and artifacts it moves through.
- **Exit gate:** every candidate maps to at least one element of the current state, or is marked as touching none.
- **Optional when:** [RECOMMENDED] the position is a grouping of work items and every candidate has already passed pipeline triage, so the candidates themselves state the current state they change.

### Phase 3 — Pain points, intent against actual

- **Input:** the current-state record and each candidate's stated problem.
- **Output:** a pain-point register in which each entry states the intended behaviour, the actual behaviour, and the evidence for the gap, with an evidence-quality label.
- **Exit gate:** every pain point carries evidence, and no pain point is a proposed solution restated as a problem.
- **Optional when:** [RECOMMENDED] the position is a grouping of work items and every candidate already states the problem it solves with evidence for it.

### Phase 4 — Requirements traced to pain points

- **Input:** the pain-point register and each candidate's acceptance criteria.
- **Output:** a requirement list in which every requirement traces to at least one pain point, and every candidate maps to the requirements it serves.
- **Exit gate:** no requirement lacks a pain point, and a candidate that serves no requirement is carried into Phase 8 as an exclusion to deliberate.
- **Optional when:** [RECOMMENDED] the position is a grouping of work items and every candidate's acceptance criteria already trace to a problem it states.

### Phase 5 — Fit and gap against existing work

- **Input:** the candidates, the requirements, and the open and shipped work in the tracker and the corpus.
- **Output:** a fit-gap verdict per candidate (new work, an extension of existing work, or a reconciliation with work that already covers it), plus a six-dimension checklist whose findings each name an owner.
- **Exit gate:** every verdict was checked against live state rather than against a snapshot or a recalled description, and every checklist finding names the owner it routes to.

This phase is never optional: it is what keeps a grouping from duplicating work that already exists. Verify before recommending, as [decision discipline](decision-discipline.md) requires. The six dimensions and their owners:

| Dimension | What it looks for | Routed to |
|---|---|---|
| Hidden grouping | a candidate that is itself several items of work | release-planner, its backlog-analysis sizing |
| Thrust split | a set too broad to cohere as one grouping | Phase 8 |
| Scope bleed | a candidate that belongs to another grouping or initiative | Phase 8 |
| Readiness | a candidate that would fail the definition of ready | pipeline-triage |
| Re-slice | candidates to split, merge, or reconcile with existing work | Phase 8 |
| Dependencies | ordering edges and gates among candidates and beyond the set | pipeline-triage |

### Phase 6 — Solution design

- **Input:** each candidate grouping that is forming, with its requirements and its fit-gap verdicts.
- **Output:** per candidate grouping, the design questions it owes, the answer or coverage state for each, its component boundaries, and its blast radius.
- **Exit gate:** every design question a grouping owes has an answer or a named open state, and no grouping proceeds on an unstated component boundary.
- **Optional when:** [RECOMMENDED] the position is a grouping of work items and no candidate grouping changes a component boundary or owes a design question its members do not already answer.

The design questions come from the design-axis toolkit by role, keyed on the work nature [ADR-211](../ADRs/ADR-211-design-axes-and-cut-patterns-key-on-work-nature.md) defines. Grounding is pmo-architect's. Where the core reference set holds no such toolkit document, pmo-architect answers the axes for the grouping's work nature directly.

### Phase 7 — Future state

- **Input:** the current-state record, the requirements and the solution-design records.
- **Output:** a future-state record: how the work flows once the groupings ship, and the delta from the current state.
- **Exit gate:** every pain point from Phase 3 is resolved by the future state or named as out of scope with its reason.
- **Optional when:** [RECOMMENDED] the position is a grouping of work items and no grouping changes who does the work, what is handed between owners, or which states the work passes through.

### Phase 8 — Grouping deliberation

- **Input:** the candidate set and the records from Phases 1 to 7, or the framing record alone where every discovery phase was skipped.
- **Output:** the candidate grouping hypotheses. Each grouping states its members, the reason they cohere and a working title. Each candidate carries one disposition: the grouping it coheres into, or excluded with the reason it did not cohere and the owner it is routed to.
- **Exit gate:** every candidate has exactly one disposition, every exclusion states its reason, and every grouping is justified by capability coherence and dependency edges rather than by a target count or size.

Composition is a judgment, not bin-packing. A grouping that exists to reach a number, or to balance sizes, is not a grouping.

### Phase 9 — Draft and readiness-check

- **Input:** the grouping hypotheses and their membership, with each grouping's position.
- **Output:** the composition proposal: one dated folder in the analysis workspace ([analysis-workspace standard](../standards/analysis-workspace-standard.md)) holding a summary with the groupings, the membership and the exclusions; the literal draft of every new card; and each draft's readiness verdict and its content hash.
- **Exit gate:** every draft passes intake-desk's triage-readiness check, and the operator approves the literal proposal, not a summary of it, with the approval bound by hash to the exact drafts and membership it covers.

The proposal pins the repository it is for and carries its own approval-state field, separate from the analysis workspace's staleness status. A draft that fails the readiness check is revised from the desk's rewrite and checked again. A draft edited after its check needs a new check and a new approval.

### Phase 10 — Execute

- **Input:** the approved composition proposal, named explicitly by the operator who invokes the execute step.
- **Output:** the filed cards, each carrying its approved body verbatim and the labels its readers select on; the wired membership; and the proposal's evidence folder, holding the snapshot, the filed record and the verdict.
- **Exit gate:** the read-back matches the approved proposal; a halted run resumes without re-filing a card it already filed; and any recovery follows the Recovery section of the executor's shared approved-handoff filing reference.

The release executor's composition execute step produces them in the six steps ADR-233 D3 fixes: validate the input, snapshot once, file each approved card body verbatim with the labels its readers select on, wire membership, read both back, and record a verdict.

Membership is a native parent where the position resolved a grouping kind, or a grouping label from a registered namespace where it resolved none. A label that does not exist is created deliberately with its approved colour before it is applied. A member that already has another parent or another label in the namespace is not moved unless its approved membership row says to re-home it; otherwise it goes to the disposition queue. Recovery is an operator-approved procedure: filed cards are closed as not planned, never deleted.

### Phase 11 — Validation verdict and disposition queue

- **Input:** the snapshot taken before any write and the read-back taken after the last one.
- **Output:** a validation verdict (pass, or mismatch with each finding) and a disposition queue listing each member the execute step held rather than moved, each with its reason; the candidates Phase 8 excluded stay in the proposal's excluded candidates.
- **Exit gate:** the operator receives both, and nothing in the disposition queue is closed, deferred or moved without the operator's decision.

The verdict checks linking by the expected parent or label, never by the presence of any parent: a member parented somewhere else passes a has-a-parent check while being in the wrong grouping.

## 5. Composition boundary

Every invocation below is a handoff the operator routes. None of these skills is on the auto-cascade allowlist, so no rule lets one invoke another here (ADR-233 D7).

| Skill | The method invokes it for | The method performs itself |
|---|---|---|
| pmo-business-analyst (it composes pmo-process-designer) | Phases 2 to 5 at the coordination position: current state, pain points, traced requirements, fit and gap | framing the set; deciding which discovery phases are optional; carrying discovery outputs into the proposal |
| pmo-architect | Phase 6: component boundaries, blast radius, and the design questions a grouping's work nature owes | recording which design questions each grouping owes and the state of each answer |
| release-planner, backlog analysis and the bundle-composition doctrine | everything at the milestone position, and later the bundling of composed groupings into milestones | nothing at the milestone position; it routes |
| pipeline-triage | the readiness of every card the execute step files or re-homes: definition of ready, duplicate and subsumption, dependency state | the cohesion deliberation (Phase 8) |
| intake-desk | its triage-readiness check of every new card's literal draft before approval (Phase 9) | drafting each new card's body, and revising a failing draft from the desk's rewrite |
| roadmap-curator (neighbour) | placing a coordination container's groupings into the ratified initiative set | never redraws the ratified initiative set |
| release-executor (neighbour) | the composition execute step (Phase 10) | nothing; every tracker write is the executor's |

## 6. Recovered assets

The method was recovered from an archived operator-local playbook that ran one grouping pass to completion. Each asset family was abstracted from what it did, stripped of operator-local paths, run paths, methodology literals and fixed counts, and checked against live state. The "Verified at" commit is the tracked tree those checks read.

| Asset family | Disposition | Lands as | Verified at |
|---|---|---|---|
| Design map | Recovered | Phase 8 grouping hypotheses and Phase 5 fit-gap verdicts, held in the composition proposal | a00c7920c |
| Grooming prompt | Recovered | Phase 5 six-dimension checklist, each dimension routed to its owner | a00c7920c |
| Triage prompt | Superseded by intake-desk and pipeline-triage | the desk's readiness check of each new draft, then triage of each filed card; the old bulk body overwrite is not recovered | — |
| Card exemplars | Superseded by intake-desk | fields elicited from the selected pack's kind | — |
| Validation queries | Recovered | Phase 11 verdict, read by the release executor's composition execute step | a00c7920c |
| Snapshot script | Recovered | Phase 10 snapshot, taken once by the release executor's composition execute step | a00c7920c |
| Validation script | Recovered | Phase 11 verdict and disposition queue, recorded by the release executor's composition execute step | a00c7920c |
| Host gotcha index | Recovered | the host lessons below, carried by the release executor's composition execute step's reads | a00c7920c |

The archived bulk overwrite of card bodies is deliberately not recovered. It replaced bodies that a person may have written without reading them first, which [external-seam conduct](external-seam-conduct.md) forbids; this method files new cards only.

**Host lessons.** Each was re-checked against the live host before it was kept:

- A list read stops at a default result cap without saying so. Read with a cap at least the size of the population, or paginate, and confirm the count you got.
- A filing call addresses a milestone by its name, not its number.
- One read surface omits a parent edge when an item has none, so a missing field does not distinguish "no parent" from "not read". Read the parent edge per item from a surface that returns an explicit empty value.

Three lessons in the archive could not be re-checked without writing to the tracker, so they are not carried as facts: a per-call ceiling on batched link writes, a link removal that reports success while the link persists, and a read surface that lags a write. The execute step's read-back and its bounded retry guard against the last two by design.

## 7. Worked example — grouping deliberation

A synthetic candidate set of nine items, A to I, offered at the grouping position. The selected pack declares a grouping kind, so each grouping gets its own card.

| Candidate | Disposition | Reason | Routed to |
|---|---|---|---|
| A, B, C | coheres into grouping 1 | all three deliver one capability (importing a record type) and share one dependency edge | — |
| D, E, F, G | coheres into grouping 2 | all four change one reporting surface; E and G depend on D | — |
| H | excluded | a duplicate of B, which already covers its acceptance criteria | pipeline-triage, for duplicate and subsumption |
| I | excluded | it did not cohere: it serves no requirement either grouping traces to, and grouping it with either would make that grouping a container for unrelated work | the operator, for a decision on whether it belongs elsewhere |

Nine candidates became two groupings of three and four. Two candidates were excluded, each with its reason. The proposal carries both grouping cards' literal drafts, the membership of each and the two exclusions, which stay in its excluded candidates; nothing is filed until the operator approves it. The disposition queue is the execute step's, for members it holds rather than moves, so neither exclusion enters it.

## See also

- [ADR-233](../ADRs/ADR-233-composition-method-is-core-and-enters-through-the-release-planner.md) — the decision this method implements.
- [ADR-211](../ADRs/ADR-211-design-axes-and-cut-patterns-key-on-work-nature.md) — the work nature Phase 6 keys on.
- [ADR-049](../ADRs/ADR-049-canonical-initiative-roadmap-vocabulary.md) — why the coordination position is a grouping label plus a roadmap.
- [ADR-019](../ADRs/ADR-019-specialists-compose-not-absorb.md) — compose, do not absorb.
- [Discovery discipline](discovery-discipline.md) — the activity class the discovery front-end belongs to.
- [Root-cause analysis](root-cause-analysis.md) — the shape this method follows.
- [Terminology glossary](../specs/terminology-glossary.md) — the two composition terms.
