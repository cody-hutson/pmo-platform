#!/usr/bin/env python3
"""check-tested-tree.py — the identical-tree skip's identity step.

WHAT IT DECIDES. On a push to `main`, whether a job may skip its suites because
the pushed tree is a tree its pull request's run already tested and passed
(the identical-tree skip of {{ADR:merge-time-verification-without-a-merge-queue}},
item (6), reporting under {{ADR:ci-change-selection-always-reports}}). The verdict
is `skip` only when every condition below holds, read at the time of the push.
They are evaluated in order; the first that fails ends evaluation with
`verdict=run` and its reason.

    0  this tool's own self-test passes, in-process            engine-untrusted
    1  GITHUB_EVENT_NAME is push and GITHUB_REF is main         not-a-push
    2  GITHUB_RUN_ATTEMPT is 1 (a manual re-run always tests)   manual-rerun
    3  HEAD equals GITHUB_SHA; the pushed tree is HEAD^{tree}   unreadable
    4  the event's `before` is present and not all-zero         unreadable
    5  exactly one merged pull request into main produced it    no-single-pr
    5b the pushed commit's parents are exactly (before, head)   not-a-merge-commit
    6  before is an ancestor of the head (compare behind_by 0)  base-not-ancestor
    7  the pushed tree equals the head's tree                   tree-differs
    7b the workflow's pull_request trigger is filtered to main,
       read from the workflow file at HEAD                      pr-trigger-unfiltered
    8  the latest pull_request run of this workflow for the
       head, at its latest attempt, completed the job named by
       --job with success                                       no-passing-run
    9  no account can rewrite main (the precondition, read live) main-rewritable /
                                                                precondition-unread
    -  a read that fails, times out (30 s), is refused or does
       not parse                                                unreadable
    -  any other exception before the outputs are written       crash

THE PRECONDITION, PER PATH. The proof that the tested tree is the head's tree
rests on `main` only advancing. It holds by one of two paths, each read whole,
never assembled from facts of different sources:
  classic  one branch protection rule on main blocks force pushes AND deletions
           AND applies to administrators (enforce_admins). Read from the REST
           protection endpoint; when that is refused, from the GraphQL
           branchProtectionRule of refs/heads/main.
  ruleset  the active rules on main include a non_fast_forward rule and a
           deletion rule, each from a ruleset whose bypass_actors list is
           present and empty.
Each path is yes | no | unread. The precondition holds when either path is
yes. It reads `main-rewritable` when both paths are no, and
`precondition-unread` otherwise. The branch object's
required_status_checks.enforcement_level is reported as a field of the
annotation only, marked inferred, and never decides anything. The facts are
read on every first-attempt push and reported whatever reason decides.

OUTPUTS FIRST, REPORT LAST. `decide` writes `verdict`, `reason` and `relied-on`
to $GITHUB_OUTPUT, then prints its line, the AGGREGATE line (with --aggregate-line, on skip;
no workflow step passes it: the hook harness's phase join prints its own skip line where it takes
the skip), the step-summary line, and as its LAST statement the check run's one
`identical-tree selection` annotation. A failure after the outputs are written
appends `verdict=run` and exits non-zero, so the step fails and the gated
steps, which require the step's success as well as `verdict=skip`, all run.
Before the outputs are written every exception is caught and reads
`verdict=run reason=crash`, exit 0.

STRINGS (the conventions shared with the sibling selections).
    identical-tree skip: tree <tree-id> passed in <job-url> (job "<job-name>", attempt <n>)
    identical-tree check: run (<reason>)
    AGGREGATE: SKIPPED  tree=<tree-id>  relied-on=<job-url>
    ::notice title=identical-tree selection::verdict=<v> reason=<r> ...
The job URL is the relied-on job's attempt-specific html_url. The AGGREGATE
skip line deliberately does not match `AGGREGATE: PASS=<n>  FAIL=<n>`, so a
skip can never read as a passing harness.

USAGE.
    check-tested-tree.py decide --job NAME [--aggregate-line]
    check-tested-tree.py decide --replay MERGE_SHA --before SHA --job NAME
                                [--workflow FILE] [--repo OWNER/REPO]
    check-tested-tree.py --self-test
`--replay` reads live history with the caller's `gh` token, prints the verdict
and writes no step output. `decide` exits 0 (2 on a usage error, 1 only when a
failure follows the written outputs). `--self-test` exits 0 or 1.

DEPENDENCIES. Python standard library, `git`, and `gh` (both preinstalled on
GitHub-hosted runners). `decide` imports no third-party module, so a runner
without PyYAML still decides.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TIMEOUT_S = 30
ZERO_SHA = "0" * 40
HEX40 = re.compile(r"^[0-9a-f]{40}$")
JOB_URL = re.compile(r"^https://github\.com/[^/\s]+/[^/\s]+/actions/runs/\d+/job/\d+$")
SKIP_REASON = "tree-passed"
REPO_ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"


class Unreadable(Exception):
    """A read failed, timed out, was refused or did not parse."""


class Run(Exception):
    """A condition failed: the verdict is run, with this reason."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


# ── reads ────────────────────────────────────────────────────────────────────

