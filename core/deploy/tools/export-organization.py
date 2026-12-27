#!/usr/bin/env python3
"""export-organization.py: one organization's records, listed and written out as a bundle that
anyone can check.

AUTHORITY. ADR-245, Decision item 11: export takes one organization, in any lifecycle state, and
changes nothing where the records lie. The operator's steps are in docs/organizations.md
(Export an organization). The bundle and its list are a registered surface of the
instance-data placement standard.

IT CARRIES NO RULE OF ITS OWN ABOUT OWNERSHIP. resolve-path-organization.py places each file,
compose-portfolio.py reads the records and judges a key, the migration harness knows its own
copies, its journal and the operator config's trackers, and generate-protection-needles.py says
whose a roster entry is. All are loaded by path from this folder or the one above it.

WHAT IT LISTS. Every entry under the projects folder and under each folder the organization's
record owns is seen once and lands in exactly one place: a file the bundle takes, an entry of
this organization that is left out (git data, links, special files, names that look like a
secret, what the platform composes itself), a leftover copy, or an entry that is not this
organization's. It enters no link, no `.git`, no platform place (this repository and its
worktrees, the workspace's `.claude`, the instance container) and no folder a disposal gathered.

A DOUBT WAITS. With two or more organizations a file is taken only when something the operator
wrote says whose it is. Placed by nothing, by a key that cannot be read, by a default alone, or
by two things that disagree: the entry is `open`, the same for every organization, and it is in
no bundle until the operator has settled it. With one organization there is nobody to compare
with, so every listing carries the open row `ownership-not-checked`.

WHO SEES A NAME. A preview runs anywhere and prints kinds, reasons, counts and sizes. The list,
which names the files, is written only from the operator's own terminal, outside any agent
session, and the digest that accepts what waits is written nowhere but on its last line.

WHAT IT NEVER DOES. It writes nothing under a source, takes no lock, creates no key and removes
no file but its own unfinished ones. It never repeats an argument in an error.

EXIT CODES. 0: the preview has nothing open and the rule allows an export; the list was written.
1: something waits, or the run stopped. 2: wrong options, an unknown organization, a refused
target, or an operator's command somewhere else.
"""
import argparse
import collections
import contextlib
import dataclasses
import datetime
import errno
import fnmatch
import hashlib
import importlib.util
import json
import os
import re
import secrets
import shutil
import stat
import sys
import time
import unicodedata
from pathlib import Path
from typing import NamedTuple, Optional, Tuple

sys.dont_write_bytecode = True           # before the first shipped module is loaded

TOOLS = Path(__file__).resolve().parent
LISTING_FORMAT = "pmo-organization-listing/1"
LIST_FORMAT = "pmo-organization-list/1"
BUNDLE_FORMAT = "pmo-organization-bundle/1"
SUMS, MANIFEST, README = "SHA256SUMS", "manifest.json", "README.txt"
PART_FILES = {"people-roster": "parts/people-roster.yaml", "trackers": "parts/trackers.toml"}
RULES = ("allowed", "approval-needed", "not-allowed")          # policy.export_rule
CONFIG = "_config"
DISPOSAL = ".disposal"                   # in _config/: what a disposal gathers lies under it
GATHERED = re.compile(r"disposed-(.+)-([0-9]{8}T[0-9]{6}Z-[0-9a-f]{6})")
HANDOFF_ARCHIVE = re.compile(r"\.SESSION_STATE\.md\.pre-split-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}")
OWNER_KEY = "owner_org_id"

# Every reason an entry is not in the bundle, in the order the entries are numbered in.
WAITING = ("unclassified", "unassigned", "unplaceable", "project-owner-unclear",
           "changed-while-listing", "folder-unreadable", "file-unreadable",
           "owned-path-outside-workspace", "owned-path-not-entered", "roster-unreadable",
           "config-unreadable", "tracker-unbound")
LEFTOVER_KINDS = ("harness-copy", "harness-set-aside", "harness-temporary", "handoff-archive",
                  "harness-journal", "harness-lock", "config-copy", "memory-copy", "task-state",
                  "accepted-findings")
# Another organization's, by its place, and nobody can read whether its own key agrees.
ANOTHERS_UNREAD = "another-organization-unread"
ELSEWHERE_ORDER = (("neutral",) + WAITING + ("operator-entry",) + LEFTOVER_KINDS
                   + ("another-organization", ANOTHERS_UNREAD, "private-list", "platform"))
# The open rows that stand for no entry on disk, so they carry no number.
CONDITIONS = ("owned-path-absent", "config-root-not-given", "memory-root-not-given",
              "ownership-not-checked", "disposal-unfinished")
OPEN_REASONS = WAITING + CONDITIONS
# Counted in every preview and every manifest, at 0 when there are none.
ALWAYS_COUNTED = ("another-organization", "neutral", "unassigned", "unclassified", "unplaceable")

# Names that look like a secret, matched on the whole path in lower case, `*` across folders.
# The first two groups are core/hooks/block-credential-reads.sh's, its exceptions first. The
# rest are this tool's: it also takes files git ignores, where local secrets usually live.
SECRET_EXCEPTIONS = ("*.env.example", "*.env.sample", "*.env.template", "*.pub")
SECRET_PATTERNS = (
    "*/.ssh/*", "*/.aws/*", "*/.config/gh/*", "*.env", "*.env.local", "*.env.production",
    "*.env.dev", "*.env.development", "*.env.staging", "*.env.test", "*.env.testing",
    "*.env.prod", "*.env.secrets", "*.env.secret", "*/id_rsa", "*/id_ed25519", "*/id_ecdsa",
    "*/id_dsa", "*.pem", "*.key", "*.p12", "*.pfx", "*.keystore")
SECRET_ADDED = (
    "*/.npmrc", "*/.yarnrc.yml", "*/.pypirc", "*/.netrc", "*/_netrc", "*/.git-credentials",
    "*/.env.*", "*/.envrc", "*/.pgpass", "*/.my.cnf", "*/.htpasswd", "*/credentials",
    "*/credentials.*", "*/client_secret*.json", "*/service-account*.json",
    "*/service_account*.json", "*/kubeconfig", "*/.kube/*", "*/.docker/*", "*/.azure/*",
    "*/.gnupg/*", "*/gcloud/*", "*.tfvars", "*.tfstate", "*.tfstate.*", "*/secrets.*",
    "*.jks", "*.p8", "*.ppk", "*.kdbx", "*.ovpn")


class ListingError(Exception):
    """No listing can be given. `cls` is a class token; `lines` are another tool's own lines for
    the operator, which hold paths and are for the operator's terminal only."""

    def __init__(self, cls, lines=()):
        super().__init__(cls)
        self.cls, self.lines = cls, tuple(lines)


class FileRow(NamedTuple):
    """A regular file of this organization, and what it was when it was listed."""
    path: str
    kind: str
    size: int
    device: int
    inode: int
    mtime: int                           # nanoseconds
    source: str                          # where it lies: never printed, never in a bundle


class LeftOut(NamedTuple):
    """An entry of this organization that the bundle does not take."""
    number: int
    path: str
    reason: str
    size: Optional[int] = None
    device: Optional[int] = None
    inode: Optional[int] = None
    mtime: Optional[int] = None


class Part(NamedTuple):
    """One entry of a shared file: a roster entry or a tracker, and its text for the bundle."""
    name: str
    path: str
    text: str


class Leftover(NamedTuple):
    number: int
    path: str
    reason: str
    owner: str                           # an organization id, `shared` or `unknown`
    size: Optional[int] = None


class Elsewhere(NamedTuple):
    """An entry that is not in this organization's groups. Its path is for no output but the
    operator's own list, and another organization's is in no output at all."""
    number: Optional[int]
    path: str
    reason: str
    detail: str
    size: Optional[int] = None


class OpenRow(NamedTuple):
    """Something the operator has to settle or to accept."""
    reason: str
    path: str
    detail: str


@dataclasses.dataclass(frozen=True)
class Listing:
    organization_id: str                 # the current record's, whichever id was asked for
    replaced_ids: Tuple[str, ...]
    state: str
    ownership_checked: bool              # False with one organization
    files: Tuple[FileRow, ...]
    left_out: Tuple[LeftOut, ...]
    parts: Tuple[Part, ...]
    leftovers: Tuple[Leftover, ...]
    elsewhere: Tuple[Elsewhere, ...]
    empty_folders: Tuple[str, ...]
    open: Tuple[OpenRow, ...]
    record: str                          # the current record's path
    root: str
    workspace_root: str
    replaced_records: Tuple[str, ...] = ()       # the paths of the records it replaced
    config_root: Optional[str] = dataclasses.field(default=None, compare=False)      # given, to list again with
    memory_root: Optional[str] = dataclasses.field(default=None, compare=False)
    # {a path above: the closed or archived organization whose project it lies in}, for each path that
    # the written list leaves blank, because it is another organization's list
    theirs: dict = dataclasses.field(default_factory=dict, compare=False)


# --------------------------------------------------------------------------- #
# The shipped tools, each loaded once by path.
# --------------------------------------------------------------------------- #

_LOADED = {}


def _load(filename):
    if filename not in _LOADED:
        path = (TOOLS / filename).resolve()
        name = "_export_" + path.stem.replace("-", "_")
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(name, None)
            raise
        _LOADED[filename] = module
    return _LOADED[filename]


def sweep():
    return _load("sweep-organization-crossings.py")


def resolver():
    """The sweep's own copy, so that one module's errors and memory serve both."""
    return sweep().paths()


def harness():
    return _load("migration-harness.py")


def protection():
    module = _load("../generate-protection-needles.py")
    module._load_dependencies()
    return module


# --------------------------------------------------------------------------- #
# Small rules.
# --------------------------------------------------------------------------- #

def _bytes(path) -> bytes:
    return os.fsencode(path)


def _os_metadata(name) -> bool:
    """A file the system makes when a folder is opened or copied to another disk."""
    return name == ".DS_Store" or name.startswith("._")


def secret_looking(path) -> bool:
    """Whether a workspace-relative path looks like a credential, by its name alone."""
    whole = "/" + path.casefold()
    return (not any(fnmatch.fnmatchcase(whole, p) for p in SECRET_EXCEPTIONS)
            and any(fnmatch.fnmatchcase(whole, p) for p in SECRET_PATTERNS + SECRET_ADDED))


def stored_names(paths) -> dict:
    """{path: the path it is stored under}. A name part is changed only when it holds a control
    character, a backslash or bytes that are not UTF-8, or when it equals an earlier name in the
    same folder once both are normalized and folded: then two disks could disagree on whether
    they are one file. The bad characters become `_`, and `~2`, `~3` … is added until the name
    is free. A name that would turn into one of the system's own files gains a `_` in front,
    because a count of the bundle's files passes those over."""
    done, taken, out = {(): ()}, {}, {}
    for path in sorted(set(paths), key=_bytes):
        parts = tuple(path.split("/"))
        for depth in range(1, len(parts) + 1):
            here = parts[:depth]
            if here in done:
                continue
            name = "".join("_" if c == "\\" or unicodedata.category(c) in ("Cc", "Cs") else c
                           for c in here[-1])
            if name != here[-1] and _os_metadata(name):
                name = "_" + name
            used, stored, n = taken.setdefault(here[:-1], set()), name, 1
            while _folded(stored) in used:
                n += 1
                stored = f"{name}~{n}"
            used.add(_folded(stored))
            done[here] = done[here[:-1]] + (stored,)
        out[path] = "/".join(done[parts])
    return out


def _folded(name) -> str:
    once = unicodedata.normalize("NFC", name).casefold()
    return unicodedata.normalize("NFC", once)


def listing_digest(listing, groups=("files", "left_out", "parts", "open")) -> str:
    """SHA-256 over the listing's format, the organization, the names of the groups, and each
    row's group, reason and path in the listing's order, every value ended by a NUL byte, which
    no path can hold. A file added, removed, renamed or placed differently changes it; an edit
    inside a file does not. The system's own files are not in it, because opening a folder to
    read the list makes one. It reaches the operator only as the last line of a written list."""
    digest = hashlib.sha256()

    def add(value):
        digest.update(_bytes(value) + b"\0")

    add(LISTING_FORMAT)
    add(listing.organization_id)
    for group in groups:
        add(group)
    for group in groups:
        for row in getattr(listing, group):
            kind = row.kind if group == "files" else row.name if group == "parts" else row.reason
            if "os-metadata" in (kind, getattr(row, "detail", None)):
                continue
            for value in (group, kind, row.path):
                add(value)
    return digest.hexdigest()


def unfinished_disposals(root) -> list:
    """The run ids of the disposals that gathered files and stopped before their end: each folder
    `disposed-<organization id>-<run id>` directly in _config/.disposal/ that holds, at any
    depth, anything but folders and the system's own files. What cannot be read counts as
    something."""
    top = os.path.join(os.fspath(root), CONFIG, DISPOSAL)
    try:
        names = sorted(os.listdir(top))
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError as exc:
        raise ListingError("disposal-unreadable") from exc
    return [match.group(2) for name in names
            for match in [_gathered(top, name)] if match and _holds_something(os.path.join(top, name))]


def _gathered(top, name):
    """The name's match when it is a folder a disposal gathered files in."""
    match = GATHERED.fullmatch(name)
    try:
        return match if match and stat.S_ISDIR(os.lstat(os.path.join(top, name)).st_mode) else None
    except OSError:
        return None


