#!/usr/bin/env python3
"""dispose-organization.py: moves one archived organization's files to the Trash.

AUTHORITY. ADR-245, Decision item 11: disposal is the operator's act alone. It lists every file
first, needs an explicit sign-off, and moves files to the Trash, never deletes them. The
operator's steps are in docs/organizations.md (Dispose of an organization).

IT CARRIES NO RULE OF ITS OWN ABOUT OWNERSHIP. export-organization.py lists what is one
organization's, and this tool says of each entry whether it moves, stays, or is a line the
operator edits. Where it reads a folder itself (the work tree of a `.git`, a leftover folder the
listing names) it counts and checks, and adds no entry of another owner.

WHAT STAYS. The Organization record, the Person that any Organization record names as its
operator, whatever nobody could read, and every record that says whose a staying file is: the
nearest PROJECT.md above it, the Portfolio records that one names, a `.git` with any staying file
in its work tree. Nothing outside the workspace moves, and nothing in the platform repository.

WHO SEES A NAME. A preview runs anywhere and prints kinds, reasons and counts. Names and the
digest that signs a disposal off are written by --list-to alone, into a new file outside the
workspace, and only for the operator at their own terminal.

A DISPOSAL. --dispose takes that digest and the organization's id typed at the prompt. Each file is
renamed into one folder below _config/.disposal, what stays is listed again, and the folder goes
to the Trash in one move, confirmed by where the system says it lies and by what it holds there. A
run that ends early puts every file it moved back, and no other; one that was killed, or whose
folder the operator took out of the Trash again, is put back by --put-back. The harness's journal
gets counts, and never a name.

NEVER A DELETION. This file holds no call that removes anything, a folder it made included, and
where no Trash can be confirmed it refuses. A disposal needs macOS.

EXIT CODES. 0: done, or there was nothing to do. 1: DISPOSE-STOP, it began and stopped, and the
message says where the files are. 2: DISPOSE-REFUSED, and no file has moved.
"""
import argparse
import collections
import contextlib
import ctypes
import dataclasses
import errno
import fcntl
import hashlib
import importlib.util
import os
import pwd
import re
import secrets
import signal
import stat
import subprocess
import sys
import termios
import unicodedata
import urllib.parse
from pathlib import Path
from typing import NamedTuple, Optional, Tuple

sys.dont_write_bytecode = True           # before the first shipped module is loaded

TOOLS = Path(__file__).resolve().parent
FORMAT = "pmo-organization-disposal/1"
LIST_FORMAT = "pmo-organization-disposal-list/1"
ARCHIVED = "archived"                    # the last of the harness's ORG_STATES
GROUPS = ("files", "left_out", "parts", "open", "leftovers")     # the listing's, all in the digest
MOVES, STAYS, YOURS = "moves", "stays", "yours"

# What happens to an entry the export leaves out, by the listing's reason. A reason that is in no
# table here has no outcome: the run ends before anything is done.
LEFT_OUT = {"symbolic-link": MOVES, "special-file": MOVES, "os-metadata": MOVES, "derived": MOVES,
            "secret-looking": MOVES, "git-data": MOVES, "file-unreadable": STAYS}
# An open reason that can hide a file or a line of this organization's stops a disposal.
STOPPING = {
    "ownership-not-checked": "add the second organization first",
    "changed-while-listing": "close what writes there",
    "project-owner-unclear": "write the project's portfolio_id, or its owner, in its PROJECT.md",
    "folder-unreadable": "make the folder readable, or put the folder itself in the place of a link. In "
                         "docs/organizations.md, step 4 of \"Export an organization\" says what to do for each path "
                         "and detail",
    "roster-unreadable": "repair the people roster, or the Person record, Organization record or exemption file that "
                         "stops the generator's preview. In docs/organizations.md, the part \"Person records that stop "
                         "a run\" says how to find a Person page that the preview does not name",
    "config-unreadable": "repair the operator config",
    "config-root-not-given": "give --config-root",
    "memory-root-not-given": "give --memory-root, the folder with MEMORY.md",
    "disposal-unfinished": "a disposal did not end: start this command again, and it says how to end that one"}
# The others stay where they are. The list names them, and the sign-off accepts that they stay.
STAYING = ("unclassified", "unplaceable", "unassigned", "file-unreadable", "owned-path-absent",
           "owned-path-outside-workspace", "owned-path-not-entered", "tracker-unbound")
DEFAULTED = "portfolio-default"          # this tool's own reason to stop
KEPT = ("organization-record", "operator-person", "file-unreadable", "git-kept", "linked-from-config", "says-whose")
TOLD = {                                 # what the list says behind a word of its own
    "linked-from-config": ": a link in the projects' _config folder leads there"}


class Ended(Exception):
    """A run that ends here: the exit code, the class token, the message, and more lines for the
    operator's own terminal."""

    def __init__(self, code, cls, text="", lines=()):
        super().__init__(cls)
        self.code, self.cls, self.text, self.lines = code, cls, text, tuple(lines)


class Asked(NamedTuple):
    organization_id: str
    root: str
    workspace_root: str
    config_root: Optional[str] = None
    memory_root: Optional[str] = None


class Seen(NamedTuple):
    """What an entry is on disk, read without following a link or opening a file."""
    type: str                            # file, link, special, git (a folder) or system
    device: int
    inode: int
    size: int
    mtime: int                           # nanoseconds
    more: tuple = ()                     # a link's target, a special file's type, a .git's count and size

    def bound(self, path) -> tuple:
        """What the digest holds of an entry that moves. The device is left out, because the
        system can number its disks differently after a restart. A system file is bound by its
        path alone: opening a folder writes it again."""
        if self.type == "system":
            return self.type, path
        return (self.type, path, self.inode) + (self.more or (self.size, self.mtime))


class Row(NamedTuple):
    """One entry of the list, and what happens to it."""
    group: str
    reason: str                          # the listing's kind or reason
    path: str                            # workspace-relative, or the listing's own word for it
    outcome: str
    why: str = ""                        # of what stays; or a note for the operator
    kept_for: str = ""                   # the entry it stays for
    need: str = ""                       # what kind of need keeps a `.git`
    size: Optional[int] = None
    seen: Optional[Seen] = None
    way: tuple = ()                      # (device, inode) of the workspace and of each folder that leads to it


@dataclasses.dataclass(frozen=True)
class Plan:
    asked: Asked
    listing: object
    organizations: int
    rows: Tuple[Row, ...]
    moves: Tuple[Row, ...]               # in the order they move
    stops: Tuple[Tuple[str, int], ...]   # (reason, how many): each stops a disposal
    dropped: int                         # names of people that would leave the protection
    digest: str
    known: tuple = ()                    # what _known() found before the listing
    folders: dict = dataclasses.field(default_factory=dict)      # {folder on the way to what moves: (device, inode)}
    rests: dict = dataclasses.field(default_factory=dict)        # what others lean on, as Facts.rests() has it


class Result(NamedTuple):
    """What a disposal did, with the lines for the operator's own terminal."""
    run_id: str = ""
    moved: int = 0
    lines: Tuple[str, ...] = ()


# --------------------------------------------------------------------------- #
# The shipped tools. All come through the export tool, so each is loaded once.
# --------------------------------------------------------------------------- #

_LOADED = {}


def export():
    if "export" not in _LOADED:
        name, path = "_dispose_export_organization", TOOLS / "export-organization.py"
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        _LOADED["export"] = module
    return _LOADED["export"]


def sweep():
    return export().sweep()


def resolver():
    return export().resolver()


def composer():
    return resolver()._composer()


def harness():
    return export().harness()


def protection():
    return export().protection()


# --------------------------------------------------------------------------- #
# What plan() has to know beside the listing.
# --------------------------------------------------------------------------- #

def look(path) -> Optional[Seen]:
    """What lies at `path` now, or None."""
    return _seen(path)


def _seen(path, folder=None) -> Optional[Seen]:
    """What lies at `path` now, or None. With an open `folder`, `path` is a name in it."""
    try:
        info = os.lstat(path, dir_fd=folder)
        kind, more = "file", ()
        if stat.S_ISLNK(info.st_mode):
            kind, more = "link", (os.readlink(path, dir_fd=folder),)
        elif stat.S_ISDIR(info.st_mode):
            kind, more = "git", _held(path, folder)
        elif not stat.S_ISREG(info.st_mode):
            kind, more = "special", (stat.S_IFMT(info.st_mode),)
        elif export()._os_metadata(os.path.basename(path)):
            kind = "system"
    except OSError:
        return None
    return Seen(kind, info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, more)


def _folders_to(ws, path) -> Optional[tuple]:
    """(device, inode) of the workspace and of each folder below it that leads to an entry, or
    None when one of them is a link or cannot be read."""
    out, here = [], str(ws)
    for part in path.split("/"):
        try:
            info = os.lstat(here)
        except OSError:
            return None
        if not stat.S_ISDIR(info.st_mode):
            return None
        out.append((info.st_dev, info.st_ino))
        here = os.path.join(here, part)
    return tuple(out)


def _held(path, folder=None) -> tuple:
    """(how many files a `.git` holds, their size). Raises OSError when a part cannot be read."""
    failed, count, size = [], 0, 0
    for _path, _folders, names, here in os.fwalk(path, onerror=failed.append, dir_fd=folder):
        for name in names:
            count, size = count + 1, size + os.lstat(name, dir_fd=here).st_size
    if failed:
        raise failed[0]
    return count, size


def _git_lines(path) -> list:
    """The lines of one of git's own small files, or [] when there is none. No git command is run,
    and what is no plain file is not opened: that raises OSError, as an unreadable file does."""
    try:
        if not stat.S_ISREG(os.stat(path).st_mode):
            raise OSError(errno.EINVAL, "no plain file")
        text = os.fsdecode(Path(path).read_bytes())
    except (FileNotFoundError, NotADirectoryError):
        return []
    lines = [line.rstrip("\r") for line in text.split("\n") if line.strip() and not line.startswith("#")]
    if any(line.startswith('"') for line in lines):
        raise OSError(errno.EINVAL, "a quoted path")
    return lines


def _histories(git) -> list:
    """A `.git` folder, and the history of each submodule in it, those of its linked work trees too.
    Raises OSError when a part cannot be read."""
    failed = []
    tops = [here for part in ("modules", "worktrees")
            for here, folders, names in os.walk(os.path.join(git, part), onerror=failed.append)
            if "HEAD" in names and "objects" in folders]
    for exc in failed:
        if not isinstance(exc, (FileNotFoundError, NotADirectoryError)):
            raise exc
    return [git, *tops]


SECTION = re.compile(r'\[\s*([A-Za-z0-9.-]+)\s*(?:"((?:[^"\\]|\\.)*)"\s*)?\]\s*(.*)')
SETTING = re.compile(r"([A-Za-z][A-Za-z0-9-]*)\s*(?:=\s*(.*))?")
ELSEWHERE = ("http", "https", "ssh", "git", "ftp", "ftps", "git+ssh", "ssh+git")       # addresses of other computers


def _settings(git) -> list:
    """(section, the name in its quotes, key, value) of each of a repository's own settings, read as
    text. A value in quotes, or with a backslash, is None. What only git can follow, such as an
    include or a value over two lines, raises OSError."""
    out = []
    for name in ("config", "config.worktree"):
        section = None
        for line in map(str.strip, _git_lines(os.path.join(git, name))):
            head = SECTION.fullmatch(line)
            if head:
                word, _dot, old = head[1].partition(".")
                section, line = (word.lower(), old if head[2] is None else head[2]), head[3]
            if not line or line[0] in "#;":
                continue
            pair = SETTING.fullmatch(line)
            if pair is None or section is None or section[0] in ("include", "includeif") or line.endswith("\\"):
                raise OSError(errno.EINVAL, "a setting that only git can follow")
            value = "true" if pair[2] is None else pair[2]
            out.append((*section, pair[1].lower(),
                        None if '"' in value or "\\" in value else re.split("[#;]", value)[0].strip()))
    return out


def _on_this_computer(address) -> list:
    """Where a repository that an address names lies, when that is on this computer: git looks in
    more than one place."""
    scheme, sep, path = address.partition("://")
    if scheme.lower() in ELSEWHERE if sep else re.match("[^/:]+:(?!:)", address):
        return []
    paths = {path, os.fsdecode(urllib.parse.unquote_to_bytes(os.fsencode(path)))} if sep else {address}
    if sep and scheme != "file" or not all(path.startswith("/") for path in paths):
        raise OSError(errno.EINVAL, "an address that is no whole path")
    out = []
    for place in [path.rstrip("/") + end for path in paths for end in ("/.git", "", ".git/.git", ".git")]:
        with contextlib.suppress(FileNotFoundError, NotADirectoryError):
            if not stat.S_ISDIR(os.stat(place).st_mode) or os.stat(os.path.join(place, "objects")):
                out.append(place)
    return out


