#!/usr/bin/env python3
"""test_sweep_organization_crossings.py: runs the at-rest organization sweep on sandboxes.

Every arm builds its own two-organization workspace in a temp folder outside the checkout and
passes its own --root, --workspace-root and --baseline-dir. HOME and the XDG homes point into the
sandbox, and the caller's PMO_*, CLAUDE* and GIT_* variables are removed, so no arm reads or
writes the live install. Values and organization ids are synthetic.

Each arm goes RED without the behaviour its docstring names. Every command-line run is also a
redaction arm: sweep() fails the arm when any row or notice holds an organization id, an entry or
the path or name of a sandbox file. No graded arm reads a clock: the deadline arms use a budget
of zero. An arm that needs a terminal opens a pseudo-terminal, and each reveal arm sets or
removes the agent-session marker itself.

Prints `PASS <id>` or `FAIL <id>: <diagnostic>` for each arm, then `Total: N  PASS: N  FAIL: N`,
and exits 1 on any failure. Stdlib only; Python 3.9 floor. An argument picks arms by id:

    python3 core/deploy/tools/tests/test_sweep_organization_crossings.py
    python3 core/deploy/tools/tests/test_sweep_organization_crossings.py S-3 S-4t-agent
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
REPO = TOOLS_DIR.parents[2]
SWEEP = TOOLS_DIR / "sweep-organization-crossings.py"
RESOLVER = TOOLS_DIR / "resolve-path-organization.py"
FRAMEWORK = REPO / "core" / "standards" / "agent-handoff-framework.md"
A_HIGH, B_HIGH, A_FUZZY, B_FUZZY, SHARED = (
    "Sample Vendor", "Example Client", "Samplish", "Examplish", "Common Tool")
ENTRIES = [("org-a", "high", A_HIGH), ("org-a", "fuzzy", A_FUZZY), ("org-b", "high", B_HIGH),
           ("org-b", "fuzzy", B_FUZZY), ("org-a", "high", SHARED), ("org-b", "high", SHARED)]
ORG_IDS = ("org-a", "org-b", "org-c")
# A command-line run with a change made to the loaded module first: python -c DRIVEN <sweep>
# <change> <arguments>. For what only a real process shows, such as a traceback.
DRIVEN = """import importlib.util, sys
spec = importlib.util.spec_from_file_location("_sweep_driven", sys.argv.pop(1))
mod = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
exec(sys.argv.pop(1))
sys.exit(mod.main())"""

ARMS = []


def arm(ident):
    def keep(fn):
        ARMS.append((ident, fn))
        return fn
    return keep


class Failed(AssertionError):
    pass


def expect(cond, message) -> None:
    if not cond:
        raise Failed(message)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------------- #
# The sandbox.
# --------------------------------------------------------------------------- #

def rec(**kv) -> str:
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in kv.items()) + "---\n# record\n"


def org(oid, state="active", owned=(), supersedes=None) -> str:
    lines = ["---", "entity_type: Organization", f"organization_id: {oid}",
             f"lifecycle_state: {state}", f'organization_name: "Organization {oid[-1].upper()}"']
    if supersedes:
        lines.append(f"supersedes: {supersedes}")
    if owned:
        lines += ["owned_paths:"] + [f'  - "{p}"' for p in owned]
    return "\n".join(lines + ["---", "# record", ""])


class Box:
    """Two active organizations, each with a portfolio, a project and a clean note."""

    def __init__(self, tmp, entries=ENTRIES, orgs=("org-a", "org-b")):
        self.tmp = tmp
        self.ws = tmp / "ws"
        self.root = self.ws / "projects"
        self.home = tmp / "baseline"
        for folder in (self.root, self.home, tmp / "home"):
            folder.mkdir(parents=True)
        for oid in orgs:
            x = oid[-1]
            self.write(f"projects/_config/{oid}.md", org(oid))
            self.write(f"projects/_config/port-{x}/portfolio-record.md",
                       rec(entity_type="Portfolio", portfolio_id=f"port-{x}",
                           lifecycle_state="active", owner_org_id=oid))
            self.write(f"projects/proj-{x}/PROJECT.md",
                       rec(entity_type="Project", project_id=f"proj-{x}", portfolio_id=f"port-{x}"))
            self.write(f"projects/proj-{x}/notes/clean-note-{x}.md", "nothing to see\n")
        if entries is not None:
            self.list(entries)

    def write(self, rel, text) -> Path:
        path = self.ws / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def list(self, entries) -> None:
        with self.environ():
            home = load("_sweep_test_resolver", RESOLVER)._leak_risk_paths(self.ws)["needles"][-1]
        home.parent.mkdir(parents=True, exist_ok=True)
        home.write_text("".join(f"# protection: organization={o} confidence={c}\n{v}\n"
                                for o, c, v in entries), encoding="utf-8")
        self.needles = home

    def env(self, **extra) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("PMO_", "CLAUDE", "GIT_", "XDG_"))}
        env.update(HOME=str(self.tmp / "home"), XDG_STATE_HOME=str(self.tmp / "home/state"),
                   XDG_DATA_HOME=str(self.tmp / "home/data"), GIT_CONFIG_GLOBAL="/dev/null",
                   GIT_CONFIG_NOSYSTEM="1", **extra)
        return env

    @contextlib.contextmanager
    def environ(self, **extra):
        keep = dict(os.environ)
        os.environ.clear()
        os.environ.update(self.env(**extra))
        try:
            yield
        finally:
            os.environ.clear()
            os.environ.update(keep)

    # -- command-line runs ------------------------------------------------- #

    def argv(self, *args, home=True) -> list:
        cmd = [sys.executable, str(SWEEP), "--root", str(self.root), "--workspace-root", str(self.ws)]
        return cmd + (["--baseline-dir", str(self.home)] if home else []) + [str(a) for a in args]

    def sweep(self, *args, home=True, change="", **extra):
        cmd = self.argv(*args, home=home)
        if change:
            cmd[1:2] = ["-c", DRIVEN, str(SWEEP), change]
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              env=self.env(**extra), stdin=subprocess.DEVNULL, timeout=300)
        self.redacted(proc.stdout + proc.stderr)
        return Report(proc.returncode, proc.stdout, proc.stderr)

    def terminal(self, *args, home=True, **extra):
        """One run with a pseudo-terminal on stdin and stdout: (exit code, stdout, stderr)."""
        master, slave = pty.openpty()
        out = []
        try:
            proc = subprocess.Popen(self.argv(*args, home=home), stdin=slave, stdout=slave,
                                    stderr=subprocess.PIPE, env=self.env(**extra))
            errors = []
            reader = threading.Thread(target=lambda: errors.append(proc.stderr.read()))
            reader.start()
            while True:                                # the slave stays open until all is read
                ready = select.select([master], [], [], 0.1)[0]
                if ready:
                    out.append(os.read(master, 65536))
                elif proc.poll() is not None:
                    break
            reader.join()
            proc.stderr.close()
        finally:
            os.close(slave)
            os.close(master)
        return (proc.returncode, b"".join(out).decode("utf-8", "replace").replace("\r\n", "\n"),
                b"".join(errors).decode("utf-8", "replace"))

    def secrets(self) -> list:
        """What no row, notice, journal line or baseline may hold."""
        found = set(ORG_IDS) | {v for _o, _c, v in ENTRIES}
        for path in self.ws.rglob("*"):
            if ".git" not in path.parts and (path.is_file() or path.is_symlink()):
                found |= {path.relative_to(self.ws).as_posix(), path.name}
        return sorted(found)

    def redacted(self, text) -> None:
        low = text.lower()
        leaks = [s for s in self.secrets() if s.lower() in low]
        expect(not leaks, f"output holds {leaks}")

    # -- the operator's acts ----------------------------------------------- #

    def accept(self, *ids) -> None:
        flags = ("--accept",) + ids if ids else ("--accept-current",)
        rc, out, err = self.terminal(*flags)
        expect(rc == 0 and "accepted" in out, f"accept: exit {rc}, {out!r} {err!r}")

    def journal(self) -> list:
        path = self.home / "access.log"
        return path.read_text().splitlines() if path.exists() else []

    def baseline(self) -> dict:
        return {p.name: p.read_text() for p in sorted(self.home.glob("*.baseline"))}


class Report:
    """A run's rows. rows(cls) gives each row's fields; `k=v` fields are also in a dict."""

    def __init__(self, rc, out, err=""):
        self.rc, self.out, self.err = rc, out, err

    def rows(self, cls) -> list:
        return [line.split("\t")[1:] for line in self.out.splitlines()
                if line.split("\t")[0] == cls]

    def named(self, cls, **want) -> list:
        out = []
        for fields in self.rows(cls):
            d = dict(f.split("=", 1) for f in fields if "=" in f)
            d["id"] = next((f for f in fields if re.match(r"f-[0-9a-f]{16}$", f)), fields[0])
            d["partition"] = fields[0]
            if all(d.get(k.replace("_", "-")) == str(v) for k, v in want.items()):
                out.append(d)
        return out

    def denom(self, field) -> int:
        return int(self.named("DENOM")[0][field])

    def has(self, *fields) -> bool:
        return "\t".join(fields) in self.out.splitlines()

    def says(self, rc, message="") -> "Report":
        expect(self.rc == rc, f"{message} exit {self.rc}, want {rc}: {self.out!r} {self.err!r}")
        return self


# --------------------------------------------------------------------------- #
# In-process runs, for the arms that count calls or plant a fault.
# --------------------------------------------------------------------------- #

@contextlib.contextmanager
def module(box, **extra):
    """The sweep as a module, in the sandbox's environment, its spokes run in this process."""
    with box.environ(**extra):
        mod = load("_sweep_under_test", SWEEP)
        lock = threading.Lock()
        mod.spokes = []

        def spawn(argv, payload, timeout):
            with lock:
                mod.current = argv
                mod.spokes.append(argv)
                try:
                    code, rows = mod.run_spoke(mod._arguments(argv), payload)
                except mod.SweepError as exc:
                    return exc.code, b""
                finally:
                    mod.current = None
                return code, "\n".join(rows).encode()

        mod.current, mod.real_spawn, mod.spawn = None, mod.spawn, spawn
        yield mod


