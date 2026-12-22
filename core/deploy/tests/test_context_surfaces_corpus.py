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
    organization's handoff, never the index.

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
