#!/usr/bin/env python3
"""test_dispose_organization.py: the organization disposal tool, on throwaway workspaces.

Every arm builds its own workspace in a temporary folder, with its own home folder and config
folders, two synthetic organizations (`org-a`, archived, and `org-b`) and every project keyed to
a portfolio. No arm reaches a real projects folder, home folder, roster or config.

NOTHING HERE REACHES THE REAL TRASH. From the moment this file is loaded, in every process that
loads it, a Trash program cannot be started: the attempt is refused, and it fails the whole run.
Every command here runs in a process of this suite, and what it moves goes to a stand-in passed in
Python: a folder of the arm's own throwaway home.

An arm names the faults it has to catch. After it passed on the shipped tool it runs again on a
copy of the tool's source held in memory, with one fault planted at a time, and each of those
runs has to give a wrong answer. The shipped file is never written.

    python3 core/deploy/tools/tests/test_dispose_organization.py [arm ...] [--times] [--reds]

`--reds` prints what each planted fault made the arm say.
"""
import ast
import contextlib
import dataclasses
import fcntl
import functools
import importlib.util
import inspect
import io
import multiprocessing
import os
import pty
import re
import stat
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
DISPOSE = HERE.parent / "dispose-organization.py"
REPO = HERE.parents[3]
FIXTURE = HERE / "fixtures/portfolio-composer-two-organization"
ALARM = "DISPOSE_SUITE_ALARM"            # the folder an attempt to start a Trash program is noted in
ARMS = {}


# --------------------------------------------------------------------------- #
# No Trash program starts from here.
# --------------------------------------------------------------------------- #

def _watch(event, args):
    if event not in ("subprocess.Popen", "os.posix_spawn", "os.exec", "os.spawn", "os.system"):
        return
    words = [os.fsdecode(w) for a in args for w in (a if isinstance(a, (list, tuple)) else [a])
             if isinstance(w, (str, bytes, os.PathLike))]
    if any(os.path.basename(part).casefold() in ("trash", "osascript") for word in words for part in word.split()):
        if os.environ.get(ALARM):
            Path(os.environ[ALARM], f"{os.getpid()}-{time.monotonic_ns()}").write_text(event)
        raise RuntimeError("this suite never starts a Trash program")


sys.addaudithook(_watch)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


theirs = _load("_export_suite", HERE / "test_export_organization.py")      # the workspace is its own
Failed, expect, same, patched = theirs.Failed, theirs.expect, theirs.same, theirs.patched
rec, org, everything, trackers, RUN = theirs.rec, theirs.org, theirs.everything, theirs.trackers, theirs.RUN


def arm(*faults):
    """Register an arm and the faults it catches, each `(text in the tool, what replaces it)`."""
    def keep(fn):
        ARMS[fn.__name__] = (fn, faults)
        return fn
    return keep


def tool(fault=None, shared=None):
    """The tool as a module. `fault` is planted in the text it is made from. `shared` is another
    copy whose loaded shipped tools this one uses too."""
    text = DISPOSE.read_text(encoding="utf-8")
    if fault:
        old, new = fault
        if text.count(old) != 1:
            raise RuntimeError(f"the fault's text is in the tool {text.count(old)} times: {old!r}")
        text = text.replace(old, new)
    name = f"_dispose_under_test_{len(sys.modules)}"
    module = types.ModuleType(name)
    module.__file__ = str(DISPOSE)
    module.__spec__ = importlib.util.spec_from_file_location(name, DISPOSE)
    sys.modules[name] = module
    exec(compile(text, str(DISPOSE), "exec"), module.__dict__)
    if shared:
        module._LOADED = shared._LOADED
    module.PLANTED, module.TEXT = fault, text
    return module


# --------------------------------------------------------------------------- #
# The throwaway workspace: the export suite's, with org-a archived.
# --------------------------------------------------------------------------- #

class StandIn:
    """A Trash of the arm's own, a folder of its throwaway home, and what it was asked for."""

    def __init__(self, box):
        self.folder, self.sent = box.tmp / "home/Trash", []
        self.folder.mkdir(exist_ok=True)

    def find(self):
        return os.stat(self.folder).st_dev

    def send(self, path) -> bool:
        self.sent.append(os.path.basename(path))
        os.rename(path, self.folder / os.path.basename(path))
        return True

    def confirmed(self, handle) -> bool:
        place = fcntl.fcntl(handle, 50, bytes(1024)).rstrip(b"\0")       # F_GETPATH
        return os.path.samefile(os.path.dirname(place), self.folder)


