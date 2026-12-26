#!/usr/bin/env python3
"""org-scan.py: the one organization-scan core the PreToolUse guards share.

It answers one question for its callers: does this text carry another organization's entry,
given the organization that owns the place the text is going to? The rules it applies are the
protection list's own (one organization and one confidence per tagged block) and the shared
value rule: a value is not a cross-organization finding when two organizations hold it, when it is
part of an entry of the destination's own organization, or when one of that organization's entries
stands in it as whole words.

Callers:
  - block-org-write-guard.sh, for a Write, Edit, MultiEdit or NotebookEdit (`write`);
  - block-scope-segregation.sh, for a filing to a tracker that is scope:private or bound to an
    organization (`filing`), and for the text of one to a scope:public tracker (`public`).
Both reach it through core/hooks/lib/org-scan.sh, which forks it once per evaluated call. One
matching rule, below, serves every tracker.
tagged_entries, read_list, scan_set, match_lines, match_name and several_organizations are also its
library interface: a tool that reads files at rest, or a deploy check, imports them rather than
carrying a copy of any rule.

Placement is never decided here. resolve-path-organization.py, loaded by path from this file's
own folder, owns every organization answer; this module only reads what it returns.

  org-scan.py write  --root <projects-root> --workspace-root <ws> --needles <list>
                     --allowlist <file> --tool <Write|Edit|MultiEdit|NotebookEdit>
                     --destination <path> [--candidates <n>|unknown]
                                                       (stdin: the tool input, as JSON)
  org-scan.py filing --root <projects-root> --workspace-root <ws> --needles <list>
                     --allowlist <file> --binding <value> [--candidates <n>|unknown]
                                                       (stdin: the text to be filed)
  org-scan.py public --needles <list> --allowlist <file>
                                                       (stdin: the text to be filed)

`public` asks nothing about organizations: every entry of the list counts, whoever it is tagged
for, neutral and untagged ones included, at any number of organizations.

`--candidates` is the caller's own count of record files (org-scan.sh, org_survey), taken without
the resolver. It is held against the records the resolver read. So is every id that shows an
organization: the ones the list's headers name, and the ones the pages in a record's place carry
(organizations_shown), compared by chain head. A sign that says more than the resolver does is a
not-evaluated case. Left out, the resolver's count stands beside the ids shown alone.

THE LIST. `named` in read_list's answer is the organizations the headers name, and `malformed`
says that a line meant as a header fails the grammar, so its entries belong to nobody. A list
that is absent, unreadable, untagged or malformed is never a clean result: what the readable
blocks find still wins, and with nothing found the verdict is a not-evaluated one.

Output: exactly one line of five tab-separated fields, none of them empty (`-` stands for
nothing): verdict, rule, reason, cause, digest. Exit 0 on any verdict. A non-zero exit, or no
line, is a module failure, and the caller fails closed on its own dial. No field ever holds an
organization id, an entry's value or a path.

Verdicts: `allow`, `always` (refused whatever the dial says) and `dial` (the caller's mode file
decides).

THE MATCHING RULE. An entry matches where its words stand in order, in any case, with only
whitespace between them: a run of spaces, tabs or no-break spaces that holds at most one line
break, and the block-quote markers that open the next line. The first and last words may be part
of a longer word. A blank line, a new list item or a new heading between two words is not
whitespace. A name split by markup, a hyphen or an abbreviation is another spelling, and needs
its own entry. An accented letter is the same letter whether it is stored as one character or as
a letter and an accent. Text that is made of separate fields, such as a title and a body, comes
with a blank line between them, so no entry is read across two.

In the name of a file or a folder the same rule holds, with one more kind of space: a run of
hyphens, underscores, dots or spaces is one space, in the name and in the entry. An entry with a
dot between two letters or digits, such as a domain, keeps its dots and is looked for in the name
with its dots kept, so `example.org` is not in `Example organization.md`. Capital letters separate
nothing. Each name in a path is read on its own, so no entry is read across a slash.

What `write` reports is what the write introduces. It matches over the finished text and keeps a
hit when a line it spans is new and the lines it spans, taken together, stand there more often
than before. Lines are counted, so text already at rest is not this module's finding, and a write
that only deletes or reorders lines introduces nothing. A name is introduced when the write creates
it: a new file's name, and the name of each folder that does not exist yet. A hit in a name has no
digest, because the path is itself the protected text. No digest of a path that holds an entry is
ever given.

It carries no built-in test: core/deploy/tests/test_generate_protection_needles.py and the
guards' own suites run it.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import importlib.util
import json
import os
import re
import sys
import unicodedata
from collections import Counter, namedtuple
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
RESOLVER_FILE = "resolve-path-organization.py"

# The tagged list's block header: a whole line. The generator that writes the list carries the
# same pattern, and the parity suite holds the two equal.
HEADER_RE = r"^# protection: organization=([a-z0-9][a-z0-9-]*) confidence=(high|fuzzy)$"
_HEADER = re.compile(HEADER_RE)
# A comment somebody meant as a header, read with its ASCII letters in lower case: `protection` and
# a colon come first after its `#` marks, or it holds `organization=` or `confidence=`. The shell
# half carries the same test in awk, and the parity suite holds the two equal.
_HEADER_MEANT = re.compile(r"\s*#(?:[#\s]*protection\s*:|.*(?:organi[sz]ation|confidence)\s*=)")
_SKIP = re.compile(r"^[ \t\n\r\f\v]*(#|$)")
NEUTRAL = "neutral"
HIGH, FUZZY = "high", "fuzzy"
_ASCII_WS = " \t\n\r\f\v"
_ASCII_LOWER = {c: c + 32 for c in range(ord("A"), ord("Z") + 1)}


class NeedleListError(Exception):
    """The tagged list cannot be used. args[0] is a class token, never a value."""


class NeedleListAbsent(NeedleListError):
    """No file at the list's path."""


