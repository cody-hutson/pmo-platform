---
title: People Capability/Coverage Graph
purpose: The K1 spec for the people capability/coverage graph — composing the operator-instance people-roster with the FROZEN Person and Resource entities into a queryable coverage view.
type: discipline
status: ACTIVE
reversibility: CHEAP / Confidence HIGH
---
# People Capability/Coverage Graph

<!-- repo-integrity: allow-issue-ref -->
<!-- reference-durability: allow-link -->

**Status:** Canonical (K1 codified-knowledge spec)
**Owner:** `core/disciplines/people-coverage-graph.md`
**Composes:** the operator-instance functional people-roster (`people-roster.yaml`) + the FROZEN Person entity (`project-entity-model.md` §4) + the FROZEN Resource entity (`project-entity-model.md` §4), joined on `person_id`.

---

## 1. Purpose & boundary

This document specifies the **capability/coverage graph**: a read-time composed VIEW that lets a PMO agent answer who does what, who covers whom, and who can cover a given capability — without standing up a parallel people store. The graph composes three sources and forks none of them: the operator-instance functional roster supplies functional attributes (preferred name and spelling, roles, capability tags, coverage and escalation edges, status, project linkage); the frozen Person entity supplies the global identity anchor; the frozen Resource entity supplies project-scoped allocation. All three join on `person_id`, the cross-entity deduplication anchor.

The graph is **composed, not absorbed**. There is no materialized graph file, no derived people store, and no committed cache. The graph "exists" as (a) this documented composition contract and (b) the read-time join a consumer performs. This is the compose-not-absorb posture (per ADR-019 — specialists compose, do not absorb): a layer reads its substrate and never forks a parallel copy of it. Materializing a committed graph cache is forbidden — a persisted copy of roster-derived data duplicates the never-committed roster, drifts from it, re-introduces the staleness problem ambient maintenance exists to prevent, and turns an accidental commit of the cache into the same irreversible leak as committing the roster itself.

**Scope boundary.** This spec owns the graph view and its ambient maintenance. **Consumption is owned downstream by leg D** — the consuming skills that read the view and the registration of the clarification-queue template against its actual readers are a separate work item; this spec defines the read contract leg D consumes and wires no consumers itself.

**Frozen-schema boundary.** This spec adds no field to the frozen Person or Resource entities and adds no field to the roster. It specifies only the *view* over them. The frozen entity field lists in `project-entity-model.md` §4 are unchanged; `core/schemas/entity-field-schemas.md` is read (cited for the `person_id` deduplication anchor and the no-silent-default unresolved-reference rule) and not edited.

---

## 2. The view — read-time composition, joined on `person_id`

The view is computed on demand by a consumer from the three sources below. Each source contributes a distinct slice; the join key is `person_id` throughout.

| Source | Role in the view | Join key | Frozen? |
|---|---|---|---|
| `people-roster.yaml` (operator-instance functional roster) | functional attributes — preferred name and spelling, roles, capability **tags**, `backup_coverage`, `escalates_to`, `status`, `linked_project_ids` | `person_id` (top-level entry key) | No — operator-instance declarative config-layer |
| **Person** (`project-entity-model.md` §4) | global identity anchor — `full_name`, `person_id`, `primary_role` | `person_id` (`Person.person_id`) | **FROZEN — read-only, composed not absorbed** |
| **Resource** (`project-entity-model.md` §4) | project-scoped allocation — `project_id`, `allocation_pct`, `role_on_project` | `person_id` (`Resource.person_id` resolves to `Person.person_id`) | **FROZEN — read-only, composed not absorbed** |

### 2.1 The three view queries

1. **who-does-what** — for a `person_id`: the person's `full_name` and `primary_role` (from Person), their functional `roles` and capability `tags` (from the roster), and every `{project_id, role_on_project, allocation_pct}` they are allocated to (from Resource). Composition: Person joined with roster joined with Resource on `person_id`.

2. **who-covers-whom** — the coverage edge set. For each `person_id`, the roster `backup_coverage` (the list of person_ids who cover them) and `escalates_to` (the functional escalation target — a routing hint, **not** an HR reporting line). The reverse direction (whom does X cover?) is the inversion of `backup_coverage`. Composition: roster coverage edges resolved through `person_id` against Person identity.

3. **coverage-by-capability** — the inverted capability index. For a capability tag, every person whose roster `tags` contain it, annotated with `status` (active / on-leave / departed) so the view answers "who can cover capability C *right now*": an on-leave or departed person is visibly unavailable rather than silently surfaced as coverage. Composition: invert the roster `tags` into a capability-to-person_id index, filter by `status`, resolve to Person identity.

### 2.2 `person_id` is the spine

