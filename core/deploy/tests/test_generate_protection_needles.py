#!/usr/bin/env python3
"""End-to-end suite for core/deploy/generate-protection-needles.py and the consumer-parity
fixture.

  G-0        the sandbox, the generator's resolved paths and the commit hook's anchored
             needle path agree, all under the sandbox; the suite's copy of that anchored
             read clears and assigns what the hook's own function does (parity, with a
             mutation control). Every other arm waits on it.
  G-1..G-15  the writer: the list's shape, the backup predicate, the refusals and the
             input failures (exit 0 / 2 / 3), closed and archived organizations, carried
             entries, zero records and a missing instance folder.
  C-1..C-6   --check (the primitive Check 84 runs) and the no-identifier output contract.
  P-1..P-4   one generated list read by every whole-list reader: the commit hook, the push
             guard, the CI block (fixture secret), the filing guard at a public destination,
             the Check 25 pipeline and the intake-desk pipeline.
  P-S        one generated list read by every organization-aware reader (the filing guard at a
             bound private destination, the write guard at one organization's record, and the
             scan core on its own) at a destination one of three organizations owns: the
             shared-value rule, the case fold, the allowlist and a wrapped entry give one
             answer everywhere.
  P-F        the scan core's match: a text with no entry in it is settled by one whole-text
             check, and that check never disagrees with the line-by-line match.
  P-N        the two halves that read how many organizations there are, the shell's survey and the
             composer with the scan core: one table of record files, generated files, record
             folders and list headers gets one answer from both.
  P-D        drift guard: the reader text the parity limbs reproduce is still there, and the
             tagged list's header grammar has one pattern, wherever it is written.
  R-1..R-11  the people roster: sed parity with the old extractor, the field forms, the six
             owner rules (rule 4 the owner_org_hint), a duplicate Person, the operator,
             tokens, the five-character floor, departed entries, roster-unassigned, no
             roster row under --check, and no identifier or value in any mode.
  X-1..X-6   the exemption file beside the list: whole value, ASCII case, absent, carried
             lines and organization values never filtered, PMO_LOCALIZED_NEEDLES, and
             the path resolver's leak-risk rung.
  Z-1, Z-2   zero Organization records with and without a roster.
  S-1        a roster edit makes the list stale.
  H-1        AC-3 through the commit hook, with an exempted common word.
  U-1        a list whose line 2 is one an older generator wrote is upgraded without a backup.
  M-1        add-organization.py --migrate-protection, then the generator: a moved line is
             placed in its organization's block and an unowned one stays in neutral.
  [person-names:*]  the names on Person records: where each is placed, whose are left out,
             the forms the reader takes, the names that wait for the operator's answer, and
             the pages that stop a run.

Hermetic. Fixtures are synthetic (Example Client / example-client, Organization A /
organization-a, Person A / person-a-001, Person B / person-b-001, Sample, example.org)
and live in a temporary folder outside every git
work tree. Every child process gets an environment built from nothing: HOME and
CLAUDE_WORKSPACE_ROOT point into the sandbox, the PMO_* variables and CLAUDE_HOOK_BYPASS
are absent, and git reads no global or system configuration. The hooks run as copies in
their install layouts, never from this checkout, and no operator file is read.

Stdlib only, Python 3.9. Prints one line per assertion and a "Total: N  PASS: N  FAIL: N"
summary; exits 1 on any failure.
"""
import importlib.util
import json
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEPLOY = HERE.parent
REPO = DEPLOY.parent.parent
GEN = DEPLOY / "generate-protection-needles.py"
ADD_ORG_PATH = DEPLOY / "tools" / "add-organization.py"
ORG_SCAN = DEPLOY / "tools" / "org-scan.py"
LIB = DEPLOY / "lib-instance-path.sh"
HOOKS = REPO / "core" / "hooks"
PATH_LEAK = DEPLOY / "tools" / "path-leak-patterns.sh"
WORKFLOW = REPO / ".github" / "workflows" / "pii-push-scan.yml"
SKILL = REPO / "operations" / "skills" / "intake-desk" / "SKILL.md"
DEPLOY_SH = DEPLOY / "deploy.sh"
PY = sys.executable

LIST_NAME = "localized-context-needles.txt"
MARKER = "# protection-list: generated v1"
GENERATED_COMMENTS = (
    "# Generated from Organization records, Person records and the people roster by "
    "core/deploy/generate-protection-needles.py.",
    "# Do not add entries by hand: a hand-added line is kept, moved to the neutral block.",
)
NEUTRAL_HDR = "# protection: organization=neutral confidence=high"
BAK_RE = re.compile(r"\.bak\.\d{8}T\d{6}Z$")
ZEROS = "0" * 40
DATE = "2026-01-01"

# The identifiers and values no generator output may carry (D-7 as amended, D-CR-X1).
# Organization A is the employer record. Its fixture names say "work org": CodeQL's sensitive-data
# name heuristic reads an identifier naming that relationship as private data
# (py/clear-text-storage-sensitive-data), and these values are synthetic.
CLIENT_ID, CLIENT_NAME, CLIENT_DOMAIN = "example-client", "Example Client", "example.org"
WORK_ORG_ID, WORK_ORG_NAME = "organization-a", "Organization A"
CLIENT_FILE, WORK_ORG_FILE = "client-record.md", "employer-record.md"
HASH_VALUE = "Example#Client"
FORBIDDEN = (CLIENT_ID, WORK_ORG_ID, CLIENT_FILE, WORK_ORG_FILE, CLIENT_NAME, CLIENT_DOMAIN,
             WORK_ORG_NAME, HASH_VALUE, "Person A", "client-record", "employer-record")

PASS = 0
FAIL = 0


def report(name, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"PASS: {name}")
    else:
        FAIL += 1
        print(f"FAIL: {name}")
        if detail:
            print(f"  {detail}")


def finish():
    print(f"\nTotal: {PASS + FAIL}  PASS: {PASS}  FAIL: {FAIL}")
    return 1 if FAIL else 0


def flat(text, n=400):
    return " | ".join(line for line in text.splitlines() if line.strip())[:n]


class SuiteError(Exception):
    """A fixture could not be built: the arm fails, it never passes."""


# --------------------------------------------------------------------------- #
# The sandbox and the environment every child process gets.
# --------------------------------------------------------------------------- #

SBX = Path(os.path.realpath(tempfile.mkdtemp(prefix="pn-suite-")))
TMP = SBX / "tmp"
GEOM = SBX / "geom"                 # the git hooks' install layout: <ws>/core/hooks
GEOM_HOOKS = GEOM / "core" / "hooks"
FG = SBX / "fg"                     # the filing guard's deployed layout: <home>/.claude/hooks
FG_HOOKS = FG / ".claude" / "hooks"
CI_WS = SBX / "ci" / "a"            # the CI limb's workspace: it holds no list
CI_REPO = CI_WS / "repo"


def env_for(ws, home=None, **extra):
    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(home if home is not None else ws),
        "CLAUDE_WORKSPACE_ROOT": str(ws),
        "LANG": "en_US.UTF-8",
        "TMPDIR": str(TMP),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    env.update({k: str(v) for k, v in extra.items()})
    return env


def run(cmd, cwd, env, stdin=None, timeout=180):
    proc = subprocess.run([str(c) for c in cmd], cwd=str(cwd), env=env, input=stdin,
                          capture_output=True, text=True, errors="replace", timeout=timeout)
    return proc.returncode, proc.stdout, proc.stderr


def git(repo, *args):
    rc, out, err = run(["/usr/bin/git", "-C", repo, *args], SBX, env_for(SBX))
    if rc != 0:
        raise SuiteError(f"git {args[0]} failed (exit {rc}): {flat(err, 200)}")
    return out.strip()


def new_repo(path):
    path.mkdir(parents=True, exist_ok=True)
    git(path, "-c", "init.defaultBranch=main", "init", "-q")
    for key, value in (("user.name", "Suite"), ("user.email", "suite@example.invalid"),
                       ("commit.gpgsign", "false"), ("tag.gpgsign", "false")):
        git(path, "config", key, value)


def gen(ws, *args):
    return run([PY, GEN, *args], SBX, env_for(ws))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ADD_ORG = load("_pn_suite_add_organization", ADD_ORG_PATH)


def entry(kind, value, confidence):
    return {"kind": kind, "value": value, "confidence": confidence}


def org_record(oid, name, relationship, protection, state="active", operator="person-a"):
    """A § 3.20 record rendered by add-organization's own renderer."""
    org = {"organization_id": oid, "organization_name": name, "relationship": relationship,
           "protection": protection}
    text = ADD_ORG.render_organization(org, operator, DATE).decode("utf-8")
    if state != "active":
        text = text.replace("lifecycle_state: active\n", f"lifecycle_state: {state}\n", 1)
    return text


def client(protection=None, state="active"):
    if protection is None:
        protection = [entry("name", CLIENT_NAME, "high"), entry("domain", CLIENT_DOMAIN, "fuzzy")]
    return CLIENT_FILE, org_record(CLIENT_ID, CLIENT_NAME, "client", protection, state)


def work_org(protection, state="active"):
    return WORK_ORG_FILE, org_record(WORK_ORG_ID, WORK_ORG_NAME, "employer", protection, state)


def make_ws(name, records=(), instance=True, list_text=None, config=True):
    ws = SBX / "g" / name
    ws.mkdir(parents=True)
    if config:
        (ws / "projects" / "_config").mkdir(parents=True)
    for fname, text in records:
        (ws / "projects" / "_config" / fname).write_text(text, encoding="utf-8")
    if instance:
        (ws / "pmo-instance").mkdir()
    if list_text is not None:
        (ws / "pmo-instance" / LIST_NAME).write_text(list_text, encoding="utf-8")
    return ws


def list_path(ws):
    return ws / "pmo-instance" / LIST_NAME


def write_record(ws, rec):
    (ws / "projects" / "_config" / rec[0]).write_text(rec[1], encoding="utf-8")


def backups(ws):
    folder = ws / "pmo-instance"
    return sorted(p for p in folder.iterdir() if BAK_RE.search(p.name)) if folder.is_dir() else []


def leftovers(ws):
    """Files in the instance folder other than the list and its backups."""
    folder = ws / "pmo-instance"
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if p.name != LIST_NAME and not BAK_RE.search(p.name))


def mode_of(path):
    return os.stat(path).st_mode & 0o777


def block_of(text, header):
    """The entry lines under one header, up to the next header."""
    lines, out, on = text.split("\n"), [], False
    for line in lines:
        if line.startswith("# protection: "):
            on = line == header
            continue
        if on and line and not line.startswith("#"):
            out.append(line)
    return out


def hdr(org, conf):
    return f"# protection: organization={org} confidence={conf}"


def headers(text):
    return [line for line in text.split("\n") if line.startswith("# protection: ")]


def rows(out):
    return [line for line in out.split("\n") if line]


LEAK_CORPUS = []      # (arm, stdout + stderr) of every preview and --apply run C-6 covers
CHECK_CORPUS = []     # (arm, stdout + stderr) of the --check runs C-4 covers


# --------------------------------------------------------------------------- #
# G-0.
# --------------------------------------------------------------------------- #

# The commit hook's anchored read (_pii_anchored in core/hooks/git-pre-commit-pii.sh),
# copied: the same anchor geometry, the same cleared inputs and the same assignments. G-0's
# parity limb reads the hook's function and fails when this copy stops matching it.
_ANCHOR_SH = r'''
set -u
hook_dir="$(cd "$1" && pwd -P)" || exit 9
case "$hook_dir" in */core/hooks) ;; *) exit 9 ;; esac
anchor_ws="$(cd "${hook_dir}/../../.." 2>/dev/null && pwd -P)" || exit 9
. "$2" >/dev/null 2>&1 || exit 9
( unset PMO_INSTANCE_PATH PMO_LOCALIZED_NEEDLES PMO_PLATFORM_CONFIG_ROOT XDG_DATA_HOME PMO_SRC_ROOT; CLAUDE_WORKSPACE_ROOT="$anchor_ws"; HOME=/var/empty; pmo_localized_needles )
'''

HOOK_SRC = HOOKS / "git-pre-commit-pii.sh"
_ANCHOR_FN_RE = re.compile(r"^_pii_anchored\(\) \{\n(.*?)^\}", re.MULTILINE | re.DOTALL)
_ANCHOR_SUB_RE = re.compile(r"^\( unset .*\)$", re.MULTILINE)
_ASSIGN_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$")


def anchored_shape(text):
    """-> (the names an anchored read unsets, {name: value} it assigns), from one bash text:
    the hook's function body or the copy's subshell. Backslash continuations are joined,
    then the text splits into simple commands on ';' and line breaks, each with a leading
    '(' and a trailing ')' dropped. An `unset` command gives its operands; a command made
    only of NAME=value words gives those assignments; any other command (the resolver call)
    gives nothing."""
    unset, assigns = set(), {}
    for command in re.split(r"[;\n]", text.replace("\\\n", " ")):
        command = command.strip()
        command = command[1:] if command.startswith("(") else command
        command = command[:-1] if command.endswith(")") else command
        words = command.split()
        if not words:
            continue
        if words[0] == "unset":
            unset.update(w for w in words[1:] if not w.startswith("-"))
        elif all(_ASSIGN_RE.match(w) for w in words):
            assigns.update(_ASSIGN_RE.match(w).groups() for w in words)
    return unset, assigns


def anchor_parity(hook_text, mirror_text):
    """-> (ok, detail). Fails closed: the hook's function, a non-empty unset list in it and
    its HOME pin must each be found, and so must the copy's subshell, before the two are
    compared, so two parses that both came back empty never compare equal."""
    fn = _ANCHOR_FN_RE.search(hook_text)
    if not fn:
        return False, "the hook has no '_pii_anchored() {' ... '}' function"
    hook_unset, hook_assigns = anchored_shape(fn.group(1))
    if not hook_unset or "HOME" not in hook_assigns:
        return False, (f"the hook's function did not parse: unset={sorted(hook_unset)} "
                       f"assigns={hook_assigns}")
    sub = _ANCHOR_SUB_RE.search(mirror_text)
    if not sub:
        return False, "the copy has no '( unset ... )' subshell"
    copy_unset, copy_assigns = anchored_shape(sub.group(0))
    ok = hook_unset == copy_unset and hook_assigns == copy_assigns
    return ok, (f"hook unset={sorted(hook_unset)} assigns={hook_assigns}; "
                f"copy unset={sorted(copy_unset)} assigns={copy_assigns}")


def anchor_parity_mutants(hook_text):
    """-> [(what, mutated hook text)] or None: the hook with one unset name dropped (the name
    is taken from the parsed list, so the mutant follows the hook), with HOME re-pinned, and
    with the function renamed. None when the function does not parse or a mutation did not
    take."""
    fn = _ANCHOR_FN_RE.search(hook_text)
    if not fn:
        return None
    body = fn.group(1)
    unset, assigns = anchored_shape(body)
    if not unset or "HOME" not in assigns:
        return None
    victim = sorted(unset)[-1]
    dropped = re.sub(r"(\bunset\b[^;\n]*?)\s+" + re.escape(victim) + r"\b", r"\1", body, count=1)
    pin = "HOME=" + assigns["HOME"]
    repinned = body.replace(pin, pin + "-mutant", 1)
    if anchored_shape(dropped)[0] != unset - {victim} or anchored_shape(repinned)[1] == assigns:
        return None

    def swap(new_body):
        return hook_text[:fn.start(1)] + new_body + hook_text[fn.end(1):]

    return [(f"{victim} not cleared", swap(dropped)), ("HOME re-pinned", swap(repinned)),
            ("function renamed", hook_text.replace("_pii_anchored() {", "_pii_anchored_x() {", 1))]


def build_layouts():
    TMP.mkdir()
    GEOM_HOOKS.mkdir(parents=True)
    (GEOM / "core" / "deploy").mkdir(parents=True)
    # The commit hook runs its sibling in-repo home guard and refuses when it is absent.
    for name in ("git-pre-commit-pii.sh", "git-pre-push-pii.sh", "git-pre-commit-homes.sh"):
        shutil.copy2(HOOKS / name, GEOM_HOOKS / name)
    shutil.copy2(LIB, GEOM / "core" / "deploy" / "lib-instance-path.sh")
    (FG_HOOKS / "lib").mkdir(parents=True)
    (FG / ".config" / "pmo-platform").mkdir(parents=True)
    shutil.copy2(HOOKS / "block-scope-segregation.sh", FG_HOOKS / "block-scope-segregation.sh")
    shutil.copy2(HOOKS / "lib" / "dep-resolve.sh", FG_HOOKS / "lib" / "dep-resolve.sh")
    shutil.copy2(HOOKS / "lib" / "hosted-body.sh", FG_HOOKS / "lib" / "hosted-body.sh")
    # The filing guard sources its tracker parser and fails closed under enforce without it. For
    # an organization scan it sources org-scan.sh, which runs org-scan.py, which loads the
    # organization resolver and its two siblings from its own directory.
    for name in ("tracker-config.sh", "org-scan.sh"):
        shutil.copy2(HOOKS / "lib" / name, FG_HOOKS / "lib" / name)
    for name in ("org-scan.py", "resolve-path-organization.py", "compose-portfolio.py",
                 "_frontmatter.py"):
        shutil.copy2(DEPLOY / "tools" / name, FG_HOOKS / "lib" / name)
    shutil.copy2(PATH_LEAK, FG_HOOKS / "path-leak-patterns.sh")
    shutil.copy2(LIB, FG_HOOKS / "lib-instance-path.sh")
    (FG_HOOKS / ".scope-segregation-mode").write_text("enforce", encoding="utf-8")
    (FG / ".claude" / "scope-segregation-allowlist.txt").write_text("# suite allowlist\n# ---\n",
                                                                  encoding="utf-8")
    (FG / ".config" / "pmo-platform" / "operator.toml").write_text(
        "[identity]\noperator_name = \"Suite Operator\"\n"
        "[trackers.work]\nid = \"work\"\nplatform = \"jira\"\nidentifier = \"PROJ\"\nscope = \"private\"\n"
        "[trackers.personal]\nid = \"personal\"\nplatform = \"github-issues\"\n"
        "identifier = \"owner/public-repo\"\nscope = \"public\"\n", encoding="utf-8")


def arm_g0():
    under = str(SBX) + os.sep
    gen_mod = load("_pn_suite_generator", GEN)
    saved = {k: os.environ.get(k) for k in ("CLAUDE_WORKSPACE_ROOT", "PMO_INSTANCE_PATH",
                                            "PMO_LOCALIZED_NEEDLES", "PMO_PEOPLE_ROSTER")}
    try:
        os.environ["CLAUDE_WORKSPACE_ROOT"] = str(SBX)
        os.environ.pop("PMO_INSTANCE_PATH", None)
        os.environ.pop("PMO_LOCALIZED_NEEDLES", None)
        os.environ.pop("PMO_PEOPLE_ROSTER", None)
        lp, ops, roster = gen_mod.resolve_paths(None)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    rc, out, err = run(["/bin/bash", "-c", _ANCHOR_SH, "anchor", GEOM_HOOKS,
                        GEOM / "core" / "deploy" / "lib-instance-path.sh"], SBX, env_for(SBX))
    anchored = out.strip()
    not_in_tree = not gen_mod.inside_git_work_tree(SBX)
    ok = (not_in_tree and str(lp).startswith(under) and str(ops).startswith(under)
          and str(roster).startswith(under) and rc == 0 and anchored.startswith(under)
          and anchored == str(lp))
    report("G-0 the sandbox is outside every git work tree; the generator's list path, "
           "operations root and roster path, and the commit hook's anchored needle path, are "
           "under it and agree",
           ok, f"in-tree={not not_in_tree} list-under={str(lp).startswith(under)} "
               f"ops-under={str(ops).startswith(under)} "
               f"roster-under={str(roster).startswith(under)} anchor-rc={rc} "
               f"anchor-under={anchored.startswith(under)} agree={anchored == str(lp)}")
    try:
        hook_text = HOOK_SRC.read_text(encoding="utf-8")
    except OSError as exc:
        hook_text = ""
        parity, parity_detail = False, f"the hook could not be read: {exc}"
    else:
        parity, parity_detail = anchor_parity(hook_text, _ANCHOR_SH)
    report("G-0 parity: the suite's copy of the commit hook's anchored read clears the same "
           "inputs and makes the same assignments, HOME's pin included, as the hook's "
           "_pii_anchored function", parity, parity_detail)
    mutants = anchor_parity_mutants(hook_text)
    caught = {} if mutants is None else {what: not anchor_parity(text, _ANCHOR_SH)[0]
                                         for what, text in mutants}
    control = bool(caught) and all(caught.values())
    report("G-0 parity control: the comparison reports a mismatch for the hook's function with "
           "one cleared input dropped, with HOME re-pinned and with the function renamed",
           control, "the hook's function did not parse, or a mutation did not take"
           if mutants is None else "; ".join(f"{k} caught={v}" for k, v in caught.items()))
    return ok and parity and control