def _holds_something(folder) -> bool:
    failed = []
    for _here, folders, files in os.walk(folder, onerror=failed.append):
        if any(not _os_metadata(name) for name in files) or \
                any(os.path.islink(os.path.join(_here, name)) for name in folders):
            return True
    return bool(failed)


# --------------------------------------------------------------------------- #
# The listing.
# --------------------------------------------------------------------------- #

class _Verdict(NamedTuple):
    """Whose an entry is: `reason` None is this organization's, else why it is not."""
    reason: Optional[str]
    detail: str = ""


OWN = _Verdict(None)


class _Lister:
    """One listing in the making. Every read of the records goes through one run context, so
    each is read once and the tree is judged as it was first seen."""

    def __init__(self, organization_id, context, asked, config_root, memory_root):
        self.asked, self.context = asked, context
        self.rpo, self.cp = resolver(), resolver()._composer()
        self.root, self.ws = str(context.root), str(context.workspace_root)
        self.config_root, self.memory_root = config_root, memory_root
        self.leak_risk = self.rpo._leak_risk_paths(context.workspace_root)      # asked for once
        self.orgs, self.heads, self.count, _n = self.rpo._organizations(self.cp, context.root)
        if organization_id not in self.orgs:
            raise ListingError("unknown-organization")
        self.head = self.heads[organization_id]
        self.chain = {oid for oid, head in self.heads.items() if head == self.head}
        try:
            records = self.cp.discover_portfolio_records(context.root)
        except self.cp.PortfolioScopeError as exc:
            if self.count < 2:
                raise
            raise ListingError("portfolio-record-damaged", [       # only this organization's own are named
                f"  damaged record:  {rel}: {defect}" for head, rel, defect in exc.damaged if head == self.head]) from exc
        self.portfolios = records, self.cp.portfolio_owner_keys(context.root, records)
        self.composed = self._composed(self.portfolios[1])
        self.records = {os.path.join(self.root, self.orgs[oid][0]) for oid in self.chain}
        self.home = self._home()
        self.owned = [str(f) for f, head in context.owned_paths if head == self.head]
        self.projects, self.seen, self.entered = {}, set(), {}
        self.state_folders = sorted(sweep()._state_folders(Path(self.ws), Path(self.root)))
        self.places = [Path(p) for p in (*harness()._repository_roots(), *self.state_folders)]
        self.platform = {(i.st_dev, i.st_ino) for i in map(_stat, self.places) if i}
        self.files, self.left_out, self.parts, self.leftovers = [], [], [], []
        self.elsewhere, self.empty, self.open = [], [], []

    # -- what the records say ------------------------------------------------ #

    def _composed(self, keys) -> dict:
        """{the path of each portfolio's composed file: that portfolio's organization}. The
        resolver places that folder only while the portfolio is active, so it is known by path."""
        out = {}
        for pid, (raw, conflicting) in keys.items():
            found, head = self.cp.owner_key_disposition(raw, self.orgs, self.heads)
            if self.count == 1:
                found, head = "ok", self.head
            if found == "ok" and not conflicting:
                out[os.path.join(self.root, CONFIG, pid, self.cp.ROOT_COMPOSED_NAME)] = head
        return out

    def _home(self):
        try:
            home = self.rpo.organization_home(self.head, root=self.root, workspace_root=self.ws,
                                              leak_risk=self.leak_risk)
        except (self.rpo.ResolverConfigError, OSError):
            return None                  # it has none that can be used, or looked into; its files are still its own
        return str(home) if home else None

    # -- one entry ------------------------------------------------------------ #

    def rel(self, path) -> str:
        return os.path.relpath(path, self.ws)

    def wait(self, reason, path, detail="", size=None) -> None:
        """An entry nobody can place, or that could not be read: listed, and it waits. One that lies
        in another organization's place, which its `detail` names, has no path here: that
        organization's own list names it."""
        if detail.startswith("owner="):
            path, size = "", None
        self.elsewhere.append(Elsewhere(None, path, reason, detail, size))
        self.open.append(OpenRow(reason, path, detail))

    def not_own(self, path, verdict, size=None, detail="") -> None:
        if verdict.reason in WAITING:
            self.wait(verdict.reason, path, detail or verdict.detail, size)
        else:
            self.elsewhere.append(Elsewhere(None, path, verdict.reason, verdict.detail, size))

    def leave(self, path, reason, info=None) -> None:
        self.left_out.append(LeftOut(0, path, reason, *(
            (info.st_size, info.st_dev, info.st_ino, info.st_mtime_ns) if info else ())))

    def place(self, path, folder=False) -> tuple:
        """(whose the entry is, by the resolver and by the project's own record; the resolver's
        answer). A link, a special file or git data is asked for by its folder: the resolver
        follows a link."""
        try:
            res = self.rpo.resolve_path(path, root=self.asked[0], workspace_root=self.asked[1],
                                        leak_risk=self.leak_risk, context=self.context)
        except (self.rpo.ResolverConfigError, self.rpo.ResolverPathError) as exc:
            raise ListingError("records-unreadable") from exc
        if res.cls == "leak-risk":
            return _Verdict("private-list"), res
        if res.cls == "neutral":
            return _Verdict("unclassified" if res.rung == "none" else "neutral"), res
        if res.cls == "unassigned":
            return _Verdict("unassigned"), res
        if res.cls != "resolved":
            return _Verdict("unplaceable", self.both_sides(path, res) or res.reason or ""), res
        return self.settled(path, folder, res), res

    def settled(self, path, folder, res) -> _Verdict:
        """Whose an entry is that the resolver gives to an organization."""
        doubt = self.project_doubt(path, folder, res) if self.count > 1 else None
        if doubt:
            return doubt
        if res.organization_id != self.head:
            return _Verdict("another-organization", f"owner={res.organization_id}")
        return OWN

    def owners(self, path) -> list:
        """The organizations whose records own `path`, or a folder it lies in."""
        return sorted({head for folder, head in self.context.owned_paths
                       if harness()._inside(Path(path), Path(folder))})

    def around(self, path, shut=None) -> _Verdict:
        """Whose an entry is when nothing in it can say so: what lies around it does, that is the
        folder it lies in and the records that own it. `shut` is that folder when it cannot be
        entered either; then the folder around that one is asked. When they differ, nobody can tell."""
        folder, owners = os.path.dirname(shut or path), self.owners(path)
        verdict, res = self.place(folder, folder=True)
        heads = {*owners, res.organization_id} - {None}
        if verdict.reason == "unplaceable" or len(heads) != 1:
            return _Verdict("unplaceable")
        return self.settled(folder, True, res._replace(organization_id=heads.pop(),
                                                       rung="owned-paths" if owners else res.rung))

    def both_sides(self, path, res) -> str:
        """Who the two sides of a disagreement are. The resolver says only where it lies: between
        two records' owned folders, an owned folder and the project, or a place and a key."""
        owners = self.owners(path)
        if res.rung == "owned-paths":
            return f"owned-by={','.join(owners)}"
        records, keys = self.portfolios
        project = self.cp.project_organization(
            Path(path), self.context.root, keys, self.orgs, self.heads, strict=True,
            portfolio_id=self.cp.project_portfolio(Path(path), self.context.root, records))[1]
        if res.rung == "owned-paths+project-chain":
            return f"owned-by={owners[0]} project={project}"
        if res.rung in ("owned-paths+frontmatter", "project-chain+frontmatter"):
            key = self.rpo.read_frontmatter(Path(path))[0].get(OWNER_KEY)
            own = self.cp.owner_key_disposition(key, self.orgs, self.heads)[1]
            return f"placed={project or owners[0]} own-key={own}"
        return ""

    def project_doubt(self, path, folder, res) -> Optional[_Verdict]:
        """The resolver gives a project to its portfolio's organization, and one that names no
        portfolio to the only active portfolio's. It does not compare a key the project carries.
        So the project's own record has the last word: a key it holds has to name the same
        organization, and with no key and no portfolio only an owned folder settles it. The
        whole project waits, the same for every organization."""
        record = self.project_record(path if folder else os.path.dirname(path))
        if record is None and not folder:
            scalars = self.rpo.read_frontmatter(Path(path))[0]
            if scalars.get("entity_type") == "Project":
                record = path, scalars
        if record is None:
            return None
        key = (record[1].get(OWNER_KEY) or "").strip()
        if key:
            return self.key_doubt(key, res, "project-owner-unclear")
        if (record[1].get("portfolio_id") or "").strip() or res.rung == "owned-paths":
            return None
        return _Verdict("project-owner-unclear", f"placed={res.organization_id} own-key=none")

    def project_record(self, folder) -> Optional[tuple]:
        """(the nearest PROJECT.md at or above `folder`, its frontmatter), or None."""
        if folder not in self.projects:
            found = self.cp.project_organization(Path(folder), self.context.root, {}, self.orgs,
                                                 self.heads)[2]
            self.projects[folder] = (str(found), self.rpo.read_frontmatter(found)[0]) if found else None
        return self.projects[folder]

    def key_doubt(self, key, res, reason) -> Optional[_Verdict]:
        """None when the key names the organization the entry was placed with. A key that is no
        known id is shown as what is wrong with it, never copied."""
        found, head = self.cp.owner_key_disposition(key, self.orgs, self.heads)
        if found in ("ok", "unkeyed") and head in (None, res.organization_id):
            return None
        return _Verdict(reason, f"placed={res.organization_id} own-key={head or found}")

    def file_doubt(self, path, key, res) -> Optional[_Verdict]:
        """What the file's own key, and its sidecar's, say against where it was placed."""
        record = self.project_record(os.path.dirname(path))
        if record is None or record[0] != path:
            doubt = self.key_doubt(key, res, "unplaceable")
            if doubt:
                return doubt
        beside = path + harness().SIDECAR_SUFFIX
        if path.lower().endswith(".md") or not os.path.lexists(beside):
            return None
        try:
            return self.key_doubt(harness()._carried_key(Path(beside)), res, "unplaceable")
        except OSError:
            return _Verdict("unplaceable", f"placed={res.organization_id} own-key=sidecar-unreadable")

    @staticmethod
    def unread(verdict, reason="file-unreadable") -> _Verdict:
        """The verdict of an entry that could not be read or listed, for `reason`, given whose it is.
        Another organization's is never named. A file of it that cannot be opened is counted apart:
        its own key may name this organization, so whoever makes it readable and lists again learns
        whether it does. Anything else waits with its owner, because a folder can hide a project of
        this organization's."""
        if verdict.reason not in ("another-organization", ANOTHERS_UNREAD):
            return _Verdict(reason)
        return _Verdict(ANOTHERS_UNREAD if reason == "file-unreadable" else reason, verdict.detail)

    def judge(self, path) -> tuple:
        """(this organization's group or None, the kind or the reason in it, the verdict) of one
        regular file. A sidecar goes where its file goes."""
        folder, name = os.path.split(path)
        suffix = harness().SIDECAR_SUFFIX
        if name.endswith(suffix) and not name[:-len(suffix)].lower().endswith(".md"):
            subject = path[:-len(suffix)]
            info = _lstat(subject)
            if info and stat.S_ISREG(info.st_mode) and not harness()._leftover(os.path.basename(subject)):
                return self.judge(subject)
        owner = self.composed.get(path)
        if owner:
            return ("left_out", "derived", OWN) if owner == self.head else (
                None, "", _Verdict("another-organization", f"owner={owner}"))
        verdict, res = self.place(path)
        if res.cls == "resolved" and verdict.reason != "project-owner-unclear":
            try:
                key = harness()._carried_key(Path(path))     # opened, whatever the count is
            except OSError:
                return "left_out" if verdict is OWN else None, "file-unreadable", self.unread(verdict)
            doubt = self.file_doubt(path, key, res) if self.count > 1 else None
            if doubt:
                return None, "", doubt
        if verdict is not OWN:
            return None, "", verdict
        if secret_looking(self.rel(path)):
            return "left_out", "secret-looking", OWN
        return "files", self.kind(path, folder), OWN

    def kind(self, path, folder) -> str:
        if path in self.records:
            return "organization-record"
        inside_root = path.startswith(self.root + os.sep)
        if inside_root and path.lower().endswith(".md"):
            scalars, status = self.rpo.read_frontmatter(Path(path))
            found = harness()._classify(os.path.relpath(path, self.root), scalars, status)
            if found:
                return found.lower()
        if self.project_record(folder):
            return "project"
        if self.home and (path + os.sep).startswith(self.home + os.sep):
            return "home"
        if any(path == f or path.startswith(f + os.sep) for f in self.owned):
            return "owned-path"
        return "other"

    def regular(self, path, info) -> None:
        """One regular file. It is looked at again after it was judged: the resolver answers "no
        owner" for a file that is gone, and that must not read as a fact about the file."""
        rel = self.rel(path)
        for _attempt in range(2):
            leftover = self.leftover(path)
            group, kind, verdict = (None, "", leftover[2]) if leftover else self.judge(path)
            now = _lstat(path)
            if now and _same_file(info, now):
                break
            if now is None or not stat.S_ISREG(now.st_mode):
                return self.not_own(rel, self.unread(verdict, "changed-while-listing"))
            info = now
        else:
            return self.not_own(rel, self.unread(verdict, "changed-while-listing"), info.st_size)
        if leftover:
            reason, owner, _verdict = leftover
            if verdict is OWN:
                self.leftovers.append(Leftover(0, rel, reason, owner, info.st_size))
            else:
                self.not_own(rel, verdict, info.st_size)
        elif group == "files":
            self.files.append(FileRow(rel, kind, info.st_size, info.st_dev, info.st_ino,
                                      info.st_mtime_ns, path))
        elif group == "left_out":
            self.leave(rel, kind, info)
            if verdict is not OWN:
                self.open.append(OpenRow(verdict.reason, rel, verdict.detail))
        else:
            self.not_own(rel, verdict, info.st_size)

    def leftover(self, path) -> Optional[tuple]:
        """(kind, owner, verdict) of a copy or a file of the harness, or None. A copy belongs
        where the file it was made of belongs, and is nobody's record. With no such file beside
        it, it is `shared`: it may hold anyone's lines."""
        h, (folder, name) = harness(), os.path.split(path)
        at_top = folder == os.path.join(self.root, CONFIG)
        if at_top and name in (h.JOURNAL_NAME, h.LOCK_NAME):
            return ("harness-journal" if name == h.JOURNAL_NAME else "harness-lock"), "shared", OWN
        if at_top and HANDOFF_ARCHIVE.fullmatch(name):
            return "handoff-archive", "shared", OWN
        if not h._leftover(name):
            return None
        match = h._LEFTOVER_RE.fullmatch(name)
        reason = ("harness-temporary" if not match else
                  "harness-copy" if sweep().COPY.fullmatch(name) else "harness-set-aside")
        original = os.path.join(folder, match.group(1)) if match else None
        info = _lstat(original) if original else None
        if info is None or not stat.S_ISREG(info.st_mode) or h._leftover(match.group(1)):
            return reason, "shared", OWN
        _group, _kind, verdict = self.judge(original)
        if verdict.reason == "file-unreadable":
            return reason, "unknown", OWN
        return reason, self.head, verdict

    # -- the walk --------------------------------------------------------------- #

    def walk(self) -> None:
        self.tree(self.root)
        for folder, reason in dict.fromkeys(self.owned_folders()):
            info = _lstat(folder) if reason is None else None
            if reason == "owned-path-absent":            # nothing is there, so nothing is left out
                self.open.append(OpenRow(reason, folder, ""))
            elif reason:
                self.wait(reason, folder)
            elif info is None or stat.S_ISDIR(info.st_mode):
                self.tree(folder)
            elif not folder.startswith(self.root + os.sep):
                self.entry(folder, info)                 # a record may own a single file

    def owned_and_shared(self) -> list:
        """[(the path of an Organization record, an owned path of it, the link that makes it shared
        or "")] for each owned path of any record that is, holds or lies in the projects' `_config`
        folder. Every organization's record lies there, and so does what they all share, so whatever
        an owned path says of it is wrong. What counts is the place on disk: another spelling, or a
        link on the way, leads to the same one. What a link directly in `_config` leads to, and a
        record that lies behind a link, belong to it too: there the link is at fault, not the path."""
        config, inside = os.path.join(self.root, CONFIG), harness()._inside
        try:
            with os.scandir(config) as entries:
                shared = [config] + [entry.path for entry in entries if entry.is_symlink()]
        except OSError as exc:
            raise ListingError("records-unreadable") from exc
        shared += [os.path.join(self.root, record) for record, _state, _target in self.orgs.values()]
        places = shared
        shared = {config, *map(os.path.realpath, shared)}
        out = []
        for oid in sorted(self.orgs):
            for lexical, _head in self.rpo._owned_paths(self.cp, self.context.root, self.context.workspace_root,
                                                        {oid: self.orgs[oid]}, self.heads,
                                                        lambda p: Path(os.path.normpath(p))):
                if any(inside(Path(a), Path(b)) or inside(Path(b), Path(a))
                       for a in {str(lexical), os.path.realpath(lexical)} for b in shared):
                    out += [(self.rel(os.path.join(self.root, self.orgs[oid][0])), self.rel(lexical), link)
                            for link in self.links_to(str(lexical), places)]
        return out

    def links_to(self, owned, places) -> list:
        """The links in `_config` that make an owned path a shared one, or [""] when it is one by
        itself. `places` are the entries of `_config` that count, as they are called there."""
        inside, config = harness()._inside, places[0]

        def meets(*others) -> bool:
            return any(inside(Path(a), Path(b)) or inside(Path(b), Path(a))
                       for a in {owned, os.path.realpath(owned)} for b in others)
        if meets(config, os.path.realpath(config)):
            return [""]
        links = set()
        for place in places[1:]:
            if meets(os.path.realpath(place)):
                way = os.path.relpath(place, config).split(os.sep)
                steps = [os.path.join(config, *way[:n]) for n in range(1, len(way) + 1)]
                links |= {self.rel(step) for step in steps if os.path.islink(step)}
        return sorted(links) or [""]

    def owned_folders(self) -> list:
        """[(folder, None)] for each folder the chain's records own and the walk enters, else
        [(its workspace-relative path, why it is not entered)]."""
        out, inside = [], harness()._inside
        for oid in sorted(self.chain):
            # One record at a time, as the resolver reads them, and as the operator wrote them.
            for lexical in self.rpo._owned_paths(self.cp, self.context.root, self.context.workspace_root,
                                                 {oid: self.orgs[oid]}, self.heads,
                                                 lambda p: Path(os.path.normpath(p))):
                written = str(lexical[0])
                real, rel = Path(written).resolve(), self.rel(written)
                if not inside(real, Path(self.ws)):
                    out.append((rel, "owned-path-outside-workspace"))
                elif not real.exists():
                    out.append((rel, "owned-path-absent"))
                elif _through_a_link(written, self.ws) or any(
                        inside(real, p) or inside(p, real) for p in self.places):
                    out.append((rel, "owned-path-not-entered"))
                else:
                    out.append((str(self.context._place(written)), None))
        return out

    def tree(self, top) -> None:
        waiting = [top]
        while waiting:
            waiting += reversed(self.folder(waiting.pop()))

    def folder(self, path) -> list:
        """Every entry of one folder is handled, and its folders are returned. The folder is
        opened without following a link, so one that was swapped for a link meanwhile is not
        read as if it lay here."""
        rel = self.rel(path)
        try:
            handle = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except OSError as exc:
            gone = exc.errno in (errno.ENOENT, errno.ENOTDIR, errno.ELOOP)
            self.not_own(rel, self.unread(self.around(path), "changed-while-listing" if gone else "folder-unreadable"))
            return []
        try:
            info = os.fstat(handle)
            identity = info.st_dev, info.st_ino
            if identity in self.seen:
                return []
            self.seen.add(identity)
            if identity in self.platform:
                self.elsewhere.append(Elsewhere(None, rel, "platform", ""))
                return []
            names = sorted(os.listdir(handle), key=_bytes)
        except OSError:
            self.not_own(rel, self.unread(self.around(path), "folder-unreadable"))
            return []
        finally:
            os.close(handle)
        if not names and path != self.root and self.place(path, folder=True)[0] is OWN:
            self.empty.append(rel)
        inner = []
        gathers = path == os.path.join(self.root, CONFIG, DISPOSAL)
        for name in names:
            entry = os.path.join(path, name)
            try:
                info = os.lstat(entry)
            except OSError as exc:
                gone = exc.errno in (errno.ENOENT, errno.ENOTDIR)
                self.not_own(self.rel(entry), self.unread(self.around(entry), "changed-while-listing") if gone else
                             self.unread(self.around(entry, shut=path)))
                continue
            if not stat.S_ISDIR(info.st_mode) or name.casefold() == ".git":
                self.entry(entry, info)
            elif not (gathers and GATHERED.fullmatch(name)):
                inner.append(entry)
        return inner

    def entry(self, path, info) -> None:
        """Anything but a folder to enter, by its type first: only a regular file is opened. A
        record may name a file that the walk meets too, so each path is taken once. Two names of
        one file are two entries, unless they are one name in Unicode's two forms."""
        folder, name = os.path.split(path)
        spelled = self.entered.setdefault(unicodedata.normalize("NFC", path), {})
        if path in spelled or (info.st_dev, info.st_ino) in spelled.values():
            return
        spelled[path] = info.st_dev, info.st_ino
        if name.casefold() == ".git":
            reason = "git-data"
        elif stat.S_ISLNK(info.st_mode):
            reason = "symbolic-link"
        elif not stat.S_ISREG(info.st_mode):
            reason = "special-file"
        elif _os_metadata(name):
            reason = "os-metadata"
        else:
            return self.regular(path, info)
        verdict, _res = self.place(folder, folder=True)
        if verdict is OWN:
            self.leave(self.rel(path), reason, info)
        else:
            self.not_own(self.rel(path), verdict, None, "os-metadata" if reason == "os-metadata" else "")

    # -- entries of shared files, and copies outside the walk --------------------- #

    def roster(self) -> None:
        """Whose each roster entry is, by the protection generator's own rule. A row it reports
        on an entry is a doubt, so that entry waits. A line that is written in no way the export
        reads leaves a doubt on the lines around it too, so then the whole roster waits."""
        g = protection()
        try:
            path = g.resolve_paths(self.ws)[2]
            if _behind_a_dead_link(path):
                return self.wait("roster-unreadable", "roster:", "link-to-nothing")
            if not os.path.lexists(path):
                return
            if not os.path.isfile(path):                 # a pipe or a device is not opened: it could wait for ever
                raise g.InputFailure("roster")
            entries = g.read_roster(path)
            lines = path.read_bytes().decode("utf-8", errors="surrogateescape").split("\n")
            odd = _odd_roster_line(lines, entries)
            if odd:
                return self.wait("roster-unreadable", "roster:", f"line-{odd}")
            if not entries:
                return
            own = _own_reading(lines)[1]
            _n, heads, orgs, head_of = g.read_records_full(self.root)
            keys = g.read_person_keys(self.root)
        except (g.InputFailure, OSError) as exc:
            at = getattr(exc, "detail", None)            # the line and the field, when it is one value
            return self.wait("roster-unreadable", "roster:", f"line-{at[0]}" if at else getattr(exc, "cls", "") or "")
        for entry in entries:
            token = f"roster:{entry['person_id']}"
            owner, rows, unowned = g.roster_owner(entry, heads, orgs, head_of, keys)
            if owner is None:
                self.elsewhere.append(Elsewhere(None, token, "operator-entry", ""))
            elif unowned or rows:
                nobody = any(row.startswith("UNASSIGNED") for row in rows)
                self.wait("unassigned" if nobody else "unplaceable", token,
                          " ".join(sorted(row.split(" ")[0].lower() for row in rows)))
            elif owner != self.head:
                self.elsewhere.append(Elsewhere(None, token, "another-organization", f"owner={owner}"))
            else:
                self.parts.append(Part("people-roster", token, own[entry["line"]].part()))

    def trackers(self) -> None:
        """The operator config's trackers, by the reader and the scan the harness compares. Only
        five fields of a tracker leave the file, each written fresh."""
        if self.config_root is None:
            self.open.append(OpenRow("config-root-not-given", "", ""))
            return
        h, folder = harness(), Path(self.config_root)
        token = f"config:{h.CONFIG_FILE}"
        try:
            if not stat.S_ISREG(os.lstat(folder / h.CONFIG_FILE).st_mode):
                raise OSError
            line = _odd_tracker_heading((folder / h.CONFIG_FILE).read_bytes())
            if line:
                return self.wait("config-unreadable", token, f"line-{line}")
            rows = [row.split("\t") for row in h._TrackerConfig(self.context.root, folder).rows]
            copies = [name for name in sorted(os.listdir(folder), key=_bytes)
                      for match in [h._LEFTOVER_RE.fullmatch(name)]
                      if match and match.group(1) == h.CONFIG_FILE]
        except (OSError, h.HarnessStop):
            return self.wait("config-unreadable", token,
                             "link-to-nothing" if _behind_a_dead_link(folder / h.CONFIG_FILE) else "")
        for name in copies:
            self.leftovers.append(Leftover(0, f"config:{name}", "config-copy", "shared"))
        if any(len(row) != 5 for row in rows):
            return self.wait("config-unreadable", token, "a value holds a tab")
        for row in rows:
            here = f"{token}#{row[0]}"
            found, owner = self.cp.owner_key_disposition(row[4], self.orgs, self.heads)
            if found == "unkeyed":
                self.wait("tracker-unbound", here)
            elif found != "ok":
                self.wait("unplaceable", here, f"organization={found}")
            elif owner != self.head:
                self.elsewhere.append(Elsewhere(None, here, "another-organization", f"owner={owner}"))
            else:
                self.parts.append(Part("trackers", here, _tracker_block(row)))

    def memory(self) -> None:
        """The copies the harness left in the memory store. Only names are read there, and a
        note's name does not say whose it was."""
        if self.memory_root is None:
            self.open.append(OpenRow("memory-root-not-given", "", ""))
            return
        top = os.fspath(self.memory_root)
        if _lstat(os.path.join(top, harness().MEMORY_INDEX)) is None:
            self.open.append(OpenRow("memory-root-not-given", "", "link-to-nothing" if _behind_a_dead_link(top) else
                                     "that folder is no memory store"))
            return
        failed = []
        for here, _folders, names in os.walk(top, onerror=failed.append):
            for name in names:
                if harness()._LEFTOVER_RE.fullmatch(name):
                    rel = os.path.relpath(os.path.join(here, name), top)
                    self.leftovers.append(Leftover(0, f"memory:{rel}", "memory-copy", "unknown"))
        for exc in failed:
            self.wait("folder-unreadable", f"memory:{os.path.relpath(exc.filename or top, top)}")

    def state_folder(self, place, task) -> list:
        """The names of the folders and the links in a state folder. One that is there and cannot
        be read may hold this organization's, so it waits."""
        try:
            with os.scandir(os.path.join(place, task)) as entries:
                return sorted(e.name for e in entries if e.is_symlink() or e.is_dir(follow_symlinks=False))
        except (FileNotFoundError, NotADirectoryError):
            return []
        except OSError:
            self.wait("folder-unreadable", f"state:{task}")
            return []

    def platform_state(self) -> None:
        """What the platform keeps under this organization's name outside the projects folder: a
        task's own folder in the instance container, and the findings accepted in the sweep. No
        link is followed, so a task's folder that is one waits. `state_folders` holds the place that
        each container's name leads to. So a dead link is looked for on the way to the names: the
        folders the roster and the protection list can lie in, and the one a setting gives."""
        named = [path.parent for paths in self.leak_risk.values() for path in paths]
        named += [folder for folder in [os.environ.get("PMO_INSTANCE_PATH")] if folder]
        dead = {os.path.realpath(folder) for folder in named if _behind_a_dead_link(folder)}
        for _place in dead.intersection(self.state_folders):
            self.wait("folder-unreadable", "state:.", "link-to-nothing")
        roster = self.leak_risk["roster"][0]                                # the one in use, which has a row of its own
        roster = os.path.join(os.path.realpath(roster.parent), roster.name)
        for place in self.state_folders:
            if os.path.basename(place) == ".claude":
                continue
            for task in self.state_folder(place, "."):
                if os.path.islink(os.path.join(place, task)):
                    if not os.path.isfile(os.path.join(place, task)) and os.path.join(place, task) != roster:
                        to_nothing = _behind_a_dead_link(os.path.join(place, task))
                        self.wait("folder-unreadable", f"state:{task}", "link-to-nothing" if to_nothing else "is-a-link")
                    continue
                for name in self.state_folder(place, task):
                    if name in self.chain:
                        self.leftovers.append(Leftover(0, f"state:{task}/{name}", "task-state", self.head))
        self.accepted_findings()

    def sweep_home(self) -> Optional[str]:
        """The sweep's own folder, or None when nothing names it. The operator config can say where
        it is, so a config that is a pipe or a device leaves it unnamed."""
        roots = (self.config_root, os.environ.get("PMO_PLATFORM_CONFIG_ROOT")
                 or os.path.join(os.environ.get("HOME", ""), ".config", "pmo-platform"))
        configs = [os.path.join(root, harness().CONFIG_FILE) for root in roots if root]
        if any(os.path.exists(path) and not os.path.isfile(path) and not os.path.isdir(path) for path in configs):
            return None
        home = sweep().default_home(self.ws)
        return home

    def accepted_findings(self) -> None:
        """The findings accepted for this organization, in the sweep's own folder. Each file there
        has a name that only the key file can place. So the folder waits when it cannot be looked
        into, and the key file when there are findings that it does not place."""
        home = self.sweep_home()
        if home is None:
            self.wait("folder-unreadable", "state:organization-sweep", "not-named")
            return
        folder, key_file, key = os.path.basename(home), os.path.join(home, ".key"), b""
        try:
            names, why = os.listdir(home), ""
        except (FileNotFoundError, NotADirectoryError):
            if not _behind_a_dead_link(home):
                return                                   # the sweep has accepted nothing here
            names, why = None, "link-to-nothing"
        except OSError:
            names, why = None, ""
        if names is None:
            self.wait("folder-unreadable", f"state:{folder}", why)
            return
        accepted = any(name.endswith(".baseline") for name in names)
        try:
            if not stat.S_ISREG(os.stat(key_file).st_mode):
                raise OSError                            # to open a pipe would hold up the run
            key = Path(key_file).read_bytes()
            wrong = "not-32-bytes" if len(key) != 32 else None                         # the sweep refuses it
        except FileNotFoundError:
            wrong = ("link-to-nothing" if os.path.islink(key_file) else "missing") if accepted else None
        except OSError:
            wrong = ""
        if wrong is not None:
            self.wait("file-unreadable", f"state:{folder}/.key", wrong)
            return
        for oid in sorted(self.chain):
            name = f"{sweep().partition_id(key, oid)}.baseline"
            if name in names:
                self.leftovers.append(Leftover(0, f"state:{folder}/{name}", "accepted-findings", self.head))

    # -- the end ------------------------------------------------------------------ #

    def theirs(self) -> dict:
        """{path: organization} of each entry in doubt, or shared, that lies in a project of a closed
        or an archived organization other than this one, or in its folder outside any project, by
        the composer's naming_rule(). What lies
        in a folder inside such a project that another record lists is left out: two claim it, so
        every list names it until one of them gives it up."""
        if all(self.orgs[head][1] == "active" for head in self.heads.values()):
            return {}
        whose = self.cp.naming_rule(self.context.root, self.orgs, self.heads, *self.portfolios,
                                    self.context.workspace_root)

        def ended(place):
            return self.cp.ended_owner(*whose(place), self.orgs)
        found = {row.path: ended(Path(self.ws, row.path)) for row in (*self.open, *self.elsewhere, *self.leftovers)
                 if row.path and row.reason not in ("another-organization", ANOTHERS_UNREAD)}
        return {path: head for path, head in found.items() if head not in (None, self.head) and not any(
            owner != head and harness()._inside(Path(self.ws, path), Path(folder)) and ended(Path(folder).parent) == head
            for folder, owner in self.context.owned_paths)}

    def listing(self) -> Listing:
        self.walk()
        self.roster()
        self.trackers()
        self.memory()
        self.platform_state()
        if self.count == 1:
            self.open.append(OpenRow("ownership-not-checked", "", ""))
        self.open += [OpenRow("disposal-unfinished", "", f"run={run}")
                      for run in unfinished_disposals(self.root)]
        left_out, leftovers, elsewhere = _numbered(self.left_out, self.leftovers, self.elsewhere)
        return Listing(
            self.head, tuple(sorted(self.chain - {self.head})), self.orgs[self.head][1],
            self.count > 1, _by_path(self.files), left_out, _by_path(self.parts), leftovers,
            elsewhere, tuple(sorted(self.empty, key=_bytes)),
            tuple(sorted(self.open, key=lambda r: (_bytes(r.path), OPEN_REASONS.index(r.reason), r.detail))),
            self.rel(os.path.join(self.root, self.orgs[self.head][0])), self.root, self.ws,
            tuple(self.rel(os.path.join(self.root, self.orgs[oid][0])) for oid in sorted(self.chain - {self.head})),
            self.config_root, self.memory_root, self.theirs())


