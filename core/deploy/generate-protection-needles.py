#!/usr/bin/env python3
"""The one writer of the localized-context needle list, from each Organization record's
`protection` (entity-field-schemas.md § 3.20). Whole-line `#` tag headers only.
Modes: preview (default) · --apply (backup only on information loss) · --check (Check 84).
No mode prints an organization id, a record path or a protection value; an input failure
prints only INPUT-FAILURE class=<discovery|value|enum|resolver|instance|list>.
Exit 0 clean · 1 findings · 2 refused · 3 input failure; nothing written on 2 or 3.
Never drops an entry: an unowned one moves to `neutral`.

The list it writes (docs/organizations.md § Protection):

    # protection-list: generated v1
    # Generated from Organization records by core/deploy/generate-protection-needles.py.
    # Do not add entries by hand: a hand-added line is kept, moved to the neutral block.
    # protection: organization=<head-id> confidence=high
    <value>
    # protection: organization=<head-id> confidence=fuzzy
    <value>
    # protection: organization=neutral confidence=high
    <carried value no record owns>

Every reader of the list drops a line matching ^[[:space:]]*(#|$) and keeps the rest of a
line, a trailing `# ...` included, as one needle. So a tag is a whole line of its own, and
a needle line never carries one. Blocks sort by head id, high before fuzzy; empty blocks
drop; values are de-duplicated and sorted. A value at both confidences is written once,
under high. A value two heads share is written in both blocks. `neutral` is always written,
last, and tagged confidence=high as a fail-safe default: a reader that tiers on confidence
without recognising `neutral` still treats a carried entry as blocking. The tag asserts no
rating; `neutral` means "no organization" (entity-field-schemas.md § 3.0d).

Removing an entry takes two steps: edit the record (the entry moves to the neutral block),
then delete the neutral line by hand. Hand comments are not carried; a backup keeps them.
"""
import argparse
import importlib.util
import os
import re
import subprocess
import sys
import time
from pathlib import Path

MARKER = "# protection-list: generated v1"
GENERATED_COMMENTS = (
    "# Generated from Organization records by core/deploy/generate-protection-needles.py.",
    "# Do not add entries by hand: a hand-added line is kept, moved to the neutral block.",
)
HEADER_RE = re.compile(r"^# protection: organization=([a-z0-9][a-z0-9-]*) confidence=(high|fuzzy)$")
COMMENT_OR_BLANK = re.compile(r"^[ \t\n\v\f\r]*(#|$)")   # the readers' ^[[:space:]]*(#|$)
BLANK = re.compile(r"^[ \t\n\v\f\r]*$")
NEUTRAL = "neutral"                                       # reserved by V-ORG-02
HERE = Path(__file__).resolve().parent
LIB = HERE / "lib-instance-path.sh"
FAILURE_CLASSES = ("discovery", "value", "enum", "resolver", "instance", "list")
EXIT_CLEAN, EXIT_FINDINGS, EXIT_REFUSED, EXIT_INPUT = 0, 1, 2, 3
PASTE_WARNING = ("generate-protection-needles: organizations are named by ordinal only, but "
                 "do not paste this output publicly.")


class InputFailure(Exception):
    """Exit 3. Carries only a class token from FAILURE_CLASSES; never a message."""

    def __init__(self, cls):
        super().__init__(cls)
        self.cls = cls if cls in FAILURE_CLASSES else "list"


class Refusal(Exception):
    """Exit 2. Its message names no organization id, record path or value."""


def _load(name, rel):                     # add-organization.py's _load precedent, by path
    spec = importlib.util.spec_from_file_location(name, HERE / rel)
    if spec is None or spec.loader is None:
        raise InputFailure("resolver")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(name, None)
        raise InputFailure("resolver")
    return module


COMPOSE = None    # tools/compose-portfolio.py: one discovery rule, one chain-head definition
ADD_ORG = None    # tools/add-organization.py: the § 3.20 enums and the value rule


def _load_dependencies():
    global COMPOSE, ADD_ORG
    if COMPOSE is None:
        COMPOSE = _load("_pn_compose_portfolio", "tools/compose-portfolio.py")
    if ADD_ORG is None:
        ADD_ORG = _load("_pn_add_organization", "tools/add-organization.py")


# --------------------------------------------------------------------------- #
# Paths: the single resolver, bash-sourced. No new accessor.
# --------------------------------------------------------------------------- #

