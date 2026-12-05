#!/usr/bin/env python3
"""The one writer of the localized-context needle list, from each Organization record's
`protection` (entity-field-schemas.md § 3.20) and the people roster's names. Whole-line `#`
tag headers only.
Modes: preview (default) · --apply (backup only on information loss) · --check (Check 84).
No mode prints an organization id, a record path or a protection value; a roster row names
a person_id or a roster line number and a class, never a name. An input failure prints only
INPUT-FAILURE class=<discovery|value|enum|resolver|instance|list|roster> on stdout; preview
and --apply add one stderr line naming a roster line and field for class roster.
Exit 0 clean · 1 findings · 2 refused · 3 input failure; nothing written on 2 or 3.
Never drops an entry: an unowned one moves to `neutral`.

The list it writes (docs/organizations.md § Protection):

    # protection-list: generated v1
    # Generated from Organization records and the people roster by core/deploy/generate-protection-needles.py.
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

THE ROSTER (pmo_people_roster_for <workspace>; read-only). Names come from the
`preferred_name` and `name_spelling` fields of each `- person_id:` entry (read_roster).
Each person's owner is decided by roster_owner's six rules: the operator Person of a chain
head is excluded; with no chain head, `neutral`; a Person record's `owner_org_id`, else the
entry's `owner_org_hint` (a roster-native hint, read only when no Person record exists;
it never satisfies § 3.0d); one chain head takes an unkeyed name; two or more leave it in
`neutral`, reported. Values under five characters and values in the exemption file
`<list>.exempt` (ASCII case-insensitive, whole value) are filtered; the filters never touch
an Organization's `protection` value or a line already in the list. A name of two or more
whitespace tokens is `high`, one token `fuzzy`. `roster-unassigned=<u>` counts the
distinct roster names left in `neutral` because no organization owns them. With zero
records and roster names to place, --apply writes the marker and one `neutral` block.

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
    "# Generated from Organization records and the people roster by core/deploy/generate-protection-needles.py.",
    "# Do not add entries by hand: a hand-added line is kept, moved to the neutral block.",
)
# Header line 2 as this generator wrote it before the roster joined: still a generated line,
# so the first write that replaces it is not read as losing a hand comment (no backup).
PRIOR_GENERATED_COMMENTS = (
    "# Generated from Organization records by core/deploy/generate-protection-needles.py.",
)
HEADER_RE = re.compile(r"^# protection: organization=([a-z0-9][a-z0-9-]*) confidence=(high|fuzzy)$")
COMMENT_OR_BLANK = re.compile(r"^[ \t\n\v\f\r]*(#|$)")   # the readers' ^[[:space:]]*(#|$)
BLANK = re.compile(r"^[ \t\n\v\f\r]*$")
NEUTRAL = "neutral"                                       # reserved by V-ORG-02
HERE = Path(__file__).resolve().parent
LIB = HERE / "lib-instance-path.sh"
FAILURE_CLASSES = ("discovery", "value", "enum", "resolver", "instance", "list", "roster")
EXIT_CLEAN, EXIT_FINDINGS, EXIT_REFUSED, EXIT_INPUT = 0, 1, 2, 3
PASTE_WARNING = ("generate-protection-needles: organizations are named by ordinal only, but "
                 "do not paste this output publicly.")


class InputFailure(Exception):
    """Exit 3. Carries only a class token from FAILURE_CLASSES; never a message. A roster
    failure also carries `detail`, a roster line number and field name (never a value),
    which preview and --apply print on stderr and --check never prints."""

    def __init__(self, cls, detail=None):
        super().__init__(cls)
        self.cls = cls if cls in FAILURE_CLASSES else "list"
        self.detail = detail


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
command -v pmo_people_roster_for >/dev/null 2>&1 || exit 9
ws="$2"
if [ "$3" = "1" ]; then
  PMO_INSTANCE_PATH="$(pmo_instance_path_for "$ws")" || exit 9
  export PMO_INSTANCE_PATH
fi
printf '%s\n%s\n%s\n' "$(pmo_localized_needles)" "$(pmo_operations_path_for "$ws")" \
  "$(pmo_people_roster_for "$ws")"
'''


def resolve_paths(workspace_root):
    """-> (list_path, operations_root, roster_path), from lib-instance-path.sh. With
    --workspace-root the instance folder is anchored to it (PMO_INSTANCE_PATH, as an explicit
    one still wins); without it the workspace is ${CLAUDE_WORKSPACE_ROOT:-$HOME/Claude}, as
    the readers resolve it. An explicit PMO_LOCALIZED_NEEDLES or PMO_PEOPLE_ROSTER wins in
    both, as it does for the readers; the roster is pmo_people_roster_for <workspace>, which
    without --workspace-root is the file pmo_people_roster names."""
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
    if proc.returncode != 0 or len(lines) < 3 or not all(lines[:3]):
        raise InputFailure("resolver")
    return Path(lines[0]), Path(lines[1]), Path(lines[2])


# --------------------------------------------------------------------------- #
# Records.
# --------------------------------------------------------------------------- #

def read_records(operations_root):
    """-> (organizations, {head: {...}}): read_records_full() without its last two items."""
    organizations, heads, _orgs, _head_of = read_records_full(operations_root)
    return organizations, heads


def read_records_full(operations_root):
    """-> (organizations, heads, orgs, head_of): heads is {head: {relationship,
    lifecycle_state, operator_person_id, entries: {(value, conf)}}}, orgs the composer's
    discovery and head_of every organization_id's chain head.

    COMPOSE.discover_organization_records(root, notices=[...]) gives {id: (rel_path, state,
    supersedes)}; relationship and protection are read from root/rel_path with the
    composer's own readers (COMPOSE.read_frontmatter, and COMPOSE.parse_structured_fields
    over COMPOSE._frontmatter_body(...) for "protection"). Entries union over each chain via
    COMPOSE.organization_heads; validated with the ADD_ORG constants and ADD_ORG._text_problem.
    A notice, a discovery error or a defect raises InputFailure. An absent operations root or
    _config/ returns (0, {}): zero records."""
    root = Path(operations_root)
    if not (root / COMPOSE.CONFIG_DIRNAME).is_dir():
        return 0, {}, {}, {}
    notices = []
    try:
        orgs = COMPOSE.discover_organization_records(root, notices=notices)
        # Tested before the zero-record branch: one defective candidate returns {} and a
        # notice, which is an input failure, never zero records.
        if notices:
            raise InputFailure("discovery")
        if not orgs:
            return 0, {}, {}, {}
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
        heads[oid] = {"relationship": relationship, "lifecycle_state": state,
                      "operator_person_id": (scalars.get("operator_person_id") or "").strip(),
                      "entries": set()}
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
    return len(orgs), heads, orgs, head_of


def missing_heads(heads):
    """Employer or client heads with no entry, any lifecycle state -> [(head, rel, state)]."""
    return [(h, heads[h]["relationship"], heads[h]["lifecycle_state"]) for h in sorted(heads)
            if heads[h]["relationship"] in ADD_ORG.EMPLOYER_OR_CLIENT and not heads[h]["entries"]]


# --------------------------------------------------------------------------- #
# The people roster (read-only).
# --------------------------------------------------------------------------- #

POSIX_SPACE = " \t\n\v\f\r"                               # [[:space:]]
NAME_FIELDS = ("preferred_name", "name_spelling")
HINT_FIELD = "owner_org_hint"
FLOOR = 5                                                 # a new roster name under 5 characters is not added
_ROSTER_PERSON = re.compile(r"^\s*-\s*person_id:\s*(\S+)")
_ROSTER_FIELD = re.compile(r"^[ \t\n\v\f\r]*(preferred_name|name_spelling|owner_org_hint):(.*)$")
# Today's extractor, byte for byte: s/.*value:[[:space:]]*"?([^"}]*)"?.*/\1/, then the
# leading and trailing [[:space:]] stripped.
_SED_VALUE = re.compile(r'.*value:[ \t\n\v\f\r]*"?([^"}]*)"?.*')
_LAST_VALUE_KEY = re.compile(r".*value:[ \t\n\v\f\r]*")
_ROSTER_SKIP = re.compile(r"^(unknown|\[[A-Z0-9_]+\])$")
# A value opening with one of these is a form the reader does not take: a single-quoted
# scalar (its quotes would be kept and the needle would match nothing), a flow sequence,
# a block scalar, an anchor, an alias or a tag. Exit 3, never a silently wrong needle.
_OTHER_FORM_LEAD = ("'", "[", "|", ">", "&", "*", "!")
_ASCII_FOLD = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def ascii_fold(value):
    """ASCII case folding only: A-Z become a-z, every other character is unchanged."""
    return value.translate(_ASCII_FOLD)


def _roster_value(field, line, rest):
    """-> (value, form) for one field line. form is `quoted` (an inline map whose value is
    double-quoted: today's sed, byte for byte), `unquoted` (an inline map: the value up to
    the first `,` or `}`), `plain` (the scalar after the colon) or None (any other form:
    a single-quoted value or a YAML indicator first, inline or plain, and a name field with
    nothing after its colon, since a block value may follow). An empty value, `unknown` and
    `[UPPER_TOKEN]` read as ""."""
    body = rest.strip(POSIX_SPACE)
    if body.startswith("{"):
        m = _LAST_VALUE_KEY.match(line)
        if not m or m.end() < len(line) - len(rest):
            return None, None
        first = line[m.end():m.end() + 1]
        if first == '"':
            value, form = _SED_VALUE.sub(r"\1", line, count=1).strip(POSIX_SPACE), "quoted"
        elif first in _OTHER_FORM_LEAD:
            return None, None
        else:
            value, form = re.split(r"[,}]", line[m.end():], maxsplit=1)[0].strip(POSIX_SPACE), "unquoted"
    elif body[:1] in ('"', *_OTHER_FORM_LEAD) or (not body and field in NAME_FIELDS):
        return None, None
    else:
        value, form = body, "plain"
    if not value or _ROSTER_SKIP.match(value):
        return "", form
    return value, form


def read_roster(path):
    """-> [{person_id, line, names: [(value, line)], hint, hint_line}], in file order. An
    entry opens at a `- person_id:` line; names read before any opens form one entry with
    person_id None. An absent roster is []. Any other field form, or a value the § 3.20 text
    rule refuses, raises InputFailure("roster") naming the line and field, never the value."""
    if not os.path.lexists(path):
        return []
    try:
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8", errors="surrogateescape")
    except OSError:
        raise InputFailure("roster")
    entries, current = [], None
    for n, line in enumerate(text.split("\n"), start=1):
        m = _ROSTER_PERSON.match(line)
        if m:
            current = {"person_id": m.group(1), "line": n, "names": [], "hint": "", "hint_line": None,
                       "forms": []}
            entries.append(current)
            continue
        m = _ROSTER_FIELD.match(line)
        if not m:
            continue
        field = m.group(1)
        value, form = _roster_value(field, line, m.group(2))
        if form is None:
            raise InputFailure("roster", detail=(n, field, "a form the generator does not read"))
        if value and ADD_ORG._text_problem("value", value):
            raise InputFailure("roster", detail=(n, field, "a value the text rule refuses"))
        if field == HINT_FIELD:
            if current is not None:
                current["hint"], current["hint_line"] = value, n
                if value and form != "quoted":
                    current["forms"].append(n)
            continue
        if current is None:
            current = {"person_id": None, "line": n, "names": [], "hint": "", "hint_line": None,
                       "forms": []}
            entries.append(current)
        if value:
            current["names"].append((value, n))
            if form != "quoted":
                current["forms"].append(n)
    return entries


def read_exempt(path):
    """-> the set of ASCII-folded values in the exemption file (`<list>.exempt`): one value
    per line, the readers' comment-or-blank lines skipped. An absent file is the empty set."""
    if not os.path.lexists(path):
        return set()
    try:
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8", errors="surrogateescape")
    except OSError:
        raise InputFailure("list")
    return {ascii_fold(line.strip(POSIX_SPACE)) for line in text.split("\n")
            if not COMMENT_OR_BLANK.match(line)}