class NeedleListUntagged(NeedleListError):
    """The list has no block header that names an organization, so no entry has an owner."""


class ResolverUnavailable(Exception):
    """The resolver could not be loaded, or failed in a way it does not declare."""


class VerdictTableMismatch(Exception):
    """The loaded resolver has an answer VERDICT_TABLE does not name, or the reverse. Raised
    before any verdict: a new resolver answer is never read as one of the old ones."""


class ReconstructError(Exception):
    """The text a write leaves could not be worked out from the tool input and the file."""


# Every answer resolve_path can give (its EXIT_CODES keys), and what it is here.
PLACED, NEUTRAL_PLACE, UNASSIGNED = "placed", "neutral", "unassigned"
UNPLACEABLE, KEY_DIFFERS, LEAK_RISK, ERROR = "unplaceable", "key-differs", "leak-risk", "error"
VERDICT_TABLE = {
    ("resolved", None): PLACED,
    ("neutral", None): NEUTRAL_PLACE,
    ("unassigned", None): UNASSIGNED,
    ("unreadable", "polluted"): UNPLACEABLE,
    ("unreadable", "unresolved"): UNPLACEABLE,
    ("unreadable", "conflicting"): UNPLACEABLE,
    ("unreadable", "payload-key-differs"): KEY_DIFFERS,
    ("unreadable", "neutral"): UNPLACEABLE,
    ("leak-risk", None): LEAK_RISK,
}


# --------------------------------------------------------------------------- #
# The resolver, loaded once by path from this file's folder.
# --------------------------------------------------------------------------- #

_LOADED = {}


def _resolver():
    """The resolver module. Loaded on first use, so a missing resolver is an answer this
    module can give (ResolverUnavailable), not a crash that looks like its own absence."""
    if "module" not in _LOADED:
        _LOADED["module"] = None
        try:
            spec = importlib.util.spec_from_file_location("_org_scan_resolver",
                                                          str(TOOLS / RESOLVER_FILE))
            module = importlib.util.module_from_spec(spec)
            sys.modules["_org_scan_resolver"] = module
            spec.loader.exec_module(module)
            _LOADED["module"] = module
        except Exception:                             # noqa: BLE001 - any load failure is one class
            sys.modules.pop("_org_scan_resolver", None)
    if _LOADED["module"] is None:
        raise ResolverUnavailable("resolver")
    if set(_LOADED["module"].EXIT_CODES) != set(VERDICT_TABLE):
        raise VerdictTableMismatch("resolver")
    return _LOADED["module"]


def _org_value(value, root):
    """resolve_org_value's Resolution, or None when the resolver declares it cannot answer (a
    malformed record set, a bad root). Any other failure is ResolverUnavailable."""
    res = _resolver()
    try:
        return res.resolve_org_value(value, root=root)
    except (res.ResolverConfigError, res.ResolverPathError):
        return None
    except Exception:                                 # noqa: BLE001
        raise ResolverUnavailable("resolver")


# --------------------------------------------------------------------------- #
# The tagged list.
# --------------------------------------------------------------------------- #

Listed = namedtuple("Listed", "entries named malformed")


def read_list(path):
    """Listed(entries, named, malformed): [(organization, confidence, value)] in file order, the
    non-neutral organizations the headers name, and whether any line meant as a header fails the
    grammar. An entry before any header, or after a line that was meant as one and fails, is
    neutral, so with `malformed` True an entry may be missing from every scan and a scan that
    finds nothing has not shown the text clean. The `generated` marker line is not required: a
    header is judged on its own. A byte-order mark at the start of the file is skipped.

    A list that is there and cannot be used is never absent: a dead link is unreadable, and so is
    a file with a NUL byte in it, which is not text."""
    if not path:
        raise NeedleListAbsent("list-absent")
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        if isinstance(exc, (FileNotFoundError, NotADirectoryError)) and not os.path.islink(path):
            raise NeedleListAbsent("list-absent")
        raise NeedleListError("list-unreadable")
    if b"\0" in data:
        raise NeedleListError("list-unreadable")
    entries, named, malformed, org, conf = [], set(), False, NEUTRAL, HIGH
    for line in data.decode("utf-8", "surrogateescape").lstrip("\ufeff").split("\n"):
        m = _HEADER.match(line)
        if m:
            org, conf = m.groups()
            named |= {org} - {NEUTRAL}
        elif "#" in line and _HEADER_MEANT.match(line.translate(_ASCII_LOWER)):
            org, conf, malformed = NEUTRAL, HIGH, True
        elif not _SKIP.match(line):
            entries.append((org, conf, line))
    return Listed(entries, named, malformed)


def _list_state(path):
    """(Listed, cause): the list, empty when it could not be read, and the class token of what
    keeps a scan with it from being complete, or None."""
    try:
        listed = read_list(path)
    except NeedleListError as exc:
        return Listed([], set(), False), exc.args[0]
    return listed, ("list-malformed" if listed.malformed
                    else None if listed.named else "list-untagged")


def tagged_entries(path):
    """[(organization, confidence, value)], every entry of the list in file order. Raises
    NeedleListAbsent, NeedleListUntagged, or NeedleListError for any other read failure."""
    listed = read_list(path)
    if not listed.named:
        raise NeedleListUntagged("list-untagged")
    return listed.entries


def _records(root):
    """({organization_id: record}, {organization_id: chain head}) as the resolver reads them, or
    None when it cannot read them as one set."""
    res = _resolver()
    try:
        return res._organizations(res._composer(), res._normalize(root))[:2]
    except Exception:                                 # noqa: BLE001 - any failure is one answer
        return None


def _heads(entries, root):
    """{organization tag: chain head} of `entries`, rows as tagged_entries returns them. A tag
    no record carries stands for itself, so it still counts as an organization."""
    try:
        heads = (_records(root) or ({}, {}))[1]
    except ResolverUnavailable:
        heads = {}
    return {org: heads.get(org, org) for org in {e[0] for e in entries} - {NEUTRAL}}