def gh_fetch(path: str, query: str | None = None):
    """The live read seam: `gh api` with a 30-s bound. Any failure is Unreadable."""
    cmd = ["gh", "api", "-H", "Accept: application/vnd.github+json"]
    cmd += ["graphql", "-f", "query=" + query] if query is not None else [path]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Unreadable(f"{path}: {exc.__class__.__name__}") from exc
    if proc.returncode != 0:
        raise Unreadable(f"{path}: gh exit {proc.returncode}: {proc.stderr.strip()[:200]}")
    try:
        return json.loads(proc.stdout)
    except ValueError as exc:
        raise Unreadable(f"{path}: unparseable JSON") from exc


def git(repo: Path, *args: str, env: dict | None = None) -> str:
    try:
        proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                              text=True, timeout=TIMEOUT_S, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Unreadable(f"git {args[0]}: {exc.__class__.__name__}") from exc
    if proc.returncode != 0:
        raise Unreadable(f"git {args[0]}: exit {proc.returncode}")
    return proc.stdout


def _get(obj, *keys):
    for k in keys:
        if not isinstance(obj, dict) or k not in obj:
            raise Unreadable("missing field " + ".".join(map(str, keys)))
        obj = obj[k]
    return obj


def pr_trigger_filtered(text: str) -> bool | None:
    """True when the workflow's `pull_request` trigger is filtered to exactly main.

    A line-based read of the `on:` block, so `decide` needs no YAML module: the
    trigger must be `pull_request:` with a `branches:` list that is exactly
    [main], inline (`branches: [main]`) or as a block (`- main`). Returns False
    for an unfiltered or wider trigger and None when no `on:` block is found.
    """
    lines = text.splitlines()
    on_at = next((i for i, ln in enumerate(lines) if re.match(r"^(on|'on'|\"on\"):\s*(#.*)?$", ln)), None)
    if on_at is None:
        return None
    block = []
    for ln in lines[on_at + 1:]:
        if ln.strip() and not ln.startswith((" ", "\t")):
            break
        block.append(ln)
    pr_at = next((i for i, ln in enumerate(block) if re.match(r"^\s+pull_request:\s*(#.*)?$", ln)), None)
    if pr_at is None:
        # A bare `pull_request` in a list or inline form is unfiltered.
        return False if any(re.search(r"\bpull_request\b(?!_)", ln) for ln in block) else None
    indent = len(block[pr_at]) - len(block[pr_at].lstrip())
    body = []
    for ln in block[pr_at + 1:]:
        if ln.strip() and (len(ln) - len(ln.lstrip())) <= indent:
            break
        if ln.strip() and not ln.strip().startswith("#"):
            body.append(ln.strip())
    if any(b.startswith("branches-ignore") for b in body):
        return False
    for j, b in enumerate(body):
        m = re.match(r"^branches:\s*(.*?)\s*(#.*)?$", b)
        if not m:
            continue
        if m.group(1):
            return re.sub(r"\s", "", m.group(1)) in ("[main]", "['main']", '["main"]')
        items = []
        for nxt in body[j + 1:]:
            mm = re.match(r"^-\s*['\"]?([^'\"\s#]+)['\"]?\s*(#.*)?$", nxt)
            if not mm:
                break
            items.append(mm.group(1))
        return items == ["main"]
    return False


def read_precondition(fetch, repo: str) -> dict:
    """The live read of "no account can rewrite main", per path."""
    facts = {"force": "unread", "deletion": "unread", "admins": "unread",
             "classic": "unread", "ruleset": "unread", "enforcement-level": "unread"}

    def yn(blocked: bool) -> str:
        return "yes" if blocked else "no"

    classic = None
    try:
        p = fetch(f"repos/{repo}/branches/main/protection")
        classic = (not _get(p, "allow_force_pushes", "enabled"),
                   not _get(p, "allow_deletions", "enabled"),
                   bool(_get(p, "enforce_admins", "enabled")))
    except Unreadable:
        owner, _, name = repo.partition("/")
        q = ('query{repository(owner:"%s",name:"%s"){ref(qualifiedName:"refs/heads/main")'
             '{branchProtectionRule{allowsForcePushes allowsDeletions isAdminEnforced}}}}' % (owner, name))
        try:
            rule = _get(fetch("graphql", q), "data", "repository", "ref", "branchProtectionRule")
            if isinstance(rule, dict):
                classic = (not _get(rule, "allowsForcePushes"), not _get(rule, "allowsDeletions"),
                           bool(_get(rule, "isAdminEnforced")))
        except Unreadable:
            classic = None
    if classic is not None:
        facts["force"], facts["deletion"], facts["admins"] = (yn(v) for v in classic)
        facts["classic"] = "yes" if all(classic) else "no"

    try:
        b = fetch(f"repos/{repo}/branches/main")
        level = (b.get("protection") or {}).get("required_status_checks", {}).get("enforcement_level")
        if isinstance(level, str) and level:
            facts["enforcement-level"] = level
    except (Unreadable, AttributeError):
        pass

    try:
        rules = fetch(f"repos/{repo}/rules/branches/main?per_page=100")
        if not isinstance(rules, list) or len(rules) >= 100:
            raise Unreadable("rules list unreadable or a full page")
        state = {}
        for kind in ("non_fast_forward", "deletion"):
            ids = {r.get("ruleset_id") for r in rules if isinstance(r, dict) and r.get("type") == kind}
            verdicts = set()
            for rid in ids:
                try:
                    rs = fetch(f"repos/{repo}/rulesets/{rid}")
                    bypass = rs.get("bypass_actors") if isinstance(rs, dict) else None
                    if bypass is None or rs.get("enforcement") is None:
                        verdicts.add("unread")
                    elif bypass == [] and rs.get("enforcement") == "active":
                        verdicts.add("yes")
                    else:
                        verdicts.add("no")
                except Unreadable:
                    verdicts.add("unread")
            state[kind] = "yes" if "yes" in verdicts else ("unread" if "unread" in verdicts else "no")
        vals = set(state.values())
        facts["ruleset"] = "yes" if vals == {"yes"} else ("no" if "no" in vals else "unread")
    except Unreadable:
        facts["ruleset"] = "unread"
    return facts


