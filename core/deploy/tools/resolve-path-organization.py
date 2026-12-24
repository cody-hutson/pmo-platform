#!/usr/bin/env python3
"""resolve-path-organization.py — which organization owns a destination path.

ADR-245 items 7-8; the portfolio composer's contract § 8; entity-field-schemas.md
§ 3.0d (ownership by entity) and § 3.20 (V-ORG-07). One deterministic answer to
"which organization owns this path", for the protection guards, the sweeps and an
operator. It classifies; it asserts nothing about what a consumer does with a class.

ORDER (first rung that applies decides):
  L   leak-risk, by path only: the generated needle list, the people roster, or a
      backup of either (a name in the primary's folder that, with at most one
      leading dot removed, is the primary's name or starts with it followed by a
      dot). Contents are never opened. Applies at every organization count. The
      workspace's own list and roster, anchored to --workspace-root, are always
      members, whatever the environment points the accessor at (the anchored floor).
  -   fewer than two organizations (counted by supersession-chain head, every
      lifecycle state): inert. One organization: every path resolves to it;
      none: every path is neutral. organization_count and rung `inert` tell an
      inert answer apart from a resolved or neutral one; lifecycle_state is `-`.
  R1  an Organization record's `owned_paths` (workspace-relative folders).
  R2  the project chain: the composer's project_organization(..., strict=True),
      its portfolio from project_portfolio(...).
  R3  the destination's frontmatter, then the payload's (the state after the
      write), dispatched on OWNERSHIP_CLASSES, the § 3.0d table.
  R4  neutral.
A carried key is never silently overridden: two rungs naming different heads are
`unreadable: conflicting` (14), and a payload whose key differs from the
destination's, or drops it, is `unreadable: payload-key-differs` (14). A
project's own PROJECT.md key is an input to R2, not a carried key: where R2
names a head and R1 is absent or names the same one, that record answers with
the head, and neither its frontmatter nor a payload for it is checked.

EXIT (any other code, 1 included, is an error, never a class):
  0 resolved · 10 neutral · 11 unassigned · 12 unreadable polluted ·
  13 unreadable unresolved · 14 unreadable conflicting or payload-key-differs ·
  15 unreadable neutral (on an entity or a binding) · 20 leak-risk ·
  2 usage or configuration · 3 path unresolvable.

OUTPUT. stdout is one TSV line: class, reason|-, organization_id|-,
lifecycle_state|-, rung. --json prints {class, reason, organization_id,
lifecycle_state, rung, organization_count, notices}. organization_id is the
answer, the machine interface, and the only field that names an organization;
callers read it into a variable and never echo it. stderr carries only
`RESOLVER-ERROR class=<usage|portfolio-scope|organization-records|owned-paths|
path|leak-risk-lib>` and, for a lone defective Organization record,
`RESOLVER-NOTICE class=defective-organization-record`; never a record, a path or
an organization id. No field ever carries a leak-risk path. --self-test prints
arm names only.

It composes compose-portfolio.py's binding API by path and defines no chain-head
rule and no portfolio-membership rule of its own. The instance-path library,
found beside this file's parent folder (in the repository and in the deployed
hooks layout alike), is used for the two leak-risk paths only, and only inside
_leak_risk_paths().

Binding API (load by path): resolve_path, resolve_org_value, run_context, Resolution,
EXIT_CODES, organization_home. run_context is for a caller that places many paths in one run: it
returns the folders the Organization records own, and resolve_path(..., context=) reuses what the
block has already read. Stdlib-only, Python 3.9.

ORGANIZATION HOME (organization_home; a binding only, no CLI). The folder that holds
one organization's own context files; the layout inside it is stated in
core/disciplines/memory-architecture.md. It is the first `owned_paths` entry, in
authored order, under --root of the chain's newest record, else of the newest
predecessor that declares one. None with fewer than two organizations (rung
`inert`), and none when no record of the chain declares an entry under --root.
Refused, as ResolverConfigError("organization-home", why): `platform-repository`,
`not-own` (it does not resolve at rung `owned-paths` to its own organization) or
`program-config` (an entry equal to or containing the program configuration folder).

CLI:
  resolve-path-organization.py <path> --root <projects-root> --workspace-root <ws>
                               [--payload <file>|-] [--json]
  resolve-path-organization.py --org <value> --root <projects-root>
                               --workspace-root <ws> [--json]
  resolve-path-organization.py --self-test
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import namedtuple
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from _frontmatter import (read_frontmatter, frontmatter_lines, frontmatter_end,  # noqa: E402
                          _strip_quotes)

EXIT_CODES = {("resolved", None): 0, ("neutral", None): 10, ("unassigned", None): 11,
              ("unreadable", "polluted"): 12, ("unreadable", "unresolved"): 13,
              ("unreadable", "conflicting"): 14, ("unreadable", "payload-key-differs"): 14,
              ("unreadable", "neutral"): 15, ("leak-risk", None): 20}
EXIT_USAGE, EXIT_PATH = 2, 3
Resolution = namedtuple("Resolution", "cls reason organization_id lifecycle_state rung "
                                      "organization_count notices")
NOTICE_CLASS = "defective-organization-record"
OWNER_KEY = "owner_org_id"

# § 3.0d "Ownership by entity", one row per entity (rows 2-9 of the schema table name
# eight entities in one row). The self-test holds this table equal to the schema's.
OWNERSHIP_CLASSES = {
    "Project": "inherited, keyed fallback",
    "Milestone": "inherited via project_id",
    "Workstream": "inherited via project_id",
    "Plan": "inherited via project_id",
    "Decision": "inherited via project_id",
    "RAID Item": "inherited via project_id",
    "Meeting": "inherited via project_id",
    "Resource": "inherited via project_id",
    "Artifact": "inherited via project_id",
    "Person": "keyed",
    "System": "keyed",
    "Vendor": "keyed",
    "Portfolio": "keyed",
    "Program": "inherited via portfolio_id",
    "Cross-Project Dependency": "inherited via from_entity_ref",
    "Cross-Project Resource Conflict": "inherited via person_id",
    "Strategic Initiative": "neutral by tier",
    "Work Item": "inherited by location",
    "Finding": "inherited via project_id",
    "Organization": "the partition",
}
INHERITED_REFERENCE = ("Cross-Project Dependency", "Cross-Project Resource Conflict")
# The schema the ownership-table self-test arm reads. In the repository it is core/schemas/,
# two levels above this file. The install co-deploys a copy beside this file in
# .claude/hooks/lib/, where that repository path does not exist, and runs --self-test there.
SCHEMA_NAME = "entity-field-schemas.md"


def schema_path(tools: Path = TOOLS):
    """The schema for the ownership-table arm: the repository copy first, then the copy beside
    the resolver. None when neither exists, which FAILs that arm; it is never a SKIP."""
    for candidate in (tools.parent.parent / "schemas" / SCHEMA_NAME, tools / SCHEMA_NAME):
        if candidate.is_file():
            return candidate
    return None


class ResolverConfigError(Exception):
    """Exit 2. args[0] is the class token."""


class ResolverPathError(Exception):
    """Exit 3. args[0] is the class token."""


_LOADED = {}


def _composer():
    """compose-portfolio.py, loaded once by path (the add-organization tool's pattern)."""
    name = "_resolve_path_organization_compose_portfolio"
    if name not in _LOADED:
        spec = importlib.util.spec_from_file_location(name, TOOLS / "compose-portfolio.py")
        if spec is None or spec.loader is None:
            raise ResolverConfigError("usage")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(name, None)
            raise
        _LOADED[name] = module
    return _LOADED[name]


# --------------------------------------------------------------------------- #
# Paths (D-7): resolve(strict=False), then the on-disk case of every existing part.
# --------------------------------------------------------------------------- #

def _normalize(p, listing=None) -> Path:
    """`listing` is a run_context's memo of os.listdir; without one every call lists afresh."""
    try:
        p = Path(os.path.abspath(os.fspath(p))).resolve(strict=False)
    except (OSError, RuntimeError, ValueError):
        raise ResolverPathError("path")
    parts = p.parts
    cur = Path(parts[0])
    for i, part in enumerate(parts[1:], 1):
        cand = cur / part
        if not os.path.lexists(cand):
            return cur.joinpath(*parts[i:])
        try:
            names = (listing or os.listdir)(cur)
        except OSError:
            return cur.joinpath(*parts[i:])
        if part not in names:
            same = [n for n in names if n.casefold() == part.casefold()]
            if len(same) == 1:
                try:
                    if os.path.samefile(cur / same[0], cand):
                        part = same[0]
                except OSError:
                    pass
        cur = cur / part
    return cur


def _case_insensitive(p: Path) -> bool:
    """A samefile probe on a swapped-case spelling of an existing component. Writes nothing."""
    cur = p
    while not cur.exists():
        if cur.parent == cur:
            return False
        cur = cur.parent
    while cur.parent != cur:
        swapped = cur.name.swapcase()
        if swapped != cur.name:
            alt = cur.parent / swapped
            try:
                return alt.exists() and os.path.samefile(alt, cur)
            except OSError:
                return False
        cur = cur.parent
    return False


def _fold(s: str, ci: bool) -> str:
    return s.casefold() if ci else s


def _contains(folder: Path, dest: Path, ci: bool) -> bool:
    """dest is folder or lies under it, compared segment by segment."""
    f, d = folder.parts, dest.parts
    return len(d) >= len(f) and all(_fold(a, ci) == _fold(b, ci) for a, b in zip(f, d))


def _same(a: Path, b: Path, ci: bool) -> bool:
    if len(a.parts) == len(b.parts) and _contains(a, b, ci):
        return True
    try:
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return False


# --------------------------------------------------------------------------- #
# Rung L.
# --------------------------------------------------------------------------- #

_LEAK_RISK_SH = r'''
set -u
. "$1" >/dev/null 2>&1 || exit 9
command -v pmo_localized_needles >/dev/null 2>&1 || exit 9
command -v pmo_people_roster_for >/dev/null 2>&1 || exit 9
ws="$2"
if [ -z "${PMO_INSTANCE_PATH:-}" ]; then
  PMO_INSTANCE_PATH="$(pmo_instance_path_for "$ws")" || exit 9
  export PMO_INSTANCE_PATH
fi
printf '%s\n%s\n' "$(pmo_localized_needles)" "$(pmo_people_roster_for "$ws")"
'''


def _floor_env(ws: Path) -> dict:
    """The anchored floor's call environment, built here and never inherited from the caller:
    the workspace root is --workspace-root, HOME is pinned as the commit hook's anchored read
    pins it, and PATH is fixed. No input the environment's read honors is in it."""
    return {"PATH": "/usr/bin:/bin", "HOME": "/var/empty", "CLAUDE_WORKSPACE_ROOT": str(ws)}


def _leak_risk_paths(ws: Path) -> dict:
    """{"needles": paths, "roster": paths} from the instance-path library, in two calls of
    one script; each member's paths are the environment's read, then the anchored floor's,
    once each. The environment's read inherits the caller's environment: it anchors the
    instance folder to --workspace-root unless PMO_INSTANCE_PATH is set, and honors an
    explicit PMO_LOCALIZED_NEEDLES or PMO_PEOPLE_ROSTER. The floor's read is a call of its
    own in _floor_env's environment, so its answer is the workspace's own list and roster
    whatever the caller's environment holds: an override adds a path to the rung and never
    removes the anchored one. A missing library, a failing or timed-out call, or an answer
    that is not exactly two non-empty lines is exit 3: the rung is never skipped."""
    lib = TOOLS.parent / "lib-instance-path.sh"
    if not lib.is_file():
        raise ResolverPathError("leak-risk-lib")
    answers = []
    for env in (None, _floor_env(ws)):           # None: the caller's environment
        try:
            proc = subprocess.run(["/bin/bash", "-c", _LEAK_RISK_SH, "resolve", str(lib),
                                   str(ws)], capture_output=True, text=True,
                                  errors="surrogateescape", timeout=60, env=env)
        except (OSError, subprocess.SubprocessError):
            raise ResolverPathError("leak-risk-lib")
        lines = proc.stdout.split("\n")
        if proc.returncode != 0 or len(lines) != 3 or lines[2] or not (lines[0] and lines[1]):
            raise ResolverPathError("leak-risk-lib")
        answers.append(lines[:2])
    return {member: tuple(dict.fromkeys(Path(answer[i]) for answer in answers))
            for i, member in enumerate(("needles", "roster"))}


def _is_backup_name(name: str, base: str) -> bool:
    """The one backup rule: with at most one leading dot removed, `name` is `base` or starts
    with `base.`; `base` itself is the primary, not a backup."""
    if name == base:
        return False
    bare = name[1:] if name.startswith(".") else name
    return bare == base or bare.startswith(base + ".")


def _leak_risk_member(dest: Path, paths: dict, ci: bool, normalize=_normalize):
    """needles | needles-backup | roster | roster-backup | None. A member's value is one
    path or a sequence of them; the primary itself is matched before any backup."""
    for member in ("needles", "roster"):
        found = paths[member]
        primaries = [normalize(p) for p in
                     ((found,) if isinstance(found, (str, os.PathLike)) else found)]
        if any(_same(dest, primary, ci) for primary in primaries):
            return member
        if any(_same(dest.parent, primary.parent, ci)
               and _is_backup_name(_fold(dest.name, ci), _fold(primary.name, ci))
               for primary in primaries):
            return member + "-backup"
    return None


# --------------------------------------------------------------------------- #
# Records.
# --------------------------------------------------------------------------- #

def _organizations(cp, root: Path) -> tuple:
    """(orgs, heads, count, notice classes); a malformed set is exit 2."""
    notices = []
    try:
        orgs = cp.discover_organization_records(root, notices=notices)
        heads = cp.organization_heads(orgs)
    except cp.PortfolioScopeError:
        raise ResolverConfigError("organization-records")
    return orgs, heads, len(set(heads.values())), [NOTICE_CLASS for _n in notices]


def _owned_paths(cp, root: Path, ws: Path, orgs: dict, heads: dict,
                 normalize=_normalize) -> list:
    """[(folder, head)] from every Organization record's `owned_paths`, read with the shared
    frontmatter reader and the composer's block parser. Anything but a list of text, or an
    item that is empty, absolute or has a `..` segment (V-ORG-07), is exit 2."""
    out = []
    for oid in sorted(orgs):
        path = root / orgs[oid][0]
        lines = frontmatter_lines(path=path)
        end = frontmatter_end(path=path)
        if lines is None or end is None:
            continue
        items = cp.parse_structured_fields("\n".join(lines[1:end]),
                                           ("owned_paths",)).get("owned_paths")
        if items is None or items == "" or items == {}:
            continue
        if not isinstance(items, list):
            raise ResolverConfigError("owned-paths")
        for item in items:
            if not isinstance(item, str):
                raise ResolverConfigError("owned-paths")
            rel = _strip_quotes(item.strip())
            if not rel or rel.startswith("/") or ".." in rel.split("/"):
                raise ResolverConfigError("owned-paths")
            out.append((normalize(ws / rel), heads[oid]))
    return out


def _scalars_from_text(text: str) -> tuple:
    """(keys, status) for a payload held in memory: read_frontmatter()'s rule over
    frontmatter_lines(text=) (the self-test holds the two equal)."""
    lines = frontmatter_lines(text=text)
    end = frontmatter_end(text=text)
    if end is None:
        return {}, "no-frontmatter"
    keys = {}
    for line in lines[1:end]:
        if line[:1].isspace() or ":" not in line:
            continue
        raw_key, raw_val = line.split(":", 1)
        key = raw_key.strip()
        if key and key not in keys:
            keys[key] = _strip_quotes(raw_val.strip())
    return keys, "ok"


def _state(orgs: dict, head):
    return orgs[head][1] if head in orgs else None


# --------------------------------------------------------------------------- #
# R3: one side (the destination or the payload) of the frontmatter rung.
# A side is ("key", head) | ("unkeyed", reason) | ("unreadable", reason) |
# ("neutral", reason) | ("none", None).
# --------------------------------------------------------------------------- #

def _from_disposition(disp: str, head, *, shared_page: bool) -> tuple:
    if disp == "ok":
        return "key", head
    if disp == "unkeyed":
        return "unkeyed", None
    if disp == "neutral":
        return ("neutral", None) if shared_page else ("unreadable", "neutral")
    return "unreadable", disp


def _project_row(cp, scalars: dict, ctx: dict) -> tuple:
    """§ 3.0d row 1 for a Project record not yet on disk (a payload, or a PROJECT.md the
    write creates): project_organization()'s strict rule and project_portfolio()'s
    one-active-portfolio rule, applied to the record's own scalars."""
    raw_pid = (scalars.get("portfolio_id") or "").strip()
    if raw_pid and not cp.PORTFOLIO_ID_RE.match(raw_pid):
        return "unreadable", "polluted"
    pid = raw_pid or None
    if pid is None:
        active = sorted({p for _r, p, st in ctx["records"] if st == "active"})
        pid = active[0] if len(active) == 1 else None
    pkeys = ctx["pkeys"]
    if pid is not None and pid not in pkeys:
        return "unreadable", "unresolved"
    raw, conflicting = pkeys.get(pid, (None, False)) if pid else (None, False)
    if conflicting:
        return "unreadable", "conflicting"
    if raw is None:
        raw = (scalars.get(OWNER_KEY) or "").strip() or None
    return _from_disposition(*cp.owner_key_disposition(raw, ctx["orgs"], ctx["heads"]),
                             shared_page=False)


def _side(cp, rel, scalars: dict, status: str, ctx: dict, *, destination: bool) -> tuple:
    orgs, heads = ctx["orgs"], ctx["heads"]
    et = (scalars.get("entity_type") or "").strip() if status == "ok" else ""
    if et:
        row = OWNERSHIP_CLASSES.get(et)
        if et == "Strategic Initiative":
            return "neutral", "neutral-by-tier"
        if et == "Project":
            return _project_row(cp, scalars, ctx)
        if et == "Organization":
            oid = (scalars.get("organization_id") or "").strip()
            return _from_disposition(*cp.owner_key_disposition(oid, orgs, heads),
                                     shared_page=False)
        if et == "Portfolio":
            pid = (scalars.get("portfolio_id") or "").strip()
            if ctx["pkeys"].get(pid, (None, False))[1]:
                return "unreadable", "conflicting"
            return _from_disposition(*cp.owner_key_disposition(scalars.get(OWNER_KEY),
                                                                orgs, heads), shared_page=False)
        if et == "Program":
            return _program(cp, scalars, ctx)
        if row == "keyed":
            return _from_disposition(*cp.owner_key_disposition(scalars.get(OWNER_KEY),
                                                                orgs, heads), shared_page=False)
        if et in INHERITED_REFERENCE:
            return "unkeyed", "inherited-reference"
        return "unkeyed", "anchor-not-located"
    if rel is not None:
        cls = cp.shared_record_class(rel, scalars, "no-frontmatter" if status == "no-file"
                                     else status)
        if cls == "shared-page":
            return _from_disposition(*cp.owner_key_disposition(scalars.get(OWNER_KEY),
                                                                orgs, heads), shared_page=True)
        if (status == "ok" and (scalars.get("portfolio_id") or "").strip()
                and not (scalars.get("project_id") or "").strip()):
            return _program(cp, scalars, ctx)
        parts = rel.split("/")
        if destination and len(parts) >= 3 and parts[0] == cp.CONFIG_DIRNAME:
            active = {p for _r, p, st in ctx["records"] if st == "active"}
            if parts[1] in active:
                raw, conflicting = ctx["pkeys"].get(parts[1], (None, False))
                if conflicting:
                    return "unreadable", "conflicting"
                return _from_disposition(*cp.owner_key_disposition(raw, orgs, heads),
                                         shared_page=False)
    return "none", None


def _program(cp, scalars: dict, ctx: dict) -> tuple:
    """A Program inherits its Portfolio's key through portfolio_id (§ 3.0d row 14)."""
    pid = (scalars.get("portfolio_id") or "").strip()
    if not pid:
        return "unkeyed", "anchor-not-located"
    if not cp.PORTFOLIO_ID_RE.match(pid):
        return "unreadable", "polluted"
    if pid not in ctx["pkeys"]:
        return "unreadable", "unresolved"
    raw, conflicting = ctx["pkeys"][pid]
    if conflicting:
        return "unreadable", "conflicting"
    return _from_disposition(*cp.owner_key_disposition(raw, ctx["orgs"], ctx["heads"]),
                             shared_page=False)


def _combine(dest_side: tuple, pay_side) -> tuple:
    """-> (cls, reason, head, rung). The payload is the state after the write: when one side
    is unkeyed the other decides; differing keys, or a payload dropping the destination's
    key (a payload with no frontmatter at all included), are payload-key-differs; an
    unreadable side is reported, destination first."""
    if pay_side is None:
        side, rung = dest_side, "destination-frontmatter"
    elif dest_side[0] == "none":
        side, rung = pay_side, "payload-frontmatter"
    else:
        for s in (dest_side, pay_side):
            if s[0] == "unreadable":
                return "unreadable", s[1], None, ("destination-frontmatter" if s is dest_side
                                                  else "payload-frontmatter")
        d_set, p_set = dest_side[0] in ("key", "neutral"), pay_side[0] in ("key", "neutral")
        if d_set and p_set:
            if dest_side != pay_side:
                return "unreadable", "payload-key-differs", None, "payload-frontmatter"
            side, rung = dest_side, "destination-frontmatter"
        elif d_set:
            return "unreadable", "payload-key-differs", None, "payload-frontmatter"
        elif p_set:
            side, rung = pay_side, "payload-frontmatter"
        elif pay_side[1]:
            side, rung = pay_side, "payload-frontmatter"
        else:
            side, rung = dest_side, "destination-frontmatter"
    kind, value = side
    if kind == "key":
        return "resolved", None, value, rung
    if kind == "unkeyed":
        return "unassigned", value, None, rung
    if kind == "neutral":
        return "neutral", value, None, rung
    if kind == "unreadable":
        return "unreadable", value, None, rung
    return "neutral", None, None, "none"


# --------------------------------------------------------------------------- #
# The two binding entries.
# --------------------------------------------------------------------------- #

def _answer(cls, reason, head, rung, count, notices, orgs) -> Resolution:
    state = _state(orgs, head) if (head is not None and rung != "inert") else None
    return Resolution(cls, reason, head, state, rung, count, list(notices))


def _roots(root, workspace_root, normalize=_normalize) -> tuple:
    if root is None or workspace_root is None:
        raise ResolverConfigError("usage")
    r, ws = normalize(root), normalize(workspace_root)
    if not r.is_dir() or not ws.is_dir():
        raise ResolverPathError("path")
    if not _contains(ws, r, _case_insensitive(ws)):
        raise ResolverConfigError("usage")
    return r, ws


class _RunContext:
    """What run_context hands back. `owned_paths` is `[(folder, head)]`, _owned_paths' own
    answer; `root` and `workspace_root` are the two roots as resolved. Everything else is the
    block's memory: directory listings, and the answer (or the error) of each read that is the
    same for every path of one run. Each is read when it is first needed, so a malformed
    Portfolio record still changes no answer that rung L or R1 settles."""

    def __init__(self, root, workspace_root):
        self._asked = (os.fspath(root), os.fspath(workspace_root)) if (
            root is not None and workspace_root is not None) else None
        self._listings, self._fixed, self._answers, self._open = {}, {}, {}, True
        self._root, self._ws = _roots(root, workspace_root, self._place)
        self._ci = _case_insensitive(self._ws)

    def _bound(self, root, workspace_root) -> tuple:
        """(root, workspace root, case-insensitive). A closed block, or roots other than the
        block's own, is a usage error: its memory answers for one pair of roots."""
        if not self._open or root is None or workspace_root is None or (
                os.fspath(root), os.fspath(workspace_root)) != self._asked:
            raise ResolverConfigError("usage")
        return self._root, self._ws, self._ci

    def _listing(self, folder):
        key = str(folder)
        if key not in self._listings:
            self._listings[key] = frozenset(os.listdir(folder))
        return self._listings[key]

    def _place(self, p) -> Path:
        return _normalize(p, self._listing)

    def _record(self, p) -> Path:
        """_place for a path many destinations share: a record, or a leak-risk home."""
        key = os.fspath(p)
        if key not in self._fixed:
            self._fixed[key] = self._place(p)
        return self._fixed[key]

    def _once(self, fn, *args):
        """fn's answer, or its error, from the block's one call of it."""
        name = fn.__name__
        if name not in self._answers:
            try:
                self._answers[name] = (fn(*args), None)
            except Exception as exc:
                self._answers[name] = (None, exc)
        value, error = self._answers[name]
        if error is not None:
            raise error.with_traceback(None)
        return value

    def _close(self) -> None:
        self._open = False
        for memo in (self._listings, self._fixed, self._answers):
            memo.clear()

    @property
    def root(self) -> Path:
        return self._root

    @property
    def workspace_root(self) -> Path:
        return self._ws

    @property
    def owned_paths(self) -> list:
        root, ws, _ci = self._bound(*(self._asked or (None, None)))
        cp = _composer()
        orgs, heads, _count, _notices = self._once(_organizations, cp, root)
        return list(self._once(_owned_paths, cp, root, ws, orgs, heads, self._place))


@contextlib.contextmanager
def run_context(*, root, workspace_root):
    """One run over many paths of one tree. Inside the block, resolve_path(..., context=ctx)
    answers as it does without one, and reads each directory listing, the leak-risk homes, the
    Organization and Portfolio records and the owned paths once. Nothing inside the block is
    read again, so a tree that changes meanwhile is judged as the block first saw it; nothing
    outlives the block. Raises what resolve_path raises for its roots."""
    ctx = _RunContext(root, workspace_root)
    try:
        yield ctx
    finally:
        ctx._close()


def _call(fn, *args):
    return fn(*args)


def resolve_path(destination, *, root, workspace_root, payload=None, payload_text=None,
                 leak_risk=None, context=None) -> Resolution:
    """The organization that owns `destination`. `payload` is a file holding the content to
    be written there, or `payload_text` that content itself (the CLI's `--payload -`).
    `leak_risk` is an optional precomputed {"needles": path or paths, "roster": path or
    paths} (pass _leak_risk_paths' own answer to keep the anchored floor), else the
    instance-path library is asked. `context` is an open run_context of the same two roots.
    Raises ResolverConfigError (2) or ResolverPathError (3)."""
    if context is None:
        root, ws = _roots(root, workspace_root)
        ci = _case_insensitive(ws)
        once, place, record = _call, _normalize, _normalize
    else:
        root, ws, ci = context._bound(root, workspace_root)
        once, place, record = context._once, context._place, context._record
    if payload is not None:
        ppath = Path(os.path.abspath(os.fspath(payload)))
        if not ppath.is_file():
            raise ResolverPathError("path")
        try:
            payload_text = ppath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            raise ResolverPathError("path")
    dest = place(destination)

    # Rung L — before anything organizational, at every count.
    member = _leak_risk_member(dest, leak_risk if leak_risk is not None
                               else once(_leak_risk_paths, ws), ci, record)
    if member is not None:
        return Resolution("leak-risk", member, None, None, "leak-risk", None, [])

    cp = _composer()
    orgs, heads, count, notices = once(_organizations, cp, root)
    if count <= 1:                                   # D-9: inert
        if count == 1:
            return _answer("resolved", None, next(iter(set(heads.values()))), "inert",
                           count, notices, orgs)
        return _answer("neutral", None, None, "inert", count, notices, orgs)

    # R1 — owned_paths.
    hits = sorted({h for folder, h in once(_owned_paths, cp, root, ws, orgs, heads, place)
                   if _contains(folder, dest, ci)})
    if len(hits) > 1:
        return _answer("unreadable", "conflicting", None, "owned-paths", count, notices, orgs)
    r1 = hits[0] if hits else None

    # Is the destination in a project? (reads its PROJECT.md only; no Portfolio walk)
    in_project = cp.project_organization(dest, root, {}, orgs, heads)[2] is not None
    rel = dest.relative_to(root).as_posix() if _contains(root, dest, False) else None
    dest_scalars, dest_status = read_frontmatter(dest) if dest.is_file() else ({}, "no-file")
    pay = _scalars_from_text(payload_text) if payload_text is not None else None

    if r1 is not None and not in_project:
        return _r1_against_keys(cp, r1, dest_scalars, pay, count, notices, orgs, heads)

    # Everything past here needs the Portfolio records, read only now, so a malformed one
    # cannot change an answer settled at rung L or R1.
    try:
        records = once(cp.discover_portfolio_records, root)
    except cp.PortfolioScopeError:
        raise ResolverConfigError("portfolio-scope")
    pkeys = once(cp.portfolio_owner_keys, root, records)
    ctx = {"orgs": orgs, "heads": heads, "records": records, "pkeys": pkeys}

    # R2 — the project chain, strict.
    if in_project:
        pid = cp.project_portfolio(dest, root, records)
        disp, head, _prj = cp.project_organization(dest, root, pkeys, orgs, heads,
                                                   portfolio_id=pid, strict=True)
        if disp == "ok":
            if r1 is not None and head != r1:
                return _answer("unreadable", "conflicting", None, "owned-paths+project-chain",
                               count, notices, orgs)
            # The project's own key is an input to the chain, not a key a record carries.
            own = _is_project_record(_prj, dest, ci, record)
            if r1 is not None:
                if own:
                    return _answer("resolved", None, r1, "owned-paths", count, notices, orgs)
                return _r1_against_keys(cp, r1, dest_scalars, pay, count, notices, orgs, heads)
            if own:
                return _answer("resolved", None, head, "project-chain", count, notices, orgs)
            return _r1_against_keys(cp, head, dest_scalars, pay, count, notices, orgs, heads,
                                    rung="project-chain",
                                    conflict_rung="project-chain+frontmatter")
        if disp == "unkeyed":
            if r1 is not None:
                return _r1_against_keys(cp, r1, dest_scalars, pay, count, notices, orgs, heads)
            return _answer("unassigned", None, None, "project-chain", count, notices, orgs)
        return _answer("unreadable", disp, None, "project-chain", count, notices, orgs)

    # R3 — destination, then payload, frontmatter.
    d_side = _side(cp, rel, dest_scalars, dest_status, ctx, destination=True)
    p_side = (_side(cp, rel, pay[0], pay[1], ctx, destination=False)
              if pay is not None else None)
    cls, reason, head, rung = _combine(d_side, p_side)
    if rung == "none":
        return _answer("neutral", None, None, "none", count, notices, orgs)      # R4
    return _answer(cls, reason, head, rung, count, notices, orgs)


def _is_project_record(prj, dest, ci, normalize=_normalize) -> bool:
    """`dest` is the project's own PROJECT.md, the record the chain was read from."""
    return prj is not None and _same(normalize(prj), dest, ci)


def _r1_against_keys(cp, r1, dest_scalars, pay, count, notices, orgs, heads, *,
                     rung="owned-paths",
                     conflict_rung="owned-paths+frontmatter") -> Resolution:
    """`rung` decided head `r1`: R1 by default, or R2's chain head. A carried owner key, in
    the destination or the payload, that names another head is a conflict at
    `conflict_rung` (D-4 on R3, for owned_paths and for the chain alike)."""
    for scalars in (dest_scalars, pay[0] if pay is not None else {}):
        disp, head = cp.owner_key_disposition(scalars.get(OWNER_KEY), orgs, heads)
        if disp == "ok" and head != r1:
            return _answer("unreadable", "conflicting", None, conflict_rung,
                           count, notices, orgs)
    return _answer("resolved", None, r1, rung, count, notices, orgs)


def resolve_org_value(value, *, root) -> Resolution:
    """An organization value (a tracker binding, a tag header) judged by the composer's
    owner-key table and normalized to its chain head. Raises ResolverConfigError (2) or
    ResolverPathError (3)."""
    r = _normalize(root)
    if not r.is_dir():
        raise ResolverPathError("path")
    cp = _composer()
    orgs, heads, count, notices = _organizations(cp, r)
    disp, head = cp.owner_key_disposition(value, orgs, heads)
    if count <= 1:
        if disp == "ok":
            return _answer("resolved", None, head, "inert", count, notices, orgs)
        if disp == "unkeyed":
            if count == 1:
                return _answer("resolved", None, next(iter(set(heads.values()))), "inert",
                               count, notices, orgs)
            return _answer("neutral", None, None, "inert", count, notices, orgs)
        return _answer("unreadable", disp, None, "inert", count, notices, orgs)
    if disp == "ok":
        return _answer("resolved", None, head, "org-value", count, notices, orgs)
    if disp == "unkeyed":
        return _answer("unassigned", None, None, "org-value", count, notices, orgs)
    return _answer("unreadable", disp, None, "org-value", count, notices, orgs)


# --------------------------------------------------------------------------- #
# The organization home (binding only).
# --------------------------------------------------------------------------- #

HOME_CLASS = "organization-home"
# This file's path in the platform repository: the mark of a checkout of it, a linked
# worktree included. Read from the home upward, so the rule is the same whether this copy
# runs in the repository or in the deployed hooks layout, which holds no git metadata.
REPOSITORY_MARK = "core/deploy/tools/resolve-path-organization.py"


def _in_platform_repository(path: Path) -> bool:
    return any((folder / REPOSITORY_MARK).is_file() for folder in (path, *path.parents))


def organization_home(organization_id, *, root, workspace_root, leak_risk=None):
    """The home folder of `organization_id`'s chain as an absolute Path, or None (see
    ORGANIZATION HOME above). The folder need not exist. "Under --root" is judged on the
    resolved path, so an entry linked out of --root is not a home. `leak_risk` is passed to
    resolve_path. Raises ResolverConfigError for the three refusals, for an id no
    Organization record carries (`usage`) and for a malformed record set or `owned_paths`,
    and ResolverPathError as resolve_path does."""
    root, ws = _roots(root, workspace_root)
    cp = _composer()
    orgs, heads, count, _notices = _organizations(cp, root)
    if count <= 1:                    # no home
        return None
    if organization_id not in heads:
        raise ResolverConfigError("usage")
    ci = _case_insensitive(ws)
    config = _normalize(root / cp.CONFIG_DIRNAME)
    owner = cur = heads[organization_id]
    under = []
    while cur is not None and not under:
        # One record at a time, so its entries keep the order they were authored in.
        folders = [f for f, _h in _owned_paths(cp, root, ws, {cur: orgs[cur]}, heads)]
        if any(_contains(f, config, ci) for f in folders):
            raise ResolverConfigError(HOME_CLASS, "program-config")
        under = [f for f in folders if _contains(root, f, ci)]
        cur = orgs[cur][2]
    if not under:
        return None
    home = under[0]
    if _in_platform_repository(home):
        raise ResolverConfigError(HOME_CLASS, "platform-repository")
    res = resolve_path(home, root=root, workspace_root=ws, leak_risk=leak_risk)
    if (res.cls, res.rung, res.organization_id) != ("resolved", "owned-paths", owner):
        raise ResolverConfigError(HOME_CLASS, "not-own")
    return home


def exit_code(res: Resolution) -> int:
    return EXIT_CODES.get((res.cls, res.reason), EXIT_CODES.get((res.cls, None), 1))


def render(res: Resolution, as_json: bool) -> str:
    if as_json:
        return json.dumps({"class": res.cls, "reason": res.reason,
                           "organization_id": res.organization_id,
                           "lifecycle_state": res.lifecycle_state, "rung": res.rung,
                           "organization_count": res.organization_count,
                           "notices": res.notices}, sort_keys=True)
    return "\t".join(v if v else "-" for v in (res.cls, res.reason, res.organization_id,
                                                 res.lifecycle_state, res.rung))


# --------------------------------------------------------------------------- #
# Self-test: hermetic temp trees, synthetic org-a / org-b only. Prints arm names only.
# --------------------------------------------------------------------------- #

def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _org_record(oid: str, state: str = "active", owned=(), supersedes=None) -> str:
    lines = ["---", "entity_type: Organization", f"organization_id: {oid}",
             f"lifecycle_state: {state}", f'organization_name: "Organization {oid[-1].upper()}"']
    if supersedes:
        lines.append(f"supersedes: {supersedes}")
    if owned:
        lines.append("owned_paths:")
        lines += [f'  - "{p}"' for p in owned]
    return "\n".join(lines + ["---", f"# {oid}", ""])


def _record(**kv) -> str:
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in kv.items()) + "---\n# record\n"