# --------------------------------------------------------------------------- #
# G arms: the writer.
# --------------------------------------------------------------------------- #

def arm_g1_g2():
    ws = make_ws("g1", [client()])
    rc_p, out_p, err_p = gen(ws)
    LEAK_CORPUS.append(("G-1 preview", out_p + err_p))
    report("G-1 preview exits 0 and writes nothing", rc_p == 0 and not list_path(ws).exists(),
           f"exit={rc_p}; out: {flat(out_p)}")
    rc, out, err = gen(ws, "--apply")
    LEAK_CORPUS.append(("G-1 apply", out + err))
    text = list_path(ws).read_text(encoding="utf-8") if list_path(ws).exists() else ""
    lines = text.split("\n")
    want_headers = [hdr(CLIENT_ID, "high"), hdr(CLIENT_ID, "fuzzy"), NEUTRAL_HDR]
    ok = (rc == 0 and lines[:3] == [MARKER, *GENERATED_COMMENTS] and headers(text) == want_headers
          and block_of(text, hdr(CLIENT_ID, "high")) == [CLIENT_NAME]
          and block_of(text, hdr(CLIENT_ID, "fuzzy")) == [CLIENT_DOMAIN]
          and block_of(text, NEUTRAL_HDR) == [] and text.endswith(NEUTRAL_HDR + "\n")
          and mode_of(list_path(ws)) == 0o600 and not backups(ws) and not leftovers(ws))
    report("G-1 --apply: exit 0; marker first; the high and fuzzy blocks, then neutral last; "
           "mode 0600; no backup", ok,
           f"exit={rc}; headers={headers(text)}; mode={oct(mode_of(list_path(ws))) if text else '-'}; "
           f"backups={len(backups(ws))}; out: {flat(out)}")
    before = list_path(ws).read_bytes() if text else b""
    rc2, out2, _err2 = gen(ws, "--apply")
    ok2 = rc2 == 0 and list_path(ws).read_bytes() == before and not backups(ws) and "nothing to write" in out2
    report("G-2 a second --apply: exit 0; bytes identical; no backup", ok2,
           f"exit={rc2}; backups={len(backups(ws))}; out: {flat(out2)}")


def arm_g3():
    old = "# a hand note\nPerson A\n"
    ws = make_ws("g3", [client()], list_text=old)
    rc_p, out_p, err_p = gen(ws)
    LEAK_CORPUS.append(("G-3 preview", out_p + err_p))
    rc, out, err = gen(ws, "--apply")
    LEAK_CORPUS.append(("G-3 apply", out + err))
    text = list_path(ws).read_text(encoding="utf-8")
    baks = backups(ws)
    ok = (rc_p == 0 and "would be made" in out_p and rc == 0
          and block_of(text, NEUTRAL_HDR) == ["Person A"] and text.split("\n")[0] == MARKER
          and len(baks) == 1 and baks[0].read_text(encoding="utf-8") == old
          and mode_of(baks[0]) == 0o600 and BAK_RE.search(baks[0].name) is not None
          and baks[0].name.startswith(LIST_NAME + ".bak."))
    report("G-3 AC-1 unowned: a legacy list (a hand comment and Person A, no marker): exit 0; "
           "Person A under neutral; one backup with the old bytes, 0600, named <list>.bak.<stamp>",
           ok, f"preview-exit={rc_p} exit={rc} neutral={block_of(text, NEUTRAL_HDR)} "
               f"backups={[b.name[len(LIST_NAME):] for b in baks]}; out: {flat(out)}")


def arm_g4():
    old = "Person A\n"
    ws = make_ws("g4", [client(), work_org([])], list_text=old)
    rc_p, out_p, err_p = gen(ws)
    LEAK_CORPUS.append(("G-4 preview", out_p + err_p))
    ok_p = (rc_p == 0 and "--apply would refuse: an employer or client organization carries no "
            "protection entry" in out_p and list_path(ws).read_text(encoding="utf-8") == old)
    report("G-4 preview of an unmigrated record: exit 0, the refusal reported, nothing written",
           ok_p, f"exit={rc_p}; out: {flat(out_p)}")
    rc, out, err = gen(ws, "--apply")
    LEAK_CORPUS.append(("G-4 apply", out + err))
    ok = (rc == 2 and out.startswith("refused: ") and "organization 2 (employer, active)" in out
          and list_path(ws).read_text(encoding="utf-8") == old and not backups(ws)
          and not leftovers(ws))
    report("G-4 AC-1 unmigrated: an employer record with no protection: --apply exit 2; the list "
           "bytes unchanged; no backup", ok,
           f"exit={rc}; backups={len(backups(ws))}; leftovers={leftovers(ws)}; out: {flat(out)}")


def arm_g5():
    ws = make_ws("g5", [client()])
    new_repo(ws)
    rc, out, _err = gen(ws, "--apply")
    ok = rc == 2 and "inside a git work tree" in out and not list_path(ws).exists() \
        and not backups(ws) and not leftovers(ws)
    report("G-5 AC-1 backup in a git work tree: the instance folder inside a git init tree: "
           "--apply exit 2; nothing written", ok, f"exit={rc}; out: {flat(out)}")


def arm_g6():
    ws = make_ws("g6", [client()])
    target = ws / "elsewhere.txt"
    target.write_text("Person A\n", encoding="utf-8")
    os.symlink(target, list_path(ws))
    rc, out, _err = gen(ws, "--apply")
    ok = (rc == 2 and "symbolic link" in out and os.path.islink(list_path(ws))
          and target.read_text(encoding="utf-8") == "Person A\n" and not backups(ws))
    report("G-6 a symlinked list: --apply exit 2; the link and its target unchanged", ok,
           f"exit={rc}; out: {flat(out)}")


def arm_g7_g8():
    """G-7 and G-8, with their --check halves C-5 runs over."""
    results = {}
    ws7 = make_ws("g7", [client([entry("name", HASH_VALUE, "high")])])
    ws8 = make_ws("g8", [(CLIENT_FILE, client()[1].replace("lifecycle_state: active\n",
                                                           "lifecycle_state: bogus\n", 1))])
    for arm, ws, cls in (("G-7", ws7, "value"), ("G-8", ws8, "discovery")):
        outs = []
        for mode in ((), ("--apply",)):
            rc, out, err = gen(ws, *mode)
            LEAK_CORPUS.append((f"{arm} {'apply' if mode else 'preview'}", out + err))
            outs.append((rc, out, err))
        ok = all(rc == 3 and out == f"INPUT-FAILURE class={cls}\n" and err == "" for rc, out, err in outs)
        nothing = not list_path(ws).exists() and not leftovers(ws) and not backups(ws)
        what = ("a value with a '#' (written directly)" if arm == "G-7"
                else "one defective candidate under _config/ (lifecycle_state outside the enum)")
        report(f"{arm} {what}: preview and --apply exit 3 with only INPUT-FAILURE class={cls}; "
               f"nothing written", ok and nothing,
               "; ".join(f"exit={rc} out={out!r} err={flat(err, 120)!r}" for rc, out, err in outs))
        results[arm] = (ws, cls)
    return results


def arm_g7b():
    ws = make_ws("g7b", [client([entry("name", "  " + CLIENT_NAME + "  ", "high")])])
    rc, out, _err = gen(ws, "--apply")
    text = list_path(ws).read_text(encoding="utf-8") if list_path(ws).exists() else ""
    ok = rc == 0 and block_of(text, hdr(CLIENT_ID, "high")) == [CLIENT_NAME] and "  " + CLIENT_NAME not in text
    report("G-7b padding is trimmed by the composer's own reader before the value check, so a "
           "padded quoted value is written trimmed (exit 0); the design's padding sub-case of G-7 "
           "is unreachable through the record reader (Deviation Log)", ok,
           f"exit={rc}; block={block_of(text, hdr(CLIENT_ID, 'high'))}")


def arm_g9():
    ws = make_ws("g9", [client([entry("name", CLIENT_NAME, "high")], state="closed"),
                        work_org([entry("name", WORK_ORG_NAME, "high")], state="archived")])
    rc, out, _err = gen(ws, "--apply")
    text = list_path(ws).read_text(encoding="utf-8") if list_path(ws).exists() else ""
    ok = (rc == 0 and block_of(text, hdr(CLIENT_ID, "high")) == [CLIENT_NAME]
          and block_of(text, hdr(WORK_ORG_ID, "high")) == [WORK_ORG_NAME]
          and "(client, closed)" in out and "(employer, archived)" in out)
    report("G-9 AC-4: a closed and an archived organization keep their entries in their own blocks",
           ok, f"exit={rc}; headers={headers(text)}; out: {flat(out)}")


def arm_g10():
    ws = make_ws("g10", [client()])
    rc1, _o, _e = gen(ws, "--apply")
    first = list_path(ws).read_text(encoding="utf-8") if list_path(ws).exists() else ""
    write_record(ws, client([entry("name", CLIENT_NAME, "high")]))
    rc2, out2, _e2 = gen(ws, "--apply")
    second = list_path(ws).read_text(encoding="utf-8") if list_path(ws).exists() else ""
    entries = lambda t: {line for line in t.split("\n") if line and not line.startswith("#")}
    ok = (rc1 == 0 and rc2 == 0 and block_of(second, NEUTRAL_HDR) == [CLIENT_DOMAIN]
          and hdr(CLIENT_ID, "fuzzy") not in headers(second) and entries(first) <= entries(second)
          and "demote 1" in out2)
    report("G-10 an entry removed from a record moves to neutral; every earlier entry survives", ok,
           f"exit={rc1}/{rc2}; neutral={block_of(second, NEUTRAL_HDR)}; out: {flat(out2)}")


def arm_g11():
    ws = make_ws("g11", [client()])
    gen(ws, "--apply")
    with open(list_path(ws), "a", encoding="utf-8") as fh:
        fh.write("Person A\n")
    after_append = list_path(ws).read_bytes()
    rc_c, out_c, err_c = gen(ws, "--check")
    rc_a, out_a, _e = gen(ws, "--apply")
    text = list_path(ws).read_text(encoding="utf-8")
    ok = (rc_c == 0 and not any(r.startswith("STALE") for r in rows(out_c)) and err_c == ""
          and block_of(text, NEUTRAL_HDR) == ["Person A"] and rc_a == 0
          and list_path(ws).read_bytes() == after_append and not backups(ws))
    report("G-11 an extractor-style append lands under neutral: --check is not STALE, and --apply "
           "has nothing to write", ok,
           f"check-exit={rc_c} rows={rows(out_c)}; apply-exit={rc_a}; out: {flat(out_a)}")


def arm_g12():
    ws = make_ws("g12", config=False, instance=False)
    rc_a, out_a, _e = gen(ws, "--apply")
    rc_c, out_c, err_c = gen(ws, "--check")
    want = ("DENOM\torganizations=0\theads=0\temployer-or-client-heads=0\tentries=0\tneutral=0"
            "\troster-unassigned=0\tlist=absent")
    ok = (rc_a == 0 and "no Organization records" in out_a and not (ws / "pmo-instance").exists()
          and rc_c == 0 and rows(out_c) == [want] and err_c == "")
    report("G-12 zero records on a fresh clone (no _config/, no instance folder): --apply exit 0 and "
           "writes nothing; --check prints the DENOM row alone (organizations=0), exit 0", ok,
           f"apply-exit={rc_a} check-exit={rc_c} rows={rows(out_c)}")


def arm_g13():
    ws = make_ws("g13", [client()], instance=False)
    rc_c, out_c, err_c = gen(ws, "--check")
    CHECK_CORPUS.append(("G-13 check", out_c + err_c))
    rc_a, out_a, err_a = gen(ws, "--apply")
    ok = (rc_c == 1 and any(r.startswith("STALE\treason=list-absent\t") for r in rows(out_c))
          and rc_a == 3 and out_a == "INPUT-FAILURE class=instance\n" and err_a == ""
          and not (ws / "pmo-instance").exists())
    report("G-13 records but no instance folder: --check STALE reason=list-absent, exit 1; --apply "
           "exit 3 (class=instance) and creates no folder", ok,
           f"check-exit={rc_c} rows={rows(out_c)}; apply-exit={rc_a} out={out_a!r}")


def arm_g14():
    ws = make_ws("g14", [client()])
    gen(ws, "--apply")
    before = list_path(ws).read_bytes()
    write_record(ws, client([entry("name", CLIENT_NAME, "high"), entry("domain", CLIENT_DOMAIN, "fuzzy"),
                             entry("alias", "Example Client Co", "high")]))
    rc, out, _e = gen(ws, "--apply")
    after = list_path(ws).read_bytes()
    ok = rc == 0 and after != before and not backups(ws) and "the backup: not needed" in out
    report("G-14 a generated list, then one record entry added: --apply changes the bytes and "
           "makes no backup", ok, f"exit={rc}; changed={after != before}; backups={len(backups(ws))}")


def arm_g15():
    ws = make_ws("g15", [client()])
    gen(ws, "--apply")
    lines = list_path(ws).read_text(encoding="utf-8").split("\n")
    old = "\n".join(lines[:3] + ["# a hand note"] + lines[3:])
    list_path(ws).write_text(old, encoding="utf-8")
    rc, out, _e = gen(ws, "--apply")
    baks = backups(ws)
    text = list_path(ws).read_text(encoding="utf-8")
    ok = (rc == 0 and len(baks) == 1 and baks[0].read_text(encoding="utf-8") == old
          and mode_of(baks[0]) == 0o600 and "# a hand note" not in text)
    report("G-15 a generated list with one hand comment added: --apply makes a backup holding the "
           "old bytes (0600)", ok, f"exit={rc}; backups={len(baks)}; out: {flat(out)}")


# --------------------------------------------------------------------------- #
# C arms: --check, the primitive Check 84 runs.
# --------------------------------------------------------------------------- #

def arm_c1():
    current = "\n".join([MARKER, *GENERATED_COMMENTS, NEUTRAL_HDR]) + "\n"
    for state in ("active", "closed", "archived"):
        ws = make_ws(f"c1-{state}", [client([], state=state)], list_text=current)
        rc, out, err = gen(ws, "--check")
        CHECK_CORPUS.append((f"C-1 {state}", out + err))
        rs = rows(out)
        ok = (rc == 1 and f"MISSING\trelationship=client\tstate={state}" in rs
              and not any(r.startswith("STALE") for r in rs) and rs[0].startswith("DENOM\t")
              and err == "")
        report(f"C-1 AC-3 missing: a {state} client with no entry beside a current list: --check "
               f"exit 1, MISSING relationship=client state={state}", ok, f"exit={rc} rows={rs}")


def arm_c2():
    ws = make_ws("c2", [client()])
    gen(ws, "--apply")
    write_record(ws, client([entry("name", CLIENT_NAME, "high"), entry("domain", CLIENT_DOMAIN, "fuzzy"),
                             entry("alias", "Example Client Co", "high")]))
    rc, out, err = gen(ws, "--check")
    CHECK_CORPUS.append(("C-2", out + err))
    rs = rows(out)
    denom = rs[0].split("\t") if rs else []
    fields = [f.split("=", 1)[0] for f in denom[1:]]
    ok = (rc == 1 and any(r.startswith("STALE\treason=differs\twould-add=1\t") for r in rs)
          and fields == ["organizations", "heads", "employer-or-client-heads", "entries", "neutral",
                         "roster-unassigned", "list"] and err == "")
    report("C-2 AC-3 stale: generate, then add one record entry: --check exit 1, STALE reason=differs "
           "would-add=1; the DENOM row carries its seven fields", ok, f"exit={rc} rows={rs}")


def arm_c3():
    ws_a = make_ws("c3-absent", [client()])
    rc_a, out_a, err_a = gen(ws_a, "--check")
    ws_l = make_ws("c3-legacy", [client()], list_text="Person A\n")
    rc_l, out_l, err_l = gen(ws_l, "--check")
    CHECK_CORPUS.extend([("C-3 absent", out_a + err_a), ("C-3 legacy", out_l + err_l)])
    ok = (rc_a == 1 and any(r.startswith("STALE\treason=list-absent\t") for r in rows(out_a))
          and rc_l == 1 and any(r.startswith("STALE\treason=legacy-list\t") for r in rows(out_l))
          and rows(out_l)[0].endswith("\tlist=legacy"))
    report("C-3 records with no list / with a legacy list: STALE reason=list-absent / legacy-list",
           ok, f"absent: exit={rc_a} rows={rows(out_a)}; legacy: exit={rc_l} rows={rows(out_l)}")


def arm_c4():
    hits = [(arm, word) for arm, text in CHECK_CORPUS for word in FORBIDDEN if word in text]
    report(f"C-4 leak arm: {len(CHECK_CORPUS)} --check outputs carry no organization id, record "
           f"file name or protection value", not hits and len(CHECK_CORPUS) >= 6,
           f"hits={hits}")


def arm_c5(g78):
    for arm, (ws, cls) in g78.items():
        rc, out, err = gen(ws, "--check")
        ok = (rc == 3 and out == f"INPUT-FAILURE class={cls}\n" and err == ""
              and not any(word in out + err for word in FORBIDDEN))
        report(f"C-5 the {arm} fixture under --check: exactly one INPUT-FAILURE class={cls} line, "
               f"nothing on stderr, no id, file name or value", ok, f"exit={rc} out={out!r} err={err!r}")


def arm_c6():
    hits = [(arm, word) for arm, text in LEAK_CORPUS for word in FORBIDDEN if word in text]
    covered = sorted({arm.split()[0] for arm, _t in LEAK_CORPUS})
    record = (SBX / "g" / "g1" / "projects" / "_config" / CLIENT_FILE).read_text(encoding="utf-8")
    control = CLIENT_ID in record and CLIENT_NAME in record
    report(f"C-6 preview and --apply over {', '.join(covered)} ({len(LEAK_CORPUS)} runs, stdout and "
           f"stderr) carry no organization id, record file name or value; control: the fixture's "
           f"own record carries the id", not hits and control and covered == ["G-1", "G-3", "G-4", "G-7", "G-8"],
           f"hits={hits} control={control} covered={covered}")


# --------------------------------------------------------------------------- #
# P arms: one generated list, six readers.
# --------------------------------------------------------------------------- #

_CHECK25_SH = r'''
set -u
_nf_clean=$(/usr/bin/grep -vE '^[[:space:]]*(#|$)' "$1" 2>/dev/null) || _nf_clean=""
[[ -n "$_nf_clean" ]] || exit 3
/usr/bin/grep -nFf <(printf '%s\n' "$_nf_clean") "$2" >/dev/null 2>&1
'''

_INTAKE_SH = r'''
set -u
grep -vE '^[[:space:]]*(#|$)' "$1" > "$3" || exit 3
[ -s "$3" ] || exit 3
grep -iF -f "$3" "$2" >/dev/null
'''

_AWK_RUN_BLOCK = r'''
  !on && $0 ~ /^[[:space:]]+run: \|[[:space:]]*$/ { on = 1; ind = match($0, /[^ ]/) + 1; next }
  on { if ($0 ~ /^[[:space:]]*$/) { print ""; next }
       if (match($0, /[^ ]/) <= ind) exit
       print substr($0, ind + 1) }'''


