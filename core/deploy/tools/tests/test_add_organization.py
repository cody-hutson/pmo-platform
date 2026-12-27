#!/usr/bin/env python3
"""test_add_organization.py — drives the add-organization tool's operator command
end to end, on temp copies of the composer fixtures.

WHY THIS SUITE EXISTS, AND WHY IT IS NOT THE TOOL'S OWN SELF-TEST. The tool's
self-test exercises its spec checks, rendering and plan order as functions. This
suite runs what the operator runs: the tool's CLI, then the portfolio composer's
CLI on the result, exit codes included. Each arm plants the failure one of the
tool's promises exists to catch, beside a control that shows the arm can pass:

  * the operator's Person, then the Organization record, then the Person's key, in
    one gated run (ac1_create_order); a spec the entity rules refuse writes nothing
    (ac1_protection_refused);
  * a mapping that leaves a record out lists it by path and never guesses, and every
    key is written by the migration harness (ac2_incomplete_mapping); an open
    initiative's sponsor, active or proposed, moves to sponsor_external and rolls
    back, and a closed one is reported, byte-unchanged (ac2_sponsor_move);
  * the composer's un-migrated stop clears, graded by an oracle that imports neither
    the tool nor the composer (ac3_stop_clears); a key naming a superseded
    organization counts by its chain head, through either supersession carrier, the
    `supersedes:` scalar or a SUPERSEDES relationships entry (ac3_superseded_head);
  * adding the first organization changes nothing a single-organization install
    reads (ac4_single_org_noop);
  * rollback sets the creates aside and deletes nothing (int_rollback_retires_creates);
    the tool writes no owner key itself (int_no_direct_key_write); and a root or a
    spec inside the platform repository is refused (int_root_refused);
  * a write the OS refuses, through the tool's apply and its --rollback
    pass-through, names its record relative to --root, never an absolute machine
    path, and exits 1 with no traceback (dt_write_error_relative); so does a read
    the OS refuses, through the --verify and --rollback pass-throughs, and none of
    them leaves the lock (dt_read_error_relative);
  * Take on a client walks as docs/organizations.md writes it: keying the Portfolio
    record places its projects, and a project key beside it is refused
    (ac5_client_runbook_walk);
  * the list is decided by the composer's own key judgment, and an owner key it
    cannot read is reported on its own line, exit 1, equal to the composer's § 8.5
    owner-key-unreadable list: two records of one portfolio (qf02_duplicate_portfolio),
    a Portfolio key that is unresolved, polluted, neutral or conflicting
    (qf02_portfolio_key_unresolved, qf02_portfolio_key_polluted,
    qf02_portfolio_key_neutral, qf02_portfolio_keys_conflicting), a project's own
    unresolved key (qf02_project_key_unresolved), a Person's
    (qf02_person_key_unresolved) and a shared page's
    (qf02_shared_page_key_unresolved);
  * a file of a closed or an archived organization is counted, with the organization's
    id and state, and never named: an initiative (ended_initiatives_counted), a listed
    record or project (ended_lists_counted), and the file a refusal is about
    (ended_refusals_name_no_file); at one organization every line names its file as
    before (ended_alone_still_named);
  * the run writes into no such file, and the whole output of its preview and of its
    apply names none (ended_run_names_and_writes_none): a keys entry that would is
    refused (ended_keys_refused), a spec that lists the organization gives the same
    preview, digest included (ended_listed_is_no_exception), and the add finishes
    clean beside one whose operator Person has no key (ended_add_finishes);
  * --migrate-protection moves a flat list's entries into protection through the
    migration harness and never writes the list (the pm1_ arms): each line takes its
    D-7 class (pm1_preview_classes); the moved bytes land, verify and roll back byte
    for byte, and the list is left untouched (pm1_apply_moves_bytes,
    pm1_verify_and_rollback, pm1_list_untouched); unowned lines stay and are named by
    number (pm1_unowned_kept_named); a --map row moves a line, a bad row is refused by
    its map line, and a map inside the repository is refused (pm1_map_assigns,
    pm1_map_refusals, pm1_map_in_repo_refused); a head left with no entry is a finding
    (pm1_missing_head_finding); the digest pins the list (pm1_digest_pins_list);
    filtered lines are listed for deletion by hand (pm1_filtered_rows_listed); and no
    mode prints an organization id, a record path or a value, an unreadable input
    included (pm1_preview_redacted).

Every tree is a temp copy outside the checkout; the suite adds no fixture file.
Stdlib-only; Python 3.9 floor. No self-test flag and no top-level placement, both
deliberate: either would pull this file into the self-test manifest's scope globs.
The CLAUDECODE variable is cleared for every subprocess. Prints PASS <arm> or
FAIL <arm>: <diagnostic>, and exits 1 on any failure. Run it directly:

    python3 core/deploy/tools/tests/test_add_organization.py
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
TOOL = TOOLS_DIR / "add-organization.py"
COMPOSER = TOOLS_DIR / "compose-portfolio.py"
TWO_ORG = TESTS_DIR / "fixtures" / "portfolio-composer-two-organization"
SINGLE = TESTS_DIR / "fixtures" / "portfolio-composer-single-portfolio"

KEY = "owner_org_id"
JOURNAL = "_config/.migration-harness-journal.jsonl"
LOCK = "_config/.migration-harness.lock"
WRITER = "migration harness"
PRODUCER = "add-organization.py"
AS_OF = "2026-07-20"
OPERATOR = "Operator (synthetic)"
ADOPTERS = ("Person", "System", "Vendor", "Portfolio")
SEGMENT = re.compile(
    r"Organization: (\S+)(?: \[(closed|archived)\])? \((\d+) organizations\) — unassigned "
    r"Portfolio record\(s\): ([^;]+); unassigned project\(s\): ([^;]+); owner key unreadable: "
    r"([^;]+); excluded, another organization: (\d+)$", re.MULTILINE)
DIGEST = re.compile(r"^plan digest: ([0-9a-f]{64})$", re.MULTILINE)
RUN_ID = re.compile(r"^run ([0-9]{8}T[0-9]{6}Z-[0-9a-f]{6})\b", re.MULTILINE)
LISTED = re.compile(r"^  - (\S+) \((Person|System|Vendor|shared-page|Portfolio|Project)"
                    r"(?: (\S+))?\)$", re.MULTILINE)
UNREADABLE = re.compile(r"^  ! (\S+) \((Person|System|Vendor|shared-page|Portfolio|Project)"
                        r"(?: (\S+))?\) key is (\S+)(?:; projects left unplaced: (.+))?$",
                        re.MULTILINE)
UNREADABLE_NONE = "owner keys that cannot be read after the plan: none"
LIST_NONE = "records that belong to no organization after the plan: none"
PORT_ALPHA = "_config/port-alpha/portfolio-record.md"
PROJECTS = ("proj-alpha/PROJECT.md", "proj-gamma/PROJECT.md")
CLIENT = {"organization_id": "example-client", "organization_name": "Example Client",
          "relationship": "client",
          "protection": [{"kind": "name", "value": "Example Client", "confidence": "high"}],
          "operator_person": {"person_id": "person-example-client-operator",
                              "full_name": "Operator (synthetic)", "primary_role": "Program manager"}}

SPONSOR_PERSON = ("---\nentity_type: Person\nperson_id: person-sponsor\nfull_name: \"Sponsor\"\n"
                  "primary_role: \"Sponsor\"\nlifecycle_state: active\n---\n# Sponsor\n")
SYSTEM = "---\nentity_type: System\nsystem_id: sys-a\n---\n# System A\n"
TERMS = "---\ntitle: Terms\n---\n# Terms\n"
UNFILED_PROJECT = "---\nentity_type: Project\nproject_id: proj-c\n---\n# Project C\n"


def _initiative(state: str) -> str:
    return (f"---\nentity_type: Strategic Initiative\nlifecycle_state: {state}\n"
            f"sponsor: person-sponsor\n---\n# Initiative ({state})\n")


# --------------------------------------------------------------------------- #
# Trees, runs and reads.
# --------------------------------------------------------------------------- #

def copy_tree(src: Path, base: Path, *, strip=(), plant=None) -> Path:
    """A temp copy of a fixture: `strip` drops each record's owner key line; `plant`
    adds in-test files. The committed fixture is never written."""
    root = base / "projects"
    shutil.copytree(src, root)
    for rel in strip:
        p = root / rel
        text = p.read_text(encoding="utf-8")
        cut = re.sub(rf"(?m)^{KEY}:.*\n", "", text)
        assert cut != text, f"{rel} carries no owner key to strip"
        p.write_text(cut, encoding="utf-8")
    for rel, text in (plant or {}).items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    return root.resolve()


PORTFOLIOS = ("_config/port-a/portfolio-record.md", "_config/port-b/portfolio-record.md")


def tree_hash(root: Path) -> dict:
    out = {}
    for dirpath, _dirs, names in os.walk(root):
        for n in names:
            p = Path(dirpath) / n
            out[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _env() -> dict:
    return {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}


def _python(args: list, **more) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, env=_env(),
                          timeout=300, **more)


def run_tool(root: Path, *args) -> tuple:
    proc = _python([str(TOOL), "--root", str(root), *args], cwd=str(root.parent))
    return proc.returncode, proc.stdout + proc.stderr


# The tool's own command line, once for each (--root, arguments) on stdin.
EACH = """
import contextlib, importlib.util, io, json, os, sys
spec = importlib.util.spec_from_file_location("add_organization", sys.argv[1])
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
got = []
for root, args in json.load(sys.stdin):
    out, err = io.StringIO(), io.StringIO()
    os.chdir(os.path.dirname(root))
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = tool.main(["--root", root, *args])
        except SystemExit as exc:
            code = exc.code
    got.append((code, out.getvalue() + err.getvalue()))
print(json.dumps(got))
"""


def run_each(calls: list) -> list:
    """What run_tool(root, *args) gives for each (root, *args) in `calls`, all in one process."""
    proc = _python(["-c", EACH, str(TOOL)],
                   input=json.dumps([[str(root), [str(a) for a in args]] for root, *args in calls]))
    if proc.returncode != 0:
        raise AssertionError(f"run_each exit {proc.returncode}: {proc.stderr[-400:]}")
    return [tuple(got) for got in json.loads(proc.stdout)]


def run_composer(root: Path, portfolio: str) -> tuple:
    proc = subprocess.run([sys.executable, str(COMPOSER), "--root", str(root), "--portfolio",
                           portfolio, "--as-of", AS_OF],
                          capture_output=True, text=True, env=_env(), cwd=str(root.parent),
                          timeout=300)
    return proc.returncode, proc.stdout, proc.stderr


def write_spec(base: Path, spec: dict, name: str = "spec.json") -> Path:
    path = base / name
    path.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    return path


def operator(oid: str) -> dict:
    return {"person_id": f"person-{oid}-operator", "full_name": OPERATOR,
            "primary_role": "Program manager"}


def new_org(oid: str, relationship: str = "employer", protection=None) -> dict:
    if protection is None:
        protection = [{"kind": "name", "value": "Organization A", "confidence": "high"},
                      {"kind": "domain", "value": "org-a.example", "confidence": "fuzzy"}]
    return {"organization_id": oid, "organization_name": "Organization A",
            "relationship": relationship, "protection": protection,
            "operator_person": operator(oid)}


ADOPT_BOTH = [{"organization_id": "org-a", "operator_person": operator("org-a")},
              {"organization_id": "org-b", "operator_person": operator("org-b")}]


def preview_and_apply(root: Path, spec_path: Path) -> tuple:
    """(preview exit, preview output, apply exit, apply output, run id)."""
    rc, out = run_tool(root, "--spec", str(spec_path))
    m = DIGEST.search(out)
    if not m:
        return rc, out, None, "", None
    arc, aout = run_tool(root, "--spec", str(spec_path), "--apply", "--plan", m.group(1))
    rid = RUN_ID.search(aout)
    return rc, out, arc, aout, rid.group(1) if rid else None


def apply_each(runs: list) -> list:
    """What preview_and_apply() gives, but the run id, for each (root, spec file) in `runs`: the
    previews in one process, the applies in another."""
    seen = run_each([(root, "--spec", spec) for root, spec in runs])
    plans = [DIGEST.search(out) for _rc, out in seen]
    if not all(plans):
        raise AssertionError(f"a preview gives no plan digest: {[out[-300:] for _rc, out in seen]}")
    done = run_each([(root, "--spec", spec, "--apply", "--plan", m.group(1))
                     for (root, spec), m in zip(runs, plans)])
    return [(*preview, *applied) for preview, applied in zip(seen, done)]


def rollback(root: Path, run_id: str) -> tuple:
    rc, out = run_tool(root, "--rollback", run_id)
    m = DIGEST.search(out)
    if rc != 0 or not m:
        return rc, out
    return run_tool(root, "--rollback", run_id, "--apply", "--plan", m.group(1))


def journal(root: Path) -> list:
    path = root / JOURNAL
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def own_scalars(path: Path) -> dict:
    """Top-level frontmatter scalars, by this suite's own reader (the oracle imports no
    platform parser): `key: value` lines between the fences, quotes stripped."""
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 3)
    if end < 0:
        return {}
    out = {}
    for line in text[4:end].split("\n"):
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):[ \t]*(.*)$", line)
        if not m:
            continue
        value = m.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1]
        out[m.group(1)] = value
    return out


def listed(out: str) -> list:
    """The tool's list of records with no organization after the plan: [(rel, class, id)]."""
    return [(m.group(1), m.group(2), m.group(3) or "") for m in LISTED.finditer(out)]


def unreadable_entries(out: str) -> list:
    """The tool's owner keys that cannot be read after the plan:
    [(rel, class, id, disposition, [project ids])]."""
    return [(m.group(1), m.group(2), m.group(3) or "", m.group(4),
             m.group(5).split(", ") if m.group(5) else []) for m in UNREADABLE.finditer(out)]


# --------------------------------------------------------------------------- #
# The oracle (9285/INT-5). It imports neither the tool nor the composer: its walk is
# os.walk, its reader is own_scalars(), and the composer is read only as a
# subprocess, through the § 8.5 segment.
# --------------------------------------------------------------------------- #

def _walk(root: Path) -> dict:
    """{rel: own_scalars} for every visible markdown file under root."""
    records = {}
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for n in sorted(names):
            if n.startswith(".") or not n.endswith(".md"):
                continue
            p = Path(dirpath) / n
            records[p.relative_to(root).as_posix()] = own_scalars(p)
    return records


def in_project_folder(rel: str) -> bool:
    parts = rel.split("/")
    return len(parts) >= 2 and parts[0] not in ("_config", "_pmo")


def _orgs(records: dict) -> set:
    return {s.get("organization_id") for rel, s in records.items()
            if s.get("entity_type") == "Organization" and rel.startswith("_config/")}


def _own_disposition(raw, orgs: set) -> str:
    """The oracle's own reading of one owner key (contract § 8.1), importing nothing."""
    raw = (raw or "").strip()
    if not raw:
        return "unkeyed"
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", raw):
        return "polluted"
    if raw == "neutral":
        return "neutral"
    return "ok" if raw in orgs else "unresolved"


