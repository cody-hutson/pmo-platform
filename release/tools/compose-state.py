#!/usr/bin/env python3
"""compose-state.py — check, snapshot, filing record and read-back for the release
executor's composition execute step (Mode H).

Never writes the tracker: it reads it, writes only the proposal's evidence/ files,
and prints the restore commands Mode H runs on operator approval.
  seal --proposal DIR                 -> repo, per-draft sha256, tables sha256 (writes nothing)
  check --proposal DIR [--resume]     -> step 1: proposal_state/status, hashes, repo, namespaces, colours,
                                         draft labels, members' prior state, resume guard;
                                         exit 0 GO, 1 HALT, 2 usage
  snapshot --proposal DIR             -> evidence/snapshot.json, write-once (exit 2 if present)
  record --proposal DIR --draft F (--creating | --url URL) -> evidence/filed.json write-ahead
  verify --proposal DIR               -> evidence/verdict.json; bounded retry; exit 0 PASS, 1 MISMATCH, 2 usage
  restore-plan --proposal DIR         -> prints restore gh commands; prints nothing when restored
  --fixture JSON                      -> replaces every gh read (offline; used by --self-test)
  --self-test                         -> "PASS <arm>" per arm, then "SELF-TEST: n/n PASS"
Loads by path: rollup resolve_repo, _epic_child_set.child_set, check-label-parity REGISTERED_NAMESPACES.

The proposal this tool reads (the composition proposal the release planner's
composition mode writes; its schema and this parse contract must agree):

  DIR/SUMMARY.md
    Frontmatter, between the first two lines that read exactly three dashes, one
    `key: value` per line. Keys read here: repo, status, proposal_state, approved,
    approved_tables_sha256. Every other key is ignored.
    A `## Drafts` section whose first pipe table has the columns, located by
    header name and in any order: file, title, labels, intake_check,
    intake_sha256, approved_sha256. `file` is a path relative to DIR (normally
    issue-drafts/NNN-name.md). `labels` is comma-separated; each label exists, or
    is created by a label row, and then a label row for it names this draft as
    its member, since a created label is applied only to the members its rows
    name. `intake_check` begins with the word pass when the draft passed (a date
    may follow). A header with no rows is a proposal that files no new item and
    only wires membership.
    A `## Membership` section whose first pipe table has the columns member
    (header `member`, or one starting `draft`), mechanism, target, re-home, colour.
      member     a Drafts `file` value, or an existing issue number
      mechanism  native | label
      target     native: a Drafts `file` value or an existing issue number (the parent)
                 label:  the grouping label's full name
      re-home    yes | no (blank means no)
      colour     six hex digits, no leading hash, on a label row; blank or a dash otherwise.
                 Every label row for a label that does not exist states the same colour
                 (letter case aside), since the label is created once, in that colour
    Backticks around a cell value are ignored, and a number may carry a leading hash.
  DIR/issue-drafts/*.md      the literal draft bodies
  DIR/evidence/              written by this tool only: snapshot.json, filed.json, verdict.json

Hashes. Every hash is a hex SHA-256 over normalized UTF-8 text: CRLF and CR become
LF, and trailing whitespace at the end of the text is removed. Nothing else changes.
A draft's hash is over its file. approved_tables_sha256 is over the Drafts table
and then the Membership table, each row re-serialised from its stripped cells as
"| a | b |", separator rows dropped, the header rows kept, and the Drafts
intake_sha256 and approved_sha256 cells blanked, so it binds titles, labels,
membership, re-home flags and colours but not the hashes themselves.

Prior-state classes (check prints them; verify and restore-plan recompute them
from the snapshot): new (a draft, filed in this run) · link / apply (no prior
parent / no label in the namespace) · already (already the target) · queue
(another parent, or another label in the namespace, with re-home no) · rehome
(the same, with re-home yes). check reads them from live state. Under check
--resume it reads them after rewriting evidence/filed.json and through it: a
draft member or draft native target recorded filed resolves to its number, so a
member the halted run already wired reads already, and a filed draft not yet
wired reads new. A draft row's sub_issue_id stays null, as on a first run: the
new class reads the filed card's id itself. A resumed check's class can therefore
differ from the class verify recomputes from the snapshot, which still reads
every draft as new.

Python 3.9, stdlib only.

Usage:
  python3 release/tools/compose-state.py <subcommand> --proposal DIR [--fixture JSON]
  python3 release/tools/compose-state.py --self-test

Exit codes: 0 GO / PASS / done; 1 HALT (check) or MISMATCH (verify); 2 usage, an
unreadable proposal or an unreadable host read.
"""

import argparse
import contextlib
import datetime
import hashlib
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
from typing import Callable, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
ROLLUP_PATH = os.path.join(HERE, "compute-chain-head-rollup.py")
CHILD_SET_PATH = os.path.join(HERE, "_epic_child_set.py")
LABEL_PARITY_PATH = os.path.join(REPO_ROOT, "core", "deploy", "tools", "check-label-parity.py")

RETRY_BACKOFF = (5, 10, 20)  # seconds before each re-read of a MISMATCH
SEARCH_LIMIT = 1000          # a resume search returning this many rows may be truncated
HEX6 = re.compile(r"[0-9a-fA-F]{6}")
NUMBER = re.compile(r"#?(\d+)")

DRAFT_COLUMNS = ("file", "title", "labels", "intake_check", "intake_sha256", "approved_sha256")
DRAFT_HASH_COLUMNS = ("intake_sha256", "approved_sha256")
MEMBER_COLUMNS = ("member", "mechanism", "target", "re-home", "colour")
MEMBER_ALIASES = {"member": ("member", "draft"), "re-home": ("re-home", "rehome"),
                  "colour": ("colour", "color")}


class UsageError(Exception):
    """A usage error, an unreadable proposal or an unreadable host read (exit 2)."""


# ---- Contracts loaded by path ---------------------------------------------------

