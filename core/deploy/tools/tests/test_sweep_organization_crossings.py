#!/usr/bin/env python3
"""test_sweep_organization_crossings.py: runs the at-rest organization sweep on sandboxes.

Every arm builds its own two-organization workspace in a temp folder outside the checkout and
passes its own --root, --workspace-root and --baseline-dir. HOME and the XDG homes point into the
sandbox, and the caller's PMO_*, CLAUDE* and GIT_* variables are removed, so no arm reads or
writes the live install. Values and organization ids are synthetic.

Each arm goes RED without the behaviour its docstring names. Every command-line run is also a
redaction arm: sweep() fails the arm when any row or notice holds an organization id, an entry or
the path or name of a sandbox file. The deadline arms use a budget of zero or a clock of their own.
Only S-T4 reads a real one, against a limit far from what it measures. An arm that needs a
terminal opens a pseudo-terminal, and each reveal arm sets or removes the agent-session marker
itself. An arm that makes a real folder unreadable does nothing as root, which reads any mode;
the arm that raises the same error itself runs for everyone.

Prints `PASS <id>` or `FAIL <id>: <diagnostic>` for each arm, then `Total: N  PASS: N  FAIL: N`,
and exits 1 on any failure. Stdlib only; Python 3.9 floor. An argument picks arms by id:

    python3 core/deploy/tools/tests/test_sweep_organization_crossings.py
    python3 core/deploy/tools/tests/test_sweep_organization_crossings.py S-3 S-4t-agent
"""
from __future__ import annotations

import contextlib
import errno
import hashlib
import importlib.util
import io
import json
import os
import pty
import re
import select
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import types
import unicodedata
from collections import Counter
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
REPO = TOOLS_DIR.parents[2]
SWEEP = TOOLS_DIR / "sweep-organization-crossings.py"
RESOLVER = TOOLS_DIR / "resolve-path-organization.py"
ADD_ORGANIZATION = TOOLS_DIR / "add-organization.py"
HANDOFF_INDEX = TOOLS_DIR / "build-handoff-index.py"
GENERATOR = TOOLS_DIR.parent / "generate-protection-needles.py"
ONE_PORTFOLIO = TESTS_DIR / "fixtures" / "portfolio-composer-single-portfolio"
FRAMEWORK = REPO / "core" / "standards" / "agent-handoff-framework.md"
GUIDE = REPO / "docs" / "organizations.md"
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


def org(oid, state="active", owned=(), supersedes=None, relationship=None, protection=()) -> str:
    lines = ["---", "entity_type: Organization", f"organization_id: {oid}",
             f"lifecycle_state: {state}", f'organization_name: "Organization {oid[-1].upper()}"']
    if relationship:
        lines.append(f"relationship: {relationship}")
    if protection:
        lines.append("protection:")
        for value in protection:
            lines += ["  - kind: name", f'    value: "{value}"', "    confidence: high"]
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
                   GIT_CONFIG_NOSYSTEM="1")
        env.update(extra)
        return env

    @contextlib.contextmanager
    def environ(self, **extra):
        keep, mine = dict(os.environ), self.env(**extra)
        os.environ.clear()
        os.environ.update(mine)
        try:
            yield
        finally:
            os.environ.clear()
            os.environ.update(keep)

    # -- command-line runs ------------------------------------------------- #

    def argv(self, *args, home=True) -> list:
        cmd = [sys.executable, str(SWEEP), "--root", str(self.root), "--workspace-root", str(self.ws)]
        return cmd + (["--baseline-dir", str(self.home)] if home else []) + [str(a) for a in args]

    def run(self, *args, home=True, change="", **extra) -> "Report":
        cmd = self.argv(*args, home=home)
        if change:
            cmd[1:2] = ["-c", DRIVEN, str(SWEEP), change]
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              env=self.env(**extra), stdin=subprocess.DEVNULL, timeout=300)
        return Report(proc.returncode, proc.stdout, proc.stderr)

    def sweep(self, *args, **kw) -> "Report":
        r = self.run(*args, **kw)
        self.redacted(r.out + r.err)
        return r

    def locked(self, target, mode) -> "Report":
        """One run while `target` has another mode. The mode is put back before the redaction
        check, which reads the sandbox itself."""
        keep = stat.S_IMODE(target.stat().st_mode)
        target.chmod(mode)
        try:
            r = self.run()
        finally:
            target.chmod(keep)
        self.redacted(r.out + r.err)
        return r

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
        found = set(ORG_IDS) | {v.replace(" ", gap) for _o, _c, v in ENTRIES for gap in " -_."}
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


def failing(real, target, code):
    """`real`, a function whose first argument is a path, failing with `code` for one path only."""
    def call(path, *a, **kw):
        if isinstance(path, (str, os.PathLike)) and os.fspath(path) == str(target):
            raise OSError(code, os.strerror(code))
        return real(path, *a, **kw)
    return call


def unread(r, token, count, message="") -> None:
    """The run counts what it left unread under `token`, and it is not a clean one."""
    r.says(4, message)
    expect(r.has("NOT-EVALUATED", token, str(count)) and r.named("SCOPE", state="NOT-EVALUATED"),
           f"{message} {r.rows('SCOPE')} {r.rows('NOT-EVALUATED')}, want {token} {count}")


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


@arm("S-4-one")
def accept_one_of_several(box):
    """Accepting one finding accepts that one: the others are reported again."""
    for n in range(3):
        box.write(f"projects/proj-a/notes/old-{n}.md", f"{n} met with Example Client\n")
    ids = [f["id"] for f in box.sweep().says(1).named("FINDING")]
    expect(len(set(ids)) == 3, f"control: {ids}")
    box.accept(ids[0])
    r = box.sweep().says(1)
    expect({f["id"] for f in r.named("FINDING")} == set(ids[1:]) and r.denom("baselined") == 1,
           f"accepted {ids[0]} of {ids}, left {r.rows('FINDING')}")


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


@arm("S-KEY-two")
def ids_are_keyed(box):
    """An id is made with the home's own key: under another key the same finding and the same
    partitions have other ids, so an id tells nobody without the key what it stands for.
    Control: under the same key they have the same ones."""
    def ids(r):
        return {f["id"] for f in r.named("FINDING")} | {p["partition"] for p in r.named("PARTITION")}

    planted(box)
    first, again = ids(box.sweep()), ids(box.sweep())
    other = box.tmp / "other-baseline"
    other.mkdir()
    second = ids(box.sweep("--baseline-dir", other, home=False).says(1))
    expect(first == again and len(first) == 5, f"control: {sorted(first ^ again)}")
    expect(len(second) == 5 and not first & second, f"the same under two keys: {sorted(first & second)}")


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
# The names of files and folders.
# --------------------------------------------------------------------------- #

@arm("S-NAME")
def name_forms(box):
    """A file's name carries an entry with a hyphen, an underscore, a dot or two spaces where the
    entry has one. Controls: a capital letter separates nothing, no entry is read across a slash,
    and an ordinary name beside them is clean."""
    for clean in ("ExampleClient.md", "example/client.md", "plan.md"):
        box.write(f"projects/proj-a/notes/{clean}", "x\n")
    box.sweep().says(0, "control:")
    for name in ("Example-Client plan.md", "2026_example_client.md", "Example.Client.txt",
                 "example  client.md", "an-EXAMPLE_-_client.md"):
        path = box.write(f"projects/proj-a/notes/{name}", "x\n")
        r = box.sweep().says(1, f"{name}:")
        expect(len(r.rows("FINDING")) == 1 and r.named("FINDING", kind="crossing", confidence="high"),
               f"{name}: {r.rows('FINDING')}")
        path.unlink()
    box.write("projects/proj-a/examplish.md", "x\n")
    r = box.sweep().says(1, "a fuzzy entry:")
    expect(len(r.named("FINDING", kind="crossing", confidence="fuzzy")) == 1, f"{r.rows('FINDING')}")
    box.write("projects/proj-a/examplish_example-client.md", "x\n")
    r = box.sweep().says(1, "two entries in one name:")
    expect(sorted(f["confidence"] for f in r.named("FINDING")) == ["fuzzy", "fuzzy", "high"],
           f"two entries in one name: {r.rows('FINDING')}")


@arm("S-NAME-folder")
def name_folder(box):
    """A folder is one finding, however many files and folders it holds, and its files are not
    others. Under a second spelling of the entry in the list it is still one."""
    for n in range(3):
        box.write(f"projects/proj-a/example-client/deep/{n}/plain.md", "x\n")
        box.write(f"projects/proj-a/example-client/{n}.md", "x\n")
    r = box.sweep().says(1)
    expect(len(r.rows("FINDING")) == 1 and r.named("FINDING", kind="crossing"), f"{r.rows('FINDING')}")
    fid = r.named("FINDING")[0]["id"]
    box.list(ENTRIES + [("org-b", "fuzzy", "Example-Client")])
    r = box.sweep().says(1, "two spellings:")
    expect([f["id"] for f in r.named("FINDING", confidence="high")] == [fid]
           and len(r.rows("FINDING")) == 1, f"two spellings: {r.rows('FINDING')}")


@arm("S-NAME-two-owners")
def name_two_owners(box):
    """A folder that holds the files of three organizations is judged in each one's partition, by the
    entries that partition is checked for. One entry of the name in two partitions is two findings:
    each is that owner's to settle."""
    both = "projects/both/sample-vendor-example-client"
    for x in "abc":
        box.write(f"projects/_config/org-{x}.md", org(f"org-{x}", owned=(f"{both}/{x}",)))
        box.write(f"{both}/{x}/plain.md", "x\n")
    r = box.sweep().says(1)
    parts = r.named("PARTITION", kind="active")
    expect(sorted(p["files"] for p in parts) == ["2", "5", "5"], f"control, the owners: {parts}")
    expect(sorted(p["new"] for p in parts) == ["1", "1", "2"], f"{r.out!r}")
    expect(len({f["id"] for f in r.named("FINDING")}) == 4, f"{r.rows('FINDING')}")
    box.list([e for e in ENTRIES if e[2] != A_HIGH])
    r = box.sweep().says(1, "without org-a's entry:")
    expect(sorted(p["new"] for p in r.named("PARTITION", kind="active")) == ["0", "1", "1"],
           f"without org-a's entry: {r.out!r}")


@arm("S-NAME-clean")
def name_own_and_shared(box):
    """An organization's own entry in a name of its own place is no finding, and neither is a value
    two organizations share, or a name the allowlist exempts. Control: without the allowlist's
    entry the last one is."""
    box.write("projects/proj-a/sample-vendor/samplish-notes.md", "x\n")
    box.write("projects/proj-a/common_tool/common-tool.md", "x\n")
    box.sweep().says(0, "own and shared:")
    box.write("projects/proj-a/example-client-template.md", "x\n")
    box.sweep().says(1, "control:")
    for phrase in ("client-template", "client template"):
        box.write(".claude/scope-segregation-allowlist.txt", f"# why\n{phrase}\n")
        box.sweep().says(0, f"allowlisted, {phrase!r}:")


