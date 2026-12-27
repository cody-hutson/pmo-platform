#!/usr/bin/env python3
"""compose-portfolio.py — deterministic PORTFOLIO.md composer (#1771).

The fourth link in the doc-warehouse deploy-tool family. It reads the per-project
rollup entities that `ppm-agent` emits and renders the Part-A `PORTFOLIO.md`
sections (S1-S8 + meta) as markdown, deterministically, so the portfolio dashboard
is composed FROM typed fields — not hand-synthesized prose that silently drifts
(the "watermelon" green-outside/red-inside failure mode the rollup discipline
guards against). It is the execution engine for the §4 section-schema map of
`core/standards/portfolio-writeback-contract.md`.

    stamp-node-frontmatter.py      -> stamps the 11-field node core (vertices)
    backfill-relationship-edges.py -> emits relationships[] edges (edges)
    build-doc-index.py             -> materializes the queryable SQLite index
    compose-portfolio.py (THIS)    -> composes PORTFOLIO.md from rollup entities

HYBRID INPUT MODEL (the verified C2 finding, ADR-062 spirit). The shipped SQLite
`portfolio-rollup` query (`build-doc-index.py`) returns document-ecosystem
aggregates (per-project file / orphan counts), NOT the 7-field project-health
contract. So the 7 fields do NOT live in the index. This composer therefore:
  * reads the 7 contract fields from each rollup entity's FRONTMATTER
    (`_frontmatter.read_frontmatter` for the scalars — the F1 shared reader —
    plus a block-aware parse for the structured array/object fields, mirroring
    build-doc-index.py's builder-local `_parse_nested_blocks` idiom); and
  * discovers rollup entities by a DETERMINISTIC sorted-POSIX scan of `--root`
    (selecting frontmatter `entity_type == "Project Rollup (composed)"` — the
    value `operations/templates/project-rollup-template.md` stamps). Sorted
    enumeration is the identical determinism guarantee build-doc-index.py gets
    from "discovered files sorted by relative POSIX path"; it needs no pre-built
    binary index, so the composer is self-contained and self-testable.
The SQLite index's SUPPLEMENTARY doc-health strip (orphan/domain counts, OQ-1) is
DEFERRED per the Collective-Review scope-lock (this release — `pda-rollup-and-portfolio`
— is kept to the 7-field project-health scope); it is the documented seam where the
index would wire in.

STALENESS ANCHOR (pinned by the contract §3, XC-1 reconciliation). Age is
`--as-of - last_published` in BUSINESS days. Production is invoked with
`--as-of=today` (weekly-status-rollup Section 6 passes today); the fixed
`max(last_published)` form is scoped ONLY to `--self-test`, so the committed
fixture output is byte-reproducible. `> 3 bd` renders `[STALE]` inline; `> 5 bd`
auto-degrades the field (the health-score layer treats an auto-degraded field as
not-Green). The two threshold VALUES are owned by the portfolio health-score work
item (#276) and consumed here as the two module constants below — #276 tunes them
without touching composer core.

DETERMINISM (idempotency AC — double-run byte-identical on unchanged input).
  1. Projects are sorted by `project_id` (kebab slug) — filesystem discovery order
     is never trusted.
  2. Intra-field list order is the AUTHORED frontmatter order (a pure function of
     the file's bytes, hence identical across two runs of unchanged input; it also
     preserves author-intended priority, e.g. most-severe-risk-first, which the
     7-field contract carries no severity field to reconstruct).
  3. NO wall-clock is rendered into the body. The only datetime emitted is the
     stored `last_published`; `[STALE]` is computed against the fixed `--as-of`
     anchor (a pure function of `(as_of, last_published)`), never `date.today()`
     mid-render. This is the specific guard against the SQLite `staleness` query's
     query-time clock when a freshness signal is persisted into an artifact.
  4. Canonical serialization: fixed section order, fixed column order, `utilization`
     at `{:.2f}`, LF newlines, single trailing newline, no locale formatting.
  5. `--self-test` runs the composer twice on the committed fixture and
     SHA-256-compares (the build-doc-index.py AC2 idiom).

SCHEMA-AGNOSTIC SECTION REGISTRY. The composer core iterates a declarative
`SECTION_REGISTRY` and hard-codes no section shape. #276 (health-section detail)
and #1169 (S6 risk fill) inject by adding / editing registry entries and their
render callables — the compose() core loop is untouched. See the EXTENSION SEAM
banner above SECTION_REGISTRY.

CIAC-4 STAGING (structural). Output goes to STDOUT by default (a pure filter — no
file write). `--out <path>` fail-loud REJECTS any path with a `projects` component
(the Layer-2, Cowork-owned tree). The composer NEVER writes into `projects/`;
weekly-status-rollup Section 6 stages the output at its existing human-in-the-loop
checkpoint and the Cowork writer performs the write to the served portfolio's composed
file (contract §7 Portfolio scoping: `projects/_config/<portfolio_id>/PORTFOLIO.md`, or
`projects/_config/PORTFOLIO.md` on an install with no Portfolio record).

PORTFOLIO SCOPING (contract §7). With `--portfolio S` the composer serves ONE portfolio:
it reads the Portfolio records in `<root>/_config/` and in one slug-named folder
below it, never its `releases/` folder (located by `entity_type: Portfolio`, never by
filename — except that a composed PORTFOLIO.md is never a record; the composer's
config-folder read, on the shared is_corpus_path predicate; not a node-corpus walker
of its own), selects S's member rollups AFTER discovery (discover_rollups is untouched),
and renders them. The body
never names a portfolio, so a single-portfolio install composes the bytes it composed
before §7. A scoped run is REFUSED (exit 2) at a root holding no active Portfolio
record — a narrowed root cannot serve a portfolio — and an unscoped run is refused at a
root that holds one. The composer limb of §7 binds only when the composer runs: the
production caller is weekly-status-rollup Section 6, operator-driven. The config
folder is the literal `<root>/_config/` (CONFIG_DIRNAME). The platform declares the
operations config home relocatable (operator.toml `[paths]`, the projects-config-path
key), but no code reads that override yet; this composer is one of its consumers to
wire when one does.

ORGANIZATION TIER (contract §8). §8 is implemented here, and the self-test's organization
arms are its implementing check. Organization records are read by the same bounded
config-folder walk as Portfolio records. With zero or one organization (counted by
supersession-chain head) the tier is inert: no owner key is read and every byte is what
it was without Organization records. With two or more, the served portfolio's record
names the served organization (an unscoped run serves the one active organization), and
projects of any other organization, with no organization, or whose deciding key is
unreadable are excluded, masked and reported. What a run prints on stderr counts another
organization's ids and never names them, and a closed or archived organization's own run
counts its own too (IdRule, §8.5). A run stops (exit 2) only on un-migrated
organization data: two or more organizations and no shared record carrying an owner key.
The module-level functions discover_organization_records, organization_heads,
discover_portfolio_records, portfolio_owner_keys, owner_key_disposition,
shared_record_class, project_organization, project_portfolio,
discover_shared_records, organization_stop, effective_portfolio, naming_rule and
ended_owner are a binding API:
the migration harness, the add-organization tool, the per-path organization resolver
and the per-run organization resolver load them by path.

ORGANIZATION-LEVEL RUN (contract §8.3). With --organization O the composer composes one
organization-level roll-up: the union of the member sets of every active portfolio whose
record's owner key resolves to O's chain head (at zero or one organization, every active
portfolio), each selected exactly as that portfolio's own --portfolio run selects it, so
the organization roll-up agrees with the portfolio roll-ups beneath it. It masks only
references to rollups outside that union, halts on field drift in a member, composes
nothing for a closed or archived O when there are two or more organizations (below two
no lifecycle state is read), and is never a PORTFOLIO.md. A caller resolves O; the
composer composes it and never loads the per-run organization resolver.

Stdlib-only, Python 3.9 (`/usr/bin/python3`). Imports the shared `_frontmatter.py`
reader (F1 consistency); the structured-field block parse is composer-local.

CLI:
  --root PATH        corpus / projects root to scan for rollup entities (required for compose)
  --as-of ISO        staleness anchor date YYYY-MM-DD (default: today);
                     --self-test pins max(last_published) for byte-reproducibility
  --out PATH         write composed markdown to PATH (rejects any path under projects/);
                     default is stdout
  --portfolio ID     serve this portfolio_id only (contract §7 Portfolio scoping);
                     required at a root whose _config/ holds an active Portfolio record
  --organization ID  compose the organization-level roll-up for this organization_id: every
                     portfolio it owns (contract §8.3); never with --portfolio
  --self-test        run the committed-fixture assertions and exit

Exit codes (fail-loud family contract; #1771-F1 separates [STALE] from drift):
  0  clean run  — INCLUDING a run that renders [STALE]/degrade markers ([STALE] is a
                  display state, NOT an error), and a run that excludes rollups
                  outside the served portfolio (reported on stderr, §7)
  1  contract drift ONLY — a rollup field whose value TYPE violates the contract
                  (or a missing required field); the composer HALTS, emits no body.
                  Join-key drift (project_id / portfolio_id) halts EVERY run; field
                  drift halts a scoped run only when it sits in a member rollup; an
                  organization-level run halts on field drift in any member. A damaged
                  rollup of a closed or an archived organization halts nothing: every
                  run sets it aside and counts it (§8.5)
  2  usage or configuration error — bad / missing flags, an --out path under
                  projects/, or a §7 configuration error: --portfolio at a root holding
                  no active Portfolio record, an id naming no active record, an unnamed
                  run at a root that holds one, an unmigrated layout, a malformed record,
                  a composed PORTFOLIO.md carrying a Portfolio record, one portfolio_id in
                  conflicting states, a reserved portfolio_id, or a root with no active record
                  whose rollups name two or more portfolios; or a §8 error — a malformed
                  Organization record among two or more (a lone one is reported and not
                  read), or un-migrated organization data (the one organization-tier stop);
                  or an organization-level refusal — --organization with --portfolio, at a
                  root holding no active Portfolio record, beside an unmigrated layout,
                  under the one stop, or naming a value that is empty, not a slug, neutral,
                  or no Organization record
  3  path-unresolvable — --root does not resolve, or --out's parent does not exist
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import importlib.util
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

# The ONE shared frontmatter reader (F1). This file lives beside it in
# core/deploy/tools/; the sys.path insert makes --self-test / direct invocation robust.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _frontmatter import read_frontmatter, _strip_quotes, is_corpus_path  # noqa: E402

# --------------------------------------------------------------------------- #
# Contract constants (core/standards/portfolio-writeback-contract.md §2/§3).
# --------------------------------------------------------------------------- #

# The frontmatter marker the rollup template stamps (operations/templates/
# project-rollup-template.md `entity_type`). Discovery keys on THIS value — the
# Stage-5 index-discovery key `type='project-rollup'` is superseded here because
# the shipped template carries `entity_type: Project Rollup (composed)`, not a
# `type:` field.
ROLLUP_ENTITY_TYPE = "Project Rollup (composed)"

# The rollup's JOIN KEY to its Project record (contract §2; project-schema.md
# § Project-identity resolution rule). It is READ and VALIDATED, never defaulted:
# an absent or empty `project_id` is contract drift (-> exit 1), not a value to be
# synthesized. The `id:` frontmatter key is NOT a fallback for it -- the shipped
# template stamps `id: {{PROJECT_ID}}-rollup`, so falling back to `id` yields a
# WRONG join key rather than a missing one, and the rel-path fallback below it
# yielded a filename. Both fallbacks are removed; see read_rollup().
JOIN_KEY_FIELD = "project_id"

# The 7 contract fields (§2). Two scalars + five structured (3 lists + 2 objects).
SCALAR_FIELDS = ("status", "last_published")
LIST_FIELDS = ("top_risks", "key_dependencies", "cross_project_conflicts")
OBJECT_FIELDS = ("capacity_signal", "milestone_delta")
CONTRACT_FIELDS = SCALAR_FIELDS + LIST_FIELDS + OBJECT_FIELDS  # all 7 required

RAG_VALUES = ("green", "yellow", "red")
RAG_GLYPH = {"green": "\U0001F7E2", "yellow": "\U0001F7E1", "red": "\U0001F534"}

# The five S2 Health-Indicator dimensions, as (label, backing metric, §2 field).
#
# SSOT is portfolio-writeback-contract.md §4.1; this tuple is that mapping's
# EXECUTION FORM, not a second copy of its meaning. Two rules ride on it:
#
#   §4.1 R1 — a third field of None means NO §2 contract field carries this
#             dimension, so the cell renders UNSOURCED_CELL. It never borrows
#             another dimension's value and never borrows the composed project
#             RAG. Five labels carrying one scalar present a single signal as
#             five corroborating ones.
#   §4.1 R3 — backing arrives WITH its producer. Adding a backing field is a §2
#             CONTRACT change first and a row edit here second, never the
#             reverse; a row pointed at a field §2 does not declare would make
#             this table read as delivered when it is not.
#
# Every third field is None today. That is the honest state, not an oversight:
# no §2 field carries any of these five, which is why the render says so.
HEALTH_DIMENSIONS = (
    ("Schedule",     "Schedule Performance Index (SPI)",   None),
    ("Scope",        "Scope",                              None),
    ("Quality",      "Risk + Integration Risk (composed)", None),
    ("Stakeholders", "Stakeholder Engagement (optional)",  None),
    ("Integration",  "Integration Risk",                   None),
)
UNSOURCED_CELL = "UNSOURCED"

# The declared shape of `project_id`. ADR-179 D2 makes project_id the namespace
# root and sole join key; D1's grammar gives its PROJECT production as this
# kebab slug.
#
# It is VALIDATED, not merely presence-checked, and the reason is the shared
# reader's frozen F-4: a "#" in a value is CONTENT, so a line reading
# `project_id: proj-alpha   # renamed` resolves to the WHOLE string including the
# comment. That is a WRONG join key, not a missing one -- the class a presence
# check is structurally unable to see, because the value is present and
# non-empty. The consumer that declares a shape is the only site able to tell a
# polluted value from a legitimate one, so this is where the constraint lives
# rather than in the shared parser (see the new ADR on frontmatter laxity).
#
# FUTURE HOME: ADR-179 D1 declares ENTITY_REF_RE once, in
# core/schemas/entity-field-schemas.md, "cited, never restated". That delivery
# child has not landed (measured: the literal appears in the ADR alone). Re-point
# this local declaration at the shared grammar when it ships.
PROJECT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

# Contract §7 Portfolio scoping. The rollup's PORTFOLIO key sits BESIDE project_id
# and OUTSIDE the seven §2 fields, and it is OPTIONAL: an ABSENT key means "this
# project names no portfolio". A PRESENT-but-empty key, a PRESENT-but-polluted key
# and a near-miss key NAME are JOIN-KEY drift (exit 1, every run halts: membership is
# undecidable; §8.5 sets one case aside), never "absent". Same kebab-slug grammar as project_id.
PORTFOLIO_KEY_FIELD = "portfolio_id"
PORTFOLIO_ID_RE = PROJECT_ID_RE
PORTFOLIO_ENTITY_TYPE = "Portfolio"     # a Portfolio record's type key (project-schema.md S2)
PORTFOLIO_STATES = ("active", "archived")  # V-PORT-04 Axis-1
CONFIG_DIRNAME = "_config"              # Portfolio records are read under <root>/_config/
ROOT_COMPOSED_NAME = "PORTFOLIO.md"     # <root>/_config/PORTFOLIO.md = the no-record layout
RESERVED_PORTFOLIO_IDS = ("releases",)  # the config folder's own child folder (contract §7.5)

# Contract §8 Organization tier. An Organization record is read where a Portfolio record
# is (§7.1's bounded walk) and located by `entity_type` exactly; the owner key is the
# bare `organization_id` (entity-field-schemas.md § 3.0d), on the same slug grammar.
ORGANIZATION_ENTITY_TYPE = "Organization"
ORGANIZATION_STATES = ("active", "closed", "archived")   # V-ORG-10 Axis-1
ORGANIZATION_ID_FIELD = "organization_id"
OWNER_KEY_FIELD = "owner_org_id"
OWNER_KEY_RE = PROJECT_ID_RE
NEUTRAL_OWNER = "neutral"          # the reserved literal: belongs to no organization (§ 3.0d)
SUPERSEDES_TYPE = "SUPERSEDES"     # the relationships[] verb; `supersedes:` is its scalar carrier
# §8.1: what may stand before a late frontmatter fence and still leave the file recognisable: blank
# lines and a byte-order mark. ASCII whitespace only, so the shell count reads it the same way.
FRONTMATTER_LEAD = "\ufeff \t\r\n\f\v"
SHARED_ENTITY_TYPES = ("Person", "System", "Vendor")   # keyed directly (§ 3.0d), beside Portfolio
SHARED_PAGE_DIRNAME = "_pmo"       # a non-entity shared page lives under this first segment

# Per-structured-field required sub-keys (shape validation for drift detection).
# HARD-required = the item-identity keys below (a missing one is structural drift ->
# exit 1 halt). `owner` / `mitigation` on the two risk-bearing legs (top_risks,
# cross_project_conflicts) are DELIBERATELY NOT hard-required: a row missing one
# renders the S6 `[DRIFT: incomplete risk record — <field> missing]` repair flag
# inline (contract §2 "flagged for repair"; weekly-status-rollup §3.6/§6) and STILL
# composes (exit 0) — a soft render-flag, NOT the exit-1 halt reserved for TYPE /
# structural violations. This is the reconciliation that makes the composer's S6
# render consistent with the SKILL.md S6 shell (which renders — never halts — the
# incomplete-risk repair flag).
LIST_ITEM_KEYS = {
    "top_risks": ("risk",),
    "key_dependencies": ("from", "to", "state"),
    "cross_project_conflicts": ("conflict", "projects_affected"),
}
OBJECT_KEYS = {
    "capacity_signal": ("utilization", "gap_rag"),
    "milestone_delta": ("next_milestone", "target", "state"),  # `actual` optional
}
TOP_RISKS_MAX = 5  # §2: top_risks[] is `≤ 5`

# Staleness thresholds in BUSINESS days. VALUES OWNED BY #276 (portfolio
# health-score) — consumed here. #276 tunes these two constants without touching
# composer core (the parameterization seam).
STALE_THRESHOLD_BD = 3     # age > 3 bd -> render [STALE] inline
DEGRADE_THRESHOLD_BD = 5   # age > 5 bd -> auto-degrade (health-score: not-Green)

STALE_MARKER = "[STALE]"
# Contract §7: in a served portfolio's output, a member's cross-project reference to
# a DISCOVERED rollup outside that portfolio renders this marker in its place.
OTHER_PORTFOLIO_REF = "[OTHER PORTFOLIO]"
DEGRADE_MARKER = "[STALE:DEGRADED]"


# --------------------------------------------------------------------------- #
# Errors.
# --------------------------------------------------------------------------- #

class ContractDrift(Exception):
    """A rollup field whose value TYPE violates the contract (or a missing
    required field). Raised during read/validate; surfaced as exit 1 (halt)."""


class PortfolioScopeError(Exception):
    """A contract §7 or §8 configuration or calling error (no active record for a scoped
    run, an unnamed run on a scoped root, an unmigrated layout, a malformed or near-miss
    Portfolio record; a malformed Organization record among two or more, or the one
    organization-tier stop: un-migrated organization data). Surfaced as exit 2; the
    composer emits no body. For damaged Portfolio records with two or more organizations,
    `damaged` holds `[(organization_id, rel, defect)]` for each one whose own key names its
    organization. The message counts those of a closed or archived one (contract §8.5), so
    only the act that the organization itself was named for may print them."""
    damaged = ()


# --------------------------------------------------------------------------- #
# Frontmatter block-aware parse (the structured fields the shared reader skips).
# Mirrors build-doc-index.py `_parse_nested_blocks` — generalized to also capture
# block mappings and the inline (flow) forms of the same fields.
# --------------------------------------------------------------------------- #

def _frontmatter_body(doc_path: Path) -> str:
    """The raw text between the two `---` fences (empty string if none)."""
    text = doc_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    body: list = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        body.append(line)
    return "\n".join(body)


def _parse_flow_list(raw: str) -> list:
    """`[a, b, c]` or `a, b` -> [tokens]. Scalars are quote-stripped."""
    s = raw.strip()
    if not s or s == "[]":
        return []
    s = s[1:-1] if (s.startswith("[") and s.endswith("]")) else s
    return [_strip_quotes(t.strip()) for t in s.split(",") if t.strip()]


def _parse_flow_map(raw: str) -> dict:
    """`{k: v, k2: v2}` -> {k: v}. Values quote-stripped; nested flow list kept."""
    s = raw.strip()
    if s.startswith("{") and s.endswith("}"):
        s = s[1:-1]
    out: dict = {}
    for part in _split_top_level(s):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        k = k.strip()
        v = v.strip()
        if not k:
            continue
        out[k] = _parse_flow_list(v) if v.startswith("[") else _strip_quotes(v)
    return out


def _split_top_level(s: str) -> list:
    """Split a flow-mapping body on commas that are NOT inside a `[...]` list."""
    parts: list = []
    depth = 0
    cur = ""
    for ch in s:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur)
    return parts


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def parse_structured_fields(body: str, wanted: tuple) -> dict:
    """Parse the structured contract fields from a frontmatter body.

    Handles, per top-level key, three authoring styles:
      * block list-of-objects  (`key:` then `  - a: x` / `    b: y` items)
      * block mapping          (`key:` then `  a: x` / `  b: y`)
      * inline flow            (`key: [a, b]` or `key: {a: x, b: y}`)
    Returns {field: list|dict} for each field in `wanted` that is present.
    Deterministic: list order = authored order; dict built in read order.
    """
    lines = body.splitlines()
    out: dict = {}
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        # A top-level key is flush-left `key:` (not a list item, has a colon).
        if not line or line[:1].isspace() or stripped.startswith("-") or ":" not in line:
            i += 1
            continue
        key = line.split(":", 1)[0].strip()
        inline = line.split(":", 1)[1].strip()
        if key not in wanted:
            i += 1
            continue
        # Inline flow forms resolve on the key line itself.
        if inline:
            if inline.startswith("["):
                out[key] = _parse_flow_list(inline)
            elif inline.startswith("{"):
                out[key] = _parse_flow_map(inline)
            else:
                out[key] = _strip_quotes(inline)  # scalar (unexpected for these, kept)
            i += 1
            continue
        # Block form: collect the indented child lines under this key.
        base = _indent(line)
        j = i + 1
        child: list = []
        while j < n:
            nxt = lines[j]
            if nxt.strip() and _indent(nxt) <= base and not nxt.lstrip().startswith("-"):
                break  # next flush-left/shallower key closes the block
            if nxt.strip():
                child.append(nxt)
            j += 1
        out[key] = _parse_block_children(child)
        i = j
    return out


def _parse_block_children(child: list) -> object:
    """A block child set is either a list (items lead with `- `) or a mapping."""
    if any(ln.lstrip().startswith("- ") for ln in child):
        return _parse_block_object_list(child)
    return _parse_block_mapping(child)


def _parse_block_mapping(child: list) -> dict:
    out: dict = {}
    for ln in child:
        s = ln.strip()
        if ":" not in s:
            continue
        k, v = s.split(":", 1)
        k = k.strip()
        v = v.strip()
        if not k:
            continue
        out[k] = _parse_flow_list(v) if v.startswith("[") else _strip_quotes(v)
    return out


def _parse_block_object_list(child: list) -> list:
    """Block list where each `- ` starts an object; deeper `k: v` lines add to it.
    A `- item` with no colon is a scalar list item."""
    out: list = []
    cur: dict = {}
    have = False
    for ln in child:
        s = ln.strip()
        if s.startswith("- "):
            if have:
                out.append(cur)
            cur = {}
            have = True
            rest = s[2:].strip()
            if ":" in rest:
                k, v = rest.split(":", 1)
                cur[k.strip()] = _parse_flow_list(v.strip()) if v.strip().startswith("[") \
                    else _strip_quotes(v.strip())
            elif rest:
                out.append(rest)   # scalar list item
                have = False
                cur = {}
        elif ":" in s and have:
            k, v = s.split(":", 1)
            cur[k.strip()] = _parse_flow_list(v.strip()) if v.strip().startswith("[") \
                else _strip_quotes(v.strip())
    if have:
        out.append(cur)
    return out


# --------------------------------------------------------------------------- #
# Rollup entity model + read/validate (drift detection = exit 1).
# --------------------------------------------------------------------------- #

class Rollup:
    """One per-project rollup entity: `project_id` + the 7 validated contract fields."""

    __slots__ = ("project_id", "rel_path", "status", "last_published", "top_risks",
                 "key_dependencies", "cross_project_conflicts", "capacity_signal",
                 "milestone_delta", "portfolio_id")

    def __init__(self, project_id, rel_path, fields, portfolio_id=None):
        self.project_id = project_id
        self.rel_path = rel_path
        self.portfolio_id = portfolio_id   # None = absent key (contract §7)
        self.status = fields["status"]
        self.last_published = fields["last_published"]
        self.top_risks = fields["top_risks"]
        self.key_dependencies = fields["key_dependencies"]
        self.cross_project_conflicts = fields["cross_project_conflicts"]
        self.capacity_signal = fields["capacity_signal"]
        self.milestone_delta = fields["milestone_delta"]


def _parse_iso_date(value: str) -> date:
    """Parse the date portion of an ISO 8601 datetime (`YYYY-MM-DD[...]`)."""
    return date.fromisoformat(value.strip()[:10])


def _project_id_drift(project_id: str) -> list:
    """The project_id join-key diagnostics, shared by read_rollup and read_rollup_keys
    so the remedy text is identical on both paths."""
    if not project_id:
        return ["project_id absent or empty — the rollup's join key to its "
                "Project record (contract §2); no fallback is applied"]
    if not PROJECT_ID_RE.match(project_id):
        return [
            f"project_id={project_id!r} does not match the declared join-key "
            f"charset (ADR-179 D1: ^[a-z0-9][a-z0-9-]*$). A trailing '# …' on the "
            f"`project_id:` line is CONTENT, not a comment — the shared reader "
            f"does not strip it (its frozen F-4) — so remove the comment from "
            f"that line. This matters because a polluted join key is a WRONG "
            f"value rather than a missing one: it passes every presence check and "
            f"then silently fails to match its Project record"]
    return []


def _portfolio_key(scalars: dict, drift: list):
    """Contract §7: validate the rollup's optional portfolio key and its name.
    Returns the key or None (absent); appends JOIN-KEY drift to `drift`."""
    for k in scalars:
        if (not k.startswith("#") and k != PORTFOLIO_KEY_FIELD
                and re.sub(r"[^a-z0-9]", "", k.lower()) == "portfolioid"):
            drift.append(f"top-level key {k!r} is a near-miss of {PORTFOLIO_KEY_FIELD!r} — "
                         f"it would be read as 'no portfolio'; spell the key exactly")
    if PORTFOLIO_KEY_FIELD not in scalars:
        return None
    value = (scalars.get(PORTFOLIO_KEY_FIELD) or "").strip()
    if not value:
        drift.append("portfolio_id is present but empty — omit the key for a project "
                     "that names no portfolio (contract §7); an empty key is not read "
                     "as 'no portfolio'")
    elif not PORTFOLIO_ID_RE.match(value):
        drift.append(f"portfolio_id={value!r} does not match the join-key charset "
                     f"^[a-z0-9][a-z0-9-]*$ — a trailing '# …' on the line is CONTENT "
                     f"to the shared reader, not a comment")
    return value or None


def read_rollup_keys(doc_path: Path, root: Path) -> tuple:
    """Phase 1 of a scoped compose (contract §7): read and validate ONLY the two join
    keys. Returns (rel, project_id, portfolio_id, drift). Key drift is install-level:
    membership is undecidable, so it halts every portfolio's run and names the path, but
    for a rollup that `_ended_rollups` sets aside."""
    scalars, status = read_frontmatter(doc_path)
    rel = doc_path.relative_to(root).as_posix()
    if status != "ok":
        return rel, "", None, ["no frontmatter block"]
    drift: list = []
    project_id = (scalars.get(JOIN_KEY_FIELD) or "").strip()
    drift.extend(_project_id_drift(project_id))
    portfolio_id = _portfolio_key(scalars, drift)
    return rel, project_id, portfolio_id, drift


def read_rollup(doc_path: Path, root: Path) -> Rollup:
    """Read + type-validate one rollup entity. Raises ContractDrift on any field
    whose type violates the §2 contract or on a missing required field."""
    scalars, status = read_frontmatter(doc_path)
    rel = doc_path.relative_to(root).as_posix()
    if status != "ok":
        raise ContractDrift(f"{rel}: no frontmatter block")
    structured = parse_structured_fields(_frontmatter_body(doc_path),
                                          LIST_FIELDS + OBJECT_FIELDS)
    drift: list = []
    fields: dict = {}

    # `project_id` is the rollup's JOIN KEY to its Project record (contract §2;
    # project-schema.md § Project-identity resolution rule). Validated, never
    # defaulted: the former `or scalars.get("id") or rel` fallback resolved to
    # `<slug>-rollup` (the template's own `id:`) -- a WRONG key, not a missing one.
    project_id = (scalars.get(JOIN_KEY_FIELD) or "").strip()
    drift.extend(_project_id_drift(project_id))

    # --- portfolio key (contract §7; optional, beside project_id) ---
    portfolio_id = _portfolio_key(scalars, drift)

    # --- scalars ---
    rag = (scalars.get("status") or "").strip().lower()
    if rag not in RAG_VALUES:
        drift.append(f"status={scalars.get('status')!r} not in {RAG_VALUES}")
    fields["status"] = rag

    lp_raw = (scalars.get("last_published") or "").strip()
    try:
        _parse_iso_date(lp_raw)
        fields["last_published"] = lp_raw
    except (ValueError, IndexError):
        drift.append(f"last_published={lp_raw!r} is not an ISO 8601 date")
        fields["last_published"] = lp_raw

    # --- list fields (array of objects) ---
    for name in LIST_FIELDS:
        val = structured.get(name)
        if val is None:
            drift.append(f"{name} is required but absent")
            fields[name] = []
            continue
        if not isinstance(val, list):
            drift.append(f"{name} must be a list, got {type(val).__name__}")
            fields[name] = []
            continue
        req = LIST_ITEM_KEYS[name]
        for idx, item in enumerate(val):
            if not isinstance(item, dict):
                drift.append(f"{name}[{idx}] must be a mapping, got {type(item).__name__}")
                continue
            missing = [k for k in req if k not in item]
            if missing:
                drift.append(f"{name}[{idx}] missing sub-key(s) {missing}")
        if name == "top_risks" and len(val) > TOP_RISKS_MAX:
            drift.append(f"top_risks has {len(val)} items (contract cap is {TOP_RISKS_MAX})")
        fields[name] = val

    # --- object fields (mapping) ---
    for name in OBJECT_FIELDS:
        val = structured.get(name)
        if val is None:
            drift.append(f"{name} is required but absent")
            fields[name] = {}
            continue
        if not isinstance(val, dict):
            drift.append(f"{name} must be a mapping, got {type(val).__name__}")
            fields[name] = {}
            continue
        missing = [k for k in OBJECT_KEYS[name] if k not in val]
        if missing:
            drift.append(f"{name} missing key(s) {missing}")
        fields[name] = val

    # capacity_signal.utilization must be float-parseable.
    cs = fields["capacity_signal"]
    if isinstance(cs, dict) and "utilization" in cs:
        try:
            float(cs["utilization"])
        except (TypeError, ValueError):
            drift.append(f"capacity_signal.utilization={cs['utilization']!r} is not a float")

    if drift:
        raise ContractDrift(f"{rel} (project {project_id or '<unset>'}): " + "; ".join(drift))
    return Rollup(project_id, rel, fields, portfolio_id)


def _normalized_entity_type(value) -> str:
    """Normalize an `entity_type` value FOR THE NEAR-MISS COMPARISON ONLY.

    Strips a trailing ` #…` comment run, THEN one matching quote pair. Never
    applied to a value the composer returns or joins on — it exists so the guard
    in discover_rollups can tell "a polluted rollup key" from "not a rollup", and
    nothing more. Loosening the ACCEPT path would reopen the silent class the
    guard is here to close.

    THE ORDER IS LOAD-BEARING, and the opposite order is the intuitive one.
    Stripping the quote pair first fails on the very shape that motivates this
    helper: a trailing comment leaves the closing quote displaced, so the pair
    does not match yet and no quote is removed; the comment strip then yields
    `"Project Rollup (composed)"` WITH its quotes, which compares unequal.
    Measured across five pollution shapes — unquoted+comment, quoted+comment,
    single-quoted+comment, comment-inside-quotes, and clean — comment-then-quote
    normalizes all five correctly while quote-then-comment misses two of them,
    including the quoted shape this guard exists to catch. Both unrelated shapes
    (`Project`, `Project   # note`) normalize to themselves under either order
    and are correctly not flagged.
    """
    if not isinstance(value, str):
        return ""
    v = re.sub(r"\s+#.*$", "", value.strip()).strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
        v = v[1:-1].strip()
    return v


def discover_rollups(root: Path, *, shared=None, aside=None) -> list:
    """Deterministic sorted-POSIX discovery of rollup entities under `root`
    (frontmatter `entity_type == ROLLUP_ENTITY_TYPE`). Sorted enumeration is the
    idempotency guarantee — filesystem order is never trusted.

    SHARED RECORDS (contract §8.4). When `shared` is a list, each corpus file whose
    `shared_record_class()` is not None appends `(rel, class, carries_key)` to it, from
    inside this one walk — after the traversal guard and the frontmatter read, and before
    the `status != "ok"` skip, so a `_pmo/` page with no frontmatter block counts as a
    shared page carrying no key. The return value, the near-miss raise and the walk
    itself are unchanged; it stays the composer's one corpus walker, and collecting
    shared records adds no second walk.

    SET ASIDE (contract §8.5). A rollup with a polluted type key whose project belongs to a
    closed or an archived organization raises nothing: no run composes it. When `aside` is a
    list, its path is appended there, for the caller to count and never to name.

    Discovery distinguishes *no rollups here* from *a rollup whose discovery key
    was polluted*. The second case is the more dangerous of the two pollution
    surfaces: a polluted `project_id` produces a wrong join, but a polluted
    `entity_type` does not fail at all — it fails to MATCH, the rollup is
    silently skipped, and the composer renders a portfolio missing that project
    at exit 0 with no diagnostic. Where every rollup is polluted it renders an
    empty portfolio and still exits 0.

    ACCEPTANCE STAYS EXACT. `found` keys on byte equality, unchanged; this adds a
    raise, it does not loosen the key. Only the NEAR-MISS arm normalizes, and it
    tests EQUALITY after normalizing rather than a prefix.

    WHY NOT A PREFIX TEST. `startswith(ROLLUP_ENTITY_TYPE)` looks sufficient and
    is not. The shared reader removes a quote pair only when BOTH ends match, so
    a trailing comment displaces the closing quote and the resolved value BEGINS
    with a quote character:

        entity_type: "Project Rollup (composed)"   # note
            resolves to  '"Project Rollup (composed)"   # note'

    — which is neither equal nor prefix-matching, so the ordinary quoted-value
    shape would slip through the guard and fail silently exactly as before.

    BOUNDS, both stated. It cannot over-match: the near-miss arm tests equality
    on the normalized value, so an unrelated `entity_type` (`Project`, say)
    normalizes to itself and is not flagged. Its residual false-negative class is
    a value whose pollution is neither a trailing ` #…` run nor a displaced quote
    pair — a mid-value edit, or a comment with no preceding whitespace. Those are
    still silently skipped, and this sentence is the record of it.

    OUT OF CORPUS. A rollup under a dot-leading path segment — a dot-leading
    DIRECTORY (`.body-backups/`) or a dot-leading FILENAME (`.draft.md`) — is not
    in the corpus and is NOT discovered, on the one traversal predicate the
    deploy-tool corpus walkers share (_frontmatter.py names them). Named here
    because the consequence is silent by design: an operator corpus deliberately
    holding a live rollup under such a path loses it from the composed portfolio,
    with no diagnostic.
    """
    found: list = []
    near_miss: list = []
    for path in sorted(root.rglob("*.md"), key=lambda p: p.relative_to(root).as_posix()):
        # TRAVERSAL GUARD — FIRST statement of the loop body, deliberately. It must
        # precede read_frontmatter() and therefore the near-miss classification
        # below: a rollup copy under a dot-leading segment is out of corpus BY
        # DECLARATION, so if such a copy carried a polluted entity_type, a guard
        # placed after that classification would hard-fail the composer on a path
        # it should never have looked at. Order is behaviour here, not style.
        if not is_corpus_path(path, root):
            continue
        scalars, status = read_frontmatter(path)
        if shared is not None:
            _rel = path.relative_to(root).as_posix()
            _cls = shared_record_class(_rel, scalars, status)
            if _cls is not None:
                shared.append((_rel, _cls, _carries_owner_key(scalars)))
        if status != "ok":
            continue
        et = scalars.get("entity_type")
        if et == ROLLUP_ENTITY_TYPE:
            found.append(path)
        elif _normalized_entity_type(et) == ROLLUP_ENTITY_TYPE:
            near_miss.append((path, et))
    ended = _ended_rollups(root, [path for path, _et in near_miss])
    if aside is not None:
        aside.extend(ended)
    near_miss = [(path, et) for path, et in near_miss if path not in ended]
    if near_miss:
        detail = "; ".join(f"{path.relative_to(root).as_posix()}: {val!r}" for path, val in near_miss)
        raise ContractDrift(
            f"entity_type is polluted on {len(near_miss)} rollup(s) — these WOULD "
            f"BE SILENTLY SKIPPED by discovery, composing a portfolio that omits "
            f"them at exit 0. The discovery key must equal "
            f"{ROLLUP_ENTITY_TYPE!r} exactly; a trailing '# …' is CONTENT to the "
            f"shared reader, not a comment. Offending values — {detail}")
    return found


def _record_candidates(cfg: Path, root: Path) -> list:
    """Contract §7.1 — the bounded record walk: `<root>/_config/*.md` and
    `<root>/_config/<slug>/*.md` only. One folder deep, a folder named by a kebab slug,
    never the config folder's own `releases/` (any case: a capitalised folder fails the
    slug test and the lowercase one is reserved); a dot-leading segment is out of corpus
    on the shared is_corpus_path predicate. A record nested deeper is not read."""
    found = [p for p in cfg.glob("*.md") if p.is_file()]
    for sub in cfg.iterdir():
        if (sub.is_dir() and PORTFOLIO_ID_RE.match(sub.name)
                and sub.name.lower() not in RESERVED_PORTFOLIO_IDS):
            found.extend(p for p in sub.glob("*.md") if p.is_file())
    return sorted((p for p in found if is_corpus_path(p, root)),
                  key=lambda p: p.relative_to(root).as_posix())


def discover_portfolio_records(root: Path) -> list:
    """Contract §7: the Portfolio records in `<root>/_config/`, located by frontmatter
    `entity_type == "Portfolio"` exactly and by `portfolio_id` — NEVER by filename, so
    a record may sit at the config top or in a slug-named folder one level below it
    (its portfolio's folder is the recommended home) — with one exception: a composed
    PORTFOLIO.md is never a record. Sorted. Returns [(rel, portfolio_id, lifecycle_state)].
    A near-miss type key, a malformed record, a composed file carrying a record, one
    portfolio_id held in conflicting states, or a reserved portfolio_id is a configuration
    error (exit 2): silently dropping or double-counting a record would move that
    portfolio's projects in every run. The message names each such record, but for one of a
    closed or an archived organization, which it counts (contract §8.5)."""
    found, bad, split = _read_portfolio_records(root)
    if bad or split:
        raise _records_error(root, bad, split)
    return found


def _read_portfolio_records(root: Path) -> tuple:
    """`(found, bad, split)`: the sound records as discover_portfolio_records returns them;
    `[(rel, portfolio_id or None, defect)]` for each damaged one, with its id when that can be
    read; and `{portfolio_id: {state: [rel]}}` for each id held in conflicting states."""
    cfg = root / CONFIG_DIRNAME
    found, bad, by_id = [], [], {}
    for path in _record_candidates(cfg, root) if cfg.is_dir() else ():
        scalars, status = read_frontmatter(path)
        if status != "ok":
            continue
        et = scalars.get("entity_type")
        rel = path.relative_to(root).as_posix()
        pid = (scalars.get(PORTFOLIO_KEY_FIELD) or "").strip()
        state = (scalars.get("lifecycle_state") or "").strip().lower()
        sound = pid if PORTFOLIO_ID_RE.match(pid) and pid.lower() not in RESERVED_PORTFOLIO_IDS else None
        if et != PORTFOLIO_ENTITY_TYPE:
            if _normalized_entity_type(et) == PORTFOLIO_ENTITY_TYPE:
                bad.append((rel, sound, f"entity_type {et!r} is a near-miss of 'Portfolio'"))
        elif path.name.lower() == ROOT_COMPOSED_NAME.lower():
            bad.append((rel, None, f"a composed {ROOT_COMPOSED_NAME} carries entity_type: Portfolio — "
                                   f"a composed file is never a Portfolio record; seed the record in its "
                                   f"own file (contract §7)"))
        elif not PORTFOLIO_ID_RE.match(pid):
            bad.append((rel, None, f"portfolio_id {pid!r} is empty or not a kebab slug (V-PORT-02)"))
        elif sound is None:
            bad.append((rel, None, f"portfolio_id {pid!r} is reserved — it names the config folder's "
                                   f"own {pid}/ folder (contract §7)"))
        elif state not in PORTFOLIO_STATES:
            bad.append((rel, pid, f"lifecycle_state {state!r} not in {PORTFOLIO_STATES} (V-PORT-04)"))
        else:
            found.append((rel, pid, state))
            by_id.setdefault(pid, {}).setdefault(state, []).append(rel)
    return found, bad, {pid: states for pid, states in by_id.items() if len(states) > 1}


def _records_error(root: Path, bad: list, split: dict) -> PortfolioScopeError:
    """The stop for damaged Portfolio records, as contract §8.5 lets it speak. Each record is
    judged by itself, by its own owner key: one of a closed or an archived organization is
    counted under that organization's id and state, and every other one is named, with its
    portfolio_id."""
    tier = _two_organizations(root)
    owned, hidden = [], {}

    def named(rel, defect) -> bool:
        """Whether the message may name this record; its owner is noted either way."""
        if tier is None:
            return True
        orgs, heads = tier
        disp, head = owner_key_disposition(read_frontmatter(root / rel)[0].get(OWNER_KEY_FIELD), orgs, heads)
        if disp == "ok":
            owned.append((head, rel, defect))
        ended = ended_owner(disp, head, orgs)
        if ended is not None:
            hidden[ended] = hidden.get(ended, 0) + 1
        return ended is None

    says = [f"{rel}: {defect}" for rel, _pid, defect in bad if named(rel, defect)]
    for pid, states in sorted(split.items()):
        defect = f"portfolio_id {pid!r} has records in conflicting states"
        shown = {st: [rel for rel in rels if named(rel, defect)] for st, rels in sorted(states.items())}
        where = "; ".join(f"{st} at " + ", ".join(rels) for st, rels in shown.items() if rels)
        if where:
            says.append(f"{defect} ({where}) — keep one record per portfolio (contract §7)")
    says += [f"{ended_label(head, tier[0])}: {n} damaged Portfolio record(s), not named here; the "
             f"preview of its own export names each one, in your own terminal (contract §8.5)"
             for head, n in sorted(hidden.items())]
    exc = PortfolioScopeError(f"malformed Portfolio record(s) under {CONFIG_DIRNAME}/ — " + "; ".join(says))
    exc.damaged = tuple(owned)
    return exc


# --------------------------------------------------------------------------- #
# Contract §8 Organization tier — module-level, names and return shapes BINDING:
# the migration harness, the add-organization tool, the per-path organization
# resolver and the per-run organization resolver load these by path.
# --------------------------------------------------------------------------- #

def _carries_owner_key(scalars: dict) -> bool:
    """§8.4: a key is CARRIED when present and non-empty, readable or not."""
    return bool((scalars.get(OWNER_KEY_FIELD) or "").strip()) if scalars else False


def _supersedes_targets(path: Path, scalars: dict) -> list:
    """The raw supersession targets in both carriers the frontmatter schema admits: a
    `relationships` entry of `type: SUPERSEDES` (its `target`), and the `supersedes:`
    scalar. Sorted, de-duplicated; `null` / `~` / empty read as no edge."""
    out = set()
    scalar = (scalars.get("supersedes") or "").strip()
    if scalar and scalar.lower() not in ("null", "~"):
        out.add(scalar)
    rels = parse_structured_fields(_frontmatter_body(path), ("relationships",)).get("relationships")
    for entry in rels if isinstance(rels, list) else []:
        if isinstance(entry, dict) and (entry.get("type") or "").strip() == SUPERSEDES_TYPE:
            tgt = (entry.get("target") or "").strip()
            if tgt and tgt.lower() not in ("null", "~"):
                out.add(tgt)
    return sorted(out)


_QUOTE_MARKS = "\"'\u2018\u2019\u201a\u201b\u201c\u201d\u201e\u201f"     # straight and curly


def bare_word(value) -> str:
    """What a frontmatter value says once a `#` comment, and every quote mark and blank at either
    end, are off. It is for recognising a damaged value and for counting the ids a page shows. It
    is never the value itself: nothing is joined on it."""
    word, before = value.strip() if isinstance(value, str) else "", None
    word = "" if word.startswith("#") else re.sub(r"\s+#.*$", "", word)
    while word != before:
        before, word = word, word.strip().strip(_QUOTE_MARKS)
    return word


def _names_organization(value) -> bool:
    """An `entity_type` value that is `Organization` or a near-miss of it: the word in any case,
    in either spelling, singular or plural, whatever quotes or comment stand round it."""
    return bare_word(value).lower() in ("organization", "organisation",
                                        "organizations", "organisations")


def page_keys(text: str) -> dict:
    """The top-level frontmatter keys a page shows, read as the shared reader reads them, a block
    with only blank lines or a byte-order mark before its opening fence included. {} when there
    is no such block. The shared reader's own rule, line 1 or nothing, is frozen and stands: this
    only recognises what that rule cannot read."""
    lines = text.lstrip(FRONTMATTER_LEAD).splitlines()
    keys = {}
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            key, colon, value = line.partition(":")
            if colon and not line[:1].isspace():
                keys.setdefault(key.strip(), _strip_quotes(value.strip()))
    return keys


# The next step a defect of the type key names, as every other damaged form's message names its own.
_SET_TYPE = f"set entity_type to {ORGANIZATION_ENTITY_TYPE}"


def organization_text_defect(scalars: dict, status: str, text: str):
    """What a text shows of an Organization record, given its frontmatter as the shared reader
    returned it: "" for one whose type key is exactly `Organization`, a defect for a damaged one
    (§8.1), None when it shows none. The file's place and name are the caller's question."""
    et = scalars.get("entity_type") or ""
    if et == ORGANIZATION_ENTITY_TYPE:
        return ""
    if _names_organization(et):
        return f"entity_type {et!r} is a near-miss of {ORGANIZATION_ENTITY_TYPE!r}: {_SET_TYPE}"
    if et:
        return None                                   # it names another type
    if ORGANIZATION_ID_FIELD in scalars:
        return (f"it carries {ORGANIZATION_ID_FIELD}, which only an {ORGANIZATION_ENTITY_TYPE} "
                f"record does, and no entity_type: {_SET_TYPE}")
    if status != "ok" and _names_organization(page_keys(text).get("entity_type")):
        return ("its frontmatter does not open on line 1, so no reader sees it: take out what "
                "stands before the first '---'")
    return None


def _organization_candidate(path: Path):
    """§8.1's one test of a file in a record's place. None when the file is not a candidate, else
    (scalars, defect), the defect "" for a record whose type key is exactly `Organization`."""
    scalars, status = read_frontmatter(path)
    try:
        data = path.read_bytes()
    except OSError:
        data = None
    text = (data or b"").decode("utf-8", errors="replace")
    defect = organization_text_defect(scalars, status, text)
    if defect is not None:
        return scalars, defect
    # A name in the slug form is never enough: it counts only for a file that says nothing itself.
    if not scalars.get("entity_type") and OWNER_KEY_RE.match(path.stem):
        unknown = ("cannot be read" if data is None else
                   "holds NUL bytes, so it cannot be read as text" if b"\0" in data else
                   "is empty" if not text.strip(FRONTMATTER_LEAD) else None)
        if unknown:
            return {}, (f"the file {unknown}, and a record's place and name are all it shows: "
                        f"restore it, or move it out of {CONFIG_DIRNAME}/")
    return None


def _names_in(folder: Path, root: Path) -> list:
    """The names in a folder that can be listed and searched; PortfolioScopeError otherwise."""
    try:
        with os.scandir(folder) as entries:
            names = sorted(entry.name for entry in entries)
        for name in names[:1]:
            os.lstat(folder / name)
    except OSError as exc:
        raise PortfolioScopeError(
            f"{folder.relative_to(root).as_posix()} is not a folder that can be read "
            f"({exc.strerror}), so the Organization records are unknown; make it a folder this "
            f"account can read, or remove it if it holds no record (contract §8.1)")
    return names


def organization_places(root: Path) -> list:
    """The folders §7.1's bounded walk reads, each proven readable: `_config/` and every
    slug-named folder in it but `releases/`. [] when there is no `_config`. A dead link, a file
    in `_config`'s place, or a folder that cannot be listed is a configuration error: what it
    holds is unknown, and unknown is not none."""
    cfg = root / CONFIG_DIRNAME
    try:
        os.lstat(cfg)
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError:
        pass                                          # _names_in says why
    return [cfg] + [cfg / name for name in _names_in(cfg, root)
                    if PORTFOLIO_ID_RE.match(name) and name not in RESERVED_PORTFOLIO_IDS
                    and (os.path.isdir(cfg / name) or not os.path.exists(cfg / name))
                    and (_names_in(cfg / name, root) or True)]


def discover_organization_records(root: Path, *, notices=None) -> dict:
    """Contract §8.1: the Organization records, read where §7.1 reads a Portfolio record
    (the same bounded walk) and located by `entity_type` exactly `Organization`. Returns
    `{organization_id: (rel, lifecycle_state, supersedes_target or None)}`, where the
    target is the resolved record's `organization_id`.

    The candidates are the Organization records plus every damaged file that may be one
    (`_organization_candidate`). With TWO OR MORE candidates every §8.1 defect is a
    configuration error (PortfolioScopeError -> exit 2): the organization count, which
    decides whether any key is read, is then undecidable. With ONE candidate the count is
    at most one under every reading, so a defect is not fatal: the record is not read,
    this returns {}, and when `notices` is a list it receives `"<rel>: <defect>"`. A record
    folder that cannot be read is a configuration error at any count."""
    places = organization_places(root)
    if not places:
        return {}
    dead = [p for folder in places for p in folder.glob("*.md")
            if p.is_symlink() and not p.exists() and is_corpus_path(p, root)]
    cands = []          # (path, rel, scalars, defect or "")
    for path in sorted(_record_candidates(places[0], root) + dead,
                       key=lambda p: p.relative_to(root).as_posix()):
        found = _organization_candidate(path)
        if found is not None:
            cands.append((path, path.relative_to(root).as_posix(), *found))
    if not cands:
        return {}
    ids_of = {}         # organization_id -> [rel]
    stem_of = {}        # filename stem -> organization_id (the second resolution key)
    for path, rel, scalars, defect in cands:
        oid = (scalars.get(ORGANIZATION_ID_FIELD) or "").strip()
        if not defect and oid:
            ids_of.setdefault(oid, []).append(rel)
            stem_of.setdefault(path.stem, oid)
    defects = []        # (rel, defect)
    parsed = {}         # organization_id -> (rel, state, target)
    for path, rel, scalars, defect in cands:
        if defect:
            defects.append((rel, defect))
            continue
        bad = []
        if path.name.lower() == ROOT_COMPOSED_NAME.lower():
            bad.append(f"a composed {ROOT_COMPOSED_NAME} carries entity_type: Organization — a "
                       f"composed file is never an Organization record")
        oid = (scalars.get(ORGANIZATION_ID_FIELD) or "").strip()
        if not OWNER_KEY_RE.match(oid) or oid == NEUTRAL_OWNER:
            bad.append(f"organization_id {oid!r} is absent, not a kebab slug, or the reserved "
                       f"{NEUTRAL_OWNER!r} (V-ORG-02)")
        state = (scalars.get("lifecycle_state") or "").strip().lower()
        if state not in ORGANIZATION_STATES:
            bad.append(f"lifecycle_state {state!r} not in {ORGANIZATION_STATES} (V-ORG-10)")
        resolved = set()
        for raw in _supersedes_targets(path, scalars):
            tgt = raw if raw in ids_of else stem_of.get(raw)
            if tgt is None:
                bad.append(f"supersession edge target {raw!r} resolves to no Organization record")
            else:
                resolved.add(tgt)
        if oid and oid in resolved:
            bad.append("the record supersedes itself")
            resolved.discard(oid)
        if len(resolved) > 1:
            bad.append(f"its supersession edges name two or more targets "
                       f"({', '.join(sorted(resolved))}) — a fork")
        defects.extend((rel, d) for d in bad)
        if not bad:
            parsed.setdefault(oid, (rel, state, next(iter(resolved)) if resolved else None))
    if len(cands) == 1:
        if defects:
            if notices is not None:
                notices.extend(f"{rel}: {d}" for rel, d in defects)
            return {}
        return parsed
    for oid in sorted(ids_of):
        if len(ids_of[oid]) > 1:
            defects.append((", ".join(ids_of[oid]), f"two or more records carry organization_id "
                                                    f"{oid!r} (V-ORG-02)"))
    if defects:
        raise PortfolioScopeError(
            f"malformed Organization record(s) under {CONFIG_DIRNAME}/ (contract §8.1; with "
            f"{len(cands)} candidates the organization count is undecidable) — "
            + "; ".join(f"{rel}: {d}" for rel, d in defects))
    organization_heads(parsed)      # a fork across records or a cycle raises here
    return parsed


def organization_heads(orgs: dict) -> dict:
    """`{organization_id: head organization_id}` over `discover_organization_records`'
    return. A record superseded by another resolves to the newest record of its chain;
    organizations are counted by distinct head (§ 3.0d). Raises PortfolioScopeError on a
    fork (two records superseding one) or a cycle. This is the platform's ONE chain-head
    definition: the migration harness's chain-head helper delegates to it."""
    superseded_by = {}
    forks = []
    for oid in sorted(orgs):
        tgt = orgs[oid][2]
        if tgt is None:
            continue
        if tgt in superseded_by:
            forks.append(f"{tgt!r} is superseded by both {superseded_by[tgt]!r} and {oid!r}")
        else:
            superseded_by[tgt] = oid
    if forks:
        raise PortfolioScopeError("Organization supersession fork (contract §8.1) — "
                                  + "; ".join(forks))
    heads = {}
    for oid in sorted(orgs):
        seen, cur = [oid], oid
        while cur in superseded_by:
            cur = superseded_by[cur]
            if cur in seen:
                raise PortfolioScopeError(
                    f"Organization supersession cycle (contract §8.1) — "
                    f"{' -> '.join(seen + [cur])}")
            seen.append(cur)
        heads[oid] = cur
    return heads


def _two_organizations(root: Path):
    """`(orgs, heads)` when the install has two or more organizations, else None: below two, or
    when the Organization records cannot be read, nobody's file is told from another's."""
    try:
        orgs = discover_organization_records(root)
        heads = organization_heads(orgs)
    except PortfolioScopeError:
        return None
    return (orgs, heads) if len(set(heads.values())) >= 2 else None


def _ended_rollups(root: Path, damaged: list) -> list:
    """Contract §8.5: which of these damaged rollups every run sets aside, because the project
    each lies in belongs to a closed or an archived organization. naming_rule() decides, never
    the rollup's damaged key."""
    tier = _two_organizations(root) if damaged else None
    if tier is None:
        return []
    orgs, heads = tier
    owner = naming_rule(root, orgs, heads)
    return [path for path in damaged
            if ended_owner(*owner(path), orgs) is not None]


def _folder_holders(root: Path, orgs: dict, heads: dict, workspace_root=None):
    """`holders(path)`: the organizations one of whose `owned_paths` folders holds a path, by the
    path resolver's own reading, loaded when first asked. The folders are relative to the
    workspace folder, by default the one `root` lies in. Folders nobody can read hold nothing."""
    names = functools.lru_cache(maxsize=None)(os.listdir)

    @functools.lru_cache(maxsize=None)
    def owned() -> tuple:
        spec = importlib.util.spec_from_file_location(
            "_compose_path_resolver", Path(__file__).resolve().with_name("resolve-path-organization.py"))
        rp = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(rp)
        except FileNotFoundError:               # the composer alone, in a copy
            return rp, [], False
        ws = Path(workspace_root or Path(os.path.abspath(root)).parent)
        parser = SimpleNamespace(parse_structured_fields=parse_structured_fields)
        try:
            return rp, rp._owned_paths(parser, root, ws, orgs, heads), rp._case_insensitive(ws)
        except (rp.ResolverConfigError, rp.ResolverPathError):
            return rp, [], False

    def holders(path) -> list:
        rp, folders, folds = owned()
        place = rp._normalize(path, names) if folders else None
        return sorted({head for folder, head in folders if rp._contains(folder, place, folds)})
    return holders


def naming_rule(root: Path, orgs: dict, heads: dict, records=None, pkeys=None, workspace_root=None):
    """Contract §8.5's one reading of whose a project is, for every message that may name it,
    its rollup, its folder or its ids. Returns `owner(path)`, which gives `(disposition, head or
    None)` for ended_owner(). A path with no PROJECT.md above it goes by the folder too, and what
    cannot be looked into by the folder around it. A polluted `portfolio_id` tells nobody whose the project is.
    Otherwise its effective portfolio decides, and an id that no record carries counts as none;
    then its own owner key; then the one organization that owns the folder it is in. Where a file
    may be placed is a stricter question, and the path resolver's. Without `records` and `pkeys`
    both are read here, and a damaged Portfolio record keeps its owner key, so a project stays
    placed while its record waits for a repair."""
    if records is None:
        records, bad, _split = _read_portfolio_records(root)
        pkeys = portfolio_owner_keys(root, records + [(rel, pid, None) for rel, pid, _d in bad if pid])
    holders = _folder_holders(root, orgs, heads, workspace_root)

    def owner(path: Path) -> tuple:
        try:
            pid, polluted = effective_portfolio(path, root, records)
        except PermissionError:
            return owner(path.parent)
        if polluted:
            return "polluted", None
        disp, head, _project = project_organization(path, root, pkeys, orgs, heads, portfolio_id=pid)
        held = holders(path) if disp == "unkeyed" else []
        return ("ok", held[0]) if len(held) == 1 else (disp, head)
    return owner


def portfolio_owner_keys(root: Path, records: list) -> dict:
    """`{portfolio_id: (raw value or None, conflicting)}` over `discover_portfolio_records`'
    `[(rel, portfolio_id, lifecycle_state)]`. The raw `owner_org_id` is returned as read
    (empty reads as None) for `owner_key_disposition` to judge. Two records holding one
    `portfolio_id` whose keys name different organizations make it `conflicting`."""
    seen = {}
    for rel, pid, _state in records:
        scalars, status = read_frontmatter(root / rel)
        raw = (scalars.get(OWNER_KEY_FIELD) or "").strip() if status == "ok" else ""
        seen.setdefault(pid, []).append(raw or None)
    out = {}
    for pid in sorted(seen):
        named = sorted({v for v in seen[pid] if v is not None})
        out[pid] = (named[0] if named else None, len(named) > 1)
    return out


def owner_key_disposition(raw, orgs: dict, heads: dict) -> tuple:
    """`(disposition, head or None)` for one owner key (contract §8.1 table): `unkeyed`
    (absent or empty), `polluted` (not a kebab slug — a trailing `# …` included),
    `neutral`, `unresolved` (a slug no Organization record carries), or `ok` with that
    organization's chain head. A conflict is taken from `portfolio_owner_keys`."""
    raw = (raw or "").strip()
    if not raw:
        return "unkeyed", None
    if not OWNER_KEY_RE.match(raw):
        return "polluted", None
    if raw == NEUTRAL_OWNER:
        return "neutral", None
    if raw not in orgs:
        return "unresolved", None
    return "ok", heads.get(raw, raw)


def shared_record_class(rel: str, scalars: dict, status: str):
    """The §8.4 shared-record test. `"Person"`, `"System"` or `"Vendor"` for that exact
    `entity_type`; `"shared-page"` for a non-entity shared page — the first path segment
    is `_pmo`, the basename is not `README.md`, and either there is no frontmatter block,
    or there is one carrying no `entity_type`, no `project_id` and no `page_type` (the
    navigation-page key); otherwise None. Portfolio records are not classed here: they
    enter the population from `discover_portfolio_records`."""
    scalars = scalars or {}
    if status == "ok" and scalars.get("entity_type") in SHARED_ENTITY_TYPES:
        return scalars["entity_type"]
    parts = rel.split("/")
    if len(parts) < 2 or parts[0] != SHARED_PAGE_DIRNAME or parts[-1] == "README.md":
        return None
    if status == "no-frontmatter":
        return "shared-page"
    if status == "ok" and not any((scalars.get(k) or "").strip()
                                  for k in ("entity_type", "project_id", "page_type")):
        return "shared-page"
    return None


def project_organization(path: Path, root: Path, pkeys: dict, orgs: dict, heads: dict, *,
                         portfolio_id=None, strict=False) -> tuple:
    """`(disposition, head or None, project_md or None)` for the project a path sits in
    (§ 3.0d row 1): its Portfolio's key via portfolio_id (the override, else its PROJECT.md's),
    a conflict taken from `portfolio_owner_keys`; else its own key. A directory path starts
    the lookup at itself. project_md None = the path is in no project under root.
    strict=True is for callers with no membership pass in front of them (contract § 7.1):
    a polluted PROJECT.md `portfolio_id` returns ("polluted", None, prj), checked before
    any portfolio_id override; a portfolio id that names no Portfolio record returns
    ("unresolved", None, prj). The composer's own call stays non-strict: select_rollups()
    has already held polluted projects out."""
    prj = _own_project_record(path / "PROJECT.md" if path.is_dir() else path, root)
    own_key, _rid, polluted = _project_portfolio(prj) if prj else (None, None, False)
    if strict and polluted:
        return "polluted", None, prj
    pid = portfolio_id or own_key
    if strict and pid is not None and pid not in pkeys:
        return "unresolved", None, prj
    raw, conflicting = pkeys.get(pid, (None, False)) if pid else (None, False)
    if conflicting:
        return "conflicting", None, prj
    if raw is not None:
        return (*owner_key_disposition(raw, orgs, heads), prj)
    return (*owner_key_disposition(_project_owner_key(prj), orgs, heads), prj)


def discover_shared_records(root: Path, *, aside=None) -> tuple:
    """Contract §8.4 — `(shared, drift)`: the Person, System and Vendor records and the
    non-entity shared pages, as `discover_rollups(shared=…)` collects them in its one walk,
    `[(rel, class, carries_key)]`; and the walk's rollup near-miss message, or None. The
    near-miss raise follows the walk, so the list is complete either way; the drift is the
    composer's to halt on, and a caller that only needs the list reports it. `aside` is
    discover_rollups'."""
    shared: list = []
    try:
        discover_rollups(root, shared=shared, aside=aside)
    except ContractDrift as exc:
        return shared, str(exc)
    return shared, None


def organization_stop(org_count: int, records: list, shared: list, pkeys: dict):
    """§8.4 — the un-migrated-state message, or None: two or more organizations, at least
    one shared record, and none carrying `owner_org_id` (an unreadable key counts as
    carried; a project's own does not). The composer raises it; the per-run organization
    resolver reports it."""
    if org_count < 2:
        return None
    shared_n = len(records) + len(shared)
    carried = (any(raw is not None or c for raw, c in pkeys.values())
               or any(has_key for _, _, has_key in shared))
    if shared_n and not carried:
        return (f"organization tier — un-migrated organization data: {org_count} organizations, "
                f"{shared_n} shared record(s), and no shared record carries {OWNER_KEY_FIELD}; "
                f"run the add-organization tool, which creates the Organization records and "
                f"keys the shared records")
    return None


def effective_portfolio(path: Path, root: Path, records: list) -> tuple:
    """Contract §7.1 and §7.2 — `(portfolio_id or None, polluted)`: the portfolio the
    project a path sits in belongs to, read from that project's PROJECT.md. Its own
    `portfolio_id` when present; when absent, the one active portfolio when exactly one
    is active (`records` is `discover_portfolio_records`' return), else None; a present
    value that fails the slug test is polluted, and then the portfolio is None. A
    directory path starts the lookup at itself, as `project_organization` does; a path
    in no project under root gives `(None, False)`. Pass the id to
    `project_organization(..., portfolio_id=…)` so the project's organization is its
    effective portfolio's, the rule the composer's membership applies."""
    prj = _own_project_record(path / "PROJECT.md" if path.is_dir() else path, root)
    if prj is None:
        return None, False
    key, _rid, polluted = _project_portfolio(prj)
    if polluted:
        return None, True
    if key is not None:
        return key, False
    active = sorted({pid for _, pid, st in records if st == "active"})
    return (active[0] if len(active) == 1 else None), False


def project_portfolio(path: Path, root: Path, records: list):
    """The effective portfolio of the project a path sits in (contract § 7.2): the
    PROJECT.md's own `portfolio_id` when it carries one; with none, the one active
    portfolio when exactly one is active; else None. None also for a path in no project
    under root and for a polluted key (strict callers read pollution through
    project_organization(..., strict=True)). `records` is discover_portfolio_records(root).
    The same rule as select_rollups()'s eff(key) and add-organization's portfolio_of()."""
    prj = _own_project_record(path / "PROJECT.md" if path.is_dir() else path, root)
    if prj is None:
        return None
    key, _rid, polluted = _project_portfolio(prj)
    if polluted:
        return None
    if key is not None:
        return key
    active = sorted({pid for _r, pid, st in records if st == "active"})
    return active[0] if len(active) == 1 else None


def _project_owner_key(project_md) -> object:
    """A project's own `owner_org_id` from its PROJECT.md (the § 3.0d fallback), raw."""
    if project_md is None:
        return None
    scalars, status = read_frontmatter(project_md)
    if status != "ok":
        return None
    return (scalars.get(OWNER_KEY_FIELD) or "").strip() or None


def _mask_sets(root: Path, paths: list, member_set: set, aside=()) -> tuple:
    """(redact, alias, keep_ids, keep) in the shape `select_rollups` returns, built from
    the final member set: each excluded `project_id` redacted by prefix, each excluded
    PROJECT.md `id` by exact match through the alias set (contract §7.4, §8.3). A rollup set
    aside is excluded too, by whichever of its own and its PROJECT.md's ids can be read."""
    redact_ids, redact_aliases, keep_ids, keep_aliases = set(), set(), set(), set()
    for p in paths:
        _rel, project_id, _key, _d = read_rollup_keys(p, root)
        prj = _own_project_record(p, root)
        prj_id = _project_portfolio(prj)[1] if prj else None
        if p in member_set:
            keep_ids.add(project_id)
            if prj_id:
                keep_aliases.add(prj_id)
        else:
            redact_ids.add(project_id)
            if prj_id:
                redact_aliases.add(prj_id)
    for p in aside:
        prj = _own_project_record(p, root)
        ids = {(read_frontmatter(f)[0].get(JOIN_KEY_FIELD) or "").strip() for f in (p, prj) if f}
        redact_ids |= {i for i in ids if PROJECT_ID_RE.match(i)}
        prj_id = _project_portfolio(prj)[1] if prj else None
        if prj_id:
            redact_aliases.add(prj_id)
    keep = keep_ids | keep_aliases
    return (frozenset(redact_ids - keep), frozenset(redact_aliases - keep),
            frozenset(keep_ids), frozenset(keep))


def _own_project_record(doc_path: Path, root: Path):
    """Contract §7 cross-check: the rollup's own PROJECT.md — the nearest ancestor
    directory strictly below `root` that holds one. An ancestor LOOKUP along the
    rollup's own path, not a corpus walk. None when no such record is under root."""
    d = doc_path.parent
    while d != root and root in d.parents:
        cand = d / "PROJECT.md"
        if cand.is_file():
            return cand
        d = d.parent
    return None


def _project_portfolio(project_md: Path) -> tuple:
    """(portfolio_id or None, PROJECT.md id or None, polluted) from a PROJECT.md
    frontmatter. The portfolio key is read with the rollup key's own slug test
    (contract §7.1): a present value that fails it — a trailing '# …' is CONTENT to the
    shared reader — is POLLUTED, its own report class. An empty value reads as absent."""
    scalars, status = read_frontmatter(project_md)
    if status != "ok":
        return None, None, False
    raw = (scalars.get(PORTFOLIO_KEY_FIELD) or "").strip()
    rid = (scalars.get("id") or "").strip() or None
    if raw and not PORTFOLIO_ID_RE.match(raw):
        return None, rid, True
    return raw or None, rid, False


def select_rollups(root: Path, paths: list, portfolio: str, records: list) -> tuple:
    """Contract §7 membership, applied AFTER discovery. Returns (member_paths, report,
    redact_ids, redact_aliases, keep_ids, keep). `report` counts what the composer can
    compute: unassigned, unresolved, inactive, held and polluted-key projects are LISTED
    (they belong to no active portfolio, or to the served one); another portfolio's
    projects are only COUNTED. With two or more organizations IdRule then decides which of
    the listed ids the run may print (contract §8.5). Non-member `project_id`s redact by prefix; their
    PROJECT.md `id` aliases redact by EXACT match only (contract §7.4)."""
    active = sorted({pid for _, pid, st in records if st == "active"})
    archived = {pid for _, pid, st in records if st == "archived"} - set(active)
    only = active[0] if len(active) == 1 else None

    def eff(key):
        return only if key is None else key

    members, rep_ = [], {"served": portfolio, "portfolios": len(active), "members": 0,
                         "unassigned": [], "unresolved": [], "inactive": [], "held": [],
                         "polluted": [], "held_elsewhere": 0,
                         "other_portfolio": 0, "drift_outside": 0}
    redact_ids, redact_aliases, keep_ids, keep_aliases = set(), set(), set(), set()
    for p in paths:
        rel, project_id, key, _ = read_rollup_keys(p, root)
        prj = _own_project_record(p, root)
        prj_key, prj_id, prj_bad = _project_portfolio(prj) if prj else (None, None, False)
        mine = eff(key)
        if prj_bad:
            rep_["polluted"].append(project_id); disposition = "polluted"
        elif prj is not None and eff(prj_key) != mine:
            if eff(prj_key) == portfolio or eff(prj_key) not in active:
                rep_["held"].append(project_id)
            else:
                rep_["held_elsewhere"] += 1
            disposition = "held"
        elif mine is None:
            rep_["unassigned"].append(project_id); disposition = "unassigned"
        elif mine == portfolio:
            disposition = "member"
        elif mine in active:
            rep_["other_portfolio"] += 1; disposition = "other"
        elif mine in archived:
            rep_["inactive"].append(project_id); disposition = "inactive"
        else:
            rep_["unresolved"].append(project_id); disposition = "unresolved"
        if disposition == "member":
            members.append(p); keep_ids.add(project_id)
            if prj_id:
                keep_aliases.add(prj_id)
        else:
            redact_ids.add(project_id)
            if prj_id:
                redact_aliases.add(prj_id)
    keep = keep_ids | keep_aliases
    redact_ids -= keep
    redact_aliases -= keep
    rep_["members"] = len(members)
    for k in ("unassigned", "unresolved", "inactive", "held", "polluted"):
        rep_[k] = sorted(rep_[k])
    return (members, rep_, frozenset(redact_ids), frozenset(redact_aliases),
            frozenset(keep_ids), frozenset(keep))


# --------------------------------------------------------------------------- #
# Staleness (business-day age vs. the fixed --as-of anchor).
# --------------------------------------------------------------------------- #

def business_days_between(start: date, end: date) -> int:
    """Business days (Mon-Fri) strictly after `start` up to and including `end`.
    0 when end <= start. Holidays are not modeled (weekday-only, documented)."""
    if end <= start:
        return 0
    days = 0
    cur = start + timedelta(days=1)
    while cur <= end:
        if cur.weekday() < 5:
            days += 1
        cur += timedelta(days=1)
    return days


def staleness(last_published: str, as_of: date) -> tuple:
    """(age_bd, is_stale, is_degraded) for a rollup's last_published vs. as_of."""
    age = business_days_between(_parse_iso_date(last_published), as_of)
    return age, age > STALE_THRESHOLD_BD, age > DEGRADE_THRESHOLD_BD


def _stale_suffix(last_published: str, as_of: date) -> str:
    """The inline marker appended to an aged field (`` when fresh)."""
    _, is_stale, is_degraded = staleness(last_published, as_of)
    if is_degraded:
        return f" {DEGRADE_MARKER}"
    if is_stale:
        return f" {STALE_MARKER}"
    return ""


# --------------------------------------------------------------------------- #
# Render context + small helpers.
# --------------------------------------------------------------------------- #

class Ctx:
    __slots__ = ("rollups", "as_of", "redact", "keep", "alias", "keep_ids")

    def __init__(self, rollups, as_of, redact=frozenset(), keep=frozenset(),
                 alias=frozenset(), keep_ids=frozenset()):
        self.rollups = rollups   # sorted by project_id
        self.as_of = as_of
        self.redact = redact     # contract §7: project_ids of discovered rollups outside the served portfolio
        self.keep = keep         # ... the members' project_ids and PROJECT.md ids (never redacted)
        self.alias = alias       # ... the non-members' PROJECT.md ids (redacted by EXACT match only)
        self.keep_ids = keep_ids  # ... the members' project_ids (a longer prefix keeps)

    def ref(self, value):
        """Contract §7: a reference to a discovered project outside the served
        portfolio renders OTHER_PORTFOLIO_REF — its project_id or an entity id that
        project_id prefixes (`<id>-…`), where the LONGEST matching project_id decides
        against a member's; or exactly its PROJECT.md id, which never matches as a
        prefix. With nothing to redact the value is returned unchanged, so a
        single-portfolio install's bytes do not move."""
        if not (self.redact or self.alias) or not isinstance(value, str):
            return value
        v = value.strip()
        if v in self.keep:
            return value
        if v in self.alias:
            return OTHER_PORTFOLIO_REF
        hits = [r for r in self.redact if v == r or v.startswith(r + "-")]
        if not hits:
            return value
        longest = max(len(r) for r in hits)
        if any(v.startswith(k + "-") and len(k) > longest for k in self.keep_ids):
            return value
        return OTHER_PORTFOLIO_REF

    def ref_affected(self, cf):
        """`projects_affected` as a list or as a comma scalar: redacts per element, and
        returns the authored rendering unchanged when nothing in it is redacted."""
        affected = cf.get("projects_affected") if isinstance(cf, dict) else None
        if isinstance(affected, list):
            return ", ".join(self.ref(a) for a in affected)
        raw = _get(cf, "projects_affected")
        parts = [x.strip() for x in raw.split(",")]
        if (self.redact or self.alias) and any(self.ref(x) != x for x in parts):
            return ", ".join(self.ref(x) for x in parts)
        return raw


def _rag_cell(rag: str) -> str:
    return f"{RAG_GLYPH.get(rag, '')} {rag}".strip()


def resolve_dimension(dim, rollup, as_of) -> tuple:
    """Resolve ONE S2 Health-Indicator dimension to its (cell, source-note) pair.

    `dim` is a HEALTH_DIMENSIONS row: (label, backing metric, §2 field or None).

    A row naming NO §2 field renders UNSOURCED_CELL and appends NO staleness
    suffix (contract §4.1 R2). The reason is not cosmetic: `[STALE]` qualifies a
    VALUE, and a cell reporting that no value exists has nothing for it to
    qualify. Marking an absent value stale layers a second false signal on the
    first.

    A row that DOES name a field reads it off the rollup, formats it (RAG glyph
    for `status`, escaped text otherwise), and carries the ordinary staleness
    suffix, because that cell holds a real value — after asserting the field
    actually exists, which is §4.1 R3 enforced rather than merely warned about.
    """
    _label, metric, field = dim
    if field is None:
        return (UNSOURCED_CELL, f"{metric} — no §2 contract field carries it")
    if not hasattr(rollup, field):
        # §4.1 R3 mis-ordering, caught at the seam it happens at. A bare
        # getattr here raises AttributeError, which main()'s `except
        # ContractDrift` does not catch, so the operator gets a traceback
        # naming no remedy — the one failure in this module that does not
        # name its contract clause and its fix.
        raise ContractDrift(
            f"HEALTH_DIMENSIONS row {_label!r} names §2 field {field!r}, which "
            f"no rollup carries. This is the §4.1 R3 mis-ordering: backing "
            f"arrives WITH its producer, so adding a backing field is a §2 "
            f"CONTRACT change FIRST and a HEALTH_DIMENSIONS row edit second, "
            f"never the reverse — the reverse makes this table read as "
            f"delivered when it is not. Either land {field!r} in §2 and on the "
            f"Rollup this composer builds, or set this row's third field back "
            f"to None so the cell renders {UNSOURCED_CELL} and says so.")
    value = getattr(rollup, field)
    cell = _rag_cell(value) if field == "status" else _md_escape(value)
    return (f"{cell}{_stale_suffix(rollup.last_published, as_of)}",
            f"{metric} — §2 `{field}`")


def _md_escape(value) -> str:
    """Neutralize a stray `|` so a value never breaks a markdown table cell."""
    return str(value).replace("|", "\\|").strip()


def _get(mapping, key, default="—"):
    v = mapping.get(key, default) if isinstance(mapping, dict) else default
    return _md_escape(v) if v not in ("", None) else default


def _incomplete_risk_flag(item) -> str:
    """The S6 repair flag (weekly-status-rollup §3.6; contract §2 "flagged for
    repair"): a risk-bearing row (RAID / XRC leg) missing an `owner` or a
    `mitigation` renders `[DRIFT: incomplete risk record — <field> missing]` inline
    — the drift is VISIBLE in the composed output rather than silently dropped, and
    the row still composes (exit 0). Returns "" when both are present. The XPD
    (dependency) leg carries no owner/mitigation in the contract and never routes
    through here (it renders `—` by design, never a drift flag)."""
    if not isinstance(item, dict):
        return ""
    missing = [f for f in ("owner", "mitigation") if not str(item.get(f, "")).strip()]
    if not missing:
        return ""
    return f" [DRIFT: incomplete risk record — {' + '.join(missing)} missing]"


# --------------------------------------------------------------------------- #
# Section renderers. Each returns a list of markdown lines (blank-line-terminated).
# The compose() core loop calls these blind — no section shape is hard-coded there.
# --------------------------------------------------------------------------- #

def render_s1(sec, ctx) -> list:
    out = [f"## {sec.title}", "",
           "| Project | Health | Critical Path | Go-Live | Last-Validated |",
           "|---|---|---|---|---|"]
    for r in ctx.rollups:
        md = r.milestone_delta
        crit = _get(md, "next_milestone")
        go = _get(md, "target")
        last = _md_escape(r.last_published) + _stale_suffix(r.last_published, ctx.as_of)
        out.append(f"| {r.project_id} | {_rag_cell(r.status)} | {crit} | {go} | {last} |")
    out.append("")
    return out


def render_s2(sec, ctx) -> list:
    # Per-project Health Indicators, resolved PER DIMENSION.
    #
    # Each row renders its own backing value, or UNSOURCED with the reason in the
    # Source column — never the composed project RAG wearing a dimension label.
    # That was the defect: five independently-labelled rows all emitting one
    # scalar, so a reader comparing rows could not tell which dimension drove a
    # degraded RAG, and a single signal presented itself as five corroborating
    # ones. The Source column is what kills it — a reader sees WHY each cell
    # reads as it does, which five identical glyphs never told them.
    #
    # The composed project RAG is stated ONCE below the table, labelled as a
    # roll-up ACROSS the dimensions rather than a value FOR any one of them. It
    # routes through resolve_dimension like every other cell; it deliberately
    # does NOT re-use the direct rollup-status RAG call, which after this change
    # survives in render_s1 alone.
    out = [f"## {sec.title}", ""]
    for r in ctx.rollups:
        out.append(f"### {r.project_id} — Health Indicators")
        out.append("")
        out.append("| Dimension | Status | Source |")
        out.append("|---|---|---|")
        for dim in HEALTH_DIMENSIONS:
            cell, note = resolve_dimension(dim, r, ctx.as_of)
            out.append(f"| {dim[0]} | {cell} | {note} |")
        out.append("")
        rag_cell, _ = resolve_dimension(("(roll-up)", "composed health_rag", "status"),
                                        r, ctx.as_of)
        out.append(f"_Composed project RAG: {rag_cell} — rendered in Portfolio Health "
                   f"Summary. It is a roll-up ACROSS these dimensions, not a value "
                   f"FOR any one of them._")
        out.append("")
    return out


def render_s3(sec, ctx) -> list:
    out = [f"## {sec.title}", "",
           "| Project | Utilization | Demand-Supply Gap |",
           "|---|---|---|"]
    for r in ctx.rollups:
        cs = r.capacity_signal
        try:
            util = f"{float(cs.get('utilization')):.2f}"
        except (TypeError, ValueError, AttributeError):
            util = "—"
        gap = _get(cs, "gap_rag")
        suffix = _stale_suffix(r.last_published, ctx.as_of)
        out.append(f"| {r.project_id} | {util}{suffix} | {gap} |")
    out.append("")
    return out


def render_s4(sec, ctx) -> list:
    # Portfolio R-G-T Allocation reads PROJECT.md `investment_class` (a supplementary
    # source beyond the 7 core fields). The rollup entity may carry an optional
    # `investment_class` frontmatter passthrough; absent it, the project is
    # Unclassified (a coverage gap, surfaced honestly). The registry supports
    # supplementary source fields — #276/later wire the authoritative source.
    out = [f"## {sec.title}", "",
           "| Class | Projects |", "|---|---|"]
    buckets = {"Run": [], "Grow": [], "Transform": [], "Unclassified": []}
    for r in ctx.rollups:
        buckets["Unclassified"].append(r.project_id)
    for cls in ("Run", "Grow", "Transform", "Unclassified"):
        names = ", ".join(buckets[cls]) if buckets[cls] else "—"
        out.append(f"| {cls} | {names} |")
    out.append("")
    return out


def render_s5(sec, ctx) -> list:
    out = [f"## {sec.title}", ""]
    for r in ctx.rollups:
        out.append(f"### {r.project_id} — Top Risks")
        out.append("")
        if not r.top_risks:
            out.append("_No open risks._")
            out.append("")
            continue
        out.append("| Risk | Owner | Mitigation |")
        out.append("|---|---|---|")
        for item in r.top_risks[:TOP_RISKS_MAX]:
            out.append(f"| {_get(item, 'risk')} | {_get(item, 'owner')} | {_get(item, 'mitigation')} |")
        out.append("")
    return out


def render_s6(sec, ctx) -> list:
    # Cross-Project RAID — aggregated across projects from THREE contract fields:
    # top_risks[] (RAID · Risk), key_dependencies[] (XPD · Dependency),
    # cross_project_conflicts[] (XRC · Conflict). cross_project_conflicts[] is what
    # makes S6 fully contract-driven (scope-lock XC-2, PATH 1); #1169 fills the risk
    # aggregation via this same registry slot.
    #
    # The 6-column shell is the ONE shared shape across this composer, the contract
    # §4 S6 spec, and weekly-status-rollup §3.6/§6:
    #   Type | Item | Owner | Mitigation | Source-Tier | Projects-Affected
    #   * Type          = the source leg (Risk / Dependency / Conflict).
    #   * Source-Tier   = `Project` for the project-scoped RAID leg; `Portfolio` for
    #                     the already-portfolio-tier XPD / XRC legs (the escalation
    #                     ladder the shell enumerates: Team → Project → … → Portfolio).
    #   * Projects-Affected = the owning project (RAID) / the linked {from},{to}
    #                     projects (XPD) / projects_affected[] (XRC).
    # A risk-bearing row (RAID / XRC) missing its owner or mitigation renders the
    # SKILL.md `[DRIFT: incomplete risk record]` repair flag inline (contract §2
    # "flagged for repair") — visible drift, not a silent drop. The XPD leg has no
    # owner/mitigation in the contract, so it renders `—` (never a drift flag).
    out = [f"## {sec.title}", "",
           "| Type | Item | Owner | Mitigation | Source-Tier | Projects-Affected |",
           "|---|---|---|---|---|---|"]
    for r in ctx.rollups:
        for item in r.top_risks:
            flag = _incomplete_risk_flag(item)
            out.append(f"| Risk | {_get(item, 'risk')}{flag} | {_get(item, 'owner')} | "
                       f"{_get(item, 'mitigation')} | Project | {r.project_id} |")
        for dep in r.key_dependencies:
            _f, _t = ctx.ref(_get(dep, 'from')), ctx.ref(_get(dep, 'to'))
            desc = f"{_f} → {_t} ({_get(dep, 'state')})"
            linked = f"{_f}, {_t}"
            out.append(f"| Dependency | {desc} | — | — | Portfolio | {linked} |")
        for cf in r.cross_project_conflicts:
            aff = ctx.ref_affected(cf)
            flag = _incomplete_risk_flag(cf)
            out.append(f"| Conflict | {_get(cf, 'conflict')}{flag} | {_get(cf, 'owner')} | "
                       f"{_get(cf, 'mitigation')} | Portfolio | {aff} |")
    out.append("")
    return out


def render_s7(sec, ctx) -> list:
    out = [f"## {sec.title}", "",
           "| From | To | State | Project |", "|---|---|---|---|"]
    for r in ctx.rollups:
        for dep in r.key_dependencies:
            out.append(f"| {ctx.ref(_get(dep, 'from'))} | {ctx.ref(_get(dep, 'to'))} | "
                       f"{_get(dep, 'state')} | {r.project_id} |")
    out.append("")
    return out


def render_s8(sec, ctx) -> list:
    out = [f"## {sec.title}", ""]
    for r in ctx.rollups:
        out.append(f"### {r.project_id} — Resource Conflicts")
        out.append("")
        if not r.cross_project_conflicts:
            out.append("_No resource conflicts._")
            out.append("")
            continue
        out.append("| Conflict | Projects Affected | Owner | Mitigation |")
        out.append("|---|---|---|---|")
        for cf in r.cross_project_conflicts:
            aff = ctx.ref_affected(cf)
            out.append(f"| {_get(cf, 'conflict')} | {aff} | {_get(cf, 'owner')} | {_get(cf, 'mitigation')} |")
        out.append("")
    return out


class Section:
    """A declarative registry entry — the schema-agnostic injection unit."""

    __slots__ = ("sid", "title", "fields", "render")

    def __init__(self, sid, title, fields, render):
        self.sid = sid
        self.title = title
        self.fields = fields    # contract fields this section reads (documentation)
        self.render = render


# ========================= EXTENSION SEAM ================================== #
# The schema-agnostic section registry. compose() iterates this and calls each
# entry's `render` blind. #276 (health-section detail / thresholds) and #1169
# (S6 risk fill) INJECT by adding or editing entries + their render callables
# HERE — the compose() core loop below is never touched by such edits. This is
# what lets the engine ship before #276's section content settles.
# =========================================================================== #
SECTION_REGISTRY = (
    Section("S1", "Portfolio Health Summary", ("status", "milestone_delta", "last_published"), render_s1),
    Section("S2", "Health Indicators (per project)", ("status",), render_s2),
    Section("S3", "Capacity Dashboard", ("capacity_signal",), render_s3),
    Section("S4", "Portfolio R-G-T Allocation", (), render_s4),
    Section("S5", "Top Risks (per project)", ("top_risks",), render_s5),
    Section("S6", "Cross-Project RAID",
            ("top_risks", "key_dependencies", "cross_project_conflicts"), render_s6),
    Section("S7", "Cross-Project Dependencies", ("key_dependencies",), render_s7),
    Section("S8", "Resource Conflicts (per project)", ("cross_project_conflicts",), render_s8),
)


# --------------------------------------------------------------------------- #
# Compose (the deterministic core — no section shape lives here).
# --------------------------------------------------------------------------- #

def _organization_select(root, paths, members, portfolio, keyed, orgs, heads, pkeys) -> tuple:
    """Contract §8.3, applied to the portfolio tier's output when there are two or more
    organizations. Returns (composed, report fields). The served organization O comes
    from the served portfolio's record (scoped) or is the one active organization
    (unscoped); the composer never falls back to another. A project's organization is
    its Portfolio record's, in any state; when that record carries no key, its own key; a
    carried but unreadable key excludes the project as owner key unreadable. An unscoped run
    goes by the portfolio a rollup names, with no membership pass before it, so naming_rule()
    is asked first: what it gives to a closed or an archived organization is another's (§8.5)."""
    def state_of(o):
        return orgs[o][1] if o in orgs else None

    if portfolio is not None:
        raw, conflicting = pkeys.get(portfolio, (None, False))
        disp, head = (("conflicting", None) if conflicting
                      else owner_key_disposition(raw, orgs, heads))
        served = head if disp == "ok" else None
    else:
        active_heads = sorted({h for h in heads.values() if state_of(h) == "active"})
        served = active_heads[0] if len(active_heads) == 1 else None
    served_state = state_of(served) if served else None
    by_path = {p: (pid, key) for p, (_rel, pid, key, _d) in zip(paths, keyed)}
    composed, unassigned, unreadable, other = [], [], [], 0
    whose = None
    if portfolio is None and any(state_of(h) != "active" for h in heads.values()):
        whose = naming_rule(root, orgs, heads, (), pkeys)       # no Portfolio record is active
    for p in members:
        project_id, rkey = by_path[p]
        if whose and ended_owner(*whose(p), orgs) is not None:
            other += 1
            continue
        disp, head, _prj = project_organization(
            p, root, pkeys, orgs, heads,
            portfolio_id=portfolio if portfolio is not None else rkey)
        if disp == "unkeyed":
            unassigned.append(project_id)
        elif disp != "ok":
            unreadable.append(f"{project_id} ({disp})")
        elif head != served:
            other += 1
        elif served_state == "active":
            composed.append(p)
        # else: O is closed or archived, so no project is composed (§8.3)
    return composed, {
        "org_served": served, "org_state": served_state,
        "org_count": len(set(heads.values())),
        "org_unassigned_records": sorted(pid for pid, (raw, c) in pkeys.items()
                                         if raw is None and not c),
        "org_unassigned_projects": sorted(unassigned),
        "org_unreadable": sorted(unreadable), "org_other": other}


# The report line's lists of projects; an organization-level run's are each a set-union over
# its portfolio runs.
ORG_NAMED_LISTS = ("unassigned", "unresolved", "inactive", "held", "polluted")

EVERY_ACTIVE = object()      # IdRule's `served` in a refusal, which serves no organization


class IdRule:
    """Contract §8.5: which project and portfolio ids a run may print when there are two or
    more organizations. The one rule for the report line of all three runs and for a refusal
    that lists ids. An id is named when the served organization owns it, when none does, or
    when its owner key cannot be read. Any other organization's id is counted in `another`,
    and the served one's own in `own` while it is closed or archived. A refusal serves no
    organization: it names what every active one owns."""

    def __init__(self, root, paths, keyed, orgs, heads, pkeys, records=(), *, served=EVERY_ACTIVE,
                 rollup_first=False):
        self.root, self.orgs, self.heads, self.pkeys = root, orgs, heads, pkeys
        ended = any(orgs[head][1] != "active" for head in heads.values())
        self.whose = naming_rule(root, orgs, heads, records, pkeys) if ended else None
        self.served, self.rollup_first = served, rollup_first
        self.rollups = [(p, pid, key) for p, (_rel, pid, key, _d) in zip(paths, keyed)]
        self.by_id = {}
        for p, pid, key in self.rollups:
            self.by_id.setdefault(pid, (p, key))
        self.another, self.own = set(), set()      # (kind, id), so an id is counted once

    def project_owner(self, project_id) -> tuple:
        """`(disposition, head or None)`: by its PROJECT.md, and by the portfolio its rollup
        names when that says nothing. An unscoped run composes by the rollup's key, so there
        the rollup is asked first. Once an organization has ended, naming_rule() has the last
        word on what is one of its projects, in every run: its own fields and the folder it owns
        alone come before the rollup."""
        path, key = self.by_id[project_id]
        for named in ((key, None) if self.rollup_first else (None, key)):
            disp, head, _prj = project_organization(path, self.root, self.pkeys, self.orgs,
                                                    self.heads, portfolio_id=named)
            if disp != "unkeyed":
                break
        told = self.whose(path) if self.whose else ("unkeyed", None)
        over = (told[1],) if self.rollup_first else (told[1], head)
        if told[0] == "ok" and any(self.orgs[h][1] != "active" for h in over if h):
            return told
        return disp, head

    def portfolio_owner(self, portfolio_id) -> tuple:
        """`(disposition, head or None)`: by its record. A portfolio with no record is placed
        by the projects that name it, and may be named when one of those may."""
        if portfolio_id in self.pkeys:
            raw, conflicting = self.pkeys[portfolio_id]
            return (("conflicting", None) if conflicting
                    else owner_key_disposition(raw, self.orgs, self.heads))
        owners = [self.project_owner(pid) for _p, pid, key in self.rollups if key == portfolio_id]
        return next((o for o in owners if self._may_name(*o)),
                    owners[0] if owners else ("unkeyed", None))

    def _may_name(self, disp, head) -> bool:
        return disp != "ok" or (self.orgs[head][1] == "active"
                                and self.served in (head, EVERY_ACTIVE))

    def _sift(self, kind, ids, owner) -> list:
        kept = []
        for i in ids:
            disp, head = owner(i)
            if self._may_name(disp, head):
                kept.append((i, disp))
            else:
                (self.own if head == self.served else self.another).add((kind, i))
        return kept

    def projects(self, ids) -> list:
        """`[(project_id, disposition)]` for the ids that may be named; the rest are counted."""
        return self._sift("project", ids, self.project_owner)

    def portfolios(self, ids) -> list:
        """projects(), for portfolio ids."""
        return self._sift("portfolio", ids, self.portfolio_owner)


def ended_owner(disp, head, orgs: dict):
    """§8.5's rule for a message about a file, an id or a value: the organization that owns it
    when that one is closed or archived, else None, for what may be named. The message counts
    what an ended organization owns, and may say whose it is with `ended_label`. There is no
    exception for a run on that organization itself."""
    may_name = IdRule(None, (), (), orgs, {}, {})._may_name(disp, head)
    return None if may_name else head


def ended_label(head, orgs: dict) -> str:
    """How a message that counts says whose the files are: the id and the state, no more."""
    return f"organization {head} [{orgs[head][1]}]"


def _no_record_refusal(organization, orgs: dict) -> str:
    """The organization-level refusal at a root holding no active Portfolio record, worded
    by its cause (contract §8.3): a projects root whose config folder holds Organization
    records but no Portfolio record is told to create them; any other root (a narrowed
    root, or one holding no record of either kind) is told where the run composes."""
    if orgs:
        return (f"--organization {organization}: this root's {CONFIG_DIRNAME}/ holds "
                f"Organization records but no active Portfolio record, so no portfolio is "
                f"owned — create the Portfolio records, one per portfolio, each keyed to its "
                f"organization by {OWNER_KEY_FIELD} (contract §8.3)")
    return (f"--organization {organization}: this root's {CONFIG_DIRNAME}/ holds no active "
            f"Portfolio record and no Organization record — an organization-level run "
            f"composes at the projects root (contract §8.3)")


def _organization_level_select(root, paths, served, records, keyed, orgs, heads, pkeys,
                               org_count, aside=()) -> tuple:
    """Contract §8.3, the organization-level run. Returns (members, report, redact,
    alias, keep_ids, keep). The members are the union of the owned portfolios' member
    sets, each selected exactly as that portfolio's own run selects it; with two or more
    organizations an owned portfolio is an active record whose owner key resolves to
    `served`, and below two the tier is inert (§8.2): every active portfolio is owned and
    no owner key or lifecycle state is read. Masks are rebuilt from the union, so a
    reference between two of the organization's own portfolios is shown."""
    active = sorted({pid for _, pid, st in records if st == "active"})
    owned, other_ports, unassigned_ports, unreadable = [], [], [], []
    rule = IdRule(root, paths, keyed, orgs, heads, pkeys, records, served=served) if org_count >= 2 else None
    if rule:
        for s in active:
            disp, head = rule.portfolio_owner(s)
            if disp == "ok":
                (owned if head == served else other_ports).append(s)
            elif disp == "unkeyed":
                unassigned_ports.append(s)
            else:
                unreadable.append(f"{s} ({disp})")
    else:
        owned = list(active)
    served_state = orgs[served][1] if org_count >= 2 else None
    composes = served_state in (None, "active")     # a closed or archived O composes nothing
    members, portfolios = [], []
    lists = {k: set() for k in ORG_NAMED_LISTS}
    for s in owned:
        m, sel, *_ = select_rollups(root, paths, s, records)
        if org_count >= 2:
            m, _ = _organization_select(root, paths, m, s, keyed, orgs, heads, pkeys)
        m = m if composes else []
        portfolios.append((s, len(m)))
        members.extend(m)
        for k in ORG_NAMED_LISTS:
            lists[k].update(sel[k])
    other = sum(len(select_rollups(root, paths, s, records)[0]) for s in other_ports)
    # Every id the line lists goes through §8.5's rule; a project with an unreadable key is
    # listed with its disposition. Below two organizations every name is listed.
    named = {k: sorted(lists[k]) for k in ORG_NAMED_LISTS}
    if rule:
        shown = dict(rule.portfolios(owned))
        portfolios = [(s, n) for s, n in portfolios if s in shown]
        for k in ORG_NAMED_LISTS:
            placed = rule.projects(named[k])
            named[k] = [i for i, disp in placed if disp in ("ok", "unkeyed")]
            unreadable.extend(f"{i} ({disp})" for i, disp in placed if disp not in ("ok", "unkeyed"))
    member_set = set(members)
    drift_outside = 0
    for p in paths:                                    # outside the union: count, never name
        if p in member_set:
            continue
        try:
            read_rollup(p, root)
        except ContractDrift:
            drift_outside += 1
    report = {"organization": True, "org_served": served, "org_state": served_state,
              "org_count": len(set(heads.values())), "org_portfolios": portfolios,
              "members": len(members), "org_unassigned_records": sorted(unassigned_ports),
              "org_unreadable": sorted(set(unreadable)),
              "org_other": other + (len(rule.another) if rule else 0),
              "org_own": len(rule.own) if rule else 0, "drift_outside": drift_outside}
    report.update(named)
    return (members, report, *_mask_sets(root, paths, member_set, aside))


def compose(root: Path, as_of: date, portfolio=None, report=None, notices=None,
            organization=None) -> str:
    """Read every rollup under `root`, validate against the contract (raises
    ContractDrift on any type violation), select the served portfolio's member
    rollups (contract §7 — `portfolio` None = unscoped, legal only at a root whose
    `_config/` holds no active Portfolio record; raises PortfolioScopeError otherwise),
    apply the organization tier when the install has two or more organizations (contract
    §8), and render the section registry. Returns the composed markdown (LF newlines,
    single trailing newline). `report`, when a dict, receives the §7 and §8 counts;
    `notices`, when a list, receives each one-candidate Organization-record defect (§8.1).
    `organization`, when given, composes the organization-level roll-up for that
    organization_id instead (contract §8.3; never with `portfolio`)."""
    shared, aside = [], []
    organization_places(root)          # §8.1: a record folder that cannot be read stops the run here
    paths = discover_rollups(root, shared=shared, aside=aside)
    records = discover_portfolio_records(root)
    orgs = discover_organization_records(root, notices=notices if notices is not None else [])
    heads = organization_heads(orgs)
    org_count = len(set(heads.values()))
    active = sorted({pid for _, pid, st in records if st == "active"})
    dupes = sorted({pid for _, pid, st in records
                    if st == "active" and sum(1 for _, q, s in records if q == pid and s == "active") > 1})
    keyed = [read_rollup_keys(p, root) for p in paths]   # phase 1: join keys, every rollup
    ended = _ended_rollups(root, [p for p, (_r, _p, _k, d) in zip(paths, keyed) if d])
    if ended:                                            # §8.5: set aside, counted, never composed
        aside += ended
        keyed = [k for p, k in zip(paths, keyed) if p not in ended]
        paths = [p for p in paths if p not in ended]
    key_drift = [f"{rel} (project {pid or '<unset>'}): {'; '.join(d)}" for rel, pid, _, d in keyed if d]
    if key_drift:
        raise ContractDrift("join-key drift — membership is undecidable, so every "
                            "portfolio's run halts: " + " | ".join(key_drift))
    rep_ = {"served": portfolio, "portfolios": len(active), "active": active, "duplicates": dupes,
            "org_count": org_count, "org_aside": len(aside)}
    redact, keep = frozenset(), frozenset()
    alias, keep_ids = frozenset(), frozenset()
    pkeys = portfolio_owner_keys(root, records) if org_count >= 2 else {}

    def _listed(ids) -> str:
        """The portfolio ids a refusal lists: all of them below two organizations, else those
        §8.5's rule lets it name, and the count of the rest."""
        if org_count < 2:
            return ", ".join(ids)
        rule = IdRule(root, paths, keyed, orgs, heads, pkeys, records)
        names = ", ".join(i for i, _disp in rule.portfolios(ids))
        rest = (f"not named, of a closed or archived organization: {len(rule.another)}"
                if rule.another else "")
        return "; ".join(filter(None, (names, rest)))

    def _organization_stop():
        """§8.4 — `organization_stop`'s message; the composer halts on it."""
        msg = organization_stop(org_count, records, shared, pkeys)
        if msg:
            raise PortfolioScopeError(msg)

    if organization is not None:                           # §8.3 — the organization-level run
        if portfolio is not None:
            raise PortfolioScopeError("--organization and --portfolio are exclusive — an "
                                      "organization-level run names no portfolio (contract §8.3)")
        if not active:
            raise PortfolioScopeError(_no_record_refusal(organization, orgs))
        if (root / CONFIG_DIRNAME / ROOT_COMPOSED_NAME).exists():
            raise PortfolioScopeError(
                f"unmigrated layout — {CONFIG_DIRNAME}/{ROOT_COMPOSED_NAME} exists beside active "
                f"Portfolio records; move it to {CONFIG_DIRNAME}/<portfolio_id>/{ROOT_COMPOSED_NAME} "
                f"(contract §7) before composing")
        _organization_stop()
        disp, head = owner_key_disposition(organization, orgs, heads)
        if disp != "ok":
            raise PortfolioScopeError(f"--organization {organization} is {disp}: it names no "
                                      "Organization record under this root (contract §8.3)")
        members, org_rep, redact, alias, keep_ids, keep = _organization_level_select(
            root, paths, head, records, keyed, orgs, heads, pkeys, org_count, aside)
        rep_.update(org_rep)
    elif portfolio is None:
        if active:
            raise PortfolioScopeError(
                f"this root's {CONFIG_DIRNAME}/ holds {len(active)} active Portfolio record(s) "
                f"({_listed(active)}) — name the served portfolio with --portfolio (contract §7)")
        named = sorted({k for _, _, k, _ in keyed if k})
        if len(named) >= 2:
            raise PortfolioScopeError(
                f"rollups under this root name {len(named)} portfolios "
                f"({_listed(named)}) but the root holds no active Portfolio record — "
                f"create the Portfolio records, one per portfolio, then compose each "
                f"portfolio (contract §7)")
        _organization_stop()
        members = paths
        rep_.update({"members": len(paths), "unresolved": sorted(p for _, p, k, _ in keyed if k)})
    else:
        if portfolio not in active:   # also the root guard: a narrowed root holds no record
            raise PortfolioScopeError(
                f"--portfolio {portfolio} names no active Portfolio record under this root's "
                f"{CONFIG_DIRNAME}/ (active: {_listed(active) or 'none'}) — a scoped run "
                f"composes at the projects root (contract §7)")
        if (root / CONFIG_DIRNAME / ROOT_COMPOSED_NAME).exists():
            raise PortfolioScopeError(
                f"unmigrated layout — {CONFIG_DIRNAME}/{ROOT_COMPOSED_NAME} exists beside active "
                f"Portfolio records; move it to {CONFIG_DIRNAME}/<portfolio_id>/{ROOT_COMPOSED_NAME} "
                f"(contract §7) before composing")
        _organization_stop()
        members, sel, redact, alias, keep_ids, keep = select_rollups(root, paths, portfolio, records)
        rep_.update(sel)
        member_set = set(members)
        for p in paths:                                    # phase 2, outside S: count, never name
            if p in member_set:
                continue
            try:
                read_rollup(p, root)
            except ContractDrift:
                rep_["drift_outside"] += 1
    if org_count >= 2 and organization is None:            # §8.3 on the portfolio tier's output
        members, org_rep = _organization_select(root, paths, members, portfolio, keyed,
                                                orgs, heads, pkeys)
        rep_.update(org_rep)
        if portfolio is None:
            rep_["members"] = len(members)
        rule = IdRule(root, paths, keyed, orgs, heads, pkeys, records, served=rep_["org_served"],
                      rollup_first=portfolio is None)      # §8.5: every id the line lists
        loose = len(rep_["org_unassigned_projects"])
        for k in ("active", "duplicates"):
            rep_[k] = [i for i, _disp in rule.portfolios(rep_[k])]
        for k in (*ORG_NAMED_LISTS, "org_unassigned_projects"):
            if k in rep_:
                rep_[k] = [i for i, _disp in rule.projects(rep_[k])]
        # An unscoped run lists no portfolio, and its projects are all members, so
        # _organization_select has counted them already, but for one it took for unassigned.
        rep_["org_other"] += (len(rule.another) if portfolio is not None
                              else loose - len(rep_["org_unassigned_projects"]))
        rep_["org_own"] = len(rule.own)
        redact, alias, keep_ids, keep = _mask_sets(root, paths, set(members), aside)
    if report is not None:
        report.update(rep_)
    rollups = [read_rollup(p, root) for p in members]   # phase 2: members halt on field drift
    rollups.sort(key=lambda r: r.project_id)   # determinism: never trust FS order
    ctx = Ctx(rollups, as_of, redact, keep, alias, keep_ids)

    lines = [
        "# Portfolio Dashboard",
        "",
        "_Composed deterministically by `compose-portfolio.py` from the per-project "
        "rollup entities (`core/standards/portfolio-writeback-contract.md` §4). "
        "Staged for the Cowork `PORTFOLIO.md` writer via `weekly-status-rollup` "
        "Section 6 — never written into `projects/` by this tool._",
        "",
    ] if organization is None else [
        "# Organization Dashboard",
        "",
        "_Composed deterministically by `compose-portfolio.py` from the per-project rollup "
        "entities of every portfolio one organization owns "
        "(`core/standards/portfolio-writeback-contract.md` §4, §8.3). Staged by "
        "`weekly-status-rollup` as the organization-level roll-up, through its Section-6 "
        "checkpoint — never a `PORTFOLIO.md`, and never written into `projects/` by this tool._",
        "",
    ]
    for section in SECTION_REGISTRY:
        lines.extend(section.render(section, ctx))

    # meta (S-map `meta` row): portfolio-level Last Updated = the as_of anchor.
    lines.append("---")
    lines.append(
        f"_Last Updated: {as_of.isoformat()} · freshness anchor `--as-of={as_of.isoformat()}` · "
        f"`{STALE_MARKER}` > {STALE_THRESHOLD_BD} bd, auto-degrade > {DEGRADE_THRESHOLD_BD} bd "
        f"(business days)._"
    )
    body = "\n".join(lines)
    return body.rstrip("\n") + "\n"   # canonical: single trailing newline


# --------------------------------------------------------------------------- #
# --out projects/ guard (CIAC-4, structural).
# --------------------------------------------------------------------------- #

def out_path_rejected(out_arg: str) -> bool:
    """Fail-closed: reject any --out path that has a `projects` component (the
    Layer-2, Cowork-owned tree). Over-rejection is the safe direction — the
    composer NEVER writes into projects/."""
    resolved = Path(out_arg).expanduser().resolve()
    return "projects" in resolved.parts


# --------------------------------------------------------------------------- #
# Self-test (committed fixture — idempotency + render + drift + guard).
# --------------------------------------------------------------------------- #

def _fixture_dir(name: str = "portfolio-composer") -> Path:
    return Path(__file__).resolve().parent / "tests" / "fixtures" / name


def _selftest_as_of(root: Path) -> date:
    """The fixed --self-test anchor = max(last_published) across the fixture — pins
    a deterministic date so the fixture output is byte-reproducible (§3)."""
    dates = [_parse_iso_date(read_rollup(p, root).last_published)
             for p in discover_rollups(root)]
    return max(dates)


def run_self_test() -> int:
    """Assert the composer's contract against the committed fixture:
      (idempotency)  two runs on unchanged input are byte-identical (SHA-256).
      (render)       all 8 section headers (S1-S8) + the meta line are present.
      (s6-shell)     S6 renders the 6-column shell (Type|Item|Owner|Mitigation|
                     Source-Tier|Projects-Affected) shared with contract §4 + the
                     weekly-status-rollup S6 shell.
      (staleness)    the aged fixture rollup renders [STALE]/degrade; the fresh one
                     does not — proving the anchor discriminates.
      (exit-sep)     a clean compose with [STALE] present is exit 0 (NOT a finding).
      (drift)        a type-violating field raises ContractDrift (-> exit 1 halt).
      (join-key)     an ABSENT project_id raises ContractDrift (-> exit 1) instead of
                     silently resolving a fallback. The removed `or scalars.get("id")`
                     chain resolved the template's own `id: <slug>-rollup`, i.e. a
                     WRONG join key, and composed exit 0. This case fails pre-fix.
      ([DRIFT] render) a risk-bearing row missing an owner/mitigation renders the
                     inline `[DRIFT: incomplete risk record]` repair flag and STILL
                     composes (exit 0) — the soft path, distinct from the hard halt.
      (s2-per-dimension) no S2 dimension cell carries the composed project RAG.
                     FAILS PRE-FIX (pre-fix all five cells ARE that scalar). Its
                     window resolves from SECTION_REGISTRY, not from title
                     literals, and an anti-vacuity cell count runs BEFORE the
                     subject so an empty window reports BROKEN PROBE rather than
                     passing. Sensitivity arm: the same read over S1 must find a
                     RAG cell, because render_s1 legitimately renders one.
      (s2-resolver-varies) two differently-backed dimensions resolve to DIFFERENT
                     cells — AC-1's real subject, since with no §2 field backing
                     any dimension the shipped render is five equal UNSOURCED
                     cells by design. Control arm: two rows both bound to
                     `status` must render EQUAL cells. Also asserts §4.1 R2 — an
                     UNSOURCED cell carries no staleness marker.
      (join-key-polluted) a `project_id` carrying a trailing `# …` raises
                     ContractDrift (-> exit 1). FAILS PRE-FIX: the shared reader
                     treats the comment as CONTENT, so pre-fix the value passed
                     the presence check and composed on a WRONG join key at exit
                     0. Control arm: the unmodified fixture still composes at
                     exit 0 with its join key intact.
      (discovery-polluted) a polluted `entity_type` raises ContractDrift (-> exit
                     1) instead of silently skipping the rollup and composing a
                     portfolio that omits it at exit 0. TWO sub-cases — the
                     unquoted shape and the quoted shape, whose displaced closing
                     quote defeats a prefix test. Control arm (anti-vacuity):
                     clean discovery finds both fixture rollups. Specificity arm:
                     an unrelated `entity_type` is NOT flagged.
      (guard)        an --out path under projects/ is rejected.
      (dot-segment)  a rollup planted under a dot-leading DIRECTORY and one at a
                     dot-leading FILENAME are both OUT OF CORPUS: discovery
                     returns the clean count and the render is byte-identical.
                     FAILS PRE-FIX — discover_rollups walked a bare rglob with no
                     dot-segment skip and returned the planted copies, where the
                     other two corpus walkers excluded them. Control arm
                     (anti-vacuity), asserted first: clean discovery finds a
                     non-zero count, so the equality is not 0 == 0.
      (portfolio-scope) contract §7 — serving each portfolio of the two-portfolio tree
                     composes exactly its own project. CONTROL: the pre-scoping render
                     of the same tree composes both.
      (portfolio-discrimination) AC4 on subject rows — the other portfolio's rollup
                     is never a subject row; CONTROL: serving its own portfolio composes
                     it. Every narrowed root (the other project, its rollup folder, the
                     served project) is REFUSED for a scoped run. Defense in depth at the
                     full root: the other project's id, its PROJECT.md id and an entity
                     id it prefixes occur 0 times and the marker renders; SENSITIVITY:
                     the pre-scoping render names all three. Free text is not rewritten:
                     the display-name residual is MEASURED and pinned.
      (single-portfolio-unchanged) AC3 — a one-record install composes the bytes the
                     pre-scoping composer composed on the same tree. CONTROL: the same
                     comparison on the two-portfolio tree differs.
      (portfolio-membership) one active portfolio: an unkeyed rollup is its member; two or
                     more: an unkeyed rollup is UNASSIGNED (in no output, named, exit
                     0); a key naming no record is UNRESOLVED, one naming an archived
                     record INACTIVE (both excluded, named); no record: a keyed rollup
                     is composed unscoped and reported unresolved.
      (portfolio-crosscheck) a rollup whose key disagrees with its own PROJECT.md is
                     HELD out of every output (a moved project); CONTROL: on a one-
                     portfolio tree an unkeyed rollup whose PROJECT.md names the only
                     portfolio agrees and composes.
      (portfolio-key-drift) an empty, a polluted, and a near-miss-NAMED portfolio key
                     halt EVERY portfolio's run (exit 1) with the diagnostic naming its
                     remedy. CONTROL: the unmodified tree exits 0.
      (portfolio-field-drift) field drift in another portfolio's rollup does not halt
                     the served run: counted, not named. The same drift halts its own
                     portfolio's run. CONTROL: the unmodified tree counts 0.
      (portfolio-records) records are found by key, not filename (one in its folder, one
                     at the config top); a dot-leading copy is out of corpus; a duplicate
                     is counted once and reported; a near-miss type key is exit 2.
      (portfolio-guards) exit 2 for: an unscoped run at a root holding active records; an
                     unscoped run at a record-less root whose rollups name two
                     portfolios; a served id naming no active record; an unmigrated
                     layout (the root composed file beside active records); a non-slug flag.
                     CONTROL: the zero-record committed fixture still composes both.
      (portfolio-recordless-stop) D-RecordlessTwoIds — a record-less root whose rollups
                     name two portfolios is stopped (exit 2) with the remedy "create the
                     Portfolio records", never a scoped run. CONTROL: rollups naming one
                     portfolio there compose unscoped.
      (portfolio-composed-not-record) D-RecordNotComposedFile — a composed PORTFOLIO.md
                     that carries entity_type: Portfolio is exit 2. CONTROL: the same
                     record in its own file beside it is served.
      (portfolio-record-walk) the record walk is bounded to <root>/_config/*.md and
                     <root>/_config/<slug>/*.md, never releases/ in any case; one id in
                     conflicting states and the reserved id `releases` are exit 2.
                     CONTROL: a record in a slug-named folder is counted, and two active
                     copies of one id count once and are reported.
      (portfolio-project-key) a PROJECT.md portfolio_id that fails the slug test holds
                     the rollup and is named in its own report class, not as a
                     re-emission hold. CONTROL: the clean tree composes it.
      (portfolio-alias-exact) a PROJECT.md id alias redacts by exact match only, and the
                     longest project_id prefix decides against a member's. SENSITIVITY:
                     the pre-scoping render names the neutral id.
      (portfolio-report-line) the line leads with the surfaces' report-line fields,
                     prints the active set, and labels an archived-only unscoped run "no
                     active Portfolio record". CONTROL: the committed zero-record
                     fixture's line stays empty.
      The organization arms are contract §8's implementing check; each extra case
      is an in-test temp copy of the two-organization fixture, which stays at 10 files.
      (organization-records) §8.1 — each defect planted among two or more candidates
                     (near-miss type; a composed PORTFOLIO.md carrying one; a `neutral`
                     or non-slug id; state `suspended`; a dangling edge; a
                     self-supersession; a duplicate id; a fork, both forms; a cycle) is
                     exit 2. With one candidate the same defects are reported on
                     stderr and change no byte of the pinned body or line. CONTROL:
                     the two-organization fixture counts 2 and raises nothing.
      (organization-damaged) §8.1 — each damaged form of a record (a late fence, a near-miss
                     type, an id with no type, a slug-named file that is empty, unreadable,
                     not text or a dead link) is exit 2 naming the file beside one good
                     record, and is reported and changes no byte on its own. A record folder
                     that cannot be read is exit 2 with no body, never a traceback. NORMAL
                     CASE: ordinary notes beside one record, kebab names and text included,
                     move no byte, print no notice and add no candidate; beside two, the
                     count stays 2.
      (organization-byte-identity) AC-4 — the four pinned (body, line) digests hold; each
                     existing fixture plus one Organization record, plus that record and
                     an owner key on a Portfolio record, plus a superseding pair, equals
                     the bare run, and main() exits 0 on each.
      (organization-unassigned) AC-2 — with port-b unkeyed, serving port-a composes
                     proj-a and lists port-b as an unassigned Portfolio record; serving
                     port-b composes nothing and lists proj-b as an unassigned project;
                     both exit 0. SPECIFICITY: the keyed fixture lists none.
      (organization-stop) AC-3 — both Portfolio keys stripped stop the run (exit 2, no
                     body) naming the remedy. Near-miss controls: a polluted key counts
                     as carried; a keyed Person under _pmo/ clears it; with no Portfolio
                     record an unkeyed Person still stops it.
      (organization-zero-shared) AC-3 — two organizations and no shared record compose
                     (an installer README is not a shared page); with one active
                     organization and project-level keys, the other organization's
                     project is counted, never named, and the mask marker renders.
      (organization-chain-head) AC-3 — a superseding pair is one organization with the
                     pinned bytes; a Portfolio keyed to a superseded record is served as
                     its chain head, once per carrier (relationships entry, supersedes
                     scalar, a filename-stem target one slug folder below the config).
      (organization-key-dispositions) polluted, neutral, unresolved and conflicting
                     keys each exclude and report the project, a closed served
                     organization composes nothing and is marked, and a carried
                     unreadable Portfolio key decides over the project's own key.
      (organization-report-line) §8.5 — the segment matches its regex at two
                     organizations, scoped and unscoped; at one the line is the pin.
      (organization-rollup) §8.3 AC-1 — on a tree where org-a owns two portfolios,
                     --organization org-a composes exactly their two members, names no
                     other organization's record and no organization or portfolio in
                     the body, shows a reference between its own portfolios that each
                     portfolio run masks, equals the union of the portfolio runs, and
                     prints the organization line. CONTROLS: the leak check sees proj-b
                     in port-b's body; org-b's roll-up is proj-b.
      (organization-rollup-guards) the refusals (with --portfolio, a narrowed root,
                     an unknown or neutral id, a non-slug, an unmigrated layout), the
                     §8.4 stop, member drift halting only the organization that owns
                     it, a closed organization at two composing nothing, one active or
                     one closed organization composing the union of the portfolio runs
                     (AC-4), zero organizations refused, the chain head, the
                     other-organization split of the line's names (AC-5), and the
                     no-Portfolio-record refusal naming its cause and remedy (AC-6).
      The five organization-ids arms are §8.5's rule for the ids a run prints on stderr. Each
      runs with org-b active, closed and archived, and must fail with each fault it plants
      in IdRule.
      (organization-ids-another) org-a's portfolio and organization runs count org-b's ids
                     and name none, in every list of the line. CONTROL: the search finds
                     them in port-b's own line.
      (organization-ids-ended) while org-b is closed or archived its own runs name none of
                     its ids and end with their count; while it is active they name them.
      (organization-ids-nobody) an id no organization owns, or whose key cannot be read,
                     stays named in all four runs.
      (organization-ids-refusals) a refusal that lists portfolios names an active
                     organization's and nobody's and counts the rest. CONTROL: with one
                     Organization record it names them all.
      (organization-ids-unscoped) the unscoped line follows the same rule.
      (organization-aside) a damaged rollup of org-b's stops every run while org-b is active,
                     and is named. Once org-b is closed or archived the runs compose the same
                     body as with a sound one, and their line counts it. CONTROLS: a project
                     nobody owns, a damaged key that names org-b's project in org-a's rollup,
                     and one organization, each named.
      (organization-refused) a damaged Portfolio record stops every run. One of an ended
                     organization is counted under its id and state, record by record, and one
                     whose owner cannot be told is named. `damaged` holds each with its owner.
    """
    import contextlib
    import io
    import shutil
    import tempfile

    def _quiet_main(argv) -> int:
        """Run main() with stdout+stderr captured — the self-test exercises the
        exit-code mapping without dumping the body / drift line to the console."""
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(argv)

    fixture = _fixture_dir()
    if not fixture.exists():
        print(f"self-test FAIL: fixture missing at {fixture}", file=sys.stderr)
        return 1
    failures: list = []

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "corpus"
        shutil.copytree(fixture, root)
        as_of = _selftest_as_of(root)

        # (idempotency) double-run byte-identity.
        out1 = compose(root, as_of)
        out2 = compose(root, as_of)
        h1 = hashlib.sha256(out1.encode("utf-8")).hexdigest()
        h2 = hashlib.sha256(out2.encode("utf-8")).hexdigest()
        if h1 != h2:
            failures.append(f"(idempotency) two runs diverge: {h1[:12]} != {h2[:12]}")

        # (render) all section headers + meta.
        for sec in SECTION_REGISTRY:
            if f"## {sec.title}" not in out1:
                failures.append(f"(render) section {sec.sid} header missing: '## {sec.title}'")
        if "Last Updated:" not in out1:
            failures.append("(render) meta 'Last Updated' line missing")

        # (s6-shell) S6 renders the 6-column shell shared with contract §4 + the
        # weekly-status-rollup S6 shell (Type|Item|Owner|Mitigation|Source-Tier|
        # Projects-Affected) — the F-02 reconciliation.
        s6_header = ("| Type | Item | Owner | Mitigation | Source-Tier | "
                     "Projects-Affected |")
        if s6_header not in out1:
            failures.append("(s6-shell) S6 6-column shell header not rendered")

        # (staleness) the aged rollup marks [STALE]; at least one degrade fires.
        if STALE_MARKER not in out1 and DEGRADE_MARKER not in out1:
            failures.append("(staleness) no [STALE]/degrade marker rendered on the aged fixture")

        # (exit-sep) a clean compose with [STALE] present is exit 0 (main() returns 0).
        rc = _quiet_main(["--root", str(root), "--as-of", as_of.isoformat()])
        if rc != 0:
            failures.append(f"(exit-sep) clean compose with [STALE] present returned {rc}, expected 0")

        # (drift) mutate one field's type -> ContractDrift -> main() exit 1.
        drift_root = Path(td) / "drift"
        shutil.copytree(fixture, drift_root)
        victim = discover_rollups(drift_root)[0]
        txt = victim.read_text(encoding="utf-8").replace("status: green", "status: purple")\
                                                 .replace("status: red", "status: purple")
        victim.write_text(txt, encoding="utf-8")
        try:
            compose(drift_root, as_of)
            failures.append("(drift) a type-violating status did NOT raise ContractDrift")
        except ContractDrift:
            pass
        rc_drift = _quiet_main(["--root", str(drift_root), "--as-of", as_of.isoformat()])
        if rc_drift != 1:
            failures.append(f"(drift) type violation returned exit {rc_drift}, expected 1")

        # (join-key) an absent project_id is contract drift, NOT a silent fallback.
        # Pre-fix, the `or scalars.get("id")` chain resolved `<slug>-rollup` — a WRONG
        # join key — and composed exit 0. This case fails on the pre-fix tree.
        jk_root = Path(td) / "joinkey"
        shutil.copytree(fixture, jk_root)
        victim3 = discover_rollups(jk_root)[0]
        txt3 = victim3.read_text(encoding="utf-8")
        victim3.write_text("\n".join(l for l in txt3.split("\n")
                                     if not l.startswith("project_id:")), encoding="utf-8")
        try:
            ids = [read_rollup(p, jk_root).project_id for p in discover_rollups(jk_root)]
            failures.append(f"(join-key) an absent project_id did NOT raise "
                            f"ContractDrift; resolved keys = {ids}")
        except ContractDrift as e:
            if "project_id" not in str(e):
                failures.append(f"(join-key) ContractDrift raised but does not "
                                f"name project_id: {e}")
        rc_jk = _quiet_main(["--root", str(jk_root), "--as-of", as_of.isoformat()])
        if rc_jk != 1:
            failures.append(f"(join-key) absent project_id returned exit {rc_jk}, expected 1")

        # ([DRIFT] render) a risk-bearing row (RAID / XRC) missing an owner is a SOFT
        # incompleteness — it renders the S6 `[DRIFT: incomplete risk record]` repair
        # flag INLINE and STILL composes (exit 0), distinct from the hard type-drift
        # halt above. This is the SKILL.md-consistent path (§3.6): visible drift, not
        # a silent drop and not an abort.
        incomplete_root = Path(td) / "incomplete"
        shutil.copytree(fixture, incomplete_root)
        victim2 = discover_rollups(incomplete_root)[0]   # proj-alpha (sorted first)
        txt2 = victim2.read_text(encoding="utf-8").replace('    owner: "PM-Alpha"\n', "", 1)
        victim2.write_text(txt2, encoding="utf-8")
        incomplete_out = compose(incomplete_root, as_of)
        if "[DRIFT: incomplete risk record" not in incomplete_out:
            failures.append("([DRIFT] render) an incomplete risk row did NOT render the repair flag")
        rc_incomplete = _quiet_main(["--root", str(incomplete_root), "--as-of", as_of.isoformat()])
        if rc_incomplete != 0:
            failures.append(f"([DRIFT] render) incomplete-risk compose returned exit {rc_incomplete}, expected 0")

        # (s2-per-dimension) FAILS PRE-FIX. No S2 dimension cell may carry the
        # composed project RAG — that WAS the defect: five labelled rows all
        # emitting one scalar.
        #
        # The window is resolved from SECTION_REGISTRY, NOT from title string
        # literals. The module's own EXTENSION SEAM banner declares registry and
        # title edits the sanctioned way to change this file, and a literal-split
        # extractor empties its window the moment a title moves — at which point
        # the subject assertion passes on nothing and the case silently stops
        # discriminating. Measured: with the S2 title changed, a literal-anchored
        # extractor pulls 0 cells and flips to PASS while 10 dimension rows still
        # carry the RAG glyph.
        _rollups = [read_rollup(p, root) for p in discover_rollups(root)]
        # Leak detector: the project's RAG GLYPH. Stronger than matching the
        # formatted cell text — a glyph in a dimension cell IS the defect however
        # the cell is later formatted — and it keeps the test independent of the
        # render helper it is grading.
        _rag_glyphs = {RAG_GLYPH[r.status] for r in _rollups if r.status in RAG_GLYPH}
        _t = {s.sid: s.title for s in SECTION_REGISTRY}

        def _section_window(text, sid, next_sid):
            head = f"## {_t[sid]}"
            tail = f"## {_t[next_sid]}"
            if head not in text:
                return None
            seg = text.split(head, 1)[1]
            return seg.split(tail, 1)[0] if tail in seg else seg

        _dim_re = re.compile(r"^\| (?:%s) \|" % "|".join(
            re.escape(d[0]) for d in HEALTH_DIMENSIONS))
        s2_win = _section_window(out1, "S2", "S3")
        dim_cells = []
        if s2_win is not None:
            for line in s2_win.split("\n"):
                if _dim_re.match(line):
                    dim_cells.append(line.split("|")[2].strip())

        # ANTI-VACUITY, evaluated BEFORE the subject. An empty window is a broken
        # probe, never a pass.
        _expected_cells = len(HEALTH_DIMENSIONS) * len(_rollups)
        if len(dim_cells) != _expected_cells:
            failures.append(
                f"(s2-per-dimension) BROKEN PROBE — extracted {len(dim_cells)} "
                f"dimension cells, expected {_expected_cells} "
                f"(len(HEALTH_DIMENSIONS) x rollups). The subject window is empty "
                f"or truncated, so the subject assertion below would pass on "
                f"nothing")
        else:
            leaked = [c for c in dim_cells if any(g in c for g in _rag_glyphs)]
            if leaked:
                failures.append(
                    f"(s2-per-dimension) {len(leaked)} of {len(dim_cells)} "
                    f"dimension cells carry the composed project RAG: "
                    f"{sorted(set(leaked))}")

        # SENSITIVITY ARM — the same column-2 read over the S1 window MUST find a
        # RAG cell, because render_s1 legitimately renders one. If it does not,
        # the reader is dead and the subject zero above proves nothing.
        s1_win = _section_window(out1, "S1", "S2")
        s1_rag_found = False
        if s1_win:
            for line in s1_win.split("\n"):
                parts = line.split("|")
                if len(parts) > 2 and any(g in parts[2] for g in _rag_glyphs):
                    s1_rag_found = True
                    break
        if not s1_rag_found:
            failures.append("(s2-per-dimension) BROKEN PROBE — the S1 control arm "
                            "found no RAG cell, so the reader is not alive and the "
                            "S2 result is not evidence")

        # (s2-resolver-varies) AC-1 limb 1 as a property of the MECHANISM.
        # No §2 field backs a dimension today, so the shipped render is five equal
        # UNSOURCED cells BY DESIGN, and inequality of the shipped render can never
        # be the test. Bind two rows to different fields and assert they differ.
        _r0 = _rollups[0]
        _a = resolve_dimension(("X", "m", "status"), _r0, as_of)[0]
        _b = resolve_dimension(("Y", "m", "last_published"), _r0, as_of)[0]
        if _a == _b:
            failures.append(f"(s2-resolver-varies) two differently-backed rows "
                            f"resolved to the same cell {_a!r}")
        # CONTROL ARM, in AC-1's own words: two rows both bound to `status` must
        # render EQUAL cells, so the probe is not merely detecting inequality.
        _c = resolve_dimension(("Z", "m2", "status"), _r0, as_of)[0]
        if _a != _c:
            failures.append(f"(s2-resolver-varies) CONTROL FAILED — two rows both "
                            f"bound to `status` rendered differently: {_a!r} vs {_c!r}")
        # §4.1 R2: an UNSOURCED cell carries no staleness marker.
        _u = resolve_dimension(("W", "m3", None), _r0, as_of)[0]
        if _u != UNSOURCED_CELL:
            failures.append(f"(s2-resolver-varies) a None-backed row rendered "
                            f"{_u!r}, expected {UNSOURCED_CELL!r}")
        if STALE_MARKER in _u or DEGRADE_MARKER in _u:
            failures.append("(s2-resolver-varies) R2 violated — UNSOURCED carries a "
                            "staleness marker; [STALE] qualifies a VALUE and this "
                            "cell reports that no value exists")

        # (dimension-seam) The §4.1 R3 mis-ordering fails with THIS module's
        # diagnostic, not a bare AttributeError. A HEALTH_DIMENSIONS row pointed
        # at a §2 field no rollup carries is precisely the mistake R3 exists to
        # warn about; before the guard it escaped main()'s `except ContractDrift`
        # and reached the operator as a traceback naming no remedy, alone among
        # this module's failures.
        try:
            resolve_dimension(("Q", "m4", "spi"), _r0, as_of)
            failures.append("(dimension-seam) a row naming a §2 field absent from "
                            "the rollup did NOT raise ContractDrift")
        except ContractDrift as _e:
            if "R3" not in str(_e) or "spi" not in str(_e):
                failures.append(f"(dimension-seam) ContractDrift raised but does "
                                f"not name §4.1 R3 and the offending field: {_e}")
        except AttributeError:
            failures.append("(dimension-seam) the seam raises a bare AttributeError, "
                            "which main()'s ContractDrift handler does not catch — "
                            "the operator gets a traceback naming no remedy")
        # SPECIFICITY — a row naming a REAL field must still resolve unchanged, so
        # the guard cannot pass by rejecting everything.
        _seam_ok = resolve_dimension(("Q", "m4", "status"), _r0, as_of)[0]
        if _seam_ok != _a:
            failures.append(f"(dimension-seam) SPECIFICITY FAILED — the guard "
                            f"changed a real field's resolution: {_seam_ok!r} != {_a!r}")

        # (join-key-polluted) FAILS PRE-FIX. A trailing '# …' on the project_id
        # line is CONTENT to the shared reader, so pre-fix the polluted value
        # passed the presence check and composed at exit 0 on a WRONG join key.
        pol_root = Path(td) / "polluted"
        shutil.copytree(fixture, pol_root)
        victim4 = [p for p in discover_rollups(pol_root) if "alpha" in p.as_posix()][0]
        txt4 = victim4.read_text(encoding="utf-8").replace(
            "project_id: proj-alpha",
            "project_id: proj-alpha        # renamed from alpha-2024", 1)
        victim4.write_text(txt4, encoding="utf-8")
        try:
            compose(pol_root, as_of)
            failures.append("(join-key-polluted) a polluted project_id did NOT raise "
                            "ContractDrift — it composed on a wrong join key")
        except ContractDrift as e:
            if "project_id" not in str(e):
                failures.append(f"(join-key-polluted) ContractDrift raised but does "
                                f"not name project_id: {e}")
        rc_pol = _quiet_main(["--root", str(pol_root), "--as-of", as_of.isoformat()])
        if rc_pol != 1:
            failures.append(f"(join-key-polluted) returned exit {rc_pol}, expected 1")
        # CONTROL ARM — same instrument, same target: the UNMODIFIED fixture still
        # composes at exit 0 with the join key intact, so the probe is not merely
        # detecting change.
        if _quiet_main(["--root", str(root), "--as-of", as_of.isoformat()]) != 0:
            failures.append("(join-key-polluted) CONTROL FAILED — the unmodified "
                            "fixture no longer composes at exit 0")
        if read_rollup(discover_rollups(root)[0], root).project_id != "proj-alpha":
            failures.append("(join-key-polluted) CONTROL FAILED — the unmodified "
                            "fixture's join key is not 'proj-alpha'")

        # (discovery-polluted) FAILS PRE-FIX, and this surface fails WORSE than the
        # join key: pre-fix a polluted entity_type silently skipped the rollup and
        # composed a portfolio missing that project at exit 0, with no diagnostic.
        # TWO sub-cases, because the guard must see both pollution shapes a reader
        # actually produces.
        for _tag, _old, _new in (
            ("unquoted", "entity_type: Project Rollup (composed)",
             "entity_type: Project Rollup (composed)        # composed read-surface"),
            ("quoted", "entity_type: Project Rollup (composed)",
             'entity_type: "Project Rollup (composed)"   # composed read-surface'),
        ):
            et_root = Path(td) / f"etype-{_tag}"
            shutil.copytree(fixture, et_root)
            victim5 = [p for p in discover_rollups(et_root) if "beta" in p.as_posix()][0]
            victim5.write_text(
                victim5.read_text(encoding="utf-8").replace(_old, _new, 1),
                encoding="utf-8")
            try:
                discover_rollups(et_root)
                failures.append(f"(discovery-polluted/{_tag}) a polluted entity_type "
                                f"did NOT raise — the rollup would be silently "
                                f"skipped at exit 0")
            except ContractDrift as e:
                if "entity_type" not in str(e):
                    failures.append(f"(discovery-polluted/{_tag}) ContractDrift "
                                    f"raised but does not name entity_type: {e}")
            rc_et = _quiet_main(["--root", str(et_root), "--as-of", as_of.isoformat()])
            if rc_et != 1:
                failures.append(f"(discovery-polluted/{_tag}) returned exit {rc_et}, "
                                f"expected 1")
        # CONTROL ARM (anti-vacuity) — a walker that discovers nothing anywhere
        # cannot make the raises above meaningful.
        if len(discover_rollups(root)) != 2:
            failures.append(f"(discovery-polluted) CONTROL FAILED — clean discovery "
                            f"found {len(discover_rollups(root))} rollups, expected 2")
        # SPECIFICITY ARM — an unrelated entity_type must NOT be flagged.
        unrel_root = Path(td) / "etype-unrelated"
        shutil.copytree(fixture, unrel_root)
        victim6 = [p for p in discover_rollups(unrel_root) if "beta" in p.as_posix()][0]
        victim6.write_text(
            victim6.read_text(encoding="utf-8").replace(
                "entity_type: Project Rollup (composed)", "entity_type: Project", 1),
            encoding="utf-8")
        try:
            if len(discover_rollups(unrel_root)) != 1:
                failures.append("(discovery-polluted) SPECIFICITY FAILED — an "
                                "unrelated entity_type changed the discovered set")
        except ContractDrift as e:
            failures.append(f"(discovery-polluted) SPECIFICITY FAILED — an unrelated "
                            f"entity_type was flagged as a near-miss: {e}")

        # ---- contract §7 Portfolio scoping ------------------------------------
        two = _fixture_dir("portfolio-composer-two-portfolio")
        one = _fixture_dir("portfolio-composer-single-portfolio")
        two_root, one_root = Path(td) / "two", Path(td) / "one"
        shutil.copytree(two, two_root)
        shutil.copytree(one, one_root)
        _iso = as_of.isoformat()

        def _s1_ids(text):
            win = _section_window(text, "S1", "S2") or ""
            return [l.split("|")[1].strip() for l in win.split("\n")
                    if l.startswith("| ") and not l.startswith("| Project ")]

        def _pre_scoping(src_root, name):
            # The tree as the pre-§7 composer saw it: no rollup key, no config folder.
            dst = Path(td) / name
            shutil.copytree(src_root, dst)
            for _p in discover_rollups(dst):
                _p.write_text("\n".join(l for l in _p.read_text(encoding="utf-8").split("\n")
                                        if not l.startswith("portfolio_id:")), encoding="utf-8")
            shutil.rmtree(dst / CONFIG_DIRNAME)
            return dst

        def _variant(name, base, edits):
            dst = Path(td) / name
            shutil.copytree(base, dst)
            for rel, old, new in edits:
                f = dst / rel
                txt = f.read_text(encoding="utf-8") if f.exists() else ""
                if old is None:
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(new, encoding="utf-8")
                elif old not in txt:
                    failures.append(f"(fixture) {name}: anchor {old!r} absent in {rel}")
                else:
                    f.write_text(txt.replace(old, new, 1), encoding="utf-8")
            return dst

        def _scope_refused(r, s):
            try:
                compose(r, as_of, s)
            except PortfolioScopeError:
                return True
            return False

        BR = "proj-beta/04-PMO-Operations/proj-beta_Rollup.md"
        AR = "proj-alpha/04-PMO-Operations/proj-alpha_Rollup.md"
        BP, AP = "proj-beta/PROJECT.md", "proj-alpha/PROJECT.md"

        # (portfolio-scope)
        for _S, _mine in (("port-alpha", "proj-alpha"), ("port-beta", "proj-beta")):
            _ids = _s1_ids(compose(two_root, as_of, _S))
            if _ids != [_mine]:
                failures.append(f"(portfolio-scope) serving {_S} composed S1 rows {_ids}, "
                                f"expected [{_mine!r}]")
        _unscoped = compose(_pre_scoping(two_root, "two-pre"), as_of)
        if sorted(_s1_ids(_unscoped)) != ["proj-alpha", "proj-beta"]:
            failures.append("(portfolio-scope) CONTROL FAILED — the pre-scoping render does "
                            "not compose both projects")

        # (portfolio-discrimination)
        for _S, _mine, _other, _opf, _alias, _derived in (
                ("port-alpha", "proj-alpha", "proj-beta", "port-beta", "beta-delivery", None),
                ("port-beta", "proj-beta", "proj-alpha", "port-alpha", None, "proj-alpha-golive")):
            _body = compose(two_root, as_of, _S)
            if _other in _s1_ids(_body):
                failures.append(f"(portfolio-discrimination) {_other} is a subject row of {_S}")
            if _other not in _s1_ids(compose(two_root, as_of, _opf)):
                failures.append(f"(portfolio-discrimination) CONTROL FAILED — serving {_opf} "
                                f"did not compose {_other}")
            for _r in (two_root / _other, two_root / _other / "04-PMO-Operations", two_root / _mine):
                if not _scope_refused(_r, _S):
                    failures.append(f"(portfolio-discrimination) a scoped run at the narrowed "
                                    f"root {_r.relative_to(two_root)} was not refused")
            if _body.count(_other) != 0 or OTHER_PORTFOLIO_REF not in _body:
                failures.append(f"(portfolio-discrimination) {_other} occurs {_body.count(_other)}x "
                                f"in {_S}'s body, or no {OTHER_PORTFOLIO_REF} marker rendered")
            for _tok in (_alias, _derived):
                if _tok and _tok in _body:
                    failures.append(f"(portfolio-discrimination) {_tok!r} rendered in {_S}'s body")
        for _tok in ("proj-beta", "beta-delivery", "proj-alpha-golive"):
            if _tok not in _unscoped:
                failures.append(f"(portfolio-discrimination) SENSITIVITY FAILED — the "
                                f"pre-scoping render does not name {_tok!r}, so its limb is dead")
        _resid = compose(two_root, as_of, "port-beta").count("Alpha")
        if _resid != 2:
            failures.append(f"(portfolio-discrimination) MEASURED RESIDUAL moved: port-beta's "
                            f"body names the display name 'Alpha' {_resid}x (pinned: 2 — free "
                            f"text is not rewritten, contract §7)")

        # (single-portfolio-unchanged)
        _before = compose(_pre_scoping(one_root, "one-pre"), as_of)
        _after = compose(one_root, as_of, "port-alpha")
        if hashlib.sha256(_before.encode("utf-8")).digest() != hashlib.sha256(_after.encode("utf-8")).digest():
            failures.append("(single-portfolio-unchanged) the one-record install's output changed")
        if compose(two_root, as_of, "port-alpha") == _unscoped:
            failures.append("(single-portfolio-unchanged) CONTROL FAILED — scoped and "
                            "pre-scoping renders of the two-portfolio tree are equal")

        # (portfolio-membership)
        _rep = {}
        if (sorted(_s1_ids(compose(one_root, as_of, "port-alpha", _rep))) != ["proj-alpha", "proj-gamma"]
                or _rep.get("unassigned")):
            failures.append(f"(portfolio-membership) one portfolio: the unkeyed rollup is not a member: {_rep}")
        GR, GP = "proj-gamma/04-PMO-Operations/proj-gamma_Rollup.md", "proj-gamma/PROJECT.md"
        g1 = _variant("one-unresolved", one_root, [
            (GR, "last_published:", "portfolio_id: port-zeta\nlast_published:"),
            (GP, "delivery_approach: Scrum\n", "delivery_approach: Scrum\nportfolio_id: port-zeta\n")])
        _rep = {}
        if "proj-gamma" in _s1_ids(compose(g1, as_of, "port-alpha", _rep)) or _rep.get("unresolved") != ["proj-gamma"]:
            failures.append(f"(portfolio-membership) one portfolio: a key naming no record was "
                            f"not excluded and named unresolved: {_rep}")
        un = _variant("unassigned", two_root, [(BR, "portfolio_id: port-beta\n", ""),
                                               (BP, "portfolio_id: port-beta\n", "")])
        for _S in ("port-alpha", "port-beta"):
            _rep = {}
            if "proj-beta" in _s1_ids(compose(un, as_of, _S, _rep)) or _rep.get("unassigned") != ["proj-beta"]:
                failures.append(f"(portfolio-membership) unassigned not excluded and named for {_S}: {_rep}")
        if _quiet_main(["--root", str(un), "--as-of", _iso, "--portfolio", "port-alpha"]) != 0:
            failures.append("(portfolio-membership) an unassigned project stopped the run")
        ur = _variant("unresolved", two_root, [(BR, "portfolio_id: port-beta\n", "portfolio_id: port-gamma\n"),
                                               (BP, "portfolio_id: port-beta\n", "portfolio_id: port-gamma\n")])
        _rep = {}
        if "proj-beta" in _s1_ids(compose(ur, as_of, "port-alpha", _rep)) or _rep.get("unresolved") != ["proj-beta"]:
            failures.append(f"(portfolio-membership) unresolved key not excluded and named: {_rep}")
        ar = _variant("archived", two_root, [("_config/port-beta.md", "lifecycle_state: active",
                                              "lifecycle_state: archived")])
        _rep = {}
        compose(ar, as_of, "port-alpha", _rep)
        if _rep.get("inactive") != ["proj-beta"] or not _scope_refused(ar, "port-beta"):
            failures.append(f"(portfolio-membership) archived record: not reported inactive, or "
                            f"an archived portfolio was served: {_rep}")
        zk = _variant("zero-keyed", root, [(AR, "last_published:", "portfolio_id: port-alpha\nlast_published:")])
        _rep = {}
        if (sorted(_s1_ids(compose(zk, as_of, None, _rep))) != ["proj-alpha", "proj-beta"]
                or _rep.get("unresolved") != ["proj-alpha"]):
            failures.append(f"(portfolio-membership) no record: a keyed rollup was not composed "
                            f"unscoped and reported unresolved: {_rep}")

        # (portfolio-crosscheck)
        mv = _variant("moved", two_root, [(BP, "portfolio_id: port-beta\n", "portfolio_id: port-alpha\n")])
        for _S in ("port-alpha", "port-beta"):
            try:
                if "proj-beta" in _s1_ids(compose(mv, as_of, _S)):
                    failures.append(f"(portfolio-crosscheck) a moved project's stale rollup composed for {_S}")
            except (ContractDrift, PortfolioScopeError) as _e:
                failures.append(f"(portfolio-crosscheck) compose raised for {_S}: {_e}")
        _ra, _rb = {}, {}
        compose(mv, as_of, "port-alpha", _ra)
        compose(mv, as_of, "port-beta", _rb)
        if _ra.get("held") != ["proj-beta"] or _rb.get("held") or _rb.get("held_elsewhere") != 1:
            failures.append(f"(portfolio-crosscheck) held reporting wrong: {_ra} / {_rb}")
        c1 = _variant("agree-one", one_root, [(AR, "portfolio_id: port-alpha\n", "")])
        _rep = {}
        if "proj-alpha" not in _s1_ids(compose(c1, as_of, "port-alpha", _rep)) or _rep.get("held"):
            failures.append(f"(portfolio-crosscheck) CONTROL FAILED — one portfolio, unkeyed "
                            f"rollup vs PROJECT.md naming it, was held: {_rep}")

        # (portfolio-key-drift)
        _ok = ["--as-of", _iso, "--portfolio", "port-alpha"]
        for _tag, _new, _want in (("empty", "portfolio_id:\n", "present but empty"),
                                  ("polluted", "portfolio_id: port-beta   # moved\n", "is CONTENT"),
                                  ("near-miss", "portfolio-id: port-beta\n", "near-miss")):
            kd = _variant(f"keydrift-{_tag}", two_root, [(BR, "portfolio_id: port-beta\n", _new)])
            if _quiet_main(["--root", str(kd), *_ok]) != 1:
                failures.append(f"(portfolio-key-drift/{_tag}) did not halt the other portfolio's run (exit 1)")
            try:
                compose(kd, as_of, "port-alpha")
                failures.append(f"(portfolio-key-drift/{_tag}) no ContractDrift raised")
            except ContractDrift as _e:
                if _want not in str(_e):
                    failures.append(f"(portfolio-key-drift/{_tag}) diagnostic lacks {_want!r}")
        pj = _variant("keydrift-project-id", two_root, [(BR, "project_id: proj-beta\n",
                                                         "project_id: proj-beta   # renamed\n")])
        try:
            compose(pj, as_of, "port-alpha")
            failures.append("(portfolio-key-drift/project-id) a polluted project_id did not halt")
        except ContractDrift as _e:
            if "remove the comment from that line" not in str(_e):
                failures.append("(portfolio-key-drift/project-id) phase 1 lost the remedy text")
        if _quiet_main(["--root", str(two_root), *_ok]) != 0:
            failures.append("(portfolio-key-drift) CONTROL FAILED — the unmodified tree did not exit 0")

        # (portfolio-field-drift)
        fd = _variant("fielddrift", two_root, [(BR, "status: red", "status: purple")])
        _rep = {}
        try:
            if _s1_ids(compose(fd, as_of, "port-alpha", _rep)) != ["proj-alpha"] or _rep.get("drift_outside") != 1:
                failures.append(f"(portfolio-field-drift) other portfolio's field drift not counted: {_rep}")
        except ContractDrift as _e:
            failures.append(f"(portfolio-field-drift) another portfolio's field drift halted the served run: {_e}")
        if "proj-beta" in portfolio_report_line(_rep):
            failures.append("(portfolio-field-drift) the report line names the other portfolio's project")
        try:
            compose(fd, as_of, "port-beta")
            failures.append("(portfolio-field-drift) its own portfolio's run did not halt")
        except ContractDrift:
            pass
        _rep = {}
        compose(two_root, as_of, "port-alpha", _rep)
        if _rep.get("drift_outside") != 0:
            failures.append("(portfolio-field-drift) CONTROL FAILED — the clean tree counts drift")

        # (portfolio-records)
        if sorted(p for _, p, _ in discover_portfolio_records(two_root)) != ["port-alpha", "port-beta"]:
            failures.append("(portfolio-records) records not found by key in folder and at config top")
        rc_ = _variant("records", two_root, [
            ("_config/.backup/port-gamma.md", None, (two_root / "_config/port-beta.md").read_text(
                encoding="utf-8").replace("port-beta", "port-gamma")),
            ("_config/port-alpha/copy.md", None, (two_root / "_config/port-alpha/portfolio-record.md").read_text(
                encoding="utf-8"))])
        _rep = {}
        compose(rc_, as_of, "port-alpha", _rep)
        if _rep.get("portfolios") != 2 or _rep.get("duplicates") != ["port-alpha"]:
            failures.append(f"(portfolio-records) dot-leading copy discovered, or duplicate not "
                            f"counted once and reported: {_rep}")
        nm = _variant("record-nearmiss", two_root, [("_config/port-beta.md", "entity_type: Portfolio\n",
                                                     "entity_type: Portfolio   # note\n")])
        if _quiet_main(["--root", str(nm), *_ok]) != 2:
            failures.append("(portfolio-records) a near-miss record type key was not exit 2")

        # (portfolio-guards)
        if _quiet_main(["--root", str(two_root), "--as-of", _iso]) != 2:
            failures.append("(portfolio-guards) an unscoped run at a root holding records was not exit 2")
        if not _scope_refused(one_root, None):
            failures.append("(portfolio-guards) an unscoped run at a one-record root (rollups "
                            "naming one portfolio) was not refused")
        nc = _variant("no-config", two_root, [])
        shutil.rmtree(nc / CONFIG_DIRNAME)
        if not _scope_refused(nc, None):
            failures.append("(portfolio-guards) an unscoped run over rollups naming two "
                            "portfolios at a record-less root was not refused")
        if sorted(_s1_ids(compose(root, as_of))) != ["proj-alpha", "proj-beta"]:
            failures.append("(portfolio-guards) CONTROL FAILED — the zero-record fixture no "
                            "longer composes both rollups unscoped")
        if not _scope_refused(two_root, "port-gamma"):
            failures.append("(portfolio-guards) a served id naming no active record was not refused")
        um = _variant("unmigrated", two_root, [("_config/PORTFOLIO.md", None, "# Portfolio Dashboard\n")])
        if _quiet_main(["--root", str(um), *_ok]) != 2:
            failures.append("(portfolio-guards) an unmigrated layout was not exit 2")
        if _quiet_main(["--root", str(two_root), "--as-of", _iso, "--portfolio", "Port Alpha"]) != 2:
            failures.append("(portfolio-guards) a non-slug --portfolio was not exit 2")

        # ---- contract §7: Stage 6 round-2 decisions and absorbed review items -----
        def _scope_error(r, s):
            """The PortfolioScopeError text a compose raises, or None when it composes."""
            try:
                compose(r, as_of, s)
            except PortfolioScopeError as _e:
                return str(_e)
            except ContractDrift as _e:
                return f"<ContractDrift: {_e}>"
            return None

        def _try_compose(r, s, rep=None):
            try:
                return compose(r, as_of, s, rep), None
            except (ContractDrift, PortfolioScopeError) as _e:
                return None, f"{type(_e).__name__}: {_e}"

        _beta_rec = (two_root / CONFIG_DIRNAME / "port-beta.md").read_text(encoding="utf-8")
        _beta_fm = _beta_rec[:_beta_rec.index("\n---\n") + 5]   # the frontmatter, both fences

        # (portfolio-recordless-stop) D-RecordlessTwoIds (B)
        _msg = _scope_error(nc, None)
        if _msg is None or "create the Portfolio records" not in _msg or "--portfolio" in _msg:
            failures.append(f"(portfolio-recordless-stop) a record-less root whose rollups name two "
                            f"portfolios was not stopped with the remedy 'create the Portfolio "
                            f"records' (and no scoped-run remedy): {_msg!r}")
        n1 = _variant("recordless-one-id", nc, [(BR, "portfolio_id: port-beta\n",
                                                 "portfolio_id: port-alpha\n")])
        _b, _err = _try_compose(n1, None)
        if _err or sorted(_s1_ids(_b)) != ["proj-alpha", "proj-beta"]:
            failures.append(f"(portfolio-recordless-stop) CONTROL FAILED — rollups naming one "
                            f"portfolio at a record-less root did not compose unscoped: {_err}")

        # (portfolio-composed-not-record) D-RecordNotComposedFile (A)
        cr = _variant("composed-is-record", two_root, [])
        (cr / CONFIG_DIRNAME / "port-beta.md").unlink()
        _pf = cr / CONFIG_DIRNAME / "port-beta" / ROOT_COMPOSED_NAME
        _pf.write_text(_beta_fm + _pf.read_text(encoding="utf-8"), encoding="utf-8")
        _msg = _scope_error(cr, "port-alpha")
        if _msg is None or "never a Portfolio record" not in _msg:
            failures.append(f"(portfolio-composed-not-record) a composed PORTFOLIO.md carrying "
                            f"entity_type: Portfolio was not refused: {_msg!r}")
        if _quiet_main(["--root", str(cr), *_ok]) != 2:
            failures.append("(portfolio-composed-not-record) the refusal is not exit 2")
        cr2 = _variant("record-own-file", two_root, [])
        (cr2 / CONFIG_DIRNAME / "port-beta.md").rename(
            cr2 / CONFIG_DIRNAME / "port-beta" / "portfolio-record.md")
        _b, _err = _try_compose(cr2, "port-beta")
        if _err or _s1_ids(_b) != ["proj-beta"]:
            failures.append(f"(portfolio-composed-not-record) CONTROL FAILED — the same record in "
                            f"its own file beside the composed file was not served: {_err}")

        # (portfolio-record-walk) FM-D2, CD-D1 (b)-(d)
        _gamma = _beta_rec.replace("port-beta", "port-gamma")
        for _name, _rel, _want, _what in (
                ("walk-releases", "_config/releases/port-gamma.md", 2,
                 "a record under the config folder's releases/"),
                ("walk-releases-cap", "_config/Releases/port-gamma.md", 2, "a record under Releases/"),
                ("walk-deep", "_config/port-gamma/old/port-gamma.md", 2,
                 "a record nested two folders deep"),
                ("walk-control", "_config/port-gamma/port-gamma.md", 3,
                 "CONTROL: a record in a slug-named folder")):
            _rep = {}
            _b, _err = _try_compose(_variant(_name, two_root, [(_rel, None, _gamma)]), "port-alpha", _rep)
            if _err or _rep.get("portfolios") != _want:
                failures.append(f"(portfolio-record-walk) {_what}: {_err or ''} counted "
                                f"{_rep.get('portfolios')} active portfolio(s), expected {_want}")
        cs = _variant("walk-conflict", two_root, [
            ("_config/port-beta.md", "lifecycle_state: active", "lifecycle_state: archived"),
            ("_config/port-beta/portfolio-record.md", None, _beta_rec)])
        _msg = _scope_error(cs, "port-alpha")
        if _msg is None or "conflicting states" not in _msg:
            failures.append(f"(portfolio-record-walk) one portfolio_id held by an active and an "
                            f"archived record was not a configuration error: {_msg!r}")
        rv = _variant("walk-reserved", two_root, [
            ("_config/reserved.md", None, _beta_rec.replace("port-beta", "releases"))])
        _msg = _scope_error(rv, "port-alpha")
        if _msg is None or "reserved" not in _msg:
            failures.append(f"(portfolio-record-walk) a record whose portfolio_id names the config "
                            f"folder's releases/ was not refused: {_msg!r}")
        _rep = {}
        _b, _err = _try_compose(_variant("walk-dupe", two_root, [
            ("_config/port-beta/portfolio-record.md", None, _beta_rec)]), "port-alpha", _rep)
        if _err or _rep.get("duplicates") != ["port-beta"]:
            failures.append(f"(portfolio-record-walk) CONTROL FAILED — two active records with one "
                            f"id were not counted once and reported: {_err} {_rep}")

        # (portfolio-project-key) FM-D3
        pk = _variant("project-key-polluted", one_root, [
            (AP, "portfolio_id: port-alpha\n", "portfolio_id: port-alpha   # BELONGS_TO parent\n")])
        _rep = {}
        _b, _err = _try_compose(pk, "port-alpha", _rep)
        if (_err or "proj-alpha" in _s1_ids(_b) or _rep.get("polluted") != ["proj-alpha"]
                or _rep.get("held")):
            failures.append(f"(portfolio-project-key) a polluted PROJECT.md portfolio_id was not held "
                            f"and named in its own report class: {_err} {_rep}")
        elif "PROJECT.md portfolio_id polluted" not in portfolio_report_line(_rep):
            failures.append("(portfolio-project-key) the report line does not name the polluted "
                            "PROJECT.md key")
        _rep = {}
        _b, _err = _try_compose(one_root, "port-alpha", _rep)
        if _err or "proj-alpha" not in _s1_ids(_b) or _rep.get("polluted"):
            failures.append(f"(portfolio-project-key) CONTROL FAILED — the clean tree: {_err} {_rep}")

        # (portfolio-alias-exact) FM-D4
        ax = _variant("alias-neutral", two_root, [
            (AR, "    to: beta-delivery\n    state: open\n",
             "    to: beta-delivery\n    state: open\n"
             "  - from: proj-alpha\n    to: beta-delivery-gateway\n    state: open\n")])
        _b, _err = _try_compose(ax, "port-alpha")
        if _err:
            failures.append(f"(portfolio-alias-exact) compose raised: {_err}")
        else:
            if "beta-delivery-gateway" not in _b:
                failures.append("(portfolio-alias-exact) a portfolio-neutral id sharing a PROJECT.md "
                                "id alias's first words was rewritten — alias matching must be exact")
            if _b.replace("beta-delivery-gateway", "").count("beta-delivery") != 0:
                failures.append("(portfolio-alias-exact) the exact PROJECT.md id alias is no longer "
                                "redacted")
        if "beta-delivery-gateway" not in compose(_pre_scoping(ax, "alias-pre"), as_of):
            failures.append("(portfolio-alias-exact) SENSITIVITY FAILED — the pre-scoping render "
                            "does not name the neutral id")
        try:
            _c = Ctx([], as_of, redact=frozenset({"proj-beta"}), keep=frozenset({"proj-beta-two"}),
                     alias=frozenset({"beta-delivery"}), keep_ids=frozenset({"proj-beta-two"}))
            _want_ref = {"proj-beta-two-golive": "proj-beta-two-golive",
                         "proj-beta-golive": OTHER_PORTFOLIO_REF,
                         "proj-beta": OTHER_PORTFOLIO_REF, "proj-beta-two": "proj-beta-two",
                         "beta-delivery": OTHER_PORTFOLIO_REF,
                         "beta-delivery-gateway": "beta-delivery-gateway"}
            _got_ref = {k: _c.ref(k) for k in _want_ref}
            if _got_ref != _want_ref:
                failures.append(f"(portfolio-alias-exact) longest-prefix / exact-alias matching "
                                f"wrong: {_got_ref}")
        except TypeError as _e:
            failures.append(f"(portfolio-alias-exact) Ctx carries no separate alias and member-id "
                            f"sets: {_e}")

        # (portfolio-report-line) CD-D1 (d), the §7.4 leading fields, the no-active label
        _rep = {}
        compose(two_root, as_of, "port-alpha", _rep)
        _line = portfolio_report_line(_rep)
        if not _line.startswith("compose-portfolio: Portfolio: port-alpha — unassigned: none; "
                                "unresolved portfolio_id: none;"):
            failures.append(f"(portfolio-report-line) the line does not lead with the surfaces' "
                            f"report-line fields (contract §7.4): {_line!r}")
        if "active Portfolio record(s): port-alpha, port-beta" not in _line:
            failures.append(f"(portfolio-report-line) the line does not print the active set: {_line!r}")
        ao = _variant("archived-only", one_root, [
            ("_config/port-alpha/portfolio-record.md", "lifecycle_state: active",
             "lifecycle_state: archived")])
        _rep = {}
        _b, _err = _try_compose(ao, None, _rep)
        _line = "" if _err else portfolio_report_line(_rep)
        if _err or "Portfolio: unscoped (no active Portfolio record)" not in _line:
            failures.append(f"(portfolio-report-line) an archived-only install's unscoped line is "
                            f"mislabelled: {_err} {_line!r}")
        _rep = {}
        compose(root, as_of, None, _rep)
        if portfolio_report_line(_rep):
            failures.append("(portfolio-report-line) CONTROL FAILED — the committed zero-record "
                            "fixture's report line is no longer empty")

        # ---- contract §8 Organization tier ----------------------------------------
        # Every extra case is an in-test temp copy: the committed two-organization fixture
        # stays at exactly its 10 files.
        o2_root = Path(td) / "org2"
        shutil.copytree(_fixture_dir("portfolio-composer-two-organization"), o2_root)

        def _main_capture(argv):
            _o, _e = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(_o), contextlib.redirect_stderr(_e):
                _rc = main(argv)
            return _rc, _o.getvalue(), _e.getvalue()

        def _org_rec(oid, state="active", extra=""):
            return ("---\n"
                    f"id: {oid}\nentity_type: Organization\nlifecycle_state: {state}\n"
                    "content_lifecycle_pattern: Living\nowning_agent: migration harness\n"
                    f"created_date: 2026-07-01\norganization_id: {oid}\n"
                    f'organization_name: "Organization {oid} (fixture)"\nrelationship: client\n'
                    f"operator_person_id: person-{oid}-operator\n"
                    'protection:\n  - kind: name\n    value: "Example Client"\n    confidence: high\n'
                    f"{extra}---\n# Organization record — {oid} (in-test)\n")

        def _sha(text):
            return hashlib.sha256(text.encode("utf-8")).hexdigest()

        def _body_line(r, s):
            _rp = {}
            _bd = compose(r, as_of, s, _rp)
            return _sha(_bd), _sha(portfolio_report_line(_rp)), _rp, _bd

        def _fresh(name):
            dst = Path(td) / f"fresh-{name}-{len(list(Path(td).iterdir()))}"
            shutil.copytree(_fixture_dir(name), dst)
            return dst

        OA, OB = "_config/org-a.md", "_config/org-b.md"
        PA, PB = "_config/port-a/portfolio-record.md", "_config/port-b/portfolio-record.md"
        KA, KB = "owner_org_id: org-a\n", "owner_org_id: org-b\n"
        AR2 = "proj-a/04-PMO-Operations/proj-a_Rollup.md"
        BR2 = "proj-b/04-PMO-Operations/proj-b_Rollup.md"
        AP2, BP2 = "proj-a/PROJECT.md", "proj-b/PROJECT.md"
        SP_REC = "_config/port-alpha/portfolio-record.md"
        _OK1 = ["--as-of", _iso]
        # The four baseline pins (body sha256, report-line sha256) at the self-test anchor,
        # measured at the release's baseline commit. A re-pin is deliberate, and its reason
        # goes in the commit message: these digests are AC-4's byte-identity proof.
        _PINS = {
            ("portfolio-composer-single-portfolio", "port-alpha"): (
                "8a5fe095e1000962552a39bd499b852b6d7419bab1e7415c7ab05623a5e47a48",
                "2be698fb563cd182cdc560f591919bf97cb98d2e7f510d75adfda50bcc438b69"),
            ("portfolio-composer-two-portfolio", "port-alpha"): (
                "edcd9ccc5460e4e098831b1e404de29a4f9ec131d5d5b1372194e04d8f407fe9",
                "033abd3d26d962636a8d4477acd6ce5e1029d56d15e8c48377ab99da62b728ee"),
            ("portfolio-composer-two-portfolio", "port-beta"): (
                "76d1d412da8a6707f0cad0307f8dfe3299edd8a3d5a50750ab397bd1ee9e184c",
                "b59ef7e41272ab150ff7db292f0785dde1f26356af212cad3edb8e6055c1f9ec"),
            ("portfolio-composer", None): (
                "2b128c4fb1e2422f2c578ec05767d4ba645b4f6e0a4f02b99cb255a5aaef6f4c",
                "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
        }
        _S85 = re.compile(
            r"Organization: (\S+)(?: \[(closed|archived)\])? \((\d+) organizations\) — "
            r"unassigned Portfolio record\(s\): ([^;]+); unassigned project\(s\): ([^;]+); "
            r"owner key unreadable: ([^;]+); excluded, another organization: (\d+)"
            r"(?:; served organization's own, not named: (\d+))?$")
        _NOTICE = "Organization record not read (one candidate, so the tier is inert)"

        def _sp_argv(r, s):
            return ["--root", str(r), *_OK1] + (["--portfolio", s] if s else [])

        # (organization-records) §8.1 — at two or more candidates every defect is exit 2.
        _defects = (
            ("near-miss", [("_config/org-c.md", None,
                            _org_rec("org-c").replace("entity_type: Organization\n",
                                                      "entity_type: Organization   # draft\n"))]),
            ("composed", [("_config/port-a/PORTFOLIO.md", "# Portfolio Dashboard\n",
                           _org_rec("org-c").split("# Organization record")[0]
                           + "# Portfolio Dashboard\n")]),
            ("neutral-id", [(OB, "organization_id: org-b\n", "organization_id: neutral\n")]),
            ("non-slug-id", [(OB, "organization_id: org-b\n", "organization_id: Org B\n")]),
            ("suspended", [(OB, "lifecycle_state: active\n", "lifecycle_state: suspended\n")]),
            ("dangling", [(OB, "relationship: client\n", "relationship: client\nsupersedes: org-zz\n")]),
            ("self", [(OB, "relationship: client\n", "relationship: client\nsupersedes: org-b\n")]),
            ("duplicate", [("_config/org-a-copy.md", None, _org_rec("org-a"))]),
            ("fork-two-on-one", [("_config/org-c.md", None, _org_rec("org-c", extra="supersedes: org-a\n")),
                                 (OB, "relationship: client\n",
                                  "relationship: client\nsupersedes: org-a\n")]),
            ("fork-two-targets", [("_config/org-c.md", None, _org_rec(
                "org-c", extra="supersedes: org-a\nrelationships:\n  - type: SUPERSEDES\n"
                               "    target: org-b\n"))]),
            ("cycle", [(OA, "relationship: employer\n", "relationship: employer\nsupersedes: org-b\n"),
                       (OB, "relationship: client\n", "relationship: client\nsupersedes: org-a\n")]),
        )
        for _name, _edits in _defects:
            _msg = _scope_error(_variant(f"org-rec-{_name}", o2_root, _edits), "port-a")
            if _msg is None or "Organization" not in _msg:
                failures.append(f"(organization-records) the {_name} defect among two or more "
                                f"candidates was not a configuration error: {_msg!r}")
        _sp_pin = _PINS[("portfolio-composer-single-portfolio", "port-alpha")]
        for _name, _text in (
                ("near-miss", _org_rec("org-x").replace("entity_type: Organization\n",
                                                        "entity_type: Organization   # draft\n")),
                ("non-slug-id", _org_rec("org-x").replace("organization_id: org-x\n",
                                                          "organization_id: Org X\n")),
                ("suspended", _org_rec("org-x", state="suspended")),
                ("dangling", _org_rec("org-x", extra="supersedes: org-zz\n")),
                ("self", _org_rec("org-x", extra="supersedes: org-x\n"))):
            _r = _variant(f"org-one-{_name}", _fresh("portfolio-composer-single-portfolio"),
                          [("_config/org-x.md", None, _text)])
            try:
                _bh, _lh, _rp, _bd = _body_line(_r, "port-alpha")
            except (ContractDrift, PortfolioScopeError) as _e:
                failures.append(f"(organization-records) one candidate with the {_name} defect "
                                f"raised: {_e}")
                continue
            _rc, _out, _err = _main_capture(_sp_argv(_r, "port-alpha"))
            if _rc != 0 or (_bh, _lh) != _sp_pin or _sha(_out) != _sp_pin[0]:
                failures.append(f"(organization-records) one candidate with the {_name} defect "
                                f"moved the bytes or the exit: rc {_rc}")
            if _NOTICE not in _err:
                failures.append(f"(organization-records) one candidate with the {_name} defect "
                                f"printed no 'not read' notice on stderr")
        try:
            _h = organization_heads(discover_organization_records(o2_root))
            if len(set(_h.values())) != 2:
                failures.append(f"(organization-records) CONTROL FAILED — the two-organization "
                                f"fixture counts {len(set(_h.values()))} organizations, expected 2")
        except PortfolioScopeError as _e:
            failures.append(f"(organization-records) CONTROL FAILED — the two-organization "
                            f"fixture raised: {_e}")

        # (organization-damaged) §8.1 — what a record can look like once it is damaged. Beside
        # one good record each form leaves the count unknown; alone it changes nothing.
        _TYPE = "entity_type: Organization\n"
        _rec = _org_rec("org-x")
        _DEAD, _LOCKED = object(), object()

        def _plant(r, rel, what):
            f = r / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            if what is _DEAD:
                f.symlink_to(r / "no-such-target")
            elif what is _LOCKED:
                f.write_text(_rec, encoding="utf-8")
                f.chmod(0)
            else:
                f.write_bytes(what if isinstance(what, bytes) else what.encode("utf-8"))

        _TAKE, _SET, _MOVE = ("take out what stands before the first '---'",
                              "set entity_type to Organization", "restore it, or move it out of")
        _forms = [
            ("a blank line before the fence", "\n" + _rec, _TAKE),
            ("a byte-order mark before the fence", "\ufeff" + _rec, _TAKE),
            ("both, with CRLF line ends", ("\ufeff \n\n" + _rec).replace("\n", "\r\n"), _TAKE),
            ("a late fence and a near-miss type", "\n" + _rec.replace(
                _TYPE, 'entity_type: "organisation"   # draft\n'), _TAKE),
            ("the British spelling", _rec.replace(_TYPE, "entity_type: Organisation\n"), _SET),
            ("the British spelling in capitals",
             _rec.replace(_TYPE, "entity_type: ORGANISATION\n"), _SET),
            ("the type in lower case", _rec.replace(_TYPE, "entity_type: organization\n"), _SET),
            ("one quote after the type", _rec.replace(_TYPE, 'entity_type: Organization"\n'), _SET),
            ("one quote before it, and a comment",
             _rec.replace(_TYPE, "entity_type: 'Organization  # draft\n"), _SET),
            ("curly quotes round the type",
             _rec.replace(_TYPE, "entity_type: \u201cOrganization\u201d\n"), _SET),
            ("the plural", _rec.replace(_TYPE, "entity_type: Organizations\n"), _SET),
            ("the British plural, one curly quote",
             _rec.replace(_TYPE, "entity_type: organisations\u2019\n"), _SET),
            ("an id and no type", _rec.replace(_TYPE, ""), _SET),
            ("an id and an empty type", _rec.replace(_TYPE, "entity_type:\n"), _SET),
            ("an empty file", "", _MOVE),
            ("a file of blank lines", " \n\n", _MOVE),
            ("a file saved as UTF-16", _rec.encode("utf-16"), _MOVE),
            ("a dead link", _DEAD, _MOVE)]
        if os.geteuid() != 0:               # root reads a mode-000 file, so the form does not exist
            _forms.append(("a file that cannot be read", _LOCKED, _MOVE))
        for _i, (_name, _what, _step) in enumerate(_forms):
            _rel = "_config/org-x.md" if _i % 2 else "_config/legacy/org-x.md"
            _r = _variant(f"org-dmg-two-{_i}", _fresh("portfolio-composer-single-portfolio"),
                          [(OA, None, _org_rec("org-a"))])
            _plant(_r, _rel, _what)
            _msg = _scope_error(_r, "port-alpha")
            _rc, _out, _err = _main_capture(_sp_argv(_r, "port-alpha"))
            if _msg is None or _rel not in _msg or _step not in _msg or _rc != 2 or _out:
                failures.append(f"(organization-damaged) {_name} beside one record was not exit 2 "
                                f"naming the file and the next step: rc {_rc}, {len(_out)} bytes, {_msg!r}")
            _r = _fresh("portfolio-composer-single-portfolio")
            _plant(_r, _rel, _what)
            _rc, _out, _err = _main_capture(_sp_argv(_r, "port-alpha"))
            if (_rc != 0 or _sha(_out) != _sp_pin[0] or _NOTICE not in _err or _rel not in _err
                    or _step not in _err):
                failures.append(f"(organization-damaged) {_name} on its own moved the bytes or the "
                                f"exit, or was not reported: rc {_rc}")

        _notes = (
            ("_config/weekly-notes.md", "Agenda for the week.\n\n- First item\n"),
            ("_config/old-ideas.md", "A record starts with entity_type: Organization.\n"
                                     "organization_id: org-z\n"),
            ("_config/stray-byte.md", b"A note with one stray \xff byte in it.\n"),
            ("_config/shape-of-a-record.md", "# An example\n\n" + _org_rec("org-z")),
            ("_config/legacy/meeting-log.md", "\n\nNotes that begin after two blank lines.\n"),
            ("_config/legacy/a-person.md", "---\nentity_type: Person\norganization_id: org-z\n---\n"),
            ("_config/legacy/a-page.md", "---\ntitle: A page\n---\n\nText.\n"),
            ("_config/legacy/a-chart.md", "---\nentity_type: Organizational chart\n---\n\nText.\n"),
            ("_config/legacy/a-system.md", b"---\nentity_type: System\n---\n\nA NUL byte: \0.\n"),
            ("_config/CORRECTIONS.md", ""), ("_config/SESSION_STATE.md", _DEAD),
            ("_config/Old Notes.md", ""), ("_config/.draft.md", ""),
            ("_config/releases/an-old-plan.md", ""), ("_config/Folder/an-old-plan.md", ""),
            ("_config/legacy/deeper/an-old-plan.md", ""), ("_config/an-old-list.txt", ""))
        for _name, _base, _s, _want in (
                ("one record", _variant("org-notes-1", _fresh("portfolio-composer-single-portfolio"),
                                        [(OA, None, _org_rec("org-a"))]), "port-alpha", 1),
                ("two records", _variant("org-notes-2", o2_root, []), "port-a", 2)):
            _before = _main_capture(_sp_argv(_base, _s))
            for _rel, _what in _notes:
                _plant(_base, _rel, _what)
            _after, _heard = _main_capture(_sp_argv(_base, _s)), []
            try:
                _n = len(discover_organization_records(_base, notices=_heard))
            except PortfolioScopeError as _e:
                _n = str(_e)
            if _after != _before or _before[0] != 0 or _n != _want or _heard:
                failures.append(f"(organization-damaged) NORMAL CASE FAILED — ordinary notes beside "
                                f"{_name} changed the run: rc {_before[0]} -> {_after[0]}, "
                                f"records {_n!r}, notices {_heard}")
            if _want == 1 and _sha(_after[1]) != _sp_pin[0]:
                failures.append("(organization-damaged) NORMAL CASE FAILED — the body left its pin")

        def _cfg_dead(r):
            shutil.rmtree(r / CONFIG_DIRNAME, ignore_errors=True)
            (r / CONFIG_DIRNAME).symlink_to(r / "no-such-folder")

        def _cfg_file(r):
            shutil.rmtree(r / CONFIG_DIRNAME, ignore_errors=True)
            (r / CONFIG_DIRNAME).write_text("a file\n", encoding="utf-8")

        def _locked(rel, mode, alone=False):
            def _do(r):
                if alone:                   # no folder in it, whose own listing would fail first
                    shutil.rmtree(r / rel)
                (r / rel).mkdir(parents=True, exist_ok=True)
                (r / rel / "a-note.md").write_text("Text.\n", encoding="utf-8")
                (r / rel).chmod(mode)
            return _do

        _folders = [("_config is a dead link", _cfg_dead, 2), ("_config is a file", _cfg_file, 2),
                    ("a slug-named dead link in _config",
                     lambda r: (r / "_config/port-old").symlink_to(r / "no-such-folder"), 2),
                    ("a slug-named file with no .md in _config",
                     lambda r: (r / "_config/notes").write_text("Text.\n", encoding="utf-8"), 0)]
        if os.geteuid() != 0:
            _folders += [("_config cannot be listed", _locked("_config", 0), 2),
                         ("_config can be listed and not searched", _locked("_config", 0o400, True), 2),
                         ("a slug-named folder cannot be listed", _locked("_config/port-old", 0), 2),
                         ("releases/ cannot be listed", _locked("_config/releases", 0), 0)]
        for _i, (_name, _do, _want) in enumerate(_folders):
            _r = _fresh("portfolio-composer-single-portfolio")
            _do(_r)
            try:
                _rc, _out, _err = _main_capture(_sp_argv(_r, "port-alpha"))
            except OSError as _e:
                _rc, _out, _err = f"{type(_e).__name__}", "", ""
            for _sub in ("_config", "_config/port-old", "_config/releases"):
                if (_r / _sub).is_dir() and not (_r / _sub).is_symlink():
                    (_r / _sub).chmod(0o755)
            if _rc != _want or bool(_out) == bool(_want) or (_want and "contract §8.1" not in _err):
                failures.append(f"(organization-damaged) {_name}: rc {_rc}, expected {_want}; "
                                f"{len(_out)} body bytes")

        # (organization-byte-identity) AC-4 — zero or one organization changes no byte.
        for (_fx, _s), _pin in sorted(_PINS.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
            _r = _fresh(_fx)
            if _body_line(_r, _s)[:2] != _pin:
                failures.append(f"(organization-byte-identity) {_fx} served {_s}: the body or "
                                f"report line no longer equals its pin")
            _variants = [("one-record", [(OA, None, _org_rec("org-a"))]),
                         ("superseding-pair", [(OA, None, _org_rec("org-a")),
                                               ("_config/org-a2.md", None,
                                                _org_rec("org-a2", extra="supersedes: org-a\n"))])]
            if _s is not None:      # both record-bearing fixtures hold port-alpha's record here
                _variants.append(("record-and-key", [
                    (OA, None, _org_rec("org-a")),
                    (SP_REC, "portfolio_id: port-alpha\n",
                     "portfolio_id: port-alpha\nowner_org_id: org-a\n")]))
            for _vn, _edits in _variants:
                _v = _variant(f"org-bi-{_fx}-{_s}-{_vn}", _r, _edits)
                try:
                    _got = _body_line(_v, _s)[:2]
                except (ContractDrift, PortfolioScopeError) as _e:
                    failures.append(f"(organization-byte-identity) {_fx}/{_s} {_vn} raised: {_e}")
                    continue
                if _got != _pin:
                    failures.append(f"(organization-byte-identity) {_fx}/{_s} {_vn}: the body or "
                                    f"report line differs from the bare run")
                if _quiet_main(_sp_argv(_v, _s)) != 0:
                    failures.append(f"(organization-byte-identity) {_fx}/{_s} {_vn}: main() rc != 0")

        # (organization-unassigned) AC-2 — an unkeyed Portfolio record is listed, not stopped.
        ua = _variant("org-unassigned", o2_root, [(PB, KB, "")])
        _rp = {}
        _b, _err = _try_compose(ua, "port-a", _rp)
        if (_err or _s1_ids(_b) != ["proj-a"]
                or "unassigned Portfolio record(s): port-b;" not in portfolio_report_line(_rp)):
            failures.append(f"(organization-unassigned) serving port-a with port-b unkeyed: {_err} "
                            f"{portfolio_report_line(_rp)!r}")
        _rp = {}
        _b, _err = _try_compose(ua, "port-b", _rp)
        if (_err or _s1_ids(_b) != []
                or "unassigned project(s): proj-b;" not in portfolio_report_line(_rp)):
            failures.append(f"(organization-unassigned) serving the unkeyed port-b: {_err} "
                            f"{portfolio_report_line(_rp)!r}")
        for _s in ("port-a", "port-b"):
            if _quiet_main(_sp_argv(ua, _s)) != 0:
                failures.append(f"(organization-unassigned) serving {_s}: main() rc != 0")
        for _s, _mine in (("port-a", "proj-a"), ("port-b", "proj-b")):
            _rp = {}
            _b, _err = _try_compose(o2_root, _s, _rp)
            if (_err or _s1_ids(_b) != [_mine] or _rp.get("org_unassigned_records")
                    or _rp.get("org_unassigned_projects")):
                failures.append(f"(organization-unassigned) SPECIFICITY FAILED — the keyed fixture "
                                f"serving {_s}: {_err} {_rp.get('org_unassigned_records')} "
                                f"{_rp.get('org_unassigned_projects')}")

        # (organization-stop) AC-3 — the one stop, and its near-miss controls.
        st = _variant("org-stop", o2_root, [(PA, KA, ""), (PB, KB, "")])
        _msg = _scope_error(st, "port-a")
        if (_msg is None or "un-migrated organization data" not in _msg
                or "add-organization tool" not in _msg):
            failures.append(f"(organization-stop) two organizations with no shared record keyed "
                            f"did not stop with the remedy: {_msg!r}")
        _rc, _out, _err = _main_capture(_sp_argv(st, "port-a"))
        if _rc != 2 or _out:
            failures.append(f"(organization-stop) the stop through main() is rc {_rc}, stdout "
                            f"{len(_out)} bytes — expected rc 2 and no body")
        _PERSON = ("---\nid: person-a\nentity_type: Person\nlifecycle_state: active\n"
                   "person_id: person-a\n{key}---\n# Person (in-test)\n")
        for _name, _r, _s, _want_stop in (
                ("(i) a polluted Portfolio key counts as carried",
                 _variant("org-stop-i", o2_root, [(PA, KA, "owner_org_id: org-a # x\n"), (PB, KB, "")]),
                 "port-a", False),
                ("(ii) a keyed Person under _pmo/people/",
                 _variant("org-stop-ii", st, [("_pmo/people/person-a.md", None,
                                               _PERSON.format(key=KA))]),
                 "port-a", False),
                ("(iii) no Portfolio record and one unkeyed Person",
                 _variant("org-stop-iii", o2_root, [
                     (AR2, "portfolio_id: port-a\n", ""), (BR2, "portfolio_id: port-b\n", ""),
                     ("_pmo/people/person-a.md", None, _PERSON.format(key=""))]),
                 None, True)):
            if _s is None:
                for _rec in (PA, PB):
                    (_r / _rec).unlink()
            _msg = _scope_error(_r, _s)
            _stopped = _msg is not None and "un-migrated organization data" in _msg
            if _stopped != _want_stop:
                failures.append(f"(organization-stop) near-miss control {_name}: stop={_stopped}, "
                                f"expected {_want_stop}: {_msg!r}")

        # (organization-zero-shared) AC-3 — no shared record, no stop; the single-active fallback.
        _bare = [(AR2, "portfolio_id: port-a\n", ""), (BR2, "portfolio_id: port-b\n", ""),
                 (AP2, "portfolio_id: port-a\n", ""), (BP2, "portfolio_id: port-b\n", "")]
        zs = _variant("org-zero-shared", o2_root, _bare)
        for _rec in (PA, PB):
            (zs / _rec).unlink()
        if _quiet_main(_sp_argv(zs, None)) != 0:
            failures.append("(organization-zero-shared) two organizations and no shared record "
                            "did not compose (rc != 0)")
        zr = _variant("org-zero-shared-readme", zs, [("_pmo/README.md", None, "# Shared pages\n")])
        if _quiet_main(_sp_argv(zr, None)) != 0:
            failures.append("(organization-zero-shared) an installer README under _pmo/ was "
                            "counted as a shared record")
        fb = _variant("org-single-active", zs, [
            (OB, "lifecycle_state: active\n", "lifecycle_state: closed\n"),
            (AP2, "delivery_approach: Scrum\n", "delivery_approach: Scrum\n" + KA),
            (BP2, "delivery_approach: Scrum\n", "delivery_approach: Scrum\n" + KB)])
        _rp = {}
        _b, _err = _try_compose(fb, None, _rp)
        if _err or _s1_ids(_b) != ["proj-a"] or _rp.get("org_other") != 1:
            failures.append(f"(organization-zero-shared) the single-active fallback: {_err} "
                            f"S1 {_s1_ids(_b) if _b else None} other {_rp.get('org_other')}")
        elif "proj-b" in _b or "b-delivery" in _b or OTHER_PORTFOLIO_REF not in _b:
            failures.append("(organization-zero-shared) the other organization's project is named "
                            "in the body, or no mask marker rendered")

        # (organization-chain-head) AC-3 — organizations are counted by chain head.
        _ch = _variant("org-chain-single", _fresh("portfolio-composer-single-portfolio"), [
            (OA, None, _org_rec("org-a")),
            ("_config/org-a2.md", None, _org_rec("org-a2", extra="supersedes: org-a\n"))])
        try:
            _h = organization_heads(discover_organization_records(_ch))
            if len(set(_h.values())) != 1 or _body_line(_ch, "port-alpha")[:2] != _sp_pin:
                failures.append("(organization-chain-head) a superseding pair is not one "
                                "organization with the pinned bytes")
        except PortfolioScopeError as _e:
            failures.append(f"(organization-chain-head) a superseding pair raised: {_e}")
        _b0 = [("_config/org-b0.md", None, _org_rec("org-b0")), (PB, KB, "owner_org_id: org-b0\n")]
        for _carrier, _extra in (
                ("relationships entry", [(OB, "relationship: client\n",
                                          "relationship: client\nrelationships:\n"
                                          "  - type: SUPERSEDES\n    target: org-b0\n")]),
                ("supersedes scalar", [(OB, "relationship: client\n",
                                        "relationship: client\nsupersedes: org-b0\n")]),
                ("filename stem", [("_config/legacy/b-old.md", None, _org_rec("org-b0")),
                                   (PB, KB, "owner_org_id: org-b0\n"),
                                   (OB, "relationship: client\n",
                                    "relationship: client\nsupersedes: b-old\n")])):
            _edits = _extra if _carrier == "filename stem" else _b0 + _extra
            _r = _variant(f"org-chain-{_carrier.replace(' ', '-')}", o2_root, _edits)
            _rp = {}
            _b, _err = _try_compose(_r, "port-b", _rp)
            if (_err or _rp.get("org_count") != 2 or _rp.get("org_served") != "org-b"
                    or _s1_ids(_b) != ["proj-b"]):
                failures.append(f"(organization-chain-head) {_carrier}: {_err} count "
                                f"{_rp.get('org_count')} served {_rp.get('org_served')}")

        # (organization-key-dispositions) each key disposition excludes and reports.
        for _name, _edits, _want in (
                ("polluted", [(PA, KA, "owner_org_id: org-a # x\n")], "proj-a (polluted)"),
                ("neutral", [(PA, KA, "owner_org_id: neutral\n")], "proj-a (neutral)"),
                ("unresolved", [(PA, KA, "owner_org_id: org-zz\n")], "proj-a (unresolved)"),
                ("conflicting", [("_config/port-a.md", None,
                                  (o2_root / PA).read_text(encoding="utf-8").replace(KA, KB))],
                 "proj-a (conflicting)")):
            _r = _variant(f"org-key-{_name}", o2_root, _edits)
            _rp = {}
            _b, _err = _try_compose(_r, "port-a", _rp)
            if (_err or _s1_ids(_b) != [] or _rp.get("org_unreadable") != [_want]
                    or _rp.get("org_served") is not None):
                failures.append(f"(organization-key-dispositions) {_name}: {_err} "
                                f"{_rp.get('org_unreadable')} served {_rp.get('org_served')}")
            if _quiet_main(_sp_argv(_r, "port-a")) != 0:
                failures.append(f"(organization-key-dispositions) {_name}: main() rc != 0")
        _r = _variant("org-key-closed", o2_root, [(OA, "lifecycle_state: active\n",
                                                   "lifecycle_state: closed\n")])
        _rp = {}
        _b, _err = _try_compose(_r, "port-a", _rp)
        if (_err or _s1_ids(_b) != [] or _rp.get("org_served") != "org-a"
                or "Organization: org-a [closed] (2 organizations)" not in portfolio_report_line(_rp)):
            failures.append(f"(organization-key-dispositions) a closed served organization: {_err} "
                            f"{portfolio_report_line(_rp)!r}")
        # The combination: a Portfolio record in a non-active state carrying a polluted key,
        # whose project carries its own readable key — the carried key decides.
        _r = _variant("org-key-combination", o2_root, [
            (PA, "lifecycle_state: active\n", "lifecycle_state: archived\n"),
            (PA, KA, "owner_org_id: org-a # x\n"),
            (PB, "lifecycle_state: active\n", "lifecycle_state: archived\n"),
            (BR2, "portfolio_id: port-b\n", ""),
            (OB, "lifecycle_state: active\n", "lifecycle_state: closed\n"),
            (AP2, "delivery_approach: Scrum\n", "delivery_approach: Scrum\n" + KA)])
        _rp = {}
        _b, _err = _try_compose(_r, None, _rp)
        if (_err or "proj-a" in (_s1_ids(_b) if _b else [])
                or "proj-a (polluted)" not in (_rp.get("org_unreadable") or [])):
            failures.append(f"(organization-key-dispositions) the combination: {_err} "
                            f"{_rp.get('org_unreadable')}")

        # (organization-report-line) §8.5 — present at two or more, absent at one or zero.
        for _r, _s in ((o2_root, "port-a"), (zs, None)):
            _rp = {}
            _b, _err = _try_compose(_r, _s, _rp)
            _ln = portfolio_report_line(_rp) if not _err else ""
            if not _S85.search(_ln):
                failures.append(f"(organization-report-line) the §8.5 segment is absent or does "
                                f"not match its regex (served {_s}): {_err} {_ln!r}")
        _one = _variant("org-line-one", _fresh("portfolio-composer-single-portfolio"),
                        [(OA, None, _org_rec("org-a"))])
        _bh, _lh, _rp, _bd = _body_line(_one, "port-alpha")
        if _lh != _sp_pin[1] or "Organization:" in portfolio_report_line(_rp):
            failures.append("(organization-report-line) at one organization the line moved")

        # (organization-rollup) §8.3 — AC-1: one organization-level roll-up across every
        # portfolio the served organization owns. Tree T adds port-c (org-a's second
        # portfolio) and proj-u (portfolio-unassigned, keyed to org-a), every file in-test.
        def _swap(text, pairs):
            for _old, _new in pairs:
                if _old not in text:
                    failures.append(f"(organization-rollup) tree T: anchor {_old!r} absent")
                text = text.replace(_old, _new)
            return text

        def _o2(rel):
            return (o2_root / rel).read_text(encoding="utf-8")

        def _try_org(r, o, rep=None):
            try:
                return compose(r, as_of, None, rep, organization=o), None
            except (ContractDrift, PortfolioScopeError) as _e:
                return None, f"{type(_e).__name__}: {_e}"

        def _org_error(r, o):
            """The PortfolioScopeError text an organization-level run raises, or None."""
            try:
                compose(r, as_of, None, organization=o)
            except PortfolioScopeError as _e:
                return str(_e)
            return None

        def _org_argv(r, o):
            return ["--root", str(r), *_OK1, "--organization", o]

        PC = "_config/port-c/portfolio-record.md"
        CR2, UP2 = "proj-c/04-PMO-Operations/proj-c_Rollup.md", "proj-u/PROJECT.md"
        _T = _variant("org-rollup", o2_root, [
            (PC, None, _swap(_o2(PA), [("\nid: port-a\n", "\nid: port-c\n"),
                                       ("portfolio_id: port-a\n", "portfolio_id: port-c\n")])),
            ("_config/port-c/PORTFOLIO.md", None, _o2("_config/port-a/PORTFOLIO.md")),
            ("proj-c/PROJECT.md", None, _swap(_o2(AP2), [
                ("\nid: proj-a\n", "\nid: proj-c\n"), ("project_id: proj-a\n", "project_id: proj-c\n"),
                ("portfolio_id: port-a\n", "portfolio_id: port-c\n")])),
            (CR2, None, _swap(_o2(AR2), [
                ("id: proj-a-rollup\n", "id: proj-c-rollup\n"),
                ("project_id: proj-a\n", "project_id: proj-c\n"),
                ("portfolio_id: port-a\n", "portfolio_id: port-c\n"),
                ("  - from: proj-a\n    to: shared-identity-service\n", "  - from: proj-c\n    to: proj-a\n"),
                ("  - from: proj-a\n    to: b-delivery\n", "  - from: proj-c\n    to: b-delivery\n"),
                ("[proj-a, proj-b]", "[proj-c, proj-b]")])),
            (UP2, None, _swap(_o2(AP2), [
                ("\nid: proj-a\n", "\nid: proj-u\n"), ("project_id: proj-a\n", "project_id: proj-u\n"),
                ("portfolio_id: port-a\n", KA)])),
            ("proj-u/04-PMO-Operations/proj-u_Rollup.md", None, _swap(_o2(AR2), [
                ("id: proj-a-rollup\n", "id: proj-u-rollup\n"),
                ("project_id: proj-a\n", "project_id: proj-u\n"),
                ("portfolio_id: port-a\n", ""), ("from: proj-a\n", "from: proj-u\n")]))])
        _LEAK = ("proj-b", "b-delivery", "proj-u", "org-a", "org-b", "port-a", "port-b", "port-c")

        def _leaks(body):
            return [t for t in _LEAK if t in (body or "")]

        _rp = {}
        _bt, _err = _try_org(_T, "org-a", _rp)
        _pa_b, _pc_b = compose(_T, as_of, "port-a"), compose(_T, as_of, "port-c")
        if _err or _s1_ids(_bt) != ["proj-a", "proj-c"]:
            failures.append(f"(organization-rollup) org-a composed S1 "
                            f"{_s1_ids(_bt) if _bt else None}, expected exactly its two "
                            f"portfolios' members [proj-a, proj-c]: {_err}")
        else:
            if _leaks(_bt) or OTHER_PORTFOLIO_REF not in _bt:
                failures.append(f"(organization-rollup) the org-a body names {_leaks(_bt)}, or "
                                f"renders no {OTHER_PORTFOLIO_REF} marker")
            if ("| proj-c | proj-a | satisfied | proj-c |" not in _bt
                    or f"| proj-c | {OTHER_PORTFOLIO_REF} | satisfied | proj-c |" not in _pc_b):
                failures.append("(organization-rollup) a reference between two of org-a's own "
                                "portfolios is masked in the organization body, or shown in "
                                "port-c's own body")
            if (set(_s1_ids(_bt)) != set(_s1_ids(_pa_b)) | set(_s1_ids(_pc_b))
                    or _rp.get("members") != 2
                    or _rp.get("members") != sum(n for _, n in _rp.get("org_portfolios") or [])):
                failures.append(f"(organization-rollup) parity: the organization roll-up is not "
                                f"the union of its portfolio roll-ups: {_rp.get('org_portfolios')} "
                                f"members {_rp.get('members')}")
            if (not _bt.startswith("# Organization Dashboard\n")
                    or not _pa_b.startswith("# Portfolio Dashboard\n")):
                failures.append("(organization-rollup) the organization body's H1 is not "
                                "'Organization Dashboard', or the portfolio body's H1 moved")
        _rc, _out, _errout = _main_capture(_org_argv(_T, "org-a"))
        if _rc != 0 or not _errout.startswith(
                "compose-portfolio: Organization: org-a (2 organizations) — portfolios: "
                "port-a (1), port-c (1); 2 member rollup(s); unassigned: proj-u;"):
            failures.append(f"(organization-rollup) main() rc {_rc} or the organization line "
                            f"moved: {_errout[:200]!r}")
        elif "org-a" in _out:
            failures.append("(organization-rollup) the served organization is named in the body")
        if "proj-b" not in _leaks(compose(_T, as_of, "port-b")):
            failures.append("(organization-rollup) CONTROL FAILED — the leak check does not see "
                            "proj-b in port-b's own body")
        _bb, _err = _try_org(_T, "org-b")
        if _err or _s1_ids(_bb) != ["proj-b"]:
            failures.append(f"(organization-rollup) CONTROL FAILED — org-b's organization roll-up "
                            f"is not [proj-b]: {_err}")

        # (organization-rollup-guards) the refusals (D5), the §8.4 stop, member drift (D6),
        # a closed organization at two, the one- and zero-organization cases with AC-4's one
        # closed organization, the chain head, AC-5's split, and AC-6's refusal cause.
        _unmig = _variant("org-rollup-unmigrated", _T,
                          [("_config/PORTFOLIO.md", None, "# Portfolio Dashboard\n")])
        for _name, _r, _p, _o in (("with --portfolio", _T, "port-a", "org-a"),
                                  ("a narrowed root", _T / "proj-a", None, "org-a"),
                                  ("an organization no record carries", _T, None, "org-z"),
                                  ("neutral", _T, None, "neutral"),
                                  ("an unmigrated layout", _unmig, None, "org-a")):
            try:
                compose(_r, as_of, _p, organization=_o)
                failures.append(f"(organization-rollup-guards) {_name}: composed, expected a refusal")
            except PortfolioScopeError:
                pass
            if _quiet_main(_org_argv(_r, _o) + (["--portfolio", _p] if _p else [])) != 2:
                failures.append(f"(organization-rollup-guards) {_name}: main() rc != 2")
        if _quiet_main(_org_argv(_T, "Org A")) != 2:
            failures.append("(organization-rollup-guards) a non-slug --organization was not exit 2")
        if _org_error(_unmig, "org-a") != _scope_error(_unmig, "port-a"):
            failures.append("(organization-rollup-guards) the unmigrated-layout refusal differs "
                            "from the portfolio run's")
        _strip = _variant("org-rollup-stop", _T, [(PA, KA, ""), (PB, KB, ""), (PC, KA, "")])
        _mo = _org_error(_strip, "org-a")
        if not _mo or "un-migrated organization data" not in _mo or _mo != _scope_error(_strip, "port-a"):
            failures.append(f"(organization-rollup-guards) the §8.4 stop: {_mo!r}")
        _drift = _variant("org-rollup-drift", _T, [(CR2, "status: green\n", "status: purple\n")])
        _rpd, _rpp = {}, {}
        _bd, _ed = _try_org(_drift, "org-b", _rpd)
        _bp, _ep = _try_compose(_drift, "port-a", _rpp)
        if (_quiet_main(_org_argv(_drift, "org-a")) != 1 or _ed or _rpd.get("drift_outside") != 1
                or _ep or _rpp.get("drift_outside") != 1):
            failures.append(f"(organization-rollup-guards) D6: member drift does not halt org-a, or "
                            f"is not counted outside org-b / port-a: {_ed} {_ep}")
        _cl = _variant("org-rollup-closed", _T, [(OA, "lifecycle_state: active\n",
                                                  "lifecycle_state: closed\n")])
        _rpc = {}
        _bc, _err = _try_org(_cl, "org-a", _rpc)
        if (_err or _s1_ids(_bc) != []
                or "Organization: org-a [closed] (2 organizations)" not in organization_report_line(_rpc)):
            failures.append(f"(organization-rollup-guards) a closed organization at two: {_err} "
                            f"{organization_report_line(_rpc)[:120]!r}")
        _one = _variant("org-rollup-one", _fresh("portfolio-composer-two-portfolio"),
                        [(OA, None, _org_rec("org-a"))])
        _one_closed = _variant("org-rollup-one-closed", _one, [(OA, "lifecycle_state: active\n",
                                                                "lifecycle_state: closed\n")])
        for _name, _r in (("one organization", _one), ("one closed organization (AC-4)", _one_closed)):
            _union = (set(_s1_ids(compose(_r, as_of, "port-alpha")))
                      | set(_s1_ids(compose(_r, as_of, "port-beta"))))
            _rpo = {}
            _bo, _err = _try_org(_r, "org-a", _rpo)
            if (_err or set(_s1_ids(_bo)) != _union or len(_union) != 2
                    or "[closed]" in organization_report_line(_rpo)):
                failures.append(f"(organization-rollup-guards) {_name}: the organization roll-up "
                                f"is not the union of the portfolio runs {sorted(_union)}: {_err} "
                                f"S1 {_s1_ids(_bo) if _bo else None}")
        if _quiet_main(_org_argv(_fresh("portfolio-composer-two-portfolio"), "org-a")) != 2:
            failures.append("(organization-rollup-guards) zero organizations: --organization was "
                            "not exit 2")
        _chain = _variant("org-rollup-chain", _T, [("_config/org-a2.md", None,
                                                    _org_rec("org-a2", extra="supersedes: org-a\n"))])
        _rpa, _rpb = {}, {}
        _ba, _ea = _try_org(_chain, "org-a", _rpa)
        _bb, _eb = _try_org(_chain, "org-a2", _rpb)
        if (_ea or _eb or _ba != _bb or _s1_ids(_ba) != ["proj-a", "proj-c"]
                or "Organization: org-a2 (2 organizations)" not in organization_report_line(_rpa)):
            failures.append(f"(organization-rollup-guards) the chain head: {_ea} {_eb} "
                            f"{organization_report_line(_rpa)[:120]!r}")
        # AC-5 — the other-organization split: each listed project is placed by its own
        # organization. proj-u keyed to org-b is counted, never named, in org-a's line, and
        # named in org-b's; with an unreadable key it is listed as owner key unreadable.
        _split = _variant("org-rollup-split", _T, [(UP2, KA, KB)])
        _rps, _rpb = {}, {}
        _bs, _es = _try_org(_split, "org-a", _rps)
        _ls = organization_report_line(_rps)
        if (_es or "proj-u" in _ls or "unassigned: none;" not in _ls
                or "excluded, another organization: 2;" not in _ls):
            failures.append(f"(organization-rollup-guards) AC-5 other-organization split: a "
                            f"project keyed to org-b is named in org-a's line, or not counted: "
                            f"{_es} {_ls[:240]!r}")
        _, _eb = _try_org(_split, "org-b", _rpb)
        if _eb or "unassigned: proj-u;" not in organization_report_line(_rpb):
            failures.append("(organization-rollup-guards) AC-5 CONTROL FAILED — org-b's line does "
                            "not name its own unassigned project")
        _unr = _variant("org-rollup-split-unreadable", _T, [(UP2, KA, "owner_org_id: org-a # x\n")])
        _rpu = {}
        _bu, _eu = _try_org(_unr, "org-a", _rpu)
        _lu = organization_report_line(_rpu)
        if _eu or "owner key unreadable: proj-u (polluted);" not in _lu or "unassigned: none;" not in _lu:
            failures.append(f"(organization-rollup-guards) AC-5 unreadable key: {_eu} {_lu[:240]!r}")
        # AC-6 — the no-Portfolio-record refusal names its cause: at a two-organization
        # projects root with no Portfolio record it names the missing records and the remedy.
        _nr = _org_error(zs, "org-a")
        if (not _nr or "no active Portfolio record" not in _nr
                or "create the Portfolio records" not in _nr
                or _quiet_main(_org_argv(zs, "org-a")) != 2):
            failures.append(f"(organization-rollup-guards) AC-6 refusal cause: {_nr!r}")
        _nar = _org_error(_T / "proj-a", "org-a")
        if not _nar or "create the Portfolio records" in _nar or "projects root" not in _nar:
            failures.append(f"(organization-rollup-guards) AC-6 SPECIFICITY — a narrowed root is "
                            f"not told where the run composes: {_nar!r}")

        # (organization-ids-*) §8.5 — which ids the line and the refusals may print. The last
        # letter of an id says whose it is: a or b that organization's, n nobody's, x a project
        # whose owner key cannot be read. Each list of the line has one project of a, b and n.
        def _proj(pid, rollup, record, key=""):
            """One project's files: the portfolio its rollup names, and the one its PROJECT.md
            names beside its own owner key (record None: no PROJECT.md)."""
            def _pf(v):
                return f"portfolio_id: {v}\n" if v else ""
            out = [(f"{pid}/04-PMO-Operations/{pid}_Rollup.md", None,
                    _o2(AR2).replace("proj-a", pid).replace("portfolio_id: port-a\n", _pf(rollup)))]
            return out + ([] if record is None else [
                (f"{pid}/PROJECT.md", None, f"---\nid: {pid}\nentity_type: Project\n"
                                            f"project_id: {pid}\n{_pf(record)}{key}---\n# {pid}\n")])

        _ACTIVE = "lifecycle_state: active\n"
        _cases = [("_config/port-a-again.md", None, _o2(PA)), ("_config/port-b-again.md", None, _o2(PB)),
                  *_proj("una-x", "", "", "owner_org_id: org-b  # x\n")]
        for _w, _k in (("a", KA), ("b", KB), ("n", "")):
            _cases += [(f"_config/old-{_w}.md", None, _o2(PA).replace("port-a", f"old-{_w}").replace(
                            _ACTIVE, "lifecycle_state: archived\n").replace(KA, _k)),
                       *_proj(f"una-{_w}", "", "", _k), *_proj(f"unr-{_w}", f"gone-{_w}", f"gone-{_w}", _k),
                       *_proj(f"ina-{_w}", f"old-{_w}", f"old-{_w}"), *_proj(f"bar-{_w}", f"old-{_w}", None),
                       *_proj(f"hel-{_w}", f"gone-{_w}", f"old-{_w}"),
                       *_proj(f"pol-{_w}", f"old-{_w}", f"old-{_w}  # note", _k)]
        _ids = {"active": _variant("org-ids", o2_root, _cases)}
        # An unscoped run: no Portfolio record is active, and every rollup names one portfolio.
        _uns = {"active": _variant("org-ids-unscoped", o2_root, [
            (PA, _ACTIVE, "lifecycle_state: archived\n"), (PB, _ACTIVE, "lifecycle_state: archived\n"),
            *_proj("proj-a", "gone", "gone", KA), *_proj("proj-b", "gone", "gone", KB),
            *_proj("proj-n", "gone", "gone"), *_proj("dis-b", "gone", "port-b")])}
        for _st in ("closed", "archived"):
            for _trees in (_ids, _uns):
                _trees[_st] = _variant(f"{_trees['active'].name}-{_st}", _trees["active"],
                                       [(OB, _ACTIVE, f"lifecycle_state: {_st}\n")])
        _both = _variant("org-ids-both", _ids["closed"], [(OA, _ACTIVE, "lifecycle_state: closed\n")])
        _pair = _variant("org-ids-pair", _uns["closed"], [
            *_proj("proj-a", "gone-a", "gone-a", KA), *_proj("proj-b", "gone-b", "gone-b", KB),
            *_proj("proj-n", "port-b", "port-b"), *_proj("mix-n", "gone", "gone")])
        _alone = _variant("org-ids-alone", _ids["active"], [])
        (_alone / OB).unlink()

        def _said(r, *args):
            """(exit, body, the line or refusal) of one run through main()."""
            _rc, _out, _err = _main_capture(["--root", str(r), *_OK1, *args])
            return _rc, _out, _err.strip()

        def _of(w, text):
            """The ids of organization w in a text; its own organization_id is no such id."""
            return sorted(set(re.findall(rf"\b(?!org-)[a-z]+-{w}\b", text)))

        def _five(own, loose=()):
            """The line's five lists of projects in a run that may name `own`'s and nobody's."""
            def _l(*kinds):
                return ", ".join(sorted(f"{k}-{w}" for k in kinds for w in own + "n"))
            return [f"unassigned: {', '.join([_l('una'), *loose])}", f"unresolved portfolio_id: {_l('unr')}",
                    f"names an inactive Portfolio record: {_l('bar', 'ina')}",
                    f"held for re-emission (rollup key disagrees with its PROJECT.md): {_l('hel')}",
                    f"PROJECT.md portfolio_id polluted (remove the inline comment): {_l('pol')}"]

        def _lacks(name, got, *fields):
            """The problems with a run that must exit 0 with each of `fields` in its line."""
            _rc, _out, _ln = got
            return [f"{name}: no {f!r} (rc {_rc}): {_ln}" for f in fields if _rc or f" {f};" not in _ln + ";"]

        def _names(name, w, text):
            return [f"{name} names {_of(w, text)}"] if _of(w, text) else []

        _TAIL = "served organization's own, not named"

        def _ids_another():
            bad = []
            for st in _ids:
                got = _said(_ids[st], "--portfolio", "port-a")
                bad += _names(f"port-a's line, org-b {st},", "b", got[2]) + _lacks(
                    f"port-a, org-b {st}", got, *_five("a", ["una-x"]), "active Portfolio record(s): port-a",
                    "duplicate Portfolio record(s): port-a", "excluded, another organization: 7")
                got = _said(_ids[st], "--organization", "org-a")
                bad += _names(f"org-a's line, org-b {st},", "b", got[2]) + _lacks(
                    f"org-a, org-b {st}", got, *_five("a"), "portfolios: port-a (1)",
                    "excluded, another organization: 7")
            if not _of("b", _said(_ids["active"], "--portfolio", "port-b")[2]):
                bad.append("CONTROL FAILED — the search finds no id of org-b in port-b's own line")
            return bad

        def _ids_ended():
            bad = []
            for st in _ids:
                port, org = (_said(_ids[st], *a) for a in (("--portfolio", "port-b"), ("--organization", "org-b")))
                if st == "active":
                    bad += _lacks("port-b, active", port, *_five("b", ["una-x"]), "duplicate Portfolio record(s): port-b")
                    bad += _lacks("org-b, active", org, *_five("b"), "portfolios: port-b (1)")
                    bad += [f"an active organization's line has the closed one's field: {x[2]}"
                            for x in (port, org) if _TAIL in x[2]]
                    continue
                bad += _names(f"port-b's line, {st},", "b", port[2].replace("Portfolio: port-b —", ""))
                bad += _names(f"org-b's line, {st},", "b", org[2])
                bad += _lacks(f"port-b, {st}", port, *_five("", ["una-x"]), "active Portfolio record(s): none")
                bad += _lacks(f"org-b, {st}", org, *_five(""), "portfolios: none", "0 member rollup(s)")
                bad += [f"{st}: the line does not end with the count of its own ids: {x[2]}"
                        for x in (port, org) if not x[2].endswith(f"; {_TAIL}: 7")]
                m = _S85.search(port[2])
                if not m or m.group(2) != st or _s1_ids(port[1]) or _s1_ids(org[1]):
                    bad.append(f"{st}: the segment does not match its regex, or a project is composed: {port[2]}")
            return bad

        def _ids_nobody():
            bad = []
            for st in _ids:
                for w, args in (("a", ("--portfolio", "port-a")), ("a", ("--organization", "org-a")),
                                ("b", ("--portfolio", "port-b")), ("b", ("--organization", "org-b"))):
                    got = _said(_ids[st], *args)
                    want = ["una-x", *(f"{k}-n" for k in ("una", "unr", "ina", "bar", "hel", "pol"))]
                    lost = [i for i in want if not re.search(rf"\b{i}\b", got[2])]
                    if lost or got[0]:
                        bad.append(f"{args[1]}'s line, org-b {st}, does not name {lost}: {got[2]}")
                    if args[0] == "--organization":
                        bad += _lacks(args[1], got, "owner key unreadable: una-x (polluted)")
            return bad

        def _ids_refusals():
            hid = "not named, of a closed or archived organization"
            bad = []
            for r, listed in ((_ids["active"], "port-a, port-b"), (_ids["closed"], f"port-a; {hid}: 1"),
                              (_ids["archived"], f"port-a; {hid}: 1"), (_both, f"{hid}: 2"),
                              (_alone, "port-a, port-b")):
                for args, want in (((), f"2 active Portfolio record(s) ({listed}) — name the served"),
                                   (("--portfolio", "old-b"), f"--portfolio old-b names no active Portfolio "
                                                              f"record under this root's _config/ (active: {listed})")):
                    got = _said(r, *args)
                    if got[0] != 2 or got[1] or want not in got[2]:
                        bad.append(f"{r.name} {args}: rc {got[0]}, want {want!r}: {got[2]}")
            got = _said(_pair)
            if got[0] != 2 or f"name 4 portfolios (gone, gone-a; {hid}: 2) but the root" not in got[2]:
                bad.append(f"rollups that name portfolios with no active record: rc {got[0]}: {got[2]}")
            return bad

        def _ids_unscoped():
            bad = []
            for st in _uns:     # with both active no organization is served, so each is another
                got = _said(_uns[st])
                named, n = ("proj-n", 3) if st == "active" else ("proj-a, proj-n", 2)
                bad += _names(f"the unscoped line, org-b {st},", "b", got[2]) + _lacks(
                    f"unscoped, org-b {st}", got, f"unresolved portfolio_id: {named}",
                    "unassigned project(s): proj-n", f"excluded, another organization: {n}")
            return bad

        # §8.5 — a damaged file. Its path, its id and the odd value (zz-) are what a run may
        # not say of an ended organization.
        _K = "project_id: proj-b\n"
        _broken = {"a join key": [(BR2, _K, "project_id: proj-b # zz-key\n")],
                   "a key that names another's project": [(BR2, _K, "project_id: proj-a # zz-key\n")],
                   "a type": [(BR2, "(composed)\n", "(composed) # zz-type\n")]}
        _odd = ("lifecycle_state: active\n", "lifecycle_state: zz-state\n")
        _refused = {"a field": ([(PB, *_odd)], 1),
                    "a type": ([(PB, "entity_type: Portfolio\n", "entity_type: Portfolio # zz-type\n")], 1),
                    "two states": ([("_config/old-b.md", None, _o2(PB).replace(_ACTIVE, "lifecycle_state: archived\n"))], 2)}
        _RUNS = (("--portfolio", "port-a"), ("--organization", "org-a"))
        _SIGNS = re.compile(r"proj-b|port-b|old-b|zz-")
        _sound, _harmed = {}, {}
        for _st in ("active", "closed", "archived"):
            _sound[_st] = _variant(f"org-sound-{_st}", o2_root, [] if _st == "active" else [
                (OB, _ACTIVE, f"lifecycle_state: {_st}\n")])
            for _n, (_what, _edits) in enumerate([*_broken.items(), *((w, e) for w, (e, _c) in _refused.items())]):
                _harmed[_st, _n >= len(_broken), _what] = _variant(f"org-harmed-{_st}-{_n}", _sound[_st], _edits)
        _named = {                       # what stays named while org-b is closed, and by which path
            "a project nobody owns": (1, BR2, _variant("org-harmed-nobody", _sound["closed"], [
                *_broken["a join key"], (BP2, "portfolio_id: port-b\n", "portfolio_id: gone\n")])),
            "an active organization's rollup, its key names org-b's project": (1, AR2, _variant(
                "org-harmed-active", _sound["closed"], [(AR2, "project_id: proj-a\n", "project_id: proj-b # x\n")])),
            "a record whose owner cannot be read": (2, PB, _variant("org-harmed-unread", _sound["closed"], [
                (PB, *_odd), (PB, KB, "owner_org_id: org-b # x\n")])),
            "one organization, a rollup": (1, BR2, _variant("org-harmed-one", _sound["closed"], _broken["a type"])),
            "one organization, a record": (2, PB, _variant("org-harmed-one-r", _sound["closed"], [(PB, *_odd)]))}
        for _what, (_rc, _rel, _r) in _named.items():
            if _what.startswith("one organization"):
                (_r / OB).unlink()
        _mixed = _variant("org-harmed-mixed", _sound["closed"], [
            ("_config/old-b.md", None, _o2(PA).replace(_ACTIVE, "lifecycle_state: archived\n").replace(KA, KB))])

        def _stays_named(code):
            return [f"{what}: rc {got[0]}, want {rc} and {rel}: {got[2]}"
                    for what, (rc, rel, r) in _named.items() if rc == code
                    for got in [_said(r, *_RUNS[0])] if (got[0], got[1], rel in got[2]) != (rc, "", True)]

        def _aside():
            bad = _stays_named(1)
            for (st, is_record, what), r in _harmed.items():
                for args in () if is_record else _RUNS:
                    rc, body, line = _said(r, *args)
                    name = f"{what}, org-b {st}, {args[1]}'s run"
                    if st == "active":
                        bad += [f"{name}: rc {rc}, want 1 and the path: {line}"] if (rc, body) != (1, "") or BR2 not in line else []
                        continue
                    bad += _names(name, "b", line) + ([f"{name}: {line}"] if "zz-" in line else []) + _lacks(
                        name, (rc, body, line), "damaged rollup(s) set aside, of a closed or archived organization: 1")
                    if body != _said(_sound[st], *args)[1]:
                        bad.append(f"{name}: the body is not the one beside a sound rollup")
            for st in _sound:
                bad += [f"with nothing damaged, org-b {st}: {ln}" for args in _RUNS
                        for ln in [_said(_sound[st], *args)[2]] if "set aside" in ln]
            return bad

        def _records():
            bad = _stays_named(2)
            for (st, is_record, what), r in _harmed.items():
                for args in _RUNS if is_record else ():
                    rc, body, line = _said(r, *args)
                    n = _refused[what][1]
                    want = PB if st == "active" else (
                        f"organization org-b [{st}]: {n} damaged Portfolio record(s), not named here; the preview of its "
                        f"own export names each one, in your own terminal")
                    if (rc, body) != (2, "") or want not in line or (st != "active" and _SIGNS.search(line)):
                        bad.append(f"{what}, org-b {st}, {args[1]}'s run: rc {rc}, want 2 and {want!r}: {line}")
                try:
                    if is_record:
                        discover_portfolio_records(r)
                        bad.append(f"{what}, org-b {st}: raises nothing")
                except PortfolioScopeError as exc:
                    if len(exc.damaged) != n or {(head, PB in rels) for head, *rels in exc.damaged} - {("org-b", True), ("org-b", False)}:
                        bad.append(f"{what}, org-b {st}: its owner is told {exc.damaged}")
            line = _said(_mixed, *_RUNS[0])[2]
            if not ("portfolio_id 'port-a' has records in conflicting states" in line and f"active at {PA})" in line
                    and "organization org-b [closed]: 1 damaged" in line and "old-b" not in line):
                bad.append(f"one id, one record of each organization: {line}")
            return bad

        _here, _ended, _masks = globals(), ended_owner, _mask_sets
        for _name, _arm, _faults in (
                ("aside", _aside, (
                    ("a closed one's rollup is named", "ended_owner", lambda d, h, o: None),
                    ("the state is not read", "ended_owner", lambda d, h, o: h),
                    ("nobody's rollup is set aside", "ended_owner",
                     lambda d, h, o: _ended(d, h, o) or (None if d == "ok" else "org-b")),
                    ("nothing is counted", "_aside_count", lambda r: ""),
                    ("its ids are not masked", "_mask_sets", lambda r, p, m, aside=(): _masks(r, p, m)))),
                ("refused", _records, (
                    ("a closed one's record is named", "ended_owner", lambda d, h, o: None),
                    ("the state is not read", "ended_owner", lambda d, h, o: h),
                    ("a record nobody can place is counted", "ended_owner",
                     lambda d, h, o: _ended(d, h, o) or (None if d == "ok" else "org-b"))))):
            failures.extend(f"(organization-{_name}) {x}" for x in _arm())
            for _what, _attr, _fn in _faults:
                _real = _here[_attr]
                _here[_attr] = _fn
                try:
                    if not _arm():
                        failures.append(f"(organization-{_name}) the planted fault {_what!r} passes")
                finally:
                    _here[_attr] = _real

        _may, _own = IdRule._may_name, IdRule.project_owner
        for _name, _arm, _faults in (
                ("another", _ids_another, (
                    ("every id is named", "_may_name", lambda s, d, h: True),
                    ("a project's rollup is not asked", "project_owner", lambda s, i: project_organization(
                        s.by_id[i][0], s.root, s.pkeys, s.orgs, s.heads)[:2]))),
                ("ended", _ids_ended, (
                    ("the served one's state is not read", "_may_name",
                     lambda s, d, h: _may(s, d, h) or h == s.served),)),
                ("nobody", _ids_nobody, (
                    ("an unkeyed id is hidden", "_may_name", lambda s, d, h: d != "unkeyed" and _may(s, d, h)),
                    ("an id with an unreadable key is hidden", "_may_name",
                     lambda s, d, h: d in ("ok", "unkeyed") and _may(s, d, h)))),
                ("refusals", _ids_refusals, (
                    ("a refusal names every id", "_may_name",
                     lambda s, d, h: s.served is EVERY_ACTIVE or _may(s, d, h)),
                    ("a refusal names no active one's", "_may_name",
                     lambda s, d, h: s.served is not EVERY_ACTIVE and _may(s, d, h)))),
                ("unscoped", _ids_unscoped, (
                    ("the unscoped run is left out", "_may_name", lambda s, d, h: s.rollup_first or _may(s, d, h)),
                    ("the unscoped run asks the rollup alone", "project_owner", lambda s, i: (
                        ("unkeyed", None) if s.rollup_first and i == "dis-b" else _own(s, i)))))):
            failures.extend(f"(organization-ids-{_name}) {x}" for x in _arm())
            for _what, _attr, _fn in _faults:
                _real = getattr(IdRule, _attr)
                setattr(IdRule, _attr, _fn)
                try:
                    if not _arm():
                        failures.append(f"(organization-ids-{_name}) the planted fault {_what!r} passes")
                finally:
                    setattr(IdRule, _attr, _real)

        # (guard) an --out path under projects/ is rejected.
        if not out_path_rejected(str(Path(td) / "projects" / "_config" / "PORTFOLIO.md")):
            failures.append("(guard) an --out path under projects/ was NOT rejected")
        if out_path_rejected(str(Path(td) / "staging" / "PORTFOLIO.md")):
            failures.append("(guard) a safe --out staging path was wrongly rejected")

        # (dot-segment) a rollup under a dot-leading path segment is OUT OF CORPUS
        # and is NOT discovered — the one traversal predicate the deploy-tool corpus
        # walkers share (_frontmatter.py names them). BOTH shapes are planted, because
        # both are over-returned identically pre-fix: a dot-leading DIRECTORY and a
        # dot-leading FILENAME.
        # This case FAILS BEFORE the fix (the bare rglob walked straight into them)
        # and passes after.
        ds_root = Path(td) / "dotseg"
        shutil.copytree(fixture, ds_root)
        # CONTROL ARM (anti-vacuity), asserted BEFORE the subject — a walker that
        # discovers nothing anywhere would satisfy the equality below as 0 == 0.
        clean_n = len(discover_rollups(root))
        if clean_n == 0:
            failures.append("(dot-segment) CONTROL FAILED — clean discovery found 0 "
                            "rollups, so the equality below would be vacuous")
        donor = discover_rollups(ds_root)[0]
        body = donor.read_text(encoding="utf-8")
        hidden_dir = ds_root / ".body-backups"
        hidden_dir.mkdir(parents=True, exist_ok=True)
        (hidden_dir / donor.name).write_text(body, encoding="utf-8")      # dot DIRECTORY
        (ds_root / ("." + donor.name)).write_text(body, encoding="utf-8")  # dot FILENAME
        try:
            ds_n = len(discover_rollups(ds_root))
            if ds_n != clean_n:
                failures.append(f"(dot-segment) discovery returned {ds_n} rollups with two "
                                f"dot-segment copies planted, expected {clean_n} — a "
                                f"dot-leading directory and/or filename is being walked")
        except ContractDrift as e:
            failures.append(f"(dot-segment) discovery RAISED on an out-of-corpus path, "
                            f"which it should never have read: {e}")
        # The composed render must be byte-identical: an out-of-corpus file is
        # invisible, so planting two of them changes nothing downstream.
        try:
            if (hashlib.sha256(compose(ds_root, as_of).encode("utf-8")).hexdigest()
                    != hashlib.sha256(compose(root, as_of).encode("utf-8")).hexdigest()):
                failures.append("(dot-segment) the composed portfolio differs once "
                                "dot-segment copies are planted; they must be invisible")
        except ContractDrift as e:
            failures.append(f"(dot-segment) compose RAISED on a tree whose only change is "
                            f"two out-of-corpus copies: {e}")
        rc_ds = _quiet_main(["--root", str(ds_root), "--as-of", as_of.isoformat()])
        if rc_ds != 0:
            failures.append(f"(dot-segment) compose over the planted tree returned exit "
                            f"{rc_ds}, expected 0")

    if failures:
        print("compose-portfolio self-test FAILED:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    print("compose-portfolio self-test OK "
          "(idempotency byte-identical / S1-S8+meta rendered / staleness discriminates / "
          "exit-0-with-[STALE] / drift->exit-1 / join-key->exit-1 / projects-guard / "
          "s2-per-dimension / s2-resolver-varies / dimension-seam / "
          "join-key-polluted / "
          "discovery-polluted x2 / dot-segment / portfolio-scope / portfolio-discrimination / "
          "single-portfolio-unchanged / portfolio-membership / portfolio-crosscheck / "
          "portfolio-key-drift / portfolio-field-drift / portfolio-records / portfolio-guards / "
          "portfolio-recordless-stop / portfolio-composed-not-record / portfolio-record-walk / "
          "portfolio-project-key / portfolio-alias-exact / portfolio-report-line / "
          "organization-records / organization-damaged / organization-byte-identity / organization-unassigned / "
          "organization-stop / organization-zero-shared / organization-chain-head / "
          "organization-key-dispositions / organization-report-line / organization-rollup / "
          "organization-rollup-guards / organization-ids-another / organization-ids-ended / "
          "organization-ids-nobody / organization-ids-refusals / organization-ids-unscoped / "
          "organization-aside / organization-refused)")
    return 0


def _own_count(r: dict) -> str:
    """The last field of both lines, only while the served organization is closed or archived:
    how many of its own ids the line does not name (contract §8.5)."""
    if r.get("org_state") not in ("closed", "archived"):
        return ""
    return f"; served organization's own, not named: {r.get('org_own', 0)}"


def _aside_count(r: dict) -> str:
    """The damaged rollups this run set aside, on both lines, only when there is one
    (contract §8.5)."""
    n = r.get("org_aside")
    return f"; damaged rollup(s) set aside, of a closed or archived organization: {n}" if n else ""


def portfolio_report_line(r: dict) -> str:
    """The §7 operator-side report line (stderr). It leads with the fields every surface's
    report line carries (contract §7.4) — served portfolio, unassigned, unresolved — and
    then what only the composer can compute. Empty for an unscoped run with no keyed
    rollup and no duplicate, so a legacy run's stderr stays empty — unless the install has
    two or more organizations, when the §8.5 segment is appended in every branch."""
    if not r:
        return ""
    dup = (f"; duplicate Portfolio record(s): {', '.join(r['duplicates'])}"
           if r.get("duplicates") else "")
    nm = lambda k: ", ".join(r.get(k) or []) or "none"  # noqa: E731
    org = ""
    if (r.get("org_count") or 0) >= 2:      # contract §8.5; absent at zero or one organization
        served = r.get("org_served") or "none"
        if r.get("org_served") and r.get("org_state") in ("closed", "archived"):
            served = f"{served} [{r['org_state']}]"
        org = (f"; Organization: {served} ({r['org_count']} organizations) — unassigned "
               f"Portfolio record(s): {nm('org_unassigned_records')}; unassigned project(s): "
               f"{nm('org_unassigned_projects')}; owner key unreadable: {nm('org_unreadable')}; "
               f"excluded, another organization: {r.get('org_other', 0)}{_aside_count(r)}{_own_count(r)}")
    if r.get("served") is None:
        if not r.get("unresolved") and not dup and not org:
            return ""
        return (f"compose-portfolio: Portfolio: unscoped (no active Portfolio record) — "
                f"unassigned: none; unresolved portfolio_id: "
                f"{', '.join(r['unresolved']) or 'none'}; {r['members']} rollup(s) composed{dup}{org}")
    elsewhere = f" (+{r['held_elsewhere']} elsewhere)" if r.get("held_elsewhere") else ""
    return (f"compose-portfolio: Portfolio: {r['served']} — unassigned: {nm('unassigned')}; "
            f"unresolved portfolio_id: {nm('unresolved')}; {r['members']} member rollup(s); "
            f"names an inactive Portfolio record: {nm('inactive')}; held for re-emission "
            f"(rollup key disagrees with its PROJECT.md): {nm('held')}{elsewhere}; "
            f"PROJECT.md portfolio_id polluted (remove the inline comment): "
            f"{nm('polluted')}; excluded, another portfolio: {r['other_portfolio']}; "
            f"contract drift outside the served portfolio: {r['drift_outside']}; "
            f"active Portfolio record(s): {nm('active')}{dup}{org}")


def organization_report_line(r: dict) -> str:
    """Contract §8.5 — the organization-level run's operator-side line (stderr), printed in
    place of the portfolio line at every organization count; never in the composed body.
    `<M>` member rollups equals the sum of the portfolio counts."""
    nm = lambda k: ", ".join(r.get(k) or []) or "none"  # noqa: E731
    served = r.get("org_served") or "none"
    if r.get("org_served") and r.get("org_state") in ("closed", "archived"):
        served = f"{served} [{r['org_state']}]"
    ports = ", ".join(f"{s} ({n})" for s, n in r.get("org_portfolios") or []) or "none"
    return (f"compose-portfolio: Organization: {served} ({r.get('org_count', 0)} organizations) "
            f"— portfolios: {ports}; {r.get('members', 0)} member rollup(s); unassigned: "
            f"{nm('unassigned')}; unresolved portfolio_id: {nm('unresolved')}; names an inactive "
            f"Portfolio record: {nm('inactive')}; held for re-emission (rollup key disagrees "
            f"with its PROJECT.md): {nm('held')}; PROJECT.md portfolio_id polluted (remove the "
            f"inline comment): {nm('polluted')}; unassigned Portfolio record(s): "
            f"{nm('org_unassigned_records')}; owner key unreadable: {nm('org_unreadable')}; "
            f"excluded, another organization: {r.get('org_other', 0)}; contract drift outside "
            f"the served organization: {r.get('drift_outside', 0)}{_aside_count(r)}{_own_count(r)}")


# --------------------------------------------------------------------------- #
# CLI.
# --------------------------------------------------------------------------- #

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", metavar="PATH", help="corpus/projects root to scan for rollup entities")
    ap.add_argument("--as-of", metavar="ISO", help="staleness anchor YYYY-MM-DD (default: today)")
    ap.add_argument("--out", metavar="PATH", help="write composed markdown here (rejects projects/); default stdout")
    ap.add_argument("--portfolio", metavar="ID",
                    help="serve this portfolio_id only (contract §7 Portfolio scoping)")
    ap.add_argument("--organization", metavar="ID",
                    help="compose the organization-level roll-up for this organization_id "
                         "(contract §8.3); never with --portfolio")
    ap.add_argument("--self-test", action="store_true", help="run committed-fixture assertions and exit")
    args = ap.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not args.root:
        print("compose-portfolio: --root is required (except --self-test)", file=sys.stderr)
        return 2
    root = Path(args.root).expanduser()
    if not root.exists() or not root.is_dir():
        print(f"compose-portfolio: --root unresolvable: {root}", file=sys.stderr)
        return 3

    if args.as_of:
        try:
            as_of = _parse_iso_date(args.as_of)
        except (ValueError, IndexError):
            print(f"compose-portfolio: --as-of not an ISO date: {args.as_of!r}", file=sys.stderr)
            return 2
    else:
        as_of = date.today()   # production default; weekly-status-rollup §6 passes today

    if args.portfolio is not None and not PORTFOLIO_ID_RE.match(args.portfolio):
        print(f"compose-portfolio: --portfolio {args.portfolio!r} is not a portfolio_id slug",
              file=sys.stderr)
        return 2
    if args.organization is not None:
        if args.portfolio is not None:
            print("compose-portfolio: --organization and --portfolio are exclusive",
                  file=sys.stderr)
            return 2
        if not OWNER_KEY_RE.match(args.organization) or args.organization == NEUTRAL_OWNER:
            print(f"compose-portfolio: --organization {args.organization!r} is not an "
                  f"organization_id slug", file=sys.stderr)
            return 2

    if args.out and out_path_rejected(args.out):
        print(f"compose-portfolio: --out rejected — path resolves under projects/ "
              f"(Layer-2, Cowork-owned): {args.out}", file=sys.stderr)
        return 2

    report: dict = {}
    notices: list = []

    def _notices():
        for n in notices:     # contract §8.1: a lone Organization record's defect, not fatal
            print(f"organization tier — Organization record not read (one candidate, so the "
                  f"tier is inert): {n}", file=sys.stderr)

    try:
        markdown = compose(root, as_of, args.portfolio, report, notices,
                           organization=args.organization)
    except ContractDrift as exc:
        _notices()
        print(f"compose-portfolio: contract drift — {exc}", file=sys.stderr)
        return 1   # #1771-F1: drift is the ONLY non-zero-for-findings path ([STALE] is not)
    except PortfolioScopeError as exc:
        _notices()
        print(f"compose-portfolio: portfolio scoping — {exc}", file=sys.stderr)
        return 2
    _notices()
    line = (organization_report_line(report) if args.organization is not None
            else portfolio_report_line(report))
    if line:
        print(line, file=sys.stderr)

    if args.out:
        out_path = Path(args.out).expanduser()
        if not out_path.parent.exists():
            print(f"compose-portfolio: --out parent does not exist: {out_path.parent}", file=sys.stderr)
            return 3
        out_path.write_text(markdown, encoding="utf-8")
    else:
        sys.stdout.write(markdown)
    return 0


if __name__ == "__main__":
    sys.exit(main())