def _by_path(rows) -> tuple:
    return tuple(sorted(rows, key=lambda row: _bytes(row.path)))


def _numbered(left_out, leftovers, elsewhere) -> tuple:
    """Every entry left out gets a number, from 1 and with no gap: this organization's own
    first, then one reason after another, and by path within a reason. A platform place is
    counted and not numbered: nothing in it was listed."""
    own = tuple(row._replace(number=n) for n, row in enumerate(_by_path(left_out), 1))
    rest = sorted(leftovers + elsewhere, key=lambda r: (ELSEWHERE_ORDER.index(r.reason), _bytes(r.path)))
    rest = [row if row.reason == "platform" else
            row._replace(number=n, path="" if row.reason == "private-list" else row.path)
            for n, row in enumerate(rest, len(own) + 1)]
    return (own, _by_path([r for r in rest if isinstance(r, Leftover)]),
            tuple(r for r in rest if isinstance(r, Elsewhere)))


def _lstat(path):
    try:
        return os.lstat(path)
    except OSError:
        return None


def _stat(path):
    try:
        return os.stat(path)
    except OSError:
        return None


def _same_file(a, b) -> bool:
    return (a.st_dev, a.st_ino, a.st_size, a.st_mtime_ns, stat.S_IFMT(a.st_mode)) == (
        b.st_dev, b.st_ino, b.st_size, b.st_mtime_ns, stat.S_IFMT(b.st_mode))


