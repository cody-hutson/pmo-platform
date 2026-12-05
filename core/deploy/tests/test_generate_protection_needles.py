#!/usr/bin/env python3
"""End-to-end suite for core/deploy/generate-protection-needles.py and the consumer-parity
fixture.

  G-0        the sandbox, the generator's resolved paths and the commit hook's anchored
             needle path agree, all under the sandbox. Every other arm waits on it.
  G-1..G-15  the writer: the list's shape, the backup predicate, the refusals and the
             input failures (exit 0 / 2 / 3), closed and archived organizations, carried
             entries, zero records and a missing instance folder.
  C-1..C-6   --check (the primitive Check 84 runs) and the no-identifier output contract.
  P-1..P-4   one generated list read by the six readers: the commit hook, the push guard,
             the CI block (fixture secret), the filing guard, the Check 25 pipeline and the
             intake-desk pipeline.
  P-D        drift guard: the reader text the parity limbs reproduce is still there.

Hermetic. Fixtures are synthetic (Example Client / example-client, Organization A /
organization-a, Person A, example.org) and live in a temporary folder outside every git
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
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEPLOY = HERE.parent
REPO = DEPLOY.parent.parent
GEN = DEPLOY / "generate-protection-needles.py"
ADD_ORG_PATH = DEPLOY / "tools" / "add-organization.py"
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
    "# Generated from Organization records by core/deploy/generate-protection-needles.py.",
    "# Do not add entries by hand: a hand-added line is kept, moved to the neutral block.",
)
NEUTRAL_HDR = "# protection: organization=neutral confidence=high"
BAK_RE = re.compile(r"\.bak\.\d{8}T\d{6}Z$")
ZEROS = "0" * 40
DATE = "2026-01-01"

# The identifiers and values no generator output may carry (D-7 as amended, D-CR-X1).
CLIENT_ID, CLIENT_NAME, CLIENT_DOMAIN = "example-client", "Example Client", "example.org"
EMPLOYER_ID, EMPLOYER_NAME = "organization-a", "Organization A"
CLIENT_FILE, EMPLOYER_FILE = "client-record.md", "employer-record.md"
HASH_VALUE = "Example#Client"
FORBIDDEN = (CLIENT_ID, EMPLOYER_ID, CLIENT_FILE, EMPLOYER_FILE, CLIENT_NAME, CLIENT_DOMAIN,
             EMPLOYER_NAME, HASH_VALUE, "Person A", "client-record", "employer-record")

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


def org_record(oid, name, relationship, protection, state="active"):
    """A § 3.20 record rendered by add-organization's own renderer."""
    org = {"organization_id": oid, "organization_name": name, "relationship": relationship,
           "protection": protection}
    text = ADD_ORG.render_organization(org, "person-a", DATE).decode("utf-8")
    if state != "active":
        text = text.replace("lifecycle_state: active\n", f"lifecycle_state: {state}\n", 1)
    return text


def client(protection=None, state="active"):
    if protection is None:
        protection = [entry("name", CLIENT_NAME, "high"), entry("domain", CLIENT_DOMAIN, "fuzzy")]
    return CLIENT_FILE, org_record(CLIENT_ID, CLIENT_NAME, "client", protection, state)


def employer(protection, state="active"):
    return EMPLOYER_FILE, org_record(EMPLOYER_ID, EMPLOYER_NAME, "employer", protection, state)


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

_ANCHOR_SH = r'''
set -u
hook_dir="$(cd "$1" && pwd -P)" || exit 9
case "$hook_dir" in */core/hooks) ;; *) exit 9 ;; esac
anchor_ws="$(cd "${hook_dir}/../../.." 2>/dev/null && pwd -P)" || exit 9
. "$2" >/dev/null 2>&1 || exit 9
( unset PMO_INSTANCE_PATH PMO_LOCALIZED_NEEDLES; CLAUDE_WORKSPACE_ROOT="$anchor_ws"; pmo_localized_needles )
'''


