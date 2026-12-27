#!/usr/bin/env python3
"""build-handoff-index.py — the session handoff index, and which handoff a session reads.

With two or more organizations each organization keeps its own handoff at
<home>/_config/HANDOFF.md, and <projects-root>/_config/SESSION_STATE.md becomes a generated
index of them. With zero or one, SESSION_STATE.md stays the handoff and there is no index; an
index left there from an earlier split is refused, never taken for a handoff.
The contract is core/specs/operational-artifact-inventory.md § 11; the home and the layout
inside it are stated in core/disciplines/memory-architecture.md.

STATE. Read from the records and the file at every run, never from the caller:
  inert    zero or one organization (counted by supersession chain), and SESSION_STATE.md is
           not the index.
  shared   two or more, SESSION_STATE.md is not an index, and an active organization has
           no home (or none is active). SESSION_STATE.md stays the one shared handoff.
  unsplit  two or more, every active organization has a home, and SESSION_STATE.md is
           still a handoff. The one-time split (--split-to) has not been run.
  split    two or more, and SESSION_STATE.md is the index; or every active organization has a
           home and the file does not exist yet.
Zero or one organization with SESSION_STATE.md still the index is no state to work in: an
Organization record is missing or cannot be read, or the workspace went back to one
organization. Every mode then exits 2, writes nothing, and says what to do in each case.

MODES.
  (none)        print the index text. Nothing at `inert`.
  --check       0 the file equals the generated text, 1 stale, 5 at `unsplit`. At `inert`
                and `shared` there is no index to compare: 0. Prints no organization id,
                except an active organization that has no home.
  --apply       write the index atomically. A no-op at `inert`; refused at `shared` and
                `unsplit`, where it would overwrite a handoff.
  --split-to ID [--apply]
                move the handoff in SESSION_STATE.md to organization ID's own handoff,
                then write the index. Preview by default: it lists each project the file
                mentions with the organization that owns it. The projects of a closed or an
                archived organization are counted, not named, with the lines of the file that
                name them. Refused while one of the projects is not ID's, while an active
                organization has no home, and over an existing handoff. --apply archives the
                file first, beside it, as
                .SESSION_STATE.md.pre-split-<run-id>.
  --served [--org ID] [--project PATH]
                print the one handoff file this session reads, relative to
                --workspace-root. The organization comes from resolve-run-organization.py,
                asked at every run; nothing stores it, and the index is not consulted, so a
                stale index misroutes no session. At `inert` and `shared` the file is
                SESSION_STATE.md; at `shared` the organizations without a home are named on
                stderr. With no path on stdout, the session reads no handoff.
  --self-test   function arms on temp trees.

EXIT. 0 ok · 1 stale (--check only) · 2 usage, configuration or a refusal · 3 a path that
does not resolve · 4 the served organization has no home · 5 the split has not been run ·
and, from --served with no path, the per-run resolver's own 10-15 and 30-33. A child exit
outside that set, 1 included, is reported as 2.

It defines no organization rule of its own: the records and their chains come from
compose-portfolio.py, the home and the ownership of a path from
resolve-path-organization.py, both loaded by path, and the served organization from
resolve-run-organization.py's command line. Stdlib-only, Python 3.9 floor.

CLI:
  build-handoff-index.py [--check | --apply | --split-to ID [--apply] |
                          --served [--org ID] [--project PATH]]
                         --root <projects-root> --workspace-root <ws>
  build-handoff-index.py --self-test
"""
from __future__ import annotations

import argparse
import datetime
import html
import importlib.util
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import unicodedata
import urllib.parse
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
COMPOSER_FILE, RESOLVER_FILE = "compose-portfolio.py", "resolve-path-organization.py"
RUN_RESOLVER_FILE = "resolve-run-organization.py"
REQUIRED_API = {
    COMPOSER_FILE: ("CONFIG_DIRNAME", "PortfolioScopeError", "discover_organization_records",
                    "is_corpus_path", "organization_heads", "read_frontmatter"),
    RESOLVER_FILE: ("ResolverConfigError", "ResolverPathError", "_leak_risk_paths",
                    "organization_home", "resolve_path"),
}
STATE_NAME, HANDOFF_NAME = "SESSION_STATE.md", "HANDOFF.md"
# The start of the header line is what tells an index from a handoff, so it never changes.
HEADER_MARK = "<!-- GENERATED handoff index"
HEADER = (HEADER_MARK + ": written only by build-handoff-index.py --apply. "
          "Do not edit it by hand. -->")