def _folders(place) -> list:
    """The names of the folders directly in `place`, links left out."""
    try:
        return sorted(e.name for e in os.scandir(place) if e.is_dir(follow_symlinks=False))
    except OSError:
        return []


def _behind_a_dead_link(path) -> bool:
    """Whether a `path` that is not there is missing because a link on the way leads to nothing."""
    while path and not os.path.lexists(path):            # a relative one ends at ""
        path = os.path.dirname(path)
    return os.path.islink(path) and not os.path.exists(path)


def _through_a_link(path, top) -> bool:
    """Whether a part of `path` below `top` is a link."""
    while len(path) > len(top):
        if os.path.islink(path):
            return True
        path = os.path.dirname(path)
    return False


# What one line of a roster may hold. A text ends before `: ` and before ` #`.
WORD = r"[A-Za-z0-9][A-Za-z0-9._-]*"
QUOTED = r"""(?:"(?:[^"\\]|\\.)*"|'(?:[^']|'')*')"""
TEXT = r"""(?:[^\s\-?:,\[\]{}#&*!|>'"%@`]|[-?:](?=\S))(?:(?!:(?:[ \t]|$)|[ \t]#).)*"""
LINE_DASH = re.compile(r"-(?: +|$)")
LINE_KEY = re.compile(rf"""("[^"\\]*"|'[^']*'|{TEXT})[ \t]*:(?=[ \t]|$)[ \t]*""")
LINE_VALUE = re.compile(rf"{QUOTED}|{TEXT}|([|>](?:[1-9][+-]?|[+-][1-9]?)?)")                 # 1: a block of text follows
LINE_END = re.compile(r"[ \t]*(?:$|(?<=[ \t])#)")
IN_BRACKETS = re.compile(
    rf"""[ \t]*(?:([\[{{])|([\]}}])|,|:(?=[ \t,\[\]{{}}"']|$)|{QUOTED}|"""
    r"""(?:[^\s\-?:,\[\]{}#&*!|>'"%@`]|[-:](?=[^\s,\[\]{}]))(?:(?![,\[\]{}]|:(?:[ \t,\[\]{}]|$)|[ \t]#).)*)""")
NO_TEXT = re.compile("[\r\x85\u2028\u2029\ufeff]")               # another line end, or a file's start

ROSTER_ENTRY = re.compile(rf" *- +(person_id):[ \t]+({WORD})")                               # the line that opens an entry
ROSTER_ID = re.compile(r"""(?:^|[{\[,])[\s-]*["']?person_id["']?\s*:""")                      # in a block of text
PERSON_ID = re.compile(r"""\bperson_id["']?[ \t]*:""")
IN_QUOTES = re.compile(rf"(?<!\w)(?:({QUOTED}[ \t]*:)|{QUOTED})")                             # 1: this one is a key
OWN_KEY = re.compile(r"""[\w$"']""")                                                         # how a key of the file's own begins
ROSTER_FIELD = re.compile(r"\w[\w .-]*")
HINT = "owner_org_hint"
ROSTER_HINT = re.compile(
    rf""" *{HINT}:(?:[ \t]+(?:({WORD})|\{{[ \t]*value:(?:[ \t]+(?:({WORD})|"({WORD}|\[[A-Z0-9_]+\]|)"))?[ \t]*"""
    r"""(?:,[ \t]*(?!value:)\w[\w-]*:(?:[ \t]+(?:"[^"\\]*"|'[^']*'|"""                            # what else it holds
    r"""\w(?:[^,\[\]{}"'#:]*[^\s,\[\]{}"'#:])?))?[ \t]*)*\}))?""")


class RosterLine(NamedTuple):
    indent: int
    item: bool                                           # it begins with a dash
    key: str                                             # as it is written, or ""
    value: str
    text: str                                            # the whole line without its comment
    block: Optional[int]                                 # the lines below it that lie deeper than this are text


@dataclasses.dataclass
class RosterEntry:
    id: str
    text: list                                           # its lines, without comments
    hint: str = ""                                       # "" when it says nothing
    hint_line: Optional[int] = None
    said: int = 1                                        # how many of its lines there are up to the last that says something

    def part(self) -> str:
        """The entry as a bundle holds it. Each value says what it says in the roster."""
        return "\n".join(self.text[:self.said]) + "\n"


def _closed_at(line, at) -> Optional[int]:
    """The end of what is in brackets or braces from `at` on, or None when this line does not
    close it."""
    opened = ""
    while True:
        m = IN_BRACKETS.match(line, at)
        if not m:
            return None
        at = m.end()
        if m.group(1):
            opened += m.group(1)
        elif m.group(2):
            if opened[-1] + m.group(2) not in ("[]", "{}"):
                return None
            opened = opened[:-1]
            if not opened:
                return at


def _roster_line(line) -> Optional[RosterLine]:
    """What one line says, or None when no line of a roster is written so. It may hold dashes, a
    key and a value, in this order. The value is a text, a text in quotes, a list in brackets, a
    mapping in braces, or the sign that a block of text follows. What a line opens, it closes."""
    indent = at = len(line) - len(line.lstrip(" "))
    column = None
    dash = LINE_DASH.match(line, at)
    while dash:
        column, at = at, dash.end()
        dash = LINE_DASH.match(line, at)
    item, key = column is not None, LINE_KEY.match(line, at)
    if key:
        column, at = at, key.end()
    value = LINE_VALUE.match(line, at)
    end = _closed_at(line, at) if line.startswith(("[", "{"), at) else value.end() if value else at
    block = value is not None and value.group(1) is not None
    if end is None or not LINE_END.match(line, end) or block and column is None:
        return None
    return RosterLine(indent, item, key.group(1).rstrip(" \t") if key else "",
                      line[at:end], line[:end].rstrip(" \t"), column if block else None)