def inside(box, mod, **kw) -> Report:
    code, rows = mod.report(box.root, box.ws, home=mod.Home(box.home), **kw)
    return Report(code, "\n".join(rows) + "\n")


@contextlib.contextmanager
def patched(owner, name, value):
    keep = getattr(owner, name)
    setattr(owner, name, value)
    try:
        yield keep
    finally:
        setattr(owner, name, keep)


# --------------------------------------------------------------------------- #
# One core, the control, a clean run, a planted crossing.
# --------------------------------------------------------------------------- #

@arm("S-0")
def one_core(box):
    """The sweep names no list, no list accessor and no block header. Control: the scan core and
    the path resolver do."""
    source = SWEEP.read_text(encoding="utf-8")
    words = (box.needles.name, "pmo_localized_needles", "# protection:")
    expect(not [w for w in words if w in source], "the sweep reads the list itself")
    others = (TOOLS_DIR / "org-scan.py").read_text() + RESOLVER.read_text()
    expect("# protection:" in others and "pmo_localized_needles" in others, "control: no such words")


@arm("S-1")
def self_test(box):
    """--self-test passes and says its control passed; a matcher that finds nothing fails it."""
    proc = subprocess.run([sys.executable, str(SWEEP), "--self-test"], capture_output=True,
                          text=True, env=box.env())
    expect(proc.returncode == 0 and "CONTROL\tPASS\t-" in proc.stdout,
           f"exit {proc.returncode}: {proc.stdout!r}")
    with module(box) as mod, patched(mod.core(), "match_lines", lambda *a: []):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = mod.self_test()
    expect(code != 0 and "CONTROL\tFAIL\tsensitivity" in out.getvalue(),
           "a dead matcher passes the self-test")


@arm("S-2")
def clean_run(box):
    """Two organizations, no crossing: exit 0, a file count above zero for each, and the counts
    add up."""
    r = box.sweep().says(0)
    active = r.named("PARTITION", kind="active")
    expect(len(active) == 2 and all(int(p["files"]) > 0 and p["new"] == "0" and
                                    p["state"] == "EVALUATED" for p in active), f"{active}")
    d = r.named("DENOM")[0]
    placed = sum(int(d[k]) for k in ("active", "closed", "neutral", "unplaceable", "leak-risk",
                                     "symlink", "vanished"))
    expect(int(d["walked"]) == placed == sum(1 for p in box.root.rglob("*") if p.is_file()),
           f"walked {d}")
    expect(r.has("CONTROL", "PASS", "-") and r.named("SCOPE", state="EVALUATED", organizations=2),
           "no control or scope row")


def shell_write(box):
    note = box.root / "proj-a/notes/shell-note.md"
    subprocess.run(["/bin/sh", "-c", 'printf "%s\\n" "met with Example Client" > "$1"', "_",
                    str(note)], check=True)
    return note


@arm("S-3")
def shell_written_crossing(box):
    """A crossing a shell wrote is found: one finding, in the owner's partition."""
    shell_write(box)
    r = box.sweep().says(1)
    found = r.named("FINDING", kind="crossing", confidence="high")
    expect(len(found) == 1 and len(r.rows("FINDING")) == 1, f"{r.rows('FINDING')}")
    home = r.named("PARTITION", new=1)
    expect(len(home) == 1 and home[0]["kind"] == "active"
           and home[0]["partition"] == found[0]["partition"], f"{home}")


@arm("S-3m")
def shell_written_crossing_mutation(box):
    """S-3's finding depends on the per-organization scan: with the matcher stubbed the run finds
    nothing, and its own control says so. Control: unstubbed, the same call finds it."""
    shell_write(box)
    with module(box) as mod:
        expect(len(inside(box, mod).says(1).rows("FINDING")) == 1, "control: nothing found")
        with patched(mod.core(), "match_lines", lambda *a: []):
            r = inside(box, mod)
    expect(not r.rows("FINDING") and r.rc == 4 and r.has("CONTROL", "FAIL", "sensitivity")
           and r.has("NOT-EVALUATED", "control", "-"), f"exit {r.rc}: {r.out!r}")


# --------------------------------------------------------------------------- #
# The baseline.
# --------------------------------------------------------------------------- #

@arm("S-4")
def baseline(box):
    """An accepted finding is not reported again, at another line of its file either. A second
    crossing is; so is the first once its line is edited."""
    note = box.write("projects/proj-a/notes/old.md", "met with Example Client\n")
    first = box.sweep().says(1).named("FINDING")[0]["id"]
    box.accept(first)
    r = box.sweep().says(0)
    expect(r.denom("baselined") == 1 and r.denom("new") == 0, f"{r.rows('DENOM')}")
    note.write_text("a line above\nmet with   Example Client\ncall Example Client back\n")
    r = box.sweep().says(1)
    expect(r.denom("baselined") == 1 and r.denom("new") == 1, f"second crossing: {r.rows('DENOM')}")
    note.write_text("met with Example Client twice\n")
    r = box.sweep().says(1)
    expect(r.denom("new") == 1 and r.denom("baseline-stale") == 1, f"edited: {r.rows('DENOM')}")


