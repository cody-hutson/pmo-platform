#!/usr/bin/env python3
"""org-scan.py: the one organization-scan core the PreToolUse guards share.

It answers one question for its callers: does this text carry another organization's entry,
given the organization that owns the place the text is going to? The rules it applies are the
protection list's own (one organization and one confidence per tagged block) and the shared
value rule: a value two organizations both hold, or one that overlaps an entry of the
destination's own organization, is not a cross-organization finding.

Callers:
  - block-scope-segregation.sh, for a filing to a scope:private tracker (`filing`).
It is reached through core/hooks/lib/org-scan.sh, which forks it once per evaluated call.

Placement is never decided here. resolve-path-organization.py, loaded by path from this file's
own folder, owns every organization answer; this module only reads what it returns.

  org-scan.py filing --root <projects-root> --workspace-root <ws> --needles <list>
                     --allowlist <file> --binding <value> [--candidates <n>|unknown]
                                                       (stdin: the text to be filed)

`--candidates` is the caller's own count of Organization records, taken without the resolver.
It is compared with the resolver's count; a disagreement is a not-evaluated case. Left out, the
resolver's count stands alone.

Output: exactly one line of five tab-separated fields, none of them empty (`-` stands for
nothing): verdict, rule, reason, cause, digest. Exit 0 on any verdict. A non-zero exit, or no
line, is a module failure, and the caller fails closed on its own dial. No field ever holds an
organization id, an entry's value or a path.

Verdicts: `allow`, `always` (refused whatever the dial says) and `dial` (the caller's mode file
decides).

It has no --self-test: core/deploy/tests/test_generate_protection_needles.py and the guards'
own suites run it.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
RESOLVER_FILE = "resolve-path-organization.py"

# The tagged list's block header: a whole line. The generator that writes the list and the
# deploy check that reads it carry the same pattern; the parity suite holds the three equal.
HEADER_RE = r"^# protection: organization=([a-z0-9][a-z0-9-]*) confidence=(high|fuzzy)$"
_HEADER = re.compile(HEADER_RE)
_HEADER_LIKE = "# protection:"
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

def _read_list(path):
    """([(organization, confidence, value)], {non-neutral organizations the headers name}).
    An entry before any header, or after a `# protection:` line that fails the grammar, is
    neutral. The `generated` marker line is not required: a header is judged on its own."""
    p = Path(path) if path else None
    if p is None or not p.is_file():
        raise NeedleListAbsent("list-absent")
    try:
        text = p.read_bytes().decode("utf-8", "surrogateescape")
    except OSError:
        raise NeedleListError("list-unreadable")
    entries, named, org, conf = [], set(), NEUTRAL, HIGH
    for line in text.split("\n"):
        if line.startswith(_HEADER_LIKE):
            m = _HEADER.match(line)
            org, conf = (m.group(1), m.group(2)) if m else (NEUTRAL, HIGH)
            if org != NEUTRAL:
                named.add(org)
            continue
        if not _SKIP.match(line):
            entries.append((org, conf, line))
    return entries, named


def tagged_entries(path):
    """[(organization, confidence, value)], every entry of the list in file order. Raises
    NeedleListAbsent, NeedleListUntagged, or NeedleListError for any other read failure."""
    entries, named = _read_list(path)
    if not named:
        raise NeedleListUntagged("list-untagged")
    return entries


def _heads(entries, root):
    """{organization tag: chain head}. A tag the resolver cannot resolve stands for itself, so
    it still counts as an organization."""
    out = {}
    for org in {e[0] for e in entries} - {NEUTRAL}:
        try:
            r = _org_value(org, root)
        except ResolverUnavailable:
            r = None
        out[org] = r.organization_id if (r is not None and r.cls == "resolved"
                                         and r.organization_id) else org
    return out


def scan_set(entries, head, *, root):
    """[(confidence, value)] a scan checks for a destination owned by `head`: every entry whose
    organization is neither `head` nor neutral, less the shared values. A value is shared when
    it appears under two or more distinct organizations, or, with a head, when it contains or
    is contained in one of the head's own entries. An empty head is the every-organization scan.

    The comparison folds ASCII letters only, so two values that differ by the case of an
    accented letter are two values here, and both are scanned for."""
    heads = _heads(entries, root)
    rows, owners = [], {}
    for org, conf, value in entries:
        owner = heads.get(org, NEUTRAL) if org != NEUTRAL else NEUTRAL
        key = value.translate(_ASCII_LOWER)
        rows.append((owner, conf, value, key))
        if owner != NEUTRAL:
            owners.setdefault(key, set()).add(owner)
    own = [r[3] for r in rows if head and r[0] == head]
    return [(conf, value) for owner, conf, value, key in rows
            if owner != NEUTRAL and not (head and owner == head)
            and len(owners[key]) < 2
            and not any(key in k or k in key for k in own)]


# --------------------------------------------------------------------------- #
# Matching.
# --------------------------------------------------------------------------- #

def _fold(text):
    """The one case fold every match uses: str.lower(), with the Greek final sigma made the
    ordinary one. That letter is the only one lower() maps by its neighbours, so with it settled
    folding a whole text and folding each of its lines give the same characters."""
    return text.lower().replace("\u03c2", "\u03c3")


def read_allowlist(path):
    """The false-positive entries, each a case-sensitive substring that exempts a whole line.
    Read as the guards' own shell loop reads them: a blank or `#` line is not an entry, and
    neither is a last line with no newline. A file that cannot be read exempts nothing."""
    try:
        text = Path(path).read_bytes().decode("utf-8", "surrogateescape") if path else ""
    except OSError:
        return []
    return [e for e in text.split("\n")[:-1] if e and not e.startswith("#")]


def _match_each_line(lines, needles, allowlist):
    """match_lines' second half: `needles` is [(confidence, value, folded value)]."""
    out = []
    for i, line in enumerate(lines):
        if not line or any(a in line for a in allowlist):
            continue
        folded = _fold(line)
        out.extend((i, conf, value) for conf, value, key in needles if key in folded)
    return out