def precondition_reason(facts: dict) -> str | None:
    if "yes" in (facts["classic"], facts["ruleset"]):
        return None
    if facts["classic"] == "no" and facts["ruleset"] == "no":
        return "main-rewritable"
    return "precondition-unread"


# ── the decision ─────────────────────────────────────────────────────────────

def evaluate(env: dict, job: str, fetch, repo_dir: Path, self_test=None, replay=None,
             git_env: dict | None = None) -> dict:
    """Return {verdict, reason, tree, relied, attempt, facts}. Never raises Unreadable."""
    out = {"verdict": "run", "reason": "", "tree": "", "relied": "", "attempt": "", "facts": None}
    try:
        if self_test is not None and not self_test():
            raise Run("engine-untrusted")
        repo = env.get("GITHUB_REPOSITORY", "")
        if replay is None:
            if env.get("GITHUB_EVENT_NAME") != "push" or env.get("GITHUB_REF") != "refs/heads/main":
                raise Run("not-a-push")
            attempt = env.get("GITHUB_RUN_ATTEMPT")
            if not attempt:
                raise Run("unreadable")
            if attempt != "1":
                raise Run("manual-rerun")
        if not re.match(r"^[^/\s]+/[^/\s]+$", repo):
            raise Run("unreadable")
        try:
            if replay is None:
                sha = env.get("GITHUB_SHA", "")
                if git(repo_dir, "rev-parse", "HEAD", env=git_env).strip() != sha or not HEX40.match(sha):
                    raise Run("unreadable")
                t_push = git(repo_dir, "rev-parse", "HEAD^{tree}", env=git_env).strip()
                try:
                    before = json.loads(Path(env.get("GITHUB_EVENT_PATH", "")).read_text()).get("before")
                except (OSError, ValueError, AttributeError) as exc:
                    raise Unreadable("event payload") from exc
            else:
                sha, before = replay
                t_push = _get(fetch(f"repos/{repo}/git/commits/{sha}"), "tree", "sha")
            if not HEX40.match(t_push or ""):
                raise Run("unreadable")
            out["tree"] = t_push
            if not isinstance(before, str) or not HEX40.match(before) or before == ZERO_SHA:
                raise Run("unreadable")

            out["facts"] = read_precondition(fetch, repo)

            pulls = fetch(f"repos/{repo}/commits/{sha}/pulls?per_page=100")
            if not isinstance(pulls, list) or len(pulls) >= 100:
                raise Unreadable("pulls list")
            merged = [p for p in pulls if isinstance(p, dict) and p.get("merged_at")
                      and p.get("merge_commit_sha") == sha
                      and (p.get("base") or {}).get("ref") == "main"]
            if len(merged) != 1:
                raise Run("no-single-pr")
            head = _get(merged[0], "head", "sha")
            if not HEX40.match(head or ""):
                raise Run("unreadable")

            parents = [_get(p, "sha") for p in _get(fetch(f"repos/{repo}/git/commits/{sha}"), "parents")]
            if parents != [before, head]:
                raise Run("not-a-merge-commit")

            cmp_ = fetch(f"repos/{repo}/compare/{before}...{head}")
            if _get(cmp_, "behind_by") != 0:
                raise Run("base-not-ancestor")

            if _get(fetch(f"repos/{repo}/git/commits/{head}"), "tree", "sha") != t_push:
                raise Run("tree-differs")

            wf_ref = env.get("GITHUB_WORKFLOW_REF", "")
            wf_path = wf_ref.split("@", 1)[0].split("/", 2)[-1] if "@" in wf_ref else ""
            if not wf_path.startswith(".github/workflows/"):
                raise Run("unreadable")
            if replay is None:
                wf_text = git(repo_dir, "show", f"HEAD:{wf_path}", env=git_env)
            else:
                wf_text = git(repo_dir, "show", f"{sha}:{wf_path}")
            filtered = pr_trigger_filtered(wf_text)
            if filtered is None:
                raise Run("unreadable")
            if not filtered:
                raise Run("pr-trigger-unfiltered")

            wf_file = wf_path.rsplit("/", 1)[-1]
            runs = _get(fetch(f"repos/{repo}/actions/workflows/{wf_file}/runs"
                              f"?event=pull_request&head_sha={head}&per_page=100"), "workflow_runs")
            runs = [r for r in runs if isinstance(r, dict) and r.get("head_sha") == head]
            if not runs:
                raise Run("no-passing-run")
            latest = max(runs, key=lambda r: (str(r.get("created_at", "")), int(r.get("id", 0))))
            n = int(_get(latest, "run_attempt"))
            jobs_doc = fetch(f"repos/{repo}/actions/runs/{_get(latest, 'id')}/attempts/{n}/jobs?per_page=100")
            jobs = _get(jobs_doc, "jobs")
            if int(jobs_doc.get("total_count", len(jobs))) > len(jobs):
                raise Unreadable("jobs list truncated")
            named = [j for j in jobs if isinstance(j, dict) and j.get("name") == job]
            if len(named) > 1:
                raise Run("unreadable")
            if not named or named[0].get("status") != "completed" or named[0].get("conclusion") != "success":
                raise Run("no-passing-run")
            url = str(named[0].get("html_url", ""))
            if not JOB_URL.match(url):
                raise Run("unreadable")

            reason = precondition_reason(out["facts"])
            if reason:
                raise Run(reason)
            out.update(verdict="skip", reason=SKIP_REASON, relied=url, attempt=str(n))
        except Unreadable:
            raise Run("unreadable")
    except Run as r:
        out.update(verdict="run", reason=r.reason, relied="", attempt="")
    except Exception:  # noqa: BLE001 — any other failure before the outputs reads crash
        out.update(verdict="run", reason="crash", relied="", attempt="")
    return out