def _base_tree(ws: Path, *, orgs=("org-a", "org-b")) -> Path:
    root = ws / "projects"
    owned = {"org-a": ("work/org-a",), "org-b": ("work/org-b",)}
    for oid in orgs:
        _write(root, f"_config/{oid}.md", _org_record(oid, owned=owned.get(oid, ())))
    _write(root, "_config/port-a/portfolio-record.md",
           _record(entity_type="Portfolio", portfolio_id="port-a", lifecycle_state="active",
                   owner_org_id="org-a"))
    _write(root, "_config/port-b/portfolio-record.md",
           _record(entity_type="Portfolio", portfolio_id="port-b", lifecycle_state="active",
                   owner_org_id="org-b"))
    _write(root, "proj-b/PROJECT.md", _record(entity_type="Project", project_id="proj-b",
                                              portfolio_id="port-b"))
    return root


def _run(ws: Path, root: Path, dest, **kw) -> tuple:
    kw.setdefault("leak_risk", {"needles": ws / "inst" / "needles.txt",
                                "roster": ws / "inst" / "roster.yaml"})
    try:
        res = resolve_path(dest, root=root, workspace_root=ws, **kw)
    except ResolverConfigError:
        return 2, None
    except ResolverPathError:
        return 3, None
    return exit_code(res), res


