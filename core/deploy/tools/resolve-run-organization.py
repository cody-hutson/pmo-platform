#!/usr/bin/env python3
"""resolve-run-organization.py — which organization a run serves.

The per-run organization resolver. Every surface other than the composer that reads
shared records (a skill, a scheduled task, an operator-local tool) asks it which
organization its run serves, and never derives the answer itself. The rule it applies
is core/standards/portfolio-writeback-contract.md § 8.6 "The per-run rule for surfaces
other than the composer". The order of the rungs is the one ADR-245 Decision item 7
sets: the named organization, else the anchor project's, else the only active one.

INPUT. --root <projects-root> (no default), and --org <organization_id>,
--project <path>, both, or neither. A relative --project joins --root, so the answer
does not depend on the working directory.

ORDER. The first step that applies decides:
  1. a configuration error (contract § 8.1 among two or more candidates; with two or
     more organizations, a malformed Portfolio record, § 7.1) or the one stop (§ 8.4):
     exit 2. Of a closed or an archived organization a malformed record is counted and not
     named, and a damaged rollup is a notice with a count (§ 8.5);
  2. zero or one organization: rung `inert`. No owner key and no anchor is read. Only
     --org is judged: an id an Organization record carries is inert, any other id
     exits 13;
  3. path validation: --project names an existing path inside a project under --root,
     else exit 3;
  4. the rungs: named, then anchor, then only active;
  5. both flags given: the named rung is judged, then the anchor rung, and a stop in
     either decides; when both name an organization, equal chain heads exit 0 (rung
     `named`) and different ones exit 33 `mismatch`, both heads in `reason`.

THE ANSWER. One tab-separated line of ten fields: class, reason, organization_id,
lifecycle_state, rung, organization_count, active_organizations, chain, portfolios,
unowned. `-` marks a field that is empty or does not apply; no field is ever empty.
`chain` and `portfolios` are filled only for an organization served (exit 0 at a rung
other than `inert`); `unowned` is filled on every answer at two or more organizations,
as `portfolio_id:disposition` items. --json prints one object with those ten keys plus
`notices` and `exit_code`; there an empty list is [] and a field that does not apply
is null.

EXIT. 0 resolved · 10 neutral · 11 unassigned · 12-15 unreadable (polluted ·
unresolved · conflicting · neutral) · 30 choose · 31 inactive · 32 no-active ·
33 mismatch · 2 usage, configuration or the one stop · 3 path-unresolvable. Any other
code is an error, never a class.

Reads only through compose-portfolio.py's binding API, loaded by path; read-only;
stdlib only; Python 3.9 floor.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import tempfile
from collections import namedtuple
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
COMPOSER_FILE = "compose-portfolio.py"
COMPOSER_MODULE = "_resolve_run_organization_compose_portfolio"
REQUIRED_API = ("discover_organization_records", "organization_heads", "discover_portfolio_records",
                "portfolio_owner_keys", "owner_key_disposition", "project_organization",
                "effective_portfolio", "discover_shared_records", "organization_stop",
                "PortfolioScopeError")
EXIT_RESOLVED, EXIT_USAGE, EXIT_PATH, EXIT_NEUTRAL, EXIT_UNASSIGNED = 0, 2, 3, 10, 11
EXIT_UNREADABLE = {"polluted": 12, "unresolved": 13, "conflicting": 14, "neutral": 15}
EXIT_CHOOSE, EXIT_INACTIVE, EXIT_NO_ACTIVE, EXIT_MISMATCH = 30, 31, 32, 33
FIELDS = ("class", "reason", "organization_id", "lifecycle_state", "rung",
          "organization_count", "active_organizations", "chain", "portfolios", "unowned")
RunAnswer = namedtuple("RunAnswer", "cls reason organization_id lifecycle_state rung "
                       "organization_count active_organizations chain portfolios unowned "
                       "notices exit_code")


class Refusal(Exception):
    """Exit 2 (usage, configuration, the § 8.4 stop) or 3 (path); message to stderr."""

    def __init__(self, message, code=EXIT_USAGE):
        super().__init__(message)
        self.code = code


_LOADED = {}


def missing_api(module) -> list:
    return [n for n in REQUIRED_API if not hasattr(module, n)]


def composer():
    """compose-portfolio.py, loaded by path; refused (exit 2) when a binding name is gone."""
    if COMPOSER_MODULE not in _LOADED:
        spec = importlib.util.spec_from_file_location(COMPOSER_MODULE, TOOLS_DIR / COMPOSER_FILE)
        if spec is None or spec.loader is None:
            raise Refusal(f"cannot load {COMPOSER_FILE}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[COMPOSER_MODULE] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(COMPOSER_MODULE, None)
            raise
        gone = missing_api(module)
        if gone:
            sys.modules.pop(COMPOSER_MODULE, None)
            raise Refusal(f"{COMPOSER_FILE} lacks the binding name(s): {', '.join(gone)}")
        _LOADED[COMPOSER_MODULE] = module
    return _LOADED[COMPOSER_MODULE]


def portfolio_ownership(cp, records, pkeys, orgs, heads) -> tuple:
    """`(owned, unowned)` over the ACTIVE Portfolio records. `owned` maps an organization's
    chain head to the sorted ids of the active portfolios whose owner key resolves to it
    (disposition `ok`); `unowned` lists `(portfolio_id, disposition)` for every other
    active portfolio: a key that is absent (`unkeyed`) or unreadable (`polluted`,
    `neutral`, `unresolved`, `conflicting`). With the organizations' lifecycle states this
    partitions the active set: an active organization's portfolios, `unowned`, or a closed
    or archived organization's portfolios, which no list reports (contract § 8.3)."""
    owned, unowned = {}, []
    for pid in sorted({pid for _, pid, st in records if st == "active"}):
        raw, conflicting = pkeys.get(pid, (None, False))
        disp, owner = (("conflicting", None) if conflicting
                       else cp.owner_key_disposition(raw, orgs, heads))
        if disp == "ok":
            owned.setdefault(owner, []).append(pid)
        else:
            unowned.append((pid, disp))
    return owned, unowned


