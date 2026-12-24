#!/usr/bin/env python3
"""test_resolve_path_organization.py — drives the per-path organization resolver's CLI end
to end, on trees it builds in a temp dir.

WHY THIS SUITE EXISTS, AND WHY IT IS NOT THE RESOLVER'S OWN SELF-TEST. The self-test runs
the rungs as functions on the Ubuntu runner. This suite runs the command a guard runs,
exit codes and stdout included, on APFS in the required macOS job. Each arm plants the
failure one of the resolver's promises exists to catch, beside a control that shows the
arm can pass:

  * each rung deciding on a path no earlier rung claims: owned_paths, project chain,
    destination frontmatter, payload frontmatter, neutral (order); and the owned_paths-
    versus-chain conflict (conflict_owned_vs_chain);
  * same-path precedence, two adjacent rungs on one path: leak-risk over owned_paths
    (same_path_leak_risk_over_owned) and over the project chain
    (same_path_leak_risk_over_chain), owned_paths over an unkeyed chain
    (same_path_owned_over_unkeyed_chain), and an unreadable chain reported over
    owned_paths (same_path_unreadable_chain_over_owned); and the project chain against a
    key the record carries, in its file or in the payload, as a conflict
    (chain_vs_carried_key), where a project's own PROJECT.md key is a chain input, not a
    carried key, inside and outside an owned folder (own_project_record_key_is_chain_input,
    own_project_record_key_is_chain_input_owned);
  * every class and code, and unassigned never neutral at two or more organizations, at
    the frontmatter rung (classes) and at the project-chain rung (unkeyed_project_chain);
    each organization's handoff file and knowledge home, overlaps, chain heads and a
    closed organization (organization_homes); fewer than two organizations (inert);
  * the leak-risk homes as a class, by path only, with no path in any output, a failing
    instance-path library as exit 3, and the needle path anchored to --workspace-root
    (leak_risk, leak_risk_library_failure, leak_risk_follows_workspace_root); the anchored
    floor, under which the workspace's own list and roster stay leak-risk whatever the
    environment points the accessor at (leak_risk_anchored_floor), held to the commit hook's
    anchored read (leak_risk_floor_parity), read in its own call that inherits nothing from
    the caller, with a library answer of any other shape than two lines as exit 3
    (leak_risk_floor_independent);
  * symlinked and case-variant spellings (normalization); --org (org_value); usage,
    configuration and path errors (errors);
  * the composer seam: no second chain-head rule and no copied project rule
    (ac1_structural), strict mode (strict_a_to_d), project_portfolio equal to the
    composer's membership and add-organization's portfolio_of in six cells
    (s72_equality), and the composer's own non-strict output unchanged
    (composer_nonstrict_control, composer_self_test);
  * a new project's first PROJECT.md and a Strategic Initiative as payloads
    (new_project_payload, strategic_initiative_payload); the payload rule
    (payload_rule); an owned path against a carried key (owned_path_vs_carried_key);
    a portfolio's own output home (portfolio_home); a malformed Portfolio record read
    only when needed (malformed_portfolio_lazy);
  * one backup rule in two implementations (backup_parity: runs when
    core/deploy/lib-leak-risk-modes.sh exists, else prints a named SKIP, never a PASS);
  * a run over many paths (run_context_equality, R-CTX): inside a run_context block every
    path answers as it does outside one, each directory is listed once and each shared
    record read once, owned_paths is _owned_paths' answer, and nothing outlives the block;
  * stderr and JSON notices carry class tokens only (output_class_tokens_only);
  * the self-test in the deployed layout: no schema in either place fails ownership-table,
    the schema beside the resolver passes, and a repository-shaped copy is read first
    (deployed_layout_self_test);
  * the organization home (organization_home): the first owned_paths entry under the
    projects folder, in authored order, of the chain head, else of the newest predecessor
    that declares one, and none when every entry lies outside it (organization_home_rule);
    none with fewer than two organizations (organization_home_inert); and each refused home:
    in the platform repository, not resolving to its own organization, or covering the
    program configuration folder (organization_home_refusals). Each of these arms also runs
    planted copies of the resolver, one per clause, and fails when a copy still agrees.

Every tree is a temp dir outside the checkout; the suite adds no fixture file. Synthetic
values only. Every subprocess runs with PMO_*, CLAUDE_WORKSPACE_ROOT and CLAUDECODE removed
and sandboxed leak-risk paths set. Stdlib-only; Python 3.9 floor. Prints PASS <arm>,
SKIP <arm>: <why> or FAIL <arm>: <diagnostic>, and exits 1 on any failure. Run it directly:

    python3 core/deploy/tools/tests/test_resolve_path_organization.py
    python3 core/deploy/tools/tests/test_resolve_path_organization.py --leak-risk-lib <file>

The second form points backup_parity at another copy of the leak-risk library.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
REPO = TOOLS_DIR.parent.parent.parent
RESOLVER = TOOLS_DIR / "resolve-path-organization.py"
COMPOSER = TOOLS_DIR / "compose-portfolio.py"
ADD_ORG = TOOLS_DIR / "add-organization.py"
LEAK_RISK_LIB = REPO / "core" / "deploy" / "lib-leak-risk-modes.sh"
CODES = {0, 10, 11, 12, 13, 14, 15, 20, 2, 3}
FIXTURE_NAMES = ("org-a.md", "org-b.md", "portfolio-record.md", "PROJECT.md")

# The composer's _organization_select() output on the arm-B tree, captured with the
# composer as it stood before project_organization() was extracted from it.
ARM_B_BEFORE = (
    '{"None": [[], {"org_count": 2, "org_other": 2, "org_served": null, "org_state": null, '
    '"org_unassigned_projects": [], "org_unassigned_records": [], "org_unreadable": []}], '
    '"port-a": [["proj-x/04-PMO-Operations/proj-x_Rollup.md", '
    '"proj-y/04-PMO-Operations/proj-y_Rollup.md"], {"org_count": 2, "org_other": 0, '
    '"org_served": "org-a", "org_state": "active", "org_unassigned_projects": [], '
    '"org_unassigned_records": [], "org_unreadable": []}]}')


# --------------------------------------------------------------------------- #
# Trees and runs.
# --------------------------------------------------------------------------- #

def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def org(oid: str, state: str = "active", owned=(), supersedes=None) -> str:
    lines = ["---", "entity_type: Organization", f"organization_id: {oid}",
             f"lifecycle_state: {state}", f'organization_name: "Organization {oid[-1].upper()}"']
    if supersedes:
        lines.append(f"supersedes: {supersedes}")
    if owned:
        lines.append("owned_paths:")
        lines += [f'  - "{p}"' for p in owned]
    return "\n".join(lines + ["---", f"# {oid}", ""])


def rec(**kv) -> str:
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in kv.items()) + "---\n# record\n"


def portfolio(pid: str, key=None, state: str = "active") -> str:
    kv = {"entity_type": "Portfolio", "portfolio_id": pid, "lifecycle_state": state}
    if key:
        kv["owner_org_id"] = key
    return rec(**kv)


def project(pid: str, portfolio_id=None, key=None) -> str:
    kv = {"entity_type": "Project", "project_id": pid}
    if portfolio_id:
        kv["portfolio_id"] = portfolio_id
    if key:
        kv["owner_org_id"] = key
    return rec(**kv)


def rollup(pid: str, portfolio_id=None) -> str:
    kv = {"entity_type": "Project Rollup (composed)", "project_id": pid}
    if portfolio_id:
        kv["portfolio_id"] = portfolio_id
    kv.update({"last_published": "2026-07-15", "status": "green"})
    return rec(**kv)


def sandbox(tmp: Path, orgs=("org-a", "org-b")) -> tuple:
    """(ws, root): org-a owns work/org-a, org-b owns work/org-b; port-a keyed org-a,
    port-b keyed org-b; proj-b in port-b."""
    ws = (tmp / "ws").resolve()
    root = ws / "projects"
    root.mkdir(parents=True)
    for oid in orgs:
        write(root, f"_config/{oid}.md", org(oid, owned=(f"work/{oid}",)))
    write(root, "_config/port-a/portfolio-record.md", portfolio("port-a", "org-a"))
    write(root, "_config/port-b/portfolio-record.md", portfolio("port-b", "org-b"))
    write(root, "proj-b/PROJECT.md", project("proj-b", "port-b"))
    (ws / "inst").mkdir()
    return ws, root


def env_for(ws: Path, **extra) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("PMO_") and k not in ("CLAUDE_WORKSPACE_ROOT", "CLAUDECODE")}
    env["PMO_LOCALIZED_NEEDLES"] = str(ws / "inst" / "needles.txt")
    env["PMO_PEOPLE_ROSTER"] = str(ws / "inst" / "roster.yaml")
    for k, v in extra.items():
        if v is None:
            env.pop(k, None)
        else:
            env[k] = v
    return env


def run(ws: Path, root, *args, stdin=None, env=None, tool=RESOLVER) -> tuple:
    cmd = [sys.executable, str(tool)] + [str(a) for a in args]
    if root is not None:
        cmd += ["--root", str(root), "--workspace-root", str(ws)]
    proc = subprocess.run(cmd, capture_output=True, text=True, input=stdin,
                          env=env if env is not None else env_for(ws), timeout=120)
    return proc.returncode, proc.stdout, proc.stderr


def tsv(out: str) -> list:
    return out.rstrip("\n").split("\t")


ARMS = []


def arm(fn):
    ARMS.append(fn)
    return fn


def expect(problems: list, cond, msg: str) -> None:
    if not cond:
        problems.append(msg)


def check(p: list, ws: Path, root, dest, code: int, cls=None, oid=None, rung=None,
          reason=None, *more, label: str = "") -> list:
    rc, out, err = run(ws, root, dest, *more)
    fields = tsv(out)
    tag = label or str(dest)
    expect(p, rc == code, f"{tag}: exit {rc}, want {code} ({out.strip()} | {err.strip()})")
    if rc == code and len(fields) == 5:
        for want, got, name in ((cls, fields[0], "class"), (reason, fields[1], "reason"),
                                (oid, fields[2], "organization_id"), (rung, fields[4], "rung")):
            expect(p, want is None or got == want, f"{tag}: {name} {got!r}, want {want!r}")
    expect(p, rc in CODES, f"{tag}: exit {rc} is outside the resolver's code set")
    return fields


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------------- #
# Order, conflict, classes, homes, inert.
# --------------------------------------------------------------------------- #

@arm
def order(tmp: Path) -> list:
    """Each rung in turn decides; control: a plain workspace file is neutral at rung none."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_pmo/terms.md", rec(title="Terms", owner_org_id="org-a"))
    payload = write(tmp, "payload.md", rec(title="New page", owner_org_id="org-b"))
    write(ws, "README.md", "# workspace\n")
    check(p, ws, root, ws / "work/org-a/notes.md", 0, "resolved", "org-a", "owned-paths")
    check(p, ws, root, root / "proj-b/01-Governance/x.md", 0, "resolved", "org-b",
          "project-chain")
    check(p, ws, root, root / "_pmo/terms.md", 0, "resolved", "org-a",
          "destination-frontmatter")
    check(p, ws, root, root / "_pmo/new-page.md", 0, "resolved", "org-b",
          "payload-frontmatter", None, "--payload", payload)
    check(p, ws, root, ws / "README.md", 10, "neutral", "-", "none")
    return p


