#!/usr/bin/env python3
"""test_resolve_run_organization.py — drives the per-run organization resolver's CLI
end to end, on temp copies of the composer fixtures, beside the composer's own CLI.

WHY THIS SUITE EXISTS, AND WHY IT IS NOT THE TOOL'S OWN SELF-TEST. The resolver's
self-test exercises resolve_run() as a function. This suite runs what a surface runs:
the resolver's command line, its exit codes and its answer line, and where the
composer decides the same question, the composer's command line beside it. Each arm
plants the property it tests beside a control that shows the arm can pass:

  * the rungs, in order (ac1_rung_named, ac1_rung_anchor, ac1_rung_only_active), a
    named superseded organization served by its chain head (ac1_named_superseded),
    and every stop, none of which falls back to a later rung (ac1_stop_*,
    ac1_named_unreadable);
  * zero or one organization is inert and reads no owner key, anchor or rollup
    (ac2_inert_*); with two or more, un-migrated data is the one stop, before any rung,
    decided on the complete shared list even under rollup drift (ac2_unmigrated_stop,
    ac2_stop_precedes_rungs, ac2_shared_complete_under_drift);
  * two or more active organizations and no input is `choose`, none is `no-active`,
    and --json carries twelve keys (ac3_*);
  * the anchor rung reads a keyless project's portfolio by the composer's own rule,
    the one active portfolio, through the composer's binding function (parity_one_active_*,
    parity_explicit_key_kept);
  * the check order, and the disagreeing pair that exits 33 (ac6_*);
  * the three appended columns and the partition they state, and an archived
    Portfolio record in neither `portfolios` nor `unowned` (ac7_*);
  * a relative --project joins --root (ac8_*);
  * the resolver and the composer answer alike (parity_scoped, parity_closed,
    parity_only_active, parity_stop_message); usage and path errors (err_*); the
    resolver re-derives nothing and reaches into nothing private (struct_*); and the
    composer is unchanged (composer_selftest);
  * the served tracker read, tracker_config_emit_served in the hooks' tracker reader,
    applies the resolver's answer (consumer_tracker_*). Each arm runs a copy of the
    reader placed where hook_publish_set() deploys it, then copies with one behaviour
    broken, and prints what each broken copy did under a `  broken copy` line. No arm
    reads the live operator config: HOME and the config root are temp folders.

Every tree is a temp copy outside the checkout; the suite adds no fixture file.
Stdlib-only; Python 3.9 floor. No self-test flag and no top-level placement, both
deliberate: either would pull this file into the self-test manifest's scope globs.
The CLAUDECODE variable is cleared for every subprocess. Prints PASS <arm> or
FAIL <arm>: <diagnostic>, and exits 1 on any failure. Name arms to run only those:

    python3 core/deploy/tools/tests/test_resolve_run_organization.py [arm ...]
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
TOOL = TOOLS_DIR / "resolve-run-organization.py"
COMPOSER = TOOLS_DIR / "compose-portfolio.py"
TWO_ORG = TESTS_DIR / "fixtures" / "portfolio-composer-two-organization"
SINGLE = TESTS_DIR / "fixtures" / "portfolio-composer-single-portfolio"

AS_OF = "2026-12-04"
FIELDS = ("class", "reason", "organization_id", "lifecycle_state", "rung",
          "organization_count", "active_organizations", "chain", "portfolios", "unowned")
JSON_KEYS = set(FIELDS) | {"notices", "exit_code"}
P_A, P_B = "_config/port-a/portfolio-record.md", "_config/port-b/portfolio-record.md"
O_A, O_B = "_config/org-a.md", "_config/org-b.md"
PRJ_A, PRJ_B = "proj-a/PROJECT.md", "proj-b/PROJECT.md"
ROLLUP_A = "proj-a/04-PMO-Operations/proj-a_Rollup.md"
ROLLUP_B = "proj-b/04-PMO-Operations/proj-b_Rollup.md"
KEY = "owner_org_id"
UNKEYED = ((P_A, KEY, None), (P_B, KEY, None))
STOP_TEXT = ("un-migrated organization data", "add-organization tool")
ORG_SEGMENT = re.compile(r"Organization: (\S+)(?: \[(closed|archived)\])? \((\d+) organizations\)")
POLLUTED_SEGMENT = re.compile(r"PROJECT\.md portfolio_id polluted \(remove the inline comment\): ([^;]+);")
ACTIVE_DUPLICATE_B = ("---\nid: port-b-old\nentity_type: Portfolio\nlifecycle_state: active\n"
                      "portfolio_id: port-b\nowner_org_id: org-a\n---\n# Portfolio record (test)\n")
PORT_C = ("---\nid: port-c\nentity_type: Portfolio\nlifecycle_state: active\n"
          "portfolio_id: port-c\n---\n# Portfolio record (test)\n")
PERSON = ("---\nentity_type: Person\nperson_id: p-x\nfull_name: \"Person X (test)\"\n"
          f"{KEY}: org-a\n---\n# Person X\n")


# --------------------------------------------------------------------------- #
# Trees, runs and reads.
# --------------------------------------------------------------------------- #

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


def tree(tmp: Path, src: Path = TWO_ORG, *, edits=(), drop=(), plant=None,
         name: str = "projects") -> Path:
    """A temp copy of a fixture. The committed fixture is never written."""
    root = tmp / name
    shutil.copytree(src, root)
    for rel in drop:
        (root / rel).unlink()
    for rel, key, value in edits:
        fm(root / rel, key, value)
    for rel, text in (plant or {}).items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    return root.resolve()


def one_org(tmp: Path, name: str = "projects") -> Path:
    """One organization: org-b's record gone, both Portfolio keys gone."""
    return tree(tmp, drop=(O_B,), edits=UNKEYED, name=name)


def superseded(tmp: Path, name: str = "projects") -> Path:
    """org-a2 supersedes org-a through the `supersedes:` scalar; port-a still names org-a."""
    text = (TWO_ORG / O_A).read_text(encoding="utf-8")
    text = text.replace("id: org-a\n", "id: org-a2\n", 1).replace(
        "organization_id: org-a\n", "organization_id: org-a2\nsupersedes: org-a\n", 1)
    return tree(tmp, plant={"_config/org-a2.md": text}, name=name)


def near_miss_rollup(root: Path) -> None:
    """A rollup whose type key carries an inline comment: rollup contract drift."""
    path = root / ROLLUP_A
    text = path.read_text(encoding="utf-8")
    cut = re.sub(r"(?m)^(entity_type: .*)$", r"\1   # note", text, count=1)
    assert cut != text
    path.write_text(cut, encoding="utf-8")


def _env() -> dict:
    return {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}


def run_raw(*args, cwd=None) -> tuple:
    proc = subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True,
                          env=_env(), cwd=str(cwd) if cwd else None, timeout=300)
    return proc.returncode, proc.stdout, proc.stderr


def run(root: Path, *args, cwd=None) -> tuple:
    """The resolver on `root`, from a working directory that is not `root`."""
    return run_raw("--root", str(root), *args, cwd=cwd or root.parent)


def run_composer(root: Path, *args) -> tuple:
    proc = subprocess.run([sys.executable, str(COMPOSER), "--root", str(root), "--as-of", AS_OF,
                           *args], capture_output=True, text=True, env=_env(),
                          cwd=str(root.parent), timeout=300)
    return proc.returncode, proc.stdout, proc.stderr


def answer(out: str) -> dict:
    cells = out.rstrip("\n").split("\t")
    return dict(zip(FIELDS, cells)) if len(cells) == len(FIELDS) and "\n" not in out.strip() else {}