@arm("S-NAME-root")
def name_below_the_root(box):
    """Names are read below the outermost root of the walk that holds the file, and a root that is
    one file is read by its own name."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/example-client",)))
    box.write("work/example-client/plain.md", "x\n")
    box.sweep().says(0, "the root's own name:")
    box.write("projects/_config/org-a.md", org("org-a", owned=("work", "work/example-client")))
    r = box.sweep().says(1, "a root inside another:")
    expect(len(r.rows("FINDING")) == 1, f"{r.rows('FINDING')}")
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/example-client.md",)))
    box.write("work/example-client.md", "x\n")
    r = box.sweep().says(1, "one file:")
    expect(len(r.rows("FINDING")) == 1, f"{r.rows('FINDING')}")


@arm("S-NAME-neutral")
def name_unowned(box):
    """Where nobody owns the place, a name is judged as a file's text is there. In a neutral
    record's name, or in a folder's above one, each organization is one exposure. Elsewhere one
    organization in a name is counted, and two in one name are one mixed finding. A fuzzy entry is
    counted. The file and the folder are two names, judged apart."""
    def counts(message, code, **want):
        r = box.sweep().says(code, message)
        got = {kind: len(r.named("FINDING", kind=kind)) for kind in ("neutral-exposure", "mixed")}
        part = r.named("PARTITION", kind="neutral")[0]
        got.update(single=int(part["single"]), fuzzy=int(part["fuzzy"]))
        want = {"neutral-exposure": want.get("exposure", 0), "mixed": want.get("mixed", 0),
                "single": want.get("single", 0), "fuzzy": want.get("fuzzy", 0)}
        expect(got == want, f"{message} {got}, want {want}")

    page = rec(title="T", owner_org_id="neutral")
    staged = box.write("projects/Transcripts/sample-vendor/staged.md", "x\n")
    counts("one organization's folder, nothing placed:", 0, single=1)
    more = box.write("projects/Transcripts/sample-vendor/example-client.md", "x\n")
    counts("its folder, another's file:", 0, single=2)
    more.unlink()
    more = box.write("projects/Transcripts/sample-vendor/examplish-example_client-sample.vendor.md", "x\n")
    counts("two in one name:", 1, single=1, mixed=1)
    more.unlink()
    more = box.write("projects/Transcripts/samplish.md", "x\n")
    counts("a fuzzy entry:", 0, single=1, fuzzy=1)
    more.unlink()
    staged.unlink()
    for place in ("README.md", "zz/README.md"):        # one the walk meets before a page, one after
        box.write(f"projects/_pmo/sample-vendor/{place}", "x\n")
    counts("a folder of shared pages with no record in it:", 0, single=1)
    shared = box.write("projects/_pmo/sample-vendor/page.md", page)
    counts("with one:", 1, exposure=1)
    shutil.rmtree(str(shared.parent))
    shared = box.write("projects/_pmo/sample-vendor_example-client.md", page)
    counts("a record's own name:", 1, exposure=2)


@arm("S-NAME-accept")
def name_accepted(box):
    """An accepted name stays accepted when its project moves to Archive, whatever its files say
    then, and is a new finding under another name that carries the entry. Under one that does not,
    it is gone."""
    old = box.write("projects/proj-a/notes/example-client.md", "x\n")
    box.write("projects/proj-a/example_client/plan.md", "x\n")
    expect(len(box.sweep().says(1).rows("FINDING")) == 2, "control")
    box.accept()
    old.write_text("another text\n")
    expect(box.sweep().says(0, "edited:").denom("baselined") == 2, "edited")
    (box.root / "Archive").mkdir()
    shutil.move(str(box.root / "proj-a"), str(box.root / "Archive/proj-a"))
    r = box.sweep().says(0, "archived:")
    expect(r.denom("baselined") == 2 and r.denom("new") == 0, f"{r.rows('DENOM')}")
    notes = box.root / "Archive/proj-a/notes"
    (notes / "example-client.md").rename(notes / "old-example-client.md")
    r = box.sweep().says(1, "renamed:")
    expect(r.denom("new") == 1 and r.denom("baselined") == 1 and r.denom("baseline-stale") == 1,
           f"{r.rows('DENOM')}")
    (notes / "old-example-client.md").rename(notes / "plan.md")
    r = box.sweep().says(0, "renamed to an ordinary name:")
    expect(r.denom("baselined") == 1, f"{r.rows('DENOM')}")


def unowned_project(box) -> Path:
    """A project whose record names no portfolio: nothing can show who owns its files."""
    return box.write("projects/proj-u/PROJECT.md", rec(entity_type="Project", project_id="proj-u")).parent


@arm("S-NAME-accept-unowned")
def name_accepted_unowned(box):
    """An accepted name in a project nobody can be shown to own stays accepted when the project
    moves to Archive. Control: under another name that carries the entries it is a new finding."""
    project = unowned_project(box)
    (project / "sample-vendor_example-client.md").write_text("x\n")
    r = box.sweep().says(1, "control:")
    expect(len(r.rows("FINDING")) == 1 and r.named("FINDING", kind="mixed"), f"{r.rows('FINDING')}")
    box.accept()
    expect(box.sweep().says(0, "accepted:").denom("baselined") == 1, "accepted")
    (box.root / "Archive").mkdir()
    project = project.rename(box.root / "Archive/proj-u")
    r = box.sweep().says(0, "archived:")
    expect(r.denom("baselined") == 1 and r.denom("new") == 0 and r.denom("baseline-stale") == 0,
           f"archived: {r.rows('DENOM')}")
    (project / "sample-vendor_example-client.md").rename(project / "example-client_sample-vendor.md")
    expect(box.sweep().says(1, "renamed:").denom("new") == 1, "renamed")


@arm("S-NAME-closed")
def name_in_a_closed_organization(box):
    """The names in a closed organization's files are read, against every other one's entries.
    Control: its own entry in a name there is nothing."""
    box.write("projects/_config/org-b.md", org("org-b", state="closed"))
    box.write("projects/proj-b/notes/example-client.md", "x\n")
    r = box.sweep().says(0, "control, its own:")
    expect(r.named("PARTITION", kind="closed", state="EVALUATED"), f"{r.rows('PARTITION')}")
    box.write("projects/proj-b/notes/sample-vendor.md", "x\n")
    r = box.sweep().says(1, "another's:")
    part = r.named("PARTITION", kind="closed")[0]
    found = r.named("FINDING", kind="crossing", confidence="high")
    expect(len(found) == len(r.rows("FINDING")) == 1 and part["new"] == "1"
           and found[0]["partition"] == part["partition"], f"{r.out!r}")


@arm("S-NAME-unplaceable")
def name_of_an_unplaceable_file(box):
    """The names of files nobody can be shown to own are read: one organization in a name is
    counted, and two in one name are a mixed finding. The files' texts say nothing."""
    project = unowned_project(box)

    def part(message, code):
        r = box.sweep().says(code, message)
        found = r.named("PARTITION", kind="unplaceable")[0]
        expect(len(r.rows("FINDING")) == int(found["new"]), f"{message} {r.rows('FINDING')}")
        return found["single"], found["new"]

    expect(part("control:", 0) == ("0", "0"), "control")
    (project / "sample-vendor.md").write_text("x\n")
    got = part("one organization:", 0)
    expect(got == ("1", "0"), f"one organization: {got}")
    (project / "sample-vendor_example-client.md").write_text("x\n")
    got = part("two in one name:", 1)
    expect(got == ("1", "1"), f"two in one name: {got}")


@arm("S-NAME-many")
def more_names_than_one_pass(box):
    """Names are matched a thousand at a time, and a finding in any pass is its own name's:
    --show prints that path. Here the partition has more names than two passes hold, and a name in
    each carries the entry."""
    folder = box.write("projects/proj-a/many/0000-example-client.md", "x\n").parent
    for n in range(1, 2200):
        name = f"{n:04d}-example-client.md" if n in (1300, 2199) else f"{n:04d}.md"
        (folder / name).write_text("x\n")
    r = box.sweep().says(1)
    with module(box) as mod:
        expect(2 * mod.NAMES_AT_ONCE < r.denom("walked"), f"control: {r.rows('DENOM')}")
    shown = []
    for finding in r.named("FINDING"):
        rc, out, err = box.terminal("--show", finding["id"])
        expect(rc == 0, f"exit {rc} {out!r} {err!r}")
        shown.append(out.splitlines()[0].split("  ")[-1])
    want = [f"projects/proj-a/many/{n:04d}-example-client.md" for n in (0, 1300, 2199)]
    expect(sorted(shown) == want, f"{sorted(shown)}")


@arm("S-NAME-last")
def last_name_of_a_pass(box):
    """The last name of a partition is read when it stands alone in its pass: as the only one there
    is, and as the one after a full pass. Control: in a pass that holds every name it is found too."""
    both = "work/sample-vendor_example-client.md"
    for x in "ab":
        box.write(f"projects/_config/org-{x}.md", org(f"org-{x}", owned=(both,)))
    box.write(both, "x\n")
    r = box.sweep().says(1, "the only name:")
    expect(r.named("PARTITION", kind="unplaceable", files=1, new=1)
           and [f["kind"] for f in r.named("FINDING")] == ["mixed"], f"the only name: {r.out!r}")
    (box.ws / both).unlink()
    box.write("projects/_config/org-b.md", org("org-b"))
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/org-a",)))    # walked last
    box.write("work/org-a/example-client.md", "x\n")
    with module(box) as mod:
        names = []
        real = mod.core().match_name

        def counted(path, needles, *a):
            names.append(path.split("/"))
            return real(path, needles, *a)

        with patched(mod.core(), "match_name", counted):
            inside(box, mod).says(1, "control:")
            size = next(len(n) for n in names if n[-1] == "example-client.md")
            for at_once, alone in ((size, False), (size - 1, True)):
                names.clear()
                with patched(mod, "NAMES_AT_ONCE", at_once):
                    r = inside(box, mod).says(1, f"{size} names, {at_once} to a pass:")
                expect((["example-client.md"] in names) == alone and len(r.rows("FINDING")) == 1,
                       f"{size} names, {at_once} to a pass: {names} {r.rows('FINDING')}")


@arm("S-NAME-not-text")
def name_of_a_file_not_read(box):
    """The name of a file whose inside is not searched is read: a binary, an Office file, a file over
    the size limit, and a PDF, one with no NUL byte in it too. Each is counted `not-text`. Control:
    the entry inside them is no finding."""
    inside_it = b"\n" + B_HIGH.encode() + b"\n"
    bodies = {"pdf": b"%PDF-1.7\n" + inside_it, "docx": b"PK\x03\x04\x14\0" + inside_it,
              "bin": b"\0" + inside_it, "txt": inside_it + b"x" * (8 * 1024 * 1024)}
    for kind, body in bodies.items():
        (box.root / f"proj-a/plain.{kind}").write_bytes(body)
    r = box.sweep().says(0, "control:")
    expect(r.denom("not-text") == 4, f"control: {r.rows('DENOM')}")
    for n, (kind, body) in enumerate(bodies.items(), 1):
        (box.root / f"proj-a/example-client-{n}.{kind}").write_bytes(body)
        r = box.sweep().says(1, f"{kind}:")
        expect(len(r.rows("FINDING")) == n and r.denom("not-text") == 4 + n, f"{kind}: {r.out!r}")


@arm("S-NOT-TEXT-pdf")
def pdf_after_blanks(box):
    """A PDF is not text when blanks, line breaks or a byte-order mark stand before its header
    either: the entry inside it is no finding, and the file is counted. Control: a text that names
    the header after a word, or that only starts with blanks, is read."""
    body = b"%PDF-1.7\n" + B_HIGH.encode() + b"\n"
    mark = b"\xef\xbb\xbf"
    heads = (b"", b" ", b"\n", b"\r\n\t ", mark, mark + b"\n", b"\n" + mark)
    for n, head in enumerate(heads, 1):
        (box.root / f"proj-a/plan-{n}.pdf").write_bytes(head + body)
        r = box.sweep().says(0, f"{head!r}:")
        expect(r.denom("not-text") == n, f"{head!r}: {r.rows('DENOM')}")
    for text in (b"on " + body, mark + b"\n " + B_HIGH.encode()):
        path = box.root / "proj-a/plan.md"
        path.write_bytes(text)
        r = box.sweep().says(1, f"control, {text!r}:")
        expect(r.denom("not-text") == len(heads), f"control, {text!r}: {r.rows('DENOM')}")


@arm("S-NAME-apart")
def name_and_text(box):
    """The entry in a file's name and the entry in its text are two findings, and no name's digest
    is a text's, whatever the text says. Neither is a plain digest of the path."""
    rel = "projects/proj-a/example-client.md"
    box.write(rel, f"{B_HIGH}\n")
    expect(len(box.sweep().says(1).rows("FINDING")) == 2, "the name and the text")
    neutral_page(box, f"{A_HIGH}\n")
    box.write("projects/_pmo/sample-vendor.md", rec(title="T", owner_org_id="neutral") + A_HIGH + "\n")
    box.write("projects/loose/sample-vendor-example-client.md", f"{A_HIGH}\n{B_HIGH}\n")
    with module(box) as mod:
        found = mod._derive(box.root, box.ws, mod.Home(box.home))
        places = [f for held in found.values() for _pid, f in held]
        want = Counter({("crossing", True): 1, ("crossing", False): 1, ("neutral-exposure", True): 1,
                        ("neutral-exposure", False): 2, ("mixed", True): 1, ("mixed", False): 1})
        expect(Counter((f.kind, not f.spans) for f in places) == want, f"{places}")
        expect(len({f.digest for f in places}) == len(places) == 7, "two findings under one digest")
        plain = {hashlib.sha256(text.encode()).hexdigest() for f in places
                 for text in (f.rel, Path(f.rel).name)}
        expect(not plain & {f.digest for f in places}, "a plain digest of a path")