@arm("S-5b")
def baseline_redaction(box):
    """The baseline holds keyed digests only, and the key file is the owner's alone."""
    box.write("projects/proj-a/notes/old.md", "met with Example Client\n")
    box.sweep().says(1)
    box.accept()
    held = box.baseline()
    expect(len(held) == 1, f"{len(held)} baseline files")
    for name, text in held.items():
        expect(all(re.fullmatch(r"[0-9a-f]{64}", line) for line in text.splitlines()) and text,
               f"{text!r}")
        box.redacted(name + text)
    key = box.home / ".key"
    expect(key.stat().st_size == 32 and key.stat().st_mode & 0o777 == 0o600, "key file")
    box.redacted("\n".join(box.journal()))


@arm("S-KEY")
def key_race(box):
    """Two runs that make the key at the same moment both read the same whole key. The second one
    runs here at the point where the first asks for its random bytes."""
    with module(box) as mod:
        first, second, real = mod.Home(box.home), mod.Home(box.home), mod.secrets.token_bytes
        other = []

        def interrupted(n):
            if not other:
                other.append(None)
                other[0] = second.key
            return real(n)

        with patched(mod.secrets, "token_bytes", interrupted):
            mine = first.key
        expect(mine == other[0] == mod.Home(box.home).key and len(mine) == 32, "two keys")
    expect([p.name for p in box.home.iterdir()] == [".key"], "a temporary key file is left")
    (box.home / ".key").write_bytes(b"short")
    r = box.sweep().says(3, "a damaged key:")
    expect("class=baseline-key" in r.err and r.out == "", f"{r.out!r} {r.err!r}")


@arm("S-4-closure")
def project_closure(box):
    """Closing a project, a move to the Archive folder, raises none of its accepted findings.
    Control: a move anywhere else does."""
    box.write("projects/proj-a/notes/old.md", "met with Example Client\n")
    box.sweep().says(1)
    box.accept()
    (box.root / "Archive").mkdir()
    shutil.move(str(box.root / "proj-a"), str(box.root / "Archive/proj-a"))
    r = box.sweep().says(0, "after closure:")
    expect(r.denom("baselined") == 1 and r.denom("new") == 0, f"{r.rows('DENOM')}")
    shutil.move(str(box.root / "Archive/proj-a"), str(box.root / "proj-a-renamed"))
    expect(box.sweep().says(1, "control:").denom("new") == 1, "control: a rename raised nothing")


@arm("S-4-superseded")
def superseding_record(box):
    """A new Organization record that supersedes the owner raises its accepted findings again."""
    box.write("projects/proj-a/notes/old.md", "met with Example Client\n")
    box.sweep().says(1)
    box.accept()
    box.sweep().says(0)
    box.write("projects/_config/org-a.md", org("org-a", state="closed"))
    box.write("projects/_config/org-c.md", org("org-c", supersedes="org-a"))
    r = box.sweep().says(1, "after the new record:")
    expect(r.denom("new") == 1 and r.denom("baselined") == 0, f"{r.rows('DENOM')}")


# --------------------------------------------------------------------------- #
# Entries that span two lines.
# --------------------------------------------------------------------------- #

@arm("S-WRAP")
def wrapped_entry(box):
    """An entry wrapped onto the next line is one finding, can be accepted and stays accepted.
    Moving where the wrap ends is another finding."""
    note = box.write("projects/proj-a/notes/wrap.md", "we met Example\nClient on site\n")
    r = box.sweep().says(1)
    expect(len(r.rows("FINDING")) == 1, f"{r.rows('FINDING')}")
    box.accept(r.named("FINDING")[0]["id"])
    r = box.sweep().says(0)
    expect(r.denom("baselined") == 1, f"{r.rows('DENOM')}")
    note.write_text("we met Example\nClient on another site\n")
    r = box.sweep().says(1, "second line edited:")
    expect(r.denom("new") == 1 and r.denom("baselined") == 0, f"{r.rows('DENOM')}")


@arm("S-WRAP-blank")
def wrapped_blank(box):
    """A blank line between the two halves separates them: no finding."""
    box.write("projects/proj-a/notes/wrap.md", "we met Example\n\nClient on site\n")
    box.sweep().says(0)


@arm("S-WRAP-show")
def wrapped_show(box):
    """--show prints both lines of a wrapped entry, with their numbers, and no other line."""
    box.write("projects/proj-a/notes/wrap.md", "before\nwe met Example\nClient on site\nafter\n")
    fid = box.sweep().says(1).named("FINDING")[0]["id"]
    rc, out, err = box.terminal("--show", fid)
    expect(rc == 0 and "2: we met Example" in out and "3: Client on site" in out
           and "projects/proj-a/notes/wrap.md" in out, f"exit {rc}: {out!r} {err!r}")
    expect("before" not in out and "after" not in out, f"other lines shown: {out!r}")


@arm("S-WRAP-ids")
def wrap_end_ids(box):
    """Two hits that differ only in the line they end on are two digests, and neither is the
    digest of the same words on one line."""
    with module(box) as mod:
        hit, lines = mod.core().Hit, ["met Example", "Client", "again"]
        ids = {mod.crossing_digest(b"k" * 32, "org-a", "p", B_HIGH, lines, hit(0, "high", B_HIGH, n))
               for n in (0, 1, 2)}
        joined = mod.crossing_digest(b"k" * 32, "org-a", "p", B_HIGH, ["met Example Client"],
                                     hit(0, "high", B_HIGH))
    expect(len(ids) == 3 and joined not in ids, f"{len(ids)} digests for three spans")


# --------------------------------------------------------------------------- #
# The operator's acts.
# --------------------------------------------------------------------------- #

def planted(box) -> str:
    box.write("projects/proj-a/notes/old.md", "met with Example Client\n")
    return box.sweep().says(1).named("FINDING")[0]["id"]


def state(box) -> tuple:
    return box.baseline(), box.journal()


@arm("S-4t-pipe")
def gate_pipe(box):
    """With no terminal, or one on stdin or on stdout alone, --show and --accept refuse and print
    nothing."""
    fid = planted(box)
    before = state(box)
    master, slave = pty.openpty()
    try:
        for flags in (("--show", fid), ("--accept", fid), ("--accept-current",)):
            r = box.sweep(*flags).says(2, flags[0])
            expect("class=not-a-terminal" in r.err and r.out == "",
                   f"{flags[0]}: {r.out!r} {r.err!r}")
            for lone in ("stdin", "stdout"):
                ends = {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, lone: slave}
                proc = subprocess.run(box.argv(*flags), stderr=subprocess.PIPE, env=box.env(),
                                      timeout=300, **ends)
                shown = proc.stdout or select.select([master], [], [], 0)[0]
                expect(proc.returncode == 2 and b"class=not-a-terminal" in proc.stderr and not shown,
                       f"{flags[0]}, a terminal on {lone} alone: exit {proc.returncode}, printed "
                       f"{bool(shown)}, {proc.stderr!r}")
    finally:
        os.close(slave)
        os.close(master)
    expect(state(box) == before, "something was accepted or journaled")