def _names_a_person(text) -> bool:
    """Whether a line has a `person_id` with a value, which only the first line of an entry may. In
    quotes the word is text, unless it is a key."""
    return bool(PERSON_ID.search(IN_QUOTES.sub(r"\1", text)))


def _own_reading(lines) -> tuple:
    """(the number of the first line that keeps the roster from being one `people:` list, or None;
    {the line an entry opens on: the RosterEntry}). An entry opens with its `person_id`, one plain
    word, and holds no other id. Its fields begin below that id, each with a plain key and each
    once: where one comes again, the line that opens the next entry may be gone. One of them may be
    the hint: `<id>`, or `{ value: <id>, … }`, and its name stands nowhere else in the file. No
    further line goes on with the id or the hint. Another key of the file's own begins with a
    letter, a digit, `_`, `$` or a quote, and does not end in `person_id`: that is an entry without
    its dash, or one that ran into the text before it. Below one that has a value on its line, only
    a text may go on, or it is a field that lost its place, with the fields and entries after it.
    The file is one document, its lines end as text files' lines do, and what its comments say
    counts for nothing."""
    entries, entry, block = {}, None, None
    first = people = None                                # the first line that says anything, and the list's own line
    inside = empty = ended = whole = False               # `whole`: nothing may go on with the line before
    margin = field = None                                # where the list's items begin, and an item's fields
    named = set()                                        # the fields this entry has so far
    valued = False                                       # the last key of the file's own has a value on its line
    keeps = comment = False                              # the block of text keeps the blank lines at its end; a comment was last
    for n, line in enumerate(lines, 1):
        if n == len(lines) and not line:                 # the end of the last line is no line
            break
        line = line[1:] if n == 1 and line.startswith("\ufeff") else line
        line = line[:-1] if line.endswith("\r") else line
        bare = line.strip(" \t")
        if NO_TEXT.search(line):
            return n, entries
        if block is not None and (not bare or len(line) - len(line.lstrip(" ")) > block):
            if HINT in line or inside and ROSTER_ID.search(line):
                return n, entries
            if inside:
                entry.text.append(line)
                if keeps or len(line) > block + 1:       # a shorter line of blanks at a block's end is no text
                    entry.said = len(entry.text)
            continue
        block = None
        if not bare or bare.startswith("#"):
            comment = comment or bool(bare)
            if entry and not comment:                    # it may stand inside a value, which a comment ends
                entry.text.append("")
            continue
        read = _roster_line(line)
        if read is None:
            return n, entries
        block, keeps, comment = read.block, "+" in read.value, False
        if read.text in ("---", "..."):
            ended = first is not None
            continue
        if ended or first is None and (read.indent or read.item):
            return n, entries
        first = first or n
        hint = None
        if not read.indent and not read.item:            # a key of the file's own
            inside = read.key in ("people", '"people"', "'people'")
            if not OWN_KEY.match(read.key) or _names_a_person(f"{read.key}:") or \
                    inside and (people or not re.fullmatch(r"(?:\[[ \t]*\])?", read.value)):
                return n, entries
            if inside:
                people, empty = n, bool(read.value)
            valued = bool(read.value)
        elif inside and margin in (None, read.indent):   # an entry
            opens = ROSTER_ENTRY.fullmatch(read.text)
            if not opens or empty:
                return n, entries
            margin, field, whole, named = read.indent, opens.start(1), True, set()
            entry = entries[n] = RosterEntry(opens.group(2), [read.text])
        elif inside:
            own = read.indent == field and not read.item             # a field of the entry, or what belongs to one
            if read.indent < field or whole and not own or own and not ROSTER_FIELD.fullmatch(read.key) or \
                    own and read.key in named or _names_a_person(read.text):
                return n, entries
            if own:
                named.add(read.key)
            entry.text.append(read.text)
            entry.said = len(entry.text)
            hint = ROSTER_HINT.fullmatch(read.text) if own else None
            whole = hint is not None
            if hint:
                said = hint.group(1) or hint.group(2) or hint.group(3) or ""
                entry.hint, entry.hint_line = "" if said == "unknown" or said.startswith("[") else said, n
        elif valued and (read.key or not read.indent):
            return n, entries
        if HINT in read.text and not hint:
            return n, entries
    return None if people else first, entries


# A line that begins the heading of a tracker, however it is spelled, and one that the tracker
# reader takes for a whole heading. `["trackers", 1],` is a value in a list over several lines.
_TRACKERS_BEGIN = re.compile(r"""\ufeff?[ \t]*\[+[ \t]*(?:trackers(?![\w-])|(["'])trackers\1[ \t]*\.)""")
_TRACKERS_WHOLE = re.compile(r"[ \t]*\[trackers(?:\.[^\]]+)?\][ \t\r]*(?:#.*)?")


def _odd_tracker_heading(data) -> int:
    """The number of the first line that begins a `[trackers` heading and is no whole one, or 0.
    The reader passes over such a line, and over the tracker below it, without a word."""
    return next((n for n, line in enumerate(data.decode("utf-8", errors="surrogateescape").split("\n"), 1)
                 if _TRACKERS_BEGIN.match(line) and not _TRACKERS_WHOLE.fullmatch(line)), 0)


def _odd_roster_line(lines, entries) -> Optional[int]:
    """The number of the first line on which the roster is no plain list of people, or on which
    the export's own reading differs from the `entries` it was given: in who has an entry, or in
    what a hint says. None when there is no such line."""
    odd, own = _own_reading(lines)
    if odd:
        return odd
    given = {entry["line"]: entry for entry in entries}
    for n in sorted({*own, *given}):
        if n not in own or n not in given or own[n].id != given[n]["person_id"]:
            return n
        if own[n].hint != given[n]["hint"]:
            return own[n].hint_line or given[n]["hint_line"]
    return None


def _without_comment(line) -> str:
    """The line without a trailing `# …`. A `#` inside quotes, or one no blank stands before, is
    text. A quote opens only where a value can begin."""
    quote, skip = "", False
    for n, c in enumerate(line):
        before = line[n - 1] if n else " "
        if skip:
            skip = False
        elif quote:
            skip = c == "\\" and quote == '"'
            quote = "" if c == quote else quote
        elif c in "\"'" and (before.isspace() or before in "{[,:"):
            quote = c
        elif c == "#" and before.isspace():
            return line[:n].rstrip()
    return line.rstrip()


def _tracker_block(row) -> str:
    fields = ("id", "platform", "identifier", "scope", "organization")
    header = row[0] if re.fullmatch(r"[A-Za-z0-9_-]+", row[0]) else json.dumps(row[0])
    return f"[trackers.{header}]\n" + "".join(
        f"{field} = {json.dumps(value)}\n" for field, value in zip(fields, row))


@contextlib.contextmanager
def _records(root, workspace_root):
    """One run context over the two roots as given, and every way the records fail as a set."""
    rpo = resolver()
    try:
        with rpo.run_context(root=root, workspace_root=workspace_root) as context:
            yield context
    except (rpo.ResolverConfigError, rpo.ResolverPathError) as exc:
        wrong = exc.args and exc.args[0] in ("usage", "path")
        raise ListingError("usage" if wrong else "records-unreadable") from exc
    except (rpo._composer().PortfolioScopeError, sweep().SweepError) as exc:
        raise ListingError("records-unreadable") from exc


def _nothing_half_done(root) -> None:
    """Between a move's two acts the record belongs to no organization, so any listing would
    leave it out. The harness says what is half done, and what ends it. After a run that was
    interrupted a record can name no owner, or already the new one, until that run is rolled
    back; so every such run stops the listing, whatever it was about."""
    h = harness()
    try:
        interrupted, opened = h._interrupted(root), h.open_move(root)
    except (OSError, ValueError, KeyError, h.HarnessStop) as exc:
        raise ListingError("journal-unreadable") from exc
    if interrupted:
        raise ListingError("harness-interrupted", [f"  interrupted run:  {run}" for run in interrupted])
    if opened is not None:
        raise ListingError("half-done-move", opened.lines)


def organization_listing(organization_id, *, root, workspace_root, config_root=None,
                         memory_root=None) -> Listing:
    """Everything of one organization, in any state, and everything that is not. It writes
    nothing, takes no lock and prints nothing. It raises ListingError when the records cannot be
    read as a set, when a move between two organizations is half done, when a harness run was
    interrupted, when a record owns what all organizations share, or when one organization is
    counted and there may be another; it never returns a part of a listing.

    `files`, `left_out`, `parts` and `leftovers` are this organization's (or, of `leftovers`,
    shared); `elsewhere` holds every other entry, other organizations' paths included; `open`
    is what waits for the operator. An entry in doubt is never in `files` or `left_out`, but
    for an own file that cannot be read, which is in `left_out` and waits too."""
    asked = os.fspath(root), os.fspath(workspace_root)
    with _records(*asked) as context:
        if harness().in_platform_repository(context.root):
            raise ListingError("usage")
        _nothing_half_done(context.root)
        lister = _Lister(organization_id, context, asked, config_root, memory_root)
        if lister.count == 1:
            answer = sweep().ask_run_resolver(context.root)[0]
            if sweep().may_hold_another(context.root, context.workspace_root, answer):
                raise ListingError("records-unreadable")
        shared = lister.owned_and_shared() if lister.count > 1 else []
        if shared:
            raise ListingError("owned-path-shared", [
                f"  {record} owns:  {path}" + (f"  (shared through the link {link})" if link else "")
                for record, path, link in shared])
        return lister.listing()


# --------------------------------------------------------------------------- #
# The rule the organization's own records set.
# --------------------------------------------------------------------------- #

NOT_ALLOWED = re.compile(r"""export_rule["']?\s*:[\s>|+\-\["']*not-allowed(?![\w-])""")
RULE_LINE = re.compile(r"""([ \t]+)["']?export_rule["']?[ \t]*:(.*)""")
RULE_INLINE = re.compile(r"""[{,]\s*["']?export_rule["']?\s*:([^,{}\[\]]*)""")


def export_rule(data) -> str:
    """What the record in `data` says of an export: `none-set`, one of RULES, or `unrecognized`
    for anything else. It reads the lines of the `policy` block itself, because the shared block
    reader loses a value beside a list, and lets the last of two equal keys win. A `not-allowed`
    anywhere in the block counts, and `none-set` holds only when nothing there looks like the
    field at all."""
    h = harness()
    try:
        lines, sound = h._lines(data), True
        extent = h._extent(lines, h._fence(lines), "policy")
        block = lines[extent[0]:extent[1]] if extent else []
    except (h.WriterRefusal, TypeError):
        block, sound = data.splitlines(), False
    block = [_without_comment(line.decode("utf-8", errors="replace").rstrip("\r\n")) for line in block]
    text, inner = "\n".join(block), [line for line in block[1:] if line.strip()]
    if NOT_ALLOWED.search(text):
        return "not-allowed"
    if not sound:
        return "unrecognized"
    if not block:
        return "none-set"
    value = block[0].split(":", 1)[1].strip()
    mapping = (value.startswith("{") and value.endswith("}") and not inner) or (
        not value and not (inner and inner[0].lstrip().startswith("-")))
    if "exportrule" not in re.sub(r"[^a-z]", "", text.casefold()):
        return "none-set" if mapping else "unrecognized"
    margin = re.match(r"[ \t]*", inner[0]).group() if inner else ""
    found = [m.group(2) for m in map(RULE_LINE.fullmatch, inner) if m and m.group(1) == margin]
    found += RULE_INLINE.findall(value)
    if not mapping or len(found) != 1 or text.count("export_rule") != 1:
        return "unrecognized"
    word = re.sub(r"""^(["'])(.*)\1$""", r"\2", found[0].strip())
    return word if word in RULES else "unrecognized"


def chain_rule(listing, copies=None) -> tuple:
    """(the rule of the organization's records together, whether it stands in a record that the
    current one replaced). A `not-allowed` in any of them is final. Otherwise the current record
    decides when it holds a rule, and the strictest of the others when it holds none. `copies`
    is {a record's path: the copy to read in its place}."""
    copies = copies or {}
    try:
        said = [export_rule((copies.get(path) or Path(listing.workspace_root, path)).read_bytes())
                for path in (listing.record, *listing.replaced_records)]
    except OSError as exc:                               # it was there when the files were listed
        raise _stopped("records-changed", RECORDS_CHANGED) from exc
    if "not-allowed" in said:
        return "not-allowed", said[0] != "not-allowed"
    if said[0] != "none-set":
        return said[0], False
    for rule in ("unrecognized", "approval-needed", "allowed"):
        if rule in said:
            return rule, True
    return "none-set", False


RECORDS_CHANGED = ("the records of this organization changed during this run: one came, went or was replaced. Nothing was "
                   "kept. Run the preview again.")
OLDER_RULE = "The rule stands in a record that this one replaced."
RULE_STOPS = {
    "not-allowed": ("rule-not-allowed",
                    "this organization's export_rule is not-allowed. Nothing was written."),
    "approval-needed": ("rule-approval", "this organization's export_rule needs an approval. "
                        'Give --approval "<who, and when>".'),
    "unrecognized": ("rule-unrecognized", "export_rule holds a value outside the list. Read the "
                     'record, then give --approval "<who, and when>".')}


# --------------------------------------------------------------------------- #
# The operator's list.
# --------------------------------------------------------------------------- #

