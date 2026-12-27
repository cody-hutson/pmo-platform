#!/usr/bin/env python3
# selftest-runner: macos
"""add-organization.py — the add-organization tool: adds an organization to a
projects folder from a spec the operator writes, in one verified run of the
migration harness.

AUTHORITY. The tool is the creator the entity model's § 6 and the entity schema's
§ 5 name for two records, and only these two (protocol § 3.9, the create row):
  * the Organization record, at _config/<organization_id>.md; and
  * the operator's own Person in each organization, at
    _pmo/people/<person_id>.md (ADR-245 Decision item 5: one operator Person per
    organization, never linked; every other Person is created as before).
It writes neither itself. Each create is a declared create on the harness Plan,
and every other write is a harness Change: the owner key as an `owner-key`
Change (lifecycle matrix CW-7), and an initiative's sponsor as an
`initiative-sponsor` act (CW-9). The tool writes no owner key line, no sponsor
line and no file: one plan digest gates the creates and the changes together, and
the harness's journal, verify and rollback cover the whole run.

It has no walker and no chain-head rule of its own. Records are found by
stamp-node-frontmatter.py's iter_corpus_files() (markdown only, as the
composer's walk reads them) and classed by the harness's eligible(). Chain heads
come from the harness's chain_head(), which delegates to the composer's
organization_heads(). Owner keys are judged by the composer's
owner_key_disposition(), and Portfolio keys are reduced as its
portfolio_owner_keys() reduces them, over each key as it reads after the plan.
All three files are loaded by path, and so are the two organization resolvers, which
say whose file a line would name.

WHAT IT NAMES, AND WHAT IT LEAVES AS IT IS. With two or more organizations on disk, a file of
a closed or an archived organization is counted, with that organization's id and state, and
never named, and the run writes into none: a sponsor there stays, a record with no owner key
stays without one and is no finding, and a keys entry that would change such a file is refused.
A spec that lists that organization by its id changes none of this. A file is asked about by
its path, by the Portfolio record whose folder it is in, and by its own owner key. A file whose
owner cannot be told is named, and planned as any other. A path the spec gives is repeated.

THE SPEC (JSON; never stored, and refused inside the platform repository):
  spec_version          1; any other value is refused.
  organizations[]       one object per organization, either
                          new:   organization_id, organization_name,
                                 relationship (employer | client | self),
                                 protection [{kind: name|domain|alias, value,
                                 confidence: high|fuzzy}] (at least one entry for
                                 an employer or a client), operator_person, and
                                 optionally start_date, owned_paths, policy; or
                          adopt: organization_id alone (an existing record),
                                 with operator_person only when the record's
                                 operator_person_id resolves to no Person.
  operator_person       {person_id} for an existing Person (unkeyed, or keyed to
                        the same organization), or {person_id, full_name,
                        primary_role[, email]} for a new one.
  keys                  {"<path relative to --root>": "<organization_id>" or
                        "neutral"}: the operator's mapping. A value may name a
                        superseded organization; it is written as given and
                        counts by chain head. Ignored, and reported, when the run
                        ends at one organization.
  initiative_sponsor    the text an open initiative's sponsor_external takes at
                        two or more organizations; it names the operator. Never
                        derived from a record, never defaulted.
  A text value may not be empty or padded, and may not carry '#', a double
  quote, a backslash or a line break.

RUN ORDER.
  1. Refuse a --root the harness's validate_root() refuses, then a --spec that
     in_platform_repository() places inside the platform repository (before the
     spec is read), then an invalid spec.
  2. Discover the Organization records and count organizations by chain head:
     H before, and H after with the new organizations added.
  3. Plan the creates for each new organization: the operator's Person
     (unkeyed), then the Organization record naming it.
  4. Bootstrap key: each organization's operator Person is keyed to it. In a file of one that
     has ended it stays as it is, and is refused as the Person of a new organization.
  5. Only when H after is two or more: the mapped keys, the list of records
     that would belong to no organization after the plan, and the owner keys that
     cannot be read after it.
  6. Only when H after is two or more: each open initiative's sponsor moves to
     sponsor_external, but for an initiative of an organization that has ended.
  7. The harness admits the plan, previews it and prints its digest; the preview
     is printed whole. --apply --plan <digest> applies, then verifies.
  An organization already on disk whose record names the spec's operator Person
  is in place: re-running the same spec plans nothing that is already done.

--migrate-protection (D-7). Moves an existing flat needle list's entries into their
owning Organization's `protection` through the migration harness. It never writes the
list, the roster or a Person key: generate-protection-needles.py (loaded by path)
resolves both files, --workspace-root anchoring them as it anchors the generator, and
re-creates the list afterwards. Each entry line, numbered as it stands in the file, takes
the first class that matches: owned (byte-equal to a value in some Organization's
protection) · roster (byte-equal to a value the generator places) · filtered (equal, by
ASCII case, to a roster value the generator's filters drop; listed for deletion by hand)
· refused (the value rule) · matched (equal, by ASCII case, to exactly one chain head's
organization_name, giving kind name and confidence high, or to an entry under exactly one
head, giving that entry's kind and confidence) · ambiguous (two or more heads) · unowned.
--map FILE, JSON {"map_version": 1, "lines": {"<n>": {organization, kind, confidence}}},
refused inside the platform repository before it is read, moves a matched, ambiguous or
unowned line as mapped. Each receiving head gets one org-field Change that sets its whole
protection block: its own entries, then the moved ones. The migration prints
organizations by ordinal and no value, in every mode: a receiving head is
`organization <k>`, its 1-based position among the chain heads sorted by
organization_id, in the report and in the harness's redacted preview, apply, verify and
rollback (the run's intent records the choice). A refusal names a map line and a fault;
the mode's own errors print an OS message or a class name. Exit 1 while an unowned or
ambiguous line remains, or while an employer or client head would have no entry.

EXIT: 0 clean or nothing to do · 1 findings (a harness stop; records left with
no organization or an owner key that cannot be read, at preview or after a
verified apply; a failed verify) ·
2 refused before anything is written (usage, root, spec, map, or a read the migration
needs) · 3 the harness gate
(no or stale digest, a held lock, an interrupted run).

OPERATOR ACTS. --apply and --rollback ... --apply are operator acts on a live
projects folder, and so is --migrate-protection --apply. --verify and --rollback pass
through to the harness.

Stdlib only; Python 3.9 floor. Frontmatter is read only through _frontmatter.py.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import datetime
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Optional

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
from _frontmatter import read_frontmatter  # noqa: E402

HARNESS_API = 1
PROG = "add-organization"
NEUTRAL = "neutral"
SPEC_VERSION = 1
SPEC_KEYS = ("spec_version", "organizations", "keys", "initiative_sponsor")
RELATIONSHIPS = ("employer", "client", "self")
EMPLOYER_OR_CLIENT = ("employer", "client")
PROTECTION_KINDS = ("name", "domain", "alias")
CONFIDENCES = ("high", "fuzzy")
NEW_ORG_KEYS = ("organization_id", "organization_name", "relationship", "protection",
                "operator_person", "start_date", "owned_paths", "policy")
NEW_ORG_REQUIRED = ("organization_id", "organization_name", "relationship", "operator_person")
ADOPT_KEYS = ("organization_id", "operator_person")
PERSON_KEYS = ("person_id", "full_name", "primary_role", "email")
POLICY_KEYS = ("allowed_connector_ids", "model_classes", "retention_days", "export_rule")
PERSON_DIR = "_pmo/people"
CONFIG_DIR = "_config"
PROJECT_RECORD = "PROJECT.md"

EXIT_CLEAN, EXIT_FINDINGS, EXIT_USAGE, EXIT_GATE = 0, 1, 2, 3

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


class Refusal(Exception):
    """Exit 2: the run is refused before anything is written."""


# --------------------------------------------------------------------------- #
# The modules this tool calls, each loaded once by path.
# --------------------------------------------------------------------------- #

_LOADED = {}


def _load(name: str, filename: str, folder: Path = TOOLS_DIR):
    if name not in _LOADED:
        path = folder / filename
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise Refusal(f"cannot load {filename}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(name, None)
            raise
        _LOADED[name] = module
    return _LOADED[name]


def harness():
    """migration-harness.py; refused (exit 2) unless it serves plan API version 1."""
    module = _load("_add_organization_harness", "migration-harness.py")
    if getattr(module, "API_VERSION", None) != HARNESS_API:
        raise Refusal(f"the migration harness serves plan API version "
                      f"{getattr(module, 'API_VERSION', None)!r}; this tool speaks version "
                      f"{HARNESS_API}")
    return module


def composer():
    return _load("_add_organization_compose_portfolio", "compose-portfolio.py")


def walker():
    return _load("_add_organization_stamp_node", "stamp-node-frontmatter.py")


def resolvers() -> tuple:
    """(per-run, per-path) organization resolvers, loaded only when a line could name a file
    of an organization that has ended."""
    return (_load("_add_organization_resolve_run", "resolve-run-organization.py"),
            _load("_add_organization_resolve_path", "resolve-path-organization.py"))


def generator():
    """generate-protection-needles.py, loaded lazily and only by --migrate-protection. Its
    exceptions are caught through this module object: two by-path copies carry distinct
    classes."""
    return _load("_add_organization_generator", "generate-protection-needles.py",
                 TOOLS_DIR.parent)


# --------------------------------------------------------------------------- #
# The spec.
# --------------------------------------------------------------------------- #

def _text_problem(where: str, value) -> Optional[str]:
    if not isinstance(value, str):
        return f"{where} must be text"
    if not value or value != value.strip():
        return f"{where} is empty or padded"
    if any(ch in value for ch in '#"\\'):
        return f"{where} carries '#', a double quote or a backslash"
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return f"{where} carries a line break or a control character"
    return None


def _date_problem(where: str, value) -> Optional[str]:
    if not isinstance(value, str) or not _DATE_RE.match(value):
        return f"{where} is not a YYYY-MM-DD date"
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return f"{where} is not a calendar date"
    return None


def _person_problems(where: str, person) -> list:
    if not isinstance(person, dict):
        return [f"{where} must be an object"]
    out = [f"{where}: unknown key {k!r}" for k in sorted(person) if k not in PERSON_KEYS]
    pid = person.get("person_id")
    if not isinstance(pid, str) or not _SLUG_RE.match(pid) or pid == NEUTRAL:
        out.append(f"{where}.person_id must be a kebab slug other than {NEUTRAL!r}")
    if set(person) - {"person_id"}:
        for field in ("full_name", "primary_role"):
            if field not in person:
                out.append(f"{where}: a new Person needs {field} (V-PER-01, V-PER-03); an "
                           f"existing one is named by person_id alone")
            else:
                bad = _text_problem(f"{where}.{field}", person[field])
                if bad:
                    out.append(bad)
        if "email" in person:
            bad = _text_problem(f"{where}.email", person["email"])
            if bad:
                out.append(bad)
            elif not _EMAIL_RE.match(person["email"]):
                out.append(f"{where}.email is not an address (V-PER-04)")
    return out


def _new_org_problems(where: str, org: dict) -> list:
    out = [f"{where}: unknown key {k!r}" for k in sorted(org) if k not in NEW_ORG_KEYS]
    for field in NEW_ORG_REQUIRED:
        if field not in org:
            rule = {"organization_name": "V-ORG-01", "relationship": "V-ORG-03",
                    "operator_person": "V-ORG-04"}.get(field, "V-ORG-02")
            out.append(f"{where}: a new organization needs {field} ({rule}); an existing one is "
                       f"named by organization_id alone")
    if "organization_name" in org:
        bad = _text_problem(f"{where}.organization_name", org["organization_name"])
        if bad:
            out.append(bad)
    rel = org.get("relationship")
    if "relationship" in org and rel not in RELATIONSHIPS:
        out.append(f"{where}.relationship {rel!r} is not one of {', '.join(RELATIONSHIPS)} "
                   f"(V-ORG-03)")
    protection = org.get("protection", [])
    if not isinstance(protection, list):
        out.append(f"{where}.protection must be a list")
        protection = []
    for i, entry in enumerate(protection):
        at = f"{where}.protection[{i}]"
        if not isinstance(entry, dict) or set(entry) != {"kind", "value", "confidence"}:
            out.append(f"{at} must carry exactly kind, value and confidence (V-ORG-08)")
            continue
        if entry["kind"] not in PROTECTION_KINDS:
            out.append(f"{at}.kind {entry['kind']!r} is not one of {', '.join(PROTECTION_KINDS)}")
        if entry["confidence"] not in CONFIDENCES:
            out.append(f"{at}.confidence {entry['confidence']!r} is not high or fuzzy")
        bad = _text_problem(f"{at}.value", entry["value"])
        if bad:
            out.append(bad)
    if rel in EMPLOYER_OR_CLIENT and not protection:
        out.append(f"{where}: an {rel} organization needs at least one protection entry "
                   f"(V-ORG-08)")
    if "start_date" in org:
        bad = _date_problem(f"{where}.start_date", org["start_date"])
        if bad:
            out.append(bad + " (V-ORG-06)")
    if "owned_paths" in org:
        paths = org["owned_paths"]
        if not isinstance(paths, list):
            out.append(f"{where}.owned_paths must be a list")
        else:
            for i, p in enumerate(paths):
                bad = _text_problem(f"{where}.owned_paths[{i}]", p)
                if bad:
                    out.append(bad)
                elif p.startswith("/") or ".." in p.split("/"):
                    out.append(f"{where}.owned_paths[{i}] must be workspace-relative, with no "
                               f"'..' segment (V-ORG-07)")
    if "policy" in org:
        policy = org["policy"]
        if not isinstance(policy, dict):
            out.append(f"{where}.policy must be an object")
        else:
            out += [f"{where}.policy: unknown key {k!r}" for k in sorted(policy)
                    if k not in POLICY_KEYS]
            if "retention_days" in policy:
                days = policy["retention_days"]
                if isinstance(days, bool) or not isinstance(days, int) or days < 0:
                    out.append(f"{where}.policy.retention_days must be an integer of 0 or more "
                               f"(V-ORG-09)")
            for field in ("allowed_connector_ids", "model_classes"):
                if field in policy:
                    items = policy[field]
                    if not isinstance(items, list):
                        out.append(f"{where}.policy.{field} must be a list (V-ORG-09)")
                        continue
                    for i, item in enumerate(items):
                        bad = _text_problem(f"{where}.policy.{field}[{i}]", item)
                        if bad:
                            out.append(bad)
            if "export_rule" in policy:
                bad = _text_problem(f"{where}.policy.export_rule", policy["export_rule"])
                if bad:
                    out.append(bad)
    if "operator_person" in org:
        out += _person_problems(f"{where}.operator_person", org["operator_person"])
    return out


def validate_spec(spec) -> dict:
    """The spec's shape, judged without reading the tree. Returns the spec with each
    organization marked new or adopt; raises Refusal naming every problem."""
    if not isinstance(spec, dict):
        raise Refusal("the spec must be a JSON object")
    problems = [f"unknown top-level key {k!r}" for k in sorted(spec) if k not in SPEC_KEYS]
    version = spec.get("spec_version")
    if isinstance(version, bool) or version != SPEC_VERSION:
        problems.append(f"spec_version must be {SPEC_VERSION}, not {version!r}")
    orgs = spec.get("organizations")
    entries = []
    if not isinstance(orgs, list) or not orgs:
        problems.append("organizations must be a list of one or more organizations")
        orgs = []
    seen_ids, seen_people = {}, {}
    for i, org in enumerate(orgs):
        where = f"organizations[{i}]"
        if not isinstance(org, dict):
            problems.append(f"{where} must be an object")
            continue
        oid = org.get("organization_id")
        if not isinstance(oid, str) or not _SLUG_RE.match(oid) or oid == NEUTRAL:
            problems.append(f"{where}.organization_id {oid!r} must be a kebab slug other than "
                            f"the reserved {NEUTRAL!r} (V-ORG-02)")
            continue
        if oid in seen_ids:
            problems.append(f"{where}: organization_id {oid!r} is given twice (V-ORG-02)")
            continue
        seen_ids[oid] = i
        new = not set(org) <= set(ADOPT_KEYS)
        if new:
            problems += _new_org_problems(where, org)
        elif "operator_person" in org:
            problems += _person_problems(f"{where}.operator_person", org["operator_person"])
        person = org.get("operator_person")
        if isinstance(person, dict) and isinstance(person.get("person_id"), str):
            pid = person["person_id"]
            if pid in seen_people:
                problems.append(f"{where}: Person {pid!r} is already the operator Person of "
                                f"{seen_people[pid]}; each organization has its own (ADR-245 "
                                f"Decision item 5)")
            seen_people[pid] = oid
        entries.append({"organization_id": oid, "new": new, "org": org})
    keys = spec.get("keys", {})
    if not isinstance(keys, dict):
        problems.append("keys must be an object of path -> organization_id")
        keys = {}
    for rel, value in sorted(keys.items()):
        parts = rel.split("/") if isinstance(rel, str) else []
        if (not parts or rel.startswith("/") or "\\" in rel
                or any(p in ("", ".", "..") for p in parts)):
            problems.append(f"keys: {rel!r} is not a path relative to --root in POSIX form")
        if not isinstance(value, str) or not _SLUG_RE.match(value):
            problems.append(f"keys: {rel!r} maps to {value!r}, not an organization_id or "
                            f"{NEUTRAL!r}")
    if "initiative_sponsor" in spec:
        bad = _text_problem("initiative_sponsor", spec["initiative_sponsor"])
        if bad:
            problems.append(bad)
    if problems:
        raise Refusal("the spec is refused: " + "; ".join(problems))
    return {"entries": entries, "keys": dict(keys),
            "initiative_sponsor": spec.get("initiative_sponsor")}


def load_spec(path) -> dict:
    """Read and validate the spec file. The location test runs first: a spec inside
    the platform repository or one of its worktrees is refused before it is read."""
    path = Path(path).expanduser()
    if harness().in_platform_repository(path):
        raise Refusal("--spec is inside the platform repository or one of its worktrees: a "
                      "spec names your organizations, so keep it outside every repository")
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise Refusal(f"--spec cannot be read: {exc.strerror or exc}")
    try:
        spec = json.loads(text)
    except ValueError as exc:
        raise Refusal(f"--spec is not JSON: {exc}")
    return validate_spec(spec)


# --------------------------------------------------------------------------- #
# Rendering the two records the tool creates.
# --------------------------------------------------------------------------- #

def _q(text: str) -> str:
    return f'"{text}"'


def render_person(person: dict, created_date: str) -> bytes:
    """The operator's Person, keyed by the template's keys except the owner key: the
    harness refuses a create body that carries one, and writes it as its own Change."""
    pid, name, role = person["person_id"], person["full_name"], person["primary_role"]
    lines = ["---", f"id: {pid}", "entity_type: Person", "lifecycle_state: active",
             "content_lifecycle_pattern: Living", "owning_agent: ppm-agent",
             f"created_date: {created_date}", f"full_name: {_q(name)}", f"person_id: {pid}",
             f"primary_role: {_q(role)}"]
    if person.get("email"):
        lines.append(f"email: {_q(person['email'])}")
    lines += ["aliases: []", "---", f"# {name}", "",
              f"**person_id:** `{pid}` · **Primary role:** {role} · **Status:** active", "",
              "> The operator's own Person record in one organization, created by the "
              "add-organization tool. Its owner key is written by the migration harness."]
    return ("\n".join(lines) + "\n").encode("utf-8")


def _render_protection(protection) -> list:
    """The protection block's entry lines, indented as V1's flat reader and the harness's
    org-field Change take them: one `  - kind:`, `    value: "..."`, `    confidence:`
    triple per entry, in the given order. render_organization and --migrate-protection
    both write through it."""
    lines = []
    for entry in protection:
        lines += [f"  - kind: {entry['kind']}", f"    value: {_q(entry['value'])}",
                  f"    confidence: {entry['confidence']}"]
    return lines


def render_organization(org: dict, person_id: str, created_date: str) -> bytes:
    oid = org["organization_id"]
    lines = ["---", f"id: {oid}", "entity_type: Organization", "lifecycle_state: active",
             "content_lifecycle_pattern: Living", "owning_agent: migration harness",
             f"created_date: {created_date}", f"organization_id: {oid}",
             f"organization_name: {_q(org['organization_name'])}",
             f"relationship: {org['relationship']}", f"operator_person_id: {person_id}"]
    if org.get("start_date"):
        lines.append(f"start_date: {org['start_date']}")
    if org.get("owned_paths"):
        lines.append("owned_paths:")
        lines += [f"  - {_q(p)}" for p in org["owned_paths"]]
    protection = org.get("protection") or []
    if protection:
        lines.append("protection:")
        lines += _render_protection(protection)
    else:
        lines.append("protection: []")
    policy = org.get("policy") or {}
    if policy:
        lines.append("policy:")
        for field in POLICY_KEYS:
            if field not in policy:
                continue
            value = policy[field]
            if field == "retention_days":
                lines.append(f"  {field}: {value}")
            elif isinstance(value, list):
                lines.append(f"  {field}: [" + ", ".join(_q(v) for v in value) + "]")
            else:
                lines.append(f"  {field}: {_q(value)}")
    lines += ["---", f"# Organization record — {oid}", "",
              "Created by the add-organization tool. After create, its fields are the "
              "migration harness's to write (`core/schemas/entity-field-lifecycle-matrix.md` "
              "§ 6.20)."]
    return ("\n".join(lines) + "\n").encode("utf-8")


# --------------------------------------------------------------------------- #
# The tree, as the plan reads it.
# --------------------------------------------------------------------------- #

def _sha(root: Path, rel: str) -> str:
    return hashlib.sha256((root / rel).read_bytes()).hexdigest()


def _scalar(scalars: dict, field: str) -> str:
    return (scalars.get(field) or "").strip()


def _index(root: Path) -> list:
    """[(rel, class, scalars, status)] for every markdown corpus file, in walk order:
    iter_corpus_files() walks, the harness's eligible() classes."""
    H, SN = harness(), walker()
    out = []
    for path in SN.iter_corpus_files(root):
        if path.suffix.lower() != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        scalars, status = read_frontmatter(path)
        out.append((rel, H.eligible(root, rel), scalars if status == "ok" else {}, status))
    return out