@arm("S-NAME-show")
def name_shown(box):
    """--show prints the path of a name and says that the name carries the entry. It does not open
    the file. Nothing else prints the path or the name: not the report, and not the name or the
    content of any file in the sweep's own folder, the journal and the baseline among them.
    Control: --show prints both."""
    note = box.write("projects/proj-a/notes/Example-Client_plan.md", "a line of its own\n")
    box.write("projects/proj-a/example.client/plain.md", "x\n")
    r = box.sweep().says(1)
    shown = {}
    if os.geteuid() != 0:
        note.chmod(0)
    for finding in r.named("FINDING"):
        rc, out, err = box.terminal("--show", finding["id"])
        expect(rc == 0 and "the last name in this path carries the entry" in out
               and "a line of its own" not in out, f"exit {rc} {out!r} {err!r}")
        shown[out.splitlines()[0].split("  ")[-1]] = finding["id"]
    note.chmod(0o600)
    expect(set(shown) == {"projects/proj-a/notes/Example-Client_plan.md",
                          "projects/proj-a/example.client"}, f"{sorted(shown)}")
    box.accept()
    files = [p for p in box.home.rglob("*") if p.is_file()]
    expect(box.journal() and box.baseline() and len(files) >= 3, f"{files}")
    held = [r.out, r.err, box.sweep().says(0).out, *(p.name for p in files),
            *(p.read_bytes().decode("utf-8", "replace") for p in files)]
    leaks = [name for text in held for name in ("Example-Client", "example.client", "_plan", "proj-a")
             if name.lower() in text.lower()]
    expect(not leaks, f"printed or stored: {leaks}")


@arm("S-NAME-show-control")
def shown_name_is_printable(box):
    """--show prints a name's control characters as text, so a name cannot steer the operator's
    terminal or look like a second line. The names are a file's and a folder's."""
    box.write("projects/proj-a/notes/example-client \x1b[31mred\x07.md", "x\n")
    box.write("projects/proj-a/example-client\nFINDING\tline/plain.md", "x\n")
    r = box.sweep().says(1)
    shown = []
    for finding in r.named("FINDING"):
        rc, out, err = box.terminal("--show", finding["id"])
        expect(rc == 0 and not set(out) - {"\n"} - set(map(chr, range(32, 127))), f"{rc} {out!r} {err!r}")
        shown.append(out.splitlines()[0].split("  ")[-1])
    expect(sorted(shown) == ["projects/proj-a/example-client\\nFINDING\\tline",
                             "projects/proj-a/notes/example-client \\x1b[31mred\\x07.md"], f"{shown}")


# An accented letter as one character, and as a letter and an accent.
ACCENTED, SPLIT = (unicodedata.normalize(form, "Exámple Cliënt") for form in ("NFC", "NFD"))


def accents(box, listed, written) -> None:
    """`listed` is org-b's entry and `written` is what a text and a name of org-a hold: one finding
    each, and one when the list holds both spellings. Control: without the accents there is none."""
    entries = [("org-a", "high", A_HIGH), ("org-b", "high", listed)]
    plain = "".join(c for c in unicodedata.normalize("NFD", written) if not unicodedata.combining(c))

    def found(message):
        with module(box) as mod:
            r = inside(box, mod)
        low = unicodedata.normalize("NFD", r.out.lower())
        expect(SPLIT.lower() not in low, f"{message} the output holds the entry")
        return r.rc, len(r.rows("FINDING"))

    for listing in (entries, entries + [("org-b", "high", ACCENTED), ("org-b", "high", SPLIT)]):
        box.list(listing)
        for how, rel, text in (
                ("text", "projects/proj-a/notes/plan.md", "met {} today\n"),
                ("name", "projects/proj-a/notes/{}-plan.md", "x\n")):
            for value, want in ((plain, (0, 0)), (written, (1, 1))):
                path = box.write(rel.format(value.replace(" ", "_")), text.format(value))
                got = found(f"{how}, {value!a}:")
                expect(got == want, f"{how}, {value!a}, {len(listing)} entries: {got}, want {want}")
                path.unlink()


@arm("S-ACCENT-entry")
def accent_split_in_the_list(box):
    """An entry whose accents are characters of their own in the list is found where they are not,
    in a text and in a name."""
    accents(box, SPLIT, ACCENTED)


@arm("S-ACCENT-text")
def accent_split_in_the_files(box):
    """A text and a name whose accents are characters of their own carry the entry the list holds
    with accented letters."""
    accents(box, ACCENTED, SPLIT)


@arm("S-ACCENT-line")
def line_saved_again(box):
    """A finding keeps its id, and stays accepted, when its line is saved again in another case or
    with the accented letters around the entry stored the other way. Controls: the two spellings are
    different bytes, and a line that says something else is a new finding."""
    line = f"caf\u00e9 with {B_HIGH}\n"
    split = unicodedata.normalize("NFD", line)
    expect(split != line, "control: one spelling")
    note = box.write("projects/proj-a/notes/plan.md", line)
    fid = box.sweep().says(1, "control:").named("FINDING")[0]["id"]
    box.accept(fid)
    for how, text in (("split accents", split), ("capitals", line.upper()), ("both", split.upper())):
        note.write_text(text, encoding="utf-8")
        r = box.sweep().says(0, f"{how}:")
        expect(r.denom("baselined") == 1, f"{how}: {r.rows('DENOM')}")
    note.write_text(line.replace("caf", "gaf"), encoding="utf-8")
    r = box.sweep().says(1, "control, another line:")
    expect(fid not in {f["id"] for f in r.named("FINDING")}, "control, another line")


@arm("S-DOT")
def entry_with_a_dot(box):
    """A list whose first usable entry has a dot in it, such as a domain: the run's own control
    holds, and the entry is found with its dot, in a text and in a name. Control: with a hyphen or
    a space where the dot is, it is neither."""
    box.list([("org-a", "high", "vendor.example"), ("org-b", "high", "client.example")])
    for form, want in (("client-example", 0), ("client example", 0), ("client.example", 1)):
        for rel, text in (("notes/plan.md", f"write to desk@{form} today\n"), (f"notes/{form}.md", "x\n")):
            path = box.write(f"projects/proj-a/{rel}", text)
            with module(box) as mod:
                r = inside(box, mod).says(want, f"{form!r} in {rel}:")
            expect(r.has("CONTROL", "PASS", "-") and len(r.rows("FINDING")) == want,
                   f"{form!r} in {rel}: {r.out!r}")
            path.unlink()


@arm("S-NAME-control")
def name_control(box):
    """The run's own control proves the matcher for names too. When it finds nothing, or does not
    know that a hyphen is a space, the control fails and the run is not clean, though the matcher
    for text is whole."""
    box.write("projects/proj-a/example-client.md", "x\n")
    with module(box) as mod:
        expect(len(inside(box, mod).says(1).rows("FINDING")) == 1, "control: nothing found")
        lines = mod.core().match_lines
        for name, dead in (("finds nothing", lambda *a: []),
                           ("knows no hyphen", lambda path, *a: lines(path.split("/"), *a))):
            with patched(mod.core(), "match_name", dead):
                r = inside(box, mod).says(4, name)
            expect(r.has("CONTROL", "FAIL", "sensitivity") and r.has("NOT-EVALUATED", "control", "-"),
                   f"{name}: {r.out!r}")
        with patched(mod.core(), "match_name", lambda path, needles, *a: [
                mod.core().Hit(0, *needles[0])]):
            r = inside(box, mod)
        expect(r.has("CONTROL", "FAIL", "specificity"), f"finds everything: {r.rows('CONTROL')}")


@arm("S-NAME-slash")
def name_control_slash(box):
    """An entry no name can hold, one with a slash or with no word in it, does not fail the
    control."""
    box.list([("org-a", "high", "A/B Sample"), ("org-b", "high", "B/C Example"), ("org-b", "high", "...")])
    r = box.sweep().says(0)
    expect(r.has("CONTROL", "PASS", "-"), f"{r.rows('CONTROL')}")


@arm("S-NAME-deadline")
def name_deadline(box):
    """The deadline stops the names too. No file of the partition was read then, so all of them are
    counted and the run is not clean. A name found in time is still reported. Control: with time
    left, each of the four is."""
    for n in range(4):
        box.write(f"projects/proj-a/z-example-client-{n}.md", "x\n")
    with module(box) as mod:
        expect(len(inside(box, mod).says(1).rows("FINDING")) == 4, "control")
        clock, real = hand_clock(), mod.core().match_name

        def slow(*a):
            clock.now += mod.DEFAULT_BUDGET / 3
            return real(*a)

        with patched(mod, "NAMES_AT_ONCE", 1), patched(mod, "time", clock), \
                patched(mod.core(), "match_name", slow):
            r = inside(box, mod).says(1)
    expect(len(r.rows("FINDING")) == 1 and r.named("SCOPE", state="NOT-EVALUATED")
           and r.rows("NOT-EVALUATED") == [["deadline", str(r.denom("walked"))]]
           and r.denom("scanned") == 0, f"{r.out!r}")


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


@arm("S-J2")
def shown_is_not_accepted(box):
    """A finding the operator looked at, and somebody then added to the baseline by hand, is
    counted: a reveal is not an acceptance."""
    fid = planted(box)
    rc, _out, err = box.terminal("--show", fid)
    expect(rc == 0, f"show: exit {rc} {err!r}")
    with module(box) as mod:
        (pid, place), = mod._derive(box.root, box.ws, mod.Home(box.home))[fid]
    (box.home / f"{pid}.baseline").write_text(place.digest + "\n")
    r = box.sweep().says(0)
    expect(r.denom("baselined") == 1 and r.named("ACCESS", admitted=1, unjournaled=1),
           f"{r.rows('DENOM')} {r.rows('ACCESS')}")


@arm("S-J3")
def journal_first(box):
    """The journal line comes before the act: when it cannot be written nothing is shown and
    nothing is accepted."""
    fid = planted(box)
    (box.home / "access.log").mkdir()
    for flags in (("--show", fid), ("--accept", fid), ("--accept-current",)):
        rc, out, err = box.terminal(*flags)
        expect(rc == 3 and "class=baseline-home-unwritable" in err and out == "",
               f"{flags[0]}: exit {rc} {out!r} {err!r}")
        expect(box.baseline() == {}, f"{flags[0]}: accepted with no journal line")


@arm("S-HOME")
def home_not_created(box):
    """A home that cannot be created does not end the install or the update. Each script's own
    function runs under the script's own shell options, with only its loggers stubbed."""
    blocked = box.tmp / "blocked"
    blocked.write_text("a file where a folder should go\n")
    for script in ("docs/scripts/setup-workspace.sh", "update.sh"):
        text = re.search(r"^scaffold_organization_sweep_home\(\) \{\n.*?^\}$",
                         (REPO / script).read_text(encoding="utf-8"), re.S | re.M).group(0)
        proc = subprocess.run(
            ["/bin/bash", "-c", 'set -eu; . "$1"; info() { :; }; warn() { printf "WARN %s\\n" "$1"; }\n'
             'SOURCE_REPO="$2" WORKSPACE_ROOT="$3" CONFIG_ROOT="$HOME/.config/pmo-platform"\n'
             'DRY_RUN=0 ROLLBACK_OPS_FILE=/dev/null\n' + text +
             '\nscaffold_organization_sweep_home\nprintf "went on\\n"', "_",
             str(TOOLS_DIR.parent / "lib-instance-path.sh"), str(REPO), str(box.ws)],
            capture_output=True, text=True, env=box.env(XDG_STATE_HOME=str(blocked)))
        expect(proc.returncode == 0 and "WARN Could not create" in proc.stdout
               and proc.stdout.endswith("went on\n"),
               f"{script}: exit {proc.returncode} {proc.stdout!r} {proc.stderr!r}")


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
    for planted_leak in ("ORG-A", "example client", "sample_vendor", "neutral-page.md",
                         "proj-u/both.md"):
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


@arm("S-5-guide")
def guide_names_every_reason(box):
    """The operator's guide says what to do about every reason a part or a run was not evaluated,
    and about no other."""
    with module(box) as mod:
        part = re.search(r"NOT-EVALUATED\\treason=\(([a-z|-]+)\)", mod.GRAMMAR["PARTITION"]).group(1)
        want = set("|".join((mod._COUNTED, mod._STOPS, part, "dispatcher-stop")).split("|"))
    table = GUIDE.read_text(encoding="utf-8").split("| Reason | What it means |", 1)[1].split("\n\n", 1)[0]
    held = {token for line in table.splitlines()[2:] for token in
            re.findall(r"`([a-z-]+)`", line.split("|")[1])}
    expect(len(want) == 18 and held == want, f"missing {sorted(want - held)}, extra {sorted(held - want)}")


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