class Screen(io.TextIOWrapper):
    """The operator's terminal: what was printed, and the answer typed when the question is asked."""

    def __init__(self, answer):
        super().__init__(io.BytesIO(), encoding="utf-8")
        self.answer, self.asked = answer, 0

    def write(self, text):
        done = super().write(text)
        if QUESTION in text:
            self.asked += 1
            self.answer()
        return done

    def text(self) -> str:
        self.flush()
        return self.buffer.getvalue().decode("utf-8")


QUESTION = "Type the organization's id to move these files to the Trash: "


class Box(theirs.Box):
    def __init__(self, tmp, module):
        super().__init__(tmp, module)
        self.trash = StandIn(self)
        self.record("org-a", owned=("projects/org-a-home",))
        # A real archived organization has been through the harness, so its journal is there.
        self.write("projects/_config/.migration-harness-journal.jsonl", '{"event": "x", "run_id": "y"}\n')

    def record(self, oid, **kw) -> Path:
        kw.setdefault("state", "archived" if oid == "org-a" else "active")
        return self.write(f"projects/_config/{oid}.md", org(oid, **kw))

    def without_org_b(self) -> None:
        """Take org-b, and everything keyed to it, out of the workspace."""
        (self.tmp / "gone").mkdir()
        for n, path in enumerate(("_config/org-b.md", "_config/port-b", "proj-b", "org-b-home")):
            (self.root / path).rename(self.tmp / "gone" / str(n))

    def asked(self, oid="org-a", **kw):
        return self.mod.Asked(oid, *(str(kw.get(name, getattr(self, field))) for name, field in (
            ("root", "root"), ("workspace_root", "ws"), ("config_root", "config"), ("memory_root", "memory"))))

    def plan(self, oid="org-a", **kw):
        with self.environ():
            return self.mod.read(self.asked(oid, **kw))

    def listing(self, oid="org-a"):
        with self.environ():
            return self.mod.export().organization_listing(
                oid, root=self.root, workspace_root=self.ws, config_root=self.config, memory_root=self.memory)

    def run(self, *more, typed="", early="", mover=None, terminal=(0, 1), agent=False, oid="org-a", bare=False,
            args=None) -> tuple:
        """The command in this process, at a real pseudo-terminal: (exit code, stdout, stderr).
        `typed` answers the question and `early` is typed before it; `terminal` names which of
        stdin and stdout are the terminal. A disposal gets the arm's mover, never the tool's own."""
        argv = self.args(*more, oid=oid, bare=bare) if args is None else args
        master, slave = pty.openpty()
        nothing = os.open(os.devnull, os.O_RDWR)
        keep = [os.dup(0), os.dup(1)]
        # With nothing to type the input ends, so that no arm can wait for an answer.
        out, err = Screen(lambda: os.write(master, (typed or "\x04").encode())), Screen(None)
        own = functools.partial(self.mod.dispose, mover=mover or self.trash)
        try:
            for fd in (0, 1):
                os.dup2(slave if fd in terminal else nothing, fd)
            os.write(master, early.encode())
            with self.environ(**({theirs.AGENT_MARKER: "1"} if agent else {})), patched(self.mod, "dispose", own), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = self.mod.main(argv)
        finally:
            for fd in (0, 1):
                os.dup2(keep[fd], fd)
            for fd in (master, slave, nothing, *keep):
                os.close(fd)
        self.questions = out.asked
        if "class=internal" in err.text():
            raise RuntimeError("the tool ended with class=internal")
        return code, out.text(), err.text()

    def listed(self, **kw) -> list:
        """The lines of a written list, each as its cells."""
        target = self.out / f"list-{len(os.listdir(self.out))}"
        code, out, err = self.run("--list-to", target, **kw)
        same((code, err), (0, ""), "--list-to")
        return [line.split("\t") for line in target.read_text(encoding="utf-8").splitlines()]

    def digest(self, **kw) -> str:
        """The digest on a written list's last line."""
        word, digest = (*self.listed(**kw)[-1], "")[:2]
        same(word, "digest", "the list's last line")
        return digest

    def dispose(self, digest=None, typed="org-a\n", **kw) -> tuple:
        return self.run("--dispose", self.digest() if digest is None else digest, typed=typed, **kw)

    def refuses(self, cls, *more, **kw) -> str:
        """The message of a command that has to be refused with `cls`."""
        code, out, err = self.run(*more, **kw)
        same((code, err.split(":")[0].rstrip()), (2, f"DISPOSE-REFUSED class={cls}"), f"{' '.join(map(str, more[:1]))} {cls}")
        return err

    def state(self) -> dict:
        """Every entry under this box: what it is, and a file's bytes."""
        found = {}
        for here, folders, names in os.walk(self.tmp):
            for path in [here] + [os.path.join(here, n) for n in names + folders]:
                info = os.lstat(path)
                found[path] = (info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino,
                               Path(path).read_bytes() if stat.S_ISREG(info.st_mode) and info.st_mode & 0o400 else None)
        return found

    @contextlib.contextmanager
    def unchanged(self, what):
        out = str(self.out)                              # the operator's lists are written there
        before = self.state()
        yield
        after = self.state()
        same(sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p) and
                    not p.startswith(out)), [], f"changed by {what}")
        expect(not os.path.lexists(self.root / "_config/.disposal"), f"{what} made the disposals' folder")

    @contextlib.contextmanager
    def shut(self, *paths):
        """Entries of the projects folder that this account cannot read for a while."""
        keep = [(self.root / p, stat.S_IMODE(os.lstat(self.root / p).st_mode)) for p in paths]
        for path, _mode in keep:
            path.chmod(0)
        try:
            yield
        finally:
            for path, mode in keep:
                path.chmod(mode)


