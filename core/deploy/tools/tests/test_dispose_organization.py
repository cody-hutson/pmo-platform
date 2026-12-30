#!/usr/bin/env python3
"""test_dispose_organization.py: the organization disposal tool, on throwaway workspaces.

Every arm builds its own workspace in a temporary folder, with its own home folder and config
folders, two synthetic organizations (`org-a`, archived, and `org-b`) and every project keyed to
a portfolio. No arm reaches a real projects folder, home folder, roster or config.

NOTHING HERE REACHES THE REAL TRASH. From the moment this file is loaded, in every process that
loads it, a Trash program cannot be started: the attempt is refused, and it fails the whole run.
Every command here runs in a process of this suite, and what it moves goes to a stand-in passed in
Python: a folder of the arm's own throwaway home. One arm is for the real Trash. It runs only with
--real-trash, on the hosted runner or by the operator, and never in an agent session.

An arm names the faults it has to catch. After it passed on the shipped tool it runs again on a
copy of the tool's source held in memory, with one fault planted at a time, and each of those
runs has to give a wrong answer. The shipped file is never written.

    python3 core/deploy/tools/tests/test_dispose_organization.py [arm ...] [--times] [--reds] [--real-trash]

`--reds` prints what each planted fault made the arm say. The arms that move files need macOS.
"""
import ast
import collections
import contextlib
import dataclasses
import fcntl
import functools
import importlib.util
import inspect
import io
import json
import multiprocessing
import os
import pty
import pwd
import re
import secrets
import shutil
import signal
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
ARMS, MOVING = {}, set()


# --------------------------------------------------------------------------- #
# No Trash program starts from here.
# --------------------------------------------------------------------------- #

ASKED, REAL = [], []                     # the operator's option, and the one arm it is for, in its own process
WATCHED = []                             # while an arm looks: what the tool's own process did


def _watch(event, args):
    if WATCHED and event in ("os.remove", "os.rmdir", "shutil.rmtree", "os.rename", "os.truncate", "subprocess.Popen",
                             "open"):
        WATCHED[0].append((event, args))
    if event not in ("subprocess.Popen", "os.posix_spawn", "os.exec", "os.spawn", "os.system") or ASKED and REAL:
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


def arm(*faults, moves=False):
    """Register an arm and the faults it catches, each `(text in the tool, what replaces it)`.
    An arm that `moves` files needs macOS, as the tool does."""
    def keep(fn):
        ARMS[fn.__name__] = (fn, faults)
        if moves:
            MOVING.add(fn.__name__)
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


def by_program(box, act='/bin/mv -n "$1" "{trash}/"', later=None, patience=60):
    """The tool's own mover, with the arm's home folder, and a program of the arm's in place of a
    Trash program. The program notes how it was called and does `act`: it renames what it gets into
    a folder of that home, written out in it. `later` is what it does after the test folder."""
    own = box.tmp / "home"
    for folder in (own / ".Trash", box.tmp / "other/.Trash"):
        folder.mkdir(parents=True, exist_ok=True)
    act, later = (a.format(trash=own / ".Trash", other=box.tmp / "other/.Trash") for a in (act, later or act))
    program = box.put(box.tmp / "bin/stand-in", f"""#!/bin/sh
{{ printf '%s\\n' "$#" "$1"; /usr/bin/env; }} > "{box.tmp}/called"
case "$1" in */disposal-check-*) {act};; *) {later};; esac
""")
    program.chmod(0o755)

    class ByProgram(box.mod.SystemTrash):
        PROGRAMS, PATIENCE, folder, sent = (str(program),), patience, own / ".Trash", []

        def home(self):
            return str(own)

        def send(self, path):
            self.sent.append(os.path.basename(path))
            return super().send(path)
    return ByProgram()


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


JOURNAL = ".migration-harness-journal.jsonl"
QUESTION = "Type the organization's id to move these files to the Trash: "


class Box(theirs.Box):
    def __init__(self, tmp, module):
        super().__init__(tmp, module)
        self.trash = StandIn(self)
        self.record("org-a", owned=("projects/org-a-home",))
        # A real archived organization has been through the harness, so its journal is there.
        self.write("projects/_config/.migration-harness-journal.jsonl", '{"event": "x", "run_id": "y"}\n')

    def write(self, rel, text="text\n") -> Path:
        """A Person page without a full_name stops the protection list. One that an arm, or the
        borrowed workspace, writes so gets a name too short for the list: it changes no count."""
        kind = "entity_type: Person\n"
        if isinstance(text, str) and kind in text and "full_name:" not in text:
            text = text.replace(kind, f"{kind}full_name: Ann\n", 1)
        return super().write(rel, text)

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

    def run(self, *more, typed="", early="", meanwhile=None, mover=None, terminal=(0, 1), agent=False, oid="org-a", bare=False,
            args=None) -> tuple:
        """The command in this process, at a real pseudo-terminal: (exit code, stdout, stderr).
        `typed` answers the question, `early` is typed before it, and `meanwhile` happens while it
        waits; `terminal` names which of stdin and stdout are the terminal. A disposal gets the arm's mover, never the tool's own."""
        argv = self.args(*more, oid=oid, bare=bare) if args is None else args
        master, slave = pty.openpty()
        nothing = os.open(os.devnull, os.O_RDWR)
        keep = [os.dup(0), os.dup(1)]
        # With nothing to type the input ends, so that no arm can wait for an answer.
        def answer():
            if meanwhile:
                meanwhile()
            os.write(master, (typed or "\x04").encode())
        out, err = Screen(answer), Screen(None)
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

    def disposed(self, **kw) -> tuple:
        """A disposal that has to end well: (its last message, its folder in the arm's Trash)."""
        code, out, err = self.dispose(**kw)
        same((code, err), (0, ""), "a disposal")
        self.shown = out
        told = out[out.index(QUESTION) + len(QUESTION):].splitlines()
        name = re.fullmatch(r"MOVED [0-9]+ to the Trash, in one folder: (disposed-org-a-\S+)", told[0])
        expect(name and self.trash.sent[-1] == name.group(1), "the folder in the Trash is not named")
        return told, self.trash.folder / name.group(1)

    def stops(self, cls, **kw) -> str:
        """What a disposal says that stops with `cls` after its sign-off."""
        code, _out, err = self.dispose(**kw)
        same((code, err.split(":")[0].rstrip()), (1, f"DISPOSE-STOP class={cls}"), f"a disposal that stops: {err}")
        return err

    @contextlib.contextmanager
    def at_rename(self, *acts):
        """Run `act(old, new)` just before the n-th rename, for each `(n, act)`; from 1."""
        real, count, acts = self.mod._rename, [0], dict(acts)

        def rename(old, new):
            count[0] += 1
            if count[0] in acts:
                acts[count[0]](old, new)
            return real(old, new)
        with patched(self.mod, "_rename", rename):
            yield count

    def trash_paths(self, folder, whole="") -> set:
        """What a disposed folder holds; a folder named `whole` counts once."""
        found = set()
        for here, folders, names in os.walk(folder):
            once = [n for n in folders if n == whole or os.path.islink(os.path.join(here, n))]
            folders[:] = [n for n in folders if n not in once]
            found.update(os.path.relpath(os.path.join(here, n), folder) for n in names + once)
        return found

    @contextlib.contextmanager
    def after(self):
        """Nothing changes but the operator's lists, once a disposal has made its folder."""
        before = self.state()
        yield
        after, out = self.state(), str(self.out)
        same(sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p) and not p.startswith(out)), [],
             "changed")

    def killed(self, at, *more, typed="org-a\n", of=None, after=False) -> None:
        """The command in a process of its own that is killed just before, or just `after`, the
        `at`-th call of a function: of its rename, or of `of` = (what it belongs to, its name)."""
        owner, name = of or (self.mod, "_rename")
        real, count = getattr(owner, name), [0]

        def counted(*args, **kw):
            count[0] += 1
            now = count[0] == at
            result = real(*args, **kw) if after or not now else None
            if now:
                os.kill(os.getpid(), signal.SIGKILL)
            return result
        pid = os.fork()
        if not pid:
            try:
                with patched(owner, name, counted):
                    self.run(*more, typed=typed)
            finally:
                os._exit(3)
        same(os.WTERMSIG(os.waitpid(pid, 0)[1]), signal.SIGKILL, "how the command ended")

    def places(self) -> dict:
        """{path: what it is} of every entry of the workspace but folders, the journal and what
        lies in the gather folder."""
        found = {}
        for here, folders, names in os.walk(self.ws):
            folders[:] = [n for n in folders if n != ".disposal"]
            for name in names + [n for n in folders if os.path.islink(os.path.join(here, n))]:
                path = os.path.join(here, name)
                info = os.lstat(path)
                if name != JOURNAL:
                    found[os.path.relpath(path, self.ws)] = (info.st_mode, info.st_ino, info.st_size, info.st_mtime_ns)
        return found

    def journal(self) -> list:
        """The disposal lines of the journal."""
        text = (self.root / "_config" / JOURNAL).read_text(encoding="utf-8")
        return [line for line in map(json.loads, text.splitlines()) if line["event"].startswith("disposal")]

    def gathered(self) -> set:
        top = self.root / "_config/.disposal"
        return {re.sub("^[^/]*/", "", os.path.relpath(os.path.join(here, name), top))
                for here, _folders, names in os.walk(top) for name in names}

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


@contextlib.contextmanager
def a_reason(what):
    """An act that ends with a class of its own. What run() makes of class=internal is a wrong answer here."""
    try:
        yield
    except RuntimeError as exc:
        raise Failed(f"{what}: {exc}") from exc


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
     ('    if not secrets.compare_digest(os.fsencode(signed), plan.digest.encode()):\n',
      '    if not signed or not plan.digest.startswith(signed):\n'),
     ('if os.read(0, 4096).rstrip(b"\\n") != plan.listing.organization_id.encode():',
      'if os.read(0, 4096).strip() not in (plan.listing.organization_id.encode(), b""):'), moves=True)
