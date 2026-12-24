#!/usr/bin/env python3
"""test_corrections_precedence.py — follows the charter's corrections text on real workspaces.

A session decides which corrections files it opens, and which redirect wins, by reading prose.
The reader here does only what the charter's **Session start** and **Corrections management**
lines say, on temp copies of the two-organization composer fixture, with every organization home
under projects/. The handoff index tool answers `--served`, and the path resolver computes the
homes. The order it must reach is the organization-boundary decision record's, never one written
here. Beside each live read the same reader follows a charter with this rule taken back out or
one clause changed, which must go wrong: a planted charter that still reads right FAILs the arm.

  * conflict: one claim redirected at all three scopes, one at two and one at the widest. The
    project's wins, then the organization's, then the platform-wide one, for each organization,
    and no session reads the other organization's file;
  * not_in_use: with zero or one organization, a shared handoff, a split still to run, nothing
    named, or an organization with no home, an organization file on disk is not read;
  * routing: a correction for every project of one organization goes to the file that organization's
    sessions read, and to no organization file while none is in use;
  * anchor: the operations context anchor lists the corrections files in the charter's order;
  * deployed_writes_nothing: the option below writes nothing in the workspace it is given.

With `--deployed <workspace>` it runs the conflict and anchor checks on the CLAUDE.md and
projects/CLAUDE.md installed there. It only reads the workspace: the fixture is built in a temp
folder. The install suite calls it on its sandbox.

Synthetic values only. Workspaces, and the environment the tools run in, come from the handoff
index's own suite. Stdlib-only; Python 3.9 floor. Prints PASS <arm> or FAIL <arm>: <diagnostic>,
and exits 1 on any failure:

    python3 core/deploy/tests/test_corrections_precedence.py
"""
from __future__ import annotations

import importlib.util
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "core" / "deploy" / "tools"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


index = load("handoff_index_suite", TOOLS / "tests" / "test_build_handoff_index.py")
paths = load("path_resolver", TOOLS / "resolve-path-organization.py")
expect, same, breaks = index.expect, index.same, index.breaks

CHARTER = ROOT / "core" / "CLAUDE.md.template"
ANCHOR = ROOT / "operations" / "CLAUDE.md.template"
DECISION = ROOT / "core" / "ADRs" / "ADR-245-organization-boundary.md"
START, SCOPE = "**Session start:**", "**Corrections management:**"
WIDE = "projects/_config/CORRECTIONS.md"
INSTALLED = ("CLAUDE.md", "projects/CLAUDE.md")     # the charter and the anchor
ORGANIZATION = {"org-a": "projects/org-a/_config/CORRECTIONS.md",
                "org-b": "projects/org-b/_config/CORRECTIONS.md"}
PROJECT = {"org-a": "projects/proj-a/CORRECTIONS.md", "org-b": "projects/proj-b/CORRECTIONS.md"}
# The charter's clauses that the planted charters below change.
UNTIL = ("While `--served` names `SESSION_STATE.md`, or names no file, read and write no "
         "organization corrections")
TWO_SCOPES = (
    SCOPE + " **Corrections scope (which file a correction goes to):** a new correction goes to "
    "the **project file** (`[Project]/CORRECTIONS.md`) when it references a project's systems, "
    "people, cadence, or artifacts (it would not fire for a different project); it goes to the "
    "**program file** (`projects/_config/CORRECTIONS.md`) only when it applies regardless of "
    "which project is active (a workspace-wide behavioral invariant).")
ARMS = []


def arm(fn):
    ARMS.append(fn)
    return fn


def line(text: str, lead: str) -> str:
    return next((ln for ln in text.splitlines() if ln.startswith(lead)), "")


def changed(charter: str, old: str, new: str) -> str:
    if charter.count(old) != 1:
        raise AssertionError(f"planted charter: {charter.count(old)} matches for {old[:50]!r}")
    return charter.replace(old, new)


def two_scopes(charter: str) -> str:
    """The charter as it was before an organization had corrections of its own."""
    return changed(charter, line(charter, SCOPE), TWO_SCOPES)


def order(text: str, pattern: str) -> tuple:
    m = re.search(pattern + r"([\w-]+) > ([\w-]+) > ([\w-]+)", text)
    return m.groups() if m else ()


