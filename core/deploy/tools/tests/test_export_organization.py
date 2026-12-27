#!/usr/bin/env python3
"""test_export_organization.py: the organization export tool, on throwaway workspaces.

Every arm builds its own workspace in a temporary folder, with its own home folder and config
folders, two synthetic organizations (`org-a`, `org-b`) and every project keyed to a portfolio.
No arm reaches a real projects folder, home folder, roster or config. One arm rolls harness runs
back, those it stopped itself in its own workspace.

An arm names the faults it has to catch. After it passed on the shipped tool it runs again on a
copy of the tool's source held in memory, with one fault planted at a time, and each of those
runs has to give a wrong answer. A fault whose text is no longer in the tool, or one that makes
the arm crash instead of fail, is a failure of its own. The shipped file is never written.

    python3 core/deploy/tools/tests/test_export_organization.py [arm ...] [--times] [--reds]

`--reds` prints what each planted fault made the arm say.
"""
import contextlib
import dataclasses
import hashlib
import importlib.util
import io
import json
import multiprocessing
import os
import pty
import re
import select
import shlex
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import types
import unicodedata
from pathlib import Path
from typing import Optional

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
EXPORT = HERE.parent / "export-organization.py"
REPO = HERE.parents[3]
CREDENTIAL_HOOK = REPO / "core/hooks/block-credential-reads.sh"
SCHEMA, GUIDE = REPO / "core/schemas/entity-field-schemas.md", REPO / "docs/organizations.md"
RUN = "20260101T000000Z-0a1b2c"
AGENT_MARKER = "CLAUDECODE"

ARMS = {}


def arm(*faults):
    """Register an arm and the faults it catches, each `(text in the tool, what replaces it)`."""
    def keep(fn):
        ARMS[fn.__name__] = (fn, faults)
        return fn
    return keep


class Failed(AssertionError):
    pass


def expect(cond, message) -> None:
    if not cond:
        raise Failed(message)


def same(got, want, message) -> None:
    expect(got == want, f"{message}: got {got!r}, want {want!r}")


# --------------------------------------------------------------------------- #
# The tool, as shipped or with one fault planted.
# --------------------------------------------------------------------------- #

def tool(fault=None, shared=None):
    """The tool as a module. `fault` is planted in the text it is made from. `shared` is another
    copy whose loaded shipped tools this one uses too, because reading those takes a second."""
    text = EXPORT.read_text(encoding="utf-8")
    if fault:
        old, new = fault
        if text.count(old) != 1:
            raise RuntimeError(f"the fault's text is in the tool {text.count(old)} times: {old!r}")
        text = text.replace(old, new)
    name = f"_export_under_test_{len(sys.modules)}"
    module = types.ModuleType(name)
    module.__file__ = str(EXPORT)
    module.__spec__ = importlib.util.spec_from_file_location(name, EXPORT)
    sys.modules[name] = module
    exec(compile(text, str(EXPORT), "exec"), module.__dict__)
    if shared:
        module._LOADED = shared._LOADED
    module.PLANTED = fault
    return module


# A run in a process of its own, with the same fault planted. STOP is where it is killed, if at all.
CHILD = """import importlib.util, json, os, signal, sys
spec = importlib.util.spec_from_file_location("suite", sys.argv[1])
suite = importlib.util.module_from_spec(spec)
sys.modules["suite"] = suite
spec.loader.exec_module(suite)
tool = suite.tool(json.loads(sys.argv[2]))
if sys.argv[3]:
    setattr(tool, sys.argv[3], lambda *a, **kw: os.kill(os.getpid(), signal.SIGKILL))
sys.exit(tool.main(sys.argv[4:]))
"""


@contextlib.contextmanager
def patched(owner, name, value):
    keep = getattr(owner, name)
    setattr(owner, name, value)
    try:
        yield keep
    finally:
        setattr(owner, name, keep)


# --------------------------------------------------------------------------- #
# The throwaway workspace.
# --------------------------------------------------------------------------- #

PROTECTION = ('protection:\n  - kind: name\n    value: "Organization {0}"\n    confidence: high\n'
              '  - kind: domain\n    value: "planted-{0}.example"\n    confidence: high')


def rec(body="# record\n", **kv) -> str:
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in kv.items()) + "---\n" + body


def org(oid, state="active", owned=(), supersedes=None, extra="", person=None) -> str:
    lines = ["---", "entity_type: Organization", f"organization_id: {oid}",
             f'organization_name: "Organization {oid[-1].upper()}"', f"lifecycle_state: {state}",
             "relationship: client", f"operator_person_id: {person or 'operator-' + oid[-1]}"]
    if supersedes:
        lines.append(f"supersedes: {supersedes}")
    if owned:
        lines += ["owned_paths:"] + [f'  - "{p}"' for p in owned]
    if extra:
        lines.append(extra)
    return "\n".join(lines + ["---", "# record", ""])


START, PATH_QUESTION = subprocess.run, re.compile(r"pmo_\w+_path_for|pmo_localized_need")


class Box:
    """Two active organizations, each with a home, a portfolio and a project of its own."""

    def __init__(self, tmp, module, orgs=("org-a", "org-b")):
        self.tmp, self.mod, self.answers = Path(os.path.realpath(tmp)), module, None
        self.ws, self.root = self.tmp / "ws", self.tmp / "ws" / "projects"
        self.config, self.memory = self.tmp / "home/config", self.tmp / "home/memory"
        for folder in (self.root, self.config, self.memory):
            folder.mkdir(parents=True)
        self.put(self.config / "operator.toml", "[operator]\nname = \"Operator\"\n")
        self.put(self.memory / "MEMORY.md", "# Index\n")
        for oid in orgs:
            x = oid[-1]
            self.write(f"projects/_config/{oid}.md", org(oid, owned=(f"projects/{oid}-home",)))
            self.write(f"projects/_config/port-{x}/portfolio-record.md", self.portfolio(x))
            self.project(f"proj-{x}", portfolio_id=f"port-{x}")
            self.write(f"projects/proj-{x}/notes/plan-{x}.md", f"plan of {x}\n")
            self.write(f"projects/{oid}-home/_config/HANDOFF.md", f"handoff of {x}\n")

    @staticmethod
    def portfolio(x, state="active", owner=None) -> str:
        return rec(entity_type="Portfolio", portfolio_id=f"port-{x}", lifecycle_state=state,
                   owner_org_id=owner or f"org-{x}")

    def project(self, name, **kv) -> Path:
        return self.write(f"projects/{name}/PROJECT.md",
                          rec(entity_type="Project", project_id=name, **kv))

    def write(self, rel, text="text\n") -> Path:
        return self.put(self.ws / rel, text)

    @staticmethod
    def put(path, text) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        return path

    @contextlib.contextmanager
    def environ(self, **extra):
        """The environment of a run: this workspace's home and config folders, and nothing of
        the platform's, git's or the agent's from outside."""
        keep = dict(os.environ)
        mine = {k: v for k, v in keep.items() if not k.startswith(("PMO_", "CLAUDE", "GIT_", "XDG_"))}
        home = self.tmp / "home"
        mine.update(HOME=str(home), XDG_STATE_HOME=str(home / "state"), XDG_DATA_HOME=str(home / "data"),
                    XDG_CONFIG_HOME=str(home / "xdg"), PMO_PLATFORM_CONFIG_ROOT=str(self.config),
                    GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", **extra)
        os.environ.clear()
        os.environ.update(mine)
        try:
            with contextlib.nullcontext() if self.answers is None else patched(subprocess, "run", self.ask_once):
                yield mine
        finally:
            os.environ.clear()
            os.environ.update(keep)

    def steady(self) -> None:
        """From here on the path library is asked each question once: where the platform keeps its
        state for this workspace, in this environment. Half of a listing's time goes to those
        questions. It is for an arm that leaves those places as they are, and `still_steady`,
        at the arm's end, fails one that does not."""
        self.answers = {}

    def ask_once(self, argv, **kw):
        if list(argv[:2]) != ["/bin/bash", "-c"] or not PATH_QUESTION.search(argv[2]):
            return START(argv, **kw)
        kw["env"] = dict(os.environ if kw.get("env") is None else kw["env"])
        key = tuple(map(os.fspath, argv)), repr(sorted(kw["env"].items())), repr(sorted(k for k in kw.items() if k[0] != "env"))
        if key not in self.answers:
            self.answers[key] = START(argv, **kw), argv, kw
        return self.answers[key][0]

    def still_steady(self) -> None:
        for said, argv, kw in (self.answers or {}).values():
            now = START(argv, **kw)
            same((now.returncode, now.stdout), (said.returncode, said.stdout), "what the path library says at the end of the arm")

    def list(self, oid="org-a", *, bare=False, **kw):
        """The listing, with the config and memory folders given unless `bare`."""
        roots = {} if bare else {"config_root": self.config, "memory_root": self.memory}
        roots.update(kw)
        with self.environ():
            return self.mod.organization_listing(oid, root=self.root, workspace_root=self.ws, **roots)

    def args(self, *more, oid="org-a", bare=False) -> list:
        given = ["--org", oid, "--root", str(self.root), "--workspace-root", str(self.ws)]
        if not bare:
            given += ["--config-root", str(self.config), "--memory-root", str(self.memory)]
        return given + [str(a) for a in more]

    def run(self, *more, terminal=True, agent=False, oid="org-a", bare=False, args=None) -> tuple:
        """The command in this process: (exit code, stdout, stderr). `terminal` is what the
        operator's own terminal test sees; one arm tests it on a real one."""
        out, err = (io.TextIOWrapper(io.BytesIO(), encoding="utf-8") for _ in "oe")
        extra = {AGENT_MARKER: "1"} if agent else {}
        with self.environ(**extra), patched(os, "isatty", lambda _fd: terminal), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.mod.main(self.args(*more, oid=oid, bare=bare) if args is None else args)
        text = []
        for stream in (out, err):
            stream.flush()
            text.append(stream.buffer.getvalue().decode("utf-8"))
        if "class=internal" in text[1]:
            raise RuntimeError("the tool ended with class=internal")
        return (code, *text)

    def child(self, *more, terminal=True, agent=False, killed_in="") -> tuple:
        """The command in a process of its own, at a real pseudo-terminal or at pipes, killed when
        it calls the tool's function `killed_in`."""
        argv = [sys.executable, "-c", CHILD, str(Path(__file__).resolve()), json.dumps(self.mod.PLANTED), killed_in,
                *self.args(*more)]
        with self.environ(**({AGENT_MARKER: "1"} if agent else {})) as env:
            env = dict(env)
        if not terminal:
            done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=env)
            return done.returncode, done.stdout.decode(), done.stderr.decode()
        master, slave = pty.openpty()
        out, errors = [], []
        try:
            proc = subprocess.Popen(argv, stdin=slave, stdout=slave, stderr=subprocess.PIPE, env=env)
            reader = threading.Thread(target=lambda: errors.append(proc.stderr.read()))
            reader.start()
            while True:                                  # the slave stays open until all is read
                if select.select([master], [], [], 0.1)[0]:
                    out.append(os.read(master, 65536))
                elif proc.poll() is not None:
                    break
            reader.join()
            proc.stderr.close()
        finally:
            os.close(slave)
            os.close(master)
        return proc.returncode, b"".join(out).decode().replace("\r\n", "\n"), b"".join(errors).decode()

    def bundle(self, name="bundle", *more, oid="org-a", **kw):
        """A bundle written with what waits accepted: its folder, below a folder of its own."""
        target = self.out / name
        listing = self.list(oid)
        accept = ("--accept", self.mod.listing_digest(listing)) if listing.open else ()
        code, out, err = self.run("--bundle", target, *accept, *more, oid=oid, **kw)
        same((code, err), (0, ""), f"--bundle {name}")
        seal = re.search(r"^SEAL    ([0-9a-f]{64})$", out, re.M)
        expect(seal, "no seal is printed")
        self.seal = seal.group(1)
        return target

    @property
    def out(self) -> Path:
        folder = self.tmp / "out"
        folder.mkdir(exist_ok=True)
        return folder

    def verify(self, folder, seal=None) -> tuple:
        """(exit code, the one line --verify gives)."""
        code, out, err = self.run(args=["--verify", str(folder)] + (["--seal", seal] if seal else []), agent=True,
                                  terminal=False)
        return code, (out + err).strip()

    def refused(self, oid="org-a", **kw):
        """The ListingError of a listing that cannot be given."""
        try:
            self.list(oid, **kw)
        except self.mod.ListingError as exc:
            return exc
        raise Failed("a listing was given")


def paths_of(listing, group) -> list:
    return [row.path for row in getattr(listing, group)]


def reasons(listing, path) -> list:
    """Where one path landed: every group that holds it, with its kind or reason."""
    path = f"projects/{path}" if not path.startswith(("projects/", "work-", "config:", "memory:", "state:",
                                                      "roster:")) else path
    found = [("files", r.kind) for r in listing.files if r.path == path]
    found += [("left_out", r.reason) for r in listing.left_out if r.path == path]
    found += [("parts", r.name) for r in listing.parts if r.path == path]
    found += [("leftovers", f"{r.reason} {r.owner}") for r in listing.leftovers if r.path == path]
    found += [("elsewhere", r.reason) for r in listing.elsewhere if r.path == path]
    return found


def opened(listing, path=None) -> list:
    return sorted(r.reason for r in listing.open if path is None or r.path == f"projects/{path}")


def everything(box) -> None:
    """One of each class a listing knows, beside what Box holds."""
    w = box.write
    w("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home", "work-a")))
    w("projects/_config/port-a/PORTFOLIO.md", "# Composed for a\n")
    w("projects/_config/port-b/PORTFOLIO.md", "# Composed for b\n")
    w("projects/_pmo/people/person-a.md", rec(entity_type="Person", person_id="person-a", owner_org_id="org-a"))
    w("projects/_pmo/people/person-b.md", rec(entity_type="Person", person_id="person-b", owner_org_id="org-b"))
    w("projects/_pmo/systems/system-a.md", rec(entity_type="System", system_id="system-a", owner_org_id="org-a"))
    w("projects/_pmo/vendors/vendor-a.md", rec(entity_type="Vendor", vendor_id="vendor-a", owner_org_id="org-a"))
    w("projects/_pmo/page-a.md", rec("page of a\n", owner_org_id="org-a"))
    w("projects/_pmo/page-neutral.md", rec("neutral page\n", owner_org_id="neutral"))
    w("projects/_pmo/page-unkeyed.md", "page of nobody\n")
    w("projects/_pmo/page-odd.md", rec(owner_org_id="org-x"))
    w("projects/CLAUDE.md", "workspace text\n")
    w("projects/proj-a/01-Governance/raid.md", "risk of a\n")
    w("projects/proj-a/local.pem", "synthetic\n")
    w("projects/proj-a/.DS_Store", "x")
    w("projects/proj-a/.PROJECT.md.pre-migration-" + RUN, "old\n")
    os.symlink("plan-a.md", box.root / "proj-a/notes/latest")
    os.mkfifo(box.root / "proj-a/pipe")
    (box.root / "proj-a/empty").mkdir()
    w("projects/proj-b/.PROJECT.md.pre-migration-" + RUN, "old\n")
    w("work-a/repo/.git/config", "[core]\n")
    w("work-a/repo/.gitignore", "ignored.txt\n")
    w("work-a/repo/tracked.txt", "tracked\n")
    w("work-a/repo/ignored.txt", "ignored by git\n")


# --------------------------------------------------------------------------- #
# What the resolver says of a folder, and what is never opened. First of all arms: the
# placement of git data, links and special files rests on them.
# --------------------------------------------------------------------------- #

@arm(('if name.casefold() == ".git":\n            reason = "git-data"', 'if False:\n            reason = ""'),
     ('return "left_out", "secret-looking", OWN', 'pass'),
     ('"*.keystore")', '"*.keystor")'),
     ('"*/.env.*", ', ''),
     ('whole = "/" + path.casefold()', 'whole = "/" + path'))
def export_names_git_and_secret_looking_files(box):
    box.steady()
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home", "work-a")))
    for rel in ("one/.git/config", "one/.git/objects/ab", "one/tracked.txt", "one/ignored.txt",
                "one/deploy.pem", "two/.git", "two/code.py"):
        box.write(f"work-a/{rel}")
    listing = box.list()
    for rel, want in (("one/.git", ("left_out", "git-data")), ("two/.git", ("left_out", "git-data")),
                      ("one/tracked.txt", ("files", "owned-path")), ("one/ignored.txt", ("files", "owned-path")),
                      ("one/deploy.pem", ("left_out", "secret-looking")), ("two/code.py", ("files", "owned-path"))):
        same(reasons(listing, f"work-a/{rel}"), [want], rel)
    expect(not any("/.git/" in p for g in ("files", "left_out", "elsewhere") for p in paths_of(listing, g)),
           "an entry inside .git was listed")

    # Every name the credential hook refuses is left out too, and its exceptions are taken.
    allowed, refused = hook_patterns()
    expect(len(refused) > 25 and len(allowed) > 5, f"read {len(refused)} and {len(allowed)} patterns of the hook")
    for pattern in refused:
        sample = pattern.replace("*/", "proj-a/", 1).replace("*", "x")
        expect(box.mod.secret_looking(sample), f"the hook refuses {pattern}, and {sample} is taken")
    for pattern in allowed:
        sample = pattern.replace("*/", "proj-a/", 1).replace("*", "x")
        expect(not box.mod.secret_looking(sample), f"the hook lets {pattern} through, and {sample} is left out")
    for name in (".npmrc .yarnrc.yml .pypirc .netrc _netrc .git-credentials .env.anything .envrc .pgpass .my.cnf "
                 ".htpasswd credentials credentials.json client_secret_1.json service-account-1.json "
                 "service_account.json kubeconfig .kube/config .docker/config.json .azure/token .gnupg/ring "
                 "gcloud/token prod.tfvars state.tfstate state.tfstate.backup secrets.yaml my.jks my.p8 my.ppk "
                 "my.kdbx my.ovpn").split():
        for spelled in (name, name.upper()):
            expect(box.mod.secret_looking(f"work-a/repo/{spelled}"), f"{spelled} is taken")
    for name in ("environment.md", "notes/keys.md", "docker/compose.yml", "credential-policy.md", "tfvars.md"):
        expect(not box.mod.secret_looking(f"work-a/repo/{name}"), f"{name} is left out")


def hook_patterns() -> tuple:
    """(the path patterns the credential hook lets through, those it refuses), read from its
    `case` blocks on the file path."""
    text = CREDENTIAL_HOOK.read_text(encoding="utf-8")
    allowed, refused = [], []
    for block in text.split('case "$FILE_PATH" in')[1:]:
        for branch in block.split("esac")[0].split(";;"):
            lines = [line.strip() for line in branch.splitlines() if line.strip() and not line.strip().startswith("#")]
            if lines and lines[0].endswith(")"):
                (allowed if "exit 0" in branch else refused).extend(lines[0][:-1].split("|"))
    return allowed, refused


@arm(('elif not stat.S_ISREG(info.st_mode):\n            reason = "special-file"', 'elif False:\n            reason = ""'),
     ('elif stat.S_ISLNK(info.st_mode):\n            reason = "symbolic-link"', 'elif False:\n            reason = ""'))
def export_never_opens_a_special_file(box):
    notes = box.root / "proj-a/notes"
    os.mkfifo(notes / "pipe")
    for name, target in (("to-file", "plan-a.md"), ("to-folder", ".."), ("to-nothing", "gone"),
                         ("to-other", "../../proj-b/PROJECT.md")):
        os.symlink(target, notes / name)
    short = tempfile.mkdtemp(dir="/tmp")                 # a socket's own path has to be short
    try:
        sock = socket.socket(socket.AF_UNIX)
        sock.bind(os.path.join(short, "s"))
        os.rename(os.path.join(short, "s"), notes / "socket")
        sock.close()
    finally:
        shutil.rmtree(short)
    # A pipe can be opened for writing without waiting only while a reader has it open. So this
    # end finds out whether the tool opened it, and lets it go on if it did.
    done, was_opened = [], False
    run = threading.Thread(target=lambda: done.append(box.list()))
    run.start()
    while run.is_alive():
        try:
            os.close(os.open(notes / "pipe", os.O_WRONLY | os.O_NONBLOCK))
            was_opened = True
        except OSError:
            pass
        run.join(0.01)
    expect(done and not was_opened, "the tool opened a pipe")
    for name, reason in (("pipe", "special-file"), ("socket", "special-file"), ("to-file", "symbolic-link"),
                         ("to-folder", "symbolic-link"), ("to-nothing", "symbolic-link"),
                         ("to-other", "symbolic-link")):
        same(reasons(done[0], f"proj-a/notes/{name}"), [("left_out", reason)], name)


# --------------------------------------------------------------------------- #
# Who owns what.
# --------------------------------------------------------------------------- #

@arm(('names = sorted(os.listdir(handle), key=_bytes)', 'names = sorted(n for n in os.listdir(handle) if n != "ignored.txt")'),
     ('self.not_own(rel, self.unread(self.around(path), "changed-while-listing" if gone else "folder-unreadable"))', 'pass'),
     ('self.empty.append(rel)', 'pass'),
     ('if identity in self.seen:', 'if False:'))
def export_places_every_entry_once(box):
    box.steady()
    everything(box)
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home", "work-a", "work-a/repo")))
    (box.ws / "work-a/repo/empty").mkdir()               # in two owned folders
    locked = box.root / "proj-a/locked"
    box.write("projects/proj-a/locked/inner.md")
    locked.chmod(0)
    try:
        for oid in ("org-a", "org-b"):
            listing = box.list(oid)
            want, tops = [], [box.root] + ([box.ws / "work-a"] if oid == "org-a" else [])
            for top in tops:
                for here, folders, names in os.walk(top):
                    git = [n for n in folders if n == ".git"]
                    links = [n for n in folders if os.path.islink(os.path.join(here, n))]
                    folders[:] = [n for n in folders if n not in git]
                    shut = [n for n in folders if n == "locked" and oid == "org-a"]          # named by its owner's list
                    want += [os.path.relpath(os.path.join(here, n), box.ws) for n in names + git + links + shut]
            got = [p for g in ("files", "left_out", "leftovers", "elsewhere") for p in paths_of(listing, g)
                   if p and ":" not in p]
            same(sorted(got), sorted(want), f"the entries of {oid}'s listing")
            same([(r.reason, r.detail) for r in listing.elsewhere if not r.path],
                 [("folder-unreadable", "owner=org-a")] if oid == "org-b" else [], f"the entries without a path, {oid}")
            numbers = [r.number for g in ("left_out", "leftovers", "elsewhere") for r in getattr(listing, g)
                       if r.reason != "platform"]
            same(sorted(numbers), list(range(1, len(numbers) + 1)), "the numbers")
        same(paths_of_empty(box.list()), ["projects/proj-a/empty", "work-a/repo/empty"], "empty folders")
        same(paths_of_empty(box.list("org-b")), [], "empty folders of the other organization")
    finally:
        locked.chmod(0o700)


def paths_of_empty(listing) -> list:
    return list(listing.empty_folders)


@arm(('if res.organization_id != self.head:\n            return _Verdict("another-organization"', 'if False:\n            return _Verdict("another-organization"'),
     ('return _Verdict("unclassified" if res.rung == "none" else "neutral"), res', 'return OWN, res'),
     ('return ("left_out", "derived", OWN) if owner == self.head else (', 'return ("files", "other", OWN) if owner == self.head else ('))
def export_takes_only_this_organization(box):
    box.steady()
    everything(box)
    a, b = box.list("org-a"), box.list("org-b")
    for rel, for_a, for_b in (
            ("_config/org-a.md", ("files", "organization-record"), ("elsewhere", "another-organization")),
            ("_config/port-a/portfolio-record.md", ("files", "portfolio"), ("elsewhere", "another-organization")),
            ("_config/port-a/PORTFOLIO.md", ("left_out", "derived"), ("elsewhere", "another-organization")),
            ("_pmo/people/person-a.md", ("files", "person"), ("elsewhere", "another-organization")),
            ("_pmo/systems/system-a.md", ("files", "system"), ("elsewhere", "another-organization")),
            ("_pmo/vendors/vendor-a.md", ("files", "vendor"), ("elsewhere", "another-organization")),
            ("_pmo/page-a.md", ("files", "shared-page"), ("elsewhere", "another-organization")),
            ("proj-a/PROJECT.md", ("files", "project"), ("elsewhere", "another-organization")),
            ("proj-a/01-Governance/raid.md", ("files", "project"), ("elsewhere", "another-organization")),
            ("org-a-home/_config/HANDOFF.md", ("files", "home"), ("elsewhere", "another-organization")),
            ("proj-b/notes/plan-b.md", ("elsewhere", "another-organization"), ("files", "project")),
            ("_pmo/page-neutral.md", ("elsewhere", "neutral"), ("elsewhere", "neutral")),
            ("_pmo/page-unkeyed.md", ("elsewhere", "unassigned"), ("elsewhere", "unassigned")),
            ("_pmo/page-odd.md", ("elsewhere", "unplaceable"), ("elsewhere", "unplaceable")),
            ("CLAUDE.md", ("elsewhere", "unclassified"), ("elsewhere", "unclassified"))):
        same(reasons(a, rel), [for_a], f"{rel} for org-a")
        same(reasons(b, rel), [for_b], f"{rel} for org-b")
    same(reasons(a, "work-a/repo/tracked.txt"), [("files", "owned-path")], "an owned folder outside the projects")
    same(opened(a), ["unassigned", "unclassified", "unplaceable"], "what waits")
    same([r[:2] for r in a.open], [r[:2] for r in b.open], "both organizations see the same open rows")

    # Nothing of the others is in the bundle, in no form.
    with_shared_files(box)
    folder = box.bundle()
    held = b"".join([n.encode() + data for n, data in files_in(folder).items()])
    for planted in ("plan of b", "plan-b", "proj-b", "handoff of b", "page of nobody", "page-unkeyed", "neutral page",
                    "page-neutral", "page-odd", "workspace text", "org-b", "roster-b", "track-b", "Composed for"):
        expect(planted.encode() not in held, f"the bundle holds {planted!r}")
    expect(b"plan of a" in held and b"page of a" in held, "the bundle holds nothing of its own")

    # A composed file of an archived portfolio is still that portfolio's.
    box.write("projects/_config/port-b/portfolio-record.md", box.portfolio("b", "archived"))
    same(reasons(box.list("org-b"), "_config/port-b/PORTFOLIO.md"), [("left_out", "derived")], "composed, archived")


@arm(('if row.kind == "organization-record" and not protection:', 'if False:'),
     ('if row.kind == "organization-record" and not protection:', 'if row.kind == "organization-record":'),
     ('{"altered": "protection-removed"} if row.path in altered', '{"altered": "protection-removed"} if False'))
def export_leaves_the_known_names_behind(box):
    """The names an organization is known by stay behind, unless the operator keeps them."""
    box.steady()
    everything(box)
    with_shared_files(box)

    def protected(extra, *more) -> tuple:
        text = org("org-a", owned=("projects/org-a-home", "work-a"), extra=extra)
        box.write("projects/_config/org-a.md", text)
        name = f"kept-{len(os.listdir(box.out))}"
        folder = box.bundle(name, *more)
        row, = [f for f in manifest_of(folder)["files"] if f["kind"] == "organization-record"]
        copy = (folder / "files/projects/_config/org-a.md").read_text(encoding="utf-8")
        same(row["bytes"], len(copy.encode()), "the record's size in the manifest")
        return row.get("altered"), copy, text
    plain = org("org-a", owned=("projects/org-a-home", "work-a"))
    same(protected(PROTECTION.format("A"))[:2], ("protection-removed", plain), "a record with protection entries")
    altered, copy, text = protected(PROTECTION.format("A"), "--with-protection")
    same((altered, copy), (None, text), "the same with --with-protection")
    same(protected("")[:2], (None, plain), "a record with none")
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home", "work-a"),
                                               extra='"protection": [{kind: name, value: planted-a}]'))
    code, out, err = box.run("--bundle", box.out / "odd", "--accept", box.mod.listing_digest(box.list()))
    same((code, out, err.split(":")[0]), (1, "", "EXPORT-STOP class=protection-unreadable"), "a block nothing can cut out")
    box.write("projects/_config/org-a.md", plain)


