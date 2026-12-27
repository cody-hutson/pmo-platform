#!/usr/bin/env python3
"""test_build_handoff_index.py — drives build-handoff-index.py's CLI end to end.

Every arm works on a temp copy of the committed two-organization composer fixture, placed at
<tmp>/ws/projects; `owned_paths` is added to the copy only. An arm asserts a behaviour and,
beside it, runs planted copies of the tool (one clause changed each), which must break that
behaviour: an arm whose planted copy still passes FAILs. What the arms hold:

  * homes: a listed handoff resolves to its own organization at rung owned-paths, before the
    folder exists too, and an organization with no entry under projects/ is listed with no
    handoff home (home); each path the index lists agrees with the path resolver's own CLI
    (r1_parity); a refused home stops the tool and is never named where it must not be
    (refused_home);
  * the index: one row per organization chain, sorted, with no served organization and no
    time in it (index); --check, and repeated --apply (check, idempotent);
  * the state decides, never the caller: fewer than two organizations (inert); an active
    organization without a home, so SESSION_STATE.md stays the shared handoff and that
    organization is named (shared); every one homed and the split not run (unsplit);
    and after the split (served, served_no_home, served_passthrough);
  * an index left behind when fewer than two organizations are counted is never taken for a
    handoff: every mode refuses and writes nothing (index_left_behind), any other file is
    answered as before (one_organization_as_before), and the refusal's own words lead back to
    a workspace that works, each way (the_way_back, no_handoff_yet);
  * the split: previewed, archived, never over an existing handoff, and refused while the
    file mentions a project of another organization, however it writes the name (split,
    split_by_project, split_by_written_form, split_refusals), and undone when the index
    cannot be written (split_write_fails);
  * no name a plain search finds is missed: two thousand drawn names, with percent signs and
    character codes in them, are each found where the text has them as recorded
    (every_recorded_name_is_found), and a superscript, fraction or circled number that touches
    a name does not hide it (a_raised_number_beside_a_name);
  * the seams: the same organizations as the per-run resolver, a missing composer binding as
    exit 2 (org_set_parity), and a child exit outside the per-run resolver's set as exit 2,
    never as "stale" (child_exit);
  * the read order: a reader that does only what the charter's **Session start** line says
    reads the index and the served organization's handoff, and no other's (reader);
  * the option below writes nothing in the workspace it is given (deployed_writes_nothing).

With `--deployed <workspace>` it runs the reader alone, on that workspace's composed CLAUDE.md.
It only reads the workspace: the fixture is built in a temp folder. The install suite calls it on
its sandbox.

Synthetic values only. Every subprocess runs with PMO_*, CLAUDE_WORKSPACE_ROOT and CLAUDECODE
removed and sandboxed leak-risk paths set. Stdlib-only; Python 3.9 floor. Prints PASS <arm> or
FAIL <arm>: <diagnostic>, and exits 1 on any failure. Run it directly:

    python3 core/deploy/tools/tests/test_build_handoff_index.py
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unicodedata
from pathlib import Path
from unittest import mock

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
TOOL = TOOLS_DIR / "build-handoff-index.py"
RUN_RESOLVER = TOOLS_DIR / "resolve-run-organization.py"
PATH_RESOLVER = TOOLS_DIR / "resolve-path-organization.py"
FIXTURE = TESTS_DIR / "fixtures" / "portfolio-composer-two-organization"
CHARTER = TOOLS_DIR.parents[1] / "CLAUDE.md.template"
TOOL_FILES = (TOOL.name, RUN_RESOLVER.name, PATH_RESOLVER.name, "compose-portfolio.py",
              "_frontmatter.py")
STATE = "projects/_config/SESSION_STATE.md"
READ_IT = "read the file yourself too before --apply"
HANDOFF_A, HANDOFF_B = "projects/org-a/_config/HANDOFF.md", "projects/org-b/_config/HANDOFF.md"
BODY_A = "# Session state\n\nLast Updated: 2026-07-01 (Wednesday)\n\n## Project A\n\nproj-a: next step.\n"
NO_PROJECT = "# Session state\n\nNo project is named here.\n"
ARMS = []


def arm(fn):
    ARMS.append(fn)
    return fn


def expect(problems: list, cond, msg: str) -> None:
    if not cond:
        problems.append(msg)


def write(ws: Path, rel: str, text: str) -> Path:
    path = ws / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def edit_record(ws: Path, oid: str, *, owned=None, state=None, supersedes=None) -> None:
    path = ws / "projects" / "_config" / f"{oid}.md"
    text = path.read_text(encoding="utf-8")
    if state:
        text = re.sub(r"^lifecycle_state: .*$", f"lifecycle_state: {state}", text, count=1,
                      flags=re.M)
    extra = "".join([f"supersedes: {supersedes}\n" if supersedes else "",
                     "owned_paths:\n" + "".join(f'  - "{o}"\n' for o in owned) if owned else ""])
    path.write_text(text.replace(f"organization_id: {oid}\n", f"organization_id: {oid}\n" + extra, 1),
                    encoding="utf-8")


def add_org(ws: Path, oid: str, **kw) -> None:
    src = (FIXTURE / "_config" / "org-b.md").read_text(encoding="utf-8")
    write(ws, f"projects/_config/{oid}.md", src.replace("org-b", oid))
    edit_record(ws, oid, **kw)


def seed(ws: Path, a=("projects/org-a",), b=("projects/org-b",)) -> None:
    """The two-organization fixture in `ws`'s projects folder, with `a`/`b` as owned_paths."""
    shutil.copytree(FIXTURE, ws / "projects", dirs_exist_ok=True)
    (ws / "inst").mkdir(exist_ok=True)
    for oid, owned in (("org-a", a), ("org-b", b)):
        edit_record(ws, oid, owned=owned)


def workspace(tmp: Path, name: str, *, a=("projects/org-a",), b=("projects/org-b",),
              state=None, orgs=2) -> Path:
    """A fixture copy; `a`/`b` are the two organizations' owned_paths, `state` the text of
    SESSION_STATE.md (None leaves it absent), `orgs` how many Organization records stay."""
    ws = (tmp / name / "ws").resolve()
    seed(ws, a, b)
    for oid in ("org-b", "org-a")[:2 - orgs]:
        (ws / "projects" / "_config" / f"{oid}.md").unlink()
    if orgs < 2:
        for port in ("port-a", "port-b"):
            path = ws / "projects" / "_config" / port / "portfolio-record.md"
            path.write_text(re.sub(r"^owner_org_id: .*\n", "", path.read_text(encoding="utf-8"),
                                   flags=re.M), encoding="utf-8")
    if state is not None:
        write(ws, STATE, state)
    return ws


def split_workspace(tmp: Path, name: str, **kw) -> Path:
    ws = workspace(tmp, name, **kw)
    write_handoffs(ws)
    return ws


def write_handoffs(ws: Path) -> None:
    """Write the index; each organization's handoff holds a sentinel."""
    rc, _out, err = run(ws, "--apply")
    if rc != 0:
        raise AssertionError(f"could not write the index: exit {rc} {err.strip()}")
    write(ws, HANDOFF_A, "SENTINEL-A\n")
    write(ws, HANDOFF_B, "SENTINEL-B\n")


def env_for(ws: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("PMO_") and k not in ("CLAUDE_WORKSPACE_ROOT", "CLAUDECODE")}
    env["PMO_LOCALIZED_NEEDLES"] = str(ws / "inst" / "needles.txt")
    env["PMO_PEOPLE_ROSTER"] = str(ws / "inst" / "roster.yaml")
    return env


def run(ws: Path, *args, tool: Path = TOOL) -> tuple:
    env = env_for(ws)
    cmd = [sys.executable, str(tool)] + [str(a) for a in args] + ["--root", str(ws / "projects")]
    if tool.name != RUN_RESOLVER.name:
        cmd += ["--workspace-root", str(ws)]
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=120)
    return proc.returncode, proc.stdout, proc.stderr


def planted(tmp: Path, *edits, name: str = TOOL.name) -> Path:
    """The tool in a copy of the tools folder, with each (old, new) applied to `name` (or
    `name` replaced whole by a single string). An anchor that is gone fails the arm."""
    tools = tmp / f"planted-{len(list(tmp.glob('planted-*')))}" / "deploy" / "tools"
    tools.mkdir(parents=True)
    for rel in TOOL_FILES:
        shutil.copy2(TOOLS_DIR / rel, tools / rel)
    shutil.copy2(TOOLS_DIR.parent / "lib-instance-path.sh", tools.parent / "lib-instance-path.sh")
    text = (tools / name).read_text(encoding="utf-8")
    for change in edits:
        if isinstance(change, str):
            text = change
            continue
        if text.count(change[0]) != 1:
            raise AssertionError(f"planted edit: {text.count(change[0])} matches for {change[0]!r}")
        text = text.replace(*change)
    (tools / name).write_text(text, encoding="utf-8")
    return tools / TOOL.name


def digest(ws: Path) -> str:
    h = hashlib.sha256()
    for path in sorted((ws / "projects").rglob("*")):
        h.update(path.relative_to(ws).as_posix().encode())
        if path.is_file():
            h.update(path.read_bytes())
    return h.hexdigest()


def rows(text: str) -> list:
    """The index's table rows as cell lists, header and rule excluded."""
    table = [[c.strip() for c in line.strip().strip("|").split("|")]
             for line in text.splitlines() if line.startswith("|")]
    return table[2:]


def same(p: list, label: str, got, want) -> None:
    expect(p, got == want, f"{label}: {got!r}, want {want!r}")


def breaks(p: list, label: str, got, want) -> None:
    expect(p, got != want, f"sensitivity: the planted copy still gives {want!r} for {label}")