def outcomes(plan, group=None) -> dict:
    """{path: (outcome, why)}, the projects folder's name left out."""
    return {re.sub("^projects/", "", r.path): (r.outcome, r.why) for r in plan.rows if group in (None, r.group)}


def moved(plan) -> set:
    return {re.sub("^projects/", "", r.path) for r in plan.moves}


def kept(plan, *whys) -> dict:
    """{path: the entry it stays for} of the rows that stay for one of these reasons."""
    return {re.sub("^projects/", "", r.path): re.sub("^projects/", "", r.kept_for) for r in plan.rows
            if r.outcome == "stays" and r.why in whys}


# --------------------------------------------------------------------------- #
# What is on the list.
# --------------------------------------------------------------------------- #

def on_disk(box) -> set:
    """Every entry of org-a in the workspace, by the names this suite gave them."""
    mine = re.compile(r"projects/(proj-a/|org-a-home/|_config/port-a/|_config/\.?org-a\.md|_pmo/[a-z/]*-a\.md)|work-a/")
    found = set()
    for here, folders, names in os.walk(box.ws):
        whole = [n for n in folders if n == ".git" or os.path.islink(os.path.join(here, n))]
        folders[:] = [n for n in folders if n not in whole]
        found.update(os.path.relpath(os.path.join(here, n), box.ws) for n in names + whole)
    return {p for p in found if mine.match(p)}


@arm(('    for row in listing.left_out:\n        if LEFT_OUT', '    for row in listing.left_out[1:]:\n        if LEFT_OUT'),
     ('rows.append(moving("leftovers", row.reason, row.path, row.size))', 'pass'),
     ('if any(harness()._inside(real, top) for', 'if any((str(real) + "/").startswith(str(top) + "/") for'),
     ('    _outside_the_repository(args.root, args.workspace_root)\n', ''))
def dispose_lists_every_file(box):
    everything(box)
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    box.write(f"projects/_config/.org-a.md.pre-migration-{RUN}")
    plan = box.plan()
    rows = [r.path for r in plan.rows if r.group in ("files", "left_out", "leftovers") and r.why not in ("shared", "unknown")]
    same(sorted(rows), sorted(on_disk(box)), "the entries on the list")
    expect(len(rows) > 20, "the workspace holds few files")
    copies = {f"projects/proj-a/.PROJECT.md.pre-migration-{RUN}", f"projects/_config/.org-a.md.pre-migration-{RUN}"}
    same({r.path for r in plan.rows if r.group == "leftovers" and r.outcome == "moves"}, copies, "the leftover copies")
    same(moved(plan), {re.sub("^projects/", "", p) for p in on_disk(box)} - {"_config/org-a.md"}, "what moves")

    # A tracked fixture is refused before anything of it is read, however it is spelled.
    def fixture() -> dict:
        return {str(p): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in FIXTURE.rglob("*")}
    before, link = fixture(), box.tmp / "link"
    os.symlink(FIXTURE, link)
    spelled = [FIXTURE, link, Path(str(FIXTURE).swapcase())]
    for path in (p for p in spelled if p.exists()):      # a disk that tells cases apart has no third
        for root, ws in ((path, path), (box.root, path), (path, box.ws)):
            code, out, err = box.run(args=["--org", "org-a", "--root", str(root), "--workspace-root", str(ws)])
            same((code, out, err.split(":")[0]), (2, "", "DISPOSE-REFUSED class=target-in-repository"), f"{path.name}")
    same(fixture(), before, "the fixture")


