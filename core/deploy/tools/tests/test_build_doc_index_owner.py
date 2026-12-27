#!/usr/bin/env python3
"""test_build_doc_index_owner.py — the owner at filing and in the document index, end to
end: the file router's organization block, run as its own text states it, and
build-doc-index.py's `owner_org_id` column and `--organization` filter.

WHY THIS SUITE EXISTS. With two or more organizations, the file router files an item only
where the resolvers say the run's organization owns the destination, and the index stores
the per-path resolver's answer for each file inside a project. Each arm plants what one of
those rules exists for, beside a control showing the arm can pass:

  * the router's block (ac1_*). The commands, the exit rules and the filing conditions are
    read out of operations/skills/file-router/SKILL.md and applied to a fixture tree, so a
    rule missing from the text files an item the arm expects held. Exit 30 asks, exit 33
    holds, and a no-project item is filed only for the organization the run serves;
  * the post-sweep statements (fm5_*), in the skill and in the `_inbox/` card;
  * the column (ac2_*): stored inside a project, NULL outside one, NULL when unassigned, at
    zero organizations and at the un-migrated stop, never taken from a file's own
    frontmatter, the same after --update-file as after a rebuild;
  * an --update-file that could not look the owner up (ac2_update_file_*): NULL, exit 5 and
    one line, where a file with no owner is NULL at exit 0;
  * the stored day of a file's time (ac2_modified_date_is_utc): UTC in every zone, in silence;
  * archived and staged files, classified where they are (ac3_*);
  * the two resolvers' known divergence and the index's side of it (fm2_*), and the router,
    the resolver and the index agreeing on every project row (parity_router_index);
  * `--organization` (ac2_filter_*, ac2_flag_*, fm3_*): one organization's rows from every
    named query, and a refusal that prints no organization id;
  * a query over every organization, and the dump (org_*, query_*, dump_*): with two or more
    organizations, the files of a closed or an archived one and the files that cannot be
    placed are left out and counted, and the dump is refused; a folder the index was not
    built from, and records nobody can read, are refused; with fewer, every row is answered;
  * the `dangling` lines of a build and an update (dangling_*): one is listed when a query would
    show its file, judged by the file and never by its name, which another organization's file
    can share, and before the limit of 50; none is listed when the rows cannot be judged; the
    count and the exit code stay; with fewer than two organizations every line is there.

HOW A SENTENCE IS READ. A rule no command carries is asserted as the whole sentence that
decides it, so a reversed rule fails its arm whatever words the reversal keeps.

WHAT NO ARM HERE PROVES. The ac1_* arms show that the written procedure, followed, files or
holds each item correctly. That an agent follows it is not observable from a test.

Every tree is a temp copy of the two-organization fixture outside the checkout; the suite
adds no fixture file. Every child process gets an environment whose HOME and people-data
paths are in the temp tree. Stdlib-only; Python 3.9 floor. No self-test flag and no
top-level placement, both deliberate: either would pull this file into the self-test
manifest's scope globs. Prints PASS <arm> or FAIL <arm>: <diagnostic>, then
"Total: N  PASS: N  FAIL: N", and exits 1 on any failure. Name arms to run only those:

    python3 core/deploy/tools/tests/test_build_doc_index_owner.py [arm ...]
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
REPO = TOOLS_DIR.parent.parent.parent
BUILDER = TOOLS_DIR / "build-doc-index.py"
PER_RUN = TOOLS_DIR / "resolve-run-organization.py"
PER_PATH = TOOLS_DIR / "resolve-path-organization.py"
TOOLS_README = TOOLS_DIR / "README.md"
TWO_ORG = TESTS_DIR / "fixtures" / "portfolio-composer-two-organization"
SKILL = REPO / "operations" / "skills" / "file-router" / "SKILL.md"
INBOX_CARD = REPO / "operations" / "templates" / "project-bins" / "_inbox" / "README.md"
SCHEMA = REPO / "core" / "schemas" / "sqlite-index-schema.md"
SWEEP_STANDARD = REPO / "core" / "standards" / "c2-intake-sweep-path-a.md"

KEY = "owner_org_id"
HEADING = "### Which organization this run serves"
HOLD_SECTION = "NOT PLACED (no organization)"
KEY_WITH_VALUE = re.compile(r"owner_org_id:[ \t]*[a-z0-9]")
QUERIES = {"blast-radius": ("changed_file=a-fdd.md",), "orphan": (), "staleness": ("domain=managed",),
           "portfolio-rollup": (), "cross-project-deps": (), "domain-c-staleness": (),
           "frontmatter-completeness": ()}
A_ROW, B_ROW = re.compile(r"\ba-(?:fdd|plan|rollup|draft)\.md|\bproj-a\b"), \
    re.compile(r"\bb-(?:fdd|plan|rollup|draft)\.md|\bproj-b\b")


# --------------------------------------------------------------------------- #
# Trees, runs and reads.
# --------------------------------------------------------------------------- #

def fm(path: Path, key: str, value) -> None:
    """Set (or, with value None, delete) one top-level frontmatter line of a temp file."""
    text = path.read_text(encoding="utf-8")
    end = text.index("\n---\n", 3)
    lines = [ln for ln in text[4:end].split("\n") if not ln.startswith(key + ":")]
    if value is not None:
        lines.append(f"{key}: {value}")
    path.write_text("---\n" + "\n".join(lines) + text[end:], encoding="utf-8")


def write(base: Path, rel: str, text: str) -> Path:
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def doc(root: Path, rel: str, project: str, folder: str, *, domain="managed", extra="",
        state="active") -> Path:
    """One indexable file: the eleven core-stamped fields, then `extra` lines."""
    name = rel.rsplit("/", 1)[-1]
    path = write(root, rel, (
        f"---\npath: {rel}\nfilename: {name}\nfile_format: md\ndomain: {domain}\ntype: plan\n"
        f"project: {project}\nfolder: {folder}\nmanaged_by: file-router\n"
        f"lifecycle_state: {state}\nlifecycle_changed: 2026-06-03\n"
        f"trust_category: controlled-truth\ncreated_date: 2026-06-03\n{extra}---\n# {name}\n"))
    os.utime(path, (1782907200, 1782907200))          # 2026-07-01, after every created_date
    return path


def project(pid: str, portfolio=None, key=None) -> str:
    return (f"---\nid: {pid}\nentity_type: Project\nproject_id: {pid}\nstatus: ACTIVE\n"
            + (f"portfolio_id: {portfolio}\n" if portfolio else "")
            + (f"{KEY}: {key}\n" if key else "") + f"---\n# {pid} (test)\n")


def portfolio(pid: str, key=None) -> str:
    return (f"---\nid: {pid}\nentity_type: Portfolio\nlifecycle_state: active\nportfolio_id: {pid}\n"
            + (f"{KEY}: {key}\n" if key else "") + "---\n# Portfolio record (test)\n")


def edge(verb: str, target: str) -> str:
    return (f"relationships:\n  - type: {verb}\n    target: {target}\n    evidence: test\n"
            f"    created_date: 2026-06-03\n")


def sandbox(tmp: Path, *, content=True) -> tuple:
    """(ws, root): the two-organization fixture, plus indexable files in proj-a, proj-b, an
    archived org-a project and two places outside every project."""
    ws = (tmp / "ws").resolve()
    root = ws / "projects"
    shutil.copytree(TWO_ORG, root)
    (ws / "inst").mkdir()
    (ws / "home").mkdir()
    if content:
        write(root, "Archive/proj-old/PROJECT.md", project("proj-old", "port-a"))
        doc(root, "proj-a/2-Delivery/a-fdd.md", "proj-a", "2-Delivery")
        doc(root, "proj-b/2-Delivery/b-fdd.md", "proj-b", "2-Delivery")
        doc(root, "proj-a/1-Governance/a-plan.md", "proj-a", "1-Governance")
        doc(root, "proj-b/1-Governance/b-plan.md", "proj-b", "1-Governance",
            extra=edge("DEPENDS_ON", "a-fdd.md"))
        doc(root, "Archive/proj-old/1-Governance/old-plan.md", "Archive", "1-Governance",
            extra=edge("DEPENDS_ON", "a-fdd.md"))
        for side in "ab":
            doc(root, f"proj-{side}/_generated/{side}-rollup.md", f"proj-{side}", "_generated",
                domain="generated", state="published", extra=f"source_inputs: [{side}-fdd.md]\n")
            doc(root, f"proj-{side}/_generated/{side}-draft.md", f"proj-{side}", "_generated",
                domain="generated", state="staged")
        doc(root, "_pmo/terms.md", "_pmo", "_pmo", extra=f"{KEY}: org-a\n")
        doc(root, "Reference/loose.md", "Reference", "Reference", extra=f"{KEY}: org-b\n")
    return ws, root


def env_for(ws: Path, **extra) -> dict:
    """The caller's environment without anything that names a live install."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("PMO_", "CLAUDE", "GIT_", "XDG_"))}
    env.update(HOME=str(ws / "home"), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               PMO_LOCALIZED_NEEDLES=str(ws / "inst" / "needles.txt"),
               PMO_PEOPLE_ROSTER=str(ws / "inst" / "roster.yaml"))
    env.update({k: str(v) for k, v in extra.items()})
    return env


def run(ws: Path, tool: Path, *args, **env) -> tuple:
    proc = subprocess.run([sys.executable, str(tool), *map(str, args)], capture_output=True,
                          text=True, env=env_for(ws, **env), cwd=str(ws), timeout=180)
    return proc.returncode, proc.stdout, proc.stderr


# The builder's own command line, once for each list of arguments on stdin.
EACH = """
import contextlib, importlib.util, io, json, sys
spec = importlib.util.spec_from_file_location("builder", sys.argv[1])
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
got = []
for args in json.load(sys.stdin):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = b.main(args)
        except SystemExit as exc:
            code = exc.code
    got.append((code, out.getvalue(), err.getvalue()))
print(json.dumps(got))
"""


def run_each(ws: Path, calls: list) -> list:
    """What run() gives for each list of builder arguments in `calls`, all in one process."""
    proc = subprocess.run([sys.executable, "-c", EACH, str(BUILDER)], capture_output=True, text=True,
                          input=json.dumps([[str(a) for a in args] for args in calls]),
                          env=env_for(ws), cwd=str(ws), timeout=180)
    assert proc.returncode == 0, f"run_each exit {proc.returncode}: {proc.stderr[-400:]}"
    return [tuple(got) for got in json.loads(proc.stdout)]


def answer(ws: Path, tool: Path, *args) -> tuple:
    """(exit code, the --json answer or {}, stderr) of one resolver call."""
    rc, out, err = run(ws, tool, *args, "--json")
    try:
        return rc, json.loads(out), err
    except ValueError:
        return rc, {}, err


def build(ws: Path, root: Path, name="idx.db", **env) -> tuple:
    """(db, stdout, stderr) of one rebuild; a rebuild that finds anything fails the arm."""
    db = ws / name
    rc, out, err = run(ws, BUILDER, "--rebuild", "--db", db, "--root", root,
                       "--workspace-root", ws, **env)
    assert rc == 0, f"rebuild exit {rc}: {(out + err).strip()[-400:]}"
    return db, out, err


def owners(db: Path) -> dict:
    conn = sqlite3.connect(str(db))
    try:
        return dict(conn.execute(f"SELECT path, {KEY} FROM files ORDER BY path"))
    finally:
        conn.close()


def asking(db: Path, name: str, *more) -> tuple:
    """The builder arguments of one named query."""
    return ("--query", name, "--db", db, *(a for kv in QUERIES[name] for a in ("--param", kv)), *more)


def query(ws: Path, db: Path, name: str, *more) -> tuple:
    return run(ws, BUILDER, *asking(db, name, *more))


ARMS = []


def arm(fn):
    ARMS.append(fn)
    return fn


def expect(problems: list, cond, msg: str) -> None:
    if not cond:
        problems.append(msg)


def expect_says(problems: list, where: str, text: str, *sentences) -> None:
    """Each sentence stands in the text whole, line breaks aside."""
    flat = " ".join(text.split())
    for sentence in sentences:
        expect(problems, sentence in flat, f"{where} does not say: {sentence[:90]}")


def section(text: str, heading: str) -> str:
    """The body under one exact heading, up to the next heading of its level or above. A `#`
    line in a code fence is a comment, not a heading."""
    level = len(heading) - len(heading.lstrip("#"))
    m = re.search(rf"(?m)^{re.escape(heading)}[ \t]*$", text)
    if not m:
        return ""
    body = text[m.end():]
    prose = re.sub(r"(?ms)^```.*?^```", lambda f: " " * len(f.group()), body)
    end = re.search(rf"(?m)^#{{1,{level}}} ", prose)
    return body[:end.start()] if end else body


# --------------------------------------------------------------------------- #
# The router's block, run as its text states it.
# --------------------------------------------------------------------------- #

COMMAND = re.compile(r"`python3 core/deploy/tools/([a-z-]+\.py)([^`]*)`")