def build_layouts():
    TMP.mkdir()
    GEOM_HOOKS.mkdir(parents=True)
    (GEOM / "core" / "deploy").mkdir(parents=True)
    for name in ("git-pre-commit-pii.sh", "git-pre-push-pii.sh"):
        shutil.copy2(HOOKS / name, GEOM_HOOKS / name)
    shutil.copy2(LIB, GEOM / "core" / "deploy" / "lib-instance-path.sh")
    (FG_HOOKS / "lib").mkdir(parents=True)
    (FG / ".config" / "pmo-platform").mkdir(parents=True)
    shutil.copy2(HOOKS / "block-scope-segregation.sh", FG_HOOKS / "block-scope-segregation.sh")
    shutil.copy2(HOOKS / "lib" / "dep-resolve.sh", FG_HOOKS / "lib" / "dep-resolve.sh")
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
                                            "PMO_LOCALIZED_NEEDLES")}
    try:
        os.environ["CLAUDE_WORKSPACE_ROOT"] = str(SBX)
        os.environ.pop("PMO_INSTANCE_PATH", None)
        os.environ.pop("PMO_LOCALIZED_NEEDLES", None)
        lp, ops = gen_mod.resolve_paths(None)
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
          and rc == 0 and anchored.startswith(under) and anchored == str(lp))
    report("G-0 the sandbox is outside every git work tree; the generator's list path and "
           "operations root, and the commit hook's anchored needle path, are under it and agree",
           ok, f"in-tree={not not_in_tree} list-under={str(lp).startswith(under)} "
               f"ops-under={str(ops).startswith(under)} anchor-rc={rc} "
               f"anchor-under={anchored.startswith(under)} agree={anchored == str(lp)}")
    return ok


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
    ws = make_ws("g4", [client(), employer([])], list_text=old)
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
                        employer([entry("name", EMPLOYER_NAME, "high")], state="archived")])
    rc, out, _err = gen(ws, "--apply")
    text = list_path(ws).read_text(encoding="utf-8") if list_path(ws).exists() else ""
    ok = (rc == 0 and block_of(text, hdr(CLIENT_ID, "high")) == [CLIENT_NAME]
          and block_of(text, hdr(EMPLOYER_ID, "high")) == [EMPLOYER_NAME]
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


class Readers:
    def __init__(self, needles_text):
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
        for rel in ("core/hooks/git-pre-push-pii.sh", "core/hooks/git-pre-commit-pii.sh",
                    "core/deploy/lib-instance-path.sh"):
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

    def all_six(self, body):
        ci, _summary = self.ci_block_run(body)
        return {"commit hook": self.commit_hook(body), "push guard": self.push_guard(body),
                "CI block": ci, "filing guard": self.filing_guard(body),
                "Check 25": self.check25(body), "intake-desk": self.intake(body)}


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
    cases = (
        ("P-1", "AC-2 planted", f"Kickoff notes for {CLIENT_NAME} this week", 6, set()),
        ("P-2", "case variant", f"kickoff notes for {CLIENT_NAME.lower()} this week", 5, {"Check 25"}),
        ("P-3", "control body with no planted string", "Kickoff notes for the team this week", 0, None),
        ("P-4", "a body that is only a header line", header_line, 0, None),
    )
    for arm, what, body, want, unflagged in cases:
        try:
            verdicts = readers.all_six(body)
        except SuiteError as exc:
            report(f"{arm} {what}", False, str(exc))
            continue
        flagged = {k for k, v in verdicts.items() if v == "flagged"}
        errors = {k: v for k, v in verdicts.items() if v not in ("flagged", "clean")}
        ok = len(flagged) == want and not errors
        if unflagged is not None:
            ok = ok and set(verdicts) - flagged == unflagged
        report(f"{arm} {what}: {want}/6 readers flag it", ok,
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
    report("P-D drift guard: the reader text the Check 25, intake-desk and CI limbs reproduce is "
           "unchanged", all(checks.values()), "; ".join(k for k, v in checks.items() if not v))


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
        arm_pd()
    except SuiteError as exc:
        report("fixture", False, str(exc))
    finally:
        shutil.rmtree(SBX, ignore_errors=True)
    return finish()


if __name__ == "__main__":
    sys.exit(main())
