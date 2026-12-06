#!/usr/bin/env python3
"""test_organization_fan_out.py — a reference dispatcher and spoke for the per-organization
fan-out that unattended work follows, run end to end on temp copies of the composer's
two-organization fixture.

WHAT IS UNDER TEST. `core/standards/agent-handoff-framework.md` § 12 (Dimension 11 —
Per-Organization Fan-Out) tells a scheduled task how to serve one organization per run:
the dispatcher calls the per-run organization resolver once with neither flag and acts on
the answer by the § 12 dispatcher table; each spoke is handed its organization in
`inputs.organization_id`, re-resolves with exactly `--org`, and composes only the
portfolios its own answer lists. This file holds that rule as code, drives the real
resolver and composer command lines with it, and checks the observable result:

  * each spoke receives its organization, and a spoke given none is reported, never
    guessed (ac2_spoke_receives_organization, ac2_control_spoke_without_organization);
  * one output per organization, holding only its own projects
    (ac3_one_output_per_organization);
  * the call shape: neither flag at the dispatcher, exactly --org per spoke, --project per
    item, never both (int6_call_shape);
  * a stop produces no output and appends one content-free error record, in the frozen
    run-record field set, to the right run-log; siblings stand (stop_produces_no_output);
  * an unowned portfolio is reported, each spoke composes exactly its answer's
    `portfolios`, and an organization owning two portfolios gets its organization-level
    roll-up (ac5_*); the resolver's `portfolios` equals the composer's organization run
    (ciac7_resolver_portfolios_equal_composer);
  * C2 and C3 items are resolved one by one at the dispatcher, and organization-neutral
    stall escalations reach every organization as counts (ac6_per_item_resolution);
  * the § 12 dispatcher table equals this file's map (ac7_dispatcher_table_parity);
  * zero or one organization is one unchanged run with no --org anywhere
    (inert_zero_organization_unchanged); the cannot-run rule counts candidates, near-miss
    keys included (r1_cannot_run_counts_candidates); the committed fixture is never
    written (fixture_untouched).

EVERY ARM CARRIES PLANTED MUTANTS. An arm runs once as written, where it must pass, and
once per mutant it names, where it must fail: a mutant that survives is a failure of the
suite, because it shows the arm cannot see the fault it exists for.

WHAT IT DOES NOT GATE. It gates the call shape a correct dispatcher makes. Nothing here
observes that a live scheduled agent follows § 12; that half is read, not run.

Every tree is a temp copy outside the checkout; the suite adds no fixture file, reads only
the two-organization fixture, and writes run-logs only under its own temp folder.
Stdlib-only; Python 3.9 floor. No self-test flag and no top-level placement, both
deliberate: either would pull this file into the self-test manifest's scope globs. The
CLAUDECODE variable is cleared for every subprocess, and bytecode is off. Prints PASS or
FAIL per arm and per mutant, and exits 1 on any failure. Name arms to run only those:

    python3 core/deploy/tools/tests/test_organization_fan_out.py [arm ...]
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
REPO = TOOLS_DIR.parents[2]
RESOLVER = TOOLS_DIR / "resolve-run-organization.py"
COMPOSER = TOOLS_DIR / "compose-portfolio.py"
TWO_ORG = TESTS_DIR / "fixtures" / "portfolio-composer-two-organization"
FIXTURES = TESTS_DIR / "fixtures"
FRAMEWORK = REPO / "core" / "standards" / "agent-handoff-framework.md"
CONTRACT = REPO / "core" / "standards" / "portfolio-writeback-contract.md"
C2_SPEC = REPO / "core" / "standards" / "c2-intake-sweep-path-a.md"
C3_SPEC = REPO / "core" / "standards" / "c3-external-sync-path-b.md"

AS_OF = "2026-07-20"
STAMP = "2026-07-20T06:00:00Z"
FIELDS = ("class", "reason", "organization_id", "lifecycle_state", "rung",
          "organization_count", "active_organizations", "chain", "portfolios", "unowned")
O_A, O_B = "_config/org-a.md", "_config/org-b.md"
P_B = "_config/port-b/portfolio-record.md"
FIXTURE_FILES = 10
LOCATOR = "`PMO_SRC_ROOT`, else the checkout it sits in, else `<workspace-root>/pmo-platform`"
NEUTRAL = {"12": 2, "5": 1}
NEUTRAL_STRING = {
    "12": "Stall at Context-Captured — mechanism 12 escalation pending",
    "5": "Stall at Context-Structured — mechanism 5 escalation pending",
}
NEUTRAL_FILE_NAME = "unrouted-note.md"
SWEEPS = {
    "c2": {"dir": "ambient-intake", "sweep": "intake-path-a", "spec": C2_SPEC,
           "block": "Intake-sweep run-record"},
    "c3": {"dir": "external-sync", "sweep": "external-sync-path-b", "spec": C3_SPEC,
           "block": "Sync run-record"},
}
ERROR_ENTRY = re.compile(r"^(dispatcher|spoke): resolver (exit \d+ \([a-z-]+\)|cannot run; "
                         r"organization-record candidates: (\d+|unreadable))$")
ORG_RUN_PORTFOLIOS = re.compile(r"Organization: (\S+) \(\d+ organizations\) — portfolios: ([^;]+);")
ORG_SEGMENT = re.compile(r"Organization: (\S+)(?: \[(?:closed|archived)\])? \(\d+ organizations\)")

# The § 12 dispatcher table, as this file's dispatcher acts on it. ac7 holds the
# framework's table equal to this map, so the prose and the behaviour cannot part.
REFERENCE_DISPATCH = {
    (10, None): "unchanged",
    (0, "inert"): "unchanged",
    (0, "only-active"): "serve-one",
    (30, None): "fan-out",
    (11, None): "stop", (12, None): "stop", (13, None): "stop", (14, None): "stop",
    (15, None): "stop", (31, None): "stop", (32, None): "stop", (33, None): "stop",
    (2, None): "stop", (3, None): "stop",
    ("cannot-run", None): "count",
}


# --------------------------------------------------------------------------- #
# Trees, digests and reads.
# --------------------------------------------------------------------------- #

def _env() -> dict:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def fm(path: Path, key: str, value) -> None:
    """Set (or, with value None, delete) one top-level frontmatter line of a temp copy."""
    text = path.read_text(encoding="utf-8")
    end = text.index("\n---\n", 3)
    lines, done = [], False
    for line in text[4:end].split("\n"):
        if line.startswith(key + ":"):
            if value is not None and not done:
                lines.append(f"{key}: {value}")
                done = True
            continue
        lines.append(line)
    if value is not None and not done:
        lines.append(f"{key}: {value}")
    path.write_text("---\n" + "\n".join(lines) + text[end:], encoding="utf-8")


def tree(tmp: Path, *, edits=(), drop=(), plant=None, name: str = "projects") -> Path:
    """A temp copy of the two-organization fixture. The committed fixture is never written."""
    root = tmp / name
    root.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(TWO_ORG, root)
    for rel in drop:
        (root / rel).unlink()
    for rel, key, value in edits:
        fm(root / rel, key, value)
    for rel, text in (plant or {}).items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    return root.resolve()


def t2(tmp: Path) -> Path:
    """port-b keyed to an organization no record carries: port-b is unowned (unresolved)."""
    return tree(tmp, edits=((P_B, "owner_org_id", "org-ghost"),), name="t2")


def t3(tmp: Path) -> Path:
    """port-b keyed to org-a: org-a owns two portfolios, org-b owns none."""
    return tree(tmp, edits=((P_B, "owner_org_id", "org-a"),), name="t3")


def zero_org(tmp: Path) -> Path:
    return tree(tmp, drop=(O_A, O_B), name="zero")


def one_org(tmp: Path) -> Path:
    return tree(tmp, drop=(O_B,), name="one")


def superseded(tmp: Path) -> Path:
    """org-a2 supersedes org-a through the `supersedes:` scalar; port-a still names org-a."""
    text = (TWO_ORG / O_A).read_text(encoding="utf-8")
    text = text.replace("id: org-a\n", "id: org-a2\n", 1).replace(
        "organization_id: org-a\n", "organization_id: org-a2\nsupersedes: org-a\n", 1)
    return tree(tmp, plant={"_config/org-a2.md": text}, name="superseded")


def no_active(tmp: Path) -> Path:
    return tree(tmp, edits=((O_A, "lifecycle_state", "closed"), (O_B, "lifecycle_state", "closed")),
                name="no-active")


def digest(root: Path) -> tuple:
    """(file count, sha-256 over every relative path and its bytes, any __pycache__ present)."""
    h, n, cache = hashlib.sha256(), 0, False
    for path in sorted(root.rglob("*")):
        if path.name == "__pycache__":
            cache = True
        if path.is_file():
            n += 1
            h.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
            h.update(path.read_bytes())
    return n, h.hexdigest(), cache


FIXTURE_BASELINE = digest(TWO_ORG)


def own_scalars(path: Path) -> dict:
    """The test's own frontmatter reader: top-level `key: value` lines."""
    text = path.read_text(encoding="utf-8")
    end = text.index("\n---\n", 3)
    out = {}
    for line in text[4:end].split("\n"):
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def active_portfolio_ids(root: Path) -> list:
    """Every active Portfolio record, by the test's own reader. Used for discovery by the
    unchanged run and by mutants only; no correct spoke reads ownership from a record."""
    ids = []
    for path in sorted((root / "_config").glob("*/portfolio-record.md")):
        s = own_scalars(path)
        if s.get("entity_type") == "Portfolio" and s.get("lifecycle_state") == "active":
            ids.append(s.get("portfolio_id"))
    return ids


