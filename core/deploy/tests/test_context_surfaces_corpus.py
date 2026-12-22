#!/usr/bin/env python3
"""test_context_surfaces_corpus.py — asserts what the corpus says about per-organization context.

A session finds its organization's handoff, corrections and facts by following prose: the
charter, the memory contract, the operational artifact inventory, the operations protocol.
Nothing executes prose, so a surface that drifts misroutes a session without failing. Each
arm reads the tracked text and asserts one thing it must say.

An arm is a function of the tree. It returns its problems, and beside the live read it runs
the same check on planted texts, one clause changed each: a planted text that still passes
FAILs the arm, so an arm that can no longer see its own subject cannot read green.

  * session_state_contract: inventory § 11 is additive, with § 5 byte-identical to its pin;
  * session_state_read_order: § 11 resolves the served organization before its handoff is read;
  * shared_record_search: § 10's own search, run as § 10 prints it. Every hit is in its table
    or its near-miss list, so a new reader of shared records cannot join unlisted;
  * session_start_sentence: the charter and the memory contract state one read order, word for
    word, and every organization segment of it is for operations-rooted sessions only;
  * served_handoff_answers: both say what a session does with each answer, and only an unsplit
    workspace stops it;
  * organization_home_rule: the memory contract states the home once, for the same sessions;
  * operations_session_steps: the operations protocol's drift checks and session-end step use
    the served handoff;
  * platform_sessions_open_no_handoff: the platform session's own read lists name the index and
    say that it opens no organization's handoff;
  * release_records_leave_the_handoff: the release steps and the version protocol name the record
    they write, and no longer write the session handoff;
  * gap_detection_reads_the_served_handoff: the artifact staleness checks measure the served
    organization's handoff, never the index;
  * corrections_scopes_population: every tracked text that lists two corrections scopes, or a
    read order through CORRECTIONS.md, names the organization scope or is a near-miss with a
    reason, so a new surface cannot join with two;
  * corrections_scope_contract: the memory contract, the charter and the inventory give the
    scopes in the decision record's order, and say when an organization's file is in use;
  * operations_corrections_protocol: the graduation protocol covers the three scopes, and leaves
    an organization's file to the operator's own review;
  * recurrence_stays_in_its_organization: with two or more organizations the weekly roll-up reads
    one organization's projects, and proposes a recurrence to that organization's file only.

To add an arm: write a function taking a Tree, decorate it with @arm, give it planted texts.

Reads tracked text only, and runs § 10's search. Stdlib-only; Python 3.9 floor. Prints
PASS <arm> or FAIL <arm>: <diagnostic>, and exits 1 on any failure:

    python3 core/deploy/tests/test_context_surfaces_corpus.py [<repository root>]
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

INVENTORY = "core/specs/operational-artifact-inventory.md"
MEMORY = "core/disciplines/memory-architecture.md"
CHARTER = "core/CLAUDE.md.template"
OPERATIONS = "core/governance/OPERATIONS.md"
RUN_RESOLVER = "core/deploy/tools/resolve-run-organization.py"
SERVED = "core/deploy/tools/build-handoff-index.py --served"
OPS_ONLY = "operations-rooted sessions only"
BOUNDARY_RECORD = "core/ADRs/ADR-245-organization-boundary.md"
# § 5 of the inventory is frozen: a change to it goes through the change route the section
# names, and moves this pin in the same commit.
SECTION_5_SHA256 = "644d2cf122d2cee3e280aaa9d72c2e3bdc997e946b87a079a0eb4d4877ea5b75"
ARMS = []


class Tree:
    """The tracked text under one root. A missing file is that arm's failure, never a skip."""

    def __init__(self, root: Path):
        self.root = root

    def text(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")


def arm(fn):
    ARMS.append(fn)
    return fn


def section(text: str, number: int) -> str:
    """`## <number>.` up to the next `## ` heading, or '' when there is no such section."""
    m = re.search(rf"^## {number}\. .*?(?=^## |\Z)", text, re.M | re.S)
    return m.group(0) if m else ""


def line_of(text: str, lead: str) -> str:
    return next((ln for ln in text.splitlines() if ln.startswith(lead)), "")


def in_order(text: str, *tokens) -> str:
    """'' when each token occurs after the one before it, else what is wrong."""
    at = 0
    for token in tokens:
        found = text.find(token, at)
        if found < 0:
            return f"{token!r} is {'out of order' if token in text else 'missing'}"
        at = found + len(token)
    return ""


def planted(problems: list, check, live, plants: dict) -> None:
    """Each planted text must differ from the live one and must fail `check`."""
    for name, text in plants.items():
        if text == live:
            problems.append(f"planted {name!r} changed nothing: its anchor moved")
        elif not check(text):
            problems.append(f"planted {name!r} still passes")


def planted_adds(problems: list, check, live, plants: dict) -> None:
    """For a check the live text can already fail: each planted text must add a problem of its
    own. `plants` maps a name to (planted text, words the new problem holds)."""
    before = set(check(live))
    for name, (text, words) in plants.items():
        if text == live:
            problems.append(f"planted {name!r} changed nothing: its anchor moved")
        elif not any(words in p for p in set(check(text)) - before):
            problems.append(f"planted {name!r} adds no problem that names {words!r}")


@arm
def session_state_contract(tree: Tree) -> list:
    def check(text: str) -> list:
        out = []
        body = section(text, 11).split("\n", 1)[-1].lstrip()
        if not body:
            return ["there is no § 11"]
        if not re.match(r"\*\*This section is ADDITIVE — §1–§10 [^*]*unchanged", body):
            out.append("§ 11 does not open by saying that it is additive and §1–§10 are unchanged")
        got = hashlib.sha256(section(text, 5).encode("utf-8")).hexdigest()
        if got != SECTION_5_SHA256:
            out.append(f"§ 5 is not the pinned text (sha256 {got})")
        return out

    live = tree.text(INVENTORY)
    problems = check(live)
    five = section(live, 5)
    planted(problems, check, live, {
        "one byte of § 5 changed": live.replace(five, five[:-2] + "x" + five[-1], 1),
        "no § 11": live.replace(section(live, 11), "", 1),
        "no additive sentence": live.replace("**This section is ADDITIVE — §1–§10", "**§1–§10", 1),
    })
    return problems


@arm
def session_state_read_order(tree: Tree) -> list:
    index, handoff = "handoff index", "organization's handoff"

    def check(text: str) -> list:
        order = line_of(section(text, 11), "**Read order.**")
        if not order:
            return ["§ 11 has no **Read order.** line"]
        out = [in_order(order, index, RUN_RESOLVER, SERVED, handoff)]
        if CHARTER not in section(text, 11):
            out.append("§ 11 does not point at the charter for the rest of the order")
        return [p for p in out if p]

    live = tree.text(INVENTORY)
    order = line_of(section(live, 11), "**Read order.**")
    problems = check(live)
    planted(problems, check, live, {
        "the handoff read before the organization is resolved":
            live.replace(order, order.replace(RUN_RESOLVER, "", 1) + f" `{RUN_RESOLVER}`", 1),
        "no resolver": live.replace(order, order.replace(RUN_RESOLVER, "the operator"), 1),
    })
    return problems


@arm
def shared_record_search(tree: Tree) -> list:
    ten = section(tree.text(INVENTORY), 10)
    code = re.search(r"^```python\n(.*?)^```", ten, re.M | re.S)
    if not code:
        return ["§ 10 prints no python search"]
    proc = subprocess.run([sys.executable, "-c", code.group(1)], cwd=str(tree.root),
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        return [f"§ 10's search exits {proc.returncode}: {proc.stderr.strip()[-200:]}"]
    counts, *hits = proc.stdout.split("\n")
    hits = [h for h in hits if h]
    problems = []
    if not re.fullmatch(rf"[1-9]\d* {len(hits)}", counts):
        problems.append(f"§ 10's search printed {counts!r} for {len(hits)} hits")
    # The search can find a reader, and does not match every file that names skills.
    if "operations/skills/ppm-agent/SKILL.md" not in hits:
        problems.append("sensitivity: ppm-agent, a known reader, is not a hit")
    if "core/skills/registry.md" in hits:
        problems.append("specificity: core/skills/registry.md is a hit")

    def check(text: str) -> list:
        rows = [ln.split("|")[1] for ln in text.splitlines() if ln.startswith("| ")]
        rows += [ln.split(": ", 1)[0] for ln in text.splitlines() if ln.startswith("- `")]
        return [f"{h} is in neither § 10's table nor its near-miss list"
                for h in hits if not any(names(row, h) for row in rows)]

    def names(row: str, hit: str) -> bool:
        if f"`{hit}`" in row:
            return True
        # A skill's row leads with its name; its reference files are named beside it.
        m = re.match(r"[a-z]+/skills/([^/]+)/(.+)$", hit)
        return bool(m and re.match(rf"\s*{re.escape(m.group(1))}(?![\w-])", row)
                    and (m.group(2) == "SKILL.md" or f"`{m.group(2)}`" in row))

    problems += check(ten)
    tool_row = line_of(ten, "| `core/deploy/tools/resolve-run-organization.py`")
    skill_row = line_of(ten, "| ppm-agent |")
    miss = line_of(ten, "- `core/deploy/lib-instance-path.sh`")
    planted(problems, check, ten, {
        "a tool's row dropped": ten.replace(tool_row + "\n", "", 1),
        "a skill's row dropped": ten.replace(skill_row + "\n", "", 1),
        "a near-miss dropped": ten.replace(miss + "\n", "", 1),
        "a skill's reference file dropped": ten.replace("`references/rollup-mode.md`", "", 1),
    })
    return problems


def session_start(text: str, lead: str) -> str:
    """The read-order sentence after `lead`, with the charter's platform prefix removed: the
    charter names tools from the workspace folder, the memory contract from the repository."""
    line = next((ln for ln in text.splitlines() if lead in ln), "")
    m = re.search(re.escape(lead) + r"\s*(Read .*?same claim\)\.)", line)
    return m.group(1).replace("pmo-platform/", "") if m else ""


@arm
def session_start_sentence(tree: Tree) -> list:
    charter, memory = tree.text(CHARTER), tree.text(MEMORY)
    in_charter, in_memory = "**Session start:**", "The session-start read order is one sentence:"

    def check(pair: tuple) -> list:
        one, two = session_start(pair[0], in_charter), session_start(pair[1], in_memory)
        if not one or not two:
            return [f"no read-order sentence in {CHARTER if not one else MEMORY}"]
        out = [] if one == two else ["the charter and the memory contract state different orders"]
        out.append(in_order(one, "handoff index `SESSION_STATE.md`", RUN_RESOLVER, SERVED,
                            "SWAP_HANDOFF.md", "CLAUDE.md", "platform-wide", "corrections file",
                            "`organization-facts/`", "OPERATIONS.md", "PROJECT.md",
                            "`[Project]/CORRECTIONS.md`"))
        # Each step that opens an organization's own file says which sessions take it.
        steps = [s for s in one.split(" → ") if "the served organization's" in s]
        if len(steps) != 2:
            out.append(f"{len(steps)} steps read the served organization's files, not 2")
        out += [f"a step does not say {OPS_ONLY!r}: {s[:60]}" for s in steps if OPS_ONLY not in s]
        return [p for p in out if p]

    live = (charter, memory)
    problems = check(live)
    problems += [f"{t.split()[0]} does not exist" for t in (RUN_RESOLVER, SERVED)
                 if not (tree.root / t.split()[0]).is_file()]
    order = line_of(charter, in_charter)
    both = [t.replace(OPS_ONLY, "every session") for t in live]
    planted(problems, check, live, {
        "one surface drifts": (charter, memory.replace("the served organization's handoff",
                                                       "the last session's handoff", 1)),
        "read in every session": tuple(both),
        "the handoff read with no lookup": (charter.replace(order, in_charter + (
            " Read SESSION_STATE.md → SWAP_HANDOFF.md → CLAUDE.md → CORRECTIONS.md (program — "
            "platform-wide redirects) → OPERATIONS.md → relevant PROJECT.md → "
            "`[Project]/CORRECTIONS.md` (it overrides the program file on the same claim)."), 1),
            memory),
        "no facts folder": tuple(t.replace("`organization-facts/`", "facts") for t in live),
    })
    return problems


@arm
def served_handoff_answers(tree: Tree) -> list:
    """What a session does with each `--served` exit, in the charter and in the inventory's
    table. Only an unsplit workspace stops a session; nothing named is a question to ask."""
    lead = "**Served handoff:**"

    def check(pair: tuple) -> list:
        line, rows = line_of(pair[0], lead), section(pair[1], 11).splitlines()
        wanted = (SERVED, "Exit 0: read the file it prints", "Exit 30: ask which organization",
                  "Exit 5: stop", "Any other exit: read no organization's file")
        out = [f"the charter does not say {w!r}" for w in wanted if w not in line]
        if line.lower().count("stop") != 1:
            out.append("the charter stops a session on more or less than one exit")
        for code, action in (("30", "asks which one"), ("5", "stops until"),
                             ("4", "reads no organization's file")):
            row = next((r for r in rows if r.startswith(f"| {code} |")), "")
            if action not in row:
                out.append(f"the inventory's exit {code} row does not say {action!r}")
        return out

    charter, inventory = live = (tree.text(CHARTER), tree.text(INVENTORY))
    problems = check(live)
    planted(problems, check, live, {
        "every other exit stops": (charter.replace(
            "Any other exit: read no organization's file", "Any other exit: stop", 1), inventory),
        "nothing named falls back": (charter.replace(
            "Exit 30: ask which organization", "Exit 30: use the last organization", 1), inventory),
        "a missing home stops": (charter, inventory.replace(
            "| 4 | state `split`, and the served organization has no home | reads no organization's "
            "file", "| 4 | state `split`, and the served organization has no home | stops", 1)),
    })
    return problems


@arm
def organization_home_rule(tree: Tree) -> list:
    lead = "**The organization home.**"

    def check(text: str) -> list:
        rule = line_of(text, lead)
        if not rule:
            return [f"{MEMORY} has no {lead} paragraph"]
        wanted = ("`owned_paths`", "under `projects/`", "`_config/HANDOFF.md`",
                  "`_config/CORRECTIONS.md`", "`organization-facts/", "`organization_home()`",
                  "zero or one organization", OPS_ONLY)
        return [f"the home paragraph does not say {w}" for w in wanted if w not in rule]

    live = tree.text(MEMORY)
    rule = line_of(live, lead)
    problems = check(live)
    planted(problems, check, live, {
        "read in every session": live.replace(rule, rule.replace(OPS_ONLY, "every session"), 1),
        "no paragraph": live.replace(rule, "", 1),
        "no word on zero or one": live.replace(
            rule, rule.replace("zero or one organization", "any number"), 1),
    })
    return problems


@arm
def operations_session_steps(tree: Tree) -> list:
    freshness, presence = "   - **(c) Session freshness:**", "   - **(f) Governance file presence:**"
    session_end = "17. **Session State Update**"

    def check(text: str) -> list:
        out = []
        for lead, wanted in ((freshness, (SERVED, "served handoff", "handoff index")),
                             (presence, ("handoff index", "absence is not drift")),
                             (session_end, (SERVED, "served handoff", "`--apply`"))):
            line = line_of(text, lead)
            out += [f"{lead.strip(' -')} does not say {w!r}" for w in wanted if w not in line]
        return out

    live = tree.text(OPERATIONS)
    problems = check(live)
    if problems:    # the planted texts below are edits of the text these problems say is missing
        return problems
    planted(problems, check, live, {
        "session end writes the shared file": live.replace(
            line_of(live, session_end), session_end + " — update SESSION_STATE.md.", 1),
        "freshness of the shared file": live.replace(
            line_of(live, freshness), freshness + " SESSION_STATE.md `last_updated`.", 1),
        "an unwritten handoff is drift": live.replace("absence is not drift", "absence is drift", 1),
    })
    return problems


@arm
def platform_sessions_open_no_handoff(tree: Tree) -> list:
    surfaces = {
        "core/rules/operations-bridge.md": "it opens none of the handoffs the index lists",
        "core/rules/git-workflow.md": "a platform-engineering session opens none of them",
        "core/standards/hub-session-continuity.md": "none of which a platform hub opens",
    }

    def check(texts: dict) -> list:
        out = []
        for rel, words in surfaces.items():
            # From the line that lists the file to the words, with nothing else listed between.
            step = re.search(r"^(?:- |\d+\. |\| \d+ \| )[^\n]*`projects/_config/SESSION_STATE\.md`"
                             r"(?:[^\n]*\n(?!- |\d+\. |\|))*[^\n]*", texts[rel], re.M)
            if not step or words not in " ".join(step.group(0).split()):
                out.append(f"{rel}: the SESSION_STATE.md step does not say {words!r}")
        return out

    live = {rel: tree.text(rel) for rel in surfaces}
    problems = check(live)
    if not problems:
        planted(problems, check, live, {
            f"{rel} opens them": {**live, rel: re.sub(r"\bnone of\b", "each of", live[rel])}
            for rel in surfaces})
    return problems


@arm
def release_records_leave_the_handoff(tree: Tree) -> list:
    surfaces = {
        "release/skills/release-executor/SKILL.md": "A release writes no session handoff",
        "release/references/protocols/version-management-protocol.md":
            "the session handoff never holds it",
    }

    def check(texts: dict) -> list:
        out = []
        for rel, words in surfaces.items():
            if words not in texts[rel]:
                out.append(f"{rel}: does not say {words!r}")
            if "SESSION_STATE" in texts[rel]:
                out.append(f"{rel}: still names SESSION_STATE")
        return out

    live = {rel: tree.text(rel) for rel in surfaces}
    problems = check(live)
    if not problems:
        plants = {}
        for rel, words in surfaces.items():
            plants[f"{rel} is silent"] = {**live, rel: live[rel].replace(words, "", 1)}
            plants[f"{rel} writes it again"] = {**live, rel: live[rel] + "Update SESSION_STATE.md\n"}
        planted(problems, check, live, plants)
    return problems


@arm
def gap_detection_reads_the_served_handoff(tree: Tree) -> list:
    rows = ("| **Context Files** (PROJECT.md) |", "1. **Session start:**")
    served = "served organization's session handoff"
    index = "Never measure the handoff index"

    def check(text: str) -> list:
        out = [f"{row!r} does not measure the {served}" for row in rows
               if served not in line_of(text, row)]
        if index not in line_of(text, rows[1]):
            out.append(f"{rows[1]!r} does not say {index!r}")
        if "SESSION_STATE" in text:
            out.append("still measures SESSION_STATE.md")
        return out

    live = tree.text("operations/skills/ppm-agent/references/artifact-gap-detection.md")
    problems = check(live)
    if not problems:
        plants = {f"{row} measures the index": live.replace(
            line_of(live, row), line_of(live, row).replace(served, "SESSION_STATE.md"), 1)
            for row in rows}
        plants["the index is not ruled out"] = live.replace(index, "Measure the handoff index", 1)
        planted(problems, check, live, plants)
    return problems


# Which corrections scopes a text names. The organization words are tied to corrections: a text
# that names only an organization's handoff does not name its corrections.
SCOPES = {
    "platform-wide": r"projects/_config/CORRECTIONS\.md|platform-wide|program (?:file|tier)",
    "organization": r"organization-scoped\b|organization(?:'s)? (?:own )?"
                    r"(?:corrections\b|redirects?\b|scope\b|file\b|`CORRECTIONS\.md`)",
    "project": r"[\[<]Project[\]>]/CORRECTIONS\.md|project(?:-scoped| file| scope| tier)",
}
CONTEXT_FILE = r"\b(?:SESSION_STATE|SWAP_HANDOFF|CLAUDE|OPERATIONS|RELEASE_PROTOCOL|PROJECT)\.md"
# Places that must name the organization scope whether or not the search below finds them.
PINNED = {
    CHARTER: ("- **Operations-branch context set.**",),
    "core/disciplines/knowledge-architecture.md": ("| **K5** |",),
    "core/standards/instance-data-placement-standard.md": ("| S-18 |",),
    "operations/CLAUDE.md.template": ("4. `_config/CORRECTIONS.md`",),
    "operations/templates/operations-tiers/_config/README.md": ("**What does not:**",),
}
BUDGET = "core/skills/context-budget-auditor/SKILL.md"
NEAR_MISSES = {
    (BUDGET, "You are the **introspection/measurement"): "it lists what the auditor measures",
    (BUDGET, "| CLAUDE.md chain |"): "it lists what the auditor measures",
    ("release/skills/build-reviewer/references/dimension-packs/pmo-platform-dimensions.md",
     "- CLAUDE.md → RELEASE_PROTOCOL.md"):
        "it names the order of the context-file tiers, not the files a session opens",
    (INVENTORY, "| **structural-state-file → `CORRECTIONS.md`**"):
        "its arrows are the moves of a correction's lifecycle, which every scope shares",
}


def blocks(text: str) -> list:
    """Each table row, list item, heading and paragraph as one line. A line that opens with bold
    words starts a paragraph, so one paragraph's words never answer for the next one's."""
    out, current = [], []
    for line in text.splitlines() + [""]:
        if current and (not line.strip() or re.match(r"\||#|\*\*|\s*(?:[-*]|\d+\.) ", line)):
            out.append(" ".join(" ".join(current).split()))
            current = []
        if line.strip():
            current.append(line)
    return out


def block_of(text: str, lead: str) -> str:
    return next((b for b in blocks(text) if b.startswith(lead)), "")


def names_scope(block: str, scope: str) -> bool:
    return bool(re.search(SCOPES[scope], block, re.I))


@arm
def corrections_scopes_population(tree: Tree) -> list:
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=str(tree.root), check=True,
                            capture_output=True, text=True, timeout=60).stdout.split("\0")
    live = {}
    for rel in listed:
        # Outside: tests, which hold planted text, and the records of closed releases.
        if not rel or "/tests/" in rel or rel.startswith("release/releases/"):
            continue
        try:
            text = tree.text(rel)
        except UnicodeDecodeError:      # a package or an image
            continue
        if "CORRECTIONS" in text:
            live[rel] = text

    def lists_two(block: str) -> bool:
        return "CORRECTIONS" in block and sum(names_scope(block, s) for s in SCOPES) > 1

    def read_order(block: str) -> bool:
        steps = block.split("→")
        return (any("CORRECTIONS.md" in s for s in steps)
                and sum(bool(re.search(CONTEXT_FILE, s)) for s in steps) > 1)

    def check(texts: dict) -> list:
        out, seen, lists, orders = [], set(), 0, 0
        for rel, text in texts.items():
            for block in blocks(text):
                two, order = lists_two(block), read_order(block)
                lists, orders = lists + two, orders + order
                near = [k for k in NEAR_MISSES if k[0] == rel and block.startswith(k[1])]
                if two or order:
                    seen.update(near)
                    if not near and not names_scope(block, "organization"):
                        out.append(f"{rel}: no organization scope in {block[:50]!r}")
        out += [f"{rel}: no organization scope at {lead!r}"
                for rel, leads in PINNED.items() for lead in leads
                if not any(b.startswith(lead) and names_scope(b, "organization")
                           for b in blocks(texts.get(rel, "")))]
        out += [f"near-miss not found: {k}" for k in NEAR_MISSES if k not in seen]
        return out + [f"no {what} found" for n, what in ((lists, "list of scopes"),
                                                         (orders, "read order")) if not n]

    def without(rel: str, lead: str) -> tuple:
        """The live texts, with the organization words gone from each block that `lead` opens."""
        lines, inside = live[rel].split("\n"), False
        for i, line in enumerate(lines):
            inside = line.startswith(lead) or (
                inside and bool(line.strip()) and not re.match(r"\||\d+\. ", line))
            if inside:
                lines[i] = re.sub(r"organization", "other", line, flags=re.I)
        return {**live, rel: "\n".join(lines)}, rel

    new = "core/new-surface.md"
    plants = {
        "a new list of two scopes": ({**live, new: "Read `projects/_config/CORRECTIONS.md`, then "
                                                   "`[Project]/CORRECTIONS.md`."}, new),
        "a new read order": ({**live, new: "CLAUDE.md → CORRECTIONS.md → PROJECT.md"}, new),
        "only the handoff is the organization's": ({**live, new: (
            "Read the served organization's handoff, `projects/_config/CORRECTIONS.md` and "
            "`[Project]/CORRECTIONS.md`.")}, new),
        "a near-miss gone": ({**live, BUDGET: ""}, "near-miss not found"),
        "no population of lists": ({}, "no list of scopes"),
        "no population of orders": ({}, "no read order"),
    }
    leads = [(MEMORY, "| **`projects/_config/CORRECTIONS.md`**"), (CHARTER, "| 1.7 (Corrections)"),
             (CHARTER, "| Program-scoped (ops config)"), (CHARTER, "**Corrections management:**"),
             (CHARTER, "**Session start:**"), (INVENTORY, "**CORRECTIONS three-scope note.**")]
    for rel, lead in leads + [(rel, lead) for rel in PINNED for lead in PINNED[rel]]:
        plants[f"{rel} {lead!r} drops it"] = without(rel, lead)
    problems = check(live)
    planted_adds(problems, check, live, plants)
    return problems


def scope_order(tree: Tree) -> str:
    """The order the organization-boundary decision record gives the three corrections scopes."""
    m = re.search(r"corrections in three scopes \(([^)]+)\)", tree.text(BOUNDARY_RECORD))
    return m.group(1) if m else "no order in the decision record"


@arm
def corrections_scope_contract(tree: Tree) -> list:
    order, unread = scope_order(tree), "the scheduled review does not read it"
    wanted = {
        (MEMORY, "| **`projects/_config/CORRECTIONS.md`**"): (
            order, "once the home is in use", "platform-engineering sessions: the platform-wide "
            "file only", "every project of one organization but not for another"),
        (MEMORY, "**When a home is in use.**"): (
            "`core/deploy/tools/build-handoff-index.py --served` names a file in it",
            "the `CORRECTIONS.md` beside its handoff", "`--served` names "
            "`projects/_config/SESSION_STATE.md` (with zero or one organization",
            "reads no organization corrections and no organization facts"),
        (MEMORY, "Reads are governed by"): (order,),
        (CHARTER, "| 1.7 (Corrections)"): (order, "once its home is in use", OPS_ONLY),
        (CHARTER, "**Corrections management:**"): (
            order, "every project of that organization but not for another organization",
            "When unsure → the narrower file", "`build-handoff-index.py --served` names a file in "
            "that organization's home", "While `--served` names `SESSION_STATE.md`, or names no "
            "file, read and write no organization corrections", "The operator reviews an "
            "organization file", unread),
        (INVENTORY, "**CORRECTIONS three-scope note.**"): (order, "until then, and with zero or "
                                                           "one organization"),
        (INVENTORY, "Every file grows `append-correction`"): (
            "The operator reviews an organization file", unread, "the narrower file"),
    }

    def check(texts: dict) -> list:
        return [f"{rel} {lead!r} does not say {words!r}" for (rel, lead), said in wanted.items()
                for words in said if words not in block_of(texts[rel], lead)]

    live = {rel: tree.text(rel) for rel in (MEMORY, CHARTER, INVENTORY)}
    problems = check(live)

    def swap(rel: str, old: str, new: str) -> dict:
        return {**live, rel: live[rel].replace(old, new)}

    planted(problems, check, live, {
        "the organization wins over its project": swap(
            CHARTER, order, "organization > project > platform-wide"),
        "a home is in use as soon as it exists": swap(MEMORY, "names a file in it", "runs"),
        "a shared handoff still reads them": swap(
            CHARTER, "read and write no organization corrections", "read organization corrections"),
        "platform sessions read all three": swap(
            MEMORY, "platform-engineering sessions: the platform-wide file only",
            "platform-engineering sessions: all three"),
        "unsure goes to every session": swap(
            CHARTER, "When unsure → the narrower file", "When unsure → the platform-wide file"),
        "the scheduled review reads it": swap(CHARTER, unread, "the scheduled review reads it"),
    })
    return problems


@arm
def operations_corrections_protocol(tree: Tree) -> list:
    purpose, rule = "This protocol is a **thin CORRECTIONS-specific binding", "Governs **all three"
    order = scope_order(tree)

    def check(text: str) -> list:
        out = []
        for lead, wanted in ((purpose, ("organization file",)),
                             (rule, (order, "organization file", "once its home is in use",
                                     "The operator reviews an organization file",
                                     "the scheduled review does not read it"))):
            out += [f"{lead!r} does not say {w!r}" for w in wanted if w not in block_of(text, lead)]
        return out

    live = tree.text(OPERATIONS)
    problems = check(live)
    if problems:    # the planted texts below are edits of the text these problems say is missing
        return problems
    planted(problems, check, live, {
        "the scheduled review reads it": live.replace(
            "The operator reviews an organization file", "The review reads an organization file", 1),
        "another order": live.replace(order, "platform-wide > organization > project"),
        "a two-scope rule": live.replace(rule, "Governs **both", 1),
    })
    return problems


@arm
def recurrence_stays_in_its_organization(tree: Tree) -> list:
    steps = {
        "1. Enumerate each active project's":
            ("enumerate only the projects of the served organization",
             "no group ever spans two organizations"),
        "5. **Route via the intake path**": ("with two or more organizations, take step 6 instead",),
        "6. **With two or more organizations":
            ("log no graduation candidate", "an entry for that organization's corrections file",
             "this roll-up writes no corrections file"),
        "- If that file already carries": ("still emit the candidate",
                                           "add nothing to the project span"),
        "- If that organization has no home, or its file is not in use yet": ("propose nothing",),
    }
    heading = "#### Section 3.x: Cross-Project Correction Recurrence"
    failure = "### Organization-specific recurrence routed to platform graduation — OUT"

    def check(text: str) -> list:
        found = re.search(rf"^{re.escape(heading)}$.*?(?=^#+ |\Z)", text, re.M | re.S)
        detector = found.group(0) if found else ""
        out = [f"step {lead!r} does not say {w!r}" for lead, wanted in steps.items()
               for w in wanted if w not in block_of(detector, lead)]
        return out + ([] if failure in text.splitlines() else [f"no failure mode {failure!r}"])

    live = tree.text("operations/skills/weekly-status-rollup/SKILL.md")
    problems = check(live)
    if problems:    # the planted texts below are edits of the text these problems say is missing
        return problems
    planted(problems, check, live, {
        "every organization's projects": live.replace(
            "enumerate only the projects of the served organization",
            "enumerate the projects of every organization", 1),
        "the graduation path for every run": live.replace(
            " (with two or more organizations, take step 6 instead)", "", 1),
        "a graduation candidate as well": live.replace(
            "so log no graduation candidate", "and log a graduation candidate", 1),
        "a known theme dropped": live.replace("still emit the", "drop the", 1),
        "a platform-wide entry without a home": live.replace(
            "say why, and propose nothing", "say why, and propose a platform-wide entry", 1),
        "no failure mode": live.replace(failure, "### Another failure mode — OUT", 1),
    })
    return problems


def main(argv: list) -> int:
    root = Path(argv[0]).resolve() if argv else Path(__file__).resolve().parents[3]
    failed = 0
    for fn in ARMS:
        try:
            problems = fn(Tree(root))
        except Exception as exc:   # an unreadable surface is that arm's failure
            problems = [f"raised {type(exc).__name__}: {exc}"]
        failed += bool(problems)
        print(f"FAIL {fn.__name__}: " + " | ".join(problems) if problems else f"PASS {fn.__name__}")
    print(f"test_context_surfaces_corpus: {len(ARMS) - failed}/{len(ARMS)} arms pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