def _st_order(ws: Path) -> bool:
    root = _base_tree(ws)
    _write(root, "_pmo/terms.md", _record(title="Terms", owner_org_id="org-a"))
    got = [_run(ws, root, ws / "work/org-a/notes.md"),
           _run(ws, root, root / "proj-b/01-Governance/x.md"),
           _run(ws, root, root / "_pmo/terms.md"),
           _run(ws, root, root / "_pmo/new.md", payload_text=_record(title="N",
                                                                     owner_org_id="org-b")),
           _run(ws, root, ws / "README.md")]
    want = [(0, "org-a", "owned-paths"), (0, "org-b", "project-chain"),
            (0, "org-a", "destination-frontmatter"), (0, "org-b", "payload-frontmatter"),
            (10, None, "none")]
    return all(rc == w[0] and res and res.organization_id == w[1] and res.rung == w[2]
               for (rc, res), w in zip(got, want))


def _st_conflict(ws: Path) -> bool:
    """A project inside org-a's owned folder whose chain names org-b: 14; control: 0."""
    root = _base_tree(ws)
    _write(root, "_config/org-a.md", _org_record("org-a", owned=("projects/home-a",)))
    project = "home-a/proj-c/PROJECT.md"
    _write(root, project, _record(entity_type="Project", project_id="proj-c",
                                  portfolio_id="port-b"))
    rc, res = _run(ws, root, root / "home-a/proj-c/x.md")
    planted = rc == 14 and res.rung == "owned-paths+project-chain"
    _write(root, project, _record(entity_type="Project", project_id="proj-c",
                                  portfolio_id="port-a"))
    rc2, res2 = _run(ws, root, root / "home-a/proj-c/x.md")
    return planted and rc2 == 0 and res2.organization_id == "org-a"


