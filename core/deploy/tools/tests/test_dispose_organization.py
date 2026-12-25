#!/usr/bin/env python3
"""test_dispose_organization.py: the organization disposal tool, on throwaway workspaces.

Every arm builds its own workspace in a temporary folder, with its own home folder and config
folders, two synthetic organizations (`org-a`, archived, and `org-b`) and every project keyed to
a portfolio. No arm reaches a real projects folder, home folder, roster or config.

NOTHING HERE REACHES THE REAL TRASH. From the moment this file is loaded, in every process that
loads it, a Trash program cannot be started: the attempt is refused, and it fails the whole run.

An arm names the faults it has to catch. After it passed on the shipped tool it runs again on a
copy of the tool's source held in memory, with one fault planted at a time, and each of those
runs has to give a wrong answer. The shipped file is never written.

    python3 core/deploy/tools/tests/test_dispose_organization.py [arm ...] [--times] [--reds]

`--reds` prints what each planted fault made the arm say.
"""
import contextlib
import importlib.util
import multiprocessing
import os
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
    module.PLANTED = fault
    return module


# --------------------------------------------------------------------------- #
# The throwaway workspace: the export suite's, with org-a archived.
# --------------------------------------------------------------------------- #

class Box(theirs.Box):
    def __init__(self, tmp, module):
        super().__init__(tmp, module)
        self.record("org-a", owned=("projects/org-a-home",))
        # A real archived organization has been through the harness, so its journal is there.
        self.write("projects/_config/.migration-harness-journal.jsonl", '{"event": "x", "run_id": "y"}\n')

    def record(self, oid, **kw) -> Path:
        kw.setdefault("state", "archived" if oid == "org-a" else "active")
        return self.write(f"projects/_config/{oid}.md", org(oid, **kw))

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

    def stopped(self, call):
        """The Ended of a call that has to end early."""
        try:
            call()
        except self.mod.Ended as exc:
            return exc
        raise Failed("it went on")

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
        before = self.state()
        yield
        after = self.state()
        same(sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p)), [], f"changed by {what}")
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
     ('        _outside_the_repository(args.root, args.workspace_root)\n', ''))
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
    for kw in ({"agent": True}, {"terminal": False}, {}):
        code, out, err = box.run(**kw)
        same((code, err), (0, ""), "a preview")
        clean(out, "a preview")
        words = [line.split()[0] for line in out.splitlines()]
        same(words[:6] + words[-1:], ["DISPOSE", "MOVE", "COPIES", "STAY", "YOURS", "OPEN", "NEXT"], "the preview's lines")
        expect("STOP open-items portfolio-default=1:" in out, "the project whose owner would change is not counted")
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
    with patched(box.mod, "read", lambda *_a, **_kw: {}[str(box.root)]):
        try:
            box.run(agent=True)
        except KeyError as exc:
            raise Failed("an unforeseen error is not caught") from exc
        except RuntimeError as exc:                      # what run() makes of class=internal
            same(str(exc), "the tool ended with class=internal", "an unforeseen error")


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