@arm(('doubt = self.file_doubt(path, key, res) if self.count > 1 else None', 'doubt = None'),
     ('beside = path + harness().SIDECAR_SUFFIX', 'beside = path + ".none"'),
     ('return self.judge(subject)', 'pass'))
def export_reads_the_own_key_of_a_file(box):
    """A file's own key: on a page, in a text file with a block, and in a sidecar."""
    box.steady()
    box.write("projects/_config/port-b/portfolio-record.md", box.portfolio("b", "archived"))
    box.write("projects/_config/org-c.md", org("org-c", "archived"))
    box.write("projects/_config/org-b.md", org("org-b", owned=("projects/org-b-home",), supersedes="org-c"))
    taken, waits = ("files", "project"), ("elsewhere", "unplaceable")
    for key, page, sidecar in ((None, taken, taken), ("", taken, taken), ("org-a", taken, taken),
                               ("org-b", waits, waits), ("neutral", waits, waits), ("org-x", waits, waits),
                               ("org-a # note", waits, waits)):
        text = "a page\n" if key is None else rec("a page\n", owner_org_id=key)
        box.write("projects/proj-a/key.md", text)
        box.write("projects/proj-a/key.txt", text)
        box.write("projects/proj-a/key.txt.meta.yml", "title: x\n")
        box.write("projects/proj-a/image.png", b"\x89PNG\r\n")
        box.write("projects/proj-a/image.png.meta.yml", "title: x\n" if key is None else f"owner_org_id: {key}\n")
        listing = box.list()
        for name, want in (("key.md", page), ("key.txt", page), ("key.txt.meta.yml", page), ("image.png", sidecar),
                           ("image.png.meta.yml", sidecar)):
            same(reasons(listing, f"proj-a/{name}"), [want], f"{name} with the key {key!r}")
    box.write("projects/proj-b/old.md", rec(owner_org_id="org-c"))
    same(reasons(box.list("org-b"), "proj-b/old.md"), [taken], "a replaced id's key")


@arm(('doubt = self.project_doubt(path, folder, res) if self.count > 1 else None', 'doubt = None'),
     ('if key:\n            return self.key_doubt(key, res, "project-owner-unclear")', 'if key:\n            return None'),
     ('or res.rung == "owned-paths":\n            return None', 'or False:\n            return None'),
     ('return _Verdict("project-owner-unclear", f"placed={res.organization_id} own-key=none")', 'return None'))
def export_waits_for_an_unclear_project(box):
    box.steady()
    box.write("projects/_config/port-b/portfolio-record.md", box.portfolio("b", "archived"))
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home", "projects/own-a")))
    box.write("projects/_config/org-b.md", org("org-b", owned=("projects/org-b-home", "projects/own-b")))
    waits, other = ("elsewhere", "project-owner-unclear"), ("elsewhere", "another-organization")
    taken, odd = ("files", "project"), ("elsewhere", "unplaceable")
    rows = (("p1", {}, waits, waits), ("p2", {"owner_org_id": "org-b"}, waits, waits),
            ("p3", {"owner_org_id": "neutral"}, waits, waits), ("p4", {"owner_org_id": "org-x"}, waits, waits),
            ("p5", {"owner_org_id": "org-a # x"}, waits, waits), ("p6", {"owner_org_id": "org-a"}, taken, other),
            ("p7", {"portfolio_id": "port-a"}, taken, other),
            ("p8", {"portfolio_id": "port-a", "owner_org_id": "org-b"}, waits, waits),
            ("p9", {"portfolio_id": "port-b"}, other, taken), ("own-a/in", {}, taken, other),
            ("own-b/in", {}, odd, odd))
    for name, keys, _a, _b in rows:
        box.project(name, **keys)
        box.write(f"projects/{name}/page.md")
        box.write(f"projects/{name}/.git/config")
        os.symlink("page.md", box.root / name / "link")
    box.write("projects/p10/PROJECT.md", "no block\n")
    a, b = box.list("org-a"), box.list("org-b")
    for name, _keys, for_a, for_b in rows + (("p10", {}, waits, waits),):
        for listing, want in ((a, for_a), (b, for_b)):
            who = listing.organization_id
            same(reasons(listing, f"{name}/PROJECT.md"), [want], f"{name}'s record for {who}")
            if name != "p10":
                same(reasons(listing, f"{name}/page.md"), [want], f"{name}'s page for {who}")
                for entry, reason in ((".git", "git-data"), ("link", "symbolic-link")):
                    own = [("left_out", reason)] if want == taken else [want]
                    same(reasons(listing, f"{name}/{entry}"), own, f"{name}'s {entry} for {who}")
    same([r for r in a.open], [r for r in b.open], "both organizations see the same open rows")
    detail = {r.path: r.detail for r in a.open}
    for name, want in (("p1", "placed=org-a own-key=none"), ("p2", "placed=org-a own-key=org-b"),
                       ("p3", "placed=org-a own-key=neutral"), ("p4", "placed=org-a own-key=unresolved"),
                       ("p5", "placed=org-a own-key=polluted")):
        same(detail[f"projects/{name}/PROJECT.md"], want, f"{name}'s detail")

    # With two active portfolios there is no default, so nothing waits for this reason.
    box.write("projects/_config/port-b/portfolio-record.md", box.portfolio("b"))
    a, b = box.list("org-a"), box.list("org-b")
    same([reasons(a, "p1/page.md"), reasons(b, "p2/page.md"), reasons(a, "p2/page.md")],
         [[("elsewhere", "unassigned")], [taken], [other]], "with two active portfolios")
    expect("project-owner-unclear" not in
           [r.reason for r in a.open if not r.path.startswith("projects/p8/")], "a project waits with no default")
    second = Box(box.tmp / "second", box.mod)
    second.steady()
    repairs(second)
    second.still_steady()


def repairs(box) -> None:
    """Each repair the guide names, on a project that waits: afterwards it is in the right
    organization's export, and only there."""
    def project(name, **keys):
        box.project(name, **keys)
        same({oid for oid in ids if ("files", "project") in reasons(box.list(oid), f"{name}/PROJECT.md")}, set(),
             f"{name} before its repair")

    def settled(name, owner):
        for oid in ids:
            same(reasons(box.list(oid), f"{name}/PROJECT.md"),
                 [("files", "project") if oid == owner else ("elsewhere", "another-organization")],
                 f"{name} for {oid} after its repair")

    def refused(name):
        same(harness_run(box, "--clear-key", f"{name}/PROJECT.md")[0], 1, f"--clear-key on {name}")

    ids = ("org-a", "org-b", "org-c")
    box.write("projects/_config/org-c.md", org("org-c"))
    record = box.write("projects/_config/port-b/portfolio-record.md", box.portfolio("b", "archived"))
    project("r1")                                        # its portfolio's, named by nothing
    box.project("r1", portfolio_id="port-a")
    settled("r1", "org-a")
    project("r2", portfolio_id="port-a", owner_org_id="org-b")       # the same, with a wrong key
    refused("r2")
    box.project("r2", portfolio_id="port-a")
    settled("r2", "org-a")
    project("r3", owner_org_id="org-b")                  # another's, whose portfolio is archived
    box.project("r3", portfolio_id="port-b", owner_org_id="org-b")
    settled("r3", "org-b")
    harnessed(box, "--clear-key", "r3/PROJECT.md")       # the key now only repeats it
    settled("r3", "org-b")
    project("r4", owner_org_id="neutral")                # a key that names no organization
    refused("r4")
    box.project("r4", portfolio_id="port-b")
    settled("r4", "org-b")
    project("r5", owner_org_id="org-c")                  # another's, which has no Portfolio record
    box.write("projects/_config/port-c/portfolio-record.md",
              rec(entity_type="Portfolio", portfolio_id="port-c", lifecycle_state="archived"))
    box.project("r5", portfolio_id="port-c", owner_org_id="org-c")
    harnessed(box, "--set-key", "org-c", "_config/port-c/portfolio-record.md")
    expect(b"owner_org_id" not in (box.root / "r5/PROJECT.md").read_bytes(), "the project's own key is still there")
    settled("r5", "org-c")
    record.write_text(box.portfolio("b"))                # both active: the move does it
    project("r6", portfolio_id="port-a", owner_org_id="org-b")
    harnessed(box, "--move-record", "org-b", "r6/PROJECT.md", "--portfolio", "port-b")
    settled("r6", "org-b")


@arm(('self.head = self.heads[organization_id]', 'self.head = organization_id'),
     ('elif owner != self.head:\n                self.elsewhere.append(Elsewhere(None, here,', 'elif row[4] != self.head:\n                self.elsewhere.append(Elsewhere(None, here,'),
     ('if name in self.chain:', 'if name == self.head:'),
     ('owner, rows, unowned = g.roster_owner(entry, heads, orgs, head_of, keys)', 'owner, rows, unowned = entry["hint"] or None, [], False'),
     ('"replaced_ids": list(listing.replaced_ids)', '"replaced_ids": []'))
def export_follows_replaced_ids(box):
    box.write("projects/_config/org-old.md", org("org-old", "archived", owned=("work-old",)))
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home",), supersedes="org-old"))
    box.write("projects/_config/port-old/record.md", box.portfolio("old", owner="org-old"))
    box.project("proj-old", portfolio_id="port-old")
    box.write("projects/_pmo/page-old.md", rec(owner_org_id="org-old"))
    box.write("work-old/note.txt")
    box.write("pmo-instance/ambient/org-old/state.json", "{}")
    box.write("pmo-instance/people-roster.yaml",
              'people:\n  - person_id: someone\n    owner_org_hint: org-old\n')
    box.put(box.config / "operator.toml", trackers(("old", "org-old")))
    current, asked_old = box.list("org-a"), box.list("org-old")
    same(current, asked_old, "the listing by the current id and by the replaced one")
    same((current.organization_id, current.replaced_ids, current.state), ("org-a", ("org-old",), "active"), "the ids")
    for path, want in (("proj-old/PROJECT.md", ("files", "project")), ("_pmo/page-old.md", ("files", "shared-page")),
                       ("_config/org-old.md", ("files", "organization-record")),
                       ("work-old/note.txt", ("files", "owned-path")),
                       ("roster:someone", ("parts", "people-roster")),
                       ("config:operator.toml#old", ("parts", "trackers")),
                       ("state:ambient/org-old", ("leftovers", "task-state org-a"))):
        same(reasons(current, path), [want], path)
    same(manifest_of(box.bundle())["organization"], {"id": "org-a", "replaced_ids": ["org-old"], "state": "active"}, "the manifest")


@arm(('if path in spelled or (info.st_dev, info.st_ino) in spelled.values():', 'if path in spelled:'),
     ('if path in spelled or (info.st_dev, info.st_ino) in spelled.values():', 'if (info.st_dev, info.st_ino) in spelled.values():'),
     ('        if path in spelled or (info.st_dev, info.st_ino) in spelled.values():\n            return\n', ''),
     ('spelled = self.entered.setdefault(unicodedata.normalize("NFC", path), {})', 'spelled = self.entered.setdefault("", {})'),
     ('for folder, reason in dict.fromkeys(self.owned_folders()):', 'for folder, reason in self.owned_folders():'),
     ('                self.entry(folder, info)                 # a record may own a single file\n', '                pass\n'))
def export_lists_an_owned_file_once(box):
    """A file, one that stays behind, one that cannot be read, one two organizations own, and two
    names of one file, each reached in every way `owned_paths` can."""
    box.steady()
    kinds = {"note.txt": [("files", "owned-path")], "twin.txt": [("files", "owned-path")],
             "local.pem": [("left_out", "secret-looking")], "shut.txt": [("left_out", "file-unreadable")],
             "both.txt": [("elsewhere", "unplaceable")]}
    for name in kinds:
        box.write(f"work-a/{name}")
    os.unlink(box.ws / "work-a/twin.txt")
    os.link(box.ws / "work-a/note.txt", box.ws / "work-a/twin.txt")
    box.write("projects/_config/org-b.md", org("org-b", owned=("projects/org-b-home", "work-a/both.txt")))

    def owns(current, replaced=()):
        box.write("projects/_config/org-old.md", org("org-old", "archived", owned=replaced))
        box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home", *current), supersedes="org-old"))
    files, folder = tuple(f"work-a/{name}" for name in kinds), ("work-a",)
    shut = box.ws / "work-a/shut.txt"
    shut.chmod(0)
    try:
        for way, *owned in (("the files alone", files), ("each file twice", files + files), ("the files, then their folder", files + folder),
                            ("the folder, then its files", folder + files), ("the files in both records", files, files),
                            ("the folder in the replaced record", files, folder), ("the files in the replaced one", folder, files),
                            ("a dot in the path", files + tuple(f.replace("/", "/./") for f in files))):
            owns(*owned)
            listing = box.list()
            for name, want in kinds.items():
                same(reasons(listing, f"work-a/{name}"), want, f"{name}, {way}")
            same(sorted((r.reason, r.path) for r in listing.open),
                 [("file-unreadable", "work-a/shut.txt"), ("unplaceable", "work-a/both.txt")], f"what waits, {way}")
    finally:
        shut.chmod(0o600)
    owns(("work-gone",), ("work-gone",))
    same(opened(box.list()), ["owned-path-absent"], "a path that is not there, in both records")
    # A name in Unicode's two forms: a Mac's disk finds the one file under both.
    composed = "work-a/caf\u00e9.txt"
    box.write(unicodedata.normalize("NFD", composed))
    owns((composed, "work-a"))
    same([unicodedata.normalize("NFC", r.path) for r in box.list().files if "/caf" in r.path], [composed], "one name in two forms")
    # An editor puts a new file in the place of the old one, between the two times it is met.
    owns(files + folder)
    tree = box.mod._Lister.tree

    def saved_again(self, top):
        if top == str(box.ws / "work-a"):
            os.replace(box.put(box.tmp / "saved.txt", "text\n"), box.ws / "work-a/note.txt")
        return tree(self, top)
    with patched(box.mod._Lister, "tree", saved_again):
        same(reasons(box.list(), "work-a/note.txt"), kinds["note.txt"], "a file that was saved again meanwhile")
    folder = box.bundle()
    same(sum(f["path"] == "work-a/note.txt" for f in manifest_of(folder)["files"]), 1, "the file in the manifest")
    same(box.verify(folder, box.seal)[0], 0, "the check of its bundle")


SHARED = ("SESSION_STATE.md", "CORRECTIONS.md", "SWAP_HANDOFF.md", "PORTFOLIO.md", "releases", "releases/plan.md", "port-a",
          "port-shared", ".disposal", ".migration-harness-journal.jsonl", "org-a.md", "org-b.md", "org-c.md", "not-there/at-all")


@arm(('        shared = lister.owned_and_shared() if lister.count > 1 else []\n', '        shared = []\n'),
     ('lister.owned_and_shared() if lister.count > 1 else []', 'lister.owned_and_shared()'),
     ('if any(inside(Path(a), Path(b)) or inside(Path(b), Path(a))', 'if any(inside(Path(a), Path(b))'),
     ('if any(inside(Path(a), Path(b)) or inside(Path(b), Path(a))', 'if any(inside(Path(b), Path(a))'),
     ('config, inside = os.path.join(self.root, CONFIG), harness()._inside', 'config, inside = os.path.join(self.root, CONFIG), lambda p, f: p == f or f in p.parents'),
     ('config, inside = os.path.join(self.root, CONFIG), harness()._inside', 'config, inside = os.path.join(self.root, CONFIG), lambda p, f: str(p).startswith(str(f))'),
     ('for a in {str(lexical), os.path.realpath(lexical)} for b', 'for a in {str(lexical)} for b'),
     ('for a in {str(lexical), os.path.realpath(lexical)} for b', 'for a in {os.path.realpath(lexical)} for b'),
     ('[config] + [entry.path for entry in entries if entry.is_symlink()]', '[config]'),
     ('        shared += [os.path.join(self.root, record) for record, _state, _target in self.orgs.values()]\n', ''),
     ('        shared = {config, *map(os.path.realpath, shared)}\n        out = []\n        for oid in sorted(self.orgs):',
      '        shared = {config, *map(os.path.realpath, shared)}\n        out = []\n        for oid in sorted(self.chain):'),
     ('        raise ListingError(exc.cls) from exc             # a preview prints no path, to nobody\n', '        raise\n'))
def export_gives_no_listing_while_a_record_owns_what_is_shared(box):
    """The projects' `_config` folder holds every organization's record and what they all share. While
    an owned path of any record is that folder, holds it or lies in it, nobody gets a listing."""
    box.steady()
    box.write("projects/_config/org-c.md", org("org-c"))
    for name in ("SESSION_STATE.md", "CORRECTIONS.md", "SWAP_HANDOFF.md", "PORTFOLIO.md", "releases/plan.md",
                 "port-shared/notes.md"):
        box.write(f"projects/_config/{name}")
    (box.root / "_config/.disposal").mkdir()

    def owns(oid, *paths) -> None:
        for one in ("org-a", "org-b"):
            box.write(f"projects/_config/{one}.md", org(one, owned=(f"projects/{one}-home", *(paths if one == oid else ()))))

    def named(*paths, by="org-b", asked="org-a") -> list:
        """The owned paths the refusal names while `by` owns `paths` too; [] for a listing."""
        owns(by, *paths)
        try:
            box.list(asked)
        except box.mod.ListingError as exc:
            same(exc.cls, "owned-path-shared", f"the refusal while {by} owns {paths}")
            begins = f"  projects/_config/{by}.md owns:  "
            expect(all(line.startswith(begins) for line in exc.lines), f"the lines: {exc.lines}")
            return sorted(line[len(begins):].split("  (shared through the link ")[0] for line in exc.lines)
        return []

    def judged(what, shared, own=()) -> None:
        """Of all these paths of one record, the refusal names each shared one and none of its own."""
        same(named(*shared, *own), sorted({os.path.normpath(path) for path in shared}), what)

    # Each organization's listing, whoever's record it is.
    for by, asked in (("org-a", "org-a"), ("org-a", "org-b"), ("org-b", "org-a"), ("org-b", "org-c")):
        same(named("projects/_config/org-c.md", by=by, asked=asked), ["projects/_config/org-c.md"], f"{by} owns another's record, for {asked}")
    # What stays an ordinary owned folder, a name that only looks like the shared one included.
    ordinary = ("projects/_config-old", "projects/_configs/x", "projects/org-b-home/_config", "work-a", "_config", "projects/note.md",
                "projects/proj-b", "projects/not-there")
    for path in ordinary:
        if path not in ("_config", "projects/not-there"):
            box.write(path if path.endswith(".md") else f"{path}/a-file.md")
    judged("control: ordinary owned folders", (), ordinary)
    # Every shared entry by its own path, the same places in other spellings, and through links.
    judged("shared places", ("projects/_config", "projects", ".", *(f"projects/_config/{name}" for name in SHARED)), ordinary)
    judged("shared places in other spellings", ("./projects/./_config/", "projects/_CONFIG/org-a.md", "PROJECTS", "projects/_Config",
                                                "projects/_config/correctionS.md", "projects//_config/releases"), ordinary)
    links = {"caf\u00e9": ("projects", "cafe\u0301/_config"), "projects/conf": ("_config", "projects/conf"),
             "projects/up": ("..", "projects/up"), "projects/one": ("_config/CORRECTIONS.md", "projects/one"),
             "projects/two": ("conf", "projects/two/not-there"), "projects/_config/port-a/out": ("../../../work-a", "projects/_config/port-a/out")}
    for link, (target, _path) in links.items():
        os.symlink(target, box.ws / link)
    judged("shared places through links", tuple(path for _target, path in links.values()), ordinary)
    for link in links:
        os.unlink(box.ws / link)

    # A place in _config that is a link: a folder of records, one record, a shared file, or all of it.
    record, config = box.root / "_config/org-c.md", box.root / "_config"
    corrections = config / "CORRECTIONS.md"
    for what, file, real, place in (("a folder of records", record, "orgs/org-c.md", config / "orgs"),
                                    ("a record", record, "org-c.md", config / "port-b/org-c.md"),
                                    ("a shared file", corrections, "corrections.md", corrections)):
        for folder, want in ((box.root / "org-b-home", ["projects/org-b-home"]), (box.ws / "work-a", [])):
            there = file.rename(box.put(folder / real, ""))
            os.symlink(there.parent if place.name == "orgs" else there, place)
            same(named(), want, f"{what} behind a link, in {folder.name}")
            place.unlink()
            there.rename(file)
    config.rename(box.ws / "shared")
    os.symlink("../shared", config)
    judged("a _config folder that is a link", ("shared/releases", "projects/_config"), ("work-a",))

    # The command: every act is refused, and only a list names the record, to the operator alone.
    owns("org-b", "shared/releases")
    for more in ((), ("--list-to", box.out / "list"), ("--bundle", box.out / "bundle")):
        for agent in (False, True) if not more else (False,):
            code, out, err = box.run(*more, agent=agent)
            same((code, out, err.split(":")[0]), (1, "", "EXPORT-STOP class=owned-path-shared"), f"the command with {more[:1]}")
            expect("Correct owned_paths in that record" in err, f"the message does not say what to do: {err}")
            same("projects/_config/org-b.md owns:  shared/releases" in err, bool(more), f"whether the record is named, with {more[:1]}: {err}")
    same(os.listdir(box.out), [], "what the refused commands left")

    # With one organization nothing changes.
    owns("org-a", "projects")
    for name in ("org-b.md", "org-c.md"):
        (config / name).unlink()
    box.write("projects/_config/port-b/portfolio-record.md", box.portfolio("b", owner="org-a"))
    same(opened(box.list()), ["ownership-not-checked"], "one organization that owns the projects folder")


@arm(('for link in self.links_to(str(lexical), places)]\n', 'for link in [""]]\n'),
     ('        if meets(config, os.path.realpath(config)):\n', '        if False:\n'),
     ('        for place in places[1:]:\n', '        for place in places[1:2]:\n'),
     ('{self.rel(step) for step in steps if os.path.islink(step)}', '{self.rel(place)}'),
     ('for a in {owned, os.path.realpath(owned)} for b in others)', 'for a in {owned} for b in others)'),
     ('(f"  (shared through the link {link})" if link else "")', '""'),
     ('But when a link is named, the owned path is right and stays: remove the link, "', '"'))
def export_names_the_link_that_makes_a_path_shared(box):
    """A link in `_config` makes what it leads to shared, and stops every listing. The records are
    right then: the operator's own list names the link, and to remove it is enough."""
    box.steady()
    config, link = box.root / "_config", box.root / "_config/short-cut"
    box.write("projects/org-b-home/notes.md")
    box.write("projects/_config/releases/plan.md")
    (box.ws / "nobodys").mkdir()
    homes = {oid: (f"projects/{oid}-home",) for oid in ("org-a", "org-b")}

    def records(**more) -> None:
        for oid, home in homes.items():
            box.write(f"projects/_config/{oid}.md", org(oid, owned=home + more.get(oid[-1], ())))

    def lines(asked) -> list:
        try:
            box.list(asked)
        except box.mod.ListingError as exc:
            same(exc.cls, "owned-path-shared", "the refusal")
            return list(exc.lines)
        return []

    def line(oid, path, *links) -> list:
        return [f"  projects/_config/{oid}.md owns:  {path}" + through
                for through in ([f"  (shared through the link projects/_config/{name})" for name in links] or [""])]

    def named(what, want) -> None:
        for asked in homes:
            same(lines(asked), want, f"{what}, for {asked}")
    records()
    named("control: no link", [])
    a, b = line("org-a", *homes["org-a"], "short-cut"), line("org-b", *homes["org-b"], "short-cut")
    for what, target, want in (("a link to org-a's home", "../org-a-home", a),
                               ("a link to a file in org-b's home", "../org-b-home/notes.md", b),
                               ("a link to the workspace", "../..", a + b),
                               ("a link by its full path", str(box.root / "org-a-home"), a),
                               ("control: a link to a folder nobody owns", "../../nobodys", []),
                               ("control: a link out of the workspace", str(box.out), [])):
        os.symlink(target, link)
        named(what, want)
        link.unlink()
        named(f"{what}, once it is removed", [])

    # Two links to one place, a path that is wrong by itself beside one that a link makes wrong, and
    # an owned path that is itself a link to a folder below the one where the link in _config leads.
    os.symlink("../org-a-home", link)
    os.symlink("../org-a-home", config / "another")
    named("two links", line("org-a", *homes["org-a"], "another", "short-cut"))
    (config / "another").unlink()
    records(b=("projects/_config/releases", "projects/_config/short-cut"))
    named("both causes", a + line("org-b", "projects/_config/releases") + line("org-b", "projects/_config/short-cut"))
    box.write("projects/org-a-home/deep/x.md")
    os.symlink("projects/org-a-home/deep", box.ws / "beside")
    records(b=("beside",))
    named("an owned path that is a link", a + line("org-b", "beside", "short-cut"))
    records()

    # The command: the message has both ways out, and only a list names the link.
    for more in ((), ("--list-to", box.out / "list"), ("--bundle", box.out / "bundle")):
        code, out, err = box.run(*more)
        same((code, out, err.split(":")[0]), (1, "", "EXPORT-STOP class=owned-path-shared"), f"the command with {more[:1]}")
        same([words in err for words in ("Correct owned_paths in that record", "when a link is named, the owned path is right and stays: remove the link")],
             [True, True], f"the ways out in the message: {err}")
        same("projects/_config/short-cut" in err, bool(more), f"whether the link is named, with {more[:1]}: {err}")
    link.unlink()

    # A record behind a link one level down: the link is named, not the record it leads to.
    record = config / "org-b.md"
    there = record.rename(box.put(box.root / "org-a-home/records/org-b.md", ""))
    (config / "port-x").mkdir()
    os.symlink(there, config / "port-x/org-b.md")
    named("a record behind a link", line("org-a", *homes["org-a"], "port-x/org-b.md"))
    (config / "port-x/org-b.md").unlink()
    os.symlink(there.parent, config / "records")
    named("a folder of records behind a link", line("org-a", *homes["org-a"], "records"))
    (config / "records").unlink()
    there.rename(record)
    named("control: the record in its place", [])


def trackers(*rows, extra="") -> str:
    text = ""
    for tid, owner in rows:
        text += (f'[trackers.{tid}]  # a planted comment\nid = "{tid}"\nplatform = "jira"\nidentifier = "KEY"\n'
                 f'scope = "private"\n{extra}') + (f'organization = "{owner}"\n' if owner else "") + "\n"
    return text


@arm(('line[:end].rstrip(" \\t"), column if block', 'line, column if block'),
     ('inside = read.key in (', 'inside = inside or read.key in ('),
     ('            if inside:\n                entry.text.append(line)\n', '            if inside:\n'),
     ('elif owner != self.head:\n                self.elsewhere.append(Elsewhere(None, token,', 'elif False:\n                self.elsewhere.append(Elsewhere(None, token,'),
     ('elif unowned or rows:', 'elif unowned:'),
     ('except (OSError, h.HarnessStop):\n            return self.wait("config-unreadable", token,',
      'except (OSError, h.HarnessStop):\n            return max(token,'),
     ('            if inside:\n                entry.text.append(line)\n', '            if entry:\n                entry.text.append(line)\n'))