@arm(('if reowned:\n        # Another', 'if reowned:\n        print(reowned[0])\n        # Another'),
     ('raise _refused("move-open", lines=opened.lines)', 'raise _refused("move-open", " ".join(opened.lines))'),
     ('kept = message if re.match(', 'kept = message if True or re.match('),
     ('ended = Ended(1, "internal")', 'raise'))
def dispose_prints_no_names_to_a_session(box):
    everything(box)
    box.record("org-a", owned=("projects/org-a-home", "work-a", "work-gone"))
    box.project("unsaid", owner_org_id="neutral")
    names = {n for _h, folders, files in os.walk(box.ws) for n in folders + files if "." in n or "-" in n or n == "unsaid"}
    names = names - {"org-a", "PROJECT.md"} | {"Organization A", "Organization B", str(box.tmp), "org-b", "planted"}

    def clean(text, what):
        same([n for n in sorted(names) if n in text], [], f"names in {what}")
        expect(not re.search(r"[0-9a-f]{64}|[0-9]{4}-[0-9]{2}-[0-9]{2}", text), f"a digest or a date in {what}")
    for kw in ({"agent": True}, {"terminal": ()}, {}):
        code, out, err = box.run(**kw)
        same((code, err), (0, ""), "a preview")
        clean(out, "a preview")
        words = [line.split()[0] for line in out.splitlines()]
        same(words[:6] + words[-1:], ["DISPOSE", "MOVE", "COPIES", "STAY", "YOURS", "OPEN", "NEXT"], "the preview's lines")
        expect("STOP open-items: portfolio-default=1:" in out, "the project whose owner would change is not counted")
    opened = types.SimpleNamespace(lines=("the move of proj-a is half done",))
    lock = box.root / "_config/.migration-harness.lock"

    def refused(cls, *more, **kw):
        code, out, err = box.run(*more, agent=True, **kw)
        same((code, out, err.split(":")[0]), (2, "", f"DISPOSE-REFUSED class={cls}"), cls)
        clean(err, cls)
    refused("unknown-organization", oid="org-z")
    with patched(box.mod.harness(), "open_move", lambda _root: opened):
        refused("move-open")
    box.put(lock, "")
    refused("harness-running")
    lock.unlink()
    for more in (("--planted-option", "x"), ("planted-word",), ("--org",), ("--self-test",)):
        refused("usage", *more)
    for more in (("--list-to", box.tmp / "planted"), ("--dispose", "planted")):
        refused("agent-session", *more)
        clean(box.refuses("not-a-terminal", *more, terminal=()), "not-a-terminal")
    with patched(box.mod, "read", lambda *_a, **_kw: {}[str(box.root)]):
        try:
            box.run(agent=True)
        except KeyError as exc:
            raise Failed("an unforeseen error is not caught") from exc
        except RuntimeError as exc:                      # what run() makes of class=internal
            same(str(exc), "the tool ended with class=internal", "an unforeseen error")


@arm(('for row in plan.rows:\n        kept_for', 'for row in plan.rows[1:]:\n        kept_for'),
     ('rows.append(Row("left_out", row.reason, row.path, STAYS, row.reason, size=row.size))', 'pass'),
     ('rows.append(Row("parts", part.name, part.path, YOURS, note))', 'pass'),
     ('stream.write(last.encode() + b"\\n")', 'pass'))
def dispose_list_matches_export_list(box):
    everything(box)
    theirs.with_shared_files(box)
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    box.write("projects/proj-a/shut.md")
    with box.shut("proj-a/shut.md"):
        listing, lines = box.listing(), box.listed()
    head = lines.index(["outcome", "group", "reason", "path", "bytes", "detail"])
    same(lines[0][0], "pmo-organization-disposal-list/1", "the format word")
    expect(re.fullmatch("[0-9a-f]{64}", lines[0][1]), "no random bytes")
    same(lines[1:head], [["RETENTION not set"], ["This tool does not judge whether the period has passed."]], "the head")
    expect(lines[-1][0] == "digest" and re.fullmatch("[0-9a-f]{64}", lines[-1][1]), "the last line")
    rows = [tuple(line[1:4]) for line in lines[head + 1:-1]]
    theirs_too = [("files", r.kind, r.path) for r in listing.files] + [
        (group, r.reason, r.path) for group in ("left_out", "leftovers", "open") for r in getattr(listing, group)] + [
        ("parts", r.name, r.path) for r in listing.parts]
    same(sorted(rows), sorted(theirs_too), "the entries against the export tool's")
    same({line[0] for line in lines[head + 1:-1] if line[1] == "parts"}, {"yours"}, "lines of shared files")