def _shared_page(rel: str, scalars: dict) -> bool:
    """The oracle's own reading of a shared page (contract § 8.4), importing nothing: a
    file under _pmo/ other than a README.md, carrying no entity_type, project_id or
    page_type."""
    parts = rel.split("/")
    return (len(parts) >= 2 and parts[0] == "_pmo" and parts[-1] != "README.md"
            and not any((scalars.get(k) or "").strip()
                        for k in ("entity_type", "project_id", "page_type")))


def _list_parity(root: Path, tool_out: str) -> list:
    """The oracle's fourth assertion. The tool's unassigned Portfolio and project entries
    equal the composer's § 8.5 unassigned lists (groups 4 and 5), and its unreadable
    entries equal the § 8.5 owner-key-unreadable list (group 6): a Portfolio entry is one
    `<project> (<disposition>)` per project it names, a project entry is itself. A Person,
    System, Vendor or shared-page entry has no § 8.5 counterpart: the oracle's own reading
    of that record's key must give the same disposition, and every such record whose key
    it reads as neither ok nor unkeyed must be an entry, except `neutral` on a shared
    page, which is readable there."""
    problems = []
    records = _walk(root)
    orgs = _orgs(records)
    active = sorted({s.get("portfolio_id") for rel, s in records.items()
                     if s.get("entity_type") == "Portfolio" and not in_project_folder(rel)
                     and s.get("lifecycle_state") == "active"})
    composer = {4: set(), 5: set(), 6: set()}
    for pid in active:
        rc, _out, err = run_composer(root, pid)
        m = SEGMENT.search(err)
        if rc != 0 or not m:
            problems.append(f"list: the composer, serving {pid}, exits {rc} with no § 8.5 segment: "
                            f"{err.strip()[-300:]}")
            continue
        for g in composer:
            composer[g] |= {x for x in m.group(g).split(", ") if x != "none"}
    entries = listed(tool_out)
    tool_ports = {ident for _rel, cls, ident in entries if cls == "Portfolio"}
    tool_projects = {ident for _rel, cls, ident in entries if cls == "Project"}
    if tool_ports != composer[4] or tool_projects != composer[5]:
        problems.append(f"list: the tool lists Portfolio {sorted(tool_ports)} and project "
                        f"{sorted(tool_projects)}; the composer's § 8.5 segments list "
                        f"{sorted(composer[4])} and {sorted(composer[5])}")
    tool_unreadable, shared_entries = set(), set()
    for rel, cls, ident, disp, projects in unreadable_entries(tool_out):
        if cls == "Portfolio":
            tool_unreadable |= {f"{p} ({disp})" for p in projects}
        elif cls == "Project":
            tool_unreadable.add(f"{ident} ({disp})")
        else:
            shared_entries.add(rel)
            own = _own_disposition(records.get(rel, {}).get(KEY), orgs)
            if own != disp:
                problems.append(f"list: the tool reads {rel}'s key as {disp}; the oracle reads {own}")
    if tool_unreadable != composer[6]:
        problems.append(f"list: the tool's unreadable entries cover {sorted(tool_unreadable)}; the "
                        f"composer's § 8.5 owner-key-unreadable list is {sorted(composer[6])}")
    want = set()
    for rel, s in records.items():
        if in_project_folder(rel):
            continue
        if s.get("entity_type") in ("Person", "System", "Vendor"):
            readable = ("ok", "unkeyed")
        elif _shared_page(rel, s):
            readable = ("ok", "unkeyed", "neutral")
        else:
            continue
        if _own_disposition(s.get(KEY), orgs) not in readable:
            want.add(rel)
    if not want <= shared_entries:
        problems.append(f"list: the tool does not report the unreadable key of "
                        f"{sorted(want - shared_entries)}")
    return problems


def _oracle(root: Path, planted_shared=(), tool_out: str = "") -> list:
    problems = []
    records = _walk(root)
    orgs = _orgs(records)
    portfolio_key = {}
    for rel, s in sorted(records.items()):
        if s.get("entity_type") in ADOPTERS and not in_project_folder(rel):
            if s.get(KEY, "") not in orgs:
                problems.append(f"record: {rel} ({s['entity_type']}) carries "
                                f"{s.get(KEY) or 'no owner key'}, not an Organization in the copy")
            if s["entity_type"] == "Portfolio":
                portfolio_key[s.get("portfolio_id")] = s.get(KEY, "")
    for rel in planted_shared:
        if not records.get(rel, {}).get(KEY):
            problems.append(f"shared: {rel} carries no owner key")
    for rel, s in sorted(records.items()):
        if re.match(r"^[^/]+/PROJECT\.md$", rel) and rel.split("/")[0] not in ("_config", "_pmo"):
            pid = s.get("portfolio_id")
            key = portfolio_key.get(pid, "") if pid else s.get(KEY, "")
            if key not in orgs:
                problems.append(f"project: {rel} resolves to no organization "
                                f"({'Portfolio ' + pid if pid else 'its own key'})")
    return problems + _list_parity(root, tool_out)


# --------------------------------------------------------------------------- #
# Arms.
# --------------------------------------------------------------------------- #

ARMS = []


def arm(fn):
    ARMS.append(fn)
    return fn


def expect(problems: list, cond, msg: str) -> None:
    if not cond:
        problems.append(msg)


@arm
def ac1_create_order(tmp: Path) -> list:
    p = []
    root = copy_tree(SINGLE, tmp)
    spec = {"spec_version": 1, "organizations": [new_org("org-a")]}
    rc, out, arc, aout, rid = preview_and_apply(root, write_spec(tmp, spec))
    expect(p, rc == 0 and arc == 0 and rid, f"preview {rc}, apply {arc}: {aout[-400:]}")
    events = [e for e in journal(root) if e.get("run_id") == rid]
    order = [(e["event"], e.get("path")) for e in events
             if e["event"] in ("dir-created", "created", "changed")]
    person = "_pmo/people/person-org-a-operator.md"
    expect(p, order == [("dir-created", "_pmo"), ("dir-created", "_pmo/people"),
                        ("created", person), ("created", "_config/org-a.md"),
                        ("changed", person)], f"journal order {order}")
    expect(p, events and all(e.get("writer") == WRITER and e.get("producer") == PRODUCER
                             for e in events), "an event names another writer or producer")
    intent = [e for e in events if "acts" in e]
    changes = [c for e in intent for a in e["acts"] for c in a["changes"]]
    expect(p, changes == [[person, "set", KEY, "org-a", "owner-key", changes[0][5]]]
           if changes else False, f"the run's one change is not the Person's key: {changes}")
    text = (root / "_config/org-a.md").read_text(encoding="utf-8")
    triples = re.findall(r'(?m)^  - kind: (\S+)\n    value: "([^"]*)"\n    confidence: (\S+)$', text)
    expect(p, [list(t) for t in triples] ==
           [[e["kind"], e["value"], e["confidence"]] for e in spec["organizations"][0]["protection"]],
           f"protection {triples} differs from the spec")
    expect(p, own_scalars(root / "_config/org-a.md").get("operator_person_id") ==
           "person-org-a-operator", "the Organization record names another operator Person")
    rc, out = run_tool(root, "--verify", rid or "none")
    expect(p, rc == 0, f"--verify exits {rc}: {out[-300:]}")
    return p


@arm
def ac1_protection_refused(tmp: Path) -> list:
    p = []
    root = copy_tree(SINGLE, tmp)
    before = tree_hash(root)
    bare = {"spec_version": 1, "organizations": [new_org("org-a", "client", [])]}
    rc, out = run_tool(root, "--spec", str(write_spec(tmp, bare, "bare.json")))
    expect(p, rc == 2 and "V-ORG-08" in out, f"a client with no protection: exit {rc}: {out[-300:]}")
    expect(p, tree_hash(root) == before, "a refused spec changed the tree")
    one = {"spec_version": 1, "organizations": [new_org("org-a", "client", [
        {"kind": "name", "value": "Example Client", "confidence": "high"}])]}
    rc, _out, arc, aout, _rid = preview_and_apply(root, write_spec(tmp, one, "one.json"))
    expect(p, rc == 0 and arc == 0, f"control: one protection entry: preview {rc}, apply {arc}: "
                                    f"{aout[-300:]}")
    return p


def _ac2_tree(tmp: Path, name: str) -> Path:
    base = tmp / name
    base.mkdir()
    return copy_tree(TWO_ORG, base, strip=PORTFOLIOS, plant={
        "_pmo/people/person-sponsor.md": SPONSOR_PERSON, "_pmo/systems/sys-a.md": SYSTEM,
        "_pmo/terms.md": TERMS, "proj-c/PROJECT.md": UNFILED_PROJECT})


FULL_MAP = {"_config/port-a/portfolio-record.md": "org-a",
            "_config/port-b/portfolio-record.md": "org-b",
            "_pmo/people/person-sponsor.md": "org-a", "_pmo/systems/sys-a.md": "org-b",
            "_pmo/terms.md": "neutral", "proj-c/PROJECT.md": "org-a"}


@arm
def ac2_incomplete_mapping(tmp: Path) -> list:
    p = []
    root = _ac2_tree(tmp, "partial")
    partial = {k: v for k, v in FULL_MAP.items() if k != "_pmo/systems/sys-a.md"}
    spec = {"spec_version": 1, "organizations": ADOPT_BOTH, "keys": partial}
    rc, out, arc, aout, rid = preview_and_apply(root, write_spec(tmp, spec, "partial.json"))
    expect(p, rc == 1 and listed(out) == [("_pmo/systems/sys-a.md", "System", "")],
           f"preview {rc} lists {listed(out)}")
    expect(p, arc == 1 and rid, f"apply of the partial mapping: exit {arc}: {aout[-300:]}")
    expect(p, KEY not in own_scalars(root / "_pmo/systems/sys-a.md"), "the unmapped System was keyed")
    for rel, value in partial.items():
        expect(p, own_scalars(root / rel).get(KEY) == value, f"{rel} is not keyed {value}")
    changed = [e for e in journal(root) if e.get("run_id") == rid and e["event"] == "changed"]
    expect(p, sorted(e["path"] for e in changed) ==
           sorted(list(partial) + ["_pmo/people/person-org-a-operator.md",
                                   "_pmo/people/person-org-b-operator.md"]),
           f"changed {sorted(e['path'] for e in changed)}")
    expect(p, all(e.get("writer") == WRITER and e.get("producer") == PRODUCER for e in changed),
           "a key was written by another writer or producer")
    sensed = _oracle(root, ["_pmo/terms.md"], out)
    expect(p, any("sys-a.md" in s for s in sensed), f"sensitivity: the oracle passed a tree "
                                                    f"with an unkeyed System: {sensed}")

    root = _ac2_tree(tmp, "full")
    spec = {"spec_version": 1, "organizations": ADOPT_BOTH, "keys": FULL_MAP}
    rc, out, arc, aout, _rid = preview_and_apply(root, write_spec(tmp, spec, "full.json"))
    expect(p, rc == 0 and arc == 0 and listed(out) == [],
           f"control: the full mapping: preview {rc}, apply {arc}, listed {listed(out)}")
    problems = _oracle(root, ["_pmo/terms.md"], out)
    expect(p, not problems, f"control: the oracle on the full mapping: {problems}")

    root = _ac2_tree(tmp, "no-port-b")
    left = {k: v for k, v in FULL_MAP.items() if k != "_config/port-b/portfolio-record.md"}
    spec = {"spec_version": 1, "organizations": ADOPT_BOTH, "keys": left}
    rc, out, arc, _aout, _rid = preview_and_apply(root, write_spec(tmp, spec, "left.json"))
    expect(p, rc == 1 and arc == 1 and listed(out) == [
        ("_config/port-b/portfolio-record.md", "Portfolio", "port-b"),
        ("proj-b/PROJECT.md", "Project", "proj-b")], f"port-b left out: lists {listed(out)}")
    problems = _oracle(root, ["_pmo/terms.md"], out)
    expect(p, not [s for s in problems if s.startswith("list:")],
           f"the tool's list and the composer's § 8.5 segments disagree: {problems}")
    expect(p, any("port-b" in s for s in problems), f"the oracle missed the unkeyed port-b: {problems}")
    return p


@arm
def ac2_sponsor_move(tmp: Path) -> list:
    p = []
    # Both open states move: the harness's open set is proposed and active.
    opened = (("_pmo/initiatives/init-open.md", "active"),
              ("_pmo/initiatives/init-proposed.md", "proposed"))
    closed = ("_pmo/initiatives/init-done.md", "_pmo/initiatives/init-cancelled.md")
    root = copy_tree(TWO_ORG, tmp, plant={
        "_pmo/people/person-sponsor.md": SPONSOR_PERSON,
        **{rel: _initiative(state) for rel, state in opened},
        closed[0]: _initiative("completed"), closed[1]: _initiative("cancelled")})
    before = tree_hash(root)
    spec = {"spec_version": 1, "organizations": ADOPT_BOTH,
            "keys": {"_pmo/people/person-sponsor.md": "org-a"},
            "initiative_sponsor": OPERATOR}
    rc, out, arc, aout, rid = preview_and_apply(root, write_spec(tmp, spec))
    expect(p, rc == 0 and arc == 0 and rid, f"preview {rc}, apply {arc}: {out[-300:]} {aout[-300:]}")
    for rel, state in opened:
        moved = own_scalars(root / rel)
        expect(p, "sponsor" not in moved and moved.get("sponsor_external") == OPERATOR,
               f"the {state} initiative reads {moved}")
    for rel, state in zip(closed, ("completed", "cancelled")):
        expect(p, f"{rel} is {state} and keeps its locked sponsor" in out
               and "correction protocol" in out, f"control: the {state} initiative was not reported")
        expect(p, tree_hash(root).get(rel) == before[rel], f"control: the {state} initiative changed")
    intent = [e for e in journal(root) if e.get("run_id") == rid and "acts" in e]
    moves = [c for e in intent for a in e["acts"] for c in a["changes"]
             if c[4] == "initiative-sponsor"]
    expect(p, sorted((c[0], c[1], c[2], c[3]) for c in moves) ==
           sorted(t for rel, _state in opened for t in (
               (rel, "clear", "sponsor", None), (rel, "set", "sponsor_external", OPERATOR))),
           f"journaled sponsor act {moves}")
    rc, out = rollback(root, rid or "none")
    expect(p, rc == 0, f"rollback exits {rc}: {out[-300:]}")
    after = tree_hash(root)
    for rel, state in opened:
        expect(p, after.get(rel) == before[rel],
               f"rollback did not restore the {state} initiative byte for byte")
    expect(p, all(after.get(rel) == before[rel] for rel in closed),
           "control: a closed initiative changed across the rollback")
    return p


@arm
def ac3_stop_clears(tmp: Path) -> list:
    p = []
    root = _ac2_tree(tmp, "stop")
    for pid in ("port-a", "port-b"):
        rc, _out, err = run_composer(root, pid)
        expect(p, rc == 2 and "un-migrated organization data" in err,
               f"control: before the run, the composer serving {pid} exits {rc}: {err[-300:]}")
    spec = {"spec_version": 1, "organizations": ADOPT_BOTH, "keys": FULL_MAP}
    rc, out, arc, aout, _rid = preview_and_apply(root, write_spec(tmp, spec))
    expect(p, rc == 0 and arc == 0, f"preview {rc}, apply {arc}: {aout[-300:]}")
    for pid in ("port-a", "port-b"):
        rc, _out, err = run_composer(root, pid)
        m = SEGMENT.search(err)
        expect(p, rc == 0 and m and m.group(4) == "none" and m.group(5) == "none",
               f"after the run, the composer serving {pid} exits {rc}: {err[-300:]}")
    problems = _oracle(root, ["_pmo/terms.md"], out)
    expect(p, not problems, f"the oracle: {problems}")
    return p