def dispose_refuses_without_sign_off(box):
    old = box.digest()
    box.write("projects/proj-a/notes/plan-a.md", "another plan\n")
    new = box.digest()
    expect(old != new, "the digest does not see an edit")
    box.refuses("usage", "--dispose")
    plan = box.plan()
    direct = functools.partial(box.mod.dispose, plan, new, mover=box.trash)
    cases = [("agent-session", new, {"agent": True}), ("stale-list", old, {}), ("stale-list", box.mod.export().listing_digest(plan.listing), {}),
             ("stale-list", "", {}), ("stale-list", new.upper(), {}), ("stale-list", new[:8], {}), ("stale-list", new[:-1], {}),
             ("stale-list", new[1:], {}), ("stale-list", new + "0", {}),
             ("not-a-terminal", new, {"terminal": (1,)}),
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
    _told, folder = box.disposed(digest=new)
    same((box.questions, (folder / "projects/proj-a/notes/plan-a.md").read_text()), (1, "another plan\n"),
         "with the right digest and id: the questions asked, and a file in the Trash")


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
     ('    if interrupted:\n        raise _refused("harness-interrupted")\n', ''),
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
                if cls == "harness-interrupted":         # the export stops for it too, in other words
                    expect(": a harness run was interrupted. Roll it back first: " in err, f"not its own text: {err}")
                same(sorted(p for p, was in box.state().items() if before.get(p) != was), [], f"changed by {letter} {cls}")
    same(box.trash.sent + kw["mover"].sent, [], "what went to the Trash")


OPTIONS = {"--help", "--org", "--root", "--workspace-root", "--config-root", "--memory-root", "--list-to", "--dispose",
           "--put-back", "--self-test"}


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


# What the message of a class says to do, for the classes that the guide's table does not explain.
WAYS = {
    "one-organization": "See the runbook", "not-archived": "close and archive it first",
    "harness-running": "Let it end, then start again", "another-disposal": "Let it end, then start again",
    "harness-interrupted": "[Rr]oll it back first", "move-open": "End it first", "half-done-move": "End it first",
    "agent-session": "the operator runs the command in their own terminal", "not-a-terminal": "Run it by hand in your own terminal",
    "stale-list": "Write the list again", "not-confirmed": "start again, and type the id",
    "protection-would-drop": "Add each to protection", "unknown-organization": "Check the id", "records-unreadable": "Run the sweep",
    "portfolio-record-damaged": "the export's preview names each one",
    "folder-missing": "drag it there first", "target-in-repository": "must lie outside|Choose a new folder",
    **dict.fromkeys(("target-exists", "target-parent", "target-in-workspace", "target-in-owned-path", "target-in-private-home"),
                    "Choose a new folder")}


def classes(mod) -> dict:
    """{class: the texts it comes with} for every way the tool can end, out of its own code, so that a
    new one is seen. A class that is no plain word there has to be of a kind this arm knows."""
    export, tree, out = mod.export(), ast.parse(mod.TEXT), collections.defaultdict(list)

    def words(node) -> list:
        return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    sent = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_sent"]
    after = {word for n in ast.walk(sent[0]) if isinstance(n, ast.Return) for word in words(n) if word}
    refusal = {cls: export._target_refused(cls).text for cls in export.TARGETS}
    listing = {cls: text + mod.WAY_OUT.get(cls, "") for cls, (_code, text) in export.NO_LISTING.items()}
    for call in (n for n in ast.walk(tree) if isinstance(n, ast.Call)):
        name = getattr(call.func, "id", getattr(call.func, "attr", ""))
        if name not in ("_refused", "_stopped", "Ended", "ListingError"):
            continue
        cls, *more = call.args[1:] if name == "Ended" else call.args
        text = "".join(word for node in more for word in words(node))
        if isinstance(cls, ast.Constant):
            if name == "ListingError" or name == "_refused" and not more:
                expect(cls.value in (listing if name == "ListingError" else mod.REFUSALS), f"a class without a text: {cls.value}")
                text = (listing if name == "ListingError" else mod.REFUSALS)[cls.value]
            out[cls.value].append(text)
        elif isinstance(cls, ast.Starred):               # one of several (class, text)
            for pair in (n for n in ast.walk(cls) if isinstance(n, ast.Tuple)):
                out[pair.elts[0].value].append("".join(words(pair)[1:]))
        else:
            how = ast.unparse(cls)
            expect(how in ("cls", "who", "why", "exc.cls", "ended.cls"), f"a class this arm cannot read: {ast.unparse(call)}")
            for one in {"who": export.NOT_THE_OPERATOR}.get(how, ()):
                out[one].append(mod.REFUSALS[one])
            for one in after if how == "why" and name == "_stopped" else ():
                out[one].append(text)
    for one, text in [*refusal.items(), *listing.items()]:
        out[one].append(text)
    return out


@arm(('    "no-way-back": "the harness', '    "no-undo": "the harness'),
     ('_refused("io-error", f"the system', '_refused("not-begun", f"the system'),
     ('"file-changed", "the gather folder does not hold', '"gather-mixed", "the gather folder does not hold'),
     ('            return "trash-failed"\n', '            return "trash-refused"\n'),
     ('_stopped("interrupted", "stopped by hand.")', '_stopped(str("interrupted"), "stopped by hand.")'),
     ('disposal is running in this workspace. Let it end, then start again."', 'disposal is running in this workspace."'),
     ('needed(facts.tree_elsewhere(git), "work-tree-elsewhere")', 'needed(facts.tree_elsewhere(git), "tree-elsewhere")'),
     ('NOT REACHED notes in your memory store, ', 'NOT REACHED '), ('path it had. {BY_HAND}")', 'path it had.")'))
def dispose_guide_explains_what_stops_it(box):
    """Every class the tool can end with has a way out, in the guide's table or in its message. The
    guide explains no class that the tool does not have, and settles each kind of need of a .git.
    Both name the same places that a disposal does not reach, and both say the same wherever a file is
    moved back by hand."""
    guide = theirs.GUIDE.read_text(encoding="utf-8").split("\n### Dispose of an organization\n")
    same(len(guide), 2, "sections of the guide on the disposal")
    section = re.split(r"\n#{2,3} ", guide[1])[0]
    named = [cls for cell in theirs.table(section, "Class") for cls in re.findall(r"`([a-z-]+)`", cell)]
    known = classes(box.mod)
    same(sorted(set(named) - set(known)), [], "classes the guide explains and the tool does not have")
    same([cls for cls in ("owned-path-shared", "no-way-back", "io-error") if cls not in named], [], "a class the guide does not explain")
    same(sorted(cls for cls, texts in known.items() if cls not in named and
                not (cls in WAYS and all(re.search(WAYS[cls], text) for text in texts))), [], "classes without a way out")
    same(sorted(set(WAYS) - set(known) | set(WAYS) & set(named)), [], "words kept here for a class that needs none")
    for said in ("a work tree linked to it", "borrows its objects", "**is not seen**", "reads it back, because an undo goes by that line",
                 "The tool cannot know every way in which one repository leans on another", "`linked-from-config`",
                 "An export takes such a file all the same", "the run's `disposal-started` line"):
        expect(said in section, f"the guide does not say: {said}")
    same((box.mod.TEXT.count("{BY_HAND}"), section.count(box.mod.BY_HAND.rstrip("."))), (4, 3), "texts on the way back by hand")
    unreached = [p for p in section.split("\n") if p.startswith("**What this does not reach.**")]
    same(len(unreached), 1, "paragraphs of the guide on what a disposal does not reach")
    for place in ("memory store", "outside the projects folder", "backups", "cloud copies", "a pushed repository's remote",
                  "exported bundles", "agent transcripts", "other machines", "copies"):
        expect(place in box.mod.NOT_REACHED and place in unreached[0], f"not named as out of reach, by the tool or the guide: {place}")
    needs = [n for n in ast.walk(ast.parse(box.mod.TEXT)) if isinstance(n, ast.FunctionDef) and n.name == "_needed_by"]
    kinds = {n.value for n in ast.walk(needs[0]) if isinstance(n, ast.Constant) and re.fullmatch("[a-z]+(-[a-z]+)+", str(n.value))}
    same({cell.strip("`") for cell in theirs.table(section, "Kept for")}, kinds, "the kinds of need the guide settles")


@arm(('        if os.path.lexists(roster_path) and not os.path.isfile(roster_path):\n', '        if False:\n'), moves=True)
def dispose_opens_no_roster_that_is_no_file(box):
    """A pipe in the place of the roster or of the operator config: the run waits for a repair and opens neither."""
    for path, reason in ((box.ws / "pmo-instance/people-roster.yaml", "roster-unreadable"), (box.config / "operator.toml", "config-unreadable")):
        path.parent.mkdir(parents=True, exist_ok=True)
        kept = path.rename(box.tmp / "kept") if path.exists() else None
        os.mkfifo(path)
        with box.unchanged(f"a disposal with a pipe as {path.name}"), theirs.opened_by_nobody(path) as opened:
            told = box.refuses("open-items", "--dispose", "x")
            expect(not opened(), f"a pipe in the place of {path.name} was opened")
        expect(f"{reason}=1: " in told, f"with a pipe as {path.name}: {told}")
        path.unlink()
        if kept:
            kept.rename(path)
    box.disposed()


@arm(('if row.reason not in STAYING)', 'if row.reason not in STAYING + ("folder-unreadable",))'),
     ('step 4 of \\"Export an organization\\" says', 'step 3 of \\"Export an organization\\" says'),
     ('GROUPS = ("files", "left_out", "parts", "open", "leftovers")', 'GROUPS = ("files", "left_out", "parts", "leftovers")'),
     ('if waits[reason] or reason in ("unclassified", "owned-path-absent"))]', 'if reason == "unclassified")]'),
     ('f"{STOPPING[reason]}.") for reason, count in plan.stops]', 'f"see the runbook.") for reason, count in plan.stops]'),
     ('    unknown = set(stops) - set(STOPPING) - {DEFAULTED}\n    if unknown:\n', '    unknown = ()\n    if unknown:\n'),
     ('row.detail if row.detail.startswith("owner=") else row.reason)', 'row.reason)'))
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
    # A person who is no entry of the roster's own: whose the lines around them are is not known.
    box.write("pmo-instance/people-roster.yaml", theirs.UNCLEAR[0][1])
    with box.unchanged("a disposal with an unclear roster"):
        told = box.refuses("open-items", "--dispose", "x")
        expect("roster-unreadable=1: repair the people roster, or the Person record, Organization record or exemption file "
               "that stops the generator's preview. In docs/organizations.md, the part \"Person records that stop a run\" "
               "says how to find a Person page that the preview does not name." in told, f"an unclear roster: {told}")
        expect("\n**Person records that stop a run.** " in theirs.GUIDE.read_text(encoding="utf-8"), "the guide has no such part")
        same([line for line in box.listed() if "roster:bee" in line], [], "its entries on the list")
    (box.ws / "pmo-instance/people-roster.yaml").unlink()
    # A folder of the platform's own state that nobody could look into may hold more of org-a's.
    task = box.write("pmo-instance/ambient/org-a/run.json", "{}").parent.parent
    task.chmod(0)
    try:
        told = box.refuses("open-items", "--dispose", "x")
        expect("folder-unreadable=1: make the folder readable, or put the folder itself in the place of a link." in told,
               "a task's folder")
        expect('step 4 of "Export an organization" says what to do for each path and detail.' in told, f"no word of the table: {told}")
        expect(re.search(r"\n4\. .*?`folder-unreadable`.*?\n5\. ", theirs.guide(), re.S), "that step has no row for it")
    finally:
        task.chmod(0o700)
    # Another organization's shut folder stops a disposal too, in any state of that organization: it can
    # hide a project of org-a's. The list has whose it is and no path; that organization's own list has it.
    (box.root / "proj-b/shut").mkdir()
    for state in ("active", "closed", "archived"):
        box.record("org-b", state=state, owned=("projects/org-b-home",))
        with box.shut("proj-b/shut"):
            told, listed = box.refuses("open-items", "--dispose", "x"), box.listed()
            expect("folder-unreadable=1: make the folder readable" in told, f"a folder of an organization that is {state}: {told}")
            same([line for line in listed if line[2:3] == ["folder-unreadable"]],
                 [["stays", "open", "folder-unreadable", "", "", "owner=org-b"]], f"its row on the list, {state}")
            same([line for line in listed if "proj-b" in "".join(line)], [], f"its name on the list, {state}")
            same([row.path for row in box.listing("org-b").open], ["projects/proj-b/shut"], f"the list of its own, {state}")
    box.record("org-b", owned=("projects/org-b-home",))
    try:
        planned("a-new-reason")
    except KeyError:
        return
    raise Failed("a reason nobody has decided about goes on")


@arm(('    if plan.dropped:\n', '    if False:\n'),
     ('return len(held(people) - after - own), {', 'return len(held(people) - after), {'),
     ('if pid not in gone})', 'if pid in people})'),
     ('g.people_join(entries, persons, heads, orgs, head_of, exempt)',
      'g.roster_join(entries, heads, orgs, head_of, {pid: person["key"] for pid, person in persons.items()}, exempt)'),
     ('if part.name == "people-roster" and part.path.split(":", 1)[1] in unprotected:', 'if False:'))
def dispose_stops_when_protection_would_drop(box):
    def roster(hint=""):
        box.write("pmo-instance/people-roster.yaml", "people:\n  - person_id: ann\n"
                  '    preferred_name: { value: "Ann Example" }\n' + hint)
    box.write("projects/_pmo/people/ann.md", rec(entity_type="Person", person_id="ann", owner_org_id="org-a"))
    roster()
    with box.unchanged("a disposal that stops"):
        text = box.refuses("protection-would-drop", "--dispose", "x")
        same(text.split(": ", 1)[1], "1 names of people would leave this organization's protection. Add each to protection "
             "in its Organization record, then write the list again.\n", "the message")
        expect("STOP protection-would-drop: 1 names of people" in box.run()[1], "the preview does not say it")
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
    # The same person with no entry on the roster: the Person record alone puts the name on the list.
    box.write("pmo-instance/people-roster.yaml", "people: []\n")

    def person(pid, **kv):
        box.write(f"projects/_pmo/people/{pid}.md", rec(entity_type="Person", person_id=pid, **kv))
    person("operator-a", full_name="Operator A")
    person("operator-b", full_name="Operator B")
    person("ann", full_name="Ann Example", owner_org_id="org-a")
    same((box.plan().dropped, box.plan().stops), (0, ()), "a Person record's name, in the record's protection")
    box.record("org-a", owned=("projects/org-a-home",))
    same((box.plan().dropped, box.plan().stops), (1, ()), "a Person record's name")
    person("ann", full_name="Ann Example", aliases='["Samplia"]', owner_org_id="org-a")
    same(box.plan().dropped, 2, "with a name that waits for the operator's answer")
    box.write("pmo-instance/localized-context-needles.txt.exempt", "samplia\n")
    same(box.plan().dropped, 1, "with that name on an exemption line")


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
# The moves.
# --------------------------------------------------------------------------- #

@arm(('os.fsencode(new.name), RENAME_EXCL):', 'os.fsencode(new.name), 0):'),
     ('        signals.look()\n        if os.path', '        if os.path'),
     ('    except BaseException as exc:\n        ended', '    except Ended as exc:\n        ended'),
     ('        with contextlib.suppress(OSError):\n            _journal(root, "disposal-stopped", run_id, **{"class": ended.cls', '        if False:\n            _journal(root, "disposal-stopped", run_id, **{"class": ended.cls'),
     ('            left.append((path, why))\n', '            pass\n'),
     ('        with _Signals():\n            back', '        if True:\n            back'),
     ('        if _still_there(path, handle, was):\n            return "trash-failed"\n', ''), moves=True)
def dispose_puts_back_after_a_stop(box):
    everything(box)
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    before, digest = box.places(), box.digest()

    def back(what, count, cls) -> None:
        same(box.places(), before, f"the files after {what}")
        same(box.gathered(), set(), f"the gather folder after {what}")
        last = box.journal()[-1]
        same(tuple(map(last.get, ("event", "class", "put_back", "left"))), ("disposal-stopped", cls, count, 0), what)

    def again(_old, _new):
        os.kill(os.getpid(), signal.SIGTERM)

    def fail(*_):
        raise OSError(5, "planted")

    def crash(*_):
        raise ValueError("planted")
    for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        # A second signal, while the files go back, does not leave them where they are.
        with box.at_rename((3, lambda *_, number=number: os.kill(os.getpid(), number)), (5, again)):
            told = box.stops("interrupted", digest=digest)
        expect("Put back: 3. Still in the gather folder: 0." in told, "the counts are not told")
        back(signal.Signals(number).name, 3, "interrupted")
    with box.at_rename((4, fail)):
        told = box.stops("io-error", digest=digest)
    expect(re.search(r"^\S+: planted$", told, re.M), "the file is not named")
    back("an error", 3, "io-error")
    with box.at_rename((4, crash)):
        try:
            box.dispose(digest)
        except RuntimeError:
            back("an unforeseen error", 3, "internal")
        else:
            raise Failed("an unforeseen error is not told")
    full = len(box.plan().moves)
    for name in ("fails", "says it worked"):
        lazy = StandIn(box)
        lazy.send = lambda path, name=name: StandIn.send(lazy, path) if "check" in path else name == "says it worked"
        box.stops("trash-failed", digest=digest, mover=lazy)
        back(f"a mover that {name}", full, "trash-failed")
    same(sorted({name[:14] for name in os.listdir(box.trash.folder)}), ["disposal-check"], "what is in the Trash")

    # Something new lies where a file has to go back: neither of the two is lost.
    first = []

    def block(old, _new):
        first.append(old)

    def fill(*_):
        Path(first[0]).write_text("new")
        os.kill(os.getpid(), signal.SIGINT)
    with box.at_rename((1, block), (3, fill)):
        told = box.stops("interrupted", digest=digest)
    rel = os.path.relpath(first[0], box.ws)
    expect("Put back: 2. Still in the gather folder: 1." in told and f"put-back-blocked {rel}" in told, "the blocked file")
    same((Path(first[0]).read_text(), box.gathered()), ("new", {rel}), "the new file, and the one that waits")
    run = box.journal()[-1]["run_id"]
    expect(run in box.refuses("unfinished"), "the preview does not name the run")
    code, _out, err = box.run("--put-back", run)
    same((code, err.split(":")[0], rel in err), (1, "DISPOSE-STOP class=put-back-blocked", True), "with the place still taken")
    os.unlink(first[0])
    with box.at_rename((1, lambda *_: os.kill(os.getpid(), signal.SIGINT))):
        same(box.run("--put-back", run), (0, f"PUT BACK 1 files of run {run}\n", ""), "with the place clear")
    same(box.places(), before, "the files at the end")


@arm(('        _nothing_unfinished(root, asked.workspace_root)\n', '        pass\n'),
     ('            os.fchmod(made, mode | 0o700)\n', ''),
     ('FOLDER = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW ', 'FOLDER = os.O_RDONLY | os.O_DIRECTORY '),
     ('\n            and line.get("organization_id") in ids]', ']'),
     ('        if started[0].get("workspace") != os.stat(ws).st_ino:\n', '        if False:\n'),
     ('with your list",) if rest > 0 else ()\n', 'with your list",) if False else ()\n'),
     ('"out": max(0, known - back.files)', '"out": 0'),
     ('"out": max(0, known - back.files)', '"out": known'), moves=True)
def dispose_finishes_after_a_kill(box):
    everything(box)
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    (box.root / "proj-a/notes").chmod(0o750)
    before, digest, full = box.places(), box.digest(), sum(row.seen.type != "system" for row in box.plan().moves)
    box.killed(5, "--dispose", digest)
    run = box.journal()[-1]["run_id"]
    same((len(box.gathered()), box.journal()[-1]["event"]), (4, "disposal-started"), "when it was killed")
    for more in ((), ("--list-to", box.out / "refused"), ("--dispose", digest)):
        expect(f"run {run} did not finish" in box.refuses("unfinished", *more), "the run is not named")
    other = "20990101T000000Z-000000"
    box.refuses("unknown-run", "--put-back", other)
    box.refuses("unknown-run", "--put-back", run, oid="org-b")
    box.refuses("usage", "--put-back", "planted")
    wide = box.args("--put-back", run)
    wide[5] = str(box.tmp)
    box.refuses("usage", args=wide)
    box.refuses("agent-session", "--put-back", run, agent=True)
    box.refuses("not-a-terminal", "--put-back", run, terminal=())
    # Killed again while the files go back; the next one ends it.
    box.killed(3, "--put-back", run)
    same(len(box.gathered()), 2, "after the second kill")
    # Which files went back before that kill, and which had never moved, stands nowhere: it is not called back.
    rest = not_known(full - 2, full)
    same(box.run("--put-back", run), (0, f"PUT BACK 2 files of run {run}\n{rest}", ""), "the undo")
    same(box.run("--put-back", run), (0, f"NOTHING the folder of run {run} holds none of its files: there is nothing to put back\n{rest}", ""),
         "a second undo")
    same((box.places(), box.gathered()), (before, set()), "the files after the undo")
    _told, folder = box.disposed(digest=digest)          # the digest from before still fits
    run = folder.name[len("disposed-org-a-"):]
    same(box.mod.export().GATHERED.fullmatch(folder.name).groups(), ("org-a", run), "the folder's name, as the export tool reads it")

    # The undo out of the Trash, after the operator has cleared the empty folders away.
    box.refuses("folder-missing", "--put-back", run)
    folder.rename(box.root / "_config/.disposal" / folder.name)
    for name in ("proj-a", "org-a-home"):
        shutil.rmtree(box.root / name)
    elsewhere = box.tmp / "elsewhere"
    elsewhere.mkdir()
    os.symlink(elsewhere, box.root / "proj-a")
    code, _out, err = box.run("--put-back", run)
    same((code, err.split(":")[0], "projects/proj-a/PROJECT.md" in err), (1, "DISPOSE-STOP class=put-back-blocked", True),
         "with a link in place of a folder")
    same(os.listdir(elsewhere), [], "what went through the link")
    (box.root / "proj-a").unlink()
    same(box.run("--put-back", run)[0], 0, "the undo of a whole disposal")
    same(box.run("--put-back", run), (0, f"NOTHING by the journal's count every file of run {run} is back already\n", ""),
         "once more: the journal proves it")
    same(box.places(), before, "the files at the end")
    same(stat.S_IMODE((box.root / "proj-a/notes").stat().st_mode), 0o750, "a folder's permissions")


@arm(('        _nothing_unfinished(root, asked.workspace_root)\n', '        pass\n'),
     ('                _start(plan, run_id)\n', '                pass\n'),
     ('        after = _look_at_the_rest(plan, run_id)\n', '        after = listing\n'),
     ('        _journal(root, "disposal-finished", run_id, moved=len(plan.moves))\n', '        pass\n'),
     ('        if lock is None or not os.path.isdir(top) or os.path.islink(top):\n', '        if False:\n'),
     ('Trash, no file of the run had moved, and there is nothing to put back. Or "', 'Trash, look again. Or "'), moves=True)
def dispose_tells_the_truth_after_every_kill(box):
    """The command is killed at each point where a file is, or may be, out of its place. The preview
    says how things are then, and --put-back brings every file back, or says that none had moved."""
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    box.write("work-a/deep/run.sh", "#!/bin/sh\n").chmod(0o750)
    os.symlink("run.sh", box.ws / "work-a/deep/a-link")
    os.utime(box.ws / "work-a/deep/run.sh", (10 ** 9, 10 ** 9))
    config, waiting, sent = box.root / "_config", box.root / "_config/.disposal", box.trash.folder

    def files() -> tuple:
        """Each file's place, kind, permissions, time and bytes."""
        places = box.places()
        return places, {path: (box.ws / path).read_bytes() for path in places if not os.path.islink(box.ws / path)}
    box.disposed()                                       # one whole run first, so that .disposal and the journal are there
    first = box.journal()[-1]["run_id"]
    (sent / f"disposed-org-a-{first}").rename(waiting / f"disposed-org-a-{first}")
    same(box.run("--put-back", first)[0], 0, "the undo of a whole run")
    before, preview, digest, count = files(), box.run(), box.digest(), len(box.plan().moves)
    same((count, preview[0]), (6, 0), "control: the files that move, and the preview")
    listing, send, journal = (box.mod.export()._Lister, "roster"), (box.trash, "send"), (box.mod, "_journal")
    line = "disposal-started"
    # (when it is killed; the call, which one, just after it; what the journal has of the run; where the files are)
    for what, of, at, after, lines, place in (
            ("in the listing before the run", listing, 2, False, None, "home"),
            ("with the test folder made", (box.mod, "_both_ends"), 1, False, None, "home"),
            ("at the test of the Trash", send, 1, False, None, "home"),
            ("before the journal's first line", journal, 1, False, None, "home"),
            ("after the journal's first line", journal, 1, True, [line], "home"),
            ("with the gather folder made", (box.mod, "_both_ends"), 2, False, [line], "home"),
            ("after the last rename", (box.mod, "_rename"), count, True, [line], "gathered"),
            ("in the listing after the moves", listing, 3, False, [line], "gathered"),
            ("just before the Trash gets the folder", send, 2, False, [line], "gathered"),
            ("just after the Trash got the folder", send, 2, True, [line], "sent"),
            ("before the journal's last line", journal, 2, False, [line], "sent")):
        ran, had = {one["run_id"] for one in box.journal()}, set(os.listdir(sent))
        box.killed(at, "--dispose", digest, of=of, after=after)
        new = [one for one in box.journal() if one["run_id"] not in ran]
        same([one["event"] for one in new] or None, lines, f"killed {what}: the journal")
        run = new[0]["run_id"] if new else "20990101T000000Z-000000"
        folder = f"disposed-org-a-{run}"
        same((len(box.gathered()), folder in set(os.listdir(sent)) - had), (count if place == "gathered" else 0, place == "sent"),
             f"killed {what}: the files that wait, and whether the folder is in the Trash")
        # What the preview says, against what is there.
        code, out, err = box.run()
        if place == "gathered":
            same((code, err.split(":")[0]), (2, "DISPOSE-REFUSED class=unfinished"), f"killed {what}: the preview")
            expect(f"run {run} did not finish. Its files are in the projects config folder, under .disposal. Put them back" in err,
                   f"killed {what}: the preview: {err}")
        elif place == "sent":
            same((code, err, "NOTHING no file would move" in out), (0, "", True), f"killed {what}: the preview: {out}")
        else:
            same((files(), (code, out, err)), (before, preview), f"killed {what}: the files, and the preview")
        # The way back.
        code, out, err = box.run("--put-back", run)
        if place == "sent":
            same((code, err.split(":")[0], "If it is in the Trash, drag it there first" in err),
                 (2, "DISPOSE-REFUSED class=folder-missing", True), f"killed {what}: the way back: {err}")
            (sent / folder).rename(waiting / folder)
            code, out, err = box.run("--put-back", run)
        if place != "home":
            same((code, out, err), (0, f"PUT BACK {count} files of run {run}\n", ""), f"killed {what}: the way back")
        else:
            nothing = " ".join((out + err).split())
            expect("there is nothing to put back" in nothing or
                   f"NOTHING by the journal's count every file of run {run} is back already" in nothing,
                   f"killed {what}: the way back does not say that there is nothing: {nothing}")
        same(files(), before, f"killed {what}: every file, with its bytes, permissions and time")

    # Killed inside a line of the journal: the half line is no run, and the next one starts a line of its own.
    path = config / JOURNAL
    whole = path.read_bytes()
    for half in (b'{"ts": "2026-06-30T00:00:00Z", "event": "disposal-st', b"{"):
        path.write_bytes(whole + half)
        same(box.run(), preview, "the preview after half a line")
        _told, folder = box.disposed(digest=digest)
        run = folder.name[len("disposed-org-a-"):]
        folder.rename(waiting / folder.name)
        same(box.run("--put-back", run)[:2], (0, f"PUT BACK {count} files of run {run}\n"), "an undo after half a line")
        same(files(), before, "every file after half a line")


@arm(('                started = _started(root, run_id, _ids(asked.organization_id, root))\n',
      '                started = _started(root, run_id, (asked.organization_id,))\n'),
     ("name = f\"disposed-{started[0]['organization_id']}-{run_id}\"", 'name = f"disposed-{asked.organization_id}-{run_id}"'),
     ('(oid for oid, head in heads.items() if head == heads.get(typed))', '(oid for oid, head in heads.items())'),
     ('    except (rpo.ResolverConfigError, OSError, ValueError):\n        return (typed,)\n',
      '    except ZeroDivisionError:\n        return (typed,)\n'),
     ('        if lock is not None:\n            os.close(lock)\n    # What the journal', '        pass\n    # What the journal'), moves=True)
def dispose_put_back_takes_each_id_of_the_organization(box):
    """An organization that replaced another has two ids and one set of files, and each id finds them."""
    box.record("org-a", owned=("projects/org-a-home",), supersedes="org-old")
    box.record("org-old", state="archived")
    before, digest, rest = box.places(), box.digest(), not_known(2, 4)

    def undone(oid, what) -> None:
        run = box.journal()[-1]["run_id"]
        expect(os.path.isdir(box.root / f"_config/.disposal/disposed-org-a-{run}"), "the gather folder has another name")
        for other in ("org-b", "org-z"):
            box.refuses("unknown-run", "--put-back", run, oid=other)
        same(box.run("--put-back", run, oid=oid), (0, f"PUT BACK 2 files of run {run}\n{rest}", ""), f"by {oid}, {what}")
        same(box.gathered(), set(), f"the gather folder, by {oid}, {what}")
    box.killed(3, "--dispose", digest)
    undone("org-old", "the id that was replaced")
    same(box.places(), before, "the files after it")
    # After the disposal the organization is replaced itself, and its files come back by the new id, and by the old one.
    for oid in ("org-new", "org-a"):
        box.killed(3, "--dispose", digest)
        box.record("org-new", state="active", supersedes="org-a")
        undone(oid, "once org-new has replaced org-a")
        (box.root / "_config/org-new.md").unlink()
    same(box.places(), before, "the files after them")
    # When the records cannot be read as a set, the id that was typed is all there is.
    box.killed(3, "--dispose", digest)
    box.write("projects/_config/org-x.md", org("org-b"))
    with a_reason("with records that cannot be read"):
        box.refuses("unknown-run", "--put-back", box.journal()[-1]["run_id"], oid="org-old")
        undone("org-a", "with records that cannot be read")


@arm(('        elif system:\n            left_system += 1\n', '        elif system:\n            pass\n'),
     ('            back[system] += 1\n', '            back[False] += 1\n'),
     ('f", and {count} of the system\'s own files" if self.by_system or self.left_by_system else ""', 'f", and {count} of the system\'s own files" if self.by_system else ""'),
     ('f"MOVED {len(plan.moves) - system} to the Trash', 'f"MOVED {len(plan.moves)} to the Trash'),
     ('if back.by_system or back.left_by_system else ()\n', 'if back.by_system else ()\n'),
     (' and stat.S_ISREG(os.lstat(old.name, dir_fd=old.folder).st_mode)\n', '\n'), moves=True)
def dispose_counts_the_systems_own_files_apart(box):
    """Every message says how many of the organization's files it means, and how many the system laid there."""
    for path in ("projects/proj-a/.DS_Store", "projects/proj-a/._plan"):
        box.write(path, "Bud1")
    full = len(box.plan().moves)
    system = [row.path for row in box.plan().moves if row.seen.type == "system"]
    same(system, ["projects/proj-a/.DS_Store", "projects/proj-a/._plan"], "the system's own files that move")
    own, digest = full - 2, box.digest()

    def stopped(what, want, *acts) -> str:
        with box.at_rename(*acts):
            told = box.stops("io-error", digest=digest)
        expect(want in told, f"{what}: {told}")
        return box.journal()[-1]["run_id"]

    def fail(*_):
        raise OSError(5, "planted")

    def again(*_):                                       # the system writes one of its files again, in the old place
        box.write("projects/proj-a/.DS_Store", "Bud2")
        fail()
    # Every file goes back, and the last rename of the run is the one that fails.
    turns = [row.path for row in box.plan().moves]
    before = max(map(turns.index, system)) + 1
    expect(before < full, "no file of the organization's moves after the system's own")
    stopped("a stop after both", f"Put back: {before - 2}, and 2 of the system's own files. Still in the gather folder: 0, "
            "and 0 of the system's own files.", (before + 1, fail))
    # One of them has come back in the meantime: its place is taken, and that is told.
    run = stopped("with one place taken", f"Put back: {before - 2}, and 1 of the system's own files. Still in the gather "
                  "folder: 0, and 1 of the system's own files.", (before + 1, again))
    same((box.gathered(), box.journal()[-1]["left"]), ({"projects/proj-a/.DS_Store"}, 1), "what is still there, and the journal")
    done = f"NOTHING by the journal's count every file of run {run} is back already\n"
    same(box.run("--put-back", run), (0, f"{done}SYSTEM FILES 0 of the system's own files went back, 1 stay in the gather folder\n", ""),
         "with nothing but a system file left")
    (box.root / "proj-a/.DS_Store").unlink()
    same(box.run("--put-back", run), (0, f"{done}SYSTEM FILES 1 of the system's own files went back, 0 stay in the gather folder\n", ""),
         "once its place is clear")
    same(box.gathered(), set(), "the gather folder")
    # Both have come back: nothing of the system's went, and it is told all the same.
    run = stopped("with both places taken", f"Put back: {before - 2}, and 0 of the system's own files. Still in the gather "
                  "folder: 0, and 2 of the system's own files.", (before + 1, lambda *_: (box.write(system[1], "Bud2"), again())))
    for path in system:
        (box.ws / path).unlink()
    same(box.run("--put-back", run)[0], 0, "the undo of that")
    # The end of a disposal, and an undo from the Trash after the Finder has laid three more files there.
    lines, folder = box.disposed()
    same(lines[:2], [f"MOVED {own} to the Trash, in one folder: {folder.name}",
                     "SYSTEM FILES 2 of the system's own files went along"], "the end of a disposal")
    run, back = folder.name[len("disposed-org-a-"):], box.root / "_config/.disposal" / folder.name
    folder.rename(back)
    for path in (".DS_Store", "projects/.DS_Store", "projects/org-a-home/.DS_Store"):
        (back / path).write_text("Bud1")
    link = back / "projects/proj-a/._link"               # a link is somebody's, whatever its name is
    os.symlink("plan-a.md", link)
    same(box.run("--put-back", run), (0, f"PUT BACK {own + 1} files of run {run}\nSYSTEM FILES 5 of the system's own files went "
                                         "back, 0 stay in the gather folder\n", ""), "the undo")


@arm(('                if self.known.get(at, (info.st_dev, info.st_ino)) != (info.st_dev, info.st_ino):\n', '                if False:\n'),
     ('                    as_listed = as_listed and here.holds(row.path, old)\n', ''),
     ('        if not stat.S_ISDIR(info.st_mode):\n            return None\n        out.append', '        out.append'),
     ('        way = facts.way(path)\n', '        way = facts.way(path) or ((0, 0),)\n'), moves=True)
def dispose_moves_a_system_file_only_from_its_own_folder(box):
    """A folder that was replaced during the run: the file of that name in it is somebody else's."""
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    box.write("work-a/b/.DS_Store", "ours")
    theirs_too = box.write("projects/proj-b/.DS_Store", "org-b's")
    ours, aside = box.ws / "work-a/b", box.tmp / "aside"
    turn = [row.path for row in box.plan().moves].index("work-a/b/.DS_Store") + 1

    def linked(*_):
        ours.rename(aside)
        os.symlink(box.root / "proj-b", ours)

    def replaced(*_):
        ours.rename(aside)
        ours.mkdir()
        (ours / ".DS_Store").write_text("another folder's")

    def restored() -> None:
        ours.unlink() if ours.is_symlink() else shutil.rmtree(ours)
        aside.rename(ours)
    for what, act in (("for a link to org-b's", linked), ("for another folder", replaced)):
        with box.at_rename((turn - 1, act)):
            told = box.stops("file-changed")
        expect(theirs_too.exists(), f"org-b's own file moved with a folder replaced {what}: {told}")
        expect(f"Put back: {turn - 1}. Still in the gather folder: 0." in told, f"a folder replaced {what}: {told}")
        restored()
    # Replaced at the very moment of the rename: the second look catches it, and nothing goes to the Trash.
    with box.at_rename((turn, replaced)):
        told = box.stops("file-changed")
    expect("Put back: " in told and not [name for name in box.trash.sent if name.startswith("disposed-")], f"at the rename: {told}")
    same((ours / ".DS_Store").read_text(), "another folder's", "the other folder's file, put back")
    restored()
    # And a link to org-b's folder at that moment: org-b's own file does not even change its place for a while.
    was = theirs_too.stat()
    with box.at_rename((turn, linked)):
        told = box.stops("file-changed")
    same(theirs_too.stat(), was, f"org-b's own file, with a link at the rename: {told}")
    expect(not [name for name in box.trash.sent if name.startswith("disposed-")], f"with a link at the rename: {told}")
    restored()
    # A link before the run began: what lies behind it is not on the list, and stays.
    linked()
    expect("work-a/b/.DS_Store" not in moved(box.plan()), "a file behind a link is on the list")
    restored()
    listing = box.listing()                              # and one that came between the listing and the plan's own look
    linked()
    got = {row.path: row.outcome for row in box.mod.plan(listing, box.mod.Facts(listing)).rows}
    restored()
    same(got["work-a/b/.DS_Store"], "stays", "a file behind a link that came after the listing")
    # Control: the system writes its file again during the run, in the same folder, and it moves.
    with box.at_rename((turn - 1, lambda *_: box.write("work-a/b/.DS_Store", "written again"))):
        _told, folder = box.disposed()
    same((folder / "work-a/b/.DS_Store").read_text(), "written again", "the system's own rewrite")


def not_known(rest, total) -> str:
    """What --put-back says of the files that nothing proves to be in their places."""
    return (f"NOT KNOWN of {rest} more files whether they are in their places. The run had {total} to move, and nothing here "
            "shows that these are back, or that each file put back was the run's: the journal holds numbers and no names. "
            "Compare the workspace with your list\n")


def told_truly(box, before, what, code, out, err) -> str:
    """Whatever ended a run, what it says of the files is what the disk says: how many of the files `before` it
    are out of their places, that they were moved at all, their paths, the run and its folder. The run's id."""
    now, told = box.places(), out + err
    gone, run = sorted(path for path, was in before.items() if now.get(path) != was), box.journal()[-1]["run_id"]
    if not code:
        same(gone, [], f"{what}: files out of their places after a run that ended well")
        return run
    counts = re.search(r"Still in the gather folder: ([0-9]+).*?[.](?: Not found any more: ([0-9]+)[.])?", told)
    expect(counts, f"{what}: no count of what is out of its place: {told}")
    same(sum(int(n or 0) for n in counts.groups()), len(gone), f"{what}: files out of their places, by {told!r}")
    if gone:
        same(code, 1, f"{what}: the exit code with {len(gone)} files out of their places")
        for wrong in ("Nothing was moved", "before the first file", "is back already"):
            expect(wrong not in told, f"{what}: {wrong!r} is said: {told}")
        expect(f"disposed-org-a-{run}" in told and f"--put-back {run}" in told, f"{what}: the run or its folder is not named: {told}")
        same([path for path in gone if path not in told], [], f"{what}: files out of their places that are not named")
    return run


@arm(('call(old.folder, os.fsencode(old.name), new.folder', 'call(-2, os.fsencode(old), new.folder'),
     ('                    as_listed = as_listed and here.holds(row.path, old)\n', ''),
     ('                            _rename(new, old)\n                            moved.returned[moved.out.pop(row.path).type == "system"] += 1\n',
      '                            pass\n'),
     ('                if self.known.get(at, (info.st_dev, info.st_ino)) != (info.st_dev, info.st_ino):\n', '                if False:\n'),
     ('                if here.holds(path, new):\n', '                if True:\n'),
     ('                if here.holds(path, new):\n', '                if not os.path.islink(os.path.join(here.place, os.path.dirname(path))):\n'),
     ('                    self.known[at] = (info.st_dev, info.st_ino)      # the next file goes into this one, or stays\n', ''),
     ('                    return system, f"{why}, and it lies in {_where(new.folder)} now", True\n', '                    raise\n'),
     ('    if back.left or back.unread or back.missing:\n', '    if back.left or back.unread:\n'), moves=True)
def dispose_takes_nothing_from_a_folder_that_was_swapped(box):
    """A folder on the way to a file is replaced, between the look and the rename too: by a link to
    org-b's folder, and by org-b's folder itself. Nothing of org-b's moves, not even for a moment, and
    each file of org-a's goes back to org-a."""
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    for name in ("a.md", "plan.md"):
        box.write(f"work-a/deep/er/{name}", f"org-a {name}")
        box.write(f"projects/proj-b/deep/er/{name}", f"org-b {name}")
    box.write("work-a/deep/er/mine.md", "org-a alone")   # nothing in org-b's folder would keep it from being laid there
    before, aside = box.places(), box.tmp / "aside"
    turn = [row.path for row in box.plan().moves].index("work-a/deep/er/plan.md") + 1
    ours, others = box.ws / "work-a/deep", box.root / "proj-b/deep"

    def swap(below, by_link):
        """(the act, and what undoes it) for the folder itself, or for one two levels above the file."""
        mine, its = ours / below, others / below

        def act(*_):
            mine.rename(aside)
            os.symlink(its, mine) if by_link else its.rename(mine)

        def restore() -> None:
            mine.unlink() if by_link else mine.rename(its)
            aside.rename(mine)
        return act, restore

    def of_b() -> dict:
        """org-b's files, wherever its folder is: a file that was moved and came back shows it by its time."""
        return {path.name: (path.read_bytes(), *path.stat()[:3], path.stat().st_ctime_ns)
                for folder in (others / "er", ours / "er") if "org-b" in "".join(p.read_text() for p in folder.glob("*"))
                for path in folder.iterdir()}
    theirs_too = of_b()
    same(sorted(theirs_too), ["a.md", "plan.md"], "org-b's files")

    def check(what, code, out, err, restore, still) -> None:
        same((code, of_b()), (1, theirs_too), f"org-b's files, {what}: {err}")
        restore()
        run = told_truly(box, before, what, code, out, err)
        expect(f"Still in the gather folder: {still}." in err, f"{what}: {err}")
        code, out, err = box.run("--put-back", run)
        same((code, err), (0, ""), f"the undo, {what}")
        same((box.places(), box.gathered(), of_b()), (before, set(), theirs_too), f"the files after the undo, {what}")
        expect(not [name for name in box.trash.sent if name.startswith("disposed-")], f"files went to the Trash, {what}")
    for by_link in (True, False):
        for below in ("er", ""):
            for when in (turn, 1):                       # at the very moment of the rename, and before the look
                act, restore = swap(below, by_link)
                what = f"{'a link' if by_link else 'a folder'} for work-a/deep/{below} at rename {when} of {turn}"
                with box.at_rename((when, act)):
                    code, out, err = box.dispose()
                expect(err.startswith("DISPOSE-STOP class=file-changed"), f"{what}: {(code, err)}")
                check(what, code, out, err, restore, 2 if when == turn else 0)
    # At the very moment when the first of the two goes back: neither is laid behind what lies there now.
    act, restore = swap("er", by_link=True)

    def at_its_turn(first) -> list:
        return [(n, lambda old, _new: old.endswith("er/a.md") and not aside.exists() and act()) for n in range(first, 3 * turn)]
    with box.at_rename((turn, lambda *_: os.kill(os.getpid(), signal.SIGINT)), *at_its_turn(turn + 1)):
        code, out, err = box.dispose()
    check("a link on the way back", code, out, err, restore, 3)
    for by_link in (True, False):
        act, restore = swap("er", by_link)
        box.killed(turn + 1, "--dispose", box.digest())
        with box.at_rename(*at_its_turn(1)):
            code, out, err = box.run("--put-back", box.journal()[-1]["run_id"])
        check(f"{'a link' if by_link else 'a folder'} while --put-back works", code, out, err, restore, 3)

    # And the way back into the gather folder is taken too: the file lies in the folder that was swapped away, and is said to.
    act, restore = swap("er", by_link=False)
    laid = []

    def twice(old, new) -> None:
        if old.endswith("er/a.md") and aside.exists() and not laid:
            os.close(os.open(new.name, os.O_CREAT | os.O_WRONLY, 0o600, dir_fd=new.folder))
            laid.append(new)
        elif old.endswith("er/a.md") and not aside.exists():
            act()
    for undo in (False, True):
        laid.clear()
        if undo:
            box.killed(turn - 1, "--dispose", box.digest())      # with a.md moved, and no other file of its folder
        stop = [] if undo else [(turn, lambda *_: os.kill(os.getpid(), signal.SIGINT))]
        with box.at_rename(*stop, *((n, twice) for n in range(1 if undo else turn + 1, 3 * turn))):
            code, _out, err = box.run("--put-back", box.journal()[-1]["run_id"]) if undo else box.dispose()
        what, run = f"with no way back into the gather folder{', during the undo' * undo}", box.journal()[-1]["run_id"]
        same((code, len(laid), (aside / "a.md").read_text(), of_b()), (1, 1, "org-a a.md", theirs_too), f"{what}: {err}")
        line = re.search("^not-found work-a/deep/er/a.md: .* lies in (.*) now$", err, re.M)
        expect(line and os.path.samefile(line.group(1), aside) and f"Still in the gather folder: {0 if undo else 2}. Not found any more: 1." in err and
               f"--put-back {run}" in err, f"{what}: {err}")
        restore()
        (box.root / f"_config/.disposal/disposed-org-a-{run}/work-a/deep/er/a.md").unlink()
        same((box.run("--put-back", run)[0], box.places(), box.gathered(), of_b()), (0, before, set(), theirs_too), f"{what}: the undo")


LAID = ("before the comparison", "after the last look at the rest", "in the place of a file", "at the send",
        "at the send, with a folder shut there", "at the send, and the system names no place", "before --put-back")


@arm(('    its = {path for path, inode in found.items() if moved is None or', '    its = {path for path, inode in found.items() if True or'),
     ('        if amiss.strange or amiss.missing:\n', '        if False:\n'),
     ('        (lost if not _has_its_line(root, ws, run) else known if _still_out(root, run) else mixed).append(run)\n',
      '        (lost if not _has_its_line(root, ws, run) else known).append(run)\n'),
     ('        if len(own) > known:\n', '        if False:\n'),
     ('           or path in out and out[path].inode == inode}\n', '           or path in out}\n'),
     ('    if why or any(amiss):\n', '    if why or amiss.unread:\n'),
     ('    if why or any(amiss):\n', '    if why or amiss.strange:\n'),
     ('    with contextlib.suppress(OSError):\n        return os.fsdecode(fcntl', '    if True:\n        return os.fsdecode(fcntl'), moves=True)
def dispose_takes_and_puts_back_only_what_it_moved(box, moments=LAID):
    """Another hand lays a folder with a file of org-b's in the folder of the run. It is never put into a folder of
    org-a's, no run ends well with it in the Trash, and it is named. What the message says to do about it works."""
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    for name in ("one.md", "two.md"):
        box.write(f"work-a/{name}", name)
    file = box.write("projects/org-b-home/notes/theirs.md", "org-b's")
    before, digest, moves = box.places(), box.digest(), {row.path for row in box.plan().moves}
    its, laid, waiting, full = file.parent, "work-a/notes/theirs.md", box.root / "_config/.disposal", len(moves)
    others = {path: was for path, was in before.items() if path != "projects/org-b-home/notes/theirs.md"}

    def folder() -> Path:
        return waiting / f"disposed-org-a-{box.journal()[-1]['run_id']}"

    def lay(*_) -> None:
        its.rename(folder() / "work-a/notes")

    def goes_on(what) -> None:
        """Nobody's listing waits any more, and every file is in its place."""
        same((box.places(), box.gathered()), (before, set()), f"laid there {what}: the files at the end")
        same((box.run()[0], [row.reason for row in box.listing("org-b").open]), (0, []), f"laid there {what}: the listings at the end")

    def stays_there(what, told) -> None:
        """org-b's file lies where the hand laid it, and is named. Every file of org-a's is back."""
        there = folder() / laid
        same((box.places(), there.exists()), (others, True), f"laid there {what}: the files, and org-b's: {told}")
        expect(f"Put back: {full}. Still in the gather folder: 0. Not moved by this run, and left there: 1." in told and
               f"not-moved {laid}\n" in told and "Move it to where it belongs" in told, f"laid there {what}: {told}")
        # The preview promises no undo for it, and --put-back touches it no more than the run did.
        told = box.refuses("unfinished")
        expect("as still out of its place, but its folder in _config/.disposal holds something, or cannot be read" in told and
               "Move a file that is on it back into the workspace, to the path it has inside that folder" in told and
               box.mod.BY_HAND in told and
               "moved is back" not in told,
               f"laid there {what}: the preview: {told}")
        told = box.refuses("folder-mixed", "--put-back", folder().name[len("disposed-org-a-"):])
        expect("holds 1 files, and by the journal at most 0 of them can be this run's" in told and laid in told and
               "with only files on your list, the count is wrong: move each back into the workspace by hand" in told and
               box.mod.BY_HAND in told,
               f"laid there {what}: the undo: {told}")
        same((box.places(), there.exists()), (others, True), f"laid there {what}: the files after the undo")
        there.parent.rename(its)                         # what the messages say to do
        goes_on(what)

    def undone(what) -> None:
        """The undo of a run whose files wait in its folder beside org-b's: refused, until that one is taken out."""
        run, waits = folder().name[len("disposed-org-a-"):], box.gathered()
        code, out, told = box.run("--put-back", run)
        same((code, told.split(":")[0], box.gathered(), file.exists()), (2, "DISPOSE-REFUSED class=folder-mixed", waits, False),
             f"laid there {what}: the undo, what lies in the folder after it, and org-b's file: {out}{told}")
        expect(f"holds {full + 1} files, and by the journal at most {full} of them can be this run's" in told and laid in told,
               f"laid there {what}: the undo: {told}")
        (folder() / laid).parent.rename(its)
        same(box.run("--put-back", run), (0, f"PUT BACK {full} files of run {run}\n", ""), f"laid there {what}: the undo after that")
        goes_on(what)
    last = box.mod._last_message

    def late(*a) -> tuple:
        lay()
        return last(*a)
    for what in moments:
        if what == "before the comparison":
            with box.at_rename((full, lay)):
                _code, _out, told = box.dispose(digest)
            stays_there(what, told)
            same(box.journal()[-1]["class"], "file-changed", f"laid there {what}: the journal")
        elif what == "after the last look at the rest":
            with patched(box.mod, "_last_message", late):
                _code, out, told = box.dispose(digest)
            expect("MOVED" not in out, f"laid there {what}: a run that ends well: {out}")
            stays_there(what, told)
        elif what == "in the place of a file":
            place, keep = "work-a/one.md", box.tmp / "keep"

            def replace(*_) -> None:
                (folder() / place).rename(keep)
                file.rename(folder() / place)
            with box.at_rename((full, replace)):
                told = box.stops("file-changed", digest=digest)
            same(((folder() / place).exists(), (box.ws / place).exists()), (True, False), f"{what}: org-b's file: {told}")
            expect(f"not-moved {place}\n" in told and f"not-found {place}\n" in told and
                   f"Put back: {full - 1}. Still in the gather folder: 0. Not found any more: 1." in told, f"{what}: {told}")
            (folder() / place).rename(file)
            keep.rename(folder() / place)
            run = box.journal()[-1]["run_id"]
            same(box.run("--put-back", run), (0, f"PUT BACK 1 files of run {run}\n", ""), f"{what}: the undo, by its own words")
            goes_on(what)
        elif what == "before --put-back":
            box.killed(full, "--dispose", digest, after=True)
            lay()
            undone(what)
        else:
            lazy, shut, silent, real = StandIn(box), "shut" in what, "no place" in what, fcntl.fcntl

            def no_answer(handle, act, *more):
                if act == 50:                            # F_GETPATH
                    raise OSError(5, "Input/output error")
                return real(handle, act, *more)

            def send(path) -> bool:
                if "disposed-" in path:
                    lay()
                StandIn.send(lazy, path)
                if "disposed-" in path and silent:
                    fcntl.fcntl = no_answer
                if "disposed-" in path and shut:
                    (lazy.folder / os.path.basename(path) / "work-a").chmod(0)
                return True
            lazy.send = send
            with patched(fcntl, "fcntl", real), a_reason(what):
                code, out, told = box.dispose(digest, mover=lazy)
            top = lazy.folder / lazy.sent[-1]
            (top / "work-a").chmod(0o700)
            same((code, told.split(":")[0], "MOVED" in out), (1, "DISPOSE-STOP class=trash-unconfirmed", False), f"laid there {what}: {out}{told}")
            expect(("not-read work-a: Permission denied\n" if shut else f"not-moved {laid}\n") in told and
                   "Move what is not on your list out of it, to where it belongs" in told and
                   f"the system says it lies at {'an unknown place' if silent else top}\n" in told, f"laid there {what}: {told}")
            same((box.places().keys() & moves, (top / laid).exists()), (set(), True), f"laid there {what}: the files")
            top.rename(waiting / top.name)
            undone(what)


@arm(('if there else Back()\n', 'if os.path.isdir(top) else Back()\n'),
     ('            unread[at] = exc.strerror or "the system gave no reason"\n', '            raise\n'),
     ('            missing.append(path)\n', '            pass\n'),
     ('        if not (here.there() and there.there()):\n', '        if False:\n'),
     ('        if not there.there():\n', '        if False:\n'),
     ('    except OSError:\n        return _where(handle) == was\n', '    except OSError:\n        return False\n'),
     ('getattr(exc, "strerror", None) or f"an error nobody foresaw ({type(exc).__name__})"', '"something lies in its place"'),
     moves=True)
def dispose_says_what_moved_whatever_happens_to_its_folder(box):
    """Another hand moves the gather folder, or takes its permissions, while a run or an undo works, with
    Ctrl-C at the same moment too. No ending says that nothing moved, or that all is back, when that is untrue."""
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    for name in ("one.md", "two.md", "zz.md"):
        box.write(f"work-a/{name}", name)
    before, place, digest = box.places(), box.root / "_config/.disposal", box.digest()

    def folder() -> Path:
        return place / f"disposed-org-a-{box.journal()[-1]['run_id']}"

    def renamed(top):
        away = top.rename(place / f"renamed-{len(os.listdir(place))}")
        return lambda: away.rename(top)

    def moved_away(_top):
        place.rename(box.tmp / "away")
        return lambda: (box.tmp / "away").rename(place)

    def shut(path):
        path.chmod(0)
        return lambda: path.chmod(0o700)

    def taken_out(top):
        (top / "work-a").rename(box.tmp / "taken")
        return lambda: ((top / "work-a").exists() and shutil.rmtree(top / "work-a"), (box.tmp / "taken").rename(top / "work-a"))
    troubles = {"the gather folder is renamed": (renamed, 0), "a folder is taken out of it": (taken_out, 2),
                "the gather folder is shut": (shut, 4), "a folder in it is shut": (lambda top: shut(top / "projects"), 2),
                "the disposals' folder is moved away": (moved_away, 0), "the disposals' folder is shut": (lambda _top: shut(place), 0)}

    def ended(what, acts, left, *more, **kw) -> str:
        """One command with a trouble in it: what it says is true, and once the trouble is over all comes back."""
        undo = []
        with box.at_rename(*((n, lambda *_, act=act: undo.append(act())) for n, act in acts)), a_reason(what):
            code, out, err = box.run(*more, typed="org-a\n", **kw)
        run = told_truly(box, before, what, code, out, err)
        same(len(before.keys() - box.places().keys()), left, f"{what}: files out of their places: {err}")
        for back in undo:
            back()
        if left:
            expect(run in box.refuses("unfinished"), f"{what}: the preview does not name the run")
            same(box.run("--put-back", run), (0, f"PUT BACK {left} files of run {run}\n", ""), f"{what}: the undo")
        same((box.places(), box.gathered()), (before, set()), f"{what}: the files at the end")
        same(box.run()[0], 0, f"{what}: the next preview")
        return err
    full = len(box.plan().moves)
    # The folder is gone from its place when everything is ready for the Trash, or is shut by then.
    last, undo = box.mod._last_message, []

    def late(*a):
        undo.append(renamed(folder()))
        return last(*a)
    with patched(box.mod, "_last_message", late):
        told = box.stops("file-changed", digest=digest)
    expect(f"Put back: {full}." in told, f"renamed before it is sent: {told}")
    lazy = StandIn(box)
    lazy.send = lambda path: StandIn.send(lazy, path) if "check" in path else bool(place.chmod(0))
    told = box.stops("trash-failed", digest=digest, mover=lazy)
    place.chmod(0o700)
    expect(f"Put back: {full}." in told and box.places() == before, f"shut when it is sent: {told}")
    # Each file that stays has the system's own reason, and before an undo begins too.
    box.killed(full, "--dispose", digest)
    run, notes, taken = box.journal()[-1]["run_id"], box.root / "proj-a/notes", box.ws / "work-a/one.md"
    top = folder()
    with box.shut(top.relative_to(box.root)):
        same(run in box.refuses("disposal-unreadable", "--put-back", run), True, "a gather folder that is shut")
    notes.chmod(0o500)
    taken.write_text("new")
    code, out, err = box.run("--put-back", run)
    same(code, 1, "with two files that cannot go back")
    lines = dict(re.findall("^put-back-blocked (.*?): (.*)$", err, re.M))
    same(lines, {"projects/proj-a/notes/plan-a.md": "Permission denied", "work-a/one.md": "something lies in its place"}, "the reasons")
    notes.chmod(0o755)
    taken.unlink()
    same(box.run("--put-back", run)[0], 0, "once both are put right")
    same((box.places(), box.gathered()), (before, set()), "the files after the undo")
    for what, (act, left) in troubles.items():
        # Four files are out: two below projects/, and two below work-a/.
        told = ended(what, [(4, lambda act=act: act(folder()))], left, "--dispose", digest)
        expect(re.match("DISPOSE-STOP class=(file-changed|io-error):", told) and (left or "Put back: 4." in told), f"{what}: {told}")
        told = ended(f"{what}, and Ctrl-C", [(4, lambda act=act: (act(folder()), os.kill(os.getpid(), signal.SIGINT))[0])], left,
                     "--dispose", digest)
        expect(told.startswith("DISPOSE-STOP class=interrupted:"), f"{what}, and Ctrl-C: {told}")
    # While --put-back works: a folder that is shut keeps its files and is named, and the rest goes back.
    for what, (act, _left) in troubles.items():
        box.killed(full, "--dispose", digest)
        run, undo = box.journal()[-1]["run_id"], []
        with box.at_rename((2, lambda *_, act=act: undo.append(act(folder())))), a_reason(what):
            code, out, err = box.run("--put-back", run)
        told_truly(box, before, f"{what} during the undo", code, out, err)
        undo[0]()
        if box.gathered():
            same(box.run("--put-back", run)[0], 0, f"{what}: a second undo")
        same((box.places(), box.gathered()), (before, set()), f"{what} during the undo: the files at the end")


@arm(('        (lost if not _has_its_line(root, ws, run) else known if _still_out(root, run) else mixed).append(run)\n',
      '        known.append(run)\n'),
     ('            raise _refused("unknown-run", f"{_without_its_line(run_id)} ', '            raise _refused("unknown-run", f"the journal has no disposal {run_id} of this organization. '),
     ('KeyError, TypeError, AttributeError, h.HarnessStop) as exc:', 'KeyError, h.HarnessStop) as exc:'),
     ('            except (OSError, TypeError, AttributeError) as exc:\n', '            except OSError as exc:\n'),
     ('        if not _undo_works(root, ws, run_id, listing.organization_id):\n', '        if False:\n'),
     ('back.advice(name, run_id, _undo_works(root, ws, run_id, listing.organization_id))', 'back.advice(name, run_id, True)'),
     ('        works = _undo_works(root, ws, run_id, started[0]["organization_id"])\n', '        works = True\n'),
     ('    with contextlib.suppress(OSError, TypeError, AttributeError):\n        return any(', '    if True:\n        return any('),
     ('text = export().NO_LISTING[exc.cls][1] + WAY_OUT.get(exc.cls, "")', 'text = export().NO_LISTING[exc.cls][1]'),
     ('               if _undo_works(root, ws, run_id, listing.organization_id) else\n', '               if True else\n'), moves=True)
def dispose_says_how_to_undo_without_its_line(box):
    """An undo goes by one line in the harness's journal. When the line is there, the preview promises the undo.
    When it is not, or cannot be read, the preview and --put-back say what is true, and what they say to do works."""
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    box.write("work-a/one.md", "one")
    before, digest, journal = box.places(), box.digest(), box.root / "_config" / JOURNAL
    older, promise = journal.read_bytes(), "Put them back with --put-back"
    true = ("are whole", "at the path it had", "Bring back", "by hand", "out of _config/.disposal", box.mod.BY_HAND)

    # The journal is an older copy when the files are gathered: they go back, and nothing is sent.
    with box.at_rename((4, lambda *_: journal.write_bytes(older))):
        told = box.stops("no-way-back", digest=digest)
    expect("Nothing was moved" not in told and "Put back: 5." in told, f"a journal that was replaced: {told}")
    same((box.places(), box.gathered()), (before, set()), "the files after that")

    # The same with a file that cannot go back, and while --put-back works: what a run says of the way back is so then.
    taken = box.ws / box.plan().moves[0].path
    for what, spoil in (("a journal that was replaced", lambda: journal.write_bytes(older)), ("a journal that is shut", lambda: journal.chmod(0))):
        for undo in (False, True):
            had = {one["run_id"] for one in box.journal()}

            def act(*_):
                kept.append(journal.read_bytes())
                spoil(), taken.write_text("new")
            kept, place, what = [], box.root / "_config/.disposal", f"{what}{', during the undo' * undo}"
            if undo:
                box.killed(5, "--dispose", digest)
                taken.write_text("new")
            with box.at_rename((2 if undo else 4, act)), a_reason(what):
                _code, _out, told = box.run("--put-back", box.journal()[-1]["run_id"]) if undo else box.dispose(digest)
            journal.chmod(0o600)
            run = next(iter({name[len("disposed-org-a-"):] for name in os.listdir(place)
                             if box.trash_paths(place / name)}), None)
            expect(run and run not in had, f"{what}: no file is left in the folder: {told}")
            expect("Still in the gather folder: 1." in told and f"--put-back {run}" not in told, f"{what}: {told}")
            same([word for word in (run, *true) if word not in told], [], f"{what}: not said: {told}")
            journal.write_bytes(kept[0])                 # followed: the copy that has the line, and the place set free
            taken.unlink()
            same((box.run("--put-back", run)[0], box.places(), box.gathered()), (0, before, set()), f"{what}: the undo")

    # The same while the Trash program works, which then reports a failure: the folder is in the Trash by now.
    for loses in (True, False):
        mover, what = StandIn(box), f"a journal that {'loses' if loses else 'keeps'} the line during the send"

        def send(path) -> bool:
            StandIn.send(mover, path)
            if "disposed-" in path:
                kept.append(journal.read_bytes())
                journal.write_bytes(older if loses else kept[-1])
            return "disposed-" not in path
        mover.send = send
        told = box.stops("trash-unconfirmed", digest=digest, mover=mover)
        name = mover.sent[-1]
        run = name[len("disposed-org-a-"):]
        same(f"--put-back {run}" in told, not loses, f"{what}: whether the undo is promised: {told}")
        same([word for word in ("lay it in _config/.disposal", *(true if loses else ())) if word not in told], [], f"{what}: not said: {told}")
        journal.write_bytes(kept[-1])                    # followed: the copy that has the line, and the folder in its place
        (mover.folder / name).rename(box.root / "_config/.disposal" / name)
        same((box.run("--put-back", run)[0], box.places(), box.gathered()), (0, before, set()), f"{what}: the undo")

    box.killed(4, "--dispose", digest)
    run, whole = box.journal()[-1]["run_id"], journal.read_bytes()
    line = next(text for text in whole.decode().splitlines(True) if "disposal-started" in text and run in text)
    folder, kept = box.root / f"_config/.disposal/disposed-org-a-{run}", box.tmp / "kept"
    expect(promise in box.refuses("unfinished"), "the preview does not promise the undo that works")

    def lost(what) -> None:
        for more in ((), ("--put-back", run)):
            told = box.refuses("unknown-run" if more else "unfinished", *more)
            same([word for word in (run, *true) if word not in told], [], f"{what}: not said by {more or 'the preview'}: {told}")
            expect(promise not in told, f"{what}: an undo that does not work is promised: {told}")
            expect(more or "org-a" not in told, f"{what}: a preview names the organization")
    journal.write_bytes(older)
    lost("an older journal")
    journal.unlink()
    lost("no journal")
    # What it says, followed: with the folder elsewhere the listings go on, and with the line back in the journal the undo works.
    folder.rename(kept)
    same((box.run()[0], box.run(oid="org-b")[2].split(":")[0]), (0, "DISPOSE-REFUSED class=not-archived"), "with the folder out of the way")
    same([row.reason for row in box.listing("org-b").open], [], "what waits in org-b's listing")
    journal.write_bytes(older + line.encode())
    kept.rename(folder)
    same(box.run("--put-back", run), (0, f"PUT BACK 3 files of run {run}\n{not_known(2, 5)}", ""), "the undo, with the one line back in its place")
    same((box.places(), box.gathered()), (before, set()), "the files after it")
    # Or by hand: each file lies at the path it had, and an empty folder that stays stops nothing.
    box.killed(4, "--dispose", digest)
    run = box.journal()[-1]["run_id"]
    folder = box.root / f"_config/.disposal/disposed-org-a-{run}"
    journal.write_bytes(older)
    for path in box.trash_paths(folder):
        (folder / path).rename(box.ws / path)
    same((box.places(), box.run()[0]), (before, 0), "the files after a hand has put them back, and the preview")

    # A line of another workspace, as in a copy of the workspace folder, and an id that is another organization's.
    box.killed(4, "--dispose", digest)
    run, whole = box.journal()[-1]["run_id"], journal.read_text()
    said = box.refuses("unknown-run", "--put-back", run, oid="org-b")
    expect("--org" in said and "journal has no line" not in said, f"another organization's id: {said}")
    journal.write_text(whole.replace(f'"workspace":{os.stat(box.ws).st_ino}', '"workspace":1'))
    expect(journal.read_text() != whole and promise not in box.refuses("unfinished"), "an undo is promised for another workspace's line")
    said = box.refuses("usage", "--put-back", run)
    expect("by hand" in said and f"disposed-org-a-{run}" in said, f"another workspace's line: {said}")
    # A journal that nobody can read: an entry whose run id is a list, which only a hand can write, and one that is shut.
    for what, spoil in (("a run id that is a list", lambda: journal.write_text(whole + '{"event": "x", "run_id": ["y"]}\n')),
                        ("a journal that is shut", lambda: journal.chmod(0))):
        spoil()
        for more in ((), ("--put-back", run)):
            with a_reason(what):
                said = box.refuses("journal-unreadable", *more)
            expect(all(word in said for word in ("are whole", "at the path it had", "plain file")), f"{what}: {said}")
        journal.chmod(0o600)
        journal.write_text(whole)
    same(box.run("--put-back", run)[0], 0, "the undo at the end")
    same((box.places(), box.gathered()), (before, set()), "the files at the end")


def refused_after_the_prompt(box, cls, digest, what, written="", **kw) -> str:
    """The message of a disposal that ends with `cls` once the id was typed: a refusal, with a reason, and
    every file is where it was. A run writes into the journal, so of the file `written` only its place counts."""
    def places() -> dict:
        return {path: was if path != written else was[:2] for path, was in box.places().items()}
    before = places()
    with a_reason(what):
        code, _out, told = box.run("--dispose", digest, typed="org-a\n", **kw)
    same((code, told.split(":")[0].rstrip()), (2, f"DISPOSE-REFUSED class={cls}"), what)
    same(box.questions, 1, f"questions asked, {what}")
    expect("Nothing was moved." in told, f"{what}: {told}")
    same((places(), box.gathered()), (before, set()), f"the files, {what}")
    expect(not [name for name in box.trash.sent if name.startswith("disposed-")], f"files went to the Trash, {what}")
    return told


@arm(('    if not found or found[0].get("workspace") != workspace:\n', '    if False:\n'),
     ('    if not found or found[0].get("workspace") != workspace:\n', '    if not found:\n'),
     ('        if not _on_the_way(str(harness()._journal_path(Path(root)))) & moves:\n', '        if True:\n'),
     ('        found.add((info.st_dev, info.st_ino))\n        if stat.S_ISLNK(info.st_mode):\n',
      '        found = {(info.st_dev, info.st_ino)}\n        if stat.S_ISLNK(info.st_mode):\n'),
     ('        _journal_is_a_file(root)\n        interrupted', '        interrupted'),
     ('                _journal_is_a_file(root)\n                started', '                started'), moves=True)
def dispose_moves_nothing_it_could_not_put_back(box):
    """The line a put-back goes by is found again before the first file moves, or nothing moves."""
    h, digest = box.mod.harness(), box.digest()
    journal, append = box.root / "_config" / JOURNAL, h._append

    def undone(what, written="") -> None:
        """A disposal that is killed with one file left to move is undone by its run id. A run writes
        into the journal, so of the file `written` only its place counts."""
        def places() -> dict:
            return {path: was if path != written else was[:2] for path, was in box.places().items()}
        before = places()
        box.killed(len(box.plan().moves), "--dispose", box.digest())
        run = json.loads(journal.read_text(encoding="utf-8").splitlines()[-1])["run_id"]
        same(box.run("--put-back", run)[0], 0, f"the undo after a kill, {what}")
        same((places(), box.gathered()), (before, set()), f"the files after it, {what}")

    def torn(root, event, run_id, producer, **fields):   # what is written stands behind a torn line
        with open(journal, "a") as stream:
            stream.write('{"event": "changed", "run')
            stream.write(json.dumps({"event": event, "run_id": run_id, "producer": producer, **fields}) + "\n")

    def lost(*a, **fields):                              # written, and gone at once
        was = journal.read_bytes()
        append(*a, **fields)
        journal.write_bytes(was)

    def other(root, event, run_id, producer, **fields):  # the line is there, and says another workspace
        append(root, event, run_id, producer, **{**fields, "workspace": 1})

    def fails(*_a, **_fields):
        raise PermissionError(13, "Permission denied")
    was = journal.read_bytes()
    for what, writes in (("behind a torn line", torn), ("a line that is lost", lost), ("no line", lambda *_a, **_f: None),
                         ("another workspace's line", other), ("a journal that takes no line", fails)):
        with patched(h, "_append", writes):
            told = refused_after_the_prompt(box, "no-way-back", digest, what)
        expect("could not be written so that this disposal can be undone" in told, f"{what}: {told}")
        journal.write_bytes(was)
    # One that cannot be read from the prompt on, and one that is a pipe: no line of it says anything.
    def shut():
        journal.chmod(0)
    try:
        code, _out, err = box.run("--dispose", digest, typed="org-a\n", meanwhile=shut)
    finally:
        journal.chmod(0o600)
    same((code, err.split(":")[0], box.gathered()), (2, "DISPOSE-REFUSED class=journal-unreadable", set()), "with no way to read it")
    kept = journal.rename(box.tmp / "journal")
    os.mkfifo(journal)
    with theirs.opened_by_nobody(journal) as opened:
        for more in ((), ("--dispose", digest), ("--put-back", RUN)):
            box.refuses("journal-unreadable", *more)
        expect(not opened(), "a pipe in the journal's place was opened")
    journal.unlink()

    # A journal behind a link, in a file that stays: the disposal goes on, and is undone.
    os.symlink(kept, journal)
    undone("with the journal behind a link")
    # And in a file of org-a's, or behind a link of org-a's: the link in _config keeps both, and the disposal is undone.
    journal.unlink()
    inside = box.root / "proj-a/journal.jsonl"
    kept.rename(inside)
    os.symlink("../proj-a/journal.jsonl", journal)
    expect("proj-a/journal.jsonl" not in moved(box.plan()), "the journal is among the files that move")
    undone("with the journal in a file of org-a's", written="projects/proj-a/journal.jsonl")
    inside.rename(kept)
    os.symlink(kept, inside)
    expect("proj-a/journal.jsonl" not in moved(box.plan()), "a link to the journal is among the files that move")
    undone("with the journal behind a link of org-a's")
    for link in (inside, journal):
        link.unlink()
    kept.rename(journal)

    # A journal that comes to lie in a file that moves, or behind a link that moves, only once the list is made.
    def comes_there(root, *a, **fields):
        append(root, *a, **fields)
        inside.write_bytes(journal.read_bytes())         # through the link, when it is one
        journal.unlink()
        os.symlink("../proj-a/journal.jsonl", journal)
    for what, make in (("the journal is a file that moves", lambda: inside.write_text("x")),
                       ("a link to the journal moves", lambda: os.symlink(box.put(kept, "x"), inside))):
        make()
        was = journal.read_bytes()
        expect("proj-a/journal.jsonl" in moved(box.plan()), f"{what}: it is not among the files that move")
        with patched(h, "_append", comes_there):
            refused_after_the_prompt(box, "no-way-back", box.digest(), what, written="projects/proj-a/journal.jsonl")
        for path in (journal, inside):
            path.unlink()
        journal.write_bytes(was)

    # With a last line that is torn, by a crash or by hand, the run's own line stands alone.
    with open(journal, "a") as stream:
        stream.write('{"event": "changed", "run_id": "2026')
    undone("with a torn last line")
    box.disposed()


@arm(('    except OSError as exc:\n        raise _not_begun(exc) from exc\n', '    except ZeroDivisionError as exc:\n        raise _not_begun(exc) from exc\n'),
     ('        if ended.cls == "io-error" and not any(back):\n', '        if False:\n'),
     ('                if lock is None:\n                    raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT))\n', ''),
     ('                with _in_our_words():\n                    folders = _its_folders(plan) ', '                if True:\n                    folders = _its_folders(plan) '), moves=True)
def dispose_refuses_until_the_first_move(box):
    """A system error between the prompt and the first rename is a refusal, with a reason and what to do."""
    config, digest = box.root / "_config", box.digest()
    gathering, real = config / ".disposal", box.mod._rename

    def told(what, **kw) -> None:
        text = refused_after_the_prompt(box, "io-error", digest, what, **kw)
        expect("Permission denied" in text and "Look at the permissions of _config" in text, f"{what}: {text}")

    def denied(*_a, **_kw):
        raise PermissionError(13, "Permission denied")
    # The first folder this tool makes, on a disk where nothing may be made.
    config.chmod(0o500)
    try:
        told("the disposals' folder cannot be made")
    finally:
        config.chmod(0o700)
    expect(not gathering.exists(), "the folder is there")
    # The folder that gathers the files, once the test folder has arrived in the Trash.
    lazy = StandIn(box)
    lazy.send = lambda path: StandIn.send(lazy, path) and not gathering.chmod(0o500)
    try:
        told("the gather folder cannot be made", mover=lazy)
    finally:
        gathering.chmod(0o700)
    # Every other call on the way there.
    e, h = box.mod.export(), box.mod.harness()
    for what, owner, name in (("the plan is read again", box.mod, "_nothing_unfinished"), ("the run's id is made", h, "_new_run_id"),
                              ("its folders are looked up", box.mod, "_its_folders"), ("the first folder on the way is made", box.mod._Way, "to"),
                              ("the first file is renamed", box.mod, "_rename")):
        calls, shipped_one = [], getattr(owner, name)

        def second(*a, _name=name, _one=shipped_one, _calls=calls, **kw):
            _calls.append(a)                             # what is read before the prompt too fails the second time
            return denied() if _name != "_nothing_unfinished" or len(_calls) == 2 else _one(*a, **kw)
        with patched(owner, name, second):
            told(f"no permission when {what}")
        same(len(calls), 2 if name == "_nothing_unfinished" else 1, f"calls when {what}")
    # The disposals' folder is gone again, and the records can no longer be read: each has its own reason.
    took = box.mod._take
    with patched(box.mod, "_take", lambda root, how: None if how == fcntl.LOCK_EX else took(root, how)):
        text = refused_after_the_prompt(box, "io-error", digest, "the disposals' folder is gone")
        expect("No such file or directory" in text, f"the reason: {text}")

    def unread(_plan):
        raise e.ListingError("records-unreadable")
    with patched(box.mod, "_its_folders", unread), a_reason("with records nobody can read"):
        box.refuses("records-unreadable", "--dispose", digest, typed="org-a\n")
    # Control: once one file has moved, it goes back and the run is a stop.
    before = box.places()
    with box.at_rename((2, denied)):
        text = box.stops("io-error", digest=digest)
    expect("Put back: 1. Still in the gather folder: 0." in text, f"after the first move: {text}")
    same((box.places(), box.gathered()), (before, set()), "the files after it")
    box.disposed(digest=digest)


@arm(('    if not plan.moves:\n        return Result(lines=(_nothing_moves(plan),))\n    _reach', '    _reach'),
     ('return f"NOTHING no file would move. Owned paths that are absent and were not checked: {absent}"',
      'return "NOTHING no file would move."'), moves=True)
def dispose_second_run_ends_cleanly(box):
    box.record("org-a", owned=("projects/org-a-home", "work-gone"))
    told, _folder = box.disposed()
    expect("NOT CHECKED 1 owned paths that are absent" in told, "the absent path is not counted")
    nothing, lines = "NOTHING no file would move. Owned paths that are absent and were not checked: 1\n", box.journal()
    with box.after():
        same(box.run("--dispose", "x", typed="org-a\n"), (0, nothing, ""), "a second run")
        same(box.questions, 0, "questions asked")
        same(box.run()[1].splitlines()[-1] + "\n", nothing, "the preview")
    same((box.journal(), len(box.trash.sent)), (lines, 2), "what the second run left")


@arm(('                    as_listed = _is_as_listed(row, new)\n', ''),
     ('            if as_listed:\n', '            if True:\n'),
     ('            plan = read(plan.asked, alone=True)\n', '            read(plan.asked, alone=True)\n'),
     ('(now.type == "system" if row.seen.type == "system" else now == row.seen)',
      '(now.type == "system" if row.seen.type == "system" else now._replace(inode=0) == row.seen._replace(inode=0))'),
     ('_seen(new.name, new.folder) or row.seen\n', 'row.seen\n'), moves=True)
def dispose_stops_on_a_changed_file(box):
    for name in "123":
        box.write(f"projects/proj-a/plan-{name}.md", f"plan {name}\n")
    victim, keep = box.root / "proj-a/plan-3.md", box.tmp / "keep"
    rows = [row.path for row in box.plan().moves]
    turn = rows.index("projects/proj-a/plan-3.md") + 1

    def edited(*_):
        victim.write_text("plan 4\n")

    def removed(*_):
        victim.rename(keep)

    def replaced(*_):                                    # by one of the same size and time
        info = victim.stat()
        victim.rename(keep)
        victim.write_text("plan 4\n")
        os.utime(victim, ns=(info.st_atime_ns, info.st_mtime_ns))
    for change in (edited, removed, replaced):
        for when in (1, turn):                           # before the file's turn, and in the middle of it
            if change is removed and when == turn:
                continue                                 # the rename itself fails then
            victim.write_text("plan 3\n")
            before, digest = box.places(), box.digest()
            with box.at_rename((when, change)):
                told = box.stops("file-changed", digest=digest)
            expect("projects/proj-a/plan-3.md" in told, "the file is not named")
            after, name = box.places(), "projects/proj-a/plan-3.md"
            was, now = before.pop(name), after.pop(name, None)
            same((after, box.gathered()), (before, set()), f"the other files, {change.__name__} at {when}")
            expect(now != was, "the file is as it was")
            if keep.exists():
                keep.unlink()
    # At the prompt: the list no longer fits, and nothing has moved.
    victim.write_text("plan 3\n")
    digest = box.digest()
    box.refuses("stale-list", "--dispose", digest, typed="org-a\n", meanwhile=edited)
    same([line["event"] for line in box.journal()][-1:], ["disposal-stopped"], "no run began")
    # Replaced in the middle of its move, with something in its place when it should go back at once: what came along
    # waits in the run's folder, and is the run's.
    victim.write_text("plan 3\n")
    with box.at_rename((turn, replaced), (turn + 1, lambda *_: victim.write_text("a third"))):
        told = box.stops("file-changed")
    expect("Still in the gather folder: 1." in told and "not-moved" not in told and
           "put-back-blocked projects/proj-a/plan-3.md: something lies in its place" in told, f"with its place taken: {told}")
    victim.unlink(), keep.unlink()
    same((box.run("--put-back", box.journal()[-1]["run_id"])[0], victim.read_text()), (0, "plan 4\n"), "the undo of that")


@arm(('            rows.append(moving("leftovers", row.reason, row.path, row.size))\n    return rows\n',
      '            rows.append(moving("leftovers", row.reason, row.path, row.size))\n    return rows + ['
      'moving("files", r.reason, r.path) for r in listing.elsewhere if r.path and ":" not in r.path]\n'),
     ('        if says != was[path] if path in was else ours:\n', '        if True:\n'), moves=True)
def dispose_leaves_other_owners_files(box):
    everything(box)
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    mine = on_disk(box)
    others = {p: was for p, was in box.places().items() if not any(p == m or p.startswith(f"{m}/") for m in mine)}
    expect({"projects/_pmo/page-odd.md", "projects/_pmo/people/person-b.md", "projects/CLAUDE.md"} <= set(others),
           "the workspace holds nothing of others in shared folders")
    late = box.root / "proj-b/late.md"
    with box.at_rename((4, lambda *_: late.write_text("late\n"))):
        told, folder = box.disposed()
    now = box.places()
    expect("projects/proj-b/late.md" in now, "the file added during the run is gone")
    same({p for p, was in others.items() if now.get(p) != was}, set(), "files of others that are changed or gone")
    held = {os.path.relpath(os.path.join(here, name), folder) for here, _f, names in os.walk(folder) for name in names}
    same({re.sub("/[.]git/.*", "/.git", p) for p in held}, mine - {"projects/_config/org-a.md"}, "what is in the Trash")


@arm(('    if not export()._holds_something(os.path.join(ws, folder)):\n        return [folder]\n', ''),
     ('    found = {path for path in found if path != config and', '    found = {path for path in () if path != config and'),
     ('"STILL IN ITS FOLDERS {len(still)} files', '"STILL IN ITS FOLDERS 0 files'), moves=True)
def dispose_leaves_and_names_empty_folders(box):
    box.write("projects/proj-a/deep/er/x.md")
    box.write("projects/proj-a/shut/x.md")
    before = {here for here, _folders, _names in os.walk(box.ws)}
    with box.shut("proj-a/shut/x.md"):
        told, _folder = box.disposed()
    after = {here for here, _folders, _names in os.walk(box.ws) if ".disposal" not in here}
    same(before - after, set(), "folders that are gone")
    names = "projects/org-a-home, projects/proj-a/deep, projects/proj-a/notes"
    expect(f"EMPTY FOLDERS {names}: put them in the Trash when you are sure" in told, f"the empty folders: {told}")
    # The file, its PROJECT.md, and the Portfolio record that one names.
    expect("STILL IN ITS FOLDERS 3 files, 2 of them records that say whose others are" in told, f"what is left: {told}")
    expect("STAYS the Organization record (archived), 4 named on your list" in told, f"those, and the journal: {told}")


@arm(('        if other:\n            keep(git, "git-kept", other[0])\n', ''),
     ('            whole = [n for n in folders if n.casefold() == ".git" or os.path.islink(os.path.join(here, n))]\n            folders[:] = [n for n in folders if n not in whole]\n            found.update(self.rel(',
      '            whole = []\n            found.update(self.rel('),
     ('                size, "its history lies elsewhere")', '                size, "")'),
     ('            kind, more = "git", _held(path, folder)', '            kind, more = "git", (0, 0)'), moves=True)
def dispose_git_rules(box):
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    box.write("work-a/repo/.git/config", "[core]\n")
    box.write("work-a/repo/.git/objects/ab/planted-name", "blob")
    box.write("work-a/repo/tracked.txt", "tracked\n")
    box.write("work-a/tree/.git", "gitdir: /nowhere\n")
    lines = [line for line in box.listed() if line[2:3] == ["git-data"]]
    same(lines, [["moves", "left_out", "git-data", "work-a/repo/.git", "11", "files=2"],
                 ["moves", "left_out", "git-data", "work-a/tree/.git", "17", "its history lies elsewhere"]], "on the list")
    digest = box.digest()
    box.write("work-a/repo/.git/objects/cd/later", "blob")       # a commit after the list
    box.refuses("stale-list", "--dispose", digest, typed="org-a\n")
    # One file of the work tree stays, and so does the history that may hold it.
    shut = box.write("work-a/repo/shut.txt")
    shut.chmod(0)
    try:
        plan = box.plan()
        same(kept(plan, "git-kept"), {"work-a/repo/.git": "work-a/repo/shut.txt"}, "a kept .git")
        expect("git-kept=1" in box.run()[1], "the preview does not count it")
    finally:
        shut.chmod(0o600)
    shut.unlink()
    # So does one with a project of org-b's in its work tree, and the list does not say which.
    box.write("projects/proj-a/.git/config", "[core]\n")
    box.project("proj-a/planted-b", portfolio_id="port-b")
    lines = [line for line in box.listed() if line[3:4] == ["projects/proj-a/.git"]]
    same(lines[0][0::5], ["stays", "git-kept (work-tree) for an entry that is not this organization's"], "a .git shared with org-b")
    expect("planted-b" not in str(box.listed()), "a file of org-b's is on the list")
    shutil.rmtree(box.root / "proj-a/planted-b")
    with box.at_rename() as count:
        _told, folder = box.disposed()
    same(count[0], len(box.trash_paths(folder, whole=".git")), "one rename for each entry, a .git whole")
    same(sorted(p.name for p in (folder / "work-a/repo/.git").rglob("*") if p.is_file()), ["config", "later", "planted-name"],
         "the .git in the Trash")
    expect((folder / "work-a/tree/.git").is_file(), "the .git file")


@arm(('        for pointer in facts.linked_trees(git):\n', '        for pointer in ():\n'),
     ('            if "HEAD" in names and "objects" in folders]\n', '            if False]\n'),
     ('            if "HEAD" in names and "objects" in folders]\n', '            if "HEAD" in names]\n'),
     ('                if stat.S_ISDIR(os.stat(tree).st_mode):\n', '                if True:\n'),
     ('            except OSError:\n                out.add(self.rel(place))\n', '            except OSError:\n                pass\n'),
     ('{pointer} | (facts.work_tree(pointer) if pointer in at else set())', '{pointer}'),
     ('pointer = here.get((info.st_dev, info.st_ino), pointer)', 'pointer = pointer'),
     ('pointer = os.path.join(place, (_git_lines(', 'pointer = os.path.join("/", (_git_lines('),
     ('if path != git and (places is None or itself in places)}', 'if path != git and places is None}'),
     ('if path != git and (places is None or itself in places)}', 'if path != git and itself in (places or ())}'),
     ('for line in _git_lines(place) if line.startswith("gitdir:")]', 'for line in ()]'),
     ('for name in ("commondir", "info/alternates")', 'for name in ("commondir",)'),
     ('for name in ("commondir", "info/alternates")', 'for name in ("info/alternates",)'),
     ('            while places:\n', '            while places and len(seen) < 3:\n'),
     ('        if not stat.S_ISREG(os.stat(path).st_mode):\n            raise OSError(errno.EINVAL, "no plain file")\n        text', '        text'),
     ("    if any(line.startswith('\"') for line in lines):\n", '    if False:\n'), moves=True)
def dispose_keeps_a_git_folder_that_others_need(box):
    """A `.git` stays while a work tree that is linked to it, a `.git` file that leads into it, or a `.git` that
    borrows its objects stays. When all of those move along, it moves."""
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    main, ours = box.ws / "work-a/main/.git", "work-a/main/.git"
    box.write(f"{ours}/config", "[core]\n")
    box.write(f"{ours}/objects/ab/blob", "blob")
    box.write("work-a/main/tracked.txt")
    alternates, linked, foreign = "objects/info/alternates", f"{ours}/worktrees/l/gitdir", "projects/proj-b/.git"
    outside = box.tmp / "outside"

    def judged(what, want, files, shut="") -> None:
        """What keeps the `.git`, while these files are there: "" for nothing, else an entry's path."""
        made = [box.put(box.ws / path, text) for path, text in files.items()]
        if shut:
            (box.ws / shut).chmod(0)
        try:
            found = kept(box.plan(), "git-kept")
        finally:
            if shut:
                (box.ws / shut).chmod(0o600)
            for path in made:
                path.unlink()
            for path in ("worktrees", "modules"):
                shutil.rmtree(main / path, ignore_errors=True)
            for path in ("projects/proj-b/.git", "work-a/other", "projects/proj-b/tree", "mid"):
                shutil.rmtree(box.ws / path, ignore_errors=True)
            shutil.rmtree(outside, ignore_errors=True)
        same(found, want if isinstance(want, dict) else {ours: want} if want else {}, what)
    up = os.path.relpath(box.ws, main)                   # from the .git to the workspace
    # Work trees linked to it, that exist and stay, wherever they lie.
    judged("a linked work tree outside the workspace", "../outside/tree/.git", {
        linked: f"{outside}/tree/.git\n", "../outside/tree/.git": f"gitdir: {main}/worktrees/l\n"})
    judged("one named by a relative path", "proj-b/tree/.git", {
        linked: f"../../{up}/projects/proj-b/tree/.git\n", "projects/proj-b/tree/.git": f"gitdir: {main}/worktrees/l\n"})
    judged("a linked folder without its .git file", "../outside/tree/.git", {linked: f"{outside}/tree/.git\n", "../outside/tree/x": ""})
    module = {f"{ours}/modules/lib/m/{name}": "x" for name in ("HEAD", "objects/x")}
    judged("one linked to a submodule's history", "../outside/tree/.git", {
        **module, f"{ours}/modules/lib/m/worktrees/l/gitdir": f"{outside}/tree/.git\n", "../outside/tree/x": ""})
    judged("control: a branch with a name like that", "", {
        **module, **{f"{ours}/modules/lib/m/refs/remotes/o/{name}": "x" for name in ("HEAD", "worktrees/a/b")}})
    judged("control: one whose folder is gone", "", {linked: f"{outside}/tree/.git\n"})
    judged("a link that cannot be read", ours, {linked: f"{outside}/tree/.git\n"}, shut=linked)
    judged("a link that names nothing", ours, {linked: "\n"})
    judged("a link that names the whole disk", os.path.relpath("/", box.ws), {linked: "/\n"})
    along = {"work-a/other/.git": f"gitdir: {main}/worktrees/l\n", "work-a/other/x.txt": "x\n"}
    judged("control: a linked work tree that moves along", "", {linked: f"{box.ws}/work-a/other/.git\n", **along})
    judged("control: one spelled in other letters", "", {linked: f"{box.ws}/WORK-A/other/.git\n", **along})
    judged("a linked work tree with one file that stays", "work-a/other/x.txt",
           {linked: f"{box.ws}/work-a/other/.git\n", **along}, shut="work-a/other/x.txt")
    # Another .git that stays and leads into it, or borrows its objects.
    into = f"{ours}/modules/m/HEAD"
    judged("a .git file that leads into it", "proj-b/.git", {into: "x", foreign: f"gitdir: {main}/modules/m\n"})
    judged("one with a relative path", "proj-b/.git", {into: "x", foreign: "gitdir: ../../work-a/main/.git/modules/m\n"})
    judged("control: a .git file that leads elsewhere", "", {foreign: f"gitdir: {box.ws}/work-a/main\n"})
    judged("a .git that borrows its objects", "proj-b/.git", {f"{foreign}/{alternates}": f"# planted\n\n{main}/objects\n"})
    judged("one with a relative path", "proj-b/.git", {f"{foreign}/{alternates}": "../../../../work-a/main/.git/objects\n"})
    judged("one that borrows from a borrower", "proj-b/.git", {
        f"{foreign}/{alternates}": f"{box.ws}/mid/objects\n", "mid/objects/info/alternates": f"{main}/objects\n"})
    judged("one that shares its folder", "proj-b/.git", {f"{foreign}/commondir": f"{main}\n"})
    judged("control: a plain clone", "", {f"{foreign}/objects/ab/blob": "blob", f"{foreign}/config": "[core]\n"})
    judged("control: one that borrows elsewhere", "", {f"{foreign}/{alternates}": f"{box.ws}/mid/objects\n", "mid/objects/x": ""})
    judged("one whose borrowing cannot be read", "proj-b/.git", {f"{foreign}/{alternates}": "x\n"}, shut=f"{foreign}/{alternates}")
    judged("one with a path in quotes", "proj-b/.git", {f"{foreign}/{alternates}": '"/nowhere"\n'})
    borrower = {f"work-a/other/.git/{alternates}": f"{main}/objects\n", "work-a/other/x.txt": "x\n"}
    judged("control: a borrower that moves along", "", borrower)
    # It is asked again for each entry that comes to stay.
    judged("a borrower that stays for a file of its own", {"work-a/other/.git": "work-a/other/x.txt", ours: "work-a/other/.git"},
           borrower, shut="work-a/other/x.txt")
    # A pipe in the place of one of git's files is not opened.
    (box.ws / foreign / "objects/info").mkdir(parents=True)
    pipe = box.ws / foreign / alternates
    os.mkfifo(pipe)
    with theirs.opened_by_nobody(pipe) as opened:
        same(kept(box.plan(), "git-kept"), {ours: "proj-b/.git"}, "a pipe in the place of the list of borrowed objects")
        expect(not opened(), "a pipe among git's files was opened")
    shutil.rmtree(box.ws / foreign)
    # The list names no entry of another organization, and what keeps the .git holds until the Trash.
    tree = box.put(outside / "tree/.git", f"gitdir: {main}/worktrees/l\n")
    box.write(linked, f"{tree}\n")
    line = [line for line in box.listed() if line[3:4] == [ours]]
    same([cells[0::5] for cells in line], [["stays", "git-kept (linked-work-tree) for an entry that is not this organization's"]],
         "the line on the list")
    _told, folder = box.disposed()
    same(((main / "objects/ab/blob").exists(), (folder / "work-a/main/tracked.txt").exists()), (True, True), "the .git, and a file")


def git(box, *argv, cwd=None, fails=False) -> str:
    """Runs git itself, with an identity of its own and none of this machine's settings."""
    who = {f"GIT_{role}_{what}": text for role in ("AUTHOR", "COMMITTER")
           for what, text in (("NAME", "Example"), ("EMAIL", "example@example.invalid"))}
    done = subprocess.run(["git", "-c", "init.defaultBranch=main", "-c", "protocol.file.allow=always", *argv], cwd=cwd or box.ws,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120, env={
                              "PATH": os.environ["PATH"], "HOME": str(box.tmp), "GIT_CONFIG_NOSYSTEM": "1",
                              "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0", **who})
    expect((done.returncode != 0) == fails, f"git {argv[0]}: {done.returncode}, {done.stderr[-300:]}")
    return done.stdout


def git_needs(box) -> dict:
    """{a `.git` that stays: (the entry it stays for, the kind of need)}."""
    short = functools.partial(re.sub, "^(projects|work-a)/", "")
    return {short(row.path): (short(row.kept_for), row.need) for row in box.plan().rows if row.why == "git-kept"}


@arm(('                places += _left_out_history(place)\n', ''),
     ('            places = _histories(self.at(git))\n', '            places = [self.at(git)]\n'),
     ('        needed(facts.tree_elsewhere(git), "work-tree-elsewhere")\n', ''),
     ('            for top in _histories(self.at(git)):\n', '            for top in [self.at(git)]:\n'),
     ('                    if not any(os.path.samestat(own, here) for here in around):\n', '                    if True:\n'),
     ('                        out |= not rel.startswith("..") and self._entries(tree) or {rel}\n', '                        out |= {rel}\n'),
     ('                        out |= not rel.startswith("..") and self._entries(tree) or {rel}\n',
      '                        out |= self._entries(tree)\n'),
     ('                        continue                         # its folder is gone\n', '                        around = []\n'),
     ('os.fsdecode(urllib.parse.unquote_to_bytes(os.fsencode(path)))', 'path'),
     ('for end in ("/.git", "", ".git/.git", ".git")]', 'for end in ("/.git", "")]'),
     ('key == "partialclonefilter" or key == "promisor"', 'key == "promisor"'),
     ('    remotes |= {name for section, name, key, value in', '    remotes = {name for section, name, key, value in'),
     (' and str(value).lower() not in ("false", "no", "off", "0", ""))}', ')}'),
     ('    if scheme.lower() in ELSEWHERE if sep else re.match("[^/:]+:(?!:)", address):\n', '    if False:\n'),
     ('    if sep and scheme != "file" or not all(path.startswith("/") for path in paths):\n', '    if False:\n'),
     ('        if not named or any(section == "url" for section, *_more in settings):\n', '        if not named:\n'),
     ('        if not named or any(section == "url" for section, *_more in settings):\n',
      '        if any(section == "url" for section, *_more in settings):\n'),
     ('section[0] in ("include", "includeif") or line.endswith("\\\\"):\n', 'line.endswith("\\\\"):\n'),
     ('section[0] in ("include", "includeif") or line.endswith("\\\\"):\n', 'section[0] in ("include", "includeif"):\n'),
     ('                    if value is None:\n                        raise OSError(errno.EINVAL, "a quoted path")\n',
      '                    if value is None:\n                        continue\n'),
     ('    for name in ("config", "config.worktree"):\n', '    for name in ("config",):\n'),
     ('                section, line = (word.lower(), old if head[2] is None else head[2]), head[3]\n',
      '                section, line = (word.lower(), head[2]), head[3]\n'),
     ('re.split("[#;]", value)[0].strip()', 'value'),
     ('        need = f" ({row.need})" if row.need else ""\n', '        need = ""\n'),
     ('path: "unreadable-git" if places is None else "shared-history" for', 'path: "shared-history" for'),
     ('    if os.path.lexists(os.path.join(git, "shallow")):    # and git does not note from which one\n', '    if False:\n'),
     ('        if "git" in moving.values():\n', '        if False:\n'),
     ('    tops = [here for part in ("modules", "worktrees")\n', '    tops = [here for part in ("modules",)\n'),
     ('        if not fetched:\n', '        if False:\n'),
     ('                if os.path.lexists(os.path.join(place, "locked")):       # its folder', '                if False:       # its folder'), moves=True)
def dispose_keeps_a_git_folder_that_git_still_draws_on(box):
    """Git knows more ways to lean on a `.git` than its links. A repository that left out a part of its history when
    it was cloned, the history of a submodule in another `.git`, and settings that name a work tree elsewhere keep
    it. The settings are read as text, and what is not plain in them keeps it too. The list says what kind of need."""
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    home, theirs_ = box.ws / "work-a", box.root / "proj-b"
    # Each repository of org-b's leans on one of org-a's, by settings of one form.
    def fetches(url, more="promisor = true") -> str:
        return f'[core]\n\tbare = false ; plain\n[remote "o"]\n\turl = {url}\n\t{more}\n'
    pairs = {"file": fetches("file://{}"), "path": fetches("{}/ # the first"), "percent": fetches("file://{}"),
             "git": fetches("{}/.git"), "filter": fetches("{}", "partialclonefilter = blob:none"),
             "old": '[extensions] partialClone = o\n[remote.o]\nURL = {}\n', "ending": fetches("file://{}")}
    controls = {"host": fetches("https://example.invalid{}"), "ssh": fetches("example.invalid:{}"), "off": fetches("{}", "promisor = Off"),
                "plain": fetches("{}", "; a word with \\")}
    folders = {name: {"percent": "a b", "ending": "ending.git"}.get(name, name) for name in (*pairs, *controls)}
    for name, text in {**pairs, **controls}.items():
        repo = home / folders[name]
        box.write(f"work-a/{repo.name}/.git/objects/x")
        repo = str(repo).replace(" ", "%20").replace("ending.git", "ending")      # git tries the address with .git behind it
        box.write(f"projects/proj-b/{name}/.git/config", text.format(repo))
    box.write("projects/proj-b/module/.git/modules/m/HEAD")
    box.write("projects/proj-b/module/.git/modules/m/objects/info/alternates", f"{home}/borrowed/.git/objects\n")
    box.write("work-a/borrowed/.git/objects/x")
    box.write("projects/proj-b/tree/.git/config.worktree", fetches(f"{home}/second"))
    box.write("work-a/second/.git/objects/x")
    want = {f"{folders[name]}/.git": (f"proj-b/{name}/.git", "shared-history") for name in pairs}
    same(git_needs(box), {**want, "borrowed/.git": ("proj-b/module/.git", "shared-history"),
                          "second/.git": ("proj-b/tree/.git", "shared-history")}, "what leans on what, by the settings")
    shutil.rmtree(theirs_)
    shutil.rmtree(home)
    (box.tmp / "elsewhere").mkdir()
    # A `.git` whose own settings, or a submodule's in it, name a work tree elsewhere.
    tree = "[core]\n\tworktree = {}\n".format
    for name, text in (("gone", tree(box.tmp / "gone")), ("moves", tree("../../along")), ("empty", tree("../../nothing")),
                       ("own", tree("..")), ("quoted", tree(f'"{box.tmp}/elsewhere"'))):
        box.write(f"work-a/{name}/.git/config", text)
    for name, text in (("sub", tree("../../../lib")), ("subaway", tree(box.tmp / "elsewhere"))):      # with an empty folder
        (home / name / "lib").mkdir(parents=True)
        box.write(f"work-a/{name}/.git/modules/m/HEAD")
        box.write(f"work-a/{name}/.git/modules/m/objects/x")
        box.write(f"work-a/{name}/.git/modules/m/config", text)
    box.write("work-a/along/x.md")
    (home / "nothing").mkdir()
    away = {"empty/.git": ("nothing", "work-tree-elsewhere"), "subaway/.git": ("../elsewhere", "work-tree-elsewhere"),
            "quoted/.git": ("quoted/.git", "unreadable-git")}
    same(git_needs(box), away, "what a .git's own settings name")
    with box.shut("../work-a/along/x.md"):
        same(git_needs(box), {**away, "moves/.git": ("along/x.md", "work-tree-elsewhere")}, "with one file there that stays")
    shutil.rmtree(home)
    # Settings that are not plain keep a .git, and those of anybody's keep every one.
    box.write("work-a/main/.git/objects/x")
    box.write("work-a/main/.git/config", "[include]\n\tpath = more\n")
    same(git_needs(box), {"main/.git": ("main/.git", "unreadable-git")}, "an include in its own settings")
    facts, nowhere = box.mod.Facts(box.listing("org-b")), box.tmp / "nowhere"
    not_plain = {
        "no whole path": fetches("../main"), "a program": fetches("ext::sh"), "a quoted address": fetches(f'"{nowhere}"'),
        "no address": '[remote "o"]\n\tpromisor = true\n', "another word for it": fetches(nowhere) + '[url "x"]\n\tinsteadOf = y\n',
        "an include": '[includeIf "gitdir:x"]\n\tpath = more\n', "a value over two lines": "[alias]\n\tl = log \\\n\tbare = x\n",
        "a line of no section": "bare = true\n", "no setting": "[core]\n\t= x\n"}
    for what, text in {**not_plain, "control": fetches(nowhere), "control: an ordinary one": fetches(nowhere, 'fetch = "+refs"')}.items():
        box.write(f"projects/proj-b/{what}/.git/config", text)
    same([what for what in os.listdir(theirs_) if facts.leans_on(f"projects/proj-b/{what}/.git") is not None],
         [what for what in os.listdir(theirs_) if what.startswith("control")], "settings that are read as plain")
    shutil.rmtree(theirs_)
    box.write("work-a/main/.git/config", "[core]\n")
    box.write("projects/proj-b/x/.git/modules/m/HEAD")
    with box.shut("proj-b/x/.git/modules/m"):
        same(git_needs(box), {"main/.git": ("proj-b/x/.git", "unreadable-git")}, "a submodule's history that is shut")
    same(git_needs(box), {}, "control: the same, open")
    shutil.rmtree(theirs_)
    shutil.rmtree(home)
    # Made with git itself: its own answer, with the first repository out of the way, is the one the tool gives.
    main = home / "main"
    git(box, "init", "-q", str(main))
    git(box, "config", "uploadpack.allowFilter", "true", cwd=main)
    for text in ("first", "second"):
        box.write("work-a/main/plan.md", text)
        git(box, "add", "plan.md", cwd=main)
        git(box, "commit", "-q", "-m", text, cwd=main)
    address = main.as_uri()

    def drawn_on(what, folder, want, look_in=None, ask=("log", "-p")) -> None:
        aside = main.rename(box.tmp / "aside")
        git(box, "--git-dir", str(look_in or folder / ".git"), *ask, fails=bool(want))
        aside.rename(main)
        same(git_needs(box), {"main/.git": want} if want else {}, what)
    for what, how, want in (("a clone without the files' text", ("--filter=blob:none", address), ("proj-b/two/.git", "shared-history")),
                            ("a shallow clone", ("--depth", "1", address), ("proj-b/two/.git", "shared-history")),
                            ("control: a plain clone", (str(main),), None), ("control: one by address", (address,), None)):
        git(box, "clone", "-q", *how, str(theirs_ / "two"))
        text = (theirs_ / "two/.git/config").read_text()
        same(("promisor = true" in text, (theirs_ / "two/.git/shallow").exists()), ("--filter=blob:none" in how, "--depth" in how),
             f"{what}: what git noted")
        drawn_on(what, theirs_ / "two", want, ask=("fetch", "--unshallow") if "--depth" in how else ("log", "-p"))
        shutil.rmtree(theirs_ / "two")
    git(box, "init", "-q", str(theirs_ / "two"))
    git(box, "submodule", "--quiet", "add", "--reference", str(main), address, "lib", cwd=theirs_ / "two")
    git(box, "commit", "-q", "-m", "lib", cwd=theirs_ / "two")
    git(box, "submodule", "--quiet", "deinit", "-f", "lib", cwd=theirs_ / "two")
    expect(not (theirs_ / "two/lib/.git").exists(), "the submodule still has a .git of its own")
    drawn_on("a submodule that is put away", theirs_ / "two", ("proj-b/two/.git", "shared-history"), theirs_ / "two/.git/modules/lib")
    shutil.rmtree(theirs_ / "two")
    # The history of a submodule that belongs to a linked work tree, one that lies elsewhere and has put the submodule away.
    git(box, "init", "-q", str(theirs_ / "two"))
    git(box, "submodule", "--quiet", "add", address, "lib", cwd=theirs_ / "two")
    git(box, "commit", "-q", "-m", "lib", cwd=theirs_ / "two")
    same(git_needs(box), {}, "control: another repository with a submodule")
    git(box, "worktree", "add", "-q", str(box.tmp / "linked"), cwd=theirs_ / "two")
    git(box, "submodule", "--quiet", "update", "--init", "--reference", str(main), "lib", cwd=box.tmp / "linked")
    git(box, "submodule", "--quiet", "deinit", "-f", "lib", cwd=box.tmp / "linked")
    drawn_on("a submodule of a linked work tree", theirs_ / "two", ("proj-b/two/.git", "shared-history"),
             theirs_ / "two/.git/worktrees/linked/modules/lib")
    shutil.rmtree(theirs_ / "two")
    shutil.rmtree(box.tmp / "linked")
    # A history that was cut short by an address typed once, which git notes nowhere. One of org-a's own keeps nothing.
    for repo, want in ((theirs_ / "two", ("proj-b/two/.git", "unreadable-git")), (home / "two", None)):
        git(box, "init", "-q", str(repo))
        git(box, "fetch", "-q", "--depth", "1", address, cwd=repo)
        expect((repo / ".git/shallow").exists() and address not in (repo / ".git/config").read_text(), "git noted the address")
        drawn_on(f"a shallow fetch into {repo.parent.name}", repo, want, ask=("fetch", "--unshallow", address)) if want else same(
            git_needs(box), {}, "control: a shallow fetch into a repository that moves as well")
        shutil.rmtree(repo)
    # A linked work tree on a disk that is not connected now: git keeps its link while it is locked.
    disk, away = box.tmp / "disk", box.tmp / "away"
    git(box, "worktree", "add", "-q", str(disk / "linked"), cwd=main)
    git(box, "worktree", "lock", str(disk / "linked"), cwd=main)
    disk.rename(away)
    git(box, "worktree", "prune", cwd=main)
    same(git_needs(box), {"main/.git": ("main/.git", "unreadable-git")}, "a locked work tree that is not there")
    away.rename(disk)
    git(box, "log", "-p", cwd=disk / "linked")
    aside = main.rename(box.tmp / "aside")
    git(box, "log", "-p", cwd=disk / "linked", fails=True)
    aside.rename(main)
    disk.rename(away)
    git(box, "worktree", "unlock", str(disk / "linked"), cwd=main)
    same(git_needs(box), {}, "control: one that is not there, and not locked")
    git(box, "worktree", "prune", cwd=main)
    shutil.rmtree(away)
    git(box, "worktree", "add", "-q", str(home / "linked"), cwd=main)
    same(git_needs(box), {}, "control: a linked work tree that moves as well")
    git(box, "worktree", "remove", str(home / "linked"), cwd=main)
    git(box, "branch", "-q", "-D", "linked", cwd=main)
    # A repository of org-b's that comes to borrow from it while the files move, which is after the list.
    git(box, "clone", "-q", str(main), str(theirs_ / "two"))
    borrows = theirs_ / "two/.git/objects/info/alternates"
    with box.at_rename((len(box.plan().moves), lambda *_: borrows.write_text(f"{main}/.git/objects\n"))):
        told = box.stops("rest-changed")
    expect("or a .git that stays, is new or gone, or leans on another place" in told, f"one that comes to borrow: {told}")
    same(git_needs(box), {"main/.git": ("proj-b/two/.git", "shared-history")}, "the list after that")
    borrows.unlink()                                     # control: the same tree without it, and git's own look at both afterwards
    _told, folder = box.disposed()
    same(((folder / "work-a/main/.git/HEAD").exists(), main.joinpath(".git").exists()), (True, False), "a .git that nobody needs")
    git(box, "log", "-p", cwd=theirs_ / "two")
    folder.rename(box.root / "_config/.disposal" / folder.name)
    same(box.run("--put-back", folder.name[len("disposed-org-a-"):])[0], 0, "the undo of that disposal")
    git(box, "fsck", "--strict", cwd=main)
    shutil.rmtree(theirs_ / "two")
    git(box, "submodule", "--quiet", "add", address, "lib", cwd=main)
    expect("worktree = " in (main / ".git/modules/lib/config").read_text(), "the submodule's settings name no work tree")
    same(git_needs(box), {}, "control: a repository with a submodule")
    git(box, "commit", "-q", "-m", "lib", cwd=main)
    git(box, "worktree", "add", "-q", str(home / "linked"), cwd=main)
    git(box, "submodule", "--quiet", "update", "--init", "lib", cwd=home / "linked")
    expect((main / ".git/worktrees/linked/modules/lib/HEAD").exists(), "the linked work tree's submodule has no history of its own")
    same(git_needs(box), {}, "control: a linked work tree with that submodule, which moves as well")
    git(box, "config", "core.worktree", str(box.tmp / "elsewhere"), cwd=main)
    same(git_needs(box), {"main/.git": ("../elsewhere", "work-tree-elsewhere")}, "a work tree elsewhere, by git's own command")
    line = [cells[5] for cells in box.listed() if cells[3:4] == ["work-a/main/.git"]]
    same(line, ["git-kept (work-tree-elsewhere) for an entry that is not this organization's"], "its line on the list")


@arm(('        if facts.linked_from_config(seen, way):\n', '        if False:\n'),
     (' or bool(ends & set(way))\n', '\n'),
     ('                    _on_the_way(self.at(link), on_the_way)\n', '                    pass\n'),
     ('for name in folders + names)):\n', 'for name in names)):\n'),
     ('            for here, folders, names in os.walk(config):\n', '            for here, folders, names in [next(os.walk(config))]:\n'),
     ('                    folders[:] = [name for name in folders if name != export().DISPOSAL]\n', '                    pass\n'),
     ('    if rests != plan.rests:\n', '    if rests.keys() != plan.rests.keys():\n'),
     ('self._links[self.rel(link)] = (text, end)', 'self._links[self.rel(link)] = (text, None)'),
     ('self._links[self.rel(link)] = (text, end)', 'self._links[self.rel(link)] = ("", end)'),
     ('    "linked-from-config": ": a link in the projects\' _config folder leads there"}', '    "linked-from-config": ""}'),
     ('"git-kept", "linked-from-config", "says-whose")', '"git-kept", "says-whose")'), moves=True)
def dispose_leaves_what_a_link_in_the_shared_folder_leads_to(box):
    """What a link anywhere in the projects' `_config` leads to stays: a file, each link on the way to it, everything
    below a folder, and a `.git` that it leads into. The list says why, and the listing and the export go on."""
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    for path in ("plan.md", "roll/one.md", "roll/sub/two.md", "behind.md", "free.md", "free-too.md", "repo/tracked.md"):
        box.write(f"work-a/{path}", path)
    box.write("work-a/repo/.git/HEAD", "x")
    config = box.root / "_config"
    links = {box.ws / "work-a/hop": "behind.md", config / "releases/plan": "../../../work-a/plan.md",
             config / "port-b/roll": "../../../work-a/roll", config / "port-b/hop": "../../../work-a/hop",
             config / "releases/git": "../../../work-a/repo/.git/HEAD", config / "direct": "../proj-a/notes/plan-a.md",
             config / "releases/gone": "../../../work-a/gone.md",
             box.root / "proj-b/link": "../../work-a/free-too.md"}
    for place, target in links.items():
        place.parent.mkdir(exist_ok=True)
        os.symlink(target, place)
    stays = {"projects/proj-a/notes/plan-a.md", *(f"work-a/{path}" for path in (
        "plan.md", "roll/one.md", "roll/sub/two.md", "behind.md", "hop", "repo/.git"))}
    rows = {row.path: row for row in box.plan().rows}
    same({path for path, row in rows.items() if row.why == "linked-from-config"}, stays, "what stays for a link")
    moving = {"work-a/free.md", "work-a/free-too.md", "work-a/repo/tracked.md"}
    same({path for path in moving if rows[path].outcome != "moves"}, set(), "control: what no link there leads to")
    line = [cells[5] for cells in box.listed() if cells[3:4] == ["work-a/plan.md"]]
    same(line, ["linked-from-config: a link in the projects' _config folder leads there"], "its line on the list")
    expect(f"linked-from-config={len(stays)}" in box.run()[1], "the preview does not count them")
    taken = {row.path for row in box.listing().files}
    expect("work-a/plan.md" in taken and "work-a/roll/sub/two.md" in taken, "the export does not take a file for a link that leads to it")
    led = {place: os.path.exists(place) for place in links if place.parent.name in ("releases", "port-b", "_config")}
    # A link that gets another target while the files move: its own, that of a link on the way, or one that led nowhere.
    os.symlink("free.md", box.ws / "work-a/moves-too")   # a link that moves, and lies in the gather folder then
    os.symlink("nobody.md", box.ws / "beside")
    box.write("nobody.md")
    os.symlink("../../../beside", config / "releases/beside")
    count = len(box.plan().moves)
    for what, place, target in (("its own target", config / "releases/plan", "../../../work-a/free.md"),
                                ("the target of a link on the way", box.ws / "beside", "work-a/free.md"),
                                ("a link that led nowhere", config / "releases/gone", "../../../work-a/free.md")):
        was, before = os.readlink(place), box.places()

        def turned(*_, place=place, target=target) -> None:
            place.unlink()
            os.symlink(target, place)
        with box.at_rename((count, turned)):
            told = box.stops("rest-changed")
        expect("a link in the projects' _config folder, or a .git that stays, is new or gone, or leans on another place" in told,
               f"{what}: {told}")
        same(os.path.exists(place), True, f"{what}: whether it leads to the file again")
        turned(place=place, target=was)
        now = box.places()
        same({path: now.get(path) for path in before if box.ws / path != place},
             {path: seen for path, seen in before.items() if box.ws / path != place}, f"{what}: the files afterwards")
    _told, folder = box.disposed()
    same({place: os.path.exists(place) for place in led}, led, "where the links in _config lead to afterwards")
    same({path for path in moving if not os.path.lexists(folder / path)}, set(), "what moved")


@arm(('LEFT_OUT = {"symbolic-link": MOVES, "special-file": MOVES,', 'LEFT_OUT = {"symbolic-link": MOVES, "special-file": STAYS,'),
     ('"secret-looking": MOVES, "git-data"', '"secret-looking": STAYS, "git-data"'),
     ('"file-unreadable": STAYS}', '"file-unreadable": MOVES}'),
     ('                "revoke or change this secret: moving the file does not" if', '                "" if'), moves=True)
def dispose_left_out_rows(box):
    everything(box)
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    target = box.put(box.tmp / "outside/target.md", "outside\n")
    os.symlink(target, box.root / "proj-a/notes/out")
    os.symlink(target.parent, box.root / "proj-a/notes/folder")
    for x in "ab":
        box.write(f"projects/proj-{x}/02-shut/shut.md")
    with box.environ():
        key = box.put(Path(box.mod.sweep().default_home(box.ws)) / ".key", b"k" * 32)
    key.chmod(0)                                         # it waits on the list, and stops nothing
    with box.shut("proj-a/02-shut/shut.md", "proj-b/02-shut/shut.md"):
        listed = box.listed()
        same([line for line in listed if "proj-b" in "".join(line)], [], "another organization's file on the list")
        expect(["stays", "open", "file-unreadable", f"state:{key.parent.name}/.key"] in [line[:4] for line in listed],
               "the sweep's key file is not on the list")
        lines = {(line[2], line[3]): line for line in listed if line[1:2] == ["left_out"]}
        same({(reason, line[0]) for (reason, _path), line in lines.items()}, {
            ("symbolic-link", "moves"), ("special-file", "moves"), ("os-metadata", "moves"), ("derived", "moves"),
            ("secret-looking", "moves"), ("git-data", "moves"), ("file-unreadable", "stays")}, "the outcomes")
        same(lines["secret-looking", "projects/proj-a/local.pem"][5], "revoke or change this secret: moving the file does "
             "not", "a secret's advice")
        _told, folder = box.disposed()
    for (reason, path), line in lines.items():
        there, here = os.path.lexists(folder / path), os.path.lexists(box.ws / path)
        same((there, here), (line[0] == "moves", line[0] == "stays"), f"{reason} {path}: in the Trash, in its place")
    same(target.read_text(), "outside\n", "the target of two links")


@arm(('    lines[-1] += [f"{export().ANOTHERS_UNREAD}={unread}"] if unread else []\n', ''),
     ('        rows.append(Row("open", export().ANOTHERS_UNREAD, "", STAYS, f"files={unread}"))\n', '        pass\n'),
     ('groups=GROUPS), _unread(listing)):', 'groups=GROUPS)):'),
     ('reason == export().ANOTHERS_UNREAD or group in', 'group in'), moves=True)
def dispose_counts_the_unread_files_of_another(box):
    """Whose a file is can stand in the file alone. So the sign-off covers how many files in other organizations'
    folders could not be read, and a number that changes asks for a new list. None of them is named."""
    def shut(name) -> Path:
        path = box.write(f"projects/proj-b/{name}.md")
        path.chmod(0)
        return path

    def counted(listed) -> list:
        same([line for line in listed if "proj-b" in "".join(line)], [], "another organization's file on the list")
        return [line for line in listed if line[2:3] == ["another-organization-unread"]]
    before = box.run()[1]
    last = next(line for line in before.splitlines() if line.startswith("OPEN "))
    expect("another-organization-unread" not in before, f"nothing is unread: {before}")
    same(counted(box.listed()), [], "the row when nothing is unread")
    first, second = shut("one"), shut("two")
    expect(f"{last} another-organization-unread=2\n" in box.run()[1], f"the preview's count: {box.run()[1]}")
    same(counted(box.listed()), [["stays", "open", "another-organization-unread", "", "", "files=2"]], "the row on the list")
    digest = box.digest()
    second.chmod(0o600)
    box.refuses("stale-list", "--dispose", digest, typed="org-a\n")
    digest = box.digest()
    with box.at_rename((1, lambda *_: shut("three"))):
        told = box.stops("rest-changed", digest=digest)
    expect("1 files that stay are new" in told, f"one that is new during the run: {told}")
    (box.root / "proj-b/three.md").chmod(0o600)
    box.disposed(digest=digest)
    expect(f"{last} another-organization-unread=1\n" in box.shown, f"what the sign-off shows: {box.shown}")
    expect(first.exists() and second.exists(), "a file of another organization has moved")


@arm(('elif row.reason == "accepted-findings" or row.owner != listing.organization_id:',
      'elif row.reason == "accepted-findings" or row.owner == "unknown":'),
     ('            if not harness()._inside(Path(top), self.ws):\n                return None, linked\n', ''),
     ('        if facts.in_repository(path):\n', '        if False:\n'),
     ('        if row.reason == "task-state":\n', '        if False:\n'),
     ('                linked = linked or os.path.islink(top)\n', ''),
     ('            if entries is None or linked or not entries:\n', '            if not entries:\n'), moves=True)
def dispose_leftovers_by_owner(box):
    own = [box.write(f"projects/{p}") for p in (f"_config/.org-a.md.pre-migration-{RUN}", f"proj-a/.PROJECT.md.rolled-back-{RUN}")]
    own += [box.write("pmo-instance/ambient/org-a/run.json", "{}"), box.write("pmo-instance/ambient/org-a/deep/er.json", "{}")]
    others = [box.write(f"projects/{p}") for p in (f"_config/.SESSION_STATE.md.pre-split-{RUN}", f"_pmo/.gone.md.pre-migration-{RUN}",
                                                   f"proj-b/.PROJECT.md.pre-migration-{RUN}")]
    others += [box.write("pmo-instance/ambient/org-b/run.json", "{}"),
               box.put(box.config / f".operator.toml.pre-migration-{RUN}", "x"),
               box.put(box.memory / f".note.md.pre-migration-{RUN}", "x")]
    # A link with its name in a task's folder: neither it nor what it leads to is taken.
    behind = box.write("elsewhere/kept.json", "{}")
    (box.ws / "pmo-instance/other").mkdir()
    link = box.ws / "pmo-instance/other/org-a"
    os.symlink(behind.parent, link)
    others += [behind, link]
    lines = [line for line in box.listed() if line[1:2] == ["leftovers"]]
    same({line[3] for line in lines if line[0] == "moves"}, {os.path.relpath(p, box.ws) for p in own}, "the copies that move")
    same({line[5] for line in lines if line[0] == "stays"}, {"shared", "unknown", "is-a-link"}, "why the others stay")
    same([line[3] for line in lines if line[5] == "is-a-link"], ["state:other/org-a"], "the link")
    expect(re.search(r"(?m)^COPIES .* stays-link=1$", box.run()[1]), "the preview does not count the link")
    expect(not any("proj-b" in line[3] or "org-b" in line[3] for line in lines), "a copy of org-b is on the list")

    # In the platform repository: never a target. Outside the workspace: never a target.
    module = box.mod
    with patched(module.Facts, "in_repository", lambda _self, path: "ambient" in path):
        same({r.outcome for r in box.plan().rows if "ambient" in r.path}, {"yours"}, "a copy in the platform repository")
    with box.environ():
        inside, h = module.harness()._inside, module.harness()
    with patched(h, "_repository_roots", lambda: (box.ws / "pmo-instance",)):
        same({r.outcome for r in box.plan().rows if "ambient" in r.path}, {"yours"}, "a copy below a repository's top")
    with patched(h, "_inside", lambda p, top: "ambient" not in str(p) and inside(p, top)):
        same({(r.outcome, r.why) for r in box.plan().rows if "ambient" in r.path}, {("stays", "outside-workspace")},
             "a copy outside the workspace")
    # The name in two places, a folder in one and a link in the other.
    second = box.ws / "second/ambient/org-a"
    second.parent.mkdir(parents=True)
    os.symlink(behind.parent, second)
    with patched(module.sweep(), "_state_folders", lambda *_a: {str(box.ws / "pmo-instance"), str(box.ws / "second")}):
        same(sorted((r.outcome, r.path, r.why) for r in box.plan().rows if "ambient/org-a" in r.path), [
            ("moves", "pmo-instance/ambient/org-a/deep/er.json", ""), ("moves", "pmo-instance/ambient/org-a/run.json", ""),
            ("stays", "state:ambient/org-a", "is-a-link")], "a folder in one place, a link in the other")
    second.unlink()
    _told, folder = box.disposed()
    same([p.exists() for p in own + others], [False] * len(own) + [True] * len(others), "what is still in its place")
    expect(all((folder / os.path.relpath(p, box.ws)).exists() for p in own), "an own copy is not in the Trash")


# --------------------------------------------------------------------------- #
# The way to the Trash. The tool's own mover runs here with a program of the arm's own.
# --------------------------------------------------------------------------- #

def planted(box) -> Path:
    """A file of org-a's under a name that is nowhere else, in a workspace with everything."""
    everything(box)
    theirs.with_shared_files(box)
    box.record("org-a", owned=("projects/org-a-home", "work-a"))
    return box.write(f"projects/proj-a/planted-{secrets.token_hex(8)}.md")


def arrives(box, path, digest=None) -> tuple:
    """A whole disposal into `box.trash`, in which the system itself follows the file at `path`, and the tool looks
    into the test folder and into the organization's while they lie in that Trash, and can read all of both:
    (the last message, the folder in that Trash, the names of the folders it looked into)."""
    looks, contents = [], box.mod._contents

    def look(there) -> tuple:
        found, unread = contents(there)
        place = Path(os.fsdecode(fcntl.fcntl(there.handle, 50, bytes(1024)).rstrip(b"\0")))       # F_GETPATH
        if box.ws not in place.parents:
            looks.append((place.name, str(place.parent), unread))
        return found, unread
    with open(path, "rb") as followed, patched(box.mod, "_contents", look):
        told, folder = box.disposed(digest=digest)
        place = fcntl.fcntl(followed.fileno(), 50, bytes(1024)).rstrip(b"\0")
    same(os.fsdecode(place), str(folder / path.relative_to(box.ws)), "where the system says a file of org-a's is")
    run = folder.name[len("disposed-org-a-"):]
    same(looks, [(name, str(box.trash.folder), {}) for name in (f"disposal-check-{run}", folder.name)],
         "what the tool looked into outside the workspace, where that lay, and what it could not read there")
    return told, folder, [name for name, _place, _unread in looks]


def looked_into(looks, trash) -> str:
    """For the log: what was looked into, and whether this account may open its Trash itself. The system can refuse
    that, and a run where it does not says nothing of a computer where it does."""
    try:
        os.close(os.open(trash, os.O_RDONLY | os.O_DIRECTORY))
        may = "yes"
    except OSError as exc:
        may = f"no ({exc.strerror})"
    return f"LOOKED INTO in this account's Trash: {' and '.join(looks) or 'not confirmed'}. May this account open that Trash itself: {may}"


def writes(event, args) -> bool:
    """Whether a watched `open` could change a file. A number is a pipe or a terminal."""
    return event == "open" and not isinstance(args[0], int) and os.fsdecode(args[0]) != os.devnull and bool(
        args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))