def resolve_run(root, *, organization=None, project=None) -> RunAnswer:
    """Contract § 8.6. Raises Refusal for exit 2 and 3; every other outcome is an answer."""
    if root is None or not str(root).strip():
        raise Refusal("--root is required (no default)")
    if organization is not None and not organization.strip():
        raise Refusal("--org needs a value; to name no organization, omit --org")
    cp = composer()
    root = Path(root)
    if not root.is_dir():
        raise Refusal(f"--root {root} is not a directory", EXIT_PATH)
    root = root.resolve()
    named = organization.strip() if organization is not None else None
    notices = []
    try:                                               # step 1: § 8.1 configuration errors
        orgs = cp.discover_organization_records(root, notices=notices)
        heads = cp.organization_heads(orgs)
    except cp.PortfolioScopeError as exc:
        raise Refusal(str(exc))
    distinct = sorted(set(heads.values()))
    count = len(distinct)
    active = [o for o in distinct if orgs[o][1] == "active"]
    tier = {"owned": {}, "unowned": None}

    def answer(cls, code, reason=None, org=None, rung=None):
        served = code == EXIT_RESOLVED and rung not in (None, "inert")
        return RunAnswer(cls, reason, org, orgs[org][1] if org else None, rung, count, active,
                         sorted(o for o in heads if heads[o] == org) if served else None,
                         list(tier["owned"].get(org, [])) if served else None,
                         tier["unowned"], notices, code)

    if count <= 1:                                     # step 2: § 8.2, inert
        if named is not None and named not in orgs:
            return answer("unreadable", EXIT_UNREADABLE["unresolved"], "unresolved", rung="named")
        if count == 0:
            return answer("neutral", EXIT_NEUTRAL, rung="inert")
        return answer("resolved", EXIT_RESOLVED, org=distinct[0], rung="inert")

    try:                                               # step 1 at two or more: § 7.1, § 8.4
        records = cp.discover_portfolio_records(root)
    except cp.PortfolioScopeError as exc:
        raise Refusal(str(exc))
    pkeys = cp.portfolio_owner_keys(root, records)
    aside = []
    shared, drift = cp.discover_shared_records(root, aside=aside)
    if drift:
        notices.append(f"rollup contract drift (the composer halts on it): {drift}")
    if aside:                                          # § 8.5: counted, and no run composes it
        notices.append(f"{len(aside)} damaged rollup(s) of a closed or archived organization, set aside "
                       f"(no run composes them)")
    stop = cp.organization_stop(count, records, shared, pkeys)
    if stop:
        raise Refusal(stop)
    tier["owned"], tier["unowned"] = portfolio_ownership(cp, records, pkeys, orgs, heads)

    anchor = None
    if project is not None:                            # step 3: path validation
        given = Path(project)
        anchor = (given if given.is_absolute() else root / given).resolve()
        if not anchor.exists():
            raise Refusal(f"--project {project} does not exist", EXIT_PATH)
        if cp.project_organization(anchor, root, pkeys, orgs, heads)[2] is None:
            raise Refusal(f"--project {project} is in no project under --root", EXIT_PATH)

    def judge(disp, org, rung):
        if disp == "unkeyed":
            return answer("unassigned", EXIT_UNASSIGNED, "unkeyed", rung=rung)
        if disp != "ok":
            return answer("unreadable", EXIT_UNREADABLE[disp], disp, rung=rung)
        if orgs[org][1] != "active":
            return answer("inactive", EXIT_INACTIVE, orgs[org][1], org=org, rung=rung)
        return answer("resolved", EXIT_RESOLVED, org=org, rung=rung)

    def anchor_rung():
        pid, polluted = cp.effective_portfolio(anchor, root, records)
        if polluted:
            notices.append("the anchor project's portfolio_id is polluted (contract § 7.1), "
                           "so its portfolio and organization cannot be read")
            return answer("unreadable", EXIT_UNREADABLE["polluted"], "polluted", rung="anchor")
        disp, org, _prj = cp.project_organization(anchor, root, pkeys, orgs, heads,
                                                  portfolio_id=pid)
        return judge(disp, org, "anchor")

    if named is not None:                              # steps 4 and 5
        first = judge(*cp.owner_key_disposition(named, orgs, heads), "named")
        if anchor is None or first.exit_code != EXIT_RESOLVED:
            return first
        second = anchor_rung()
        if second.exit_code != EXIT_RESOLVED:
            return second
        if first.organization_id == second.organization_id:
            return first
        return answer("mismatch", EXIT_MISMATCH,
                      f"named={first.organization_id};anchor={second.organization_id}")
    if anchor is not None:
        return anchor_rung()
    if len(active) == 1:
        return answer("resolved", EXIT_RESOLVED, org=active[0], rung="only-active")
    if active:
        return answer("choose", EXIT_CHOOSE)
    return answer("no-active", EXIT_NO_ACTIVE)