def served(err: str) -> tuple:
    m = ORG_SEGMENT.search(err)
    return (m.group(1), m.group(2)) if m else (None, None)


def own_scalars(path: Path) -> dict:
    """The test's own frontmatter reader (oracle): top-level `key: value` lines."""
    text = path.read_text(encoding="utf-8")
    end = text.index("\n---\n", 3)
    out = {}
    for line in text[4:end].split("\n"):
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


ARMS = []


def arm(fn):
    ARMS.append(fn)
    return fn


def expect(problems: list, cond, msg: str) -> None:
    if not cond:
        problems.append(msg)


def got(rc, out, err) -> str:
    return f"rc {rc}, stdout {out.strip()!r}, stderr {err.strip()[-240:]!r}"


def check(p: list, result: tuple, want_rc: int, **want) -> dict:
    """Expect an exit code and named answer fields; returns the parsed answer."""
    rc, out, err = result
    a = answer(out)
    expect(p, rc == want_rc and all(a.get(k) == v for k, v in want.items()),
           f"want {want_rc} {want}; {got(rc, out, err)}")
    return a


# --------------------------------------------------------------------------- #
# AC-1 — the rungs and the stops.
# --------------------------------------------------------------------------- #

@arm
def ac1_rung_named(tmp: Path) -> list:
    p, root = [], tree(tmp)
    check(p, run(root, "--org", "org-b"), 0, **{"class": "resolved", "organization_id": "org-b",
                                                "rung": "named"})
    check(p, run(root, "--org", "org-a"), 0, organization_id="org-a", rung="named")
    return p


@arm
def ac1_rung_anchor(tmp: Path) -> list:
    p, root = [], tree(tmp)
    check(p, run(root, "--project", str(root / "proj-b")), 0, organization_id="org-b", rung="anchor")
    check(p, run(root, "--project", str(root / "proj-a")), 0, organization_id="org-a", rung="anchor")
    return p


@arm
def ac1_rung_only_active(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=((O_B, "lifecycle_state", "closed"),))
    check(p, run(root), 0, organization_id="org-a", rung="only-active", active_organizations="org-a")
    return p


@arm
def ac1_named_superseded(tmp: Path) -> list:
    p, root = [], superseded(tmp)
    a = check(p, run(root, "--org", "org-a"), 0, organization_id="org-a2", rung="named")
    expect(p, a.get("chain") == "org-a,org-a2", f"chain {a.get('chain')!r}")
    return p


def _stop_named(tmp: Path, state: str) -> list:
    p, root = [], tree(tmp, edits=((O_A, "lifecycle_state", state),))
    check(p, run(root, "--org", "org-a"), 31, **{"class": "inactive", "reason": state,
                                                 "organization_id": "org-a", "rung": "named",
                                                 "chain": "-", "portfolios": "-"})
    return p


@arm
def ac1_stop_named_closed(tmp: Path) -> list:
    return _stop_named(tmp, "closed")


@arm
def ac1_stop_named_archived(tmp: Path) -> list:
    return _stop_named(tmp, "archived")


@arm
def ac1_stop_anchor_inactive(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=((O_A, "lifecycle_state", "closed"),))
    check(p, run(root, "--project", str(root / "proj-a")), 31,
          **{"class": "inactive", "organization_id": "org-a", "rung": "anchor"})
    return p


@arm
def ac1_stop_anchor_unassigned(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=((P_B, KEY, None),))
    check(p, run(root, "--project", str(root / "proj-b")), 11,
          **{"class": "unassigned", "reason": "unkeyed", "organization_id": "-", "rung": "anchor"})
    return p


def _stop_anchor(tmp: Path, want_rc: int, reason: str, *, value=None, plant=None) -> list:
    edits = ((P_B, KEY, value),) if value is not None else ()
    p, root = [], tree(tmp, edits=edits, plant=plant)
    check(p, run(root, "--project", str(root / "proj-b")), want_rc,
          **{"class": "unreadable", "reason": reason, "organization_id": "-", "rung": "anchor"})
    return p


@arm
def ac1_stop_anchor_polluted(tmp: Path) -> list:
    return _stop_anchor(tmp, 12, "polluted", value="org-b # note")


@arm
def ac1_stop_anchor_unresolved(tmp: Path) -> list:
    return _stop_anchor(tmp, 13, "unresolved", value="org-ghost")


@arm
def ac1_stop_anchor_conflicting(tmp: Path) -> list:
    """Two ACTIVE records of port-b naming different organizations. (An archived second
    record is a § 7 conflicting-states configuration error, exit 2, not a key conflict.)"""
    return _stop_anchor(tmp, 14, "conflicting",
                        plant={"_config/port-b-old/portfolio-record.md": ACTIVE_DUPLICATE_B})


@arm
def ac1_stop_anchor_neutral(tmp: Path) -> list:
    return _stop_anchor(tmp, 15, "neutral", value="neutral")


@arm
def ac1_named_unreadable(tmp: Path) -> list:
    p, root = [], tree(tmp)
    for value, rc, reason in (("Org-A", 12, "polluted"), ("org-ghost", 13, "unresolved"),
                              ("neutral", 15, "neutral")):
        check(p, run(root, "--org", value), rc, reason=reason, rung="named", organization_id="-")
    return p


# --------------------------------------------------------------------------- #
# AC-2 — inert at one organization or none; the one stop.
# --------------------------------------------------------------------------- #

@arm
def ac2_inert_zero(tmp: Path) -> list:
    p, root = [], tree(tmp, SINGLE)
    check(p, run(root), 10, **{"class": "neutral", "rung": "inert", "organization_count": "0"})
    check(p, run(root, "--project", str(root / "proj-alpha")), 10, rung="inert")
    rc, out, err = run(tree(tmp, name="control"))
    expect(p, rc != 10, f"control: the two-organization copy is inert too; {got(rc, out, err)}")
    return p


@arm
def ac2_inert_one(tmp: Path) -> list:
    p, root = [], one_org(tmp)
    check(p, run(root, "--project", str(root / "proj-a")), 0,
          organization_id="org-a", rung="inert", organization_count="1", chain="-", unowned="-")
    return p


@arm
def ac2_inert_no_walk(tmp: Path) -> list:
    p, root = [], one_org(tmp)
    near_miss_rollup(root)
    rc, out, err = run(root)
    expect(p, rc == 0 and "drift" not in err, f"inert walked the rollups; {got(rc, out, err)}")
    control = tree(tmp, name="control")
    near_miss_rollup(control)
    rc, out, err = run(control)
    expect(p, "rollup contract drift" in err, f"control: no drift notice at two; {got(rc, out, err)}")
    return p


@arm
def ac2_unmigrated_stop(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=UNKEYED)
    rc, out, err = run(root)
    expect(p, rc == 2 and out == "" and all(t in err for t in STOP_TEXT), got(rc, out, err))
    rc, out, err = run(tree(tmp, name="control"))
    expect(p, rc == 30, f"control: the keyed copy stops; {got(rc, out, err)}")
    return p


@arm
def ac2_stop_precedes_rungs(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=UNKEYED)
    for args in (("--org", "org-a"), ("--project", str(root / "proj-a"))):
        rc, out, err = run(root, *args)
        expect(p, rc == 2 and out == "" and STOP_TEXT[1] in err, f"{args[0]}: {got(rc, out, err)}")
    return p