REMOVERS = {"remove", "unlink", "rmdir", "removedirs", "rmtree", "rename", "renames", "truncate", "ftruncate", "move", "touch",
            "write_text", "write_bytes", "system", "popen", "posix_spawn", "posix_spawnp", "symlink", "link"}


@arm(('        _journal(root, "disposal-finished", run_id',
      '        os.rmdir(os.path.join(_gathering_place(root), "planted"))\n        _journal(root, "disposal-finished", run_id'),
     ('[self.program(), path]', '[self.program(), "-v", path]'),
     ('env={"HOME": self.home()}', 'env=None'),
     ('IRREVERSIBLE = "Emptying the Trash is irreversible: after that nothing brings these files back."', 'IRREVERSIBLE = ""'),
     ('        rows.append(Row("parts", part.name, part.path, YOURS, note))\n', ''),
     ('            unread = {} if why else _contents(there)[1]\n', ''),
     ('    amiss = _compared(there, moved)[1]                   # once more', '    amiss = Back()                   # once more'), moves=True)
def dispose_uses_trash_only(box):
    path, gathering = planted(box), box.root / "_config/.disposal"
    (gathering / "planted").mkdir(parents=True)
    box.trash = by_program(box)
    shared = [box.ws / "pmo-instance/people-roster.yaml", box.config / "operator.toml"]
    digest, yours, was = box.digest(), [line[1:4] for line in box.listed() if line[0] == "yours"], [p.read_bytes() for p in shared]
    WATCHED.append([])
    try:
        told, folder, _looks = arrives(box, path, digest)
    finally:
        seen = WATCHED.pop()

    # The tool's process removed and replaced nothing, and wrote into the journal alone.
    same([event for event, _args in seen if event.startswith(("os.", "shutil."))], [], "what removes, empties or replaces")
    same({os.fsdecode(args[0]) for event, args in seen if writes(event, args)}, {str(box.root / "_config" / JOURNAL)},
         "what was opened to write")
    # The mover is the one program that was given a file of org-a's, or the folder they were gathered in.
    given = [args[1] for event, args in seen if event == "subprocess.Popen" and any(
        ".disposal" in word or "proj-a" in word for word in map(os.fsdecode, args[1]))]
    same(given, [[str(box.tmp / "bin/stand-in"), str(gathering / name)] for name in box.trash.sent],
         "programs and their arguments")
    same([name[:15] for name in box.trash.sent], ["disposal-check-", "disposed-org-a-"], "what was sent")
    count, last, *env = (box.tmp / "called").read_text(encoding="utf-8").splitlines()
    same((count, last), ("1", str(gathering / folder.name)), "how many arguments the program got, and the last one")
    same({line.split("=")[0] for line in env} - {"PWD", "OLDPWD", "SHLVL", "_", "__CF_USER_TEXT_ENCODING"}, {"HOME"},
         "what it got from its surroundings")

    # What the operator is told, and the two shared files, which only the operator edits.
    irreversible = "Emptying the Trash is irreversible: after that nothing brings these files back."
    same(told[-1], irreversible, "the last line")
    before = box.shown.split(QUESTION)[0]
    expect(irreversible in before and "\nYOURS roster=1 config=1 " in before, f"what is said before the sign-off: {before}")
    same(sorted(yours), [["parts", "people-roster", "roster:roster-a"], ["parts", "trackers", "config:operator.toml#track-a"]],
         "the operator's own lines on the list")
    same([p.read_bytes() for p in shared], was, "the shared files")

    # The tool's own text holds no call that removes, and one that starts a program.
    source = ast.parse(box.mod.TEXT)
    called = [n.func for n in ast.walk(source) if isinstance(n, ast.Call)]
    attributes = {n.attr for n in ast.walk(source) if isinstance(n, ast.Attribute)}
    same(attributes & REMOVERS, set(), "calls that remove or replace")
    same(sorted(ast.unparse(f) for f in called if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and
          (f.value.id in ("shutil", "ctypes", "subprocess") or f.value.id == "os" and re.match("exec|spawn|replace|fork", f.attr))),
         ["ctypes.CDLL", "ctypes.get_errno", "subprocess.run"], "calls that could start or replace something")