def raw_owner_key(root: Path, portfolio_id: str) -> str:
    return own_scalars(root / "_config" / portfolio_id / "portfolio-record.md").get("owner_org_id", "")


def split(cell) -> list:
    return [] if cell in (None, "", "-") else cell.split(",")


def section(path: Path, heading_re: str) -> str:
    """The text of one markdown section: from the heading that matches to the next heading
    of the same or a higher level."""
    text = path.read_text(encoding="utf-8")
    m = re.search(heading_re, text, re.MULTILINE)
    if not m:
        return ""
    level = len(re.match(r"#+", m.group(0)).group(0))
    rest = text[m.end():]
    nxt = re.search(r"^#{1,%d} " % level, rest, re.MULTILINE)
    return m.group(0) + (rest[:nxt.start()] if nxt else rest)


def frozen_fields(task: str) -> tuple:
    """The run-record field set frozen in the sweep's own § 5 code block."""
    spec = SWEEPS[task]
    text = spec["spec"].read_text(encoding="utf-8")
    start = text.index(spec["block"])
    block = text[start:text.index("```", start)]
    return tuple(re.findall(r"(?m)^  ([a-z_]+):", block))


def manifest_fields() -> tuple:
    """The nine manifest fields of framework § 3, before its rule-derived fields."""
    text = section(FRAMEWORK, r"^## 3\. Dimension 2 .*$")
    start = text.index("handoff_manifest:")
    block = text[start:text.index("Pre-existing rule-derived fields", start)]
    return tuple(re.findall(r"(?m)^  ([a-z_]+):", block))


# --------------------------------------------------------------------------- #
# The reference dispatcher and spoke.
# --------------------------------------------------------------------------- #

def new_fire(root: Path, state: Path, task: str) -> dict:
    return {"root": root, "state": state, "task": task, "calls": [], "spokes": [],
            "outputs": [], "summary": [], "dispatcher_answer": None}