def without_files(mod, oid):
    """The module's survey, with the files of one organization dropped from it."""
    keep = mod.survey

    def without(*a, **kw):
        out = keep(*a, **kw)
        out.walked -= len(out.active[oid])
        out.active[oid] = []
        return out
    return without


@arm("S-7")
def zero_files(box):
    """An active organization with no file reads NOT-EVALUATED, never clean. Its own record is one
    of its files, so a real run seldom gets here (S-7-record); this arm drops them."""
    with module(box) as mod, patched(mod, "survey", without_files(mod, "org-b")):
        r = inside(box, mod).says(4)
    empty = r.named("PARTITION", kind="active", files=0)
    expect(len(empty) == 1 and empty[0]["state"] == "NOT-EVALUATED"
           and empty[0]["reason"] == "zero-files", f"{r.rows('PARTITION')}")
    expect(r.named("SCOPE", state="NOT-EVALUATED") and not r.rows("NOT-EVALUATED"), f"{r.out!r}")


@arm("S-7-record")
def organization_with_nothing_keyed_to_it(box):
    """An organization nothing is keyed to is read, and not zero-files: its own record is one of its
    files, and so are a Person record in it and a copy the harness left of one. A project that names
    no owner is in the CONFIG count instead. When the record is a link, which the walk does not follow, the organization has no
    file and reads zero-files."""
    record = box.write("projects/_config/org-c.md", org("org-c"))
    unowned_project(box)
    with module(box) as mod:
        name = mod.partition_id(mod.Home(box.home).key, "org-c")

        def part(code, message):
            r = inside(box, mod).says(code, message)
            row, = (p for p in r.named("PARTITION") if p["partition"] == name)
            return row["state"], row["reason"], row["files"], sum(int(c["files"]) for c in r.named("CONFIG"))

        got = part(0, "the record alone:")
        expect(got == ("EVALUATED", "-", "1", 1), f"the record alone: {got}")
        person = box.write("projects/_pmo/people/person-c.md",
                           rec(entity_type="Person", person_id="person-c", owner_org_id="org-c"))
        got = part(0, "with a Person record:")
        expect(got == ("EVALUATED", "-", "2", 1), f"with a Person record: {got}")
        copy = box.write("projects/_pmo/people/.person-c.md.pre-migration-20260101T000000Z-0a1b2c",
                         rec(entity_type="Person", person_id="person-c"))
        got = part(0, "with the harness's copy of it:")
        expect(got == ("EVALUATED", "-", "3", 1), f"with the harness's copy of it: {got}")
        copy.unlink()
        person.unlink()
        record.symlink_to(record.rename(box.tmp / "org-c.md"))
        got = part(4, "the record a link:")
        expect(got == ("NOT-EVALUATED", "zero-files", "0", 1), f"the record a link: {got}")


@arm("S-7-set")
def empty_scan_set(box):
    """A list with one organization's entries leaves that organization nothing to be checked for:
    NOT-EVALUATED, never clean."""
    box.list([e for e in ENTRIES if e[0] == "org-b" and e[2] != SHARED])
    r = box.sweep().says(4)
    expect(len(r.named("PARTITION", kind="active", reason="empty-scan-set")) == 1,
           f"{r.rows('PARTITION')}")


def beside_an_own_entry(box, own, theirs):
    """The run on org-a's file that names org-b's entry `theirs`, where `own` is an entry of org-a.
    org-b has a second entry, in a second file of org-a's, so that a run always has one to find: it
    holds neither own entry, not even as letters."""
    other = "Second Retail"
    expect(own.lower() not in other.lower(), "control: the second entry")
    box.list([("org-a", "high", own), ("org-b", "high", theirs), ("org-b", "high", other)])
    box.write("projects/proj-a/notes/control.md", f"with {other}\n")
    box.write("projects/proj-a/notes/plan.md", f"with {theirs}\n")
    r = box.sweep().says(1, "control:")
    expect({f["kind"] for f in r.named("FINDING")} == {"crossing"}, f"control: {r.rows('FINDING')}")
    return r


@arm("S-7-letters")
def own_entry_only_letters_of_theirs(box):
    """An own entry whose letters only happen to stand inside another organization's entry does not
    take that entry out of what the organization's files are searched for."""
    r = beside_an_own_entry(box, "AM", "Kite Example Holdings")
    expect(len(r.rows("FINDING")) == 2, f"{r.rows('FINDING')}")


@arm("S-7-words")
def own_entry_whole_words_of_theirs(box):
    """An own entry that stands as whole words inside another organization's entry makes that entry
    a shared one: it is no finding in the organization's own files."""
    r = beside_an_own_entry(box, "Kite", "Kite Holdings")
    expect(len(r.rows("FINDING")) == 1, f"{r.rows('FINDING')}")


def employer_and_own(box) -> None:
    """An employer with one entry, beside the operator's own organization, which has none."""
    box.write("projects/_config/org-a.md", org("org-a", relationship="employer", protection=[A_HIGH]))
    box.write("projects/_config/org-b.md", org("org-b", relationship="self"))
    box.list([("org-a", "high", A_HIGH), ("neutral", "high", "No One")])


@arm("S-7-own")
def own_organization_without_entries(box):
    """An employer beside the operator's own organization, which has no entry: the employer's files
    have nothing to be checked for, and the run is a clean one that says so. Its files are read and
    counted all the same, one with no file still reads zero-files, and the operator's own files are
    checked for the employer's entry."""
    box.sweep().says(0, "control:")
    employer_and_own(box)
    r = box.sweep().says(0, "nothing missing:")
    quiet = r.named("PARTITION", reason="no-entries")
    expect(len(quiet) == 1 and quiet[0]["state"] == "EVALUATED" and quiet[0]["kind"] == "active"
           and int(quiet[0]["files"]) == 4 and quiet[0]["set-high"] == "0",
           f"{r.rows('PARTITION')}")
    expect(r.named("SCOPE", state="EVALUATED") and r.has("CONTROL", "PASS", "-")
           and r.denom("scanned") == r.denom("walked") == 8, f"{r.out!r}")
    note = box.write("projects/proj-b/notes/old.md", f"met {A_HIGH}\n")
    r = box.sweep().says(1, "the employer's entry in the operator's own file:")
    expect(r.named("FINDING", kind="crossing") and r.named("PARTITION", reason="no-entries"),
           f"{r.out!r}")
    note.unlink()
    with module(box) as mod:
        with patched(mod, "survey", without_files(mod, "org-a")):
            r = inside(box, mod).says(4, "with no file:")
    expect(r.named("PARTITION", kind="active", reason="zero-files", files=0)
           and not r.named("PARTITION", reason="no-entries"), f"{r.rows('PARTITION')}")


@arm("S-7-own-not")
def missing_entries(box):
    """Every other way to have nothing to check for reads NOT-EVALUATED empty-scan-set: another
    organization should have an entry and has none, or has one the list does not hold, or may have
    one because its record does not say whose organization it is, or is only named somewhere, or all
    the entries are shared. Control before each: the clean pair of S-7-own. A module of the
    generator's that is missing is a broken run, not a missing entry."""
    config = box.root / "_config"

    def record(oid, **kv):
        return lambda: box.write(f"projects/_config/{oid}.md", org(oid, **kv))

    def names_another(how):
        box.needles.write_text(box.needles.read_text() + how)

    cases = {
        "a client with no entry": record("org-b", relationship="client"),
        "no relationship": record("org-b"),
        "an entry the list lacks": record("org-b", relationship="self", protection=[B_HIGH]),
        "an entry of the one it replaced, which the list lacks": lambda: (
            record("org-b", relationship="self", supersedes="org-c")(),
            record("org-c", state="archived", relationship="self", protection=[B_HIGH])()),
        "a third one, a client": record("org-c", relationship="client"),
        "a third one, a closed client": record("org-c", state="closed", relationship="client"),
        "a page that names another": lambda: box.write(
            "projects/_config/port-c.md", rec(entity_type="Portfolio", portfolio_id="port-c",
                                              lifecycle_state="active", owner_org_id="org-c")),
        "a header that names another": lambda: names_another(
            "# protection: organization=org-c confidence=high\n"),
        "all of them shared": lambda: box.list([("org-a", "high", SHARED), ("org-b", "high", SHARED)]),
        "the employer has none": lambda: (
            record("org-a", relationship="employer")(), box.list([("org-b", "high", B_HIGH)])),
    }
    with module(box) as mod:
        for name, change in cases.items():
            employer_and_own(box)
            for extra in ("org-c.md", "port-c.md"):
                with contextlib.suppress(FileNotFoundError):
                    (config / extra).unlink()
            inside(box, mod).says(0, f"control, before {name}:")
            change()
            r = inside(box, mod).says(4, f"{name}:")
            expect(r.named("PARTITION", state="NOT-EVALUATED", reason="empty-scan-set")
                   and not r.named("PARTITION", reason="no-entries"), f"{name}: {r.out!r}")
        employer_and_own(box)

        def broken(*a, **kw):
            raise OSError(errno.EIO, "cannot read")

        records = mod._load("../generate-protection-needles.py")
        with patched(records, "read_records_full", broken):
            r = inside(box, mod).says(4, "records that cannot be read:")
        expect(r.named("PARTITION", reason="empty-scan-set"), f"{r.rows('PARTITION')}")

        def missing():
            raise records.InputFailure("resolver")

        with patched(records, "_load_dependencies", missing):
            try:
                got = inside(box, mod).rc
            except mod.SweepError as exc:
                got = (exc.token, exc.code)
        expect(got == ("dependency", 3), f"a missing module: {got}")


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


def broken_header(box, line="# protection: organization=Org-C confidence=high") -> None:
    """A block whose header line is not well formed, after the ones that are."""
    with open(box.needles, "a", encoding="utf-8") as handle:
        handle.write(f"{line}\nPlaceholder Partner\n")


@arm("S-8-malformed")
def malformed_header(box):
    """A header line of the list that is not well formed: the run is never clean, and says why.
    The well-formed blocks are still searched, so a finding in them is reported, and the operator
    can show and accept it. Control: the list without that line gives a clean run."""
    whole = box.needles.read_text()
    box.sweep().says(0, "control:")
    for line in ("# protection: organization=Org-C confidence=high",
                 "# protection: organization=org-c", "#protection: organization=org-c confidence=high",
                 "# Protection: organization=org-c confidence=high",
                 "# organization=org-c confidence=high"):
        box.needles.write_text(whole)
        broken_header(box, line)
        r = box.sweep()
        unread(r, "list-malformed", "-", f"{line!r}:")
        expect(len(r.named("PARTITION", state="EVALUATED")) == 4 and r.has("CONTROL", "PASS", "-"),
               f"the other blocks were not searched: {r.out!r}")
    fid = planted(box)
    r = box.sweep().says(1, "with a finding:")
    expect(r.has("NOT-EVALUATED", "list-malformed", "-") and r.named("SCOPE", state="NOT-EVALUATED"),
           f"{r.out!r}")
    box.accept(fid)
    unread(box.sweep(), "list-malformed", "-", "with the finding accepted:")
    box.write("projects/proj-b/notes/old.md", f"met {A_HIGH}\n")
    box.write("projects/proj-a/notes/old.md", f"with {B_HIGH}\n")
    box.write("projects/Transcripts/staged.md", f"{A_HIGH}\n{B_HIGH}\n")
    r = box.sweep().says(1, "with a finding in every pass:")
    expect(sorted(f["kind"] for f in r.named("FINDING")) == ["crossing", "crossing", "mixed"]
           and len({f["partition"] for f in r.named("FINDING")}) == 3
           and r.has("NOT-EVALUATED", "list-malformed", "-"), f"a finding in every pass: {r.out!r}")
    (box.root / "Transcripts/staged.md").unlink()
    box.needles.write_text("")
    broken_header(box)
    r = box.sweep()
    unread(r, "list-malformed", "-", "no other header:")
    expect(not r.rows("CONTROL"), "a control row with nothing to match")
    box.write("projects/proj-a/notes/old.md", "x\n")
    box.write("projects/proj-b/notes/old.md", f"{B_HIGH}\n")
    box.list([("org-a", "high", A_HIGH), ("org-a", "high", B_HIGH)])
    box.sweep().says(1, "control, the entry of the block above:")
    box.needles.write_text(f"# protection: organization=org-a confidence=high\n{A_HIGH}\n"
                           f"# organization=org-b confidence=high\n{B_HIGH}\n")
    r = box.sweep()
    unread(r, "list-malformed", "-", "an entry below the line is not the block above's:")
    expect(not r.rows("FINDING"), f"{r.rows('FINDING')}")