@arm(('there = mover.send(path) and mover.confirmed(handle)', 'there = mover.send(path)'),
     ('return os.path.samefile(os.path.dirname(place), os.path.join(self.home(), ".Trash"))',
      'return os.path.basename(os.path.dirname(place)) == b".Trash"'),
     ('        if sys.platform != "darwin" or self.program() is None:\n', '        if self.program() is None:\n'),
     ('sum(row.seen.device != device for row in plan.moves)', '0'),
     ('    if why or any(amiss):\n', '    if any(amiss):\n'),
     ('            unread = {} if why else _contents(there)[1]\n', ''),
     ('        os.mkdir(os.path.join(folder, "empty"), 0o700)\n', ''), moves=True)
def dispose_refuses_without_a_trash(box):
    shipped_mover = box.mod.SystemTrash()
    same(shipped_mover.PROGRAMS, ("/usr/bin/trash", "/opt/homebrew/opt/trash/bin/trash", "/usr/local/opt/trash/bin/trash"),
         "the only programs")
    with box.environ(PATH=str(box.tmp / "bin")):
        same((shipped_mover.home(), shipped_mover.program() in (None, *shipped_mover.PROGRAMS)),
             (pwd.getpwuid(os.getuid()).pw_dir, True), "the home folder and the program, whatever HOME and PATH say")
    moving, elsewhere = '/bin/mv -n "$1" "{trash}/"', '/bin/mv -n "$1" "{other}/"'
    digest, before = box.digest(), box.places()
    with patched(sys, "platform", "linux"):
        same(by_program(box).find(), None, "a Trash on another system")
    none = by_program(box)
    none.PROGRAMS = (str(box.tmp / "nowhere"), str(box.put(box.tmp / "bin/plain", "")), str(box.tmp / "bin"))
    with box.unchanged("a disposal with no program"):
        box.refuses("no-trash", "--dispose", digest, typed="org-a\n", mover=none)
    with patched(box.mod.SystemTrash, "PROGRAMS", none.PROGRAMS):
        expect("\nSTOP no-trash: " in box.run()[1], "the preview does not say it")

    # One file on another disk.
    os.symlink("plan-a.md", box.root / "proj-a/notes/far")
    look = box.mod.look
    with patched(box.mod, "look", lambda p: look(p)._replace(device=-1) if str(p).endswith("/far") else look(p)):
        told = box.refuses("other-volume", "--dispose", digest, typed="org-a\n")
    expect("1 files are on another disk" in told, f"the count: {told}")
    (box.root / "proj-a/notes/far").unlink()

    # The test folder is not confirmed: no file has moved, whatever the program's exit code says.
    for what, act in (("exits 0 and moves nothing", "exit 0"), ("moves it to another folder of that name", elsewhere),
                      ("moves it and fails", moving + "; exit 1"), ("never ends", "exec /bin/sleep 30")):
        box.refuses("trash-untested", "--dispose", digest, typed="org-a\n", mover=by_program(
            box, act, patience=1 if "sleep" in act else 60))
        same((box.places(), box.gathered()), (before, set()), f"the files, with a program that {what}")
    # It arrives, and what lies in it cannot be read there: that is found out now, and not with the files in the Trash.
    shut = StandIn(box)

    def send(path) -> bool:
        StandIn.send(shut, path)
        for inner in (shut.folder / os.path.basename(path)).iterdir():
            inner.chmod(0)
        return True
    shut.send = send
    told = box.refuses("trash-untested", "--dispose", digest, typed="org-a\n", mover=shut)
    for inner in (shut.folder / shut.sent[-1]).iterdir():
        inner.chmod(0o700)
    expect("arrived in the Trash, and could not be read there (Permission denied). Nothing was moved." in told, f"the system's reason: {told}")
    same((box.places(), box.gathered()), (before, set()), "the files, with a Trash that cannot be looked into")
    same("disposal" in (box.root / "_config" / JOURNAL).read_text(encoding="utf-8"), False, "whether a run began")

    # The test folder arrives and the files' own folder does not.
    count = len(box.plan().moves)
    for what, act in (("exits 0 and moves nothing", "exit 0"), ("never ends", "exec /bin/sleep 30")):
        told = box.stops("trash-failed", digest=digest, mover=by_program(
            box, moving, act, patience=10 if "sleep" in act else 60))      # the test folder has to arrive first
        expect(f"Put back: {count}. Still in the gather folder: 0." in told, f"the counts: {told}")
        same((box.places(), box.gathered()), (before, set()), f"the files, with a program that {what} the second time")
    for act in (elsewhere, moving + "; exit 1"):
        mover = by_program(box, moving, act)
        told = box.stops("trash-unconfirmed", digest=digest, mover=mover)
        name = mover.sent[-1]
        expect("the folder left its place and could not be confirmed in the Trash. Look there for " + name in told,
               f"where to look: {told}")
        last = box.journal()[-1]
        same((last["event"], last["class"], name.endswith(last["run_id"])), ("disposal-stopped", "trash-unconfirmed", True),
             "the journal")
        there, = [p for p in (box.tmp / "other/.Trash" / name, box.tmp / "home/.Trash" / name) if p.exists()]
        there.rename(box.root / "_config/.disposal" / name)                    # as the operator does it
        same((box.run("--put-back", last["run_id"])[0], box.places()), (0, before), "the undo")