@arm
def conflict_owned_vs_chain(tmp: Path) -> list:
    """A destination inside org-a's owned_paths whose project chain names org-b: 14.
    Control: the same tree with an org-a chain gives 0."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_config/org-a.md", org("org-a", owned=("projects/home-a",)))
    write(root, "home-a/proj-c/PROJECT.md", project("proj-c", "port-b"))
    check(p, ws, root, root / "home-a/proj-c/notes.md", 14, "unreadable", "-",
          "owned-paths+project-chain", "conflicting")
    write(root, "home-a/proj-c/PROJECT.md", project("proj-c", "port-a"))
    check(p, ws, root, root / "home-a/proj-c/notes.md", 0, "resolved", "org-a",
          "owned-paths", label="control")
    return p


# Same-path precedence. The order arm gives each rung a path no earlier rung claims; these
# arms put two adjacent rungs on ONE path, so the rung that must win is the one asserted.
# Each pairs the contested path with a control on the same tree showing the losing rung
# does apply there. Where the two rungs name different heads, neither wins: the chain
# against a key the record carries is a conflict (chain_vs_carried_key). A project's own
# PROJECT.md key feeds the chain, so it is not such a key (own_project_record_key_is_chain_input).

@arm
def same_path_leak_risk_over_owned(tmp: Path) -> list:
    """The needle list inside a folder org-a owns is leak-risk (20), not org-a's. Control:
    another file in that folder resolves to org-a at rung owned-paths."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_config/org-a.md", org("org-a", owned=("work/org-a", "inst")))
    rc, out, err = run(ws, root, ws / "inst" / "needles.txt")
    expect(p, rc == 20 and tsv(out) == ["leak-risk", "needles", "-", "-", "leak-risk"],
           f"needle list in an owned folder: {rc} {out!r}")
    expect(p, str(ws / "inst") not in out + err, "needle list in an owned folder: path printed")
    check(p, ws, root, ws / "inst" / "notes.md", 0, "resolved", "org-a", "owned-paths",
          label="control: the folder is owned")
    return p


@arm
def same_path_leak_risk_over_chain(tmp: Path) -> list:
    """The needle list inside proj-b, whose chain names org-b, is leak-risk (20), not org-b's.
    Control: another file in proj-b resolves to org-b at rung project-chain."""
    p = []
    ws, root = sandbox(tmp)
    env = env_for(ws, PMO_LOCALIZED_NEEDLES=str(root / "proj-b" / "needles.txt"))
    rc, out, err = run(ws, root, root / "proj-b" / "needles.txt", env=env)
    expect(p, rc == 20 and tsv(out) == ["leak-risk", "needles", "-", "-", "leak-risk"],
           f"needle list in a project: {rc} {out!r}")
    expect(p, str(root / "proj-b") not in out + err, "needle list in a project: path printed")
    rc, out, err = run(ws, root, root / "proj-b" / "x.md", env=env)
    expect(p, rc == 0 and tsv(out) == ["resolved", "-", "org-b", "active", "project-chain"],
           f"control: the project's chain names org-b: {rc} {out!r} {err.strip()!r}")
    return p


@arm
def same_path_owned_over_unkeyed_chain(tmp: Path) -> list:
    """An unkeyed project inside a folder org-a owns resolves to org-a at rung owned-paths,
    not unassigned. Control: the same unkeyed project outside every owned folder is
    unassigned (11) at rung project-chain, so its chain is the unkeyed one. The owner still
    meets a carried key there, on both halves: a Person keyed org-b in proj-u is unreadable
    conflicting at owned-paths+frontmatter (14), and so is a new file whose payload is keyed
    org-b. Controls: a Person keyed org-a, and the same new file with a payload keyed org-a,
    resolve to org-a at owned-paths."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_config/org-a.md", org("org-a", owned=("work/org-a", "projects/home-a")))
    write(root, "home-a/proj-u/PROJECT.md", project("proj-u"))
    write(root, "proj-u/PROJECT.md", project("proj-u"))
    check(p, ws, root, root / "home-a/proj-u/x.md", 0, "resolved", "org-a", "owned-paths",
          label="unkeyed project in an owned folder")
    check(p, ws, root, root / "proj-u/x.md", 11, "unassigned", "-", "project-chain",
          label="control: the same project outside it")
    write(root, "home-a/proj-u/people/b.md", rec(entity_type="Person", person_id="person-b-006",
                                                 owner_org_id="org-b"))
    check(p, ws, root, root / "home-a/proj-u/people/b.md", 14, "unreadable", "-",
          "owned-paths+frontmatter", "conflicting",
          label="a Person keyed org-b in the unkeyed project in an owned folder")
    write(root, "home-a/proj-u/people/a.md", rec(entity_type="Person", person_id="person-a-006",
                                                 owner_org_id="org-a"))
    check(p, ws, root, root / "home-a/proj-u/people/a.md", 0, "resolved", "org-a",
          "owned-paths", label="control: a Person keyed org-a there")
    new = root / "home-a/proj-u/people/new.md"
    pay_b = write(tmp, "pay-u-b.md", rec(entity_type="Person", person_id="person-b-007",
                                         owner_org_id="org-b"))
    check(p, ws, root, new, 14, "unreadable", "-", "owned-paths+frontmatter", "conflicting",
          "--payload", pay_b, label="a new file in the unkeyed project, payload keyed org-b")
    pay_a = write(tmp, "pay-u-a.md", rec(entity_type="Person", person_id="person-a-007",
                                         owner_org_id="org-a"))
    check(p, ws, root, new, 0, "resolved", "org-a", "owned-paths", "-", "--payload", pay_a,
          label="control: the same new file, payload keyed org-a")
    expect(p, not new.exists(), "the new file was written to disk; it must stay a payload only")
    return p


@arm
def same_path_unreadable_chain_over_owned(tmp: Path) -> list:
    """A project inside a folder org-a owns whose portfolio_id is polluted is unreadable
    polluted (12) at rung project-chain, reported over owned_paths. Control: the same project
    with a clean portfolio_id resolves to org-a at rung owned-paths."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_config/org-a.md", org("org-a", owned=("work/org-a", "projects/home-a")))
    write(root, "home-a/proj-p/PROJECT.md", project("proj-p", "port-a # moved"))
    check(p, ws, root, root / "home-a/proj-p/x.md", 12, "unreadable", "-", "project-chain",
          "polluted", label="polluted project in an owned folder")
    write(root, "home-a/proj-p/PROJECT.md", project("proj-p", "port-a"))
    check(p, ws, root, root / "home-a/proj-p/x.md", 0, "resolved", "org-a", "owned-paths",
          label="control: the chain reads")
    return p


@arm
def chain_vs_carried_key(tmp: Path) -> list:
    """A key the record carries never yields silently to the project chain. Inside proj-b,
    whose chain names org-b, with no owned folder: a Person keyed org-a is unreadable
    conflicting (14) at rung project-chain+frontmatter, and so is a new file whose payload
    is keyed org-a. Controls: the same Person keyed org-b, and with no key, resolve to org-b
    at rung project-chain."""
    p = []
    ws, root = sandbox(tmp)
    person = "proj-b/people/p.md"
    write(root, person, rec(entity_type="Person", person_id="person-a-001",
                            owner_org_id="org-a"))
    check(p, ws, root, root / person, 14, "unreadable", "-", "project-chain+frontmatter",
          "conflicting", label="record keyed org-a in an org-b project")
    payload = write(tmp, "pay-a.md", rec(entity_type="Person", person_id="person-a-002",
                                         owner_org_id="org-a"))
    check(p, ws, root, root / "proj-b/people/new.md", 14, "unreadable", "-",
          "project-chain+frontmatter", "conflicting", "--payload", payload,
          label="payload keyed org-a in an org-b project")
    write(root, person, rec(entity_type="Person", person_id="person-a-001",
                            owner_org_id="org-b"))
    check(p, ws, root, root / person, 0, "resolved", "org-b", "project-chain",
          label="control: keyed org-b")
    write(root, person, rec(entity_type="Person", person_id="person-a-001"))
    check(p, ws, root, root / person, 0, "resolved", "org-b", "project-chain",
          label="control: no key")
    return p


@arm
def own_project_record_key_is_chain_input(tmp: Path) -> list:
    """A project's own PROJECT.md key is an input to the project chain, not a key the record
    carries. proj-b's portfolio is keyed org-b and no folder is owned: its PROJECT.md keyed
    org-a resolves to org-b at rung project-chain, and so does a payload keyed org-a written
    to it. Controls keep the carried-key check alive in the same project: a Person keyed
    org-a is still unreadable conflicting (14), and a plain file resolves to org-b."""
    p = []
    ws, root = sandbox(tmp)
    prj = root / "proj-b/PROJECT.md"
    write(root, "proj-b/PROJECT.md", project("proj-b", "port-b", key="org-a"))
    check(p, ws, root, prj, 0, "resolved", "org-b", "project-chain",
          label="PROJECT.md keyed org-a under a portfolio keyed org-b")
    write(root, "proj-b/PROJECT.md", project("proj-b", "port-b"))
    payload = write(tmp, "pay-prj.md", project("proj-b", "port-b", key="org-a"))
    check(p, ws, root, prj, 0, "resolved", "org-b", "project-chain", "-",
          "--payload", payload, label="payload keyed org-a for the project's PROJECT.md")
    write(root, "proj-b/PROJECT.md", project("proj-b", "port-b", key="org-a"))
    person = "proj-b/people/p.md"
    write(root, person, rec(entity_type="Person", person_id="person-a-003",
                            owner_org_id="org-a"))
    check(p, ws, root, root / person, 14, "unreadable", "-", "project-chain+frontmatter",
          "conflicting", label="control: a Person keyed org-a in that project")
    plain = write(root, "proj-b/notes/n.md", "# notes\n")
    check(p, ws, root, plain, 0, "resolved", "org-b", "project-chain",
          label="control: a plain file in that project")
    return p