def _joined(text, at, step):
    """The character at `at`, the next one from a match in the direction `step`, carries on the
    match's word: it is a letter, a digit or an accent, or a dot with one of those beyond it, as
    in a domain. Only a space, a symbol or a mark of punctuation ends a word."""
    def part(i):
        return 0 <= i < len(text) and unicodedata.category(text[i])[0] not in "PSZ"

    return part(at) or (text[at:at + 1] == "." and part(at + step))


def _stands_in(entry, text):
    """`entry` stands somewhere in `text` as whole words. Both are folded as scan_set folds them,
    so a hyphen is a space, and a dot is one unless it belongs to a domain."""
    at = text.find(entry)
    while at >= 0:
        if not _joined(text, at - 1, -1) and not _joined(text, at + len(entry), 1):
            return True
        at = text.find(entry, at + 1)
    return False


def scan_set(entries, head, *, root):
    """[(confidence, value)] a scan checks for a destination owned by `head`: every entry whose
    organization is neither `head` nor neutral, less the shared values. A value is shared when
    it appears under two or more distinct organizations, or, with a head, when it is part of one
    of the head's own entries, which match_lines would otherwise refuse in the head's own files,
    or when one of those entries stands in it as whole words (_stands_in): the head's `AM` excuses
    `AM Holdings`, not `Kite Example Holdings`. An empty head is the every-organization scan.

    A value is compared as match_name looks for it in a name, so two entries that match one file
    name are one value here, and an organization's own file name is not refused because another
    one spells the same entry with a hyphen. An entry of symbols alone is compared as it is
    written, and hides nothing that has a word in it. The comparison folds ASCII letters only, so
    two values that differ by the case of an accented letter are two values here, and both are
    scanned for."""
    heads = _heads(entries, root)
    rows = [(heads.get(org, NEUTRAL) if org != NEUTRAL else NEUTRAL, conf, value)
            for org, conf, value in entries if _even(value)]

    def key(value, gap):
        return _name_words(value, gap).translate(_ASCII_LOWER)

    def gap_of(value):
        gap = _name_gap(value)
        return gap if key(value, gap) else _TEXT_GAP

    owners, own = {}, {}
    for owner, _conf, value in rows:
        if owner != NEUTRAL:
            gap = gap_of(value)
            owners.setdefault((gap, key(value, gap)), set()).add(owner)
    for gap in (_NAME_GAP, _DOMAIN_GAP, _TEXT_GAP):
        own[gap] = [(k, bool(_WORD.search(k))) for k in
                    (key(value, gap) for owner, _conf, value in rows if head and owner == head) if k]

    def shared(value):
        gap = gap_of(value)
        mine = key(value, gap)
        return len(owners[gap, mine]) > 1 or any(
            mine in k or (word and _stands_in(k, mine)) for k, word in own[gap])

    return [(conf, value) for owner, conf, value in rows
            if owner != NEUTRAL and not (head and owner == head) and not shared(value)]


# --------------------------------------------------------------------------- #
# The number of organizations: the records the resolver reads, held against every other sign of
# one. The signs are compared by the organizations they name, never by how many each names: a list
# that names one organization and a record of another are two.
# --------------------------------------------------------------------------- #

def organizations_shown(root, tags=()):
    """The ids that show an organization, whether or not a record carries them: `tags`, the
    organizations the list's headers name; and `organization_id` and `owner_org_id` of every page
    in a record's place, whatever that page says it is. Only an Organization record carries the
    first key, and a Portfolio record names its owner in the second. `neutral` and a key with no
    value are left out. A page that cannot be read shows nothing.

    It is a sign of doubt and nothing more: it never makes a page a record. The shell half takes
    the same set (org-scan.sh, OS_NAMED), and the parity suite holds the two equal."""
    cp, ids = _resolver()._composer(), set(tags)
    cfg = Path(root) / cp.CONFIG_DIRNAME
    for page in cp._record_candidates(cfg, Path(root)) if cfg.is_dir() else ():
        try:
            keys = cp.page_keys(page.read_bytes().decode("utf-8", "replace"))
        except OSError:
            continue
        ids |= {cp.bare_word(keys.get(field)).translate(_ASCII_LOWER)
                for field in (cp.ORGANIZATION_ID_FIELD, cp.OWNER_KEY_FIELD)}
    return ids - {NEUTRAL, "", "null", "~"}


def several_organizations(root, tags=()):
    """Whether two or more organizations are shown under `root`, the projects folder: by the
    records the resolver reads, by `tags` (read_list's `named`), or by a key of a page in a
    record's place (organizations_shown). They are compared by chain head, so a superseded
    organization and its successor are one, and an id no record carries stands for itself. True
    also when the records or their folder cannot be read, because the number is then unknown.

    False is the only answer that shows one organization or none. A caller whose own count of the
    records says one asks this before it acts on that count. Raises ResolverUnavailable when the
    resolver cannot be loaded."""
    root = _resolver()._normalize(root)
    records = _records(root)
    if records is None:
        return True
    try:
        shown = organizations_shown(root, tags)
    except OSError:
        return True
    heads = records[1]
    return len({heads.get(org, org) for org in shown} | set(heads.values())) >= 2


def _count_agrees(candidates, named, root):
    """The resolver counted at most one organization. Whether the caller's count of record files
    and every id shown say so too. A count of files is held against the records the resolver
    read, never against the organizations: a superseded record is a file like any other."""
    if candidates == "unknown" or several_organizations(root, named):
        return False
    return (candidates or 0) < 2 or candidates <= len(_records(root)[0])


# --------------------------------------------------------------------------- #
# Matching.
# --------------------------------------------------------------------------- #

def _fold(text):
    """The one fold every match uses: str.lower(), with the Greek final sigma made the ordinary
    one, and each accented letter composed (NFC). That sigma is the only letter lower() maps by its
    neighbours, and no letter composes across a line break, so folding a whole text and folding
    each of its lines give the same characters."""
    folded = text.lower()
    if folded.isascii():
        return folded
    return unicodedata.normalize("NFC", folded.replace("\u03c2", "\u03c3"))