def _cell(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value) or "-"
    text = str(value)
    return text if text else "-"


def render_tsv(a) -> str:
    unowned = None if a.unowned is None else [f"{p}:{d}" for p, d in a.unowned]
    return "\t".join(_cell(v) for v in (a.cls, a.reason, a.organization_id, a.lifecycle_state,
                                        a.rung, a.organization_count, a.active_organizations,
                                        a.chain, a.portfolios, unowned))


def render_json(a) -> str:
    return json.dumps({
        "class": a.cls, "reason": a.reason, "organization_id": a.organization_id,
        "lifecycle_state": a.lifecycle_state, "rung": a.rung,
        "organization_count": a.organization_count,
        "active_organizations": list(a.active_organizations),
        "chain": a.chain, "portfolios": a.portfolios,
        "unowned": (None if a.unowned is None
                    else [{"portfolio_id": p, "disposition": d} for p, d in a.unowned]),
        "notices": list(a.notices), "exit_code": a.exit_code}, sort_keys=True)


# --------------------------------------------------------------------------- #
# Self-test: function arms on temp copies of the composer fixtures. The committed
# fixtures are never written; every variant is edited in its copy.
# --------------------------------------------------------------------------- #

TWO_ORG, SINGLE = "portfolio-composer-two-organization", "portfolio-composer-single-portfolio"
P_A, P_B = "_config/port-a/portfolio-record.md", "_config/port-b/portfolio-record.md"
O_A, O_B = "_config/org-a.md", "_config/org-b.md"
R_B = "proj-b/04-PMO-Operations/proj-b_Rollup.md"
DUPLICATE_B = ("---\nid: port-b-old\nentity_type: Portfolio\nlifecycle_state: active\n"
               "portfolio_id: port-b\nowner_org_id: org-a\n---\n# Portfolio record (fixture)\n")


