#!/usr/bin/env python3
"""test_person_keying.py — how a new shared record gets its organization on the paths that
already exist: the clarification queue (Person), project-initiator's Step 2b and Mode D
(System, Vendor), the entity-seeding steps, and the add-organization tool.

WHY THIS SUITE EXISTS. With two or more organizations no agent creates a shared record or
writes its owner key. The agent drafts the page, and the operator saves it, keys it through
the migration harness and, for a Person, adds the roster entry and regenerates the
protection list. Those steps are prose, so this suite reads them out of the documents that
state them and runs them, as written, on a fixture copy:

  * the queue template (ac4_*): its `unassigned` status, its disposition, its keying command,
    one record per organization, and a Person held until it is keyed;
  * an id another organization's page already has (*_id_taken): the draft gets another id,
    the save stops, and that page is byte-identical afterwards;
  * the four keying steps (fm1_*): a Person keyed to an organization ends in that
    organization's block of the protection list, and does not when a step is skipped;
  * System and Vendor pages (fm4_*): the hand-off in project-initiator's Step 2b, its Mode D
    pointer, the two steps run, and nothing changed at one organization;
  * the add-organization tool's own Person path (ac4_addorg_*, regression only).

HOW A SENTENCE IS READ. A rule no command carries is asserted as the whole sentence that
decides it, so a reversed rule fails its arm whatever words the reversal keeps.

WHAT NO ARM HERE PROVES. fm4_d5_follows_step2b, fm4_schema_handoffs,
fm4_portfolio_move_two_acts and ac4_operator_runs_every_step read sentences only. No arm
shows that an agent stops at the draft, or that anyone looks before saving.

Commands are run from the checkout's root with every placeholder filled, so a command the
documents misspell fails its arm. Every tree is a temp copy of the two-organization fixture
outside the checkout; persons, systems and vendors are synthetic. Every child process gets an
environment whose HOME, workspace root, instance folder, roster and needle list are in the
temp tree, so no operator file is read or written. Stdlib-only; Python 3.9 floor. No
self-test flag and no top-level placement, both deliberate: either would pull this file into
the self-test manifest's scope globs. Prints PASS <arm> or FAIL <arm>: <diagnostic>, then
"Total: N  PASS: N  FAIL: N", and exits 1 on any failure. Name arms to run only those:

    python3 core/deploy/tools/tests/test_person_keying.py [arm ...]
"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
REPO = TOOLS_DIR.parent.parent.parent
PER_RUN = TOOLS_DIR / "resolve-run-organization.py"
PER_PATH = TOOLS_DIR / "resolve-path-organization.py"
ADD_ORG = TOOLS_DIR / "add-organization.py"
TWO_ORG = TESTS_DIR / "fixtures" / "portfolio-composer-two-organization"
TEMPLATES = REPO / "operations" / "templates"
QUEUE = TEMPLATES / "people-graph-clarification-queue-template.md"
INITIATOR = REPO / "operations" / "skills" / "project-initiator" / "SKILL.md"
PROJECT_SCHEMA = REPO / "core" / "schemas" / "project-schema.md"

KEY = "owner_org_id"
KEYING = "## Keying at two or more organizations"
KEY_WITH_VALUE = re.compile(r"owner_org_id:[ \t]*[a-z0-9]")
EMPTY_KEY_LINE = "leaving the template's empty `owner_org_id:` line empty"
# An id one organization's page already has: the drafting agent's rule, and the save step's.
TAKEN_DRAFT = ("An id is unique across all organizations, so before the draft is handed over, check "
               "whether the folder already holds a file of that name, by name only and without "
               "opening it. If it does, choose another id, and say so.")
TAKEN_SAVE = ("If a file of that name is already there, stop: do not save over it, and ask for a "
              "draft under another id.")
COMMAND = re.compile(r"`(python3 core/deploy/[^`]+)`")
DIGEST = re.compile(r"^plan digest: ([0-9a-f]{64})$", re.MULTILINE)
PERSON_ID, PERSON_NAME = "person-sample-001", "Sample Person"


# --------------------------------------------------------------------------- #
# Trees, runs and reads.
# --------------------------------------------------------------------------- #

def write(base: Path, rel: str, text: str) -> Path:
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def fill(template: str, **values) -> str:
    """A page drafted from an entity-page template: named placeholders, then a filler for
    the rest. The template's empty owner line is left as the template ships it."""
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value)
    text = text.replace("{{CREATION_DATE}}", "2026-07-01")
    return re.sub(r"\{\{[A-Z0-9_]+\}\}", "sample", text)