def home(ws: Path, oid: str):
    """The corrections file in `oid`'s home, by the path resolver, or None without a home."""
    found = paths.organization_home(
        oid, root=ws / "projects", workspace_root=ws,
        leak_risk={"needles": ws / "inst" / "needles.txt", "roster": ws / "inst" / "roster.yaml"})
    return (found / "_config" / "CORRECTIONS.md").relative_to(ws).as_posix() if found else None


# --------------------------------------------------------------------------- #
# The reader.
# --------------------------------------------------------------------------- #

def organization_file(charter: str, ws: Path, oid):
    """The organization corrections file a session opens. A charter that does not say when that
    file is in use leaves only the read order, which names the served organization's home."""
    code, out, _err = index.run(ws, "--served", *(("--org", oid) if oid else ()))
    served = out.strip() if code == 0 else ""
    scope = line(charter, SCOPE)
    beside = re.search(r"once `build-handoff-index\.py --served` names a file in that "
                       r"organization's home, the organization file is the `([^`]+)` beside that "
                       r"file", scope)
    if not beside or UNTIL not in scope:
        return home(ws, oid) if oid else None
    if served in ("", index.STATE):
        return None
    return (Path(served).parent / beside.group(1)).as_posix()


def reads(charter: str, ws: Path, oid, project: str) -> list:
    """(scope, file) for each corrections file, in the order **Session start** opens them."""
    out = []
    for step in line(charter, START).split(" → "):
        if "the served organization's corrections file" in step:
            out.append(("organization", organization_file(charter, ws, oid)))
        elif "[Project]/CORRECTIONS.md" in step:
            out.append(("project", project))
        elif "CORRECTIONS.md" in step:
            out.append(("platform-wide", WIDE))
    return [(scope, rel) for scope, rel in out if rel]


def redirects(ws: Path, rel: str) -> dict:
    path = ws / rel
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    return dict(re.findall(r"^- (\w+): (.+)$", text, re.M))


def in_force(charter: str, ws: Path, files: list) -> dict:
    """claim -> the redirect that wins, by the order the charter gives the scopes."""
    ranked = order(line(charter, SCOPE), r"On the same claim, ")
    found = {scope: redirects(ws, rel) for scope, rel in files}
    claims = {claim for held in found.values() for claim in held}
    return {claim: next((found[s][claim] for s in ranked if claim in found.get(s, {})), None)
            for claim in claims}


def write_corrections(ws: Path) -> None:
    """One claim at all three scopes, one at two, one at the widest only, for each organization."""
    index.write(ws, WIDE, "- length: platform-wide\n- tone: platform-wide\n- day: platform-wide\n")
    for oid, rel in ORGANIZATION.items():
        index.write(ws, rel, f"- tone: organization {oid}\n- day: organization {oid}\n")
        index.write(ws, PROJECT[oid], f"- day: project of {oid}\n")


def expected(oid: str) -> dict:
    """Which redirect wins, by the decision record's order over what write_corrections() wrote."""
    ranked = order(DECISION.read_text(encoding="utf-8"), r"corrections in three scopes \(")
    held = {"length": ("platform-wide",), "tone": ("organization", "platform-wide"),
            "day": ("project", "organization", "platform-wide")}
    value = {"platform-wide": "platform-wide", "organization": f"organization {oid}",
             "project": f"project of {oid}"}
    return {claim: value[next(s for s in ranked if s in scopes)] for claim, scopes in held.items()}


def misread(charter: str, ws: Path) -> list:
    """What a session that follows `charter` gets wrong in the split workspace `ws`."""
    p = []
    for oid in ("org-a", "org-b"):
        files = reads(charter, ws, oid, PROJECT[oid])
        same(p, f"{oid}: the files read", files,
             [("platform-wide", WIDE), ("organization", ORGANIZATION[oid]),
              ("project", PROJECT[oid])])
        same(p, f"{oid}: the redirects in force", in_force(charter, ws, files), expected(oid))
    return p


# --------------------------------------------------------------------------- #
# The arms.
# --------------------------------------------------------------------------- #