class Router:
    """The block's rules, parsed from the skill. Nothing here supplies a rule the text does
    not state: with a condition gone from the text, the item it would hold is filed."""

    def __init__(self, ws: Path, root: Path):
        self.ws, self.root = ws, root
        self.block = section(SKILL.read_text(encoding="utf-8"), HEADING)
        assert self.block, "the skill has no organization block"
        parts = re.split(r"(?m)^(\d+)\. ", self.block)
        self.step = {int(n): body for n, body in zip(parts[1::2], parts[2::2])}
        bullets = re.findall(r"(?m)^ {3}- (.+)$", self.step[1])
        self.exits = [b.split(":", 1) for b in bullets if re.match(r"(?:Exit|Any other exit)\b", b)]
        items = re.findall(r"(?m)^ {3}- (.+)$", self.step[3])
        self.inside = next((b for b in items if b.startswith("**A destination inside")), "")
        self.outside = next((b for b in items if b.startswith("**A destination in no")), "")
        self.staging = next((b for b in items if "`Transcripts/`" in b), "")

    def call(self, text: str, fill: dict) -> tuple:
        """Run the one command `text` states, its placeholders filled from `fill`."""
        found = COMMAND.findall(text)
        assert len(found) == 1, f"{len(found)} commands where one was expected"
        args = re.findall(r"<[^>]+>|\S+", found[0][1])
        unknown = [a for a in args if a.startswith("<") and a not in fill]
        assert not unknown, f"placeholders with no meaning here: {unknown}"
        args = [str(fill.get(a, a)) for a in args if a != "--json"]
        return answer(self.ws, TOOLS_DIR / found[0][0], *args)

    def rule(self, code: int, rung) -> str:
        """The action step 1 states for one answer, or the "any other exit" one."""
        other = ""
        for head, action in self.exits:
            if head.startswith("Any other exit"):
                other = action
                continue
            for part in re.split(r", or ", head):
                if re.search(rf"\b[Ee]xit {code}\b", part) and (
                        ("any other rung" in part and rung != "inert")
                        or ("rung `inert`" in part and rung == "inert")
                        or "rung" not in part):
                    return action
        return other

    def start(self, *, named=None, choose=None, scheduled=False) -> dict:
        """Step 1: {"do": unchanged | serve | stop, "org", "code", "asked"}."""
        text, fill = self.step[1], {"<projects folder>": self.root}
        found = COMMAND.search(text)
        assert found, "step 1 states no command"
        command = found.group(0)
        if named:
            assert "adding `--org <organization_id>`" in text, "step 1 never passes --org"
            command = command[:-1] + " --org <organization_id>`"
            fill["<organization_id>"] = named
        code, ans, err = self.call(command, fill)
        action = self.rule(code, ans.get("rung"))
        out = {"code": code, "org": None, "asked": None, "stderr": err}
        if "asks the operator which organization" in action:
            if scheduled and "A scheduled run never asks" in action:
                return {**out, "do": "stop"}
            listed = ans.get("active_organizations") if "`active_organizations`" in action else None
            return {**out, "do": "serve", "org": choose, "asked": listed}
        if "serves the `organization_id`" in action:
            return {**out, "do": "serve", "org": ans.get("organization_id")}
        if "route as the rest of this skill says" in action:
            return {**out, "do": "unchanged"}
        return {**out, "do": "stop" if "file nothing" in action else "unruled"}

    def place(self, item: Path, folder: Path, served: str, *, in_project=True) -> tuple:
        """Steps 3 and 4 for one item: (filed or held, exit code, the answer)."""
        rule = self.inside if in_project else self.outside
        assert rule, "step 3 states no rule for this destination"
        if in_project and re.search(r"`owner_org_id`.*inside a project is held", self.step[4]) \
                and KEY_WITH_VALUE.search(item.read_text(encoding="utf-8")):
            return "held", None, {}
        dest = folder
        if in_project and "nearest existing ancestor" in rule:
            while not dest.exists():
                dest = dest.parent
        code, ans, _err = self.call(rule, {
            "<projects folder>": self.root, "<served organization_id>": served,
            "<absolute destination folder>": dest, "<workspace root>": self.ws,
            "<absolute destination file>": folder / item.name, "<item>": item})
        allowed = re.findall(r"File the item only on exit (\d+)", rule)
        filed = not allowed or str(code) in allowed
        if "`organization_id` is the served organization" in rule:
            filed = filed and ans.get("organization_id") == served
        if "`lifecycle_state` is `active`" in rule:
            filed = filed and ans.get("lifecycle_state") == "active"
        return ("filed" if filed else "held"), code, ans


def inbox_item(root: Path, name="new-item.md", key=None) -> Path:
    return write(root, f"proj-a/_inbox/{name}",
                 "---\ntitle: New item\n" + (f"{KEY}: {key}\n" if key else "") + "---\n# New item\n")


@arm
def ac1_block_present(tmp: Path) -> list:
    """The block closes Routing Targets, carries its nine steps, and names each call once."""
    p = []
    text = SKILL.read_text(encoding="utf-8")
    ws, root = sandbox(tmp, content=False)
    r = Router(ws, root)
    expect(p, text.count(HEADING) == 1, f"{text.count(HEADING)} blocks, want 1")
    expect(p, HEADING in section(text, "## Routing Targets"), "the block is not in Routing Targets")
    expect(p, sorted(r.step) == list(range(1, 10)), f"steps {sorted(r.step)}, want 1 to 9")
    expect(p, "portfolio-writeback-contract.md` § 8.6" in r.block, "no pointer to the contract")
    calls = [name for name, _args in COMMAND.findall(r.block)]
    expect(p, calls == [PER_RUN.name, PER_RUN.name, PER_PATH.name], f"calls {calls}")
    return p


@arm
def ac1_deciding_sentences(tmp: Path) -> list:
    """Reads sentences: each rule of the block that decides whether an item is filed, held or
    left alone, and whom the run serves, whole."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r = Router(ws, root)
    for where, text, *rules in (
            ("step 1", r.step[1],
             "a client, vendor or other party company the request mentions is never passed as `--org`.",
             "Exit 30 (two or more active organizations, none named): an interactive run asks the "
             "operator which organization it serves, listing `active_organizations`, and serves the "
             "one chosen. A scheduled run never asks: it files nothing and says so in its run summary",
             "Any other exit: file nothing and report the resolver's reason.",
             'A stop is never read as "no organization named", and the run never falls back to '
             "another organization."),
            ("step 3, inside a project", r.inside,
             "When the folder does not exist yet, name its nearest existing ancestor. File the item "
             "only on exit 0. Exit 33 means the project belongs to another organization: hold the "
             "item for that organization's own run. At any other exit, hold the item."),
            ("step 3, in no project", r.outside,
             "File the item only on exit 0 when `organization_id` is the served organization and "
             "`lifecycle_state` is `active`; the exit code alone does not say either. Exit 10 means "
             "no organization claims the folder: hold the item, so the operator can add an "
             "`owned_paths` entry. Exit 20 marks a leak-risk destination: never write there. At any "
             "other answer, hold the item."),
            ("step 3, Transcripts/", r.staging,
             "It takes no call and counts as organization-neutral."),
            ("step 4", r.step[4],
             "whose destination is inside a project is held: a project's files carry no key."),
            ("step 5", r.step[5],
             "makes step 3's call on the source project and on the destination, and moves only when "
             "both answer exit 0."),
            ("step 6", r.step[6],
             "**A held item stays where it is**, unmoved, and is listed under `NOT PLACED (no "
             "organization)` in the summary with its reason: the answer's class where it has one, and "
             "the exit code. An item held by step 4 gives its own key as the reason."),
            ("step 7", r.step[7],
             "this skill takes none of the steps above: it writes nothing and returns only the "
             "destination. Layer 2 still asks for each project there, and an item step 6 would "
             "hold gets no destination. The sweep's dispatcher makes the call for each placed file"),
            ("step 8", r.step[8],
             "**This skill never writes `owner_org_id`.** Only the migration harness writes it."),
            ("the closing line", r.block,
             "With zero or one organization nothing is held, and the run is the run it is without "
             "Organization records, with one exception: a run asked to serve an organization the "
             "records do not hold files nothing.")):
        expect_says(p, where, text, *rules)
    return p


@arm
def ac1_never_from_content(tmp: Path) -> list:
    """Reads the block's introduction: the resolvers place an item, its content never does."""
    p = []
    ws, root = sandbox(tmp, content=False)
    intro = re.split(r"(?m)^1\. ", Router(ws, root).block)[0]
    expect_says(p, "the introduction", intro,
                "With two or more organizations a run serves one of them, and files an item only where "
                "the resolvers say that organization owns the destination, by the rules in",
                "It never works the answer out from the item's content.")
    return p


@arm
def ac1_report_line(tmp: Path) -> list:
    """Reads step 9: the summary, not a stakeholder's page, names each routed line's
    organization, and only with two or more."""
    p = []
    ws, root = sandbox(tmp, content=False)
    expect_says(p, "step 9", Router(ws, root).step[9],
                "**Report off the stakeholder surface.** With two or more organizations each routed "
                "line in the summary carries `org: <organization_id>`. At zero or one organization, "
                "omit it.")
    return p


@arm
def ac1_run_level_inert(tmp: Path) -> list:
    """Zero or one organization: the run routes unchanged, except that one asked to serve an
    organization the records do not hold files nothing. Control: two do not."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r = Router(ws, root)
    got = r.start(choose="org-a")
    expect(p, got["do"] == "serve", f"control, two organizations: {got}")
    (root / "_config/org-b.md").unlink()
    got = r.start()
    expect(p, (got["do"], got["code"]) == ("unchanged", 0), f"one organization: {got}")
    got = r.start(named="org-unknown")
    expect(p, (got["do"], got["code"]) == ("stop", 13), f"one organization, unknown named: {got}")
    (root / "_config/org-a.md").unlink()
    got = r.start()
    expect(p, (got["do"], got["code"]) == ("unchanged", 10), f"zero organizations: {got}")
    got = r.start(named="org-unknown")
    expect(p, (got["do"], got["code"]) == ("stop", 13), f"zero organizations, one named: {got}")
    return p


@arm
def ac1_run_level_stop(tmp: Path) -> list:
    """Un-migrated data, no active organization, and a named organization that is closed or
    unknown each stop the run, and step 1 rules out serving another one instead. Control: a
    named active one is served."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r = Router(ws, root)
    got = r.start(named="org-b")
    expect(p, (got["do"], got["org"], got["code"]) == ("serve", "org-b", 0), f"control: {got}")
    got = r.start(named="org-unknown")
    expect(p, (got["do"], got["code"]) == ("stop", 13), f"unknown: {got}")
    fm(root / "_config/org-b.md", "lifecycle_state", "closed")
    got = r.start(named="org-b")
    expect(p, (got["do"], got["code"]) == ("stop", 31), f"closed: {got}")
    fm(root / "_config/org-a.md", "lifecycle_state", "closed")
    got = r.start()
    expect(p, (got["do"], got["code"]) == ("stop", 32), f"none active: {got}")
    for side in "ab":
        fm(root / f"_config/org-{side}.md", "lifecycle_state", "active")
        fm(root / f"_config/port-{side}/portfolio-record.md", KEY, None)
    got = r.start()
    expect(p, (got["do"], got["code"]) == ("stop", 2) and "add-organization" in got["stderr"],
           f"un-migrated: {got}")
    expect(p, "the run never falls back to another organization" in " ".join(r.step[1].split()),
           "step 1 lets a stopped run serve another organization")
    return p


@arm
def ac1_resolver_missing_files_nothing(tmp: Path) -> list:
    """Reads sentences: with no resolver to run, two or more organizations, or a count nobody
    can read, file nothing and hand over the command. Control: at most one routes unchanged."""
    p = []
    ws, root = sandbox(tmp, content=False)
    text = " ".join(Router(ws, root).step[2].split())
    held = re.search(r"Two or more, or a count this skill cannot read: ([^.]+)\.", text)
    expect(p, held and held.group(1).startswith("file nothing and hand the operator step 1's command"),
           f"two or more: {held.group(1) if held else 'no rule'}")
    expect(p, "At most one candidate: route unchanged." in text, "control: at most one")
    return p


@arm
def ac1_run_level_only_active(tmp: Path) -> list:
    """One of two organizations closed: the other is served, each item is still resolved, and
    one bound for the closed organization's project is held."""
    p = []
    ws, root = sandbox(tmp, content=False)
    fm(root / "_config/org-b.md", "lifecycle_state", "closed")
    r, item = Router(ws, root), inbox_item(root)
    got = r.start()
    expect(p, (got["do"], got["org"], got["asked"]) == ("serve", "org-a", None), f"run: {got}")
    expect(p, r.place(item, root / "proj-a", "org-a")[:2] == ("filed", 0), "org-a's own project")
    got = r.place(item, root / "proj-b", "org-a")
    expect(p, got[:2] == ("held", 31), f"the closed organization's project: {got}")
    return p


@arm
def ac1_run_level_asks_at_30(tmp: Path) -> list:
    """Two active and none named: an interactive run asks, listing the active organizations,
    and serves the answer; a scheduled run files nothing and never asks."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r = Router(ws, root)
    for choice in ("org-a", "org-b"):
        got = r.start(choose=choice)
        expect(p, (got["do"], got["code"], got["org"], got["asked"])
               == ("serve", 30, choice, ["org-a", "org-b"]), f"interactive {choice}: {got}")
    got = r.start(choose="org-a", scheduled=True)
    expect(p, (got["do"], got["code"], got["asked"]) == ("stop", 30, None), f"scheduled: {got}")
    expect(p, "never passed as `--org`" in r.step[1], "a party company is not excluded")
    return p


@arm
def ac1_placed_resolved(tmp: Path) -> list:
    """An item bound for the served organization's project is filed, for each organization."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r, item = Router(ws, root), inbox_item(root)
    for side in "ab":
        got = r.place(item, root / f"proj-{side}", f"org-{side}")
        expect(p, got[:2] == ("filed", 0) and got[2].get("organization_id") == f"org-{side}",
               f"proj-{side}: {got}")
    return p


@arm
def ac1_other_organization_held_at_33(tmp: Path) -> list:
    """An item bound for another organization's project is held at exit 33. Control: that
    organization's own run files it."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r, item = Router(ws, root), inbox_item(root)
    got = r.place(item, root / "proj-b", "org-a")
    expect(p, got[:2] == ("held", 33), f"org-a's run, proj-b: {got}")
    expect(p, r.place(item, root / "proj-b", "org-b")[0] == "filed", "control: org-b's run")
    expect_says(p, "step 3, inside a project", r.inside,
                "Exit 33 means the project belongs to another organization: hold the item for that "
                "organization's own run.")
    return p


@arm
def ac1_staging_resolved(tmp: Path) -> list:
    """The staging and hold folders resolve through their project."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r, item = Router(ws, root), inbox_item(root)
    for rel in ("_inbox", "_inbox/_unsorted", "_generated"):
        (root / "proj-a" / rel).mkdir(parents=True, exist_ok=True)
        got = r.place(item, root / "proj-a" / rel, "org-a")
        expect(p, got[:2] == ("filed", 0), f"{rel}: {got}")
        expect(p, f"`{rel}/`" in r.inside, f"the block does not name {rel}/")
    return p