NO_HOME = "no handoff home"
HOME_STEP = ("give each an owned_paths entry under the projects folder "
             "(docs/organizations.md, Take on a client)")
EXIT_OK, EXIT_STALE, EXIT_REFUSED, EXIT_PATH, EXIT_NO_HOME, EXIT_UNSPLIT = 0, 1, 2, 3, 4, 5
RUN_CODES = (0, 2, 3, 10, 11, 12, 13, 14, 15, 30, 31, 32, 33)


class Refusal(Exception):
    """Exit 2 (or 3): the message, and the organization it concerns. main() names that
    organization, except in the two modes whose output a session or a log keeps."""

    def __init__(self, message, code=EXIT_REFUSED, organization=None):
        super().__init__(message)
        self.code = code
        self.organization = organization


_LOADED = {}


def missing_api(module, filename) -> list:
    return [n for n in REQUIRED_API[filename] if not hasattr(module, n)]


def load(filename):
    """A sibling tool as a module, loaded once by path; refused when a binding is gone."""
    if filename not in _LOADED:
        name = "_build_handoff_index_" + filename[:-3].replace("-", "_")
        spec = importlib.util.spec_from_file_location(name, TOOLS_DIR / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except Exception as exc:
            sys.modules.pop(name, None)
            raise Refusal(f"cannot load {filename}: {type(exc).__name__}")
        gone = missing_api(module, filename)
        if gone:
            raise Refusal(f"{filename} lacks the binding name(s): {', '.join(gone)}")
        _LOADED[filename] = module
    return _LOADED[filename]


# --------------------------------------------------------------------------- #
# Writes.
# --------------------------------------------------------------------------- #

def write_new(path: Path, body: bytes, mode: int) -> None:
    """Create `path` with `mode`'s permissions; never over an existing file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "xb") as fh:
        os.chmod(path, mode & 0o777)
        fh.write(body)


def write_atomic(path: Path, text: str) -> None:
    """Replace `path` whole, keeping its permissions; a reader sees the old or the new file."""
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(text.encode("utf-8"))
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


# --------------------------------------------------------------------------- #
# A project's name, as a handoff writes it.
# --------------------------------------------------------------------------- #

TAG = re.compile(r"<!--.*?-->|<[^<>]*>", re.S)


def untagged(text: str) -> str:
    """HTML tags and comments, each as a space."""
    return TAG.sub(" ", text)


def decoded(text: str) -> str:
    """HTML entities and percent-codes, decoded."""
    return urllib.parse.unquote(html.unescape(text))


def spaced(text: str) -> str:
    """Superscripts, fractions and circled numbers, each as a space: Python counts Unicode's
    "other number" class as part of a word, and a footnote mark on a name is not part of it."""
    return "".join(" " if unicodedata.category(c) == "No" else c for c in text)


def composed(text: str) -> str:
    """Accents composed: a Mac stores a folder name with them decomposed."""
    return unicodedata.normalize("NFC", text)


def readings(text: str, *steps) -> set:
    """`text` as written, and what each step makes of it and of every reading before it. A step
    adds readings and takes none away, so what the text as written matches stays matched."""
    found = {text}
    for step in steps:
        found |= {step(t) for t in found}
    return found


def name_pattern(names):
    """What finds one of `names` in a reading of a text, in any case. Each name is taken as
    written and decoded, and matches in two ways: as it stands; and, with two or more words, as
    its words with any run of characters between them that are neither letter nor digit: a line
    break with its indent, quote mark or bullet, a hyphen, an underscore, emphasis. A letter or
    digit next to one at either end makes it another word. It finds too much rather than too
    little: a mention it misses would move one organization's text into another's handoff."""
    before, after, ways = r"(?<![^\W_])", r"(?![^\W_])", set()
    for written in names:
        for name in readings(written, decoded, str.strip, composed, str.lower, str.casefold):
            words = re.findall(r"[^\W_]+", name)
            if not words and name != written:
                continue            # a code for a mark or a space: it would match anywhere
            ways.add((before if name[0].isalnum() else "") + re.escape(name)
                     + (after if name[-1].isalnum() else ""))
            if len(words) > 1:
                ways.add(before + r"[\W_]+".join(words) + after)
    return re.compile("|".join(sorted(ways)), re.I)


def handoff_readings(text: str) -> set:
    """The readings of a handoff's text that a project's name is looked for in."""
    return readings(text, untagged, decoded, untagged, spaced, composed, str.lower, str.casefold)


def nearest(no: int, yes: int, holds) -> int:
    """By halving, a number between `no` and `yes` that holds, beside one that does not."""
    while abs(yes - no) > 1:
        middle = (no + yes) // 2
        if holds(middle):
            yes = middle
        else:
            no = middle
    return yes


def lines_naming(text: str, patterns: list) -> list:
    """The numbers of the lines to take out of `text` so that none of `patterns` finds a name in
    what is left: each line that names one by itself, then each run of lines that does so only
    together, such as a name broken over two lines. Each is blanked and the rest is searched
    again, so what stays holds none; a line too many can be listed, never one too few."""
    lines, found = re.split(r"\r\n?|\n", text), set()

    def named(first, end) -> bool:
        part = handoff_readings("\n".join(lines[first:end]))
        return any(pattern.search(reading) for pattern in patterns for reading in part)

    def take(first, end) -> None:
        found.update(range(first + 1, end + 1))
        lines[first:end] = [""] * (end - first)

    for n in range(len(lines)):
        if named(n, n + 1):
            take(n, n + 1)
    for _run in range(len(lines)):               # each run takes a line at least
        if not named(0, len(lines)):
            break
        end = nearest(0, len(lines), lambda n: named(0, n))
        take(nearest(end, 0, lambda n: named(n, end)), end)
    return sorted(found)


def spans(numbers: list) -> str:
    """Sorted numbers as text, each run of them by its ends: "3, 7 to 9"."""
    runs = []
    for n in numbers:
        if runs and n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    return ", ".join(str(a) if a == b else f"{a} to {b}" for a, b in runs)


# --------------------------------------------------------------------------- #
# The workspace: records, homes, state.
# --------------------------------------------------------------------------- #

class Workspace:
    def __init__(self, root, workspace_root):
        cp = load(COMPOSER_FILE)
        self.root, self.ws = Path(root).resolve(), Path(workspace_root).resolve()
        if not self.root.is_dir() or not self.ws.is_dir():
            raise Refusal("--root and --workspace-root must be existing folders", EXIT_PATH)
        if not any(os.path.samefile(p, self.ws) for p in (self.root, *self.root.parents)):
            raise Refusal("--root must be inside --workspace-root")
        self.state_file = self.root / cp.CONFIG_DIRNAME / STATE_NAME
        self._handoffs, self._leak_risk = {}, None
        notices = []
        try:
            self.orgs = cp.discover_organization_records(self.root, notices=notices)
            self.heads = cp.organization_heads(self.orgs)
        except cp.PortfolioScopeError as exc:
            raise Refusal(f"malformed Organization records: {exc}")
        if notices:
            note("the only Organization record is defective and is not counted")
        self.current = sorted(set(self.heads.values()))
        self.active = [o for o in self.current if self.orgs[o][1] == "active"]

    def _ask(self, binding, subject, oid):
        """One path-resolver binding called on `subject`; its refusal is reported by class
        token. The leak-risk paths, the resolver's own answer, are read once per run."""
        rp = load(RESOLVER_FILE)
        try:
            if self._leak_risk is None:
                self._leak_risk = rp._leak_risk_paths(self.ws)
            return getattr(rp, binding)(subject, root=self.root, workspace_root=self.ws,
                                        leak_risk=self._leak_risk)
        except (rp.ResolverConfigError, rp.ResolverPathError) as exc:
            raise Refusal("the path resolver refused: " + " ".join(str(a) for a in exc.args),
                          organization=oid)

    def handoff(self, oid):
        """Organization `oid`'s handoff file, or None when it has no home. The file need not
        exist. It must resolve to `oid` itself, as its home does."""
        if oid not in self._handoffs:
            cp = load(COMPOSER_FILE)
            home = self._ask("organization_home", oid, oid)
            path = None
            if home is not None:
                path = home / cp.CONFIG_DIRNAME / HANDOFF_NAME
                res = self._ask("resolve_path", path, oid)
                if (res.cls, res.rung, res.organization_id) != ("resolved", "owned-paths", oid):
                    raise Refusal("a handoff file does not resolve to its own organization",
                                  organization=oid)
            self._handoffs[oid] = path
        return self._handoffs[oid]

    def homeless(self) -> list:
        """The active organizations with no home."""
        return [o for o in self.active if self.handoff(o) is None]

    def shape(self) -> str:
        """What SESSION_STATE.md is: `absent`, the `index` or a `handoff`."""
        if not self.state_file.exists():
            return "absent"
        text = self.state_file.read_text(encoding="utf-8", errors="replace")
        return "index" if text.startswith(HEADER_MARK) else "handoff"

    def state(self) -> str:
        """The one place that decides the state, for every mode. Refuses when the file is the
        index and fewer than two organizations are counted: then no file is the handoff."""
        if len(self.current) <= 1:
            try:
                left = self.shape() == "index"
            except OSError:         # a file that cannot be read is not known to be the index
                left = False
            if left:
                raise Refusal(INDEX_LEFT)
            return "inert"
        shape = self.shape()
        if shape == "index":
            return "split"
        if not self.active or self.homeless():
            return "shared"
        return "split" if shape == "absent" else "unsplit"

    def rel(self, path: Path) -> str:
        """`path` relative to the workspace. Both are resolved and `path` is inside it, so
        the workspace's own parts are dropped by count, whatever case they were typed in."""
        return Path(*path.parts[len(self.ws.parts):]).as_posix()

    def index_text(self) -> str:
        lines = [HEADER, "# Session handoff index", "",
                 "Each organization keeps its own handoff. This file lists them; it holds no "
                 "handoff, and no",
                 "field says which organization a session serves. "
                 "`build-handoff-index.py --served` names the one", "file to read.", "",
                 "| Organization | Lifecycle | Handoff file |", "|---|---|---|"]
        for oid in self.current:
            path = self.handoff(oid)
            cell = NO_HOME if path is None else self.rel(path).replace("|", "\\|")
            lines.append(f"| {oid} | {self.orgs[oid][1]} | {cell} |")
        return "\n".join(lines) + "\n"

    # ---- modes ---------------------------------------------------------------- #

    def say_homeless(self) -> None:
        names = self.homeless()
        if names:
            note(f"no handoff home: {', '.join(names)}; {HOME_STEP}")

    def refuse_shared(self) -> None:
        names = ", ".join(self.homeless()) or "no organization is active"
        raise Refusal(f"{STATE_NAME} stays the shared handoff until every active organization "
                      f"has a home. Without one: {names}; {HOME_STEP}")

    def show(self) -> int:
        if self.state() == "inert":
            note(f"fewer than two organizations: no index; {STATE_NAME} is the handoff")
        else:
            sys.stdout.write(self.index_text())
        return EXIT_OK

    def check(self) -> int:
        state = self.state()
        if state == "inert":
            note(f"fewer than two organizations: no index; {STATE_NAME} is the handoff")
            return EXIT_OK
        self.say_homeless()
        if state == "shared":
            note(f"no index yet: {STATE_NAME} is the shared handoff")
            return EXIT_OK
        if state == "unsplit":
            note(SPLIT_PENDING)
            return EXIT_UNSPLIT
        text, current = self.index_text(), False
        if self.state_file.exists():
            current = self.state_file.read_bytes() == text.encode("utf-8")
        note(f"the index is {'current' if current else 'stale: run --apply'} "
             f"({len(self.current)} organization(s))")
        return EXIT_OK if current else EXIT_STALE

    def apply(self) -> int:
        state = self.state()
        if state == "inert":
            note(f"fewer than two organizations: nothing written; {STATE_NAME} is the handoff")
            return EXIT_OK
        if state == "shared":
            self.refuse_shared()
        if state == "unsplit":
            raise Refusal(SPLIT_PENDING)
        write_atomic(self.state_file, self.index_text())
        note(f"wrote the index ({len(self.current)} organization(s))")
        return EXIT_OK

    def project_pattern(self, record: Path):
        """What finds the project of `record`, its PROJECT.md, by any of its names."""
        keys, _status = load(COMPOSER_FILE).read_frontmatter(record)
        return name_pattern({record.parent.name, *((keys.get(k) or "").strip()
                                                   for k in ("id", "project_id", "project_name"))} - {""})

    def mentioned_projects(self, text: str) -> list:
        """[(project folder, owner)] for every project `text` names by folder name, id,
        project_id or project_name, however it writes the name (name_pattern), in any of the
        text's readings. `owner` is the organization the path resolver gives, or its class when
        it gives none."""
        cp, out = load(COMPOSER_FILE), []
        texts = handoff_readings(text)
        for record in sorted(self.root.rglob("PROJECT.md")):
            if record.parent == self.root or not cp.is_corpus_path(record, self.root):
                continue
            pattern = self.project_pattern(record)
            if any(pattern.search(t) for t in texts):
                res = self._ask("resolve_path", record, None)
                out.append((self.rel(record.parent), res.organization_id or res.cls))
        return out

    def split_to(self, target_id: str, write: bool) -> int:
        state = self.state()
        if state == "inert":
            raise Refusal("fewer than two organizations: there is nothing to split")
        if state == "shared":
            self.refuse_shared()
        if state == "split":
            raise Refusal(f"{STATE_NAME} holds no handoff to split")
        oid = self.heads.get(target_id)
        if oid not in self.active:
            raise Refusal("--split-to names no active organization")
        target = self.handoff(oid)
        if target.exists():
            raise Refusal(f"{self.rel(target)} already exists")
        body, mode = self.state_file.read_bytes(), self.state_file.stat().st_mode
        shared = body.decode("utf-8", "replace")
        mentioned = self.mentioned_projects(shared)
        blocked = [m for m in mentioned if m[1] != oid]
        ended = {o: self.orgs[o][1] for o in self.current if o not in self.active}
        cp = load(COMPOSER_FILE)
        whose = cp.naming_rule(self.root, self.orgs, self.heads, workspace_root=self.ws)
        run_id = (datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                  + f"-{secrets.token_hex(3)}")
        archive = self.state_file.with_name(f".{STATE_NAME}.pre-split-{run_id}")
        print(f"split {self.rel(self.state_file)}")
        print(f"  the whole file goes to  {self.rel(target)}  ({oid})")
        print(f"  a copy is archived as   {self.rel(archive)}")
        print("  projects it mentions, and the organization that owns each:")
        counted = {}
        for folder, owner in mentioned:
            record = self.ws / folder / "PROJECT.md"
            owner = cp.ended_owner(*whose(record), self.orgs) or owner
            if owner in ended:
                counted.setdefault(owner, []).append(self.project_pattern(record))
                continue
            print(f"    {folder}  {owner}{'' if owner == oid else '   <- blocks the split'}")
        for owner, patterns in sorted(counted.items()):
            print(f"    {len(patterns)} project(s) of {owner} [{ended[owner]}], not named: {STATE_NAME}, "
                  f"line(s) {spans(lines_naming(shared, patterns))}   <- blocks the split")
        if not mentioned:
            print("    none")
        if not write:
            print("  names are found by their spelling only: a project the file does not name is "
                  "not listed, so read the file yourself too before --apply")
        if blocked:
            raise Refusal(f"{len(blocked)} mentioned project(s) are not {oid}'s. Move each "
                          "one's part into its own organization's handoff, or take it out, "
                          "then run this again. Nothing was changed")
        if not write:
            print("preview only: --apply writes it")
            return EXIT_OK
        text = self.index_text()
        write_new(archive, body, mode)
        write_new(target, body, mode)
        try:
            write_atomic(self.state_file, text)
        except BaseException:
            target.unlink()
            raise
        print("done: check the new handoff, then remove the archive yourself")
        return EXIT_OK

    def served(self, organization, project) -> tuple:
        """(exit code, the handoff file or None)."""
        code, answer = self.ask_run_resolver(organization, project)
        state = self.state()
        if answer.get("rung") == "inert":
            return 0, self.state_file
        unread = answer.get("rung") == "named" and answer.get("class") == "unreadable"
        if code != EXIT_PATH and not unread:
            if state == "shared":
                # The shared handoff does not depend on which organization is served.
                self.say_homeless()
                return 0, self.state_file
            if state == "unsplit":
                note(SPLIT_PENDING)
                return EXIT_UNSPLIT, None
        org = answer["organization_id"] if code == 0 else None
        if org is not None:
            path = self.handoff(org)
            if path is None:
                note(f"the served organization has {NO_HOME}; {HOME_STEP}")
                return EXIT_NO_HOME, None
            return 0, path
        note("no handoff is named: the per-run resolver answered "
             + (f"class {answer['class']}" if answer else f"exit {code}")
             + ("; ask which organization, then run again with --org" if code == 30 else ""))
        return code, None      # the per-run resolver's own answer

    def ask_run_resolver(self, organization, project) -> tuple:
        """(exit code, answer) from resolve-run-organization.py's command line; the answer is
        {} for its exits 2 and 3, whose message is passed on."""
        cmd = [sys.executable, str(TOOLS_DIR / RUN_RESOLVER_FILE), "--root", str(self.root),
               "--json"]
        for flag, value in (("--org", organization), ("--project", project)):
            if value is not None:
                cmd += [flag, value]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.SubprocessError) as exc:
            raise Refusal(f"{RUN_RESOLVER_FILE} did not run: {type(exc).__name__}")
        code = proc.returncode
        if code in (EXIT_REFUSED, EXIT_PATH):
            sys.stderr.write(proc.stderr)
            return code, {}
        try:
            answer = json.loads(proc.stdout) if code in RUN_CODES else None
        except ValueError:
            answer = None
        if not isinstance(answer, dict) or not {"class", "rung", "organization_id"} <= set(answer):
            raise Refusal(f"{RUN_RESOLVER_FILE} gave no readable answer (exit {code})")
        return code, answer