def export_takes_parts_only(box):
    box.write("projects/_pmo/people/person-k.md", rec(entity_type="Person", person_id="person-k", owner_org_id="org-a"))
    box.write("pmo-instance/people-roster.yaml", """people:
  # planted comment line
  - person_id: person-a
    preferred_name: { value: "Person A", source: operator }   # planted trailing comment
    roles: { value: ["Lead # one"], source: operator }
    owner_org_hint: org-a
    hours: |
      # not a comment

      Monday   # nor this

  - person_id: person-b
    preferred_name: { value: "Person B", source: operator }
    owner_org_hint: org-b
  - person_id: person-n
    preferred_name: { value: "Person N", source: operator }
  - person_id: person-x
    owner_org_hint: org-x
  - person_id: person-k
    owner_org_hint: org-b
  - person_id: operator-a
    owner_org_hint: org-a
  - person_id: person-z
    owner_org_hint: org-a
other_section:
    planted: text after the entries
    more: |
      planted text in a block of its own
""")
    box.put(box.config / "operator.toml", trackers(("one", "org-a"), ("two", "org-b"), ("none", None), ("odd", "org-x"),
                                                   extra='api_note = "planted key"\n'))
    a = box.list()
    text = {row.path: row.text for row in a.parts}
    same(sorted(text), ["config:operator.toml#one", "roster:person-a", "roster:person-z"], "the parts of org-a")
    same(text["roster:person-a"], '  - person_id: person-a\n    preferred_name: { value: "Person A", source: operator }\n'
         '    roles: { value: ["Lead # one"], source: operator }\n    owner_org_hint: org-a\n'
         '    hours: |\n      # not a comment\n\n      Monday   # nor this\n', "a roster entry")
    same(text["config:operator.toml#one"], '[trackers.one]\nid = "one"\nplatform = "jira"\nidentifier = "KEY"\n'
         'scope = "private"\norganization = "org-a"\n', "a tracker")
    expect("planted" not in "".join(text.values()), "a planted line is in a part")
    for path, want in (("roster:person-b", "another-organization"), ("roster:person-n", "unassigned"),
                       ("roster:person-x", "unplaceable"), ("roster:person-k", "unplaceable"),
                       ("roster:operator-a", "operator-entry"), ("config:operator.toml#two", "another-organization"),
                       ("config:operator.toml#none", "tracker-unbound"), ("config:operator.toml#odd", "unplaceable")):
        same(reasons(a, path), [("elsewhere", want)], path)
    same(sorted(r.path for r in a.open), ["config:operator.toml#none", "config:operator.toml#odd", "roster:person-k",
                                          "roster:person-n", "roster:person-x"], "what waits")
    # The two readers of the config disagree on a multi-line string.
    box.put(box.config / "operator.toml", trackers(("one", "org-a")) + 'text = """\n[trackers.two]\n"""\n')
    a = box.list()
    same([r.path for r in a.parts if r.name == "trackers"], [], "trackers of a config the readers disagree on")
    same([r.path for r in a.open if r.reason == "config-unreadable"], ["config:operator.toml"], "it waits")


BEE = "  - person_id: bee\n    owner_org_hint: org-b\n"
ZED = "  - person_id: zed\n    owner_org_hint: org-a\n"


def entry_of(*fields) -> str:
    """The roster entry of zed with these lines below its id."""
    return "  - person_id: zed\n" + "".join(f"    {line}\n" for line in fields)


UNCLEAR = tuple((what, f"people:\n{BEE}{text}", line) for what, line, text in (     # what, the roster, the line it waits with
    ("an id below the first line", 4, "  - roles: { value: [lead] }\n    person_id: zed\n    owner_org_hint: org-a\n"),
    ("an item in braces", 4, "  - { person_id: zed, owner_org_hint: org-a }\n"),
    ("a dash on a line of its own", 4, "  -\n    person_id: zed\n    owner_org_hint: org-a\n"),
    ("an item that is a word", 4, "  - zed\n"),
    ("a second id in one entry", 4, "    person_id: zed\n    owner_org_hint: org-a\n"),
    ("a second id in braces", 4, "    covers: { person_id: zed }\n"),
    ("an entry inside an entry", 5, "    covers:\n      - person_id: zed\n        owner_org_hint: org-a\n"),
    ("a second id in a block of text", 5, "    covers: |\n      person_id: zed\n"),
    ("an item further left", 4, " - person_id: zed\n   owner_org_hint: org-a\n"),
    ("a word further left", 4, " - zed\n"),
    ("a field further left", 6, entry_of("role: lead") + "   more: one\n"),
    ("two lists", 4, "people:\n  - { person_id: zed, owner_org_hint: org-a }\n"),
    ("two lists, one key in quotes", 4, "\"people\":\n  - { person_id: zed }\n"),
    ("an entry of another list", 5, "former:\n  - person_id: zed\n"),
    ("an entry in a second file", 5, "---\npeople:\n  - { person_id: zed }\n"),
    ("a second file after the end of the first", 5, "...\nmore: 1\n"),
    ("an entry beside the sign that ends a file", 4, "---  - person_id: zed\n    owner_org_hint: org-a\n"),
    ("such an entry with nothing below it", 4, "--- - person_id: zed\n"),
    ("a word beside the other sign", 4, "... person_id: zed\n"),
    ("a tab beside it", 4, "---\t- person_id: zed\n"),
    ("a second file that begins beside its sign", 4, "--- more: 1\n"),
    ("an id at the margin without its dash", 4, "person_id: zed\nrole: lead\n"),
    ("such an id, its key in quotes", 4, "\"person_id\": zed\n"),
    ("one in single quotes, a blank after it", 4, "'person_id' : zed\n"),
    ("one below a section of the operator's own", 6, "own:\n  - { person_id: x }\nperson_id: zed\n"),
    ("a person's line that ran into a word at the margin", 4, "yes  - person_id: zed\n    role: lead\n"),
    ("one that ran into a key in quotes", 4, "\"yes  - person_id\": zed\n    role: lead\n"),
    ("one that ran into another person's entry", 5, entry_of("own  - person_id: cee")),
    ("an id right behind a key", 5, entry_of("more:person_id: cee")),
    ("an id behind a key in braces", 5, entry_of('more: { a: "b", c: person_id: cee }')),
    ("an id behind a list in braces", 5, entry_of("more: { a: ['b'] person_id: cee }")),
    ("an id in braces after an apostrophe", 5, entry_of("more: { a: don't, person_id: cee, b: 'x' }")),
    ("an id in quotes in braces", 5, entry_of('more: { "person_id": "cee" }')),
    # A key of the file's own with a value on its line has nothing below it but the rest of a text.
    ("a field that lost its indentation, and the one below it", 6, entry_of() + "role: lead\n    team: one\n"),
    ("such a field in quotes, and an item with a key below it", 6, entry_of() + "role: \"lead\"\n      - id: one\n"),
    ("such a field in brackets, and the next entry", 6, entry_of() + "roles: [lead]\n  - person_id: cee\n"),
    ("such a field in braces, and an entry at the margin whose dash ran into it", 6,
     entry_of() + "er_org_hint: { value: org-b }\n- ---person_id: cee\n"),
    ("such a field, and an item that is a word at the margin", 6, entry_of() + "role: lead\n- one\n"),
    ("such a field with a comment and a blank line below it", 8, entry_of() + "role: lead   # a\n\n# b\n    team: one\n"),
    ("such a field with a block of text, and an item at the margin", 7, entry_of() + "notes: |\n      one\n- two\n"),
    ("a text that goes on, and a key below it", 7, entry_of() + "role: lead\n    of one\n    team: one\n"),
    # The id is one plain word.
    ("an id in quotes", 4, "  - person_id: \"zed\"\n    owner_org_hint: org-a\n"),
    ("an id in single quotes", 4, "  -  person_id:  'zed'\n     owner_org_hint: org-a\n"),
    ("an id in braces", 4, "  - person_id: { value: zed }\n    owner_org_hint: org-a\n"),
    ("an id with an anchor", 4, "  - person_id: &z zed\n    owner_org_hint: org-a\n"),
    ("an id with a tag", 4, "  - person_id: !!str zed\n    owner_org_hint: org-a\n"),
    ("an id and a comma", 4, "  - person_id: zed,\n    owner_org_hint: org-a\n"),
    ("an id and a second word", 4, "  - person_id: zed two\n    owner_org_hint: org-a\n"),
    ("an id that goes on below", 5, entry_of("  two", "owner_org_hint: org-a")),
    ("an id that begins with a hyphen", 4, "  - person_id: -zed\n    owner_org_hint: org-a\n"),
    ("an id key with an escape", 5, entry_of("\"person\\x5fid\": yes")),
    # The hint has two forms, and one place.
    ("another hint in the comment", 5, entry_of('owner_org_hint: { value: "org-b" }   # was { value: "org-a" }')),
    ("another key that ends in value", 5, entry_of('owner_org_hint: { value: "org-b", previous_value: "org-a" }')),
    ("a value inside a text", 5, entry_of('owner_org_hint: { value: "org-b", note: "value: org-a" }')),
    ("the value twice", 5, entry_of('owner_org_hint: { value: "org-b", value: "org-b" }')),
    ("the value again, its key in quotes", 5, entry_of('owner_org_hint: { value: "org-b", "value": "org-a" }')),
    ("the value in second place", 5, entry_of('owner_org_hint: { source: x, value: "org-b" }')),
    ("a value in braces of its own", 5, entry_of('owner_org_hint: { value: { value: "org-b" } }')),
    ("braces that close on the next line", 5, entry_of('owner_org_hint: { value: "org-b",', '  value: "org-a" }')),
    ("a hint and a second word", 5, entry_of("owner_org_hint: org-a two")),
    ("a hint and a comma", 5, entry_of("owner_org_hint: org-a,")),
    ("a hint that goes on below", 6, entry_of("owner_org_hint: org-a", "  two")),
    ("a hint that stands below its key", 6, entry_of("owner_org_hint:", "  org-a")),
    ("such a hint as a list", 6, entry_of("owner_org_hint:", "- org-a")),
    ("a hint in a block of text", 5, entry_of("owner_org_hint: >-", "  org-a")),
    ("a list in the hint's braces", 5, entry_of('owner_org_hint: { value: "unknown", seen: [org-b] }')),
    ("two hints", 6, entry_of("owner_org_hint: org-a", "owner_org_hint: org-a")),
    ("a hint whose key is in quotes", 5, entry_of('"owner_org_hint": org-a')),
    ("such a key in single quotes", 5, entry_of("'owner_org_hint' : org-a")),
    ("a hint and a blank before its colon", 5, entry_of("owner_org_hint : org-a")),
    ("such a hint after a plain one", 6, entry_of("owner_org_hint: org-b", "owner_org_hint : org-a")),
    ("a hint with a tag", 6, entry_of("owner_org_hint: org-b", "!!str owner_org_hint: org-a")),
    ("a hint with a question mark", 6, entry_of("owner_org_hint: org-b", "? owner_org_hint", ": org-a")),
    ("a hint with an escape in its key", 6, entry_of("owner_org_hint: org-b", '"owner\\x5forg_hint": org-a')),
    ("a hint merged in", 5, entry_of('<<: { "owner\\x5forg_hint": org-a }')),
    ("a hint further in", 6, entry_of("former:", "  owner_org_hint: org-a")),
    ("a hint in another field's braces", 5, entry_of("former: { owner_org_hint: org-a }")),
    ("the word in a text", 5, entry_of("notes: see owner_org_hint")),
    ("the word in a block of text", 6, entry_of("notes: |", "  owner_org_hint: org-a")),
    # A field that comes again may be the next person's, whose first line is gone.
    ("a field twice", 7, entry_of("role: lead", "team: one", "role: two")),
    ("a field twice, a blank before one colon", 6, entry_of("role: lead", "role : two")),
    ("a field twice, the first with nothing on its line", 7, entry_of("roles:", "- lead", "roles: [two]")),
    ("a hint after the list", 5, "defaults:\n    owner_org_hint: org-a\n"),
    ("a hint in a block of text after the list", 5, "notes: |\n    owner_org_hint: org-a\n"),
    ("a hint in a second file", 5, "---\n    owner_org_hint: org-a\n"),
    # What a line opens, it closes, and its end is a text file's.
    ("a text in quotes over two lines", 5, entry_of('notes: "one', 'owner_org_hint: org-a"')),
    ("such a text at the margin", 5, entry_of('notes: "one') + "- two\"\n  - { person_id: cee, owner_org_hint: org-a }\n"),
    ("one in single quotes, after two of them", 5, entry_of("notes: 'it''s", "owner_org_hint: org-a", "x'")),
    ("braces over two lines", 5, entry_of("more: { a: b,", "owner_org_hint: org-a }")),
    ("brackets over two lines", 5, entry_of("more: [ a,", "owner_org_hint: org-a ]")),
    ("brackets that a brace closes", 5, entry_of("more: [ a }")),
    ("brackets, and a text after them", 5, entry_of("more: [ a ] b")),
    ("a key inside a value", 5, entry_of('x "y: [z"')),
    ("a comment inside braces", 5, entry_of("more: { a: b # }", "  c: d }")),
    ("a block of text with no key", 6, entry_of("more:", "  |", "  a")),
    ("a line below a block of text that has ended", 8, entry_of("notes: |", "  a") + "  # b\n      \"c\n"),
    ("a field whose name is no plain one", 5, entry_of("notes/2: lead")),
    ("a tab before a field", 5, "  - person_id: zed\n\t role: lead\n"),
    ("a lone carriage return", 5, entry_of("role: x # c\r    owner_org_hint: org-a")),
    ("a line separator", 5, entry_of("role: x # c\u2028    owner_org_hint: org-a")),
    ("a next-line sign", 5, entry_of("role: x # c\x85    owner_org_hint: org-a")),
    ("the sign of a file's start inside it", 4, "\ufeff  - person_id: zed\n    owner_org_hint: org-a\n"))) + tuple(
        (what, text, line) for what, line, text in (     # and these are whole files
    ("such an item before the others", 2, f"people:\n  - roles: {{ value: [lead] }}\n    person_id: zed\n{BEE}"),
    ("a second id on the first line", 2, "people:\n  - person_id: bee, person_id: zed\n    owner_org_hint: org-a\n"),
    ("a list in brackets", 1, "people: [{ person_id: zed, owner_org_hint: org-a }]\n"),
    ("brackets on the next line", 2, "people:\n  [{ person_id: zed, owner_org_hint: org-a }]\n"),
    ("items below empty brackets", 2, f"people: []\n{BEE}"),
    ("a first id that goes on below", 3, "people:\n  - person_id: zed\n      two\n    owner_org_hint: org-a\n"),
    ("a word", 1, "people: zed\n"),
    ("people by their ids", 2, "people:\n  zed: { owner_org_hint: org-a }\n"),
    ("another key", 1, "persons:\n  - { person_id: zed }\n"),
    ("a file in braces", 1, "{ people: [{ person_id: zed }] }\n"),
    ("a file that is a list", 1, f"- people:\n{BEE}"),
    ("a file that begins with a blank", 1, " people:\n  - { person_id: zed }\n"),
    ("a first line further in than the list", 1, f" version: 1\npeople:\n{BEE}"),
    ("a dash and no blank after it, at the margin", 3, "people:\n- person_id: bee\n-person_id: zed\n"),
    ("a lost dash in a list at the margin", 4, "people:\n- person_id: bee\n  owner_org_hint: org-b\nperson_id: zed\nrole: lead\n"),
    ("an id before the list", 1, f"person_id: zed\npeople:\n{BEE}"),
    ("a word before the list", 1, f"word\npeople:\n{BEE}")))
CLEAR = (                                                # a whole file, and what it says of bee and zed
    ("the plain form", f"people:\n{BEE}{ZED}"),
    ("dashes at the margin", "people:\n- person_id: bee\n  owner_org_hint: org-b\n- person_id: zed\n  owner_org_hint: org-a\n"),
    ("line ends of two characters", f"people:\n{BEE}{ZED}".replace("\n", "\r\n")),
    ("comments and blank lines", f"# a\n---\npeople:   # b\n\n  # - person_id: c\n{BEE}\n# owner_org_hint: d\n  - person_id: zed   # e\n"
                                 "# person_id: f\n    # owner_org_hint: org-b\n    owner_org_hint: org-a\n---   # g\n...\n"),
    ("lists inside an entry", f"people:\n{BEE}    projects:\n      - one\n      - {{ id: two }}\n    roles:\n    - lead\n{ZED}"),
    ("blocks of text", f"people:\n{BEE}    notes: |\n      - a line # and \"more\n\n        [ of it\n    more:\n      - >-2\n         {{ a\n"
                       f"      - b\n{ZED}own: |\n  person_id: c\n"),
    ("a hint below a block of text", f"people:\n{BEE}" + entry_of("notes: |", "  a", "owner_org_hint: org-a")),
    ("blanks before a colon", f"people\t :\n{BEE}    a : b\n    c\t: d\n{ZED}"),
    ("keys of the operator's own", f"\ufeff$schema: x\n_v.1: 1\n\"people\":\n{BEE}{ZED}own:\n  - {{ person_id: x, name: y }}\n  - z\nmore:\n- a\n"
                                  "one: { person_id: x }\nperson_ids: [x]\n"),
    ("what may stand below such keys", f"people:\n{BEE}{ZED}own: one\n  two\n  - three\n\n  four\nmore:\n- a: b\n- c\nless:   # d\n  - a: b\n  - c\n"
                                       "text: |\n  a: b\n  - c: d\n\"last\":\n  a: b\n"),
    ("quotes and signs in a text", f"people:\n{BEE}    a: don't\n    b: 6 [x\" - {{y}} #1, a:b\n    c: 'it''s: # one'\n    d: \"a \\\" # b\"\n"
                                   f"    e: [a, \"b]\", {{ c: 'd' }}, [], e:f]   # ]\n    f g: -1\n    h: {{\"i\":\"j\", k: l#m}}\n"
                                   f"    l: \"of person_id: x\"   # person_id: y\n    m: ['person_id: x', a]\n    old_person_id: x\n"
                                   f"{ZED}last_person_id: 'x'\n"),
    ("a word that comes again further in", f"people:\n{BEE}    role: lead\n{ZED}    more:\n      role: a\n    role: {{ role: b }}\n    past:\n"
                                           "    - role: c\n    - role: d\nrole: e\n"),
    ("a hint in braces", f"people:\n{BEE}" + entry_of('owner_org_hint: { value: "org-a", source: operator, last_verified: "2026-01-01" }   # c')),
    ("such a hint without quotes", f"people:\n{BEE}" + entry_of("owner_org_hint: {value: org-a}")),
    ("a comment that says the same", f"people:\n{BEE}" + entry_of('owner_org_hint: { value: "org-a" }   # was { value: "org-a" }')))
KEPT = (                                                 # lines of an entry, and those of its part where they differ
    ("a blank line inside a value over several lines", ("notes: one", "    two", None, "    three"), None),
    ("two of them, and a blank line between two fields", ("notes: one", None, None, "    two", None, "role: lead"), None),
    ("a no-break space at the end of a value", ("role: lead\u00a0",), None),
    ("a wide space at the end of a value", ("role: lead\u3000   # c",), ("role: lead\u3000",)),
    ("a blank at the end of a block of text", ("notes: |", "  one", "  two "), None),
    ("a line of blanks that is text", ("notes: |", "  one", "    "), None),
    ("a block of text that keeps its last blank lines", ("notes: |+", "  one", None, None), None),
    ("such a block with nothing else in it", ("notes: >+", None), None),
    ("such a block, a comment and a blank line", ("notes: |2+", "  one", None, "# c", None, "role: lead"),
     ("notes: |2+", "  one", None, "role: lead")),
    ("a comment between two fields", ("notes: one", "# c", "role: lead"), ("notes: one", "role: lead")),
    ("a comment above such a value", ("# c", "notes: one", "    two", None, "    three"), ("notes: one", "    two", None, "    three")),
    ("blank lines at the end", ("role: lead", None, None), ("role: lead",)),
    ("a comment and blank lines at the end", ("role: lead", None, "# c", None), ("role: lead",)),
    ("blank lines after a block of text", ("notes: |", "  one", None, None), ("notes: |", "  one")),
    ("a line of blanks after it that is too short for text", ("notes: |", "  one", " "), ("notes: |", "  one")),
    ("blank lines after a plain field that has a plus", ("role: a+b", None), ("role: a+b",)))
SAYS_NOTHING = ("", " unknown", ' { value: "unknown", source: operator }', ' { value: "[ORGANIZATION_ID]" }', ' { value: "" }', " { value: }")
ROSTERS = ("operations/templates/people-roster-template.yaml",
           "core/disciplines/evals/people-graph-consumption/fixtures/roster-fixture.yaml")


@arm(('    if odd:\n        return odd\n', ''),
     ('        if NO_TEXT.search(line):\n', '        if False:\n'),
     ('            if HINT in line or inside and ROSTER_ID.search(line):\n', '            if inside and ROSTER_ID.search(line):\n'),
     ('            if HINT in line or inside and ROSTER_ID.search(line):\n', '            if HINT in line:\n'),
     ('        if read is None:\n            return n, entries\n', '        if read is None:\n            continue\n'),
     ('            ended = first is not None\n', ''),
     ('if ended or first is None and (read.indent or read.item):', 'if ended:'),
     ('inside and (people or not', 'inside and (not'),
     ('or not re.fullmatch(r"(?:\\[[ \\t]*\\])?", read.value)):', '):'),
     ('            if not opens or empty:\n                return n, entries\n', '            if not opens or empty:\n                continue\n'),
     ('            if not opens or empty:\n', '            if not opens:\n'),
     ('if read.indent < field or whole', 'if whole'),
     (' or whole and not own or own and', ' or own and'),
     (' or own and not ROSTER_FIELD.fullmatch(read.key) or', ' or'),
     (' or _names_a_person(read.text):', ':'),
     ('own and read.key in named or', 'read.key in named or'),
     ('margin, field, whole, named = read.indent, opens.start(1), True, set()', 'margin, field, named = read.indent, opens.start(1), set()'),
     ('            whole = hint is not None\n', '            whole = False\n'),
     ('ROSTER_HINT.fullmatch(read.text) if own else None', 'ROSTER_HINT.fullmatch(read.text)'),
     ('own and read.key in named or', ''),
     ('own and read.key in named or', 'own and read.text in named or'),
     ('            if own:\n                named.add(read.key)\n', '            named.add(read.key)\n'),
     ('margin, field, whole, named = read.indent, opens.start(1), True, set()', 'margin, field, whole = read.indent, opens.start(1), True'),
     ('        if HINT in read.text and not hint:\n', '        if False:\n'),
     ('return None if people else first, entries', 'return None, entries'),
     ('        elif valued and (read.key or not read.indent):\n            return n, entries\n', ''),
     ('elif valued and (read.key or not read.indent):', 'elif valued and read.key:'),
     ('elif valued and (read.key or not read.indent):', 'elif valued and not read.indent:'),
     ('elif valued and (read.key or not read.indent):', 'elif valued:'),
     ('elif valued and (read.key or not read.indent):', 'elif read.key or not read.indent:'),
     ('valued = bool(read.value)\n', 'valued = bool(read.value) and block is None\n'),
     ('for n in sorted({*own, *given}):', 'for n in sorted(own):'),
     ('for n in sorted({*own, *given}):', 'for n in sorted(given):'),
     (' or own[n].id != given[n]["person_id"]:', ':'),
     ('if own[n].hint != given[n]["hint"]:', 'if False:'),
     ('"" if said == "unknown" or said.startswith("[") else said, n', '"" if said == "unknown" else said, n'),
     ('"" if said == "unknown" or said.startswith("[") else said, n', '"" if said.startswith("[") else said, n'),
     ('(?!value:)', ''),
     (r' *- +(person_id):[ \t]+({WORD})', r' *- +(person_id):[ \t]+(\S+)'),
     ('WORD = r"[A-Za-z0-9][A-Za-z0-9._-]*"', 'WORD = r"[A-Za-z0-9._-]+"'),
     ('WORD = r"[A-Za-z0-9][A-Za-z0-9._-]*"', 'WORD = r"[a-z][A-Za-z0-9._-]*"'),
     ('WORD = r"[A-Za-z0-9][A-Za-z0-9._-]*"', 'WORD = r"[A-Za-z0-9][A-Za-z0-9-]*"'),
     ("""'(?:[^']|'')*')""" + '"""\nTEXT', """'[^']*')""" + '"""\nTEXT'),
     ('            if opened[-1] + m.group(2) not in ("[]", "{}"):\n                return None\n', ''),
     ('not LINE_END.match(line, end) or', 'False or'),
     ('or block and column is None:', ':'),
     ('(?=[^\\s,\\[\\]{}]))(?:(?![,\\[\\]{}]|:(?:[ \\t,\\[\\]{}]|$)|[ \\t]#).)*)', '(?=[^\\s,\\[\\]{}]))(?:(?![,\\[\\]{}]|:(?:[ \\t,\\[\\]{}]|$)).)*)'),
     ('HINT in line or inside and ROSTER_ID.search(line)', 'HINT in line or ROSTER_ID.search(line)'),
     ('len(line) - len(line.lstrip(" ")) > block):', 'len(line) - len(line.lstrip(" ")) >= block):'),
     ('        block = None\n        if not bare', '        if not bare'),
     ('first is None and (read.indent or read.item)', 'first is None and read.item'),
     ('if not OWN_KEY.match(read.key) or _names', 'if _names'),
     ('if not OWN_KEY.match(read.key) or _names', 'if not read.key or _names'),
     ('OWN_KEY = re.compile(r"""[\\w$', 'OWN_KEY = re.compile(r"""[\\w'),
     (' or _names_a_person(f"{read.key}:") or', ' or'),
     (' or _names_a_person(f"{read.key}:") or', ' or read.key.strip("\\"\'") == "person_id" or'),
     (' or _names_a_person(f"{read.key}:") or', ' or _names_a_person(read.text) or'),
     ('_names_a_person(read.text):', 'ROSTER_ID.search(read.text):'),
     ('IN_QUOTES.sub(r"\\1", text)', 'text'),
     ('IN_QUOTES.sub(r"\\1", text)', 'IN_QUOTES.sub("", text)'),
     ('rf"(?<!\\w)(?:({QUOTED}', 'rf"(?:({QUOTED}'),
     (r'''\bperson_id["']?[ \t]*:''', r'''person_id["']?[ \t]*:'''),
     (r'''\bperson_id["']?[ \t]*:''', r'''\bperson_id[ \t]*:'''),
     ('ROSTER_FIELD.fullmatch(', 'ROSTER_FIELD.match('),
     ('ROSTER_HINT.fullmatch(', 'ROSTER_HINT.match('),
     ('key.group(1).rstrip(" \\t")', 'key.group(1)'),
     ('return own[n].hint_line or given[n]["hint_line"]', 'return own[n].hint_line'),
     ('return own[n].hint_line or given[n]["hint_line"]', 'return given[n]["hint_line"]'))
def export_reads_the_roster_itself(box):
    """The check of the roster alone: what the export reads for itself, line by line, against the
    entries it is given. The other arm puts a few of these through the whole tool."""
    path, g = box.write("pmo-instance/people-roster.yaml"), box.mod.protection()

    def given(text) -> list:
        path.write_bytes(text.encode("utf-8"))
        return g.read_roster(path)

    def waits(text) -> Optional[int]:
        """The line a roster waits with: the check's own, else the one where its entries cannot be had."""
        try:
            return box.mod._odd_roster_line(text.split("\n"), given(text))
        except g.InputFailure as exc:
            return box.mod._own_reading(text.split("\n"))[0] or exc.detail[0]

    def own(text) -> list:
        odd, entries = box.mod._own_reading(text.split("\n"))
        return [odd, *((entry.id, entry.hint) for entry in entries.values())]
    for what, text, line in UNCLEAR:
        same(waits(text), line, what)
    for what, text in CLEAR:
        same((own(text), waits(text)), ([None, ("bee", "org-b"), ("zed", "org-a")], None), what)
    for said in SAYS_NOTHING:
        text = f"people:\n{ZED}  - person_id: 4.Z_e-d  # f\n    owner_org_hint:{said}\n"
        same((own(text), waits(text)), ([None, ("zed", "org-a"), ("4.Z_e-d", "")], None), f"a hint that says nothing:{said}")
    for what, text in (("an empty file", ""), ("comments alone", "# nobody\n---\n"), ("no item", "people:\nversion: 1\n"),
                       ("empty brackets", "people: [ ]   # nobody\n")):
        same((own(text), waits(text)), ([None], None), what)
    for path_ in ROSTERS:
        text = (REPO / path_).read_text(encoding="utf-8")
        ids = re.findall(r"(?m)^  - person_id: (\S+)", text)
        expect(ids, f"no entry in {path_}")
        same((own(text), waits(text)), ([None, *((pid, "") for pid in ids)], None), path_)
    # What it is given has to be what it reads.
    text = CLEAR[0][1]
    for what, line, change in (("another hint", 3, lambda e: e[0].update(hint="org-a")), ("another id", 4, lambda e: e[1].update(person_id="cee")),
                               ("an entry more", 5, lambda e: e.append({**e[1], "line": 5})), ("an entry less", 4, lambda e: e.pop())):
        entries = given(text)
        change(entries)
        same(box.mod._odd_roster_line(text.split("\n"), entries), line, f"given {what}")
    text = f"people:\n{BEE}{entry_of('role: lead')}"
    for what, line, n, hint in (("no hint where one stands", 3, 0, {"hint": "", "hint_line": None}),
                                ("a hint where none stands", 5, 1, {"hint": "org-a", "hint_line": 5})):
        entries = given(text)
        entries[n].update(hint)
        same(box.mod._odd_roster_line(text.split("\n"), entries), line, f"given {what}")


