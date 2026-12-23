# Elicitation Loop

The mechanics of Mode A (the four-phase elicitation loop), the phase gates, the
type-landing criteria, the altitude model, and the 5-test rule that Mode B applies
and Mode A enforces live. Grounded in the IIBA BABOK Guide v3 Elicitation and
Collaboration knowledge area (Prepare → Conduct → Confirm) and its Requirements
Classification Schema (business / stakeholder / solution / transition requirement
levels). The technique cards the loop draws on live in
`references/technique-library.md`; the type registry and the field-derivation
contract live in `references/type-map.md`; the emission contract lives in
`references/output-contract.md`.

## Phase gates (binary, agent-executable)

Each phase boundary is a gate the agent evaluates as a binary checklist before
advancing — written so the loop runs consistently, not "use judgment." Advance
only when the checklist passes; otherwise take the "if not met" action.

| From → To | Gate name | Advance ONLY when (binary checklist) | If not met |
|---|---|---|---|
| Phase 1 → 2 | **Altitude gate** | (a) An altitude is named (run-the-business vs change-the-business, then the specific level); (b) it is recorded as confirmed-by-user OR flagged `[ASSUMPTION – CONFIRM]` (never silently assumed). | Ask one altitude-disambiguating question (not a battery), or record the assumption and proceed. |
| Phase 2 → 3 | **Type-landing gate** | All of: (a) one type proposed from `references/type-map.md` with a one-line "why this type" rationale; (b) the type-landing criteria (in `references/type-map.md`) pass for that type; (c) the user has not contradicted it; (d) the type is held provisional (re-route allowed through Phase 3); (e) **for a container altitude only** — the container-altitude existing-owner scan (see § Phase 2) has run and any plausible existing owner has been surfaced to the user (leaf altitudes — story / task / bug: N/A, they advance directly); (f) the methodology-resolution step (§ Phase 2) has run for this invocation and the proposed type is a member of the derived kind registry — a resolved-methodology kind or an invariant-tier type; an unresolved methodology is carried as an explicit caveat, never a silent archetype default. | Re-run type selection; if genuinely ambiguous, name the contenders and record the chosen one as `[ASSUMPTION – CONFIRM]` for triage. If a container's existing-owner scan surfaced a match and the user chose enrich, do not advance to Phase 3 — deliver the comment-ready enrichment block for the existing owner instead. |
| Phase 3 → 4 | **Clarity gate** (the stop condition) | The 5-test (T1–T5) passes for this type at this altitude AND every unresolved point is captured as either a deferred `[ASSUMPTION – CONFIRM]` or an owned handoff item — not left silent. | Continue eliciting the specific failing test only; do not open new lines past intake-ready (over-elicitation guard). |
| Phase 4 → emit | **Confirm gate** | The user returns an explicit binary approval via AskUserQuestion on the rendered item. | Do not emit. Revise per the user's edit and re-present, or fall back to the copy/paste body. |

## The altitude model (assume → confirm → carry)

Users enter intake at different altitudes. Meet them where they are — by proposing
an assumed altitude and confirming it, not by silently classifying. Folds the
run-the-business vs change-the-business entry cut and the unresolved-altitude carry.

| Step | Behavior |
|---|---|
| **Entry self-ID** | Open with run-the-business vs change-the-business — the coarse cut users generally can self-identify. Run-the-business ≈ operational / keep-the-lights-on; change-the-business ≈ initiatives / features / improvements. |
| **Assumed altitude** | From the entry cut plus the user's framing, propose an assumed specific altitude (initiative / story / task / bug) and state it back. The proposal is an assumption, explicitly labeled, not a silent classification. Example: "this reads like change-the-business work — a new capability — at roughly an initiative level; does that match?" |
| **Confirm** | Ask the user to confirm or correct the assumed altitude. This is a good AskUserQuestion candidate when the choice is discrete. |
| **Unresolved → flagged assumption** | If the user genuinely does not know and the agent cannot align, the altitude remains `[ASSUMPTION – CONFIRM]` in the item, carried to a human reviewer at triage. The loop proceeds at the best-guess altitude rather than stalling. |
| **Sort to container** | With user confirmation, sort the item to its place in the intake hierarchy (the altitude → type-emphasis table in `references/type-map.md`). |