@arm("S-8-unreadable")
def unreadable_list(box):
    """A list that is there and cannot be read is `list-unreadable`, whatever the cause: the account
    may not read it, a folder or a link that leads nowhere stands in its place, or it is not plain
    text. After what the guide says to do about each, the run is evaluated again, and the generator
    can write the list again."""
    for oid, value in (("org-a", A_HIGH), ("org-b", B_HIGH)):
        box.write(f"projects/_config/{oid}.md", org(oid, relationship="client", protection=[value]))
    needles = box.needles

    def generate():
        proc = subprocess.run([sys.executable, str(GENERATOR), "--workspace-root", str(box.ws),
                               "--apply"], capture_output=True, text=True, env=box.env(),
                              cwd=box.tmp, stdin=subprocess.DEVNULL, timeout=300)
        expect(proc.returncode == 0 and needles.is_file(), f"generate: {proc.stdout!r} {proc.stderr!r}")

    def save_again(data):
        needles.write_text(data.replace("\0", ""), encoding="utf-8")

    needles.unlink()
    generate()
    box.sweep().says(0, "control:")
    text = needles.read_text(encoding="utf-8")
    causes = {
        "not readable": (lambda: needles.chmod(0), lambda: needles.chmod(0o600)),
        "a folder": (lambda: (needles.unlink(), needles.mkdir()),
                     lambda: (needles.rename(box.tmp / "folder"), generate())),
        "a dead link": (lambda: dead_link(needles), lambda: (needles.unlink(), generate())),
        "a dead link, the list put in its place": (
            lambda: dead_link(needles),
            lambda: (needles.unlink(), needles.write_text(text, encoding="utf-8"))),
        "a NUL character": (lambda: needles.write_text(text + "\0\n", encoding="utf-8"),
                            lambda: save_again(needles.read_text(encoding="utf-8"))),
        "UTF-16": (lambda: needles.write_text(text, encoding="utf-16"),
                   lambda: save_again(needles.read_text(encoding="utf-16"))),
    }
    for cause, (harm, remedy) in causes.items():
        if cause == "not readable" and os.geteuid() == 0:
            continue
        harm()
        try:
            r = box.sweep()
        finally:
            if cause == "not readable":
                needles.chmod(0o600)
        unread(r, "list-unreadable", "-", f"{cause}:")
        remedy()
        r = box.sweep().says(0, f"{cause}, remedied:")
        expect(r.named("SCOPE", state="EVALUATED"), f"{cause}, remedied: {r.rows('SCOPE')}")
        generate()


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
    """The run resolver cannot run: the records are counted without it. Two stop the run, whether
    they are two organizations, one that was renamed, or a good record and a damaged one. One is
    one unchanged run, unless the list names another organization."""
    with module(box) as mod:
        def broken(root, **kw):
            raise RuntimeError("cannot run")

        def inert(message):
            r = inside(box, mod).says(5, message)
            expect(r.named("SCOPE", state="INERT"), f"{message} {r.out!r}")

        with patched(mod.runs(), "resolve_run", broken):
            r = inside(box, mod)
            expect(r.rc == 4 and r.has("NOT-EVALUATED", "dispatcher-stop:cannot-run", "-"),
                   f"two records: exit {r.rc} {r.out!r}")
            for name, record in (("renamed", org("org-b", supersedes="org-a")), ("damaged", "")):
                box.write("projects/_config/org-b.md", record)
                withheld(inside(box, mod), "dispatcher-stop:cannot-run", f"{name}:")
            one_organization(box)
            inert("one:")
            box.list([("org-a", "high", A_HIGH), ("org-b", "high", B_HIGH)])
            withheld(inside(box, mod), "dispatcher-stop:cannot-run", "one, and another on the list:")


@arm("S-15-owned")
def owned_paths_error(box):
    """An owned path the records may not hold stops the run by name."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("../elsewhere",)))
    r = box.sweep().says(4)
    expect(r.has("NOT-EVALUATED", "owned-paths", "-") and not r.rows("PARTITION"), f"{r.out!r}")


def one_organization(box) -> None:
    """One organization with its own list and keys: nothing shows the second one any more."""
    box.list([("org-a", "high", A_HIGH), ("org-a", "fuzzy", A_FUZZY)])
    for page in ("org-b.md", "port-b/portfolio-record.md"):
        with contextlib.suppress(FileNotFoundError):
            (box.root / "_config" / page).unlink()


@arm("S-16")
def inert(box):
    """One organization, and nothing that shows another: INERT, exit 5, and nothing is walked."""
    one_organization(box)
    with module(box) as mod:
        def never(*a, **kw):
            raise Failed("walked below two organizations")

        with patched(mod, "survey", never):
            inside(box, mod).says(5)
    r = box.sweep().says(5)
    expect(r.named("SCOPE", state="INERT", organizations=1, partitions=0), f"{r.out!r}")


@arm("S-16-shown")
def another_is_shown(box):
    """One record, and something else shows another organization: a header of the list, with or
    without an entry under it, the owner a portfolio names, or an id on a page of any type. The
    number is then unknown, so the run is not evaluated and nothing is walked. It is the answer the
    guards act on, taken from the scan core. The list is the workspace's own, whatever list the
    caller's environment names. Control before each: INERT."""
    config = box.root / "_config"
    both = [("org-a", "high", A_HIGH), ("org-b", "high", B_HIGH)]

    def bare_header():
        with open(box.needles, "a", encoding="utf-8") as handle:
            handle.write("# protection: organization=org-b confidence=high\n")

    cases = {
        "a header of the list": lambda: box.list(both),
        "a header with no entry": bare_header,
        "a portfolio's owner": lambda: box.write("projects/_config/page.md", rec(
            entity_type="Portfolio", portfolio_id="page", lifecycle_state="active",
            owner_org_id="org-b")),
        "an id on another page": lambda: box.write("projects/_config/page.md", rec(
            entity_type="System", organization_id="org-b")),
    }
    for name, change in cases.items():
        one_organization(box)
        with contextlib.suppress(FileNotFoundError):
            (config / "page.md").unlink()
        box.sweep().says(5, f"control, before {name}:")
        change()
        withheld(box.sweep(), "organization-records", f"{name}:")
    one_organization(box)
    (config / "page.md").unlink()
    elsewhere = box.tmp / "another-list.txt"
    elsewhere.write_text(box.needles.read_text(), encoding="utf-8")
    box.list(both)
    withheld(box.sweep(PMO_LOCALIZED_NEEDLES=str(elsewhere)), "organization-records",
             "the environment's list names one:")
    (config / "org-a.md").unlink()
    (config / "port-a/portfolio-record.md").unlink()
    withheld(box.sweep(), "organization-records", "no record, and two on the list:")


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


# What cannot be read. Only "not found" and "not a directory" say that something is gone.
UNREADABLE = (errno.EACCES, errno.EIO, errno.ETIMEDOUT, errno.EMFILE)
GONE = (errno.ENOENT, errno.ENOTDIR)


@arm("S-R1")
def unread_entry(box):
    """A directory entry whose kind cannot be read is counted unread, once, under any roots that
    share it. Control: the same file is a finding."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/proj-a/notes",)))
    note = box.write("projects/proj-a/notes/old.md", f"{B_HIGH}\n")
    with module(box) as mod:
        inside(box, mod).says(1, "control:")
        for code in UNREADABLE:
            with patched(mod.os, "lstat", failing(os.lstat, note, code)):
                r = inside(box, mod)
            unread(r, "file-unreadable", 1, errno.errorcode[code])


def owned_repo(box) -> Path:
    """An organization's own git repository, with a clean file that git tracks."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/org-a",)))
    box.write("work/org-a/repo/top.md", "x\n")
    repo = box.ws / "work/org-a/repo"
    git(repo, "init", "-q")
    git(repo, "add", "top.md")
    return repo


@arm("S-R2")
def git_leaves_something_out(box):
    """git can leave files out, exit 0 and say so on stderr alone. Whatever it says there counts
    the tree unread, and the files it did name are still read. Control: silent, the same tree
    gives the finding."""
    owned_repo(box)
    box.write("work/org-a/repo/deep/brief.md", f"{B_HIGH}\n")
    with module(box) as mod:
        whole = inside(box, mod).says(1, "control:")
        real, told = mod.subprocess.run, []

        def git_says(drop):
            def run(argv, **kw):
                proc = real(argv, **kw)
                if argv[0] == "git":
                    told.append(kw["env"].get("LC_ALL"))
                    proc.stdout = proc.stdout.replace(drop, b"")
                    proc.stderr = b"warning: something was left out\n"
                return proc
            return run

        with patched(mod.subprocess, "run", git_says(b"deep/brief.md\0")):
            r = inside(box, mod)
        unread(r, "git-tree-unreadable", 1, "a file left out:")
        expect(r.denom("scanned") == whole.denom("scanned") - 1, "the files git named were not read")
        with patched(mod.subprocess, "run", git_says(b"")):
            r = inside(box, mod).says(1, "every file named:")
        expect(r.has("NOT-EVALUATED", "git-tree-unreadable", "1") and len(r.rows("FINDING")) == 1
               and r.named("SCOPE", state="NOT-EVALUATED"), f"{r.out!r}")
    expect(set(told) == {"C"}, f"git ran in the caller's language: {told}")


@arm("S-R3")
def unread_file(box):
    """A file that cannot be opened, whatever the error, or that is no longer a regular file, is
    counted unread. Controls: the same file is a finding, and one that is gone is no failure."""
    note = box.write("projects/proj-a/notes/old.txt", f"{B_HIGH}\n")
    with module(box) as mod:
        inside(box, mod).says(1, "control:")
        for code in UNREADABLE + (errno.ELOOP, errno.EDEADLK):
            with patched(mod.os, "open", failing(os.open, note, code)):
                r = inside(box, mod)
            unread(r, "file-unreadable", 1, errno.errorcode[code])
        for code in GONE:
            with patched(mod.os, "open", failing(os.open, note, code)):
                r = inside(box, mod).says(0, errno.errorcode[code])
            expect(not r.rows("NOT-EVALUATED"), f"gone: {r.rows('NOT-EVALUATED')}")
        real = os.open

        def becoming(make):
            def call(path, *a, **kw):
                if os.fspath(path) == str(note):
                    note.unlink()
                    make()
                return real(path, *a, **kw)
            return call

        for name, make, undo in (("a folder", note.mkdir, note.rmdir),
                                 ("a symlink", lambda: note.symlink_to(box.home), note.unlink),
                                 ("a pipe", lambda: os.mkfifo(note), note.unlink)):
            with patched(mod.os, "open", becoming(make)):
                r = inside(box, mod)
            undo()
            note.write_text(f"{B_HIGH}\n")
            unread(r, "file-unreadable", 1, f"replaced by {name}:")