def _set_line(path: Path, key: str, value) -> None:
    """Set (or, with value None, delete) one top-level frontmatter line in a temp copy."""
    text = path.read_text(encoding="utf-8")
    end = text.index("\n---\n", 3)
    out, done = [], False
    for line in text[4:end].split("\n"):
        if line.startswith(key + ":"):
            if value is not None and not done:
                out.append(f"{key}: {value}")
                done = True
            continue
        out.append(line)
    if value is not None and not done:
        out.append(f"{key}: {value}")
    path.write_text("---\n" + "\n".join(out) + text[end:], encoding="utf-8")


def run_self_test() -> int:
    fixtures = TOOLS_DIR / "tests" / "fixtures"
    base = Path(tempfile.mkdtemp(prefix="resolve-run-organization-"))
    passed, failed = [], []
    made = [0]

    def tree(src=TWO_ORG, edits=(), drop=(), plant=None) -> Path:
        made[0] += 1
        root = base / f"t{made[0]}"
        shutil.copytree(fixtures / src, root)
        for rel in drop:
            (root / rel).unlink()
        for rel, key, value in edits:
            _set_line(root / rel, key, value)
        for rel, text in (plant or {}).items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        return root

    def run(root, **kw):
        try:
            return resolve_run(root, **kw)
        except Refusal as exc:
            return exc

    def code(root, **kw):
        out = run(root, **kw)
        return out.code if isinstance(out, Refusal) else out.exit_code

    def arm(name, check):
        try:
            ok = bool(check())
        except Exception as exc:              # a crash is that arm's failure
            ok, name = False, f"{name} ({type(exc).__name__}: {exc})"
        (passed if ok else failed).append(name)

    unkeyed = ((P_A, "owner_org_id", None), (P_B, "owner_org_id", None))
    one_org = dict(drop=(O_B,), edits=unkeyed)

    def inert_zero():
        a = run(tree(SINGLE))
        return (a.cls, a.exit_code, a.rung) == ("neutral", 10, "inert") \
            and code(tree(SINGLE), project="proj-alpha") == 10 and code(tree()) != 10

    def inert_one():
        a = run(tree(**one_org), project="proj-a")
        return (a.exit_code, a.organization_id, a.rung, a.chain) == (0, "org-a", "inert", None)

    def inert_named():
        return (code(tree(SINGLE), organization="org-x") == 13
                and code(tree(**one_org), organization="org-a") == 0
                and code(tree(**one_org), organization="org-b") == 13)

    def named():
        a = run(tree(), organization="org-b")
        return (a.exit_code, a.organization_id, a.rung) == (0, "org-b", "named")

    def anchor():
        a, b = run(tree(), project="proj-b"), run(tree(), project="proj-a")
        return ((a.exit_code, a.organization_id, a.rung) == (0, "org-b", "anchor")
                and b.organization_id == "org-a")

    def only_active():
        a = run(tree(edits=((O_B, "lifecycle_state", "closed"),)))
        return (a.exit_code, a.organization_id, a.rung) == (0, "org-a", "only-active")

    def choose():
        a = run(tree())
        return ((a.cls, a.exit_code, a.organization_id) == ("choose", 30, None)
                and a.active_organizations == ["org-a", "org-b"])

    def no_active():
        t = tree(edits=((O_A, "lifecycle_state", "closed"), (O_B, "lifecycle_state", "closed")))
        return run(t).exit_code == 32

    def inactive():
        a = run(tree(edits=((O_A, "lifecycle_state", "closed"),)), organization="org-a")
        b = run(tree(edits=((O_A, "lifecycle_state", "archived"),)), organization="org-a")
        return (a.exit_code, a.reason, b.reason) == (31, "closed", "archived")

    def unassigned():
        a = run(tree(edits=((P_B, "owner_org_id", None),)), project="proj-b")
        return (a.cls, a.exit_code, a.reason) == ("unassigned", 11, "unkeyed")

    def unreadable():
        got = [code(tree(edits=((P_B, "owner_org_id", v),)), project="proj-b")
               for v in ("org-b # note", "org-ghost", "neutral")]
        got.append(code(tree(plant={"_config/port-b-old/portfolio-record.md": DUPLICATE_B}),
                        project="proj-b"))
        return got == [12, 13, 15, 14]

    def stop():
        out = run(tree(edits=unkeyed))
        return (isinstance(out, Refusal) and out.code == 2
                and "add-organization tool" in str(out) and code(tree()) == 30)

    def ended_damage():
        said = {}
        for state in ("active", "closed"):
            edits = ((O_B, "lifecycle_state", state),)
            rollup = run(tree(edits=(*edits, (R_B, "entity_type", "Project Rollup (composed) # x"))))
            record = run(tree(edits=(*edits, (P_B, "lifecycle_state", "zz"))))
            said[state] = [" ".join(rollup.notices), str(record)]
            if not isinstance(record, Refusal) or record.code != 2:
                return False
        return (all("proj-b" in t or "port-b" in t for t in said["active"])
                and not any("proj-b" in t or "port-b" in t for t in said["closed"])
                and said["closed"][0].startswith("1 damaged rollup(s) of a closed or archived organization")
                and "organization org-b [closed]: 1 damaged Portfolio record(s)" in said["closed"][1])

    def mismatch():
        a = run(tree(), organization="org-a", project="proj-b")
        return (a.cls, a.exit_code, a.reason) == ("mismatch", 33, "named=org-a;anchor=org-b") \
            and code(tree(), organization="org-b", project="proj-b") == 0 \
            and code(tree(**one_org), organization="org-a", project="proj-b") == 0

    def effective():
        t = tree(edits=((P_B, "lifecycle_state", "archived"), ("proj-a/PROJECT.md", "portfolio_id", None)))
        a = run(t, project="proj-a")
        return (a.exit_code, a.organization_id) == (0, "org-a")

    def columns():
        a = run(tree(), organization="org-a")
        b = run(tree(edits=((P_B, "owner_org_id", None),)))
        return ((a.chain, a.portfolios, a.unowned) == (["org-a"], ["port-a"], [])
                and b.unowned == [("port-b", "unkeyed")] and b.portfolios is None)

    def relative():
        t = tree()
        return run(t, project="proj-b") == run(t, project=str(t / "proj-b"))

    def render():
        a = run(tree())
        cells = render_tsv(a).split("\t")
        obj = json.loads(render_json(a))
        return (len(cells) == len(FIELDS) and all(cells) and cells[9] == "-"
                and set(obj) == set(FIELDS) | {"notices", "exit_code"} and obj["unowned"] == [])

    try:
        for name, check in (("inert-zero", inert_zero), ("inert-one", inert_one),
                            ("inert-named", inert_named), ("named", named), ("anchor", anchor),
                            ("only-active", only_active), ("choose", choose),
                            ("no-active", no_active), ("inactive", inactive),
                            ("unassigned", unassigned), ("unreadable x4", unreadable),
                            ("stop", stop), ("ended-damage", ended_damage), ("mismatch", mismatch),
                            ("effective-portfolio", effective), ("columns", columns),
                            ("relative-project", relative),
                            ("api-guard", lambda: missing_api(object()) == list(REQUIRED_API)),
                            ("render", render)):
            arm(name, check)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    if failed:
        print("resolve-run-organization self-test FAILED: " + " / ".join(failed))
        return 1
    print("resolve-run-organization self-test OK: " + " / ".join(passed))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="resolve-run-organization.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", metavar="PATH", help="the projects folder (no default)")
    ap.add_argument("--org", metavar="ID", help="the organization the request names")
    ap.add_argument("--project", metavar="PATH", help="the project the run is anchored on")
    ap.add_argument("--json", action="store_true", help="print the answer as one JSON object")
    ap.add_argument("--self-test", action="store_true", help="run the function arms and exit")
    args = ap.parse_args(argv)
    if args.self_test:
        return run_self_test()
    try:
        a = resolve_run(args.root, organization=args.org, project=args.project)
    except Refusal as exc:
        print(f"resolve-run-organization: {exc}", file=sys.stderr)
        return exc.code
    for notice in a.notices:
        print(f"resolve-run-organization: notice: {notice}", file=sys.stderr)
    print(render_json(a) if args.json else render_tsv(a))
    return a.exit_code


if __name__ == "__main__":
    sys.exit(main())