def read_all(registry, body):
    """{reader name: verdict} for `body`, over a registry of (name, reader) rows. A reader is
    one row: adding a consumer of the list adds a row, and every arm over that registry then
    grades it."""
    return {name: reader(body) for name, reader in registry}


class Readers:
    """The whole-list readers: each reads every entry of the list, whoever owns it."""

    def __init__(self, needles_text):
        self.registry = (("commit hook", self.commit_hook), ("push guard", self.push_guard),
                         ("CI block", lambda body: self.ci_block_run(body)[0]),
                         ("filing guard", self.filing_guard), ("Check 25", self.check25),
                         ("intake-desk", self.intake))
        self.needles_text = needles_text
        self.n = 0
        self.ci_block = TMP / "ci-run-block.sh"
        rc, out, err = run(["/usr/bin/awk", _AWK_RUN_BLOCK, WORKFLOW], SBX, env_for(SBX))
        if rc != 0:
            raise SuiteError(f"awk could not extract the CI run block: {flat(err, 200)}")
        self.ci_block.write_text(out, encoding="utf-8")
        self.push_repo = SBX / "p" / "push"
        new_repo(self.push_repo)
        (self.push_repo / "base.txt").write_text("base\n", encoding="utf-8")
        git(self.push_repo, "add", "base.txt")
        git(self.push_repo, "commit", "-q", "-m", "base")
        self.push_base = git(self.push_repo, "rev-parse", "HEAD")
        git(self.push_repo, "update-ref", "refs/remotes/origin/main", self.push_base)
        new_repo(CI_REPO)
        # The CI block refuses a pushed commit that does not carry the in-repo home guard.
        for rel in ("core/hooks/git-pre-push-pii.sh", "core/hooks/git-pre-commit-pii.sh",
                    "core/hooks/git-pre-commit-homes.sh", "core/deploy/lib-instance-path.sh"):
            (CI_REPO / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(GEOM / rel, CI_REPO / rel)
        git(CI_REPO, "add", "core")
        git(CI_REPO, "commit", "-q", "-m", "base")
        self.ci_base = git(CI_REPO, "rev-parse", "HEAD")
        git(CI_REPO, "update-ref", "refs/remotes/origin/main", self.ci_base)
        (TMP / "ci").mkdir()

    def _commit_on_base(self, repo, base, body):
        git(repo, "checkout", "-q", "--detach", base)
        (repo / "note.txt").write_text(body + "\n", encoding="utf-8")
        git(repo, "add", "note.txt")
        git(repo, "commit", "-q", "-m", "note")
        return git(repo, "rev-parse", "HEAD")

    @staticmethod
    def _verdict(rc, flagged_rc, clean_rc=0, flagged=True):
        if rc == flagged_rc and flagged:
            return "flagged"
        if rc == clean_rc:
            return "clean"
        return f"error(exit {rc})"

    def commit_hook(self, body):
        self.n += 1
        repo = SBX / "p" / f"commit-{self.n}"
        new_repo(repo)
        (repo / "note.txt").write_text(body + "\n", encoding="utf-8")
        git(repo, "add", "note.txt")
        rc, _out, _err = run(["/bin/bash", "-p", GEOM_HOOKS / "git-pre-commit-pii.sh"], repo, env_for(SBX))
        return self._verdict(rc, 1)

    def push_guard(self, body):
        sha = self._commit_on_base(self.push_repo, self.push_base, body)
        rc, _out, _err = run(["/bin/bash", "-p", GEOM_HOOKS / "git-pre-push-pii.sh", "origin", "origin"],
                             self.push_repo, env_for(SBX), stdin=f"refs/heads/x {sha} refs/heads/x {ZEROS}\n")
        return self._verdict(rc, 1)

    def ci_block_run(self, body, secret=True):
        sha = self._commit_on_base(CI_REPO, self.ci_base, body)
        summary = TMP / "ci" / "summary"
        summary.write_text("", encoding="utf-8")
        extra = {"PUSHED_REF": "refs/heads/feat", "BEFORE_SHA": ZEROS, "AFTER_SHA": sha,
                 "DEFAULT_BRANCH": "main", "GITHUB_STEP_SUMMARY": summary, "RUNNER_TEMP": TMP / "ci"}
        if secret:
            extra["PII_NEEDLES"] = self.needles_text
        rc, _out, _err = run(["/bin/bash", self.ci_block], CI_REPO, env_for(CI_WS, **extra))
        text = summary.read_text(encoding="utf-8")
        return self._verdict(rc, 1, flagged="found private data in this push" in text), text

    def filing_guard(self, body):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {
            "command": f'gh issue create --repo owner/public-repo --title T --body "{body}"'}})
        rc, _out, err = run(["/bin/bash", FG_HOOKS / "block-scope-segregation.sh"], SBX,
                            env_for(SBX, home=FG), stdin=payload)
        return self._verdict(rc, 2, flagged="BLOCK-SCOPE-SEG-004" in err)

    def _body_file(self, body):
        self.n += 1
        path = TMP / f"body-{self.n}.txt"
        path.write_text(body + "\n", encoding="utf-8")
        return path

    def check25(self, body):
        rc, _o, _e = run(["/bin/bash", "-c", _CHECK25_SH, "c25", list_path_parity(), self._body_file(body)],
                         SBX, env_for(SBX))
        return self._verdict(rc, 0, clean_rc=1)

    def intake(self, body):
        rc, _o, _e = run(["/bin/bash", "-c", _INTAKE_SH, "intake", list_path_parity(), self._body_file(body),
                          TMP / f"needles-{self.n}.txt"], SBX, env_for(SBX))
        return self._verdict(rc, 0, clean_rc=1)


def list_path_parity():
    return SBX / "pmo-instance" / LIST_NAME


def arm_parity():
    (SBX / "projects" / "_config").mkdir(parents=True)
    (SBX / "pmo-instance").mkdir()
    write_record(SBX, client())
    rc, out, _err = gen(SBX, "--apply")
    if rc != 0 or not list_path_parity().exists():
        report("P precondition: the parity list is generated in the sandbox workspace", False,
               f"exit={rc}; out: {flat(out)}")
        return
    text = list_path_parity().read_text(encoding="utf-8")
    header_line = hdr(CLIENT_ID, "high")
    report("P precondition: the parity list is generated, and the P-4 body is one of its header lines",
           header_line in text.split("\n"))
    try:
        readers = Readers(text)
    except SuiteError as exc:
        report("P precondition: the reader fixtures were built", False, str(exc))
        return
    report("P precondition: the CI run block was extracted from the workflow",
           "git-pre-push-pii.sh pii-base pii-base" in readers.ci_block.read_text(encoding="utf-8"))
    total = len(readers.registry)
    cases = (
        ("P-1", "AC-2 planted", f"Kickoff notes for {CLIENT_NAME} this week", total, set()),
        ("P-2", "case variant", f"kickoff notes for {CLIENT_NAME.lower()} this week", total - 1,
         {"Check 25"}),
        ("P-3", "control body with no planted string", "Kickoff notes for the team this week", 0, None),
        ("P-4", "a body that is only a header line", header_line, 0, None),
    )
    for arm, what, body, want, unflagged in cases:
        try:
            verdicts = read_all(readers.registry, body)
        except SuiteError as exc:
            report(f"{arm} {what}", False, str(exc))
            continue
        flagged = {k for k, v in verdicts.items() if v == "flagged"}
        errors = {k: v for k, v in verdicts.items() if v not in ("flagged", "clean")}
        ok = len(flagged) == want and not errors
        if unflagged is not None:
            ok = ok and set(verdicts) - flagged == unflagged
        report(f"{arm} {what}: {want}/{total} readers flag it", ok,
               "; ".join(f"{k}={v}" for k, v in verdicts.items()))
    try:
        verdict, summary = readers.ci_block_run(cases[0][2], secret=False)
    except SuiteError as exc:
        report("P-1 control: the CI block with the secret unset", False, str(exc))
    else:
        report("P-1 control: with the PII_NEEDLES secret unset the CI block passes the planted body and "
               "says the needle tier is dormant, so its flag above came from the secret",
               verdict == "clean" and "PII_NEEDLES secret is unset" in summary,
               f"verdict={verdict}; summary: {flat(summary)}")


# --------------------------------------------------------------------------- #
# P-S and P-F: the organization scans. Three organizations; the destination is the first one's.
# --------------------------------------------------------------------------- #

PS_HEAD, PS_B, PS_C = "org-a", "org-b", "org-c"
PS_ALLOWED = "Permitted Phrase"
PS_ENTRIES = {
    PS_HEAD: ("OrgA Own Entry", "Everyone Holds This", "Harbor Annex Migration", "AM", "A1", "am.example", "&"),
    PS_B: ("OrgB Only Entry", "Everyone Holds This", "Annex Migration", "Pair Holds This",
           "\u00c9cole Exemple", PS_ALLOWED, "AM Holdings", "Example AM Works", "A1 Holdings",
           "Kite-AM Works", "AM. Works", "am.example Unit", "Amber Works", "Kite Example Holdings",
           "Kite Team", "A10 Works", "\u00c9am Works", "E\u0301am Trust", "Q\u0301am Works", "kite.am",
           "mail.am.example", "AM, Trust", "Kite & Lark", "Vale Works"),
    PS_C: ("OrgC Only Entry", "Pair Holds This"),
}
PS_FUZZY = {PS_HEAD: ("Vale",)}      # entries held at the lower confidence
# (arm, what the text carries, the text, whether every organization-aware reader flags it)
PS_CASES = (
    ("S-1", "a value the destination's organization and another both hold",
     "status: Everyone Holds This, on track", False),
    ("S-2", "another organization's value contained in one of the destination's own entries",
     "status: Annex Migration, on track", False),
    ("S-3", "a value two other organizations both hold", "status: Pair Holds This, on track", False),
    ("S-4", "a high entry only another organization holds",
     "status: OrgB Only Entry, on track", True),
    ("S-5", "the destination organization's own entry", "status: OrgA Own Entry, on track", False),
    ("S-6", "another organization's entry in a different case, accented letter included",
     "status: \u00e9COLE eXEMPLE, on track", True),
    ("S-7", "another organization's entry on an allowlisted line",
     f"status: {PS_ALLOWED}, on track", False),
    ("S-8", "another organization's entry wrapped over two lines",
     "status: OrgB Only\nEntry, on track", True),
    # The destination's own entries AM, A1 and am.example, in another organization's.
    ("S-9", "an own entry of two letters is the first word", "status: AM Holdings, on track", False),
    ("S-10", "an own entry is a word after one that holds it", "status: Example AM Works, on track", False),
    ("S-11", "an own entry with a digit is the first word", "status: A1 Holdings, on track", False),
    ("S-12", "an own entry stands beside a hyphen", "status: Kite-AM Works, on track", False),
    ("S-13", "an own entry stands beside a dot that is no domain's", "status: AM. Works, on track", False),
    ("S-14", "an own domain is the first word", "status: am.example Unit, on track", False),
    ("S-15", "an own entry starts a longer word", "status: Amber Works, on track", True),
    ("S-16", "an own entry is in the middle of a longer word", "status: Kite Example Holdings, on track", True),
    ("S-17", "an own entry ends a longer word", "status: Kite Team, on track", True),
    ("S-18", "an own entry with a digit starts a longer number", "status: A10 Works, on track", True),
    ("S-19", "an own entry follows an accented letter", "status: \u00c9am Works, on track", True),
    ("S-20", "an own entry follows a letter and its accent", "status: E\u0301am Trust, on track", True),
    ("S-21", "an own entry follows an accent no single letter holds", "status: Q\u0301am Works, on track", True),
    ("S-22", "an own entry is one part of a domain", "status: kite.am, on track", True),
    ("S-23", "an own domain is part of a longer one", "status: mail.am.example, on track", True),
    ("S-24", "an own entry stands beside a comma", "status: AM, Trust, on track", False),
    ("S-25", "an own entry with no letter or digit stands in it", "status: Kite & Lark, on track", True),
    ("S-26", "an own fuzzy entry is the first word", "status: Vale Works, on track", False),
)


class OrgReaders:
    """The organization-aware readers: each scans for the entries of every organization but the
    one that owns the destination."""

    def __init__(self):
        self.ws = make_ws("ps", [
            (f"organization-{oid}.md",
             org_record(oid, f"Organization {oid[-1].upper()}", "client",
                        [entry("name", value, "high") for value in values]
                        + [entry("name", value, "fuzzy") for value in PS_FUZZY.get(oid, ())]))
            for oid, values in PS_ENTRIES.items()])
        rc, out, err = gen(self.ws, "--apply")
        if rc != 0:
            raise SuiteError(f"the three-organization list was not generated: {flat(out + err, 200)}")
        shutil.copytree(FG / ".claude", self.ws / ".claude")
        self.hooks = self.ws / ".claude" / "hooks"
        self.allowlist = self.ws / ".claude" / "scope-segregation-allowlist.txt"
        self.allowlist.write_text(f"# suite allowlist\n{PS_ALLOWED}\n", encoding="utf-8")
        config = self.ws / ".config" / "pmo-platform"
        config.mkdir(parents=True)
        (config / "operator.toml").write_text(
            "[identity]\noperator_name = \"Suite Operator\"\n"
            "[trackers.mine]\nplatform = \"github-issues\"\nidentifier = \"owner/private-repo\"\n"
            f"scope = \"private\"\norganization = \"{PS_HEAD}\"\n", encoding="utf-8")
        for name in ("block-org-write-guard.sh", "lib/scope-guard.sh", "lib/master-enable.sh"):
            shutil.copy2(HOOKS / name, self.hooks / name)
        (self.hooks / ".org-write-guard-mode").write_text("enforce", encoding="utf-8")
        self.record = self.ws / "projects" / "_pmo" / "people" / "someone.md"
        self.record.parent.mkdir(parents=True)
        self.record.write_text(f"---\nentity_type: Person\nperson_id: someone\n"
                               f"owner_org_id: {PS_HEAD}\n---\n\nA line.\n", encoding="utf-8")
        self.registry = (("filing guard, bound private destination", self.filing_guard),
                         ("write guard, one organization's record", self.write_guard),
                         ("scan core", self.scan_core))

    def filing_guard(self, body):
        return self._guard("block-scope-segregation.sh", "BLOCK-SCOPE-SEG-005", "Bash", {
            "command": f'gh issue create --repo owner/private-repo --title T --body "{body}"'})

    def write_guard(self, body):
        return self._guard("block-org-write-guard.sh", "BLOCK-ORG-WRITE-003", "Edit", {
            "file_path": str(self.record), "old_string": "A line.", "new_string": body})

    def _guard(self, hook, rule, tool, tool_input):
        """One guard's answer, asked as a session rooted in the workspace asks it."""
        payload = json.dumps({"tool_name": tool, "tool_input": tool_input, "cwd": str(self.ws)})
        rc, _out, err = run(["/bin/bash", self.hooks / hook], SBX,
                            env_for(self.ws, PMO_SCOPE_GUARD_ROOT=self.ws), stdin=payload)
        return Readers._verdict(rc, 2, flagged=rule in err)

    def scan_core(self, body):
        rc, out, _err = run([PY, self.hooks / "lib" / "org-scan.py", "filing",
                             "--root", self.ws / "projects", "--workspace-root", self.ws,
                             "--needles", list_path(self.ws), "--allowlist", self.allowlist,
                             "--candidates", len(PS_ENTRIES), "--binding", PS_HEAD],
                            SBX, env_for(self.ws), stdin=body + "\n")
        verdict = out.rstrip("\n").split("\t")[:3]
        return {("always", "SEG-005", "cross-high"): "flagged",
                ("allow", "-", "bound"): "clean"}.get(tuple(verdict), f"error(exit {rc})")


def arm_ps():
    try:
        readers = OrgReaders()
    except SuiteError as exc:
        report("P-S precondition: the organization-aware readers' fixture was built", False, str(exc))
        return
    text = list_path(readers.ws).read_text(encoding="utf-8")
    held = {oid: block_of(text, hdr(oid, "high")) for oid in PS_ENTRIES}
    report("P-S precondition: the generated list holds every fixture entry under its organization",
           all(sorted(held[oid]) == sorted(values) for oid, values in PS_ENTRIES.items()),
           f"entries per organization: {[len(v) for v in held.values()]}")
    total = len(readers.registry)
    for arm, what, body, flagged in PS_CASES:
        verdicts = read_all(readers.registry, body)
        want = "flagged" if flagged else "clean"
        report(f"P-S {arm} {what}: {total if flagged else 0}/{total} organization-aware readers flag it",
               set(verdicts.values()) == {want},
               "; ".join(f"{k}={v}" for k, v in verdicts.items()))


def arm_pf():
    core = load("_pn_suite_org_scan", ORG_SCAN)
    entered = []
    inner = core._match_each_line

    def counting(*args):
        entered.append(1)
        return inner(*args)

    core._match_each_line = counting
    needles = [("high", "OrgB Only Entry"), ("fuzzy", "\u039f\u0394\u039f\u03a3")]
    lines = ["a line with no entry on it"] * 400
    try:
        none = core.match_lines(lines, needles)
        report("P-F1 a text no entry occurs in is settled by the whole-text check: the answer is "
               "empty and the line-by-line match is not entered", none == [] and not entered,
               f"answer rows={len(none)}; line-by-line match entered {len(entered)} time(s)")
        hit = core.match_lines(lines + ["here: orgb only entry"], needles)
        report("P-F2 control: one line carrying an entry enters the line-by-line match once, and "
               "that line is the answer",
               hit == [(len(lines), "high", "OrgB Only Entry")] and len(entered) == 1,
               f"answer rows={len(hit)}; line-by-line match entered {len(entered)} time(s)")
    finally:
        core._match_each_line = inner
    # The capital sigma lowers to a different letter at the end of a word than inside one, so a
    # fold that kept the two apart would miss the entry in the second text and not in the first.
    texts = ["\u039f\u0394\u039f\u03a3 2", "\u039f\u0394\u039f\u03a3\u0391"]
    report("P-F3 the fold does not depend on a letter's neighbours",
           [len(core.match_lines([t], needles)) for t in texts] == [1, 1])
    # The matching rule, stated a second way: one expression over the whole text. The module works
    # line by line so that it can say which lines a match spans; the two must agree on every text.
    rule = re.compile(r"[^\S\n]*\n[^\S\n]*(?:>[^\S\n]*)*(?=\S)|[^\S\n]+")

    def by_rule(text, value):
        return rule.sub(" ", core._fold(value)) in rule.sub(" ", core._fold(text))

    def by_module(text, value):
        return bool(core.match_lines(text.split("\n"), [("high", value)]))

    name = "OrgB Only Entry"
    forms = {gap: True for gap in (" ", "\n", "\n  ", "\n> ", "  ", "\t", "\u00a0", "\r\n")}
    forms.update({gap: False for gap in ("\n\n", "\n- ", "\n# ")})
    wrong = [gap for gap, hit in forms.items()
             if {by_rule(f"> The OrgB Only{gap}Entry.", name),
                 by_module(f"> The OrgB Only{gap}Entry.", name)} != {hit}]
    report(f"P-F4 the rule and the module give the wanted answer on {len(forms)} spacings", not wrong,
           f"wrong: {wrong!r}")
    rng, seen, differ = random.Random(1), [0, 0], []
    gaps = [" "] * 4 + list(forms) + ["\n \n", "\n>\n> ", "\n>> ", " \n\t> > ", "-", "\u2003"]
    for _ in range(4000):
        text = "".join(rng.choice(("orgb", "OrgB", "ONLY", "Only", "entry", "Entry", "x"))
                       + rng.choice(gaps) for _ in range(rng.randint(2, 9)))
        for value in (name, "only entry", "OrgB  Only", "entry"):
            hit = by_module(text, value)
            seen[hit] += 1
            if hit != by_rule(text, value):
                differ.append((text, value))
    report("P-F5 the rule and the module agree on generated texts, some with the entry and some "
           "without", not differ and min(seen) > 500, f"misses={seen[0]} hits={seen[1]} "
           f"differ={len(differ)} first={differ[:1]!r}")
    report("P-F7 an entry with no word in it matches nothing",
           core.match_lines(["a line of text"], [("high", "\u00a0")]) == [])