def resolve(fire: dict, who: str, args: tuple, mutants, *, resolver: Path = RESOLVER) -> tuple:
    """One resolver call, logged. Returns (rc, answer dict)."""
    proc = subprocess.run([sys.executable, str(resolver), "--root", str(fire["root"]), *args],
                          capture_output=True, text=True, env=_env(), cwd=str(fire["root"].parent),
                          timeout=300)
    cells = proc.stdout.rstrip("\n").split("\t")
    ans = dict(zip(FIELDS, cells)) if len(cells) == len(FIELDS) else {}
    if "resolver_drops_portfolio" in mutants and split(ans.get("portfolios")):
        ans["portfolios"] = ",".join(split(ans["portfolios"])[:-1]) or "-"
    fire["calls"].append({"who": who, "args": tuple(args), "rc": proc.returncode, "answer": ans})
    return proc.returncode, ans


def compose(fire: dict, served, kind: str, ident: str) -> None:
    flag = "--portfolio" if kind == "portfolio" else "--organization"
    proc = subprocess.run([sys.executable, str(COMPOSER), "--root", str(fire["root"]), "--as-of",
                           AS_OF, flag, ident], capture_output=True, text=True, env=_env(),
                          cwd=str(fire["root"].parent), timeout=300)
    fire["outputs"].append({"served": served, "kind": kind, "id": ident, "rc": proc.returncode,
                            "stdout": proc.stdout, "stderr": proc.stderr})


def run_log(fire: dict, organization=None) -> Path:
    base = fire["state"] / SWEEPS[fire["task"]]["dir"]
    return (base / organization if organization else base) / "run-log.jsonl"


def append(fire: dict, record: dict, organization=None) -> None:
    path = run_log(fire, organization)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_log(fire: dict, organization=None) -> list:
    path = run_log(fire, organization)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def blank_record(task: str) -> dict:
    rec = {}
    for field in frozen_fields(task):
        if field in ("run_id", "finished_at"):
            rec[field] = STAMP
        elif field == "sweep":
            rec[field] = SWEEPS[task]["sweep"]
        elif field == "status":
            rec[field] = "ok"
        elif field in ("skipped_detail", "escalations", "errors", "adapters"):
            rec[field] = []
        elif field == "empty":
            rec[field] = False
        else:
            rec[field] = 0
    return rec


def stop_record(fire: dict, who: str, detail: str, organization, mutants) -> None:
    """The content-free error record every stop appends, when the task keeps a run-log."""
    if fire["task"] not in SWEEPS or "stop_drops_record" in mutants:
        return
    rec = blank_record(fire["task"])
    rec["status"] = "error"
    rec["errors"] = [f"{who}: resolver {detail}"]
    append(fire, rec, organization)


def unchanged_run(fire: dict, mutants, items=()) -> None:
    """The run exactly as it was before the rule: no organization, nothing keyed."""
    if fire["task"] == "rollup":
        for pid in active_portfolio_ids(fire["root"]):
            compose(fire, None, "portfolio", pid)
    else:
        rec = blank_record(fire["task"])
        rec["empty"] = not items
        append(fire, rec)


def neutral_escalations(organization: str, first: str, mutants) -> list:
    if "neutral_escalation_one_org" in mutants and organization != first:
        return []
    out = []
    for mech, n in NEUTRAL.items():
        text = f"{NEUTRAL_STRING[mech]}: {n} organization-neutral file(s)"
        if "escalation_names_file" in mutants:
            text += f" ({NEUTRAL_FILE_NAME})"
        out.append(text)
    return out


def spoke(fire: dict, manifest: dict, mutants, *, first=None, unplaced=0) -> dict:
    """One organization's run, started in its own context with its manifest."""
    organization = manifest["inputs"].get("organization_id")
    args = ("--org", organization) if organization else ()
    if "both_flags" in mutants and organization:
        args += ("--project", str(fire["root"] / "proj-a"))
    rc, ans = resolve(fire, "spoke", args, mutants)
    if "spoke_guesses" in mutants and not organization and rc == 30:
        organization = split(ans.get("active_organizations"))[0]
        rc, ans = resolve(fire, "spoke", ("--org", organization), mutants)
    if rc != 0 or ans.get("organization_id") != organization:
        fire["summary"].append(f"spoke {organization or '(no organization)'}: stopped, "
                               f"resolver exit {rc} ({ans.get('class', '-')})")
        if "output_on_stop" in mutants:
            unchanged_run(fire, mutants)
        stop_record(fire, "spoke", f"exit {rc} ({ans.get('class', '-')})", organization, mutants)
        return {"organization_id": organization, "status": "stopped", "outputs": 0}

    portfolios = split(ans.get("portfolios"))
    if "select_all_portfolios" in mutants:
        portfolios = active_portfolio_ids(fire["root"])
    if "spoke_raw_key_equality" in mutants:
        portfolios = [p for p in active_portfolio_ids(fire["root"])
                      if raw_owner_key(fire["root"], p) == organization]
    keyed = organization if int(ans.get("organization_count") or 0) >= 2 else None
    before = len(fire["outputs"])

    if fire["task"] == "rollup":
        for pid in portfolios:
            compose(fire, organization, "portfolio", pid)
        two = len(portfolios) >= 2 and "org_rollup_never" not in mutants
        if two or ("org_rollup_at_one" in mutants and len(portfolios) == 1):
            compose(fire, organization, "organization", organization)
    else:
        items = manifest["inputs"].get("items", [])
        rec = blank_record(fire["task"])
        rec["empty"] = not items
        if fire["task"] == "c2":
            rec["files_scanned"] = rec["files_processed"] = len(items)
            if unplaced:
                rec["skipped_detail"] = [{"reason": f"not placed (no organization): {unplaced}"}]
            rec["escalations"] = neutral_escalations(organization, first, mutants)
        append(fire, rec, keyed)
    return {"organization_id": organization, "status": "ok",
            "outputs": len(fire["outputs"]) - before}


def make_manifest(organization, items) -> dict:
    inputs = {} if organization is None else {"organization_id": organization}
    if items is not None:
        inputs["items"] = list(items)
    return {"tag": "[DELIVERY]", "context": "scheduled run for one organization",
            "source": "framework § 12 dispatcher", "scope": [], "inputs": inputs,
            "source_agent": "scheduled-dispatcher", "intent": "scheduled-run",
            "confirmation_requirement": "none", "error_handling": "fail-loud"}