def read_person_keys(operations_root):
    """-> {person_id: raw owner_org_id or ""}, over the Person records found by
    add-organization.py's persons_by_id() (the corpus walk and record classes the tool and
    the harness share). Two records carrying one person_id raise InputFailure (V-PER-02)."""
    root = Path(operations_root)
    try:
        by_id = ADD_ORG.persons_by_id(root)
    except Exception:
        raise InputFailure("discovery")
    keys = {}
    for pid, rels in by_id.items():
        if len(rels) > 1:
            raise InputFailure("discovery")
        scalars, status = COMPOSE.read_frontmatter(root / rels[0])
        if status != "ok":
            raise InputFailure("discovery")
        keys[pid] = (scalars.get("owner_org_id") or "").strip()
    return keys


class RosterJoin:
    """The roster's contribution to one run: placed {(placement, value, confidence)}, where
    placement is a chain head or NEUTRAL; filtered {value: operator|floor|exempt}; rows, the
    per-person and per-line report rows; unassigned, the values placed in `neutral` because
    no organization owns them (INVALID-KEY, UNASSIGNED, UNATTRIBUTED)."""

    def __init__(self):
        self.placed, self.filtered, self.rows, self.unassigned = set(), {}, [], set()


def roster_owner(entry, heads, orgs, head_of, person_keys):
    """-> (placement, rows, unowned) for one entry with a person_id, by the first rule that
    applies: 1 the operator Person of a chain head is excluded (placement None); 2 no chain
    head: neutral; 3 a Person record's owner_org_id; 4 with no Person record, the entry's
    owner_org_hint; 5 no key and one chain head: that head; 6 no key and two or more:
    neutral. A key that is neutral, unresolved or polluted gives neutral and INVALID-KEY.
    Where a Person record exists the hint decides nothing, and a readable hint naming another
    placement is reported CONFLICT."""
    pid = entry["person_id"]
    if any(pid == h["operator_person_id"] for h in heads.values()):
        return None, [f"SKIP operator person_id={pid}"], False
    if not heads:
        return NEUTRAL, [], False
    rows, placement, unowned = [], None, False
    has_record = pid in person_keys
    raw = person_keys[pid] if has_record else entry["hint"]
    disp, head = COMPOSE.owner_key_disposition(raw, orgs, head_of)
    if disp == "ok":
        placement = head
    elif disp != "unkeyed":
        placement, unowned = NEUTRAL, True
        rows.append(f"INVALID-KEY person_id={pid}")
    elif len(heads) == 1:
        placement = next(iter(heads))
    else:
        placement, unowned = NEUTRAL, True
        rows.append(f"UNASSIGNED person_id={pid}")
    if has_record and entry["hint"]:
        hdisp, hhead = COMPOSE.owner_key_disposition(entry["hint"], orgs, head_of)
        if hdisp == "ok" and hhead != placement:
            rows.append(f"CONFLICT person_id={pid}")
    return placement, rows, unowned