def _left_out_history(git) -> list:
    """Where a repository gets the part of its history that it left out when it was cloned."""
    settings = _settings(git)
    remotes = {value for section, _name, key, value in settings if (section, key) == ("extensions", "partialclone")}
    remotes |= {name for section, name, key, value in settings if section == "remote" and (
        key == "partialclonefilter" or key == "promisor" and str(value).lower() not in ("false", "no", "off", "0", ""))}
    if os.path.lexists(os.path.join(git, "shallow")):    # and git does not note from which one
        fetched = {name for section, name, key, _value in settings if (section, key) == ("remote", "url")}
        if not fetched:
            raise OSError(errno.EINVAL, "a history that was cut short, and no address that it came from")
        remotes |= fetched
    out = []
    for remote in remotes:
        named = [value for section, name, key, value in settings if (section, name, key) == ("remote", remote, "url")]
        if not named or any(section == "url" for section, *_more in settings):
            raise OSError(errno.EINVAL, "a remote whose place is not plain")
        out += [place for address in named for place in _on_this_computer(address or "")]
    return out


class Facts:
    """What the disk says beside one listing. Read by plan() alone, and changed by nothing."""

    def __init__(self, listing):
        self.listing = listing
        self.root, self.ws = Path(listing.root), Path(listing.workspace_root)
        cp = composer()
        self.orgs = cp.discover_organization_records(self.root)
        self.heads = cp.organization_heads(self.orgs)
        self.portfolios = cp.discover_portfolio_records(self.root)
        self.repositories = harness()._repository_roots()
        self._projects, self._repository, self._ways, self._links, self._linked = {}, {}, {}, None, None

    def at(self, path) -> str:
        return os.path.join(self.ws, path)

    def way(self, path) -> Optional[tuple]:
        """The folders that lead to an entry, or None when one is a link: what lies behind it is not
        what the listing saw."""
        folder = os.path.dirname(path)
        if folder not in self._ways:
            self._ways[folder] = _folders_to(self.ws, path)
        return self._ways[folder]

    def linked_from_config(self, seen, way) -> bool:
        """Whether a link anywhere in the projects' `_config` leads to an entry: as its end, as a link
        on the way, as a `.git` it leads into, or as what lies below the folder it leads to."""
        if self._linked is None:
            self._linked = on_the_way, ends = set(), set()
            for link, (_text, end) in self.config_links().items():
                with contextlib.suppress(OSError):       # one that leads to nothing keeps what is on its way
                    _on_the_way(self.at(link), on_the_way)
                    ends.add(end)
        on_the_way, ends = self._linked
        return (seen.device, seen.inode) in on_the_way or bool(ends & set(way))

    def config_links(self) -> dict:
        """{each link in the projects' `_config`, at any depth: (its text, (device, inode) of what it
        leads to, or None)}. What a disposal gathers there is no part of it."""
        if self._links is None:
            self._links, config = {}, str(self.root / composer().CONFIG_DIRNAME)
            for here, folders, names in os.walk(config):
                if here == config:
                    folders[:] = [name for name in folders if name != export().DISPOSAL]
                for link in filter(os.path.islink, (os.path.join(here, name) for name in folders + names)):
                    with contextlib.suppress(OSError):   # one that is gone by now is no link there
                        text, end = os.readlink(link), None
                        with contextlib.suppress(OSError):
                            info = os.stat(link)
                            end = (info.st_dev, info.st_ino)
                        self._links[self.rel(link)] = (text, end)
        return self._links

    def rests(self, moves) -> dict:
        """What others lean on, and has to be the same after the moves: where each link in `_config`
        leads, and what each `.git` that does not move has its history in, when any `.git` moves."""
        moving = {row.path: row.seen.type for row in moves}
        out = {link: where for link, where in self.config_links().items() if link not in moving}
        if "git" in moving.values():
            out.update({git: self.leans_on(git) for git in self.git_entries() if git not in moving})
        return out

    def rel(self, path) -> str:
        return os.path.relpath(path, self.ws)

    def scalars(self, path) -> dict:
        """The frontmatter of a regular file. A pipe is never opened."""
        found = look(self.at(path))
        return resolver().read_frontmatter(Path(self.at(path)))[0] if found and found.type == "file" else {}

    def in_repository(self, path) -> bool:
        """Whether an entry lies in the platform repository, by the folders' identity on disk."""
        folder = os.path.dirname(self.at(path))
        if folder not in self._repository:
            self._repository[folder] = any(harness()._inside(Path(folder), top) for top in self.repositories)
        return self._repository[folder]

    def operators(self) -> set:
        """The Person records that a remaining Organization record names: all of those remain."""
        named = {(self.scalars(self.rel(self.root / rel)).get("operator_person_id") or "").strip()
                 for rel, _state, _target in self.orgs.values()} - {""}
        return {row.path for row in self.listing.files if row.kind == "person"
                and (self.scalars(row.path).get("person_id") or "").strip() in named}

    # -- what says whose a staying entry is --------------------------------------- #

    def project(self, path) -> Optional[str]:
        """The nearest PROJECT.md at or above an entry."""
        folder = os.path.dirname(self.at(path))
        if folder not in self._projects:
            found = composer()._own_project_record(Path(folder, "PROJECT.md"), self.root)
            self._projects[folder] = self.rel(found) if found else None
        return self._projects[folder]

    def portfolio_records(self, path, page=True) -> list:
        """The Portfolio records of the portfolio whose folder in _config/ an entry lies in, and
        of the one that a PROJECT.md, or a page outside every project, names."""
        ids, parts = set(), Path(os.path.relpath(self.at(path), self.root)).parts
        if len(parts) > 2 and parts[0] == composer().CONFIG_DIRNAME:
            ids.add(parts[1])
        if page and self.project(path) in (None, path):
            ids.add((self.scalars(path).get("portfolio_id") or "").strip())
        ids = {value.casefold() for value in ids}
        return [self.rel(self.root / rel) for rel, pid, _state in self.portfolios if pid.casefold() in ids]

    def work_tree(self, git) -> set:
        """Every entry in the work tree of a `.git`, but that one. A folder that cannot be read
        counts as an entry nobody has listed."""
        return self._entries(os.path.dirname(self.at(git))) - {git}

    def _entries(self, top) -> set:
        found = set()
        for here, folders, names in os.walk(top, onerror=lambda exc: found.add(str(exc.filename))):
            whole = [n for n in folders if n.casefold() == ".git" or os.path.islink(os.path.join(here, n))]
            folders[:] = [n for n in folders if n not in whole]
            found.update(self.rel(os.path.join(here, name)) for name in names + whole)
        return found

    def tree_elsewhere(self, git) -> set:
        """Every entry of a work tree that the settings of a `.git` folder, or of a submodule in it,
        name outside the folder that `.git` lies in. A folder outside the workspace, or one with no
        entry, counts itself. Settings that cannot be read are given by the `.git`'s own `config`."""
        out = set()
        try:
            own = os.stat(os.path.dirname(self.at(git)))
            for top in _histories(self.at(git)):
                for section, _name, key, value in _settings(top):
                    if (section, key) != ("core", "worktree"):
                        continue
                    if value is None:
                        raise OSError(errno.EINVAL, "a quoted path")
                    tree = os.path.realpath(os.path.join(top, value))
                    try:
                        around = [os.stat(here) for here in (tree, *map(str, Path(tree).parents))]
                    except (FileNotFoundError, NotADirectoryError):
                        continue                         # its folder is gone
                    if not any(os.path.samestat(own, here) for here in around):
                        rel = self.rel(tree)
                        out |= not rel.startswith("..") and self._entries(tree) or {rel}
        except OSError:
            out.add(f"{git}/config")
        return out - {git}

    def linked_trees(self, git) -> set:
        """The `.git` file of each work tree that is linked to a `.git` folder, or to the history of
        a submodule in it, and exists, wherever it lies. A link that cannot be read is given by
        its own place in that folder."""
        out, tops = set(), []
        try:
            tops = [os.path.join(top, "worktrees") for top in _histories(self.at(git))]
        except OSError:
            out.add(f"{git}/modules")
        for place in [os.path.join(top, name) for top in tops if os.path.isdir(top) for name in os.listdir(top)]:
            if not os.path.isdir(place):
                continue
            try:
                pointer = os.path.join(place, (_git_lines(os.path.join(place, "gitdir")) or [""])[0])
                tree = os.path.dirname(pointer)
                if tree == place:
                    raise OSError(errno.EINVAL, "names no work tree")
                if stat.S_ISDIR(os.stat(tree).st_mode):
                    out.add(self.rel(os.path.join(os.path.realpath(tree), os.path.basename(pointer))))
            except (FileNotFoundError, NotADirectoryError):
                if os.path.lexists(os.path.join(place, "locked")):       # its folder is on a disk that comes back
                    out.add(self.rel(place))
            except OSError:
                out.add(self.rel(place))
        return out

    def git_entries(self) -> list:
        """Every `.git` the listing walked, whoever's it is."""
        return sorted({row.path for group in ("left_out", "elsewhere", "open") for row in getattr(self.listing, group)
                       if os.path.basename(row.path).casefold() == ".git"})

    def leans_on(self, git) -> Optional[set]:
        """(device, inode) of each place a `.git` has its history in, and of the folders around it:
        what a file or a link of that name leads to, what it shares with other work trees, whose
        objects it or a submodule in it borrows, what it was cloned from when it left out a part of
        the history, and the same for each of those in turn. None when one cannot be read."""
        found, seen = set(), set()
        try:
            places = _histories(self.at(git))
            while places:
                place = os.path.realpath(places.pop())
                if place in seen:
                    continue
                seen.add(place)
                for here in (place, *map(str, Path(place).parents)):
                    with contextlib.suppress(FileNotFoundError, NotADirectoryError):
                        info = os.stat(here)
                        found.add((info.st_dev, info.st_ino))
                if os.path.isfile(place):
                    places += [os.path.join(os.path.dirname(place), line[len("gitdir:"):].lstrip())
                               for line in _git_lines(place) if line.startswith("gitdir:")]
                    continue
                places += [os.path.join(place, line) for name in ("commondir", "info/alternates")
                           for line in _git_lines(os.path.join(place, name))]
                places += _left_out_history(place)
                if os.path.lexists(os.path.join(place, "objects")):
                    places.append(os.path.join(place, "objects"))
        except OSError:
            return None
        return found

    def state_entries(self, token) -> tuple:
        """The entries of a folder the platform keeps under this organization's name, which the
        listing names as one row: ([their paths], whether a link has that name). The paths are
        None when it lies outside the workspace or cannot be read whole. No link is followed."""
        out, linked = [], False
        for place in sorted(sweep()._state_folders(self.ws, self.root)):
            top = os.path.join(place, token.split(":", 1)[1])
            if os.path.basename(place) == ".claude" or not os.path.isdir(top) or os.path.islink(top):
                linked = linked or os.path.islink(top)
                continue
            if not harness()._inside(Path(top), self.ws):
                return None, linked
            failed = []
            for here, folders, names in os.walk(top, onerror=failed.append):
                whole = [n for n in folders if n.casefold() == ".git" or os.path.islink(os.path.join(here, n))]
                folders[:] = [n for n in folders if n not in whole]
                out += [self.rel(os.path.join(here, name)) for name in names + whole]
            if failed:
                return None, linked
        return sorted(out, key=os.fsencode), linked

    # -- what would change for the others ------------------------------------------ #

    def reowned(self, moving) -> list:
        """The PROJECT.md files that stay, whoever's they are, and would have another owner once
        the Portfolio records in `moving` are gone: with one portfolio left active, a project that
        names none counts as that one's."""
        cp = composer()
        left = [row for row in self.portfolios if self.rel(self.root / row[0]) not in moving]
        if left == self.portfolios:
            return []
        keys = {len(records): cp.portfolio_owner_keys(self.root, records) for records in (self.portfolios, left)}

        def owner(record, records):
            return cp.project_organization(record, self.root, keys[len(records)], self.orgs, self.heads, strict=True,
                                           portfolio_id=cp.project_portfolio(record, self.root, records))[:2]
        out = []
        for here, folders, _names in os.walk(self.root):
            folders[:] = [n for n in folders if n.casefold() != ".git"
                          and not (n == export().DISPOSAL and here == str(self.root / cp.CONFIG_DIRNAME))]
            record = Path(here, "PROJECT.md")
            if here != str(self.root) and record.is_file() and self.rel(record) not in moving and \
                    owner(record, self.portfolios) != owner(record, left):
                out.append(self.rel(record))
        return out

    def roster(self, moving) -> tuple:
        """(how many names of people, from the roster and the Person records, would leave this
        organization's protection once the Person records in `moving` are gone, the ids of the
        roster entries with a name that the record's own `protection` does not hold). A name that
        waits for the operator's answer counts. Raises the generator's InputFailure."""
        g, head = protection(), self.listing.organization_id
        list_path, _projects, roster_path = g.resolve_paths(self.ws)
        if os.path.lexists(roster_path) and not os.path.isfile(roster_path):
            raise g.InputFailure("roster")               # a pipe or a device is not opened: it could wait for ever
        entries = g.read_roster(roster_path)
        _n, heads, orgs, head_of = g.read_records_full(self.root)
        (people, _others), exempt = g.read_persons(self.root), g.read_exempt(Path(f"{list_path}.exempt"))
        gone = {(self.scalars(path).get("person_id") or "").strip() for path in moving}
        own = {g.ascii_fold(value) for value, _confidence in heads[head]["entries"]}

        def held(persons) -> set:
            placed = g.people_join(entries, persons, heads, orgs, head_of, exempt).placed
            return {g.ascii_fold(value) for owner, value, _confidence in placed if owner == head}
        after = held({pid: person for pid, person in people.items() if pid not in gone})
        return len(held(people) - after - own), {entry["person_id"] for entry in entries if any(
            g.ascii_fold(value) not in own for value, _line in entry["names"])}