@arm
def conflict(tmp: Path) -> list:
    charter = CHARTER.read_text(encoding="utf-8")
    ws = index.split_workspace(tmp, "split")
    write_corrections(ws)
    p = misread(charter, ws)
    if p:       # the planted charters below are edits of the clauses this says are missing
        return p
    rule = "On the same claim, project > organization > platform-wide. **When"
    for name, text in {
            "two scopes only": two_scopes(charter),
            "no order": changed(charter, rule, "**When"),
            "the wider scope wins": changed(
                charter, rule, "On the same claim, platform-wide > organization > project. **When"),
            "the organization over its project": changed(
                charter, rule, "On the same claim, organization > project > platform-wide. **When"),
            "no organization step": changed(
                charter, "the served organization's corrections file and its", "its")}.items():
        expect(p, misread(text, ws), f"sensitivity: a reader of {name!r} still reads right")
    return p


@arm
def not_in_use(tmp: Path) -> list:
    charter = CHARTER.read_text(encoding="utf-8")
    shared = index.workspace(tmp, "shared", b=("work/org-b",), state=index.BODY_A)
    unsplit = index.workspace(tmp, "unsplit", state=index.BODY_A)
    split = index.split_workspace(tmp, "split")
    index.add_org(split, "org-c")
    cases = {
        "no organization": (index.workspace(tmp, "none", state=index.BODY_A, orgs=0), None),
        "one organization": (index.workspace(tmp, "one", state=index.BODY_A, orgs=1), "org-a"),
        "a shared handoff": (shared, "org-a"),
        "a split still to run": (unsplit, "org-a"),
        "nothing named": (split, None),
        "an organization with no home": (split, "org-c"),
    }
    p = []
    for name, (ws, oid) in cases.items():
        write_corrections(ws)
        files = reads(charter, ws, oid, PROJECT["org-a"])
        same(p, name, files, [("platform-wide", WIDE), ("project", PROJECT["org-a"])])
        same(p, f"{name}: the redirects in force", in_force(charter, ws, files),
             {"length": "platform-wide", "tone": "platform-wide", "day": "project of org-a"})
    same(p, "control: the same split workspace, org-a named",
         organization_file(charter, split, "org-a"), ORGANIZATION["org-a"])
    if p:       # the planted charter below is an edit of the clause this says is missing
        return p
    # Without the clause a home counts as in use as soon as an organization has one.
    silent = changed(charter, UNTIL, "Otherwise use judgment")
    for name in ("a shared handoff", "a split still to run"):
        breaks(p, name, organization_file(silent, *cases[name]), None)
    return p


def route(charter: str, words: str) -> str:
    """The scope whose condition in **Corrections scope** holds `words`, or ''."""
    rules = re.findall(r"goes to the \*\*([\w-]+) file\*\* \(.+?\) (?:only )?when it (.+?)[(;.]",
                       line(charter, SCOPE))
    return next((scope for scope, condition in rules if words in condition), "")


@arm
def routing(tmp: Path) -> list:
    charter = CHARTER.read_text(encoding="utf-8")
    p = []
    for words, scope in (("a project's systems, people, cadence, or artifacts", "project"),
                         ("every project of that organization but not for another", "organization"),
                         ("whatever the organization or project", "platform-wide")):
        same(p, words, route(charter, words), scope)
    ws = index.split_workspace(tmp, "split")
    for oid in ("org-a", "org-b"):
        same(p, f"{oid}: the file written is the one in its home",
             organization_file(charter, ws, oid), home(ws, oid))
    scope = line(charter, SCOPE)
    for words in ("When unsure → the narrower file",
                  UNTIL + ": a new correction goes to the project file or the platform-wide file"):
        expect(p, words in scope, f"the charter does not say {words!r}")
    breaks(p, "a correction for one organization, with two scopes",
           route(two_scopes(charter), "every project of that organization but not for another"),
           "organization")
    return p


def anchor_order(anchor: str) -> list:
    """The corrections scopes in the order the anchor's list opens them."""
    out = []
    for item in re.split(r"\n(?=\d+\. )", anchor):
        text = " ".join(item.split())
        if re.match(r"\d+\. `_config/CORRECTIONS\.md`", text):
            out.append("platform-wide")
        if ("then the served organization's corrections file, when the charter's Session "
                "Management section says one is in use") in text:
            out.append("organization")
        if re.match(r"\d+\. `<Project>/CORRECTIONS\.md`", text):
            out.append("project")
    return out