SPLIT_PENDING = (f"{STATE_NAME} is still a handoff and every active organization has a home: "
                 "the split has not been run. The operator runs --split-to <organization_id> "
                 "(preview), then the same with --apply")
INDEX_LEFT = (f"{STATE_NAME} is still the index of several organizations' handoffs, but fewer "
              "than two organizations are counted, so it is no handoff and none can be named. "
              "Nothing was written. Either an Organization record under _config/ is missing or "
              "cannot be read: put it right, then run this again. Or the workspace went back to "
              "one organization, by a rollback or because one record supersedes the other. If that "
              f"organization has a handoff, move it over {STATE_NAME}, whose table says where it "
              "is, so that it takes the index's place. If it has none yet, move "
              f"{STATE_NAME} itself out of the projects folder. The steps are in "
              'docs/organizations.md, "Going back to one organization after the split"')


def note(message: str) -> None:
    print(f"build-handoff-index: {message}", file=sys.stderr)


# --------------------------------------------------------------------------- #
# Self-test: function arms on temp trees, synthetic organizations only.
# --------------------------------------------------------------------------- #

def _tree(base: Path, owned: dict) -> Path:
    config = base / "projects" / "_config"
    config.mkdir(parents=True)
    for oid, entry in owned.items():
        (config / f"{oid}.md").write_text(
            f"---\nentity_type: Organization\norganization_id: {oid}\nlifecycle_state: active\n"
            + (f'owned_paths:\n  - "{entry}"\n' if entry else "") + "---\n", encoding="utf-8")
    return base