def persons_by_id(root: Path, index: Optional[list] = None) -> dict:
    """{person_id: [rel, ...]} for every record the harness's eligible() classes Person,
    in walk order; two rels under one id is a V-PER-02 defect the caller reports. Shared
    with generate-protection-needles.py, which reads roster owners through it."""
    out = {}
    for rel, cls, scalars, _status in (index if index is not None else _index(root)):
        if cls == "Person" and _scalar(scalars, "person_id"):
            out.setdefault(_scalar(scalars, "person_id"), []).append(rel)
    return out


def _own_key(scalars: dict) -> Optional[str]:
    """A record's owner key as read: the raw value, or None when absent or empty."""
    H = harness()
    return (scalars.get(H.KEY) or "").strip() or None


class _Tree:
    """What one run reads: organizations and their heads, the corpus index, Persons
    by person_id, Portfolio records and their keys. told() says which files no run changes, no
    line names and no keys entry may give. ended() is its first half, a file's own key and place,
    and is asked alone where no project lies and for a member that carries a key; it reads
    through `asking`, which build_run closes."""

    def __init__(self, root: Path):
        H, CP = harness(), composer()
        self.root = root
        self.notices = []
        try:
            self.orgs = CP.discover_organization_records(root, notices=self.notices)
            self.portfolios = CP.discover_portfolio_records(root)
            self.pkeys = CP.portfolio_owner_keys(root, self.portfolios)
        except CP.PortfolioScopeError as exc:
            raise Refusal(f"the records under {CONFIG_DIR}/ cannot be planned on: {exc}")
        try:
            self.heads = {oid: H.chain_head(root, oid) for oid in sorted(self.orgs)}
        except H.HarnessStop as exc:
            raise Refusal(f"the Organization records cannot be planned on: {exc}")
        self.index = _index(root)
        self.by_rel = {rel: (cls, scalars, status) for rel, cls, scalars, status in self.index}
        self.persons = persons_by_id(root, self.index)
        self.consulted = {}
        heads = set(self.heads.values())
        self.not_named = {h: f"{h} [{self.orgs[h][1]}]" for h in heads
                          if len(heads) > 1 and self.orgs[h][1] != "active"}
        self.asking, self._place, self._ended = contextlib.ExitStack(), None, {}
        self._workspace = self._whose = None

    def consult(self, rel: str) -> None:
        self.consulted[rel] = _sha(self.root, rel)

    def scalars(self, rel: str) -> dict:
        if rel in self.by_rel:
            return self.by_rel[rel][1]
        scalars, status = read_frontmatter(self.root / rel)
        return scalars if status == "ok" else {}

    def person_rel(self, pid: str, said: str = "") -> Optional[str]:
        """The record of Person `pid`, or None. `said` stands for the id in the refusal."""
        rels = self.persons.get(pid, [])
        if len(rels) > 1:
            find = ("search the projects folder for the person_id and "
                    if any(map(self.told, rels)) else "")
            raise Refusal(f"{said or f'person_id {pid!r}'} is carried by {len(rels)} records "
                          f"({', '.join(self.names((rel, rel) for rel in rels))}) (V-PER-02); "
                          f"{find}repair them by hand first")
        return rels[0] if rels else None

    def ended(self, rel: str) -> Optional[str]:
        """`<id> [<state>]` for a file that its own key or its place gives to a closed or an
        archived organization; None for every other file, and for one whose owner cannot be told."""
        if not self.not_named:
            return None
        if rel not in self._ended:
            said = {self.head_of_key(_own_key(self.scalars(rel)))[1], *self._heads_of_place(rel)}
            self._ended[rel] = next((self.not_named[h] for h in sorted(self.not_named) if h in said), None)
        return self._ended[rel]

    def told(self, rel: str) -> Optional[str]:
        """`<id> [<state>]` for a file of a closed or an archived organization, which no run changes:
        ended(), and for a file that has no answer there its project's, or outside any the
        folder's, by the composer's naming_rule()."""
        by_file = self.ended(rel)
        if by_file or not self.not_named:
            return by_file
        if self._whose is None:
            self._whose = composer().naming_rule(self.root, self.orgs, self.heads, self.portfolios,
                                                 self.pkeys, self._workspace)
        return self.not_named.get(composer().ended_owner(*self._whose(self.root / rel), self.orgs))

    def _heads_of_place(self, rel: str) -> list:
        """The organizations the per-path resolver and the Portfolio record of a
        _config/<portfolio_id>/ folder answer for a file; none where they cannot say."""
        per_run, per_path = resolvers()
        cannot_say = (per_run.Refusal, per_path.ResolverConfigError, per_path.ResolverPathError, OSError)

        def reader(workspace):
            context = self.asking.enter_context(per_path.run_context(root=self.root, workspace_root=workspace))
            return lambda r: per_path.resolve_path(self.root / r, root=self.root, workspace_root=workspace,
                                                   leak_risk={"needles": (), "roster": ()}, context=context)
        if self._place is None:
            self._place = [walker().portfolio_folder_answers(self.root, per_run, per_path)]
            for workspace in filter(None, (os.environ.get("CLAUDE_WORKSPACE_ROOT"), self.root.parent)):
                with contextlib.suppress(*cannot_say):
                    self._place.append(reader(workspace))
                    self._workspace = workspace
                    break
        said = []
        for ask in self._place:
            with contextlib.suppress(*cannot_say):
                answer = ask(rel)
                said.append(answer.organization_id if answer is not None else None)
        return said

    def names(self, files) -> list:
        """The text of each (text, rel), and one count for each organization whose files are not
        named."""
        files = list(files)
        return ([text for text, rel in files if not self.told(rel)]
                + [f"{n} of {whose}, not named" for whose, n in _tally(self.told(r) for _t, r in files)])

    def head_of_key(self, raw: str) -> tuple:
        """(disposition, head) for a raw owner key, by the composer's table."""
        return composer().owner_key_disposition(raw, self.orgs, self.heads)

    def portfolio_of(self, rel: str) -> Optional[str]:
        """A project's portfolio: its portfolio_id; with none, the one active portfolio
        when exactly one is active (the composer's membership)."""
        pid = _scalar(self.scalars(rel), "portfolio_id")
        if pid:
            return pid
        active = sorted({p for _r, p, st in self.portfolios if st == "active"})
        return active[0] if len(active) == 1 else None