PN_RECORD = "---\nentity_type: Organization\norganization_id: org-x\nlifecycle_state: active\n---\n\nText.\n"
_PN_TYPE = "entity_type: Organization\n"


def _pn_typed(line):
    return PN_RECORD.replace(_PN_TYPE, line)


# (what the file is, its content); None stands for a dead link. Each is tried under a slug name
# and under a name that is not one.
PN_FILES = (
    ("a record", PN_RECORD), ("a record with CRLF line ends", PN_RECORD.replace("\n", "\r\n")),
    ("a record with CR line ends", PN_RECORD.replace("\n", "\r")),
    ("a record with a Unicode line separator", PN_RECORD.replace("\n", "\u2028")),
    ("a blank line before the fence", "\n" + PN_RECORD),
    ("blanks, tabs and blank lines before it", " \n\t\n\f\n" + PN_RECORD),
    ("a byte-order mark before it", "\ufeff" + PN_RECORD),
    ("both before it", "\ufeff\n\n" + PN_RECORD),
    ("text before it", "Text\n" + PN_RECORD),
    ("a no-break space line before it", "\u00a0\n" + PN_RECORD),
    ("a separator character before it", "\x1c" + PN_RECORD),
    ("an indented fence", "  " + PN_RECORD), ("four dashes", "-" + PN_RECORD),
    ("a fence never closed", "---\n" + _PN_TYPE),
    ("the British spelling", _pn_typed("entity_type: ORGANISATION\n")),
    ("late, in the British spelling", "\n" + _pn_typed("entity_type: organisation\n")),
    ("a quoted type", _pn_typed("entity_type: 'Organization'\n")),
    ("a quoted type and a comment", _pn_typed('entity_type: "Organization" # note\n')),
    ("a comment for a type", _pn_typed("entity_type: # Organization\n")),
    ("one quote after the type", _pn_typed('entity_type: Organization"\n')),
    ("one quote before it", _pn_typed("entity_type: 'Organization\n")),
    ("a quote after it, then a comment", _pn_typed('entity_type: Organization" # note\n')),
    ("two kinds of quote, with blanks", _pn_typed("entity_type: \"' Organization '\"\n")),
    ("curly quotes", _pn_typed("entity_type: \u201cOrganization\u201d\n")),
    ("one curly quote", _pn_typed("entity_type: Organization\u2019\n")),
    ("late, with a stray quote", "\n" + _pn_typed('entity_type: Organization"\n')),
    ("the plural", _pn_typed("entity_type: Organizations\n")),
    ("the British plural, one quote", _pn_typed('entity_type: "organisations\n')),
    ("a longer word", _pn_typed("entity_type: Organizational\n")),
    ("a quote inside the word", _pn_typed("entity_type: Organi'zation\n")),
    ("quotes and no word", _pn_typed("entity_type: \"'\n")),
    ("another type", _pn_typed("entity_type: Person\n")),
    ("another type, late", "\n" + _pn_typed("entity_type: Person\n")),
    ("two types, a record's second", _pn_typed("entity_type: Person\n" + _PN_TYPE)),
    ("an id and no type", _pn_typed("")), ("an id and an empty type", _pn_typed("entity_type:\n")),
    ("an id and no type, late", "\n" + _pn_typed("")),
    ("an indented id", _pn_typed("").replace("organization_id", "  organization_id")),
    ("a type below the block", "---\ntitle: x\n---\n" + _PN_TYPE + "organization_id: x\n"),
    ("a note that quotes a record", "A note.\n\n" + PN_RECORD), ("a note", "Agenda.\n\n- One\n"),
    ("the two fields and no fence", _PN_TYPE + "organization_id: x\n"),
    ("an empty file", ""), ("blank lines", " \n\n"), ("a byte-order mark alone", "\ufeff"),
    ("a no-break space alone", "\u00a0\n"), ("a separator character alone", "\x1c"),
    ("a record saved as UTF-16", PN_RECORD.encode("utf-16")), ("a note with a NUL", b"Text\0 more\n"),
    ("a record with a NUL below it", PN_RECORD.encode() + b"\0"),
    ("another type with a NUL", _pn_typed("entity_type: Person\n").encode() + b"\0"),
    ("a note with one stray byte", b"One \xff byte\n"), ("a dead link", None)) + tuple(
    (f"another page with {keys!r}", f"---\nentity_type: Portfolio\n{keys}---\n\nText.\n") for keys in (
        "owner_org_id: org-y\n", "owner_org_id: 'org-y'  # its owner\n", "owner_org_id: \u201cORG-Y\u201d\n",
        "owner_org_id: neutral\n", "owner_org_id: \"Neutral\"\n", "owner_org_id:\n", "owner_org_id: null\n",
        "owner_org_id: ~\n", "owner_org_id: # none\n", "owner_org_id: \"\"\n", "owner_org_id: org y\n",
        "owner_org_id: \u00d3rg\n", "organization_id: org-x\nowner_org_id: org-y\n",
        "organization_id: org-x\nowner_org_id: Org-X\n", "owner_org_id:\nowner_org_id: org-y\n",
        "owner_org_id: org-y\nowner_org_id: org-z\n", "  owner_org_id: org-y\n", "# owner_org_id: org-y\n",
        "owner_org_id : org-y\n", "Owner_org_id: org-y\n", "---\nowner_org_id: org-y\n")) + (
    ("another page, late", "\n---\nentity_type: Portfolio\nowner_org_id: org-y\n---\n"),
    ("another page, its fence never closed", "---\nentity_type: Portfolio\nowner_org_id: org-y\n"),
    ("a note that quotes the keys", "Keys:\nowner_org_id: org-y\norganization_id: org-z\n"))
# (where a good record stands, what a survey should say)
PN_PLACES = (("_config/x.md", "1"), ("_config/a-folder/x.md", "1"), ("_config/releases/x.md", "0"),
             ("_config/A_Folder/x.md", "0"), ("_config/a-folder/deeper/x.md", "0"),
             ("_config/.x.md", "0"), ("_config/x.txt", "0"), ("elsewhere/x.md", "0"),
             ("_config as a file", "unknown"), ("_config as a dead link", "unknown"),
             ("_config/a-folder as a dead link", "unknown"), ("no _config", "0"))
_PN_HEADER = "# protection: organization=org-a confidence=high"
# Lines somebody meant as a header, none of them one, and lines nobody did.
PN_MEANT = (
    _PN_HEADER.replace("high", "High"), _PN_HEADER.replace("org-a", "Org-B"), _PN_HEADER + " ",
    _PN_HEADER + "\r", " " + _PN_HEADER, _PN_HEADER.replace("# p", "#p"), "# Protection: organization=org-b",
    _PN_HEADER.replace("# protection:", "#\tPROTECTION :"), "# protection:", "#" + _PN_HEADER,
    "### Protection: org-b", _PN_HEADER.replace("protection:", "protection"),
    _PN_HEADER.replace("# ", "#\u00a0"), "\u00a0" + _PN_HEADER, "# organization=org-b", "# Organisation = org-b",
    "# confidence=high", "# org-b CONFIDENCE\u00a0= high", _PN_HEADER.replace("protection", "protecton"),
    "# # protection: organization=org-b", "  # note: organization=org-b")
PN_NOT_MEANT = (
    "protection: organization=org-b", "# Protection entries: see the guide", "# protection of organizations",
    "# high confidence", "#", "# a list for one organization: org-b", "An entry with # confidence=high in it")
PN_LISTS = (
    ("no file", None), ("an empty file", ""), ("no header", "An Entry\n"),
    ("one header", _PN_HEADER + "\nAn Entry\n"),
    ("one organization in two headers", _PN_HEADER + "\nA\n" + _PN_HEADER.replace("high", "fuzzy") + "\nB\n"),
    ("two organizations", _PN_HEADER + "\nA\n" + _PN_HEADER.replace("org-a", "org-b") + "\nB\n"),
    ("the neutral header alone", _PN_HEADER.replace("org-a", "neutral") + "\nA\n"),
    ("the generated line", "# protection-list: generated v1\n" + _PN_HEADER + "\nA\n"),
    ("a comment about protection", "# Protection entries: see the guide\n" + _PN_HEADER + "\nA\n"),
    ("comments that name neither field", "# protected by organization, confidence high\n" + _PN_HEADER + "\nA\n"),
    ("a byte-order mark before a first-line header", "\ufeff" + _PN_HEADER + "\nA\n"),
    ("a byte-order mark before a comment", "\ufeff# A note\n" + _PN_HEADER + "\nA\n"),
    ("a byte-order mark before a near-miss", "\ufeff" + _PN_HEADER.replace("# p", "#p") + "\nA\n"),
    ("saved as UTF-16", (_PN_HEADER + "\nA\n").encode("utf-16")),
    ("a NUL byte at the end", (_PN_HEADER + "\nA\n").encode() + b"\0"),
    ("a stray byte in a header", _PN_HEADER.encode().replace(b"org-a", b"org-\xff") + b"\nA\n"),
) + tuple((f"a good header, then {line!r}", f"{_PN_HEADER}\nA\n{line}\nB\n") for line in PN_MEANT + PN_NOT_MEANT)


def pn_survey(pairs):
    """[(count, tags, list state)] of the shell half's survey for each (projects folder, list)."""
    script = ('set -euo pipefail; . "$1"; shift; while [ "$#" != 0 ]; do org_survey "$1" "$2"; '
              'echo "$OS_COUNT $OS_NAMED $OS_LIST"; shift 2; done')
    rc, out, err = run(["/bin/bash", "-c", script, "survey", HOOKS / "lib" / "org-scan.sh",
                        *(part for pair in pairs for part in pair)], SBX, env_for(SBX))
    if rc != 0 or len(out.splitlines()) != len(pairs):
        raise SuiteError(f"the survey failed (exit {rc}): {flat(err, 200)}")
    return [tuple(line.split()) for line in out.splitlines()]


def pn_composer(root):
    """The composer's count for a folder that holds one file at most, as the survey spells it."""
    notices = []
    try:
        records = ADD_ORG.composer().discover_organization_records(root, notices=notices)
    except ADD_ORG.composer().PortfolioScopeError:
        return "unknown"
    return "1" if records or notices else "0"


def arm_pn():
    base = TMP / "pn"

    def place(name, content):
        path = base / name
        path.parent.mkdir(parents=True)
        if content is None:
            path.symlink_to(base / "nowhere")
        else:
            path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    files = []                                         # (what, projects folder)
    for i, (what, content) in enumerate(PN_FILES):
        for stem in ("a-record", "A_Record"):
            root = f"file-{i}-{stem}"
            place(f"{root}/_config/{stem}.md", content)
            files.append((f"{what}, named {stem}", base / root))
    core = load("_pn_suite_org_scan_pn", ORG_SCAN)
    survey = pn_survey([(root, "") for _what, root in files])
    shell = [row[0] for row in survey]
    composer = [pn_composer(root) for _what, root in files]
    wrong = [f"{what}: shell {a}, composer {b}" for (what, _r), a, b in zip(files, shell, composer) if a != b]
    report(f"P-N1 the shell's count and the composer's agree on {len(files)} files, some a record or a "
           "damaged one and some not", not wrong and min(shell.count("0"), shell.count("1")) >= 20,
           f"0: {shell.count('0')}, 1: {shell.count('1')}; {wrong[:4]}")
    shown = [str(len(core.organizations_shown(root))) for _what, root in files]
    wrong = [f"{what}: shell {row[1]}, core {n}" for (what, _r), row, n in zip(files, survey, shown) if row[1] != n]
    report("P-N6 the shell and the scan core find the same number of organization ids in them",
           not wrong and min(shown.count(n) for n in "012") >= 2,
           f"0: {shown.count('0')}, 1: {shown.count('1')}, 2: {shown.count('2')}; {wrong[:4]}")

    rng, batches, tagged = random.Random(9290), [], base / "a-tagged-list.txt"
    tagged.write_text(_PN_HEADER.replace("org-a", "org-z") + "\nA\n", encoding="utf-8")
    atoms = ["owner_org_id: ", "org-y", "neutral", "owner_org_id: org-z\n", "---", "\n", "\n", "\n", "entity_type: ", "Organization", "organisation", "Person", "organization_id: x\n", "entity_type: Organization\n",
             " ", "\t", "\ufeff", "\r\n", "\r", "\f", "\u2028", "\u00a0", "#", '"', "'", "\u201c", "\u2019",
             "Organizations", "text", ": ", "\x1c"]
    for i in range(6):
        root = base / f"batch-{i}"
        for j in range(60):
            text = rng.choice(("", "\n", "\ufeff", "---\n", "---\n", "---\n", "\n---\n"))
            text += "".join(rng.choice(atoms) for _ in range(rng.randint(0, 9)))
            place(f"batch-{i}/_config/f{j}/{'a-name' if j % 2 else 'A_Name'}.md", text)
        batches.append(root)
    survey = pn_survey([(root, "") for root in batches])
    shell = [row[0] for row in survey]
    composer = [str(sum(ADD_ORG.composer()._organization_candidate(p) is not None for p in root.glob("_config/*/*.md")))
                for root in batches]
    report("P-N2 and on 360 generated files", shell == composer and sum(map(int, composer)) >= 30,
           f"shell {shell}, composer {composer}")
    shown = [str(len(core.organizations_shown(root))) for root in batches]
    report("P-N7 and the same number of ids in the generated files, alone and beside a list that names one",
           [row[1] for row in survey] == shown and len(set(shown)) >= 3
           and [row[1] for row in pn_survey([(root, tagged) for root in batches])]
           == [str(len(core.organizations_shown(root, {"org-z"}))) for root in batches],
           f"shell {[row[1] for row in survey]}, core {shown}")

    wrong = []
    for i, (where, want) in enumerate(PN_PLACES):
        root = base / f"place-{i}"
        root.mkdir()
        if where.endswith("as a file"):
            (root / where.split()[0]).write_text("x\n", encoding="utf-8")
        elif where.endswith("as a dead link"):
            (root / where.split()[0]).parent.mkdir(exist_ok=True)
            (root / where.split()[0]).symlink_to(base / "nowhere")
        elif where != "no _config":
            place(f"place-{i}/{where}", PN_RECORD)
        got = (pn_survey([(root, "")])[0][0], pn_composer(root))
        if got != (want, want):
            wrong.append(f"{where}: wanted {want}, shell and composer {got}")
    report(f"P-N3 and on where a record is read, in {len(PN_PLACES)} places", not wrong, "; ".join(wrong))

    # The answer both guards, Check 85 and the sweep act on: whether two or more are shown.
    good = PN_RECORD.replace("org-x", "org-a")
    port = "---\nentity_type: Portfolio\nportfolio_id: port\nowner_org_id: {}\n---\n"
    old, new = good.replace("org-a", "org-old"), good.replace("lifecycle", "supersedes: org-old\nlifecycle")
    hurt = good.replace("Organization", "organization")
    cases = (("nothing", {}, (), False),
             ("no record, one tag", {}, ("org-a",), False),
             ("no record, two tags", {}, ("org-a", "org-b"), True),
             ("one record, no tag", {"org-a": good}, (), False),
             ("one record, its own tag and key", {"org-a": good, "port": port.format("org-a")}, ("org-a",), False),
             ("one record, another's tag alone", {"org-a": good}, ("org-b",), True),
             ("one record, another's key", {"org-a": good, "port": port.format("org-b")}, ("org-a",), True),
             ("one record, another page's own id", {"org-a": good, "b": PN_RECORD.replace("Organization", "Company")},
              ("org-a",), True),
             ("two records", {"org-a": good, "org-x": PN_RECORD}, (), True),
             ("a renamed one, by both names", {"org-a": new, "org-old": old, "port": port.format("org-old")},
              ("org-a", "org-old"), False),
             ("a renamed one and another's tag", {"org-a": new, "org-old": old}, ("org-b",), True),
             ("a damaged record, its own tag", {"org-a": hurt}, ("org-a",), False),
             ("a damaged record, another's tag", {"org-a": hurt}, ("org-b",), True),
             ("a damaged record beside a good one", {"org-a": good, "org-x": hurt}, (), True))
    wrong = []
    for i, (what, pages, tags, want) in enumerate(cases):
        (base / f"shown-{i}" / "_config").mkdir(parents=True)
        for name, content in pages.items():
            (base / f"shown-{i}" / "_config" / f"{name}.md").write_text(content, encoding="utf-8")
        got = core.several_organizations(base / f"shown-{i}", tags)
        if got is not want:
            wrong.append(f"{what}: {got}")
    (base / "shown-file").mkdir()
    (base / "shown-file" / "_config").write_text("x\n", encoding="utf-8")
    if core.several_organizations(base / "shown-file") is not True:
        wrong.append("a record folder that is a file: not in doubt")
    report(f"P-N9 whether two or more organizations are shown, in {len(cases) + 1} projects folders",
           not wrong, "; ".join(wrong))

    rows, folder = [], base / "a-list-that-is-a-folder"
    folder.mkdir()
    lists = [("a folder", folder)]
    for i, (what, content) in enumerate(PN_LISTS):
        lists.append((what, base / f"list-{i}.txt"))
        if content is not None:
            lists[-1][1].write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    lists.append(("a dead link", base / "a-dead-list.txt"))
    lists[-1][1].symlink_to(base / "nowhere")
    for (what, path), (_n, named, state) in zip(lists, pn_survey([(base / "none", p) for _w, p in lists])):
        listed, cause = core._list_state(path)
        want = (str(len(listed.named)), "ok" if cause is None else cause[len("list-"):])
        rows.append((what, (named, state), want))
    wrong = [row for row in rows if row[1] != row[2]]
    seen = {row[2][1] for row in rows}
    report(f"P-N4 the shell and the scan core read {len(lists)} lists the same way: how many "
           "organizations the headers name, and whether the list can be used",
           not wrong and seen == {"ok", "absent", "unreadable", "untagged", "malformed"}, f"{wrong[:3]} {seen}")
    pinned = {"a dead link": "list-unreadable", "saved as UTF-16": "list-unreadable",
              "a NUL byte at the end": "list-unreadable", "no file": "list-absent",
              "a byte-order mark before a first-line header": None, "a byte-order mark before a comment": None}
    states = {what: core._list_state(path)[1] for what, path in lists}
    report("P-N8 a list that is there and cannot be used is unreadable, never absent, and a byte-order mark "
           "at its start changes nothing", all(states[what] == cause for what, cause in pinned.items()),
           f"{ {what: states[what] for what in pinned} }")
    # Below a line that was meant as a header and is not one, an entry is nobody's.
    gen = load("_pn_suite_generator_pn", GEN)
    plain = PN_NOT_MEANT + tuple(gen.GENERATED_COMMENTS) + (gen.MARKER,)
    wrong = []
    for line in PN_MEANT + plain:
        path = base / "a-line.txt"
        path.write_text(f"{_PN_HEADER}\nA\n{line}\nB\n", encoding="utf-8")
        listed, meant = core.read_list(path), line in PN_MEANT
        owner = "neutral" if meant else "org-a"
        if (listed.malformed != meant or listed.entries[0] != ("org-a", "high", "A")
                or listed.entries[-1] != (owner, "high", "B")
                or len(listed.entries) != 2 + (not line.startswith("#") and not meant)):
            wrong.append((line, listed))
    report(f"P-N5 {len(PN_MEANT)} lines meant as a header leave the entries below them to nobody, and "
           f"{len(plain)} others, the generator's own comments among them, change nothing", not wrong, f"{wrong[:3]}")