Every edge and every join in the view resolves through `person_id` — the deduplication anchor that the cross-entity consistency rules across the entity model resolve against. This is why a parallel or unwired people overlay is rejected by construction: an overlay that does not dedup against `person_id` re-introduces the misspelling-and-duplicate problem the functional-graph work exists to eliminate. The view leans on the single anchor so one person is never represented twice within one organization. Across organizations the rule inverts: one human known in two organizations is two Person records, never linked, and no join crosses them (`core/ADRs/ADR-245-organization-boundary.md`, Decision item 5). With two or more organizations, a run's view joins only the Person records of the organization it serves (`core/standards/portfolio-writeback-contract.md` § 8.6).

### 2.3 Alias tracking & rename-safety

A person's display name changes (a legal-name change, a corrected spelling, a preferred-name update), but their **identity must not**. The `_pmo/people/` entity page (the SSOT per ADR-058) carries an **optional `aliases:` frontmatter convention** that makes a rename non-destructive without ever touching the identity anchor.

**This is a template convention, not a frozen-schema field (Q2).** `aliases:` is an optional list on the entity page authored by the Person entity-page template (`operations/templates/person-entity-template.md`); it adds **no field** to the frozen Person entity (`entity-field-schemas.md` §3.10 / `project-entity-model.md` §4) and **no field** to the roster — the frozen-schema boundary above is preserved. It is a rename-safety affordance homed here, in the view/convention layer, exactly as the no-parallel-store rule requires.

The rename-safety rules:

1. **Never edit `person_id`.** `person_id` is the immutable identity anchor (globally unique, V-PER-02). A rename never changes it — every link, FK, and cross-entity reference (`owner_person_id`, `lead_person_id`, `decision_maker_person_id`, the ADR-040 leadership-owner refs, …) targets `person_id`, so they all keep resolving across the rename by construction.
2. **Append, never delete.** On a rename, update `full_name` to the new name and **append** the prior `full_name` to `aliases[]`. The old name is retained, never dropped — so a name-resolution miss against the old spelling still resolves to the right person (the TE-3 / clarification-queue path checks `aliases[]` before enqueuing). Both names are protection entries too: a name added to `full_name` or `aliases` enters the protection list at the generator's next run (§3.3), so a rename needs one.
3. **Links/FKs target `person_id`, not the name.** Because every cross-entity edge resolves on `person_id` (§2.2), no link needs rewriting on a rename — the alias list is purely for name-resolution and human readability, not for re-pointing references.

Worked shape (on the entity page): `full_name: [NEW_NAME]` · `aliases: ["[PRIOR_NAME]", "[EARLIER_SPELLING]"]` · `person_id: person-<stable-slug>` (unchanged).

---

## 3. Ambient maintenance — event-driven refresh + clarification queue

Maintenance is **event-driven on a closed set of named trigger events**, not scheduled or polled. Each trigger is a bounded, enumerable surface; there is no cron job and no background scanner. The refresh registers as one ambient surface under the single workspace `automation_level` ceiling — the established platform pattern for governing ambient action through one dial — rather than inventing a parallel scheduler. When `automation_level` permits ambient action, the refresh executes; the clarification-queue enqueue (§3.2) always happens regardless of the dial, because queuing is observation, not a state-mutating auto-action.

### 3.1 The closed trigger set

| # | Trigger event | What fires it | Refresh action |
|---|---|---|---|
| **TE-1** | `people-roster.yaml` is touched (operator hand-edit or agent machine-write) | roster modification-time change / write completion | re-derive the view's indices (coverage edges, capability-to-person index); **auto-invoke `core/deploy/generate-protection-needles.py --apply`** (see §3.3); resolve any newly-surfaced name against `person_id` |
| **TE-2** | a Resource or owner write references a `person_id` (an allocation write, a RAID-owner reference, an owner-field write) | the referencing write's `person_id` resolution step | confirm the `person_id` resolves in Person and the roster; if it does not, route the unresolved identity to the clarification queue (the TE-4 path) |
| **TE-3** | an external or unrecognized name surfaces during agent work (a transcript names a person not in the roster; an owner free-text value does not resolve to a `person_id`) | a name-resolution miss in any consuming agent | enqueue a clarification item (the candidate name, the surfacing context, the source event) |
| **TE-4** | a `person_id` reference fails to resolve (a ghost reference — the unresolved cross-entity case) | a reference-resolution miss | enqueue a clarification item; the *write* disposition of the ghost reference stays governed by the existing cross-entity unresolved-reference rule — this spec routes the unresolved *identity* to the queue, it does not change the write disposition |

### 3.2 The clarification queue — never silently invent

The clarification queue is the mechanism that makes maintenance safe: an unrecognized or ambiguous person is **queued for operator confirmation, never silently invented**. This is the no-silent-default rule — when a value (here, an identity) cannot be resolved, the system surfaces it for confirmation rather than guessing a default. When a name or reference does not resolve to a `person_id`, the maintenance path writes a queue item and does **not** create a Person, does **not** add a roster entry, and does **not** guess a `person_id`.