def person_page(pid: str, name: str) -> str:
    return fill("person-entity-template.md", PERSON_ID=pid, FULL_NAME=name,
                PRIMARY_ROLE="Analyst", EMAIL="sample@example.org")


def keyed(text: str, org: str) -> str:
    out = re.sub(rf"(?m)^{KEY}:.*$", f"{KEY}: {org}", text)
    assert out != text, "the template ships no owner line to key"
    return out


def sandbox(tmp: Path) -> tuple:
    """(ws, root): the fixture plus the keyed operator Person each organization names."""
    ws = (tmp / "ws").resolve()
    root = ws / "projects"
    shutil.copytree(TWO_ORG, root)
    (ws / "inst").mkdir()
    (ws / "home").mkdir()
    for org in ("org-a", "org-b"):
        pid = f"person-{org}-operator"
        write(root, f"_pmo/people/{pid}.md", keyed(person_page(pid, "Operator Sample"), org))
    return ws, root


def env_for(ws: Path) -> dict:
    """The caller's environment without anything that names a live install."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("PMO_", "CLAUDE", "GIT_", "XDG_"))}
    env.update(HOME=str(ws / "home"), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               CLAUDE_WORKSPACE_ROOT=str(ws), PMO_INSTANCE_PATH=str(ws / "inst"),
               PMO_LOCALIZED_NEEDLES=str(ws / "inst" / "needles.txt"),
               PMO_PEOPLE_ROSTER=str(ws / "inst" / "roster.yaml"))
    return env


def run(ws: Path, tool, *args) -> tuple:
    proc = subprocess.run([sys.executable, str(tool), *map(str, args)], capture_output=True,
                          text=True, env=env_for(ws), cwd=str(REPO), timeout=300)
    return proc.returncode, proc.stdout, proc.stderr


def run_text(ws: Path, command: str, more=(), **subs) -> tuple:
    """Run one command as a document writes it, its `<placeholders>` filled from subs."""
    for name, value in subs.items():
        command = command.replace("<" + name.replace("_", " ") + ">", shlex.quote(str(value)))
        command = command.replace("<" + name + ">", shlex.quote(str(value)))
    left = re.findall(r"<[^>]+>", command)
    assert not left, f"the command has placeholders no step fills: {left}"
    words = shlex.split(command)
    assert words[0] == "python3", f"not a python3 command: {command}"
    return run(ws, words[1], *words[2:], *more)


def where(ws: Path, root: Path, rel: str) -> tuple:
    """(exit, organization) of the per-path resolver for one record."""
    rc, out, _err = run(ws, PER_PATH, root / rel, "--root", root, "--workspace-root", ws, "--json")
    try:
        return rc, json.loads(out).get("organization_id")
    except ValueError:
        return rc, None


def owner_lines(path: Path) -> list:
    return re.findall(rf"(?m)^{KEY}:.*$", path.read_text(encoding="utf-8"))


ARMS = []


def arm(fn):
    ARMS.append(fn)
    return fn


def expect(problems: list, cond, msg: str) -> None:
    if not cond:
        problems.append(msg)


def says(text: str, sentence: str) -> bool:
    """Whether the text holds the sentence whole, line breaks aside."""
    return sentence in " ".join(text.split())


def expect_says(problems: list, where_: str, text: str, *sentences) -> None:
    for sentence in sentences:
        expect(problems, says(text, sentence), f"{where_} does not say: {sentence[:90]}")


def section(text: str, heading: str) -> str:
    """The body under the heading that starts with `heading`, up to the next of its level."""
    level = len(heading) - len(heading.lstrip("#"))
    m = re.search(rf"(?m)^{re.escape(heading)}.*$", text)
    if not m:
        return ""
    body = text[m.end():]
    end = re.search(rf"(?m)^#{{1,{level}}} ", body)
    return body[:end.start()] if end else body


# --------------------------------------------------------------------------- #
# The documents' own steps.
# --------------------------------------------------------------------------- #

def queue_text() -> str:
    return QUEUE.read_text(encoding="utf-8")


def keying() -> str:
    return section(queue_text(), KEYING)


def initiator() -> str:
    return INITIATOR.read_text(encoding="utf-8")


def step2b_item(number: int) -> str:
    body = section(initiator(), "#### Step 2b:")
    m = re.search(rf"(?ms)^{number}\. .*?(?=^\d+\. |\Z)", body)
    return m.group(0) if m else ""


def commands(text: str, script: str) -> list:
    return [c for c in COMMAND.findall(text) if f"/{script}" in c]


def set_key(text: str) -> str:
    """The one --set-key command a document states."""
    found = [c for c in commands(text, "migration-harness.py") if "--set-key" in c]
    assert len(found) == 1, f"{len(found)} --set-key command(s) stated, expected 1"
    assert "`--apply --plan <digest>`" in text, "the apply form is not stated"
    assert "`plan digest:`" in text, "where the digest comes from is not stated"
    return found[0]


def save_path(text: str, folder: str, slot: str, value: str) -> str:
    """Where a document's first step saves the drafted page."""
    want = f"`_pmo/{folder}/<{slot}>.md`"
    assert want in text, f"the save step does not name {want}"
    return f"_pmo/{folder}/{value}.md"