@arm
def own_project_record_key_is_chain_input_owned(tmp: Path) -> list:
    """The same on the owned-folder branch: proj-h sits in a folder org-a owns and its
    portfolio is keyed org-a, so the chain agrees with owned_paths. Its PROJECT.md keyed
    org-b resolves to org-a at rung owned-paths, and so does a payload keyed org-b written to
    it. Controls keep the owned_paths carried-key check alive in the same project: a Person
    keyed org-b is still unreadable conflicting (14), and a plain file resolves to org-a.
    Its payload half too: a new file there whose payload is keyed org-b is unreadable
    conflicting at owned-paths+frontmatter (14), and the same file with a payload keyed org-a
    resolves to org-a at owned-paths. The exemption never reaches a disagreement: proj-d's own PROJECT.md, in the same owned
    folder under a portfolio keyed org-b, is unreadable conflicting at
    owned-paths+project-chain (14), as conflict_owned_vs_chain asserts for a notes file."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_config/org-a.md", org("org-a", owned=("work/org-a", "projects/home-a")))
    prj = root / "home-a/proj-h/PROJECT.md"
    write(root, "home-a/proj-h/PROJECT.md", project("proj-h", "port-a", key="org-b"))
    check(p, ws, root, prj, 0, "resolved", "org-a", "owned-paths",
          label="owned PROJECT.md keyed org-b under a portfolio keyed org-a")
    write(root, "home-a/proj-h/PROJECT.md", project("proj-h", "port-a"))
    payload = write(tmp, "pay-prj-h.md", project("proj-h", "port-a", key="org-b"))
    check(p, ws, root, prj, 0, "resolved", "org-a", "owned-paths", "-",
          "--payload", payload, label="payload keyed org-b for the owned project's PROJECT.md")
    write(root, "home-a/proj-h/PROJECT.md", project("proj-h", "port-a", key="org-b"))
    person = "home-a/proj-h/people/p.md"
    write(root, person, rec(entity_type="Person", person_id="person-b-004",
                            owner_org_id="org-b"))
    check(p, ws, root, root / person, 14, "unreadable", "-", "owned-paths+frontmatter",
          "conflicting", label="control: a Person keyed org-b in that owned project")
    plain = write(root, "home-a/proj-h/notes/n.md", "# notes\n")
    check(p, ws, root, plain, 0, "resolved", "org-a", "owned-paths",
          label="control: a plain file in that owned project")
    new = root / "home-a/proj-h/people/new.md"
    pay_b = write(tmp, "pay-h-b.md", rec(entity_type="Person", person_id="person-b-005",
                                         owner_org_id="org-b"))
    check(p, ws, root, new, 14, "unreadable", "-", "owned-paths+frontmatter", "conflicting",
          "--payload", pay_b, label="a new file in that owned project, payload keyed org-b")
    pay_a = write(tmp, "pay-h-a.md", rec(entity_type="Person", person_id="person-a-005",
                                         owner_org_id="org-a"))
    check(p, ws, root, new, 0, "resolved", "org-a", "owned-paths", "-", "--payload", pay_a,
          label="control: the same new file, payload keyed org-a")
    expect(p, not new.exists(), "the new file was written to disk; it must stay a payload only")
    write(root, "home-a/proj-d/PROJECT.md", project("proj-d", "port-b", key="org-b"))
    check(p, ws, root, root / "home-a/proj-d/PROJECT.md", 14, "unreadable", "-",
          "owned-paths+project-chain", "conflicting",
          label="owned folder org-a, chain org-b: proj-d's own PROJECT.md")
    return p


@arm
def classes(tmp: Path) -> list:
    """One fixture per class and code; unkeyed at two organizations is unassigned."""
    p = []
    ws, root = sandbox(tmp)
    planted = {
        "_pmo/people/unkeyed.md": (rec(entity_type="Person", person_id="person-a-001"),
                                   11, "unassigned", None),
        "_pmo/people/polluted.md": (rec(entity_type="Person", owner_org_id="org-a # note"),
                                    12, "unreadable", "polluted"),
        "_pmo/people/ghost.md": (rec(entity_type="Person", owner_org_id="org-ghost"),
                                 13, "unreadable", "unresolved"),
        "_pmo/people/neutral.md": (rec(entity_type="Person", owner_org_id="neutral"),
                                   15, "unreadable", "neutral"),
        "_pmo/terms-neutral.md": (rec(title="Terms", owner_org_id="neutral"),
                                  10, "neutral", None),
        "_pmo/terms-unkeyed.md": (rec(title="Terms"), 11, "unassigned", None),
        "loose/raid.md": (rec(entity_type="RAID Item", project_id="proj-z"),
                          11, "unassigned", "anchor-not-located"),
        "loose/dependency.md": (rec(entity_type="Cross-Project Dependency"),
                                11, "unassigned", "inherited-reference"),
    }
    for rel, (text, *_w) in planted.items():
        write(root, rel, text)
    for rel, (_t, code, cls, reason) in planted.items():
        check(p, ws, root, root / rel, code, cls, None, None, reason)
    check(p, ws, root, root / "_pmo/not-yet.md", 11, "unassigned", label="absent _pmo page")
    write(root, "_config/port-c/one.md", portfolio("port-c", "org-a"))
    write(root, "_config/port-c/two.md", portfolio("port-c", "org-b"))
    write(root, "proj-c/PROJECT.md", project("proj-c", "port-c"))
    check(p, ws, root, root / "proj-c/x.md", 14, "unreadable", None, "project-chain",
          "conflicting", label="portfolio keyed apart")
    payload = write(tmp, "pay.md", rec(title="Terms", owner_org_id="org-b"))
    write(root, "_pmo/terms-a.md", rec(title="Terms", owner_org_id="org-a"))
    check(p, ws, root, root / "_pmo/terms-a.md", 14, "unreadable", None, None,
          "payload-key-differs", "--payload", payload, label="payload differs")
    # control: the unkeyed Person at one organization belongs to it
    ws1, root1 = sandbox(tmp / "one", orgs=("org-a",))
    write(root1, "_pmo/people/unkeyed.md", rec(entity_type="Person", person_id="person-a-001"))
    check(p, ws1, root1, root1 / "_pmo/people/unkeyed.md", 0, "resolved", "org-a", "inert",
          label="control: one organization")
    return p


@arm
def unkeyed_project_chain(tmp: Path) -> list:
    """Unassigned, never neutral, at the project-chain rung: a project outside every owned
    folder that names no portfolio, beside two active portfolios, at two organizations is
    unassigned (11) at rung project-chain, in TSV and in --json. Control: the same tree at
    one organization resolves to it, rung inert."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "proj-u/PROJECT.md", project("proj-u"))
    check(p, ws, root, root / "proj-u/x.md", 11, "unassigned", "-", "project-chain")
    rc, out, _e = run(ws, root, root / "proj-u/x.md", "--json")
    data = json.loads(out) if rc == 11 else {}
    expect(p, data.get("class") == "unassigned" and data.get("rung") == "project-chain"
           and data.get("organization_id") is None and data.get("organization_count") == 2,
           f"unkeyed project --json: {rc} {out!r}")
    ws1, root1 = sandbox(tmp / "one", orgs=("org-a",))
    write(root1, "proj-u/PROJECT.md", project("proj-u"))
    check(p, ws1, root1, root1 / "proj-u/x.md", 0, "resolved", "org-a", "inert",
          label="control: one organization")
    return p


@arm
def organization_homes(tmp: Path) -> list:
    """Each organization's handoff file and knowledge home, overlaps, chain heads, closed.
    A carried key is compared by its chain head (W2-A6): a Person keyed org-a under org-a's
    path, once org-c supersedes org-a, resolves to org-c; control: keyed org-b there is 14."""
    p = []
    ws, root = sandbox(tmp)
    for oid in ("org-a", "org-b"):
        write(ws, f"work/{oid}/HANDOFF.md", "# handoff\n")
        (ws / f"work/{oid}/knowledge").mkdir(parents=True)
        check(p, ws, root, ws / f"work/{oid}/HANDOFF.md", 0, "resolved", oid, "owned-paths")
        check(p, ws, root, ws / f"work/{oid}/knowledge", 0, "resolved", oid, "owned-paths")
    write(root, "_config/org-b.md", org("org-b", owned=("work/org-b", "work/org-a/shared")))
    check(p, ws, root, ws / "work/org-a/shared/x.md", 14, "unreadable", None, "owned-paths",
          "conflicting", label="overlap across heads")
    write(root, "_config/org-b.md", org("org-b", owned=("work/org-b",)))
    write(root, "_config/org-c.md", org("org-c", owned=("work/org-a/next",), supersedes="org-a"))
    check(p, ws, root, ws / "work/org-a/next/x.md", 0, "resolved", "org-c", "owned-paths",
          label="overlap inside one chain")
    check(p, ws, root, ws / "work/org-a/x.md", 0, "resolved", "org-c", "owned-paths",
          label="superseded organization's path")
    write(ws, "work/org-a/people/old.md", rec(entity_type="Person", owner_org_id="org-a"))
    check(p, ws, root, ws / "work/org-a/people/old.md", 0, "resolved", "org-c", "owned-paths",
          label="a key naming the superseded organization is compared by its head")
    write(ws, "work/org-a/people/b.md", rec(entity_type="Person", owner_org_id="org-b"))
    check(p, ws, root, ws / "work/org-a/people/b.md", 14, "unreadable", "-",
          "owned-paths+frontmatter", "conflicting",
          label="control: a key naming another head there")
    write(root, "_config/org-b.md", org("org-b", state="closed", owned=("work/org-b",)))
    fields = check(p, ws, root, ws / "work/org-b/x.md", 0, "resolved", "org-b", "owned-paths",
                   label="closed organization")
    expect(p, len(fields) == 5 and fields[3] == "closed", f"closed: field 4 is {fields}")
    return p


# The organization home. The function is a binding, not a CLI answer, so these arms load
# the resolver by path; `planted` is a copy with one clause changed, which must disagree.

def _home_module(tmp: Path, *edit):
    """The resolver as a module: the real file, or a copy laid out as the tools folder is,
    with `edit` = (old, new) applied. A planted edit whose anchor is gone fails the arm."""
    if not edit:
        return load("_test_home_resolver", RESOLVER)
    n = len(list(tmp.glob("planted-*")))
    tools = tmp / f"planted-{n}" / "deploy" / "tools"
    tools.mkdir(parents=True)
    for src in (RESOLVER, COMPOSER, TOOLS_DIR / "_frontmatter.py"):
        shutil.copy2(src, tools / src.name)
    shutil.copy2(INSTANCE_LIB, tools.parent / INSTANCE_LIB.name)
    text = RESOLVER.read_text(encoding="utf-8")
    if text.count(edit[0]) != 1:
        raise AssertionError(f"planted edit: {text.count(edit[0])} matches for {edit[0]!r}")
    (tools / RESOLVER.name).write_text(text.replace(edit[0], edit[1]), encoding="utf-8")
    return load(f"_test_home_resolver_planted_{tmp.name}_{n}", tools / RESOLVER.name)


def _home(mod, ws: Path, root: Path, oid: str) -> str:
    """The home relative to the workspace, `none`, or `refused <class> [<why>]`."""
    try:
        got = mod.organization_home(oid, root=root, workspace_root=ws, leak_risk={
            "needles": ws / "inst" / "needles.txt", "roster": ws / "inst" / "roster.yaml"})
    except mod.ResolverConfigError as exc:
        return "refused " + " ".join(str(a) for a in exc.args)
    return "none" if got is None else got.relative_to(ws).as_posix()


def _home_cells(p: list, tmp: Path, cells: list, planted: list) -> None:
    """`cells` is [(label, ws, root, organization_id, want)], judged with the real resolver;
    `planted` is [(label, (old, new))]: each copy must miss the cell its label names."""
    mod = _home_module(tmp)
    for label, ws, root, oid, want in cells:
        got = _home(mod, ws, root, oid)
        expect(p, got == want, f"{label}: {got!r}, want {want!r}")
    for label, edit in planted:
        bad = _home_module(tmp, *edit)
        hit = [c for c in cells if c[0] == label]
        expect(p, len(hit) == 1, f"planted copy names no cell: {label}")
        for _l, ws, root, oid, want in hit:
            expect(p, _home(bad, ws, root, oid) != want,
                   f"sensitivity: a planted copy still answers {want!r} for {label}")