# --------------------------------------------------------------------------- #
# The plan.
# --------------------------------------------------------------------------- #

def _tally(labels) -> list:
    """[(label, how many)] over the labels that are not None, sorted."""
    labels = [label for label in labels if label]
    return [(label, labels.count(label)) for label in sorted(set(labels))]


LEAVES = "adding an organization changes no file of one that has ended"


def _see(whose: str) -> str:
    """What the operator can do about the files of `<id> [<state>]`, which no line names."""
    oid, state = whose.split()
    return (f"the --list-to list of {oid}'s export names its files"
            + (f", and {oid} can be reopened first" if state == "[closed]" else ""))


class Run:
    def __init__(self):
        self.plan = None
        self.h_before = 0
        self.h_after = 0
        self.report = []
        self.unassigned = []      # [(rel, class, id or "")]
        self.unreadable = []      # [(rel, class, id or "", disposition, [project ids])]
        self.left = []            # [_Tree.told()'s answer] for each unassigned record it has one for
        self.ended = {}           # {rel: _Tree.told()'s answer} for `unreadable`
        self.empty = False


def plan_creates(tree: _Tree, entries: list, created_date: str, run: Run) -> tuple:
    """The declared creates and the bootstrap key of each organization's operator
    Person. Returns (creates, bootstrap acts, new organization ids). An organization on disk
    that has ended is planned as if the spec did not list it, but for its operator Person in a
    file that is not its own; a refusal repeats nothing of its record."""
    H = harness()
    creates, acts, new_ids = [], [], []
    for entry in entries:
        oid, org = entry["organization_id"], entry["org"]
        person = org.get("operator_person")
        on_disk = oid in tree.orgs
        org_rel = f"{CONFIG_DIR}/{oid}.md"
        over = tree.heads.get(oid) in tree.not_named
        leave = f"; or leave {oid!r} out of the spec" if over else ""
        if on_disk:
            rec_rel = tree.orgs[oid][0]
            tree.consult(rec_rel)
            rec = tree.scalars(rec_rel)
            opid = _scalar(rec, "operator_person_id")
            if entry["new"]:
                differs = [f for f in ("organization_name", "relationship")
                           if _scalar(rec, f) != org.get(f)]
                if (not isinstance(person, dict) or person.get("person_id") != opid) or differs:
                    raise Refusal(f"organization_id {oid!r} already has a record "
                                  f"{'' if over else f'({rec_rel}) '}"
                                  f"with another operator Person or other fields (V-ORG-02): "
                                  f"name it by organization_id alone, and the tool leaves it as "
                                  f"it is")
                where = f"Organization {oid}" if over else f"{rec_rel} (Organization {oid})"
                run.report.append(f"in place: {where} already exists")
            if isinstance(person, dict) and person.get("person_id") != opid:
                if over:
                    raise Refusal(f"organization {oid!r} names another operator Person than the "
                                  f"spec's {person.get('person_id')!r} (V-ORG-05){leave}")
                raise Refusal(f"organization {oid!r} names operator Person {opid!r}; the spec's "
                              f"operator_person {person.get('person_id')!r} is another (V-ORG-05)")
            pid = opid
            said = f"the operator_person_id of {oid!r}" if over else ""
            try:
                prel = tree.person_rel(pid, said) if pid else None
            except Refusal as exc:
                raise Refusal(f"{exc}{leave}")
            if prel is None:
                if not (isinstance(person, dict) and set(person) - {"person_id"}):
                    raise Refusal(f"organization {oid!r}: its operator_person_id "
                                  f"{'' if over else f'{opid!r} '}"
                                  f"resolves to no Person; give operator_person with that "
                                  f"person_id, full_name and primary_role (V-ORG-05){leave}")
        else:
            if not entry["new"]:
                raise Refusal(f"organization_id {oid!r} names no Organization record the "
                              f"composer reads: a new organization needs organization_name, "
                              f"relationship and operator_person")
            if os.path.lexists(tree.root / org_rel):
                if tree.ended(org_rel):
                    raise Refusal(f"the file for organization {oid!r} already exists, is of "
                                  f"{tree.ended(org_rel)} and is not an Organization record the "
                                  f"composer reads: give the new organization another "
                                  f"organization_id")
                raise Refusal(f"{org_rel} already exists and is not an Organization record the "
                              f"composer reads: move it aside first")
            pid = person["person_id"]
            prel = tree.person_rel(pid)
            if prel is not None and set(person) - {"person_id"}:
                if tree.told(prel):
                    raise Refusal(f"Person {pid!r} already exists, in a file of {tree.told(prel)} "
                                  f"that is not named (V-PER-02): give the new Person another "
                                  f"person_id")
                raise Refusal(f"Person {pid!r} already exists ({prel}) (V-PER-02): name it by "
                              f"person_id alone")
            if prel is None and not set(person) - {"person_id"}:
                raise Refusal(f"Person {pid!r} resolves to no Person record: give full_name and "
                              f"primary_role to create it, or name an existing Person")
            new_ids.append(oid)
        if prel is None:
            prel = f"{PERSON_DIR}/{pid}.md"
            if os.path.lexists(tree.root / prel):
                if tree.ended(prel):
                    raise Refusal(f"the file for Person {pid!r} already exists, is of "
                                  f"{tree.ended(prel)} and carries no such Person: give the new "
                                  f"Person another person_id{leave}")
                raise Refusal(f"{prel} already exists and carries no Person {pid!r}: move it "
                              f"aside first")
            creates.append((prel, render_person(person, created_date)))
            raw = whose = None
        else:
            raw, whose = _own_key(tree.scalars(prel)), tree.told(prel)
            if whose and raw is None:
                if on_disk:
                    continue        # one of the records run.left counts
                raise Refusal(f"the operator Person {pid!r}, in a file of {whose} that is not "
                              f"named, carries no owner key, and {LEAVES}: give the new "
                              f"organization another person_id")
            if not whose:
                tree.consult(prel)
        if not on_disk:
            creates.append((org_rel, render_organization(org, pid, created_date)))
        if raw is None:
            acts.append(H.Act(f"key the operator's Person {pid} to {oid}", (H.Change(
                prel, "set", H.KEY, oid, "owner-key",
                f"the operator's own Person in {oid}: the bootstrap key, written after the "
                f"Organization record that names it (protocol § 3.9)"),)))
            continue
        disp, head = tree.head_of_key(raw)
        target = tree.heads.get(oid, oid)
        if disp == "ok" and head == target:
            if not over:
                run.report.append(f"already assigned: "
                                  f"{f'the operator Person {pid!r}' if whose else prel} ({raw})")
            continue
        said = f"owner key {raw!r} ({disp})"
        if whose:
            prel = (f"{f'of {oid!r}' if over else repr(pid)}, in a file of {whose} that is not "
                    f"named,")
            said = said if disp == "ok" else f"an owner key that cannot be read ({disp})"
        raise Refusal(f"the operator Person {prel} carries {said}, not "
                      f"organization {oid!r}: a key change between organizations is a move, never "
                      f"part of adding one{leave}")
    return creates, acts, new_ids