@arm
def ac1_new_subfolder_ancestor(tmp: Path) -> list:
    """A destination folder that does not exist yet resolves through its nearest ancestor.
    Control: the resolver itself refuses the missing path, with an exit code and no class."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r, item = Router(ws, root), inbox_item(root)
    missing = root / "proj-a" / "4-Evidence" / "Transcripts" / "Topic-Sessions"
    got = r.place(item, missing, "org-a")
    expect(p, got[:2] == ("filed", 0), f"missing subfolder: {got}")
    rc, ans, _err = answer(ws, PER_RUN, "--root", root, "--project", missing)
    expect(p, rc == 3 and "class" not in ans, f"control: the missing folder itself: {rc} {ans}, want 3")
    return p


@arm
def ac1_placed_held(tmp: Path) -> list:
    """A project whose portfolio has no owner, or an unreadable one, holds the item."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r, item = Router(ws, root), inbox_item(root)
    write(root, "_config/port-u/portfolio-record.md", portfolio("port-u"))
    write(root, "_config/port-x/portfolio-record.md", portfolio("port-x", "org-gone"))
    write(root, "proj-u/PROJECT.md", project("proj-u", "port-u"))
    write(root, "proj-x/PROJECT.md", project("proj-x", "port-x"))
    for name, code in (("proj-u", 11), ("proj-x", 13)):
        got = r.place(item, root / name, "org-a")
        expect(p, got[:2] == ("held", code), f"{name}: {got}")
    expect(p, item.is_file(), "the held item moved")
    expect_says(p, "step 6", r.step[6],
                "**A held item stays where it is**, unmoved, and is listed under `NOT PLACED (no "
                "organization)` in the summary with its reason")
    return p


@arm
def ac1_noproject_held(tmp: Path) -> list:
    """A folder outside every project that no organization claims holds the item."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r, item = Router(ws, root), inbox_item(root)
    got = r.place(item, ws / "Non-Project", "org-a", in_project=False)
    expect(p, got[:2] == ("held", 10), f"Non-Project: {got}")
    expect_says(p, "Multi-Project Routing", section(
        SKILL.read_text(encoding="utf-8"), "## Multi-Project Routing"),
        "With two or more organizations, `Non-Project/` takes the item only when § Which "
        "organization this run serves, step 3, files it there")
    return p


@arm
def ac1_noproject_owned(tmp: Path) -> list:
    """A no-project item is filed only when the per-path resolver names the organization the
    run serves; the same folder holds it for the other organization's run."""
    p = []
    ws, root = sandbox(tmp, content=False)
    fm(root / "_config/org-a.md", "owned_paths", "[work/org-a]")
    r, item = Router(ws, root), inbox_item(root)
    got = r.place(item, ws / "work/org-a", "org-a", in_project=False)
    expect(p, got[:2] == ("filed", 0), f"org-a's run: {got}")
    got = r.place(item, ws / "work/org-a", "org-b", in_project=False)
    expect(p, got[:2] == ("held", 0), f"org-b's run: {got}")
    return p


@arm
def ac1_noproject_closed_held(tmp: Path) -> list:
    """The per-path resolver answers 0 for a closed organization's folder, so the state is
    read too. Control: the same folder while the organization is active."""
    p = []
    ws, root = sandbox(tmp, content=False)
    fm(root / "_config/org-b.md", "owned_paths", "[work/org-b]")
    r, item = Router(ws, root), inbox_item(root)
    got = r.place(item, ws / "work/org-b", "org-b", in_project=False)
    expect(p, got[:2] == ("filed", 0), f"control, active: {got}")
    fm(root / "_config/org-b.md", "lifecycle_state", "closed")
    got = r.place(item, ws / "work/org-b", "org-b", in_project=False)
    expect(p, got[:2] == ("held", 0) and got[2].get("lifecycle_state") == "closed", f"closed: {got}")
    return p


@arm
def ac1_keyed_payload_rule(tmp: Path) -> list:
    """An item that carries an owner key is held off a project. Control: the same item
    without the key is filed."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r = Router(ws, root)
    got = r.place(inbox_item(root, "keyed.md", key="org-a"), root / "proj-a", "org-a")
    expect(p, got[0] == "held", f"keyed: {got}")
    got = r.place(inbox_item(root, "plain.md"), root / "proj-a", "org-a")
    expect(p, got[0] == "filed", f"control, unkeyed: {got}")
    return p


@arm
def ac1_payload_key_held(tmp: Path) -> list:
    """An item keyed to one organization and bound for a folder another claims is held at exit
    14, because the call passes the item. Controls: unkeyed, or keyed to the folder's own
    organization, it is filed there."""
    p = []
    ws, root = sandbox(tmp, content=False)
    fm(root / "_config/org-a.md", "owned_paths", "[work/org-a]")
    r = Router(ws, root)
    for key, want in (("org-b", ("held", 14)), (None, ("filed", 0)), ("org-a", ("filed", 0))):
        got = r.place(inbox_item(root, f"for-{key}.md", key=key), ws / "work/org-a", "org-a",
                      in_project=False)
        expect(p, got[:2] == want, f"keyed {key}: {got}, want {want}")
    return p


@arm
def ac1_cross_project_both_ends(tmp: Path) -> list:
    """A cross-project move runs the check on both projects, and moves within one
    organization only."""
    p = []
    ws, root = sandbox(tmp, content=False)
    write(root, "proj-a2/PROJECT.md", project("proj-a2", "port-a"))
    r, item = Router(ws, root), inbox_item(root)
    ends = lambda src, dst: [r.place(item, root / x, "org-a")[0] for x in (src, dst)]  # noqa: E731
    expect(p, ends("proj-a", "proj-a2") == ["filed", "filed"], "one organization")
    expect(p, ends("proj-a", "proj-b") == ["filed", "held"], "two organizations")
    expect_says(p, "step 5", r.step[5],
                "**A cross-project move (Direction 4)** makes step 3's call on the source project and "
                "on the destination, and moves only when both answer exit 0.")
    expect_says(p, "Direction 4", section(
        SKILL.read_text(encoding="utf-8"),
        "### Direction 4 — Cross-project routing (out to another project's tree)"),
        "With two or more organizations, the source project and the resolved project must belong to "
        "the same organization: § Which organization this run serves, step 5, checks both before the "
        "approval gate, and the file is held where it is when either check fails.")
    return p


@arm
def ac1_dispatcher_path_unchanged(tmp: Path) -> list:
    """As the sweep's placement step the skill makes no call and writes nothing; the
    dispatcher's own rule in the sweep standard still reads as it did."""
    p = []
    ws, root = sandbox(tmp, content=False)
    r = Router(ws, root)
    expect(p, "§ 11" in r.step[7] and "`--org`" not in r.step[7],
           "step 7 does not point at the dispatcher's own rule")
    expect_says(p, "step 7", r.step[7],
                "**As the placement step of the ambient intake sweep**, this skill takes none of the "
                "steps above: it writes nothing and returns only the destination.")
    expect(p, "one `--project <absolute path of the destination>` call per placed file, never `--org`"
           in SWEEP_STANDARD.read_text(encoding="utf-8"), "the sweep standard's rule moved")
    return p


@arm
def ac1_not_placed_section(tmp: Path) -> list:
    """The summary lists the holds and each routed line's organization, and every pipeline
    resolves before it routes."""
    p = []
    text = SKILL.read_text(encoding="utf-8")
    output = section(text, "## Output Format")
    expect(p, f"{HOLD_SECTION}: [count]" in output, "no hold section in the summary")
    expect(p, "org: <organization_id>" in output, "a routed line carries no organization")
    expect(p, "reason: [class, if it has one], exit [code]" in output, "a held line's reason")
    for name in ("### For Transcripts", "### For Jira Exports", "### For All Other Files"):
        steps = re.findall(r"(?m)^\d+\. (.+)$", section(text, name))
        expect(p, steps and "destination's organization" in steps[0], f"{name}: step 1 is {steps[:1]}")
    expect(p, HOLD_SECTION in section(text, "## Reversibility Discipline"),
           "a held item has no reversibility tier")
    modes = section(text, "## Domain-Specific Failure Modes")
    mode = section(modes, "### Organization inferred from content when the destination does not "
                          "resolve — PROC")
    for field in ("Signature", "Conditional", "Root cause", "Mitigation", "Principal response"):
        expect(p, f"**{field}" in mode, f"the failure mode has no {field}")
    expect_says(p, "the failure mode", mode, f"list it under `{HOLD_SECTION}` with the answer's "
                "class where it has one, and the exit code,")
    return p


@arm
def ac1_never_writes_key(tmp: Path) -> list:
    """The skill writes no owner key, and says so where it stamps."""
    p = []
    text = SKILL.read_text(encoding="utf-8")
    expect(p, not KEY_WITH_VALUE.search(text), "the skill shows an owner key with a value")
    stamp = section(text, "## Frontmatter Stamping")
    expect_says(p, "the stamp section", stamp,
                "- **No owner key:** file-router never writes `owner_org_id` into a stamp or a sidecar")
    expect(p, f"\n{KEY}:" not in stamp, "the stamp block carries the key")
    expect(p, "§ Keying at two or more organizations" in section(text, HEADING),
           "no pointer to the keying rule")
    return p


@arm
def fm5_post_sweep_names_org_hold(tmp: Path) -> list:
    """Both post-sweep statements name the organization hold, and neither says "empty except"."""
    p = []
    for label, text, rule in (
            ("the skill", section(SKILL.read_text(encoding="utf-8"), "## Single Inbox & Daily Sweep"),
             "With two or more organizations, a confidently-classified file whose destination "
             "resolves to no organization, or an item without a clear match that step 6 holds, "
             "stays where it arrived, unmoved, and is counted under "
             f"`{HOLD_SECTION}`"),
            ("the _inbox/ card", INBOX_CARD.read_text(encoding="utf-8"),
             "with two or more organizations — any confidently-classified file whose destination "
             "resolves to no organization, left where it arrived and counted under "
             f"`{HOLD_SECTION}` in file-router's summary.")):
        expect_says(p, label, text, rule)
        expect(p, "empty except" not in text, f"{label}: still says empty except")
        expect(p, "_unsorted/" in text, f"{label}: control, the other hold is gone")
    return p


# --------------------------------------------------------------------------- #
# The column.
# --------------------------------------------------------------------------- #

@arm
def ac2_schema_column(tmp: Path) -> list:
    """The schema's `files` table and indexes are the ones the builder creates, the new column
    and index included."""
    p = []
    text = SCHEMA.read_text(encoding="utf-8")
    ddl = re.search(r"CREATE TABLE files \((.*?)\n\);", text, flags=re.S)
    expect(p, ddl, "no files table in the schema")
    want = re.findall(r"(?m)^ {4}([a-z_]+) +(?:INTEGER|TEXT)\b", ddl.group(1)) if ddl else []
    ws, root = sandbox(tmp)
    conn = sqlite3.connect(str(build(ws, root)[0]))
    have = [r[1] for r in conn.execute("PRAGMA table_info(files)")]
    indexes = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index' "
                                          "AND name LIKE 'idx_files_%'")}
    conn.close()
    expect(p, KEY in want, "the schema declares no owner column")
    expect(p, sorted(want) == sorted(have), f"schema and database differ: {set(want) ^ set(have)}")
    doc_indexes = set(re.findall(r"CREATE INDEX (idx_files_\w+)", text))
    expect(p, "idx_files_owner_org" in indexes and doc_indexes == indexes,
           f"indexes differ: {doc_indexes ^ indexes}")
    expect(p, "Owner column data flow" in text, "no data-flow table")
    return p


@arm
def ac2_column_stored(tmp: Path) -> list:
    """Each project's files store that project's organization; the summary counts, unnamed."""
    p = []
    ws, root = sandbox(tmp)
    db, out, err = build(ws, root)
    got = owners(db)
    expect(p, got.get("proj-a/1-Governance/a-plan.md") == "org-a", f"a-plan: {got}")
    expect(p, got.get("proj-b/1-Governance/b-plan.md") == "org-b", f"b-plan: {got}")
    line = [ln for ln in out.splitlines() if ln.startswith("owners\t")]
    expect(p, line == ["owners\tresolved=9\tunassigned=0\tunreadable=0\toutside-project=2\terror=0"],
           f"summary line {line}")
    expect(p, "org-a" not in out + err and "org-b" not in out + err, "the summary names an id")
    return p


@arm
def ac2_unassigned_null(tmp: Path) -> list:
    """An unowned portfolio's project stores NULL. Control: its sibling stores its owner."""
    p = []
    ws, root = sandbox(tmp)
    fm(root / "_config/port-b/portfolio-record.md", KEY, None)
    got = owners(build(ws, root)[0])
    expect(p, got["proj-b/1-Governance/b-plan.md"] is None, f"b-plan: {got}")
    expect(p, got["proj-a/1-Governance/a-plan.md"] == "org-a", f"control: {got}")
    return p


@arm
def ac2_outside_project_null(tmp: Path) -> list:
    """A file in no project stores NULL, its own owner key notwithstanding, and so does one an
    organization's owned_paths claims. Control: the per-path resolver does place both."""
    p = []
    ws, root = sandbox(tmp)
    fm(root / "_config/org-a.md", "owned_paths", "[projects/Shared]")
    doc(root, "Shared/a-note.md", "Shared", "Shared")
    got = owners(build(ws, root)[0])
    for rel, owner in (("_pmo/terms.md", "org-a"), ("Reference/loose.md", None),
                       ("Shared/a-note.md", "org-a")):
        expect(p, rel in got and got[rel] is None, f"{rel}: {got.get(rel, 'no row')}")
        if owner:
            rc, ans, _err = answer(ws, PER_PATH, root / rel, "--root", root, "--workspace-root", ws)
            expect(p, (rc, ans.get("organization_id")) == (0, owner), f"control, {rel}: {rc} {ans}")
    return p


@arm
def ac2_inert_one_org(tmp: Path) -> list:
    """One organization: every project row stores it, whatever keys exist, and none outside."""
    p = []
    ws, root = sandbox(tmp)
    (root / "_config/org-b.md").unlink()
    for side in "ab":
        fm(root / f"_config/port-{side}/portfolio-record.md", KEY, None)
    got = owners(build(ws, root)[0])
    inside = {v for k, v in got.items() if k.startswith(("proj-", "Archive/"))}
    outside = {v for k, v in got.items() if not k.startswith(("proj-", "Archive/"))}
    expect(p, inside == {"org-a"} and outside == {None}, f"{got}")
    return p


@arm
def ac2_inert_zero_org(tmp: Path) -> list:
    """No Organization record: NULL everywhere, no notice, and the same rows as before."""
    p = []
    ws, root = sandbox(tmp)
    for side in "ab":
        (root / f"_config/org-{side}.md").unlink()
    db, _out, err = build(ws, root)
    got = owners(db)
    expect(p, len(got) == 11 and set(got.values()) == {None}, f"{got}")
    expect(p, not err.strip(), f"a notice at zero organizations: {err}")
    return p