# --------------------------------------------------------------------------- #
# Homes and the index.
# --------------------------------------------------------------------------- #

@arm
def home(tmp: Path) -> list:
    p = []
    ws = workspace(tmp, "one-home", b=("work/org-b",))
    before = digest(ws)
    want = [["org-a", "active", HANDOFF_A], ["org-b", "active", "no handoff home"]]
    rc, out, err = run(ws)
    same(p, "rows", (rc, rows(out)), (0, want))
    expect(p, not (ws / "projects" / "org-a").exists() and digest(ws) == before,
           "printing the index changed the workspace")
    rc, out, _e = run(ws, ws / HANDOFF_A, tool=PATH_RESOLVER)
    same(p, "the path resolver on the listed handoff", (rc, out.rstrip("\n").split("\t")),
         (0, ["resolved", "-", "org-a", "active", "owned-paths"]))
    rc, out, _e = run(ws, ws / HANDOFF_B, tool=PATH_RESOLVER)
    same(p, "control: an organization with no home owns no such path", (rc, out.split("\t")[0]),
         (10, "neutral"))
    bad = planted(tmp, ('path = home / cp.CONFIG_DIRNAME / HANDOFF_NAME',
                        'path = self.root / cp.CONFIG_DIRNAME / oid / HANDOFF_NAME'))
    breaks(p, "a handoff outside the home", run(ws, tool=bad)[0], 0)
    return p


@arm
def index(tmp: Path) -> list:
    p = []
    ws = split_workspace(tmp, "index")
    add_org(ws, "org-c", state="closed", owned=("projects/org-c",))
    add_org(ws, "org-d", owned=("projects/org-d",), supersedes="org-c")
    add_org(ws, "org-e", state="archived")
    want = [["org-a", "active", HANDOFF_A], ["org-b", "active", HANDOFF_B],
            ["org-d", "active", "projects/org-d/_config/HANDOFF.md"],
            ["org-e", "archived", "no handoff home"]]
    rc, out, _e = run(ws)
    same(p, "one row per chain, sorted", (rc, rows(out)), (0, want))
    head = [line for line in out.splitlines() if line.startswith("|")][0]
    same(p, "columns", head, "| Organization | Lifecycle | Handoff file |")
    expect(p, not re.search(r"\d{4}-\d{2}-\d{2}|\d{2}:\d{2}", out), "the index holds a time")
    run(ws, "--apply")
    first = (ws / STATE).read_bytes()
    for args in (("--org", "org-a"), ("--org", "org-b"), ()):
        run(ws, "--served", *args)
        same(p, f"index bytes after --served {args}", (ws / STATE).read_bytes(), first)
        same(p, f"index text after --served {args}", run(ws)[1].encode(), first)
    bad = planted(tmp, ('        return 0, path', '        write_atomic(self.state_file, '
                        'self.index_text() + "served: " + org + "\\n")\n        return 0, path'))
    run(ws, "--served", "--org", "org-a", tool=bad)
    breaks(p, "a stored served organization", (ws / STATE).read_bytes(), first)
    return p


@arm
def r1_parity(tmp: Path) -> list:
    p = []
    ws = split_workspace(tmp, "parity", a=("work/org-a", "projects/area/org-a"))
    listed = rows((ws / STATE).read_text(encoding="utf-8"))
    same(p, "listed", [r[2] for r in listed], ["projects/area/org-a/_config/HANDOFF.md", HANDOFF_B])
    for oid, _state, rel in listed:
        rc, out, _e = run(ws, ws / rel, "--json", tool=PATH_RESOLVER)
        got = json.loads(out)
        same(p, f"{oid}: the path resolver", (rc, got["rung"], got["organization_id"]),
             (0, "owned-paths", oid))
    # A handoff whose own key names another organization is not that organization's.
    write(ws, HANDOFF_B, "---\nowner_org_id: org-a\n---\nmoved\n")
    rc, out, err = run(ws)
    same(p, "a handoff keyed to another organization", (rc, out), (2, ""))
    bad = planted(tmp, ('if (res.cls, res.rung, res.organization_id) != '
                        '("resolved", "owned-paths", oid):', "if False:"))
    breaks(p, "a handoff keyed to another organization", run(ws, tool=bad)[0], 2)
    return p


@arm
def refused_home(tmp: Path) -> list:
    p = []
    ws = workspace(tmp, "refused", b=("projects/_config",), state=BODY_A)
    before = digest(ws)
    for mode in ((), ("--check",), ("--apply",), ("--served", "--org", "org-a"),
                 ("--split-to", "org-a"), ("--split-to", "org-a", "--apply")):
        rc, out, err = run(ws, *mode)
        same(p, f"{mode or 'default'}: exit", rc, 2)
        expect(p, "program-config" in err, f"{mode or 'default'}: no reason in {err!r}")
        named = "org-b" in out + err
        expect(p, named == (mode[:1] not in (("--check",), ("--served",))),
               f"{mode or 'default'}: organization named: {named}")
    same(p, "the workspace after six refusals", digest(ws), before)
    # Once the index exists, another organization's refused home does not stop a session.
    ws = split_workspace(tmp, "refused-later")
    text = (ws / "projects/_config/org-b.md").read_text(encoding="utf-8")
    write(ws, "projects/_config/org-b.md", text.replace('"projects/org-b"', '"projects"'))
    same(p, "org-a's session", run(ws, "--served", "--org", "org-a")[0], 2)
    write(ws, "projects/_config/org-b.md", text.replace('"projects/org-b"', '"projects/_config"'))
    same(p, "org-a's session, org-b's home refused",
         run(ws, "--served", "--org", "org-a")[:2], (0, HANDOFF_A + "\n"))
    same(p, "org-b's own session", run(ws, "--served", "--org", "org-b")[:2], (2, ""))
    return p


@arm
def check(tmp: Path) -> list:
    p = []
    ws = split_workspace(tmp, "check")

    def state(tool=TOOL):
        rc, out, err = run(ws, "--check", tool=tool)
        expect(p, not re.search(r"org-[ab]\b", out + err), f"--check names an organization: "
                                                           f"{out + err!r}")
        return rc
    same(p, "current", state(), 0)
    text = (ws / STATE).read_text(encoding="utf-8")
    write(ws, STATE, text + " ")
    same(p, "one byte more", state(), 1)
    bad = planted(tmp, ("current = self.state_file.read_bytes() == text.encode(\"utf-8\")",
                        "current = True"))
    breaks(p, "one byte more", state(bad), 1)
    (ws / STATE).unlink()
    same(p, "no file yet", state(), 1)
    write(ws, STATE, text)
    edit_record(ws, "org-b", state="closed")
    same(p, "a lifecycle change", state(), 1)
    return p


@arm
def idempotent(tmp: Path) -> list:
    p = []
    ws = workspace(tmp, "idempotent")
    same(p, "first --apply", run(ws, "--apply")[0], 0)
    first, tree = (ws / STATE).read_bytes(), digest(ws)
    same(p, "second --apply", run(ws, "--apply")[0], 0)
    same(p, "bytes", (ws / STATE).read_bytes(), first)
    same(p, "tree, so no temporary file is left", digest(ws), tree)
    edit_record(ws, "org-b", state="closed")
    run(ws, "--apply")
    same(p, "control: a changed record changes the index", (ws / STATE).read_bytes() != first, True)
    same(p, "--check after it", run(ws, "--check")[0], 0)
    return p


# --------------------------------------------------------------------------- #
# The four states, and --served in each.
# --------------------------------------------------------------------------- #

@arm
def inert(tmp: Path) -> list:
    """Zero organizations (the per-run resolver exits 10) and one (it exits 0): the same."""
    p = []
    for n in (0, 1):
        ws = workspace(tmp, f"orgs-{n}", orgs=n, state=BODY_A)
        same(p, f"{n}: control, the per-run resolver", run(ws, tool=RUN_RESOLVER)[0], 0 if n else 10)
        before = digest(ws)
        same(p, f"{n}: --served", run(ws, "--served")[:2], (0, STATE + "\n"))
        same(p, f"{n}: --served, an id no record carries",
             run(ws, "--served", "--org", "org-x")[:2], (13, ""))
        same(p, f"{n}: default prints no index", run(ws)[:2], (0, ""))
        same(p, f"{n}: --check", run(ws, "--check")[0], 0)
        same(p, f"{n}: --apply", run(ws, "--apply")[0], 0)
        same(p, f"{n}: --split-to", run(ws, "--split-to", "org-a", "--apply")[0], 2)
        same(p, f"{n}: the workspace is unchanged", digest(ws), before)
        bad = planted(tmp, ('if answer.get("rung") == "inert":', 'if code == 0 and answer.get("rung") == "inert":'))
        if n == 0:
            breaks(p, "0: --served, read by exit code", run(ws, "--served", tool=bad)[:2],
                   (0, STATE + "\n"))
    bad = planted(tmp, ('nothing written; {STATE_NAME} is the handoff")\n            return EXIT_OK',
                        'nothing written; {STATE_NAME} is the handoff")'))
    run(ws, "--apply", tool=bad)
    breaks(p, "1: --apply writes no index", digest(ws), before)
    return p


# What the tool says when SESSION_STATE.md is the index and fewer than two organizations are
# counted, held whole: what is wrong, that nothing was written, and every way out.
GOING_BACK = "Going back to one organization after the split"
LEFT_BEHIND = (
    "build-handoff-index: SESSION_STATE.md is still the index of several organizations' handoffs, "
    "but fewer than two organizations are counted, so it is no handoff and none can be named. "
    "Nothing was written. Either an Organization record under _config/ is missing or cannot be "
    "read: put it right, then run this again. Or the workspace went back to one organization, by a "
    "rollback or because one record supersedes the other. If that organization has a handoff, move "
    "it over SESSION_STATE.md, whose table says where it is, so that it takes the index's place. If "
    "it has none yet, move SESSION_STATE.md itself out of the projects folder. The steps are in "
    f'docs/organizations.md, "{GOING_BACK}"\n')