def candidate_count(root: Path, mutants=frozenset()):
    """Organization-record candidates by contract § 8.1: entity_type Organization, plus every
    near-miss of it, in the record locations (`_config/` and one folder below). Returns an
    int, or None when the count cannot be read."""
    def near(value: str) -> bool:
        v = re.sub(r"\s+#.*$", "", value)
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        return v == "Organization" and "near_miss_not_counted" not in mutants
    config = root / "_config"
    if not config.exists():
        return 0
    if not config.is_dir():
        return None
    try:
        n = 0
        for path in sorted(config.glob("*.md")) + sorted(config.glob("*/*.md")):
            text = path.read_text(encoding="utf-8")
            if not text.startswith("---\n"):
                continue          # no frontmatter: not a record, so not a candidate
            et = own_scalars(path).get("entity_type", "")
            if et == "Organization" or near(et):
                n += 1
        return n
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def locate_resolver(env: dict, here: Path, workspace_root: Path):
    """The platform's locator: PMO_SRC_ROOT, else the checkout it sits in, else
    <workspace-root>/pmo-platform. None when none of the three holds the resolver."""
    rel = Path("core/deploy/tools/resolve-run-organization.py")
    for base in (env.get("PMO_SRC_ROOT"), here, workspace_root / "pmo-platform"):
        if base and (Path(base) / rel).is_file():
            return Path(base) / rel
    return None


def action_for(rc: int, rung) -> str:
    return REFERENCE_DISPATCH.get((rc, rung)) or REFERENCE_DISPATCH.get((rc, None)) or "stop"


def dispatch(root: Path, task: str, state: Path, mutants=frozenset(), *, items=None,
             resolver=RESOLVER, inject=None) -> dict:
    """The run the scheduler starts. `items` are absolute project paths for C2 (placed files'
    destinations) or C3 (tracked projects). `inject` replaces the dispatcher's own answer."""
    fire = new_fire(root, state, task)
    if resolver is None or not Path(resolver).is_file():
        n = candidate_count(root, mutants)
        if n is not None and n <= 1:
            unchanged_run(fire, mutants, items or ())
            fire["summary"].append(f"resolver cannot run; organization-record candidates: {n}")
            return fire
        if "cannot_run_runs_anyway" in mutants:
            unchanged_run(fire, mutants, items or ())
            return fire
        shown = "unreadable" if n is None else n
        fire["summary"].append(f"resolver cannot run; organization-record candidates: {shown}; "
                               f"run: python3 core/deploy/tools/resolve-run-organization.py "
                               f"--root {root}")
        stop_record(fire, "dispatcher", f"cannot run; organization-record candidates: {shown}",
                    None, mutants)
        return fire

    rc, ans = inject if inject else resolve(fire, "dispatcher", (), mutants)
    fire["dispatcher_answer"] = (rc, ans)
    if split(ans.get("unowned")) and "unowned_not_reported" not in mutants:
        fire["summary"].append("unowned: " + ans["unowned"])
    act = action_for(rc, ans.get("rung") or None)
    if "single_unscoped_run" in mutants and act == "fan-out":
        act = "unchanged"

    if act == "unchanged":
        if "org_flag_at_inert" in mutants:
            pids = active_portfolio_ids(root)
            guess = raw_owner_key(root, pids[0]) if pids else "org-a"
            resolve(fire, "spoke", ("--org", guess), mutants)
        unchanged_run(fire, mutants, items or ())
    elif act in ("serve-one", "fan-out"):
        organizations = ([ans["organization_id"]] if act == "serve-one"
                         else split(ans.get("active_organizations")))
        by_org, unplaced = {}, 0
        if items is not None:
            for item in items:
                if "item_not_resolved" in mutants:
                    for o in organizations:
                        by_org.setdefault(o, []).append(str(item))
                    continue
                irc, ians = resolve(fire, "item", ("--project", str(item)), mutants)
                if irc == 0 and ians.get("organization_id") in organizations:
                    by_org.setdefault(ians["organization_id"], []).append(str(item))
                else:
                    unplaced += 1
            if task == "c3" and unplaced:
                fire["summary"].append(f"projects resolving to no organization: {unplaced}")
        for organization in organizations:
            handed = None if "org_not_passed" in mutants else organization
            manifest = make_manifest(handed, by_org.get(organization, []) if items is not None
                                     else None)
            fire["spokes"].append(manifest)
            fire["summary"].append(spoke(fire, manifest, mutants, first=organizations[0],
                                         unplaced=unplaced if task == "c2" else 0))
    else:
        fire["summary"].append(f"stop: resolver exit {rc} ({ans.get('class', '-')})")
        if "output_on_stop" in mutants:
            unchanged_run(fire, mutants, items or ())
        stop_record(fire, "dispatcher", f"exit {rc} ({ans.get('class', '-')})", None, mutants)
    return fire


def org_flag_calls(fire: dict) -> list:
    return [c for c in fire["calls"] if "--org" in c["args"]]


def both_flag_calls(fire: dict) -> list:
    return [c for c in fire["calls"] if "--org" in c["args"] and "--project" in c["args"]]


def is_error_record(rec: dict, task: str) -> bool:
    fields = frozen_fields(task)
    if tuple(rec) != fields or rec.get("status") != "error" or rec.get("empty") is not False:
        return False
    if rec.get("sweep") != SWEEPS[task]["sweep"] or len(rec.get("errors", [])) != 1:
        return False
    if not ERROR_ENTRY.match(rec["errors"][0]):
        return False
    numbers = [v for k, v in rec.items() if isinstance(v, int) and not isinstance(v, bool)]
    lists = [v for k, v in rec.items() if isinstance(v, list) and k != "errors"]
    return all(v == 0 for v in numbers) and all(v == [] for v in lists)