_RESOLVE_SH = r'''
set -u
. "$1" >/dev/null 2>&1 || exit 9
command -v pmo_localized_needles >/dev/null 2>&1 || exit 9
command -v pmo_operations_path_for >/dev/null 2>&1 || exit 9
ws="$2"
if [ "$3" = "1" ]; then
  PMO_INSTANCE_PATH="$(pmo_instance_path_for "$ws")" || exit 9
  export PMO_INSTANCE_PATH
fi
printf '%s\n%s\n' "$(pmo_localized_needles)" "$(pmo_operations_path_for "$ws")"
'''


def resolve_paths(workspace_root):
    """-> (list_path, operations_root), from lib-instance-path.sh. With --workspace-root the
    instance folder is anchored to it (PMO_INSTANCE_PATH, as an explicit one still wins);
    without it the workspace is ${CLAUDE_WORKSPACE_ROOT:-$HOME/Claude}, as the readers
    resolve it. An explicit PMO_LOCALIZED_NEEDLES wins in both, as it does for the readers."""
    if not LIB.is_file():
        raise InputFailure("resolver")
    if workspace_root:
        ws, anchored = str(workspace_root), "1"
    else:
        ws = os.environ.get("CLAUDE_WORKSPACE_ROOT") or os.path.join(os.path.expanduser("~"), "Claude")
        anchored = "0"
    try:
        proc = subprocess.run(["/bin/bash", "-c", _RESOLVE_SH, "resolve", str(LIB), ws, anchored],
                              capture_output=True, text=True, errors="surrogateescape", timeout=60)
    except (OSError, subprocess.SubprocessError):
        raise InputFailure("resolver")
    lines = proc.stdout.split("\n")
    if proc.returncode != 0 or len(lines) < 2 or not lines[0] or not lines[1]:
        raise InputFailure("resolver")
    return Path(lines[0]), Path(lines[1])


# --------------------------------------------------------------------------- #
# Records.
# --------------------------------------------------------------------------- #

def read_records(operations_root):
    """-> (organizations, {head: {relationship, lifecycle_state, entries: {(value, conf)}}}).

    COMPOSE.discover_organization_records(root, notices=[...]) gives {id: (rel_path, state,
    supersedes)}; relationship and protection are read from root/rel_path with the
    composer's own readers (COMPOSE.read_frontmatter, and COMPOSE.parse_structured_fields
    over COMPOSE._frontmatter_body(...) for "protection"). Entries union over each chain via
    COMPOSE.organization_heads; validated with the ADD_ORG constants and ADD_ORG._text_problem.
    A notice, a discovery error or a defect raises InputFailure. An absent operations root or
    _config/ returns (0, {}): zero records."""
    root = Path(operations_root)
    if not (root / COMPOSE.CONFIG_DIRNAME).is_dir():
        return 0, {}
    notices = []
    try:
        orgs = COMPOSE.discover_organization_records(root, notices=notices)
        # Tested before the zero-record branch: one defective candidate returns {} and a
        # notice, which is an input failure, never zero records.
        if notices:
            raise InputFailure("discovery")
        if not orgs:
            return 0, {}
        head_of = COMPOSE.organization_heads(orgs)
    except COMPOSE.PortfolioScopeError:
        raise InputFailure("discovery")
    heads = {}
    for oid in sorted(set(head_of.values())):
        rel, state, _target = orgs[oid]
        scalars, status = COMPOSE.read_frontmatter(root / rel)
        if status != "ok":
            raise InputFailure("discovery")
        relationship = (scalars.get("relationship") or "").strip()
        if relationship not in ADD_ORG.RELATIONSHIPS:
            raise InputFailure("enum")
        heads[oid] = {"relationship": relationship, "lifecycle_state": state, "entries": set()}
    for oid in sorted(orgs):
        rel = orgs[oid][0]
        fields = COMPOSE.parse_structured_fields(COMPOSE._frontmatter_body(root / rel), ("protection",))
        protection = fields.get("protection", [])
        if not isinstance(protection, list):
            raise InputFailure("value")
        for entry in protection:
            if not isinstance(entry, dict) or set(entry) != {"kind", "value", "confidence"}:
                raise InputFailure("value")
            if entry["kind"] not in ADD_ORG.PROTECTION_KINDS:
                raise InputFailure("enum")
            if entry["confidence"] not in ADD_ORG.CONFIDENCES:
                raise InputFailure("enum")
            if ADD_ORG._text_problem("value", entry["value"]):
                raise InputFailure("value")
            heads[head_of[oid]]["entries"].add((entry["value"], entry["confidence"]))
    return len(orgs), heads