EVERY_MODE = ((), ("--check",), ("--apply",), ("--split-to", "org-a"),
              ("--split-to", "org-a", "--apply"), ("--served",), ("--served", "--org", "org-a"),
              ("--served", "--org", "org-b"), ("--served", "--project", "proj-b"))


def left_behind(tmp: Path, name: str, *deleted, superseded=False) -> Path:
    """A split workspace that then counts fewer than two organizations: the records in
    `deleted` are gone, or org-b's record supersedes org-a's."""
    ws = split_workspace(tmp, name)
    for oid in deleted:
        (ws / "projects/_config" / f"{oid}.md").unlink()
    if superseded:
        edit_record(ws, "org-b", supersedes="org-a")
    return ws


@arm
def index_left_behind(tmp: Path) -> list:
    """After the split, with fewer than two organizations counted, SESSION_STATE.md is the index
    and no handoff. Every mode refuses in the same words, whatever is named, and writes nothing."""
    p = []
    ws = split_workspace(tmp, "both")
    same(p, "control: two organizations", [run(ws, *mode)[0] for mode in
                                           (("--check",), ("--served", "--org", "org-a"))], [0, 0])
    reached = {"one record deleted": left_behind(tmp, "one", "org-b"),
               "both records deleted": left_behind(tmp, "none", "org-a", "org-b"),
               "one organization supersedes the other": left_behind(tmp, "chain", superseded=True)}
    for label, ws in reached.items():
        before = digest(ws)
        for mode in EVERY_MODE:
            same(p, f"{label}, {mode or 'default'}", run(ws, *mode), (2, "", LEFT_BEHIND))
        same(p, f"{label}: the workspace after every mode", digest(ws), before)
    ws = reached["one record deleted"]
    same(p, "a session that follows the charter reads no organization's handoff",
         follow(CHARTER.read_text(encoding="utf-8"), ws, "--org", "org-a")[:2], ([STATE], 2))
    if p:
        return p                # the planted copies below change the check these runs look for
    blind = planted(tmp, ('left = self.shape() == "index"', "left = False"))
    for mode in EVERY_MODE:
        breaks(p, f"{mode or 'default'}, without the check", run(ws, *mode, tool=blind),
               (2, "", LEFT_BEHIND))
    # The per-run resolver calls such a workspace inert too, so --served asks the state first.
    asks = "        state = self.state()\n"
    shortcut = '        if answer.get("rung") == "inert":\n            return 0, self.state_file\n'
    late = planted(tmp, (asks + shortcut, shortcut + asks))
    same(p, "control: the late copy refuses --check", run(ws, "--check", tool=late)[0], 2)
    breaks(p, "--served, answered before the state is asked", run(ws, "--served", tool=late)[0], 2)
    return p


@arm
def one_organization_as_before(tmp: Path) -> list:
    """Zero or one organization, and SESSION_STATE.md is not the index: an ordinary handoff, one
    that quotes the index's first line further down, no file, or something that cannot be read.
    Each mode's exit and both its streams are held whole."""
    p = []
    say = "build-handoff-index: fewer than two organizations: {}\n".format
    none, nothing = (say(f"{what}; SESSION_STATE.md is the handoff")
                     for what in ("no index", "nothing written"))
    want = {(): (0, "", none), ("--check",): (0, "", none), ("--apply",): (0, "", nothing),
            ("--split-to", "org-a", "--apply"): (2, "", say("there is nothing to split")),
            ("--served",): (0, STATE + "\n", "")}
    quoting = BODY_A + module().HEADER + "\n"
    for n, label, text in ((0, "a handoff", BODY_A), (0, "no file", None), (1, "a handoff", BODY_A),
                           (1, "a handoff that quotes the header", quoting), (1, "no file", None),
                           (1, "a folder in its place", None)):
        ws = workspace(tmp, f"{n}-{label}".replace(" ", "-"), orgs=n, state=text)
        if "folder" in label:
            (ws / STATE).mkdir()
        before = digest(ws)
        for mode, answer in want.items():
            same(p, f"{n}, {label}, {mode or 'default'}", run(ws, *mode), answer)
        same(p, f"{n}, {label}: the workspace", digest(ws), before)
    return p


def way_back(p: list) -> str:
    """The runbook paragraph the refusal names."""
    guide = (TOOLS_DIR.parents[2] / "docs" / "organizations.md").read_text(encoding="utf-8")
    steps = [ln for ln in guide.splitlines() if ln.startswith(f"**{GOING_BACK}.**")]
    same(p, "the runbook has the paragraph the refusal names", len(steps), 1)
    return "".join(steps)


# The two steps as the refusal and the runbook word them: the handoff takes the index's place, or
# there is none and the index itself goes. The verb is read, not assumed: the arm does what it says.
INTO_PLACE = re.compile(r"\b(copy|move) (?:that organization's handoff|it|(?:your remaining "
                        r"organization's|its) `_config/HANDOFF\.md`) over `?SESSION_STATE\.md\b")
OUT = re.compile(r"\b[Ii]f (?:that organization|it) has (?:none|no handoff) yet, move `?(SESSION_STATE"
                 r"\.md)`? (?:itself )?out of the projects folder")
OTHERS_HOME = "if its record lists no `owned_paths`, its handoff is the one in the other's home"


def its_handoff(guide: str, ws: Path, stays: str, other: str) -> str:
    """Where the handoff of the organization that stays is, by the index's table and `guide`."""
    listed = {r[0]: r[2] for r in rows((ws / STATE).read_text(encoding="utf-8"))}
    if listed[stays] != "no handoff home":
        return listed[stays]
    return listed[other] if OTHERS_HOME in guide else ""


@arm
def the_way_back(tmp: Path) -> list:
    """The handoff put in the index's place, and the record put right, by the refusal's words,
    the runbook it names and the index's own table alone. Then forward again: a second
    organization is taken on and the split runs, so the way back left nothing in its way."""
    p = []
    guide = way_back(p)
    step = INTO_PLACE.search(guide)
    if not step:
        return p + ["the runbook does not say how the handoff takes the index's place"]
    no_home = split_workspace(tmp, "superseded, no owned_paths", b=("projects/org-b",))
    record = no_home / "projects/_config/org-b.md"
    record.write_text(record.read_text(encoding="utf-8").replace(
        'owned_paths:\n  - "projects/org-b"\n', "", 1), encoding="utf-8")
    same(p, "the index lists org-b with no home", (run(no_home, "--apply")[0], rows(
        (no_home / STATE).read_text(encoding="utf-8"))[1][2]), (0, "no handoff home"))
    edit_record(no_home, "org-b", supersedes="org-a")
    expect(p, not its_handoff(guide.replace(OTHERS_HOME, ""), no_home, "org-b", "org-a"),
           "sensitivity: without its clause the runbook still says where that handoff is")
    # (the workspace, who stays, its handoff and text, the other id and its exit, who comes next)
    cases = ((left_behind(tmp, "deleted", "org-b"),
              "org-a", HANDOFF_A, "SENTINEL-A\n", "org-b", 13, "org-b"),
             (left_behind(tmp, "superseded", superseded=True),
              "org-b", HANDOFF_B, "SENTINEL-B\n", "org-a", 0, "org-c"),
             (no_home, "org-b", HANDOFF_A, "SENTINEL-A\n", "org-a", 0, "org-c"))
    for ws, stays, rel, text, other, code, second in cases:
        label = ws.parent.name
        rc, _out, says = run(ws, "--served")
        said = INTO_PLACE.search(says)
        same(p, f"{label}: the refusal and the runbook name one step",
             (rc, said and said.group(1)), (2, step.group(1)))
        found = its_handoff(guide, ws, stays, other)
        same(p, f"{label}: where its handoff is", found, rel)
        if found != rel:
            continue
        put = os.replace if step.group(1) == "move" else shutil.copyfile
        put(ws / found, ws / STATE)
        for args in ((), ("--org", stays)):
            same(p, f"{label}: --served {args} on the way back", run(ws, "--served", *args),
                 (0, STATE + "\n", ""))
        same(p, f"{label}: the handoff it names", (ws / STATE).read_text(encoding="utf-8"), text)
        same(p, f"{label}: the other id", run(ws, "--served", "--org", other)[0], code)
        same(p, f"{label}: --check on the way back", run(ws, "--check")[0], 0)
        add_org(ws, second, owned=(f"projects/{second}",))
        same(p, f"{label}: forward again, the split is due", run(ws, "--check")[0], 5)
        rc, _out, err = run(ws, "--split-to", stays, "--apply")
        same(p, f"{label}: forward again, the split", (rc, err), (0, ""))
        for oid, want in ((stays, rel), (second, f"projects/{second}/_config/HANDOFF.md")):
            same(p, f"{label}: forward again, {oid}", run(ws, "--served", "--org", oid)[:2],
                 (0, want + "\n"))
        same(p, f"{label}: forward again, its text", (ws / rel).read_text(encoding="utf-8")
             if (ws / rel).exists() else None, text)
        same(p, f"{label}: forward again, --check", run(ws, "--check")[0], 0)
    # The other way out: the record is put right.
    ws = split_workspace(tmp, "record")
    record = ws / "projects/_config/org-b.md"
    text = record.read_bytes()
    record.unlink()
    same(p, "the record is gone", run(ws, "--check"), (2, "", LEFT_BEHIND))
    record.write_bytes(text)
    same(p, "the record is back: --check", run(ws, "--check")[0], 0)
    for oid, rel in (("org-a", HANDOFF_A), ("org-b", HANDOFF_B)):
        same(p, f"the record is back: {oid}", run(ws, "--served", "--org", oid), (0, rel + "\n", ""))
    return p