def drafted_id(text: str, folder: Path, wanted: str) -> str:
    """The id the agent drafts under, by the text's rule for a name the folder already holds.
    A text without the rule drafts the id it wanted."""
    got, n = wanted, 1
    while says(text, TAKEN_DRAFT) and (folder / f"{got}.md").exists():
        n += 1
        got = f"{wanted}-{n}"
    return got


def operator_saves(text: str, root: Path, rel: str, page: str) -> bool:
    """The save step, by the text's rule for a file already there. A text without the rule
    saves over it."""
    if says(text, TAKEN_SAVE) and (root / rel).exists():
        return False
    write(root, rel, page)
    return True


def key_by_text(ws: Path, root: Path, text: str, org: str, rel: str, **subs) -> None:
    """Preview, read the digest, apply: the keying steps as the document writes them."""
    command = set_key(text)
    fills = dict(projects_folder=root, organization_id=org, record_path=rel, **subs)
    rc, out, err = run_text(ws, command, **fills)
    m = DIGEST.search(out)
    assert rc == 0 and m, f"keying preview: exit {rc}: {(out + err).strip()[-300:]}"
    assert owner_lines(root / rel) == [f"{KEY}:"], "the preview wrote the record"
    rc, out, err = run_text(ws, command, ("--apply", "--plan", m.group(1)), **fills)
    assert rc == 0, f"keying apply: exit {rc}: {(out + err).strip()[-300:]}"


def key_person(ws: Path, root: Path, pid: str, name: str, org: str) -> str:
    """Steps 1 and 2 of the queue template: save unkeyed, then key."""
    rel = save_path(keying(), "people", "person_id", pid)
    write(root, rel, person_page(pid, name))
    key_by_text(ws, root, keying(), org, rel, person_id=pid)
    return rel


def id_taken(tmp: Path, text: str, folder: str, slot: str, value: str, page) -> list:
    """org-b's page already has the id org-a's draft would take. The agent's look gives the
    draft another id, and it is saved and keyed there. Had nobody looked, the save step stops.
    After both, org-b's page is byte-identical and still org-b's."""
    ws, root = sandbox(tmp)
    rel = save_path(text, folder, slot, value)
    taken = write(root, rel, keyed(page(value), "org-b"))
    before, p = taken.read_bytes(), []
    mine = drafted_id(text, taken.parent, value)
    expect(p, mine != value, "the draft takes an id that org-b's page already has")
    for pid in dict.fromkeys((mine, value)):
        to = save_path(text, folder, slot, pid)
        if operator_saves(text, root, to, page(pid)):
            key_by_text(ws, root, text, "org-a", to, **{slot: pid})
            expect(p, where(ws, root, to) == (0, "org-a"), f"the draft answers {where(ws, root, to)}")
            expect(p, pid != value, "the save step saves over org-b's page")
    expect(p, taken.read_bytes() == before, "org-b's page is not the page it was")
    expect(p, where(ws, root, rel) == (0, "org-b"), f"org-b's page answers {where(ws, root, rel)}")
    return p