@arm
def ac2_shared_complete_under_drift(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=UNKEYED, plant={"_pmo/people/p-x.md": PERSON})
    near_miss_rollup(root)
    rc, out, err = run(root)
    expect(p, rc == 30 and "rollup contract drift" in err,
           f"the keyed Person was lost under drift; {got(rc, out, err)}")
    return p


@arm
def ac2_ended_damage_counted(tmp: Path) -> list:
    """A damaged file of org-a's is named while org-a is active, and again after a reopen. In
    between, with org-a closed or archived, the notice and the refusal count it, on both streams."""
    p = []
    for n, state in enumerate(("active", "closed", "archived", "active")):
        ended = state != "active"
        root = tree(tmp, name=f"rollup-{n}", edits=((O_A, "lifecycle_state", state),))
        near_miss_rollup(root)
        for args in (("--org", "org-b"), ("--org", "org-b", "--json")):
            rc, out, err = run(root, *args)
            said = "1 damaged rollup(s) of a closed or archived organization, set aside" in err
            expect(p, (rc, said, "proj-a" in out + err) == (0, ended, not ended),
                   f"a rollup, {state}, {args[2:]}: {got(rc, out, err)}")
        root = tree(tmp, name=f"record-{n}", edits=((O_A, "lifecycle_state", state), (P_A, "lifecycle_state", "zz-state")))
        rc, out, err = run(root, "--org", "org-b")
        said = f"organization org-a [{state}]: 1 damaged Portfolio record(s), not named here" in err
        expect(p, (rc, out, said, "port-a" in err or "zz-state" in err) == (2, "", ended, not ended),
               f"a record, {state}: {got(rc, out, err)}")
    return p


@arm
def ac2_inert_named_judged(tmp: Path) -> list:
    p = []
    check(p, run(tree(tmp, SINGLE), "--org", "org-x"), 13, reason="unresolved", rung="named")
    root = one_org(tmp, name="one")
    check(p, run(root, "--org", "org-a"), 0, organization_id="org-a", rung="inert")
    check(p, run(root, "--org", "org-b"), 13, reason="unresolved", organization_id="-")
    return p


# --------------------------------------------------------------------------- #
# AC-3 — choose, no-active, JSON.
# --------------------------------------------------------------------------- #

@arm
def ac3_choose(tmp: Path) -> list:
    p, root = [], tree(tmp)
    check(p, run(root), 30, **{"class": "choose", "organization_id": "-", "rung": "-",
                               "active_organizations": "org-a,org-b"})
    check(p, run(root, "--org", "org-a"), 0, organization_id="org-a")
    return p


@arm
def ac3_no_active(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=((O_A, "lifecycle_state", "closed"),
                                   (O_B, "lifecycle_state", "closed")))
    check(p, run(root), 32, **{"class": "no-active", "organization_id": "-",
                               "active_organizations": "-"})
    return p


@arm
def ac3_json(tmp: Path) -> list:
    p, root = [], tree(tmp)
    rc, out, err = run(root, "--json")
    obj = json.loads(out) if rc == 30 else {}
    expect(p, set(obj) == JSON_KEYS and len(obj) == 12, f"keys {sorted(obj)}; {got(rc, out, err)}")
    expect(p, obj.get("exit_code") == 30 and obj.get("class") == "choose"
           and obj.get("active_organizations") == ["org-a", "org-b"]
           and obj.get("organization_id") is None and obj.get("chain") is None
           and obj.get("portfolios") is None and obj.get("unowned") == [], f"values {obj}")
    return p


# --------------------------------------------------------------------------- #
# AC-5 — the anchor rung reads the project's effective portfolio, as the composer does.
# --------------------------------------------------------------------------- #

def _one_active(tmp: Path, *edits) -> Path:
    return tree(tmp, edits=((P_B, "lifecycle_state", "archived"),) + edits)


@arm
def parity_one_active_keyless(tmp: Path) -> list:
    p, root = [], _one_active(tmp, (PRJ_A, "portfolio_id", None))
    check(p, run(root, "--project", str(root / "proj-a")), 0, organization_id="org-a", rung="anchor")
    rc, out, err = run_composer(root, "--portfolio", "port-a")
    expect(p, rc == 0 and served(err) == ("org-a", None), f"composer {rc}: {err.strip()[-300:]}")
    return p


@arm
def parity_one_active_own_key(tmp: Path) -> list:
    """The review's P-A3: a keyless project carrying its own key for another organization."""
    p, root = [], _one_active(tmp, (PRJ_A, "portfolio_id", None), (PRJ_A, KEY, "org-b"))
    check(p, run(root, "--project", str(root / "proj-a")), 0, organization_id="org-a", rung="anchor")
    rc, out, err = run_composer(root, "--portfolio", "port-a")
    expect(p, rc == 0 and served(err) == ("org-a", None), f"composer {rc}: {err.strip()[-300:]}")
    return p


@arm
def parity_one_active_polluted_key(tmp: Path) -> list:
    p, root = [], _one_active(tmp, (PRJ_A, "portfolio_id", "port-a # note"))
    rc, out, err = run(root, "--project", str(root / "proj-a"))
    check(p, (rc, out, err), 12, reason="polluted", rung="anchor", organization_id="-")
    expect(p, "portfolio_id is polluted" in err, f"no polluted notice: {err.strip()[-200:]}")
    rc, out, err = run_composer(root, "--portfolio", "port-a")
    m = POLLUTED_SEGMENT.search(err)
    expect(p, rc == 0 and m is not None and m.group(1).strip() == "proj-a",
           f"composer does not hold proj-a as polluted: {err.strip()[-300:]}")
    return p


@arm
def parity_explicit_key_kept(tmp: Path) -> list:
    """Control: an explicit key naming the archived portfolio is kept, never replaced by
    the one active portfolio."""
    p, root = [], _one_active(tmp)
    check(p, run(root, "--project", str(root / "proj-b")), 0, organization_id="org-b", rung="anchor")
    return p


# --------------------------------------------------------------------------- #
# AC-6 — the check order and the disagreeing pair.
# --------------------------------------------------------------------------- #

@arm
def ac6_order_config_before_inert(tmp: Path) -> list:
    dup = (TWO_ORG / O_A).read_text(encoding="utf-8")
    p, root = [], tree(tmp, drop=(O_B,), plant={"_config/org-a-copy.md": dup})
    rc, out, err = run(root)
    expect(p, rc == 2 and out == "" and "V-ORG-02" in err, got(rc, out, err))
    check(p, run(tree(tmp, drop=(O_B,), name="control")), 0, rung="inert")
    return p


@arm
def ac6_order_inert_before_path(tmp: Path) -> list:
    p = []
    check(p, run(one_org(tmp), "--project", str(tmp / "projects" / "no-such")), 0, rung="inert")
    check(p, run(tree(tmp, SINGLE, name="zero"), "--project", "no-such"), 10, rung="inert")
    return p


@arm
def ac6_order_stop_before_path(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=UNKEYED)
    rc, out, err = run(root, "--project", str(root / "no-such"))
    expect(p, rc == 2 and STOP_TEXT[1] in err, got(rc, out, err))
    return p


@arm
def ac6_order_path_before_rungs(tmp: Path) -> list:
    p, root = [], tree(tmp)
    for args in (("--org", "org-a", "--project", str(root / "no-such")),
                 ("--project", str(root / "no-such"))):
        rc, out, err = run(root, *args)
        expect(p, rc == 3 and out == "", f"{args}: {got(rc, out, err)}")
    return p


