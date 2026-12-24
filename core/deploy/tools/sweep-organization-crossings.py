#!/usr/bin/env python3
"""sweep-organization-crossings.py: the at-rest organization sweep.

It reads files that are already on disk and answers one question for each: does it, or its name,
hold a protection entry of an organization that does not own the place the file sits in? The write
guard answers that when an agent writes; this tool finds what the guard never saw, such as a
shell write or an old file. It is class 3 work (core/standards/agent-handoff-framework.md § 12):
a dispatcher, one process per active organization, and one protection process.

It carries no rule of its own about ownership or matching. resolve-run-organization.py says which
organizations are active, resolve-path-organization.py places each file, and org-scan.py reads the
protection list, picks the entries a place is checked for and matches them. All three are loaded
by path from this file's folder. generate-protection-needles.py, one folder up, is asked one thing
more: whether an organization with nothing on the list has an entry in its record.

WHAT IT READS. The projects root and every folder an Organization record owns, in any lifecycle
state, each file once and as text. A file that is not text (a NUL byte near its start, a PDF, or
more than 8 MiB) is opened, counted in DENOM `not-text` and not searched. The names are read as
well, by org-scan.py's rule for names: each file's, a `not-text` one's included, and each folder's
above it, down from the outermost of those roots that holds it. The dispatcher places every
file and reads no content. Each active organization's process gets that organization's files and
no others. The protection process gets the files placed at no active organization (closed,
neutral, or not placeable), serves no organization and asks the run resolver nothing. A copy the
migration harness made before it wrote a file, `.<name>.pre-migration-<run-id>`, is placed where
that file is, when the file stands beside it and is placed itself: the key a run writes is in the
file and not in the copy. The copy is searched like any other file. A folder that holds another
organization's own repository is read through `git ls-files`: tracked files and untracked ones git
does not ignore.

WHAT IS A FINDING.
  crossing          in an active or closed organization's file: another organization's entry, high
                    or fuzzy, one finding for each value and the line or lines it stands on
  neutral-exposure  in a neutral record: one finding for each organization whose high entry it
                    carries
  mixed             in a file nothing places, or one that cannot be placed: one finding when high
                    entries of two or more organizations stand in it
A name is judged as a line of the same partition is, on its own: one finding for each entry it
carries, or for each organization, or for the two or more organizations together. A folder is
judged once in a partition, however many files it holds, and as a record when one of them is one.
A FINDING row does not say whether a line or a name carries the entry: --show does.
Everything else those last two kinds of file hold is counted (`fuzzy=`, `single=`), not reported.
A file that cannot be placed is also a CONFIG row: the records need a key.
One organization's own entries are worked out as a set difference, the every-organization set less
the set checked for that organization. Known edge: when one organization's value is part of
another's, or stands in it as whole words, both organizations are taken to own both values.

OUTPUT. Tab-separated rows of a closed set of classes (GRAMMAR below). No row, notice or journal
line holds a path, a matched value or an organization id: a partition is `p-` and a finding is
`f-`, each a keyed digest whose key never leaves the baseline's home. --show is the one act that
prints a path and a line.
  SCOPE      state, organizations, partitions, and whether a baseline home was found
  DENOM      walked = active + closed + neutral + unplaceable + leak-risk + symlink + vanished,
             plus any walked file a deadline or placement-error row counts. `vanished` is the
             dispatcher's; a file gone between the hand-off and the scan is in its partition's
             `files` and in no other count. `baseline-stale` is 0 on a run that is not EVALUATED
  CONTROL    each process first matches a planted line and leaves a clean one alone, in memory
  PARTITION  one per active organization, per closed one with a file, and for neutral and
             unplaceable files. An active organization with no file reads NOT-EVALUATED, not clean.
             So does a partition with no entry to look for, `empty-scan-set`, with one exception:
             `no-entries`, EVALUATED, for the one organization that has entries, when every other
             one is the operator's own (`relationship: self`) and has none
  FINDING    one per finding the baseline does not hold
  CONFIG     files that cannot be placed, by the resolver's class, reason and rung
  ACCESS     admitted reveals and acceptances, and baseline lines with no journal line
  RESIDUAL   what a run leaves unread by design. NOT-EVALUATED: what it could not read or finish.
             Only what is not there counts as gone. Any other failure to look at, list, open or
             read something is on one of these rows. `file-unreadable` also counts an entry whose
             kind could not be read, and `deadline` each folder, or repository, whose listing the
             time ran out for: neither is in `walked`. `list-malformed` beside partitions says
             that a header line of the list fails the grammar, so entries are missing from the
             search; the well-formed blocks were searched

EXIT. 0 every file it reads as text was read, and nothing new was found · 1 new findings ·
2 usage, configuration, a refusal or an internal error, the class on stderr · 3 a shipped
dependency is missing, or the baseline's home cannot be read, or on --show and --accept is
missing · 4 not evaluated · 5 inert: fewer than two organizations, no file that may be another
one's record, and no other one named by a header of the list or by an id on a page in a record's
place. Any other code is an error.

THE BASELINE. One file of keyed digests per partition, in the install-state home that
lib-instance-path.sh names. Only --accept writes one. A digest covers the owning organization, the
path, the value and the text it stands on, so moving the line inside its file changes nothing and
editing it raises the finding again. A name's digest covers the path down to that name and the
entry, or the organizations where a finding is about those, in a domain of its own; a rename ends
the finding. The path is taken without the `Archive` folder directly under
the projects root: closing a project raises none of its accepted findings again. A new
Organization record that supersedes the owner does raise them, because the owner has changed.

--show AND --accept ARE THE OPERATOR'S ACTS. The write guard's BLOCK-ORG-WRITE-012 refuses the
command in an agent session. This tool refuses too, inside the functions themselves: when the
agent-session marker is set, and when stdin or stdout is not a terminal. Each admitted act is
written to `access.log` in the home before anything is shown or accepted.

RESIDUALS, each with what to watch.
  1. The operator configuration and the memory store lie outside the workspace root and are not
     read. Every report names them on a RESIDUAL row; read it at the review cadence.
  2. Entries counted, not reported: a fuzzy entry outside an organization's own files, and one
     organization's entries in a file nothing places, the program-wide corrections file among
     them, or in a name there. Watch the neutral and unplaceable partitions' `fuzzy=` and `single=`.
  3. What the walk leaves unread: a symlink's target, a git-ignored file in an organization's own
     repository, the platform's working trees and its state folders, a root outside the
     workspace, and the inside of a file that is not text. Each has its own count on a RESIDUAL,
     DENOM or NOT-EVALUATED row.
  4. An agent path neither reveal gate sees: a spelling the hook cannot read together with removal
     of the agent-session marker, or the terminal-panel tool under a new name. Read the process
     names on each `access.log` line, and the ACCESS row.
  5. A digest added to a baseline by hand. ACCESS `unjournaled=` counts it, and the deploy check
     warns. It does not catch an addition that also forges a journal line.

  sweep-organization-crossings.py --root <projects-root> --workspace-root <ws>
                                  [--budget-seconds <n>] [--baseline-dir <dir>]
                                  [--show <f-id> | --accept <f-id>... | --accept-current]
  sweep-organization-crossings.py --self-test
Stdlib only; Python 3.9 floor.
"""
from __future__ import annotations

import argparse
import errno
import hashlib
import hmac
import importlib.util
import json
import os
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import time
from collections import Counter, namedtuple
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
INSTANCE_LIB = TOOLS.parent / "lib-instance-path.sh"
MEMBERSHIP_LIB = TOOLS.parent.parent / "hooks" / "lib" / "platform-membership.sh"

EXIT_CLEAN, EXIT_FINDINGS, EXIT_USAGE, EXIT_DEPENDENCY = 0, 1, 2, 3
EXIT_NOT_EVALUATED, EXIT_INERT = 4, 5
DEFAULT_BUDGET = 180
SPOKE_GRACE = 60                     # seconds past its budget before a silent spoke is stopped
NOT_TEXT_PROBE, NOT_TEXT_MAX = 8192, 8 * 1024 * 1024
# A PDF need not hold a NUL byte near its start, and may have blanks or a byte-order mark there.
PDF_HEAD = re.compile(rb"(?:\s|\xef\xbb\xbf)*%PDF-")
NAMES_AT_ONCE = 1000                 # names matched between two looks at the deadline
ARCHIVE = "Archive"
# A copy as migration-harness.py names one (its COPY_INFIX and run id): the name of its original.
COPY = re.compile(r"\.(.+)\.pre-migration-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}", re.DOTALL)
OWN = "self"                         # the relationship of the operator's own organization
AGENT_MARKER = "CLAUDECODE"