@arm
def ac2_stop_null(tmp: Path) -> list:
    """Un-migrated data: the build succeeds, stores NULL everywhere and names the tool.
    Control: with one key present it stores owners and prints no notice."""
    p = []
    ws, root = sandbox(tmp)
    db, _out, err = build(ws, root)
    expect(p, "org-a" in owners(db).values() and not err.strip(), f"control: {err}")
    for side in "ab":
        fm(root / f"_config/port-{side}/portfolio-record.md", KEY, None)
    for rel in ("_pmo/terms.md", "Reference/loose.md"):
        fm(root / rel, KEY, None)
    db, _out, err = build(ws, root)
    expect(p, set(owners(db).values()) == {None}, f"{owners(db)}")
    expect(p, "core/deploy/tools/add-organization.py" in err and err.count("\n") == 1, f"notice: {err}")
    expect(p, "org-a" not in err and "org-b" not in err, "the notice names an id")
    return p


@arm
def ac2_workspace_root(tmp: Path) -> list:
    """Without the flag the workspace root is CLAUDE_WORKSPACE_ROOT, else the folder above
    --root. One that does not hold --root evaluates nothing and says so."""
    p = []
    ws, root = sandbox(tmp)
    db = ws / "d.db"
    args = ("--rebuild", "--db", db, "--root", root)
    want = owners(build(ws, root)[0])
    for env in ({}, {"CLAUDE_WORKSPACE_ROOT": ws}):
        rc, _out, err = run(ws, BUILDER, *args, **env)
        expect(p, rc == 0 and owners(db) == want and not err.strip(), f"{env}: {rc} {err}")
    rc, _out, err = run(ws, BUILDER, *args, CLAUDE_WORKSPACE_ROOT=ws / "inst")
    expect(p, rc == 0 and set(owners(db).values()) == {None} and "--workspace-root" in err,
           f"a workspace root elsewhere: {rc} {err}")
    return p


@arm
def ac2_update_file_parity(tmp: Path) -> list:
    """An incremental update recomputes the row's owner: after a project changes portfolio,
    updating its files equals a full rebuild."""
    p = []
    ws, root = sandbox(tmp)
    db, _out, _err = build(ws, root)
    fm(root / "proj-a/PROJECT.md", "portfolio_id", "port-b")
    rel = "proj-a/1-Governance/a-plan.md"
    expect(p, owners(db)[rel] == "org-a", "before the update the row holds the old owner")
    for path in sorted((root / "proj-a").rglob("a-*.md")):
        rc, out, err = run(ws, BUILDER, "--update-file", path, "--db", db, "--root", root,
                           "--workspace-root", ws)
        expect(p, rc == 0, f"update exit {rc}: {out}{err}")
    expect(p, owners(db)[rel] == "org-b", f"after the update: {owners(db)[rel]}")
    full, _out, _err = build(ws, root, "full.db")
    code = ("import importlib.util,sys;s=importlib.util.spec_from_file_location('b',sys.argv[1]);"
            "b=importlib.util.module_from_spec(s);s.loader.exec_module(b);"
            "x,y=map(b.canonical_dump_stable,sys.argv[2:]);print(x==y,'owner_org_id' in x)")
    out = subprocess.run([sys.executable, "-c", code, str(BUILDER), str(db), str(full)],
                         capture_output=True, text=True, env=env_for(ws), timeout=120)
    expect(p, out.stdout.split() == ["True", "True"], f"stable dumps: {out.stdout}{out.stderr[-300:]}")
    return p


@arm
def ac2_missing_workspace_root(tmp: Path) -> list:
    """A workspace root that is not there, or sits in a folder nobody may read, costs the
    owners, never the rows: a rebuild stores NULL in every row at exit 0, an update stores NULL
    in its own at exit 5, each with one stderr line that names --workspace-root. Control: with
    the root in place both store the owner in silence."""
    p = []
    ws, root = sandbox(tmp)
    rel, gone, locked = "proj-a/1-Governance/a-plan.md", ws / "gone", ws / "locked"
    (locked / "inner").mkdir(parents=True)
    db = build(ws, root)[0]
    want, whole = owners(db), db.read_bytes()
    for mode in (("--rebuild",), ("--update-file", root / rel)):
        args = (*mode, "--db", db, "--root", root)
        db.write_bytes(whole)
        rc, _out, err = run(ws, BUILDER, *args, "--workspace-root", ws)
        expect(p, rc == 0 and owners(db) == want and not err.strip(), f"control {mode[0]}: {rc} {err}")
        null = dict.fromkeys(want) if mode[0] == "--rebuild" else {**want, rel: None}
        for label, flag, env in (("missing", ("--workspace-root", gone), {}),
                                 ("missing, by variable", (), {"CLAUDE_WORKSPACE_ROOT": gone}),
                                 ("unreadable", ("--workspace-root", locked / "inner"), {})):
            db.write_bytes(whole)
            locked.chmod(0)
            try:
                rc, _out, err = run(ws, BUILDER, *args, *flag, **env)
            finally:
                locked.chmod(0o755)
            expect(p, rc == (0 if mode[0] == "--rebuild" else 5) and owners(db) == null
                   and err.count("\n") == 1 and "--workspace-root" in err,
                   f"{mode[0]}, {label}: {rc} {err.strip()[-90:]}")
    return p


# The builder's own command line, with the per-path resolver raising sys.argv[2] for the one
# file named sys.argv[3]: which real file makes a lookup fail differs between Python versions.
ONE_LOOKUP_FAILS = """
import importlib.util, sys
spec = importlib.util.spec_from_file_location("builder", sys.argv[1])
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
per_path = b._resolver(b.PER_PATH_FILE)
real, error = per_path.resolve_path, getattr(per_path, sys.argv[2], RuntimeError)
def resolve_path(place, **kw):
    if place.name == sys.argv[3]:
        raise error("path")
    return real(place, **kw)
per_path.resolve_path = resolve_path
sys.exit(b.main(sys.argv[4:]))
"""


def build_failing_at(ws: Path, root: Path, db: Path, error: str, name: str,
                     mode=("--rebuild",)) -> tuple:
    proc = subprocess.run(
        [sys.executable, "-c", ONE_LOOKUP_FAILS, str(BUILDER), error, name, *map(str, mode),
         "--db", str(db), "--root", str(root), "--workspace-root", str(ws)],
        capture_output=True, text=True, env=env_for(ws), cwd=str(ws), timeout=180)
    return proc.returncode, proc.stdout, proc.stderr


def update(ws: Path, root: Path, db: Path, rel: str, *more) -> tuple:
    return run(ws, BUILDER, "--update-file", root / rel, "--db", db, "--root", root,
               "--workspace-root", ws, *more)


def owner_said(out: str) -> list:
    """The `owner=` word of an update's output, or none."""
    return re.findall(r"(?:^|\t)owner=([a-z-]*)", out)


@arm
def ac2_update_file_owner_not_looked_up(tmp: Path) -> list:
    """An update that cannot look its file's owner up stores NULL, says `owner=error`, exits 5
    and prints one line that names no organization: the run resolver stops, this file's lookup
    fails, or its PROJECT.md cannot be read. Control: the same update otherwise, exit 0."""
    p = []
    rel = "proj-a/1-Governance/a-plan.md"

    def unmigrated(root):
        for side in "ab":
            fm(root / f"_config/port-{side}/portfolio-record.md", KEY, None)
        for page in ("_pmo/terms.md", "Reference/loose.md"):
            fm(root / page, KEY, None)

    for label, spoil in (("control", None), ("the run resolver stops", unmigrated),
                         ("this file's lookup fails", "shim"),
                         ("an unreadable owned_paths", lambda root: fm(
                             root / "_config/org-a.md", "owned_paths", "nonsense")),
                         ("an unreadable PROJECT.md", lambda root: (
                             root / "proj-a/PROJECT.md").chmod(0))):
        case = tmp / re.sub(r"\W+", "-", label)
        ws, root = sandbox(case)
        db = build(ws, root)[0]
        want = owners(db)
        if spoil == "shim":
            rc, out, err = build_failing_at(ws, root, db, "ResolverPathError", "a-plan.md",
                                            ("--update-file", root / rel))
        else:
            if spoil:
                spoil(root)
            rc, out, err = update(ws, root, db, rel)
        if label == "control":
            expect(p, (rc, owner_said(out), err) == (0, ["resolved"], "") and owners(db) == want,
                   f"control: {rc} {out} {err}")
            continue
        expect(p, rc == 5, f"{label}: exit {rc}, want 5")
        expect(p, owner_said(out) == ["error"], f"{label}: said {out.strip()}")
        expect(p, err.count("\n") == 1 and "owner" in err, f"{label}: stderr {err.strip()[-120:]!r}")
        expect(p, "org-a" not in out + err and "org-b" not in out + err, f"{label}: names an id")
        expect(p, owners(db) == {**want, rel: None}, f"{label}: stored {owners(db)[rel]}")
    return p


@arm
def ac2_update_file_no_owner_is_an_answer(tmp: Path) -> list:
    """A file the records give no owner is NULL at exit 0 and in silence, and the output says
    which it was. With no Organization record nothing is looked up, whatever the workspace
    root is, and nothing is said."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "proj-x/PROJECT.md", project("proj-x", "port-none"))
    doc(root, "proj-x/1-Governance/x-plan.md", "proj-x", "1-Governance")
    fm(root / "_config/port-b/portfolio-record.md", KEY, None)
    db = build(ws, root)[0]
    for rel, word in (("proj-a/1-Governance/a-plan.md", "resolved"),
                      ("proj-b/1-Governance/b-plan.md", "unassigned"),
                      ("proj-x/1-Governance/x-plan.md", "unreadable"),
                      ("_pmo/terms.md", "outside-project")):
        rc, out, err = update(ws, root, db, rel)
        expect(p, (rc, owner_said(out), err) == (0, [word], ""), f"{rel}: {rc} {out.strip()} {err}")
        said = json.loads(update(ws, root, db, rel, "--output-format", "json")[1]).get("owner")
        expect(p, said == word, f"{rel}, json: {said}")
        expect(p, owners(db)[rel] == ("org-a" if word == "resolved" else None), f"{rel}: stored")
    for side in "ab":
        (root / f"_config/org-{side}.md").unlink()
    for where in (ws, ws / "gone"):
        rc, out, err = update(ws, root, db, "proj-a/1-Governance/a-plan.md", "--workspace-root", where)
        expect(p, (rc, owner_said(out), err) == (0, [], ""), f"no Organization record: {rc} {out} {err}")
    return p


@arm
def ac2_update_file_dangling_edges(tmp: Path) -> list:
    """An update lists its dangling edges at exit 1. When it could not look the owner up
    either, exit 5 wins and the edges are counted, not listed: nobody can say whose they are."""
    p = []
    ws, root = sandbox(tmp)
    db, rel = build(ws, root)[0], "proj-a/1-Governance/a-plan.md"
    doc(root, rel, "proj-a", "1-Governance", extra=edge("DEPENDS_ON", "gone.md"))
    for where, code, word in ((ws, 1, "resolved"), (ws / "gone", 5, "error")):
        rc, out, err = update(ws, root, db, rel, "--workspace-root", where)
        expect(p, rc == code and owner_said(out) == [word], f"{word}: exit {rc}, {out.strip()}")
        expect(p, ("\ndangling\ta-plan.md -> gone.md\t" in out) == (code == 1) and "dangling=1" in out,
               f"{word}: the edge is listed, or not, against the rule: {out.strip()}")
    return p


@arm
def ac2_update_file_inserts_owner(tmp: Path) -> list:
    """A file the index did not hold is inserted with its owner."""
    p = []
    ws, root = sandbox(tmp)
    db, rel = build(ws, root)[0], "proj-b/1-Governance/b-new.md"
    doc(root, rel, "proj-b", "1-Governance")
    expect(p, rel not in owners(db), "control: the index already holds the file")
    rc, out, err = update(ws, root, db, rel)
    expect(p, rc == 0 and out.startswith("action=inserted\t"), f"{rc} {out} {err}")
    expect(p, owners(db).get(rel) == "org-b", f"stored {owners(db).get(rel)}")
    return p


@arm
def ac2_owners_line_counts_each_class(tmp: Path) -> list:
    """One file whose lookup fails is one `error` and a NULL, and the build goes on. The
    summary line counts each class on a corpus that holds a different number of each."""
    p = []
    ws, root = sandbox(tmp)
    fm(root / "_config/port-b/portfolio-record.md", KEY, None)
    doc(root, "proj-b/1-Governance/b-note.md", "proj-b", "1-Governance")
    write(root, "proj-x/PROJECT.md", project("proj-x", "port-none"))
    for n in "123":
        doc(root, f"proj-x/1-Governance/x-{n}.md", "proj-x", "1-Governance")
    db = ws / "idx.db"
    rc, out, err = build_failing_at(ws, root, db, "ResolverPathError", "a-fdd.md")
    expect(p, rc == 0, f"exit {rc}: {err[-200:]}")
    if p:
        return p
    line = [ln for ln in out.splitlines() if ln.startswith("owners\t")]
    expect(p, line == ["owners\tresolved=4\tunassigned=5\tunreadable=3\toutside-project=2\terror=1"],
           f"summary line {line}")
    got = owners(db)
    expect(p, got["proj-a/2-Delivery/a-fdd.md"] is None, f"the failed lookup stored {got}")
    expect(p, got["proj-a/1-Governance/a-plan.md"] == "org-a", f"its sibling: {got}")
    return p


@arm
def ac2_failed_rebuild_keeps_the_index(tmp: Path) -> list:
    """A rebuild that fails part way leaves the index it was to replace, byte for byte, and no
    second file. Control: one that succeeds replaces it."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    before = db.read_bytes()
    doc(root, "proj-a/1-Governance/a-new.md", "proj-a", "1-Governance")
    rc, _out, err = build_failing_at(ws, root, db, "none", "b-plan.md")
    expect(p, rc != 0 and "RuntimeError" in err, f"control: the planted failure: {rc} {err[-200:]}")
    expect(p, db.read_bytes() == before, "the failed rebuild cost the reader the index")
    left = sorted(f.name for f in ws.glob("idx.db*"))
    expect(p, left == ["idx.db"], f"files left: {left}")
    build(ws, root)
    expect(p, "proj-a/1-Governance/a-new.md" in owners(db), "control: a good rebuild replaces it")
    return p


