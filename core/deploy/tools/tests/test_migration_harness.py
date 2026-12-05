#!/usr/bin/env python3
"""test_migration_harness.py — drives the migration harness's operator command end
to end, on a live-data tree it builds in a temp dir.

WHY THIS SUITE EXISTS, AND WHY IT IS NOT THE HARNESS'S OWN SELF-TEST. The harness's
self-test exercises its writer, digest, authority table and journal as functions.
This suite runs what the operator runs: the CLI, exit codes included. Each arm
plants the failure one of the harness's promises exists to catch, beside a control
that shows the arm can pass:

  * no write without the previewed digest (ac1_preview_default, ac1_gate);
  * copy first, replace in one step, keep the mode and the line endings, and plan
    nothing twice (ac2_copy_atomic_idempotent);
  * verify fails on any unplanned change; rollback is byte for byte and refuses
    over a later edit (ac3_verify_rollback, ac5_mutation);
  * one run at a time (ac4_held_lock);
  * the owner-key row's portfolio act and its refusals (cw7_member_clear,
    cw7_member_stop, authority_refusals);
  * declared creates, keyed in the same run, verified and retired on rollback
    (fb_create_then_key, fb_v2_undeclared_create, fb_rollback_retires_create);
  * the CW-9 initiative-sponsor act (fa_initiative_sponsor);
  * a write the OS refuses, on apply and on rollback, names its record relative to
    --root, never an absolute machine path, and exits 1 with no traceback
    (dt_write_error_relative);
  * so does a read the OS refuses, on --verify, on the --rollback preview and on
    --rollback --apply, and none of the three leaves the lock
    (dt_read_error_relative);
  * the project-record walk honors the shared dot-segment predicate: a member's twin
    under a dot-leading folder is never planned (walker_dot_segment_twin);
  * a rollback acts only on what it reads under its lock: a run that lands between
    its preview check and its lock makes it refuse (exit 3), and a record edited
    mid-rollback, whether it is to be restored or only set aside, stops it there,
    kept (qa02_rollback_rechecks_under_lock);
  * a run applied redacted, as the add-organization migration applies it, prints
    redacted in --verify and --rollback too: its record by its label, never its
    path, an organization id or a value (dr4b_run_id_modes_redacted).

The CLI keys and clears owner keys only. Creates and initiative-sponsor acts reach
the engine through its API, as the add-organization tool's do, so those arms build
their plan through the API (the harness loaded by path) and verify and roll back
through the CLI.

Stdlib-only; Python 3.9 floor. No self-test flag and no top-level placement, both
deliberate: either would pull this file into the self-test manifest's scope globs.
Hermetic: every tree lives in a temp dir; the CLAUDECODE variable is cleared for the
harness runs. Prints PASS <arm> or FAIL <arm>: <diagnostic>, and exits 1 on any
failure. Run it directly:

    python3 core/deploy/tools/tests/test_migration_harness.py
"""
from __future__ import annotations

import difflib
import hashlib
import importlib.util
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent.parent
HARNESS = TOOLS_DIR / "migration-harness.py"
sys.path.insert(0, str(TOOLS_DIR))
from _frontmatter import is_corpus_path, read_frontmatter  # noqa: E402

KEY = "owner_org_id"
LOCK = "_config/.migration-harness.lock"
JOURNAL = "_config/.migration-harness-journal.jsonl"


def _org(oid: str, state: str, relationship: str, name: str, extra: str = "") -> str:
    return (f"---\nentity_type: Organization\norganization_id: {oid}\nlifecycle_state: {state}\n"
            f"relationship: {relationship}\nprotection:\n- kind: name\n  value: {name}\n"
            f"  confidence: high\n{extra}---\n# {name}\n")


TREE = {
    "_config/org-a.md": _org("org-a", "active", "employer", "Organization A", "supersedes: org-a-old\n"),
    "_config/org-a-old.md": _org("org-a-old", "closed", "employer", "Organization A former"),
    "_config/org-b.md": _org("org-b", "active", "client", "Example Client"),
    "_config/port-a.md": "---\nentity_type: Portfolio\nportfolio_id: port-a\nlifecycle_state: active\n---\n",
    "proj-one/PROJECT.md": "---\nid: proj-one\nportfolio_id: port-a\nowner_org_id: org-a-old\n---\n# One\n",
    "proj-two/PROJECT.md": "---\nid: proj-two\nportfolio_id: port-a\n---\n# Two\n",
    "proj-one/01-Governance/raid.md": "---\nentity_type: RAID Item\nproject_id: proj-one\n---\n# RAID\n",
    "_pmo/people/person-a.md": "---\nentity_type: Person\nperson_id: person-a\n---\n# Person A\n",
    "_pmo/systems/sys-a.md": "---\r\nentity_type: System\r\nsystem_id: sys-a\r\n---\r\n# System A\r\n",
    "_pmo/vendors/vendor-a.md": "---\nentity_type: Vendor\nvendor_id: vendor-a\n---\n# Vendor A\n",
    "_pmo/terms.md": "---\ntitle: Terms\n---\n# Terms\n",
    "_pmo/initiatives/init-open.md": ("---\nentity_type: Strategic Initiative\nlifecycle_state: active\n"
                                      "sponsor: person-a\n---\n# Open initiative\n"),
    "_pmo/initiatives/init-done.md": ("---\nentity_type: Strategic Initiative\nlifecycle_state: completed\n"
                                      "sponsor: person-a\n---\n# Done initiative\n"),
}
THREE = ["_pmo/people/person-a.md", "_pmo/systems/sys-a.md", "_pmo/vendors/vendor-a.md"]