def arm_pd():
    deploy = DEPLOY_SH.read_text(encoding="utf-8")
    skill = SKILL.read_text(encoding="utf-8")
    block = (TMP / "ci-run-block.sh")
    block_text = block.read_text(encoding="utf-8") if block.exists() else ""
    checks = {
        "deploy.sh strips with grep -vE over $c23_needles":
            "grep -vE '^[[:space:]]*(#|$)' \"$c23_needles\"" in deploy,
        "deploy.sh matches with /usr/bin/grep -nFf": "/usr/bin/grep -nFf" in deploy,
        "SKILL.md strips with grep -vE into the needles file":
            "grep -vE '^[[:space:]]*(#|$)' <needle-file> > <needles-file>" in skill,
        "SKILL.md matches with grep -iF -f": "grep -iF -f <needles-file> <body-file>" in skill,
        "pii-push-scan.yml still has its run block, passing --needle-file":
            "git-pre-push-pii.sh pii-base pii-base" in block_text and "--needle-file" in block_text,
    }
    # The header grammar: the generator that writes it and the scan core that reads it. The filing
    # guard and Check 85 hold no copy, since the scan core reads the list for them. The shell
    # half's copy, in awk, is held by P-N.
    grammar = load("_pn_suite_generator_pd", GEN).HEADER_RE.pattern
    checks["the generator and the scan core hold one header pattern"] = (
        load("_pn_suite_org_scan_pd", ORG_SCAN).HEADER_RE == grammar)
    check85 = deploy[deploy.index("\n_c85_compute_verdict() {"):]
    check85 = check85[:check85.index("\n}\n")]
    checks["deploy.sh Check 85 reads the list and counts through the scan core, with no pattern of its own"] = (
        "scan.read_list(" in check85 and "scan.several_organizations(" in check85
        and "# protection:" not in check85 and "organi[sz]ation" not in check85)
    checks["the filing guard holds no header pattern of its own"] = (
        "# protection: organization=" not in
        (HOOKS / "block-scope-segregation.sh").read_text(encoding="utf-8"))
    report("P-D drift guard: the reader text the Check 25, intake-desk and CI limbs reproduce is "
           "unchanged, and the header grammar has one pattern", all(checks.values()), "; ".join(k for k, v in checks.items() if not v))


# --------------------------------------------------------------------------- #
# R, X, Z, S, H and U arms: the people roster (W3). Fixtures are synthetic: persons
# person-a-001 ("Person A") and person-b-001 ("Person B"); H-1 uses "Sample".
# --------------------------------------------------------------------------- #

ROSTER_NAME = "people-roster.yaml"
EXEMPT_NAME = LIST_NAME + ".exempt"
PA_ID, PA_NAME = "person-a-001", "Person A"
PB_ID, PB_NAME = "person-b-001", "Person B"
ROSTER_CORPUS = []    # (arm, stdout + stderr) of the R-3, Z-1 and [person-names:*] runs R-11 covers
ROSTER_VALUES = {PA_NAME, PB_NAME}
PRIOR_LINES2 = (
    "# Generated from Organization records and the people roster by core/deploy/generate-protection-needles.py.",
    "# Generated from Organization records by core/deploy/generate-protection-needles.py.",
)

# The extractor's pipeline before W3, as a literal (extract-roster-needles.sh's
# extract_names), with the system tools named: R-1's reference for byte parity.
_OLD_EXTRACT_SH = r'''
/usr/bin/grep -E '^[[:space:]]*(preferred_name|name_spelling):' "$1" \
  | /usr/bin/sed -E 's/.*value:[[:space:]]*"?([^"}]*)"?.*/\1/' \
  | /usr/bin/sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//' \
  | /usr/bin/grep -vE '^(unknown|\[[A-Z0-9_]+\])$' \
  | /usr/bin/grep -vE '^[[:space:]]*$' || true
'''


def name_line(field, value):
    return f'    {field}: {{ value: "{value}", source: operator, last_verified: "{DATE}" }}'


def person(pid, *lines):
    return [f"  - person_id: {pid}", *lines]


def write_roster(ws, *entries):
    path = ws / "pmo-instance" / ROSTER_NAME
    path.write_text("\n".join(["people:", *(line for e in entries for line in e)]) + "\n",
                    encoding="utf-8")
    return path


def write_person(ws, pid, name, key=None, fname=None, aliases=()):
    folder = ws / "projects" / "_pmo" / "people"
    folder.mkdir(parents=True, exist_ok=True)
    lines = ["---", "entity_type: Person", f"person_id: {pid}", f'full_name: "{name}"']
    if aliases:
        lines.append(f"aliases: {json.dumps(list(aliases))}")
    if key is not None:
        lines.append(f"owner_org_id: {key}")
    lines += ["lifecycle_state: active", "---", f"# {name}", ""]
    (folder / (fname or f"{pid}.md")).write_text("\n".join(lines), encoding="utf-8")


def write_exempt(ws, text, folder=None):
    path = (folder if folder is not None else ws / "pmo-instance") / EXEMPT_NAME
    path.write_text(text, encoding="utf-8")


def work_org_a(operator="person-a"):
    return WORK_ORG_FILE, org_record(WORK_ORG_ID, WORK_ORG_NAME, "employer",
                                     [entry("name", WORK_ORG_NAME, "high")], operator=operator)


def client_c(operator="person-a", extra=()):
    return CLIENT_FILE, org_record(CLIENT_ID, CLIENT_NAME, "client",
                                   [entry("name", CLIENT_NAME, "high"),
                                    entry("domain", CLIENT_DOMAIN, "fuzzy"), *extra],
                                   operator=operator)


def two_heads(operator_a="person-a", operator_c="person-a"):
    return [work_org_a(operator_a), client_c(operator_c)]


def read_list(ws):
    return list_path(ws).read_text(encoding="utf-8") if list_path(ws).exists() else ""


def placed_under(text, value):
    """The headers whose block holds value."""
    return [h for h in headers(text) if value in block_of(text, h)]


def out_rows(out):
    return [line.strip() for line in out.split("\n") if line.strip()]


def _gen_module():
    mod = load("_pn_suite_generator_roster", GEN)
    mod._load_dependencies()
    return mod


def arm_r1():
    """D-2 quoted inline map: byte parity with the old sed pipeline, before any filter."""
    corpus = [
        "people:",
        '  preferred_name: { value: "Person A Zero", source: operator }',
        f"  - person_id: {PA_ID}",
        name_line("preferred_name", PA_NAME),
        '    name_spelling:     { value: "  Person A  ", source: operator }',
        '    preferred_name: { value:"Person A Two" }',
        '\tname_spelling:\t{ value:   "Person A Tab" , source: operator }',
        '    preferred_name: { value: "unknown", source: operator }',
        '    name_spelling: { value: "[PERSON_NAME]", source: operator }',
        '    preferred_name: { value: "", source: operator }',
        '    name_spelling: { value: "Person}B", source: operator }',
        '    preferred_name: { value: "Persón Ünï", source: operator }',
        f"  - person_id: {PB_ID}",
        "    name_spelling: { value: \"Person-B O'Hara\", source: operator }",
        '    preferred_name: { value: "[lower_token]", source: operator }',
        name_line("preferred_name", PB_NAME),
        name_line("name_spelling", PB_NAME),
        '    # preferred_name: { value: "Commented Out" }',
        '    preferred_names: { value: "Not A Field" }',
    ]
    path = TMP / "r1-roster.yaml"
    path.write_text("\n".join(corpus) + "\n", encoding="utf-8")
    rc, out, err = run(["/bin/bash", "-c", _OLD_EXTRACT_SH, "old", path], SBX, env_for(SBX))
    old = [line for line in out.split("\n") if line]
    mod = _gen_module()
    entries = mod.read_roster(path)
    new = [v for e in entries for v, _n in e["names"]]
    forms = [n for e in entries for n in e["forms"]]
    ok = (rc == 0 and err == "" and old == new and not forms and len(new) >= 10
          and "Person" in new and "Persón Ünï" in new and new.count(PB_NAME) == 2)
    report("R-1 sed parity: over a quoted inline-map corpus (padding, no space after value:, tabs, "
           "a brace, non-ASCII, an apostrophe, skips, a duplicate) the generator's reader yields "
           "the old pipeline's values in order, with no FORM row", ok,
           f"old-exit={rc} old={old} new={new} forms={forms}")
    # Sensitivity: an unquoted inline map, where the old pipeline's reading is the PV-8 defect.
    path2 = TMP / "r1-roster-unquoted.yaml"
    path2.write_text("people:\n" + f"  - person_id: {PB_ID}\n"
                     f'    preferred_name: {{ value: {PB_NAME}, source: operator, last_verified: "{DATE}" }}\n',
                     encoding="utf-8")
    rc2, out2, _e2 = run(["/bin/bash", "-c", _OLD_EXTRACT_SH, "old", path2], SBX, env_for(SBX))
    old2 = [line for line in out2.split("\n") if line]
    entries2 = mod.read_roster(path2)
    new2 = [v for e in entries2 for v, _n in e["names"]]
    report("R-1 sensitivity: on an unquoted inline map the two readers differ (the old one keeps "
           "the rest of the map), so the parity above is a live comparison",
           rc2 == 0 and old2 != new2 and new2 == [PB_NAME] and entries2[0]["forms"] == [3],
           f"old={old2} new={new2}")


def arm_r2():
    """D-2 forms: unquoted inline map and plain scalar read with FORM; any other form exit 3."""
    ws = make_ws("r2", [work_org_a()])
    write_roster(ws, person(PA_ID, f'    preferred_name: {{ value: {PA_NAME}, source: operator, '
                                   f'last_verified: "{DATE}" }}'),
                 person(PB_ID, f"    name_spelling: {PB_NAME}"))
    rc_p, out_p, _e = gen(ws)
    rc, out, _e2 = gen(ws, "--apply")
    text = read_list(ws)
    ok = (rc_p == 0 and rc == 0 and "FORM line 3" in out_rows(out_p) and "FORM line 5" in out_rows(out_p)
          and block_of(text, hdr(WORK_ORG_ID, "high")) == sorted([WORK_ORG_NAME, PA_NAME, PB_NAME]))
    report("R-2 forms: an unquoted inline map and a plain scalar are read to the value and each "
           "reported FORM line <n>", ok, f"exit={rc_p}/{rc}; rows={out_rows(out_p)}")
    bad = (
        ("single-quoted inline map", f"    preferred_name: {{ value: '{PA_NAME}', source: operator }}",
         "preferred_name"),
        ("single-quoted scalar", f"    preferred_name: '{PA_NAME}'", "preferred_name"),
        ("double-quoted scalar", f'    preferred_name: "{PA_NAME}"', "preferred_name"),
        ("flow sequence", f"    preferred_name: [{PA_NAME}]", "preferred_name"),
        ("block scalar", "    preferred_name: |", "preferred_name"),
        ("nothing after the colon", "    preferred_name:", "preferred_name"),
        ("a value the text rule refuses", '    preferred_name: { value: "Person #A", source: operator }',
         "preferred_name"),
        ("a single-quoted hint", f"    owner_org_hint: '{WORK_ORG_ID}'", "owner_org_hint"),
    )
    for i, (what, line, field) in enumerate(bad):
        ws3 = make_ws(f"r2-bad-{i}", [work_org_a()])
        write_roster(ws3, person(PA_ID, line))
        results = {mode: gen(ws3, *([] if mode == "preview" else [mode]))
                   for mode in ("preview", "--apply", "--check")}
        good = True
        detail = []
        for mode, (rc3, out3, err3) in results.items():
            want_err = "" if mode == "--check" else f"the roster's line 3 ({field})"
            fine = (rc3 == 3 and out3 == "INPUT-FAILURE class=roster\n"
                    and (err3 == "" if mode == "--check" else want_err in err3)
                    and PA_NAME not in out3 + err3 and WORK_ORG_ID not in out3 + err3
                    and "Person" not in out3 + err3)
            good = good and fine
            detail.append(f"{mode}: exit={rc3} out={out3!r} err={err3!r}")
        good = good and not list_path(ws3).exists()
        report(f"R-2 {what}: exit 3 in every mode, INPUT-FAILURE class=roster; preview and --apply "
               f"name the line and field on stderr, never the value; nothing written", good,
               "; ".join(detail))


def _r3_case(name, records, entries, persons=(), config=True):
    ws = make_ws(name, records, config=config)
    for args in persons:
        write_person(ws, *args)
    write_roster(ws, *entries)
    rc_p, out_p, err_p = gen(ws)
    rc_a, out_a, err_a = gen(ws, "--apply")
    rc_c, out_c, err_c = gen(ws, "--check")
    for mode, o, e in (("preview", out_p, err_p), ("apply", out_a, err_a), ("check", out_c, err_c)):
        ROSTER_CORPUS.append((f"{name} {mode}", o + e))
    return ws, rc_p, out_rows(out_p), rc_a, read_list(ws), rc_c, rows(out_c)


def arm_r3():
    """D-3's six rules, rule 4 as amended (W3-PR2), first match wins."""
    pa, pb = name_line("preferred_name", PA_NAME), name_line("preferred_name", PB_NAME)
    hint = lambda v: name_line("owner_org_hint", v)  # noqa: E731
    neutral = NEUTRAL_HDR
    a_hi, c_hi = hdr(WORK_ORG_ID, "high"), hdr(CLIENT_ID, "high")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case(
        "r3-rule1", two_heads(operator_a=PA_ID), [person(PA_ID, pa), person(PB_ID, pb)])
    report("R-3 rule 1: a chain head's operator Person is excluded (SKIP operator), filtered as "
           "operator", rc_a == 0 and placed_under(text, PA_NAME) == []
           and f"SKIP operator person_id={PA_ID}" in prows
           and any(r.startswith("roster: ") and "1 operator" in r for r in prows), f"rows={prows}")

    ws, rc_p, prows, rc_a, text, rc_c, crows = _r3_case(
        "r3-rule2", [], [person(PA_ID, pa)], persons=[(PA_ID, PA_NAME, WORK_ORG_ID)])
    report("R-3 rule 2: zero chain heads place the name in neutral before any key is read (no "
           "INVALID-KEY); --check reads organizations=0, roster-unassigned=0",
           rc_a == 0 and placed_under(text, PA_NAME) == [neutral]
           and not any("INVALID-KEY" in r for r in prows) and rc_c == 0 and len(crows) == 1
           and crows[0].startswith("DENOM\torganizations=0\t") and "\troster-unassigned=0\t" in crows[0],
           f"rows={prows} check={crows}")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case(
        "r3-rule3", two_heads(), [person(PA_ID, pa), person(PB_ID, pb)],
        persons=[(PA_ID, PA_NAME, WORK_ORG_ID), (PB_ID, PB_NAME, CLIENT_ID)])
    report("R-3 rule 3: a Person record's owner_org_id places each name under its head",
           rc_a == 0 and placed_under(text, PA_NAME) == [a_hi] and placed_under(text, PB_NAME) == [c_hi]
           and not any(r.split()[0] in ("INVALID-KEY", "UNASSIGNED", "CONFLICT") for r in prows),
           f"rows={prows}")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case(
        "r3-rule3-invalid", two_heads(), [person(PA_ID, pa), person(PB_ID, pb)],
        persons=[(PA_ID, PA_NAME, "neutral"), (PB_ID, PB_NAME, "org-zzz")])
    report("R-3 rule 3: a neutral Person key and an unresolved one each give neutral and "
           "INVALID-KEY", rc_a == 0 and placed_under(text, PA_NAME) == [neutral]
           and placed_under(text, PB_NAME) == [neutral] and f"INVALID-KEY person_id={PA_ID}" in prows
           and f"INVALID-KEY person_id={PB_ID}" in prows, f"rows={prows}")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case(
        "r3-rule4-i", two_heads(), [person(PA_ID, pa, hint(CLIENT_ID))])
    report("R-3 rule 4 (i): no Person record, hint example-client: that head's block",
           rc_a == 0 and placed_under(text, PA_NAME) == [c_hi] and not any("CONFLICT" in r for r in prows),
           f"rows={prows}")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case(
        "r3-rule4-ii", two_heads(), [person(PA_ID, pa, hint(CLIENT_ID))],
        persons=[(PA_ID, PA_NAME, WORK_ORG_ID)])
    report("R-3 rule 4 (ii): a Person record keyed organization-a and a hint naming example-client: "
           "organization-a's block and CONFLICT (the record wins)",
           rc_a == 0 and placed_under(text, PA_NAME) == [a_hi] and f"CONFLICT person_id={PA_ID}" in prows,
           f"rows={prows}")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case(
        "r3-rule4-iii", two_heads(), [person(PA_ID, pa, hint(WORK_ORG_ID))],
        persons=[(PA_ID, PA_NAME, None)])
    report("R-3 rule 4 (iii): two heads, a Person record with no key and a hint organization-a: "
           "neutral, UNASSIGNED and CONFLICT (the hint is not read)",
           rc_a == 0 and placed_under(text, PA_NAME) == [neutral]
           and f"UNASSIGNED person_id={PA_ID}" in prows and f"CONFLICT person_id={PA_ID}" in prows,
           f"rows={prows}")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case(
        "r3-rule4-iv", two_heads(), [person(PA_ID, pa, hint("neutral"))])
    report("R-3 rule 4 (iv): no Person record, hint neutral: neutral and INVALID-KEY",
           rc_a == 0 and placed_under(text, PA_NAME) == [neutral] and f"INVALID-KEY person_id={PA_ID}" in prows,
           f"rows={prows}")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case(
        "r3-rule4-v-two", two_heads(), [person(PA_ID, pa, hint("unknown"))])
    ok_two = (rc_a == 0 and placed_under(text, PA_NAME) == [neutral]
              and f"UNASSIGNED person_id={PA_ID}" in prows and not any("INVALID-KEY" in r for r in prows))
    ws, rc_p, prows1, rc_a1, text1, _rc_c, _cr = _r3_case(
        "r3-rule4-v-one", [work_org_a()], [person(PA_ID, pa, hint("unknown"))])
    report("R-3 rule 4 (v): hint unknown is no hint: rule 6 at two heads (neutral, UNASSIGNED), "
           "rule 5 at one (that head)", ok_two and rc_a1 == 0 and placed_under(text1, PA_NAME) == [a_hi],
           f"two={prows} one={prows1}")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case("r3-rule5", [work_org_a()], [person(PA_ID, pa)])
    report("R-3 rule 5: no key and one chain head: that head",
           rc_a == 0 and placed_under(text, PA_NAME) == [a_hi] and not any("UNASSIGNED" in r for r in prows),
           f"rows={prows}")

    ws, rc_p, prows, rc_a, text, _rc_c, _cr = _r3_case("r3-rule6", two_heads(), [person(PA_ID, pa)])
    report("R-3 rule 6: no key and two chain heads: neutral and UNASSIGNED",
           rc_a == 0 and placed_under(text, PA_NAME) == [neutral] and f"UNASSIGNED person_id={PA_ID}" in prows,
           f"rows={prows}")


def arm_r4():
    pa = name_line("preferred_name", PA_NAME)
    ws = make_ws("r4", two_heads())
    write_person(ws, PA_ID, PA_NAME, WORK_ORG_ID, fname="person-a-first.md")
    write_person(ws, PA_ID, PA_NAME, CLIENT_ID, fname="person-a-second.md")
    write_roster(ws, person(PA_ID, pa))
    rc, out, err = gen(ws, "--apply")
    ws2 = make_ws("r4-control", two_heads())
    write_person(ws2, PA_ID, PA_NAME, WORK_ORG_ID)
    write_roster(ws2, person(PA_ID, pa))
    rc2, _out2, _err2 = gen(ws2, "--apply")
    report("R-4 two Person records carrying one person_id: --apply exit 3 (INPUT-FAILURE, no id or "
           "path), nothing written; control: one record, exit 0",
           rc == 3 and out == "INPUT-FAILURE class=discovery\n" and PA_ID not in out + err
           and not list_path(ws).exists() and rc2 == 0, f"exit={rc} out={out!r} err={err!r}; control={rc2}")


def arm_r5():
    ws = make_ws("r5", two_heads(operator_c=PB_ID))
    write_person(ws, PB_ID, PB_NAME, WORK_ORG_ID)
    write_roster(ws, person(PB_ID, name_line("preferred_name", PB_NAME),
                            name_line("name_spelling", "Person B Long Form")),
                 person(PA_ID, name_line("preferred_name", PA_NAME)))
    rc_p, out_p, _e = gen(ws)
    rc, _out, _e2 = gen(ws, "--apply")
    text = read_list(ws)
    prows = out_rows(out_p)
    ok = (rc == 0 and placed_under(text, PB_NAME) == [] and placed_under(text, "Person B Long Form") == []
          and f"SKIP operator person_id={PB_ID}" in prows
          and any(r.startswith("roster: ") and "2 operator" in r for r in prows)
          and placed_under(text, PA_NAME) == [NEUTRAL_HDR])
    report("R-5 the operator Person of any chain head is excluded, both names, before its own "
           "Person key is read; another person is unaffected", ok, f"exit={rc}; rows={prows}")