def before_the_column(db: Path) -> None:
    """Make `db` an index built before the owner column existed."""
    conn = sqlite3.connect(str(db))
    conn.execute("DROP INDEX idx_files_owner_org")
    conn.execute(f"ALTER TABLE files RENAME COLUMN {KEY} TO other")
    conn.commit()
    conn.close()


@arm
def ac2_update_file_old_index(tmp: Path) -> list:
    """An index built before the column existed is not updated in part: the update asks for a
    rebuild, at an exit no caller reads as an update. Control: a current index updates."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    args = ("--update-file", root / "proj-a/1-Governance/a-plan.md", "--db", db, "--root", root)
    expect(p, run(ws, BUILDER, *args)[0] == 0, "control: a current index")
    before_the_column(db)
    rc, out, err = run(ws, BUILDER, *args)
    expect(p, rc == 3 and "rebuild" in err and err.count("\n") == 1 and not out.strip(),
           f"{rc} {out} {err[-200:]}")
    return p


@arm
def ac2_determinism(tmp: Path) -> list:
    """Two rebuilds dump alike, the owner column in the dump."""
    p = []
    ws, root = sandbox(tmp)
    dumps = [run(ws, BUILDER, "--dump-canonical", "--db", build(ws, root, name)[0], "--root", root)[1]
             for name in ("one.db", "two.db")]
    expect(p, dumps[0] == dumps[1] and KEY in dumps[0] and "\torg-a" in dumps[0], "dumps differ")
    return p


@arm
def ac2_modified_date_is_utc(tmp: Path) -> list:
    """`modified_date` is the UTC day of the file's time, as ten characters and nothing more,
    whatever zone the run is in, from a rebuild and from an update, and nothing is printed: a
    Python that warns about the call that reads the time would print here."""
    p = []
    ws, root = sandbox(tmp)
    stamps = {"proj-a/1-Governance/a-plan.md": (1772668799.5, "2026-03-04"),   # 23:59:59.5 UTC
              "proj-a/2-Delivery/a-fdd.md": (1772668800, "2026-03-05"),        # the next second
              "proj-b/2-Delivery/b-fdd.md": (0, "1970-01-01")}
    for rel, (when, _day) in stamps.items():
        os.utime(root / rel, (when, when))
    for zone in ("UTC0", "AAA-14", "BBB12"):         # UTC, 14 hours ahead of it, 12 behind it
        db, _out, err = build(ws, root, f"{zone}.db", TZ=zone)
        for mode in ("rebuild", "update"):
            if mode == "update":
                for rel in stamps:
                    rc, _out, more = run(ws, BUILDER, "--update-file", root / rel, "--db", db,
                                         "--root", root, "--workspace-root", ws, TZ=zone)
                    err += more
                    expect(p, rc == 0, f"{zone}, update {rel}: exit {rc}")
            conn = sqlite3.connect(str(db))
            got = dict(conn.execute("SELECT path, modified_date FROM files"))
            conn.close()
            for rel, (_when, day) in stamps.items():
                expect(p, got[rel] == day, f"{zone}, {mode}: {rel} stored {got[rel]!r}, want {day!r}")
        expect(p, err == "", f"{zone}: stderr {err.strip()[-120:]!r}")
    return p


# --------------------------------------------------------------------------- #
# Archived and staged files, and the two resolvers' divergence.
# --------------------------------------------------------------------------- #

@arm
def ac3_archive_in_place(tmp: Path) -> list:
    """An archived project's file reads its owner through its own PROJECT.md, where it lies."""
    p = []
    ws, root = sandbox(tmp)
    rel = "Archive/proj-old/1-Governance/old-plan.md"
    db = build(ws, root)[0]
    conn = sqlite3.connect(str(db))
    row = conn.execute(f"SELECT {KEY}, project, folder FROM files WHERE path = ?", (rel,)).fetchone()
    conn.close()
    expect(p, row == ("org-a", "Archive", "1-Governance"), f"{row}")
    expect(p, (root / rel).is_file(), "the file moved")
    return p


@arm
def ac3_staging_in_place(tmp: Path) -> list:
    """A staged file reads its project's owner, its folder unchanged."""
    p = []
    ws, root = sandbox(tmp)
    doc(root, "proj-b/08-Generated/b-old-draft.md", "proj-b", "08-generated", domain="generated")
    conn = sqlite3.connect(str(build(ws, root)[0]))
    rows = dict(conn.execute(f"SELECT path, {KEY} || ' ' || folder FROM files"))
    conn.close()
    expect(p, rows.get("proj-b/_generated/b-draft.md") == "org-b _generated", f"{rows}")
    expect(p, rows.get("proj-b/08-Generated/b-old-draft.md") == "org-b 08-generated", f"{rows}")
    return p


@arm
def ac3_inbox_in_place(tmp: Path) -> list:
    """A file staged in a project's inbox, or in its hold, reads that project's owner there."""
    p = []
    ws, root = sandbox(tmp)
    for rel in ("proj-a/_inbox/a-new.md", "proj-b/_inbox/_unsorted/b-odd.md"):
        doc(root, rel, rel[:6], "_inbox")
    got = owners(build(ws, root)[0])
    expect(p, got.get("proj-a/_inbox/a-new.md") == "org-a", f"_inbox/: {got}")
    expect(p, got.get("proj-b/_inbox/_unsorted/b-odd.md") == "org-b", f"_inbox/_unsorted/: {got}")
    return p


def diverge(root: Path) -> None:
    """proj-c names no Portfolio record and carries its own key; proj-b lies in a folder org-a
    claims. The per-run resolver places both and the per-path resolver neither."""
    write(root, "proj-c/PROJECT.md", project("proj-c", "port-gone", key="org-a"))
    doc(root, "proj-c/1-Governance/c-plan.md", "proj-c", "1-Governance")
    fm(root / "_config/org-a.md", "owned_paths", "[projects/proj-b]")


@arm
def fm2_divergence_pinned(tmp: Path) -> list:
    """The class the index's rule exists for still exists. Control: proj-a, where they agree."""
    p = []
    ws, root = sandbox(tmp)
    diverge(root)
    for name, rel, run_want, path_want in (
            ("proj-a", "1-Governance/a-plan.md", (0, "org-a"), (0, "org-a")),
            ("proj-c", "1-Governance/c-plan.md", (0, "org-a"), (13, None)),
            ("proj-b", "1-Governance/b-plan.md", (0, "org-b"), (14, None))):
        rc, ans, _err = answer(ws, PER_RUN, "--root", root, "--project", root / name)
        expect(p, (rc, ans.get("organization_id")) == run_want, f"per-run {name}: {rc} {ans}")
        rc, ans, _err = answer(ws, PER_PATH, root / name / rel, "--root", root,
                               "--workspace-root", ws)
        expect(p, (rc, ans.get("organization_id")) == path_want, f"per-path {name}: {rc} {ans}")
    return p


@arm
def fm2_index_null_on_unplaceable(tmp: Path) -> list:
    """A project whose portfolio names no record stores NULL and is served to no one."""
    p = []
    ws, root = sandbox(tmp)
    diverge(root)
    db = build(ws, root)[0]
    got = owners(db)
    expect(p, got["proj-c/1-Governance/c-plan.md"] is None, f"{got}")
    expect(p, got["proj-a/1-Governance/a-plan.md"] == "org-a", f"control: {got}")
    rc, out, err = query(ws, db, "portfolio-rollup", "--organization", "org-a", "--root", root)
    expect(p, rc == 0 and "proj-a" in out and "proj-c" not in out, f"{rc} {out} {err}")
    return p


@arm
def fm2_owned_paths_overlap_null(tmp: Path) -> list:
    """A project inside another organization's owned folder stores NULL. Control: without the
    overlap it stores its own."""
    p = []
    ws, root = sandbox(tmp)
    rel = "proj-b/1-Governance/b-plan.md"
    expect(p, owners(build(ws, root)[0])[rel] == "org-b", "control: no overlap")
    diverge(root)
    got = owners(build(ws, root)[0])
    expect(p, got[rel] is None, f"{got}")
    return p


@arm
def parity_router_index(tmp: Path) -> list:
    """Every project row: where the per-path resolver answers 0, its organization, the stored
    owner and the one organization whose run files there are the same; elsewhere NULL."""
    p = []
    ws, root = sandbox(tmp)
    diverge(root)
    write(root, "_config/port-u/portfolio-record.md", portfolio("port-u"))
    write(root, "proj-u/PROJECT.md", project("proj-u", "port-u"))
    doc(root, "proj-u/1-Governance/u-plan.md", "proj-u", "1-Governance")
    r, item, stored = Router(ws, root), inbox_item(root), owners(build(ws, root)[0])
    rows = [rel for rel in stored if rel.startswith(("proj-", "Archive/"))]
    placed = 0
    for rel in rows:
        rc, ans, _err = answer(ws, PER_PATH, root / rel, "--root", root, "--workspace-root", ws)
        head = ans.get("organization_id") if rc == 0 else None
        expect(p, stored[rel] == head, f"{rel}: stored {stored[rel]}, per-path {rc} {head}")
        if head:
            placed += 1
            files_for = [o for o in ("org-a", "org-b")
                         if r.place(item, (root / rel).parent, o)[0] == "filed"]
            expect(p, files_for == [head], f"{rel}: the router files it for {files_for}")
    expect(p, placed == 5 and len(rows) == 11, f"{placed} of {len(rows)} rows placed, want 5 of 11")
    return p


# --------------------------------------------------------------------------- #
# The filter.
# --------------------------------------------------------------------------- #

@arm
def ac2_filter_keeps_one_drops_one(tmp: Path) -> list:
    """Each organization reads its own rows and none of the other's."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    for org, keep, drop in (("org-a", A_ROW, B_ROW), ("org-b", B_ROW, A_ROW)):
        rc, out, err = query(ws, db, "staleness", "--organization", org, "--root", root)
        expect(p, rc == 0 and keep.search(out) and not drop.search(out), f"{org}: {rc} {out} {err}")
        expect(p, "loose.md" not in out and "terms.md" not in out, f"{org}: a file in no project")
    return p


@arm
def ac2_filter_all_named_queries(tmp: Path) -> list:
    """Every named query is scoped: unfiltered it shows both organizations, filtered one."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    rc, _out, err = run(ws, BUILDER, "--query", "no-such-query", "--db", db, "--root", root)
    known = set(re.search(r"known: (.+)", err).group(1).split(", ")) if rc == 2 else set()
    expect(p, known == set(QUERIES), f"named queries: {known ^ set(QUERIES)}")
    for name in QUERIES:
        rc, out, err = query(ws, db, name, "--root", root)
        expect(p, rc == 0 and A_ROW.search(out) and B_ROW.search(out), f"{name}, all: {rc} {out} {err}")
        rc, out, err = query(ws, db, name, "--organization", "org-a", "--root", root)
        expect(p, rc == 0 and A_ROW.search(out) and not B_ROW.search(out),
               f"{name}, org-a: {rc} {out} {err}")
    return p


@arm
def ac2_flag_rejects_non_slug(tmp: Path) -> list:
    """A value that is no organization id never reaches SQL, and the flag needs --query."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    for bad in ("org-a' OR '1'='1", "Org-A", "org_a", "", "org-a\n"):
        rc, out, _err = query(ws, db, "orphan", f"--organization={bad}", "--root", root)
        expect(p, rc == 2 and not out.strip(), f"{bad!r}: exit {rc} {out}")
    rc, _out, _err = run(ws, BUILDER, "--dump-canonical", "--db", db, "--organization", "org-a",
                         "--root", root)
    expect(p, rc == 2, f"without --query: exit {rc}")
    expect(p, query(ws, db, "orphan", "--organization", "org-a", "--root", root)[0] == 0, "control")
    return p


@arm
def fm3_root_required(tmp: Path) -> list:
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    rc, out, err = query(ws, db, "orphan", "--organization", "org-a")
    expect(p, rc == 2 and "--root" in err and not out.strip(), f"no --root: {rc} {out} {err}")
    rc, out, err = query(ws, db, "orphan")
    expect(p, rc == 2 and "--query needs --root" in err and not out, f"no flag, no --root: {rc} {out} {err}")
    expect(p, query(ws, db, "orphan", "--organization", "org-a", "--root", root)[0] == 0, "control")
    return p


def refused(ws, root, db, org) -> tuple:
    rc, out, err = query(ws, db, "orphan", "--organization", org, "--root", root)
    return rc, out.strip(), err.strip()


@arm
def fm3_not_evaluated_refused(tmp: Path) -> list:
    """An index built before any organization existed, or before the column did, answers for no
    organization rather than with no rows."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    expect(p, refused(ws, root, db, "org-a")[0] == 0, "control: an evaluated index is served")
    want = (4, "", "build-doc-index: --organization not served: owner column not evaluated; "
                   "rebuild with --root at an install with Organization records")
    conn = sqlite3.connect(str(db))
    conn.execute(f"UPDATE files SET {KEY} = NULL")
    conn.commit()
    conn.close()
    expect(p, refused(ws, root, db, "org-a") == want, f"{refused(ws, root, db, 'org-a')}")
    before_the_column(db)
    expect(p, refused(ws, root, db, "org-a") == want, f"no column: {refused(ws, root, db, 'org-a')}")
    expect(p, query(ws, db, "orphan", "--root", root)[0] == 0, "control: the same index without the flag")
    return p


@arm
def fm3_closed_refused(tmp: Path) -> list:
    """An organization closed after the build is not served; its active sibling is. The same
    holds when the closed one is the only one."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    fm(root / "_config/org-b.md", "lifecycle_state", "closed")
    want = (4, "", "build-doc-index: --organization not served: organization not active")
    expect(p, refused(ws, root, db, "org-b") == want, f"{refused(ws, root, db, 'org-b')}")
    rc, out, _err = refused(ws, root, db, "org-a")
    expect(p, rc == 0 and A_ROW.search(out), f"control: {rc} {out}")
    (root / "_config/org-a.md").unlink()
    expect(p, refused(ws, root, db, "org-b") == want, f"alone: {refused(ws, root, db, 'org-b')}")
    return p


@arm
def fm3_unknown_refused(tmp: Path) -> list:
    """An unknown id, and un-migrated data, are not served."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    line = "build-doc-index: --organization not served: organization not resolved (resolver exit {})"
    got = refused(ws, root, db, "org-unknown")
    expect(p, got == (4, "", line.format(13)), f"unknown: {got}")
    for side in "ab":
        fm(root / f"_config/port-{side}/portfolio-record.md", KEY, None)
    fm(root / "_pmo/terms.md", KEY, None)
    got = refused(ws, root, db, "org-a")
    expect(p, got == (4, "", line.format(2)), f"un-migrated: {got}")
    return p


