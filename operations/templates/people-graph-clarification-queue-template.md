---
artifact_type: template
template_family: People-Graph Clarification Queue
domain: project
canonical_path: operations/templates/people-graph-clarification-queue-template.md
owner: [OPERATOR_NAME]
review_status: DRAFT
created: 2026-06-25
updated: 2026-12-31
generated_by: release-pipeline v4.06
reviewer: N/A
canon: PMBOK 7 §Stakeholder Performance Domain
canon_compat: none
version: "v7.10"
supersedes: N/A
superseded_by: N/A
---
<!-- The YAML block above is this TEMPLATE FILE's provenance header (core/standards/template-protocol.md §4.1). Do NOT copy it into a filled operator-instance queue — an instance starts at the H1 below. -->
<!-- canon_compat evidence (template-protocol.md §6 P5 path c-i): domain:project AND no Anthropic plugin counterpart for the People-Graph Clarification Queue family (template-taxonomy.md §3.1 carries no plugin cross-ref; the family takes no §6 row per §2.1 F4). `none` is the ANTICIPATED resolution at DRAFT — authoritative only at an APPROVED transition. -->

# People-Graph Clarification Queue — de-identified template (CUSTOMIZABLE-PUBLIC, tracked)

> This is the SHIPPED TEMPLATE. The FILLED queue is OPERATOR-INSTANCE and is
> NEVER committed. It lives OUT OF THE REPOSITORY TREE at
> `$(pmo_instance_path)/people-graph-clarification-queue.md`
> (resolved via `core/deploy/lib-instance-path.sh`; default
> `~/Claude/pmo-instance/`), a sibling of the repository — out-of-tree
> placement is the PRIMARY protection, because the queue holds UNRESOLVED REAL
> NAMES awaiting operator confirmation. Only this de-identified template ships.
>
> Fill the placeholders (`[CANDIDATE_NAME]`, `person-id-001`, `[SOURCE_ARTIFACT]`,
> `[PROJECT_ID]`, `[YYYY-MM-DD]`) only in your operator-instance copy — never in
> this committed template.

## Reading contract

This queue holds **unresolved person identities awaiting operator confirmation**. It is
a FUNCTIONAL coordination artifact, not an HR system. An item is a *candidate*, not a
created identity: nothing in this queue is in the capability/coverage graph until the
operator confirms it. A missing value is `unknown` — represent it as `unknown`, never
guess. Do not infer or write any field outside the schema below. The agent enqueues and
recommends; the operator confirms or rejects (Tier 1). Resolution is operator-gated —
the maintenance path never creates a Person, adds a roster entry, or guesses a
`person_id` on its own.

## Queue items

One row per unresolved identity. `status` moves `pending` → (operator) `confirmed` /
`rejected`. At two or more organizations a confirmed `add-as-new` passes through
`unassigned`, between `pending` and `confirmed`, until its Person is keyed (§ Keying at two
or more organizations).

With one organization, step 4 of that section still applies: its last paragraph says when.

| candidate_name | source_event | disambiguation | proposed_disposition | status | raised |
|---|---|---|---|---|---|
| [CANDIDATE_NAME] | TE-3 (transcript: [SOURCE_ARTIFACT]) | possible match: person-id-001 — confirm or reject | map-to-existing person-id-001 (RECOMMENDED) | pending | [YYYY-MM-DD] |
| [CANDIDATE_NAME] | TE-4 (owner field on [PROJECT_ID] did not resolve) | no candidate match found | add-as-new Person + roster entry (RECOMMENDED) | pending | [YYYY-MM-DD] |

### Field semantics

| Field | Meaning |
|---|---|
| `candidate_name` | the unresolved name or spelling as observed |
| `source_event` | which trigger event surfaced it (`TE-1`..`TE-4`) plus the source artifact (transcript / owner field / roster edit) |
| `disambiguation` | candidate `person_id` match(es) the resolver found, if any — for confirm-or-reject; `no candidate match found` when none |
| `proposed_disposition` | the agent's RECOMMENDED resolution — `map-to-existing <person-id>` / `add-as-new` / `mark-external` — a recommendation, **not** an action. At two or more organizations, `add-as-new <organization_id>` names the organization the new Person belongs to |
| `status` | `pending` \| `confirmed` \| `rejected`; at two or more organizations also `unassigned`: confirmed and saved, but not yet keyed to an organization. A row set back to `add-as-new` because its match was rejected stays `pending` |
| `raised` | the date the item was enqueued (`YYYY-MM-DD`) |

## Keying at two or more organizations

With two or more Organization records, a confirmed `add-as-new` creates one Person record per organization the person works in, each with its own `person_id`, never linked to the others. No agent creates the record, writes its owner key or adds its roster entry. The agent drafts the page. An id is unique across all organizations, so first check whether the folder already holds a file of that name, by name only and without opening it. If it does, ask the per-path resolver who owns it, from the platform checkout and still without opening it: `python3 core/deploy/tools/resolve-path-organization.py <absolute path of that file> --root <projects folder> --workspace-root <workspace root> --json`. Act on the answer:

| The answer | What to do |
|---|---|
| Exit 0, and `organization_id` is the one `add-as-new` names | Draft nothing: propose `map-to-existing <person_id>` for the operator to confirm. If they reject it, set the row back to `add-as-new <organization_id>`, choose another id, check that one the same way, and say so. |
| Exit 11: the page is unassigned | Draft nothing: it may be an earlier draft that still waits for its key. Tell the operator that a page of that name waits for its key, with steps 2 to 4 for it, and that if it is someone else, another organization's draft included, they should say so and get a draft under another id. |
| Exit 0, and `organization_id` is another organization | Choose another id, check that one the same way, and say so. Never say which organization owns the page. |
| Any other answer, or the resolver cannot run | Draft nothing, and say what could not be established. |

The draft goes to the operator with four steps:

1. Save the drafted page as `_pmo/people/<person_id>.md`, leaving the template's empty `owner_org_id:` line empty. If a file of that name is already there, stop: do not save over it. If it is for the same person in this organization, keep it and drop the draft; if not, ask for a draft under another id. The row's status reads `unassigned`: the Person is held, excluded from every organization's output, and reported here.
2. Key it through the migration harness, from the platform checkout:
   `python3 core/deploy/tools/migration-harness.py --root <projects folder> --set-key <organization_id> _pmo/people/<person_id>.md`
   then, after reading the preview, the same command with `--apply --plan <digest>` using the `plan digest:` it printed.
3. Add the person's entry to the people roster under the same `person_id`, with the `preferred_name` and `name_spelling` the person goes by in this organization. A roster entry that already carries this `person_id` needs no second entry. The generator also reads the name and aliases on the Person record, so the name is protected even without a roster entry.
4. Regenerate the protection list from the platform checkout: `python3 core/deploy/generate-protection-needles.py`, and check that its preview prints no `UNASSIGNED person_id=<person_id>` row; then `python3 core/deploy/generate-protection-needles.py --apply`; then `python3 core/deploy/generate-protection-needles.py --check`, which must exit 0. If `--apply` stops with names that wait for your answer, settle each row it prints as `docs/organizations.md` § People on the roster says. The queue row's status then reads `confirmed`.

All four steps are the operator's. `map-to-existing` names only a Person of the same organization. A match in another organization is `add-as-new` for this one.

With one organization, only step 4 applies: run it after you add a Person page, or change a name, an alias or an owner key on one. With no organization, nothing here applies.