@arm("S-R4")
def unreachable_root(box):
    """An owned folder that cannot be reached is counted unread; only one that is not there reads
    absent. Control: reached, it gives the finding."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/org-a",)))
    folder = box.write("work/org-a/brief.md", f"{B_HIGH}\n").parent
    with module(box) as mod:
        inside(box, mod).says(1, "control:")
        for code in UNREADABLE:
            with patched(mod.os, "stat", failing(os.stat, folder, code)):
                r = inside(box, mod)
            unread(r, "folder-unreadable", 1, errno.errorcode[code])
            expect(r.has("RESIDUAL", "owned-path-absent", "roots=0"), f"{r.rows('RESIDUAL')}")
        for code in GONE:
            with patched(mod.os, "stat", failing(os.stat, folder, code)):
                r = inside(box, mod).says(0, errno.errorcode[code])
            expect(r.has("RESIDUAL", "owned-path-absent", "roots=1"), f"{r.rows('RESIDUAL')}")


@arm("S-R5")
def unplaced_file(box):
    """A file the path resolver cannot resolve is gone only when it is not there any more;
    otherwise it is a placement error. Control: resolved, it is a finding."""
    note = box.write("projects/proj-a/notes/old.md", f"{B_HIGH}\n")
    with module(box) as mod:
        inside(box, mod).says(1, "control:")
        rpo, asked = mod.paths(), []

        def lost(path, **kw):
            if os.fspath(path) == str(note):
                asked.append(path)
                raise rpo.ResolverPathError("path")
            return real(path, **kw)

        with patched(rpo, "resolve_path", lost) as real:
            unread(inside(box, mod), "placement-error", 1, "still there:")
            look = os.lstat                            # it fails only once the resolver has

            def later(path, *a, **kw):
                return (failing(look, note, errno.EACCES) if asked else look)(path, *a, **kw)

            asked.clear()
            with patched(mod.os, "lstat", later):
                unread(inside(box, mod), "placement-error", 1, "not to be seen:")
            asked.clear()
            note.unlink()
            note.write_text("x\n")
            hide = mod._place

            def gone(out, mine, path, roots):
                if path == str(note):
                    note.unlink()
                return hide(out, mine, path, roots)

            with patched(mod, "_place", gone):
                r = inside(box, mod).says(0, "gone:")
    expect(r.denom("vanished") == 1 and asked, f"gone: {r.rows('DENOM')}")


@arm("S-R6")
def locked_folder(box):
    """On a real file system: an owned folder that can be listed and not entered, and one that
    cannot be reached at all. Control: open, it gives the finding."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/up/org-a",)))
    folder = box.write("work/up/org-a/brief.md", f"{B_HIGH}\n").parent
    box.sweep().says(1, "control:")
    if os.geteuid() == 0:
        return
    unread(box.locked(folder, 0o444), "file-unreadable", 1, "listed, not entered:")
    unread(box.locked(folder.parent, 0), "folder-unreadable", 1, "not reached:")


@arm("S-R7")
def locked_tracked(box):
    """On a real file system: a repository's tracked file in a folder that cannot be entered."""
    repo = owned_repo(box)
    folder = box.write("work/org-a/repo/deep/brief.md", f"{B_HIGH}\n").parent
    git(repo, "add", "deep/brief.md")
    box.sweep().says(1, "control:")
    if os.geteuid() == 0:
        return
    for mode in (0o444, 0):
        unread(box.locked(folder, mode), "file-unreadable", 1, f"mode {mode:o}:")


@arm("S-R8")
def locked_untracked(box):
    """The same folder with an untracked file alone. git never names that file, so nothing but
    what git says tells the run that something was left out."""
    owned_repo(box)
    folder = box.write("work/org-a/repo/deep/brief.md", f"{B_HIGH}\n").parent
    box.sweep().says(1, "control:")
    if os.geteuid() == 0:
        return
    for mode in (0, 0o311):
        r = box.locked(folder, mode)
        unread(r, "git-tree-unreadable", 1, f"mode {mode:o}:")
        expect(len(r.rows("NOT-EVALUATED")) == 1, f"{r.rows('NOT-EVALUATED')}")


def withheld(r, reason, message) -> None:
    """The run stopped before any file was placed, and did not say that nothing is to compare."""
    r.says(4, message)
    expect(r.has("NOT-EVALUATED", reason, "-") and not r.rows("PARTITION")
           and r.named("SCOPE", state="NOT-EVALUATED"), f"{message} {r.out!r}")


@arm("S-R9")
def unread_record(box):
    """Inert means that no file may be a second organization's record. One that cannot be read may
    be, whatever it is called: a record is found by its type, not by its name. Nothing else shows the
    second organization here. Controls: read, the workspace has two and gives the finding, under
    each name; and beside the one record a readable page of that name is nothing, and neither is
    an unreadable file where no record is read."""
    one_organization(box)
    record = box.write("projects/_config/org-b.md", org("org-b", owned=("work/org-b",)))
    box.write("work/org-b/brief.md", f"{A_HIGH}\n")
    with module(box) as mod:
        for name, reason in (("org-b.md", "dispatcher-stop:2"),
                             ("Organization B.md", "organization-records")):
            record = record.rename(record.with_name(name))
            inside(box, mod).says(1, f"control, {name}:")
            for code in UNREADABLE:
                with patched(io, "open", failing(io.open, record, code)):
                    withheld(inside(box, mod), reason, f"{name}, {errno.errorcode[code]}:")
        body = record.read_text()
        record.write_text("a page\n")
        inside(box, mod).says(5, "control, a page:")
        hidden = record.rename(record.with_name(".page.md"))
        with patched(io, "open", failing(io.open, hidden, errno.EACCES)):
            inside(box, mod).says(5, "control, where no record is read:")
        hidden.unlink()
        record.symlink_to(box.tmp / "not-there.md")
        withheld(inside(box, mod), "organization-records", "a dead link:")
        record.unlink()
    inner = box.write("projects/_config/org-b/record.md", body).parent
    box.sweep().says(1, "control, a folder down:")
    if os.geteuid() != 0:
        withheld(box.locked(inner, 0), "dispatcher-stop:2", "its own folder:")


def retyped(value):
    return lambda record: record.write_text(
        record.read_text().replace("entity_type: Organization\n", f"entity_type: {value}\n"))


def refield(old, new):
    return lambda record: record.write_text(record.read_text().replace(old, new))


def beside(**files):
    """More Organization records beside the two: {id: the one it supersedes}. The last word on an
    id is its file, so one already there is written again."""
    return lambda record: [
        record.with_name(f"org-{x}.md").write_text(org(f"org-{x}", supersedes=old))
        for x, old in files.items()]


def dead_link(path) -> None:
    path.rename(path.with_name("moved-away"))
    path.symlink_to(path.with_name("nowhere"))


# The write-back contract's § 8.1, form by form. Beside one readable organization, the second
# one's record is damaged. {name: damage}
DAMAGED = {
    "other-case": retyped("organization"),
    "spelling": retyped("Organisation"),
    "quotes": retyped('"Organization"  # the client'),
    "comment": retyped("Organization  # the client"),
    "no-type": refield("entity_type: Organization\n", ""),
    "leading-line": lambda record: record.write_text("\n" + record.read_text()),
    "byte-order-mark": lambda record: record.write_text("\ufeff" + record.read_text()),
    "empty": lambda record: record.write_text(""),
    "two-byte": lambda record: record.write_text(record.read_text(), encoding="utf-16"),
    "locked-record": lambda record: record.chmod(0),
    "dead-link": dead_link,
    "composed": lambda record: record.rename(record.with_name("PORTFOLIO.md")),
    "no-id": refield("organization_id: org-b\n", ""),
    "bad-id": refield("organization_id: org-b\n", "organization_id: Org B\n"),
    "neutral-id": refield("organization_id: org-b\n", "organization_id: neutral\n"),
    "state": refield("lifecycle_state: active", "lifecycle_state: retired"),
    "lost-edge": beside(b="org-z"),
    "own-edge": beside(b="org-b"),
    "one-id-twice": refield("organization_id: org-b\n", "organization_id: org-a\n"),
    "fork": beside(b="org-a", c="org-a"),
    "cycle": beside(a="org-b", b="org-a"),
    "locked-folder": lambda record: record.parent.chmod(0),
    "dead-folder": lambda record: dead_link(record.parent),
    "file-for-folder": lambda record: (record.parent.rename(record.parent.with_name("moved-away")),
                                       record.parent.write_text("x\n")),
}


@contextlib.contextmanager
def damage(box, name, record):
    """The damage done to one record, and after the run the modes that were changed put back."""
    modes = [(p, stat.S_IMODE(p.stat().st_mode)) for p in (record.parent, record)]
    try:
        DAMAGED[name](record)
        yield
    finally:
        if name.startswith("locked"):
            for path, mode in modes:
                path.chmod(mode)


def damaged_record(name):
    def check(box):
        """With its second record damaged the workspace may still hold two organizations: never
        inert. Control: whole, it holds two and gives the finding."""
        planted(box)
        box.sweep().says(1, "control:")
        if name.startswith("locked") and os.geteuid() == 0:
            return
        with damage(box, name, box.root / "_config/org-b.md"):
            r = box.run()
        box.redacted(r.out + r.err)
        withheld(r, "dispatcher-stop:2", f"{name}:")
    return check


for _name in DAMAGED:
    arm(f"S-16-{_name}")(damaged_record(_name))


@arm("S-16-type")
def damaged_type_alone(box):
    """Beside one good record, a page whose type is the Organization type with a stray quote, a
    typographic quote or an s may be a second record, and nothing else shows one: never inert.
    Control: a page of another type there is nothing."""
    one_organization(box)
    for value in ('Organization"', "\u201cOrganization\u201d", "Organizations"):
        box.write("projects/_config/page.md", rec(entity_type="System", title="T"))
        box.sweep().says(5, f"control, before {value!a}:")
        box.write("projects/_config/page.md", rec(entity_type=value, title="T"))
        withheld(box.sweep(), "dispatcher-stop:2", f"{value!a}:")


@arm("S-15-third")
def third_record(box):
    """Two organizations are readable and a third one's record is damaged: the run stops, as every
    other reader does, and is not a clean one. Under a name the record reader does not suspect, one
    that cannot be read is counted by the walk: the run goes on and is not clean either. Control:
    whole, the crossing in the third one's own folder is found."""
    record = box.write("projects/_config/org-c.md", org("org-c", owned=("work/org-c",)))
    box.write("work/org-c/brief.md", f"{B_HIGH}\n")
    box.sweep().says(1, "control:")
    whole = record.read_text()
    for name in ("leading-line", "empty", "spelling"):
        DAMAGED[name](record)
        withheld(box.sweep(), "dispatcher-stop:2", f"{name}:")
        record.write_text(whole)
    if os.geteuid() != 0:
        record = record.rename(record.with_name("Organization C.md"))
        box.sweep().says(1, "control, renamed:")
        unread(box.locked(record, 0), "file-unreadable", "1", "renamed, and not readable:")


@arm("S-16-inert")
def still_inert(box):
    """Nothing to compare stays inert. One organization: alone, renamed so that it has two
    records, with both its names on the list, beside the empty files an install keeps there,
    beside notes with text whatever they are called, beside copies where no record is read, with
    no list or one that cannot be read, and with its only record damaged. None. Two empty files
    that carry a record's usual name are not nothing."""
    def inert(message, count=1):
        r = box.sweep().says(5, message)
        expect(r.named("SCOPE", state="INERT", organizations=count, partitions=0),
               f"{message} {r.out!r}")

    config = box.root / "_config"
    one_organization(box)
    inert("one:")
    box.write("projects/_config/org-c.md", org("org-c", supersedes="org-a"))
    inert("renamed:")
    box.list([("org-a", "high", A_HIGH), ("org-c", "high", A_HIGH)])
    inert("renamed, with both names on the list:")
    (config / "org-c.md").unlink()
    box.needles.write_bytes(b"# protection: organization=org-b confidence=high\n\0")
    inert("a list that cannot be read:")
    box.needles.unlink()
    inert("no list:")
    one_organization(box)
    for name in ("CORRECTIONS.md", "SESSION_STATE.md", "PORTFOLIO.md"):
        box.write(f"projects/_config/{name}", "")
        inert(f"an empty {name}:")
    quoted = org("org-x")
    for name, text in (("CORRECTIONS.md", "# Corrections\n"), ("weekly-notes.md", "a note\n"),
                       ("To do.md", "- one\n"), ("how-to.md", f"Write this:\n\n{quoted}"),
                       ("guide.md", rec(entity_type="Initiative") + quoted)):
        box.write(f"projects/_config/{name}", text)
        inert(f"{name}, a note with text:")
    (config / "a folder.md").mkdir()
    inert("a folder with a file's ending:")
    for place in (".old/org-c.md", ".org-c.md", "releases/org-c.md", "Releases/org-c.md",
                  "Old Records/org-c.md", "port-a/deeper/org-c.md"):
        copy = box.write(f"projects/_config/{place}", org("org-c"))
        inert(f"{place}, where no record is read:")
        copy.unlink()
    only = config / "org-a.md"
    only.write_text("\n" + only.read_text())
    inert("only one, damaged:", 0)
    only.write_text("")
    inert("only one, empty:", 0)
    second = box.write("projects/_config/org-b.md", "")
    withheld(box.sweep(), "dispatcher-stop:2", "two empty ones:")
    only.unlink()
    second.unlink()
    inert("none:", 0)