@arm(('_operator_only()\n    for stop in', 'for stop in'),
     ('    _fits(plan, digest)\n    _confirmed', '    _confirmed'),
     ('    _confirmed(plan)\n    ', '    '),
     ('    termios.tcflush(0, termios.TCIFLUSH)\n', ''),
     ('if os.read(0, 4096).rstrip(b"\\n") != plan.listing.organization_id.encode():',
      'if os.read(0, 4096).strip() not in (plan.listing.organization_id.encode(), b""):'))
def dispose_refuses_without_sign_off(box):
    old = box.digest()
    box.write("projects/proj-a/notes/plan-a.md", "another plan\n")
    new = box.digest()
    expect(old != new, "the digest does not see an edit")
    box.refuses("usage", "--dispose")
    plan = box.plan()
    direct = functools.partial(box.mod.dispose, plan, new, mover=box.trash)
    cases = [("agent-session", new, {"agent": True}), ("stale-list", old, {}), ("stale-list", box.mod.export().listing_digest(plan.listing), {}),
             ("stale-list", "", {}), ("stale-list", new.upper(), {}), ("not-a-terminal", new, {"terminal": (1,)}),
             ("not-a-terminal", new, {"terminal": (0,)})]
    cases += [("not-confirmed", new, kw) for kw in (
        {"typed": "org-b\n"}, {"typed": "\n"}, {"typed": "\x04"}, {"typed": "ORG-A\n"}, {"typed": " org-a\n"},
        {"typed": "\n", "early": "org-a\n"}, {"typed": "y\norg-a\n"})]
    for cls, digest, kw in cases:
        # By the command, and by the function alone: the sign-off lies in no option parser.
        alone = [lambda _argv: box.mod._run(direct)] if digest == new else []
        for main in [box.mod.main] + alone:
            with patched(box.mod, "main", main), box.unchanged(f"{cls} {kw}"):
                box.refuses(cls, "--dispose", digest, **{"typed": "org-a\n", **kw})
            same(box.questions, int(cls == "not-confirmed"), f"questions asked, {cls}")
    same(box.trash.sent, [], "what went to the Trash")
    code, out, err = box.dispose(new)
    same((code, err, box.questions), (0, "", 1), "the right digest and id")


def in_order(box) -> list:
    """Every reason to refuse a disposal, the last test first: (class, what brings it about,
    which commands it is for). Each stays in force while the ones before it are added."""
    h = box.mod.harness()
    journal, lock = box.root / "_config/.migration-harness-journal.jsonl", box.root / "_config/.migration-harness.lock"
    gathered = f"projects/_config/.disposal/disposed-org-b-{RUN}/x.md"
    typed = {"typed": "org-b\n"}

    def held(_kw):
        box.lock = os.open(box.root / "_config/.disposal", os.O_RDONLY)
        fcntl.flock(box.lock, fcntl.LOCK_EX)

    def journaled(_kw):
        journal.write_text('{"event": "intent", "run_id": "r"}\n')

    def moving(_kw):
        h.open_move = lambda _root: types.SimpleNamespace(lines=("half done",))

    def far(kw):
        kw["mover"] = StandIn(box)
        kw["mover"].find = lambda: -1

    def none(kw):
        kw["mover"].find = lambda: None

    def protected(_kw):
        box.write("projects/_pmo/people/ann.md", rec(entity_type="Person", person_id="ann", owner_org_id="org-a"))
        box.write("pmo-instance/people-roster.yaml", 'people:\n  - person_id: ann\n    preferred_name: { value: "Ann Example" }\n')
    return [
        ("not-confirmed", lambda kw: kw.update(typed), "D"),
        ("stale-list", lambda kw: kw.update(digest="0" * 64), "D"),
        ("other-volume", far, "D"),
        ("no-trash", none, "D"),
        ("protection-would-drop", protected, "D"),
        ("open-items", lambda _kw: box.write("projects/unsaid/PROJECT.md", rec(entity_type="Project", project_id="u")), "D"),
        ("unfinished", lambda _kw: box.write(gathered), "PLD"),
        ("another-disposal", held, "PLD"),
        ("move-open", moving, "PLD"),
        ("harness-interrupted", journaled, "PLD"),
        ("harness-running", lambda _kw: lock.write_text(""), "PLD"),
        ("not-archived", lambda _kw: box.record("org-a", state="closed", owned=("projects/org-a-home",)), "PLD"),
        ("one-organization", lambda _kw: box.without_org_b(), "PLD"),
        ("records-unreadable", lambda _kw: box.write("projects/_config/org-c.md", org("org-a")), "PLD"),
        ("not-a-terminal", lambda kw: kw.update(terminal=()), "LD"),
        ("agent-session", lambda kw: kw.update(agent=True), "LD"),
        ("target-in-repository", lambda kw: kw.update(root=FIXTURE), "PLD"),
        ("usage", lambda kw: kw.update(more=("--planted",)), "PLD")]


