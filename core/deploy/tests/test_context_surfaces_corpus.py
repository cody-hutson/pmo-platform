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
  * skills_ask_whose_project: every skill folder, listed from the tree, either opens a project's
    files, has a row in § 10 and says in its fixed place, word for word, that it asks whose
    project it is first, or has a reason in § 10 why it opens none;
  * session_start_sentence: the charter and the memory contract state one read order, word for
    word, and every organization segment of it is for operations-rooted sessions only;
  * served_handoff_answers: both say what a session does with each answer, only an unsplit
    workspace stops it, and a session without the tool can tell the index from a handoff;
  * handoff_index_never_hand_edited: the index has one writer, the tool, and the charter names
    the command to run in place of an edit;
  * organization_home_rule: the memory contract states the home once, for the same sessions, and
    each text that says where a home is points there or keeps the clause on an older record;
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
  * operations_say_who_reads_and_what_is_a_home: the protocol says that the memory contract names
    the sessions that read each corrections file, not that every session does, and the portfolio
    check does not count a folder kept for an organization's home as a project;
  * recurrence_stays_in_its_organization: with two or more organizations the weekly roll-up reads
    one organization's projects, proposes a recurrence to that organization's file only, and
    reports it to the operator, never in the document;
  * ka_placement_organization_home: the placement table homes the K2 values and the K3 organization
    facts in the organization's home, and only operator identity in the charter;
  * template_workspace_owner_identity_only: the charter's workspace-owner section is the operator's
    identity line and nothing else;
  * organization_facts_leave_memory: the memory contract homes an organization's facts in its facts
    folder, which no agent writes, and keeps the memory store for K5;
  * organization_fact_home_restatements: every other text that says where K2 and K3 values live names
    the organization's home, and none still calls them charter parameters;
  * memory_note_authority: the lifecycle matrix, the placement register and the guide state what the
    harness's memory-note step does, and that the operator runs it;
  * operator_config_tracker_blocks_keyed: every example tracker in the operator config template
    carries an organization key;
  * operator_config_served_rule_stated: the template and the configuration reference say that with
    two or more organizations every tracker carries the key, and what the served read does without it;
  * operator_config_ships_no_live_trackers: the template ships no tracker section that is not a
    comment, so a fresh install has none;
  * tracker_key_step_stated: the reference, the guide, the placement register, the tools list and the
    Check 85 remedy agree on the harness step that adds the key, and name only flags it takes;
  * run_scope_sentences: a stop the operator can repair names a section the guide has, no run opens
    the composed page of a portfolio it does not serve, and § 10 says what its search leaves out.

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
REGISTER = "core/standards/instance-data-placement-standard.md"
GUIDE = "docs/organizations.md"
RUN_RESOLVER = "core/deploy/tools/resolve-run-organization.py"
INDEX_TOOL = "core/deploy/tools/build-handoff-index.py"
SERVED = f"{INDEX_TOOL} --served"
OPS_ONLY = "operations-rooted sessions only"
BOUNDARY_RECORD = "core/ADRs/ADR-245-organization-boundary.md"
ONE_RECORD = "`projects/_config/` holds at most one Organization record"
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


# What each skill that opens a project's files says, in its group's fixed words. The skills are
# listed by name: a search cannot tell one that opens a `PROJECT.md` from one that names it.
SERVES = "### Which organization this run serves"
OWN_SECTION = ("artifact-generator", "artifact-lint", "generated-cleanup", "change-management",
               "pmo-process-designer", "pmo-technical-analyst", "intake-desk", "eval-writer")
ONE_SENTENCE = ("pmo-business-analyst", "pmo-knowledge-manager", "pmo-ocm-lead",
                "pmo-portfolio-manager", "pmo-product-owner", "pmo-program-coordinator",
                "pmo-program-manager", "pmo-project-manager", "pmo-release-train-engineer",
                "pmo-scrum-master", "pmo-technical-program-manager", "pmo-tier-1-support",
                "pmo-tier-2-support", "pmo-qa-auditor")
WIDER_SECTION = ("ppm-agent", "comms-writer", "daily-status", "delivery-engine", "health-check",
                 "project-initiator", "tracker-manager")
SKILLS_THAT_READ = (*OWN_SECTION, *ONE_SENTENCE, *WIDER_SECTION,
                    "file-router", "weekly-status-rollup")
SECTION_TEXT = (
    "Before this skill opens, writes, moves or deletes any file of a project, it asks whose "
    "project it is. It finds the project's folder by name or by a listing, not by opening a "
    "file in it. It finds the resolver under `PMO_SRC_ROOT`, else the checkout it sits in, "
    "else `<workspace-root>/pmo-platform`, and runs from there `python3 "
    "core/deploy/tools/resolve-run-organization.py --root <projects folder> --project "
    "<absolute project folder>`. It adds `--org <organization_id>` only when the request "
    "gives an `organization_id` or the exact name of an Organization record, never for a "
    "client, vendor or other company it mentions. On exit 0 or 10 it goes on. On any other "
    "exit it leaves that project as it is and tells the operator the class and the reason; a "
    "scheduled run gives no output and says so in its run summary. When none of the three "
    "places holds the resolver, or it can't be started, it counts the Organization records, "
    "misspelt ones included: with at most one it goes on; with more, or when it can't count "
    "them, it stops and hands the operator the command. A caller that has already asked "
    "passes its answer on; a skill that is handed none asks itself. With zero or one "
    'organization the output is unchanged. The full rule is "A run on a project" in '
    "`core/standards/portfolio-writeback-contract.md` § 8.6.")
SENTENCE = (
    "**Whose project it is.** Before you open, write, move or delete any file of a project, "
    "run `python3 core/deploy/tools/resolve-run-organization.py --root <projects folder> "
    "--project <absolute project folder>` from the platform checkout (`PMO_SRC_ROOT`, else "
    "the checkout this skill sits in, else `<workspace-root>/pmo-platform`). Add `--org "
    "<organization_id>` only when the request gives an `organization_id` or the exact name of an "
    "Organization record, never for a client, vendor or other company it mentions. On exit 0 or "
    "10, go on. On any other exit, leave that project's files alone and say why. If none of the "
    "three holds the script, or it can't be started, count the Organization records in the "
    "projects folder's `_config/`, misspelt ones included: with at most one, go on; with "
    'more, or when you can\'t count them, stop and say so. The full rule is "A run on a '
    'project" in `core/standards/portfolio-writeback-contract.md` § 8.6.')