# agent-handoff-framework.md § 12's dispatcher table. The suite parses that table and holds this
# map equal to it. For this task `unchanged` is a run with nothing to compare: INERT.
DISPATCH = {
    (10, None): "unchanged",
    (0, "inert"): "unchanged",
    (0, "only-active"): "serve-one",
    (30, None): "fan-out",
    (11, None): "stop", (12, None): "stop", (13, None): "stop", (14, None): "stop",
    (15, None): "stop", (31, None): "stop", (32, None): "stop", (33, None): "stop",
    (2, None): "stop", (3, None): "stop",
    ("cannot-run", None): "count",
}


class SweepError(Exception):
    """A run that cannot go on: a class token for stderr, and the exit code."""

    def __init__(self, token, code):
        super().__init__(token)
        self.token, self.code = token, code


class NotEvaluated(Exception):
    """A run-level reason nothing was scanned: the NOT-EVALUATED row's reason token."""


class Refused(Exception):
    """--show or --accept outside the operator's own terminal. args[0] is the class token."""


def _unless_gone(act, path):
    """`act(path)`, or None when nothing is there. Any other failure is the caller's to count: it
    says that something is there and was not read."""
    try:
        return act(path)
    except OSError as exc:
        if exc.errno in (errno.ENOENT, errno.ENOTDIR):
            return None
        raise


# --------------------------------------------------------------------------- #
# The modules this tool composes, each loaded once by path.
# --------------------------------------------------------------------------- #

_LOADED = {}


def _load(filename):
    if filename not in _LOADED:
        name = "_sweep_" + Path(filename).stem.replace("-", "_")
        try:
            spec = importlib.util.spec_from_file_location(name, TOOLS / filename)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(name, None)
            raise SweepError("dependency", EXIT_DEPENDENCY)
        _LOADED[filename] = module
    return _LOADED[filename]


def paths():
    return _load("resolve-path-organization.py")


def runs():
    return _load("resolve-run-organization.py")


def core():
    return _load("org-scan.py")


# --------------------------------------------------------------------------- #
# Rows. Every row this tool prints, and every row a spoke hands back, passes GRAMMAR.
# --------------------------------------------------------------------------- #

_N, _P, _F, _TOKEN = r"\d+", r"p-[0-9a-f]{12}", r"f-[0-9a-f]{16}", r"[a-z][a-z+-]*"
_COUNTED = ("owned-path-outside-workspace|git-tree-unreadable|folder-unreadable|file-unreadable|"
            "deadline|placement-error")
_STOPS = ("owned-paths|organization-records|list-absent|list-untagged|list-malformed|"
          "list-unreadable|conservation|control")
GRAMMAR = {
    "SCOPE": rf"state=(EVALUATED|NOT-EVALUATED|INERT)\torganizations={_N}\tpartitions={_N}"
             r"\tbaseline=(present|absent)",
    "DENOM": "\t".join(rf"{f}={_N}" for f in (
        "walked", "active", "closed", "neutral", "unplaceable", "leak-risk", "symlink", "vanished",
        "scanned", "not-text", "new", "baselined", "baseline-stale")),
    "CONTROL": r"(PASS|FAIL)\t(-|sensitivity|specificity|wrapped)",
    "PARTITION": rf"{_P}\tkind=(active|closed|neutral|unplaceable)\tstate=(EVALUATED\treason="
                 r"(-|no-entries)|NOT-EVALUATED\treason=(zero-files|empty-scan-set|spoke-stopped))"
                 rf"\tfiles={_N}\tnew={_N}\tbaselined={_N}\tset-high={_N}\tset-fuzzy={_N}"
                 rf"(\tfuzzy={_N}\tsingle={_N})?",
    "FINDING": rf"{_P}\t{_F}\tkind=(crossing|neutral-exposure|mixed)\tconfidence=(high|fuzzy)",
    "CONFIG": rf"unplaceable\tclass=(unassigned|unreadable)\treason=(-|{_TOKEN})\trung={_TOKEN}"
              rf"\tfiles={_N}",
    "ACCESS": rf"admitted={_N}\tunjournaled={_N}",
    "RESIDUAL": rf"(platform-tree\ttrees={_N}|git-ignored\ttrees={_N}|platform-state\troots={_N}|"
                rf"owned-path-absent\troots={_N}|special-file\tfiles={_N}|"
                r"NOT-EVALUATED\tout-of-root\tsurfaces=operator-configuration,memory-store)",
    "NOT-EVALUATED": rf"(({_COUNTED})\t{_N}|({_STOPS}|dispatcher-stop:({_N}|cannot-run))\t-)",
    "ELAPSED": rf"ms={_N}",
}
# What a spoke tells the dispatcher about one partition, for the conservation check. Not printed.
TALLY = rf"{_P}\tscanned={_N}\tnot-text={_N}\tvanished={_N}\tunreadable={_N}\tdeadline={_N}\tstale={_N}"
SPOKE_ROWS = ("CONTROL", "PARTITION", "FINDING", "CONFIG", "TALLY", "NOT-EVALUATED")


def row(cls, *fields) -> str:
    """One row, checked. A row outside the grammar is an internal error, never printed."""
    body = "\t".join(str(f) for f in fields)
    if not re.fullmatch(TALLY if cls == "TALLY" else GRAMMAR[cls], body):
        raise SweepError("grammar", EXIT_USAGE)
    return f"{cls}\t{body}"


def _fields(line) -> dict:
    return dict(f.split("=", 1) for f in line.split("\t") if "=" in f)


# --------------------------------------------------------------------------- #
# Keyed ids.
# --------------------------------------------------------------------------- #

TAG = b"organization-sweep/v1"
FINDING_ID = re.compile(_F)


def _bytes(text) -> bytes:
    return os.fsencode(text) if isinstance(text, Path) else text.encode("utf-8", "surrogateescape")


def keyed(key, kind, *parts) -> str:
    tag = TAG + (b"/" + kind.encode() if kind else b"")
    return hmac.new(key, b"\0".join([tag] + [_bytes(p) for p in parts]), hashlib.sha256).hexdigest()


def partition_id(key, name) -> str:
    return "p-" + keyed(key, "partition", name)[:12]


def finding_id(digest) -> str:
    return "f-" + digest[:16]


def digest_path(rel, projects) -> str:
    """The path a digest is taken over: without the `Archive` folder directly under the projects
    root, so a project keeps its accepted findings when it is closed."""
    lead = "" if projects == "." else projects + "/"
    if rel.startswith(f"{lead}{ARCHIVE}/"):
        return lead + rel[len(lead) + len(ARCHIVE) + 1:]
    return rel


def crossing_digest(key, head, path, value, lines, hit) -> str:
    """Over every line the hit spans, each evenly spaced and folded as the match folds it, so two
    spellings of one accented letter are one finding. A line break between two of them is kept, so
    a wrapped entry never shares a digest with a one-line one, and two hits that end on different
    lines are two findings."""
    fold = core()._fold
    text = "\n".join(" ".join(fold(line).split()) for line in lines[hit.index:hit.last + 1])
    return keyed(key, "", head, path, fold(value), text)


# --------------------------------------------------------------------------- #
# The walk: every regular file under the roots, once.
# --------------------------------------------------------------------------- #

_CONTAINER_SH = '. "$1" >/dev/null 2>&1 || exit 9; pmo_instance_path_for "$2"'
_STATE_HOME_SH = ('. "$1" >/dev/null 2>&1 || exit 9; '
                  'pmo_install_state_path_for "$2" organization-sweep 2>/dev/null')
_MEMBER_SH = ('. "$1" >/dev/null 2>&1 || exit 9; anchor="$(platform_membership_anchor)"; rc=0; '
              'platform_membership_of "$2" "$anchor" || rc=$?; exit "$rc"')


