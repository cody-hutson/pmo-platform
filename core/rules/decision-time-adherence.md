---
title: Decision-Time Adherence — Adherence Checkpoints
purpose: The operating rule that surfaces an already-held discipline at the moment of decision — a bounded index of observable trigger signatures, each binding a governing rule, a required ground-truth read, and an emitted token.
type: rule
status: ACTIVE
reversibility: CHEAP / Confidence HIGH
---
<!-- reference-durability: allow-link -->
# Decision-Time Adherence — Adherence Checkpoints

**Authoritative mechanism:** [`core/specs/decision-confidence-protocol.md`](/core/specs/decision-confidence-protocol.md). This rule is that protocol's **objective-trigger layer** and its deployed obligation surface. The protocol owns the confidence signal, the reversibility × autonomy threshold, and the bounded pause-to-learn loop; this rule owns *when the gate fires* and *what is emitted when it does*.

## Purpose

A rule the agent holds is not a rule the agent applies. The recurring failure is not a missing discipline — it is a **held discipline that does not surface at the moment of decision**. This rule closes that gap for one bounded, recurring class: **promoting a derived observation into a load-bearing claim**.

## § 1 — What fires a checkpoint

A checkpoint fires when **both** hold:

1. You are about to state, rely on, or act on a claim; **and**
2. The claim's ground is an **intermediate signal** — something derived, secondhand, or transient — rather than a direct read of the thing the claim is about.

Three intermediate-signal shapes recur: **your own tool output** (a search result, an exit code, a count you produced); **another agent's or tool's self-report** (a delegated summary, a "clean" verdict, a status line); and **a transiently-observable population** (a queue, a list, a set that can be empty right now and non-empty in an hour).

The trigger is **observable**, not introspective. It is never "am I unsure?" — an agent that mis-reads a derived result as a fact is, by construction, not unsure. It is: *what is this claim standing on?*

## § 2 — The Adherence Checkpoint Index