def plan_keys(tree: _Tree, keys: dict, heads_after: dict, run: Run) -> tuple:
    """The mapped keys, through the harness's own owner-key producer (which adds a
    keyed Portfolio's member fallback clears in the same act). Returns (acts, stops). An entry
    is refused when it would change a file told() answers for by its own path, or one ended()
    answers for as such a member, whose own key either goes or stops the harness."""
    H = harness()
    for rel in sorted(keys):
        value = keys[rel]
        cls = H.eligible(tree.root, rel) if (tree.root / rel).is_file() else None
        if value == NEUTRAL and cls != "shared-page":
            raise Refusal(f"keys: {rel} maps to {NEUTRAL!r}, which only a shared page may take "
                          f"(V-OWN-02); it is a {cls or 'record no owner key admits'}")
        if cls == "Project":
            pid = tree.portfolio_of(rel)
            prels = sorted(r for r, p, _s in tree.portfolios if p == pid)
            keyed = pid is not None and (tree.pkeys.get(pid, (None, False))[0] is not None
                                         or any(r in keys for r in prels))
            whose = tree.not_named.get(tree.head_of_key(tree.pkeys.get(pid, (None, False))[0])[1])
            if keyed and whose:
                raise Refusal(f"keys: {rel} is a project of a portfolio of {whose}, not named, whose "
                              f"Portfolio record carries a key; a project's own key is a fallback "
                              f"only while its Portfolio carries none (V-PRJ-12): leave it out of "
                              f"keys")
            if keyed:
                raise Refusal(f"keys: {rel} is a project of portfolio {pid}, whose Portfolio "
                              f"record carries a key or gets one in this plan; a project's own "
                              f"key is a fallback only while its Portfolio carries none "
                              f"(V-PRJ-12)")
    groups = {}
    for rel in sorted(keys):
        value = keys[rel]
        raw = _own_key(tree.scalars(rel)) if (tree.root / rel).is_file() else None
        if raw is not None:
            target = NEUTRAL if value == NEUTRAL else heads_after.get(value)
            disp, head = tree.head_of_key(raw)
            if raw == NEUTRAL:
                disp, head = "ok", NEUTRAL
            if disp == "ok" and target is not None and head == target:
                run.report.append(f"already assigned: {rel} ({raw})")
                continue
        whose = tree.told(rel) if (tree.root / rel).is_file() else None
        if whose:
            raise Refusal(f"keys: {rel} is a file of {whose}, and {LEAVES}: leave it out of keys; "
                          f"{_see(whose)}")
        pid = next((p for r, p, _s in tree.portfolios if r == rel), None)
        for whose, n in _tally(tree.ended(r) for r, c, scalars, _s in tree.index
                               if pid is not None and c == "Project" and _own_key(scalars)
                               and tree.portfolio_of(r) == pid):
            raise Refusal(f"keys: keying {rel} also concerns the own key of {n} project(s) of "
                          f"{whose}, not named, and {LEAVES}: leave {rel} out of keys; {_see(whose)}")
        groups.setdefault(value, []).append(rel)
    acts, stops = [], []
    for value in sorted(groups):
        sub = H.build_key_plan(tree.root, value, groups[value])
        acts += list(sub.acts)
        stops += list(sub.stops)
        tree.consulted.update(dict(sub.consulted))
    return acts, stops


def plan_sponsors(tree: _Tree, text: Optional[str], run: Run) -> list:
    """CW-9: each open initiative's sponsor moves to sponsor_external, in one act, with
    the spec's text and nothing else. Reported and never moved: an initiative the spec
    leaves uncovered, a completed or cancelled one, one with both fields, and one whose
    sponsor resolves to no Person. One that told() answers for is counted: with these, or, when
    it is open, as left as it is."""
    H = harness()
    acts, reported, left = [], [], []

    def report(rel: str, text: str) -> None:
        if tree.told(rel):
            reported.append(tree.told(rel))
        else:
            run.report.append(f"initiative reported: {rel}{text}")

    for rel, _cls, scalars, status in tree.index:
        if status != "ok" or scalars.get("entity_type") != H.INITIATIVE_TYPE:
            continue
        sponsor, external = _scalar(scalars, "sponsor"), _scalar(scalars, "sponsor_external")
        state = _scalar(scalars, "lifecycle_state")
        if not sponsor:
            continue
        if external:
            report(rel, " carries both sponsor and sponsor_external (V-INIT-03); repair it by hand")
            continue
        if state not in H.INITIATIVE_OPEN_STATES:
            report(rel, f" is {state or 'unset'} and keeps its locked sponsor; changing it goes "
                        f"through the correction protocol for locked fields")
            continue
        if sponsor not in tree.persons:
            report(rel, f": its sponsor {sponsor!r} resolves to no Person (V-INIT-08); repair it "
                        f"by hand")
            continue
        whose = tree.told(rel)
        if whose:
            left.append(whose)
            continue
        if text is None:
            run.report.append(f"initiative left uncovered: {rel}: the spec gives no "
                              f"initiative_sponsor, so its sponsor is not moved")
            continue
        tree.consult(rel)
        reason = ("at two or more organizations an initiative names its sponsor as free text "
                  "(entity-field-schemas.md § 4.1 N2; CW-9)")
        acts.append(H.Act(f"move the sponsor of {rel} to sponsor_external", (
            H.Change(rel, "clear", "sponsor", None, "initiative-sponsor", reason),
            H.Change(rel, "set", "sponsor_external", text, "initiative-sponsor", reason))))
    for whose, n in _tally(reported):
        run.report.append(f"initiative reported: {n} file(s) of {whose}, not named: each is not "
                          f"open, carries both sponsor and sponsor_external, or names a sponsor "
                          f"that resolves to no Person; {_see(whose)}")
    for whose, n in _tally(left):
        run.report.append(f"initiative left as it is: {n} file(s) of {whose}, not named: {LEAVES}; "
                          f"{_see(whose)}")
    return acts


def unassigned_after(tree: _Tree, acts: list, heads_after: dict) -> tuple:
    """The records whose organization is none after the plan (entity-field-schemas.md
    § 3.0d), and the owner keys that cannot be read after it, each judged by the
    composer's owner_key_disposition() over the organizations that hold after the plan.
    Returns (unassigned [(rel, class, id)], unreadable [(rel, class, id, disposition,
    projects)]), each in walk order.

      Person, System, Vendor, shared page: its own key decides; unkeyed is unassigned,
      neutral on a shared page is assigned, any other value that is not ok is
      unreadable.
      Portfolio: the keys of every record of one portfolio_id are reduced as the
      composer's portfolio_owner_keys() reduces them; unkeyed lists the portfolio once
      (its first record), and conflicting or not ok is one unreadable entry naming
      the projects it leaves unplaced (names() counts those that may not be named).
      Project: in _organization_select()'s order, a Portfolio that carries a key
      decides (an unreadable one is already reported); otherwise its own key does."""
    after = {}
    for act in acts:
        for c in act.changes:
            if c.write_class == "owner-key":
                after[c.path] = c.value if c.op == "set" else None

    def key_after(rel: str) -> Optional[str]:
        return after[rel] if rel in after else _own_key(tree.scalars(rel))

    def judge(raw: Optional[str]) -> str:
        return composer().owner_key_disposition(raw, heads_after, heads_after)[0]

    # portfolio_owner_keys() reads from disk, so it cannot see the plan: its reduction,
    # over each record's key after the plan.
    raws = {}
    for rel, pid, _state in tree.portfolios:
        raws.setdefault(pid, []).append(key_after(rel))
    pkeys = {}
    for pid, values in raws.items():
        named = sorted({v for v in values if v is not None})
        pkeys[pid] = (named[0] if named else None, len(named) > 1)

    def project_id(rel: str, scalars: dict) -> str:
        return _scalar(scalars, "project_id") or rel.split("/")[-2]

    members = {}
    for rel, cls, scalars, _status in tree.index:
        if cls == "Project":
            members.setdefault(tree.portfolio_of(rel), []).append((project_id(rel, scalars), rel))

    unassigned, unreadable, listed = [], [], set()
    for rel, cls, scalars, _status in tree.index:
        if cls in ("Person", "System", "Vendor", "shared-page"):
            disp = judge(key_after(rel))
            if disp == "unkeyed":
                unassigned.append((rel, cls, ""))
            elif disp != "ok" and not (disp == "neutral" and cls == "shared-page"):
                unreadable.append((rel, cls, "", disp, []))
        elif cls == "Portfolio":
            pid = _scalar(scalars, "portfolio_id")
            if pid in listed:
                continue
            listed.add(pid)
            raw, conflicting = pkeys.get(pid, (key_after(rel), False))
            disp = "conflicting" if conflicting else judge(raw)
            if disp == "unkeyed":
                unassigned.append((rel, cls, pid))
            elif disp != "ok":
                unreadable.append((rel, cls, pid, disp, tree.names(sorted(members.get(pid, [])))))
        elif cls == "Project":
            raw, conflicting = pkeys.get(tree.portfolio_of(rel), (None, False))
            if conflicting or raw is not None:
                continue
            disp = judge(key_after(rel))
            if disp == "unkeyed":
                unassigned.append((rel, cls, project_id(rel, scalars)))
            elif disp != "ok":
                unreadable.append((rel, cls, project_id(rel, scalars), disp, []))
    return unassigned, unreadable