def not_taken_counts(listing) -> dict:
    """{reason: how many entries that are not this organization's own were left out for it}."""
    counts = collections.Counter(row.reason for row in listing.elsewhere + listing.leftovers)
    return {reason: counts[reason] for reason in ELSEWHERE_ORDER
            if counts[reason] or reason in ALWAYS_COUNTED}


def list_rows(listing) -> list:
    """[(number, group, reason, path, size, detail)]: the entries left out by their numbers, then
    the files the bundle takes. What waits is in the group `open`. Another organization's entries,
    those in `listing.theirs` and private lists have a number and no path, so that a list sent by
    mistake shows nobody else's; platform places are one row with their count."""
    rows = [(r.number, "left_out", r.reason, r.path, r.size, "") for r in listing.left_out]
    waits = {(r.reason, r.path) for r in listing.open}
    places = 0
    for r in listing.elsewhere:
        if r.reason == "platform":
            places += 1
        elif r.reason in ("another-organization", ANOTHERS_UNREAD, "private-list"):
            rows.append((r.number, "elsewhere", r.reason, "", None, ""))
        else:
            group = "open" if (r.reason, r.path) in waits else "elsewhere"
            rows.append((r.number, group, r.reason, r.path, r.size, r.detail))
    rows += [(r.number, "leftovers", r.reason, r.path, r.size, f"owner={r.owner}") for r in listing.leftovers]
    rows.sort(key=lambda row: row[0])
    listed = {(r.reason, r.path) for r in listing.elsewhere}
    rows += [(None, "open", r.reason, r.path, None, r.detail) for r in listing.open
             if (r.reason, r.path) not in listed]
    rows += [(None, "files", r.kind, r.path, r.size, "") for r in listing.files]
    rows += [(None, "parts", r.name, r.path, None, "") for r in listing.parts]
    rows += [(None, "empty_folders", "", path, None, "") for path in listing.empty_folders]
    if places:
        rows.append((None, "elsewhere", "platform", "", None, f"places={places}"))
    return [(*row[:3], "", None, f"owner={listing.theirs[row[3]]}") if row[3] in listing.theirs else row
            for row in rows]


def list_bytes(listing) -> bytes:
    """The written list. Its first line holds 32 random bytes, so that the list's checksum in a
    manifest confirms no guess at a name in it. Its last line is the digest that --accept takes."""
    def cell(value) -> bytes:
        text = "" if value is None else str(value)
        return _bytes("".join("\\\\" if c == "\\" else "\\t" if c == "\t" else "\\n" if c == "\n" else
                              f"\\x{ord(c):02x}" if unicodedata.category(c) == "Cc" else c for c in text))

    lines = [(LIST_FORMAT, secrets.token_hex(32)), ("number", "group", "reason", "path", "bytes", "detail")]
    lines += list_rows(listing) + [("digest", listing_digest(listing))]
    return b"".join(b"\t".join(map(cell, line)) + b"\n" for line in lines)


@contextlib.contextmanager
def _new_file(path):
    """A new file, 0600, that is there only when the block ends well."""
    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(handle, "wb") as stream:
            yield stream
    except BaseException:
        os.unlink(path)
        raise


# --------------------------------------------------------------------------- #
# How a run ends early.
# --------------------------------------------------------------------------- #

class Ended(Exception):
    """A run that ends here: the exit code, the class token, the message, and more lines for the
    operator's terminal."""

    def __init__(self, code, cls, text, lines=()):
        super().__init__(cls)
        self.code, self.cls, self.text, self.lines = code, cls, text, tuple(lines)


def _refused(cls, text) -> Ended:
    return Ended(2, cls, text)


def _stopped(cls, text, lines=()) -> Ended:
    return Ended(1, cls, text, lines)


# --------------------------------------------------------------------------- #
# Where a list or a bundle may be written.
# --------------------------------------------------------------------------- #

TARGETS = {
    "target-exists": "something is already there under that name, or under its list's",
    "target-parent": "the folder it would lie in is not there",
    "target-in-repository": "it would lie in a git repository",
    "target-in-workspace": "it would lie in the workspace",
    "target-in-owned-path": "it would lie in a folder that an organization owns",
    "target-in-private-home": "it would lie in a private folder: the operator config's, the memory "
                              "store, or the roster's or the protection list's"}


def _target_refused(cls) -> Ended:
    return _refused(cls, f"{TARGETS[cls]}. Choose a new folder outside the workspace and outside every repository.")


PRIVATE_MARKS = ("MEMORY.md", "operator.toml", "platform-config.toml", CONFIG)
LIST_SUFFIX = ".list.tsv"


def target_refusal(target, *, root, workspace_root, config_root=None, memory_root=None,
                   beside=()) -> Optional[str]:
    """Why nothing may be written at `target`, as a class of TARGETS, or None. `beside` are the
    endings of what else is written next to it. Every "lies in" is judged on the folder's
    identity on disk, after links on the way to it are followed. A folder with the mark of a
    private one counts as one even when its option was left out."""
    folder, name = os.path.split(os.fspath(target).rstrip("/"))
    parent = Path(os.path.realpath(folder or "."))
    if name in ("", ".", "..") or any(os.path.lexists(parent / (name + end)) for end in ("", *beside)):
        return "target-exists"
    if not parent.is_dir():
        return "target-parent"
    inside = harness()._inside
    if protection().inside_git_work_tree(parent) or any(inside(parent, top) for top in harness()._repository_roots()):
        return "target-in-repository"
    with _records(os.fspath(root), os.fspath(workspace_root)) as context:
        if inside(parent, context.workspace_root):
            return "target-in-workspace"
        if any(inside(parent, owned) for owned, _head in context.owned_paths):
            return "target-in-owned-path"
        private = [p.parent for found in resolver()._leak_risk_paths(context.workspace_root).values() for p in found]
    private += [Path(p) for p in (config_root, memory_root) if p is not None]
    if any(inside(parent, p) for p in private) or any(
            os.path.lexists(above / mark) for above in (parent, *parent.parents) for mark in PRIVATE_MARKS):
        return "target-in-private-home"
    return None


# --------------------------------------------------------------------------- #
# The bundle.
# --------------------------------------------------------------------------- #

README_TEXT = """This folder is a copy of one organization's records, written by its platform's export tool.
The organization's id is {id}.

  files/          the files, under the paths they had
  parts/          entries taken out of files that several organizations share, when there are any
  manifest.json   what is here, and a number and a reason for every entry that was left out
  SHA256SUMS      a checksum for every other file

To check the copy you need only ordinary tools. Open a terminal in this folder.

1. Every line has to end in OK:

     shasum -a 256 -c SHA256SUMS            (on Linux: sha256sum -c SHA256SUMS)

2. The first number has to be one more than the second. If it is not, something was added:

     find . ! -type d ! -name .DS_Store ! -name '._*' | wc -l
     wc -l < SHA256SUMS

3. This is the seal. It has to equal the one you were sent by another route:

     shasum -a 256 SHA256SUMS               (on Linux: sha256sum SHA256SUMS)

A name that some disks cannot hold was changed: manifest.json gives such a file's own path as
"path" and its name here as "stored". A file marked "altered" is not the original, byte for byte.
Permissions and owners of the files are not kept. To ask about an entry that was left out, give
its number.
"""


NO_SPACE = "the target's disk has less free space than the files need."


class Copied(NamedTuple):
    """What a copy is a copy of."""
    sha256: str
    device: int
    inode: int
    size: int
    mtime: int


class Findings(NamedTuple):
    """What is wrong with a bundle. `system_files` is a note: macOS adds them by itself."""
    files: int
    bytes: int
    changed: int
    missing: int
    extra: int
    not_regular: int
    manifest: str                        # ok | changed
    seal: str                            # ok | differs | not-given
    system_files: int

    @property
    def clean(self) -> bool:
        return not (self.changed or self.missing or self.extra or self.not_regular) and (
            self.manifest == "ok" and self.seal != "differs")


class _Moved(Exception):
    """The file is not, or no longer, what it was."""


class _Gone(_Moved):
    """There is no regular file at its path."""


def _what(info) -> tuple:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def _chunks(handle, read):
    """The file's bytes from an open handle, which is closed at the end."""
    try:
        while True:
            chunk = read(handle, 1 << 20)
            if not chunk:
                return
            yield chunk
    finally:
        os.close(handle)


def _copy_once(entry, target, read) -> Copied:
    try:
        handle = os.open(entry.source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        if exc.errno in (errno.ENOENT, errno.ENOTDIR, errno.ELOOP):
            raise _Gone from exc
        raise
    keep = os.dup(handle)
    try:
        before = os.fstat(keep)
        if not stat.S_ISREG(before.st_mode):
            os.close(handle)
            raise _Gone
        digest, size = hashlib.sha256(), 0
        with _new_file(target) as out:
            for chunk in _chunks(handle, read):
                digest.update(chunk)
                size += len(chunk)
                out.write(chunk)
            if _what(os.fstat(keep)) != _what(before) or size != before.st_size:
                raise _Moved
    finally:
        os.close(keep)
    os.utime(target, ns=(before.st_mtime_ns, before.st_mtime_ns))
    return Copied(digest.hexdigest(), *_what(before))


def copy_file(entry, target, *, read=os.read) -> Copied:
    """Copy a listed file to the new file `target`, never through a link and never waiting for a
    special file. The file has to stay what it is until its last byte is read. If it does not, it
    is copied once more; a second change ends the run. What comes back says what was copied: the
    caller compares it with the row, because the file may have changed since it was listed."""
    for _attempt in range(2):
        try:
            return _copy_once(entry, target, read)
        except _Moved as exc:
            what = GONE if isinstance(exc, _Gone) else CHANGED_TWICE
        except OSError as exc:
            if exc.errno == errno.ENOSPC:
                raise _stopped("no-space", NO_SPACE) from exc
            if exc.filename is not None and os.fspath(exc.filename) == os.fspath(target):
                raise                                    # the bundle's side, not the source
            raise _stopped("file-unreadable", f"{sweep()._printable(entry.path)} cannot be opened. Nothing was "
                           "kept.") from exc
    raise _changed(entry.path, what)


CHANGED_TWICE = "changed twice while it was copied. Close what is writing to it and run again."
GONE = "was deleted, moved or replaced by something that is no file after it was listed. Preview again."
NOT_ITS = ("is no longer shown to be this organization's. Since it was listed it has changed, or a record that says whose "
           "it is has. Preview again, and look at what is there now.")


def _changed(path, what) -> Ended:
    return _stopped("changed-while-copying", f"{sweep()._printable(path)} {what} Nothing was kept.")


def _without_protection(data) -> Optional[bytes]:
    """The record without its `protection` block, or None when it has none. Whatever still looks
    like the field afterwards ends the run: those are the names an organization is known by."""
    h = harness()
    try:
        lines = h._lines(data)
        close = h._fence(lines)
        there = h._extent(lines, close, "protection") is not None
        data = h._write_block(data, "protection", "clear", None) if there else data
        lines = h._lines(data)
        if not any(re.match(rb"""\s*["']?protection["']?\s*:""", line) for line in lines[1:h._fence(lines)]):
            return data if there else None
    except (h.WriterRefusal, TypeError):
        pass
    raise _stopped("protection-unreadable", "the protection entries of an Organization record cannot be taken out. "
                   "Correct the record, or give --with-protection to copy it as it is. Nothing was kept.")


def _utc(ns) -> Optional[str]:
    try:
        when = datetime.datetime.fromtimestamp(ns // 10 ** 9, datetime.timezone.utc)
    except (OverflowError, ValueError, OSError):
        return None
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def _json(value) -> bytes:
    """UTF-8 with sorted keys. A byte of a name that is no UTF-8 becomes the JSON escape of what
    Python reads it as."""
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1) + "\n"
    return text.encode("utf-8", "backslashreplace")


def _manifest(listing, files, *, rule, approval, list_sha256) -> dict:
    """What the bundle says of itself. An entry that is not this organization's own has a number
    and a reason and nothing else; the listing's digest is not in it, because someone who knows
    most of the paths could test guesses at the rest against it."""
    not_own = [r for r in listing.elsewhere if r.reason != "platform"] + list(listing.leftovers)
    parts = collections.Counter(row.name for row in listing.parts)
    waits = collections.Counter(row.reason for row in listing.open)
    return {
        "format": BUNDLE_FORMAT,
        "organization": {"id": listing.organization_id, "replaced_ids": list(listing.replaced_ids),
                         "state": listing.state},
        "written_at": _utc(time.time_ns()),
        "ownership_checked": listing.ownership_checked,
        "export_rule": {"value": rule, "approval": approval},
        "files": files,
        "parts": [{"name": name, "items": parts[name]} for name in sorted(parts)],
        "left_out": [{"number": r.number, "path": r.path, "reason": r.reason} for r in listing.left_out],
        "not_taken": [{"number": r.number, "reason": r.reason} for r in sorted(not_own, key=lambda r: r.number)],
        "not_taken_counts": {"platform": 0, **not_taken_counts(listing)},
        "accepted_open": [{"reason": reason, "count": waits[reason]} for reason in sorted(waits)],
        "list_sha256": list_sha256,
        "empty_folders": list(listing.empty_folders)}


def _as_copied(listing, late) -> Listing:
    """The listing with the rows of the files in `late`, which changed after they were listed.
    Whose a file is can change while it is copied, also when the file itself does not. So
    everything is listed once more, and each file and part has to be this organization's still.
    A file in `late` has to be exactly as it was copied, too, and the organization's records
    have to be the same ones, because the rule stands in them."""
    again = organization_listing(listing.organization_id, root=listing.root, workspace_root=listing.workspace_root,
                                 config_root=listing.config_root, memory_root=listing.memory_root)
    files, parts = {row.path: row for row in again.files}, {row.path for row in again.parts}
    for path in (*late, *(row.path for row in listing.files if row.path not in late)):
        row = files.get(path)
        if row is None:
            raise _changed(path, NOT_ITS if os.path.lexists(os.path.join(listing.workspace_root, path)) else GONE)
        if path in late and (row.device, row.inode, row.size, row.mtime) != late[path][1:]:
            raise _changed(path, CHANGED_TWICE)
    for row in listing.parts:
        if row.path not in parts:
            raise _changed(row.path, NOT_ITS)
    if (again.record, again.replaced_records) != (listing.record, listing.replaced_records):
        raise _stopped("records-changed", RECORDS_CHANGED)
    return dataclasses.replace(listing, files=tuple(
        files[row.path] if row.path in late else row for row in listing.files))


def _copy_all(listing, folder, protection) -> tuple:
    """(the listing as copied, the manifest's file rows, {name in the bundle: checksum})."""
    stored, late = stored_names([row.path for row in listing.files]), {}
    sums, altered = {}, set()
    for row in listing.files:
        name = "files/" + stored[row.path]
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        copied = copy_file(row, target)
        sums[name] = copied.sha256
        if copied[1:] != (row.device, row.inode, row.size, row.mtime):
            late[row.path] = copied
        if row.kind == "organization-record" and not protection:
            data = _without_protection(target.read_bytes())
            if data is not None:
                target.write_bytes(data)
                os.utime(target, ns=(copied.mtime, copied.mtime))
                sums[name] = hashlib.sha256(data).hexdigest()
                altered.add(row.path)
    listing = _as_copied(listing, late)
    rows = []
    for row in listing.files:
        name = stored[row.path]
        rows.append({"path": row.path, "kind": row.kind, "bytes": (folder / "files" / name).stat().st_size,
                     "modified": _utc(row.mtime), **({"stored": name} if name != row.path else {}),
                     **({"altered": "protection-removed"} if row.path in altered else {})})
    return listing, rows, sums


def _unfinished(target) -> list:
    """The folders that runs to this target left when they were killed."""
    parent, name = os.path.split(target)
    return [n for n in os.listdir(parent) if re.fullmatch(re.escape(f".{name}.partial-") + "[0-9a-f]{6}", n)]


def write_bundle(listing, target, *, rule, approval=None, protection=False) -> str:
    """Write the bundle and the list beside it, and return its seal: the checksum of its list of
    checksums. Everything is made under other names and checked as a recipient would check it;
    the bundle's own name is there only when all of it is. A run that ends early leaves nothing."""
    folder, name = os.path.split(os.fspath(target).rstrip("/"))
    parent = Path(os.path.realpath(folder or "."))
    target, listed = parent / name, parent / (name + LIST_SUFFIX)
    if shutil.disk_usage(parent).free < sum(row.size for row in listing.files):
        raise _stopped("no-space", NO_SPACE)
    partial = parent / f".{name}.partial-{secrets.token_hex(3)}"
    partial_list = parent / (partial.name + LIST_SUFFIX)
    umask = os.umask(0o077)
    try:
        partial.mkdir()
        listing, rows, sums = _copy_all(listing, partial, protection)

        def put(name, data):
            (partial / name).parent.mkdir(exist_ok=True)
            with _new_file(partial / name) as out:
                out.write(data)
            sums[name] = hashlib.sha256(data).hexdigest()

        texts = {part: [row.text for row in listing.parts if row.name == part] for part in PART_FILES}
        if texts["people-roster"]:
            put(PART_FILES["people-roster"], _bytes("people:\n" + "".join(texts["people-roster"])))
        if texts["trackers"]:
            put(PART_FILES["trackers"], _bytes("\n".join(texts["trackers"])))
        data = list_bytes(listing)
        with _new_file(partial_list) as out:
            out.write(data)
        put(MANIFEST, _json(_manifest(listing, rows, rule=rule, approval=approval,
                                      list_sha256=hashlib.sha256(data).hexdigest())))
        put(README, README_TEXT.format(id=listing.organization_id).encode("utf-8"))
        data = b"".join(f"{sums[n]}  ".encode() + _bytes(n) + b"\n" for n in sorted(sums, key=_bytes))
        with _new_file(partial / SUMS) as out:           # last: without it nothing is a bundle
            out.write(data)
        seal = hashlib.sha256(data).hexdigest()
        findings = verify_bundle(partial, seal=seal)
        if not findings.clean:
            raise _verdict(findings)
        _look_at_the_lock(listing.root)
        copies = {row["path"]: partial / "files" / row.get("stored", row["path"]) for row in rows}
        if chain_rule(listing, copies)[0] != rule:
            raise _stopped("rule-changed", "export_rule changed while the files were copied. Nothing was kept. Run the "
                           "preview again.")
        if os.path.lexists(target) or os.path.lexists(listed):
            raise _target_refused("target-exists")
        os.rename(partial_list, listed)
        try:
            os.rename(partial, target)
        except BaseException:
            os.unlink(listed)
            raise
        return seal
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)
        with contextlib.suppress(FileNotFoundError):
            os.unlink(partial_list)
        raise
    finally:
        os.umask(umask)