@arm
def organization_home_rule(tmp: Path) -> list:
    """The first entry under projects/, in authored order; the chain head before any
    predecessor, the newest predecessor before an older one; an entry outside projects/
    yields no home; an entry linked out of projects/ is outside it."""
    p, cells = [], []

    def tree(name: str, records: dict) -> tuple:
        ws, root = sandbox(tmp / name, orgs=())
        write(root, "_config/org-b.md", org("org-b", owned=("projects/org-b",)))
        for oid, kw in records.items():
            write(root, f"_config/{oid}.md", org(oid, **kw))
        return ws, root

    ws, root = tree("first", {"org-a": {"owned": ("work/org-a", "projects/zeta-a",
                                                  "projects/alpha-a")}})
    cells.append(("first entry under projects", ws, root, "org-a", "projects/zeta-a"))
    ws, root = tree("outside", {"org-a": {"owned": ("work/org-a",)}})
    cells.append(("only an entry outside projects", ws, root, "org-a", "none"))
    cells.append(("control: the other organization", ws, root, "org-b", "projects/org-b"))
    ws, root = tree("undeclared", {"org-a": {}})
    cells.append(("no owned_paths", ws, root, "org-a", "none"))
    chain = {"org-c": {"owned": ("projects/old-c",), "state": "archived"},
             "org-d": {"owned": ("projects/new-d",), "supersedes": "org-c",
                       "state": "archived"},
             "org-a": {"owned": ("work/org-a",), "supersedes": "org-d"}}
    ws, root = tree("chain", chain)
    cells.append(("head has none under projects: the newest predecessor", ws, root, "org-a",
                  "projects/new-d"))
    cells.append(("a superseded id answers for its chain", ws, root, "org-c",
                  "projects/new-d"))
    chain = dict(chain, **{"org-a": {"owned": ("projects/head-a",), "supersedes": "org-d"}})
    ws, root = tree("head", chain)
    cells.append(("the head before a predecessor", ws, root, "org-a", "projects/head-a"))
    chain["org-d"] = {"supersedes": "org-c", "state": "archived"}
    chain["org-a"] = {"supersedes": "org-d"}
    ws, root = tree("oldest", chain)
    cells.append(("only the oldest declares one", ws, root, "org-a", "projects/old-c"))
    ws, root = tree("linked", {"org-a": {"owned": ("projects/link-a",)}})
    (ws / "elsewhere").mkdir()
    (root / "link-a").symlink_to(ws / "elsewhere", target_is_directory=True)
    cells.append(("an entry linked out of projects", ws, root, "org-a", "none"))
    cells.append(("an id no record carries", ws, root, "org-x", "refused usage"))
    ws, root = tree("malformed", {"org-a": {"owned": ("projects/../x",)}})
    cells.append(("a malformed owned_paths", ws, root, "org-a", "refused owned-paths"))
    _home_cells(p, tmp, cells, [
        ("first entry under projects", ("home = under[0]", "home = sorted(under)[0]")),
        ("only an entry outside projects",
         ("under = [f for f in folders if _contains(root, f, ci)]", "under = folders")),
        ("only the oldest declares one", ("cur = orgs[cur][2]", "cur = None")),
        ("a superseded id answers for its chain",
         ("owner = cur = heads[organization_id]", "owner = cur = organization_id")),
    ])
    return p


@arm
def organization_home_inert(tmp: Path) -> list:
    """No organization home exists with fewer than two organizations, whatever the record
    declares; a chain counts once. Control: a second organization gives the same record its
    home."""
    p = []
    ws0, root0 = sandbox(tmp / "none", orgs=())
    ws1, root1 = sandbox(tmp / "one", orgs=())
    write(root1, "_config/org-a.md", org("org-a", owned=("projects/org-a",)))
    ws2, root2 = sandbox(tmp / "chain", orgs=())
    write(root2, "_config/org-c.md", org("org-c", state="archived"))
    write(root2, "_config/org-a.md", org("org-a", owned=("projects/org-a",),
                                         supersedes="org-c"))
    ws3, root3 = sandbox(tmp / "two", orgs=())
    write(root3, "_config/org-a.md", org("org-a", owned=("projects/org-a",)))
    write(root3, "_config/org-b.md", org("org-b"))
    _home_cells(p, tmp, [("no organization", ws0, root0, "org-a", "none"),
                         ("one organization", ws1, root1, "org-a", "none"),
                         ("one chain of two records", ws2, root2, "org-a", "none"),
                         ("control: two organizations", ws3, root3, "org-a", "projects/org-a")],
                [("one organization", ("if count <= 1:                    # no home",
                                       "if count < 1:                     # no home")),
                 ("one chain of two records",
                  ("if count <= 1:                    # no home",
                   "if len(orgs) <= 1:                # no home"))])
    return p


@arm
def organization_home_refusals(tmp: Path) -> list:
    """Three refusals, each beside a control that is admitted: a home in the platform
    repository; one that does not resolve at rung owned-paths to its own organization; and
    an entry equal to or containing the program configuration folder, wherever it stands in
    the record. A folder inside the configuration folder is not refused. The repository rule
    agrees with the migration harness's own on this checkout."""
    p, cells = [], []

    def tree(ws_parent: Path, a=("projects/org-a",), b=("projects/org-b",)) -> tuple:
        ws, root = sandbox(ws_parent, orgs=())
        write(root, "_config/org-a.md", org("org-a", owned=a))
        write(root, "_config/org-b.md", org("org-b", owned=b))
        return ws, root

    write(tmp / "repo", "core/deploy/tools/" + RESOLVER.name, "# the repository's own copy\n")
    ws, root = tree(tmp / "repo")
    cells.append(("in the platform repository", ws, root, "org-a",
                  "refused organization-home platform-repository"))
    ws, root = tree(tmp / "plain")
    cells.append(("control: a home of its own", ws, root, "org-a", "projects/org-a"))
    ws, root = tree(tmp / "shared", b=("projects/org-a",))
    cells.append(("another organization owns it too", ws, root, "org-a",
                  "refused organization-home not-own"))
    ws, root = tree(tmp / "chain-differs", a=("projects/proj-b/area",))
    cells.append(("in a project of another organization", ws, root, "org-a",
                  "refused organization-home not-own"))
    for label, owned in (("the configuration folder", ("projects/_config",)),
                         ("the projects folder", ("projects",)),
                         ("a covering entry after the home", ("projects/org-a", "projects")),
                         ("the workspace", ("projects/org-a", "."))):
        ws, root = tree(tmp / label.replace(" ", "-"), a=owned)
        cells.append((label, ws, root, "org-a", "refused organization-home program-config"))
    ws, root = tree(tmp / "inside-config", a=("projects/_config/org-a",))
    cells.append(("control: inside the configuration folder", ws, root, "org-a",
                  "projects/_config/org-a"))
    _home_cells(p, tmp, cells, [
        ("in the platform repository", ("if _in_platform_repository(home):", "if False:")),
        ("another organization owns it too",
         ('if (res.cls, res.rung, res.organization_id) != ("resolved", "owned-paths", owner):',
          "if False:")),
        ("the configuration folder",
         ("if any(_contains(f, config, ci) for f in folders):", "if False:")),
        ("a covering entry after the home",
         ("if any(_contains(f, config, ci) for f in folders):",
          "if any(_contains(f, config, ci) for f in folders[:1]):")),
        ("control: inside the configuration folder",
         ("if any(_contains(f, config, ci) for f in folders):",
          "if any(_contains(config, f, ci) or _contains(f, config, ci) for f in folders):")),
    ])
    mod, harness = _home_module(tmp), load("_test_home_harness", TOOLS_DIR / "migration-harness.py")
    for path, want in ((REPO / "projects" / "org-a", True), (tmp / "plain", False)):
        got = (mod._in_platform_repository(path), harness.in_platform_repository(path))
        expect(p, got == (want, want), f"repository rule: (resolver, harness) = {got}, "
                                       f"want {want} for both")
    return p


@arm
def inert(tmp: Path) -> list:
    """Fewer than two organizations: inert, told apart by organization_count and rung."""
    p = []
    ws0 = (tmp / "zero").resolve()
    (ws0 / "projects").mkdir(parents=True)
    (ws0 / "inst").mkdir()
    check(p, ws0, ws0 / "projects", ws0 / "x.md", 10, "neutral", "-", "inert",
          label="zero organizations")
    ws1, root1 = sandbox(tmp / "one", orgs=("org-a",))
    write(root1, "_config/org-a.md", org("org-a", state="closed"))
    rc, out, _e = run(ws1, root1, ws1 / "x.md")
    expect(p, rc == 0 and tsv(out) == ["resolved", "-", "org-a", "-", "inert"],
           f"one closed organization: {rc} {out!r}")
    rc, out, _e = run(ws1, root1, ws1 / "x.md", "--json")
    data = json.loads(out) if rc == 0 else {}
    expect(p, data.get("organization_count") == 1 and data.get("rung") == "inert"
           and data.get("lifecycle_state") is None, f"one organization --json: {out!r}")
    wsm = (tmp / "malformed").resolve()
    write(wsm / "projects", "_config/org-x.md", rec(entity_type="Organization",
                                                    organization_id="neutral",
                                                    lifecycle_state="active"))
    (wsm / "inst").mkdir()
    rc, out, err = run(wsm, wsm / "projects", wsm / "x.md", "--json")
    data = json.loads(out) if rc == 10 else {}
    expect(p, rc == 10 and data.get("rung") == "inert"
           and data.get("notices") == ["defective-organization-record"],
           f"lone malformed record: {rc} {out!r}")
    expect(p, err.strip() == "RESOLVER-NOTICE class=defective-organization-record",
           f"lone malformed record: stderr {err!r}")
    return p


# --------------------------------------------------------------------------- #
# Leak-risk.
# --------------------------------------------------------------------------- #

@arm
def leak_risk(tmp: Path) -> list:
    """The needle list, the roster and their backups are class leak-risk (20), by path
    only, at every organization count; their paths appear in no output."""
    p = []
    ws, root = sandbox(tmp)
    inst = ws / "inst"
    want = {"needles.txt": "needles", "needles.txt.bak.20260101T000000Z": "needles-backup",
            ".needles.txt": "needles-backup", ".needles.txt.tmp-1": "needles-backup",
            "roster.yaml": "roster", "roster.yaml.bak.20260101T000000Z": "roster-backup"}
    for name, member in want.items():
        rc, out, err = run(ws, root, inst / name)
        expect(p, rc == 20 and tsv(out) == ["leak-risk", member, "-", "-", "leak-risk"],
               f"{name}: {rc} {out!r}")
        expect(p, str(inst) not in out + err and name not in out + err,
               f"{name}: a leak-risk path is printed")
    for name in ("needles.txtx", "xneedles.txt", "roster.yml"):
        rc, out, _e = run(ws, root, inst / name)
        expect(p, rc == 10, f"control {name}: {rc} {out!r}")
    ws1, root1 = sandbox(tmp / "one", orgs=("org-a",))
    rc, _o, _e = run(ws1, root1, ws1 / "inst" / "roster.yaml")
    expect(p, rc == 20, f"roster at one organization: {rc}")
    return p