@arm
def ac6_order_rung_stop_before_mismatch(tmp: Path) -> list:
    p = []
    root = tree(tmp, edits=((O_A, "lifecycle_state", "closed"),))
    check(p, run(root, "--org", "org-a", "--project", str(root / "proj-b")), 31,
          **{"class": "inactive", "rung": "named"})
    root = tree(tmp, edits=((P_B, KEY, None),), name="anchor-stop")
    check(p, run(root, "--org", "org-a", "--project", str(root / "proj-b")), 11,
          **{"class": "unassigned", "rung": "anchor"})
    return p


@arm
def ac6_mismatch_exit_33(tmp: Path) -> list:
    p, root = [], tree(tmp)
    check(p, run(root, "--org", "org-a", "--project", str(root / "proj-b")), 33,
          **{"class": "mismatch", "reason": "named=org-a;anchor=org-b", "organization_id": "-",
             "rung": "-", "chain": "-", "portfolios": "-"})
    return p


@arm
def ac6_agree_exit_0(tmp: Path) -> list:
    p, root = [], tree(tmp)
    check(p, run(root, "--org", "org-b", "--project", str(root / "proj-b")), 0,
          organization_id="org-b", rung="named", portfolios="port-b")
    return p


@arm
def ac6_agree_by_chain_head(tmp: Path) -> list:
    p, root = [], superseded(tmp)
    check(p, run(root, "--org", "org-a", "--project", str(root / "proj-a")), 0,
          organization_id="org-a2", rung="named")
    return p


@arm
def ac6_mismatch_inert_at_one_org(tmp: Path) -> list:
    p, root = [], one_org(tmp)
    check(p, run(root, "--org", "org-a", "--project", str(root / "proj-b")), 0,
          organization_id="org-a", rung="inert")
    return p


# --------------------------------------------------------------------------- #
# AC-7 — chain, portfolios, unowned; the partition.
# --------------------------------------------------------------------------- #

def _json(root: Path, *args) -> dict:
    rc, out, _err = run(root, "--json", *args)
    try:
        return json.loads(out)
    except ValueError:
        return {"exit_code": rc, "raw": out}


@arm
def ac7_columns_t0(tmp: Path) -> list:
    p, root = [], tree(tmp)
    check(p, run(root, "--org", "org-a"), 0, chain="org-a", portfolios="port-a", unowned="-")
    check(p, run(root, "--org", "org-b"), 0, chain="org-b", portfolios="port-b", unowned="-")
    check(p, run(root), 30, chain="-", portfolios="-", unowned="-")
    obj = _json(root, "--org", "org-a")
    expect(p, (obj.get("chain"), obj.get("portfolios"), obj.get("unowned"))
           == (["org-a"], ["port-a"], []), f"json {obj}")
    return p


@arm
def ac7_columns_t1(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=((P_B, KEY, None),))
    check(p, run(root, "--org", "org-a"), 0, portfolios="port-a", unowned="port-b:unkeyed")
    check(p, run(root), 30, unowned="port-b:unkeyed")
    obj = _json(root, "--org", "org-a")
    expect(p, obj.get("unowned") == [{"portfolio_id": "port-b", "disposition": "unkeyed"}],
           f"json {obj}")
    return p


@arm
def ac7_columns_t2(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=((P_B, KEY, "org-ghost"),))
    check(p, run(root, "--org", "org-a"), 0, portfolios="port-a", unowned="port-b:unresolved")
    obj = _json(root, "--org", "org-a")
    expect(p, obj.get("unowned") == [{"portfolio_id": "port-b", "disposition": "unresolved"}],
           f"json {obj}")
    return p


@arm
def ac7_columns_t3(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=((P_B, KEY, "org-a"),))
    check(p, run(root, "--org", "org-a"), 0, chain="org-a", portfolios="port-a,port-b", unowned="-")
    check(p, run(root, "--org", "org-b"), 0, portfolios="-")
    obj = _json(root, "--org", "org-b")
    expect(p, obj.get("portfolios") == [], f"json {obj}")
    return p


@arm
def ac7_partition_one_closed(tmp: Path) -> list:
    """Every active Portfolio is in exactly one of: an active organization's
    `portfolios`, `unowned`, or a closed organization's portfolios (which no list
    reports). The expectation is read by the test's own reader, not the resolver's."""
    p, root = [], tree(tmp, edits=((O_B, "lifecycle_state", "closed"),),
                       plant={"_config/port-c/portfolio-record.md": PORT_C})
    records = [own_scalars(f) for f in sorted((root / "_config").glob("*/portfolio-record.md"))]
    orgs = {own_scalars(f).get("organization_id"): own_scalars(f).get("lifecycle_state")
            for f in sorted((root / "_config").glob("*.md"))}
    active = {r["portfolio_id"] for r in records if r.get("lifecycle_state") == "active"}
    closed_owned = {r["portfolio_id"] for r in records if r.get("lifecycle_state") == "active"
                    and orgs.get(r.get(KEY)) in ("closed", "archived")}
    base = answer(run(root)[1])
    owned = {}
    for org in [o for o in base.get("active_organizations", "-").split(",") if o != "-"]:
        a = answer(run(root, "--org", org)[1])
        owned[org] = {x for x in a.get("portfolios", "-").split(",") if x != "-"}
    unowned = {x.split(":")[0] for x in base.get("unowned", "-").split(",") if x != "-"}
    lists = list(owned.values()) + [unowned, closed_owned]
    union = set().union(*lists)
    expect(p, union == active and sum(len(s) for s in lists) == len(active),
           f"not a partition: owned {owned}, unowned {unowned}, closed {closed_owned}, "
           f"active {active}")
    expect(p, owned.get("org-a") == {"port-a"} and unowned == {"port-c"}
           and closed_owned == {"port-b"}, f"owned {owned}, unowned {unowned}")
    return p


def _port_b_state(tmp: Path, state: str) -> tuple:
    """Two trees with port-b's lifecycle_state set to `state`: one where port-b keeps
    its owner key (org-b), one where the key is removed. The arm and its control differ
    only in `state`."""
    keyed = tree(tmp, edits=((P_B, "lifecycle_state", state),), name="keyed")
    unkeyed = tree(tmp, edits=((P_B, "lifecycle_state", state), (P_B, KEY, None)),
                   name="unkeyed")
    return keyed, unkeyed


@arm
def ac7_inactive_portfolio_excluded(tmp: Path) -> list:
    """Contract § 8.6 builds `portfolios` and `unowned` over ACTIVE Portfolio records
    only, so an archived record is in neither list, keyed or not. A Portfolio record is
    `active` or `archived`; any other state is a configuration error (exit 2) that never
    reaches the lists. The control is ac7_inactive_portfolio_control."""
    p, (keyed, unkeyed) = [], _port_b_state(tmp, "archived")
    check(p, run(keyed, "--org", "org-b"), 0, organization_id="org-b", portfolios="-",
          unowned="-")
    check(p, run(keyed, "--org", "org-a"), 0, portfolios="port-a", unowned="-")
    check(p, run(unkeyed, "--org", "org-a"), 0, portfolios="port-a", unowned="-")
    check(p, run(unkeyed), 30, unowned="-")
    obj = _json(keyed, "--org", "org-b")
    expect(p, (obj.get("portfolios"), obj.get("unowned")) == ([], []), f"json {obj}")
    return p


@arm
def ac7_inactive_portfolio_control(tmp: Path) -> list:
    """The same two trees with port-b active: org-b's `portfolios` when keyed, and
    `unowned` as `unkeyed` when not, so ac7_inactive_portfolio_excluded can fail."""
    p, (keyed, unkeyed) = [], _port_b_state(tmp, "active")
    check(p, run(keyed, "--org", "org-b"), 0, organization_id="org-b", portfolios="port-b",
          unowned="-")
    check(p, run(unkeyed, "--org", "org-a"), 0, portfolios="port-a", unowned="port-b:unkeyed")
    check(p, run(unkeyed), 30, unowned="port-b:unkeyed")
    return p


