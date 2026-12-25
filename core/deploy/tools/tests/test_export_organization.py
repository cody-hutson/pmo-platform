#!/usr/bin/env python3
"""test_export_organization.py: the organization export tool, on throwaway workspaces.

Every arm builds its own workspace in a temporary folder, with its own home folder and config
folders, two synthetic organizations (`org-a`, `org-b`) and every project keyed to a portfolio.
No arm reaches a real projects folder, home folder, roster or config, and no arm runs a rollback.

An arm names the faults it has to catch. After it passed on the shipped tool it runs again on a
copy of the tool's source held in memory, with one fault planted at a time, and each of those
runs has to give a wrong answer. A fault whose text is no longer in the tool, or one that makes
the arm crash instead of fail, is a failure of its own. The shipped file is never written.

    python3 core/deploy/tools/tests/test_export_organization.py [arm ...] [--times] [--reds]

`--reds` prints what each planted fault made the arm say.
"""
import contextlib
import importlib.util
import io
import json
import multiprocessing
import os
import pty
import re
import select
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

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
EXPORT = HERE.parent / "export-organization.py"
CREDENTIAL_HOOK = HERE.parents[2] / "hooks" / "block-credential-reads.sh"
RUN = "20260101T000000Z-0a1b2c"
AGENT_MARKER = "CLAUDECODE"

ARMS = []


def arm(ident, *faults):
    """Register an arm and the faults it catches, each `(text in the tool, what replaces it)`."""
    def keep(fn):
        ARMS.append((ident, fn, faults))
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