# --------------------------------------------------------------------------- #
# What happens to each entry.
# --------------------------------------------------------------------------- #

def _first(listing, facts) -> list:
    """Each entry's outcome by its own kind or reason, before anything stays for another."""
    rows, operators = [], facts.operators()

    def moving(group, reason, path, size=None, seen=None, note=""):
        way = facts.way(path)
        seen = (seen or look(facts.at(path))) if way else None
        if facts.in_repository(path):
            return Row(group, reason, path, YOURS, "in the platform repository", size=size)
        if seen is None and reason == "git-data" and os.path.isdir(facts.at(path)):
            return Row(group, reason, path, STAYS, "git-kept", path, "unreadable-git", size)
        if seen is None or seen.type == "git" and os.path.basename(path).casefold() != ".git":
            return Row(group, reason, path, STAYS, "changed-while-listing", size=size)
        if facts.linked_from_config(seen, way):
            return Row(group, reason, path, STAYS, "linked-from-config", size=size)
        if reason == "git-data":
            size, note = (seen.more[1], f"files={seen.more[0]}") if seen.type == "git" else (
                size, "its history lies elsewhere")
        return Row(group, reason, path, MOVES, note, size=size, seen=seen, way=way)

    for row in listing.files:
        why = row.kind if row.kind == "organization-record" else "operator-person" if row.path in operators else ""
        rows.append(Row("files", row.kind, row.path, STAYS, why, size=row.size) if why else moving(
            "files", row.kind, row.path, row.size, Seen("file", row.device, row.inode, row.size, row.mtime)))
    for row in listing.left_out:
        if LEFT_OUT[row.reason] == STAYS:
            rows.append(Row("left_out", row.reason, row.path, STAYS, row.reason, size=row.size))
        else:
            rows.append(moving("left_out", row.reason, row.path, row.size, note=(
                "revoke or change this secret: moving the file does not" if row.reason == "secret-looking" else "")))
    walked = set()
    for row in listing.leftovers:
        if row.path in walked:               # one name in two places: both were walked at the first
            continue
        walked.add(row.path)
        if row.reason == "task-state":
            entries, linked = facts.state_entries(row.path)
            rows += [moving("leftovers", row.reason, path) for path in entries or ()]
            if entries is None or linked or not entries:
                rows.append(Row("leftovers", row.reason, row.path, STAYS, "outside-workspace" if entries is None else
                                "is-a-link" if linked else "holds-nothing"))
        elif row.reason == "accepted-findings" or row.owner != listing.organization_id:
            rows.append(Row("leftovers", row.reason, row.path, STAYS,
                            row.reason if row.reason == "accepted-findings" else row.owner, size=row.size))
        else:
            rows.append(moving("leftovers", row.reason, row.path, row.size))
    return rows


def _needed_by(rows, at, facts) -> dict:
    """{a `.git` folder that moves: {every entry that needs it, whether that moves or stays: the
    kind of need}}. The kinds are words of the guide."""
    gits = {row.path: (row.seen.device, row.seen.inode) for row in rows if row.outcome == MOVES and row.seen.type == "git"}
    here = {(rows[n].seen.device, rows[n].seen.inode): path for path, n in at.items()}
    others = {path: facts.leans_on(path) for path in facts.git_entries()} if gits else {}
    out = {}
    for git, itself in gits.items():
        def needed(paths, kind):
            out[git].update({path: "unreadable-git" if path.startswith(f"{git}/") else kind for path in paths})
        out[git] = {}
        needed(facts.work_tree(git), "work-tree")
        needed(facts.tree_elsewhere(git), "work-tree-elsewhere")
        out[git].update({path: "unreadable-git" if places is None else "shared-history" for path, places in others.items()
                         if path != git and (places is None or itself in places)})
        for pointer in facts.linked_trees(git):
            with contextlib.suppress(OSError):           # by what it is, however its path is spelled
                info = os.lstat(facts.at(pointer))
                pointer = here.get((info.st_dev, info.st_ino), pointer)
            needed({pointer} | (facts.work_tree(pointer) if pointer in at else set()), "linked-work-tree")
    return out


def _settled(rows, facts) -> list:
    """The rows, with each record that says whose a staying entry is staying too, and each `.git`
    that a staying entry needs: one of its work tree or of a tree linked to it, or another `.git`
    that has its history in it. It is asked again for every entry that comes to stay, until
    nothing changes."""
    at = {row.path: n for n, row in enumerate(rows) if row.outcome == MOVES}
    trees = _needed_by(rows, at, facts)
    waiting = [(row.path, row.group in ("files", "left_out", "open")) for row in rows
               if row.outcome != MOVES and row.path and os.path.lexists(facts.at(row.path))]

    def keep(path, why, kept_for):
        if path in at:
            n = at.pop(path)
            need = trees[path][kept_for] if why == "git-kept" else ""
            kept_for = path if kept_for.startswith(f"{path}/") else kept_for      # a part of it that cannot be read
            rows[n] = rows[n]._replace(outcome=STAYS, why=why, kept_for=kept_for, need=need, seen=None)
            waiting.append((path, True))

    for git, tree in trees.items():
        other = sorted(tree.keys() - at.keys())
        if other:
            keep(git, "git-kept", other[0])
    while waiting:
        path, page = waiting.pop()
        record = facts.project(path)
        for needed in ([record] if record else []) + facts.portfolio_records(path, page):
            keep(needed, "says-whose", path)
        for git, tree in trees.items():
            if path in tree:
                keep(git, "git-kept", path)
    return rows


def _turn(row) -> tuple:
    """The order rows move in: a record that says whose others are goes after all of them, so
    that a run that is killed leaves every file with the owner it had."""
    last = 2 if (row.group, row.reason) == ("files", "portfolio") else int(
        os.path.basename(row.path) == "PROJECT.md")
    return last, -row.path.count("/") if last == 1 else 0, os.fsencode(row.path)


def _unread(listing) -> int:
    """How many files in other organizations' folders could not be read. Only the own key of such a file
    could say that it is this organization's, so they are counted, and never named here."""
    return sum(row.reason == export().ANOTHERS_UNREAD for row in listing.elsewhere)


def digest(listing, moves) -> str:
    """SHA-256 over this tool's format word, the organization, the listing's own digest of every
    group, how many files of others are unread, and what each entry that moves is on disk. Each
    value ends with a NUL byte, which no path can hold."""
    out = hashlib.sha256()
    for value in (FORMAT, listing.organization_id, export().listing_digest(listing, groups=GROUPS), _unread(listing)):
        out.update(os.fsencode(str(value)) + b"\0")
    for row in sorted(moves, key=lambda r: os.fsencode(r.path)):
        for value in row.seen.bound(row.path):
            out.update(os.fsencode(str(value)) + b"\0")
        out.update(b"\0")
    return out.hexdigest()


def _ways(moves) -> dict:
    """{each folder on the way to an entry that moves, "" for the workspace: (device, inode)}. The
    run goes through these folders, and through no other that lies in the place of one."""
    return {"/".join(row.path.split("/")[:n]): one for row in moves for n, one in enumerate(row.way)}


def _known(asked) -> tuple:
    """(id, record, all that the record says) of every organization the platform finds. Whose a file is
    stands in the records, so an edit of any part of one is a change: none has to be weighed."""
    with export()._records(asked.root, asked.workspace_root) as context:
        orgs = composer().discover_organization_records(context.root)
        return tuple(sorted((oid, record, Path(context.root, record).read_bytes())
                            for oid, (record, _state, _target) in orgs.items()))


def plan(listing, facts, asked=None, organizations=0) -> Plan:
    """The outcome of every entry of the listing, what stops a disposal, and the digest that
    signs it off. It reads the disk through `facts` alone and changes nothing."""
    # A row of another organization's has no path, so the list says whose list names it.
    waits = [Row("open", row.reason, row.path, STAYS, row.detail if row.detail.startswith("owner=") else row.reason)
             for row in listing.open]
    rows = _settled(_first(listing, facts) + waits, facts)
    moves = tuple(sorted((row for row in rows if row.outcome == MOVES), key=_turn))
    moving = {row.path for row in moves}
    stops = collections.Counter(row.reason for row in listing.open if row.reason not in STAYING)
    stops.update(row.why for row in rows if row.group != "open" and row.why == "changed-while-listing")
    unprotected, dropped = set(), 0
    try:
        dropped, unprotected = facts.roster({row.path for row in moves if row.reason == "person"})
    except protection().InputFailure:
        stops["roster-unreadable"] = stops["roster-unreadable"] or 1
    reowned = facts.reowned(moving)
    if reowned:
        # Another organization's project is counted. Its path is in no output.
        own = {row.path for row in rows}
        stops[DEFAULTED] = len(reowned)
        rows += [Row("open", DEFAULTED, path if path in own else "", STAYS, DEFAULTED) for path in reowned]
    unread = _unread(listing)
    if unread:
        rows.append(Row("open", export().ANOTHERS_UNREAD, "", STAYS, f"files={unread}"))
    for part in listing.parts:
        note = "remove this line when the disposal is done"
        if part.name == "people-roster" and part.path.split(":", 1)[1] in unprotected:
            note = "remove this line only after the name is in the record's protection"
        rows.append(Row("parts", part.name, part.path, YOURS, note))
    unknown = set(stops) - set(STOPPING) - {DEFAULTED}
    if unknown:
        raise KeyError(f"no outcome for {sorted(unknown)}")
    return Plan(asked, listing, organizations, tuple(rows), moves, tuple(sorted(stops.items())), dropped,
                digest(listing, moves), folders=_ways(moves), rests=facts.rests(moves))


# --------------------------------------------------------------------------- #
# The tests before anything else, in the order they are made in.
# --------------------------------------------------------------------------- #

REFUSALS = {
    "target-in-repository": "--root and --workspace-root must lie outside the platform repository. Nothing in it is "
                            "ever disposed of.",
    "one-organization": 'with one organization nobody can tell its files from the workspace\'s. See the runbook, '
                        '"Dispose of an organization".',
    "harness-running": "a run of the migration harness holds its lock. Let it end, then start again. If none is in "
                       'progress, one was killed: docs/organizations.md, "One run at a time", says what to do.',
    "harness-interrupted": 'a harness run was interrupted. Roll it back first: docs/organizations.md, "One run at a '
                           'time", says how.',
    "move-open": "a move between two organizations is half done. End it first; the harness prints the ways open.",
    "another-disposal": "another disposal is running in this workspace. Let it end, then start again.",
    "agent-session": "an agent session never lists or disposes of an organization's files. This is a control, not an "
                     "error to work around: the operator runs the command in their own terminal, outside any agent "
                     "session.",
    "not-a-terminal": "this needs a terminal on both stdin and stdout. Run it by hand in your own terminal, without a "
                      "pipe or a file at either end.",
    "no-trash": "no supported Trash command was found on this system. This tool knows Apple's, which macOS 15 and later "
                "have, and Homebrew's `trash`. Nothing was moved, and this tool never deletes.",
    "stale-list": "the digest does not fit what is there now. Write the list again, read it, and use its last line.",
    "not-confirmed": "the id was not typed. Nothing was moved. To go on, start again, and type the id when it is "
                     "asked for.",
    "no-way-back": "the harness's journal could not be written so that this disposal can be undone: the line that "
                   "--put-back goes by was not found in it again, or the journal is itself among what moves. Nothing "
                   "was moved. See that _config/.migration-harness-journal.jsonl is a plain file that can be read and "
                   "written, then start again.",
    "trash-untested": "a test folder sent to the Trash could not be confirmed there. Nothing was moved."}