# What the seven sections said, and what they say in its place.
WIDER = (
    ("This skill reads shared records —",
     "This skill opens, writes and moves a project's files, and reads shared records —"),
    ("Before its first such read, a run settles the one organization it serves by the per-run rule",
     "Before the first of these, a run settles the one organization it serves by the per-run rule"),
    ("stop before the first shared-record read and hand the operator",
     "stop before it touches a project's file or reads a shared record, and hand the operator"),
    ("Any other exit stops the run before its first shared-record read",
     "Any other exit stops the run before it touches a project's file or reads a shared record"),
    ("**One resolver call per run.**",
     "**One resolver call per run, and one for each project it did not name.** Before the run "
     "touches a file of a project the first call did not name, it asks for that one too, by "
     '"A run on a project" in the same § 8.6, with the served organization as `--org`, and '
     "leaves out that project alone unless the answer is 0 or 10; step 3 is about the first "
     "call."),
    ("use them and resolve nothing.",
     "use them for shared records, and for a project only when the caller says that answer was "
     "about it; ask by step 1 for every other project."),
)
POINTER = (
    "Before any file of a project is opened, written, moved or deleted, do § Which "
    "organization this run serves.")
LAYER_2 = (
    "Match content against the `PROJECT.md` files of the active projects this run may open. "
    "With zero or one organization that is every active project. With two or more, the run "
    'asks for each project first, by "A run on a project" in '
    "`core/standards/portfolio-writeback-contract.md` § 8.6, reads only those that answer 0 "
    "or 10, and says how many it left out.")
# What file-router's section says of an item without a clear match while Layer 2 left a project out.
HELD = (
    "An item that no project matches with at least medium confidence is held too when Layer 2 "
    "left one out, because it may belong to that project; its reason is `no match` and the "
    "number left out.")
NO_DESTINATION = (
    "Layer 2 still asks for each project there, and an item step 6 would hold gets no "
    "destination.")
WHOSE_PROJECTS = (
    "**Whose projects.** Before any run of this skill opens the served portfolio's composed "
    "file or a file of any project, be it a member, a listed or tracked one, or a `PROJECT.md` "
    "read for its `portfolio_id` alone, it asks for each of those projects first, by "
    '"A run on a project" in `core/standards/portfolio-writeback-contract.md` § 8.6. It leaves '
    "out every one that does not answer 0 or 10, says how many, and never reports one of them "
    "as missing, not assessed or dormant. When none answers, it stops, opens nothing, the "
    "composed file included, and says why.")
ROLLUP_POINTER = (
    "Before any file of a project is opened, written, moved or deleted, do **Whose projects** "
    "in § Inputs.")


def words(text: str) -> str:
    """The text on one line, so that a wrapped paragraph compares word for word."""
    return " ".join(text.split())


def part(text: str, head: str) -> str:
    """What stands under the heading `head`, up to the next heading of its level or above, or ''
    unless there is exactly one. A commented-out text does not stand there."""
    found = re.findall(rf"^{re.escape(head)}\n(.*?)(?=^#{{1,{head.index(' ')}}} |\Z)",
                       re.sub(r"<!--.*?-->", "", text, flags=re.S), re.M | re.S)
    return found[0] if len(found) == 1 else ""


def does_not_ask(name: str, text: str) -> str:
    """'' when the skill `name` says in the right place, word for word, that it asks whose
    project it is before it opens a file of it, else what is wrong."""
    role, serves = part(text, "## Role"), words(part(text, SERVES))
    if name in OWN_SECTION:
        if words(role).endswith(SECTION_TEXT) and words(part(role, SERVES)) == SECTION_TEXT:
            return ""
        return f"its ## Role does not end with the section {SERVES[4:]!r}"
    if name in ONE_SENTENCE:
        ends = any(words(p).endswith(SENTENCE) for p in role.split("\n\n"))
        return "" if ends else "no paragraph of its ## Role ends with 'Whose project it is'"
    rollup = name == "weekly-status-rollup"
    pointer = ROLLUP_POINTER if rollup else POINTER
    out = [] if pointer in words(role) else ["its ## Role has no pointer"]
    if rollup and not words(part(text, "## Inputs")).startswith(WHOSE_PROJECTS):
        out.append("its ## Inputs does not open with 'Whose projects'")
    layer = words(part(text, "### Layer 2: Project Identification"))
    if name == "file-router" and not layer.startswith(LAYER_2):
        out.append("its Layer 2 does not open with the projects this run may open")
    if not rollup and not serves:
        out.append(f"it has no section {SERVES[4:]!r}")
    if name == "file-router":
        out += [f"its section does not say {said[:40]!r}"
                for said in (HELD, NO_DESTINATION) if said not in serves]
    if name in WIDER_SECTION:
        out += [f"its section still says {then[:40]!r}" if then in serves else
                f"its section does not say {now[:40]!r}"
                for then, now in WIDER if then in serves or now not in serves]
    return ", ".join(out)