@arm
def fm3_filters_on_head(tmp: Path) -> list:
    """A superseded id reads its successor's rows. Control: the successor's own id."""
    p = []
    ws, root = sandbox(tmp)
    text = (root / "_config/org-a.md").read_text(encoding="utf-8")
    write(root, "_config/org-a-old.md", text.replace("org-a", "org-a-old").replace(
        "lifecycle_state: active", "lifecycle_state: closed"))
    fm(root / "_config/org-a.md", "supersedes", "org-a-old")
    db = build(ws, root)[0]
    old, new = refused(ws, root, db, "org-a-old"), refused(ws, root, db, "org-a")
    expect(p, new[0] == 0 and A_ROW.search(new[1]), f"control: {new}")
    expect(p, old == new, f"{old} differs from {new}")
    return p


@arm
def fm3_output_names_no_id(tmp: Path) -> list:
    """No refusal prints an organization id: neither the one asked for nor another."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    fm(root / "_config/org-b.md", "lifecycle_state", "closed")
    runs = [refused(ws, root, db, o) for o in ("org-b", "org-unknown")]
    runs.append(query(ws, db, "orphan", "--organization", "org-a"))
    runs.append(query(ws, db, "orphan", "--organization=Org-Q", "--root", root))
    fm(root / "_config/org-a.md", "lifecycle_state", "closed")
    fm(root / "_config/org-b.md", "supersedes", "org-gone")
    runs.append(refused(ws, root, db, "org-a"))
    for rc, out, err in runs:
        expect(p, rc in (2, 4), f"not a refusal: {rc} {out} {err}")
        expect(p, not re.search(r"(?i)\borg-(?:a|b|q|unknown|gone)\b", out + err), f"named: {out} {err}")
    return p


@arm
def fm3_readme_coverage_line(tmp: Path) -> list:
    """The tools README says which files carry an owner and when a rebuild is due."""
    p = []
    text = section(TOOLS_README.read_text(encoding="utf-8"),
                   next((ln for ln in TOOLS_README.read_text(encoding="utf-8").splitlines()
                         if ln.startswith("## ") and "build-doc-index.py" in ln), "## none"))
    for want in ("`owner_org_id` is set only for files inside a project; files outside a project — "
                 "an organization's `owned_paths` folders, `_pmo/` pages — and files outside "
                 "`--root` read NULL.", "ebuild in full after any owner-key or portfolio change",
                 "--organization", "--workspace-root"):
        expect(p, want in text, f"missing: {want[:60]}")
    return p


# --------------------------------------------------------------------------- #
# A query over every organization, and the dump.
# --------------------------------------------------------------------------- #

LEFT_OUT = ("build-doc-index: left out: {} file(s) of a closed or an archived organization, {} that can't "
            "be placed; shown with no organization: {}\n")
OTHER_FOLDER = ("none of the files this index lists is under --root; give the projects folder it was built "
                "from, or rebuild it there")
OTHER_RECORDS = ("the index stores an owner that no Organization record under --root carries; give the "
                 "projects folder it was built from, put the record right, or rebuild it there")
UNREADABLE = ("the Organization or Portfolio records under --root can't be read; run "
              "resolve-run-organization.py --root for the reason")
WORKSPACE = "the workspace root is missing, unreadable or not above --root; pass --workspace-root"
LEFT_OUT_OF_ONE = ("build-doc-index: left out: {} file(s) of a closed or an archived organization, {} that "
                   "can't be placed\n")
# Every file of org-b in sandbox(): four in its project, and one its own key places.
B_FILES = 5
# Every file of org-a: four in its project, one in an archived one, and one its own key places.
A_FILES = 6


def everything(ws: Path, root: Path, db: Path, *more, **env) -> tuple:
    """(exit, the paths a query over every organization shows, stderr). `staleness` lists each
    managed file by its path, and doc() writes managed files unless it is told otherwise."""
    return shown(*run(ws, BUILDER, *everywhere(root, db, *more), **env))


def everywhere(root: Path, db: Path, *more) -> tuple:
    """The builder arguments of everything()."""
    return asking(db, "staleness", "--root", root, "--output-format", "json", *more)


def shown(rc, out: str, err: str) -> tuple:
    return rc, {row["path"] for row in json.loads(out)} if out else out, err


def dump(ws: Path, root: Path, db: Path, *more, **env) -> tuple:
    return run(ws, BUILDER, "--dump-canonical", "--db", db, "--root", root, *more, **env)


def not_answered(p: list, label: str, reason: str, ws: Path, root: Path, db: Path, *more, **env) -> None:
    """A query and a dump are both refused for `reason`: exit 4, that one line, no output."""
    for mode, got in (("query", query(ws, db, "orphan", "--root", root, *more)),
                      ("dump", dump(ws, root, db, *more))):
        want = (4, "", f"build-doc-index: {mode} not answered: {reason}\n")
        expect(p, got == want, f"{label}, {mode}: {got}")


def asset(root: Path, rel: str, project: str, folder: str, *, key=None) -> Path:
    """One indexable file that is not markdown, with its metadata in a sidecar."""
    name = rel.rsplit("/", 1)[-1]
    path = write(root, rel, "slides\n")
    write(root, rel + ".meta.yml", (
        f"path: {rel}\nfilename: {name}\nfile_format: pptx\ndomain: managed\ntype: deck\n"
        f"project: {project}\nfolder: {folder}\nmanaged_by: file-router\nlifecycle_state: active\n"
        f"trust_category: controlled-truth\ncreated_date: 2026-06-03\n" + (f"{KEY}: {key}\n" if key else "")))
    return path


def left_out_once(tmp: Path, state: str) -> list:
    """Every named query shows org-b's files while it is active and none of them once its record
    says `state`; org-a's stay in the same output, and stderr says how many are missing."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    for now, shows_b, line in (("active", True, LEFT_OUT.format(0, 0, 0)),
                               (state, False, LEFT_OUT.format(B_FILES, 0, 0))):
        fm(root / "_config/org-b.md", "lifecycle_state", now)
        for name in QUERIES:
            rc, out, err = query(ws, db, name, "--root", root)
            expect(p, rc == 0 and A_ROW.search(out) and bool(B_ROW.search(out)) == shows_b and err == line,
                   f"{now}, {name}: exit {rc} {out} {err}")
    rc, paths, _err = everything(ws, root, db)
    expect(p, rc == 0 and "Reference/loose.md" not in paths and "_pmo/terms.md" in paths, f"{paths}")
    return p


@arm
def org_closed_left_out(tmp: Path) -> list:
    return left_out_once(tmp, "closed")


@arm
def org_archived_left_out(tmp: Path) -> list:
    return left_out_once(tmp, "archived")


@arm
def org_closed_home_and_shared_page_left_out(tmp: Path) -> list:
    """The files the index stores no owner for: in a closed organization's home, and a shared
    page keyed to it. Control: the same files while it is active, and org-a's page after."""
    p = []
    ws, root = sandbox(tmp)
    fm(root / "_config/org-b.md", "owned_paths", "[projects/org-b-home]")
    doc(root, "org-b-home/plans/home-plan.md", "org-b-home", "plans")
    doc(root, "_pmo/b-terms.md", "_pmo", "_pmo", extra=f"{KEY}: org-b\n")
    db = build(ws, root)[0]
    mine = {"org-b-home/plans/home-plan.md", "_pmo/b-terms.md"}
    expect(p, all(owners(db)[path] is None for path in mine), "the index stores an owner for one of them")
    rc, paths, err = everything(ws, root, db)
    expect(p, rc == 0 and mine <= paths, f"control: exit {rc} {paths} {err}")
    fm(root / "_config/org-b.md", "lifecycle_state", "closed")
    rc, paths, err = everything(ws, root, db)
    expect(p, rc == 0 and not mine & paths and "_pmo/terms.md" in paths
           and err == LEFT_OUT.format(B_FILES + 2, 0, 0), f"closed: exit {rc} {paths} {err}")
    return p


# What everything() shows of each organization's own project and pages: their managed files.
B_SHOWN = {"proj-b/2-Delivery/b-fdd.md", "proj-b/1-Governance/b-plan.md"}
A_SHOWN = {"proj-a/2-Delivery/a-fdd.md", "proj-a/1-Governance/a-plan.md", "_pmo/terms.md",
           "Archive/proj-old/1-Governance/old-plan.md"}


def of_org_b(root: Path, db: Path, *more) -> tuple:
    """The builder arguments of everything(), over org-b's files only."""
    return everywhere(root, db, "--organization", "org-b", *more)


def both_kinds(ws: Path, root: Path, db: Path) -> tuple:
    """everything(), and the same over org-b's files only."""
    return tuple(shown(*got) for got in run_each(ws, [everywhere(root, db), of_org_b(root, db)]))


def later_owner(tmp: Path, change, hers: set, count: int) -> list:
    """An index that stores org-b for its project's files. After `change(root)`, and no rebuild,
    `count` of them are org-a's, and everything() shows `hers` of those. While org-a is active
    every answer is as it was; once its record says closed or archived, they are left out of both
    kinds of query and counted. org-b's other files stay in both."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    every, own = both_kinds(ws, root, db)
    expect(p, own == (0, B_SHOWN, "") and hers <= own[1] and A_SHOWN | B_SHOWN <= every[1], f"control: {own} {every}")
    change(root)
    for state in ("active", "closed", "archived"):
        fm(root / "_config/org-a.md", "lifecycle_state", state)
        got = both_kinds(ws, root, db)
        want = ((0, every[1] - hers - A_SHOWN, LEFT_OUT.format(A_FILES + count, 0, 0)),
                (0, own[1] - hers, LEFT_OUT_OF_ONE.format(count, 0)))
        expect(p, got == ((every, own) if state == "active" else want), f"{state}: {got}")
    return p


@arm
def moved_project_left_out(tmp: Path) -> list:
    """A project that went to another organization after the build: its record names the other
    portfolio."""
    return later_owner(tmp, lambda root: fm(root / "proj-b/PROJECT.md", "portfolio_id", "port-a"),
                       B_SHOWN, 4)


@arm
def moved_portfolio_left_out(tmp: Path) -> list:
    """The same when the whole portfolio went: its record names the other organization."""
    return later_owner(tmp, lambda root: fm(root / "_config/port-b/portfolio-record.md", KEY, "org-a"),
                       B_SHOWN, 4)


@arm
def rekeyed_file_left_out(tmp: Path) -> list:
    """The same for one file that names the other organization itself, in a project that does
    not: what a folder is asked says nothing of a file's own key."""
    return later_owner(tmp, lambda root: fm(root / "proj-b/2-Delivery/b-fdd.md", KEY, "org-a"),
                       {"proj-b/2-Delivery/b-fdd.md"}, 1)


@arm
def moved_project_every_query(tmp: Path) -> list:
    """No named query, of either kind, shows a file of the moved project, and a dump, which
    prints every row, is refused with the counts. Control: before the other organization closed,
    where two of the queries have no row of org-b alone."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    fm(root / "proj-b/PROJECT.md", "portfolio_id", "port-a")
    for now, shows in (("active", True), ("closed", False)):
        fm(root / "_config/org-a.md", "lifecycle_state", now)
        asked = [(name, more) for name in QUERIES for more in ((), ("--organization", "org-b"))]
        *rows, got = run_each(ws, [*(asking(db, name, "--root", root, *more) for name, more in asked),
                                   ("--dump-canonical", "--db", db, "--root", root)])
        for (name, more), (rc, out, err) in zip(asked, rows):
            there = bool(B_ROW.search(out))
            expect(p, rc == 0 and there == (shows and not (more and name in ("blast-radius", "cross-project-deps"))),
                   f"{now}, {name} {more}: exit {rc} {out} {err}")
        want = (4, "", "build-doc-index: dump not answered: it prints every row, and "
                f"{A_FILES + 4} file(s) of a closed or an archived organization and 0 file(s) that "
                "can't be placed are among them\n")
        expect(p, got[0] == 0 if shows else got == want, f"{now}, dump: {got}")
    return p


@arm
def stored_owner_stays_when_the_path_says_nothing(tmp: Path) -> list:
    """A row that stores an active owner keeps it, in both kinds of query, when its path cannot
    be placed or belongs to nobody now: whose it is can't be told, so nothing changes."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    fm(root / "_config/org-a.md", "lifecycle_state", "closed")
    before = both_kinds(ws, root, db)
    expect(p, B_SHOWN <= before[0][1] and B_SHOWN == before[1][1], f"control: {before}")
    for name, rel, change in (
            ("a portfolio with no record", "proj-b/PROJECT.md", lambda path: fm(path, "portfolio_id", "port-none")),
            ("a project of nobody", "proj-b/PROJECT.md", lambda path: fm(path, "portfolio_id", None)),
            ("a key nobody can read", "proj-b/2-Delivery/b-fdd.md", lambda path: fm(path, KEY, "Not A Slug")),
            ("a project gone from the disk", "proj-b", shutil.rmtree)):
        text = (root / rel).read_bytes() if (root / rel).is_file() else None
        change(root / rel)
        after = both_kinds(ws, root, db)
        expect(p, after == before, f"{name}: {after}, before {before}")
        if text is not None:                       # the next case starts from the tree as it was
            (root / rel).write_bytes(text)
    return p