# --------------------------------------------------------------------------- #
# AC-8 — a relative --project joins --root.
# --------------------------------------------------------------------------- #

@arm
def ac8_relative_project(tmp: Path) -> list:
    p, root = [], tree(tmp)
    elsewhere = tmp / "elsewhere"
    elsewhere.mkdir()
    rel = run(root, "--project", "proj-b", cwd=elsewhere)
    absolute = run(root, "--project", str(root / "proj-b"), cwd=elsewhere)
    expect(p, rel == absolute, f"relative {got(*rel)} vs absolute {got(*absolute)}")
    check(p, rel, 0, organization_id="org-b", rung="anchor")
    return p


@arm
def ac8_relative_project_zero_org(tmp: Path) -> list:
    p, root = [], tree(tmp, SINGLE)
    elsewhere = tmp / "elsewhere"
    elsewhere.mkdir()
    check(p, run(root, "--project", "proj-alpha", cwd=elsewhere), 10, rung="inert")
    return p


# --------------------------------------------------------------------------- #
# Parity with the composer.
# --------------------------------------------------------------------------- #

@arm
def parity_scoped(tmp: Path) -> list:
    p, root = [], tree(tmp)
    for portfolio, project in (("port-a", "proj-a"), ("port-b", "proj-b")):
        rc, _out, err = run_composer(root, "--portfolio", portfolio)
        a = answer(run(root, "--project", str(root / project))[1])
        expect(p, rc == 0 and served(err)[0] is not None and served(err)[0] == a.get("organization_id"),
               f"{portfolio}: composer {served(err)} vs resolver {a.get('organization_id')!r}")
    return p


@arm
def parity_closed(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=((O_A, "lifecycle_state", "closed"),))
    rc, _out, err = run_composer(root, "--portfolio", "port-a")
    expect(p, rc == 0 and served(err) == ("org-a", "closed"), f"composer {served(err)}")
    check(p, run(root, "--project", str(root / "proj-a")), 31, organization_id="org-a",
          lifecycle_state="closed")
    return p


@arm
def parity_only_active(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=((P_A, "lifecycle_state", "archived"),
                                   (P_B, "lifecycle_state", "archived"),
                                   (O_B, "lifecycle_state", "closed")), drop=(ROLLUP_B,))
    rc, _out, err = run_composer(root)
    expect(p, rc == 0 and served(err) == ("org-a", None), f"composer {rc} {served(err)}")
    check(p, run(root), 0, organization_id="org-a", rung="only-active")
    return p


@arm
def parity_stop_message(tmp: Path) -> list:
    p, root = [], tree(tmp, edits=UNKEYED)
    crc, _out, cerr = run_composer(root, "--portfolio", "port-a")
    rc, _out, err = run(root)
    prefix = "resolve-run-organization: "
    message = err.strip()[len(prefix):] if err.startswith(prefix) else ""
    expect(p, crc == 2 and rc == 2 and message and message in cerr,
           f"the stop messages differ: resolver {err.strip()!r} composer {cerr.strip()!r}")
    return p


# --------------------------------------------------------------------------- #
# Usage and path errors.
# --------------------------------------------------------------------------- #

@arm
def err_no_root(tmp: Path) -> list:
    p = []
    rc, out, err = run_raw(cwd=tmp)
    expect(p, rc == 2 and out == "" and "--root" in err, got(rc, out, err))
    return p


@arm
def err_missing_root(tmp: Path) -> list:
    p = []
    rc, out, err = run_raw("--root", str(tmp / "nope"), cwd=tmp)
    expect(p, rc == 3 and out == "", got(rc, out, err))
    return p


@arm
def err_empty_org(tmp: Path) -> list:
    p = []
    rc, out, err = run(tree(tmp), "--org", "")
    expect(p, rc == 2 and out == "" and "--org" in err, got(rc, out, err))
    return p


@arm
def err_anchor_outside_root(tmp: Path) -> list:
    p, root = [], tree(tmp)
    outside = tmp / "outside"
    outside.mkdir()
    rc, out, err = run(root, "--project", str(outside))
    expect(p, rc == 3 and out == "", got(rc, out, err))
    return p


@arm
def err_project_config_dir(tmp: Path) -> list:
    p, root = [], tree(tmp)
    rc, out, err = run(root, "--project", str(root / "_config"))
    expect(p, rc == 3 and out == "", got(rc, out, err))
    return p


@arm
def err_project_missing_file(tmp: Path) -> list:
    """A path that does not exist inside an existing project is refused, not resolved."""
    p, root = [], tree(tmp)
    rc, out, err = run(root, "--project", str(root / "proj-b" / "no-such.md"))
    expect(p, rc == 3 and out == "", got(rc, out, err))
    return p


@arm
def err_duplicate_org_id(tmp: Path) -> list:
    dup = (TWO_ORG / O_A).read_text(encoding="utf-8")
    p, root = [], tree(tmp, plant={"_config/org-a-copy.md": dup})
    rc, out, err = run(root)
    expect(p, rc == 2 and out == "" and "V-ORG-02" in err, got(rc, out, err))
    return p


# --------------------------------------------------------------------------- #
# Structure — each probe beside a planted control that shows it can fire.
# --------------------------------------------------------------------------- #

HEAD_DEF = re.compile(r"(?m)^\s*def\s+\w*head\w*\s*\(")
PRIVATE_CALL = re.compile(r"\b\w+\._[A-Za-z]")


def _source() -> str:
    return TOOL.read_text(encoding="utf-8")


@arm
def struct_no_head_def(tmp: Path) -> list:
    p, src = [], _source()
    expect(p, not HEAD_DEF.findall(src), f"a def re-derives chain heads: {HEAD_DEF.findall(src)}")
    planted = src + "\ndef chain_heads(orgs):\n    return orgs\n"
    expect(p, len(HEAD_DEF.findall(planted)) == 1, "sensitivity: the planted def is not found")
    return p


@arm
def struct_no_private_call(tmp: Path) -> list:
    p, src = [], _source()
    expect(p, not PRIVATE_CALL.findall(src), f"a private reach-in: {PRIVATE_CALL.findall(src)}")
    planted = src + "\n_ = cp._own_project_record(\n"
    expect(p, len(PRIVATE_CALL.findall(planted)) == 1, "sensitivity: the planted call is not found")
    return p


@arm
def struct_no_frontmatter(tmp: Path) -> list:
    p, src = [], _source()
    expect(p, src.count("_frontmatter") == 0, "the resolver names _frontmatter")
    planted = src + "\nfrom _frontmatter import read\n"
    expect(p, planted.count("_frontmatter") == 1, "sensitivity: the planted import is not found")
    return p