**Queue home.** The runtime queue is operator-instance and **never committed** — it holds unresolved real names, which are PII-adjacent, so the never-committed boundary binds it. The runtime file lives at the operator-instance path resolved by `core/deploy/lib-instance-path.sh` (the single resolution site for operator-instance paths — no new path variable is invented). Only a de-identified **schema template** ships, as `operations/templates/people-graph-clarification-queue-template.md`. This is the same split-class shape the platform already uses for hub-state: a customizable-public schema template is tracked, while the runtime instance that mutates frequently and has no cross-operator readership stays operator-local.

**Queue item shape** (one row per unresolved identity):

| Field | Meaning |
|---|---|
| `candidate_name` | the unresolved name or spelling as observed |
| `source_event` | which trigger event surfaced it (TE-1..TE-4) plus the source artifact (transcript / owner field / roster edit) |
| `disambiguation` | candidate `person_id` match(es) the resolver found, if any — for confirm-or-reject |
| `proposed_disposition` | the agent's RECOMMENDED resolution (add as new Person plus roster entry / map to an existing `person_id` / mark external) — a recommendation, not an action |
| `status` | `pending` → (operator) `confirmed` / `rejected`; at two or more organizations a confirmed add-as-new passes through `unassigned` until its Person is keyed |
| `raised` | the date the item was enqueued |

At two or more organizations the template's § Keying at two or more organizations governs who creates and keys the Person, adds its roster entry and regenerates the protection list.

**Resolution is operator-gated.** The operator reviews the queue and confirms each item. On `confirmed`, the operator (or an agent under explicit per-item approval) applies the resolution to the roster or Person — and only then does the identity exist in the graph. On `rejected`, the item is dropped; if it was a ghost reference, the underlying write stays governed by its existing unresolved-reference rule. Nothing leaves the queue into the authoritative graph without operator confirmation.

### 3.3 Roster-touch auto-invoke of the protection generator

`core/deploy/generate-protection-needles.py` is the one writer of the localized-context needle list the PII pre-commit hook scans. It reads the operator-instance roster, the Person records (`full_name` and `aliases`) and the Organization records, and writes each person's name under its owning organization, at a confidence set by the name's form. `core/deploy/extract-roster-needles.sh` remains as an entry point that runs it, with or without a roster, and writes nothing. A needle hit blocks the commit wherever that hook is installed, at every setting of its mode dial; the dial governs only a missing or empty list. Names belonging to an organization's operator, values under five characters and values in the exemption file beside the list are filtered and reported by class; no list line is ever removed.

**TE-1 (roster touch) runs the generator with `--apply`**, closing the staleness window a by-hand run leaves. No hook or tool fires TE-1 today: a procedure that touches the roster runs the generator as its own step, as the clarification-queue template's § Keying at two or more organizations does, and Check 84 fails a list left behind the roster as `STALE`. An edit of a Person page is no trigger event, but it leaves the list behind in the same way when it adds a page or changes a name, an alias or an owner key: run the generator after it. A run that changes nothing writes nothing, so repeated invocation is safe. While an employer or client organization has no protection entries the generator refuses (exit 2) and leaves the list unchanged; TE-1 surfaces the refusal, and names added meanwhile reach the list at the first run after that organization gains an entry.

**When names wait for the operator's answer, an agent reports and does not answer.** The generator also refuses (exit 2, list unchanged) while a new name from a Person record is part of an operator's name (`PART-OF-OPERATOR`) or is one word (`ONE-WORD`). An agent that runs the generator and meets this stop reports the rows to the operator as they stand. It adds no exemption line and no `protection` entry, and it never passes `--names-read`: that flag is the operator's word that they have read the rows. The generator's text says the same, but nothing tests who types the flag, so this is a rule of conduct. `docs/organizations.md` § People on the roster says how the operator settles each row.

TE-1 also surfaces a non-zero `roster-unassigned` count from the run's output: those names of people sit in the list's `neutral` block, which means they belong to no organization, so they block at commit and at a public destination but are outside the cross-organization check until their owner is keyed. The auto-invoke only *calls* the already-built, already-allowlisted generator; this spec authors no new executable script and changes neither the generator nor the PII hook.

---

## 4. Provenance & conflict rules — `person_id`-anchored

Every fact the view surfaces carries its origin, read from the source's provenance discriminator.