def match_lines(lines, needles, allowlist=()):
    """[(line index, confidence, value)] for every line that carries one of `needles`
    ([(confidence, value)]) and no allowlisted substring, in line order and then value order.

    One check of the whole text comes first and settles the common case: when no value occurs
    anywhere, the answer is [] and no line is read on its own. No value holds a newline, so a
    value occurs in the joined text exactly when it occurs in one of its lines."""
    whole = _fold("\n".join(lines))
    live = [(conf, value, key) for conf, value, key in
            ((c, v, _fold(v)) for c, v in needles if v) if key in whole]
    if not live:
        return []
    live.sort(key=lambda n: n[1])
    return _match_each_line(lines, live, allowlist)


def _first_hit(hits):
    """(confidence, line index) of the hit that decides: the first high one anywhere, else the
    first fuzzy one. None when nothing hit."""
    for conf in (HIGH, FUZZY):
        for i, c, _v in hits:
            if c == conf:
                return conf, i
    return None


def _digest(text):
    return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()[:16]


def evidence_digest(line):
    """What a log row records for a hit: a digest of the line, left-trimmed and cut to its
    first 80 characters. Never the line."""
    return _digest(line.lstrip(_ASCII_WS)[:80])


# --------------------------------------------------------------------------- #
# The filing evaluation: a tracker's bound organization and the text to be filed there.
# --------------------------------------------------------------------------- #

ALLOW, ALWAYS, DIAL = "allow", "always", "dial"
NONE = "-"
_SEG_CROSS, _SEG_DIAL, _SEG_UNPLACED = "SEG-005", "SEG-006", "SEG-007"


def _filing_placement(binding, *, root, named, candidates):
    """("none", None) with zero or one organization, the signals agreeing; ("bound", head); or
    ("unplaceable", reason). `named` is the set of organizations the list's headers name."""
    if candidates == "unknown":
        return "unplaceable", "resolver-unavailable"
    try:
        r = _org_value(binding, root)
    except ResolverUnavailable:
        return "unplaceable", "resolver-unavailable"
    if r is None:
        return "unplaceable", "binding-unresolvable" if binding else "binding-absent"
    if r.organization_count <= 1:
        # Either cheap signal at two or more says the count is unknown, not one.
        if (candidates or 0) >= 2 or len(named) >= 2:
            return "unplaceable", "count-disagreement"
        return "none", None
    if r.cls == "resolved" and r.organization_id:
        return ("bound", r.organization_id) if named else ("unplaceable", "list-untagged")
    if not binding:
        return "unplaceable", "binding-absent"
    if (r.cls, r.reason) == ("unreadable", "neutral"):
        return "unplaceable", "binding-neutral"
    return "unplaceable", "binding-unresolvable"


def evaluate_filing(content, binding, *, root, needles, allowlist, candidates=None):
    """The verdict row for `content` filed to a tracker bound to `binding`. A hit is reported
    before a placement failure, and a high hit before an earlier fuzzy one."""
    try:
        entries, named = _read_list(needles)
    except NeedleListError:
        entries, named = [], set()
    state, detail = _filing_placement(binding, root=root, named=named, candidates=candidates)
    if state == "none":
        return ALLOW, NONE, "none", NONE, NONE
    lines = content.split("\n")
    head = detail if state == "bound" else None
    hit = _first_hit(match_lines(lines, scan_set(entries, head, root=root),
                                 read_allowlist(allowlist)))
    if hit is not None:
        conf, digest = hit[0], evidence_digest(lines[hit[1]])
        if state == "unplaceable":
            return DIAL, _SEG_DIAL, "unplaceable", conf, digest
        if conf == HIGH:
            return ALWAYS, _SEG_CROSS, "cross-high", conf, digest
        return DIAL, _SEG_DIAL, "cross-fuzzy", conf, digest
    if state == "unplaceable":
        return DIAL, _SEG_UNPLACED, "unplaceable", detail, NONE
    return ALLOW, NONE, "bound", NONE, NONE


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
    filing = sub.add_parser("filing")
    for p in (filing,):
        p.add_argument("--root", required=True)
        p.add_argument("--workspace-root", required=True)
        p.add_argument("--needles", required=True)
        p.add_argument("--allowlist", required=True)
        p.add_argument("--candidates", type=_candidates, default=None)
    filing.add_argument("--binding", required=True)
    args = ap.parse_args(argv)
    text = sys.stdin.buffer.read().decode("utf-8", "surrogateescape")
    row = evaluate_filing(text, args.binding, root=args.root, needles=args.needles,
                          allowlist=args.allowlist, candidates=args.candidates)
    if len(row) != 5 or not all(isinstance(f, str) and f and "\t" not in f for f in row):
        return 1
    print("\t".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