def _checksums(data) -> tuple:
    """({name: checksum}, how many lines cannot be used). A name that leads out of the folder, one
    given twice and a line in another form cannot."""
    *lines, rest = data.split(b"\n")
    found, bad = {}, 1 if rest else 0
    for line in lines:
        m = re.fullmatch(rb"([0-9a-f]{64})  ([^\0]+)", line)
        name = os.fsdecode(m.group(2)) if m else ""
        if not m or name in found or any(part in ("", ".", "..") for part in name.split("/")):
            bad += 1
        else:
            found[name] = m.group(1).decode()
    return found, bad


def _checksum(path) -> tuple:
    """(checksum, size) of a regular file, or (None, 0) when it cannot be read as one."""
    digest, size = hashlib.sha256(), 0
    try:
        handle = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            os.close(handle)
            return None, 0
        for chunk in _chunks(handle, os.read):
            digest.update(chunk)
            size += len(chunk)
    except OSError:
        return None, 0
    return digest.hexdigest(), size


def _manifest_agrees(folder, listed) -> bool:
    """Whether the manifest names exactly the files the checksums name."""
    try:
        with open(folder / MANIFEST, "rb") as stream:
            manifest = json.loads(stream.read().decode("utf-8"))
        named = ["files/" + row.get("stored", row["path"]) for row in manifest["files"]]
        named += [PART_FILES[row["name"]] for row in manifest["parts"]] + [MANIFEST, README]
        return manifest["format"] == BUNDLE_FORMAT and sorted(named) == sorted(listed)
    except (OSError, ValueError, LookupError, TypeError, AttributeError):
        return False