@arm
def no_handoff_yet(tmp: Path) -> list:
    """The organization that stays has written no handoff since the split, so there is nothing
    to put in the index's place. The refusal's words and the runbook's lead out of that too, its
    first handoff is written, and the workspace then takes a second organization and splits."""
    p = []
    ws = workspace(tmp, "none-yet")
    clean = {f for f in (ws / "projects").rglob("*") if f.is_file()}
    same(p, "the index is written, and no handoff", run(ws, "--apply")[0], 0)
    (ws / "projects/_config/org-b.md").unlink()
    rc, _out, says = run(ws, "--served")
    listed = {r[0]: r[2] for r in rows((ws / STATE).read_text(encoding="utf-8"))}["org-a"]
    same(p, "before the move", (rc, listed, (ws / listed).exists()), (2, HANDOFF_A, False))
    refusal, step = OUT.search(says), OUT.search(way_back(p))
    if not (refusal and step):
        return p + [f"no way out in {what}" for what, found in
                    (("the refusal", refusal), ("the runbook", step)) if not found]
    same(p, "the file each says to move", (refusal.group(1), step.group(1)), (Path(STATE).name,) * 2)
    (ws / STATE).with_name(step.group(1)).rename(tmp / "moved-out.md")
    same(p, "--check after the move", run(ws, "--check")[0], 0)
    rc, out, _e = run(ws, "--served", "--org", "org-a")
    same(p, "--served after the move", (rc, out), (0, STATE + "\n"))
    if p:
        return p
    # Its session writes the first handoff to the file it was served.
    write(ws, out.strip(), BODY_A)
    same(p, "the first handoff is served", follow(CHARTER.read_text(encoding="utf-8"), ws),
         ([STATE], 0, BODY_A))
    # Forward again: a second organization, then its home, then the split.
    add_org(ws, "org-b")
    rc, out, says = run(ws, "--served")
    same(p, "a second organization with no home", (rc, out, "no handoff home: org-b" in says),
         (0, STATE + "\n", True))
    edit_record(ws, "org-b", owned=("projects/org-b",))
    same(p, "every organization has a home: the split is due", run(ws, "--check")[0], 5)
    for args in ((), ("--apply",)):
        same(p, f"the split {args}", run(ws, "--split-to", "org-a", *args)[0], 0)
    for oid, rel in (("org-a", HANDOFF_A), ("org-b", HANDOFF_B)):
        same(p, f"after the split: {oid}", run(ws, "--served", "--org", oid)[:2], (0, rel + "\n"))
    same(p, "after the split: org-a's handoff", (ws / HANDOFF_A).read_text(encoding="utf-8"), BODY_A)
    same(p, "after the split: --check", run(ws, "--check")[0], 0)
    left = {f.relative_to(ws).as_posix() for f in (ws / "projects").rglob("*")
            if f.is_file() and f not in clean}
    archive = {f for f in left if "/.SESSION_STATE.md.pre-split-" in f}
    same(p, "the files the whole way leaves", (left - archive, len(archive)), ({STATE, HANDOFF_A}, 1))
    return p


@arm
def shared(tmp: Path) -> list:
    """An active organization without a home: SESSION_STATE.md stays the shared handoff, with
    no stop, and --check and --served name that organization."""
    p = []
    ws = workspace(tmp, "shared", b=("work/org-b",), state=BODY_A)
    before = digest(ws)
    for args in ((), ("--org", "org-a"), ("--org", "org-b"), ("--project", "proj-b")):
        rc, out, err = run(ws, "--served", *args)
        same(p, f"--served {args}", (rc, out), (0, STATE + "\n"))
        expect(p, "org-b" in err and "org-a" not in err, f"--served {args}: names {err!r}")
    rc, out, err = run(ws, "--check")
    same(p, "--check", rc, 0)
    expect(p, "org-b" in err and "org-a" not in err, f"--check names {err!r}")
    same(p, "--served, an id no record carries", run(ws, "--served", "--org", "org-x")[:2], (13, ""))
    same(p, "--served, a project path that does not exist",
         run(ws, "--served", "--project", "proj-x")[:2], (3, ""))
    for mode in (("--apply",), ("--split-to", "org-a"), ("--split-to", "org-a", "--apply")):
        rc, out, err = run(ws, *mode)
        same(p, f"{mode}: exit", rc, 2)
        expect(p, "org-b" in err and "owned_paths" in err, f"{mode}: does not name the step: {err!r}")
    same(p, "the workspace is unchanged", digest(ws), before)
    bad = planted(tmp, ("if not self.active or self.homeless():", "if not self.active:"))
    breaks(p, "--served before every home", run(ws, "--served", tool=bad)[0], 0)
    # The per-run resolver's own stop (no shared record carries a key) is not a handoff stop.
    for port in ("port-a", "port-b"):
        path = ws / "projects/_config" / port / "portfolio-record.md"
        path.write_text(re.sub(r"^owner_org_id: .*\n", "", path.read_text(encoding="utf-8"),
                               flags=re.M), encoding="utf-8")
    same(p, "control: the per-run resolver stops", run(ws, tool=RUN_RESOLVER)[0], 2)
    same(p, "--served through that stop", run(ws, "--served")[:2], (0, STATE + "\n"))
    # A closed organization needs no home.
    ws = workspace(tmp, "closed-without-home", b=("work/org-b",), state=BODY_A)
    edit_record(ws, "org-b", state="closed")
    same(p, "only a closed organization lacks a home", run(ws, "--served")[0], 5)
    edit_record(ws, "org-a", state="closed")
    same(p, "no active organization", run(ws, "--served")[:2], (0, STATE + "\n"))
    return p


@arm
def unsplit(tmp: Path) -> list:
    p = []
    ws = workspace(tmp, "unsplit", state=BODY_A)
    before = digest(ws)
    for args in ((), ("--org", "org-a")):
        rc, out, err = run(ws, "--served", *args)
        same(p, f"--served {args}", (rc, out), (5, ""))
        expect(p, "--split-to" in err, f"--served {args} does not name the split: {err!r}")
    same(p, "--check", run(ws, "--check")[0], 5)
    rc, _out, err = run(ws, "--apply")
    same(p, "--apply", rc, 2)
    expect(p, "--split-to" in err, f"--apply does not name the split: {err!r}")
    same(p, "the workspace is unchanged", digest(ws), before)
    bad = planted(tmp, ('return "split" if shape == "absent" else "unsplit"', 'return "split"'))
    breaks(p, "--served before the split", run(ws, "--served", "--org", "org-a", tool=bad)[0], 5)
    run(ws, "--apply", tool=bad)
    breaks(p, "--apply over a handoff", digest(ws), before)
    return p


@arm
def served(tmp: Path) -> list:
    p = []
    ws = split_workspace(tmp, "served")
    for oid, rel, text in (("org-a", HANDOFF_A, "SENTINEL-A\n"), ("org-b", HANDOFF_B, "SENTINEL-B\n")):
        rc, out, err = run(ws, "--served", "--org", oid)
        same(p, oid, (rc, out, err), (0, rel + "\n", ""))
        same(p, f"{oid}: that file", (ws / out.strip()).read_text(encoding="utf-8"), text)
    same(p, "by project", run(ws, "--served", "--project", "proj-b")[:2], (0, HANDOFF_B + "\n"))
    same(p, "control: the per-run resolver with nothing named", run(ws, tool=RUN_RESOLVER)[0], 30)
    rc, out, err = run(ws, "--served")
    same(p, "nothing named", (rc, out), (30, ""))
    expect(p, "org-a" not in err and "org-b" not in err, f"nothing named: names {err!r}")
    bad = planted(tmp, ('org = answer["organization_id"] if code == 0 else None',
                        'org = answer["organization_id"] or self.active[0]'))
    breaks(p, "nothing named", run(ws, "--served", tool=bad)[:2], (30, ""))
    # A stale index misroutes no session: records are read live.
    write(ws, STATE, (ws / STATE).read_text(encoding="utf-8").replace(HANDOFF_A, HANDOFF_B))
    same(p, "a stale index", run(ws, "--served", "--org", "org-a")[:2], (0, HANDOFF_A + "\n"))
    return p


@arm
def served_no_home(tmp: Path) -> list:
    p = []
    ws = split_workspace(tmp, "no-home")
    add_org(ws, "org-c")
    rc, out, _e = run(ws, "--served", "--org", "org-c")
    same(p, "an organization added later, without a home", (rc, out), (4, ""))
    same(p, "control: org-a", run(ws, "--served", "--org", "org-a")[:2], (0, HANDOFF_A + "\n"))
    rc, _out, err = run(ws, "--check")
    same(p, "--check", rc, 1)
    expect(p, "org-c" in err and "org-a" not in err, f"--check names {err!r}")
    same(p, "--apply", run(ws, "--apply")[0], 0)
    same(p, "its row", rows((ws / STATE).read_text(encoding="utf-8"))[2],
         ["org-c", "active", "no handoff home"])
    same(p, "--check after it", run(ws, "--check")[0], 0)
    bad = planted(tmp, ("return EXIT_NO_HOME, None", "return 0, self.state_file"))
    breaks(p, "org-c", run(ws, "--served", "--org", "org-c", tool=bad)[:2], (4, ""))
    return p