# A run in a process of its own, with the same fault planted.
CHILD = """import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("suite", sys.argv[1])
suite = importlib.util.module_from_spec(spec)
sys.modules["suite"] = suite
spec.loader.exec_module(suite)
sys.exit(suite.tool(json.loads(sys.argv[2])).main(sys.argv[3:]))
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


class Box:
    """Two active organizations, each with a home, a portfolio and a project of its own."""

    def __init__(self, tmp, module, orgs=("org-a", "org-b")):
        self.tmp, self.mod = Path(os.path.realpath(tmp)), module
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
            yield mine
        finally:
            os.environ.clear()
            os.environ.update(keep)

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

    def child(self, *more, terminal=True, agent=False) -> tuple:
        """The command in a process of its own, at a real pseudo-terminal or at pipes."""
        argv = [sys.executable, "-c", CHILD, str(Path(__file__).resolve()), json.dumps(self.mod.PLANTED), *self.args(*more)]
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

@arm("export_names_git_and_secret_looking_files",
     ('if name.casefold() == ".git":\n            reason = "git-data"', 'if False:\n            reason = ""'),
     ('return "left_out", "secret-looking", OWN', 'pass'),
     ('"*.keystore")', '"*.keystor")'),
     ('"*/.env.*", ', ''),
     ('whole = "/" + path.casefold()', 'whole = "/" + path'))
def git_and_secret_names(box):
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


@arm("export_never_opens_a_special_file",
     ('elif not stat.S_ISREG(info.st_mode):\n            reason = "special-file"', 'elif False:\n            reason = ""'),
     ('elif stat.S_ISLNK(info.st_mode):\n            reason = "symbolic-link"', 'elif False:\n            reason = ""'))
def special_files(box):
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

@arm("export_places_every_entry_once",
     ('names = sorted(os.listdir(handle), key=_bytes)', 'names = sorted(n for n in os.listdir(handle) if n != "ignored.txt")'),
     ('self.wait("changed-while-listing" if gone else "folder-unreadable", rel)', 'pass'),
     ('self.empty.append(rel)', 'pass'),
     ('if identity in self.seen:', 'if False:'))
def every_entry_once(box):
    everything(box)
    box.write("projects/_config/org-a.md", org("org-a", owned=("projects/org-a-home", "work-a", "work-a/repo")))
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
                    shut = [n for n in folders if n == "locked"]
                    want += [os.path.relpath(os.path.join(here, n), box.ws) for n in names + git + links + shut]
            got = [p for g in ("files", "left_out", "leftovers", "elsewhere") for p in paths_of(listing, g)
                   if p and ":" not in p]
            same(sorted(got), sorted(want), f"the entries of {oid}'s listing")
            numbers = [r.number for g in ("left_out", "leftovers", "elsewhere") for r in getattr(listing, g)
                       if r.reason != "platform"]
            same(sorted(numbers), list(range(1, len(numbers) + 1)), "the numbers")
        same(paths_of_empty(box.list()), ["projects/proj-a/empty"], "empty folders")
        same(paths_of_empty(box.list("org-b")), [], "empty folders of the other organization")
    finally:
        locked.chmod(0o700)


def paths_of_empty(listing) -> list:
    return list(listing.empty_folders)


@arm("export_takes_only_this_organization",
     ('if res.organization_id != self.head:\n            return _Verdict("another-organization"', 'if False:\n            return _Verdict("another-organization"'),
     ('return _Verdict("unclassified" if res.rung == "none" else "neutral"), res', 'return OWN, res'),
     ('doubt = self.file_doubt(path, key, res) if self.count > 1 else None', 'doubt = None'),
     ('beside = path + harness().SIDECAR_SUFFIX', 'beside = path + ".none"'),
     ('return self.judge(subject)', 'pass'),
     ('return ("left_out", "derived", OWN) if owner == self.head else (', 'return ("files", "other", OWN) if owner == self.head else ('))
def only_this_organization(box):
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

    # A composed file of an archived portfolio is still that portfolio's.
    box.write("projects/_config/port-b/portfolio-record.md", box.portfolio("b", "archived"))
    same(reasons(box.list("org-b"), "_config/port-b/PORTFOLIO.md"), [("left_out", "derived")], "composed, archived")

    # A file's own key: on a page, in a text file with a block, and in a sidecar.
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


@arm("export_waits_for_an_unclear_project",
     ('doubt = self.project_doubt(path, folder, res) if self.count > 1 else None', 'doubt = None'),
     ('if key:\n            return self.key_doubt(key, res, "project-owner-unclear")', 'if key:\n            return None'),
     ('or res.rung == "owned-paths":\n            return None', 'or False:\n            return None'),
     ('return _Verdict("project-owner-unclear", f"placed={res.organization_id} own-key=none")', 'return None'))
def unclear_project(box):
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


@arm("export_follows_replaced_ids",
     ('self.head = self.heads[organization_id]', 'self.head = organization_id'),
     ('elif owner != self.head:\n                self.elsewhere.append(Elsewhere(None, here,', 'elif row[4] != self.head:\n                self.elsewhere.append(Elsewhere(None, here,'),
     ('if name in self.chain:', 'if name == self.head:'),
     ('owner, rows, unowned = g.roster_owner(entry, heads, orgs, head_of, keys)', 'owner, rows, unowned = entry["hint"] or None, [], False'))
def replaced_ids(box):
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


def trackers(*rows, extra="") -> str:
    text = ""
    for tid, owner in rows:
        text += (f'[trackers.{tid}]  # a planted comment\nid = "{tid}"\nplatform = "jira"\nidentifier = "KEY"\n'
                 f'scope = "private"\n{extra}') + (f'organization = "{owner}"\n' if owner else "") + "\n"
    return text


@arm("export_takes_parts_only",
     ('"".join(_without_comment(line) + "\\n" for line in kept)', '"".join(line + "\\n" for line in kept)'),
     ('if len(line) - len(line.lstrip()) <= dash:\n                break', 'if False:\n                break'),
     ('elif owner != self.head:\n                self.elsewhere.append(Elsewhere(None, token,', 'elif False:\n                self.elsewhere.append(Elsewhere(None, token,'),
     ('elif unowned or rows:', 'elif unowned:'),
     ('except (OSError, h.HarnessStop):\n            return self.wait("config-unreadable", token)', 'except (OSError, h.HarnessStop):\n            return None'))
def parts_only(box):
    box.write("projects/_pmo/people/person-k.md", rec(entity_type="Person", person_id="person-k", owner_org_id="org-a"))
    box.write("pmo-instance/people-roster.yaml", """people:
  # planted comment line
  - person_id: person-a
    preferred_name: { value: "Person A", source: operator }   # planted trailing comment
    roles: { value: ["Lead # one"], source: operator }
    owner_org_hint: org-a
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
other_section: planted text after the entries
""")
    box.put(box.config / "operator.toml", trackers(("one", "org-a"), ("two", "org-b"), ("none", None), ("odd", "org-x"),
                                                   extra='api_note = "planted key"\n'))
    a = box.list()
    text = {row.path: row.text for row in a.parts}
    same(sorted(text), ["config:operator.toml#one", "roster:person-a", "roster:person-z"], "the parts of org-a")
    same(text["roster:person-a"], '  - person_id: person-a\n    preferred_name: { value: "Person A", source: operator }\n'
         '    roles: { value: ["Lead # one"], source: operator }\n    owner_org_hint: org-a\n', "a roster entry")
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


@arm("export_lists_leftover_copies",
     ('if not h._leftover(name):\n            return None', 'if True:\n            return None'),
     ('return "handoff-archive", "shared", OWN', 'return None'),
     ('_group, _kind, verdict = self.judge(original)', 'verdict = OWN'),
     ('if match and match.group(1) == h.CONFIG_FILE]', 'if False]'),
     ('if harness()._LEFTOVER_RE.fullmatch(name):', 'if False:'),
     ('"accepted-findings", self.head))', '"accepted-findings", "shared"))'))
def leftover_copies(box):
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


# --------------------------------------------------------------------------- #
# What waits, and when there is no listing.
# --------------------------------------------------------------------------- #

@arm("export_waits_for_open_items",
     ('elif not real.exists():', 'elif False:'),
     ('elif _through_a_link(written, self.ws) or any(', 'elif any('),
     ('inside(real, p) or inside(p, real) for p in self.places):', 'inside(real, p) for p in self.places):'),
     ('if not inside(real, Path(self.ws)):', 'if False:'),
     ('self.open += [OpenRow("disposal-unfinished"', 'self.open and [OpenRow("disposal-unfinished"'),
     ('if any(not _os_metadata(name) for name in files) or \\', 'if files or \\'),
     ('if now and _same_file(info, now):', 'if now:'))
def open_items(box):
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
        same(reasons(b, "proj-a/shut.md"), [("elsewhere", "file-unreadable")], "the same for org-b")
        same([opened(a), opened(b)], [["file-unreadable", "folder-unreadable"]] * 2, "what waits")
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

    # A disposal that stopped before its end: one row for every organization, and no name.
    gathered = "projects/_config/.disposal/disposed-org-b-" + RUN
    box.write(f"{gathered}/projects/proj-b/planted-name.md")
    for oid in ("org-a", "org-b"):
        listing = box.list(oid)
        same(listing.open, (box.mod.OpenRow("disposal-unfinished", "", f"run={RUN}"),), f"for {oid}")
        expect("planted-name" not in repr(listing), "the listing names a gathered file")
    (box.ws / gathered / "projects/proj-b/planted-name.md").rename(
        box.ws / gathered / "projects/proj-b/.DS_Store")
    same(box.list().open, (), "a gathered folder with nothing but folders and the system's files")
    box.write("projects/_config/.disposal/loose.md")
    same(opened(box.list()), ["unclassified"], "a loose file beside it")


@arm("export_with_one_organization",
     ('self.open.append(OpenRow("ownership-not-checked", "", ""))', 'pass'),
     ('if sweep().may_hold_another(context.root, context.workspace_root, answer):', 'if False:'),
     ('if organization_id not in self.orgs:\n            raise ListingError("unknown-organization")', 'if organization_id not in self.orgs:\n            organization_id = sorted(self.orgs)[0]'))
def one_organization(box):
    for path in ("_config/org-b.md", "_config/port-b", "proj-b", "org-b-home"):
        gone = box.root / path
        shutil.rmtree(gone) if gone.is_dir() else gone.unlink()
    box.write("projects/anything.md")
    listing = box.list()
    same((listing.ownership_checked, opened(listing)), (False, ["ownership-not-checked"]), "the row is always there")
    same(reasons(listing, "anything.md"), [("files", "other")], "everything is taken")
    same(box.refused("org-z").cls, "unknown-organization", "an unknown id")
    same(box.refused("").cls, "unknown-organization", "an empty id")
    # The protection list names a second organization that has no record here.
    needles = box.write("pmo-instance/localized-context-needles.txt",
                        "".join(f"# protection: organization={o} confidence=high\nName {o[-1]}\n" for o in ("org-a", "org-b")))
    same(box.refused().cls, "records-unreadable", "a second organization on the protection list")
    needles.unlink()
    box.write("projects/_config/org-b.md", "---\nentity_type: Organization\norganization_id: org-b\n")
    same(box.refused().cls, "records-unreadable", "a damaged second record")


@arm("export_stops_on_a_half_done_move",
     ('if ended.lines and not _who_asks():', 'if ended.lines:'),
     ('if opened is not None:\n        raise ListingError("half-done-move", opened.lines)', 'if False:\n        pass'),
     ('raise ListingError("journal-unreadable") from exc', 'return'))
def half_done_move(box):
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


# --------------------------------------------------------------------------- #
# Order, digest and names.
# --------------------------------------------------------------------------- #

@arm("export_listing_is_stable",
     ('return tuple(sorted(rows, key=lambda row: _bytes(row.path)))', 'return tuple(rows)'),
     ('if "os-metadata" in (kind, getattr(row, "detail", None)):\n                continue', ''),
     ('    for group in groups:\n        add(group)\n', ''),
     ('f"config:{name}", "config-copy"', 'f"config:{folder}/{name}", "config-copy"'),
     ('.read_bytes())\n    _look_at_the_lock(args.root)', '.read_bytes())'))
def stable(box):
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


@arm("export_stores_clashing_names_apart",
     ('.casefold()\n    return unicodedata', '\n    return unicodedata'),
     ('once = unicodedata.normalize("NFC", name).casefold()\n    return unicodedata.normalize("NFC", once)', 'return name.casefold()'),
     ('if name != here[-1] and _os_metadata(name):\n                name = "_" + name', 'pass'),
     ('in ("Cc", "Cs")', 'in ("Cc",)'),
     ('while _folded(stored) in used:', 'if _folded(stored) in used:'))
def clashing_names(box):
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


@arm("export_honors_the_rule",
     ('if NOT_ALLOWED.search(text):', 'if False:'),
     ('return "none-set" if mapping else "unrecognized"', 'return "none-set"'),
     ('return word if word in RULES else "unrecognized"', 'return word if word in RULES else "none-set"'),
     ('or len(found) != 1 or text.count("export_rule") != 1:', 'or not found:'),
     ('return 1 if listing.open or rule in RULE_STOPS else 0', 'return 1 if listing.open else 0'))
def honors_the_rule(box):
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


@arm("export_refuses_a_target",
     ('parent = Path(os.path.realpath(folder or "."))', 'parent = Path(folder or ".")'),
     ('for end in ("", *beside)):', 'for end in ("",)):'),
     ('if not parent.is_dir():', 'if False:'),
     ('protection().inside_git_work_tree(parent) or any(', 'any('),
     ('if inside(parent, context.workspace_root):', 'if False:'),
     ('if any(inside(parent, owned) for owned, _head in context.owned_paths):', 'if False:'),
     ('for found in resolver()._leak_risk_paths(context.workspace_root).values() for p in found]', 'for p in ()]'),
     ('private += [Path(p) for p in (config_root, memory_root) if p is not None]', 'pass'),
     ('for above in (parent, *parent.parents) for mark', 'for above in (parent,) for mark'),
     ('    _check_target(args, args.list_to)\n', ''))
def refuses_a_target(box):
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


@arm("export_writes_the_list",
     ('elif r.reason in ("another-organization", "private-list"):', 'elif r.reason in ("private-list",):'),
     ('os.O_NOFOLLOW, 0o600)', 'os.O_NOFOLLOW, 0o644)'),
     ('("digest", listing_digest(listing))', '("digest", listing_digest(listing, ("files",)))'),
     ('    except BaseException:\n        os.unlink(path)\n        raise', '    except BaseException:\n        raise'),
     ('"\\\\n" if c == "\\n" else', '"\\n" if c == "\\n" else'),
     ('secrets.token_hex(32)', '"0" * 64'),
     ('group = "open" if (r.reason, r.path) in waits else "elsewhere"', 'group = "elsewhere"'))
def writes_the_list(box):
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


@arm("export_prints_no_names_in_a_session",
     ('    if who:\n        raise _refused(who, NOT_THE_OPERATOR[who])', '    if False:\n        pass'),
     ('    elif _who_asks():\n', '    elif False:\n'),
     ('[f"OPEN    reason={reason} count={waits[reason]}" for reason in sorted(waits)]',
      '[f"OPEN    reason={r.reason} path={r.path}" for r in listing.open]'),
     ('kept = message if re.match(', 'kept = message if True or re.match('),
     ('ended = _stopped("internal", "")', 'raise'))
def no_names_in_a_session(box):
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
    for more in (("--planted-option", "x"), ("--list-to",), ("planted-word",), ("--accept=planted",)):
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
        code, out, err = box.child("--list-to", target, **kw)
        same((code, out, err.split(":")[0]), (2, "", f"EXPORT-REFUSED class={cls}"), f"--list-to with {kw}")
        expect(not target.exists(), "a refused run wrote a list")
    code, out, err = box.child("--list-to", target)
    same((code, err, target.exists()), (0, "", True), "--list-to at the operator's terminal")
    clean(out, "what --list-to prints")


# --------------------------------------------------------------------------- #
# Runner.
# --------------------------------------------------------------------------- #

def attempt(fn, module):
    """None when the arm passed, the Failed it raised, or another exception."""
    with tempfile.TemporaryDirectory(prefix="export-org-") as tmp:
        try:
            fn(Box(tmp, module))
        except Failed as exc:
            return exc
        except module.ListingError as exc:               # a wrong answer of the tool, not a crash
            return Failed(f"ListingError {exc.cls}")
        except Exception as exc:                         # noqa: BLE001  reported by its type
            return exc
    return None


def judge(ident) -> tuple:
    """(what is wrong with the arm, how many faults it caught, the seconds it took)."""
    (fn, faults), = [(fn, faults) for name, fn, faults in ARMS if name == ident]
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
    known = [ident for ident, _f, _b in ARMS]
    if set(wanted) - set(known) or set(options) - {"--times", "--reds"}:
        print("usage: test_export_organization.py [arm ...] [--times] [--reds]", file=sys.stderr)
        return 2
    if "--reds" in options:
        TOLD.append(True)
    SHIPPED.append(tool())
    for load in (SHIPPED[0].resolver, SHIPPED[0].harness, SHIPPED[0].protection):
        load()                                           # once, before the arms' processes start
    wanted, failed = [ident for ident in known if not wanted or ident in wanted], 0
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