def roster_join(entries, heads, orgs, head_of, person_keys, exempt):
    """The roster names placed by roster_owner(), after the D-4 filters (operator, the
    five-character floor, the exemption file), at a confidence set by token count."""
    join = RosterJoin()
    for entry in entries:
        if not entry["names"]:
            continue
        join.rows.extend(f"FORM line {n}" for n in entry["forms"])
        if entry["person_id"] is None:
            placement, rows, unowned = NEUTRAL, [f"UNATTRIBUTED line {n}" for _v, n in entry["names"]], bool(heads)
        else:
            placement, rows, unowned = roster_owner(entry, heads, orgs, head_of, person_keys)
        join.rows.extend(rows)
        for value, _n in entry["names"]:
            if placement is None:
                join.filtered.setdefault(value, "operator")
            elif len(value) < FLOOR:
                join.filtered.setdefault(value, "floor")
            elif ascii_fold(value) in exempt:
                join.filtered.setdefault(value, "exempt")
            else:
                join.placed.add((placement, value, "high" if len(value.split()) >= 2 else "fuzzy"))
                if unowned and placement == NEUTRAL:
                    join.unassigned.add(value)
    return join


def roster_context(roster_path, list_path, operations_root, heads, orgs, head_of):
    """read_roster + read_exempt + read_person_keys + roster_join for one run. Person records
    are read only when the roster names a person and a chain head exists."""
    entries = read_roster(roster_path)
    exempt = read_exempt(Path(str(list_path) + ".exempt"))
    needs_persons = bool(heads) and any(e["person_id"] and e["names"] for e in entries)
    person_keys = read_person_keys(operations_root) if needs_persons else {}
    return roster_join(entries, heads, orgs, head_of, person_keys, exempt)