def _bash(script, lib, *args, env=None):
    if not lib.is_file():
        raise SweepError("dependency", EXIT_DEPENDENCY)
    try:
        return subprocess.run(["/bin/bash", "-c", script, "sweep", str(lib)] + [str(a) for a in args],
                              capture_output=True, stdin=subprocess.DEVNULL, timeout=60, env=env)
    except (OSError, subprocess.SubprocessError):
        raise SweepError("dependency", EXIT_DEPENDENCY)


def _is_platform_tree(folder, ws) -> bool:
    """Is `folder` inside a working tree of the platform repository? The hooks' own membership
    library answers, anchored to this run's workspace root."""
    env = {"PATH": "/usr/bin:/bin", "HOME": "/var/empty", "CLAUDE_WORKSPACE_ROOT": str(ws)}
    return _bash(_MEMBER_SH, MEMBERSHIP_LIB, folder, env=env).returncode == 0


def _state_folders(ws, projects) -> set:
    """The workspace's .claude folder and the platform instance container, the environment's and
    the workspace's own. A folder the projects root lies in is never one of them."""
    found = {os.path.realpath(ws / ".claude")}
    for env in (None, {"PATH": "/usr/bin:/bin", "HOME": "/var/empty"}):
        proc = _bash(_CONTAINER_SH, INSTANCE_LIB, ws, env=env)
        path = os.fsdecode(proc.stdout.rstrip(b"\n"))
        if proc.returncode != 0 or not path:
            raise SweepError("dependency", EXIT_DEPENDENCY)
        found.add(os.path.realpath(path))
    here = str(projects)
    return {f for f in found if not (here == f or here.startswith(f.rstrip("/") + "/"))}


def _git_files(tree, timeout) -> tuple:
    """([path] git names in `tree`, the count to raise or None): tracked files, and untracked ones
    git does not ignore. git leaves out a folder it cannot open, says so on stderr and still exits
    0, so whatever it says there makes the list incomplete. The caller's GIT_* variables and a
    repository's own file monitor are kept out."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["LC_ALL"] = "C"
    try:
        proc = subprocess.run(["git", "-C", tree, "-c", "core.fsmonitor=false", "ls-files", "-z",
                               "--cached", "--others", "--exclude-standard"], capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return [], "deadline"
    except (OSError, subprocess.SubprocessError):
        return [], "git-tree-unreadable"
    if proc.returncode != 0:
        return [], "git-tree-unreadable"
    named = [os.path.join(tree, os.fsdecode(p).rstrip("/")) for p in proc.stdout.split(b"\0") if p]
    return named, "git-tree-unreadable" if proc.stderr else None


class Walk:
    """Files and counts over a set of roots. A folder is entered once and a file listed once,
    whatever the roots share. It stops between two folders when the deadline has passed."""

    def __init__(self, ws, projects, deadline=None):
        self.ws, self.projects, self.deadline = ws, projects, deadline
        self.files, self.symlinks, self._entered = [], 0, set()
        self.left = Counter()                          # RESIDUAL and NOT-EVALUATED counts
        self._seen = set()
        self._state = _state_folders(ws, projects)

    def _inside(self, folder) -> bool:
        return folder == str(self.ws) or folder.startswith(str(self.ws).rstrip("/") + "/")

    def _time_left(self) -> float:
        return DEFAULT_BUDGET if self.deadline is None else self.deadline - time.monotonic()

    def add_root(self, folder, owned) -> None:
        folder = str(folder)
        if not self._inside(os.path.realpath(folder)):
            self.left["owned-path-outside-workspace"] += 1
            return
        if self._time_left() <= 0:
            self.left["deadline"] += folder not in self._entered
            return
        try:
            info = _unless_gone(os.stat, folder)
        except OSError:
            self.left["folder-unreadable"] += 1
            return
        if info is None:
            self.left["owned-path-absent"] += owned
        elif not stat.S_ISDIR(info.st_mode):
            self._entry(folder)
        elif any(folder == s or folder.startswith(s + "/") for s in self._state):
            self.left["platform-state"] += 1
        elif _is_platform_tree(folder, self.ws):
            self.left["platform-tree"] += 1
        else:
            self._enter(folder)

    def _enter(self, start) -> None:
        stack = [start]
        while stack:
            if self._time_left() <= 0:
                self.left["deadline"] += len(set(stack) - self._entered)
                return
            folder = stack.pop()
            if folder in self._entered:
                continue
            self._entered.add(folder)
            if folder in self._state:
                self.left["platform-state"] += 1
                continue
            if os.path.lexists(os.path.join(folder, ".git")):
                if _is_platform_tree(folder, self.ws):
                    self.left["platform-tree"] += 1
                    continue
                named, short = _git_files(folder, self._time_left())
                if short:
                    self.left[short] += 1
                if named or not short:
                    self.left["git-ignored"] += 1
                stack.extend(p for p in named if self._entry(p))
                continue
            try:
                with os.scandir(folder) as entries:
                    names = sorted(e.name for e in entries)
            except OSError:
                self.left["folder-unreadable"] += 1
                continue
            stack.extend(p for p in (os.path.join(folder, n) for n in names) if self._entry(p))

    def _entry(self, path) -> bool:
        """Count or list one directory entry. True for a folder still to be entered."""
        if path in self._seen:
            return False
        try:
            info = _unless_gone(os.lstat, path)
        except OSError:
            self._seen.add(path)
            self.left["file-unreadable"] += 1
            return False
        if info is None:
            return False                               # gone, or an index entry never checked out
        mode = info.st_mode
        if stat.S_ISDIR(mode):
            return os.path.basename(path) != ".git"
        self._seen.add(path)
        if stat.S_ISLNK(mode):
            self.symlinks += 1
        elif os.path.basename(path) == ".git":
            pass
        elif stat.S_ISREG(mode):
            self.files.append(path)
        else:
            self.left["special-file"] += 1
        return False


# --------------------------------------------------------------------------- #
# Placement: each file once, at the dispatcher.
# --------------------------------------------------------------------------- #

class Survey:
    """The dispatcher's answer: which partition each file belongs to, and what was left out.
    Paths are relative to the workspace root."""

    def __init__(self):
        self.ws = self.projects = self.list_path = self.only_listed = None
        self.roots = []                                # the walk's, the projects root first
        self.active, self.closed = {}, {}              # {head: [path]}
        self.neutral, self.unplaceable = [], []        # [(tag, path)], [((class, reason, rung), path)]
        self.leak_risk = self.symlink = self.vanished = self.placement_error = 0
        self.unplaced = self.walked = 0
        self.listed = frozenset()                      # every regular file the walk listed
        self.left = Counter()

    def conserves(self) -> bool:
        placed = sum(map(len, self.active.values())) + sum(map(len, self.closed.values()))
        return self.walked == (placed + len(self.neutral) + len(self.unplaceable) + self.leak_risk
                               + self.symlink + self.vanished + self.placement_error
                               + self.unplaced)


def leak_risk(ws) -> tuple:
    """(the leak-risk files, the workspace's own protection list, which is always the last one)."""
    try:
        floor = paths()._leak_risk_paths(ws)
    except paths().ResolverPathError:
        raise SweepError("dependency", EXIT_DEPENDENCY)
    return floor, str(floor["needles"][-1])


def survey(root, workspace_root, active, *, deadline=None) -> Survey:
    """Walk the roots and place each file with one resolve_path call. `active` is the run
    resolver's list of active organizations."""
    rpo, out = paths(), Survey()
    out.active = {head: [] for head in active}
    try:
        with rpo.run_context(root=root, workspace_root=workspace_root) as ctx:
            out.ws, projects = ctx.workspace_root, ctx.root
            out.projects = os.path.relpath(projects, out.ws)
            floor, out.list_path = leak_risk(out.ws)
            walk = Walk(out.ws, projects, deadline)
            walk.add_root(projects, owned=False)
            owned = sorted({f for f, _head in ctx.owned_paths}, key=lambda f: (len(f.parts), str(f)))
            for folder in owned:
                walk.add_root(folder, owned=True)
            out.roots = [os.path.relpath(folder, out.ws) for folder in [projects] + owned]
            out.left, out.symlink = walk.left, walk.symlinks
            out.walked = len(walk.files) + walk.symlinks
            out.listed = frozenset(walk.files)
            for i, path in enumerate(walk.files):
                if deadline is not None and time.monotonic() >= deadline:
                    out.unplaced = len(walk.files) - i
                    break
                _place(out, rpo, path, dict(root=root, workspace_root=workspace_root,
                                            leak_risk=floor, context=ctx))
    except rpo.ResolverConfigError as exc:
        if exc.args and exc.args[0] in ("owned-paths", "organization-records"):
            raise NotEvaluated(exc.args[0])
        raise SweepError("usage", EXIT_USAGE)
    except rpo.ResolverPathError as exc:
        if exc.args and exc.args[0] == "leak-risk-lib":
            raise SweepError("dependency", EXIT_DEPENDENCY)
        raise SweepError("usage", EXIT_USAGE)
    return out


def _original_answer(out, rpo, path, roots):
    """Where the file a harness copy was made of is placed, or None: `path` is no such copy, no
    file of that name was listed beside it, or that file is not placed either. The copy then keeps
    its own answer."""
    folder, name = os.path.split(path)
    copy = COPY.fullmatch(name)
    original = os.path.join(folder, copy.group(1)) if copy else None
    if original not in out.listed:
        return None
    try:
        res = rpo.resolve_path(original, **roots)
    except Exception:                                  # noqa: BLE001  counted for the original
        return None
    placed = res.cls == "resolved" or res.cls == "neutral" and res.rung != "none"
    return res if placed else None


def _place(out, rpo, path, roots) -> None:
    rel = os.path.relpath(path, out.ws)
    try:
        res = rpo.resolve_path(path, **roots)
    except rpo.ResolverPathError:
        try:
            gone = _unless_gone(os.lstat, path) is None
        except OSError:
            gone = False
        out.vanished += gone
        out.placement_error += not gone
        return
    except Exception:                                  # noqa: BLE001  one file, one count
        out.placement_error += 1
        return
    if res.cls == "leak-risk":
        out.leak_risk += 1
        return
    res = _original_answer(out, rpo, path, roots) or res
    if res.cls == "resolved" and res.organization_id in out.active:
        out.active[res.organization_id].append(rel)
    elif res.cls == "resolved":
        out.closed.setdefault(res.organization_id, []).append(rel)
    elif res.cls == "neutral":
        out.neutral.append(("unclassified" if res.rung == "none" else "record", rel))
    else:
        out.unplaceable.append(((res.cls, res.reason or "-", res.rung), rel))


# --------------------------------------------------------------------------- #
# One partition's scan. The spokes and the operator's reveal share it.
# --------------------------------------------------------------------------- #

# spans: [(first, last)], the lines that carry the entry. With none, the last name in `rel` does.
Finding = namedtuple("Finding", "digest kind confidence rel spans")
CROSSING, EXPOSURE, MIXED = "crossing", "neutral-exposure", "mixed"
NAME = "name/"                       # before a kind: the digest domain of a finding in a name


class Partition:
    """What a scan of one partition found and counted."""

    def __init__(self, kind, name, files, needles):
        self.kind, self.name, self.files = kind, name, files
        self.high = sum(1 for conf, _v in needles if conf == "high")
        self.fuzzy_set = len(needles) - self.high
        self.findings = {}                             # digest -> [Finding]
        self.count = Counter()                         # scanned not-text vanished unreadable deadline
        self.fuzzy = self.single = 0

    def add(self, finding) -> None:
        self.findings.setdefault(finding.digest, []).append(finding)


def read_lines(ws, rel, count):
    """The file's lines, or None with the reason counted. Never follows a symlink. A path that
    has become something other than a regular file is counted unread, not gone."""
    try:
        fd = _unless_gone(lambda path: os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK),
                          os.path.join(ws, rel))
    except OSError:
        count["unreadable"] += 1
        return None
    if fd is None:
        count["vanished"] += 1
        return None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            count["unreadable"] += 1
            return None
        with os.fdopen(os.dup(fd), "rb") as handle:
            data = handle.read(NOT_TEXT_PROBE)
            if b"\0" in data or PDF_HEAD.match(data) or info.st_size > NOT_TEXT_MAX:
                count["not-text"] += 1
                return None
            data += handle.read(NOT_TEXT_MAX + 1)
    except OSError:
        count["unreadable"] += 1
        return None
    finally:
        os.close(fd)
    if len(data) > NOT_TEXT_MAX:
        count["not-text"] += 1
        return None
    count["scanned"] += 1
    return data.decode("utf-8", "surrogateescape").split("\n")