@arm(('return "\\n".join(self.text[:self.said]) + "\\n"', 'return "\\n".join(line for line in self.text if line).rstrip() + "\\n"'),
     ('return "\\n".join(self.text[:self.said]) + "\\n"', 'return "\\n".join(self.text[:self.said]).rstrip() + "\\n"'),
     ('self.text[:self.said]', 'self.text'),
     ('            if entry and not comment: ', '            if False: '),
     ('            if entry and not comment: ', '            if entry: '),
     ('if keeps or len(line) > block + 1:', 'if len(line) > block + 1:'),
     ('if keeps or len(line) > block + 1:', 'if keeps or line.strip():'),
     ('if keeps or len(line) > block + 1:', 'if keeps or len(line) > block:'),
     ('if keeps or len(line) > block + 1:', 'if True:'),
     ('        if n == len(lines) and not line: ', '        if False: '),
     ('"+" in read.value, False', '"+" in read.value, comment'))
def export_keeps_what_an_entry_says(box):
    """An entry's comments stay behind, and so do the blank lines at its end that no value holds. All
    else of it is in the bundle as it is written, so each value says the same there."""
    def written(fields) -> str:
        return "  - person_id: zed\n" + "".join("\n" if f is None else f"    {f}\n" for f in fields)

    for what, fields, part in KEPT:
        for where, below in (("last in the file", ""), ("before another entry", BEE), ("before another key", "own: 1\n\n"),
                             ("before a sign", "---\n")):
            odd, entries = box.mod._own_reading(f"people:\n{written(fields)}{below}".split("\n"))
            same((odd, entries[2].part()), (None, written(part or fields)), f"{what}, {where}")
    same(box.mod._own_reading(["people:", "  - person_id: zed", "    role: lead"])[1][2].part(), written(["role: lead"]),
         "a file with no end to its last line")
    # And through the whole tool.
    owned = {"org-a": "zed", "org-b": "bee"}
    for what, fields, part in (KEPT[0], KEPT[2], KEPT[6]):
        texts = [written([*fields, f"owner_org_hint: {oid}"]).replace("zed", pid) for oid, pid in owned.items()]
        box.write("pmo-instance/people-roster.yaml", "people:\n" + "".join(texts))
        for oid, text in zip(owned, texts):
            same([row.text for row in box.list(oid).parts], [text], f"{what}, in the parts of {oid}")


@arm(('            if odd:\n                return self.wait(', '            if False:\n                return self.wait('),
     ('own and read.key in named or', ''))
def export_waits_for_an_unclear_roster(box):
    def rows(listing) -> list:
        """What the listing says of the roster: its parts, and every row elsewhere."""
        return sorted([("parts", r.path) for r in listing.parts if r.name == "people-roster"]
                      + [(r.reason, r.path) for r in listing.elsewhere if r.path.startswith("roster:")])
    roster = "pmo-instance/people-roster.yaml"
    forms = {what: (text, line) for what, text, line in UNCLEAR}
    for oid in ("org-a", "org-b"):
        for what in ("another hint in the comment", "an id below the first line"):
            box.write(roster, forms[what][0])
            listing = box.list(oid)
            same((rows(listing), [(r.reason, r.path, r.detail) for r in listing.open]),
                 ([("roster-unreadable", "roster:")], [("roster-unreadable", "roster:", f"line-{forms[what][1]}")]), f"{what}, for {oid}")
        box.write(roster, CLEAR[0][1])
        same(rows(box.list(oid)), [("another-organization", "roster:" + ("bee" if oid == "org-a" else "zed")),
                                   ("parts", "roster:" + ("zed" if oid == "org-a" else "bee"))], f"a clear one, for {oid}")
    with patched(box.mod._Lister, "walk", lambda self: None):      # the folders say nothing of a roster
        for path in ROSTERS:
            text = (REPO / path).read_text(encoding="utf-8")
            box.write(roster, text)
            same(rows(box.list()), sorted(("unassigned", f"roster:{pid}") for pid in re.findall(r"(?m)^  - person_id: (\S+)", text)), path)
        # A Person record of org-b, and a hint that says org-a: a conflict however it is written.
        box.write("projects/_pmo/people/bee.md", rec(entity_type="Person", person_id="bee", owner_org_id="org-b"))
        for pid, key, want in (("bee", "owner_org_hint", [("unplaceable", "roster:bee", "conflict")]),
                               ('"bee"', "owner_org_hint", [("roster-unreadable", "roster:", "line-2")]),
                               ("bee", "owner_org_hint ", [("roster-unreadable", "roster:", "line-3")])):
            box.write(roster, f"people:\n  - person_id: {pid}\n    {key}: org-a\n")
            for oid in ("org-a", "org-b"):
                listing = box.list(oid)
                same((rows(listing), [(r.reason, r.path, r.detail) for r in listing.open]), ([row[:2] for row in want], want),
                     f"{pid} with {key}, for {oid}")
        # Two people without a hint, whose owners stand in their Person records: with the line that opens the
        # second one gone, that person's fields would go into the first one's organization's bundle.
        box.write("projects/_pmo/people/ann.md", rec(entity_type="Person", person_id="ann", owner_org_id="org-a"))
        people = [f"  - person_id: {pid}\n    preferred_name: {{ value: \"Name of {pid}\", source: operator }}\n" for pid in ("ann", "bee")]
        whole, opens = "people:\n" + "".join(people), "  - person_id: bee\n"
        for oid, own in zip(("org-a", "org-b"), people):
            box.write(roster, whole)
            same([r.text for r in box.list(oid).parts], [own], f"two people, for {oid}")
            for what, text, line in (("gone", "", 4), ("a comment", f"#{opens}", 5)):
                box.write(roster, whole.replace(opens, text))
                listing = box.list(oid)
                same(([r.text for r in listing.parts], [(r.reason, r.path, r.detail) for r in listing.open]),
                     ([], [("roster-unreadable", "roster:", f"line-{line}")]), f"the line that opens the second one {what}, for {oid}")


@arm(('if not h._leftover(name):\n            return None', 'if True:\n            return None'),
     ('return "handoff-archive", "shared", OWN', 'return None'),
     ('_group, _kind, verdict = self.judge(original)', 'verdict = OWN'),
     ('if match and match.group(1) == h.CONFIG_FILE]', 'if False]'),
     ('if harness()._LEFTOVER_RE.fullmatch(name):', 'if False:'),
     ('"accepted-findings", self.head))', '"accepted-findings", "shared"))'))
def export_lists_leftover_copies(box):
    everything(box)
    for rel in ("_config/.org-a.md.pre-migration-" + RUN, "_config/.org-a.md.rolled-back-" + RUN,
                "_config/.migration-harness-tmp1", "_config/.SESSION_STATE.md.pre-split-" + RUN,
                "_config/.migration-harness-journal.jsonl", "_pmo/.gone.md.pre-migration-" + RUN,
                "_pmo/.page-unkeyed.md.pre-migration-" + RUN, "_pmo/.page-neutral.md.pre-migration-" + RUN):
        box.write(f"projects/{rel}")
    box.put(box.config / f".operator.toml.pre-migration-{RUN}", "x")
    box.put(box.memory / f".note.md.pre-migration-{RUN}", "x")
    box.write("pmo-instance/ambient/org-a/run.json", "{}")
    box.write("pmo-instance/ambient/org-b/run.json", "{}")
    with box.environ():
        home, sweep = Path(box.mod.sweep().default_home(box.ws)), box.mod.sweep()
    names = {oid: sweep.partition_id(b"k" * 32, oid) + ".baseline" for oid in ("org-a", "org-b")}
    for name in names.values():
        box.put(home / name, "")
    box.steady()
    a = box.list()
    same([r for r in a.leftovers if r.reason == "accepted-findings"], [], "accepted findings without a key file")
    expect(not (home / ".key").exists(), "the listing made the sweep's key file")
    box.put(home / ".key", b"k" * 32)
    a, b = box.list(), box.list("org-b")
    for path, want in (("_config/.org-a.md.pre-migration-" + RUN, "harness-copy org-a"),
                       ("_config/.org-a.md.rolled-back-" + RUN, "harness-set-aside org-a"),
                       ("proj-a/.PROJECT.md.pre-migration-" + RUN, "harness-copy org-a"),
                       ("_config/.migration-harness-tmp1", "harness-temporary shared"),
                       ("_config/.SESSION_STATE.md.pre-split-" + RUN, "handoff-archive shared"),
                       ("_config/.migration-harness-journal.jsonl", "harness-journal shared"),
                       ("_pmo/.gone.md.pre-migration-" + RUN, "harness-copy shared"),
                       (f"config:.operator.toml.pre-migration-{RUN}", "config-copy shared"),
                       (f"memory:.note.md.pre-migration-{RUN}", "memory-copy unknown"),
                       ("state:ambient/org-a", "task-state org-a"),
                       (f"state:{home.name}/{names['org-a']}", "accepted-findings org-a")):
        same(reasons(a, path), [("leftovers", want)], path)
    for path, want in (("proj-b/.PROJECT.md.pre-migration-" + RUN, "another-organization"),
                       ("_pmo/.page-unkeyed.md.pre-migration-" + RUN, "unassigned"),
                       ("_pmo/.page-neutral.md.pre-migration-" + RUN, "neutral")):
        same(reasons(a, path), [("elsewhere", want)], path)
    same(reasons(b, "proj-b/.PROJECT.md.pre-migration-" + RUN), [("leftovers", "harness-copy org-b")], "for org-b")
    expect(not any("pre-migration" in p or "rolled-back" in p for p in paths_of(a, "files")), "a copy is taken")


@arm(('            return self.wait("roster-unreadable", "roster:", f"line-{at[0]}" if at else getattr(exc, "cls", "") or "")\n',
      '            return None\n'),
     ('f"line-{at[0]}" if at else getattr', 'getattr'),
     ('if _lstat(os.path.join(top, harness().MEMORY_INDEX)) is None:', 'if False:'),
     ('if any(len(row) != 5 for row in rows):', 'if False:'))
def export_waits_for_shared_files_it_cannot_use(box):
    """A roster, a memory folder and a config that are there and give no answer. A listing without
    the row would read as if they held nothing of this organization's."""
    with_shared_files(box)
    roster, good = box.ws / "pmo-instance/people-roster.yaml", box.list()
    same((len(good.parts), good.open), (2, ()), "with everything in order")

    def found(**kw) -> tuple:
        listing = box.list(**kw)
        return [r.name for r in listing.parts], [tuple(r) for r in listing.open]
    same(shut_for(roster, found), (["trackers"], [("roster-unreadable", "roster:", "roster")]), "a roster the account cannot open")
    roster.write_text("people:\n  - person_id: bee\n    preferred_name: 'Person Z'\n    owner_org_hint: org-a\n")
    same(found(), (["trackers"], [("roster-unreadable", "roster:", "line-3")]), "a roster with a value that cannot be read")
    roster.unlink()
    same(found(memory_root=box.config), (["trackers"], [("memory-root-not-given", "", "that folder is no memory store")]),
         "a memory folder with no MEMORY.md")
    # The rows of the config are split at tabs, so one in a value moves the cells behind it: here
    # org-b's tracker would read as org-a's.
    box.put(box.config / "operator.toml", trackers(("one", "org-b")).replace('scope = "private"', 'scope = "private\torg-a"'))
    same(found(), ([], [("config-unreadable", "config:operator.toml", "a value holds a tab")]), "a tab in a tracker's value")


@arm(('self.both_sides(path, res) or res.reason or ""', 'res.reason or ""'),
     ('        if res.rung == "owned-paths":\n            return f"owned-by={\',\'.join(owners)}"\n', ''),
     ('placed={project or owners[0]}', 'placed={project}'),
     ('            return f"owned-by={owners[0]} project={project}"\n', '            return f"owned-by={owners[0]}"\n'))
def export_names_both_sides(box):
    """The guide says of `detail` that it gives both sides of a disagreement. The resolver says only
    that there is one, and where."""
    box.steady()
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home", "work-both", "work-a", "projects/proj-b")))
    box.write("projects/_config/org-b.md", org("org-b", owned=("projects/org-b-home", "work-both/sub")))
    box.write("work-both/sub/plan.md")
    for path in ("projects/proj-a/keyed.md", "work-a/keyed.md"):
        box.write(path, rec(owner_org_id="org-b"))
    for oid in ("org-a", "org-b"):
        same({r.path: r.detail for r in box.list(oid).open if r.reason == "unplaceable"}, {
            "work-both/sub/plan.md": "owned-by=org-a,org-b", "projects/proj-a/keyed.md": "placed=org-a own-key=org-b",
            "projects/proj-b/PROJECT.md": "owned-by=org-a project=org-b", "projects/proj-b/notes/plan-b.md": "owned-by=org-a project=org-b",
            **({"work-a/keyed.md": "placed=org-a own-key=org-b"} if oid == "org-a" else {})}, f"for {oid}")


@arm(('            return f"placed={project or owners[0]} own-key={own}"\n', '            return f"placed={project or owners[0]} own-key={key}"\n'),
     ('own-key={head or found}")', 'own-key={key if head else found}")'))
def export_names_the_current_id_of_a_key(box):
    """A key may still name an organization by the id of a record that was replaced since."""
    box.write("projects/_config/org-old.md", org("org-old", "archived"))
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home",), supersedes="org-old"))
    box.write("projects/proj-b/keyed.md", rec(owner_org_id="org-old"))
    box.project("proj-c", portfolio_id="port-b", owner_org_id="org-old")
    for oid in ("org-a", "org-b"):
        same({r.path: (r.reason, r.detail) for r in box.list(oid).open}, {
            "projects/proj-b/keyed.md": ("unplaceable", "placed=org-b own-key=org-a"),
            "projects/proj-c/PROJECT.md": ("project-owner-unclear", "placed=org-b own-key=org-a")}, f"for {oid}")


def shut_for(path, look, to=0):
    """What `look()` gives while the account may not open `path`."""
    mode = stat.S_IMODE(path.stat().st_mode)
    path.chmod(to)
    try:
        return look()
    finally:
        path.chmod(mode)


@arm(('            self.wait("folder-unreadable", f"state:{task}")\n', ''),
     ('except (FileNotFoundError, NotADirectoryError):\n            return []\n        except OSError:\n            self.wait(', 'except ():\n            return []\n        except OSError:\n            self.wait('))
def export_waits_for_state_it_cannot_read(box):
    """The platform's own state outside the projects folder: what is not there is no question, and
    what is there and cannot be read is one, for every organization."""
    def waits() -> list:
        return [[(r.reason, r.path) for r in box.list(oid).open] for oid in ("org-a", "org-b")]
    same(((box.ws / "pmo-instance").exists(), waits()), (False, [[], []]), "with no state folder at all")
    task = box.write("pmo-instance/ambient/org-a/run.json", "{}").parent.parent
    box.write("pmo-instance/other/org-b/run.json", "{}")
    folder = [("folder-unreadable", "state:ambient")]
    same(waits(), [[], []], "with everything readable")
    for path, want in ((task, folder), (task / "org-a", [])):
        same(shut_for(path, waits), [want, want], f"with {path.name} shut")
    same(shut_for(task, lambda: [reasons(box.list("org-b"), f"state:{name}") for name in ("ambient", "other/org-b")]),
         [[("elsewhere", "folder-unreadable")], [("leftovers", "task-state org-b")]], "the unreadable folder, and the one beside it")
    expect(("folder-unreadable", "state:.") in shut_for(task.parent, waits)[0], "the instance folder itself is passed over")


@arm(('for task in self.state_folder(place, "."):', 'for task in _folders(place):'),
     ('if not os.path.isfile(os.path.join(place, task)) and', 'if False and'),
     ('if not os.path.isfile(os.path.join(place, task)) and', 'if True and'),
     ('if not os.path.isfile(os.path.join(place, task)) and', 'if os.path.isdir(os.path.join(place, task)) and'),
     ('if e.is_symlink() or e.is_dir(follow_symlinks=False)', 'if e.is_dir(follow_symlinks=False)'),
     ('            if os.path.basename(place) == ".claude":\n                continue\n', ''),
     ('"link-to-nothing" if to_nothing else "is-a-link")\n                    continue\n', '"link-to-nothing" if to_nothing else "is-a-link")\n'),
     ('"link-to-nothing" if to_nothing else "is-a-link")', '"is-a-link")'),
     ('                    if name in self.chain:\n', '                    if True:\n'))
def export_waits_for_a_task_folder_that_is_a_link(box):
    """Nothing behind a link is looked at, so a task's folder that is one waits, and the row says
    when it leads to nothing. A link inside a task's folder is an entry with a name, like a folder."""
    box.steady()
    task = box.write("pmo-instance/ambient/org-a/run.json", "{}").parent.parent
    box.write(".claude/skills/org-a/run.json", "{}")     # the platform's own files are no task's
    for oid in ("org-a", "org-b"):
        box.write(f"elsewhere/{oid}/run.json", "{}")
    for name, target in (("linked", box.ws / "elsewhere"), ("dead", "nothing"), ("one-file", task / "org-a/run.json"),
                         ("ambient/org-b", box.ws / "elsewhere/org-b")):
        os.symlink(target, task.parent / name)
    for oid in ("org-a", "org-b"):
        listing = box.list(oid)
        same([tuple(r) for r in listing.open], [("folder-unreadable", "state:dead", "link-to-nothing"),
                                                ("folder-unreadable", "state:linked", "is-a-link")], f"the links, for {oid}")
        same([(r.path, r.reason, r.owner) for r in listing.leftovers], [(f"state:ambient/{oid}", "task-state", oid)],
             f"the one in a task's folder and nothing behind the others, for {oid}")


def sweep_folder(box) -> tuple:
    """The sweep's own folder, where the findings accepted for each organization lie under a name
    that only the key file can place: its path, its name in a list, one such file, and what waits."""
    with box.environ():
        home, sweep = Path(box.mod.sweep().default_home(box.ws)), box.mod.sweep()

    def waits() -> list:
        both = [[tuple(r) for r in box.list(oid).open] for oid in ("org-a", "org-b")]
        same(both[1], both[0], "the two organizations")
        return both[0]
    same((home.name, home.exists(), waits()), ("organization-sweep", False, []), "with no folder")
    return home, f"state:{home.name}", home / (sweep.partition_id(b"k" * 32, "org-a") + ".baseline"), waits


@contextlib.contextmanager
def opened_by_nobody(path):
    """For a pipe: gives a function that says whether somebody opened it to read. Whoever does gets
    32 bytes and an end, so that a tool that opens it goes on, and the arm fails and does not hang."""
    done, opened = threading.Event(), []

    def answer():
        while not done.wait(0.02):
            try:
                handle = os.open(path, os.O_WRONLY | os.O_NONBLOCK)              # refused until somebody reads
            except OSError:
                continue
            opened.append(path)
            with contextlib.suppress(OSError):           # it may be gone again
                os.write(handle, b"k" * 32)
            os.close(handle)
    watch = threading.Thread(target=answer, daemon=True)
    watch.start()
    try:
        yield lambda: bool(opened)
    finally:
        done.set()
        watch.join()


@arm(('            if line:\n                return self.wait("config-unreadable", token, f"line-{line}")\n', ''),
     ('token, f"line-{line}")\n', 'token, "")\n'),
     ('(?:trackers(?![\\w-])|(["\'])trackers\\1[ \\t]*\\.)', '(?:trackers(?![\\w-]))'),
     ('(?:trackers(?![\\w-])|(["\'])trackers\\1[ \\t]*\\.)', '(?:trackers(?![\\w-])|(["\'])trackers\\1)'),
     ('(?:trackers(?![\\w-])|', '(?:trackers|'),
     ('r"""\\ufeff?[ \\t]*\\[+[ \\t]*', 'r"""\\ufeff?[ \\t]*\\['),
     ('r"""\\ufeff?[ \\t]*', 'r"""[ \\t]*'),
     ('\\][ \\t\\r]*(?:#.*)?")', '\\].*")'),
     ('\\][ \\t\\r]*(?:#.*)?")', '\\][ \\t]*")'))
def export_waits_for_a_tracker_heading_it_cannot_read(box):
    """The tracker reader passes over a heading that is not whole, and over the tracker below it. A
    listing without a row for that would read as if the config held nothing more."""
    config, good = box.config / "operator.toml", trackers(("one", "org-a"))
    first = len(good.splitlines()) + 1

    def found(text) -> tuple:
        config.write_bytes(text.encode("utf-8"))
        listing = box.list()
        return [r.path for r in listing.parts if r.name == "trackers"], [tuple(r) for r in listing.open if r.path.startswith("config:")]
    one = ["config:operator.toml#one"]
    same(found(good), (one, []), "a config with whole headings")
    for heading in ("[trackers.two", "[trackers", "[trackers.two] id", "[trackers.]", "[ trackers.two ]", "\t[trackers .two]",
                    "[[trackers.two]]", '["trackers".two]', "['trackers' . two]"):
        text = f'{good}{heading}\nid = "two"\nplatform = "jira"\nidentifier = "KEY"\nscope = "private"\norganization = "org-a"\n'
        same(found(text), ([], [("config-unreadable", "config:operator.toml", f"line-{first}")]), f"with the heading {heading}")
    same(found("\ufeff" + good), ([], [("config-unreadable", "config:operator.toml", "line-1")]), "a mark before the first heading")
    # What is whole, and what is no heading of a tracker.
    for more in ("[trackers]\n", "[trackers]  # all of them\n", "\t[trackers]\t\r\n", "[trackers_old]\nx = 1\n", "[trackers-old]\nx = 1\n",
                 "[other]\nx = 1 # [trackers.two\n", "# [trackers.two\n",
                 '[other]\nnames = [\n  ["trackers", "x"],\n  ["trackers"],\n  [1, 2],\n]\n'):
        same(found(more + good), (one, []), f"with {more!r} before it")


@arm(('            if not os.path.isfile(path):                 # a pipe', '            if False:                                    # a pipe'),
     ('            if not os.path.isfile(path):                 # a pipe', '            if not os.path.isfile(path) and not os.path.islink(path):  # a pipe'),
     ('                raise g.InputFailure("roster")\n', '                return\n'),
     ('            if not stat.S_ISREG(os.lstat(folder / h.CONFIG_FILE).st_mode):\n', '            if False:\n'),
     ('for path in configs):\n            return None\n', 'for path in configs):\n            pass\n'),
     (' and not os.path.isdir(path) for path in configs)', ' for path in configs)'),
     ('any(os.path.exists(path) and not os.path.isfile(path)', 'any(os.path.lexists(path) and not os.path.isfile(path)'),
     ('for root in roots if root]\n', 'for root in roots[:1] if root]\n'),
     ('for root in roots if root]\n', 'for root in roots[1:] if root]\n'))
def export_opens_no_roster_or_config_that_is_no_file(box):
    """Reading a pipe or a device could wait for ever. Neither is opened, and the listing says it could not be read."""
    with_shared_files(box)
    not_named = ("folder-unreadable", "state:organization-sweep", "not-named")       # the config can say where that is
    for path, row, more, rest in (
            (box.ws / "pmo-instance/people-roster.yaml", ("roster-unreadable", "roster:", "roster"), [], ["trackers"]),
            (box.config / "operator.toml", ("config-unreadable", "config:operator.toml", ""), [not_named], ["people-roster"])):
        kept, pipe = path.rename(box.tmp / "kept"), box.tmp / "pipe"
        same(len(box.list().parts), 1, f"the parts without {path.name}")
        os.mkfifo(pipe)
        for what, place in (("a pipe", lambda: os.mkfifo(path)), ("a link to a pipe", lambda: os.symlink(pipe, path)),
                            ("a link to a device", lambda: os.symlink("/dev/null", path)), ("a folder", path.mkdir)):
            place()
            with opened_by_nobody(path) if "pipe" in what else contextlib.nullcontext(lambda: False) as opened:
                listing = box.list()
                expect(not opened(), f"{what} in the place of {path.name} was opened")
            same(([r.name for r in listing.parts], [tuple(r) for r in listing.open]),
                 (rest, [row] + (more if what != "a folder" else [])), f"{what} in the place of {path.name}")
            path.rmdir() if what == "a folder" else path.unlink()
        pipe.unlink()
        kept.rename(path)
    os.symlink(box.tmp / "nowhere", box.config / "dead")
    kept = (box.config / "operator.toml").rename(box.tmp / "kept")
    (box.config / "dead").rename(box.config / "operator.toml")
    same([tuple(r) for r in box.list().open], [("config-unreadable", "config:operator.toml", "link-to-nothing")], "a dead link as the config")
    (box.config / "operator.toml").unlink()
    kept.rename(box.config / "operator.toml")
    # The same for the config of the environment, whatever --config-root says.
    other = box.tmp / "other-config"
    box.put(other / "operator.toml", (box.config / "operator.toml").read_text())
    for shut, given in ((box.config, other), (other, other)):
        kept, pipe = (shut / "operator.toml").rename(box.tmp / "kept"), shut / "operator.toml"
        os.mkfifo(pipe)
        with opened_by_nobody(pipe) as opened:
            found = [tuple(row) for row in box.list(config_root=given).open if row.reason != "config-unreadable"]
            expect(not opened(), "a pipe as one of two configs was opened")
        same(found, [not_named], "with a pipe as one of two configs")
        pipe.unlink()
        kept.rename(pipe)
    same((len(box.list().parts), box.list().open), (2, ()), "with both files in their places again")


@arm(('            wrong = ""\n', '            wrong = None\n'),
     ('            wrong = ("link-to-nothing" if os.path.islink(key_file) else "missing") if accepted else None\n', '            wrong = None\n'),
     ('if os.path.islink(key_file) else "missing") if accepted else None', 'if os.path.islink(key_file) else "missing")'),
     ('("link-to-nothing" if os.path.islink(key_file) else "missing")', '("missing")'),
     ('            if not stat.S_ISREG(os.stat(key_file).st_mode):\n                raise OSError ', '            if False:\n                raise OSError '),
     ('os.stat(key_file).st_mode', 'os.lstat(key_file).st_mode'),
     ('"not-32-bytes" if len(key) != 32 else', '"not-32-bytes" if False else'),
     ('"not-32-bytes" if len(key) != 32 else', '"not-32-bytes" if key and len(key) != 32 else'),
     ('"not-32-bytes" if len(key) != 32 else', '"not-32-bytes" if len(key) < 32 else'),
     ('            if name in names:\n                self.leftovers', '            if False:\n                self.leftovers'),
     ('            if name in names:\n                self.leftovers', '            if True:\n                self.leftovers'))