def _st_classes(ws: Path) -> bool:
    root = _base_tree(ws)
    cases = {
        "_pmo/people/a.md": (_record(entity_type="Person", person_id="person-a-001"), 11),
        "_pmo/people/b.md": (_record(entity_type="Person", owner_org_id="org-a # note"), 12),
        "_pmo/people/c.md": (_record(entity_type="Person", owner_org_id="org-ghost"), 13),
        "_pmo/people/d.md": (_record(entity_type="Person", owner_org_id="neutral"), 15),
        "_pmo/terms-n.md": (_record(title="T", owner_org_id="neutral"), 10),
        "_pmo/terms-u.md": (_record(title="T"), 11),
        "loose/raid.md": (_record(entity_type="RAID Item", project_id="proj-z"), 11),
        "loose/dep.md": (_record(entity_type="Cross-Project Dependency"), 11),
        "loose/si.md": (_record(entity_type="Strategic Initiative"), 10),
    }
    for rel, (text, _want) in cases.items():
        _write(root, rel, text)
    ok = all(_run(ws, root, root / rel)[0] == want for rel, (_t, want) in cases.items())
    reasons = (_run(ws, root, root / "loose/raid.md")[1].reason == "anchor-not-located"
               and _run(ws, root, root / "loose/dep.md")[1].reason == "inherited-reference"
               and _run(ws, root, root / "loose/si.md")[1].reason == "neutral-by-tier")
    absent = _run(ws, root, root / "_pmo/not-yet.md")[0] == 11
    return ok and reasons and absent