def names_above(rel, roots) -> int:
    """How many of the leading names in `rel` are not read: those of the outermost root that holds
    it. A root that is one file is held by its own folder."""
    depths = [rel.count("/") if rel == root else 0 if root == "." else root.count("/") + 1
              for root in roots if rel == root or root == "." or rel.startswith(root + "/")]
    return min(depths, default=0)


class Scan:
    """What every partition's scan needs: the entries, the key and where paths start."""

    def __init__(self, ws, projects, roots, root, key, entries, allowlist, deadline=None):
        self.ws, self.projects, self.roots, self.root = ws, projects, roots, root
        self.key, self.entries, self.allowlist, self.deadline = key, entries, allowlist, deadline

    def needles(self, head) -> list:
        return core().scan_set(self.entries, head, root=self.root)

    def _name_hits(self, tagged, needles):
        """(tag, path, hits) for each name that carries an entry, once each: the files' own names
        and those of the folders above them. A folder above a record takes the record's tag. It
        opens nothing. It comes before _hits, so when the deadline stops it every file of the
        partition is still to be read, and _hits counts them all."""
        places = {}                                    # the path down to a name -> its tag
        for tag, rel in tagged:
            names = rel.split("/")
            for n in range(names_above(rel, self.roots) + 1, len(names) + 1):
                path = "/".join(names[:n])
                if places.get(path) != "record":
                    places[path] = tag
        every = list(places)
        for at in range(0, len(every), NAMES_AT_ONCE):
            if self.deadline is not None and time.monotonic() >= self.deadline:
                return
            some, found = every[at:at + NAMES_AT_ONCE], {}
            names = "/".join(os.path.basename(path) for path in some)    # each is read on its own
            for hit in core().match_name(names, needles, self.allowlist):
                found.setdefault(some[hit.index], []).append(hit)
            for path, hits in found.items():
                yield places[path], path, hits

    def _hits(self, partition, tagged, needles):
        """(tag, path, lines, hits) for each file in turn, until the deadline."""
        for i, (tag, rel) in enumerate(tagged):
            if self.deadline is not None and time.monotonic() >= self.deadline:
                partition.count["deadline"] = len(tagged) - i
                return
            lines = read_lines(self.ws, rel, partition.count)
            if lines is not None:
                yield tag, rel, lines, core().match_lines(lines, needles, self.allowlist)

    def owned(self, kind, head, files) -> Partition:
        """An active or closed organization's files, against every other organization's entries."""
        needles, tagged = self.needles(head), [(None, f) for f in files]
        out = Partition(kind, head, len(files), needles)
        for _tag, rel, hits in self._name_hits(tagged, needles):
            entries = {}                               # two spellings of one entry are one name
            for hit in hits:
                words = core()._name_words(hit.value).lower()
                entries[words] = "high" if entries.get(words) == "high" else hit.confidence
            path = digest_path(rel, self.projects)
            for words in sorted(entries):
                out.add(Finding(keyed(self.key, NAME + CROSSING, head, path, words), CROSSING,
                                entries[words], rel, []))
        for _tag, rel, lines, hits in self._hits(out, tagged, needles):
            path = digest_path(rel, self.projects)
            for hit in hits:
                out.add(Finding(crossing_digest(self.key, head, path, hit.value, lines, hit),
                                CROSSING, hit.confidence, rel, [(hit.index, hit.last)]))
        return out

    def unowned(self, kind, files) -> Partition:
        """Files no active or closed organization owns: neutral ones, or unplaceable ones."""
        every = self.needles("")
        out = Partition(kind, kind, len(files), every)
        # Which organizations own a value: the every-organization set less the set checked for
        # each. The scan core says which organization a tag stands for, a superseded one included.
        owners = {}
        for org in sorted(set(core()._heads(self.entries, self.root).values())):
            for entry in set(every) - set(self.needles(org)):
                owners.setdefault(entry, []).append(org)

        def judge(tag, rel, hits, domain):
            """One file's lines, or one name: `domain` is empty for lines."""
            high, seen = {}, set()
            for hit in hits:
                for org in owners.get((hit.confidence, hit.value), ()):
                    seen.add(org)
                    if hit.confidence == "high":
                        high.setdefault(org, []).append((hit.index, hit.last))
            out.fuzzy += len(seen - set(high))
            path = digest_path(rel, self.projects)
            if tag == "record":
                for org in sorted(high):
                    out.add(Finding(keyed(self.key, domain + EXPOSURE, org, path), EXPOSURE, "high",
                                    rel, [] if domain else high[org]))
            elif len(high) >= 2:
                spans = sorted({s for spans in high.values() for s in spans})
                out.add(Finding(keyed(self.key, domain + MIXED, path, *sorted(high)), MIXED, "high",
                                rel, [] if domain else spans))
            elif high:
                out.single += 1

        for tag, rel, hits in self._name_hits(files, every):
            judge(tag, rel, hits, NAME)
        for tag, rel, _lines, hits in self._hits(out, files, every):
            judge(tag, rel, hits, "")
        return out