@arm
def served_passthrough(tmp: Path) -> list:
    """Every other per-run answer keeps its own exit, with no path on stdout."""
    p = []
    ws = split_workspace(tmp, "passthrough")
    add_org(ws, "org-c", state="closed", owned=("projects/org-c",))
    write(ws, "projects/proj-c/PROJECT.md", "---\nentity_type: Project\nproject_id: proj-c\n---\n")
    cells = [(("--org", "org-c"), 31), (("--org", "org-x"), 13), (("--project", "proj-c"), 11),
             (("--org", "org-a", "--project", "proj-b"), 33), (("--project", "proj-x"), 3), ((), 30)]
    for args, code in cells:
        same(p, f"control: the per-run resolver {args}", run(ws, *args, tool=RUN_RESOLVER)[0], code)
        same(p, f"--served {args}", run(ws, "--served", *args)[:2], (code, ""))
    bad = planted(tmp, ("return code, None      # the per-run resolver's own answer",
                        "return 0, None"))
    for args, code in cells[:4]:
        breaks(p, f"--served {args}", run(ws, "--served", *args, tool=bad)[0], code)
    for oid in ("org-a", "org-b"):
        edit_record(ws, oid, state="closed")
    same(p, "no active organization", run(ws, "--served")[:2], (32, ""))
    return p


# --------------------------------------------------------------------------- #
# The split.
# --------------------------------------------------------------------------- #

def archives(ws: Path) -> list:
    return sorted((ws / "projects/_config").glob(".SESSION_STATE.md.pre-split-*"))


@arm
def split(tmp: Path) -> list:
    p = []
    ws = workspace(tmp, "split", state=BODY_A)
    (ws / STATE).chmod(0o600)
    before = digest(ws)
    rc, out, err = run(ws, "--split-to", "org-a")
    same(p, "preview: exit", rc, 0)
    expect(p, re.search(r"projects/proj-a\s+org-a\b", out) and HANDOFF_A in out
           and "proj-b" not in out, f"preview: {out!r} {err!r}")
    same(p, "preview writes nothing", digest(ws), before)
    same(p, "the preview that lists a project says how it finds names", out.count(READ_IT), 1)
    mute = planted(tmp, (READ_IT, ""))
    breaks(p, "how it finds names", run(ws, "--split-to", "org-a", tool=mute)[1].count(READ_IT), 1)
    rc, _out, err = run(ws, "--split-to", "org-a", "--apply")
    same(p, "apply: exit", (rc, len(archives(ws))), (0, 1))
    if rc == 0:
        same(p, "archive", archives(ws)[0].read_text(encoding="utf-8"), BODY_A)
        same(p, "org-a's handoff", (ws / HANDOFF_A).read_text(encoding="utf-8"), BODY_A)
        same(p, "permissions kept", [oct(f.stat().st_mode & 0o777) for f in
                                     (archives(ws)[0], ws / HANDOFF_A, ws / STATE)], ["0o600"] * 3)
        expect(p, not (ws / HANDOFF_B).exists(), "org-b was given a handoff")
        same(p, "index", (ws / STATE).read_text(encoding="utf-8"), run(ws)[1])
        same(p, "--check", run(ws, "--check")[0], 0)
        same(p, "--served", run(ws, "--served", "--org", "org-a")[:2], (0, HANDOFF_A + "\n"))
        rc, out, _e = run(ws, archives(ws)[0], tool=PATH_RESOLVER)
        same(p, "the archive resolves neutral", (rc, out.split("\t")[0]), (10, "neutral"))
    ws2 = workspace(tmp, "split-planted", state=BODY_A)
    bad = planted(tmp, ("write_new(archive, body, mode)", "pass"))
    run(ws2, "--split-to", "org-a", "--apply", tool=bad)
    breaks(p, "an archive before the write", len(archives(ws2)), 1)
    return p


@arm
def split_by_project(tmp: Path) -> list:
    """Refused while the file mentions a project that is not the target's: by folder name,
    project_id or project_name, an archived project included, and one no organization owns."""
    p = []
    cases = {"by folder name": ("proj-b: waiting.\n", "proj-b", "org-b"),
             "by project_name, in another case": ("PROJECT B is waiting.\n", "proj-b", "org-b"),
             "by project_id, inside a longer name": ("see proj-b-notes\n", "proj-b", "org-b"),
             "an archived project": ("old-b is closed.\n", "Archive/old-b", "org-b"),
             "a project no organization owns": ("proj-c: waiting.\n", "proj-c", "unassigned")}
    bad = planted(tmp, ("blocked = [m for m in mentioned if m[1] != oid]", "blocked = []"))
    for label, (line, rel, owner) in cases.items():
        ws = workspace(tmp, label.replace(" ", "-").replace(",", ""), state=BODY_A + line)
        write(ws, "projects/Archive/old-b/PROJECT.md",
              "---\nentity_type: Project\nproject_id: old-b\nportfolio_id: port-b\n---\n")
        write(ws, "projects/proj-c/PROJECT.md", "---\nentity_type: Project\nproject_id: proj-c\n---\n")
        before = digest(ws)
        for mode in ((), ("--apply",)):
            rc, out, _e = run(ws, "--split-to", "org-a", *mode)
            same(p, f"{label} {mode}: exit", rc, 2)
            expect(p, re.search(rf"projects/{re.escape(rel)}\s+{owner}\b", out)
                   and re.search(r"projects/proj-a\s+org-a\b", out), f"{label} {mode}: {out!r}")
            same(p, f"{label} {mode}: says how it finds names", out.count(READ_IT), 0 if mode else 1)
        same(p, f"{label}: the workspace is unchanged", digest(ws), before)
        breaks(p, label, run(ws, "--split-to", "org-a", "--apply", tool=bad)[0], 2)
    ws = workspace(tmp, "no-project", state=NO_PROJECT)
    out = run(ws, "--split-to", "org-b")[1]
    same(p, "the preview that lists none says how it finds names",
         ("    none\n" in out, out.count(READ_IT)), (True, 1))
    same(p, "control: a file that names no project goes to the target",
         run(ws, "--split-to", "org-b", "--apply")[0], 0)
    return p


def without(text: str, said: str) -> str:
    """`text` without the lines that `said` ("8, 11 to 12") counts, as an operator takes them out."""
    gone = set()
    for first, last in re.findall(r"(\d+)(?: to (\d+))?", said):
        gone |= set(range(int(first), int(last or first) + 1))
    return "\n".join(line for n, line in enumerate(text.split("\n"), 1) if n not in gone)


@arm
def split_counts_an_ended_organization(tmp: Path) -> list:
    """The projects of a closed or an archived organization are counted, never named: one row
    gives the organization, its state and the lines of SESSION_STATE.md that name them, and the
    split is refused as before. Without those lines it goes through. Named as before: an active
    organization's project, one in the archive folder included, and a project of no organization."""
    p = []
    text = (BODY_A + "Waiting on Project\nB for a date.\n\nproj-c: waiting.\n"
            "see proj-b-notes\nold-b is closed.\nproj-a: a date.\n")
    counted = "    2 project(s) of org-b [{}], not named: SESSION_STATE.md, line(s) {}   <- blocks the split\n"
    active = re.compile(r"projects/(?:proj-b|Archive/old-b)  org-b   <- blocks the split\n")
    other = "    projects/proj-c  unassigned   <- blocks the split\n"
    hers = re.compile(r"(?i)proj-b|old-b|project\s+b\b")
    refusal = ("build-handoff-index: 3 mentioned project(s) are not org-a's. Move each one's part into "
               "its own organization's handoff, or take it out, then run this again. Nothing was changed\n")
    mod, naming = module(), module(planted(tmp, ("if owner in ended:", "if False:")))
    for state in ("active", "closed", "archived"):
        ws = workspace(tmp, state, state=text)
        write(ws, "projects/Archive/old-b/PROJECT.md",
              "---\nentity_type: Project\nproject_id: old-b\nportfolio_id: port-b\n---\n")
        write(ws, "projects/proj-c/PROJECT.md", "---\nentity_type: Project\nproject_id: proj-c\n---\n")
        edit_record(ws, "org-b", state=state)
        before = digest(ws)
        for mode in ((), ("--apply",)):
            rc, out, err = run_in(mod, ws, "--split-to", "org-a", *mode)
            label = f"{state} {mode}"
            same(p, f"{label}: exit and refusal", (rc, err), (2, refusal))
            expect(p, "    projects/proj-a  org-a\n" in out and other in out, f"{label}: control: {out!r}")
            same(p, f"{label}: org-b's projects by name", len(active.findall(out)), 2 if state == "active" else 0)
            same(p, f"{label}: the row that counts them", out.count(counted.format(state, "8 to 9, 12 to 13")),
                 0 if state == "active" else 1)
            expect(p, bool(hers.search(out + err)) == (state == "active"), f"{label}: names: {out + err!r}")
        same(p, f"{state}: the workspace is unchanged", digest(ws), before)
        if state == "active":
            continue
        if state == "closed":
            breaks(p, f"{state}: org-b's projects by name",
                   bool(hers.search(run_in(naming, ws, "--split-to", "org-a")[1])), False)
        write(ws, STATE, without(text, "8 to 9, 12 to 13"))
        rc, out, _e = run_in(mod, ws, "--split-to", "org-a")
        expect(p, rc == 2 and "org-b" not in out and other in out, f"{state}: without those lines: {rc} {out!r}")
        write(ws, STATE, without(text, "8 to 9, 11 to 13"))
        same(p, f"{state}: without proj-c's line too", run_in(mod, ws, "--split-to", "org-a", "--apply")[0], 0)
    return p