@arm("S-4t-agent")
def gate_agent(box):
    """With the agent-session marker set, a terminal does not help."""
    fid = planted(box)
    before = state(box)
    for flags in (("--show", fid), ("--accept", fid), ("--accept-current",)):
        rc, out, err = box.terminal(*flags, CLAUDECODE="1")
        expect(rc == 2 and "class=agent-session" in err and out == "",
               f"{flags[0]}: exit {rc} {out!r} {err!r}")
    expect(state(box) == before, "something was accepted or journaled")


@arm("S-4t-import")
def gate_import(box):
    """The gate is in the functions: a caller that imports the module and calls them is refused."""
    fid = planted(box)
    before = state(box)
    with module(box, CLAUDECODE="1") as mod, patched(mod.os, "isatty", lambda fd: True):
        roots = dict(root=box.root, workspace_root=box.ws, home=mod.Home(box.home))
        for name, args in (("show", (fid,)), ("accept", ([fid],)), ("accept_current", ())):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                try:
                    getattr(mod, name)(*args, **roots)
                    raise Failed(f"{name} was admitted")
                except mod.Refused as exc:
                    expect(exc.args[0] == "agent-session", f"{name}: {exc.args}")
            expect(out.getvalue() == "", f"{name} printed")
    expect(state(box) == before, "something was accepted or journaled")


@arm("S-4t-abbrev")
def gate_abbreviations(box):
    """An abbreviated option is an error, not the act it abbreviates."""
    fid = planted(box)
    before = state(box)
    for flags in (("--sho", fid), ("--accept-c",), ("--acc", fid)):
        rc, out, err = box.terminal(*flags)
        expect(rc == 2 and "class=usage" in err and out == "",
               f"{flags[0]}: exit {rc} {out!r} {err!r}")
    expect(state(box) == before, "something was accepted or journaled")


@arm("S-4t-operator")
def gate_operator(box):
    """In the operator's terminal the acts are admitted, and each writes one content-free line
    for each id."""
    fid = planted(box)
    rc, out, err = box.terminal("--show", fid)
    expect(rc == 0 and "projects/proj-a/notes/old.md" in out and "1: met with Example Client" in out,
           f"show: exit {rc} {out!r} {err!r}")
    box.accept(fid)
    log = [line.split("\t") for line in box.journal()]
    expect([(e[1], e[2]) for e in log] == [("show", fid), ("accept", fid)], f"{log}")
    expect(all(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", e[0]) and
               re.fullmatch(r"[A-Za-z0-9._<-]+", e[3]) for e in log), f"{log}")
    box.redacted("\n".join(box.journal()))
    r = box.sweep().says(0)
    expect(r.named("ACCESS", admitted=2, unjournaled=0), f"{r.rows('ACCESS')}")
    rc, out, err = box.terminal("--show", "f-0123456789abcdef")
    expect(rc == 2 and "no-such-finding" in err and len(box.journal()) == 2, f"{rc} {err!r}")


@arm("S-4t-control")
def show_control_characters(box):
    """A line's control characters are shown, not sent to the operator's terminal."""
    box.write("projects/proj-a/notes/old.md", "met Example Client \x1b]0;x\x07\n")
    fid = box.sweep().says(1).named("FINDING")[0]["id"]
    rc, out, err = box.terminal("--show", fid)
    expect(rc == 0 and "\x1b" not in out and "\\x1b" in out, f"exit {rc}: {out!r} {err!r}")


@arm("S-4t-home")
def accept_without_home(box):
    """No home: a run says so and still reports; --accept exits 3."""
    box.write("projects/proj-a/notes/old.md", "met with Example Client\n")
    shutil.rmtree(str(box.home))
    r = box.sweep().says(1)
    expect(r.named("SCOPE", baseline="absent"), f"{r.rows('SCOPE')}")
    rc, out, err = box.terminal("--accept-current")
    expect(rc == 3 and "baseline-home-absent" in err and not box.home.exists(),
           f"exit {rc}: {out!r} {err!r}")


@arm("S-J1")
def unjournaled(box):
    """A digest added to a baseline by hand is counted."""
    planted(box)
    box.accept()
    name = next(iter(box.baseline()))
    expect(box.sweep().named("ACCESS", unjournaled=0), "control: an accepted digest is counted")
    with open(box.home / name, "a", encoding="ascii") as handle:
        handle.write("0" * 64 + "\n")
    r = box.sweep()
    expect(r.named("ACCESS", unjournaled=1), f"{r.rows('ACCESS')}")


# --------------------------------------------------------------------------- #
# Redaction.
# --------------------------------------------------------------------------- #

@arm("S-5")
def redaction(box):
    """A run that prints every class of row prints no path, value or id. sweep() checks it; this
    arm shows the run reaches the rows, and that the check can fail."""
    box.write("projects/proj-a/notes/old.md", "met with EXAMPLE client\nand Examplish\n")
    box.write("projects/_pmo/neutral-page.md", rec(title="T", owner_org_id="neutral") + A_HIGH + "\n")
    box.write("projects/proj-u/PROJECT.md", rec(entity_type="Project", project_id="proj-u",
                                                 portfolio_id="port-ghost"))
    box.write("projects/proj-u/both.md", f"{A_HIGH}\n{B_HIGH}\n")
    r = box.sweep("--budget-seconds", 100).says(1)
    kinds = {f["kind"] for f in r.named("FINDING")}
    expect(kinds == {"crossing", "neutral-exposure", "mixed"} and r.rows("CONFIG"), f"{r.out!r}")
    expect({f["confidence"] for f in r.named("FINDING")} == {"high", "fuzzy"}, "confidence")
    for planted_leak in ("ORG-A", "example client", "neutral-page.md", "proj-u/both.md"):
        try:
            box.redacted(r.out + planted_leak)
        except Failed:
            continue
        raise Failed(f"the check misses {planted_leak!r}")


@arm("S-5-grammar")
def closed_grammar(box):
    """A spoke row outside the grammar is not passed on: that spoke reads stopped."""
    with module(box) as mod:
        inner = mod.spawn

        def leaky(argv, payload, timeout):
            code, out = inner(argv, payload, timeout)
            return code, out + b"\nFINDING\tprojects/proj-a/notes/clean-note-a.md"

        with patched(mod, "spawn", leaky):
            r = inside(box, mod).says(4)
    box.redacted(r.out)
    expect(len(r.named("PARTITION", reason="spoke-stopped")) == 4, f"{r.rows('PARTITION')}")


@arm("S-5-error")
def internal_error(box):
    """An error nothing expects ends as one class token: no report, and no traceback, which would
    print a path. sweep() checks the output for one."""
    r = box.sweep(change="def broken(root, *a, **kw):\n"
                         "    raise OSError(5, 'cannot read', root + '/proj-a/PROJECT.md')\n"
                         "mod.survey = broken").says(2)
    expect(r.out == "" and r.err == "SWEEP-ERROR class=internal\n", f"{r.out!r} {r.err!r}")


# --------------------------------------------------------------------------- #
# Not evaluated, inert, stopped.
# --------------------------------------------------------------------------- #

@arm("S-7")
def zero_files(box):
    """An active organization with no file reads NOT-EVALUATED, never clean. Its own record is one
    of its files, so a real run gets here only when placement stops early; this arm drops them."""
    with module(box) as mod:
        keep = mod.survey

        def without(*a, **kw):
            out = keep(*a, **kw)
            out.walked -= len(out.active["org-b"])
            out.active["org-b"] = []
            return out

        with patched(mod, "survey", without):
            r = inside(box, mod).says(4)
    empty = r.named("PARTITION", kind="active", files=0)
    expect(len(empty) == 1 and empty[0]["state"] == "NOT-EVALUATED"
           and empty[0]["reason"] == "zero-files", f"{r.rows('PARTITION')}")
    expect(r.named("SCOPE", state="NOT-EVALUATED") and not r.rows("NOT-EVALUATED"), f"{r.out!r}")