| Fact class | Provenance source | How it is read |
|---|---|---|
| Identity (`full_name`, `primary_role`) | **Person** (frozen) | authoritative by definition — Person is the identity anchor |
| Allocation (`project_id`, `allocation_pct`, `role_on_project`) | **Resource** (frozen) | authoritative — Resource owns project-scoped allocation |
| Functional attributes (preferred name, roles, tags, coverage, escalation) | **roster**, carried as `{value, source, last_verified}` per fact | `source` ∈ {operator-edit, agent-inference, template-default}; `last_verified` is the recency stamp |

**Conflict resolution — the precedence ladder** (applied in order when two facts disagree):

1. **Operator-edited beats roster value beats agent-inferred.** The roster `source` discriminator decides; an operator edit always wins over an agent inference. A last-write-wins rule is explicitly rejected — a stale agent inference written after an operator edit must never overwrite the operator.
2. **Tie within one source class → the most recent `last_verified` wins.**
3. **Identity collision** (a name maps to two candidate `person_id`s, or two roster entries claim one identity) → resolved by the **`person_id` deduplication anchor**: `person_id` is globally unique within the cross-project-shared tier, so the correct identity is the one whose `person_id` resolves in Person. If the collision genuinely cannot be resolved by `person_id` (two real candidates), it **escalates to the clarification queue** — the system does not auto-pick (the no-silent-default rule).
4. **Frozen-versus-roster disagreement** (e.g., roster `roles` versus `Person.primary_role`) → the view surfaces **both** with their provenance labels and does **not** overwrite the frozen Person value. The roster `roles` is the *functional* multi-role list; `Person.primary_role` is the *identity* role. They are different facts, not a conflict to collapse — composing the two is the point, absorbing one into the other is forbidden.

All identity deduplication and conflict-identity resolution key on `person_id`, the cross-entity-consistency anchor.

---

## 5. Autonomy tier — the identity-creating write is Tier 1

Maintenance actions declare their autonomy tier explicitly. The load-bearing one is the identity-creating write: it is **Tier 1 (Recommend)** — the agent drafts and recommends, the operator approves before the state change. The clarification queue *is* that Tier-1 approval gate.

| Maintenance action | Tier | Why |
|---|---|---|
| Re-derive the view indices (coverage edges, capability index) on a trigger | read-only — no tier gate | the view is read-time; re-derivation produces no durable artifact |
| Auto-invoke `generate-protection-needles.py --apply` (TE-1) | bounded-auto within the `automation_level` ceiling | regenerates the existing gitignored needle list from the existing roster, Person records and Organization records, with a backup when its bytes change; bounded to the generator's declared behavior; the run never carries `--names-read`, and names that wait for the operator's answer are reported, never answered (§3.3); descends to Tier 1 if it would act outside that scope |
| Enqueue a clarification item (TE-3 / TE-4) | observation — always allowed | queuing is not creating an identity; it is the Tier-1 draft/recommend surface, writing only to the operator-instance queue |
| Create a Person / add a roster entry / map a name to a `person_id` | **Tier 1 — operator approval required** | this is the identity-creating write; the agent never auto-creates one |

An unrecognized or ambiguous person is never silently invented; it waits in the queue for operator confirmation. **Consumption is deferred** to leg D — this spec specifies the graph and its maintenance; no consuming skill reads the view here.

---

## 6. Verification

The view contract, the trigger set, and the clarification-queue mechanics in this document are verified at authoring against the cited sources: the frozen Person and Resource field lists in `project-entity-model.md` §4 and §4 (unchanged by this spec); the `person_id` deduplication anchor and the no-silent-default unresolved-reference rule in `core/schemas/entity-field-schemas.md`; the operator-instance roster contract in `operations/templates/people-roster-template.yaml`; the single operator-instance path resolver in `core/deploy/lib-instance-path.sh`; and the protection generator in `core/deploy/generate-protection-needles.py` and its entry point `core/deploy/extract-roster-needles.sh`. No file under `core/schemas/` and no frozen field list is modified by this spec — the design composes, it does not mutate.

---

## Provenance

- People capability/coverage graph (leg C) — this spec: defines the read-time composed view, the ambient-maintenance trigger set, the clarification queue, the provenance precedence ladder, and the Tier-1 declaration; the work item is #1166.
- Functional people-roster data surface — the operator-instance roster (`people-roster.yaml`), its `{value, source, last_verified}` provenance, its `status` tombstone enum, and the `backup_coverage` / `escalates_to` / `linked_project_ids` reference fields this graph composes over; the work item is #315.
- Spike (graph-view mechanism + data-handling boundary) — established that leg C composes the frozen Person and Resource over the roster keyed on `person_id` (no parallel store), reads the operator-instance store and never materializes a committed cache, and treats ambient maintenance as Tier 1 (clarification queue, never auto-create); the work item is #1897.
- Consumption (leg D) — inherits the view contract (the three queries, the `person_id` join), registers the clarification-queue template against its actual consuming skills, and owns the clarification-queue resolution experience; the work item is #1899.