def export_waits_for_findings_it_cannot_place(box):
    """What is not there is no question. A finding that is there and cannot be placed is one, for
    every organization."""
    box.steady()
    home, folder, accepted, waits = sweep_folder(box)
    key = f"{folder}/.key"
    home.mkdir(parents=True)
    same(waits(), [], "with nothing in it")
    box.put(accepted, "")
    same(waits(), [("file-unreadable", key, "missing")], "with accepted findings and no key")
    os.symlink("nothing", home / ".key")
    same(waits(), [("file-unreadable", key, "link-to-nothing")], "with a key that is a link to nothing")
    accepted.unlink()
    same(waits(), [], "with such a link, and nothing accepted")
    (home / ".key").unlink()
    box.put(accepted, "")
    for size in (0, 31, 33):                             # the sweep refuses such a key, so no name fits it
        box.put(home / ".key", b"k" * size)
        same(waits(), [("file-unreadable", key, "not-32-bytes")], f"with a key of {size} bytes")
    box.put(home / ".key", b"k" * 32)
    same((waits(), reasons(box.list(), f"{folder}/{accepted.name}")), ([], [("leftovers", "accepted-findings org-a")]), "with its key")
    same(box.list("org-b").leftovers, (), "what is accepted for org-b")
    same(shut_for(home / ".key", waits), [("file-unreadable", key, "")], "with a key it cannot read")
    (home / ".key").rename(home / "kept")
    os.symlink("kept", home / ".key")
    same((waits(), reasons(box.list(), f"{folder}/{accepted.name}")), ([], [("leftovers", "accepted-findings org-a")]), "with a link to its key")
    for what, make in (("a pipe", os.mkfifo), ("a folder", os.mkdir)):
        (home / ".key").unlink()
        make(home / ".key")
        with opened_by_nobody(home / ".key") as was_opened:
            same((waits(), was_opened()), ([("file-unreadable", key, "")], False), f"with {what} in the key's place")
    (home / ".key").rmdir()
    (home / "kept").unlink()
    # The guide's way on: the row is accepted, for none of the sweep's own files is in a bundle.
    box.put(home / ".key", b"k" * 33)
    done = box.run("--bundle", box.out / "accepted", "--accept", box.mod.listing_digest(box.list()))
    same((done[0], done[2]), (0, ""), "a bundle with the row accepted")
    held, taken = set(os.listdir(home)), {p.name for p in (box.out / "accepted").rglob("*")}
    same((len(held), "PROJECT.md" in taken, held & taken), (2, True, set()), "the sweep's files in the bundle")


@arm(('            self.wait("folder-unreadable", "state:organization-sweep", "not-named")\n', ''),
     ('            self.wait("folder-unreadable", f"state:{folder}", why)\n', ''),
     ('            if not _behind_a_dead_link(home):\n', '            if True:\n'),
     ('            if not _behind_a_dead_link(home):\n', '            if False:\n'),
     ('            if not _behind_a_dead_link(home):\n', '            if not os.path.islink(home):\n'))
def export_waits_for_a_sweep_folder_it_cannot_list(box):
    home, folder, accepted, waits = sweep_folder(box)
    home.mkdir(parents=True)
    box.put(accepted, "")
    box.put(home / ".key", b"k" * 32)
    for path, to, want in ((home, 0o300, ""), (home, 0, "not-named"), (home.parent, 0, "not-named")):
        same(shut_for(path, waits, to), [("folder-unreadable", folder, want)], f"with {path.name} at mode {to:o}")
    away = home.parent.rename(home.parent.with_name("away"))
    for link in (home.parent, home):                     # a disk that is not there now, for one
        link.parent.mkdir(exist_ok=True)
        os.symlink("nothing", link)
        same(waits(), [("folder-unreadable", folder, "link-to-nothing")], f"with {link.name} a link to nothing")
        link.unlink()
    home.write_text("")
    same((waits(), away.exists()), ([], True), "with a file in its place")
    home.unlink()
    home.parent.rmdir()
    away.rename(home.parent)
    # An arm that asks the path library once fails when an answer did not hold to its end.
    box.steady()
    box.list()
    box.still_steady()
    try:
        shut_for(home.parent, box.still_steady)
    except Failed:
        return
    raise Failed("an answer that no longer holds is not noticed")


@arm(('return os.path.islink(path) and not os.path.exists(path)', 'return os.path.islink(path)'),
     ('return os.path.islink(path) and not os.path.exists(path)', 'return False'))
def export_looks_behind_a_link_that_leads_somewhere(box):
    """A folder on the way to the sweep's may be a link. One that leads somewhere changes nothing:
    what lies behind it is looked at, and where the sweep has no folder there, nothing is accepted."""
    box.steady()
    given = box.environ

    @contextlib.contextmanager
    def alone(**extra):
        """The home folder's own state folder, with no variable that names another."""
        with given(**extra) as mine:
            del os.environ["XDG_STATE_HOME"], os.environ["PMO_PLATFORM_CONFIG_ROOT"]
            yield mine
    for environ in (given, alone):
        with patched(box, "environ", environ):
            home, folder, accepted, waits = sweep_folder(box)
            for link in (home, *list(home.parents)[:3]):
                said, own = f"with {link.relative_to(box.tmp)} ", link in box.config.parents        # its config lies in there
                real, between = link.with_name("real"), link.with_name("between")
                link.parent.mkdir(parents=True, exist_ok=True)
                link.rename(real) if own else real.mkdir()
                link.symlink_to("real")
                same(waits(), [], said + "a link to a folder")
                link.unlink()
                between.symlink_to("real")
                link.symlink_to("between")
                same(waits(), [], said + "a link to a link to a folder")
                if not own:
                    away = real.rename(real.with_name("away"))
                    same(waits(), [("folder-unreadable", folder, "link-to-nothing")], said + "a link to a link to nothing")
                    away.rename(real)
                box.put(accepted, "")
                same(waits(), [("file-unreadable", f"{folder}/.key", "missing")], said + "a link, and no key behind it")
                box.put(home / ".key", b"k" * 32)
                same((waits(), reasons(box.list(), f"{folder}/{accepted.name}")), ([], [("leftovers", "accepted-findings org-a")]),
                     said + "a link, and a finding behind it")
                for made in (link, between):
                    made.unlink()
                real.rename(link) if own else shutil.rmtree(real)
                top = box.tmp / "home" / home.relative_to(box.tmp / "home").parts[0]
                if top.exists():                         # as it was, for the next one
                    shutil.rmtree(top)


@arm(('            self.wait("folder-unreadable", "state:organization-sweep", "not-named")\n', ''),
     ('                self.leftovers.append(Leftover(0, f"state:{folder}/{name}", "accepted-findings", self.head))\n', '                pass\n'))
def export_finds_the_sweep_folder_at_its_new_place(box):
    """The guide's way out where the platform names no folder for the sweep: `XDG_STATE_HOME`, and the
    folder that is there already moves along. Without the second half the row goes away, and what
    was accepted before is passed over without a word."""
    remedy = table(guide(), "`detail`")["`not-named`"][-1]
    expect("`XDG_STATE_HOME`" in remedy and "`pmo-platform/organization-sweep/`" in remedy, f"the guide's way out: {remedy}")
    given, home, state = box.environ, box.tmp / "home", box.tmp / "state of its own"
    old, new = (top / "pmo-platform/organization-sweep" for top in (home / ".local/state", state))
    accepted = box.mod.sweep().partition_id(b"k" * 32, "org-a") + ".baseline"

    def waits(moved, own_config) -> tuple:
        """What waits, and what is found of the accepted findings."""
        @contextlib.contextmanager
        def environ(**extra):
            with given(**extra) as mine:
                os.environ["XDG_STATE_HOME"] = str(state) if moved else ""
                if not own_config:
                    del os.environ["PMO_PLATFORM_CONFIG_ROOT"]
                yield mine
        with patched(box, "environ", environ):
            listing = box.list()
        return [tuple(r) for r in listing.open], [r.path for r in listing.leftovers]
    not_named, found = [("folder-unreadable", "state:organization-sweep", "not-named")], [f"state:organization-sweep/{accepted}"]
    for what, own_config in (("a home folder inside a repository", False), ("a config folder that a setting names", True)):
        same(waits(False, False), ([], []), f"{what}, before")
        if not own_config:
            subprocess.run(["git", "init", "-q", str(home)], check=True, env={"PATH": os.environ["PATH"], "HOME": str(home)})
        same(waits(False, own_config), (not_named, []), f"{what}, nothing accepted yet")
        same(waits(True, own_config), ([], []), f"{what}, nothing accepted yet, with a new place")
        box.put(old / accepted, "")
        box.put(old / ".key", b"k" * 32)
        same(waits(False, own_config), (not_named, []), f"{what}, with a finding accepted before")
        same(waits(True, own_config), ([], []), f"{what}, with a new place, and the folder left behind")
        new.parent.mkdir(parents=True)
        old.rename(new)
        same(waits(True, own_config), ([], found), f"{what}, with the folder moved along")
        for made in (state, home / ".local", home / ".git"):
            shutil.rmtree(made, ignore_errors=True)


ROW = {"roster": ("roster-unreadable", "roster:"), "state": ("folder-unreadable", "state:."),       # a place, its reason and its path
       "config": ("config-unreadable", "config:operator.toml"), "memory": ("memory-root-not-given", "")}


@arm(('            if _behind_a_dead_link(path):\n', '            if False:\n'),
     ('"link-to-nothing" if _behind_a_dead_link(folder / h.CONFIG_FILE) else ""', '""'),
     ('"link-to-nothing" if _behind_a_dead_link(top) else', '"" if False else'),
     ('dead = {os.path.realpath(folder) for folder in named if _behind_a_dead_link(folder)}', 'dead = set()'),
     ('dead = {os.path.realpath(folder) for folder in named if _behind_a_dead_link(folder)}',
      'dead = {os.path.realpath(folder) for folder in named if not os.path.lexists(folder)}'),
     ('for _place in dead.intersection(self.state_folders):', 'for _place in dead:'),
     ('        named += [folder for folder in [os.environ.get("PMO_INSTANCE_PATH")] if folder]\n', ''),
     (' and os.path.join(place, task) != roster:', ':'),
     ('roster = os.path.join(os.path.realpath(roster.parent), roster.name)', 'roster = os.fspath(roster)'),
     ('roster = self.leak_risk["roster"][0] ', 'roster = self.leak_risk["roster"][-1] '))
def export_names_a_place_behind_a_dead_link(box):
    """A link to a disk that is not there now, for one. Each place outside the projects folder that
    is behind it has one row: the instance folder has two, for the roster and for the tasks'
    folders. A place that is not there, with no such link on the way, has the row it had, or none."""
    box.steady()
    given, inst, spare = box.environ, box.ws / "pmo-instance", box.tmp / "elsewhere"
    os.symlink("nothing", box.tmp / "dead")
    os.symlink("elsewhere", box.tmp / "live")
    dead, live = box.tmp / "dead", box.tmp / "live"
    spare.mkdir()

    def waits(env=(), oid="org-a", **kw) -> list:
        with patched(box, "environ", lambda **extra: given(**extra, **{k: str(v) for k, v in dict(env).items()})):
            return [tuple(r) for r in box.list(oid, **kw).open]

    def behind(*places) -> list:
        return [(*ROW[place], "link-to-nothing") for place in places]
    own = {"PMO_LOCALIZED_NEEDLES": spare / "list", "PMO_PEOPLE_ROSTER": spare / "roster.yaml"}
    # The folder, or what a setting puts in its place.
    for what, env, want in (
            ("no instance folder", {}, ()),
            ("a setting that names a folder that is not there", {"PMO_INSTANCE_PATH": spare / "inst"}, ()),
            ("one behind a link that leads somewhere", {"PMO_INSTANCE_PATH": live / "inst"}, ()),
            ("one that is a link to nothing", {"PMO_INSTANCE_PATH": dead}, ("roster", "state")),
            ("one behind such a link", {"PMO_INSTANCE_PATH": dead / "in/inst"}, ("roster", "state")),
            ("the same with the roster and the list put elsewhere", {"PMO_INSTANCE_PATH": dead / "inst", **own}, ("state",)),
            ("a roster behind such a link", {"PMO_PEOPLE_ROSTER": dead / "roster.yaml"}, ("roster",)),
            ("a roster that is such a link", {"PMO_PEOPLE_ROSTER": dead}, ("roster",)),
            ("a relative roster that is not there", {"PMO_PEOPLE_ROSTER": "no-such-folder/roster.yaml"}, ())):
        same(waits(env), behind(*want), what)
    os.symlink("nothing", inst)
    for oid in ("org-a", "org-b"):
        same(waits(oid=oid), behind("roster", "state"), f"the workspace's own instance folder as such a link, for {oid}")
    same(waits(own), behind("state"), "the same with the roster and the list put elsewhere")
    inst.unlink()
    inst.mkdir()
    os.symlink("nothing", inst / "people-roster.yaml")
    same(waits(), behind("roster"), "its roster as such a link")
    same(waits({"PMO_INSTANCE_PATH": live}), [("folder-unreadable", "state:people-roster.yaml", "link-to-nothing")],
         "such a link in a folder whose roster is not in use")
    (inst / "people-roster.yaml").rename(spare / "people-roster.yaml")
    same(waits({"PMO_INSTANCE_PATH": live}), behind("roster"), "such a link in a folder that a link leads to")
    (spare / "people-roster.yaml").unlink()
    # The two folders the operator gives.
    neither = [(*ROW["memory"], "that folder is no memory store"), (*ROW["config"], "")]
    for folder, want in ((dead, behind("memory", "config")), (dead / "in", behind("memory", "config")), (spare / "none", neither),
                         (live, neither), ("no-such-folder/in", neither)):
        same(waits(config_root=folder, memory_root=folder), want, f"the config and the memory folder at {folder}")
    os.symlink("nothing", spare / "operator.toml")
    same(waits(config_root=live), behind("config"), "an operator.toml that is a link to nothing")


# --------------------------------------------------------------------------- #
# What waits, and when there is no listing.
# --------------------------------------------------------------------------- #

@arm(('elif not real.exists():', 'elif False:'),
     ('elif _through_a_link(written, self.ws) or any(', 'elif any('),
     ('inside(real, p) or inside(p, real) for p in self.places):', 'inside(real, p) for p in self.places):'),
     ('if not inside(real, Path(self.ws)):', 'if False:'),
     ('if now and _same_file(info, now):', 'if now:'))
def export_waits_for_open_items(box):
    box.steady()
    same(box.list().open, (), "a clean workspace has nothing open")
    bare = box.list(bare=True)
    same(opened(bare), ["config-root-not-given", "memory-root-not-given"], "without the two folders")

    outside = box.tmp / "outside"
    outside.mkdir()
    os.symlink(outside, box.ws / "work-out")
    box.write("real-a/x.txt")
    os.symlink(box.ws / "real-a", box.ws / "work-link")
    box.write("work-holds/pmo-instance-2/x.txt")
    box.write("projects/_config/org-a.md", org("org-a", owned=(
        "projects/org-a-home", "work-gone", "work-out", "work-link", ".claude/skills", "work-holds")))
    box.write(".claude/skills/x.md")
    with contextlib.ExitStack() as stack:
        environ = box.environ
        stack.enter_context(patched(box, "environ", lambda **kw: environ(
            PMO_INSTANCE_PATH=str(box.ws / "work-holds/pmo-instance-2"), **kw)))
        listing = box.list()
    same(sorted((r.reason, r.path) for r in listing.open),
         [("owned-path-absent", "work-gone"), ("owned-path-not-entered", ".claude/skills"),
          ("owned-path-not-entered", "work-holds"), ("owned-path-not-entered", "work-link"),
          ("owned-path-outside-workspace", "work-out")], "owned folders that are not walked")
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home",)))

    # Files the account cannot read, and a folder it cannot open.
    secret, folder = box.write("projects/proj-a/shut.md"), box.root / "proj-b/shut"
    folder.mkdir()
    secret.chmod(0)
    folder.chmod(0)
    try:
        a, b = box.list(), box.list("org-b")
        same(reasons(a, "proj-a/shut.md"), [("left_out", "file-unreadable")], "an own file that cannot be read")
        same(reasons(b, "proj-a/shut.md"), [("elsewhere", "another-organization-unread")], "the same for org-b")
        same([opened(a), opened(b)], [["file-unreadable", "folder-unreadable"], ["folder-unreadable"]], "what waits")
    finally:
        secret.chmod(0o600)
        folder.chmod(0o700)

    # A file that is gone, and one that is written, between the walk and the look.
    late = box.write("projects/proj-a/late.md")
    for act in (late.unlink, lambda: late.write_text(late.read_text() + "more\n")):
        judge = box.mod._Lister.judge

        def meanwhile(self, path, judge=judge, act=act):
            answer = judge(self, path)
            if path == str(late) and late.exists():
                act()
            return answer
        late.write_text("late\n")
        with patched(box.mod._Lister, "judge", meanwhile):
            same(reasons(box.list(), "proj-a/late.md"), [("elsewhere", "changed-while-listing")], "a file on the move")
    late.unlink()


@arm(('if verdict.reason not in ("another-organization", ANOTHERS_UNREAD):\n', 'if True:\n'),
     ('self.unread(self.around(entry, shut=path)))', '_Verdict("file-unreadable"))'),
     ('return _Verdict(ANOTHERS_UNREAD if reason == "file-unreadable" else reason, verdict.detail)',
      'return _Verdict(reason, verdict.detail)'),
     ('("another-organization", ANOTHERS_UNREAD, "private-list"):', '("another-organization", "private-list"):'))
def export_names_no_unreadable_file_of_another(box):
    """A file that cannot be opened belongs where it lies. In another organization's folder it is
    counted and never named, in any state of that organization: its own key, which nobody can read,
    may name this one, so it is not lost silently. The exported organization's own is named."""
    box.steady()
    theirs = ("proj-a/shut.md", "proj-a/shut.txt", f"proj-a/.shut.md.pre-migration-{RUN}", "proj-a/listed/inside.md")
    shut = [box.write(f"projects/{rel}") for rel in ("proj-b/mine.md", *theirs)]
    out = box.tmp / "out"
    out.mkdir()
    folder = shut[-1].parent                             # its files can be listed, and not looked at
    for path in shut[:3]:
        path.chmod(0)
    folder.chmod(0o444)
    try:
        for state in ("active", "closed", "archived"):
            box.write("projects/_config/org-a.md", org("org-a", state=state, owned=("projects/org-a-home",)))
            listing = box.list("org-b")
            same([reasons(listing, rel) for rel in theirs], [[("elsewhere", "another-organization-unread")]] * 4,
                 f"the files of another organization, {state}")
            same([(r.reason, r.path) for r in listing.open], [("file-unreadable", "projects/proj-b/mine.md")], "what waits")
            code, printed, err = box.run("--list-to", out / state, oid="org-b")
            same((code, err), (0, ""), "the command")
            expect("NOT     reason=another-organization-unread count=4\n" in printed, f"the count, {state}: {printed}")
            rows = [line.split("\t") for line in (out / state).read_text(encoding="utf-8").splitlines()[2:-1]]
            same([row[1:] for row in rows if row[2] == "another-organization-unread"],
                 [["elsewhere", "another-organization-unread", "", "", ""]] * 4, "their rows on the list")
            same([row[3] for row in rows if "proj-a" in row[3]], [], f"what the list names of another organization, {state}")
        same(reasons(box.list(), "proj-a/shut.md"), [("left_out", "file-unreadable")], "the same file for its own organization")
    finally:
        folder.chmod(0o700)
        for path in shut[:3]:
            path.chmod(0o600)


COPY_OF_COPIED = ".copied-{}.md.pre-migration-" + RUN


@contextlib.contextmanager
def restless(box):
    """While listings are made: in a project of each organization and in a folder of nobody's, a folder
    that cannot be opened, one that is gone when it is opened, a file that is gone when its folder has
    been read, one that is gone before it is judged, one that is gone after that, a harness copy that is
    gone when the file it was made of is judged, and a file that is written each time it is judged. A
    shared record that names its owner is written like that too. Shut as well are org-a's home, two
    folders in org-a's project that records of org-b and org-c own, and two in a project that names no
    owner, of which org-a's record owns one. A second folder of org-a's own can be listed and not
    entered."""
    lister, laid = box.mod._Lister, {}
    real = lister.judge, lister.folder, box.mod._bytes

    def lay() -> None:
        for x, where in (("a", "proj-a"), ("b", "proj-b"), ("c", "nobody")):
            for name in ("left-{}.md", "early-{}.md", "gone-{}.md", "grows-{}.md", "copied-{}.md", COPY_OF_COPIED):
                laid[name.format(x)] = box.write(f"projects/{where}/{name.format(x)}")
            for name in ("shut", "away"):
                (box.root / where / f"{name}-{x}").mkdir(exist_ok=True)

    def judge(self, path):
        name = os.path.basename(path)
        if name.startswith("early-"):
            Path(path).unlink(missing_ok=True)
        answer = real[0](self, path)
        if name.startswith("gone-"):
            Path(path).unlink(missing_ok=True)
        elif name.startswith("copied-"):
            Path(path).with_name(COPY_OF_COPIED.format(name[len("copied-")])).unlink(missing_ok=True)
        elif name.startswith("grows-"):
            with open(path, "a", encoding="utf-8") as out:
                out.write("more\n")
        return answer

    def folder(self, path):
        if path == self.root:
            lay()
        elif os.path.basename(path).startswith("away-"):
            os.rmdir(path)
        return real[1](self, path)

    def in_bytes(name):
        if name in laid and name.startswith("left-"):
            laid[name].unlink()
        return real[2](name)

    lay()
    box.write("projects/_pmo/people/grows-key.md", rec(entity_type="Person", person_id="person-a", owner_org_id="org-a"))
    box.project("loose")
    for rel in ("proj-a/of-b/x.md", "proj-a/of-c/x.md", "loose/of-a/x.md", "loose/shut-d/x.md", "second-a/x.md", "second-a/y.md"):
        box.write(f"projects/{rel}")
    modes = dict.fromkeys(("proj-a/shut-a", "proj-b/shut-b", "nobody/shut-c", "proj-a/of-b", "proj-a/of-c", "loose/of-a",
                           "loose/shut-d", "org-a-home"), 0)
    modes["second-a"] = 0o444
    for rel, mode in modes.items():
        (box.root / rel).chmod(mode)
    try:
        with patched(lister, "judge", judge), patched(lister, "folder", folder), patched(box.mod, "_bytes", in_bytes):
            yield
    finally:
        for rel in modes:
            (box.root / rel).chmod(0o700)


@arm(('if detail.startswith("owner="):\n            path, size = "", None', 'if False:\n            path, size = "", None'),
     ('path, size = "", None', 'path = ""'),
     ('return _Verdict(ANOTHERS_UNREAD if reason == "file-unreadable" else reason, verdict.detail)',
      'return _Verdict(ANOTHERS_UNREAD, verdict.detail)'),
     ('self.not_own(rel, self.unread(self.around(path), "changed-while-listing" if gone else "folder-unreadable"))',
      'self.wait("changed-while-listing" if gone else "folder-unreadable", rel)'),
     ('self.not_own(rel, self.unread(verdict, "changed-while-listing"))', 'self.wait("changed-while-listing", rel)'),
     ('self.not_own(rel, self.unread(verdict, "changed-while-listing"), info.st_size)',
      'self.wait("changed-while-listing", rel, "", info.st_size)'),
     ('self.unread(self.around(entry), "changed-while-listing") if gone', '_Verdict("changed-while-listing") if gone'),
     ('verdict.reason not in ("another-organization", ANOTHERS_UNREAD)', 'verdict.reason != "another-organization"'),
     ('(None, "", leftover[2]) if leftover', '(None, "", OWN) if leftover'),
     ('except (self.rpo.ResolverConfigError, OSError):\n            return None                  # it has none', 'except self.rpo.ResolverConfigError:\n            return None                  # it has none'),
     ('heads = {*owners, res.organization_id} - {None}', 'heads = {res.organization_id} - {None}'),
     ('or len(heads) != 1:', 'or not heads:'),
     ('rung="owned-paths" if owners else res.rung))', 'rung=res.rung))'),
     ('return self.settled(folder, True, res._replace(', 'return self.settled(self.root, True, res._replace('),
     ('self.unread(self.around(entry, shut=path)))', 'self.unread(self.place(os.path.dirname(path), folder=True)[0]))'),
     ('self.config_root, self.memory_root, self.theirs())', 'self.config_root, self.memory_root, {})'),
     ('and ended(Path(folder).parent) == head', 'and False'))
def export_names_no_unreadable_folder_of_another(box):
    """A folder that cannot be opened, and an entry that changes while the list is made, wait whoever
    they belong to: a folder can hide a project of this organization's. In another organization's place,
    whatever state that one is in, the row has its owner and no path, and that organization's own list
    names the entry. This organization's own is named, and so is one whose owner nobody can tell. The
    written list also leaves blank what lies in a project of an ended organization, by the one reading
    of whose a project is: here `loose`, which org-a's one active portfolio holds."""
    box.steady()
    out = box.tmp / "out"
    out.mkdir()
    moved, shut = "changed-while-listing", "folder-unreadable"

    def told(rows) -> list:                              # the walk meets a shut folder of its own owned paths twice
        rows = [(row.reason, row.path, row.detail, row.size is not None) for row in rows if row.reason in (moved, shut)]
        return sorted([row for row in rows if not row[1]] + list({row for row in rows if row[1]}))

    def named(x, where) -> list:
        return [(moved, f"projects/{where}/{name.format(x)}", "", name == "grows-{}.md") for name in (
            "away-{}", "left-{}.md", "early-{}.md", "gone-{}.md", "grows-{}.md", COPY_OF_COPIED)] + [
                (shut, f"projects/{where}/shut-{x}", "", False)]
    nobodys = named("c", "nobody") + [(shut, f"projects/{rel}", "", False) for rel in ("proj-a/of-b", "proj-a/of-c", "loose/shut-d")]
    counted = [(moved, "", "owner=org-a", False)] * 7 + [(shut, "", "owner=org-a", False)] * 3
    box.write("projects/_config/port-b/portfolio-record.md", box.portfolio("b", "archived"))
    box.write("projects/_config/org-b.md", org("org-b", owned=("projects/org-b-home", "projects/proj-a/of-b")))
    box.write("projects/_config/org-c.md", org("org-c", owned=("projects/proj-a/of-c",)))
    for state in ("active", "closed", "archived"):
        box.write("projects/_config/org-a.md", org("org-a", state=state, owned=(
            "projects/org-a-home", "projects/second-a", "projects/loose/of-a")))
        with restless(box):
            listing = box.list("org-b")
            same(told(listing.elsewhere), sorted(counted + named("b", "proj-b") + nobodys), f"what waits, {state}")
            waits = opened(listing)
            same(waits, sorted(row.reason for row in listing.elsewhere if row.reason in box.mod.WAITING),
                 f"how many rows are open, {state}")
            same(sum(row.reason == "another-organization-unread" for row in listing.elsewhere), 2,
                 f"the entries of a folder of its own that is listed and not entered, {state}")
            code, printed, err = box.run("--list-to", out / state, oid="org-b")
            same((code, err), (0, ""), "the command")
            for reason in (moved, shut):
                expect(f"OPEN    reason={reason} count={waits.count(reason)}\n" in printed, f"the count of {reason}, {state}: {printed}")
            same(box.run(oid="org-b")[0], 1, f"the preview's exit code, {state}")
            rows = [line.split("\t") for line in (out / state).read_text(encoding="utf-8").splitlines()[2:-1]]
            same(sorted(row[1:] for row in rows if row[2] in (moved, shut) and not row[3]),
                 [["open", moved, "", "", "owner=org-a"]] * 7
                 + [["open", shut, "", "", "owner=org-a"]] * (3 if state == "active" else 4),
                 f"their rows on the list, {state}")
            same({row[3] for row in rows if re.search("proj-a|org-a-home|second-a|grows-key|of-a", row[3])},
                 {"projects/proj-a/of-b", "projects/proj-a/of-c"}, f"what the list names in another organization's place, {state}")
    home = box.root / "org-a-home"

    def looked_into(folder) -> bool:
        """The look into its own home, which is shut, raises on every Python: an older is_file() raises
        there by itself, and a newer one answers no."""
        if folder == home:
            raise PermissionError(13, "Permission denied")
        return False
    with restless(box), patched(box.mod.resolver(), "_in_platform_repository", looked_into):
        try:
            own = told(box.list("org-a").elsewhere)
        except PermissionError as exc:
            raise Failed("a folder that is shut ends the list of its own organization") from exc
    same(own, sorted([(moved, "projects/_pmo/people/grows-key.md", "", True), (shut, "projects/org-a-home", "", False),
                      (shut, "projects/loose/of-a", "", False), *[(moved, "", "owner=org-b", False)] * 6,
                      (shut, "", "owner=org-b", False), *named("a", "proj-a"), *nobodys]), "its own organization's list names each")