PROBE = "\ue000"                                       # in no entry: it stands for other text


def control(needles) -> tuple:
    """(PASS|FAIL, which arm). In memory: a line built around an entry must match, the same line
    without it must not, an entry of two words must match across a line break, and a name built
    around one must match with an underscore between them."""
    match, name = core().match_lines, core().match_name
    conf, value = needles[0]
    if not any(h.value == value for h in match([f"{PROBE} {value} {PROBE}"], needles)):
        return "FAIL", "sensitivity"
    if match([f"{PROBE} {PROBE}"], needles):
        return "FAIL", "specificity"
    for conf, value in needles:
        words = value.split()
        if len(words) > 1 and not words[1].startswith(">"):    # `>` would read as a quote marker
            if not any(h.value == value and h.last == 1
                       for h in match([words[0], " ".join(words[1:])], needles)):
                return "FAIL", "wrapped"
            break
    # No name holds a slash. An entry of two words is the better probe: it needs the rule for names.
    able = [v for _conf, v in needles if "/" not in v and core()._name_words(v)]
    for value in sorted(able, key=lambda v: " " not in core()._name_words(v))[:1]:
        words = "_".join(core()._name_words(value).split())
        if not any(h.value == value for h in name(f"{PROBE}-{words}.{PROBE}", needles)):
            return "FAIL", "sensitivity"
        if name(f"{PROBE}-{PROBE}", needles):
            return "FAIL", "specificity"
    return "PASS", "-"


# --------------------------------------------------------------------------- #
# The baseline's home: the key, the accepted digests and the access journal.
# --------------------------------------------------------------------------- #

class Home:
    """The install-state folder, or no folder: then the key lives for one run and nothing is
    accepted. A folder that is there and cannot be reached is an error, not an absent one."""

    def __init__(self, folder):
        try:
            info = _unless_gone(os.stat, folder) if folder else None
        except OSError:
            raise SweepError("baseline-unreadable", EXIT_DEPENDENCY)
        self.folder = Path(folder) if info is not None and stat.S_ISDIR(info.st_mode) else None
        self._key = None

    @property
    def present(self) -> bool:
        return self.folder is not None

    @property
    def key(self) -> bytes:
        if self._key is None:
            self._key = self._read_key() if self.present else secrets.token_bytes(32)
        return self._key

    def _read_key(self) -> bytes:
        """The key, made on first use. A finished file is linked into place, so two runs that
        start together never read a half-written key, and both end up with the same one."""
        path = self.folder / ".key"
        try:
            if not path.exists():
                fresh = secrets.token_bytes(32)
                fd, made = tempfile.mkstemp(prefix=".key-", dir=self.folder)    # mode 0600
                try:
                    with os.fdopen(fd, "wb") as handle:
                        handle.write(fresh)
                    os.link(made, path)
                except FileExistsError:
                    pass
                finally:
                    os.unlink(made)
            key = path.read_bytes()
        except OSError:
            raise SweepError("baseline-key", EXIT_DEPENDENCY)
        if len(key) != 32:
            raise SweepError("baseline-key", EXIT_DEPENDENCY)
        return key

    def _digests(self, path) -> set:
        try:
            text = path.read_text(encoding="ascii", errors="replace")
        except FileNotFoundError:
            return set()
        except OSError:
            raise SweepError("baseline-unreadable", EXIT_DEPENDENCY)
        return {line for line in text.split("\n") if re.fullmatch(r"[0-9a-f]{64}", line)}

    def accepted(self, partition) -> set:
        return self._digests(self.folder / f"{partition}.baseline") if self.present else set()

    def _append(self, name, lines) -> None:
        try:
            fd = os.open(self.folder / name,
                         os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as handle:
                handle.write("".join(f"{line}\n" for line in lines).encode("ascii"))
        except OSError:
            raise SweepError("baseline-home-unwritable", EXIT_DEPENDENCY)

    def accept(self, partition, digests) -> None:
        fresh = sorted(set(digests) - self.accepted(partition))
        if fresh:
            self._append(f"{partition}.baseline", fresh)

    def journal(self, act, ids) -> None:
        """One line per id, before the act: when, which act, which id, and the names of the
        processes above this one. Never a path, a value or an organization id."""
        when = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        chain = ancestry()
        self._append("access.log", [f"{when}\t{act}\t{i}\t{chain}" for i in ids])

    def access(self) -> tuple:
        """(admitted acts, accepted digests with no journal line)."""
        if not self.present:
            return 0, 0
        try:
            names = os.listdir(self.folder)
            lines = (self.folder / "access.log").read_text(
                encoding="ascii", errors="replace").splitlines() if "access.log" in names else []
        except OSError:
            raise SweepError("baseline-unreadable", EXIT_DEPENDENCY)
        acts = [line.split("\t") for line in lines if line.count("\t") == 3]
        accepted = {a[2] for a in acts if a[1] == "accept"}
        held = {d for name in names if re.fullmatch(r"p-.*\.baseline", name)
                for d in self._digests(self.folder / name)}
        return len(acts), sum(1 for d in held if finding_id(d) not in accepted)


def ancestry(limit=8) -> str:
    """The names of up to `limit` processes above this one, nearest first."""
    names, pid = [], os.getppid()
    while pid > 0 and len(names) < limit:
        try:
            proc = subprocess.run(["ps", "-o", "ppid=,comm=", "-p", str(pid)], capture_output=True,
                                  text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=10)
            up, name = proc.stdout.strip().split(None, 1)
            names.append(re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(name.strip())) or "-")
            pid = int(up)
        except (OSError, ValueError, subprocess.SubprocessError):
            names.append("unreadable")
            break
    return "<".join(names) or "unreadable"


def default_home(ws):
    """The sweep's own folder, from the instance-path library. None when the library names none."""
    proc = _bash(_STATE_HOME_SH, INSTANCE_LIB, ws)
    path = os.fsdecode(proc.stdout.rstrip(b"\n"))
    return path if proc.returncode == 0 and path.startswith("/") else None


# --------------------------------------------------------------------------- #
# A spoke: one fresh process, one organization or the files no active one owns.
# --------------------------------------------------------------------------- #

def protection_list(path) -> tuple:
    """(entries, reason): the list, and what keeps a search with it from being complete, or None.
    A header line that fails the grammar takes its entries from their organization, so a run that
    finds nothing has not shown the files clean; the well-formed blocks are searched all the same.
    NotEvaluated when there is nothing to search with."""
    try:
        listed = core().read_list(path)
    except core().NeedleListError as exc:
        raise NotEvaluated(exc.args[0])
    if not listed.named:
        raise NotEvaluated("list-malformed" if listed.malformed else "list-untagged")
    return listed.entries, "list-malformed" if listed.malformed else None