def build_run(root, spec: dict, created_date: str) -> Run:
    """The admitted harness Plan for one spec, with its report. Raises Refusal."""
    tree = _Tree(Path(root).resolve())
    with tree.asking:
        return _planned(tree, spec, created_date)


def _planned(tree: _Tree, spec: dict, created_date: str) -> Run:
    H, root, run = harness(), tree.root, Run()
    run.h_before = len(set(tree.heads.values()))
    for oid, (rel, _state, _tgt) in sorted(tree.orgs.items()):
        tree.consult(rel)
    for rel, _pid, _state in tree.portfolios:
        tree.consult(rel)
    creates, acts, new_ids = plan_creates(tree, spec["entries"], created_date, run)
    heads_after = dict(tree.heads)
    for oid in new_ids:
        heads_after[oid] = oid
    run.h_after = len(set(heads_after.values()))
    if tree.notices and new_ids:
        raise Refusal("an Organization record the composer cannot read stands beside the "
                      "organization this run adds, and the composer would stop on every run "
                      "after it: " + "; ".join(tree.notices) + " — repair or move that record "
                      "first")
    stops = []
    if run.h_after >= 2:
        key_acts, stops = plan_keys(tree, spec["keys"], heads_after, run)
        acts += key_acts
        acts += plan_sponsors(tree, spec["initiative_sponsor"], run)
        unassigned, run.unreadable = unassigned_after(tree, acts, heads_after)
        run.unassigned = [entry for entry in unassigned if not tree.told(entry[0])]
        run.left = [tree.told(entry[0]) for entry in unassigned if tree.told(entry[0])]
        run.ended = {entry[0]: tree.told(entry[0]) for entry in run.unreadable}
    elif spec["keys"]:
        run.report.append(f"keys ignored: the run ends at one organization, so no record needs "
                          f"a key ({len(spec['keys'])} entr{'y' if len(spec['keys']) == 1 else 'ies'} "
                          f"not used)")
    plan = H.Plan(root, H.CREATE_PRODUCER, tuple(acts), tuple(stops),
                  tuple(sorted(tree.consulted.items())), tuple(creates))
    run.plan = H.admit(plan)
    run.empty = not run.plan.creates and not any(a.changes for a in run.plan.acts)
    return run


def render_report(run: Run, applying: bool = False) -> str:
    out = [f"{PROG} — {'the plan this run applies' if applying else 'preview (writes nothing)'}",
           f"organizations: {run.h_before} before this run, {run.h_after} after it"]
    for rel, data in run.plan.creates:
        out.append(f"create: {rel}")
    out += run.report
    if run.h_after >= 2:
        if run.unassigned:
            out.append(f"records that belong to no organization after the plan "
                       f"({len(run.unassigned)}): add each to keys, except a project whose "
                       f"Portfolio record you key (keying the Portfolio places it)")
            for rel, cls, ident in run.unassigned:
                out.append(f"  - {rel} ({cls}{' ' + ident if ident else ''})")
        else:
            out.append("records that belong to no organization after the plan: none")
        out += [f"records with no owner key left as they are: {n} file(s) of {whose}, not named: "
                f"{LEAVES}; {_see(whose)}" for whose, n in _tally(run.left)]
        if run.unreadable:
            out.append(f"owner keys that cannot be read after the plan ({len(run.unreadable)}): "
                       f"repair each key by hand, then run again (the migration harness will "
                       f"not re-key or clear it)")
            for rel, cls, ident, disp, projects in run.unreadable:
                if run.ended.get(rel):
                    continue
                left = f"; projects left unplaced: {', '.join(projects)}" if projects else ""
                out.append(f"  ! {rel} ({cls}{' ' + ident if ident else ''}) key is {disp}{left}")
            out += [f"  ! {n} file(s) of {whose}, not named: {_see(whose)}"
                    for whose, n in _tally(run.ended.values())]
        else:
            out.append("owner keys that cannot be read after the plan: none")
    if run.empty and not run.plan.stops:
        out.append("nothing to do: every record the spec names is already in place")
    return "\n".join(out)


# --------------------------------------------------------------------------- #
# --migrate-protection: a flat list's entries into their owners' protection (D-7).
# --------------------------------------------------------------------------- #

MIGRATE_ACT = "move flat-list entries into protection"
MIGRATE_REASON = "flat-list entries move into protection"
MIGRATE_STOP_LINE = ("the plan was refused and nothing was written; its stop text is withheld "
                     "because it can name a record or a value: preview again, and report a stop "
                     "that remains together with the plan digest")
MAP_VERSION = 1
MAP_ROW_KEYS = ("organization", "kind", "confidence")
MAPPABLE = ("matched", "ambiguous", "unowned")
LEFT_NEUTRAL = ("ambiguous", "unowned")
_LINE_KEY_RE = re.compile(r"^[1-9][0-9]*$")
_SCOPE_CLASSES = (("supersession cycle", "a supersession cycle"),
                  ("supersession fork", "a supersession fork"),
                  ("two or more records carry organization_id", "a duplicate organization_id"))


class _ModeRead(Exception):
    """The OS refused a read the migration needs: printed as the OS's message and what was
    being read (the flat list, the map or a record), never a path."""

    def __init__(self, what: str, exc: OSError):
        super().__init__(what)
        self.what = what
        self.exc = exc


def _read_bytes(what: str, path: Path) -> bytes:
    try:
        return Path(path).read_bytes()
    except OSError as exc:
        raise _ModeRead(what, exc)


def _os_text(exc: OSError) -> str:
    return os.strerror(exc.errno) if isinstance(exc.errno, int) else type(exc).__name__


def _encodes(text: str) -> bool:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _records_refusal(text: str) -> Refusal:
    """A composer refusal of the Organization records, by its class only: its own text
    names records."""
    cls = next((c for needle, c in _SCOPE_CLASSES if needle in text),
               "a malformed Organization record")
    return Refusal(f"the Organization records cannot be migrated into: {cls} (the composer's "
                   f"text is withheld because it names records)")


def _entry_ok(entry) -> bool:
    return (isinstance(entry, dict) and set(entry) == {"kind", "value", "confidence"}
            and entry["kind"] in PROTECTION_KINDS and entry["confidence"] in CONFIDENCES
            and not _text_problem("value", entry["value"]))


def flat_list_entries(data: bytes, comment_or_blank) -> list:
    """[(line number, line)] for each line the readers keep: physical 1-based numbers, split
    on '\\n' only, with comment_or_blank (the generator's own pattern) deciding what is not
    an entry. Bytes that are not UTF-8 survive as surrogate escapes; classify_line() refuses
    such a line."""
    lines = data.decode("utf-8", errors="surrogateescape").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [(n, line) for n, line in enumerate(lines, 1) if not comment_or_blank.match(line)]


def classify_line(line: str, *, owned, placed, filtered, names: dict, entries: list,
                  fold) -> tuple:
    """(class, head, kind, confidence) for one entry line, by D-7's first match: owned ·
    roster · filtered · refused · matched · ambiguous · unowned. head, kind and confidence
    are set for matched only. `names` is {head: organization_name}; `entries` is [(head,
    kind, value, confidence)] over every record, each in file order; `fold` is the
    generator's ASCII case fold, used for every case-insensitive comparison."""
    if line in owned:
        return ("owned", None, None, None)
    if line in placed:
        return ("roster", None, None, None)
    folded = fold(line)
    if any(fold(v) == folded for v in filtered):
        return ("filtered", None, None, None)
    if _text_problem("value", line) or not _encodes(line):
        return ("refused", None, None, None)
    hits = {}
    for head in sorted(names):
        if fold(names[head]) == folded:
            hits[head] = ("name", "high")
    for head, kind, value, confidence in entries:
        if head not in hits and fold(value) == folded:
            hits[head] = (kind, confidence)
    if len(hits) == 1:
        head, (kind, confidence) = next(iter(hits.items()))
        return ("matched", head, kind, confidence)
    return ("ambiguous" if hits else "unowned", None, None, None)


def load_map(path) -> dict:
    """{line number: {organization, kind, confidence}} from a --map file. The location test
    runs first: a map inside the platform repository or one of its worktrees is refused
    before it is read. A refusal names a map line and a fault, never what the map says."""
    path = Path(path).expanduser()
    if harness().in_platform_repository(path):
        raise Refusal("--map is inside the platform repository or one of its worktrees: a map "
                      "names your organizations, so keep it outside every repository")
    data = _read_bytes("the map", path)
    try:
        doc = json.loads(data.decode("utf-8"))
    except ValueError:
        raise Refusal("--map is not UTF-8 JSON")
    if not isinstance(doc, dict) or set(doc) != {"map_version", "lines"}:
        raise Refusal("--map must be a JSON object with exactly map_version and lines")
    if type(doc["map_version"]) is not int or doc["map_version"] != MAP_VERSION:
        raise Refusal(f"--map map_version must be {MAP_VERSION}")
    if not isinstance(doc["lines"], dict):
        raise Refusal("--map lines must be an object keyed by line number")
    rows, problems = {}, []
    for key, row in doc["lines"].items():
        if not _LINE_KEY_RE.match(key):
            problems.append("a --map lines key is not a line number (its text is withheld)")
            continue
        if (not isinstance(row, dict) or set(row) != set(MAP_ROW_KEYS)
                or not all(isinstance(row[k], str) for k in MAP_ROW_KEYS)):
            problems.append(f"--map row for line {key}: it must carry exactly organization, "
                            f"kind and confidence, each as text")
            continue
        rows[int(key)] = row
    if problems:
        raise Refusal("the map is refused: " + "; ".join(problems))
    return rows


def map_problems(rows: dict, classes: dict, head_of: dict) -> list:
    """The refusals of --map rows against the classified list. Each names its map line and
    a fault, never an organization id or a value."""
    out = []
    for n in sorted(rows):
        row, where = rows[n], f"--map row for line {n}"
        if n not in classes:
            out.append(f"{where}: that line holds no entry")
            continue
        if classes[n][0] not in MAPPABLE:
            out.append(f"{where}: a line classed {classes[n][0]} cannot be mapped (only "
                       f"{', '.join(MAPPABLE)} lines can)")
            continue
        if row["organization"] not in head_of:
            out.append(f"{where}: its organization names no Organization record")
        if row["kind"] not in PROTECTION_KINDS:
            out.append(f"{where}: its kind is not one of {', '.join(PROTECTION_KINDS)}")
        if row["confidence"] not in CONFIDENCES:
            out.append(f"{where}: its confidence is not one of {', '.join(CONFIDENCES)}")
    return out