@arm(('        _harness_rests(root)\n        _nothing_half_done(root)\n', '        _nothing_half_done(root)\n        _harness_rests(root)\n'),
     ('    for stop in _what_stops(plan):\n        raise stop\n', ''),
     ('    _reach(plan, mover)\n    _fits(plan, digest)\n', '    _fits(plan, digest)\n    _reach(plan, mover)\n'),
     ('        if not alone:\n            _nobody_disposes(root)\n', ''),
     ('    if opened is not None:\n        raise _refused("move-open", lines=opened.lines)\n', ''),
     ('        _operator_only()                                 # before anything of the workspace is read\n', ''),
     ('fcntl.flock(handle, how | fcntl.LOCK_NB)', 'pass'),
     ('        handle = os.open(_gathering_place(root), os', '        os.makedirs(_gathering_place(root), exist_ok=True)\n        handle = os.open(_gathering_place(root), os'))
def dispose_sign_off_holds_with_stand_in(box):
    with box.unchanged("a preview, a list and an unsigned disposal"):
        same(box.run()[0::2], (0, ""), "the preview")
        digest = box.digest()
        box.refuses("not-confirmed", "--dispose", digest, typed="no\n")
    kw, seen = {"typed": "org-a\n", "digest": None}, []
    (box.root / "_config/.disposal").mkdir()             # one that an earlier disposal left
    h = box.mod.harness()
    with patched(h, "open_move", h.open_move):           # one of them is in force through this
        for cls, act, commands in in_order(box):
            act(kw)
            seen.append(cls)
            given = {k: v for k, v in kw.items() if k in ("typed", "terminal", "agent", "mover")}
            args = box.args(*kw.get("more", ()))
            if "root" in kw:
                args[3] = str(kw["root"])
            acts = {"P": [], "L": ["--list-to", str(box.out / "refused")], "D": ["--dispose", kw["digest"] or digest]}
            for letter in commands:
                before = box.state()
                code, out, err = box.run(args=args + acts[letter], **given)
                same((code, err.split(":")[0].rstrip()), (2, f"DISPOSE-REFUSED class={cls}"), f"{letter} with {seen[-3:]}")
                same(sorted(p for p, was in box.state().items() if before.get(p) != was), [], f"changed by {letter} {cls}")
    same(box.trash.sent + kw["mover"].sent, [], "what went to the Trash")


OPTIONS = {"--help", "--org", "--root", "--workspace-root", "--config-root", "--memory-root", "--list-to", "--dispose",
           "--self-test"}


@arm(('allow_abbrev=False', 'allow_abbrev=True'),
     ('    act = p.add_mutually_exclusive_group()\n',
      '    p.add_argument("--yes", action="store_true")\n    act = p.add_mutually_exclusive_group()\n'),
     ('    _confirmed(plan)\n    ', '    if not os.environ.get("DISPOSE_YES"):\n        _confirmed(plan)\n    '),
     ('return dispose(read(asked), args.dispose)', 'return dispose(read(asked), args.dispose, SystemTrash())'),
     ('    act = p.add_mutually_exclusive_group()\n', '    act = p\n'))
def dispose_has_no_bypass(box):
    code, out, _err = box.run(args=["--help"])
    same((code, set(re.findall(r"--[a-z][a-z-]*", out))), (0, OPTIONS), "the options")
    for short in ("--disp", "--list", "--self"):
        box.refuses("usage", short, "x")
    box.refuses("usage", "--dispose", "x", "--list-to", "x")
    same(list(inspect.signature(box.mod.dispose).parameters), ["plan", "digest", "mover"], "what dispose() takes")
    same(type(inspect.signature(box.mod.dispose).parameters["mover"].default), box.mod.SystemTrash, "its own mover")
    tree = ast.parse(box.mod.TEXT)
    names = {n.id if isinstance(n, ast.Name) else n.attr for n in ast.walk(tree) if isinstance(n, (ast.Name, ast.Attribute))}
    same(names & {"environ", "environb", "getenv", "expanduser", "expandvars", "input", "stdin"}, set(),
         "what the tool reads from its surroundings")
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "dispose"]
    same([(len(n.args), len(n.keywords)) for n in calls], [(2, 0)], "the command's own call of dispose()")


# --------------------------------------------------------------------------- #
# What stops a disposal.
# --------------------------------------------------------------------------- #