# --------------------------------------------------------------------------- #
# Arms. Each takes (tmp, mutants) and returns its problems; MUTANTS names the faults
# it must see.
# --------------------------------------------------------------------------- #

ARMS = []


def arm(*mutants):
    def wrap(fn):
        fn.mutants = mutants
        ARMS.append(fn)
        return fn
    return wrap


def expect(problems: list, cond, msg: str) -> None:
    if not cond:
        problems.append(msg)


@arm("org_not_passed")
def ac2_spoke_receives_organization(tmp: Path, mutants) -> list:
    p, root = [], tree(tmp)
    fire = dispatch(root, "rollup", tmp / "state", mutants)
    rc, ans = fire["dispatcher_answer"]
    expect(p, rc == 30 and ans.get("active_organizations") == "org-a,org-b",
           f"dispatcher answer: rc {rc}, active {ans.get('active_organizations')!r}")
    fields = manifest_fields()
    expect(p, len(fields) == 9, f"framework § 3 manifest fields parsed: {fields}")
    handed = [m["inputs"].get("organization_id") for m in fire["spokes"]]
    expect(p, handed == ["org-a", "org-b"], f"organizations handed to spokes: {handed}")
    expect(p, all(tuple(m) == fields for m in fire["spokes"]),
           "a spoke manifest does not carry exactly the nine § 3 fields")
    spoke_calls = [c for c in fire["calls"] if c["who"] == "spoke"]
    served = [(c["args"], c["rc"], c["answer"].get("organization_id")) for c in spoke_calls]
    want = [(("--org", "org-a"), 0, "org-a"), (("--org", "org-b"), 0, "org-b")]
    expect(p, served == want, f"spoke resolver calls: {served}")
    return p


@arm("spoke_guesses")
def ac2_control_spoke_without_organization(tmp: Path, mutants) -> list:
    p, root = [], tree(tmp)
    fire = new_fire(root, tmp / "state", "c2")
    result = spoke(fire, make_manifest(None, []), mutants)
    calls = [(c["args"], c["rc"]) for c in fire["calls"]]
    expect(p, calls == [((), 30)], f"a spoke given no organization resolved as {calls}")
    expect(p, result["status"] == "stopped" and not fire["outputs"],
           f"status {result['status']}, outputs {len(fire['outputs'])}")
    expect(p, any("no organization" in s and "exit 30" in s for s in fire["summary"]),
           f"no report names the unscoped stop: {fire['summary']}")
    unkeyed = read_log(fire)
    expect(p, len(unkeyed) == 1 and is_error_record(unkeyed[0], "c2"),
           f"unkeyed run-log after an unscoped stop: {unkeyed}")
    return p


@arm("single_unscoped_run", "select_all_portfolios")
def ac3_one_output_per_organization(tmp: Path, mutants) -> list:
    p, root = [], tree(tmp)
    fire = dispatch(root, "rollup", tmp / "state", mutants)
    outs = fire["outputs"]
    expect(p, len(fire["spokes"]) == 2, f"spokes started: {len(fire['spokes'])}")
    expect(p, [(o["served"], o["kind"], o["id"]) for o in outs]
           == [("org-a", "portfolio", "port-a"), ("org-b", "portfolio", "port-b")],
           f"outputs: {[(o['served'], o['kind'], o['id']) for o in outs]}")
    for o in outs:
        named = ORG_SEGMENT.search(o["stderr"])
        expect(p, o["rc"] == 0 and named and named.group(1) == o["served"],
               f"output for {o['id']} served {o['served']} but the composer names "
               f"{named.group(1) if named else None}")
    by = {o["served"]: o["stdout"] for o in outs}
    expect(p, "proj-a" in by.get("org-a", "") and "proj-b" not in by.get("org-a", ""),
           "org-a's output does not hold exactly its own project")
    expect(p, "proj-b" in by.get("org-b", "") and "proj-a" not in by.get("org-b", ""),
           "org-b's output does not hold exactly its own project")
    # Two organizations, one active: the `serve-one` row — one spoke, its organization named.
    root = tree(tmp, edits=((O_B, "lifecycle_state", "closed"),), name="only-active")
    fire = dispatch(root, "rollup", tmp / "state-only-active", mutants)
    rc, ans = fire["dispatcher_answer"]
    expect(p, rc == 0 and ans.get("rung") == "only-active"
           and [m["inputs"].get("organization_id") for m in fire["spokes"]] == ["org-a"]
           and [(o["served"], o["id"]) for o in fire["outputs"]] == [("org-a", "port-a")],
           f"only-active: rc {rc}, rung {ans.get('rung')}, outputs "
           f"{[(o['served'], o['id']) for o in fire['outputs']]}")
    return p


@arm("both_flags")
def int6_call_shape(tmp: Path, mutants) -> list:
    p, root = [], tree(tmp)
    items = [root / "proj-a", root / "proj-b"]
    fire = dispatch(root, "c2", tmp / "state", mutants, items=items)
    calls = [(c["who"], c["args"], c["rc"]) for c in fire["calls"]]
    disp = [c for c in calls if c[0] == "dispatcher"]
    expect(p, disp == [("dispatcher", (), 30)], f"dispatcher calls: {disp}")
    item_calls = [c for c in calls if c[0] == "item"]
    expect(p, [c[1] for c in item_calls] == [("--project", str(i)) for i in items]
           and all(Path(c[1][1]).is_absolute() for c in item_calls),
           f"item calls: {item_calls}")
    spokes = [c for c in calls if c[0] == "spoke"]
    expect(p, spokes == [("spoke", ("--org", "org-a"), 0), ("spoke", ("--org", "org-b"), 0)],
           f"spoke calls: {spokes}")
    expect(p, not both_flag_calls(fire), f"a call passed both flags: {both_flag_calls(fire)}")
    expect(p, len(fire["calls"]) == 1 + 2 + len(items),
           f"a fire costs N + 1 + M calls; made {len(fire['calls'])}")
    return p