# --------------------------------------------------------------------------- #
# AC-4: the clarification queue and the add-organization tool.
# --------------------------------------------------------------------------- #

@arm
def ac4_template_unassigned_status(tmp: Path) -> list:
    p, text = [], queue_text()
    expect_says(p, "the status flow", section(text, "## Queue items").split("\n|", 1)[0],
                "At two or more organizations a confirmed `add-as-new` passes through `unassigned`, "
                "between `pending` and `confirmed`, until its Person is keyed")
    row = re.search(r"(?m)^\| `status` \|.*$", text)
    expect_says(p, "the status field", row.group(0) if row else "",
                "at two or more organizations also `unassigned`: confirmed and saved, but not yet "
                "keyed to an organization")
    return p


@arm
def ac4_template_keying_command(tmp: Path) -> list:
    p, body = [], keying()
    expect(p, body, f"no section {KEYING!r}")
    found = [c for c in commands(body, "migration-harness.py") if "--set-key" in c]
    expect(p, len(found) == 1, f"{len(found)} --set-key command(s), expected 1")
    expect(p, all("--set-key <organization_id> _pmo/people/<person_id>.md" in c for c in found),
           f"the command does not name the organization and the record: {found}")
    expect(p, not KEY_WITH_VALUE.search(queue_text()), "the template tells someone to hand-write a key")
    return p


@arm
def ac4_operator_runs_every_step(tmp: Path) -> list:
    """Reads sentences: the agent stops at the draft, every step is the operator's, and an
    existing Person is a match only inside its own organization."""
    p = []
    expect_says(p, "the keying section", keying(),
                "No agent creates the record, writes its owner key or adds its roster entry.",
                "The draft goes to the operator with four steps:",
                "All four steps are the operator's. `map-to-existing` names only a Person of the "
                "same organization. A match in another organization is `add-as-new` for this one.")
    return p


@arm
def ac4_person_id_taken(tmp: Path) -> list:
    return id_taken(tmp, keying(), "people", "person_id", PERSON_ID,
                    lambda pid: person_page(pid, PERSON_NAME))


@arm
def ac4_disposition_names_org(tmp: Path) -> list:
    row, p = re.search(r"(?m)^\| `proposed_disposition` \|.*$", queue_text()), []
    expect_says(p, "the disposition field", row.group(0) if row else "",
                "At two or more organizations, `add-as-new <organization_id>` names the "
                "organization the new Person belongs to")
    return p


@arm
def ac4_queue_held_unassigned(tmp: Path) -> list:
    """Regression only: a drafted Person saved unkeyed belongs to no organization."""
    ws, root = sandbox(tmp)
    rel = f"_pmo/people/{PERSON_ID}.md"
    write(root, rel, person_page(PERSON_ID, PERSON_NAME))
    got, control = where(ws, root, rel), where(ws, root, "_pmo/people/person-org-a-operator.md")
    p = []
    expect(p, got[0] == 11, f"an unkeyed Person answers {got}, expected 11")
    expect(p, control == (0, "org-a"), f"control: the keyed operator Person answers {control}")
    return p


@arm
def ac4_queue_keyed_via_harness(tmp: Path) -> list:
    ws, root = sandbox(tmp)
    rel = key_person(ws, root, PERSON_ID, PERSON_NAME, "org-a")
    p = []
    expect(p, owner_lines(root / rel) == [f"{KEY}: org-a"], f"owner lines {owner_lines(root / rel)}")
    expect(p, where(ws, root, rel) == (0, "org-a"), f"per-path answers {where(ws, root, rel)}")
    return p


@arm
def ac4_one_record_per_org(tmp: Path) -> list:
    ws, root = sandbox(tmp)
    ids = {"org-a": "person-sample-a", "org-b": "person-sample-b"}
    rels = {org: key_person(ws, root, pid, PERSON_NAME, org) for org, pid in ids.items()}
    p = []
    expect_says(p, "the keying section", keying(),
                "With two or more Organization records, a confirmed `add-as-new` creates one Person "
                "record per organization the person works in, each with its own `person_id`, never "
                "linked to the others.")
    for org, other in (("org-a", "org-b"), ("org-b", "org-a")):
        expect(p, where(ws, root, rels[org]) == (0, org), f"{org}: {where(ws, root, rels[org])}")
        expect(p, ids[other] not in (root / rels[org]).read_text(encoding="utf-8"),
               f"{org}'s record names {other}'s")
    return p