@arm(moves=True)
def dispose_to_the_real_trash(box):
    """The shipped mover, with nothing in place of its program. Only with --real-trash."""
    expect(ASKED, "this arm runs with --real-trash alone")
    real = box.mod.SystemTrash()
    expect(real.program() and real.find() == os.stat(box.root).st_dev, "no Trash program, or its Trash is on another disk")
    REAL.append(True)

    class Shipped(box.mod.SystemTrash):
        folder, sent = Path(os.path.realpath(real.home())) / ".Trash", []

        def send(self, path):
            self.sent.append(os.path.basename(path))
            return super().send(path)
    box.trash, looks = Shipped(), ()
    try:
        _told, _folder, looks = arrives(box, planted(box))
    finally:
        print(looked_into(looks, box.trash.folder), flush=True)
        print(f"LEFT in this account's Trash: {' and '.join(box.trash.sent) or 'nothing'}", flush=True)


# --------------------------------------------------------------------------- #
# What the others keep, and what the other tools still find.
# --------------------------------------------------------------------------- #

def owners(box) -> dict:
    """{path: what the path resolver says} of every file that lies in its place."""
    resolver = box.mod.resolver()
    with box.environ(), resolver.run_context(root=box.root, workspace_root=box.ws) as context:
        return {path: tuple(resolver.resolve_path(box.ws / path, root=box.root, workspace_root=box.ws,
                                                  context=context)[:3]) for path in box.places()}