def arm_r6():
    ws = make_ws("r6", [work_org_a()])
    write_roster(ws, person(PA_ID, name_line("preferred_name", PA_NAME), name_line("name_spelling", "PersonA")),
                 person(PB_ID, name_line("preferred_name", "Person B Two")))
    rc, _out, _e = gen(ws, "--apply")
    text = read_list(ws)
    ok = (rc == 0 and placed_under(text, PA_NAME) == [hdr(WORK_ORG_ID, "high")]
          and placed_under(text, "Person B Two") == [hdr(WORK_ORG_ID, "high")]
          and placed_under(text, "PersonA") == [hdr(WORK_ORG_ID, "fuzzy")])
    report("R-6 tokens: two or more whitespace tokens are high, one token fuzzy", ok,
           f"exit={rc}; headers={headers(text)}")


def arm_r7():
    roster = (person(PA_ID, name_line("preferred_name", "Abcde"), name_line("name_spelling", "Abcd")),)
    ws = make_ws("r7", [work_org_a()])
    write_roster(ws, *roster)
    rc_p, out_p, _e = gen(ws)
    rc, _out, _e2 = gen(ws, "--apply")
    text = read_list(ws)
    prows = out_rows(out_p)
    ok = (rc == 0 and placed_under(text, "Abcde") == [hdr(WORK_ORG_ID, "fuzzy")]
          and "Abcd" not in text.split("\n")
          and any(r.startswith("roster: ") and "1 under five characters" in r for r in prows))
    ws2 = make_ws("r7-carried", [work_org_a()], list_text="Abcd\n")
    write_roster(ws2, *roster)
    rc2, _out2, _e3 = gen(ws2, "--apply")
    text2 = read_list(ws2)
    report("R-7 floor: a new roster value under five characters is not added (Abcde is); carried "
           "control: the same four characters already in the list stay, in neutral",
           ok and rc2 == 0 and placed_under(text2, "Abcd") == [NEUTRAL_HDR],
           f"exit={rc}/{rc2}; rows={prows}; carried={placed_under(text2, 'Abcd')}")


def arm_r8():
    ws = make_ws("r8", [work_org_a()])
    write_roster(ws, person(PA_ID, name_line("preferred_name", PA_NAME), "    status: departed"))
    rc, _out, _e = gen(ws, "--apply")
    report("R-8 a departed entry is kept: its name is still written",
           rc == 0 and placed_under(read_list(ws), PA_NAME) == [hdr(WORK_ORG_ID, "high")], f"exit={rc}")


def _denom_field(check_rows, field):
    for row in check_rows:
        if row.startswith("DENOM\t"):
            for cell in row.split("\t")[1:]:
                key, _eq, value = cell.partition("=")
                if key == field:
                    return value
    return None


def arm_r9():
    """W3-PR1 (e): roster-unassigned counts the distinct roster values left in neutral."""
    ws = make_ws("r9", two_heads())
    write_roster(ws, person(PA_ID, name_line("preferred_name", PA_NAME)),
                 person(PB_ID, name_line("preferred_name", PB_NAME), name_line("owner_org_hint", "neutral")))
    rc_a, _out_a, _e = gen(ws, "--apply")
    rc_c, out_c, _e2 = gen(ws, "--check")
    crows = rows(out_c)
    ok = (rc_a == 0 and rc_c == 0 and len(crows) == 1 and _denom_field(crows, "roster-unassigned") == "2")
    write_person(ws, PA_ID, PA_NAME, WORK_ORG_ID)
    _rc, out_k, _e3 = gen(ws, "--check")
    report("R-9 two heads, one person with no record and no hint, one with hint neutral: --apply then "
           "--check exit 0, roster-unassigned=2, no MISSING or STALE row; control: a Person record "
           "keyed organization-a for the first gives roster-unassigned=1",
           ok and _denom_field(rows(out_k), "roster-unassigned") == "1",
           f"apply={rc_a} check={rc_c} rows={crows}; control={rows(out_k)[:1]}")


def arm_r10():
    """W3-FM2: --check prints no roster row; preview does."""
    ws = make_ws("r10", two_heads())
    write_person(ws, PB_ID, PB_NAME, WORK_ORG_ID)
    write_roster(ws, person(PA_ID, name_line("preferred_name", PA_NAME)),
                 person(PB_ID, f"    preferred_name: {PB_NAME}", name_line("owner_org_hint", CLIENT_ID)))
    rc_c, out_c, err_c = gen(ws, "--check")
    _rc, out_p, _e = gen(ws)
    prows = out_rows(out_p)
    ok = (rc_c == 1 and PA_ID not in out_c + err_c and PB_ID not in out_c + err_c
          and all(r.split("\t")[0] in ("DENOM", "MISSING", "STALE") for r in rows(out_c)))
    control = (f"UNASSIGNED person_id={PA_ID}" in prows and f"CONFLICT person_id={PB_ID}" in prows
               and "FORM line 5" in prows)
    report("R-10 --check over one UNASSIGNED, one CONFLICT and one FORM case names no person_id and "
           "prints only DENOM, MISSING and STALE rows; control: the preview prints all three rows",
           ok and control, f"check-exit={rc_c} check={rows(out_c)} preview={prows}")


def arm_x1():
    ws = make_ws("x1", [work_org_a()])
    write_exempt(ws, "SAMPLE PERSON\n# a comment\n\nélan sample\n")
    write_roster(ws, person(PA_ID, name_line("preferred_name", "Sample Person"),
                            name_line("name_spelling", "Sample Person Two")),
                 person(PB_ID, name_line("preferred_name", "Élan Sample")))
    _rc, out_p, _e = gen(ws)
    rc, _out, _e2 = gen(ws, "--apply")
    text = read_list(ws)
    prows = out_rows(out_p)
    ok = (rc == 0 and "Sample Person" not in text.split("\n")
          and placed_under(text, "Sample Person Two") == [hdr(WORK_ORG_ID, "high")]
          and placed_under(text, "Élan Sample") == [hdr(WORK_ORG_ID, "high")]
          and any(r.startswith("roster: ") and "1 exempt" in r for r in prows))
    report("X-1 the exemption matches the whole value, ignoring ASCII case only: SAMPLE PERSON exempts "
           "Sample Person, not Sample Person Two, and a non-ASCII letter's case is not folded", ok,
           f"exit={rc}; rows={prows}; headers={headers(text)}")


def arm_x2():
    ws = make_ws("x2", [work_org_a()])
    write_roster(ws, person(PA_ID, name_line("preferred_name", "Sample Person")))
    _rc, out_p, _e = gen(ws)
    rc, _out, _e2 = gen(ws, "--apply")
    absent = _gen_module().read_exempt(TMP / "x2-absent.exempt")
    ok = (rc == 0 and absent == set() and not (ws / "pmo-instance" / EXEMPT_NAME).exists()
          and placed_under(read_list(ws), "Sample Person") == [hdr(WORK_ORG_ID, "high")]
          and any(r.startswith("roster: ") and "0 exempt" in r for r in out_rows(out_p)))
    report("X-2 an absent exemption file is the empty set: nothing is exempted", ok,
           f"exit={rc}; read_exempt(absent)={absent}")


def arm_x3():
    ws = make_ws("x3", [work_org_a()], list_text="Sample Person\n")
    write_exempt(ws, "Sample Person\n")
    write_roster(ws, person(PA_ID, name_line("preferred_name", "Sample Person")))
    _rc, out_p, _e = gen(ws)
    rc, _out, _e2 = gen(ws, "--apply")
    ok = (rc == 0 and placed_under(read_list(ws), "Sample Person") == [NEUTRAL_HDR]
          and any(r.startswith("roster: ") and "1 exempt" in r for r in out_rows(out_p)))
    report("X-3 a line already in the list is kept though the exemption file holds it (it stays in "
           "neutral); only the roster value is filtered", ok, f"exit={rc}")


def arm_x4():
    ws = make_ws("x4", two_heads())
    write_exempt(ws, f"{CLIENT_NAME}\n{WORK_ORG_NAME}\n{CLIENT_DOMAIN}\n")
    rc, _out, _e = gen(ws, "--apply")
    text = read_list(ws)
    ok = (rc == 0 and placed_under(text, CLIENT_NAME) == [hdr(CLIENT_ID, "high")]
          and placed_under(text, WORK_ORG_NAME) == [hdr(WORK_ORG_ID, "high")]
          and placed_under(text, CLIENT_DOMAIN) == [hdr(CLIENT_ID, "fuzzy")])
    report("X-4 an Organization's own protection values are never filtered by the exemption file", ok,
           f"exit={rc}; headers={headers(text)}")


def arm_x5():
    ws = make_ws("x5", [work_org_a()])
    alt = ws / "alt"
    alt.mkdir()
    alt_list = alt / "needles.txt"
    (alt / "needles.txt.exempt").write_text("Sample Person\n", encoding="utf-8")
    write_exempt(ws, "Sample Person Two\n")
    write_roster(ws, person(PA_ID, name_line("preferred_name", "Sample Person"),
                            name_line("name_spelling", "Sample Person Two")))
    rc, out, _e = run([PY, GEN, "--apply"], SBX, env_for(ws, PMO_LOCALIZED_NEEDLES=alt_list))
    text = alt_list.read_text(encoding="utf-8") if alt_list.exists() else ""
    ok = (rc == 0 and "Sample Person" not in text.split("\n")
          and placed_under(text, "Sample Person Two") == [hdr(WORK_ORG_ID, "high")]
          and not list_path(ws).exists())
    report("X-5 the exemption file follows PMO_LOCALIZED_NEEDLES: the one beside the relocated list "
           "applies, the one at the default place does not", ok, f"exit={rc}; out: {flat(out)}")


def arm_x6():
    resolver = DEPLOY / "tools" / "resolve-path-organization.py"
    ws = make_ws("x6", [work_org_a()])
    write_exempt(ws, "Sample\n")
    target = ws / "pmo-instance" / EXEMPT_NAME
    rc, out, err = run([PY, resolver, target, "--root", ws / "projects", "--workspace-root", ws],
                       SBX, env_for(ws))
    rc2, _out2, _err2 = run([PY, resolver, ws / "pmo-instance" / "notes.txt", "--root", ws / "projects",
                             "--workspace-root", ws], SBX, env_for(ws))
    ok = (rc == 20 and EXEMPT_NAME not in out + err and str(ws) not in out + err
          and rc2 != 20 and rc2 in (0, 10))
    report("X-6 W2's resolver answers leak-risk (rung L, exit 20) for the exemption file, without "
           "printing its path; control: another file in the instance folder is not leak-risk", ok,
           f"exit={rc} out={out!r}; control-exit={rc2}")


def arm_z1():
    ws = make_ws("z1", [])
    write_roster(ws, person(PA_ID, name_line("preferred_name", PA_NAME)),
                 person(PB_ID, name_line("preferred_name", PB_NAME)))
    rc_p, out_p, err_p = gen(ws)
    rc_a, out_a, err_a = gen(ws, "--apply")
    rc_c, out_c, err_c = gen(ws, "--check")
    for mode, o, e in (("preview", out_p, err_p), ("apply", out_a, err_a), ("check", out_c, err_c)):
        ROSTER_CORPUS.append((f"z1 {mode}", o + e))
    text = read_list(ws)
    lines = text.split("\n")
    crows = rows(out_c)
    ok = (rc_p == 0 and rc_a == 0 and lines[:3] == [MARKER, *GENERATED_COMMENTS]
          and headers(text) == [NEUTRAL_HDR] and block_of(text, NEUTRAL_HDR) == [PA_NAME, PB_NAME]
          and rc_c == 0 and len(crows) == 1 and crows[0].startswith("DENOM\torganizations=0\t")
          and _denom_field(crows, "roster-unassigned") == "0" and _denom_field(crows, "list") == "generated")
    report("Z-1 zero Organization records and a roster with two names: --apply exit 0 writes the "
           "marker, line 2 and a neutral block holding both; --check reads organizations=0", ok,
           f"exit={rc_p}/{rc_a}/{rc_c}; headers={headers(text)}; check={crows}")


def arm_z2():
    ws = make_ws("z2", [])
    rc, out, _e = gen(ws, "--apply")
    report("Z-2 zero Organization records and no roster: --apply exit 0, NOTE, nothing written (G-12 "
           "unchanged; Z-1 is the control)",
           rc == 0 and "no Organization records" in out and not list_path(ws).exists(), f"exit={rc}; out={out!r}")


def arm_s1():
    ws = make_ws("s1", [work_org_a()])
    write_roster(ws, person(PA_ID, name_line("preferred_name", PA_NAME)))
    gen(ws, "--apply")
    rc1, out1, _e = gen(ws, "--check")
    write_roster(ws, person(PA_ID, name_line("preferred_name", PA_NAME)),
                 person(PB_ID, name_line("preferred_name", PB_NAME)))
    rc2, out2, _e2 = gen(ws, "--check")
    stale = [r for r in rows(out2) if r.startswith("STALE\t")]
    report("S-1 a roster edit after a write: --check reads current before it, and STALE (differs, "
           "would-add=1) after it, exit 1",
           rc1 == 0 and len(rows(out1)) == 1 and rc2 == 1
           and stale == ["STALE\treason=differs\twould-add=1\twould-demote=0\twould-move=0"],
           f"before={rows(out1)} after={rows(out2)}")


# --------------------------------------------------------------------------- #
# [person-names:*]: the names and aliases on Person records. org_record() names person-a as
# the operator of every organization; the new arms give that person a page, "Ann Example".
# --------------------------------------------------------------------------- #

EXTRACT = DEPLOY / "extract-roster-needles.sh"
PERSON_TEMPLATE = REPO / "operations" / "templates" / "person-entity-template.md"
PEOPLE_README = REPO / "operations" / "templates" / "operations-tiers" / "_pmo" / "people" / "README.md"
OPER_ID, OPER_NAME = "person-a", "Ann Example"
PC_ID, PD_ID = "person-c-001", "person-d-001"
PERSON_VALUES = (OPER_NAME, "ann example", "Anna Sample", "Annie", "Anya", "Common Words", "Samplia", "Example Sample",
                 "Casey", "Devon", "Emery", "Frankie", "Gale", "Harper", "Indy", "Jules")
PASTE = ("generate-protection-needles: organizations are named by ordinal only, but do not paste this "
         "output publicly.\n")
COPIES = ("(if one is a copy or a note, move it out of the folder, or give it a name that begins with a dot)")
PART, WORD = "PART-OF-OPERATOR", "ONE-WORD"
PERSON_ARMS = []


def person_arm(what):
    """An arm of the group. Its body returns the problems it found, None and "" left out; an
    exception is one, so an arm that asks for a function the generator lacks fails by its label."""
    def register(body):
        def arm():
            try:
                problems = [p for p in body() if p]
            except SuiteError:
                raise
            except Exception as exc:
                problems = [f"{type(exc).__name__}: {exc}"]
            report(what, not problems, "; ".join(problems)[:1800])
        PERSON_ARMS.append(arm)
        return arm
    return register


def off(wrong, message):
    return message if wrong else None


def pgen(ws, *args, **settings):
    """gen(), kept for R-11. A workspace's name is its arm's."""
    rc, out, err = run([PY, GEN, *args], SBX, env_for(ws, **settings))
    ROSTER_CORPUS.append((f"{ws.name} {'preview' if not args else args[-1]}", out + err))
    return rc, out, err


def write_page(ws, rel, text):
    path = ws / "projects" / "_pmo" / "people" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
    return path


def page(*lines):
    return "\n".join(["---", *lines, "---", "# A page", ""])


def exempt_place(there=False, place='"${CLAUDE_WORKSPACE_ROOT:-$HOME/Claude}/pmo-instance/' + EXEMPT_NAME + '"'):
    return f"  The exemption file is {place}. " + ("It is there." if there else (
        "It is not there yet: copy core/config/localized-context-needles.txt.exempt.example to that path."))


def waits(*found, there=False):
    """The text of the stop for names that wait, whole, for the rows found."""
    says = {PART: "  PART-OF-OPERATOR: the name is part of the operator's own name. To leave it off the list, add "
                  "it to the exemption file. To put it on the list, add it to the protection of the person's "
                  "organization. With two or more organizations, a person without an owner key takes an exemption "
                  "line, or gets the owner key first. Then run again.",
            WORD: "  ONE-WORD: add an ordinary word to the exemption file. When you have read each of these rows, "
                  "run again with --apply --names-read."}
    return "\n".join([f"{len(found)} name(s) from Person records wait for the operator's answer; nothing was written",
                      *(f"  {row}" for row in found),
                      *(text for kind, text in says.items() if any(row.startswith(kind) for row in found)),
                      "  An agent reports these rows to the operator. It answers none of them and does not add "
                      "--names-read.", exempt_place(there)])


def stopped(ws, *args, want):
    """The problems with an --apply that must stop with `want`, write nothing and leave the
    list not current."""
    before = list_path(ws).read_bytes()
    rc, out, err = pgen(ws, "--apply", *args)
    rc_c, out_c, _e = pgen(ws, "--check")
    return [off(rc != 2 or out != f"refused: {want}\n" or err != PASTE, f"{args}: exit {rc}: {flat(out + err, 900)}"),
            off(list_path(ws).read_bytes() != before, f"{args}: a stopped run changed the list"),
            off(rc_c != 1 or "STALE\treason=differs" not in out_c or "person_id" in out_c,
                f"--check while names wait: exit {rc_c}: {out_c!r}")]


def settled(ws, *args):
    """The problems with an --apply that must write, after which nothing is left to ask."""
    rc, out, err = pgen(ws, "--apply", *args)
    rc_n, out_n, _e = pgen(ws, "--apply")
    rc_c, out_c, _e2 = pgen(ws, "--check")
    return [off(rc != 0, f"settled {args}: exit {rc}: {flat(out + err, 900)}"),
            off(rc_n != 0 or PART in out_n or WORD in out_n, f"the next run: exit {rc_n}: {flat(out_n)}"),
            off(rc_c != 0 or len(rows(out_c)) != 1, f"--check once settled: exit {rc_c}: {out_c!r}")]


@person_arm("[person-names:placed] built through extract-roster-needles.sh with no roster file, the list holds a "
            "Person record's full_name and alias in its organization's block, and no alias that is under five "
            "characters or exempt")
def arm_pn_placed():
    ws = make_ws("pn-placed", [work_org_a()])
    write_person(ws, OPER_ID, OPER_NAME)
    write_person(ws, PB_ID, PB_NAME, WORK_ORG_ID, aliases=["Anna Sample", "Anya", "Common Words"])
    write_exempt(ws, "common words\n")
    rc, out, err = run(["/bin/bash", EXTRACT], SBX, env_for(ws))
    ROSTER_CORPUS.append(("pn-placed wrapper", out + err))
    text = read_list(ws)
    here = [hdr(WORK_ORG_ID, "high")]
    counts = ("  person records: 2 name(s) placed, 2 not on the roster; filtered: 1 operator, 0 equal to an "
              "operator's name, 1 under five characters, 1 exempt")
    return [off(rc != 0, f"the wrapper: exit {rc}: {flat(out + err)}"),
            off("the names come from Person records alone." not in err, f"the wrapper says: {err!r}"),
            off(placed_under(text, PB_NAME) != here, f"full_name under {placed_under(text, PB_NAME)}"),
            off(placed_under(text, "Anna Sample") != here, f"alias under {placed_under(text, 'Anna Sample')}"),
            off("Anya" in text, "an alias under five characters is on the list"),
            off("Common Words" in text, "an exempt alias is on the list"),
            off(counts not in out.split("\n"), f"the count line: {flat(out, 900)}")]