def add_client(ws: Path, root: Path) -> tuple:
    """(preview, apply) output of the add-organization tool adding one client, on a tree
    that also holds an unkeyed Person."""
    write(root, f"_pmo/people/{PERSON_ID}.md", person_page(PERSON_ID, PERSON_NAME))
    spec = {"spec_version": 1, "organizations": [{
        "organization_id": "org-c", "organization_name": "Sample Client", "relationship": "client",
        "protection": [{"kind": "name", "value": "Sample Client", "confidence": "high"}],
        "operator_person": {"person_id": "person-org-c-operator", "full_name": "Operator Sample",
                            "primary_role": "Program manager"}}]}
    path = write(ws, "inst/spec.json", json.dumps(spec))
    rc, out, err = run(ws, ADD_ORG, "--root", root, "--spec", path)
    m = DIGEST.search(out)
    assert m, f"add-organization preview: exit {rc}: {(out + err).strip()[-300:]}"
    _rc, aout, aerr = run(ws, ADD_ORG, "--root", root, "--spec", path, "--apply", "--plan", m.group(1))
    return out, aout + aerr


@arm
def ac4_addorg_keyed(tmp: Path) -> list:
    """Regression only: the tool keys the operator Person it creates."""
    ws, root = sandbox(tmp)
    add_client(ws, root)
    rel = "_pmo/people/person-org-c-operator.md"
    if not (root / rel).is_file():
        return ["the tool created no operator Person"]
    got = where(ws, root, rel)
    return [] if got == (0, "org-c") else [f"the new operator Person answers {got}"]


@arm
def ac4_addorg_report_unassigned(tmp: Path) -> list:
    """Regression only: the tool's report lists a Person no organization owns."""
    ws, root = sandbox(tmp)
    out, _applied = add_client(ws, root)
    p = []
    expect(p, re.search(rf"(?m)^  - _pmo/people/{PERSON_ID}\.md \(Person\b", out),
           "the unkeyed Person is not listed")
    expect(p, not re.search(r"(?m)^  - _pmo/people/person-org-a-operator\.md", out),
           "control: a keyed Person is listed")
    return p


# --------------------------------------------------------------------------- #
# FM-1: the four keying steps end in the organization's protection block.
# --------------------------------------------------------------------------- #

def generator_commands() -> list:
    return commands(keying(), "generate-protection-needles.py")


def roster(ws: Path, *ids) -> None:
    lines = ["people:"]
    for pid in ids:
        lines += [f"  - person_id: {pid}"] + [
            f'    {f}: {{ value: "{PERSON_NAME}", source: operator, last_verified: "2026-07-01" }}'
            for f in ("preferred_name", "name_spelling")]
    write(ws, "inst/roster.yaml", "\n".join(lines) + "\n")


def blocks_with(ws: Path, value: str) -> list:
    """(organization, confidence) of every block of the list on disk that holds value."""
    path, here, out = ws / "inst" / "needles.txt", None, []
    for line in (path.read_text(encoding="utf-8") if path.is_file() else "").splitlines():
        m = re.match(r"^# protection: organization=(\S+) confidence=(\S+)$", line)
        if m:
            here = m.groups()
        elif line == value:
            out.append(here)
    return out


def unassigned_row(out: str) -> bool:
    return bool(re.search(rf"(?m)^\s*UNASSIGNED person_id={PERSON_ID}\s*$", out))


@arm
def fm1_template_four_steps(tmp: Path) -> list:
    p, body = [], keying()
    steps = re.findall(r"(?ms)^(\d)\. (.*?)(?=^\d\. |^\n(?=\S)|\Z)", body)
    expect(p, [n for n, _t in steps] == ["1", "2", "3", "4"], f"steps {[n for n, _t in steps]}")
    if p:
        return p
    text = [t for _n, t in steps]
    expect_says(p, "step 1", text[0],
                f"Save the drafted page as `_pmo/people/<person_id>.md`, {EMPTY_KEY_LINE}.", TAKEN_SAVE,
                "The row's status reads `unassigned`: the Person is held, excluded from every "
                "organization's output, and reported here.")
    expect(p, "--set-key" in text[1], "step 2 is not the keying")
    expect(p, text[2].startswith("Add the person's entry to the people roster under the same `person_id`"),
           "step 3 is not the roster entry")
    base = "python3 core/deploy/generate-protection-needles.py"
    expect(p, commands(text[3], "generate-protection-needles.py") == [base, f"{base} --apply", f"{base} --check"],
           f"step 4 runs {commands(text[3], 'generate-protection-needles.py')}")
    done = text[3].find("`confirmed`")
    expect(p, done > text[3].find("must exit 0") > 0, "`confirmed` does not wait for --check to exit 0")
    expect(p, not any("`confirmed`" in t for t in text[:3]), "an earlier step already says `confirmed`")
    return p