Altitude maps to the BABOK Requirements Classification Schema: business requirement
(initiative / portfolio) → stakeholder requirement (feature / story) → solution
requirement (task / bug) → transition requirement (migration / rollout). The
altitude → type-emphasis table lives in `references/type-map.md`.

## "Over-defined" is relative to altitude

Over-definition differs by altitude. The clarity gate reads this rule to decide what
counts as "beyond intake-ready".

**The three altitude bullets below are the neutral-registry floor** — the depth
guidance that applies when no methodology kit resolves for the intake scope. That is
what they always were: `references/type-map.md` already describes the altitude →
field-emphasis table they key off as "the invariant floor that projection overlays."
When a kit **does** resolve, the bar is the resolved kind's own declarations instead,
read per the `appropriate depth` dimension of
`core/standards/work-item-authoring-standard.md` — Phase 3 states that read — and the
floor is not consulted.

- **Initiative / business altitude:** over-defined = the item commits child-level
  mechanism or task breakdown (the children belong in later slicing); intake-ready =
  outcomes + domain + a callout that decomposition follows.
- **Story / stakeholder altitude:** over-defined = the item commits an implementation
  mechanism (algorithm, data structure, file-internal pattern) at intake;
  intake-ready = acceptance criteria + value + WHAT-framed proposed change.
- **Task / solution altitude (including bug):** more detail is expected — exact
  reproduction, environment, affected files; over-defined here means prescribing the
  fix's internal design (the HOW), not capturing reproduction precision.

The tests the agent applies are not stated here, and they do not share an owner.

- **Per kind** — over-definition and under-definition, measured against *this* kind's
  altitude, are the `appropriate depth` dimension of
  `core/standards/work-item-authoring-standard.md`. Apply it to the resolved kind's
  own declarations when a kit resolves; Phase 3 states that read. That standard's
  § 3 says in terms that both halves of its test are per-kind.
- **Across kinds** — whether the proposed change commits a HOW at intake at all,
  whatever kind it is, is `release/references/how-to/intake-style-guide.md` § 4's
  over-definition test, applied under the WHAT-framing this file enforces below. The
  story and task floor bullets above state exactly that test.

Both are cited rather than restated, so each rule keeps one home. **When no kit
resolves, the floor bullets above state the bar directly** — the per-kind test takes
its input from a kind's own criteria statements and there are none to read, while the
cross-kind test never depended on a resolved kit. Over- and under-definition are both
quality failures the 5-test catches.

## The four-phase loop (Mode A)

### Phase 1 — Meet at altitude (BABOK Prepare for Elicitation, adapted)

Detect the user's framing and propose an assumed altitude per the altitude model
above — open with run-the-business vs change-the-business, propose a specific
altitude, state it back, and confirm. If the user cannot align, carry the altitude
as a flagged `[ASSUMPTION – CONFIRM]` to triage; do not stall. Pass the altitude
gate before advancing.

### Phase 2 — Identify type and place in the hierarchy (BABOK Conduct, classification step)

**Methodology-resolution step (runs first, before the type proposal).** Resolve the
active methodology for the intake scope and derive this invocation's kind registry:

1. **Scope.** The intake scope is the active project context when one is loaded
   (its `PROJECT.md` is the project-rung surface); otherwise the deployment scope
   (the operator-config default). The Phase-1 domain cut has already routed away
   project-operational items; this step fires for the work items the desk owns.
2. **Resolve the value — cite the platform resolver, never re-implement it.** The
   effective value of a methodology field for a scope resolves via the 5-rung
   cascade in `core/governance/OPERATIONS.md` § Platform-Config Resolution Protocol
   (Rule 1: global default → portfolio → program → project → individual,
   most-specific wins; Rule 2 default-fallback). **Field order: read
   `operational_methodology` first — the per-space operations field (intake is an
   operations-space act; a value set at any rung wins over `delivery_approach` at
   any rung). When no rung sets it, fall back to `delivery_approach`** (project-rung
   value: the `PROJECT.md` field per the Methodology Awareness Protocol; rung-1
   floor: `operator.toml [methodology].default_delivery_approach`).
   `release_methodology` is never read at intake — it governs the release
   pipeline's own delivery flow downstream, not work-item vocabulary at the desk.