# What the operator does about two of the export tool's reasons, whose own words name no way out.
WAY_OUT = {
    "journal-unreadable": " See that _config/.migration-harness-journal.jsonl is a plain file that your account can "
                          "read, and that every whole line in it is one the harness or a disposal wrote: one that a "
                          "hand has changed can make it unreadable. If a disposal did not end, its files are whole, "
                          "in the folder of its run in _config/.disposal, each at the path it had, and --put-back "
                          "needs this journal.",
    "disposal-unreadable": " See that _config/.disposal is a folder, and no link, and that your account can read and "
                           "open it and every folder in it. Then start again."}


def _refused(cls, text=None, lines=()) -> Ended:
    return Ended(2, cls, REFUSALS[cls] if text is None else text, lines)


def _operator_only() -> None:
    who = export()._who_asks()
    if who:
        raise _refused(who)


def _outside_the_repository(*paths) -> None:
    for path in paths:
        real = Path(os.path.realpath(path))
        if any(harness()._inside(real, top) for top in harness()._repository_roots()):
            raise _refused("target-in-repository")


def _organization(asked) -> tuple:
    """(the current record's id, how many organizations, the projects folder)."""
    e = export()
    with e._records(asked.root, asked.workspace_root) as context:
        orgs, heads, count, _notices = resolver()._organizations(composer(), context.root)
        if asked.organization_id not in orgs:
            raise e.ListingError("unknown-organization")
        if count == 1:
            answer = sweep().ask_run_resolver(context.root)[0]
            if sweep().may_hold_another(context.root, context.workspace_root, answer):
                raise e.ListingError("records-unreadable")
            raise _refused("one-organization")
        head = heads[asked.organization_id]
        if orgs[head][1] != ARCHIVED:
            raise _refused("not-archived", f"this organization is {orgs[head][1]}. Only an archived organization can "
                                           f"be disposed of: close and archive it first.")
        return head, count, context.root


def _harness_rests(root) -> None:
    """No harness run holds the lock. It is looked at and never taken: a disposal that was killed
    would leave a lock whose message is about a harness run."""
    if os.path.lexists(harness()._lock_path(Path(root))):
        raise _refused("harness-running")


def _journal_is_a_file(root) -> None:
    """A pipe or a device in the journal's place is not opened: reading it could wait for ever."""
    with contextlib.suppress(FileNotFoundError):
        if not stat.S_ISREG(os.stat(harness()._journal_path(Path(root))).st_mode):
            raise OSError(errno.EINVAL, "no plain file")


def _nothing_half_done(root) -> None:
    """No harness run was interrupted, and no move of any record is between its two acts. A
    journal that cannot be read says nothing, so it stops the run too."""
    h = harness()
    try:
        _journal_is_a_file(root)
        interrupted, opened = h._interrupted(root), h.open_move(root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, h.HarnessStop) as exc:
        raise export().ListingError("journal-unreadable") from exc
    if interrupted:
        raise _refused("harness-interrupted")
    if opened is not None:
        raise _refused("move-open", lines=opened.lines)


def _gathering_place(root) -> str:
    return os.path.join(root, export().CONFIG, export().DISPOSAL)


def _take(root, how) -> Optional[int]:
    """The folder disposals gather files in, opened and locked, or None when there is none. The
    system lets go of the lock when the process ends, however it ends."""
    try:
        handle = os.open(_gathering_place(root), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise export().ListingError("disposal-unreadable") from exc
    try:
        fcntl.flock(handle, how | fcntl.LOCK_NB)
    except OSError as exc:
        os.close(handle)
        raise _refused("another-disposal") from exc
    return handle


def _nobody_disposes(root) -> None:
    handle = _take(root, fcntl.LOCK_SH)
    if handle is not None:
        os.close(handle)


def _has_its_line(root, ws, run) -> bool:
    """Whether the journal has the line an undo of this run goes by: for the organization that a
    folder of the run is named after, and for this workspace."""
    return any(os.path.lexists(os.path.join(_gathering_place(root), f"disposed-{line.get('organization_id')}-{run}"))
               for line in harness()._runs(Path(root)).get(run, [])
               if line["event"] == "disposal-started" and line.get("workspace") == os.stat(ws).st_ino)


def _undo_works(root, ws, run, oid) -> bool:
    """Whether the journal has the line now that --put-back goes by. One that cannot be read has not."""
    with contextlib.suppress(OSError, TypeError, AttributeError):
        return any(line.get("workspace") == os.stat(ws).st_ino for line in _started(root, run, (oid,)))
    return False


# Every text that has the operator move a file back without --put-back ends with this.
BY_HAND = ("If a file lies there already, look whose it is before you replace it. Then look in the organization's own "
           "folders for a file that is not on your list, and move that one to where it belongs.")


def _without_its_line(run) -> str:
    return (f"the journal has no line for the start of run {run} in this workspace, or cannot be read, and --put-back "
            f"goes by that line. The files in the folder whose name ends with its id are whole, each at the path it had. "
            f"Bring back a copy of _config/.migration-harness-journal.jsonl that has the line, or add that one line to "
            f"the journal, and --put-back works again. Or put the files back by hand. {BY_HAND} Until then, move the folder "
            f"out of _config/.disposal, to a place outside the workspace, and the listings of the other "
            f"organizations go on.")


def _nothing_unfinished(root, ws) -> None:
    """An undo is promised for a run that the journal knows, and for no other."""
    known, lost, mixed = [], [], []
    for run in export().unfinished_disposals(root):
        (lost if not _has_its_line(root, ws, run) else known if _still_out(root, run) else mixed).append(run)
    told = [f"run {', '.join(known)} did not finish. Its files are in the projects config folder, under .disposal. Put "
            f"them back with --put-back <run-id>, then start again."] if known else []
    told += [f"run {run} did not finish, and {_without_its_line(run)}" for run in lost]
    told += [f"the journal counts no file of run {run} as still out of its place, but its folder in _config/.disposal "
             f"holds something, or cannot be read. The journal holds numbers and no names. Make the folder readable if it "
             f"is not, and compare what lies there with your list. Move a file that is on it back into the workspace, "
             f"to the path it has inside that folder, and anything else to where it belongs. {BY_HAND} "
             f"Then start again." for run in mixed]
    if told:
        raise _refused("unfinished", " ".join(told))


@contextlib.contextmanager
def _in_our_words():
    """The export tool's reasons for giving no listing, as this tool's refusals."""
    try:
        yield
    except export().ListingError as exc:
        if exc.cls == "half-done-move":
            raise _refused("move-open", lines=exc.lines) from exc
        text = export().NO_LISTING[exc.cls][1] + WAY_OUT.get(exc.cls, "")
        raise _refused(exc.cls, text, exc.lines) from exc


def _before_listing(asked, alone=False) -> tuple:
    """(the current record's id, how many organizations), when nothing stands in the way of a
    listing. `alone` says that this process holds the disposals' lock already."""
    with _in_our_words():
        head, count, root = _organization(asked)
        _harness_rests(root)
        _nothing_half_done(root)
        if not alone:
            _nobody_disposes(root)
        _nothing_unfinished(root, asked.workspace_root)
        return head, count


def _listing(asked, head):
    return export().organization_listing(head, root=asked.root, workspace_root=asked.workspace_root,
                                         config_root=asked.config_root, memory_root=asked.memory_root)


def read(asked, *, alone=False) -> Plan:
    """The plan for what is there now, or the first reason that there is none."""
    head, count = _before_listing(asked, alone)
    with _in_our_words():
        known = _known(asked)                            # before the listing, so that no edit falls between the two
        listing = _listing(asked, head)
        return dataclasses.replace(plan(listing, Facts(listing), asked, count), known=known)


# --------------------------------------------------------------------------- #
# What is printed: kinds, reasons and counts.
# --------------------------------------------------------------------------- #

def _counted(rows) -> list:
    return [f"{name}={count}" for name, count in rows]


def summary(plan) -> list:
    """Counts by kind and reason. Never a path, a name, a date or a digest."""
    listing, count = plan.listing, collections.Counter()
    for row in plan.rows:
        count[row.group, row.outcome, row.reason] += 1
        count[row.group, row.outcome] += 1
        count["kept", row.why] += row.outcome == STAYS and row.group in ("files", "left_out", "leftovers")
        count["copy", row.why] += row.outcome == STAYS and row.group == "leftovers"
    waits = collections.Counter(row.reason for row in listing.open if row.reason in STAYING)
    words = (("links", "symbolic-link"), ("special", "special-file"), ("system", "os-metadata"),
             ("secret-looking", "secret-looking"), ("derived", "derived"), ("git", "git-data"))
    lines = [
        ["DISPOSE", f"org={listing.organization_id}", f"state={listing.state}", f"organizations={plan.organizations}"],
        ["MOVE", f"files={count['files', MOVES]}"] + _counted(
            (word, count["left_out", MOVES, reason]) for word, reason in words),
        ["COPIES", f"moves={count['leftovers', MOVES]}"] + _counted((f"stays-{word}", count["copy", why]) for word, why in (
            ("shared", "shared"), ("unknown", "unknown"), ("accepted-findings", "accepted-findings"),
            ("outside", "outside-workspace"), ("link", "is-a-link"))),
        ["STAY"] + _counted((why, count["kept", why]) for why in KEPT),
        ["YOURS"] + _counted((("roster", count["parts", YOURS, "people-roster"]), ("config", count["parts", YOURS, "trackers"]),
                              ("in-repository", sum(count[group, YOURS] for group in ("files", "left_out", "leftovers"))))),
        ["OPEN"] + _counted((reason, waits[reason]) for reason in STAYING
                            if waits[reason] or reason in ("unclassified", "owned-path-absent"))]
    unread = _unread(listing)
    lines[-1] += [f"{export().ANOTHERS_UNREAD}={unread}"] if unread else []
    return [" ".join(line) for line in lines]


def _open_items(plan) -> list:
    """What each open reason that stops a disposal asks for."""
    return [f"{reason}={count}: " + (
        f"{count} projects name no portfolio and would count as the work of the only one left active. In each "
        f"PROJECT.md, and in its rollup, write the portfolio_id it belongs to. Then write the list again."
        if reason == DEFAULTED else f"{STOPPING[reason]}.") for reason, count in plan.stops]


def _what_stops(plan) -> list:
    """The refusals that wait for a disposal of this plan, in their order."""
    out = []
    if plan.stops:
        out.append(_refused("open-items", " ".join(_open_items(plan))))
    if plan.dropped:
        out.append(_refused("protection-would-drop", f"{plan.dropped} names of people would leave this "
                            f"organization's protection. Add each to protection in its Organization record, then write "
                            f"the list again."))
    return out


def _nothing_moves(plan) -> str:
    absent = sum(row.reason == "owned-path-absent" for row in plan.listing.open)
    return f"NOTHING no file would move. Owned paths that are absent and were not checked: {absent}"


def preview(asked) -> Result:
    try:
        plan = read(asked)
    except Ended as exc:                                 # without its lines: a preview prints no name, to nobody
        raise Ended(exc.code, exc.cls, exc.text) from exc
    lines, stops = summary(plan), _what_stops(plan)
    if not stops and plan.moves:
        try:
            _reach(plan, SystemTrash())
        except Ended as exc:
            stops.append(exc)
    lines += [f"STOP {stop.cls}: {stop.text}" for stop in stops]
    if stops:
        lines.append("NEXT settle what stops it, then preview again")
    elif not plan.moves:
        lines.append(_nothing_moves(plan))
    else:
        lines.append("NEXT in your own terminal: --list-to FILE writes the names and the digest")
    return Result(lines=tuple(lines))


# --------------------------------------------------------------------------- #
# The operator's list.
# --------------------------------------------------------------------------- #

def retention(plan) -> list:
    """What the record says of how long the files are to be kept. Nothing is judged from it."""
    record = Path(plan.listing.workspace_root, plan.listing.record)
    found = re.findall(r"""(?m)^(?!\s*#).*?\bretention_days["']?\s*:\s*["']?([^\s,"'}#]*)""",
                       composer()._frontmatter_body(record))
    ended = (resolver().read_frontmatter(record)[0].get("end_date") or "").strip()
    if not found:
        return ["RETENTION not set", "This tool does not judge whether the period has passed."]
    days = found[0] if len(found) == 1 and re.fullmatch("[0-9]{1,6}", found[0]) else "unreadable"
    ended = ended if re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", ended) else "not-set"
    return [f"RETENTION days={days} ended={ended}", "This tool does not judge whether the period has passed."]


def _cell(value) -> bytes:
    """A value of the list. A tab, a line end or another control character in a name is spelled out."""
    text = "" if value is None else str(value).replace("\\", "\\\\")
    return export()._bytes("".join(ascii(c)[1:-1] if unicodedata.category(c) == "Cc" else c for c in text))


def list_lines(plan) -> list:
    """The written list but its last line: the listing's own groups, each entry with its outcome.
    An entry that is not this organization's is in no line, so a record kept for one says only
    that. One in doubt that lies in a project of a closed or an archived organization has a line
    with no path. The first line holds 32 random bytes, so that a checksum of the list confirms no
    guess at a name in it."""
    theirs = plan.listing.theirs
    named = {row.path for row in plan.rows} - set(theirs)
    lines = [(LIST_FORMAT, secrets.token_hex(32)), *((line,) for line in retention(plan)),
             ("outcome", "group", "reason", "path", "bytes", "detail")]
    for row in plan.rows:
        kept_for = "" if not row.kept_for else (
            f" for {row.kept_for}" if row.kept_for in named else " for an entry that is not this organization's")
        if row.path in theirs:
            row = row._replace(path="", size=None, why=f"owner={theirs[row.path]}")
        need = f" ({row.need})" if row.need else ""
        lines.append((row.outcome, row.group, row.reason, row.path, row.size, row.why + TOLD.get(row.why, "") + need + kept_for))
    return lines


def write_list(asked, target) -> Result:
    _operator_only()
    head, count = _before_listing(asked)
    with _in_our_words():
        why = export().target_refusal(target, root=asked.root, workspace_root=asked.workspace_root,
                                      config_root=asked.config_root, memory_root=asked.memory_root)
        if why:
            raise _refused(why, export()._target_refused(why).text)
        listing = _listing(asked, head)
        plan_ = plan(listing, Facts(listing), asked, count)
    stops = _what_stops(plan_)
    last = "NO DIGEST: settle what stops it first" if stops else f"digest\t{plan_.digest}"
    try:
        handle = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(handle, "wb") as stream:
            for line in list_lines(plan_):
                stream.write(b"\t".join(map(_cell, line)) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
            stream.write(last.encode() + b"\n")
    except OSError as exc:
        raise Ended(1, "io-error", "the list could not be written whole. Without its last line it signs nothing off. "
                                   "Choose another name.") from exc
    return Result(lines=(
        f"LISTED {len(plan_.rows)} entries, {len(plan_.moves)} of them would move",
        *(f"STOP {stop.cls}: {stop.text}" for stop in stops),
        "NEXT settle what stops it, then write the list again" if stops else
        "NEXT read the list. --dispose with the digest in its last line asks for your sign-off"))


# --------------------------------------------------------------------------- #
# The sign-off.
# --------------------------------------------------------------------------- #

NOT_REACHED = ("NOT REACHED notes in your memory store, what lies in the workspace outside the projects folder and this "
               "organization's own folders, backups, cloud copies, a pushed repository's remote, exported bundles, agent "
               "transcripts, other machines, the copies listed as staying")
F_GETPATH = 50                           # <sys/fcntl.h>, macOS: the path of an open file
IRREVERSIBLE = "Emptying the Trash is irreversible: after that nothing brings these files back."


class SystemTrash:
    """The Trash of this account's home folder, by a program that moves files there. The home
    folder is the account's, whatever HOME says, and the program is one of three known ones,
    whatever PATH says. Apple's program and Homebrew's read one option letter in opposite ways,
    so neither ever gets an option: its one argument is an absolute path."""

    PROGRAMS = ("/usr/bin/trash", "/opt/homebrew/opt/trash/bin/trash", "/usr/local/opt/trash/bin/trash")
    PATIENCE = 120                       # seconds

    def home(self) -> str:
        return pwd.getpwuid(os.getuid()).pw_dir

    def program(self) -> Optional[str]:
        return next((path for path in self.PROGRAMS if os.path.isfile(path) and os.access(path, os.X_OK)), None)

    def find(self) -> Optional[int]:
        """The disk the Trash is on, or None when there is no way to it that can be confirmed. An
        account whose Trash was never used has no folder for it yet."""
        if sys.platform != "darwin" or self.program() is None:
            return None
        for place in (os.path.join(self.home(), ".Trash"), self.home()):
            with contextlib.suppress(OSError):
                return os.stat(place).st_dev
        return None

    def send(self, path) -> bool:
        """Whether the program ended well. In a session of its own, so that Ctrl-C at the terminal
        does not end it halfway."""
        return subprocess.run([self.program(), path], env={"HOME": self.home()}, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
                              timeout=self.PATIENCE).returncode == 0

    def confirmed(self, handle) -> bool:
        """Whether an open folder lies directly in the Trash now: the system says where it is, and
        the folder around it is compared by what it is, not by its name."""
        place = fcntl.fcntl(handle, F_GETPATH, bytes(1024)).rstrip(b"\0")
        return os.path.samefile(os.path.dirname(place), os.path.join(self.home(), ".Trash"))


def _reach(plan, mover) -> None:
    """There is a Trash command, and every file lies on the disk its Trash is on."""
    device = mover.find()
    if device is None:
        raise _refused("no-trash")
    here = os.stat(os.path.join(plan.listing.root, export().CONFIG)).st_dev
    far = len(plan.moves) if here != device else sum(row.seen.device != device for row in plan.moves)
    if far:
        raise _refused("other-volume", f"{far} files are on another disk than your home folder. This tool moves files "
                                       f"only where it can confirm the Trash.")


def _fits(plan, signed) -> None:
    if not secrets.compare_digest(os.fsencode(signed), plan.digest.encode()):
        raise _refused("stale-list")


def _confirmed(plan) -> None:
    """The operator reads what will happen and types the organization's id, once. What was typed
    before the question is thrown away."""
    runs = sum(row.group == "leftovers" and row.reason.startswith("harness") for row in plan.moves)
    lines = retention(plan) + summary(plan)
    lines += [f"ROLLBACK {runs} copies of harness runs move: those runs cannot be rolled back afterwards"] if runs else []
    print("\n".join(lines + [NOT_REACHED, IRREVERSIBLE]))
    termios.tcflush(0, termios.TCIFLUSH)
    print("Type the organization's id to move these files to the Trash: ", end="", flush=True)
    if os.read(0, 4096).rstrip(b"\n") != plan.listing.organization_id.encode():
        raise _refused("not-confirmed")


def dispose(plan, digest, mover=SystemTrash()) -> Result:
    """Dispose of what `plan` moves. Everything that has to hold first is tested here, whoever
    calls it: the operator at their own terminal, nothing that waits, a Trash that can be
    confirmed, the digest of the list the operator read, and the id typed at the prompt."""
    _operator_only()
    for stop in _what_stops(plan):
        raise stop
    if not plan.moves:
        return Result(lines=(_nothing_moves(plan),))
    _reach(plan, mover)
    _fits(plan, digest)
    _confirmed(plan)
    root, lock = plan.listing.root, None
    with _Signals() as signals, contextlib.ExitStack() as held:
        try:
            with _before_the_first_move():
                with contextlib.suppress(FileExistsError):
                    os.mkdir(_gathering_place(root), 0o700)
                with _in_our_words():
                    lock = _take(root, fcntl.LOCK_EX)
                if lock is None:
                    raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT))
                # Time passed at the prompt: all of it has to hold again, now that no other disposal can start.
                plan = read(plan.asked, alone=True)
                for stop in _what_stops(plan):
                    raise stop
                _fits(plan, digest)
                _reach(plan, mover)
                signals.look()
                run_id = harness()._new_run_id()
                _try_the_trash(root, run_id, mover, lock)
                with _in_our_words():
                    folders = _its_folders(plan)         # while the records that say so are there
                _start(plan, run_id)
            return _carry_out(plan, run_id, folders, mover, signals, lock, held)
        finally:
            if lock is not None:
                os.close(lock)