def _st_strict(ws: Path) -> bool:
    root = _base_tree(ws)
    want = {"port-a": (0, "org-a"), "port-a # moved": (12, None), "port-zz": (13, None)}
    for i, (key, (code, oid)) in enumerate(want.items()):
        _write(root, f"proj-s{i}/PROJECT.md", _record(entity_type="Project",
                                                      project_id=f"proj-s{i}",
                                                      portfolio_id=key, owner_org_id="org-b"))
        rc, res = _run(ws, root, root / f"proj-s{i}/x.md")
        if rc != code or (oid and res.organization_id != oid):
            return False
    return True


def _st_inert(ws: Path) -> bool:
    one = ws / "one"
    root1 = one / "projects"
    _write(root1, "_config/org-a.md", _org_record("org-a", state="closed"))
    rc1, res1 = _run(one, root1, one / "anything.md")
    zero = ws / "zero"
    root0 = zero / "projects"
    root0.mkdir(parents=True)
    rc0, res0 = _run(zero, root0, zero / "anything.md")
    return (rc1 == 0 and res1.rung == "inert" and res1.lifecycle_state is None
            and res1.organization_count == 1 and rc0 == 10 and res0.rung == "inert")


def _st_leak_risk(ws: Path) -> bool:
    root = _base_tree(ws)
    inst = ws / "inst"
    want = {"needles.txt": "needles", "needles.txt.bak.20260101T000000Z": "needles-backup",
            ".needles.txt.tmp-1": "needles-backup", "roster.yaml": "roster",
            ".roster.yaml": "roster-backup", "needles.txtx": None, "xneedles.txt": None}
    for name, member in want.items():
        rc, res = _run(ws, root, inst / name)
        if member is None and rc == 20:
            return False
        if member is not None and (rc != 20 or res.reason != member or res.organization_id):
            return False
    return True