@arm(('self.open += [OpenRow("disposal-unfinished"', 'self.open and [OpenRow("disposal-unfinished"'),
     ('if any(not _os_metadata(name) for name in files) or \\', 'if files or \\'),
     ('if any(row.reason == "disposal-unfinished" for row in listing.open):', 'if False:'))
def export_waits_for_an_unfinished_disposal(box):
    """A disposal that stopped before its end: one row for every organization, and no name."""
    box.steady()
    gathered = "projects/_config/.disposal/disposed-org-b-" + RUN
    box.write(f"{gathered}/projects/proj-b/planted-name.md")
    for oid in ("org-a", "org-b"):
        listing = box.list(oid)
        same(listing.open, (box.mod.OpenRow("disposal-unfinished", "", f"run={RUN}"),), f"for {oid}")
        expect("planted-name" not in repr(listing), "the listing names a gathered file")
        # The preview and the list show it; no digest accepts it.
        code, out, err = box.run(oid=oid)
        expect(code == 1 and "OPEN    reason=disposal-unfinished count=1" in out.splitlines(), "the preview")
        code, printed, _err = box.run("--list-to", box.out / "list", oid=oid)
        text = (box.out / "list").read_text(encoding="utf-8")
        expect(code == 0 and f"run={RUN}" in text and "planted-name" not in text + out + printed, "the list")
        for accept in (), ("--accept", text.splitlines()[-1].split("\t")[1]):
            code, out, err = box.run("--bundle", box.out / "bundle", *accept, oid=oid)
            same((code, out, err), (1, "", "EXPORT-STOP class=disposal-unfinished: a disposal stopped before its end. "
                 "Its files lie in the projects config folder, under .disposal. Put them back first, in your own "
                 "terminal: dispose-organization.py --put-back <run-id>, with --org from the folder's name. --accept "
                 "does not cover this.\n"), f"--bundle with {accept}")
        same(os.listdir(box.out), ["list"], "what --bundle left")
        (box.out / "list").unlink()
    (box.ws / gathered / "projects/proj-b/planted-name.md").rename(
        box.ws / gathered / "projects/proj-b/.DS_Store")
    same(box.list().open, (), "a gathered folder with nothing but folders and the system's files")
    box.write("projects/_config/.disposal/loose.md")
    same(opened(box.list()), ["unclassified"], "a loose file beside it")


@arm(('if args.accept is not None and args.accept != listing_digest(listing):', 'if False:'),
     ('if listing.open and args.accept is None:', 'if False:'),
     ('    for group in groups:\n        add(group)\n', '    groups = [g for g in groups if g != "open"]\n'))
def export_accepts_only_the_list_that_was_read(box):
    """The digest on the list's last line accepts this list, whatever waits in it, and no other."""
    box.steady()
    box.write("projects/_config/.disposal/loose.md")     # what waits
    def digest() -> str:
        same(box.run("--list-to", box.out / "list")[0], 0, "the list")
        last = (box.out / "list").read_text(encoding="utf-8").splitlines()[-1]
        (box.out / "list").unlink()
        return last.split("\t")[1]
    how = "Write the list with --list-to <file>, read it, then give --accept the digest on its last line.\n"
    first = digest()
    same(box.run("--bundle", box.out / "one"), (1, "", f"EXPORT-STOP class=open-items: 1 item waits. {how}"), "no digest")
    box.write("projects/proj-a/added.md")
    same(box.run("--bundle", box.out / "one", "--accept", first), (1, "", "EXPORT-STOP class=open-items: the list changed "
         f"since the one you accepted. 1 item waits. {how}"), "a digest from before a file was added")
    same(os.listdir(box.out), [], "what the stopped runs left")
    second = digest()
    box.write("projects/proj-a/.DS_Store", "x")
    same(box.run("--bundle", box.out / "one", "--accept", second)[0::2], (0, ""), "a digest from before a .DS_Store")
    same(manifest_of(box.out / "one")["accepted_open"], [{"reason": "unclassified", "count": 1}], "what was accepted")
    listing = box.list()
    for reason in box.mod.OPEN_REASONS:
        if reason != "disposal-unfinished":
            waits = dataclasses.replace(listing, open=(box.mod.OpenRow(reason, "projects/x", ""),))
            more = dataclasses.replace(listing, open=waits.open + (box.mod.OpenRow(reason, "projects/y", ""),))
            for have, accept, want in ((waits, None, "open-items"), (more, waits, "open-items"), (waits, waits, None)):
                args = types.SimpleNamespace(accept=accept and box.mod.listing_digest(accept), approval=None)
                try:
                    got = box.mod._may_be_written(args, have, "none-set")
                except box.mod.Ended as exc:
                    got = exc.cls
                same(got, want, f"{reason} with {'a' if accept else 'no'} digest")


@arm(('self.open.append(OpenRow("ownership-not-checked", "", ""))', 'pass'),
     ('if sweep().may_hold_another(context.root, context.workspace_root, answer):', 'if False:'),
     ('if organization_id not in self.orgs:\n            raise ListingError("unknown-organization")', 'if organization_id not in self.orgs:\n            organization_id = sorted(self.orgs)[0]'))
def export_with_one_organization(box):
    for path in ("_config/org-b.md", "_config/port-b", "proj-b", "org-b-home"):
        gone = box.root / path
        shutil.rmtree(gone) if gone.is_dir() else gone.unlink()
    box.write("projects/anything.md")
    listing = box.list()
    same((listing.ownership_checked, opened(listing)), (False, ["ownership-not-checked"]), "the row is always there")
    same(reasons(listing, "anything.md"), [("files", "other")], "everything is taken")
    same(box.run("--bundle", box.out / "one")[0], 1, "--bundle without the digest")
    same(manifest_of(box.bundle("one"))["ownership_checked"], False, "what the manifest says")
    same(box.refused("org-z").cls, "unknown-organization", "an unknown id")
    same(box.refused("").cls, "unknown-organization", "an empty id")
    # The protection list names a second organization that has no record here.
    needles = box.write("pmo-instance/localized-context-needles.txt",
                        "".join(f"# protection: organization={o} confidence=high\nName {o[-1]}\n" for o in ("org-a", "org-b")))
    same(box.refused().cls, "records-unreadable", "a second organization on the protection list")
    needles.unlink()
    box.write("projects/_config/org-b.md", "---\nentity_type: Organization\norganization_id: org-b\n")
    same(box.refused().cls, "records-unreadable", "a damaged second record")


@arm(('for head, rel, defect in exc.damaged if head == self.head]', 'for head, rel, defect in exc.damaged]'),
     ('for head, rel, defect in exc.damaged if head == self.head]', 'for head, rel, defect in ()]'),
     ('            if self.count < 2:\n                raise\n', ''))
def export_names_its_own_damaged_records(box):
    """A damaged Portfolio record stops the export of every organization. The one that owns it is
    told which, in any state, in the operator's own terminal: no other run names a closed one's."""
    box.steady()
    record = "projects/_config/port-a/portfolio-record.md"
    for state in ("active", "closed", "archived"):
        box.write("projects/_config/org-a.md", org("org-a", state=state, owned=("projects/org-a-home",)))
        for what, rel, damaged in (("a field", record, box.portfolio("a", state="zz-state")),
                                   ("two states", "projects/_config/port-a/older-record.md", box.portfolio("a", state="archived"))):
            box.write(record, box.portfolio("a"))
            box.write(rel, damaged)
            for oid, more in (("org-a", ()), ("org-a", ("--list-to", box.tmp / "list")), ("org-b", ())):
                said = f"{what} of org-a's, {state}, for {oid}"
                code, out, err = box.run(*more, oid=oid)
                same((code, out, err.split(":")[0]), (1, "", "EXPORT-STOP class=portfolio-record-damaged"), said)
                named = [line for line in err.splitlines()[1:] if rel.replace("projects/", "", 1) in line]
                same(bool(named), oid == "org-a", f"the record is named: {said}: {err}")
                expect(oid == "org-a" or not re.search("port-a|zz-", err), f"what another's run says: {said}: {err}")
            expect("port-a" not in box.run(agent=True)[2], "an agent session is told the record")
            (box.ws / rel).unlink()
        box.write(record, box.portfolio("a"))
    for path in ("_config/org-a.md", "_config/port-a", "proj-a", "org-a-home"):
        gone = box.root / path
        shutil.rmtree(gone) if gone.is_dir() else gone.unlink()
    box.write("projects/_config/port-b/portfolio-record.md", box.portfolio("b", state="zz-state"))
    same(box.refused("org-b").cls, "records-unreadable", "with one organization")


@arm(('if ended.lines and not _who_asks():', 'if ended.lines:'),
     ('if opened is not None:\n        raise ListingError("half-done-move", opened.lines)', 'if False:\n        pass'),
     ('raise ListingError("journal-unreadable") from exc', 'return'))
def export_stops_on_a_half_done_move(box):
    h = box.mod.harness()
    lines = ("the move is half done: a synthetic record", "  finish it:  a command")
    opened_move = types.SimpleNamespace(lines=lines)
    with patched(h, "open_move", lambda root: opened_move):
        refusal = box.refused()
        for agent in (False, True):
            code, out, err = box.run(agent=agent)
            same((code, out, err.split(":")[0]), (1, "", "EXPORT-STOP class=half-done-move"), "the command")
            same([line in err for line in lines], [not agent] * 2, f"the move's own lines, agent session: {agent}")
    same((refusal.cls, refusal.lines), ("half-done-move", lines), "while a move is half done")
    journal = box.write("projects/_config/.migration-harness-journal.jsonl", '{"event": "x", "run_id": "y"}\n')
    same(box.list().organization_id, "org-a", "a journal with no move in it")
    journal.chmod(0)
    try:
        same(box.refused().cls, "journal-unreadable", "a journal that cannot be read")
    finally:
        journal.chmod(0o600)


def stopped_run(box, write, *action) -> str:
    """The id of a harness run that died just before its write number `write`, by the harness
    suite's own way to stop one. Its lock is deleted afterwards, as the harness says to do."""
    spec = importlib.util.spec_from_file_location("harness_suite", HERE / "test_migration_harness.py")
    suite = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(suite)
    names = {"H": box.mod.harness(), "ROOT": box.root, "WS": box.ws}
    exec(suite.COMMAND_LINE + suite.KILLS, names)
    with box.environ():
        same(names["KILLED"](write, *action), 9, f"the exit of a run killed at write {write}")
    (box.root / "_config/.migration-harness.lock").unlink()
    lines = map(json.loads, (box.root / "_config/.migration-harness-journal.jsonl").read_text(encoding="utf-8").splitlines())
    return [line["run_id"] for line in lines if line["event"] == "intent"][-1]


@arm(('    if interrupted:\n        raise ListingError("harness-interrupted"', '    if False:\n        raise ListingError("harness-interrupted"'))
def export_stops_on_an_interrupted_run(box):
    box.steady()
    move = ("--move-record", "org-b", "proj-a/PROJECT.md", "--portfolio", "port-b")
    record, whole = box.root / "proj-a/PROJECT.md", paths_of(box.list(), "files")
    whose = {5: None, 12: "port-b"}                      # what the record says, seven writes to an act
    for write, portfolio in whose.items():
        run = stopped_run(box, write, *move)
        same(re.findall(r"(?m)^portfolio_id: (.*)$", record.read_text(encoding="utf-8")), [portfolio] if portfolio else [],
             f"the record, stopped at write {write}")
        for oid in ("org-a", "org-b"):
            refusal = box.refused(oid)
            same((refusal.cls, [run in line for line in refusal.lines]), ("harness-interrupted", [True]), f"{oid}, stopped at {write}")
        for more in ((), ("--list-to", box.out / "list"), ("--bundle", box.out / "bundle")):
            code, out, err = box.run(*more)
            same((code, out, err.split(":")[0]), (1, "", "EXPORT-STOP class=harness-interrupted"), f"{more[:1]}, stopped at {write}")
            expect("was interrupted" in err and run in err and
                   'Roll it back first: docs/organizations.md, "One run at a time"' in err, f"the message: {err}")
        same(os.listdir(box.out), [], "what the stopped commands left")
        harnessed(box, "--rollback", run)
        if write == 5:
            same((paths_of(box.list(), "files"), box.list().open), (whole, ()), "org-a's files after the rollback of the first act")
    same(box.refused().cls, "half-done-move", "after the rollback of the second act, the first one stands")
    harnessed(box, *move)
    same([reasons(box.list(oid), "proj-a/PROJECT.md") for oid in ("org-a", "org-b")],
         [[("elsewhere", "another-organization")], [("files", "project")]], "once the move is through")


# --------------------------------------------------------------------------- #
# Order, digest and names.
# --------------------------------------------------------------------------- #

@arm(('return tuple(sorted(rows, key=lambda row: _bytes(row.path)))', 'return tuple(rows)'),
     ('if "os-metadata" in (kind, getattr(row, "detail", None)):\n                continue', ''),
     ('    for group in groups:\n        add(group)\n', ''),
     ('f"config:{name}", "config-copy"', 'f"config:{folder}/{name}", "config-copy"'),
     ('rule, older = chain_rule(listing)\n    _look_at_the_lock(args.root)', 'rule, older = chain_rule(listing)'))
def export_listing_is_stable(box):
    everything(box)
    box.write("pmo-instance/people-roster.yaml",
              "people:\n  - person_id: z\n    owner_org_hint: org-a\n  - person_id: a\n    owner_org_hint: org-a\n")
    box.put(box.config / f".operator.toml.pre-migration-{RUN}", "x")
    first, digest = box.list(), box.mod.listing_digest
    listdir = os.listdir
    other = box.tmp / "home/config-2"
    shutil.copytree(box.config, other)
    with patched(os, "listdir", lambda *a: sorted(listdir(*a), reverse=True)):
        again = box.list(config_root=other)
    same(again, first, "a second run, with the folders read in another order and the config moved")
    same(digest(again), digest(first), "its digest")
    everything_in = digest(first)
    for group in ("files", "left_out", "parts", "leftovers"):
        same(paths_of(first, group), sorted(paths_of(first, group), key=os.fsencode), f"the order of {group}")
    order = [box.mod.ELSEWHERE_ORDER.index(r.reason) for r in first.elsewhere]
    same(order, sorted(order), "the order of the reasons elsewhere")
    box.write("projects/proj-a/._plan-a.md")
    box.write("projects/.DS_Store")
    same(digest(box.list()), everything_in, "the digest after the system made files of its own")
    box.write("projects/proj-a/notes/plan-a.md", "another text\n")
    same(digest(box.list()), everything_in, "the digest after an edit inside a file")
    box.write("projects/proj-a/added.md")
    expect(digest(box.list()) != everything_in, "a file was added and the digest is the same")
    expect(digest(first, ("files", "left_out", "parts", "leftovers", "open")) != digest(first), "leftovers do not count")
    lock = box.write("projects/_config/.migration-harness.lock", "")
    code, out, err = box.run()
    same((code, out, err.split(":")[0]), (1, "", "EXPORT-STOP class=harness-running"), "while the harness runs")
    lock.unlink()
    listed = box.mod.organization_listing

    def meanwhile(*a, **kw):
        lock.write_text("")
        return listed(*a, **kw)
    with patched(box.mod, "organization_listing", meanwhile):
        code, out, err = box.run()
    same((code, out, err.split(":")[0]), (1, "", "EXPORT-STOP class=harness-running"), "a run that began meanwhile")
    lock.unlink()
    box2 = first.__class__(**{**first.__dict__, "leftovers": ()})
    expect(digest(box2, ("files", "left_out", "parts", "leftovers", "open")) != digest(box2),
           "a disposal's digest fits an export")


@arm(('.casefold()\n    return unicodedata', '\n    return unicodedata'),
     ('once = unicodedata.normalize("NFC", name).casefold()\n    return unicodedata.normalize("NFC", once)', 'return name.casefold()'),
     ('if name != here[-1] and _os_metadata(name):\n                name = "_" + name', 'pass'),
     ('in ("Cc", "Cs")', 'in ("Cc",)'),
     ('while _folded(stored) in used:', 'if _folded(stored) in used:'))
def export_stores_clashing_names_apart(box):
    stored = box.mod.stored_names
    composed, apart = "caf\u00e9.md", unicodedata.normalize("NFD", "caf\u00e9.md")
    for given, want in (
            (["a/x.md", "a/y.md"], ["a/x.md", "a/y.md"]),
            (["a/X.md", "a/x.md", "b/x.md"], ["a/X.md", "a/x.md~2", "b/x.md"]),
            ([apart, composed], [apart, composed + "~2"]),
            (["A/one", "a/one", "a/two"], ["A/one", "a~2/one", "a~2/two"]),
            (["X", "X~2", "x"], ["X", "X~2", "x~3"]),
            (["a\nb", "a_b", "c\\d"], ["a_b", "a_b~2", "c_d"]),
            (["n\udcff", "del\x7f"], ["n_", "del_"]),
            ([".\x01x", "._x"], ["_._x", "._x"])):
        got = stored(given)
        same([got[p] for p in given], want, f"the stored names of {given!r}")
        folded = [unicodedata.normalize("NFC", p.casefold()) for p in got.values()]
        expect(len(set(folded)) == len(given), f"two of {given!r} are stored under one name")

    # From end to end: names this disk can hold and a list of checksums cannot.
    for name in ("two\nlines.md", "back\\slash.md", " blanks .md ", "bell\x07.md"):
        box.write(f"projects/proj-a/{name}", f"text of {name}")
    folder = box.bundle()
    rows = {f["path"]: f.get("stored") for f in manifest_of(folder)["files"]}
    for name, want in (("two\nlines.md", "two_lines.md"), ("back\\slash.md", "back_slash.md"), (" blanks .md ", None),
                       ("bell\x07.md", "bell_.md")):
        same(rows[f"projects/proj-a/{name}"], want and f"projects/proj-a/{want}", f"the stored name of {name!r}")
        same((folder / "files/projects/proj-a" / (want or name)).read_text(), f"text of {name}", f"the copy of {name!r}")
    same((box.verify(folder, box.seal)[0], recipient(folder)), (0, (False, box.seal)), "the check of odd names")


# --------------------------------------------------------------------------- #
# The command: its rule, its targets, its list and what it prints.
# --------------------------------------------------------------------------- #

RULES = (                                                # the record's `policy` lines, and the rule they set
    ("", "none-set"),
    ("policy:\n  retention_days: 3", "none-set"),
    ("policy:\n  # export_rule: allowed", "none-set"),
    ("policy:\n  export_rule: allowed", "allowed"),
    ("policy:\n  export_rule: \"allowed\"   # said so", "allowed"),
    ("policy:\n  allowed_connector_ids:\n    - jira\n  export_rule: allowed", "allowed"),
    ("policy: {export_rule: allowed, retention_days: 3}", "allowed"),
    ("policy:\n  export_rule: approval-needed", "approval-needed"),
    ("policy:\n  export_rule: not-allowed", "not-allowed"),
    ("policy:\n  allowed_connector_ids:\n    - jira\n  export_rule: not-allowed", "not-allowed"),
    ("policy:\n  \"export_rule\": not-allowed", "not-allowed"),
    ("policy:\n  export_rule: not-allowed\n  export_rule: allowed", "not-allowed"),
    ("policy:\n  export_rule: >\n    not-allowed", "not-allowed"),
    ("policy: {export_rule: not-allowed}", "not-allowed"),
    ("policy:\n  export_rule: allowed\n  export_rule: allowed", "unrecognized"),
    ("policy:\n  export_rule:", "unrecognized"),
    ("policy:\n  export_rule: Allowed", "unrecognized"),
    ("policy:\n  export_rule: planted-value", "unrecognized"),
    ("policy:\n  export-rule: allowed", "unrecognized"),
    ("policy:\n  other:\n    export_rule: allowed", "unrecognized"),
    ("policy:\n  - export_rule: allowed", "unrecognized"),
    ("policy: allowed", "unrecognized"))


@arm(('if NOT_ALLOWED.search(text):', 'if False:'),
     ('return "none-set" if mapping else "unrecognized"', 'return "none-set"'),
     ('return word if word in RULES else "unrecognized"', 'return word if word in RULES else "none-set"'),
     ('or len(found) != 1 or text.count("export_rule") != 1:', 'or not found:'),
     ('return 1 if listing.open or rule in RULE_STOPS else 0', 'return 1 if listing.open else 0'),
     ('if rule == "not-allowed" or rule in RULE_STOPS and args.approval is None:', 'if rule in RULE_STOPS and args.approval is None:'),
     ('or rule in RULE_STOPS and args.approval is None:', 'or False:'),
     ('"export_rule": {"value": rule, "approval": approval}', '"export_rule": {"value": rule, "approval": None}'))
def export_honors_the_rule(box):
    box.steady()
    for policy, want in RULES:
        text = org("org-a", owned=("projects/org-a-home",), extra=policy)
        same(box.mod.export_rule(text.encode()), want, f"the rule of {policy!r}")
        same(box.mod.export_rule(text.replace("\n", "\r\n").encode()), want, f"with CRLF, {policy!r}")
    for state in ("active", "archived"):
        for policy, want in RULES[0], RULES[3], RULES[7], RULES[8], RULES[17]:
            box.write("projects/_config/org-a.md", org("org-a", state, owned=("projects/org-a-home",), extra=policy))
            code, out, _err = box.run()
            head = out.splitlines()[0]
            same(head, f"EXPORT  organization=org-a state={state} ownership-checked=yes rule={want}", "the first line")
            same(code, 0 if want in ("none-set", "allowed") else 1, f"the preview's exit with {want} on {state}")
            expect("planted-value" not in out, "the record's own value is printed")
            stop = {"approval-needed": "rule-approval", "unrecognized": "rule-unrecognized",
                    "not-allowed": "rule-not-allowed"}.get(want)
            for approval in (), ("--approval", "Person A, 2026-06-30"):
                code, out, err = box.run("--bundle", box.out / "bundle", *approval)
                if stop and (not approval or want == "not-allowed"):
                    same((code, out, err.split(":")[0], os.listdir(box.out)), (1, "", f"EXPORT-STOP class={stop}", []),
                         f"--bundle with {want} on {state}, approval {approval}")
                    expect("planted-value" not in err, "a stop repeats the record's own value")
                else:
                    same((code, err), (0, ""), f"--bundle with {want} on {state}, approval {approval}")
                    same(manifest_of(box.out / "bundle")["export_rule"],
                         {"value": want, "approval": approval[1] if approval else None}, "the rule in the manifest")
                    shutil.rmtree(box.out)


def policy_of(rule) -> str:
    return f"policy:\n  export_rule: {rule}" if rule else ""


OLDER = ("_config/org-a.md", "_config/org-old.md", "_config/org-older.md")


def the_records_say(box, paths=OLDER):
    """org-a replaced org-old, which had replaced org-older: a way to give each record its rule."""
    ids = ("org-a", "org-old", "org-older", None)

    def says(*rules) -> None:
        for n, (path, rule) in enumerate(zip(paths, rules + (None, None))):
            box.write(f"projects/{path}", org(ids[n], "archived" if n else "active", owned=() if n else ("projects/org-a-home",),
                                              supersedes=ids[n + 1], extra=policy_of(rule)))
    return says


@arm(('    if "not-allowed" in said:\n        return "not-allowed", said[0] != "not-allowed"\n', ''),
     ('    if said[0] != "none-set":\n        return said[0], False\n', ''),
     ('for rule in ("unrecognized", "approval-needed", "allowed"):', 'for rule in ("allowed", "approval-needed", "unrecognized"):'),
     ('for rule in ("unrecognized", "approval-needed", "allowed"):', 'for rule in ("approval-needed", "unrecognized", "allowed"):'),
     ('    if older:\n        said.append(', '    if False:\n        said.append('),
     ('f"{text} {OLDER_RULE}" if older else text', 'text'))
def export_honors_the_rule_of_every_record(box):
    """org-a replaced org-old, which had replaced org-older. The older ones' records count too."""
    box.steady()
    says = the_records_say(box)
    older = " The rule stands in a record that this one replaced."
    for rules, rule, code, said in (
            ((None, "not-allowed"), "not-allowed", 1, "this organization's export_rule is not-allowed." + older),
            ((None, "allowed"), "allowed", 0, older[1:]), (("allowed", "maybe"), "allowed", 0, None), ((None,), "none-set", 0, None)):
        says(*rules)
        got, out, _err = box.run()
        same((out.splitlines()[0].split()[-1], got, re.findall("(?m)^RULE    (.*)$", out)),
             (f"rule={rule}", code, [said] if said else []), f"the preview with {rules}")
        expect("org-old" not in out, "the preview names a replaced id")
        code, _out, err = box.run("--bundle", box.out / "bundle")
        same((code, "rule stands in a record" in err), (bool(got), bool(got)), f"--bundle with {rules}")
        shutil.rmtree(box.out)
    listing = box.list()
    for *rules, want in (
            ("allowed", None, "not-allowed", ("not-allowed", True)), ("approval-needed", "not-allowed", None, ("not-allowed", True)),
            ("maybe", "not-allowed", None, ("not-allowed", True)), ("not-allowed", "allowed", None, ("not-allowed", False)),
            ("not-allowed", "not-allowed", None, ("not-allowed", False)), ("allowed", "approval-needed", None, ("allowed", False)),
            ("maybe", "allowed", None, ("unrecognized", False)), ("approval-needed", "maybe", "allowed", ("approval-needed", False)),
            (None, "approval-needed", "maybe", ("unrecognized", True)), (None, "allowed", "approval-needed", ("approval-needed", True)),
            (None, None, "allowed", ("allowed", True)), (None, None, None, ("none-set", False))):
        says(*rules)
        same(box.mod.chain_rule(listing), want, f"the rule of {rules}")

    # The rule is taken again from the records as they were copied, without their protection entries.
    for policy, want in RULES:
        cut = [box.mod._without_protection(org("org-a", extra="\n".join(blocks)).encode())
               for blocks in ((PROTECTION.format("A"), policy), (policy, PROTECTION.format("A")))]
        same([box.mod.export_rule(data) for data in cut], [want, want], f"the rule of {policy!r} once the entries are out")


@arm(('        if chain_rule(listing, copies)[0] != rule:\n', '        if False:\n'),
     ('        if chain_rule(listing, copies)[0] != rule:\n', '        if chain_rule(listing)[0] != rule:\n'),
     ('copies.get(path) or Path(listing.workspace_root, path)', 'copies.get(path, Path(os.devnull)) if copies else Path(listing.workspace_root, path)'),
     ('        raise _stopped("records-changed", RECORDS_CHANGED) from exc\n', '        return "none-set", False\n'),
     ('_stopped("records-changed", RECORDS_CHANGED) from exc', '_stopped("records-changed", NOT_ITS) from exc'),
     ('_stopped("records-changed", RECORDS_CHANGED)\n    return', '_stopped("records-changed", NOT_ITS)\n    return'),
     ('one came, went or was replaced. Nothing was "\n                   "kept. ', 'one came, went or was replaced. "\n                   "'),
     ('    if (again.record, again.replaced_records) != (listing.record, listing.replaced_records):\n', '    if False:\n'))