def _load_harness():
    name = "_test_migration_harness_api"
    spec = importlib.util.spec_from_file_location(name, HARNESS)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


H = _load_harness()


def build(base: Path, *, people: bool = True, extra=None, drop=()) -> Path:
    root = base / "projects"
    files = dict(TREE)
    if not people:
        files = {k: v for k, v in files.items() if not k.startswith("_pmo/people/")}
    files.update(extra or {})
    for rel in drop:
        files.pop(rel, None)
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    os.chmod(root / "_pmo/systems/sys-a.md", 0o640)
    return root.resolve()


def tree_hash(root: Path) -> dict:
    """Every regular file under root, hidden ones included: {rel: sha256}."""
    out = {}
    for dirpath, _d, names in os.walk(root):
        for n in names:
            p = Path(dirpath) / n
            out[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def run(root, *args):
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    proc = subprocess.run([sys.executable, str(HARNESS), "--root", str(root), *args],
                          capture_output=True, text=True, env=env, cwd=str(root.parent),
                          timeout=300)
    return proc.returncode, proc.stdout + proc.stderr


def digest_of(out: str) -> str:
    m = re.findall(r"^plan digest: ([0-9a-f]{64})$", out, flags=re.M)
    return m[-1] if m else ""


def run_id_of(out: str) -> str:
    m = re.search(r"run ([0-9]{8}T[0-9]{6}Z-[0-9a-f]{6})", out)
    return m.group(1) if m else ""


def apply_cli(root, *action):
    rc, out = run(root, *action)
    if rc != 0:
        return rc, out, ""
    rc, out = run(root, *action, "--apply", "--plan", digest_of(out))
    return rc, out, run_id_of(out)


def rollback_cli(root, run_id):
    rc, out = run(root, "--rollback", run_id)
    if rc != 0:
        return rc, out
    return run(root, "--rollback", run_id, "--apply", "--plan", digest_of(out))


def journal(root: Path, run_id: str) -> list:
    import json
    path = root / JOURNAL
    if not path.exists():
        return []
    events = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return [e for e in events if e["run_id"] == run_id]


def copies(root: Path) -> list:
    return sorted(p for p in root.rglob(".*") if ".pre-migration-" in p.name)


class Arm:
    def __init__(self):
        self.problems = []

    def check(self, cond, msg):
        if not cond:
            self.problems.append(msg)


ARMS = []


def arm(fn):
    ARMS.append(fn)
    return fn


@arm
def ac1_preview_default(tmp: Path, a: Arm):
    root = build(tmp)
    before = tree_hash(root)
    rc, out = run(root, "--set-key", "org-a", *THREE)
    a.check(rc == 0, f"preview exit {rc}: {out}")
    for rel in THREE:
        lines = [l for l in out.splitlines() if l.strip().startswith(rel)]
        a.check(len(lines) == 1 and "set owner_org_id: org-a" in lines[0] and "(CW-7)" in lines[0],
                f"no single change line with block and reason for {rel}")
    a.check(bool(digest_of(out)), "no plan digest line")
    a.check(tree_hash(root) == before, "the preview wrote something")
    a.check(not copies(root) and not (root / JOURNAL).exists() and not (root / LOCK).exists(),
            "a copy, journal or lock exists after a preview")
    rc, out = run(root, "--set-key", "org-a", *THREE, "--apply", "--plan", digest_of(out))
    a.check(rc == 0 and tree_hash(root)[THREE[0]] != before[THREE[0]],
            f"control: the previewed digest did not apply ({rc})")


@arm
def ac1_gate(tmp: Path, a: Arm):
    root = build(tmp)
    before = tree_hash(root)
    rc, out = run(root, "--set-key", "org-a", *THREE, "--apply")
    a.check(rc == 3, f"--apply with no --plan: exit {rc}")
    a.check(tree_hash(root) == before, "--apply with no --plan wrote something")
    rc, out = run(root, "--set-key", "org-a", *THREE)
    stale = digest_of(out)
    p = root / THREE[0]
    p.write_bytes(p.read_bytes() + b"edited after the preview\n")
    edited = tree_hash(root)
    rc, out = run(root, "--set-key", "org-a", *THREE, "--apply", "--plan", stale)
    a.check(rc == 3, f"a stale digest: exit {rc}")
    a.check(tree_hash(root) == edited, "a stale digest wrote something")
    rc, out, _ = apply_cli(root, "--set-key", "org-a", *THREE)
    a.check(rc == 0, f"control: the fresh digest did not apply ({rc}): {out}")


@arm
def ac2_copy_atomic_idempotent(tmp: Path, a: Arm):
    root = build(tmp)
    pre = {rel: (root / rel).read_bytes() for rel in THREE}
    inodes = {rel: os.stat(root / rel).st_ino for rel in THREE}
    rc, out, run_id = apply_cli(root, "--set-key", "org-a", *THREE)
    a.check(rc == 0 and run_id, f"apply exit {rc}: {out}")
    for rel in THREE:
        path = root / rel
        copy = path.parent / f".{path.name}.pre-migration-{run_id}"
        a.check(copy.is_file() and copy.read_bytes() == pre[rel], f"{rel}: no copy with the pre-bytes")
        a.check(os.stat(path).st_ino != inodes[rel], f"{rel}: the inode did not change (not replaced)")
        now = path.read_bytes()
        a.check(re.search(rb"^owner_org_id: org-a\r?$", now, flags=re.M) is not None,
                f"{rel}: no bare key line")
        diff = [d for d in difflib.ndiff(pre[rel].decode().splitlines(True), now.decode().splitlines(True))
                if d[:1] in "+-"]
        a.check(len(diff) == 1 and diff[0].startswith("+ owner_org_id: org-a"),
                f"{rel}: the copy differs from the file beyond the planned line: {diff}")
        a.check(not is_corpus_path(copy, root) and not copy.name.endswith(".md"),
                f"{copy.name} is a corpus path or ends in .md")
    sys_a = root / "_pmo/systems/sys-a.md"
    a.check((os.stat(sys_a).st_mode & 0o777) == 0o640, "mode 0640 did not survive")
    body = sys_a.read_bytes()
    a.check(body.count(b"\r\n") == body.count(b"\n"), "the CRLF record is no longer CRLF")
    settled = tree_hash(root)
    rc, out = run(root, "--set-key", "org-a", *THREE)
    a.check(rc == 0 and "nothing to change" in out, f"the second preview: exit {rc}: {out}")
    rc, out = run(root, "--set-key", "org-a", *THREE, "--apply", "--plan", digest_of(out))
    a.check(rc == 0 and tree_hash(root) == settled, "applying an empty plan wrote something")


@arm
def ac3_verify_rollback(tmp: Path, a: Arm):
    root = build(tmp / "one")
    pre = tree_hash(root)
    rc, out, run_id = apply_cli(root, "--set-key", "org-a", *THREE)
    a.check(rc == 0, f"apply exit {rc}: {out}")
    rc, out = run(root, "--verify", run_id)
    a.check(rc == 0 and "planned 3 = touched 3; no other change" in out, f"verify: {rc}: {out}")
    (root / "_pmo/people/.DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1")
    rc, out = run(root, "--verify", run_id)
    a.check(rc == 0, f"a .DS_Store in a touched folder failed verify: {out}")
    rc, out = run(root, "--rollback", run_id)
    a.check(rc == 0 and out.count("restore from its copy") == 3, f"rollback preview: {out}")
    rc, out = run(root, "--rollback", run_id, "--apply", "--plan", digest_of(out))
    a.check(rc == 0, f"rollback apply: {rc}: {out}")
    now = tree_hash(root)
    a.check(all(now[rel] == pre[rel] for rel in THREE), "a file is not at its pre-sha after rollback")
    # control: a touched file edited after apply makes rollback refuse and restore nothing
    root2 = build(tmp / "two")
    rc, out, run2 = apply_cli(root2, "--set-key", "org-a", *THREE)
    edited = root2 / THREE[0]
    edited.write_bytes(edited.read_bytes() + b"later work\n")
    mark = tree_hash(root2)
    rc, out = rollback_cli(root2, run2)
    a.check(rc == 1, f"control: rollback over a later edit: exit {rc}")
    a.check(tree_hash(root2) == mark, "control: the refused rollback restored something")


@arm
def ac4_held_lock(tmp: Path, a: Arm):
    root = build(tmp)
    (root / LOCK).write_text("held by hand\n")
    before = tree_hash(root)
    rc, out = run(root, "--set-key", "org-a", *THREE)
    rc, out = run(root, "--set-key", "org-a", *THREE, "--apply", "--plan", digest_of(out))
    a.check(rc == 3, f"a held lock: exit {rc}")
    a.check(".migration-harness.lock" in out and "delete" in out, f"the refusal names no lock or remedy: {out}")
    a.check(tree_hash(root) == before, "the population changed under a held lock")
    (root / LOCK).unlink()
    rc, out, _ = apply_cli(root, "--set-key", "org-a", *THREE)
    a.check(rc == 0 and not (root / LOCK).exists(), f"control: apply without the lock: {rc}, lock left")


@arm
def ac5_mutation(tmp: Path, a: Arm):
    def applied(name):
        root = build(tmp / name)
        rc, out, run_id = apply_cli(root, "--set-key", "org-a", *THREE)
        return root, run_id

    root, run_id = applied("control")
    rc, out = run(root, "--verify", run_id)
    a.check(rc == 0, f"control: unplanted verify: {rc}: {out}")

    root, run_id = applied("m1")
    p = root / THREE[0]
    p.write_bytes(p.read_bytes() + b"an extra line\n")
    rc, out = run(root, "--verify", run_id)
    a.check(rc == 1 and "V1:" in out and THREE[0] in out, f"M1 extra line: {rc}: {out}")

    root, run_id = applied("m2")
    p = root / THREE[0]
    p.write_bytes(p.read_bytes().replace(b"owner_org_id: org-a", b"owner_org_id: org-b"))
    rc, out = run(root, "--verify", run_id)
    a.check(rc == 1 and "V1:" in out and "owner_org_id" in out, f"M2 key altered: {rc}: {out}")

    root, run_id = applied("m3")
    p = root / "proj-two/PROJECT.md"
    p.write_bytes(p.read_bytes() + b"unplanned\n")
    rc, out = run(root, "--verify", run_id)
    a.check(rc == 1 and "V2:" in out and "proj-two/PROJECT.md" in out, f"M3 file outside the plan: {rc}: {out}")

    root, run_id = applied("m4")
    copy = copies(root)[0]
    copy.write_bytes(copy.read_bytes() + b"x")
    rc, out = run(root, "--verify", run_id)
    a.check(rc == 1 and "V3:" in out, f"M4 copy altered: {rc}: {out}")


@arm
def cw7_member_clear(tmp: Path, a: Arm):
    root = build(tmp)
    rc, out = run(root, "--set-key", "org-a", "_config/port-a.md")
    act = out.split("act: ", 1)[-1].split("plan digest:")[0]
    a.check(rc == 0 and "_config/port-a.md  set owner_org_id: org-a" in act
            and "proj-one/PROJECT.md  clear owner_org_id" in act,
            f"the portfolio act does not clear the member fallback in the same act: {out}")
    a.check("proj-two/PROJECT.md" not in out, "an unkeyed member was planned")
    rc, out = run(root, "--set-key", "org-a", "_config/port-a.md", "--apply", "--plan", digest_of(out))
    a.check(rc == 0, f"apply: {rc}: {out}")
    port, _ = read_frontmatter(root / "_config/port-a.md")
    one, _ = read_frontmatter(root / "proj-one/PROJECT.md")
    a.check(port.get(KEY) == "org-a" and KEY not in one,
            "the Portfolio is not keyed, or its member's org-a-old fallback was not cleared")


@arm
def cw7_member_stop(tmp: Path, a: Arm):
    member = "proj-three/PROJECT.md"
    root = build(tmp / "stop", extra={member: "---\nid: proj-three\nportfolio_id: port-a\nowner_org_id: org-b\n---\n"})
    before = tree_hash(root)
    rc, out = run(root, "--set-key", "org-a", "_config/port-a.md")
    a.check(rc == 1 and member in out, f"a member naming org-b: preview exit {rc}: {out}")
    rc, out = run(root, "--set-key", "org-a", "_config/port-a.md", "--apply", "--plan", digest_of(out))
    a.check(rc == 1, f"apply over the stop: exit {rc}")
    a.check(tree_hash(root) == before, "the stopped act wrote something")
    root2 = build(tmp / "control")
    rc, out, _ = apply_cli(root2, "--set-key", "org-a", "_config/port-a.md")
    a.check(rc == 0, f"control: without that member: {rc}: {out}")


@arm
def authority_refusals(tmp: Path, a: Arm):
    root = build(tmp / "tree")
    before = tree_hash(root)
    for label, args in (("a re-key to another organization", ("org-b", "proj-one/PROJECT.md")),
                        ("neutral on an entity", ("neutral", "_pmo/people/person-a.md")),
                        ("a key on a 01-08 file", ("org-a", "proj-one/01-Governance/raid.md")),
                        ("an unknown organization", ("org-z", "_pmo/people/person-a.md"))):
        rc, out = run(root, "--set-key", *args)
        a.check(rc == 1 and "STOP:" in out, f"{label}: exit {rc}")
    (tmp / "bare").mkdir()
    rc, out = run(tmp / "bare", "--set-key", "org-a", "x.md")
    a.check(rc == 2, f"a root with no _config/: exit {rc}")
    rc, out = run(TOOLS_DIR, "--set-key", "org-a", "README.md")
    a.check(rc == 2 and "platform repository" in out, f"a root inside this checkout: exit {rc}: {out}")
    a.check(tree_hash(root) == before, "a refused run wrote something")
    rc, out = run(root, "--set-key", "neutral", "_pmo/terms.md")
    a.check(rc == 0 and "_pmo/terms.md  set owner_org_id: neutral" in out,
            f"control: neutral on the terms page: {rc}: {out}")


def _create_key_plan(root: Path, person_first: bool = False):
    """Create org-c and person-new, and key the Person to org-c. `person_first` orders
    the creates as add-organization.py does, the operator's Person before the
    Organization record, so a rollback restores the Person before it sets the
    Organization record aside."""
    person = "_pmo/people/person-new.md"
    creates = (("_config/org-c.md",
                b"---\nentity_type: Organization\norganization_id: org-c\nlifecycle_state: active\n"
                b"relationship: self\nprotection: []\n---\n# Organization C\n"),
               (person, b"---\nentity_type: Person\nperson_id: person-new\n---\n# Person new\n"))
    if person_first:
        creates = creates[::-1]
    act = H.Act("key the new Person", (H.Change(person, "set", KEY, "org-c", "owner-key",
                                                "the operator's own Person in org-c"),))
    return person, creates, H.admit(H.Plan(root, "add-organization.py", (act,), (), (), creates))


@arm
def fb_create_then_key(tmp: Path, a: Arm):
    root = build(tmp, people=False)
    person, creates, plan = _create_key_plan(root)
    a.check(not plan.stops, f"the create-and-key plan stops: {plan.stops}")
    res = H.apply(plan, plan_digest=H.digest(plan))
    a.check(res["exit"] == 0, f"apply: {res['lines']}")
    kinds = [(e["event"], e.get("path")) for e in journal(root, res["run_id"])]
    want = [("intent", None), ("dir-created", "_pmo/people"), ("created", "_config/org-c.md"),
            ("created", person), ("changed", person), ("verified", None)]
    a.check(kinds == want, f"journal order {kinds}")
    scalars, _ = read_frontmatter(root / person)
    a.check(scalars.get(KEY) == "org-c", "the created Person does not carry the key")
    rc, out = run(root, "--verify", res["run_id"])
    a.check(rc == 0, f"--verify: {rc}: {out}")


@arm
def fb_v2_undeclared_create(tmp: Path, a: Arm):
    root = build(tmp, people=False)
    _person, _creates, plan = _create_key_plan(root)
    res = H.apply(plan, plan_digest=H.digest(plan))
    rc, out = run(root, "--verify", res["run_id"])
    a.check(rc == 0, f"control: the declared creates were reported: {out}")
    (root / "_pmo/people/stray.md").write_text("---\nentity_type: Person\nperson_id: stray\n---\n")
    rc, out = run(root, "--verify", res["run_id"])
    a.check(rc == 1 and "_pmo/people/stray.md" in out, f"an undeclared create: {rc}: {out}")


@arm
def fb_rollback_retires_create(tmp: Path, a: Arm):
    root = build(tmp / "one", people=False)
    person, creates, plan = _create_key_plan(root)
    res = H.apply(plan, plan_digest=H.digest(plan))
    run_id = res["run_id"]
    files_before = len(tree_hash(root))
    rc, out = rollback_cli(root, run_id)
    a.check(rc == 0, f"rollback: {rc}: {out}")
    created = dict(creates)
    for rel in (person, "_config/org-c.md"):
        p = root / rel
        aside = p.parent / f".{p.name}.rolled-back-{run_id}"
        a.check(not p.exists() and aside.is_file() and aside.read_bytes() == created[rel],
                f"{rel} was not set aside with its created bytes")
    a.check((root / "_pmo/people").is_dir(), "the folder the run created was removed")
    a.check(len(tree_hash(root)) == files_before, "a file was deleted by the rollback")
    rc, out, _ = apply_cli(root, "--set-key", "neutral", "_pmo/terms.md")
    a.check(rc == 0, f"the gate did not clear after the rollback: {rc}: {out}")
    # control: a create edited after the run makes rollback refuse and change nothing
    root2 = build(tmp / "two", people=False)
    _p, _c, plan2 = _create_key_plan(root2)
    res2 = H.apply(plan2, plan_digest=H.digest(plan2))
    org = root2 / "_config/org-c.md"
    org.write_bytes(org.read_bytes() + b"edited after the run\n")
    mark = tree_hash(root2)
    rc, out = rollback_cli(root2, res2["run_id"])
    a.check(rc == 1 and tree_hash(root2) == mark, f"control: rollback over an edited create: {rc}")


@arm
def fa_initiative_sponsor(tmp: Path, a: Arm):
    root = build(tmp)

    def plan_for(rel):
        acts = (H.Act("move the initiative sponsor", (
            H.Change(rel, "clear", "sponsor", None, "initiative-sponsor", "two organizations (CW-9)"),
            H.Change(rel, "set", "sponsor_external", "Example Client sponsor", "initiative-sponsor",
                     "two organizations (CW-9)"))),)
        sha = hashlib.sha256((root / rel).read_bytes()).hexdigest()
        return H.admit(H.Plan(root, "add-organization.py", acts, (), ((rel, sha),)))

    done = "_pmo/initiatives/init-done.md"
    before = tree_hash(root)
    refused = plan_for(done)
    a.check(refused.stops and "STOP:" in H.preview(refused), "control: CW-9 on a completed initiative was admitted")
    res = H.apply(refused, plan_digest=H.digest(refused))
    a.check(res["exit"] == 1 and tree_hash(root) == before, "control: the refused act wrote something")
    rel = "_pmo/initiatives/init-open.md"
    original = (root / rel).read_bytes()
    plan = plan_for(rel)
    res = H.apply(plan, plan_digest=H.digest(plan))
    a.check(res["exit"] == 0, f"apply: {res['lines']}")
    scalars, _ = read_frontmatter(root / rel)
    a.check("sponsor" not in scalars and scalars.get("sponsor_external") == "Example Client sponsor",
            f"the initiative reads {scalars}")
    a.check(("changed", rel) in [(e["event"], e.get("path")) for e in journal(root, res["run_id"])],
            "the act is not journaled")
    rc, out = rollback_cli(root, res["run_id"])
    a.check(rc == 0 and (root / rel).read_bytes() == original, f"rollback is not byte for byte: {rc}: {out}")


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
    not as root, so an arm that plants it checks this rather than passing vacuously."""
    probe = folder / ".write-probe"
    try:
        fd = os.open(probe, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except OSError:
        return True
    os.close(fd)
    os.unlink(probe)
    return False


@arm
def dt_write_error_relative(tmp: Path, a: Arm):
    """A write the OS refuses, on apply and on rollback, is reported with the record's
    path relative to --root: no absolute machine path and no traceback, and exit 1."""
    rel, folder_rel = "_pmo/systems/sys-a.md", "_pmo/systems"

    root = build(tmp / "apply")
    original = (root / rel).read_bytes()
    rc, out = run(root, "--set-key", "org-a", rel)
    a.check(rc == 0 and digest_of(out), f"apply limb: preview exit {rc}: {out}")
    folder = root / folder_rel
    mode = stat.S_IMODE(folder.stat().st_mode)
    os.chmod(folder, 0o555)
    try:
        bites = unwritable(folder)
        if bites:
            rc, out = run(root, "--set-key", "org-a", rel, "--apply", "--plan", digest_of(out))
    finally:
        os.chmod(folder, mode)
    a.check(bites, "apply limb: the read-only plant does not bite here (root?); nothing is graded")
    if bites:
        a.check(rc == 1, f"apply limb: a refused write exits {rc}, not 1: {out[-400:]}")
        a.check(not leaks(out, tmp, TOOLS_DIR),
                f"apply limb: the output names {leaks(out, tmp, TOOLS_DIR)}: {out[-400:]}")
        a.check(folder_rel + "/" in out and "interrupted" in out,
                f"apply limb: the message names neither the record nor the interrupted run: {out[-400:]}")
        a.check((root / rel).read_bytes() == original, "apply limb: the record changed")

    root = build(tmp / "rollback")
    original = (root / rel).read_bytes()
    rc, out, rid = apply_cli(root, "--set-key", "org-a", rel)
    a.check(rc == 0 and rid, f"rollback limb: apply exit {rc}: {out}")
    rc, out = run(root, "--rollback", rid)
    folder = root / folder_rel
    mode = stat.S_IMODE(folder.stat().st_mode)
    os.chmod(folder, 0o555)
    try:
        bites = unwritable(folder)
        if bites:
            rc, out = run(root, "--rollback", rid, "--apply", "--plan", digest_of(out))
    finally:
        os.chmod(folder, mode)
    a.check(bites, "rollback limb: the read-only plant does not bite here (root?); nothing is graded")
    if bites:
        a.check(rc == 1, f"rollback limb: a refused write exits {rc}, not 1: {out[-400:]}")
        a.check(not leaks(out, tmp, TOOLS_DIR),
                f"rollback limb: the output names {leaks(out, tmp, TOOLS_DIR)}: {out[-400:]}")
        a.check(f"run {rid}" in out and rel in out,
                f"rollback limb: the message names neither the run nor the record: {out[-400:]}")
        a.check(not (root / LOCK).exists(), "rollback limb: the stopped rollback left the lock held")
    rc, out = rollback_cli(root, rid)
    a.check(rc == 0 and (root / rel).read_bytes() == original,
            f"control: with the mode restored the rollback does not complete: {rc}: {out[-400:]}")


def unreadable(path: Path) -> bool:
    """True when `path` cannot be opened for reading: the mode-000 plant bites. It does
    not as root, so an arm that plants it checks this rather than passing vacuously."""
    try:
        with open(path, "rb"):
            return False
    except OSError:
        return True


@arm
def dt_read_error_relative(tmp: Path, a: Arm):
    """A read the OS refuses, on --verify, on the --rollback preview and on --rollback
    --apply, is reported with the record's path relative to --root: no absolute machine
    path and no traceback, exit 1, and no lock left."""
    rel = "_pmo/systems/sys-a.md"
    root = build(tmp)
    original = (root / rel).read_bytes()
    rc, out, rid = apply_cli(root, "--set-key", "org-a", rel)
    a.check(rc == 0 and rid, f"apply exit {rc}: {out}")
    rc, out = run(root, "--rollback", rid)
    plan = digest_of(out)
    a.check(rc == 0 and plan, f"rollback preview exit {rc}: {out}")
    commands = (("verify", ("--verify", rid)), ("rollback preview", ("--rollback", rid)),
                ("rollback apply", ("--rollback", rid, "--apply", "--plan", plan)))
    record = root / rel
    mode = stat.S_IMODE(record.stat().st_mode)
    os.chmod(record, 0)
    results = []
    try:
        bites = unreadable(record)
        if bites:
            results = [(name, *run(root, *args)) for name, args in commands]
    finally:
        os.chmod(record, mode)
    a.check(bites, "the mode-000 plant does not bite here (root?); nothing is graded")
    for name, rc, out in results:
        a.check(rc == 1, f"{name}: a refused read exits {rc}, not 1: {out[-400:]}")
        a.check(not leaks(out, tmp, TOOLS_DIR),
                f"{name}: the output names {leaks(out, tmp, TOOLS_DIR)}: {out[-400:]}")
        a.check(f"run {rid}" in out and rel in out,
                f"{name}: the message names neither the run nor the record: {out[-400:]}")
        a.check(not (root / LOCK).exists(), f"{name}: the lock is left")
    rc, out = run(root, "--verify", rid)
    a.check(rc == 0, f"control: with the mode restored --verify exits {rc}: {out[-400:]}")
    rc, out = rollback_cli(root, rid)
    a.check(rc == 0 and (root / rel).read_bytes() == original,
            f"control: with the mode restored the rollback does not complete: {rc}: {out[-400:]}")


@arm
def walker_dot_segment_twin(tmp: Path, a: Arm):
    """The harness's project-record walk asks _frontmatter.is_corpus_path, as the other
    corpus walkers do: the same member bytes under a dot-leading folder are not a
    member, so a portfolio act plans the visible twin only."""
    member = "---\nid: proj-x\nportfolio_id: port-a\nowner_org_id: org-a-old\n---\n# X\n"
    visible, hidden = "proj-x/PROJECT.md", ".archive/proj-x/PROJECT.md"
    root = build(tmp, extra={visible: member, hidden: member})
    a.check(is_corpus_path(root / visible, root) and not is_corpus_path(root / hidden, root),
            "control: the shared predicate does not split the twins")
    rc, out = run(root, "--set-key", "org-a", "_config/port-a.md")
    act = out.split("act: ", 1)[-1].split("plan digest:")[0]
    a.check(rc == 0 and f"{visible}  clear owner_org_id" in act,
            f"control: the visible twin is not planned: {rc}: {out}")
    a.check(".archive/" not in out, f"the dot-segment twin is planned: {out}")
    rc, out = run(root, "--set-key", "org-a", "_config/port-a.md", "--apply", "--plan", digest_of(out))
    a.check(rc == 0, f"apply: {rc}: {out}")
    scalars, _ = read_frontmatter(root / visible)
    a.check(KEY not in scalars, "the visible twin's fallback key was not cleared")
    a.check((root / hidden).read_text(encoding="utf-8") == member, "the dot-segment twin changed")


def _org_field_run(root: Path, end_date: str) -> dict:
    """One verified org-field run on _config/org-b.md, through the API."""
    rel = "_config/org-b.md"
    sha = hashlib.sha256((root / rel).read_bytes()).hexdigest()
    act = H.Act("set the end date", (H.Change(rel, "set", "end_date", end_date, "org-field",
                                              "the engagement ends"),))
    plan = H.admit(H.Plan(root, "add-organization.py", (act,), (), ((rel, sha),)))
    return H.apply(plan, plan_digest=H.digest(plan))


@arm
def qa02_rollback_rechecks_under_lock(tmp: Path, a: Arm):
    """--rollback --apply acts only on what it reads once it holds the lock. (a) A second
    run that lands between the preview's digest check and the lock is not overwritten:
    the rollback refuses with exit 3, names the record, changes nothing and leaves no
    lock, and the second run still verifies. (b) A record edited after the rollback's
    first restore stops it there, exit 1, the edit kept. (c) Control: with nothing
    injected the same rollbacks complete. (d) A created record the rollback only sets
    aside, edited after its first restore, stops it at that record before the
    set-aside, exit 1, the edit kept in place."""
    real_lock, real_restore = H._take_lock, H._restore_from_copy

    # (a) a second harness run between the classification and the lock.
    rel = "_config/org-b.md"
    root = build(tmp / "a")
    first = _org_field_run(root, "2026-12-02")
    rid = first["run_id"]
    a.check(first["exit"] == 0 and rid, f"(a) run 1: {first['lines']}")
    plan = digest_of(H.rollback_preview(root, rid))
    seen = {}

    def interleaved(root_, run_id, producer):
        if run_id == rid and "second" not in seen:
            seen["second"] = _org_field_run(root, "2026-12-03")
            seen["bytes"], seen["mark"] = (root / rel).read_bytes(), tree_hash(root)
            seen["journal"] = journal(root, rid)
        return real_lock(root_, run_id, producer)

    H._take_lock = interleaved
    try:
        res = H.rollback(root, rid, plan_digest=plan)
    finally:
        H._take_lock = real_lock
    second = seen.get("second") or {}
    a.check(second.get("exit") == 0 and second.get("run_id"),
            f"(a) control: the injected run did not apply: {second.get('lines')}")
    text = "\n".join(res["lines"])
    a.check(res["exit"] == 3, f"(a) a rollback over a run that landed before its lock exits "
                              f"{res['exit']}, not 3: {text}")
    a.check(rel in text and "the tree moved since the rollback preview" in text
            and "preview again" in text, f"(a) the refusal does not name the record: {text}")
    a.check((root / rel).read_bytes() == seen.get("bytes"),
            "(a) the rollback overwrote the injected run's change")
    a.check(tree_hash(root) == seen.get("mark"), "(a) the refused rollback changed the tree")
    a.check(journal(root, rid) == seen.get("journal"), "(a) the refused rollback journalled")
    a.check(not (root / LOCK).exists(), "(a) the lock is left")
    if second.get("run_id"):
        rc, out = run(root, "--verify", second["run_id"])
        a.check(rc == 0, f"(a) the injected run no longer verifies: {rc}: {out[-400:]}")

    # (b) a record edited after the rollback's first restore.
    pair = ["_pmo/people/person-a.md", "_pmo/vendors/vendor-a.md"]
    root = build(tmp / "b")
    rc, out, rid = apply_cli(root, "--set-key", "org-a", *pair)
    a.check(rc == 0 and rid, f"(b) run 1: {rc}: {out}")
    plan = digest_of(H.rollback_preview(root, rid))
    later = {}

    def restore_then_edit(root_, rel_, run_id):
        real_restore(root_, rel_, run_id)
        if not later:
            other = pair[1] if rel_ == pair[0] else pair[0]
            path = root / other
            path.write_bytes(path.read_bytes() + b"a later edit\n")
            later["rel"], later["bytes"] = other, path.read_bytes()

    H._restore_from_copy = restore_then_edit
    try:
        res = H.rollback(root, rid, plan_digest=plan)
    finally:
        H._restore_from_copy = real_restore
    text = "\n".join(res["lines"])
    a.check(res["exit"] == 1, f"(b) a record edited mid-rollback exits {res['exit']}, not 1: {text}")
    a.check(f"stopped at {later.get('rel')}" in text and "1 restored and 0 set aside" in text,
            f"(b) the stop does not name the record and its counts: {text}")
    a.check(later.get("rel") and (root / later["rel"]).read_bytes() == later["bytes"],
            "(b) the rollback overwrote the later edit")
    a.check(not (root / LOCK).exists(), "(b) the lock is left")

    # (d) a created record that is only set aside, edited after the first restore.
    org = "_config/org-c.md"
    root = build(tmp / "d", people=False)
    _person, _creates, made = _create_key_plan(root, person_first=True)
    run1 = H.apply(made, plan_digest=H.digest(made))
    rid = run1["run_id"]
    a.check(run1["exit"] == 0 and rid, f"(d) run 1: {run1['lines']}")
    preview = H.rollback_preview(root, rid)
    a.check(f"  {org}  set aside as " in preview,
            f"(d) control: {org} is not a set-aside-only record: {preview}")
    plan = digest_of(preview)
    aside = {}

    def restore_then_edit_aside(root_, rel_, run_id):
        real_restore(root_, rel_, run_id)
        if not aside:
            path = root / org
            path.write_bytes(path.read_bytes() + b"a later edit\n")
            aside["bytes"] = path.read_bytes()

    H._restore_from_copy = restore_then_edit_aside
    try:
        res = H.rollback(root, rid, plan_digest=plan)
    finally:
        H._restore_from_copy = real_restore
    text = "\n".join(res["lines"])
    a.check(aside, "(d) control: no restore ran before the set-aside, so nothing was edited")
    a.check(res["exit"] == 1, f"(d) a set-aside record edited mid-rollback exits {res['exit']}, "
                              f"not 1: {text}")
    a.check(f"stopped at {org}" in text and "1 restored and 1 set aside" in text,
            f"(d) the stop does not name the record and its counts: {text}")
    a.check((root / org).is_file() and (root / org).read_bytes() == aside.get("bytes"),
            "(d) the rollback set the edited record aside")
    a.check(not (root / LOCK).exists(), "(d) the lock is left")

    # (c) control: the same three rollbacks, nothing injected.
    for label, root in (("a", build(tmp / "c1")), ("b", build(tmp / "c2")),
                        ("d", build(tmp / "c3", people=False))):
        before = tree_hash(root)
        if label == "a":
            rid = _org_field_run(root, "2026-12-02")["run_id"]
        elif label == "d":
            _p, _c, made = _create_key_plan(root, person_first=True)
            rid = H.apply(made, plan_digest=H.digest(made))["run_id"]
        else:
            _rc, _out, rid = apply_cli(root, "--set-key", "org-a", *pair)
        res = H.rollback(root, rid, plan_digest=digest_of(H.rollback_preview(root, rid)))
        after = tree_hash(root)
        off = [k for k, v in before.items() if after.get(k) != v]
        a.check(res["exit"] == 0 and not off and not (root / LOCK).exists(),
                f"(c) control {label}: exit {res['exit']}, not at before state {off}: {res['lines']}")


@arm
def dr4b_run_id_modes_redacted(tmp: Path, a: Arm):
    """A run applied with redact=True, as the add-organization migration applies it,
    prints redacted in the run-id modes too: --verify, the --rollback preview and
    --rollback --apply name its record by its label, on success, after a later edit and
    on a read the OS refuses, and print no organization id, record path or value.
    Control: the same commands over a run applied without it name the record."""
    org = "_config/organization-a.md"
    block = ("- kind: name", "  value: Organization A", "  confidence: high",
             "- kind: domain", "  value: sample-domain.example", "  confidence: fuzzy")
    secret = ("organization-a", "Organization A", "sample-domain.example")

    def outputs(name, redact):
        root = build(tmp / name, extra={org: _org("organization-a", "active", "employer",
                                                  "Organization A")})
        sha = hashlib.sha256((root / org).read_bytes()).hexdigest()
        act = H.Act("move flat-list entries into protection", (H.Change(
            org, "set", "protection", block, "org-field", "flat-list entries move into protection"),))
        plan = H.admit(H.Plan(root, "add-organization.py", (act,), (), ((org, sha),)))
        kw = {"redact": True, "labels": {org: "organization 1"}} if redact else {}
        res = H.apply(plan, plan_digest=H.digest(plan), **kw)
        rid = res["run_id"]
        a.check(res["exit"] == 0 and rid, f"{name}: apply: {res['lines']}")
        seen = [run(root, "--verify", rid)]
        kept = (root / org).read_bytes()
        (root / org).write_bytes(kept + b"a later edit\n")
        seen += [run(root, "--verify", rid), rollback_cli(root, rid)]
        (root / org).write_bytes(kept)
        mode = stat.S_IMODE((root / org).stat().st_mode)
        os.chmod(root / org, 0)
        try:
            bites = unreadable(root / org)
            if bites:
                seen += [run(root, "--verify", rid), run(root, "--rollback", rid)]
        finally:
            os.chmod(root / org, mode)
        a.check(bites, f"{name}: the mode-000 plant does not bite here (root?); nothing is graded")
        seen.append(rollback_cli(root, rid))
        return [rc for rc, _out in seen], "\n".join(out for _rc, out in seen)

    red_codes, red = outputs("redacted", True)
    plain_codes, plain = outputs("plain", False)
    want = [0, 1, 1, 1, 1, 0]
    a.check(red_codes == want and plain_codes == want,
            f"exit codes: redacted {red_codes}, plain {plain_codes}, want {want}")
    a.check(org in plain, "control: the plain run's output does not name its record")
    a.check(not [s for s in secret if s in red],
            f"the redacted output carries {[s for s in secret if s in red]}")
    for line in ("V1: organization 1: ", "  organization 1  FOREIGN EDIT",
                 "organization 1: changed since the run (a foreign edit)",
                 "stopped: Permission denied: organization 1.", "  organization 1  restore from its copy",
                 "rolled back: 1 restored"):
        a.check(line in red, f"the redacted output lacks {line!r}")


def main() -> int:
    failed = 0
    for fn in ARMS:
        a = Arm()
        with tempfile.TemporaryDirectory(prefix="test-migration-harness-") as tmp:
            try:
                fn(Path(tmp).resolve(), a)
            except Exception as exc:     # an arm that raises has failed
                a.problems.append(f"raised {type(exc).__name__}: {exc}")
        if a.problems:
            failed += 1
            print(f"FAIL {fn.__name__}: " + "; ".join(a.problems))
        else:
            print(f"PASS {fn.__name__}")
    print(f"test_migration_harness: {len(ARMS) - failed}/{len(ARMS)} arms pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