def _composed(text):
    return text if text.isascii() else unicodedata.normalize("NFC", text)


def _exempt(text, allowlist):
    """One of the allowlist's phrases stands in the text, as both are written or with the accented
    letters of both composed."""
    return any(a in text for a in allowlist) or (
        not text.isascii() and any(_composed(a) in _composed(text) for a in allowlist))


def read_allowlist(path):
    """The false-positive entries, each a case-sensitive substring that exempts a whole line.
    Read as the guards' own shell loop reads them: a blank or `#` line is not an entry, and
    neither is a last line with no newline. A file that cannot be read exempts nothing."""
    try:
        text = Path(path).read_bytes().decode("utf-8", "surrogateescape") if path else ""
    except OSError:
        return []
    return [e for e in text.split("\n")[:-1] if e and not e.startswith("#")]


def _even(text):
    """The words of a text, one space between each two."""
    return " ".join(text.split())


_LINE_LEAD = re.compile(r"[\s>]*")                    # indentation and block-quote markers


class Hit(namedtuple("Hit", "index confidence value")):
    """One match. It reads and compares as (index, confidence, value), `index` being the line it
    starts on. `last` is the line it ends on: `index` again, unless the entry is wrapped. It is an
    attribute, not a fourth field: equality, hashing and JSON leave it out."""

    def __new__(cls, index, confidence, value, last=None):
        hit = super().__new__(cls, index, confidence, value)
        hit.last = index if last is None else last
        return hit


def _wrapped_hits(lines, needles, allowlist):
    """The hits that cross a line break. The lines are laid end to end, evened and without their
    lead, a space after each. A line with nothing left stays a break, which no entry crosses."""
    rests = [_even(line[_LINE_LEAD.match(line).end():]) for line in lines]
    parts = [_fold(rest) + " " if rest else "\n" for rest in rests]
    starts, at = [], 0
    for part in parts:
        starts.append(at)
        at += len(part)
    text, out = "".join(parts), []
    for conf, value, key in needles:
        previous, at = None, text.find(key) if " " in key else -1
        while at >= 0:
            span = (bisect.bisect_right(starts, at) - 1,
                    bisect.bisect_right(starts, at + len(key) - 1) - 1)
            if span[0] < span[1] and span != previous:
                held = lines[span[0]:span[1] + 1] + [" ".join(rests[span[0]:span[1] + 1])]
                if not any(_exempt(line, allowlist) for line in held):
                    out.append(Hit(span[0], conf, value, span[1]))
            previous, at = span, text.find(key, at + 1)
    return out


def _match_each_line(lines, needles, allowlist):
    """match_lines' second half: `needles` is [(confidence, value, folded value)]."""
    out = []
    for i, line in enumerate(lines):
        if not line or _exempt(line, allowlist):
            continue
        folded = _even(_fold(line))
        out.extend(Hit(i, conf, value) for conf, value, key in needles if key in folded)
    out.extend(_wrapped_hits(lines, needles, allowlist))
    out.sort(key=lambda hit: (hit.index, hit.value))
    return out


def match_lines(lines, needles, allowlist=()):
    """[Hit] for every place one of `needles` ([(confidence, value)]) occurs, by the matching rule
    in this module's header, in line order and then value order. A Hit is the tuple (index,
    confidence, value). A wrapped entry's Hit is the same tuple, `index` the first line it spans,
    with the last one in `.last`; evidence_digest takes the Hit and digests every line of it.

    An allowlisted substring exempts each line that holds it, and a wrapped entry when one of its
    lines holds it or when the lines do once they are joined and evenly spaced.

    One check of the whole text comes first and settles the common case: when no value occurs
    anywhere, the answer is [] and no line is read on its own. The check drops every line break
    and quote marker, so it can say a value may occur and be wrong, never the reverse."""
    def flat(text):
        return _even(_fold(text.replace(">", " ")))

    whole = flat("\n".join(lines))
    live = [(conf, value, _even(_fold(value))) for conf, value in needles
            if _even(value) and flat(value) in whole]
    if not live:
        return []
    live.sort(key=lambda n: n[1])
    return _match_each_line(lines, live, allowlist)


_WORD = re.compile(r"[^\W_]")                         # a letter or a digit
_DOMAIN = re.compile(r"[^\W_]\.[^\W_]")
# What stands between two words: in a name, in a name read for an entry that keeps its dots, and
# in a text.
_NAME_GAP, _DOMAIN_GAP, _TEXT_GAP = (re.compile(p) for p in (r"[-_.\s]+", r"[-_\s]+", r"\s+"))


def _name_gap(value):
    """The gap an entry is looked for with in a name: one with a dot between two letters or
    digits, such as a domain, keeps its dots."""
    return _DOMAIN_GAP if _DOMAIN.search(_composed(value)) else _NAME_GAP


def _name_words(text, gap=None):
    """A file or folder name, or an entry, as words: with `gap`, or as an entry is looked for in a
    name. Composed, because a file system can hold an accented letter as a letter and an accent."""
    return (gap or _name_gap(text)).sub(" ", _composed(text)).strip()