@arm("output_on_stop", "stop_drops_record")
def stop_produces_no_output(tmp: Path, mutants) -> list:
    p = []
    # A dispatcher stop: no active organization (exit 32), for each sweep and the roll-up.
    for task in ("c2", "c3", "rollup"):
        root = no_active(tmp / f"stop-{task}")
        fire = dispatch(root, task, tmp / f"state-{task}", mutants,
                        items=[root / "proj-a"] if task != "rollup" else None)
        rc, _ = fire["dispatcher_answer"]
        expect(p, rc == 32 and not fire["spokes"] and not fire["outputs"],
               f"{task}: rc {rc}, spokes {len(fire['spokes'])}, outputs {len(fire['outputs'])}")
        expect(p, any("exit 32" in s for s in fire["summary"] if isinstance(s, str)),
               f"{task}: the run summary does not name exit 32")
        if task != "rollup":
            log = read_log(fire)
            expect(p, len(log) == 1 and is_error_record(log[0], task),
                   f"{task}: unkeyed run-log after a dispatcher stop: {log}")
    # A spoke stop: handed an organization no record carries (exit 13).
    root = tree(tmp / "ghost")
    fire = new_fire(root, tmp / "state-ghost", "c2")
    result = spoke(fire, make_manifest("org-ghost", []), mutants)
    expect(p, result["status"] == "stopped" and not fire["outputs"]
           and fire["calls"][0]["rc"] == 13,
           f"org-ghost spoke: {result}, rc {fire['calls'][0]['rc']}, outputs {len(fire['outputs'])}")
    keyed = read_log(fire, "org-ghost")
    expect(p, len(keyed) == 1 and is_error_record(keyed[0], "c2") and not read_log(fire),
           f"org-ghost keyed run-log {keyed}; unkeyed {read_log(fire)}")
    # Siblings stand: one organization served, its sibling stopped.
    ans = {f: "-" for f in FIELDS}
    ans.update({"class": "choose", "organization_count": "2",
                "active_organizations": "org-a,org-ghost"})
    for task in ("rollup", "c2"):
        root = tree(tmp / f"siblings-{task}")
        fire = dispatch(root, task, tmp / f"state-sib-{task}", mutants, inject=(30, ans),
                        items=[] if task == "c2" else None)
        statuses = [s["status"] for s in fire["summary"] if isinstance(s, dict)]
        expect(p, statuses == ["ok", "stopped"], f"{task}: spoke outcomes {statuses}")
        if task == "rollup":
            expect(p, [(o["served"], o["id"]) for o in fire["outputs"]] == [("org-a", "port-a")],
                   f"siblings: outputs {[(o['served'], o['id']) for o in fire['outputs']]}")
        else:
            a, g = read_log(fire, "org-a"), read_log(fire, "org-ghost")
            expect(p, len(a) == 1 and a[0]["status"] == "ok", f"org-a keyed run-log: {a}")
            expect(p, len(g) == 1 and is_error_record(g[0], "c2"), f"org-ghost keyed run-log: {g}")
    return p


@arm("unowned_not_reported")
def ac5_t2_unowned_reported(tmp: Path, mutants) -> list:
    p, root = [], t2(tmp)
    fire = dispatch(root, "rollup", tmp / "state", mutants)
    reports = [s for s in fire["summary"] if isinstance(s, str) and s.startswith("unowned: ")]
    expect(p, reports == ["unowned: port-b:unresolved"], f"unowned reports: {reports}")
    expect(p, [(o["served"], o["id"]) for o in fire["outputs"]] == [("org-a", "port-a")],
           f"outputs: {[(o['served'], o['id']) for o in fire['outputs']]}")
    return p


@arm("spoke_raw_key_equality", "select_all_portfolios")
def ac5_portfolio_set_is_resolver_portfolios(tmp: Path, mutants) -> list:
    p, root = [], superseded(tmp)
    fire = dispatch(root, "rollup", tmp / "state", mutants)
    listed = {c["answer"].get("organization_id"): split(c["answer"].get("portfolios"))
              for c in fire["calls"] if c["who"] == "spoke" and c["rc"] == 0}
    expect(p, listed == {"org-a2": ["port-a"], "org-b": ["port-b"]},
           f"spoke answers' portfolios: {listed}")
    for organization, portfolios in listed.items():
        composed = [o["id"] for o in fire["outputs"]
                    if o["served"] == organization and o["kind"] == "portfolio"]
        expect(p, composed == portfolios,
               f"{organization} composed {composed}; its answer lists {portfolios}")
    return p


@arm("org_rollup_never", "org_rollup_at_one")
def ac5_t3_organization_rollup_scheduled(tmp: Path, mutants) -> list:
    p = []
    fire = dispatch(t3(tmp), "rollup", tmp / "state-t3", mutants)
    got = [(o["served"], o["kind"], o["id"]) for o in fire["outputs"]]
    expect(p, got == [("org-a", "portfolio", "port-a"), ("org-a", "portfolio", "port-b"),
                      ("org-a", "organization", "org-a")], f"T3 outputs: {got}")
    org_run = [o for o in fire["outputs"] if o["kind"] == "organization"]
    m = ORG_RUN_PORTFOLIOS.search(org_run[0]["stderr"]) if org_run else None
    expect(p, m and m.group(1) == "org-a" and m.group(2) == "port-a (1), port-b (1)",
           f"T3 organization-level report: {m.group(0) if m else None}")
    fire = dispatch(tree(tmp), "rollup", tmp / "state-two", mutants)
    expect(p, not [o for o in fire["outputs"] if o["kind"] == "organization"],
           "an organization owning one portfolio got an organization-level roll-up")
    return p