@arm("S-R10")
def unread_home(box):
    """A baseline home that cannot be reached is not an absent one, and one that cannot be listed
    does not read as holding no acceptance that the journal lacks."""
    (box.home / f"p-{'0' * 12}.baseline").write_text("0" * 64 + "\n")
    expect(box.sweep().says(0).named("ACCESS", unjournaled=1), "control: not counted")
    with module(box) as mod:
        for name, seam in (("not reached", "stat"), ("not listed", "listdir")):
            with patched(mod.os, seam, failing(getattr(os, seam), box.home, errno.EACCES)):
                try:
                    r = inside(box, mod)
                except mod.SweepError as exc:
                    expect((exc.token, exc.code) == ("baseline-unreadable", 3), f"{name}: {exc.args}")
                else:
                    raise Failed(f"{name}: exit {r.rc} {r.rows('SCOPE')} {r.rows('ACCESS')}")
        with patched(mod.os, "stat", failing(os.stat, box.home, errno.ENOENT)):
            r = inside(box, mod).says(0, "gone:")
        expect(r.named("SCOPE", baseline="absent"), f"{r.rows('SCOPE')}")


@arm("S-R11")
def show_cannot_read(box):
    """--show ends as an error when it cannot read the file again, not as a finding with no
    line."""
    fid = planted(box)
    note = str(box.root / "proj-a/notes/old.md")
    with module(box) as mod, patched(mod.os, "isatty", lambda fd: True):
        os.environ.pop("CLAUDECODE", None)
        reads, real = [], os.open

        def second(path, *a, **kw):
            if os.fspath(path) == note:
                reads.append(path)
                if len(reads) == 2:
                    raise OSError(errno.EIO, os.strerror(errno.EIO))
            return real(path, *a, **kw)

        roots = dict(root=box.root, workspace_root=box.ws, home=mod.Home(box.home))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            expect(mod.show(fid, **roots) == 0 and "1: met with" in out.getvalue(), "control")
            with patched(mod.os, "open", second):
                try:
                    code = mod.show(fid, **roots)
                except mod.SweepError as exc:
                    expect((exc.token, exc.code) == ("file-unreadable", 4), f"{exc.args}")
                else:
                    raise Failed(f"exit {code} with no line shown")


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
    active organization's file. A closed organization's own folder is among its files, and a
    crossing there is found. The files are written out here, not taken from the sweep's survey."""
    box.write("projects/_config/org-c.md", org("org-c", state="closed", owned=("work/org-c",)))
    box.write("work/org-c/deep/old.md", f"met with {A_HIGH}\n")
    box.write("projects/loose/plain.md", "x\n")
    want = {f"org-{x}": {f"projects/_config/org-{x}.md", f"projects/_config/port-{x}/portfolio-record.md",
                         f"projects/proj-{x}/PROJECT.md", f"projects/proj-{x}/notes/clean-note-{x}.md"}
            for x in "ab"}
    want["-"] = {"projects/_config/org-c.md", "work/org-c/deep/old.md", "projects/loose/plain.md"}
    with module(box) as mod:
        opened, real = {}, os.open

        def logged(path, *a, **kw):
            if mod.current and os.fspath(path).startswith(f"{box.ws}/"):
                who = mod.current[mod.current.index("--org") + 1] if "--org" in mod.current else "-"
                opened.setdefault(who, set()).add(os.path.relpath(path, box.ws))
            return real(path, *a, **kw)

        with patched(mod.os, "open", logged):
            r = inside(box, mod).says(1)
    expect(opened == want, f"{[(k, sorted(opened.get(k, set()) ^ want[k])) for k in want]}")
    closed = r.named("PARTITION", kind="closed", files=2, new=1)
    expect(len(closed) == 1 and [f["partition"] for f in r.named("FINDING", kind="crossing")]
           == [closed[0]["partition"]], f"{r.rows('PARTITION')} {r.rows('FINDING')}")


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


@arm("S-W1-file")
def owned_file(box):
    """An owned path may name one file: it is read, and nothing beside it is."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/brief.md",)))
    box.write("work/brief.md", f"{B_HIGH}\n")
    box.write("work/beside.md", f"{B_HIGH}\n")
    r = box.sweep().says(1)
    expect(len(r.rows("FINDING")) == 1 and r.has("RESIDUAL", "owned-path-absent", "roots=0"),
           f"{r.rows('FINDING')} {r.rows('RESIDUAL')}")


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


@arm("S-W4-sibling")
def sibling_of_the_workspace(box):
    """A folder beside the workspace whose name starts with the workspace's is outside it."""
    outside = box.tmp / f"{box.ws.name}-other"
    outside.mkdir()
    (outside / "leaked.md").write_text(f"{B_HIGH}\n")
    (box.ws / "work").mkdir()
    (box.ws / "work/escape").symlink_to(outside)
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/escape",)))
    r = box.sweep().says(4)
    expect(r.has("NOT-EVALUATED", "owned-path-outside-workspace", "1") and not r.rows("FINDING"),
           f"{r.out!r}")


@arm("S-W6")
def special_file(box):
    """A pipe is counted on its own row and not opened, which would wait for a writer."""
    os.mkfifo(box.root / "proj-a/pipe")
    r = box.sweep().says(0)
    expect(r.has("RESIDUAL", "special-file", "files=1"), f"{r.rows('RESIDUAL')}")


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


def hand_clock():
    """A clock an arm moves itself, to put in the place of the sweep's own `time`."""
    clock = types.SimpleNamespace(now=0.0)
    clock.monotonic = lambda: clock.now
    return clock


@arm("S-T1")
def deadline(box):
    """An expired budget counts everything it did not reach, exits 4, and the counts still add
    up: before the walk, while files are placed, and in a spoke. An accepted finding whose line
    is gone is stale when everything was read, and not when a file was left unread."""
    box.write("projects/_config/org-a.md", org("org-a", owned=("work/brief.md",)))
    box.write("work/brief.md", "x\n")
    box.accept(planted(box))
    box.write("projects/proj-a/notes/old.md", "nothing to see\n")
    r = box.sweep().says(0)
    expect(r.denom("baseline-stale") == 1, f"control, read in full: {r.rows('DENOM')}")
    r = box.sweep("--budget-seconds", 0)
    unread(r, "deadline", 2, "the projects root and the owned file:")
    expect(r.denom("walked") == 0 and r.denom("baseline-stale") == 0, f"{r.rows('DENOM')}")
    with module(box) as mod:
        clock, place = hand_clock(), mod._place

        def slow(*a):
            place(*a)
            clock.now += mod.DEFAULT_BUDGET / 3

        with patched(mod, "time", clock), patched(mod, "_place", slow):
            r = inside(box, mod)
        unread(r, "deadline", r.denom("walked"), "while files are placed:")
        placed = sum(r.denom(k) for k in ("active", "closed", "neutral", "unplaceable"))
        expect(placed == 3 and r.denom("scanned") == 0, f"placed after the deadline: {r.rows('DENOM')}")
        expect(not r.has("NOT-EVALUATED", "conservation", "-") and r.denom("baseline-stale") == 0,
               f"{r.rows('NOT-EVALUATED')} {r.rows('DENOM')}")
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


@arm("S-T3")
def walk_deadline(box):
    """The walk looks at the deadline between two folders, and counts the folders it did not
    enter. The time runs out here while the projects root is listed."""
    with module(box) as mod:
        clock, real = hand_clock(), os.scandir

        def listing(folder):
            if folder == str(box.root):
                clock.now = mod.DEFAULT_BUDGET + 1.0
            return real(folder)

        with patched(mod, "time", clock), patched(mod.os, "scandir", listing):
            r = inside(box, mod)
    unread(r, "deadline", 3, "_config, proj-a and proj-b:")
    expect(r.denom("walked") == 0 and len(r.rows("NOT-EVALUATED")) == 1, f"{r.out!r}")


@arm("S-T4")
def slow_git(box):
    """A git that does not answer is stopped when the budget ends, and its tree is counted
    `deadline`, not unreadable. Control: with the real git the tree gives the finding."""
    owned_repo(box)
    box.write("work/org-a/repo/brief.md", f"{B_HIGH}\n")
    tools, started = box.tmp / "bin", box.tmp / "started"
    tools.mkdir()
    (tools / "git").write_text(f"#!/bin/sh\n: > '{started}'\nexec /bin/sleep 60\n")
    (tools / "git").chmod(0o755)
    with module(box) as mod:                           # the control also loads every module
        inside(box, mod).says(1, "control:")
        with box.environ(PATH=f"{tools}{os.pathsep}{os.environ['PATH']}"):
            r = inside(box, mod, budget=5)
    expect(started.exists(), "the stand-in never ran: the budget ended before the listing")
    took = int(r.rows("ELAPSED")[0][0].split("=")[1])
    expect(took < 30000, f"a budget of 5 s ran {took / 1000:.0f} s")
    unread(r, "deadline", r.denom("walked") + 1, "the files listed before it, and the tree:")
    expect(len(r.rows("NOT-EVALUATED")) == 1, f"{r.rows('NOT-EVALUATED')}")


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


@arm("S-C2")
def closed_organization_fuzzy(box):
    """A fuzzy entry in a closed organization's file is reported, as in an active one's."""
    box.write("projects/_config/org-b.md", org("org-b", state="closed"))
    box.write("projects/proj-b/notes/old.md", f"met {A_FUZZY}\n")
    r = box.sweep().says(1)
    closed = r.named("PARTITION", kind="closed", new=1)
    expect(len(closed) == 1 and len(r.rows("FINDING")) == 1
           and r.named("FINDING", kind="crossing", confidence="fuzzy",
                       partition=closed[0]["partition"]), f"{r.out!r}")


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


@arm("S-BACK")
def what_brings_an_accepted_finding_back(box):
    """An accepted finding in a text is held by its file's path: renaming the file, or moving it by
    renaming a folder above it, brings each kind back. Editing the line brings back a crossing
    alone, because the others cover the file and the organizations. A mixed one comes back when
    the organizations change, up or down. Control before each change: nothing is new."""
    box.write("projects/_config/org-c.md", org("org-c", owned=("work/org-c",)))
    box.write("work/org-c/brief.md", "x\n")
    box.list(ENTRIES + [("org-c", "high", "Third Party")])
    places = {"crossing": "projects/proj-a/deep/note.md", "neutral-exposure": "projects/_pmo/deep/note.md",
              "mixed": "projects/Transcripts/deep/note.md"}
    heads = {"neutral-exposure": rec(title="T", owner_org_id="neutral")}
    named = {"crossing": (B_HIGH,), "neutral-exposure": (A_HIGH,), "mixed": (A_HIGH, B_HIGH)}

    def text(kind, more="", names=None):
        lines = "".join(f"with {name}{more}\n" for name in names or named[kind])
        box.write(places[kind], heads.get(kind, "") + lines)

    def new(message):
        return sorted(f["kind"] for f in box.sweep().says(1, message).named("FINDING"))

    for kind in places:
        text(kind)
    expect(new("control:") == sorted(places), "control")

    def settle(message):
        box.accept()
        box.sweep().says(0, f"accepted, before {message}:")

    settle("an edit")
    for kind in places:
        text(kind, more=" today")
    got = new("edited:")
    expect(got == ["crossing"], f"edited: {got}")
    for how, change in (
            ("renamed", lambda p: p.rename(p.with_name("other.md"))),
            ("under a renamed folder", lambda p: p.parent.rename(p.parent.with_name("other")))):
        settle(how)
        for kind, rel in places.items():
            made = change(box.ws / rel)
            made = made if made.is_file() else made / Path(rel).name
            places[kind] = made.relative_to(box.ws).as_posix()
        got = new(f"{how}:")
        expect(got == sorted(places), f"{how}: {got}")
    for how, names in (("a third organization", (A_HIGH, B_HIGH, "Third Party")),
                       ("two of the three", (A_HIGH, "Third Party"))):
        settle(how)
        text("mixed", names=names)
        got = new(f"{how}:")
        expect(got == ["mixed"], f"{how}: {got}")