def _st_backup_rule() -> bool:
    base = "needles.txt"
    want = {base: False, f"{base}.bak.20260101T000000Z": True, f".{base}.tmp-1": True,
            f".{base}": True, f"{base}.exempt": True, f"{base}x": False, f"x{base}": False}
    return all(_is_backup_name(n, base) is w for n, w in want.items())


def _st_library_call(ws: Path) -> bool:
    keep = {k: os.environ.get(k) for k in ("PMO_LOCALIZED_NEEDLES", "PMO_PEOPLE_ROSTER",
                                           "PMO_INSTANCE_PATH")}
    try:
        os.environ["PMO_LOCALIZED_NEEDLES"] = str(ws / "n.txt")
        os.environ["PMO_PEOPLE_ROSTER"] = str(ws / "r.yaml")
        os.environ.pop("PMO_INSTANCE_PATH", None)
        got = _leak_risk_paths(ws)
        explicit = got["needles"][0] == ws / "n.txt" and got["roster"][0] == ws / "r.yaml"
        os.environ.pop("PMO_LOCALIZED_NEEDLES")
        os.environ.pop("PMO_PEOPLE_ROSTER")
        anchored = _leak_risk_paths(ws)
        floor = all(set(anchored[m]) <= set(got[m]) for m in anchored)   # kept under overrides
        return explicit and floor and all(_contains(ws, p, False)
                                          for paths in anchored.values() for p in paths)
    finally:
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _st_org_value(ws: Path) -> bool:
    root = _base_tree(ws)
    _write(root, "_config/org-c.md", _org_record("org-c", supersedes="org-a"))
    ok = (exit_code(resolve_org_value("org-a", root=root)) == 0
          and resolve_org_value("org-a", root=root).organization_id == "org-c"
          and exit_code(resolve_org_value("", root=root)) == 11
          and exit_code(resolve_org_value("neutral", root=root)) == 15
          and exit_code(resolve_org_value("org-ghost", root=root)) == 13)
    one = ws / "one" / "projects"
    _write(one, "_config/org-a.md", _org_record("org-a"))
    return (ok and exit_code(resolve_org_value("org-ghost", root=one)) == 13
            and exit_code(resolve_org_value("neutral", root=one)) == 15
            and exit_code(resolve_org_value("", root=one)) == 0)