@arm("resolver_drops_portfolio")
def ciac7_resolver_portfolios_equal_composer(tmp: Path, mutants) -> list:
    p = []
    for name, root in (("t3", t3(tmp)), ("two-org", tree(tmp))):
        fire = new_fire(root, tmp / "state", "rollup")
        for organization in ("org-a", "org-b"):
            rc, ans = resolve(fire, "spoke", ("--org", organization), mutants)
            compose(fire, organization, "organization", organization)
            m = ORG_RUN_PORTFOLIOS.search(fire["outputs"][-1]["stderr"])
            segment = m.group(2).strip() if m else None
            composer = [] if segment == "none" else re.findall(r"([a-z0-9][a-z0-9-]*) \(\d+\)",
                                                                segment or "")
            expect(p, rc == 0 and m and split(ans.get("portfolios")) == composer,
                   f"{name} {organization}: resolver {ans.get('portfolios')!r}, "
                   f"composer {segment!r}")
    return p


@arm("item_not_resolved", "neutral_escalation_one_org", "escalation_names_file")
def ac6_per_item_resolution(tmp: Path, mutants) -> list:
    p = []
    # C2 on T2: proj-b's portfolio has no owner, so its file is not placed.
    root = t2(tmp / "c2")
    items = [root / "proj-a", root / "proj-b"]
    fire = dispatch(root, "c2", tmp / "state-c2", mutants, items=items)
    item_calls = [c["args"] for c in fire["calls"] if c["who"] == "item"]
    expect(p, item_calls == [("--project", str(i)) for i in items],
           f"C2 item calls: {item_calls}")
    handed = {m["inputs"].get("organization_id"): m["inputs"].get("items") for m in fire["spokes"]}
    expect(p, handed == {"org-a": [str(root / "proj-a")], "org-b": []},
           f"C2 items handed: {handed}")
    want_esc = [f"{NEUTRAL_STRING[k]}: {n} organization-neutral file(s)" for k, n in NEUTRAL.items()]
    for organization in ("org-a", "org-b"):
        log = read_log(fire, organization)
        rec = log[0] if len(log) == 1 else {}
        expect(p, rec.get("skipped_detail") == [{"reason": "not placed (no organization): 1"}],
               f"{organization} skipped_detail: {rec.get('skipped_detail')}")
        expect(p, rec.get("escalations") == want_esc,
               f"{organization} escalations: {rec.get('escalations')}")
        expect(p, not any(".md" in e for e in rec.get("escalations", [])),
               f"{organization}: an escalation names a file")
    expect(p, not read_log(fire), "the unkeyed C2 run-log was written at two organizations")
    # C3 on T2: proj-b is polled by no pass, and the count is reported once.
    root = t2(tmp / "c3")
    items = [root / "proj-a", root / "proj-b"]
    fire = dispatch(root, "c3", tmp / "state-c3", mutants, items=items)
    handed = {m["inputs"].get("organization_id"): m["inputs"].get("items") for m in fire["spokes"]}
    expect(p, handed == {"org-a": [str(root / "proj-a")], "org-b": []},
           f"C3 projects handed: {handed}")
    reports = [s for s in fire["summary"] if isinstance(s, str) and "no organization" in s]
    expect(p, reports == ["projects resolving to no organization: 1"],
           f"C3 unresolved-project reports: {reports}")
    return p


def parse_dispatcher_table(text: str) -> dict:
    """framework § 12's dispatcher table → {(exit or 'cannot-run', rung or None): action}."""
    found = {}
    rows = re.findall(r"(?m)^\| (.+?) \| `([a-z-]+)` — .*\|$", text)
    for answer, action in rows:
        clauses = [c.strip() for c in answer.split(";")]
        for clause in clauses:
            tokens = re.findall(r"`([^`]+)`", clause)
            if not tokens:
                found[("cannot-run", None)] = action
                continue
            rung = None
            m = re.search(r"rung `([a-z-]+)`", clause)
            if m:
                rung = m.group(1)
            for tok in tokens:
                if tok.isdigit():
                    found[(int(tok), rung)] = action
    return found


def contract_exits() -> set:
    text = section(CONTRACT, r"^### §8\.6 The per-run rule for surfaces other than the composer$")
    table = text[text.index("**Exit codes.**"):]
    return {int(n) for row in re.findall(r"(?m)^\| ([0-9 /]+) \|", table)
            for n in re.findall(r"\d+", row)}


@arm("table_row_altered", "table_row_dropped")
def ac7_dispatcher_table_parity(tmp: Path, mutants) -> list:
    p = []
    text = section(FRAMEWORK, r"^## 12\. Dimension 11 — Per-Organization Fan-Out$")
    expect(p, text, "framework § 12 (Dimension 11) not found")
    if "table_row_altered" in mutants:
        text = text.replace("| exit `30` | `fan-out` —", "| exit `30` | `stop` —", 1)
    if "table_row_dropped" in mutants:
        text = re.sub(r"(?m)^\| exit `0` at rung `only-active` \|.*\n", "", text, count=1)
    parsed = parse_dispatcher_table(text)
    expect(p, parsed, "no dispatcher-table row parsed from § 12")
    expect(p, parsed == REFERENCE_DISPATCH,
           "§ 12 table differs from the reference map: "
           f"only in § 12 {sorted(set(parsed.items()) - set(REFERENCE_DISPATCH.items()), key=str)}; "
           f"only in the map {sorted(set(REFERENCE_DISPATCH.items()) - set(parsed.items()), key=str)}")
    exits = contract_exits()
    covered = {k[0] for k in parsed if isinstance(k[0], int)}
    expect(p, len(exits) >= 10 and exits <= covered,
           f"§ 8.6 exits without a § 12 row: {sorted(exits - covered)} (contract exits {sorted(exits)})")
    expect(p, text.count(LOCATOR) == 1, f"§ 12 carries the locator sentence {text.count(LOCATOR)} times")
    return p