def _load(name: str, path: str, attribute: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise UsageError("cannot load %s" % os.path.relpath(path, REPO_ROOT))
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # a missing or broken contract stops the run
        raise UsageError("cannot load %s: %s" % (os.path.relpath(path, REPO_ROOT), exc))
    if not hasattr(module, attribute):
        raise UsageError("%s has no %s" % (os.path.relpath(path, REPO_ROOT), attribute))
    return module


def load_contracts():
    """(rollup module, child-set module, registered namespaces)."""
    rollup = _load("compose_rollup", ROLLUP_PATH, "resolve_repo")
    child = _load("compose_child_set", CHILD_SET_PATH, "child_set")
    parity = _load("compose_label_parity", LABEL_PARITY_PATH, "REGISTERED_NAMESPACES")
    namespaces = tuple(parity.REGISTERED_NAMESPACES)
    return rollup, child, namespaces


# ---- Hashing ---------------------------------------------------------------------

def normalize(data) -> bytes:
    text = data.decode("utf-8") if isinstance(data, (bytes, bytearray)) else str(data)
    text = text.replace("\r\n", "\n").replace("\r", "\n").rstrip()
    return text.encode("utf-8")


def sha256(data) -> str:
    return hashlib.sha256(normalize(data)).hexdigest()


# ---- Proposal parsing -------------------------------------------------------------

def _clean(cell: str) -> str:
    return cell.strip().strip("`").strip()


def _cells(line: str) -> List[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [c.strip() for c in body.split("|")]


def _is_separator(cells: Sequence[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-+:?", c.strip() or "-") for c in cells)


def parse_frontmatter(text: str) -> Dict[str, str]:
    lines = text.splitlines()
    out: Dict[str, str] = {}
    if not lines or lines[0].strip() != "---":
        return out
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return out


def section_table(text: str, heading: str) -> List[List[str]]:
    """The first pipe table under `## <heading>`, separator rows dropped."""
    rows: List[List[str]] = []
    inside = started = False
    for line in text.splitlines():
        if re.match(r"##\s", line):
            if inside:
                break
            inside = re.match(r"##\s+%s\s*$" % re.escape(heading), line, re.I) is not None
            continue
        if not inside:
            continue
        if line.lstrip().startswith("|"):
            started = True
            cells = _cells(line)
            if not _is_separator(cells):
                rows.append(cells)
        elif started:
            break
    return rows


def _column_index(header: Sequence[str], key: str) -> int:
    names = MEMBER_ALIASES.get(key, (key,))
    for i, cell in enumerate(header):
        label = _clean(cell).lower()
        if any(label.startswith(n) for n in names):
            return i
    raise UsageError("table has no %s column" % key)


class Proposal:
    def __init__(self, folder: str):
        self.folder = os.path.abspath(folder)
        self.summary_path = os.path.join(self.folder, "SUMMARY.md")
        if not os.path.isfile(self.summary_path):
            raise UsageError("no SUMMARY.md in the proposal folder")
        with open(self.summary_path, encoding="utf-8") as fh:
            self.text = fh.read()
        self.front = parse_frontmatter(self.text)
        self.drafts_rows = section_table(self.text, "Drafts")
        self.member_rows = section_table(self.text, "Membership")
        if not self.drafts_rows:
            raise UsageError("the Drafts table is missing")
        dh = self.drafts_rows[0]
        self.d_index = {k: _column_index(dh, k) for k in DRAFT_COLUMNS}
        self.drafts: List[Dict[str, object]] = []
        for row in self.drafts_rows[1:]:
            get = lambda k: _clean(row[self.d_index[k]]) if self.d_index[k] < len(row) else ""
            labels = [_clean(x) for x in get("labels").split(",") if _clean(x)]
            self.drafts.append({"file": get("file"), "title": get("title"), "labels": labels,
                                "intake_check": get("intake_check"),
                                "intake_sha256": get("intake_sha256").lower(),
                                "approved_sha256": get("approved_sha256").lower()})
        self.members: List[Dict[str, str]] = []
        if self.member_rows:
            mh = self.member_rows[0]
            m_index = {k: _column_index(mh, k) for k in MEMBER_COLUMNS}
            for row in self.member_rows[1:]:
                get = lambda k: _clean(row[m_index[k]]) if m_index[k] < len(row) else ""
                self.members.append({"member": get("member"), "mechanism": get("mechanism").lower(),
                                     "target": get("target"), "re-home": get("re-home").lower(),
                                     "colour": get("colour")})
        self.draft_files = [str(d["file"]) for d in self.drafts]

    # -- paths and evidence --
    def draft_path(self, rel: str) -> str:
        path = os.path.abspath(os.path.join(self.folder, rel))
        if os.path.commonpath([path, self.folder]) != self.folder:
            raise UsageError("draft path leaves the proposal folder: %s" % rel)
        return path

    def evidence(self, name: str) -> str:
        return os.path.join(self.folder, "evidence", name)

    def read_evidence(self, name: str, default):
        path = self.evidence(name)
        if not os.path.isfile(path):
            return default
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)

    def write_evidence(self, name: str, data) -> None:
        os.makedirs(os.path.join(self.folder, "evidence"), exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.join(self.folder, "evidence"), suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, self.evidence(name))

    # -- hashes --
    def draft_sha(self, rel: str) -> str:
        with open(self.draft_path(rel), "rb") as fh:
            return sha256(fh.read())

    def tables_sha(self) -> str:
        blank = {self.d_index[k] for k in DRAFT_HASH_COLUMNS}
        lines = []
        for r, row in enumerate(self.drafts_rows):
            cells = [("" if (r > 0 and i in blank) else c.strip()) for i, c in enumerate(row)]
            lines.append("| " + " | ".join(cells) + " |")
        for row in self.member_rows:
            lines.append("| " + " | ".join(c.strip() for c in row) + " |")
        return sha256("\n".join(lines))


def _number(value: str) -> Optional[int]:
    m = NUMBER.fullmatch(value.strip())
    return int(m.group(1)) if m else None


def namespace_of(label: str, namespaces: Sequence[str]) -> Optional[str]:
    for ns in namespaces:
        if label.startswith(ns) and len(label) > len(ns):
            return ns
    return None


# ---- Hosts ------------------------------------------------------------------------

def _label_names(issue: Dict) -> List[str]:
    out = []
    for lb in issue.get("labels") or []:
        out.append(lb.get("name", "") if isinstance(lb, dict) else str(lb))
    return out


class GhHost:
    """Every tracker read, through the gh CLI. Reads only."""

    def __init__(self, rollup):
        self.rollup = rollup
        self.gh = rollup.resolve_gh()

    def _run(self, args: List[str]) -> subprocess.CompletedProcess:
        return subprocess.run([self.gh] + args, capture_output=True, text=True)

    def _json(self, args: List[str]):
        res = self._run(args)
        if res.returncode != 0:
            raise UsageError("gh %s failed: %s" % (args[0], (res.stderr or res.stdout).strip()[:200]))
        return json.loads(res.stdout or "null")

    def _pages(self, endpoint: str) -> List[Dict]:
        pages = self._json(["api", endpoint, "--paginate", "--slurp"]) or []
        rows: List[Dict] = []
        for page in pages:
            rows.extend(page if isinstance(page, list) else [page])
        return rows

    def current_repo(self) -> str:
        return self.rollup.resolve_repo(None)

    def advance(self) -> None:
        return None

    def issue(self, repo: str, number: int) -> Dict:
        return self._json(["api", "repos/%s/issues/%d" % (repo, number)])

    def parent(self, repo: str, number: int) -> Optional[int]:
        owner, name = repo.split("/", 1)
        query = ("query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r)"
                 "{issue(number:$n){parent{number}}}}")
        data = self._json(["api", "graphql", "-f", "query=" + query, "-f", "o=" + owner,
                           "-f", "r=" + name, "-F", "n=%d" % number])
        node = (((data or {}).get("data") or {}).get("repository") or {}).get("issue")
        if node is None:
            raise UsageError("issue %d not readable in %s" % (number, repo))
        return (node.get("parent") or {}).get("number")

    def sub_issues(self, repo: str, number: int) -> List[int]:
        return [int(r["number"]) for r in self._pages("repos/%s/issues/%d/sub_issues" % (repo, number))]

    def label(self, repo: str, name: str) -> Optional[Dict]:
        res = self._run(["api", "repos/%s/labels/%s" % (repo, urllib.parse.quote(name, safe=""))])
        if res.returncode != 0:
            if "404" in (res.stderr or "") + (res.stdout or ""):
                return None
            raise UsageError("gh label read failed: %s" % (res.stderr or res.stdout).strip()[:200])
        return json.loads(res.stdout)

    def label_issues(self, repo: str, name: str) -> List[int]:
        rows = self._pages("repos/%s/issues?labels=%s&state=all&per_page=100"
                           % (repo, urllib.parse.quote(name, safe="")))
        return [int(r["number"]) for r in rows if "pull_request" not in r]

    def search(self, repo: str, title: str, since: str) -> List[Dict]:
        query = '"%s" in:title created:>=%s' % (title.replace('"', " "), since)
        rows = self._json(["issue", "list", "--repo", repo, "--state", "all", "--author", "@me",
                           "--search", query, "--limit", str(SEARCH_LIMIT),
                           "--json", "number,title,body,url"]) or []
        if len(rows) >= SEARCH_LIMIT:
            raise UsageError("resume search returned %d rows: possibly truncated" % len(rows))
        return rows


class FixtureHost:
    """Every tracker read, from a JSON fixture. A fixture may hold a "states" list:
    each verify attempt after the first advances to the next state (the last repeats)."""

    def __init__(self, data: Dict):
        self.states = data.get("states") or [data]
        self.index = 0
        self.repo = data.get("current_repo") or self.states[0].get("current_repo", "")

    @property
    def s(self) -> Dict:
        return self.states[self.index]

    def current_repo(self) -> str:
        return self.repo

    def advance(self) -> None:
        self.index = min(self.index + 1, len(self.states) - 1)

    def _issue(self, number: int) -> Dict:
        issue = (self.s.get("issues") or {}).get(str(number))
        if issue is None:
            raise UsageError("issue %d not in fixture" % number)
        return issue

    def issue(self, repo: str, number: int) -> Dict:
        return dict(self._issue(number), number=number)

    def parent(self, repo: str, number: int) -> Optional[int]:
        return self._issue(number).get("parent")

    def sub_issues(self, repo: str, number: int) -> List[int]:
        return sorted(int(n) for n, i in (self.s.get("issues") or {}).items() if i.get("parent") == number)

    def label(self, repo: str, name: str) -> Optional[Dict]:
        found = (self.s.get("labels") or {}).get(name)
        return None if found is None else dict(found, name=name)

    def label_issues(self, repo: str, name: str) -> List[int]:
        return sorted(int(n) for n, i in (self.s.get("issues") or {}).items() if name in _label_names(i))

    def search(self, repo: str, title: str, since: str) -> List[Dict]:
        return [r for r in self.s.get("search") or [] if title in r.get("title", "")]


# ---- Prior state ------------------------------------------------------------------

def classify(row: Dict[str, str], prior: Optional[Dict], namespaces: Sequence[str],
             filed: Optional[Dict] = None) -> str:
    """new · link · apply · already · queue · rehome (see the module docstring).

    filed is passed by check --resume only: a draft member, or a draft native target,
    that it records as filed resolves to that number through _resolve, and prior is
    then the filed card's live state. A filed draft reads already when it is wired,
    and new otherwise: it has no prior state of its own to queue or re-home, and new
    is the class whose step-4 call takes its number from evidence/filed.json. Without
    filed a draft never resolves, so the classes are those of a first run."""
    draft = _number(row["member"]) is None
    if _resolve(row["member"], filed or {}) is None:
        return "new"
    rehome = row["re-home"] == "yes"
    if row["mechanism"] == "native":
        parent = (prior or {}).get("parent")
        target = _resolve(row["target"], filed or {})
        if target is not None and parent == target:
            return "already"
        if draft:
            return "new"
        if parent is None:
            return "link"
        return "rehome" if rehome else "queue"
    label = row["target"]
    ns = namespace_of(label, namespaces)
    labels = (prior or {}).get("labels") or []
    if label in labels:
        return "already"
    if draft:
        return "new"
    if ns and any(x.startswith(ns) and x != label for x in labels):
        return "rehome" if rehome else "queue"
    return "apply"


def _prior(host, repo: str, number: int) -> Dict:
    issue = host.issue(repo, number)
    milestone = issue.get("milestone")
    return {"parent": host.parent(repo, number), "labels": sorted(_label_names(issue)),
            "milestone": milestone.get("title") if isinstance(milestone, dict) else milestone,
            "state": issue.get("state"), "id": issue.get("id"),
            "body_sha256": sha256(issue.get("body") or "")}


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---- Subcommands ------------------------------------------------------------------

def cmd_seal(prop: Proposal, host, out) -> int:
    drafts = {f: prop.draft_sha(f) for f in prop.draft_files}
    json.dump({"repo": host.current_repo(), "drafts": drafts,
               "approved_tables_sha256": prop.tables_sha()}, out, indent=2, sort_keys=True)
    out.write("\n")
    return 0


def cmd_check(prop: Proposal, host, namespaces: Sequence[str], resume: bool, out) -> int:
    halts: List[str] = []
    fr = prop.front
    allowed = ("approved", "partial") if resume else ("approved",)
    if fr.get("proposal_state", "") not in allowed:
        halts.append("proposal_state is %r, not %s" % (fr.get("proposal_state", ""), " or ".join(allowed)))
    if fr.get("status", "") != "active":
        halts.append("status is %r, not active: a stale proposal is not executed" % fr.get("status", ""))
    if not fr.get("approved", ""):
        halts.append("no approval date")
    if not prop.drafts and not prop.members:
        halts.append("the proposal files nothing and links nothing")
    repo = fr.get("repo", "")
    current = host.current_repo()
    if not repo or repo != current:
        halts.append("repo %r is not the current checkout's %r" % (repo, current))
    created_labels = {m["target"]: m["colour"] for m in prop.members if m["mechanism"] == "label"}
    for d in prop.drafts:
        f = str(d["file"])
        try:
            have = prop.draft_sha(f)
        except (OSError, UsageError) as exc:
            halts.append("draft %s unreadable: %s" % (f, exc))
            continue
        with open(prop.draft_path(f), "rb") as fh:
            if not normalize(fh.read()):
                halts.append("draft %s is empty" % f)
        if not str(d["intake_check"]).lower().startswith("pass"):
            halts.append("draft %s has no intake pass recorded" % f)
        if not d["title"]:
            halts.append("draft %s has no title" % f)
        if not d["labels"]:
            halts.append("draft %s carries no labels" % f)
        if not (have == d["intake_sha256"] == d["approved_sha256"]):
            halts.append("draft %s does not match its intake and approved hashes" % f)
    if prop.tables_sha() != fr.get("approved_tables_sha256", "").lower():
        halts.append("the Drafts or Membership table changed after approval")
    for m in prop.members:
        if m["mechanism"] not in ("native", "label"):
            halts.append("membership row %s: mechanism %r" % (m["member"], m["mechanism"]))
            continue
        if _number(m["member"]) is None and m["member"] not in prop.draft_files:
            halts.append("membership member %r is neither a draft nor a number" % m["member"])
        if m["re-home"] not in ("yes", "no", ""):
            halts.append("membership row %s: re-home %r" % (m["member"], m["re-home"]))
        if m["mechanism"] == "native":
            if _number(m["target"]) is None and m["target"] not in prop.draft_files:
                halts.append("membership target %r is neither a draft nor a number" % m["target"])
        else:
            if namespace_of(m["target"], namespaces) is None:
                halts.append("label %r is in no registered namespace" % m["target"])
            if not HEX6.fullmatch(m["colour"]):
                halts.append("label %r colour %r is not six hex digits" % (m["target"], m["colour"]))
    for d in prop.drafts:
        for lb in d["labels"]:
            if host.label(repo or current, lb) is not None:
                continue
            if lb not in created_labels:
                halts.append("draft %s label %r does not exist and this proposal does not create it"
                             % (d["file"], lb))
            # A created label is withheld at filing and applied only to the members its
            # label rows name, so a draft that carries it must be one of them.
            elif not any(m["mechanism"] == "label" and m["target"] == lb and m["member"] == d["file"]
                         for m in prop.members):
                halts.append("draft %s label %r is created by this proposal and no Membership row"
                             " for it names this draft" % (d["file"], lb))
    # A created label is created once, in one colour, and verify asserts the colour of every
    # label row for it, so the rows that create one label must state one colour. A label that
    # exists keeps the host's colour, which verify reads from the snapshot instead.
    stated: Dict[str, Dict[str, str]] = {}
    for m in prop.members:
        if m["mechanism"] == "label" and HEX6.fullmatch(m["colour"]):
            stated.setdefault(m["target"], {}).setdefault(m["colour"].lower(), m["colour"])
    for lb, colours in sorted(stated.items()):
        if len(colours) > 1 and host.label(repo or current, lb) is None:
            halts.append("label %r is created by this proposal and its Membership label rows state"
                         " different colours: %s" % (lb, ", ".join(repr(colours[k]) for k in sorted(colours))))
    def member_rows(resolved: Optional[Dict]) -> List[Dict]:
        rows = []
        for m in prop.members:
            n = _resolve(m["member"], resolved or {})
            prior = _prior(host, repo or current, n) if n is not None else None
            cls = classify(m, prior, namespaces, resolved) if m["mechanism"] in ("native", "label") else "invalid"
            # A draft row prints no id, resolved or not: step 4 reads a new card's id itself.
            sub_id = (prior or {}).get("id") if _number(m["member"]) is not None else None
            rows.append({"member": m["member"], "mechanism": m["mechanism"], "target": m["target"],
                         "class": cls, "sub_issue_id": sub_id})
        return rows

    # Without --resume the classes are read here, before the filing record is read,
    # and no draft resolves. Under --resume they are read after the record is
    # rewritten below, and through it, so a member the halted run wired reads already.
    rows = None if resume else member_rows(None)
    filed = prop.read_evidence("filed.json", {})
    resumed: Dict[str, str] = {}
    if filed and not resume:
        halts.append("evidence/filed.json is not empty: pass --resume to continue a halted run")
    elif filed and resume:
        by_file = {str(d["file"]): d for d in prop.drafts}
        for f, entry in sorted(filed.items()):
            if entry.get("state") == "filed":
                resumed[f] = "skip: filed as %s" % entry.get("number")
                continue
            d = by_file.get(f)
            since = str(entry.get("at", ""))[:10] or "1970-01-01"
            hits = [r for r in host.search(repo or current, str(d["title"]) if d else f, since)
                    if d and r.get("title") == d["title"] and sha256(r.get("body") or "") == d["approved_sha256"]]
            if len(hits) == 1:
                filed[f] = {"state": "filed", "number": int(hits[0]["number"]),
                            "url": hits[0].get("url", ""), "at": entry.get("at", "")}
                resumed[f] = "found: filed as %s" % hits[0]["number"]
            elif len(hits) > 1:
                halts.append("draft %s matches %d filed issues: resolve by hand" % (f, len(hits)))
            else:
                del filed[f]
                resumed[f] = "not found: treated as not filed"
        prop.write_evidence("filed.json", filed)
    if rows is None:
        rows = member_rows(filed)
    decision = "HALT" if halts else "GO"
    json.dump({"decision": decision, "halts": halts, "members": rows, "resume": resumed},
              out, indent=2, sort_keys=True)
    out.write("\n")
    return 1 if halts else 0


def cmd_snapshot(prop: Proposal, host, err) -> int:
    if os.path.exists(prop.evidence("snapshot.json")):
        err.write("evidence/snapshot.json exists: the snapshot is write-once\n")
        return 2
    repo = prop.front.get("repo", "")
    members = {}
    for m in prop.members:
        n = _number(m["member"])
        if n is not None and str(n) not in members:
            members[str(n)] = _prior(host, repo, n)
    labels = {}
    for m in prop.members:
        if m["mechanism"] == "label":
            found = host.label(repo, m["target"])
            labels[m["target"]] = {"exists": found is not None,
                                   "color": (found or {}).get("color")}
    prop.write_evidence("snapshot.json", {"taken_at": _now(), "repo": repo,
                                          "members": members, "labels": labels})
    return 0


def cmd_record(prop: Proposal, draft: str, creating: bool, url: Optional[str], err) -> int:
    if draft not in prop.draft_files:
        err.write("%s is not a Drafts file\n" % draft)
        return 2
    filed = prop.read_evidence("filed.json", {})
    if creating:
        if filed.get(draft, {}).get("state") == "filed":
            err.write("%s is already filed: it is not created again\n" % draft)
            return 2
        filed[draft] = {"state": "creating", "at": _now()}
    else:
        m = re.search(r"/issues/(\d+)/?$", url or "")
        if not m:
            err.write("--url does not end in /issues/<number>\n")
            return 2
        filed[draft] = {"state": "filed", "number": int(m.group(1)), "url": url, "at": _now()}
    prop.write_evidence("filed.json", filed)
    return 0


def _resolve(value: str, filed: Dict) -> Optional[int]:
    n = _number(value)
    if n is not None:
        return n
    entry = filed.get(value) or {}
    return entry.get("number") if entry.get("state") == "filed" else None


def _verify_once(prop: Proposal, host, namespaces, child, snapshot, filed) -> Tuple[List[str], List[Dict]]:
    repo = prop.front.get("repo", "")
    findings: List[str] = []
    queue: List[Dict] = []
    cache: Dict[int, Dict] = {}

    groups: Dict[Tuple[str, object], Dict] = {}

    def issue(n: int) -> Dict:
        if n not in cache:
            cache[n] = host.issue(repo, n)
        return cache[n]

    def group(kind: str, key) -> Dict:
        """One child-set read per grouping per attempt, however many members it has."""
        if (kind, key) not in groups:
            if kind == "native":
                native, label_only = child.child_set(key, [{"number": x} for x in host.sub_issues(repo, key)], [])
            else:
                native, label_only = child.child_set(0, [], [{"number": x} for x in host.label_issues(repo, key)])
            groups[(kind, key)] = child.union(native, label_only)
        return groups[(kind, key)]

    for d in prop.drafts:
        n = _resolve(str(d["file"]), filed)
        if n is None:
            findings.append("draft %s is not recorded as filed" % d["file"])
            continue
        got = issue(n)
        if not str(got.get("repository_url", "")).endswith("/repos/" + repo):
            findings.append("issue %d is not in %s" % (n, repo))
        if got.get("title") != d["title"]:
            findings.append("issue %d title differs from its approved title" % n)
        if sha256(got.get("body") or "") != d["approved_sha256"]:
            findings.append("issue %d body differs from its approved draft" % n)
        missing = [lb for lb in d["labels"] if lb not in _label_names(got)]
        if missing:
            findings.append("issue %d lacks label(s) %s" % (n, ", ".join(missing)))
    members_snap = snapshot.get("members") or {}
    labels_snap = snapshot.get("labels") or {}
    for m in prop.members:
        n = _resolve(m["member"], filed)
        if n is None:
            findings.append("member %s is not filed" % m["member"])
            continue
        prior = members_snap.get(str(n)) if _number(m["member"]) is not None else None
        cls = classify(m, prior, namespaces)
        if cls == "queue":
            queue.append({"member": m["member"], "mechanism": m["mechanism"], "target": m["target"],
                          "reason": "already has another parent or grouping label; re-home not approved"})
        if m["mechanism"] == "native":
            target = _resolve(m["target"], filed)
            have = host.parent(repo, n)
            if cls == "queue":
                if have != (prior or {}).get("parent"):
                    findings.append("member %d moved without an approved re-home" % n)
                continue
            if target is None or have != target:
                findings.append("member %d parent is %s, not %s" % (n, have, target))
                continue
            if n not in group("native", target):
                findings.append("member %d is not in %d's sub-issue read" % (n, target))
        else:
            label = m["target"]
            ns = namespace_of(label, namespaces) or label
            have = _label_names(issue(n))
            if cls == "queue":
                before = sorted(x for x in (prior or {}).get("labels") or [] if x.startswith(ns))
                if sorted(x for x in have if x.startswith(ns)) != before:
                    findings.append("member %d relabelled without an approved re-home" % n)
                continue
            if label not in have:
                findings.append("member %d lacks %s" % (n, label))
            if cls == "rehome" and any(x.startswith(ns) and x != label for x in have):
                findings.append("member %d still carries another label in %s" % (n, ns))
            if n not in group("label", label):
                findings.append("member %d is not in the %s label read" % (n, label))
    for m in prop.members:
        if m["mechanism"] != "label":
            continue
        found = host.label(repo, m["target"])
        before = labels_snap.get(m["target"]) or {}
        if found is None:
            findings.append("label %s does not exist" % m["target"])
            continue
        want = before.get("color") if before.get("exists") else m["colour"]
        if str(found.get("color", "")).lower() != str(want or "").lower():
            findings.append("label %s colour is %s, not %s" % (m["target"], found.get("color"), want))
    return sorted(set(findings)), queue


def cmd_verify(prop: Proposal, host, namespaces, child, sleep: Callable[[float], None]) -> int:
    snapshot = prop.read_evidence("snapshot.json", None)
    if snapshot is None:
        raise UsageError("no evidence/snapshot.json: run snapshot before filing")
    filed = prop.read_evidence("filed.json", {})
    attempts, waited = 0, []
    findings, queue = _verify_once(prop, host, namespaces, child, snapshot, filed)
    attempts += 1
    for delay in RETRY_BACKOFF:
        if not findings:
            break
        sleep(delay)
        waited.append(delay)
        host.advance()
        findings, queue = _verify_once(prop, host, namespaces, child, snapshot, filed)
        attempts += 1
    verdict = "MISMATCH" if findings else "PASS"
    prop.write_evidence("verdict.json", {"verdict": verdict, "attempts": attempts, "backoff": waited,
                                         "checked_at": _now(), "findings": findings,
                                         "disposition_queue": queue})
    return 1 if findings else 0


def cmd_restore_plan(prop: Proposal, host, namespaces, out) -> int:
    snapshot = prop.read_evidence("snapshot.json", None)
    if snapshot is None:
        raise UsageError("no evidence/snapshot.json: nothing to restore against")
    repo = prop.front.get("repo", "")
    filed = prop.read_evidence("filed.json", {})
    q = shlex.quote
    lines: List[str] = []
    for f, entry in sorted(filed.items()):
        if entry.get("state") != "filed":
            continue
        n = int(entry["number"])
        if host.issue(repo, n).get("state") != "closed":
            note = "Closed as not planned by the composition restore plan for %s." % os.path.basename(prop.folder)
            lines.append("gh issue close %d --repo %s --reason %s --comment %s"
                         % (n, q(repo), q("not planned"), q(note)))
    spaces = sorted({namespace_of(m["target"], namespaces) or m["target"]
                     for m in prop.members if m["mechanism"] == "label"})
    for key, before in sorted((snapshot.get("members") or {}).items(), key=lambda kv: int(kv[0])):
        n = int(key)
        now = _prior(host, repo, n)
        was = set(x for x in before.get("labels") or [] if any(x.startswith(s) for s in spaces))
        cur = set(x for x in now["labels"] if any(x.startswith(s) for s in spaces))
        for lb in sorted(cur - was):
            lines.append("gh issue edit %d --repo %s --remove-label %s" % (n, q(repo), q(lb)))
        for lb in sorted(was - cur):
            lines.append("gh issue edit %d --repo %s --add-label %s" % (n, q(repo), q(lb)))
        if now["parent"] != before.get("parent"):
            sid = before.get("id")
            if before.get("parent") is None:
                lines.append("gh api --method DELETE %s -F sub_issue_id=%s"
                             % (q("repos/%s/issues/%d/sub_issue" % (repo, now["parent"])), sid))
            else:
                lines.append("gh api --method POST %s -F sub_issue_id=%s -F replace_parent=true"
                             % (q("repos/%s/issues/%d/sub_issues" % (repo, before["parent"])), sid))
    for line in lines:
        out.write(line + "\n")
    return 0


# ---- CLI ---------------------------------------------------------------------------

def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--proposal", required=True, help="the approved proposal folder")
    common.add_argument("--fixture", help="a JSON fixture that replaces every gh read")
    p = argparse.ArgumentParser(prog="compose-state.py", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command")
    sub.add_parser("seal", parents=[common])
    c = sub.add_parser("check", parents=[common])
    c.add_argument("--resume", action="store_true")
    sub.add_parser("snapshot", parents=[common])
    r = sub.add_parser("record", parents=[common])
    r.add_argument("--draft", required=True)
    how = r.add_mutually_exclusive_group(required=True)
    how.add_argument("--creating", action="store_true")
    how.add_argument("--url")
    sub.add_parser("verify", parents=[common])
    sub.add_parser("restore-plan", parents=[common])
    return p


def main(argv: Optional[Sequence[str]] = None, _namespaces: Optional[Sequence[str]] = None,
         _sleep: Optional[Callable[[float], None]] = None) -> int:
    """_namespaces and _sleep are self-test seams only; the command line never sets them."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--self-test"]:
        return self_test()
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    if not args.command:
        _parser().print_usage(sys.stderr)
        return 2
    tool_error: Tuple[type, ...] = ()
    try:
        rollup, child, namespaces = load_contracts()
        tool_error = (rollup.ToolError,) if isinstance(getattr(rollup, "ToolError", None), type) else ()
        if _namespaces is not None:
            namespaces = tuple(_namespaces)
        if args.command == "record":  # reads no host, so it never resolves gh
            return cmd_record(Proposal(args.proposal), args.draft, args.creating, args.url, sys.stderr)
        if args.fixture:
            with open(args.fixture, encoding="utf-8") as fh:
                host = FixtureHost(json.load(fh))
            sleep = _sleep or (lambda s: None)
        else:
            host = GhHost(rollup)
            sleep = _sleep or time.sleep
        prop = Proposal(args.proposal)
        if args.command == "seal":
            return cmd_seal(prop, host, sys.stdout)
        if args.command == "check":
            return cmd_check(prop, host, namespaces, args.resume, sys.stdout)
        if args.command == "snapshot":
            return cmd_snapshot(prop, host, sys.stderr)
        if args.command == "verify":
            return cmd_verify(prop, host, namespaces, child, sleep)
        return cmd_restore_plan(prop, host, namespaces, sys.stdout)
    except (UsageError, OSError, ValueError, KeyError) as exc:
        sys.stderr.write("compose-state: %s\n" % exc)
        return 2
    except Exception as exc:  # the rollup's ToolError: gh or the repository unresolvable
        if tool_error and isinstance(exc, tool_error):
            sys.stderr.write("compose-state: %s\n" % exc)
            return 2
        raise


# ---- Self-test (offline; every read comes from a fixture) --------------------------

NS = ("theme:",)
REPO = "o/r"
GROUP_LABEL = "theme:alpha"


def _front(**over) -> Dict[str, str]:
    base = {"analysis_type": "composition", "work_item": "a grouping of lbl-a work",
            "created": "2026-12-11", "sunset": "2027-03-11", "status": "active",
            "proposal_state": "approved", "repo": REPO, "position": "grouping",
            "methodology": "Neutral", "grouping_kind": "feature", "approved": "2026-12-11"}
    base.update(over)
    return base


def _drafts() -> List[Tuple[str, str, List[str], bytes]]:
    return [("issue-drafts/001-group.md", "Group one", ["lbl-a", "lbl-b"], b"Grouping body.\n"),
            ("issue-drafts/002-member.md", "Member new", ["lbl-a"], b"Member body.\r\nSecond line.\r\n\r\n")]


def _members(rehome12: str = "no", colour: str = "a1b2c3") -> List[Tuple[str, str, str, str, str]]:
    return [("issue-drafts/002-member.md", "native", "issue-drafts/001-group.md", "no", "-"),
            ("11", "native", "issue-drafts/001-group.md", "no", "-"),
            ("12", "native", "issue-drafts/001-group.md", rehome12, "-"),
            ("13", "label", GROUP_LABEL, "no", colour)]


def _table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def _write_proposal(root: str, drafts=None, members=None, front=None) -> str:
    folder = os.path.join(root, "composition-fixture-2026-12-11")
    os.makedirs(os.path.join(folder, "issue-drafts"), exist_ok=True)
    drafts = _drafts() if drafts is None else drafts
    members = _members() if members is None else members
    rows = []
    for f, title, labels, body in drafts:
        with open(os.path.join(folder, f), "wb") as fh:
            fh.write(body)
        h = sha256(body)
        rows.append([f, title, ", ".join(labels), "pass 2026-12-11", h, h])
    d_table = _table(DRAFT_COLUMNS, rows)
    m_table = _table(MEMBER_COLUMNS, [list(m) for m in members])

    def render(fm: Dict[str, str]) -> str:
        head = "\n".join("%s: %s" % kv for kv in fm.items())
        return "---\n%s\n---\n\n## Drafts\n\n%s\n\n## Membership\n\n%s\n" % (head, d_table, m_table)

    fm = dict(_front(**(front or {})), approved_tables_sha256="")
    path = os.path.join(folder, "SUMMARY.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(render(fm))
    fm["approved_tables_sha256"] = Proposal(folder).tables_sha()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(render(fm))
    return folder


def _issue(title="", body="", labels=(), parent=None, state="open", repo=REPO, number=0) -> Dict:
    return {"title": title, "body": body, "labels": list(labels), "parent": parent, "state": state,
            "repository_url": "https://api.github.com/repos/" + repo, "id": 1000 + number,
            "milestone": None}


def _pre() -> Dict:
    return {"current_repo": REPO,
            "issues": {"11": _issue(number=11), "12": _issue(parent=99, number=12),
                       "13": _issue(number=13), "99": _issue(number=99)},
            "labels": {"lbl-a": {"color": "000000"}, "lbl-b": {"color": "111111"}}}


def _post(**over) -> Dict:
    state = {"current_repo": REPO,
             "issues": {"101": _issue("Group one", "Grouping body.", ["lbl-a", "lbl-b"], number=101),
                        "102": _issue("Member new", "Member body.\nSecond line.", ["lbl-a"], parent=101, number=102),
                        "11": _issue(parent=101, number=11), "12": _issue(parent=99, number=12),
                        "13": _issue(labels=[GROUP_LABEL], number=13), "99": _issue(number=99)},
             "labels": {"lbl-a": {"color": "000000"}, "lbl-b": {"color": "111111"},
                        GROUP_LABEL: {"color": "a1b2c3"}}}
    for key, value in over.items():
        number, field = key.split("__")
        state["issues"][number][field] = value
    return state


def _fixture(root: str, name: str, data: Dict) -> str:
    path = os.path.join(root, name + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    return path


def _run(argv: Sequence[str], ns: Optional[Sequence[str]] = NS, sleeps: Optional[List[float]] = None):
    out, err = io.StringIO(), io.StringIO()
    record = sleeps.append if sleeps is not None else (lambda s: None)
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = main(list(argv), _namespaces=ns, _sleep=record)
    return rc, out.getvalue(), err.getvalue()


def _executed(root: str, folder: str, before: Optional[Dict] = None) -> None:
    """check, snapshot and the two filing records, as Mode H steps 1 to 3 run them."""
    pre = _fixture(root, "pre", _pre() if before is None else before)
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", pre])
    assert rc == 0, "check did not GO: %s" % out
    assert _run(["snapshot", "--proposal", folder, "--fixture", pre])[0] == 0
    for f, n in (("issue-drafts/001-group.md", 101), ("issue-drafts/002-member.md", 102)):
        assert _run(["record", "--proposal", folder, "--draft", f, "--creating"])[0] == 0
        url = "https://github.com/%s/issues/%d" % (REPO, n)
        assert _run(["record", "--proposal", folder, "--draft", f, "--url", url])[0] == 0


def _verdict(folder: str) -> Dict:
    with open(os.path.join(folder, "evidence", "verdict.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _classes(out: str) -> Dict[str, str]:
    return {r["member"]: r["class"] for r in json.loads(out)["members"]}


def arm_load_contracts(root):
    rollup, child, ns = load_contracts()
    assert callable(rollup.resolve_repo) and callable(child.child_set)
    assert ns and all(isinstance(p, str) and p.endswith(":") for p in ns), ns
    native, label_only = child.child_set(1, [{"number": 2}], [{"number": 1}, {"number": 3}])
    assert sorted(native) == [2] and sorted(label_only) == [3]


def arm_labels_asserted(root):
    folder = _write_proposal(root)
    _executed(root, folder)
    rc, _, err = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", _post())])
    assert rc == 0, (err, _verdict(folder))
    assert _verdict(folder)["verdict"] == "PASS"


def arm_labels_missing(root):
    folder = _write_proposal(root)
    _executed(root, folder)
    rc, _, _ = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", _post(**{"102__labels": []}))])
    v = _verdict(folder)
    assert rc == 1 and any("lacks label" in f for f in v["findings"]), v


def arm_non_epic_kind(root):
    folder = _write_proposal(root, front={"grouping_kind": "feature"})
    pre = _fixture(root, "pre", _pre())
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", pre], ns=("theme:",))
    assert rc == 0 and json.loads(out)["decision"] == "GO", out
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", pre], ns=None)
    halts = json.loads(out)["halts"]
    assert rc == 1 and any("no registered namespace" in h for h in halts), halts


def arm_rehome_unflagged_queued(root):
    folder = _write_proposal(root)
    pre = _fixture(root, "pre", _pre())
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", pre])
    assert rc == 0 and _classes(out)["12"] == "queue" and _classes(out)["11"] == "link", out
    _executed(root, folder)
    assert _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", _post())])[0] == 0
    assert [q["member"] for q in _verdict(folder)["disposition_queue"]] == ["12"]
    rc, _, _ = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "moved", _post(**{"12__parent": 101}))])
    assert rc == 1 and any("without an approved re-home" in f for f in _verdict(folder)["findings"])


def arm_rehome_flagged(root):
    folder = _write_proposal(root, members=_members(rehome12="yes"))
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", _fixture(root, "pre", _pre())])
    assert rc == 0 and _classes(out)["12"] == "rehome", out
    _executed(root, folder)
    assert _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", _post(**{"12__parent": 101}))])[0] == 0
    assert _verdict(folder)["disposition_queue"] == []
    rc, _, _ = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "stay", _post())])
    assert rc == 1 and any("parent is 99" in f for f in _verdict(folder)["findings"])


def arm_resume_skips_filed(root):
    folder = _write_proposal(root)
    pre = _fixture(root, "pre", _pre())
    url = "https://github.com/%s/issues/101" % REPO
    assert _run(["record", "--proposal", folder, "--draft", "issue-drafts/001-group.md", "--url", url])[0] == 0
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", pre])
    assert rc == 1 and any("--resume" in h for h in json.loads(out)["halts"]), out
    folder2 = _write_proposal(os.path.join(root, "partial"), front={"proposal_state": "partial"})
    assert _run(["record", "--proposal", folder2, "--draft", "issue-drafts/001-group.md", "--url", url])[0] == 0
    rc, out, _ = _run(["check", "--proposal", folder2, "--fixture", pre, "--resume"])
    assert rc == 0 and json.loads(out)["resume"]["issue-drafts/001-group.md"].startswith("skip"), out
    rc, _, err = _run(["record", "--proposal", folder2, "--draft", "issue-drafts/001-group.md", "--creating"])
    assert rc == 2 and "already filed" in err


def arm_resume_creating_found(root):
    folder = _write_proposal(root, front={"proposal_state": "partial"})
    assert _run(["record", "--proposal", folder, "--draft", "issue-drafts/002-member.md", "--creating"])[0] == 0
    assert _run(["record", "--proposal", folder, "--draft", "issue-drafts/001-group.md", "--creating"])[0] == 0
    pre = _pre()
    # The issue the search finds is readable too: under --resume, check reads a found draft's live state.
    pre["issues"]["102"] = _issue("Member new", "Member body.\nSecond line.", ["lbl-a"], number=102)
    pre["search"] = [{"number": 102, "title": "Member new", "body": "Member body.\nSecond line.",
                      "url": "https://github.com/%s/issues/102" % REPO},
                     {"number": 150, "title": "Group one", "body": "A different body.",
                      "url": "https://github.com/%s/issues/150" % REPO}]
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", _fixture(root, "pre", pre), "--resume"])
    assert rc == 0, out
    with open(os.path.join(folder, "evidence", "filed.json"), encoding="utf-8") as fh:
        filed = json.load(fh)
    assert filed == {"issue-drafts/002-member.md": dict(filed["issue-drafts/002-member.md"], state="filed", number=102)}, filed


LABEL_MEMBERS = [("issue-drafts/002-member.md", "label", GROUP_LABEL, "no", "a1b2c3"),
                 ("13", "label", GROUP_LABEL, "no", "a1b2c3")]


def _halted(root: str, members=None) -> str:
    """Mode H steps 1 to 3 filed both drafts (101, 102), then the run halted inside
    step 4, so the proposal reads proposal_state: partial."""
    folder = _write_proposal(root, members=members)
    _executed(root, folder)
    path = os.path.join(folder, "SUMMARY.md")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text.replace("proposal_state: approved", "proposal_state: partial", 1))
    return folder


def _resume_check(root: str, folder: str, name: str, live: Dict) -> str:
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", _fixture(root, name, live), "--resume"])
    assert rc == 0, out
    return out


def arm_resume_wired_already(root):
    # A halt inside step 4, after 102 and 11 were linked to 101 and before 13 was labelled.
    live = _post(**{"13__labels": []})
    out = _resume_check(root, _halted(root), "wired", live)
    assert _classes(out) == {"issue-drafts/002-member.md": "already", "11": "already",
                             "12": "queue", "13": "apply"}, out
    rows = {r["member"]: r for r in json.loads(out)["members"]}
    # Its class was read from 102's live state; its id stays null, as the executor reference states.
    assert rows["issue-drafts/002-member.md"]["sub_issue_id"] is None and rows["11"]["sub_issue_id"] == 1011, out
    # A draft recorded creating, which this resume finds, resolves before any class is computed.
    found = os.path.join(root, "found")
    folder = _write_proposal(found, front={"proposal_state": "partial"})
    url = "https://github.com/%s/issues/101" % REPO
    assert _run(["record", "--proposal", folder, "--draft", "issue-drafts/001-group.md", "--url", url])[0] == 0
    assert _run(["record", "--proposal", folder, "--draft", "issue-drafts/002-member.md", "--creating"])[0] == 0
    hit = {"number": 102, "title": "Member new", "body": "Member body.\nSecond line.",
           "url": "https://github.com/%s/issues/102" % REPO}
    out = _resume_check(found, folder, "found", dict(live, search=[hit]))
    assert json.loads(out)["resume"]["issue-drafts/002-member.md"].startswith("found"), out
    assert _classes(out)["issue-drafts/002-member.md"] == "already" and _classes(out)["11"] == "already", out
    # A draft member on a label row.
    labelled = _halted(os.path.join(root, "label"), members=LABEL_MEMBERS)
    out = _resume_check(root, labelled, "labelled", _post(**{"102__labels": ["lbl-a", GROUP_LABEL]}))
    assert _classes(out) == {"issue-drafts/002-member.md": "already", "13": "already"}, out


def arm_resume_unwired_links(root):
    # A halt inside step 4 before any call: a filed draft still gets its call, never already or queue.
    live = _post(**{"102__parent": None, "11__parent": None, "13__labels": []})
    out = _resume_check(root, _halted(root), "unwired", live)
    assert _classes(out) == {"issue-drafts/002-member.md": "new", "11": "link",
                             "12": "queue", "13": "apply"}, out
    labelled = _halted(os.path.join(root, "label"), members=LABEL_MEMBERS)
    out = _resume_check(root, labelled, "unlabelled", _post(**{"13__labels": []}))
    assert _classes(out) == {"issue-drafts/002-member.md": "new", "13": "apply"}, out


def arm_snapshot_write_once(root):
    folder = _write_proposal(root)
    pre = _fixture(root, "pre", _pre())
    assert _run(["snapshot", "--proposal", folder, "--fixture", pre])[0] == 0
    with open(os.path.join(folder, "evidence", "snapshot.json"), "rb") as fh:
        first = fh.read()
    rc, _, err = _run(["snapshot", "--proposal", folder, "--fixture", _fixture(root, "post", _post())])
    with open(os.path.join(folder, "evidence", "snapshot.json"), "rb") as fh:
        assert rc == 2 and "write-once" in err and fh.read() == first


def arm_hash_bound(root):
    assert sha256(b"line one\r\nline two\r\n\r\n  ") == sha256("line one\nline two")
    assert sha256(b"a\rb\n") == sha256(b"a\nb") and sha256(b"a b") != sha256(b"a  b")
    folder = _write_proposal(root)
    rc, out, _ = _run(["seal", "--proposal", folder, "--fixture", _fixture(root, "pre", _pre())])
    sealed = json.loads(out)
    assert rc == 0 and sealed["repo"] == REPO
    assert sealed["drafts"]["issue-drafts/002-member.md"] == sha256("Member body.\nSecond line.")
    _executed(root, folder)
    assert _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", _post())])[0] == 0


def arm_hash_edited_draft(root):
    folder = _write_proposal(root)
    with open(os.path.join(folder, "issue-drafts", "002-member.md"), "ab") as fh:
        fh.write(b"An edit after approval.\n")
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", _fixture(root, "pre", _pre())])
    assert rc == 1 and any("002-member.md does not match" in h for h in json.loads(out)["halts"]), out


def arm_hash_edited_table(root):
    folder = _write_proposal(root)
    path = os.path.join(folder, "SUMMARY.md")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text.replace("| 12 | native | issue-drafts/001-group.md | no |",
                              "| 12 | native | issue-drafts/001-group.md | yes |"))
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", _fixture(root, "pre", _pre())])
    assert rc == 1 and any("changed after approval" in h for h in json.loads(out)["halts"]), out


def arm_repo_mismatch(root):
    folder = _write_proposal(root)
    pre = _pre()
    pre["current_repo"] = "o/elsewhere"
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", _fixture(root, "other", pre)])
    assert rc == 1 and any("current checkout" in h for h in json.loads(out)["halts"]), out
    _executed(root, folder)
    post = _post(**{"101__repository_url": "https://api.github.com/repos/o/elsewhere"})
    rc, _, _ = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", post)])
    assert rc == 1 and any("is not in " + REPO in f for f in _verdict(folder)["findings"])


def arm_colour_asserted(root):
    folder = _write_proposal(root)
    _executed(root, folder)
    assert _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", _post())])[0] == 0
    post = _post()
    post["labels"][GROUP_LABEL] = {"color": "ededed"}
    rc, _, _ = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "grey", post)])
    assert rc == 1 and any("colour is ededed" in f for f in _verdict(folder)["findings"])
    bad = _write_proposal(os.path.join(root, "bad"), members=_members(colour="a1b2"))
    rc, out, _ = _run(["check", "--proposal", bad, "--fixture", _fixture(root, "pre", _pre())])
    assert rc == 1 and any("six hex digits" in h for h in json.loads(out)["halts"]), out


def arm_retry_then_pass(root):
    folder = _write_proposal(root)
    _executed(root, folder)
    stale = _post(**{"102__labels": []})
    sleeps: List[float] = []
    fixture = _fixture(root, "lag", {"current_repo": REPO, "states": [stale, _post()]})
    rc, _, _ = _run(["verify", "--proposal", folder, "--fixture", fixture], sleeps=sleeps)
    v = _verdict(folder)
    assert rc == 0 and v["attempts"] == 2 and sleeps == [RETRY_BACKOFF[0]], (v, sleeps)
    sleeps = []
    rc, _, _ = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "stuck", stale)], sleeps=sleeps)
    assert rc == 1 and _verdict(folder)["attempts"] == 4 and sleeps == list(RETRY_BACKOFF)


def arm_restore_plan(root):
    folder = _write_proposal(root)
    _executed(root, folder)
    rc, out, _ = _run(["restore-plan", "--proposal", folder, "--fixture", _fixture(root, "post", _post())])
    lines = out.splitlines()
    assert rc == 0 and len(lines) == 4, lines
    assert sum(1 for x in lines if x.startswith("gh issue close") and "'not planned'" in x) == 2
    assert any(x.startswith("gh issue edit 13 ") and "--remove-label" in x for x in lines)
    assert any("--method DELETE" in x and "issues/101/sub_issue" in x and "sub_issue_id=1011" in x for x in lines)
    restored = _post(**{"101__state": "closed", "102__state": "closed", "11__parent": None, "13__labels": []})
    rc, out, _ = _run(["restore-plan", "--proposal", folder, "--fixture", _fixture(root, "restored", restored)])
    assert rc == 0 and out == "", out
    # Re-homed members: the prior parent is re-linked with replace_parent, and the
    # prior grouping label is put back in place of the applied one.
    members = [m if m[0] != "13" else m[:3] + ("yes",) + m[4:] for m in _members(rehome12="yes")]
    moved = _write_proposal(os.path.join(root, "rehome"), members=members)
    before = _pre()
    before["issues"]["13"]["labels"] = ["theme:beta"]
    _executed(root, moved, before)
    after = _post(**{"12__parent": 101})
    rc, out, _ = _run(["restore-plan", "--proposal", moved, "--fixture", _fixture(root, "moved", after)])
    lines = out.splitlines()
    assert rc == 0 and len(lines) == 6, lines
    assert any("--method POST" in x and "issues/99/sub_issues" in x and "sub_issue_id=1012" in x
               and x.endswith("-F replace_parent=true") for x in lines), lines
    assert any(x.startswith("gh issue edit 13 ") and "--add-label theme:beta" in x for x in lines), lines
    assert any(x.startswith("gh issue edit 13 ") and "--remove-label " + GROUP_LABEL in x for x in lines), lines
    back = dict(restored)
    back["issues"] = dict(restored["issues"], **{"12": _issue(parent=99, number=12),
                                                 "13": _issue(labels=["theme:beta"], number=13)})
    rc, out, _ = _run(["restore-plan", "--proposal", moved, "--fixture", _fixture(root, "back", back)])
    assert rc == 0 and out == "", out


def _carrying(draft: str, label: str) -> List[Tuple[str, str, List[str], bytes]]:
    """_drafts(), with one more label on one draft."""
    return [(f, t, labels + [label] if f == draft else labels, body) for f, t, labels, body in _drafts()]


def arm_created_label_not_member(root):
    # The grouping card's draft carries the label this proposal creates, but the only label
    # row names member 13. Step 3 withholds the label and step 4 applies it to 13 alone, so
    # the read-back would fail after filing: check halts before any write.
    folder = _write_proposal(root, drafts=_carrying("issue-drafts/001-group.md", GROUP_LABEL))
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", _fixture(root, "pre", _pre())])
    want = ["draft issue-drafts/001-group.md label %r is created by this proposal and no "
            "Membership row for it names this draft" % GROUP_LABEL]
    assert rc == 1 and json.loads(out)["halts"] == want, out


def arm_created_label_member(root):
    # The same created label on a draft that a label row names: check goes on, and the
    # read-back passes with the label applied by step 4.
    folder = _write_proposal(root, drafts=_carrying("issue-drafts/002-member.md", GROUP_LABEL),
                             members=LABEL_MEMBERS)
    _executed(root, folder)
    post = _post(**{"102__labels": ["lbl-a", GROUP_LABEL]})
    rc, _, err = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", post)])
    assert rc == 0, (err, _verdict(folder))


def arm_existing_label_not_member(root):
    # A label that exists before the run is filed at create, so a draft may carry it with no
    # label row of its own, even when another member's row targets it.
    folder = _write_proposal(root, drafts=_carrying("issue-drafts/001-group.md", GROUP_LABEL))
    before = _pre()
    before["labels"][GROUP_LABEL] = {"color": "a1b2c3"}
    _executed(root, folder, before)
    post = _post(**{"101__labels": ["lbl-a", "lbl-b", GROUP_LABEL]})
    rc, _, err = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", post)])
    assert rc == 0, (err, _verdict(folder))


def _two_rows(first: str, second: str) -> List[Tuple[str, str, str, str, str]]:
    """_members()'s native rows, then two label rows for one label: the grouping card's
    draft and member 13, each stating its own colour."""
    return [m for m in _members() if m[1] == "native"] + [
        ("issue-drafts/001-group.md", "label", GROUP_LABEL, "no", first),
        ("13", "label", GROUP_LABEL, "no", second)]


def arm_created_label_colours_differ(root):
    # Two label rows create one absent label in two colours. Step 4 creates it once, in one
    # colour, and verify asserts each row's colour, so no run could pass the read-back:
    # check halts before any write, naming the label and both colours.
    folder = _write_proposal(root, drafts=_carrying("issue-drafts/001-group.md", GROUP_LABEL),
                             members=_two_rows("5319e7", "0e8a16"))
    rc, out, _ = _run(["check", "--proposal", folder, "--fixture", _fixture(root, "pre", _pre())])
    want = ["label %r is created by this proposal and its Membership label rows state different "
            "colours: '0e8a16', '5319e7'" % GROUP_LABEL]
    assert rc == 1 and json.loads(out)["halts"] == want, out
    assert not os.path.exists(os.path.join(folder, "evidence")), "check wrote evidence"


def arm_created_label_colours_agree(root):
    # The same two rows in one colour: check goes on and the read-back passes. A colour
    # that differs only in letter case is the same colour, since verify compares colours
    # without case, so it does not halt either.
    folder = _write_proposal(root, drafts=_carrying("issue-drafts/001-group.md", GROUP_LABEL),
                             members=_two_rows("5319e7", "5319e7"))
    _executed(root, folder)
    post = _post(**{"101__labels": ["lbl-a", "lbl-b", GROUP_LABEL]})
    post["labels"][GROUP_LABEL] = {"color": "5319e7"}
    rc, _, err = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", post)])
    assert rc == 0, (err, _verdict(folder))
    cased = _write_proposal(os.path.join(root, "cased"),
                            drafts=_carrying("issue-drafts/001-group.md", GROUP_LABEL),
                            members=_two_rows("5319e7", "5319E7"))
    rc, out, _ = _run(["check", "--proposal", cased, "--fixture", _fixture(root, "pre", _pre())])
    assert rc == 0 and json.loads(out)["decision"] == "GO", out


def arm_existing_label_colours_differ(root):
    # A label that exists before the run keeps the host's colour: verify asserts the colour
    # the snapshot recorded, whatever its rows state. So two rows stating two other colours
    # do not halt check, and the read-back passes.
    folder = _write_proposal(root, drafts=_carrying("issue-drafts/001-group.md", GROUP_LABEL),
                             members=_two_rows("5319e7", "0e8a16"))
    before = _pre()
    before["labels"][GROUP_LABEL] = {"color": "a1b2c3"}
    _executed(root, folder, before)
    post = _post(**{"101__labels": ["lbl-a", "lbl-b", GROUP_LABEL]})
    rc, _, err = _run(["verify", "--proposal", folder, "--fixture", _fixture(root, "post", post)])
    assert rc == 0, (err, _verdict(folder))


ARMS = [("load-contracts", arm_load_contracts), ("labels-asserted", arm_labels_asserted),
        ("labels-missing", arm_labels_missing), ("non-epic-kind", arm_non_epic_kind),
        ("rehome-unflagged-queued", arm_rehome_unflagged_queued), ("rehome-flagged", arm_rehome_flagged),
        ("resume-skips-filed", arm_resume_skips_filed), ("resume-creating-found", arm_resume_creating_found),
        ("resume-wired-already", arm_resume_wired_already), ("resume-unwired-links", arm_resume_unwired_links),
        ("snapshot-write-once", arm_snapshot_write_once), ("hash-bound", arm_hash_bound),
        ("hash-edited-draft", arm_hash_edited_draft), ("hash-edited-table", arm_hash_edited_table),
        ("repo-mismatch", arm_repo_mismatch), ("colour-asserted", arm_colour_asserted),
        ("retry-then-pass", arm_retry_then_pass), ("restore-plan", arm_restore_plan),
        ("created-label-not-member", arm_created_label_not_member),
        ("created-label-member", arm_created_label_member),
        ("existing-label-not-member", arm_existing_label_not_member),
        ("created-label-colours-differ", arm_created_label_colours_differ),
        ("created-label-colours-agree", arm_created_label_colours_agree),
        ("existing-label-colours-differ", arm_existing_label_colours_differ)]


def self_test() -> int:
    passed = 0
    for name, arm in ARMS:
        root = tempfile.mkdtemp(prefix="compose-state-selftest-")
        try:
            arm(root)
        except Exception as exc:  # report every arm, then the summary
            print("FAIL %s: %s" % (name, exc or type(exc).__name__))
        else:
            passed += 1
            print("PASS %s" % name)
        finally:
            shutil.rmtree(root, ignore_errors=True)
    verdict = "PASS" if passed == len(ARMS) else "FAIL"
    print("SELF-TEST: %d/%d %s" % (passed, len(ARMS), verdict))
    return 0 if passed == len(ARMS) else 1


if __name__ == "__main__":
    sys.exit(main())