def shipped(box, script, *argv) -> tuple:
    """Another shipped tool on the throwaway workspace: (exit code, what it printed)."""
    with box.environ() as env:
        env = dict(env)
    done = subprocess.run([sys.executable, str(HERE.parent / script), *map(str, argv)], capture_output=True, text=True,
                          env=env, stdin=subprocess.DEVNULL)
    return done.returncode, done.stdout + done.stderr


@arm(('        for needed in ([record] if record else []) + facts.portfolio_records(path, page):\n',
      '        for needed in facts.portfolio_records(path, page):\n'),
     ('        for needed in ([record] if record else []) + facts.portfolio_records(path, page):\n',
      '        for needed in ([record] if record else []):\n'),
     ('        if len(parts) > 2 and parts[0] == composer().CONFIG_DIRNAME:\n', '        if False:\n'),
     ('    reowned = facts.reowned(moving)\n', '    reowned = []\n'),
     ('owner(record, self.portfolios) != owner(record, left):', 'owner(record, self.portfolios)[1] is None:'),
     ('key=_turn))', 'key=lambda row: os.fsencode(row.path)))'),
     ('        after = _look_at_the_rest(plan, run_id)\n', '        after = _listing(plan.asked, listing.organization_id)\n'),
     ('and not re.match("roster:|config:[^#]*#", row.path):', 'and row.path is not None:'), moves=True)