def only_listed(root, path):
    """The one organization with entries on the list, when every other one is the operator's own and
    has none: its files then have nothing to be checked for, and no entry is missing. None
    otherwise. The other ones are every record's, a closed one's included, and every id the list or
    a page in a record's place shows. The generator that writes the list reads the relationship and
    the entries, so an entry a record holds and the list does not yet counts too. In doubt, None."""
    source = _load("../generate-protection-needles.py")
    try:
        source._load_dependencies()
    except source.InputFailure:
        raise SweepError("dependency", EXIT_DEPENDENCY)
    try:
        listed = core().read_list(path)
        head, = set(core()._heads(listed.entries, root).values())
        _count, heads, _records, head_of = source.read_records_full(root)
        shown = {head_of.get(org, org) for org in core().organizations_shown(root, listed.named)}
        quiet = {h for h, of in heads.items() if of["relationship"] == OWN and not of["entries"]}
    except Exception:                                  # noqa: BLE001  not settled, so not said
        return None
    return head if head in heads and (shown | set(heads)) - {head} <= quiet else None


def spoke_payload(home, found, answer, files) -> bytes:
    """What a spoke reads on stdin, NUL-separated: a header, then its files. Never on disk."""
    header = {"key": home.key.hex(), "home": str(home.folder) if home.present else None,
              "projects": found.projects, "roots": found.roots, "list": found.list_path,
              "only-listed": found.only_listed,
              "exit": answer.exit_code, "active": answer.active_organizations}
    return b"\0".join([_bytes(json.dumps(header))] + [_bytes(f) for f in files])


def run_spoke(args, data) -> tuple:
    """(exit code, rows). The rows go to the dispatcher, never to a reader."""
    if args.org is not None:                           # § 12: a spoke's first act
        try:
            answer = runs().resolve_run(args.root, organization=args.org)
            mine = answer.exit_code == 0 and answer.organization_id == args.org
        except runs().Refusal:
            mine = False
        if not mine:
            raise SweepError("spoke-stopped", EXIT_NOT_EVALUATED)
    parts = [p.decode("utf-8", "surrogateescape") for p in data.split(b"\0")]
    try:
        header = json.loads(parts[0])
        key, home = bytes.fromhex(header["key"]), Home(header["home"])
    except (ValueError, KeyError, TypeError):
        raise SweepError("spoke-input", EXIT_USAGE)
    try:
        entries, short = protection_list(header["list"])
    except NotEvaluated as exc:
        return EXIT_NOT_EVALUATED, [row("NOT-EVALUATED", exc.args[0], "-")]
    ws = os.path.realpath(args.workspace_root)
    allow = core().read_allowlist(os.path.join(ws, ".claude", "scope-segregation-allowlist.txt"))
    scan = Scan(ws, header["projects"], header["roots"], args.root, key, entries, allow,
                time.monotonic() + args.budget_seconds)
    files, config = parts[1:], Counter()
    if args.org is not None:
        found = [scan.owned("active", args.org, files)]
        probe = scan.needles(args.org)
    else:
        closed, neutral, unplaceable = {}, [], []
        for item in files:
            bucket, tag, rel = item.split("\t", 2)
            if bucket == "closed":
                closed.setdefault(tag, []).append(rel)
            elif bucket == "neutral":
                neutral.append((tag, rel))
            else:
                config[tag] += 1
                unplaceable.append((tag, rel))
        found = [scan.owned("closed", head, closed[head]) for head in sorted(closed)]
        found += [scan.unowned("neutral", neutral), scan.unowned("unplaceable", unplaceable)]
        probe = scan.needles("")
    out = [row("CONTROL", *control(probe))] if probe else []
    for partition in found:
        out += partition_rows(partition, key, home, header["only-listed"])
    for tag in sorted(config):
        cls, reason, rung = tag.split(" ")
        out.append(row("CONFIG", "unplaceable", f"class={cls}", f"reason={reason}",
                       f"rung={rung}", f"files={config[tag]}"))
    if short:
        out.append(row("NOT-EVALUATED", short, "-"))
    return EXIT_CLEAN, out


def partition_rows(part, key, home, only=None) -> list:
    pid = partition_id(key, part.name)
    accepted = home.accepted(pid)
    new = {d: f for d, f in part.findings.items() if d not in accepted}
    reason = "-"
    if part.kind == "active" and part.files == 0:
        reason = "zero-files"
    elif part.files and part.high + part.fuzzy_set == 0:
        reason = "no-entries" if part.name == only else "empty-scan-set"
    state = "EVALUATED" if reason in ("-", "no-entries") else "NOT-EVALUATED"
    fields = [pid, f"kind={part.kind}", f"state={state}",
              f"reason={reason}", f"files={part.files}", f"new={len(new)}",
              f"baselined={len(part.findings) - len(new)}", f"set-high={part.high}",
              f"set-fuzzy={part.fuzzy_set}"]
    if part.kind in ("neutral", "unplaceable"):
        fields += [f"fuzzy={part.fuzzy}", f"single={part.single}"]
    out = [row("PARTITION", *fields)]
    for digest in sorted(new):
        high = any(f.confidence == "high" for f in new[digest])
        out.append(row("FINDING", pid, finding_id(digest), f"kind={new[digest][0].kind}",
                       f"confidence={'high' if high else 'fuzzy'}"))
    out.append(row("TALLY", pid, *(f"{f}={part.count[f]}" for f in
                                   ("scanned", "not-text", "vanished", "unreadable", "deadline")),
                   f"stale={len(accepted - set(part.findings))}"))
    return out


# --------------------------------------------------------------------------- #
# The dispatcher.
# --------------------------------------------------------------------------- #

def spawn(argv, payload, timeout) -> tuple:
    """(exit code or None, stdout) of one fresh spoke process."""
    try:
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve())] + argv, input=payload,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None, b""
    return proc.returncode, proc.stdout


def spoke_answer(rc, stdout) -> list:
    """A spoke's rows as (class, text), or None: it stopped, or said something outside its rows."""
    rows = []
    if rc not in (EXIT_CLEAN, EXIT_NOT_EVALUATED):
        return None
    for line in stdout.decode("ascii", "replace").splitlines():
        cls, _tab, body = line.partition("\t")
        if cls not in SPOKE_ROWS or not re.fullmatch(TALLY if cls == "TALLY" else GRAMMAR[cls], body):
            return None
        rows.append((cls, line))
    return rows or None


def may_hold_another(root, workspace_root, answer) -> bool:
    """May there be an organization nobody counted? The record reader (compose-portfolio.py) says
    which files are records and which damaged ones may be, and two such files with a defect
    between them stop the run resolver, so `answer` settles all of that. Three things are left.
    The scan core says whether two or more are shown, by the records, by the list's headers or by
    an id on a page in a record's place: the guards ask the same function, so there is one answer.
    A list that cannot be read names nobody, there and here. When the resolver could not run, its
    count is taken here from the reader itself: two or more records. And the reader passes over a
    file it cannot read when the name is not a record's usual one, but it finds a record by its
    type and never by its name. What cannot be looked at says maybe."""
    _floor, list_path = leak_risk(paths()._normalize(workspace_root))
    try:
        named = core().read_list(list_path).named
    except core().NeedleListError:
        named = ()
    try:
        if core().several_organizations(root, named):
            return True
        reader, root = runs().composer(), Path(root)
        if answer is None and len(reader.discover_organization_records(root)) > 1:
            return True
        for path in (p for folder in reader.organization_places(root) for p in folder.glob("*.md")
                     if reader.is_corpus_path(p, root)):
            info = _unless_gone(os.stat, path)
            if info is None and path.is_symlink():     # a dead link: what it named is unknown
                return True
            if info is not None and stat.S_ISREG(info.st_mode):
                _unless_gone(Path.read_bytes, path)
    except Exception:                                  # noqa: BLE001  not looked at, so not inert
        return True
    return False


def ask_run_resolver(root) -> tuple:
    """(answer or None, exit or 'cannot-run', action) from the one call with neither flag."""
    try:
        answer = runs().resolve_run(root)
        code, rung = answer.exit_code, answer.rung
    except Exception as exc:                           # noqa: BLE001  classed, never passed on
        refusal = getattr(_LOADED.get("resolve-run-organization.py"), "Refusal", None)
        if refusal is None or not isinstance(exc, refusal):
            return None, "cannot-run", DISPATCH[("cannot-run", None)]
        return None, exc.code, DISPATCH.get((exc.code, None), "stop")
    return answer, code, DISPATCH.get((code, rung), DISPATCH.get((code, None), "stop"))


OUT_OF_ROOT = ("NOT-EVALUATED", "out-of-root", "surfaces=operator-configuration,memory-store")