def match_name(path, needles, allowlist=()):
    """[Hit] for every name in `path`, the path of a file or a folder relative to where the caller
    looks, that carries one of `needles` ([(confidence, value)]), by the rule in this module's
    header, in the order of the names and then of the values. `index` is the name's place in the
    path, 0 for the first, and the value is the entry's own. An allowlisted substring exempts a
    name that holds it, as the name is written or as words. The matching itself is match_lines',
    so a name and a text can only agree.

    evidence_digest is not for these: the path is the protected text."""
    names = ["" if _exempt(name, allowlist) else name for name in path.split("/")]
    out = []
    for gap in (_NAME_GAP, _DOMAIN_GAP):
        values = {}
        for conf, value in needles:
            if _name_gap(value) is gap:
                values.setdefault((conf, _name_words(value, gap)), []).append(value)
        # A blank line after each name keeps an entry from being read across two.
        lines = [line for name in names for line in (_name_words(name, gap), "")] if values else []
        out.extend(Hit(hit.index // 2, hit.confidence, value)
                   for hit in match_lines(lines, list(values), allowlist)
                   for value in values[hit.confidence, hit.value])
    return sorted(out, key=lambda hit: (hit.index, hit.value))


def _first(rows):
    """The (confidence, digest) that decides: the first high one anywhere, else the first fuzzy
    one. None when nothing hit."""
    return next((row for conf in (HIGH, FUZZY) for row in rows if row[0] == conf), None)


def _digest(text):
    return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()[:16]


def evidence_digest(lines, hit):
    """What a log row records for a hit: a digest of its line, left-trimmed and cut to its first
    80 characters. The lines of a wrapped entry are joined by one space first. Never the text."""
    return _digest(" ".join(lines[hit.index:hit.last + 1]).lstrip(_ASCII_WS)[:80])


# --------------------------------------------------------------------------- #
# The filing evaluation: a tracker's bound organization and the text to be filed there.
# --------------------------------------------------------------------------- #

ALLOW, ALWAYS, DIAL = "allow", "always", "dial"
NONE = "-"
_SEG_CROSS, _SEG_DIAL, _SEG_UNPLACED = "SEG-005", "SEG-006", "SEG-007"
_SEG_PUBLIC, _SEG_NOT_SCANNED, _SEG_INACTIVE = "SEG-004", "SEG-003", "SEG-008"


def _filing_placement(binding, *, root, named, candidates):
    """("none", None) with zero or one organization, the signals agreeing; ("inactive", its state)
    when the binding's organization is closed or archived; ("bound", head); or ("unplaceable",
    reason). `named` is the set of organizations the list's headers name."""
    if candidates == "unknown":
        return "unplaceable", "resolver-unavailable"
    try:
        r = _org_value(binding, root)
    except ResolverUnavailable:
        return "unplaceable", "resolver-unavailable"
    if r is None:
        # The record set cannot be read, so the binding was never judged.
        return "unplaceable", "count-disagreement"
    if r.organization_count <= 1:
        # A sign that disagrees says the count is unknown, not one.
        if not _count_agrees(candidates, named, root):
            return "unplaceable", "count-disagreement"
        return "none", None
    if r.cls == "resolved" and r.lifecycle_state in ("closed", "archived"):
        return "inactive", r.lifecycle_state
    if r.cls == "resolved" and r.organization_id:
        return ("bound", r.organization_id) if named else ("unplaceable", "list-untagged")
    if not binding:
        return "unplaceable", "binding-absent"
    if (r.cls, r.reason) == ("unreadable", "neutral"):
        return "unplaceable", "binding-neutral"
    return "unplaceable", "binding-unresolvable"


def evaluate_filing(content, binding, *, root, needles, allowlist, candidates=None):
    """The verdict row for `content` filed to a tracker bound to `binding`. A closed or an archived
    organization's tracker takes no filing, so nothing is scanned for it. A hit is reported
    before a placement failure, and a high hit before an earlier fuzzy one."""
    listed, cause = _list_state(needles)
    state, detail = _filing_placement(binding, root=root, named=listed.named,
                                      candidates=candidates)
    if state == "none":
        return ALLOW, NONE, "none", NONE, NONE
    if state == "inactive":
        return ALWAYS, _SEG_INACTIVE, "closed-org", detail, NONE
    lines = content.split("\n")
    head = detail if state == "bound" else None
    hits = match_lines(lines, scan_set(listed.entries, head, root=root),
                       read_allowlist(allowlist))
    hit = _first([(h.confidence, evidence_digest(lines, h)) for h in hits])
    if hit is not None:
        conf, digest = hit
        if state == "unplaceable":
            return DIAL, _SEG_DIAL, "unplaceable", conf, digest
        if conf == HIGH:
            return ALWAYS, _SEG_CROSS, "cross-high", conf, digest
        return DIAL, _SEG_DIAL, "cross-fuzzy", conf, digest
    if state == "unplaceable":
        return DIAL, _SEG_UNPLACED, "unplaceable", detail, NONE
    if cause is not None:
        return DIAL, _SEG_UNPLACED, "unplaceable", cause, NONE
    return ALLOW, NONE, "bound", NONE, NONE


def evaluate_public(content, *, needles, allowlist):
    """The verdict row for `content` filed to a public tracker. Every entry of the list counts there,
    whatever it is tagged with. An install with no list has no entry; a list that is there and
    cannot be read is a scan that did not run."""
    try:
        entries = read_list(needles).entries
    except NeedleListAbsent:
        entries = []
    except NeedleListError as exc:
        return DIAL, _SEG_NOT_SCANNED, "not-scanned", exc.args[0], NONE
    lines = content.split("\n")
    values = list(dict.fromkeys((HIGH, value) for _org, _conf, value in entries))
    hits = match_lines(lines, values, read_allowlist(allowlist))
    if hits:
        return ALWAYS, _SEG_PUBLIC, "localized", NONE, evidence_digest(lines, hits[0])
    return ALLOW, NONE, "public", NONE, NONE


# --------------------------------------------------------------------------- #
# The write evaluation, part 1: the text before and after.
# --------------------------------------------------------------------------- #

def _replace(text, old, new, every):
    if old == "":
        # The tools take an empty old text only to fill a file that is missing or empty.
        if text:
            raise ReconstructError("empty-old-text")
        return new
    if old not in text:
        raise ReconstructError("old-text-absent")
    return text.replace(old, new) if every else text.replace(old, new, 1)


def _text_field(tool_input, name):
    value = tool_input.get(name)
    if not isinstance(value, str):
        raise ReconstructError(name)
    return value


def _edits(tool, tool_input):
    """[(old text, new text, replace every occurrence)] of an Edit or a MultiEdit."""
    rows = [tool_input] if tool == "Edit" else tool_input.get("edits")
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ReconstructError("edits")
    return [(_text_field(r, "old_string"), _text_field(r, "new_string"),
             r.get("replace_all") in (True, "true")) for r in rows]


def post_edit_text(tool, tool_input, current):
    """The text the file holds after the write, given what it holds now (None: no file). For a
    NotebookEdit, the text of the cell it writes. Raises ReconstructError when the input does
    not apply to the current text."""
    if tool == "Write":
        return _text_field(tool_input, "content")
    if tool == "NotebookEdit":
        if tool_input.get("edit_mode") == "delete":
            return ""
        return _text_field(tool_input, "new_source")
    if tool not in ("Edit", "MultiEdit"):
        raise ReconstructError("tool")
    text = current or ""
    for old, new, every in _edits(tool, tool_input):
        text = _replace(text, old, new, every)
    return text


def _cell_text(tool_input, current):
    """The text of the notebook cell a NotebookEdit replaces; "" for an insert, or when no such
    cell can be read, in which case everything it writes counts as introduced."""
    if tool_input.get("edit_mode") == "insert" or not current:
        return ""
    try:
        cells = json.loads(current)["cells"]
        cell = next(c for c in cells if c.get("id") == tool_input.get("cell_id"))
        source = cell["source"]
        return "".join(source) if isinstance(source, list) else str(source)
    except (ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return ""


def created_names(dest, *, root, workspace_root):
    """The names a write to `dest` creates, as one relative path: the first name that does not
    exist yet and all below it; "" when the file exists. The projects folder, the workspace and
    what stands above them are never in it. A destination outside both has no such base, and
    there only what does not exist is left as well."""
    res = _resolver()
    path = res._normalize(dest)
    first = 1
    for base in (res._normalize(workspace_root), res._normalize(root)):
        if res._contains(base, path, res._case_insensitive(base)):
            first = len(base.parts)
    for i in range(first, len(path.parts)):
        if not os.path.lexists(Path(*path.parts[:i + 1])):
            return "/".join(path.parts[i:])
    return ""


def introduced_hits(before, after, needles, allowlist):
    """[(confidence, digest)] of each hit in `after` that the write introduces, in order. The
    lines of a hit are new together when they stand in `after` more often than in `before`: each
    time they stood there before accounts for one time after."""
    lines, old = after.split("\n"), before.split("\n")
    hits = match_lines(lines, needles, allowlist)
    if not hits:
        return []
    new = Counter(lines) - Counter(old)
    held = Counter((h.value, tuple(old[h.index:h.last + 1]))
                   for h in match_lines(old, needles, allowlist))
    out = []
    for hit in hits:
        span = tuple(lines[hit.index:hit.last + 1])
        if held[hit.value, span] > 0:
            held[hit.value, span] -= 1
        elif any(line in new for line in span):
            out.append((hit.confidence, evidence_digest(lines, hit)))
    return out


# --------------------------------------------------------------------------- #
# The write evaluation, part 2: the fields that place a record.
# --------------------------------------------------------------------------- #

def _scalars(text):
    """(top-level frontmatter keys, status) of a text, by the resolver's own payload reader."""
    return _resolver()._scalars_from_text(text or "")


def key_value(text):
    """A record's `owner_org_id` as the platform's one frontmatter reader gives it, quotes
    stripped. "" when the key is absent, empty, or in no frontmatter block."""
    return (_scalars(text)[0].get(_resolver().OWNER_KEY) or "").strip()


def _is_org_record(text):
    """The text is an Organization record or a damaged one, by the composer's own test."""
    return _resolver()._composer().organization_text_defect(*_scalars(text), text or "") is not None


def _frontmatter_block(text):
    """(what stands before the frontmatter, its lines). A blank line put before the opening
    fence takes the record away from every reader, so it is a change of the frontmatter."""
    res, text = _resolver(), text or ""
    rest = text.lstrip(res._composer().FRONTMATTER_LEAD)
    end = res.frontmatter_end(text=rest)
    return (text[:len(text) - len(rest)],
            [] if end is None else res.frontmatter_lines(text=rest)[1:end])


def org_record_change(dest, post_text):
    """(changed, create): whether the write changes the frontmatter of an Organization record, a
    damaged one included, or of a file that becomes or stops being one, and whether it creates
    the file. The question is asked of the record, never of the words in the tool input, so an
    edit that names only a list item is seen. The caller decides whether `dest` is where a
    record can live."""
    current = _read_text(dest)
    before = current or ""
    if not (_is_org_record(before) or _is_org_record(post_text)):
        return False, False
    return _frontmatter_block(before) != _frontmatter_block(post_text), current is None


def project_move(dest, post_text, *, root, workspace_root):
    """(moved, cause): whether the write changes the `portfolio_id` of an existing project's
    own PROJECT.md so that the project's organization changes. Both states are judged from the
    record's own scalars by the resolver's rule for a project, so clearing the key, or naming a
    portfolio that does not exist, is a move when the answer differs. A change that leaves the
    organization as it was is not one, and neither is a new PROJECT.md."""
    res = _resolver()
    r, _ws = res._roots(root, workspace_root)
    path = res._normalize(dest)
    cp = res._composer()
    orgs, heads, count, _notices = res._organizations(cp, r)
    if count < 2 or not path.is_file():
        return False, NONE
    project = cp.project_organization(path, r, {}, orgs, heads)[2]
    if not res._is_project_record(project, path, res._case_insensitive(r)):
        return False, NONE
    before, after = _scalars(_read_text(path))[0], _scalars(post_text)[0]
    if (before.get("portfolio_id") or "").strip() == (after.get("portfolio_id") or "").strip():
        return False, NONE
    try:
        records = cp.discover_portfolio_records(r)
    except cp.PortfolioScopeError:
        raise res.ResolverConfigError("portfolio-scope")
    ctx = {"orgs": orgs, "heads": heads, "records": records,
           "pkeys": cp.portfolio_owner_keys(r, records)}
    moved = res._project_row(cp, before, ctx) != res._project_row(cp, after, ctx)
    return moved, "project-move" if moved else NONE


# --------------------------------------------------------------------------- #
# The write evaluation, part 3: the destination's picture.
# --------------------------------------------------------------------------- #

# cls: a VERDICT_TABLE value, or "error". reason and cause are the log tokens of the row the
# destination gets when nothing hit (`cause` alone separates the unassigned cases). org_count is
# the resolver's, or None when it gave none.
Picture = namedtuple("Picture", "cls head lifecycle reason cause org_count")


def _destination_class(dest, root, workspace_root):
    """("ops" | "ws" | "out", path under the projects root or None): under the projects root,
    elsewhere in the workspace, or outside it. Symlinks and on-disk case are resolved first."""
    res = _resolver()
    path, r, ws = (res._normalize(p) for p in (dest, root, workspace_root))
    ci = res._case_insensitive(ws)
    if res._contains(r, path, ci):
        return "ops", "/".join(path.parts[len(r.parts):])
    return ("ws" if res._contains(ws, path, ci) else "out"), None


def _create_cause(res, answer, rel, payload_text):
    """What an unkeyed new record is: in a shared destination, in a container that has no key,
    or of a type whose anchor the resolver cannot follow from the record alone."""
    if answer.reason in ("anchor-not-located", "inherited-reference"):
        return UNPLACEABLE, answer.reason
    if answer.rung in ("destination-frontmatter", "payload-frontmatter") and rel is not None:
        scalars, status = _scalars(payload_text)
        if (res.OWNERSHIP_CLASSES.get((scalars.get("entity_type") or "").strip()) == "keyed"
                or res._composer().shared_record_class(rel, scalars, status) == "shared-page"):
            return UNASSIGNED, "shared-create"
    return UNASSIGNED, "project-create"


def picture(dest, *, root, workspace_root, payload_text):
    """The Picture of `dest`: the resolver's answer, and the reason and cause a log row gives
    for it. `payload_text` is what the write leaves there, or None for a file at rest. An error
    the resolver declares, or any failure inside it, is class "error"; a resolver that cannot
    be loaded raises ResolverUnavailable."""
    res = _resolver()
    try:
        kind, rel = _destination_class(dest, root, workspace_root)
        a = res.resolve_path(dest, root=root, workspace_root=workspace_root,
                             payload_text=payload_text)
        cls = VERDICT_TABLE.get((a.cls, a.reason), VERDICT_TABLE.get((a.cls, None), ERROR))
        reason, cause = NONE, NONE
        if cls == PLACED:
            if a.lifecycle_state in ("closed", "archived"):
                reason, cause = "closed-org", a.lifecycle_state
        elif cls == NEUTRAL_PLACE:
            reason = "neutral"
            if kind == "out":
                reason, cause = UNPLACEABLE, "outside-root"
            elif rel == "_config/CORRECTIONS.md":
                cause = "program-corrections"
        elif cls == UNASSIGNED:
            if res._normalize(dest).exists():
                reason, cause = UNASSIGNED, "existing"
            else:
                reason, cause = _create_cause(res, a, rel, payload_text)
        elif cls == KEY_DIFFERS:
            reason, cause = "key-edit", "change"
        elif cls == UNPLACEABLE:
            reason, cause = UNPLACEABLE, ("unreadable-neutral" if a.reason == "neutral"
                                          else a.reason)
        elif cls == ERROR:
            reason, cause = UNPLACEABLE, ERROR
        return Picture(cls, a.organization_id, a.lifecycle_state, reason, cause,
                       a.organization_count)
    except Exception:                                 # noqa: BLE001 - every failure is "error"
        return Picture(ERROR, None, None, UNPLACEABLE, ERROR, None)


# --------------------------------------------------------------------------- #
# The write evaluation, part 4: the rules, first match wins.
# --------------------------------------------------------------------------- #

_TIER = {"001": ALWAYS, "002": ALWAYS, "003": ALWAYS, "004": DIAL, "005": DIAL, "006": DIAL,
         "007": DIAL, "008": ALWAYS, "009": ALWAYS, "010": ALWAYS}


def _read_text(path):
    """The file's text, or None when there is no file."""
    try:
        return Path(path).read_bytes().decode("utf-8", "surrogateescape")
    except (FileNotFoundError, NotADirectoryError):
        return None


def _after(tool, tool_input, current):
    """(before, after, texts a fallback scans). `after` is None when the write could not be
    reconstructed; the third item is then every new text the input carries, each one scanned on
    its own and all of it treated as introduced. A file with CRLF line ends is also tried with
    LF ones, as the tools do."""
    if tool == "NotebookEdit":
        return _cell_text(tool_input, current), post_edit_text(tool, tool_input, current), []
    for text in dict.fromkeys((current or "", (current or "").replace("\r\n", "\n"))):
        try:
            return text, post_edit_text(tool, tool_input, text), []
        except ReconstructError:
            pass
    return current or "", None, [new for _old, new, _every in _edits(tool, tool_input)]


def _names(tool_input, word):
    return word in json.dumps(tool_input, ensure_ascii=False)


def evaluate_write(tool, tool_input, dest, *, root, workspace_root, needles, allowlist,
                   candidates=None):
    """The verdict row for one Write-family call. `candidates` is the caller's own count of
    Organization records, "unknown" when it could not count, or None when it did not."""
    listed, list_error = _list_state(needles)

    def row(rule, reason, cause, digest=None):
        """Without a digest of its own a row gets the destination's, unless its path holds an
        entry or the list cannot say that it does not."""
        if digest is None:
            entries = [(conf, value) for _org, conf, value in listed.entries]
            digest = (NONE if not entries or match_name(str(dest), entries)
                      else _digest(str(dest)))
        return _TIER[rule], rule, reason, cause, digest

    def allow(reason):
        return ALLOW, NONE, reason, NONE, NONE

    try:
        res = _resolver()
        kind, rel = _destination_class(dest, root, workspace_root)
        current = _read_text(dest)
        before, after, fallback = _after(tool, tool_input, current)
        record = kind == "ops" and tool != "NotebookEdit"
        # At most one organization, when nothing else shows another.
        at_most_one = candidates in (0, 1) and not several_organizations(root, listed.named)

        # The owner key: added, changed or cleared by anything but the migration harness.
        if record and not (at_most_one and candidates == 0):
            if after is None:
                if _names(tool_input, res.OWNER_KEY):
                    return row("001", "key-edit", "change")
            else:
                old, new = key_value(before), key_value(after)
                if old != new:
                    return row("001", "key-edit",
                               "add" if not old else "clear" if not new else "change")

        # An Organization record, where the composer reads one.
        parts = rel.split("/") if rel is not None else []
        if (record and len(parts) in (2, 3) and parts[0].lower() == "_config"
                and parts[-1].lower().endswith(".md")):
            if after is None:
                changed = _is_org_record(before) or _is_org_record("\n".join(fallback))
                create = False
            else:
                changed, create = org_record_change(dest, after)
            if changed:
                return row("009", "org-record", "create" if create else "change")

        if at_most_one:
            return allow("one-organization")

        # A project's own record, moved to a portfolio of another organization.
        if record and parts[-1:] == ["PROJECT.md"]:
            try:
                if after is None:
                    moved = current is not None and _names(tool_input, "portfolio_id")
                else:
                    moved = project_move(dest, after, root=root, workspace_root=workspace_root)[0]
            except (res.ResolverConfigError, res.ResolverPathError):
                moved = False                         # the picture below reports it as an error
            if moved:
                return row("010", "project-move", NONE)
    except ResolverUnavailable:
        return row("007", UNPLACEABLE, "resolver-unavailable")

    pic = picture(dest, root=root, workspace_root=workspace_root,
                  payload_text=after if record else None)
    if pic.cls == LEAK_RISK:
        return allow(LEAK_RISK)
    if pic.org_count is not None and pic.org_count <= 1:
        if _count_agrees(candidates, listed.named, root):
            return allow("one-organization")
        # The resolver counts at most one, and the caller's count or an id shown says otherwise.
        pic = Picture(ERROR, None, None, UNPLACEABLE, "count-disagreement", pic.org_count)
    if pic.cls == KEY_DIFFERS:
        return row("001", pic.reason, pic.cause)
    if pic.reason == "closed-org":
        return row("002", pic.reason, pic.cause)
    if pic.cause == "shared-create":
        return row("008", pic.reason, pic.cause)

    placed = pic.cls == PLACED
    if pic.cls == ERROR:
        # Which tags are one organization is unknown, so no value can be called shared.
        values = [(conf, value) for org, conf, value in listed.entries if org != NEUTRAL]
    else:
        values = scan_set(listed.entries, pic.head if placed else None, root=root)
    exempt = read_allowlist(allowlist)
    texts = [(before, after)] if after is not None else [("", new) for new in fallback]
    hit = _first([row for old, new in texts for row in introduced_hits(old, new, values, exempt)]
                 + [(h.confidence, NONE) for h in match_name(
                     created_names(dest, root=root, workspace_root=workspace_root),
                     values, exempt)])
    if hit is not None:
        conf, digest = hit
        if placed:
            return (row("003", "cross-high", NONE, digest) if conf == HIGH
                    else row("004", "cross-fuzzy", NONE, digest))
        cause = "create" if pic.cause == "project-create" else pic.cause
        return row("005", pic.reason, cause, digest)
    # Nothing was found. That settles a write outside the workspace, where no organization owns a
    # file, when the list could be used. Inside it, the owner has to be known as well.
    if kind == "ops" and pic.cls == UNASSIGNED and pic.reason == UNASSIGNED:
        return row("006", pic.reason, pic.cause)
    if kind != "out" and pic.reason == UNPLACEABLE:
        return row("007", pic.reason, pic.cause)
    if list_error is not None:
        return row("007", UNPLACEABLE, list_error)
    return allow(pic.cls)


# --------------------------------------------------------------------------- #
# Command line.
# --------------------------------------------------------------------------- #

def _candidates(text):
    if text == "unknown":
        return text
    if text.isdigit():
        return int(text)
    raise argparse.ArgumentTypeError("a count, or the word unknown")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="org-scan.py", add_help=True)
    sub = ap.add_subparsers(dest="command", required=True)
    write, filing, public = (sub.add_parser(name) for name in ("write", "filing", "public"))
    for p in (write, filing, public):
        p.add_argument("--needles", required=True)
        p.add_argument("--allowlist", required=True)
    for p in (write, filing):
        p.add_argument("--root", required=True)
        p.add_argument("--workspace-root", required=True)
        p.add_argument("--candidates", type=_candidates, default=None)
    write.add_argument("--tool", required=True,
                       choices=("Write", "Edit", "MultiEdit", "NotebookEdit"))
    write.add_argument("--destination", required=True)
    filing.add_argument("--binding", required=True)
    args = ap.parse_args(argv)
    text = sys.stdin.buffer.read().decode("utf-8", "surrogateescape")
    if args.command == "write":
        row = evaluate_write(args.tool, json.loads(text), args.destination, root=args.root,
                             workspace_root=args.workspace_root, needles=args.needles,
                             allowlist=args.allowlist, candidates=args.candidates)
    elif args.command == "public":
        row = evaluate_public(text, needles=args.needles, allowlist=args.allowlist)
    else:
        row = evaluate_filing(text, args.binding, root=args.root, needles=args.needles,
                              allowlist=args.allowlist, candidates=args.candidates)
    if len(row) != 5 or not all(isinstance(f, str) and f and "\t" not in f for f in row):
        return 1
    print("\t".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