def selection_message(res: dict) -> str:
    parts = [f"verdict={res['verdict']}", f"reason={res['reason']}"]
    if res["tree"]:
        parts.append(f"tree={res['tree']}")
    if res["verdict"] == "skip":
        parts += [f"relied-on={res['relied']}", f"attempt={res['attempt']}"]
    f = res["facts"]
    if f is None:
        parts.append("precondition=not-evaluated")
    else:
        parts += [f"force={f['force']}", f"deletion={f['deletion']}", f"admins={f['admins']}",
                  f"ruleset={f['ruleset']}", f"enforcement-level-inferred={f['enforcement-level']}"]
    return " ".join(parts)


def emit(res: dict, job: str, aggregate: bool, output_path: str, summary_path: str,
         out=sys.stdout, inject_late_crash: bool = False) -> int:
    """Outputs first, report last. A failure after the outputs fails the step."""
    with open(output_path, "a", encoding="utf-8") as fh:
        fh.write(f"verdict={res['verdict']}\nreason={res['reason']}\nrelied-on={res['relied']}\n")
    try:
        if inject_late_crash:
            raise RuntimeError("injected failure after the outputs were written")
        if res["verdict"] == "skip":
            line = (f"identical-tree skip: tree {res['tree']} passed in {res['relied']} "
                    f"(job \"{job}\", attempt {res['attempt']})")
        else:
            line = f"identical-tree check: run ({res['reason']})"
        print(line, file=out)
        if aggregate and res["verdict"] == "skip":
            print(f"AGGREGATE: SKIPPED  tree={res['tree']}  relied-on={res['relied']}", file=out)
        if summary_path:
            with open(summary_path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        msg = selection_message(res).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::notice title=identical-tree selection::{msg}", file=out)
        out.flush()
        return 0
    except Exception as exc:  # noqa: BLE001
        with open(output_path, "a", encoding="utf-8") as fh:
            fh.write("verdict=run\nreason=crash\nrelied-on=\n")
        print(f"identical-tree check: FAILED after the outputs were written ({exc}); "
              "verdict=run, and this step fails so every gated step runs", file=out)
        return 1


# ── self-test ────────────────────────────────────────────────────────────────

WF_FILTERED = "name: t\non:\n  push:\n    branches: [main]\n  pull_request:\n    branches: [main]\njobs: {}\n"
WF_UNFILTERED = "name: t\non:\n  push:\n    branches: [main]\n  pull_request:\njobs: {}\n"
REPO = "o/r"
JOB = "Shell harness (macOS)"


def _hermetic_env(home: str) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=home, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid",
               GIT_AUTHOR_DATE="2000-01-01T00:00:00Z", GIT_COMMITTER_DATE="2000-01-01T00:00:00Z")
    return env


def _fixture(root: Path, wf_text: str) -> dict:
    """A real repository: base B, head H (B plus one file), merges M (tree H), D (tree H plus
    one file) and S (one parent, tree H). Hermetic: no inherited git configuration, signing
    or identity, and every command is pinned to this directory."""
    root.mkdir(parents=True)
    env = _hermetic_env(str(root.parent))
    g = lambda *a, inp=None: subprocess.run(  # noqa: E731
        ["git", "-C", str(root), "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *a],
        input=inp, capture_output=True, text=True, check=True, env=env, timeout=TIMEOUT_S).stdout.strip()
    g("init", "-q")

    def tree(files: dict) -> str:
        idx = root / ".git" / "fixture-index"
        ienv = dict(env, GIT_INDEX_FILE=str(idx))
        if idx.exists():
            idx.unlink()
        for path, body in files.items():
            blob = subprocess.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=body,
                                  capture_output=True, text=True, check=True, env=env).stdout.strip()
            subprocess.run(["git", "-C", str(root), "update-index", "--add", "--cacheinfo",
                            f"100644,{blob},{path}"], capture_output=True, check=True, env=ienv)
        return subprocess.run(["git", "-C", str(root), "write-tree"], capture_output=True, text=True,
                              check=True, env=ienv).stdout.strip()

    base_files = {".github/workflows/install-tests.yml": wf_text, "a.txt": "a\n"}
    head_files = dict(base_files, **{"b.txt": "b\n"})
    t_b, t_h = tree(base_files), tree(head_files)
    t_d = tree(dict(head_files, **{"c.txt": "c\n"}))
    b = g("commit-tree", t_b, "-m", "base")
    h = g("commit-tree", t_h, "-p", b, "-m", "head")
    m = g("commit-tree", t_h, "-p", b, "-p", h, "-m", "merge")
    d = g("commit-tree", t_d, "-p", b, "-p", h, "-m", "merge-differing")
    s = g("commit-tree", t_h, "-p", b, "-m", "squash")
    return {"dir": root, "env": env, "g": g, "B": b, "H": h, "M": m, "D": d, "S": s,
            "T_H": t_h, "T_D": t_d}


