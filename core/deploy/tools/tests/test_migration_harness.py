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
    path, an organization id or a value (dr4b_run_id_modes_redacted);
  * an edit that lands between a file's copy and its replace stops the run and stays on
    disk, for a record, MEMORY.md and operator.toml (edit_before_the_replace_stops_the_run);
  * an edit that lands under the lock, before the intent is written, is compared with the plan
    and never taken as the state it was made on: exit 3 with nothing written, for all three
    (edit_before_the_intent_is_refused);
  * a run stopped by a later edit says the way back, in a redacted run too and without the
    file's name; the rollback refuses until it is followed, and then puts every file back
    (a_stopped_run_says_the_way_back);
  * so does a run interrupted because a planned file was deleted or emptied under it, and one
    stopped because a file appeared where it was about to create one, for each write class;
    when the run stops, its exit and its lock are as before
    (a_file_gone_or_in_the_way_says_the_way_back);
  * a run's first line is a line of its own after a journal's torn last line, in one write,
    and after a whole line the journal's bytes are what they always were
    (a_line_after_a_torn_one_stands_alone);
  * the memory store is a root class of its own: each of its limb's tests refuses with
    its own text, and neither root class admits the other's root (mn_root_class);
  * a preview lists every note, moves none that is not named, and writes nothing
    (mn_preview_lists_every_note);
  * the preview gives the number of each MEMORY.md line that names a note in another form
    than its exact link, and the move leaves that line
    (mn_preview_names_a_line_in_another_form); a redacted preview prints no name for it, nor
    for an organization without a home (mn_redacted_preview);
  * no move is offered with one organization or none (mn_one_organization), nor until
    every active organization has a home, the ones without named
    (mn_every_active_organization_has_a_home);
  * a move that cannot stand is a stop with no write: a closed or unknown organization,
    the index, a name that is no note, a destination that exists, a home that is not
    the organization's own, an index line two notes share (mn_refusals);
  * an apply moves the named notes and nothing else, byte for byte, each with the lines
    of MEMORY.md that link it, and only on the digest of the plan and store previewed
    (mn_apply_moves_approved_only);
  * verify covers both roots: a later edit in the store, in the moved file or in a copy
    fails it (mn_verify_spans_both_roots), and so does a destination that is no longer
    its organization's by owned_paths (mn_v4_resolves_r1);
  * rollback puts the store back byte for byte, sets the destination aside and refuses
    over a later edit in either root (mn_rollback_spans_both_roots);
  * when verify fails and the note's own place in the store is another writer's, the moved
    file stays and the message names the file that holds the content
    (mn_failed_verify_keeps_the_note);
  * a memory-note run applied redacted prints no note name, organization or
    destination (mn_run_redacted);
  * the plan API is still version 1 and its operator-tree calls answer as before
    (mn_api_v1_unchanged);
  * a tracker with no organization key gains one line in operator.toml, on the digest of
    the config and the records previewed; the journal and the lock stay under --root
    (cr_dry_run_apply_verify), and the line lands inside its own block whatever the
    block's shape (cr_line_lands_in_its_block);
  * a tracker that carries a key keeps it: the same organization plans nothing, another
    one is a stop (cr_keyed_block_unchanged);
  * an organization or a tracker the class cannot use is a stop with its own text and no
    write (cr_refusals), so is a tracker block with an array that spans lines
    (cr_multi_line_array_refused), and so is a harness tree with no tracker reader
    (cr_reader_missing);
  * a config root is refused, with its own text, for each thing it must not be, and no
    root class admits another's root (cr_root_class_refusals); the command line refuses
    each combination that names no one act (cr_usage);
  * rollback puts operator.toml back byte for byte with its mode, and refuses over a later
    edit (cr_rollback_byte_for_byte);
  * V1 judges the bytes and the tracker reader's rows: it restores a run whose own write
    was wrong, and leaves another writer's edit as found (cr_v1_restores_on_unplanned_edit);
    verify covers the config, its copy and the projects tree (cr_verify_reads_the_config);
  * the edit is a ConfigEdit and never a Change (cr_plain_change_refused);
  * a run applied redacted prints no tracker, organization or path, and a refused write
    prints no machine path (cr_run_redacted);
  * a closed organization's work is returned by no tool of the reader table, on standard
    output or on standard error, and is refused
    a close while sessions still share one handoff (org_close_leaves_every_reader); once
    archived it is read by protection only (org_archive_read_by_protection_only); reopened,
    its work is returned again, and no fourth transition exists (org_reopen_through_harness);
  * whose a project is, for every message that may name it, is one answer: each case of its own
    fields and of the folder it is in is held to the contract's rule in every tool of the reader
    table (org_name_table, org_name_table_previews; they plant nothing);
  * each field is judged by the state the record has after the plan
    (org_transition_locked_field_refused) and by the producer that writes it
    (org_field_producer_pairs);
  * a closed or an archived organization has an end date, on or after its start, which a
    second close corrects (org_close_end_date);
  * a preview says what follows from the change of state, line by line, and an apply is
    refused when one of those lines has changed (org_lifecycle_effects_in_preview);
  * the command line refuses each combination that names no one change of state
    (org_lifecycle_usage); each verb rolls back byte for byte (org_lifecycle_rollback); a
    superseded record takes none of them (org_lifecycle_superseded_refused);
  * with one shared handoff and two or more organizations, none is closed or archived, and
    none is added beside a closed one (org_close_needs_the_split);
  * the guide's two runbooks for an organization that ends run as they are printed, in
    order, and cover their five topics (org_lifecycle_runbook_walk);
  * a move is two runs, each journaled and checked: the first clears the fields that place
    the record, the second sets the new organization's, and no file moves
    (org_move_two_acts);
  * a move stopped between its acts is reported, holds every other plan but a reopen, and is
    finished or put back by the command it prints, but never into another record that has
    taken its place (org_move_half_done);
  * while a put-back stands, the first act of its move is not rolled back, and a record that
    ends up with no owner is reported (org_move_put_back_stands);
  * the acts of moves on one record are rolled back last one first, however often it came and
    went (org_move_rolled_back_last_first);
  * an act that failed its check and left its record, rolled back after other runs went
    through, leaves a half-done move that is reported (org_move_left_then_taken_back);
  * a move killed before any one of its writes is finished by the same command, once the run
    it names is rolled back (org_move_every_stop);
  * nothing moves unless both organizations are active, judged again at the apply
    (org_move_refused_unless_both_active);
  * after a move the composed body of the old organization no longer lists the project and
    the new one's does (org_move_outputs_follow); with one active portfolio, a project that
    names none is not moved by a key that would change nothing (org_move_one_active_portfolio);
  * a Portfolio, a Project, a System, a Vendor and a shared page move, each with what belongs
    to it (org_move_kinds); any other record, and a move that cannot stand, is a stop with its
    own text and no write, and so is a path spelled another way than its folder lists it
    (org_move_refusals);
  * a preview says what follows from a move and what is left to the operator, line by line,
    and an apply is refused when one of those lines has changed (org_move_effects);
  * the guide's runbook for a move runs as it is printed, in order, names no option the
    harness does not take, and a half-done move ends by the command it prints
    (org_move_runbook_walk);
  * the two tools that label and link files leave out what a closed or an archived organization
    owns, and what nobody can place, and count both; an active and a reopened one's files are
    listed (node_tools_leave_out_an_ended_organization, and the reader table above);
  * neither of them writes into a file it leaves out, or beside it
    (node_tools_write_nothing_into_a_left_out_file);
  * records or a workspace root nobody can read stop both, with nothing printed or written
    (node_tools_refuse_records_nobody_can_read); with fewer than two organizations they print and
    write what they would with no filter (node_tools_say_nothing_new_with_one_organization); in a
    checkout without a resolver they count the records themselves, and stop at two
    (node_tools_without_the_resolver);
  * they and the document index list the same files, answer by answer
    (node_tools_and_the_index_agree);
  * deploy.sh takes no setting from a composed portfolio page while there are two or more
    organizations (settings_lookup_reads_no_page_beside_two_organizations).

The mn_, cr_, org_ and node_ arms run each of their cases on the harness, then plant one break at a time in a
copy of the tools folder (the walks: in the guide's text) and run the case that break must fail. An arm fails if a planted
copy passes its case, or crashes instead of answering.

The CLI keys and clears owner keys, moves memory notes, keys trackers, closes, archives or
reopens an organization, and moves a record between two. Creates and initiative-sponsor acts reach the engine through its API, as the add-organization tool's do, so those arms build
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

import concurrent.futures
import difflib
import hashlib
import importlib.util
import json
import os
import re
import shlex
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
    path = root / JOURNAL
    if not path.exists():
        return []
    events = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return [e for e in events if e["run_id"] == run_id]


def copies(root: Path) -> list:
    return sorted(p for p in root.rglob(".*") if ".pre-migration-" in p.name)


TOOL_FILES = (HARNESS.name, "resolve-path-organization.py", "compose-portfolio.py", "_frontmatter.py",
              "build-handoff-index.py", "resolve-run-organization.py", "build-doc-index.py",
              "stamp-node-frontmatter.py", "backfill-relationship-edges.py")
READER = Path("hooks/lib/tracker-config.sh")      # beneath core/
FIXTURE = TOOLS_DIR / "tests" / "fixtures" / "portfolio-composer-two-organization"
NOTE_ORG, NOTE_K5 = "org-a-fiscal-calendar.md", "k5-prefers-short-briefs.md"
LINE_ORG = "- [Organization A fiscal calendar](org-a-fiscal-calendar.md) - year end\n"
LINE_K5 = "- [Short briefs](k5-prefers-short-briefs.md) - lead with the decision\n"
DEST = "org-a-home/organization-facts/" + NOTE_ORG
MOVE = ("--relocate-note", f"{NOTE_ORG}=org-a")
PERSON = "_pmo/people/person-a.md"
# One plan of each write class, by the file it writes; ask() evaluates it.
PLANS = {"person-a.md": f"H.build_key_plan(ROOT, 'org-a', [{PERSON!r}])",
         "MEMORY.md": f"H.build_relocation_plan(ROOT, STORE, WS, [({NOTE_ORG!r}, 'org-a')])",
         "operator.toml": "H.build_tracker_plan(FOLDER, ROOT, 'org-a', ['personal'])"}


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def asked(tool: Path, body: str, home: Path, env=None, **paths) -> dict:
    """What `body` puts in `out`, run in a process that has the harness at `tool` loaded as H
    and each of `paths` bound to its name."""
    script = ("import importlib.util, json, sys\nfrom pathlib import Path\n"
              "spec = importlib.util.spec_from_file_location('harness_asked', sys.argv[1])\n"
              "H = importlib.util.module_from_spec(spec)\nsys.modules['harness_asked'] = H\n"
              "spec.loader.exec_module(H)\nout = {}\n"
              + "".join(f"{name} = Path(sys.argv[{n}])\n" for n, name in enumerate(paths, 2))
              + body + "\nprint('ANSWER ' + json.dumps(out))\n")
    proc = subprocess.run([sys.executable, "-c", script, str(tool), *map(str, paths.values())],
                          capture_output=True, text=True, env=env, cwd=str(home), timeout=300)
    if not proc.stdout.startswith("ANSWER ") and "\nANSWER " not in proc.stdout:
        raise AssertionError(f"the harness did not answer: {proc.stderr}")
    return json.loads(proc.stdout.rsplit("ANSWER ", 1)[1])


class TwoOrgs:
    """A workspace of two organizations with a home each, and a memory store with one
    organization note and one K5 note. HOME is the folder that holds both. `homes` gives
    each organization's owned_paths entry, or None for none."""

    def __init__(self, tmp: Path, *, homes=None, organizations=("org-a", "org-b")):
        self.home = Path(tempfile.mkdtemp(prefix="case-", dir=tmp))
        self.ws, self.store = self.home / "ws", self.home / "home" / "mem"
        self.root = self.ws / "projects"
        shutil.copytree(FIXTURE, self.root)
        homes = {"org-a": "projects/org-a-home", "org-b": "projects/org-b-home", **(homes or {})}
        for oid in ("org-a", "org-b"):
            if oid not in organizations:
                (self.root / f"_config/{oid}.md").unlink()
            elif homes[oid] is not None:
                self.edit(oid, "relationship:", f"owned_paths:\n- {homes[oid]}\nrelationship:")
        write(self.store / "MEMORY.md", "# Memory\n\n" + LINE_ORG + LINE_K5)
        write(self.store / NOTE_ORG, "Organization A (fixture) closes its fiscal year in June.\n")
        write(self.store / NOTE_K5, "Lead every brief with the decision.\n")

    def edit(self, oid: str, old: str, new: str) -> None:
        path = self.root / f"_config/{oid}.md"
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise AssertionError(f"fixture edit: {text.count(old)} matches for {old!r}")
        path.write_text(text.replace(old, new), encoding="utf-8")

    def env(self) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith("PMO_") and k not in ("CLAUDE_WORKSPACE_ROOT", "CLAUDECODE")}
        env.update(HOME=str(self.home), PMO_LOCALIZED_NEEDLES=str(self.ws / "inst" / "needles.txt"),
                   PMO_PEOPLE_ROSTER=str(self.ws / "inst" / "roster.yaml"))
        return env

    def ask(self, tool: Path, body: str) -> dict:
        """asked(), with ROOT, STORE and WS as the three roots."""
        return asked(tool, body, self.home, self.env(), ROOT=self.root, STORE=self.store, WS=self.ws)

    def run(self, tool: Path, *args, root=None, store=None) -> tuple:
        """store=False leaves the memory store out of the call."""
        cmd = [sys.executable, str(tool), "--root", str(root or self.root), *args]
        if not {"--verify", "--rollback"} & set(args):
            if store is not False:
                cmd += ["--memory-root", str(store or self.store)]
            cmd += ["--workspace-root", str(self.ws)]
        proc = subprocess.run(cmd, capture_output=True, text=True, env=self.env(), cwd=str(self.home),
                              timeout=300)
        return proc.returncode, proc.stdout + proc.stderr

    def apply(self, tool: Path, *action, store=None) -> tuple:
        """Preview, then apply on the previewed digest: (exit, output, run id)."""
        rc, out = self.run(tool, *action, store=store)
        if rc == 0:
            rc, out = self.run(tool, *action, "--apply", "--plan", digest_of(out), store=store)
        return rc, out, run_id_of(out)

    def roll_back(self, tool: Path, run_id: str) -> tuple:
        rc, out = self.run(tool, "--rollback", run_id)
        if rc == 0:
            rc, out = self.run(tool, "--rollback", run_id, "--apply", "--plan", digest_of(out))
        return rc, out

    def hashes(self) -> tuple:
        """Both roots' files, without the harness's own journal, copies and set-asides."""
        return tuple({rel: sha for rel, sha in tree_hash(base).items()
                      if rel != JOURNAL and not Path(rel).name.startswith(".")}
                     for base in (self.root, self.store))


def planted(tmp: Path, old: str, new: str, name: str = HARNESS.name) -> Path:
    """The harness in a copy of the tools folder, with one break planted in `name`. A break
    whose anchor is gone fails the arm."""
    tools = Path(tempfile.mkdtemp(prefix="planted-", dir=tmp)) / "core" / "deploy" / "tools"
    tools.mkdir(parents=True)
    for rel in TOOL_FILES:
        shutil.copy2(TOOLS_DIR / rel, tools / rel)
    shutil.copy2(TOOLS_DIR.parent / "lib-instance-path.sh", tools.parent / "lib-instance-path.sh")
    (tools.parents[1] / READER.parent).mkdir(parents=True)
    shutil.copy2(TOOLS_DIR.parents[1] / READER, tools.parents[1] / READER)
    text = (tools / name).read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise AssertionError(f"planted break: {text.count(old)} matches for {old!r}")
    (tools / name).write_text(text.replace(old, new), encoding="utf-8")
    return tools / HARNESS.name


def probed(a, tmp: Path, cases: dict, breaks: dict) -> None:
    """`cases` maps a name to case(tool), which returns the problems it finds. The harness
    passes every case. `breaks` maps a break to (case name, old, new), and the name of the tool
    it is planted in when that is not the harness: the case must fail on a copy that carries it,
    by a wrong answer and not by a crash. Each run is its own process in its own folder, so they
    run side by side."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        real = {name: pool.submit(case, HARNESS) for name, case in cases.items()}
        broken = {name: pool.submit(cases[case], planted(tmp, old, new, *where))
                  for name, (case, old, new, *where) in breaks.items()}
    for name, run_ in real.items():
        a.problems.extend(f"{name}: {p}" for p in run_.result())
    for name, (case, *_break) in breaks.items():
        found = broken[name].result()
        a.check(found, f"the planted break '{name}' passes the case '{case}'")
        a.check(not any("Traceback" in p for p in found), f"the planted break '{name}' crashes: {found}")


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
    plan = H.admit(H.Plan(root, H.PRODUCER, (act,), (), ((rel, sha),)))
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


@arm
def edit_before_the_replace_stops_the_run(tmp: Path, a: Arm):
    """An edit that lands between the copy and the replace: the run stops, and the edit stays.
    copymode() runs between the two, so the edit goes in there."""
    def edited(name, plan, later):
        def case(tool):
            ws, live = for_plan(tmp, name)
            before = live.read_bytes()
            res = ws.ask(tool, f"LATER = {later!r}\nreal = H.shutil.copymode\n"
                         f"def edit_first(src, dst, **kw):\n"
                         f"    if Path(src).name == {name!r}:\n"
                         f"        Path(src).write_bytes(Path(src).read_bytes() + LATER)\n"
                         f"    return real(src, dst, **kw)\n"
                         f"H.shutil.copymode = edit_first\nplan = H.admit({plan})\n"
                         f"res = H.apply(plan, plan_digest=H.digest(plan))\n"
                         f"out = {{k: res[k] for k in ('exit', 'findings')}}\n")
            if not later:
                return [] if res["exit"] == 0 else [str(res)]
            bad = [] if res["exit"] == 1 and any("changed under the run" in f for f in res["findings"]) else [str(res)]
            if live.read_bytes() != before + later:
                bad.append("the later edit is not on disk")
            if [n for n in os.listdir(live.parent) if n.startswith(H.TEMP_PREFIX)] or (ws.root / LOCK).exists():
                bad.append("the stopped run left a temp file or its lock")
            if name == "MEMORY.md" and not bad:    # what the message says to do, with a note moved
                run_id = run_id_of(" ".join(res["findings"]))
                live.write_bytes((live.parent / f".{name}.pre-migration-{run_id}").read_bytes())
                rc, out = ws.roll_back(tool, run_id)
                if "put its copy back" not in " ".join(res["findings"]) or rc != 0 or live.read_bytes() != before:
                    bad.append(f"the message's own remedy: exit {rc}, {out}")
            return bad
        return case

    probed(a, tmp, {**{f"{name} edited": edited(name, plan, b"\n# later\n") for name, plan in PLANS.items()},
                    **{f"control: {name} not edited": edited(name, plan, b"") for name, plan in PLANS.items()}}, {
        f"{name} is not read again": (f"{name} edited", "        if _sha_file(path) != before_sha:\n", "        if False:\n")
        for name in PLANS})


@arm
def edit_before_the_intent_is_refused(tmp: Path, a: Arm):
    """Under its lock the run hashes both roots for its intent and compares every file the plan
    read with the plan. An edit that lands during the first, or right after the second, is never
    taken as the state the plan was made on: a line of MEMORY.md would go by a number that is
    another line's by then."""
    def landing(when, name, edit, *, on=None, want=(3, "the tree moved since the plan was made")):
        """`edit` maps the bytes of `on` (the file the plan writes, by default) to the later ones."""
        def case(tool):
            ws, live = for_plan(tmp, name)
            live = on(ws) if on else live
            later = edit(live.read_bytes())
            tree = tree_hash(ws.home)
            res = ws.ask(tool, f"LIVE, LATER, done = Path({str(live)!r}), {later!r}, []\nreal = H.{when}\n"
                         "def then_edited(arg):\n    got = real(arg)\n"
                         "    if not done:\n        done.append(LIVE.write_bytes(LATER))\n    return got\n"
                         f"H.{when} = then_edited\nplan = H.admit({PLANS[name]})\n"
                         "res = H.apply(plan, plan_digest=H.digest(plan))\n"
                         "out = {'exit': res['exit'], 'said': ' '.join(res['findings']), 'edited': len(done)}\n")
            bad = [] if (res["exit"], res["edited"]) == (want[0], 1) and want[1] in res["said"] else [str(res)]
            tree[live.relative_to(ws.home).as_posix()] = hashlib.sha256(later).hexdigest()
            now = tree_hash(ws.home)
            if want[0] == 3 and now != tree:
                bad.append(f"written: {sorted(k for k in now.keys() | tree.keys() if now.get(k) != tree.get(k))}")
            return bad
        return case

    def note(ws):
        return ws.store / NOTE_K5

    snapshot, rehash = "_snapshot", "_config_moved"         # the last read of each
    above = (lambda data: data.replace(b"# Memory\n", b"# Memory\n- [New](new.md) - a later line\n"))
    gone = (lambda data: data.replace(b"# Memory\n\n", b"# Memory\n"))
    more = (lambda data: data + b"\n# later\n")
    same = (lambda data: data)
    probed(a, tmp, {
        "a line added above, during the snapshot": landing(snapshot, "MEMORY.md", above),
        "a line removed above, during the snapshot": landing(snapshot, "MEMORY.md", gone),
        "a line added above, after the re-hash": landing(rehash, "MEMORY.md", above),
        "a line removed above, after the re-hash": landing(rehash, "MEMORY.md", gone),
        "a planned record, after the re-hash": landing(rehash, "person-a.md", more),
        "the operator config, after the re-hash": landing(rehash, "operator.toml", more),
        "a record the plan only read, during the snapshot": landing(
            snapshot, "person-a.md", more, on=lambda ws: ws.root / "_config/org-b.md"),
        "a note that stays, during the snapshot": landing(snapshot, "MEMORY.md", more, on=note),
        "a note that stays, after the re-hash": landing(
            rehash, "MEMORY.md", more, on=note, want=(1, f"V2: memory:{NOTE_K5} changed outside the plan")),
        **{f"control: {name} not edited": landing(rehash, name, same, want=(0, "")) for name in PLANS}}, {
        "the snapshot comes after the re-hash": ("a record the plan only read, during the snapshot", BOUND,
                                                 "".join(BOUND.splitlines(True)[::-1])),
        "the store's population comes after it": (
            "a note that stays, after the re-hash", "                **stored, **_relocation_intent(plan),",
            "                **_store_population(plan), **_relocation_intent(plan),"),
        **{f"{case} is trusted": (case, "    if _sha(data) != sha:\n", "    if False:\n")
           for case in ("a line added above, after the re-hash", "a planned record, after the re-hash",
                        "the operator config, after the re-hash")}})


@arm
def a_stopped_run_says_the_way_back(tmp: Path, a: Arm):
    """Each stop for an edit under the run says what to do before the rollback. The case does
    what the message says and no more."""
    by_hand, copy_back = "take the later edit out by hand first", "put its copy back in its place first"
    from_home = "The file there holds the earlier bytes: save the later edit elsewhere and put them back first"
    # when the edit lands: (the call it follows or precedes, what the message says to do)
    before_copy, before_move = ("_load_run", by_hand), ("_load_run", by_hand)
    after_copy, after_dest = ("shutil.copymode", copy_back), ("_write_new", from_home)

    def stopped(name, when, *, note=False, redact=False):
        def case(tool):
            ws, live = for_plan(tmp, name)
            live = ws.store / NOTE_ORG if note else live
            hook, says = when
            was, before = tree_hash(ws.home), live.read_bytes()
            res = ws.ask(tool, f"LIVE, done, real = Path({str(live)!r}), [], H.{hook}\n"
                         "def edited(*args, **kw):\n    got = real(*args, **kw)\n"
                         f"    if not done and ({hook!r} != 'shutil.copymode' or Path(args[0]) == LIVE):\n"
                         "        done.append(LIVE.write_bytes(LIVE.read_bytes() + b'\\n# later\\n'))\n    return got\n"
                         f"H.{hook} = edited\nplan = H.admit({PLANS[name]})\n"
                         f"res = H.apply(plan, plan_digest=H.digest(plan), redact={redact})\n"
                         "out = {'exit': res['exit'], 'said': ' '.join(res['findings']), 'run': res['run_id']}\n")
            bad = [] if res["exit"] == 1 and "changed under the run" in res["said"] and says in res["said"] \
                else [f"it does not say {says!r}: {res}"]
            if redact and [x for x in (name, NOTE_ORG, "org-a", "memory:", "config:", str(ws.home)) if x in res["said"]]:
                bad.append(f"the redacted message carries a name: {res}")
            if live.read_bytes() != before + b"\n# later\n":
                bad.append("the later edit is not on disk")
            rc, out = ws.run(tool, "--rollback", res["run"])
            rc, out = ws.run(tool, "--rollback", res["run"], "--apply", "--plan", digest_of(out))
            if rc != 1 or "a foreign edit" not in out:
                bad.append(f"the rollback does not refuse before the way back is taken: exit {rc}, {out}")
            holders = [f for f in ws.home.rglob("*") if f.is_file() and f.read_bytes() == before]
            want = {by_hand: [], copy_back: [live.with_name(f".{live.name}.pre-migration-{res['run']}")],
                    from_home: [ws.home / "ws/projects" / DEST]}[says]
            if holders != want:
                bad.append(f"the earlier bytes are in {holders}, not {want}")
            live.write_bytes(holders[0].read_bytes() if holders else live.read_bytes().replace(b"\n# later\n", b""))
            rc, out = ws.run(tool, "--rollback", res["run"])
            rc, out = ws.run(tool, "--rollback", res["run"], "--apply", "--plan", digest_of(out))
            now = tree_hash(ws.home)
            if rc != 0 or {k: now.get(k) for k in was} != was:
                bad.append(f"the way back does not lead back: exit {rc}, {out}")
            return bad
        return case

    probed(a, tmp, {
        **{f"{name}, before its copy": stopped(name, before_copy) for name in PLANS},
        **{f"{name}, after its copy": stopped(name, after_copy) for name in PLANS},
        "a note, before it moves": stopped("MEMORY.md", before_move, note=True),
        "a note, once it is in the home": stopped("MEMORY.md", after_dest, note=True),
        "redacted: MEMORY.md, after its copy": stopped("MEMORY.md", after_copy, redact=True),
        "redacted: a record, before its copy": stopped("person-a.md", before_copy, redact=True),
        "redacted: a note, once it is in the home": stopped("MEMORY.md", after_dest, note=True, redact=True)}, {
        "a redacted run withholds it": ("redacted: MEMORY.md, after its copy", "why = exc.unnamed or ", "why = "),
        "a redacted run prints the name": ("redacted: MEMORY.md, after its copy", "why = exc.unnamed or ", "why = str(exc) or ")})


# the harness's lines that a planted break of the way back alters
LOST = 'what = "went missing" if cur is None else "changed"'
SAVE = 'save = ": " if cur is None else ". The later edit is left as found: save it elsewhere and "'
PLACED = 'what = "changed" if rel in placed else "appeared"'
OTHER = "_pmo/people/person-z.md"
CREATE = "_config/org-n.md"
CREATES = (f"H.Plan(ROOT, 'add-organization.py', (), (), (), (({CREATE!r}, b'---\\nentity_type: Organization\\n"
           "organization_id: org-n\\nlifecycle_state: active\\nrelationship: self\\nprotection: []\\n---\\n'),))")


@arm
def a_file_gone_or_in_the_way_says_the_way_back(tmp: Path, a: Arm):
    """A planned file deleted or emptied once the intent is written interrupts the run; a file
    that appears where the run is about to create one stops it. Each case holds the message to
    its whole instruction, does what it says and no more, and then rolls back."""
    copied_, homed_ = "after its copy was made", "after it was written to the organization's home. The file there holds the earlier bytes: "
    no_copy = "and no copy holds the earlier bytes: put them back by hand"
    by_hand, by_hand_emptied = (f"{what} under the run, {no_copy}" for what in ("went missing", "changed"))
    copy_back = f"went missing under the run, {copied_}: put its copy back in its place"
    copy_back_edited = (f"changed under the run, {copied_}. The later edit is left as found: save it elsewhere and "
                        "put its copy back in its place")
    from_home = f"went missing under the run, {homed_}put them back"
    from_home_edited = f"changed under the run, {homed_}save the later edit elsewhere and put them back"
    in_the_way = "appeared under the run, before its create. It is left as found: move it elsewhere"
    appeared, moved_edited = (f"{what} under the run, and is left as found: move it elsewhere" for what in ("appeared", "changed"))
    gone, emptied = "{}.unlink()", "{}.write_bytes(b'')"
    edited, put = "{0}.write_bytes({0}.read_bytes() + b'\\n# later\\n')", "{0}.write_text('Another writer.\\n')"
    # when the files go: (the call it follows, the call's own test)
    intent, load, copied = ("_append", "args[1] == 'intent'"), ("_load_run", "True"), ("shutil.copy2", "Path(args[0]) == LIVE")
    homed = ("_sha_file", f"args[0] == LIVE and (ROOT / {DEST!r}).exists()")
    clause = re.compile(r"(memory:\S+|config:\S+|a file|\S+) ((?:went missing|changed|appeared) under the run, .*?)"
                        r" first, or the rollback refuses")

    def lost(name, when, how, says, *, note=False, redact=False, reason=""):
        def case(tool):
            ws, live = for_plan(tmp, name)
            return told(ws, tool, PLANS[name], when, [(ws.store / NOTE_ORG if note else live, how, says)], redact, reason)
        return case

    def met(rel, plan, *, redact=False):
        def case(tool):
            ws = TwoOrgs(tmp)
            return told(ws, tool, plan, ("_make_parents", "True"), [(ws.root / rel, put, in_the_way)], redact, want=1)
        return case

    def both(name, when, *files, plan=None):
        """Two files at once: each (root, path under it, what becomes of it, what the message says)."""
        def case(tool):
            ws, _live = for_plan(tmp, name)
            write(ws.root / OTHER, "---\nentity_type: Person\nperson_id: person-z\n---\n# Person Z\n")
            return told(ws, tool, plan or PLANS[name], when,
                        [(getattr(ws, root) / rel, how, says) for root, rel, how, says in files])
        return case

    def told(ws, tool, plan, when, files, redact=False, reason="", want="interrupted"):
        was = {f: f.read_bytes() for f in ws.home.rglob("*") if f.is_file()}
        then = "; ".join(how.format(f"Path({str(live)!r})") for live, how, _says in files)
        res = ws.ask(tool, f"LIVE, done, real = Path({str(files[0][0])!r}), [], H.{when[0]}\n"
                     "def then(*args, **kw):\n    got = real(*args, **kw)\n"
                     f"    if not done and ({when[1]}):\n        done.append(1); {then}\n    return got\n"
                     f"H.{when[0]} = then\nplan = H.admit({plan})\ntry:\n"
                     f"    res = H.apply(plan, plan_digest=H.digest(plan), redact={redact})\n"
                     "    out = {'exit': res['exit'], 'said': ' '.join(res['findings']), 'run': res['run_id']}\n"
                     "except H.RunInterrupted as exc:\n"
                     "    out = {'exit': 'interrupted', 'said': str(exc), 'run': exc.run_id}\n")
        said, bad, lock = res["said"], [], ws.root / LOCK
        if res["exit"] != want or lock.exists() != (want == "interrupted"):
            bad.append(f"it does not end as before: exit {res['exit']}, lock {lock.exists()}")
        if reason not in said or "index out of range" in said:
            bad.append(f"it does not give the reason {reason!r}: {said}")
        if redact and [x for x in (*(f[0].name for f in files), "operator.toml", "MEMORY.md", "org-a", "org-n", "memory:",
                                   "config:", str(ws.home)) if x in said]:
            bad.append(f"the redacted message carries a name: {said}")
        roots, steps = {"memory": getattr(ws, "store", None), "config": getattr(ws, "folder", None)}, []
        for name, how in clause.findall(said):
            kind, _sep, rel = name.rpartition(":")
            steps.append((files[0][0] if name == "a file" else roots.get(kind, ws.root) / rel, how))
        if sorted(steps) != sorted((live, says) for live, _how, says in files):
            bad.append(f"it does not say {[(f[0].name, f[2]) for f in files]}: {said}")

        def back():
            rc, out = ws.run(tool, "--rollback", res["run"])
            return (rc, out) if rc else ws.run(tool, "--rollback", res["run"], "--apply", "--plan", digest_of(out))

        lock.unlink(missing_ok=True)            # as an interrupted run's message says
        for n, (live, how) in enumerate(steps):
            rc, out = back()
            if rc not in (1, 2):
                bad.append(f"control: the rollback does not refuse before {live.name} is seen to: exit {rc}, {out}")
            if live not in [f[0] for f in files]:
                bad.append(f"it sends the reader to {live}, which the case never touched")
            elif how.endswith("move it elsewhere"):
                live.rename(ws.home / f"elsewhere-{n}.md")
            elif how.endswith("by hand"):
                live.write_bytes(was[live])
            elif how.endswith("put its copy back in its place"):
                live.write_bytes(live.with_name(f".{live.name}.pre-migration-{res['run']}").read_bytes())
            elif how.endswith("put them back"):
                live.write_bytes((ws.root / DEST).read_bytes())
            else:
                bad.append(f"it says nothing to do about {live.name}: {how}")
        rc, out = back()
        if rc != 0 or [f for f, data in was.items() if not f.is_file() or f.read_bytes() != data]:
            bad.append(f"the way back does not lead back: exit {rc}, {out}")
        return bad

    def refused(tool):
        """Control: an interruption that loses no file asks for nothing first."""
        ws, _live = for_plan(tmp, "person-a.md")
        res = ws.ask(tool, "def no(*_a, **_k):\n    raise PermissionError(13, 'Permission denied', str(ROOT / 'x.md'))\n"
                     f"H._replace_with_copy = no\nplan = H.admit({PLANS['person-a.md']})\ntry:\n"
                     "    H.apply(plan, plan_digest=H.digest(plan))\nexcept H.RunInterrupted as exc:\n"
                     "    out = {'said': str(exc), 'run': exc.run_id}\n")
        (ws.root / LOCK).unlink()
        rc, out = ws.run(tool, "--rollback", res["run"])
        rc, out = ws.run(tool, "--rollback", res["run"], "--apply", "--plan", digest_of(out))
        return [] if res["said"] == "Permission denied: x.md" and rc == 0 else [f"exit {rc}, {res}"]

    index, shorter = "MEMORY.md", "the operator config is shorter than the one the plan read"
    move, homing = PLANS[index], ("_append", "args[1] == 'relocated-in'")
    probed(a, tmp, {
        "a record gone, before its copy": lost("person-a.md", load, gone, by_hand),
        "a record gone, after its copy": lost("person-a.md", copied, gone, copy_back),
        "a note gone, before it moves": lost(index, load, gone, by_hand, note=True),
        "a note gone, once it is in the home": lost(index, homed, gone, from_home, note=True),
        "MEMORY.md gone, right after the intent": lost(index, intent, gone, by_hand),
        "MEMORY.md gone, before its copy": lost(index, load, gone, by_hand),
        "MEMORY.md gone, after its copy": lost(index, copied, gone, copy_back),
        "operator.toml gone, right after the intent": lost("operator.toml", intent, gone, by_hand),
        "operator.toml gone, before its copy": lost("operator.toml", load, gone, by_hand),
        "operator.toml gone, after its copy": lost("operator.toml", copied, gone, copy_back),
        "operator.toml emptied, before its copy": lost("operator.toml", load, emptied, by_hand_emptied, reason=shorter),
        "a file at a note's destination": met(DEST, move),
        "a file at a declared create": met(CREATE, CREATES),
        "a record gone, and another edited after its replace": both(
            "person-a.md", ("_append", "args[1] == 'changed'"), ("root", OTHER, gone, by_hand), ("root", PERSON, edited, copy_back_edited),
            plan=f"H.build_key_plan(ROOT, 'org-a', [{PERSON!r}, {OTHER!r}])"),
        "MEMORY.md gone, and the moved file edited": both(
            index, homing, ("store", index, gone, by_hand), ("root", DEST, edited, moved_edited)),
        "MEMORY.md gone, and the note edited in its old place": both(
            index, homing, ("store", index, gone, by_hand), ("store", NOTE_ORG, edited, from_home_edited)),
        "MEMORY.md gone, and a file at the destination": both(
            index, intent, ("store", index, gone, by_hand), ("root", DEST, "{0}.parent.mkdir(parents=True); " + put, appeared)),
        "redacted: a record gone, before its copy": lost("person-a.md", load, gone, by_hand, redact=True),
        "redacted: a note gone, once it is in the home": lost(index, homed, gone, from_home, note=True, redact=True),
        "redacted: MEMORY.md gone, after its copy": lost(index, copied, gone, copy_back, redact=True),
        "redacted: operator.toml emptied, before its copy": lost("operator.toml", load, emptied, by_hand_emptied,
                                                                 redact=True, reason=shorter),
        "redacted: a file at a note's destination": met(DEST, move, redact=True),
        "redacted: a file at a declared create": met(CREATE, CREATES, redact=True),
        "control: a write the OS refuses, no file gone": refused}, {
        "the reason alone is said": ("a record gone, before its copy", " + _ways_back(root, run_id, say)", ""),
        "every interruption asks for a file": ("control: a write the OS refuses, no file gone",
                                               "            if action != \"foreign\":\n                continue\n            base,",
                                               "            base,"),
        "the copy is not looked for": ("a record gone, after its copy",
                                       "elif _sha_file(_copy_path(base, name, run_id)) == before[rel]:", "elif False:"),
        "the home is not looked for": ("a note gone, once it is in the home",
                                       "elif rel in moved and _sha_file(root / moved[rel]) == before[rel]:", "elif False:"),
        "a lost file is said to have changed": ("a record gone, before its copy", LOST, 'what = "changed"'),
        "an edited file is said to be gone": ("MEMORY.md gone, and the note edited in its old place", LOST,
                                              'what = "went missing"'),
        "a later edit is not saved before its copy goes back": ("a record gone, and another edited after its replace", SAVE,
                                                                'save = ": "'),
        "a lost file has a later edit to save": ("a record gone, after its copy", SAVE,
                                                 SAVE.replace('": " if cur is None else ', "")),
        "a later edit is not saved before the home's bytes go back": (
            "MEMORY.md gone, and the note edited in its old place",
            '("" if cur is None else "save the later edit elsewhere and ")', '""'),
        "an edited new file is said to have appeared": ("MEMORY.md gone, and the moved file edited", PLACED, 'what = "appeared"'),
        "a file in the way is said to have changed": ("MEMORY.md gone, and a file at the destination", PLACED,
                                                      'what = "changed"'),
        "a redacted run prints the name": ("redacted: a record gone, before its copy",
                                           "way.unnamed if say.redact else str(way)", "str(way)"),
        "the reason is Python's own": ("operator.toml emptied, before its copy", "    except IndexError:\n", "    except KeyError:\n"),
        "a redacted run withholds the reason": ("redacted: operator.toml emptied, before its copy",
                                                "if isinstance(exc, _ConfigTooShort):", "if False:"),
        "an emptied config lets the lock go": ("operator.toml emptied, before its copy", "raise _ConfigTooShort() from None",
                                               "raise _edited(CONFIG_KEY, _BEFORE_ITS_COPY) from None"),
        "the file in the way is only named": (
            "a file at a declared create", "_edited(name, \"before its create. It is left as found: move it elsewhere\", \"appeared\")",
            "_RunAbort(f\"{name} appeared before its create\")"),
        "it is named without its folder": ("a file at a note's destination", "_write_new(dest, data, r[\"dest_rel\"], ",
                                           "_write_new(dest, data, dest.name, ")})


@arm
def a_line_after_a_torn_one_stands_alone(tmp: Path, a: Arm):
    """A crash, a full disk or an edit by hand can leave the journal's last line without its end. The
    next run's first line is a line of its own all the same, so that run can be checked and taken back."""
    key, whole, torn = ("--set-key", "org-a", PERSON), b'{"event":"x","run_id":"y"}\n', b'{"event":"changed","run_id":"2026'

    def command(ws, tool, *args) -> tuple:
        proc = subprocess.run([sys.executable, str(tool), "--root", str(ws.root), *args], capture_output=True, text=True,
                              env=ws.env(), cwd=str(ws.home), timeout=300)
        return proc.returncode, proc.stdout + proc.stderr

    def begins(was):
        """A run on a journal that holds `was`: every line of it is found again, and the old bytes stay."""
        def case(tool):
            ws, live = for_plan(tmp, "person-a.md")
            path, before = ws.root / JOURNAL, live.read_bytes()
            if was is not None:
                path.write_bytes(was)
            rc, out = command(ws, tool, *key)
            if rc == 0:
                rc, out = command(ws, tool, *key, "--apply", "--plan", digest_of(out))
            if rc != 0:
                return [f"the run fails: exit {rc}, {' '.join(out.splitlines()[-2:])}"]
            now, old, run_id = path.read_bytes(), was or b"", run_id_of(out)
            between = b"\n" if old and not old.endswith(b"\n") else b""
            bad = [] if now.startswith(old + between + b"{") else [f"the old bytes, then a line: {now[:len(old) + 9]!r}"]
            events = []
            for line in now[len(old + between):].splitlines():
                try:
                    events.append(json.loads(line)["event"])
                except ValueError:
                    bad.append(f"a line that cannot be read: {line[:60]!r}")
            if events[:1] != ["intent"]:
                bad.append(f"the run's start line is lost: {events}")
            for more in (("--verify", run_id), ("--rollback", run_id)):
                rc, out = command(ws, tool, *more)
                if rc != 0:
                    bad.append(f"{more[0]} does not find the run: exit {rc}, {out}")
            rc, out = command(ws, tool, "--rollback", run_id, "--apply", "--plan", digest_of(out))
            return bad if rc == 0 and live.read_bytes() == before else bad + [f"the run is not taken back: exit {rc}, {out}"]
        return case

    def at_once(tool):
        """The line end and the line are one write, so that no other writer's line comes between."""
        ws, _live = for_plan(tmp, "person-a.md")
        (ws.root / JOURNAL).write_bytes(whole + torn)
        got = ws.ask(tool, "real, wrote = H.os.write, []\nH.os.write = lambda fd, data: wrote.append(data.decode()) or real(fd, data)\n"
                     "H._append(ROOT, 'planted', 'run-1', 'suite')\nout = {'wrote': wrote}\n")["wrote"]
        return [] if len(got) == 1 and got[0].startswith("\n{") and got[0].endswith("}\n") else [f"the writes: {got}"]

    cases = {"a torn last line": begins(whole + torn), "a last line with no end": begins(whole + whole[:-1]),
             "a journal that ends well": begins(whole), "an empty journal": begins(b""), "no journal": begins(None),
             "in one write": at_once}
    test, added = 'if size and os.pread(fd, 1, size - 1) != b"\\n":', 'line = b"\\n" + line '
    probed(a, tmp, cases, {
        "no line end first": ("a torn last line", test, "if False:"),
        "nor after a whole one": ("a last line with no end", test, "if False:"),
        "one before every line": ("a journal that ends well", test, "if size:"),
        "one in an empty journal": ("an empty journal", test, 'if not size or os.pread(fd, 1, size - 1) != b"\\n":'),
        "one in a new journal": ("no journal", test, 'if not size or os.pread(fd, 1, size - 1) != b"\\n":'),
        "a write of its own": ("in one write", added, 'os.write(fd, b"\\n") ')})


BOUND = ("        population, stored = _snapshot(root), _store_population(plan)\n"
         "        moved = [rel for rel, sha in plan.consulted if _sha_file(root / rel) != sha]\n")


def for_plan(tmp: Path, name: str) -> tuple:
    """(a workspace for PLANS[name], the file that plan writes)."""
    ws = OneConfig(tmp) if name == "operator.toml" else TwoOrgs(tmp)
    write(ws.root / PERSON, "---\nentity_type: Person\nperson_id: person-a\n---\n# Person A\n")
    return ws, {"operator.toml": ws.home / "config" / name, "MEMORY.md": ws.home / "home/mem" / name,
                "person-a.md": ws.root / PERSON}[name]


@arm
def mn_root_class(tmp: Path, a: Arm):
    def store_with(name=None, folder=False):
        def make(case, _tool):
            store = write(case.home / "other" / "MEMORY.md", "# Memory\n").parent
            if folder:
                (store / name).mkdir()
            elif name:
                write(store / name, "")
            return store
        return make

    def no_index(case, _tool):
        (case.home / "other").mkdir()
        return case.home / "other"

    def refuses(make, want):
        def case(tool):
            ws = TwoOrgs(tmp)
            rc, out = ws.run(tool, store=make(ws, tool))
            return ([] if rc == 2 and want in out else [f"exit {rc}, {out}"]) + \
                   (["the refusal prints a path"] if str(ws.home) in out else [])
        return case

    def root_is_a_store(tool):
        ws = TwoOrgs(tmp)
        rc, out = ws.run(tool, root=ws.store)
        return [] if rc == 2 and "is not a projects root" in out else [f"exit {rc}, {out}"]

    def one_root_alone(tool):
        ws, bad = TwoOrgs(tmp), []
        for given in (("--memory-root", str(ws.store)), ("--workspace-root", str(ws.ws))):
            proc = subprocess.run([sys.executable, str(tool), "--root", str(ws.root), *given],
                                  capture_output=True, text=True, timeout=300)
            if proc.returncode != 2 or "required together" not in proc.stderr:
                bad.append(f"{given[0]} alone: exit {proc.returncode}")
        return bad

    def control(tool):
        rc, out = TwoOrgs(tmp).run(tool)
        return [] if rc == 0 else [f"the fixture store does not preview: exit {rc}, {out}"]

    probed(a, tmp, {
        # core/deploy of the checkout this copy of the harness runs from
        "in the repository": refuses(lambda _ws, tool: tool.parents[1], "inside the platform repository"),
        "the home folder": refuses(lambda ws, _tool: ws.home, "beneath your home folder"),
        "outside the home folder": refuses(
            lambda ws, _tool: write(tmp / f"outside-{ws.home.name}" / "MEMORY.md", "# Memory\n").parent,
            "beneath your home folder"),
        "no index": refuses(no_index, "holds no MEMORY.md"),
        "a projects root": refuses(store_with("_config", folder=True), "holds a _config/ folder"),
        "operator config": refuses(store_with("operator.toml"), "holds operator.toml"),
        "in the workspace": refuses(lambda ws, _tool: write(ws.ws / "mem/MEMORY.md", "# Memory\n").parent,
                                    "separate folders"),
        "--root is a store": root_is_a_store, "one root alone": one_root_alone, "control": control}, {
        "no repository test": ("in the repository", "if any(_inside(r, top) for top in _repository_roots()):", "if False:"),
        "no home-folder test": ("outside the home folder", "if not _inside(r, home) or _inside(home, r):", "if False:"),
        "no index test": ("no index", "    if not index:\n", "    if False:\n"),
        "no projects-root test": ("a projects root", "if os.path.lexists(r / CONFIG_DIR):", "if False:"),
        "no operator-config test": ("operator config", "if os.path.lexists(r / name):", "if False:"),
        "no separate-folder test": ("in the workspace", "if _inside(r, o) or _inside(o, r):", "if False:")})


@arm
def mn_preview_lists_every_note(tmp: Path, a: Arm):
    def build_case():
        ws = TwoOrgs(tmp)
        write(ws.store / ".hidden.md", "Not listed.\n")
        write(ws.store / "topics" / "nested.md", "Not listed.\n")
        (ws.store / "linked.md").symlink_to(ws.store / NOTE_K5)
        write(ws.store / NOTE_K5, "Lead every brief with the decision. See [[org-a-fiscal-calendar]].\n")
        return ws, ws.hashes()

    def ends(ws, before, out):
        return (["the preview wrote something"] if ws.hashes() != before else []) + \
               (["the preview prints a machine path"] if str(ws.home) in out else []) + \
               ([] if digest_of(out) else ["the preview prints no digest"])

    def none_named(tool):
        ws, before = build_case()
        rc, out = ws.run(tool)
        shown = [l for l in out.splitlines() if l.startswith("  memory:")]
        ok = rc == 0 and shown == [f"  memory:{n}  stays" for n in (NOTE_K5, NOTE_ORG)] \
            and "nothing to change" in out
        return ([] if ok else [f"exit {rc}, {out}"]) + ends(ws, before, out)

    def one_named(tool):
        ws, before = build_case()
        rc, out = ws.run(tool, *MOVE)
        want = [f"  memory:{NOTE_K5}  stays", f"  memory:{NOTE_ORG}  → org-a {DEST}  [memory-note]",
                "      MEMORY.md loses line 3", f"      1 file(s) that stay link it and are not changed: {NOTE_K5}"]
        ok = rc == 0 and [l for l in out.splitlines() if l in want] == want
        return ([] if ok else [f"exit {rc}, {out}"]) + ends(ws, before, out)

    probed(a, tmp, {"no note named": none_named, "one note named": one_named}, {
        "only approved notes are listed": ("no note named", "            if not say.redact:\n                out.append(f\"  {MEMORY_PREFIX}{name}  stays\")\n", ""),
        "links are listed": ("no note named", "if stat.S_ISREG(os.lstat(memory_root / name).st_mode):", "if (memory_root / name).is_file():"),
        "inbound links go unnamed": ("one note named", "            if note in _linked_notes(text) or names & _wikilinks(text):", "            if False:"),
        "the index line goes unnamed": ("one note named", "        if note in files:\n            lines.append(n)", "        if False:\n            lines.append(n)")})


@arm
def mn_preview_names_a_line_in_another_form(tmp: Path, a: Arm):
    """A line of MEMORY.md that names the note, but not by a link to its exact file name, stays.
    The preview gives its number; it never reads as no line."""
    capitals = "- [Calendar](Org-A-Fiscal-Calendar.md) - year end\n"
    plain = "- org-a-fiscal-calendar: year end\n"
    forms = ("- [[org-a-fiscal-calendar]]\n[cal]: org-a-fiscal-calendar.md\n"
             "<a href='org-a-fiscal-calendar.md'>year end</a>\n- [C](Org%2DA%2DFiscal%2DCalendar.md)\n"
             "- Org A fiscal calendar, year end\n- Year end A (fixture)\n")
    warns, none = "may name this note in another form", "MEMORY.md has no line for it"

    def shown(lines, want, unwanted, left=None):
        """`left`: what MEMORY.md's lines are after an apply, when the case makes one."""
        def case(tool):
            ws = TwoOrgs(tmp)
            write(ws.store / "MEMORY.md", "# Memory\n\n" + lines)
            write(ws.store / NOTE_ORG, "---\nname: Year end A (fixture)\n---\nThe year ends in June.\n")
            rc, out = ws.run(tool, *MOVE)
            bad = [] if rc == 0 and all(w in out for w in want) and not [w for w in unwanted if w in out] \
                else [f"exit {rc}, {out}"]
            if left is not None:
                rc, out = ws.run(tool, *MOVE, "--apply", "--plan", digest_of(out))
                if rc != 0 or (ws.store / "MEMORY.md").read_text() != "# Memory\n\n" + left:
                    bad.append(f"apply: exit {rc}, or it took out more than the exact links: {out}")
            return bad
        return case

    probed(a, tmp, {
        "other capitals": shown(capitals, [f"MEMORY.md line 3 {warns}"], [none, "loses"], capitals),
        "a plain name": shown(plain, [f"MEMORY.md line 3 {warns}"], [none, "loses"]),
        "the other forms": shown(forms, [f"MEMORY.md line 3, 4, 5, 6, 7, 8 {warns}"], [none, "loses"]),
        "beside an exact link": shown(LINE_ORG + LINE_K5 + capitals, ["MEMORY.md loses line 3", f"MEMORY.md line 5 {warns}"],
                                      [none], LINE_K5 + capitals),
        "control: an exact link": shown(LINE_ORG + LINE_K5, ["MEMORY.md loses line 3"], [none, warns]),
        "control: a longer name": shown("- old-org-a-fiscal-calendar\n- [Old](org-a-fiscal-calendar-old.md)\n", [none], [warns, "loses"])}, {
        "only the exact link is looked for": ("a plain name", "        other = _other_lines(index, names, lines)\n", "        other = ()\n"),
        "capitals count": ("other capitals", ".casefold()", ""),
        "a line that goes is listed too": ("control: an exact link", "if n not in lines and any(", "if any("),
        "part of a longer name counts": ("control: a longer name", "(?![-_]?[^\\W_])", "")})


@arm
def mn_failed_verify_keeps_the_note(tmp: Path, a: Arm):
    """A verify that fails while the note's own place in the store is another writer's: the
    moved file stays where it is, and the message names the file that holds the content."""
    copy_gone = "next(STORE.glob('.' + NOTE + '.pre-migration-*')).unlink()"
    note_again = "(STORE / NOTE).write_text('Another note.\\n')"
    moved_edited = "(ROOT / DEST).write_text('Edited.\\n')"
    shared_home = ("rec = ROOT / '_config/org-b.md'\n"
                   "    rec.write_text(rec.read_text().replace('projects/org-b-home', 'projects/org-a-home'))")

    def failed(plant, holder, *, redact=False):
        def case(tool):
            ws = TwoOrgs(tmp)
            note = (ws.store / NOTE_ORG).read_bytes()
            res = ws.ask(tool, f"NOTE, DEST = {NOTE_ORG!r}, {DEST!r}\n"
                         "plan = H.admit(H.build_relocation_plan(ROOT, STORE, WS, [(NOTE, 'org-a')]))\n"
                         f"def plant(root):\n    {plant}\nH._FAULT['before_verify'] = plant\n"
                         f"res = H.apply(plan, plan_digest=H.digest(plan), redact={redact})\n"
                         "out = {k: res[k] for k in ('exit', 'rolled_back', 'run_id')}\nout['said'] = ' '.join(res['findings'])\n")
            dest, back = ws.root / DEST, ws.store / NOTE_ORG
            copy = ws.store / f".{NOTE_ORG}.pre-migration-{res['run_id']}"
            if holder is None:
                ok = res["rolled_back"] and back.read_bytes() == note and not dest.exists() and "the content of" not in res["said"]
                return [] if ok and res["exit"] == 1 else [f"control: {res}"]
            held, name = {"moved": (dest, DEST), "copy": (copy, f"memory:{copy.name}")}[holder]
            bad = [] if held.is_file() and held.read_bytes() == note else [f"the content is not in {name}: {res}"]
            said = "the content of record 1 is in record 2" if redact else f"the content of memory:{NOTE_ORG} is in {name}"
            if res["exit"] != 1 or res["rolled_back"] or said not in res["said"]:
                bad.append(f"the message does not say {said!r}: {res}")
            if redact and [x for x in (NOTE_ORG, "org-a", "memory:") if x in res["said"]]:
                bad.append(f"the redacted message carries a name: {res}")
            return bad
        return case

    probed(a, tmp, {
        "the copy deleted": failed(copy_gone, "moved"), "a note of that name written": failed(note_again, "moved"),
        "the moved file edited too": failed(f"{note_again}; {moved_edited}", "copy"),
        "the copy deleted, redacted": failed(copy_gone, "moved", redact=True),
        "control: nothing of another writer's": failed(shared_home, None)}, {
        "the moved file is set aside": ("the copy deleted", "a[0] not in held]", "True]"),
        "the message names no file": ("a note of that name written", " + holds + \")\")\n", " + \")\")\n"),
        "an edited moved file is named": ("the moved file edited too", "            if _sha_file(folder / name) == r[\"before_sha\"]:\n", "            if True:\n")})


@arm
def mn_redacted_preview(tmp: Path, a: Arm):
    """A redacted preview gives a reason or a line by its number, never by a name."""
    def shown(want, plain, homes=None, index=LINE_ORG):
        def case(tool):
            ws = TwoOrgs(tmp, homes=homes)
            write(ws.store / "MEMORY.md", index)
            res = ws.ask(tool, f"plan = H.build_relocation_plan(ROOT, STORE, WS, [({NOTE_ORG!r}, 'org-a')])\n"
                         "out = {'text': H.preview(plan, redact=True), 'plain': H.preview(plan)}\n")
            bad = [] if plain in res["plain"] else [f"control: the plain preview does not say {plain!r}: {res['plain']}"]
            secret = [x for x in (NOTE_ORG[:-3], "Org-A", "org-a", "org-b", NOTE_K5, str(ws.home)) if x in res["text"]]
            return bad + ([] if want in res["text"] and not secret else [f"it carries {secret}: {res['text']}"])
        return case

    probed(a, tmp, {
        "an active organization without a home": shown("no move is offered (the reason is withheld)", "no home yet for org-b",
                                                       homes={"org-b": None}),
        "a line in another form": shown("MEMORY.md line 1 may name this note in another form", "memory:" + NOTE_ORG,
                                        index="- Org-A-Fiscal-Calendar, year end\n")}, {
        "the reasons are printed": ("an active organization without a home", "(() if say.redact else plan.withheld)", "plan.withheld"),
        "the line is printed by the note's name": ("a line in another form", "may name this note in", "may name {name} in")})


@arm
def mn_one_organization(tmp: Path, a: Arm):
    def held(*organizations):
        def case(tool):
            ws, bad = TwoOrgs(tmp, organizations=organizations), []
            if not organizations:       # the fixture's Portfolio records name both
                for name in ("port-a", "port-b"):
                    shutil.rmtree(ws.root / "_config" / name)
            before = ws.hashes()
            rc, out = ws.run(tool)
            if rc != 0 or "no move is offered: fewer than two organizations hold" not in out \
                    or out.count("  stays") != 2:
                bad.append(f"the preview: exit {rc}, {out}")
            rc, out = ws.run(tool, *MOVE)
            if rc != 1 or f"STOP: memory:{NOTE_ORG}: no move is offered: fewer than two" not in out:
                bad.append(f"a named note: exit {rc}, {out}")
            return bad + (["something was written"] if ws.hashes() != before else [])
        return case

    def control(tool):
        rc, out = TwoOrgs(tmp).run(tool, *MOVE)
        return [] if rc == 0 and "no move is offered" not in out else [f"exit {rc}, {out}"]

    probed(a, tmp, {"no organization": held(), "one organization": held("org-a"), "control: two": control}, {
        "no organization count": ("one organization", "        if len(current) < 2:", "        if False:")})


@arm
def mn_every_active_organization_has_a_home(tmp: Path, a: Arm):
    def one_without(tool):
        ws, bad = TwoOrgs(tmp, homes={"org-b": None}), []
        before = ws.hashes()
        rc, out = ws.run(tool)
        if rc != 0 or "no move is offered: no home yet for org-b:" not in out:
            bad.append(f"the preview does not name org-b: exit {rc}, {out}")
        rc, out = ws.run(tool, *MOVE)
        if rc != 1 or "no move is offered: no home yet for org-b:" not in out or ws.hashes() != before:
            bad.append(f"a note named for org-a, which has a home: exit {rc}, {out}")
        return bad

    def closed_without(tool):
        ws = TwoOrgs(tmp, homes={"org-b": None})
        ws.edit("org-b", "lifecycle_state: active", "lifecycle_state: closed")
        rc, out = ws.run(tool, *MOVE)
        return [] if rc == 0 else [f"a closed organization holds the move: exit {rc}, {out}"]

    probed(a, tmp, {"an active organization without": one_without,
                    "control: a closed organization without": closed_without}, {
        "one home is enough": ("an active organization without", "        if homeless:\n", "        if False:\n"),
        "closed organizations are asked": ("control: a closed organization without",
                                           "            if self.orgs[oid][1] != \"active\":\n                continue\n", "")})


@arm
def mn_refusals(tmp: Path, a: Arm):
    def closed(ws):
        ws.edit("org-b", "lifecycle_state: active", "lifecycle_state: closed")
        return ("--relocate-note", f"{NOTE_ORG}=org-b")

    def exists(ws):
        write(ws.root / DEST, "Already here.\n")
        return MOVE

    def blocked(ws):
        write(ws.root / "org-a-home" / "organization-facts", "A file, not a folder.\n")
        return MOVE

    def in_repository(ws):
        write(ws.root / "org-a-home/core/deploy/tools/resolve-path-organization.py", "")
        return MOVE

    def shared_home(ws):
        ws.edit("org-b", "- projects/org-b-home", "- projects/org-b-home\n- projects/org-a-home")
        return MOVE

    def other_owner(ws):
        write(ws.store / NOTE_ORG, "---\nowner_org_id: org-b\n---\nA fact.\n")
        return MOVE

    def shared_line(ws):
        write(ws.store / "MEMORY.md", LINE_ORG.rstrip() + ", with " + LINE_K5[2:])
        return MOVE

    def named(note, organization="org-a"):
        return lambda _ws: ("--relocate-note", f"{note}={organization}")

    def refuses(plant, want):
        def case(tool):
            ws = TwoOrgs(tmp)
            write(ws.store / ".hidden.md", "Not a note.\n")
            args = plant(ws)
            before = ws.hashes()
            rc, out = ws.run(tool, *args)
            ok = rc == 1 and any(want in l for l in out.splitlines() if l.startswith("STOP: "))
            return ([] if ok else [f"exit {rc}, {out}"]) + \
                   (["something was written"] if ws.hashes() != before else [])
        return case

    def control(tool):
        rc, out = TwoOrgs(tmp).run(tool, *MOVE)
        return [] if rc == 0 else [f"exit {rc}, {out}"]

    probed(a, tmp, {
        "a closed organization": refuses(closed, "is closed, not active"),
        "an unknown organization": refuses(named(NOTE_ORG, "org-c"), "resolves to no Organization"),
        "the index": refuses(named("MEMORY.md"), "index is not a note"),
        "a dot-led name": refuses(named(".hidden.md"), "no leading dot"),
        "a name with a folder": refuses(named(f"../mem/{NOTE_ORG}"), "with no folder"),
        "a note that is not there": refuses(named("absent.md"), "no such note"),
        "a destination that exists": refuses(exists, "a move never overwrites"),
        "a destination under a file": refuses(blocked, "is not a folder"),
        "a home in the platform repository": refuses(in_repository, "organization-home platform-repository"),
        "a home two organizations list": refuses(shared_home, "organization-home not-own"),
        "a note keyed to another organization": refuses(other_owner, "at owned-paths+frontmatter"),
        "a note named twice": refuses(lambda _ws: MOVE + ("--relocate-note", f"{NOTE_ORG}=org-b"), "more than once"),
        "an index line two notes share": refuses(shared_line, "links another note too"),
        "control: the same note for org-a": control}, {
        "a closed organization is admitted": ("a closed organization", "            if self.orgs[oid][1] != \"active\":\n                continue\n", ""),
        "a dot-led name is a note": ("a dot-led name", " or name.startswith(\".\") \\\n", " \\\n"),
        "a destination is overwritten": ("a destination that exists", "        if os.path.lexists(self.root / dest_rel):", "        if False:"),
        "a file is taken for a folder": ("a destination under a file", "            if os.path.lexists(parent) and not parent.is_dir():", "            if False:"),
        "ownership is not asked": ("a note keyed to another organization", "        if why:\n            stops.append(f\"{where}: {dest_rel}: {why}: refused\")", "        if False:\n            pass"),
        "a shared line is dropped": ("an index line two notes share", "        if shared:\n", "        if False:\n"),
        "a note may be named twice": ("a note named twice", "        if sum(n == note for n, _o in approvals) > 1:", "        if False:")})


@arm
def mn_apply_moves_approved_only(tmp: Path, a: Arm):
    def moves(tool):
        ws, bad = TwoOrgs(tmp), []
        os.chmod(ws.store / NOTE_ORG, 0o600)
        note = (ws.store / NOTE_ORG).read_bytes()
        (tree, store) = ws.hashes()
        rc, out, run_id = ws.apply(tool, *MOVE)
        if rc != 0 or "planned 1 = touched 1; no other change" not in out:
            return [f"exit {rc}, {out}"]
        dest, copy = ws.root / DEST, ws.store / f".{NOTE_ORG}.pre-migration-{run_id}"
        if not dest.is_file() or dest.read_bytes() != note or dest.stat().st_mode & 0o777 != 0o600:
            bad.append("the destination is not the note, byte for byte and mode for mode")
        if (ws.store / NOTE_ORG).exists() or not copy.is_file() or copy.read_bytes() != note:
            bad.append("the note is still in the store, or its copy is not")
        if (ws.store / "MEMORY.md").read_text() != "# Memory\n\n" + LINE_K5:
            bad.append("MEMORY.md did not lose exactly the note's line")
        after_tree, after_store = ws.hashes()
        if {k: v for k, v in after_tree.items() if k != DEST} != tree or after_store[NOTE_K5] != store[NOTE_K5]:
            bad.append("a file outside the move changed")
        events = journal(ws.root, run_id)
        if [e["event"] for e in events if e["event"] != "dir-created"] != \
                ["intent", "relocated-in", "changed", "relocated-out", "verified"]:
            bad.append(f"journal: {[e['event'] for e in events]}")
        if any(e.get("writer") != "migration harness" for e in events):
            bad.append("an event does not carry the harness as its writer")
        return bad

    def none_named(tool):
        ws = TwoOrgs(tmp)
        before = ws.hashes()
        rc, out, _run = ws.apply(tool)
        ok = rc == 0 and "nothing to change" in out and ws.hashes() == before
        return [] if ok and not (ws.root / JOURNAL).exists() else [f"exit {rc}, {out}"]

    def refused(edit, args=MOVE):
        def case(tool):
            ws = TwoOrgs(tmp)
            _rc, out = ws.run(tool, *MOVE)
            edit(ws)
            before = ws.hashes()
            rc, out = ws.run(tool, *args, "--apply", "--plan", digest_of(out))
            return [] if rc == 3 and ws.hashes() == before else [f"exit {rc}, {out}"]
        return case

    def two_notes(tool):
        ws = TwoOrgs(tmp)
        rc, out, _run = ws.apply(tool, *MOVE, "--relocate-note", f"{NOTE_K5}=org-b")
        moved = (ws.root / DEST).is_file() and (ws.root / "org-b-home/organization-facts" / NOTE_K5).is_file()
        ok = rc == 0 and moved and (ws.store / "MEMORY.md").read_text() == "# Memory\n\n"
        return [] if ok else [f"exit {rc}, {out}"]

    def no_index_line(tool):
        ws = TwoOrgs(tmp)
        write(ws.store / "MEMORY.md", LINE_K5)
        rc, out, run_id = ws.apply(tool, *MOVE)
        untouched = not (ws.store / f".MEMORY.md.pre-migration-{run_id}").exists()
        return [] if rc == 0 and untouched and (ws.root / DEST).is_file() else [f"exit {rc}, {out}"]

    probed(a, tmp, {
        "one note named": moves, "no note named": none_named, "two notes named": two_notes,
        "a note with no index line": no_index_line,
        "the note edited since the preview": refused(lambda ws: write(ws.store / NOTE_ORG, "Edited.\n")),
        "another note edited since the preview": refused(lambda ws: write(ws.store / NOTE_K5, "Edited.\n")),
        "the index edited since the preview": refused(lambda ws: write(ws.store / "MEMORY.md", LINE_ORG)),
        "another note named than previewed": refused(lambda ws: None, ("--relocate-note", f"{NOTE_K5}=org-a"))}, {
        "every note moves": ("one note named", "    for note, organization_id in sorted(approvals):\n",
                             "    approvals = [(n, \"org-a\") for n in move.files if n != MEMORY_INDEX]\n"
                             "    for note, organization_id in sorted(approvals):\n"),
        "the source stays": ("one note named", "        os.rename(store / r[\"note\"], copy)\n",
                             "        shutil.copy2(store / r[\"note\"], copy)\n"),
        "the mode is lost": ("one note named", "r[\"dest_rel\"], like=source)", "r[\"dest_rel\"])"),
        "an untouched index is rewritten": ("a note with no index line", "\"after_sha\": _sha(_without_lines(index, lines))} if lines else None}",
                                            "\"after_sha\": _sha(_without_lines(index, lines))}}"),
        "the digest leaves the store out": ("another note edited since the preview",
                                            "        payload[\"memory_files\"] = sorted([n, s] for n, s in plan.memory_files)\n", "")})


@arm
def mn_verify_spans_both_roots(tmp: Path, a: Arm):
    def after(edit=None, want=None):
        def case(tool):
            ws = TwoOrgs(tmp)
            rc, out, run_id = ws.apply(tool, *MOVE)
            if rc != 0:
                return [f"apply: exit {rc}, {out}"]
            if edit:
                edit(ws, run_id)
            rc, out = ws.run(tool, "--verify", run_id)
            return [] if (rc == 1 and want in out if want else rc == 0) else [f"exit {rc}, {out}"]
        return case

    probed(a, tmp, {
        "control: no edit": after(),
        "the other note edited": after(lambda ws, _r: write(ws.store / NOTE_K5, "Edited.\n"),
                                       f"V2: memory:{NOTE_K5} changed outside the plan"),
        "a note added": after(lambda ws, _r: write(ws.store / "new.md", "New.\n"),
                              "V2: memory:new.md appeared outside the plan"),
        "the moved file edited": after(lambda ws, _r: write(ws.root / DEST, "Edited.\n"),
                                       f"V1: {DEST} is not memory:{NOTE_ORG} byte for byte"),
        "the note back in the store": after(lambda ws, _r: write(ws.store / NOTE_ORG, "Again.\n"),
                                            f"V1: memory:{NOTE_ORG} is still in the memory store"),
        "the index edited": after(lambda ws, _r: write(ws.store / "MEMORY.md", "# Memory\n"),
                                  "V1: memory:MEMORY.md differs from its copy"),
        "a copy edited": after(lambda ws, r: write(ws.store / f".{NOTE_ORG}.pre-migration-{r}", "Edited.\n"),
                               f"V3: memory:.{NOTE_ORG}.pre-migration-")}, {
        "V2 reads one root": ("the other note edited", "    if relocations:\n        store = Path(intent[\"memory_root\"])\n        out +=",
                              "    if False:\n        store = Path(intent[\"memory_root\"])\n        out +="),
        "V1 skips the moved note": ("the moved file edited", "               \"memory-note\": _v1_memory_note}",
                                    "               \"memory-note\": lambda *_args: []}"),
        "V1 skips the index": ("the index edited", "    found = _v1_index(run_id, intent)\n", "    found = []\n"),
        "V3 reads one root": ("a copy edited", "    for name, sha in _store_writes(intent):\n        copy =",
                              "    for name, sha in ():\n        copy =")})


@arm
def mn_v4_resolves_r1(tmp: Path, a: Arm):
    def resolver_agrees(tool):
        ws, bad = TwoOrgs(tmp), []
        rc, out, _run = ws.apply(tool, *MOVE, "--relocate-note", f"{NOTE_K5}=org-b")
        if rc != 0:
            return [f"apply: exit {rc}, {out}"]
        env = {**os.environ, "HOME": str(ws.home), "PMO_LOCALIZED_NEEDLES": str(ws.ws / "inst/needles.txt"),
               "PMO_PEOPLE_ROSTER": str(ws.ws / "inst/roster.yaml")}
        for dest, oid in ((DEST, "org-a"), (f"org-b-home/organization-facts/{NOTE_K5}", "org-b")):
            proc = subprocess.run([sys.executable, str(tool.with_name("resolve-path-organization.py")),
                                   str(ws.root / dest), "--root", str(ws.root), "--workspace-root", str(ws.ws),
                                   "--json"], capture_output=True, text=True, env=env, timeout=300)
            if proc.returncode != 0 or not {f'"{oid}"', '"owned-paths"'} <= set(re.findall(r'"[^"]*"', proc.stdout)):
                bad.append(f"the resolver does not give {dest} to {oid} by owned_paths: exit {proc.returncode}")
        return bad

    def home_shared_later(tool):
        ws = TwoOrgs(tmp)
        rc, out, run_id = ws.apply(tool, *MOVE)
        if rc != 0:
            return [f"apply: exit {rc}, {out}"]
        ws.edit("org-b", "- projects/org-b-home", "- projects/org-b-home\n- projects/org-a-home")
        rc, out = ws.run(tool, "--verify", run_id)
        return [] if rc == 1 and f"V4: {DEST}: " in out else [f"exit {rc}, {out}"]

    probed(a, tmp, {"the resolver agrees": resolver_agrees, "the home shared later": home_shared_later}, {
        "V4 is not asked": ("the home shared later", "        if why:\n            diags.append(f\"V4: ", "        if False:\n            diags.append(f\"V4: ")})


@arm
def mn_rollback_spans_both_roots(tmp: Path, a: Arm):
    def applied(tool):
        ws = TwoOrgs(tmp)
        before = ws.hashes()
        rc, out, run_id = ws.apply(tool, *MOVE)
        if rc != 0:
            raise AssertionError(f"apply: exit {rc}, {out}")
        return ws, before, run_id

    def clean(tool):
        ws, before, run_id = applied(tool)
        rc, out = ws.roll_back(tool, run_id)
        aside = ws.root / Path(DEST).parent / f".{NOTE_ORG}.rolled-back-{run_id}"
        bad = [] if rc == 0 and ws.hashes() == before else [f"exit {rc}, or a root does not read its before state: {out}"]
        if not aside.is_file():
            bad.append("the destination was not set aside")
        rc, out, _run = ws.apply(tool, *MOVE)
        return bad + ([] if rc == 0 else [f"the same move does not apply again: exit {rc}, {out}"])

    def later_edit(rel_of):
        def case(tool):
            ws, _before, run_id = applied(tool)
            _rc, out = ws.run(tool, "--rollback", run_id)
            stale = digest_of(out)
            path = rel_of(ws)
            write(path, path.read_text() + "A later edit.\n")
            edited, bad = ws.hashes(), []
            rc, out = ws.run(tool, "--rollback", run_id, "--apply", "--plan", stale)
            if rc != 3 or ws.hashes() != edited:
                bad.append(f"on the digest from before the edit: exit {rc}, {out}")
            rc, out = ws.roll_back(tool, run_id)
            if rc != 1 or "a foreign edit" not in out or ws.hashes() != edited:
                bad.append(f"on a fresh digest: exit {rc}, {out}")
            return bad
        return case

    def store_gone(tool):
        ws, _before, run_id = applied(tool)
        (ws.store / "MEMORY.md").rename(ws.store / "elsewhere.md")
        rc, out = ws.run(tool, "--rollback", run_id)
        return [] if rc == 2 and "holds no MEMORY.md" in out else [f"exit {rc}, {out}"]

    probed(a, tmp, {
        "no later edit": clean, "a later edit of MEMORY.md": later_edit(lambda ws: ws.store / "MEMORY.md"),
        "a later edit of the moved file": later_edit(lambda ws: ws.root / DEST),
        "the recorded store is no store": store_gone}, {
        "the store is not rolled back": ("no later edit", "    for name, before in _store_writes(intent):\n        store =",
                                         "    for name, before in ():\n        store ="),
        "a later edit is overwritten": ("a later edit of MEMORY.md", "        elif cur == ran and _sha_file(", "        elif _sha_file("),
        "the recorded store is trusted": ("the recorded store is no store",
                                          "    if intent.get(\"relocations\"):       # the journal", "    if False:       # the journal")})


@arm
def mn_run_redacted(tmp: Path, a: Arm):
    ws = TwoOrgs(tmp)
    # A note that stays and links the one that moves: the plain preview names it.
    write(ws.store / "links-it.md", f"See [the calendar]({NOTE_ORG}).\n")
    home = os.environ.get("HOME")
    os.environ["HOME"] = str(ws.home)
    try:
        plan = H.admit(H.build_relocation_plan(ws.root, ws.store, ws.ws, [(NOTE_ORG, "org-a")]))
        shown = H.preview(plan, redact=True)
        res = H.apply(plan, plan_digest=H.digest(plan), redact=True)
    finally:
        os.environ.pop("HOME") if home is None else os.environ.update(HOME=home)
    a.check(res["exit"] == 0, f"apply: exit {res['exit']}, {res['findings']}")
    write(ws.root / DEST, "Edited.\n")
    out = shown + "\n".join(res["lines"])
    for args in (("--verify", res["run_id"]), ("--rollback", res["run_id"])):
        rc, text = ws.run(HARNESS, *args)
        a.check(rc == (1 if args[0] == "--verify" else 0), f"{args[0]}: exit {rc}")
        out += text
    secret = [NOTE_ORG, NOTE_K5, "links-it.md", "org-a", DEST, str(ws.home)]
    a.check(not [x for x in secret if x in out], f"the redacted output carries {[x for x in secret if x in out]}: {out}")
    a.check(plan.relocations[0].inbound_links == ("links-it.md",), "control: nothing links the note that moves")
    a.check(NOTE_ORG in H.preview(plan) and "record 1" in shown, "control: the plain preview names the note")


@arm
def mn_api_v1_unchanged(tmp: Path, a: Arm):
    root = build(tmp)
    a.check(H.API_VERSION == 1, f"API_VERSION is {H.API_VERSION}")
    plan = H.Plan(root, "migration-harness.py", (), (), ())
    a.check(plan.creates == () and plan.relocations == () and plan.memory_root is None,
            "a five-field Plan no longer builds with nothing to create or move")
    a.check(H.validate_root(root, "org-field") is None, "validate_root(root, class) refuses a projects root")
    for args, want in (((TOOLS_DIR, "org-field"),
                        "--root is inside the platform repository's work tree or one of its worktrees: "
                        "operator records are never admitted to a repository "
                        "(instance-data-placement-standard.md § Protections)"),
                       ((tmp, "org-field"), "--root has no _config/ folder, so it is not a projects root"),
                       ((root, "anchor"), None),
                       ((root, "rename"), "write class 'rename' names no root class: refused")):
        a.check(H.validate_root(*args) == want, f"{args[1]}: {H.validate_root(*args)!r}")
    # The digest of an owner-key plan is computed as it was before the memory-note fields.
    keyed = H.admit(H.build_key_plan(root, "org-a", THREE))
    payload = {"api": 1, "producer": keyed.producer, "stops": [], "creates": [],
               "acts": [{"name": x.name, "changes": [[c.path, c.op, c.field, c.value, c.write_class, c.reason]
                                                     for c in x.changes]} for x in keyed.acts],
               "consulted": sorted([p, s] for p, s in keyed.consulted)}
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    a.check(H.digest(keyed) == hashlib.sha256(blob.encode()).hexdigest(),
            "the digest of an owner-key plan carries something new")


CONFIG = """[identity]
operator_name = "Example Operator"   # kept

[trackers.work]
platform     = "github"
identifier   = "example/work"
organization = "org-b"        # kept too

[trackers.personal]
platform   = "github"
identifier = "example/personal"
# organization = "org-b"
scope      = "public"

[trackers]
default_id = "personal"

[trackers.bare]"""
KEY_A = 'organization = "org-a"\n'
CONFIG_KEYED = CONFIG.replace('scope      = "public"\n', 'scope      = "public"\n' + KEY_A)
SET_PERSONAL = ("--set-tracker-organization", "org-a", "personal")


class OneConfig:
    """A projects root of two active organizations, one superseded and one inactive, and a
    config root beside it whose operator.toml is `text`. HOME is the folder that holds both."""

    def __init__(self, tmp: Path, text: str = CONFIG):
        self.home = Path(tempfile.mkdtemp(prefix="case-", dir=tmp))
        self.root, self.folder = self.home / "projects", self.home / "config"
        shutil.copytree(FIXTURE, self.root)
        write(self.root / "_config/org-a-old.md", _org("org-a-old", "closed", "employer", "Organization A former"))
        write(self.root / "_config/org-c.md", _org("org-c", "closed", "client", "Example Client C"))
        record = self.root / "_config/org-a.md"
        record.write_text(record.read_text().replace("relationship:", "supersedes: org-a-old\nrelationship:"))
        self.folder.mkdir()
        self.file = self.folder / "operator.toml"
        self.file.write_bytes(text.encode("utf-8"))
        self.file.chmod(0o600)

    def run(self, tool: Path, *args, folder=None, root=None) -> tuple:
        env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE" and not k.startswith("PMO_")}
        env["HOME"] = str(self.home)
        cmd = [sys.executable, str(tool), "--root", str(root or self.root), *args]
        if "--set-tracker-organization" in args:
            cmd += ["--config-root", str(folder or self.folder)]
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(self.home), timeout=300)
        return proc.returncode, proc.stdout + proc.stderr

    def apply(self, tool: Path, *action) -> tuple:
        """Preview, then apply on the previewed digest: (exit, output, run id)."""
        rc, out = self.run(tool, *action)
        if rc == 0:
            rc, out = self.run(tool, *action, "--apply", "--plan", digest_of(out))
        return rc, out, run_id_of(out)

    def copy(self, run_id: str) -> Path:
        return self.folder / f".operator.toml.pre-migration-{run_id}"

    def ask(self, tool: Path, body: str) -> dict:
        """asked(), with ROOT and FOLDER as the two roots."""
        return asked(tool, body, self.home, ROOT=self.root, FOLDER=self.folder)


@arm
def cr_dry_run_apply_verify(tmp: Path, a: Arm):
    def cycle(tool):
        ws, bad = OneConfig(tmp), []
        before, tree = ws.file.read_bytes(), tree_hash(ws.home)
        rc, out = ws.run(tool, *SET_PERSONAL)
        if rc != 0 or "tracker personal  set organization: org-a, after line 13" not in out:
            bad.append(f"preview: exit {rc}, {out}")
        if tree_hash(ws.home) != tree:
            bad.append("the preview wrote something")
        rc, out, run_id = ws.apply(tool, *SET_PERSONAL)
        if rc != 0 or ws.file.read_text() != CONFIG_KEYED:
            return bad + [f"apply: exit {rc}, the file is not the planned one: {out}"]
        if (ws.file.stat().st_mode & 0o777) != 0o600:
            bad.append("the mode did not survive")
        if not ws.copy(run_id).is_file() or ws.copy(run_id).read_bytes() != before:
            bad.append("no copy with the bytes from before")
        added = set(tree_hash(ws.home)) - set(tree)
        if added != {f"config/{ws.copy(run_id).name}", f"projects/{JOURNAL}"}:
            bad.append(f"the run left {sorted(added)}")
        changed = [e for e in journal(ws.root, run_id) if e["event"] == "changed"]
        if [e["path"] for e in changed] != ["config:operator.toml"]:
            bad.append(f"the journal's changed events: {changed}")
        rc, out = ws.run(tool, "--verify", run_id)
        if rc != 0 or "planned 1 = touched 1; no other change" not in out:
            bad.append(f"verify: exit {rc}, {out}")
        return bad

    def refused(edit, *given):
        """The digest gate: an apply on the digest from before `edit`, or on none."""
        def case(tool):
            ws = OneConfig(tmp)
            _rc, out = ws.run(tool, *SET_PERSONAL)
            stale = digest_of(out)
            edit(ws)
            tree = tree_hash(ws.home)
            rc, out = ws.run(tool, *SET_PERSONAL, "--apply", *(given or ("--plan", stale)))
            return [] if rc == 3 and tree_hash(ws.home) == tree else [f"exit {rc}, {out}"]
        return case

    def add_line(path_of):
        return lambda ws: path_of(ws).write_bytes(path_of(ws).read_bytes() + b"\n# a later line\n")

    probed(a, tmp, {
        "the cycle": cycle, "no digest": refused(lambda _ws: None, "--plan", "0" * 64),
        "the config edited since": refused(add_line(lambda ws: ws.file)),
        "a record edited since": refused(add_line(lambda ws: ws.root / "_config/org-b.md"))}, {
        "the line goes in after the header": ("the cycle", "                block[1] = n\n", "                pass\n"),
        "the write keeps no copy": ("the cycle", "    _replace_with_copy(folder, CONFIG_FILE, run_id, config[\"before_sha\"], after)\n",
                                    "    (folder / CONFIG_FILE).write_bytes(after)\n"),
        "the digest leaves the config out": ("the config edited since", "payload[\"config\"] = [plan.config_sha,", "payload[\"config\"] = [None,"),
        "the records are not consulted": ("a record edited since", "    for _oid, (rel, _state, _tgt) in sorted(config.orgs.items()):\n        view.consult(rel)\n    edits, bound", "    edits, bound")})


@arm
def cr_line_lands_in_its_block(tmp: Path, a: Arm):
    head = '[trackers.x]\n'
    keys = 'platform = "github"\nidentifier = "example/x"\n'
    shapes = {
        "after the last key it reads": (head + keys + '\n# about y\n[trackers.y]\nscope = "public"\n',
                                        head + keys + KEY_A + '\n# about y\n[trackers.y]\nscope = "public"\n'),
        "a header alone": (head + '\n[other]\na = 1\n', head + KEY_A + '\n[other]\na = 1\n'),
        "no final newline": (head + keys[:-1], head + keys + KEY_A[:-1]),
        "a header alone with no final newline": (head[:-1], head + KEY_A[:-1]),
        "CRLF": ((head + keys + '\n[other]\n').replace("\n", "\r\n"),
                 (head + keys + KEY_A + '\n[other]\n').replace("\n", "\r\n")),
        "CRLF with no final newline": ((head + keys).replace("\n", "\r\n")[:-2],
                                       (head + keys + KEY_A).replace("\n", "\r\n")[:-2]),
        "a quoted id": ('[trackers."x"]\n' + keys, '[trackers."x"]\n' + keys + KEY_A),
        "a comment that names the key": (head + keys + '# organization = "org-b"\n',
                                         head + keys + KEY_A + '# organization = "org-b"\n')}

    def lands(was, want):
        def case(tool):
            ws = OneConfig(tmp, was)
            rc, out, run_id = ws.apply(tool, "--set-tracker-organization", "org-a", "x")
            now = ws.file.read_bytes().decode()
            if rc != 0 or now != want:
                return [f"exit {rc}, {now!r} is not {want!r}: {out}"]
            rc, out = ws.run(tool, "--verify", run_id)
            return [] if rc == 0 else [f"verify: exit {rc}, {out}"]
        return case

    def two_at_once(tool):
        ws = OneConfig(tmp)
        rc, out, _run = ws.apply(tool, *SET_PERSONAL, "bare")
        want = CONFIG_KEYED + "\n" + KEY_A[:-1]
        return [] if rc == 0 and ws.file.read_text() == want else [f"exit {rc}, {ws.file.read_text()!r}: {out}"]

    probed(a, tmp, {**{name: lands(*pair) for name, pair in shapes.items()}, "two trackers in one run": two_at_once}, {
        "every line ends in LF": ("CRLF", "        eol = b\"\\r\\n\" if (above", "        eol = b\"\\n\" if (above"),
        "a last line without an ending is run on": (
            "no final newline", "key + eol if above.endswith(b\"\\n\") else eol + key", "key + eol"),
        "V1 reads the last line's new ending as an edit": (
            "no final newline", "        less = re.sub(rb\"\\r?\\n\\Z\", b\"\", less)     # the ending", "        pass     # the ending"),
        "edits go in from the top": ("two trackers in one run", "key=lambda e: e.after_line, reverse=True)", "key=lambda e: e.after_line)")})


@arm
def cr_keyed_block_unchanged(tmp: Path, a: Arm):
    def same(tool):
        ws = OneConfig(tmp)
        rc, out = ws.run(tool, "--set-tracker-organization", "org-b", "work")
        bad = [] if rc == 0 and "tracker work  carries the organization already: unchanged" in out \
            and "nothing to change" in out else [f"exit {rc}, {out}"]
        rc, out = ws.run(tool, "--set-tracker-organization", "org-b", "work", "--apply", "--plan", digest_of(out))
        return bad + ([] if rc == 0 and ws.file.read_text() == CONFIG else [f"apply: exit {rc}, {out}"])

    def another(tool):
        ws = OneConfig(tmp)
        rc, out = ws.run(tool, "--set-tracker-organization", "org-a", "work", "personal")
        bad = [] if rc == 1 and "it carries another organization" in out else [f"exit {rc}, {out}"]
        if "org-b" in out:
            bad.append("the refusal prints the other organization")
        rc, out = ws.run(tool, "--set-tracker-organization", "org-a", "work", "personal", "--apply", "--plan", digest_of(out))
        return bad + ([] if rc != 0 and ws.file.read_text() == CONFIG else [f"apply: exit {rc}, {out}"])

    def beside(tool):
        ws = OneConfig(tmp)
        rc, out, _run = ws.apply(tool, "--set-tracker-organization", "org-b", "work", "personal")
        want = CONFIG_KEYED.replace("org-a", "org-b")
        return [] if rc == 0 and ws.file.read_text() == want else [f"exit {rc}, {out}"]

    probed(a, tmp, {"the same organization": same, "another organization": another,
                    "beside one that gains it": beside}, {
        "a carried key is not read": ("the same organization", "        if carried == organization_id:\n", "        if False:\n"),
        "another organization is not named as the reason": ("another organization", "        if carried:\n            return", "        if False:\n            return"),
        "a carried key is written again": ("beside one that gains it", "            return None, True, []\n",
                                           "            return ConfigEdit(tracker_id, organization_id, after_line), False, []\n")})


@arm
def cr_refusals(tmp: Path, a: Arm):
    x = '[trackers.x]\nplatform = "github"\n'

    def stops(want, organization="org-a", tracker="x", text=x):
        def case(tool):
            ws = OneConfig(tmp, text)
            tree = tree_hash(ws.home)
            rc, out = ws.run(tool, "--set-tracker-organization", organization, tracker)
            bad = [] if rc == 1 and want in out else [f"exit {rc}, {out}"]
            rc, out = ws.run(tool, "--set-tracker-organization", organization, tracker, "--apply", "--plan", digest_of(out))
            return bad + ([] if rc != 0 and tree_hash(ws.home) == tree else [f"apply: exit {rc}, {out}"]) + leaks(out, ws.home)
        return case

    def control(tool):
        rc, out, _run = OneConfig(tmp, x).apply(tool, "--set-tracker-organization", "org-a", "x")
        return [] if rc == 0 else [f"exit {rc}, {out}"]

    probed(a, tmp, {
        "control": control,
        "not an id": stops("is not an organization id", organization='org-a" x'),
        "neutral": stops("'neutral' is no organization", organization="neutral"),
        "unknown": stops("resolves to no Organization", organization="org-z"),
        "superseded": stops("is superseded: name its chain head, org-a", organization="org-a-old"),
        "not active": stops("organization org-c is closed, not active", organization="org-c"),
        "no such tracker": stops("sees no [trackers.<id>] block", tracker="y"),
        "one id twice": stops("header appears 2 times", text=x + x),
        "a key with no value": stops("reads no value", text=x + 'organization = ""\n'),
        "a key in quotes": stops("reads no value", text=x + '"organization" = "org-b"\n'),
        "a tab in a value": stops("holds a tab", text=x + 'identifier = "a\tb"\n'),
        "a multi-line string": stops("multi-line string", text=x + 'note = """\n[trackers.y]\n"""\n')}, {
        "any id": ("not an id", "if not isinstance(organization_id, str) or not _SLUG_RE.match(organization_id):", "if False:"),
        "neutral passes": ("neutral", "    if organization_id == NEUTRAL:\n", "    if False:\n"),
        "a superseded id passes": ("superseded", "    if head != organization_id:\n", "    if False:\n"),
        "an inactive organization passes": ("not active", "        if refusal or state == \"active\":\n", "        if True:\n"),
        "the first of two blocks is taken": ("one id twice", "        if len(hits) != 1:\n", "        if not hits:\n"),
        "an empty key is passed over": ("a key with no value", "        if has_key:\n", "        if False:\n"),
        "a shifted row is read": ("a tab in a value", "        if len(fields) != 5:\n", "        if False:\n"),
        "a multi-line string is read as keys": ("a multi-line string", "        if _MULTILINE_RE.search(data):\n", "        if False:\n")})


@arm
def cr_multi_line_array_refused(tmp: Path, a: Arm):
    """A tracker block where a value opens an array and does not end it on that line gets no
    key: exit 1 with the file as it was. The message's two ways out both work."""
    x = '[trackers.x]\nplatform = "github"\n'
    says = "opens an array and does not end it on that line"
    way = "move the block's other keys above it and add the organization line there by hand if it has none"

    def stops(text):
        def case(tool):
            ws = OneConfig(tmp, text)
            tree = tree_hash(ws.home)
            rc, out = ws.run(tool, "--set-tracker-organization", "org-a", "x")
            bad = [] if rc == 1 and says in out and way in out else [f"exit {rc}, {out}"]
            rc, out = ws.run(tool, "--set-tracker-organization", "org-a", "x", "--apply", "--plan", digest_of(out))
            return bad + ([] if rc == 1 and tree_hash(ws.home) == tree else [f"apply: exit {rc}, {out}"]) + leaks(out, ws.home)
        return case

    def gains(was, want):
        def case(tool):
            ws = OneConfig(tmp, was)
            rc, out, _run = ws.apply(tool, "--set-tracker-organization", "org-a", "x")
            return [] if rc == 0 and ws.file.read_text() == want else [f"exit {rc}, {ws.file.read_text()!r}: {out}"]
        return case

    def by_hand(tool):
        ws = OneConfig(tmp, x + KEY_A + 'pairs = [\n  ["a", "b"],\n]\n')
        rc, out = ws.run(tool, "--set-tracker-organization", "org-a", "x")
        return [] if rc == 0 and "carries the organization already: unchanged" in out else [f"exit {rc}, {out}"]

    nested = x + 'pairs = [\n  ["a", "b"],\n]\norganization = "org-b"\n'
    one_line = x + 'pairs = [["a", "b"], ["c[", "d"]]   # [\nnote = "a[b"\nliteral = \'c[\'\n# more = [\n'
    elsewhere = x + '\n[trackers.y]\nlabels = [\n  "a",\n]\n\n[other]\npairs = [\n  ["a"],\n]\n'
    probed(a, tmp, {
        "a nested array, an organization key after it": stops(nested),
        "a flat array": stops(x + 'labels = [\n  "a",\n  "b",\n]\n'),
        "an array in an inline table": stops(x + 'extra = { labels = [\n  "a",\n] }\n'),
        "a comment that closes it": stops(x + 'labels = [   # ]\n  "a",\n]\n'),
        "way out: the array on one line": gains(one_line, x + KEY_A + one_line[len(x):]),
        "way out: the key by hand above it": by_hand,
        "control: an array in another block": gains(elsewhere, x + KEY_A + elsewhere[len(x):])}, {
        "an open array is not seen": ("a nested array, an organization key after it", "        if open_array and not has_key:\n", "        if False:\n"),
        "a key above the array is refused": ("way out: the key by hand above it", "if open_array and not has_key:", "if open_array:"),
        "a comment is read as the array's end": ("a comment that closes it", "|#[^\\n]*\")", "\")"),
        "a string is read as an array": ("way out: the array on one line", "\\\"(?:\\\\.|[^\\\"\\\\])*\\\"|", "")})


@arm
def cr_reader_missing(tmp: Path, a: Arm):
    others = "".join(f"{x}\\t\\t\\t\\t\\n" for x in "abc")

    def case(tool, text, want):
        ws = OneConfig(tmp)
        own = planted(tmp, "API_VERSION = 1\n", "API_VERSION = 1\n") if tool == HARNESS else tool
        reader = own.parents[2] / READER
        reader.unlink() if text is None else reader.write_text(text)
        rc, out = ws.run(own, *SET_PERSONAL)
        return [] if rc == 1 and want in out and ws.file.read_text() == CONFIG else [f"exit {rc}, {out}"]

    probed(a, tmp, {
        "gone": lambda tool: case(tool, None, "is not in this tool's tree"),
        "broken": lambda tool: case(tool, "return 3\n", "did not run"),
        "other trackers": lambda tool: case(tool, f"tracker_config_emit() {{ printf '{others}'; }}\n",
                                            "does not see the trackers")}, {
        "a failed reader is an empty config": ("broken", "    if proc.returncode != 0 or proc.stderr:\n", "    if False:\n"),
        "the two readings are not compared": ("other trackers", "        if [b[0] for b in self.blocks] != [row.split(\"\\t\", 1)[0] for row in self.rows]:\n",
                                              "        if False:\n")})


@arm
def cr_root_class_refusals(tmp: Path, a: Arm):
    def refuses(make, want):
        def case(tool):
            ws = OneConfig(tmp)
            folder = make(ws, tool)
            tree = tree_hash(ws.home)
            rc, out = ws.run(tool, *SET_PERSONAL, folder=folder)
            bad = [] if rc == 2 and want in out else [f"exit {rc}, {out}"]
            return bad + leaks(out, ws.home, folder) + ([] if tree_hash(ws.home) == tree else ["it wrote something"])
        return case

    def beside(ws, name, folder=False):
        """A folder that holds operator.toml and `name`."""
        other = write(ws.home / "other/operator.toml", CONFIG).parent
        (other / name).mkdir() if folder else write(other / name, "")
        return other

    def linked(ws, _tool):
        (ws.home / "linked").mkdir()
        (ws.home / "linked/operator.toml").symlink_to(ws.file)
        return ws.home / "linked"

    def in_root(ws, _tool):
        return write(ws.root / "conf/operator.toml", CONFIG).parent

    def in_repository(_ws, tool):
        return tool.parents[1]

    def root_is_a_config_root(tool):
        ws = OneConfig(tmp)
        rc, out = ws.run(tool, "--set-key", "org-a", "proj-a/PROJECT.md", root=ws.folder)
        return [] if rc == 2 and "is not a projects root" in out else [f"exit {rc}, {out}"]

    def control(tool):
        rc, out = OneConfig(tmp).run(tool, *SET_PERSONAL)
        return [] if rc == 0 else [f"the fixture config root does not preview: exit {rc}, {out}"]

    probed(a, tmp, {
        "in the repository": refuses(in_repository, "inside the platform repository"),
        "no operator config": refuses(lambda ws, _tool: ws.home, "holds no operator.toml file"),
        "a linked operator config": refuses(linked, "holds no operator.toml file"),
        "a memory store": refuses(lambda ws, _tool: beside(ws, "MEMORY.md"), "it is a memory store"),
        "a projects root": refuses(lambda ws, _tool: beside(ws, "_config", folder=True), "it is a projects root"),
        "inside --root": refuses(in_root, "are separate folders"),
        "--root is a config root": root_is_a_config_root, "control": control}, {
        "no repository test": ("in the repository", "if any(_inside(r, repository) for repository in _repository_roots()):", "if False:"),
        "no operator-config test": ("no operator config", "    if not config:\n        return (", "    if False:\n        return ("),
        "a link counts": ("a linked operator config", "stat.S_ISREG(os.lstat(r / CONFIG_FILE).st_mode)", "(r / CONFIG_FILE).is_file()"),
        "no memory-store test": ("a memory store", "if os.path.lexists(r / MEMORY_INDEX):", "if False:"),
        "no projects-root test": ("a projects root", "if os.path.lexists(r.joinpath(CONFIG_DIR)):", "if False:"),
        "no separate-folder test": ("inside --root", "if _inside(o, r) or _inside(r, o):", "if False:")})


@arm
def cr_usage(tmp: Path, a: Arm):
    def refuses(want, *args):
        def case(tool):
            ws = OneConfig(tmp)
            tree = tree_hash(ws.home)
            proc = subprocess.run([sys.executable, str(tool), "--root", str(ws.root),
                                   *(str(ws.folder) if x == "CONFIG" else x for x in args)],
                                  capture_output=True, text=True, cwd=str(ws.home), timeout=300)
            out = proc.stdout + proc.stderr
            return ([] if proc.returncode == 2 and want in out else [f"exit {proc.returncode}, {out}"]) + \
                   ([] if tree_hash(ws.home) == tree else ["it wrote something"])
        return case

    alone = "--config-root goes only with --set-tracker-organization"
    probed(a, tmp, {
        "--config-root alone": refuses(alone, "--config-root", "CONFIG"),
        "with an owner key": refuses(alone, "--config-root", "CONFIG", "--set-key", "org-a", "proj-a/PROJECT.md"),
        "with --verify": refuses(alone, "--config-root", "CONFIG", "--verify", "x"),
        "with --rollback": refuses(alone, "--config-root", "CONFIG", "--rollback", "x"),
        "no config root": refuses("needs --config-root, which has no default", *SET_PERSONAL),
        "no tracker": refuses("takes ORG and one or more TRACKER_IDs", "--config-root", "CONFIG", *SET_PERSONAL[:2]),
        "with a memory store": refuses("go only with --relocate-note", "--config-root", "CONFIG", *SET_PERSONAL,
                                       "--memory-root", "CONFIG", "--workspace-root", "CONFIG"),
        "two acts": refuses("not allowed with argument", "--config-root", "CONFIG", *SET_PERSONAL, "--set-key", "org-a", "x")}, {
        "--config-root is ignored": ("with an owner key", "    if args.config_root is not None and not trackers:\n", "    if False:\n"),
        "no trackers is no act": ("no tracker", "    if trackers and len(trackers) < 2:\n", "    if False:\n"),
        "the store is ignored": ("with a memory store", "    if (keyed or trackers) and notes:\n", "    if keyed and notes:\n")})


@arm
def cr_rollback_byte_for_byte(tmp: Path, a: Arm):
    def applied(tool):
        ws = OneConfig(tmp)
        tree = tree_hash(ws.home)
        rc, out, run_id = ws.apply(tool, *SET_PERSONAL)
        if rc != 0:
            raise AssertionError(f"apply: exit {rc}, {out}")
        return ws, tree, run_id

    def roll_back(ws, tool, run_id):
        rc, out = ws.run(tool, "--rollback", run_id)
        if rc == 0:
            rc, out = ws.run(tool, "--rollback", run_id, "--apply", "--plan", digest_of(out))
        return rc, out

    def clean(tool):
        ws, tree, run_id = applied(tool)
        ws.file.chmod(0o640)
        rc, out = roll_back(ws, tool, run_id)
        now = tree_hash(ws.home)
        bad = [] if rc == 0 and {k: now.get(k) for k in tree} == tree else [f"exit {rc}, not byte for byte: {out}"]
        if (ws.file.stat().st_mode & 0o777) != 0o600:
            bad.append("the mode is not the one from before the run")
        if set(now) - set(tree) - {f"projects/{JOURNAL}", f"config/{ws.copy(run_id).name}"}:
            bad.append(f"the rollback left {sorted(set(now) - set(tree))}")
        rc, out, _run = ws.apply(tool, *SET_PERSONAL)
        return bad + ([] if rc == 0 else [f"the same edit does not apply again: exit {rc}, {out}"])

    def later_edit(tool):
        ws, _tree, run_id = applied(tool)
        _rc, out = ws.run(tool, "--rollback", run_id)
        stale = digest_of(out)
        ws.file.write_text(ws.file.read_text() + "\n# a later line\n")
        tree, bad = tree_hash(ws.folder), []
        rc, out = ws.run(tool, "--rollback", run_id, "--apply", "--plan", stale)
        if rc != 3 or tree_hash(ws.folder) != tree:
            bad.append(f"on the digest from before the edit: exit {rc}, {out}")
        rc, out = roll_back(ws, tool, run_id)
        if rc != 1 or "a foreign edit" not in out or tree_hash(ws.folder) != tree:
            bad.append(f"on a fresh digest: exit {rc}, {out}")
        return bad

    def recorded_root(tool):
        ws, _tree, run_id = applied(tool)
        write(ws.folder / "MEMORY.md", "# Memory\n")
        rc, out = ws.run(tool, "--rollback", run_id)
        return [] if rc == 2 and "it is a memory store" in out else [f"exit {rc}, {out}"]

    probed(a, tmp, {"no later edit": clean, "a later edit": later_edit, "the recorded root is no config root": recorded_root}, {
        "the config is not rolled back": ("no later edit", " + _classify_config(run_id, intent)\n", "\n"),
        "a later edit is overwritten": ("a later edit", "    elif cur == config[\"after_sha\"] and \\\n            _sha_file(", "    elif _sha_file("),
        "the recorded root is trusted": ("the recorded root is no config root", "    if intent.get(\"config\"):            # so is", "    if False:            # so is")})


@arm
def cr_v1_restores_on_unplanned_edit(tmp: Path, a: Arm):
    run_one = ("plan = H.admit(H.build_tracker_plan(FOLDER, ROOT, 'org-a', ['personal']))\n"
               "res = H.apply(plan, plan_digest=H.digest(plan))\n"
               "out = {k: res[k] for k in ('exit', 'rolled_back', 'findings')}\n")
    # The writer changes a byte outside the planned line.
    writer = ("real = H._with_tracker_keys\n"
              "H._with_tracker_keys = lambda data, edits: real(data, edits).replace(b'# kept\\n', b'# lost\\n')\n")
    # The scan names a line in the next block, so the bytes are the planned ones.
    scan = ("real = H._tracker_blocks\n"
            "H._tracker_blocks = lambda data: [(b[0], b[1] + 3, *b[2:]) if b[0] == 'personal' else b for b in real(data)]\n")
    foreign = ("H._FAULT['before_verify'] = lambda root: (FOLDER / 'operator.toml').write_bytes(\n"
               "    (FOLDER / 'operator.toml').read_bytes() + b'\\n# a later line\\n')\n")

    def after(plant, want, restored):
        def case(tool):
            ws = OneConfig(tmp)
            res = ws.ask(tool, plant + run_one)
            now = ws.file.read_text()
            if want is None:
                return [] if res["exit"] == 0 and now == CONFIG_KEYED else [str(res)]
            bad = [] if res["exit"] == 1 and any(f.startswith("V1: ") and want in f for f in res["findings"]) else [str(res)]
            if res["rolled_back"] is not restored or (now == CONFIG) is not restored:
                bad.append(f"rolled back is {res['rolled_back']}, back to its bytes is {now == CONFIG}")
            return bad
        return case

    probed(a, tmp, {
        "control: no fault": after("", None, False),
        "the run's own write is wrong": after(writer, "differs from its copy", True),
        "the key lands in the next block": after(scan, "the tracker reader does not return", True),
        "another writer's edit": after(foreign, "differs from its copy", False)}, {
        "V1 is not run for the class": ("the run's own write is wrong", "\"tracker-organization\": _v1_tracker_organization,", "\"tracker-organization\": lambda *_args: [],"),
        "V1 does not read the bytes": ("the run's own write is wrong", "    if not _only_keys_added(base, current, edits):\n", "    if False:\n"),
        "V1 does not ask the reader": ("the key lands in the next block", "    if now != want or not planned.keys()", "    if False and not planned.keys()")})


@arm
def cr_verify_reads_the_config(tmp: Path, a: Arm):
    def after(edit, want=None):
        def case(tool):
            ws = OneConfig(tmp)
            rc, out, run_id = ws.apply(tool, *SET_PERSONAL)
            if rc != 0:
                return [f"apply: exit {rc}, {out}"]
            edit(ws, run_id)
            rc, out = ws.run(tool, "--verify", run_id)
            return [] if (rc == 1 and want in out if want else rc == 0) else [f"exit {rc}, {out}"]
        return case

    probed(a, tmp, {
        "the config edited": after(lambda ws, _r: write(ws.file, CONFIG_KEYED + "\n# more\n"), "V1: config:operator.toml differs"),
        "the key taken out": after(lambda ws, _r: write(ws.file, CONFIG), "V1: config:operator.toml: the tracker reader"),
        "the copy edited": after(lambda ws, r: write(ws.copy(r), "x = 1\n"), "V3: config:.operator.toml.pre-migration-"),
        "a record edited": after(lambda ws, _r: write(ws.root / "proj-a/new.md", "New.\n"), "V2: proj-a/new.md appeared"),
        "another file in the config root": after(lambda ws, _r: write(ws.folder / "platform-config.toml", "x = 1\n"))}, {
        "V3 skips the config": ("the copy edited", "        if _sha_file(copy) != intent[\"config\"][\"before_sha\"]:\n", "        if False:\n"),
        "verify skips the config": ("the config edited", "    config = [intent[\"config\"]] if intent.get(\"config\") else []\n", "    config = []\n")})


@arm
def cr_plain_change_refused(tmp: Path, a: Arm):
    change = "H.Change('_config/org-a.md', 'set', 'organization', 'org-a', 'tracker-organization', '')"
    plan = "plan = H.build_tracker_plan(FOLDER, ROOT, 'org-a', ['personal'])\n"

    def refused(body, want):
        def case(tool):
            ws = OneConfig(tmp)
            tree = tree_hash(ws.home)
            res = ws.ask(tool, plan + body + "plan = H.admit(plan)\nres = H.apply(plan, plan_digest=H.digest(plan))\n"
                         "out = {'stops': plan.stops, 'exit': res['exit']}\n")
            return [] if any(want in s for s in res["stops"]) and res["exit"] != 0 and tree_hash(ws.home) == tree else [str(res)]
        return case

    probed(a, tmp, {
        "a plain Change": refused(f"plan = H.Plan(ROOT, H.PRODUCER, (H.Act('x', ({change},)),), (), ())\n", "never as a Change"),
        "a Change beside the edit": refused(f"plan = H.dataclasses.replace(plan, acts=(H.Act('x', ({change},)),))\n", "carries no Change"),
        "another producer": refused("plan = H.dataclasses.replace(plan, producer='other.py')\n", "producer 'other.py' is not"),
        "another line": refused("plan = H.dataclasses.replace(plan, config_edits=(H.dataclasses.replace(\n"
                                "    plan.config_edits[0], after_line=5),))\n", "the planned line is not the one")}, {
        "the class is admitted as a Change": ("a plain Change", "        if c.write_class == \"tracker-organization\":\n", "        if False:\n"),
        "the edit is not judged": ("another line", "    stops.extend(_tracker_stops(plan))\n", "")})
    fields = H.Plan(tmp, "migration-harness.py", (), (), ())
    a.check((fields.config_edits, fields.config_root, fields.config_sha, fields.config_bound) == ((), None, None, ()),
            "a five-field Plan no longer builds with nothing to edit")


@arm
def cr_run_redacted(tmp: Path, a: Arm):
    body = ("import contextlib, io\nplan = H.admit(H.build_tracker_plan(FOLDER, ROOT, 'org-a', TRACKERS))\n"
            "out = {'text': H.preview(plan, redact=True), 'plain': H.preview(plan), 'run': None}\n"
            "res = H.apply(plan, plan_digest=H.digest(plan), redact=True)\n"
            "out['text'] += '\\n'.join(res['lines'] + res['findings'])\nout['run'] = res['run_id']\nout['exit'] = res['exit']\n")
    secret = ("org-a", "org-b", "personal", "work", "operator.toml", "example/")

    def printed(trackers, want_exit, plain):
        def case(tool):
            ws = OneConfig(tmp)
            res = ws.ask(tool, f"TRACKERS = {trackers!r}\n" + body)
            bad = [] if res["exit"] == want_exit and plain in res["plain"] else [f"control: {res}"]
            text = res["text"]
            if "operator config: record 1\n" not in text:
                bad.append(f"the config is not named by its label: {text}")
            if res["run"]:
                ws.file.write_text(CONFIG)
                ws.copy(res["run"]).write_text("x = 1\n")
                for flag in ("--verify", "--rollback"):
                    text += ws.run(tool, flag, res["run"])[1]
            return bad + [f"the redacted output carries {x!r}: {text}" for x in secret if x in text] + leaks(text, ws.home)
        return case

    def refused_write(tool):
        ws = OneConfig(tmp)
        _rc, out = ws.run(tool, *SET_PERSONAL)
        ws.folder.chmod(0o500)
        try:
            if not unwritable(ws.folder):
                return []          # root: the plant does not bite
            rc, out = ws.run(tool, *SET_PERSONAL, "--apply", "--plan", digest_of(out))
        finally:
            ws.folder.chmod(0o700)
        bad = [] if rc == 1 and ws.file.read_text() == CONFIG and "config:." in out else [f"exit {rc}, {out}"]
        return bad + leaks(out, ws.home)

    probed(a, tmp, {"a run": printed(["personal"], 0, "tracker personal"),
                    "a stop": printed(["work"], 1, "it carries another organization"),
                    "a refused write": refused_write}, {
        "the preview names the trackers": ("a run", "    if say.redact:\n        return out + [f\"  {len(plan.config_edits)}", "    if False:\n        return out + [f\"  {len(plan.config_edits)}"),
        "the config is not labelled": ("a run", "                + ([CONFIG_KEY] if plan.config_root is not None else [])):\n", "                ):\n"),
        "an error names no root": ("a refused write", "        return CONFIG_PREFIX + full.name\n", "        return raw\n")})


# --------------------------------------------------------------------------- #
# One organization closed, archived or reopened.
# --------------------------------------------------------------------------- #

ENDED = "2026-01-31"                 # past on any day this suite runs
CLOSE = ("--close-organization", "org-b", "--end-date", ENDED)
ARCHIVE = ("--archive-organization", "org-b")
REOPEN = ("--reopen-organization", "org-b")
RECORD_B = "_config/org-b.md"
HANDOFF = "_config/SESSION_STATE.md"
SPLIT_FIRST = "is still the one handoff every organization shares"
NO_ADD = "another organization is closed or archived and SESSION_STATE.md is still the one shared handoff"
ENTRY_B = ("- kind: name", "  value: Example Client", "  confidence: high")


class Ending(TwoOrgs):
    """TwoOrgs for the lifecycle verbs. `state` is org-b's, written by hand, with `end` as its
    end date once it has ended; `shared` plants a SESSION_STATE.md every organization shares."""

    def __init__(self, tmp: Path, *, state="active", end=ENDED, shared=False, **kw):
        super().__init__(tmp, **kw)
        if state != "active":
            self.by_hand("org-b", state, end)
        if shared:
            write(self.root / HANDOFF, "# Session state\n\nThe quarter plan is open.\n")

    def by_hand(self, oid: str, state: str, end=ENDED) -> None:
        self.edit(oid, "lifecycle_state: active", f"lifecycle_state: {state}" + (f"\nend_date: {end}" if end else ""))

    def field(self, name: str, oid: str = "org-b"):
        return read_frontmatter(self.root / f"_config/{oid}.md")[0].get(name)

    def act(self, tool: Path, *action) -> tuple:
        return self.apply(tool, *action, store=False)

    def acts(self, tool: Path, *action) -> list:
        rc, out, _run = self.act(tool, *action)
        return [] if rc == 0 and "planned 1 = touched 1; no other change" in out else [f"{action[0]}: exit {rc}, {out}"]

    def refuses(self, tool: Path, want: str, *action) -> list:
        """The problems with a verb that must stop, for that one reason, and write nothing."""
        before = self.hashes()
        rc, out = self.run(tool, *action, store=False)
        stops = re.findall(r"^STOP: (.*)$", out, flags=re.M)
        if rc == 1 and len(stops) == 1 and want in stops[0] and self.hashes() == before:
            return []
        return [f"{action[0]}: exit {rc}, want one stop with {want!r}: {out}"]

    def planned(self, tool: Path, plan: str, body: str) -> dict:
        """What `body` puts in `out` about the admitted `plan`. CHANGE(op, field, value) is a
        change of org-b's record; PLAN(*changes) is one act of them by the harness's producer."""
        return self.ask(tool, f"""
def CHANGE(op, field, value): return H.Change({RECORD_B!r}, op, field, value, 'org-field', 't')
def PLAN(*changes, producer=H.PRODUCER, creates=()):
    view = H._View(ROOT)
    for change in changes:
        view.consult(change.path)
    acts = (H.Act('t', changes),) if changes else ()
    return H.Plan(ROOT, producer, acts, (), view.consulted_tuple(), creates)
ENTRY = {ENTRY_B!r}
NEW = lambda oid: (f'_config/{{oid}}.md', (f'---\\nentity_type: Organization\\norganization_id: {{oid}}\\n'
       'lifecycle_state: active\\nrelationship: self\\nprotection: []\\n---\\n').encode())
plan = H.admit({plan})
""" + body)

    def admits(self, tool: Path, plan: str) -> list:
        return self.planned(tool, plan, "out = {'stops': plan.stops}\n")["stops"]

    def other(self, name: str, *args, roots: int = 2, text=None) -> tuple:
        """Another shipped tool on this workspace: (exit, stdout, stderr). It finds the
        protection list and the roster where an install keeps them."""
        given = ("--root", str(self.root), "--workspace-root", str(self.ws))[:2 * roots]
        env = {k: v for k, v in self.env().items() if not k.startswith("PMO_")}
        proc = subprocess.run([sys.executable, str(TOOLS_DIR / name), *args, *given], input=text,
                              capture_output=True, text=True, env=env, cwd=str(self.home), timeout=300)
        return proc.returncode, proc.stdout, proc.stderr

    def split(self) -> None:
        rc, out, err = self.other("build-handoff-index.py", "--split-to", "org-a", "--apply")
        if rc != 0:
            raise AssertionError(f"the split: exit {rc}, {out}{err}")


NODE_TOOLS = ("stamp-node-frontmatter.py", "backfill-relationship-edges.py")
RESOLVER = "resolve-run-organization.py"
COMPOSER = "compose-portfolio.py"
LOOSE = "proj-loose"                                     # org-b's by its own key; it names no portfolio
WORK_B = ("proj-b", "b-delivery", "port-b", LOOSE)       # every id of org-b's projects and portfolio


def serves_a_project_when(state: str) -> tuple:
    """The break that serves a run on a project (--project) of an organization in `state`."""
    old = '        if orgs[org][1] != "active":\n'
    return "split", old, old.replace(":\n", f' and (rung, orgs[org][1]) != ("anchor", "{state}"):\n'), RESOLVER


def names_its_work(text: str, *args) -> list:
    """The ids of WORK_B in `text`, without those the call was given."""
    return [i for i in WORK_B if i in text and not any(i in str(arg) for arg in args)]


def kept_beside(ws: Ending) -> tuple:
    """Where the protection list and the sweep's baseline lie for this workspace."""
    instance, baseline = ws.ws / "pmo-instance", ws.home / "baseline"
    instance.mkdir(exist_ok=True)
    baseline.mkdir(exist_ok=True)
    return instance, baseline


def read_by_the_tools(ws: Ending, tool: Path) -> dict:
    """What each tool of the reader table (operational-artifact inventory § 10) answers for
    org-b, and what each of them names of org-b's work, by stream. proj-b/notes.md names
    Organization A, so the sweep has a crossing to report; LOOSE is a loose end of org-b's, a
    project whose rollup names no portfolio. The document index is built on the first call for a
    workspace and only asked after that, so an organization that ends between two calls ends
    after the build."""
    write(ws.root / "proj-b" / "notes.md", "A note that names Organization A.\n")
    write(ws.root / LOOSE / "PROJECT.md",
          f"---\nid: {LOOSE}\nentity_type: Project\nproject_id: {LOOSE}\n{KEY}: org-b\n---\n# A loose end\n")
    write(ws.root / LOOSE / f"04-PMO-Operations/{LOOSE}_Rollup.md",
          (FIXTURE / "proj-b/04-PMO-Operations/proj-b_Rollup.md").read_text(encoding="utf-8")
          .replace("proj-b", LOOSE).replace("portfolio_id: port-b\n", ""))
    instance, baseline = kept_beside(ws)
    dest = str(ws.root / "org-b-home" / "new.md")
    composer, dated = str(tool.parent / COMPOSER), ("--as-of", "2026-07-16")
    out, named = {}, {}

    def heard(name: str, stream: str, text: str, *args) -> None:
        ids = names_its_work(text, *args)
        if ids:
            named[name, stream] = sorted({*named.get((name, stream), ()), *ids})

    def ask(name: str, *args, **how) -> tuple:
        """(exit, stdout) of a tool. Both its streams are heard."""
        rc, text, said = ws.other(name, *args, **how)
        heard(Path(name).name, "stdout", text, *args)
        heard(Path(name).name, "stderr", said, *args)
        return rc, text

    out["a run that names it"] = ask(RESOLVER, "--org", "org-b", roots=1)[0]
    out["a run on its project"] = ask(str(tool.parent / RESOLVER), "--project", str(ws.root / "proj-b"), roots=1)[0]
    rc, text = ask(RESOLVER, "--json", roots=1)
    out["a run that names none"] = (rc, json.loads(text)["organization_id"])
    placed = json.loads(ask("resolve-path-organization.py", str(ws.root / "proj-b/PROJECT.md"), "--json")[1])
    out["its path"] = (placed["class"], placed["organization_id"], placed["lifecycle_state"])
    for name, args in (("its roll-up", ("--organization", "org-b")), ("its portfolio", ("--portfolio", "port-b"))):
        rc, text = ask(composer, *args, *dated, roots=1)
        out[name] = (rc, "proj-b" in text)
    # A run of org-a's, or one that is refused, names what an active organization or none owns.
    for name, args in (("org-a's roll-up", ("--organization", "org-a")), ("org-a's portfolio", ("--portfolio", "port-a")),
                       ("no portfolio named", ()), ("a portfolio nobody has", ("--portfolio", "port-x"))):
        rc, text, said = ws.other(composer, *args, *dated, roots=1)
        out[name] = (rc, "proj-a" in text, "port-a" in said, names_its_work(text + said, *args))
    out["its handoff"] = ask("build-handoff-index.py", "--served", "--org", "org-b")
    rc, text = ws.run(tool, "--relocate-note", f"{NOTE_K5}=org-b")
    heard(HARNESS.name, "both", text)
    out["a note moved to its home"] = rc
    spec = write(ws.home / "spec.json", json.dumps({"spec_version": 1, "organizations": [{
        "organization_id": "org-c", "organization_name": "Organization C", "relationship": "client",
        "protection": [{"kind": "name", "value": "Organization C", "confidence": "high"}],
        "operator_person": {"person_id": "person-org-c", "full_name": "Operator (synthetic)", "primary_role": "Program manager"}}]}))
    out["another one added"] = ask("add-organization.py", "--spec", str(spec), roots=1)[0]
    out["org-a's export"] = ask("export-organization.py", "--org", "org-a", "--memory-root", str(ws.store))[0]
    out["its disposal, previewed"] = ask("dispose-organization.py", "--org", "org-b", "--memory-root", str(ws.store))[0]
    rc, _text = ask("../generate-protection-needles.py", "--workspace-root", str(ws.ws), "--apply", roots=0)
    needles = instance / "localized-context-needles.txt"
    out["the protection list"] = (rc, "organization=org-b confidence=high\nExample Client\n" in needles.read_text())
    rc, text = ask("org-scan.py", "write", "--needles", str(needles), "--allowlist", os.devnull,
                   "--tool", "Write", "--destination", dest,
                   text=json.dumps({"file_path": dest, "content": "plain\n"}))
    out["a write into its home"] = (rc, *text.split("\t")[:3])
    rc, text = ask("org-scan.py", "filing", "--needles", str(needles), "--allowlist", os.devnull,
                   "--binding", "org-b", text="plain\n")
    out["a filing to its tracker"] = (rc, *text.split("\t")[:3])
    index = ws.home / "index.db"
    if not index.exists():
        for side in "ab":
            write(ws.root / f"proj-{side}" / "plan.md", (
                f"---\npath: proj-{side}/plan.md\nfilename: plan.md\nfile_format: md\ndomain: managed\n"
                f"type: charter\nproject: proj-{side}\nfolder: proj-{side}\nmanaged_by: file-router\n"
                "lifecycle_state: active\ntrust_category: controlled-truth\ncreated_date: 2026-06-01\n---\nA plan.\n"))
        ask("build-doc-index.py", "--rebuild", "--db", str(index))
    rc, text = ask("build-doc-index.py", "--query", "orphan", "--db", str(index))
    out["the document index"] = (rc, "proj-a/plan.md" in text, "proj-b/plan.md" in text)
    for row, name in (("the label tool", NODE_TOOLS[0]), ("the link tool", NODE_TOOLS[1])):
        rc, text = ask(name, "--output-format", "json")
        out[row] = ("proj-a/plan.md" in text, "proj-b/plan.md" in text, json.loads(text)["left_out"]["closed"] > 0)
    rc, text = ask("sweep-organization-crossings.py", "--baseline-dir", str(baseline))
    found = re.findall(r"^FINDING\t(p-\w+)\tf-\w+\tkind=crossing", text, flags=re.M)
    out["the sweep"] = (rc, [re.findall(rf"^PARTITION\t{p}\tkind=(\w+)\tstate=(\w+)", text, flags=re.M)[0] for p in found])
    out["what names its work"] = named
    return out


def reader_answers(state: str) -> dict:
    """read_by_the_tools() after the split, with org-b in `state` and org-a active."""
    active = state == "active"
    refused = (2, False, True, ["port-b"] if active else [])
    return {
        "a run that names it": 0 if active else 31, "a run on its project": 0 if active else 31,
        "a run that names none": (30, None) if active else (0, "org-a"),
        "its path": ("resolved", "org-b", state),
        "its roll-up": (0, active),
        "its portfolio": (0, active),
        "org-a's roll-up": (0, True, True, []), "org-a's portfolio": (0, True, True, []),
        "no portfolio named": refused, "a portfolio nobody has": refused,
        "its handoff": (0, "projects/org-b-home/_config/HANDOFF.md\n") if active else (31, ""),
        "a note moved to its home": 0 if active else 1,
        "another one added": 0, "org-a's export": 1,
        "its disposal, previewed": 0 if state == "archived" else 2,
        "the protection list": (0, True),
        "a write into its home": (0, "allow", "-", "placed") if active else (0, "always", "002", "closed-org"),
        "a filing to its tracker": (0, "allow", "-", "bound") if active else (0, "always", "SEG-008", "closed-org"),
        "the document index": (0, True, active),
        "the label tool": (True, active, not active),
        "the link tool": (True, active, not active),
        "the sweep": (1, [("active" if active else "closed", "EVALUATED")]),
        # The control: while it is active, the same search finds its work on both streams.
        "what names its work": {
            (RESOLVER, "stdout"): ["port-b"], (COMPOSER, "stdout"): ["proj-b"], (COMPOSER, "stderr"): ["port-b", LOOSE],
            ("build-doc-index.py", "stdout"): ["proj-b"], (NODE_TOOLS[0], "stdout"): ["port-b", "proj-b", LOOSE],
            (NODE_TOOLS[1], "stdout"): ["proj-b", LOOSE]} if active else {}}


def answers_differ(ws: Ending, tool: Path, state: str) -> list:
    got, want = read_by_the_tools(ws, tool), reader_answers(state)
    return [f"{state}: {row}: {got[row]}, want {want[row]}" for row in want if got[row] != want[row]]


ROLLUP_A, RECORD_A = "proj-a/04-PMO-Operations/proj-a_Rollup.md", "_config/port-a/portfolio-record.md"
OLDER_A = "_config/port-a/older-record.md"
WORK_A = ("proj-a", "port-a")       # every id and path of org-a's work, in every tree below, holds one of these
# What can be wrong with a file of org-a's: the files it concerns, a line, and what stands in its
# place in the last of them. No other file holds a value that starts with zz-. A sound file counts
# too: org-a's rollup names org-b's project, in key_dependencies and in cross_project_conflicts.
SOUND = "a sound rollup"
DAMAGES = {
    "a join key": ((ROLLUP_A,), "project_id: proj-a\n", "project_id: proj-a # zz-key\n"),
    "a rollup's type": ((ROLLUP_A,), "(composed)\n", "(composed) # zz-type\n"),
    "a record's field": ((RECORD_A,), "lifecycle_state: active\n", "lifecycle_state: zz-state\n"),
    "a portfolio in two states": ((RECORD_A, OLDER_A), "lifecycle_state: active\n", "lifecycle_state: archived\n")}


def damage(ws: Ending, kind: str, twin: str = "") -> str:
    """Damage a file of org-a's and return its path. With `twin` it is a file of a copy of
    org-a's project or portfolio, under an id with that ending, so one tree can hold several."""
    if kind == SOUND:
        return ROLLUP_A
    files, line, wrong = DAMAGES[kind]
    own = next(i for i in WORK_A if i in files[0])
    if twin:
        folder = ws.root / files[0][:files[0].index(own)] / own
        for path in sorted(folder.rglob("*.md")):
            write(ws.root / path.relative_to(ws.root).as_posix().replace(own, own + twin),
                  path.read_text(encoding="utf-8").replace(own, own + twin))
        files, line, wrong = [f.replace(own, own + twin) for f in files], line.replace(own, own + twin), wrong.replace(own, own + twin)
    text = (ws.root / files[0]).read_text(encoding="utf-8")
    if text.count(line) != 1:
        raise AssertionError(f"fixture edit: {text.count(line)} matches for {line!r}")
    write(ws.root / files[-1], text.replace(line, wrong))
    return files[0]


def third_organization(ws: Ending) -> None:
    """org-c, active, with a portfolio: a move out of org-b needs somewhere to go."""
    for rel in (RECORD_B, "_config/port-b/portfolio-record.md"):
        text = (ws.root / rel).read_text(encoding="utf-8")
        write(ws.root / rel.replace("org-b", "org-c").replace("port-b", "port-c"),
              text.replace("org-b", "org-c").replace("port-b", "port-c").replace("Example Client", "Organization C"))


MOVE_B = ("--move-record", "org-c", "proj-b/PROJECT.md")


def said_by_the_tools(ws: Ending, tool: Path, only=()) -> dict:
    """{(tool, stream): what it says}, over every tool of the reader table (operational-artifact
    inventory § 10), each run on every way of its own to the records and rollups: the runs that serve
    org-b, those that serve nobody, and those on org-a that are neither its export nor its disposal.
    An id the call was given is taken out of the answer; a path is not. `only` leaves the first
    call of each of those tools."""
    third_organization(ws)
    said, done = {}, set()
    of_a, new_b = str(ws.root / "proj-a" / "PROJECT.md"), str(ws.root / "org-b-home" / "new.md")

    def ask(name: str, *args, **how) -> None:
        here, known = tool.parent / name, Path(name).name
        if only and (known not in only or known in done):
            return
        done.add(known)
        rc, *streams = ws.other(str(here) if here.exists() else name, *args, **how)
        for stream, text in zip(("stdout", "stderr"), streams):
            for given in WORK_A:
                if any(given in str(arg) for arg in args):
                    text = re.sub(rf"(?<![\w/-]){given}(?![\w/-])", "GIVEN", text)
            said[known, stream] = said.get((known, stream), "") + text

    dated, store = ("--as-of", "2026-07-16"), ("--memory-root", str(ws.store))
    for args in (("--portfolio", "port-b"), ("--organization", "org-b"), (), ("--portfolio", "port-a"), ("--organization", "org-a")):
        ask(COMPOSER, *args, *dated, roots=1)
    for args in (("--org", "org-b", "--json"), ("--org", "org-a"), ("--project", of_a)):
        ask(RESOLVER, *args, roots=1)
    ask(HARNESS.name, *MOVE_B, "--portfolio", "port-c")
    ask(HARNESS.name, "--set-key", "org-b", "proj-b/PROJECT.md", roots=1)
    ask(HARNESS.name, "--relocate-note", f"{NOTE_K5}=org-b", *store)
    ask(HARNESS.name, *CLOSE)
    for args in (("--served", "--org", "org-b"), ("--served", "--org", "org-a"), ("--check",)):
        ask("build-handoff-index.py", *args)
    if not only or "add-organization.py" in only:
        ask("add-organization.py", "--spec", str(write(ws.home / "spec.json", json.dumps({
            "spec_version": 1, "organizations": [{
                "organization_id": "org-d", "organization_name": "Organization D", "relationship": "client",
                "protection": [{"kind": "name", "value": "Organization D", "confidence": "high"}],
                "operator_person": {"person_id": "person-org-d", "full_name": "Operator (synthetic)",
                                    "primary_role": "Program manager"}}]}))), roots=1)
    if only:
        return said
    instance, baseline = kept_beside(ws)
    needle_list, index = str(instance / "localized-context-needles.txt"), str(ws.home / "index.db")
    ask("../generate-protection-needles.py", "--workspace-root", str(ws.ws), "--apply", roots=0)
    ask("resolve-path-organization.py", of_a)
    ask("resolve-path-organization.py", new_b, "--json")
    ask("export-organization.py", "--org", "org-b", *store)
    ask("org-scan.py", "write", "--needles", needle_list, "--allowlist", os.devnull, "--tool", "Write",
        "--destination", new_b, text=json.dumps({"file_path": new_b, "content": "plain\n"}))
    ask("org-scan.py", "filing", "--needles", needle_list, "--allowlist", os.devnull, "--binding", "org-b", text="plain\n")
    ask("build-doc-index.py", "--rebuild", "--db", index)
    ask("build-doc-index.py", "--query", "orphan", "--db", index)
    for name in NODE_TOOLS:
        ask(name)
    ask("sweep-organization-crossings.py", "--baseline-dir", str(baseline))
    ws.by_hand("org-b", "archived")     # only then does its disposal read the records
    ask("dispose-organization.py", "--org", "org-b", *store)
    return said


# Who names the file while its organization is active: the control of the cases below.
_RECORDS_ARE_READ_BY = {(COMPOSER, "stderr"), (HARNESS.name, "stdout"), (RESOLVER, "stderr"),
                        ("add-organization.py", "stderr"), ("build-handoff-index.py", "stderr")}
SPEAKS_OF = {
    SOUND: {(HARNESS.name, "stdout")}, "a join key": {(COMPOSER, "stderr")},
    "a rollup's type": {(COMPOSER, "stderr"), (HARNESS.name, "stdout"), (RESOLVER, "stderr"), (RESOLVER, "stdout")},
    "a record's field": _RECORDS_ARE_READ_BY, "a portfolio in two states": _RECORDS_ARE_READ_BY}
# What each says instead once org-a has ended, in a tree with two damaged files of a kind: the
# resolver and the harness read no join key, and one id in two states is two records.
_SET_ASIDE = "damaged rollup(s) of a closed or archived organization, set aside"
COUNTS_OF = {
    ("a join key", "a rollup's type"): {
        (COMPOSER, "stderr"): "damaged rollup(s) set aside, of a closed or archived organization: 2",
        (RESOLVER, "stderr"): f"1 {_SET_ASIDE}", (RESOLVER, "stdout"): f"1 {_SET_ASIDE}",
        (HARNESS.name, "stdout"): "1 damaged rollup(s) of organization org-a [{state}] are set aside"},
    ("a record's field", "a portfolio in two states"): dict.fromkeys(
        _RECORDS_ARE_READ_BY, "organization org-a [{state}]: 3 damaged Portfolio record(s), not named here")}


def speaks(tmp: Path, kind: str):
    """While org-a is active the tools that read the file name it, so that somebody mends it."""
    def case(tool):
        ws = Ending(tmp)
        path = damage(ws, kind)
        said = said_by_the_tools(ws, tool, only={name for name, _stream in SPEAKS_OF[kind]})
        return [f"{name} does not name the file on {stream}" for name, stream in sorted(SPEAKS_OF[kind])
                if path not in said.get((name, stream), "")]
    return case


def ended_files(tmp: Path, state: str) -> dict:
    """A case for each kind of file, with two damaged ones of org-a's beside its sound rollup, org-a
    closed or archived: every tool counts them where it read them, and none names one."""
    def case_of(kinds, counts):
        def case(tool):
            ws = Ending(tmp)
            for n, kind in enumerate(kinds):
                damage(ws, kind, twin=f"-{n}")
            ws.by_hand("org-a", state)
            said = said_by_the_tools(ws, tool)
            bad = [f"{name} on {stream} says {word}" for (name, stream), text in sorted(said.items())
                   for word in (*WORK_A, "zz-", "Traceback") if word in text]
            return bad + [f"{name} on {stream} does not say {want!r}" for (name, stream), text in counts.items()
                          for want in [text.format(state=state)] if want not in said[name, stream]]
        return case
    return {f"{' and '.join(kinds)}, {state}": case_of(kinds, counts) for kinds, counts in COUNTS_OF.items()}


def project(ws: Ending, folder: str, *lines: str) -> str:
    """A project under `folder`: proj-a's PROJECT.md under that name, with `lines` in the place
    of the line that names its portfolio. Its path."""
    name = folder.rsplit("/", 1)[-1]
    text = (ws.root / "proj-a/PROJECT.md").read_text(encoding="utf-8").replace("proj-a", name)
    write(ws.root / folder / "PROJECT.md", text.replace("portfolio_id: port-a\n", "".join(f"{line}\n" for line in lines)))
    return f"{folder}/PROJECT.md"


PORT_X = "_config/port-x/portfolio-record.md"


def nobodys_portfolio(ws: Ending) -> None:
    """A Portfolio record that no organization owns, with one project, which is org-a's by its own key."""
    text = (ws.root / RECORD_A).read_text(encoding="utf-8")
    write(ws.root / PORT_X, text.replace("port-a", "port-x").replace("owner_org_id: org-a\n", ""))
    project(ws, "proj-a-keyed", "portfolio_id: port-x", "owner_org_id: org-a")


def says_of(work: tuple):
    """problems(what, said, *want) for lines that may hold no word of `work`."""
    def problems(what: str, said: str, *want: str) -> list:
        return [f"{what} says {word}: {said}" for word in (*work, "Traceback") if word in said] + [
            f"{what} does not say {text!r}: {said}" for text in want if text not in said]
    return problems


# Lifecycle plans for org-b, files that change beside a run, and what each apply says: for ask().
APPLIES = """
def PLAN(state, **kw): return H.admit(H.build_lifecycle_plan(ROOT, 'org-b', state, workspace_root=WS, **kw))
def TOUCH(*rels):
    for rel in rels:
        (ROOT / rel).write_text((ROOT / rel).read_text() + 'Edited.' if (ROOT / rel).exists() else 'New.')
def APPLY(name, plan, beside=None):
    H._FAULT['before_verify'] = beside
    res = H.apply(plan, plan_digest=H.digest(plan))
    out[name] = [res['exit'], ' / '.join(res['findings'])]
    return res['run_id']
"""
VERIFY_FAILED = "the files that V2 counts: this run's verify-failed entry in _config/.migration-harness-journal.jsonl names them"
IN_INTENT = "compare with this run's intent entry in _config/.migration-harness-journal.jsonl, which holds every file as it was"


def others_lines(tmp: Path, state: str) -> dict:
    """Every line of the harness's own that speaks of an organization the run was not given, asked
    for with org-a closed or archived, in runs on org-b. Each counts what is org-a's, under org-a's
    id and state, and none holds a path or an id of its work: a line added later that names one
    turns these cases red. The commands are previews on one tree, so nothing they say is of a write."""
    whose = f"organization org-a [{state}]"
    problems = says_of(WORK_A)

    def previews(tool):
        ws = Ending(tmp)
        third_organization(ws)
        project(ws, "proj-b/proj-a-inside", "portfolio_id: port-a")
        nobodys_portfolio(ws)
        project(ws, "org-a-home/proj-a-placed", "portfolio_id: port-x")       # its folder alone says whose it is
        ws.by_hand("org-a", state)
        bad = problems("the move", ws.run(tool, *MOVE_B, "--portfolio", "port-c", store=False)[1],
                       f"2 reference(s) in files of {whose} will cross and stay as they are: no file of a closed or an "
                       f"archived organization can be repaired",
                       f"1 folder(s) in it are projects of {whose} and do not move")
        reopened = "; to key this record, reopen the organization first" if state == "closed" else ""
        way_on = ("the act stops (§ 3.0d). Name another portfolio in the projects that are not of that organization, "
                  "and key that one\n")
        placed = f"1 member(s) belong to {whose} by the folder they are in; {way_on}"
        for oid, want in (
                ("org-b", f"1 member(s) belong to {whose} by their own key; {way_on}"), ("org-b", placed),
                ("org-a", f"this act would clear the key of 1 member(s) of {whose}, so it stops (§ 3.0d). They are "
                          f"placed by their own key as they are{reopened}\n")):
            rc, said, err = ws.other(str(tool), "--set-key", oid, PORT_X, roots=1)
            bad += ([] if rc == 1 else [f"the key plan for {oid}: exit {rc}, want a stop: {said}"]) + problems(
                f"the key plan for {oid}", said + err, want)
        for name, oid, key, want in (        # a second record would settle every member, one with a key or none
                ("second", "org-b", "", f"3 member(s) belong to {whose} by the key of a Portfolio record; the act stops "
                                        f"(§ 3.0d). Keep one record of that portfolio first\n"),
                ("older", "org-a", "owner_org_id: org-a-old\n", f"1 member(s) belong to {whose} by the key of a Portfolio "
                 f"record, and carry a key of their own; the act stops (§ 3.0d). Take those keys out by hand first\n")):
            text, record = (ws.root / PORT_X).read_text(encoding="utf-8"), f"_config/{name}/portfolio-record.md"
            write(ws.root / record, text.replace("port-x", "port-a").replace("lifecycle_state:", f"{key}lifecycle_state:", 1))
            if name == "second":
                project(ws, "proj-a-second", "portfolio_id: port-a", "owner_org_id: org-b")
            else:
                write(ws.root / "_config/org-a-old.md", _org("org-a-old", "closed", "employer", "Organization A former"))
                ws.edit("org-a", "relationship:", "supersedes: org-a-old\nrelationship:")
                for path in (ws.root / RECORD_A, ws.root / "_config/second/portfolio-record.md"):
                    path.unlink()
            rc, said, err = ws.other(str(tool), "--set-key", oid, record, roots=1)
            bad += ([] if rc == 1 else [f"the key plan for the {name} record: exit {rc}, want a stop: {said}"]) + problems(
                f"the key plan for the {name} record", said + err, want)
        path = ws.root / "proj-a-keyed/PROJECT.md"         # the guide's way on: that key is taken out by hand
        write(path, path.read_text(encoding="utf-8").replace("owner_org_id: org-a\n", ""))
        for oid, exits, want in (("org-b", 1, (placed,)), ("org-a", 0, ())):     # it can still be keyed to its own
            rc, said, err = ws.other(str(tool), "--set-key", oid, PORT_X, roots=1)
            bad += ([] if rc == exits else [f"the key plan for {oid} with the key taken out: exit {rc}, {said}"]) + problems(
                f"the key plan for {oid} with the key taken out", said + err, *want)
        return bad

    def one_portfolio(tool):
        """org-a's portfolio is the only active one, so a project that names none counts as part of it."""
        ws = Ending(tmp)
        third_organization(ws)
        for name in ("port-b", "port-c"):
            path = ws.root / f"_config/{name}/portfolio-record.md"
            write(path, path.read_text(encoding="utf-8").replace("lifecycle_state: active", "lifecycle_state: archived"))
        project(ws, "proj-a-loose")
        ws.by_hand("org-a", state)
        rc, said = ws.run(tool, *MOVE_B, store=False)
        bad = ([] if rc == 1 else [f"the move: exit {rc}, want a stop: {said}"]) + problems(
            "the move", said, f"the only active portfolio is one of {whose}, and a project that names none belongs to it")
        rc, said = ws.run(tool, *CLOSE, store=False)
        bad += problems("the close", said, f"1 project(s) of {whose} name no portfolio, so each counts as part of the one active portfolio")
        return bad + [f"the close says of a project of org-a's that it is nobody's: {said}"] * ("belongs to no organization" in said)

    def applied(tool):
        """What an apply and a verify say of org-a's files that change beside the run, in one
        process: before the first write, beside a failed run, after a sound one, beside a kept one."""
        ws = Ending(tmp)
        write(ws.root / "proj-a/notes.md", "A note.\n")
        ws.by_hand("org-a", state)
        said = ws.ask(tool, APPLIES + f"""
def BESIDE(root):
    TOUCH('proj-a/PROJECT.md', 'proj-a/new.md')
    (ROOT / 'proj-a/notes.md').unlink()
def BOTH(root):
    TOUCH({ROLLUP_A!r}, {RECORD_B!r})
close = PLAN('closed', end_date={ENDED!r})
TOUCH({RECORD_A!r})
APPLY('the tree moved', close)
mine = (ROOT / {RECORD_B!r}).read_bytes()
APPLY('failed', PLAN('closed', end_date={ENDED!r}), BOTH)
(ROOT / {RECORD_B!r}).write_bytes(mine)
run = APPLY('sound', PLAN('closed', end_date={ENDED!r}))
TOUCH({ROLLUP_A!r})
out['verified'] = [0, ' / '.join(H.verify(ROOT, run)['findings'])]
run = APPLY('kept', PLAN('active'), BESIDE)
out['verified, kept'] = [0, ' / '.join(H.verify(ROOT, run)['findings'])]
""")
        journal = "entry in _config/.migration-harness-journal.jsonl"
        beside = [f"V2: 1 file(s) of {whose} {how} outside the plan" for how in ("changed", "removed", "appeared")]
        want = {"the tree moved": (f"the tree moved since the plan was made (1 record(s) of {whose}); preview again",),
                "failed": ("the run's own files were put back", beside[0], VERIFY_FAILED), "sound": (),
                "verified": (beside[0], IN_INTENT),
                "kept": (*beside, f"check the files this run's verify-failed {journal} names"), "verified, kept": (*beside, VERIFY_FAILED)}
        bad = [p for name, texts in want.items() for p in problems(name, said[name][1], *texts)]
        if said["sound"][0] != 0:
            bad.append(f"control: the sound run ends with {said['sound']}")
        events = [json.loads(line) for line in (ws.root / JOURNAL).read_text(encoding="utf-8").splitlines()]
        listed_by = [sorted(e.get("foreign", ())) for e in events if e["event"] == "verify-failed"]
        if listed_by != [[ROLLUP_A], ["proj-a/PROJECT.md", "proj-a/new.md", "proj-a/notes.md"]]:
            bad.append(f"the journal does not name the files a line counts: {listed_by}")
        return bad

    return {f"the harness's lines, {name}, {state}": case for name, case in (
        ("previews", previews), ("one portfolio", one_portfolio), ("applied", applied))}


def own_lines(tmp: Path):
    """What the harness says in the runs on the organization that they close, archive and reopen.
    The run writes that organization's record, and names it; its work is counted as in any other
    run, from the close to the reopen, and named again after that."""
    problems = says_of((*WORK_B, "org-b-home/", "zz-own"))

    def beside(state: str, *hows: str) -> list:
        return [f"V2: 1 file(s) of organization org-b [{state}] {how} outside the plan" for how in hows]

    def case(tool):
        ws = Ending(tmp)
        nobodys_portfolio(ws)
        project(ws, "org-b-home/zz-own", "portfolio_id: port-x")
        key = (str(tool), "--set-key", "org-b", "org-b-home/zz-own/PROJECT.md")
        rc, said, err = ws.other(*key, "--apply", "--plan", digest_of(ws.other(*key, roots=1)[1]), roots=1)
        bad, keyed = [] if rc == 0 else [f"the key, while org-b is active: exit {rc}, {said}{err}"], run_id_of(said)
        rc, said, closed = ws.apply(tool, *CLOSE, store=False)
        bad += problems("the close", said.rpartition("plan digest:")[2]) + ([] if rc == 0 else [f"the close: exit {rc}, {said}"])
        copy = ws.root / f"org-b-home/zz-own/.PROJECT.md.pre-migration-{keyed}"     # of a run made before the close
        copy.chmod(0)
        bad += problems("an older run's preview, its copy shut", ws.run(tool, "--rollback", keyed)[1],
                        f"rollback of run {keyed} stopped: Permission denied: 1 file(s) of organization org-b [closed]. "
                        f"Correct the cause")
        copy.chmod(0o600)
        write(ws.root / "org-b-home/zz-own.md", "New.\n")
        path = ws.root / "proj-b/PROJECT.md"
        write(path, path.read_text(encoding="utf-8") + "Edited.\n")
        bad += problems("--verify of the close", ws.run(tool, "--verify", closed)[1],
                        *beside("closed", "changed", "appeared"), IN_INTENT)
        bad += problems("the archive's preview", ws.run(tool, *ARCHIVE, store=False)[1], RECORD_B,
                        "effect (portfolio): 1 Portfolio record(s) of organization org-b [closed] stay active and keep "
                        "their owner key; they compose nothing while the organization is not active\n")
        said = ws.ask(tool, APPLIES + f"""
plan = PLAN('archived')
TOUCH('_config/port-b/portfolio-record.md')
APPLY('its work moved', plan)
plan = PLAN('archived')
TOUCH({RECORD_B!r})
APPLY('its record moved', plan)
out['run'] = APPLY('kept', PLAN('archived'), lambda root: TOUCH('proj-b/PROJECT.md', 'org-b-home/zz-own.md'))
""")
        archived = said.pop("run")
        moved = "the tree moved since the plan was made ({}); preview again"
        two = "V2: 2 file(s) of organization org-b [archived] changed outside the plan"
        for name, want in (("its work moved", (moved.format("1 record(s) of organization org-b [closed]"),)),
                           ("its record moved", (moved.format(RECORD_B),)), ("kept", (two, "verify-failed entry"))):
            bad += problems(name, said[name][1], *want)
        bad += problems("--verify of the archive", ws.run(tool, "--verify", archived)[1], two, VERIFY_FAILED)
        copy = f"_config/.org-b.md.pre-migration-{archived}"
        (ws.root / copy).chmod(0)
        bad += problems("the rollback's preview, its copy shut", ws.run(tool, "--rollback", archived)[1],
                        f"rollback of run {archived} stopped: Permission denied: {copy}. Correct the cause")
        (ws.root / copy).chmod(0o600)
        rc, said = ws.run(tool, "--rollback", archived)
        bad += problems("the rollback's preview", said, f"  {RECORD_B}  restore from its copy")
        rc, said = ws.run(tool, "--rollback", archived, "--apply", "--plan", digest_of(said))
        bad += problems("the rollback", said, "1 restored, 0 set aside")
        rc, said, reopened = ws.apply(tool, *REOPEN, store=False)
        bad += problems("the reopen", said) + ([] if rc == 0 else [f"the reopen: exit {rc}, {said}"])
        write(path, path.read_text(encoding="utf-8") + "Edited.\n")
        said = ws.run(tool, "--verify", reopened)[1]
        return bad + [f"an active organization's file is not named: {said}"] * (
            "V2: proj-b/PROJECT.md changed outside the plan" not in said)
    return case


def alone_and_closed(tmp: Path):
    """With one organization, and that one closed, no line counts and no key plan stops."""
    def case(tool):
        ws = Ending(tmp, organizations=("org-a",))
        nobodys_portfolio(ws)
        ws.by_hand("org-a", "closed")
        said = ws.ask(tool, "out = {'counted': H._ended_files(ROOT, ['proj-a/PROJECT.md'], WS)[0]}\n")
        rc, plan, _err = ws.other(str(tool), "--set-key", "org-a", PORT_X, roots=1)
        return ([f"a line counts {said['counted']}"] if said["counted"] else []) + (
            [] if rc == 0 and "proj-a-keyed/PROJECT.md  clear " in plan else [f"the key plan: exit {rc}, {plan}"])
    return case


def names_the_ended(case: str) -> tuple:
    """The break that lets every line name what a closed or an archived organization owns."""
    old = "    return None if may_name else head\n"
    return case, old, "    return None\n", COMPOSER


@arm
def org_close_leaves_every_reader(tmp: Path, a: Arm):
    def split(tool):
        ws = Ending(tmp, shared=True)
        ws.split()
        bad = answers_differ(ws, tool, "active") + ws.acts(tool, *CLOSE)
        if (ws.field("lifecycle_state"), ws.field("end_date")) != ("closed", ENDED):
            bad.append("the record does not say closed, with its end date")
        return bad + answers_differ(ws, tool, "closed")

    def before_the_split(*homeless):
        def case(tool):
            ws = Ending(tmp, shared=True, homes={oid: None for oid in homeless})
            bad = ws.refuses(tool, SPLIT_FIRST, *CLOSE)
            if bad:
                return bad
            for oid in homeless:
                ws.edit(oid, "relationship:", f"owned_paths:\n- projects/{oid}-home\nrelationship:")
            ws.split()
            bad = ws.acts(tool, *CLOSE)
            served = ws.other("build-handoff-index.py", "--served", "--org", "org-b")
            return bad + ([] if served[:2] == (31, "") else [f"after the split and the close, --served: {served}"])
        return case

    def no_handoff(tool):
        ws = Ending(tmp, homes={"org-a": None, "org-b": None})
        bad = ws.acts(tool, *CLOSE)
        if ws.field("lifecycle_state") != "closed":
            bad.append("the record does not say closed")
        rc, served, _said = ws.other("build-handoff-index.py", "--served", "--org", "org-a")
        if rc != 0 or not served.strip() or (ws.ws / served.strip()).exists():
            bad.append(f"--served names a file that holds something: exit {rc}, {served}")
        return bad

    probed(a, tmp, {"split": split, "every one has a home": before_the_split(),
                    "one has no home": before_the_split("org-b"), "no handoff file": no_handoff,
                    **{f"{kind}, active": speaks(tmp, kind) for kind in SPEAKS_OF},
                    **ended_files(tmp, "closed"), **others_lines(tmp, "closed"),
                    "one organization, closed": alone_and_closed(tmp)}, {
        "one closed organization's files are counted": (
            "one organization, closed", "    if len(current) < 2 or not rels or all(", "    if not rels or all("),
        "one closed organization's portfolio takes no key": (
            "one organization, closed", "ended_owner(disp, head, orgs) if len(set(heads.values())) > 1 else None\n",
            "ended_owner(disp, head, orgs)\n"),
        "a closed one's key is cleared in the plan": (
            "the harness's lines, previews, closed", " and mhead == target_head and ended(member) is None:\n",
            " and mhead == target_head:\n"),
        **{f"a closed one's work is named: {name}": names_the_ended(f"the harness's lines, {name}, closed")
           for name in ("previews", "one portfolio", "applied")},
        "the state is not written": ("no handoff file", "    if state != target_state:\n        write(", "    if False:\n        write("),
        "a run on a closed one's project is served": serves_a_project_when("closed"),
        "the composer names a closed one's ids": (
            "split", 'return disp != "ok" or (self.orgs[head][1] == "active"',
            'return True or (self.orgs[head][1] == "active"', COMPOSER),
        "no stop while every one has a home": ("every one has a home", "    stops.extend(_handoff_stops(", "    list(_handoff_stops("),
        "no stop while one has no home": ("one has no home", "    stops.extend(_handoff_stops(", "    list(_handoff_stops(")})


@arm
def org_archive_read_by_protection_only(tmp: Path, a: Arm):
    def split(tool):
        ws = Ending(tmp, state="closed", shared=True)
        ws.split()
        bad = answers_differ(ws, tool, "closed") + ws.acts(tool, *ARCHIVE)
        if (ws.field("lifecycle_state"), ws.field("end_date")) != ("archived", ENDED):
            bad.append("the record does not say archived, or its end date changed")
        return bad + answers_differ(ws, tool, "archived")

    def before_the_split(tool):
        ws = Ending(tmp, state="closed", shared=True, homes={"org-b": None})
        bad = ws.refuses(tool, SPLIT_FIRST, *ARCHIVE)
        if not bad:
            ws.split()                  # the closed one needs no home
            bad = ws.acts(tool, *ARCHIVE)
        return bad

    probed(a, tmp, {"split": split, "before the split": before_the_split, "its own runs": own_lines(tmp),
                    **ended_files(tmp, "archived"), **others_lines(tmp, "archived")}, {
        "its own work is named": names_the_ended("its own runs"),
        "its record, which the run changes, is counted": (
            "its own runs", "[rel for rel in names if rel not in creates and rel not in edits]", "names"),
        "a run on an archived one's project is served": serves_a_project_when("archived"),
        "no stop": ("before the split", "    stops.extend(_handoff_stops(", "    list(_handoff_stops(")})


@arm
def org_reopen_through_harness(tmp: Path, a: Arm):
    def split(tool):
        ws = Ending(tmp, state="closed", shared=True)
        ws.split()
        bad = answers_differ(ws, tool, "closed") + ws.acts(tool, *REOPEN)
        if (ws.field("lifecycle_state"), ws.field("end_date")) != ("active", None):
            bad.append("the record does not say active, with no end date")
        return bad + answers_differ(ws, tool, "active")

    def while_shared(tool):
        ws = Ending(tmp, state="closed", shared=True)
        return ws.acts(tool, *REOPEN) + ([] if ws.field("lifecycle_state") == "active" else ["it is not active"])

    def damaged_rollup(tool):
        """Nobody has to mend it while org-b is closed; the first run after the reopen names it."""
        ws = Ending(tmp, state="closed")
        rel = "proj-b/04-PMO-Operations/proj-b_Rollup.md"
        text = (ws.root / rel).read_text(encoding="utf-8")
        write(ws.root / rel, text.replace("(composed)\n", "(composed) # note\n"))

        def said():
            composed = ws.other(str(tool.parent / COMPOSER), "--organization", "org-a", "--as-of", "2026-07-16", roots=1)
            resolved = ws.other(str(tool.parent / RESOLVER), "--org", "org-a", roots=1)
            return [(rc, rel in err, "1" if "organization: 1" in err or "1 damaged" in err else "") for rc, _out, err in (composed, resolved)]
        got = [said(), ws.acts(tool, *REOPEN), said()]
        want = [[(0, False, "1")] * 2, [], [(1, True, ""), (0, True, "")]]
        return [] if got == want else [f"closed, the reopen, reopened: {got}, want {want}"]

    def refused(state, want, *action):
        def case(tool):
            ws = Ending(tmp, state=state)
            if state == "active":       # so no missing end date answers in the place of the pair
                ws.edit("org-b", "relationship:", f"end_date: {ENDED}\nrelationship:")
            return ws.refuses(tool, f"{RECORD_B}: {want}: refused", *action)
        return case

    pairs = 'ORG_TRANSITIONS = frozenset({("active", "closed"), ("closed", "archived"), ("closed", "active")'
    probed(a, tmp, {
        "split": split, "while the handoff is shared": while_shared, "a damaged rollup": damaged_rollup,
        "an archived one reopened": refused("archived", "lifecycle_state archived → active is not a transition "
                                            "(lifecycle protocol § 3.9); archived is terminal", *REOPEN),
        "an active one archived": refused("active", "lifecycle_state active → archived is not a transition "
                                          "(lifecycle protocol § 3.9); close it first", *ARCHIVE)}, {
        "a closed one's damaged rollup is named": names_the_ended("a damaged rollup"),
        "an archive is undone": ("an archived one reopened", pairs, pairs + ', ("archived", "active")'),
        "a close is skipped": ("an active one archived", pairs, pairs + ', ("active", "archived")'),
        "a reopen is stopped": ("while the handoff is shared", "if oid in unread and oid in orgs and state != before]", "if oid in orgs and state != before]")})


# --------------------------------------------------------------------------- #
# Whose a project is, for every message that may name it (contract § 8.5).
# --------------------------------------------------------------------------- #

# Every case of a project's own fields and of its place, with org-a the organization that ends. One
# project stands for each, t-<portfolio field>-<own key>-<place>, and all of them lie in one tree,
# so one run of a tool answers for the whole table.
T_FIELD = {"none": "", "porta": "portfolio_id: port-a", "portb": "portfolio_id: port-b",
           "loose": "portfolio_id: port-x", "gone": "portfolio_id: port-gone", "bad": "portfolio_id: port-a # zz",
           "old": "portfolio_id: port-old", "two": "portfolio_id: port-two"}
T_KEY = {"none": "", "orga": "owner_org_id: org-a", "older": "owner_org_id: org-a-old", "orgb": "owner_org_id: org-b"}
# A key that is there and gives no organization. A tree holds these cases when `keys` asks for them.
T_KEY_ODD = {"neutral": "owner_org_id: neutral", "unknown": "owner_org_id: org-gone", "spoilt": "owner_org_id: org-a # zz"}
T_PLACE = {"out": "proj-b/", "ina": "org-a-home/plans/2026/", "inb": "org-b-home/"}     # proj-b/ is in nobody's folder
T_CASES = tuple((field, key, place) for field in T_FIELD for key in T_KEY for place in T_PLACE)
# What every rollup of a tree names in the place of its project's portfolio, for the composer, the
# one tool that reads it there. {} is the project's own name, so each names a portfolio apart.
T_ROLLUP = {"none": "", "portb": "portfolio_id: port-b", "past": "portfolio_id: port-past", "gone": "portfolio_id: port-gone",
            "two": "portfolio_id: port-two", "porta": "portfolio_id: port-a", "apart": "portfolio_id: {}"}
T_NAMED = re.compile(r"(?<![a-z0-9-])t-({})-({})-({})(?![a-z0-9])".format(
    *map("|".join, (T_FIELD, (*T_KEY, *T_KEY_ODD), T_PLACE))))
T_STATES = ("active", "closed", "archived")
T_PORTS = re.compile(r"(?<![a-z0-9-])port-(?:a|old)(?![a-z0-9-])")          # org-a's own portfolios
# What settles a case, and what the per-run resolver exits with for it when org-a has not decided it.
T_ROWS = {"polluted": ("§ 7.1: its portfolio_id cannot be read, so nobody can tell whose it is", 12),
          "conflicting": ("§ 8.1: its portfolio has two records with two owners, so nobody can tell", 14),
          "record": ("§ 8.3: it is its Portfolio record's organization's, in any state", 0),
          "key": ("§ 8.3: no Portfolio record carries a key for it, so its own key decides (V-PRJ-12)", 0),
          "folder": ("§ 8.5: its fields give it to nobody, and one organization owns the folder it is in", 11),
          "rollup": ("§ 8.5: the reading gives it to nobody, and its rollup names a portfolio of org-a's", 11),
          "nobody": ("§ 8.5: it is nobody's", 11),
          **{key: ("§ 8.5: a key that is there and gives no organization leaves it named", exits)
             for key, exits in (("neutral", 15), ("unknown", 13), ("spoilt", 12))}}
# Where a tool goes on counting what nobody can place, {(reader, row)}: the line lists a polluted
# portfolio_id by the project's own key and then its rollup, whatever org-a's state is, and the add
# tool changes no file that carries an ended organization's key, so it names none.
T_COUNTED = {("the report line, org-a", "polluted"), ("the report line, unscoped", "polluted"),
             ("the add tool, an owner nobody can read", "conflicting")}


def may_be_named(reader: str, case: tuple, only, rollup, spoken: bool, bare=None) -> tuple:
    """(whether a reader names a case once org-a has ended, the row that says so). `spoken` is
    whether it did while org-a was active."""
    owner, row = bare_by_the_rule(case, bare) if bare else by_the_rule(case, only, rollup)
    if owner == "org-b" and row == "folder" and (rollup == "porta" or bare == "sound" and case[0] == "old"):   # org-a's by its rollup, until org-a ends
        return reader in ("the report line, org-b", "the report line, port-b"), row
    theirs = case[1] in ("orga", "older") or (case[1] == "none" and rollup in (None, "porta") and row == "polluted")
    return spoken and owner != "org-a" and not (theirs and (reader, row) in T_COUNTED), row


def by_the_rule(case: tuple, only=None, rollup=None) -> tuple:
    """(the organization a case belongs to, or None; the row of T_ROWS that says so), from its
    place in the table and from nothing a tool answers. `only` is the one active portfolio, which
    a project that names none is part of (§ 7.2). `rollup` is the row of T_ROLLUP, asked last."""
    field, key, place = case
    if field in ("bad", "two"):
        return None, "polluted" if field == "bad" else "conflicting"
    if field == "none" and only == "port-a":
        field = "porta"
    if field in ("porta", "old", "portb"):
        return "org-b" if field == "portb" else "org-a", "record"
    if key in T_KEY_ODD:                                         # wherever it lies, whatever its rollup names
        return None, key
    if key != "none":
        return "org-b" if key == "orgb" else "org-a", "key"
    if place == "out" and rollup == "porta":
        return "org-a", "rollup"
    return {"ina": ("org-a", "folder"), "inb": ("org-b", "folder"), "out": (None, "nobody")}[place]


def bare_by_the_rule(case: tuple, bare: str) -> tuple:
    """by_the_rule() for a rollup with no PROJECT.md above it: the folder, and for a `sound` one the
    portfolio it names itself, asked last. What a damaged one names tells nobody."""
    field, _key, place = case
    if place != "out":
        return {"ina": "org-a", "inb": "org-b"}[place], "folder"
    if bare == "sound" and field in ("porta", "old", "bad", "portb"):
        return "org-b" if field == "portb" else "org-a", "rollup"
    return None, "nobody"


def table_tree(tmp: Path, state: str, *, damaged=None, only=None, fields=tuple(T_FIELD), rollup=None, alone=False,
               bare=None, keys=tuple(T_KEY)) -> Ending:
    """The tree of the table, with org-a in `state`. org-a has replaced org-a-old; port-old is an
    archived portfolio of org-a's, port-x is nobody's, port-two has two records with two owners, and
    no record carries port-gone. `damaged` damages every rollup, in its type or in a join key.
    `only` leaves that portfolio the only active one, or none. `fields` and `keys` are the rows it holds.
    `rollup` is what every rollup names, a row of T_ROLLUP; without it, what its project names.
    port-past is an archived portfolio of org-b's. `alone` ends org-c too. `bare` takes each
    case's PROJECT.md away; those in nobody's folder then lie in no project either."""
    ws = Ending(tmp)
    third_organization(ws)
    nobodys_portfolio(ws)
    write(ws.root / "_config/org-a-old.md", _org("org-a-old", "closed", "employer", "Organization A former"))
    ws.edit("org-a", "relationship:", "supersedes: org-a-old\nrelationship:")
    record = (ws.root / RECORD_A).read_text(encoding="utf-8")
    write(ws.root / "_config/port-old/portfolio-record.md",
          record.replace("port-a", "port-old").replace("lifecycle_state: active", "lifecycle_state: archived"))
    write(ws.root / "_config/port-past/portfolio-record.md", record.replace("port-a", "port-past").replace(
        "lifecycle_state: active", "lifecycle_state: archived").replace("owner_org_id: org-a", "owner_org_id: org-b"))
    two = record.replace("port-a", "port-two")
    write(ws.root / "_config/port-two/first-record.md", two.replace("owner_org_id: org-a", "owner_org_id: org-b"))
    write(ws.root / "_config/port-two/second-record.md", two)
    for path in ws.root.glob("_config/port-*/*-record.md") if only else ():
        if path.parent.name != only:
            text = path.read_text(encoding="utf-8")
            write(path, text.replace("lifecycle_state: active", "lifecycle_state: archived"))
    sheet = (ws.root / ROLLUP_A).read_text(encoding="utf-8")
    if "portb" not in fields or alone:                           # an unscoped run stops at two portfolios
        for side in "ab":
            (ws.root / f"proj-{side}/04-PMO-Operations/proj-{side}_Rollup.md").unlink()
    for field, key, place in ((field, key, place) for field in fields for key in keys for place in T_PLACE):
        name = f"t-{field}-{key}-{place}"
        folder = ("" if bare and place == "out" else T_PLACE[place]) + name
        record = project(ws, folder, *filter(None, (T_FIELD[field], {**T_KEY, **T_KEY_ODD}[key])))
        line =(T_FIELD[field].replace(" # zz", "")              # the rollup's own key is a sound one
                if rollup is None else T_ROLLUP[rollup].format(name))
        text = sheet.replace("proj-a", name).replace("portfolio_id: port-a\n", line + "\n" if line else "")
        if damaged:
            old, wrong = {"type": ("(composed)\n", "(composed) # zz\n"),
                          "key": (f"project_id: {name}\n", f"project_id: {name} # zz\n")}[damaged]
            text = text.replace(old, wrong)
        write(ws.root / folder / f"04-PMO-Operations/{name}_Rollup.md", text)
        write(ws.root / folder / "plan.md", (
            f"---\npath: {folder}/plan.md\nfilename: plan.md\nfile_format: md\ndomain: managed\ntype: charter\n"
            f"project: {name}\nfolder: {folder}\nmanaged_by: file-router\nlifecycle_state: active\n"
            f"trust_category: controlled-truth\ncreated_date: 2026-06-01\n---\nA plan.\n"))
        if bare:
            (ws.root / record).unlink()
    if state != "active":
        ws.by_hand("org-a", state)
    if alone:
        ws.by_hand("org-c", "closed")
    return ws


# How each tool of the reader table (operational-artifact inventory § 10) is made to speak of the
# cases. Each of these answers {reader: what it said, on both streams}.

def _heard(ws: Ending, tool: Path, name: str, *args, **how) -> str:
    here = tool.parent / name
    _rc, out, err = ws.other(str(here) if here.exists() else name, *args, **how)
    return out + err


T_DATED = ("--as-of", "2026-07-16")
T_MOVE = (*MOVE_B, "--portfolio", "port-c")
T_LOAD = """
import importlib.util
def LOAD(name):
    spec = importlib.util.spec_from_file_location('asked_' + name.split('-')[0], Path(H.__file__).with_name(name))
    module = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
"""


def t_halts(ws, tool):
    return {"the composer's stop": "".join(_heard(ws, tool, COMPOSER, *args, *T_DATED, roots=1) for args in (
        ("--organization", "org-b"), ("--portfolio", "port-b"), ()))}


def t_drift(ws, tool):
    return {**t_halts(ws, tool),
            "the per-run resolver's notice": "".join(_heard(ws, tool, RESOLVER, "--org", "org-b", *args, roots=1)
                                                     for args in ((), ("--json",))),
            "the move's stop": ws.run(tool, *T_MOVE, store=False)[1]}


def _last_line(ws, tool, *args) -> str:
    """The composer's report line, without the page above it."""
    return _heard(ws, tool, COMPOSER, *args, *T_DATED, roots=1).rpartition("compose-portfolio: ")[2]


def t_report(ws, tool):
    """Each run's report line: org-b's, one that serves nobody, and org-a's own."""
    return {f"the report line, {args[1]}": _last_line(ws, tool, *args) for args in (
        ("--organization", "org-b"), ("--portfolio", "port-b"), ("--portfolio", "port-x"), ("--organization", "org-a"))}


def t_unscoped(ws, tool):
    return {"the unscoped report line": _last_line(ws, tool)}


T_RUNS = ("org-b", "port-b", "port-x", "org-a")


def t_runs(ws, tool, only=None):
    """Every scoped run of the composer, or the unscoped one: its line, and the page it composes."""
    runs = {run: (f"--{'portfolio' if run.startswith('port') else 'organization'}", run) for run in T_RUNS}
    runs = {only: ()} if only else runs
    return ws.ask(tool, T_LOAD + f"""
import contextlib, io
C = LOAD('compose-portfolio.py')
for run, args in {runs!r}.items():
    page, line = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(page), contextlib.redirect_stderr(line):
        C.main(['--root', str(ROOT), *args, *{T_DATED!r}])
    out['the report line, ' + run], out['the page, ' + run] = line.getvalue(), page.getvalue()
""")


def t_move(ws, tool):
    said = ws.run(tool, *T_MOVE, store=False)[1].splitlines()
    kinds = ("reference", "folder", "old-home")
    return {**{f"the move, {kind}": "\n".join(x for x in said if x.startswith(f"effect ({kind})")) for kind in kinds},
            "the move, the rest": "\n".join(x for x in said if not re.match(f"effect .({'|'.join(kinds)})", x))}


def t_inside(ws, tool):
    """org-a owns a project's folder that lies in the project that moves."""
    ws.edit("org-a", "- projects/org-a-home\n", "- projects/org-a-home\n- projects/proj-b/t-none-orga-out\n")
    return {"the move, a folder in the way": ws.run(tool, *T_MOVE, store=False)[1]}


def t_close(ws, tool):
    return {"the close": ws.run(tool, *CLOSE, store=False)[1]}


def t_half_done(ws, tool):
    """org-b's portfolio stops between two organizations, so nobody owns it, and then projects of it
    turn up with every key and in every place. Each holds a file with a key of its own, one that
    cannot be opened, and a folder of org-b's."""
    move = ("--move-record", "org-c", RECORD_A.replace("port-a", "port-b"))
    got = ws.ask(tool, COMMAND_LINE + f"""
def BETWEEN(root):
    {STOPPED}
out['said'] = APPLIED(*{move!r}, first=lambda: H._FAULT.update(between_acts=BETWEEN))[1]
""")
    folders = [f"{T_PLACE[place]}t-loose-{key}-{place}" for key in T_KEY for place in T_PLACE]
    for folder in folders:
        project(ws, folder, *filter(None, ("portfolio_id: port-b", T_KEY[folder.rsplit("-", 2)[1]])))
        write(ws.root / folder / "keyed.md", "---\nowner_org_id: org-a\n---\nA note.\n")
        write(ws.root / folder / "shut.md", "A note.\n").chmod(0)
        (ws.root / folder / "inner").mkdir()
    ws.edit("org-b", "- projects/org-b-home\n", "- projects/org-b-home\n" + "".join(
        f"- projects/{folder}/inner\n" for folder in folders))
    said = ws.run(tool, *move, store=False)[1]
    shut = ws.ask(tool, COMMAND_LINE + f"""
said = []
for folder in {folders!r}:
    def SHUT(*args):
        raise PermissionError(13, 'Permission denied', str(ROOT / folder / 'shut.md'))
    H._move_facts = SHUT
    said += [CLI(*{move!r})[1], *H._still_open(ROOT)]
out['said'] = '\\n'.join(said)
""")["said"]
    stop = [x for x in ws.apply(tool, "--move-record", "org-b", move[2], store=False)[1].splitlines()
            if " stopped: Permission denied: " in x]            # the put-back reads every file, so it stops on one
    for folder in folders:
        (ws.root / folder / "shut.md").chmod(0o644)
    ws.apply(tool, "--move-record", "org-b", move[2], store=False)
    again = set(T_NAMED.findall(ws.run(tool, *move, store=False)[1]))       # org-b's by the record again: all named
    off = [] if HALF in got["said"] else [f"not half done: {got['said']}"]
    off += [] if len(stop) == 1 else [f"put back while files are shut, it stops with {stop}"]
    off += [f"put back, the preview names {len(again)} of {len(folders)}"] * (len(again) != len(folders))
    return {"the finish of a move": "\n".join((said, *stop)) + "".join(f"Traceback: {what}" for what in off),
            "a half-done move, a file nobody can open": shut}


def t_key_plan(ws, tool):
    return {"the key plan": _heard(ws, tool, HARNESS.name, "--set-key", "org-b", PORT_X, roots=1)}


def t_second(ws, tool):
    """A second record of org-a's portfolio, with no owner key, is to get one; and a record that
    carries org-a's older id is to carry org-a's own."""
    def plan(oid, record):
        return _heard(ws, tool, HARNESS.name, "--set-key", oid, record, roots=1)
    second, older = "_config/second/portfolio-record.md", ws.root / "_config/port-old/portfolio-record.md"
    write(ws.root / second, (ws.root / PORT_X).read_text(encoding="utf-8").replace("port-x", "port-a"))
    write(ws.root / "_config/older/portfolio-record.md", older.read_text(encoding="utf-8").replace(
        "owner_org_id: org-a", "owner_org_id: org-a-old"))
    older.unlink()
    return {**{f"the key plan of a second record, {oid}": plan(oid, second) for oid in ("org-a", "org-b", "org-c")},
            "the key plan of a record with the older id": plan("org-a", "_config/older/portfolio-record.md")}


def t_split(ws, tool):
    write(ws.root / HANDOFF, "# Session state\n\n" + "".join(f"- t-{'-'.join(case)}: open.\n" for case in T_CASES))
    return {"the split": _heard(ws, tool, "build-handoff-index.py", "--split-to", "org-b")}


def t_spec(ws, **more) -> str:
    """The spec that adds org-d."""
    return str(write(ws.home / "spec.json", json.dumps({"spec_version": 1, "organizations": [{
        "organization_id": "org-d", "organization_name": "Organization D", "relationship": "client",
        "protection": [{"kind": "name", "value": "Organization D", "confidence": "high"}],
        "operator_person": {"person_id": "person-org-d", "full_name": "Operator (synthetic)",
                            "primary_role": "Program manager"}}], **more})))


def t_add(ws, tool):
    said = _heard(ws, tool, "add-organization.py", "--spec", t_spec(ws), roots=1).splitlines()
    return {"the add tool, an owner nobody can read": "\n".join(x for x in said if x.startswith("  ! ")),
            "the add tool": "\n".join(x for x in said if not x.startswith("  ! "))}


def t_checked(ws, tool):
    """org-c is closed and archived; then two files of every case change, one with an owner key of
    its own. The run is checked, and the archive undone."""
    for path in ws.root.rglob("t-*/PROJECT.md"):
        write(path.with_name("keyed.md"), "---\nowner_org_id: org-a\n---\nA note.\n")
    ws.apply(tool, "--close-organization", "org-c", *CLOSE[2:], store=False)
    _rc, _out, run_id = ws.apply(tool, "--archive-organization", "org-c", store=False)
    for name in ("PROJECT.md", "keyed.md"):
        for path in ws.root.rglob(f"t-*/{name}"):
            write(path, path.read_text(encoding="utf-8") + "Edited.\n")
    checked = ws.run(tool, "--verify", run_id)[1].splitlines()
    rc, undone = ws.roll_back(tool, run_id)
    return {"the check of a run": "\n".join(x for x in checked if "keyed.md" not in x),
            "the check of a run, a keyed file": "\n".join(x for x in checked if "keyed.md" in x),
            "the undo of an archive": undone if rc == 0 else f"Traceback: the undo ends with {rc}: {undone}"}


def t_stopped(ws, tool):
    """An apply reads every file before it writes one, and reads again what changed when it checks
    itself; so does --verify. In each case's project in turn, one file cannot be opened, so the
    run or the check stops there. A run that stops in its own check is undone each time. A move
    that such a file stops while its plan is made says so twice: as it is planned, and judged."""
    for path in list(ws.root.rglob("t-*/PROJECT.md")):
        write(path.with_name("shut.md"), "A note.\n")
    return ws.ask(tool, COMMAND_LINE + f"""
def SAYS(reader, path, want, *args):
    code, text = CLI(*args)
    path.chmod(0o644)
    sound = code == 1 and want + 'Permission denied: ' in text and (
        'reads every file first' not in text or reader.startswith('an apply'))
    out[reader] = out.get(reader, '') + (text if sound else f'Traceback: exit {{code}}: {{text}}')
    return text
def LATER(root):
    path.write_text('Edited.')
    path.chmod(0)
close = ('--close-organization', 'org-c', *{CLOSE[2:]!r})
close += ('--apply', '--plan', CLI(*close)[1].rsplit('plan digest: ', 1)[1].split()[0])
files = sorted(ROOT.rglob('t-*/shut.md'))  # tree-walk: allow — this case's own throwaway projects folder
facts = H._move_facts
for path in files:
    def SHUT(*args):
        raise PermissionError(13, 'Permission denied', str(path))
    H._move_facts = SHUT
    SAYS('a move, a file nobody can open', path, 'STOP: ', *{T_MOVE!r})
H._move_facts = facts
for path in files:
    path.chmod(0)
    text = SAYS('an apply, a file nobody can open', path, ' stopped: ', *close)
    assert 'no record was changed' in text, text
for path in files:
    if path.parent.name.startswith('t-gone-'):
        H._FAULT['before_verify'] = LATER
        run_id = SAYS('an interrupted apply', path, ' was interrupted: ', *close).split('run ', 1)[1].split()[0]
        H._FAULT['before_verify'] = None
        (ROOT / {LOCK!r}).unlink()
        code, text = APPLIED('--rollback', run_id)
        assert code == 0, text
run_id = CLI(*close)[1].split('run ', 1)[1].split(':')[0]
for path in files:
    LATER(ROOT)
    SAYS('a check, a file nobody can open', path, f'verify of run {{run_id}} stopped: ', '--verify', run_id)
    path.write_text('A note.\\n')
""")


def t_shut(ws, tool, folder=False):
    """Every tool, while each case's project holds a file nobody can open, or a folder nobody can list."""
    shut = [path.with_name("shut" if folder else "shut.md") for path in ws.root.rglob("t-*/PROJECT.md")]
    for path in shut:
        path.mkdir() if folder else write(path, "A note.\n")
        path.chmod(0)
    heard = said_by_the_tools(ws, tool)
    if not folder:
        del heard["backfill-relationship-edges.py", "stderr"]       # not judged here
    for path in shut:
        path.chmod(0o755)
    return {"every tool": "\n".join(heard.values())}


def t_lists(ws, tool, oid="org-b"):
    said = ws.ask(tool, T_LOAD + f"""
D = LOAD('dispose-organization.py')
listing = D.export().organization_listing({oid!r}, root=ROOT, workspace_root=WS, memory_root=STORE)
plan = D.plan(listing, D.Facts(listing))
theirs = getattr(listing, 'theirs', {{}})     # a tool without it names them all, and the table says so
assert plan.moves and not set(theirs) & {{row.path for row in (*listing.files, *listing.left_out, *plan.moves)}}
out['another one, exported'] = repr(D.export().list_rows(listing))
out['another one, disposed of'] = repr(D.list_lines(plan))
""")
    return {**said, "their previews": "".join(_heard(ws, tool, name, "--org", oid, "--memory-root", str(ws.store))
                                             for name in ("export-organization.py", "dispose-organization.py"))}


def t_labels(ws, tool):
    index = str(ws.home / "index.db")
    _heard(ws, tool, "build-doc-index.py", "--rebuild", "--db", index)
    return {"the document index": _heard(ws, tool, "build-doc-index.py", "--query", "orphan", "--db", index),
            **{name: _heard(ws, tool, name, "--output-format", "json") for name in NODE_TOOLS}}


def t_guards(ws, tool):
    _instance, baseline = kept_beside(ws)
    return {"the protection list": _heard(ws, tool, "../generate-protection-needles.py", "--workspace-root",
                                          str(ws.ws), "--apply", roots=0),
            "the sweep": _heard(ws, tool, "sweep-organization-crossings.py", "--baseline-dir", str(baseline)),
            "the handoff index": "".join(_heard(ws, tool, "build-handoff-index.py", *args) for args in (
                ("--check",), ("--served", "--org", "org-b"), ("--served", "--org", "org-a")))}


def by_table(a: Arm, tmp: Path, asks: dict) -> None:
    """Ask on the table's tree with org-a active, closed and archived. `asks` maps a name to (the
    function, its tree, {reader: how many cases it names while org-a is active}). A reader is held
    to those cases once org-a has ended: it names each one that by_the_rule() gives to another
    organization or to nobody, and counts org-a's, and it names no portfolio of org-a's. Returns
    what each said, {(name, state): {reader: text}}."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        runs = {(name, state): pool.submit(lambda ask, state, kw: ask(table_tree(tmp, state, **kw), HARNESS),
                                           ask, state, kw)
                for name, (ask, kw, _speaks_of) in asks.items() for state in T_STATES}
    for name, (_ask, kw, speaks_of) in asks.items():
        said = {state: runs[name, state].result() for state in T_STATES}
        spoken = {reader: set(T_NAMED.findall(text)) for reader, text in said["active"].items()}
        sizes = {reader: len(cases) for reader, cases in spoken.items()}
        a.check(sizes == speaks_of, f"{name}: while org-a is active, {sizes}, not {speaks_of}")
        for reader, state in ((reader, state) for reader in spoken for state in T_STATES[1:]):
            text, wrong = said[state][reader], {}
            named = set(T_NAMED.findall(text))
            a.check("Traceback" not in text, f"{name}: {reader}, org-a {state}: {text[-600:]}")
            a.check(not T_PORTS.search(text), f"{name}: {reader}, org-a {state}: names {T_PORTS.findall(text)[:3]}")
            for case in sorted(spoken[reader] | named):
                may, row = may_be_named(reader, case, kw.get("only"), kw.get("rollup"), case in spoken[reader], kw.get("bare"))
                if may != (case in named):
                    wrong.setdefault((may, row), []).append("t-" + "-".join(case))
            a.problems += [f"{name}: {reader}, org-a {state}: {'does not name' if may else 'names'} "
                           f"{', '.join(cases)} ({T_ROWS[row][0]})" for (may, row), cases in wrong.items()]
    return {key: run.result() for key, run in runs.items()}


@arm
def org_name_table(tmp: Path, a: Arm):
    """The composer, the per-run resolver, and the tools that label and guard."""
    def served(state):
        return table_tree(tmp, state, keys=(*T_KEY, *T_KEY_ODD)).ask(HARNESS, T_LOAD + """
R = LOAD('resolve-run-organization.py')
for path in ROOT.rglob('t-*/PROJECT.md'):  # tree-walk: allow — this case's own throwaway projects folder
    out[path.parent.name] = R.resolve_run(ROOT, project=path).exit_code
""")
    want, odd = {}, {"keys": tuple(T_KEY_ODD)}
    for case in (*T_CASES, *((field, key, place) for field in T_FIELD for key in T_KEY_ODD for place in T_PLACE)):
        # the table agrees with the tool that says whom a run serves
        owner, row = by_the_rule(case)
        want["t-" + "-".join(case)] = 31 if owner == "org-a" and row != "folder" else T_ROWS[row][1]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for state, said in zip(T_STATES[1:], pool.map(served, T_STATES[1:])):
            off = {case: (said.get(case), exits) for case, exits in want.items() if said.get(case) != exits}
            a.check(not off, f"the per-run resolver, org-a {state}, (exit, expected): {off}")
    by_table(a, tmp, {
        "a rollup's type is damaged": (t_drift, {"damaged": "type"}, {
            "the composer's stop": 96, "the per-run resolver's notice": 96, "the move's stop": 96}),
        "a rollup's join key is damaged": (t_halts, {"damaged": "key"}, {"the composer's stop": 96}),
        "sound rollups": (t_report, {}, {"the report line, org-b": 15, "the report line, port-b": 15,
                                         "the report line, port-x": 9, "the report line, org-a": 39}),
        "no active portfolio": (t_unscoped, {"only": "none", "fields": ("none", "gone")}, {
            "the unscoped report line": 6}),
        "no project record, a rollup's type is damaged": (t_drift, {"damaged": "type", "bare": "damaged"}, {
            "the composer's stop": 96, "the per-run resolver's notice": 96, "the move's stop": 96}),
        "no project record, a rollup's join key is damaged": (t_halts, {"damaged": "key", "bare": "damaged"}, {
            "the composer's stop": 96}),
        "no project record, sound rollups": (t_report, {"bare": "sound"}, {
            "the report line, org-b": 24, "the report line, port-b": 24, "the report line, port-x": 36, "the report line, org-a": 36}),
        "the labels": (t_labels, {}, {"the document index": 42, **{name: 42 for name in NODE_TOOLS}}),
        "a key that gives nobody, a rollup's type is damaged": (t_drift, {"damaged": "type", **odd}, {
            "the composer's stop": 72, "the per-run resolver's notice": 72, "the move's stop": 72}),
        "a key that gives nobody, rollups that name org-a's portfolio": (t_report, {"rollup": "porta", **odd}, {
            "the report line, org-b": 36, "the report line, port-b": 36, "the report line, port-x": 36,
            "the report line, org-a": 36}),
        "a key that gives nobody, the labels": (t_labels, odd, {
            "the document index": 18, **{name: 18 for name in NODE_TOOLS}}),
        "the guards": (t_guards, {}, {"the sweep": 0, "the protection list": 0, "the handoff index": 0})})


# {a row of T_ROLLUP: how many cases the line and the page of each of T_RUNS name while org-a is active}.
T_SCOPED = {"none": (30, 0, 30, 0, 12, 0, 51, 0), "portb": (18, 12, 18, 12, 0, 0, 42, 0), "past": (30, 0, 30, 0, 0, 0, 42, 0),
            "gone": (30, 0, 30, 0, 12, 0, 51, 0), "two": (30, 0, 30, 0, 12, 0, 51, 0),
            "porta": (21, 0, 21, 0, 0, 0, 39, 12), "apart": (30, 0, 30, 0, 12, 0, 51, 0)}


def the_unscoped_run(case: tuple, rollup: str) -> tuple:
    """(whose the unscoped run takes a case for, whether its line may list it) with org-b the one
    active organization: org-a's by the reading, whatever its rollup says; else it goes by the
    rollup's portfolio, by its project's when that names none, and by its own key last (§ 8.3)."""
    if by_the_rule(case)[0] == "org-a":
        return "org-a", False
    named = rollup if rollup != "none" else "none" if case[0] == "bad" else case[0]
    owner = ({"porta": "org-a", "old": "org-a", "portb": "org-b", "past": "org-b", "two": None}[named]
             if named in ("porta", "old", "portb", "past", "two") else {"none": None, "orgb": "org-b"}.get(case[1], "org-a"))
    return owner, owner is None or (owner == "org-b" and rollup != "none")


@arm
def org_name_table_rollups(tmp: Path, a: Arm):
    """A rollup that names another portfolio than its project does: every run of the composer, its
    line and the page it composes."""
    def unscoped(rollup, state):
        return t_runs(table_tree(tmp, state, only="none", rollup=rollup, alone=True), HARNESS, only="unscoped")
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        runs = {(rollup, state): pool.submit(unscoped, rollup, state) for rollup in T_ROLLUP if rollup != "apart"
                for state in T_STATES[1:]}
    for (rollup, state), run in runs.items():
        said, serves = run.result(), {case: the_unscoped_run(case, rollup) for case in T_CASES}
        for what, want in (("the page", {case for case, (owner, _listed) in serves.items() if owner == "org-b"}),
                           ("the report line", {case for case, (_owner, listed) in serves.items() if listed})):
            got = set(T_NAMED.findall(said[f"{what}, unscoped"]))
            for word, off in (("holds", got - want), ("does not hold", want - got)):
                a.check(not off, f"{what} of the unscoped run, a rollup's portfolio {rollup}, org-a {state}: {word} "
                                 f"{len(off)}: {', '.join(sorted('t-' + '-'.join(case) for case in off))}")
    readers = [f"{what}, {run}" for run in T_RUNS for what in ("the report line", "the page")]
    by_table(a, tmp, {
        **{f"every rollup names {rollup}": (t_runs, {"rollup": rollup}, dict(zip(readers, sizes)))
           for rollup, sizes in T_SCOPED.items()},
        "each rollup names a portfolio apart, and none is active": (
            lambda ws, tool: t_runs(ws, tool, only="unscoped"), {"only": "none", "rollup": "apart"},
            {"the report line, unscoped": 96, "the page, unscoped": 0})})


@arm
def org_name_table_previews(tmp: Path, a: Arm):
    """The harness's previews, its check and its undo, the split, the tool that adds an
    organization, and the lists of another organization; and the counts of a half-done move."""
    said = by_table(a, tmp, {
        "a move": (t_move, {}, {"the move, reference": 96, "the move, folder": 32, "the move, old-home": 32,
                                "the move, the rest": 0}),
        "a move, a folder in the way": (t_inside, {}, {"the move, a folder in the way": 1}),
        "a move, half done": (t_half_done, {"fields": ("gone",)}, {
            "the finish of a move": 12, "a half-done move, a file nobody can open": 12}),
        "a close": (t_close, {}, {"the close": 6}),
        "a close, org-a's portfolio alone is active": (t_close, {"only": "port-a"}, {"the close": 15}),
        "a close, nobody's portfolio alone is active": (t_close, {"only": "port-x"}, {"the close": 15}),
        "a key for nobody's portfolio": (t_key_plan, {}, {"the key plan": 9}),
        "a key for a second record": (t_second, {}, {
            **{f"the key plan of a second record, {oid}": 9 for oid in ("org-a", "org-b", "org-c")},
            "the key plan of a record with the older id": 9}),
        "the split": (t_split, {}, {"the split": 96}),
        "another organization": (t_add, {}, {"the add tool, an owner nobody can read": 12, "the add tool": 12}),
        "a run, checked and undone": (t_checked, {}, {
            "the check of a run": 96, "the check of a run, a keyed file": 96, "the undo of an archive": 0}),
        "a run that stops": (t_stopped, {"fields": ("porta", "portb", "gone")}, {
            "a move, a file nobody can open": 36, "an apply, a file nobody can open": 36, "an interrupted apply": 12,
            "a check, a file nobody can open": 36}),
        "a file nobody can open": (t_shut, {"fields": ("porta", "gone")}, {"every tool": 24}),
        "a folder nobody can list": (
            lambda ws, tool: t_shut(ws, tool, folder=True), {"fields": ("porta", "gone")}, {"every tool": 24}),
        "the lists": (t_lists, {}, {"another one, exported": 74, "another one, disposed of": 74, "their previews": 0}),
        "the lists, org-a's portfolio alone is active": (t_lists, {"only": "port-a", "fields": ("none",)}, {
            "another one, exported": 7, "another one, disposed of": 7, "their previews": 0})})
    for state in T_STATES[1:]:
        whose, text = f"organization org-a [{state}]", said["a move, half done", state]["the finish of a move"]
        for want in (f"effect (old-home): 15 file(s) of {whose} are still in a folder an organization owns\n",
                     f": 6 project(s) of {whose} count as part of port-b and carry their own {KEY}",
                     f": 5 project(s) of {whose} are inside a folder an organization owns, and files do not move with a key; ",
                     f": 7 project(s) of {whose} hold a folder an organization owns, and files do not move with a key; ",
                     f": 7 file(s) of {whose} carry an {KEY} that is not org-c's; put the move back first ",
                     f": 7 file(s) of {whose} can't be opened, so their owner keys can't be checked; make every file of "
                     f"its projects readable, or take them out: refused"):
            a.check(want in text, f"a move, half done, org-a {state}: does not say {want!r}")


@arm
def org_name_outside_a_project(tmp: Path, a: Arm):
    """A file outside any project, in org-a's folder, with a key that is not org-a's: once org-a has
    ended, another organization's lists count it, also when the key is its own, org-a's own lists
    name it, and the tool that adds an organization does not change that key."""
    keys = {"orgb": T_KEY["orgb"], **T_KEY_ODD}

    def tree(state, tool):
        for path in (*TOOLS_DIR.glob("*.py"), *TOOLS_DIR.parent.glob("*.py")):
            beside = tool.parent / os.path.relpath(path, TOOLS_DIR)
            if not beside.exists():                              # planted() copies the harness's own few
                shutil.copy2(path, beside)
        ws = table_tree(tmp, state, fields=("none",), keys=("none",))
        for key, line in keys.items():
            write(ws.root / f"org-a-home/loose-{key}.md", f"---\n{line}\n---\nA note.\n")
        return ws

    def lists(state, oid, named):
        def case(tool):
            said, off = t_lists(tree(state, tool), tool, oid), []
            for what in ("another one, exported", "another one, disposed of"):
                got = [key for key in keys if f"org-a-home/loose-{key}.md" in said[what]]
                counted = said[what].count("owner=org-a")
                off += [f"{what}: names {got}"] * (got != (list(keys) if named else []))
                off += [f"{what}: counts {counted} of org-a's"] * (counted != (0 if named else len(keys)))
            return off
        return case

    def adds(state, want):
        def case(tool):
            ws = tree(state, tool)
            before, spec = tree_hash(ws.home), t_spec(ws, keys={"org-a-home/loose-orgb.md": "org-d"})
            how = ("--apply", "--plan", "0" * 64) if want == 2 else ()
            rc, out, err = ws.other(str(tool.parent / "add-organization.py"), "--spec", spec, *how, roots=1)
            after = {rel: digest for rel, digest in tree_hash(ws.home).items() if rel != "spec.json"}
            said = f"is a file of org-a [{state}], and adding an organization changes no file of one that has ended" in out + err
            return ([f"exit {rc}, not {want}"] * (rc != want) + ["the tree changed"] * (after != before)
                    + [f"says {(out + err)[-300:]}"] * (said != (want == 2)))
        return case

    whole = 'held = holders(path) if disp == "unkeyed" else []'
    rollups = whole.replace('"unkeyed"', '"unkeyed" and (_project or path.name.endswith("_Rollup.md"))')
    probed(a, tmp, {
        **{f"org-b's lists, org-a {state}": lists(state, "org-b", state == "active") for state in T_STATES},
        **{f"org-a's own lists, org-a {state}": lists(state, "org-a", True) for state in T_STATES[1:]},
        "a key for one, org-a active": adds("active", 1),
        "a key for one, org-a closed": adds("closed", 2)}, {
        f"the folder decides for rollups alone, {case}": (case, whole, rollups, "compose-portfolio.py")
        for case in ("org-b's lists, org-a closed", "a key for one, org-a closed")})


@arm
def org_transition_locked_field_refused(tmp: Path, a: Arm):
    rename = "CHANGE('set', 'organization_name', 'Sample Renamed')"
    archive = "CHANGE('set', 'lifecycle_state', 'archived')"

    def stops(state, plan, *want):
        def case(tool):
            got = Ending(tmp, state=state).admits(tool, f"PLAN({plan})")
            return [] if got == [f"{RECORD_B}: {w}: refused" for w in want] else [f"stops {got}"]
        return case

    def applied(tool):
        ws = Ending(tmp)
        res = ws.planned(tool, f"PLAN({rename})", "out = {'exit': H.apply(plan, plan_digest=H.digest(plan))['exit']}\n")
        return [] if res["exit"] == 0 and ws.field("organization_name") == "Sample Renamed" else [str(res)]

    locked = "organization_name is locked once an organization is archived (§ 6.20)"
    probed(a, tmp, {
        "set by the archive": stops("closed", f"{archive}, {rename}", locked),
        "set once archived": stops("archived", rename, locked),
        "set while closed": stops("closed", rename),
        "set while active": applied}, {
        "an archive locks nothing": ("set by the archive", '    "archived": ("protection", "lifecycle_state"),\n', '    "archived": ORG_FIELDS_HARNESS,\n'),
        "the state before the plan decides": ("set by the archive", "field not in ORG_FIELDS_BY_STATE[after])", "field not in ORG_FIELDS_BY_STATE[before])")})


@arm
def org_field_producer_pairs(tmp: Path, a: Arm):
    values = {"organization_name": "Sample Renamed", "relationship": "self", "end_date": ENDED,
              "owned_paths": ("- projects/org-b-home",), "protection": ENTRY_B, "policy": "kept",
              "lifecycle_state": "closed"}

    def pairs(tool):
        ws = Ending(tmp)
        ws.edit("org-b", "relationship:", f"end_date: {ENDED}\nrelationship:")
        bad = []
        for producer, allowed in (("migration-harness.py", set(values)), ("add-organization.py", {"protection"}),
                                  ("other-tool.py", set())):
            got = ws.planned(tool, "PLAN()", f"""
for field, value in {values!r}.items():
    out[field] = H.admit(PLAN(CHANGE('set', field, value), producer={producer!r})).stops
""")
            for field, stops in got.items():
                want = [] if field in allowed else [f"{RECORD_B}: {producer} may not write {field} (§ 6.20): refused"]
                if stops != want:
                    bad.append(f"{producer}, {field}: {stops}")
        return bad

    probed(a, tmp, {"every pair": pairs}, {
        "no pair is judged": ("every pair", "            if c.field not in ORG_FIELD_PRODUCERS.get(plan.producer, ()):\n", "            if False:\n"),
        "the add tool writes every field": ("every pair", 'CREATE_PRODUCER: ("protection",)}', "CREATE_PRODUCER: ORG_FIELDS_HARNESS}")})


@arm
def org_close_end_date(tmp: Path, a: Arm):
    def build(target, end=None):
        return f"H.build_lifecycle_plan(ROOT, 'org-b', {target!r}, workspace_root=WS, end_date={end!r})"

    def stops(want, plan, **kw):
        def case(tool):
            got = Ending(tmp, **kw).admits(tool, plan)
            return [] if got == ([f"{RECORD_B}: {want}: refused"] if want else []) else [f"stops {got}"]
        return case

    def before_the_start(tool):
        ws = Ending(tmp)
        ws.edit("org-b", "relationship:", "start_date: 2026-02-01\nrelationship:")
        want = f"end_date {ENDED} is not a date on or after start_date (V-ORG-06): refused"
        return ws.refuses(tool, want, *CLOSE) + ws.acts(tool, *CLOSE[:3], "2026-02-01")

    def corrected(tool):
        ws = Ending(tmp, state="closed", shared=True)       # a date alone never meets the handoff stop
        rc, out = ws.run(tool, *CLOSE, store=False)
        bad = [] if rc == 0 and "nothing to change" in out else [f"the same close again: exit {rc}, {out}"]
        bad += ws.acts(tool, *CLOSE[:3], "2026-01-30")
        now = (ws.field("lifecycle_state"), ws.field("end_date"))
        return bad + ([] if now == ("closed", "2026-01-30") else [f"the corrected record reads {now}"])

    def repaired(tool):
        ws = Ending(tmp, state="closed", end=None)
        want = "an archived organization needs an end_date and can't take one later; run --close-organization " \
               "with --end-date first: refused"
        return ws.refuses(tool, want, *ARCHIVE) + ws.acts(tool, *CLOSE) + ws.acts(tool, *ARCHIVE)

    missing = "a closed organization needs an end_date"
    cleared = "PLAN(CHANGE('clear', 'end_date', None))"
    probed(a, tmp, {
        "a close with none": stops(missing, build("closed")),
        "cleared while closed": stops(missing, cleared, state="closed"),
        "no date": stops("end_date 2026-02-30 is not a date on or after start_date (V-ORG-06)", build("closed", "2026-02-30")),
        "before the start": before_the_start, "corrected by a second close": corrected,
        "a date to come": stops(None, build("closed", "9999-12-31")),
        "a plain write with none": stops(None, "PLAN(CHANGE('set', 'protection', ENTRY))", state="closed", end=None),
        "an archive with none": repaired}, {
        "a close needs none": ("a close with none", '    if after == "closed" and (before != "closed" or change is not None):\n', "    if False:\n"),
        "a clear needs none": ("cleared while closed", '(before != "closed" or change is not None):', 'before != "closed":'),
        "any text is a date": ("no date", "        if ends is None or (starts is not None and ends < starts):\n", "        if starts is not None and ends < starts:\n"),
        "the start is not read": ("before the start", "        if ends is None or (starts is not None and ends < starts):\n", "        if ends is None:\n"),
        "a second close plans nothing": ("corrected by a second close", ' and end_date != scalars.get("end_date"):\n', " and state != target_state:\n"),
        "a record with none is locked out": ("a plain write with none", '(before != "closed" or change is not None):', "True:"),
        "an archive needs none": ("an archive with none", '    if after == "archived" and before != "archived":\n', "    if False:\n")})


@arm
def org_lifecycle_effects_in_preview(tmp: Path, a: Arm):
    handoff = "effect (handoff): "
    stale = handoff + "the index's row for this organization goes stale; run build-handoff-index.py --apply"
    no_home = handoff + ("this organization has no home, so it has no handoff of its own; give it one before its "
                         "first session")
    still_shared = handoff + ("SESSION_STATE.md is still the one shared handoff; give every active organization a "
                              "home and run build-handoff-index.py --split-to")
    unread = handoff + "could not be judged; run build-handoff-index.py --check"
    portfolio = ("effect (portfolio): _config/port-b/portfolio-record.md stays active and keeps its owner key; it "
                 "composes nothing while the organization is not active")
    its_portfolio = ("effect (portfolio): 1 Portfolio record(s) of organization org-b [closed] stay active and keep "
                     "their owner key; they compose nothing while the organization is not active")
    its_project = ("effect (project): 1 project(s) of organization org-b [closed] name no portfolio, so each counts as "
                   "part of the one active portfolio")
    unkeyed = "effect (project): proj-c/PROJECT.md belongs to no organization, so it is not closed with this one; key it first"
    counted = ("effect (project): proj-c/PROJECT.md names no portfolio, so it counts as part of the one active "
               "portfolio (_config/port-b/portfolio-record.md)")
    runs = ("effect (runs): no organization is active, so resolve-run-organization.py serves none: exit 32 when a "
            "run names none, exit 31 when it names a closed or an archived one")
    alone = ("effect (one-organization): the state is recorded; no reader changes and no write is refused until a "
             "second organization is added. Deal with SESSION_STATE.md before that add (docs/organizations.md)")
    later = "effect (end-date): 9999-12-31 is after today; the organization is closed when this is applied, not on that date"

    def shown(want, *action, plant=None, **kw):
        def case(tool):
            ws = Ending(tmp, **kw)
            if plant:
                plant(ws)
            rc, out = ws.run(tool, *action, store=False)
            got = [line for line in out.splitlines() if line.startswith("effect ")]
            return [] if rc == 0 and got == want else [f"exit {rc}, effects {got}, want {want}"]
        return case

    def loose_project(ws):
        write(ws.root / "proj-c/PROJECT.md", "---\nid: proj-c\nentity_type: Project\nproject_id: proj-c\n---\n# C\n")

    def one_portfolio(ws):
        loose_project(ws)
        port = ws.root / "_config/port-a/portfolio-record.md"
        port.write_text(port.read_text().replace("lifecycle_state: active", "lifecycle_state: archived"))

    def the_other_ended(ws):
        one_portfolio(ws)
        ws.by_hand("org-a", "closed")

    def keyed_project(ws):
        one_portfolio(ws)
        path = ws.root / "proj-c/PROJECT.md"
        path.write_text(path.read_text().replace("---\n# C", "owner_org_id: org-a\n---\n# C"))

    def bound(tool):
        ws = Ending(tmp, shared=True)
        ws.split()
        _rc, out = ws.run(tool, *CLOSE, store=False)
        (ws.root / HANDOFF).unlink()                    # the effect line about the index goes
        before = ws.hashes()
        rc, out = ws.run(tool, *CLOSE, "--apply", "--plan", digest_of(out), store=False)
        return [] if rc == 3 and ws.hashes() == before else [f"an apply on another effect: exit {rc}, {out}"]

    def redacted(tool):
        ws = Ending(tmp)
        out = ws.ask(tool, f"plan = H.admit(H.build_lifecycle_plan(ROOT, 'org-b', 'closed', workspace_root=WS, "
                           f"end_date={ENDED!r}))\nout = {{'text': H.preview(plan, redact=True)}}\n")["text"]
        return [] if "effect (portfolio): 1 (text withheld)" in out and "port-b" not in out else [out]

    probed(a, tmp, {
        "a close": shown([portfolio], *CLOSE),
        "after the split": shown([stale, portfolio], *CLOSE, shared=True, plant=Ending.split),
        "one organization": shown([alone, later], *CLOSE[:3], "9999-12-31", organizations=("org-b",), shared=True),
        "a date to come": shown([later, portfolio], *CLOSE[:3], "9999-12-31"),
        "a corrected date": shown([], *CLOSE[:3], "2026-01-30", state="closed"),
        "a loose project": shown([portfolio, unkeyed], *CLOSE, plant=loose_project),
        "one active portfolio": shown([portfolio, unkeyed, counted], *CLOSE, plant=one_portfolio),
        "a keyed project in one": shown([portfolio, counted], *CLOSE, plant=keyed_project),
        "no active one left": shown([portfolio, runs], *CLOSE, plant=lambda ws: ws.by_hand("org-a", "closed")),
        "an archive": shown([its_portfolio], *ARCHIVE, state="closed"),
        "an archive with the one active portfolio": shown([its_portfolio, its_project, runs], *ARCHIVE, state="closed",
                                                          plant=the_other_ended),
        "a reopen": shown([], *REOPEN, state="closed"),
        "a reopen with no home": shown([no_home, still_shared], *REOPEN, state="closed", shared=True, homes={"org-b": None}),
        "a reopen after the split": shown([stale], *REOPEN, state="closed", shared=True, plant=Ending.split),
        "a reopen that can't be judged": shown([unread], *REOPEN, state="closed", plant=lambda ws: (ws.root / HANDOFF).mkdir()),
        "bound by the digest": bound, "redacted": redacted}, {
        "the index is not read": ("after the split", '    if shape == "index":\n', "    if False:\n"),
        "one organization is not told": ("one organization", '        out.append(("one-organization", ', '        [].append(("one-organization", '),
        "a date to come is not told": ("a date to come", "    if ends is not None and ends > datetime.date.today():\n", "    if False:\n"),
        "the portfolios are not read": ("a close", 'heads) == ("ok", organization_id):\n', "heads) is None:\n"),
        "a loose project is not told": ("a loose project", '        if owner == "unkeyed":\n', "        if False:\n"),
        "the one active portfolio is not told": ("a keyed project in one", " and len({pid for _rel, pid in active}) == 1:\n", " and False:\n"),
        "every portfolio count is one": ("a loose project", " and len({pid for _rel, pid in active}) == 1:\n", ":\n"),
        "no active one is not told": ("no active one left", '    if "active" not in {target if', '    if None in {target if'),
        "a missing home is not told": ("a reopen with no home", "        if has_home is False:\n", "        if False:\n"),
        "a shared handoff is not told": ("a reopen with no home", '        if shape == "handoff":\n', "        if False:\n"),
        "an unread handoff is not told": ("a reopen that can't be judged", "        if shape is None or has_home is None:\n", "        if False:\n"),
        "a corrected date is a close": ("a corrected date", ' or "lifecycle_state" not in planned:\n', ":\n"),
        "the digest leaves them out": ("bound by the digest", "    if plan.effects:\n", "    if False:\n"),
        "a redacted preview prints them": ("redacted", "    if not say.redact:\n        return [f\"effect", "    if True:\n        return [f\"effect")})


@arm
def org_lifecycle_usage(tmp: Path, a: Arm):
    def refuses(want, *args):
        def case(tool):
            ws = Ending(tmp)
            tree = tree_hash(ws.home)
            given = [str({"WS": ws.ws, "STORE": ws.store, "BESIDE": ws.store.parent}.get(x, x)) for x in args]
            proc = subprocess.run([sys.executable, str(tool), "--root", str(ws.root), *given], env=ws.env(),
                                  capture_output=True, text=True, cwd=str(ws.home), timeout=300)
            ok = proc.returncode == 2 and proc.stdout == "" and want in proc.stderr and tree_hash(ws.home) == tree
            return [] if ok else [f"exit {proc.returncode}, {proc.stdout}{proc.stderr}"]
        return case

    def unknown(tool):
        ws = Ending(tmp)
        return ws.refuses(tool, "no Organization record that can be read carries 'org-z': refused", REOPEN[0], "org-z")

    space = ("--workspace-root", "WS")
    needs = "--close-organization, --archive-organization and --reopen-organization need --workspace-root, which has no default"
    alone = "--memory-root and --config-root do not go with a lifecycle verb"
    probed(a, tmp, {
        "a close with no date": refuses("--close-organization needs --end-date YYYY-MM-DD", *CLOSE[:2], *space),
        "no date": refuses("--end-date takes a calendar date, YYYY-MM-DD", *CLOSE[:3], "2026-02-30", *space),
        "a date with an archive": refuses("--end-date goes only with --close-organization", *ARCHIVE, *CLOSE[2:], *space),
        "a date alone": refuses("--end-date goes only with --close-organization", *CLOSE[2:]),
        "a close with no workspace": refuses(needs, *CLOSE), "an archive with none": refuses(needs, *ARCHIVE),
        "a reopen with none": refuses(needs, *REOPEN),
        "another folder": refuses("--workspace-root is not a folder that holds --root", *REOPEN, "--workspace-root", "BESIDE"),
        "with a memory store": refuses(alone, *REOPEN, *space, "--memory-root", "STORE"),
        "with a config root": refuses(alone, *REOPEN, *space, "--config-root", "STORE"),
        "two verbs": refuses("not allowed with argument", *REOPEN, *ARCHIVE, *space),
        "a workspace alone": refuses("--memory-root and --workspace-root are required together", *space),
        "no act": refuses("--close-organization, --archive-organization or --reopen-organization with --workspace-root"),
        "an unknown organization": unknown}, {
        "a close takes no date": ("a close with no date", "    if args.close_organization is not None and args.end_date is None:\n", "    if False:\n"),
        "any text is a date": ("no date", "    if args.end_date is not None and _calendar_date(args.end_date) is None:\n", "    if False:\n"),
        "a stray date is ignored": ("a date with an archive", "    if args.end_date is not None and args.close_organization is None:\n", "    if False:\n"),
        "the workspace is guessed": ("an archive with none", "    if not args.workspace_root:\n        return (",
                                     "    args.workspace_root = args.workspace_root or args.root\n    if False:\n        return ("),
        "a memory store is ignored": ("with a memory store", "    if args.memory_root is not None or args.config_root is not None:\n", "    if False:\n"),
        "a workspace is no note run": ("a workspace alone", "(args.workspace_root and not lifecycle)", "False")})


@arm
def org_lifecycle_rollback(tmp: Path, a: Arm):
    def undone(state, *action):
        def case(tool):
            ws = Ending(tmp, state=state)
            before = ws.hashes()
            rc, out, run_id = ws.act(tool, *action)
            if rc != 0 or ws.hashes() == before:
                return [f"{action[0]}: exit {rc}, {out}"]
            rc, out = ws.roll_back(tool, run_id)
            return [] if rc == 0 and ws.hashes() == before else [f"rolled back: exit {rc}, {out}"]
        return case

    probed(a, tmp, {"a close": undone("active", *CLOSE), "an archive": undone("closed", *ARCHIVE),
                    "a reopen": undone("closed", *REOPEN)}, {
        "a byte is left over": ("a close", "        shutil.copy2(copy, tmp)\n        os.replace(tmp, path)\n",
                                "        path.write_bytes(copy.read_bytes() + b'\\n')\n")})


@arm
def org_lifecycle_superseded_refused(tmp: Path, a: Arm):
    want = f"_config/org-b-old.md: this record is superseded; the organization's current record is {RECORD_B}: refused"

    def chain(state):
        ws = Ending(tmp)
        text = (ws.root / RECORD_B).read_text()
        ws.edit("org-b", "relationship:", "supersedes: org-b-old\nrelationship:")
        write(ws.root / "_config/org-b-old.md", text.replace("org-b\n", "org-b-old\n").replace(
            "lifecycle_state: active", f"lifecycle_state: {state}\nend_date: {ENDED}").replace("projects/org-b-home", "projects/org-b-old-home"))
        return ws

    def refused(state, action):
        return lambda tool: chain(state).refuses(tool, want, action[0], "org-b-old", *action[2:])

    def by_a_plan(tool):
        got = chain("closed").admits(tool, "PLAN(H.dataclasses.replace(CHANGE('set', 'lifecycle_state', 'active'), "
                                           "path='_config/org-b-old.md'))")
        return [] if got == [want] else [f"stops {got}"]

    probed(a, tmp, {
        "closed": refused("active", CLOSE), "archived": refused("closed", ARCHIVE), "reopened": refused("closed", REOPEN),
        "by a plan": by_a_plan, "the current record": lambda tool: chain("closed").acts(tool, *CLOSE)}, {
        "a plan is not judged": ("by a plan", "            refusal = _superseded_refusal(organization_id, orgs, heads)\n", "            refusal = None\n")})


@arm
def org_close_needs_the_split(tmp: Path, a: Arm):
    unread = "SESSION_STATE.md can't be judged, so sessions may still share it; run build-handoff-index.py --check: refused"

    def refused(want, *action, plant=None, **kw):
        def case(tool):
            ws = Ending(tmp, **kw)
            if plant:
                plant(ws)
            return ws.refuses(tool, want, *action)
        return case

    def folder(ws):
        (ws.root / HANDOFF).mkdir()

    def added(want, plant=None, **kw):
        """A plan that creates org-c."""
        def case(tool):
            ws = Ending(tmp, **kw)
            if plant:
                plant(ws)
            got = ws.admits(tool, "PLAN(producer=H.CREATE_PRODUCER, creates=(NEW('org-c'),))")
            ok = not got if want is None else len(got) == 1 and got[0].startswith("create _config/org-c.md: ") and want in got[0]
            return [] if ok else [f"stops {got}"]
        return case

    def old_name(ws):
        """org-a's record supersedes a closed one: one organization, and it is active."""
        text = (ws.root / "_config/org-a.md").read_text()
        ws.edit("org-a", "relationship:", "supersedes: org-a-old\nrelationship:")
        write(ws.root / "_config/org-a-old.md", text.replace("org-a\n", "org-a-old\n").replace(
            "lifecycle_state: active", f"lifecycle_state: closed\nend_date: {ENDED}").replace("projects/org-a-home", "projects/org-a-old-home"))

    def lands_after_the_preview(tool):
        ws = Ending(tmp)
        _rc, out = ws.run(tool, *CLOSE, store=False)
        write(ws.root / HANDOFF, "# Session state\n")
        before = ws.hashes()
        rc, out = ws.run(tool, *CLOSE, "--apply", "--plan", digest_of(out), store=False)
        return [] if rc == 1 and SPLIT_FIRST in out and ws.hashes() == before else [f"exit {rc}, {out}"]

    def last_one(ws):
        ws.by_hand("org-a", "closed")

    ended = {"state": "closed", "shared": True}
    probed(a, tmp, {
        "only the closing one has no home": refused(SPLIT_FIRST, *CLOSE, shared=True, homes={"org-b": None}),
        "the last active one": refused(SPLIT_FIRST, *CLOSE, shared=True, plant=last_one),
        "a closed one archived": refused(SPLIT_FIRST, *ARCHIVE, **ended),
        "a third one added": added(NO_ADD, **ended),
        "one added beside the only one, closed": added(NO_ADD, organizations=("org-b",), **ended),
        "it can't be read": refused(unread, *CLOSE, plant=folder),
        "it can't be read, at an add": added(unread, state="closed", plant=folder),
        "it lands after the preview": lands_after_the_preview,
        "after the split": lambda tool: (lambda ws: ws.split() or ws.acts(tool, *CLOSE))(Ending(tmp, shared=True)),
        "only the date": lambda tool: Ending(tmp, **ended).acts(tool, *CLOSE[:3], "2026-01-30"),
        "one organization": lambda tool: Ending(tmp, shared=True, organizations=("org-b",)).acts(tool, *CLOSE),
        "an add with every one active": added(None, shared=True),
        "an add beside an old name": added(None, shared=True, plant=old_name),
        "an add with the file moved out": added(None, state="closed", organizations=("org-b",))}, {
        "a close is not stopped": ("the last active one", "    return ([f\"{where}: {HANDOFF_FILE} is still the one handoff", "    return ([] and [f\"{where}: {HANDOFF_FILE} is still the one handoff"),
        "the change of state is not asked": ("only the date", "if oid in unread and oid in orgs and state != before]", "if oid in unread and oid in orgs]"),
        "an add is not stopped": ("one added beside the only one, closed", " if unread - {oid}]\n", " if False]\n"),
        "every add is stopped": ("an add with every one active", " if unread - {oid}]\n", "]\n"),
        "an old name counts": ("an add beside an old name", "    after = {oid: created[oid][1] if oid in created else orgs[oid][1] for oid in current}\n", "    after = {oid: created[oid][1] if oid in created else orgs[oid][1] for oid in heads}\n"),
        "one organization is stopped": ("one organization", "    current = set(heads.values())\n    if len(current) < 2:\n        return []\n", "    current = set(heads.values())\n"),
        "an unread file is no handoff": ("it can't be read", '    if shape in ("absent", "index"):\n', '    if shape in ("absent", "index", None):\n'),
        "the index is a handoff": ("after the split", '    if shape in ("absent", "index"):\n', '    if shape in ("absent",):\n')})


GUIDE = TOOLS_DIR.parents[2] / "docs" / "organizations.md"
JOBS, ENDINGS = "Change jobs", "Close, archive or reopen an organization"
# What each runbook must say of its five topics; the walks below hold the text to it.
TOPICS = (("the handoff index", JOBS, "The handoff index is out of date after every close"),
          ("the handoff index", ENDINGS, "Then refresh the handoff index"),
          ("the portfolios", JOBS, "its Portfolio records"),
          ("the portfolios", ENDINGS, "names each active portfolio that stays keyed to it"),
          ("scheduled tasks", JOBS, "List the scheduled tasks that name one of the old organization's projects, and turn them off"),
          ("scheduled tasks", ENDINGS, "list the scheduled tasks that name one of its projects and turn them off"),
          ("scheduled tasks", ENDINGS, "Turn the scheduled tasks you turned off for the close on again"),
          ("the effect lines", ENDINGS, "key the project before you apply, and preview again. Then run the same command with `--apply"),
          ("one organization", JOBS, "*If the old job is your only organization,*"),
          ("one organization", ENDINGS, "With one organization the state is recorded and nothing else changes"))


def guide_section(text: str, title: str) -> str:
    found = re.search(rf"^### {re.escape(title)}$\n(.*?)(?=^##+ |\Z)", text, re.M | re.S)
    return found.group(1) if found else ""


def guide_commands(section: str) -> list:
    """The commands of its bash blocks, in the order printed."""
    return [line.strip() for block in re.findall(r"^ *```bash$\n(.*?)^ *```$", section, re.M | re.S)
            for line in block.splitlines() if line.strip()]


class Walk(Ending):
    """A reader of one runbook, who runs its commands from the repository as they are printed,
    with only the three folders filled in. org-a is the organization that ends."""

    def __init__(self, tmp: Path, section: str, **kw):
        super().__init__(tmp, **{"shared": True, **kw})
        self.left, self.problems = guide_commands(section), []

    def runs(self, line: str, *more, want: int = 0, says=()) -> str:
        for blank, path in (("<projects folder>", self.root), ("<workspace folder>", self.ws),
                            ("<index file>", self.home / "index.db")):
            line = line.replace(blank, shlex.quote(str(path)))
        python, *argv = shlex.split(line) or [""]
        if python != "python3":
            self.problems.append(f"no command where one is due: {line!r}")
            return ""
        proc = subprocess.run([sys.executable, *argv, *more], capture_output=True, text=True,
                              env=self.env(), cwd=str(GUIDE.parents[1]), timeout=300)
        out = proc.stdout + proc.stderr
        shown = " ".join([Path(argv[0]).name, *argv[1:], *more])
        if proc.returncode != want:
            self.problems.append(f"{shown}: exit {proc.returncode}, want {want}: {out}")
        self.problems += [f"{shown}: does not say {words!r}: {out}" for words in says if words not in out]
        return out

    def next(self, holds: str) -> str:
        """The next printed command, which must be the one that holds `holds`."""
        line = self.left.pop(0) if self.left else ""
        if holds not in line:
            self.problems.append(f"the next command is {line!r}, not the one with {holds!r}")
        return line

    def applies(self, line: str, says=()) -> str:
        """Preview, then the same command on the digest it printed."""
        digest = re.search(r"^plan digest: ([0-9a-f]{64})$", self.runs(line, says=says), flags=re.M)
        return self.runs(line, "--apply", "--plan", digest.group(1) if digest else "none")

    def is_now(self, state: str, end) -> None:
        got = (self.field("lifecycle_state", "org-a"), self.field("end_date", "org-a"))
        if got != (state, end):
            self.problems.append(f"org-a's state and end date are {got}, want {(state, end)}")


@arm
def org_lifecycle_runbook_walk(tmp: Path, a: Arm):
    def topics(text):
        steps = re.split(r"^(?=\d+\. )", guide_section(text, JOBS), flags=re.M)[1:]
        at = {words: [n for n, step in enumerate(steps) if words in step] for words in ("Key everything", "--close-organization")}
        keyed, closed = at.values()
        bad = [] if keyed and closed and keyed[0] < closed[0] else ["keying does not come before the close"]
        return bad + [f"{title!r} does not cover {topic}" for topic, title, words in TOPICS
                      if words not in guide_section(text, title)]

    def split_line(text):
        return next((c for c in guide_commands(guide_section(text, ENDINGS)) if "--split-to org-a" in c), "")

    def change_jobs(text):
        ws = Walk(tmp, guide_section(text, JOBS), homes={"org-a": None})
        check = ws.next("--check")
        ws.runs(check, says=("org-a",))
        ws.edit("org-a", "relationship:", "owned_paths:\n- projects/org-a-home\nrelationship:")
        ws.runs(check, want=5)
        ws.runs(split_line(text))
        ws.runs(split_line(text), "--apply")
        ws.runs(check)
        ws.runs(ws.next("--rebuild"))
        ws.applies(ws.next("--close-organization org-a"), says=("effect (handoff): ", "effect (portfolio): _config/port-a/portfolio-record.md stays active"))
        ws.is_now("closed", ENDED)
        ws.runs(check, want=1)
        refresh = ws.next("--apply")
        ws.runs(refresh)
        ws.runs(check)
        ws.runs(ws.next("--org org-a"), want=31)
        ws.runs(ws.next("--org org-b"))
        ws.applies(ws.next("--archive-organization org-a"))
        ws.is_now("archived", ENDED)
        ws.runs(refresh)
        return ws.problems + [f"a command nobody ran: {line}" for line in ws.left]

    def endings(text):
        ws = Walk(tmp, guide_section(text, ENDINGS))
        close, archive, reopen, split = (ws.next(holds) for holds in (
            "--close-organization org-a", "--archive-organization org-a", "--reopen-organization org-a", "--split-to org-a"))
        ws.runs(close, want=1, says=(SPLIT_FIRST,))
        ws.runs(split)
        ws.runs(split, "--apply")
        ws.runs(archive, want=1)            # an active organization is closed first
        ws.applies(close)
        ws.applies(reopen)
        ws.is_now("active", None)
        ws.applies(close)
        ws.applies(archive)
        ws.runs(reopen, want=1)             # an archived one stays archived
        ws.is_now("archived", ENDED)
        return ws.problems + [f"a command nobody ran: {line}" for line in ws.left]

    def has_a_handoff(text):
        """Step 4 of the way forward: the file is merged by hand and moved out."""
        ws, split = Walk(tmp, guide_section(text, ENDINGS)), split_line(text)
        write(ws.root / "org-a-home/_config/HANDOFF.md", "# Session state\n")
        ws.runs(split, want=2)
        (ws.root / HANDOFF).rename(ws.home / "moved-out.md")
        ws.runs(split.replace("--split-to org-a", "--apply"))
        ws.applies(ws.next("--close-organization org-a"))
        ws.is_now("closed", ENDED)
        return ws.problems

    def one_organization(text):
        ws = Walk(tmp, guide_section(text, ENDINGS), organizations=("org-a",))
        ws.applies(ws.next("--close-organization org-a"), says=("effect (one-organization): ",))
        ws.is_now("closed", ENDED)
        return ws.problems

    walks = {fn.__name__: fn for fn in (topics, change_jobs, endings, has_a_handoff, one_organization)}
    guide = GUIDE.read_text(encoding="utf-8")
    drifts = {
        "the keying step is gone": ("topics", "2. Key everything", "2. Look at everything"),
        "the way of one organization is gone": ("topics", "*If the old job is your only organization,*", "*Then,*"),
        "scheduled tasks stay on": ("topics", "projects, and turn them off. One left on", "projects. One left on"),
        "scheduled tasks stay on, the short way": ("topics", "its projects and turn them off; one left on", "its projects; one left on"),
        "scheduled tasks stay off": ("topics", " Turn the scheduled tasks you turned off for the close on again.", ""),
        "an effect line is dealt with after the apply": ("topics", "key the project before you apply, and preview again. Then", "key the project. Then"),
        "a flag no tool takes": ("change_jobs", "--end-date 2026-01-31\n   ```", "--ended 2026-01-31\n   ```"),
        "the index is not refreshed": ("change_jobs", "<workspace folder> --apply\n   ```\n8.", "<workspace folder> --check\n   ```\n8."),
        "a close with no end date": ("endings", "--close-organization org-a --end-date 2026-01-31\npython3", "--close-organization org-a\npython3"),
        "a tool that is not there": ("endings", "migration-harness.py --root <projects folder> --workspace-root <workspace folder> --reopen",
                                     "lifecycle.py --root <projects folder> --workspace-root <workspace folder> --reopen")}
    for title in (JOBS, ENDINGS):
        a.check(guide_section(guide, title), f"the guide has no section {title!r}")
    for name, (walk, old, new) in drifts.items():
        a.check(guide.count(old) == 1, f"{name}: {guide.count(old)} matches for {old!r}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        real = {name: pool.submit(walk, guide) for name, walk in walks.items()}
        drifted = {name: pool.submit(walks[walk], guide.replace(old, new)) for name, (walk, old, new) in drifts.items()}
    for name, walked in real.items():
        a.problems.extend(f"{name}: {p}" for p in walked.result())
    for name, walked in drifted.items():
        a.check(walked.result(), f"the walk passes a guide where this drifted: {name}")


# --------------------------------------------------------------------------- #
# One record moved from one organization to another, in two acts.
# --------------------------------------------------------------------------- #

PROJ, ROLLUP = "proj-a/PROJECT.md", "proj-a/04-PMO-Operations/proj-a_Rollup.md"
PORT_A, PORT_B = "_config/port-a/portfolio-record.md", "_config/port-b/portfolio-record.md"
TO_B = ("--move-record", "org-b", PROJ, "--portfolio", "port-b")
FINISH, PUT_BACK = TO_B[:3], ("--move-record", "org-a", PROJ)
HALF, NOWHERE = "the move is half done: ", "Now it belongs to no organization."
STOPPED = "raise OSError('planted')"          # what runs between the acts to leave a move half done


def half_done(now: str = NOWHERE, record: str = PROJ) -> str:
    """The lines a half-done move prints while both ways on are open."""
    return (f"{HALF}{record} has left org-a and is not yet in org-b. {now}\n"
            f"  finish it:    --move-record org-b {record}\n"
            f"  put it back:  --move-record org-a {record}\n")


# The command line, run inside the process ask() starts: CLI(*args) is (exit, output), and
# APPLIED(*args, first=...) previews, runs `first`, and applies on the digest printed.
COMMAND_LINE = """
import contextlib, io
def CLI(*args):
    place = () if args[0] in ('--set-key', '--verify', '--rollback') else ('--workspace-root', str(WS))
    text = io.StringIO()
    with contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
        code = H.main(['--root', str(ROOT), *place, *args])
    return code, text.getvalue()
def APPLIED(*args, first=lambda: None):
    code, text = CLI(*args)
    if code == 0:
        first()
        code, text = CLI(*args, '--apply', '--plan', text.rsplit('plan digest: ', 1)[1].split()[0])
    return code, text
"""


class Moving(Ending):
    """Ending for --move-record: proj-a, of org-a through port-a, is the project that moves."""

    def put(self, rel: str, text: str) -> None:
        write(self.root / rel, text)

    def swap(self, rel: str, old: str, new: str) -> None:
        text = (self.root / rel).read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise AssertionError(f"fixture edit of {rel}: {text.count(old)} matches for {old!r}")
        write(self.root / rel, text.replace(old, new))

    def add(self, rel: str, *lines: str) -> None:
        """Lines at the top of a file's frontmatter."""
        text = (self.root / rel).read_text(encoding="utf-8")
        write(self.root / rel, "---\n" + "".join(f"{line}\n" for line in lines) + text[4:])

    def project(self, name: str, *lines: str, rollup: str = None) -> str:
        """A project folder with these frontmatter lines, and a rollup that names `rollup`."""
        self.put(f"{name}/PROJECT.md", "\n".join(["---", f"id: {name}", "entity_type: Project", f"project_id: {name}",
                                                  *lines, "---", f"# {name}", ""]))
        if rollup:
            text = (FIXTURE / ROLLUP).read_text(encoding="utf-8")
            self.put(f"{name}/04-PMO-Operations/{name}_Rollup.md",
                     text.replace("proj-a", name).replace("portfolio_id: port-a", f"portfolio_id: {rollup}"))
        return f"{name}/PROJECT.md"

    def places(self, *rels: str) -> list:
        """What places each record: its portfolio, and its own owner key."""
        found = [read_frontmatter(self.root / rel)[0] for rel in rels or (PROJ, ROLLUP)]
        return [(keys.get("portfolio_id"), keys.get(KEY)) for keys in found]

    def owner(self, rel: str) -> tuple:
        got = json.loads(self.other("resolve-path-organization.py", str(self.root / rel), "--json")[1])
        return got["class"], got["organization_id"]

    def lines(self) -> dict:
        """Every file's lines, in no order: a key that is cleared and set again moves to the end."""
        return {rel: sorted((self.root / rel).read_bytes().splitlines()) for rel in self.hashes()[0]}

    def runs(self) -> list:
        """[(run id, the intent, the later events)] of the journal, in order."""
        path, found = self.root / JOURNAL, {}
        for line in path.read_text().splitlines() if path.exists() else ():
            event = json.loads(line)
            found.setdefault(event["run_id"], []).append(event)
        return [(run_id, events[0], [e["event"] for e in events[1:]]) for run_id, events in found.items()]

    def plain(self, tool: Path, *args) -> tuple:
        """The harness with --root and nothing else: the verbs that take no workspace."""
        proc = subprocess.run([sys.executable, str(tool), "--root", str(self.root), *args], capture_output=True,
                              text=True, env=self.env(), cwd=str(self.home), timeout=300)
        return proc.returncode, proc.stdout + proc.stderr

    def keyed(self, tool: Path, *action) -> list:
        """An owner-key run, previewed and applied."""
        rc, out = self.plain(tool, *action)
        if rc == 0:
            rc, out = self.plain(tool, *action, "--apply", "--plan", digest_of(out))
        return [] if rc == 0 else [f"{' '.join(action)}: exit {rc}, {out}"]

    def moves(self, tool: Path, *action, between: str = "", verifying: str = "") -> tuple:
        """The verb previewed and applied in one process, with `between` run between its two
        acts, and `verifying` once an act has written and is about to check itself: (exit,
        output, what they put in `seen`)."""
        got = self.ask(tool, COMMAND_LINE + f"""
seen = []
def CLASS(rel):
    return H._ask_resolver('resolve_path', ROOT / rel, ROOT, WS, None).cls
def SWAP(rel, old, new):
    text = (ROOT / rel).read_text()
    assert text.count(old) == 1, (rel, old)
    (ROOT / rel).write_text(text.replace(old, new))
def BETWEEN(root):
    {between or 'pass'}
def VERIFYING(root):
    {verifying or 'pass'}
code, text = APPLIED(*{action!r}, first=lambda: H._FAULT.update(between_acts=BETWEEN, before_verify=VERIFYING))
out = {{'code': code, 'text': text, 'seen': seen}}
""")
        return got["code"], got["text"], got["seen"]

    def overlapped(self, tool: Path, *action) -> tuple:
        """Another run, previewed and applied, while the first act of proj-a's move lands between
        the apply's own admission and its lock: (exit, output)."""
        got = self.ask(tool, COMMAND_LINE + f"""
take, landed = H._take_lock, []
def LATE(*args):
    if not landed:
        landed.append(None)
        plan = H.admit(H.build_move_plan(ROOT, {PROJ!r}, 'org-b', workspace_root=WS, portfolio='port-b'))
        landed[0] = H.apply(plan, plan_digest=H.digest(plan))['exit']
    return take(*args)
code, text = APPLIED(*{action!r}, first=lambda: setattr(H, '_take_lock', LATE))
out = {{'code': code, 'text': text, 'landed': landed}}
""")
        if got["landed"] != [0]:
            raise AssertionError(f"the first act did not land: {got}")
        return got["code"], got["text"]

    def stopped(self, tool: Path, *action, between: str = STOPPED, now: str = NOWHERE) -> list:
        """A move that is left half done, and says so."""
        code, out, _seen = self.moves(tool, *(action or TO_B), between=between)
        said = half_done(now, (action or TO_B)[2])
        return [] if code == 1 and said in out else [f"left half done: exit {code}, want {said!r}: {out}"]

    def does(self, tool: Path, *action, says: str = "") -> list:
        rc, out, _run = self.act(tool, *action)
        return [] if rc == 0 and says in out else [f"{' '.join(action)}: exit {rc}, want {says!r}: {out}"]

    def is_at(self, *want, rels=()) -> list:
        got = self.places(*rels)
        return [] if got == list(want) else [f"the placing fields are {got}, want {list(want)}"]


@arm
def org_move_two_acts(tmp: Path, a: Arm):
    schemas = TOOLS_DIR.parents[1] / "schemas"

    def cells(name, start) -> list:
        """The cells of the one table row in a schema file that begins with `start`."""
        rows = [line for line in (schemas / name).read_text(encoding="utf-8").splitlines() if line.startswith(start)]
        return [cell.strip() for cell in rows[0].split("|")[1:-1]] if len(rows) == 1 else []

    fields = "".join(cells("entity-field-lifecycle-matrix.md", "| **CW-8** |")[1:2])
    owner_rule = "".join(cells("entity-field-schemas.md", "| 1 | Project | inherited, keyed fallback |")[3:4])

    def named(rel, field) -> bool:
        """Whether CW-8 names this write: a field the owner table derives a project through, or
        the copy in its rollup."""
        if rel == PROJ:
            return "every field `org(record)` derives an owner through" in fields and f"`{field}`" in owner_rule
        return rel == ROLLUP and f"the copy of a project's `{field}` in its rollup" in fields

    look = f"seen.extend([CLASS(rel), H.read_frontmatter(ROOT / rel)[0].get('portfolio_id')] for rel in ({PROJ!r}, {ROLLUP!r}))"

    def moved(tool):
        ws = Moving(tmp)
        before, want = ws.hashes(), ws.lines()
        rc, out = ws.run(tool, *TO_B, store=False)
        bad = [] if rc == 0 and ws.hashes() == before and not ws.runs() else [f"the preview: exit {rc}, or it wrote: {out}"]
        code, out, seen = ws.moves(tool, *TO_B, between=look)
        if code != 0 or "the move is done: proj-a/PROJECT.md belongs to org-b" not in out:
            return bad + [f"the move: exit {code}, {out}"]
        if seen != [["unassigned", None]] * 2:
            bad.append(f"between the acts: {seen}")
        bad += ws.is_at(("port-b", None), ("port-b", None))
        bad += [f"{rel} is {ws.owner(rel)}" for rel in (PROJ, ROLLUP) if ws.owner(rel) != ("resolved", "org-b")]
        acts = [(intent["producer"], sorted({(c[1], c[2], c[5]) for act in intent["acts"] for c in act["changes"]}), events[-1])
                for _run, intent, events in ws.runs()]
        if acts != [("migration-harness.py", [(op, "portfolio_id", why)], "verified") for op, why in (
                ("clear", "leaves org-a (CW-8, act 1 of 2)"), ("set", "joins org-b (CW-8, act 2 of 2)"))]:
            bad.append(f"the journal holds {acts}")
        strays = {(c[0], c[2]) for _run, intent, _events in ws.runs() for act in intent["acts"] for c in act["changes"]
                  if not named(c[0], c[2])}
        if strays:
            bad.append(f"the matrix's CW-8 row does not name {sorted(strays)}")
        for rel in (PROJ, ROLLUP):
            want[rel] = sorted(b"portfolio_id: port-b" if line == b"portfolio_id: port-a" else line for line in want[rel])
        if ws.lines() != want:
            bad.append("a line changed that is not the value of portfolio_id")
        rc, out = ws.run(tool, "--verify", ws.runs()[-1][0])
        return bad + ([] if rc == 0 else [f"--verify of the second act: exit {rc}, {out}"])

    def lands_elsewhere(tool):
        """The new portfolio changes hands while the second act writes: its files go back."""
        ws = Moving(tmp)
        code, out, _seen = ws.moves(tool, *TO_B, between=(
            f"H._FAULT['before_verify'] = lambda root: SWAP({PORT_B!r}, 'owner_org_id: org-b', 'owner_org_id: org-a')"))
        ok = code == 1 and f"V4: {PROJ}: the path resolver answers resolved at " in out and ", org-a, not org-b" in out
        return ([] if ok and half_done() in out else [f"exit {code}, {out}"]) + ws.is_at((None, None), (None, None))

    def stays(tool):
        """The first act has cleared its fields and the record is still org-a's, by default: port-b
        was archived meanwhile, so port-a is the only active portfolio. Its files go back, and the
        second act does not run."""
        ws = Moving(tmp)
        code, out, _seen = ws.moves(tool, *TO_B, verifying=f"SWAP({PORT_B!r}, 'lifecycle_state: active', 'lifecycle_state: archived')")
        want = f"V4: {PROJ}: the path resolver answers resolved at project-chain, org-a, and it should have left org-a\n"
        bad = [] if code == 1 and want in out and HALF not in out else [f"exit {code}, want {want!r}: {out}"]
        bad += [] if [events[-1] for _run, _intent, events in ws.runs()] == ["verify-failed"] else [f"the journal holds {ws.runs()}"]
        return bad + ws.is_at(("port-a", None), ("port-a", None))

    probed(a, tmp, {"a move": moved, "it lands elsewhere": lands_elsewhere, "it stays where it was": stays}, {
        "one edit from the old to the new": ("a move", 'Change(path, "clear", field, None, "anchor", why) for path, field, _value in was))',
                                             'Change(path, "set", field, portfolio, "anchor", why) for path, field, _value in was))'),
        "the roll-up's copy stays": ("a move", "then = [(path, PORTFOLIO_ID, portfolio) for path in [record, *rollups]]",
                                     "then = [(path, PORTFOLIO_ID, portfolio) for path in [record]]"),
        "the owner is not read after": ("it lands elsewhere", '_move_owners(root, intent.get("move")):\n', "[]:\n"),
        "the first act is not judged": ("it stays where it was", '        if (res.cls == "resolved" and res.organization_id == owner) == left:\n',
                                        '        if not left and not (res.cls == "resolved" and res.organization_id == owner):\n')})


@arm
def org_move_half_done(tmp: Path, a: Arm):
    first = f"a move of {PROJ} from org-a to org-b is half done (run "
    ended = "; finish it or put it back first: refused"
    moved = [("port-b", None), ("port-b", None)]

    def keys(ws, tool) -> tuple:
        """Another plan: a Person given a key."""
        if not (ws.root / PERSON).exists():
            ws.put(PERSON, "---\nentity_type: Person\nperson_id: person-a\n---\n# Person A\n")
        return ws.plain(tool, "--set-key", "org-a", PERSON)

    def is_open(ws, tool, said=half_done()) -> list:
        """The move is open: it says so, and nothing else is taken."""
        rc, out = keys(ws, tool)
        ok = rc == 1 and f"STOP: {first}" in out and ended in out and said in out
        return [] if ok else [f"open: exit {rc}, want {said!r}: {out}"]

    def is_over(ws, tool) -> list:
        rc, out = keys(ws, tool)
        return [] if rc == 0 else [f"over: exit {rc}, {out}"]

    def way_shut(ws, tool, said, *action) -> list:
        rc, out = ws.run(tool, *action, store=False)
        return [] if rc == 1 and said in out else [f"{' '.join(action)}: exit {rc}, want {said!r}: {out}"]

    def left(tool, plant=None, **kw):
        ws = Moving(tmp)
        if plant:
            plant(ws)
        return ws, ws.stopped(tool, **kw)

    def finished(tool):
        ws, bad = left(tool)
        for action in (CLOSE, ("--close-organization", "org-a", *CLOSE[2:])):
            bad += ws.refuses(tool, first, *action)
        bad += is_open(ws, tool)
        rc, out = ws.run(tool, "--verify", ws.runs()[0][0])
        bad += [] if rc == 1 and half_done() in out else [f"--verify: exit {rc}, {out}"]
        bad += ws.does(tool, *FINISH) + ws.is_at(*moved) + is_over(ws, tool)
        return bad + ([] if [events[-1] for _run, _intent, events in ws.runs()] == ["verified"] * 2 else ["not two verified runs"])

    def put_back(tool):
        ws = Moving(tmp)
        ws.add(PROJ, "owner_org_id: org-a")
        lines = ws.lines()
        bad = ws.stopped(tool) + ws.is_at((None, None), (None, None))
        bad += way_shut(ws, tool, "leave --portfolio out: refused", *PUT_BACK, "--portfolio", "port-a")
        bad += ws.does(tool, *PUT_BACK) + is_over(ws, tool)
        (ws.root / PERSON).unlink()
        return bad + ([] if ws.lines() == lines else ["the put-back did not bring every line back"])

    def by_default(tool):
        """The one portfolio left active is the old organization's, so the project reads as its."""
        ws, bad = left(tool, between=f"SWAP({PORT_B!r}, 'lifecycle_state: active', 'lifecycle_state: archived')",
                       now="Now it belongs to org-a by default, through port-a, the only active portfolio.")
        bad += way_shut(ws, tool, f"{PROJ}: portfolio port-b is archived, not active: refused", *FINISH)
        ws.swap(PORT_B, "lifecycle_state: archived", "lifecycle_state: active")
        return bad + ws.does(tool, *FINISH) + ws.is_at(*moved) + is_over(ws, tool)

    def with_a_third(tool):
        def third(ws):
            ws.put("_config/port-c.md", "---\nentity_type: Portfolio\nportfolio_id: port-c\nlifecycle_state: active\n"
                                        "owner_org_id: org-a\n---\n")
        return left(tool, third, between=f"SWAP({PORT_B!r}, 'lifecycle_state: active', 'lifecycle_state: archived')")[1]

    def another_second_act(tool):
        """A roll-up that lands between the acts: the second act is not the one previewed."""
        code, out, _seen = Moving(tmp).moves(tool, *TO_B, between=(
            f"(ROOT / 'proj-a/Second_Rollup.md').write_text((ROOT / {ROLLUP!r}).read_text())"))
        said = "STOP: the second act is not the one the preview showed: refused"
        return [] if code == 1 and said in out and half_done() in out else [f"exit {code}, {out}"]

    def undone(n, others=False):
        """Run `n` rolled back since: the event planted in the journal and, for the second act,
        the bytes the first one left put back. `others`: with another run done in between."""
        def case(tool):
            ws, bad = left(tool)
            if n == 1:
                bad += ws.does(tool, *FINISH)
                if others:
                    bad += is_over(ws, tool) + ws.keyed(tool, "--set-key", "org-a", PERSON)
                for rel in (PROJ, ROLLUP):
                    ws.swap(rel, "portfolio_id: port-b\n", "")
            elif others:
                ws.by_hand("org-b", "closed")
                bad += ws.does(tool, *REOPEN)
            run_id = ws.runs()[n][0]
            with open(ws.root / JOURNAL, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"event": "rolled-back", "run_id": run_id}) + "\n")
            if n == 0:
                return bad + is_over(ws, tool)
            return bad + is_open(ws, tool) + ws.does(tool, *FINISH) + ws.is_at(*moved)
        return case

    def by_hand(tool):
        ws, bad = left(tool)
        ws.add(PROJ, "portfolio_id: port-b")
        bad += is_over(ws, tool)
        rc, out = ws.run(tool, "--verify", ws.runs()[0][0])
        return bad + ([] if "half done" not in out else [f"--verify still says half done: {out}"])

    # A first act that fails its check while another writer has the record open.
    names_one = f"  {ROLLUP} already names a portfolio; the record decides, and either way resets it\n"

    def edited(rel) -> str:
        """Another writer adds a line to `rel` before the act checks itself."""
        return f"(ROOT / {rel!r}).write_text((ROOT / {rel!r}).read_text() + 'Another line.\\n')"

    def nobodys_by_hand(ws, tool, pid="port-a") -> list:
        """The operator takes the record's portfolio out later. No move did that, so none is half
        done, and other runs go on."""
        ws.swap(PROJ, f"portfolio_id: {pid}\n", "")
        return is_over(ws, tool)

    def record_left(*action, to):
        """The act's own files go back and the record, which reads otherwise by then, does not."""
        def case(tool):
            ws = Moving(tmp)
            code, out, _seen = ws.moves(tool, *TO_B, verifying=edited(PROJ))
            said = f"left as found: {PROJ})\n{half_done()}{names_one}"
            bad = [] if code == 1 and said in out else [f"the first act: exit {code}, want {said!r}: {out}"]
            bad += ws.is_at((None, None), ("port-a", None)) + is_open(ws, tool, half_done() + names_one)
            bad += [] if len(ws.runs()) == 1 else ["the second act ran"]
            bad += ws.does(tool, *action) + ws.is_at((to, None), (to, None))
            return bad or nobodys_by_hand(ws, tool, to)
        return case

    def a_system_left(tool):
        ws, rel = Moving(tmp), "_pmo/systems/sys-a.md"
        ws.put(rel, SYSTEM)
        code, out, _seen = ws.moves(tool, "--move-record", "org-b", rel, verifying=edited(rel))
        said = f"left as found: {rel})\n{half_done(record=rel)}"
        bad = [] if code == 1 and said in out else [f"the first act: exit {code}, want {said!r}: {out}"]
        return bad + ws.does(tool, "--move-record", "org-a", rel) + ws.is_at((None, "org-a"), rels=(rel,)) + is_over(ws, tool)

    def rollup_left(tool):
        """The record itself went back, so it still is org-a's and nothing is half done."""
        ws = Moving(tmp)
        code, out, _seen = ws.moves(tool, *TO_B, verifying=edited(ROLLUP))
        bad = [] if code == 1 and f"left as found: {ROLLUP})" in out and HALF not in out else [f"exit {code}, {out}"]
        bad += ws.is_at(("port-a", None), (None, None))
        bad += [] if ws.owner(PROJ) == ("resolved", "org-a") else [f"{PROJ} is {ws.owner(PROJ)}"]
        return bad or nobodys_by_hand(ws, tool)

    def all_put_back(tool):
        ws = Moving(tmp)
        code, out, _seen = ws.moves(tool, *TO_B, verifying=(
            f"SWAP({PORT_B!r}, 'lifecycle_state: active', 'lifecycle_state: archived')"))
        ws.swap(PORT_B, "lifecycle_state: archived", "lifecycle_state: active")
        bad = [] if code == 1 and "left as found" not in out else [f"the first act: exit {code}, {out}"]
        bad += ws.is_at(*[("port-a", None)] * 2)
        return bad or nobodys_by_hand(ws, tool)

    def left_and_rolled_back(tool):
        ws = Moving(tmp)
        ws.moves(tool, *TO_B, verifying=edited(PROJ))
        ws.swap(PROJ, "Another line.\n", "")
        rc, out = ws.roll_back(tool, ws.runs()[0][0])
        bad = ([] if rc == 0 else [f"the rollback: exit {rc}, {out}"]) + ws.is_at(*[("port-a", None)] * 2)
        return bad or nobodys_by_hand(ws, tool)

    def rollup_only(tool):
        ws, bad = left(tool)
        ws.add(ROLLUP, "portfolio_id: port-b")
        bad += is_open(ws, tool, f"{half_done()}  {ROLLUP} already names a portfolio; the record decides, and either way resets it")
        return bad + ws.does(tool, *PUT_BACK) + ws.is_at(("port-a", None), ("port-a", None))

    def rollup_gained_one(tool):
        """A roll-up that named no portfolio before the move names none after the put-back."""
        ws, bad = left(tool, plant=lambda ws: ws.swap(ROLLUP, "portfolio_id: port-a\n", ""))
        ws.add(ROLLUP, "portfolio_id: port-b")
        return bad + ws.does(tool, *PUT_BACK) + ws.is_at(("port-a", None), (None, None))

    def not_settling(tool):
        ws, bad = left(tool)
        ws.add(PROJ, "owner_org_id: org-z")
        said = f"{HALF}{PROJ} carries a placing field that does not settle its owner (the path resolver answers "
        bad += is_open(ws, tool, said) + way_shut(ws, tool, said, *FINISH) + way_shut(ws, tool, said, *PUT_BACK)
        ws.swap(PROJ, "owner_org_id: org-z\n", "")
        return bad + ws.does(tool, *FINISH)

    def empty_is_absent(tool):
        ws, bad = left(tool)
        ws.add(PROJ, "portfolio_id:")
        return bad + is_open(ws, tool) + ws.does(tool, *FINISH) + ws.is_at(*moved)

    def gone(tool):
        ws, bad = left(tool)
        (ws.root / "proj-a").rename(ws.root / "proj-new")
        way = "\n  put it back at that path, then finish it or put it back; or write the placing field by hand where it is now"
        bad += is_open(ws, tool, f"{HALF}{PROJ} is no longer there; proj-a is now at proj-new/PROJECT.md{way}")
        bad += way_shut(ws, tool, f"{HALF}{PROJ} is no longer there", *FINISH)
        (ws.root / "proj-new").rename(ws.home / "aside")
        bad += is_open(ws, tool, f"{HALF}{PROJ} is no longer there{way}")
        (ws.home / "aside").rename(ws.root / "proj-new")
        ws.add("proj-new/PROJECT.md", "portfolio_id: port-b")
        return bad + is_over(ws, tool)

    # Another record at the path of a half-done move, told by its id.
    def not_it(says, at="", rel=PROJ, ident="proj-a") -> str:
        way = "; or write the placing field by hand where it is now" if at else ""
        return (f"{HALF}{rel} {says}, and the move was of {ident}{at}\n  move it away and put {ident} back at that path, or write that "
                f"id back in it if it is still that record; then finish it or put it back{way}\n")

    another, there = "is another record now: it carries proj-z", "; proj-a is now at proj-new/PROJECT.md"

    def takes_its_place(*lines, by_hand=False):
        """proj-a's folder is renamed and another project is put in its place: neither way writes
        into that one, and an owner of its own does not end the move."""
        def case(tool):
            ws, bad = left(tool)
            (ws.root / "proj-a").rename(ws.root / "proj-new")
            ws.put(PROJ, record_of("Project", "project_id: proj-z", *lines))
            said = not_it(another, there)
            bad += is_open(ws, tool, said) + way_shut(ws, tool, said, *FINISH) + way_shut(ws, tool, said, *PUT_BACK)
            bad += ws.refuses(tool, HALF, *FINISH) + ws.refuses(tool, HALF, *PUT_BACK)
            if by_hand:
                ws.add("proj-new/PROJECT.md", "portfolio_id: port-b")
                return bad + is_over(ws, tool)
            shutil.rmtree(ws.root / "proj-a")
            (ws.root / "proj-new").rename(ws.root / "proj-a")
            return bad + ws.does(tool, *FINISH) + ws.is_at(*moved)
        return case

    def between_the_acts(tool):
        ws, other = Moving(tmp), record_of("Project", "project_id: proj-z")
        code, out, _seen = ws.moves(tool, *TO_B, between=(
            "(ROOT / 'proj-a').rename(ROOT / 'proj-new'); (ROOT / 'proj-a').mkdir(); "
            f"(ROOT / {PROJ!r}).write_text({other!r})"))
        same = (ws.root / PROJ).read_text() == other and len(ws.runs()) == 1
        return [] if code == 1 and not_it(another, there) in out and same else [f"exit {code}, written {not same}: {out}"]

    def no_id_now(tool):
        ws, bad = left(tool)
        ws.swap(PROJ, "---\nid: proj-a\n", "---\n")
        bad += ws.refuses(tool, "a move", *CLOSE) + way_open(ws, tool)       # one of its two id fields will do
        ws.swap(PROJ, "project_id: proj-a\n", "")
        said = not_it("carries no id now")
        bad += way_shut(ws, tool, said, *FINISH) + way_shut(ws, tool, said, *PUT_BACK)
        ws.add(PROJ, "id: proj-a")
        return bad + ws.does(tool, *FINISH) + ws.is_at(*moved)

    def way_open(ws, tool) -> list:
        return [f"{action[1]}: exit {rc}, {out}" for action in (FINISH, PUT_BACK)
                for rc, out in [ws.run(tool, *action, store=False)] if rc != 0]

    def another_system(tool):
        ws, rel = Moving(tmp), "_pmo/systems/sys-a.md"
        ws.put(rel, SYSTEM)
        bad = ws.stopped(tool, "--move-record", "org-b", rel)
        ws.put(rel, record_of("System", "system_id: sys-z"))
        said = not_it("is another record now: it carries sys-z", rel=rel, ident="sys-a")
        return bad + [p for oid in ("org-b", "org-a") for p in way_shut(ws, tool, said, "--move-record", oid, rel)]

    def nothing_to_tell_by(rel, first_text, then_text):
        """The record had no id when it moved, so nothing can say that another one lies there."""
        def case(tool):
            ws = Moving(tmp)
            ws.put(rel, first_text)
            bad = ws.stopped(tool, "--move-record", "org-b", rel)
            ws.put(rel, then_text)
            bad += ws.does(tool, "--move-record", "org-b", rel)
            return bad + ws.is_at((None, "org-b"), rels=(rel,))
        return case

    def no_id_journaled(*action, to):
        """A journal whose moves name no id, as one written before the id was journaled."""
        def case(tool):
            ws, bad = left(tool)
            events = [json.loads(line) for line in (ws.root / JOURNAL).read_text().splitlines()]
            named = [event["move"].pop("ident") for event in events if event.get("move")]
            ws.put(JOURNAL, "".join(json.dumps(event) + "\n" for event in events))
            bad += [] if named == [["project_id", "proj-a"]] else [f"the journal named {named}"]
            return bad + ws.does(tool, *action) + ws.is_at(*[(to, None)] * 2) + is_over(ws, tool)
        return case

    def old_one_archived(tool):
        def both(pid):
            return f"    {PROJ}: portfolio_id: {pid}\n    {ROLLUP}: portfolio_id: {pid}"

        ws, bad = left(tool)
        ws.by_hand("org-a", "archived")
        said = (f"{HALF}{PROJ} has left org-a and is not yet in org-b. {NOWHERE}\n"
                "  it can't be finished or put back: org-a is archived, a move needs both organizations active, and archived is final.\n"
                f"  end it by hand, in your own editor. For org-b, write this line in the frontmatter of each file:\n{both('port-b')}\n"
                f"  or, to leave it with org-a:\n{both('port-a')}")
        bad += is_open(ws, tool, said) + way_shut(ws, tool, said, *FINISH) + way_shut(ws, tool, said, *PUT_BACK)
        for rel in (PROJ, ROLLUP):
            ws.add(rel, "portfolio_id: port-b")
        return bad + is_over(ws, tool) + ([] if ws.owner(PROJ) == ("resolved", "org-b") else [f"now {ws.owner(PROJ)}"])

    def new_one_archived(tool):
        ws, bad = left(tool)
        ws.by_hand("org-b", "archived")
        shut = f"  it can't be finished: org-b is archived, and archived is final.\n  put it back:  --move-record org-a {PROJ}\n"
        return bad + is_open(ws, tool, shut) + way_shut(ws, tool, shut, *FINISH) + ws.does(tool, *PUT_BACK)

    def closed_since(tool):
        """A closed end is reopened first, the one other change a half-done move lets through."""
        ws, bad = left(tool)
        ws.by_hand("org-b", "closed")
        bad += way_shut(ws, tool, "  org-b is closed, not active; reopen it first: --reopen-organization org-b", *FINISH)
        return bad + ws.does(tool, *REOPEN) + ws.does(tool, *FINISH) + is_over(ws, tool)

    def someone_else(tool):
        ws, bad = left(tool)
        ws.put("_config/org-c.md", _org("org-c", "active", "client", "Example Partner"))
        ws.put("_pmo/systems/sys-a.md", "---\nentity_type: System\nsystem_id: sys-a\nowner_org_id: org-a\n---\n")
        bad += way_shut(ws, tool, first, "--move-record", "org-c", PROJ)
        return bad + way_shut(ws, tool, first, "--move-record", "org-b", "_pmo/systems/sys-a.md")

    def overlap(*action, taken=False):
        """Another run, admitted before the first act landed, takes the lock after it: what
        admission would hold is held there too, and what it lets through goes through."""
        def case(tool):
            ws = Moving(tmp)
            ws.put(PERSON, record_of("Person", "person_id: person-a"))
            ws.put("_pmo/systems/sys-a.md", SYSTEM)
            ws.put("_config/org-c.md", _org("org-c", "closed", "client", "Example Partner", f"end_date: {ENDED}\n"))
            before = ws.hashes()[0]
            code, out = ws.overlapped(tool, *action)
            changed = {rel for rel, sha in ws.hashes()[0].items() if before.get(rel) != sha} - {PROJ, ROLLUP}
            if taken:
                bad = [] if code == 0 and len(changed) == 1 else [f"exit {code}, changed {sorted(changed)}: {out}"]
            else:
                ok = code == 1 and f"STOP: {first}" in out and f"{ended}\n{half_done()}" in out and out.count(HALF) == 1
                bad = [] if ok and not changed else [f"exit {code}, changed {sorted(changed)}, want one {half_done()!r}: {out}"]
            bad += [] if len(ws.runs()) == 1 + taken and not (ws.root / LOCK).exists() else ["another run is journaled, or a lock is left"]
            return bad + is_open(ws, tool) + ws.does(tool, *FINISH) + ws.is_at(*moved) + is_over(ws, tool)
        return case

    def redacted(tool):
        """A first act applied redacted: its lines, its --verify and a stop it causes name nothing."""
        ws = Moving(tmp)
        got = ws.ask(tool, f"""
plan = H.admit(H.build_move_plan(ROOT, {PROJ!r}, 'org-b', workspace_root=WS, portfolio='port-b'))
res = H.apply(plan, plan_digest=H.digest(plan), redact=True)
stop = H.preview(H.admit(H.build_key_plan(ROOT, 'org-a', [{PORT_A!r}])), redact=True)
out = {{'exit': res['exit'], 'run': res['run_id'], 'text': '\\n'.join([*res['lines'], stop])}}
""")
        rc, out = ws.run(tool, "--verify", got["run"])
        text = got["text"] + out
        named = [word for word in ("proj-a", "org-a", "org-b", "port-a", "port-b") if word in text]
        ok = got["exit"] == 0 and rc == 1 and "half done, detail withheld" in out and not named
        return [] if ok else [f"exit {got['exit']}, --verify {rc}, names {named}: {text}"]

    probed(a, tmp, {
        "finished": finished, "put back": put_back, "by default": by_default, "redacted": redacted, "with a third portfolio": with_a_third,
        "another second act": another_second_act, "the second run rolled back": undone(1),
        "the first run rolled back": undone(0), "the second one, after other work": undone(1, others=True),
        "the first one, after a reopen": undone(0, others=True), "by hand": by_hand, "a roll-up only": rollup_only,
        "a roll-up that gained one": rollup_gained_one,
        "the record was left": record_left(*FINISH, to="port-b"), "the record was left, put back": record_left(*PUT_BACK, to="port-a"),
        "a System was left": a_system_left, "only the roll-up was left": rollup_left, "all was put back": all_put_back,
        "left, then rolled back": left_and_rolled_back,
        "a field that settles nothing": not_settling, "an empty field": empty_is_absent, "gone": gone,
        "another there": takes_its_place(), "another with an owner there": takes_its_place("portfolio_id: port-a", by_hand=True),
        "a copy there, under the old id too": takes_its_place("id: proj-a"),
        "another there between the acts": between_the_acts, "another System there": another_system, "no id now": no_id_now,
        "a page has no id": nothing_to_tell_by("_pmo/terms.md", PAGE, record_of("", "title: Other terms")),
        "it had no id": nothing_to_tell_by("_pmo/systems/sys-a.md", record_of("System", ORG_A), record_of("System", "system_id: sys-a")),
        "an older journal, finished": no_id_journaled(*FINISH, to="port-b"),
        "an older journal, put back": no_id_journaled(*PUT_BACK, to="port-a"),
        "the old one archived": old_one_archived, "the new one archived": new_one_archived, "closed since": closed_since,
        "someone else": someone_else,
        "a key run overlaps": overlap("--set-key", "org-a", PERSON),
        "another move overlaps": overlap("--move-record", "org-b", "_pmo/systems/sys-a.md"),
        "a reopen overlaps": overlap("--reopen-organization", "org-c", taken=True)}, {
        "a redacted run says all": ("redacted", ' if intent.get("redact") else \\\n', " if False else \\\n"),
        "admission does not ask": ("finished", "judged.stops + tuple(_half_done_stop(plan))", "judged.stops"),
        "the journal is not read": ("finished", 'entry.get("act") == "deregister" and', "False and"),
        "the owner is read, not the fields": ("by default", "    settled = facts.settled(record, kind)\n",
                                              "    settled = facts.owner(record) is not None or None\n"),
        "a finish writes nothing": ("finished", "            if _text(facts.scalars(path), field) != value))\n", "            if False))\n"),
        "any second act will do": ("another second act", " or second.move.then != move.then:\n", ":\n"),
        "a missing path ends the move": ("gone", "        found = facts.with_id(kind, opened.ident)\n", "        return None\n"),
        "a second act taken back still ends it": ("the second run rolled back", "            if _in_place(events):\n                return True\n",
                                                  "            return True\n"),
        "a first act taken back is still open": ("the first run rolled back", "and _in_place(events) and not _ended",
                                                 "and _took_hold(events) and not _ended"),
        "work done since is a proof": ("the second one, after other work", " and not stood and not _only_reopens(", " and not _only_reopens("),
        "a roll-up's portfolio is left": ("a roll-up that gained one", "    for path in facts.rollups(record) if opened.kind == \"Project\" else ():\n",
                                          "    for path in ():\n"),
        "a record that was left is nobody's matter": ("the record was left", "        if not half and _left_its_record(events):\n", "        if False:\n"),
        "a System that was left is none's": ("a System was left", "        if not half and _left_its_record(events):\n",
                                             "        if not half and _left_its_record(events) and entry['kind'] == 'Project':\n"),
        "nothing ends a record that was left": ("the record was left, put back", "            half = entry[\"act\"] == \"deregister\" and not _ended(runs[n + 1:], run_id)\n",
                                                "            half = entry[\"act\"] == \"deregister\"\n"),
        "any failed first act is open": ("all was put back", "any(record in e.get(\"left\", ()) for e in events if", "any(True for e in events if"),
        "a rollback does not end it": ("left, then rolled back", "    return not any(e[\"event\"] == \"rolled-back\" for e in events) and \\\n        any(record in",
                                       "    return any(record in"),
        "any file left is the record": ("only the roll-up was left", "any(record in e.get(\"left\", ()) for e in events if", "any(True for e in events if"),
        "any placing field ends it": ("a field that settles nothing", "        return res.cls == \"resolved\" and (\n", "        return True or (\n"),
        "an empty field is a field": ("an empty field", "        if not any(_text(scalars, field) for field in _placing(kind)):\n",
                                      "        if not any(field in scalars for field in _placing(kind)):\n"),
        "an archived end is no matter": ("the old one archived", '    if ends[source] == "archived":\n', "    if False:\n"),
        "whoever lies there moves": ("another there", "(ident and ident not in ids)", "False"),
        "either id will do": ("a copy there, under the old id too", "    if own:  ", "    if False:  "),
        "a field that is gone counts": ("no id now", "    if own:  ", "    if ident:  "),
        "an owner of its own ends it": ("another with an owner there", "facts.settled(found[0], kind)", "facts.settled(record if here else found[0], kind)"),
        "its own folder is judged": ("another there", "    if opened and opened.another:\n", "    if False:\n"),
        "another is taken between the acts": ("another there between the acts", "(ident and ident not in ids)", "False"),
        "only a project has an id": ("another System there", "(ident and ident not in ids)", '(kind == "Project" and ident and ident not in ids)'),
        "no id is the right id": ("no id now", "(ident and ident not in ids)", "(ident and ids and ident not in ids)"),
        "the field counts, not the id": ("no id now", "(ident and ident not in ids)", "_ident(kind, facts.scalars(record)) != opened.ident"),
        "a kind with no id is held": ("a page has no id", "(ident and ident not in ids)", "ident not in ids"),
        "a record that had none is held": ("it had no id", "(ident and ident not in ids)", "_ident(kind, facts.scalars(record)) != opened.ident"),
        "an older journal is held": ("an older journal, finished", 'if entry.get("ident") else None, run_id', 'if entry.get("ident") else ("id", "?"), run_id'),
        "an older put-back is held": ("an older journal, put back", 'if entry.get("ident") else None, run_id', 'if entry.get("ident") else ("id", "?"), run_id'),
        "the lock is no moment to ask": ("a key run overlaps", "        half = _half_done_stop(plan) ", "        half = [] "),
        "under the lock all is held": ("a reopen overlaps", "        half = _half_done_stop(plan) ", "        half = _still_open(root) "),
        "its lines are said twice": ("another move overlaps", '_still_open(plan.root, res["lines"])', "_still_open(plan.root)"),
        "a reopen waits too": ("closed since", "or plan.config_edits or plan.move) and _only_reopens(",
                               "or plan.config_edits or plan.move) and not _only_reopens(")})


@arm
def org_move_put_back_stands(tmp: Path, a: Arm):
    """While a put-back stands, the first act of its move is not rolled back: the journal would
    say that the move never was, and nothing would tell when the put-back is rolled back too."""
    system = "_pmo/systems/sys-a.md"

    def put_back_by(run_id) -> str:
        return (f"rollback refused: run {run_id} put this move back, so there is nothing to roll back. To undo that, roll back "
                f"run {run_id} (--rollback {run_id})\n")

    def cut_short(run_id) -> str:
        return (f"rollback refused: run {run_id}, the put-back of this move, was interrupted, or is still running. Once no run is "
                f"in progress, roll that run back first (--rollback {run_id})\n")

    def shut(ws, tool, run_id, said) -> list:
        """The preview says it, and so does the rollback, which writes nothing and leaves no lock."""
        before = tree_hash(ws.home)
        rc, out = ws.run(tool, "--rollback", run_id)
        bad = [] if rc == 0 and said in out else [f"the preview: exit {rc}, want {said!r}: {out}"]
        rc, out = ws.roll_back(tool, run_id)
        bad += [] if rc == 1 and out.endswith(said) else [f"the rollback: exit {rc}, want {said!r}: {out}"]
        return bad + ([] if tree_hash(ws.home) == before else ["the refused rollback wrote something"])

    def goes_back(ws, tool, run_id) -> list:
        rc, out = ws.roll_back(tool, run_id)
        return [] if rc == 0 else [f"the rollback of {run_id}: exit {rc}, {out}"]

    def reported(ws, tool, rel) -> list:
        """The record has no owner now, and another run is told so."""
        ws.put(PERSON, record_of("Person", "person_id: person-a"))
        rc, out = ws.plain(tool, "--set-key", "org-a", PERSON)
        return [] if rc == 1 and half_done(record=rel) in out else [f"nobody's, and not reported: exit {rc}, {out}"]

    def put_back(rel, *portfolio, plant=None, verifying="", exits=0, said=put_back_by):
        """The put-back stands, so the first act is left alone. Once the put-back is rolled back
        the move is half done again, and then the first act goes back too."""
        def case(tool):
            ws, rels = Moving(tmp), (rel, ROLLUP) if rel == PROJ else (rel,)
            if plant:
                plant(ws)
            was = ws.places(*rels)
            bad = ws.stopped(tool, "--move-record", "org-b", rel, *portfolio)
            code, out, _seen = ws.moves(tool, "--move-record", "org-a", rel, verifying=verifying)
            first, back = [run_id for run_id, _intent, _events in ws.runs()]
            bad += [] if code == exits else [f"the put-back: exit {code}, {out}"]
            (ws.root / LOCK).unlink(missing_ok=True)            # an interrupted run leaves it
            bad += shut(ws, tool, first, said(back))
            text = (ws.root / rel).read_text()
            write(ws.root / rel, text.replace("Another line.\n", ""))
            bad += goes_back(ws, tool, back) + reported(ws, tool, rel) + goes_back(ws, tool, first)
            return bad + ws.is_at(*was, rels=rels)
        return case

    def last_line(ws):
        """A roll-up that names its portfolio last reads the same, byte for byte, once put back."""
        line, end = "portfolio_id: port-a\n", 'mitigation: "Sequence the two cutover windows one week apart"\n'
        ws.swap(ROLLUP, line, "")
        ws.swap(ROLLUP, end + "---\n", end + line + "---\n")

    def files_went_back(tool):
        """A put-back that failed its check and put its own files back does not stand."""
        ws = Moving(tmp)
        bad = ws.stopped(tool)
        code, out, _seen = ws.moves(tool, *PUT_BACK, verifying=f"SWAP({PORT_A!r}, '{KEY}: org-a', '{KEY}: org-b')")
        ws.swap(PORT_A, f"{KEY}: org-b", f"{KEY}: org-a")
        bad += [] if code == 1 and "2 restored" in out else [f"the put-back: exit {code}, {out}"]
        return bad + goes_back(ws, tool, ws.runs()[0][0]) + ws.is_at(*[("port-a", None)] * 2)

    def finished(tool):
        """While a second act stands, the first is not rolled back either."""
        ws = Moving(tmp)
        bad = ws.does(tool, *TO_B)
        first, second = [run_id for run_id, _intent, _events in ws.runs()]
        rc, out = ws.roll_back(tool, first)
        bad += [] if rc == 1 and out.endswith(f"run {second} moved this record later. Roll that run back first (--rollback {second})\n") else [
            f"the first act: exit {rc}, {out}"]
        return bad + goes_back(ws, tool, second) + reported(ws, tool, PROJ) + goes_back(ws, tool, first) + \
            ws.is_at(*[("port-a", None)] * 2)

    def of_another_record(tool):
        ws = Moving(tmp)
        ws.put(system, SYSTEM)
        bad = ws.does(tool, *TO_B) + ws.does(tool, "--move-record", "org-b", system)
        first, second, *_others = [run_id for run_id, _intent, _events in ws.runs()]
        return bad + goes_back(ws, tool, second) + goes_back(ws, tool, first) + ws.is_at(*[("port-a", None)] * 2)

    asked, on = "    stands = _later_act_stands(root, run_id, intent, events)\n    if stands:\n        ", ("--portfolio", "port-b")
    probed(a, tmp, {
        "a System": put_back(system, plant=lambda ws: ws.put(system, SYSTEM)), "a Portfolio": put_back(PORT_A),
        "a project": put_back(PROJ, *on), "its roll-up's last line": put_back(PROJ, *on, plant=last_line),
        "the put-back was interrupted": put_back(system, plant=lambda ws: ws.put(system, SYSTEM), exits=1, said=cut_short,
                                                 verifying="raise OSError('planted')"),
        "the put-back left its record": put_back(system, plant=lambda ws: ws.put(system, SYSTEM), exits=1, verifying=(
            f"(ROOT / {system!r}).write_text((ROOT / {system!r}).read_text() + 'Another line.\\n')")),
        "its files went back": files_went_back, "a second act": finished, "a later move of another record": of_another_record}, {
        "a first act is always rolled back": ("a System", asked + "res[", asked.replace("_later_act_stands(root, run_id, intent, events)", "None") + "res["),
        "the preview keeps quiet": ("a System", asked + "out.append(stands)\n", asked + "pass\n"),
        "an interrupted one is no matter": ("the put-back was interrupted", "        if not any(e[\"event\"] in TERMINAL_EVENTS for e in found):\n            return (",
                                            "        if False:\n            return ("),
        "one that left its record is none": ("the put-back left its record", "        if _in_place(found) or _left_its_record(found):\n", "        if _in_place(found):\n"),
        "one taken back still stands": ("a System", "        if _in_place(found) or _left_its_record(found):\n", "        if _took_hold(found):\n"),
        "one that failed stands": ("its files went back", "        if _in_place(found) or _left_its_record(found):\n", "        if True:\n"),
        "a second act is no matter": ("a second act", '        if move.get("record") != record:\n', '        if move.get("record") != record or move.get("act") == "register":\n'),
        "any record will do": ("a later move of another record", '        if move.get("record") != record:\n', '        if not move:\n')})


@arm
def org_move_rolled_back_last_first(tmp: Path, a: Arm):
    """An act of a move goes back only when no later act on that record stands. A record comes back
    to a state it had before, so its bytes alone cannot tell which act may go."""
    system = "_pmo/systems/sys-a.md"
    there, home = ("--move-record", "org-b", system), ("--move-record", "org-a", system)

    def in_order(*moves, tries):
        def case(tool):
            ws = Moving(tmp)
            ws.put(system, SYSTEM)
            was, bad = ws.places(system), []
            for move in moves:
                bad += ws.does(tool, *move)
            ids = [run_id for run_id, _intent, _events in ws.runs()]
            bad += [] if len(ids) == 2 * len(moves) else [f"{len(ids)} runs"]
            before, last = tree_hash(ws.home), ids[-1]
            for n in tries:
                rc, out = ws.roll_back(tool, ids[n])
                said = f"rollback refused: run {last} moved this record later. Roll that run back first (--rollback {last})\n"
                bad += [] if rc == 1 and out.endswith(said) else [f"act {n + 1} of {len(ids)}: exit {rc}, want {said!r}: {out}"]
            bad += [] if tree_hash(ws.home) == before else ["a refused rollback wrote something"]
            ws.put(PERSON, record_of("Person", "person_id: person-a"))
            for n in reversed(range(len(ids))):
                rc, out = ws.roll_back(tool, ids[n])
                bad += [] if rc == 0 else [f"last first, act {n + 1}: exit {rc}, {out}"]
                rc, out = ws.plain(tool, "--set-key", "org-a", PERSON)
                told = f"a move of {system} from " in out and " is half done (run " in out
                bad += [] if (rc, told) == ((1, True) if n % 2 else (0, False)) else [f"after act {n + 1} went back: exit {rc}, {out}"]
            return bad + ws.is_at(*was, rels=[system])
        return case
    probed(a, tmp, {"there and home": in_order(there, home, tries=(0, 1, 2)),
                    "there, home and there": in_order(there, home, there, tries=(1, 3, 0))}, {
        "only a put-back counts": ("there and home", '        if move.get("record") != record:\n',
                                   '        if move.get("record") != record or (move.get("act"), move.get("first_run")) != ("return", run_id):\n'),
        "only the next act counts": ("there, home and there", "    for later, found in reversed(runs[here + 1:]):\n",
                                     "    for later, found in runs[here + 1:here + 2]:\n")})


@arm
def org_move_left_then_taken_back(tmp: Path, a: Arm):
    """The second act or the put-back failed its check and left its record, which another writer
    had changed by then. The record has an owner again, so other runs go through. Once that act is
    rolled back the move is half done again, and the runs since are no proof that it had ended."""
    system, other = "_pmo/systems/sys-a.md", "_pmo/people/person-b.md"

    def left(tool, rel, to) -> tuple:
        """The move of `rel`, stopped between its acts, then ended by an act that leaves the
        record, and another run after it: (the folder, what is wrong, where the record was)."""
        ws = Moving(tmp)
        ws.put(system, SYSTEM)
        ws.put(PERSON, record_of("Person", "person_id: person-a"))
        ws.put(other, record_of("Person", "person_id: person-b"))
        was = ws.places(rel)
        bad = ws.stopped(tool, "--move-record", "org-b", rel, *(TO_B[3:] if rel == PROJ else ()))
        code, out, _seen = ws.moves(tool, "--move-record", to, rel, verifying=(
            f"(ROOT / {rel!r}).write_text((ROOT / {rel!r}).read_text() + 'Another line.\\n')"))
        bad += [] if code == 1 and f"left as found: {rel})" in out else [f"the act to {to}: exit {code}, {out}"]
        return ws, bad + ws.keyed(tool, "--set-key", "org-a", PERSON), was

    def taken_back(rel, to):
        def case(tool):
            ws, bad, was = left(tool, rel, to)
            first, second = [run_id for run_id, intent, _events in ws.runs() if intent.get("move")]
            ws.swap(rel, "Another line.\n", "")
            rc, out = ws.roll_back(tool, second)
            bad += [] if rc == 0 else [f"the rollback of the act to {to}: exit {rc}, {out}"]
            rc, out = ws.plain(tool, "--set-key", "org-a", other)
            bad += [] if rc == 1 and half_done(record=rel) in out else [f"nobody's, and not reported: exit {rc}, {out}"]
            rc, out = ws.roll_back(tool, first)
            bad += [] if rc == 0 else [f"the rollback of the first act: exit {rc}, {out}"]
            return bad + ws.is_at(*was, rels=[rel])
        return case

    def not_taken_back(tool):
        """While that act stands the move has ended, wherever the operator takes the record later."""
        ws, bad, _was = left(tool, system, "org-b")
        (ws.root / system).unlink()
        return bad + ws.keyed(tool, "--set-key", "org-a", other)

    kinds, ends = {"a System": system, "a project": PROJ, "a Portfolio": PORT_A}, {"finished": "org-b", "put back": "org-a"}
    stood = "len(before) < len(events) and (_took_hold(before) or _left_its_record(before))\n"
    probed(a, tmp, {**{f"{kind}, {end}": taken_back(rel, to) for kind, rel in kinds.items() for end, to in ends.items()},
                    "it stands": not_taken_back}, {
        **{f"one that left its record is forgotten: {kind}, {end}": (
            f"{kind}, {end}", stood, "len(before) < len(events) and _took_hold(before)\n")
           for kind, end in (("a System", "finished"), ("a project", "put back"), ("a Portfolio", "finished"))},
        "one that stands is no end": ("it stands", stood, "_took_hold(before) or _left_its_record(before)\n")})


# For ask(), after COMMAND_LINE. KILLED(n, *action) applies the action in a process of its own,
# which dies just before its write `n`, as a kill does: nothing is cleaned up. Its exit is 9, or
# 0 when there are fewer writes. FOLLOWED(*action) gives the command, does what the answer says
# to do, and gives it again until it is through: the first answer, and what happened on the way.
KILLS = """
import os, re, shutil
def KILLED(n, *action):
    pid = os.fork()
    if pid == 0:
        left, code = [n], 1
        def counted(owner, name):
            real = getattr(owner, name)
            def write(*args, **kw):
                left[0] -= 1
                if left[0] == 0:
                    os._exit(9)
                return real(*args, **kw)
            setattr(owner, name, write)
        try:
            for owner, name in ((H, '_take_lock'), (H, '_append'), (shutil, 'copy2'), (os, 'replace'), (H, '_release_lock')):
                counted(owner, name)
            APPLIED(*action)
            code = 0
        finally:
            os._exit(code)
    return os.waitpid(pid, 0)[1] >> 8
def FOLLOWED(*action):
    said, way = None, []
    for _ in range(4):
        code, text = APPLIED(*action)
        said = said or text
        if code == 0:
            return said, way + ['through']
        held = re.search(r'is held \\(.*"run_id": "([^"]+)"', text)
        cut = re.search(r'delete _config/.migration-harness.lock if it is there, .*--rollback ([^ )]+)', text)
        if not (held or cut):
            return said, way + ['refused']
        way.append('a run holds the lock' if held else 'a run was interrupted')
        if (ROOT / '_config/.migration-harness.lock').exists():
            (ROOT / '_config/.migration-harness.lock').unlink()
        code, text = APPLIED('--rollback', (held or cut).group(1))
        way.append('rolled back' if code == 0 else 'nothing to roll back' if 'no run ' in text else text)
    return said, way
"""


@arm
def org_move_every_stop(tmp: Path, a: Arm):
    """A move is killed just before each of its 20 writes, ten to an act: the lock, the intent,
    for each of its two files the copy, the new text and the journal line, the verified line, the
    unlock. The same command then says what to do, and doing that ends the move."""
    cut = ["a run was interrupted", "rolled back", "through"]
    early = {1: ["through"], 2: ["a run holds the lock", "nothing to roll back", "through"], **dict.fromkeys(range(3, 10), cut),
             10: ["a run holds the lock", "rolled back", "through"]}
    ways = {**early, **{n + 10: way for n, way in early.items()}, 20: ["refused"]}      # at 20 the move is done
    there = (f"{PROJ}: it already belongs to org-b through port-b; a change of portfolio inside one organization is an edit of "
             "portfolio_id, not a move: refused")

    def cut_short(run_id, what) -> str:
        return (f"run {run_id}, {what} from org-a to org-b, was interrupted, or is still running. Once no run is in progress, delete "
                f"{LOCK} if it is there, roll that run back (--rollback {run_id}), then give this command again "
                "(docs/organizations.md § Changing live data safely, One run at a time): refused")

    def stopped_at(*stops):
        def case(tool):
            bad = []
            for n in stops:
                ws = Moving(tmp)
                got = ws.ask(tool, COMMAND_LINE + KILLS + f"""
out['killed'] = KILLED({n}, *{TO_B!r})
out['said'], out['way'] = FOLLOWED(*{TO_B!r})
out['open'] = H.open_move(ROOT) is not None
""")
                stops_, want = re.findall(r"^STOP: (.*)$", got["said"], flags=re.M), [there] if n == 20 else []
                if ways[n] is cut:
                    want = [f"{PROJ}: {cut_short(ws.runs()[n > 10][0], f'act {1 + (n > 10)} of its move')}"]
                bad += [] if stops_ == want else [f"stop {n} says {stops_}, want {want}"]
                bad += [] if got["way"] == ways[n] else [f"stop {n} goes {got['way']}, want {ways[n]}"]
                bad += [f"stop {n}: {p}" for p in ws.is_at(("port-b", None), ("port-b", None))]
                bad += [] if got["killed"] == 9 and not got["open"] else [f"stop {n}: exit {got['killed']}, open {got['open']}"]
            return bad
        return case

    def twenty(tool):
        got = Moving(tmp).ask(tool, COMMAND_LINE + KILLS + f"out['killed'] = KILLED(21, *{TO_B!r})")
        return [] if got["killed"] == 0 else ["a move has more than 20 writes, and a stop has no case"]

    def a_put_back(tool):
        """The put-back of a move, killed once its first file is written."""
        ws = Moving(tmp)
        bad = ws.stopped(tool)
        got = ws.ask(tool, COMMAND_LINE + KILLS + f"""
out['killed'] = KILLED(5, *{PUT_BACK!r})
out['said'], out['way'] = FOLLOWED(*{PUT_BACK!r})
""")
        want = f"STOP: {PROJ}: {cut_short(ws.runs()[1][0], 'the put-back of its move')}\n"
        ok = got["killed"] == 9 and want in got["said"] and got["way"] == cut
        return bad + ([] if ok else [f"{got}, want {want!r}"]) + ws.is_at(("port-a", None), ("port-a", None))

    def a_member(tool):
        """A Portfolio's move is killed, its lock deleted by hand: its project has no owner either."""
        ws = Moving(tmp)
        got = ws.ask(tool, COMMAND_LINE + KILLS + f"""
out['killed'] = KILLED(5, '--move-record', 'org-b', {PORT_A!r})
(ROOT / {LOCK!r}).unlink()
out['said'], out['way'] = FOLLOWED(*{TO_B!r})
""")
        want = f"STOP: {PROJ}: {cut_short(ws.runs()[0][0], f'act 1 of the move of {PORT_A}')}\n"
        ok = got["killed"] == 9 and want in got["said"] and got["way"] == cut
        return ([] if ok else [f"{got}, want {want!r}"]) + ws.is_at(("port-b", None), ("port-b", None))

    def another_reason(*killed):
        def case(tool):
            """A record nobody owns is told to be placed, whatever other run was interrupted."""
            ws = Moving(tmp)
            ws.put(PERSON, record_of("Person", "person_id: person-a"))
            ws.put("_pmo/systems/sys-a.md", record_of("System", "system_id: sys-a"))
            got = ws.ask(tool, COMMAND_LINE + KILLS + f"out['killed'] = KILLED(4, *{killed!r})")
            bad = [] if got["killed"] == 9 else [f"the other run was not killed: {got}"]
            return bad + ws.refuses(tool, "_pmo/systems/sys-a.md: it belongs to no organization, so there is nothing to move; place it first "
                                    "(docs/organizations.md § Changing live data safely): refused", "--move-record", "org-b", "_pmo/systems/sys-a.md")
        return case

    probed(a, tmp, {
        "stops 1 to 5": stopped_at(1, 2, 3, 4, 5), "stops 6 to 10": stopped_at(6, 7, 8, 9, 10),
        "stops 11 to 15": stopped_at(11, 12, 13, 14, 15), "stops 16 to 20": stopped_at(16, 17, 18, 19, 20),
        "there is no other": twenty, "a put-back": a_put_back, "a portfolio's project": a_member,
        "beside a move of another": another_reason(*TO_B), "beside a key run": another_reason("--set-key", "org-a", PERSON)}, {
        "a preview does not look": ("stops 6 to 10", "        if cut:\n            return [cut]\n", ""),
        "a second act is left out": ("stops 16 to 20", '"register": "act 2"}.get(move["act"], "the put-back")', '"register": "act 1"}.get(move["act"], "the put-back")'),
        "a Portfolio's own move only": ("a portfolio's project", ' and record not in move.get("members", ()):\n', ":\n"),
        "any interrupted move will do": ("beside a move of another", '        if record != move.get("record") and record not in',
                                         '        if move == {} and record not in'),
        "any interrupted run will do": ("beside a key run", '            continue\n        act = {"deregister"',
                                       '            return f"{record}: run {run_id} was interrupted: refused"\n        act = {"deregister"')})


@arm
def org_move_refused_unless_both_active(tmp: Path, a: Arm):
    def refused(oid, state, way):
        def case(tool):
            ws = Moving(tmp)
            ws.by_hand(oid, state)
            want = f"{PROJ}: organization {oid} is {state}, not active, so nothing can be moved {way} it: refused"
            bad, before = ws.refuses(tool, want, *TO_B), ws.hashes()
            _rc, out = ws.run(tool, *TO_B, store=False)
            rc, out = ws.run(tool, *TO_B, "--apply", "--plan", digest_of(out), store=False)
            return bad + ([] if rc == 1 and want in out and ws.hashes() == before and not ws.runs() else [f"applied: exit {rc}, {out}"])
        return case

    def finish(tool):
        ws = Moving(tmp)
        bad = ws.stopped(tool)
        ws.by_hand("org-b", "closed")
        rc, out = ws.run(tool, *FINISH, store=False)
        want = f"STOP: {PROJ}: organization org-b is closed, not active, so nothing can be moved into it: refused"
        return bad + ([] if rc == 1 and want in out else [f"a finish: exit {rc}, {out}"])

    probed(a, tmp, {
        "both active": lambda tool: Moving(tmp).does(tool, *TO_B),
        "the old one closed": refused("org-a", "closed", "out of"), "the old one archived": refused("org-a", "archived", "out of"),
        "the new one closed": refused("org-b", "closed", "into"), "the new one archived": refused("org-b", "archived", "into"),
        "the new one closed since": finish}, {
        "the old one is not asked": ("the old one closed", '    refuse(facts.not_active(source, "out of"))\n', ""),
        "the new one is not asked": ("the new one archived", ' bad or self.not_active(organization_id, "into")\n', " bad\n")})


@arm
def org_move_outputs_follow(tmp: Path, a: Arm):
    def bodies(ws) -> dict:
        """Which of the two projects each composed body has a row for, or either stream names."""
        found = {}
        for flag, name in (("--portfolio", "port-a"), ("--organization", "org-a"), ("--portfolio", "port-b"), ("--organization", "org-b")):
            rc, text, said = ws.other(COMPOSER, flag, name, "--as-of", "2026-07-16", roots=1)
            found[name] = (rc, *(p for p in ("proj-a", "proj-c") if re.search(rf"^\| {p} \|", text, re.M)),
                           *(f"{p} is named" for p in ("proj-a", "proj-c") if p in text + said and not re.search(rf"^\| {p} \|", text, re.M)))
        return found

    def follow(tool):
        ws = Moving(tmp)
        ws.project("proj-c", "portfolio_id: port-a", rollup="port-a")
        bad = []
        for when, old, new in (("before", ("proj-a", "proj-c"), ()), ("after", ("proj-c",), ("proj-a",))):
            want = {"port-a": (0, *old), "org-a": (0, *old), "port-b": (0, *new), "org-b": (0, *new)}
            got = bodies(ws)
            if got != want:
                bad.append(f"{when} the move: {got}, want {want}")
            if when == "before":
                bad += ws.does(tool, *TO_B)
        return bad

    probed(a, tmp, {"both portfolios composed": follow}, {
        "the roll-up's copy stays": ("both portfolios composed", "then = [(path, PORTFOLIO_ID, portfolio) for path in [record, *rollups]]",
                                     "then = [(path, PORTFOLIO_ID, portfolio) for path in [record]]")})


@arm
def org_move_one_active_portfolio(tmp: Path, a: Arm):
    loose, retired = "proj-c/PROJECT.md", ("lifecycle_state: active", "lifecycle_state: archived")

    def one_active(*lines):
        """port-a is the only active portfolio, and proj-c names none."""
        ws = Moving(tmp)
        ws.swap(PORT_B, *retired)
        ws.project("proj-c", *lines)
        return ws

    def refused(want, *action, ws=one_active):
        return lambda tool: ws().refuses(tool, want, *action)

    def whole_portfolio(tool):
        ws = one_active()
        bad = ws.refuses(tool, f"{loose}: it names no portfolio, and belongs to port-a only because port-a is the only active one. "
                               "Write portfolio_id: port-a in it and in its rollup, and it moves with port-a. To keep it, give org-a "
                               "another active portfolio and name that one: refused", "--move-record", "org-b", PORT_A)
        ws.add(loose, "portfolio_id: port-a")
        bad += ws.does(tool, "--move-record", "org-b", PORT_A)
        return bad + [f"{rel} is {ws.owner(rel)}" for rel in (PORT_A, PROJ, loose) if ws.owner(rel) != ("resolved", "org-b")]

    def no_portfolio(tool):
        """With no active portfolio in the install, the project's own key places it."""
        ws = Moving(tmp)
        for rel in (PORT_A, PORT_B):
            ws.swap(rel, *retired)
        bad = ws.does(tool, *FINISH) + ws.is_at((None, "org-b"), (None, None))
        return bad + ([] if ws.owner(PROJ) == ("resolved", "org-b") else [f"{PROJ} is {ws.owner(PROJ)}"])

    unnamed = (f"{loose}: it names no portfolio, so it belongs to org-a through port-a, the only active one; its own owner_org_id "
               "is not read. First write portfolio_id: port-a in it. Then create and key an active portfolio of org-b, and move "
               "it with --portfolio: refused")
    alone = f"{PROJ}: name an active portfolio of org-b with --portfolio. "
    to_c = ("--move-record", "org-b", loose)
    probed(a, tmp, {
        "it names none": refused(unnamed, *to_c, "--portfolio", "port-b"),
        "it names none and carries a key": refused(unnamed, *to_c, ws=lambda: one_active("owner_org_id: org-b")),
        "a key alone, one active": refused(alone + "A key alone would change nothing: port-a is the only active portfolio, and a "
                                           "project that names none belongs to it: refused", *FINISH),
        "a key alone, two active": refused(alone + "With a key alone the project would be in no composed file: refused", *FINISH,
                                           ws=lambda: Moving(tmp)),
        "an archived portfolio": refused(f"{PROJ}: portfolio port-b is archived, not active: refused", *TO_B),
        "a member by default": whole_portfolio, "none active": no_portfolio}, {
        "the project's own key is its organization": ("it names none and carries a key", "        return res.organization_id, None\n",
                                                      "        return _text(self.scalars(record), KEY) or res.organization_id, None\n"),
        "--portfolio may be left out": ("a key alone, one active", "            if not self.active:\n                return None\n",
                                        "            if True:\n                return None\n"),
        "a default member goes along": ("a member by default", "        if not _text(scalars, PORTFOLIO_ID):\n            stops.append(",
                                        "        if False:\n            stops.append(")})


def record_of(kind: str, *lines: str) -> str:
    return "\n".join(["---", *([f"entity_type: {kind}"] if kind else []), *lines, "---", "# A record", ""])


ORG_A = "owner_org_id: org-a"
SYSTEM = record_of("System", "system_id: sys-a", ORG_A)
VENDOR = record_of("Vendor", "vendor_id: ven-a", ORG_A)
PAGE = record_of("", "title: Terms", ORG_A)


@arm
def org_move_kinds(tmp: Path, a: Arm):
    def moves(rel, text=None, also=()):
        def case(tool):
            ws = Moving(tmp)
            if text:
                ws.put(rel, text)
            before = ws.places(rel, PROJ, ROLLUP)
            code, out, seen = ws.moves(tool, "--move-record", "org-b", rel, between=f"seen.append(CLASS({rel!r}))")
            bad = [] if code == 0 and seen == ["unassigned"] else [f"exit {code}, between the acts {seen}: {out}"]
            bad += ws.is_at((before[0][0], "org-b"), *before[1:], rels=(rel, PROJ, ROLLUP))
            return bad + [f"{r} is {ws.owner(r)}" for r in (rel, *also) if ws.owner(r) != ("resolved", "org-b")]
        return case

    def refused(rel, want, text=None, plant=None):
        def case(tool):
            ws = Moving(tmp)
            if text:
                ws.put(rel, text)
            if plant:
                plant(ws)
            return ws.refuses(tool, f"{rel}: {want}: refused", "--move-record", "org-b", rel)
        return case

    lies = "it lies in a project's folder, so it belongs to that project's organization. "
    follows = "it follows the record it names "

    def by_a_plan(tool):
        """A plan's anchor lines are admitted as the move the records give, and as nothing else."""
        got = Moving(tmp).ask(tool, f"""
move = H.build_move_plan(ROOT, {PROJ!r}, 'org-b', workspace_root=WS, portfolio='port-b')
plain = H.dataclasses.replace(move, move=None, effects=(), workspace_root=None)
one = H.dataclasses.replace(move.acts[0], changes=move.acts[0].changes[:1])
key = H.Act('t', (H.Change({PROJ!r}, 'set', 'owner_org_id', 'org-a', 'owner-key', 't'),))
for name, plan in (('the move', move), ('no descriptor', plain),
                   ('another producer', H.dataclasses.replace(move, producer='add-organization.py')),
                   ('a line left out', H.dataclasses.replace(move, acts=(one,))),
                   ('an effect left out', H.dataclasses.replace(move, effects=move.effects[1:])),
                   ('another descriptor', H.dataclasses.replace(move, move=H.dataclasses.replace(move.move, was=()))),
                   ('another class', H.dataclasses.replace(move, acts=move.acts + (key,)))):
    out[name] = list(H.admit(plan).stops)
""")
        another = f"{PROJ}: the planned lines are not the move the records give; preview again: refused"
        want = {"the move": [], "a line left out": [another], "an effect left out": [another], "another descriptor": [another],
                "another producer": [f"{PROJ}: producer 'add-organization.py' is not migration-harness.py: refused"]}
        said = {"no descriptor": "anchor (CW-8) is written only by a move: refused",
                "another class": "a move carries no create, no note, no tracker line and no change of another class: refused"}
        bad = [f"{name}: {got[name]}, want {want[name]}" for name in want if got[name] != want[name]]
        return bad + [f"{name}: {got[name]}, want {words!r}" for name, words in said.items() if not any(words in s for s in got[name])]

    probed(a, tmp, {
        "a Portfolio": moves(PORT_A, also=(PROJ, ROLLUP)), "a System": moves("_pmo/systems/sys-a.md", SYSTEM),
        "a Vendor": moves("_pmo/vendors/ven-a.md", VENDOR), "a shared page": moves("_pmo/terms.md", PAGE),
        "a Person": refused(PERSON, "a Person is one organization's record of a human and does not move; write that human's own "
                                    "record for org-b", record_of("Person", "person_id: person-a", ORG_A)),
        "a Program": refused("_config/prog-a.md", "a Program belongs to its Portfolio's organization; move the Portfolio port-a",
                             record_of("Program", "program_id: prog-a", "portfolio_id: port-a")),
        "a dependency": refused("_config/dep-a.md", follows + "(proj-a)", record_of("Cross-Project Dependency", "from_entity_ref: proj-a")),
        "a conflict": refused("_config/con-a.md", follows + "(person-a)", record_of("Cross-Project Resource Conflict", "person_id: person-a")),
        "an initiative": refused("_pmo/initiatives/init-a.md", "an initiative belongs to no organization", record_of("Strategic Initiative")),
        "an Organization": refused("_config/org-a.md", "an Organization record is an organization; it is not owned by one"),
        "a neutral page": refused("_pmo/terms.md", "it is neutral: no organization owns it, so there is nothing to move",
                                  PAGE.replace("org-a", "neutral")),
        "nobody's": refused("_pmo/systems/sys-a.md", "it belongs to no organization, so there is nothing to move; place it first "
                            "(docs/organizations.md § Changing live data safely)", record_of("System", "system_id: sys-a")),
        "something else": refused("notes.md", "not a record this verb moves (a Portfolio, a Project, a System, a Vendor or a shared page)", PAGE),
        "a System in a project": refused("proj-a/notes/sys-a.md", f"{lies}Move the file to _pmo/systems/ first, or move the project ({PROJ})", SYSTEM),
        "a Vendor in a project": refused("proj-a/ven-a.md", f"{lies}Move the file to _pmo/vendors/ first, or move the project ({PROJ})", VENDOR),
        "a page in a project": refused("_pmo/team/terms.md", f"{lies}Move the page out of that folder first, to a place under _pmo/, "
                                       "or move the project (_pmo/team/PROJECT.md)", PAGE, lambda ws: ws.project("_pmo/team", "portfolio_id: port-a")),
        "a file of a project": refused("proj-a/plan.md", f"it belongs to its project's organization; move {PROJ}", PAGE),
        "by a plan": by_a_plan}, {
        "the type is judged before the place": ("a System in a project", "        elif self.own_project(record):\n",
                                                "        elif et not in ('System', 'Vendor') and self.own_project(record):\n"),
        "a Person moves": ("a Person", "        elif et in MOVE_REFUSALS:\n", "        elif et in MOVE_REFUSALS and et != 'Person':\n"),
        "a neutral page is moved": ("a neutral page", "            if _text(scalars, KEY) == NEUTRAL:\n", "            if False:\n"),
        "a plan needs no descriptor": ("by a plan", 'if c.write_class == "anchor" and plan.move is None:\n', "if False:\n"),
        "the lines are not derived again": ("by a plan", "    if not stops and (again, acts, effects) != (move, plan.acts, plan.effects):\n",
                                            "    if False:\n"),
        "the descriptor is not compared": ("by a plan", "(again, acts, effects) != (move, plan.acts, plan.effects)",
                                           "(acts, effects) != (plan.acts, plan.effects)"),
        "any producer moves": ("by a plan", "    if plan.producer != PRODUCER:\n        return [f\"{move.record}: producer",
                               "    if False:\n        return [f\"{move.record}: producer")})


@arm
def org_move_refusals(tmp: Path, a: Arm):
    """Each refusal says its own reason. org_move_kinds, org_move_one_active_portfolio and
    org_move_refused_unless_both_active hold the ones of their own subject."""
    def refused(want, *action, plant=None, then=None, **kw):
        """One stop, and nothing written; `then` is what its remedy does, after which the same
        command is admitted."""
        def case(tool):
            ws = Moving(tmp, **kw)
            if plant:
                plant(ws)
            bad = ws.refuses(tool, f"{want}: refused", *action)
            if then:
                then(ws)
                rc, out = ws.run(tool, *action, store=False)
                bad += [] if rc == 0 else [f"after its remedy: exit {rc}, {out}"]
            return bad
        return case

    def usage(want, *args):
        def case(tool):
            ws = Moving(tmp)
            tree = tree_hash(ws.home)
            given = [str({"WS": ws.ws, "STORE": ws.store}.get(x, x)) for x in args]
            proc = subprocess.run([sys.executable, str(tool), "--root", str(ws.root), *given], env=ws.env(),
                                  capture_output=True, text=True, cwd=str(ws.home), timeout=300)
            ok = proc.returncode == 2 and proc.stdout == "" and want in proc.stderr and tree_hash(ws.home) == tree
            return [] if ok else [f"exit {proc.returncode}, {proc.stdout}{proc.stderr}"]
        return case

    def superseded(ws):
        ws.edit("org-b", "relationship:", "supersedes: org-b-old\nrelationship:")
        ws.put("_config/org-b-old.md", _org("org-b-old", "closed", "client", "Example Client former", f"end_date: {ENDED}\n"))

    def linked(ws):
        (ws.root / "other-name").symlink_to(ws.root / "proj-a", target_is_directory=True)

    def port_c(*lines, state="active"):
        return lambda ws: ws.put("_config/port-c.md", record_of("Portfolio", "portfolio_id: port-c", f"lifecycle_state: {state}", *lines))

    def twice(ws):
        ws.put("_config/port-a/second-record.md", (ws.root / PORT_A).read_text())

    def third_organization(ws):
        ws.put("_config/org-c.md", _org("org-c", "active", "client", "Example Partner"))
        port_c("owner_org_id: org-c")(ws)

    def another_portfolio(tool):
        ws = Moving(tmp)
        bad = ws.stopped(tool)
        return bad + ws.refuses(tool, f"{PROJ}: this move is half done and names its portfolio already; leave --portfolio out: "
                                "refused", *FINISH, "--portfolio", "port-c")

    # One folder name in its two Unicode forms, which print alike.
    one, two = "proj-\u00e9/PROJECT.md", "proj-e\u0301/PROJECT.md"

    def form(listed, typed, half=False):
        """The folder lists the project under `listed` and the command names it by `typed`, where
        the file system may find it all the same. `half`: at the finish of a half-done move."""
        def case(tool):
            ws = Moving(tmp)
            (ws.root / "proj-a").rename(ws.root / listed.split("/")[0])
            if listed.split("/")[0] not in os.listdir(ws.root):
                raise AssertionError(f"the folder does not list {ascii(listed)}")
            alike = " (it looks the same, in another Unicode form: copy it from here)" if typed[0] == listed[0] else ""
            said, bad = [f"{typed}: name it by its own path, {listed}{alike}: refused"], []
            join = ("--portfolio", "port-b")
            if half:
                code, out, _seen = ws.moves(tool, "--move-record", "org-b", listed, *join, between=STOPPED)
                bad += [] if code == 1 and HALF in out else [f"left half done: exit {code}, {out}"]
                said.append(f"a move of {listed} from org-a to org-b is half done (run {ws.runs()[0][0]}); finish it or put it back first: refused")
            before = ws.hashes()
            for action in (("org-b", typed), ("org-a", typed)) if half else (("org-b", typed, *join),):
                got = stops(ws, tool, "--move-record", *action)
                bad += [] if got == said else [f"{ascii(action)} stops with {ascii(got)}, want {ascii(said)}"]
            bad += [] if ws.hashes() == before else ["it wrote"]
            bad += ws.does(tool, "--move-record", "org-b", listed, *(() if half else join))
            return bad + ws.is_at(("port-b", None), rels=(listed,))
        return case

    # Files do not move with a key.
    away = "a place under the projects folder that no organization owns, then preview again"

    def at_home(*action):
        def case(tool):
            """A project in the old organization's home: its files are listed, until the folder is moved."""
            ws = Moving(tmp)
            (ws.root / "org-a-home").mkdir()
            (ws.root / "proj-a").rename(ws.root / "org-a-home/proj-a")
            bad = ws.refuses(tool, "org-a-home/proj-a/ is inside a folder org-a owns, and files do not move with a key. Move the "
                                   f"folder to {away}. Still there: 2 file(s): refused", *action)
            rc, out = ws.run(tool, *action, store=False)
            bad += [f"{rel} is not listed: {out}" for rel in (PROJ, ROLLUP)
                    if f"effect (old-home): org-a-home/{rel} is still in a folder org-a owns\n" not in out]
            (ws.root / "org-a-home/proj-a").rename(ws.root / "proj-a")
            rc, out = ws.run(tool, *(x.replace("org-a-home/", "") for x in action), store=False)
            return bad + ([] if rc == 0 else [f"after the folder is moved: exit {rc}, {out}"])
        return case

    def a_file_at_home(ws):
        ws.put("org-a-home/sys-a.md", SYSTEM)

    # The owner key of each file that moves.
    clears = "--clear-key"

    def keyed(rel):
        return f"{rel}: its owner_org_id names org-a, and its folder will be org-b's; "

    def stops(ws, tool, *action) -> list:
        return re.findall(r"^STOP: (.*)$", ws.run(tool, *action, store=False)[1], flags=re.M)

    def every_file(tool):
        """Every kind of file that carries a key, each with the remedy that works for it."""
        ws = Moving(tmp)
        ws.put("proj-a/notes.md", PAGE)
        ws.put("proj-a/a plan.md", PAGE)
        ws.put("proj-a/notes.txt", PAGE)
        ws.put("proj-a/budget.xlsx", "synthetic\n")
        ws.put("proj-a/budget.xlsx.meta.yml", f"title: Budget\n{ORG_A}\n")
        ws.put("proj-a/person-a.md", record_of("Person", "person_id: person-a", ORG_A))
        ws.put("proj-a/01-Governance/raid.md", record_of("RAID Item", "project_id: proj-a", ORG_A))
        ws.put("proj-a/all.md", PAGE.replace("org-a", "neutral"))
        ws.put("proj-a/nobody.md", PAGE.replace("org-a", "org-z"))
        ws.put("proj-a/new.md", PAGE.replace("org-a", "org-b"))
        ws.project("proj-a/sub", "portfolio_id: port-a")
        ws.put("proj-a/sub/notes.md", PAGE)
        tail = ", and its folder will be org-b's; "
        want = {keyed("proj-a/notes.md") + f"clear it first ({clears} proj-a/notes.md): refused",
                keyed("proj-a/a plan.md") + f"clear it first ({clears} 'proj-a/a plan.md'): refused",
                keyed("proj-a/notes.txt") + f"clear it first ({clears} proj-a/notes.txt): refused",
                keyed("proj-a/01-Governance/raid.md") + f"clear it first ({clears} proj-a/01-Governance/raid.md): refused",
                keyed("proj-a/budget.xlsx.meta.yml") + "remove that line by hand, in your own editor: refused",
                keyed("proj-a/person-a.md") + "move it to _pmo/people/ first: refused",
                f"proj-a/all.md: its owner_org_id is neutral{tail}clear it first ({clears} proj-a/all.md): refused",
                f"proj-a/nobody.md: its owner_org_id names no organization{tail}clear it first ({clears} proj-a/nobody.md): refused",
                f"one command clears them: {clears} proj-a/01-Governance/raid.md 'proj-a/a plan.md' proj-a/all.md proj-a/nobody.md "
                "proj-a/notes.md proj-a/notes.txt"}
        got = set(stops(ws, tool, *TO_B))
        if got != want:
            return [f"not wanted: {sorted(got - want)}; missing: {sorted(want - got)}"]
        # Each printed remedy, then the same preview.
        together = next(s for s in got if s.startswith("one command"))
        bad = ws.keyed(tool, *shlex.split(together.split(": ", 1)[1]))
        ws.swap("proj-a/budget.xlsx.meta.yml", ORG_A + "\n", "")
        (ws.root / "_pmo/people").mkdir(parents=True)
        (ws.root / "proj-a/person-a.md").rename(ws.root / PERSON)
        rc, out = ws.run(tool, *TO_B, store=False)
        return bad + ([] if rc == 0 else [f"after the remedies: exit {rc}, {out}"])

    def with_a_portfolio(tool):
        """A Portfolio's Program and the files its own folder places are read too; a file there
        with a type of its own is not."""
        ws = Moving(tmp)
        move = ("--move-record", "org-b", PORT_A)
        ws.put("_config/prog-a.md", record_of("Program", "program_id: prog-a", "portfolio_id: port-a", ORG_A))
        ws.put("_config/port-a/charter.md", PAGE)
        ws.put("_config/port-a/other.md", record_of("Portfolio Note", "portfolio_id: port-b", ORG_A))
        ws.put("proj-a/notes.md", PAGE)
        got = {s.split(": ")[0] for s in stops(ws, tool, *move) if not s.startswith("one command")}
        want = {"_config/prog-a.md", "_config/port-a/charter.md", "proj-a/notes.md"}
        return [] if got == want else [f"refused {sorted(got)}, want {sorted(want)}"]

    def at_a_finish(tool):
        ws = Moving(tmp)
        bad = ws.stopped(tool)
        ws.put("proj-a/notes.md", PAGE)
        bad += ws.refuses(tool, keyed("proj-a/notes.md") + f"put the move back first (--move-record org-a {PROJ}), then clear it "
                                f"({clears} proj-a/notes.md), and move it again, or remove that line by hand, in your own editor: "
                                "refused", *FINISH)
        rc, out = ws.run(tool, *PUT_BACK, store=False)
        return bad + ([] if rc == 0 else [f"the put-back: exit {rc}, {out}"])

    def shut(tool):
        ws = Moving(tmp)
        ws.put("proj-a/notes.md", PAGE)
        ws.put("proj-a/closed/x.md", PAGE)
        paths = [ws.root / "proj-a/notes.md", ws.root / "proj-a/closed"]
        for path in paths:
            path.chmod(0)
        try:
            if any(os.access(path, os.R_OK) for path in paths):
                return []               # root: the plant does not bite
            got = stops(ws, tool, *TO_B)
        finally:
            paths[0].chmod(0o600)
            paths[1].chmod(0o700)
        want = [f"{rel}: it can't be opened, so its owner key can't be checked; make it readable, or take it out: refused"
                for rel in ("proj-a/closed", "proj-a/notes.md")]
        return [] if got == want else [f"stops {got}, want {want}"]

    portfolio_a, space = ("--move-record", "org-b", PORT_A), ("--workspace-root", "WS")
    clear_it = "carries its own owner_org_id, which would decide its organization between the two acts; clear it first (--clear-key, or by hand when it names another organization)"
    own_folder = (f"proj-a/office/ is a folder org-a owns inside proj-a/, and files do not move with a key. Move it to {away}")
    probed(a, tmp, {
        "no id": refused(f"{PROJ}: 'Org B' is not an organization id", "--move-record", "Org B", PROJ),
        "neutral": refused(f"{PROJ}: 'neutral' is no organization, and a move needs one", "--move-record", "neutral", PROJ),
        "an unknown one": refused(f"{PROJ}: 'org-z' resolves to no Organization", "--move-record", "org-z", PROJ),
        "a superseded one": refused(f"{PROJ}: organization org-b-old is superseded: name its chain head, org-b",
                                    "--move-record", "org-b-old", *TO_B[2:], plant=superseded),
        "one organization": refused(f"{PROJ}: a move needs two organizations, and this install has 1", *TO_B, organizations=("org-a",)),
        "no such record": refused("proj-z/PROJECT.md: no such record", "--move-record", "org-b", "proj-z/PROJECT.md"),
        "by a link": refused(f"other-name/PROJECT.md: name it by its own path, {PROJ}", "--move-record", "org-b",
                             "other-name/PROJECT.md", "--portfolio", "port-b", plant=linked),
        "in the other Unicode form": form(one, two), "in the one form": form(two, one),
        "in another letter case": form(PROJ, PROJ.replace("proj", "Proj")),
        "in another form and case": form(one, two.replace("proj", "Proj").replace("e\u0301", "E\u0301")),
        "a finish in the other form": form(one, two, half=True),
        "where it is": refused(f"{PROJ}: it already belongs to org-a through port-a", *PUT_BACK),
        "another portfolio of its own": refused(f"{PROJ}: it already belongs to org-a through port-a; a change of portfolio inside one "
                                                "organization is an edit of portfolio_id, not a move", *PUT_BACK, "--portfolio", "port-a"),
        "it can't be read": refused(f"{PROJ}: its organization cannot be read (unreadable at project-chain: unresolved); repair that first",
                                    *TO_B, plant=lambda ws: ws.swap(PORT_A, ORG_A, "owner_org_id: org-z"),
                                    then=lambda ws: ws.swap(PORT_A, "owner_org_id: org-z", ORG_A)),
        "no portfolio record": refused(f"{PROJ}: portfolio port-z has no record", *TO_B[:4], "port-z"),
        "two portfolio records": refused(f"{PROJ}: portfolio port-b has 2 records", *TO_B, plant=lambda ws: ws.put(
            "_config/port-b/second-record.md", (ws.root / PORT_B).read_text())),
        "an unkeyed portfolio": refused(f"{PROJ}: portfolio port-c carries no owner key; key it to org-b first", *TO_B[:4], "port-c",
                                        plant=port_c(), then=port_c("owner_org_id: org-b")),
        "a third organization's": refused(f"{PROJ}: portfolio port-c belongs to org-c, not org-b", *TO_B[:4], "port-c", plant=third_organization),
        "--portfolio with a Portfolio": refused(f"{PORT_A}: --portfolio goes only with a Project", *portfolio_a, "--portfolio", "port-b"),
        "another portfolio at a finish": another_portfolio,
        "the moved portfolio twice": refused(f"{PORT_A}: 2 records carry portfolio_id port-a; keep one first", *portfolio_a, plant=twice),
        "a member with a key": refused(f"{PORT_A}: its project {PROJ} {clear_it}", *portfolio_a, plant=lambda ws: ws.add(PROJ, ORG_A),
                                       then=lambda ws: ws.swap(PROJ, ORG_A + "\n", "")),
        "the only key": refused(f"{PORT_A}: no other shared record carries an owner key, so every composer run would stop between the "
                                "two acts; key another first", *portfolio_a, plant=lambda ws: ws.swap(PORT_B, "owner_org_id: org-b\n", ""),
                                then=lambda ws: ws.add(PORT_B, "owner_org_id: org-b")),
        "a project at home": at_home("--move-record", "org-b", f"org-a-home/{PROJ}", "--portfolio", "port-b"),
        "a portfolio's project at home": at_home(*portfolio_a),
        "a file at home": refused(f"org-a-home/sys-a.md: it is inside a folder org-a owns, and files do not move with a key. Move the file "
                                  f"to {away}", "--move-record", "org-b", "org-a-home/sys-a.md", plant=a_file_at_home),
        "an owned folder inside": refused(own_folder, *TO_B, homes={"org-a": "projects/proj-a/office"},
                                          plant=lambda ws: ws.put("proj-a/office/plan.md", "# A plan\n")),
        "every file's key": every_file, "a portfolio's files": with_a_portfolio, "a key at a finish": at_a_finish, "a file nobody can open": shut,
        "no workspace": usage("--move-record needs --workspace-root, which has no default", *TO_B),
        "--portfolio alone": usage("--portfolio goes only with --move-record", *REOPEN, *space, "--portfolio", "port-b"),
        "with a memory store": usage("--memory-root does not go with --move-record", *TO_B, *space, "--memory-root", "STORE"),
        "a path outside": usage("../x.md", "--move-record", "org-b", "../x.md", *space),
        "two verbs": usage("not allowed with argument", *TO_B, *REOPEN, *space),
        "no act": usage("--move-record with --workspace-root, --close-organization")}, {
        "any form will do": ("in the other Unicode form", "    if own != record:\n", '    if own is None or _one_form(own) != _one_form(record):\n'),
        "only the one form is told apart": ("in the one form", "    if own != record:\n", '    if own != unicodedata.normalize("NFD", record):\n'),
        "form and case are told apart one at a time": ("in another form and case", "_one_form(name) == _one_form(part)] if", '_one_form(name) == _one_form(part) and '
                                                       '(name.casefold() == part.casefold() or unicodedata.normalize("NFC", name) == unicodedata.normalize("NFC", part))] if'),
        "a finish takes any form": ("a finish in the other form", "    if own != record:\n", "    if own is None:\n"),
        "two that look alike are not told apart": ("in the other Unicode form", " if alike else ", " if False else "),
        "an old name is taken": ("a superseded one", "    if head != organization_id:\n", "    if False:\n"),
        "one organization will do": ("one organization", "        if count < 2:\n", "        if False:\n"),
        "a move to where it is": ("where it is", "        if source == organization_id:\n", "        if False:\n"),
        "an unread owner is none": ("it can't be read", '        if res.cls != "resolved":\n            return None, f"its organization', '        if False:\n            return None, f"its organization'),
        "any portfolio will do": ("a third organization's", "        return None if head == target else f\"portfolio", "        return None if True else f\"portfolio"),
        "two records will do": ("the moved portfolio twice", " keep one first: refused\"] if count > 1 else []\n", " keep one first: refused\"] if False else []\n"),
        "a member's key is no matter": ("a member with a key", "        if _text(scalars, KEY):\n            stops", "        if False:\n            stops"),
        "the last key goes": ("the only key", 'if kind != "Project" and not finishing and facts.only_key(record, kind):\n', "if False:\n"),
        "a home is no matter": ("a project at home", "        for head in facts.folder_owners(folder):\n", "        for head in ():\n"),
        "a file's home is no matter": ("a file at home", "        for head in facts.folder_owners(rel) if rel not in in_folders else ():\n", "        for head in ():\n"),
        "a folder inside is no matter": ("an owned folder inside", "        for inner, head in facts.folders_owned_inside(folder):\n", "        for inner, head in ():\n"),
        "only markdown is read": ("every file's key", '    if lines and (lines[0].strip() == "---"', '    if path.suffix == ".md" and lines and (lines[0].strip() == "---"'),
        "no sidecar is read": ("every file's key", '    if not (raw or "").strip() and path.name.endswith(SIDECAR_SUFFIX) and', '    if False and path.name.endswith(SIDECAR_SUFFIX) and'),
        "the clear's own copy is read": ("every file's key", 'or name.startswith("._") or _leftover(name):\n', 'or name.startswith("._"):\n'),
        "a project inside moves too": ("every file's key", "            folders[:] = []\n            continue\n", ""),
        "a typed file there moves too": ("a portfolio's files", '            if not (_text(scalars, "entity_type") or elsewhere):\n', "            if True:\n"),
        "a file nobody can open passes": ("a file nobody can open", "        except OSError:\n            unopened.append(rel)\n            continue\n        owner, head",
                                          "        except OSError:\n            continue\n        owner, head"),
        "the workspace is guessed": ("no workspace", "    if moves and not args.workspace_root:\n", "    args.workspace_root = args.workspace_root or str(Path(args.root).parent)\n    if False:\n"),
        "a stray --portfolio is ignored": ("--portfolio alone", "    if args.portfolio is not None and not moves:\n", "    if False:\n"),
        "a memory store is ignored": ("with a memory store", "    if moves and args.memory_root is not None:\n", "    if False:\n")})


@arm
def org_move_effects(tmp: Path, a: Arm):
    acts = [f"second-act): {rel} set portfolio_id: port-b" for rel in (PROJ, ROLLUP)]
    recompose = ("portfolio): recompose _config/port-a/PORTFOLIO.md, which still lists it, and _config/port-b/PORTFOLIO.md, which "
                 "does not list it yet")
    emit = f"rollup): {ROLLUP}: only its portfolio_id changes; its text was written for org-a, so have ppm-agent re-emit it"
    index = "index): a document index gives these files to org-a until it is rebuilt in full (build-doc-index.py --rebuild)"
    crosses = "will cross; repair it in the record that holds it"

    def folder(name="proj-a", count=2):
        return f"folder): {name}/ stays where it is; its {count} file(s) are org-b's after the move"

    def effects(out) -> list:
        return [line[len("effect ("):] for line in out.splitlines() if line.startswith("effect (")]

    def shown(want, *action, plant=None):
        def case(tool):
            ws = Moving(tmp)
            if plant:
                plant(ws)
            rc, out = ws.run(tool, *(action or TO_B), store=False)
            got = effects(out)
            return [] if rc == 0 and got == want else [f"exit {rc}, effects {got}, want {want}: {out if rc else ''}"]
        return case

    def no_rollup(ws):
        (ws.root / ROLLUP).unlink()

    def crowded(ws):
        """What else lies in the folder: files that count, files that do not, and a project."""
        for rel in ("proj-a/plan.md", "proj-a/notes.txt", "proj-a/.hidden", "proj-a/data.csv", "proj-a/data.csv.meta.yml",
                    "proj-a/.DS_Store", "proj-a/._plan.md", "proj-a/.git/config",
                    "proj-a/.plan.md.pre-migration-20260101T000000Z-abcdef", "proj-a/.migration-harness-tmp"):
            ws.put(rel, "synthetic\n")
        ws.project("proj-a/sub", "portfolio_id: port-a")

    def at_home(ws):
        ws.put("org-a-home/_config/HANDOFF.md", "# Handoff\n\nproj-a is in review.\n")
        ws.put("org-a-home/organization-facts/proj-a_calendar.md", "Synthetic.\n")
        ws.put("org-a-home/organization-facts/other.md", "proj-ab and my-proj-a are other names.\n")
        ws.put("org-b-home/_config/HANDOFF.md", "proj-a comes next.\n")

    def references(ws):
        ws.put("_pmo/systems/sys-a.md", record_of("System", "system_id: sys-a", ORG_A, "used_by: [proj-a, proj-ab]"))
        ws.put("_pmo/systems/sys-b.md", record_of("System", "system_id: sys-b", "owner_org_id: org-b", "used_by: proj-a"))
        ws.put("_pmo/terms.md", record_of("", "title: Terms", "owner_org_id: neutral", "about: proj-a"))
        ws.put(PERSON, record_of("Person", "person_id: person-a", ORG_A))
        ws.put("_pmo/people/person-b.md", record_of("Person", "person_id: person-b", "owner_org_id: org-b"))
        ws.put("proj-a/plan.md", record_of("", "owner:", "  - Person:person-a", "reviewer: person-b", "text: person-a and more"))

    def by_default_portfolio(ws):
        ws.put("_config/prog-a.md", record_of("Program", "program_id: prog-a", "portfolio_id: port-a"))

    def bound(tool):
        """An apply on the digest of other effects is refused, and writes nothing."""
        ws = Moving(tmp)
        _rc, out = ws.run(tool, *TO_B, store=False)
        ws.put("org-a-home/_config/HANDOFF.md", "proj-a is in review.\n")
        before = ws.hashes()
        rc, out = ws.run(tool, *TO_B, "--apply", "--plan", digest_of(out), store=False)
        return [] if rc == 3 and ws.hashes() == before else [f"an apply on another effect: exit {rc}, {out}"]

    def later(tool):
        """A finish says what follows too, but for the act it is; a put-back changes nothing to tell."""
        ws = Moving(tmp)
        bad = ws.stopped(tool)
        for action, want in ((FINISH, [recompose, emit, folder(), index]), (PUT_BACK, [])):
            rc, out = ws.run(tool, *action, store=False)
            bad += [] if rc == 0 and effects(out) == want else [f"{action[1]}: exit {rc}, effects {effects(out)}, want {want}"]
        return bad

    probed(a, tmp, {
        "a project": shown([*acts, recompose, emit, folder(), index]),
        "no roll-up": shown([acts[0], recompose, f"rollup): {PROJ} has no rollup, so no composed file lists it until ppm-agent emits one",
                             folder(count=1), index], plant=no_rollup),
        "a crowded folder": shown([*acts, recompose, emit, folder(count=7), "folder): proj-a/sub/ is a project of its own and does not move",
                                   index], plant=crowded),
        "the old home": shown([*acts, recompose, emit, folder(), *(f"old-home): org-a-home/{rel} names proj-a; it stays org-a's" for rel in (
            "_config/HANDOFF.md", "organization-facts/proj-a_calendar.md")), index], plant=at_home),
        "references": shown([*acts, recompose, emit, folder(count=3), f"reference): _pmo/systems/sys-a.md used_by: proj-a {crosses}",
                             f"reference): proj-a/plan.md owner: Person:person-a {crosses}", index], plant=references),
        "a Portfolio": shown([f"second-act): {PORT_A} set owner_org_id: org-b", "member): _config/prog-a.md moves with it",
                              f"member): {PROJ} moves with it", folder(), folder("_config/port-a"), index],
                             "--move-record", "org-b", PORT_A, plant=by_default_portfolio),
        "a System": shown(["second-act): _pmo/systems/sys-a.md set owner_org_id: org-b", index], "--move-record", "org-b",
                          "_pmo/systems/sys-a.md", plant=lambda ws: ws.put("_pmo/systems/sys-a.md", SYSTEM)),
        "bound by the digest": bound, "at a finish and a put-back": later}, {
        "the second act is not told": ("a project", '    if move.act == "deregister":\n        out +=', "    if False:\n        out +="),
        "a missing roll-up is not told": ("no roll-up", "        if not rollups:\n", "        if False:\n"),
        "every file counts": ("a crowded folder", 'if name == ".git" or name in OS_METADATA or name.startswith("._") or _leftover(name):\n', "if False:\n"),
        "a project inside is not told": ("a crowded folder", " for folder in moving.nested]\n", " for folder in ()]\n"),
        "part of a word will do": ("the old home", "(?<![A-Za-z0-9-]){re.escape(name)}(?![A-Za-z0-9-])", "{re.escape(name)}"),
        "no reference is told": ("references", "    return list(dict.fromkeys(out))\n\n\ndef _move_effects", "    return []\n\n\ndef _move_effects"),
        "a tagged one is missed": ("references", "            name = _untagged(value)\n", "            name = value\n"),
        "a member is not told": ("a Portfolio", 'moves with it") for rel in move.members]\n', 'moves with it") for rel in ()]\n'),
        "the digest leaves them out": ("bound by the digest", "    if plan.effects:\n", "    if False:\n")})


MOVE_RUNBOOK = "Move work between organizations"
# What that runbook must say, by topic; the walk below holds the text to it.
MOVE_TOPICS = {
    "that files do not move": "**Ownership moves, and files do not.**",
    "the files still in the old home": "it lists those still there",
    "the full rebuild of the index": "build-doc-index.py --rebuild --db <index file> --root <projects folder>",
    "a record left with no owner": "the harness can't put it back, and the record is left without an owner",
    "what waits while a move is half done": "every organization's export waits",
    "a run that was interrupted": "a run of the move was interrupted, the move is not half done yet",
    "a project's line by hand": "For a project that is `portfolio_id`, with the new portfolio's id, in `PROJECT.md` and in each rollup",
    "another record's line by hand": "for any other record, `owner_org_id`, with the new organization's id"}


@arm
def org_move_runbook_walk(tmp: Path, a: Arm):
    asked_for = subprocess.run([sys.executable, str(HARNESS), "--help"], capture_output=True, text=True, timeout=300)
    taken = set(re.findall(r"--[a-z][a-z-]*", asked_for.stdout))

    def topics(text):
        section = guide_section(text, MOVE_RUNBOOK)
        named = set(re.findall(r"`(--[a-z][a-z-]*)", section))
        return [f"it does not cover {topic}" for topic, words in MOVE_TOPICS.items() if words not in section] + [
            f"{option} is no option of the harness" for option in sorted(named - taken)] + (
            [] if "--move-record" in taken and named else ["no option was compared"])

    def in_order(text):
        """Its commands, one after the other, on a copy."""
        ws = Walk(tmp, guide_section(text, MOVE_RUNBOOK))
        line = ws.next("--move-record org-b")
        done = ws.applies(line, says=("out of org-a, act 1 of 2", f"effect (second-act): {PROJ} set portfolio_id: port-b"))
        run_ids = re.findall(r"^run (\S+): planned", done, flags=re.M)
        if len(run_ids) != 2:
            ws.problems.append(f"the apply prints {len(run_ids)} run ids, not two: {done}")
        for run_id, want in zip(run_ids, (1, 0)):       # the second act's lines are later edits to the first
            ws.runs(f"{line.split(' --workspace-root')[0]} --verify {run_id}", want=want)
        lists = [re.search(r"^\| proj-a \|", ws.runs(ws.next(f"--portfolio {pid}")), re.M) is not None
                 for pid in ("port-a", "port-b")]
        if lists != [False, True]:
            ws.problems.append(f"proj-a is listed in port-a and port-b: {lists}")
        ws.runs(ws.next("--rebuild"))
        return ws.problems + [f"a command nobody ran: {left}" for left in ws.left]

    def half_done_ends(text):
        """Step 6: step 2's command, with the options the harness prints in place of its own."""
        bad = []
        for way, portfolio in (("finish it", "port-b"), ("put it back", "port-a")):
            left, ws = Moving(tmp), Walk(tmp, guide_section(text, MOVE_RUNBOOK))
            bad += left.stopped(HARNESS)
            printed = re.search(rf"^  {way}: +(--move-record .+)$", left.run(HARNESS, "--verify", left.runs()[0][0])[1], re.M)
            ws.home, ws.ws, ws.root = left.home, left.ws, left.root
            ws.applies(f"{ws.next('--move-record org-b').split(' --move-record')[0]} {printed.group(1) if printed else '--none'}")
            bad += ws.problems + left.is_at((portfolio, None), (portfolio, None))
        return bad

    walks = {fn.__name__: fn for fn in (topics, in_order, half_done_ends)}
    guide = GUIDE.read_text(encoding="utf-8")
    move = "<workspace folder> --move-record org-b proj-a/PROJECT.md --portfolio port-b\n"
    drifts = {
        "files are not said to stay": ("topics", MOVE_TOPICS["that files do not move"], "**Ownership moves.**"),
        "the export is not said to wait": ("topics", " and every organization's export waits", ""),
        "the record itself is left out": ("topics", " If that file is the record itself, the harness can't put it back, and the record is left "
                                                    "without an owner. The harness says so, and step 6 places it.", ""),
        "an interrupted run is left out": ("topics", "If it says that a run of the move was interrupted, the move is not half done yet, and the", "The"),
        "a line by hand is gone": ("topics", "; for any other record, `owner_org_id`, with the new organization's id", ""),
        "an option the harness does not take": ("topics", "check the second with `--verify <run-id>`", "check the second with `--check <run-id>`"),
        "the portfolio is left out": ("in_order", move, move.replace(" --portfolio port-b", "")),
        "one portfolio is composed": ("in_order", "--root <projects folder> --portfolio port-b\n", "--root <projects folder> --portfolio port-a\n"),
        "the index is only updated": ("in_order", "gives these files to Organization A:\n\n   ```bash\n   python3 core/deploy/tools/build-doc-index.py --rebuild",
                                      "gives these files to Organization A:\n\n   ```bash\n   python3 core/deploy/tools/build-doc-index.py --update"),
        "no workspace is named": ("half_done_ends", f"--workspace-root {move}", move.replace("<workspace folder> ", ""))}
    a.check(guide_section(guide, MOVE_RUNBOOK), f"the guide has no section {MOVE_RUNBOOK!r}")
    for name, (walk, old, new) in drifts.items():
        a.check(guide.count(old) == 1, f"{name}: {guide.count(old)} matches for {old!r}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        real = {name: pool.submit(walk, guide) for name, walk in walks.items()}
        drifted = {name: pool.submit(walks[walk], guide.replace(old, new)) for name, (walk, old, new) in drifts.items()}
    for name, walked in real.items():
        a.problems.extend(f"{name}: {p}" for p in walked.result())
    for name, walked in drifted.items():
        a.check(walked.result(), f"the walk passes a guide where this drifted: {name}")


STAMP, LINK = NODE_TOOLS
# Files of each class, beside the fixture's own: {rel: text}. org-b owns each one of OF_B, by its
# project, by its home, by its portfolio's folder or by a key of its own; nobody can place OWNED_BY_NO_RECORD.
OF_B = {"proj-b/notes.md": "Notes.\n", "org-b-home/brief.md": "A brief.\n",
        "_config/port-b/pages/board.md": "A page.\n",
        "_pmo/vendors/vendor-b.md": f"---\nentity_type: Vendor\nvendor_id: vendor-b\n{KEY}: org-b\n---\n",
        "loose/table.csv": "a,b\n"}
OF_ANYONE = {"proj-a/notes.md": "Notes.\n", "org-a-home/brief.md": "A brief.\n",
             "_pmo/terms.md": "Terms.\n", "loose/plain.md": "Nobody's.\n"}
OWNED_BY_NO_RECORD = {"_pmo/vendors/vendor-x.md": f"---\nentity_type: Vendor\nvendor_id: vendor-x\n{KEY}: org-gone\n---\n"}
SIDECAR = {"loose/table.csv.meta.yml": f"title: Table\n{KEY}: org-b\n"}
FIXTURE_B = ("_config/org-b.md", "_config/port-b/portfolio-record.md", "_config/port-b/PORTFOLIO.md",
             "proj-b/PROJECT.md", "proj-b/04-PMO-Operations/proj-b_Rollup.md")


class Labels(Ending):
    """Ending with files of every class, for the two tools that label and link files."""

    def __init__(self, tmp: Path, **kw):
        super().__init__(tmp, **kw)
        for rel, text in {**OF_B, **OF_ANYONE, **OWNED_BY_NO_RECORD, **SIDECAR}.items():
            write(self.root / rel, text)

    def node(self, tool: Path, name: str, *args, workspace=None) -> tuple:
        """One of NODE_TOOLS, in the folder `tool` is in: (exit, stdout, stderr)."""
        proc = subprocess.run([sys.executable, str(tool.parent / name), "--root", str(self.root),
                               "--workspace-root", str(workspace or self.ws), *args],
                              capture_output=True, text=True, env=self.env(), cwd=str(self.home), timeout=300)
        return proc.returncode, proc.stdout, proc.stderr

    def write_with(self, tool: Path, name: str, **kw) -> tuple:
        return self.node(tool, name, "--stamp" if name == STAMP else "--emit", "--i-am-at-stage-12", **kw)

    def differ(self, tool: Path, name: str, out: set, left: tuple) -> list:
        """The problems with one listing, in both its forms: every path of `out` is missing, every
        other one of the tree the tool reads is there, and `left` is what it says it left out,
        closed and unplaced. The plain text gives the paths and the counts of the JSON."""
        rc, text, said = self.node(tool, name, "--output-format", "json")
        if rc not in (0, 1) or not text:
            return [f"{name}: exit {rc}: {said}"]
        got = json.loads(text)
        listed = {rel for rel in tree_hash(self.root) if f'"{rel}"' in text}
        unread = () if name == STAMP else ("_config/", "_pmo/")
        want = {rel for rel in tree_hash(self.root) if is_corpus_path(self.root / rel, self.root)
                and not rel.endswith(".yml") and not rel.startswith(unread)} - out
        bad = [f"{name}: listed {sorted(listed ^ want)} wrongly"] if listed != want else []
        if got.get("left_out") != dict(zip(("closed", "unplaced"), left)):
            bad.append(f"{name}: the JSON says left out {got.get('left_out')}, want {left}")
        line = (f"left out: {left[0]} file(s) of a closed or an archived organization, {left[1]} that can't be "
                "placed\n")
        if said != f"{name[:-3]}: {line}":
            bad.append(f"{name}: on stderr {said!r}")
        text_rc, plain, text_said = self.node(tool, name)
        listed = {rel for rel in tree_hash(self.root) if f"\t{rel}\t" in plain}
        if (text_rc, listed, text_said) != (rc, want, said):
            bad.append(f"{name}: the text form listed {sorted(listed ^ want)} wrongly: exit {text_rc}, stderr {text_said!r}")
        counts = {**got["counts"], **{k: got[k] for k in ("total_edges",) if k in got}}
        bad += [f"{name}: the text form does not count {k} as {n}: {plain}" for k, n in counts.items()
                if not re.search(rf"(?m)(?:^|\t){k}[=\t]{n}(?:\t|$)", plain)]
        return bad


@arm
def node_tools_leave_out_an_ended_organization(tmp: Path, a: Arm):
    theirs = {*OF_B, *FIXTURE_B}

    def ended(state, portfolio="active"):
        def case(tool):
            ws = Labels(tmp, state=state)
            page = ws.root / "_config/port-b/portfolio-record.md"
            page.write_text(page.read_text().replace("lifecycle_state: active", f"lifecycle_state: {portfolio}"))
            out, left = {*OWNED_BY_NO_RECORD}, (0, len(OWNED_BY_NO_RECORD))
            if state != "active":
                out, left = out | theirs, (len(theirs), len(OWNED_BY_NO_RECORD))
            return [p for name in NODE_TOOLS for p in ws.differ(tool, name, out, left)]
        return case

    def reopened(tool):
        ws = Labels(tmp, state="closed")
        bad = ws.acts(tool, *REOPEN)
        return bad + [p for name in NODE_TOOLS for p in ws.differ(tool, name, {*OWNED_BY_NO_RECORD}, (0, len(OWNED_BY_NO_RECORD)))]

    unfiltered = "    files, left_out = iter_corpus_files(root), {'closed': 0, 'unplaced': 0}\n"
    probed(a, tmp, {
        "both active": ended("active"), "one closed": ended("closed"), "one archived": ended("archived"),
        "its portfolio archived too": ended("closed", "archived"), "reopened": reopened}, {
        "the label tool asks nobody": (
            "one closed", "    files, left_out = served_files(root, workspace_root)\n", unfiltered, STAMP),
        "the link tool asks nobody": (
            "one closed", "        files, left_out = _node.served_files(root, workspace_root)\n",
            "        files, left_out = _node.iter_corpus_files(root), {'closed': 0, 'unplaced': 0}\n", LINK),
        "only closed counts as ended": (
            "one archived", '"shown" if answer.lifecycle_state == "active" else "closed"',
            '"closed" if answer.lifecycle_state == "closed" else "shown"', STAMP),
        "a reopened one stays out": (
            "both active", '"shown" if answer.lifecycle_state == "active" else "closed"', '"closed"', STAMP),
        "an archived portfolio's folder is nobody's": (
            "its portfolio archived too", "        if in_folder is not None:\n", "        if False:\n", STAMP),
        "a sidecar's key is not read": (
            "one closed", "        if sidecar or not settled:\n", "        if not sidecar and not settled:\n", STAMP),
        "the link tool's text shows them": (
            "one closed", '        mode = "EMIT (wrote edges)" if do_emit else "DRY-RUN (no writes)"\n',
            '        mode = "EMIT (wrote edges)" if do_emit else "DRY-RUN (no writes)"\n        flagged += [(str(p.relative_to(root)), '
            '"orphan", "") for p in _node.iter_corpus_files(root) if p not in files]\n', LINK),
        "the link tool's text counts them": (
            "one closed", '            print(f"{k}\\t{v}")\n', '            print(f"{k}\\t{v + sum(left_out.values())}")\n', LINK),
        "the label tool's text shows them": (
            "one closed", '    for rel, reason in result["orphans"]:\n', '    for rel, reason in result["orphans"] + [(str(p.relative_to('
            'result["root"])), "") for p in iter_corpus_files(Path(result["root"]))]:\n', STAMP),
        "a file nobody can place is shown": (
            "both active", 'in ("neutral", "unassigned") else "unplaced"',
            'in ("neutral", "unassigned", "unreadable") else "unplaced"', STAMP)})


@arm
def node_tools_write_nothing_into_a_left_out_file(tmp: Path, a: Arm):
    def case(name):
        def written(tool):
            ws = Labels(tmp, state="closed")
            before = tree_hash(ws.root)
            rc, _out, said = ws.write_with(tool, name)
            after, kept = tree_hash(ws.root), {*OF_B, *FIXTURE_B, *OWNED_BY_NO_RECORD, *SIDECAR}
            changed = {rel for rel in {**before, **after} if before.get(rel) != after.get(rel)}
            bad = [] if rc in (0, 1) else [f"exit {rc}: {said}"]
            bad += [f"wrote into {rel}" for rel in sorted(changed) if rel in kept or rel not in before]
            return bad if "proj-a/PROJECT.md" in changed else bad + ["it wrote nothing at all"]
        return written

    probed(a, tmp, {name: case(name) for name in NODE_TOOLS}, {
        f"{name} only counts them": (
            name, "                        left_out[kept_back] += 1\n",
            "                        left_out[kept_back] += 1\n                        files.append(path)\n", STAMP)
        for name in NODE_TOOLS})


@arm
def node_tools_refuse_records_nobody_can_read(tmp: Path, a: Arm):
    def refused(want, spoil=None, workspace=None, given=lambda ws: None):
        def case(tool):
            bad = []
            for name in NODE_TOOLS:
                ws = Labels(tmp)
                if spoil:
                    rel, old, new = spoil
                    page = ws.root / rel
                    page.write_text(page.read_text().replace(old, new))
                before = tree_hash(ws.root)
                for rc, out, said in (ws.node(tool, name, workspace=given(ws)),
                                      ws.write_with(tool, name, workspace=given(ws))):
                    refusal = f"{name[:-3]}: refused: {want}"
                    if (rc, out) != (2, "") or not said.startswith(refusal) or said.count("\n") != 1:
                        bad.append(f"{name}: exit {rc}, stdout {out[:80]!r}, stderr {said!r}")
                    if re.search(r"org-|port-|proj-", said):
                        bad.append(f"{name}: the refusal names an id: {said!r}")
                if tree_hash(ws.root) != before:
                    bad.append(f"{name}: a refused run wrote")
            return bad
        return case

    def control(tool):
        ws = Labels(tmp)
        return [f"{name}: exit {rc}: {said}" for name in NODE_TOOLS
                for rc, out, said in [ws.write_with(tool, name)] if rc not in (0, 1) or not out]

    records, place = "the Organization or Portfolio records under --root can't be read", "the workspace root is missing"
    go_on = "return iter_corpus_files(root), None"
    probed(a, tmp, {
        "control": control,
        "an Organization record": refused(records, ("_config/org-b.md", "entity_type: Organization", "entity_type: organisation")),
        "a Portfolio record": refused(records, ("_config/port-b/portfolio-record.md", "lifecycle_state: active", "lifecycle_state: paused")),
        "the workspace root": refused(place, given=lambda ws: ws.home / "elsewhere")}, {
        "goes on without the filter": (
            "an Organization record", "        folder_answer = portfolio_folder_answers(here, per_run, per_path)\n    except unreadable:\n"
            "        raise NotRead(RECORDS_UNREADABLE) from None\n",
            f"        folder_answer = portfolio_folder_answers(here, per_run, per_path)\n    except unreadable:\n        {go_on}\n", STAMP),
        "goes on without a workspace root": (
            "the workspace root", "        raise NotRead(WORKSPACE_UNUSABLE) from None\n", f"        {go_on}\n", STAMP)})


@arm
def node_tools_say_nothing_new_with_one_organization(tmp: Path, a: Arm):
    """Beside the tools, a copy in which the filter is one line that returns the walk itself: with
    fewer than two organizations nobody can tell the two apart, in what is printed or written."""
    def alone(organizations, state="active"):
        def case(tool):
            bare = planted(tmp, "    root = Path(root)\n    loaded = _resolvers()\n",
                           "    return iter_corpus_files(Path(root)), None\n    loaded = None\n", STAMP)
            bad = []
            for name in NODE_TOOLS:
                ws = Labels(tmp, organizations=organizations, homes={"org-b": None})
                if state != "active":
                    ws.by_hand("org-a", state)
                fresh = {rel: (ws.root / rel).read_bytes() for rel in tree_hash(ws.root)}
                got = {}
                for which in (tool, bare):
                    for rel in tree_hash(ws.root):
                        if rel in fresh:
                            (ws.root / rel).write_bytes(fresh[rel])
                        else:
                            (ws.root / rel).unlink()
                    got[which] = [ws.node(which, name), ws.node(which, name, "--output-format", "json"),
                                  ws.write_with(which, name), tree_hash(ws.root)]
                if got[tool] != got[bare]:
                    bad.append(f"{name}: {got[tool]}, want {got[bare]}")
                if "left" in str(got[tool][:3]) or tree_hash(ws.root) == {
                        rel: hashlib.sha256(data).hexdigest() for rel, data in fresh.items()}:
                    bad.append(f"{name}: it speaks of what it left out, or it wrote nothing: {got[tool][:3]}")
            return bad
        return case

    probed(a, tmp, {"one": alone(("org-a",)), "one, closed": alone(("org-a",), "closed"), "none": alone(())}, {
        "the filter is on with one": ("one", "organization_count < 2:", "organization_count < 1:", STAMP),
        "the count line is always printed": (
            "none", "    if left_out is not None:\n",
            "    left_out = left_out or {'closed': 0, 'unplaced': 0}\n    if left_out:\n", STAMP)})


@arm
def node_tools_without_the_resolver(tmp: Path, a: Arm):
    def without(gone, plant=None, *, organizations=("org-a",), refused=True):
        """`gone` is not in the checkout, `plant` is what stands beside org-a's record."""
        def case(tool):
            own = planted(tmp, "API_VERSION = 1\n", "API_VERSION = 1\n") if tool == HARNESS else tool
            (own.parent / gone).unlink()
            bad = []
            for name in NODE_TOOLS:
                ws = Labels(tmp, organizations=organizations)
                shut = ws.root / "_config/port-b"
                if callable(plant):
                    plant(ws.root / "_config")
                before = tree_hash(ws.root)
                try:
                    if plant == "a folder nobody can open":
                        shut.chmod(0)
                    rc, out, said = ws.write_with(own, name)
                finally:
                    shut.chmod(0o755)
                if not refused:
                    if rc not in (0, 1) or not out or said or "proj-b/PROJECT.md" not in out + "".join(
                            rel for rel, sha in tree_hash(ws.root).items() if before.get(rel) != sha):
                        bad.append(f"{name}: exit {rc}, stderr {said!r}")
                elif (rc, out) != (2, "") or "this checkout can't run the organization resolver" not in said:
                    bad.append(f"{name}: exit {rc}, stdout {out[:80]!r}, stderr {said!r}")
                elif tree_hash(ws.root) != before:
                    bad.append(f"{name}: a refused run wrote")
            return bad
        return case

    def recount(tool):
        """The tool's own count of candidates is never below the composer's, page by page."""
        texts = ["", " \n", "\0", "Text.\n", "---\ntitle: x\n---\n", "---\norganization_id: org-c\n---\n",
                 "---\nentity_type: Portfolio\norganization_id: org-c\n---\n", "---\nentity_type: Vendor\n---\n"]
        texts += [f"{lead}---\nentity_type: {word}\n---\n" for lead in ("", "\n", "\ufeff") for word in (
            "Organization", "organisation", "'Organizations'", "\u201cOrganization\u201d", "Organization  # ours",
            "\"'organization'\"", "Reorganization", "Organizational Unit")]
        ws = Labels(tmp, organizations=())
        body = f"""
import importlib
sys.path.insert(0, sys.argv[1].rpartition('/')[0])
node, composer = importlib.import_module({STAMP[:-3]!r}), H._composer()
out = {{'fewer': [], 'found': 0}}
for text in {texts!r}:
    for name in ('org-c.md', 'port-b/org-c.md', 'Notes.md', '.org-c.md', 'releases/org-c.md', 'Folder/org-c.md'):
        page = ROOT / '_config' / name
        page.parent.mkdir(exist_ok=True)
        page.write_text(text, encoding='utf-8')
        places = composer.organization_places(ROOT)
        theirs = [p for p in composer._record_candidates(places[0], ROOT) if composer._organization_candidate(p)]
        if node.organization_candidates(ROOT) < len(theirs):
            out['fewer'].append([name, text])
        out['found'] += len(theirs)
        page.unlink()
"""
        got = ws.ask(tool, body)
        return ([f"it counts fewer than the composer for {got['fewer']}"] if got["fewer"] else []) + (
            [] if got["found"] > 20 else [f"the composer finds {got['found']} candidates, so this shows nothing"])

    def beside(name, text):
        return lambda config: write(config / name, text)

    near = beside("org-c.md", "---\nentity_type: Organisation\n---\n")
    run_, path_, page_ = "resolve-run-organization.py", "resolve-path-organization.py", "compose-portfolio.py"
    probed(a, tmp, {
        "no per-run resolver, one record": without(run_, refused=False),
        "no per-path resolver, no record": without(path_, organizations=(), refused=False),
        "no composer, one record": without(page_, refused=False),
        "no per-run resolver, two records": without(run_, organizations=("org-a", "org-b")),
        "no per-path resolver, two records": without(path_, organizations=("org-a", "org-b")),
        "no composer, two records": without(page_, organizations=("org-a", "org-b")),
        "a damaged second record": without(run_, near), "an empty second record": without(run_, beside("port-a/org-c.md", "")),
        "a folder nobody can open": without(run_, "a folder nobody can open", organizations=()),
        "the count": recount}, {
        "a missing resolver switches the filter off": (
            "no per-run resolver, two records", "        if not alone:\n", "        if False:\n", STAMP),
        "only a whole record counts": (
            "a damaged second record", 'bool(re.match(r"\\W*organi[sz]ations?(?!\\w)", keys["entity_type"], re.I))',
            'keys["entity_type"] == "Organization"', STAMP),
        "an empty page is no candidate": (
            "an empty second record", ' or not text.strip(_LEAD)):', '):', STAMP),
        "a folder it can't read holds nothing": (
            "a folder nobody can open", "        except OSError:\n            alone = False\n",
            "        except OSError:\n            alone = True\n", STAMP),
        "a line before the block hides it": (
            "the count", "text.lstrip(_LEAD).splitlines()", "text.splitlines()", STAMP)})


# One file for each answer the resolvers can give, once org-b has ended: {rel: (what stands in its
# frontmatter besides the core fields, whether it is listed)}. proj-loose has no organization, and
# proj-lost names one that has no record.
CLASSES = {
    "proj-a/plan.md": ("", True), "proj-b/plan.md": ("", False), "org-a-home/brief.md": ("", True),
    "org-b-home/brief.md": ("", False), "proj-loose/plan.md": ("", True), "Reference/nobody.md": ("", True),
    "proj-lost/plan.md": ("", False), "proj-loose/theirs.md": (f"{KEY}: org-b\n", False),
    "Reference/ours.md": (f"{KEY}: org-a\n", True), "Reference/theirs.md": (f"{KEY}: org-b\n", False),
    "Reference/anyones.md": (f"{KEY}: neutral\n", True), "Reference/unknown.md": (f"{KEY}: org-gone\n", False),
    "Reference/polluted.md": (f"{KEY}: org-a # later\n", False), "Reference/deck.docx": (f"{KEY}: org-b\n", False),
    "proj-a/deck.docx": (f"{KEY}: org-b\n", False), "proj-a/plain.docx": ("", True),
    "_config/port-a/board.md": ("", True), "_config/port-b/board.md": ("", False)}


@arm
def node_tools_and_the_index_agree(tmp: Path, a: Arm):
    """The label tool, the link tool and a query of the document index list the same files of one
    tree. The link tool lists nothing of `_config/`, an ended organization's or not."""
    def agree(state, portfolio="active"):
        def case(tool):
            ws = Ending(tmp, state=state)
            for side in "ab":
                record = ws.root / f"_config/port-{side}/portfolio-record.md"
                record.write_text(record.read_text().replace("lifecycle_state: active", f"lifecycle_state: {portfolio}"))
            for pid, key in (("proj-loose", ""), ("proj-lost", f"{KEY}: org-gone\n")):
                write(ws.root / pid / "PROJECT.md", f"---\nid: {pid}\nentity_type: Project\nproject_id: {pid}\n{key}---\n")
            for rel, (extra, _listed) in CLASSES.items():
                project, name = rel.split("/")[0], rel.split("/")[-1]
                block = (f"path: {rel}\nfilename: {name}\nfile_format: {name[-4:].strip('.')}\ndomain: managed\n"
                         f"type: charter\nproject: {project}\nfolder: {project}\nmanaged_by: file-router\n"
                         f"lifecycle_state: active\ntrust_category: controlled-truth\ncreated_date: 2026-06-01\n{extra}")
                if name.endswith(".md"):
                    write(ws.root / rel, f"---\n{block}---\nA page.\n")
                else:
                    write(ws.root / rel, "slides\n")
                    write(ws.root / (rel + ".meta.yml"), block)
            db, bad = str(ws.home / "index.db"), []
            given = [sys.executable, str(tool.parent / "build-doc-index.py"), "--db", db, "--root", str(ws.root),
                     "--workspace-root", str(ws.ws)]
            for more in (["--rebuild"], ["--query", "staleness", "--param", "domain=managed", "--output-format", "json"]):
                proc = subprocess.run(given + more, capture_output=True, text=True, env=ws.env(), cwd=str(ws.home), timeout=300)
                if proc.returncode != 0:
                    return [f"the index, {more[0]}: exit {proc.returncode}: {proc.stdout}{proc.stderr}"]
            said = {"build-doc-index.py": proc.stdout}
            for name in NODE_TOOLS:
                said[name] = subprocess.run([sys.executable, str(tool.parent / name), "--root", str(ws.root), "--workspace-root",
                                             str(ws.ws), "--output-format", "json"], capture_output=True, text=True,
                                            env=ws.env(), cwd=str(ws.home), timeout=300).stdout
            for name, text in said.items():
                for rel, (_extra, listed) in CLASSES.items():
                    if name == LINK and rel.startswith("_config/"):
                        listed = False
                    if (f'"{rel}"' in text) != listed:
                        bad.append(f"{state}: {name} {'leaves out' if listed else 'lists'} {rel}")
            return bad
        return case

    tables = {STAMP: ('return "shown" if answer.lifecycle_state == "active" else "closed"',
                      'return "shown" if answer.cls in ("neutral", "unassigned") else "unplaced"'),
              "build-doc-index.py": ('return "active" if answer.lifecycle_state == "active" else "closed"',
                                     'return "unowned" if answer.cls in ("neutral", "unassigned") else "unplaced"')}
    probed(a, tmp, {"closed": agree("closed"), "archived": agree("archived"),
                    "the portfolios archived too": agree("closed", "archived")}, {
        f"{name}: {what}": (case, tables[name][row], tables[name][row].replace(old, new), name)
        for name in tables for what, case, row, old, new in (
            ("an archived one counts as active", "archived", 0, '== "active"', '!= "closed"'),
            ("an unassigned file can't be placed", "closed", 1, '("neutral", "unassigned")', '("neutral",)'),
            ("a neutral file can't be placed", "closed", 1, '("neutral", "unassigned")', '("unassigned",)'),
            ("one nobody can place is shown", "closed", 1, '"unassigned")', '"unassigned", "unreadable")'))} | {
        "the index has no rule for a portfolio's folder": (
            "the portfolios archived too", "                if in_folder is not None:\n", "                if False:\n",
            "build-doc-index.py")})


DEPLOY = TOOLS_DIR.parent / "deploy.sh"
TEMPLATE = Path("core/config/platform-config.toml.template")
SETTING, OURS, THEIRS = "bundle_doctrine_frame", "F1", "FROM-A-PAGE"
READS_THE_PAGE = 'hit="$([ -r "$_pf" ] && [ "$('


@arm
def settings_lookup_reads_no_page_beside_two_organizations(tmp: Path, a: Arm):
    """resolve_platform_config(), its text taken out of deploy.sh and run on the fixture: a setting
    in a composed PORTFOLIO.md counts only while the resolver counts fewer than two organizations."""
    text = DEPLOY.read_text(encoding="utf-8")
    found = re.findall(r"^resolve_platform_config\(\) \{\n.*?^\}\n", text, flags=re.M | re.S)
    a.check(len(found) == 1 and found[0].count(READS_THE_PAGE) == 1, "deploy.sh has not the one function this arm runs")
    a.check(f'{SETTING} = "{OURS}"' in (TOOLS_DIR.parents[2] / TEMPLATE).read_text(encoding="utf-8"),
            f"the template no longer sets {SETTING} to {OURS}")
    if a.problems:
        return
    line = next(ln for ln in found[0].splitlines(keepends=True) if READS_THE_PAGE in ln)
    outside = tmp / "outside" / "lookup.sh"

    def lookup(function, organizations, *, page="PORTFOLIO.md", state="active", spoil=None, stub=None, beside=True):
        """What the function answers for SETTING. `stub` stands in the resolver's place, `beside`
        says whether the function finds the checkout by its own place or by the working folder."""
        ws = Ending(tmp, organizations=organizations, homes={"org-b": None})
        for side in "ab":
            (ws.root / f"_config/port-{side}/PORTFOLIO.md").unlink()
        if page:
            write(ws.root / "_config" / page, f'---\nplatform_config:\n  {SETTING} = "{THEIRS}"\n---\n')
        if state != "active":
            ws.by_hand(organizations[-1], state)
        if spoil:
            spoil(ws)
        checkout = planted(tmp, "API_VERSION = 1\n", "API_VERSION = 1\n").parents[3]
        (checkout / TEMPLATE.parent).mkdir(parents=True)
        shutil.copy2(TOOLS_DIR.parents[2] / TEMPLATE, checkout / TEMPLATE)
        resolver = checkout / "core/deploy/tools/resolve-run-organization.py"
        if stub is not None:
            resolver.write_text(stub) if stub else resolver.unlink()
        script = write(checkout / "core/deploy/lookup.sh" if beside else outside, function)
        proc = subprocess.run(["bash", "-c", f'set -euo pipefail; source "$1"; resolve_platform_config {SETTING}',
                               "-", str(script)], capture_output=True, text=True, timeout=120,
                              env={**ws.env(), "CLAUDE_WORKSPACE_ROOT": str(ws.ws)}, cwd=str(checkout))
        return proc.returncode, proc.stdout, proc.stderr

    both, one, own = ("org-a", "org-b"), ("org-a",), "port-b/PORTFOLIO.md"
    marks = "import sys\nprint('asked', file=open(sys.argv[0] + '.asked', 'a'))\nprint('\\t'.join('1' * 10))\n"

    def asked(function, page):
        before = set(tmp.glob("planted-*/core/deploy/tools/*.asked"))
        got = lookup(function, one, page=page, stub=marks)
        return (*got, len(set(tmp.glob("planted-*/core/deploy/tools/*.asked")) - before))

    cases = {
        "one organization": (lambda f: lookup(f, one), (0, THEIRS, "")),
        "one organization, a portfolio's page": (lambda f: lookup(f, one, page=own), (0, THEIRS, "")),
        "one organization, closed": (lambda f: lookup(f, one, state="closed"), (0, THEIRS, "")),
        "no organization": (lambda f: lookup(f, ()), (0, THEIRS, "")),
        "one, from the working folder": (lambda f: lookup(f, one, beside=False), (0, THEIRS, "")),
        "two active": (lambda f: lookup(f, both), (0, OURS, "")),
        "one of two closed": (lambda f: lookup(f, both, state="closed"), (0, OURS, "")),
        "one of two closed, its portfolio's page": (lambda f: lookup(f, both, state="closed", page=own), (0, OURS, "")),
        "one of two archived, its portfolio's page": (lambda f: lookup(f, both, state="archived", page=own), (0, OURS, "")),
        "two, from the working folder": (lambda f: lookup(f, both, beside=False), (0, OURS, "")),
        "records nobody can read": (lambda f: lookup(f, both, spoil=lambda ws: ws.edit(
            "org-b", "entity_type: Organization", "entity_type: organisation")), (0, OURS, "")),
        "no resolver": (lambda f: lookup(f, one, stub=""), (0, OURS, "")),
        "a page to read": (lambda f: asked(f, "PORTFOLIO.md"), (0, THEIRS, "", 1)),
        "no page to read": (lambda f: asked(f, None), (0, OURS, "", 0))}
    for name, (ask, want) in cases.items():
        got = ask(found[0])
        a.check(got == want, f"{name}: {got}, want {want}")
    old = '  hit="$(_toml_field "$_pf" "$field")"\n'
    by_exit_code = line.replace(READS_THE_PAGE, 'hit="$([ -r "$_pf" ] && ').replace(
        ' 2>/dev/null | /usr/bin/cut -f6)" -lt 2 ] 2>/dev/null &&', " >/dev/null 2>&1 &&")
    for name, case, broken in (
            ("no condition", "two active", old), ("no condition, a portfolio's page", "one of two closed, its portfolio's page", old),
            ("the exit code is tested", "one of two closed", by_exit_code),
            ("two count as fewer", "two active", line.replace("-lt 2", "-lt 3")),
            ("the resolver is asked with no page", "no page to read", line.replace('[ -r "$_pf" ] && ', "")),
            ("one organization reads none", "one organization", line.replace("-lt 2", "-lt 1"))):
        ask, want = cases[case]
        a.check(broken != line, f"the planted break '{name}' changes nothing")
        got = ask(found[0].replace(line, broken))
        a.check(got != want and got[0] == 0, f"the planted break '{name}' passes the case '{case}', or crashes: {got}")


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