@arm
def fm1_keyed_person_in_org_block(tmp: Path) -> list:
    ws, root = sandbox(tmp)
    key_person(ws, root, PERSON_ID, PERSON_NAME, "org-a")
    roster(ws, PERSON_ID)
    found = generator_commands()
    assert len(found) == 3, f"{len(found)} generator command(s) stated, expected 3"
    p = []
    rc, out, err = run_text(ws, found[0])
    expect(p, rc in (0, 1) and not unassigned_row(out), f"preview exit {rc}: {(out + err)[-300:]}")
    rc, out, err = run_text(ws, found[1])
    expect(p, blocks_with(ws, PERSON_NAME) == [("org-a", "high")],
           f"after --apply (exit {rc}) the name is in {blocks_with(ws, PERSON_NAME)}: {(out + err)[-200:]}")
    rc, out, err = run_text(ws, found[2])
    expect(p, rc == 0, f"--check exit {rc}: {(out + err)[-300:]}")
    return p


@arm
def fm1_unkeyed_person_reported(tmp: Path) -> list:
    """Sensitivity for the preview row: without step 2 the preview names the Person."""
    ws, root = sandbox(tmp)
    write(root, f"_pmo/people/{PERSON_ID}.md", person_page(PERSON_ID, PERSON_NAME))
    roster(ws, PERSON_ID)
    _rc, out, err = run_text(ws, "python3 core/deploy/generate-protection-needles.py")
    return [] if unassigned_row(out) else [f"no UNASSIGNED row: {(out + err)[-300:]}"]


@arm
def fm1_control_no_roster_entry(tmp: Path) -> list:
    """Without step 3 the name is protected nowhere, whatever --check answers."""
    ws, root = sandbox(tmp)
    key_person(ws, root, PERSON_ID, PERSON_NAME, "org-a")
    roster(ws)
    run_text(ws, "python3 core/deploy/generate-protection-needles.py --apply")
    p = []
    expect(p, (ws / "inst" / "needles.txt").is_file(), "no list was written")
    expect(p, blocks_with(ws, PERSON_NAME) == [], f"the name is in {blocks_with(ws, PERSON_NAME)}")
    return p


@arm
def fm1_control_no_regeneration(tmp: Path) -> list:
    """Without step 4 the list on disk does not carry the name, though a preview places it."""
    ws, root = sandbox(tmp)
    roster(ws)
    base = "python3 core/deploy/generate-protection-needles.py"
    run_text(ws, f"{base} --apply")
    p = []
    expect(p, blocks_with(ws, "Organization A") == [("org-a", "high")], "no baseline list")
    key_person(ws, root, PERSON_ID, PERSON_NAME, "org-a")
    roster(ws, PERSON_ID)
    expect(p, blocks_with(ws, PERSON_NAME) == [], "the list changed with no generator run")
    _rc, out, err = run_text(ws, base)
    expect(p, not unassigned_row(out), f"the preview does not place the Person: {(out + err)[-200:]}")
    run_text(ws, f"{base} --apply")
    expect(p, blocks_with(ws, PERSON_NAME) == [("org-a", "high")], "control: regenerating adds it")
    return p


# --------------------------------------------------------------------------- #
# FM-4: System and Vendor pages, and the other hand-offs.
# --------------------------------------------------------------------------- #