# --------------------------------------------------------------------------- #
# The moves. Each file is renamed into one folder, so the Trash gets all of them or none.
# --------------------------------------------------------------------------- #

RENAME_EXCL = 0x4                        # <sys/stdio.h>: fail when anything is at the new name
FOLDER = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW        # a folder itself, never what a link leads to


class _At(str):
    """An entry, by its name in a folder that is held open. As a text it is the entry's path."""

    def __new__(cls, path, folder, modes):
        at = super().__new__(cls, path)
        at.folder, at.modes = folder, modes              # modes: the permissions of each folder on the way
        return at

    @property
    def name(self) -> str:
        return os.path.basename(self)


class _Swapped(OSError):
    """A folder on the way to a file is not the folder it has to be."""


def _rename(old, new) -> None:
    """Rename, and fail when anything is at `new`. The system itself refuses that, so nothing
    fits between a look and the rename; os.rename() would replace a file without a word. Each name
    is one in an open folder: no path is followed, so a folder that is swapped changes nothing."""
    call = ctypes.CDLL(None, use_errno=True).renameatx_np
    call.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    if call(old.folder, os.fsencode(old.name), new.folder, os.fsencode(new.name), RENAME_EXCL):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), old)


def _where(handle) -> str:
    """Where the system says that an open folder lies now. No message is lost when it does not say."""
    with contextlib.suppress(OSError):
        return os.fsdecode(fcntl.fcntl(handle, F_GETPATH, bytes(1024)).rstrip(b"\0"))
    return "an unknown place"