@arm
def leak_risk_library_failure(tmp: Path) -> list:
    """A failing or missing instance-path library is exit 3, never a fall-through; the
    library is found as the tools folder's parent. Control: a working stub resolves."""
    p = []
    ws, root = sandbox(tmp)
    copy = tmp / "copy"
    tools = copy / "tools"
    tools.mkdir(parents=True)
    for name in ("resolve-path-organization.py", "compose-portfolio.py", "_frontmatter.py"):
        shutil.copy2(TOOLS_DIR / name, tools / name)
    tool = tools / "resolve-path-organization.py"
    stubs = {
        "missing": None,
        "exits non-zero": "exit 1\n",
        "prints an empty line": "pmo_instance_path_for() { printf '%s\\n' \"$1/i\"; }\n"
                                "pmo_localized_needles() { printf '\\n'; }\n"
                                "pmo_people_roster_for() { printf '\\n'; }\n",
    }
    for label, body in stubs.items():
        lib = copy / "lib-instance-path.sh"
        if lib.exists():
            lib.unlink()
        if body is not None:
            lib.write_text(body)
        rc, out, err = run(ws, root, ws / "README.md", tool=tool)
        expect(p, rc == 3 and out == "" and err.strip() == "RESOLVER-ERROR class=leak-risk-lib",
               f"{label}: {rc} {out!r} {err!r}")
    (copy / "lib-instance-path.sh").write_text(
        "pmo_instance_path_for() { printf '%s\\n' \"$1/i\"; }\n"
        "pmo_localized_needles() { printf '%s\\n' \"$PMO_INSTANCE_PATH/n.txt\"; }\n"
        "pmo_people_roster_for() { printf '%s\\n' \"$1/i/r.yaml\"; }\n")
    rc, out, _e = run(ws, root, ws / "README.md", tool=tool)
    expect(p, rc == 10, f"control: a working library: {rc} {out!r}")
    rc, out, _e = run(ws, root, ws / "i" / "n.txt", tool=tool,
                      env=env_for(ws, PMO_LOCALIZED_NEEDLES=None, PMO_PEOPLE_ROSTER=None))
    expect(p, rc == 20, f"control: the stub's needle path: {rc} {out!r}")
    return p


@arm
def leak_risk_follows_workspace_root(tmp: Path) -> list:
    """With PMO_LOCALIZED_NEEDLES, PMO_INSTANCE_PATH and PMO_PEOPLE_ROSTER unset and
    CLAUDE_WORKSPACE_ROOT pointing at a second sandbox, the needle rung follows
    --workspace-root. And a --root outside --workspace-root is exit 2."""
    p = []
    ws, root = sandbox(tmp)
    other = (tmp / "other").resolve()
    other.mkdir()
    env = env_for(ws, PMO_LOCALIZED_NEEDLES=None, PMO_PEOPLE_ROSTER=None,
                  CLAUDE_WORKSPACE_ROOT=str(other))
    leaf = "pmo-instance/localized-context-needles.txt"
    rc, out, _e = run(ws, root, ws / leaf, env=env)
    expect(p, rc == 20 and tsv(out)[1] == "needles", f"--workspace-root needles: {rc} {out!r}")
    rc, out, _e = run(ws, root, other / leaf, env=env)
    expect(p, rc == 10, f"sensitivity: CLAUDE_WORKSPACE_ROOT's needles: {rc} {out!r}")
    rc, out, _e = run(ws, root, ws / "pmo-instance/people-roster.yaml", env=env)
    expect(p, rc == 20 and tsv(out)[1] == "roster", f"--workspace-root roster: {rc} {out!r}")
    outside = (tmp / "elsewhere").resolve()
    outside.mkdir()
    rc, out, err = run(ws, None, ws / "x.md", "--root", outside, "--workspace-root", ws)
    expect(p, rc == 2 and err.strip() == "RESOLVER-ERROR class=usage",
           f"--root outside --workspace-root: {rc} {err!r}")
    return p


@arm
def leak_risk_anchored_floor(tmp: Path) -> list:
    """The anchored floor: the workspace's own needle list and roster, and a backup of the
    list, are leak-risk (20) whatever the caller's environment points the accessor at. An
    override adds a path to the rung and never removes the anchored one. The suite's default
    environment carries both overrides, pointed at the sandbox's inst/ folder. Controls: the
    override's own path still reads leak-risk, and a neighbouring file reads neutral."""
    p = []
    ws, root = sandbox(tmp)
    home = ws / "pmo-instance"
    want = {"localized-context-needles.txt": "needles",
            "localized-context-needles.txt.bak.20260101T000000Z": "needles-backup",
            "people-roster.yaml": "roster"}
    for name, member in want.items():
        rc, out, err = run(ws, root, home / name)
        expect(p, rc == 20 and tsv(out) == ["leak-risk", member, "-", "-", "leak-risk"],
               f"the workspace's own {member}: {rc} {out!r}")
        expect(p, str(home) not in out + err, f"the workspace's own {member}: a path is printed")
    rc, out, _e = run(ws, root, ws / "inst" / "needles.txt")
    expect(p, rc == 20 and tsv(out)[1] == "needles", f"control: the override's path: {rc} {out!r}")
    rc, out, _e = run(ws, root, home / "notes.md")
    expect(p, rc == 10, f"control: a neighbouring file: {rc} {out!r}")
    return p


HOOK = REPO / "core" / "hooks" / "git-pre-commit-pii.sh"
_HOOK_FN_RE = re.compile(r"^_pii_anchored\(\) \{\n(.*?)^\}", re.MULTILINE | re.DOTALL)
_UNSET_RE = re.compile(r"\(\s*unset\s+([A-Za-z_][A-Za-z0-9_ ]*)$", re.MULTILINE)
_HOME_RE = re.compile(r"\bHOME=([^;\s)]+)")


def _floor_shape(text: str) -> tuple:
    """(the names the first `( unset ...` subshell in `text` clears, the HOME pin after it),
    or (set(), None) when there is no such subshell."""
    m = _UNSET_RE.search(text)
    if not m:
        return set(), None
    pin = _HOME_RE.search(text, m.end())
    return set(m.group(1).split()), (pin.group(1) if pin else None)


def _floor_problems(env, hook_unset: set, hook_home, ws: Path) -> list:
    """What keeps the floor's call environment from matching the hook's anchored read: an
    input the hook clears is present, HOME is pinned elsewhere, or the workspace root is not
    --workspace-root."""
    if not isinstance(env, dict):
        return [f"the floor's environment is a {type(env).__name__}, not a dict"]
    out = []
    if hook_unset & set(env):
        out.append(f"it carries {sorted(hook_unset & set(env))}")
    if env.get("HOME") != hook_home:
        out.append(f"HOME {env.get('HOME')!r}, the hook's {hook_home!r}")
    if env.get("CLAUDE_WORKSPACE_ROOT") != str(ws):
        out.append("its workspace root is not --workspace-root")
    return out


@arm
def leak_risk_floor_parity(tmp: Path) -> list:
    """The floor's library call runs in an environment the resolver builds itself. With every
    input the commit hook's anchored read (_pii_anchored) clears set in the caller's
    environment, none of them is in it, HOME is pinned as the hook pins it, and its workspace
    root is --workspace-root, so the two floors cannot drift apart. Fails closed when either
    side is not found. Controls: a floor environment carrying one of the hook's names, or
    with HOME re-pinned, is caught."""
    p = []
    fn = _HOOK_FN_RE.search(HOOK.read_text(encoding="utf-8"))
    hook_unset, hook_home = _floor_shape(fn.group(1)) if fn else (set(), None)
    expect(p, bool(hook_unset) and hook_home is not None,
           f"the hook's _pii_anchored did not parse: {sorted(hook_unset)} {hook_home!r}")
    floor_env = getattr(load("_test_resolver_floor", RESOLVER), "_floor_env", None)
    expect(p, callable(floor_env), "the resolver defines no _floor_env")
    if not (hook_unset and hook_home and callable(floor_env)):
        return p
    saved = {n: os.environ.get(n) for n in hook_unset}
    try:
        for n in hook_unset:
            os.environ[n] = str(tmp / "planted")
        env = floor_env(tmp)
    finally:
        for n, v in saved.items():
            if v is None:
                os.environ.pop(n, None)
            else:
                os.environ[n] = v
    found = _floor_problems(env, hook_unset, hook_home, tmp)
    expect(p, not found, f"the floor's environment: {found}")
    if isinstance(env, dict):
        victim = sorted(hook_unset)[0]
        for label, mutant in ((f"{victim} carried", dict(env, **{victim: "x"})),
                              ("HOME re-pinned", dict(env, HOME=hook_home + "-mutant"))):
            expect(p, bool(_floor_problems(mutant, hook_unset, hook_home, tmp)),
                   f"control: {label} is not caught")
    return p


@arm
def leak_risk_floor_independent(tmp: Path) -> list:
    """The floor's library call is its own and inherits nothing from the caller: a copy of
    the resolver beside a stub library whose instance folder follows a variable only the stub
    reads. With that variable set in the caller's environment, the workspace's own list and
    roster still read leak-risk (20). Control: the environment's read does follow the
    variable. Separately, a library answer that is not exactly two non-empty lines is exit 3,
    and a well-formed stub with nothing set resolves (the control)."""
    p = []
    ws, root = sandbox(tmp)
    tools = tmp / "copy" / "tools"
    tools.mkdir(parents=True)
    for name in ("resolve-path-organization.py", "compose-portfolio.py", "_frontmatter.py"):
        shutil.copy2(TOOLS_DIR / name, tools / name)
    tool = tools / "resolve-path-organization.py"
    lib = tmp / "copy" / "lib-instance-path.sh"
    reads = ("pmo_instance_path_for() { printf '%s\\n' \"${STUB_BASE:-$1}/i\"; }\n"
             "pmo_localized_needles() { printf '%s\\n' \"$PMO_INSTANCE_PATH/n.txt\"; }\n")
    bare = env_for(ws, PMO_LOCALIZED_NEEDLES=None, PMO_PEOPLE_ROSTER=None)

    # The floor inherits nothing.
    lib.write_text(reads + "pmo_people_roster_for() { printf '%s\\n' "
                           "\"$(pmo_instance_path_for \"$1\")/r.yaml\"; }\n")
    other = (tmp / "other").resolve()
    other.mkdir()
    moved = dict(bare, STUB_BASE=str(other))
    for name, member in (("n.txt", "needles"), ("r.yaml", "roster")):
        rc, out, _e = run(ws, root, ws / "i" / name, tool=tool, env=moved)
        expect(p, rc == 20 and tsv(out)[1:2] == [member],
               f"the workspace's own {member}, the caller's variable set: {rc} {out!r}")
    rc, out, _e = run(ws, root, other / "i" / "n.txt", tool=tool, env=moved)
    expect(p, rc == 20, f"control: the environment's read follows the variable: {rc} {out!r}")

    # The library's answer is exactly two non-empty lines.
    rc, out, _e = run(ws, root, ws / "README.md", tool=tool, env=bare)
    expect(p, rc == 10, f"control: a well-formed stub resolves: {rc} {out!r}")
    lib.write_text(reads + "pmo_people_roster_for() { printf '%s\\n%s\\n' "
                           "\"$1/i/r.yaml\" \"$1/i/r2.yaml\"; }\n")
    rc, out, err = run(ws, root, ws / "README.md", tool=tool, env=bare)
    expect(p, rc == 3 and out == "" and err.strip() == "RESOLVER-ERROR class=leak-risk-lib",
           f"a library answer of three lines: {rc} {out!r} {err!r}")
    return p