@arm
def fm4_step2b_handoff_present(tmp: Path) -> list:
    p, item = [], step2b_item(5)
    expect_says(p, "item 5", item,
                "5. **With two or more organizations, never create a System or Vendor page.** A System "
                "or Vendor the project names that has no page of the served organization is not "
                "created by this skill, and this skill never writes `owner_org_id`: only the "
                "migration harness writes it.",
                f"Draft the page from its entity-page template, {EMPTY_KEY_LINE}.", TAKEN_DRAFT,
                "Present the draft in the run summary, and hand the operator two steps:", TAKEN_SAVE)
    found = [c for c in commands(item, "migration-harness.py") if "--set-key" in c]
    expect(p, len(found) == 1, f"{len(found)} --set-key command(s), expected 1")
    expect(p, not KEY_WITH_VALUE.search(initiator()), "the skill tells someone to hand-write a key")
    expect_says(p, "item 4", step2b_item(4),
                "with two or more organizations, a System or Vendor page is drafted under item 5, "
                "never written by this skill.")
    expect_says(p, "Step 8", section(initiator(), "### Step 8:"),
                "with two or more organizations, the System and Vendor pages handed to the operator "
                "to create and key (Step 2b item 5), by count")
    return p


@arm
def fm4_d5_follows_step2b(tmp: Path) -> list:
    p = []
    expect_says(p, "Step D5", section(initiator(), "### Step D5:"),
                "**With two or more organizations, never create a System or Vendor page.** An "
                "extracted System or Vendor with no page of the served organization follows Mode A "
                "Step 2b item 5: draft it and hand the operator its two steps. D6 leaves its row "
                "inline until the page exists and is keyed, and D8 reports it as a target state not "
                "reached, its reason the pending create-and-key.")
    return p


def _page_keyed(tmp: Path, folder: str, slot: str, value: str, page: str) -> list:
    ws, root = sandbox(tmp)
    item, p = step2b_item(5), []
    rel = save_path(item, folder, slot, value)
    write(root, rel, page)
    expect(p, where(ws, root, rel)[0] == 11, f"unkeyed: per-path answers {where(ws, root, rel)}")
    key_by_text(ws, root, item, "org-a", rel)
    expect(p, owner_lines(root / rel) == [f"{KEY}: org-a"], f"owner lines {owner_lines(root / rel)}")
    expect(p, where(ws, root, rel) == (0, "org-a"), f"keyed: per-path answers {where(ws, root, rel)}")
    return p


def system_page(sid: str) -> str:
    return fill("system-entity-template.md", SYSTEM_ID=sid, SYSTEM_NAME="Sample System",
                OWNER_PERSON_ID="person-org-a-operator")


def vendor_page(vid: str) -> str:
    return fill("vendor-entity-template.md", VENDOR_ID=vid, VENDOR_NAME="Sample Vendor",
                VENDOR_CATEGORY="vendor", CONTACT_PERSON_ID="person-org-a-operator")


@arm
def fm4_system_keyed_via_harness(tmp: Path) -> list:
    return _page_keyed(tmp, "systems", "system_id", "sys-sample", system_page("sys-sample"))


@arm
def fm4_vendor_keyed_via_harness(tmp: Path) -> list:
    return _page_keyed(tmp, "vendors", "vendor_id", "ven-sample", vendor_page("ven-sample"))


@arm
def fm4_system_id_taken(tmp: Path) -> list:
    return id_taken(tmp, step2b_item(5), "systems", "system_id", "sys-sample", system_page)


@arm
def fm4_vendor_id_taken(tmp: Path) -> list:
    return id_taken(tmp, step2b_item(5), "vendors", "vendor_id", "ven-sample", vendor_page)


@arm
def fm4_one_org_unchanged(tmp: Path) -> list:
    ws, root = sandbox(tmp)
    two = run(ws, PER_RUN, "--root", root, "--json")
    for rel in ("_config/org-b.md", "_config/port-b", "proj-b", "_pmo/people/person-org-b-operator.md"):
        target = root / rel
        shutil.rmtree(target) if target.is_dir() else target.unlink()
    one = run(ws, PER_RUN, "--root", root, "--json")
    p = []
    expect(p, two[0] == 30, f"control: two organizations answer {two[0]}, expected 30")
    expect(p, one[0] == 0 and json.loads(one[1]).get("rung") == "inert", f"one organization: {one[:2]}")
    expect(p, "With zero or one organization this item does not apply, and item 4 governs."
           in " ".join(step2b_item(5).split()), "item 5 does not say it is inert at one organization")
    expect(p, "With zero or one organization this section does not apply." in " ".join(keying().split()),
           "the keying section does not say it is inert at one organization")
    return p