def schema_table_parity(schema_text: str) -> list:
    """Mismatches between OWNERSHIP_CLASSES and the § 3.0d 'Ownership by entity' table."""
    rows, inside = {}, False
    for line in schema_text.splitlines():
        if line.startswith("**Ownership by entity"):
            inside = True
            continue
        if inside and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 3 or cells[0] in ("#", "---") or set(cells[0]) <= {"-"}:
                continue
            for entity in cells[1].split(", "):
                rows[entity.strip()] = cells[2].replace("`", "").strip()
        elif inside and rows and not line.strip().startswith("|"):
            break
    return sorted(f"{e}: table {OWNERSHIP_CLASSES.get(e)!r}, schema {rows.get(e)!r}"
                  for e in set(rows) | set(OWNERSHIP_CLASSES)
                  if OWNERSHIP_CLASSES.get(e) != rows.get(e))


def _st_ownership_table(tools: Path = TOOLS) -> bool:
    path = schema_path(tools)
    if path is None:
        return False
    text = path.read_text(encoding="utf-8")
    anchor = "| 20 | Organization |"
    planted = text.replace(anchor, "| 21 | Planted Entity | keyed | x | never |\n" + anchor, 1)
    return not schema_table_parity(text) and planted != text and bool(
        schema_table_parity(planted))


def _st_payload_text(ws: Path) -> bool:
    texts = [_record(entity_type="Person", owner_org_id="org-a"),
             "---\ntitle: \"Quoted\"\n  indented: no\nkey:   spaced  \n---\nbody: not a key\n",
             "no fence\nkey: value\n", "---\nunclosed: yes\n"]
    for i, text in enumerate(texts):
        path = _write(ws, f"p{i}.md", text)
        if _scalars_from_text(text) != read_frontmatter(path):
            return False
    return True


def _st_case_variant(ws: Path) -> bool:
    root = _base_tree(ws)
    (ws / "work/org-b").mkdir(parents=True, exist_ok=True)
    if not _case_insensitive(ws):
        return True          # a case-sensitive volume has no case variant to test
    rc, res = _run(ws, root, ws / "WORK/ORG-B/x.md")
    return rc == 0 and res.organization_id == "org-b"