@arm
def one_organization_not_checked_is_said(tmp: Path) -> list:
    """`--organization` answers as before where the rows cannot be judged, and says that it did
    not check them: no exit code changes. With one organization it says nothing, although the
    index still stores another owner, and although it was built from another folder."""
    p = []
    ws, root = sandbox(tmp / "two")
    db = build(ws, root)[0]
    other = sandbox(tmp / "other", content=False)[1]
    said = "build-doc-index: not checked for files of a closed or an archived organization: {}\n"
    cases = (("control", (root, db), ""),
             ("a workspace root missing", (root, db, "--workspace-root", ws / "gone"), said.format(WORKSPACE)),
             ("a workspace root not above --root", (root, db, "--workspace-root", ws / "home"), said.format(WORKSPACE)),
             ("another folder", (other, db), said.format(OTHER_FOLDER)))
    for (label, _args, err), got in zip(cases, run_each(ws, [of_org_b(*args) for _label, args, _err in cases])):
        expect(p, shown(*got) == (0, B_SHOWN, err), f"{label}: {got}")
    fm(root / "_config/org-a.md", "owned_paths", "nonsense")
    got = shown(*run(ws, BUILDER, *of_org_b(root, db)))
    expect(p, got[:2] == (0, B_SHOWN), f"an unreadable owned_paths: {got}")
    for folder in (root, other):
        (folder / "_config/org-a.md").unlink()
    for folder, got in zip((root, other), run_each(ws, [of_org_b(folder, db) for folder in (root, other)])):
        expect(p, shown(*got) == (0, B_SHOWN, ""), f"one organization, {folder.parent.name}: {got}")
    return p