class _Signals:
    """Ctrl-C, a closed terminal and a request to end are noted, and acted on between two files:
    none of them can catch a file halfway, or stop the files from going back."""

    def __enter__(self):
        self.seen = False
        self.before = {number: signal.signal(number, self._note)
                       for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
        return self

    def _note(self, _number, _frame):
        self.seen = True

    def __exit__(self, *_exc):
        for number, handler in self.before.items():
            signal.signal(number, handler)

    def look(self) -> None:
        if self.seen:
            raise _stopped("interrupted", "stopped by hand.")


class _Way:
    """One end of the moves: a folder that is held open, and the folders below it that lead to an
    entry. Each is opened by its name in the one before, never through a link, and is the one that
    `known` holds for its path, by (device, inode). Beside the top one, one is open at a time."""

    def __init__(self, place, handle, known=()):
        self.place, self.handle, self.known, self.allowed = place, handle, dict(known), set()

    @contextlib.contextmanager
    def folder(self, path, modes=None):
        """(the folder at `path`, open; the permissions of each folder on the way to it). With
        `modes`, what is not there yet is made with those, and nothing in the platform repository."""
        here, names, found = os.dup(self.handle), [name for name in path.split("/") if name], []
        try:
            for depth in range(len(names) + 1):
                at = "/".join(names[:depth])
                if depth:
                    below = self._entered(here, names[depth - 1], at, modes[depth] if modes else None)
                    os.close(here)
                    here = below
                info = os.fstat(here)
                if self.known.get(at, (info.st_dev, info.st_ino)) != (info.st_dev, info.st_ino):
                    raise _Swapped(errno.ESTALE, f"another folder lies in the place of {at or 'the workspace'}")
                if modes and at not in self.allowed:
                    if any(harness()._inside(Path(self.place, at), top) for top in harness()._repository_roots()):
                        raise PermissionError(errno.EPERM, f"{at or 'its place'} is in the platform repository")
                    self.allowed.add(at)
                    self.known[at] = (info.st_dev, info.st_ino)      # the next file goes into this one, or stays
                found.append(stat.S_IMODE(info.st_mode))
            yield here, found
        finally:
            os.close(here)

    def _entered(self, here, name, at, mode) -> int:
        try:
            return os.open(name, FOLDER, dir_fd=here)
        except NotADirectoryError:
            raise _Swapped(errno.ENOTDIR, f"a link, or something else that is no folder, lies in the place of {at}") from None
        except FileNotFoundError:
            if mode is None:
                raise _Swapped(errno.ENOENT, f"the folder {at} is gone") from None
        os.mkdir(name, 0o700, dir_fd=here)
        made = os.open(name, FOLDER, dir_fd=here)
        try:
            os.fchmod(made, mode | 0o700)
            info = os.fstat(made)
        except OSError:
            os.close(made)
            raise
        self.known[at] = (info.st_dev, info.st_ino)
        return made

    @contextlib.contextmanager
    def to(self, path, modes=None):
        """The place of an entry, in its folder, which is open for as long as this lasts."""
        with self.folder(os.path.dirname(path), modes) as (here, found):
            yield _At(os.path.join(self.place, path), here, found)

    def holds(self, path, at) -> bool:
        """Whether the folder that `at` names an entry in still is the one on the way to `path`."""
        with contextlib.suppress(OSError), self.folder(os.path.dirname(path)) as (here, _modes):
            return os.path.samestat(os.fstat(here), os.fstat(at.folder))
        return False

    def there(self) -> bool:
        """Whether the top folder still lies in its place, and can be reached and read there."""
        with contextlib.suppress(OSError):
            return os.path.samestat(os.lstat(self.place), os.fstat(self.handle)) and os.access(self.place, os.R_OK | os.X_OK)
        return False


@contextlib.contextmanager
def _both_ends(ws, top, lock, known=()):
    """The workspace and the gather folder, each held open: a file can go back through them,
    wherever another hand lays the folders meanwhile."""
    handles = []
    try:
        handles.append(os.open(ws, os.O_RDONLY | os.O_DIRECTORY))
        handles.append(os.open(os.path.basename(top), FOLDER, dir_fd=lock))
        yield _Way(ws, handles[0], known), _Way(top, handles[1])
    finally:
        for handle in handles:
            os.close(handle)


@dataclasses.dataclass
class _Moved:
    """What a run has renamed. Every word on where the files are goes by this."""
    out: dict = dataclasses.field(default_factory=dict)      # {path: what it is on disk}, of what is out
    returned: collections.Counter = dataclasses.field(default_factory=collections.Counter)       # what went back at once


def _stopped(cls, text, lines=()) -> Ended:
    return Ended(1, cls, text, lines)


def _not_begun(exc, lines=()) -> Ended:
    return _refused("io-error", f"the system did not allow a step before the first file had moved ({exc.strerror or 'it gave no reason'}). "
                                f"Nothing was moved. Look at the permissions of _config, of its .disposal folder and of "
                                f"the files' own folders, and at the room on the disk, then start again.", lines)


@contextlib.contextmanager
def _before_the_first_move():
    """A system error in here is a refusal with a reason: nothing has moved."""
    try:
        yield
    except OSError as exc:
        raise _not_begun(exc) from exc


def _journal(root, event, run_id, **fields) -> None:
    """A line in the harness's journal: counts, and never a path or a name of a file."""
    harness()._append(Path(root), event, run_id, "dispose-organization", **fields)


def _started(root, run_id, ids) -> list:
    """What a put-back goes by: the journal's lines for the start of this run, by one of `ids`."""
    return [line for line in harness()._runs(Path(root)).get(run_id, []) if line["event"] == "disposal-started"
            and line.get("organization_id") in ids]


def _still_out(root, run) -> int:
    """How many of the organization's own files a run can still have out of their places, by its last
    line in the journal that says so."""
    known = 0
    for line in harness()._runs(Path(root)).get(run, []):
        known = line["out"] if isinstance(line.get("out"), int) else known
    return known


def _on_the_way(path, found=None) -> set:
    """(device, inode) of every folder and link that leads to a file, and of the file itself. A set
    that is given holds what was found before a step that failed."""
    found, here, left = set() if found is None else found, "/", path.split("/")
    for _step in range(1000):                            # a loop of links ends too
        if not left:
            break
        here = os.path.normpath(os.path.join(here, left.pop(0)))
        info = os.lstat(here)
        found.add((info.st_dev, info.st_ino))
        if stat.S_ISLNK(info.st_mode):
            target = os.readlink(here)
            left, here = target.split("/") + left, "/" if target.startswith("/") else os.path.dirname(here)
    return found


def _start(plan, run_id) -> None:
    """Write the line a put-back goes by, and find it again as a put-back does. Until that holds
    nothing moves, because a run that is killed later could not be undone."""
    listing, found, moves = plan.listing, [], {(row.seen.device, row.seen.inode) for row in plan.moves}
    root, workspace = listing.root, os.stat(listing.workspace_root).st_ino
    with contextlib.suppress(OSError, TypeError, AttributeError):
        _journal(root, "disposal-started", run_id, organization_id=listing.organization_id, digest=plan.digest,
                 counts=dict(collections.Counter(row.group for row in plan.moves)), workspace=workspace,
                 out=sum(row.seen.type != "system" for row in plan.moves),
                 ancestry=sweep().ancestry())
        if not _on_the_way(str(harness()._journal_path(Path(root)))) & moves:
            found = _started(root, run_id, (listing.organization_id,))
    if not found or found[0].get("workspace") != workspace:
        with contextlib.suppress(OSError):
            _journal(root, "disposal-stopped", run_id, **{"class": "no-way-back", "put_back": 0, "left": 0})
        raise _refused("no-way-back")


def _sent(path, mover, folder=None) -> str:
    """Send a folder to the Trash: "" when it is there now, else the class of what went wrong.
    An exit code alone proves nothing: the folder is held open, so that the system can say
    where it lies afterwards. `folder` is the one at `path`, when it is open already."""
    handle = os.open(path, FOLDER) if folder is None else os.dup(folder)
    try:
        was = _where(handle)
        try:
            there = mover.send(path) and mover.confirmed(handle)
        except (OSError, subprocess.SubprocessError):
            there = False
        if _still_there(path, handle, was):
            return "trash-failed"
        return "" if there else "trash-unconfirmed"
    finally:
        os.close(handle)


def _still_there(path, handle, was) -> bool:
    """Whether a folder lies where it lay. When its place cannot be looked at, the system says it."""
    try:
        os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError:
        return _where(handle) == was
    return True


def _try_the_trash(root, run_id, mover, lock) -> None:
    """Send a folder with one empty folder in it first, and look into it there as after the real send.
    No file has moved when this Trash cannot be confirmed, or what lies in it cannot be read."""
    name, unread = f"disposal-check-{run_id}", {}
    folder = os.path.join(_gathering_place(root), name)
    try:
        os.mkdir(folder, 0o700)
        os.mkdir(os.path.join(folder, "empty"), 0o700)
        with _both_ends(root, folder, lock) as (_here, there):
            why = _sent(folder, mover, there.handle)
            unread = {} if why else _contents(there)[1]
    except OSError:
        why = "trash-failed"
    if why or unread:
        raise _refused("trash-untested", None if why else (
            f"a test folder arrived in the Trash, and could not be read there ({', '.join(sorted(set(unread.values())))}). "
            f"Nothing was moved."), (f"The test folder {name} may be left, in _config/.disposal or in the Trash.",))


def _contents(there) -> tuple:
    """({what the gather folder holds, by the paths it had in the workspace: its inode}, {each folder
    in it that cannot be read: the system's reason}). A `.git` is one entry."""
    found, unread, waiting = {}, {}, [""]
    while waiting:
        at = waiting.pop()
        try:
            with there.folder(at) as (here, _modes), os.scandir(here) as entries:
                for entry in entries:
                    path = os.path.join(at, entry.name)
                    if entry.is_dir(follow_symlinks=False) and entry.name.casefold() != ".git":
                        waiting.append(path)
                    else:
                        found[path] = entry.inode()
        except OSError as exc:
            unread[at] = exc.strerror or "the system gave no reason"
    return found, unread


def _is_as_listed(row, at) -> bool:
    now = _seen(at.name, at.folder)
    return now is not None and (now.type == "system" if row.seen.type == "system" else now == row.seen)


def _gather(plan, here, there, moved, signals) -> None:
    """Rename each file that moves to the same path in the gather folder, through the open folders
    the listing saw, and look at it before and after. What the second look does not know again, or
    what came out of a folder that was swapped meanwhile, goes back at once into the folder it was
    taken from, so that nothing of another owner is ever gathered."""
    for row in plan.moves:
        signals.look()
        if os.path.lexists(harness()._lock_path(Path(plan.listing.root))):
            raise _stopped("harness-running", "a harness run began. Let it end, then start again.")
        if not (here.there() and there.there()):
            raise _stopped("file-changed", "the workspace or the gather folder is no longer in its place, or cannot be reached there.")
        went = ""
        try:
            with here.to(row.path) as old, there.to(row.path, old.modes) as new:
                as_listed = _is_as_listed(row, old)
                if as_listed:
                    _rename(old, new)
                    moved.out[row.path] = _seen(new.name, new.folder) or row.seen
                    as_listed = _is_as_listed(row, new)
                    as_listed = as_listed and here.holds(row.path, old)
                    if not as_listed:
                        with contextlib.suppress(OSError):
                            _rename(new, old)
                            moved.returned[moved.out.pop(row.path).type == "system"] += 1
                            went = f": it went back at once into the folder it came from, now at {_where(old.folder)}"
        except _Swapped as exc:
            raise _stopped("file-changed", "a folder on the way to a file was replaced, or is gone, since the list was "
                                           "written.", (f"{row.path}: {exc.strerror}",)) from exc
        except OSError as exc:
            raise _stopped("io-error", "a file could not be moved.", (f"{row.path}: {exc.strerror}",)) from exc
        if not as_listed:
            raise _stopped("file-changed", "a file, or a folder on the way to it, changed, was replaced or is gone since "
                                           "the list was written.", (row.path + went,))


def _standing(listing, run_id) -> dict:
    """{path: what a listing says of the entry}. Left out are the system's own files, this run's
    own row, and lines of shared files: a roster entry loses its owner when its Person record
    moves, and the protection test has judged that."""
    out = collections.defaultdict(set)
    for group in ("files", "left_out", "leftovers", "elsewhere", "open"):
        for row in getattr(listing, group):
            reason, detail = row.kind if group == "files" else row.reason, getattr(row, "detail", "")
            if group == "open" and reason in export().CONDITIONS:
                if reason == "disposal-unfinished" and detail != f"run={run_id}":
                    out[detail].add((group, reason, ""))
            elif "os-metadata" not in (reason, detail) and not re.match("roster:|config:[^#]*#", row.path):
                owner = getattr(row, "owner", detail if group == "elsewhere" else "")
                out[row.path or f"({reason})"].add((group, reason, owner))
    return out


def _look_at_the_rest(plan, run_id):
    """List everything again before the Trash. The organizations are the ones there were before
    the first move, each with its own record. A file that stays has the owner it had, and no file
    of this organization is new: the records that say so have just moved."""
    advice = "Write the list again."
    try:
        after = _listing(plan.asked, plan.listing.organization_id)
        if after.state != ARCHIVED:
            raise _stopped("rest-changed", f"the organization is {after.state} now, and only an archived one is disposed of. "
                                           f"Look at its Organization record first. {advice}")
        known = _known(plan.asked)
        if known != plan.known:
            raise _stopped("rest-changed", "the organizations the platform finds are not the ones it found before the "
                                           "run, or one has another record, or a record was edited since. Look at the "
                                           "Organization records and at their owned_paths first. " + advice)
    except export().ListingError as exc:
        raise _stopped("rest-changed", f"what stays could not be listed again ({exc.cls}). {advice}") from exc
    moved = {row.path for row in plan.moves}
    was = {path: says for path, says in _standing(plan.listing, run_id).items() if path not in moved}
    changed = []
    for path, says in _standing(after, run_id).items():
        ours = any(reason == export().ANOTHERS_UNREAD or group in ("files", "left_out", "open") or (group, owner) == (
            "leftovers", plan.listing.organization_id) for group, reason, owner in says)
        if says != was[path] if path in was else ours:
            changed.append(path)
    if changed:
        raise _stopped("rest-changed", f"{len(changed)} files that stay are new, or would have another owner or none. "
                                       f"{advice}")
    rests = Facts(after).rests(plan.moves)
    if rests != plan.rests:
        raise _stopped("rest-changed", "a link in the projects' _config folder, or a .git that stays, is new or gone, or "
                                       f"leans on another place than before the run. {advice}")
    return after


class Back(NamedTuple):
    """What went back, and what did not. The system's own files count apart: the system lays them
    in any folder that is opened, and there is no harm in one that stays."""
    files: int = 0
    by_system: int = 0
    left: Tuple[Tuple[str, str], ...] = ()   # (path, why) of what stays in the gather folder
    left_by_system: int = 0
    missing: Tuple[str, ...] = ()        # out of the workspace by this run, and in the gather folder no more
    unread: Tuple[Tuple[str, str], ...] = ()     # (folder in the gather folder, why it cannot be read)
    strange: Tuple[str, ...] = ()        # in the gather folder, and not moved there by this run

    def told(self) -> str:
        def also(count) -> str:
            return f", and {count} of the system's own files" if self.by_system or self.left_by_system else ""
        return (f"Put back: {self.files}{also(self.by_system)}. Still in the gather folder: "
                f"{len(self.left)}{also(self.left_by_system)}."
                + (f" Not found any more: {len(self.missing)}." if self.missing else "")
                + (f" Folders in it that cannot be read: {len(self.unread)}." if self.unread else "")
                + (f" Not moved by this run, and left there: {len(self.strange)}." if self.strange else ""))

    def advice(self, name, run_id, works) -> str:
        """What the operator does about the files that are not back. `works`: whether --put-back does, now."""
        then = f", then --put-back {run_id}." if works else "."
        return ((f" They lie whole in the folder {name}, in the projects config folder under .disposal, each at the "
                 f"path it had. Put right what the lines below say{then}" if self.left or self.unread else "")
                + (f" Another hand has taken out of the folder {name} what was not found. Lay it back there, each at the "
                   f"path it had{then}" if self.missing else "")
                + (f" But {_without_its_line(run_id)}" if not works and (self.left or self.unread or self.missing) else "")
                + (" What a line below calls not-moved is not this run's. Move it to where it belongs first, out of "
                   "_config/.disposal: while it lies there, no organization's files can be listed." if self.strange else ""))

    def lines(self) -> tuple:
        return (*(f"put-back-blocked {path}: {why}" for path, why in self.left), *(f"not-found {path}" for path in self.missing),
                *(f"not-read {folder or 'the gather folder itself'}: {why}" for folder, why in self.unread),
                *(f"not-moved {path}" for path in self.strange))

    def counts(self) -> dict:
        """`out` is how many of the organization's own files are out of their places now."""
        return {"put_back": self.files + self.by_system, "out": len(self.left) + len(self.missing),
                "left": len(self.left) + self.left_by_system + len(self.missing)}


def _returned(path, here, there) -> tuple:
    """Rename one entry back: (whether it is one of the system's own files, why it is not back or "",
    whether it lies in the gather folder no more either)."""
    system = False
    try:
        with there.to(path) as old:
            system = export()._os_metadata(old.name) and stat.S_ISREG(os.lstat(old.name, dir_fd=old.folder).st_mode)
            with here.to(path, old.modes) as new:
                _rename(old, new)
                if here.holds(path, new):
                    return system, "", False
                why = "a folder on the way to its place was replaced at that moment"
                try:
                    _rename(new, old)
                except OSError:
                    return system, f"{why}, and it lies in {_where(new.folder)} now", True
                return system, why, False
    except FileExistsError:
        return system, "something lies in its place", False
    except Exception as exc:                             # one file that cannot go back holds up no other
        return system, getattr(exc, "strerror", None) or f"an error nobody foresaw ({type(exc).__name__})", False


def _compared(there, moved=None) -> tuple:
    """({what the gather folder holds of what the run `moved` there}, Back with all that is amiss). An
    entry is the run's by its path and by what it is, so that nothing another hand laid there ever
    counts as one. The system lays its own files anywhere. Without `moved`, everything is the run's."""
    found, unread = _contents(there)
    out = moved.out if moved else {}
    its = {path for path, inode in found.items() if moved is None or export()._os_metadata(os.path.basename(path))
           or path in out and out[path].inode == inode}
    left, missing, left_system = [], [], 0
    for path in sorted(out.keys() - its):
        shut = next((folder for folder in unread if not folder or path.startswith(f"{folder}/")), None)
        if out[path].type == "system":
            left_system += shut is not None
        elif shut is None:
            missing.append(path)
        else:
            left.append((path, f"its folder in the gather folder cannot be read ({unread[shut]})"))
    return its, Back(left=tuple(left), left_by_system=left_system, missing=tuple(missing),
                     unread=tuple(sorted(unread.items())), strange=tuple(sorted(found.keys() - its)))


def _back(root, here, there, its, amiss, returned=()) -> Back:
    """Put back `its` entries of the gather folder. Records that say whose others are go first. To what
    is `amiss` already it adds what cannot go back, and to its count what `returned` at once."""
    config = os.path.relpath(os.path.join(root, export().CONFIG), here.place)

    def turn(path):
        folder = os.path.dirname(path)
        record = os.path.basename(path) == "PROJECT.md"
        return 0 if config in (folder, os.path.dirname(folder)) else 2 - record, path.count("/"), os.fsencode(path)
    back, left, missing, left_system = collections.Counter(returned), [], [], 0
    for path in sorted(its, key=turn):
        system, why, lost = _returned(path, here, there)
        if not why:
            back[system] += 1
        elif system:
            left_system += 1
        elif lost:
            missing.append(f"{path}: {why}")
        else:
            left.append((path, why))
    return amiss._replace(files=back[False], by_system=back[True], left=(*left, *amiss.left),
                          left_by_system=left_system + amiss.left_by_system, missing=(*missing, *amiss.missing))


def _carry_out(plan, run_id, folders, mover, signals, lock, held) -> Result:
    """Gather, look at the rest, send. Whatever ends it early, every file goes back first. What it
    opens is closed with `held`."""
    listing = plan.listing
    root, ws = listing.root, listing.workspace_root
    name = f"disposed-{listing.organization_id}-{run_id}"
    top = os.path.join(_gathering_place(root), name)
    moved, there = _Moved(), None
    try:
        os.mkdir(name, 0o700, dir_fd=lock)
        here, there = held.enter_context(_both_ends(ws, top, lock, plan.folders))
        _gather(plan, here, there, moved, signals)
        after = _look_at_the_rest(plan, run_id)
        message = _last_message(plan, after, folders, name, run_id)      # before the files go, so that nothing
        signals.look()                                                   # after that can fail without a word
        if not there.there():
            raise _stopped("file-changed", "the gather folder is no longer in its place, or cannot be reached there.")
        if not _undo_works(root, ws, run_id, listing.organization_id):
            raise _stopped("no-way-back", "the journal has lost the line that an undo of this run goes by, or cannot be read.")
        amiss = _compared(there, moved)[1]               # the last thing before the folder goes
        if amiss.unread:
            raise _stopped("io-error", "a part of the gather folder cannot be read.")
        if amiss.strange or amiss.missing:
            raise _stopped("file-changed", "the gather folder does not hold what was moved there.")
        why = _sent(top, mover, there.handle)
        if why == "trash-failed":
            raise _stopped(why, "the Trash command did not take the folder.")
    except BaseException as exc:
        ended = exc if isinstance(exc, Ended) else _stopped(
            *(("io-error", "the disk or the journal could not be read or written.") if isinstance(exc, OSError) else
              ("internal", "an error nobody foresaw ended the run.")))
        back = _back(root, here, there, *_compared(there, moved), moved.returned) if there else Back()
        with contextlib.suppress(OSError):
            _journal(root, "disposal-stopped", run_id, **{"class": ended.cls, **back.counts()})
        if ended.cls == "io-error" and not any(back):
            raise _not_begun(exc if isinstance(exc, OSError) else exc.__cause__, ended.lines) from exc
        lost = () if there is None or there.there() or not (back.left or back.unread or back.strange) else (
            f"the gather folder lies at {_where(there.handle)}",)
        raise _stopped(ended.cls, f"{ended.text} {back.told()} The gather folder of this run is {name}."
                                  f"{back.advice(name, run_id, _undo_works(root, ws, run_id, listing.organization_id))}",
                       ended.lines + back.lines() + lost) from exc
    amiss = _compared(there, moved)[1]                   # once more, wherever it lies now: the Trash program goes by a name
    if why or any(amiss):
        with contextlib.suppress(OSError):
            _journal(root, "disposal-stopped", run_id, **{"class": "trash-unconfirmed", "put_back": 0})
        raise _stopped("trash-unconfirmed", (
            "the folder left its place and could not be confirmed in the Trash." if why else
            "the folder is in the Trash, and this run cannot say that it holds the files on your list and no others.")
            + f" Look there for {name}, or where the last line says."
            + (f" Not moved by this run: {len(amiss.strange)}. Not found any more: {len(amiss.missing)}. Folders in it that "
               f"cannot be read: {len(amiss.unread)}. Compare the folder with your list. Move what is not on your list out "
               f"of it, to where it belongs, before anything else." if any(amiss) else "")
            + (f" To undo this, lay it in _config/.disposal, then --put-back {run_id}."
               if _undo_works(root, ws, run_id, listing.organization_id) else
               f" To undo this, lay it in _config/.disposal once --put-back works again: {_without_its_line(run_id)}"),
            (*amiss.lines(), f"the system says it lies at {_where(there.handle)}"))
    with contextlib.suppress(OSError):                   # the files are in the Trash, whatever the journal says
        _journal(root, "disposal-finished", run_id, moved=len(plan.moves))
    return Result(run_id, len(plan.moves), message)


def _ids(typed, root) -> tuple:
    """Every id of the organization with this one: an id that replaced it, or that it replaced,
    names the same organization. When the records cannot be read, the id as typed is all there is."""
    rpo = resolver()
    try:
        _orgs, heads, _count, _notices = rpo._organizations(composer(), Path(root))
    except (rpo.ResolverConfigError, OSError, ValueError):
        return (typed,)
    return (typed, *(oid for oid, head in heads.items() if head == heads.get(typed)))


def put_back(asked, run_id) -> Result:
    """Put back what a disposal gathered: after a run that was killed, or once the operator has
    dragged its folder out of the Trash into _config/.disposal. Any id of the organization will do."""
    _operator_only()
    h, root, ws = harness(), os.path.realpath(asked.root), os.path.realpath(asked.workspace_root)
    if not h._RUN_ID_RE.fullmatch(run_id):
        raise _refused("usage", "argument --put-back: not a run id.")
    if not (os.path.isdir(os.path.join(root, export().CONFIG)) and h._inside(Path(root), Path(ws))):
        raise _refused("usage", export().NO_LISTING["usage"][1])
    lock, held = None, contextlib.ExitStack()
    try:
        with _in_our_words():
            _harness_rests(root)
            lock = _take(root, fcntl.LOCK_EX)
            try:
                _journal_is_a_file(root)
                started = _started(root, run_id, _ids(asked.organization_id, root))
                elsewhere, known = not started and _has_its_line(root, ws, run_id), _still_out(root, run_id)
            except (OSError, TypeError, AttributeError) as exc:
                raise export().ListingError("journal-unreadable") from exc
        if elsewhere:
            raise _refused("unknown-run", f"run {run_id} is not a disposal of this organization. Give --org the id in "
                                          f"the name of its folder: disposed-<organization id>-{run_id}.")
        if not started:
            raise _refused("unknown-run", f"{_without_its_line(run_id)} If there is no such folder, there or in the "
                                          f"Trash, no file of the run had moved, and there is nothing to put back. Or "
                                          f"the run id has a slip in it: the folder's name ends with the right one.")
        name = f"disposed-{started[0]['organization_id']}-{run_id}"
        if started[0].get("workspace") != os.stat(ws).st_ino:
            raise _refused("usage", f"--workspace-root is not the folder this run took the files from. If it is a copy "
                                    f"of that one, put the files back by hand: they are whole, in {name}, each at the "
                                    f"path it had. {BY_HAND}")
        top = os.path.join(_gathering_place(root), name)
        if lock is None or not os.path.isdir(top) or os.path.islink(top):
            raise _refused("folder-missing", f"{name} is not in the projects config folder, under .disposal. If it is "
                                             f"in the Trash, drag it there first. If it is in neither place, no file "
                                             f"had moved when the run ended, or the folder was deleted since: there "
                                             f"is nothing to put back.")
        try:
            here, there = held.enter_context(_both_ends(ws, top, lock))
        except OSError as exc:
            raise _refused("disposal-unreadable", f"{name} cannot be opened ({exc.strerror}). The files of run {run_id} "
                                                  f"are still in it. Make it readable, then start again.") from exc
        its, amiss = _compared(there)
        own = [path for path in sorted(its) if not export()._os_metadata(os.path.basename(path))]
        if len(own) > known:
            raise _refused("folder-mixed", f"{name} holds {len(own)} files, and by the journal at most {known} of them can be "
                                           f"this run's. Nothing was put back. Compare the lines below with your list. Move "
                                           f"each file that is not on it to where it belongs, out of _config/.disposal, and "
                                           f"start again if any is left. If this comes again with only files on your list, "
                                           f"the count is wrong: move each back into the workspace by hand, to the path it has "
                                           f"inside {name}. {BY_HAND}", own)
        with _Signals():
            back = _back(root, here, there, its, amiss)
            if any(back):
                with contextlib.suppress(OSError):       # the files are back, whatever the journal says
                    _journal(root, "disposal-put-back", run_id, **{**back.counts(), "out": max(0, known - back.files)})
    finally:
        held.close()
        if lock is not None:
            os.close(lock)
    # What the journal does not say is back, and this run has not seen: never moved, or not in the folder any more.
    rest = known - back.files - len(back.left) - len(back.missing)
    unknown = (f"NOT KNOWN of {rest} more files whether they are in their places. The run had {started[0].get('out')} to move, "
               f"and nothing here shows that these are back, or that each file put back was the run's: the journal holds "
               f"numbers and no names. Compare the workspace with your list",) if rest > 0 else ()
    if back.left or back.unread or back.missing:
        works = _undo_works(root, ws, run_id, started[0]["organization_id"])
        raise _stopped("put-back-blocked", f"some files could not go back. {back.told()}{back.advice(name, run_id, works)}",
                       back.lines() + unknown)
    system = (f"SYSTEM FILES {back.by_system} of the system's own files went back, {back.left_by_system} stay in the gather "
              f"folder",) if back.by_system or back.left_by_system else ()
    return Result(run_id, back.files, (f"PUT BACK {back.files} files of run {run_id}" if back.files else
                                       f"NOTHING the folder of run {run_id} holds none of its files: there is nothing to put back"
                                       if unknown else
                                       f"NOTHING by the journal's count every file of run {run_id} is back already",)
                  + unknown + system)


# --------------------------------------------------------------------------- #
# The last message.
# --------------------------------------------------------------------------- #

def _its_folders(plan) -> list:
    """The folders that are this organization's: its projects, its portfolios' folders in
    _config/, its home and its owned paths. A folder below another one is left out."""
    e, listing = export(), plan.listing
    found = {os.path.dirname(row.path) for row in listing.files if os.path.basename(row.path) == "PROJECT.md"}
    with e._records(plan.asked.root, plan.asked.workspace_root) as context:
        found |= {os.path.relpath(path, listing.workspace_root) for path, head in context.owned_paths
                  if head == listing.organization_id and harness()._inside(Path(path), Path(listing.workspace_root))}
    for row in listing.files:
        if row.kind == "portfolio":
            pid = resolver().read_frontmatter(Path(listing.workspace_root, row.path))[0].get("portfolio_id") or ""
            found.add(os.path.relpath(os.path.join(listing.root, e.CONFIG, pid.strip()), listing.workspace_root))
    config = os.path.relpath(os.path.join(listing.root, e.CONFIG), listing.workspace_root)
    found = {path for path in found if path != config and os.path.isdir(os.path.join(listing.workspace_root, path))}
    return sorted(path for path in found if not any(path.startswith(f"{other}/") for other in found))


def _empty(ws, folder) -> list:
    """The topmost folders at or below `folder` that hold nothing but folders."""
    if not export()._holds_something(os.path.join(ws, folder)):
        return [folder]
    return [path for name in export()._folders(os.path.join(ws, folder)) if name.casefold() != ".git"
            for path in _empty(ws, os.path.join(folder, name))]


def _last_message(plan, after, folders, name, run_id) -> tuple:
    ws = plan.listing.workspace_root
    still = {path for path in _standing(after, run_id) if any(path.startswith(f"{folder}/") for folder in folders)
             and not os.path.isdir(os.path.join(ws, path))}
    named = {row.path for row in plan.rows if row.outcome == STAYS and row.path and row.reason != "organization-record"}
    records = {row.path for row in plan.rows if row.why == "says-whose"}
    absent = sum(row.reason == "owned-path-absent" for row in after.open)
    empty = [path for folder in folders for path in _empty(ws, folder)]
    system = sum(row.seen.type == "system" for row in plan.moves)
    return (
        f"MOVED {len(plan.moves) - system} to the Trash, in one folder: {name}",
        *([f"SYSTEM FILES {system} of the system's own files went along"] if system else []),
        f"STAYS the Organization record ({after.state}), {len(named)} named on your list",
        f"STILL IN ITS FOLDERS {len(still)} files, {len(still & records)} of them records that say whose others are",
        f"NOT CHECKED {absent} owned paths that are absent",
        "STILL SEARCHABLE the document index holds these files' text until you rebuild it",
        f"EMPTY FOLDERS {', '.join(empty) or 'none'}" + (": put them in the Trash when you are sure" if empty else ""),
        NOT_REACHED,
        f"UNDO in the Finder, drag the folder from the Trash into _config/.disposal, then --put-back {run_id}. This works "
        f"only while it is in the Trash, and while the harness's journal keeps the line of this run. The Finder can be "
        f"set to remove items after 30 days.",
        IRREVERSIBLE)


# --------------------------------------------------------------------------- #
# --self-test: what needs no workspace.
# --------------------------------------------------------------------------- #

def _borrowed() -> list:
    """Every name this file takes from a shipped tool that is no longer there. The names are read
    out of this file, so that a new one is covered without a list to keep."""
    holders = {"export()": export(), "sweep()": sweep(), "resolver()": resolver(), "composer()": composer(),
               "harness()": harness(), "protection()": protection(), "e": export(), "h": harness(), "g": protection(),
               "cp": composer()}
    source = Path(__file__).read_text(encoding="utf-8")
    found = set(re.findall(r"(?<![\w.])((?:export|sweep|resolver|composer|harness|protection)\(\)|e|h|g|cp)\.([A-Za-z_]\w+)",
                           source))
    if len(found) < 35:
        return [f"only {len(found)} borrowed names were read out of this file"]
    return [f"{holder}.{name}" for holder, name in sorted(found) if not hasattr(holders[holder], name)]


def self_test() -> int:
    e = export()

    def signed(seen=None, path="w/a", oid="org-a", **groups) -> str:
        fields = dict.fromkeys(("files", "left_out", "parts", "leftovers", "elsewhere", "empty_folders", "open"), ())
        fields.update(groups)
        listing = e.Listing(oid, (), ARCHIVED, True, record="", root="", workspace_root="", **fields)
        return digest(listing, [Row("files", "project", path, MOVES, seen=seen)] if seen else [])

    file, link, special, git, system = (Seen("file", 1, 2, 3, 4), Seen("link", 1, 2, 3, 4, ("t",)),
                                        Seen("special", 1, 2, 3, 4, (5,)), Seen("git", 1, 2, 3, 4, (5, 6)),
                                        Seen("system", 1, 2, 3, 4))
    changed = {"a file's inode": (file, file._replace(inode=9)), "its size": (file, file._replace(size=9)),
               "its time": (file, file._replace(mtime=9)), "a link's inode": (link, link._replace(inode=9)),
               "its target": (link, link._replace(more=("u",))), "a special file's inode": (special, special._replace(inode=9)),
               "its type": (special, special._replace(more=(6,))), "a .git's inode": (git, git._replace(inode=9)),
               "its count": (git, git._replace(more=(9, 6))), "its size on disk": (git, git._replace(more=(5, 9)))}
    held = {"a device": (file, file._replace(device=9)), "a system file's rewrite": (system, Seen("system", 9, 9, 9, 9))}
    one = {"files": e.FileRow("w/a", "project", 1, 1, 1, 1, ""), "left_out": e.LeftOut(1, "w/a", "derived"),
           "parts": e.Part("trackers", "w/a", ""), "open": e.OpenRow("unclassified", "w/a", ""),
           "leftovers": e.Leftover(1, "w/a", "harness-copy", "org-a")}
    checks = (
        ("the shipped tools still have what is borrowed", _borrowed(), []),
        ("the state it accepts is the last one", harness().ORG_STATES[-1], ARCHIVED),
        ("every open reason stops or stays", sorted((*STOPPING, *STAYING)), sorted(e.OPEN_REASONS)),
        ("the digest changes with", [what for what, (a, b) in changed.items() if signed(a) == signed(b)], []),
        ("the digest does not change with", [what for what, (a, b) in held.items() if signed(a) != signed(b)], []),
        ("the digest covers a path", signed(file) == signed(file, path="w/b"), False),
        ("the digest covers the organization", signed(file) == signed(file, oid="org-b"), False),
        ("the digest covers each group", [g for g in GROUPS if signed(**{g: (one[g],)}) == signed()], []),
        ("an export's digest never fits", signed() == e.listing_digest(e.Listing(
            "org-a", (), ARCHIVED, True, (), (), (), (), (), (), (), "", "", ""), groups=GROUPS), False),
        ("a record moves after what it speaks for", [row.path for row in sorted((
            Row("files", "portfolio", "p/_config/x/r.md", MOVES), Row("files", "project", "p/a/PROJECT.md", MOVES),
            Row("files", "project", "p/a/b/PROJECT.md", MOVES), Row("files", "project", "p/z.md", MOVES)), key=_turn)],
         ["p/z.md", "p/a/b/PROJECT.md", "p/a/PROJECT.md", "p/_config/x/r.md"]))
    wrong = [(what, got, want) for what, got, want in checks if got != want]
    for what, got, want in wrong:
        print(f"FAIL {what}: got {got!r}, want {want!r}")
    print(f"self-test: {len(checks) - len(wrong)} of {len(checks)} passed")
    return 1 if wrong else 0


# --------------------------------------------------------------------------- #
# The command line.
# --------------------------------------------------------------------------- #

class _Parser(argparse.ArgumentParser):
    def error(self, message):
        """argparse repeats what was typed after some of its messages; this never does."""
        kept = message if re.match(r"argument [^:]*: (expected|not allowed)|the following", message) else (
            message.split(":")[0])
        raise _refused("usage", f"{kept}.")


def _arguments(argv):
    p = _Parser(prog="dispose-organization.py", allow_abbrev=False,
                description="Preview, list or carry out the disposal of one archived organization's files.")
    p.add_argument("--org", metavar="ID", help="the organization's id")
    p.add_argument("--root", metavar="PROJECTS", help="the projects folder")
    p.add_argument("--workspace-root", metavar="WS", help="the workspace folder")
    p.add_argument("--config-root", metavar="DIR", help="the operator config's folder")
    p.add_argument("--memory-root", metavar="DIR", help="the memory store")
    act = p.add_mutually_exclusive_group()
    act.add_argument("--list-to", metavar="FILE", help="write every name, and the digest, to a new file")
    act.add_argument("--dispose", metavar="DIGEST", help="move the listed files to the Trash, after your sign-off")
    act.add_argument("--put-back", metavar="RUN", help="put back the files a disposal gathered")
    p.add_argument("--self-test", action="store_true", help="test what needs no workspace")
    args = p.parse_args(argv)
    given = [name for name, value in vars(args).items() if value not in (None, False)]
    if args.self_test:
        if len(given) > 1:
            p.error("argument --self-test: not allowed with another option")
        return args
    missing = [f"--{name.replace('_', '-')}" for name in ("org", "root", "workspace_root") if name not in given]
    if missing:
        p.error(f"the following arguments are required: {', '.join(missing)}")
    return args


def _run(act) -> int:
    """What an act answers, printed, and its exit code. Names go to the operator's own terminal."""
    try:
        result = act()
        for line in result.lines:
            print(sweep()._printable(line))
        return 0
    except Ended as exc:
        ended = exc
    except KeyboardInterrupt:
        ended = Ended(1, "interrupted", "stopped by hand. The preview says whether a run is unfinished.")
    except SystemExit as exc:                            # --help
        return exc.code if isinstance(exc.code, int) else 2
    except Exception:                                    # never a traceback: it would print paths
        ended = Ended(1, "internal")
    word = "DISPOSE-REFUSED" if ended.code == 2 else "DISPOSE-STOP"
    print(f"{word} class={ended.cls}" + (f": {ended.text}" if ended.text else ""), file=sys.stderr)
    if ended.lines and export()._who_asks() is None:
        for line in ended.lines:
            print(sweep()._printable(line), file=sys.stderr)
    return ended.code


def _act(argv) -> Result:
    args = _arguments(argv)
    if args.self_test:
        raise SystemExit(self_test())
    _outside_the_repository(args.root, args.workspace_root)
    asked = Asked(args.org, args.root, args.workspace_root, args.config_root, args.memory_root)
    if args.list_to is not None:
        return write_list(asked, args.list_to)
    if args.dispose is not None:
        _operator_only()                                 # before anything of the workspace is read
        return dispose(read(asked), args.dispose)
    if args.put_back is not None:
        return put_back(asked, args.put_back)
    return preview(asked)


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")
    return _run(lambda: _act(argv))


if __name__ == "__main__":
    sys.exit(main())