@arm("S-7-set")
def empty_scan_set(box):
    """A list with one organization's entries leaves that organization nothing to be checked for:
    NOT-EVALUATED, never clean."""
    box.list([e for e in ENTRIES if e[0] == "org-b" and e[2] != SHARED])
    r = box.sweep().says(4)
    expect(len(r.named("PARTITION", kind="active", reason="empty-scan-set")) == 1,
           f"{r.rows('PARTITION')}")


@arm("S-8")
def unusable_list(box):
    """An untagged list and an absent one each read NOT-EVALUATED by name."""
    box.needles.write_text("Example Client\n")
    r = box.sweep().says(4)
    expect(r.has("NOT-EVALUATED", "list-untagged", "-"), f"{r.rows('NOT-EVALUATED')}")
    box.needles.unlink()
    r = box.sweep().says(4)
    expect(r.has("NOT-EVALUATED", "list-absent", "-"), f"{r.rows('NOT-EVALUATED')}")
    expect(not r.rows("CONTROL"), "a control row with nothing to match")


@arm("S-15")
def dispatcher_stop(box):
    """A stop answer from the run resolver: the exit is reported, nothing is scanned, and the
    report still names the surfaces no run reads."""
    box.write("projects/_config/org-a.md", org("org-a", state="retired"))
    r = box.sweep().says(4)
    expect(r.has("NOT-EVALUATED", "dispatcher-stop:2", "-") and not r.rows("PARTITION")
           and not r.rows("DENOM"), f"{r.out!r}")
    expect([f[1] for f in r.rows("RESIDUAL")] == ["out-of-root"], f"{r.rows('RESIDUAL')}")


@arm("S-15-cannot-run")
def dispatcher_cannot_run(box):
    """The run resolver cannot run: two records stop the run, one is one unchanged run."""
    with module(box) as mod:
        def broken(root, **kw):
            raise RuntimeError("cannot run")

        with patched(mod.runs(), "resolve_run", broken):
            r = inside(box, mod)
            expect(r.rc == 4 and r.has("NOT-EVALUATED", "dispatcher-stop:cannot-run", "-"),
                   f"two records: exit {r.rc} {r.out!r}")
            (box.root / "_config/org-b.md").unlink()
            r = inside(box, mod)
            expect(r.rc == 5 and r.named("SCOPE", state="INERT"), f"one: exit {r.rc} {r.out!r}")


@arm("S-15-owned")
def owned_paths_error(box):
    """An owned path the records may not hold stops the run by name."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("../elsewhere",)))
    r = box.sweep().says(4)
    expect(r.has("NOT-EVALUATED", "owned-paths", "-") and not r.rows("PARTITION"), f"{r.out!r}")


@arm("S-16")
def inert(box):
    """One organization: INERT, exit 5, and nothing is walked."""
    (box.root / "_config/org-b.md").unlink()
    with module(box) as mod:
        def never(*a, **kw):
            raise Failed("walked below two organizations")

        with patched(mod, "survey", never):
            inside(box, mod).says(5)
    r = box.sweep().says(5)
    expect(r.named("SCOPE", state="INERT", organizations=1, partitions=0), f"{r.out!r}")


@arm("S-17")
def spoke_refusal(box):
    """A spoke whose organization the run resolver does not serve stops with no output, and the
    dispatcher reports that partition stopped while its siblings answer. What the spoke said on
    stderr is not passed on: Check 86 reads both streams as the report."""
    box.write("projects/_config/org-b.md", org("org-b", state="closed"))
    proc = subprocess.run(box.argv("--spoke", "--org", "org-b", home=False), input=b"{}",
                          capture_output=True, env=box.env())
    expect(proc.returncode == 4 and not proc.stdout and b"class=spoke-stopped" in proc.stderr,
           f"exit {proc.returncode} {proc.stdout!r} {proc.stderr!r}")
    box.write("projects/_config/org-b.md", org("org-b"))
    with module(box) as mod:
        real = mod.runs().resolve_run

        def closing(root, organization=None, project=None):
            return real(root, organization="org-a" if organization == "org-b" else organization)

        with patched(mod.runs(), "resolve_run", closing):
            r = inside(box, mod).says(4)
    expect(len(r.named("PARTITION", kind="active", reason="spoke-stopped")) == 1 and
           len(r.named("PARTITION", kind="active", state="EVALUATED")) == 1,
           f"{r.rows('PARTITION')}")
    r = box.sweep(change="real = mod.spawn\n"
                         "mod.spawn = lambda argv, data, left: real(\n"
                         "    ['org-z' if a == 'org-b' else a for a in argv], data, left)").says(4)
    expect(len(r.named("PARTITION", reason="spoke-stopped")) == 1 and r.err == "",
           f"a real spoke: {r.rows('PARTITION')} {r.err!r}")


# --------------------------------------------------------------------------- #
# Placement, conservation, residuals.
# --------------------------------------------------------------------------- #

@arm("S-9")
def placement(box):
    """An organization's own entry in its own file is no finding, and the sweep's placement is the
    path resolver's command-line answer."""
    box.write("projects/proj-b/notes/own.md", "met with Example Client\n")
    box.sweep().says(0)
    with module(box) as mod:
        found = mod.survey(box.root, box.ws, ["org-a", "org-b"])
    where = {rel: head for head in found.active for rel in found.active[head]}
    sample = sorted(where)[:6]
    expect(len(set(where.values())) == 2 and len(sample) >= 5, f"{where}")
    for rel in sample:
        proc = subprocess.run([sys.executable, str(RESOLVER), str(box.ws / rel), "--root",
                               str(box.root), "--workspace-root", str(box.ws)],
                              capture_output=True, text=True, env=box.env())
        expect(proc.stdout.split("\t")[2] == where[rel], f"{rel}: {proc.stdout!r}")


@arm("S-10")
def residual_rows(box):
    """Every report names what it left unread, whatever its exit: 0, 1 and 4."""
    want = [["NOT-EVALUATED", "out-of-root", "surfaces=operator-configuration,memory-store"]]
    want += [[n, f"{u}=0"] for n, u in (
        ("platform-tree", "trees"), ("git-ignored", "trees"), ("platform-state", "roots"),
        ("owned-path-absent", "roots"), ("special-file", "files"))]
    for rc in (0, 1, 4):
        if rc == 1:
            box.write("projects/proj-a/notes/old.md", "met with Example Client\n")
        if rc == 4:
            box.needles.unlink()
        r = box.sweep().says(rc)
        expect(sorted(r.rows("RESIDUAL")) == sorted(want), f"exit {rc}: {r.rows('RESIDUAL')}")