def migration_records(root: Path) -> dict:
    """What the migration reads from the Organization records, through the composer:
    {orgs, head_of, names: {head: organization_name}, relationship: {head: relationship},
    protection: {organization_id: [entry, ...] in file order}, consulted: {rel: sha256}}.
    A composer refusal is reported by its class only; an OS refusal as a read of a record."""
    CP = composer()
    notices = []
    try:
        orgs = CP.discover_organization_records(root, notices=notices)
        head_of = CP.organization_heads(orgs) if orgs else {}
    except CP.PortfolioScopeError as exc:
        raise _records_refusal(str(exc))
    except OSError as exc:
        raise _ModeRead("a record", exc)
    if notices:
        raise _records_refusal("")
    rec = {"orgs": orgs, "head_of": head_of, "names": {}, "relationship": {},
           "protection": {}, "consulted": {}}
    for oid in sorted(orgs):
        rel = orgs[oid][0]
        path = root / rel
        try:
            rec["consulted"][rel] = hashlib.sha256(path.read_bytes()).hexdigest()
            scalars, status = read_frontmatter(path)
            fields = CP.parse_structured_fields(CP._frontmatter_body(path), ("protection",))
        except OSError as exc:
            raise _ModeRead("a record", exc)
        entries = fields.get("protection", [])
        if status != "ok" or not isinstance(entries, list) or not all(map(_entry_ok, entries)):
            raise _records_refusal("")
        rec["protection"][oid] = [{"kind": e["kind"], "value": e["value"],
                                   "confidence": e["confidence"]} for e in entries]
        if head_of[oid] == oid:
            rec["names"][oid] = _scalar(scalars, "organization_name")
            rec["relationship"][oid] = _scalar(scalars, "relationship")
    return rec


class MigrateRun:
    def __init__(self):
        self.plan = None
        self.labels = {}          # {head record path: "organization <k>"}
        self.ordinal = {}         # {head: k}
        self.lines = []           # [(line number, class, receiving head or None)]
        self.receiving = []       # heads that gain an entry
        self.missing = []         # ordinals of employer or client heads left with no entry

    @property
    def left(self) -> list:
        return [n for n, cls, _h in self.lines if cls in LEFT_NEUTRAL]

    @property
    def findings(self) -> bool:
        return bool(self.left or self.missing)


def build_migration(root: Path, workspace_root, map_path) -> MigrateRun:
    """The admitted harness Plan that moves the flat list's matched and mapped lines into
    their heads' protection, with its report. Writes nothing. Raises Refusal or _ModeRead;
    the generator's own exceptions pass through to the caller."""
    H, G = harness(), generator()
    rows = load_map(map_path) if map_path else {}
    rec = migration_records(root)
    inputs = G.migration_inputs(workspace_root, root)
    lines = flat_list_entries(_read_bytes("the flat list", inputs["list_path"]), G.COMMENT_OR_BLANK)
    head_of, protection = rec["head_of"], rec["protection"]
    owned = {e["value"] for oid in protection for e in protection[oid]}
    entries = [(head_of[oid], e["kind"], e["value"], e["confidence"])
               for oid in sorted(protection) for e in protection[oid]]
    classes = {n: classify_line(line, owned=owned, placed=inputs["placed"],
                                filtered=inputs["filtered"], names=rec["names"],
                                entries=entries, fold=G.ascii_fold) for n, line in lines}
    problems = map_problems(rows, classes, head_of)
    if problems:
        raise Refusal("the map is refused: " + "; ".join(problems))
    for n, row in rows.items():
        classes[n] = ("mapped", head_of[row["organization"]], row["kind"], row["confidence"])
    run = MigrateRun()
    heads = sorted(set(head_of.values()))
    run.ordinal = {h: k for k, h in enumerate(heads, 1)}
    run.labels = {rec["orgs"][h][0]: f"organization {k}" for h, k in run.ordinal.items()}
    value_of, appended = dict(lines), {}
    for n in sorted(classes):
        cls, head, kind, confidence = classes[n]
        run.lines.append((n, cls, head))
        if cls in ("matched", "mapped"):
            entry = {"kind": kind, "value": value_of[n], "confidence": confidence}
            if entry not in protection[head] + appended.get(head, []):
                appended.setdefault(head, []).append(entry)
    run.receiving = sorted(appended)
    changes = tuple(H.Change(rec["orgs"][h][0], "set", "protection",
                             tuple(_render_protection(protection[h] + appended[h])),
                             "org-field", MIGRATE_REASON) for h in run.receiving)
    for h in heads:
        held = sum(len(protection[o]) for o in protection if head_of[o] == h)
        if rec["relationship"].get(h) in EMPLOYER_OR_CLIENT and not held + len(appended.get(h, [])):
            run.missing.append(run.ordinal[h])
    plan = H.Plan(root, H.CREATE_PRODUCER, (H.Act(MIGRATE_ACT, changes),) if changes else (), (),
                  tuple(sorted(rec["consulted"].items())), ())
    run.plan = H.admit(plan)
    return run


def render_migration_report(run: MigrateRun, applying: bool = False) -> str:
    """The migration's own report: line numbers, classes and ordinals, never an organization
    id, a record path or a value (D-CR-X1)."""
    out = [f"{PROG} --migrate-protection — "
           f"{'the plan this run applies' if applying else 'preview (writes nothing)'}",
           f"organizations: {len(run.ordinal)}, each named by ordinal (organization <k> is the "
           f"k-th chain head in organization_id order); no organization id, record path or "
           f"value is printed",
           f"flat list: {len(run.lines)} entry line(s); this mode never writes it (the "
           f"generator re-creates it)"]
    for n, cls, head in run.lines:
        out.append(f"line {n}: {cls} → organization {run.ordinal[head]}" if head is not None
                   else f"line {n}: {cls}")

    def numbers(want) -> str:
        return ", ".join(f"line {n}" for n, cls, _h in run.lines if cls in want)

    moved = numbers(("matched", "mapped"))
    out.append(f"moving into {len(run.receiving)} organization(s): {moved}" if moved
               else "nothing to move: no line is matched or mapped")
    if numbers(("filtered",)):
        out.append(f"delete by hand (filtered; the generator keeps each in the neutral block "
                   f"until you do): {numbers(('filtered',))}")
    if numbers(("refused",)):
        out.append(f"refused by the value rule (kept in the neutral block): "
                   f"{numbers(('refused',))}")
    if run.left:
        out.append(f"left in the neutral block (unowned or ambiguous; a --map row moves one): "
                   f"{numbers(LEFT_NEUTRAL)}")
    for k in run.missing:
        out.append(f"organization {k}: an employer or client with no protection entry after "
                   f"this plan; give it one (a --map row, or by hand) before the generator can "
                   f"write the list")
    return "\n".join(out)


def migrate_main(args, usage) -> int:
    """--migrate-protection: the report and the redacted preview, then on --apply --plan the
    redacted apply. Its own errors print an OS message or a class name, exit 2."""
    def stopped(text: str) -> int:
        print(f"--migrate-protection stopped: {text}", file=sys.stderr)
        return EXIT_USAGE

    G = None
    try:
        H = harness()
        root = Path(args.root).expanduser()
        if not root.is_dir():
            return usage("--root is not a folder")
        refusal = H.validate_root(root, "org-field")
        if refusal:
            return usage(refusal)
        G = generator()
        run = build_migration(root.resolve(), args.workspace_root, args.map)
        print(render_migration_report(run, applying=args.apply))
        print(H.preview(run.plan, redact=True, labels=run.labels))
        if run.plan.stops:
            print(MIGRATE_STOP_LINE)
            return EXIT_FINDINGS
        if not args.apply:
            return EXIT_FINDINGS if run.findings else EXIT_CLEAN
        if not args.plan:
            print("apply refused: --apply needs --plan <digest> from a preview")
            return EXIT_GATE
        try:
            res = H.apply(run.plan, plan_digest=args.plan, redact=True, labels=run.labels)
        except H.RunInterrupted as exc:
            print(f"run {exc.run_id} was interrupted (its text is withheld). The lock is left in "
                  f"place: confirm no run is in progress, delete {CONFIG_DIR}/{H.LOCK_NAME}, then "
                  f"run --rollback {exc.run_id}.", file=sys.stderr)
            return EXIT_FINDINGS
        print("\n".join(res["lines"]))
        if res["exit"] != EXIT_CLEAN:
            return res["exit"]
        if run.findings and res["verified"]:
            if run.left:
                print(f"{len(run.left)} line(s) stay in the neutral block; map each with --map "
                      f"and run again, or leave it there")
            if run.missing:
                print(f"{len(run.missing)} employer or client organization(s) still have no "
                      f"protection entry")
            return EXIT_FINDINGS
        return EXIT_CLEAN
    except Refusal as exc:
        return usage(str(exc))
    except _ModeRead as exc:
        return stopped(f"{_os_text(exc.exc)} reading {exc.what}")
    except Exception as exc:     # a generator failure carries a class token; all else its class
        if G is not None and isinstance(exc, G.InputFailure):
            detail = f" ({exc.detail})" if exc.detail else ""
            return stopped(f"INPUT-FAILURE class={exc.cls}{detail}")
        if G is not None and isinstance(exc, G.Refusal):
            return usage(str(exc))       # the generator's refusals name no id, path or value
        return stopped(f"{type(exc).__name__} (its text is withheld)")


# --------------------------------------------------------------------------- #
# CLI.
# --------------------------------------------------------------------------- #

def _created_date(value: Optional[str]) -> str:
    today = datetime.date.today()
    if value is None:
        return today.isoformat()
    bad = _date_problem("--created-date", value)
    if bad:
        raise Refusal(bad)
    if datetime.date.fromisoformat(value) > today:
        raise Refusal("--created-date is after today (V-ORG-11)")
    return value