def verify_bundle(folder, *, seal=None) -> Findings:
    """Check a bundle against its checksums, its manifest and, when it is given, its seal. Names
    are compared as they are first. What is then left over on both sides is compared again after
    Unicode normalization, one to one, because some disks store an accent in another form."""
    folder = Path(os.path.realpath(folder))
    try:
        handle = os.open(folder / SUMS, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        handle = None
    if handle is None or not stat.S_ISREG(os.fstat(handle).st_mode):
        if handle is not None:
            os.close(handle)
        raise _stopped("not-a-bundle", "there is no SHA256SUMS here, so this is not a finished bundle.")
    data = b"".join(_chunks(handle, os.read))
    sums, changed = _checksums(data)

    there, not_regular, system_files, unread = set(), 0, 0, []
    for here, folders, names in os.walk(folder, onerror=unread.append):
        for entry in names + [n for n in folders if os.path.islink(os.path.join(here, n))]:
            path = os.path.join(here, entry)
            name = os.path.relpath(path, folder)
            if not stat.S_ISREG(os.lstat(path).st_mode):
                not_regular += 1
                there.add(name)
            elif name not in sums and _os_metadata(entry):
                system_files += 1
            elif name != SUMS:
                there.add(name)
    not_regular += len(unread)

    where = {name: name for name in sums if name in there}
    left, over = [n for n in sums if n not in where], sorted(there - set(where))
    for name in left:
        same = [n for n in over if unicodedata.normalize("NFC", n) == unicodedata.normalize("NFC", name)]
        if same:
            where[name] = same[0]
            over.remove(same[0])
    size = 0
    for name, path in where.items():
        found, n = _checksum(folder / path)
        size += n
        changed += found != sums[name]
    extra = sum(1 for n in over if stat.S_ISREG(os.lstat(folder / n).st_mode))
    agrees = MANIFEST in where and _checksum(folder / MANIFEST)[0] == sums[MANIFEST] and _manifest_agrees(folder, sums)
    ours = "not-given" if seal is None else (
        "ok" if hashlib.sha256(data).hexdigest() == seal.strip().casefold() else "differs")
    return Findings(len(where), size, changed, len(sums) - len(where), extra, not_regular,
                    "ok" if agrees else "changed", ours, system_files)


def _verdict(findings) -> Ended:
    f = findings
    return _stopped("verify", f"changed={f.changed} missing={f.missing} extra={f.extra} not-regular={f.not_regular} "
                    f"manifest={f.manifest} seal={f.seal}. For names, run the commands in README.txt.")


# --------------------------------------------------------------------------- #
# The command line.
# --------------------------------------------------------------------------- #

NOT_THE_OPERATOR = {
    "agent-session": "an agent session never lists or copies an organization's files. This is a control, not an "
                     "error to work around: the operator runs the command in their own terminal, outside any "
                     "agent session.",
    "not-a-terminal": "listing or copying an organization's files needs a terminal on both stdin and stdout."}
NO_LISTING = {
    "usage": (2, "--root has to be the projects folder, in --workspace-root and outside the platform repository."),
    "unknown-organization": (2, "no Organization record under --root carries this id. Check the id, and that "
                                "--root is the projects folder."),
    "records-unreadable": (1, "the records under --root cannot be read as a set. Run the sweep; its report names "
                              "the reason."),
    "portfolio-record-damaged": (1, "a Portfolio record under --root is damaged, so nobody can say whose each "
                                    "project is. In the operator's own terminal the export's preview names each one "
                                    "that is this organization's. For the others run resolve-run-organization.py: it "
                                    "names the record, or the closed or archived organization whose export names it."),
    "owned-path-shared": (1, "an Organization record owns the projects' _config folder, a folder around it, "
                             "something in it, or what a link in it leads to. All organizations share that folder, "
                             "so nobody's files are listed. In the operator's own terminal, --list-to names the "
                             "record and the path, and the link if one is the cause. Correct owned_paths in that "
                             "record. But when a link is named, the owned path is right and stays: remove the link, "
                             "or put the file itself in the link's place."),
    "disposal-unreadable": (1, "the folder a disposal gathers files in cannot be read, so nobody can say whether "
                               "one stopped before its end."),
    "journal-unreadable": (1, "the migration harness's journal cannot be read, so nobody can say whether a move "
                              "between two organizations is half done, or whether a run was interrupted."),
    "harness-interrupted": (1, "a run of the migration harness was interrupted, so a record may not say whose it is. "
                               "Roll it back first: docs/organizations.md, \"One run at a time\", says how."),
    "half-done-move": (1, "a move between two organizations is half done, so its record belongs to neither. End it "
                          "first: in the operator's own terminal this command says how.")}


def _who_asks() -> Optional[str]:
    """None for the operator at their own terminal, else why not: the sweep's own test."""
    try:
        return sweep().operator_only()
    except sweep().Refused as exc:
        return exc.args[0]


def _operator_only() -> None:
    who = _who_asks()
    if who:
        raise _refused(who, NOT_THE_OPERATOR[who])


def _look_at_the_lock(root) -> None:
    if os.path.lexists(os.path.join(root, CONFIG, harness().LOCK_NAME)):
        raise _stopped("harness-running", "a migration-harness run holds its lock. Wait for it to end, or clear the "
                       "lock as the harness says.")


def _listed(args) -> tuple:
    """(the listing, the rule, whether an older record sets it). The harness's lock is looked at
    before and after, never taken."""
    _look_at_the_lock(args.root)
    listing = organization_listing(args.org, root=args.root, workspace_root=args.workspace_root,
                                   config_root=args.config_root, memory_root=args.memory_root)
    rule, older = chain_rule(listing)
    _look_at_the_lock(args.root)
    return listing, rule, older


def _check_target(args, target, beside=()) -> None:
    cls = target_refusal(target, root=args.root, workspace_root=args.workspace_root,
                         config_root=args.config_root, memory_root=args.memory_root, beside=beside)
    if cls:
        raise _target_refused(cls)


def _waiting(listing) -> str:
    n = len(listing.open)
    return f"{n} item waits." if n == 1 else f"{n} items wait."


def _how_to_accept(listing) -> str:
    return (f"{_waiting(listing)} Write the list with --list-to <file>, read it, then give --accept the digest on its "
            f"last line.")


def summary(listing, rule) -> list:
    """The preview: kinds, reasons, counts and sizes. Never a path, a name or a digest."""
    lines = [f"EXPORT  organization={listing.organization_id} state={listing.state} "
             f"ownership-checked={'yes' if listing.ownership_checked else 'no'} rule={rule}"]
    kinds = collections.defaultdict(list)
    for row in listing.files:
        kinds[row.kind].append(row.size)
    lines += [f"TAKE    kind={kind} files={len(kinds[kind])} bytes={sum(kinds[kind])}" for kind in sorted(kinds)]
    for word, field, rows in (("PART", "name", [r.name for r in listing.parts]),
                              ("LEFT", "reason", [r.reason for r in listing.left_out])):
        counts = collections.Counter(rows)
        lines += [f"{word}    {field}={value} {'items' if word == 'PART' else 'count'}={counts[value]}"
                  for value in sorted(counts)]
    copies = {r.reason for r in listing.leftovers}
    counts = not_taken_counts(listing)
    lines += [f"NOT     reason={reason} count={counts[reason]}" for reason in sorted(counts) if reason not in copies]
    lines += [f"COPY    reason={reason} count={counts[reason]}" for reason in sorted(copies)]
    waits = collections.Counter(row.reason for row in listing.open)
    return lines + [f"OPEN    reason={reason} count={waits[reason]}" for reason in sorted(waits)]


def preview(args) -> int:
    try:
        listing, rule, older = _listed(args)
    except ListingError as exc:
        if exc.cls != "owned-path-shared":
            raise
        raise ListingError(exc.cls) from exc             # a preview prints no path, to nobody
    print("\n".join(summary(listing, rule)))
    said = [RULE_STOPS[rule][1].replace(" Nothing was written.", "")] if rule in RULE_STOPS else []
    if older:
        said.append(OLDER_RULE)
    if said:
        print(f"RULE    {' '.join(said)}")
    if not listing.open:
        print("NEXT    nothing waits. --bundle needs no --accept.")
    elif _who_asks():
        print(f"NEXT    {_waiting(listing)} The operator writes and reads the list with --list-to, in their own "
              f"terminal, outside any agent session.")
    else:
        print(f"NEXT    {_how_to_accept(listing)}")
    return 1 if listing.open or rule in RULE_STOPS else 0


def write_list(args) -> int:
    _operator_only()
    _look_at_the_lock(args.root)
    _check_target(args, args.list_to)
    with _new_file(args.list_to) as out:
        listing, rule, _older = _listed(args)
        out.write(list_bytes(listing))
    print("\n".join(summary(listing, rule)))
    items = sum(len(getattr(listing, g)) for g in ("files", "left_out", "parts", "leftovers", "elsewhere"))
    print(f"LIST written items={items - not_taken_counts(listing).get('platform', 0)} open={len(listing.open)}")
    return 0


DISPOSAL_FIRST = (
    "a disposal stopped before its end. Its files lie in the projects config folder, under .disposal. Put them back "
    "first, in your own terminal: dispose-organization.py --put-back <run-id>, with --org from the folder's name. "
    "--accept does not cover this.")


def _may_be_written(args, listing, rule, older=False) -> None:
    """The records' own rule first, then a disposal that did not end, then what waits."""
    if rule == "not-allowed" or rule in RULE_STOPS and args.approval is None:
        cls, text = RULE_STOPS[rule]
        raise _stopped(cls, f"{text} {OLDER_RULE}" if older else text)
    if any(row.reason == "disposal-unfinished" for row in listing.open):
        raise _stopped("disposal-unfinished", DISPOSAL_FIRST)
    if args.accept is not None and args.accept != listing_digest(listing):
        raise _stopped("open-items", "the list changed since the one you accepted. " + (
            _how_to_accept(listing) if listing.open else "Nothing waits now, so --accept can be left out."))
    if listing.open and args.accept is None:
        raise _stopped("open-items", _how_to_accept(listing))


def bundle(args) -> int:
    _operator_only()
    _look_at_the_lock(args.root)
    _check_target(args, args.bundle, beside=(LIST_SUFFIX,))
    target = os.path.join(os.path.realpath(os.path.dirname(args.bundle.rstrip("/")) or "."),
                          os.path.basename(args.bundle.rstrip("/")))
    unfinished = len(_unfinished(target))
    if unfinished:
        print(f"NOTE    unfinished-folders={unfinished}: an earlier run to this target was killed. What it left lies "
              f"beside the target, under a name that begins with a dot. It is no bundle, and nothing removes it but you.")
    listing, rule, older = _listed(args)
    _may_be_written(args, listing, rule, older)
    seal = write_bundle(listing, target, rule=rule, approval=args.approval, protection=args.with_protection)
    names, _bad = _checksums(Path(target, SUMS).read_bytes())
    print("\n".join(summary(listing, rule)))
    print(f"BUNDLE  files={len(names)} bytes={sum(os.lstat(os.path.join(target, name)).st_size for name in names)}")
    print(f"SEAL    {seal}")
    return 0


def verify(args) -> int:
    findings = verify_bundle(args.verify, seal=args.seal)
    if not findings.clean:
        raise _verdict(findings)
    print(f"VERIFIED files={findings.files} bytes={findings.bytes} manifest=ok seal={findings.seal} "
          f"system-files={findings.system_files}")
    return 0


# --------------------------------------------------------------------------- #
# --self-test: what needs no workspace.
# --------------------------------------------------------------------------- #

def _borrowed() -> list:
    """Every name this file takes from a shipped tool that is no longer there. The names are read
    out of this file, so that a new one is covered without a list to keep."""
    composer = resolver()._composer()
    holders = {"sweep()": sweep(), "resolver()": resolver(), "rpo": resolver(), "harness()": harness(), "h": harness(),
               "protection()": protection(), "g": protection(), "cp": composer}
    source = Path(__file__).read_text(encoding="utf-8")
    found = set(re.findall(r"\b(sweep\(\)|resolver\(\)|harness\(\)|protection\(\)|rpo|h|g|cp)\.([A-Za-z_]\w+)", source))
    if len(found) < 40:
        return [f"only {len(found)} borrowed names were read out of this file"]
    return [f"{holder}.{name}" for holder, name in sorted(found) if not hasattr(holders[holder], name)]


def self_test(_args=None) -> int:
    def row(path, kind="project"):
        return FileRow(path, kind, 1, 1, 1, 1, "")

    def digest(files, groups=("files",)):
        return listing_digest(Listing("org-a", (), "active", True, tuple(files), (), (), (), (), (), (), "", "", ""), groups)

    def refuses(*argv) -> bool:
        try:
            _arguments(list(argv))
        except Ended as exc:
            return exc.cls == "usage"
        return False

    def names(*paths) -> list:
        stored = stored_names(paths)
        return [stored[p] for p in paths]

    record = "---\nentity_type: Organization\npolicy:\n  {}\n---\n"
    run = ("--org", "org-a", "--root", "r", "--workspace-root", "w")
    good, line = "a" * 64, ("a" * 64 + "  {}\n").format
    checks = (
        ("the shipped tools still have what is borrowed", _borrowed(), []),
        ("a clash of case", names("X", "X~2", "x"), ["X", "X~2", "x~3"]),
        ("a clash of accents", names("e\u0301", "\u00e9"), ["e\u0301", "\u00e9~2"]),
        ("a newline and a backslash", names("a\nb", "a\\b"), ["a_b", "a_b~2"]),
        ("the digest is one for one list", digest([row("a")]) == digest([row("a")]), True),
        ("the digest covers a path", digest([row("a")]) == digest([row("b")]), False),
        ("the digest covers a kind", digest([row("a")]) == digest([row("a", "home")]), False),
        ("the digest covers its groups", digest([], ("files",)) == digest([], ("files", "leftovers")), False),
        ("names that look secret", [n for n in ("w/.env", "w/a.PEM", "w/.git-credentials", "w/id_rsa") if not secret_looking(n)], []),
        ("names that do not", [n for n in ("w/.env.example", "w/id_rsa.pub", "w/notes.md") if secret_looking(n)], []),
        ("a list of checksums", _checksums(line("files/a b").encode()), ({"files/a b": good}, 0)),
        ("lines it cannot use", [_checksums(t.encode())[1] for t in (
            line("../a"), line("/a"), line("a") * 2, "x  a\n", line("a")[:-1])], [1, 1, 1, 1, 1]),
        ("no rule", export_rule(record.format("retention_days: 3").encode()), "none-set"),
        ("a rule beside a list", export_rule(record.format(
            "allowed_connector_ids:\n    - jira\n  export_rule: not-allowed").encode()), "not-allowed"),
        ("a rule given twice", export_rule(record.format(
            "export_rule: not-allowed\n  export_rule: allowed").encode()), "not-allowed"),
        ("a rule nobody knows", export_rule(record.format("export_rule: maybe").encode()), "unrecognized"),
        ("options that go together", [a for a in (
            run, run + ("--list-to", "f"), run + ("--bundle", "b", "--accept", good, "--approval", "A", "--with-protection"),
            ("--verify", "b", "--seal", good), ("--self-test",)) if refuses(*a)], []),
        ("options that do not", [a for a in (
            (), run[:4], run + ("--seal", good), run + ("--accept", good), run + ("--approval", "A"),
            run + ("--bundle", "b", "--list-to", "f"), run + ("--bundle", "b", "--accept", "short"),
            run + ("--bundle", "b", "--approval", "a\nb"), run + ("--verify", "b"), run + ("--self-test",),
            run + ("--bund", "b")) if not refuses(*a)], []))
    wrong = [(what, got, want) for what, got, want in checks if got != want]
    for what, got, want in wrong:
        print(f"FAIL {what}: got {got!r}, want {want!r}")
    print(f"self-test: {len(checks) - len(wrong)} of {len(checks)} passed")
    return 1 if wrong else 0


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        """argparse repeats what was typed after some of its messages; this never does."""
        kept = message if re.match(r"argument [^:]*: (expected|not allowed)|the following", message) else (
            message.split(":")[0])
        raise _refused("usage", f"{kept}.")


def _arguments(argv):
    p = _Parser(prog="export-organization.py", allow_abbrev=False,
                description="List one organization's records, and write them out as a bundle that can be checked.")
    p.add_argument("--org", metavar="ID", help="the organization's id, or one it replaced")
    p.add_argument("--root", metavar="PROJECTS", help="the projects folder")
    p.add_argument("--workspace-root", metavar="WS", help="the workspace folder")
    p.add_argument("--config-root", metavar="DIR", help="the operator config's folder")
    p.add_argument("--memory-root", metavar="DIR", help="the memory store")
    p.add_argument("--list-to", metavar="FILE", help="write the list of every entry, for the operator")
    p.add_argument("--bundle", metavar="NEW_FOLDER", help="write the bundle, for the operator")
    p.add_argument("--accept", metavar="DIGEST", help="the last line of the list you read, when something waits")
    p.add_argument("--approval", metavar="TEXT", help="who approved the export and when; it goes into the manifest")
    p.add_argument("--with-protection", action="store_true", help="keep the record's protection entries")
    p.add_argument("--verify", metavar="FOLDER", help="check a bundle")
    p.add_argument("--seal", metavar="HEX", help="the seal that was printed when the bundle was written")
    p.add_argument("--self-test", action="store_true", help="test what needs no workspace")
    args = p.parse_args(argv)

    def given(*names) -> list:
        return [f"--{name}" for name in names if getattr(args, name.replace("-", "_")) not in (None, False)]

    others = given("org", "root", "workspace-root", "config-root", "memory-root", "list-to", "bundle", "accept",
                   "approval", "with-protection")
    if args.self_test or args.verify is not None:
        alone = "--self-test" if args.self_test else "--verify"
        others += given("verify", "seal") if args.self_test else []
        if others:
            p.error(f"argument {alone}: not allowed with {', '.join(others)}")
        return args
    missing = [f"--{name}" for name in ("org", "root", "workspace-root")
               if getattr(args, name.replace("-", "_")) is None]
    if missing:
        p.error(f"the following arguments are required: {', '.join(missing)}")
    if args.list_to is not None and args.bundle is not None:
        p.error("argument --bundle: not allowed with --list-to")
    if args.seal is not None:
        p.error("argument --seal: not allowed without --verify")
    if args.bundle is None and given("accept", "approval", "with-protection"):
        p.error(f"argument {given('accept', 'approval', 'with-protection')[0]}: not allowed without --bundle")
    if args.accept is not None and not re.fullmatch("[0-9a-f]{64}", args.accept):
        p.error("argument --accept: expected the 64 characters on the list's last line")
    if args.approval is not None and not (
            args.approval.strip() and len(args.approval) <= 200 and args.approval.isprintable()):
        p.error("argument --approval: expected one line of 1 to 200 printable characters")
    return args


def main(argv=None) -> int:
    try:
        for stream in (sys.stdout, sys.stderr):
            stream.reconfigure(errors="backslashreplace")
        args = _arguments(argv)
        run = (self_test if args.self_test else verify if args.verify is not None else bundle if args.bundle is not None else
               write_list if args.list_to is not None else preview)
        return run(args)
    except Ended as exc:
        ended = exc
    except ListingError as exc:
        code, text = NO_LISTING[exc.cls]
        ended = Ended(code, exc.cls, text, exc.lines)
    except KeyboardInterrupt:
        ended = _stopped("interrupted", "stopped by hand. Nothing was kept.")
    except SystemExit as exc:                            # --help
        return exc.code if isinstance(exc.code, int) else 2
    except Exception:                                    # never a traceback: it would print paths
        ended = _stopped("internal", "")
    word = "EXPORT-REFUSED" if ended.code == 2 else "EXPORT-STOP"
    print(f"{word} class={ended.cls}" + (f": {ended.text}" if ended.text else ""), file=sys.stderr)
    if ended.lines and not _who_asks():
        print("\n".join(sweep()._printable(line) for line in ended.lines), file=sys.stderr)
    return ended.code


if __name__ == "__main__":
    sys.exit(main())