STOP = {"ownership-not-checked", "changed-while-listing", "project-owner-unclear", "folder-unreadable", "roster-unreadable",
        "config-unreadable", "config-root-not-given", "memory-root-not-given", "disposal-unfinished"}
WAIT = {"unclassified", "unplaceable", "unassigned", "file-unreadable", "owned-path-absent", "owned-path-outside-workspace",
        "owned-path-not-entered", "tracker-unbound"}


@arm(('if row.reason not in STAYING)', 'if row.reason not in STAYING + ("folder-unreadable",))'),
     ('GROUPS = ("files", "left_out", "parts", "open", "leftovers")', 'GROUPS = ("files", "left_out", "parts", "leftovers")'),
     ('if waits[reason] or reason in ("unclassified", "owned-path-absent"))]', 'if reason == "unclassified")]'),
     ('f"{STOPPING[reason]}.") for reason, count in plan.stops]', 'f"see the runbook.") for reason, count in plan.stops]'),
     ('    unknown = set(stops) - set(STOPPING) - {DEFAULTED}\n    if unknown:\n', '    unknown = ()\n    if unknown:\n'))
def dispose_open_reasons(box):
    mod, listing = box.mod, box.listing()
    same((STOP & WAIT, STOP | WAIT), (set(), set(mod.export().OPEN_REASONS)), "every open reason, once")

    def planned(*reasons):
        rows = tuple(mod.export().OpenRow(reason, "", "") for reason in reasons)
        with box.environ():
            return mod.plan(dataclasses.replace(listing, open=rows), mod.Facts(listing), None, 2)
    clean = planned()
    same(mod._what_stops(clean), [], "with nothing open")
    for reason in sorted(STOP | WAIT):
        plan = planned(reason, reason)
        stops = mod._what_stops(plan)
        expect(plan.digest != clean.digest, f"{reason} is not in the digest")
        if reason in WAIT:
            same((stops, plan.moves), ([], clean.moves), reason)
            expect(f"{reason}=2" in mod.summary(plan)[-1], f"{reason} is not counted")
        else:
            same([stop.cls for stop in stops], ["open-items"], reason)
            expect(re.fullmatch(f"{reason}=2: (?!see).{{12,}}", stops[0].text), f"{reason} has no remedy")
    try:
        planned("a-new-reason")
    except KeyError:
        return
    raise Failed("a reason nobody has decided about goes on")


@arm(('    if plan.dropped:\n', '    if False:\n'),
     ('return len(held(keys) - after - own), {', 'return len(held(keys) - after), {'),
     ('if pid not in gone})', 'if pid in keys})'),
     ('if part.name == "people-roster" and part.path.split(":", 1)[1] in unprotected:', 'if False:'))
def dispose_stops_when_protection_would_drop(box):
    def roster(hint=""):
        box.write("pmo-instance/people-roster.yaml", "people:\n  - person_id: ann\n"
                  '    preferred_name: { value: "Ann Example" }\n' + hint)
    box.write("projects/_pmo/people/ann.md", rec(entity_type="Person", person_id="ann", owner_org_id="org-a"))
    roster()
    with box.unchanged("a disposal that stops"):
        text = box.refuses("protection-would-drop", "--dispose", "x")
        same(text.split(": ", 1)[1], "1 roster names would leave this organization's protection. Add each to protection in "
             "its Organization record, then write the list again.\n", "the message")
        expect("STOP protection-would-drop: 1 roster names" in box.run()[1], "the preview does not say it")
        same(box.listed()[-1], ["NO DIGEST: settle what stops it first"], "the list's last line")
    warned = [["yours", "parts", "people-roster", "roster:ann", "",
               "remove this line only after the name is in the record's protection"]]
    same([line for line in box.listed() if line[1:2] == ["parts"]], warned, "the roster's line on the list")
    roster("    owner_org_hint: org-a\n")
    same(box.plan().dropped, 0, "with a hint on the roster's entry")
    same([line for line in box.listed() if line[1:2] == ["parts"]], warned, "the same line, with a hint")
    roster()
    box.record("org-a", owned=("projects/org-a-home",),
               extra='protection:\n  - kind: name\n    value: "Ann Example"\n    confidence: high')
    same((box.plan().dropped, box.plan().stops), (0, ()), "with the name in the record's protection")
    same([line[-1] for line in box.listed() if line[1:2] == ["parts"]], ["remove this line when the disposal is done"],
         "the line once the record holds the name")


@arm(('        if count == 1:\n            answer', '        if False:\n            answer'),
     ('            if sweep().may_hold_another(context.root, context.workspace_root, answer):\n'
      '                raise e.ListingError("records-unreadable")\n', ''))