def export_takes_the_rule_again_from_the_copies(box):
    """The records of the organization may change while the run copies them."""
    box.steady()
    says, told = the_records_say(box), []
    copy, check = box.mod.copy_file, box.mod.verify_bundle

    def run(*more, then=None, back=None):
        """--bundle while the records come to say `then` before the first copy, and `back` once all is copied.
        Each is a list of rules, or an act."""
        done = []

        def copying(entry, target, **kw):
            if then and not done:
                then() if callable(then) else says(*then)
            done.append(target)
            return copy(entry, target, **kw)

        def checking(*a, **kw):
            if back:
                back() if callable(back) else says(*back)
            return check(*a, **kw)
        with patched(box.mod, "copy_file", copying), patched(box.mod, "verify_bundle", checking):
            code, _out, err = box.run("--bundle", box.out / "bundle", *more)
        told[:] = err.partition(": ")[2:]
        if code == 0:
            shutil.rmtree(box.out)
        return code, err.split(":")[0], os.listdir(box.out)
    approved, stopped = ("--approval", "Person A, 2026-06-30"), (1, "EXPORT-STOP class=rule-changed", [])
    for first, more, then, want in (
            ((None,), (), ("not-allowed",), stopped), ((None,), (), (None, "not-allowed"), stopped), ((None,), (), ("allowed",), stopped),
            (("approval-needed",), approved, ("maybe",), stopped), (("allowed", "allowed"), (), (None, "allowed"), (0, "", [])),
            ((None,), (), None, (0, "", []))):
        says(*first)
        same(run(*more, then=then), want, f"{first}, then {then}")
    says(None)
    same(run(then=("not-allowed",), back=(None,)), stopped, "a rule that only the copied record holds")
    # A record that is not copied, because its name looks like a secret, is read where it lies.
    (box.root / OLDER[1]).rename(box.root / "_config/credentials.md")
    paths = (OLDER[0], "_config/credentials.md", OLDER[2])
    says = the_records_say(box, paths)
    same(reasons(box.list(), paths[1]), [("left_out", "secret-looking")], "a record with such a name")
    for then, want in ((None, (0, "", [])), ((None, "not-allowed"), stopped)):
        same(run(then=then), want, f"a record that is not copied, then {then}")
    # The records of the organization have to be the ones that were listed, to the end of the run.
    changed, new = (1, "EXPORT-STOP class=records-changed", []), box.root / "_config/org-new.md"
    text = ["the records of this organization changed during this run: one came, went or was replaced. Nothing was kept. "
            "Run the preview again.\n"]
    says(None)
    same((run(back=(box.root / paths[1]).unlink), told), (changed, text), "a record that is not copied, gone after the last listing")
    box.write(f"projects/{paths[1]}", org("org-old", "archived"))
    box.write(f"projects/{paths[0]}", org("org-a", owned=("projects/org-a-home",), supersedes="org-old"))
    same((run(then=lambda: new.write_text(org("org-new", supersedes="org-a", extra=policy_of("not-allowed")))), told), (changed, text),
         "a new record that replaces this one")


@arm(('parent = Path(os.path.realpath(folder or "."))\n    if name', 'parent = Path(folder or ".")\n    if name'),
     ('for end in ("", *beside)):', 'for end in ("",)):'),
     ('if not parent.is_dir():', 'if False:'),
     ('protection().inside_git_work_tree(parent) or any(', 'any('),
     ('if inside(parent, context.workspace_root):', 'if False:'),
     ('if any(inside(parent, owned) for owned, _head in context.owned_paths):', 'if False:'),
     ('for found in resolver()._leak_risk_paths(context.workspace_root).values() for p in found]', 'for p in ()]'),
     ('private += [Path(p) for p in (config_root, memory_root) if p is not None]', 'pass'),
     ('for above in (parent, *parent.parents) for mark', 'for above in (parent,) for mark'),
     ('    _check_target(args, args.list_to)\n', ''))
def export_refuses_a_target(box):
    box.steady()
    out, elsewhere = box.tmp / "out", box.tmp / "elsewhere"
    for folder in (out, elsewhere, box.tmp / "repo/.git", box.tmp / "repo/sub", box.tmp / "tree", box.tmp / "inst",
                   box.tmp / "plain", box.memory / "sub"):
        folder.mkdir(parents=True)
    box.put(box.tmp / "tree/.git", "gitdir: x\n")
    box.put(out / "file", "")
    box.put(out / "listed.list.tsv", "")
    os.symlink("nothing", out / "dead")
    for name, target in (("to-ws", box.root), ("to-memory", box.memory / "sub"), ("to-out", elsewhere)):
        os.symlink(target, out / name)
    os.symlink(elsewhere, box.ws / "work-link")
    box.write("projects/_config/org-b.md", org("org-b", owned=("projects/org-b-home", "work-link")))
    ask = box.mod.target_refusal

    def why(target, **kw):
        with box.environ(PMO_INSTANCE_PATH=str(box.tmp / "inst")):
            return ask(target, root=box.root, workspace_root=box.ws, **kw)
    both = {"config_root": box.config, "memory_root": box.memory}
    for target, want in (
            (out / "new", None), (f"{out}/new/", None), (out / "listed", None),
            (out / "file", "target-exists"), (out / "dead", "target-exists"), (out, "target-exists"),
            ("/", "target-exists"), (f"{out}/..", "target-exists"),
            (out / "gone/new", "target-parent"), (out / "file/new", "target-parent"),
            (box.tmp / "repo/new", "target-in-repository"), (box.tmp / "repo/sub/new", "target-in-repository"),
            (box.tmp / "tree/new", "target-in-repository"), (HERE / "new", "target-in-repository"),
            (box.ws / "new", "target-in-workspace"), (box.root / "proj-a/new", "target-in-workspace"),
            (out / "to-ws/new", "target-in-workspace"), (elsewhere / "new", "target-in-owned-path"),
            (out / "to-out/new", "target-in-owned-path"), (box.tmp / "inst/new", "target-in-private-home"),
            (box.config / "new", "target-in-private-home"), (box.memory / "sub/new", "target-in-private-home"),
            (out / "to-memory/new", "target-in-private-home")):
        same(why(target, **both), want, f"{target} with both folders given")
        same(why(target), want, f"{target} with neither given")
    same(why(out / "listed", beside=(".list.tsv",)), "target-exists", "a name whose list is there")
    same([why(box.tmp / "plain/new", config_root=box.tmp / "plain"), why(box.tmp / "plain/new")],
         ["target-in-private-home", None], "a config folder with no mark in it")

    before = sorted(os.listdir(box.ws))
    code, printed, err = box.run("--list-to", box.ws / "planted-list")
    same((code, printed, err.split(":")[0]), (2, "", "EXPORT-REFUSED class=target-in-workspace"), "the command")
    expect("planted-list" not in err, "the refusal repeats the target")
    same(sorted(os.listdir(box.ws)), before, "the workspace after a refused target")


@arm(('elif r.reason in ("another-organization", ANOTHERS_UNREAD, "private-list"):', 'elif r.reason in ("private-list",):'),
     ('os.O_NOFOLLOW, 0o600)', 'os.O_NOFOLLOW, 0o644)'),
     ('("digest", listing_digest(listing))', '("digest", listing_digest(listing, ("files",)))'),
     ('    except BaseException:\n        os.unlink(path)\n        raise', '    except BaseException:\n        raise'),
     ('"\\\\n" if c == "\\n" else', '"\\n" if c == "\\n" else'),
     ('secrets.token_hex(32)', '"0" * 64'),
     ('group = "open" if (r.reason, r.path) in waits else "elsewhere"', 'group = "elsewhere"'))
def export_writes_the_list(box):
    box.steady()
    everything(box)
    box.write("projects/proj-a/two\nlines.md")
    out = box.tmp / "out"
    out.mkdir()
    keep = os.umask(0o022)
    try:
        texts = []
        for name in ("one.tsv", "two.tsv"):
            code, printed, err = box.run("--list-to", out / name)
            same((code, err), (0, ""), "the command")
            same(stat.S_IMODE((out / name).stat().st_mode), 0o600, "the list's mode")
            texts.append((out / name).read_text(encoding="utf-8").splitlines())
        same(box.run("--list-to", out / "three.tsv", oid="org-z")[0], 2, "an unknown organization")
    finally:
        os.umask(keep)
    same(sorted(os.listdir(out)), ["one.tsv", "two.tsv"], "a run that stops leaves no list")
    listing = box.list()
    first, second = texts
    same((first[1:], first[0].split("\t")[0]), (second[1:], "pmo-organization-list/1"), "two lists")
    expect(re.fullmatch(r"[0-9a-f]{64}", first[0].split("\t")[1]) and first[0] != second[0], "the random line")
    same(first[-1], f"digest\t{box.mod.listing_digest(listing)}", "the last line")
    rows = [line.split("\t") for line in first[2:-1]]
    same({len(row) for row in rows}, {6}, "the columns")
    expect(["projects/proj-a/two\\nlines.md"] == [r[3] for r in rows if "two" in r[3]], "a newline in a name")
    others = [r for r in rows if r[2] == "another-organization"]
    expect(others and all(r[0] and r[3:] == ["", "", ""] for r in others), "another organization's row holds more than a number")
    whole = "\n".join(first)
    for planted in ("proj-b", "plan-b", "org-b", "person-b", "port-b"):
        expect(planted not in whole, f"the list holds {planted}")
    same(sorted((r[2], r[3]) for r in rows if r[1] == "open"), sorted((o.reason, o.path) for o in listing.open), "what waits")
    same(sum(1 for r in rows if r[1] == "files"), len(listing.files), "the files")
    same(printed.splitlines()[-1], "LIST written items={} open={}".format(
        sum(len(getattr(listing, g)) for g in ("files", "left_out", "parts", "leftovers"))
        + sum(1 for r in listing.elsewhere if r.reason != "platform"), len(listing.open)), "the last line printed")


@arm(('    if who:\n        raise _refused(who, NOT_THE_OPERATOR[who])', '    if False:\n        pass'),
     ('    elif _who_asks():\n', '    elif False:\n'),
     ('[f"OPEN    reason={reason} count={waits[reason]}" for reason in sorted(waits)]',
      '[f"OPEN    reason={r.reason} path={r.path}" for r in listing.open]'),
     ('kept = message if re.match(', 'kept = message if True or re.match('),
     ('ended = _stopped("internal", "")', 'raise'))
def export_prints_no_names_in_a_session(box):
    box.steady()
    everything(box)
    names = {n for _h, folders, files in os.walk(box.ws) for n in folders + files if "." in n or "-" in n}
    names = names - {"org-a"} | {"Organization A", "Organization B", str(box.tmp)}
    expect(len(names) > 25, "the workspace holds few names")

    def clean(text, what):
        same([n for n in sorted(names) if n in text], [], f"names in {what}")
        expect(not re.search(r"[0-9a-f]{64}", text), f"a digest in {what}")
    operator = "The operator writes and reads the list with --list-to, in their own terminal, outside any agent session."
    waits = len(box.list().open)
    for agent, terminal, end in ((True, True, operator), (False, False, operator), (False, True,
            "Write the list with --list-to <file>, read it, then give --accept the digest on its last line.")):
        code, out, err = box.run(agent=agent, terminal=terminal)
        same((code, err, out.splitlines()[-1]), (1, "", f"NEXT    {waits} items wait. {end}"), "a preview")
        clean(out, "a preview")
    folder, seal = box.bundle("checked"), box.seal
    for more, want in (((), 0), (("--seal", "0" * 64), 1)):
        code, out, err = box.run(args=["--verify", str(folder), *more], agent=True)
        same(code, want, "--verify in a session")
        clean(out + err, "what --verify prints")
        expect(seal not in out + err, "--verify prints the seal")
    for more in (("--planted-option", "x"), ("--list-to",), ("planted-word",), ("--accept=planted",),
                 ("--bundle", "x", "--accept", "planted"), ("--bundle", "x", "--approval", "planted\nline"),
                 ("--bundle", "x", "--approval", "planted" * 30), ("--bundle", "x", "--approval", " "),
                 ("--bundle", "planted", "--list-to", "x"), ("--seal", "planted"), ("--verify", "planted"),
                 ("--with-protection",), ("--approval", "planted")):
        code, out, err = box.run(*more)
        same((code, out, err.split(":")[0]), (2, "", "EXPORT-REFUSED class=usage"), f"with {more}")
        expect("planted" not in err, f"a usage refusal repeats {more}")
        clean(err, "a usage refusal")
    with patched(box.mod, "organization_listing", lambda *a, **kw: {}[str(box.root)]):
        try:
            box.run()
        except KeyError as exc:
            raise Failed("an unforeseen error is not caught") from exc
        except RuntimeError as exc:
            same(str(exc), "the tool ended with class=internal", "an unforeseen error")

    # The operator's own terminal, for real: a session's marker or a missing terminal refuses.
    target = box.tmp / "home/listed"
    for kw, cls in (({"agent": True}, "agent-session"), ({"terminal": False}, "not-a-terminal")):
        for option in ("--list-to", "--bundle"):
            code, out, err = box.child(option, target, **kw)
            same((code, out, err.split(":")[0]), (2, "", f"EXPORT-REFUSED class={cls}"), f"{option} with {kw}")
            expect(not target.exists(), "a refused run wrote something")
    code, out, err = box.child("--list-to", target)
    same((code, err, target.exists()), (0, "", True), "--list-to at the operator's terminal")
    clean(out, "what --list-to prints")


# --------------------------------------------------------------------------- #
# The bundle and its check.
# --------------------------------------------------------------------------- #

def manifest_of(folder) -> dict:
    return json.loads((folder / "manifest.json").read_text(encoding="utf-8"))