def main(argv=None) -> int:
    """One action per run; the preview is the default:
      --root PATH --spec FILE [--created-date YYYY-MM-DD] [--apply --plan DIGEST]
      --root PATH --migrate-protection [--map FILE] [--workspace-root WS] [--apply --plan DIGEST]
      --root PATH --verify RUN_ID
      --root PATH --rollback RUN_ID [--apply --plan DIGEST]
      --self-test"""
    parser = argparse.ArgumentParser(
        prog="add-organization.py",
        description="Add an organization to a projects folder from a spec, in one verified "
                    "migration-harness run.")
    parser.add_argument("--root", help="the projects folder (no default)")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--spec", metavar="FILE")
    action.add_argument("--migrate-protection", action="store_true",
                        help="move an existing flat needle list's entries into their owning "
                             "Organization's protection, through the migration harness")
    action.add_argument("--verify", metavar="RUN_ID")
    action.add_argument("--rollback", metavar="RUN_ID")
    action.add_argument("--self-test", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--plan", metavar="DIGEST")
    parser.add_argument("--created-date", metavar="YYYY-MM-DD")
    parser.add_argument("--map", metavar="FILE",
                        help="with --migrate-protection: a map_version 1 line map (JSON)")
    parser.add_argument("--workspace-root", metavar="WS",
                        help="with --migrate-protection: anchor the list and the roster to WS, "
                             "as the generator does")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_CLEAN if exc.code in (0, None) else EXIT_USAGE

    def usage(msg: str) -> int:
        print(f"{PROG}: {msg}", file=sys.stderr)
        return EXIT_USAGE

    if args.self_test:
        return _self_test()
    if not (args.spec or args.migrate_protection or args.verify or args.rollback):
        return usage("one of --spec, --migrate-protection, --verify, --rollback or --self-test "
                     "is required")
    if not args.root:
        return usage("--root is required and has no default")
    if args.plan is not None and not args.apply:
        return usage("--plan is given only with --apply")
    if args.plan is not None and not _DIGEST_RE.match(args.plan):
        return usage("--plan takes the 64-hex digest a preview printed")
    if (args.map or args.workspace_root) and not args.migrate_protection:
        return usage("--map and --workspace-root are given only with --migrate-protection")
    if args.migrate_protection:
        if args.created_date:
            return usage("--created-date is given only with --spec")
        return migrate_main(args, usage)
    try:
        H = harness()
        if args.verify or args.rollback:
            if args.created_date:
                return usage("--created-date is given only with --spec")
            passed = ["--root", args.root]
            passed += ["--verify", args.verify] if args.verify else ["--rollback", args.rollback]
            if args.apply:
                passed.append("--apply")
            if args.plan:
                passed += ["--plan", args.plan]
            return H.main(passed)
        root = Path(args.root).expanduser()
        if not root.is_dir():
            return usage(f"--root {args.root} is not a folder")
        refusal = H.validate_root(root, "create")
        if refusal:
            return usage(refusal)
        root = root.resolve()
        created = _created_date(args.created_date)
        spec = load_spec(args.spec)
        run = build_run(root, spec, created)
    except Refusal as exc:
        return usage(str(exc))
    print(render_report(run, applying=args.apply))
    print(H.preview(run.plan))
    if run.plan.stops:
        return EXIT_FINDINGS
    if not args.apply:
        return EXIT_FINDINGS if run.unassigned or run.unreadable else EXIT_CLEAN
    if not args.plan:
        print("apply refused: --apply needs --plan <digest> from a preview")
        return EXIT_GATE
    try:
        res = H.apply(run.plan, plan_digest=args.plan)
    except H.RunInterrupted as exc:
        print(f"run {exc.run_id} was interrupted: {exc}. The lock is left in place: confirm no "
              f"run is in progress, delete {CONFIG_DIR}/{H.LOCK_NAME}, then run --rollback "
              f"{exc.run_id}.", file=sys.stderr)
        return EXIT_FINDINGS
    print("\n".join(res["lines"]))
    if res["exit"] != EXIT_CLEAN:
        return res["exit"]
    if (run.unassigned or run.unreadable) and res["verified"]:
        if run.unassigned:
            print(f"{len(run.unassigned)} record(s) still belong to no organization; add each "
                  f"to keys and run again (a Portfolio record you key clears its projects' own "
                  f"keys, so leave those projects out)")
        if run.unreadable:
            print(f"{len(run.unreadable)} owner key(s) cannot be read; repair each by hand, then "
                  f"run again (the migration harness will not re-key or clear it)")
        return EXIT_FINDINGS
    return EXIT_CLEAN


# --------------------------------------------------------------------------- #
# Self-test (function-level arms; the CLI is driven end to end by
# tests/test_add_organization.py).
# --------------------------------------------------------------------------- #

def _st_person_text(pid: str) -> str:
    return (f"---\nentity_type: Person\nperson_id: {pid}\nfull_name: \"{pid}\"\n"
            f"primary_role: \"Role\"\nlifecycle_state: active\n---\n# {pid}\n")


def _st_org_text(oid: str, pid: str) -> str:
    return (f"---\nid: {oid}\nentity_type: Organization\nlifecycle_state: active\n"
            f"organization_id: {oid}\norganization_name: \"Organization A\"\n"
            f"relationship: employer\noperator_person_id: {pid}\nprotection:\n  - kind: name\n"
            f"    value: \"Organization A\"\n    confidence: high\n---\n# {oid}\n")


_ST_PORTFOLIO = ("---\nentity_type: Portfolio\nportfolio_id: port-one\nlifecycle_state: active\n"
                 "---\n# Portfolio one\n")
_ST_PROJECT = "---\nentity_type: Project\nproject_id: proj-one\nportfolio_id: port-one\n---\n# One\n"


def _st_tree(base: Path, files: dict) -> Path:
    root = base / "projects"
    (root / CONFIG_DIR).mkdir(parents=True)
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    return root.resolve()


def _st_new_org(oid: str, pid: str, relationship: str = "employer", protection=None) -> dict:
    if protection is None:
        protection = [{"kind": "name", "value": "Organization A", "confidence": "high"}]
    return {"organization_id": oid, "organization_name": "Organization A",
            "relationship": relationship, "protection": protection,
            "operator_person": {"person_id": pid, "full_name": "Operator (synthetic)",
                                "primary_role": "Program manager"}}


def _st_keys_of(data: bytes) -> tuple:
    fd, tmp = tempfile.mkstemp(prefix="add-organization-read-", suffix=".md")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        return read_frontmatter(Path(tmp))
    finally:
        os.unlink(tmp)


def _self_test() -> int:
    results = []

    def arm(name):
        def wrap(fn):
            with tempfile.TemporaryDirectory(prefix="add-organization-selftest-") as tmp:
                try:
                    problems = fn(Path(tmp))
                except Exception as exc:     # a crash in an arm is that arm's failure
                    problems = [f"raised {type(exc).__name__}: {exc}"]
            results.append((name, problems))
            return fn
        return wrap

    def expect(problems, cond, msg):
        if not cond:
            problems.append(msg)

    def refused(spec, root=None, created="2026-07-01"):
        try:
            checked = validate_spec(spec)
            if root is not None:
                build_run(root, checked, created)
        except Refusal as exc:
            return str(exc)
        return None

    @arm("spec-refusals")
    def _(tmp):
        p = []
        good = {"spec_version": 1, "organizations": [_st_new_org("org-a", "person-a")]}
        clean = _st_tree(tmp / "clean", {})
        expect(p, refused(good, clean) is None, f"control: a complete spec was refused "
                                                f"({refused(good, clean)})")
        selfish = {"spec_version": 1, "organizations": [
            _st_new_org("org-s", "person-s", "self", [])]}
        expect(p, refused(selfish, clean) is None, "control: a self organization with no "
                                                   "protection entry was refused")
        missing = json.loads(json.dumps(good))
        del missing["organizations"][0]["relationship"]
        msg = refused(missing) or ""
        expect(p, "relationship" in msg and "V-ORG-03" in msg, f"a missing relationship: {msg!r}")
        for rel in EMPLOYER_OR_CLIENT:
            bare = {"spec_version": 1, "organizations": [_st_new_org("org-a", "person-a", rel, [])]}
            msg = refused(bare) or ""
            expect(p, "V-ORG-08" in msg, f"an {rel} with no protection entry: {msg!r}")
        msg = refused({"spec_version": 1, "organizations": [_st_new_org(NEUTRAL, "person-a")]}) or ""
        expect(p, "V-ORG-02" in msg, f"the reserved id: {msg!r}")
        twice = {"spec_version": 1, "organizations": [_st_new_org("org-a", "person-a"),
                                                      _st_new_org("org-a", "person-b")]}
        msg = refused(twice) or ""
        expect(p, "twice" in msg, f"a duplicate id in the spec: {msg!r}")
        held = _st_tree(tmp / "held", {"_config/org-a.md": _st_org_text("org-a", "person-z"),
                                       f"{PERSON_DIR}/person-z.md": _st_person_text("person-z")})
        msg = refused(good, held) or ""
        expect(p, "V-ORG-02" in msg, f"an id an existing record carries: {msg!r}")
        msg = refused({"spec_version": 1, "organizations": [{"organization_id": "org-q"}]},
                      clean) or ""
        expect(p, "names no Organization record" in msg, f"an adopt of an absent record: {msg!r}")
        taken = _st_tree(tmp / "taken", {f"{PERSON_DIR}/person-a.md": _st_person_text("person-a")})
        msg = refused(good, taken) or ""
        expect(p, "V-PER-02" in msg, f"a new person_id that exists: {msg!r}")
        msg = refused({"spec_version": 2, "organizations": good["organizations"]}) or ""
        expect(p, "spec_version" in msg, f"spec_version 2: {msg!r}")
        hashed = json.loads(json.dumps(good))
        hashed["organizations"][0]["organization_name"] = "Organization # A"
        expect(p, "'#'" in (refused(hashed) or ""), "a '#' in a name was admitted")
        msg = refused(dict(good, initiative_sponsor="Operator\nname")) or ""
        expect(p, "line break" in msg, f"a line break in initiative_sponsor: {msg!r}")
        two = _st_tree(tmp / "two", {
            "_config/org-a.md": _st_org_text("org-a", "person-a"),
            f"{PERSON_DIR}/person-a.md": _st_person_text("person-a"),
            "_config/port-one.md": _ST_PORTFOLIO, "proj-one/PROJECT.md": _ST_PROJECT})
        adopt_b = {"spec_version": 1, "organizations": [
            {"organization_id": "org-a"}, _st_new_org("org-b", "person-b")]}
        both = dict(adopt_b, keys={"_config/port-one.md": "org-a", "proj-one/PROJECT.md": "org-a"})
        msg = refused(both, two) or ""
        expect(p, "V-PRJ-12" in msg, f"a project key beside its Portfolio's: {msg!r}")
        expect(p, refused(dict(adopt_b, keys={"_config/port-one.md": "org-a"}), two) is None,
               "control: the Portfolio key alone was refused")
        msg = refused(dict(adopt_b, keys={f"{PERSON_DIR}/person-a.md": NEUTRAL}), two) or ""
        expect(p, "V-OWN-02" in msg, f"neutral mapped to a Person: {msg!r}")
        lone = _st_tree(tmp / "lone", {"_config/org-z.md": (
            "---\nentity_type: \"Organization\"   # near-miss\norganization_id: org-z\n---\n")})
        msg = refused(good, lone) or ""
        expect(p, "cannot read" in msg and "org-z.md" in msg,
               f"a one-candidate defect beside a new organization: {msg!r}")
        return p

    @arm("render-shape")
    def _(tmp):
        p = []
        spec = validate_spec({"spec_version": 1, "organizations": [_st_new_org("org-a", "person-a")]})
        person = dict(spec["entries"][0]["org"]["operator_person"], email="operator@example.com")
        pdata = render_person(person, "2026-07-01")
        odata = render_organization(spec["entries"][0]["org"], "person-a", "2026-07-01")
        repo = TOOLS_DIR.parents[2]
        template, tstatus = read_frontmatter(repo / "operations/templates/person-entity-template.md")
        fixture, fstatus = read_frontmatter(
            TOOLS_DIR / "tests/fixtures/portfolio-composer-two-organization/_config/org-a.md")
        expect(p, tstatus == "ok" and fstatus == "ok", "the template or the fixture did not read")
        tkeys = {k for k in template if not k.startswith("#")}
        H = harness()
        for label, data, want in (("Person", pdata, tkeys - {H.KEY}), ("Organization", odata, set(fixture))):
            scalars, status = _st_keys_of(data)
            expect(p, status == "ok", f"the {label} renders no frontmatter")
            expect(p, set(scalars) == want, f"{label} keys {sorted(set(scalars) ^ want)} differ "
                                            f"from the reference")
            block = data.decode("utf-8").split("\n---\n", 1)[0]
            expect(p, "#" not in block, f"the {label} frontmatter carries a '#'")
            expect(p, H.KEY not in scalars, f"the {label} create body carries the owner key")
        expect(p, H.KEY in tkeys, "control: the template carries no owner key to subtract")
        root = _st_tree(tmp, {})
        run = build_run(root, spec, "2026-07-01")
        expect(p, not run.plan.stops, f"the harness refused the rendered creates: {run.plan.stops}")
        return p

    @arm("plan-order")
    def _(tmp):
        p = []
        H = harness()
        root = _st_tree(tmp, {})
        spec = validate_spec({"spec_version": 1, "organizations": [_st_new_org("org-a", "person-a")]})
        run = build_run(root, spec, "2026-07-01")
        expect(p, [rel for rel, _d in run.plan.creates] ==
               [f"{PERSON_DIR}/person-a.md", "_config/org-a.md"], "creates are not Person, then "
                                                                   "Organization")
        changes = [c for a in run.plan.acts for c in a.changes]
        expect(p, [(c.path, c.op, c.value, c.write_class) for c in changes] ==
               [(f"{PERSON_DIR}/person-a.md", "set", "org-a", "owner-key")],
               f"the only change is not the Person's key: {changes}")
        res = H.apply(run.plan, plan_digest=H.digest(run.plan))
        expect(p, res["exit"] == 0 and res["verified"], f"apply: {res['lines']}")
        events = [json.loads(line) for line in
                  (root / CONFIG_DIR / H.JOURNAL_NAME).read_text().splitlines()]
        order = [(e["event"], e.get("path")) for e in events
                 if e["event"] in ("created", "changed")]
        expect(p, order == [("created", f"{PERSON_DIR}/person-a.md"),
                            ("created", "_config/org-a.md"),
                            ("changed", f"{PERSON_DIR}/person-a.md")],
               f"journal order {order}")
        expect(p, all(e.get("producer") == H.CREATE_PRODUCER for e in events),
               "an event names another producer")
        again = build_run(root, spec, "2026-07-01")
        expect(p, again.empty and not again.plan.stops, f"a re-run plans again: {again.plan}")
        return p

    @arm("sponsor-from-spec")
    def _(tmp):
        p = []
        files = {"_config/org-a.md": _st_org_text("org-a", "person-a"),
                 f"{PERSON_DIR}/person-a.md": _st_person_text("person-a"),
                 f"{PERSON_DIR}/person-s.md": _st_person_text("person-s"),
                 "_pmo/initiatives/init-open.md": (
                     "---\nentity_type: Strategic Initiative\nlifecycle_state: active\n"
                     "sponsor: person-s\n---\n# Open\n")}
        root = _st_tree(tmp, files)
        base = {"spec_version": 1, "organizations": [
            {"organization_id": "org-a"}, _st_new_org("org-b", "person-b")]}
        text = "Operator (synthetic)"
        run = build_run(root, validate_spec(dict(base, initiative_sponsor=text)), "2026-07-01")
        moves = [c for a in run.plan.acts for c in a.changes if c.write_class == "initiative-sponsor"]
        expect(p, sorted((c.op, c.field, c.value) for c in moves) ==
               [("clear", "sponsor", None), ("set", "sponsor_external", text)],
               f"the sponsor act is not the spec's text: {moves}")
        expect(p, not run.plan.stops, f"the harness refused the sponsor act: {run.plan.stops}")
        bare = build_run(root, validate_spec(base), "2026-07-01")
        expect(p, not [c for a in bare.plan.acts for c in a.changes
                       if c.write_class == "initiative-sponsor"],
               "a sponsor moved with no initiative_sponsor in the spec")
        expect(p, any("left uncovered" in line for line in bare.report),
               "the uncovered initiative was not reported")
        return p

    @arm("single-org-keys-ignored")
    def _(tmp):
        p = []
        root = _st_tree(tmp, {"_config/port-one.md": _ST_PORTFOLIO,
                              "proj-one/PROJECT.md": _ST_PROJECT})
        spec = validate_spec({"spec_version": 1, "organizations": [_st_new_org("org-a", "person-a")],
                              "keys": {"_config/port-one.md": "org-a"}})
        run = build_run(root, spec, "2026-07-01")
        paths = [c.path for a in run.plan.acts for c in a.changes]
        expect(p, run.h_after == 1, f"h_after {run.h_after}")
        expect(p, paths == [f"{PERSON_DIR}/person-a.md"], f"changes beyond the Person: {paths}")
        expect(p, any(line.startswith("keys ignored") for line in run.report),
               "the ignored keys were not reported")
        expect(p, run.unassigned == [], f"a list at one organization: {run.unassigned}")
        return p

    @arm("no-direct-key-write")
    def _(tmp):
        p = []
        source = Path(__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        docs = {id(n.body[0].value) for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
        allowed = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
                if name in ("Change", "get"):
                    allowed |= {id(n) for n in ast.walk(node)}
        key = harness().KEY
        tests = [fn for fn in ast.walk(tree)
                 if isinstance(fn, ast.FunctionDef) and fn.name == "_self_test"]
        hits = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr == "KEY":
                hits += 1
                line = node.lineno
                if id(node) not in allowed and not any(
                        fn.lineno <= line <= fn.end_lineno for fn in tests):
                    p.append(f"line {line}: the owner key is named outside a Change or a read")
            if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                    and id(node) not in docs and key in node.value):
                p.append(f"line {node.lineno}: the owner key is spelled as a literal")
        expect(p, hits >= 2, f"control: only {hits} owner-key references found")
        expect(p, len(tests) == 1, "control: the self-test function was not found")
        return p

    @arm("harness-api-guard")
    def _(tmp):
        p = []
        H = harness()
        real = H.API_VERSION
        try:
            H.API_VERSION = real + 1
            try:
                harness()
                p.append("a harness serving another API version was accepted")
            except Refusal as exc:
                expect(p, "version" in str(exc), f"refusal text {exc}")
        finally:
            H.API_VERSION = real
        expect(p, harness() is H, "control: the version-1 harness was refused")
        return p

    @arm("migrate-protection-classes")
    def _(tmp):
        """Pure functions only: no path is resolved and no roster, list or record is read."""
        p = []
        G = generator()
        fold = G.ascii_fold
        block = _render_protection([{"kind": "domain", "value": "first-domain.example",
                                     "confidence": "fuzzy"}])
        org = render_organization({"organization_id": "organization-a",
                                   "organization_name": "Organization A",
                                   "relationship": "employer",
                                   "protection": [{"kind": "domain",
                                                   "value": "first-domain.example",
                                                   "confidence": "fuzzy"}]},
                                  "person-a-001", "2026-07-01").decode("utf-8")
        expect(p, "protection:\n" + "\n".join(block) + "\n" in org
               and all(line[:1] == " " for line in block),
               f"render_organization does not write the indented _render_protection block: {block}")
        names = {"example-client": "Example Client", "organization-a": "Organization A"}
        entries = [("example-client", "domain", "second-domain.example", "fuzzy"),
                   ("organization-a", "alias", "Shared Alias", "fuzzy"),
                   ("example-client", "alias", "shared alias", "high")]
        kw = dict(owned={"second-domain.example"}, placed={"Person A"}, filtered={"Abcd"},
                  names=names, entries=entries, fold=fold)
        cases = (("second-domain.example", ("owned", None)), ("Person A", ("roster", None)),
                 ("ABCD", ("filtered", None)), ("Padded ", ("refused", None)),
                 ("a\udcff", ("refused", None)), ("organization a", ("matched", "organization-a")),
                 ("SECOND-DOMAIN.EXAMPLE", ("matched", "example-client")),
                 ("SHARED ALIAS", ("ambiguous", None)), ("sample-alias.example", ("unowned", None)))
        for line, want in cases:
            got = classify_line(line, **kw)
            expect(p, got[:2] == want, f"{line!r}: {got[:2]}, not {want}")
        expect(p, classify_line("organization a", **kw)[2:] == ("name", "high")
               and classify_line("SECOND-DOMAIN.EXAMPLE", **kw)[2:] == ("domain", "fuzzy"),
               "a name match is not kind name / high, or an entry match not the entry's own")
        first = dict(kw, owned={"Person A"}, filtered={"person a"})
        expect(p, classify_line("Person A", **first)[0] == "owned",
               "first match: owned does not win over roster and filtered")
        found = flat_list_entries(b"# comment\nOne\n\n  # indented comment\nTwo\n", G.COMMENT_OR_BLANK)
        expect(p, found == [(2, "One"), (5, "Two")], f"physical line numbers: {found}")
        head_of = {"example-client": "example-client", "organization-a": "organization-a"}
        classes = {1: ("owned", None, None, None), 2: ("unowned", None, None, None)}
        rows = {1: {"organization": "organization-a", "kind": "name", "confidence": "high"},
                2: {"organization": "unknown-organization", "kind": "name", "confidence": "high"},
                3: {"organization": "organization-a", "kind": "name", "confidence": "high"}}
        got = map_problems(rows, classes, head_of)
        expect(p, len(got) == 3 and all(f"line {n}" in got[n - 1] for n in (1, 2, 3))
               and not any("organization-a" in g or "unknown-organization" in g for g in got),
               f"map refusals do not name their line, or name an organization: {got}")
        expect(p, not map_problems({2: rows[1]}, classes, head_of),
               "control: a row mapping an unowned line to a head is refused")
        run = MigrateRun()
        run.ordinal = {"example-client": 1, "organization-a": 2}
        run.lines = [(1, "matched", "organization-a"), (2, "mapped", "example-client"),
                     (3, "filtered", None), (4, "unowned", None)]
        run.receiving, run.missing = ["example-client", "organization-a"], [1]
        report = render_migration_report(run)
        expect(p, "line 1: matched → organization 2" in report and "line 3" in report,
               f"control: the report lacks its lines: {report}")
        expect(p, not any(t in report for t in ("organization-a", "example-client",
                                                "Organization A", "Example Client")),
               f"the report names an organization: {report}")
        expect(p, run.findings, "an unowned line and a missing head are not findings")
        return p

    failed = 0
    for name, problems in results:
        if problems:
            failed += 1
            print(f"FAIL {name}: " + "; ".join(problems))
        else:
            print(f"PASS {name}")
    print(f"{PROG} self-test: {len(results) - failed}/{len(results)} arms pass")
    return EXIT_FINDINGS if failed else EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