3. **Branch per the skill-consumption pattern** (`methodology-parameterization-v1.md`
   § 5 — cited, not restated): CASE 1 single archetype · CASE 1-ARRAY Hybrid-Two
   `[A, B]` (the union of both constituents' registries) · CASE 2 Custom-with-base
   (the base archetype's registry as the default the block overrides) · CASE 3
   Custom-null (the block directly; when it cannot supply a kind set, proceed
   methodology-agnostic WITH an explicit caveat — never silently default to any
   archetype).
4. **Derive the kind registry** per the kind-derivation contract in
   `references/type-map.md` (operator type-pack override → selected methodology
   pack(s) → Layer-2 map fallback → the invariant tier; the derivation order lives
   there, not here).
5. **Resolve once per invocation; never cache across invocations** — the fields are
   project-level mutable (Methodology Awareness Protocol Rule 1).
6. **Unresolved is a caveat, not a default.** When neither field resolves at any
   rung, use the documented consumer fallback: the methodology-neutral invariant
   registry **and its altitude floor as the depth guidance** — both halves of the
   fallback, not the field set alone — logging
   `[platform-config: methodology unresolved; using the neutral intake registry
   and its altitude floor for depth]` in the run output.

This step is the interactive loop's resolution surface (Modes A and B consume it;
the ambient path keeps its own narrower implied-type contract).

**Place and relate per the mapping framework (the § 4.2 consumer contract).** With
the registry derived, Phase 2 executes the place-and-relate procedure of
`core/disciplines/work-organization-mapping-framework.md` § 4.2 (cited, not
restated): resolve the proposed kind to its hierarchy level via its
`methodology_projection` (pack kinds) or the Layer-2 row (map-derived kinds) —
under every methodology the finest execution unit lands at the **Work Item level**;
intermediate names (an Epic-equivalent, a WBS-summary) are **grouping kinds at the
Work-Item level, never new hierarchy levels**. **Place** = the item attaches to its
Milestone / Workstream parent via `BELONGS_TO` (the rollup edge). **Relate** =
propose edges only from the built relationship vocabulary — `BELONGS_TO` for
containment, `DEPENDS_ON` / `BLOCKS` for ordering — and, when the resolved kind
declares `relationships.allowed_types`, only from that declared subset. Never
invent an edge type; never propose a grouping-of-groupings (an Epic-equivalent
contained by another Epic-equivalent). **Caveat-on-gap:** a kind that cannot be
mapped and has no parent hint is placed at Work-Item level under the active
Milestone and flagged as an inferred placement — never silently mis-leveled, never
a fabricated parent (§ 4.2 step 5).

Propose the work-item type from the registry in `references/type-map.md` and its
place in the intake hierarchy. State the proposed type and why ("this is a `bug`
because it describes broken behavior, not a missing capability"). Evaluate the
type-landing criteria (in `references/type-map.md`) for that type before advancing.

**One work item per request.** Capture the idea at its right altitude and create
exactly one item — do not auto-decompose. When the idea is a container (an
initiative or epic-equivalent), the candidate child work (discovery / research /
integration / development / testing / rollout, etc.) is noted in the body as a
decomposition callout for later agents to validate and slice. Slicing rules already
exist elsewhere in the platform; intake surfaces the breakdown, it does not perform
it. (Worked example: a "customer self-service pickup tool" stays one item; the
discovery / research / integration / dev / testing breakdown is a body callout for
later slicing, not N child issues.) Get user confirmation on the container framing.

**Container-altitude existing-owner scan (containers only).** Before advancing a
**new container** (an initiative / epic-equivalent — the Initiative/portfolio
altitude that maps to `improvement` with a child-decomposition callout per
`references/type-map.md`) past the type-landing gate, scan the work tracker for an
existing owner of the same capability surface — a scoped search on the container's
key terms (GitHub MVP: `gh issue list --search "<container key terms>" --state open`,
and check the milestones for already-owned scope). This scan is **altitude-gated to
containers**: story-, task-, and bug-altitude items do **not** run it and advance
directly to Phase 3 (the between-clarity-and-confirm tracker scan in SKILL.md failure
mode "Work item filed without consulting existing tracker state" is their duplicate
backstop) — the container scan fires earlier, at container-framing time, because a
duplicated initiative strands a whole workstream and is the costliest duplicate to
unwind after its fields are elicited. On a plausible match, surface it as a single
question and **re-route to enrichment** ("possible existing owner: an open
initiative / epic with matching scope — frame a new container anyway / enrich the
existing owner"); on "enrich," stop the container loop and deliver the captured
framing as a comment-ready block for the existing owner rather than proceeding to
elicit a duplicate container's fields. This applies the CLAUDE.md **Pre-creation
governance check** issue-creation duplicate-discipline (enrich an existing owner
rather than restate its scope in a parallel issue) at the container gate. The scan
running and any match being surfaced is a **hard condition** on the container's
type-landing advance; the enrich-vs-new **decision** stays the user's.

**Re-routing rule.** Treat the type as provisional through Phase 3. As elicitation
develops, if the user's answers reclassify the item, re-route explicitly and say
why — do not lock the first guess. Common re-routes:

- A "bug" that is actually a missing capability → re-route to `improvement`.
- A "task" that is actually three unrelated changes → still ONE improvement at the
  container altitude with the split noted in the body for later slicing (T1 informs
  the callout); do not auto-split into separate items at intake.
- A thin item that cannot reach intake-ready → route to `observation` (the
  placeholder tier).

The re-route is the correct behavior, not a failure. Announce it in one line and
reset to the new type's field set.

### Phase 3 — Elicit type/level fields + re-elicit unclear (BABOK Conduct, the techniques)

Ask for the field set THIS type at THIS altitude requires, per
`references/type-map.md` (which derives the required fields, dropdown options, and
default labels at use time from each type's `.github/ISSUE_TEMPLATE/<type>.yml` —
never a duplicated inline list), using the domain-adaptive technique selector in
`references/technique-library.md`. For a methodology-resolved kind, compose the
field ask from the kind's declared field set (the inherited Work-Item core plus the
kind's `kind_specific` fields, per the kind-derivation contract in
`references/type-map.md`) — that is the ask's **expected structure and required
content**, the standard's first two dimensions — and shape the ask's **depth** from
the same kind's own declarations, per the `appropriate depth` dimension of
`core/standards/work-item-authoring-standard.md`. The emission template's required
structured fields still ride per the field-derivation contract,
and the 5-test remains the invariant clarity gate either way. Apply the 5-test rule
live (see below) so the emerging item is neither under- nor over-defined for its
altitude.

**Which declarations carry the depth.** That dimension names two realizers and both
are read. The standard is the rule's one home, and what follows is a **summary
carried here so the rule can be applied literally at elicitation time** — not a
second statement of it. **Where this summary and the standard diverge, § 2.2 of the
standard governs**; re-read it there rather than relying on these bullets.

- **The kind's `criteria.*.checks[]` entries that land in the depth dimension** —
  what this kind is made responsible for deciding, and what it leaves to a
  neighbour. Which entries those are is decided by that standard's § 2.2 ordered
  procedure, applied per entry and stopping at the first yes: an entry asserting
  over the item's **shape** is structure; an entry turning on whether a declared
  field or edge is **present and populated** is content; only an entry falling
  through both bounds depth. Do not read every criteria statement as depth — the
  ordering is what keeps the three dimensions disjoint, and collapsing it pulls
  shape- and presence-asserting checks into the depth bar.
- **The block-level `source` on a declaration the kind left empty on purpose** —
  the practice basis for declaring nothing at this altitude. The discriminator is
  the **array**, never the block: the block's declaration array (`checks` /
  `kind_specific`) is present and empty, and the block carries a `source`
  (`core/schemas/work-item-type-schema.md` § 1.2.1 *Content provenance*). A
  `criteria.*` block always carries `criteria_version` and a `fields` block always
  carries `core`, so no block is ever itself empty; reading for an empty block
  finds nothing.

Depth therefore resolves three ways, and the middle one is the one to get right:

| Outcome | Condition | Behaviour |
|---|---|---|
| **resolved** | a kit resolved, and the kind carries at least one depth-dimension `criteria.*.checks[]` entry | shape the ask's depth from those statements; the neutral floor is **not** consulted |
| **reasoned-empty** | a kit resolved, and the relevant declaration array is present and empty with a block-level `source` | **the emptiness is the guidance.** Do not substitute the neutral floor — state the basis the `source` gives, and ask nothing the resolved practice does not require. A reasoned empty set is content, not absence |
| **unresolved** | no kit resolved, **or** a declaration is absent or unreadable with no `source` | fall back to the neutral floor — the three altitude bullets above — **with the caveat**, never silently |

**Evaluate the table per realizer instance, not once per kind.** These rows are not a
first-match ladder over kinds. Run them over each declaration the kind carries — each
`criteria.*` facet and the `fields` block — and apply every row that fires. A kind can
land in `resolved` **and** `reasoned-empty` at the same time, and in the shipped packs
that is the ordinary case rather than an edge one: populated depth entries in one
array, a reasoned-empty array with a block-level `source` in another. Read
`resolved`'s *"the kind carries at least one depth-dimension entry"* as a claim about
the array being read, and shape the ask from the resolved statements **while** stating
the basis each empty array's `source` gives. Stopping at `resolved` because the kind
matched it somewhere suppresses every reasoned-empty statement that kind declares,
which is the one outcome this table exists to protect.

**How the manifest is read.** Resolve the eligible pack set and the kind union
through the oracle `references/type-map.md` already names; that mode returns
declaration-level provenance only and never a check statement. Read the depth
statements themselves from the resolved manifest **directly** — the platform reader's
**default** mode fragments the `checks[]` inline-table arrays, returning split
`statement` values while reporting a clean parse, so a fragment-shaped depth bar would
read as a successful one. A content-capturing mode that returns the statements whole
exists and is **opt-in**, so the default is what an uninstructed read gets; the
instruction stands because a reader that cannot tell which mode produced its input
cannot tell a whole statement from a fragment either.

**Re-elicit any unclear item once, following the define process.** If a captured
field is vague, ambiguous, or fails a test, loop back on that specific field and
re-elicit it — do not paper over it or carry a vibe forward. An assumption is the
fallback when the user genuinely cannot resolve the field now, not the first resort.

**Enforce the WHAT/HOW boundary live.** Intake commits WHAT (problem, constraints,
observable outcome, acceptance criteria); HOW (algorithm, data structure,
file-internal pattern) is Stage 5 Solutioning's job. If the user prescribes a
mechanism, record it as `[ASSUMPTION – CONFIRM] mechanism deferred to Stage 5`
rather than baking it into the item. The signal of an over-specified contribution
is pseudocode, a named implementation pattern, a line-level surgical directive, or
an algorithm-step description — capture the underlying need, defer the mechanism.

**Assumptions become owned handoff items (see § Assumptions-as-owned-handoff-items).**
Each `[ASSUMPTION – CONFIRM]` the loop emits is tagged with the stage that owns it
and lands in the body for progressive downstream closure — not left as a loose
annotation, and never fabricated or silently dropped.

#### Clarity-based exit (no hard follow-up limit)

The exit criterion is **the 5-test passing for the type at this altitude** (the
clarity gate), not a question count. There is no hard "Max 5 questions" cap as an
exit here — that platform guardrail survives only as cadence discipline (small
batches, sharp questions, echo back what was captured). Use the go-deeper-vs-stop
guidance:

- **Go deeper when:** a required field is still missing or vague; an acceptance
  criterion is not yet a verifiable predicate; the type is still genuinely
  ambiguous; or an `[ASSUMPTION – CONFIRM]` could be cheaply resolved by one more
  question and resolving it materially de-risks downstream rework.
- **Stop when:** the 5-test passes for the type/altitude AND remaining unknowns are
  legitimately downstream (deferred-with-marker or owned handoff items).

The balance: avoid over-determinate rigidity (do not interrogate to exhaustion) while
capturing enough that downstream rework is not forced (some work legitimately needs
more detail). The altitude-relative over-definition rule above is what makes this
pathing clear.

### Phase 4 — Confirm and emit (BABOK Confirm Elicitation Results)

Render the item body against the identified type's field set (derived from the
template per `references/type-map.md`), including the owned-assumption block. Run
the 5-test as the clarity gate. Present the rendered body plus the 5-test verdict.
**Obtain an explicit binary approval via AskUserQuestion** (the confirm gate; see
`references/output-contract.md`). Only on approval, emit per
`references/output-contract.md`. For a container, the decomposition callout is shown
in the rendered body before approval — never auto-created as child items.