@arm("S-11")
def leak_risk(box):
    """A leak-risk file under a walked folder is counted and never opened. Control: another
    unreadable file is reported unread, and the run is not clean."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("inst",)))
    roster = box.write("inst/roster.yaml", f"{B_HIGH}\n")
    r = box.sweep(PMO_PEOPLE_ROSTER=str(roster)).says(0)
    expect(r.denom("leak-risk") == 1, f"{r.rows('DENOM')}")
    r = box.sweep().says(1, "control, not a leak-risk home:")
    expect(r.denom("leak-risk") == 0, f"{r.rows('DENOM')}")
    if os.geteuid() == 0:                              # root reads any mode
        return
    roster.chmod(0)
    try:
        box.sweep(PMO_PEOPLE_ROSTER=str(roster)).says(0, "mode 000, leak-risk:")
        r = box.sweep().says(4, "mode 000, ordinary:")
        expect(r.has("NOT-EVALUATED", "file-unreadable", "1"), f"{r.rows('NOT-EVALUATED')}")
        locked = box.root / "proj-a/locked"
        locked.mkdir()
        locked.chmod(0)
        r = box.sweep(PMO_PEOPLE_ROSTER=str(roster))
        locked.chmod(0o700)
        expect(r.rc == 4 and r.has("NOT-EVALUATED", "folder-unreadable", "1"),
               f"exit {r.rc} {r.rows('NOT-EVALUATED')}")
    finally:
        roster.chmod(0o600)


@arm("S-12")
def conservation(box):
    """A file lost between the walk and a partition, or between the hand-off and the count, reads
    NOT-EVALUATED conservation. Control: untouched, the same run is clean."""
    with module(box) as mod:
        inside(box, mod).says(0, "control:")
        keep = mod.survey

        def lossy(*a, **kw):
            out = keep(*a, **kw)
            out.active["org-a"].pop()
            return out

        with patched(mod, "survey", lossy):
            r = inside(box, mod).says(4, "a lost placement:")
        expect(r.has("NOT-EVALUATED", "conservation", "-"), f"{r.rows('NOT-EVALUATED')}")
        inner = mod.spawn

        def short(argv, payload, timeout):
            return inner(argv, payload.rsplit(b"\0", 1)[0], timeout)

        with patched(mod, "spawn", short):
            r = inside(box, mod).says(4, "a lost hand-off:")
        expect(r.has("NOT-EVALUATED", "conservation", "-"), f"{r.rows('NOT-EVALUATED')}")


@arm("S-13")
def shared_and_allowlisted(box):
    """A value two organizations hold is no finding, and neither is a line the guards' allowlist
    exempts. Control: the same line is found without the entry."""
    box.write("projects/proj-a/notes/shared.md", f"bought {SHARED}\n")
    box.sweep().says(0, "shared value:")
    box.write("projects/proj-a/notes/old.md", "the Example Client template\n")
    box.sweep().says(1, "control:")
    box.write(".claude/scope-segregation-allowlist.txt", "# why\nExample Client template\n")
    box.sweep().says(0, "allowlisted line:")


@arm("S-18")
def not_text(box):
    """A binary file and an oversized one are counted, not scanned, and a symlink is counted, not
    followed."""
    outside = box.tmp / "outside.md"
    outside.write_text(f"{B_HIGH}\n")
    (box.root / "proj-a/link.md").symlink_to(outside)
    (box.root / "proj-a/linked").symlink_to(box.tmp)
    (box.root / "proj-a/image.bin").write_bytes(b"\0" + B_HIGH.encode() + b"\n")
    big = box.root / "proj-a/big.md"
    big.write_text(B_HIGH + "\n" + "x" * (8 * 1024 * 1024), encoding="ascii")
    r = box.sweep().says(0)
    expect(r.denom("symlink") == 2 and r.denom("not-text") == 2, f"{r.rows('DENOM')}")
    expect(r.denom("walked") == r.denom("scanned") + 4, f"{r.rows('DENOM')}")


# --------------------------------------------------------------------------- #
# The fan-out contract.
# --------------------------------------------------------------------------- #

@arm("S-14")
def fan_out_conformance(box):
    """The dispatcher's map is § 12's table; § 12 names the routine and states how it places
    files; and the protection spoke never asks the run resolver, yet its partitions evaluate."""
    fan_out = load("_sweep_test_fan_out", TESTS_DIR / "test_organization_fan_out.py")
    text = fan_out.section(FRAMEWORK, r"^## 12\. Dimension 11 — Per-Organization Fan-Out$")
    with module(box) as mod:
        expect(mod.DISPATCH == fan_out.parse_dispatcher_table(text) and mod.DISPATCH,
               "the map differs from § 12's table")
        asked, real = [], mod.runs().resolve_run

        def watch(root, organization=None, project=None):
            asked.append((tuple(mod.current or ("dispatcher",)), organization))
            return real(root, organization=organization, project=project)

        with patched(mod.runs(), "resolve_run", watch):
            r = inside(box, mod).says(0)
    unowned = [a for a in asked if "--unowned" in a[0]]
    expect(len(mod.spokes) == 3 and not unowned, f"the protection spoke asked {len(unowned)} times")
    expect([a[1] for a in asked if a[0] == ("dispatcher",)] == [None], "not one call with no flag")
    expect(sorted(a[1] for a in asked if a[1]) == ["org-a", "org-b"], f"{asked}")
    expect(all(p["state"] == "EVALUATED" for p in r.named("PARTITION")), f"{r.rows('PARTITION')}")
    third = next((line for line in text.splitlines() if line.startswith("| 3. ")), "")
    expect("organization-crossing-sweep" in third, "§ 12's class-3 cell does not name the routine")
    expect("places each file once, at the dispatcher" in text
           and "makes no resolver call" in text, "§ 12 has no per-file sentence")


@arm("S-D1")
def one_placement(box):
    """Each walked file is placed once in the whole run."""
    box.write("projects/loose/plain.md", "x\n")
    with module(box) as mod:
        calls, real = [], mod.paths().resolve_path

        def counted(path, **kw):
            calls.append(path)
            return real(path, **kw)

        with patched(mod.paths(), "resolve_path", counted):
            r = inside(box, mod).says(0)
    expect(len(calls) == len(set(calls)) == r.denom("walked"),
           f"{len(calls)} placements of {r.denom('walked')} files")


@arm("S-D2")
def own_files_only(box):
    """A spoke opens its own organization's files and no other's; the protection spoke opens no
    active organization's file."""
    box.write("projects/_config/org-c.md", org("org-c", state="closed", owned=("work/org-c",)))
    box.write("work/org-c/old.md", "x\n")
    box.write("projects/loose/plain.md", "x\n")
    with module(box) as mod:
        opened, real = {}, os.open

        def logged(path, *a, **kw):
            if mod.current:
                who = mod.current[mod.current.index("--org") + 1] if "--org" in mod.current else "-"
                opened.setdefault(who, set()).add(os.fspath(path))
            return real(path, *a, **kw)

        found = mod.survey(box.root, box.ws, ["org-a", "org-b"])
        with patched(mod.os, "open", logged):
            inside(box, mod).says(0)
    real_ws = os.path.realpath(box.ws)
    placed = {head: {os.path.join(real_ws, f) for f in files} for head, files in found.active.items()}
    placed["-"] = {os.path.join(real_ws, f) for f in found.closed["org-c"]
                   + [f for _t, f in found.neutral + found.unplaceable]}
    for who in ("org-a", "org-b", "-"):
        got = {p for p in opened.get(who, ()) if p.startswith(real_ws)}
        expect(got == placed[who] and got, f"{who}: opened {len(got)}, placed {len(placed[who])}, "
                                           f"{len(got - placed[who])} not its own")


# --------------------------------------------------------------------------- #
# What the walk covers.
# --------------------------------------------------------------------------- #