def migration_inputs(workspace_root, operations_root):
    """For add-organization.py --migrate-protection (its D-7 `roster` and `filtered` rows):
    {"list_path", "placed": {value}, "filtered": {value}}, by this generator's own reading of
    the roster against the Organization records under operations_root. Writes nothing."""
    _load_dependencies()
    list_path, _ops, roster_path = resolve_paths(workspace_root)
    _n, heads, orgs, head_of = read_records_full(operations_root)
    join = roster_context(roster_path, list_path, operations_root, heads, orgs, head_of)
    return {"list_path": list_path, "placed": {v for _p, v, _c in join.placed},
            "filtered": set(join.filtered)}


# --------------------------------------------------------------------------- #
# The list.
# --------------------------------------------------------------------------- #

def _is_generated_line(line):
    return (line == MARKER or line in GENERATED_COMMENTS or line in PRIOR_GENERATED_COMMENTS
            or bool(HEADER_RE.match(line)))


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


def build(heads, current_entries, roster=()):
    """-> (text, {(org, conf, line)}). Record blocks by head id, high before fuzzy, then the
    neutral block: every current entry line no record owns, kept byte for byte. `roster` is
    RosterJoin.placed: a roster name placed under a head joins that head's entries, and one
    placed in `neutral` joins the neutral block unless a record block holds it."""
    out = [MARKER, *GENERATED_COMMENTS]
    triples = set()
    owned = set()
    for head in sorted(heads):
        entries = set(heads[head]["entries"]) | {(v, c) for p, v, c in roster if p == head}
        high = sorted({v for v, c in entries if c == "high"})
        fuzzy = sorted({v for v, c in entries if c == "fuzzy"} - set(high))
        for conf, values in (("high", high), ("fuzzy", fuzzy)):
            if not values:
                continue
            out.append(f"# protection: organization={head} confidence={conf}")
            out.extend(values)
            triples.update((head, conf, v) for v in values)
            owned.update(values)
    neutral = sorted((set(current_entries) | {v for p, v, _c in roster if p == NEUTRAL}) - owned)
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