def dispose_refuses_one_organization(box):
    digest = box.digest()
    (box.root / "_config/org-b.md").rename(box.tmp / "org-b.md")
    box.refuses("records-unreadable")                    # what is keyed to org-b is still there
    (box.tmp / "org-b.md").rename(box.root / "_config/org-b.md")
    box.without_org_b()
    with box.unchanged("a refused command"):
        for more in ((), ("--list-to", box.out / "refused"), ("--dispose", digest)):
            text = box.refuses("one-organization", *more, typed="org-a\n")
            expect('"Dispose of an organization"' in text, "the runbook is not named")


# --------------------------------------------------------------------------- #
# Runner.
# --------------------------------------------------------------------------- #

def attempt(fn, module):
    """None when the arm passed, the Failed it raised, or another exception."""
    with tempfile.TemporaryDirectory(prefix="dispose-org-") as tmp:
        try:
            fn(Box(tmp, module))
        except Failed as exc:
            return exc
        except (module.Ended, module.export().ListingError) as exc:      # a wrong answer, no crash
            return Failed(f"{type(exc).__name__} {exc.cls}")
        except Exception as exc:                         # noqa: BLE001  reported by its type
            return exc
    return None


def judge(ident) -> tuple:
    """(what is wrong with the arm, how many faults it caught, the seconds it took)."""
    fn, faults = ARMS[ident]
    start, wrong = time.monotonic(), []
    found = attempt(fn, SHIPPED[0])
    if found is not None:
        wrong.append(f"{type(found).__name__}: {found}")
    for n, fault in enumerate(faults if found is None else (), 1):
        try:
            red = attempt(fn, tool(fault, shared=SHIPPED[0]))
        except RuntimeError as exc:
            wrong.append(f"fault {n}: {exc}")
            continue
        if red is None:
            wrong.append(f"fault {n} is not caught: {fault[0]!r}")
        elif not isinstance(red, Failed):
            wrong.append(f"fault {n} made the arm crash: {type(red).__name__}: {red}")
        elif TOLD:
            print(f"RED  {ident} fault {n}: {str(red)[:200]}", flush=True)
    return wrong, len(faults), time.monotonic() - start


SHIPPED, TOLD = [], []


def guard_holds() -> bool:
    """Whether a Trash program is refused here, by a name that is no program, and noted."""
    noted = Path(os.environ[ALARM])
    for start in (lambda: subprocess.run(["/nowhere/trash"]), lambda: os.system("/nowhere/trash x"),
                  lambda: subprocess.Popen(["env", "/nowhere/trash"])):
        before = len(list(noted.iterdir()))
        try:
            start()
            return False
        except RuntimeError:
            if len(list(noted.iterdir())) != before + 1:
                return False
        except OSError:
            return False
    for note in noted.iterdir():
        note.unlink()
    return True


def main(argv) -> int:
    options, wanted = [a for a in argv if a.startswith("--")], [a for a in argv if not a.startswith("--")]
    if set(wanted) - set(ARMS) or set(options) - {"--times", "--reds"}:
        print("usage: test_dispose_organization.py [arm ...] [--times] [--reds]", file=sys.stderr)
        return 2
    if "--reds" in options:
        TOLD.append(True)
    with tempfile.TemporaryDirectory(prefix="dispose-alarm-") as noted:
        os.environ[ALARM] = noted
        if not guard_holds():
            print("FAIL the guard: a Trash program could be started from this suite. Nothing else was run.")
            return 1
        SHIPPED.append(tool())
        for load in (SHIPPED[0].resolver, SHIPPED[0].harness, SHIPPED[0].protection):
            load()                                       # once, before the arms' processes start
        wanted, failed = [ident for ident in ARMS if not wanted or ident in wanted], 0
        # The arms share nothing, so each has a process of its own, one for each processor at a time.
        with multiprocessing.get_context("fork").Pool(min(len(wanted), os.cpu_count() or 1), maxtasksperchild=1) as pool:
            for ident, (wrong, faults, took) in zip(wanted, pool.imap(judge, wanted, chunksize=1)):
                took = f"  ({took:.1f} s)" if "--times" in options else ""
                failed += bool(wrong)
                print(f"FAIL {ident}{took}: " + " | ".join(wrong) if wrong else
                      f"PASS {ident}{took}  [{faults} faults caught]", flush=True)
        alarms = len(os.listdir(noted))
    print(f"Total: {len(wanted)}  PASS: {len(wanted) - failed}  FAIL: {failed}  Trash programs asked for: {alarms}")
    return 1 if failed or alarms else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