# --------------------------------------------------------------------------- #
# Normalization, --org, errors.
# --------------------------------------------------------------------------- #

@arm
def normalization(tmp: Path) -> list:
    """Symlinked spellings, a symlink into an owned folder, a project folder itself, and a
    case variant on a case-insensitive volume (on darwin it must run, never skip)."""
    p = []
    ws, root = sandbox(tmp)
    (ws / "work/org-b").mkdir(parents=True)
    link = tmp / "root-link"
    link.symlink_to(root)
    real = check(p, ws, root, root / "proj-b/x.md", 0, "resolved", "org-b", "project-chain",
                 label="real spellings")
    rc, out, _e = run(ws, None, root / "proj-b/x.md", "--root", link, "--workspace-root", ws)
    expect(p, rc == 0 and tsv(out) == real, f"symlinked --root, real destination: {rc} {out!r}")
    rc, out, _e = run(ws, root, link / "proj-b/x.md")
    expect(p, rc == 0 and tsv(out) == real, f"real --root, symlinked destination: {rc} {out!r}")
    (ws / "drop").mkdir()
    (ws / "drop/into-b").symlink_to(ws / "work/org-b")
    check(p, ws, root, ws / "drop/into-b/x.md", 0, "resolved", "org-b", "owned-paths",
          label="symlink into org-b's folder")
    check(p, ws, root, root / "proj-b", 0, "resolved", "org-b", "project-chain",
          label="the project folder itself")
    probe = (ws / "WORK").exists() and os.path.samefile(ws / "WORK", ws / "work")
    if not probe:
        if sys.platform == "darwin":
            p.append("case variant: the temp volume is case-sensitive on darwin; the arm "
                     "must run here")
        else:
            print("SKIP normalization/case-variant: case-sensitive volume")
        return p
    check(p, ws, root, ws / "WORK/ORG-B/x.md", 0, "resolved", "org-b", "owned-paths",
          label="case variant")
    check(p, ws, root, root / "PROJ-B/x.md", 0, "resolved", "org-b", "project-chain",
          label="case-variant project")
    return p


@arm
def org_value(tmp: Path) -> list:
    """--org judged by the composer's owner-key table at every organization count."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_config/org-c.md", org("org-c", supersedes="org-a"))
    for value, code, oid, rung in (("org-b", 0, "org-b", "org-value"),
                                   ("org-a", 0, "org-c", "org-value"),
                                   ("", 11, "-", "org-value"), ("neutral", 15, "-", "org-value"),
                                   ("org-ghost", 13, "-", "org-value")):
        rc, out, _e = run(ws, root, "--org", value)
        expect(p, rc == code and tsv(out)[2] == oid and tsv(out)[4] == rung,
               f"--org {value!r}: {rc} {out!r}")
    ws1, root1 = sandbox(tmp / "one", orgs=("org-a",))
    for value, code in (("", 0), ("org-a", 0), ("org-ghost", 13), ("neutral", 15),
                        ("org-a # x", 12)):
        rc, out, _e = run(ws1, root1, "--org", value)
        expect(p, rc == code and tsv(out)[4] == "inert", f"one organization --org {value!r}: "
                                                          f"{rc} {out!r}")
    ws0 = (tmp / "zero").resolve()
    (ws0 / "projects").mkdir(parents=True)
    rc, out, _e = run(ws0, ws0 / "projects", "--org", "")
    expect(p, rc == 10 and tsv(out)[4] == "inert", f"zero organizations --org '': {rc} {out!r}")
    return p


@arm
def errors(tmp: Path) -> list:
    """Usage, configuration and path errors: 2 or 3, with a class token on stderr only."""
    p = []
    ws, root = sandbox(tmp)
    cases = [
        ("missing --root", [ws / "x.md", "--workspace-root", ws], 2, "usage"),
        ("non-existent --root", [ws / "x.md", "--root", ws / "nope", "--workspace-root", ws],
         3, "path"),
        ("absent --payload", [ws / "x.md", "--root", root, "--workspace-root", ws,
                              "--payload", tmp / "nope.md"], 3, "path"),
        ("unknown flag", [ws / "x.md", "--root", root, "--workspace-root", ws, "--bogus"],
         2, "usage"),
        ("path and --org", [ws / "x.md", "--org", "org-a", "--root", root,
                            "--workspace-root", ws], 2, "usage"),
    ]
    for label, args, code, cls in cases:
        rc, out, err = run(ws, None, *args)
        expect(p, rc == code and out == "" and err.strip() == f"RESOLVER-ERROR class={cls}",
               f"{label}: {rc} {out!r} {err!r}")
    for label, owned in (("absolute", "/abs/path"), ("dot-dot", "work/../up"), ("empty", "")):
        write(root, "_config/org-a.md", org("org-a", owned=(owned,)))
        rc, out, err = run(ws, root, ws / "x.md")
        expect(p, rc == 2 and err.strip() == "RESOLVER-ERROR class=owned-paths",
               f"owned_paths {label}: {rc} {err!r}")
    write(root, "_config/org-a.md", org("org-a", owned=("work/org-a",)))
    rc, _o, _e = run(ws, root, ws / "work/org-a/x.md")
    expect(p, rc == 0, f"control: a well-formed owned_paths: {rc}")
    write(root, "_config/org-a.md", rec(entity_type="Organization", organization_id="org-a",
                                        lifecycle_state="suspended"))
    write(root, "_config/org-b.md", rec(entity_type="Organization", organization_id="neutral",
                                        lifecycle_state="active"))
    rc, out, err = run(ws, root, ws / "x.md")
    expect(p, rc == 2 and err.strip() == "RESOLVER-ERROR class=organization-records",
           f"two malformed Organization records: {rc} {err!r}")
    return p


# --------------------------------------------------------------------------- #
# The composer seam.
# --------------------------------------------------------------------------- #

def _structural(resolver_src: str, composer_src: str) -> list:
    out = []
    tree = ast.parse(resolver_src)
    heads = [n.name for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and "head" in n.name]
    if heads:
        out.append(f"the resolver defines {heads}")
    lines = resolver_src.splitlines()
    spans = [(n.lineno, n.end_lineno) for n in ast.walk(tree)
             if isinstance(n, ast.FunctionDef) and n.name == "_leak_risk_paths"]
    for i, line in enumerate(lines, 1):
        if "lib-instance-path" in line and not any(a <= i <= b for a, b in spans):
            out.append(f"the instance-path library is named outside _leak_risk_paths (line {i})")
    ctree = ast.parse(composer_src)
    for n in ast.walk(ctree):
        if isinstance(n, ast.FunctionDef) and n.name == "_organization_select":
            body = ast.get_source_segment(composer_src, n) or ""
            if "project_organization(" not in body:
                out.append("_organization_select does not call project_organization(")
            if "_project_owner_key(" in body:
                out.append("_organization_select keeps its own copy of the project rule")
    if not any(isinstance(n, ast.FunctionDef) and n.name == "organization_heads"
               for n in ast.walk(ctree)):
        out.append("the composer's organization_heads is gone")
    return out


@arm
def ac1_structural(tmp: Path) -> list:
    """No second chain-head rule; the instance-path library named for leak-risk only; the
    composer's own call goes through project_organization. Control: planted copies fail."""
    p = []
    rsrc, csrc = RESOLVER.read_text(), COMPOSER.read_text()
    p += _structural(rsrc, csrc)
    planted = rsrc + "\n\ndef chain_head(x):\n    return x  # lib-instance-path\n"
    found = _structural(planted, csrc.replace("project_organization(\n            p, root",
                                              "_project_owner_key(\n            p, root"))
    expect(p, len(found) >= 3, f"sensitivity: the planted copies are not caught: {found}")
    return p


@arm
def composer_self_test(tmp: Path) -> list:
    rc, out, err = run(tmp, None, "--self-test", tool=COMPOSER)
    return [] if rc == 0 else [f"compose-portfolio.py --self-test exit {rc}: {err[-300:]}"]


def _arm_b_tree(root: Path) -> None:
    write(root, "_config/org-a.md", org("org-a"))
    write(root, "_config/org-b.md", org("org-b"))
    write(root, "_config/port-a/portfolio-record.md", portfolio("port-a", "org-a"))
    write(root, "proj-x/PROJECT.md", rec(entity_type="Project", project_id="proj-x",
                                         portfolio_id="port-a # moved", owner_org_id="org-b"))
    write(root, "proj-x/04-PMO-Operations/proj-x_Rollup.md", rollup("proj-x", "port-a"))
    write(root, "proj-y/PROJECT.md", project("proj-y", "port-a"))
    write(root, "proj-y/04-PMO-Operations/proj-y_Rollup.md", rollup("proj-y", "port-a"))


@arm
def composer_nonstrict_control(tmp: Path) -> list:
    """The composer's _organization_select() output on the arm-B tree equals its output
    before the edit (the composer filters polluted projects first; its call stays
    non-strict)."""
    root = tmp / "armb"
    _arm_b_tree(root)
    cp = load("_test_resolver_compose_a", COMPOSER)
    paths = cp.discover_rollups(root)
    keyed = [cp.read_rollup_keys(x, root) for x in paths]
    orgs = cp.discover_organization_records(root)
    heads = cp.organization_heads(orgs)
    pkeys = cp.portfolio_owner_keys(root, cp.discover_portfolio_records(root))
    out = {}
    for served in ("port-a", None):
        composed, rep = cp._organization_select(root, paths, list(paths), served, keyed,
                                                orgs, heads, pkeys)
        out[str(served)] = [[x.relative_to(root).as_posix() for x in composed], rep]
    got = json.dumps(out, sort_keys=True)
    return [] if got == ARM_B_BEFORE else [f"arm-B output changed: {got}"]


@arm
def strict_a_to_d(tmp: Path) -> list:
    """Strict mode: A port-a (org-a) over an own org-b key → 0 org-a; B polluted with an
    own key → 12; C polluted, no own key → 12; D a portfolio with no record → 13."""
    p = []
    ws, root = sandbox(tmp)
    cells = {"a": ("port-a", "org-b", 0, "org-a"), "b": ("port-a # moved", "org-b", 12, "-"),
             "c": ("port-a # moved", None, 12, "-"), "d": ("port-zz", "org-b", 13, "-")}
    for name, (pid, key, code, oid) in cells.items():
        kv = {"entity_type": "Project", "project_id": f"proj-{name}", "portfolio_id": pid}
        if key:
            kv["owner_org_id"] = key
        write(root, f"proj-{name}/PROJECT.md", rec(**kv))
        check(p, ws, root, root / f"proj-{name}/notes.md", code, None, oid, "project-chain",
              label=f"strict {name.upper()}")
    return p