@arm
def struct_composer_delegates(tmp: Path) -> list:
    p = []
    src = COMPOSER.read_text(encoding="utf-8")
    tree_ = ast.parse(src)
    fns = {n.name: n for n in tree_.body if isinstance(n, ast.FunctionDef)}
    stop_src = ast.get_source_segment(src, fns["organization_stop"]) if "organization_stop" in fns else ""
    expect(p, src.count("shared_n =") == 1 and "shared_n =" in (stop_src or ""),
           f"shared_n = occurs {src.count('shared_n =')} time(s), not once inside organization_stop")

    def calls_stop(fn) -> bool:
        # A call to the module-level name itself: compose()'s own closure is named
        # `_organization_stop`, so a substring test would pass with the delegation gone.
        return any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                   and n.func.id == "organization_stop" for n in ast.walk(fn))

    expect(p, "compose" in fns and calls_stop(fns["compose"]),
           "compose() does not call the module-level organization_stop()")
    control = ast.parse("def compose():\n    def _organization_stop():\n        return None\n"
                        "    return _organization_stop()\n").body[0]
    expect(p, not calls_stop(control), "sensitivity: the closure's own name reads as the delegation")
    return p


@arm
def composer_selftest(tmp: Path) -> list:
    p = []
    proc = subprocess.run([sys.executable, str(COMPOSER), "--self-test"], capture_output=True,
                          text=True, env=_env(), cwd=str(tmp), timeout=600)
    m = re.search(r"self-test OK \((.*)\)\s*$", proc.stdout, re.MULTILINE)
    labels = set(m.group(1).split(" / ")) if m else set()
    expect(p, proc.returncode == 0 and {"organization-byte-identity",
                                        "single-portfolio-unchanged"} <= labels,
           f"rc {proc.returncode}: {(proc.stdout + proc.stderr).strip()[-400:]}")
    return p


# --------------------------------------------------------------------------- #
# The served tracker read (tracker_config_emit_served), fed the resolver's answers.
# --------------------------------------------------------------------------- #

REPO = TOOLS_DIR.parents[2]
DEPLOY = REPO / "core" / "deploy" / "deploy.sh"
READER = "core/hooks/lib/tracker-config.sh"
FILING_GUARD = REPO / "core" / "hooks" / "block-scope-segregation.sh"


class Reader(NamedTuple):
    """One copy of the tracker reader, and the temp folder its shell runs in."""
    lib: Path
    home: Path


def published(text: str) -> str:
    """Where hook_publish_set() deploys the reader, below the hooks folder; "" without one row."""
    rows = re.findall(rf'^\s*"{re.escape(READER)}\|\|\|([^|"]+)\|\|\|[^|"]+\|\|\|exact"$', text, re.M)
    return rows[0] if len(rows) == 1 else ""


def place(tmp: Path, name: str = "intact", old: str = "", new: str = "") -> Reader:
    """The reader at its deployed destination under `name`, with `old` replaced if given."""
    text = (REPO / READER).read_text(encoding="utf-8")
    if old:
        assert text.count(old) == 1, f"{name}: {text.count(old)} places match {old!r}"
        text = text.replace(old, new)
    dest = published(DEPLOY.read_text(encoding="utf-8"))
    assert dest, "hook_publish_set() has no one row for the tracker reader"
    lib = tmp / name / ".claude" / "hooks" / dest
    lib.parent.mkdir(parents=True)
    lib.write_text(text, encoding="utf-8")
    return Reader(lib, tmp / name)


def shell(reader: Reader, *call, script: str = '"$@"') -> tuple:
    """One call in a shell that sourced the reader. HOME and the config root are temp folders."""
    proc = subprocess.run(
        ["/bin/bash", "-c", f'set -uo pipefail; . "$1"; shift; {script}', "reader", str(reader.lib), *call],
        capture_output=True, text=True, cwd=str(reader.home), timeout=60,
        env={**_env(), "HOME": str(reader.home), "PMO_PLATFORM_CONFIG_ROOT": str(reader.home / "config")})
    return proc.returncode, proc.stdout.splitlines(), proc.stderr


def block(tid: str, org: str = "", scope: str = "private") -> str:
    return (f'[trackers.{tid}]\nplatform = "github"\nidentifier = "example/{tid}"\nscope = "{scope}"\n'
            + (f'organization = "{org}"\n' if org else ""))


def config(*blocks) -> str:
    return "\n".join(('[identity]\noperator_name = "Example Operator"\n',
                      '[trackers]\ndefault_id = "one"\n', *blocks))


def rows(*tids) -> list:
    return [f"{t}\tgithub\texample/{t}\tprivate" for t in tids]


MIXED = config(block("one", "org-a"), block("two", "org-b"), block("three"), block("four", "org-a"))
MIXED_ROWS = [r + "\t" + o for r, o in zip(rows("one", "two", "three", "four"),
                                           ("org-a", "org-b", "", "org-a"))]
UNKEYED_CONFIG = config(block("one"), block("two"))


def ask(root: Path, *args) -> tuple:
    """The resolver's exit status and line, as a shell caller holds them."""
    rc, out, _ = run(root, *args)
    return str(rc), out.rstrip("\n")


def config_file(reader: Reader, text) -> str:
    path = reader.home / "operator.toml"
    if text is None:
        return str(reader.home / "absent.toml")
    path.write_text(text, encoding="utf-8")
    return str(path)


def reads(reader: Reader, cases) -> list:
    """Run (label, (status, line), config text, wanted status, wanted rows); return what differs."""
    out = []
    for label, (rc, line), text, want, want_rows in cases:
        st, printed, _ = shell(reader, "tracker_config_emit_served", rc, line, config_file(reader, text))
        if (st, printed) != (want, want_rows):
            out.append(f"{label}: status {st}, rows {printed}; want {want}, {want_rows}")
    return out


def prove(tmp: Path, p: list, judge, plants: dict) -> list:
    """`judge` finds nothing wrong with the reader, and something wrong with each broken copy. A
    copy whose awk does not parse is refused: a crash there would read as `no answer`."""
    p += judge(place(tmp))
    for i, (label, (old, new)) in enumerate(plants.items()):
        copy = place(tmp, f"broken-{i}", old, new)
        _, _, err = shell(copy, script='/usr/bin/awk "$_TC_SERVED_PROG" /dev/null; '
                                       '/usr/bin/awk -v MODE=emit "$_TC_PROG" /dev/null')
        expect(p, "error" not in err.lower(), f"broken copy {label!r} does not parse: {err[-200:]}")
        wrong = judge(copy)
        expect(p, wrong, f"broken copy {label!r} still passes")
        if wrong:
            print(f"  broken copy, {label} -> {wrong[0][:260]}")
    return p


@arm
def consumer_tracker_served_named(tmp: Path) -> list:
    p, both = [], tree(tmp)
    one_active = tree(tmp, edits=((O_B, "lifecycle_state", "closed"),), name="one-active")
    asked = {"named": (ask(both, "--org", "org-a"), rows("one", "four")),
             "named, the other": (ask(both, "--org", "org-b"), rows("two")),
             "anchor": (ask(both, "--project", str(both / "proj-b")), rows("two")),
             "only-active": (ask(one_active), rows("one", "four"))}
    for label, ((rc, line), _) in asked.items():
        expect(p, rc == "0" and answer(line).get("rung") == label.split(",")[0], f"{label}: {rc} {line!r}")

    def judge(reader: Reader) -> list:
        out = reads(reader, [(k, a, MIXED, 0, want) for k, (a, want) in asked.items()])
        _, every, _ = shell(reader, "tracker_config_emit", config_file(reader, MIXED))
        return out + ([] if every == MIXED_ROWS else [f"the existing emit prints {every}"])

    return prove(tmp, p, judge, {
        "every block is served": ('mode = "served"', 'mode = "all"'),
        "a block with no key is served": ('(ORG[i] != "" && (ORG[i] in CHAIN))',
                                          '(ORG[i] == "" || (ORG[i] in CHAIN))'),
        "the anchor rung is not served": ('A[5] == "anchor"', 'A[5] == "-"'),
        "the only-active rung is not served": ('A[5] == "only-active"', 'A[5] == "-"'),
        "the existing emit leaves a block out": ('if (MODE == "emit") printf',
                                                 'if (MODE == "emit" && org != "") printf')})