def _denom(organizations, heads, triples, list_state, unassigned=0):
    m = sum(1 for h in heads.values() if h["relationship"] in ADD_ORG.EMPLOYER_OR_CLIENT)
    entries = sum(1 for org, _c, _l in triples if org != NEUTRAL)
    neutral = sum(1 for org, _c, _l in triples if org == NEUTRAL)
    return "\t".join(["DENOM", f"organizations={organizations}", f"heads={len(heads)}",
                      f"employer-or-client-heads={m}", f"entries={entries}", f"neutral={neutral}",
                      f"roster-unassigned={unassigned}", f"list={list_state}"])


def _unassigned(join, triples):
    """roster-unassigned: the distinct roster names the run leaves in `neutral` because no
    organization owns them (a name a record block also holds is not counted). 0 with no
    chain head, where `neutral` is rule 2's placement, not an unassigned outcome."""
    owned = {line for org, _c, line in triples if org != NEUTRAL}
    return len(join.unassigned - owned)


def _roster_lines(join, unassigned):
    """Preview and --apply only: the per-person and per-line rows, the filter counts by
    class, and the roster-unassigned line. Names a person_id or a line number, never a name."""
    out = [f"  {row}" for row in join.rows]
    if join.placed or join.filtered:
        by = {cls: sum(1 for c in join.filtered.values() if c == cls) for cls in ("operator", "floor", "exempt")}
        out.append(f"  roster: {len({v for _p, v, _c in join.placed})} name(s) placed; filtered: "
                   f"{by['operator']} operator, {by['floor']} under five characters, {by['exempt']} exempt")
    if unassigned:
        out.append(f"  roster-unassigned: {unassigned} roster name(s) are in the neutral block and "
                   f"belong to no organization until their owner is keyed")
    return out