@arm
def query_root_required(tmp: Path) -> list:
    """No --root is a usage error for a query and for a dump, whatever the number of
    organizations; the index, the parameters and the query's name are judged before it."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    needs = ("build-doc-index: {} needs --root, the projects folder that holds the Organization records: "
             "without it a {} cannot tell whether a file's organization is closed\n")
    want_q, want_d = (2, "", needs.format("--query", "query")), (2, "", needs.format("--dump-canonical", "dump"))
    for count in ("two", "one"):
        if count == "one":
            (root / "_config/org-b.md").unlink()
        got = query(ws, db, "orphan"), run(ws, BUILDER, "--dump-canonical", "--db", db)
        expect(p, got == (want_q, want_d), f"{count}: {got}")
    gone = ws / "gone"
    for label, args, code, said in (
            ("no index", ("--query", "orphan", "--db", gone), 3, "--db"),
            ("a dump of no index", ("--dump-canonical", "--db", gone), 3, "--db"),
            ("a bad parameter", ("--query", "orphan", "--db", db, "--param", "x"), 2, "--param"),
            ("an unknown query", ("--query", "no-such-query", "--db", db), 2, "unknown query"),
            ("no folder", ("--query", "orphan", "--db", db, "--root", gone), 3, "--root unresolvable"),
            ("a dump with no folder", ("--dump-canonical", "--db", db, "--root", gone), 3, "--root unresolvable")):
        rc, out, err = run(ws, BUILDER, *args)
        expect(p, rc == code and said in err and not out, f"{label}: exit {rc} {out} {err}")
    return p


@arm
def query_not_judged_exit_4(tmp: Path) -> list:
    """Records or a workspace root nobody can use refuse the whole answer. Control: the same
    index and folder before each is broken."""
    p = []

    def fresh(name: str) -> tuple:
        ws, root = sandbox(tmp / name)
        db = build(ws, root)[0]
        rc, _paths, err = everything(ws, root, db)
        expect(p, rc == 0 and dump(ws, root, db)[0] == 0, f"{name}, control: exit {rc} {err}")
        return ws, root, db

    ws, root, db = fresh("record")
    fm(root / "_config/org-b.md", "supersedes", "org-gone")
    not_answered(p, "a record that supersedes none", UNREADABLE, ws, root, db)
    ws, root, db = fresh("portfolio")
    fm(root / "_config/port-b/portfolio-record.md", "portfolio_id", "Not A Slug")
    not_answered(p, "a malformed Portfolio record", UNREADABLE, ws, root, db)
    ws, root, db = fresh("owned")
    fm(root / "_config/org-a.md", "owned_paths", "nonsense")
    not_answered(p, "an unreadable owned_paths", UNREADABLE, ws, root, db)
    ws, root, db = fresh("stop")
    for rel in ("_config/port-a/portfolio-record.md", "_config/port-b/portfolio-record.md", "_pmo/terms.md"):
        fm(root / rel, KEY, None)
    not_answered(p, "data from before the organizations", UNREADABLE, ws, root, db)
    ws, root, db = fresh("workspace")
    for label, folder in (("missing", ws / "gone"), ("not above --root", ws / "home")):
        not_answered(p, f"a workspace root {label}", WORKSPACE, ws, root, db, "--workspace-root", folder)
    return p


@arm
def query_one_and_zero_org_unchanged(tmp: Path) -> list:
    """With one organization or none every row is shown, a closed one's included, stderr is
    empty and no workspace root is read. Control: the same call is refused at two."""
    p = []
    for name, left, state in (("one", "org-a", "active"), ("one-closed", "org-a", "closed"), ("none", None, None)):
        ws, root = sandbox(tmp / name)
        for side in "ab":
            if left != f"org-{side}":
                (root / f"_config/org-{side}.md").unlink()
        if left is None:
            for rel in ("_config/port-a/portfolio-record.md", "_config/port-b/portfolio-record.md"):
                fm(root / rel, KEY, None)
        db = build(ws, root)[0]
        if state == "closed":
            fm(root / f"_config/{left}.md", "lifecycle_state", state)
        stored = set(owners(db))
        gone = ("--workspace-root", ws / "gone")
        rc, paths, err = everything(ws, root, db, *gone)
        managed = {path for path in stored if "/_generated/" not in path}
        expect(p, rc == 0 and paths == managed and err == "", f"{name}: exit {rc} {paths} {err}")
        rc, out, err = dump(ws, root, db, *gone)
        expect(p, rc == 0 and all(path in out for path in stored) and err == "", f"{name}, dump: exit {rc} {err}")
    ws, root = sandbox(tmp / "two")
    not_answered(p, "control: two", WORKSPACE, ws, root, build(ws, root)[0], "--workspace-root", ws / "gone")
    return p


@arm
def dump_refuses_closed(tmp: Path) -> list:
    """A dump prints every row, so it is refused while one would be left out of a query, and
    says how many. Control: the same dump while both organizations are active."""
    p = []
    ws, root = sandbox(tmp)
    db = build(ws, root)[0]
    rc, out, err = dump(ws, root, db)
    expect(p, rc == 0 and "\torg-a" in out and "\torg-b" in out and err == LEFT_OUT.format(0, 0, 0),
           f"control: exit {rc} {err}")
    for state in ("closed", "archived"):
        fm(root / "_config/org-b.md", "lifecycle_state", state)
        want = (4, "", f"build-doc-index: dump not answered: it prints every row, and {B_FILES} file(s) of a closed "
                       f"or an archived organization and 0 file(s) that can't be placed are among them\n")
        expect(p, dump(ws, root, db) == want, f"{state}: {dump(ws, root, db)}")
    return p


@arm
def query_wrong_root_refused(tmp: Path) -> list:
    """A folder the index was not built from is refused, at every number of organizations and
    whether or not the index stores an owner. Each case that is answered stands beside it."""
    p = []
    for name in ("owners", "no-owners", "one"):
        ws, root = sandbox(tmp / name)
        doc(root, "README.md", "Reference", "Reference")
        db = build(ws, root)[0]
        if name == "no-owners":
            before_the_column(db)
        for folder in (ws, root / "proj-a", root / "_config"):
            doc(folder, "README.md", "Reference", "Reference")       # the name at the top of both
        if name == "one":
            (root / "_config/org-b.md").unlink()
            conn = sqlite3.connect(str(db))
            conn.execute(f"UPDATE files SET {KEY} = NULL WHERE {KEY} = 'org-b'")
            conn.commit()
            conn.close()
        for folder in (ws, root / "proj-a", root / "_config"):
            not_answered(p, f"{name}, {folder.name}", OTHER_FOLDER, ws, folder, db,
                         "--workspace-root", ws.parent)
        rc, paths, err = everything(ws, root, db)
        expect(p, rc == 0 and "README.md" in paths, f"{name}, the right folder: exit {rc} {paths} {err}")

    ws, root = sandbox(tmp / "records")
    db = build(ws, root)[0]
    (root / "_config/org-b.md").unlink()
    not_answered(p, "one organization, and an owner it does not carry", OTHER_RECORDS, ws, root, db)
    (root / "_config/org-a.md").unlink()
    not_answered(p, "none, and an owner stored", OTHER_RECORDS, ws, root, db)

    ws, root = sandbox(tmp / "answered")
    held = {side: (root / f"_config/org-{side}.md").read_text(encoding="utf-8") for side in "ab"}
    for side in "ab":
        (root / f"_config/org-{side}.md").unlink()
    db = build(ws, root)[0]
    for side in "ab":
        write(root, f"_config/org-{side}.md", held[side])
        rc, paths, err = everything(ws, root, db)
        expect(p, rc == 0 and "proj-a/1-Governance/a-plan.md" in paths,
               f"built before the first record, now with org-{side}: exit {rc} {paths} {err}")
    fm(root / "_config/org-b.md", "lifecycle_state", "closed")
    rc, paths, err = everything(ws, root, db)
    expect(p, rc == 0 and "proj-b/1-Governance/b-plan.md" not in paths and err == LEFT_OUT.format(B_FILES, 0, 0),
           f"built before the first record, org-b closed: exit {rc} {paths} {err}")

    ws, root = sandbox(tmp / "moved")
    db = build(ws, root)[0]
    docs = [root / path for path in owners(db)]
    for path in docs[1:]:
        path.unlink()
    rc, _paths, err = everything(ws, root, db)
    expect(p, rc == 0, f"one file still there: exit {rc} {err}")
    docs[0].unlink()
    not_answered(p, "no file still there", OTHER_FOLDER, ws, root, db)

    ws, root = sandbox(tmp / "empty", content=False)
    db = build(ws, root)[0]
    expect(p, not owners(db) and everything(ws, root, db)[:2] == (0, set()) and dump(ws, root, db)[0] == 0,
           f"an empty index: {everything(ws, root, db)}")
    ws, root = sandbox(tmp / "top", content=False)
    doc(root, "README.md", "Reference", "Reference")
    db = build(ws, root)[0]
    expect(p, everything(ws, root, db)[:2] == (0, {"README.md"}), f"only a top file: {everything(ws, root, db)}")
    not_answered(p, "only a top file, elsewhere", OTHER_FOLDER, ws, root / "proj-a", db, "--workspace-root", ws)
    return p


@arm
def query_missing_file_left_out(tmp: Path) -> list:
    """A row that stores no owner cannot be placed once its file, its sidecar or its block is
    gone: it is left out and counted, never shown as nobody's. A row that stores an owner keeps
    its answer. Control: everything in place, both organizations active."""
    p = []
    page, deck = "_pmo/b-terms.md", "Reference/b-deck.pptx"

    def world(name: str) -> tuple:
        ws, root = sandbox(tmp / name)
        doc(root, page, "_pmo", "_pmo", extra=f"{KEY}: org-b\n")
        asset(root, deck, "Reference", "Reference", key="org-b")
        asset(root, "proj-a/1-Governance/a-deck.pptx", "proj-a", "1-Governance")
        db = build(ws, root)[0]
        rc, paths, err = everything(ws, root, db)
        expect(p, rc == 0 and {page, deck} <= paths and err == LEFT_OUT.format(0, 0, 0), f"{name}, control: {rc} {err}")
        return ws, root, db

    for name, gone in (("the page", lambda root: (root / page).unlink()),
                       ("the page's block", lambda root: (root / page).write_text("# Terms\n", encoding="utf-8")),
                       ("the deck", lambda root: (root / deck).unlink()),
                       ("the deck's sidecar", lambda root: (root / (deck + ".meta.yml")).unlink())):
        ws, root, db = world(name.replace(" ", "-"))
        gone(root)
        missing = page if "page" in name else deck
        rc, paths, err = everything(ws, root, db)
        expect(p, rc == 0 and missing not in paths and err == LEFT_OUT.format(0, 1, 0), f"{name}: {rc} {paths} {err}")
        rc, out, err = dump(ws, root, db)
        expect(p, rc == 4 and not out and "and 1 file(s) that can't be placed" in err, f"{name}, dump: {rc} {err}")
    ws, root, db = world("a row with an owner")
    (root / "proj-a/1-Governance/a-plan.md").unlink()
    (root / "proj-a/1-Governance/a-deck.pptx.meta.yml").unlink()
    rc, paths, err = everything(ws, root, db)
    expect(p, rc == 0 and {"proj-a/1-Governance/a-plan.md", "proj-a/1-Governance/a-deck.pptx"} <= paths
           and err == LEFT_OUT.format(0, 0, 0), f"a row with an owner: {rc} {paths} {err}")
    return p


@arm
def query_answer_table(tmp: Path) -> list:
    """One file for each answer the resolvers can give, and the column it lands in. Control: the
    files nothing is wrong with, both organizations active, are all shown, and the dump prints."""
    p = []
    ws, root = sandbox(tmp)
    text = (root / "_config/org-b.md").read_text(encoding="utf-8")
    write(root, "_config/org-c.md", text.replace("org-b", "org-c"))
    fm(root / "_config/org-b.md", "owned_paths", "[projects/org-b-home]")
    write(root, "proj-c/PROJECT.md", project("proj-c", key="org-c"))
    write(root, "proj-loose/PROJECT.md", project("proj-loose"))
    write(root, "proj-shut/PROJECT.md", project("proj-shut", key="org-a"))
    doc(root, "proj-loose/1-Governance/loose-plan.md", "proj-loose", "1-Governance")       # unassigned
    doc(root, "proj-loose/1-Governance/keyed-plan.md", "proj-loose", "1-Governance", extra=f"{KEY}: org-b\n")
    doc(root, "Reference/nobody.md", "Reference", "Reference")                             # neutral
    doc(root, "Reference/clash.md", "Reference", "Reference",                              # inherited-reference
        extra="entity_type: Cross-Project Dependency\n")
    doc(root, "_pmo/all.md", "_pmo", "_pmo", extra=f"{KEY}: neutral\n")
    asset(root, "proj-a/1-Governance/neutral.pptx", "proj-a", "1-Governance", key="neutral")
    asset(root, "proj-a/1-Governance/theirs.pptx", "proj-a", "1-Governance", key="org-b")
    asset(root, "Reference/theirs.pptx", "Reference", "Reference", key="org-b")
    asset(root, "Reference/roster.yaml", "Reference", "Reference")
    clean = build(ws, root, "clean.db")[0]
    rc, paths, err = everything(ws, root, clean)
    in_order = {path for path in owners(clean) if "/_generated/" not in path}
    expect(p, rc == 0 and paths == in_order and err == LEFT_OUT.format(0, 0, 5) and dump(ws, root, clean)[0] == 0,
           f"control: exit {rc}, not shown {in_order - (paths or set())}, {err}")

    doc(root, "proj-c/1-Governance/c-plan.md", "proj-c", "1-Governance")                   # an owner with no record
    doc(root, "proj-shut/1-Governance/shut-plan.md", "proj-shut", "1-Governance")
    fm(root / "proj-shut/PROJECT.md", KEY, "org-a # later")                                # stored as no owner
    doc(root, "_pmo/polluted.md", "_pmo", "_pmo", extra=f"{KEY}: org-a # later\n")
    doc(root, "_pmo/unknown.md", "_pmo", "_pmo", extra=f"{KEY}: org-gone\n")
    doc(root, "org-b-home/claimed.md", "org-b-home", "org-b-home", extra=f"{KEY}: org-a\n")
    doc(root, "people/shared.md", "people", "people", extra=f"entity_type: Person\n{KEY}: neutral\n")
    asset(root, "proj-a/1-Governance/bad-key.pptx", "proj-a", "1-Governance", key="org-gone")
    write(root, "proj-dark/PROJECT.md", project("proj-dark", key="org-b"))
    doc(root, "proj-dark/1-Governance/dark-plan.md", "proj-dark", "1-Governance")
    roster = {"PMO_PEOPLE_ROSTER": root / "Reference/roster.yaml"}
    (root / "proj-dark/PROJECT.md").chmod(0)                                               # nobody can read it
    try:
        db = build(ws, root, "all.db", **roster)[0]
        (root / "_config/org-c.md").unlink()
        fm(root / "_config/org-b.md", "lifecycle_state", "closed")
        rc, paths, err = everything(ws, root, db, **roster)
    finally:
        (root / "proj-dark/PROJECT.md").chmod(0o644)
    managed = {path for path in owners(db) if "/_generated/" not in path}
    closed = {"proj-b/2-Delivery/b-fdd.md", "proj-b/1-Governance/b-plan.md", "Reference/loose.md",
              "proj-loose/1-Governance/keyed-plan.md", "proj-a/1-Governance/theirs.pptx", "Reference/theirs.pptx"}
    unplaced = {"proj-c/1-Governance/c-plan.md", "proj-shut/1-Governance/shut-plan.md", "_pmo/polluted.md",
                "_pmo/unknown.md", "org-b-home/claimed.md", "people/shared.md",
                "proj-a/1-Governance/bad-key.pptx", "proj-dark/1-Governance/dark-plan.md", "Reference/roster.yaml"}
    expect(p, rc == 0 and managed - (paths or set()) == closed | unplaced,
           f"exit {rc}; left out and not expected {managed - (paths or set()) - closed - unplaced}; "
           f"shown and not expected {(closed | unplaced) & (paths or set())}")
    # b-rollup.md and b-draft.md are generated files, so they are in the count and in no path here.
    expect(p, err == LEFT_OUT.format(len(closed) + 2, len(unplaced), 4), f"the count: {err}")
    return p


def gone(*names) -> str:
    """The frontmatter of a file with one dangling edge to each of `names`."""
    return "relationships:\n" + "".join(
        f"  - type: DEPENDS_ON\n    target: {name}\n    evidence: test\n    created_date: 2026-06-03\n"
        for name in names)


def rebuilt(ws: Path, root: Path, *more, tool=BUILDER, **env) -> tuple:
    """(exit, the count, the targets listed on stdout, the ones in the JSON, stderr) of a rebuild."""
    given = ("--rebuild", "--db", ws / "idx.db", "--root", root, "--workspace-root", ws, *more)
    rc, out, err = run(ws, tool, *given, **env)
    twin = json.loads(run(ws, tool, *given, "--output-format", "json", **env)[1])
    count = int(re.search(r"\tdangling=(\d+)", out).group(1))
    assert count == twin["dangling"], f"the count is {count}, and {twin['dangling']} in the JSON"
    assert all(len(entry) == 3 for entry in twin["warnings"]), f"the JSON entries changed: {twin['warnings']}"
    return rc, count, re.findall(r"^dangling\t\S+ -> (\S+)\t", out, flags=re.M), \
        [entry[1] for entry in twin["warnings"]], err


NOT_LISTED = "build-doc-index: {} dangling edge(s) not listed: {}\n"
ENDED = "their file belongs to a closed or an archived organization, or can't be placed"


@arm
def dangling_rows_of_an_ended_organization_left_out(tmp: Path) -> list:
    """Two files named plan.md, one in each organization, each with one broken link. The one of the
    organization that ended is not listed, by a build or an update; the other one is. A build keeps
    the links of the last file of a name only, so it is asked about org-b's, and each update about
    its own. The count and the exit code are the same in every state."""
    p = []
    ws, root = sandbox(tmp)
    for side in "ab":
        doc(root, f"proj-{side}/3-Plans/plan.md", f"proj-{side}", "3-Plans", extra=gone(f"gone-{side}.md"))
    doc(root, "proj-a/3-Plans/only.md", "proj-a", "3-Plans", extra=gone("gone-only.md"))
    doc(root, "Reference/lost.md", "Reference", "Reference", extra=f"{KEY}: org-gone\n" + gone("gone-lost.md"))
    for org, state, listed in ((None, None, {"gone-b.md", "gone-only.md"}), ("org-b", "closed", {"gone-only.md"}),
                               ("org-b", "archived", {"gone-only.md"}), ("org-a", "closed", {"gone-b.md"})):
        if org:
            fm(root / f"_config/{org}.md", "lifecycle_state", state)
        kept_back = 3 - len(listed)                     # gone-lost.md in every state: nobody can place it
        rc, count, out, twin, err = rebuilt(ws, root)
        expect(p, (rc, count) == (1, 3), f"{org} {state}: exit {rc}, count {count}")
        expect(p, set(out) == set(twin) == listed and len(out) == len(twin),
               f"{org} {state}: listed {out}, in the JSON {twin}, want {listed}")
        expect(p, err == NOT_LISTED.format(kept_back, ENDED), f"{org} {state}: stderr {err!r}")
        for side in "ab":
            theirs = org == f"org-{side}"
            for form in ((), ("--output-format", "json")):
                rc, out, err = update(ws, root, ws / "idx.db", f"proj-{side}/3-Plans/plan.md", *form)
                expect(p, rc == 1 and (f"gone-{side}.md" in out) != theirs and
                       ("dangling=1" in out or '"dangling": 1' in out) and
                       err == (NOT_LISTED.format(1, ENDED) if theirs else ""),
                       f"{org} {state}, an update of proj-{side}'s: exit {rc} {out} {err}")
        if org:
            fm(root / f"_config/{org}.md", "lifecycle_state", "active")
    return p


@arm
def dangling_limit_counts_what_is_listed(tmp: Path) -> list:
    """Fifty-one broken links of a closed organization stand before one of an active one, and the
    one is listed. Control: while both are active, the first fifty are."""
    p = []
    ws, root = sandbox(tmp)
    doc(root, "proj-a/3-Plans/many.md", "proj-a", "3-Plans", extra=gone(*(f"gone-{n}.md" for n in range(51))))
    doc(root, "proj-b/3-Plans/one.md", "proj-b", "3-Plans", extra=gone("gone-one.md"))
    rc, count, out, twin, _err = rebuilt(ws, root)
    expect(p, (rc, count, len(out), len(twin)) == (1, 52, 50, 52) and "gone-one.md" not in out, f"control: {rc} {count} {out}")
    fm(root / "_config/org-a.md", "lifecycle_state", "closed")
    rc, count, out, twin, err = rebuilt(ws, root)
    expect(p, (rc, count, out, twin) == (1, 52, ["gone-one.md"], ["gone-one.md"]) and err == NOT_LISTED.format(51, ENDED),
           f"closed: {rc} {count} {out} {twin} {err}")
    return p


@arm
def dangling_rows_not_judged_are_only_counted(tmp: Path) -> list:
    """Whatever stops the owner check, the broken links are counted and none is listed, and one line
    says why, with no id. Control: the same tree before each is broken, and after the last."""
    p = []
    missing = tmp / "checkout" / "core" / "deploy" / "tools"
    missing.mkdir(parents=True)
    for name in ("build-doc-index.py", "compose-portfolio.py", "_frontmatter.py", PER_RUN.name, PER_PATH.name):
        shutil.copy2(TOOLS_DIR / name, missing / name)
    shutil.copy2(TOOLS_DIR.parent / "lib-instance-path.sh", missing.parent / "lib-instance-path.sh")

    def tree(name: str) -> tuple:
        ws, root = sandbox(tmp / name)
        doc(root, "proj-b/3-Plans/plan.md", "proj-b", "3-Plans", extra=gone("gone-b.md"))
        rc, count, out, twin, err = rebuilt(ws, root)
        expect(p, (rc, count, out, twin, err) == (1, 1, ["gone-b.md"], ["gone-b.md"], ""), f"{name}, control: {rc} {out} {err}")
        return ws, root

    def only_counted(label: str, why: str, got: tuple) -> None:
        rc, count, out, twin, err = got
        expect(p, (rc, count, out, twin) == (1, 1, [], []), f"{label}: exit {rc}, count {count}, listed {out} {twin}")
        expect(p, err.endswith(NOT_LISTED.format(1, why)) and not re.search(r"org-[ab]|proj-b|gone-b", err),
               f"{label}: stderr {err!r}")

    ws, root = tree("records")
    fm(root / "_config/org-b.md", "supersedes", "org-gone")
    only_counted("records nobody can read", UNREADABLE, rebuilt(ws, root))
    ws, root = tree("workspace")
    only_counted("no workspace root", WORKSPACE, rebuilt(ws, root, "--workspace-root", ws / "gone"))
    ws, root = tree("checkout")
    why = "core/deploy/tools/stamp-node-frontmatter.py can't be loaded; run this from a whole checkout"
    only_counted("a checkout without the shared rule", why, rebuilt(ws, root, tool=missing / BUILDER.name))
    rc, out, err = run(ws, missing / BUILDER.name, "--query", "orphan", "--db", ws / "idx.db", "--root", root)
    expect(p, (rc, out, err) == (4, "", f"build-doc-index: query not answered: {why}\n"), f"its query: {rc} {out} {err}")
    for mode in ((), ("--output-format", "json")):
        rc, out, err = run(ws, BUILDER, "--update-file", root / "proj-b/3-Plans/plan.md", "--db", ws / "idx.db", *mode)
        expect(p, rc == 1 and "gone-b.md" not in out and err.count("\n") == 1 and "give the projects folder as --root" in err,
               f"an update with no --root: {rc} {out} {err}")
    (root / "_config/org-b.md").unlink()
    rc, count, out, twin, err = rebuilt(ws, root, tool=missing / BUILDER.name)
    expect(p, (rc, count, out, twin, err) == (1, 1, ["gone-b.md"], ["gone-b.md"], ""), f"one organization: {rc} {out} {err}")
    return p


@arm
def dangling_rows_unchanged_with_one_organization(tmp: Path) -> list:
    """With one organization, a closed one included, or none, every broken link is listed and
    nothing is said: by a build, and by an update with a --root, without one, and against an index
    that stores an owner no record carries."""
    p = []
    for name, left, state in (("one", "org-b", "active"), ("one-closed", "org-b", "closed"), ("none", None, None)):
        ws, root = sandbox(tmp / name)
        rel = "proj-b/3-Plans/plan.md"
        doc(root, rel, "proj-b", "3-Plans", extra=gone("gone-b.md"))
        two = ws / "two.db"
        run(ws, BUILDER, "--rebuild", "--db", two, "--root", root, "--workspace-root", ws)
        for side in "ab":
            if left != f"org-{side}":
                (root / f"_config/org-{side}.md").unlink()
        if state == "closed":
            fm(root / "_config/org-b.md", "lifecycle_state", state)
        got = rebuilt(ws, root, "--workspace-root", ws / "gone") if left is None else rebuilt(ws, root)
        expect(p, got == (1, 1, ["gone-b.md"], ["gone-b.md"], ""), f"{name}: {got}")
        for label, db, where in (("with --root", ws / "idx.db", ("--root", root)), ("without --root", ws / "idx.db", ()),
                                 ("an owner of no record", two, ("--root", root))):
            rc, out, err = run(ws, BUILDER, "--update-file", root / rel, "--db", db, *where)
            expect(p, rc == 1 and "\ndangling\tplan.md -> gone-b.md\t" in out and err == "",
                   f"{name}, an update, {label}: {rc} {out} {err}")
    return p


@arm
def org_closed_portfolio_folder_left_out(tmp: Path) -> list:
    """A file in a portfolio's own folder goes by that Portfolio record's owner key, whatever state
    the portfolio is in. Control: the file of an active organization's archived portfolio."""
    p = []
    ws, root = sandbox(tmp)
    pages = {side: f"_config/port-{side}/pages/board-{side}.md" for side in "ab"}
    for side, rel in pages.items():
        doc(root, rel, "_config", "_config")
        fm(root / f"_config/port-{side}/portfolio-record.md", "lifecycle_state", "archived")
    db = build(ws, root)[0]
    rc, paths, err = everything(ws, root, db)
    expect(p, rc == 0 and set(pages.values()) <= paths, f"control: exit {rc} {paths} {err}")
    fm(root / "_config/org-b.md", "lifecycle_state", "closed")
    rc, paths, err = everything(ws, root, db)
    expect(p, rc == 0 and pages["a"] in paths and pages["b"] not in paths and err == LEFT_OUT.format(B_FILES + 1, 0, 0),
           f"closed: exit {rc} {paths} {err}")
    return p


def main(argv=None) -> int:
    names = list(sys.argv[1:] if argv is None else argv)
    unknown = [n for n in names if n not in {fn.__name__ for fn in ARMS}]
    if unknown:
        print(f"unknown arm(s): {', '.join(unknown)}", file=sys.stderr)
        return 2
    chosen = [fn for fn in ARMS if not names or fn.__name__ in names]
    failed = 0
    for fn in chosen:
        with tempfile.TemporaryDirectory(prefix="test-build-doc-index-owner-") as tmp:
            try:
                problems = fn(Path(tmp).resolve())
            except Exception as exc:   # a crash in an arm is that arm's failure
                problems = [f"raised {type(exc).__name__}: {exc}"]
        failed += bool(problems)
        print(f"FAIL {fn.__name__}: " + " | ".join(problems) if problems else f"PASS {fn.__name__}")
    print(f"Total: {len(chosen)}  PASS: {len(chosen) - failed}  FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