@arm
def fm4_schema_handoffs(tmp: Path) -> list:
    """Reads sentences: M2, S2 and S3 of the project schema's protocols."""
    p, text = [], PROJECT_SCHEMA.read_text(encoding="utf-8")
    two_steps = "keys it to its organization with the two steps `project-initiator` Step 2b item 5 states"
    for name, *rules in (
            ("M2", "with two or more organizations, a System or Vendor with no page of the served "
                   "organization is drafted for the operator to create and key, never written by the "
                   "executor (`project-initiator` Step 2b item 5)."),
            ("S2", "With two or more organizations the executor stops at the draft: the operator saves "
                   f"the Portfolio record unkeyed and {two_steps}, using the record's own path."),
            ("S3", "With two or more organizations the operator has one Person record per organization "
                   "(`core/ADRs/ADR-245-organization-boundary.md`, Decision item 5), and the executor "
                   f"stops at the draft: the operator saves each record unkeyed and {two_steps}.",
                   "A Person the add-organization tool already created is not drafted again.")):
        m = re.search(rf"(?m)^- \*\*{name} — .*$", text)
        body = m.group(0) if m else ""
        expect_says(p, name, body, *rules)
        expect(p, not KEY_WITH_VALUE.search(body), f"{name} tells someone to hand-write a key")
    return p


@arm
def fm4_seeded_portfolio_keyed(tmp: Path) -> list:
    """S2's hand-off, run: a Portfolio record saved unkeyed, then keyed by the same command."""
    ws, root = sandbox(tmp)
    rel = "_config/port-c/portfolio-record.md"
    write(root, rel, "---\nid: port-c\nentity_type: Portfolio\nlifecycle_state: active\n"
                     f"portfolio_id: port-c\n{KEY}:\n---\n# Portfolio record (test)\n")

    def served() -> list:
        rc, out, _err = run(ws, PER_RUN, "--root", root, "--org", "org-a", "--json")
        return json.loads(out).get("portfolios", []) if rc == 0 else [f"exit {rc}"]

    p = []
    expect(p, "port-c" not in served() and "port-a" in served(), f"before keying, org-a serves {served()}")
    key_by_text(ws, root, step2b_item(5), "org-a", rel)
    expect(p, {"port-a", "port-c"} <= set(served()), f"after keying, org-a serves {served()}")
    return p


@arm
def fm4_portfolio_move_two_acts(tmp: Path) -> list:
    """Reads sentences: a move to another organization's portfolio is the operator's."""
    m = re.search(r"(?m)^- \*\*Portfolio move\.\*\*.*$", initiator())
    body, p = (m.group(0) if m else ""), []
    expect_says(p, "the Portfolio move", body,
                "With two or more organizations these steps serve only a move between two portfolios "
                "of the served organization, both in the answer's `portfolios` (§ Which organization "
                "this run serves).",
                "A move to a portfolio of another organization is two acts the operator runs, never an "
                "edit of `portfolio_id` (`core/ADRs/ADR-245-organization-boundary.md`, Decision item "
                "6): change nothing, and report the project, its portfolio and the requested one. The "
                "migration harness refuses this move, so hand over the move itself, not a command.")
    expect(p, "change `portfolio_id` in its `PROJECT.md`" in body, "control: the move's own steps are gone")
    return p


def main(argv: list) -> int:
    names = {fn.__name__ for fn in ARMS}
    unknown = [a for a in argv if a not in names]
    if unknown:
        print(f"unknown arm(s): {', '.join(unknown)}")
        return 2
    passed = failed = 0
    for fn in ARMS:
        if argv and fn.__name__ not in argv:
            continue
        with tempfile.TemporaryDirectory(prefix="person-keying-") as raw:
            try:
                problems = fn(Path(raw).resolve())
            except AssertionError as exc:
                problems = [str(exc) or "assertion failed"]
            except Exception as exc:                       # an arm that breaks is a failure
                problems = [f"{type(exc).__name__}: {exc}"]
        if problems:
            failed += 1
            print(f"FAIL {fn.__name__}: {' | '.join(problems)}")
        else:
            passed += 1
            print(f"PASS {fn.__name__}")
    print(f"Total: {passed + failed}  PASS: {passed}  FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