@arm
def consumer_tracker_choose_none(tmp: Path) -> list:
    p, both = [], tree(tmp)
    closed = (O_A, "lifecycle_state", "closed")
    asked = {
        30: ask(both),
        31: ask(tree(tmp, edits=(closed,), name="closed"), "--org", "org-a"),
        32: ask(tree(tmp, edits=(closed, (O_B, "lifecycle_state", "closed")), name="none-active")),
        33: ask(both, "--org", "org-a", "--project", str(both / "proj-b")),
        12: ask(both, "--org", "Org-A"), 13: ask(both, "--org", "org-ghost"),
        15: ask(both, "--org", "neutral"), 3: ask(both, "--project", str(both / "proj-ghost")),
        2: ask(tree(tmp, edits=UNKEYED, name="unmigrated")),
    }
    unkeyed = tree(tmp, edits=((P_B, KEY, None),), name="unkeyed")
    asked[11] = ask(unkeyed, "--project", str(unkeyed / "proj-b"))
    twice = tree(tmp, plant={"_config/port-b-old/portfolio-record.md": ACTIVE_DUPLICATE_B}, name="twice")
    asked[14] = ask(twice, "--project", str(twice / "proj-b"))
    expect(p, all(rc == str(want) for want, (rc, _) in asked.items()), f"the resolver's stops: {asked}")
    served_ = ask(both, "--org", "org-a")

    def judge(reader: Reader) -> list:
        return reads(reader, [(f"exit {want}", a, MIXED, 1, []) for want, a in asked.items()]
                     + [("control, served", served_, MIXED, 0, rows("one", "four"))])

    return prove(tmp, p, judge, {
        "a stop serves every block": ('mode = "none"; n = 0', 'mode = "all"; n = 0'),
        "a stop reads as answered": ('if (mode == "none") exit 1', 'if (mode == "none") exit 0')})


@arm
def consumer_tracker_inert_all(tmp: Path) -> list:
    p = []
    asked = {"no organization": ask(tree(tmp, SINGLE)), "one organization": ask(one_org(tmp, name="one"))}
    expect(p, [(rc, answer(line).get("rung")) for rc, line in asked.values()]
           == [("10", "inert"), ("0", "inert")], f"the resolver's inert answers: {asked}")

    def judge(reader: Reader) -> list:
        return reads(reader, [c for k, a in asked.items() for c in (
            (k, a, MIXED, 0, rows("one", "two", "three", "four")),
            (f"{k}, no block keyed", a, UNKEYED_CONFIG, 0, rows("one", "two")))])

    return prove(tmp, p, judge, {
        "exit 10 is no answer": ('|| (rc == "10" && A[1] == "neutral")', ""),
        "one organization is no answer": ('(rc == "0" && A[1] == "resolved") ||', ""),
        "a block with no key is left out": ('mode == "all" || (', '(mode == "all" && ORG[i] != "") || ('),
        "keys are asked for": ('mode == "served" && n > 0', 'n > 0')})


@arm
def consumer_tracker_inert_class(tmp: Path) -> list:
    """Every block is served only on the two answers the resolver gives on that rung: class
    `resolved` with exit 0, and class `neutral` with exit 10."""
    p, none, one = [], ask(tree(tmp, SINGLE)), ask(one_org(tmp, name="one"))
    expect(p, [(rc, answer(line).get("class"), answer(line).get("rung")) for rc, line in (none, one)]
           == [("10", "neutral", "inert"), ("0", "resolved", "inert")], f"the resolver's inert answers: {none}, {one}")

    def classed(rc: str, cls: str) -> tuple:
        return rc, "\t".join([cls] + one[1].split("\t")[1:])

    others = {f"exit {rc}, class {cls}": classed(rc, cls) for rc, cls in (
        ("0", "neutral"), ("0", "inactive"), ("0", "-"), ("0", ""), ("10", "resolved"), ("10", "ambiguous"))}

    def judge(reader: Reader) -> list:
        every = rows("one", "two", "three", "four")
        return reads(reader, [("control, exit 0", one, MIXED, 0, every), ("control, exit 10", none, MIXED, 0, every)]
                     + [(k, a, MIXED, 1, []) for k, a in others.items()])

    return prove(tmp, p, judge, {
        "the class is not read with exit 0": ('(rc == "0" && A[1] == "resolved")', '(rc == "0")'),
        "the class is not read with exit 10": ('(rc == "10" && A[1] == "neutral")', '(rc == "10")')})


@arm
def consumer_tracker_unmigrated_status(tmp: Path) -> list:
    p, asked = [], ask(tree(tmp), "--org", "org-a")

    def judge(reader: Reader) -> list:
        return reads(reader, [
            ("no block keyed", asked, UNKEYED_CONFIG, 2, []),
            ("one block keyed to another", asked, config(block("one"), block("two", "org-b")), 0, []),
            ("no block at all", asked, config(), 0, []),
            ("one block keyed", asked, config(block("one", "org-a"), block("two")), 0, rows("one"))])

    return prove(tmp, p, judge, {
        "it reads as answered": ('  if (mode == "served" && n > 0 && keyed == 0) exit 12\n', ""),
        "it reads as no answer": ("12) return 2 ;;", "12) return 1 ;;"),
        "one missing key is enough": ("keyed == 0", "keyed < n"),
        "no tracker is enough": ("n > 0 && ", "")})


@arm
def consumer_tracker_superseded_chain(tmp: Path) -> list:
    p, root = [], superseded(tmp)
    asked = {"by the old id": ask(root, "--org", "org-a"), "by the new id": ask(root, "--org", "org-a2")}
    expect(p, all(answer(line).get("chain") == "org-a,org-a2" for _, line in asked.values()), f"{asked}")
    # `org` is part of each id in the chain and names no organization of its own.
    text = config(block("one", "org-a"), block("two", "org-a2"), block("three", "org-b"), block("four", "org"))

    def judge(reader: Reader) -> list:
        return reads(reader, [(k, a, text, 0, rows("one", "two")) for k, a in asked.items()])

    return prove(tmp, p, judge, {
        "the chain's head alone": ('split(A[8], C, ",")', 'split(A[3], C, ",")'),
        "the chain's first id alone": ("i <= c;", "i <= 1;"),
        "part of an id counts": ("(ORG[i] in CHAIN)", "index(A[8], ORG[i])")})