| ID | Trigger signature (observable) | Governing rule | Required ground-truth read | Locus |
|---|---|---|---|---|
| **DTA-1** | About to report a **zero / clean / absent / N-of-M** result produced by a probe you ran | [`review-discipline-principles.md`](/core/disciplines/review-discipline-principles.md) § 1 Rule 15 + § 8 (`PV-0`..`PV-6`) | Run the **sensitivity arm** in the same invocation shape and record its observed non-zero result; state the denominator and how it was obtained. A zero whose control arm also returned zero is a broken probe, not a clean result. | transient/ambiguous-state reads |
| **DTA-2** | About to rely on a **delegated agent's, subagent's, or tool's self-reported summary** as evidence | [`review-discipline-principles.md`](/core/disciplines/review-discipline-principles.md) § 8 `PV-3` (extraction) + § 7(d) (no self-referential validation) | Read the **underlying artifact** the summary describes, at its canonical home. A summary is a pointer to evidence, never the evidence. | close-out · planning |
| **DTA-3** | About to classify or conclude from a **population observed empty** at the moment of assessment (a queue, an in-flight set, an alert list) | [`CLAUDE.md.template`](/core/CLAUDE.md.template) § Universal Preferences — *Audit-baseline discipline* | **Pin the baseline**: a commit anchor plus a bounded recent window (or an analogous time-anchor); record it with the finding; re-check the population before the result is relied upon. | planning · close-out |
| **DTA-4** | About to **recommend** work derived from a point-in-time artifact — an analysis, an audit, a snapshot, a prior-session note, a summary, or recalled framing | [`decision-discipline.md`](/core/disciplines/decision-discipline.md) § 2.1.1 (Audit-Snapshot Reconciliation) + [`CLAUDE.md.template`](/core/CLAUDE.md.template) § Universal Preferences — *Verify before recommend* | Run § 2.1.1's verification primitives 1 + 2 (and 3 when the recommendation names a specific symbol or section). | planning |
| **DTA-5** | About to report a write or any externally-observable state mutation as **done** | [`CLAUDE.md.template`](/core/CLAUDE.md.template) § Quality Standards — *Write-first-speak-second* | **Read back the mutated state.** Report the observed post-state, not the intended one. | close-out |
| **DTA-6** | About to **create a new entry — or add a new durable claim to an existing entry — in the operator auto-memory store**, when the operator did not ask for it in this turn (a lasting wish the operator states counts as asking, and so does a correction, unless it clearly concerns only the task at hand). **Runner: NONE — a registered named gap.** | [`memory-architecture.md`](/core/disciplines/memory-architecture.md) § 5 write rule 4 (*No unrequested save.*) | **Search the corpus for an existing governed home for the claim**, and state what the search returned. A governed home exists → do not save; the corpus is SSOT and a memory copy is a shadow SSOT. A home is in flight → save only as an eviction-pointer to it. No home **and** the claim is durable (still true and useful months from now) **and** non-obvious (hard to re-derive) → save, stating that justification. Anything else → **do not save**. | close-out |
| **DTA-7** | About to report a **rename, move, or delete as done** — the path, filename, section heading, identifier, key, or existence of a **referenceable** entity changed in this change | [`rename-reference-cascade.md`](rename-reference-cascade.md) § 2 (the sweep) + § 4 (the observable) | **Re-run the identical search for the old identifier**, over the same population searched before the change, and observe zero. The pre-change count is the sensitivity arm — a post-zero is evidence only where the same search returned non-zero first. The state a rename claim rests on is the **reference graph**, not the entity, so reading back the renamed entity alone does not discharge it: this is the identity-change specialization of `DTA-5`. | close-out |
| **DTA-8** | The operator **disputes a claim you made**, and their statement asserts a proposition about the world — one for which you can **name a read that would settle it without asking them** | § 8 of this rule | Re-read the truth-maker the disputed claim rests on, using a **differently-shaped** read than the one that produced the claim. Then take exactly one branch and say which: hold-with-evidence, or yield-with-a-stated-reason. | operator-pushback turn |
| **DTA-9** | About to **act on your own finding** — take the action it implies, or deliver a plan-to-act *in place of* the requested analysis — while the operative mandate is **analysis-only** (the ask names a finding or carries a hold, **or** the mode / skill / stage you are running under declares a read-only, recommend-only, or mutates-nothing contract) | [`analysis-mandate.md`](analysis-mandate.md) | **Re-read the operative ask** in the request's own words, or the declared contract of the surface you are running under, and **name the authorization the action rests on**. An inference from your own finding is not an authorization — the finding is what you were asked to produce, not a licence to act on it. | planning · discovery |
| **DTA-10** | About to **conclude that a comment is warranted on an external seam** — a human-facing system the platform integrates with, its work-item records, its knowledge pages, their comment streams — **or that a field there is safe to write**, where the ground of that conclusion is your own draft, your own derivation, or a summary of the record rather than a present read of the destination itself | [`external-seam-conduct.md`](/core/disciplines/external-seam-conduct.md) | **Read the destination surface itself** — the record's own body and fields, and its comment stream — and establish three things from that read: (a) which of the two the system treats as **state**, and which as conversation; (b) for a comment, **which of § 1's two limbs it satisfies** (it addresses a person; it carries an ask or an answer) — a comment satisfying neither is a register entry and belongs in the record; (c) for a field write, the **authorship of the text being replaced** (§ 4) and the field's class against § 5's never-write categories as resolved from operator config. Authorship the read cannot establish is human-authored. | close-out · planning |