@arm("S-W1")
def owned_path(box):
    """A folder an organization owns outside the projects root is read."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/org-a",)))
    box.write("work/org-a/deep/brief.md", "met with Example Client\n")
    r = box.sweep().says(1)
    expect(len(r.named("FINDING", kind="crossing")) == 1, f"{r.rows('FINDING')}")


def git(tree, *args) -> None:
    subprocess.run(["git", "-C", str(tree), "-c", "user.name=t", "-c", "user.email=t@example.com",
                    "-c", "commit.gpgsign=false", *args], check=True, capture_output=True,
                   env={**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
                        "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"})


@arm("S-W2")
def working_trees(box):
    """The platform's own working trees are left out and counted. In an organization's repository
    git names the files: a tracked one and a new one are read, an ignored one is not. The
    caller's GIT_DIR does not name another repository, and the repository's own configuration
    starts no program."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/org-a",)))
    common = box.ws / "pmo-platform/.git"
    (common / "worktrees/w1").mkdir(parents=True)
    (common / "worktrees/w1/commondir").write_text("../..\n")
    box.write("work/org-a/tree/.git", f"gitdir: {common}/worktrees/w1\n")
    box.write("work/org-a/tree/seeded.md", f"{B_HIGH}\n")
    r = box.sweep().says(0, "platform tree:")
    expect(r.has("RESIDUAL", "platform-tree", "trees=1"), f"{r.rows('RESIDUAL')}")
    repo = box.ws / "work/org-a/repo"
    repo.mkdir()
    git(repo, "init", "-q")
    box.write("work/org-a/repo/.gitignore", "built/\n")
    box.write("work/org-a/repo/built/out.md", f"built for {B_HIGH}\n")
    r = box.sweep().says(0, "ignored file:")
    expect(r.has("RESIDUAL", "git-ignored", "trees=1"), f"{r.rows('RESIDUAL')}")
    box.write("work/org-a/repo/src/tracked.md", f"tracked {B_HIGH}\n")
    git(repo, "add", "src/tracked.md", ".gitignore")
    git(repo, "commit", "-q", "-m", "x")
    box.write("work/org-a/repo/src/new.md", f"new {B_HIGH}\n")
    r = box.sweep().says(1, "tracked and new files:")
    expect(len(r.rows("FINDING")) == 2, f"{r.rows('FINDING')}")
    other = box.tmp / "other"                          # what a run started by a git hook inherits
    other.mkdir()
    git(other, "init", "-q")
    (other / ".git/info").mkdir(exist_ok=True)
    (other / ".git/info/exclude").write_text("*\n")
    r = box.sweep(GIT_DIR=str(other / ".git")).says(1, "with the caller's GIT_DIR:")
    expect(len(r.rows("FINDING")) == 2, f"with the caller's GIT_DIR: {r.rows('FINDING')}")
    ran, monitor = box.tmp / "ran", box.tmp / "monitor"
    monitor.write_text(f"#!/bin/sh\necho ran >> '{ran}'\nexit 1\n")
    monitor.chmod(0o755)
    git(repo, "config", "core.fsmonitor", str(monitor))
    git(repo, "ls-files")
    expect(ran.exists(), "control: git did not start the repository's file monitor")
    ran.unlink()
    box.sweep().says(1, "with a file monitor:")
    expect(not ran.exists(), "the sweep started the repository's file monitor")


@arm("S-W2-git")
def broken_git_tree(box):
    """A repository git cannot list is reported, not walked and not passed over."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/org-a",)))
    box.write("work/org-a/repo/.git", "gitdir: /nowhere/at/all\n")
    box.write("work/org-a/repo/seeded.md", f"{B_HIGH}\n")
    r = box.sweep().says(4)
    expect(r.has("NOT-EVALUATED", "git-tree-unreadable", "1") and not r.rows("FINDING"),
           f"{r.out!r}")


@arm("S-W3")
def overlapping_roots(box):
    """Roots that share files are walked once: an owned path inside the projects root, one given
    twice, and one inside another."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/org-a", "projects/home-a")))
    box.write("projects/_config/org-b.md", org("org-b", owned=("work/org-a", "work/org-a/b")))
    box.write("projects/home-a/one.md", "x\n")
    box.write("work/org-a/two.md", "x\n")
    box.write("work/org-a/b/three.md", "x\n")
    files = [p for top in (box.root, box.ws / "work") for p in top.rglob("*") if p.is_file()]
    r = box.sweep()
    expect(r.denom("walked") == len(files), f"walked {r.denom('walked')}, {len(files)} files")
    expect(r.denom("unplaceable") == 2, f"a folder two organizations own: {r.rows('DENOM')}")


@arm("S-W4")
def absent_and_escaping_roots(box):
    """An owned folder that does not exist yet is counted, and one that leads out of the workspace
    is reported and not walked."""
    outside = box.tmp / "outside"
    outside.mkdir()
    (outside / "leaked.md").write_text(f"{B_HIGH}\n")
    (box.ws / "work").mkdir()
    (box.ws / "work/escape").symlink_to(outside)
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/not-yet",)))
    r = box.sweep().says(0, "absent:")
    expect(r.has("RESIDUAL", "owned-path-absent", "roots=1"), f"{r.rows('RESIDUAL')}")
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/escape",)))
    r = box.sweep().says(4, "escaping:")
    expect(r.has("NOT-EVALUATED", "owned-path-outside-workspace", "1") and not r.rows("FINDING"),
           f"{r.out!r}")


@arm("S-W5")
def platform_state(box):
    """An organization that owns the whole workspace does not bring in the platform's state
    folders: .claude and the instance container, which holds the list itself."""
    box.write("projects/_config/org-a.md", org("org-a", owned=(".",)))
    box.write(".claude/state.md", f"{B_HIGH}\n")
    box.write("top-level.md", f"{B_HIGH}\n")
    r = box.sweep()
    expect(r.has("RESIDUAL", "platform-state", "roots=2"), f"{r.rows('RESIDUAL')}")
    expect(r.denom("leak-risk") == 0, "the instance container was walked")
    expect(len(r.named("FINDING", kind="crossing")) == 1, f"{r.rows('FINDING')}")


@arm("S-T1")
def deadline(box):
    """An expired budget counts every file it did not reach, exits 4, and the counts still add
    up: at the dispatcher, and in a spoke. An accepted finding whose line is gone is stale when
    everything was read, and not when a file was left unread."""
    box.accept(planted(box))
    box.write("projects/proj-a/notes/old.md", "nothing to see\n")
    r = box.sweep().says(0)
    expect(r.denom("baseline-stale") == 1, f"control, read in full: {r.rows('DENOM')}")
    r = box.sweep("--budget-seconds", 0).says(4)
    expect(r.denom("baseline-stale") == 0, f"stale at the dispatcher's deadline: {r.rows('DENOM')}")
    expect(r.has("NOT-EVALUATED", "deadline", str(r.denom("walked"))), f"{r.out!r}")
    expect(not r.has("NOT-EVALUATED", "conservation", "-") and r.denom("scanned") == 0
           and r.denom("active") == 0, f"files were placed after the deadline: {r.out!r}")
    with module(box) as mod:
        inner = mod.spawn

        def late(argv, payload, timeout):
            argv = list(argv)
            argv[argv.index("--budget-seconds") + 1] = "0"
            return inner(argv, payload, timeout)

        with patched(mod, "spawn", late):
            r = inside(box, mod).says(4, "in the spokes:")
    expect(r.denom("baseline-stale") == 0, f"stale at a spoke's deadline: {r.rows('DENOM')}")
    placed = sum(r.denom(k) for k in ("active", "closed", "neutral", "unplaceable"))
    expect(r.has("NOT-EVALUATED", "deadline", str(placed)) and placed == r.denom("walked")
           and not r.has("NOT-EVALUATED", "conservation", "-"), f"{r.out!r}")