@arm("S-BACK-replaced")
def a_replaced_organization_brings_findings_back(box):
    """A new Organization record that replaces one brings back every accepted finding that concerns
    it: a crossing in its files, and a neutral-exposure or a mixed one that names it, in a text and
    in a name. Control: a new record that replaces nobody brings none back."""
    page = rec(title="T", owner_org_id="neutral")
    for rel, text in (
            ("projects/proj-a/note.md", f"{B_HIGH}\n"), ("projects/proj-a/example-client.md", "x\n"),
            ("projects/_pmo/note.md", f"{page}{A_HIGH}\n"), ("projects/_pmo/sample-vendor.md", page),
            ("projects/Transcripts/note.md", f"{A_HIGH}\n{B_HIGH}\n"),
            ("projects/Transcripts/sample-vendor_example-client.md", "x\n")):
        box.write(rel, text)
    want = ["crossing"] * 2 + ["mixed"] * 2 + ["neutral-exposure"] * 2

    def kinds(r):
        return sorted(f["kind"] for f in r.named("FINDING"))

    expect(kinds(box.sweep().says(1, "control:")) == want, "control")
    box.accept()
    box.write("projects/_config/org-c.md", org("org-c", owned=("work/org-c",)))
    box.write("work/org-c/brief.md", "x\n")
    expect(box.sweep().says(0, "a third organization:").denom("baselined") == 6, "a third organization")
    box.write("projects/_config/org-c.md", org("org-c", owned=("work/org-c",), supersedes="org-a"))
    got = kinds(box.sweep().says(1, "replaced:"))
    expect(got == want, f"replaced: {got}")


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


# --------------------------------------------------------------------------- #
# The copies the migration harness makes before it writes a file.
# --------------------------------------------------------------------------- #

RUN = "20260701T000000Z-0a1b2c"
SYSTEM = "projects/_pmo/systems/sys-a.md"


def system(owner="", body="") -> str:
    keys = dict(entity_type="System", system_id="sys-a")
    return rec(**keys, **({"owner_org_id": owner} if owner else {})) + body


def copy_beside(path, text, name=".{}.pre-migration-" + RUN) -> Path:
    """A copy of `path` as the harness names one, or under the `name` given."""
    copy = path.with_name(name.format(path.name))
    copy.write_text(text, encoding="utf-8")
    return copy


def real_tool(box, tool, *args) -> str:
    proc = subprocess.run([sys.executable, str(tool), "--root", str(box.root), *args],
                          capture_output=True, text=True, env=box.env(), cwd=box.tmp,
                          stdin=subprocess.DEVNULL, timeout=300)
    expect(proc.returncode == 0, f"{tool.name} {args}: {proc.stdout!r} {proc.stderr!r}")
    return proc.stdout


def add_organization(box, **spec) -> None:
    """The real tool on the sandbox: a preview, then the apply with the digest it printed."""
    path = box.tmp / "spec.json"
    path.write_text(json.dumps({"spec_version": 1, **spec}), encoding="utf-8")
    preview = real_tool(box, ADD_ORGANIZATION, "--spec", str(path))
    digest = re.search(r"^plan digest: ([0-9a-f]{64})$", preview, re.MULTILINE)
    expect(digest, "add-organization printed no plan digest")
    real_tool(box, ADD_ORGANIZATION, "--spec", str(path), "--apply", "--plan", digest.group(1))


def take_on_a_client(box) -> list:
    """The guide's two runbooks, by the real tool, on one organization's records: org-a is added,
    then org-b as a client, with a key for each shared record. The copies the harness left."""
    def entry(oid, relationship, value):
        return dict(organization_id=oid, organization_name=f"Organization {oid[-1].upper()}",
                    relationship=relationship,
                    protection=[dict(kind="name", value=value, confidence="high")],
                    owned_paths=[f"projects/{oid}"],
                    operator_person=dict(person_id=f"person-{oid}-operator",
                                         full_name="Operator (synthetic)",
                                         primary_role="Program manager"))

    shutil.rmtree(box.root)
    shutil.copytree(ONE_PORTFOLIO, box.root)
    box.write(SYSTEM, system())
    box.write("projects/_pmo/terms.md", rec(title="Terms"))
    add_organization(box, organizations=[entry("org-a", "employer", A_HIGH)])
    add_organization(box, organizations=[{"organization_id": "org-a"},
                                         entry("org-b", "client", B_HIGH)],
                     keys={"_config/port-alpha/portfolio-record.md": "org-a",
                           "_pmo/systems/sys-a.md": "org-a", "_pmo/terms.md": "neutral"})
    return sorted(box.root.rglob(".*.pre-migration-*"))


@arm("S-COPY")
def copies_the_harness_left(box):
    """Taking on a client by the guide, with the real tool, leaves a copy of each record it gave a
    key, made before the key was there. Each is placed where its record is, so the run is clean and
    no file waits for a key. Control: the copies are there, and they hold no key."""
    unkeyed = [p for p in take_on_a_client(box) if "owner_org_id" not in p.read_text()]
    expect(len(unkeyed) >= 3, f"control, the copies: {len(unkeyed)}")
    r = box.sweep().says(0)
    expect(not r.rows("CONFIG") and r.denom("unplaceable") == 0 and r.named("SCOPE", organizations=2),
           f"{r.rows('CONFIG')} {r.rows('DENOM')}")


@arm("S-IDS")
def files_that_name_organizations_by_id(box):
    """The files the platform's own tools write that name organizations by id, the harness's journal
    and the handoff index, are a mixed finding each where the ids are high entries too. Accepted
    once, neither comes back when its tool writes it again. Control: where no id is an entry there
    is no finding."""
    take_on_a_client(box)
    index = ("--workspace-root", str(box.ws))
    state = box.write("projects/_config/SESSION_STATE.md", "Last Updated: 2026-07-01\n")
    real_tool(box, HANDOFF_INDEX, *index, "--split-to", "org-a", "--apply")
    journal = box.root / "_config/.migration-harness-journal.jsonl"
    for path in (state, journal):
        expect(all(oid in path.read_text() for oid in ("org-a", "org-b")), f"control, {path.name}")
    r = box.sweep().says(0, "control, no id is an entry:")
    expect(not r.rows("CONFIG"), f"what the two tools leave has a place: {r.rows('CONFIG')}")
    box.list([("org-a", "high", "org-a"), ("org-b", "high", "org-b")])
    r = box.sweep().says(1)
    expect([f["kind"] for f in r.named("FINDING")] == ["mixed"] * 2, f"{r.rows('FINDING')}")
    box.accept()
    before = journal.read_bytes(), state.stat().st_ino
    box.write("projects/_pmo/systems/sys-b.md", rec(entity_type="System", system_id="sys-b"))
    add_organization(box, organizations=[{"organization_id": "org-a"}, {"organization_id": "org-b"}],
                     keys={"_pmo/systems/sys-b.md": "org-b"})
    real_tool(box, HANDOFF_INDEX, *index, "--apply")
    expect(journal.read_bytes() != before[0] and state.stat().st_ino != before[1],
           "control, neither file was written again")
    r = box.sweep().says(0, "written again:")
    expect(r.denom("baselined") == 2, f"{r.rows('DENOM')}")


@arm("S-COPY-scanned")
def copies_are_scanned(box):
    """A copy is searched for the entries its original is searched for, and a finding in it is of the
    original's kind and stands in the original's partition, whatever key the copy itself holds. Here
    the same line stands in the one and then in the other, for a record of each kind of owner."""
    page = "projects/_pmo/page.md"
    lines = (A_HIGH, B_HIGH, A_FUZZY, B_FUZZY, f"{A_HIGH} {B_HIGH}")
    crossing = {A_HIGH: 0, B_HIGH: 1, A_FUZZY: 0, B_FUZZY: 1, lines[-1]: 1}
    everyone = {**dict.fromkeys(lines, 1), lines[-1]: 2}
    exposure = {**everyone, A_FUZZY: 0, B_FUZZY: 0}

    def shared(owner="", body=""):
        return rec(title="T", **({"owner_org_id": owner} if owner else {})) + body

    box.write("projects/_config/org-c.md", org("org-c", state="closed"))
    with module(box) as mod:
        for name, rel, text, owner, before, want in (
                ("an active one's", SYSTEM, system, "org-a", "", crossing),
                ("a closed one's", SYSTEM, system, "org-c", "", everyone),
                ("a neutral page", page, shared, "neutral", "", exposure),
                ("one whose copy names another", SYSTEM, system, "org-a", "org-b", crossing)):
            path = box.write(rel, text(owner))
            copy = copy_beside(path, text(before))
            r = inside(box, mod).says(0, f"control, {name}:")
            expect(not r.rows("CONFIG"), f"control, {name}: {r.rows('CONFIG')}")
            for line in lines:
                seen = []
                for original, copied in ((f"met {line}\n", ""), ("", f"met {line}\n")):
                    path.write_text(text(owner, original))
                    copy.write_text(text(before, copied))
                    r = inside(box, mod)
                    seen.append(sorted((f["kind"], f["confidence"], f["partition"])
                                       for f in r.named("FINDING")))
                expect(seen[0] == seen[1] and len(seen[1]) == want[line],
                       f"{name}, {line!r}: {seen}, want {want[line]}")
            copy.unlink()
            path.unlink()


UNKEYED = ["unplaceable", "class=unassigned", "reason=-", "rung=destination-frontmatter"]


@arm("S-COPY-alone")
def copies_with_no_original(box):
    """A copy keeps its own answer when its original is gone, is a link, or is not placed itself,
    whether no rule places it or its placement fails: then it counts with the files that wait for a
    key. A copy that is a leak-risk file stays one, and is not opened. Control: beside its original,
    keyed, no file waits."""
    path = box.write(SYSTEM, system("org-a"))
    copy = copy_beside(path, system(body=f"{A_HIGH} {B_HIGH}\n"))

    def config(message, code):
        return box.sweep().says(code, message).rows("CONFIG")

    expect(config("control:", 1) == [], "control")
    copy.write_text(system())
    path.write_text(system("org-z"))
    got = config("an original that cannot be placed:", 0)
    expect(sorted(row[2] for row in got) == ["reason=-", "reason=unresolved"]
           and UNKEYED + ["files=1"] in got, f"an original that cannot be placed: {got}")
    aside = path.rename(path.with_name("sys-b.md"))
    aside.write_text(system("org-a"))
    got = config("no original:", 0)
    expect(got == [UNKEYED + ["files=1"]], f"no original: {got}")
    path.symlink_to(aside)
    got = config("a link for an original:", 0)
    expect(got == [UNKEYED + ["files=1"]], f"a link for an original: {got}")
    path.unlink()
    aside.rename(path)
    copy.write_text(system(body=f"{B_HIGH}\n"))
    expect(config("control, placed again:", 1) == [], "control, placed again")
    r = box.sweep(PMO_PEOPLE_ROSTER=str(copy)).says(0, "leak-risk:")
    expect(r.denom("leak-risk") == 1 and not r.rows("CONFIG"), f"leak-risk: {r.out!r}")
    copy.write_text(system())
    with module(box) as mod:
        resolver, real = mod.paths(), mod.paths().resolve_path

        def fails(file, **kw):
            if os.fspath(file) == str(path):
                raise resolver.ResolverPathError("path")
            return real(file, **kw)

        with patched(resolver, "resolve_path", fails):
            r = inside(box, mod)
        unread(r, "placement-error", 1, "a placement that fails:")
        expect(r.rows("CONFIG") == [UNKEYED + ["files=1"]], f"a placement that fails: {r.out!r}")
    copy.unlink()
    path.unlink()
    path = box.write("projects/Transcripts/sys-a.md", "notes\n")
    expect(config("control, a file no rule places:", 0) == [], "control, a file no rule places")
    copy_beside(path, system())
    got = config("a copy of one:", 0)
    expect(got == [UNKEYED + ["files=1"]], f"a copy of one: {got}")


@arm("S-COPY-name")
def names_like_a_copy(box):
    """Only the whole name the harness gives a copy makes one. A file whose name has a part of it, or
    more, keeps its own answer. Control: under the harness's own name it goes with its original."""
    path = box.write(SYSTEM, system("org-a"))
    with module(box) as mod:
        def config(name):
            copy = copy_beside(path, system(), name)
            rows = inside(box, mod).says(0, f"{name}:").rows("CONFIG")
            copy.unlink()
            return rows

        got = config(".{}.pre-migration-" + RUN)
        expect(got == [], f"control: {got}")
        for name in ("{}.pre-migration-" + RUN, ".{}.pre-migration-", ".{}.pre-migration-" + RUN + ".bak",
                     ".{}.pre-migration-20260701-0a1b2c", ".{}.pre-migration-" + RUN.upper(),
                     ".{}.pre-migration-" + RUN + "\n", ".{}.rolled-back-" + RUN,
                     ".{}-pre-migration-" + RUN):
            got = config(name)
            expect(got == [UNKEYED + ["files=1"]], f"{name!r}: {got}")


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