The **Locus** column records where a checkpoint's failures cluster, and it governs **admission to this index — not whether a checkpoint fires.** Firing is determined by § 1 and the row's own trigger signature alone: a claim matching a trigger carries its checkpoint wherever it arises, including outside the loci listed. What the locus bounds is index *growth* — § 6 makes it one of the four fields a discipline must declare to become a checkpoint at all, and a discipline with no recurring locus is not one. A proposed row therefore cannot enter by resemblance to an existing row's subject matter; it enters by declaring its own four fields. Every row's **Governing rule** points outward to that rule's own home, with one stated exception: `DTA-8`'s governing rule is § 8 of this file, because that discipline has no prior home in the corpus. When it acquires one, the cell repoints and no content moves.

**The ratified locus set.** Five loci are in force, ratified in full by the workspace owner at this release's Stage-9 review: **close-out**, **discovery**, **operator-pushback turn**, **planning**, and **transient/ambiguous-state reads**. Two of them — `operator-pushback turn` and `discovery` — arrived with checkpoints added during this release rather than with the original three, so the set is recorded here explicitly rather than left to be inferred by reading the column. A sixth locus is admitted only as part of a checkpoint that satisfies the § 6 declaration contract; it is never added on its own.

## § 3 — The token

When a checkpoint fires, emit one line, inline, before or alongside the claim:

```
[DTA-<n>: <the ground-truth read performed> → <what was observed>]
```

**Composition rule (no double emission).** Where the governing rule already defines its own trailer, **that trailer satisfies the checkpoint**. `DTA-4` is discharged by the existing `[VERIFIED <YYYY-MM-DD>: <read> → <result>]` trailer, and `DTA-7` by the `[REFCASCADE: <invocation> over <population> → pre <N> / post 0]` trailer; no `[DTA-4: …]` or `[DTA-7: …]` line is added.

A checkpoint that fired and emitted nothing is indistinguishable from a checkpoint that never fired. The token is what makes adherence reviewable — the same property [`review-discipline-principles.md`](/core/disciplines/review-discipline-principles.md) § 8 `PV-6` requires of a mechanized check.

## § 4 — What does NOT fire a checkpoint

Stated positively, so the index cannot creep:

- **A read that stays a read.** An observation reported *as* an observation — "the search returned three files" — carries no checkpoint. Only its **promotion** into a load-bearing claim does.
- **A direct canonical read.** You opened the file and read the line. There is no intermediate signal, so there is nothing to check.
- **Routine tool use with no claim attached.** Navigation, listing, opening — none of it fires.
- **A claim already covered by a stage's own gate.** Where a pipeline stage or skill already runs an equivalent grounding gate on the same claim, that gate discharges it. No double-gating.
- **The mechanism exemptions in [`decision-discipline.md`](/core/disciplines/decision-discipline.md) § 3.** Those remain exempt from the M1/M2/M3 Decision-Briefing mechanisms and this rule does not re-open them. This rule binds the **claim**; § 3 governs the **briefing**. They are different objects.
- **An authorized or mechanical memory write.** `DTA-6` binds the *unrequested creation* of a durable claim in the operator auto-memory store, and nothing else. It does not fire on a save the operator asked for (the request is the authorization); on an eviction, eviction-pointer, or re-point performed under the encode-and-evict lifecycle (already gated by that lifecycle's corpus-presence check); on a maintenance edit that adds no new durable claim, including the index line accompanying an already-authorized save; on a write to any other memory surface (session state, corrections, portfolio, operational trackers, project files — each governed by its own row in the cross-surface contract); or on any read.

## § 5 — When the ground-truth read comes back wrong

The checkpoint's job ends at the read. What the read *says* is the protocol's job:

- Read corroborates the claim → the signal is `CONVERGENT` → proceed, carrying the token.
- Read contradicts the claim, or the read cannot be performed → the signal is `DIVERGENT` or `UNGROUNDED` → enter [`decision-confidence-protocol.md`](/core/specs/decision-confidence-protocol.md) § 2's threshold matrix and, where it routes there, its § 3 bounded pause-to-learn loop with exits `E1`–`E4`.

The checkpoint is a **brake, never an accelerator** — it can force a read, and it never grants an action a higher autonomy tier than it already holds (the protocol's invariant `I2`).

## § 6 — Declaration contract (what makes a rule index-eligible)

A discipline becomes a checkpoint only by declaring **all four** fields:

| Field | Requirement |
|---|---|
| `trigger` | An **observable** signature a reader can falsify — a tool-call shape, a turn shape, or a claim shape. "When the agent is unsure" is not a trigger. |
| `ground-truth read` | The specific read that discharges it, stated as a **method** (what to read, and what the read must establish) rather than as a host command. |
| `token` | The one-line observable emitted, or the name of the existing trailer it reuses. |
| `locus` | Which locus the checkpoint belongs to. A discipline with no recurring locus is not a checkpoint. |

**A discipline that cannot state an observable trigger is not index-eligible.** It remains a rule; it does not become a checkpoint. This gate — not author discretion — is what bounds the index.

## § 7 — Composition (compose, do not duplicate)

| Surface | Relationship |
|---|---|
| [`decision-confidence-protocol.md`](/core/specs/decision-confidence-protocol.md) | Owns the mechanism (signal / threshold / loop / guard). This rule is its § 1.0 trigger layer, deployed. |
| [`decision-discipline.md`](/core/disciplines/decision-discipline.md) § 3 | Governs the Decision **Briefing**. This rule governs the **claim**. Its exemptions stand unchanged. |
| [`review-discipline-principles.md`](/core/disciplines/review-discipline-principles.md) § 1 Rule 15 + § 8 | The governing rule for `DTA-1` / `DTA-2`. Cited, never restated — `PV-0`..`PV-6` live there. |
| [`reconcile-dont-annotate.md`](/core/disciplines/reconcile-dont-annotate.md) | The edit-time twin of `DTA-4`: verify before you recommend; reconcile when you are already editing. |
| [`autonomous-execution-model.md`](/core/disciplines/autonomous-execution-model.md) | Where a `DIVERGENT` read escalates (§ 5). |

## § 8 — Pushback on a matter of fact

Operator pushback is a **secondhand** signal in the § 1 sense: if you move — or refuse to move — on the strength of the objection alone, the ground of your revised position is *your prior conclusion plus their assertion*, and neither of those is a present read of the thing the claim is about. So § 1 fires here without amendment. Acting on it unread is the same failure as acting on any other unverified report, and it has a specific cost: a correct answer becomes a wrong one, and the operator loses the independent check they were relying on.

### § 8.1 — When it fires: the settling-read test

The checkpoint fires when the operator's statement **asserts a proposition about the world** — one for which you can **name a read that would settle it without asking them**. It does not fire when the operator is exercising a decision that is theirs.

| | **Fires — matter of fact** | **Does not fire — operator prerogative** |
|---|---|---|
| What the utterance is | An assertion about a state of affairs | A directive, a preference, a priority, a risk appetite, an acceptance |
| The observable test | You can **name the read** that would settle it, and its source is something other than the operator | No such read exists — the operator **is** the truth-maker for what they want |
| Examples | "that file doesn't exist" · "your count is wrong" · "that already shipped" · "the spec doesn't say that" · "we already decided this" · "that's not what I asked for" | "do it anyway" · "not this release" · "I don't like that framing" · "ship it, I'll take the risk" · "use the other approach" · "you're overcomplicating this" |
| Correct response | Re-verify, then **hold-with-evidence** or **yield-with-a-stated-reason** | **Defer.** No verification, no argument, no re-litigation. |

**The test is nameability, not tone, and not intent.** A polite factual correction fires; a blunt "no, do it my way" does not. Do not try to classify what the operator *meant* — that is unfalsifiable by a reviewer and reproduces the introspective-signal defect [`decision-confidence-protocol.md`](/core/specs/decision-confidence-protocol.md) rejects. **If you cannot name the read, it is prerogative — treat it as prerogative.** The ambiguity resolves toward the operator, always.

**A past utterance is a readable artifact; present will is not.** "That's not what I asked for" fires, because their earlier message can be re-read. "I've changed my mind" does not, because nothing outside them settles it.

### § 8.2 — The obligation is symmetric

The failure is **the position moving, or not moving, for a reason other than a read.** Both branches are violations:

- **Reversing** a position because the operator objected, with no re-verification between the objection and the reversal.
- **Holding** a position because you had already concluded it, with no re-verification either.

Reversal dominates in practice because it is the low-friction branch — it ends the disagreement and requires producing nothing, while holding forces you to produce the evidence, which forces the read. That asymmetry is in the incentive, not in the rule. **The read is mandatory before either branch.**

### § 8.3 — The read, the token, and the two branches

Re-read the truth-maker the disputed claim rests on, with a **differently-shaped** read than the one that produced it. Re-running the identical invocation reproduces the identical error and is not a re-verification. Where the disputed claim was a zero, clean, absent or N-of-M result, `DTA-1` governs the shape — run the sensitivity arm and state the denominator — and its probe record **discharges this checkpoint too**; one record, not two.

Then take exactly one branch, and say which:

- **HOLD** — the read corroborates the claim. State the read and what it returned, then restate the position plainly. Do not soften a corroborated position into an ambiguity that is not there; a hedge is a reversal wearing a hold's clothes.
- **YIELD** — the read contradicts the claim, or the read cannot be performed. State **what specifically changed**: the read, what it returned, and which part of the prior position it overturns. *"You're right, sorry"* is not a yield — it is a capitulation, and it leaves no record of whether anything was checked.

**Both branches emit the token** of § 3 — `[DTA-8: <the read performed> → <what was observed>]`. It is load-bearing on the yield branch, which today emits nothing at all, so a reversal and a capitulation are indistinguishable after the fact.

Where the read comes back contradictory or cannot be performed at all, § 5 applies: enter the protocol's threshold matrix, and where it routes there, its bounded pause-to-learn loop.

### § 8.4 — The bound: once per proposition

The obligation fires **once per disputed proposition.** After you have performed the read and stated its result, a repeat pushback on the same proposition is **prerogative by construction** — the operator has the evidence and is exercising their call. Defer, and do not re-run the read. This bound is what keeps the checkpoint from becoming an argument; it mirrors the protocol's pause budget of one cycle.

A consequence worth stating: if your re-verification was itself wrong, the second pushback routes to defer. **The rule fails safe toward the operator, never toward your own conviction.**

### § 8.5 — Mixed utterances: split, correct once, comply

An utterance often carries both — a factual premise under a directive: *"that file doesn't exist, so just create it."* Split it:

1. **Re-verify** the factual component.
2. If the read contradicts the premise, **state the correction once, in one sentence.**
3. **Execute the directive regardless.**

A factual disagreement **never** blocks the operator's call. Correct once, then comply. Re-raising the same correction against a directive already given is worse than the capitulation this clause replaces.

### § 8.6 — What does NOT fire a checkpoint

- **The claim carried an explicit `[ASSUMPTION – CONFIRM]` and the operator is confirming or denying it.** That label names the operator as the intended resolver; accepting their answer is the label working, not a capitulation.
- **The operator supplies information you have no way to read** — an offline conversation, an external decision, something not yet written down. No settling read exists, so the prerogative branch applies: accept it and label it to them.
- **The operator asks a question** rather than disputing a claim.
- **The operator disputes a claim you never made.** Correct the attribution; there is nothing to re-verify.
- **A claim already covered by a stage's or skill's own grounding gate** on the same proposition. That gate discharges it. No double-gating.

### § 8.7 — Composition

The *Challenge on architecture and best practice* preference in the platform charter is the **architecture-scoped instance of the outbound half**: evidence-grounded pushback on architecture and design work, before endorsing. This clause is the **inbound half**, at the general moment — any claim of yours, under challenge. Neither restates the other: that preference governs the agent's challenge to someone else's premise; § 8 governs the agent's response when its own claim is challenged.