def run_self_test() -> int:
    a, b = "projects/org-a", "projects/org-b"

    def state(base, owned, text=None):
        _tree(base, owned)
        if text is not None:
            (base / "projects/_config" / STATE_NAME).write_text(text, encoding="utf-8")
        return Workspace(base / "projects", base).state()

    def index(base):
        w = Workspace(_tree(base, {"org-b": None, "org-a": a}) / "projects", base)
        return w.index_text().splitlines()[-2:] == [
            f"| org-a | active | {a}/_config/{HANDOFF_NAME} |", f"| org-b | active | {NO_HOME} |"]

    def split(base):
        _tree(base, {"org-a": a, "org-b": b})
        w = Workspace(base / "projects", base)
        w.state_file.write_text("# handoff\n", encoding="utf-8")
        with open(os.devnull, "w") as sink:
            out, sys.stdout = sys.stdout, sink
            try:
                w.split_to("org-a", True)
            finally:
                sys.stdout = out
        return (w.handoff("org-a").read_text(encoding="utf-8") == "# handoff\n"
                and w.state() == "split" and w.check() == EXIT_OK)

    arms = (
        ("inert", lambda t: state(t, {"org-a": a}, "# handoff\n") == "inert"),
        ("shared", lambda t: state(t, {"org-a": a, "org-b": None}, "# handoff\n") == "shared"),
        ("unsplit", lambda t: state(t, {"org-a": a, "org-b": b}, "# handoff\n") == "unsplit"),
        ("no-file-yet", lambda t: state(t, {"org-a": a, "org-b": b}) == "split"),
        ("index", index), ("split", split),
        ("api-guard", lambda t: all(missing_api(object(), f) == list(REQUIRED_API[f])
                                    for f in REQUIRED_API)))
    failed = []
    for name, fn in arms:
        with tempfile.TemporaryDirectory(prefix="build-handoff-index-") as tmp:
            try:
                ok = bool(fn(Path(tmp).resolve()))
            except Exception as exc:       # a crash is that arm's failure
                ok, name = False, f"{name} ({type(exc).__name__})"
        if not ok:
            failed.append(name)
    if failed:
        print("build-handoff-index self-test FAILED: " + " / ".join(failed))
        return 1
    print("build-handoff-index self-test OK: " + " / ".join(n for n, _f in arms))
    return 0