@arm("org_flag_at_inert")
def inert_zero_organization_unchanged(tmp: Path, mutants) -> list:
    p = []
    for name, root, want_rc in (("zero", zero_org(tmp), 10), ("one", one_org(tmp), 0)):
        fire = dispatch(root, "rollup", tmp / f"state-{name}", mutants)
        rc, ans = fire["dispatcher_answer"]
        expect(p, rc == want_rc and ans.get("rung") == "inert",
               f"{name}: dispatcher rc {rc}, rung {ans.get('rung')}")
        expect(p, not org_flag_calls(fire), f"{name}: a call passed --org at the inert rung: "
                                            f"{[c['args'] for c in org_flag_calls(fire)]}")
        expect(p, not fire["spokes"], f"{name}: {len(fire['spokes'])} spoke(s) at the inert rung")
        direct = new_fire(root, tmp / "direct", "rollup")
        for pid in ("port-a", "port-b"):
            compose(direct, None, "portfolio", pid)
        got = [(o["served"], o["id"], o["stdout"], o["stderr"]) for o in fire["outputs"]]
        want = [(None, o["id"], o["stdout"], o["stderr"]) for o in direct["outputs"]]
        expect(p, got == want, f"{name}: the unchanged run's output differs from a direct "
                               f"composer run ({len(got)} vs {len(want)} outputs)")
    return p


@arm("cannot_run_runs_anyway", "near_miss_not_counted")
def r1_cannot_run_counts_candidates(tmp: Path, mutants) -> list:
    p = []
    empty = tmp / "empty"
    empty.mkdir(parents=True)
    expect(p, locate_resolver({"PMO_SRC_ROOT": str(REPO)}, empty, empty) == REPO / Path(
        "core/deploy/tools/resolve-run-organization.py"), "the locator misses PMO_SRC_ROOT")
    expect(p, locate_resolver({"PMO_SRC_ROOT": str(empty)}, REPO, empty) is not None,
           "the locator misses the checkout it sits in")
    resolver = locate_resolver({}, empty, empty)
    expect(p, resolver is None, f"the locator found {resolver} in three empty locations")

    cases = (
        ("two-org", tree(tmp, name="two"), "stop"),
        ("near-miss", tree(tmp, edits=((O_B, "entity_type", '"Organization"   # note'),),
                           name="near"), "stop"),
        ("zero", zero_org(tmp), "unchanged"),
    )
    for name, root, want in cases:
        fire = dispatch(root, "c2", tmp / f"state-{name}", mutants, items=[], resolver=None)
        log = read_log(fire)
        expect(p, not fire["calls"], f"{name}: the resolver was called though it cannot run")
        if want == "stop":
            expect(p, len(log) == 1 and is_error_record(log[0], "c2"),
                   f"{name}: run-log after a cannot-run stop: {log}")
            expect(p, any(isinstance(s, str) and "resolve-run-organization.py --root" in s
                          for s in fire["summary"]),
                   f"{name}: the run summary hands the operator no command")
        else:
            expect(p, len(log) == 1 and log[0]["status"] == "ok",
                   f"{name}: one unchanged run expected; run-log {log}")
    root = tree(tmp, name="unreadable")
    shutil.rmtree(root / "_config")
    (root / "_config").write_text("not a folder\n", encoding="utf-8")
    fire = dispatch(root, "c2", tmp / "state-unreadable", mutants, items=[], resolver=None)
    log = read_log(fire)
    expect(p, len(log) == 1 and is_error_record(log[0], "c2")
           and log[0]["errors"][0].endswith("candidates: unreadable"),
           f"unreadable count: run-log {log}")
    return p


@arm()
def fixture_untouched(tmp: Path, mutants) -> list:
    p = []
    now = digest(TWO_ORG)
    expect(p, now[0] == FIXTURE_FILES and FIXTURE_BASELINE[0] == FIXTURE_FILES,
           f"fixture file count {now[0]} (start {FIXTURE_BASELINE[0]}), expected {FIXTURE_FILES}")
    expect(p, now == FIXTURE_BASELINE, "the committed two-organization fixture changed during the run")
    expect(p, not any(FIXTURES.rglob("__pycache__")), "a __pycache__ sits under the fixtures")
    # Sensitivity: the same digest sees a one-byte change and a planted cache folder.
    copy = tree(tmp, name="sensitivity")
    base = digest(copy)
    target = copy / O_A
    target.write_bytes(target.read_bytes() + b" ")
    expect(p, digest(copy)[1] != base[1], "sensitivity: a one-byte change went unseen")
    (copy / "__pycache__").mkdir()
    expect(p, digest(copy)[2], "sensitivity: a planted __pycache__ went unseen")
    return p


def main(argv=None) -> int:
    names = list(sys.argv[1:] if argv is None else argv)
    known = {fn.__name__ for fn in ARMS}
    unknown = [n for n in names if n not in known]
    if unknown:
        print(f"test_organization_fan_out: unknown arm(s): {', '.join(unknown)}", file=sys.stderr)
        return 2
    chosen = [fn for fn in ARMS if not names or fn.__name__ in names]
    failed = mutants_red = mutants_total = 0
    for fn in chosen:
        with tempfile.TemporaryDirectory(prefix="test-organization-fan-out-") as tmp:
            tmp = Path(tmp).resolve()
            try:
                problems = fn(tmp / "as-written", frozenset())
            except Exception as exc:   # a crash in an arm is that arm's failure
                problems = [f"raised {type(exc).__name__}: {exc}"]
            if problems:
                failed += 1
                print(f"FAIL {fn.__name__}: " + " | ".join(problems))
            else:
                print(f"PASS {fn.__name__}")
            for m in fn.mutants:
                mutants_total += 1
                try:
                    seen = fn(tmp / f"mutant-{m}", frozenset({m}))
                except Exception as exc:
                    seen = [f"raised {type(exc).__name__}: {exc}"]
                if seen:
                    mutants_red += 1
                    print(f"PASS {fn.__name__} / mutant_{m}: RED ({seen[0][:160]})")
                else:
                    failed += 1
                    print(f"FAIL {fn.__name__} / mutant_{m}: the mutant survived")
    print(f"test_organization_fan_out: {len(chosen)} arm(s), {mutants_red}/{mutants_total} "
          f"mutants red, {failed} failure(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