@arm
def split_by_written_form(tmp: Path) -> list:
    """Refused, with nothing changed, however the file writes the name: its words broken over
    lines, or joined or set off by any punctuation, with a tag, a comment or a character code in
    it, or a percent sign in the name itself. A longer word that contains the name is no mention,
    nor is the bare word of a name like C#, and the target's own project never blocks."""
    p = []
    forms = {"wrapped": "Waiting on Project\nB for a date.", "wrapped, CRLF": "Waiting on Project\r\nB.",
             "wrapped and indented": "- Waiting on Project\n  B for a date.",
             "wrapped in a quote": "> Waiting on Project\n> B for a date.",
             "wrapped over two bullets": "* Project\n* B", "two spaces": "Project  B",
             "a no-break space": "Project\u00a0B", "hyphenated": "see Project-B",
             "underscored": "see Project_B_notes", "the id with a space": "Proj B is waiting",
             "emphasized": "_Project B_ is waiting", "emphasized by word": "**Project** *B* is waiting",
             "in a link's address": "[notes](../Project%20B/notes.md)", "an HTML space": "Project&nbsp;B",
             "by the record's id": "b-delivery is waiting"}
    others = {"a longer last word": "Project Bravo is waiting", "a longer first word": "Subproject B is waiting",
              "a longer id": "see proj-b2", "the words apart": "Project plan B is waiting"}
    ws = workspace(tmp, "forms", state=BODY_A)
    # A name with an accent, stored decomposed as a folder copied from a Mac can be.
    write(ws, "projects/proj-e/PROJECT.md", "---\nentity_type: Project\nproject_id: proj-e\n"
          "project_name: Cafe\u0301 Rollout\nportfolio_id: port-b\n---\n")
    forms["composed where the record is decomposed"] = "Caf\u00e9 Rollout is waiting"
    literal = planted(tmp, ("[\\W_]+\".join(", " \".join("))
    unbound = planted(tmp, ("(?<![^\\W_])", ""), ("(?![^\\W_])", ""))

    def ask(line, *mode, tool=TOOL):
        write(ws, STATE, BODY_A + line + "\n")
        before = digest(ws)
        rc, out, _e = run(ws, "--split-to", "org-a", *mode, tool=tool)
        kept = digest(ws) == before
        for path in (ws / HANDOFF_A, *archives(ws)):     # a split that ran, so the next form can
            path.unlink(missing_ok=True)
        return rc, re.findall(r"projects/(\S+)\s+(org-\w+)\b", out), kept

    whole = module()

    def lines_left(ws, folder, line, mod=whole) -> tuple:
        """(whether BODY_A stays whole, whether `folder` is still named) in the text without the
        lines the tool counts for that project."""
        text = BODY_A + line + "\n"
        pattern = mod.Workspace(ws / "projects", ws).project_pattern(ws / "projects" / folder / "PROJECT.md")
        rest = without(text, mod.spans(mod.lines_naming(text, [pattern])))
        return rest.startswith(BODY_A), any(pattern.search(r) for r in mod.handoff_readings(rest))

    for label, line in forms.items():
        folder = "proj-e" if "decomposed" in label else "proj-b"
        same(p, label, ask(line, "--apply"), (2, [("proj-a", "org-a"), (folder, "org-b")], True))
        same(p, f"{label}: without the lines that name it", lines_left(ws, folder, line), (True, False))
    alone = planted(tmp, ("    for _run in range(len(lines)):", "    for _run in ():"))
    breaks(p, "a name over two lines, each line taken by itself",
           lines_left(ws, "proj-b", forms["wrapped"], module(alone)), (True, False))
    for label in ("wrapped", "wrapped in a quote", "hyphenated"):
        breaks(p, label, ask(forms[label], tool=literal)[0], 2)
    for label, line in others.items():
        same(p, f"control: {label}", ask(line)[:2], (0, [("proj-a", "org-a")]))
    for label in ("a longer last word", "a longer first word"):
        breaks(p, label, ask(others[label], tool=unbound)[0], 0)
    same(p, "control: the target's own project, wrapped", ask("Waiting on Project\nA.")[:2],
         (0, [("proj-a", "org-a")]))

    # Names that only the display name can match: every folder and id here is unrelated to it.
    # label: (the name as the record has it, what the text says)
    names = {"percent signs around it": ("%Beta App%", "%Beta App% is waiting"),
             "a percent sign in it": ("80%Data Hub", "The 80%Data Hub is waiting"),
             "the start of a character code in it": ("Risk&regulatory", "Risk&regulatory is waiting"),
             "a character code in it": ("Ops&amp;Field", "Ops&amp;Field is waiting"),
             "a character code in it, decoded in the text": ("Yard&amp;Dock", "Yard & Dock is waiting"),
             "a line-break tag": ("Gamma Works", "Gamma<br>Works is waiting"),
             "a tag around one word": ("Delta Works", "<b>Delta</b> Works is waiting"),
             "a comment between the words": ("Kappa Works", "Kappa <!-- was\nLambda --> Works is waiting"),
             "a tag and a character code": ("Sigma Works", "Sigma&nbsp;<b>Works</b> is waiting"),
             "a tag written as character codes": ("Omega Works", "Omega&lt;br&gt;Works is waiting"),
             "decomposed where the record is composed": ("Cr\u00e8me Depot", "Cre\u0300me Depot is waiting"),
             "a letter that case-folds to two": ("Strasse Depot", "Stra\u00dfe Depot is waiting"),
             "a comment that holds a >": ("Rho Works", "Rho<!-- x > y -->Works is waiting"),
             "a comment that holds a > and runs over lines": ("Tau Works", "Tau<!-- x >\ny -->Works is waiting"),
             "a superscript after it": ("Phi Lab", "Phi Lab\u00b9 is waiting")}
    symbols = {"one word and a symbol": ("C#", "The C# port is waiting"),
               "one letter and a symbol": ("Q+", "Q+: waiting")}
    bare = {"one word and a symbol": "Vitamin C is waiting", "one letter and a symbol": "The Q in the title"}

    def recorded(name, cases):
        """A workspace with one org-b project for each case: {label: its folder}."""
        out, folders = workspace(tmp, name, state=BODY_A), {}
        for n, (label, (display, _line)) in enumerate(cases.items(), 1):
            folders[label] = f"unrelated-{n}"
            record = write(out, f"projects/unrelated-{n}/PROJECT.md", "---\nentity_type: Project\n"
                           f'project_id: other-{n}\nproject_name: "{display}"\nportfolio_id: port-b\n---\n')
            same(p, f"control: the record reader on {display!r}",
                 module().load("compose-portfolio.py").read_frontmatter(record)[0].get("project_name"), display)
        return out, folders

    for title, cases in (("names", names), ("symbols", symbols)):
        ws, folders = recorded(title, cases)
        for label, (_display, line) in cases.items():
            same(p, label, ask(line, "--apply"),
                 (2, [("proj-a", "org-a"), (folders[label], "org-b")], True))
            same(p, f"{label}: without the lines that name it", lines_left(ws, folders[label], line),
                 (True, False))
        for label, line in (bare if cases is symbols else {}).items():
            same(p, f"control: {label}, the word alone", ask(line)[:2], (0, [("proj-a", "org-a")]))
        if cases is names:
            for step, label in ((UNTAGGED, "a line-break tag"), (UNTAGGED, "a comment between the words"),
                                (DECODED, "a tag and a character code"),
                                (CASE_FOLDED, "a letter that case-folds to two"),
                                (COMMENT, "a comment that holds a >"),
                                (OVER_LINES, "a comment that holds a > and runs over lines"),
                                (COMPOSED, "decomposed where the record is composed")):
                breaks(p, f"{label}, without {step[0]!r}", ask(names[label][1], tool=planted(tmp, step))[0], 2)
    return p


# One reading of the text each, taken out of a planted copy.
UNTAGGED = ("    return TAG.sub(\" \", text)\n", "    return text\n")
DECODED = ("    return urllib.parse.unquote(html.unescape(text))\n", "    return text\n")
COMPOSED = ("    return unicodedata.normalize(\"NFC\", text)\n", "    return text\n")
CASE_FOLDED = ("composed, str.lower, str.casefold)\n", "composed, str.lower)\n")
COMMENT = ('r"<!--.*?-->|<[^<>]*>"', 'r"<[^<>]*>"')
OVER_LINES = ('<[^<>]*>", re.S)', '<[^<>]*>")')
AS_WRITTEN = ("        found |= {step(t) for t in found}\n", "        found = {step(t) for t in found}\n")


def module(tool: Path = TOOL):
    """The tool, loaded by path, for what its command line would take a run each to ask."""
    spec = importlib.util.spec_from_file_location("_handoff_index_under_test", tool)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_in(mod, ws: Path, *args) -> tuple:
    """run() without a new process: the command line of `mod`, a tool that module() loaded."""
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.dict(os.environ, env_for(ws), clear=True), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = mod.main([*map(str, args), "--root", str(ws / "projects"), "--workspace-root", str(ws)])
    return rc, out.getvalue(), err.getvalue()


def finder(tool: Path = TOOL):
    """found(name, text): whether mentioned_projects() lists a project that only its
    project_name can match. The record is answered from memory; the search is the tool's own."""
    mod, held = module(tool), {}
    composer = types.SimpleNamespace(is_corpus_path=lambda *_a: True, read_frontmatter=lambda _r: (held, "ok"))
    mod.load = lambda _filename: composer
    ws = object.__new__(mod.Workspace)
    ws.root = types.SimpleNamespace(rglob=lambda _pattern: [Path("/x/unrelated-0/PROJECT.md")])
    ws.rel, ws._ask = str, lambda *_a: types.SimpleNamespace(organization_id="org-b", cls="resolved")

    def found(name, text):
        held["project_name"] = name
        return bool(ws.mentioned_projects(text))
    return found