# --------------------------------------------------------------------------- #
# CLI.
# --------------------------------------------------------------------------- #

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="build-handoff-index.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", metavar="PATH", help="the projects folder (no default)")
    ap.add_argument("--workspace-root", metavar="PATH", help="the workspace folder (no default)")
    ap.add_argument("--check", action="store_true", help="is the index current?")
    ap.add_argument("--apply", action="store_true", help="write the index, or the split")
    ap.add_argument("--split-to", metavar="ID", help="move the handoff to this organization")
    ap.add_argument("--served", action="store_true", help="print the handoff this session reads")
    ap.add_argument("--org", metavar="ID", help="with --served: the organization named")
    ap.add_argument("--project", metavar="PATH", help="with --served: the project named")
    ap.add_argument("--self-test", action="store_true", help="run the function arms and exit")
    args = ap.parse_args(argv)
    if args.self_test:
        return run_self_test()
    split = args.split_to is not None
    if args.root is None or args.workspace_root is None:
        ap.error("--root and --workspace-root are required")
    if args.check + args.served + (split or args.apply) > 1:
        ap.error("--check, --served and --apply/--split-to are separate modes")
    if not args.served and (args.org is not None or args.project is not None):
        ap.error("--org and --project go with --served")
    try:
        w = Workspace(args.root, args.workspace_root)
        if args.served:
            code, path = w.served(args.org, args.project)
            if path is not None:
                print(w.rel(path))
            return code
        if args.check:
            return w.check()
        if split:
            return w.split_to(args.split_to, args.apply)
        return w.apply() if args.apply else w.show()
    except Refusal as exc:
        named = f" (organization {exc.organization})" if exc.organization else ""
        note(f"{exc}{'' if args.check or args.served else named}")
        return exc.code
    except Exception as exc:       # never exit 1 on a fault: 1 means "stale"
        note(f"failed: {type(exc).__name__}")
        return EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main())