# What the migration gets, in a process of its own: resolve_paths() reads the environment.
_MIGRATION_PROBE = """
import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("generator", sys.argv[1])
G = importlib.util.module_from_spec(spec)
sys.modules["generator"] = G
spec.loader.exec_module(G)
ws = Path(sys.argv[2])
try:
    got = G.migration_inputs(str(ws), ws / "projects")
    print(json.dumps([sorted(got["placed"]), sorted(got["filtered"])]))
except G.InputFailure as exc:
    print(json.dumps([exc.cls, exc.detail]))
"""


@person_arm("[person-names:operator-left-out] the operator's name is not on the list, nor an equal name on a second "
            "page, which has its row; --migrate-protection is told of the names on Person records as placed, of "
            "the roster's alone as filtered, and of a page that stops the run by its class alone")
def arm_pn_operator():
    ws = make_ws("pn-operator", [work_org_a()])
    write_person(ws, OPER_ID, OPER_NAME)
    write_person(ws, PB_ID, "ann example", aliases=[PB_NAME])
    rc, out, err = pgen(ws, "--apply")
    text = read_list(ws)
    problems = [off(rc != 0, f"exit {rc}: {flat(out + err)}"),
                off(OPER_NAME.lower() in text.lower(), "the operator's name is on the list"),
                off(placed_under(text, PB_NAME) != [hdr(WORK_ORG_ID, "high")], "the second page's alias is not"),
                off(f"SKIP operator person_id={OPER_ID}" not in out_rows(out), "no row for the operator's page"),
                off(f"SKIP operator-name person_id={PB_ID} field=full_name value=1" not in out_rows(out),
                    f"no row for the equal name: {flat(out, 900)}")]

    def told(ws):
        rc, out, err = run([PY, "-c", _MIGRATION_PROBE, GEN, ws], SBX, env_for(ws))
        if rc != 0:
            raise SuiteError(f"the migration probe: exit {rc}: {flat(err)}")
        return json.loads(out)

    two = make_ws("pn-migration", two_heads())
    write_person(two, OPER_ID, OPER_NAME)
    write_person(two, PC_ID, "Anna Sample", CLIENT_ID, aliases=["Anya", "ANN EXAMPLE", "Samplia"])
    write_person(two, PD_ID, "Emery Sample")
    write_roster(two, person(OPER_ID, name_line("preferred_name", OPER_NAME)),
                 person(PB_ID, name_line("preferred_name", PB_NAME), name_line("name_spelling", "Abcd")))
    got = told(two)
    problems.append(off(got != [["Anna Sample", "Emery Sample", PB_NAME, "Samplia"], ["Abcd", OPER_NAME]],
                        f"the migration is told {got}"))
    write_page(two, "damaged.md", "entity_type: Person\nfull_name: Casey Sample\n")
    problems.append(off(told(two) != ["person", None], f"a page that stops the run: {told(two)}"))
    return problems


@person_arm("[person-names:list-is-superset] with a Person record added, --apply keeps every entry the list had (a "
            "record's, a hand-added line, one under five characters, the operator's name) and adds the new name")
def arm_pn_superset():
    had = [WORK_ORG_NAME, "hand-added line", "abc", OPER_NAME]
    ws = make_ws("pn-superset", [work_org_a()], list_text="".join(f"{line}\n" for line in had))
    write_person(ws, OPER_ID, OPER_NAME)
    write_person(ws, PB_ID, PB_NAME)
    rc, out, err = pgen(ws, "--apply")
    text = read_list(ws)
    lost = [line for line in had if not placed_under(text, line)]
    return [off(rc != 0, f"exit {rc}: {flat(out + err)}"), off(lost, f"lost: {lost}"),
            off(placed_under(text, PB_NAME) != [hdr(WORK_ORG_ID, "high")], "the new name is not on the list")]


@person_arm("[person-names:no-new-organization] a Person keyed to an organization with no record adds none: the "
            "headers are the recorded organization and neutral, the name is in neutral, and the scan core still "
            "counts one organization; control: a header for that organization, added by hand, makes it count two")
def arm_pn_no_new():
    ws = make_ws("pn-no-new", [work_org_a()])
    write_person(ws, OPER_ID, OPER_NAME)
    write_person(ws, PB_ID, PB_NAME, "org-z")
    rc, out, err = pgen(ws, "--apply")
    text = read_list(ws)
    core = load("_pn_suite_org_scan_person", ORG_SCAN)

    def several():
        return core.several_organizations(ws / "projects", core.read_list(list_path(ws)).named)

    before = several()
    list_path(ws).write_text(text + hdr("org-z", "high") + "\nPerson Z\n", encoding="utf-8")
    return [off(rc != 0, f"exit {rc}: {flat(out + err)}"),
            off(headers(text) != [hdr(WORK_ORG_ID, "high"), NEUTRAL_HDR], f"headers {headers(text)}"),
            off(placed_under(text, PB_NAME) != [NEUTRAL_HDR], f"the name is under {placed_under(text, PB_NAME)}"),
            off(f"INVALID-KEY person_id={PB_ID}" not in out_rows(out), "no row for the key"),
            off(before is not False, "the scan core counts a second organization"),
            off(several() is not True, "control: a header added by hand is not counted")]


@person_arm("[person-names:cases] each case of the placement table: a key, a superseded one, none with one organization "
            "and with two, an unknown and an unreadable one, a name two people share in one organization and in two, "
            "a name that is an entry already, a person on the roster too, and no Organization record")
def arm_pn_cases():
    old = ("old-record.md", org_record("example-old", "Example Old", "client",
                                       [entry("name", "Example Old", "high")], state="closed"))
    fname, text = client_c(extra=[entry("alias", "Harper Placeholder", "fuzzy")])
    new = (fname, text.replace("lifecycle_state: active\n", "lifecycle_state: active\nsupersedes: example-old\n", 1))
    ws = make_ws("pn-cases", [work_org_a(), old, new])
    ours, theirs = hdr(WORK_ORG_ID, "high"), hdr(CLIENT_ID, "high")
    people = {                                         # id: (name, owner key, the blocks that hold it)
        "p-01": ("Casey Sample", CLIENT_ID, [theirs]),
        "p-02": ("Devon Sample", "example-old", [theirs]),
        "p-03": ("Emery Sample", None, [NEUTRAL_HDR]),
        "p-04": ("Frankie Sample", "org-z", [NEUTRAL_HDR]),
        "p-05": ("Gale Sample", "[a, b]", [NEUTRAL_HDR]),
        "p-06": ("Harper Sample", CLIENT_ID, [theirs]),
        "p-07": ("Harper Sample", CLIENT_ID, [theirs]),
        "p-08": ("Indy Sample", CLIENT_ID, [theirs, ours]),
        "p-09": ("Indy Sample", WORK_ORG_ID, [theirs, ours]),
        "p-10": ("Harper Placeholder", CLIENT_ID, [theirs]),
        "p-11": ("Jules Sample", None, [NEUTRAL_HDR])}
    write_person(ws, OPER_ID, OPER_NAME)
    for pid, (name, key, _blocks) in people.items():
        write_person(ws, pid, name, key)
    write_roster(ws, person("p-11", name_line("preferred_name", "Jules Sample")))
    rc, out, err = pgen(ws, "--apply")
    text = read_list(ws)
    found = {pid: placed_under(text, name) for pid, (name, _key, _blocks) in people.items()}
    asked = sorted(row for row in out_rows(out) if row.startswith(("UNASSIGNED", "INVALID-KEY")))
    problems = [off(rc != 0, f"exit {rc}: {flat(out + err)}"),
                *(off(found[pid] != blocks, f"{pid} is under {found[pid]}, want {blocks}")
                  for pid, (_name, _key, blocks) in people.items()),
                off(text.split("\n").count("Harper Sample") != 1, "a name two people share is written twice"),
                off(asked != ["INVALID-KEY person_id=p-04", "INVALID-KEY person_id=p-05",
                              "UNASSIGNED person_id=p-03", "UNASSIGNED person_id=p-11"], f"rows {asked}"),
                off("  roster-unassigned: 4 name(s) of people are in the neutral block and belong to no "
                    "organization until their owner is keyed" not in out.split("\n"), f"the count: {flat(out, 900)}")]
    one = make_ws("pn-cases-one", [work_org_a()])
    write_person(one, OPER_ID, OPER_NAME)
    write_person(one, "p-03", "Emery Sample")
    rc, out, _e = pgen(one, "--apply")
    problems.append(off(rc != 0 or placed_under(read_list(one), "Emery Sample") != [ours] or "UNASSIGNED" in out,
                        f"no key and one organization: exit {rc}: {flat(out)}"))
    none = make_ws("pn-cases-none", [])
    write_page(none, "p-03.md", page("entity_type: Person", "person_id: p-03", "full_name: *a"))
    rc, out, _e = pgen(none, "--apply")
    problems.append(off(rc != 0 or "no Organization records" not in out or list_path(none).exists(),
                        f"no Organization record: exit {rc}: {flat(out)}"))
    return problems


UNREAD, REFUSED = "holds a form the generator does not read", "holds a value the protection rules refuse"
_FIRST = "full_name: Casey Sample"
# (form, the page's lines after its id, the field a stop names, what it says of it)
FORMS_THAT_STOP = (
    ("a bare word after aliases", [_FIRST, "aliases: Annie Sample"], "aliases", UNREAD),
    ("a list over several lines", [_FIRST, 'aliases: ["Annie Sample",', '  "Casey Two"]'], "aliases", UNREAD),
    ("a folded block", ["full_name: >", "  Casey Sample"], "full_name", UNREAD),
    ("a literal block", ["full_name: |", "  Casey Sample"], "full_name", UNREAD),
    ("a value on two lines", ["full_name: Casey", "  Sample"], "full_name", UNREAD),
    ("an anchor", ["full_name: &a Casey Sample"], "full_name", UNREAD),
    ("an alias of an anchor", ["full_name: *a"], "full_name", UNREAD),
    ("a tag", ["full_name: !!str Casey Sample"], "full_name", UNREAD),
    ("a map", ["full_name: {first: Casey}"], "full_name", UNREAD),
    ("a map in a list", [_FIRST, "aliases: [{name: Annie Sample}]"], "aliases", UNREAD),
    ("a list in a list", [_FIRST, "aliases: [[Annie Sample]]"], "aliases", UNREAD),
    ("an escape", ['full_name: "Casey \\x53ample"'], "full_name", UNREAD),
    ("text after the closing quote", ['full_name: "Casey" Sample'], "full_name", UNREAD),
    ("a form in one item of a list", [_FIRST, "aliases:", "  - Annie Sample", "  - *a"], "aliases", UNREAD),
    ("text that is not UTF-8", ["full_name: Casey S\udcffmple"], "full_name", UNREAD),
    ("a map without braces, as an item", [_FIRST, "aliases:", "  - name: Annie Sample"], "aliases", UNREAD),
    ("the field written another way", [_FIRST, 'aliases : ["Annie Sample"]'], "aliases", UNREAD),
    ("one more form of the field's name", [_FIRST, "alias: Annie Sample"], "aliases", UNREAD),
    ("the field's name in quotes", [_FIRST, '"alias": Annie Sample'], "aliases", UNREAD),
    ("the field's name with a capital letter", [_FIRST, 'Aliases: ["Annie Sample"]'], "aliases", UNREAD),
    ("the field's name in two words", ["Full Name: Casey Sample"], "full_name", UNREAD),
    ("the field's name in single quotes", [_FIRST, "'aliases': [\"Annie Sample\"]"], "aliases", UNREAD),
    ("the field's name with a hyphen", ["full-name: Casey Sample"], "full_name", UNREAD),
    ("the field's name in one word", ["fullname: Casey Sample"], "full_name", UNREAD),
    ("a number sign in a value", ["full_name: Casey#Sample"], "full_name", REFUSED),
    ("a backslash in a value", [_FIRST, "aliases: [Annie\\Sample]"], "aliases", REFUSED),
)
# (form, the page's lines after its id, the names read from it)
FORMS_THAT_READ = (
    ("plain, with a comment", ["full_name: Casey Sample   # as on the badge"], [("full_name", 1, "Casey Sample")]),
    ("double quotes", ['full_name: "Casey: Sample"  # quoted'], [("full_name", 1, "Casey: Sample")]),
    ("single quotes", ["full_name: 'Casey O''Sample'"], [("full_name", 1, "Casey O'Sample")]),
    ("a list on one line", [_FIRST, "aliases: [\"Annie Sample\", 'Casey Two', Casey Three]  # three"],
     [("full_name", 1, "Casey Sample"), ("aliases", 1, "Annie Sample"), ("aliases", 2, "Casey Two"),
      ("aliases", 3, "Casey Three")]),
    ("a list of items", [_FIRST, "aliases:   # two", "- Annie Sample", "", "# a note", '- "Casey Two"'],
     [("full_name", 1, "Casey Sample"), ("aliases", 1, "Annie Sample"), ("aliases", 2, "Casey Two")]),
    ("an empty list", [_FIRST, "aliases: []   # none yet"], [("full_name", 1, "Casey Sample")]),
    ("nothing after aliases", [_FIRST, "aliases:"], [("full_name", 1, "Casey Sample")]),
    ("null", [_FIRST, "aliases: ~"], [("full_name", 1, "Casey Sample")]),
    ("placeholders in a list", [_FIRST, "aliases: [unknown, {{ALIAS}}, null, Annie Sample]"],
     [("full_name", 1, "Casey Sample"), ("aliases", 4, "Annie Sample")]),
    ("the template as it ships", None, [("full_name", 1, "Casey Sample")]),
)


@person_arm(f"[person-names:forms] {len(FORMS_THAT_STOP)} forms of the two fields stop the run and "
            f"{len(FORMS_THAT_READ)} are read or skipped, the Person template among them; the message names the "
            f"record and the field, never the value, and the paste warning follows it, but not in --check")
def arm_pn_forms():
    mod, problems = _gen_module(), []

    def read(n, lines):
        ws = make_ws(f"pn-forms-{n}", [])
        if lines is None:
            text = PERSON_TEMPLATE.read_text(encoding="utf-8")
            for slot, value in (("PERSON_ID", PC_ID), ("FULL_NAME", "Casey Sample"), ("CREATION_DATE", DATE)):
                text = text.replace("{{" + slot + "}}", value)
        else:
            text = page("entity_type: Person", f"person_id: {PC_ID}", *lines, "lifecycle_state: active")
        write_page(ws, "page.md", text.encode("utf-8", errors="surrogateescape"))
        try:
            return mod.read_persons(ws / "projects")[0][PC_ID]["names"]
        except mod.InputFailure as exc:
            return exc.cls, exc.detail

    for n, (form, lines, field, what) in enumerate(FORMS_THAT_STOP):
        got = read(f"stop-{n}", lines)
        problems.append(off(got != ("person", f"the Person record person_id={PC_ID} ({field}) {what}"),
                            f"{form}: {got}"))
    for n, (form, lines, names) in enumerate(FORMS_THAT_READ):
        got = read(f"read-{n}", lines)
        problems.append(off(got != names, f"{form}: {got}"))
    ws = make_ws("pn-forms", [work_org_a()])
    write_person(ws, OPER_ID, OPER_NAME)
    write_page(ws, "page.md", page("entity_type: Person", f"person_id: {PC_ID}", "full_name: *a"))
    says = f"generate-protection-needles: the Person record person_id={PC_ID} (full_name) {UNREAD}; nothing written\n"
    for args, want in (((), says + PASTE), (("--apply",), says + PASTE), (("--check",), "")):
        got = pgen(ws, *args)
        problems.append(off(got != (3, "INPUT-FAILURE class=person\n", want), f"{args}: {got}"))
    return problems


@person_arm("[person-names:operator-unknown] a Person record would add a name while an operator has no name on a Person "
            "record or the roster: every mode stops with exit 3 and the list stays as it was; no stop when the roster "
            "or a record already puts that name on the list, or once the operator has a page")
def arm_pn_unknown():
    ws = make_ws("pn-unknown", [work_org_a()])
    problems = [off(pgen(ws, "--apply")[0] != 0, "fixture: the first list")]
    before = list_path(ws).read_bytes()
    write_person(ws, PB_ID, PB_NAME)
    says = ("generate-protection-needles: the Organization record of organization 1 (operator_person_id) holds an id "
            "with no name on a Person record or the roster; nothing written\n")
    for args, want in (((), says + PASTE), (("--apply",), says + PASTE), (("--check",), "")):
        got = pgen(ws, *args)
        problems.append(off(got != (3, "INPUT-FAILURE class=person\n", want), f"{args}: {got}"))
    problems.append(off(list_path(ws).read_bytes() != before, "a stopped run changed the list"))
    write_roster(ws, person(PB_ID, name_line("preferred_name", PB_NAME)))
    problems += [f"on the roster: {p}" for p in settled(ws) if p]
    held = make_ws("pn-unknown-held", [(WORK_ORG_FILE, org_record(WORK_ORG_ID, WORK_ORG_NAME, "employer", [
        entry("name", WORK_ORG_NAME, "high"), entry("name", PB_NAME, "high")]))])
    write_person(held, PB_ID, PB_NAME)
    problems += [f"in protection: {p}" for p in settled(held) if p]
    write_person(held, PC_ID, "Anna Sample")
    problems.append(off(pgen(held, "--apply")[0] != 3, "one new name more: no stop"))
    write_person(held, OPER_ID, OPER_NAME)
    return problems + [f"with a page: {p}" for p in settled(held) if p]


@person_arm("[person-names:one-word] a new one-word name stops --apply with its row and leaves the list as it was; "
            "--apply --names-read writes it, prints the row again, and the next run asks nothing; a one-word name on "
            "the roster goes through as before; the flag without --apply is an argument error")
def arm_pn_one_word():
    ws = make_ws("pn-one-word", [work_org_a()])
    write_person(ws, OPER_ID, OPER_NAME)
    problems = [off(pgen(ws, "--apply")[0] != 0, "fixture: the first list")]
    write_person(ws, PB_ID, PB_NAME, aliases=["Anna Sample", "Samplia"])
    row = f"{WORD} person_id={PB_ID} field=aliases value=2"
    rc, out, _e = pgen(ws)
    problems += [off(rc != 0 or f"  --apply would refuse: {waits(row)}\n" not in out or "run with --apply" in out,
                     f"the preview: exit {rc}: {flat(out, 900)}"),
                 *stopped(ws, want=waits(row))]
    for args in (("--names-read",), ("--check", "--names-read")):
        rc, out, err = pgen(ws, *args)
        problems.append(off(rc != 2 or out or "--names-read" not in err, f"{args}: exit {rc}: {out!r} {err!r}"))
    rc, out, _e = pgen(ws, "--apply", "--names-read")
    text = read_list(ws)
    problems += [off(rc != 0 or row not in out_rows(out), f"--names-read: exit {rc}: {flat(out, 900)}"),
                 off(placed_under(text, "Samplia") != [hdr(WORK_ORG_ID, "fuzzy")],
                     f"the name is under {placed_under(text, 'Samplia')}"), *settled(ws)]
    also = make_ws("pn-one-word-roster", [work_org_a()])
    write_person(also, OPER_ID, OPER_NAME)
    write_person(also, PB_ID, PB_NAME, aliases=["SAMPLIA"])
    write_roster(also, person(PB_ID, name_line("preferred_name", "Samplia")))
    rc, out, err = pgen(also, "--apply")
    problems.append(off(rc != 0 or WORD in out or placed_under(read_list(also), "Samplia") != [hdr(WORK_ORG_ID, "fuzzy")],
                        f"on the roster: exit {rc}: {flat(out + err, 900)}"))
    return problems


@person_arm("[person-names:part-of-operator] a full_name or an alias that is part of the operator's name stops --apply, "
            "and --names-read does not settle it; the exemption file does, and so does protection; a value on the "
            "list already is not asked about; the stop's last line gives the exemption file's path in a form a shell "
            "expands, by the name of the setting that moves it, and no output holds the workspace's full path")