@arm
def s72_equality(tmp: Path) -> list:
    """project_portfolio() at 0, 1 and 2 active portfolios × the project's key absent or
    port-a: its literal value, add-organization's portfolio_of(), and the composer's
    membership for a rollup in that project all agree."""
    p = []
    cp = load("_test_resolver_compose_b", COMPOSER)
    ao = load("_test_resolver_add_organization", ADD_ORG)
    want = {(0, None): None, (1, None): "port-a", (2, None): None,
            (0, "port-a"): "port-a", (1, "port-a"): "port-a", (2, "port-a"): "port-a"}
    for (n_active, key), literal in want.items():
        root = tmp / f"cell-{n_active}-{key or 'absent'}"
        write(root, "_config/port-a/portfolio-record.md",
              portfolio("port-a", "org-a", "active" if n_active >= 1 else "archived"))
        if n_active == 2:
            write(root, "_config/port-b/portfolio-record.md", portfolio("port-b", "org-b"))
        write(root, "proj-e/PROJECT.md", project("proj-e", key))
        roll = write(root, "proj-e/04-PMO-Operations/proj-e_Rollup.md", rollup("proj-e", key))
        records = cp.discover_portfolio_records(root)
        value = cp.project_portfolio(roll, root, records)
        tag = f"cell active={n_active} key={key}"
        expect(p, value == literal, f"{tag}: project_portfolio {value!r}, want {literal!r}")
        expect(p, ao._Tree(root).portfolio_of("proj-e/PROJECT.md") == value,
               f"{tag}: add-organization's portfolio_of disagrees")
        active = sorted({q for _r, q, st in records if st == "active"})
        archived = {q for _r, q, st in records if st == "archived"}
        served = "port-a" if "port-a" in active else None
        members, rep, *_rest = cp.select_rollups(root, [roll], served, records)
        if roll in members:
            got = "member"
        elif rep["other_portfolio"]:
            got = "other"
        else:
            got = next((k for k in ("unassigned", "inactive", "unresolved", "held", "polluted")
                        if "proj-e" in rep[k]), "?")
        if value is None:
            expected = "unassigned"
        elif value == served:
            expected = "member"
        elif value in active:
            expected = "other"
        else:
            expected = "inactive" if value in archived else "unresolved"
        expect(p, got == expected, f"{tag}: the composer's membership is {got}, project_portfolio "
                                   f"implies {expected}")
    return p


# --------------------------------------------------------------------------- #
# Payloads, owned paths against keys, the portfolio home, lazy discovery.
# --------------------------------------------------------------------------- #

@arm
def new_project_payload(tmp: Path) -> list:
    """A new project's first PROJECT.md, absent on disk: its payload decides by § 3.0d
    row 1, strict as the on-disk chain is. Control: the same record on disk agrees."""
    p = []
    ws, root = sandbox(tmp)
    cells = (("port-a", None, 0, "org-a"), ("port-a # moved", "org-b", 12, "-"),
             ("port-zz", "org-b", 13, "-"), (None, "org-b", 0, "org-b"))
    for i, (pid, key, code, oid) in enumerate(cells):
        text = project(f"proj-n{i}", pid, key)
        payload = write(tmp, f"payload-{i}.md", text)
        dest = root / f"proj-n{i}/PROJECT.md"
        fields = check(p, ws, root, dest, code, None, oid, "payload-frontmatter", None,
                       "--payload", payload, label=f"new project {i}")
        write(root, f"proj-n{i}/PROJECT.md", text)
        rc, out, _e = run(ws, root, root / f"proj-n{i}/notes.md")
        expect(p, rc == code and tsv(out)[:3] == fields[:3],
               f"control {i}: on disk {rc} {out!r}, payload {fields}")
        (root / f"proj-n{i}/PROJECT.md").unlink()
    return p


@arm
def strategic_initiative_payload(tmp: Path) -> list:
    p = []
    ws, root = sandbox(tmp)
    payload = write(tmp, "si.md", rec(entity_type="Strategic Initiative",
                                      lifecycle_state="active"))
    check(p, ws, root, root / "_pmo/initiatives/si.md", 10, "neutral", "-",
          "payload-frontmatter", "neutral-by-tier", "--payload", payload)
    return p


@arm
def payload_rule(tmp: Path) -> list:
    """The payload is the state after the write: an unkeyed destination takes the payload's
    key; a payload dropping the destination's key is 14; --payload - equals the file."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_pmo/people/p.md", rec(entity_type="Person", person_id="person-b-001"))
    keyed = write(tmp, "keyed.md", rec(entity_type="Person", person_id="person-b-001",
                                       owner_org_id="org-b"))
    check(p, ws, root, root / "_pmo/people/p.md", 0, "resolved", "org-b",
          "payload-frontmatter", None, "--payload", keyed, label="unkeyed destination")
    write(root, "_pmo/people/q.md", rec(entity_type="Person", person_id="person-a-001",
                                        owner_org_id="org-a"))
    dropped = write(tmp, "dropped.md", rec(entity_type="Person", person_id="person-a-001"))
    check(p, ws, root, root / "_pmo/people/q.md", 14, "unreadable", None, None,
          "payload-key-differs", "--payload", dropped, label="payload drops the key")
    same = write(tmp, "same.md", rec(entity_type="Person", person_id="person-a-001",
                                     owner_org_id="org-a"))
    check(p, ws, root, root / "_pmo/people/q.md", 0, "resolved", "org-a", None, None,
          "--payload", same, label="control: the same key")
    write(root, "loose/system.md", rec(entity_type="System", system_id="sys-a",
                                       owner_org_id="org-a"))
    bare = write(tmp, "bare.md", "# body only, no frontmatter\n")
    check(p, ws, root, root / "loose/system.md", 14, "unreadable", None, None,
          "payload-key-differs", "--payload", bare, label="payload with no frontmatter")
    rc_f, out_f, _e = run(ws, root, root / "_pmo/people/p.md", "--payload", keyed)
    rc_s, out_s, _e = run(ws, root, root / "_pmo/people/p.md", "--payload", "-",
                          stdin=keyed.read_text())
    expect(p, (rc_f, out_f) == (rc_s, out_s) and rc_s == 0,
           f"--payload - differs from the file: {rc_s} {out_s!r} vs {rc_f} {out_f!r}")
    return p


@arm
def owned_path_vs_carried_key(tmp: Path) -> list:
    """A Person keyed org-b under org-a's owned_paths: 14. Control: keyed org-a: 0. W2-A6
    compares the payload's key as well: a new file there whose payload is keyed org-b is 14
    at owned-paths+frontmatter, and the same file with a payload keyed org-a is 0. Both keys
    are compared: a destination keyed org-b with a payload keyed org-a is 14, and so is a
    destination keyed org-a with a payload keyed org-b; control: both keyed org-a is 0. Only a
    readable key has a head (DEV-24): a polluted key and an unresolved key resolve to org-a."""
    p = []
    ws, root = sandbox(tmp)
    write(ws, "work/org-a/people/b.md", rec(entity_type="Person", owner_org_id="org-b"))
    check(p, ws, root, ws / "work/org-a/people/b.md", 14, "unreadable", None,
          "owned-paths+frontmatter", "conflicting")
    write(ws, "work/org-a/people/a.md", rec(entity_type="Person", owner_org_id="org-a"))
    check(p, ws, root, ws / "work/org-a/people/a.md", 0, "resolved", "org-a", "owned-paths",
          label="control")
    new = ws / "work/org-a/people/new.md"
    pay_b = write(tmp, "pay-o-b.md", rec(entity_type="Person", owner_org_id="org-b"))
    check(p, ws, root, new, 14, "unreadable", "-", "owned-paths+frontmatter", "conflicting",
          "--payload", pay_b, label="a new file under org-a's owned_paths, payload keyed org-b")
    pay_a = write(tmp, "pay-o-a.md", rec(entity_type="Person", owner_org_id="org-a"))
    check(p, ws, root, new, 0, "resolved", "org-a", "owned-paths", "-", "--payload", pay_a,
          label="control: the same new file, payload keyed org-a")
    expect(p, not new.exists(), "the new file was written to disk; it must stay a payload only")
    check(p, ws, root, ws / "work/org-a/people/b.md", 14, "unreadable", "-",
          "owned-paths+frontmatter", "conflicting", "--payload", pay_a,
          label="both keys: the destination keyed org-b, the payload keyed org-a")
    check(p, ws, root, ws / "work/org-a/people/a.md", 14, "unreadable", "-",
          "owned-paths+frontmatter", "conflicting", "--payload", pay_b,
          label="both keys: the destination keyed org-a, the payload keyed org-b")
    check(p, ws, root, ws / "work/org-a/people/a.md", 0, "resolved", "org-a", "owned-paths",
          "-", "--payload", pay_a, label="control: both keys org-a")
    write(ws, "work/org-a/people/pol.md", rec(entity_type="Person", owner_org_id="org-b # note"))
    check(p, ws, root, ws / "work/org-a/people/pol.md", 0, "resolved", "org-a", "owned-paths",
          label="a polluted key under org-a's owned_paths has no head")
    write(ws, "work/org-a/people/unr.md", rec(entity_type="Person", owner_org_id="org-z"))
    check(p, ws, root, ws / "work/org-a/people/unr.md", 0, "resolved", "org-a", "owned-paths",
          label="an unresolved key under org-a's owned_paths has no head")
    return p


@arm
def portfolio_home(tmp: Path) -> list:
    """_config/port-a/PORTFOLIO.md takes port-a's key. Control: a folder with no active
    Portfolio record is neutral."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_config/port-a/PORTFOLIO.md", "# Portfolio Dashboard\n")
    check(p, ws, root, root / "_config/port-a/PORTFOLIO.md", 0, "resolved", "org-a")
    check(p, ws, root, root / "_config/port-zz/PORTFOLIO.md", 10, "neutral", label="control")
    return p