def dispose_keeps_owner_of_what_stays(box):
    # What stays, and every record that says whose it is; a second run then has nothing to move.
    with tempfile.TemporaryDirectory(prefix="dispose-org-") as tmp:
        one = Box(tmp, box.mod)
        one.write("projects/proj-a/sub/PROJECT.md", rec(entity_type="Project", project_id="sub", portfolio_id="port-a2"))
        one.write("projects/_config/port-a2/portfolio-record.md", one.portfolio("a2", owner="org-a"))
        one.write("projects/_config/port-a3/portfolio-record.md", one.portfolio("a3", owner="org-a"))
        one.write("projects/_config/port-a3/shut.txt")
        one.project("whole", portfolio_id="port-a")
        one.write("projects/whole/x.md")
        shut = one.write("projects/proj-a/sub/shut.md")
        one.write("projects/proj-a/sub/.git/config", "[core]\n")
        with one.shut("proj-a/sub/shut.md", "_config/port-a3/shut.txt"):
            plan = one.plan()
            same(kept(plan, "says-whose", "git-kept"), {
                "proj-a/sub/PROJECT.md": "proj-a/sub/.git", "proj-a/sub/.git": "proj-a/sub/shut.md",
                "_config/port-a2/portfolio-record.md": "proj-a/sub/PROJECT.md",
                "_config/port-a3/portfolio-record.md": "_config/port-a3/shut.txt"}, "the records that stay, and for what")
            was = owners(one)
            one.disposed()
            now = owners(one)
            same(now, {path: was[path] for path in now}, "whose the staying files are")
            expect(str(shut.relative_to(one.ws)) in now and "projects/whole/x.md" not in now, "what stayed")
            same(one.run("--dispose", "x")[0::2], (0, ""), "a second run")
            same(one.questions, 0, "questions asked by the second run")

    # With one portfolio left active, a project that names none would count as that one's.
    with tempfile.TemporaryDirectory(prefix="dispose-org-") as tmp:
        two = Box(tmp, box.mod)
        two.record("org-c", owned=("projects/org-c-home",))
        two.project("proj-b2", owner_org_id="org-b")
        same(two.plan().stops, (), "a project that is org-b's either way")
        two.project("proj-c", owner_org_id="neutral")
        two.project("proj-d", owner_org_id="org-c")
        with two.unchanged("a disposal that stops"):
            told = two.refuses("open-items", "--dispose", "x")
            expect("portfolio-default=2: 2 projects name no portfolio" in told, f"the two projects: {told}")
            expect("proj-d" not in str(two.listed()), "a project of org-c's is on the list")
        two.write("projects/_config/port-c/portfolio-record.md", two.portfolio("c"))
        same(two.plan().stops, (), "with a third active portfolio")
        shutil.rmtree(two.root / "_config/port-c")
        for name in ("proj-c", "proj-d"):
            two.project(name, portfolio_id="port-b")
        same(two.plan().stops, (), "with both ids written")

    # Killed after the first move, before the first record, and between records.
    for name in ("sub", "sub/deeper"):
        box.project(f"proj-a/{name}", portfolio_id="port-a")
        box.write(f"projects/proj-a/{name}/x.md")
    was, before, digest = owners(box), box.places(), box.digest()
    turns = [os.path.basename(row.path) for row in box.plan().moves]
    record = turns.index("PROJECT.md") + 1
    for at in (2, record, record + 1, record + 2, len(turns)):
        box.killed(at, "--dispose", digest)
        now = owners(box)
        same(now, {path: was[path] for path in now}, f"whose the files in place are, killed at {at} of {len(turns)}")
        run = box.journal()[-1]["run_id"]
        if len(box.gathered()) > 1:                      # and killed once more on the way back
            box.killed(2, "--put-back", run)
            now = owners(box)
            same(now, {path: was[path] for path in now}, f"whose they are on the way back from {at}")
        same((box.run("--put-back", run)[0], box.places()), (0, before), f"the undo of {at}")

    # A file that arrives during the run: in org-a's project it stops it, in org-b's it does not.
    late, stays = box.root / "proj-a/late.md", box.root / "proj-b/late.md"
    with box.at_rename((2, lambda *_: late.write_text("late\n"))):
        told = box.stops("rest-changed", digest=digest)
    expect(": 1 files that stay are new, or would have another owner or none. Write the list again. Put back: "
           f"{len(turns)}. Still in the gather folder: 0." in told, f"the new file: {told}")
    late.unlink()
    same(box.places(), before, "the files after a new one")
    # A roster entry loses its owner with its Person record. That is no change of a file.
    box.write("projects/_pmo/people/ann.md", rec(entity_type="Person", person_id="ann", owner_org_id="org-a"))
    box.write("pmo-instance/people-roster.yaml", 'people:\n  - person_id: ann\n    preferred_name: { value: "Ann Example" }\n')
    box.record("org-a", owned=("projects/org-a-home",),
               extra='protection:\n  - kind: name\n    value: "Ann Example"\n    confidence: high')
    with box.at_rename((2, lambda *_: stays.write_text("late\n"))):
        box.disposed()


def three(box) -> None:
    """A third organization, and what all of them share."""
    box.record("org-c")
    for name in ("SESSION_STATE.md", "CORRECTIONS.md", "SWAP_HANDOFF.md", "PORTFOLIO.md", "releases/plan.md"):
        box.write(f"projects/_config/{name}")