def _world(fx: dict, push: str) -> dict:
    """The API answers for a push of `push`, as a mapping the stub fetch reads."""
    tree_of = {fx["M"]: fx["T_H"], fx["D"]: fx["T_D"], fx["S"]: fx["T_H"]}
    parents = [{"sha": fx["B"]}, {"sha": fx["H"]}] if push != fx["S"] else [{"sha": fx["B"]}]
    url = "https://github.com/o/r/actions/runs/101/job/9001"
    return {
        f"repos/{REPO}/commits/{push}/pulls?per_page=100": [
            {"merged_at": "2000-01-01T00:00:00Z", "merge_commit_sha": push,
             "base": {"ref": "main"}, "head": {"sha": fx["H"]}}],
        f"repos/{REPO}/git/commits/{push}": {"parents": parents, "tree": {"sha": tree_of[push]}},
        f"repos/{REPO}/compare/{fx['B']}...{fx['H']}": {"behind_by": 0, "ahead_by": 1},
        f"repos/{REPO}/git/commits/{fx['H']}": {"tree": {"sha": fx["T_H"]}},
        f"repos/{REPO}/actions/workflows/install-tests.yml/runs?event=pull_request&head_sha={fx['H']}&per_page=100":
            {"workflow_runs": [{"id": 101, "run_attempt": 1, "head_sha": fx["H"],
                                "created_at": "2000-01-01T00:00:00Z"}]},
        f"repos/{REPO}/actions/runs/101/attempts/1/jobs?per_page=100":
            {"total_count": 1, "jobs": [{"name": JOB, "status": "completed", "conclusion": "success",
                                         "html_url": url}]},
        f"repos/{REPO}/branches/main/protection": {
            "allow_force_pushes": {"enabled": False}, "allow_deletions": {"enabled": False},
            "enforce_admins": {"enabled": True}},
        f"repos/{REPO}/branches/main": {"protection": {"required_status_checks": {"enforcement_level": "everyone"}}},
        f"repos/{REPO}/rules/branches/main?per_page=100": [],
    }


def _stub(world: dict):
    def fetch(path, query=None):
        key = "graphql" if path == "graphql" else path
        if key not in world:
            raise Unreadable("no fixture for " + key)
        val = world[key]
        if isinstance(val, Exception):
            raise val
        return json.loads(json.dumps(val))
    return fetch


def _env(fx: dict, push: str, **over) -> dict:
    ev = fx["dir"].parent / f"event-{push[:7]}.json"
    ev.write_text(json.dumps({"before": fx["B"]}))
    env = {"GITHUB_EVENT_NAME": "push", "GITHUB_REF": "refs/heads/main", "GITHUB_SHA": push,
           "GITHUB_EVENT_PATH": str(ev), "GITHUB_REPOSITORY": REPO, "GITHUB_RUN_ATTEMPT": "1",
           "GITHUB_WORKFLOW_REF": "o/r/.github/workflows/install-tests.yml@refs/heads/main"}
    env.update(over)
    return env


def _checkout(fx: dict, sha: str) -> None:
    fx["g"]("update-ref", "HEAD", sha)


def wiring_findings(files: dict[str, str]) -> list[str]:
    """Every `check-tested-tree.py decide --job X` sits inside the job whose `name:` is X.

    A line-based read: under `jobs:`, a two-space key opens a job and a four-space
    `name:` names it. A decide line outside a named job is a finding too."""
    findings = []
    for rel, text in sorted(files.items()):
        in_jobs, job_name = False, None
        for no, ln in enumerate(text.splitlines(), 1):
            if re.match(r"^jobs:\s*$", ln):
                in_jobs = True
                continue
            if in_jobs and re.match(r"^  [A-Za-z0-9_-]+:\s*$", ln):
                job_name = None
            m = re.match(r"^    name:\s*(.+?)\s*$", ln)
            if in_jobs and m:
                job_name = m.group(1).strip("'\"")
            if "check-tested-tree.py decide" in ln and not ln.lstrip().startswith("#"):
                jm = re.search(r'--job\s+"([^"]+)"', ln)
                if not jm:
                    findings.append(f"{rel}:{no}: decide without a quoted --job")
                elif jm.group(1) != job_name:
                    findings.append(f"{rel}:{no}: --job \"{jm.group(1)}\" sits in job \"{job_name}\"")
    return findings