## Assumptions-as-owned-handoff-items

Every `[ASSUMPTION – CONFIRM]` the desk emits is a typed, owned handoff item in the
body, not a loose annotation — captured for progressive closure by the right
downstream agent.

- **Shape.** Render each assumption as a body line of the form:
  `[ASSUMPTION – CONFIRM] <the assumption> — owner: <stage> — to close: <what evidence/decision resolves it>`
  where `<stage>` is one of the named downstream owners: **root-cause / research /
  dependency / design / architecture / slicing / estimation / resourcing**, or
  **triage** for an unresolved altitude.
- **Where they land.** In the item body — in the type's natural field (e.g. an
  improvement's Affected Files carries `[ASSUMPTION – CONFIRM] TBD — identified in
  Planning`; a deferred mechanism carries `[ASSUMPTION – CONFIRM] mechanism deferred
  to Stage 5`) and/or in a dedicated **"Open assumptions (owned for downstream
  closure)"** block when there are several. This keeps the assumptions visible and
  routable rather than buried.
- **Re-elicit-unclear first.** Before emitting an assumption, re-elicit the unclear
  item once (per the define process). An assumption is the fallback when the user
  genuinely cannot resolve it now, not the first resort.
- **The desk does NOT investigate-or-close them.** Intake's job is to emit
  well-formed owned assumptions; the mechanics of who picks them up and how they
  close are a separate downstream convention, out of this skill's scope. The
  `references/output-contract.md` states this boundary.

## The 5-test rule (T1–T5)

Apply these five binary tests at authoring time. Mode B runs them once against a
user-supplied draft; Mode A re-runs them after each elicited field and treats them
as the clarity-gate stop condition. If all five pass for the type/altitude →
intake-ready. If any fails → re-elicit that field, defer the relevant part to Stage 5,
note a container split in the body, or route to `observation` per the failure routing
below.

**Registry conformance rides the 5-test when a methodology resolves.** Mode B's
readiness check and Mode A's clarity gate also verify the item's type is a member
of the derived kind registry; a well-formed draft carrying an off-registry type
returns the re-type recommendation (the resolved kind at the draft's altitude)
alongside the 5-test verdict.

**A container's measured claims ride the 5-test.** A container is an initiative, an
epic or its equivalent, or any kind that declares `level_role: grouping`. In every mode,
after T1, read its body for **measured claims**: a sentence, bullet or table row that
reports a search as finding nothing, or that gives a number a second person could check,
zero included, when the case for the item or its size rests on it. Count a claim once,
however many numbers it holds and however often it repeats. For each one the body shows:

- **Probe** — the exact command or query, or the name of the file or record read. A
  placeholder such as `<export file>` stands in for a machine path, a host, a private
  file name, or a person's or customer's name, and still counts.
- **Denominator** — how many things were looked at, as a number, not a named scope. A
  count of a whole set ("24 hooks") is its own. A percentage, or a count of the members
  with some property ("207 issues with no label"), needs the size of the set. A count of
  search matches needs the number of files or records searched. A measurement of one
  named thing needs none.
- **Control** — for a zero, an empty search or an all-clear ("43 of 43 pass"): a result
  showing that the check can find something. For a zero or an empty search, a non-zero
  count from the same form of command over the same files, in the same claim, is one. For
  an all-clear, a failing case the check caught is one. No other claim is asked for a
  control here.

Skip targets, limits, plans, estimates, dates, versions, issue numbers and numbers inside
a name; counts of the item's own children or of anything listed in full; figures quoted
from a named source outside the project; numbers given as one of the three pieces; lines
already recorded as assumptions; and a plain statement that something is missing.

Beside the 5-test verdict, show one flag line for the claims that share a source and the
same gaps. Quote each claim, and name only the missing pieces, by the labels above:
`Measured claim flagged: "<the claim>" — missing: <probe, denominator, control>`. End
with `Measured claims: <n> checked, <m> flagged`, both counting claims and not lines, or
`Measured claims: none`. If the case rests on a sentence whose own words say that
something is missing, not one that only implies it, and the body shows no search for it,
add one line for the item, quoting that sentence: `Absence taken as stated: "<it>"`. In a body the desk is given, a claim whose missing
pieces an owned assumption already names counts once as flagged, however its lines are
labelled, and gets no new flag line.

In a body the desk writes, keep a flagged claim as written, and add one owned assumption
for each flag line, in an "Open assumptions (owned for downstream closure)" block under
its own heading: `[ASSUMPTION – CONFIRM] <the claim> — owner: research — to close: add
its <missing pieces>`. Also write the total as a hidden line, below the lines
that open the body (provenance, `filing-threshold:`, and `**Category:**` or
`**Severity:**`): `<!-- measured-claims: <n> checked, <m> flagged -->`, or
`<!-- measured-claims: none -->`. In Mode A the flag line is the one re-elicitation: add
what the user supplies, and keep the lines only for what is still missing. In Mode C the
lines go back to the caller.

This reads whether a piece is present. It never grades one and never invents one. It is
not a sixth test: it changes no T1–T5 result, downgrades no item and never holds back
filing. The pieces come from PV-0 to PV-3 of
`core/disciplines/review-discipline-principles.md`; the desk asks for the three above and
nothing further.

**Runner: NONE — a registered named gap.** Its register row is in
`core/standards/gate-efficacy-standard.md`.

| # | Test | Pass if |
|---|---|---|
| T1 | Atomic? Could this be reverted by a single revert — one cohesive change? | Yes. If two or more unrelated changes, keep ONE item at the container altitude and note the candidate split in the body for later slicing (do not auto-split at intake). |
| T2 | Determinate design? Is there a single reasonable implementation, or is the design boundary deferred to Solutioning explicitly? | Single, OR the design is deferred with an explicit `[ASSUMPTION – CONFIRM]`. If the author is secretly assuming a design without naming it, fail. |
| T3 | Verifiable AC? Can a fresh agent check each acceptance-criterion predicate by reading a file, running a command, or inspecting an output? | Yes — each AC is a predicate. If any AC is a vibe ("works correctly", "improves flow"), fail. |
| T4 | File pointer? Does the proposed change name at least one specific file/section, OR explicitly say `[ASSUMPTION – CONFIRM] TBD — identified in Planning`? | Yes — directional or deferred-with-marker, not silent. |
| T5 | Risk surfaced? Are the known risks, cross-issue conflicts, or concurrent-work conflicts named (even a one-liner), OR an explicit "None identified"? | Yes — risks named if they exist, or an explicit declaration. Silent = fail. |

### Failure routing

- T1 fails → keep ONE item at the container altitude and render the candidate
  breakdown as a decomposition callout in the body for later slicing; the desk does
  not auto-create child items.
- T2 fails → do not commit a design at intake; mark any design assumption
  `[ASSUMPTION – CONFIRM] mechanism deferred to Stage 5` (an owned assumption). The
  item is still intake-ready; Solutioning will activate.
- T3, T4, or T5 fails and the user cannot fix it after one re-elicitation → route to
  `observation` (the lightweight placeholder tier); explicitly stage the finding as
  a placeholder. Triage promotes it to `improvement` later when enough context
  exists. This is the correct route — never force a thin `improvement` past a failing
  test.

### The stop condition (over-elicitation guard)

The 5-test is the stop condition, not a starting point for more questions. The moment
all five pass for the current type and altitude and remaining unknowns are downstream
(deferred-with-marker or owned handoff items), move to Phase 4 (Confirm and emit).
After they pass, offer once ("anything else to add?"), then emit. Continuing to elicit
"nice to have" detail past intake-ready produces an over-defined item and a fatigued
user — apply the altitude-relative over-definition rule to recognize it.

## WHAT-framing rewrites (used by Mode B and by Phase 3)

When an item commits a HOW that belongs at Stage 5, rewrite it in WHAT framing: state
the observable outcome the system must produce, the constraints that bound it, and
the directional file pointer; let Solutioning choose the mechanism. Examples of the
move:

- "Change line 42 of the auth module to X" → "Header parsing returns undefined when
  the proxy strips the field; affected: the auth module's header-resolution path
  (precise scope identified in Planning); acceptance: a request without the header
  returns 401, not 500."
- "Use the visitor pattern to walk the tree" → "Tree traversal must support pluggable
  per-node behavior so the linter, formatter, and resolver share traversal logic;
  acceptance: each caller subscribes to at least one node-type handler and the same
  tree is walked by all three without re-parsing."
- "Loop over the array, filter by status, then map to strings" → "The status panel
  must show only active items, formatted per the display schema; acceptance: inactive
  items are not rendered; rendered items match the schema field set."

The general test for over-definition: if the proposed change contains pseudocode, a
named pattern without an `[ASSUMPTION – CONFIRM]` marker, a line-level surgical
directive, file-internal naming presented as a design choice, or a specific algorithm
description, T2 fails — rewrite using the formula above and defer the mechanism as an
owned assumption.