@arm(('        raise _refused(exc.cls, text, exc.lines) from exc', '        raise _refused(exc.cls, text) from exc'),
     ('        raise Ended(exc.code, exc.cls, exc.text) from exc\n', '        raise\n'), moves=True)
def dispose_never_takes_what_is_shared(box):
    """No organization's files move while a record owns the folder all of them share, or a part of it."""
    three(box)
    digest = box.digest()
    for by, path in (("org-a", "projects/_config/org-c.md"), ("org-a", "projects/_config/SESSION_STATE.md"), ("org-a", "projects/_config"),
                     ("org-a", "projects"), ("org-a", "projects/_CONFIG/port-b"), ("org-b", "projects/_config/org-a.md")):
        box.record("org-a", owned=("projects/org-a-home", *((path,) if by == "org-a" else ())))
        box.record("org-b", owned=("projects/org-b-home", *((path,) if by == "org-b" else ())))
        with box.unchanged(f"a command while {by} owns {path}"):
            for more in ((), ("--list-to", box.out / "refused"), ("--dispose", digest)):
                told = box.refuses("owned-path-shared", *more, typed="org-a\n")
                expect("Correct owned_paths in that record." in told, f"what to do is not told: {told}")
                same(f"projects/_config/{by}.md owns:  {path}" in told, bool(more), f"the record and the path in {more[:1]}: {told}")
    same(box.trash.sent, [], "what went to the Trash")
    # Control: an ordinary owned folder, one whose name begins like the shared one's included.
    box.record("org-a", owned=("projects/org-a-home", "work-a", "projects/_config-a"))
    box.record("org-b", owned=("projects/org-b-home",))
    own = [box.write("work-a/x.md"), box.write("projects/_config-a/x.md")]
    shared = {path: was for path, was in box.places().items() if re.match("projects/_config/[^/]*$|projects/_config/releases", path)}
    _told, folder = box.disposed()
    same([(folder / p.relative_to(box.ws)).exists() for p in own], [True, True], "the owned folders' files in the Trash")
    now = box.places()
    same({path: now.get(path) for path in shared}, shared, "what the organizations share")


@arm(('        raise _refused(exc.cls, text, exc.lines) from exc', '        raise _refused(exc.cls, text) from exc'),
     ('        raise Ended(exc.code, exc.cls, exc.text) from exc\n', '        raise\n'))
def dispose_names_its_own_damaged_record(box):
    """A damaged Portfolio record stops every disposal. A run with --list-to names it to the
    organization that owns it, and to no other; the preview names it to nobody."""
    box.record("org-b", state="archived")
    damaged = box.write("projects/_config/port-a/portfolio-record.md", box.portfolio("a", state="zz-state"))
    for oid in ("org-a", "org-b"):
        for more in ((), ("--list-to", box.out / "refused")):
            told = box.refuses("portfolio-record-damaged", *more, oid=oid)
            same((damaged.parent.name in told, "zz-state" in told), (oid == "org-a" and bool(more),) * 2,
                 f"the record is named by {more[:1]} for {oid}: {told}")
            expect("the export's preview names each one" in told, f"what to do is not told: {told}")


@arm(('        if known != plan.known:\n', '        if False:\n'),
     ('        if known != plan.known:\n', '        if [k[0] for k in known] != [k[0] for k in plan.known]:\n'),
     ('        if known != plan.known:\n', '        if [k[1] for k in known] != [k[1] for k in plan.known]:\n'),
     ('        if known != plan.known:\n', '        if [k[:2] for k in known] != [k[:2] for k in plan.known]:\n'),
     ('        known = _known(asked)                            # before the listing, so that no edit falls between the two\n'
      '        listing = _listing(asked, head)\n', '        listing = _listing(asked, head)\n        known = _known(asked)\n'), moves=True)
def dispose_finds_the_same_organizations_after_the_moves(box):
    three(box)
    record, text = box.root / "_config/org-c.md", (box.root / "_config/org-c.md").read_text()

    def stopped(what, *acts, edited=("org-c", "org-c2")) -> None:
        before, digest = box.places(), box.digest()
        with box.at_rename(*acts):
            code, _out, told = box.dispose(digest)
        same((code, told.split(":")[0]), (1, "DISPOSE-STOP class=rest-changed"), f"a disposal, {what}: {told}")
        expect("the organizations the platform finds are not the ones it found before the run" in told, f"{what}: {told}")
        expect("Still in the gather folder: 0." in told and not box.gathered(), f"{what}: {told}")
        now = box.places()
        for path in (f"projects/_config/{name}.md" for name in edited):
            before.pop(path, None), now.pop(path, None)  # the arm's own change of that record
        same(now, before, f"the files after {what}")
        same(box.journal()[-1]["class"], "rest-changed", f"the journal after {what}")

    # Another organization's record among the files that move, with nothing before this look to say so.
    with patched(box.mod.export()._Lister, "owned_and_shared", lambda _self: []):
        box.record("org-a", owned=("projects/org-a-home", "projects/_config/org-c.md"))
        expect("_config/org-c.md" in moved(box.plan()), "the record is not among the files that move")
        stopped("with another organization's record among the files")
        same(record.read_text(), text, "that record")
    box.record("org-a", owned=("projects/org-a-home",))
    # By its file: the same organization, named by another record. By its id: another name in the same file.
    stopped("with another record for an organization", (2, lambda *_: record.rename(record.with_name("org-c2.md"))))
    record.with_name("org-c2.md").rename(record)
    stopped("with another id in a record", (2, lambda *_: record.write_text(text.replace("org-c", "org-d"))))
    record.write_text(text)
    # By what it says: a folder whose files are on their way is another organization's now, or belongs to both. And an
    # edit that says nothing of whose a file is: the tool does not weigh it.
    ours, theirs = (box.record(oid, owned=(f"projects/{oid}-home", *more)) for oid, more in (("org-a", ("work-a",)), ("org-b", ())))
    box.write("work-a/one.md", "one")
    was = ours.read_text(), theirs.read_text()

    def given(both) -> None:
        if not both:
            box.record("org-a", owned=("projects/org-a-home",))
        box.record("org-b", owned=("projects/org-b-home", "work-a"))
    for what, act in (("with a folder given to another organization", lambda *_: given(False)), ("with a folder given to both", lambda *_: given(True)),
                      ("with a line at the end of a record", lambda *_: theirs.write_text(was[1] + "\nA note.\n"))):
        stopped(what, (3, act), edited=("org-a", "org-b"))
        ours.write_text(was[0]), theirs.write_text(was[1])
    # Just after the listing that the run goes by, before the first move, too.
    real, count = box.mod._listing, []

    def listed(*a):
        count.append(real(*a))
        if len(count) == 3:                              # after the one for the digest, and the one before the prompt
            theirs.write_text(was[1] + "\nA note.\n")
        return count[-1]
    with patched(box.mod, "_listing", listed):
        stopped("with an edit just after the listing", edited=("org-a", "org-b"))
    ours.write_text(was[0]), theirs.write_text(was[1])
    with box.at_rename((3, lambda *_: os.utime(theirs))):
        box.disposed()                                   # control: with the records as they were, one saved again unchanged
    same((record.read_text(), ours.read_text(), theirs.read_text()), (text, *was), "the records after a disposal")


RECORD_MOVES = ('why = row.kind if row.kind == "organization-record" else "operator-person"', 'why = "operator-person"')


@arm(RECORD_MOVES,
     ('        why = _sent(top, mover, there.handle)\n',
      '        os.rename(os.path.join(root, "_config/org-a.md"), os.path.join(top, "org-a.md"))\n'
      '        why = _sent(top, mover, there.handle)\n'), moves=True)
def dispose_keeps_organization_count(box):
    """The resolver finds as many organizations as before, and the records themselves stay as they were."""
    def answer() -> tuple:
        code, out = shipped(box, "resolve-run-organization.py", "--root", box.root, "--json")
        return code, json.loads(out)["organization_count"]
    box.record("org-a", owned=("projects/org-a-home",), supersedes="org-old")
    box.record("org-old", state="archived")
    def records() -> dict:
        """Each record's place, kind, time and bytes: one of org-a's two would do for the count."""
        return {path: (was, (box.ws / path).read_bytes()) for path, was in box.places().items()
                if re.fullmatch("projects/_config/org-[a-z]+[.]md", path)}
    before, were = answer(), records()
    same((before[1], sorted(map(os.path.basename, were))), (2, ["org-a.md", "org-b.md", "org-old.md"]), "the organizations before")
    box.disposed()
    same((records(), answer()), (were, before), "the records, and the per-run resolver's answer, after")


@arm(('        if orgs[head][1] != ARCHIVED:\n', '        if orgs[head][1] == "active":\n'), RECORD_MOVES,
     ('        if after.state != ARCHIVED:\n', '        if False:\n'), moves=True)
def dispose_requires_archived_and_keeps_record(box):
    h, place = box.mod.harness(), ("--root", box.root, "--workspace-root", box.ws)
    protected = {"owned": ("projects/org-a-home",),
                 "extra": 'protection:\n  - kind: name\n    value: "Ann Example"\n    confidence: high'}
    box.write("projects/_pmo/people/ann.md", rec(entity_type="Person", person_id="ann", owner_org_id="org-a"))
    box.write("pmo-instance/people-roster.yaml", 'people:\n  - person_id: ann\n    preferred_name: { value: "Ann Example" }\n')
    box.record("org-a", state="active", **protected)
    box.record("org-b", owned=("projects/org-b-home",), extra=theirs.PROTECTION.format("B"))
    for state, act in (("active", ("--close-organization", "org-a", "--end-date", "2026-06-30")),
                       ("closed", ("--archive-organization", "org-a"))):
        for more in ((), ("--list-to", box.out / "refused"), ("--dispose", "x")):
            told = box.refuses("not-archived", *more, typed="org-a\n")
            expect(f"this organization is {state}. Only an archived" in told, f"the state is not told: {told}")
        theirs.harnessed(box, *act)

    def block() -> list:
        """What the generated protection list holds for org-a."""
        code, out = shipped(box, "../generate-protection-needles.py", "--workspace-root", box.ws, "--apply")
        same(code, 0, f"the generator: {out}")
        text = (box.ws / "pmo-instance/localized-context-needles.txt").read_text(encoding="utf-8")
        found, own = [], False
        for line in text.splitlines():
            own = "organization=org-a " in line if line.startswith("# protection:") else own
            found += [line] if own else []
        return found
    same(shipped(box, "build-handoff-index.py", *place, "--apply")[0], 0, "the handoff index is made")
    index = shipped(box, "build-handoff-index.py", *place, "--check")
    record, needles = box.root / "_config/org-a.md", block()
    same((index[0], needles[1:]), (0, ["Ann Example"]), "the index and the protection before")
    # A record that says another state once files move: every file goes back.
    archived, before, last = record.read_bytes(), box.places(), len(box.plan().moves)
    for state, number in (("active", 1), ("closed", last)):
        with box.at_rename((number, lambda *_, state=state: box.record("org-a", state=state, **protected))):
            told = box.stops("rest-changed", digest=box.digest())
        expect(f"the organization is {state} now" in told and f"Put back: {last}." in told, f"{state} at rename {number}: {told}")
        record.write_bytes(archived)
        same({path for path, was in box.places().items() if before.get(path) != was}, {"projects/_config/org-a.md"}, "the files after it")
    was = record.read_bytes(), look_at(record)
    _told, folder = box.disposed()
    same((record.read_bytes(), look_at(record)), was, "the Organization record")
    expect((folder / "projects/_pmo/people/ann.md").exists(), "the Person record is not in the Trash")
    same(shipped(box, "build-handoff-index.py", *place, "--check"), index, "the handoff index after")
    same(block(), needles, "org-a's part of the generated protection list after")
    # The harness still takes an edit of the archived record's protection.
    view, rel = h._View(box.root), "_config/org-a.md"
    view.consult(rel)
    change = h.Change(rel, "set", "protection", ("- kind: name", "  value: Example Client", "  confidence: high"), "org-field", "t")
    same(h.admit(h.Plan(box.root, h.PRODUCER, (h.Act("t", (change,)),), (), view.consulted_tuple())).stops, (),
         "an edit of the archived record's protection")


def look_at(path) -> tuple:
    info = os.lstat(path)
    return info.st_mode, info.st_ino, info.st_size, info.st_mtime_ns


@arm(('rows, operators = [], facts.operators()', 'rows, operators = [], set()'),
     ('for rel, _state, _target in self.orgs.values()} - {""}',
      'for rel, _state, _target in self.orgs.values() if "org-a" in rel} - {""}'), moves=True)
def dispose_keeps_the_operator_person(box):
    def person(pid, oid) -> str:
        path = f"projects/_pmo/people/{pid}.md"
        box.write(path, rec(entity_type="Person", person_id=pid, full_name=f"Person {pid}", primary_role="operator",
                            owner_org_id=oid))
        return path
    stay = {person(pid, "org-a") for pid in ("operator-a", "helper", "elder")}     # each is named by one record
    goes = person("ann", "org-a")
    person("operator-b", "org-b")
    box.record("org-a", owned=("projects/org-a-home",), supersedes="org-old",
               extra='protection:\n  - kind: name\n    value: "Person ann"\n    confidence: high')
    box.record("org-old", state="archived", person="elder")
    box.record("org-b", owned=("projects/org-b-home",), person="helper")
    spec = box.tmp / "spec.json"

    def adopted() -> list:
        """What the add tool says of each organization, by its id alone. Its digest covers the
        records' text, so that line changes with any file."""
        said = []
        for oid in ("org-a", "org-b"):
            box.put(spec, json.dumps({"spec_version": 1, "organizations": [{"organization_id": oid}]}))
            code, text = shipped(box, "add-organization.py", "--root", box.root, "--spec", spec)
            said.append((code, re.sub(r"(?m)^plan digest: .*\n", "", text)))
        return said
    rows = {row.path: (row.outcome, row.why) for row in box.plan().rows if row.reason == "person"}
    same(rows, {**{path: ("stays", "operator-person") for path in stay}, goes: ("moves", "")}, "the people")
    was = adopted()
    box.disposed()
    same({path: (box.ws / path).exists() for path in stay | {goes}}, {**dict.fromkeys(stay, True), goes: False}, "after it")
    now = adopted()
    same(now, was, "what the add tool says of both organizations")
    expect(now[0][0] in (0, 1) and "V-ORG-05" not in str(now), f"an operator Person is missed: {now}")


@arm(('        if os.path.lexists(harness()._lock_path(Path(plan.listing.root))):\n', '        if False:\n'),
     ('        raise Ended(exc.code, exc.cls, exc.text) from exc\n', '        raise\n'),
     ('    harness()._append(Path(root), event, run_id, "dispose-organization", **fields)\n',
      '    harness()._append(Path(root), "intent", run_id, "dispose-organization", **fields)\n'), moves=True)
def dispose_respects_the_harness(box):
    h, lock = box.mod.harness(), box.root / "_config/.migration-harness.lock"
    system, project = "_pmo/systems/system-a.md", "proj-b/PROJECT.md"
    # A record of org-a's was moved to org-b, then the harness closed and archived org-a.
    box.record("org-a", state="active", owned=("projects/org-a-home",), extra=theirs.PROTECTION.format("A"))
    box.record("org-c", owned=("projects/org-c-home",))
    box.write("projects/_config/port-c/portfolio-record.md", box.portfolio("c"))
    box.write(f"projects/{system}", rec(entity_type="System", system_id="system-a", owner_org_id="org-a"))
    for act in (("--move-record", "org-b", system), ("--close-organization", "org-a", "--end-date", "2026-06-30"),
                ("--archive-organization", "org-a")):
        theirs.harnessed(box, *act)
    copies = [p for p in box.places() if ".pre-migration-" in p]
    expect(len([p for p in copies if "system-a" in p]) >= 1 and len(copies) >= 3, f"the harness's copies: {copies}")

    # A move between org-b and org-c is half done: org-a's disposal waits for it all the same.
    act = ("--move-record", "org-c", project, "--portfolio", "port-c")
    shown = theirs.harness_run(box, *act)[1]

    def stop(_root):
        raise OSError("planted")
    h._FAULT["between_acts"] = stop
    try:
        with box.environ(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = h.main(["--root", str(box.root), "--workspace-root", str(box.ws), *act, "--apply", "--plan",
                           re.findall("plan digest: ([0-9a-f]{64})", shown)[-1]])
    finally:
        h._FAULT["between_acts"] = None
    same(code, 1, "the move that stops")
    for more in ((), ("--list-to", box.out / "refused"), ("--dispose", "x")):
        with box.unchanged(f"a command while a move is half done {more[:1]}"):
            told = box.refuses("move-open", *more, typed="org-a\n")
        same((project in told, "finish it:" in told), (bool(more),) * 2, f"the harness's own lines, {more[:1]}")
    theirs.harnessed(box, *act[:3])

    # A harness run that begins between two moves.
    before, digest = box.places(), box.digest()
    with box.at_rename((3, lambda *_: lock.write_text(""))):
        told = box.stops("harness-running", digest=digest)
    expect("Put back: 3. Still in the gather folder: 0." in told, "the counts")
    lock.unlink()
    same(box.places(), before, "the files after it")

    # The harness's own checks, before and after a disposal.
    lines = [json.loads(line) for line in (box.root / "_config" / JOURNAL).read_text(encoding="utf-8").splitlines()]
    runs = list(dict.fromkeys(line["run_id"] for line in lines if line["event"] == "intent"))

    def answers() -> tuple:
        """(interrupted runs, the open move, what a check of two earlier runs says of files that
        are still there, the files it names or counts as gone since)."""
        said = [shipped(box, "migration-harness.py", "--root", box.root, "--verify", run)[1].splitlines()
                for run in (runs[0], runs[-1])]
        gone = [set(re.findall("(?m)^V2: (.*) removed outside the plan$", "\n".join(lines))) for lines in said]
        return (h._interrupted(box.root), h.open_move(box.root), [
            [line for line in lines if line.startswith("V") and not line.endswith(" removed outside the plan")] for lines in said]), gone
    was, moving = answers(), {p for p in moved(box.plan()) if p.endswith(".md") and "/." not in p}
    same((was[0][:2], was[0][2][1], was[1]), (([], None), [], [set(), set()]), "the harness's checks before")
    expect(was[0][2][0], "the check of the first run has nothing to say")
    told, folder = box.disposed(digest=digest)
    now = answers()
    # The records that said whose the files were are gone with them. Only a place in org-a's home
    # still says it, and what is an archived organization's the check counts.
    placed = {p for p in moving if p.startswith("org-a-home/")}
    expect(placed and placed != moving, f"files in the home and beside it: {moving}")
    gone = moving - placed | {f"{len(placed)} file(s) of organization org-a [archived]"}
    same(now, (was[0], [gone, gone]), "the harness's checks after")
    same([os.path.lexists(box.ws / p) for p in copies], ["system-a" in p for p in copies], "the copies that stay")
    theirs.harnessed(box, "--move-record", "org-b", project, "--portfolio", "port-b")
    lock.write_text("")
    box.refuses("harness-running", "--put-back", folder.name[len("disposed-org-a-"):])


# --------------------------------------------------------------------------- #
# Runner.
# --------------------------------------------------------------------------- #

def attempt(fn, module):
    """None when the arm passed, the Failed it raised, or another exception. The path library is
    asked each question once in an arm, and all of them again at its end: no arm moves the places
    that it names. A command in a process of its own asks for itself."""
    with tempfile.TemporaryDirectory(prefix="dispose-org-") as tmp:
        try:
            box = Box(tmp, module)
            box.steady()
            fn(box)
            box.still_steady()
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
    if set(wanted) - set(ARMS) or set(options) - {"--times", "--reds", "--real-trash"}:
        print("usage: test_dispose_organization.py [arm ...] [--times] [--reds] [--real-trash]", file=sys.stderr)
        return 2
    # A shell can start this in the background with Ctrl-C ignored, and every process below inherits
    # that: an arm that sends itself the signal would then see nothing, and miss the fault it plants.
    signal.signal(signal.SIGINT, signal.default_int_handler)
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, signal.SIG_DFL)
    SHIPPED.append(tool())
    if "--real-trash" in options:
        if SHIPPED[0].export()._who_asks() == "agent-session":
            print("--real-trash is for the hosted runner, or for the operator outside any agent session", file=sys.stderr)
            return 2
        ASKED.append(True)
    if "--reds" in options:
        TOLD.append(True)
    wanted, failed = [ident for ident in ARMS if not wanted or ident in wanted], 0
    left = {ident: "needs --real-trash" for ident in wanted if ident == "dispose_to_the_real_trash" and not ASKED}
    if sys.platform != "darwin":
        left.update((ident, "needs macOS") for ident in wanted if ident in MOVING)
    wanted = [ident for ident in wanted if ident not in left]
    with tempfile.TemporaryDirectory(prefix="dispose-alarm-") as noted:
        os.environ[ALARM] = noted
        if not guard_holds():
            print("FAIL the guard: a Trash program could be started from this suite. Nothing else was run.")
            return 1
        for load in (SHIPPED[0].resolver, SHIPPED[0].harness, SHIPPED[0].protection):
            load()                                       # once, before the arms' processes start
        # The arms share nothing, so each has a process of its own, one for each processor at a time.
        with multiprocessing.get_context("fork").Pool(max(1, min(len(wanted), os.cpu_count() or 1)), maxtasksperchild=1) as pool:
            for ident, (wrong, faults, took) in zip(wanted, pool.imap(judge, wanted, chunksize=1)):
                took = f"  ({took:.1f} s)" if "--times" in options else ""
                failed += bool(wrong)
                print(f"FAIL {ident}{took}: " + " | ".join(wrong) if wrong else
                      f"PASS {ident}{took}  [{faults} faults caught]", flush=True)
        alarms = len(os.listdir(noted))
    for ident, why in left.items():
        print(f"{ident}: not run, {why}")
    print(f"Total: {len(wanted)}  PASS: {len(wanted) - failed}  FAIL: {failed}  Not run: {len(left)}  "
          f"Trash programs asked for: {alarms}")
    return 1 if failed or alarms or not wanted else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