def arm_pn_part():
    problems, part = [], "Example Sample"
    paths = []                                          # (workspace, its output): none holds the full path

    def fixture(name, records=None, **people):
        ws = make_ws(f"pn-part-{name}", records or [work_org_a()])
        write_person(ws, OPER_ID, f"Ann {part}")
        problems.append(off(pgen(ws, "--apply")[0] != 0, f"fixture {name}: the first list"))
        return ws

    ways = {"full_name": lambda ws, key=None: write_person(ws, PB_ID, part, key),
            "aliases": lambda ws, key=None: write_person(ws, PB_ID, PB_NAME, key, aliases=[part])}
    for field, add in ways.items():
        row = f"{PART} person_id={PB_ID} field={field} value=1"
        for way in ("exempt", "protection"):
            ws = fixture(f"{field}-{way}")
            add(ws)
            problems += [f"{field}: {p}" for p in (*stopped(ws, want=waits(row)),
                                                   *stopped(ws, "--names-read", want=waits(row))) if p]
            if way == "exempt":
                write_exempt(ws, "Sample\n")
                problems += [f"{field}, a part of the value exempt: {p}"
                             for p in stopped(ws, want=waits(row, there=True)) if p]
                write_exempt(ws, "example sample\n")
            else:
                write_record(ws, (WORK_ORG_FILE, org_record(WORK_ORG_ID, WORK_ORG_NAME, "employer", [
                    entry("name", WORK_ORG_NAME, "high"), entry("name", part, "fuzzy")])))
            problems += [f"{field}, {way}: {p}" for p in settled(ws) if p]
            under = placed_under(read_list(ws), part)
            problems.append(off(under != ([] if way == "exempt" else [hdr(WORK_ORG_ID, "high")]),
                                f"{field}, {way}: the name is under {under}"))

    ws = fixture("listed")
    list_path(ws).write_text(read_list(ws) + part.upper() + "\n", encoding="utf-8")
    ways["full_name"](ws)
    problems += [f"on the list already: {p}" for p in settled(ws) if p]

    ws = fixture("both")
    ways["full_name"](ws)
    write_person(ws, PC_ID, "Anna Sample", aliases=["Samplia"])
    both = (f"{PART} person_id={PB_ID} field=full_name value=1", f"{WORD} person_id={PC_ID} field=aliases value=1")
    problems += [f"both kinds: {p}" for p in stopped(ws, want=waits(*both)) if p]
    problems += [f"both kinds: {p}" for p in stopped(ws, "--names-read", want=waits(both[0])) if p]

    def last_line(ws, *args, **settings):
        """(what the line gives as the place, what it says of the file) of a preview."""
        rc, out, err = pgen(ws, *args, **settings)
        paths.append((ws, out + err))
        found = re.findall(r"^  The exemption file is (.+)\. (It is [^.]*\.)", out, re.MULTILINE)
        return found[0] if rc == 0 and len(found) == 1 else (f"exit {rc}: {flat(out + err, 900)}", "")

    def expands(place, **settings):
        return run(["/bin/bash", "-c", f"printf %s {place}"], SBX, env_for(ws, **settings))[1]

    for folder in ("alt", "other"):
        (ws / folder).mkdir()
    for settings, place, real in (
            ({}, '"${CLAUDE_WORKSPACE_ROOT:-$HOME/Claude}/pmo-instance/' + EXEMPT_NAME + '"', list_path(ws)),
            ({"PMO_LOCALIZED_NEEDLES": ws / "alt" / "needles.txt"}, '"${PMO_LOCALIZED_NEEDLES}.exempt"',
             ws / "alt" / "needles.txt"),
            ({"PMO_INSTANCE_PATH": ws / "other"}, '"${PMO_INSTANCE_PATH}/' + EXEMPT_NAME + '"',
             ws / "other" / LIST_NAME)):
        for there in (False, True):
            if there:
                Path(f"{real}.exempt").write_text("another word\n", encoding="utf-8")
            got = last_line(ws, **settings)
            problems += [off(got[0] != place, f"{sorted(settings)}: the place is {got}"),
                         off(got[1].startswith("It is there.") != there, f"{sorted(settings)}, there {there}: {got}"),
                         off(expands(got[0], **settings) != f"{real}.exempt",
                             f"{sorted(settings)}: a shell reads {expands(got[0], **settings)!r}")]
    elsewhere = make_ws("pn-part-elsewhere", [])
    rc, out, err = run([PY, GEN, "--workspace-root", ws], SBX, env_for(elsewhere))
    paths.append((ws, out + err))
    problems.append(off(rc != 0 or exempt_place(True, '"<the folder given with --workspace-root>/pmo-instance/'
                                                + EXEMPT_NAME + '"') not in out,
                        f"--workspace-root: exit {rc}: {flat(out + err, 900)}"))
    line = _gen_module()._exemption_line(SBX / "beside" / "a-list.txt", None, {"HOME": str(SBX)})
    problems.append(off(line != exempt_place(False, 'beside the list, under its name with ".exempt" added'),
                        f"a list outside its base folder: {line!r}"))
    problems += [off(str(ws) in text, f"an output holds the full path of {ws.name}") for ws, text in paths]

    for way in ("exempt", "key and protection"):
        ws = fixture(f"no-key-{way.split()[0]}", records=two_heads())
        ways["full_name"](ws)
        problems += [f"no owner key: {p}" for p in
                     stopped(ws, want=waits(f"{PART} person_id={PB_ID} field=full_name value=1")) if p]
        if way == "exempt":
            write_exempt(ws, part + "\n")
        else:
            ways["full_name"](ws, CLIENT_ID)
            write_record(ws, client_c(extra=[entry("name", part, "high")]))
        problems += [f"no owner key, {way}: {p}" for p in settled(ws) if p]
        under = placed_under(read_list(ws), part)
        problems.append(off(under != ([] if way == "exempt" else [hdr(CLIENT_ID, "high")]),
                            f"no owner key, {way}: the name is under {under}"))
    return problems


def _picture(caption):
    """A whole 1x1 PNG with a text chunk."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
            + chunk(b"tEXt", b"Comment\0" + caption.encode("utf-8"))
            + chunk(b"IDAT", zlib.compress(b"\0\0")) + chunk(b"IEND", b""))


_WHOLE = ("entity_type: Person", f"person_id: {PC_ID}", "full_name: Casey Sample")
# Each kind of page or file in the people folder that stops a run, and how the fixture makes it.
PAGES_THAT_STOP = {
    "no fence before the fields": lambda ws: write_page(ws, "p.md", page(*_WHOLE).split("\n", 1)[1]),
    "a comment after the type": lambda ws: write_page(ws, "p.md", page("entity_type: Person   # a note", *_WHOLE[1:])),
    "the type's key written another way": lambda ws: write_page(ws, "p.md", page("Entity Type: Person", *_WHOLE[1:])),
    "no id": lambda ws: write_page(ws, "p.md", page(_WHOLE[0], _WHOLE[2])),
    "no type, with a name": lambda ws: write_page(ws, "p.md", page(*_WHOLE[1:])),
    "no type and no name, an id alone": lambda ws: write_page(ws, "p.md", page(_WHOLE[1])),
    "pasted as a quote, in lower case": lambda ws: write_page(
        ws, "p.md", "".join(f"> {line}\n" for line in page(*_WHOLE).lower().split("\n"))),
    "saved as UTF-16": lambda ws: write_page(ws, "p.md", page(*_WHOLE).encode("utf-16")),
    "a byte-order mark first": lambda ws: write_page(ws, "p.md", b"\xef\xbb\xbf" + page(*_WHOLE).encode("utf-8")),
    "another file ending, in a subfolder": lambda ws: write_page(ws, "team/p.txt", page(*_WHOLE)),
    "a link that leads nowhere": lambda ws: write_page(ws, "x.md", page(*_WHOLE)).with_name("p.md").symlink_to("none"),
    "a file that cannot be opened": lambda ws: write_page(ws, "p.md", page(*_WHOLE)).chmod(0),
}
RECORDS_THAT_STOP = {
    "no full_name": page(*_WHOLE[:2]),
    "a placeholder for a name": page(*_WHOLE[:2], "full_name: {{FULL_NAME}}"),
}


@person_arm(f"[person-names:page-not-usable] {len(PAGES_THAT_STOP) + len(RECORDS_THAT_STOP)} kinds of page or file in "
            f"the people folder stop the run, by count or id and with no name, and so does a subfolder that cannot be "
            f"listed; controls: the shipped folder passes with no line, four other files are counted, a picture "
            f"whose caption reads like a Person page among them, and copies whose names begin with a dot stop nothing")
def arm_pn_pages():
    mod, problems = _gen_module(), []
    pages = ("in the people folder, 1 page(s) say they are a Person, or cannot be opened, and give no usable record "
             + COPIES)
    nameless = f"1 Person record(s) give no full_name: person_id={PC_ID}"

    def folder(name):
        ws = make_ws(f"pn-pages-{name}", [work_org_a()])
        write_page(ws, "README.md", PEOPLE_README.read_bytes())
        write_person(ws, OPER_ID, OPER_NAME)
        return ws

    def stops(ws):
        try:
            return mod.read_persons(ws / "projects")
        except mod.InputFailure as exc:
            return exc.cls, exc.detail

    root = os.geteuid() == 0                            # root opens every file, so that plant does not bite
    for n, (kind, make) in enumerate(PAGES_THAT_STOP.items()):
        if root and "cannot be opened" in kind:
            continue
        ws = folder(n)
        make(ws)
        problems.append(off(stops(ws) != ("person", pages), f"{kind}: {stops(ws)}"))
    for n, (kind, text) in enumerate(RECORDS_THAT_STOP.items()):
        ws = folder(f"record-{n}")
        write_page(ws, "p.md", text)
        problems.append(off(stops(ws) != ("person", nameless), f"{kind}: {stops(ws)}"))
    if not root:
        ws = folder("shut")
        shut = write_page(ws, "team/p.md", page(*_WHOLE)).parent
        shut.chmod(0)
        problems.append(off(stops(ws) != ("person", pages), f"a subfolder that cannot be listed: {stops(ws)}"))
        shut.chmod(0o700)

    ws = folder("both")
    write_page(ws, "p.md", RECORDS_THAT_STOP["no full_name"])
    write_page(ws, "q.md", page(*_WHOLE[1:]))
    got = pgen(ws, "--apply")
    problems.append(off(got != (3, "INPUT-FAILURE class=person\n", f"generate-protection-needles: {pages}; {nameless}; "
                                f"nothing written\n{PASTE}") or list_path(ws).exists(), f"both halves: {got}"))

    ws = folder("controls")
    rc, out, _e = pgen(ws)
    problems.append(off(rc != 0 or "people folder" in out, f"the shipped folder: exit {rc}: {flat(out)}"))
    write_page(ws, "photo.png", _picture("\n" + "\n".join(_WHOLE)))
    write_page(ws, "notes.md", "Ask Casey about the badge.\n")
    write_page(ws, "badge.md", page("entity_type: System", "system_id: badge", _WHOLE[1]))
    write_page(ws, "lists/phones.csv", "name,phone\n")
    for name, text in ((".person-c-001.md.pre-migration-1", page(*_WHOLE)), (".copy.md", page(*_WHOLE[1:])),
                       (".old/p.md", page(*_WHOLE[1:]))):
        write_page(ws, name, text)
    rc, out, _e = pgen(ws)
    problems.append(off(rc != 0 or "  people folder: 4 other file(s), not read for names" not in out.split("\n"),
                        f"four other files: exit {rc}: {flat(out, 900)}"))
    return problems


def arm_r11():
    words = (*FORBIDDEN, *ROSTER_VALUES, *PERSON_VALUES)
    hits = [(arm, word) for arm, text in ROSTER_CORPUS for word in words if word in text]
    arms = sorted({arm.rsplit(" ", 1)[0] for arm, _t in ROSTER_CORPUS})
    roster = (SBX / "g" / "z1" / "pmo-instance" / ROSTER_NAME).read_text(encoding="utf-8")
    control = PA_NAME in roster and PB_NAME in roster
    report(f"R-11 preview, --apply and --check over the R-3, Z-1 and [person-names:*] fixtures "
           f"({len(ROSTER_CORPUS)} runs, stdout and stderr) carry no organization id, record file name, "
           f"protection value, roster value or name of a Person record; control: the Z-1 roster file "
           f"holds the values",
           not hits and control and "z1" in arms and sum(1 for a in arms if a.startswith("r3-")) >= 10
           and sum(1 for a in arms if a.startswith("pn-")) >= 8,
           f"hits={hits[:6]} arms={arms}")


def _h1_hook(ws):
    layout = ws / "hooks-layout" / "core"
    (layout / "hooks").mkdir(parents=True)
    (layout / "deploy").mkdir(parents=True)
    shutil.copy2(HOOKS / "git-pre-commit-pii.sh", layout / "hooks" / "git-pre-commit-pii.sh")
    shutil.copy2(HOOKS / "git-pre-commit-homes.sh", layout / "hooks" / "git-pre-commit-homes.sh")
    shutil.copy2(LIB, layout / "deploy" / "lib-instance-path.sh")
    return layout / "hooks" / "git-pre-commit-pii.sh"


def _h1_commit(hook, ws, body, tag):
    repo = SBX / "h1-repos" / tag          # a git repository outside the workspace
    new_repo(repo)
    (repo / "note.txt").write_text(body + "\n", encoding="utf-8")
    git(repo, "add", "note.txt")
    rc, _o, _e = run(["/bin/bash", "-p", hook], repo, env_for(ws))
    return rc


def arm_h1():
    """AC-3: a roster name blocks at the commit hook unless exempted; synthetic names (W3-H1)."""
    alias = "Alias Of Example"
    def fixture(name, exempt):
        ws = make_ws(name, [work_org_a(), client_c(extra=[entry("alias", alias, "high")])])
        write_person(ws, PA_ID, PA_NAME, WORK_ORG_ID)
        write_person(ws, OPER_ID, OPER_NAME)
        write_roster(ws, person(PA_ID, name_line("preferred_name", "Sample Placeholder"),
                                name_line("name_spelling", "Sample")))
        if exempt:
            write_exempt(ws, "Sample\n")
        rc, _out, _e = gen(ws, "--apply")
        return ws, rc, read_list(ws), _h1_hook(ws)
    ws, rc, text, hook = fixture("h1", True)
    cws, crc, ctext, chook = fixture("h1-control", False)
    listed = ("Sample" not in text.split("\n")
              and placed_under(text, "Sample Placeholder") == [hdr(WORK_ORG_ID, "high")]
              and placed_under(text, alias) == [hdr(CLIENT_ID, "high")]
              and placed_under(ctext, "Sample") == [hdr(WORK_ORG_ID, "fuzzy")])
    verdicts = {
        "a sample discussion, exempted": _h1_commit(hook, ws, "a sample discussion", "exempt-word"),
        "Sample Placeholder": _h1_commit(hook, ws, "Sample Placeholder", "full-name"),
        "the alias": _h1_commit(hook, ws, alias, "alias"),
        "a sample discussion, not exempted": _h1_commit(chook, cws, "a sample discussion", "control"),
    }
    want = {"a sample discussion, exempted": 0, "Sample Placeholder": 1, "the alias": 1,
            "a sample discussion, not exempted": 1}
    report("H-1 AC-3 through the commit hook, from a repository outside the workspace: the exempted "
           "word passes (exit 0), the two-token name and the alias block (exit 1); control: without "
           "the exemption the word blocks", rc == 0 and crc == 0 and listed and verdicts == want,
           f"apply={rc}/{crc} listed={listed} verdicts={verdicts}")


def arm_u1():
    """DEV (W3): a header line 2 written before the roster joined, or before the Person records
    did, is still a generated line."""
    def fixture(name, line2):
        ws = make_ws(name, [work_org_a()])
        gen(ws, "--apply")
        lines = read_list(ws).split("\n")
        lines[1] = line2
        list_path(ws).write_text("\n".join(lines), encoding="utf-8")
        return ws
    wrong = []
    for n, line2 in enumerate(PRIOR_LINES2, start=1):
        ws = fixture(f"u1-{n}", line2)
        rc_c, out_c, _e = gen(ws, "--check")
        rc_a, out_a, _e2 = gen(ws, "--apply")
        if not (rc_c == 0 and len(rows(out_c)) == 1 and rc_a == 0
                and read_list(ws).split("\n")[1] == GENERATED_COMMENTS[0] and not backups(ws)
                and "the backup: not needed" in out_a):
            wrong.append(f"older line {n}: check={rows(out_c)} apply={rc_a} out: {flat(out_a)}")
    ws2 = fixture("u1-control", "# a hand note")
    rc2, _out2, _e3 = gen(ws2, "--apply")
    report("U-1 a list whose line 2 is one of the two older generated lines: --check reads current "
           "(exit 0), --apply rewrites line 2 and makes no backup; control: a hand comment in its place "
           "is backed up", not wrong and rc2 == 0 and len(backups(ws2)) == 1,
           f"{wrong} control={rc2}/{len(backups(ws2))}")


def arm_m1():
    """M-1: add-organization.py --migrate-protection, then the generator. A flat-list line
    matched to an organization's name moves into its record, so the generator places it in
    that organization's block; an unowned line stays in neutral."""
    flat_list = "organization a\nsample-alias.example\n"
    ws = make_ws("m1", two_heads(), list_text=flat_list)
    root = ws / "projects"
    migrate = [PY, ADD_ORG_PATH, "--root", root, "--migrate-protection", "--workspace-root", ws]
    rc_p, out_p, err_p = run(migrate, SBX, env_for(ws))
    m = re.search(r"^plan digest: ([0-9a-f]{64})$", out_p, re.MULTILINE)
    rc_a, out_a, err_a = run([*migrate, "--apply", "--plan", m.group(1) if m else "0" * 64],
                             SBX, env_for(ws))
    rc_g, out_g, err_g = gen(ws, "--apply")
    text = read_list(ws)
    control = make_ws("m1-control", two_heads(), list_text=flat_list)
    rc_c, _out_c, _err_c = gen(control, "--apply")
    report("M-1 migrate then generate: the matched line moves into its record and the generator "
           "places it in that organization's block, the unowned line stays in neutral (the "
           "migration exits 1 for it); control: generating without the migration leaves the "
           "line in neutral",
           rc_p == 1 and m and rc_a == 1 and rc_g == 0
           and placed_under(text, "organization a") == [hdr(WORK_ORG_ID, "high")]
           and placed_under(text, "sample-alias.example") == [NEUTRAL_HDR]
           and rc_c == 0 and placed_under(read_list(control), "organization a") == [NEUTRAL_HDR],
           f"migrate={rc_p}/{rc_a} gen={rc_g} {flat(err_p + err_a + err_g, 300)} "
           f"headers={headers(text)}")


# --------------------------------------------------------------------------- #

def main():
    try:
        build_layouts()
        if not arm_g0():
            print("G-0 failed: no other arm runs, since none could show what it claims.")
            return finish()
        arm_g1_g2()
        arm_g3()
        arm_g4()
        arm_g5()
        arm_g6()
        g78 = arm_g7_g8()
        arm_g7b()
        arm_g9()
        arm_g10()
        arm_g11()
        arm_g12()
        arm_g13()
        arm_g14()
        arm_g15()
        arm_c1()
        arm_c2()
        arm_c3()
        arm_c4()
        arm_c5(g78)
        arm_c6()
        arm_parity()
        arm_ps()
        arm_pf()
        arm_pn()
        arm_pd()
        arm_r1()
        arm_r2()
        arm_r3()
        arm_r4()
        arm_r5()
        arm_r6()
        arm_r7()
        arm_r8()
        arm_r9()
        arm_r10()
        arm_x1()
        arm_x2()
        arm_x3()
        arm_x4()
        arm_x5()
        arm_x6()
        arm_z1()
        arm_z2()
        arm_s1()
        for person_names in PERSON_ARMS:
            person_names()
        arm_r11()
        arm_h1()
        arm_u1()
        arm_m1()
    except SuiteError as exc:
        report("fixture", False, str(exc))
    finally:
        shutil.rmtree(SBX, ignore_errors=True)
    return finish()


if __name__ == "__main__":
    sys.exit(main())