@arm("S-T2")
def placement_cost(box):
    """Placing 300 files lists each folder at most once."""
    for n in range(300):
        box.write(f"projects/proj-a/d{n % 20}/f{n}.md", "x\n")
    with module(box) as mod:
        listed, real = [], os.listdir

        def listing(folder="."):
            listed.append(os.fspath(folder))
            return real(folder)

        with patched(mod.os, "listdir", listing):
            found = mod.survey(box.root, box.ws, ["org-a", "org-b"])
    expect(found.walked >= 300, f"{found.walked} files")
    expect(len(listed) <= len(set(listed)) + 20, f"{len(listed)} listings of {len(set(listed))} folders")


# --------------------------------------------------------------------------- #
# Findings by placement.
# --------------------------------------------------------------------------- #

@arm("S-C1")
def closed_organization(box):
    """A closed organization's files are scanned: another organization's entry there is a
    crossing. Its own entry is not."""
    box.write("projects/_config/org-b.md", org("org-b", state="closed"))
    box.write("projects/proj-b/notes/own.md", f"{B_HIGH}\n")
    r = box.sweep().says(0, "its own entry:")
    expect(len(r.named("PARTITION", kind="closed")) == 1, f"{r.rows('PARTITION')}")
    box.write("projects/proj-b/notes/old.md", f"met {A_HIGH}\n")
    r = box.sweep().says(1)
    closed = r.named("PARTITION", kind="closed", new=1)
    expect(len(closed) == 1 and r.named("FINDING", kind="crossing", partition=closed[0]["partition"]),
           f"{r.out!r}")


NEUTRAL_PAGE = "projects/_pmo/shared-page.md"


def neutral_page(box, body) -> None:
    box.write(NEUTRAL_PAGE, rec(title="T", owner_org_id="neutral") + body)


@arm("S-N1")
def neutral_exposure(box):
    """A neutral record that carries an organization's high entry is one finding, however often it
    names it."""
    neutral_page(box, f"{A_HIGH}\nand {A_HIGH} again\n")
    r = box.sweep().says(1)
    expect(len(r.rows("FINDING")) == 1 and r.named("FINDING", kind="neutral-exposure"),
           f"{r.rows('FINDING')}")


@arm("S-N2")
def shared_with(box):
    """Accepting a neutral exposure covers that page and that organization: a moved line stays
    accepted, another organization is new, and a page that stops naming it leaves a stale line."""
    neutral_page(box, f"{A_HIGH}\n")
    box.sweep().says(1)
    box.accept()
    r = box.sweep().says(0)
    expect(r.denom("baselined") == 1, f"{r.rows('DENOM')}")
    neutral_page(box, f"rewritten\n\nnow with {A_HIGH} elsewhere\n")
    box.sweep().says(0, "another line:")
    neutral_page(box, f"{A_HIGH}\n{B_HIGH}\n")
    r = box.sweep().says(1, "another organization:")
    expect(r.denom("new") == 1 and r.denom("baselined") == 1, f"{r.rows('DENOM')}")
    neutral_page(box, "nobody\n")
    r = box.sweep().says(0, "no longer named:")
    expect(r.denom("baseline-stale") == 1, f"{r.rows('DENOM')}")


@arm("S-N3")
def neutral_fuzzy(box):
    """A fuzzy entry in a neutral record is counted, not reported."""
    neutral_page(box, f"{A_FUZZY}\n")
    r = box.sweep().says(0)
    expect(len(r.named("PARTITION", kind="neutral", fuzzy=1)) == 1, f"{r.rows('PARTITION')}")


@arm("S-N4")
def neutral_shared_value(box):
    """A value two organizations hold is no finding in a neutral record."""
    neutral_page(box, f"{SHARED}\n")
    r = box.sweep().says(0)
    expect(len(r.named("PARTITION", kind="neutral", fuzzy=0, files=1)) == 1, f"{r.rows('PARTITION')}")


@arm("S-M1")
def unclassified(box):
    """A file nothing places: one organization's entries are counted, two organizations' are one
    finding."""
    box.write("projects/Transcripts/staged.md", f"{A_HIGH}\n")
    r = box.sweep().says(0, "one organization:")
    expect(len(r.named("PARTITION", kind="neutral", single=1)) == 1, f"{r.rows('PARTITION')}")
    box.write("projects/Transcripts/staged.md", f"{A_HIGH}\n{B_HIGH}\n")
    r = box.sweep().says(1, "two organizations:")
    expect(len(r.rows("FINDING")) == 1 and r.named("FINDING", kind="mixed"), f"{r.rows('FINDING')}")
    expect(len(r.named("PARTITION", kind="neutral", single=0)) == 1, f"{r.rows('PARTITION')}")


def unkeyed_project(box, body) -> None:
    box.write("projects/_config/port-u/portfolio-record.md",
              rec(entity_type="Portfolio", portfolio_id="port-u", lifecycle_state="active"))
    box.write("projects/proj-u/PROJECT.md",
              rec(entity_type="Project", project_id="proj-u", portfolio_id="port-u"))
    box.write("projects/proj-u/note.md", body)


@arm("S-U1")
def unplaceable_configuration(box):
    """A file in a project whose portfolio has no key is a configuration row, and one
    organization's entry there is counted, not reported."""
    unkeyed_project(box, f"{A_HIGH}\n")
    r = box.sweep().says(0)
    want = ["unplaceable", "class=unassigned", "reason=-", "rung=project-chain", "files=2"]
    expect(want in r.rows("CONFIG"), f"{r.rows('CONFIG')}")
    expect(len(r.named("PARTITION", kind="unplaceable", single=1, new=0)) == 1,
           f"{r.rows('PARTITION')}")


@arm("S-U2")
def unplaceable_mixed(box):
    """The same file with two organizations' entries is one finding."""
    unkeyed_project(box, f"{A_HIGH}\n{B_HIGH}\n")
    r = box.sweep().says(1)
    expect(len(r.rows("FINDING")) == 1 and r.named("FINDING", kind="mixed"), f"{r.rows('FINDING')}")


@arm("S-U3")
def closed_organization_entries(box):
    """A closed organization's entries still count as its own in a neutral record, although no
    file of its is left to place."""
    box.write("projects/_config/org-c.md", org("org-c", state="closed"))
    box.write("projects/_config/org-d.md", org("org-d", state="closed", supersedes="org-c"))
    box.list(ENTRIES + [("org-c", "high", "Placeholder Partner")])
    neutral_page(box, "Placeholder Partner\n")
    r = box.sweep().says(1)
    expect(len(r.named("FINDING", kind="neutral-exposure")) == 1, f"{r.rows('FINDING')}")


def main(argv) -> int:
    chosen = [(i, fn) for i, fn in ARMS if not argv or i in argv]
    if len(chosen) < len(argv):
        print("unknown arm: " + ", ".join(sorted(set(argv) - {i for i, _fn in ARMS})))
        return 2
    failed = 0
    for ident, fn in chosen:
        with tempfile.TemporaryDirectory(prefix="test-sweep-organization-crossings-") as tmp:
            try:
                fn(Box(Path(tmp).resolve()))
                print(f"PASS {ident}")
            except Exception as exc:                   # noqa: BLE001  a crash fails its own arm
                failed += 1
                kind = "" if isinstance(exc, Failed) else f"raised {type(exc).__name__}: "
                print(f"FAIL {ident}: {kind}{exc}")
    print(f"Total: {len(chosen)}  PASS: {len(chosen) - failed}  FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