def sums_of(folder) -> dict:
    return {line[66:]: line[:64] for line in (folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines()}


def files_in(folder) -> dict:
    """{path: content} of every entry that is not a folder."""
    return {os.path.relpath(os.path.join(here, n), folder): Path(here, n).read_bytes()
            for here, _folders, names in os.walk(folder) for n in names}


def checked(folder, **counts) -> str:
    """The verdict line `--verify` gives for these problems."""
    want = {"changed": 0, "missing": 0, "extra": 0, "not-regular": 0, "manifest": "ok", "seal": "not-given"}
    want.update({k.replace("_", "-"): v for k, v in counts.items()})
    return ("EXPORT-STOP class=verify: " + " ".join(f"{k}={v}" for k, v in want.items())
            + ". For names, run the commands in README.txt.")


def with_shared_files(box) -> None:
    """The roster and the operator config, each with an entry of both organizations."""
    box.write("pmo-instance/people-roster.yaml", "people:\n" + "".join(
        f"  - person_id: roster-{x}\n    owner_org_hint: org-{x}\n" for x in "ab"))
    box.put(box.config / "operator.toml", trackers(("track-a", "org-a"), ("track-b", "org-b")))


@arm(('if counts[reason] or reason in ALWAYS_COUNTED}', 'if counts[reason]}'),
     ('"not_taken": [{"number": r.number, "reason": r.reason}', '"not_taken": [{"number": r.number, "reason": r.reason, "path": r.path}'),
     ('+ list(listing.leftovers)\n    parts', '\n    parts'),
     ('"left_out": [{"number": r.number, "path": r.path, "reason": r.reason} for r in listing.left_out]', '"left_out": []'),
     ('list_sha256=hashlib.sha256(data).hexdigest()', 'list_sha256=listing_digest(listing)'),
     ('"empty_folders": list(listing.empty_folders)', '"empty_folders": []'),
     ('umask = os.umask(0o077)', 'umask = os.umask(0o022)'),
     ('    os.utime(target, ns=(before.st_mtime_ns, before.st_mtime_ns))\n', ''),
     ('put(PART_FILES["trackers"], _bytes(', '(lambda *a: None)(PART_FILES["trackers"], _bytes('))
def export_writes_manifest_and_checksums(box):
    counts = manifest_of(box.bundle("clean"))["not_taken_counts"]
    same(counts, {"another-organization": 5, "neutral": 0, "platform": 0, "unassigned": 0, "unclassified": 0,
                  "unplaceable": 0}, "the counts with nothing of most kinds")

    everything(box)
    with_shared_files(box)
    old = 1_600_000_000_123_456_789
    os.utime(box.root / "proj-a/notes/plan-a.md", ns=(old, old))
    listing, folder = box.list(), box.bundle()
    manifest, sums, there = manifest_of(folder), sums_of(folder), files_in(folder)
    same(sorted(os.listdir(folder)), ["README.txt", "SHA256SUMS", "files", "manifest.json", "parts"], "the bundle")
    same(sorted(os.listdir(box.out)), ["bundle", "bundle.list.tsv", "clean", "clean.list.tsv"], "beside it")
    same(sums, {n: hashlib.sha256(data).hexdigest() for n, data in there.items() if n != "SHA256SUMS"}, "checksums")
    same({k: manifest[k] for k in ("format", "organization", "ownership_checked", "export_rule")},
         {"format": "pmo-organization-bundle/1", "organization": {"id": "org-a", "replaced_ids": [], "state": "active"},
          "ownership_checked": True, "export_rule": {"value": "none-set", "approval": None}}, "the manifest's head")
    expect(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", manifest["written_at"]), "written_at")

    # Every class is there: the files by their kinds, and the two shared files' entries.
    same([(f["path"], f["kind"], f["bytes"]) for f in manifest["files"]],
         [(r.path, r.kind, r.size) for r in listing.files], "the files")
    same({f["kind"] for f in manifest["files"]}, {"organization-record", "portfolio", "project", "person", "system",
                                                  "vendor", "shared-page", "home", "owned-path"}, "the kinds")
    for row in listing.files:
        same(there["files/" + row.path], (box.ws / row.path).read_bytes(), f"the copy of {row.path}")
    kept = folder / "files/projects/proj-a/notes/plan-a.md"
    same(({f["path"]: f["modified"] for f in manifest["files"]}["projects/proj-a/notes/plan-a.md"],
          kept.stat().st_mtime_ns // 10 ** 9), ("2020-09-13T12:26:40Z", 1_600_000_000), "a file's own time")
    same(manifest["parts"], [{"name": "people-roster", "items": 1}, {"name": "trackers", "items": 1}], "the parts")
    same(there["parts/people-roster.yaml"], b"people:\n  - person_id: roster-a\n    owner_org_hint: org-a\n", "roster")
    same(there["parts/trackers.toml"], b'[trackers.track-a]\nid = "track-a"\nplatform = "jira"\nidentifier = "KEY"\n'
         b'scope = "private"\norganization = "org-a"\n', "trackers")
    same(manifest["empty_folders"], ["projects/proj-a/empty"], "empty folders")

    # Every entry left out: one row, a number, a reason, and the same ones in the list.
    same([(r["number"], r["path"], r["reason"]) for r in manifest["left_out"]],
         [(r.number, r.path, r.reason) for r in listing.left_out], "what the bundle leaves out")
    same({r["reason"] for r in manifest["left_out"]}, {"git-data", "secret-looking", "symbolic-link", "special-file",
                                                      "os-metadata", "derived"}, "the reasons")
    rows = manifest["not_taken"]
    same([set(r) for r in rows], [{"number", "reason"}] * len(rows), "a row for an entry that is not its own")
    numbered = [(r["number"], r["reason"]) for r in manifest["left_out"] + rows]
    same([n for n, _reason in numbered], list(range(1, len(numbered) + 1)), "the numbers")
    listed = [line.split("\t") for line in (box.out / "bundle.list.tsv").read_text(encoding="utf-8").splitlines()]
    same([(int(r[0]), r[2]) for r in listed[2:] if r[0].isdigit()], numbered, "the list's numbers and reasons")
    for reason in ("neutral", "unassigned", "another-organization", "unplaceable", "unclassified", "harness-copy"):
        same(manifest["not_taken_counts"][reason], sum(1 for r in rows if r["reason"] == reason), f"the count of {reason}")
        expect(manifest["not_taken_counts"][reason], f"nothing is counted for {reason}")
    same(manifest["accepted_open"], [{"count": 1, "reason": r} for r in ("unassigned", "unclassified", "unplaceable")],
         "what was accepted")
    same(manifest["list_sha256"], hashlib.sha256((box.out / "bundle.list.tsv").read_bytes()).hexdigest(), "the list")
    text = (folder / "manifest.json").read_text(encoding="utf-8")
    for row in listing.elsewhere:
        expect(not row.path or row.path not in text, f"the manifest names {row.path}")
    expect(box.mod.listing_digest(listing) not in text, "the manifest holds the digest")
    for here, folders, names in os.walk(box.out):
        for name in folders + names:
            mode = stat.S_IMODE(os.lstat(os.path.join(here, name)).st_mode)
            same(mode, 0o700 if name in folders else 0o600, f"the mode of {name}")


@arm(('        changed += found != sums[name]\n', ''),
     ('changed, len(sums) - len(where), extra', 'changed, 0, extra'),
     ('extra = sum(1 for', 'extra = sum(0 for'),
     ('                not_regular += 1\n                there.add(name)', '                pass'),
     ('and _manifest_agrees(folder, sums)', 'and True'),
     ('return manifest["format"] == BUNDLE_FORMAT and sorted', 'return sorted'),
     ('named += [PART_FILES[row["name"]] for row in manifest["parts"]] + [MANIFEST, README]',
      'named += [n for n in listed if n in PART_FILES.values()] + [MANIFEST, README]'),
     ('seal.strip().casefold() else "differs")', 'seal.strip().casefold() else "ok")'),
     ('        if same:\n', '        if False:\n'),
     ('any(part in ("", ".", "..") for part in name.split("/"))', 'False'),
     ("find . ! -type d ! -name .DS_Store", "find . -type f ! -name .DS_Store"))
def export_verify_rejects_tampered_copy(box):
    with_shared_files(box)
    composed = unicodedata.normalize("NFC", "caf\u00e9.md")
    box.write(f"projects/proj-a/{composed}", "accent\n")
    good, seal = box.bundle(), box.seal
    code, line = box.verify(good, seal)
    expect(code == 0 and line.startswith("VERIFIED ") and line.endswith(" manifest=ok seal=ok system-files=0"), line)
    same(box.verify(good)[0], 0, "a good copy without the seal")
    same(box.verify(good, "0" * 64), (1, checked(good, seal="differs")), "a good copy with another seal")
    plan, record = "files/projects/proj-a/notes/plan-a.md", "files/projects/proj-a/PROJECT.md"
    planted = box.put(box.tmp / "outside.txt", (good / plan).read_bytes())

    def tampered(act):
        copy = Path(tempfile.mkdtemp(dir=box.tmp)) / "copy"
        shutil.copytree(good, copy)
        act(copy)
        return copy

    def edit(name, old, new):
        def act(copy):
            data = (copy / name).read_bytes()
            expect(old in data, f"{old!r} is not in {name}")
            (copy / name).write_bytes(data.replace(old, new, 1))
        return act

    def link(copy):
        (copy / plan).unlink()
        os.symlink(planted, copy / plan)

    def manifest_and_list(copy):
        """A file taken away, and both the manifest and the checksums made to fit."""
        (copy / plan).unlink()
        manifest = manifest_of(copy)
        manifest["files"] = [f for f in manifest["files"] if "files/" + f["path"] != plan]
        (copy / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        fit(copy)

    def said(**values):
        """These values in the manifest, and checksums that fit."""
        def act(copy):
            (copy / "manifest.json").write_text(json.dumps({**manifest_of(copy), **values}), encoding="utf-8")
            fit(copy)
        return act

    def fit(copy):
        (copy / "SHA256SUMS").unlink()
        (copy / "SHA256SUMS").write_text("".join(
            f"{hashlib.sha256(data).hexdigest()}  {n}\n" for n, data in sorted(files_in(copy).items())), encoding="utf-8")

    def another_accent(copy):
        folder = copy / "files/projects/proj-a"
        (folder / composed).unlink()
        (folder / unicodedata.normalize("NFD", composed)).write_text("accent\n")

    def outside(copy):
        sums = copy / "SHA256SUMS"
        sums.write_text(sums.read_text(encoding="utf-8") + hashlib.sha256(planted.read_bytes()).hexdigest()
                        + "  ../../outside.txt\n", encoding="utf-8")

    for what, act, want in (
            ("a changed file", edit(plan, b"plan", b"plot"), {"changed": 1}),
            ("a missing file", lambda c: (c / plan).unlink(), {"missing": 1}),
            ("an extra file", lambda c: (c / "files/extra.md").write_text("x"), {"extra": 1}),
            ("an added link", lambda c: os.symlink("plan-a.md", c / (plan + ".x")), {"not_regular": 1}),
            ("an added link to a folder", lambda c: os.symlink(".", c / "files/again"), {"not_regular": 1}),
            ("an added pipe", lambda c: os.mkfifo(c / "files/pipe"), {"not_regular": 1}),
            ("a file replaced by a link to its double", link, {"changed": 1, "not_regular": 1}),
            ("a changed manifest", edit("manifest.json", b'"active"', b'"closed"'), {"changed": 1, "manifest": "changed"}),
            ("a file more, and checksums that fit", lambda c: ((c / "files/extra.md").write_text("x"), fit(c)),
             {"manifest": "changed"}),
            ("a manifest of another format, and checksums that fit", said(format="pmo-organization-bundle/2"), {"manifest": "changed"}),
            ("a manifest that lacks a part, and checksums that fit", said(parts=manifest_of(good)["parts"][1:]), {"manifest": "changed"}),
            ("a line that leads out of the folder", outside, {"changed": 1})):
        copy = tampered(act)
        same(box.verify(copy), (1, checked(copy, **want)), what)
        # The ordinary commands follow a link to the same bytes, and know nothing of the manifest.
        same(recipient(copy)[0], want not in ({"manifest": "changed"}, {"changed": 1, "not_regular": 1}),
             f"what the commands in README.txt see of {what}")
    copy = tampered(manifest_and_list)
    same(box.verify(copy)[0], 0, "a manifest and checksums that were changed together, without the seal")
    same(box.verify(copy, seal), (1, checked(copy, seal="differs")), "the same with the seal")
    expect(recipient(copy)[1] != seal and recipient(good) == (False, seal), "what the recipient's commands say")
    same(box.verify(tampered(another_accent))[0], 0, "an accent stored in another form")

    def by_the_system(copy):
        (copy / ".DS_Store").write_text("x")
        (copy / "files/._projects").write_text("x")
    copy = tampered(by_the_system)
    code, line = box.verify(copy)
    expect(code == 0 and line.endswith("system-files=2"), f"with the system's own files: {line}")
    same(recipient(copy)[0], False, "the recipient's count with the system's own files")
    for act in (lambda c: (c / "SHA256SUMS").unlink(), lambda c: shutil.rmtree(c)):
        same(box.verify(tampered(act)), (1, "EXPORT-STOP class=not-a-bundle: there is no SHA256SUMS here, so this is "
                                            "not a finished bundle."), "no list of checksums")


def recipient(folder) -> tuple:
    """(whether the commands in README.txt show a problem, the seal they give): the commands as
    they stand there, in the form of this system."""
    text = (folder / "README.txt").read_text(encoding="utf-8")
    commands = re.findall(r"^     (\S.*)$", text, re.M)
    expect(len(commands) == 4, f"README.txt holds {len(commands)} commands")
    found = []
    for command in commands:
        here, _gap, linux = command.partition("(on Linux: ")
        if linux and not shutil.which("shasum"):
            here = linux.rstrip(")")
        done = subprocess.run(["bash", "-c", here], cwd=folder, capture_output=True, text=True, timeout=60)
        found.append((done.returncode, done.stdout.split()))
    (sums, _lines), (_rc, there), (_rc, listed), (_rc, seal) = found
    return bool(sums) or int(there[0]) != int(listed[0]) + 1, seal[0]


@arm(('def _look_at_the_lock(root) -> None:\n', 'def _look_at_the_lock(root) -> None:\n    open(os.path.join(root, CONFIG, ".taken"), "w").close()\n'),
     ('    os.utime(target, ns=(before.st_mtime_ns', '    os.utime(entry.source)\n    os.utime(target, ns=(before.st_mtime_ns'),
     ('            if not stat.S_ISREG(os.stat(key_file)', '            Path(key_file).touch()\n            if not stat.S_ISREG(os.stat(key_file)'),
     ('        home = sweep().default_home(self.ws)\n', '        home = sweep().default_home(self.ws)\n        os.makedirs(home, exist_ok=True)\n'))
def export_leaves_source_unchanged(box):
    everything(box)
    with_shared_files(box)
    with box.environ():
        accepted = Path(box.mod.sweep().default_home(box.ws))
    box.write("pmo-instance/ambient/org-a/run.json", "{}")
    out = box.out

    def state() -> dict:
        found = {}
        for here, folders, names in os.walk(box.tmp):
            if here == str(box.tmp):
                folders.remove("out")
                continue
            for path in [here] + [os.path.join(here, n) for n in names]:
                info = os.lstat(path)
                found[path] = (info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino,
                               Path(path).read_bytes() if stat.S_ISREG(info.st_mode) else sorted(os.listdir(path))
                               if stat.S_ISDIR(info.st_mode) else None)
        return found

    def unchanged(name, want, run):
        before = state()
        same(run()[0], want, f"the exit of {name}")
        after = state()
        same(sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p)), [], f"changed by {name}")
    unchanged("a preview before the first run of the sweep", 1, lambda: box.run())
    expect(not accepted.exists(), "the sweep has a folder")
    box.put(accepted / "some.baseline", "")
    for name, want, run in (
            ("a preview", 1, lambda: box.run()),
            ("a preview in a session", 1, lambda: box.run(agent=True)),
            ("a list", 0, lambda: box.run("--list-to", out / "list")),
            ("a run that waits", 1, lambda: box.run("--bundle", out / "none")),
            ("a refused run", 2, lambda: box.run("--bundle", box.root / "none")),
            ("a bundle", 0, lambda: (0, box.bundle())),
            ("a check", 0, lambda: box.verify(out / "bundle"))):
        unchanged(name, want, run)


def content_of(folder) -> dict:
    """The bundle's files but the record, and what the manifest says of them."""
    manifest = manifest_of(folder)
    return {"files": {n: data for n, data in files_in(folder).items()
                      if n.startswith(("files/", "parts/")) and not n.endswith("_config/org-a.md")},
            "rows": [f for f in manifest["files"] if f["kind"] != "organization-record"], "parts": manifest["parts"],
            "left_out": manifest["left_out"], "empty_folders": manifest["empty_folders"]}


@arm(('if organization_id not in self.orgs:\n', 'if self.orgs.get(organization_id, ("", ""))[1] != "active":\n'),
     ('"state": listing.state}', '"state": "active"}'))
def export_reads_closed_and_archived(box):
    everything(box)
    with_shared_files(box)
    record, was = box.root / "_config/org-a.md", None
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home", "work-a"),
                                               extra=PROTECTION.format("A")))
    for state, verb in (("active", ()), ("closed", ("--close-organization", "org-a", "--end-date", "2026-06-30")),
                        ("archived", ("--archive-organization", "org-a"))):
        if verb:
            harnessed(box, *verb)
        text = record.read_bytes()
        expect(f"lifecycle_state: {state}".encode() in text, f"the harness left the state other than {state}")
        folder = box.bundle(state, "--with-protection")
        same(manifest_of(folder)["organization"]["state"], state, "the state in the manifest")
        same((folder / "files/projects/_config/org-a.md").read_bytes(), text, "the record in the bundle")
        same(record.read_bytes(), text, "the record on disk")
        now = content_of(folder)
        same(now, was or now, f"the bundle of a {state} organization")
        was = now


@arm(('elif name not in sums and _os_metadata(entry):', 'elif name not in sums and entry.startswith("."):'),
     ('    not_regular += len(unread)\n', ''))
def export_verify_counts_what_it_cannot_name(box):
    """A hidden file that was added is a file more, like any other: only the two kinds the system
    makes itself are counted apart. And what lies in a folder nobody can open is not known, so
    that folder is no clean part of a bundle."""
    box.steady()
    good = box.bundle()
    same(box.verify(good)[0], 0, "the bundle as it was written")
    for name in (".DS_Store", "files/._plan-a.md"):
        box.put(good / name, "x")
    code, line = box.verify(good)
    same((code, line.split()[-1]), (0, "system-files=2"), "with the system's own files")
    for name in (".hidden", "files/projects/.note.md"):
        box.put(good / name, "x")
    same(box.verify(good), (1, checked(good, extra=2)), "with two hidden files more")
    for name in (".hidden", "files/projects/.note.md"):
        (good / name).unlink()
    box.put(good / "files/more/inside.md", "x")
    same(shut_for(good / "files/more", lambda: box.verify(good)), (1, checked(good, not_regular=1)), "with a folder that cannot be opened")


@arm(('    if interrupted:\n        raise ListingError("harness-interrupted"', '    if interrupted and opened is None:\n        raise ListingError("harness-interrupted"'))
def export_names_an_interrupted_run_first(box):
    """With an open move and an interrupted run at once, the run has to be rolled back first."""
    h, told = box.mod.harness(), {}
    for what, runs, opened in (("harness-interrupted", ["run-1"], None), ("half-done-move", [], ("line",)),
                               ("harness-interrupted", ["run-1"], ("line",))):
        with patched(h, "_interrupted", lambda _root, runs=runs: runs), \
                patched(h, "open_move", lambda _root, opened=opened: opened and types.SimpleNamespace(lines=opened)):
            refusal = box.refused()
        same(refusal.cls, what, f"with {len(runs)} runs interrupted and {'a' if opened else 'no'} move open")
        told[what] = refusal.lines
    same(told, {"harness-interrupted": ("  interrupted run:  run-1",), "half-done-move": ("line",)}, "what the operator is told")


def harness_run(box, *action, plan=None) -> tuple:
    argv = [sys.executable, str(EXPORT.parent / "migration-harness.py"), "--root", str(box.root), "--workspace-root",
            str(box.ws), *action]
    if action[0] in ("--set-key", "--clear-key", "--rollback"):      # these name the projects folder alone
        argv[4:6] = []
    with box.environ() as env:
        env = dict(env)
    done = subprocess.run(argv + (["--apply", "--plan", plan] if plan else []), capture_output=True, text=True,
                          env=env, stdin=subprocess.DEVNULL)
    return done.returncode, done.stdout + done.stderr


def harnessed(box, *action) -> None:
    """One act of the migration harness on the throwaway workspace: its preview, then the act."""
    code, shown = harness_run(box, *action)
    digest = re.findall(r"^plan digest: ([0-9a-f]{64})$", shown, re.M)
    expect(digest, f"the harness's preview: exit {code}, {shown}")
    code, done = harness_run(box, *action, plan=digest[-1])
    same(code, 0, f"the harness: {done}")


def appender(page, times):
    """A reader that adds to `page` after it read it, so many times."""
    left = [times]

    def read(handle, size):
        data = os.read(handle, size)
        if left[0] and data.startswith(b"first"):
            left[0] -= 1
            with open(page, "a") as out:
                out.write("more\n")
        return data
    return read


def bundled(box, reader=os.read, act=None) -> tuple:
    """--bundle with this reader; `act` happens after the listing and before the first copy."""
    copy = box.mod.copy_file

    def copying(entry, target, _done=[], **_kw):
        if act and not _done:
            _done.append(act())
        return copy(entry, target, read=reader)
    with patched(box.mod, "copy_file", copying):
        return box.run("--bundle", box.out / "bundle")


AWAY = "moving.md was deleted, moved or replaced by something that is no file"
NO_MORE = ("is no longer shown to be this organization's. Since it was listed it has changed, or a record that says whose it is has. "
           "Preview again, and look at what is there now. Nothing was kept.")


@arm(('if _what(os.fstat(keep)) != _what(before) or size != before.st_size:', 'if False:'),
     ('for _attempt in range(2):\n        try:\n            return _copy_once', 'for _attempt in range(1):\n        try:\n            return _copy_once'),
     ('        shutil.rmtree(partial, ignore_errors=True)\n', ''),
     ('.free < sum(row.size for row in listing.files):', '.free < 0:'),
     ('files[row.path] if row.path in late else row', 'files[row.path]'),
     ('files[row.path] if row.path in late else row', 'row'))
def export_stops_when_a_file_changes(box):
    box.steady()
    page = box.write("projects/proj-a/notes/moving.md", "first\n")
    copy = box.mod.copy_file
    row = next(r for r in box.list().files if r.path.endswith("moving.md"))
    target = box.out / "copy"
    for times, text in ((0, "first\n"), (1, "first\nmore\n")):
        same(copy(row, target, read=appender(page, times)).size, len(text), f"the size after {times} changes")
        same(target.read_text(), text, f"the copy after {times} changes")
        target.unlink()
    try:
        copy(row, target, read=appender(page, 2))
        raise Failed("a file that changed twice was copied")
    except box.mod.Ended as exc:
        same((exc.code, exc.cls, target.exists()), (1, "changed-while-copying", False), "after two changes")

    page.write_text("first\n")
    code, _out, err = bundled(box, appender(page, 2))
    same((code, err.split(":")[0], os.listdir(box.out)), (1, "EXPORT-STOP class=changed-while-copying", []), "two changes")
    expect("projects/proj-a/notes/moving.md changed twice" in err, "the operator is not told which file")
    def noted() -> tuple:
        row, = [f for f in manifest_of(box.out / "bundle")["files"] if f["path"] == "projects/proj-a/notes/moving.md"]
        shutil.rmtree(box.out)
        return row["bytes"], row["modified"]
    page.write_text("first\n")
    os.utime(page, (0, 0))
    same(bundled(box, appender(page, 1))[0], 0, "one change")
    same(noted(), (len("first\nmore\n"), box.mod._utc(page.stat().st_mtime_ns)), "the size and the time in the manifest")
    page.write_text("first\n")
    os.utime(page, (0, 0))
    again, calls = box.mod.organization_listing, []

    def saved_late(*a, **kw):
        if calls:                                        # the tool lists once more after the copy
            page.write_text("saved after it was copied\n")
        calls.append(1)
        return again(*a, **kw)
    with patched(box.mod, "organization_listing", saved_late):
        same(bundled(box)[0], 0, "a change after the copy")
    same(noted(), (len("first\n"), box.mod._utc(0)), "the manifest says what was copied")

    with patched(shutil, "disk_usage", lambda _p: types.SimpleNamespace(free=10)):
        code, _out, err = bundled(box)
    same((code, err, os.listdir(box.out)), (1, "EXPORT-STOP class=no-space: the target's disk has less free space than "
                                               "the files need.\n", []), "a disk with no room")


@arm(('    listing = _as_copied(listing, late)\n', ''),
     ('if path in late and (row.device, row.inode, row.size, row.mtime) != late[path][1:]:', 'if False:'),
     ('GONE if isinstance(exc, _Gone) else CHANGED_TWICE', 'CHANGED_TWICE'),
     ('NOT_ITS if os.path.lexists(os.path.join(listing.workspace_root, path)) else GONE', 'NOT_ITS'),
     ('NOT_ITS if os.path.lexists(os.path.join(listing.workspace_root, path)) else GONE', 'GONE'),
     ('        _look_at_the_lock(listing.root)\n', ''),
     ('            os.unlink(partial_list)\n        raise', '            pass\n        raise'))
def export_stops_when_a_listed_file_moves(box):
    """A file that was listed and is another one, or none, when it is copied or once it is."""
    box.steady()
    page = box.write("projects/proj-a/notes/moving.md", "first\n")

    def replaced():
        page.unlink()
        os.symlink("plan-a.md", page)
    for what, act, cls, said in (
            ("another owner", lambda: page.write_text(rec(owner_org_id="org-b")), "changed-while-copying",
             f"moving.md {NO_MORE}"),
            ("a link", replaced, "changed-while-copying", AWAY), ("gone", page.unlink, "changed-while-copying", AWAY),
            ("a harness run", lambda: (box.root / "_config/.migration-harness.lock").write_text(""), "harness-running", ""),
            ("unreadable", lambda: page.chmod(0), "file-unreadable", "moving.md cannot be opened")):
        page.unlink(missing_ok=True)
        page.write_text("first\n")
        code, _out, err = bundled(box, act=act)
        same((code, err.split(":")[0], os.listdir(box.out)), (1, f"EXPORT-STOP class={cls}", []), what)
        expect(said in err and "changed twice" not in err, f"{what}: {err}")
        (box.root / "_config/.migration-harness.lock").unlink(missing_ok=True)
    page.chmod(0o600)
    page.write_text("first\n")
    again, calls = box.mod.organization_listing, []

    for times, act, said in ((1, lambda: page.write_text("another text\n"), "moving.md changed twice"), (1, page.unlink, AWAY),
                             (0, page.unlink, AWAY)):
        def listing_again(*a, **kw):
            if calls:                                    # the tool lists once more after the copy
                act()
            calls.append(1)
            return again(*a, **kw)
        page.write_text("first\n")
        calls.clear()
        with patched(box.mod, "organization_listing", listing_again):
            code, _out, err = bundled(box, appender(page, times))
        same((len(calls), code, err.split(":")[0], os.listdir(box.out)),
             (2, 1, "EXPORT-STOP class=changed-while-copying", []), "a change after the copy, before it is listed again")
        expect(said in err, f"a change after the copy: {err}")
    page.write_text("first\n")
    same(bundled(box)[0], 0, "no change at all")


@arm(('    listing = _as_copied(listing, late)\n', '    if late:\n        listing = _as_copied(listing, late)\n'),
     ('for path in (*late, *(row.path for row in listing.files if row.path not in late)):', 'for path in late:'),
     ('for path in (*late, *(row.path for row in listing.files if row.path not in late)):', 'for path in [row.path for row in listing.files]:'),
     ('        if row.path not in parts:\n', '        if False:\n'),
     (' it has changed, or a record that says whose "\n           "it is has. Preview', ' it has changed. "\n           "Preview'),
     ('config_root=listing.config_root, memory_root', 'memory_root'))
def export_stops_when_an_owner_changes(box):
    """Whose a file is may change while it is copied, also when the file itself does not."""
    box.steady()
    box.write("projects/proj-a/notes/moving.md", "first\n")
    project, theirs, ours = box.root / "proj-a/PROJECT.md", box.root / "_config/org-b.md", box.root / "_config/org-a.md"
    config, people = box.config / "operator.toml", box.write("pmo-instance/people-roster.yaml", f"people:\n{BEE}{ZED}")
    box.write("projects/proj-a/01-first.md")             # listed before the project's own record
    config.write_text(trackers(("one", "org-a")))
    was = {path: path.read_text() for path in (project, theirs, ours, config, people)}
    for what, act, cls, said in (
            ("a project of another owner", lambda: project.write_text(was[project].replace("port-a", "port-b")), "changed-while-copying",
             f"proj-a/PROJECT.md {NO_MORE}"),
            ("a folder another record owns", lambda: theirs.write_text(org("org-b", owned=("projects/org-b-home", "projects/proj-a/notes"))),
             "changed-while-copying", f"proj-a/notes/moving.md {NO_MORE}"),
            ("a folder its own record gives up", lambda: ours.write_text(org("org-a")), "changed-while-copying",
             f"org-a-home/_config/HANDOFF.md {NO_MORE}"),
            ("a person of another owner", lambda: people.write_text(was[people].replace("org-a", "org-b")), "changed-while-copying",
             f"roster:zed {NO_MORE}"),
            ("a tracker of another owner", lambda: config.write_text(trackers(("one", "org-b"))), "changed-while-copying",
             f"config:operator.toml#one {NO_MORE}"),
            ("records that cannot be read", lambda: box.write("projects/_config/org-b2.md", org("org-b")), "records-unreadable", "")):
        code, _out, err = bundled(box, act=act)
        for path, text in was.items():
            path.write_text(text)
        (box.root / "_config/org-b2.md").unlink(missing_ok=True)
        same((code, err.split(":")[0], os.listdir(box.out)), (1, f"EXPORT-STOP class={cls}", []), what)
        expect(said in err and "changed twice" not in err, f"{what}: {err}")
    same(bundled(box)[0], 0, "no change at all")


@arm(('        partial.mkdir()\n', '        partial.mkdir()\n        (partial / SUMS).write_text("")\n'),
     ('    unfinished = len(_unfinished(target))\n', '    unfinished = 0\n'),
     ('    unfinished = len(_unfinished(target))\n', '    unfinished = len([shutil.rmtree(os.path.join(os.path.dirname(target), n)) for n in _unfinished(target)])\n'))
def export_interrupted_run_is_no_bundle(box):
    box.steady()
    code, _out, _err = box.child("--bundle", box.out / "bundle", killed_in="_json")
    same(code, -9, "the killed run")
    left = os.listdir(box.out)
    partial = [n for n in left if re.fullmatch(r"\.bundle\.partial-[0-9a-f]{6}", n)]
    same((len(partial), len(left)), (1, 2), f"what a killed run leaves: {left}")
    expect((box.out / partial[0] / "files/projects/proj-a/PROJECT.md").exists(), "it was killed before it copied")
    code, line = box.verify(box.out / partial[0])
    same((code, line.split(":")[0]), (1, "EXPORT-STOP class=not-a-bundle"), "a check of what it leaves")
    code, out, err = box.run("--bundle", box.out / "bundle")
    same((code, err, out.split(":")[0]), (0, "", "NOTE    unfinished-folders=1"), "the next run")
    same(sorted(os.listdir(box.out)), sorted(left + ["bundle", "bundle.list.tsv"]), "it removes nothing")


# --------------------------------------------------------------------------- #
# The documents.
# --------------------------------------------------------------------------- #

@arm(('RULES = ("allowed", "approval-needed", "not-allowed")', 'RULES = ("allowed", "not-allowed")'))
def export_rule_values_match_the_schema(box):
    row, = [line for line in SCHEMA.read_text(encoding="utf-8").splitlines() if line.startswith("| `policy` | object |")]
    stated = re.findall(r"`export_rule` is one of ((?:`[a-z-]+`(?:, )?)+); absent means allowed\.", row)
    same([re.findall(r"`([a-z-]+)`", s) for s in stated], [list(box.mod.RULES)], "the values the schema states")
    same(re.findall(r"counts the rules of the records this one replaced: a `([a-z-]+)` in any of them stops the export\.", row),
         [box.mod.RULES[-1]], "the rule the schema says no later record lifts")
    same([value for value in table(guide(), "`export_rule`") if value.startswith("`")],
         [f"`{value}`" for value in box.mod.RULES], "the values the guide states")


def guide() -> str:
    """The guide's section on the export."""
    text = GUIDE.read_text(encoding="utf-8").split("\n### Export an organization\n")
    same(len(text), 2, "sections of the guide on the export")
    return re.split(r"\n#{2,3} ", text[1])[0]


def table(text, head) -> dict:
    """{first cell: the other cells} of the one table whose first head cell is `head`."""
    found = re.findall(rf"^ *\| {re.escape(head)} \|.*\n *\|[-|]+\|\n((?: *\|.*\n)+)", text, re.M)
    same(len(found), 1, f"tables headed {head}")
    rows = [[cell.strip() for cell in line.strip().strip("|").split(" | ")] for line in found[0].splitlines()]
    return {row[0]: row[1:] for row in rows}


ALWAYS_WAITING = ("CLAUDE.md", "_config/SESSION_STATE.md", "_config/CORRECTIONS.md", "_config/SWAP_HANDOFF.md",
                  "_pmo/README.md")


@arm(('OPEN_REASONS = WAITING + CONDITIONS', 'OPEN_REASONS = WAITING'),
     ('or rule in RULE_STOPS and args.approval is None:', 'or False:'),
     ('if listing.open and args.accept is None:', 'if False:'),
     ('args.accept != listing_digest(listing):', 'False:'),
     ('match = h._LEFTOVER_RE.fullmatch(name)', 'match = None'),
     ('[r.name for r in listing.parts]', '[]'),
     ('[r.reason for r in listing.left_out]', '[]'))
def export_follows_the_runbook(box):
    """The guide's own commands, in its order, on a workspace with something to settle."""
    text = guide()
    reasons_named = [r for cell in table(text, "Reason") for r in re.findall(r"`([a-z-]+)`", cell)]
    same(sorted(reasons_named), sorted(box.mod.OPEN_REASONS), "the reasons the guide explains")
    same(re.findall(r"`([a-z0-9-]+)`", " ".join(table(text, "`detail`"))),
         ["link-to-nothing", "is-a-link", "not-named", "missing", "not-32-bytes"], "the words in detail that the guide explains")
    places = {"<projects folder>": box.root, "<workspace folder>": box.ws, "<config folder>": box.config,
              "<memory folder>": box.memory, "<list file>": box.out / "list one.tsv", "<new folder>": box.out / "handed over"}
    commands = {}
    for block in re.findall(r"```bash\n(.*?)```", text, re.S):
        argv = shlex.split(re.sub(r"<[a-z ]+>", lambda m: shlex.quote(str(places.get(m[0], m[0]))), block))
        same(argv[:2], ["python3", "core/deploy/tools/export-organization.py"], "a command of the guide")
        name = next((a for a in argv if a in ("--list-to", "--bundle", "--verify")), "preview")
        commands[name] = argv[2:]
    same(list(commands), ["preview", "--list-to", "--bundle", "--verify"], "the guide's commands")

    def run(name, *more, agent=False, **values):
        args = [values.get(a.strip("<>"), a) for a in commands[name]] + list(more)
        expect(not [a for a in args if a.startswith("<")], f"a place with no value in {args}")
        return box.run(args=args, terminal=not agent, agent=agent)

    # What is there: the workspace's own files, work that moved to the other organization with the
    # copies the move left, a project nobody can place, and a loose file.
    for rel in ALWAYS_WAITING:
        box.write(f"projects/{rel}")
        expect(f"`{rel.rpartition('/')[2]}`" in "".join(table(text, "Reason")["`unclassified`"]) or
               f"`{rel}`" in "".join(table(text, "Reason")["`unclassified`"]), f"the guide does not name {rel}")
    box.project("moved", portfolio_id="port-a")
    box.write("projects/moved/notes.md", "moved words\n")
    harnessed(box, "--move-record", "org-b", "moved/PROJECT.md", "--portfolio", "port-b")
    box.project("unsaid")
    box.write("projects/loose.md")
    with_shared_files(box)                               # the PART rows, and a LEFT row
    box.write("projects/proj-a/local.pem", "planted\n")

    # 1. The rule, written as the guide writes it.
    snippet, = re.findall(r"```yaml\n(.*?)```", text, re.S)
    snippet = "\n".join(line[3:] for line in snippet.splitlines()).strip("\n")
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home",), extra=snippet))
    # 3. The preview, in an agent's session too.
    code, out, err = run("preview", agent=True)
    same((code, err), (1, ""), "the preview")
    words = [f"`{line.split()[0]}`" for line in out.splitlines()]
    same([w for w in dict.fromkeys(words) if w not in ("`EXPORT`", "`RULE`", "`NEXT`")], list(table(text, "Line")),
         "the lines the guide explains")
    expect("rule=approval-needed" in out, "the rule was not read")

    # 4. The list, what waits, and each thing settled.
    same(run("--list-to")[0], 0, "--list-to")
    def waits(path):
        rows = [line.split("\t") for line in Path(path).read_text(encoding="utf-8").splitlines()]
        return sorted((r[2], r[3]) for r in rows if len(r) == 6 and r[1] == "open"), rows[-1][1]
    first, stale = waits(places["<list file>"])
    always = sorted(("unclassified", f"projects/{rel}") for rel in ALWAYS_WAITING)
    same(first, sorted(always + [("unassigned", "projects/unsaid/PROJECT.md"), ("unclassified", "projects/loose.md")]),
         "what waits at first")
    box.project("unsaid", portfolio_id="port-a")
    os.rename(box.root / "loose.md", box.root / "org-a-home/loose.md")
    same(run("--list-to")[0], 2, "a second list under the same name")
    commands["--list-to"][-1] = str(box.out / "list two.tsv")
    same(run("--list-to")[0], 0, "a new list")
    second, digest = waits(box.out / "list two.tsv")
    same(second, always, "what waits in the end")

    # 5. The bundle: the approval, a digest that is out of date, and the one that is not.
    approval = ("--approval", "Example Client, 2026-06-30")
    for more, given, cls in (((), digest, "rule-approval"), (approval, stale, "open-items")):
        code, _out, err = run("--bundle", *more, digest=given)
        same((code, re.findall(r"class=([a-z-]+)", err)), (1, [cls]), "a bundle that may not be written")
    none = commands["--bundle"][:-2]
    same(commands["--bundle"][-2:], ["--accept", "<digest>"], "the end of the guide's bundle command")
    code, _out, err = box.run(args=none + list(approval))
    same((code, re.findall(r"class=([a-z-]+)", err)), (1, ["open-items"]), "a bundle with nothing accepted")
    code, out, err = run("--bundle", *approval, digest=digest)
    same((code, err), (0, ""), "the bundle")
    folder, beside = places["<new folder>"], box.out / "handed over.list.tsv"
    expect(beside.is_file(), "the list is not beside the bundle")
    got = set(files_in(folder))
    for name in ("files/projects/unsaid/PROJECT.md", "files/projects/org-a-home/loose.md",
                 "files/projects/_config/org-a.md"):
        expect(name in got, f"the bundle lacks {name}")
    same([n for n in got if "moved" in n or "pre-migration" in n or any(n.endswith(f"projects/{r}") for r in ALWAYS_WAITING)],
         [], "in the bundle and not this organization's")
    theirs = box.list("org-b")                           # the copies go where the project went
    same({(r.reason, r.owner) for r in theirs.leftovers if "/moved/" in r.path}, {("harness-copy", "org-b")},
         "the copies the move left")
    same([n for n in paths_of(theirs, "files") if "/moved/" in n],
         ["projects/moved/PROJECT.md", "projects/moved/notes.md"], "the work that moved, in org-b's listing")
    # 6. The check, with the seal.
    seal, = re.findall(r"^SEAL    ([0-9a-f]{64})$", out, re.M)
    code, out, err = run("--verify", agent=True, seal=seal)
    same((code, err), (0, ""), "--verify")
    expect("seal=ok" in out, out)
    same(run("--verify", agent=True, seal="0" * 64)[0], 1, "--verify with another seal")
    same(({n for n in got if n.startswith("parts/")}, [n for n in got if n.endswith("local.pem")]),
         ({"parts/people-roster.yaml", "parts/trackers.toml"}, []), "the shared parts, and what stays behind")
    # What the guide says the check does not find, and the count that shows a part of it.
    (folder / "files/added").mkdir()
    (folder / "README.txt").chmod(0o644)
    os.utime(folder / "README.txt", (0, 0))
    for n, name in enumerate(("._added", "files/.DS_Store"), 1):
        (folder / name).write_text("planted")
        code, out, err = run("--verify", agent=True, seal=seal)
        same((code, err, out.split()[-1]), (0, "", f"system-files={n}"), f"the check with {name} added")


@arm(('while _folded(stored) in used:', 'if _folded(stored) in used:'),
     ('if NOT_ALLOWED.search(text):', 'if False:'),
     ('or name in found or any(', 'or any('),
     ('if args.seal is not None:', 'if False:'),
     ('return [f"{holder}.{name}" for holder, name in sorted(found) if', 'return ["x" for holder, name in sorted(found) if not'))
def export_self_test_can_fail(box):
    code, out, err = box.run(args=["--self-test"], agent=True, terminal=False)
    expect(code == 0 and re.fullmatch(r"self-test: (\d+) of \1 passed\n", out) and not err, f"{out}{err}")


# --------------------------------------------------------------------------- #
# Runner.
# --------------------------------------------------------------------------- #

def attempt(fn, module):
    """None when the arm passed, the Failed it raised, or another exception."""
    with tempfile.TemporaryDirectory(prefix="export-org-") as tmp:
        try:
            box = Box(tmp, module)
            fn(box)
            box.still_steady()
        except Failed as exc:
            return exc
        except (module.ListingError, module.Ended) as exc:      # a wrong answer of the tool, no crash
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


def main(argv) -> int:
    options, wanted = [a for a in argv if a.startswith("--")], [a for a in argv if not a.startswith("--")]
    if set(wanted) - set(ARMS) or set(options) - {"--times", "--reds"}:
        print("usage: test_export_organization.py [arm ...] [--times] [--reds]", file=sys.stderr)
        return 2
    if "--reds" in options:
        TOLD.append(True)
    SHIPPED.append(tool())
    for load in (SHIPPED[0].resolver, SHIPPED[0].harness, SHIPPED[0].protection):
        load()                                           # once, before the arms' processes start
    wanted, failed = [ident for ident in ARMS if not wanted or ident in wanted], 0
    # The arms share nothing, so each has a process of its own, one for each processor at a time.
    with multiprocessing.get_context("fork").Pool(min(len(wanted), os.cpu_count() or 1), maxtasksperchild=1) as pool:
        for ident, (wrong, faults, took) in zip(wanted, pool.imap(judge, wanted, chunksize=1)):
            took = f"  ({took:.1f} s)" if "--times" in options else ""
            failed += bool(wrong)
            print(f"FAIL {ident}{took}: " + " | ".join(wrong) if wrong else
                  f"PASS {ident}{took}  [{faults} faults caught]", flush=True)
    print(f"Total: {len(wanted)}  PASS: {len(wanted) - failed}  FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