def run_arms(verbose: bool, include_wiring: bool) -> bool:
    results: list[tuple[str, bool, str]] = []

    def check(label: str, ok: bool, detail: str = "") -> None:
        results.append((label, bool(ok), detail))

    tmp = Path(tempfile.mkdtemp(prefix="tested-tree-selftest-"))
    try:
        fx = _fixture(tmp / "repo", WF_FILTERED)
        for k in ("T_H", "T_D", "M", "D", "H", "B"):
            if not HEX40.match(fx[k]):
                check("TT-FIXTURE", False, f"{k} is not a 40-hex id git produced")
        check("TT-FIXTURE", fx["T_H"] != fx["T_D"], "the head tree and the differing tree are distinct")

        def run(push, world_over=None, env_over=None, job=JOB, fx_=None):
            f = fx_ or fx
            _checkout(f, push)
            w = _world(f, push)
            w.update(world_over or {})
            return evaluate(_env(f, push, **(env_over or {})), job, _stub(w), f["dir"], git_env=f["env"])

        def expect(label, res, verdict, reason):
            check(label, res["verdict"] == verdict and res["reason"] == reason,
                  f"got verdict={res['verdict']} reason={res['reason']}")

        res = run(fx["M"])
        check("TT-SAME", res["verdict"] == "skip" and res["reason"] == SKIP_REASON
              and res["tree"] == fx["T_H"] and JOB_URL.match(res["relied"]) and res["attempt"] == "1",
              f"got {res['verdict']} {res['reason']}")
        expect("TT-DIFF", run(fx["D"]), "run", "tree-differs")
        expect("TT-BEHIND", run(fx["M"], {f"repos/{REPO}/compare/{fx['B']}...{fx['H']}": {"behind_by": 1}}),
               "run", "base-not-ancestor")
        expect("TT-SCHED", run(fx["M"], env_over={"GITHUB_EVENT_NAME": "schedule"}), "run", "not-a-push")
        expect("TT-PR", run(fx["M"], env_over={"GITHUB_EVENT_NAME": "pull_request"}), "run", "not-a-push")
        expect("TT-RERUN", run(fx["M"], env_over={"GITHUB_RUN_ATTEMPT": "2"}), "run", "manual-rerun")
        expect("TT-NOPR", run(fx["M"], {f"repos/{REPO}/commits/{fx['M']}/pulls?per_page=100": []}),
               "run", "no-single-pr")
        two = _world(fx, fx["M"])[f"repos/{REPO}/commits/{fx['M']}/pulls?per_page=100"] * 2
        expect("TT-MULTIPR", run(fx["M"], {f"repos/{REPO}/commits/{fx['M']}/pulls?per_page=100": two}),
               "run", "no-single-pr")
        expect("TT-SQUASH", run(fx["S"]), "run", "not-a-merge-commit")
        jobs_key = f"repos/{REPO}/actions/runs/101/attempts/1/jobs?per_page=100"
        url = "https://github.com/o/r/actions/runs/101/job/9001"
        expect("TT-JOBFAIL", run(fx["M"], {jobs_key: {"jobs": [
            {"name": JOB, "status": "completed", "conclusion": "failure", "html_url": url}]}}),
            "run", "no-passing-run")
        expect("TT-JOBNAME", run(fx["M"], job="Shell harness (macOS) "), "run", "no-passing-run")
        expect("TT-UNREAD", run(fx["M"], {f"repos/{REPO}/git/commits/{fx['H']}": Unreadable("HTTP 403")}),
               "run", "unreadable")
        expect("TT-UNREAD-HEAD", run(fx["M"], env_over={"GITHUB_SHA": fx["D"]}), "run", "unreadable")
        _checkout(fx, fx["M"])
        ev = tmp / "event-zero.json"
        ev.write_text(json.dumps({"before": ZERO_SHA}))
        expect("TT-NOBEFORE", evaluate(_env(fx, fx["M"], GITHUB_EVENT_PATH=str(ev)), JOB,
                                       _stub(_world(fx, fx["M"])), fx["dir"], git_env=fx["env"]),
               "run", "unreadable")
        runs_key = (f"repos/{REPO}/actions/workflows/install-tests.yml/runs?event=pull_request"
                    f"&head_sha={fx['H']}&per_page=100")
        expect("TT-EARLYPASS", run(fx["M"], {
            runs_key: {"workflow_runs": [{"id": 101, "run_attempt": 2, "head_sha": fx["H"],
                                          "created_at": "2000-01-01T00:00:00Z"}]},
            f"repos/{REPO}/actions/runs/101/attempts/2/jobs?per_page=100": {"jobs": [
                {"name": JOB, "status": "completed", "conclusion": "failure", "html_url": url}]}}),
            "run", "no-passing-run")
        expect("TT-INPROGRESS", run(fx["M"], {jobs_key: {"jobs": [
            {"name": JOB, "status": "in_progress", "conclusion": None, "html_url": url}]}}),
            "run", "no-passing-run")
        expect("TT-OLDERPASS", run(fx["M"], {
            runs_key: {"workflow_runs": [
                {"id": 101, "run_attempt": 1, "head_sha": fx["H"], "created_at": "2000-01-01T00:00:00Z"},
                {"id": 102, "run_attempt": 1, "head_sha": fx["H"], "created_at": "2000-01-02T00:00:00Z"}]},
            f"repos/{REPO}/actions/runs/102/attempts/1/jobs?per_page=100": {"jobs": [
                {"name": JOB, "status": "completed", "conclusion": "cancelled", "html_url": url}]}}),
            "run", "no-passing-run")

        fx_u = _fixture(tmp / "repo-unfiltered", WF_UNFILTERED)
        expect("TT-UNFILTERED", run(fx_u["M"], fx_=fx_u), "run", "pr-trigger-unfiltered")
        check("TT-TRIGGER-READ", pr_trigger_filtered(WF_FILTERED) is True
              and pr_trigger_filtered(WF_UNFILTERED) is False
              and pr_trigger_filtered(WF_FILTERED.replace("[main]\njobs", "[main, dev]\njobs")) is False
              and pr_trigger_filtered("on:\n  pull_request:\n    branches:\n      - main\n") is True
              and pr_trigger_filtered("on: [push, pull_request]\n") is None
              and pr_trigger_filtered("on:\n  - push\n  - pull_request\n") is False,
              "inline, block, wider and unfiltered trigger forms")

        # The precondition, per path.
        prot = f"repos/{REPO}/branches/main/protection"
        rules = f"repos/{REPO}/rules/branches/main?per_page=100"

        def p(force, deletion, admins):
            return {"allow_force_pushes": {"enabled": force}, "allow_deletions": {"enabled": deletion},
                    "enforce_admins": {"enabled": admins}}

        expect("TT-PC-FORCE-NO", run(fx["M"], {prot: p(True, False, True)}), "run", "main-rewritable")
        expect("TT-PC-DELETION-NO", run(fx["M"], {prot: p(False, True, True)}), "run", "main-rewritable")
        expect("TT-PC-ADMINS-NO", run(fx["M"], {prot: p(False, False, False)}), "run", "main-rewritable")
        gq_rule = lambda f_, d_, a_: {"data": {"repository": {"ref": {"branchProtectionRule": {  # noqa: E731
            "allowsForcePushes": f_, "allowsDeletions": d_, "isAdminEnforced": a_}}}}}
        branch = f"repos/{REPO}/branches/main"
        non_admins = {"protection": {"required_status_checks": {"enforcement_level": "non_admins"}}}
        res = run(fx["M"], {prot: Unreadable("HTTP 403"), "graphql": Unreadable("refused"), branch: non_admins})
        check("TT-PC-403", res["reason"] == "precondition-unread"
              and (res["facts"] or {}).get("admins") == "unread"
              and (res["facts"] or {}).get("enforcement-level") == "non_admins",
              f"got {res['reason']}; the inferred proxy never fills a fact")
        res = run(fx["M"], {prot: Unreadable("HTTP 403"), "graphql": gq_rule(False, False, True)})
        check("TT-PC-GRAPHQL", res["verdict"] == "skip", f"got {res['verdict']} {res['reason']}")
        expect("TT-PC-GRAPHQL-NULL", run(fx["M"], {prot: Unreadable("HTTP 404"), "graphql": {
            "data": {"repository": {"ref": {"branchProtectionRule": None}}}}}), "run", "precondition-unread")
        # Administrators bound by the inferred proxy alone, force pushes unread: never a skip.
        res = run(fx["M"], {prot: Unreadable("HTTP 403"), "graphql": Unreadable("refused")})
        check("TT-PC-ADMINS-YES-FORCE-UNREAD", res["verdict"] == "run" and res["reason"] == "precondition-unread"
              and (res["facts"] or {}).get("enforcement-level") == "everyone"
              and (res["facts"] or {}).get("force") == "unread", f"got {res['verdict']} {res['reason']}")
        expect("TT-PC-RULES-UNREAD", run(fx["M"], {prot: p(False, False, False), rules: Unreadable("x")}),
               "run", "precondition-unread")
        rs = lambda i, bypass, enf="active": {"id": i, "enforcement": enf, "bypass_actors": bypass}  # noqa: E731
        both = [{"type": "non_fast_forward", "ruleset_id": 7}, {"type": "deletion", "ruleset_id": 7}]
        res = run(fx["M"], {prot: p(False, False, False), rules: both, f"repos/{REPO}/rulesets/7": rs(7, [])})
        check("TT-PC-RULESET", res["verdict"] == "skip", f"got {res['verdict']} {res['reason']}")
        # The mix: classic force/deletion blocked but admins unbound, plus a no-bypass ruleset that
        # blocks deletion only. Assembled per fact this would read all-yes; per path it runs.
        expect("TT-PC-MIX", run(fx["M"], {prot: p(False, False, False),
                                          rules: [{"type": "deletion", "ruleset_id": 7}],
                                          f"repos/{REPO}/rulesets/7": rs(7, [])}),
               "run", "main-rewritable")
        expect("TT-PC-BYPASS", run(fx["M"], {prot: p(False, False, False), rules: both,
                                             f"repos/{REPO}/rulesets/7": rs(7, [{"actor_type": "RepositoryRole"}])}),
               "run", "main-rewritable")
        expect("TT-PC-BYPASS-UNREAD", run(fx["M"], {prot: p(False, False, False), rules: both,
                                                    f"repos/{REPO}/rulesets/7": {"id": 7, "enforcement": "active"}}),
               "run", "precondition-unread")
        expect("TT-PC-EVALUATE-MODE", run(fx["M"], {prot: p(False, False, False), rules: both,
                                                    f"repos/{REPO}/rulesets/7": rs(7, [], "evaluate")}),
               "run", "main-rewritable")
        res = run(fx["M"], {prot: p(False, False, False)})
        f = res["facts"] or {}
        check("TT-PC-FIELDS", res["reason"] == "main-rewritable" and f.get("force") == "yes"
              and f.get("deletion") == "yes" and f.get("admins") == "no" and f.get("ruleset") == "no"
              and "force=yes deletion=yes admins=no ruleset=no" in selection_message(res),
              "every fact is reported whatever reason decides")

        # A crash before the outputs is caught as crash; the engine gate reads engine-untrusted.
        _checkout(fx, fx["M"])
        expect("TT-CRASH", evaluate(_env(fx, fx["M"]), JOB, lambda p_, q=None: 1 / 0, fx["dir"],
                                    git_env=fx["env"]), "run", "crash")
        expect("TT-ENGINE", evaluate(_env(fx, fx["M"]), JOB, _stub(_world(fx, fx["M"])), fx["dir"],
                                     self_test=lambda: False, git_env=fx["env"]), "run", "engine-untrusted")

        # Outputs first, report last; a late failure fails the step and leaves no skip report.
        import io
        skip = run(fx["M"])
        outp, summ = tmp / "out.txt", tmp / "summary.md"
        buf = io.StringIO()
        rc = emit(skip, JOB, True, str(outp), str(summ), out=buf)
        lines = buf.getvalue().splitlines()
        check("TT-REPORT", rc == 0 and outp.read_text().startswith("verdict=skip\n")
              and lines[0].startswith(f"identical-tree skip: tree {fx['T_H']} passed in https://")
              and lines[1] == f"AGGREGATE: SKIPPED  tree={fx['T_H']}  relied-on={skip['relied']}"
              and not re.match(r"^AGGREGATE: PASS=\d+  FAIL=\d+$", lines[1])
              and lines[-1].startswith("::notice title=identical-tree selection::verdict=skip reason=tree-passed")
              and summ.read_text().strip() == lines[0], "line, AGGREGATE, summary, annotation last")
        outp2 = tmp / "out2.txt"
        buf = io.StringIO()
        rc = emit(skip, JOB, False, str(outp2), "", out=buf, inject_late_crash=True)
        kv = {}
        for ln in outp2.read_text().splitlines():
            k, _, v = ln.partition("=")
            kv[k] = v
        check("TT-LATECRASH", rc == 1 and kv.get("verdict") == "run"
              and "verdict=skip" not in buf.getvalue() and "identical-tree skip:" not in buf.getvalue(),
              "a failure after the outputs fails the step, ends verdict=run and prints no skip report")
        buf = io.StringIO()
        emit(run(fx["D"]), JOB, True, str(tmp / "out3.txt"), "", out=buf)
        lines = buf.getvalue().splitlines()
        check("TT-REPORT-RUN", lines[0] == "identical-tree check: run (tree-differs)"
              and not any(l.startswith("AGGREGATE") for l in lines)
              and lines[-1].startswith("::notice title=identical-tree selection::verdict=run reason=tree-differs"),
              "a run reports on its branch too, and prints no AGGREGATE line")

        if include_wiring:
            planted = {"x.yml": 'jobs:\n  a:\n    name: Job A\n    steps:\n'
                                '      - run: python3 core/deploy/tools/check-tested-tree.py decide --job "Job B"\n'}
            check("TT-WIRING-CTL", len(wiring_findings(planted)) == 1, "a planted mismatch is caught")
            live = {p.name: p.read_text(encoding="utf-8") for p in sorted(WORKFLOWS_DIR.glob("*.y*ml"))}
            decides = sum(t.count("check-tested-tree.py decide") for t in live.values())
            found = wiring_findings(live)
            check("TT-WIRING", decides > 0 and not found,
                  f"{decides} decide line(s) on the live tree; findings: {found or 'none'}")
    except Exception as exc:  # noqa: BLE001
        check("TT-HARNESS", False, f"{exc.__class__.__name__}: {exc}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if verbose:
        for label, ok, detail in results:
            print(f"{'PASS' if ok else 'FAIL'}: {label}" + (f" — {detail}" if not ok and detail else ""))
    passed = sum(ok for _, ok, _ in results)
    if verbose:
        print(f"self-test {'OK' if passed == len(results) else 'FAILED'} — {passed}/{len(results)} arms passed")
    return bool(results) and passed == len(results)


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["--self-test"]:
        return 0 if run_arms(verbose=True, include_wiring=True) else 1
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("decide")
    d.add_argument("--job", required=True)
    d.add_argument("--aggregate-line", action="store_true")
    d.add_argument("--replay")
    d.add_argument("--before")
    d.add_argument("--workflow", default="install-tests.yml")
    d.add_argument("--repo")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    if args.replay:
        if not args.before:
            print("--replay needs --before", file=sys.stderr)
            return 2
        repo = args.repo or os.environ.get("GITHUB_REPOSITORY", "")
        env = {"GITHUB_REPOSITORY": repo,
               "GITHUB_WORKFLOW_REF": f"{repo}/.github/workflows/{args.workflow}@refs/heads/main"}
        res = evaluate(env, args.job, gh_fetch, Path.cwd(), replay=(args.replay, args.before))
        print(selection_message(res))
        return 0
    res = evaluate(dict(os.environ), args.job, gh_fetch, Path.cwd(),
                   self_test=lambda: run_arms(verbose=False, include_wiring=False))
    out_path = os.environ.get("GITHUB_OUTPUT") or os.devnull
    return emit(res, args.job, args.aggregate_line, out_path, os.environ.get("GITHUB_STEP_SUMMARY", ""))


if __name__ == "__main__":
    sys.exit(main())