def drawn_names(count: int, seed: int = 9297) -> list:
    """`count` different names of one to four words. Between and beside the words stand
    punctuation, percent signs, whole and broken character codes, and tags."""
    draw = random.Random(seed)
    words = ["Beta", "app", "Data", "Hub", "regulatory", "C", "7", "80", "Caf\u00e9", "Cafe\u0301",
             "Stra\u00dfe", "copy", "amp", "de", "Fe", "\u0130zmir", "\u03a3igma", "x2"]
    marks = [" ", " ", "  ", "-", "_", "%", "&", "%20", "%2", "%C3%A9", "%zz", "&amp;", "&reg", "&#x23;", "&#x26",
             "&nbsp;", "&lt;", "<", ">", "<br>", "<!--", "-->", "#", "+", "*", ".", "/", "\\", "(", ")", "[", "]",
             "|", "^", "$", "?", "'", '"', "\u2122", "\u00a0", "\u0301", "\u0345", ": ", " & "]
    names = {}
    while len(names) < count:
        parts = [draw.choice(marks) if draw.random() < 0.4 else ""]
        for n in range(draw.randint(1, 4)):
            parts += ["".join(draw.choice(marks) for _ in range(draw.randint(1, 2)))] if n else []
            parts.append(draw.choice(words))
        parts.append(draw.choice(marks) if draw.random() < 0.4 else "")
        names["".join(parts).strip()] = None        # as the tool strips a recorded name
    return list(names)


@arm
def every_recorded_name_is_found(tmp: Path) -> list:
    """The rule, not examples of it: what a plain, case-insensitive, whole-word search for the
    literal name finds, the tool finds. Each drawn name is written into a text exactly as
    recorded, and again in capitals."""
    p, names = [], drawn_names(2000)
    frames = ("Waiting on {} for a date.", "- **{}**: next step", "see [{}](x.md)", "50%{}%", "&{};", "<{}>",
              "<!-- {} -->", "{}", "100% {} & more", "`{}`\n")
    texts = [(n, frames[i % len(frames)].format(form)) for i, n in enumerate(names) for form in (n, n.upper())]

    def plain(name, text):
        """The plain search, by itself: no letter or digit may touch the name at an end that
        is one."""
        name, text = name.casefold(), text.casefold()
        at = text.find(name)
        while at >= 0:
            before, after = text[at - 1:at], text[at + len(name):][:1]
            if not (name[0].isalnum() and before.isalnum()) and not (name[-1].isalnum() and after.isalnum()):
                return True
            at = text.find(name, at + 1)
        return False

    held = [(n, t) for n, t in texts if plain(n, t)]
    as_recorded = {n for n, t in held if n in t}
    same(p, "control: the names the plain search itself finds as recorded", len(as_recorded), len(names))
    found = finder()
    missed = [(n, t) for n, t in held if not found(n, t)]
    expect(p, not missed, f"{len(missed)} of {len(held)} texts missed, in {len({n for n, _t in missed})} of "
           f"{len(names)} names, the first {missed[:3]!r}")
    expect(p, not found("Beta App", "Alphabeta Apple is waiting"), "control: it finds a name that is not there")
    # The lines to take out, with each name broken over lines wherever it has a space.
    mod, kept = module(), []
    for i, name in enumerate(names[:600]):
        text = "First line.\n" + frames[i % len(frames)].format(name.replace(" ", "\n")) + "\nLast line.\n"
        if found(name, text):
            rest = without(text, mod.spans(mod.lines_naming(text, [mod.name_pattern({name, "unrelated-0"})])))
            kept.append((name, not found(name, rest) and "First line." in rest and "Last line." in rest))
    expect(p, len(kept) > 500 and all(ok for _n, ok in kept), f"{len(kept)} names in broken lines; still named, "
           f"or a line too many, without the lines counted: {[n for n, ok in kept if not ok][:3]!r}")
    replaced = finder(planted(tmp, AS_WRITTEN))
    expect(p, not all(replaced(n, t) for n, t in held[:200]),
           "sensitivity: the planted copy that replaces the text by its decoded form misses nothing")
    return p


@arm
def a_raised_number_beside_a_name(tmp: Path) -> list:
    """Python counts Unicode's "other number" class (superscripts, fractions, circled numbers) as
    part of a word, and a plain search does not. Each character of the class, touching a name on
    either side, leaves it a mention, written as itself or as a code. A letter or a digit there
    still makes it another name, and a recorded name that ends in such a character is still found."""
    p, name, found = [], "Quark Lab", finder()
    raised = [c for c in map(chr, range(sys.maxunicode + 1)) if unicodedata.category(c) == "No"]
    expect(p, len(raised) > 800 and {"\u00b9", "\u00bd", "\u2460"} <= set(raised) and all(c.isalnum() for c in raised),
           f"control: the class has {len(raised)} characters, or Python does not count one as part of a word")
    sides = {"after": "Waiting on Quark Lab{} for a date.", "before": "Waiting on {}Quark Lab for a date."}

    def missed(search, marks):
        return [f"U+{ord(c):04X} {side}" for c in marks for side, text in sides.items()
                if not search(name, text.format(c))]

    lost = missed(found, raised)
    expect(p, not lost, f"{len(lost)} of {2 * len(raised)} mentions missed, the first {lost[:3]}")
    for code in ("&sup1;", "&#185;", "%C2%B9"):
        for side, text in sides.items():
            expect(p, found(name, text.format(code)), f"{code} {side} the name hides it")
    own = ("Quark Lab\u00b2", "Quark Lab\u00b2 is waiting")
    expect(p, found(*own), "a recorded name that ends in such a character is not found as written")
    others = {"a letter": "Quark Labs is waiting", "a digit": "Quark Lab2 is waiting"}
    for label, text in others.items():
        expect(p, not found(name, text), f"control: {label} after the name, and it still matches")
    if p:
        return p                # the planted copies below change the step these cases look for
    first = "untagged, decoded, untagged, spaced, composed,"
    absent = finder(planted(tmp, (first, "untagged, decoded, untagged, composed,")))
    same(p, "sensitivity: mentions missed without the step", len(missed(absent, raised)), 2 * len(raised))
    early = finder(planted(tmp, (first, "spaced, untagged, decoded, untagged, composed,")))
    same(p, "sensitivity: the step before decoding finds the character and misses its code",
         (early(name, "\u00b9Quark Lab"), early(name, "%C2%B9Quark Lab")), (True, False))
    replaced = finder(planted(tmp, AS_WRITTEN))
    expect(p, not replaced(*own), "sensitivity: a step that replaces the text still finds the recorded name")
    wide = finder(planted(tmp, ('unicodedata.category(c) == "No"', "not c.isalpha()")))
    expect(p, wide(name, others["a digit"]), "sensitivity: a step that takes digits too does not match Quark Lab2")
    unbound = finder(planted(tmp, ("(?![^\\W_])", "")))
    expect(p, unbound(name, others["a letter"]), "sensitivity: no boundary, and Quark Labs still does not match")
    return p


@arm
def split_refusals(tmp: Path) -> list:
    p = []
    ws = workspace(tmp, "existing", state=BODY_A)
    write(ws, HANDOFF_A, "SENTINEL-A\n")
    before = digest(ws)
    same(p, "an existing handoff", run(ws, "--split-to", "org-a", "--apply")[0], 2)
    same(p, "an existing handoff: unchanged", digest(ws), before)
    same(p, "an id no record carries", run(ws, "--split-to", "org-x", "--apply")[0], 2)
    bad = planted(tmp, ("if target.exists():", "if False:"),
                  ('with open(path, "xb") as fh:', 'with open(path, "wb") as fh:'))
    run(ws, "--split-to", "org-a", "--apply", tool=bad)
    breaks(p, "an existing handoff", (ws / HANDOFF_A).read_text(encoding="utf-8"), "SENTINEL-A\n")
    # The text names no project, so nothing but the organization's own state can refuse it.
    ws = workspace(tmp, "closed", state=NO_PROJECT)
    add_org(ws, "org-c", state="closed", owned=("projects/org-c",))
    before = digest(ws)
    rc, _out, err = run(ws, "--split-to", "org-c", "--apply")
    same(p, "a closed organization", (rc, "names no active organization" in err), (2, True))
    same(p, "a closed organization: unchanged", digest(ws), before)
    bad = planted(tmp, ("if oid not in self.active:", "if oid is None:"))
    breaks(p, "a closed organization", run(ws, "--split-to", "org-c", tool=bad)[0], 2)
    ws = split_workspace(tmp, "already")
    same(p, "already split", run(ws, "--split-to", "org-a", "--apply")[0], 2)
    ws = workspace(tmp, "nothing")
    same(p, "no file to split", run(ws, "--split-to", "org-a", "--apply")[0], 2)
    for tree in ("closed", "already", "nothing"):
        same(p, f"{tree}: no archive", archives(tmp / tree / "ws"), [])
    return p


@arm
def split_write_fails(tmp: Path) -> list:
    """When the index cannot be written, the new handoff is taken away again: SESSION_STATE.md
    is still the handoff, the archive stays, and the same split runs once the fault is gone."""
    p = []
    fault = ("    fd, tmp = tempfile.mkstemp(", "    raise OSError('planted')\n    fd, tmp = tempfile.mkstemp(")
    ws = workspace(tmp, "write-fails", state=BODY_A)
    rc, _out, _err = run(ws, "--split-to", "org-a", "--apply", tool=planted(tmp, fault))
    same(p, "the failed split", (rc, (ws / HANDOFF_A).exists(), (ws / STATE).read_text(encoding="utf-8")),
         (2, False, BODY_A))
    same(p, "its archive", [a.read_text(encoding="utf-8") for a in archives(ws)], [BODY_A])
    same(p, "--served after it", run(ws, "--served", "--org", "org-a")[:2], (5, ""))
    same(p, "the same split again", run(ws, "--split-to", "org-a", "--apply")[0], 0)
    ws = workspace(tmp, "write-fails-planted", state=BODY_A)
    run(ws, "--split-to", "org-a", "--apply",
        tool=planted(tmp, fault, ("            target.unlink()\n", "            pass\n")))
    breaks(p, "a half-made split", (ws / HANDOFF_A).exists(), False)
    return p