def anchor_misreads(anchor: str, charter: str, ws: Path) -> list:
    p = []
    same(p, "the anchor's corrections files", anchor_order(anchor),
         [scope for scope, _rel in reads(charter, ws, "org-a", PROJECT["org-a"])])
    return p


@arm
def anchor(tmp: Path) -> list:
    text, charter = (f.read_text(encoding="utf-8") for f in (ANCHOR, CHARTER))
    ws = index.split_workspace(tmp, "split")
    p = anchor_misreads(text, charter, ws)
    item = re.search(r"4\. `_config/CORRECTIONS\.md`.*?(?=\n5\. )", text, re.S).group(0)
    before = "4. `_config/CORRECTIONS.md` — platform-wide behavioral redirects"
    expect(p, anchor_misreads(changed(text, item, before), charter, ws),
           "sensitivity: an anchor with two scopes still reads right")
    return p


def into_the_workspace(argv: list) -> int:
    """The option as it once was: the fixture goes into the workspace it is given."""
    ws = Path(argv[1])
    index.seed(ws)
    index.write_handoffs(ws)
    write_corrections(ws)
    charter, text = ((ws / rel).read_text(encoding="utf-8") for rel in INSTALLED)
    return 1 if misread(charter, ws) + anchor_misreads(text, charter, ws) else 0


@arm
def deployed_writes_nothing(tmp: Path) -> list:
    """The option on a workspace in use: the exit code is the installed texts', and no file
    changes."""
    charter, text = (f.read_text(encoding="utf-8") for f in (CHARTER, ANCHOR))
    mine = (*ORGANIZATION.values(), *PROJECT.values())

    def in_use(name: str, its_charter: str, its_anchor: str) -> Path:
        ws = index.in_use(tmp, name, its_charter, *mine)
        index.write(ws, INSTALLED[1], its_anchor)
        return ws

    p = []
    same(p, "the installed texts", index.option(main, in_use("good", charter, text)), (0, []))
    same(p, "a charter with two scopes",
         index.option(main, in_use("charter", two_scopes(charter), text)), (1, []))
    same(p, "an empty anchor", index.option(main, in_use("anchor", charter, "")), (1, []))
    _code, touched = index.option(into_the_workspace, in_use("planted", charter, text))
    expect(p, {WIDE, index.STATE, index.HANDOFF_A, *mine} <= set(touched),
           f"sensitivity: an option that writes into the workspace shows only {touched!r}")
    return p


def deployed(ws: Path) -> int:
    """The conflict and anchor checks on an installed workspace's own charter and anchor. The
    fixture they read is built in a temp folder, so nothing is written in `ws`."""
    charter, text = ((ws / rel).read_text(encoding="utf-8") for rel in INSTALLED)
    with tempfile.TemporaryDirectory(prefix="test-corrections-precedence-") as tmp:
        split = index.split_workspace(Path(tmp).resolve(), "deployed")
        write_corrections(split)
        p = misread(charter, split) + anchor_misreads(text, charter, split)
    print("FAIL deployed: " + " | ".join(p) if p else "PASS deployed")
    return 1 if p else 0


def main(argv: list) -> int:
    if argv[:1] == ["--deployed"] and len(argv) == 2:
        return deployed(Path(argv[1]).resolve())
    if argv:
        print("usage: test_corrections_precedence.py [--deployed <workspace>]", file=sys.stderr)
        return 2
    failed = 0
    for fn in ARMS:
        with tempfile.TemporaryDirectory(prefix="test-corrections-precedence-") as tmp:
            try:
                problems = fn(Path(tmp).resolve())
            except Exception as exc:   # a crash in an arm is that arm's failure
                problems = [f"raised {type(exc).__name__}: {exc}"]
        failed += bool(problems)
        print(f"FAIL {fn.__name__}: " + " | ".join(problems) if problems else f"PASS {fn.__name__}")
    print(f"test_corrections_precedence: {len(ARMS) - failed}/{len(ARMS)} arms pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