@arm
def consumer_tracker_line_shape(tmp: Path) -> list:
    p, (_, line) = [], ask(tree(tmp), "--org", "org-a")
    _, inert = ask(one_org(tmp, name="one"))
    cells = line.split("\t")
    expect(p, len(cells) == 10 and answer(inert).get("rung") == "inert", f"{line!r}, {inert!r}")

    def made(field: str, value: str) -> str:
        return "\t".join(value if f == field else c for f, c in zip(FIELDS, cells))

    # macOS awk ends a field at a line break as well as at the tab it was told to split on, and
    # gawk and mawk do not. Each of the two line-break shapes has ten fields for one of them.
    bad = {"nine fields": ("0", "\t".join(cells[:9])), "eleven fields": ("0", line + "\t-"),
           "no line": ("0", ""), "a line after it": ("0", line + "\nnote"),
           "a line break for a tab": ("0", "\t".join(cells[:9]) + "\n" + cells[9]),
           "status 30": ("30", line), "status 10": ("10", line), "no status": ("", line),
           "status 00": ("00", line), "status 30, inert": ("30", inert),
           "class inactive": ("0", made("class", "inactive")), "no chain": ("0", made("chain", "-")),
           "no rung": ("0", made("rung", "-")), "an unknown rung": ("0", made("rung", "guess"))}

    def judge(reader: Reader) -> list:
        return reads(reader, [("control, the real line", ("0", line), MIXED, 0, rows("one", "four"))]
                     + [(k, a, MIXED, 1, []) for k, a in bad.items()])

    return prove(tmp, p, judge, {
        "the fields are not counted": ('"\\t") == 10', '"\\t") >= 8'),
        "a second line is let through": (' && index(answer, "\\n") == 0', ""),
        "the status is not read": ('else if (rc == "0" && A[1]', "else if (A[1]"),
        "the status is read as a number": ('ENVIRON["_TC_RC"] ""', 'ENVIRON["_TC_RC"] + 0'),
        "an inert line needs no status": ('(rc == "0" && A[1] == "resolved") || (rc == "10" && ', '(A[1] == "resolved") || ('),
        "the class is not read": ('A[1] == "resolved" && ', ""),
        "an empty chain is served": ('A[8] != "-" &&', "1 &&"),
        "any rung is served": ('(A[5] == "named" ||', "(1 ||")})


@arm
def consumer_tracker_file_edges(tmp: Path) -> list:
    p, asked = [], ask(tree(tmp), "--org", "org-a")
    noted = block("one", "org-a").replace('"org-a"\n', '"org-a"   # note')   # and no final newline
    # A tab inside a value shifts the row, and puts org-a where the organization is read.
    shifted = config(block("one", "org-a"), block("two", "org-b", scope="private\torg-a"))

    def judge(reader: Reader) -> list:
        out = reads(reader, [
            ("no file", asked, None, 0, []), ("no tracker section", asked, "[identity]\n", 0, []),
            ("a comment, no final newline", asked, config(noted), 0, rows("one")),
            ("an empty scope", asked, config(block("one", "org-a", scope="")), 0,
             ["one\tgithub\texample/one\t"]),
            ("a tab in a value", asked, shifted, 0, rows("one"))])
        locked = Path(config_file(reader, MIXED))
        locked.chmod(0)
        if not os.access(locked, os.R_OK):   # root reads any file
            st, printed, _ = shell(reader, "tracker_config_emit_served", *asked, str(locked))
            if (st, printed) != (0, []):
                out.append(f"an unreadable file: status {st}, rows {printed}")
        locked.unlink()
        (reader.home / "config").mkdir(exist_ok=True)
        (reader.home / "config" / "operator.toml").write_text(MIXED, encoding="utf-8")
        st, printed, _ = shell(reader, "tracker_config_emit_served", *asked)
        if (st, printed) != (0, rows("one", "four")):
            out.append(f"the default path: status {st}, rows {printed}")
        return out

    return prove(tmp, p, judge, {
        "no block is no answer": ('if (mode == "none") exit 1', 'if (mode == "none" || n == 0) exit 1'),
        "a shifted row is placed": ('(NF == 5) ? $5 : ""', "$5"),
        "empty columns close up": ("-F'\\t' \"$_TC_SERVED_PROG\"", '"$_TC_SERVED_PROG"'),
        "the default path is not read": ('tracker_config_emit "${3:-}"', 'tracker_config_emit "${3:-/dev/null}"')})


@arm
def consumer_tracker_no_org_printed(tmp: Path) -> list:
    p, both = [], tree(tmp)
    served_, choose = ask(both, "--org", "org-a"), ask(both)
    inert = ask(one_org(tmp, name="one"))
    cases = [("served", served_, MIXED), ("inert", inert, MIXED), ("choose", choose, MIXED),
             ("un-migrated", served_, UNKEYED_CONFIG)]

    def judge(reader: Reader) -> list:
        out = []
        for label, a, text in cases:
            st, printed, err = shell(reader, "tracker_config_emit_served", *a, config_file(reader, text))
            if "org-" in "\n".join(printed) + err or any(r.count("\t") != 3 for r in printed):
                out.append(f"{label}: prints {printed}, stderr {err.strip()!r}")
            if (label in ("served", "inert")) != bool(printed):
                out.append(f"{label}: status {st}, {len(printed)} rows")
        return out

    expect(p, "org-a" in "\n".join(MIXED_ROWS) and "org-a" in served_[1],
           "control: neither the rows read nor the answer names an organization")
    return prove(tmp, p, judge, {
        "the organization column is printed": ('$3 "\\t" $4\n', '$3 "\\t" $4 "\\t" $5\n'),
        "the un-migrated case names it": ("12) return 2 ;;", "12) printf '%s\\n' \"${2:-}\" >&2; return 2 ;;")})


@arm
def consumer_tracker_deployed_path(tmp: Path) -> list:
    p, both, deploy = [], tree(tmp), DEPLOY.read_text(encoding="utf-8")
    dest = published(deploy)
    row = next((ln for ln in deploy.splitlines() if ln.strip().startswith(f'"{READER}|||')), "")
    expect(p, bool(row) and published(deploy.replace(row + "\n", "", 1)) == "",
           "control: a map with no row for the reader still places it")
    expect(p, f"/{dest}" in FILING_GUARD.read_text(encoding="utf-8"),
           f"the filing guard does not load the reader from {dest!r}, where the map deploys it")
    cases = [("served", ask(both, "--org", "org-b")), ("choose", ask(both)),
             ("inert", ask(one_org(tmp, name="one")))]

    def told(reader: Reader) -> list:
        path = config_file(reader, MIXED)
        return [(k, *shell(reader, "tracker_config_emit_served", *a, path)[:2]) for k, a in cases] \
            + [("the existing emit", *shell(reader, "tracker_config_emit", path)[:2])]

    (tmp / "source").mkdir()
    source = told(Reader(REPO / READER, tmp / "source"))
    expect(p, source == [("served", 0, rows("two")), ("choose", 1, []),
                         ("inert", 0, rows("one", "two", "three", "four")),
                         ("the existing emit", 0, MIXED_ROWS)], f"the tracked file answers {source}")

    def judge(reader: Reader) -> list:
        return [f"deployed {a}, tracked {b}" for a, b in zip(told(reader), source) if a != b]

    return prove(tmp, p, judge, {
        "it needs the source tree beside it": (
            "_TC_AWK=/usr/bin/awk\n",
            '_TC_AWK="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../deploy" 2>/dev/null && echo /usr/bin/awk)"\n')})


def main(argv=None) -> int:
    names = list(sys.argv[1:] if argv is None else argv)
    known = {fn.__name__ for fn in ARMS}
    unknown = [n for n in names if n not in known]
    if unknown:
        print(f"test_resolve_run_organization: unknown arm(s): {', '.join(unknown)}", file=sys.stderr)
        return 2
    chosen = [fn for fn in ARMS if not names or fn.__name__ in names]
    failed = 0
    for fn in chosen:
        with tempfile.TemporaryDirectory(prefix="test-resolve-run-organization-") as tmp:
            try:
                problems = fn(Path(tmp).resolve())
            except Exception as exc:   # a crash in an arm is that arm's failure
                problems = [f"raised {type(exc).__name__}: {exc}"]
        if problems:
            failed += 1
            print(f"FAIL {fn.__name__}: " + " | ".join(problems))
        else:
            print(f"PASS {fn.__name__}")
    print(f"test_resolve_run_organization: {len(chosen) - failed}/{len(chosen)} arms pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