def _st_run_context(ws: Path) -> bool:
    """R-CTX: a tree where every rung answers; each path answers the same with and without a
    block, and owned_paths is _owned_paths' answer. A malformed Portfolio record changes no
    answer R1 settles, inside a block as outside one. A closed block, or other roots, is a
    usage error."""
    root = _base_tree(ws)
    _write(root, "_config/org-c.md", _org_record("org-c", state="closed", owned=("work/org-c",)))
    files = {"proj-b/01-Governance/x.md": "x\n",
             "proj-u/PROJECT.md": _record(entity_type="Project", project_id="proj-u",
                                          portfolio_id="port-a # moved"),
             "proj-u/x.md": "x\n",
             "_pmo/terms.md": _record(title="T", owner_org_id="org-a"),
             "_pmo/terms-n.md": _record(title="T", owner_org_id="neutral"),
             "_pmo/terms-u.md": _record(title="T"),
             "_pmo/people/p.md": _record(entity_type="Person", owner_org_id="org-ghost"),
             "loose/si.md": _record(entity_type="Strategic Initiative"),
             "loose/plain.md": "plain\n"}
    for rel, text in files.items():
        _write(root, rel, text)
    for rel in ("work/org-a/a.md", "work/org-b/b.md", "work/org-c/c.md", "inst/needles.txt",
                "inst/roster.yaml.bak"):
        _write(ws, rel, "x\n")
    _write(ws, "work/org-a/keyed-b.md", _record(title="K", owner_org_id="org-b"))
    paths = sorted(p for p in ws.rglob("*") if p.is_file()) + [ws / "not/yet.md"]
    leak = {"needles": ws / "inst/needles.txt", "roster": ws / "inst/roster.yaml"}

    def answers(**kw) -> list:
        return [_run(ws, root, p, leak_risk=leak, **kw) for p in paths]

    plain = answers()
    cp = _composer()
    orgs, heads, _count, _notices = _organizations(cp, root)
    with run_context(root=root, workspace_root=ws) as ctx:
        same = answers(context=ctx) == plain
        owned = ctx.owned_paths == _owned_paths(cp, root, ws, orgs, heads) and len(
            ctx.owned_paths) == 3
        other = _run(ws, root / "_pmo", ws / "README.md", context=ctx)[0] == 2
    closed = _run(ws, root, ws / "README.md", context=ctx)[0] == 2
    rungs = {res.rung for rc, res in plain if res is not None}
    every = {"leak-risk", "owned-paths", "owned-paths+frontmatter", "project-chain",
             "destination-frontmatter", "none"} <= rungs
    _write(root, "_config/port-x.md", _record(entity_type="Portfolio", portfolio_id="Port X",
                                              lifecycle_state="active"))
    with run_context(root=root, workspace_root=ws) as ctx:
        lazy = [(_run(ws, root, p, context=c)[0]) for c in (None, ctx, ctx)
                for p in (ws / "work/org-a/a.md", root / "loose/plain.md")]
    return same and owned and other and closed and every and lazy == [0, 2] * 3


def _st_organization_home(ws: Path) -> bool:
    """The rule, the inert answer and one refusal, so the deployed copy proves them too."""
    leak = {"needles": ws / "inst" / "needles.txt", "roster": ws / "inst" / "roster.yaml"}

    def home(root, oid):
        try:
            return organization_home(oid, root=root, workspace_root=ws, leak_risk=leak)
        except ResolverConfigError as exc:
            return exc.args
    root = _base_tree(ws, orgs=("org-a",))
    _write(root, "_config/org-a.md", _org_record("org-a", owned=("projects/org-a",)))
    if home(root, "org-a") is not None:
        return False
    _write(root, "_config/org-b.md", _org_record("org-b", owned=("work/org-b",)))
    if home(root, "org-a") != root / "org-a" or home(root, "org-b") is not None:
        return False
    _write(root, "_config/org-b.md", _org_record("org-b", owned=("projects",)))
    return home(root, "org-b") == (HOME_CLASS, "program-config")


def _self_test() -> int:
    arms = [("order", _st_order), ("conflict", _st_conflict), ("classes", _st_classes),
            ("strict", _st_strict), ("inert", _st_inert), ("leak-risk", _st_leak_risk),
            ("library-call", _st_library_call), ("org-value", _st_org_value),
            ("payload-text", _st_payload_text), ("case-variant", _st_case_variant),
            ("run-context", _st_run_context), ("organization-home", _st_organization_home)]
    failed = []
    for name, fn in arms:
        with tempfile.TemporaryDirectory(prefix="resolver-selftest-") as tmp:
            try:
                ok = fn(Path(tmp).resolve())
            except Exception:
                ok = False
        if not ok:
            failed.append(name)
    for name, fn in (("backup-rule", _st_backup_rule), ("ownership-table", _st_ownership_table)):
        try:
            ok = fn()
        except Exception:
            ok = False
        if not ok:
            failed.append(name)
    names = [n for n, _f in arms] + ["backup-rule", "ownership-table"]
    if failed:
        for name in failed:
            print(f"FAIL {name}")
        return 1
    print("resolve-path-organization self-test OK (" + " / ".join(names) + ")")
    return 0


# --------------------------------------------------------------------------- #
# CLI.
# --------------------------------------------------------------------------- #

class _Parser(argparse.ArgumentParser):
    def error(self, message):            # argparse's own text would echo argument values
        raise ResolverConfigError("usage")


def main(argv=None) -> int:
    try:
        parser = _Parser(add_help=True, description="Which organization owns a path.")
        parser.add_argument("destination", nargs="?")
        parser.add_argument("--root")
        parser.add_argument("--workspace-root")
        parser.add_argument("--payload")
        parser.add_argument("--org")
        parser.add_argument("--json", action="store_true")
        parser.add_argument("--self-test", action="store_true")
        args = parser.parse_args(argv)
        if args.self_test:
            return _self_test()
        if args.root is None or args.workspace_root is None:
            raise ResolverConfigError("usage")
        if args.org is not None:
            if args.destination is not None or args.payload is not None:
                raise ResolverConfigError("usage")
            _roots(args.root, args.workspace_root)
            res = resolve_org_value(args.org, root=args.root)
        else:
            if args.destination is None:
                raise ResolverConfigError("usage")
            payload = payload_text = None
            if args.payload == "-":
                payload_text = sys.stdin.read()
            elif args.payload is not None:
                payload = args.payload
            res = resolve_path(args.destination, root=args.root,
                               workspace_root=args.workspace_root, payload=payload,
                               payload_text=payload_text)
        for _n in res.notices:
            print(f"RESOLVER-NOTICE class={NOTICE_CLASS}", file=sys.stderr)
        print(render(res, args.json))
        return exit_code(res)
    except ResolverConfigError as exc:
        print(f"RESOLVER-ERROR class={exc.args[0] if exc.args else 'usage'}", file=sys.stderr)
        return EXIT_USAGE
    except ResolverPathError as exc:
        print(f"RESOLVER-ERROR class={exc.args[0] if exc.args else 'path'}", file=sys.stderr)
        return EXIT_PATH
    except SystemExit as exc:            # --help
        return exc.code if isinstance(exc.code, int) else EXIT_USAGE
    except Exception:                    # never a traceback: it would print paths
        return 1


if __name__ == "__main__":
    sys.exit(main())