def stopped_report(reason, organizations, home) -> list:
    return [row("SCOPE", "state=NOT-EVALUATED", f"organizations={organizations}", "partitions=0",
                f"baseline={'present' if home.present else 'absent'}"),
            row("RESIDUAL", *OUT_OF_ROOT), row("NOT-EVALUATED", reason, "-")]


def report(root, workspace_root, *, home, budget=DEFAULT_BUDGET) -> tuple:
    """(exit code, rows) of one run."""
    begun = time.monotonic()
    code, rows = _report(root, workspace_root, home, begun + budget)
    return code, rows + [row("ELAPSED", f"ms={int((time.monotonic() - begun) * 1000)}")]


def _report(root, workspace_root, home, deadline) -> tuple:
    answer, code, action = ask_run_resolver(root)
    known = answer.organization_count if answer is not None else 0
    if action in ("unchanged", "count"):
        if may_hold_another(root, workspace_root, answer):
            reason = "dispatcher-stop:cannot-run" if answer is None else "organization-records"
            return EXIT_NOT_EVALUATED, stopped_report(reason, known, home)
        return EXIT_INERT, [row("SCOPE", "state=INERT", f"organizations={known}", "partitions=0",
                                f"baseline={'present' if home.present else 'absent'}")]
    if action == "stop":
        return EXIT_NOT_EVALUATED, stopped_report(f"dispatcher-stop:{code}", known, home)
    try:
        found = survey(root, workspace_root, answer.active_organizations, deadline=deadline)
    except NotEvaluated as exc:
        return EXIT_NOT_EVALUATED, stopped_report(exc.args[0], known, home)
    return _fan_out(root, workspace_root, home, deadline, answer, found)


def _fan_out(root, workspace_root, home, deadline, answer, found) -> tuple:
    found.only_listed = only_listed(root, found.list_path)
    base = ["--spoke", "--root", str(root), "--workspace-root", str(workspace_root)]
    unowned = [f"closed\t{head}\t{f}" for head in sorted(found.closed) for f in found.closed[head]]
    unowned += [f"neutral\t{tag}\t{f}" for tag, f in found.neutral]
    unowned += [f"unplaceable\t{' '.join(tag)}\t{f}" for tag, f in found.unplaceable]
    # (arguments, files handed over, [(kind, partition name, files)] it must answer for)
    jobs = [(["--org", head], found.active[head], [("active", head, len(found.active[head]))])
            for head in sorted(found.active)]
    jobs.append((["--unowned"], unowned,
                 [("closed", head, len(found.closed[head])) for head in sorted(found.closed)]
                 + [("neutral", "neutral", len(found.neutral)),
                    ("unplaceable", "unplaceable", len(found.unplaceable))]))
    payloads = [spoke_payload(home, found, answer, files) for _flags, files, _owes in jobs]

    def start(job, payload):
        left = max(0.0, deadline - time.monotonic())
        return spoke_answer(*spawn(base + ["--budget-seconds", f"{left:.3f}"] + job[0], payload,
                                   left + SPOKE_GRACE))

    with ThreadPoolExecutor(max_workers=min(4, len(jobs))) as pool:
        answers = list(pool.map(start, jobs, payloads))

    partitions, findings, config, controls = {}, [], [], []
    total, reasons, conserved = Counter(), set(), found.conserves()
    for (_flags, _files, owes), rows in zip(jobs, answers):
        tallies = {}
        for cls, line in rows or ():
            body = line.split("\t")
            if cls == "PARTITION":
                partitions[body[1]] = line
            elif cls == "FINDING":
                findings.append(line)
            elif cls == "CONFIG":
                config.append(line)
            elif cls == "CONTROL":
                controls.append(line)
            elif cls == "NOT-EVALUATED":
                reasons.add(body[1])
            else:
                tallies[body[1]] = {k: int(v) for k, v in _fields(line).items()}
        for kind, name, files in owes:
            pid = partition_id(home.key, name)
            tally = tallies.get(pid)
            if tally is None or pid not in partitions:
                partitions[pid] = row("PARTITION", pid, f"kind={kind}", "state=NOT-EVALUATED",
                                      "reason=spoke-stopped", f"files={files}", "new=0",
                                      "baselined=0", "set-high=0", "set-fuzzy=0")
                findings = [f for f in findings if f.split("\t")[1] != pid]
                continue
            total.update(tally)
            conserved &= files == int(_fields(partitions[pid])["files"]) == sum(
                tally[k] for k in ("scanned", "not-text", "vanished", "unreadable", "deadline"))

    per = [_fields(p) for p in partitions.values()]
    size = {"active": sum(map(len, found.active.values())),
            "closed": sum(map(len, found.closed.values())),
            "neutral": len(found.neutral), "unplaceable": len(found.unplaceable),
            "leak-risk": found.leak_risk, "symlink": found.symlink, "vanished": found.vanished,
            "scanned": total["scanned"], "not-text": total["not-text"],
            "new": sum(int(p["new"]) for p in per),
            "baselined": sum(int(p["baselined"]) for p in per)}
    failed = [c for c in controls if c.split("\t")[1] == "FAIL"]
    if failed:
        reasons.add("control")
    if not conserved or size["new"] != len(findings):
        reasons.add("conservation")
    counted = {"owned-path-outside-workspace": found.left["owned-path-outside-workspace"],
               "git-tree-unreadable": found.left["git-tree-unreadable"],
               "folder-unreadable": found.left["folder-unreadable"],
               "file-unreadable": found.left["file-unreadable"] + total["unreadable"],
               "deadline": found.left["deadline"] + found.unplaced + total["deadline"],
               "placement-error": found.placement_error}
    stops = [row("NOT-EVALUATED", r, "-") for r in sorted(reasons)]
    stops += [row("NOT-EVALUATED", r, n) for r, n in counted.items() if n]
    whole = not stops and all(p["state"] == "EVALUATED" for p in per)
    # An accepted finding that no finding matches is gone only when everything was read. A spoke
    # cannot tell: a file the dispatcher never placed was not handed to it.
    size["baseline-stale"] = total["stale"] if whole else 0
    admitted, unjournaled = home.access()
    out = [row("SCOPE", f"state={'EVALUATED' if whole else 'NOT-EVALUATED'}",
               f"organizations={answer.organization_count}", f"partitions={len(partitions)}",
               f"baseline={'present' if home.present else 'absent'}"),
           row("DENOM", f"walked={found.walked}", *(f"{k}={v}" for k, v in size.items()))]
    out += (failed or controls)[:1]
    out += sorted(partitions.values()) + sorted(findings) + sorted(config)
    out.append(row("ACCESS", f"admitted={admitted}", f"unjournaled={unjournaled}"))
    out += [row("RESIDUAL", name, f"{unit}={found.left[name]}") for name, unit in (
        ("platform-tree", "trees"), ("git-ignored", "trees"), ("platform-state", "roots"),
        ("owned-path-absent", "roots"), ("special-file", "files"))]
    out += [row("RESIDUAL", *OUT_OF_ROOT)] + stops
    if findings:
        return EXIT_FINDINGS, out
    return (EXIT_CLEAN if whole else EXIT_NOT_EVALUATED), out


# --------------------------------------------------------------------------- #
# The operator's acts. Each starts with the gate, so a caller that imports this module and calls
# one directly meets it too.
# --------------------------------------------------------------------------- #

REFUSALS = {
    "agent-session": "an agent session never shows or accepts a finding. This is a control, not an "
                     "error to work around: the operator runs the command in their own terminal, "
                     "outside any agent session.",
    "not-a-terminal": "showing or accepting a finding needs a terminal on both stdin and stdout.",
}


def operator_only() -> None:
    if os.environ.get(AGENT_MARKER):
        raise Refused("agent-session")
    if not (os.isatty(0) and os.isatty(1)):
        raise Refused("not-a-terminal")