@arm
def ac3_superseded_head(tmp: Path) -> list:
    p = []
    # Both carriers the frontmatter schema admits for one supersession edge: the
    # `supersedes:` scalar, and a `relationships` entry of type SUPERSEDES.
    carriers = (("scalar", "supersedes: org-a\n"),
                ("relationships", "relationships:\n  - type: SUPERSEDES\n    target: org-a\n"))
    for carrier, edge in carriers:
        base = tmp / carrier
        base.mkdir()
        successor = ("---\nid: org-a2\nentity_type: Organization\nlifecycle_state: active\n"
                     "organization_id: org-a2\norganization_name: \"Organization A (renamed)\"\n"
                     "relationship: employer\noperator_person_id: person-org-a2-operator\n"
                     f"{edge}protection:\n  - kind: name\n    value: \"Organization A\"\n"
                     "    confidence: high\n---\n# org-a2\n")
        root = copy_tree(TWO_ORG, base, strip=PORTFOLIOS, plant={"_config/org-a2.md": successor})
        org_a = root / "_config/org-a.md"
        org_a.write_text(org_a.read_text(encoding="utf-8").replace(
            "lifecycle_state: active", "lifecycle_state: closed", 1), encoding="utf-8")
        spec = {"spec_version": 1, "organizations": [
            {"organization_id": "org-a2", "operator_person": operator("org-a2")},
            {"organization_id": "org-b", "operator_person": operator("org-b")}],
            "keys": {PORTFOLIOS[0]: "org-a", PORTFOLIOS[1]: "org-b"}}
        rc, out, arc, aout, _rid = preview_and_apply(root, write_spec(base, spec))
        expect(p, "organizations: 2 before this run, 2 after it" in out,
               f"{carrier}: three records did not count as two organizations: {out[:300]}")
        expect(p, rc == 0 and arc == 0, f"{carrier}: preview {rc}, apply {arc}: {aout[-300:]}")
        expect(p, own_scalars(root / PORTFOLIOS[0]).get(KEY) == "org-a",
               f"{carrier}: the key was not written as the spec gave it")
        rc, _out, err = run_composer(root, "port-a")
        m = SEGMENT.search(err)
        expect(p, rc == 0 and m and m.group(1) == "org-a2" and m.group(4) == "none"
               and m.group(5) == "none",
               f"{carrier}: the composer serving port-a: exit {rc}: {err[-300:]}")
        again = dict(spec, keys={PORTFOLIOS[0]: "org-a2", PORTFOLIOS[1]: "org-b"})
        rc, out = run_tool(root, "--spec", str(write_spec(base, again, "head.json")))
        expect(p, rc == 0 and "nothing to do" in out
               and f"already assigned: {PORTFOLIOS[0]} (org-a)" in out,
               f"{carrier}: a key naming the head was not counted as assigned: "
               f"exit {rc}: {out[:500]}")
    return p


@arm
def ac4_single_org_noop(tmp: Path) -> list:
    p = []
    base = tmp / "new"
    base.mkdir()
    root = copy_tree(SINGLE, base)
    before = tree_hash(root)
    rc0, stdout0, _err = run_composer(root, "port-alpha")
    spec_path = write_spec(base, {"spec_version": 1, "organizations": [new_org("org-a")]})
    rc, out, arc, aout, rid = preview_and_apply(root, spec_path)
    expect(p, rc == 0 and arc == 0 and rid, f"preview {rc}, apply {arc}: {aout[-300:]}")
    after = tree_hash(root)
    expect(p, len(before) == 6 and all(after.get(k) == v for k, v in before.items()),
           "a pre-existing file changed")
    rc1, stdout1, _err = run_composer(root, "port-alpha")
    expect(p, rc0 == rc1 == 0 and hashlib.sha256(stdout0.encode()).hexdigest() ==
           hashlib.sha256(stdout1.encode()).hexdigest(), "the composer's output changed")
    created = {"_config/org-a.md", "_pmo/people/person-org-a-operator.md"}
    extra = sorted(k for k in set(after) - set(before) - created
                   if not (k == JOURNAL or ".pre-migration-" in k))
    expect(p, created <= set(after) and not extra, f"files beyond the creates and the harness's "
                                                   f"own: {extra}")
    folders = ("_pmo", "_pmo/people")
    expect(p, not any(f.startswith(d + "/") for d in folders for f in before),
           "control: the fixture already holds a folder the run should create")
    made = [e.get("path") for e in journal(root)
            if e.get("run_id") == rid and e["event"] == "dir-created"]
    expect(p, all((root / d).is_dir() for d in folders) and made == list(folders),
           f"the run's new folders are not the two it journaled: dir-created {made}")
    rc, out = run_tool(root, "--spec", str(spec_path))
    expect(p, rc == 0 and "nothing to do" in out, f"a re-run plans again: exit {rc}: {out[:400]}")

    base = tmp / "existing"
    base.mkdir()
    person = "---\nentity_type: Person\nperson_id: person-op\nfull_name: \"Op\"\n---\n# Op\n"
    root = copy_tree(SINGLE, base, plant={"_pmo/people/person-op.md": person})
    org = dict(new_org("org-a"), operator_person={"person_id": "person-op"})
    rc, _out, arc, aout, _rid = preview_and_apply(
        root, write_spec(base, {"spec_version": 1, "organizations": [org]}))
    lines = (root / "_pmo/people/person-op.md").read_text(encoding="utf-8").split("\n")
    old = person.split("\n")
    expect(p, rc == 0 and arc == 0 and [x for x in lines if x not in old] == [f"{KEY}: org-a"]
           and [x for x in lines if x in old] == old,
           f"the existing Person changed beyond its key line: {lines}")
    return p


@arm
def int_rollback_retires_creates(tmp: Path) -> list:
    p = []
    base = tmp / "clean"
    base.mkdir()
    root = copy_tree(SINGLE, base)
    port = "_config/port-alpha/portfolio-record.md"
    original = tree_hash(root)
    spec = {"spec_version": 1, "organizations": [new_org("org-a"), new_org("org-b", "client")],
            "keys": {port: "org-a"}}
    rc, _out, arc, aout, rid = preview_and_apply(root, write_spec(base, spec))
    expect(p, rc == 0 and arc == 0 and rid, f"preview {rc}, apply {arc}: {aout[-300:]}")
    applied = tree_hash(root)
    creates = ["_pmo/people/person-org-a-operator.md", "_config/org-a.md",
               "_pmo/people/person-org-b-operator.md", "_config/org-b.md"]
    created_sha = {e["path"]: e["sha"] for e in journal(root)
                   if e.get("run_id") == rid and e["event"] == "created"}
    rc, out = rollback(root, rid or "none")
    expect(p, rc == 0, f"rollback exits {rc}: {out[-300:]}")
    after = tree_hash(root)
    expect(p, after.get(port) == original[port], "the keyed Portfolio was not restored byte for byte")
    for rel in creates:
        aside = str(Path(rel).parent / f".{Path(rel).name}.rolled-back-{rid}")
        expect(p, rel not in after and after.get(aside) == created_sha.get(rel),
               f"{rel} was not set aside as its created bytes")
    gone = [k for k in applied if k not in after
            and k not in creates]
    expect(p, not gone, f"rollback deleted {gone}")

    base = tmp / "edited"
    base.mkdir()
    root = copy_tree(SINGLE, base)
    rc, _out, arc, _aout, rid = preview_and_apply(root, write_spec(base, spec))
    edited = root / "_config/org-b.md"
    edited.write_text(edited.read_text(encoding="utf-8") + "An edit after the run.\n",
                      encoding="utf-8")
    held = tree_hash(root)
    rc, out = rollback(root, rid or "none")
    expect(p, rc != 0 and tree_hash(root) == held,
           f"control: rollback over an edited create exits {rc} and the tree "
           f"{'is unchanged' if tree_hash(root) == held else 'changed'}: {out[-300:]}")
    return p


def _direct_key_writes(source: str, key: str) -> list:
    """Where `source` names the owner key outside a harness Change or a read: an
    attribute `.KEY` outside a Change(...) or .get(...) call and outside the self-test,
    or a non-docstring string constant that spells the key."""
    tree = ast.parse(source)
    docs = {id(n.body[0].value) for n in ast.walk(tree)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
            and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    allowed = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            if name in ("Change", "get"):
                allowed |= {id(n) for n in ast.walk(node)}
    tests = [fn for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef) and fn.name == "_self_test"]
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "KEY" and id(node) not in allowed \
                and not any(fn.lineno <= node.lineno <= fn.end_lineno for fn in tests):
            out.append(f"line {node.lineno}: the owner key outside a Change or a read")
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in docs and key in node.value:
            out.append(f"line {node.lineno}: the owner key spelled as a literal")
    return out


@arm
def int_no_direct_key_write(tmp: Path) -> list:
    p = []
    hits = _direct_key_writes(TOOL.read_text(encoding="utf-8"), KEY)
    expect(p, not hits, f"the tool names the owner key itself: {hits}")
    planted = ("def render(person):\n    return 'id: x\\n" + KEY + ": org-a\\n'\n\n"
               "def write(H, scalars):\n    scalars[H.KEY] = 'org-a'\n")
    expect(p, len(_direct_key_writes(planted, KEY)) == 2,
           "sensitivity: a planted literal and a planted direct write were not both found")
    root = copy_tree(TWO_ORG, tmp, strip=PORTFOLIOS)
    spec = {"spec_version": 1, "organizations": ADOPT_BOTH,
            "keys": {PORTFOLIOS[0]: "org-a", PORTFOLIOS[1]: "org-b"}}
    rc, _out, arc, aout, rid = preview_and_apply(root, write_spec(tmp, spec))
    expect(p, rc == 0 and arc == 0 and rid, f"preview {rc}, apply {arc}: {aout[-300:]}")
    rc, out = run_tool(root, "--verify", rid or "none")
    expect(p, rc == 0, f"--verify exits {rc}: {out[-300:]}")
    keyed = sorted(rel for rel in tree_hash(root)
                   if rel.endswith(".md") and not Path(rel).name.startswith(".")
                   and own_scalars(root / rel).get(KEY))
    changed = sorted(e["path"] for e in journal(root)
                     if e.get("run_id") == rid and e["event"] == "changed"
                     and e.get("writer") == WRITER and e.get("producer") == PRODUCER)
    expect(p, keyed == changed, f"keyed records {keyed} differ from the harness's changed events "
                                f"{changed}")
    return p


@arm
def int_root_refused(tmp: Path) -> list:
    p = []
    spec_path = write_spec(tmp, {"spec_version": 1, "organizations": [new_org("org-a")]})
    rc, out = run_tool(SINGLE, "--spec", str(spec_path))
    expect(p, rc == 2 and "platform repository" in out, f"a root in the checkout: exit {rc}: "
                                                        f"{out[-300:]}")
    bare = tmp / "bare"
    bare.mkdir()
    rc, out = run_tool(bare, "--spec", str(spec_path))
    expect(p, rc == 2 and "no _config/ folder" in out, f"a root with no _config/: exit {rc}: "
                                                       f"{out[-300:]}")
    root = copy_tree(SINGLE, tmp)
    before = tree_hash(root)
    rc, out = run_tool(root, "--spec", str(Path(__file__).resolve()))
    expect(p, rc == 2 and "--spec is inside the platform repository" in out,
           f"a spec in the checkout: exit {rc}: {out[-300:]}")
    expect(p, tree_hash(root) == before, "a refused spec changed the tree")
    rc, out = run_tool(root, "--spec", str(spec_path))
    expect(p, rc == 0, f"control: a temp root and a temp spec: exit {rc}: {out[-300:]}")
    return p


_ABSOLUTE = re.compile(r"(?<![\w.~-])/(?:[^\s/'\":,()]+/)+[^\s'\":,()]*")


def leaks(out: str, *paths) -> list:
    """What in `out` names the machine rather than the tree: each given path, as
    given and resolved, any other absolute path, and a traceback."""
    found = []
    for p in paths:
        for form in sorted({str(p), os.path.realpath(str(p))}):
            if form in out:
                found.append(form)
    found += _ABSOLUTE.findall(out)
    if "Traceback" in out:
        found.append("a traceback")
    return found