@arm
def malformed_portfolio_lazy(tmp: Path) -> list:
    """One malformed Portfolio record: a path under owned_paths still resolves (0); a path
    in a project needs the records and exits 2."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_config/port-bad/portfolio-record.md",
          rec(entity_type="Portfolio", portfolio_id="Port Bad", lifecycle_state="active"))
    check(p, ws, root, ws / "work/org-a/x.md", 0, "resolved", "org-a", "owned-paths")
    rc, out, err = run(ws, root, root / "proj-b/x.md")
    expect(p, rc == 2 and err.strip() == "RESOLVER-ERROR class=portfolio-scope",
           f"project path: {rc} {err!r}")
    return p


# --------------------------------------------------------------------------- #
# run_context: many paths, one run.
# --------------------------------------------------------------------------- #

@arm
def run_context_equality(tmp: Path) -> list:
    """R-CTX, through the module as the sweep loads it, with the leak-risk homes read from the
    instance-path library. Control: the plain calls list some directory more than once, so
    the count can tell a memo from none."""
    p = []
    ws, root = sandbox(tmp)
    write(root, "_config/org-c.md", org("org-c", state="closed", owned=("work/org-c",)))
    write(root, "_config/org-d.md", org("org-d", owned=("projects/home-d",)))
    for rel, text in {
            "proj-b/01-Governance/x.md": "x\n", "proj-b/keyed.md": rec(owner_org_id="org-a"),
            "home-d/proj-c/PROJECT.md": project("proj-c", "port-b"), "home-d/proj-c/x.md": "x\n",
            "home-d/loose.md": "x\n", "proj-u/PROJECT.md": project("proj-u", "port-a # moved"),
            "proj-u/x.md": "x\n", "_pmo/terms.md": rec(title="T", owner_org_id="org-a"),
            "_pmo/terms-n.md": rec(title="T", owner_org_id="neutral"),
            "_pmo/terms-u.md": rec(title="T"),
            "_pmo/people/p.md": rec(entity_type="Person", owner_org_id="org-ghost"),
            "loose/si.md": rec(entity_type="Strategic Initiative"),
            "loose/plain.md": "plain\n"}.items():
        write(root, rel, text)
    for rel in ("work/org-a/a.md", "work/org-b/b.md", "work/org-c/c.md", "inst/needles.txt",
                "inst/roster.yaml.bak"):
        write(ws, rel, "x\n")
    resolver = load("_test_resolver_run_context", RESOLVER)
    paths = sorted(q for q in ws.rglob("*") if q.is_file()) + [ws / "not/yet.md"]
    keep = dict(os.environ)
    real, listed, reads = os.listdir, [], []
    real_walk = resolver._organizations

    def listing(folder="."):
        listed.append(str(folder))
        return real(folder)

    def walk(cp, r):
        reads.append(1)
        return real_walk(cp, r)

    def answers(**kw) -> list:
        listed.clear()
        reads.clear()
        got = []
        for path in paths:
            try:
                got.append(tuple(resolver.resolve_path(path, root=root, workspace_root=ws, **kw)))
            except (resolver.ResolverConfigError, resolver.ResolverPathError) as exc:
                got.append((type(exc).__name__,) + exc.args)
        return got

    os.environ.clear()
    os.environ.update(env_for(ws))
    os.listdir, resolver._organizations = listing, walk
    try:
        plain = answers()
        repeats = len(listed) - len(set(listed))
        expect(p, repeats > 0 and len(reads) > 1,
               f"control: plain calls repeat {repeats} listings and {len(reads)} record walks")
        cp = resolver._composer()
        orgs, heads, _count, _notices = real_walk(cp, root)
        with resolver.run_context(root=root, workspace_root=ws) as ctx:
            inside = answers(context=ctx)
            again = sorted({d for d in listed if listed.count(d) > 1})
            expect(p, not again, f"{len(again)} directories listed more than once in a block")
            expect(p, len(reads) == 1, f"{len(reads)} Organization walks in a block, want 1")
            expect(p, ctx.owned_paths == resolver._owned_paths(cp, root, ws, orgs, heads),
                   "owned_paths is not _owned_paths' answer")
            expect(p, len(ctx.owned_paths) == 4, f"{len(ctx.owned_paths)} owned folders, want 4")
    finally:
        os.listdir, resolver._organizations = real, real_walk
        os.environ.clear()
        os.environ.update(keep)
    differs = [q.name for q, a, b in zip(paths, plain, inside) if a != b]
    expect(p, not differs, f"answers differ inside a block: {differs}")
    rungs = {a[4] for a in plain if len(a) > 4}
    want = {"leak-risk", "owned-paths", "owned-paths+project-chain", "project-chain",
            "project-chain+frontmatter", "destination-frontmatter", "none"}
    expect(p, want <= rungs, f"the tree reaches no {sorted(want - rungs)}")
    try:
        resolver.resolve_path(paths[0], root=root, workspace_root=ws, context=ctx)
        p.append("a closed block still answers")
    except resolver.ResolverConfigError:
        pass
    return p


# --------------------------------------------------------------------------- #
# One backup rule, two implementations; output tokens.
# --------------------------------------------------------------------------- #

def backup_parity(lib: Path) -> list:
    """The resolver's backup predicate against the leak-risk library's, name by name."""
    resolver = load("_test_resolver_backup", RESOLVER)
    base = "localized-context-needles.txt"
    names = [base, f"{base}.bak.20260101T000000Z", f".{base}.tmp-1", f".{base}",
             f"{base}.exempt", f"{base}x", f"x{base}"]
    out = []
    for name in names:
        rc = subprocess.run(["/bin/bash", "-c", '. "$1" >/dev/null 2>&1 || exit 9; '
                             '_lib_leak_risk_is_backup_name "$2" "$3"', "parity", str(lib),
                             name, base], capture_output=True, text=True).returncode
        if rc not in (0, 1):
            out.append(f"{name}: the library could not be asked (exit {rc})")
        elif (rc == 0) != resolver._is_backup_name(name, base):
            out.append(f"{name}: library {rc == 0}, resolver {resolver._is_backup_name(name, base)}")
    return out


@arm
def backup_parity_arm(tmp: Path):
    lib = Path(OPTIONS.get("leak_risk_lib") or LEAK_RISK_LIB)
    if not lib.is_file():
        return "SKIP: core/deploy/lib-leak-risk-modes.sh is absent at this head"
    return backup_parity(lib)


@arm
def output_class_tokens_only(tmp: Path) -> list:
    """Over the exit-2, exit-3 and notice fixtures, stderr and JSON notices name no
    organization and no fixture record. Control: a resolved TSV stdout carries org-a."""
    p = []
    ws, root = sandbox(tmp)
    leaks = ("org-a", "org-b") + FIXTURE_NAMES
    runs = [run(ws, None, ws / "x.md", "--workspace-root", ws),
            run(ws, None, ws / "x.md", "--root", ws / "nope", "--workspace-root", ws)]
    write(root, "_config/org-a.md", org("org-a", owned=("/abs",)))
    runs.append(run(ws, root, ws / "x.md", "--json"))
    write(root, "_config/org-a.md", org("org-a", owned=("work/org-a",)))
    write(root, "_config/port-bad/portfolio-record.md",
          rec(entity_type="Portfolio", portfolio_id="Port Bad", lifecycle_state="active"))
    runs.append(run(ws, root, root / "proj-b/x.md"))
    wsm = (tmp / "notice").resolve()
    write(wsm / "projects", "_config/org-a.md", rec(entity_type="Organization",
                                                    organization_id="org-a",
                                                    lifecycle_state="suspended"))
    runs.append(run(wsm, wsm / "projects", wsm / "x.md", "--json"))
    codes = sorted(r[0] for r in runs)
    expect(p, codes == [2, 2, 2, 3, 10], f"fixture exits {codes}")
    for rc, out, err in runs:
        notices = json.loads(out).get("notices", []) if out.startswith("{") else []
        text = err + " ".join(notices)
        hit = [s for s in leaks if s in text]
        expect(p, not hit, f"exit {rc}: stderr or notices name {hit}: {text!r}")
    rc, out, _e = run(ws, root, ws / "work/org-a/x.md")
    expect(p, rc == 0 and "org-a" in out, f"control: resolved stdout {rc} {out!r}")
    return p


# --------------------------------------------------------------------------- #
# The self-test in the deployed layout.
# --------------------------------------------------------------------------- #

SCHEMA = REPO / "core" / "schemas" / "entity-field-schemas.md"
INSTANCE_LIB = REPO / "core" / "deploy" / "lib-instance-path.sh"


@arm
def deployed_layout_self_test(tmp: Path) -> list:
    """--self-test on a copy laid out as the install lays it out: the resolver,
    compose-portfolio.py and _frontmatter.py in .claude/hooks/lib/, lib-instance-path.sh one
    level up. No schema in either place: only ownership-table FAILs (the control). The
    schema beside the resolver: every arm passes. A broken copy at the repository-shaped
    path as well: that copy is read first, and ownership-table FAILs again."""
    p = []
    hooks = tmp / "ws" / ".claude" / "hooks"
    lib = hooks / "lib"
    lib.mkdir(parents=True)
    for src in (RESOLVER, COMPOSER, TOOLS_DIR / "_frontmatter.py"):
        shutil.copy2(src, lib / src.name)
    shutil.copy2(INSTANCE_LIB, hooks / INSTANCE_LIB.name)
    deployed = lib / RESOLVER.name
    env = env_for(tmp / "ws")

    def fails(out: str) -> list:
        return [line for line in out.splitlines() if line.startswith("FAIL")]

    rc, out, err = run(tmp, None, "--self-test", env=env, tool=deployed)
    expect(p, rc == 1 and fails(out) == ["FAIL ownership-table"],
           f"no schema: exit {rc}, failures {fails(out)}, want 1 and only ownership-table "
           f"({err.strip()[-200:]})")
    text = SCHEMA.read_text(encoding="utf-8")
    (lib / SCHEMA.name).write_text(text, encoding="utf-8")
    rc, out, err = run(tmp, None, "--self-test", env=env, tool=deployed)
    expect(p, rc == 0 and "self-test OK" in out and not fails(out),
           f"schema beside the resolver: exit {rc}, failures {fails(out)} ({err.strip()[-200:]})")
    anchor = "| 20 | Organization |"
    planted = text.replace(anchor, "| 20 | Planted Entity |", 1)
    expect(p, planted != text, f"the planted copy changed nothing: no {anchor!r} in the schema")
    write(tmp / "ws" / ".claude", "schemas/" + SCHEMA.name, planted)
    rc, out, err = run(tmp, None, "--self-test", env=env, tool=deployed)
    expect(p, rc == 1 and fails(out) == ["FAIL ownership-table"],
           f"repository-shaped copy first: exit {rc}, failures {fails(out)}, want 1 and only "
           f"ownership-table")
    return p


OPTIONS = {}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--leak-risk-lib"] and len(argv) == 2:
        OPTIONS["leak_risk_lib"] = argv[1]
    elif argv:
        print("usage: test_resolve_path_organization.py [--leak-risk-lib <file>]")
        return 2
    failed = 0
    for fn in ARMS:
        with tempfile.TemporaryDirectory(prefix="test-resolve-path-organization-") as tmp:
            try:
                problems = fn(Path(tmp).resolve())
            except Exception as exc:   # a crash in an arm is that arm's failure
                problems = [f"raised {type(exc).__name__}: {exc}"]
        if isinstance(problems, str):
            print(f"{problems.split(':', 1)[0]} {fn.__name__}:{problems.split(':', 1)[1]}")
        elif problems:
            failed += 1
            print(f"FAIL {fn.__name__}: " + " | ".join(problems))
        else:
            print(f"PASS {fn.__name__}")
    print(f"test_resolve_path_organization: {len(ARMS) - failed}/{len(ARMS)} arms pass "
          f"or skip by name")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