def _ordinals(heads):
    return {h: i for i, h in enumerate(sorted(heads), start=1)}


def _run(args):
    """Returns (exit code, stdout lines, stderr lines)."""
    _load_dependencies()
    list_path, operations_root, roster_path = resolve_paths(args.workspace_root)
    organizations, heads, orgs, head_of = read_records_full(operations_root)

    if args.check:
        # Zero records: the DENOM row alone, before the roster is read (W3-D6: unchanged).
        if organizations == 0:
            return EXIT_CLEAN, [_denom(0, {}, set(), _list_state_no_raise(list_path))], []
        join = roster_context(roster_path, list_path, operations_root, heads, orgs, head_of)
        if not os.path.isfile(list_path):
            current_text, list_state = None, "absent"
        else:
            current_text = _read_text(list_path)
            list_state = "generated" if parse_list(current_text)[0] else "legacy"
        is_gen, cur_triples, cur_entries = parse_list(current_text or "")
        _text, new_triples = build(heads, cur_entries, join.placed)
        rows = [_denom(organizations, heads, new_triples, list_state, _unassigned(join, new_triples))]
        for _h, rel, state in missing_heads(heads):
            rows.append(f"MISSING\trelationship={rel}\tstate={state}")
        if current_text is None or not is_gen or cur_triples != new_triples:
            reason = "list-absent" if current_text is None else ("legacy-list" if not is_gen else "differs")
            ch = plan_changes(cur_triples, cur_entries, new_triples)
            rows.append(f"STALE\treason={reason}\twould-add={ch['would_add']}"
                        f"\twould-demote={ch['would_demote']}\twould-move={ch['would_move']}")
        return (EXIT_FINDINGS if len(rows) > 1 else EXIT_CLEAN), rows, []

    mode = "apply" if args.apply else "preview"
    join = roster_context(roster_path, list_path, operations_root, heads, orgs, head_of)
    # D-6: with zero records, a roster that yields a name after the filters is still written,
    # into the neutral block (refusal (a) cannot fire: there is no head).
    if organizations == 0 and not join.placed:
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
    text, new_triples = build(heads, cur_entries, join.placed)
    out.extend(_roster_lines(join, _unassigned(join, new_triples)))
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
    reorder is not stale). Exit 1 iff any MISSING or STALE row. <u> counts the distinct
    roster names left in `neutral` because no organization owns them; it is a count only.
    --check prints no roster row: the per-person and per-line rows are preview's and
    --apply's. With zero records --check prints the DENOM row alone and exits 0, whatever the
    folder, list or roster state: zero records is a withheld verdict for the caller to report."""
    parser = argparse.ArgumentParser(
        prog="generate-protection-needles.py",
        description="Generate the localized-context needle list from the Organization records "
                    "and the people roster.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true", help="write the list (preview is the default)")
    group.add_argument("--check", action="store_true", help="report coverage and staleness (Check 84)")
    parser.add_argument("--workspace-root", help="resolve every path against this workspace root")
    args = parser.parse_args(argv)
    try:
        code, out, err = _run(args)
    except InputFailure as exc:
        print(f"INPUT-FAILURE class={exc.cls}")
        if exc.detail and not args.check:
            line, field, what = exc.detail
            print(f"generate-protection-needles: the roster's line {line} ({field}) holds {what}; "
                  f"nothing written", file=sys.stderr)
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