@arm
def skills_ask_whose_project(tree: Tree) -> list:
    """Every skill folder, listed from the tree: a skill that opens a project's files asks first
    whose project it is, and has a row in § 10; any other has its reason there."""
    folders = [p.parent.relative_to(tree.root).as_posix()
               for p in tree.root.glob("*/skills/*/SKILL.md")]
    skills = {f: tree.text(f"{f}/SKILL.md") for f in folders if not f.startswith(".")}

    def check(state: tuple) -> list:
        folders, ten = state
        lead = "**Skills that read none.**"
        reasons = {name for name in re.findall(r"^- ([a-z0-9-]+): \S+ \S+ .+$",
                                               ten.partition(lead)[2], re.M)}
        rows = set(re.findall(r"^\| ([a-z0-9-]+)(?= \|| \(and its )", ten, re.M))
        out, names = [], {folder.split("/")[-1] for folder in folders}
        for folder, text in sorted(folders.items()):
            name = folder.split("/")[-1]
            if name in SKILLS_THAT_READ:
                wrong = [does_not_ask(name, text), "" if name in rows else "§ 10 has no row for it",
                         "§ 10 gives a reason not to ask, and it reads" * (name in reasons)]
                out += [f"{name}: {w}" for w in wrong if w]
            elif name not in reasons:
                out.append(f"{name}: neither a skill that asks nor given a reason in § 10")
            elif name in rows:
                out.append(f"{name}: § 10 has a row and a reason for it")
        return out + [f"{name}: there is no such skill folder"
                      for name in sorted({*SKILLS_THAT_READ, *reasons} - names)]

    # One right text for each group, made here, so that the faults are judged before any skill is
    # edited and after all of them are. A fault takes one fixed text out of its place.
    def skill(role: str, inputs: str = "", rest: str = "") -> str:
        return (f"## Role\n\nYou work.{role}\n\n## Inputs\n\n{inputs}Read it.\n\n"
                f"## Modes\n\n{rest}### Next\n\nEnd.\n")

    pieces = [now for _, now in WIDER]
    whole = f"{SERVES}\n\n{SECTION_TEXT}"
    right = {
        OWN_SECTION[0]: (skill(f"\n\n{whole}"), [whole, SECTION_TEXT]),
        ONE_SENTENCE[0]: (skill(f" {SENTENCE}"), [SENTENCE]),
        WIDER_SECTION[0]: (skill(f" {POINTER}", rest=f"{SERVES}\n\n{'. '.join(pieces)}.\n\n"),
                           [POINTER, *pieces]),
        "file-router": (skill(f" {POINTER}", rest="### Layer 2: Project Identification\n\n"
                                                  f"{LAYER_2} Look.\n\n{SERVES}\n\nAsk. {HELD} "
                                                  f"{NO_DESTINATION}\n\n"),
                        [POINTER, LAYER_2, SERVES, HELD, NO_DESTINATION]),
        "weekly-status-rollup": (skill(f" {ROLLUP_POINTER}", f"{WHOSE_PROJECTS}\n\n"),
                                 [ROLLUP_POINTER, WHOSE_PROJECTS]),
    }
    problems = []
    for name, (text, fixed) in right.items():
        for shape in (text, text.replace(" any ", "\nany ").replace(" one ", "\none ")):
            if does_not_ask(name, shape):
                problems.append(f"the right text of {name} is refused: {does_not_ask(name, shape)}")
        for piece in fixed:
            parts = piece.split(" ")
            shorter = " ".join(parts[:len(parts) // 2] + parts[len(parts) // 2 + 1:])
            for fault, bad in (("a word left out", text.replace(piece, shorter, 1)),
                               ("moved to the end", text.replace(piece, "", 1) + f"\n{piece}\n"),
                               ("commented out", text.replace(piece, f"<!-- {piece} -->", 1))):
                if bad == text or not does_not_ask(name, bad):
                    problems.append(f"planted {fault!r}, {piece[:40]!r}, still passes for {name}")
    name = WIDER_SECTION[0]
    for then, now in WIDER:
        if not does_not_ask(name, right[name][0].replace(now, f"{now}. {then}", 1)):
            problems.append(f"planted old wording {then[:40]!r} still passes")
    for said in (HELD, NO_DESTINATION):
        wrong = does_not_ask("file-router", right["file-router"][0].replace(said, "", 1))
        if wrong != f"its section does not say {said[:40]!r}":
            problems.append(f"planted without {said[:40]!r}, file-router answers {wrong!r}")

    ten = section(tree.text(INVENTORY), 10)
    live = (skills, ten)
    row, reason = line_of(ten, "| artifact-lint |") + "\n", line_of(ten, "- adr-helper: ") + "\n"
    problems += check(live)
    planted_adds(problems, check, live, {
        "a new skill": (
            ({**skills, "core/skills/new-skill": "## Role\n"}, ten), "new-skill: neither"),
        "a skill's folder gone": (
            ({k: v for k, v in skills.items() if not k.endswith("/artifact-lint")}, ten),
            "artifact-lint: there is no such"),
        "a row dropped": ((skills, ten.replace(row, "", 1)), "artifact-lint: § 10 has no row"),
        "a reason dropped": ((skills, ten.replace(reason, "", 1)), "adr-helper: neither"),
        "a reason that says nothing": (
            (skills, ten.replace(reason, "- adr-helper: none\n", 1)), "adr-helper: neither"),
        "a reason for a skill that reads": (
            (skills, ten.replace(reason, f"{reason}- artifact-lint: it reads no file.\n", 1)),
            "artifact-lint: § 10 gives a reason"),
        "a row beside a reason": (
            (skills, ten.replace(row, f"{row}| adr-helper | x |\n", 1)),
            "adr-helper: § 10 has a row"),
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
    table. Only an unsplit workspace stops a session; nothing named is a question to ask. Where
    the tool cannot run, the file is taken for the handoff only after the Organization records
    are counted and its first line is read: an index says so there, in the tool's own words.
    Exit 31 is the one answer that closes a project's own files too: the charter, the table and
    the guide's readers table each say so, and the table's last row no longer counts it in."""
    lead, no_tool = "**Served handoff:**", "Where the tool cannot run"
    mark = re.search(r'^HEADER_MARK = "<!-- ([^"]+)"$', tree.text(INDEX_TOOL), re.M)
    if not mark:
        return ["the tool's first line of the index was not found"]
    index = f", or the file is still the index (its first line says `{mark.group(1)}`),"
    counted = (f"`SESSION_STATE.md` is the handoff if {ONE_RECORD}", f"f it holds more{index}")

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
        for where, text in (("the charter", line[line.find(no_tool):] if no_tool in line else ""),
                            ("the inventory", line_of("\n".join(rows), no_tool))):
            out += [f"{where}, with no tool, does not say {w!r}" for w in counted if w not in text]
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
        "no count in the charter": (charter.replace(f" if {ONE_RECORD}", "", 1), inventory),
        "no count in the inventory": (charter, inventory.replace(f" if {ONE_RECORD}", "", 1)),
        "the index taken for a handoff, charter": (charter.replace(index, ",", 1), inventory),
        "the index taken for a handoff, inventory": (charter, inventory.replace(index, ",", 1)),
        "another first line": tuple(t.replace(mark.group(1), "handoff list") for t in live),
    })

    closed = "On exit 31 the organization, or the named project's organization, is closed or archived"
    left, own = "that project's files unopened as well", "its projects' files included"
    rest = "10 to 15, 32 and 33"

    def closed_check(texts: tuple) -> list:
        line, rows = line_of(texts[0], lead), section(texts[1], 11)
        return [f"{where}, on exit 31, does not say {w!r}" for where, text, w in (
            ("the charter", line, f"{closed}: leave {left}."),
            ("the inventory", line_of(rows, "| 31 |"), "is closed or archived"),
            ("the inventory", line_of(rows, "| 31 |"), f"the same as 4, and leaves {left}"),
            ("the inventory's last row", line_of(rows, "| any other |"), f"resolver's {rest})"),
            ("the guide", line_of(texts[2], "| A session that names it |"), f"none of its files, {own}"),
            ("the guide", line_of(texts[2], "| A skill run that names it or one of its projects"),
             "the per-run resolver exits 31")) if w not in text]

    guide = tree.text(GUIDE)
    live = (charter, inventory, guide)
    problems += closed_check(live)
    planted(problems, closed_check, live, {
        "the charter opens a closed organization's project": (
            charter.replace(f" {closed}: leave {left}.", "", 1), inventory, guide),
        "the table opens it": (charter, inventory.replace(f", and leaves {left}", "", 1), guide),
        "the last row counts 31 in": (charter, inventory.replace(rest, "10 to 15 and 31 to 33", 1), guide),
        "the guide says nothing of its projects": (charter, inventory, guide.replace(f", {own}", "", 1)),
        "the guide lets a skill run go on": (charter, inventory, guide.replace(
            "Stops, with the reason: the per-run resolver exits 31", "Goes on", 1)),
    })
    return problems


@arm
def handoff_index_never_hand_edited(tree: Tree) -> list:
    """The index has one writer, the tool: the inventory's artifact row and the charter's
    session-end line both say so, and the charter names the command to run instead."""
    row, end = "| handoff index |", "**Session end:**"
    wanted = ((INVENTORY, row, ("`build-handoff-index.py --apply`, and nothing else",
                                "never edited by hand")),
              (CHARTER, end, ("Where `SESSION_STATE.md` is the handoff index, never edit it by hand",
                              "`--apply` when it exits 1")))

    def check(texts: dict) -> list:
        return [f"{rel} {lead!r} does not say {w!r}" for rel, lead, said in wanted
                for w in said if w not in line_of(texts[rel], lead)]

    live = {rel: tree.text(rel) for rel in (INVENTORY, CHARTER)}
    problems = check(live)
    planted(problems, check, live, {
        "the inventory allows a hand edit": {**live, INVENTORY: live[INVENTORY].replace(
            line_of(live[INVENTORY], row), line_of(live[INVENTORY], row).replace(
                ", never edited by hand", ""), 1)},
        "the inventory names another writer": {**live, INVENTORY: live[INVENTORY].replace(
            "`build-handoff-index.py --apply`, and nothing else", "any session", 1)},
        "the charter allows a hand edit": {**live, CHARTER: live[CHARTER].replace(
            "never edit it by hand: run", "you may run", 1)},
    })
    return problems


@arm
def organization_home_rule(tree: Tree) -> list:
    lead, older = "**The organization home.**", "else in the newest predecessor record that has one"
    pointer = "`{}core/disciplines/memory-architecture.md` § 2 defines"
    # Whatever else says where a home is: it leaves the rule to § 2, or carries the older record.
    wanted = {
        (MEMORY, lead): ("`owned_paths`", "under `projects/`", "`_config/HANDOFF.md`",
                         "`_config/CORRECTIONS.md`", "`organization-facts/", "`organization_home()`",
                         "zero or one organization", OPS_ONLY, older,
                         "An organization with no such entry has no home"),
        (CHARTER, "| Organization-scoped |"): (pointer.format("pmo-platform/"),),
        (REGISTER, "| S-50 |"): (pointer.format(""),),
        (GUIDE, "**Each organization keeps its own session handoff.**"): (
            "when that record lists none, the newest record it superseded that does",),
        (GUIDE, "6. Give each organization you already had a home"): (
            "It names each active organization that has no home", "Add a folder for those and for no other"),
    }

    def check(texts: dict) -> list:
        return [f"{rel} {at!r} does not say {w!r}" for (rel, at), said in wanted.items()
                for w in said if w not in block_of(texts[rel], at)]

    live = {rel: tree.text(rel) for rel, _at in wanted}
    problems = check(live)

    def swap(rel: str, old: str, new: str) -> dict:
        return {**live, rel: live[rel].replace(old, new, 1)}

    rule = line_of(live[MEMORY], lead)
    planted(problems, check, live, {
        "read in every session": swap(MEMORY, rule, rule.replace(OPS_ONLY, "every session")),
        "no paragraph": swap(MEMORY, rule, ""),
        "no word on zero or one": swap(
            MEMORY, rule, rule.replace("zero or one organization", "any number")),
        "no home becomes some home": swap(
            MEMORY, "An organization with no such entry has no home", "Every organization has a home"),
        "a superseded record's folder is dropped": swap(MEMORY, f", {older}", ""),
        "the charter restates half of it": swap(CHARTER, " § 2 defines", " § 2 mentions"),
        "the register restates half of it": swap(REGISTER, " § 2 defines", " § 2 mentions"),
        "the guide restates half of it": swap(GUIDE, ", the newest record it superseded that does", ""),
        "every organization gets a folder": swap(GUIDE, "those and for no other", "each one"),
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
OWN_CORRECTIONS = r"(?:'s)? (?:own )?(?:corrections?\b|redirects?\b|`CORRECTIONS\.md`)"
SCOPES = {
    "platform-wide": r"projects/_config/CORRECTIONS\.md|(?:platform|workspace)-(?:wide|level)"
                     r"|(?:platform|workspace)" + OWN_CORRECTIONS + r"|program (?:file|tier)",
    "organization": r"organization-scoped\b|organization(?:'s)? (?:own )?"
                    r"(?:corrections\b|redirects?\b|scope\b|file\b|`CORRECTIONS\.md`)",
    "project": r"[\[<]Project[\]>]/CORRECTIONS\.md|project(?:-scoped|-level| file| scope| tier)"
               r"|project" + OWN_CORRECTIONS,
}
CONTEXT_FILE = r"\b(?:SESSION_STATE|SWAP_HANDOFF|CLAUDE|OPERATIONS|RELEASE_PROTOCOL|PROJECT)\.md"
# Places that must name the organization scope whether or not the search below finds them.
PINNED = {
    CHARTER: ("- **Operations-branch context set.**",),
    "core/disciplines/knowledge-architecture.md": ("| **K5** |",),
    REGISTER: ("| S-18 |",),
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

    def about(text: str) -> bool:
        """It speaks of corrections, whether or not it names a file."""
        return bool(re.search(r"\bcorrections?\b", text, re.I))

    live = {}
    for rel in listed:
        # Outside: tests, which hold planted text, and the records of closed releases.
        if not rel or "/tests/" in rel or rel.startswith("release/releases/"):
            continue
        try:
            text = tree.text(rel)
        except UnicodeDecodeError:      # a package or an image
            continue
        if about(text):
            live[rel] = text
    leads = [(MEMORY, "| **`projects/_config/CORRECTIONS.md`**"), (CHARTER, "| 1.7 (Corrections)"),
             (CHARTER, "| Program-scoped (ops config)"), (CHARTER, "**Corrections management:**"),
             (CHARTER, "**Session start:**"), (INVENTORY, "**CORRECTIONS three-scope note.**")]
    leads += [(rel, lead) for rel in PINNED for lead in PINNED[rel]]

    def lists_two(block: str) -> bool:
        return about(block) and sum(names_scope(block, s) for s in SCOPES) > 1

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
        out += [f"{rel}: a listed file no longer speaks of corrections" for rel in dict.fromkeys(
            rel for rel, _lead in leads) if rel not in texts]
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
        "each project's own file": ({**live, new: "Read `projects/_config/CORRECTIONS.md`, then each "
                                                  "project's `CORRECTIONS.md`."}, new),
        "a workspace-level file": ({**live, new: "The workspace-level `CORRECTIONS.md` comes first, "
                                                 "then `[Project]/CORRECTIONS.md`."}, new),
        "no file named": ({**live, new: "A correction is platform-wide or project-scoped."}, new),
        "a listed file falls silent": ({rel: text for rel, text in live.items() if rel != REGISTER},
                                       "a listed file no longer speaks of corrections"),
        "a near-miss gone": ({**live, BUDGET: ""}, "near-miss not found"),
        "no population of lists": ({}, "no list of scopes"),
        "no population of orders": ({}, "no read order"),
    }
    problems = check(live)
    if any(rel not in live for rel, _lead in leads):    # nothing to plant in; the check names it
        return problems
    for rel, lead in leads:
        plants[f"{rel} {lead!r} drops it"] = without(rel, lead)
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
        (MEMORY, "The corrections read follows"): ("follows the answer that found the handoff",),
        (GUIDE, "**Corrections have three scopes.**"): (
            "A project's corrections win over its organization's, and an organization's over the "
            "platform-wide ones",),
        (GUIDE, "9. Move each organization's own corrections"): (
            "Do this only after the split", "create the organization's `_config/` folder and "
            "`CORRECTIONS.md` first if they do not exist"),
    }
    # The organization row of the corrections data flow, by cell: who reads the file, and how an
    # entry leaves it.
    flow = {3: "operations-rooted sessions that serve that organization", 4: unread}
    leaves = "the operator's own review of the file"

    def check(texts: dict) -> list:
        out = [f"{rel} {lead!r} does not say {words!r}" for (rel, lead), said in wanted.items()
               for words in said if words not in block_of(texts[rel], lead)]
        row = cells(line_of(texts[MEMORY], "| organization |"))
        if len(row) != 5:
            return out + ["the corrections data flow has no five-cell organization row"]
        out += [f"the organization row's cell {n + 1} does not say {w!r}"
                for n, w in flow.items() if w not in row[n]]
        return out + ([] if row[4].startswith(leaves) else [f"its last cell does not open with {leaves!r}"])

    live = {rel: tree.text(rel) for rel in (MEMORY, CHARTER, INVENTORY, GUIDE)}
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
        "the corrections read has its own rule": swap(
            MEMORY, "The corrections read follows the answer that found the handoff",
            "The corrections read follows its own order"),
        "every session reads the organization's file": swap(
            MEMORY, "| operations-rooted sessions that serve that organization; the recurrence",
            "| every session; the recurrence"),
        "the scheduled review empties it": swap(
            MEMORY, "| the operator's own review of the file, in an operations-rooted session that "
            "serves the organization, on the scheduled review's cadence; the scheduled review does "
            "not read it |", "| the scheduled review |"),
        "the guide turns the order round": swap(
            GUIDE, "A project's corrections win over its organization's, and an organization's over "
            "the platform-wide ones", "The platform-wide ones win over an organization's"),
        "the guide moves them before the split": swap(
            GUIDE, "Do this only after the split", "Do this at any time"),
        "the guide forgets the file may not exist": swap(GUIDE, " first if they do not exist", ""),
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
def operations_say_who_reads_and_what_is_a_home(tree: Tree) -> list:
    contract = "`core/disciplines/memory-architecture.md` § 2"
    said = {    # each line, by how it starts: (what it says, the older wording that was wrong)
        "This protocol is a **thin CORRECTIONS-specific binding": (
            "is read at session start (`memory-architecture.md` § 2 names which sessions read each "
            "file) yet", "is read at every session start yet"),
        "Governs **all three": (
            f"each file is read at session start by the sessions {contract} names):",
            "read at every session start per CLAUDE.md):"),
        "   - **(d) Portfolio accuracy:**": (
            f"`Archive/`, and any folder kept for an organization's home, which {contract} defines).",
            "`Archive/`)."),
    }

    def check(text: str) -> list:
        return [f"{lead.strip(' -')!r} does not say {now!r}" for lead, (now, _was) in said.items()
                if now not in line_of(text, lead)] + \
               [f"{lead.strip(' -')!r} still says {was!r}" for lead, (_now, was) in said.items()
                if was in line_of(text, lead)]

    live = tree.text(OPERATIONS)
    problems = check(live)
    if problems:    # the planted texts below are edits of the text these problems say is missing
        return problems
    planted(problems, check, live, {f"the older wording of {lead.strip(' -')!r}": live.replace(now, was, 1)
                                    for lead, (now, was) in said.items()})
    return problems


@arm
def recurrence_stays_in_its_organization(tree: Tree) -> list:
    silent = "Section 3 carries nothing about it"
    checkpoint = "**With two or more organizations, the Section 3.x"
    steps = {
        "1. Enumerate each active project's":
            ("enumerate only the projects of the served organization",
             "no group ever spans two organizations"),
        "5. **Route via the intake path**": ("with two or more organizations, take step 6 instead",),
        "6. **With two or more organizations":
            ("log no graduation candidate", "an entry for that organization's corrections file",
             "this roll-up writes no corrections file",
             "to the operator with the Section-6 human checkpoint",
             "beside the document and never in it", silent),
        "- If that file already carries": ("still emit the candidate", "in the same report",
                                           "add nothing to the project span"),
        "- If that organization has no home, or its file is not in use yet":
            ("in the same report", "propose nothing"),
    }
    heading = "#### Section 3.x: Cross-Project Correction Recurrence"
    failure = "### Organization-specific recurrence routed to platform graduation — OUT"

    def check(text: str) -> list:
        found = re.search(rf"^{re.escape(heading)}$.*?(?=^#+ |\Z)", text, re.M | re.S)
        detector = found.group(0) if found else ""
        out = [f"step {lead!r} does not say {w!r}" for lead, wanted in steps.items()
               for w in wanted if w not in block_of(detector, lead)]
        for lead in list(steps)[2:]:    # step 6 and its two cases name Section 3 to rule it out
            if "Section 3" in block_of(detector, lead).replace(silent, ""):
                out.append(f"step {lead!r} puts something in Section 3")
        if "beside the document" not in block_of(text, checkpoint):
            out.append("the Section-6 human checkpoint does not carry the report")
        model = block_of(text[text.find(failure):], "- **Principal response vs. junior response:**")
        if "tells the operator, outside the document," not in model:
            out.append("the failure mode's model answer is not a reply to the operator")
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
        "the candidate in Section 3": live.replace(
            silent, "surface the candidate in Section 3 output too", 1),
        "the candidate in Section 3 as well": live.replace(
            silent, silent + " but its first line in Section 3", 1),
        "no word about the document": live.replace("beside the document and never in it ", "", 1),
        "a known theme reported in Section 3": live.replace(
            "beside it in the same report", "beside it in Section 3", 1),
        "a checkpoint that does not carry it": live.replace(
            checkpoint, "**The Section 3.x", 1),
        "a model answer in the document": live.replace(
            "tells the operator, outside the document,", "writes", 1),
        "no failure mode": live.replace(failure, "### Another failure mode — OUT", 1),
    })
    return problems


KNOWLEDGE = "core/disciplines/knowledge-architecture.md"
OWNER_SECTION = "§ Workspace Owner"


def cells(row: str) -> list:
    return [c.strip() for c in row.strip().strip("|").split(" | ")]


@arm
def ka_placement_organization_home(tree: Tree) -> list:
    facts = "**An organization's facts.**"

    def check(text: str) -> list:
        found = re.search(r"^## §3 Placement Model.*?(?=^## |\Z)", text, re.M | re.S)
        part = found.group(0) if found else ""
        k1, k2, k3 = (cells(line_of(part, f"| **K{n}** |")) for n in (1, 2, 3))
        if len(k1) != 6 or "`core/`" not in k1[1]:      # the table parses as it always did
            return ["§ 3's K1 row does not read as a six-cell row homed in `core/`"]
        if len(k2) != 6 or len(k3) != 6:
            return ["§ 3's K2 or K3 row does not read as six cells"]
        out = [f"the K2 home does not say {w!r}" for w in
               ("the organization's home", "under `projects/`", "`owned_paths`") if w not in k2[1]]
        out += ["the K2 values are still homed in the charter"] * (OWNER_SECTION in k2[1])
        homes = dict(re.findall(r"\*\*([^*]+?):?\*\*([^*]*)", k3[1]))
        for name, wanted in (("Operator identity", OWNER_SECTION),
                             ("Facts a record carries", "keyed by `owner_org_id`"),
                             ("Every other organization fact", "the organization's home"),
                             ("Project facts", "`projects/[Project]/PROJECT.md`")):
            if wanted not in homes.get(name, ""):
                out.append(f"the K3 home of {name!r} is not {wanted!r}")
        out += [f"the K3 home of {name!r} is the charter" for name, home in homes.items()
                if OWNER_SECTION in home and name != "Operator identity"]
        said = block_of(part, facts)
        return out + [f"{facts} does not say {w!r}" for w in (
            "no `owned_paths` entry, or with none under `projects/`, has no home and keeps no "
            "organization facts", "With zero or one organization there is no home either",
            "a memory note that holds an organization's fact stays where it is",
            "`organization-facts/`", "the home of K5 only") if w not in said]

    live = tree.text(KNOWLEDGE)
    problems = check(live)
    # § 1 has a table of the same tiers, above § 3's.
    k2, k3 = (line_of(live[live.index("## §3 "):], f"| **K{n}** |") for n in (2, 3))
    planted(problems, check, live, {
        "the K2 values back in the charter": live.replace(
            k2, k2.replace("the organization's home", f"`CLAUDE.md` {OWNER_SECTION}"), 1),
        "the K2 home not in the record": live.replace(k2, k2.replace("`owned_paths`", "list"), 1),
        "organization facts back in the charter": live.replace(k3, k3.replace(
            "the organization's home, as for K2", f"`CLAUDE.md` {OWNER_SECTION}"), 1),
        "record facts without an owner": live.replace(
            k3, k3.replace("keyed by `owner_org_id`", "unkeyed"), 1),
        "an organization with no home keeps facts": live.replace(
            "keeps no organization facts", "keeps its facts in the charter", 1),
        "one organization is left out": live.replace(
            "With zero or one organization there is no home either", "Otherwise there is a home", 1),
    })
    return problems


@arm
def template_workspace_owner_identity_only(tree: Tree) -> list:
    identity = ("**[OPERATOR_NAME]** — [OPERATOR_ROLE_TITLE] at [OPERATOR_ORGANIZATION]. This workspace "
                "is [OPERATOR_FIRST_NAME]'s operational hub across multiple work areas.")

    def check(text: str) -> list:
        found = re.search(r"^## Workspace Owner$\n(.*?)(?=^## |\Z)", text, re.M | re.S)
        lines = [ln for ln in (found.group(1) if found else "").splitlines() if ln.strip()]
        return [] if lines == [identity] else [
            f"the workspace-owner section is not the identity sentence alone: {lines}"]

    live = tree.text(CHARTER)
    problems = check(live)
    owner = line_of(live, "**[OPERATOR_NAME]**")
    planted(problems, check, live, {
        "an organization fact beside the identity":
            live.replace(owner, owner + "\n\nFiscal year: starts in July.", 1),
        "the organization token dropped": live.replace("[OPERATOR_ORGANIZATION]", "work", 1),
        "a token for an organization fact": live.replace(owner, owner + " [FISCAL_YEAR]", 1),
        "an organization fact in plain words": live.replace(
            owner, owner + " The organization's fiscal year starts in July.", 1),
    })
    return problems


@arm
def organization_facts_leave_memory(tree: Tree) -> list:
    row, rule = "| **`organization-facts/` in an organization home**", "4. **No unrequested save.**"
    store = "store (+ `MEMORY.md` index) | Learning |"      # the memory store's row, by its index

    def check(text: str) -> list:
        out = []
        for lead, wanted in (
                (row, ("once the home is in use", "for each memory note the operator names")),
                (rule, ("An organization's fact is not a memory entry.",
                        "Once the organization's home is in use",
                        "even when the operator asked for it to be remembered",
                        "No agent writes that folder",
                        "Until the home is in use, (a) and (b) decide")),
                ("The contract **generalizes**", ("`organization-facts/` in an organization's home",))):
            out += [f"{lead!r} does not say {w!r}" for w in wanted if w not in block_of(text, lead)]
        if not any(store in b and "**K5 only:**" in b for b in blocks(text)):
            out.append("the memory store's row does not say '**K5 only:**'")
        got = cells(line_of(text, row))
        if len(got) != 8 or got[6] != "**operator-write-only**" or "agent" in got[3].lower() \
                or "Claude" in got[3]:
            out.append("the facts folder is not operator-write-only, or its writers include an agent")
        return out

    live = tree.text(MEMORY)
    problems = check(live)
    facts = line_of(live, row)
    planted(problems, check, live, {
        "an agent writes the folder": live.replace(facts, facts.replace(
            "| operator; the migration", "| Claude Code (operations); the migration", 1), 1),
        "the folder is auto-write": live.replace(
            facts, facts.replace("**operator-write-only**", "**auto-write**"), 1),
        "no row": live.replace(facts + "\n", "", 1),
        "memory holds anything": live.replace("**K5 only:**", "", 1),
        "an asked-for fact goes to memory": live.replace(
            "even when the operator asked", "unless the operator asked", 1),
        "an agent may write it": live.replace("No agent writes that folder", "Write that folder", 1),
        "a fact with no home in use is dropped": live.replace(
            "Until the home is in use, (a) and (b) decide", "Otherwise, do not keep it", 1),
    })
    return problems


@arm
def organization_fact_home_restatements(tree: Tree) -> list:
    home = "organization's home"
    wanted = {
        (KNOWLEDGE, "How the org actually works"): (home,),
        (KNOWLEDGE, "| **People**"): (home,),
        (KNOWLEDGE, "| Local / situated"): (home, "organization facts (K3), not K5"),
        (CHARTER, "- **Single-source-of-truth for knowledge.**"): (home, "and not in memory"),
        ("core/disciplines/applicability-framework.md", "| **Org scale**"): (home,),
        ("core/disciplines/applicability-framework.md", "| **Regulatory posture**"): (home,),
        ("core/disciplines/applicability-framework.md", "**K2/K3-mediation statement:**"): (home,),
        ("core/disciplines/architecture-evaluative-lens.md", "| **K2–K5**"): (home, "K5 only"),
        ("core/standards/universal-vs-localized-context.md", "The **authoring consequence**"): (home,),
        ("core/standards/universal-vs-localized-context.md", "- **Q3"): (home,),
        ("core/standards/universal-vs-localized-context.md", "**(b) Localized context"):
            ("operator identity",),
    }
    # The old home, in the wordings the corpus used for it.
    old = re.compile(r"\*values\* are (?:parameters consumed from )?CLAUDE\.md|Workspace Owner parameters"
                     r"|Workspace Owner for K2/K3|accounts/systems|identity, accounts,")

    def check(texts: dict) -> list:
        out = [f"{rel} {lead!r} does not say {w!r}" for (rel, lead), said in wanted.items()
               for w in said if w not in block_of(texts[rel], lead)]
        return out + [f"{rel}: the old home, {m.group(0)!r}" for rel, text in texts.items()
                      for m in old.finditer(text)]

    live = {}
    for rel in subprocess.run(["git", "ls-files", "-z", "--", "*.md", "*.template"],
                              cwd=str(tree.root), check=True, capture_output=True, text=True,
                              timeout=60).stdout.split("\0"):
        # Outside: decision records and closed releases, which say what was true when written.
        if rel and "/ADRs/" not in rel and not rel.startswith("release/releases/"):
            live[rel] = tree.text(rel)
    problems = check(live)
    if problems:                        # a text to plant in is not there; say which, not where
        return problems
    plants = {}
    for (rel, lead), said in wanted.items():
        at = live[rel].index(said[0], live[rel].index("\n" + lead))
        plants[f"{rel} {lead!r} drops it"] = {
            **live, rel: live[rel][:at] + "charter" + live[rel][at + len(said[0]):]}
    plants["a new text with the old home"] = {
        **live, "core/new-surface.md": "K2 *values* are CLAUDE.md parameters."}
    plants["accounts back in memory"] = {**live, CHARTER: live[CHARTER].replace(
        "the operator's own accounts", "accounts", 1)}
    planted(problems, check, live, plants)
    return problems


@arm
def memory_note_authority(tree: Tree) -> list:
    matrix, register = ("core/schemas/entity-field-lifecycle-matrix.md",
                        "core/standards/instance-data-placement-standard.md")
    guide, steps = "docs/organizations.md", "### Move organization facts out of memory"
    tool = "core/deploy/tools/migration-harness.py"
    wanted = {
        (matrix, "**The organization's home.**"): (
            "`memory-note` class", "the operator runs it", "every active one must have a home",
            "An agent never moves or copies a memory note"),
        (register, "| S-51 |"): ("| Tool-owned |", ".pre-migration-<run-id>", "`--memory-root`"),
        (guide, "Do this once, after the handoff split"): ("never judges one",),
        (guide, "2. List the notes:"): (
            "offers no move", "split it first", "`python3 core/deploy/tools/migration-harness.py"),
        (guide, "7. Delete the copies"): ("still holds those facts",),
        (guide, "The folder is yours to write."): ("it does not save the fact to memory",),
    }

    def check(texts: dict) -> list:
        out = [f"{rel} {lead!r} does not say {w!r}" for (rel, lead), said in wanted.items()
               for w in said if w not in block_of(texts[rel], lead)]
        found = re.search(rf"^{re.escape(steps)}$.*?(?=^##+ |\Z)", texts[guide], re.M | re.S)
        # Every flag the runbook names is one the harness takes.
        for flag in set(re.findall(r"--[a-z][a-z-]+", found.group(0) if found else "")) or {"no flag"}:
            if f'"{flag}"' not in texts[tool]:
                out.append(f"the runbook names {flag}, which the harness does not take")
        return out

    live = {rel: tree.text(rel) for rel in (matrix, register, guide, tool)}
    problems = check(live)

    def swap(rel: str, old: str, new: str) -> dict:
        return {**live, rel: live[rel].replace(old, new, 1)}

    planted(problems, check, live, {
        "an agent may move a note": swap(matrix, "An agent never moves or copies", "An agent moves"),
        "the copies have no row": swap(register, "| S-51 |", "| S-0 |"),
        "a mixed note moves whole": swap(guide, "split it first", "move it"),
        "the copies are forgotten": swap(guide, "still holds those facts", "is clean"),
        "a flag the harness lacks": swap(guide, "--relocate-note <note file>", "--move <note file>"),
        "the harness drops a flag": swap(tool, '"--memory-root"', '"--store"'),
    })
    return problems


CONFIG_TEMPLATE = "core/config/operator.toml.template"
CONFIG_REFERENCE = "docs/platform-config-reference.md"


def example_trackers(text: str) -> dict:
    """{id: lines} of each commented [trackers.<id>] example, up to the next section or blank
    comment line."""
    return {m.group(1): m.group(2) for m in re.finditer(
        r"^# \[trackers\.([a-z-]+)\]\n((?:# (?!\[).+\n)*)", text, re.M)}


def unwrapped(comment: str) -> str:
    """Comment lines as one line of prose."""
    return " ".join(re.sub(r"^#", " ", comment, flags=re.M).split())


@arm
def operator_config_tracker_blocks_keyed(tree: Tree) -> list:
    def check(text: str) -> list:
        found = example_trackers(text)
        out = [] if len(found) >= 2 else [f"the template shows {len(found)} example trackers, not two or more"]
        return out + [f"the example tracker {tid!r} has no organization key" for tid, lines in found.items()
                      if not re.search(r"^# organization = \"org-[a-z]\"", lines, re.M)]

    live = tree.text(CONFIG_TEMPLATE)
    problems = check(live)
    plants = {f"{tid} loses its key": live.replace(lines, re.sub(r"^# organization = .*\n", "", lines, flags=re.M), 1)
              for tid, lines in example_trackers(live).items() if "# organization" in lines}
    plants["one example is left"] = live.replace("# [trackers.personal]", "# personal", 1)
    planted(problems, check, live, plants)
    return problems


@arm
def operator_config_served_rule_stated(tree: Tree) -> list:
    wanted = {CONFIG_TEMPLATE: ("With two or more, give every tracker block the key",
                                "tracker_config_emit_served", "leaves out a block without it",
                                "docs/platform-config-reference.md"),
              CONFIG_REFERENCE: ("With two or more organizations, give every tracker the key",
                                 "a block with no key is left out", "No consumer calls it yet",
                                 "name=served-tracker-read;")}

    def check(texts: dict) -> list:
        field = re.search(r"^#   organization .*?(?=^#\n)", texts[CONFIG_TEMPLATE], re.M | re.S)
        said = {CONFIG_TEMPLATE: unwrapped(field.group(0)) if field else "",
                CONFIG_REFERENCE: " ".join(texts[CONFIG_REFERENCE].split())}
        return [f"{rel} does not say {w!r}" for rel, words in wanted.items() for w in words if w not in said[rel]]

    live = {rel: tree.text(rel) for rel in wanted}
    problems = check(live)
    planted(problems, check, live, {
        "the template drops the rule": {**live, CONFIG_TEMPLATE: live[CONFIG_TEMPLATE].replace(
            "give every tracker block the", "you may give a block the", 1)},
        "the reference serves a block with no key": {**live, CONFIG_REFERENCE: live[CONFIG_REFERENCE].replace(
            "a block with no key is left out", "a block with no key is served", 1)},
        "the reference claims a consumer": {**live, CONFIG_REFERENCE: live[CONFIG_REFERENCE].replace(
            "No consumer calls it yet", "The filing guard calls it", 1)}})
    return problems


@arm
def operator_config_ships_no_live_trackers(tree: Tree) -> list:
    def check(text: str) -> list:
        sections = re.findall(r"^[ \t]*\[+([^\]]+)\]", text, re.M)
        out = [] if {"identity", "projects"} <= set(sections) else ["the template's own sections are not found"]
        return out + [f"[{s}] is live in the template" for s in sections if s.split(".")[0].strip() == "trackers"]

    live = tree.text(CONFIG_TEMPLATE)
    problems = check(live)
    planted(problems, check, live, {
        "a live tracker": live.replace("# [trackers.work]", "[trackers.work]", 1),
        "a live default": live.replace("# [trackers]\n", "[trackers]\n", 1),
        "no section is read": live.replace("[projects]", "(projects)")})
    return problems


@arm
def tracker_key_step_stated(tree: Tree) -> list:
    guide, register = "docs/organizations.md", "core/standards/instance-data-placement-standard.md"
    tools, tool, deploy = ("core/deploy/tools/README.md", "core/deploy/tools/migration-harness.py",
                           "core/deploy/deploy.sh")
    heading = "### Adding the key to an existing tracker"
    wanted = {
        (guide, "10. "): ("platform-config-reference.md#adding-the-key-to-an-existing-tracker",),
        (guide, "**What it keeps.**"): ("beside `operator.toml`",),
        (guide, "**What it refuses.**"): ("never changes one that is there",),
        (guide, "3. **Verify.**"): ("no other file in your config folder",),
        (register, "| S-48 |"): ("`operator.toml`", "S-29's class", "`--config-root`"),
        (tools, "| `migration-harness.py` |"): ("`--config-root <dir>`", "`--set-tracker-organization ORG TRACKER_ID...`",
                                                 "`tracker-organization` class"),
    }

    def check(texts: dict) -> list:
        out = [f"{rel} {lead!r} does not say {w!r}" for (rel, lead), said in wanted.items()
               for w in said if w not in block_of(texts[rel], lead)]
        step = re.search(rf"^{re.escape(heading)}$.*?(?=^##+ |\Z)", texts[CONFIG_REFERENCE], re.M | re.S)
        step = step.group(0) if step else ""
        for flag in set(re.findall(r"--[a-z][a-z-]+", step)) or {"no flag"}:
            if f'"{flag}"' not in texts[tool]:
                out.append(f"the step names {flag}, which the harness does not take")
        if "never changes one" not in step:
            out.append("the step does not say that a key is never changed")
        remedy = re.search(r'organizations exist; set its organization key[^"]*"', texts[deploy])
        if not remedy or CONFIG_REFERENCE not in remedy.group(0) or "migration harness" not in remedy.group(0):
            out.append("the Check 85 remedy for an unbound tracker does not name the step")
        return out

    live = {rel: tree.text(rel) for rel in (guide, register, tools, tool, deploy, CONFIG_REFERENCE)}
    problems = check(live)

    def swap(rel: str, old: str, new: str) -> dict:
        return {**live, rel: live[rel].replace(old, new, 1)}

    planted(problems, check, live, {
        "the step's heading moves": swap(CONFIG_REFERENCE, heading, "### Keying a tracker"),
        "a flag the harness lacks": swap(CONFIG_REFERENCE, "--set-tracker-organization <", "--bind-tracker <"),
        "the harness drops a flag": swap(tool, '"--config-root"', '"--config"'),
        "the step changes a key": swap(CONFIG_REFERENCE, "never changes one", "changes one"),
        "a client's trackers are forgotten": swap(guide, "10. Give each tracker", "Give each tracker"),
        "the copy has no home": swap(register, "S-29's class", "no class"),
        "the remedy stops short": swap(deploy, " (the migration harness's config-root class sets it: "
                                       "docs/platform-config-reference.md)", "")})
    return problems


@arm
def run_scope_sentences(tree: Tree) -> list:
    contract, initiator = "core/standards/portfolio-writeback-contract.md", "operations/skills/project-initiator/SKILL.md"
    stops = {31: "Close, archive or reopen an organization", 11: "Which organization a run serves"}
    wanted = {
        (contract, "**Scope.** Every surface other than"): (
            "a run opens it only when the portfolio is in the `portfolios` of the answer",),
        (contract, "**A run on a project.**"): tuple(f'"{name}" for exit {code}' for code, name in stops.items()),
        (initiator, "7. **No cross-registration:**"): (
            "no other portfolio in the resolver answer's `portfolios`", "open no other portfolio's file"),
        (INVENTORY, "- **Scope:** the search covers"): ("does not cover a procedure in a governance or standards text",),
    }

    def check(texts: dict) -> list:
        out = [f"{rel} {lead!r} does not say {w!r}" for (rel, lead), said in wanted.items()
               for w in said if w not in line_of(texts[rel], lead)]
        return out + [f"the guide has no section {name!r}" for name in stops.values()
                      if not re.search(rf"^##+ {re.escape(name)}$", texts[GUIDE], re.M)]

    live = {rel: tree.text(rel) for rel in (contract, initiator, INVENTORY, GUIDE)}
    problems = check(live)

    def swap(rel: str, old: str, new: str) -> dict:
        return {**live, rel: live[rel].replace(old, new, 1)}

    planted(problems, check, live, {
        "a composed page is anyone's": swap(contract, "a run opens it only when", "a run opens it also when"),
        "the two sections are swapped": swap(contract, f'"{stops[31]}" for exit 31', f'"{stops[11]}" for exit 31'),
        "a section is renamed": swap(GUIDE, f"## {stops[11]}\n", "## Which organization is served\n"),
        "every portfolio's file is opened": swap(initiator, "open no other portfolio's file", "open each portfolio's file"),
        "the search is said to cover all": swap(INVENTORY, "and does not cover a procedure", "and also a procedure"),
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