def missing_heads(heads):
    """Employer or client heads with no entry, any lifecycle state -> [(head, rel, state)]."""
    return [(h, heads[h]["relationship"], heads[h]["lifecycle_state"]) for h in sorted(heads)
            if heads[h]["relationship"] in ADD_ORG.EMPLOYER_OR_CLIENT and not heads[h]["entries"]]


# --------------------------------------------------------------------------- #
# The list.
# --------------------------------------------------------------------------- #

def _is_generated_line(line):
    return line == MARKER or line in GENERATED_COMMENTS or bool(HEADER_RE.match(line))


def parse_list(text):
    """-> (is_generated, {(org, conf, line)}, [entry lines]). An entry line is a line the
    readers keep. Its tag is the header above it; a line above every header, or in a list
    with no marker, is unheadered and reads as neutral. Lines split on `\\n` only."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    is_generated = bool(lines) and lines[0] == MARKER
    tag = (NEUTRAL, "high")
    triples, entries = set(), []
    for line in lines:
        m = HEADER_RE.match(line) if is_generated else None
        if m:
            tag = (m.group(1), m.group(2))
            continue
        if COMMENT_OR_BLANK.match(line):
            continue
        entries.append(line)
        triples.add((tag[0], tag[1], line))
    return is_generated, triples, entries


def build(heads, current_entries):
    """-> (text, {(org, conf, line)}). Record blocks by head id, high before fuzzy, then the
    neutral block: every current entry line no record owns, kept byte for byte."""
    out = [MARKER, *GENERATED_COMMENTS]
    triples = set()
    owned = set()
    for head in sorted(heads):
        entries = heads[head]["entries"]
        high = sorted({v for v, c in entries if c == "high"})
        fuzzy = sorted({v for v, c in entries if c == "fuzzy"} - set(high))
        for conf, values in (("high", high), ("fuzzy", fuzzy)):
            if not values:
                continue
            out.append(f"# protection: organization={head} confidence={conf}")
            out.extend(values)
            triples.update((head, conf, v) for v in values)
            owned.update(values)
    neutral = sorted(set(current_entries) - owned)
    out.append(f"# protection: organization={NEUTRAL} confidence=high")
    out.extend(neutral)
    triples.update((NEUTRAL, "high", v) for v in neutral)
    return "\n".join(out) + "\n", triples


def plan_changes(current_triples, current_entries, new_triples):
    """-> {would_add, would_demote, would_move}: a line not in the list today is an add; a
    line leaving every record block for neutral is a demote; any other change of tag is a
    move. A reorder is not a change."""
    def tags(triples):
        out = {}
        for org, conf, line in triples:
            out.setdefault(line, set()).add((org, conf))
        return out
    cur, new = tags(current_triples), tags(new_triples)
    add = demote = move = 0
    for line in new:
        if line not in set(current_entries):
            add += 1
        elif cur.get(line) != new[line]:
            if new[line] == {(NEUTRAL, "high")}:
                demote += 1
            else:
                move += 1
    return {"would_add": add, "would_demote": demote, "would_move": move}


def inside_git_work_tree(folder):
    """True when the folder's real path, or any parent, holds `.git` (a folder, or the
    file a linked worktree carries)."""
    p = Path(os.path.realpath(folder))
    for candidate in (p, *p.parents):
        if os.path.lexists(candidate / ".git"):
            return True
    return False


def _read_text(path):
    try:
        with open(path, "rb") as fh:
            return fh.read().decode("utf-8", errors="surrogateescape")
    except OSError:
        raise InputFailure("list")


def _list_state_no_raise(path):
    """generated | legacy | absent, without failing: `legacy` is any present list not shown
    to carry the marker. Used only at zero records, where no state changes the verdict."""
    if not os.path.isfile(path):
        return "absent"
    try:
        with open(path, "rb") as fh:
            first = fh.readline().decode("utf-8", errors="surrogateescape").rstrip("\n")
    except OSError:
        return "legacy"
    return "generated" if first == MARKER else "legacy"


def backup_needed(old_text, new_text):
    """The backup predicate: a write backs the old list up only when it would lose
    information — the old list has no marker (a legacy list, backed up on its first write),
    or it holds a line the generator did not write that the new list will not carry. The
    generator writes the marker, the generated comment lines and the `# protection:` headers.
    Every entry is carried, so in practice the second limb is a hand comment. A blank line
    carries no information."""
    if old_text is None:
        return False
    old_lines = [line for line in old_text.split("\n") if not BLANK.match(line)]
    if not parse_list(old_text)[0]:
        return bool(old_lines)
    new_set = set(new_text.split("\n"))
    return any(not _is_generated_line(line) and line not in new_set for line in old_lines)


def write_with_backup(list_path, text, before_lines, old_text):
    """Writes the list through a temporary file and an atomic replace, after asserting that
    every entry line before the write survives it (a violation is a defect: exit 3, nothing
    written). Backs the old list up first when backup_needed() says so, opened
    O_CREAT|O_EXCL|O_NOFOLLOW at 0600; a taken backup name is refused (exit 2). An identical
    regeneration writes nothing. Returns (written, backed_up)."""
    _gen, _triples, after_lines = parse_list(text)
    if not set(before_lines) <= set(after_lines):
        raise InputFailure("list")
    if old_text is not None and old_text == text:
        return False, False
    os.umask(0o077)
    folder = list_path.parent
    need_backup = backup_needed(old_text, text)
    tmp = folder / f".{list_path.name}.tmp-{os.getpid()}"
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        raise Refusal("a temporary file for the list already exists beside it; remove it and re-run")
    except OSError:
        raise InputFailure("list")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(text.encode("utf-8", errors="surrogateescape"))
            fh.flush()
            os.fsync(fh.fileno())
        if need_backup:
            stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
            bak = folder / f"{list_path.name}.bak.{stamp}"
            try:
                bfd = os.open(bak, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            except FileExistsError:
                raise Refusal("the backup name is already taken; wait a second and re-run")
            with os.fdopen(bfd, "wb") as fh:
                fh.write(old_text.encode("utf-8", errors="surrogateescape"))
                fh.flush()
                os.fsync(fh.fileno())
        os.replace(tmp, list_path)
    except BaseException:
        if os.path.lexists(tmp):
            os.unlink(tmp)
        raise
    return True, need_backup


# --------------------------------------------------------------------------- #
# The run.
# --------------------------------------------------------------------------- #

def _denom(organizations, heads, triples, list_state):
    m = sum(1 for h in heads.values() if h["relationship"] in ADD_ORG.EMPLOYER_OR_CLIENT)
    entries = sum(1 for org, _c, _l in triples if org != NEUTRAL)
    neutral = sum(1 for org, _c, _l in triples if org == NEUTRAL)
    return "\t".join(["DENOM", f"organizations={organizations}", f"heads={len(heads)}",
                      f"employer-or-client-heads={m}", f"entries={entries}", f"neutral={neutral}",
                      "roster-unassigned=0", f"list={list_state}"])


def _ordinals(heads):
    return {h: i for i, h in enumerate(sorted(heads), start=1)}


def _run(args):
    """Returns (exit code, stdout lines, stderr lines)."""
    _load_dependencies()
    list_path, operations_root = resolve_paths(args.workspace_root)
    organizations, heads = read_records(operations_root)

    if args.check:
        if organizations == 0:
            return EXIT_CLEAN, [_denom(0, {}, set(), _list_state_no_raise(list_path))], []
        if not os.path.isfile(list_path):
            current_text, list_state = None, "absent"
        else:
            current_text = _read_text(list_path)
            list_state = "generated" if parse_list(current_text)[0] else "legacy"
        is_gen, cur_triples, cur_entries = parse_list(current_text or "")
        _text, new_triples = build(heads, cur_entries)
        rows = [_denom(organizations, heads, new_triples, list_state)]
        for _h, rel, state in missing_heads(heads):
            rows.append(f"MISSING\trelationship={rel}\tstate={state}")
        if current_text is None or not is_gen or cur_triples != new_triples:
            reason = "list-absent" if current_text is None else ("legacy-list" if not is_gen else "differs")
            ch = plan_changes(cur_triples, cur_entries, new_triples)
            rows.append(f"STALE\treason={reason}\twould-add={ch['would_add']}"
                        f"\twould-demote={ch['would_demote']}\twould-move={ch['would_move']}")
        return (EXIT_FINDINGS if len(rows) > 1 else EXIT_CLEAN), rows, []

    mode = "apply" if args.apply else "preview"
    if organizations == 0:
        return EXIT_CLEAN, [f"NOTE: no Organization records; {mode} writes nothing."], [PASTE_WARNING]
    ordinal = _ordinals(heads)
    out = [f"{mode}: {organizations} Organization record(s), {len(heads)} chain head(s)"]
    for head in sorted(heads):
        h = heads[head]
        n_high = len({v for v, c in h["entries"] if c == "high"})
        n_fuzzy = len({v for v, c in h["entries"] if c == "fuzzy"} - {v for v, c in h["entries"] if c == "high"})
        out.append(f"  organization {ordinal[head]} ({h['relationship']}, {h['lifecycle_state']}): "
                   f"{n_high} high, {n_fuzzy} fuzzy")
    # Every refusal is gathered first: --apply stops on the first (exit 2, nothing written);
    # preview reports them all and exits 0, since it writes nothing either way.
    refusals = []
    missing = missing_heads(heads)
    if missing:
        named = "; ".join(f"organization {ordinal[h]} ({rel}, {state})" for h, rel, state in missing)
        refusals.append(f"an employer or client organization carries no protection entry: {named}. "
                        f"Add protection to its record (docs/organizations.md § Protection), then re-run")
    folder = list_path.parent
    if not os.path.isdir(folder):
        if args.apply and not refusals:
            raise InputFailure("instance")
        if args.apply:
            raise Refusal(refusals[0])
        out.extend(f"  --apply would refuse: {r}" for r in refusals)
        out.append("  the instance folder does not exist; --apply stops there (it never creates it)")
        return EXIT_CLEAN, out, [PASTE_WARNING]
    if os.path.islink(list_path):
        refusals.append("the list is a symbolic link; replace it with a regular file and re-run")
    if inside_git_work_tree(folder):
        refusals.append("the list's folder is inside a git work tree, where a backup could be "
                        "committed; relocate the list (PMO_LOCALIZED_NEEDLES or PMO_INSTANCE_PATH) "
                        "and re-run")
    if refusals and args.apply:
        raise Refusal(refusals[0])
    out.extend(f"  --apply would refuse: {r}" for r in refusals)
    old_text = _read_text(list_path) if os.path.lexists(list_path) else None
    _is_gen, cur_triples, cur_entries = parse_list(old_text or "")
    text, new_triples = build(heads, cur_entries)
    neutral_n = sum(1 for org, _c, _l in new_triples if org == NEUTRAL)
    out.append(f"  neutral block: {neutral_n} entr(ies)")
    ch = plan_changes(cur_triples, cur_entries, new_triples)
    if old_text is not None and old_text == text:
        out.append("  the list: current; nothing to write")
        return EXIT_CLEAN, out, [PASTE_WARNING]
    changes = f"add {ch['would_add']}, demote {ch['would_demote']}, move {ch['would_move']}"
    if not args.apply:
        out.append(f"  the list: would change ({changes})")
        out.append("  the backup: " + ("would be made (the old list holds lines the new one does not carry)"
                                       if backup_needed(old_text, text)
                                       else "not needed (no information would be lost)"))
        if not refusals:
            out.append("  run with --apply to write it")
        return EXIT_CLEAN, out, [PASTE_WARNING]
    written, backed_up = write_with_backup(list_path, text, cur_entries, old_text)
    out.append(f"  the list: written ({changes})" if written else "  the list: current; nothing to write")
    out.append("  the backup: made, beside the list (0600)" if backed_up else "  the backup: not needed")
    return EXIT_CLEAN, out, [PASTE_WARNING]


def main(argv=None):
    """--check rows (tab-separated, no identifiers):
      DENOM organizations=<n> heads=<h> employer-or-client-heads=<m> entries=<e> neutral=<k> roster-unassigned=<u> list=<generated|legacy|absent>
      MISSING relationship=<employer|client> state=<active|closed|archived>
      STALE reason=<list-absent|legacy-list|differs> would-add=<a> would-demote=<d> would-move=<m>
    STALE iff the (org, conf, line) set differs from build()'s or the marker is absent (a
    reorder is not stale). Exit 1 iff any MISSING or STALE row. <u> is 0 until the roster
    is read. With zero records --check prints the DENOM row alone and exits 0, whatever the
    folder or list state: zero records is a withheld verdict for the caller to report."""
    parser = argparse.ArgumentParser(
        prog="generate-protection-needles.py",
        description="Generate the localized-context needle list from the Organization records.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true", help="write the list (preview is the default)")
    group.add_argument("--check", action="store_true", help="report coverage and staleness (Check 84)")
    parser.add_argument("--workspace-root", help="resolve every path against this workspace root")
    args = parser.parse_args(argv)
    try:
        code, out, err = _run(args)
    except InputFailure as exc:
        print(f"INPUT-FAILURE class={exc.cls}")
        return EXIT_INPUT
    except Refusal as exc:
        print(f"refused: {exc}")
        print(PASTE_WARNING, file=sys.stderr)
        return EXIT_REFUSED
    except Exception as exc:  # no exception text: it can carry a record path or an id
        print(f"generate-protection-needles: internal error ({type(exc).__name__}); output withheld",
              file=sys.stderr)
        return EXIT_INPUT
    for line in out:
        print(line)
    for line in err:
        print(line, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