def _derive(root, workspace_root, home) -> dict:
    """{finding id: [(partition, Finding)]} for everything a run would find now, accepted or not.
    One process does it, with the operator present, so no organization is being served."""
    if not home.present:
        raise SweepError("baseline-home-absent", EXIT_DEPENDENCY)
    answer, _code, action = ask_run_resolver(root)
    if action not in ("serve-one", "fan-out"):
        raise SweepError("not-evaluated", EXIT_NOT_EVALUATED)
    try:
        found = survey(root, workspace_root, answer.active_organizations)
        entries, _short = protection_list(found.list_path)
    except NotEvaluated:
        raise SweepError("not-evaluated", EXIT_NOT_EVALUATED)
    allow = core().read_allowlist(found.ws / ".claude" / "scope-segregation-allowlist.txt")
    scan = Scan(str(found.ws), found.projects, found.roots, root, home.key, entries, allow)
    parts = [scan.owned("active", h, found.active[h]) for h in sorted(found.active)]
    parts += [scan.owned("closed", h, found.closed[h]) for h in sorted(found.closed)]
    parts.append(scan.unowned("neutral", found.neutral))
    parts.append(scan.unowned("unplaceable", [(" ".join(t), f) for t, f in found.unplaceable]))
    out = {}
    for part in parts:
        pid = partition_id(home.key, part.name)
        for digest, places in part.findings.items():
            out.setdefault(finding_id(digest), []).extend((pid, f) for f in places)
    return out


def _chosen(found, ids) -> dict:
    if any(not FINDING_ID.fullmatch(i) for i in ids):
        raise SweepError("usage", EXIT_USAGE)
    if any(i not in found for i in ids):
        raise SweepError("no-such-finding", EXIT_USAGE)
    return {i: found[i] for i in ids}


def _printable(text) -> str:
    """A file's line is not trusted with the operator's terminal: control characters are shown."""
    return "".join(c if c.isprintable() or c == "\t" else
                   ascii(c)[1:-1] for c in text.rstrip("\r"))


def show(finding, *, root, workspace_root, home) -> int:
    operator_only()
    chosen = _chosen(_derive(root, workspace_root, home), [finding])
    home.journal("show", chosen)
    ws = os.path.realpath(workspace_root)
    for _pid, place in chosen[finding]:
        lines = read_lines(ws, place.rel, Counter()) if place.spans else []
        if lines is None:
            raise SweepError("file-unreadable", EXIT_NOT_EVALUATED)
        rel = _printable(place.rel).replace("\t", "\\t")    # a tab is layout in a line only
        print(f"{finding}  {place.kind}  {rel}")
        if not place.spans:
            print("  the last name in this path carries the entry")
        for first, last in place.spans:
            for n in range(first, min(last + 1, len(lines))):
                print(f"  {n + 1}: {_printable(lines[n])}")
    return EXIT_CLEAN


def accept(findings, *, root, workspace_root, home) -> int:
    operator_only()
    return _accept(_chosen(_derive(root, workspace_root, home), list(dict.fromkeys(findings))), home)


def accept_current(*, root, workspace_root, home) -> int:
    """Every finding a run would report now. For the first run on files that predate the sweep."""
    operator_only()
    found = _derive(root, workspace_root, home)
    held = {pid: home.accepted(pid) for places in found.values() for pid, _f in places}
    return _accept({i: places for i, places in found.items()
                    if any(f.digest not in held[pid] for pid, f in places)}, home)


def _accept(chosen, home) -> int:
    if chosen:
        home.journal("accept", sorted(chosen))
    by_partition = {}
    for places in chosen.values():
        for pid, place in places:
            by_partition.setdefault(pid, set()).add(place.digest)
    for pid in sorted(by_partition):
        home.accept(pid, by_partition[pid])
    print(f"accepted {len(chosen)} finding(s)")
    return EXIT_CLEAN


# --------------------------------------------------------------------------- #
# --self-test: in memory, on synthetic entries. It reads no list, no file and no record.
# --------------------------------------------------------------------------- #

def self_test() -> int:
    needles = [("high", "Example Client"), ("fuzzy", "Sample")]
    key, hit = b"k" * 32, core().Hit
    one = ["met  Example Client today", "x"]
    two = ["met Example", "Client today", "again"]

    def digest(lines, last, path="projects/p/a.md", head="org-a"):
        return crossing_digest(key, head, path, "Example Client", lines, hit(0, "high", "x", last))

    def refused(cls, *fields) -> bool:
        try:
            row(cls, *fields)
        except SweepError:
            return True
        return False

    verdict, arm = control(needles)
    checks = {
        "control": verdict == "PASS" and control([("high", PROBE)])[0] == "FAIL",
        "spacing": digest(one, 0) == digest(["MET Example   client Today"], 0),
        "wrap-end": len({digest(two, 0), digest(two, 1), digest(two, 2)}) == 3,
        "wrap-is-not-one-line": digest(two, 1) != digest(["met Example Client today"], 0),
        "owner": digest(one, 0) != digest(one, 0, head="org-b"),
        "archive": digest_path("projects/Archive/p/a.md", "projects") == "projects/p/a.md"
                   and digest_path("projects/p/Archive/a.md", "projects") == "projects/p/Archive/a.md",
        "names": [names_above("w/a/n.md", r) for r in (["w"], ["."], ["w/a"], ["p", "w/a", "w"],
                                                       ["w/a/n.md"])] == [1, 0, 2, 1, 2],
        "grammar": refused("FINDING", "p-0", "x") and refused("CONFIG", "projects/p/a.md")
                   and not refused("ACCESS", "admitted=0", "unjournaled=0"),
    }
    failed = [name for name, ok in checks.items() if not ok]
    print(row("CONTROL", verdict, arm))
    for name in failed:
        print(f"FAIL {name}")
    if not failed:
        print("sweep-organization-crossings self-test OK (" + " / ".join(checks) + ")")
    return EXIT_FINDINGS if failed else EXIT_CLEAN


# --------------------------------------------------------------------------- #
# CLI.
# --------------------------------------------------------------------------- #

class _Parser(argparse.ArgumentParser):
    def error(self, message):                          # argparse would echo the argument
        raise SweepError("usage", EXIT_USAGE)


def _arguments(argv):
    # No abbreviations: the write guard refuses three exact option words, not their prefixes.
    parser = _Parser(description="At-rest organization sweep.", allow_abbrev=False)
    parser.add_argument("--root")
    parser.add_argument("--workspace-root")
    parser.add_argument("--baseline-dir")
    parser.add_argument("--budget-seconds", type=float, default=DEFAULT_BUDGET)
    parser.add_argument("--output-format", choices=("tsv",), default="tsv")
    act = parser.add_mutually_exclusive_group()
    act.add_argument("--show", metavar="F-ID")
    act.add_argument("--accept", metavar="F-ID", nargs="+")
    act.add_argument("--accept-current", action="store_true")
    act.add_argument("--self-test", action="store_true")
    act.add_argument("--spoke", action="store_true")
    whose = parser.add_mutually_exclusive_group()
    whose.add_argument("--org")
    whose.add_argument("--unowned", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return args
    if not args.root or not args.workspace_root or not args.budget_seconds >= 0:
        parser.error("roots")
    if args.spoke != (args.org is not None or args.unowned):
        parser.error("spoke")
    return args


def main(argv=None) -> int:
    try:
        args = _arguments(argv)
        if args.self_test:
            return self_test()
        if args.spoke:
            code, rows = run_spoke(args, sys.stdin.buffer.read())
            print("\n".join(rows))
            return code
        if args.show or args.accept or args.accept_current:
            operator_only()                            # refused before the home is even looked for
            sys.stdout.reconfigure(errors="backslashreplace")
        home = Home(args.baseline_dir or default_home(os.path.realpath(args.workspace_root)))
        roots = {"root": args.root, "workspace_root": args.workspace_root, "home": home}
        if args.show:
            return show(args.show, **roots)
        if args.accept:
            return accept(args.accept, **roots)
        if args.accept_current:
            return accept_current(**roots)
        code, rows = report(args.root, args.workspace_root, home=home, budget=args.budget_seconds)
        print("\n".join(rows))
        return code
    except Refused as exc:
        print(f"SWEEP-REFUSED class={exc.args[0]}: {REFUSALS[exc.args[0]]}", file=sys.stderr)
        return EXIT_USAGE
    except SweepError as exc:
        print(f"SWEEP-ERROR class={exc.token}", file=sys.stderr)
        return exc.code
    except SystemExit as exc:                          # --help
        return exc.code if isinstance(exc.code, int) else EXIT_USAGE
    except Exception:                                  # never a traceback: it would print paths
        print("SWEEP-ERROR class=internal", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