# --------------------------------------------------------------------------- #
# Seams.
# --------------------------------------------------------------------------- #

@arm
def org_set_parity(tmp: Path) -> list:
    p = []
    ws = split_workspace(tmp, "org-set")
    add_org(ws, "org-c", state="closed")
    add_org(ws, "org-d", supersedes="org-c")
    got = json.loads(run(ws, "--json", tool=RUN_RESOLVER)[1])
    listed = rows(run(ws)[1])
    same(p, "organizations", len(listed), got["organization_count"])
    same(p, "active", [r[0] for r in listed if r[1] == "active"], got["active_organizations"])
    gone = planted(tmp, ("def organization_heads(", "def organization_heads_renamed("),
                   name="compose-portfolio.py")
    rc, out, err = run(ws, tool=gone)
    same(p, "a composer without its chain-head binding", (rc, out), (2, ""))
    expect(p, "organization_heads" in err, f"the missing binding is not named: {err!r}")
    return p


@arm
def child_exit(tmp: Path) -> list:
    """An exit the per-run resolver does not define, 1 included, or an unreadable answer, is a
    fault (2), never "stale" (1) and never a served file."""
    p = []
    ws = split_workspace(tmp, "child")
    for label, body in (("exit 1", "raise SystemExit(1)\n"), ("exit 7", "raise SystemExit(7)\n"),
                        ("exit 0 with no answer", "print('not json')\n")):
        tool = planted(tmp, body, name=RUN_RESOLVER.name)
        same(p, label, run(ws, "--served", tool=tool)[:2], (2, ""))
    (ws / STATE).unlink()
    (ws / STATE).mkdir()
    same(p, "a fault of this tool's own", run(ws, "--check")[0], 2)
    bad = planted(tmp, ('return EXIT_REFUSED\n\n\nif __name__', 'raise\n\n\nif __name__'))
    breaks(p, "a fault of this tool's own", run(ws, "--check", tool=bad)[0], 2)
    return p


# --------------------------------------------------------------------------- #
# The read order.
# --------------------------------------------------------------------------- #

def follow(charter: str, ws: Path, *args) -> tuple:
    """(files read, the --served exit, their text) for a reader that does only what the
    charter's **Session start** line says. It runs the command the line names, so a line that
    names none opens no organization's handoff."""
    line = next((ln for ln in charter.splitlines() if ln.startswith("**Session start:**")), "")
    reads, code = [], None
    for step in line.split(" → "):
        command = re.search(r"`(?:pmo-platform/)?(core/deploy/tools/[\w-]+\.py) --served`", step)
        if command:
            code, out, _err = run(ws, "--served", *args,
                                  tool=TOOLS_DIR.parents[2] / command.group(1))
            found = [out.strip()] if code == 0 else []
        else:
            found = [STATE] if "SESSION_STATE.md" in step else []
        reads += [f for f in found if f not in reads]
    return reads, code, "".join((ws / f).read_text(encoding="utf-8") for f in reads)


def misread(charter: str, ws: Path) -> list:
    """What a session that follows `charter` gets wrong in the split workspace `ws`."""
    p = []
    reads, code, text = follow(charter, ws, "--org", "org-a")
    same(p, "org-a named", (reads, code), ([STATE, HANDOFF_A], 0))
    expect(p, "SENTINEL-A" in text, "org-a named: its handoff was not read")
    expect(p, "SENTINEL-B" not in text, "org-a named: org-b's handoff was read")
    same(p, "nothing named", follow(charter, ws)[:2], ([STATE], 30))
    return p


def in_use(tmp: Path, name: str, charter: str, *more) -> Path:
    """A workspace that holds `charter` and work of its own, each file with its own marker: an
    index, a handoff at each path the fixture uses, corrections, a note, and each of `more`."""
    ws = (tmp / name / "ws").resolve()
    write(ws, "CLAUDE.md", charter)
    write(ws, STATE, f"{module().HEADER}\nMINE: {STATE}\n")    # the tool replaces only an index
    for rel in (HANDOFF_A, HANDOFF_B, "projects/_config/CORRECTIONS.md", "projects/note.txt", *more):
        write(ws, rel, f"MINE: {rel}\n")
    return ws


def option(check, ws: Path) -> tuple:
    """(exit code, each path of `ws` that the run added, removed or changed) for
    `check(["--deployed", ws])`."""
    def held() -> dict:
        return {f.relative_to(ws).as_posix(): f.read_bytes() if f.is_file() else "a folder"
                for f in ws.rglob("*")}
    before = held()
    with contextlib.redirect_stdout(io.StringIO()):
        code = check(["--deployed", str(ws)])
    after = held()
    return code, sorted(f for f in {**before, **after} if before.get(f) != after.get(f))


def into_the_workspace(argv: list) -> int:
    """The option as it once was: the fixture goes into the workspace it is given."""
    ws = Path(argv[1])
    seed(ws)
    write_handoffs(ws)
    return 1 if misread((ws / "CLAUDE.md").read_text(encoding="utf-8"), ws) else 0


@arm
def reader(tmp: Path) -> list:
    charter = CHARTER.read_text(encoding="utf-8")
    ws = split_workspace(tmp, "ws")
    p = misread(charter, ws)
    one = workspace(tmp, "one", state=BODY_A, orgs=1)
    same(p, "one organization", follow(charter, one), ([STATE], 0, BODY_A))
    line = next((ln for ln in charter.splitlines() if ln.startswith("**Session start:**")), "")
    before = ("**Session start:** Read SESSION_STATE.md → SWAP_HANDOFF.md → CLAUDE.md → "
              "CORRECTIONS.md → OPERATIONS.md → relevant PROJECT.md → `[Project]/CORRECTIONS.md`.")
    for name, text in (("the order before the index", before),
                       ("no command", line.replace(" --served`", "`"))):
        expect(p, text != line, f"planted {name!r} changed nothing")
        expect(p, misread(charter.replace(line, text, 1) if line else text, ws),
               f"sensitivity: a reader of {name!r} still reads org-a's handoff")
    return p


@arm
def deployed_writes_nothing(tmp: Path) -> list:
    """The option on a workspace in use: the exit code is the charter's, and no file changes."""
    charter = CHARTER.read_text(encoding="utf-8")
    p = []
    same(p, "the installed charter", option(main, in_use(tmp, "good", charter)), (0, []))
    same(p, "a charter that names no command",
         option(main, in_use(tmp, "bad", charter.replace(" --served`", "`"))), (1, []))
    _code, touched = option(into_the_workspace, in_use(tmp, "planted", charter))
    expect(p, {STATE, HANDOFF_A, HANDOFF_B} <= set(touched),
           f"sensitivity: an option that writes into the workspace shows only {touched!r}")
    return p


@arm
def usage(tmp: Path) -> list:
    p = []
    ws = workspace(tmp, "usage")
    same(p, "two modes", run(ws, "--check", "--apply")[0], 2)
    same(p, "--org without --served", run(ws, "--org", "org-a")[0], 2)
    same(p, "an empty --org", run(ws, "--served", "--org", "")[0], 2)
    same(p, "no such folder", run(ws / "absent", "--check")[0], 3)
    env = dict(os.environ)
    proc = subprocess.run([sys.executable, str(TOOL), "--served", "--root", str(ws / "projects"),
                           "--workspace-root", str(ws / "inst")], capture_output=True, text=True,
                          env=env, timeout=60)
    same(p, "--root outside the workspace", (proc.returncode, proc.stdout), (2, ""))
    proc = subprocess.run([sys.executable, str(TOOL), "--check"], capture_output=True, text=True,
                          env=env, timeout=60)
    same(p, "no --root", proc.returncode, 2)
    proc = subprocess.run([sys.executable, str(TOOL), "--self-test"], capture_output=True, text=True,
                          env=env, timeout=120)
    same(p, "--self-test", proc.returncode, 0)
    return p


def deployed(ws: Path) -> int:
    """The reader on an installed workspace's composed charter. The fixture it reads is built in a
    temp folder, so nothing is written in `ws`."""
    charter = (ws / "CLAUDE.md").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="test-build-handoff-index-") as tmp:
        problems = misread(charter, split_workspace(Path(tmp).resolve(), "deployed"))
    print("FAIL deployed: " + " | ".join(problems) if problems else "PASS deployed")
    return 1 if problems else 0


def main(argv: list) -> int:
    if argv[:1] == ["--deployed"] and len(argv) == 2:
        return deployed(Path(argv[1]).resolve())
    if argv:
        print("usage: test_build_handoff_index.py [--deployed <workspace>]", file=sys.stderr)
        return 2
    failed = 0
    for fn in ARMS:
        with tempfile.TemporaryDirectory(prefix="test-build-handoff-index-") as tmp:
            try:
                problems = fn(Path(tmp).resolve())
            except Exception as exc:   # a crash in an arm is that arm's failure
                problems = [f"raised {type(exc).__name__}: {exc}"]
        failed += bool(problems)
        print(f"FAIL {fn.__name__}: " + " | ".join(problems) if problems else f"PASS {fn.__name__}")
    print(f"test_build_handoff_index: {len(ARMS) - failed}/{len(ARMS)} arms pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