def unwritable(folder: Path) -> bool:
    """True when nothing can be created in `folder`: the read-only plant bites. It does
    not as root, so the arm checks this rather than passing vacuously."""
    probe = folder / ".write-probe"
    try:
        fd = os.open(probe, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except OSError:
        return True
    os.close(fd)
    os.unlink(probe)
    return False


@arm
def dt_write_error_relative(tmp: Path) -> list:
    """A write the OS refuses, through the tool's apply and through its --rollback
    pass-through, is reported relative to --root: no absolute machine path and no
    traceback, and the tool's exit 1."""
    p = []
    people = "_pmo/people"
    person = f"{people}/person-org-a-operator.md"
    spec = {"spec_version": 1, "organizations": [new_org("org-a")]}

    base = tmp / "apply"
    base.mkdir()
    root = copy_tree(SINGLE, base, plant={f"{people}/person-sponsor.md": SPONSOR_PERSON})
    spec_path = write_spec(base, spec)
    rc, out = run_tool(root, "--spec", str(spec_path))
    m = DIGEST.search(out)
    expect(p, rc == 0 and m, f"apply limb: preview exit {rc}: {out[-300:]}")
    folder = root / people
    mode = stat.S_IMODE(folder.stat().st_mode)
    os.chmod(folder, 0o555)
    try:
        bites = unwritable(folder)
        if bites and m:
            rc, out = run_tool(root, "--spec", str(spec_path), "--apply", "--plan", m.group(1))
    finally:
        os.chmod(folder, mode)
    expect(p, bites, "apply limb: the read-only plant does not bite here (root?); nothing is graded")
    if bites and m:
        expect(p, rc == 1, f"apply limb: a refused write exits {rc}, not 1: {out[-400:]}")
        expect(p, not leaks(out, tmp, TOOLS_DIR),
               f"apply limb: the output names {leaks(out, tmp, TOOLS_DIR)}: {out[-400:]}")
        expect(p, people + "/" in out and "interrupted" in out,
               f"apply limb: the message names neither the record nor the interrupted run: "
               f"{out[-400:]}")
        expect(p, not (root / person).exists(), "apply limb: the refused create exists")

    base = tmp / "rollback"
    base.mkdir()
    root = copy_tree(SINGLE, base, plant={f"{people}/person-sponsor.md": SPONSOR_PERSON})
    rc, _out, arc, aout, rid = preview_and_apply(root, write_spec(base, spec))
    expect(p, rc == 0 and arc == 0 and rid, f"rollback limb: preview {rc}, apply {arc}: {aout[-300:]}")
    rc, out = run_tool(root, "--rollback", rid or "none")
    m = DIGEST.search(out)
    expect(p, rc == 0 and m, f"rollback limb: rollback preview exit {rc}: {out[-300:]}")
    folder = root / people
    mode = stat.S_IMODE(folder.stat().st_mode)
    os.chmod(folder, 0o555)
    try:
        bites = unwritable(folder)
        if bites and m:
            rc, out = run_tool(root, "--rollback", rid, "--apply", "--plan", m.group(1))
    finally:
        os.chmod(folder, mode)
    expect(p, bites, "rollback limb: the read-only plant does not bite here (root?); nothing is graded")
    if bites and m:
        expect(p, rc == 1, f"rollback limb: a refused write exits {rc}, not 1: {out[-400:]}")
        expect(p, not leaks(out, tmp, TOOLS_DIR),
               f"rollback limb: the output names {leaks(out, tmp, TOOLS_DIR)}: {out[-400:]}")
        expect(p, f"run {rid}" in out and person in out,
               f"rollback limb: the message names neither the run nor the record: {out[-400:]}")
    rc, out = rollback(root, rid or "none")
    aside = f"{people}/.person-org-a-operator.md.rolled-back-{rid}"
    expect(p, rc == 0 and not (root / person).exists() and (root / aside).is_file(),
           f"control: with the mode restored the rollback does not complete: {rc}: {out[-300:]}")
    return p


def unreadable(path: Path) -> bool:
    """True when `path` cannot be opened for reading: the mode-000 plant bites. It does
    not as root, so the arm checks this rather than passing vacuously."""
    try:
        with open(path, "rb"):
            return False
    except OSError:
        return True


@arm
def dt_read_error_relative(tmp: Path) -> list:
    """A read the OS refuses, through the tool's --verify and --rollback pass-throughs
    (the preview and the apply), is reported relative to --root: no absolute machine
    path and no traceback, the tool's exit 1, and no lock left."""
    p = []
    person = "_pmo/people/person-org-a-operator.md"
    spec = {"spec_version": 1, "organizations": [new_org("org-a")]}
    base = tmp / "read"
    base.mkdir()
    root = copy_tree(SINGLE, base, plant={"_pmo/people/person-sponsor.md": SPONSOR_PERSON})
    rc, _out, arc, aout, rid = preview_and_apply(root, write_spec(base, spec))
    expect(p, rc == 0 and arc == 0 and rid, f"preview {rc}, apply {arc}: {aout[-300:]}")
    rc, out = run_tool(root, "--rollback", rid or "none")
    m = DIGEST.search(out)
    expect(p, rc == 0 and m, f"rollback preview exit {rc}: {out[-300:]}")
    if not (rid and m):
        return p
    commands = (("--verify", ("--verify", rid)), ("--rollback", ("--rollback", rid)),
                ("--rollback --apply", ("--rollback", rid, "--apply", "--plan", m.group(1))))
    record = root / person
    mode = stat.S_IMODE(record.stat().st_mode)
    os.chmod(record, 0)
    results = []
    try:
        bites = unreadable(record)
        if bites:
            results = [(name, *run_tool(root, *args)) for name, args in commands]
    finally:
        os.chmod(record, mode)
    expect(p, bites, "the mode-000 plant does not bite here (root?); nothing is graded")
    for name, rc, out in results:
        expect(p, rc == 1, f"{name}: a refused read exits {rc}, not 1: {out[-400:]}")
        expect(p, not leaks(out, tmp, TOOLS_DIR),
               f"{name}: the output names {leaks(out, tmp, TOOLS_DIR)}: {out[-400:]}")
        expect(p, f"run {rid}" in out and person in out,
               f"{name}: the message names neither the run nor the record: {out[-400:]}")
        expect(p, not (root / LOCK).exists(), f"{name}: the lock is left")
    rc, out = run_tool(root, "--verify", rid)
    expect(p, rc == 0, f"control: with the mode restored --verify exits {rc}: {out[-300:]}")
    rc, out = rollback(root, rid)
    aside = f"_pmo/people/.person-org-a-operator.md.rolled-back-{rid}"
    expect(p, rc == 0 and not (root / person).exists() and (root / aside).is_file(),
           f"control: with the mode restored the rollback does not complete: {rc}: {out[-300:]}")
    return p


# --------------------------------------------------------------------------- #
# Take on a client (Runbook 2), and the owner keys the list cannot place.
# --------------------------------------------------------------------------- #

def _with_key(rel: str, value: str) -> str:
    """The single-portfolio fixture's record at `rel`, with an owner key line added."""
    text = (SINGLE / rel).read_text(encoding="utf-8")
    return text.replace("\n---\n", f"\n{KEY}: {value}\n---\n", 1)


def _portfolio_copy(key: str = "") -> str:
    """A second record of port-alpha, in the same state as the first."""
    line = f"{KEY}: {key}\n" if key else ""
    return ("---\nentity_type: Portfolio\nportfolio_id: port-alpha\nlifecycle_state: active\n"
            f"{line}---\n# Portfolio record — port-alpha, a second copy\n")


def _added_org_a(tmp: Path, name: str, plant=None) -> tuple:
    """Runbook 1 on a single-portfolio copy: add org-a, applied. Returns (base, root,
    problems)."""
    base = tmp / name
    base.mkdir()
    root = copy_tree(SINGLE, base, plant=plant)
    spec = {"spec_version": 1, "organizations": [new_org("org-a")]}
    rc, _out, arc, aout, rid = preview_and_apply(root, write_spec(base, spec, "add-org-a.json"))
    ok = rc == 0 and arc == 0 and rid
    return base, root, [] if ok else [f"{name}: Runbook 1: preview {rc}, apply {arc}: {aout[-300:]}"]


def _client(keys=None) -> dict:
    """Runbook 2's spec: add Example Client, and list org-a by id alone."""
    spec = {"spec_version": 1, "organizations": [{"organization_id": "org-a"}, CLIENT]}
    if keys is not None:
        spec["keys"] = keys
    return spec


def _segment(root: Path, portfolio: str = "port-alpha"):
    rc, _out, err = run_composer(root, portfolio)
    m = SEGMENT.search(err)
    return rc, (m.group(4), m.group(5), m.group(6)) if m else None


@arm
def ac5_client_runbook_walk(tmp: Path) -> list:
    """Runbook 2 as docs/organizations.md writes it, after Runbook 1: the list's header
    and the post-apply line name the Portfolio record as what places its projects, and
    the run refuses a project key beside its Portfolio's (V-PRJ-12)."""
    header = ("add each to keys, except a project whose Portfolio record you key (keying the "
              "Portfolio places it)")
    base, root, p = _added_org_a(tmp, "walk")
    # (a) step 2: preview once with no keys.
    rc, out = run_tool(root, "--spec", str(write_spec(base, _client(), "client.json")))
    expect(p, rc == 1 and sorted(listed(out)) == sorted(
        [(PORT_ALPHA, "Portfolio", "port-alpha"), (PROJECTS[0], "Project", "proj-alpha"),
         (PROJECTS[1], "Project", "proj-gamma")]), f"(a) no keys: exit {rc}, lists {listed(out)}")
    expect(p, header in out, f"(a) the list's header does not say keying the Portfolio places "
                             f"its projects: {out[:600]}")
    # (b) every listed path keyed: the run refuses the project keys and writes nothing.
    every = {PORT_ALPHA: "org-a", PROJECTS[0]: "org-a", PROJECTS[1]: "org-a"}
    spec_path = write_spec(base, _client(every), "every.json")
    before = tree_hash(root)
    rc, out = run_tool(root, "--spec", str(spec_path))
    expect(p, rc == 2 and "V-PRJ-12" in out, f"(b) every listed path keyed: exit {rc}: {out[-300:]}")
    rc, out = run_tool(root, "--spec", str(spec_path), "--apply", "--plan", "0" * 64)
    expect(p, rc == 2 and tree_hash(root) == before,
           f"(b) with --apply: exit {rc}, the tree {'unchanged' if tree_hash(root) == before else 'changed'}")
    # (c) the Portfolio record alone: the list is empty and the composer places both projects.
    rc, out, arc, aout, _rid = preview_and_apply(
        root, write_spec(base, _client({PORT_ALPHA: "org-a"}), "portfolio.json"))
    expect(p, rc == 0 and arc == 0 and LIST_NONE in out and UNREADABLE_NONE in out,
           f"(c) the Portfolio alone: preview {rc}, apply {arc}: {out[-600:]} {aout[-300:]}")
    crc, seg = _segment(root)
    expect(p, crc == 0 and seg == ("none", "none", "none"), f"(c) the composer: exit {crc}, {seg}")
    # (d) step 5 on a fresh copy: the projects alone leave the Portfolio listed; keying the
    # Portfolio then clears the projects' own keys in the same act.
    base, root, more = _added_org_a(tmp, "projects-first")
    p += more
    projects = {PROJECTS[0]: "org-a", PROJECTS[1]: "org-a"}
    rc, out, arc, aout, _rid = preview_and_apply(
        root, write_spec(base, _client(projects), "projects.json"))
    last = aout.strip().splitlines()[-1] if aout.strip() else ""
    expect(p, rc == 1 and arc == 1 and listed(out) == [(PORT_ALPHA, "Portfolio", "port-alpha")],
           f"(d) the projects alone: preview {rc}, apply {arc}, lists {listed(out)}")
    expect(p, "a Portfolio record you key clears its projects' own keys, so leave those projects "
              "out" in last, f"(d) the post-apply line does not say to leave the projects out: {last}")
    rc, out, arc, aout, _rid = preview_and_apply(
        root, write_spec(base, _client({PORT_ALPHA: "org-a"}), "then-portfolio.json"))
    expect(p, rc == 0 and arc == 0 and LIST_NONE in out,
           f"(d) then the Portfolio alone: preview {rc}, apply {arc}: {aout[-300:]}")
    expect(p, not any(KEY in own_scalars(root / rel) for rel in PROJECTS),
           "(d) a project still carries its own key after its Portfolio was keyed")
    crc, seg = _segment(root)
    expect(p, crc == 0 and seg == ("none", "none", "none"), f"(d) the composer: exit {crc}, {seg}")
    return p


# --------------------------------------------------------------------------- #
# A closed or an archived organization the spec does not list: counted, never named.
# --------------------------------------------------------------------------- #

B_HOME, B_PERSON = "org-b-home", "_pmo/people/person-org-b-operator.md"
BY_ID = [{"organization_id": "org-a"}, {"organization_id": "org-b"}]
ONLY_A, WITH_B = ADOPT_BOTH[:1], ADOPT_BOTH[:1] + [{"organization_id": "org-b"}]
LEAVES = "adding an organization changes no file of one that has ended"


def _see(state: str) -> str:
    return ("the --list-to list of org-b's export names its files"
            + (", and org-b can be reopened first" if state == "closed" else ""))


def _said_of_b(out: str) -> list:
    """Every id, folder name and file name of org-b in `out`: each carries `-b` or starts with
    `b-`. Not counted: a run id, and org-b itself in the texts that count its files."""
    rest = re.sub(r"\d{8}T\d{6}Z-[0-9a-f]{6}|org-b \[\w+\]|org-b's export|org-b can be reopened", "", out)
    return re.findall(r"[^\s,;:()'\"]*(?:-b\d*\b|\bb-\w)[^\s,;:()'\"]*", rest)


def _files_of(root: Path, *folders) -> dict:
    """{path: bytes} of every file under `folders`, hidden copies included."""
    return {f.relative_to(root).as_posix(): f.read_bytes()
            for folder in folders for f in sorted((root / folder).rglob("*")) if f.is_file()}


def _keyed(text: str, value: str) -> str:
    """A record's text with an owner key line added."""
    return text.replace("\n---\n", f"\n{KEY}: {value}\n---\n", 1)


def _person(pid: str) -> str:
    return (f"---\nentity_type: Person\nperson_id: {pid}\nfull_name: \"Somebody\"\n"
            "primary_role: \"Role\"\nlifecycle_state: active\n---\n# Somebody\n")


def _ended(tmp: Path, name: str, state: str, plant: dict) -> tuple:
    """(base, root): the two-organization fixture with org-b in `state` and org-b-home/ as its
    home. Its operator's Person is there, so that a spec can list org-b by its id alone."""
    base = tmp / name
    base.mkdir()
    root = copy_tree(TWO_ORG, base, plant={
        B_PERSON: _keyed(_person("person-org-b-operator"), "org-b"), **plant})
    record = root / "_config/org-b.md"
    record.write_text(record.read_text(encoding="utf-8").replace(
        "lifecycle_state: active", f'lifecycle_state: {state}\nowned_paths:\n  - "projects/{B_HOME}"', 1),
        encoding="utf-8")
    return base, root


# A project in org-b's home with no owner key, and no record of its portfolio: only its folder says whose it is.
PLACED = f"{B_HOME}/proj-b9"
PLACED_TEXT = "---\nentity_type: Project\nproject_id: proj-b9\nportfolio_id: port-none\n---\n# Project\n"

# Files of org-b for every line that counts them, beside org-a's own operator Person in one of
# org-b's folders, an open initiative of org-a, and a portfolio of nobody whose key cannot be read.
B_EVERY = {
    f"{B_HOME}/plans/b-done.md": _initiative("completed"), "proj-b/b-cancelled.md": _initiative("cancelled"),
    f"{B_HOME}/systems/sys-b.md": SYSTEM, "proj-b/person-b-9.md": _person("person-b-9"),
    "_config/port-b/vendor-b.md": _keyed("---\nentity_type: Vendor\nvendor_id: vendor-x\n---\n# Vendor\n", "org-none"),
    "_config/port-lost/portfolio-record.md": _keyed(
        "---\nentity_type: Portfolio\nportfolio_id: port-lost\nlifecycle_state: active\n---\n# Lost\n", "org-none"),
    "proj-b8/PROJECT.md": _keyed(
        "---\nentity_type: Project\nproject_id: proj-b8\nportfolio_id: port-lost\n---\n# Project\n", "org-b"),
    "_config/port-b/a-op.md": _keyed(_person("person-org-a-operator"), "org-a"),
    "_pmo/people/person-sponsor.md": _keyed(SPONSOR_PERSON, "org-a"), "proj-a/a-open.md": _initiative("active")}


def _by_state(tmp: Path, plant: dict) -> list:
    """[(state, label, exit, preview)] of a spec that lists org-a, with org-b in each state, and of
    one that lists org-b too."""
    cases, calls = (("active", ONLY_A), ("closed", ONLY_A), ("archived", ONLY_A), ("closed", WITH_B)), []
    for state, orgs in cases:
        base, root = _ended(tmp, f"{state}-{len(orgs)}", state, plant)
        calls.append((root, "--spec", write_spec(base, {"spec_version": 1, "organizations": orgs})))
    return [(state, f"{state}, {len(orgs)} listed", *got) for (state, orgs), got in zip(cases, run_each(calls))]


def _names(out: str, *words) -> list:
    return [w for w in words if w in out]


@arm
def ended_initiatives_counted(tmp: Path) -> list:
    """Both kinds of initiative line, for files in org-b's home and in one of its projects.
    Named as before: a file of org-a and one of nobody, and org-b's own while it is active."""
    p = []
    both = _initiative("active").replace("sponsor: person", "sponsor_external: \"Somebody\"\nsponsor: person")
    lost = _initiative("active").replace("person-sponsor", "person-none")
    hers = {f"{B_HOME}/plans/b-done.md": _initiative("completed"), f"{B_HOME}/plans/b-both.md": both,
            f"{B_HOME}/plans/b-lost.md": lost, "proj-b/b-cancelled.md": _initiative("cancelled"),
            f"{B_HOME}/plans/b-open.md": _initiative("active"), "proj-b/b-proposed.md": _initiative("proposed")}
    others = {"_pmo/initiatives/x-done.md": _initiative("completed"), "proj-a/a-open.md": _initiative("active"),
              "_pmo/initiatives/x-open.md": _initiative("active")}
    sponsor = {"_pmo/people/person-sponsor.md": _keyed(SPONSOR_PERSON, "org-a")}
    for state, label, rc, out in _by_state(tmp, {**hers, **others, **sponsor}):
        counted = state != "active"
        expect(p, rc == 0, f"{label}: exit {rc}: {out[-300:]}")
        named = _names(out, *hers, "person-none")
        expect(p, named == ([] if counted else [*hers, "person-none"]), f"{label}: names {named}")
        expect(p, _names(out, *others) == list(others), f"{label}: control: {_names(out, *others)}")
        lines = [f"initiative reported: 4 file(s) of org-b [{state}], not named: each is not open, carries both "
                 f"sponsor and sponsor_external, or names a sponsor that resolves to no Person; {_see(state)}",
                 f"initiative left as it is: 2 file(s) of org-b [{state}], not named: {LEAVES}; {_see(state)}"]
        expect(p, [ln in out.splitlines() for ln in lines] == [counted] * 2, f"{label}: the counts: {out[:900]}")
    return p


@arm
def ended_lists_counted(tmp: Path) -> list:
    """The two lists after the plan: a record with no key and one whose key cannot be read, in
    org-b's home, in its project and in its portfolio's folder. Those with no key are left as they
    are, on a line of their own, and are not among the ones to add to keys; org-a's, nobody's and
    an active org-b's stay named."""
    p = []
    vendor = _keyed("---\nentity_type: Vendor\nvendor_id: vendor-x\n---\n# Vendor\n", "org-none")
    lost = _keyed("---\nentity_type: Portfolio\nportfolio_id: port-lost\nlifecycle_state: active\n---\n# Lost\n",
                  "org-none")
    member = "---\nentity_type: Project\nproject_id: {}\nportfolio_id: port-lost\n---\n# Project\n"
    plain = {f"{B_HOME}/systems/sys-b.md": SYSTEM, "proj-b/person-b-9.md": _person("person-b-9"),
             f"{B_HOME}/proj-b9/PROJECT.md": UNFILED_PROJECT.replace("proj-c", "proj-b9")}
    unread = {"_config/port-b/vendor-b.md": vendor}
    others = {"_pmo/systems/sys-a.md": SYSTEM, "proj-a/person-a-9.md": _person("person-a-9"),
              "proj-c/PROJECT.md": UNFILED_PROJECT}
    odd = {"_pmo/vendors/vendor-x.md": vendor, "_config/port-lost/portfolio-record.md": lost}
    # The projects of the portfolio whose key cannot be read: org-b's by its own key; one in
    # org-b's home whose owner nothing tells, which stays named; and one of nobody.
    members = {"proj-b8/PROJECT.md": _keyed(member.format("proj-b8"), "org-b"),
               f"{B_HOME}/proj-e/PROJECT.md": member.format("proj-e"), "proj-d/PROJECT.md": member.format("proj-d")}
    for state, label, rc, out in _by_state(tmp, {**plain, **unread, **others, **odd, **members}):
        counted = state != "active"
        expect(p, rc == 1 and f"after the plan ({len(others) + (0 if counted else len(plain))}): add" in out
               and f"after the plan ({len(unread) + len(odd)}): repair" in out, f"{label}: exit {rc}: {out[:900]}")
        want = set(others) | (set() if counted else set(plain))
        expect(p, {rel for rel, _c, _i in listed(out)} == want, f"{label}: lists {listed(out)}")
        want = {**dict.fromkeys(odd), **({} if counted else unread)}
        got = {e[0]: e[4] for e in unreadable_entries(out)}
        expect(p, set(got) == set(want), f"{label}: unreadable {got}")
        expect(p, ", ".join(got.get("_config/port-lost/portfolio-record.md", [])) == (
            f"proj-d, proj-e, 1 of org-b [{state}], not named" if counted else "proj-b8, proj-d, proj-e"), f"{label}: {got}")
        lines = [f"records with no owner key left as they are: 3 file(s) of org-b [{state}], not named: {LEAVES}; "
                 f"{_see(state)}", f"  ! 1 file(s) of org-b [{state}], not named: {_see(state)}"]
        expect(p, [ln in out.splitlines() for ln in lines] == [counted] * 2, f"{label}: the counts: {out[:900]}")
        expect(p, not counted or not _names(out, B_HOME, "proj-b", "person-b", "port-b", "vendor-b"),
               f"{label}: names {_names(out, B_HOME, 'proj-b', 'person-b', 'port-b', 'vendor-b')}")
    return p


@arm
def ended_refusals_name_no_file(tmp: Path) -> list:
    """Each refusal that is about a file: with org-b active it names the file, with org-b closed
    it says whose file it is and what to do. Exit 2 either way. What the operator typed is
    repeated: an id, or a path given in keys. A Person with no key that a new organization names
    is refused only with org-b closed or archived: it is keyed, and named, with org-b active."""
    p = []
    whole = dict(new_org("org-c"), operator_person=dict(operator("org-c"), person_id="person-b-1"))
    alone = dict(new_org("org-c"), operator_person={"person_id": "person-b-1"})
    hers, system = _keyed(_person("person-b-1"), "org-b"), _keyed(SYSTEM, "org-b")
    where, leave = "in a file of org-b [closed] that is not named", "; or leave 'org-b' out of the spec"
    cases = {
        "taken": (whole, {}, {f"{B_HOME}/people/b-one.md": hers},
                  f"Person 'person-b-1' already exists ({B_HOME}/people/b-one.md) (V-PER-02): name it by person_id alone",
                  f"Person 'person-b-1' already exists, {where} (V-PER-02): give the new Person another person_id"),
        "twice": (alone, {}, {f"{B_HOME}/people/b-one.md": hers, "_pmo/people/a-one.md": _keyed(hers, "org-a")
                              .replace(f"{KEY}: org-b\n", "")},
                  f"person_id 'person-b-1' is carried by 2 records (_pmo/people/a-one.md, {B_HOME}/people/b-one.md) "
                  "(V-PER-02); repair them by hand first",
                  "person_id 'person-b-1' is carried by 2 records (_pmo/people/a-one.md, 1 of org-b [closed], not "
                  "named) (V-PER-02); search the projects folder for the person_id and repair them by hand first"),
        "keyed": (alone, {}, {f"{B_HOME}/people/b-one.md": hers},
                  f"the operator Person {B_HOME}/people/b-one.md carries owner key 'org-b' (ok), not organization "
                  "'org-c': a key change between organizations is a move, never part of adding one",
                  f"the operator Person 'person-b-1', {where}, carries owner key 'org-b' (ok), not organization "
                  "'org-c': a key change between organizations is a move, never part of adding one"),
        "key not read": (alone, {}, {f"{B_HOME}/people/b-one.md": _keyed(_person("person-b-1"), "org-none")},
                         f"the operator Person {B_HOME}/people/b-one.md carries owner key 'org-none' (unresolved), "
                         "not organization 'org-c': a key change between organizations is a move, never part of "
                         "adding one",
                         f"the operator Person 'person-b-1', {where}, carries an owner key that cannot be read "
                         "(unresolved), not organization 'org-c': a key change between organizations is a move, "
                         "never part of adding one"),
        "person file": (whole, {}, {"_pmo/people/person-b-1.md": system},
                        "_pmo/people/person-b-1.md already exists and carries no Person 'person-b-1': move it aside first",
                        "the file for Person 'person-b-1' already exists, is of org-b [closed] and carries no such "
                        "Person: give the new Person another person_id"),
        "organization file": (whole, {}, {"_config/org-c.md": system},
                              "_config/org-c.md already exists and is not an Organization record the composer reads: "
                              "move it aside first",
                              "the file for organization 'org-c' already exists, is of org-b [closed] and is not an "
                              "Organization record the composer reads: give the new organization another organization_id"),
        "portfolio": (ONLY_A[0], {"proj-b/PROJECT.md": "org-a"}, {},
                      "keys: proj-b/PROJECT.md is a project of portfolio port-b, whose Portfolio record carries a key "
                      "or gets one in this plan; a project's own key is a fallback only while its Portfolio carries "
                      "none (V-PRJ-12)",
                      "keys: proj-b/PROJECT.md is a project of a portfolio of org-b [closed], not named, whose "
                      "Portfolio record carries a key; a project's own key is a fallback only while its Portfolio "
                      "carries none (V-PRJ-12): leave it out of keys"),
        # What the record of a listed org-b holds: its path, and its operator Person's id.
        "other fields": (dict(new_org("org-b"), organization_name="Another"), {}, {},
                         "organization_id 'org-b' already has a record (_config/org-b.md) with another operator Person "
                         "or other fields (V-ORG-02): name it by organization_id alone, and the tool leaves it as it is",
                         "organization_id 'org-b' already has a record with another operator Person or other fields "
                         "(V-ORG-02): name it by organization_id alone, and the tool leaves it as it is"),
        "another person": ({"organization_id": "org-b", "operator_person": operator("org-x")}, {}, {},
                           "organization 'org-b' names operator Person 'person-org-b-operator'; the spec's "
                           "operator_person 'person-org-x-operator' is another (V-ORG-05)",
                           "organization 'org-b' names another operator Person than the spec's "
                           f"'person-org-x-operator' (V-ORG-05){leave}"),
        "no person": ({"organization_id": "org-b"}, {}, {B_PERSON: TERMS},
                      "organization 'org-b': its operator_person_id 'person-org-b-operator' resolves to no Person; "
                      "give operator_person with that person_id, full_name and primary_role (V-ORG-05)",
                      "organization 'org-b': its operator_person_id resolves to no Person; give operator_person with "
                      f"that person_id, full_name and primary_role (V-ORG-05){leave}"),
        "two persons": ({"organization_id": "org-b"}, {}, {f"{B_HOME}/op.md": _person("person-org-b-operator")},
                        f"person_id 'person-org-b-operator' is carried by 2 records ({B_PERSON}, {B_HOME}/op.md) "
                        "(V-PER-02); repair them by hand first",
                        "the operator_person_id of 'org-b' is carried by 2 records (2 of org-b [closed], not named) "
                        f"(V-PER-02); search the projects folder for the person_id and repair them by hand first{leave}"),
        "its key not read": ({"organization_id": "org-b"}, {}, {
            B_PERSON: TERMS, f"{B_HOME}/op.md": _keyed(_person("person-org-b-operator"), "org-none")},
                             f"the operator Person {B_HOME}/op.md carries owner key 'org-none' (unresolved), not "
                             "organization 'org-b': a key change between organizations is a move, never part of "
                             "adding one",
                             f"the operator Person of 'org-b', {where}, carries an owner key that cannot be read "
                             "(unresolved), not organization 'org-b': a key change between organizations is a move, "
                             f"never part of adding one{leave}")}
    runs, calls = [], []                  # (label, exit, a whole line of the output, or all of it), the call

    def ask(label, state, plant, org, rc, line=None, whole=None, keys=None):
        base, root = _ended(tmp, f"{label}-{state}".replace(" ", "-"), state, plant)
        calls.append((root, "--spec", write_spec(base, {"spec_version": 1, "organizations": [org], "keys": keys or {}})))
        runs.append((f"{label}, {state}", rc, line, whole and f"add-organization: {whole}\n"))

    for name, (org, keys, plant, before, after) in cases.items():
        for state, want in (("active", before), ("closed", after)):
            ask(name, state, plant, org, 2, whole=want, keys=keys)
    assigned = {"_config/port-b/a-op.md": _keyed(_person("person-org-a-operator"), "org-a")}
    in_place = dict(new_org("org-b", "client"), organization_name="Example Client (fixture)")
    for state, who, record in (("active", "_config/port-b/a-op.md", "_config/org-b.md (Organization org-b)"),
                               ("closed", "the operator Person 'person-org-a-operator'", "Organization org-b")):
        ask("assigned", state, assigned, {"organization_id": "org-a"}, 0, f"already assigned: {who} (org-a)")
        ask("in place", state, {}, in_place, 0, f"in place: {record} already exists")
    for kind, rel, project, rc in (("keyless", f"{B_HOME}/people/b-one.md", {}, 0),
                                   ("keyless in a project", f"{PLACED}/b-one.md", {f"{PLACED}/PROJECT.md": PLACED_TEXT}, 1)):
        keyless = {rel: _person("person-b-1"), **project}         # the project has no key either: exit 1
        ask(kind, "active", keyless, alone, rc,
            f"  {rel}  set {KEY}: org-c  [owner-key] the operator's own Person in org-c: the bootstrap key, "
            "written after the Organization record that names it (protocol § 3.9)")
        for state in ("closed", "archived"):
            ask(kind, state, keyless, alone, 2, whole=(
                f"the operator Person 'person-b-1', in a file of org-b [{state}] that is not named, carries no owner "
                f"key, and {LEAVES}: give the new organization another person_id"))
    for (label, code, line, whole), (rc, out) in zip(runs, run_each(calls)):
        expect(p, rc == code and (out == whole if whole else line in out.splitlines()), f"{label}: exit {rc}: {out[-700:]}")
    return p


@arm
def ended_keys_refused(tmp: Path) -> list:
    """A keys entry that would write into a file of org-b: a path the spec gives, which is
    repeated, and a Portfolio record of nobody whose project of org-b carries a key of its own,
    which is counted. The harness stops, and counts, when that project has no key and lies in
    org-b's home. Listing org-b changes none of them. Planned as before with org-b active, and
    in every state a file of nobody that the spec keys to org-b."""
    p = []
    system, port, free = f"{B_HOME}/systems/sys-b.md", "_config/port-x/portfolio-record.md", "_pmo/systems/sys-a.md"
    placed = f"{PLACED}/PROJECT.md"
    member = "---\nentity_type: Project\nproject_id: proj-b7\nportfolio_id: port-x\n---\n# Project\n"
    plant = {system: SYSTEM, free: SYSTEM, "proj-b7/PROJECT.md": _keyed(member, "org-b"),
             placed: PLACED_TEXT,
             port: "---\nentity_type: Portfolio\nportfolio_id: port-x\nlifecycle_state: active\n---\n# Portfolio\n"}
    beside = port.replace("port-x", "port-y")
    plant.update({beside: plant[port].replace("port-x", "port-y"),
                  f"{B_HOME}/proj-b6/PROJECT.md": member.replace("proj-b7", "proj-b6").replace("port-x", "port-y")})
    also = (f"keys: keying {port} also concerns the own key of 1 project(s) of org-b [{{0}}], not named, and {LEAVES}: "
            f"leave {port} out of keys; {{1}}")
    cases = {"a path": (system, "org-a", f"  {system}  set {KEY}: org-a",
                        f"keys: {system} is a file of org-b [{{0}}], and {LEAVES}: leave it out of keys; {{1}}"),
             "its own path": (system, "org-b", f"  {system}  set {KEY}: org-b",
                              f"keys: {system} is a file of org-b [{{0}}], and {LEAVES}: leave it out of keys; {{1}}"),
             "a project only its folder tells": (placed, "org-a", f"  {placed}  set {KEY}: org-a",
                                                 f"keys: {placed} is a file of org-b [{{0}}], and {LEAVES}: leave it out "
                                                 "of keys; {1}"),
             "a portfolio": (port, "org-b", f"  proj-b7/PROJECT.md  clear {KEY}", also),
             "a portfolio of another": (port, "org-a", "member proj-b7/PROJECT.md's own key 'org-b'", also),
             "a portfolio whose project only its folder tells": (
                 beside, "org-a", f"  {beside}  set {KEY}: org-a",
                 f"STOP: {beside}: 1 member(s) belong to organization org-b [{{0}}] by the folder they are in; the act "
                 "stops (§ 3.0d). Name another portfolio in the projects that are not of that organization, and key that one"),
             "nobody's": (free, "org-b", f"  {free}  set {KEY}: org-b", None)}
    runs, calls = [], []
    for state, orgs in (("active", ONLY_A), ("closed", ONLY_A), ("closed", WITH_B), ("archived", ONLY_A)):
        base, root = _ended(tmp, f"{state}-{len(orgs)}", state, plant)
        for n, (name, (rel, value, planned, refused)) in enumerate(cases.items()):
            runs.append((f"{name}, {state}, {len(orgs)} listed", state, planned, refused))
            calls.append((root, "--spec", write_spec(base, {
                "spec_version": 1, "organizations": orgs, "keys": {rel: value}}, f"{n}.json")))
    for (label, state, planned, refused), (rc, out) in zip(runs, run_each(calls)):
        if state == "active" or refused is None:
            expect(p, rc == 1 and planned in out, f"{label}: exit {rc}: {out[-900:]}")
        elif refused.startswith("STOP: "):
            expect(p, rc == 1 and refused.format(state) in out.splitlines() and not _said_of_b(out),
                   f"{label}: exit {rc}, names {_said_of_b(out)}: {out[-900:]}")
        else:
            expect(p, (rc, out) == (2, f"add-organization: {refused.format(state, _see(state))}\n"),
                   f"{label}: exit {rc}: {out[-900:]}")
    return p


@arm
def ended_run_names_and_writes_none(tmp: Path) -> list:
    """One run with every counted line in it, previewed and applied: nothing it prints, the
    harness's lines included, names an id, a folder or a file of org-b, and none of org-b's files
    changes. With org-b active the same run names them and moves its three sponsors. A refusal
    prints nothing else, so ended_refusals_name_no_file and ended_keys_refused have those."""
    p, folders = [], (B_HOME, "proj-b", "_config/port-b", "proj-b8")
    hers = {f"{B_HOME}/plans/b-open.md": _initiative("active"), "proj-b/b-proposed.md": _initiative("proposed"),
            f"{PLACED}/b-later.md": _initiative("active")}
    states = ("active", "closed", "archived")
    trees = [_ended(tmp, state, state, {**B_EVERY, **hers, f"{PLACED}/PROJECT.md": PLACED_TEXT}) for state in states]
    was = [_files_of(root, *folders) for _base, root in trees]
    spec = {"spec_version": 1, "organizations": BY_ID, "initiative_sponsor": OPERATOR}
    ran = apply_each([(root, write_spec(base, spec)) for base, root in trees])
    for state, (_base, root), before, (rc, out, arc, aout) in zip(states, trees, was, ran):
        expect(p, (rc, arc) == (1, 1), f"{state}: preview {rc}, apply {arc}: {aout[-600:]}")
        moved = [r for r in (*hers, "proj-a/a-open.md") if own_scalars(root / r).get("sponsor_external") == OPERATOR]
        expect(p, moved == ([*hers] if state == "active" else []) + ["proj-a/a-open.md"], f"{state}: moved {moved}")
        lines = ["already assigned: the operator Person 'person-org-a-operator' (org-a)",
                 f"initiative reported: 2 file(s) of org-b [{state}], not named: each is not open, carries both sponsor "
                 f"and sponsor_external, or names a sponsor that resolves to no Person; {_see(state)}",
                 f"initiative left as it is: 3 file(s) of org-b [{state}], not named: {LEAVES}; {_see(state)}",
                 f"records with no owner key left as they are: 3 file(s) of org-b [{state}], not named: {LEAVES}; "
                 f"{_see(state)}",
                 "  ! _config/port-lost/portfolio-record.md (Portfolio port-lost) key is unresolved; projects left "
                 f"unplaced: 1 of org-b [{state}], not named",
                 f"  ! 1 file(s) of org-b [{state}], not named: {_see(state)}"]
        for what, said in (("preview", out), ("apply", aout)):
            names = set(_said_of_b(said))
            expect(p, "act: move the sponsor of proj-a/a-open.md to sponsor_external" in said, f"{state}, {what}: control")
            expect(p, len(names) > 8 if state == "active" else not names, f"{state}, {what}: names {sorted(names)}")
            expect(p, [ln in said.splitlines() for ln in lines] == [state != "active"] * len(lines),
                   f"{state}, {what}: the counts: {said[:2500]}")
        expect(p, (_files_of(root, *folders) == before) == (state != "active"), f"{state}: org-b's files")
    return p


@arm
def ended_listed_is_no_exception(tmp: Path) -> list:
    """A spec that lists org-b by its id gives, byte for byte, the preview of one that does not,
    the plan digest included. The one difference is org-b's operator Person where the record is
    nobody's: it is keyed to org-b, and named, as before."""
    p, calls, person = [], [], _person("person-org-b-operator")
    for state in ("closed", "archived"):
        for whose, plant in (("hers", {B_PERSON: TERMS, f"{B_HOME}/op.md": person}), ("nobodys", {B_PERSON: person})):
            base, root = _ended(tmp, f"{state}-{whose}", state, {**B_EVERY, **plant})
            calls += [(root, "--spec", write_spec(base, {
                "spec_version": 1, "organizations": orgs, "initiative_sponsor": OPERATOR}, f"{len(orgs)}.json"))
                for orgs in (BY_ID[:1], BY_ID)]
    got = run_each(calls)
    for state, (without, listing, *nobodys) in (("closed", got[:4]), ("archived", got[4:])):
        expect(p, without == listing and without[0] == 1 and DIGEST.search(without[1]),
               f"{state}: not listed {without}, listed {listing}")
        for (_rc, out), want in zip(nobodys, ((False, True), (True, False))):
            expect(p, (f"  {B_PERSON}  set {KEY}: org-b" in out, (B_PERSON, "Person", "") in listed(out)) == want,
                   f"{state}, nobody's: {out[:900]}")
    return p


@arm
def ended_add_finishes(tmp: Path) -> list:
    """An organization is added beside org-b, listed by its id as the guide's steps say, whose
    operator Person has no owner key: previewed and applied, exit 0 both times, and that file is
    as it was, with no copy beside it."""
    p, runs, was, states = [], [], [], ("closed", "archived")
    for state in states:
        base, root = _ended(tmp, state, state, {f"{B_HOME}/op.md": _person("person-org-b-operator")})
        (root / B_PERSON).unlink()
        was.append(_files_of(root, B_HOME))
        runs.append((root, write_spec(base, {"spec_version": 1, "organizations": [new_org("org-c"), *WITH_B]})))
    ran = apply_each(runs)
    later = run_each([(root, "--spec", spec) for root, spec in runs])
    for state, (root, _spec), before, (rc, out, arc, aout), again in zip(states, runs, was, ran, later):
        expect(p, (rc, arc) == (0, 0) and LIST_NONE in out, f"{state}: preview {rc}, apply {arc}: {out[:900]} {aout[-400:]}")
        expect(p, f"records with no owner key left as they are: 1 file(s) of org-b [{state}], not named: {LEAVES}; "
                  f"{_see(state)}" in out.splitlines(), f"{state}: the count: {out[:900]}")
        expect(p, (root / "_config/org-c.md").is_file() and _files_of(root, B_HOME) == before, f"{state}: the files")
        expect(p, again[0] == 0 and "nothing to do: every record the spec names is already in place" in again[1],
               f"{state}: a second run: {again}")
    return p


@arm
def ended_alone_still_named(tmp: Path) -> list:
    """With one organization on disk every line names its file, a closed organization's too, also
    when this run adds the second."""
    p = []
    rel, sys_b = f"{B_HOME}/plans/b-done.md", f"{B_HOME}/systems/sys-b.md"
    person, plan = f"{B_HOME}/people/b-one.md", f"{B_HOME}/plans/b-open.md"
    base, root = _ended(tmp, "alone", "closed", {
        rel: _initiative("completed"), sys_b: SYSTEM, person: _person("person-b-1"),
        plan: _initiative("active"), "_pmo/people/person-sponsor.md": SPONSOR_PERSON})
    (root / "_config/org-a.md").unlink()
    whole = dict(new_org("org-a"), operator_person=dict(operator("org-a"), person_id="person-b-1"))
    listing, refusal, writes = run_each([(root, "--spec", write_spec(base, {"spec_version": 1, **spec}, name))
                                         for name, spec in (
        ("one.json", {"organizations": [new_org("org-a")]}), ("two.json", {"organizations": [whole]}),
        ("three.json", {"initiative_sponsor": OPERATOR, "keys": {sys_b: "org-a"}, "organizations": [
            dict(new_org("org-a"), operator_person={"person_id": "person-b-1"})]}))])
    rc, out = listing
    expect(p, "organizations: 1 before this run, 2 after it" in out and f"initiative reported: {rel} is completed" in out
           and (sys_b, "System", "") in listed(out) and "not named" not in out, f"exit {rc}: {out[:900]}")
    rc, out = refusal
    expect(p, rc == 2 and f"already exists ({person})" in out, f"a refusal: exit {rc}: {out[-300:]}")
    rc, out = writes
    want = [f"  {person}  set {KEY}: org-a", f"  {plan}  set sponsor_external: {OPERATOR}", f"  {sys_b}  set {KEY}: org-a"]
    expect(p, _names(out, *want) == want, f"the writes: exit {rc}: {out[:900]}")
    return p


def _qf02(tmp: Path, plant: dict, keys: dict) -> tuple:
    """A planted key state under Runbook 2: (problems, root, preview exit, preview output,
    apply exit, apply output)."""
    base, root, p = _added_org_a(tmp, "qf02", plant)
    rc, out, arc, aout, _rid = preview_and_apply(root, write_spec(base, _client(keys), "client.json"))
    return p, root, rc, out, arc, aout


def _one_unreadable(p: list, out: str, want: tuple) -> None:
    """Exactly one unreadable entry, of this (class, id, disposition, projects)."""
    got = [e[1:] for e in unreadable_entries(out)]
    expect(p, got == [want], f"the unreadable entries are {got}, not [{want}]")


@arm
def qf02_duplicate_portfolio(tmp: Path) -> list:
    """Two records of one portfolio, one keyed by the plan to an organization this same
    run creates: the portfolio is placed, so nothing is listed (E-4)."""
    p, root, rc, out, arc, aout = _qf02(tmp, {"_config/port-alpha-copy.md": _portfolio_copy()},
                                         {PORT_ALPHA: "example-client"})
    expect(p, rc == 0 and arc == 0 and LIST_NONE in out and UNREADABLE_NONE in out,
           f"preview {rc}, apply {arc}, lists {listed(out)}: {out[-400:]}")
    crc, seg = _segment(root)
    expect(p, crc == 0 and seg is not None and seg[0] == "none",
           f"control: the composer lists an unassigned Portfolio: exit {crc}, {seg}")
    p += _list_parity(root, out)
    return p


def _portfolio_key_arm(tmp: Path, value: str, disposition: str) -> list:
    """The Portfolio record carries a key the composer cannot read: the tool reports it on
    its own line, naming the projects it leaves unplaced, and exits 1."""
    p, root, rc, out, arc, aout = _qf02(tmp, {PORT_ALPHA: _with_key(PORT_ALPHA, value)}, None)
    expect(p, rc == 1 and arc == 1 and LIST_NONE in out,
           f"preview {rc}, apply {arc}: {out[-400:]} {aout[-200:]}")
    _one_unreadable(p, out, ("Portfolio", "port-alpha", disposition, ["proj-alpha", "proj-gamma"]))
    crc, seg = _segment(root)
    expect(p, crc == 0 and seg is not None and f"proj-alpha ({disposition})" in seg[2],
           f"control: the composer's unreadable list lacks the project: exit {crc}, {seg}")
    p += _list_parity(root, out)
    return p


@arm
def qf02_portfolio_key_unresolved(tmp: Path) -> list:
    """E-11: a Portfolio key naming no Organization record."""
    return _portfolio_key_arm(tmp, "org-zzz", "unresolved")


@arm
def qf02_portfolio_key_polluted(tmp: Path) -> list:
    """A Portfolio key carrying a comment."""
    return _portfolio_key_arm(tmp, "org-a # keyed by hand", "polluted")


@arm
def qf02_portfolio_key_neutral(tmp: Path) -> list:
    """neutral, which only a shared page may hold, on a Portfolio record."""
    return _portfolio_key_arm(tmp, "neutral", "neutral")


@arm
def qf02_portfolio_keys_conflicting(tmp: Path) -> list:
    """Two records of one portfolio keyed to different organizations after the plan."""
    p, root, rc, out, arc, aout = _qf02(
        tmp, {"_config/port-alpha-copy.md": _portfolio_copy("example-client")}, {PORT_ALPHA: "org-a"})
    expect(p, rc == 1 and arc == 1 and LIST_NONE in out,
           f"preview {rc}, apply {arc}: {out[-400:]} {aout[-200:]}")
    _one_unreadable(p, out, ("Portfolio", "port-alpha", "conflicting", ["proj-alpha", "proj-gamma"]))
    crc, seg = _segment(root)
    expect(p, crc == 0 and seg is not None and "proj-alpha (conflicting)" in seg[2],
           f"control: the composer's unreadable list lacks the project: exit {crc}, {seg}")
    p += _list_parity(root, out)
    return p


@arm
def qf02_project_key_unresolved(tmp: Path) -> list:
    """A project's own key naming no Organization record, under an unkeyed Portfolio."""
    p, root, rc, out, arc, aout = _qf02(tmp, {PROJECTS[0]: _with_key(PROJECTS[0], "org-zzz")},
                                         {PROJECTS[1]: "org-a"})
    expect(p, rc == 1 and arc == 1 and listed(out) == [(PORT_ALPHA, "Portfolio", "port-alpha")],
           f"preview {rc}, apply {arc}, lists {listed(out)}")
    _one_unreadable(p, out, ("Project", "proj-alpha", "unresolved", []))
    crc, seg = _segment(root)
    expect(p, crc == 0 and seg is not None and seg[0] == "port-alpha"
           and seg[2] == "proj-alpha (unresolved)",
           f"control: the composer does not list port-alpha and proj-alpha: exit {crc}, {seg}")
    p += _list_parity(root, out)
    return p


@arm
def qf02_person_key_unresolved(tmp: Path) -> list:
    """A Person whose key names no Organization record: reported, and exit 1."""
    person = "_pmo/people/person-x.md"
    p, root, rc, out, arc, aout = _qf02(
        tmp, {person: "---\nentity_type: Person\nperson_id: person-x\n"
                      f"{KEY}: org-zzz\n---\n# Person X\n"}, {PORT_ALPHA: "org-a"})
    expect(p, rc == 1 and arc == 1 and LIST_NONE in out,
           f"preview {rc}, apply {arc}: {out[-400:]} {aout[-200:]}")
    _one_unreadable(p, out, ("Person", "", "unresolved", []))
    expect(p, any(e[0] == person for e in unreadable_entries(out)), f"{person} is not named")
    expect(p, "1 owner key(s) cannot be read" in aout,
           f"the post-apply line does not report the key: {aout[-300:]}")
    p += _list_parity(root, out)
    return p


@arm
def qf02_shared_page_key_unresolved(tmp: Path) -> list:
    """A shared page whose key names no Organization record: reported on its own line,
    exit 1, and required by the oracle's list parity, which fails the same report with
    that line taken out. `neutral` on a shared page stays readable (ac3_stop_clears)."""
    page = "_pmo/terms.md"
    p, root, rc, out, arc, aout = _qf02(
        tmp, {page: f"---\ntitle: Terms\n{KEY}: org-zzz\n---\n# Terms\n"}, {PORT_ALPHA: "org-a"})
    expect(p, rc == 1 and arc == 1 and LIST_NONE in out,
           f"preview {rc}, apply {arc}: {out[-400:]} {aout[-200:]}")
    _one_unreadable(p, out, ("shared-page", "", "unresolved", []))
    line = f"  ! {page} (shared-page) key is unresolved"
    expect(p, line in out.splitlines(), f"{page} is not named on its own line: {out[-400:]}")
    expect(p, "1 owner key(s) cannot be read" in aout,
           f"the post-apply line does not report the key: {aout[-300:]}")
    p += _list_parity(root, out)
    without = "\n".join(x for x in out.splitlines() if x != line)
    expect(p, any(page in s for s in _list_parity(root, without)),
           "sensitivity: list parity passes a report that leaves the shared page out")
    return p


# --------------------------------------------------------------------------- #
# --migrate-protection (pm1_*). Every run gets an environment built from nothing (no
# PMO_* variable, HOME and CLAUDE_WORKSPACE_ROOT inside the arm) and an explicit
# --workspace-root, so the flat list, the roster and the instance folder all resolve
# inside the arm's temp workspace. Records are written as render_organization writes
# them, with indented protection entries. Organization <k> is the k-th id in sorted order.
# --------------------------------------------------------------------------- #

GENERATOR = TOOLS_DIR.parent / "generate-protection-needles.py"
PM1_LIST = "localized-context-needles.txt"
PM1_ROSTER = "people-roster.yaml"
PM1_A, PM1_A_NAME, PM1_A_FILE = "organization-a", "Organization A", "_config/organization-a.md"
PM1_C, PM1_C_NAME, PM1_C_FILE = "example-client", "Example Client", "_config/example-client.md"
PM1_ORD = {oid: k for k, oid in enumerate(sorted((PM1_A, PM1_C)), 1)}
PM1_OPERATOR = "person-a-001"
PM1_STOPPED = "--migrate-protection stopped: "
PM1_HEADER = "migration harness — preview"


def pm1_record(oid: str, name: str, relationship: str, protection) -> str:
    """An Organization record in render_organization's shape; protection is [(kind, value,
    confidence)], rendered as indented entries, or `protection: []` when empty."""
    lines = ["---", f"id: {oid}", "entity_type: Organization", "lifecycle_state: active",
             "content_lifecycle_pattern: Living", "owning_agent: migration harness",
             "created_date: 2026-07-01", f"organization_id: {oid}", f'organization_name: "{name}"',
             f"relationship: {relationship}", f"operator_person_id: {PM1_OPERATOR}"]
    if protection:
        lines.append("protection:")
        for kind, value, confidence in protection:
            lines += [f"  - kind: {kind}", f'    value: "{value}"', f"    confidence: {confidence}"]
    else:
        lines.append("protection: []")
    lines += ["---", f"# Organization record — {oid}", ""]
    return "\n".join(lines)


def pm1_two(a_entries=(("name", PM1_A_NAME, "high"),),
            c_entries=(("domain", "second-domain.example", "fuzzy"),)) -> dict:
    return {PM1_A_FILE: pm1_record(PM1_A, PM1_A_NAME, "employer", list(a_entries)),
            PM1_C_FILE: pm1_record(PM1_C, PM1_C_NAME, "client", list(c_entries))}


def pm1_roster(*persons) -> str:
    """persons: (person_id, [(field, value)]), in the roster template's quoted-map form."""
    lines = ["people:"]
    for pid, fields in persons:
        lines.append(f"  - person_id: {pid}")
        lines += [f'    {field}: {{ value: "{value}", source: operator, '
                  f'last_verified: "2026-07-01" }}' for field, value in fields]
    return "\n".join(lines) + "\n"


def pm1_ws(tmp: Path, records: dict, list_lines, roster=None) -> tuple:
    """(ws, root): <ws>/projects with the records, <ws>/pmo-instance with the flat list
    and, when given, the roster."""
    ws = tmp / "ws"
    root = ws / "projects"
    (root / "_config").mkdir(parents=True)
    for rel, text in records.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    inst = ws / "pmo-instance"
    inst.mkdir()
    (inst / PM1_LIST).write_text("".join(f"{line}\n" for line in list_lines), encoding="utf-8")
    if roster is not None:
        (inst / PM1_ROSTER).write_text(roster, encoding="utf-8")
    return ws.resolve(), root.resolve()


def pm1_env(ws: Path) -> dict:
    return {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(ws),
            "CLAUDE_WORKSPACE_ROOT": str(ws), "LANG": "en_US.UTF-8", "TMPDIR": str(ws.parent),
            "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1"}


def pm1_run(ws: Path, root: Path, *args, migrate=True) -> tuple:
    """(exit, stdout, stderr) of the tool under pm1_env(); --migrate-protection and
    --workspace-root are added unless migrate=False (the --verify and --rollback
    pass-throughs)."""
    extra = ["--migrate-protection", "--workspace-root", str(ws)] if migrate else []
    proc = subprocess.run([sys.executable, str(TOOL), "--root", str(root), *extra, *args],
                          capture_output=True, text=True, env=pm1_env(ws), cwd=str(ws),
                          timeout=300)
    return proc.returncode, proc.stdout, proc.stderr


def pm1_apply(ws: Path, root: Path, *args) -> tuple:
    """(preview exit, preview output, apply exit, apply output, run id); outputs are
    stdout + stderr."""
    rc, out, err = pm1_run(ws, root, *args)
    m = DIGEST.search(out)
    if not m:
        return rc, out + err, None, "", None
    arc, aout, aerr = pm1_run(ws, root, *args, "--apply", "--plan", m.group(1))
    rid = RUN_ID.search(aout)
    return rc, out + err, arc, aout + aerr, rid.group(1) if rid else None


def pm1_entries(root: Path, rel: str) -> list:
    """[(kind, value, confidence)] of a record's protection block, by this suite's own
    reading of the indented entry shape."""
    front = (root / rel).read_text(encoding="utf-8").split("\n---\n", 1)[0]
    out, on, cur = [], False, {}
    for line in front.split("\n"):
        if line.startswith("protection:"):
            on = True
            continue
        if on and line[:1] not in (" ", "-"):
            on = False
        m = re.match(r'^\s*-?\s*(kind|value|confidence): "?(.*?)"?$', line) if on else None
        if m:
            cur[m.group(1)] = m.group(2)
            if m.group(1) == "confidence":
                out.append((cur.get("kind"), cur.get("value"), cur.get("confidence")))
                cur = {}
    return out


def pm1_values(root: Path, rel: str) -> list:
    return [value for _k, value, _c in pm1_entries(root, rel)]


def pm1_report(out: str) -> str:
    """The mode's own report: what precedes the harness preview's first line."""
    return out.split(PM1_HEADER, 1)[0]


def pm1_map(base: Path, rows: dict, version=1, name="map.json") -> Path:
    path = base / name
    path.write_text(json.dumps({"map_version": version, "lines": rows}, indent=1), encoding="utf-8")
    return path


def pm1_row(oid: str, kind: str = "alias", confidence: str = "fuzzy") -> dict:
    return {"organization": oid, "kind": kind, "confidence": confidence}


def pm1_shas(root: Path) -> dict:
    return {rel: hashlib.sha256((root / rel).read_bytes()).hexdigest()
            for rel in (PM1_A_FILE, PM1_C_FILE)}


# The classes fixture: one line per D-7 class, numbered as it stands in the file.
PM1_CLASS_LIST = ["# a hand comment, not an entry",    # 1
                  PM1_A_NAME,                          # 2 owned
                  "Person B",                          # 3 roster (two heads, no key: neutral)
                  "abcd",                              # 4 filtered (the floor, by ASCII case)
                  "Padded Sample ",                    # 5 refused (padded)
                  "organization a",                    # 6 matched by name
                  "SECOND-DOMAIN.EXAMPLE",             # 7 matched by an entry
                  "Shared Alias",                      # 8 ambiguous
                  "sample-alias.example"]              # 9 unowned
PM1_CLASS_WANT = {2: "owned", 3: "roster", 4: "filtered", 5: "refused",
                  6: f"matched → organization {PM1_ORD[PM1_A]}",
                  7: f"matched → organization {PM1_ORD[PM1_C]}", 8: "ambiguous", 9: "unowned"}


def pm1_classes_ws(tmp: Path) -> tuple:
    records = pm1_two(a_entries=(("name", PM1_A_NAME, "high"), ("alias", "shared alias", "fuzzy")),
                      c_entries=(("domain", "second-domain.example", "fuzzy"),
                                 ("alias", "SHARED ALIAS", "high")))
    roster = pm1_roster(("person-b-001", [("preferred_name", "Person B"),
                                          ("name_spelling", "Abcd")]))
    return pm1_ws(tmp, records, PM1_CLASS_LIST, roster)


@arm
def pm1_preview_classes(tmp: Path) -> list:
    """Each D-7 class, first match winning, reported as `line <n>: <class>` by physical line
    number; a matched line names its receiving head by ordinal only, and the report names no
    organization id and no list value (W3-X1). Unowned and ambiguous lines give exit 1."""
    p = []
    ws, root = pm1_classes_ws(tmp)
    before = tree_hash(root)
    rc, out, err = pm1_run(ws, root)
    expect(p, rc == 1, f"a preview with unowned and ambiguous lines exits {rc}, not 1: {err[-300:]}")
    lines = out.splitlines()
    for n, want in PM1_CLASS_WANT.items():
        expect(p, f"line {n}: {want}" in lines, f"line {n} is not reported as {want!r}")
    expect(p, not any(x.startswith("line 1:") for x in lines), "the comment line is classed")
    report = pm1_report(out)
    expect(p, f"line 6: matched → organization {PM1_ORD[PM1_A]}" in report.splitlines(),
           f"control: the report does not name the matched line by ordinal: {report[-400:]}")
    named = [t for t in (PM1_A, PM1_C, *[v for v in PM1_CLASS_LIST[1:]]) if t in report]
    expect(p, not named, f"the report names {named}")
    expect(p, tree_hash(root) == before, "a preview changed the tree")
    return p


@arm
def pm1_apply_moves_bytes(tmp: Path) -> list:
    """--apply --plan moves each matched line's own bytes into its head's protection: a name
    match as kind name / high, an entry match with that entry's kind and confidence, after
    the head's own entries."""
    p = []
    ws, root = pm1_ws(tmp, pm1_two(), ["organization a", "SECOND-DOMAIN.EXAMPLE"])
    expect(p, "organization a" not in pm1_values(root, PM1_A_FILE)
           and "SECOND-DOMAIN.EXAMPLE" not in pm1_values(root, PM1_C_FILE),
           "control: a record holds a moved value before the apply")
    rc, out, arc, aout, rid = pm1_apply(ws, root)
    expect(p, rc == 0 and arc == 0 and rid, f"preview {rc}, apply {arc}: {out[-300:]} {aout[-300:]}")
    expect(p, pm1_entries(root, PM1_A_FILE) == [("name", PM1_A_NAME, "high"),
                                                 ("name", "organization a", "high")],
           f"{PM1_A_FILE}: {pm1_entries(root, PM1_A_FILE)}")
    expect(p, pm1_entries(root, PM1_C_FILE) == [("domain", "second-domain.example", "fuzzy"),
                                                 ("domain", "SECOND-DOMAIN.EXAMPLE", "fuzzy")],
           f"{PM1_C_FILE}: {pm1_entries(root, PM1_C_FILE)}")
    expect(p, any(e.get("producer") == PRODUCER for e in journal(root)),
           "the journal does not record the tool as the producer")
    return p


@arm
def pm1_verify_and_rollback(tmp: Path) -> list:
    """The run verifies through the --verify pass-through, and --rollback puts both records
    back byte for byte."""
    p = []
    ws, root = pm1_ws(tmp, pm1_two(), ["organization a", "SECOND-DOMAIN.EXAMPLE"])
    before = pm1_shas(root)
    rc, out, arc, aout, rid = pm1_apply(ws, root)
    expect(p, arc == 0 and rid and pm1_shas(root) != before,
           f"control: the apply changed nothing ({arc}): {aout[-300:]}")
    if not rid:
        return p
    vrc, vout, verr = pm1_run(ws, root, "--verify", rid, migrate=False)
    expect(p, vrc == 0 and "planned 2 = touched 2" in vout, f"--verify {vrc}: {vout[-300:]} {verr[-200:]}")
    brc, bout, berr = pm1_run(ws, root, "--rollback", rid, migrate=False)
    m = DIGEST.search(bout)
    expect(p, brc == 0 and m, f"--rollback preview {brc}: {bout[-300:]}")
    if m:
        rrc, rout, rerr = pm1_run(ws, root, "--rollback", rid, "--apply", "--plan", m.group(1),
                                  migrate=False)
        expect(p, rrc == 0, f"--rollback --apply {rrc}: {rout[-300:]} {rerr[-200:]}")
    expect(p, pm1_shas(root) == before, "the rollback does not restore both records' bytes")
    return p


@arm
def pm1_list_untouched(tmp: Path) -> list:
    """The mode never writes the flat list: its bytes are the same after the preview and the
    apply, and no backup or other file appears beside it."""
    p = []
    ws, root = pm1_ws(tmp, pm1_two(), ["organization a", "sample-alias.example"])
    lst = ws / "pmo-instance" / PM1_LIST
    data, names = lst.read_bytes(), sorted(x.name for x in lst.parent.iterdir())
    records = pm1_shas(root)
    rc, out, arc, aout, rid = pm1_apply(ws, root)
    expect(p, rid and pm1_shas(root) != records, f"control: nothing was applied ({arc}): {aout[-300:]}")
    expect(p, lst.read_bytes() == data, "the flat list's bytes changed")
    expect(p, sorted(x.name for x in lst.parent.iterdir()) == names,
           f"a file appeared beside the list: {sorted(x.name for x in lst.parent.iterdir())}")
    return p


@arm
def pm1_unowned_kept_named(tmp: Path) -> list:
    """An unowned line is reported by its line number, stays in the list and in no record,
    and keeps the exit at 1 at preview and after a verified apply."""
    p = []
    ws, root = pm1_ws(tmp, pm1_two(), ["sample-alias.example", "organization a"])
    rc, out, arc, aout, rid = pm1_apply(ws, root)
    expect(p, rc == 1 and arc == 1 and rid, f"preview {rc}, apply {arc}: {aout[-300:]}")
    expect(p, "line 1: unowned" in out.splitlines()
           and any(x.startswith("left in the neutral block") and x.endswith(": line 1")
                   for x in out.splitlines()),
           f"the unowned line is not named by its number: {pm1_report(out)[-400:]}")
    expect(p, "1 line(s) stay in the neutral block" in aout, f"the apply does not report it: {aout[-300:]}")
    expect(p, "sample-alias.example" not in pm1_values(root, PM1_A_FILE) + pm1_values(root, PM1_C_FILE),
           "the unowned value was moved")
    expect(p, "sample-alias.example\n" in (ws / "pmo-instance" / PM1_LIST).read_text(encoding="utf-8"),
           "the unowned line left the list")
    expect(p, "organization a" in pm1_values(root, PM1_A_FILE),
           "control: the matched line in the same run did not move")
    return p


@arm
def pm1_map_assigns(tmp: Path) -> list:
    """A --map row moves an unowned and an ambiguous line as mapped, with the row's kind and
    confidence, and reports each as `mapped → organization <k>`."""
    p = []
    records = pm1_two(a_entries=(("name", PM1_A_NAME, "high"), ("alias", "shared alias", "fuzzy")),
                      c_entries=(("domain", "second-domain.example", "fuzzy"),
                                 ("alias", "SHARED ALIAS", "high")))
    ws, root = pm1_ws(tmp, records, ["sample-alias.example", "Shared Alias"])
    rc, out, _e = pm1_run(ws, root)
    expect(p, rc == 1 and "line 1: unowned" in out and "line 2: ambiguous" in out,
           f"control: without the map the lines are not unowned and ambiguous: {out[-300:]}")
    mp = pm1_map(tmp, {"1": pm1_row(PM1_C, "alias", "high"), "2": pm1_row(PM1_A, "alias", "fuzzy")})
    rc, out, arc, aout, rid = pm1_apply(ws, root, "--map", str(mp))
    expect(p, rc == 0 and arc == 0 and rid, f"preview {rc}, apply {arc}: {out[-300:]} {aout[-300:]}")
    expect(p, f"line 1: mapped → organization {PM1_ORD[PM1_C]}" in out.splitlines()
           and f"line 2: mapped → organization {PM1_ORD[PM1_A]}" in out.splitlines(),
           f"the mapped lines are not reported by ordinal: {pm1_report(out)[-400:]}")
    expect(p, ("alias", "sample-alias.example", "high") in pm1_entries(root, PM1_C_FILE)
           and ("alias", "Shared Alias", "fuzzy") in pm1_entries(root, PM1_A_FILE),
           f"the mapped entries: {pm1_entries(root, PM1_A_FILE)} {pm1_entries(root, PM1_C_FILE)}")
    return p


@arm
def pm1_map_refusals(tmp: Path) -> list:
    """A map row for a line classed other than matched, ambiguous or unowned, for a line
    with no entry, with a kind, confidence or organization out of range, or a map of another
    version, is refused (exit 2) naming its map line, and nothing is written. A row naming
    `unknown-organization` is refused without the output naming it (W3-X1)."""
    p = []
    ws, root = pm1_ws(tmp, pm1_two(), ["# a comment", PM1_A_NAME, "sample-alias.example"])
    before = tree_hash(root)
    cases = (({"2": pm1_row(PM1_A)}, "line 2: a line classed owned cannot be mapped"),
             ({"1": pm1_row(PM1_A)}, "line 1: that line holds no entry"),
             ({"9": pm1_row(PM1_A)}, "line 9: that line holds no entry"),
             ({"3": pm1_row(PM1_A, "nickname")}, "line 3: its kind is not one of"),
             ({"3": pm1_row(PM1_A, "alias", "certain")}, "line 3: its confidence is not one of"),
             ({"3": {"organization": PM1_A}}, "line 3: it must carry exactly"),
             ({"x3": pm1_row(PM1_A)}, "is not a line number"))
    for i, (rows, want) in enumerate(cases):
        rc, out, err = pm1_run(ws, root, "--map", str(pm1_map(tmp, rows, name=f"m{i}.json")))
        expect(p, rc == 2 and want in err, f"{rows}: exit {rc}, wanted {want!r}: {err[-300:]}")
    rc, out, err = pm1_run(ws, root, "--map", str(pm1_map(tmp, {"3": pm1_row(PM1_A)}, version=2,
                                                          name="v2.json")))
    expect(p, rc == 2 and "map_version must be 1" in err, f"map_version 2: exit {rc}: {err[-300:]}")
    unknown = pm1_map(tmp, {"3": pm1_row("unknown-organization")}, name="unknown.json")
    rc, out, err = pm1_run(ws, root, "--map", str(unknown))
    expect(p, rc == 2 and "--map row for line 3: its organization names no Organization record" in err,
           f"an unknown organization: exit {rc}: {err[-300:]}")
    expect(p, "unknown-organization" not in out + err, "the refusal names the unknown organization")
    expect(p, "unknown-organization" in unknown.read_text(encoding="utf-8"),
           "control: the map file does not carry the unknown organization")
    expect(p, tree_hash(root) == before, "a refused map changed the tree")
    rc, out, err = pm1_run(ws, root, "--map", str(pm1_map(tmp, {"3": pm1_row(PM1_A)}, name="ok.json")))
    expect(p, rc == 0, f"control: a valid map is refused: exit {rc}: {err[-300:]}")
    return p


@arm
def pm1_map_in_repo_refused(tmp: Path) -> list:
    """A --map inside the platform repository is refused before it is read; the same rows
    at a temp path are accepted."""
    p = []
    ws, root = pm1_ws(tmp, pm1_two(), ["sample-alias.example"])
    before = tree_hash(root)
    rc, out, err = pm1_run(ws, root, "--map", str(Path(__file__).resolve()))
    expect(p, rc == 2 and "--map is inside the platform repository" in err,
           f"a map in the checkout: exit {rc}: {err[-300:]}")
    expect(p, tree_hash(root) == before, "a refused map changed the tree")
    rc, out, err = pm1_run(ws, root, "--map", str(pm1_map(tmp, {"1": pm1_row(PM1_C)})))
    expect(p, rc == 0, f"control: a temp map is refused: exit {rc}: {err[-300:]}")
    return p


@arm
def pm1_missing_head_finding(tmp: Path) -> list:
    """A client head with no protection entry after the plan is reported by ordinal and
    keeps the exit at 1; a map row that gives it an entry clears the finding."""
    p = []
    ws, root = pm1_ws(tmp, pm1_two(c_entries=()), ["sample-alias.example"])
    k = PM1_ORD[PM1_C]
    rc, out, err = pm1_run(ws, root)
    want = f"organization {k}: an employer or client with no protection entry after this plan"
    expect(p, rc == 1 and any(x.startswith(want) for x in out.splitlines()),
           f"the empty client head is not reported (exit {rc}): {pm1_report(out)[-400:]}")
    rc, out, arc, aout, rid = pm1_apply(ws, root, "--map", str(pm1_map(tmp, {"1": pm1_row(PM1_C)})))
    expect(p, rc == 0 and arc == 0 and not any(x.startswith(want) for x in out.splitlines()),
           f"control: a mapped entry does not clear the finding ({rc}, {arc}): {out[-300:]}")
    expect(p, pm1_values(root, PM1_C_FILE) == ["sample-alias.example"],
           f"{PM1_C_FILE}: {pm1_entries(root, PM1_C_FILE)}")
    return p


@arm
def pm1_digest_pins_list(tmp: Path) -> list:
    """A list edit that changes a moved value between the preview and the apply makes
    --apply --plan <old digest> refused (exit 3); a fresh preview's digest applies."""
    p = []
    ws, root = pm1_ws(tmp, pm1_two(), ["organization a"])
    before = tree_hash(root)
    rc, out, _e = pm1_run(ws, root)
    m = DIGEST.search(out)
    expect(p, rc == 0 and m, f"preview {rc}: {out[-300:]}")
    if not m:
        return p
    (ws / "pmo-instance" / PM1_LIST).write_text("ORGANIZATION A\n", encoding="utf-8")
    arc, aout, aerr = pm1_run(ws, root, "--apply", "--plan", m.group(1))
    expect(p, arc == 3 and "digest does not match" in aout + aerr, f"a stale digest: exit {arc}: {aout[-300:]}")
    expect(p, tree_hash(root) == before, "a stale digest wrote")
    rc, out, arc, aout, rid = pm1_apply(ws, root)
    expect(p, arc == 0 and "ORGANIZATION A" in pm1_values(root, PM1_A_FILE),
           f"control: a fresh digest does not apply ({arc}): {aout[-300:]}")
    return p


@arm
def pm1_filtered_rows_listed(tmp: Path) -> list:
    """A line byte-equal to a four-character roster value and one byte-equal to a value of
    the operator Person are classed filtered, listed for deletion by line number, moved
    nowhere, and kept in the neutral block by the generator that runs after the migration."""
    p = []
    roster = pm1_roster((PM1_OPERATOR, [("preferred_name", "Person A")]),
                        ("person-b-001", [("preferred_name", "Person B"), ("name_spelling", "Abcd")]))
    ws, root = pm1_ws(tmp, pm1_two(), ["Abcd", "Person A", "organization a"], roster)
    rc, out, arc, aout, rid = pm1_apply(ws, root)
    expect(p, rc == 0 and arc == 0 and rid, f"preview {rc}, apply {arc}: {out[-300:]} {aout[-300:]}")
    lines = out.splitlines()
    expect(p, "line 1: filtered" in lines and "line 2: filtered" in lines,
           f"the two lines are not filtered: {pm1_report(out)[-400:]}")
    expect(p, any(x.startswith("delete by hand") and x.endswith(": line 1, line 2") for x in lines),
           f"the filtered lines are not listed for deletion: {pm1_report(out)[-400:]}")
    moved = pm1_values(root, PM1_A_FILE) + pm1_values(root, PM1_C_FILE)
    expect(p, "Abcd" not in moved and "Person A" not in moved and "organization a" in moved,
           f"moved: {moved}")
    proc = subprocess.run([sys.executable, str(GENERATOR), "--apply", "--workspace-root", str(ws)],
                          capture_output=True, text=True, env=pm1_env(ws), cwd=str(ws), timeout=300)
    text = (ws / "pmo-instance" / PM1_LIST).read_text(encoding="utf-8")
    neutral = text.split("# protection: organization=neutral confidence=high\n", 1)
    expect(p, proc.returncode == 0 and len(neutral) == 2
           and {"Abcd", "Person A"} <= set(neutral[1].split("\n")),
           f"the generator does not keep both in neutral ({proc.returncode}): {proc.stderr[-200:]}")
    return p


PM1_EIGHT = (PM1_A, PM1_C, PM1_A_NAME, PM1_C_NAME, "sample-alias.example",
             "first-domain.example", "second-domain.example", "_config/")
_PM1_PER_HEAD = re.compile(r"^  organization [12]  set protection: [1-9][0-9]* line\(s\) withheld",
                           re.MULTILINE)


@arm
def pm1_preview_redacted(tmp: Path) -> list:
    """The migration's output is redacted in every mode (W3-DR4, D-CR-X1): the preview, the
    apply, and --verify and --rollback for its run name no organization id, value or record
    path, and print each head as `organization <k>`. An OS refusal of the map or the flat list
    prints the fixed stopped line, exit 2, and names nothing either."""
    p = []
    records = pm1_two(a_entries=(("domain", "first-domain.example", "fuzzy"),))
    ws, root = pm1_ws(tmp, records, [PM1_A_NAME, "sample-alias.example"])
    mp = pm1_map(tmp, {"2": pm1_row(PM1_C)})

    def clean(name: str, text: str) -> None:
        named = [t for t in PM1_EIGHT if t in text]
        expect(p, not named and "Traceback" not in text, f"{name} names {named}: {text[-300:]}")

    before = pm1_shas(root)
    expect(p, PM1_A_NAME not in pm1_values(root, PM1_A_FILE)
           and "sample-alias.example" not in pm1_values(root, PM1_C_FILE),
           "control: a block holds a moved value before the apply")
    rc, out, err = pm1_run(ws, root, "--map", str(mp))
    clean("the preview", out + err)
    expect(p, rc == 0 and len(set(_PM1_PER_HEAD.findall(out))) == 2
           and re.search(r"^plan digest: [0-9a-f]{64}$", out, re.MULTILINE),
           f"the preview lacks its per-head or digest line (exit {rc}): {out[-400:]}")
    m = DIGEST.search(out)
    if not m:
        return p
    arc, aout, aerr = pm1_run(ws, root, "--map", str(mp), "--apply", "--plan", m.group(1))
    clean("--apply --plan", aout + aerr)
    rid = RUN_ID.search(aout)
    expect(p, arc == 0 and rid, f"--apply --plan exits {arc}: {aout[-300:]}")
    expect(p, PM1_A_NAME in pm1_values(root, PM1_A_FILE)
           and "sample-alias.example" in pm1_values(root, PM1_C_FILE),
           "control: after the apply the blocks do not hold the moved values")
    if not rid:
        return p
    rb = None
    for name, args in (("--verify", ("--verify", rid.group(1))),
                       ("--rollback", ("--rollback", rid.group(1)))):
        xrc, xout, xerr = pm1_run(ws, root, *args, migrate=False)
        clean(name, xout + xerr)
        expect(p, xrc == 0, f"{name} exits {xrc}: {xout[-300:]}")
        if name == "--rollback":
            for k in (1, 2):
                expect(p, f"  organization {k}  restore from its copy" in xout.splitlines(),
                       f"the rollback preview lacks organization {k}: {xout[-400:]}")
            rb = DIGEST.search(xout)
    if rb:
        xrc, xout, xerr = pm1_run(ws, root, "--rollback", rid.group(1), "--apply", "--plan",
                                  rb.group(1), migrate=False)
        clean("--rollback --apply --plan", xout + xerr)
        expect(p, xrc == 0, f"--rollback --apply exits {xrc}: {xout[-300:]}")
    expect(p, pm1_shas(root) == before, "control: after the rollback the blocks are not as before")
    # The hub's pair: an unreadable map, and separately an unreadable flat list.
    for what, path in (("the map", mp), ("the flat list", ws / "pmo-instance" / PM1_LIST)):
        mode = stat.S_IMODE(path.stat().st_mode)
        os.chmod(path, 0)
        try:
            bites = unreadable(path)
            src, sout, serr = pm1_run(ws, root, "--map", str(mp))
        finally:
            os.chmod(path, mode)
        expect(p, bites, f"the mode-000 plant on {what} does not bite here (root?)")
        expect(p, src == 2 and f"{PM1_STOPPED}Permission denied reading {what}" in serr.splitlines(),
               f"an unreadable {what}: exit {src}: {serr[-300:]}")
        clean(f"an unreadable {what}", sout + serr)
        crc, cout, cerr = pm1_run(ws, root, "--map", str(mp))
        expect(p, crc == 0, f"control: with {what} readable the preview exits {crc}: {cerr[-300:]}")
    return p


def main() -> int:
    failed = 0
    for fn in ARMS:
        with tempfile.TemporaryDirectory(prefix="test-add-organization-") as tmp:
            try:
                problems = fn(Path(tmp))
            except Exception as exc:   # a crash in an arm is that arm's failure
                problems = [f"raised {type(exc).__name__}: {exc}"]
        if problems:
            failed += 1
            print(f"FAIL {fn.__name__}: " + " | ".join(problems))
        else:
            print(f"PASS {fn.__name__}")
    print(f"test_add_organization: {len(ARMS) - failed}/{len(ARMS)} arms pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
